import bpy
import math
import os
from mathutils import Vector

# ---------------------------------------------------------------------------
# Setup
# ---------------------------------------------------------------------------
OUT = os.environ["OUT"]
OUT_FILE = os.path.join(OUT, "astronaut.glb")

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
for block_list in (bpy.data.meshes, bpy.data.materials, bpy.data.armatures,
                   bpy.data.actions, bpy.data.objects):
    for b in list(block_list):
        block_list.remove(b)

# ---------------------------------------------------------------------------
# Materials (plain base colours, no textures)
# ---------------------------------------------------------------------------
def make_mat(name, rgba):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = 0.6
    return mat

MAT_WHITE  = make_mat("SuitWhite",  (0.93, 0.93, 0.93, 1.0))
MAT_ORANGE = make_mat("SafetyOrange", (1.0, 0.42, 0.0, 1.0))
MAT_YELLOW = make_mat("HiVisYellow", (0.92, 0.86, 0.0, 1.0))
MAT_DARK   = make_mat("VisorDark",  (0.04, 0.04, 0.07, 1.0))

# ---------------------------------------------------------------------------
# Bone definitions (name -> (head, tail, parent))
# Character faces -Y. Right side = +X, left side = -X.
# ---------------------------------------------------------------------------
BONES = {
    "hips":        ((0, 0, 0.82), (0, 0, 0.95), None),
    "spine":       ((0, 0, 0.95), (0, 0, 1.32), "hips"),
    "head":        ((0, 0, 1.32), (0, 0, 1.62), "spine"),

    "upper_arm_r": ((0.28, 0, 1.28), (0.34, 0, 1.04), "spine"),
    "lower_arm_r": ((0.34, 0, 1.04), (0.34, 0, 0.80), "upper_arm_r"),
    "hand_r":      ((0.34, 0, 0.80), (0.34, 0, 0.70), "lower_arm_r"),

    "upper_arm_l": ((-0.28, 0, 1.28), (-0.34, 0, 1.04), "spine"),
    "lower_arm_l": ((-0.34, 0, 1.04), (-0.34, 0, 0.80), "upper_arm_l"),
    "hand_l":      ((-0.34, 0, 0.80), (-0.34, 0, 0.70), "lower_arm_l"),

    "upper_leg_r": ((0.13, 0, 0.82), (0.13, 0, 0.48), "hips"),
    "lower_leg_r": ((0.13, 0, 0.48), (0.13, 0, 0.12), "upper_leg_r"),
    "foot_r":      ((0.13, 0, 0.12), (0.13, -0.09, 0.02), "lower_leg_r"),

    "upper_leg_l": ((-0.13, 0, 0.82), (-0.13, 0, 0.48), "hips"),
    "lower_leg_l": ((-0.13, 0, 0.48), (-0.13, 0, 0.12), "upper_leg_l"),
    "foot_l":      ((-0.13, 0, 0.12), (-0.13, -0.09, 0.02), "lower_leg_l"),
}

# ---------------------------------------------------------------------------
# Create armature
# ---------------------------------------------------------------------------
bpy.ops.object.armature_add(location=(0, 0, 0))
arm_obj = bpy.context.active_object
arm_obj.name = "AstronautRig"
arm_data = arm_obj.data
arm_data.name = "AstronautRig"

bpy.ops.object.mode_set(mode='EDIT')
ebones = arm_data.edit_bones

# Remove default bone
for b in list(ebones):
    ebones.remove(b)

# Create bones
for name, (head, tail, parent) in BONES.items():
    eb = ebones.new(name)
    eb.head = Vector(head)
    eb.tail = Vector(tail)
    if parent:
        eb.parent = ebones[parent]
        eb.use_connect = False

bpy.ops.object.mode_set(mode='OBJECT')

# ---------------------------------------------------------------------------
# Mesh helper: create primitive, assign material, bind to bone vertex group
# ---------------------------------------------------------------------------
mesh_parts = []

def bind(obj, bone_name):
    vg = obj.vertex_groups.new(name=bone_name)
    vg.add(list(range(len(obj.data.vertices))), 1.0, 'REPLACE')

def add_part(obj, mat, bone_name):
    obj.data.materials.append(mat)
    bind(obj, bone_name)
    mesh_parts.append(obj)
    return obj

# ---------------------------------------------------------------------------
# Build mesh parts (all primitives, chunky cartoon proportions)
# ---------------------------------------------------------------------------

