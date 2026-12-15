"""Make the cart longer by REPEATING a slab of its middle (textures keep their density) instead of stretching it.

usage: blender --background <cart .blend> --python lengthen_cart_tiled.py -- <slab back y> <extra m> <copies> <out .blend>
       [--stretch-above <z>]

Blender y = -Unity z, the front of the cart is at negative y. The body ("Item Cart Medium/Cart Mesh") is cut by two planes,
y = back and y = back - extra / copies (both must lie in a range without vertices, so the cross-section of the slab is the
same on both planes and the copies join seamlessly). The slab between them is duplicated `copies` times, every copy
shifted forward by one slab width (the original slab + `copies` copies), and the front part moves forward by `extra`.
The cables ("…/GameObject (1)") are a single curved tube: they are stretched (front part moved) at the middle of the gap.

--stretch-above z: faces with all vertices at Blender z >= z (e.g. walls raised by hand, TALL C.A.R.T.: 0.31) are not tiled
but stretched (their front vertices move by extra; UVs kept). Hand-made walls are long faces from corner to corner that
taper slightly, so copies of a slab of them would not join; stretched they stay straight. They are welded back onto the
tiled lower part (their bottom edges are split at the seam vertices lying on them)."""
import bpy, bmesh, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
back, extra, copies, out_path = float(argv[0]), float(argv[1]), int(argv[2]), argv[3]
stretch_above = float(argv[argv.index("--stretch-above") + 1]) if "--stretch-above" in argv else None
w = extra / copies
front = back - w
BODY = "Item Cart Medium/Cart Mesh"
CABLES = "Item Cart Medium/Cart Mesh/GameObject (1)"
EPS = 1e-5

if bpy.context.object and bpy.context.object.mode != "OBJECT":
    bpy.ops.object.mode_set(mode="OBJECT")
for name in (BODY, CABLES):
    m = bpy.data.objects[name].matrix_world
    if (m.translation.length > 1e-6) or any(abs(m[i][j] - (i == j)) > 1e-6 for i in range(3) for j in range(3)):
        raise SystemExit(f"{name}: object transform is not identity")

# --- body: cut, repeat the slab
ob = bpy.data.objects[BODY]
bm = bmesh.new(); bm.from_mesh(ob.data)
near = [v for v in bm.verts if min(abs(v.co.y - back), abs(v.co.y - front)) < 0.003]
if near:
    raise SystemExit(f"{len(near)} body vertices within 3 mm of a cut plane (y {back:.4f} / {front:.4f})")
# detach the upper part that is stretched instead of tiled (own vertices)
upper, upper_verts = set(), set()
if stretch_above is not None:
    U = [f for f in bm.faces if min(v.co.z for v in f.verts) >= stretch_above]
    d = bmesh.ops.duplicate(bm, geom=U)
    upper = {g for g in d["geom"] if isinstance(g, bmesh.types.BMFace)}
    upper_verts = {v for f in upper for v in f.verts}
    bmesh.ops.delete(bm, geom=U, context="FACES")
    print(f"upper part (z >= {stretch_above}): {len(upper)} faces, stretched instead of tiled")
n_faces = len(bm.faces)
for y in (back, front):
    geom = [v for v in bm.verts if v not in upper_verts] + \
           [e for e in bm.edges if e.verts[0] not in upper_verts] + [f for f in bm.faces if f not in upper]
    bmesh.ops.bisect_plane(bm, geom=geom, dist=EPS, plane_co=(0, y, 0), plane_no=(0, 1, 0))
cut_faces = len(bm.faces) - n_faces
slab = [f for f in bm.faces if f not in upper and front < f.calc_center_median().y < back]
front_faces = [f for f in bm.faces if f not in upper and f.calc_center_median().y < front]
print(f"body: {cut_faces} faces added by the cuts, slab {len(slab)} faces, front part {len(front_faces)} faces")

# detach the front part (own vertices), then move it forward by extra
dup = bmesh.ops.duplicate(bm, geom=front_faces)
bmesh.ops.delete(bm, geom=front_faces, context="FACES")          # also removes vertices left unused
for v in (g for g in dup["geom"] if isinstance(g, bmesh.types.BMVert)):
    v.co.y -= extra
# copies of the slab (the original stays as copy 0); copy k sits between y = back - k*w and back - (k+1)*w
for k in range(1, copies + 1):
    d = bmesh.ops.duplicate(bm, geom=slab)
    for v in (g for g in d["geom"] if isinstance(g, bmesh.types.BMVert)):
        v.co.y -= k * w
