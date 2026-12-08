import os
import sys
import json
import struct
import math

sys.dont_write_bytecode = True

from mathutils import Matrix, Vector


COMP_FLOAT = 5126
COMP_USHORT = 5123
ARRAY_BUFFER = 34962


class GLBBuilder:
    def __init__(self):
        self.json = {
            "asset": {
                "version": "2.0",
                "generator": "Blender low-poly cartoon astronaut generator",
            },
            "scenes": [],
            "scene": 0,
            "nodes": [],
            "meshes": [],
            "materials": [],
            "skins": [],
            "accessors": [],
            "bufferViews": [],
            "buffers": [],
            "animations": [],
        }
        self.bin_parts = []
        self.bin_size = 0

    def _align(self, alignment=4):
        pad = (-self.bin_size) % alignment
        if pad:
            self.bin_parts.append(b"\0" * pad)
            self.bin_size += pad

    def add_buffer_view(self, data: bytes, target=None):
        self._align(4)
        idx = len(self.json["bufferViews"])
        bv = {
            "buffer": 0,
            "byteOffset": self.bin_size,
            "byteLength": len(data),
        }
        if target is not None:
            bv["target"] = int(target)
        self.json["bufferViews"].append(bv)
        self.bin_parts.append(data)
        self.bin_size += len(data)
        return idx

    def add_float_accessor(self, values, type_str, components_per_element, min_max=None, target=None):
        if not values:
            return -1
        data = struct.pack("<" + "f" * len(values), *(float(v) for v in values))
        bv = self.add_buffer_view(data, target=target)
        acc = {
            "componentType": COMP_FLOAT,
            "count": len(values) // int(components_per_element),
            "type": type_str,
            "bufferView": bv,
        }
        if min_max is not None:
            acc["min"] = [float(v) for v in min_max[0]]
            acc["max"] = [float(v) for v in min_max[1]]
        self.json["accessors"].append(acc)
        return len(self.json["accessors"]) - 1

    def add_ushort_accessor(self, values, type_str, components_per_element, target=None):
        if not values:
            return -1
        vals = [int(v) & 0xFFFF for v in values]
        data = struct.pack("<" + "H" * len(vals), *vals)
        bv = self.add_buffer_view(data, target=target)
        self.json["accessors"].append({
            "componentType": COMP_USHORT,
            "count": len(vals) // int(components_per_element),
            "type": type_str,
            "bufferView": bv,
        })
        return len(self.json["accessors"]) - 1

    def write(self, path):
        self._align(4)
        self.json["buffers"] = [{"byteLength": int(self.bin_size)}]

        json_bytes = json.dumps(self.json, separators=(",", ":")).encode("utf-8")
        json_pad = (-len(json_bytes)) % 4
        json_bytes += b" " * json_pad

        bin_bytes = b"".join(self.bin_parts)

        total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_bytes)
        with open(path, "wb") as f:
            f.write(struct.pack("<III", 0x46546C67, 2, total_len))
            f.write(struct.pack("<II", len(json_bytes), 0x4E4F534A))
            f.write(json_bytes)
            f.write(struct.pack("<II", len(bin_bytes), 0x004E4942))
            f.write(bin_bytes)


