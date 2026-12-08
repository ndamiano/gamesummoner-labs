# ---------------------------------------------------------------------------
# Low-poly cartoon astronaut for a browser game -> single glTF binary (.glb)
#   blender -b --factory-startup --python script.py      (env OUT must exist)
# No files are read, nothing is downloaded, only astronaut.glb is written.
# ---------------------------------------------------------------------------

import os
import bpy
import bmesh
from mathutils import Vector, Matrix, Quaternion

OUT_DIR = os.environ.get("OUT") or os.getcwd()
OUT_PATH = os.path.join(OUT_DIR, "astronaut.glb")
try:
    os.makedirs(OUT_DIR, exist_ok=True)
except Exception as exc:
    print("note: could not create output dir:", exc)

FPS = 24
F_START = 1
F_END = 48

# character faces -Y, up is +Z, right hand side is -X, feet rest on z = 0
MIR = ((-1.0, "R"), (1.0, "L"))

scene = bpy.context.scene
scene.render.fps = FPS
scene.frame_start = F_START
scene.frame_end = F_END


def log(msg):
    print("[astronaut] " + str(msg))


# ---------------------------------------------------------------------------
# 1. clean scene
# ---------------------------------------------------------------------------
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)

for coll in (bpy.data.meshes, bpy.data.armatures, bpy.data.materials, bpy.data.actions):
    for item in list(coll):
        try:
            coll.remove(item)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# 2. materials (plain base colours, no textures)
# ---------------------------------------------------------------------------
MATS = []
MID = {}


def make_material(name, color, roughness=0.6):
    mat = bpy.data.materials.new(name)
    nt = getattr(mat, "node_tree", None)
    bsdf = None
    if nt is not None:
        try:
            bsdf = nt.nodes.get("Principled BSDF")
        except Exception:
            bsdf = None
        if bsdf is None:
            for node in getattr(nt, "nodes", []):
                if getattr(node, "type", "") == 'BSDF_PRINCIPLED':
                    bsdf = node
                    break
        if bsdf is None and nt is not None:
            try:
                bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
            except Exception:
                bsdf = None
    if bsdf is not None:
        values = (("Base Color", (color[0], color[1], color[2], 1.0)),
                  ("Roughness", roughness),
                  ("Metallic", 0.0))
        for socket_name, value in values:
            try:
                bsdf.inputs[socket_name].default_value = value
            except Exception:
                pass
    MID[name] = len(MATS)
    MATS.append(mat)
    return mat


make_material("SuitWhite", (0.92, 0.92, 0.93), 0.55)
make_material("SafetyOrange", (1.00, 0.30, 0.02), 0.45)
make_material("HiVisYellow", (1.00, 0.86, 0.05), 0.40)
make_material("VisorGlass", (0.012, 0.012, 0.022), 0.15)
make_material("BrushHandle", (0.78, 0.78, 0.80), 0.50)

WHITE = MID["SuitWhite"]
ORANGE = MID["SafetyOrange"]
YELLOW = MID["HiVisYellow"]
DARK = MID["VisorGlass"]
GREY = MID["BrushHandle"]


# ---------------------------------------------------------------------------
# 3. mesh built straight from bmesh primitives (no ops, no context needed)
# ---------------------------------------------------------------------------
verts = []
faces = []          # (vertex index tuple, material index)
bone_of_vert = []   # parallel to verts


def _bm_cube(bm):
    try:
        bmesh.ops.create_cube(bm, size=1.0)
    except TypeError:
        bmesh.ops.create_cube(bm)


def _bm_icosphere(bm, subdivisions, radius):
    try:
        bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=radius)
    except TypeError:
        bmesh.ops.create_icosphere(bm, subdivisions=subdivisions)


def _bm_cylinder(bm, segments, radius, depth):
    try:
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments,
                              radius1=radius, radius2=radius, depth=depth)
    except TypeError:
        bmesh.ops.create_cone(bm, segments=segments, radius1=radius,
                              radius2=radius, depth=depth)


def _flush(bm, matrix, bone, mat_index):
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    index_map = {}
    for v in bm.verts:
        index_map[v.index] = len(verts)
        verts.append(matrix @ v.co)
        bone_of_vert.append(bone)
    for f in bm.faces:
        faces.append((tuple(index_map[v.index] for v in f.verts), mat_index))
    bm.free()


def _matrix(loc, scale=(1.0, 1.0, 1.0)):
    return (Matrix.Translation(loc)
            @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0)))


