import bpy
import os
import math
from mathutils import Vector, Matrix

OUT_DIR = os.environ["OUT"]
OUT_PATH = os.path.join(OUT_DIR, "astronaut.glb")

# ---------------------------------------------------------------------------
# 1. Fresh scene
# ---------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene
scene.render.fps = 24
scene.frame_start = 0
scene.frame_end = 96

# ---------------------------------------------------------------------------
# 2. Materials (plain base colours, no textures)
# ---------------------------------------------------------------------------
def make_material(name, color, metallic=0.0, roughness=0.6):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = None
    for n in mat.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            bsdf = n
            break
    if bsdf is None:
        bsdf = mat.node_tree.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Base Color'].default_value = (color[0], color[1], color[2], 1.0)
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    mat.diffuse_color = (color[0], color[1], color[2], 1.0)
    return mat

MAT_SUIT    = make_material("SuitWhite",    (0.90, 0.90, 0.93), 0.0, 0.65)
MAT_ORANGE  = make_material("SafetyOrange", (1.00, 0.32, 0.03), 0.0, 0.55)
MAT_YELLOW  = make_material("HiVisYellow",  (0.97, 0.85, 0.03), 0.0, 0.50)
MAT_VISOR   = make_material("VisorGlass",   (0.020, 0.020, 0.030), 0.2, 0.28)
MAT_BRISTLE = make_material("BristleWhite", (0.95, 0.95, 0.95), 0.0, 0.45)

# ---------------------------------------------------------------------------
# 3. Mesh helpers
# ---------------------------------------------------------------------------
PIECES = []

def _bake(obj, mat, bone):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    bpy.context.view_layer.update()
    obj.data.transform(obj.matrix_world)
    obj.matrix_world = Matrix.Identity(4)
    obj.data.update()
    vg = obj.vertex_groups.new(name=bone)
    vg.add(list(range(len(obj.data.vertices))), 1.0, 'REPLACE')
    PIECES.append(obj)

def add_box(name, location, size, mat, bone, rotation=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location, rotation=rotation)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    _bake(obj, mat, bone)
    return obj

def add_cyl(name, location, radius, depth, mat, bone, rotation=(0.0, 0.0, 0.0), verts=14):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth,
                                        location=location, rotation=rotation)
    obj = bpy.context.active_object
    obj.name = name
    _bake(obj, mat, bone)
    return obj

def add_sph(name, location, radius, mat, bone, scale=(1.0, 1.0, 1.0), segments=18, rings=10):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings,
                                         radius=radius, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    _bake(obj, mat, bone)
    return obj

def add_torus(name, location, major, minor, mat, bone, maj_seg=24, min_seg=8):
    bpy.ops.mesh.primitive_torus_add(location=location, major_radius=major,
                                     minor_radius=minor, major_segments=maj_seg,
                                     minor_segments=min_seg)
    obj = bpy.context.active_object
    obj.name = name
    _bake(obj, mat, bone)
    return obj

# ---------------------------------------------------------------------------
# 4. Build the astronaut (faces -Y, feet on z=0, top of helmet at 1.8)
# ---------------------------------------------------------------------------
# body / pelvis
add_box("Pelvis",     (0.0, 0.0, 0.72),   (0.42, 0.34, 0.18), MAT_SUIT,   "hips")
add_box("Torso",      (0.0, 0.0, 0.95),   (0.54, 0.42, 0.42), MAT_SUIT,   "spine")
add_box("Backpack",   (0.0, 0.27, 1.00),  (0.38, 0.22, 0.44), MAT_SUIT,   "spine")
add_box("ChestPanel", (0.0, -0.215, 0.97),(0.28, 0.06, 0.18), MAT_ORANGE, "spine")
add_box("ChestLight", (0.08, -0.25, 1.03),(0.05, 0.03, 0.05), MAT_YELLOW, "spine")

