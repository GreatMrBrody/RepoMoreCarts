"""Render the Pocket C.A.R.T. (MOBILE GRAVE base) with a replacement body albedo: three views side by side
(front-left, front, back), with a dark stand-in for the orb box lid. Decorations already in the .blend are rendered too.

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

# stand-in for the orb box lid (the Hauler box is not part of CartSmall.blend): dark plate in the opening, Blender axes
lid_mesh = bpy.data.meshes.new("Lid Placeholder")
x0, x1, y0, y1, z = -0.333, 0.292, -0.329, 0.328, 0.424
lid_mesh.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)])
lid = bpy.data.objects.new("Lid Placeholder", lid_mesh)
lid_mat = bpy.data.materials.new("Lid Placeholder")
lid_mat.diffuse_color = (0.05, 0.05, 0.06, 1)
lid_mat.use_nodes = True
lid_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.04, 0.04, 0.05, 1)
lid_mesh.materials.append(lid_mat)
scene.collection.objects.link(lid)

objs =[o for o in scene.objects if o.type == "MESH" and o.visible_get()]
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
VIEWS = [Vector((1.2, -1.6, 1.1)), Vector((-0.25, -1.8, 0.7)), Vector((-1.2, 1.6, 1.1))]   # front-left, front, back
for i, d in enumerate(VIEWS):
    d = d.normalized() * size * 1.35
    cam.location = ctr + d
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    path = out[:-4] + f"_view{i}.png"
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    parts.append(path)

# side by side
import numpy as np
imgs = [bpy.data.images.load(p) for p in parts]
w, h = imgs[0].size
rows = []
for im in imgs:
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    rows.append(a.reshape(h, w, 4))
combo = bpy.data.images.new("combo", w * len(imgs), h)
combo.pixels.foreach_set(np.concatenate(rows, axis=1).ravel())
combo.filepath_raw = out
combo.file_format = "PNG"
combo.save()
for p in parts:
    os.remove(p)
print("preview", out)
