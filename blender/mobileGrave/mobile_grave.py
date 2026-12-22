"""MOBILE GRAVE: gothic rebuild of the Pocket C.A.R.T. (same envelope, opening, handle and screen).
usage: blender --background cart.blend --python mobile_grave.py -- <out dir> [bake size]"""
import bpy, bmesh, sys, os, math
from mathutils import Vector, Matrix
from mathutils.noise import noise
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; SIZE = int(argv[1]) if len(argv) > 1 else 1024
os.makedirs(OUT, exist_ok=True)
Z = Vector((0, 0, 1))
# envelope of the game's body and its opening (Blender axes, front = -Y)
X0, X1, Y0, Y1, Z0, Z1 = -.403, .362, -.390, .406, -.181, .403
IX0, IX1, IY0, IY1, FLOOR = -.333, .292, -.329, .328, -.090
LIDTOP = .424
CX = (IX0 + IX1) / 2
STONE, IRON, PEWTER, GLASS, VELVET, BONE, VOID = range(7)
bm = bmesh.new(); part = bm.faces.layers.int.new("part"); PART = 0


def face(pts, hint, mat, smooth=False):
    pts = [Vector(p) for p in pts]
    n = Vector()
    for i, p in enumerate(pts):
        n += p.cross(pts[(i + 1) % len(pts)])
    if n.length < 1e-9: return
    if n.dot(hint) < 0: pts.reverse()
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.material_index = mat; f[part] = PART; f.smooth = smooth


class Frame:
    """u along the wall, v up, w outwards (0 = outer envelope)."""
    def __init__(s, o, u, n, v=Z): s.o, s.u, s.n, s.v = Vector(o), Vector(u), Vector(n), Vector(v)
    def p(s, u, v, w): return s.o + s.u * u + s.v * v + s.n * w

    def poly(s, pts, w, mat): face([s.p(u, v, w) for u, v in pts], s.n, mat)

    def prism(s, pts, w0, w1, mat, inset=0., side=None):
        """extruded outline, optional chamfer (inset) at the front"""
        c = Vector((sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)))
        def shrink(p):
            if not inset: return p
            d = Vector(p) - c; return tuple(c + d * max(0, 1 - inset / max(d.length, 1e-6)))
        top = [shrink(p) for p in pts]; w2 = w1 - inset if inset else w1
        s.poly(top, w1, mat)
        for i in range(len(pts)):
            j = (i + 1) % len(pts); a, b = pts[i], pts[j]
            mid = (Vector(a) + Vector(b)) / 2 - c
            e = Vector(b) - Vector(a); nn = Vector((e.y, -e.x))
            if nn.dot(mid) < 0: nn = -nn
            h = s.u * nn.x + s.v * nn.y
            face([s.p(*a, w0), s.p(*b, w0), s.p(*b, w2), s.p(*a, w2)], h, side if side is not None else mat)
            if inset: face([s.p(*a, w2), s.p(*b, w2), s.p(*top[j], w1), s.p(*top[i], w1)], h + s.n * h.length, mat)

    def rect(s, u0, v0, u1, v1, w0, w1, mat, inset=0.):
        s.prism([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], w0, w1, mat, inset)

    def bar(s, a, b, t, w0, w1, mat):
        a, b = Vector(a), Vector(b); d = (b - a).normalized(); n = Vector((-d.y, d.x)) * t / 2
        s.prism([tuple(a - n), tuple(b - n), tuple(b + n), tuple(a + n)], w0, w1, mat)

    def band(s, outer, inner, w0, w1, mat):
        """open strip between two outlines of equal length (mouldings), with both reveals"""
        for i in range(len(outer) - 1):
            a, b, c, d = outer[i], outer[i + 1], inner[i + 1], inner[i]
            m = ((Vector(a) + Vector(b)) - (Vector(c) + Vector(d))) / 2
            h = s.u * m.x + s.v * m.y
            face([s.p(*a, w1), s.p(*b, w1), s.p(*c, w1), s.p(*d, w1)], s.n, mat)
            face([s.p(*a, w0), s.p(*b, w0), s.p(*b, w1), s.p(*a, w1)], h, mat)
            face([s.p(*c, w0), s.p(*d, w0), s.p(*d, w1), s.p(*c, w1)], -h, mat)


def arch(cu, half, v0, spring, k=1.55, seg=5):
    """pointed arch outline, bottom left -> apex -> bottom right"""
    r = half * k; a1 = math.acos((r - half) / r)
    L = [(cu - half + r - r * math.cos(a1 * i / seg), spring + r * math.sin(a1 * i / seg)) for i in range(seg + 1)]
    return [(cu - half, v0)] + L + [(2 * cu - u, v) for u, v in reversed(L[:-1])] + [(cu + half, v0)]


