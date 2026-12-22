using System;
using BetterCarts.Core;
using UnityEngine;

namespace BetterCarts
{
    /// <summary>
    /// Own look of the LONG (yellow flatbed) and TALL (petrol container) C.A.R.T.: panels of the game's atlas repainted at runtime
    /// (<see cref="CartPaint"/>), extra parts (blender/trim/build_trim.py) and the name on the front (<see cref="FrontLabel"/>).
    /// Visual only: the parts have no collider and the body mesh, which the colliders are measured from, stays as it is.
    /// </summary>
    internal static class CartDressing
    {
        /// <summary>Everything is loaded before the cart is touched, so a failure leaves the game's look.</summary>
        public static string Apply(MeshFilter body, string name, double[] paint, string trimMesh, FrontLabel label)
        {
            var renderer = body.GetComponent<MeshRenderer>();
            var game = renderer != null ? renderer.sharedMaterial : null;
            var atlas = game != null ? game.GetTexture("_MainTex") : null;
            if (atlas == null)
                throw new InvalidOperationException("'Cart Mesh' has no material with a _MainTex");
            var mesh = CartMeshData.Load(trimMesh, name + " Trim");
            var painted = Paint(atlas, name, paint, out int pixels);

            var material = Clone(game, "Cart " + name, painted);
            // PhysGrabCart tints the emission of the "Cart Mesh" material by the cart's state; the parts are not lit.
            var trimMaterial = Clone(material, "Cart " + name + " Trim", painted);
            trimMaterial.SetColor("_EmissionColor", Color.black);
            string labelInfo = label.Attach(body.transform, material);

            var trim = new GameObject("BetterCarts Trim") { layer = body.gameObject.layer };
            trim.transform.SetParent(body.transform, false);
            trim.AddComponent<MeshFilter>().sharedMesh = mesh;
            var trimRenderer = trim.AddComponent<MeshRenderer>();
            trimRenderer.sharedMaterial = trimMaterial;
            trimRenderer.shadowCastingMode = renderer.shadowCastingMode;
            trimRenderer.receiveShadows = renderer.receiveShadows;
            renderer.sharedMaterial = material;
            return $"Look: {pixels} panel pixels painted, trim {mesh.vertexCount} vertices, {labelInfo}";
        }

        private static Material Clone(Material source, string name, Texture albedo)
        {
            var material = new Material(source) { name = name };
            material.hideFlags |= HideFlags.DontUnloadUnusedAsset;
            material.SetTexture("_MainTex", albedo);
            return material;
        }

        private static Texture2D Paint(Texture source, string name, double[] paint, out int changed)
        {
            var atlas = AtlasPixels.Read(source);
            if (atlas.Width != CartPaint.AtlasSize || atlas.Height != CartPaint.AtlasSize)
                throw new InvalidOperationException($"cart atlas is {atlas.Width}×{atlas.Height}, expected {CartPaint.AtlasSize}");
            var pixels = (Color32[])atlas.Pixels.Clone();
            var rgba = new byte[pixels.Length * 4];
            for (int i = 0; i < pixels.Length; i++)
            {
                rgba[i * 4] = pixels[i].r;
                rgba[i * 4 + 1] = pixels[i].g;
                rgba[i * 4 + 2] = pixels[i].b;
            }
            changed = CartPaint.Recolor(rgba, paint);
            for (int i = 0; i < pixels.Length; i++)
                pixels[i] = new Color32(rgba[i * 4], rgba[i * 4 + 1], rgba[i * 4 + 2], pixels[i].a);
            return AtlasPixels.MakeTexture($"{source.name} (BetterCarts {name})", atlas.Width, atlas.Height, pixels, source);
        }
    }
}