# --- Torso (white pressure suit) ---
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 1.13))
torso = bpy.context.active_object
torso.scale = (0.30, 0.20, 0.24)
add_part(torso, MAT_WHITE, "spine")

# --- Helmet (big white sphere) ---
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.24, location=(0, 0, 1.56),
                                     segments=16, ring_count=8)
helmet = bpy.context.active_object
add_part(helmet, MAT_WHITE, "head")

# --- Visor (near-black, flattened sphere on front of helmet) ---
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.18, location=(0, -0.10, 1.53),
                                     segments=12, ring_count=6)
visor = bpy.context.active_object
visor.scale = (0.85, 0.35, 0.65)
add_part(visor, MAT_DARK, "head")

# --- Hi-vis yellow band around helmet ---
bpy.ops.mesh.primitive_torus_add(major_radius=0.245, minor_radius=0.022,
                                 location=(0, 0, 1.56),
                                 major_segments=16, minor_segments=6)
band = bpy.context.active_object
add_part(band, MAT_YELLOW, "head")

# --- Neck connector (small cylinder) ---
bpy.ops.mesh.primitive_cylinder_add(radius=0.08, depth=0.08,
                                     location=(0, 0, 1.34))
neck = bpy.context.active_object
add_part(neck, MAT_WHITE, "spine")

# --- Shoulder blocks (safety-orange) ---
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.30, 0, 1.26))
sh_r = bpy.context.active_object
sh_r.scale = (0.11, 0.11, 0.07)
add_part(sh_r, MAT_ORANGE, "upper_arm_r")

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.30, 0, 1.26))
sh_l = bpy.context.active_object
sh_l.scale = (0.11, 0.11, 0.07)
add_part(sh_l, MAT_ORANGE, "upper_arm_l")

# --- Chest panel (safety-orange) ---
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.20, 1.13))
chest = bpy.context.active_object
chest.scale = (0.14, 0.04, 0.11)
add_part(chest, MAT_ORANGE, "spine")

# --- Backpack (white) ---
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0.20, 1.13))
bp = bpy.context.active_object
bp.scale = (0.18, 0.09, 0.18)
add_part(bp, MAT_WHITE, "spine")

# --- Right arm ---
bpy.ops.mesh.primitive_cylinder_add(radius=0.065, depth=0.24,
                                     location=(0.31, 0, 1.16))
uar = bpy.context.active_object
add_part(uar, MAT_WHITE, "upper_arm_r")

bpy.ops.mesh.primitive_cylinder_add(radius=0.055, depth=0.24,
                                     location=(0.34, 0, 0.92))
lar = bpy.context.active_object
add_part(lar, MAT_WHITE, "lower_arm_r")

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.34, 0, 0.75))
hand_r = bpy.context.active_object
hand_r.scale = (0.06, 0.06, 0.06)
add_part(hand_r, MAT_WHITE, "hand_r")

# --- Left arm ---
bpy.ops.mesh.primitive_cylinder_add(radius=0.065, depth=0.24,
                                     location=(-0.31, 0, 1.16))
ual = bpy.context.active_object
add_part(ual, MAT_WHITE, "upper_arm_l")

bpy.ops.mesh.primitive_cylinder_add(radius=0.055, depth=0.24,
                                     location=(-0.34, 0, 0.92))
lal = bpy.context.active_object
add_part(lal, MAT_WHITE, "lower_arm_l")

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.34, 0, 0.75))
hand_l = bpy.context.active_object
hand_l.scale = (0.06, 0.06, 0.06)
add_part(hand_l, MAT_WHITE, "hand_l")

# --- Right leg ---
bpy.ops.mesh.primitive_cylinder_add(radius=0.065, depth=0.34,
                                     location=(0.13, 0, 0.65))
ulr = bpy.context.active_object
add_part(ulr, MAT_WHITE, "upper_leg_r")

bpy.ops.mesh.primitive_cylinder_add(radius=0.055, depth=0.36,
                                     location=(0.13, 0, 0.30))
llr = bpy.context.active_object
add_part(llr, MAT_WHITE, "lower_leg_r")

# --- Right boot (safety-orange) ---
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.13, -0.03, 0.06))
boot_r = bpy.context.active_object
boot_r.scale = (0.08, 0.10, 0.06)
add_part(boot_r, MAT_ORANGE, "foot_r")

# --- Left leg ---
bpy.ops.mesh.primitive_cylinder_add(radius=0.065, depth=0.34,
                                     location=(-0.13, 0, 0.65))
