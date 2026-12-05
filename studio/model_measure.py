"""Run inside Blender: imports the model at $OUT and prints what a rigger needs to know about it, as text."""
import os
import bpy
from mathutils import Vector

BANDS = 12

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.environ["OUT"])
shapes = {bone.custom_shape for o in bpy.context.scene.objects if o.type == "ARMATURE" for bone in o.pose.bones}
shown = [o for o in bpy.context.scene.objects if o not in shapes]
meshes = [o for o in shown if o.type == "MESH"]
points = [o.matrix_world @ v.co for o in meshes for v in o.data.vertices]
low = Vector(min(p[i] for p in points) for i in range(3))
high = Vector(max(p[i] for p in points) for i in range(3))
print("REPORT objects after import: " + ", ".join(f"{o.name!r} ({o.type})" for o in shown))
print(f"REPORT {len(points)} vertices, {sum(len(o.data.polygons) for o in meshes)} faces, "
      f"materials: {sorted({m.name for o in meshes for m in o.data.materials if m})}")
print("REPORT bounds in Blender after import (x, y, z up): "
      f"min ({low.x:.3f}, {low.y:.3f}, {low.z:.3f}) max ({high.x:.3f}, {high.y:.3f}, {high.z:.3f})")
print("REPORT slices from bottom to top (z band: x from..to, y from..to, vertices):")
step = (high.z - low.z) / BANDS
for band in range(BANDS):
    inside = [p for p in points if low.z + band * step <= p.z <= low.z + (band + 1) * step]
    if inside:
        print(f"REPORT  z {low.z + band * step:.3f}..{low.z + (band + 1) * step:.3f}: "
              f"x {min(p.x for p in inside):.3f}..{max(p.x for p in inside):.3f}, "
              f"y {min(p.y for p in inside):.3f}..{max(p.y for p in inside):.3f}, {len(inside)}")
