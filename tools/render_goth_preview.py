"""Preview of the MOBILE GRAVE as it is put together in game: a new body (already in the open .blend), the game's handle
(only the handle triangles of the Pocket C.A.R.T. body are kept), the game's value screen, and the Hauler's valuable box as
the lid with a replacement albedo. Renders views side by side.

usage: blender --background <cart scene .blend> --python render_goth_preview.py -- <HaulerBox.blend> <lid albedo .png> <out .png>
       [--keep-game-body]

<cart scene .blend>: GameAssets/CartSmall/CartSmall.blend (or a copy with the new body added). Blender axes: Z up, front -Y.
<HaulerBox.blend>:   GameAssets/HaulerBox/HaulerBox.blend (extract.py + build_blend.py on the Hauler's "Item Valuable Box").
Nothing of the game is shipped; this is only a preview. The lid placement approximates MobileGraveCart.MountBox:
scaled in x/y to the opening, the doors' top at z 0.424, side "ears" of the base flattened to |x| 0.263.
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
hauler_blend, lid_albedo, out = (os.path.abspath(a) for a in argv[:3])
keep_body = "--keep-game-body" in argv

# handle triangles of the game body (Blender axes), see NOTES.md "Gotický model"
HANDLE_ZMIN, HANDLE_YMIN, HANDLE_XC, HANDLE_XHALF = 0.345, 0.38, -0.02, 0.27
OPEN_X0, OPEN_X1, OPEN_Y0, OPEN_Y1, LID_TOP = -0.333, 0.292, -0.329, 0.328, 0.424
BOX_HALF_WIDTH = 0.263

scene = bpy.context.scene
body = next(o for o in scene.objects if o.type == "MESH" and o.name.endswith("Cart Mesh"))
if not keep_body:
    bm = bmesh.new()
    bm.from_mesh(body.data)
    mw = body.matrix_world
    drop = []
    for f in bm.faces:
        if not all((lambda c: c.z > HANDLE_ZMIN and c.y > HANDLE_YMIN and abs(c.x - HANDLE_XC) < HANDLE_XHALF)(mw @ v.co)
                   for v in f.verts):
            drop.append(f)
    bmesh.ops.delete(bm, geom=drop, context="FACES")
    bm.to_mesh(body.data)
    bm.free()

# lid: append the Hauler box parts
names = ["Item Valuable Box/Item Valuable Box Base",
         "Item Valuable Box/Storage Box Hinge 1/Item Valuable Box Door L",
         "Item Valuable Box/Storage Box Hinge 2/Item Valuable Box Door R"]
with bpy.data.libraries.load(hauler_blend) as (src, dst):
    dst.objects = [n for n in src.objects if n in names]
lid = [o for o in dst.objects if o is not None]
for o in lid:
    scene.collection.objects.link(o)
    o.data = o.data.copy()
    o.data.transform(o.matrix_world)
    o.matrix_world.identity()
base = next(o for o in lid if o.name.endswith("Box Base"))
for v in base.data.vertices:        # Blender x = -Unity x; flatten the ears
    v.co.x = max(-BOX_HALF_WIDTH, min(BOX_HALF_WIDTH, v.co.x))
doors = [o for o in lid if "Door" in o.name]
pts = [v.co for o in doors for v in o.data.vertices]
dlo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
dhi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
sx = (OPEN_X1 - OPEN_X0) / (dhi.x - dlo.x)
sy = (OPEN_Y1 - OPEN_Y0) / (dhi.y - dlo.y)
cx, cy = (dlo.x + dhi.x) / 2, (dlo.y + dhi.y) / 2
for o in lid:
    for v in o.data.vertices:
        v.co = Vector(((v.co.x - cx) * sx + (OPEN_X0 + OPEN_X1) / 2,
                       (v.co.y - cy) * sy + (OPEN_Y0 + OPEN_Y1) / 2,
                       v.co.z - dhi.z + LID_TOP))
for img in bpy.data.images:
    if img.name.startswith("item valuable box_DefaultMaterial_BaseColor"):
        if img.packed_file:
            img.unpack(method="REMOVE")
        img.filepath = lid_albedo
        img.reload()

objs = [o for o in scene.objects if o.type == "MESH" and o.visible_get()]
pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
ctr, size = (lo + hi) / 2, (hi - lo).length

for o in [o for o in scene.objects if o.type in ("CAMERA", "LIGHT")]:
    bpy.data.objects.remove(o, do_unlink=True)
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
scene.cycles.samples = 32
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 900, 700
scene.view_settings.view_transform = "Standard"

VIEWS = [Vector((1.2, -1.6, 1.1)), Vector((-0.25, -1.8, 0.7)), Vector((-1.7, -0.3, 0.6)), Vector((-1.2, 1.6, 1.1))]
parts = []
for i, d in enumerate(VIEWS):
    d = d.normalized() * size * 1.35
    cam.location = ctr + d
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    path = out[:-4] + f"_view{i}.png"
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    parts.append(path)

imgs = [bpy.data.images.load(p) for p in parts]
w, h = imgs[0].size
rows = []
for im in imgs:
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    rows.append(a.reshape(h, w, 4))
grid = np.concatenate([np.concatenate(rows[2:], axis=1), np.concatenate(rows[:2], axis=1)], axis=0)  # bottom row first
combo = bpy.data.images.new("combo", w * 2, h * 2)
combo.pixels.foreach_set(grid.ravel())
combo.filepath_raw = out
combo.file_format = "PNG"
combo.save()
for p in parts:
    os.remove(p)
print("preview", out)