class GeometryCollector:
    def __init__(self):
        self.prims = {}

    def ensure(self, material_index):
        if material_index not in self.prims:
            self.prims[material_index] = {
                "POSITION": [],
                "NORMAL": [],
                "JOINTS_0": [],
            }
        return self.prims[material_index]

    def add_tri(self, mat, joint, a, b, c, normal=None, center=None):
        a = Vector(a)
        b = Vector(b)
        c = Vector(c)

        if normal is None:
            n = (b - a).cross(c - a)
            if n.length_squared < 1e-20:
                return
            n.normalize()
            if center is not None:
                mid = (a + b + c) * (1.0 / 3.0)
                if n.dot(mid - Vector(center)) < 0.0:
                    n = -n
                    b, c = c, b
        else:
            n = Vector(normal)
            n.normalize()

        p = self.ensure(mat)
        p["POSITION"].extend((a.x, a.y, a.z, b.x, b.y, b.z, c.x, c.y, c.z))
        p["NORMAL"].extend((n.x, n.y, n.z) * 3)

        j = [int(joint), 0, 0, 0]
        p["JOINTS_0"].extend(j + j + j)

    def add_quad(self, mat, joint, a, b, c, d, center=None):
        self.add_tri(mat, joint, a, b, d, center=center)
        self.add_tri(mat, joint, b, c, d, center=center)

    def add_box(self, mat, joint, center, size):
        cx, cy, cz = center
        sx, sy, sz = size
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        c = Vector((cx, cy, cz))

        faces = [
            ((1, 0, 0), (0, sy, 0), (0, 0, sz)),
            ((-1, 0, 0), (0, sy, 0), (0, 0, -sz)),
            ((0, 1, 0), (0, 0, sz), (sx, 0, 0)),
            ((0, -1, 0), (sx, 0, 0), (0, 0, sz)),
            ((0, 0, 1), (sx, 0, 0), (0, sy, 0)),
            ((0, 0, -1), (-sx, 0, 0), (0, sy, 0)),
        ]

        for n, u, v in faces:
            n = Vector(n)
            u = Vector(u)
            v = Vector(v)
            half = max(abs(n.x) * hx, abs(n.y) * hy, abs(n.z) * hz)
            base = c + n * half - u * 0.5 - v * 0.5

            a = base
            b = base + u
            cc = base + u + v
            d = base + v

            self.add_tri(mat, joint, a, b, cc, normal=n)
            self.add_tri(mat, joint, a, cc, d, normal=n)

    def add_cylinder_y(self, mat, joint, center, radius, height, segments=10, caps=True):
        cx, cy, cz = center
        y0 = cy - height * 0.5
        y1 = cy + height * 0.5

        bottom = []
        top = []
        seg_count = max(4, int(segments))
        for i in range(seg_count):
            phi = i * 2.0 * math.pi / seg_count
            x = cx + radius * math.cos(phi)
            z = cz + radius * math.sin(phi)
            bottom.append(Vector((x, y0, z)))
            top.append(Vector((x, y1, z)))

        bottom_center = Vector((cx, y0, cz))
        top_center = Vector((cx, y1, cz))

        for i in range(seg_count):
            j = (i + 1) % seg_count
            self.add_quad(
                mat,
                joint,
                bottom[i],
                bottom[j],
                top[j],
                top[i],
                center=(cx, cy, cz),
            )

        if caps:
            for i in range(seg_count):
                j = (i + 1) % seg_count
                self.add_tri(mat, joint, top_center, top[i], top[j], center=(cx, cy, cz))
                self.add_tri(mat, joint, bottom_center, bottom[j], bottom[i], center=(cx, cy, cz))

    def add_sphere(self, mat, joint, center, radius, segments=12, rings=9):
        cx, cy, cz = center
        segments = max(4, int(segments))
        rings = max(3, int(rings))

        def point(theta, phi):
            x = radius * math.sin(theta) * math.cos(phi)
            y = radius * math.cos(theta)
            z = radius * math.sin(theta) * math.sin(phi)
            return Vector((cx + x, cy + y, cz + z))

        for ring in range(rings):
            th0 = math.pi * ring / rings
            th1 = math.pi * (ring + 1) / rings

            for seg in range(segments):
                ph0 = seg * 2.0 * math.pi / segments
                ph1 = (seg + 1) * 2.0 * math.pi / segments

                if ring == 0:
                    pole = point(0.0, 0.0)
                    a = point(th1, ph0)
                    b = point(th1, ph1)
                    self.add_tri(mat, joint, pole, a, b, center=(cx, cy, cz))
                    continue

                if ring == rings - 1:
                    pole = point(math.pi, 0.0)
                    a = point(th0, ph1)
                    b = point(th0, ph0)
                    self.add_tri(mat, joint, pole, a, b, center=(cx, cy, cz))
                    continue

                v00 = point(th0, ph0)
                v01 = point(th0, ph1)
                v10 = point(th1, ph0)
                v11 = point(th1, ph1)

                self.add_quad(mat, joint, v00, v01, v11, v10, center=(cx, cy, cz))


def make_material(glb, name, color, roughness=0.72):
    idx = len(glb.json["materials"])
    glb.json["materials"].append({
        "name": name,
        "doubleSided": True,
        "pbrMetallicRoughness": {
            "baseColorFactor": [float(v) for v in color],
            "metallicFactor": 0.0,
            "roughnessFactor": float(roughness),
        },
    })
    return idx


