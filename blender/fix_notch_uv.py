"""Side faces of the front/back notches (the V cut in the raised rim) must all show metal.

symmetrize_rim.py / fix_extruded_uv.py pick cushion ("inner") or metal ("outer") by whether a wall faces the cart centre;
the notch sides face sideways, so the choice flipped between left and right. This gives every notch side face that has
cushion UVs the UVs of its mirrored twin when that one has metal UVs (mirrored per vertex).

usage: blender --background <cart.blend> --python fix_notch_uv.py -- <object name> <out .blend|->"""
import bpy, bmesh, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
obj_name, out_path = argv
INNER = (0.080, 0.396, 0.497, 0.496)      # cushion region used for inner walls
OUTER = (0.755, 0.318, 0.965, 0.388)      # metal region used for outer walls

ob = bpy.data.objects[obj_name]
if bpy.context.object and bpy.context.object.mode != "OBJECT":
    bpy.ops.object.mode_set(mode="OBJECT")
bm = bmesh.new(); bm.from_mesh(ob.data)
uv = bm.loops.layers.uv.active


def in_region(f, r):
    u0, v0, u1, v1 = r
    return all(u0 - 1e-4 <= l[uv].uv.x <= u1 + 1e-4 and v0 - 1e-4 <= l[uv].uv.y <= v1 + 1e-4 for l in f.loops)


def key(co):
    return tuple(round(c, 3) for c in co)


def mkey(co):
    return key(Vector((-co.x, co.y, co.z)))


# notch sides: side-facing (|normal x| > 0.8) faces near the middle (|x| < 0.15 m) of the raised rim
notch = [f for f in bm.faces if abs(f.normal.x) > 0.8 and abs(f.calc_center_median().x) < 0.15
         and f.calc_center_median().z > 0.3]
by_shape = {frozenset(key(v.co) for v in f.verts): f for f in notch}
fixed = 0
for f in notch:
    if not in_region(f, INNER):
        continue
    twin = by_shape.get(frozenset(mkey(v.co) for v in f.verts))
    if twin is None or not in_region(twin, OUTER):
        print(f"  f{f.index}: no metal twin, skipped")
        continue
    twin_uv = {key(l.vert.co): l[uv].uv.copy() for l in twin.loops}
    for l in f.loops:
        l[uv].uv = twin_uv[mkey(l.vert.co)]
    c = f.calc_center_median()
    print(f"  f{f.index} at unity ({-c.x:+.3f},{c.z:.3f},{-c.y:+.3f}): cushion -> metal (from f{twin.index})")
    fixed += 1
print(f"notch side faces: {len(notch)}, changed to metal: {fixed}")

if out_path != "-":
    bm.to_mesh(ob.data); ob.data.update()
    bpy.ops.wm.save_as_mainfile(filepath=out_path, copy=True)
    print("saved", out_path)
