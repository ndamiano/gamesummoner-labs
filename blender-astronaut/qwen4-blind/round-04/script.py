import bpy
import math
import os
from mathutils import Vector

# =============================================================================
# Output
# =============================================================================
OUT = os.environ["OUT"]
OUT_FILE = os.path.join(OUT, "astronaut.glb")
os.makedirs(OUT, exist_ok=True)

# =============================================================================
# Clean the factory scene
# =============================================================================
try:
    bpy.ops.object.mode_set(mode='OBJECT')
except Exception:
    pass
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.armatures,
             bpy.data.actions, bpy.data.objects):
    for item in list(coll):
        try:
            coll.remove(item)
        except Exception:
            pass

scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 97
scene.render.fps = 24
FRAME_START = 1
FRAME_END = 97

# =============================================================================
# Materials (plain base colours, no textures)
# =============================================================================
def make_mat(name, rgba, rough=0.65):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = rgba
    nt = getattr(mat, "node_tree", None)
    if nt is None:
        try:
            mat.use_nodes = True
            nt = mat.node_tree
        except Exception:
            nt = None
    if nt is not None:
        bsdf = nt.nodes.get("Principled BSDF")
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = rgba
            try:
                bsdf.inputs["Roughness"].default_value = rough
            except Exception:
                pass
    return mat

MAT_WHITE  = make_mat("SuitWhite",    (0.93, 0.93, 0.92, 1.0), 0.55)
MAT_ORANGE = make_mat("SafetyOrange", (1.00, 0.38, 0.02, 1.0), 0.50)
MAT_YELLOW = make_mat("HiVisYellow",  (0.95, 0.86, 0.02, 1.0), 0.45)
MAT_DARK   = make_mat("VisorGlass",   (0.035, 0.035, 0.06, 1.0), 0.12)
MAT_BRUSH  = make_mat("BrushWhite",   (0.96, 0.96, 0.96, 1.0), 0.40)

# =============================================================================
# Armature definition  (faces -Y, right side = +X, ~1.8 units tall)
# =============================================================================
BONES = {
    "hips":        ((0.00, 0, 0.80), (0.00, 0, 0.95), None),
    "spine":       ((0.00, 0, 0.95), (0.00, 0, 1.30), "hips"),
    "head":        ((0.00, 0, 1.30), (0.00, 0, 1.45), "spine"),

    "upper_arm_r": ((0.300, 0, 1.24), (0.325, 0, 1.00), "spine"),
    "lower_arm_r": ((0.325, 0, 1.00), (0.330, 0, 0.78), "upper_arm_r"),
    "hand_r":      ((0.330, 0, 0.78), (0.330, 0, 0.68), "lower_arm_r"),

    "upper_arm_l": ((-0.300, 0, 1.24), (-0.325, 0, 1.00), "spine"),
    "lower_arm_l": ((-0.325, 0, 1.00), (-0.330, 0, 0.78), "upper_arm_l"),
    "hand_l":      ((-0.330, 0, 0.78), (-0.330, 0, 0.68), "lower_arm_l"),

    "upper_leg_r": ((0.14, 0, 0.80), (0.14, 0, 0.46), "hips"),
    "lower_leg_r": ((0.14, 0, 0.46), (0.14, 0, 0.12), "upper_leg_r"),
    "foot_r":      ((0.14, 0, 0.12), (0.14, -0.14, 0.04), "lower_leg_r"),

    "upper_leg_l": ((-0.14, 0, 0.80), (-0.14, 0, 0.46), "hips"),
    "lower_leg_l": ((-0.14, 0, 0.46), (-0.14, 0, 0.12), "upper_leg_l"),
    "foot_l":      ((-0.14, 0, 0.12), (-0.14, -0.14, 0.04), "lower_leg_l"),
}

bpy.ops.object.armature_add(enter_editmode=True, location=(0, 0, 0))
arm_obj = bpy.context.active_object
arm_obj.name = "AstronautRig"
arm_data = arm_obj.data
arm_data.name = "AstronautRig"