# helmet: full white sphere + small recessed visor window + thin hi-vis brow band
add_sph("Helmet", (0.0, 0.0, 1.44), 0.36, MAT_SUIT, "head", segments=20, rings=12)
add_sph("Visor",  (0.0, -0.28, 1.42), 0.20, MAT_VISOR, "head",
        scale=(1.0, 0.5, 0.9), segments=20, rings=12)
add_torus("HelmetBand", (0.0, 0.0, 1.56), 0.338, 0.018, MAT_YELLOW, "head")

# arms (straight down in rest pose)
for side, sx in (("L", 1.0), ("R", -1.0)):
    x = 0.34 * sx
    add_box("ShoulderPad." + side, (x, 0.0, 1.07), (0.24, 0.28, 0.16),
            MAT_ORANGE, "upper_arm." + side)
    add_cyl("UpperArm." + side, (x, 0.0, 0.96), 0.085, 0.20, MAT_SUIT, "upper_arm." + side)
    add_cyl("LowerArm." + side, (x, 0.0, 0.76), 0.075, 0.20, MAT_SUIT, "lower_arm." + side)
    add_sph("Hand." + side, (x, 0.0, 0.615), 0.085, MAT_SUIT, "hand." + side,
            scale=(1.0, 1.0, 0.9))

# legs
for side, sx in (("L", 1.0), ("R", -1.0)):
    x = 0.16 * sx
    add_cyl("UpperLeg." + side, (x, 0.0, 0.57), 0.105, 0.30, MAT_SUIT, "upper_leg." + side)
    add_cyl("LowerLeg." + side, (x, 0.0, 0.28), 0.095, 0.28, MAT_SUIT, "lower_leg." + side)
    add_box("Boot." + side, (x, -0.06, 0.07), (0.22, 0.36, 0.14), MAT_ORANGE, "foot." + side)

# ---------------------------------------------------------------------------
# Toothbrush held in the right hand (character right = -X)
# Chunkier and angled forward-down so it reads at game scale.
# ---------------------------------------------------------------------------
hand_pos = Vector((-0.34, 0.0, 0.615))
brush_dir = Vector((0.0, -0.5, -0.866)).normalized()
brush_rot = Vector((0.0, 0.0, 1.0)).rotation_difference(brush_dir)
brush_euler = tuple(brush_rot.to_euler())

# Perpendicular "bristle up" direction (world +Z projected off the brush axis)
up_world = (Vector((0.0, 0.0, 1.0)) - brush_dir * brush_dir.z).normalized()

add_cyl("BrushHandle", hand_pos + brush_dir * 0.09, 0.028, 0.26,
        MAT_SUIT, "hand.R", rotation=brush_euler, verts=10)
add_box("BrushHead", hand_pos + brush_dir * 0.24, (0.075, 0.05, 0.11),
        MAT_YELLOW, "hand.R", rotation=brush_euler)
add_box("BrushBristles", hand_pos + brush_dir * 0.24 + up_world * 0.035,
        (0.065, 0.030, 0.090), MAT_BRISTLE, "hand.R", rotation=brush_euler)

# ---------------------------------------------------------------------------
# 5. Join all pieces into a single skinned mesh
# ---------------------------------------------------------------------------
bpy.ops.object.select_all(action='DESELECT')
for obj in PIECES:
    obj.select_set(True)
bpy.context.view_layer.objects.active = PIECES[0]
bpy.ops.object.join()

body = bpy.context.view_layer.objects.active
body.name = "Astronaut"
body.data.name = "AstronautMesh"

# ---------------------------------------------------------------------------
# 6. Armature
# ---------------------------------------------------------------------------
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.object.armature_add(enter_editmode=True, location=(0.0, 0.0, 0.0))
arm_obj = bpy.context.active_object
arm_obj.name = "AstronautRig"
arm_data = arm_obj.data
arm_data.name = "AstronautRigData"

eb = arm_data.edit_bones
for b in list(eb):
    eb.remove(b)

def add_bone(name, head, tail, parent=None):
    b = eb.new(name)
    b.head = Vector(head)
    b.tail = Vector(tail)
    if parent is not None:
        b.parent = eb[parent]
        b.use_connect = False
    y = (b.tail - b.head).normalized()
    b.align_roll(Vector((0.0, -y.z, y.y)))
    return b