ull = bpy.context.active_object
add_part(ull, MAT_WHITE, "upper_leg_l")

bpy.ops.mesh.primitive_cylinder_add(radius=0.055, depth=0.36,
                                     location=(-0.13, 0, 0.30))
lll = bpy.context.active_object
add_part(lll, MAT_WHITE, "lower_leg_l")

# --- Left boot (safety-orange) ---
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.13, -0.03, 0.06))
boot_l = bpy.context.active_object
boot_l.scale = (0.08, 0.10, 0.06)
add_part(boot_l, MAT_ORANGE, "foot_l")

# --- Toothbrush in right hand ---
# Handle (thin white cylinder)
bpy.ops.mesh.primitive_cylinder_add(radius=0.012, depth=0.14,
                                     location=(0.34, -0.04, 0.75))
tb_handle = bpy.context.active_object
tb_handle.rotation_euler = (math.radians(90), 0, 0)
add_part(tb_handle, MAT_WHITE, "hand_r")

# Head (yellow small box)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.34, -0.11, 0.75))
tb_head = bpy.context.active_object
tb_head.scale = (0.018, 0.03, 0.018)
add_part(tb_head, MAT_YELLOW, "hand_r")

# ---------------------------------------------------------------------------
# Join all mesh parts into one object
# ---------------------------------------------------------------------------
bpy.ops.object.select_all(action='DESELECT')
for p in mesh_parts:
    p.select_set(True)
bpy.context.view_layer.objects.active = mesh_parts[0]
bpy.ops.object.join()
mesh_obj = bpy.context.active_object
mesh_obj.name = "Astronaut"

# ---------------------------------------------------------------------------
# Skin mesh to armature
# ---------------------------------------------------------------------------
mod = mesh_obj.modifiers.new("Armature", 'ARMATURE')
mod.object = arm_obj
mesh_obj.parent = arm_obj

# ---------------------------------------------------------------------------
# Animations (three looping actions on the armature)
# ---------------------------------------------------------------------------
bpy.ops.object.mode_set(mode='POSE')

def clear_pose():
    bpy.ops.pose.select_all(action='SELECT')
    bpy.ops.pose.transforms_clear()

def key_all(frame):
    bpy.ops.pose.select_all(action='SELECT')
    bpy.ops.pose.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    bpy.ops.pose.keyframe_insert(data_path="location", frame=frame)

def set_bone_rot(name, rx=0, ry=0, rz=0):
    pb = arm_obj.pose.bones[name]
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))

def set_bone_loc(name, x=0, y=0, z=0):
    pb = arm_obj.pose.bones[name]
    pb.location = (x, y, z)

# --- Animation 1: "idle" (breathing + slight sway) ---
clear_pose()
action_idle = bpy.data.actions.new("idle")
arm_obj.animation_data_create()
arm_obj.animation_data.action = action_idle

# Frame 0: neutral
clear_pose()
key_all(0)

# Frame 24: slight inhale (spine forward), slight sway right
clear_pose()
set_bone_rot("spine", rx=-3)
set_bone_rot("hips", rz=2)
set_bone_rot("head", rx=2)
key_all(24)

# Frame 48: back to neutral (loop point)
clear_pose()
set_bone_rot("spine", rx=1)
set_bone_rot("hips", rz=-1)
key_all(48)

# Frame 72: slight exhale, sway left
clear_pose()
set_bone_rot("spine", rx=-2)
set_bone_rot("hips", rz=-2)
set_bone_rot("head", rx=1)
key_all(72)

# Frame 96: neutral (loop)
clear_pose()
key_all(96)

# Push to NLA
arm_obj.animation_data.action = None
nla = arm_obj.animation_data.nla_tracks
track = nla.new()
track.name = "idle"
strip = track.strips.new("idle", int(0), action_idle)
strip.repeat = 3

# --- Animation 2: "hop" (crouch, float rise, soft landing) ---
clear_pose()
action_hop = bpy.data.actions.new("hop")
arm_obj.animation_data.action = action_hop

# Frame 0: standing
clear_pose()
key_all(0)

# Frame 12: crouch (bend legs, lower hips)
clear_pose()
set_bone_loc("hips", z=-0.12)
set_bone_rot("upper_leg_r", rx=25)
set_bone_rot("upper_leg_l", rx=25)
set_bone_rot("lower_leg_r", rx=-35)
set_bone_rot("lower_leg_l", rx=-35)
set_bone_rot("spine", rx=5)
key_all(12)