ebones = arm_data.edit_bones
for b in list(ebones):
    ebones.remove(b)
for name, (head, tail, parent) in BONES.items():
    eb = ebones.new(name)
    eb.head = Vector(head)
    eb.tail = Vector(tail)
    eb.roll = 0.0
    if parent is not None:
        eb.parent = ebones[parent]
        eb.use_connect = False

bpy.ops.object.mode_set(mode='OBJECT')
bpy.context.view_layer.update()

# =============================================================================
# Map world-axis rotations onto each bone's local euler axes
# =============================================================================
WORLD_AXES = (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
AXIS_MAP = {}
for name in BONES:
    b = arm_data.bones.get(name)
    if b is None:
        continue
    m = b.matrix_local.to_3x3()
    cols = [m.col[0].normalized(), m.col[1].normalized(), m.col[2].normalized()]
    d = {}
    for wi, wv in enumerate(WORLD_AXES):
        best_li, best_dot = 0, -1.0
        for li in range(3):
            dot = abs(cols[li].dot(wv))
            if dot > best_dot:
                best_dot, best_li = dot, li
        sign = 1.0 if cols[best_li].dot(wv) >= 0.0 else -1.0
        d[wi] = (best_li, sign)
    AXIS_MAP[name] = d


def reset_pose():
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = 'XYZ'
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)


def set_rot_world(pb, wx=0.0, wy=0.0, wz=0.0):
    e = [0.0, 0.0, 0.0]
    d = AXIS_MAP.get(pb.name)
    if d is not None:
        for wi, ang in enumerate((wx, wy, wz)):
            if abs(ang) < 1e-9:
                continue
            li, s = d[wi]
            e[li] = math.radians(ang) * s
    pb.rotation_euler = e


def set_loc_world(pb, dx, dy, dz):
    m = arm_data.bones[pb.name].matrix_local.to_3x3()
    pb.location = m.inverted() @ Vector((dx, dy, dz))


def apply_frame(entries):
    reset_pose()
    for bname, spec in entries.items():
        pb = arm_obj.pose.bones.get(bname)
        if pb is None:
            continue
        kind = spec[0]
        if kind in ('rot', 'both') and spec[1] is not None:
            set_rot_world(pb, *spec[1])
        if kind in ('loc', 'both') and spec[2] is not None:
            set_loc_world(pb, *spec[2])


def R(wx=0.0, wy=0.0, wz=0.0):
    return ('rot', (wx, wy, wz), None)


def L(dx, dy, dz):
    return ('loc', None, (dx, dy, dz))


def RL(rot, loc):
    return ('both', rot, loc)

# =============================================================================
# Primitive helpers for the mesh
# =============================================================================
parts = []


def _finish(obj, name, mat, bone, scale=None):
    obj.name = name
    if scale is not None:
        obj.scale = scale
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    vg = obj.vertex_groups.new(name=bone)
    vg.add(list(range(len(obj.data.vertices))), 1.0, 'REPLACE')
    parts.append(obj)
    return obj


def cube(name, loc, scale, mat, bone, rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    return _finish(bpy.context.active_object, name, mat, bone)


def cyl(name, loc, radius, depth, mat, bone, rot=(0.0, 0.0, 0.0), verts=12):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth,
                                        location=loc, rotation=rot)
    return _finish(bpy.context.active_object, name, mat, bone)


def sphere(name, loc, radius, mat, bone, scale=(1.0, 1.0, 1.0), seg=16, ring=8):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring,
                                         radius=radius, location=loc)
    return _finish(bpy.context.active_object, name, mat, bone, scale)


def torus(name, loc, major, minor, mat, bone, maj=18, mino=6):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor,
                                     location=loc, major_segments=maj,
                                     minor_segments=mino)
    return _finish(bpy.context.active_object, name, mat, bone)

