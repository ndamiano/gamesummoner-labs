import os
import math
import json
import struct
import bpy
from mathutils import Vector

MESH = os.environ["MESH"]
OUTFILE = os.path.join(os.environ["OUT"], "rigged.glb")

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

# animation_data must exist before actions/NLA can be attached
arm_obj.animation_data_create()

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

# ------------------------------------------------- joint axis calibration
bpy.context.view_layer.update()
REST = {n: arm_obj.pose.bones[n].tail.copy() for n in BONES}

def probe(bone, axis_idx, sign, mag=0.7):
    pb = arm_obj.pose.bones[bone]
    pb.rotation_mode = 'XYZ'
    e = [0.0, 0.0, 0.0]
    e[axis_idx] = sign * mag
    pb.rotation_euler = e
    bpy.context.view_layer.update()
    t = arm_obj.pose.bones[bone].tail.copy()
    pb.rotation_euler = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    return t

def sagittal_axis(bone, backward=False):
    best = None
    for ai in (0, 1, 2):
        for sg in (1, -1):
            d = probe(bone, ai, sg) - REST[bone]
            score = -d.y if backward else d.y
            if best is None or score > best[0]:
                best = (score, ai, sg)
    return best[1], best[2]

AX_SPINE = sagittal_axis('spine')
AX_HEAD = sagittal_axis('head')
AX_SHOULDER_L = sagittal_axis('upper_arm.L')
AX_SHOULDER_R = sagittal_axis('upper_arm.R')
AX_ELBOW_L = sagittal_axis('lower_arm.L')
AX_ELBOW_R = sagittal_axis('lower_arm.R')
AX_THIGH_L = sagittal_axis('upper_leg.L')
AX_THIGH_R = sagittal_axis('upper_leg.R')
AX_KNEE_L = sagittal_axis('lower_leg.L', backward=True)
AX_KNEE_R = sagittal_axis('lower_leg.R', backward=True)

def key_axis(act, bone, frame, ax, angle):
    ai, sg = ax
    pb = arm_obj.pose.bones[bone]
    pb.rotation_mode = 'XYZ'
    e = [0.0, 0.0, 0.0]
    e[ai] = sg * angle
    pb.rotation_euler = e
    pb.keyframe_insert("rotation_euler", frame=frame)

def key_euler(act, bone, frame, vec):
    pb = arm_obj.pose.bones[bone]
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = vec
    pb.keyframe_insert("rotation_euler", frame=frame)

# ---------------------------------------------------------------- animation
SLOTS = {}

def activate(act):
    ad = arm_obj.animation_data
    ad.action = act
    try:
        slots = act.slots
        if len(slots) == 0:
            slot = slots.new(name=arm_obj.name)
        else:
            slot = slots[0]
        ad.action_slot = slot
        SLOTS[act.name] = slot
    except Exception:
        pass

def make_action(name):
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    activate(act)
    return act

idle = make_action("idle")
idle.frame_start, idle.frame_end = 0, 48
for f in range(0, 49, 8):
    t = f / 48.0 * 2 * math.pi
    s = math.sin(t)
    key_axis(idle, 'spine', f, AX_SPINE, 0.05 * s)
    key_axis(idle, 'head', f, AX_HEAD, 0.04 * math.sin(t + 1.0))
    key_euler(idle, 'hips', f, (0.0, 0.0, 0.06 * math.sin(t)))
    key_axis(idle, 'upper_arm.L', f, AX_SHOULDER_L, 0.03 * s)
    key_axis(idle, 'upper_arm.R', f, AX_SHOULDER_R, 0.03 * s)