def add_cube(loc, size, bone, mat_index):
    bm = bmesh.new()
    _bm_cube(bm)
    _flush(bm, _matrix(loc, size), bone, mat_index)


def add_icosphere(loc, radius, subdivisions, bone, mat_index, scale=(1, 1, 1)):
    bm = bmesh.new()
    _bm_icosphere(bm, subdivisions, radius)
    _flush(bm, _matrix(loc, scale), bone, mat_index)


def add_cylinder(loc, radius, depth, segments, bone, mat_index):
    bm = bmesh.new()
    _bm_cylinder(bm, segments, radius, depth)
    _flush(bm, Matrix.Translation(loc), bone, mat_index)


# ---- body -------------------------------------------------------------------
add_cube((0.0, 0.00, 0.64), (0.42, 0.32, 0.18), "hips", WHITE)      # pelvis
add_cube((0.0, 0.00, 0.95), (0.46, 0.34, 0.44), "spine", WHITE)     # torso
add_cube((0.0, -0.19, 1.02), (0.22, 0.05, 0.16), "spine", ORANGE)   # chest panel
add_cube((0.0, 0.27, 0.98), (0.50, 0.20, 0.44), "spine", WHITE)     # backpack
add_cylinder((0.0, 0.0, 1.15), 0.10, 0.14, 12, "spine", WHITE)      # neck

# ---- big helmet, dark visor lens, hi-vis band ------------------------------
add_icosphere((0.0, 0.0, 1.45), 0.34, 2, "head", WHITE)
add_icosphere((0.0, -0.16, 1.44), 0.24, 2, "head", DARK, scale=(1.0, 0.83, 0.83))
add_cylinder((0.0, 0.0, 1.53), 0.352, 0.09, 16, "head", YELLOW)

# ---- chunky short limbs -----------------------------------------------------
for s, side in MIR:
    add_cube((s * 0.300, 0.0, 1.14), (0.20, 0.24, 0.14), "spine", ORANGE)
    add_cube((s * 0.315, 0.0, 0.98), (0.13, 0.13, 0.26), "upper_arm." + side, WHITE)
    add_cube((s * 0.335, 0.0, 0.75), (0.12, 0.12, 0.24), "lower_arm." + side, WHITE)
    add_cube((s * 0.340, 0.0, 0.60), (0.12, 0.12, 0.10), "hand." + side, WHITE)
    add_cube((s * 0.140, 0.0, 0.48), (0.15, 0.15, 0.26), "upper_leg." + side, WHITE)
    add_cube((s * 0.140, 0.0, 0.25), (0.13, 0.13, 0.24), "lower_leg." + side, WHITE)
    add_cube((s * 0.140, -0.04, 0.08), (0.17, 0.26, 0.16), "foot." + side, ORANGE)

# ---- toothbrush held in the right hand --------------------------------------
add_cube((-0.340, -0.100, 0.585), (0.035, 0.16, 0.035), "hand.R", GREY)
add_cube((-0.340, -0.215, 0.585), (0.050, 0.07, 0.045), "hand.R", YELLOW)

mesh = bpy.data.meshes.new("AstronautMesh")
mesh.from_pydata([tuple(v) for v in verts], [], [f[0] for f in faces])
mesh.update()

for mat in MATS:
    mesh.materials.append(mat)
for i, poly in enumerate(mesh.polygons):
    if i < len(faces):
        poly.material_index = faces[i][1]
    poly.use_smooth = False

body = bpy.data.objects.new("Astronaut", mesh)
scene.collection.objects.link(body)

# vertex groups live on the OBJECT, not on the mesh: one group per bone so
# every rigid part follows exactly one bone
groups = {}
for i, bone_name in enumerate(bone_of_vert):
    groups.setdefault(bone_name, []).append(i)
for bone_name in sorted(groups):
    vgroup = body.vertex_groups.new(name=bone_name)
    vgroup.add(groups[bone_name], 1.0, 'REPLACE')


# ---------------------------------------------------------------------------
# 4. armature
# ---------------------------------------------------------------------------
arm_data = bpy.data.armatures.new("AstronautSkeleton")
rig = bpy.data.objects.new("AstronautRig", arm_data)
scene.collection.objects.link(rig)

