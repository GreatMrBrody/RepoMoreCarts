"""TALL and BIG BOII C.A.R.T.: the raised end walls beside the notches showed different parts of a cushion on the left and on the right, so a seam
was missing or cut off. Both halves get the same mirrored cushion: a seam in the corner and, at the back, along the edge of the notch.
Only UVs change. Run after straighten_walls.py and equalize_wall_cushions.py.

usage: blender --background <tall or big body .blend> --python fix_end_cushions.py -- <out .blend>
Blender axes: Z up, front -Y.
"""
import bpy, sys

out = sys.argv[sys.argv.index("--") + 1]
CORNER_U, NOTCH_U, TIP_U = 81, 224.5, 206       # seam centre lines of the atlas cushion; the front ends in a tip without a seam
BOTTOM_Z, BOTTOM_V = 0.315, 621                 # with the wall below: a seam as wide as on the side walls
me = bpy.data.objects["Item Cart Medium/Cart Mesh"].data
uv = me.uv_layers.active.data
if min(v.co.y for v in me.vertices) > -1.5:     # the TALL shows the game's own cushions: their dark seams lie a little farther out
    CORNER_U, NOTCH_U = 77, 227.5
count = {"back": 0, "front": 0}
for p in me.polygons:
    vs = [me.vertices[me.loops[i].vertex_index].co for i in p.loop_indices]
    px = [(uv[i].uv.x * 1024, 1024 - uv[i].uv.y * 1024) for i in p.loop_indices]
    if abs(p.normal.y) < .8 or min(v.z for v in vs) < BOTTOM_Z - .003 or max(v.z for v in vs) < .5:
        continue
    if not all(69 <= u <= 521 and 511 <= v <= 765 for u, v in px):
        continue
    back = p.center.y > 0
    count["back" if back else "front"] += 1
    for i, c, (u, v) in zip(p.loop_indices, vs, px):
        u = CORNER_U if abs(c.x) > .4 else NOTCH_U if back else TIP_U
        v = BOTTOM_V if c.z < BOTTOM_Z + .003 else v
        uv[i].uv = (u / 1024, 1 - v / 1024)
if min(count.values()) == 0:
    raise SystemExit(f"end walls not recognised: {count}")
print("end wall cushions:", count)
bpy.ops.wm.save_as_mainfile(filepath=out, copy=True)
