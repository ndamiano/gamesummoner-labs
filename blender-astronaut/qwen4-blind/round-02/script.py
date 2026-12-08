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
FPS = float(scene.render.fps)

# =============================================================================
# Materials (plain base colours, no textures)
# =============================================================================
def make_mat(name, rgba, rough=0.65):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = rgba
    try:
        mat.use_nodes = True
    except Exception:
        pass
    nt = getattr(mat, "node_tree", None)
    if nt is not None:
        bsdf = nt.nodes.get("Principled BSDF")
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = rgba
            try:
                bsdf.inputs["Roughness"].default_value = rough
            except Exception:
                pass
    return mat

MAT_WHITE  = make_mat("SuitWhite",     (0.93, 0.93, 0.92, 1.0), 0.55)
MAT_ORANGE = make_mat("SafetyOrange",  (1.00, 0.38, 0.02, 1.0), 0.50)
MAT_YELLOW = make_mat("HiVisYellow",   (0.95, 0.86, 0.02, 1.0), 0.45)
MAT_DARK   = make_mat("VisorGlass",    (0.035, 0.035, 0.06, 1.0), 0.15)
MAT_BRUSH  = make_mat("BrushWhite",    (0.96, 0.96, 0.96, 1.0), 0.40)

# =============================================================================
# Armature definition  (character faces -Y, right side = +X)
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
# Helper: map world-axis rotations onto each bone's local euler axes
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


def set_loc_world(pb, dx=0.0, dy=0.0, dz=0.0):
    m = arm_data.bones[pb.name].matrix_local.to_3x3()
    pb.location = m.inverted() @ Vector((dx, dy, dz))


def R(wx=0.0, wy=0.0, wz=0.0):
    return ('rot', (wx, wy, wz), None)


def L(dx, dy, dz):
    return ('loc', None, (dx, dy, dz))


def RL(rot, loc):
    return ('both', rot, loc)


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
# Build the astronaut mesh
# =============================================================================
# --- body -------------------------------------------------------------------
cube("Pelvis",   (0, 0, 0.85),   (0.30, 0.22, 0.16), MAT_WHITE, "hips")
cube("Torso",    (0, 0, 1.10),   (0.32, 0.23, 0.22), MAT_WHITE, "spine")
cyl("Neck",      (0, 0, 1.31),   0.095, 0.14, MAT_WHITE, "spine")
cube("Backpack", (0, 0.17, 1.12), (0.24, 0.13, 0.24), MAT_WHITE, "spine")
cube("ChestPanel", (0, -0.115, 1.15), (0.20, 0.06, 0.16), MAT_ORANGE, "spine")

# --- helmet -----------------------------------------------------------------
sphere("Helmet", (0, 0, 1.56), 0.27, MAT_WHITE, "head", seg=16, ring=8)
sphere("Visor",  (0, -0.185, 1.56), 0.20, MAT_DARK, "head",
       scale=(1.15, 0.50, 0.85), seg=16, ring=8)
torus("HelmetBand", (0, 0, 1.56), 0.275, 0.032, MAT_YELLOW, "head")

# --- arms -------------------------------------------------------------------
for s, side in ((1.0, "r"), (-1.0, "l")):
    cube("ShoulderPad_" + side, (0.32 * s, 0, 1.235), (0.15, 0.15, 0.11),
         MAT_ORANGE, "spine")
    cyl("UpperArm_" + side, (0.3125 * s, 0, 1.12), 0.078, 0.28, MAT_WHITE,
        "upper_arm_" + side)
    cyl("LowerArm_" + side, (0.3275 * s, 0, 0.89), 0.064, 0.26, MAT_WHITE,
        "lower_arm_" + side)
    cube("Hand_" + side, (0.33 * s, 0, 0.735), (0.095, 0.095, 0.11),
         MAT_WHITE, "hand_" + side)

# --- legs -------------------------------------------------------------------
for s, side in ((1.0, "r"), (-1.0, "l")):
    cyl("UpperLeg_" + side, (0.14 * s, 0, 0.63), 0.098, 0.38, MAT_WHITE,
        "upper_leg_" + side)
    cyl("LowerLeg_" + side, (0.14 * s, 0, 0.29), 0.082, 0.38, MAT_WHITE,
        "lower_leg_" + side)
    cube("Boot_" + side, (0.14 * s, -0.03, 0.06), (0.13, 0.19, 0.13),
         MAT_ORANGE, "foot_" + side)

# --- toothbrush (right hand) ------------------------------------------------
cyl("BrushHandle", (0.33, -0.07, 0.735), 0.017, 0.22, MAT_BRUSH, "hand_r",
    rot=(math.radians(90.0), 0.0, 0.0), verts=8)
cube("BrushHead", (0.33, -0.195, 0.735), (0.032, 0.055, 0.032), MAT_YELLOW, "hand_r")

