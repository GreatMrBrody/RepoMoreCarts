"""Make the hand-made (extruded) upper rim of the cart body mirror-symmetric: game left := mirror of game right.

usage: blender --background <cart.blend> --python symmetrize_rim.py -- <object name> <out .blend|-> [--master right|left]

- New rim vertices = vertices above Blender z 0.575 (the game mesh ends at 0.561, the raised rim is at 0.59-0.64).
  The game mesh is all triangles; the extruded walls are quads (their bottoms are the old rim at z 0.315).
- Unity x = -Blender x. Master "right" = game right (Unity +x, Blender x < 0); the other side is moved onto its mirror.
- Then faces touching the moved vertices are compared with the mirrored master faces; where two triangles of the slave side
  use the other diagonal of their quad, that edge is rotated.
- Finally the extruded wall quads get UVs again (each quad projected onto its wall plane into a fixed
  atlas region: metal outside, padding inside).
'-' as output = dry run (report only)."""
import bpy, bmesh, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
obj_name, out_path = argv[0], argv[1]
master = "right"
if "--master" in argv:
    master = argv[argv.index("--master") + 1]
msign = -1.0 if master == "right" else 1.0          # Blender x sign of the master side
NEW_RIM_MIN_Z = 0.575

ob = bpy.data.objects[obj_name]
if bpy.context.object and bpy.context.object.mode != "OBJECT":
    bpy.ops.object.mode_set(mode="OBJECT")
bm = bmesh.new()
bm.from_mesh(ob.data)
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
uv = bm.loops.layers.uv.active

quads = [f for f in bm.faces if len(f.verts) == 4]
# the game mesh ends at Blender z 0.561 (back panel); the raised rim is at 0.59-0.64
new = {v for v in bm.verts if v.co.z > NEW_RIM_MIN_Z}
mverts = [v for v in new if v.co.x * msign > 1e-4]
sverts = [v for v in new if v.co.x * msign < -1e-4]
print(f"quads {len(quads)}, new rim vertices {len(new)}: master {len(mverts)}, other side {len(sverts)}")
if len(mverts) != len(sverts):
    raise SystemExit("sides have a different number of new vertices - cannot pair")


def mirror(co):
    return Vector((-co.x, co.y, co.z))


def unity(co):
    return f"({-co.x:+.3f},{co.z:.3f},{-co.y:+.3f})"


# pair greedily by distance to the mirrored master position
pairs, used = [], set()
cands = sorted(((mirror(m.co) - s.co).length, m.index, s.index) for m in mverts for s in sverts)
for d, mi, si in cands:
    if mi in {p[0] for p in pairs} or si in used:
        continue
    pairs.append((mi, si, d)); used.add(si)
moved = 0
for mi, si, d in sorted(pairs, key=lambda p: -p[2]):
    m, s = bm.verts[mi], bm.verts[si]
    print(f"  v{si} {unity(s.co)} -> {unity(mirror(m.co))}  (mirror of v{mi}, moved {d*100:.1f} cm)")
    if d > 1e-5:
        s.co = mirror(m.co); moved += 1
print("moved vertices:", moved)

# triangulation: compare slave-side faces touching new verts with mirrored master faces
mirror_of = {si: mi for mi, si, _ in pairs}
mirror_of.update({mi: si for mi, si, _ in pairs})


def key_pos(v):
    return tuple(round(c, 4) for c in v.co)


def face_sig(f, mirrored=False):
    pts = [mirror(v.co) if mirrored else v.co for v in f.verts]
    return frozenset(tuple(round(c, 3) for c in p) for p in pts)


touch = [f for f in bm.faces if any(v in new for v in f.verts) and len(f.verts) == 3]
msigs = {face_sig(f, True) for f in touch if f.calc_center_median().x * msign > 0}
bad = [f for f in touch if f.calc_center_median().x * msign < 0 and face_sig(f) not in msigs]
print("slave-side triangles without mirrored twin:", [f.index for f in bad])
rotated = 0
for f in list(bad):
    if not f.is_valid:
        continue
    for e in f.edges:
        other = [g for g in e.link_faces if g is not f and g in bad]
        if not other:
            continue
        names = f"f{f.index} and f{other[0].index}"
        res = bmesh.ops.rotate_edges(bm, edges=[e], use_ccw=False)
        new_faces = [g for ed in res["edges"] for g in ed.link_faces]
        if all(face_sig(g) in msigs for g in new_faces):
            rotated += 1
            print(f"  rotated diagonal between {names}")
            bad = [g for g in bad if g.is_valid and face_sig(g) not in msigs]
            break
        bmesh.ops.rotate_edges(bm, edges=res["edges"], use_ccw=True)   # undo
