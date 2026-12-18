"""Retile UVs on cart geometry that was stretched by lengthen_cart_tiled.py.

Usage: blender --background <input.blend> --python retile_stretched_uv.py -- <output.blend> [--walls-above 0.31]

Without --walls-above, only the side cables are repaired (LONG C.A.R.T.). With it,
the upper body walls are cut at the repeated-slab boundaries and their UVs are
interpolated from the original UV mapping after folding each slab onto its source.
Geometry is only subdivided; existing vertex coordinates are preserved.
"""
import bpy
import bmesh
import sys
import math
from mathutils import Vector

BACK = -0.2295
EXTRA = 0.727
COPIES = 2
WIDTH = EXTRA / COPIES
FRONT = BACK - WIDTH
MID = (BACK + FRONT) / 2.0
BODY = "Item Cart Medium/Cart Mesh"
CABLES = "Item Cart Medium/Cart Mesh/GameObject (1)"
EPS = 1e-6
CUT_EPS = 1e-5

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if not argv:
    raise SystemExit("usage: retile_stretched_uv.py <output.blend> [--walls-above 0.31]")
out_path = argv[0]
walls_above = float(argv[argv.index("--walls-above") + 1]) if "--walls-above" in argv else None

if bpy.context.object and bpy.context.object.mode != "OBJECT":
    bpy.ops.object.mode_set(mode="OBJECT")
for name in (BODY, CABLES):
    mat = bpy.data.objects[name].matrix_world
    if mat.translation.length > 1e-6 or any(abs(mat[i][j] - (1.0 if i == j else 0.0)) > 1e-6 for i in range(3) for j in range(3)):
        raise SystemExit(f"{name}: object transform is not identity")

def bounds(coords):
    return tuple((min(c[i] for c in coords), max(c[i] for c in coords)) for i in range(3))

def fold(y):
    """Map a repeated slab coordinate to its source slab [FRONT, BACK]."""
    if y >= BACK:
        return y
    if y < BACK - EXTRA:
        return y + EXTRA
    # The repeated region comprises COPIES + 1 equal-width slabs.
    offset = BACK - y
    return BACK - (offset % WIDTH)

def wall_shift(y):
    """Return the repeat offset selected by a wall fragment's center y."""
    if y >= BACK:
        return 0.0
    if y < BACK - EXTRA:
        return EXTRA
    return min(COPIES, max(0, int(math.floor((BACK - y) / WIDTH + 1e-8)))) * WIDTH

def wall_face_shift(face):
    """Choose a slab offset from the face interior, including zero-y-span faces."""
    ys = [v.co.y for v in face.verts]
    if max(ys) - min(ys) > CUT_EPS:
        return wall_shift(face.calc_center_median().y)
    # A face perpendicular to Y has no meaningful center slab. Select the
    # offset that best folds all of its vertices into the original face.
    candidates = (0.0, WIDTH, 2.0 * WIDTH, EXTRA)
    return min(candidates, key=lambda shift: sum(min(
            (closest_triangle_uv(Vector((v.co.x, v.co.y + shift, v.co.z)), tri)[1]
             - Vector((v.co.x, v.co.y + shift, v.co.z))).length_squared
            for tri in source[face[face_id]]) for v in face.verts))

def cut_planes(bm, ys, selected_faces=None, face_layer=None, selected_ids=None):
    before = len(bm.faces)
    for y in ys:
        if face_layer is not None:
            faces=[f for f in bm.faces if f[face_layer] in selected_ids]
            verts={v for f in faces for v in f.verts}
            edges={e for f in faces for e in f.edges}
            geom=list(verts)+list(edges)+faces
        elif selected_faces is None:
            geom=list(bm.verts)+list(bm.edges)+list(bm.faces)
        else:
            verts={v for f in selected_faces for v in f.verts}
            edges={e for f in selected_faces for e in f.edges}
            geom=list(verts)+list(edges)+list(selected_faces)
        bmesh.ops.bisect_plane(bm, geom=geom,
                               dist=CUT_EPS, plane_co=(0, y, 0), plane_no=(0, 1, 0), clear_inner=False, clear_outer=False)
    return len(bm.faces) - before

def uv_layer(bm):
    layer = bm.loops.layers.uv.active
    if layer is None:
        raise SystemExit("mesh has no active UV map")
    return layer

def bary_uv(point, tri, layer):
    a, b, c = tri
    v0, v1, v2 = b[0] - a[0], c[0] - a[0], point - a[0]
    d00, d01, d11 = v0.dot(v0), v0.dot(v1), v1.dot(v1)
    den = d00 * d11 - d01 * d01
    if abs(den) < 1e-14:
        return None
    u = (d11 * v2.dot(v0) - d01 * v2.dot(v1)) / den
    v = (d00 * v2.dot(v1) - d01 * v2.dot(v0)) / den
    if u >= -1e-4 and v >= -1e-4 and u + v <= 1.0001:
        return a[1] * (1-u-v) + b[1] * u + c[1] * v
    return None

