import bpy
import math
import os
import mathutils

OUT_DIR = os.environ.get("OUT", os.getcwd())
os.makedirs(OUT_DIR, exist_ok=True)


def reset_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.armatures,
                  bpy.data.actions, bpy.data.objects):
        for item in list(block):
            if item.users == 0:
                block.remove(item)


def pmat():
    mat = bpy.data.materials.get("M_Plastic") or bpy.data.materials.new("M_Plastic")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Roughness"].default_value = 0.62
        bsdf.inputs["Metallic"].default_value = 0.0
        for nm in ("Specular IOR Level", "Specular"):
            if nm in bsdf.inputs:
                bsdf.inputs[nm].default_value = 0.25
                break
    return mat


def mat(name, rgba, rough=0.65, spec=0.2):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = 0.0
        for nm in ("Specular IOR Level", "Specular"):
            if nm in bsdf.inputs:
                bsdf.inputs[nm].default_value = spec
                break
    return mat


def join_only(objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    return bpy.context.view_layer.objects.active


def add_box(name, center, size, material, group):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    o = bpy.context.active_object
    o.name = name
    o.scale = (size[0] * 0.5, size[1] * 0.5, size[2] * 0.5)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material)
    vg = o.vertex_groups.new(name=group)
    vg.add(list(range(len(o.data.vertices))), 1.0, "REPLACE")
    return o


def add_cyl(name, center, radius, depth, material, group, axis="Z", verts=10):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=center)
    o = bpy.context.active_object
    o.name = name
    if axis == "Y":
        o.rotation_euler = (math.radians(90), 0, 0)
    elif axis == "X":
        o.rotation_euler = (0, math.radians(90), 0)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    o.data.materials.append(material)
    vg = o.vertex_groups.new(name=group)
    vg.add(list(range(len(o.data.vertices))), 1.0, "REPLACE")
    return o


def add_sphere(name, center, radius, material, group, segments=12, rings=8, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=radius, location=center)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material)
    vg = o.vertex_groups.new(name=group)
    vg.add(list(range(len(o.data.vertices))), 1.0, "REPLACE")
    return o


def add_ring(name, center, major, minor, material, group, axis="Z", major_seg=16, minor_seg=6):
    bpy.ops.mesh.primitive_torus_add(major_segments=major_seg, minor_segments=minor_seg,
                                     location=center, major_radius=major, minor_radius=minor)
    o = bpy.context.active_object
    o.name = name
    if axis == "Y":
        o.rotation_euler = (math.radians(90), 0, 0)
    elif axis == "X":
        o.rotation_euler = (0, math.radians(90), 0)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    o.data.materials.append(material)
    vg = o.vertex_groups.new(name=group)
    vg.add(list(range(len(o.data.vertices))), 1.0, "REPLACE")
    return o


