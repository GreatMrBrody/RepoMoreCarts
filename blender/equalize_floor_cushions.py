import bpy
import bmesh
import sys
from collections import Counter


args = sys.argv[sys.argv.index("--") + 1:]
if len(args) != 1:
    raise SystemExit("usage: equalize_floor_cushions.py <output.blend>")
output_path = args[0]

OBJECT_NAME = "Item Cart Medium/Cart Mesh"
FLOOR_Z = -0.1232
TOP_Y = 0.778
BOTTOM_Y = -1.539
HALF_WIDTH = 0.482
ORIGINAL_CART_LENGTH = 1.59
ORIGINAL_CART_CUSHIONS = 3
REFERENCE_SIZE = ORIGINAL_CART_LENGTH / ORIGINAL_CART_CUSHIONS
N = round((TOP_Y - BOTTOM_Y) / REFERENCE_SIZE)
PITCH = (TOP_Y - BOTTOM_Y) / N
# Atlas U ranges in pixels, from the left edge. The final row reuses the
# middle atlas cushion to avoid an adjacent repeat at either end.
ATLAS_CELLS = ((81, 224), (224, 367), (367, 513), (224, 367))
ATLAS_V0 = 623
ATLAS_V1 = 754

obj = bpy.data.objects.get(OBJECT_NAME)
if obj is None or obj.type != "MESH":
    raise SystemExit("cart mesh not found: " + OBJECT_NAME)
if any(abs(obj.matrix_world[i][j] - (1.0 if i == j else 0.0)) > 1e-6
       for i in range(4) for j in range(4)):
    raise SystemExit("transform must be identity")
if N != 4:
    raise SystemExit("expected four cushions from the measured cart length")

mesh = obj.data
if mesh.uv_layers.active is None:
    raise SystemExit("active UV map not found")
original_coords = [v.co.copy() for v in mesh.vertices]
original_face_count = len(mesh.polygons)


def mesh_bounds(coords):
    return tuple((min(co[i] for co in coords), max(co[i] for co in coords))
                 for i in range(3))


def rounded_counter(coords):
    return Counter(tuple(round(float(component), 9) for component in co)
                   for co in coords)


def is_floor_face(face):
    center = face.calc_center_median()
    return (
        face.normal.z > 0.99
        and abs(center.z - FLOOR_Z) < 0.003
        and BOTTOM_Y - 0.01 <= center.y <= TOP_Y + 0.01
        and abs(center.x) <= HALF_WIDTH + 0.003
        and all(abs(v.co.z - FLOOR_Z) < 0.003 for v in face.verts)
        and all(abs(v.co.x) <= HALF_WIDTH + 0.003 for v in face.verts)
        and all(BOTTOM_Y - 0.003 <= v.co.y <= TOP_Y + 0.003 for v in face.verts)
    )


bm = bmesh.new()
bm.from_mesh(mesh)
uv_layer = bm.loops.layers.uv.active
if uv_layer is None:
    bm.free()
    raise SystemExit("active BMesh UV map not found")

floor_before = [face for face in bm.faces if is_floor_face(face)]
if not floor_before:
    bm.free()
    raise SystemExit("measured cart floor was not found")

# A few measured floor boundary edges are shared with the side walls. Split
# only those edges first so the following floor cuts cannot add loops to walls.
floor_face_set = set(floor_before)
shared_boundary_edges = [
    edge for edge in bm.edges
    if any(face in floor_face_set for face in edge.link_faces)
    and any(face not in floor_face_set for face in edge.link_faces)
]
if shared_boundary_edges:
    bmesh.ops.split_edges(bm, edges=shared_boundary_edges, use_verts=True)
print("isolated floor/wall boundary edges=%d" % len(shared_boundary_edges))

floor_vertices = [vert for face in floor_before for vert in face.verts]
actual_top = max(v.co.y for v in floor_vertices)
actual_bottom = min(v.co.y for v in floor_vertices)
actual_left = min(v.co.x for v in floor_vertices)
actual_right = max(v.co.x for v in floor_vertices)
print("floor before: faces=%d, x=(%.6f, %.6f), y=(%.6f, %.6f), z=%.6f" % (
    len(floor_before), actual_left, actual_right, actual_bottom, actual_top,
    sum(v.co.z for v in floor_vertices) / len(floor_vertices)))
print("cushions: N=%d, original=%.6f m, new=%.6f m, nominal length=%.6f m" % (
    N, REFERENCE_SIZE, PITCH, TOP_Y - BOTTOM_Y))

# Cut only the measured floor faces at the three equal row boundaries.
cut_reports = []
for k in range(1, N):
    y_cut = TOP_Y - k * PITCH
    floor_now = [face for face in bm.faces if is_floor_face(face)]
    geom = set()
    for face in floor_now:
        geom.add(face)
        geom.update(face.verts)
        geom.update(face.edges)
    result = bmesh.ops.bisect_plane(
        bm, geom=list(geom), dist=1e-6,
        plane_co=(0.0, y_cut, 0.0), plane_no=(0.0, 1.0, 0.0),
        clear_inner=False, clear_outer=False)
    cut_geom = result.get("geom_cut", [])
    cut_verts = sum(1 for item in cut_geom if isinstance(item, bmesh.types.BMVert))
    cut_edges = sum(1 for item in cut_geom if isinstance(item, bmesh.types.BMEdge))
    cut_faces = sum(1 for item in cut_geom if isinstance(item, bmesh.types.BMFace))
    cut_reports.append((y_cut, cut_verts, cut_edges, cut_faces))
    print("bisect y=%.6f: cut verts=%d edges=%d faces=%d" %
          (y_cut, cut_verts, cut_edges, cut_faces))

