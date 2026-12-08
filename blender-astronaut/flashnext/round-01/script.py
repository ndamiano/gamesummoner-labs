import os
import sys
import json
import struct
import math

# This script must not create auxiliary Python caches or other files.
sys.dont_write_bytecode = True

from mathutils import Vector, Euler, Quaternion


ARRAY_BUFFER = 34962
COMP_FLOAT = 5126
COMP_USHORT = 5123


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
        bv = {"buffer": 0, "byteOffset": self.bin_size, "byteLength": len(data)}
        if target is not None:
            bv["target"] = target
        self.json["bufferViews"].append(bv)
        self.bin_parts.append(data)
        self.bin_size += len(data)
        return idx

    def add_float_accessor(self, values, type_str, count_per_elem, min_max=None, target=None):
        if not values:
            return -1
        data = struct.pack("<" + "f" * len(values), *values)
        bv = self.add_buffer_view(data, target=target)
        acc = {
            "componentType": COMP_FLOAT,
            "count": len(values) // count_per_elem,
            "type": type_str,
            "bufferView": bv,
        }
        if min_max is not None:
            acc["min"] = list(min_max[0])
            acc["max"] = list(min_max[1])
        self.json["accessors"].append(acc)
        return len(self.json["accessors"]) - 1

    def add_ushort_accessor(self, values, type_str, count_per_elem, target=None):
        if not values:
            return -1
        data = struct.pack("<" + "H" * len(values), *values)
        bv = self.add_buffer_view(data, target=target)
        self.json["accessors"].append({
            "componentType": COMP_USHORT,
            "count": len(values) // count_per_elem,
            "type": type_str,
            "bufferView": bv,
        })
        return len(self.json["accessors"]) - 1

    def write(self, path):
        self._align(4)
        self.json["buffers"].append({
            "byteLength": self.bin_size,
            "uri": None,
        })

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


def make_material(glb, name, color, roughness=0.72):
    idx = len(glb.json["materials"])
    glb.json["materials"].append({
        "name": name,
        "doubleSided": True,
        "pbrMetallicRoughness": {
            "baseColorFactor": color,
            "metallicFactor": 0.0,
            "roughnessFactor": roughness,
        },
    })
    return idx


def add_animation_builder(glb, name):
    anim = {
        "name": name,
        "channels": [],
        "samplers": [],
        "glb": glb,
    }
    return anim


def add_sampler(anim, times, values, out_type):
    glb = anim["glb"]
    if not times:
        return -1

    times = [float(t) for t in sorted(set(times))]
    min_max = ([min(times)], [max(times)])
    input_acc = glb.add_float_accessor(times, "SCALAR", 1, min_max=min_max)

    output_acc = glb.add_float_accessor(values, out_type, 3 if out_type == "VEC3" else 4)

    idx = len(anim["samplers"])
    anim["samplers"].append({"input": input_acc, "output": output_acc})
    return idx


def anim_translation(anim, bone_node, keys):
    by_time = {}
    for t, value in keys:
        by_time[float(t)] = [float(value[0]), float(value[1]), float(value[2])]

    times = sorted(by_time.keys())
    out = []
    for t in times:
        out.extend(by_time[t])

    s = add_sampler(anim, times, out, "VEC3")
    if s >= 0:
        anim["channels"].append({
            "sampler": s,
            "target": {"node": bone_node, "path": "translation"},
        })


def anim_rotation_euler(anim, bone_node, keys):
    by_time = {}
    for t, euler in keys:
        q = Euler((float(euler[0]), float(euler[1]), float(euler[2])), "XYZ").to_quaternion()
        n = math.sqrt(q.x * q.x + q.y * q.y + q.z * q.z + q.w * q.w)
        if n > 1e-12:
            q.x /= n
            q.y /= n
            q.z /= n
            q.w /= n
        by_time[float(t)] = [q.x, q.y, q.z, q.w]

    times = sorted(by_time.keys())
    out = []
    for t in times:
        out.extend(by_time[t])

    s = add_sampler(anim, times, out, "VEC4")
    if s >= 0:
        anim["channels"].append({
            "sampler": s,
            "target": {"node": bone_node, "path": "rotation"},
        })