# =============================================================================
# Join everything into one skinned mesh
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
# Animation data
# =============================================================================
NEUTRAL = {
    "hips": R(0, 0, 0), "spine": R(0, 0, 0), "head": R(0, 0, 0),
    "upper_arm_r": R(0, 0, 0), "lower_arm_r": R(0, 0, 0), "hand_r": R(0, 0, 0),
    "upper_arm_l": R(0, 0, 0), "lower_arm_l": R(0, 0, 0), "hand_l": R(0, 0, 0),
    "upper_leg_r": R(0, 0, 0), "lower_leg_r": R(0, 0, 0), "foot_r": R(0, 0, 0),
    "upper_leg_l": R(0, 0, 0), "lower_leg_l": R(0, 0, 0), "foot_l": R(0, 0, 0),
}

# ---------------------------------------------------------------- idle -------
IDLE = [
    (1, dict(NEUTRAL)),
    (25, {
        "hips": RL((0, 0, 2.0), (0, 0, 0.012)),
        "spine": R(-1.5, 0, 1.2), "head": R(1.5, 0, -1.2),
        "upper_arm_r": R(0, 0, -3.0), "upper_arm_l": R(0, 0, 3.0),
        "lower_arm_r": R(-1.0, 0, 0), "lower_arm_l": R(-1.0, 0, 0),
    }),
    (49, {
        "hips": RL((0, 0, 0), (0, 0, -0.008)),
        "spine": R(1.2, 0, 0), "head": R(-1.2, 0, 0),
        "upper_arm_r": R(0, 0, 0), "upper_arm_l": R(0, 0, 0),
    }),
    (73, {
        "hips": RL((0, 0, -2.0), (0, 0, 0.012)),
        "spine": R(-1.5, 0, -1.2), "head": R(1.5, 0, 1.2),
        "upper_arm_r": R(0, 0, 3.0), "upper_arm_l": R(0, 0, -3.0),
        "lower_arm_r": R(-1.0, 0, 0), "lower_arm_l": R(-1.0, 0, 0),
    }),
    (97, dict(NEUTRAL)),
]

# ---------------------------------------------------------------- hop --------
HOP = [
    (1, dict(NEUTRAL)),
    (13, {
        "hips": RL((0, 0, 0), (0, 0, -0.15)),
        "spine": R(-6, 0, 0), "head": R(4, 0, 0),
        "upper_leg_r": R(-30, 0, 0), "lower_leg_r": R(60, 0, 0), "foot_r": R(-30, 0, 0),
        "upper_leg_l": R(-30, 0, 0), "lower_leg_l": R(60, 0, 0), "foot_l": R(-30, 0, 0),
        "upper_arm_r": R(18, 0, -4), "upper_arm_l": R(18, 0, 4),
        "lower_arm_r": R(8, 0, 0), "lower_arm_l": R(8, 0, 0),
    }),
    (21, {
        "hips": RL((0, 0, 0), (0, 0, -0.04)),
        "spine": R(-3, 0, 0),
        "upper_leg_r": R(-12, 0, 0), "lower_leg_r": R(25, 0, 0), "foot_r": R(-12, 0, 0),
        "upper_leg_l": R(-12, 0, 0), "lower_leg_l": R(25, 0, 0), "foot_l": R(-12, 0, 0),
        "upper_arm_r": R(-8, 0, -4), "upper_arm_l": R(-8, 0, 4),
    }),
    (33, {
        "hips": RL((0, 0, 0), (0, 0, 0.20)),
        "spine": R(-2, 0, 0), "head": R(-3, 0, 0),
        "upper_leg_r": R(-25, 0, 0), "lower_leg_r": R(45, 0, 0), "foot_r": R(-18, 0, 0),
        "upper_leg_l": R(-25, 0, 0), "lower_leg_l": R(45, 0, 0), "foot_l": R(-18, 0, 0),
        "upper_arm_r": R(-38, 0, -6), "upper_arm_l": R(-38, 0, 6),
        "lower_arm_r": R(-10, 0, 0), "lower_arm_l": R(-10, 0, 0),
    }),
    (55, {
        "hips": RL((0, 0, 0), (0, 0, 0.30)),
        "spine": R(-2, 0, 0), "head": R(-2, 0, 0),
        "upper_leg_r": R(-45, 0, 0), "lower_leg_r": R(75, 0, 0), "foot_r": R(-28, 0, 0),
        "upper_leg_l": R(-45, 0, 0), "lower_leg_l": R(75, 0, 0), "foot_l": R(-28, 0, 0),
        "upper_arm_r": R(-34, 0, -10), "upper_arm_l": R(-34, 0, 10),
        "lower_arm_r": R(-14, 0, 0), "lower_arm_l": R(-14, 0, 0),
    }),
    (77, {
        "hips": RL((0, 0, 0), (0, 0, 0.12)),
        "upper_leg_r": R(-18, 0, 0), "lower_leg_r": R(30, 0, 0), "foot_r": R(-10, 0, 0),
        "upper_leg_l": R(-18, 0, 0), "lower_leg_l": R(30, 0, 0), "foot_l": R(-10, 0, 0),
        "upper_arm_r": R(-16, 0, -6), "upper_arm_l": R(-16, 0, 6),
    }),
    (87, {
        "hips": RL((0, 0, 0), (0, 0, -0.10)),
        "spine": R(-5, 0, 0), "head": R(3, 0, 0),
        "upper_leg_r": R(-22, 0, 0), "lower_leg_r": R(45, 0, 0), "foot_r": R(-22, 0, 0),
        "upper_leg_l": R(-22, 0, 0), "lower_leg_l": R(45, 0, 0), "foot_l": R(-22, 0, 0),
        "upper_arm_r": R(6, 0, -4), "upper_arm_l": R(6, 0, 4),
    }),
    (93, {
        "hips": RL((0, 0, 0), (0, 0, -0.03)),
        "spine": R(-2, 0, 0),
        "upper_leg_r": R(-8, 0, 0), "lower_leg_r": R(16, 0, 0), "foot_r": R(-8, 0, 0),
        "upper_leg_l": R(-8, 0, 0), "lower_leg_l": R(16, 0, 0), "foot_l": R(-8, 0, 0),
    }),
    (97, dict(NEUTRAL)),
]

