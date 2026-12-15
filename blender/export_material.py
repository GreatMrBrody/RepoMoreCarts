"""Exports the surface settings of the cart body material (Principled BSDF) for the mod.

usage: blender --background <cart.blend> --python export_material.py -- <object name> <out .material>

The game material of the cart uses Unity's Standard shader: _Metallic = Metallic, _Glossiness (smoothness) = 1 - Roughness
(the imported game values are Metallic 0, Roughness 0.717 = smoothness 0.283). The mod clones the game material and sets
these two values (see src/BigBoiiCart.cs). Output: text lines "metallic <v>" and "smoothness <v>"."""
import bpy, sys

argv = sys.argv[sys.argv.index("--") + 1:]
obj_name, out_path = argv
ob = bpy.data.objects[obj_name]
mat = ob.data.materials[0]
bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
metallic = float(bsdf.inputs["Metallic"].default_value)
smoothness = 1.0 - float(bsdf.inputs["Roughness"].default_value)
for name in ("Metallic", "Roughness"):
    if bsdf.inputs[name].is_linked:
        raise SystemExit(f"{mat.name}: {name} is driven by a node link, only plain values can be exported")
with open(out_path, "w", encoding="ascii", newline="\n") as f:
    f.write(f"metallic {metallic:.4f}\nsmoothness {smoothness:.4f}\n")
print(f"exported material '{mat.name}': metallic {metallic:.4f}, smoothness {smoothness:.4f} -> {out_path}")