BONE_SPECS = [
    ("hips", (0.0, 0.0, 0.62), (0.0, 0.0, 0.80), None, False),
    ("spine", (0.0, 0.0, 0.80), (0.0, 0.0, 1.16), "hips", True),
    ("head", (0.0, 0.0, 1.16), (0.0, 0.0, 1.79), "spine", True),
]
for s, side in MIR:
    BONE_SPECS += [
        ("upper_arm." + side, (s * 0.30, 0.0, 1.10), (s * 0.33, 0.0, 0.86), "spine", False),
        ("lower_arm." + side, (s * 0.33, 0.0, 0.86), (s * 0.34, 0.0, 0.64),
         "upper_arm." + side, True),
        ("hand." + side, (s * 0.34, 0.0, 0.64), (s * 0.345, 0.0, 0.55),
         "lower_arm." + side, True),
        ("upper_leg." + side, (s * 0.14, 0.0, 0.60), (s * 0.14, 0.0, 0.36), "hips", False),
        ("lower_leg." + side, (s * 0.14, 0.0, 0.36), (s * 0.14, 0.0, 0.14),
         "upper_leg." + side, True),
        ("foot." + side, (s * 0.14, 0.0, 0.14), (s * 0.14, -0.17, 0.13),
         "lower_leg." + side, True),
    ]

try:
    bpy.ops.object.select_all(action='DESELECT')
except Exception:
    pass
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
try:
    bpy.ops.object.mode_set(mode='EDIT')
except Exception as exc:
    log("note: entering edit mode failed (%s)" % exc)

ebones = arm_data.edit_bones
for name, head, tail, parent, connect in BONE_SPECS:
    bone = ebones.new(name)
    bone.head = Vector(head)
    bone.tail = Vector(tail)
    if parent is not None:
        bone.parent = ebones[parent]
        bone.use_connect = connect

try:
    bpy.ops.object.mode_set(mode='OBJECT')
except Exception as exc:
    log("note: leaving edit mode failed (%s)" % exc)
bpy.context.view_layer.update()

# skin: parent the mesh to the rig and drive it with the armature modifier
body.parent = rig
body.matrix_parent_inverse = Matrix.Identity(4)
armature_mod = body.modifiers.new(name="Armature", type='ARMATURE')
armature_mod.object = rig


# ---------------------------------------------------------------------------
# 5. animation helpers
#    Every pose is described as a delta rotation in armature space (the rig
#    object sits at the identity, so armature space == world space):
#       bone local quaternion = S^-1 * Dp^-1 * D * S     (S = rest orientation)
# ---------------------------------------------------------------------------
pose_bones = {}
for pbone in rig.pose.bones:
    pbone.rotation_mode = 'QUATERNION'
    pose_bones[pbone.name] = pbone

rest_q = {}
for name, pbone in pose_bones.items():
    rest_q[name] = pbone.bone.matrix_local.to_quaternion()

missing = [spec[0] for spec in BONE_SPECS if spec[0] not in pose_bones]
if missing:
    log("warning: missing pose bones: %s" % missing)

rig_anim = rig.animation_data
if rig_anim is None:
    rig.animation_data_create()
    rig_anim = rig.animation_data


def rot(axis, angle):
    return Matrix.Rotation(angle, 4, axis).to_quaternion()


def reset_pose():
    for pbone in pose_bones.values():
        pbone.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pbone.location = (0.0, 0.0, 0.0)


def key_rot(name, delta, parent_delta, frame, sign_state):
    """delta = wanted armature-space rotation on top of the rest orientation
       parent_delta = constant armature-space rotation already applied by parent"""
    S = rest_q[name]
    if parent_delta is None:
        local = S.inverted() @ delta @ S
    else:
        local = S.inverted() @ parent_delta.inverted() @ delta @ S
    previous = sign_state.get(name)
    if previous is not None and local.dot(previous) < 0.0:
        local = Quaternion((-local.w, -local.x, -local.y, -local.z))
    sign_state[name] = local
    pbone = pose_bones[name]
    pbone.rotation_quaternion = local
    pbone.keyframe_insert("rotation_quaternion", frame=frame)


def key_root(offset, frame):
    pbone = pose_bones["hips"]
    pbone.location = rest_q["hips"].inverted() @ Vector(offset)
    pbone.keyframe_insert("location", frame=frame)