touch = [f for f in bm.faces if any(v in new for v in f.verts) and len(f.verts) == 3]
left = [f.index for f in touch if f.calc_center_median().x * msign < 0 and face_sig(f) not in msigs]
print(f"rotated edges: {rotated}; still without twin: {left}")

# normals consistent with the twin (winding)
flipped = 0
mfaces = {face_sig(f, True): f for f in touch if f.calc_center_median().x * msign > 0}
for f in touch:
    if f.calc_center_median().x * msign < 0:
        twin = mfaces.get(face_sig(f))
        if twin is not None:
            tn = mirror(twin.normal)
            if f.normal.dot(tn) < 0:
                bmesh.ops.reverse_faces(bm, faces=[f]); flipped += 1
print("faces flipped to match their twin:", flipped)

# UVs of the extruded wall quads (constant texel scale, fixed atlas regions)
REGIONS = {"outer": (0.755, 0.318, 0.965, 0.388), "inner": (0.080, 0.396, 0.497, 0.496)}
quads = [f for f in bm.faces if len(f.verts) == 4 and abs(f.normal.z) < 0.6]
centre = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
groups = {"outer": [], "inner": []}
for f in quads:
    c = f.calc_center_median()
    to_c = Vector((centre.x - c.x, centre.y - c.y, 0))
    notch_side = abs(f.normal.x) > 0.8 and abs(c.x) < 0.15     # sides of the front/back V notch: always metal
    groups["inner" if not notch_side and Vector((f.normal.x, f.normal.y, 0)).dot(to_c) > 0 else "outer"].append(f)
for side, faces in groups.items():
    if not faces:
        continue
    u0, v0, u1, v1 = REGIONS[side]
    info = []
    for f in faces:
        n = Vector((f.normal.x, f.normal.y, 0)).normalized()
        d = Vector((-n.y, n.x, 0))
        if side == "inner":
            d = -d
        s = [v.co.dot(d) for v in f.verts]; z = [v.co.z for v in f.verts]
        info.append((f, d, min(s), max(s), min(z), max(z)))
    k = (u1 - u0) / max(i[3] - i[2] for i in info)
    kv = min(k, (v1 - v0) / max(i[5] - i[4] for i in info))
    for f, d, smin, smax, zmin, zmax in info:
        for l in f.loops:
            l[uv].uv = (u0 + (l.vert.co.dot(d) - smin) * k, v0 + (l.vert.co.z - zmin) * kv)
    print(f"UV {side}: {len(faces)} quads")

# The extruded walls are slightly twisted quads: Blender and the exporter split them along a diagonal chosen per face,
# which differs between mirrored quads. Split them explicitly: master quads along the diagonal Blender uses now,
# slave quads along the mirrored one (connect_verts keeps the UVs).
bm.faces.ensure_lookup_table()
tess = bm.calc_loop_triangles()
diag = {}
for tri in tess:
    f = tri[0].face
    if len(f.verts) == 4:
        diag.setdefault(f, []).append({l.vert for l in tri})
quad_diag = {f: tuple(t[0] & t[1]) for f, t in diag.items() if len(t) == 2}
mquads = {face_sig(f, True): f for f in quad_diag if f.calc_center_median().x * msign > 0}
splits = []
for f, (a, b) in quad_diag.items():
    if f.calc_center_median().x * msign > 0:
        splits.append((f, a, b))
        continue
    twin = mquads.get(face_sig(f))
    if twin is None:
        print(f"  quad f{f.index} has no mirrored twin, keeping its own diagonal")
        splits.append((f, a, b))
        continue
    ta, tb = quad_diag[twin]
    want = {tuple(round(c, 3) for c in mirror(ta.co)), tuple(round(c, 3) for c in mirror(tb.co))}
    pick = [v for v in f.verts if tuple(round(c, 3) for c in v.co) in want]
    splits.append((f, pick[0], pick[1]) if len(pick) == 2 else (f, a, b))
for f, a, b in splits:
    bmesh.ops.connect_verts(bm, verts=[a, b], check_degenerate=False)
print("quads split into triangles:", len(splits), "remaining quads:", sum(1 for f in bm.faces if len(f.verts) > 3))

# final check: every triangle touching the new rim has a mirrored twin
touch = [f for f in bm.faces if any(v in new for v in f.verts)]
msigs = {face_sig(f, True) for f in touch if f.calc_center_median().x * msign > 0}
left = [f.index for f in touch if f.calc_center_median().x * msign < 0 and face_sig(f) not in msigs]
print(f"faces touching the new rim: {len(touch)}; without mirrored twin: {left}")

if out_path != "-":
    bm.to_mesh(ob.data)
    ob.data.update()
    bpy.ops.wm.save_as_mainfile(filepath=out_path, copy=True)
    print("saved", out_path)
else:
    print("dry run, nothing saved")