bm.normal_update()
floor_after = [face for face in bm.faces if is_floor_face(face)]
if not floor_after:
    bm.free()
    raise SystemExit("floor disappeared after bisect")

# UVs are assigned per face corner, so both faces at a cut share the cushion
# seam while retaining the correct atlas cell on their own side.
row_stats = {j: {"faces": 0, "ymin": float("inf"), "ymax": -float("inf"),
                 "xmin": float("inf"), "xmax": -float("inf"),
                 "umin": float("inf"), "umax": -float("inf"),
                 "vmin": float("inf"), "vmax": -float("inf")}
             for j in range(N)}
uv_errors = []
gold_errors = []
for face in floor_after:
    cy = face.calc_center_median().y
    j = max(0, min(N - 1, int((TOP_Y - cy) / PITCH)))
    c0, c1 = ATLAS_CELLS[j]
    row_stats[j]["faces"] += 1
    for loop in face.loops:
        x = loop.vert.co.x
        y = loop.vert.co.y
        t = (TOP_Y - j * PITCH - y) / PITCH
        t = max(0.0, min(1.0, t))
        u_px = c0 + t * (c1 - c0)
        v_px = ATLAS_V0 + abs(x) / HALF_WIDTH * (ATLAS_V1 - ATLAS_V0)
        loop[uv_layer].uv = (u_px / 1024.0, 1.0 - v_px / 1024.0)
        st = row_stats[j]
        st["ymin"] = min(st["ymin"], y)
        st["ymax"] = max(st["ymax"], y)
        st["xmin"] = min(st["xmin"], x)
        st["xmax"] = max(st["xmax"], x)
        st["umin"] = min(st["umin"], u_px)
        st["umax"] = max(st["umax"], u_px)
        st["vmin"] = min(st["vmin"], v_px)
        st["vmax"] = max(st["vmax"], v_px)
        if not (c0 - 1e-5 <= u_px <= c1 + 1e-5 and
                ATLAS_V0 - 1e-5 <= v_px <= ATLAS_V1 + 1e-5):
            uv_errors.append((face.index, j, x, y, u_px, v_px))
        if not (70 - 1e-5 <= u_px <= 520 + 1e-5 and
                512 - 1e-5 <= v_px <= 764 + 1e-5):
            gold_errors.append((face.index, j, u_px, v_px))

print("floor face UV diagnostics (row, faces, y range, x range, atlas pixel UV range):")
for j in range(N):
    st = row_stats[j]
    print("  row %d cell=%s faces=%d y=(%.6f, %.6f) x=(%.6f, %.6f) "
          "u=(%.3f, %.3f) v=(%.3f, %.3f)" % (
              j, ATLAS_CELLS[j], st["faces"], st["ymin"], st["ymax"],
              st["xmin"], st["xmax"], st["umin"], st["umax"],
              st["vmin"], st["vmax"]))
if uv_errors or gold_errors:
    for error in uv_errors:
        print("UV ERROR face=%d row=%d position=(%.9f, %.9f) uv_px=(%.9f, %.9f)" % error)
    for error in gold_errors:
        print("GOLD UV ERROR face=%d row=%d uv_px=(%.3f, %.3f)" % error)

# The old cart has three cushions over 1.59 m. The selected four-cell pattern
# covers the measured 2.317 m exactly in the requested coordinate system.
assert abs(N * PITCH - (TOP_Y - BOTTOM_Y)) < 1e-9
assert abs((actual_top - TOP_Y)) < 0.001
assert abs((actual_bottom - BOTTOM_Y)) < 0.001
assert abs(actual_left + HALF_WIDTH) < 0.003
assert abs(actual_right - HALF_WIDTH) < 0.003
assert not uv_errors, "floor UVs fall outside their assigned atlas cells"
assert not gold_errors, "BIG BOII floor UVs leave the gold-highlight atlas rectangle"

bm.to_mesh(mesh)
mesh.update()
bm.free()

current_coords = [vert.co.copy() for vert in mesh.vertices]
before_counter = rounded_counter(original_coords)
after_counter = rounded_counter(current_coords)
missing = sum((before_counter - after_counter).values())
before_bounds = mesh_bounds(original_coords)
after_bounds = mesh_bounds(current_coords)
bounds_delta = max(abs(a - b) for old_pair, new_pair in zip(before_bounds, after_bounds)
                   for a, b in zip(old_pair, new_pair))
added_faces = len(mesh.polygons) - original_face_count

print("shape: original vertices preserved=%d/%d; added vertices=%d; bounds delta=%.3g m" % (
    len(original_coords) - missing, len(original_coords),
    len(current_coords) - len(original_coords), bounds_delta))
print("faces: floor before=%d, floor after=%d, total after=%d" % (
    len(floor_before), len(floor_after), len(mesh.polygons)))
print("split faces: total increase=%d" % added_faces)
print("cut summary: %s" % (cut_reports,))
if missing or bounds_delta > 1e-6:
    raise SystemExit("shape check failed")

bpy.ops.wm.save_as_mainfile(filepath=output_path, copy=True)
print("saved", output_path)