# ---------------------------------------------------------------------------
# 6. the three looping animations
# ---------------------------------------------------------------------------
def build_idle():
    state = {}
    breath = {1: 0.0, 12: 1.0, 24: 0.0, 36: 1.0, 48: 0.0}
    sway = {1: 0.0, 12: 1.0, 24: 0.0, 36: -1.0, 48: 0.0}
    for frame in (1, 12, 24, 36, 48):
        b = breath[frame]
        s = sway[frame]
        key_rot("hips", rot('Z', 0.07 * s), None, frame, state)
        key_rot("spine", rot('X', 0.07 * b), None, frame, state)
        key_rot("head", rot('X', -0.05 * b), None, frame, state)
        for _s, side in MIR:
            key_rot("upper_arm." + side, rot('X', -0.07 * b), None, frame, state)
        key_root((0.022 * s, 0.0, 0.015 * b), frame)


def build_hop():
    state = {}
    # crouch -> slow low-gravity float with tucked legs -> soft landing
    for frame, z in [(1, 0.0), (8, -0.08), (12, -0.08), (20, 0.18), (28, 0.34),
                     (36, 0.18), (42, -0.05), (46, -0.01), (48, 0.0)]:
        key_root((0.0, 0.0, z), frame)

    legs = {
        "upper_leg": [(1, 0.0), (8, -0.32), (12, -0.32), (28, -1.25),
                      (42, -0.25), (46, -0.07), (48, 0.0)],
        "lower_leg": [(1, 0.0), (8, 0.62), (12, 0.62), (28, 1.90),
                      (42, 0.55), (46, 0.15), (48, 0.0)],
        "foot": [(1, 0.0), (8, 0.20), (12, 0.20), (28, 0.50),
                 (42, 0.18), (46, 0.05), (48, 0.0)],
    }
    for base, keys in legs.items():
        for _s, side in MIR:
            for frame, angle in keys:
                key_rot(base + "." + side, rot('X', angle), None, frame, state)

    for frame, angle in [(1, 0.0), (8, 0.18), (12, 0.18), (28, -0.05),
                         (42, 0.12), (48, 0.0)]:
        key_rot("spine", rot('X', angle), None, frame, state)

    for frame, amount in [(1, 0.0), (8, -0.10), (12, -0.10), (28, -0.65),
                          (42, -0.10), (48, 0.0)]:
        for s, side in MIR:
            key_rot("upper_arm." + side, rot('Y', -s * amount), None, frame, state)


def build_sweep():
    state = {}
    # right arm reaches forward, forearm stays horizontal and sweeps the
    # toothbrush side to side across the front of the chest
    upper_delta = rot('X', -0.85)
    for frame in (1, 48):
        key_rot("upper_arm.R", upper_delta, None, frame, state)
    for frame, swing in [(1, 0.0), (13, 0.55), (25, 0.0), (37, -0.55), (48, 0.0)]:
        delta = rot('Z', swing) @ rot('X', -1.45)
        key_rot("lower_arm.R", delta, upper_delta, frame, state)
        key_rot("spine", rot('Z', -0.10 * swing), None, frame, state)
    for frame in (1, 48):
        key_rot("upper_arm.L", rot('X', -0.20), None, frame, state)


BUILDERS = (("idle", build_idle), ("hop", build_hop), ("sweep", build_sweep))


# ---------------------------------------------------------------------------
# 7. action / slot handling (Blender 4.4+ action slots) and NLA tracks
# ---------------------------------------------------------------------------
def channelbags(action, slot):
    out = []
    try:
        layers = list(action.layers)
    except Exception:
        layers = []
    for layer in layers:
        try:
            strips = list(layer.strips)
        except Exception:
            continue
        for strip in strips:
            try:
                bag = strip.channelbag(slot)
            except Exception:
                bag = None
            if bag is not None:
                out.append(bag)
    if not out:
        try:
            bag = action.channelbag(slot)
        except Exception:
            bag = None
        if bag is not None:
            out.append(bag)
    return out


def action_key_count(action, slot=None):
    total = 0
    try:
        for fc in action.fcurves:
            total += len(fc.keyframe_points)
    except Exception:
        pass
    if total:
        return total
    slots = []
    try:
        slots = list(action.slots)
    except Exception:
        slots = []
    if slot is not None:
        slots = [slot]
    for s in slots:
        for bag in channelbags(action, s):
            try:
                for fc in bag.fcurves:
                    total += len(fc.keyframe_points)
            except Exception:
                pass
    return total


def keyed_slot(action):
    try:
        slots = list(action.slots)
    except Exception:
        return None
    for slot in slots:
        if action_key_count(action, slot):
            return slot
    return slots[0] if slots else None


