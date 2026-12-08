import os
import sys
import json
import struct
import math

sys.dont_write_bytecode = True

from mathutils import Vector, Euler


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

        # In a .glb the first buffer uses the binary chunk; do not write a URI.
        self.json["buffers"] = [{"byteLength": int(self.bin_size)}]

        json_text = json.dumps(self.json, separators=(",", ":"))
        json_bytes = json_text.encode("utf-8")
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

    def add_cylinder_z(self, mat, joint, center, radius, height, segments=10, caps=True):
        cx, cy, cz = center
        z0 = cz - height * 0.5
        z1 = cz + height * 0.5

        bottom = []
        top = []
        for i in range(max(4, int(segments))):
            phi = i * 2.0 * math.pi / segments
            x = cx + radius * math.cos(phi)
            y = cy + radius * math.sin(phi)
            bottom.append(Vector((x, y, z0)))
            top.append(Vector((x, y, z1)))

        bottom_center = Vector((cx, cy, z0))
        top_center = Vector((cx, cy, z1))

        n = len(bottom)
        for i in range(n):
            j = (i + 1) % n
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
            for i in range(n):
                j = (i + 1) % n
                self.add_tri(mat, joint, top_center, top[i], top[j], center=(cx, cy, cz))
                self.add_tri(mat, joint, bottom_center, bottom[j], bottom[i], center=(cx, cy, cz))

    def add_sphere(self, mat, joint, center, radius, segments=10, rings=7):
        cx, cy, cz = center
        segments = max(4, int(segments))
        rings = max(3, int(rings))

        def point(theta, phi):
            x = radius * math.sin(theta) * math.cos(phi)
            y = radius * math.sin(theta) * math.sin(phi)
            z = radius * math.cos(theta)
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
    out = []
    for t in times:
        out.extend(by_time[t])

    sampler = add_sampler(anim, times, out, "VEC3")
    if sampler >= 0:
        anim["channels"].append({
            "sampler": sampler,
            "target": {"node": int(node_index), "path": "translation"},
        })


def add_translation_offset_channel(anim, node_index, base_local, keys):
    """Animation translation paths replace node TRS, so add the bone's rest offset."""
    base = Vector(base_local)
    out_keys = []
    for t, delta in keys:
        out_keys.append((t, base + Vector(delta)))
    add_translation_channel(anim, node_index, out_keys)


def add_rotation_channel(anim, node_index, keys):
    by_time = {}
    for t, euler in keys:
        e = Euler(euler, "XYZ")
        q = e.to_quaternion()
        n = math.sqrt(q.x * q.x + q.y * q.y + q.z * q.z + q.w * q.w)
        if n < 1e-12:
            continue
        q.x /= n
        q.y /= n
        q.z /= n
        q.w /= n
        by_time[float(t)] = [q.x, q.y, q.z, q.w]

    times = sorted(by_time.keys())
    out = []
    for t in times:
        out.extend(by_time[t])

    sampler = add_sampler(anim, times, out, "VEC4")
    if sampler >= 0:
        anim["channels"].append({
            "sampler": sampler,
            "target": {"node": int(node_index), "path": "rotation"},
        })