def finish_animation(anim):
    glb = anim["glb"]
    glb.json["animations"].append({
        "name": anim["name"],
        "channels": anim["channels"],
        "samplers": anim["samplers"],
    })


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

        j = [joint, 0, 0, 0]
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
            # normal, tangent_u, tangent_v with u x v == normal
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

    def add_cylinder(self, mat, joint, center, radius, height, segments=10, caps=True):
        cx, cy, cz = center
        y0 = cy - height * 0.5
        y1 = cy + height * 0.5

        bottom = []
        top = []
        for i in range(segments):
            phi = i * 2.0 * math.pi / segments
            x = cx + radius * math.cos(phi)
            z = cz + radius * math.sin(phi)
            bottom.append(Vector((x, y0, z)))
            top.append(Vector((x, y1, z)))

        bottom_center = Vector((cx, y0, cz))
        top_center = Vector((cx, y1, cz))

        for i in range(segments):
            j = (i + 1) % segments
            b0 = bottom[i]
            b1 = bottom[j]
            t0 = top[i]
            t1 = top[j]
            self.add_quad(mat, joint, b0, b1, t1, t0, center=(cx, cy, cz))

        if caps:
            for i in range(segments):
                j = (i + 1) % segments
                self.add_tri(mat, joint, top_center, top[i], top[j], center=(cx, cy, cz))
                self.add_tri(mat, joint, bottom_center, bottom[j], bottom[i], center=(cx, cy, cz))

    def add_sphere(self, mat, joint, center, radius, segments=10, rings=7):
        cx, cy, cz = center
        segments = max(4, segments)
        rings = max(3, rings)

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


def build_bone_nodes(glb):
    bones = [
        {"name": "hips", "parent": None, "local": (0.0, 0.90, 0.0)},
        {"name": "spine", "parent": "hips", "local": (0.0, 0.25, 0.0)},
        {"name": "head", "parent": "spine", "local": (0.0, 0.25, 0.0)},

        {"name": "upper_arm.L", "parent": "spine", "local": (-0.35, 0.15, 0.0)},
        {"name": "lower_arm.L", "parent": "upper_arm.L", "local": (0.0, -0.25, 0.0)},
        {"name": "hand.L", "parent": "lower_arm.L", "local": (0.0, -0.25, 0.0)},

        {"name": "upper_arm.R", "parent": "spine", "local": (0.35, 0.15, 0.0)},
        {"name": "lower_arm.R", "parent": "upper_arm.R", "local": (0.0, -0.25, 0.0)},
        {"name": "hand.R", "parent": "lower_arm.R", "local": (0.0, -0.25, 0.0)},

        {"name": "upper_leg.L", "parent": "hips", "local": (-0.22, 0.0, 0.0)},
        {"name": "lower_leg.L", "parent": "upper_leg.L", "local": (0.0, -0.35, 0.0)},
        {"name": "foot.L", "parent": "lower_leg.L", "local": (0.0, -0.35, 0.0)},

        {"name": "upper_leg.R", "parent": "hips", "local": (0.22, 0.0, 0.0)},
        {"name": "lower_leg.R", "parent": "upper_leg.R", "local": (0.0, -0.35, 0.0)},
        {"name": "foot.R", "parent": "lower_leg.R", "local": (0.0, -0.35, 0.0)},
    ]

    bone_idx = {}
    global_pos = {}

    for bone in bones:
        name = bone["name"]
        parent = bone["parent"]
        local = bone["local"]

        idx = len(glb.json["nodes"])
        bone_idx[name] = idx

        node = {"name": name}
        if any(abs(x) > 1e-12 for x in local):
            node["translation"] = list(local)
        glb.json["nodes"].append(node)

        pg = global_pos.get(parent, (0.0, 0.0, 0.0))
        global_pos[name] = (pg[0] + local[0], pg[1] + local[1], pg[2] + local[2])

        if parent is not None:
            pidx = bone_idx[parent]
            glb.json["nodes"][pidx].setdefault("children", []).append(idx)

    return bone_idx, global_pos