# =============================================================================
# Build the astronaut mesh  (chunky, readable, big helmet, short limbs)
# =============================================================================
cube("Pelvis",   (0, 0, 0.86),    (0.31, 0.23, 0.17), MAT_WHITE, "hips")
cube("Torso",    (0, 0, 1.11),    (0.33, 0.24, 0.24), MAT_WHITE, "spine")
cyl("Neck",      (0, 0, 1.32),    0.10, 0.14, MAT_WHITE, "spine")
cube("Backpack", (0, 0.18, 1.13), (0.25, 0.14, 0.26), MAT_WHITE, "spine")
cube("ChestPanel", (0, -0.125, 1.16), (0.21, 0.06, 0.17), MAT_ORANGE, "spine")

sphere("Helmet", (0, 0, 1.57), 0.285, MAT_WHITE, "head", seg=16, ring=8)
sphere("Visor",  (0, -0.20, 1.57), 0.21, MAT_DARK, "head",
       scale=(1.12, 0.50, 0.82), seg=16, ring=8)
torus("HelmetBand", (0, 0, 1.57), 0.29, 0.034, MAT_YELLOW, "head")

for s, side in ((1.0, "r"), (-1.0, "l")):
    cube("ShoulderPad_" + side, (0.325 * s, 0, 1.235), (0.16, 0.16, 0.12),
         MAT_ORANGE, "spine")
    cyl("UpperArm_" + side, (0.3125 * s, 0, 1.12), 0.082, 0.28, MAT_WHITE,
        "upper_arm_" + side)
    cyl("LowerArm_" + side, (0.3275 * s, 0, 0.89), 0.068, 0.26, MAT_WHITE,
        "lower_arm_" + side)
    cube("Hand_" + side, (0.33 * s, 0, 0.735), (0.10, 0.10, 0.12),
         MAT_WHITE, "hand_" + side)

for s, side in ((1.0, "r"), (-1.0, "l")):
    cyl("UpperLeg_" + side, (0.14 * s, 0, 0.63), 0.102, 0.38, MAT_WHITE,
        "upper_leg_" + side)
    cyl("LowerLeg_" + side, (0.14 * s, 0, 0.29), 0.086, 0.38, MAT_WHITE,
        "lower_leg_" + side)
    cube("Boot_" + side, (0.14 * s, -0.03, 0.06), (0.14, 0.20, 0.13),
         MAT_ORANGE, "foot_" + side)

cyl("BrushHandle", (0.33, -0.08, 0.735), 0.018, 0.22, MAT_BRUSH, "hand_r",
    rot=(math.radians(90.0), 0.0, 0.0), verts=8)
cube("BrushHead", (0.33, -0.205, 0.735), (0.034, 0.058, 0.034), MAT_YELLOW, "hand_r")

# =============================================================================
# Join into one skinned mesh
# =============================================================================
bpy.ops.object.select_all(action='DESELECT')
for p in parts:
    p.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join()

mesh = bpy.context.active_object
mesh.name = "Astronaut"
mesh.data.name = "Astronaut"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

arm_mod = mesh.modifiers.new(name="Armature", type='ARMATURE')
arm_mod.object = arm_obj
mesh.parent = arm_obj

# =============================================================================
# Animation key data
# =============================================================================
NEUTRAL = {
    "hips": R(0, 0, 0), "spine": R(0, 0, 0), "head": R(0, 0, 0),
    "upper_arm_r": R(0, 0, 0), "lower_arm_r": R(0, 0, 0), "hand_r": R(0, 0, 0),
    "upper_arm_l": R(0, 0, 0), "lower_arm_l": R(0, 0, 0), "hand_l": R(0, 0, 0),
    "upper_leg_r": R(0, 0, 0), "lower_leg_r": R(0, 0, 0), "foot_r": R(0, 0, 0),
    "upper_leg_l": R(0, 0, 0), "lower_leg_l": R(0, 0, 0), "foot_l": R(0, 0, 0),
}