def closest_triangle_uv(point, tri):
    """Return UV at the closest point on a source triangle."""
    a, b, c = tri
    p, q, r = a[0], b[0], c[0]
    ab, ac, ap = q-p, r-p, point-p
    d1, d2 = ab.dot(ap), ac.dot(ap)
    if d1 <= 0 and d2 <= 0: return a[1], a[0]
    bp = point-q; d3, d4 = ab.dot(bp), ac.dot(bp)
    if d3 >= 0 and d4 <= d3: return b[1], b[0]
    vc = d1*d4-d3*d2
    if vc <= 0 and d1 >= 0 and d3 <= 0:
        t=d1/(d1-d3); return a[1]*(1-t)+b[1]*t, p+ab*t
    cp=point-r; d5,d6=ab.dot(cp),ac.dot(cp)
    if d6 >= 0 and d5 <= d6: return c[1], c[0]
    vb=d5*d2-d1*d6
    if vb <= 0 and d2 >= 0 and d6 <= 0:
        t=d2/(d2-d6); return a[1]*(1-t)+c[1]*t, p+ac*t
    va=d3*d6-d5*d4
    if va <= 0 and d4-d3 >= 0 and d5-d6 >= 0:
        t=(d4-d3)/((d4-d3)+(d5-d6)); return b[1]*(1-t)+c[1]*t, q+(r-q)*t
    den=1.0/(va+vb+vc); v=vb*den; w=vc*den
    return a[1]*(1-v-w)+b[1]*v+c[1]*w, p+ab*v+ac*w

def original_face_triangles(face, layer, undo_upper=False):
    """Triangulate source corners, omitting collinear edge-split vertices."""
    loops=list(face.loops); corners=[]
    for i,loop in enumerate(loops):
        prev=loops[i-1].vert.co; cur=loop.vert.co; nxt=loops[(i+1)%len(loops)].vert.co
        a=(prev-cur).normalized(); b=(nxt-cur).normalized()
        if abs(math.pi-math.acos(max(-1.0,min(1.0,a.dot(b))))) < 1e-4:
            continue
        co=cur.copy()
        if undo_upper and co.y < MID-EXTRA:
            co.y += EXTRA
        corners.append((co,loop[layer].uv.copy()))
    if len(corners)<3:
        corners=[(l.vert.co.copy(),l[layer].uv.copy()) for l in loops]
    return [(corners[0],corners[i],corners[i+1]) for i in range(1,len(corners)-1)]

# Upper walls: retain a pre-cut snapshot of each original face's UVs, then cut
# all repeat boundaries. A point is sampled against triangles in the folded
# source-space coordinates, preserving artist-authored UVs.
body = bpy.data.objects[BODY]
original_body_coords = [v.co.copy() for v in body.data.vertices]
body_bounds = bounds(original_body_coords)
body_bm = bmesh.new(); body_bm.from_mesh(body.data)
wall_count = cut_count = new_verts = 0
if walls_above is not None:
    layer = uv_layer(body_bm)
    source = {}
    source_spans = {}
    face_id = body_bm.faces.layers.int.new("retile_source_face")
    for f in list(body_bm.faces):
        if all(v.co.z >= walls_above for v in f.verts):
            f[face_id] = f.index
            source[f.index] = original_face_triangles(f, layer, undo_upper=True)
            source_points = [corner[0] for tri in source[f.index] for corner in tri]
            source_spans[f.index] = max(p.y for p in source_points) - min(p.y for p in source_points)
            wall_count += 1
    planes = [BACK - k * WIDTH for k in range(1, COPIES + 2)]
    cut_count = cut_planes(body_bm, planes, face_layer=face_id, selected_ids=set(source))
    # Assign UVs only on wall faces. New cut loops are interpolated from the
    # nearest source triangle in folded space; existing corners use same rule.
    wall_faces = [f for f in body_bm.faces if f[face_id] in source]
    fallback_loops = 0
    fallback_max_distance = 0.0
    fallback_faces = {}
    for f in wall_faces:
        fid = f[face_id]
        # A face with no cut and no change in its Y length is not stretched;
        # keep its artist-authored UVs exactly as they were.
        current_span = max(v.co.y for v in f.verts) - min(v.co.y for v in f.verts)
        if abs(current_span - source_spans[fid]) <= CUT_EPS:
            continue
        shift=wall_face_shift(f)
        for loop in f.loops:
            p=loop.vert.co.copy(); p.y += shift
            best=None
            for tri in source[f[face_id]]:
                uv = bary_uv(p, tri, layer)
                if uv is not None:
                    best=uv
                    break
            if best is None:
                tri=min(source[f[face_id]],key=lambda t:(closest_triangle_uv(p,t)[1]-p).length_squared)
                best, closest = closest_triangle_uv(p,tri)
                distance = (closest-p).length
                fallback_loops += 1
                fallback_max_distance = max(fallback_max_distance, distance)
                entry = fallback_faces.setdefault(fid, [0.0, f.calc_center_median().copy()])
                entry[0] = max(entry[0], distance)
            loop[layer].uv=best