def build_mesh():
    suit = mat("A_Suit", (0.92, 0.92, 0.95, 1), 0.58, 0.16)
    orange = mat("A_Orange", (1.0, 0.31, 0.02, 1), 0.55, 0.18)
    yellow = mat("A_Yellow", (1.0, 0.86, 0.02, 1), 0.50, 0.18)
    dark = mat("A_Dark", (0.025, 0.03, 0.04, 1), 0.22, 0.55)
    suit_b = mat("A_SuitB", (0.76, 0.78, 0.82, 1), 0.60, 0.14)
    blue = mat("A_Blue", (0.08, 0.26, 0.62, 1), 0.45, 0.18)
    parts = []

    parts.append(add_sphere("Helmet", (0, 0, 1.49), 0.30, suit, "DEF-head", 14, 10, (1.06, 0.96, 1.0)))
    parts.append(add_ring("HelmetBand", (0, 0, 1.49), 0.30, 0.048, yellow, "DEF-head", "Z", 18, 6))
    parts.append(add_sphere("Visor", (0, -0.19, 1.50), 0.215, dark, "DEF-head", 14, 10, (1.0, 0.45, 0.78)))

    parts.append(add_box("Torso", (0, 0, 0.98), (0.56, 0.36, 0.50), suit, "DEF-spine"))
    parts.append(add_box("ChestPanel", (0, -0.195, 1.03), (0.34, 0.06, 0.28), orange, "DEF-spine"))
    parts.append(add_box("WaistBlock", (0, -0.185, 0.83), (0.46, 0.05, 0.16), suit_b, "DEF-hips"))

    parts.append(add_box("Backpack", (0, 0.275, 1.06), (0.46, 0.20, 0.44), suit, "DEF-spine"))
    parts.append(add_box("BackpackTop", (0, 0.275, 1.30), (0.50, 0.22, 0.08), suit_b, "DEF-spine"))
    parts.append(add_cyl("TankL", (-0.15, 0.34, 1.06), 0.075, 0.36, suit_b, "DEF-spine", "Z", 10))
    parts.append(add_cyl("TankR", (0.15, 0.34, 1.06), 0.075, 0.36, suit_b, "DEF-spine", "Z", 10))

    parts.append(add_box("Pelvis", (0, 0, 0.70), (0.42, 0.30, 0.22), suit, "DEF-hips"))
    parts.append(add_box("HipGuard", (0, -0.14, 0.70), (0.30, 0.10, 0.14), suit_b, "DEF-hips"))

    for sgn, side in ((1, "L"), (-1, "R")):
        parts.append(add_sphere("Shoulder" + side, (sgn * 0.31, 0, 1.17), 0.135, orange, "DEF-upper_arm." + side, 10, 7))
        parts.append(add_cyl("UpperArm" + side, (sgn * 0.31, 0, 0.98), 0.075, 0.30, suit, "DEF-upper_arm." + side))
        parts.append(add_sphere("Elbow" + side, (sgn * 0.31, 0, 0.82), 0.074, suit_b, "DEF-lower_arm." + side, 9, 6))
        parts.append(add_cyl("LowerArm" + side, (sgn * 0.31, 0, 0.67), 0.066, 0.24, suit, "DEF-lower_arm." + side))
        parts.append(add_box("Cuff" + side, (sgn * 0.31, 0, 0.545), (0.135, 0.135, 0.06), suit_b, "DEF-hand." + side))
        parts.append(add_box("Hand" + side, (sgn * 0.31, 0, 0.47), (0.135, 0.115, 0.135), suit, "DEF-hand." + side))

        parts.append(add_box("Thigh" + side, (sgn * 0.135, 0, 0.505), (0.185, 0.20, 0.31), suit, "DEF-upper_leg." + side))
        parts.append(add_sphere("Knee" + side, (sgn * 0.135, 0, 0.34), 0.092, suit_b, "DEF-lower_leg." + side, 9, 6))
        parts.append(add_cyl("Shin" + side, (sgn * 0.135, 0, 0.235), 0.082, 0.27, suit, "DEF-lower_leg." + side))
        parts.append(add_box("Boot" + side, (sgn * 0.135, -0.045, 0.065), (0.19, 0.31, 0.13), orange, "DEF-foot." + side))
        parts.append(add_box("BootTrim" + side, (sgn * 0.135, 0.015, 0.135), (0.185, 0.20, 0.06), suit_b, "DEF-foot." + side))

    parts.append(add_cyl("BrushHandle", (-0.31, -0.07, 0.455), 0.018, 0.24, blue, "DEF-hand.R", "Y", 8))
    parts.append(add_box("BrushHead", (-0.31, -0.205, 0.455), (0.062, 0.075, 0.032), yellow, "DEF-hand.R"))

    mesh = join_only(parts)
    mesh.name = "Astronaut"
    return mesh