# --- idle: breathing + slight sway -----------------------------------------
IDLE = [
    (1, dict(NEUTRAL)),
    (25, {
        "hips": RL((0, 0, 1.5), (0, 0, 0.012)),
        "spine": R(-2.0, 0, 1.5), "head": R(1.5, 0, -1.5),
        "upper_arm_r": R(0, 0, -3.5), "upper_arm_l": R(0, 0, 3.5),
        "lower_arm_r": R(-1.5, 0, 0), "lower_arm_l": R(-1.5, 0, 0),
    }),
    (49, {
        "hips": RL((0, 0, 0), (0, 0, -0.008)),
        "spine": R(1.2, 0, 0), "head": R(-1.0, 0, 0),
        "upper_arm_r": R(0, 0, 0), "upper_arm_l": R(0, 0, 0),
    }),
    (73, {
        "hips": RL((0, 0, -1.5), (0, 0, 0.012)),
        "spine": R(-2.0, 0, -1.5), "head": R(1.5, 0, 1.5),
        "upper_arm_r": R(0, 0, 3.5), "upper_arm_l": R(0, 0, -3.5),
        "lower_arm_r": R(-1.5, 0, 0), "lower_arm_l": R(-1.5, 0, 0),
    }),
    (97, dict(NEUTRAL)),
]

# --- hop: crouch, low-gravity float rise (legs tucked), soft landing -------
HOP = [
    (1, dict(NEUTRAL)),
    (13, {
        "hips": RL((0, 0, 0), (0, 0, -0.08)),
        "spine": R(-8, 0, 0), "head": R(5, 0, 0),
        "upper_leg_r": R(-20, 0, 0), "lower_leg_r": R(48, 0, 0), "foot_r": R(-26, 0, 0),
        "upper_leg_l": R(-20, 0, 0), "lower_leg_l": R(48, 0, 0), "foot_l": R(-26, 0, 0),
        "upper_arm_r": R(16, 0, -5), "upper_arm_l": R(16, 0, 5),
        "lower_arm_r": R(10, 0, 0), "lower_arm_l": R(10, 0, 0),
    }),
    (21, {
        "hips": RL((0, 0, 0), (0, 0, -0.02)),
        "spine": R(-4, 0, 0),
        "upper_leg_r": R(-8, 0, 0), "lower_leg_r": R(20, 0, 0), "foot_r": R(-10, 0, 0),
        "upper_leg_l": R(-8, 0, 0), "lower_leg_l": R(20, 0, 0), "foot_l": R(-10, 0, 0),
        "upper_arm_r": R(-6, 0, -5), "upper_arm_l": R(-6, 0, 5),
    }),
    (33, {
        "hips": RL((0, 0, 0), (0, 0, 0.20)),
        "spine": R(-3, 0, 0), "head": R(-3, 0, 0),
        "upper_leg_r": R(-30, 0, 0), "lower_leg_r": R(55, 0, 0), "foot_r": R(-22, 0, 0),
        "upper_leg_l": R(-30, 0, 0), "lower_leg_l": R(55, 0, 0), "foot_l": R(-22, 0, 0),
        "upper_arm_r": R(-30, 0, -8), "upper_arm_l": R(-30, 0, 8),
        "lower_arm_r": R(-10, 0, 0), "lower_arm_l": R(-10, 0, 0),
    }),
    (55, {
        "hips": RL((0, 0, 0), (0, 0, 0.30)),
        "spine": R(-2, 0, 0), "head": R(-2, 0, 0),
        "upper_leg_r": R(-48, 0, 0), "lower_leg_r": R(78, 0, 0), "foot_r": R(-30, 0, 0),
        "upper_leg_l": R(-48, 0, 0), "lower_leg_l": R(78, 0, 0), "foot_l": R(-30, 0, 0),
        "upper_arm_r": R(-34, 0, -14), "upper_arm_l": R(-34, 0, 14),
        "lower_arm_r": R(-14, 0, 0), "lower_arm_l": R(-14, 0, 0),
    }),
    (77, {
        "hips": RL((0, 0, 0), (0, 0, 0.12)),
        "upper_leg_r": R(-20, 0, 0), "lower_leg_r": R(34, 0, 0), "foot_r": R(-14, 0, 0),
        "upper_leg_l": R(-20, 0, 0), "lower_leg_l": R(34, 0, 0), "foot_l": R(-14, 0, 0),
        "upper_arm_r": R(-16, 0, -8), "upper_arm_l": R(-16, 0, 8),
    }),
    (87, {
        "hips": RL((0, 0, 0), (0, 0, -0.07)),
        "spine": R(-6, 0, 0), "head": R(4, 0, 0),
        "upper_leg_r": R(-22, 0, 0), "lower_leg_r": R(50, 0, 0), "foot_r": R(-28, 0, 0),
        "upper_leg_l": R(-22, 0, 0), "lower_leg_l": R(50, 0, 0), "foot_l": R(-28, 0, 0),
        "upper_arm_r": R(8, 0, -5), "upper_arm_l": R(8, 0, 5),
    }),
    (93, {
        "hips": RL((0, 0, 0), (0, 0, -0.02)),
        "spine": R(-2, 0, 0),
        "upper_leg_r": R(-8, 0, 0), "lower_leg_r": R(18, 0, 0), "foot_r": R(-8, 0, 0),
        "upper_leg_l": R(-8, 0, 0), "lower_leg_l": R(18, 0, 0), "foot_l": R(-8, 0, 0),
    }),
    (97, dict(NEUTRAL)),
]