def lancet(fr, u0, u1, v0, v1, half, sill, spring, mullion=True):
    """wall bay with a deep pointed window, stained glass and iron tracery"""
    cu = (u0 + u1) / 2
    A = arch(cu, half, sill, spring); n = len(A); m = n // 2
    WF, WB = -.013, -.036
    fr.poly([(u0, v0), (u1, v0), (u1, sill), (u0, sill)], WF, STONE)
    Q = []
    for i, (u, v) in enumerate(A):
        if i < m: Q.append((u0, v if i < m - 1 else v1))
        elif i == m: Q.append((cu, v1))
        else: Q.append((u1, v if i > m + 1 else v1))
    for i in range(n - 1): fr.poly([A[i], A[i + 1], Q[i + 1], Q[i]], WF, STONE)
    B = arch(cu, half - .012, sill + .012, spring); 
    for i in range(n):                                   # splayed reveal
        j = (i + 1) % n; c = Vector((cu, spring)); d = c - (Vector(A[i]) + Vector(A[j])) / 2
        face([fr.p(*A[i], WF), fr.p(*A[j], WF), fr.p(*B[j], WB), fr.p(*B[i], WB)], fr.u * d.x + fr.v * d.y, STONE)
    fr.poly(B, WB, GLASS)
    # hood mould
    fr.band(arch(cu, half + .012, sill + .03, spring)[1:-1], arch(cu, half + .001, sill + .03, spring)[1:-1], WF, -.003, PEWTER)
    for sg in (-1, 1): fr.rect(cu + sg * (half + .0065) - .009, spring - .016, cu + sg * (half + .0065) + .009, spring, WF, -.002, PEWTER)
    fr.rect(cu - half - .014, sill - .013, cu + half + .014, sill, WF, -.002, PEWTER)
    top = B[len(B) // 2][1]
    if mullion:
        fr.bar((cu, sill + .01), (cu, spring + half * .25), .009, WB, -.024, IRON)
        sub = (half - .012) / 2
        for sg in (-1, 1):
            c = cu + sg * sub
            fr.band(arch(c, sub, spring - .03, spring - .02, seg=3)[1:-1], arch(c, sub - .007, spring - .03, spring - .02, seg=3)[1:-1], WB, -.026, IRON)
        cv = spring + half * .72; r = half * .30          # rose
        ring = lambda q: [(cu + q * math.cos(t * math.pi / 5), cv + q * math.sin(t * math.pi / 5)) for t in range(11)]
        fr.band(ring(r + .004), ring(r - .004), WB, -.025, IRON)
        for v in (sill + (spring - sill) * .33, sill + (spring - sill) * .66):
            fr.bar((cu - half + .01, v), (cu + half - .01, v), .006, WB, -.029, IRON)
    else:
        fr.bar((cu, sill + .01), (cu, top - .002), .007, WB, -.026, IRON)
        for k in (.25, .5, .75, 1.):
            v = sill + (spring - sill) * k; fr.bar((cu - half + .01, v), (cu + half - .01, v), .006, WB, -.029, IRON)


FRONT = Frame((0, Y0, 0), (1, 0, 0), (0, -1, 0)); BACK = Frame((0, Y1, 0), (1, 0, 0), (0, 1, 0))
LEFT = Frame((X0, 0, 0), (0, 1, 0), (-1, 0, 0)); RIGHT = Frame((X1, 0, 0), (0, 1, 0), (1, 0, 0))
P = .088                       # corner pier width
VB, VT = -.120, .335           # wall zone between plinth and cornice

# ---- side walls: three lancets each
for fr in (LEFT, RIGHT):
    a, b = Y0 + P, Y1 - P; w = (b - a) / 3
    for i in range(3): lancet(fr, a + i * w, a + (i + 1) * w, VB, VT, .066, -.075, .165)
    for i in (1, 2):
        u = a + i * w
        fr.prism([(u - .012, VB), (u + .012, VB), (u + .012, VT - .03), (u, VT), (u - .012, VT - .03)], -.013, 0, STONE, .004)

# ---- front: tombstone between two narrow lancets
a, b = X0 + P, X1 - P; mid = (a + b) / 2; T = .185
lancet(FRONT, a, mid - T, VB, VT, .036, -.075, .20, False); lancet(FRONT, mid + T, b, VB, VT, .036, -.075, .20, False)
FRONT.poly([(mid - T, VB), (mid + T, VB), (mid + T, VT), (mid - T, VT)], -.030, VOID)
for sg in (-1, 1): face([FRONT.p(mid + sg * T, v, w) for v, w in ((VB, -.03), (VT, -.03), (VT, -.013), (VB, -.013))], Vector((-sg, 0, 0)), STONE)
stone = arch(mid, .165, VB + .012, .165, 1.12, 7)
FRONT.prism(stone, -.030, -.016, STONE, .004)
FRONT.band(arch(mid, .156, VB + .02, .165, 1.12, 7), arch(mid, .146, VB + .02, .165, 1.12, 7), -.017, -.008, PEWTER)
FRONT.rect(mid - .178, VB, mid + .178, VB + .022, -.030, -.002, STONE, .004)


def skull(fr, cu, cv, h, depth, w0):
    """height-field relief; x,y normalised to the skull's height (y -0.5 chin .. 0.5 crown)"""
    def half(y):
        if y > .08: return .40 * math.sqrt(max(0, 1 - ((y - .08) / .42) ** 2)) ** .9
        if y > -.14: return .40 - .06 * ((.08 - y) / .22) ** 2
        if y > -.24: return .34 - .11 * (-.14 - y) / .10
        return max(0, .23 - .07 * ((-.24 - y) / .26) ** 3)
    def z(x, y, H):
        t = min(1, abs(x) / max(H, 1e-4)); d = (1 - t ** 2.6) ** .5
        d *= 1 - max(0, (abs(y) - .36) / .14) ** 2 * .75
        d *= .82 if y < -.2 else 1
        e = math.hypot((abs(x) - .165) / .125, (y + .035 + .10 * (abs(x) - .165)) / .115)
        if e < 1.25: d -= .85 * min(1, (1.25 - e) / .45)
        if -.21 < y < -.075 and abs(x) < .062 * (-.05 - y) / .13 + .012: d -= .6
        if abs(y + .305) < .016 and abs(x) < .2: d -= .4
        elif -.41 < y < -.225 and abs(x) < .19 and abs(((x + .0275) / .055) % 1 - .5) > .36: d -= .22
        return max(0, d)
    NY, NX = 30, 24; g = []
    for j in range(NY + 1):
        y = -.5 + j / NY; H = max(half(y), .012)
        g.append([(x, y, z(x, y, H)) for x in [H * (-1 + 2 * i / NX) for i in range(NX + 1)]])
    vs = [[bm.verts.new(fr.p(cu + x * h, cv + y * h, w0 + d * depth)) for x, y, d in r] for r in g]
    for j in range(NY):
        for i in range(NX):
            q = [vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]]
            n = (q[1].co - q[0].co).cross(q[3].co - q[0].co)
            if n.dot(fr.n) < 0: q.reverse()
            f = bm.faces.new(q); f[part] = PART; f.smooth = True
            f.material_index = BONE
    # smooth dark sockets with a scowling brow, and the nose
    w = w0 + depth * .42
    for sg in (-1, 1):
        E = []
        for t in range(18):
            a = t * math.pi / 9; x, y = .165 + .118 * math.cos(a), -.038 + .108 * math.sin(a)
            E.append((cu + sg * x * h, cv + min(y, -.022 + .42 * (x - .06)) * h))
        fr.poly(E, w, VOID)
        fr.poly([(cu + sg * x * h, cv + y * h) for x, y in ((.006, -.085), (.052, -.185), (.030, -.205), (.006, -.180))], w0 + depth * .72, VOID)