body_bm.to_mesh(body.data); body.data.update(); body_bm.free()
new_verts += max(0, len(body.data.vertices) - len(original_body_coords))

# Cables: cut faces crossing the stretched midpoint into roughly original
# y-length segments. Each resulting segment receives the full source-face UV
# mapping, so the cable texture repeats instead of stretching along its length.
cable = bpy.data.objects[CABLES]
original_cable_coords = [v.co.copy() for v in cable.data.vertices]
cable_bounds = bounds(original_cable_coords)
cbm = bmesh.new(); cbm.from_mesh(cable.data)
clayer = uv_layer(cbm)
source = {}
face_id = cbm.faces.layers.int.new("retile_source_face")
ys = set(); repeats=[]
for f in list(cbm.faces):
    lo, hi = min(v.co.y for v in f.verts), max(v.co.y for v in f.verts)
    if lo < MID < hi:
        span = hi - lo
        L=span-EXTRA
        n=max(1,min(40,int(round(span/max(L,1e-6)))))
        f[face_id]=f.index
        source[f.index]=(hi,span,L,n,original_face_triangles(f,clayer,undo_upper=True))
        repeats.append(n)
        for j in range(1, n):
            y = lo + span*j/n
            if lo + CUT_EPS < y < hi - CUT_EPS:
                ys.add(y)
    else:
        f[face_id]=-1
cable_cut_count = cut_planes(cbm, sorted(ys), face_layer=face_id, selected_ids=set(source)) if ys else 0
for f in cbm.faces:
    fid=f[face_id]
    if fid not in source: continue
    hi,span,L,n,tris=source[fid]; seg=span/n; lo=hi-span
    center=f.calc_center_median().y
    j=min(n-1,max(0,int((center-lo)/seg)))
    yj=lo+seg*j
    for loop in f.loops:
        s=max(0.0,min(1.0,(loop.vert.co.y-yj)/seg))
        p=loop.vert.co.copy(); p.y=hi-s*L
        best=next((bary_uv(p,t,clayer) for t in tris if bary_uv(p,t,clayer) is not None),None)
        if best is None:
            tri=min(tris,key=lambda t:(closest_triangle_uv(p,t)[1]-p).length_squared)
            best=closest_triangle_uv(p,tri)[0]
        loop[clayer].uv=best
cbm.to_mesh(cable.data); cable.data.update(); cbm.free()
new_verts += max(0, len(cable.data.vertices) - len(original_cable_coords))

# Shape audit: original vertex positions are checked by coordinate multiset;
# added cut vertices are allowed, and object bounds must remain identical.
def verify_mesh(obj, original, old_bounds):
    coords = [v.co.copy() for v in obj.data.vertices]
    remaining = list(coords)
    missing = 0
    for p in original:
        idx = next((i for i, q in enumerate(remaining) if (p-q).length <= 1e-6), None)
        if idx is None: missing += 1
        else: remaining.pop(idx)
    now = bounds(coords)
    bdiff = max(abs(a-b) for axis0, axis1 in zip(old_bounds, now) for a, b in zip(axis0, axis1))
    print(f"shape {obj.name}: original vertices preserved {len(original)-missing}/{len(original)} (missing {missing}, tol 1e-6); bounds {'OK' if bdiff <= 1e-6 else 'CHANGED'} (max delta {bdiff:.2g})")
    if missing or bdiff > 1e-6:
        raise SystemExit(f"{obj.name}: shape verification failed")

verify_mesh(body, original_body_coords, body_bounds)
verify_mesh(cable, original_cable_coords, cable_bounds)
print(f"walls: source faces {wall_count}, cut planes {len([BACK-k*WIDTH for k in range(1,COPIES+2)]) if walls_above is not None else 0}, faces added {cut_count}")
print(f"walls: fallback UV loops {fallback_loops if walls_above is not None else 0}")
if walls_above is not None:
    print(f"walls: fallback max distance {fallback_max_distance:.6f} m")
    for fid, (distance, center) in sorted(fallback_faces.items(), key=lambda item: item[1][0], reverse=True)[:10]:
        print(f"  fallback face {fid}: {distance:.6f} m, center ({center.x:.4f}, {center.y:.4f}, {center.z:.4f})")
print(f"cables: cut planes {len(ys)}, faces added {cable_cut_count}, repeats per source face max {max(repeats, default=0)}")
print(f"new vertices: {new_verts}")
bpy.ops.wm.save_as_mainfile(filepath=out_path, copy=True)
print("saved", out_path)
