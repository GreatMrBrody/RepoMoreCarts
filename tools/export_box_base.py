"""Exports the Hauler box body mesh for the MOBILE GRAVE, with its side "ears" folded into the side walls.

usage: python export_box_base.py <REPO_Data/resources.assets> <out .bcmesh>

The mesh "Item Valuable Box Base" (Hauler valuable box) is +-0.263 m wide at the top (the lid frame) but has two side
protrusions out to +-0.347 m (y -0.06..0.02, z -0.07..0.169). The MOBILE GRAVE stretches the box so its lid fills the
cart's opening; the protrusions would then stick out through the cart walls. Every vertex with |x| > 0.263 is moved to
|x| = 0.263, which flattens the protrusions onto the side wall (no holes, UVs kept).

Output: BCM1 (see blender/export_cart_mesh.py), in the mesh's own local space, loaded by src/CartMeshData.cs.
UnityPy's OBJ export negates x of positions and normals and reverses the triangle winding; both are undone here.
"""
import struct
import sys

import numpy as np
import UnityPy

MESH_NAME = "Item Valuable Box Base"
HALF_WIDTH = 0.263


def main():
    assets, out = sys.argv[1:3]
    env = UnityPy.load(assets)
    mesh = None
    for obj in env.objects:
        if obj.type.name == "Mesh":
            try:
                if obj.peek_name() == MESH_NAME:
                    mesh = obj.read()
                    break
            except Exception:
                continue
    if mesh is None:
        raise SystemExit(f"mesh {MESH_NAME!r} not found in {assets}")

    v, vn, vt, tris = [], [], [], []
    for line in mesh.export().splitlines():
        p = line.split()
        if not p:
            continue
        if p[0] == "v":
            v.append([-float(p[1]), float(p[2]), float(p[3])])
        elif p[0] == "vn":
            vn.append([-float(p[1]), float(p[2]), float(p[3])])
        elif p[0] == "vt":
            vt.append([float(p[1]), float(p[2])])
        elif p[0] == "f":
            idx = [int(c.split("/")[0]) - 1 for c in p[1:4]]
            tris.append(idx[::-1])
    v, vn, vt = np.array(v, np.float32), np.array(vn, np.float32), np.array(vt, np.float32)
    if not (len(v) == len(vn) == len(vt)):
        raise SystemExit(f"unexpected export: {len(v)} positions, {len(vn)} normals, {len(vt)} uvs")
    moved = int(np.count_nonzero(np.abs(v[:, 0]) > HALF_WIDTH))
    v[:, 0] = np.clip(v[:, 0], -HALF_WIDTH, HALF_WIDTH)
    idx = np.array(tris, np.int32).ravel()
    with open(out, "wb") as f:
        f.write(b"BCM1" + struct.pack("<ii", len(v), len(idx)))
        f.write(v.tobytes() + vn.tobytes() + vt.tobytes() + idx.tobytes())
    print(f"{out}: {len(v)} vertices ({moved} moved in to |x| = {HALF_WIDTH}), {len(idx) // 3} triangles, "
          f"bounds {v.min(0).round(3)}..{v.max(0).round(3)}")


main()