add_bone("hips",  (0.0, 0.0, 0.72), (0.0, 0.0, 0.90))
add_bone("spine", (0.0, 0.0, 0.90), (0.0, 0.0, 1.12), "hips")
add_bone("head",  (0.0, 0.0, 1.12), (0.0, 0.0, 1.50), "spine")

for side, sx in (("L", 1.0), ("R", -1.0)):
    x = 0.34 * sx
    add_bone("upper_arm." + side, (x, 0.0, 1.06), (x, 0.0, 0.86), "spine")
    add_bone("lower_arm." + side, (x, 0.0, 0.86), (x, 0.0, 0.66), "upper_arm." + side)
    add_bone("hand." + side,      (x, 0.0, 0.66), (x, 0.0, 0.56), "lower_arm." + side)

for side, sx in (("L", 1.0), ("R", -1.0)):
    x = 0.16 * sx
    add_bone("upper_leg." + side, (x, 0.0, 0.72), (x, 0.0, 0.42), "hips")
    add_bone("lower_leg." + side, (x, 0.0, 0.42), (x, 0.0, 0.14), "upper_leg." + side)
    add_bone("foot." + side,      (x, 0.0, 0.14), (x, -0.20, 0.06), "lower_leg." + side)

bpy.ops.object.mode_set(mode='OBJECT')

body.parent = arm_obj
body.matrix_parent_inverse = arm_obj.matrix_world.inverted()
arm_mod = body.modifiers.new(name="Armature", type='ARMATURE')
arm_mod.object = arm_obj

# ---------------------------------------------------------------------------
# 7. Animation helpers
# ---------------------------------------------------------------------------
arm_obj.animation_data_create()
for pb in arm_obj.pose.bones:
    pb.rotation_mode = 'XYZ'

def reset_pose():
    for pb in arm_obj.pose.bones:
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.location = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)

def R(name, x=0.0, y=0.0, z=0.0):
    arm_obj.pose.bones[name].rotation_euler = (x, y, z)

def L(name, x=0.0, y=0.0, z=0.0):
    arm_obj.pose.bones[name].location = (x, y, z)

def key_all(frame):
    for pb in arm_obj.pose.bones:
        pb.keyframe_insert(data_path="rotation_euler", frame=frame)
    arm_obj.pose.bones["hips"].keyframe_insert(data_path="location", frame=frame)

def new_action(name):
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    arm_obj.animation_data.action = act
    return act

# ---------------------------------------------------------------------------
# 8. "idle" - breathing + slight sway (loop 0..96)
# ---------------------------------------------------------------------------
new_action("idle")
N = 96
for f in range(0, N + 1, 4):
    t = 2.0 * math.pi * f / N
    s = math.sin(t)
    s2 = math.sin(2.0 * t)
    reset_pose()
    L("hips", 0.0, 0.015 * s, 0.0)                 # subtle bob (local Y = world up)
    R("hips", y=0.045 * s, z=0.018 * s2)           # gentle yaw + weight shift
    R("spine", x=0.05 * s, y=-0.035 * s)           # chest expand / breathe
    R("head", x=-0.03 * s, y=0.05 * s, z=0.02 * s2)
    R("upper_arm.L", x=0.06 * s, z=-0.04 * s)
    R("upper_arm.R", x=0.06 * s, z=0.04 * s)
    R("lower_arm.L", x=-0.08 * s)
    R("lower_arm.R", x=-0.08 * s)
    # tiny relaxed knee bend that breathes with the body
    R("upper_leg.L", x=0.02 * s); R("upper_leg.R", x=0.02 * s)
    R("lower_leg.L", x=-0.03 * s); R("lower_leg.R", x=-0.03 * s)
    key_all(f)

# ---------------------------------------------------------------------------
# 9. "hop" - crouch, floaty rise with tucked legs, soft landing (loop 0..60)
# ---------------------------------------------------------------------------
new_action("hop")