skull(FRONT, mid, .185, .185, .017, -.0165)
# crossed bones below the skull
for s1 in (-1, 1):
    A, B_ = (mid - s1 * .098, .052), (mid + s1 * .098, .108)
    FRONT.bar(A, B_, .013, -.017, -.010 + .002 * s1, BONE)
    for (u, v), d in ((A, -1), (B_, 1)):
        for k in (-1, 1): 
            c = (u + s1 * d * .003, v + k * .008)
            FRONT.prism([(c[0] + .0095 * math.cos(t * math.pi / 3), c[1] + .0095 * math.sin(t * math.pi / 3)) for t in range(6)], -.017, -.0075 + .002 * s1, BONE, .003)


def letters(fr, cu, v0, h):
    """R.I.P. drawn with blackletter-like strokes (no font used)"""
    t = h * .20; W0, W1 = -.017, -.009; M = BONE
    def stem(u):
        fr.rect(u - t / 2, v0 + t * .5, u + t / 2, v0 + h - t * .5, W0, W1, M)
        for v in (v0 + t * .45, v0 + h - t * .45): fr.prism([(u - t * .95, v), (u, v - t * .7), (u + t * .95, v), (u, v + t * .7)], W0, W1 + .0008, M)
    def bowl(u):
        a, b, c, d = (u, v0 + h - t * .45), (u + h * .42, v0 + h * .80), (u + h * .42, v0 + h * .60), (u, v0 + h * .44)
        fr.bar(a, b, t * .7, W0, W1 - .0008, M); fr.bar((b[0], b[1] + t * .3), (c[0], c[1] - t * .3), t, W0, W1, M); fr.bar(c, d, t * .7, W0, W1 - .0008, M)
    def dot(u): fr.prism([(u - t * .6, v0 + t * .6), (u, v0), (u + t * .6, v0 + t * .6), (u, v0 + t * 1.2)], W0, W1, M)
    r = cu - h * 1.12; stem(r); bowl(r); fr.bar((r + h * .12, v0 + h * .46), (r + h * .48, v0 + t * .3), t * .95, W0, W1 - .0004, M)
    dot(cu - h * .36); stem(cu); dot(cu + h * .32); stem(cu + h * .70); bowl(cu + h * .70); dot(cu + h * 1.36)


