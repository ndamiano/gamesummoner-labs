import bpy
import math
import os
import warnings
from mathutils import Matrix, Euler

OUT = os.environ.get("OUT", os.getcwd())


# ---------------------------------------------------------------- helpers
def log(msg):
    print("[astro] " + str(msg), flush=True)


def reset_scene():
    for coll in (bpy.data.meshes, bpy.data.materials,
                 bpy.data.armatures, bpy.data.actions):
        for item in list(coll):
            try:
                coll.remove(item, do_unlink=True)
            except TypeError:
                coll.remove(item)


def mat(name, rgba, rough=0.6, metal=0.0, spec=0.25):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        m.use_nodes = True
    m.diffuse_color = rgba
    nt = m.node_tree
    if nt is None:
        return m
    b = nt.nodes.get("Principled BSDF")
    if b is None:
        b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    for nm, val in (("Base Color", rgba), ("Roughness", rough),
                    ("Metallic", metal), ("Specular IOR Level", spec),
                    ("Specular", spec)):
        if nm in b.inputs:
            try:
                b.inputs[nm].default_value = val
            except Exception:
                pass
    return m


def finish(o, material, group, smooth):
    if material is not None:
        o.data.materials.clear()
        o.data.materials.append(material)
    if group:
        vg = o.vertex_groups.get(group) or o.vertex_groups.new(name=group)
        idx = list(range(len(o.data.vertices)))
        if idx:
            vg.add(idx, 1.0, 'REPLACE')
    if smooth:
        for p in o.data.polygons:
            p.use_smooth = True


def m_box(name, center, size, material, group, smooth=False):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=center)
    o = bpy.context.active_object
    o.name = name
    o.data.transform(Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
    finish(o, material, group, smooth)
    return o


def m_cyl(name, center, radius, depth, material, group, axis='Z', verts=12, smooth=False):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius,
                                        depth=depth, location=center)
    o = bpy.context.active_object
    o.name = name
    m = Matrix.Translation(center)
    if axis == 'Y':
        m = m @ Euler((math.radians(90), 0, 0)).to_matrix().to_4x4()
    elif axis == 'X':
        m = m @ Euler((0, math.radians(90), 0)).to_matrix().to_4x4()
    o.data.transform(m)
    finish(o, material, group, smooth)
    return o


def m_sph(name, center, radius, material, group, segs=14, rings=10, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings,
                                        radius=radius, location=center)
    o = bpy.context.active_object
    o.name = name
    o.data.transform(Matrix.Translation(center) @
                     Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0)))
    finish(o, material, group, True)
    return o