# --- sweep: right arm sweeps the toothbrush side to side in front ----------
def sweep_key(sw):  # sw in -1..1
    return {
        "upper_arm_r": R(-38, sw * 30, 0),
        "lower_arm_r": R(-34, sw * 12, 0),
        "hand_r":      R(0, sw * 10, 0),
        "spine":       R(0, 0, -sw * 8),
        "head":        R(0, 0, -sw * 5),
    }

SWEEP = [
    (1,  sweep_key(0)),
    (13, sweep_key(1)),
    (25, sweep_key(0)),
    (37, sweep_key(-1)),
    (49, sweep_key(0)),
    (61, sweep_key(1)),
    (73, sweep_key(0)),
    (85, sweep_key(-1)),
    (97, sweep_key(0)),
]

ANIM_KEYS = [("idle", IDLE), ("hop", HOP), ("sweep", SWEEP)]

# =============================================================================
# Animation data plumbing (works with legacy and slotted/layered actions)
# =============================================================================
if arm_obj.animation_data is None:
    arm_obj.animation_data_create()
ad = arm_obj.animation_data

_BAG_CACHE = {}


def find_bag_collection(action):
    frontier = [action]
    for _ in range(5):
        nxt = []
        for obj in frontier:
            col = getattr(obj, "channelbags", None)
            if col is not None and hasattr(col, "new"):
                return col
            for attr in ("layers", "strips", "bags"):
                c = getattr(obj, attr, None)
                if c is None:
                    continue
                try:
                    nxt.extend(list(c))
                except Exception:
                    pass
        if not nxt:
            break
        frontier = nxt
    return None


def slot_for(action):
    try:
        slots = action.slots
    except Exception:
        return None
    try:
        if len(slots) > 0:
            return slots[0]
    except Exception:
        return None
    for kwargs in ({"type": 'OBJECT', "name_override": arm_obj.name},
                   {"type": 'OBJECT'},
                   {}):
        try:
            return slots.new(**kwargs)
        except Exception:
            continue
    return None


