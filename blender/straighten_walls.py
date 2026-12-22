"""Straightens the raised side walls of the TALL and BIG BOII C.A.R.T. In the hand-made model their top leaned in towards the handle
(inner edge |x| 0.474 at the front, 0.420 at the back), so the walls were twisted. The back gets the cross-section of the front.
Only vertices of the raised side walls and the back inner corner move; UVs stay.

usage: blender --background <cart .blend> --python straighten_walls.py -- <out .blend>
Blender axes: Z up, front -Y.
"""
import bpy, sys

out = sys.argv[sys.argv.index("--") + 1]
ob = bpy.data.objects["Item Cart Medium/Cart Mesh"]
if ob.mode != "OBJECT":
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="OBJECT")
me = ob.data
top = max(v.co.z for v in me.vertices)
RIM_IN, RIM_OUT, BEND = top - .051, top - .024, top - .077      # heights: inner edge at the front, outer edge, bend of the outer wall
near = lambda a, b, e=.004: abs(a - b) < e


def find(x, z, back):
    """|x|, y of the twisted model's corner vertex."""
    c = [v.co for v in me.vertices if near(abs(v.co.x), x, .0015) and near(v.co.z, z, .0025) and (v.co.y > .7) == back]
    if len(c) != 2:
        raise SystemExit(f"corner |x| {x} z {z:.3f}: {len(c)} vertices, expected 2 (already straightened?)")
    return c[0].y


lines = {"in": (.474, .420, find(.474, RIM_IN, False), find(.420, RIM_OUT, True)),
         "out": (.596, .548, find(.596, RIM_OUT, False), find(.548, RIM_OUT, True)),
         "bend": (.574, .532, find(.574, BEND, False), find(.532, BEND, True))}


def old_x(name, y):
    x0, x1, y0, y1 = lines[name]
    return x0 + (x1 - x0) * min(1, max(0, (y - y0) / (y1 - y0)))


wall_in = lambda z: .482 - .008 * (z - .315) / (RIM_IN - .315)
wall_out = lambda z: .579 - .005 * (z - .369) / (BEND - .369)
moved, most = 0, 0
for v in me.vertices:
    c = v.co
    x, y, z, s = abs(c.x), c.y, c.z, 1 if c.x > 0 else -1
    if z < .32 or x < .415 or not lines["in"][2] - .001 <= y <= lines["out"][3] + .001:
        continue
    xi, xo, xb = old_x("in", y), old_x("out", y), old_x("bend", y)
    if near(x, .420, .0015) and near(z, RIM_OUT):           # back inner corner: also into the plane of the back wall
        new = (.474, .778 + .018 * (RIM_IN - .315) / (top - .040 - .315), RIM_IN)
    elif near(x, xi) and z > RIM_IN - .003:
        new = (.474, y, RIM_IN)
    elif near(x, xo) and near(z, RIM_OUT):
        new = (.596, y, z)
    elif near(x, xb) and near(z, BEND):
        new = (.574, y, z)
    elif z > RIM_IN - .003 and xi < x < xo:                 # cut points on the top of the rim
        t = (x - xi) / (xo - xi)
        new = (.474 + t * .122, y, RIM_IN + t * (RIM_OUT - RIM_IN))
    elif z < RIM_IN and x < .4825:                          # cut points on the inner wall
        new = (wall_in(z), y, z)
    elif .369 <= z < BEND and x > .53:                      # cut points on the outer wall
        new = (wall_out(z), y, z)
    else:
        continue
    d = ((new[0] - x) ** 2 + (new[1] - y) ** 2 + (new[2] - z) ** 2) ** .5
    if d > 1e-5:
        moved += 1; most = max(most, d)
        c.x, c.y, c.z = s * new[0], new[1], new[2]
me.update()
if moved == 0 or abs(max(v.co.z for v in me.vertices) - top) > 1e-6:
    raise SystemExit("nothing moved or the height changed")
print(f"straightened: {moved} vertices moved, at most {most * 1000:.0f} mm")
bpy.ops.wm.save_as_mainfile(filepath=out, copy=True)