def rad(deg):
    return math.radians(float(deg))


def normalize_quat(q):
    x, y, z, w = (float(v) for v in q)
    n = math.sqrt(x * x + y * y + z * z + w * w)
    if n < 1e-12:
        return (0.0, 0.0, 0.0, 1.0)
    return (x / n, y / n, z / n, w / n)


def q_identity():
    return (0.0, 0.0, 0.0, 1.0)


def q_xyz(x, y, z):
    x, y, z = float(x), float(y), float(z)
    if abs(x) < 1e-12 and abs(y) < 1e-12 and abs(z) < 1e-12:
        return q_identity()

    m = Matrix.Identity(3)
    if abs(x) > 1e-12:
        m = Matrix.Rotation(x, 3, 'X') @ m
    if abs(y) > 1e-12:
        m = Matrix.Rotation(y, 3, 'Y') @ m
    if abs(z) > 1e-12:
        m = Matrix.Rotation(z, 3, 'Z') @ m

    q = m.to_quaternion()
    return normalize_quat((q.x, q.y, q.z, q.w))


def make_animation_builder(glb, name):
    return {
        "name": name,
        "channels": [],
        "samplers": [],
        "glb": glb,
    }


def finish_animation(anim):
    glb = anim["glb"]
    glb.json["animations"].append({
        "name": anim["name"],
        "channels": anim["channels"],
        "samplers": anim["samplers"],
    })


def add_sampler(anim, times, values, out_type):
    if not times or not values:
        return -1

    glb = anim["glb"]
    times = sorted(set(float(t) for t in times))

    input_acc = glb.add_float_accessor(
        times,
        "SCALAR",
        1,
        min_max=([min(times)], [max(times)]),
    )

    comp_len = 3 if out_type == "VEC3" else 4
    output_acc = glb.add_float_accessor(values, out_type, comp_len)

    if input_acc < 0 or output_acc < 0:
        return -1

    if glb.json["accessors"][input_acc]["count"] != glb.json["accessors"][output_acc]["count"]:
        return -1

    sampler_idx = len(anim["samplers"])
    anim["samplers"].append({
        "input": input_acc,
        "output": output_acc,
    })
    return sampler_idx


def add_translation_channel(anim, node_index, keys):
    by_time = {}
    for t, xyz in keys:
        v = Vector(xyz)
        by_time[float(t)] = [float(v.x), float(v.y), float(v.z)]

    times = sorted(by_time.keys())
    values = []
    for t in times:
        values.extend(by_time[t])

    sampler = add_sampler(anim, times, values, "VEC3")
    if sampler >= 0:
        anim["channels"].append({
            "sampler": sampler,
            "target": {"node": int(node_index), "path": "translation"},
        })


def add_translation_offset_channel(anim, node_index, rest_local, keys):
    base = Vector(rest_local)
    out_keys = []
    for t, delta in keys:
        out_keys.append((t, base + Vector(delta)))
    add_translation_channel(anim, node_index, out_keys)


def add_rotation_channel(anim, node_index, keys):
    by_time = {}
    for t, q in keys:
        by_time[float(t)] = normalize_quat(q)

    times = sorted(by_time.keys())
    values = []
    for t in times:
        values.extend(by_time[t])

    sampler = add_sampler(anim, times, values, "VEC4")
    if sampler >= 0:
        anim["channels"].append({
            "sampler": sampler,
            "target": {"node": int(node_index), "path": "rotation"},
        })


def add_cyclic_rotation(anim, node_index, base_euler, amp_euler, cycles, duration, samples=13, phase=0.0):
    keys = []
    for i in range(samples + 1):
        t = duration * i / samples
        p = 2.0 * math.pi * cycles * i / samples + float(phase)
        s = math.sin(p)
        q = q_xyz(
            base_euler[0] + amp_euler[0] * s,
            base_euler[1] + amp_euler[1] * s,
            base_euler[2] + amp_euler[2] * s,
        )
        keys.append((t, q))
    add_rotation_channel(anim, node_index, keys)


def add_constant_rotation(anim, node_index, q, duration):
    add_rotation_channel(anim, node_index, [(0.0, q), (duration, q)])