# ---------------------------------------------------------------- astronaut
def build_astronaut():
    white = mat("SuitWhite", (0.93, 0.94, 0.96, 1.0), 0.55, 0.0, 0.30)
    pack = mat("PackWhite", (0.86, 0.88, 0.91, 1.0), 0.60, 0.0, 0.25)
    trim = mat("SuitTrim", (0.72, 0.75, 0.79, 1.0), 0.62, 0.0, 0.25)
    orange = mat("SafetyOrange", (1.0, 0.32, 0.02, 1.0), 0.50, 0.0, 0.30)
    yellow = mat("HiVisYellow", (1.0, 0.86, 0.02, 1.0), 0.45, 0.0, 0.30)
    visor = mat("VisorDark", (0.02, 0.022, 0.03, 1.0), 0.14, 0.0, 0.62)
    handle = mat("BrushHandle", (0.82, 0.85, 0.90, 1.0), 0.40, 0.0, 0.35)

    p = []
    p.append(m_box("Torso", (0, 0, 0.99), (0.60, 0.38, 0.46), white, "spine"))
    p.append(m_box("ShoulderYoke", (0, 0, 1.16), (0.70, 0.34, 0.16), white, "spine"))
    p.append(m_box("ChestPanel", (0, -0.21, 1.03), (0.36, 0.07, 0.26), orange, "spine"))
    p.append(m_box("PanelTrim", (0, -0.225, 0.90), (0.30, 0.05, 0.06), trim, "spine"))
    p.append(m_box("Belt", (0, 0, 0.79), (0.56, 0.40, 0.11), trim, "hips"))
    p.append(m_box("Pelvis", (0, 0, 0.68), (0.48, 0.34, 0.24), white, "hips"))

    p.append(m_box("Backpack", (0, 0.30, 1.02), (0.46, 0.22, 0.44), pack, "spine"))
    p.append(m_box("BackpackLid", (0, 0.30, 1.26), (0.42, 0.24, 0.07), trim, "spine"))
    p.append(m_cyl("TankL", (-0.13, 0.42, 1.02), 0.065, 0.34, pack, "spine", 'Z', 10))
    p.append(m_cyl("TankR", (0.13, 0.42, 1.02), 0.065, 0.34, pack, "spine", 'Z', 10))

    p.append(m_sph("Helmet", (0, 0, 1.49), 0.295, white, "head", 16, 12, (1.05, 1.0, 0.98)))
    p.append(m_cyl("HelmetBand", (0, 0, 1.615), 0.315, 0.085, yellow, "head", 'Z', 18))
    p.append(m_sph("Visor", (0, -0.185, 1.415), 0.23, visor, "head", 16, 12, (0.92, 0.62, 0.80)))
    p.append(m_cyl("Neck", (0, 0, 1.22), 0.13, 0.16, trim, "head", 'Z', 12))

    for sgn, s in ((1, "L"), (-1, "R")):
        x = 0.36 * sgn
        p.append(m_box("ShoulderPad" + s, (x, 0, 1.13), (0.26, 0.30, 0.24), orange, "upper_arm." + s))
        p.append(m_cyl("UpperArm" + s, (x, 0, 0.90), 0.085, 0.30, white, "upper_arm." + s))
        p.append(m_sph("Elbow" + s, (x, 0, 0.75), 0.085, trim, "lower_arm." + s, 10, 8))
        p.append(m_cyl("LowerArm" + s, (x, 0, 0.63), 0.078, 0.26, white, "lower_arm." + s))
        p.append(m_box("Cuff" + s, (x, 0, 0.505), (0.17, 0.17, 0.07), trim, "hand." + s))
        p.append(m_box("Hand" + s, (x, 0, 0.43), (0.18, 0.16, 0.17), white, "hand." + s))

        lx = 0.15 * sgn
        p.append(m_cyl("Thigh" + s, (lx, 0, 0.50), 0.105, 0.30, white, "upper_leg." + s))
        p.append(m_sph("Knee" + s, (lx, 0, 0.34), 0.10, trim, "lower_leg." + s, 10, 8))
        p.append(m_cyl("Shin" + s, (lx, 0, 0.21), 0.095, 0.26, white, "lower_leg." + s))
        p.append(m_box("Boot" + s, (lx, -0.045, 0.065), (0.23, 0.36, 0.13), orange, "foot." + s))
        p.append(m_box("BootTrim" + s, (lx, 0.0, 0.145), (0.22, 0.24, 0.06), trim, "foot." + s))

    # toothbrush, held in the right hand (character faces -Y, so its right is -X)
    p.append(m_cyl("BrushHandle", (-0.36, -0.13, 0.44), 0.028, 0.28, handle, "hand.R", 'Y', 8))
    p.append(m_box("BrushHead", (-0.36, -0.30, 0.44), (0.09, 0.10, 0.045), yellow, "hand.R"))

    bpy.ops.object.select_all(action='DESELECT')
    for o in p:
        o.select_set(True)
    bpy.context.view_layer.objects.active = p[0]
    bpy.ops.object.join()
    mesh = bpy.context.view_layer.objects.active
    mesh.name = "Astronaut"
    mesh.data.name = "AstronautMesh"
    log("built mesh: %d verts, groups=%s" % (len(mesh.data.vertices), len(mesh.vertex_groups)))
    return mesh