# ------------------------------------------------------------- sweep --------
def sweep_key(zt):
    return {
        "upper_arm_r": R(-55, 0, zt),
        "lower_arm_r": R(-25, 0, zt * 0.4),
        "hand_r": R(0, 0, zt * 0.3),
        "spine": R(0, 0, zt * 0.15),
        "head": R(0, 0, zt * 0.11),
    }

SWEEP = [
    (1,  sweep_key(-28)),
    (13, sweep_key(-14)),
    (25, sweep_key(0)),
    (37, sweep_key(14)),
    (49, sweep_key(28)),
    (61, sweep_key(14)),
    (73, sweep_key(0)),
    (85, sweep_key(-14)),
    (97, sweep_key(-28)),
]

ANIM_KEYS = {"idle": IDLE, "hop": HOP, "sweep": SWEEP}
FRAME_START = 1
FRAME_END = 97


def build_action(name, keys):
    action = bpy.data.actions.new(name)
    if arm_obj.animation_data is None:
        arm_obj.animation_data_create()
    arm_obj.animation_data.action = action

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

    for (bname, path, idx), pts in channels.items():
        fc = action.fcurves.new('pose.bones["%s"].%s' % (bname, path), index=idx)
        fc.keyframe_points.add(len(pts))
        for i, (f, v) in enumerate(pts):
            kp = fc.keyframe_points[i]
            kp.co = (f, v)
            kp.interpolation = 'BEZIER'
            kp.handle_left_type = 'AUTO_CLAMPED'
            kp.handle_right_type = 'AUTO_CLAMPED'
        fc.update()

    return action


actions = {}
for name, keys in ANIM_KEYS.items():
    actions[name] = build_action(name, keys)
    print("built action:", name)

reset_pose()

# =============================================================================
# Put the three actions on NLA tracks (each becomes its own glTF animation)
# =============================================================================
if arm_obj.animation_data is None:
    arm_obj.animation_data_create()
arm_obj.animation_data.action = None

for name in ("idle", "hop", "sweep"):
    act = actions[name]
    track = arm_obj.animation_data.nla_tracks.new()
    track.name = name
    track.mute = False
    strip = track.strips.new(name, FRAME_START, act)
    strip.action_frame_start = FRAME_START
    strip.action_frame_end = FRAME_END
    strip.frame_start = FRAME_START
    strip.frame_end = FRAME_END
    strip.blend_type = 'REPLACE'
    strip.extrapolation = 'HOLD'
    strip.repeat = 1.0
    strip.mute = False
    print("nla strip:", name)

# =============================================================================
# Export glTF binary
# =============================================================================
bpy.ops.object.select_all(action='DESELECT')
mesh.select_set(True)
arm_obj.select_set(True)
bpy.context.view_layer.objects.active = arm_obj

desired = {
    "filepath": OUT_FILE,
    "export_format": 'GLB',
    "use_selection": True,
    "export_animations": True,
    "export_skins": True,
    "export_yup": True,
    "export_apply": False,
    "export_nla_strips": True,
    "export_force_sampling": True,
    "export_frame_range": True,
    "export_anim_single_armature": True,
    "export_optimize_animation_size": True,
    "export_rest_position_armature": False,
    "export_leaf_bone": False,
    "export_def_bones": False,
    "export_current_frame": False,
}

valid = set(p.identifier for p in
            bpy.ops.export_scene.gltf.get_rna_type().properties)
kwargs = {k: v for k, v in desired.items() if k in valid}
dropped = [k for k in desired if k not in kwargs]
if dropped:
    print("ignored export options:", dropped)

bpy.ops.export_scene.gltf(**kwargs)

print("wrote", OUT_FILE)