def build_bone_nodes(glb):
    # glTF authoring axes: +Y up, +Z front for three.js's default view,
    # converted from Blender's Z-up/-Y-front pose intent.
    bones = [
        ("hips", None, (0.0, 0.90, 0.0)),
        ("spine", "hips", (0.0, 0.25, 0.0)),
        ("head", "spine", (0.0, 0.25, 0.0)),

        ("upper_arm.L", "spine", (-0.35, 0.15, 0.0)),
        ("lower_arm.L", "upper_arm.L", (0.0, -0.25, 0.0)),
        ("hand.L", "lower_arm.L", (0.0, -0.25, 0.0)),

        ("upper_arm.R", "spine", (0.35, 0.15, 0.0)),
        ("lower_arm.R", "upper_arm.R", (0.0, -0.25, 0.0)),
        ("hand.R", "lower_arm.R", (0.0, -0.25, 0.0)),

        ("upper_leg.L", "hips", (-0.22, 0.0, 0.0)),
        ("lower_leg.L", "upper_leg.L", (0.0, -0.35, 0.0)),
        ("foot.L", "lower_leg.L", (0.0, -0.35, 0.0)),

        ("upper_leg.R", "hips", (0.22, 0.0, 0.0)),
        ("lower_leg.R", "upper_leg.R", (0.0, -0.35, 0.0)),
        ("foot.R", "lower_leg.R", (0.0, -0.35, 0.0)),
    ]

    bone_idx = {}
    rest_local = {}
    global_pos = {}

    for name, parent, local in bones:
        node_idx = len(glb.json["nodes"])
        bone_idx[name] = node_idx
        rest_local[name] = local

        node = {"name": name}
        if any(abs(v) > 1e-12 for v in local):
            node["translation"] = [float(v) for v in local]
        glb.json["nodes"].append(node)

        pg = global_pos.get(parent, (0.0, 0.0, 0.0))
        global_pos[name] = (pg[0] + local[0], pg[1] + local[1], pg[2] + local[2])

        if parent is not None:
            p_idx = bone_idx[parent]
            glb.json["nodes"][p_idx].setdefault("children", []).append(node_idx)

    return bone_idx, rest_local, global_pos


def build_geometry(gc, bone_idx):
    WHITE = 0
    ORANGE = 1
    YELLOW = 2
    GLASS = 3
    PACK = 4

    j = bone_idx

    # Chunky pressure-suit body.
    gc.add_cylinder_y(WHITE, j["hips"], (0.0, 0.85, 0.0), 0.23, 0.30, segments=10, caps=True)
    gc.add_cylinder_y(WHITE, j["spine"], (0.0, 1.18, 0.0), 0.22, 0.50, segments=10, caps=True)

    # Big helmet.
    gc.add_sphere(WHITE, j["head"], (0.0, 1.55, 0.0), 0.25, segments=12, rings=9)

    # Hi-vis helmet band.
    gc.add_cylinder_y(YELLOW, j["head"], (0.0, 1.55, 0.0), 0.256, 0.050, segments=16, caps=False)

    # Near-black visor on the front.
    gc.add_box(GLASS, j["head"], (0.0, 1.55, 0.235), (0.26, 0.20, 0.06))

    # Safety-orange chest panel and shoulder blocks. Shoulder blocks stay with
    # the torso so raised arms do not tear the silhouette.
    gc.add_box(ORANGE, j["spine"], (0.0, 1.16, 0.205), (0.14, 0.20, 0.04))
    for side, sign in (("L", -1.0), ("R", 1.0)):
        x = sign * 0.35
        gc.add_box(ORANGE, j["spine"], (x, 1.32, 0.0), (0.14, 0.12, 0.20))

    # White backpack.
    gc.add_box(PACK, j["spine"], (0.0, 1.16, -0.23), (0.24, 0.36, 0.08))

    # Short arms.
    for side, sign in (("L", -1.0), ("R", 1.0)):
        x = sign * 0.35
        upper = j["upper_arm." + side]
        lower = j["lower_arm." + side]
        hand = j["hand." + side]

        gc.add_cylinder_y(WHITE, upper, (x, 1.225, 0.0), 0.070, 0.25, segments=8, caps=True)
        gc.add_cylinder_y(WHITE, lower, (x, 0.925, 0.0), 0.060, 0.25, segments=8, caps=True)
        gc.add_sphere(WHITE, hand, (x, 0.80, 0.0), 0.075, segments=8, rings=5)

    # Short legs and orange boots.
    for side, sign in (("L", -1.0), ("R", 1.0)):
        x = sign * 0.22
        upper = j["upper_leg." + side]
        lower = j["lower_leg." + side]
        foot = j["foot." + side]

        gc.add_cylinder_y(WHITE, upper, (x, 0.725, 0.0), 0.090, 0.35, segments=8, caps=True)
        gc.add_cylinder_y(WHITE, lower, (x, 0.375, 0.0), 0.080, 0.35, segments=8, caps=True)
        gc.add_box(ORANGE, foot, (x, 0.07, 0.11), (0.14, 0.14, 0.28))

    # Toothbrush held in the right hand.
    hand_r = j["hand.R"]
    gc.add_box(WHITE, hand_r, (0.35, 0.80, 0.03), (0.020, 0.180, 0.020))
    gc.add_box(YELLOW, hand_r, (0.35, 0.87, 0.09), (0.030, 0.110, 0.090))