# ---------------------------------------------------------------- armature
def build_rig():
    arm = bpy.data.armatures.new("AstronautSkeleton")
    rig = bpy.data.objects.new("AstronautRig", arm)
    bpy.context.scene.collection.objects.link(rig)

    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')

    eb = arm.edit_bones

    def bone(name, head, tail, parent=None, connect=False):
        b = eb.new(name)
        b.head = head
        b.tail = tail
        b.roll = 0.0
        if parent:
            b.parent = eb[parent]
            b.use_connect = connect
        return b

    bone("hips", (0, 0, 0.60), (0, 0, 0.82))
    bone("spine", (0, 0, 0.82), (0, 0, 1.20), "hips", True)
    bone("head", (0, 0, 1.20), (0, 0, 1.72), "spine", True)

    for sgn, s in ((1, "L"), (-1, "R")):
        x = 0.36 * sgn
        bone("upper_arm." + s, (x, 0, 1.12), (x, 0, 0.78), "spine")
        bone("lower_arm." + s, (x, 0, 0.78), (x, 0, 0.52), "upper_arm." + s, True)
        bone("hand." + s, (x, 0, 0.52), (x, 0, 0.33), "lower_arm." + s, True)
        lx = 0.15 * sgn
        bone("upper_leg." + s, (lx, 0, 0.62), (lx, 0, 0.34), "hips")
        bone("lower_leg." + s, (lx, 0, 0.34), (lx, 0, 0.08), "upper_leg." + s, True)
        bone("foot." + s, (lx, 0, 0.08), (lx, -0.22, 0.05), "lower_leg." + s, True)

    bpy.ops.object.mode_set(mode='OBJECT')
    log("rig bones: %s" % ", ".join(b.name for b in arm.bones))
    return rig


def bind(mesh, rig):
    mesh.parent = rig
    mod = mesh.modifiers.new(name="Armature", type='ARMATURE')
    mod.object = rig
    mod.use_vertex_groups = True
    return mesh


# ---------------------------------------------------------------- animation
def anim_data(rig):
    ad = rig.animation_data
    if ad is None:
        ad = rig.animation_data_create()
    return ad


def wq(x=0.0, y=0.0, z=0.0):
    return Euler((math.radians(x), math.radians(y), math.radians(z)), 'XYZ').to_quaternion()


def woff(rig, name, x=0.0, y=0.0, z=0.0):
    pb = rig.pose.bones[name]
    mi = pb.bone.matrix_local.to_3x3().inverted()
    return mi @ Vector((x, y, z))


def make_action(rig, name, tracks):
    action = bpy.data.actions.new(name)
    action.use_fake_user = True
    ad = anim_data(rig)
    ad.action = action
    sc = bpy.context.scene
    sc.frame_start = 1
    sc.frame_end = tracks["_end"]

    zero = (0.0, 0.0, 0.0, 0.0)
    for bname in rig.pose.bones.keys():
        pb = rig.pose.bones[bname]
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.location = (0.0, 0.0, 0.0)

    for bname, keys in tracks.items():
        if bname.startswith("_"):
            continue
        pb = rig.pose.bones[bname]
        for (f, rot, off) in keys:
            pb.rotation_quaternion = rot if rot is not None else (1.0, 0.0, 0.0, 0.0)
            pb.location = off if off is not None else zero
            pb.keyframe_insert("rotation_quaternion", frame=f, group=bname)
            pb.keyframe_insert("location", frame=f, group=bname)

    for pb in rig.pose.bones:
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.location = zero
    sc.frame_set(1)
    log("action '%s': %d channels" % (name, len(action.fcurves)))
    return action


