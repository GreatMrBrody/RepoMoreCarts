"""Make the cart longer by cutting it across and moving the front part forward (only faces crossing the cut stretch;
corners, front and the back panel keep their shape).

usage: blender --background <cart.blend> --python lengthen_cart.py -- <cut y> <extra length m> <out .blend>

Blender y = -Unity z: the front of the cart is at negative y. Vertices with y < cut (in front of the cut) of the body
("Item Cart Medium/Cart Mesh") and the cables ("…/GameObject (1)") move by -extra along y. Pick the cut in a range without
vertices (see the gaps of both meshes), so no detail is split. Objects at the back (screen, handle) and the gas can stay."""
import bpy, sys

argv = sys.argv[sys.argv.index("--") + 1:]
cut, extra, out_path = float(argv[0]), float(argv[1]), argv[2]
NAMES = ["Item Cart Medium/Cart Mesh", "Item Cart Medium/Cart Mesh/GameObject (1)"]

if bpy.context.object and bpy.context.object.mode != "OBJECT":
    bpy.ops.object.mode_set(mode="OBJECT")
for name in NAMES:
    ob = bpy.data.objects[name]
    me = ob.data
    if any(abs(c) > 1e-6 for c in ob.matrix_world.translation) or ob.matrix_world.to_3x3() != ob.matrix_world.to_3x3().Identity(3):
        raise SystemExit(f"{name}: object transform is not identity, apply it first")
    near = [v.co.y for v in me.vertices if abs(v.co.y - cut) < 0.02]
    if near:
        raise SystemExit(f"{name}: {len(near)} vertices within 2 cm of the cut y={cut}")
    lo0, hi0 = min(v.co.y for v in me.vertices), max(v.co.y for v in me.vertices)
    moved = 0
    for v in me.vertices:
        if v.co.y < cut:
            v.co.y -= extra
            moved += 1
    me.update()
    lo1 = min(v.co.y for v in me.vertices)
    print(f"{name}: moved {moved}/{len(me.vertices)} vertices; length {hi0 - lo0:.3f} -> {hi0 - lo1:.3f} m")
bpy.ops.wm.save_as_mainfile(filepath=out_path, copy=True)
print("saved", out_path)
