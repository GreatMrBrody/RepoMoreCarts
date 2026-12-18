"""Builds the MOBILE GRAVE decorations into assets/: textures (PNG) and meshes (BCM1, cart root space).

usage: python build_grave_decor.py <blender.exe> <CartSmall.blend> <work dir>

1. tools/make_decor_textures.py  -> assets/grave_decor_atlas.png, assets/grave_cobweb.png
2. tools/make_grave_decor.py     -> <work dir>/grave_decor.blend (decor added to the cart scene, for previews)
3. blender/export_cart_mesh.py   -> assets/GraveDecor_*.bcmesh, with an identity "part" matrix, so the meshes are in the
                                    cart root's Unity space (they are children of the root at identity).
4. prints GraveDecor_LightAnchor in Unity space: copy it to MobileGraveDecor.LightAnchor when it changes.

CartSmall.blend: GameAssets/tools extract.py + build_blend.py on the prefab "Item Cart Small" (not shipped).
Decor scripts by Codex (2026-12-18), see NOTES.md.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
ASSETS = os.path.join(REPO, "assets")
OBJECTS = ["GraveDecor_Headstone", "GraveDecor_Candles", "GraveDecor_Flames", "GraveDecor_Cobweb"]
IDENTITY = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]

ANCHOR_SCRIPT = """
import bpy
o = bpy.data.objects["GraveDecor_LightAnchor"]
x, y, z = o.matrix_world.translation
print(f"ANCHOR_UNITY {-x:.4f} {z:.4f} {-y:.4f}")
"""


def run(cmd):
    print(">", " ".join(cmd))
    out = subprocess.run(cmd, capture_output=True, text=True)
    if out.returncode != 0 or "Traceback" in out.stdout + out.stderr:
        print(out.stdout[-3000:], out.stderr[-3000:])
        raise SystemExit(f"failed: {cmd[0]}")
    return out.stdout


def main():
    blender, cart_blend, work = (os.path.abspath(a) for a in sys.argv[1:4])
    os.makedirs(work, exist_ok=True)
    run([sys.executable, "-I", os.path.join(HERE, "make_decor_textures.py"), ASSETS])
    decor_blend = os.path.join(work, "grave_decor.blend")
    out = run([blender, "--background", cart_blend, "--python", os.path.join(HERE, "make_grave_decor.py"), "--",
               ASSETS, decor_blend])
    print("\n".join(l for l in out.splitlines() if "triangles" in l))

    scene = os.path.join(work, "decor_scene.json")
    with open(scene, "w") as f:
        json.dump({"parts": [{"path": "/" + name, "matrix": IDENTITY} for name in OBJECTS]}, f)
    exporter = os.path.join(REPO, "blender", "export_cart_mesh.py")
    for name in OBJECTS:
        out = run([blender, "--background", decor_blend, "--python", exporter, "--", name, scene, "/" + name,
                   os.path.join(ASSETS, name + ".bcmesh")])
        print("\n".join(l for l in out.splitlines() if l.startswith("exported")))

    anchor = os.path.join(work, "anchor.py")
    with open(anchor, "w") as f:
        f.write(ANCHOR_SCRIPT)
    out = run([blender, "--background", decor_blend, "--python", anchor])
    print("\n".join(l for l in out.splitlines() if l.startswith("ANCHOR_UNITY")))


main()