def build_rig():
    arm = bpy.data.armatures.new("AstronautRig")
    obj = bpy.data.objects.new("AstronautRig", arm)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")

    def bone(name, head, tail, parent=None, connect=False):
        b = arm.edit_bones.new(name)
        b.head = head
        b.tail = tail
        b.roll = 0.0
        if parent:
            b.parent = arm.edit_bones[parent]
            b.use_connect = connect
        return b

    bone("DEF-hips", (0, 0, 0.62), (0, 0, 0.80))
    bone("DEF-spine", (0, 0, 0.80), (0, 0, 1.18), "DEF-hips", True)
    bone("DEF-head", (0, 0, 1.18), (0, 0, 1.58), "DEF-spine", True)

    for sgn, side in ((1, "L"), (-1, "R")):
        x = sgn * 0.31
        bone("DEF-upper_arm." + side, (x, 0, 1.13), (x, 0, 0.82), "DEF-spine")
        bone("DEF-lower_arm." + side, (x, 0, 0.82), (x, 0, 0.55), "DEF-upper_arm." + side, True)
        bone("DEF-hand." + side, (x, 0, 0.55), (x, 0, 0.36), "DEF-lower_arm." + side, True)
        lx = sgn * 0.135
        bone("DEF-upper_leg." + side, (lx, 0, 0.62), (lx, 0, 0.34), "DEF-hips")
        bone("DEF-lower_leg." + side, (lx, 0, 0.34), (lx, 0, 0.10), "DEF-upper_leg." + side, True)
        bone("DEF-foot." + side, (lx, 0, 0.10), (lx, -0.22, 0.055), "DEF-lower_leg." + side)

    bpy.ops.object.mode_set(mode="OBJECT")
    return obj


def bind(mesh, rig):
    mod = mesh.modifiers.new("Armature", "ARMATURE")
    mod.object = rig
    mod.use_vertex_groups = True
    mesh.parent = rig


def qeuler(name, x, y, z):
    return mathutils.Euler((math.radians(x), math.radians(y), math.radians(z)), "XYZ").to_quaternion()


def clear_anim(rig):
    ad = rig.animation_data
    if ad:
        for a in list(bpy.data.actions):
            if a.name.startswith("A_"):
                bpy.data.actions.remove(a)
        for track in list(ad.nla_tracks):
            ad.nla_tracks.remove(track)
        ad.action = None


def anim_bone(rig, name, frames):
    pb = rig.pose.bones[name]
    pb.rotation_mode = "QUATERNION"
    ad = rig.animation_data
    if ad.action is None:
        ad.action = bpy.data.actions.new(ad.action.name if ad.action else "A_tmp")
    act = ad.action
    act.name = "A_" + rig.animation_data.action.name.removeprefix("A_") if False else act.name
    for f, q in frames:
        pb.rotation_quaternion = q
        pb.keyframe_insert("rotation_quaternion", frame=f, group=name)
    pb.rotation_quaternion = (1, 0, 0, 0)


def build_idle(rig):
    ad = rig.animation_data
    act = ad.action or bpy.data.actions.new("idle")
    act.name = "idle"
    ad.action = act
    zero = (1, 0, 0, 0)
    frames = {
        "DEF-spine": [(1, qeuler("sp", 1.5, 0, 0)), (13, qeuler("sp", -1.5, 0, 0.8)),
                      (25, qeuler("sp", 1.5, 0, 0)), (37, qeuler("sp", -1.5, 0, -0.8)), (49, zero)],
        "DEF-head": [(1, qeuler("hd", -1.0, 0, 0)), (13, qeuler("hd", 1.0, 0, -1.2)),
                     (25, qeuler("hd", -1.0, 0, 0)), (37, qeuler("hd", 1.0, 0, 1.2)), (49, zero)],
        "DEF-upper_arm.L": [(1, qeuler("ua", 0, 0, -4)), (25, qeuler("ua", 0, 0, -7)), (49, zero)],
        "DEF-upper_arm.R": [(1, qeuler("ua", 0, 0, 4)), (25, qeuler("ua", 0, 0, 7)), (49, zero)],
        "DEF-lower_arm.L": [(1, qeuler("la", -3, 0, 0)), (25, qeuler("la", -5, 0, 0)), (49, zero)],
        "DEF-lower_arm.R": [(1, qeuler("la", -3, 0, 0)), (25, qeuler("la", -5, 0, 0)), (49, zero)],
    }
    for name, fr in frames.items():
        anim_bone(rig, name, fr)
    act.use_frame_range = True
    act.frame_start = 1
    act.frame_end = 49
    ad.action = None