def build_mesh(glb):
    gc = GeometryCollector()
    bone_idx, rest_local, global_pos = build_bone_nodes(glb)
    build_geometry(gc, bone_idx)

    prims = []
    for material_index, data in gc.prims.items():
        pos = data["POSITION"]
        if not pos:
            continue

        normal = data["NORMAL"]
        joints = data["JOINTS_0"]
        vertex_count = len(pos) // 3

        if len(normal) != vertex_count * 3 or len(joints) != vertex_count * 4:
            continue

        minp = list(pos[:3])
        maxp = list(pos[:3])
        for i in range(3, len(pos), 3):
            x, y, z = pos[i], pos[i + 1], pos[i + 2]
            minp[0] = min(minp[0], x)
            minp[1] = min(minp[1], y)
            minp[2] = min(minp[2], z)
            maxp[0] = max(maxp[0], x)
            maxp[1] = max(maxp[1], y)
            maxp[2] = max(maxp[2], z)

        position_acc = glb.add_float_accessor(
            pos, "VEC3", 3, min_max=(minp, maxp), target=ARRAY_BUFFER
        )
        normal_acc = glb.add_float_accessor(
            normal, "VEC3", 3, target=ARRAY_BUFFER
        )
        joints_acc = glb.add_ushort_accessor(
            joints, "VEC4", 4, target=ARRAY_BUFFER
        )

        weights = []
        for _ in range(vertex_count):
            weights.extend((1.0, 0.0, 0.0, 0.0))
        weights_acc = glb.add_float_accessor(
            weights, "VEC4", 4, target=ARRAY_BUFFER
        )

        prims.append({
            "attributes": {
                "POSITION": position_acc,
                "NORMAL": normal_acc,
                "JOINTS_0": joints_acc,
                "WEIGHTS_0": weights_acc,
            },
            "material": int(material_index),
        })

    mesh_idx = len(glb.json["meshes"])
    glb.json["meshes"].append({
        "name": "AstronautMesh",
        "primitives": prims,
    })

    return mesh_idx, bone_idx, rest_local, global_pos


def build_skin(glb, bone_idx, global_pos):
    bone_names = list(bone_idx.keys())

    inv_bind = []
    for name in bone_names:
        tx, ty, tz = global_pos[name]
        # Inverse of a pure translation, column-major.
        inv_bind.extend([
            1.0, 0.0, 0.0, 0.0,
            0.0, 1.0, 0.0, 0.0,
            0.0, 0.0, 1.0, 0.0,
            -tx, -ty, -tz, 1.0,
        ])

    inv_acc = glb.add_float_accessor(inv_bind, "MAT4", 16)

    joints = [bone_idx[name] for name in bone_names]
    root = bone_idx["hips"]

    skin_idx = len(glb.json["skins"])
    glb.json["skins"].append({
        "name": "AstronautSkin",
        "skeleton": root,
        "joints": joints,
        "inverseBindMatrices": inv_acc,
    })

    return skin_idx