def ensure_bag(action, slot):
    key = action.name
    if key in _BAG_CACHE:
        return _BAG_CACHE[key]
    col = find_bag_collection(action)
    if col is None:
        try:
            layers = action.layers
            if len(layers) == 0:
                layers.new("Layer")
        except Exception:
            pass
        col = find_bag_collection(action)
    if col is None:
        return None
    bag = None
    try:
        for cb in col:
            if slot is None:
                bag = cb
                break
            try:
                if cb.slot == slot:
                    bag = cb
                    break
            except Exception:
                pass
    except Exception:
        pass
    if bag is None:
        tries = []
        if slot is not None:
            tries.append((slot,))
        tries.append(())
        if slot is not None:
            try:
                tries.append((slot.identifier,))
            except Exception:
                pass
        for args in tries:
            try:
                bag = col.new(*args)
                break
            except Exception:
                continue
    if bag is not None and hasattr(bag, "fcurves"):
        _BAG_CACHE[key] = bag
        return bag
    return None


def new_fcurve(action, slot, data_path, index):
    legacy = getattr(action, "fcurves", None)
    if legacy is not None:
        try:
            return legacy.new(data_path, index=index)
        except Exception:
            pass
    bag = ensure_bag(action, slot)
    if bag is None:
        return None
    try:
        return bag.fcurves.new(data_path, index=index)
    except Exception:
        try:
            return bag.fcurves.new(data_path=data_path, index=index)
        except Exception:
            return None


def count_fcurves(action):
    total = 0
    legacy = getattr(action, "fcurves", None)
    if legacy is not None:
        try:
            total += len(legacy)
        except Exception:
            pass
    col = find_bag_collection(action)
    if col is not None:
        for cb in col:
            try:
                total += len(cb.fcurves)
            except Exception:
                pass
    return total


def structural_available():
    probe = bpy.data.actions.new("__probe_action__")
    slot = slot_for(probe)
    fc = new_fcurve(probe, slot, "location", 0)
    ok = fc is not None
    try:
        bpy.data.actions.remove(probe)
    except Exception:
        pass
    return ok


def build_action_structural(name, keys):
    act = bpy.data.actions.new(name)
    ad.action = act
    slot = slot_for(act)
    if slot is not None:
        try:
            ad.slot = slot
        except Exception:
            pass
        try:
            ad.slot_handle = slot.identifier
        except Exception:
            pass

    channels = {}
    for frame, entries in keys:
        apply_frame(entries)
        for bname, spec in entries.items():
            pb = arm_obj.pose.bones.get(bname)
            if pb is None:
                continue
            kind = spec[0]
            if kind in ('rot', 'both'):
                for i in range(3):
                    channels.setdefault((bname, 'rotation_euler', i), []) \
                        .append((float(frame), float(pb.rotation_euler[i])))
            if kind in ('loc', 'both'):
                for i in range(3):
                    channels.setdefault((bname, 'location', i), []) \
                        .append((float(frame), float(pb.location[i])))

    made = 0
    for (bname, path, idx), pts in sorted(channels.items()):
        fc = new_fcurve(act, slot, 'pose.bones["%s"].%s' % (bname, path), idx)
        if fc is None:
            continue
        fc.keyframe_points.add(len(pts))
        for i, (f, v) in enumerate(pts):
            kp = fc.keyframe_points[i]
            kp.co = (f, v)
            kp.interpolation = 'BEZIER'
            try:
                kp.handle_left_type = 'AUTO_CLAMPED'
                kp.handle_right_type = 'AUTO_CLAMPED'
            except Exception:
                pass
        fc.update()
        made += 1
    return act, made


def build_action_operator(name, keys):
    act = bpy.data.actions.new(name)
    ad.action = act
    slot_for(act)

    bpy.ops.object.select_all(action='DESELECT')
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')

    made = False
    for frame, entries in keys:
        apply_frame(entries)
        scene.frame_set(frame)
        apply_frame(entries)
        try:
            bpy.ops.pose.select_all(action='SELECT')
        except Exception:
            pass
        for path in ("rotation_euler", "location"):
            try:
                bpy.ops.pose.keyframe_insert(data_path=path, frame=frame)
                made = True
            except Exception:
                pass
    try:
        bpy.ops.object.mode_set(mode='OBJECT')
    except Exception:
        pass
    return act, made