letters(FRONT, mid, -.068, .088)

# ---- back (behind the screen): plain wall, no windows
BACK.poly([(a, VB), (b, VB), (b, VT), (a, VT)], -.013, STONE)

# ---- corner buttresses with set-offs and gablets
for sx, x in ((-1, X0), (1, X1)):
    for sy, y in ((-1, Y0), (1, Y1)):
        prof = [(VB, .0015), (.02, .0015), (.045, .010), (.20, .010), (.222, .018), (VT, .018)]
        def ring(off, c=.014):
            xo, yo, xi, yi = x - sx * off, y - sy * off, x - sx * P, y - sy * P
            return [(xi, yi), (xi, yo), (xo - sx * c, yo), (xo, yo - sy * c), (xo, yi)]
        for (z0, o0), (z1, o1) in zip(prof, prof[1:]):
            r0, r1 = ring(o0), ring(o1)
            for i in range(1, 4):
                h = Vector((r0[i][0] + r0[i + 1][0], r0[i][1] + r0[i + 1][1], 0)) / 2 - Vector((x - sx * P * .7, y - sy * P * .7, 0))
                face([(*r0[i], z0), (*r0[i + 1], z0), (*r1[i + 1], z1), (*r1[i], z1)], h + Z * .001, STONE)
            if o0 != o1: pass
        for fr, c, off in ((LEFT if sx < 0 else RIGHT, y - sy * (P / 2 + .004), 0), (FRONT if sy < 0 else BACK, x - sx * (P / 2 + .004), 0)):
            g = P * .36                                   # gablet + blind lancet on each stage
            fr.prism([(c - g, .215), (c, .275), (c + g, .215), (c + g, .205), (c, .262), (c - g, .205)][0:3], -.018, -.006, PEWTER, .004)
            for v0, sp, w in ((-.095, -.035, -.0015), (.06, .15, -.010)):
                fr.poly(arch(c, .017, v0, sp, seg=3), w + .0004, VOID)
                fr.band(arch(c, .023, v0 - .004, sp, seg=3), arch(c, .017, v0 - .004, sp, seg=3), w - .001, min(w + .004, 0), IRON)

# ---- plinth and cornice (lofted rings around the cart)
def loft(prof, mat):
    def ring(o, c): 
        x0, x1, y0, y1 = X0 + o, X1 - o, Y0 + o, Y1 - o
        return [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]
    for (z0, o0), (z1, o1) in zip(prof, prof[1:]):
        r0, r1 = ring(o0, .014), ring(o1, .014)
        for i in range(8):
            j = (i + 1) % 8
            h = Vector((r0[i][0] + r0[j][0] - X0 - X1, r0[i][1] + r0[j][1] - Y0 - Y1, 0)).normalized()
            h = Vector((h.x if abs(r0[i][1] - r0[j][1]) > 1e-6 else 0, h.y if abs(r0[i][0] - r0[j][0]) > 1e-6 else 0, 0))
            up = o1 - o0
            face([(*r0[i], z0), (*r0[j], z0), (*r1[j], z1), (*r1[i], z1)], h * max(abs(z1 - z0), 1e-5) + Z * up, mat)
    return ring