def build_bone_nodes(glb):
    # Blender/world authoring axes: +Z up, -Y front.
    bones = [
        ("hips", None, (0.0, 0.0, 0.90)),
        ("spine", "hips", (0.0, 0.0, 0.25)),
        ("head", "spine", (0.0, 0.0, 0.25)),

        ("upper_arm.L", "spine", (-0.35, 0.0, 0.15)),
        ("lower_arm.L", "upper_arm.L", (0.0, 0.0, -0.25)),
        ("hand.L", "lower_arm.L", (0.0, 0.0, -0.25)),

        ("upper_arm.R", "spine", (0.35, 0.0, 0.15)),
        ("lower_arm.R", "upper_arm.R", (0.0, 0.0, -0.25)),
        ("hand.R", "lower_arm.R", (0.0, 0.0, -0.25)),

        ("upper_leg.L", "hips", (-0.22, 0.0, 0.0)),
        ("lower_leg.L", "upper_leg.L", (0.0, 0.0, -0.35)),
        ("foot.L", "lower_leg.L", (0.0, 0.0, -0.35)),

        ("upper_leg.R", "hips", (0.22, 0.0, 0.0)),
        ("lower_leg.R", "upper_leg.R", (0.0, 0.0, -0.35)),
        ("foot.R", "lower_leg.R", (0.0, 0.0, -0.35)),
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

    # Torso / pelvis.
    gc.add_cylinder_z(WHITE, j["hips"], (0.0, 0.0, 0.85), 0.23, 0.30, segments=10, caps=True)
    gc.add_cylinder_z(WHITE, j["spine"], (0.0, 0.0, 1.18), 0.22, 0.50, segments=10, caps=True)

    # Big helmet.
    gc.add_sphere(WHITE, j["head"], (0.0, 0.0, 1.55), 0.25, segments=12, rings=9)

    # Hi-vis helmet band, slightly proud of the helmet.
    gc.add_cylinder_z(YELLOW, j["head"], (0.0, 0.0, 1.55), 0.256, 0.050, segments=14, caps=False)

    # Near-black visor panel on the -Y face.
    gc.add_box(GLASS, j["head"], (0.0, -0.235, 1.55), (0.26, 0.06, 0.20))

    # Orange chest panel and white backpack.
    gc.add_box(ORANGE, j["spine"], (0.0, -0.205, 1.16), (0.14, 0.04, 0.20))
    gc.add_box(PACK, j["spine"], (0.0, 0.23, 1.16), (0.24, 0.08, 0.36))

    # Short arms.
    for side, sign in (("L", -1.0), ("R", 1.0)):
        x = sign * 0.35
        upper = j["upper_arm." + side]
        lower = j["lower_arm." + side]
        hand = j["hand." + side]

        gc.add_box(ORANGE, upper, (x, 0.0, 1.32), (0.14, 0.20, 0.12))
        gc.add_cylinder_z(WHITE, upper, (x, 0.0, 1.225), 0.070, 0.25, segments=8, caps=True)
        gc.add_cylinder_z(WHITE, lower, (x, 0.0, 0.925), 0.060, 0.25, segments=8, caps=True)
        gc.add_sphere(WHITE, hand, (x, 0.0, 0.80), 0.075, segments=8, rings=5)

    # Short legs and orange boots.
    for side, sign in (("L", -1.0), ("R", 1.0)):
        x = sign * 0.22
        upper = j["upper_leg." + side]
        lower = j["lower_leg." + side]
        foot = j["foot." + side]

        gc.add_cylinder_z(WHITE, upper, (x, 0.0, 0.725), 0.090, 0.35, segments=8, caps=True)
        gc.add_cylinder_z(WHITE, lower, (x, 0.0, 0.375), 0.080, 0.35, segments=8, caps=True)
        gc.add_box(ORANGE, foot, (x, -0.11, 0.07), (0.14, 0.28, 0.14))

    # Toothbrush held in the right hand.
    hand_r = j["hand.R"]
    gc.add_box(WHITE, hand_r, (0.35, -0.03, 0.80), (0.020, 0.020, 0.180))
    gc.add_box(YELLOW, hand_r, (0.35, -0.09, 0.87), (0.030, 0.090, 0.110))


def build_mesh(glb, bone_count_hint=15):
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


def build_skin(glb, bone_idx, rest_local, global_pos):
    bone_names = list(bone_idx.keys())

    inv_bind = []
    for name in bone_names:
        tx, ty, tz = global_pos[name]
        # Pure translation inverse, stored column-major.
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

    return skin_idx, bone_names, rest_local


def rad(deg):
    return math.radians(deg)


def build_animations(glb, bone_idx, rest_local):
    # -----------------------------------------------------------------------
    # idle
    # -----------------------------------------------------------------------
    idle = make_animation_builder(glb, "idle")
    dur = 4.0

    add_translation_offset_channel(idle, bone_idx["hips"], rest_local["hips"], [
        (0.0, (0.0, 0.0, 0.0)),
        (1.0, (0.012, 0.008, 0.010)),
        (2.0, (0.0, 0.018, 0.000)),
        (3.0, (-0.012, 0.008, 0.010)),
        (dur, (0.0, 0.0, 0.0)),
    ])

    add_rotation_channel(idle, bone_idx["spine"], [
        (0.0, (0.0, 0.0, 0.0)),
        (1.0, (rad(1.0), rad(0.8), rad(0.4))),
        (2.0, (0.0, -rad(1.0), -rad(0.8))),
        (3.0, (-rad(1.0), rad(0.8), rad(0.4))),
        (dur, (0.0, 0.0, 0.0)),
    ])

    add_rotation_channel(idle, bone_idx["head"], [
        (0.0, (0.0, 0.0, 0.0)),
        (1.0, (-rad(0.8), rad(1.2), -rad(0.6))),
        (2.0, (rad(0.8), -rad(0.9), rad(1.0))),
        (3.0, (-rad(0.8), rad(1.2), -rad(0.6))),
        (dur, (0.0, 0.0, 0.0)),
    ])

    add_rotation_channel(idle, bone_idx["upper_arm.L"], [
        (0.0, (0.0, 0.0, 0.0)),
        (1.0, (rad(1.0), 0.0, -rad(1.8))),
        (2.0, (rad(0.6), 0.0, rad(2.2))),
        (3.0, (rad(1.0), 0.0, -rad(1.8))),
        (dur, (0.0, 0.0, 0.0)),
    ])

    add_rotation_channel(idle, bone_idx["upper_arm.R"], [
        (0.0, (0.0, 0.0, 0.0)),
        (1.0, (rad(1.0), 0.0, rad(1.8))),
        (2.0, (rad(0.6), 0.0, -rad(2.2))),
        (3.0, (rad(1.0), 0.0, rad(1.8))),
        (dur, (0.0, 0.0, 0.0)),
    ])

    finish_animation(idle)

    # -----------------------------------------------------------------------
    # hop
    # -----------------------------------------------------------------------
    hop = make_animation_builder(glb, "hop")
    dur = 3.0

    add_translation_offset_channel(hop, bone_idx["hips"], rest_local["hips"], [
        (0.0, (0.0, 0.0, 0.0)),
        (0.55, (0.0, 0.0, -0.18)),
        (0.85, (0.0, 0.0, -0.16)),
        (1.15, (0.0, 0.0, 0.62)),
        (1.70, (0.0, 0.0, 0.62)),
        (2.15, (0.0, 0.0, -0.10)),
        (2.45, (0.0, 0.0, -0.18)),
        (dur, (0.0, 0.0, 0.0)),
    ])

    for side in ("L", "R"):
        add_rotation_channel(hop, bone_idx["upper_leg." + side], [
            (0.0, (0.0, 0.0, 0.0)),
            (0.55, (rad(-25), 0.0, 0.0)),
            (0.85, (rad(-10), 0.0, 0.0)),
            (1.15, (rad(-65), 0.0, 0.0)),
            (1.70, (rad(-55), 0.0, 0.0)),
            (2.15, (rad(-22), 0.0, 0.0)),
            (2.45, (rad(-32), 0.0, 0.0)),
            (dur, (0.0, 0.0, 0.0)),
        ])

        add_rotation_channel(hop, bone_idx["lower_leg." + side], [
            (0.0, (0.0, 0.0, 0.0)),
            (0.55, (rad(50), 0.0, 0.0)),
            (0.85, (rad(22), 0.0, 0.0)),
            (1.15, (rad(118), 0.0, 0.0)),
            (1.70, (rad(104), 0.0, 0.0)),
            (2.15, (rad(58), 0.0, 0.0)),
            (2.45, (rad(66), 0.0, 0.0)),
            (dur, (0.0, 0.0, 0.0)),
        ])

        add_rotation_channel(hop, bone_idx["foot." + side], [
            (0.0, (0.0, 0.0, 0.0)),
            (0.55, (rad(-22), 0.0, 0.0)),
            (0.85, (rad(-6), 0.0, 0.0)),
            (1.15, (rad(16), 0.0, 0.0)),
            (1.70, (rad(12), 0.0, 0.0)),
            (2.15, (rad(-10), 0.0, 0.0)),
            (2.45, (rad(-16), 0.0, 0.0)),
            (dur, (0.0, 0.0, 0.0)),
        ])

    add_rotation_channel(hop, bone_idx["spine"], [
        (0.0, (0.0, 0.0, 0.0)),
        (0.55, (rad(12), 0.0, 0.0)),
        (0.85, (rad(4), 0.0, 0.0)),
        (1.15, (rad(-4), 0.0, 0.0)),
        (1.70, (rad(-4), 0.0, 0.0)),
        (2.15, (rad(8), 0.0, 0.0)),
        (2.45, (rad(11), 0.0, 0.0)),
        (dur, (0.0, 0.0, 0.0)),
    ])

    add_rotation_channel(hop, bone_idx["head"], [
        (0.0, (0.0, 0.0, 0.0)),
        (0.55, (-rad(10), 0.0, 0.0)),
        (0.85, (-rad(4), 0.0, 0.0)),
        (1.15, (rad(3), 0.0, 0.0)),
        (1.70, (rad(3), 0.0, 0.0)),
        (2.15, (-rad(6), 0.0, 0.0)),
        (2.45, (-rad(10), 0.0, 0.0)),
        (dur, (0.0, 0.0, 0.0)),
    ])

    finish_animation(hop)

    # -----------------------------------------------------------------------
    # sweep
    # -----------------------------------------------------------------------
    sweep = make_animation_builder(glb, "sweep")
    dur = 3.0

    # Raise the right arm forward and keep it up.
    add_rotation_channel(sweep, bone_idx["upper_arm.R"], [
        (0.0, (rad(-72), 0.0, rad(-7))),
        (0.75, (rad(-72), 0.0, rad(-7))),
        (1.50, (rad(-72), 0.0, rad(-7))),
        (2.25, (rad(-72), 0.0, rad(-7))),
        (dur, (rad(-72), 0.0, rad(-7))),
    ])

    # Translate the arm root around its rest offset, so the brush sweeps in X.
    add_translation_offset_channel(sweep, bone_idx["upper_arm.R"], rest_local["upper_arm.R"], [
        (0.0, (0.00, 0.0, 0.0)),
        (0.75, (-0.13, 0.0, 0.0)),
        (1.50, (0.00, 0.0, 0.0)),
        (2.25, (0.13, 0.0, 0.0)),
        (dur, (0.00, 0.0, 0.0)),
    ])

    add_rotation_channel(sweep, bone_idx["lower_arm.R"], [
        (0.0, (rad(-18), 0.0, rad(-4))),
        (0.75, (rad(-24), 0.0, rad(-12))),
        (1.50, (rad(-18), 0.0, rad(-4))),
        (2.25, (rad(-24), 0.0, rad(4))),
        (dur, (rad(-18), 0.0, rad(-4))),
    ])

    add_rotation_channel(sweep, bone_idx["hand.R"], [
        (0.0, (0.0, 0.0, 0.0)),
        (0.75, (0.0, rad(-20), 0.0)),
        (1.50, (0.0, 0.0, 0.0)),
        (2.25, (0.0, rad(20), 0.0)),
        (dur, (0.0, 0.0, 0.0)),
    ])

    # Tiny counterbalance.
    add_rotation_channel(sweep, bone_idx["upper_arm.L"], [
        (0.0, (0.0, 0.0, 0.0)),
        (0.75, (rad(2), 0.0, rad(-3))),
        (1.50, (0.0, 0.0, 0.0)),
        (2.25, (rad(2), 0.0, rad(3))),
        (dur, (0.0, 0.0, 0.0)),
    ])

    finish_animation(sweep)


def main():
    glb = GLBBuilder()

    make_material(glb, "WhiteSuit", [0.92, 0.92, 0.94, 1.0], 0.70)
    make_material(glb, "SafetyOrange", [0.95, 0.25, 0.02, 1.0], 0.65)
    make_material(glb, "HiVisYellow", [0.98, 0.82, 0.05, 1.0], 0.65)
    make_material(glb, "NearBlackGlass", [0.02, 0.03, 0.04, 1.0], 0.22)
    make_material(glb, "BackpackWhite", [0.90, 0.90, 0.92, 1.0], 0.70)

    mesh_index, bone_idx, rest_local, global_pos = build_mesh(glb)

    skin_index, bone_names, rest_local = build_skin(glb, bone_idx, rest_local, global_pos)

    # Skinned mesh node next to the skeleton. Bind-space vertices use authored
    # Blender/world axes, inverse bind matrices make skinning work.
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
