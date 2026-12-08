"""Lab, run inside Blender: render one mesh from the front at several camera heights, orthographic, on a clear background.

    blender -b -P labs/art-service/view.py -- <mesh.glb> <out stem> <height degrees> [<height degrees> ...]"""
import bpy, math, sys
from mathutils import Vector

mesh, stem, *heights = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=mesh)
corners = [o.matrix_world @ Vector(c) for o in bpy.data.objects if o.type == "MESH" for c in o.bound_box]
low = Vector(min(c[i] for c in corners) for i in range(3))
high = Vector(max(c[i] for c in corners) for i in range(3))
centre, reach = (low + high) / 2, (high - low).length
scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.light = "FLAT"
scene.display.shading.color_type = "TEXTURE"
scene.render.resolution_x = scene.render.resolution_y = 512
scene.render.film_transparent = True
scene.render.image_settings.color_mode = "RGBA"
camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
scene.collection.objects.link(camera)
scene.camera = camera
camera.data.type = "ORTHO"
camera.data.ortho_scale = reach * 1.05
for height in heights:
    tilt = math.radians(float(height))
    camera.location = centre + Vector((0, -math.cos(tilt), math.sin(tilt))) * reach * 3
    camera.rotation_euler = (camera.location - centre).to_track_quat("Z", "Y").to_euler()
    scene.render.filepath = f"{stem}.{height}.png"
    bpy.ops.render.render(write_still=True)
