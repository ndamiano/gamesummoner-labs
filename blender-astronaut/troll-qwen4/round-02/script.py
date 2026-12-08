import os
import math
import bpy
from mathutils import Vector

MESH = os.environ["MESH"]
OUT = os.environ["OUT"]
OUTFILE = os.path.join(OUT, "rigged.glb")

# ---------------------------------------------------------------- clean scene
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)

# ---------------------------------------------------------------- import mesh
bpy.ops.import_scene.gltf(filepath=MESH)
mesh_obj = next(o for o in bpy.data.objects if o.type == 'MESH')

# ---------------------------------------------------------------- armature def
BONES = {
    'hips':        ((0.00, 0.00, -0.16), (0.00, 0.00, -0.08), None),
    'spine':       ((0.00, 0.00, -0.08), (0.00, 0.00,  0.10), 'hips'),
    'head':        ((0.00, 0.00,  0.12), (0.00, 0.00,  0.40), 'spine'),
    'upper_arm.L': (( 0.18, 0.00, 0.06), ( 0.34, 0.02, 0.02), 'spine'),
    'lower_arm.L': (( 0.34, 0.02, 0.02), ( 0.46, 0.10, 0.00), 'upper_arm.L'),
    'hand.L':      (( 0.46, 0.10, 0.00), ( 0.50, 0.16, 0.00), 'lower_arm.L'),
    'upper_arm.R': ((-0.18, 0.00, 0.06), (-0.34, 0.02, 0.02), 'spine'),
    'lower_arm.R': ((-0.34, 0.02, 0.02), (-0.46, 0.10, 0.00), 'upper_arm.R'),
    'hand.R':      ((-0.46, 0.10, 0.00), (-0.50, 0.16, 0.00), 'lower_arm.R'),
    'upper_leg.L': (( 0.12, 0.00, -0.16), ( 0.14, 0.00, -0.30), 'hips'),
    'lower_leg.L': (( 0.14, 0.00, -0.30), ( 0.14, 0.00, -0.45), 'upper_leg.L'),
    'foot.L':      (( 0.14,-0.05, -0.45), ( 0.14, 0.12, -0.48), 'lower_leg.L'),
    'upper_leg.R': ((-0.12, 0.00, -0.16), (-0.14, 0.00, -0.30), 'hips'),
    'lower_leg.R': ((-0.14, 0.00, -0.30), (-0.14, 0.00, -0.45), 'upper_leg.R'),
    'foot.R':      ((-0.14,-0.05, -0.45), (-0.14, 0.12, -0.48), 'lower_leg.R'),
}

arm_data = bpy.data.armatures.new("Rig")
arm_obj = bpy.data.objects.new("Rig", arm_data)
bpy.context.scene.collection.objects.link(arm_obj)
bpy.context.view_layer.objects.active = arm_obj
bpy.ops.object.mode_set(mode='EDIT')
ebones = {}
for name, (h, t, par) in BONES.items():
    eb = arm_data.edit_bones.new(name)
    eb.head = Vector(h)
    eb.tail = Vector(t)
    eb.use_connect = False
    ebones[name] = eb
for name, (_, _, par) in BONES.items():
    if par:
        ebones[name].parent = ebones[par]
bpy.ops.object.mode_set(mode='OBJECT')

# ---------------------------------------------------------------- skinning
SEG = {n: (Vector(h), Vector(t)) for n, (h, t, _) in BONES.items()}

def dist_seg(p, a, b):
    ab = b - a
    t = (p - a).dot(ab) / max(ab.length_squared, 1e-9)
    t = max(0.0, min(1.0, t))
    return (p - (a + ab * t)).length

LEG = ['hips', 'upper_leg.L', 'upper_leg.R', 'lower_leg.L',
       'lower_leg.R', 'foot.L', 'foot.R']
TORSO = ['hips', 'spine', 'head']

def allowed_for(x, y, z):
    if z < -0.05:
        return LEG
    if -0.05 <= z <= 0.13 and abs(x) > 0.18:
        s = 'L' if x > 0 else 'R'
        return ['upper_arm.' + s, 'lower_arm.' + s, 'hand.' + s, 'spine']
    return TORSO

EPS = 0.0025
groups = {n: mesh_obj.vertex_groups.new(name=n) for n in BONES}
mw = mesh_obj.matrix_world
for v in mesh_obj.data.vertices:
    p = mw @ v.co
    allowed = allowed_for(p.x, p.y, p.z)
    ws = []
    tot = 0.0
    for bn in allowed:
        d = dist_seg(p, *SEG[bn])
        w = 1.0 / (d * d + EPS)
        ws.append((bn, w))
        tot += w
    for bn, w in ws:
        w /= tot
        if w > 0.04:
            groups[bn].add([v.index], w, 'REPLACE')

