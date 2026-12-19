"""Build the MOBILE GRAVE body from the measured plan.

Run with Blender:
    blender --background CartSmall.blend --python build_goth.py -- _tmp/body.blend
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector


OUTER = {"R": ("x", 0.362), "L": ("x", -0.403), "F": ("y", -0.390)}
NORMAL = {"R": Vector((1, 0, 0)), "L": Vector((-1, 0, 0)), "F": Vector((0, -1, 0))}
TU = {"R": Vector((0, 1, 0)), "L": Vector((0, 1, 0)), "F": Vector((1, 0, 0))}
TZ = Vector((0, 0, 1))


class Geometry:
    def __init__(self):
        self.verts = []
        self.faces = []
        self.zones = []

    def face(self, points, wanted, zone=1):
        pts = [Vector(p) for p in points]
        if len(pts) < 3:
            return
        n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
        if n.length_squared < 1e-18:
            return
        if n.dot(Vector(wanted)) < 0:
            pts.reverse()
        ids = []
        for p in pts:
            ids.append(len(self.verts))
            self.verts.append(tuple(p))
        self.faces.append(tuple(ids))
        self.zones.append(zone)

    def wall_point(self, wall, u, z, d):
        if wall == "R":
            return (0.362 - d, u, z)
        if wall == "L":
            return (-0.403 + d, u, z)
        return (u, -0.390 + d, z)

    def wall_vector(self, wall, du, dz):
        return TU[wall] * du + TZ * dz

    def depth_vector(self, wall):
        return -NORMAL[wall]

    def panel(self, wall, outline, back_d=0.032, back_cap=False, zone=1, skip_edges=()):
        """Prism from a convex (u,z,d) front outline into its hidden backing."""
        pts = list(outline)
        if len(pts) < 3:
            return
        # Front cap. All planned profiles passed here are convex.
        p0 = pts[0]
        for i in range(1, len(pts) - 1):
            tri = [p0, pts[i], pts[i + 1]]
            self.face([self.wall_point(wall, *p) for p in tri], NORMAL[wall], zone)
        # Outer walls. For CCW (u,z), the right-hand 2D normal is outward.
        signed = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
                     for i in range(len(pts)))
        orient = 1 if signed >= 0 else -1
        for i, a in enumerate(pts):
            if i in skip_edges:
                continue
            b = pts[(i + 1) % len(pts)]
            du, dz = b[0] - a[0], b[1] - a[1]
            outward2 = (dz * orient, -du * orient)
            wanted = self.wall_vector(wall, *outward2)
            q = [self.wall_point(wall, a[0], a[1], a[2]),
                 self.wall_point(wall, b[0], b[1], b[2]),
                 self.wall_point(wall, b[0], b[1], back_d),
                 self.wall_point(wall, a[0], a[1], back_d)]
            self.face(q, wanted, zone)
        if back_cap:
            back = [self.wall_point(wall, p[0], p[1], back_d) for p in pts]
            for i in range(1, len(back) - 1):
                self.face([back[0], back[i], back[i + 1]], -NORMAL[wall], zone)

    def box(self, wall, u0, u1, z0, z1, d, zone=1):
        self.panel(wall, [(u0, z0, d), (u1, z0, d), (u1, z1, d), (u0, z1, d)], zone=zone)

    def stepped_band(self, wall, rows, back_d=0.032, end_caps=(True, True), edge_caps=(True, True), zone=1):
        """A box-like band whose front setback changes only by height.

        Each row is (z, u0, u1, d); joining rows as quads avoids a diagonal
        depth interpolation across the broad face of a chamfer.
        """
        front = [(z, u0, u1, d) for z, u0, u1, d in rows]
        for a, b in zip(front, front[1:]):
            za, la, ha, da = a
            zb, lb, hb, db = b
            self.face([self.wall_point(wall, la, za, da), self.wall_point(wall, ha, za, da),
                       self.wall_point(wall, hb, zb, db), self.wall_point(wall, lb, zb, db)], NORMAL[wall], zone)
            # Left and right side walls into the hidden backing.
            if end_caps[0]:
                self.face([self.wall_point(wall, la, za, da), self.wall_point(wall, lb, zb, db),
                           self.wall_point(wall, lb, zb, back_d), self.wall_point(wall, la, za, back_d)], -TU[wall], zone)
            if end_caps[1]:
                self.face([self.wall_point(wall, ha, za, da), self.wall_point(wall, hb, zb, db),
                           self.wall_point(wall, hb, zb, back_d), self.wall_point(wall, ha, za, back_d)], TU[wall], zone)
        # Bottom and top exposed edges.
        caps = ((front[0], -1, edge_caps[0]), (front[-1], 1, edge_caps[1]))
        for row, sign, enabled in caps:
            if not enabled:
                continue
            z, lo, hi, d = row
            wanted = TZ * sign
            self.face([self.wall_point(wall, lo, z, d), self.wall_point(wall, hi, z, d),
                       self.wall_point(wall, hi, z, back_d), self.wall_point(wall, lo, z, back_d)], wanted, zone)

    def ring(self, wall, uc, zc, rin, rout, d, seg):
        inner, outer = [], []
        for i in range(seg):
            ang = 2.0 * math.pi * i / seg
            inner.append((uc + rin * math.cos(ang), zc + rin * math.sin(ang)))
            outer.append((uc + rout * math.cos(ang), zc + rout * math.sin(ang)))
        for i in range(seg):
            j = (i + 1) % seg
            # Annular front sector.
            self.face([self.wall_point(wall, *outer[i], d), self.wall_point(wall, *outer[j], d),
                       self.wall_point(wall, *inner[j], d), self.wall_point(wall, *inner[i], d)], NORMAL[wall])
            # Outer cylindrical wall, outward from the ring.
            self.face([self.wall_point(wall, *outer[i], d), self.wall_point(wall, *outer[j], d),
                       self.wall_point(wall, *outer[j], 0.032), self.wall_point(wall, *outer[i], 0.032)],
                      self.wall_vector(wall, outer[i][0] + outer[j][0] - 2 * uc,
                                       outer[i][1] + outer[j][1] - 2 * zc))
            # Inner cylindrical wall, facing the hole.
            self.face([self.wall_point(wall, *inner[i], d), self.wall_point(wall, *inner[j], d),
                       self.wall_point(wall, *inner[j], 0.032), self.wall_point(wall, *inner[i], 0.032)],
                      -self.wall_vector(wall, inner[i][0] + inner[j][0] - 2 * uc,
                                        inner[i][1] + inner[j][1] - 2 * zc))

    @staticmethod
    def _arch_arc(uc, zspring, a, band, side, inner, seg):
        # side=+1 is the right half; -1 is the left half.
        r = 2.0 * a if inner else 2.0 * a + band
        center = uc - a if side > 0 else uc + a
        alpha = math.acos(max(-1.0, min(1.0, a / r)))
        if side > 0:
            start, end = 0.0, alpha
        else:
            start, end = math.pi - alpha, math.pi
        return [(center + r * math.cos(start + (end - start) * i / seg),
                 zspring + r * math.sin(start + (end - start) * i / seg)) for i in range(seg + 1)]

    def arch(self, wall, uc, zbottom, zspring, a, band, d, seg):
        # Inner and outer arcs use the specified shared centers and radii R / R+band.
        for side in (-1, 1):
            inn = self._arch_arc(uc, zspring, a, band, side, True, seg)
            out = self._arch_arc(uc, zspring, a, band, side, False, seg)
            for i in range(seg):
                self.face([self.wall_point(wall, *inn[i], d), self.wall_point(wall, *inn[i + 1], d),
                           self.wall_point(wall, *out[i + 1], d), self.wall_point(wall, *out[i], d)],
                          NORMAL[wall])
            # Front of each upright jamb.
            u_inner = uc + side * a
            u_outer = uc + side * (a + band)
            self.face([self.wall_point(wall, u_inner, zbottom, d),
                       self.wall_point(wall, u_inner, zspring, d),
                       self.wall_point(wall, u_outer, zspring, d),
                       self.wall_point(wall, u_outer, zbottom, d)], NORMAL[wall])

            # Shells following the inner and outer contour, open only at the hidden back.
            tail_inner = inn[1:] if side > 0 else inn
            tail_outer = out[1:] if side > 0 else out
            contour_inner = [(u_inner, zbottom), (u_inner, zspring)] + tail_inner
            contour_outer = [(u_outer, zbottom), (u_outer, zspring)] + tail_outer
            for contour, is_outer in ((contour_inner, False), (contour_outer, True)):
                for j in range(len(contour) - 1):
                    p, q = contour[j], contour[j + 1]
                    midu, midz = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
                    circle_u = uc - side * a
                    radial = (midu - circle_u, midz - zspring)
                    # The outside shell faces away from the arc center; the inside
                    # shell faces the lancet opening.
                    wanted = self.wall_vector(wall, *radial)
                    if not is_outer:
                        wanted = -wanted
                    self.face([self.wall_point(wall, *p, d), self.wall_point(wall, *q, d),
                               self.wall_point(wall, *q, 0.032), self.wall_point(wall, *p, 0.032)], wanted)
            # Exposed lower ends of the open-bottom lancet frame.
            for s in (side,):
                ui, uo = uc + s * a, uc + s * (a + band)
                self.face([self.wall_point(wall, ui, zbottom, d), self.wall_point(wall, uo, zbottom, d),
                           self.wall_point(wall, uo, zbottom, 0.032), self.wall_point(wall, ui, zbottom, 0.032)],
                          self.wall_vector(wall, s, 0))

    def disk(self, wall, uc, zc, radius, d, seg=16):
        pts = [(uc + radius * math.cos(2 * math.pi * i / seg),
                zc + radius * math.sin(2 * math.pi * i / seg), d) for i in range(seg)]
        self.panel(wall, pts)

    def glass_disk(self, wall, uc, zc, radius, d, seg=32):
        pts = [(uc + radius * math.cos(2 * math.pi * i / seg),
                zc + radius * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
        center = (uc, zc)
        for i in range(seg):
            j = (i + 1) % seg
            self.face([self.wall_point(wall, *center, d), self.wall_point(wall, *pts[i], d),
                       self.wall_point(wall, *pts[j], d)], NORMAL[wall], 2)

    def glass_arch(self, wall, uc, zbottom, zspring, a, d, seg, inset=0.002):
        """A single planar fill, tucked slightly under the surrounding iron frame."""
        a += inset
        zbottom -= inset
        left = self._arch_arc(uc, zspring, a, 0.0, -1, True, seg)
        right = self._arch_arc(uc, zspring, a, 0.0, 1, True, seg)
        # _arch_arc returns left tip-to-spring and right spring-to-tip.
        outline = [(uc - a, zbottom), (uc - a, zspring)]
        outline.extend(list(reversed(left))[1:])
        outline.extend(list(reversed(right))[1:])
        outline.append((uc + a, zbottom))
        origin = outline[0]
        for i in range(1, len(outline) - 1):
            self.face([self.wall_point(wall, *origin, d),
                       self.wall_point(wall, *outline[i], d),
                       self.wall_point(wall, *outline[i + 1], d)], NORMAL[wall], 2)

    def radial_bar(self, wall, uc, zc, r0, r1, width, angle, d):
        # Rectangle whose long axis runs radially from the hub.
        ca, sa = math.cos(angle), math.sin(angle)
        px, pz = -sa * width / 2.0, ca * width / 2.0
        pts = [(uc + r0 * ca + px, zc + r0 * sa + pz, d),
               (uc + r1 * ca + px, zc + r1 * sa + pz, d),
               (uc + r1 * ca - px, zc + r1 * sa - pz, d),
               (uc + r0 * ca - px, zc + r0 * sa - pz, d)]
        self.panel(wall, pts)

    def label(self, wall, center_u, zbase=0.050, ztip=0.110, width=0.044, d=0.001, zone=0):
        self.panel(wall, [(center_u - width / 2, zbase, d),
                          (center_u + width / 2, zbase, d), (center_u, ztip, d)], zone=zone, skip_edges=(0,))

    def pillar(self, side, rear=False):
        """Loft one clipped 60 mm corner pier through the stepped setback."""
        if side == "L":
            x0, x1 = -0.403, -0.343
            left = True
        else:
            x0, x1 = 0.302, 0.362
            left = False
        if rear:
            y0, y1 = 0.344, 0.403
            clip = "back_left" if left else "back_right"
        else:
            y0, y1 = -0.390, -0.330
            clip = "front_left" if left else "front_right"

        def section(d):
            xa = x0 + d if left else x0
            xb = x1 if left else x1 - d
            ya = y0 + d if not rear else y0
            yb = y1 - d if rear else y1
            c = 0.012
            if clip == "front_left":
                return [(xa + c, ya), (xb, ya), (xb, yb), (xa, yb), (xa, ya + c)]
            if clip == "front_right":
                return [(xa, ya), (xb - c, ya), (xb, ya + c), (xb, yb), (xa, yb)]
            if clip == "back_left":
                return [(xa, ya), (xb, ya), (xb, yb), (xa + c, yb), (xa, yb - c)]
            return [(xa, ya), (xb, ya), (xb, yb - c), (xb - c, yb), (xa, yb)]

        # A 0.6 mm inset separates the rear-pier faces from the retained game shell.
        levels = [(-0.135, 0.0006), (0.060, 0.0006), (0.085, 0.007), (0.342, 0.007)]
        rings = []
        for z, d in levels:
            rings.append([(x, y, z) for x, y in section(d)])
        # bottom cap
        center0 = Vector((sum(p[0] for p in rings[0]) / 5, sum(p[1] for p in rings[0]) / 5, levels[0][0]))
        for i in range(1, 4):
            self.face([rings[0][0], rings[0][i], rings[0][i + 1]], Vector((0, 0, -1)), 0)
        # Side quads through the setback and the straight shaft.
        for k in range(len(levels) - 1):
            low, high = rings[k], rings[k + 1]
            for i in range(5):
                j = (i + 1) % 5
                cx = (low[i][0] + low[j][0] + high[i][0] + high[j][0]) / 4
                cy = (low[i][1] + low[j][1] + high[i][1] + high[j][1]) / 4
                pcx = sum(p[0] for p in low) / 5
                pcy = sum(p[1] for p in low) / 5
                self.face([low[i], low[j], high[j], high[i]], Vector((cx - pcx, cy - pcy, 0)), 0)
        # top cap
        top = rings[-1]
        for i in range(1, 4):
            self.face([top[0], top[i], top[i + 1]], Vector((0, 0, 1)), 0)

        # A triangular label on each exterior plane of this pier.
        if rear:
            side_center = (y0 + y1 - 0.007) / 2
        else:
            side_center = (y0 + y1 + 0.007) / 2
        self.label("R" if side == "R" else "L", side_center)
        # Front/rear outside X face: front pillars label the F plane; rear pillars
        # use the rear-facing vertical plane, where the depth convention still maps to y.
        if rear:
            # rear labels are on the y=+0.403 plane; create a 3D triangle directly.
            yy = 0.402  # d=.001 from the rear outside face
            xc = (x0 + x1 + (0.007 if left else -0.007)) / 2
            pts = [(xc - .022, yy, .050), (xc + .022, yy, .050), (xc, yy, .110)]
            # rear plane normal +Y
            for tri in ([pts[0], pts[1], pts[2]],):
                self.face(tri, Vector((0, 1, 0)), 0)
            # front direction shell for the label, enough depth to embed in the pier
            back = [(p[0], 0.371, p[2]) for p in pts]
            for i in range(3):
                j = (i + 1) % 3
                mid = (Vector(pts[i]) + Vector(pts[j])) * 0.5
                wanted = Vector((mid.x - xc, 0, mid.z - .070))
                self.face([pts[i], pts[j], back[j], back[i]], wanted, 0)
        else:
            front_u = (x0 + x1 + (0.007 if left else -0.007)) / 2
            self.label("F", front_u)


def build_base(g):
    obj = next((o for o in bpy.data.objects if o.type == "MESH" and o.name.endswith("Cart Mesh")), None)
    if obj is None:
        raise RuntimeError("could not find game mesh ending in 'Cart Mesh'")
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    mw = obj.matrix_world.copy()
    drop = []
    for f in bm.faces:
        coords = [mw @ v.co for v in f.verts]
        center = sum(coords, Vector()) / len(coords)
        normal = (mw.to_3x3() @ f.normal).normalized()
        handle = all(p.z > 0.345 and p.y > 0.38 and abs(p.x + 0.02) < 0.27 for p in coords)
        wall = (normal.z < 0.9 and -0.175 < center.z < 0.4025 and
                (center.x > 0.325 or center.x < -0.366 or center.y < -0.345) and center.y < 0.385)
        if handle or wall:
            drop.append(f)
    if drop:
        bmesh.ops.delete(bm, geom=drop, context="FACES")
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    for v in bm.verts:
        v.co = mw @ v.co
    bm.normal_update()
    bm.to_mesh(g.base_mesh)
    bm.free()


def build_details(g):
    # Backing plates: full depth including the rear face.
    for wall in ("R", "L"):
        g.panel(wall, [(-0.360, -0.178, .028), (.384, -0.178, .028),
                       (.384, .402, .028), (-0.360, .402, .028)], back_d=.062, back_cap=True,
                zone=0, skip_edges=(0,))
    g.panel("F", [(-.373, -.178, .028), (.332, -.178, .028),
                   (.332, .402, .028), (-.373, .402, .028)], back_d=.062, back_cap=True,
            zone=0, skip_edges=(0,))

    # Plinth, with a 15 mm sloped shoulder into the plate.
    for wall in ("R", "L"):
        g.stepped_band(wall, [(-.178, -.386, .402, .004), (-.135, -.386, .402, .004),
                              (-.120, -.376, .402, .014)], end_caps=(False, True), edge_caps=(False, False))
    g.stepped_band("F", [(-.178, -.399, .358, .004), (-.135, -.399, .358, .004),
                          (-.120, -.389, .348, .014)], end_caps=(False, False), edge_caps=(False, False))

    # Three stepped cornice courses, with a 4 mm bevel along each lower edge.
    courses = [(.340, .355, .014, .004), (.355, .372, .007, .004), (.372, .402, .000, .004)]
    for z0, z1, d, bevel in courses:
        side_d = d + (.0006 if d == 0.0 else 0.0)
        g.stepped_band("R", [(z0, -.390 + side_d + bevel, .402, side_d + bevel),
                             (z0 + bevel, -.390 + side_d, .402, side_d), (z1, -.390 + side_d, .402, side_d)],
                        end_caps=(False, True), edge_caps=(False, z1 == .402))
        g.stepped_band("L", [(z0, -.390 + side_d + bevel, .402, side_d + bevel),
                             (z0 + bevel, -.390 + side_d, .402, side_d), (z1, -.390 + side_d, .402, side_d)],
                        end_caps=(False, True), edge_caps=(False, z1 == .402))
        g.stepped_band("F", [(z0, -.403 + d + bevel, .362 - d - bevel, d + bevel),
                             (z0 + bevel, -.403 + d, .362 - d, d),
                             (z1, -.403 + d, .362 - d, d)], end_caps=(False, False),
                        edge_caps=(False, False))
        if side_d != d:
            frows = [(z0, d + bevel), (z0 + bevel, d), (z1, d)]
            srows = [(z0, side_d + bevel), (z0 + bevel, side_d), (z1, side_d)]
            for side_sign in (-1, 1):
                for k in range(2):
                    za, da = frows[k]
                    zb, db = frows[k + 1]
                    sa, sb = srows[k][1], srows[k + 1][1]
                    if side_sign < 0:
                        fa = (-.403 + da, -.390 + da, za)
                        ga = (-.403 + sa, -.390 + sa, za)
                        fb = (-.403 + db, -.390 + db, zb)
                        gb = (-.403 + sb, -.390 + sb, zb)
                        outward = Vector((-1, -1, 0))
                    else:
                        fa = (.362 - da, -.390 + da, za)
                        ga = (.362 - sa, -.390 + sa, za)
                        fb = (.362 - db, -.390 + db, zb)
                        gb = (.362 - sb, -.390 + sb, zb)
                        outward = Vector((1, -1, 0))
                    g.face([fa, ga, gb, fb], outward, 1)

    # Four clipped corner piers, two at the front and two at the rear.
    for side in ("L", "R"):
        g.pillar(side, False)
        g.pillar(side, True)

    # Side elevations.
    for wall in ("R", "L"):
        g.box(wall, -.011, .025, -.125, .342, .006, zone=0)
        for uc in (-.1705, .1845):
            g.arch(wall, uc, -.119, .110, .111, .024, .010, 10)
            g.arch(wall, uc, -.119, .110, .101, .012, .018, 10)
            g.box(wall, uc - .139, uc + .139, -.121, -.095, .004)
            g.box(wall, uc - .006, uc + .006, -.100, .165, .016)
            for du in (-.0535, .0535):
                g.arch(wall, uc + du, -.100, .090, .0395, .008, .018, 6)
            g.ring(wall, uc, .215, .038, .050, .016, 20)
            for petal, (du, dz) in enumerate(((0, .020), (0, -.020), (-.020, 0), (.020, 0))):
                # Tiny depth offsets keep the overlapping quatrefoil lobes from z-fighting.
                g.ring(wall, uc + du, .215 + dz, .012, .018, .019 + petal * .0005, 8)

    # Front elevation.
    uc = -.0205
    g.arch("F", uc, -.119, .048, .150, .022, .010, 12)
    g.arch("F", uc, -.119, .048, .140, .012, .018, 12)
    g.box("F", uc - .176, uc + .176, -.121, -.095, .004)
    g.ring("F", uc, .165, .074, .088, .012, 32)
    g.ring("F", uc, .165, .052, .057, .017, 32)
    for i in range(8):
        g.radial_bar("F", uc, .165, .015, .078, .007, math.pi * i / 4, .014)
    g.disk("F", uc, .165, .020, .010, 8)
    for du in (-.0927, 0, .0927):
        g.arch("F", uc + du, -.100, -.030, .0347, .008, .018, 6)
        g.glass_arch("F", uc + du, -.100, -.030, .0347, .0265, 6)
    for s in (-1, 1):
        c = uc + s * .2465
        g.arch("F", c, -.119, .150, .045, .016, .010, 8)
        g.box("F", c - .065, c + .065, -.121, -.095, .004)
        g.glass_arch("F", c, -.119, .150, .045, .0265, 8)
        # 40 mm square turned 45 degrees (diamond), centered over the side lancet.
        dc = c
        half = .0282842712475
        g.panel("F", [(dc, .285, .016), (dc + half, .305, .016),
                       (dc, .325, .016), (dc - half, .305, .016)], zone=1)

    # Flat glass sits just in front of the stone backing and slightly under the iron.
    g.glass_disk("F", uc, .165, .076, .0265, 32)
    for wall in ("R", "L"):
        for center in (-.1705, .1845):
            for du in (-.0535, .0535):
                g.glass_arch(wall, center + du, -.100, .090, .0395, .0265, 6)
            g.glass_disk(wall, center, .215, .040, .0265, 32)


def add_zones_and_uv(mesh, base_face_count, generated_zones):
    """Assign the round-six material zones and the specified 1024 px atlas."""
    zone = mesh.attributes.new(name="zone", type="INT", domain="FACE")
    for i, poly in enumerate(mesh.polygons):
        zone.data[i].value = 3 if i < base_face_count else generated_zones[i - base_face_count]

    uv = mesh.uv_layers.new(name="UVMap")
    scale = 1.0 / 1024.0
    uv_density = 360.0
    minima = Vector((-.403, -.390, -.181))
    swatch_y = {1: 8.0, 0: 328.0, 2: 328.0, 3: 648.0}

    for poly in mesh.polygons:
        n = poly.normal.normalized()
        # Facade projections use the requested aligned wall axis.
        dots = [("F", n.dot(NORMAL["F"])), ("R", n.dot(NORMAL["R"])),
                ("L", n.dot(NORMAL["L"]))]
        wall, top = max(dots, key=lambda item: item[1])
        zval = zone.data[poly.index].value
        facade = top > .5 and zval != 3
        axis = max(range(3), key=lambda k: abs(n[k]))
        for loop_index in poly.loop_indices:
            p = mesh.vertices[mesh.loops[loop_index].vertex_index].co
            if facade:
                if wall == "F":
                    px = 8.0 + (p.x + .403) * 860.0
                    py = 8.0 + (p.z + .181) * 860.0
                else:
                    px = 8.0 + (p.y + .390) * 860.0
                    py = 518.0 + (p.z + .181) * 860.0
            else:
                if axis == 0:
                    a, b = p.y - minima.y, p.z - minima.z
                elif axis == 1:
                    a, b = p.x - minima.x, p.z - minima.z
                else:
                    a, b = p.x - minima.x, p.y - minima.y
                px = 704.0 + a * uv_density
                py = swatch_y[zval] + b * uv_density
            uv.data[loop_index].uv = (px * scale, py * scale)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = os.path.abspath(argv[0] if argv else "_tmp/body.blend")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    g = Geometry()
    g.base_mesh = bpy.data.meshes.new("MobileGrave_BodyMesh")
    build_base(g)
    build_details(g)

    # Combine the retained game shell and all new geometry into one mesh/object.
    mesh = g.base_mesh
    base_v = [tuple(v.co) for v in mesh.vertices]
    base_f = [tuple(p.vertices) for p in mesh.polygons]
    verts = base_v + g.verts
    offset = len(base_v)
    faces = base_f + [tuple(offset + i for i in f) for f in g.faces]
    final = bpy.data.meshes.new("MobileGrave_BodyMesh")
    final.from_pydata(verts, [], faces)
    final.update(calc_edges=True)
    if len(final.polygons) != len(base_f) + len(g.faces):
        raise RuntimeError("mesh face count changed while combining geometry")
    add_zones_and_uv(final, len(base_f), g.zones)
    bpy.data.meshes.remove(mesh)
    body = bpy.data.objects.new("MobileGrave_Body", final)
    bpy.context.scene.collection.objects.link(body)
    body.matrix_world.identity()
    mat = bpy.data.materials.new("MobileGrave_Grey")
    mat.diffuse_color = (.35, .35, .35, 1.0)
    mat.use_nodes = True
    principled = mat.node_tree.nodes.get("Principled BSDF")
    principled.inputs["Base Color"].default_value = (.35, .35, .35, 1.0)
    principled.inputs["Roughness"].default_value = .6
    final.materials.append(mat)
    for poly in final.polygons:
        poly.material_index = 0
    bpy.ops.wm.save_as_mainfile(filepath=out)
    final.calc_loop_triangles()
    print("MobileGrave_Body", len(final.vertices), "vertices", len(final.loop_triangles), "triangles",
          "zones", len(final.attributes.get("zone").data), "saved", out)


if __name__ == "__main__":
    main()