USE_STRUCTURAL = structural_available()
print("structural fcurve creation available:", USE_STRUCTURAL)

actions = {}
for name, keys in ANIM_KEYS:
    act = None
    if USE_STRUCTURAL:
        try:
            act, made = build_action_structural(name, keys)
            print("built", name, "curves:", made)
        except Exception as e:
            print("structural build failed for", name, ":", e)
            act = None
    if act is None or count_fcurves(act) == 0:
        try:
            act, made = build_action_operator(name, keys)
            print("operator build for", name, "->", made,
                  "curves:", count_fcurves(act))
        except Exception as e:
            print("operator build failed for", name, ":", e)
    if act is not None:
        actions[name] = act

reset_pose()

# =============================================================================
# NLA tracks (one per animation) with proper action-slot binding so the glTF
# exporter writes three SEPARATE named clips: idle, hop, sweep.
# =============================================================================
order = ["idle", "hop", "sweep"]

# clear any existing tracks
for tr in list(ad.nla_tracks):
    try:
        ad.nla_tracks.remove(tr)
    except Exception:
        pass

# ensure each action owns an object slot (assigning creates one)
recorded = {}
for name in order:
    act = actions.get(name)
    if act is None:
        continue
    ad.action = act
    slot = getattr(ad, "action_slot", None)
    if slot is None:
        try:
            if len(act.slots) > 0:
                slot = act.slots[0]
        except Exception:
            pass
    recorded[name] = (act, slot)
    print("action", name, "slot:", slot)

ad.action = None  # only strips should export

for name in order:
    pair = recorded.get(name)
    if pair is None:
        print("WARNING: missing action", name)
        continue
    act, slot = pair
    tr = ad.nla_tracks.new()
    tr.name = name
    tr.mute = False
    st = tr.strips.new(name, FRAME_START, act)
    st.name = name
    if slot is not None:
        for attr in ("action_slot", "slot"):
            if hasattr(st, attr):
                try:
                    setattr(st, attr, slot)
                except Exception:
                    pass
    try:
        st.blend_type = 'REPLACE'
    except Exception:
        pass
    try:
        st.action_frame_start = FRAME_START
        st.action_frame_end = FRAME_END
        st.frame_start = FRAME_START
        st.frame_end = FRAME_END
    except Exception:
        pass
    print("strip", name, "bound slot:", slot)

reset_pose()

# =============================================================================
# Export glTF binary (skin + three animations)
# =============================================================================
bpy.ops.object.select_all(action='DESELECT')
mesh.select_set(True)
arm_obj.select_set(True)
bpy.context.view_layer.objects.active = arm_obj
scene.frame_set(FRAME_START)

desired = {
    "filepath": OUT_FILE,
    "export_format": 'GLB',
    "use_selection": True,
    "export_animations": True,
    "export_nla_strips": True,
    "export_force_sampling": True,
    "export_frame_range": True,
    "export_skins": True,
    "export_yup": True,
    "export_apply": False,
    "export_rest_position_armature": False,
    "export_def_bones": False,
    "export_leaf_bone": False,
    "export_current_frame": False,
    "export_anim_single_armature": False,
    "export_image_format": 'AUTO',
}

try:
    valid = set(p.identifier for p in
                bpy.ops.export_scene.gltf.get_rna_type().properties)
except Exception:
    valid = set(desired.keys())

kwargs = {k: v for k, v in desired.items() if k in valid}
dropped = [k for k in desired if k not in kwargs]
if dropped:
    print("ignored export options:", dropped)

bpy.ops.export_scene.gltf(**kwargs)

if os.path.exists(OUT_FILE):
    print("wrote", OUT_FILE, os.path.getsize(OUT_FILE), "bytes")
else:
    print("ERROR: file not written", OUT_FILE)