def hop_pose(frame, hips_up, spine_x, head_x, thigh, shin, foot, uarm, larm, spread=0.0):
    reset_pose()
    L("hips", 0.0, hips_up, 0.0)
    R("spine", x=spine_x)
    R("head", x=head_x)
    for side, sgn in (("L", 1.0), ("R", -1.0)):
        R("upper_leg." + side, x=thigh)
        R("lower_leg." + side, x=shin)
        R("foot." + side, x=foot)
        R("upper_arm." + side, x=uarm, z=-spread * sgn)
        R("lower_arm." + side, x=larm)
    key_all(frame)

hop_pose(0,   0.000,  0.00,  0.00,  0.00, 0.00,  0.00,  0.00,  0.00)
hop_pose(8,  -0.075,  0.22, -0.12, -0.55, 1.00, -0.45,  0.55, -0.15)
hop_pose(14,  0.030,  0.05, -0.05, -0.08, 0.12, -0.04, -0.75, -0.20, 0.10)
hop_pose(22,  0.400, -0.05,  0.06, -0.70, 1.10, -0.35, -1.15, -0.30, 0.30)
hop_pose(30,  0.520, -0.06,  0.08, -0.95, 1.40, -0.40, -1.25, -0.35, 0.35)
hop_pose(38,  0.400, -0.02,  0.04, -0.80, 1.20, -0.35, -1.00, -0.30, 0.25)
hop_pose(46,  0.060,  0.10, -0.05, -0.30, 0.50, -0.20, -0.45, -0.15, 0.10)
hop_pose(52, -0.090,  0.25, -0.10, -0.65, 1.15, -0.50, -0.15, -0.10, 0.05)
hop_pose(60,  0.000,  0.00,  0.00,  0.00, 0.00,  0.00,  0.00,  0.00)

# ---------------------------------------------------------------------------
# 10. "sweep" - right arm sweeps the toothbrush side-to-side in front of body
# Loop 0..48. Upper arm forward + yawed, elbow bent up so the brush waves in
# front of the chest.
# ---------------------------------------------------------------------------
new_action("sweep")
N = 48
for f in range(0, N + 1, 3):
    t = 2.0 * math.pi * f / N
    s = math.sin(t)
    c = math.cos(t)
    reset_pose()
    # Right arm: forward, elbow up, and yawed side-to-side for the sweep.
    R("upper_arm.R", x=-1.20, y=0.75 * s)
    R("lower_arm.R", x=-1.30, y=-0.15 * s)
    R("hand.R",      x=0.25, y=-0.35 * s)
    # Left arm relaxed slightly out for balance
    R("upper_arm.L", x=0.12, z=-0.18)
    R("lower_arm.L", x=-0.20)
    # Body / head follow the sweep
    R("spine", x=0.06, y=0.14 * s)
    R("head",  x=0.14, y=0.20 * s, z=0.03 * s)
    L("hips", 0.0, 0.010 * (1.0 - c) * 0.5, 0.0)
    key_all(f)

# ---------------------------------------------------------------------------
# 11. Push actions onto NLA tracks so glTF emits each one separately
# ---------------------------------------------------------------------------
for name in ("idle", "hop", "sweep"):
    act = bpy.data.actions[name]
    track = arm_obj.animation_data.nla_tracks.new()
    track.name = name
    strip = track.strips.new(name, 0, act)
    strip.name = name

arm_obj.animation_data.action = None

# back to rest pose before export
reset_pose()
scene.frame_set(0)

# ---------------------------------------------------------------------------
# 12. Export one binary glTF with skin + 3 animations
# ---------------------------------------------------------------------------
os.makedirs(OUT_DIR, exist_ok=True)

try:
    bpy.ops.export_scene.gltf(
        filepath=OUT_PATH,
        export_format='GLB',
        use_selection=False,
        export_apply=False,
        export_yup=True,
        export_animations=True,
        export_animation_mode='ACTIONS',
        export_skins=True,
    )
except TypeError:
    bpy.ops.export_scene.gltf(filepath=OUT_PATH, export_format='GLB')