def build_animations(glb, bone_idx, rest_local):
    # ------------------------------------------------------------------
    # idle: standing breathing / sway. Keep the hips planted so the feet
    # do not sink through the floor.
    # ------------------------------------------------------------------
    idle = make_animation_builder(glb, "idle")
    dur = 4.0
    samples = 13

    # Upper-body breathing/sway only.
    add_cyclic_rotation(idle, bone_idx["spine"], (0.0, 0.0, 0.0),
                        (rad(4.5), rad(2.5), rad(6.5)), 1, dur, samples)

    add_cyclic_rotation(idle, bone_idx["head"], (0.0, 0.0, 0.0),
                        (rad(-3.5), rad(-4.5), 0.0), 1, dur, samples)

    # Gentle arms.
    add_cyclic_rotation(idle, bone_idx["upper_arm.L"], (0.0, 0.0, 0.0),
                        (0.0, 0.0, rad(-7.0)), 1, dur, samples)
    add_cyclic_rotation(idle, bone_idx["upper_arm.R"], (0.0, 0.0, 0.0),
                        (0.0, 0.0, rad(7.0)), 1, dur, samples)

    # Tiny forearm follow-through.
    add_cyclic_rotation(idle, bone_idx["lower_arm.L"], (0.0, 0.0, 0.0),
                        (rad(3.0), 0.0, 0.0), 1, dur, samples)
    add_cyclic_rotation(idle, bone_idx["lower_arm.R"], (0.0, 0.0, 0.0),
                        (rad(3.0), 0.0, 0.0), 1, dur, samples)

    finish_animation(idle)

    # ------------------------------------------------------------------
    # hop: readable low-gravity jump.
    # ------------------------------------------------------------------
    hop = make_animation_builder(glb, "hop")
    dur = 3.0

    add_translation_offset_channel(hop, bone_idx["hips"], rest_local["hips"], [
        (0.0, (0.0, 0.0, 0.0)),
        (0.55, (0.0, -0.15, 0.0)),
        (0.80, (0.0, -0.05, 0.0)),
        (1.15, (0.0, 0.45, 0.0)),
        (1.70, (0.0, 0.60, 0.0)),
        (2.15, (0.0, 0.00, 0.0)),
        (2.45, (0.0, -0.12, 0.0)),
        (dur, (0.0, 0.0, 0.0)),
    ])

    # Legs: crouch with feet on/near the floor, float with tucked legs,
    # then land softly.
    for side in ("L", "R"):
        upper = bone_idx["upper_leg." + side]
        lower = bone_idx["lower_leg." + side]
        foot = bone_idx["foot." + side]

        add_rotation_channel(hop, upper, [
            (0.0, q_xyz(0.0, 0.0, 0.0)),
            (0.55, q_xyz(rad(-38.0), 0.0, 0.0)),
            (0.80, q_xyz(rad(-20.0), 0.0, 0.0)),
            (1.15, q_xyz(rad(-45.0), 0.0, 0.0)),
            (1.70, q_xyz(rad(-50.0), 0.0, 0.0)),
            (2.15, q_xyz(rad(-30.0), 0.0, 0.0)),
            (2.45, q_xyz(rad(-36.0), 0.0, 0.0)),
            (dur, q_xyz(0.0, 0.0, 0.0)),
        ])

        add_rotation_channel(hop, lower, [
            (0.0, q_xyz(0.0, 0.0, 0.0)),
            (0.55, q_xyz(rad(78.0), 0.0, 0.0)),
            (0.80, q_xyz(rad(55.0), 0.0, 0.0)),
            (1.15, q_xyz(rad(90.0), 0.0, 0.0)),
            (1.70, q_xyz(rad(100.0), 0.0, 0.0)),
            (2.15, q_xyz(rad(60.0), 0.0, 0.0)),
            (2.45, q_xyz(rad(72.0), 0.0, 0.0)),
            (dur, q_xyz(0.0, 0.0, 0.0)),
        ])

        add_rotation_channel(hop, foot, [
            (0.0, q_xyz(0.0, 0.0, 0.0)),
            (0.55, q_xyz(rad(-40.0), 0.0, 0.0)),
            (0.80, q_xyz(rad(-35.0), 0.0, 0.0)),
            (1.15, q_xyz(rad(-45.0), 0.0, 0.0)),
            (1.70, q_xyz(rad(-50.0), 0.0, 0.0)),
            (2.15, q_xyz(rad(-30.0), 0.0, 0.0)),
            (2.45, q_xyz(rad(-36.0), 0.0, 0.0)),
            (dur, q_xyz(0.0, 0.0, 0.0)),
        ])

    # Torso/head follow-through.
    add_rotation_channel(hop, bone_idx["spine"], [
        (0.0, q_xyz(0.0, 0.0, 0.0)),
        (0.55, q_xyz(rad(7.0), 0.0, 0.0)),
        (0.80, q_xyz(rad(2.0), 0.0, 0.0)),
        (1.15, q_xyz(rad(-4.0), 0.0, 0.0)),
        (1.70, q_xyz(rad(-4.0), 0.0, 0.0)),
        (2.15, q_xyz(rad(6.0), 0.0, 0.0)),
        (2.45, q_xyz(rad(8.0), 0.0, 0.0)),
        (dur, q_xyz(0.0, 0.0, 0.0)),
    ])

    add_rotation_channel(hop, bone_idx["head"], [
        (0.0, q_xyz(0.0, 0.0, 0.0)),
        (0.55, q_xyz(rad(-5.0), 0.0, 0.0)),
        (0.80, q_xyz(rad(-2.0), 0.0, 0.0)),
        (1.15, q_xyz(rad(3.0), 0.0, 0.0)),
        (1.70, q_xyz(rad(3.0), 0.0, 0.0)),
        (2.15, q_xyz(rad(-4.0), 0.0, 0.0)),
        (2.45, q_xyz(rad(-6.0), 0.0, 0.0)),
        (dur, q_xyz(0.0, 0.0, 0.0)),
    ])

    finish_animation(hop)

    # ------------------------------------------------------------------
    # sweep: the right arm holds the toothbrush and sweeps it left/right
    # in front of the body.
    # ------------------------------------------------------------------
    sweep = make_animation_builder(glb, "sweep")
    dur = 3.0

    # Keep the right arm raised forward, with a stable centre slightly to
    # the right so it does not cross the helmet/torso while sweeping.
    add_cyclic_rotation(
        sweep,
        bone_idx["upper_arm.R"],
        (rad(-58.0), rad(9.0), 0.0),
        (0.0, rad(14.0), 0.0),
        1,
        dur,
        samples=13,
    )

    # Small constant elbow bend; keep the brush from poking straight out.
    add_constant_rotation(sweep, bone_idx["lower_arm.R"], q_xyz(rad(10.0), 0.0, 0.0), dur)

    # Wrist follows the sweep, making the brush read as brushing.
    add_cyclic_rotation(
        sweep,
        bone_idx["hand.R"],
        (0.0, 0.0, 0.0),
        (0.0, rad(12.0), 0.0),
        1,
        dur,
        samples=13,
    )

    # Left arm small counterbalance.
    add_cyclic_rotation(
        sweep,
        bone_idx["upper_arm.L"],
        (0.0, 0.0, 0.0),
        (0.0, 0.0, rad(-4.0)),
        1,
        dur,
        samples=13,
    )

    finish_animation(sweep)