# Frame 24: push off (extend legs, rise)
clear_pose()
set_bone_loc("hips", z=0.15)
set_bone_rot("upper_leg_r", rx=-10)
set_bone_rot("upper_leg_l", rx=-10)
set_bone_rot("lower_leg_r", rx=5)
set_bone_rot("lower_leg_l", rx=5)
set_bone_rot("spine", rx=-5)
set_bone_rot("upper_arm_r", rx=-30)
set_bone_rot("upper_arm_l", rx=-30)
key_all(24)

# Frame 48: floating at top (legs tucked)
clear_pose()
set_bone_loc("hips", z=0.30)
set_bone_rot("upper_leg_r", rx=40)
set_bone_rot("upper_leg_l", rx=40)
set_bone_rot("lower_leg_r", rx=-60)
set_bone_rot("lower_leg_l", rx=-60)
set_bone_rot("spine", rx=-3)
set_bone_rot("upper_arm_r", rx=-45)
set_bone_rot("upper_arm_l", rx=-45)
set_bone_rot("lower_arm_r", rx=-20)
set_bone_rot("lower_arm_l", rx=-20)
key_all(48)

# Frame 60: start landing (legs extend down)
clear_pose()
set_bone_loc("hips", z=0.10)
set_bone_rot("upper_leg_r", rx=15)
set_bone_rot("upper_leg_l", rx=15)
set_bone_rot("lower_leg_r", rx=-20)
set_bone_rot("lower_leg_l", rx=-20)
set_bone_rot("spine", rx=3)
set_bone_rot("upper_arm_r", rx=-15)
set_bone_rot("upper_arm_l", rx=-15)
key_all(60)

# Frame 72: soft landing (crouch absorbed)
clear_pose()
set_bone_loc("hips", z=-0.08)
set_bone_rot("upper_leg_r", rx=20)
set_bone_rot("upper_leg_l", rx=20)
set_bone_rot("lower_leg_r", rx=-30)
set_bone_rot("lower_leg_l", rx=-30)
set_bone_rot("spine", rx=4)
key_all(72)

# Frame 84: back to standing (loop)
clear_pose()
key_all(84)

# Push to NLA
arm_obj.animation_data.action = None
track = nla.new()
track.name = "hop"
strip = track.strips.new("hop", int(0), action_hop)
strip.repeat = 2

# --- Animation 3: "sweep" (right arm sweeps toothbrush side to side) ---
clear_pose()
action_sweep = bpy.data.actions.new("sweep")
arm_obj.animation_data.action = action_sweep

# Frame 0: right arm to the right
clear_pose()
set_bone_rot("upper_arm_r", rz=-40, rx=-15)
set_bone_rot("lower_arm_r", rz=-20)
set_bone_rot("spine", rz=5)
key_all(0)

# Frame 24: right arm to the left (crossing body)
clear_pose()
set_bone_rot("upper_arm_r", rz=30, rx=-15)
set_bone_rot("lower_arm_r", rz=25)
set_bone_rot("spine", rz=-5)
key_all(24)

# Frame 48: back to right (loop)
clear_pose()
set_bone_rot("upper_arm_r", rz=-40, rx=-15)
set_bone_rot("lower_arm_r", rz=-20)
set_bone_rot("spine", rz=5)
key_all(48)

# Frame 72: back to start (loop point)
clear_pose()
set_bone_rot("upper_arm_r", rz=-40, rx=-15)
set_bone_rot("lower_arm_r", rz=-20)
set_bone_rot("spine", rz=5)
key_all(72)

# Push to NLA
arm_obj.animation_data.action = None
track = nla.new()
track.name = "sweep"
strip = track.strips.new("sweep", int(0), action_sweep)
strip.repeat = 3

bpy.ops.object.mode_set(mode='OBJECT')

# ---------------------------------------------------------------------------
# Export glTF binary
# ---------------------------------------------------------------------------
bpy.ops.object.select_all(action='DESELECT')
mesh_obj.select_set(True)
arm_obj.select_set(True)
bpy.context.view_layer.objects.active = arm_obj

bpy.ops.export_scene.gltf(
    filepath=OUT_FILE,
    export_format='GLB',
    use_selection=True,
    export_animations=True,
    export_skins=True,
    export_yup=True,
    export_apply=False,
)

print(f"Exported astronaut.glb to {OUT_FILE}")