def build_hop(rig):
    ad = rig.animation_data
    act = ad.action or bpy.data.actions.new("hop")
    act.name = "hop"
    ad.action = act
    zero = (1, 0, 0, 0)
    frames = {
        "DEF-hips": [(1, zero), (7, qeuler("hp", 10, 0, 0)), (11, qeuler("hp", 14, 0, 0)),
                     (25, qeuler("hp", -8, 0, 0)), (39, qeuler("hp", 2, 0, 0)), (45, qeuler("hp", 12, 0, 0)),
                     (51, qeuler("hp", 5, 0, 0)), (57, zero)],
        "DEF-spine": [(1, zero), (7, qeuler("sp", 6, 0, 0)), (11, qeuler("sp", 4, 0, 0)),
                      (25, qeuler("sp", -6, 0, 0)), (39, zero), (45, qeuler("sp", 5, 0, 0)), (51, qeuler("sp", 3, 0, 0)), (57, zero)],
        "DEF-head": [(1, zero), (11, qeuler("hd", -4, 0, 0)), (25, qeuler("hd", 6, 0, 0)), (45, qeuler("hd", -5, 0, 0)), (57, zero)],
        "DEF-upper_leg.L": [(1, zero), (7, qeuler("ul", -14, 0, 0)), (11, qeuler("ul", -20, 0, 0)),
                            (25, qeuler("ul", 40, 0, 0)), (39, qeuler("ul", 10, 0, 0)), (45, qeuler("ul", -18, 0, 0)), (57, zero)],
        "DEF-upper_leg.R": [(1, zero), (7, qeuler("ul", -14, 0, 0)), (11, qeuler("ul", -20, 0, 0)),
                            (25, qeuler("ul", 40, 0, 0)), (39, qeuler("ul", 10, 0, 0)), (45, qeuler("ul", -18, 0, 0)), (57, zero)],
        "DEF-lower_leg.L": [(1, zero), (7, qeuler("ll", 26, 0, 0)), (11, qeuler("ll", 34, 0, 0)),
                            (25, qeuler("ll", 66, 0, 0)), (39, qeuler("ll", 20, 0, 0)), (45, qeuler("ll", 30, 0, 0)), (57, zero)],
        "DEF-lower_leg.R": [(1, zero), (7, qeuler("ll", 26, 0, 0)), (11, qeuler("ll", 34, 0, 0)),
                            (25, qeuler("ll", 66, 0, 0)), (39, qeuler("ll", 20, 0, 0)), (45, qeuler("ll", 30, 0, 0)), (57, zero)],
        "DEF-foot.L": [(1, zero), (11, qeuler("ft", 18, 0, 0)), (25, qeuler("ft", -20, 0, 0)),
                       (39, qeuler("ft", 8, 0, 0)), (45, qeuler("ft", 22, 0, 0)), (51, qeuler("ft", 10, 0, 0)), (57, zero)],
        "DEF-foot.R": [(1, zero), (11, qeuler("ft", 18, 0, 0)), (25, qeuler("ft", -20, 0, 0)),
                       (39, qeuler("ft", 8, 0, 0)), (45, qeuler("ft", 22, 0, 0)), (51, qeuler("ft", 10, 0, 0)), (57, zero)],
        "DEF-upper_arm.L": [(1, zero), (7, qeuler("ua", -10, 0, -10)), (11, qeuler("ua", -16, 0, -14)),
                            (25, qeuler("ua", 40, 0, -18)), (39, qeuler("ua", 10, 0, -8)), (45, qeuler("ua", -14, 0, -12)), (57, zero)],
        "DEF-upper_arm.R": [(1, zero), (7, qeuler("ua", -10, 0, 10)), (11, qeuler("ua", -16, 0, 14)),
                            (25, qeuler("ua", 40, 0, 18)), (39, qeuler("ua", 10, 0, 8)), (45, qeuler("ua", -14, 0, 12)), (57, zero)],
        "DEF-lower_arm.L": [(1, zero), (11, qeuler("la", 20, 0, 0)), (25, qeuler("la", 40, 0, 0)), (45, qeuler("la", 24, 0, 0)), (57, zero)],
        "DEF-lower_arm.R": [(1, zero), (11, qeuler("la", 20, 0, 0)), (25, qeuler("la", 40, 0, 0)), (45, qeuler("la", 24, 0, 0)), (57, zero)],
    }
    for name, fr in frames.items():
        anim_bone(rig, name, fr)
    act.frame_start = 1
    act.frame_end = 57
    ad.action = None