def build_geometry(gc, bone_idx):
    WHITE = 0
    ORANGE = 1
    YELLOW = 2
    GLASS = 3
    BACKPACK_WHITE = 4

    j = bone_idx

    # Torso / pelvis.
    gc.add_cylinder(WHITE, j["hips"], (0.0, 0.85, 0.0), 0.23, 0.30, segments=10, caps=True)
    gc.add_cylinder(WHITE, j["spine"], (0.0, 1.18, 0.0), 0.22, 0.50, segments=10, caps=True)
    gc.add_cylinder(WHITE, j["head"], (0.0, 1.42, 0.0), 0.10, 0.12, segments=8, caps=False)

    # Big helmet + near-black visor + hi-vis yellow band.
    gc.add_sphere(WHITE, j["head"], (0.0, 1.55, 0.0), 0.25, segments=10, rings=7)
    gc.add_cylinder(YELLOW, j["head"], (0.0, 1.55, 0.0), 0.246, 0.045, segments=12, caps=False)
    gc.add_box(GLASS, j["head"], (0.0, 1.55, -0.205), (0.26, 0.20, 0.06))

    # Safety-orange chest panel and backpack.
    gc.add_box(ORANGE, j["spine"], (0.0, 1.16, -0.205), (0.14, 0.20, 0.04))
    gc.add_box(BACKPACK_WHITE, j["spine"], (0.0, 1.16, 0.225), (0.24, 0.36, 0.08))

    # Short arms.
    for side, sign in (("L", -1.0), ("R", 1.0)):
        upper = j["upper_arm." + side]
        lower = j["lower_arm." + side]
        hand = j["hand." + side]
        x = sign * 0.35

        gc.add_box(ORANGE, upper, (x, 1.32, 0.0), (0.14, 0.12, 0.22))
        gc.add_cylinder(WHITE, upper, (x, 1.225, 0.0), 0.070, 0.25, segments=8, caps=True)
        gc.add_cylinder(WHITE, lower, (x, 0.925, 0.0), 0.060, 0.25, segments=8, caps=True)
        gc.add_sphere(WHITE, hand, (x, 0.80, 0.0), 0.075, segments=8, rings=5)

    # Short legs + orange boot blocks.
    for side, sign in (("L", -1.0), ("R", 1.0)):
        upper = j["upper_leg." + side]
        lower = j["lower_leg." + side]
        foot = j["foot." + side]
        x = sign * 0.22

        gc.add_cylinder(WHITE, upper, (x, 0.725, 0.0), 0.090, 0.35, segments=8, caps=True)
        gc.add_cylinder(WHITE, lower, (x, 0.375, 0.0), 0.080, 0.35, segments=8, caps=True)
        gc.add_box(ORANGE, foot, (x, 0.07, -0.12), (0.14, 0.14, 0.28))

    # Toothbrush held in the right hand: white handle, yellow head.
    hand_r = j["hand.R"]
    gc.add_box(WHITE, hand_r, (0.35, 0.88, -0.03), (0.022, 0.18, 0.022))
    gc.add_box(YELLOW, hand_r, (0.35, 0.97, -0.09), (0.030, 0.10, 0.026))


def build_mesh(glb, bone_count):
    gc = GeometryCollector()
    bone_idx, global_pos = build_bone_nodes(glb)
    build_geometry(gc, bone_idx)

    mesh_prims = []
    for material_index, data in gc.prims.items():
        pos = data["POSITION"]
        if not pos:
            continue

        normal = data["NORMAL"]
        joints = data["JOINTS_0"]
        vertex_count = len(pos) // 3

        # POSITION min/max are required.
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

        pos_acc = glb.add_float_accessor(pos, "VEC3", 3, min_max=(minp, maxp), target=ARRAY_BUFFER)
        norm_acc = glb.add_float_accessor(normal, "VEC3", 3, target=ARRAY_BUFFER)
        joints_acc = glb.add_ushort_accessor(joints, "VEC4", 4, target=ARRAY_BUFFER)

        weights = []
        for _ in range(vertex_count):
            weights.extend((1.0, 0.0, 0.0, 0.0))
        weights_acc = glb.add_float_accessor(weights, "VEC4", 4, target=ARRAY_BUFFER)

        mesh_prims.append({
            "attributes": {
                "POSITION": pos_acc,
                "NORMAL": norm_acc,
                "JOINTS_0": joints_acc,
                "WEIGHTS_0": weights_acc,
            },
            "material": material_index,
        })

    mesh_idx = len(glb.json["meshes"])
    glb.json["meshes"].append({
        "name": "AstronautMesh",
        "primitives": mesh_prims,
    })

    return mesh_idx, bone_idx, global_pos


def build_skin(glb, bone_idx, global_pos, bone_names):
    mat4 = []
    for name in bone_names:
        tx, ty, tz = global_pos[name]
        # Inverse of a pure translation matrix, stored column-major.
        mat4.extend([
            1.0, 0.0, 0.0, 0.0,
            0.0, 1.0, 0.0, 0.0,
            0.0, 0.0, 1.0, 0.0,
            -tx, -ty, -tz, 1.0,
        ])

    inv_acc = glb.add_float_accessor(mat4, "MAT4", 16)

    joints = [bone_idx[n] for n in bone_names]
    root = bone_idx["hips"]

    glb.json["skins"].append({
        "name": "AstronautSkin",
        "skeleton": root,
        "joints": joints,
        "inverseBindMatrices": inv_acc,
    })

    return 0