loft([(Z0, .012), (Z0 + .008, 0), (-.142, 0), (-.134, .006)], STONE); loft([(-.134, .006), (-.128, .001), (-.122, .001), (VB, .013)], PEWTER)
ring = loft([(VT - .002, .016), (VT + .010, .002), (VT + .016, .002), (VT + .020, .010)], PEWTER)
loft([(VT + .020, .010), (Z1 - .016, .010), (Z1 - .008, 0), (Z1 - .004, 0), (Z1, .005)], STONE)
r = ring(.012, .014); face([(*p, Z0) for p in r], -Z, VOID)
# quatrefoil frieze studs on the cornice
for fr, a0, a1, n in ((LEFT, Y0, Y1, 11), (RIGHT, Y0, Y1, 11), (FRONT, X0, X1, 10), (BACK, X0, X1, 10)):
    for i in range(n):
        c = a0 + (a1 - a0) * (i + .5) / n; v = VT + .0335
        fr.prism([(c - .012, v), (c, v - .0105), (c + .012, v), (c, v + .0105)], -.010, -.002, IRON if i % 2 else PEWTER, .003)

# ---- rim top and the velvet inside
top_o = ring(.005, .014); I = [(IX0, IY0), (IX1, IY0), (IX1, IY1), (IX0, IY1)]
for i in range(4):
    j = (i + 1) % 4
    face([(*top_o[2 * i], Z1), (*top_o[2 * i + 1], Z1), (*I[j], Z1), (*I[i], Z1)], Z, STONE)
    face([(*top_o[2 * i + 1], Z1), (*top_o[(2 * i + 2) % 8], Z1), (*I[j], Z1)], Z, STONE)
    h = Vector((CX, 0, 0)) - Vector(((I[i][0] + I[j][0]) / 2, (I[i][1] + I[j][1]) / 2, 0))
    face([(*I[i], Z1), (*I[j], Z1), (*I[j], Z1 - .045), (*I[i], Z1 - .045)], h, IRON)
    face([(*I[i], FLOOR), (*I[j], FLOOR), (*I[j], Z1 - .045), (*I[i], Z1 - .045)], h, VELVET)
face([(*p, FLOOR) for p in I], Z, VELVET)

# ---- coffin lid: two leaves, hinged at the sides
S0 = LIDTOP - .034
TOP = Frame((0, 0, LIDTOP), (1, 0, 0), (0, 0, 1), (0, -1, 0))   # v = towards the front (head of the coffin)
VL0, VL1 = -IY1 + .003, -IY0 - .003
coffin = [(0, .306), (.115, .306), (.205, .135), (.130, -.306), (0, -.306)]
for PART, sg in ((1, -1), (2, 1)):
    g = .0012; e = (IX1 - IX0) / 2 - .003
    m = lambda u: CX + sg * max(u, g)
    TOP.prism([(m(0), VL0), (m(e), VL0), (m(e), VL1), (m(0), VL1)], S0 - LIDTOP, -.013, STONE, 0)
    face([TOP.p(u, v, S0 - LIDTOP) for u, v in ((m(0), VL0), (m(e), VL0), (m(e), VL1), (m(0), VL1))], -Z, VELVET)
    TOP.prism([(m(u), v) for u, v in coffin], -.013, -.007, IRON)
    outer = [(m(u), v) for u, v in coffin]
    inner = [(m(u), v) for u, v in [(0, .292), (.106, .292), (.189, .133), (.118, -.292), (0, -.292)]]
    TOP.band(outer, inner, -.013, -.003, PEWTER)
    # half of the cross
    TOP.rect(*sorted((m(0), m(.020)))[:1], -.255, sorted((m(0), m(.020)))[1], .255, -.008, 0, PEWTER)
    TOP.rect(sorted((m(.020), m(.112)))[0], .090, sorted((m(.020), m(.112)))[1], .130, -.008, 0, PEWTER)
    TOP.prism([(m(.112), .078), (m(.112), .142), (m(.134), .110)], -.008, 0, PEWTER)
    TOP.prism([(m(0), .255), (m(.032), .255), (m(0), .279)], -.008, 0, PEWTER)
    TOP.prism([(m(0), -.255), (m(.032), -.255), (m(0), -.279)], -.008, 0, PEWTER)
    TOP.prism([(m(0), .145), (m(.035), .110), (m(0), .075)], -.008, 0, IRON)
    for v in (-.22, .0, .22):                                         # hinge straps
        TOP.prism([(m(e), v - .013), (m(e - .045), v - .009), (m(e - .062), v), (m(e - .045), v + .009), (m(e), v + .013)], -.013, -.006, IRON, .002)
    for v in (.28, -.28): TOP.prism([(m(.262) + .010 * math.cos(t * math.pi / 3), v + .010 * math.sin(t * math.pi / 3)) for t in range(6)], -.013, -.004, PEWTER, .003)
    for u, v in ((.055, .27), (.150, .19), (.170, .06), (.135, -.12), (.10, -.27)): TOP.prism([(m(u) + .006 * math.cos(t * math.pi / 3), v + .006 * math.sin(t * math.pi / 3)) for t in range(6)], -.007, -.003, PEWTER, .002)
