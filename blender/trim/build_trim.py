"""Extra parts of the LONG ("flatbed"), TALL ("container") and BIG BOII (blue and silver) C.A.R.T.: one mesh "Cart_Trim" per cart, laid on the body surface.
Visual only; UVs point into the game's cart atlas (recoloured at runtime), so no texture is shipped.

usage: blender --background --python build_trim.py -- [<folder>]
Reads <folder>/{long,tall,big}_body.blend, writes {long,tall,big}_trim.blend. Blender axes: Z up, front -Y, metres.
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
HERE = os.path.abspath(ARGS[0]) if ARGS else os.path.dirname(os.path.abspath(__file__))
BODY = "Item Cart Medium/Cart Mesh"
# atlas areas in px of the 1024 px atlas, origin top left; "swap" = the long axis of the area is v
AREAS = {"grey": (50, 970, 718, 1006, False), "dark": (665, 561, 723, 659, True), "panel": (146, 817, 626, 866, False),
         "stripe": (124, 924, 638, 951, False)}
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "fonts", "BlackOpsOne-Regular.ttf")
DENSITY = 290.0     # px per metre, like the body
EMBED = -0.004      # parts start this far inside the body
PLANE = 0.612       # |x| of the lower side bands
CHAMFER = 0.058     # 45 degree corner of the lower body


class Trim:
    def __init__(self):
        self.v, self.f, self.uv, self.out = [], [], [], []

    def quad(self, pts, area, st, out):
        """One quad. st = surface coordinates in metres per corner; they are put into the atlas area, scaled down if needed."""
        x0, y0, x1, y1, swap = AREAS[area]
        w, h = (y1 - y0, x1 - x0) if swap else (x1 - x0, y1 - y0)
        s0, t0 = min(s for s, _ in st), min(t for _, t in st)
        ds, dt = max(s for s, _ in st) - s0, max(t for _, t in st) - t0
        ks, kt = min(DENSITY, w / max(ds, 1e-6)), min(DENSITY, h / max(dt, 1e-6))
        # neighbouring quads continue the texture where the area is long enough
        so = (s0 * ks) % max(w - ds * ks, 1e-6) if w - ds * ks > 1 else 0.0
        px = []
        for s, t in st:
            a, b = so + (s - s0) * ks, (t - t0) * kt
            px.append((x0 + b, y0 + a) if swap else (x0 + a, y0 + b))
        self.raw(pts, px, out)

    def raw(self, pts, px, out):
        base = len(self.v)
        self.v += [Vector(p) for p in pts]
        self.f.append(tuple(range(base, base + len(pts))))
        self.uv.append(px)
        self.out.append(Vector(out))

    def grid(self, rows, area, coords, outs, areas=None):
        """rows[i][j] = points; coords[i][j] = (s, t) in metres; outs[i] = outward direction of column strip i."""
        for i in range(len(rows) - 1):
            for j in range(len(rows[0]) - 1):
                k = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
                self.quad([rows[a][b] for a, b in k], areas[j] if areas else area, [coords[a][b] for a, b in k], outs[i])

    def sweep(self, path, profile, areas, stripe=None, end=0.012):
        """
        Sweeps profile [(z, offset)] along a plan polyline [(x, y)] on the body's vertical faces, mitred in the corners; both ends
        slope down to the body. areas[j] belongs to profile segment j; "stripe" segments run through the hazard strip unbroken.
        """
        P = [Vector(p) for p in path]
        n = []
        for a, b in zip(P, P[1:]):
            d = (b - a).normalized()
            m = Vector((d.y, -d.x))
            n.append(m if m.dot((a + b) / 2) > 0 or abs(m.y) > .9 and m.y < 0 else -m)
        miter = [n[0]] + [(a + b) / (1 + a.dot(b)) for a, b in zip(n, n[1:])] + [n[-1]]
        d0, d1 = (P[1] - P[0]).normalized(), (P[-1] - P[-2]).normalized()
        P = [P[0], P[0] + d0 * end] + P[1:-1] + [P[-1] - d1 * end, P[-1]]
        miter = [miter[0]] + miter + [miter[-1]]
        n = [n[0]] + n + [n[-1]]
        L = [0.0]
        for a, b in zip(P, P[1:]):
            L.append(L[-1] + (b - a).length)
        T = [0.0]
        for a, b in zip(profile, profile[1:]):
            T.append(T[-1] + math.dist(a, b))
        rows = []
        for i, (p, m) in enumerate(zip(P, miter)):
            low = i in (0, len(P) - 1)
            rows.append([Vector((*(p + m * (min(o, .003) if low else o)), z)) for z, o in profile])
        for i in range(len(P) - 1):
            for j in range(len(profile) - 1):
                k = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
                pts = [rows[a][b] for a, b in k]
                out = Vector((n[i].x, n[i].y, 0)) + Vector((0, 0, 1)) * (profile[j][1] - profile[j + 1][1]) * 40
                if areas[j] == "stripe":
                    d = 27 / (T[j + 1] - T[j])      # same scale both ways: the stripes keep their shape
                    self.raw(pts, [(126 + L[a] * d, 951 - (T[b] - T[j]) * d) for a, b in k], out)
                else:
                    self.quad(pts, areas[j], [(L[a], T[b]) for a, b in k], out)

    def bolt(self, c, n, r=0.017, h=0.006):
        n = n.normalized()
        a = n.cross(Vector((0, 0, 1))).normalized(); b = n.cross(a)
        ring = [a * math.cos(math.tau * i / 6) + b * math.sin(math.tau * i / 6) for i in range(6)]
        base, top = [c + q * r - n * .004 for q in ring], [c + q * r * .85 + n * h for q in ring]
        self.raw(top, [(90 + q.dot(a) * 5, 990 + q.dot(b) * 5) for q in ring], n)
        for i in range(6):
            j = (i + 1) % 6
            self.quad([base[i], base[j], top[j], top[i]], "grey", [(0, 0), (r, 0), (r, h), (0, h)], ring[i] + ring[j])

    def build(self, material):
        me = bpy.data.meshes.new("Cart_Trim")
        me.from_pydata(self.v, [], self.f)
        me.materials.append(material)
        uv = me.uv_layers.new(name="UVMap")
        for p, px in zip(me.polygons, self.uv):
            for li, (x, y) in zip(p.loop_indices, px):
                uv.data[li].uv = (x / 1024, 1 - y / 1024)
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        for f, out in zip(bm.faces, self.out):
            f.normal_update()
            if f.normal.dot(out) < 0:
                f.normal_flip()
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new("Cart_Trim", me)
        bpy.context.scene.collection.objects.link(ob)
        return len(me.polygons)


def beam(z0, z1, h, bevel=0.012):
    return [(z0, EMBED), (z0, h * .45), (z0 + bevel, h), (z1 - bevel, h), (z1, h * .45), (z1, EMBED)]


def corner_path(front, side_y, front_x):
    """Plan polyline around the right (+x) front corner of the lower body."""
    return [(PLANE, side_y), (PLANE, front + CHAMFER), (PLANE - CHAMFER, front), (front_x, front)]


def mirror(path):
    return [(-x, y) for x, y in path]


def split(a, b, step):
    n = max(1, round((b - a) / step))
    return [a + (b - a) * i / n for i in range(n + 1)]


def make_long(t, hit):
    front = -1.707
    right = corner_path(front, -1.42, 0)[:3]
    path = right + mirror(right)[::-1]
    t.sweep(path, [(-.238, EMBED), (-.238, .012), (-.222, .026), (-.108, .026), (-.082, .014), (-.066, .010), (-.066, EMBED)],
            ["dark", "dark", "stripe", "dark", "dark", "dark"])
    for s in (-1, 1):
        t.sweep([(s * PLANE, y) for y in split(-1.44, .78, .45)], beam(.234, .302, .018), ["dark"] * 5)
        for y in split(-1.30, .64, .388):
            t.sweep([(s * PLANE, y - .04), (s * PLANE, y + .04)], beam(.226, .310, .027), ["panel"] * 5, end=.006)
        t.sweep([(s * PLANE, y) for y in split(-1.40, .86, .45)], beam(-.138, -.072, .016), ["grey"] * 5)


def make_tall(t, hit):
    front = -.98
    zs = [.345, .372, .46, .556]
    for s in (-1, 1):
        side = lambda y, z: hit((s * 2, y, z), (-s, 0, 0))
        face = lambda x, z: hit((s * x, -4, z), (0, 1, 0))
        # corrugated container sheet on the raised wall
        cols, y = [(-.735, None), (-.735, .005)], -.735
        for _ in range(10):
            for step, h in ((.030, .005), (.022, .024), (.066, .024), (.022, .005)):
                y += step; cols.append((y, h))
        y += .030; cols += [(y, .005), (y, None)]
        rows = []
        for y, h in cols:
            r = [side(y, z) + Vector((s * (EMBED if h is None else h), 0, 0)) for z in zs]
            rows.append([side(y, zs[0] - .001) + Vector((s * EMBED, 0, 0))] + r + [side(y, zs[-1] + .001) + Vector((s * EMBED, 0, 0))])
        zz = [zs[0] - .006] + zs + [zs[-1] + .006]
        # one continuous piece of the panel texture over the whole sheet
        for i in range(len(rows) - 1):
            for j in range(len(zz) - 1):
                k = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
                u = [148 + (cols[a][0] + .735) * 305 + (1.5 if a == len(cols) - 1 else -1.5 if a == 0 else 0) for a, _ in k]
                v = [868 - (zz[b] - zz[0]) / (zz[-1] - zz[0]) * 44 for _, b in k]
                pts = [rows[a][b] for a, b in k]
                if (pts[0] - pts[1]).length < 1e-6 or (pts[2] - pts[3]).length < 1e-6:
                    continue
                out = Vector((s, 0, 0)) + (Vector((0, -9, 0)) if i == 0 else Vector((0, 9, 0)) if i == len(rows) - 2 else Vector())
                if j == 0: out = Vector((s * .2, 0, -1))
                if j == len(zz) - 2: out = Vector((s * .2, 0, 1))
                t.raw(pts, list(zip(u, v)), out)
        corner_posts(t, s, side, face, "dark")
        # container corner castings at the bottom, a rail under the sheet, the frame on the rim
        cast = [(-.238, EMBED), (-.238, .012), (-.224, .026), (-.080, .026), (-.066, .012), (-.066, EMBED)]
        p = corner_path(front, -.80, .44)
        t.sweep(p if s > 0 else mirror(p), cast, ["dark"] * 5)
        t.sweep([(s * PLANE, .76), (s * PLANE, .905)], cast, ["dark"] * 5)
        t.sweep([(s * PLANE, y) for y in split(-.76, .76, .45)], beam(.236, .300, .014), ["dark"] * 5)
        rim_rail(t, s, hit, -.80, ("dark",) * 5)


def corner_posts(t, s, side, face, area, dy=0.0, zr=None):
    """Posts on the raised corners of side s; dy moves the front ones, zr = own bottom and top."""
    # corner posts: the front ones go round the corner, the back ones stay on the side (handle and screen behind)
    for back in (False, True):
        pz = [.332, .345, .372, .46, .570, .583] if back else [.332, .345, .372, .40, .43, .465, .50, .535, .570, .583]
        if zr:
            pz = [zr[0], zr[0] + .010] + split(zr[0] + .010, zr[1] - .010, .06)[1:-1] + [zr[1] - .010, zr[1]]
        rows, st = [], []
        for i, z in enumerate(pz):
            h = .004 if i in (0, len(pz) - 1) else .024
            if back:
                pts = [(side(.755, z), (s, 0), EMBED), (side(.755, z), (s, 0), h * .5), (side(.770, z), (s, 0), h),
                       (side(.870, z), (s, 0), h), (side(.885, z), (s, 0), h * .5), (side(.885, z), (s, 0), EMBED)]
            else:
                pts = [(side(-.790 + dy, z), (s, 0), EMBED), (side(-.790 + dy, z), (s, 0), h * .5), (side(-.805 + dy, z), (s, 0), h), (side(-.848 + dy, z), (s, 0), h),
                       (side(-.890 + dy, z), (s, -.41), h), (face(.520, z), (s * .41, -1), h), (face(.462, z), (0, -1), h),
                       (face(.447, z), (0, -1), h * .5), (face(.447, z), (0, -1), EMBED)]
            row = [p + Vector((*n, 0)) * o for p, n, o in pts]
            l = [0]
            for a, b in zip(row, row[1:]):
                l.append(l[-1] + (b - a).length)
            rows.append(row); st.append([(z, q) for q in l])
        for i in range(len(rows) - 1):
            for j in range(len(rows[0]) - 1):
                k = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
                pts = [rows[a][b] for a, b in k]
                c = sum(pts, Vector()) / 4
                mid = Vector((s * .50, .82 if back else -.86 + dy, c.z))
                t.quad(pts, area, [st[a][b] for a, b in k], c - mid)
        for z in ((zr[0] + .035, zr[1] - .035) if zr else (.40, .535)):
            y = .82 if back else -.848 + dy
            p = side(y, z)
            q, r = side(y - .03, z), side(y, z + .03)
            n = (q - p).cross(r - p); n = n if n.x * s > 0 else -n
            t.bolt(p + Vector((s * .0235, 0, 0)), n, h=.005)


def rim_rail(t, s, hit, y0, areas, y1=.86):
    top = lambda x, y: hit((s * x, y, 2), (0, 0, -1))
    ys = split(y0, y1, .21)
    prof = ((.478, EMBED), (.478, .008), (.488, .018), (.530, .018), (.540, .008), (.540, EMBED))
    across = [0.0]
    for a, b in zip(prof, prof[1:]):
        across.append(across[-1] + math.dist(a, b))
    rows = [[top(x, y) + Vector((0, 0, min(o, .002) if y in (ys[0], ys[-1]) else o)) for x, o in prof] for y in ys]
    for i in range(len(rows) - 1):
        for j in range(5):
            k = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            out = Vector((s * (j - 2) * (3 if j in (0, 4) else .3), 0, 1 if 0 < j < 4 else 0))
            t.quad([rows[a][b] for a, b in k], areas[j], [(ys[a], across[b]) for a, b in k], out)


def bar(t, s, side, y0, y1, z0, z1, h, area, bevel=.006):
    """Bar on the raised side wall, along its longer direction; its ends slope down to the wall."""
    along_y = y1 - y0 > z1 - z0
    a0, a1, b0, b1 = (y0, y1, z0, z1) if along_y else (z0, z1, y0, y1)
    run = [a0, a0 + .006] + split(a0, a1, .4)[1:-1] + [a1 - .006, a1]
    prof = [(b0, EMBED), (b0, h * .5), (b0 + bevel, h), (b1 - bevel, h), (b1, h * .5), (b1, EMBED)]
    across = [0.0]
    for a, b in zip(prof, prof[1:]):
        across.append(across[-1] + math.dist(a, b))
    at = lambda a, b, o: side(*((a, b) if along_y else (b, a))) + Vector((s * o, 0, 0))
    rows = [[at(a, b, min(o, -.002) if a in (a0, a1) else o) for b, o in prof] for a in run]
    for i in range(len(rows) - 1):
        for j in range(5):
            k = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            d = (j - 2) * (3 if j in (0, 4) else .3)
            e = -.3 if i == 0 else .3 if i == len(rows) - 2 else 0
            out = Vector((s, e, d) if along_y else (s, d, e))
            t.quad([rows[p][q] for p, q in k], area, [(run[p], across[q]) for p, q in k], out)


def medallion(t, s, side, y, z, r=.118):
    """Blue disc with a silver ring and a raised dollar sign (font Black Ops One, SIL OFL)."""
    n = 28
    at = lambda q, a, o: side(y + s * q * math.cos(a), z + q * math.sin(a)) + Vector((s * o, 0, 0))
    ang = [math.tau * i / n for i in range(n)]
    for q0, o0, q1, o1 in ((r, EMBED, r, .014), (r, .014, r - .006, .020), (r - .006, .020, r - .018, .020), (r - .018, .020, r - .022, .013)):
        for i in range(n):
            a, b = ang[i], ang[(i + 1) % n] or math.tau
            m = (a + b) / 2
            radial = 1 if q0 == q1 or o1 > o0 else -1 if o1 < o0 else 0
            out = Vector((s * (0 if q0 == q1 else 1), radial * s * math.cos(m), radial * math.sin(m)))
            w = max(abs(q0 - q1) + abs(o0 - o1), .004)
            t.quad([at(q0, a, o0), at(q0, b, o0), at(q1, b, o1), at(q1, a, o1)], "grey", [(a * r, 0), (b * r, 0), (b * r, w), (a * r, w)], out)
    q = r - .022
    t.raw([at(q, a, .013) for a in ang], [(300 + q * math.cos(a) * 240, 841 - q * math.sin(a) * 240) for a in ang], (s, 0, 0))
    cu = bpy.data.curves.new("dollar", "FONT")
    cu.body, cu.resolution_u, cu.size = "$", 3, 1
    cu.font = bpy.data.fonts.load(FONT)
    ob = bpy.data.objects.new("dollar", cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    lo = [min(v.co[i] for v in bm.verts) for i in (0, 1)]; hi = [max(v.co[i] for v in bm.verts) for i in (0, 1)]
    k = .150 / (hi[1] - lo[1])
    pt = lambda c, o: side(y + s * (c.x - (lo[0] + hi[0]) / 2) * k, z + (c.y - (lo[1] + hi[1]) / 2) * k) + Vector((s * o, 0, 0))
    for f in bm.faces:
        t.raw([pt(v.co, .024) for v in f.verts], [(120 + (v.co.x - lo[0]) * k * 220, 971 + (v.co.y - lo[1]) * k * 220) for v in f.verts], (s, 0, 0))
    for e in bm.edges:
        if len(e.link_faces) != 1:
            continue
        a, b = (v.co for v in e.verts)
        c = (a + b) / 2 - e.link_faces[0].calc_center_median()
        d = Vector((-(b - a).y, (b - a).x)); d = d if d.x * c.x + d.y * c.y > 0 else -d
        l = (b - a).length * k
        t.quad([pt(a, EMBED), pt(b, EMBED), pt(b, .024), pt(a, .024)], "grey", [(0, 0), (l, 0), (l, .028), (0, .028)], (0, s * d.x, d.y))
    bm.free()


def make_big(t, hit):
    front, dy = -1.707, -.727
    y0, y1, z0, z1, w = -1.44, .70, .385, .640, .034
    for s in (-1, 1):
        side = lambda y, z: hit((s * 2, y, z), (-s, 0, 0))
        face = lambda x, z: hit((s * x, -4, z), (0, 1, 0))
        corner_posts(t, s, side, face, "grey", dy, (z0 - .008, z1 + .008))
        # blue frame on the empty raised wall, silver plates in its corners, the medallion in the middle
        for z in (z0, z1 - w):
            bar(t, s, side, y0 + .02, y1 - .02, z, z + w, .010, "panel")
        for y in (y0, y1 - w):
            bar(t, s, side, y, y + w, z0 + .02, z1 - .02, .010, "panel")
        c = .062
        for y in (y0 - .008, y1 + .008 - c):
            for z in (z0 - .008, z1 + .008 - c):
                bar(t, s, side, y, y + c + .001, z, z + c, .015, "grey")
                t.bolt(side(y + c / 2, z + c / 2) + Vector((s * .0145, 0, 0)), Vector((s, 0, 0)), r=.013, h=.005)
        medallion(t, s, side, (y0 + y1) / 2, (z0 + z1) / 2)
        cast = [(-.238, EMBED), (-.238, .012), (-.224, .026), (-.080, .026), (-.066, .012), (-.066, EMBED)]
        p = corner_path(front, -1.527, .44)
        t.sweep(p if s > 0 else mirror(p), cast, ["grey"] * 5)
        t.sweep([(s * PLANE, .76), (s * PLANE, .905)], cast, ["grey"] * 5)
        rim_rail(t, s, hit, -1.51, ("grey", "grey", "panel", "grey", "grey"), .765)


for kind, make in (("long", make_long), ("tall", make_tall), ("big", make_big)):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, kind + "_body.blend"))
    body = bpy.data.objects[BODY]
    if body.mode != "OBJECT":
        bpy.context.view_layer.objects.active = body
        bpy.ops.object.mode_set(mode="OBJECT")
    tree = BVHTree.FromPolygons([body.matrix_world @ v.co for v in body.data.vertices], [tuple(p.vertices) for p in body.data.polygons])

    def hit(origin, direction):
        p = tree.ray_cast(Vector(origin), Vector(direction))[0]
        if p is None:
            raise SystemExit(f"{kind}: no body surface from {origin}")
        return p

    trim = Trim()
    make(trim, hit)
    print(kind, trim.build(next(m for m in body.data.materials if m.name.startswith("Cart Medium"))), "triangles")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, kind + "_trim.blend"))
