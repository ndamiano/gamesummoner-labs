# Blender 5.1 headless: low-poly cartoon astronaut -> astronaut.glb
# Run: blender -b --factory-startup --python script.py   (env OUT must be set)

import os
import bpy
from mathutils import Vector, Matrix, Quaternion

OUT_PATH = os.path.join(os.environ["OUT"], "astronaut.glb")

# ------------------------------------------------------------------ scene
scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 48
scene.render.fps = 24

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()

# ------------------------------------------------------------------ materials
def make_mat(name, color, roughness=0.6):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
    return m

MAT_WHITE  = make_mat("SuitWhite",    (0.92, 0.92, 0.92), 0.55)
MAT_ORANGE = make_mat("SafetyOrange", (1.00, 0.30, 0.02), 0.50)
MAT_YELLOW = make_mat("HiVisYellow",  (1.00, 0.85, 0.05), 0.40)
MAT_DARK   = make_mat("VisorGlass",   (0.01, 0.01, 0.02), 0.12)
MAT_GREY   = make_mat("BrushHandle",  (0.75, 0.75, 0.78), 0.50)

# ------------------------------------------------------------------ mesh parts
# Character faces -Y, right side is -X, feet on z = 0, ~1.8 units tall.
parts = []

def finish_part(obj, bone, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    vg = obj.vertex_groups.new(name=bone)
    vg.add(list(range(len(obj.data.vertices))), 1.0, 'REPLACE')
    parts.append(obj)
    return obj

def add_cube(name, loc, size, bone, mat):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    return finish_part(o, bone, mat)

def add_ico(name, loc, radius, subdivisions, bone, mat, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_icosphere_add(subdivisions=subdivisions, radius=radius, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    return finish_part(o, bone, mat)

def add_cyl(name, loc, radius, depth, verts, bone, mat):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc)
    o = bpy.context.active_object
    o.name = name
    return finish_part(o, bone, mat)

# body
add_cube("pelvis",      (0, 0, 0.64),        (0.42, 0.32, 0.18), "hips",   MAT_WHITE)
add_cube("torso",       (0, 0, 0.95),        (0.46, 0.34, 0.44), "spine",  MAT_WHITE)
add_cube("chest_panel", (0, -0.19, 1.02),    (0.22, 0.05, 0.16), "spine",  MAT_ORANGE)
add_cube("backpack",    (0, 0.24, 0.98),     (0.34, 0.14, 0.40), "spine",  MAT_WHITE)
add_cyl("neck",         (0, 0, 1.15),        0.10, 0.14, 12,     "spine",  MAT_WHITE)

# big helmet, dark visor, hi-vis band
add_ico("helmet",      (0, 0, 1.45), 0.34, 2, "head", MAT_WHITE)
add_ico("visor",       (0, -0.14, 1.45), 0.27, 1, "head", MAT_DARK, scale=(1.0, 0.9, 1.0))
add_cyl("helmet_band", (0, 0, 1.62), 0.325, 0.08, 16, "head", MAT_YELLOW)

# chunky short limbs (right side = -X, left side = +X)
for s, side in ((-1, "R"), (1, "L")):
    add_cube(f"shoulder_{side}",  (s * 0.300, 0, 1.14), (0.20, 0.24, 0.14), "spine",        MAT_ORANGE)
    add_cube(f"upper_arm_{side}", (s * 0.315, 0, 0.98), (0.13, 0.13, 0.26), f"upper_arm.{side}", MAT_WHITE)
    add_cube(f"lower_arm_{side}", (s * 0.335, 0, 0.75), (0.12, 0.12, 0.24), f"lower_arm.{side}", MAT_WHITE)
    add_cube(f"hand_{side}",      (s * 0.340, 0, 0.60), (0.12, 0.12, 0.10), f"hand.{side}", MAT_WHITE)
    add_cube(f"upper_leg_{side}", (s * 0.140, 0, 0.48), (0.15, 0.15, 0.26), f"upper_leg.{side}", MAT_WHITE)
    add_cube(f"lower_leg_{side}", (s * 0.140, 0, 0.25), (0.13, 0.13, 0.24), f"lower_leg.{side}", MAT_WHITE)
    add_cube(f"boot_{side}",      (s * 0.140, -0.04, 0.08), (0.17, 0.26, 0.16), f"foot.{side}", MAT_ORANGE)

# toothbrush held in the right hand (-X side)
add_cube("brush_handle", (-0.34, -0.100, 0.585), (0.035, 0.16, 0.035), "hand.R", MAT_GREY)
add_cube("brush_head",   (-0.34, -0.215, 0.585), (0.050, 0.07, 0.045), "hand.R", MAT_YELLOW)

# join everything into one skinned mesh
bpy.ops.object.select_all(action='DESELECT')
for o in parts:
    o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join()
mesh = bpy.context.view_layer.objects.active
mesh.name = "Astronaut"
mesh.data.name = "Astronaut"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# ------------------------------------------------------------------ armature
arm_data = bpy.data.armatures.new("AstronautSkeleton")
arm = bpy.data.objects.new("AstronautRig", arm_data)
scene.collection.objects.link(arm)

bpy.ops.object.select_all(action='DESELECT')
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT')

eb = arm_data.edit_bones

def add_bone(name, head, tail, parent=None, connect=False):
    b = eb.new(name)
    b.head = head
    b.tail = tail
    if parent is not None:
        b.parent = eb[parent]
        b.use_connect = connect
    return b

add_bone("hips",  (0, 0, 0.62), (0, 0, 0.78))
add_bone("spine", (0, 0, 0.78), (0, 0, 1.15), "hips", True)
add_bone("head",  (0, 0, 1.15), (0, 0, 1.79), "spine", True)
for s, side in ((-1, "R"), (1, "L")):
    add_bone(f"upper_arm.{side}", (s * 0.30, 0, 1.10), (s * 0.33, 0, 0.86), "spine")
    add_bone(f"lower_arm.{side}", (s * 0.33, 0, 0.86), (s * 0.34, 0, 0.64), f"upper_arm.{side}", True)
    add_bone(f"hand.{side}",      (s * 0.34, 0, 0.64), (s * 0.345, 0, 0.56), f"lower_arm.{side}", True)
    add_bone(f"upper_leg.{side}", (s * 0.14, 0, 0.60), (s * 0.14, 0, 0.36), "hips")
    add_bone(f"lower_leg.{side}", (s * 0.14, 0, 0.36), (s * 0.14, 0, 0.14), f"upper_leg.{side}", True)
    add_bone(f"foot.{side}",      (s * 0.14, 0, 0.14), (s * 0.14, -0.17, 0.13), f"lower_leg.{side}", True)

bpy.ops.object.mode_set(mode='OBJECT')

# skin the mesh to the armature (rigid parts, every vertex on one bone)
mesh.parent = arm
arm_mod = mesh.modifiers.new(name="Armature", type='ARMATURE')
arm_mod.object = arm

# ------------------------------------------------------------------ animation helpers
arm.animation_data_create()
pb = {b.name: arm.pose.bones[b.name] for b in arm_data.bones}
for b in pb.values():
    b.rotation_mode = 'QUATERNION'

def rotq(axis, angle):
    return Matrix.Rotation(angle, 4, axis).to_quaternion()

def local_q(bone, world_quat, parent_delta=None):
    """Local quaternion that produces world_quat on this bone
    (parent_delta = constant world-space delta rotation of the parent)."""
    R0 = bone.bone.matrix_local.to_quaternion()
    if parent_delta is None:
        return R0.conjugated() @ world_quat
    return R0.conjugated() @ parent_delta.conjugated() @ world_quat

def key_rot(bone, q, frame, sign_store):
    name = bone.name
    if name in sign_store and q.dot(sign_store[name]) < 0.0:
        q = Quaternion((-q.w, -q.x, -q.y, -q.z))
    sign_store[name] = q
    bone.rotation_quaternion = q
    bone.keyframe_insert("rotation_quaternion", frame=frame)

def key_loc(bone, world_offset, frame):
    R0 = bone.bone.matrix_local.to_quaternion()
    bone.location = R0.conjugated() @ Vector(world_offset)
    bone.keyframe_insert("location", frame=frame)

# ------------------------------------------------------------------ idle: breathing + slight sway
def anim_idle():
    act = bpy.data.actions.new("idle")
    arm.animation_data.action = act
    store = {}

    for f, a in [(1, 0.0), (24, -0.06), (48, 0.0)]:                      # breathing
        key_rot(pb["spine"], local_q(pb["spine"], rotq('X', a)), f, store)
        key_rot(pb["head"], local_q(pb["head"], rotq('X', -0.5 * a)), f, store)

    for f, a in [(1, 0.0), (12, 0.06), (24, 0.0), (36, -0.06), (48, 0.0)]:  # sway
        key_rot(pb["hips"], local_q(pb["hips"], rotq('Z', a)), f, store)

    for f, t in [(1, (0.0, 0.0, 0.0)), (12, (0.015, 0.005, 0.0)),
                 (24, (0.0, 0.0, 0.012)), (36, (-0.015, 0.005, 0.0)),
                 (48, (0.0, 0.0, 0.0))]:
        key_loc(pb["hips"], t, f)

    for side in ('L', 'R'):
        b = pb[f"upper_arm.{side}"]
        for f, a in [(1, 0.0), (24, -0.05), (48, 0.0)]:
            key_rot(b, local_q(b, rotq('X', a)), f, store)

# ------------------------------------------------------------------ hop: crouch, slow float with tucked legs, soft landing
def anim_hop():
    act = bpy.data.actions.new("hop")
    arm.animation_data.action = act
    store = {}

    for f, z in [(1, 0.0), (8, -0.12), (12, -0.10), (20, 0.15), (28, 0.32),
                 (36, 0.15), (42, -0.05), (46, -0.02), (48, 0.0)]:
        key_loc(pb["hips"], (0.0, 0.0, z), f)

    legs = {
        'upper_leg': [(1, 0.0), (8, -0.35), (12, -0.35), (28, -1.10), (42, -0.30), (46, -0.10), (48, 0.0)],
        'lower_leg': [(1, 0.0), (8, 0.70), (12, 0.70), (28, 1.50), (42, 0.60), (46, 0.20), (48, 0.0)],
        'foot':      [(1, 0.0), (8, -0.35), (12, -0.35), (28, -0.40), (42, -0.25), (46, -0.10), (48, 0.0)],
    }
    for bn, ks in legs.items():
        for side in ('L', 'R'):
            b = pb[f"{bn}.{side}"]
            for f, a in ks:
                key_rot(b, local_q(b, rotq('X', a)), f, store)

    for f, a in [(1, 0.0), (8, 0.22), (12, 0.22), (28, 0.05), (42, 0.18), (48, 0.0)]:
        key_rot(pb["spine"], local_q(pb["spine"], rotq('X', a)), f, store)

    for side in ('L', 'R'):
        b = pb[f"upper_arm.{side}"]
        for f, a in [(1, 0.0), (8, -0.10), (28, -0.70), (42, -0.10), (48, 0.0)]:
            key_rot(b, local_q(b, rotq('X', a)), f, store)

# ------------------------------------------------------------------ sweep: right arm sweeps the toothbrush side to side
def anim_sweep():
    act = bpy.data.actions.new("sweep")
    arm.animation_data.action = act
    store = {}

    up_delta = rotq('X', -0.9)     # upper arm raised/forward
    bent = rotq('X', -1.8)         # forearm horizontal, in front of the body

    for f in (1, 48):
        key_rot(pb["upper_arm.R"], local_q(pb["upper_arm.R"], up_delta), f, store)

    sweep_keys = [(1, 0.0), (13, 0.7), (25, 0.0), (37, -0.7), (48, 0.0)]
    for f, a in sweep_keys:
        w = rotq('Z', a) @ bent                       # sweep about the vertical axis
        key_rot(pb["lower_arm.R"], local_q(pb["lower_arm.R"], w, up_delta), f, store)
        key_rot(pb["spine"], local_q(pb["spine"], rotq('Z', -0.15 * a)), f, store)

    for f in (1, 48):                                # left arm holds a slight bend
        key_rot(pb["upper_arm.L"], local_q(pb["upper_arm.L"], rotq('X', -0.15)), f, store)

anim_idle()
anim_hop()
anim_sweep()

# ------------------------------------------------------------------ NLA tracks (exported as the three glTF animations)
def bind_action(act):
    """Handle the 4.4+ action-slot system; return the slot holding the keys."""
    ad = arm.animation_data
    if not hasattr(act, "slots"):
        return None
    if len(act.slots) == 0:
        try:
            act.slots.new(id_type='OBJECT', name=arm.name)
        except Exception:
            try:
                act.slots.new(arm.name, 'OBJECT')
            except Exception:
                pass
    slot = act.slots[0] if len(act.slots) else None
    try:
        for s in act.slots:
            for layer in act.layers:
                for lstrip in layer.strips:
                    cb = lstrip.channelbag(s)
                    if cb is not None and len(cb.fcurves) > 0:
                        slot = s
                        break
    except Exception:
        pass
    if slot is not None:
        try:
            ad.action_slot = slot
        except Exception:
            pass
    return slot

def push_strip(name, act):
    act.frame_start = 1
    act.frame_end = 48
    slot = bind_action(act)
    track = arm.animation_data.nla_tracks.new()
    track.name = name
    try:
        strip = track.strips.new(name, 1, act)
    except TypeError:
        strip = track.strips.new(name, 1)
        strip.action = act
    strip.name = name
    if slot is not None and hasattr(strip, "action_slot"):
        try:
            strip.action_slot = slot
        except Exception:
            pass

for name in ("idle", "hop", "sweep"):
    push_strip(name, bpy.data.actions[name])
arm.animation_data.action = None

# ------------------------------------------------------------------ export GLB
bpy.ops.object.select_all(action='DESELECT')
arm.select_set(True)
mesh.select_set(True)
bpy.context.view_layer.objects.active = arm

props = bpy.ops.export_scene.gltf.get_rna_type().properties
kw = dict(filepath=OUT_PATH, export_format='GLB', export_animations=True, use_selection=True)
if 'export_animation_mode' in props:
    ids = [i.identifier for i in props['export_animation_mode'].enum_items]
    for cand in ('NLA_TRACKS', 'NLA', 'TRACKS'):
        if cand in ids:
            kw['export_animation_mode'] = cand
            break
if 'export_nla_strips' in props and 'export_animation_mode' not in kw:
    kw['export_nla_strips'] = True
if 'export_force_sampling' in props:
    kw['export_force_sampling'] = True

bpy.ops.export_scene.gltf(**kw)
print("Wrote", OUT_PATH)