PART = 0

# ---- the game's handle and screen mount, geometry untouched
src = bpy.data.objects["Item Cart Small/Cart Mesh"]; hb = bmesh.new(); hb.from_mesh(src.data)
w = hb.copy(); keep = 0; pos = {}
key = lambda c: tuple(round(x, 4) for x in c)
adj = {}
for f in hb.faces:
    ks = [key(v.co) for v in f.verts]
    for k in ks: adj.setdefault(k, set()).update(ks)
start = min(adj, key=lambda k: k[2]); start = min(adj, key=lambda k: (k[0]))   # the shell owns the smallest x
seen = {start}; st = [start]
while st:
    for q in adj[st.pop()]:
        if q not in seen: seen.add(q); st.append(q)
hm = []
for f in hb.faces:
    if key(f.verts[0].co) in seen: continue
    nf = bm.faces.new([bm.verts.new(v.co) for v in f.verts]); nf.material_index = IRON; nf[part] = 0; keep += 1
print("handle/mount faces kept:", keep)

# ================================================================= materials
def material(name, dark, light, edge, metal, rough, scale=9, emit=None, quilt=False, mottled=.5):
    m = bpy.data.materials.new("Grave " + name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links; N.clear()
    def nd(t, **k):
        n = N.new(t)
        for a, v in k.items(): setattr(n, a, v)
        return n
    geo = nd("ShaderNodeTexCoord"); vec = geo.outputs["Object"]
    def tex(s, d=6):
        n = nd("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = s; n.inputs["Detail"].default_value = d; n.inputs["Roughness"].default_value = .65
        L.new(vec, n.inputs["Vector"]); return n.outputs[0]
    def mr(x, a, b, c=0., d=1.):
        n = nd("ShaderNodeMapRange"); L.new(x, n.inputs[0])
        for i, v in enumerate((a, b, c, d)): n.inputs[i + 1].default_value = v
        return n.outputs[0]
    def mix(f, a, b, mode="MIX"):
        n = nd("ShaderNodeMix", data_type="RGBA", blend_type=mode)
        for i, v in ((0, f), (6, a), (7, b)):
            if hasattr(v, "default_value"): L.new(v, n.inputs[i])
            else: n.inputs[i].default_value = v if i == 0 else (*v, 1)
        return n.outputs[2]
    def mathn(op, a, b):
        n = nd("ShaderNodeMath", operation=op)
        for i, v in enumerate((a, b)):
            if hasattr(v, "default_value"): L.new(v, n.inputs[i])
            else: n.inputs[i].default_value = v
        return n.outputs[0]
    big, fine = tex(scale), tex(scale * 6)
    col = mix(mr(big, .35, .68), dark, light)
    col = mix(mr(fine, .52, .75, 0, mottled), col, tuple(c * .35 for c in dark))
    height = fine
    if quilt:
        sep = nd("ShaderNodeSeparateXYZ"); L.new(vec, sep.inputs[0]); x, y, z = sep.outputs
        s = mathn("ADD", x, y); a, b = mathn("ADD", s, z), mathn("SUBTRACT", s, z)
        gn = nd("ShaderNodeNewGeometry"); ns = nd("ShaderNodeSeparateXYZ"); L.new(gn.outputs["True Normal"], ns.inputs[0])
        flat = mathn("GREATER_THAN", mathn("ABSOLUTE", ns.outputs[2], 0), .5); wall = mathn("SUBTRACT", 1., flat)
        pick = lambda f_, w_: mathn("ADD", mathn("MULTIPLY", flat, f_), mathn("MULTIPLY", wall, w_))
        a, b = pick(mathn("ADD", x, y), a), pick(mathn("SUBTRACT", x, y), b)
        lines = None
        for q in (a, b):
            t = mathn("ABSOLUTE", mathn("SINE", mathn("MULTIPLY", q, 26.), 0), 0)
            lines = t if lines is None else mathn("MINIMUM", lines, t)
        col = mix(mr(lines, 0, .55), tuple(c * .18 for c in dark), col); height = mr(lines, 0, .8)
    if edge:   # worn, brighter edges (convexity from the Bevel node)
        bev = nd("ShaderNodeBevel", samples=6); bev.inputs["Radius"].default_value = .0035
        g2 = nd("ShaderNodeNewGeometry"); dot = nd("ShaderNodeVectorMath", operation="DOT_PRODUCT")
        L.new(bev.outputs[0], dot.inputs[0]); L.new(g2.outputs["True Normal"], dot.inputs[1])
        wear = mathn("MULTIPLY", mr(dot.outputs["Value"], .995, .85), mr(tex(35), .36, .58)); col = mix(wear, col, edge)
    if not emit:
        ao = nd("ShaderNodeAmbientOcclusion", samples=16); ao.inputs["Distance"].default_value = .07
        col = mix(1., col, mix(mr(ao.outputs["AO"], .15, .95), (.16, .14, .19), (1, 1, 1)), "MULTIPLY")
    else:      # leaded glass: diamond panes of different tints
        sep = nd("ShaderNodeSeparateXYZ"); L.new(vec, sep.inputs[0]); x, y, z = sep.outputs
        s = mathn("ADD", x, y); ids = []; lead = None
        for q in (mathn("ADD", mathn("MULTIPLY", s, 1.5), z), mathn("SUBTRACT", mathn("MULTIPLY", s, 1.5), z)):
            k = mathn("MULTIPLY", q, 24.); fr_ = mathn("FRACT", k, 0); ids.append(mathn("FLOOR", k, 0))
            t = mathn("MINIMUM", fr_, mathn("SUBTRACT", 1., fr_)); lead = t if lead is None else mathn("MINIMUM", lead, t)
        cv = nd("ShaderNodeCombineXYZ"); L.new(ids[0], cv.inputs[0]); L.new(ids[1], cv.inputs[1])
        wn = nd("ShaderNodeTexWhiteNoise"); L.new(cv.outputs[0], wn.inputs[0])
        rmp = nd("ShaderNodeValToRGB"); L.new(wn.outputs[0], rmp.inputs[0]); cr = rmp.color_ramp; cr.interpolation = "CONSTANT"
        cr.elements[0].color = (.16, .02, .42, 1); cr.elements[1].position = .35; cr.elements[1].color = (.33, .05, .70, 1)
        for p, c in ((.62, (.09, .02, .30, 1)), (.82, (.62, .10, .55, 1))): cr.elements.new(p).color = c
        lm = mr(lead, .05, .09)
        col = mix(lm, (.006, .005, .008), rmp.outputs[0])
        col = mix(1., col, mix(mr(big, .3, .7), (.45, .45, .45), (1, 1, 1)), "MULTIPLY")
    out = nd("ShaderNodeOutputMaterial"); em = nd("ShaderNodeEmission"); L.new(col, em.inputs[0])
    bump = nd("ShaderNodeBump"); bump.inputs["Strength"].default_value = .55 if quilt else .25; bump.inputs["Distance"].default_value = .012 if quilt else .002
    L.new(height, bump.inputs["Height"])
    pr = nd("ShaderNodeBsdfPrincipled"); L.new(bump.outputs[0], pr.inputs["Normal"])
    m["metal"], m["smooth"] = metal, 1 - rough; m["glow"] = 1 if emit else 0
    return m, (em, pr, out, col)


specs = [("Stone", (.020, .020, .026), (.062, .060, .072), (.20, .19, .22), 0, .82, 9),
         ("Iron", (.008, .008, .010), (.020, .019, .024), (.12, .115, .13), .7, .48, 14),
         ("Pewter", (.095, .09, .105), (.21, .20, .225), (.50, .48, .52), .75, .42, 16),
         ("Glass", (.1, .02, .3), (.2, .04, .5), None, 0, .2, 12, True),
         ("Velvet", (.050, .007, .085), (.105, .016, .165), None, 0, .9, 10, None, "wall"),
         ("Bone", (.23, .19, .13), (.46, .40, .29), (.62, .56, .43), 0, .7, 14),
         ("Void", (.004, .004, .006), (.009, .008, .012), None, 0, .9, 9)]
me = bpy.data.meshes.new("Mobile Grave Body"); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(me)
mats = [material(*s) for s in specs]
for m, _ in mats: me.materials.append(m)
ob = bpy.data.objects.new("Mobile Grave Body", me); bpy.context.scene.collection.objects.link(ob)
bpy.data.objects.remove(src)
for v in me.vertices: pass
tris = sum(len(p.vertices) - 2 for p in me.polygons)
lo = [min(v.co[i] for v in me.vertices) for i in range(3)]; hi = [max(v.co[i] for v in me.vertices) for i in range(3)]
print("TRIS", tris, "BOUNDS", [round(x, 3) for x in lo], [round(x, 3) for x in hi])

# lids are baked away from the body so they do not shade it
pa = me.attributes["part"].data; lidv = set()
for p in me.polygons:
    if pa[p.index].value: lidv.update(p.vertices)
for i in lidv: me.vertices[i].co.z += 2
sc = bpy.context.scene; vl = bpy.context.view_layer
bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); vl.objects.active = ob
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.0025, area_weight=.2)
bpy.ops.object.mode_set(mode="OBJECT")
sc.render.engine = "CYCLES"; sc.cycles.samples = 12; sc.render.bake.margin = 6
try:
    pf = bpy.context.preferences.addons["cycles"].preferences
    for t in ("OPTIX", "CUDA", "HIP"):
        try: pf.compute_device_type = t
        except TypeError: continue
        pf.get_devices()
        if any(d.type == t for d in pf.devices):
            for d in pf.devices: d.use = d.type == t
            sc.cycles.device = "GPU"; print("GPU", t); break
