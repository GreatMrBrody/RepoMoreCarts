"""LONG, BIG BOII and TALL C.A.R.T.: the cushions on the inner side walls get the same rows as the floor (equalize_floor_cushions.py), so the seams meet.
Only cuts the wall faces at the row boundaries and sets their UVs; the shape stays.

usage: blender --background <long cart .blend> --python equalize_wall_cushions.py -- <out .blend>
The raised (already straightened) walls of the TALL and BIG BOII get the same rows.
Blender axes: Z up, front -Y.
"""
import bpy, bmesh, sys

out = sys.argv[sys.argv.index("--") + 1]
TOP_Y = 0.778
CELLS = ((81, 224), (224, 367), (367, 513), (224, 367))
WALL_X, Z0, Z1, V0, V1 = 0.482, -0.123, 0.315, 516, 623             # wall bottom / top and their atlas rows (px)
HIGH_V0, HIGH_V1 = 618, 537                                           # raised wall: atlas rows at its bottom / top

me = bpy.data.objects["Item Cart Medium/Cart Mesh"].data
# same rows and atlas cells as the floor: 4 in the long carts, the game's 3 in the TALL
BOTTOM_Y, N = (-1.539, 4) if min(v.co.y for v in me.vertices) < -1.5 else (-0.812, 3)
PITCH = (TOP_Y - BOTTOM_Y) / N
before = {tuple(round(c, 6) for c in v.co) for v in me.vertices}
area = sum(p.area for p in me.polygons)
bm = bmesh.new(); bm.from_mesh(me); uv = bm.loops.layers.uv.active


def walls():
    return [f for f in bm.faces if abs(f.normal.x) > .99 and f.normal.x * f.calc_center_median().x < 0
            and all(abs(abs(v.co.x) - WALL_X) < .003 and Z0 - .003 < v.co.z < Z1 + .003 and BOTTOM_Y - .003 < v.co.y < TOP_Y + .003 for v in f.verts)]


wall_area = sum(f.calc_area() for f in walls())
if abs(wall_area - 2 * (TOP_Y - BOTTOM_Y) * (Z1 - Z0)) > .01:
    raise SystemExit(f"inner side walls not recognised (area {wall_area:.3f})")


def raised():
    return [f for f in bm.faces if abs(f.normal.x) > .99 and f.normal.x * f.calc_center_median().x < 0 and f.calc_center_median().z > Z1
            and all(.473 < abs(v.co.x) < .483 and v.co.z > Z1 - .003 for v in f.verts)]


high_top = max((v.co.z for f in raised() for v in f.verts), default=None)
for k in range(1, N):
    fs = walls() + raised()
    bmesh.ops.bisect_plane(bm, geom=fs + list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts}), dist=1e-5,
                           plane_co=(0, TOP_Y - k * PITCH, 0), plane_no=(0, 1, 0))
    bm.normal_update()
high = set(raised())
for f in walls() + list(high):
    j = min(N - 1, max(0, int((TOP_Y - f.calc_center_median().y) / PITCH)))
    c0, c1 = CELLS[j]
    for l in f.loops:
        t = min(1, max(0, (TOP_Y - j * PITCH - l.vert.co.y) / PITCH))
        if f in high:
            v = HIGH_V0 + min(1, max(0, (l.vert.co.z - Z1) / (high_top - Z1))) * (HIGH_V1 - HIGH_V0)
        else:
            v = V0 + min(1, max(0, (l.vert.co.z - Z0) / (Z1 - Z0))) * (V1 - V0)
        l[uv].uv = ((c0 + t * (c1 - c0)) / 1024, 1 - v / 1024)
bm.to_mesh(me); bm.free()
after = {tuple(round(c, 6) for c in v.co) for v in me.vertices}
if before - after or abs(sum(p.area for p in me.polygons) - area) > 1e-4:
    raise SystemExit("shape check failed")
print(f"wall cushions: {len(high)} raised faces, {N} rows of {PITCH:.3f} m, {len(after - before)} new vertices, shape unchanged")
bpy.ops.wm.save_as_mainfile(filepath=out, copy=True)
