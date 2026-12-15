"""Raise the hand-made rim of a cart body: every vertex above <z min> that is not a vertex of the game's own mesh moves up
by <dz> (the rim ring and the bevel edge below it), so the walls get taller and the rim keeps its shape. UVs are untouched.

usage: blender --background <cart.blend> --python raise_rim.py -- <dz m> <z min> <reference .blend with the game mesh> <out .blend>

The reference (e.g. a .blend with the unmodified game cart) gives the game's vertices to keep in place (top of the back panel, z 0.561)."""
import bpy, sys

argv = sys.argv[sys.argv.index("--") + 1:]
dz, zmin, ref_path, out_path = float(argv[0]), float(argv[1]), argv[2], argv[3]
BODY = "Item Cart Medium/Cart Mesh"

if bpy.context.object and bpy.context.object.mode != "OBJECT":
    bpy.ops.object.mode_set(mode="OBJECT")
ob = bpy.data.objects[BODY]
existing = set(bpy.data.objects.keys())
with bpy.data.libraries.load(ref_path, link=False) as (src, dst):
    dst.objects = [BODY]
ref = dst.objects[0]
game = {tuple(round(c, 4) for c in v.co) for v in ref.data.vertices if v.co.z > zmin}
ref_mesh = ref.data
bpy.data.objects.remove(ref)
bpy.data.meshes.remove(ref_mesh)

me = ob.data
top0 = max(v.co.z for v in me.vertices)
moved = kept = 0
for v in me.vertices:
    if v.co.z <= zmin:
        continue
    if tuple(round(c, 4) for c in v.co) in game:
        kept += 1
        continue
    v.co.z += dz
    moved += 1
me.update()
print(f"moved {moved} vertices up by {dz:.3f} m, kept {kept} game vertices; top {top0:.3f} -> {max(v.co.z for v in me.vertices):.3f} m")
bpy.ops.wm.save_as_mainfile(filepath=out_path, copy=True)
print("saved", out_path)