except Exception as ex: print("cpu", ex)


def bake(name, kind, srgb=True):
    img = bpy.data.images.new(name, SIZE, SIZE, alpha=False); img.colorspace_settings.name = "sRGB" if srgb else "Non-Color"
    for m, (em, pr, out, col) in mats:
        nt = m.node_tree; t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; nt.nodes.active = t
        for l in list(em.inputs[0].links): nt.links.remove(l)
        if kind == "color": nt.links.new(col, em.inputs[0])
        elif kind == "emit":
            if m["glow"]: nt.links.new(col, em.inputs[0])
            else: em.inputs[0].default_value = (0, 0, 0, 1)
        elif kind == "ms": em.inputs[0].default_value = (m["metal"], m["smooth"], 0, 1)
        nt.links.new((pr if kind == "normal" else em).outputs[0], out.inputs[0])
    bpy.ops.object.bake(type="NORMAL" if kind == "normal" else "EMIT")
    img.filepath_raw = os.path.join(OUT, name + ".png"); img.file_format = "PNG"; img.save(); return img


base = bake("MobileGrave_BaseColor", "color"); emi = bake("MobileGrave_Emissive", "emit")
nrm = bake("MobileGrave_Normal", "normal", False); ms = bake("MobileGrave_MetalSmooth", "ms", False)
for i in lidv: me.vertices[i].co.z -= 2