def main():
    glb = GLBBuilder()

    # Plain base colours only.
    make_material(glb, "WhiteSuit", [0.92, 0.92, 0.94, 1.0], 0.70)
    make_material(glb, "SafetyOrange", [0.95, 0.25, 0.02, 1.0], 0.65)
    make_material(glb, "HiVisYellow", [0.98, 0.82, 0.05, 1.0], 0.65)
    make_material(glb, "NearBlackGlass", [0.02, 0.03, 0.04, 1.0], 0.22)
    make_material(glb, "BackpackWhite", [0.90, 0.90, 0.92, 1.0], 0.70)

    mesh_index, bone_idx, rest_local, global_pos = build_mesh(glb)

    skin_index = build_skin(glb, bone_idx, global_pos)

    # Skinned mesh node is a sibling of the skeleton root. The inverse bind
    # matrices account for bone roots; this is what three.js expects.
    mesh_node_index = len(glb.json["nodes"])
    glb.json["nodes"].append({
        "name": "AstronautSkinMesh",
        "mesh": mesh_index,
        "skin": skin_index,
    })

    glb.json["scenes"].append({
        "name": "AstronautScene",
        "nodes": [bone_idx["hips"], mesh_node_index],
    })

    build_animations(glb, bone_idx, rest_local)

    out_dir = os.environ["OUT"]
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "astronaut.glb")

    glb.write(out_path)


if __name__ == "__main__":
    main()