def make_slot(action, obj):
    try:
        slots = action.slots
    except Exception:
        return None
    for attempt in (lambda: slots.new(id_type='OBJECT', name=obj.name),
                    lambda: slots.new(id_data=obj),
                    lambda: slots.new(obj.name),
                    lambda: slots.new()):
        try:
            slot = attempt()
            if slot is not None:
                return slot
        except Exception:
            continue
    return None


def bake(name, builder):
    reset_pose()
    try:
        rig_anim.action = None
    except Exception:
        pass
    try:
        rig_anim.action_slot = None
    except Exception:
        pass

    action = bpy.data.actions.new(name)
    rig_anim.action = action
    slot = make_slot(action, rig)
    if slot is not None:
        try:
            rig_anim.action_slot = slot
        except Exception:
            pass

    builder()

    used = rig_anim.action
    if used is None or action_key_count(used) == 0:
        used = action
    if action_key_count(used) == 0:
        raise RuntimeError("no keyframes were produced for animation %r" % name)
    used.name = name
    if used is not action:
        try:
            bpy.data.actions.remove(action)
        except Exception:
            pass

    slot = keyed_slot(used)
    if slot is not None:
        try:
            rig_anim.action_slot = slot
        except Exception:
            pass

    # keep it on its own NLA track so the exporter writes one animation per clip
    track = rig_anim.nla_tracks.new()
    track.name = name
    strip = None
    try:
        strip = track.strips.new(name, F_START, used)
    except Exception:
        try:
            strip = track.strips.new(name, F_START)
            strip.action = used
        except Exception as exc:
            raise RuntimeError("could not create NLA strip for %r: %s" % (name, exc))
    strip.name = name
    if slot is not None:
        try:
            strip.action_slot = slot
        except Exception:
            pass
    log("animation %r baked (%d keys)" % (name, action_key_count(used, slot)))


for anim_name, builder in BUILDERS:
    bake(anim_name, builder)

try:
    rig_anim.action = None      # clips live on the NLA tracks only
except Exception:
    pass

reset_pose()
scene.frame_set(F_START)

# only the three clips should survive (keeps ACTIONS-style export clean too)
wanted = {n for n, _ in BUILDERS}
for action in list(bpy.data.actions):
    if action.name not in wanted:
        try:
            bpy.data.actions.remove(action)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# 8. export the single glTF binary
# ---------------------------------------------------------------------------
def gltf_operator():
    try:
        bpy.ops.export_scene.gltf.get_rna_type()
        return bpy.ops.export_scene.gltf
    except Exception:
        pass
    try:
        import addon_utils
        addon_utils.enable("io_scene_gltf2", default_set=False, persistent=False)
    except Exception as exc:
        log("note: glTF add-on could not be enabled: %s" % exc)
    try:
        bpy.ops.export_scene.gltf.get_rna_type()
        return bpy.ops.export_scene.gltf
    except Exception:
        return None


exporter = gltf_operator()
if exporter is None:
    raise RuntimeError("the glTF exporter is not available")

props = {p.identifier: p for p in exporter.get_rna_type().properties}


def opt(key, value):
    if key in props:
        kw[key] = value


kw = {"filepath": OUT_PATH, "export_format": "GLB", "use_selection": True,
      "export_animations": True}

if "export_animation_mode" in props:
    identifiers = [i.identifier for i in props["export_animation_mode"].enum_items]
    for candidate in ("NLA_TRACKS", "NLA", "TRACKS"):
        if candidate in identifiers:
            kw["export_animation_mode"] = candidate
            break
    else:
        for candidate in ("ACTIONS", "ACTION"):
            if candidate in identifiers:
                kw["export_animation_mode"] = candidate
                break

opt("export_nla_strips", True)
opt("export_force_sampling", True)
opt("export_skins", True)
opt("export_apply", True)
opt("export_yup", True)
opt("export_current_frame", False)
opt("export_frame_range", True)
opt("export_rest_position_armature", False)
opt("export_def_bones", True)
opt("export_shared_accessors", True)
opt("export_extras", False)

try:
    bpy.ops.object.select_all(action='DESELECT')
except Exception:
    pass
rig.select_set(True)
body.select_set(True)
bpy.context.view_layer.objects.active = rig

exporter(**kw)

if not os.path.isfile(OUT_PATH):
    raise RuntimeError("export did not produce %s" % OUT_PATH)
log("wrote %s (%.1f kB)" % (OUT_PATH, os.path.getsize(OUT_PATH) / 1024.0))