walk = make_action("walk")
walk.frame_start, walk.frame_end = 0, 24
for f in range(0, 25, 4):
    t = f / 24.0 * 2 * math.pi
    s = math.sin(t)
    key_axis(walk, 'upper_leg.L', f, AX_THIGH_L, 0.5 * s)
    key_axis(walk, 'upper_leg.R', f, AX_THIGH_R, -0.5 * s)
    key_axis(walk, 'lower_leg.L', f, AX_KNEE_L, max(0.0, -0.6 * math.sin(t + 0.6)))
    key_axis(walk, 'lower_leg.R', f, AX_KNEE_R, max(0.0, -0.6 * math.sin(t + 0.6 + math.pi)))
    key_axis(walk, 'upper_arm.L', f, AX_SHOULDER_L, -0.4 * s)
    key_axis(walk, 'upper_arm.R', f, AX_SHOULDER_R, 0.4 * s)
    key_axis(walk, 'lower_arm.L', f, AX_ELBOW_L, 0.3)
    key_axis(walk, 'lower_arm.R', f, AX_ELBOW_R, 0.3)

attack = make_action("attack")
attack.frame_start, attack.frame_end = 0, 32
seq = [(0, 0.0, -0.3), (8, -1.2, -0.4), (16, 1.1, 0.9),
       (22, 0.7, 0.6), (32, 0.0, -0.3)]
for f, ua, la in seq:
    key_axis(attack, 'upper_arm.R', f, AX_SHOULDER_R, ua)
    key_axis(attack, 'lower_arm.R', f, AX_ELBOW_R, la)
    key_euler(attack, 'spine', f, (0.0, 0.15, 0.2))
    key_euler(attack, 'hips', f, (0.0, 0.0, 0.1))
    key_euler(attack, 'hand.R', f, (0.2, 0.0, 0.0))

# Blender 4.4+/5.x slotted actions: f-curves live in layer/channelbags.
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

for act in (idle, walk, attack):
    for fc in iter_fcurves(act):
        m = fc.modifiers.new('CYCLES')
        m.mode_before = 'REPEAT'
        m.mode_after = 'REPEAT'

# One NLA track/strip per animation so the exporter can name them properly.
ad = arm_obj.animation_data
ad.action = None
for act in (idle, walk, attack):
    track = ad.nla_tracks.new()
    track.name = act.name
    try:
        strip = track.strips.new(act.name, 0, act)
        slot = SLOTS.get(act.name)
        if slot is not None:
            try:
                strip.action_slot = slot
            except Exception:
                pass
    except Exception:
        pass

# ---------------------------------------------------------------- export
scene = bpy.context.scene
scene.render.fps = 24
scene.frame_start = 0
scene.frame_end = 48

def glb_anim_names(path):
    with open(path, 'rb') as fh:
        data = fh.read()
    off = 12
    while off + 8 <= len(data):
        clen, ctype = struct.unpack_from('<II', data, off)
        off += 8
        if ctype == 0x4E4F534A:  # JSON chunk
            js = json.loads(data[off:off + clen].decode('utf-8'))
            return [a.get('name', '') for a in js.get('animations', [])]
        off += clen
    return []

GLTF_PROPS = {p.identifier for p in bpy.ops.export_scene.gltf.get_rna_type().properties}

def export_with(extra):
    kw = dict(
        filepath=OUTFILE,
        export_format='GLB',
        use_selection=False,
        export_yup=True,
        export_apply=False,
        export_skins=True,
        export_animations=True,
        export_force_sampling=True,
        export_image_format='AUTO',
        export_frame_range=True,
        export_frame_step=1,
    )
    kw.update(extra)
    kw = {k: v for k, v in kw.items() if k in GLTF_PROPS}
    bpy.ops.export_scene.gltf(**kw)
    return glb_anim_names(OUTFILE)

WANT = {'idle', 'walk', 'attack'}
candidates = [
    {'export_animation_mode': 'NLA_TRACKS'},
    {'export_animation_mode': 'ACTIONS'},
    {'export_nla_strips': True},
    {},
]
for extra in candidates:
    try:
        names = export_with(extra)
    except Exception:
        continue
    if len(names) == 3 and set(names) == WANT:
        break
