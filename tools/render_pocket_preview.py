"""Render the Pocket C.A.R.T. (MOBILE GRAVE base) with a replacement body albedo: two views side by side.

usage: blender --background <CartSmall.blend> --python render_pocket_preview.py -- <albedo .png> <out .png>

CartSmall.blend comes from GameAssets/tools (extract.py + build_blend.py on "Item Cart Small"); nothing of it is shipped.
The image "PORTABLE CART_Cart Base.001_BaseColor.png" is swapped for <albedo>; everything else stays as in the game.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
albedo, out = os.path.abspath(argv[0]), os.path.abspath(argv[1])

for img in bpy.data.images:
    if img.name.startswith("PORTABLE CART_Cart Base.001_BaseColor"):
        img.unpack(method="REMOVE") if img.packed_file else None
        img.filepath = albedo
        img.reload()

scene = bpy.context.scene
objs = [o for o in scene.objects if o.type == "MESH" and o.visible_get()]
pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
ctr, size = (lo + hi) / 2, (hi - lo).length

cam = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam"))
scene.collection.objects.link(cam)
scene.camera = cam
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 3.5
sun.rotation_euler = (math.radians(40), math.radians(10), math.radians(30))
scene.collection.objects.link(sun)
world = bpy.data.worlds.new("W")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.30, 0.32, 0.30, 1)
scene.world = world
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 24
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 900, 700
scene.view_settings.view_transform = "Standard"

parts = []
for i, d in enumerate([Vector((1.2, -1.6, 1.1)), Vector((-1.2, 1.6, 1.1))]):
    d = d.normalized() * size * 1.35
    cam.location = ctr + d
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    path = out[:-4] + f"_view{i}.png"
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    parts.append(path)

# side by side
a, b = (bpy.data.images.load(p) for p in parts)
w, h = a.size
combo = bpy.data.images.new("combo", w * 2, h)
import numpy as np
pa = np.empty(w * h * 4, np.float32); a.pixels.foreach_get(pa)
pb = np.empty(w * h * 4, np.float32); b.pixels.foreach_get(pb)
px = np.concatenate([pa.reshape(h, w, 4), pb.reshape(h, w, 4)], axis=1)
combo.pixels.foreach_set(px.ravel())
combo.filepath_raw = out
combo.file_format = "PNG"
combo.save()
for p in parts:
    os.remove(p)
print("preview", out)