def build_sweep(rig):
    ad = rig.animation_data
    act = ad.action or bpy.data.actions.new("sweep")
    act.name = "sweep"
    ad.action = act
    zero = (1, 0, 0, 0)
    frames = {
        "DEF-spine": [(1, zero), (13, qeuler("sp", 0, 0, -6)), (25, zero), (37, qeuler("sp", 0, 0, 6)), (49, zero)],
        "DEF-head": [(1, zero), (13, qeuler("hd", 0, 0, -5)), (25, zero), (37, qeuler("hd", 0, 0, 5)), (49, zero)],
        "DEF-upper_arm.R": [(1, qeuler("ua", -55, 0, 10)), (13, qeuler("ua", -58, 0, 38)),
                            (25, qeuler("ua", -60, 0, 2)), (37, qeuler("ua", -58, 0, -34)), (49, qeuler("ua", -55, 0, 10))],
        "DEF-lower_arm.R": [(1, qeuler("la", -35, 0, 0)), (13, qeuler("la", -30, 0, 18)),
                            (25, qeuler("la", -35, 0, 0)), (37, qeuler("la", -30, 0, -18)), (49, qeuler("la", -35, 0, 0))],
        "DEF-hand.R": [(1, qeuler("hr", 0, 0, -10)), (13, qeuler("hr", 0, 0, 14)),
                       (25, qeuler("hr", 0, 0, 0)), (37, qeuler("hr", 0, 0, -14)), (49, qeuler("hr", 0, 0, -10))],
        "DEF-upper_arm.L": [(1, qeuler("ua", -8, 0, -6)), (25, qeuler("ua", -10, 0, -8)), (49, qeuler("ua", -8, 0, -6))],
    }
    for name, fr in frames.items():
        anim_bone(rig, name, fr)
    act.frame_start = 1
    act.frame_end = 49
    ad.action = None


def export_glTF(rig, mesh, path):
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    mesh.select_set(True)
    bpy.context.view_layer.objects.active = rig
    ad = rig.animation_data
    actions = [a for a in bpy.data.actions if a.name in ("idle", "hop", "sweep")]
    saved = ad.action
    ad.action = None
    for a in actions:
        rig.animation_data.action = a
        bpy.context.view_layer.update()
    rig.animation_data.action = saved
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_skins=True,
        export_animations=True,
        export_force_sampling=True,
        export_frame_range=True,
        export_animation_mode="ACTIONS",
        export_current_frame=False,
        export_materials="EXPORT",
        export_image_format="NONE",
        export_cameras=False,
        export_lights=False,
        export_extras=False,
    )


def main():
    reset_scene()
    mesh = build_mesh()
    rig = build_rig()
    bind(mesh, rig)
    build_idle(rig)
    build_hop(rig)
    build_sweep(rig)
    path = os.path.join(OUT_DIR, "astronaut.glb")
    export_glTF(rig, mesh, path)
    print("Wrote", path)


if __name__ == "__main__":
    main()