def build_animations(glb, bone_idx):
    def r(x):
        return math.radians(x)

    # --- idle: breathing and a slight sway ------------------------------------
    idle = add_animation_builder(glb, "idle")
    dur = 4.0

    anim_translation(idle, bone_idx["hips"], [
        (0.0, (0.0, 0.0, 0.0)),
        (1.0, (0.012, 0.008, 0.0)),
        (2.0, (0.0, 0.016, 0.0)),
        (3.0, (-0.012, 0.008, 0.0)),
        (dur, (0.0, 0.0, 0.0)),
    ])

    anim_rotation_euler(idle, bone_idx["spine"], [
        (0.0, (0.0, 0.0, 0.0)),
        (1.0, (r(1.2), r(0.8), r(0.4))),
        (2.0, (0.0, -r(1.0), -r(0.8))),
        (3.0, (-r(1.2), r(0.8), r(0.4))),
        (dur, (0.0, 0.0, 0.0)),
    ])

    anim_rotation_euler(idle, bone_idx["head"], [
        (0.0, (0.0, 0.0, 0.0)),
        (1.0, (-r(0.8), r(1.2), -r(0.6))),
        (2.0, (r(0.8), -r(0.9), r(1.0))),
        (3.0, (-r(0.8), r(1.2), -r(0.6))),
        (dur, (0.0, 0.0, 0.0)),
    ])

    anim_rotation_euler(idle, bone_idx["upper_arm.L"], [
        (0.0, (0.0, 0.0, 0.0)),
        (1.0, (r(1.0), 0.0, -r(1.8))),
        (2.0, (r(0.6), 0.0, r(2.2))),
        (3.0, (r(1.0), 0.0, -r(1.8))),
        (dur, (0.0, 0.0, 0.0)),
    ])

    anim_rotation_euler(idle, bone_idx["upper_arm.R"], [
        (0.0, (0.0, 0.0, 0.0)),
        (1.0, (r(1.0), 0.0, r(1.8))),
        (2.0, (r(0.6), 0.0, -r(2.2))),
        (3.0, (r(1.0), 0.0, r(1.8))),
        (dur, (0.0, 0.0, 0.0)),
    ])

    finish_animation(idle)

    # --- hop: crouch, low-gravity floating rise, tuck, soft landing ---------
    hop = add_animation_builder(glb, "hop")
    dur = 3.0

    anim_translation(hop, bone_idx["hips"], [
        (0.0, (0.0, 0.0, 0.0)),
        (0.55, (0.0, -0.18, 0.0)),
        (0.85, (0.0, -0.16, 0.0)),
        (1.15, (0.0, 0.62, 0.0)),
        (1.70, (0.0, 0.62, 0.0)),
        (2.15, (0.0, -0.10, 0.0)),
        (2.45, (0.0, -0.18, 0.0)),
        (dur, (0.0, 0.0, 0.0)),
    ])

    for side in ("L", "R"):
        upper_leg = bone_idx["upper_leg." + side]
        lower_leg = bone_idx["lower_leg." + side]
        foot = bone_idx["foot." + side]

        anim_rotation_euler(hop, upper_leg, [
            (0.0, (0.0, 0.0, 0.0)),
            (0.55, (r(38), 0.0, 0.0)),
            (0.85, (r(12), 0.0, 0.0)),
            (1.15, (r(68), 0.0, 0.0)),
            (1.70, (r(58), 0.0, 0.0)),
            (2.15, (r(30), 0.0, 0.0)),
            (2.45, (r(45), 0.0, 0.0)),
            (dur, (0.0, 0.0, 0.0)),
        ])

        anim_rotation_euler(hop, lower_leg, [
            (0.0, (0.0, 0.0, 0.0)),
            (0.55, (r(-65), 0.0, 0.0)),
            (0.85, (r(-18), 0.0, 0.0)),
            (1.15, (r(-115), 0.0, 0.0)),
            (1.70, (r(-105), 0.0, 0.0)),
            (2.15, (r(-60), 0.0, 0.0)),
            (2.45, (r(-75), 0.0, 0.0)),
            (dur, (0.0, 0.0, 0.0)),
        ])

        anim_rotation_euler(hop, foot, [
            (0.0, (0.0, 0.0, 0.0)),
            (0.55, (r(22), 0.0, 0.0)),
            (0.85, (r(6), 0.0, 0.0)),
            (1.15, (r(-18), 0.0, 0.0)),
            (1.70, (r(-14), 0.0, 0.0)),
            (2.15, (r(10), 0.0, 0.0)),
            (2.45, (r(16), 0.0, 0.0)),
            (dur, (0.0, 0.0, 0.0)),
        ])

    anim_rotation_euler(hop, bone_idx["spine"], [
        (0.0, (0.0, 0.0, 0.0)),
        (0.55, (r(-14), 0.0, 0.0)),
        (0.85, (r(-4), 0.0, 0.0)),
        (1.15, (r(6), 0.0, 0.0)),
        (1.70, (r(6), 0.0, 0.0)),
        (2.15, (r(-8), 0.0, 0.0)),
        (2.45, (r(-12), 0.0, 0.0)),
        (dur, (0.0, 0.0, 0.0)),
    ])

    anim_rotation_euler(hop, bone_idx["head"], [
        (0.0, (0.0, 0.0, 0.0)),
        (0.55, (r(12), 0.0, 0.0)),
        (0.85, (r(4), 0.0, 0.0)),
        (1.15, (r(-4), 0.0, 0.0)),
        (1.70, (r(-4), 0.0, 0.0)),
        (2.15, (r(6), 0.0, 0.0)),
        (2.45, (r(10), 0.0, 0.0)),
        (dur, (0.0, 0.0, 0.0)),
    ])

    finish_animation(hop)

    # --- sweep: right arm side-to-side with toothbrush ----------------------
    sweep = add_animation_builder(glb, "sweep")
    dur = 3.0

    # Keep the right arm raised and pointed forward.
    anim_rotation_euler(sweep, bone_idx["upper_arm.R"], [
        (0.0, (r(72), 0.0, r(-8))),
        (0.75, (r(72), 0.0, r(-8))),
        (1.50, (r(72), 0.0, r(-8))),
        (2.25, (r(72), 0.0, r(-8))),
        (dur, (r(72), 0.0, r(-8))),
    ])

    # Side-to-side translation of the right arm root.
    anim_translation(sweep, bone_idx["upper_arm.R"], [
        (0.0, (0.0, 0.0, 0.0)),
        (0.75, (-0.13, 0.0, 0.0)),
        (1.50, (0.0, 0.0, 0.0)),
        (2.25, (0.13, 0.0, 0.0)),
        (dur, (0.0, 0.0, 0.0)),
    ])

    # Small forearm bend and wrist orientation following the sweep.
    anim_rotation_euler(sweep, bone_idx["lower_arm.R"], [
        (0.0, (r(-22), 0.0, r(-8))),
        (0.75, (r(-26), 0.0, r(-14))),
        (1.50, (r(-22), 0.0, r(-8))),
        (2.25, (r(-26), 0.0, r(-2))),
        (dur, (r(-22), 0.0, r(-8))),
    ])

    anim_rotation_euler(sweep, bone_idx["hand.R"], [
        (0.0, (0.0, 0.0, 0.0)),
        (0.75, (0.0, r(-24), 0.0)),
        (1.50, (0.0, 0.0, 0.0)),
        (2.25, (0.0, r(24), 0.0)),
        (dur, (0.0, 0.0, 0.0)),
    ])

    # Tiny left-arm counterbalance.
    anim_rotation_euler(sweep, bone_idx["upper_arm.L"], [
        (0.0, (0.0, 0.0, 0.0)),
        (0.75, (r(2), 0.0, r(-3))),
        (1.50, (0.0, 0.0, 0.0)),
        (2.25, (r(2), 0.0, r(3))),
        (dur, (0.0, 0.0, 0.0)),
    ])

    finish_animation(sweep)


def main():
    glb = GLBBuilder()

    # Plain base-colour materials.
    make_material(glb, "WhiteSuit", [0.92, 0.92, 0.94, 1.0], 0.70)
    make_material(glb, "SafetyOrange", [0.95, 0.25, 0.02, 1.0], 0.65)
    make_material(glb, "HiVisYellow", [0.98, 0.82, 0.05, 1.0], 0.65)
    make_material(glb, "NearBlackGlass", [0.02, 0.03, 0.04, 1.0], 0.20)
    make_material(glb, "BackpackWhite", [0.90, 0.90, 0.92, 1.0], 0.70)

    # Geometry + skeleton.
    mesh_index, bone_idx, global_pos = build_mesh(glb, 15)

    bone_names = list(bone_idx.keys())
    skin_index = build_skin(glb, bone_idx, global_pos, bone_names)

    # Skinned mesh node as a sibling of the skeleton root. This avoids double
    # transformation while keeping the bind-space vertex positions in world.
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

    build_animations(glb, bone_idx)

    out_dir = os.environ["OUT"]
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "astronaut.glb")

    glb.write(out_path)


if __name__ == "__main__":
    main()