# ---- one final material, like the game's Standard shader
fm = bpy.data.materials.new("Mobile Grave"); fm.use_nodes = True; nt = fm.node_tree; b_ = nt.nodes["Principled BSDF"]
def ti(img):
    n = nt.nodes.new("ShaderNodeTexImage"); n.image = img; return n.outputs[0]
nt.links.new(ti(base), b_.inputs["Base Color"]); nt.links.new(ti(emi), b_.inputs["Emission Color"]); b_.inputs["Emission Strength"].default_value = 2.2
nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(ti(nrm), nm.inputs["Color"]); nt.links.new(nm.outputs[0], b_.inputs["Normal"])
sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(ti(ms), sp.inputs[0]); nt.links.new(sp.outputs[0], b_.inputs["Metallic"])
iv = nt.nodes.new("ShaderNodeMath"); iv.operation = "SUBTRACT"; iv.inputs[0].default_value = 1; nt.links.new(sp.outputs[1], iv.inputs[1]); nt.links.new(iv.outputs[0], b_.inputs["Roughness"])
me.materials.clear(); me.materials.append(fm)
for p in me.polygons: p.material_index = 0
# split the leaves off, origins on their hinge lines
for k, nme, hx in ((1, "Mobile Grave Lid L", IX0 + .003), (2, "Mobile Grave Lid R", IX1 - .003)):
    o2 = ob.copy(); o2.data = me.copy(); o2.name = o2.data.name = nme; sc.collection.objects.link(o2)
    q = bmesh.new(); q.from_mesh(o2.data); l = q.faces.layers.int["part"]
    bmesh.ops.delete(q, geom=[f for f in q.faces if f[l] != k], context="FACES"); q.to_mesh(o2.data)
    h = Vector((hx, 0, LIDTOP - .013)); o2.data.transform(Matrix.Translation(-h)); o2.location = h
q = bmesh.new(); q.from_mesh(me); l = q.faces.layers.int["part"]
bmesh.ops.delete(q, geom=[f for f in q.faces if f[l]], context="FACES"); q.to_mesh(me)
for m, _ in mats: bpy.data.materials.remove(m)
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "MobileGrave.blend")); print("SAVED")
