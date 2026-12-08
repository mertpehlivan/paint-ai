"""Lighten a heavy community GLB for rigging/film use (run with Blender in background):

    blender -b -P decimate.py -- in.glb out.glb [--faces 30000] [--tex 2048]

Joins all meshes, collapse-decimates to ~faces triangles, shrinks textures to --tex px, exports GLB (+Y up)."""
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
src, dst = argv[0], argv[1]
faces = int(argv[argv.index("--faces") + 1]) if "--faces" in argv else 30000
tex = int(argv[argv.index("--tex") + 1]) if "--tex" in argv else 2048

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
bpy.ops.object.select_all(action="DESELECT")
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active
n = sum(len(p.vertices) - 2 for p in ob.data.polygons)
if n > faces:
    m = ob.modifiers.new("dec", "DECIMATE")
    m.ratio = faces / n
    bpy.ops.object.modifier_apply(modifier="dec")
for img in bpy.data.images:
    if img.size[0] > tex:
        img.scale(tex, int(img.size[1] * tex / img.size[0]))
        img.pack()
print("faces", n, "->", sum(len(p.vertices) - 2 for p in ob.data.polygons))
bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", use_selection=False, export_image_format="JPEG")
