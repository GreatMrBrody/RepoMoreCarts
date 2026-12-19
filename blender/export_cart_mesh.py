"""Export one mesh object of a cart .blend (imported from the game with a separate Unity-to-Blender script, not included) back into the game's local mesh space.

usage:
  blender --background <cart.blend> --python export_cart_mesh.py -- <object name> <scene.json> <part path> <out .bcmesh> [--pocket-handle]

  object name  e.g. "Item Cart Medium/Cart Mesh"
  scene.json   the scene description the .blend was imported from (holds the part's Unity world matrix)
  --pocket-handle  only the handle triangles of the Pocket C.A.R.T. body (the MOBILE GRAVE keeps the game's handle)
  part path    the part's "path" in scene.json, e.g. "/Item Cart Medium/Cart Mesh"

The .blend holds the part in Blender world space: blender = C * W * local, where W is the part's Unity matrix
(prefab root space) and C the Unity->Blender axis change. This script inverts that, flips the triangle winding
back (C mirrors), and splits vertices per (position, normal, UV) as Unity needs.

Format "BCM1" (little endian):
  4 bytes  magic "BCM1"
  int32    vertex count V
  int32    index count I
  V * 3 float  positions   (Unity local space of the part's GameObject)
  V * 3 float  normals
  V * 2 float  uv0
  I * int32    triangle indices (one submesh)
"""
import bpy, bmesh, json, struct, sys
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
handle_only = "--pocket-handle" in argv
obj_name, scene_json, part_path, out_path = [a for a in argv if a != "--pocket-handle"]


def is_handle(points):
    """Same rule as tools/goth/build_goth.py, which leaves these faces out of the new body (Blender axes)."""
    return all(p.z > 0.345 and p.y > 0.38 and abs(p.x + 0.02) < 0.27 for p in points)



parts = [p for p in json.load(open(scene_json))["parts"] if p["path"] == part_path]
if len(parts) != 1:
    raise SystemExit(f"part {part_path!r} found {len(parts)} times in {scene_json}")
W = Matrix(parts[0]["matrix"])
C = Matrix(((-1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
to_local = (C @ W).inverted()
# normals: blender_n ~ (C3 @ W3^-T) local_n  =>  local_n ~ (C3 @ W3^-T)^-1 blender_n = W3^T @ C3^-1 blender_n
n_to_local = W.to_3x3().transposed() @ C.to_3x3().inverted()

ob = bpy.data.objects[obj_name]
if bpy.context.object and bpy.context.object.mode != "OBJECT":
    bpy.ops.object.mode_set(mode="OBJECT")
depsgraph = bpy.context.evaluated_depsgraph_get()
me = ob.evaluated_get(depsgraph).to_mesh()          # modifiers applied
me.transform(ob.matrix_world)                       # object transform, in case the object was moved
uv_layer = me.uv_layers.active
if uv_layer is None:
    raise SystemExit("mesh has no UV map")
me.calc_loop_triangles()
corner_normals = [Vector(cn.vector) for cn in me.corner_normals]

verts, normals, uvs, index_of, indices = [], [], [], {}, []
for tri in me.loop_triangles:
    if handle_only and not is_handle([me.vertices[i].co for i in me.polygons[tri.polygon_index].vertices]):
        continue
    corner = []
    for li in tri.loops:
        vi = me.loops[li].vertex_index
        p = to_local @ me.vertices[vi].co
        n = (n_to_local @ corner_normals[li]).normalized()
        uv = uv_layer.data[li].uv
        key = (vi, round(n.x, 4), round(n.y, 4), round(n.z, 4), round(uv.x, 5), round(uv.y, 5))
        idx = index_of.get(key)
        if idx is None:
            idx = index_of[key] = len(verts)
            verts.append(p); normals.append(n); uvs.append((uv.x, uv.y))
        corner.append(idx)
    a, b, c = corner
    indices += [a, c, b]                              # winding back (C is a mirror)

with open(out_path, "wb") as f:
    f.write(b"BCM1")
    f.write(struct.pack("<ii", len(verts), len(indices)))
    for v in verts: f.write(struct.pack("<3f", v.x, v.y, v.z))
    for n in normals: f.write(struct.pack("<3f", n.x, n.y, n.z))
    for u in uvs: f.write(struct.pack("<2f", *u))
    f.write(struct.pack(f"<{len(indices)}i", *indices))

lo = [min(v[i] for v in verts) for i in range(3)]
hi = [max(v[i] for v in verts) for i in range(3)]
print(f"exported {obj_name}: {len(verts)} vertices, {len(indices)//3} triangles, local bounds "
      f"{[round(x, 3) for x in lo]}..{[round(x, 3) for x in hi]} -> {out_path}")
