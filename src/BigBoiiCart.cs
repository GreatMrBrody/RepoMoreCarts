using BetterCarts.Core;
using System;
using UnityEngine;

namespace BetterCarts
{
    /// <summary>
    /// BIG BOII C.A.R.T.: the length of the LONG C.A.R.T. and the walls of the TALL C.A.R.T., 10 % higher (meshes
    /// BigBoiiCartBody.bcmesh + BigBoiiCartCables.bcmesh from blender/bigBoiiCart.blend).
    /// Colliders: raised like TALL (<see cref="TallCart.RaiseWalls"/>), then moved / stretched like LONG (<see cref="LongCart.Lengthen"/>).
    ///
    /// Surface: the one the user set in Blender (Principled BSDF of bigBoiiCart.blend, exported by blender/export_material.py
    /// to BigBoiiCartShiny.material). The game material (Standard shader) is cloned and gets _Metallic and _Glossiness
    /// (smoothness); the albedo is a runtime copy of the game's with the white padding recoloured gold (<see cref="GoldPadding"/>).
    /// PhysGrabCart later takes an instance of this material (cartMesh.material) and only changes its emission colour.
    /// "BIG BOII" on the front panel: <see cref="BigBoiiLabel"/>.
    ///
    /// Until 2026-12-04 there were two carts: a plain BIG BOII with the game material and this one as
    /// "SHINY BIG BOII" ("Item Cart BigBoii Shiny"). Saves of the shiny one are converted in <see cref="StartingCartPatches"/>.
    /// </summary>
    internal sealed class BigBoiiCart : CartVariant
    {
        private const string MaterialResource = "BigBoiiCartShiny.material";

        public override string ItemName => CartNames.BigBoii;
        public override string DisplayName => "BIG BOII C.A.R.T.";
        protected override string Description => "Tall, long and polished until it shines: the biggest C.A.R.T. there is.";
        public override string StartMarker => CartNames.BigBoiiMarker;
        public override CartVariantConfig Config => CartConfig.BigBoii;

        protected override bool ShrinkInShop => true;

        protected override void Rebuild(Transform root)
        {
            var info = LongCart.SwapLongMeshes(root, "BigBoiiCartBody.bcmesh", "BigBoiiCartCables.bcmesh", "BigBoii Cart",
                out float extra);
            var raise = TallCart.RaiseWalls(root);
            Plugin.Log.LogInfo($"{Tag} {info}; {raise}; {LongCart.Lengthen(root, extra)}");

            var body = BodyFilter(root);
            var renderer = body.GetComponent<MeshRenderer>();
            if (renderer == null || renderer.sharedMaterial == null)
                throw new InvalidOperationException("'Cart Mesh' has no MeshRenderer with a material");
            SetBodyMaterial(renderer);
            Plugin.Log.LogInfo($"{Tag} {BigBoiiLabel.Attach(body.transform, renderer.sharedMaterial)}");
        }

        private void SetBodyMaterial(MeshRenderer renderer)
        {
            var values = CartMeshData.LoadMaterialValues(MaterialResource);
            var material = new Material(renderer.sharedMaterial) { name = "Cart BigBoii" };
            material.hideFlags |= HideFlags.DontUnloadUnusedAsset;
            var info = "";
            if (values.TryGetValue("metallic", out float metallic))
            {
                material.SetFloat("_Metallic", metallic);
                info += $" metallic {metallic:F3}";
            }
            if (values.TryGetValue("smoothness", out float smoothness))
            {
                material.SetFloat("_Glossiness", smoothness);
                info += $" smoothness {smoothness:F3}";
            }
            var mainTex = material.GetTexture("_MainTex");
            if (mainTex != null)
            {
                material.SetTexture("_MainTex", GoldPadding.Make(mainTex));
                info += $" gold padding (from '{mainTex.name}')";
            }
            else
                Plugin.Log.LogWarning($"{Tag} material has no _MainTex, padding stays white");
            renderer.sharedMaterial = material;
            Plugin.Log.LogInfo($"{Tag} Material '{material.name}' (shader {material.shader.name}):{info}");
        }
    }
}