def build_actions(rig):
    zero = (0.0, 0.0, 0.0, 0.0)
    V = Vector

    # ---- idle: breathing + slight sway -------------------------------
    idle = {"_end": 49}
    idle["hips"] = [(1, wq(0, 0, 0), V((0, 0, 0))),
                    (13, wq(0, 0, 1.5), V((0, 0, 0.012))),
                    (25, wq(0, 0, 0), V((0, 0, 0))),
                    (37, wq(0, 0, -1.5), V((0, 0, 0.012))),
                    (49, wq(0, 0, 0), V((0, 0, 0)))]
    idle["spine"] = [(1, wq(0, 0, 0), None),
                     (13, wq(-1.8, 0, 0.8), None),
                     (25, wq(0.6, 0, 0), None),
                     (37, wq(-1.8, 0, -0.8), None),
                     (49, wq(0, 0, 0), None)]
    idle["head"] = [(1, wq(0, 0, 0), None),
                    (13, wq(1.5, 0, -1.2), None),
                    (25, wq(-1.0, 0, 0), None),
                    (37, wq(1.5, 0, 1.2), None),
                    (49, wq(0, 0, 0), None)]
    idle["upper_arm.L"] = [(1, wq(-4, 0, -5), None), (25, wq(-6, 0, -8), None), (49, wq(-4, 0, -5), None)]
    idle["upper_arm.R"] = [(1, wq(-4, 0, 5), None), (25, wq(-6, 0, 8), None), (49, wq(-4, 0, 5), None)]
    idle["lower_arm.L"] = [(1, wq(-6, 0, 0), None), (25, wq(-9, 0, 0), None), (49, wq(-6, 0, 0), None)]
    idle["lower_arm.R"] = [(1, wq(-6, 0, 0), None), (25, wq(-9, 0, 0), None), (49, wq(-6, 0, 0), None)]

    # ---- hop: crouch, float, tuck, land ------------------------------
    hop = {"_end": 57}
    hop["hips"] = [(1, wq(0, 0, 0), V((0, 0, 0))),
                   (8, wq(0, 0, 0), V((0, 0, -0.05))),
                   (12, wq(0, 0, 0), V((0, 0, -0.08))),
                   (26, wq(0, 0, 0), V((0, 0, 0.42))),
                   (38, wq(0, 0, 0), V((0, 0, 0.16))),
                   (46, wq(0, 0, 0), V((0, 0, -0.07))),
                   (52, wq(0, 0, 0), V((0, 0, -0.02))),
                   (57, wq(0, 0, 0), V((0, 0, 0)))]
    hop["spine"] = [(1, wq(0, 0, 0), None), (8, wq(6, 0, 0), None), (12, wq(10, 0, 0), None),
                    (26, wq(-6, 0, 0), None), (38, wq(-2, 0, 0), None),
                    (46, wq(8, 0, 0), None), (52, wq(3, 0, 0), None), (57, wq(0, 0, 0), None)]
    hop["head"] = [(1, wq(0, 0, 0), None), (12, wq(-8, 0, 0), None),
                   (26, wq(6, 0, 0), None), (46, wq(-6, 0, 0), None), (57, wq(0, 0, 0), None)]
    for s in ("L", "R"):
        hop["upper_leg." + s] = [(1, wq(0, 0, 0), None), (8, wq(-14, 0, 0), None), (12, wq(-22, 0, 0), None),
                                 (26, wq(26, 0, 0), None), (38, wq(8, 0, 0), None),
                                 (46, wq(-20, 0, 0), None), (52, wq(-6, 0, 0), None), (57, wq(0, 0, 0), None)]
        hop["lower_leg." + s] = [(1, wq(0, 0, 0), None), (8, wq(24, 0, 0), None), (12, wq(34, 0, 0), None),
                                 (26, wq(58, 0, 0), None), (38, wq(24, 0, 0), None),
                                 (46, wq(32, 0, 0), None), (52, wq(10, 0, 0), None), (57, wq(0, 0, 0), None)]
        hop["foot." + s] = [(1, wq(0, 0, 0), None), (12, wq(16, 0, 0), None), (26, wq(-24, 0, 0), None),
                            (38, wq(6, 0, 0), None), (46, wq(22, 0, 0), None), (57, wq(0, 0, 0), None)]
        hop["upper_arm." + s] = [(1, wq(0, 0, 0), None), (8, wq(-12, 0, 0), None), (12, wq(-18, 0, 0), None),
                                 (26, wq(38, 0, 0), None), (38, wq(14, 0, 0), None),
                                 (46, wq(-16, 0, 0), None), (57, wq(0, 0, 0), None)]
        hop["lower_arm." + s] = [(1, wq(0, 0, 0), None), (12, wq(22, 0, 0), None),
                                 (26, wq(34, 0, 0), None), (46, wq(24, 0, 0), None), (57, wq(0, 0, 0), None)]

    # ---- sweep: right arm brushes side to side -----------------------
    sweep = {"_end": 49}
    sweep["spine"] = [(1, wq(0, 0, 0), None), (13, wq(0, 0, -5), None),
                      (25, wq(0, 0, 0), None), (37, wq(0, 0, 5), None), (49, wq(0, 0, 0), None)]
    sweep["head"] = [(1, wq(0, 0, 0), None), (13, wq(0, 0, -4), None),
                     (25, wq(0, 0, 0), None), (37, wq(0, 0, 4), None), (49, wq(0, 0, 0), None)]
    sweep["upper_arm.R"] = [(1, wq(-52, 0, 12), None), (13, wq(-56, 18, 8), None),
                            (25, wq(-58, 0, 6), None), (37, wq(-56, -18, 8), None),
                            (49, wq(-52, 0, 12), None)]
    sweep["lower_arm.R"] = [(1, wq(-34, 0, 0), None), (13, wq(-30, 0, 12), None),
                            (25, wq(-36, 0, 0), None), (37, wq(-30, 0, -12), None),
                            (49, wq(-34, 0, 0), None)]
    sweep["hand.R"] = [(1, wq(0, 0, -12), None), (13, wq(0, 0, 10), None),
                       (25, wq(0, 0, 0), None), (37, wq(0, 0, -10), None),
                       (49, wq(0, 0, -12), None)]
    sweep["upper_arm.L"] = [(1, wq(-8, 0, -6), None), (25, wq(-10, 0, -9), None), (49, wq(-8, 0, -6), None)]
    sweep["lower_arm.L"] = [(1, wq(-10, 0, 0), None), (25, wq(-12, 0, 0), None), (49, wq(-10, 0, 0), None)]

    make_action(rig, "idle", idle)
    make_action(rig, "hop", hop)
    make_action(rig, "sweep", sweep)
    anim_data(rig).action = None
    log("actions: %s" % ", ".join(a.name for a in bpy.data.actions))


# ---------------------------------------------------------------- export
def export_glb(rig, mesh, path):
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    mesh.select_set(True)
    bpy.context.view_layer.objects.active = rig

    props = bpy.ops.export_scene.gltf.get_rna_type().properties
    kwargs = {
        "filepath": path,
        "export_format": 'GLB',
        "use_selection": True,
        "export_skins": True,
        "export_animations": True,
        "export_animation_mode": 'ACTIONS',
        "export_force_sampling": True,
        "export_frame_range": True,
        "export_current_frame": False,
        "export_yup": True,
        "export_apply": True,
        "export_materials": 'EXPORT',
        "export_cameras": False,
        "export_lights": False,
        "export_extras": False,
    }
    safe = {k: v for k, v in kwargs.items() if k in props}
    log("export kwargs: %s" % ", ".join(sorted(safe)))
    bpy.ops.export_scene.gltf(**safe)


def main():
    log("start")
    reset_scene()
    mesh = build_astronaut()
    rig = build_rig()
    bind(mesh, rig)
    build_actions(rig)
    path = os.path.join(OUT, "astronaut.glb")
    export_glb(rig, mesh, path)
    log("wrote " + path)


main()