# reconnect: merge coincident vertices on the seam planes
seams = [back - k * w for k in range(1, copies + 2)]
seam_verts = [v for v in bm.verts if any(abs(v.co.y - y) < 1e-4 for y in seams)]
before = len(bm.verts)
bmesh.ops.remove_doubles(bm, verts=seam_verts, dist=1e-4)
# Diagonals of the triangles cross the two cut planes at different heights, so the two sides of a seam are subdivided
# differently (T-junctions). Split every in-plane edge at the seam vertices lying inside it, then merge again.
splits = 0
for y in seams:
    on = lambda v: abs(v.co.y - y) < 1e-4
    pts = [v.co.copy() for v in bm.verts if on(v)]
    for e in [e for e in bm.edges if on(e.verts[0]) and on(e.verts[1])]:
        a, b = e.verts[0].co.copy(), e.verts[1].co.copy()
        ab = b - a
        L2 = ab.length_squared
        if L2 < 1e-10:
            continue
        inner = sorted({round(((p - a).dot(ab)) / L2, 6) for p in pts
                        if 1e-4 < (p - a).dot(ab) / L2 < 1 - 1e-4 and (a + ab * ((p - a).dot(ab) / L2) - p).length < 1e-4})
        edge, v0 = e, e.verts[0]
        done = 0.0
        for t in inner:                     # split from a towards b; the remaining edge always ends at b
            fac = (t - done) / (1 - done)
            edge, nv = bmesh.utils.edge_split(edge, v0, fac)
            nv.co = a + ab * t
            v0 = nv
            # edge_split returns the new edge (v0..nv) and keeps the original edge; continue with the edge nv..b
            edge = next(x for x in nv.link_edges if x.other_vert(nv).co == b) if any(
                x.other_vert(nv).co == b for x in nv.link_edges) else edge
            done = t
            splits += 1
    bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if on(v)], dist=1e-4)
print(f"body: T-junction splits {splits}")

if upper:
    for v in upper_verts:
        if v.co.y < (back + front) / 2:
            v.co.y -= extra
    # split upper edges at lower seam vertices lying on them, then weld upper vertices onto coincident lower ones
    planes = [back] + seams
    cand = [v for v in bm.verts if v not in upper_verts and any(abs(v.co.y - y) < 1e-4 for y in planes)]
    usplits = 0
    for e in [e for e in bm.edges if e.verts[0] in upper_verts and e.verts[1] in upper_verts]:
        a, b = e.verts[0].co.copy(), e.verts[1].co.copy()
        ab = b - a
        L2 = ab.length_squared
        if L2 < 1e-10:
            continue
        ts = sorted({round((p.co - a).dot(ab) / L2, 7) for p in cand
                     if 1e-4 < (p.co - a).dot(ab) / L2 < 1 - 1e-4 and (a + ab * ((p.co - a).dot(ab) / L2) - p.co).length < 1e-4})
        edge, v0, vb, done = e, e.verts[0], e.verts[1], 0.0
        for t in ts:
            _, nv = bmesh.utils.edge_split(edge, v0, (t - done) / (1 - done))
            nv.co = a + ab * t
            upper_verts.add(nv)
            edge = next(x for x in nv.link_edges if x.other_vert(nv) is vb)    # the rest of the edge, up to b
            v0, done = nv, t
            usplits += 1
    from mathutils import kdtree
    lower = [v for v in bm.verts if v not in upper_verts]
    kd = kdtree.KDTree(len(lower))
    for i, v in enumerate(lower):
        kd.insert(v.co, i)
    kd.balance()
    targetmap = {}
    for v in upper_verts:
        co, i, dist = kd.find(v.co)
        if i is not None and dist < 1e-4:
            targetmap[v] = lower[i]
    bmesh.ops.weld_verts(bm, targetmap=targetmap)
    print(f"upper part: edge splits {usplits}, welded {len(targetmap)} vertices onto the tiled part")
print(f"body: merged {before - len(bm.verts)} seam vertices; length "
      f"{max(v.co.y for v in bm.verts) - min(v.co.y for v in bm.verts):.3f} m, faces {len(bm.faces)}")
bm.to_mesh(ob.data); ob.data.update(); bm.free()

# --- cables: stretch at the middle of the gap
cut = (back + front) / 2
me = bpy.data.objects[CABLES].data
moved = 0
for v in me.vertices:
    if v.co.y < cut:
        v.co.y -= extra; moved += 1
me.update()
print(f"cables: moved {moved}/{len(me.vertices)} vertices (cut y {cut:.3f})")

bpy.ops.wm.save_as_mainfile(filepath=out_path, copy=True)
print("saved", out_path)