mesh_obj.parent = arm_obj
mod = mesh_obj.modifiers.new("Armature", 'ARMATURE')
mod.object = arm_obj

# ---------------------------------------------------------------- animation
def make_action(name):
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    return act

def key_rot(act, bone, frame, rx, ry, rz):
    pb = arm_obj.pose.bones[bone]
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = (rx, ry, rz)
    pb.keyframe_insert("rotation_euler", frame=frame)

idle = make_action("idle")
idle.frame_start, idle.frame_end = 0, 48
for f in range(0, 49, 8):
    t = f / 48.0 * 2 * math.pi
    key_rot(idle, 'spine', f, 0.04 * math.sin(t), 0, 0)
    key_rot(idle, 'hips',  f, 0, 0, 0.06 * math.sin(t))
    key_rot(idle, 'head',  f, 0.03 * math.sin(t + 1), 0, 0)
    key_rot(idle, 'upper_arm.L', f, 0.02 * math.sin(t), 0, 0)
    key_rot(idle, 'upper_arm.R', f, 0.02 * math.sin(t), 0, 0)

walk = make_action("walk")
walk.frame_start, walk.frame_end = 0, 24
for f in range(0, 25, 4):
    t = f / 24.0 * 2 * math.pi
    s = math.sin(t)
    key_rot(walk, 'upper_leg.L', f,  0.5 * s, 0, 0)
    key_rot(walk, 'upper_leg.R', f, -0.5 * s, 0, 0)
    key_rot(walk, 'lower_leg.L', f, max(0.0, -0.6 * math.sin(t + 0.6)), 0, 0)
    key_rot(walk, 'lower_leg.R', f, max(0.0, -0.6 * math.sin(t + 0.6 + math.pi)), 0, 0)
    key_rot(walk, 'upper_arm.L', f, -0.4 * s, 0, 0)
    key_rot(walk, 'upper_arm.R', f,  0.4 * s, 0, 0)
    key_rot(walk, 'lower_arm.L', f, -0.3, 0, 0)
    key_rot(walk, 'lower_arm.R', f, -0.3, 0, 0)

attack = make_action("attack")
attack.frame_start, attack.frame_end = 0, 32
frames = [(0, 0.0, -0.3), (8, -1.3, -0.3), (16, 0.9, 0.2),
          (22, 0.6, 0.1), (32, 0.0, -0.3)]
for f, ra, la in frames:
    key_rot(attack, 'upper_arm.R', f, ra, 0, -0.4)
    key_rot(attack, 'lower_arm.R', f, la, 0, 0)
    key_rot(attack, 'hand.R', f, 0.2, 0, 0)
    key_rot(attack, 'spine', f, 0.15, 0, 0.2)
    key_rot(attack, 'hips', f, 0, 0, 0.1)

# Blender 4.4+/5.x uses slotted actions: f-curves live in layer strips'
# channelbags instead of on the action itself. Collect them defensively so
# this works on both API generations (and never crashes if not found).
def iter_fcurves(act):
    fcurves = getattr(act, "fcurves", None)
    if fcurves is not None:
        for fc in fcurves:
            yield fc
        return
    for layer in getattr(act, "layers", ()):
        for strip in getattr(layer, "strips", ()):
            for bag in getattr(strip, "channelbags", ()):
                for fc in bag.fcurves:
                    yield fc

# Make idle and walk loop seamlessly (their first/last keys already match,
# and Cycles modifiers keep them repeating in Blender as well).
for act in (idle, walk):
    for fc in iter_fcurves(act):
        m = fc.modifiers.new('CYCLES')
        m.mode_before = 'REPEAT'
        m.mode_after = 'REPEAT'

# NLA tracks so the glTF exporter writes one animation per action
arm_obj.animation_data_create()
for act in (idle, walk, attack):
    track = arm_obj.animation_data.nla_tracks.new()
    track.name = act.name
    strip = track.strips.new(act.name, 0, act)
    track.mute = False

# ---------------------------------------------------------------- export
bpy.context.scene.frame_start = 0
bpy.context.scene.frame_end = 48

kwargs = dict(
    filepath=OUTFILE,
    export_format='GLB',
    use_selection=False,
    export_yup=True,
    export_apply=False,
    export_skins=True,
    export_animations=True,
    export_nla_strips=True,
    export_force_sampling=True,
    export_image_format='AUTO',
)
try:
    bpy.ops.export_scene.gltf(**kwargs)
except TypeError:
    base = {k: v for k, v in kwargs.items()
            if k in ('filepath', 'export_format', 'use_selection',
                     'export_yup', 'export_apply', 'export_skins',
                     'export_animations', 'export_image_format')}
    bpy.ops.export_scene.gltf(**base)
