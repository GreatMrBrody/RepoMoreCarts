using System;
using System.Collections.Generic;
using BetterCarts.Core;
using UnityEngine;

namespace BetterCarts
{
    /// <summary>
    /// Own look of the LONG (yellow flatbed), TALL (petrol container) and BIG BOII (<see cref="ApplyBigBoii"/>) C.A.R.T.: panels of the game's atlas repainted at runtime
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
            int pixels = 0;
            var painted = Paint(atlas, name, rgba => pixels = CartPaint.Recolor(rgba, paint));

            var material = Clone(game, "Cart " + name, painted);
            // PhysGrabCart tints the emission of the "Cart Mesh" material by the cart's state; the parts are not lit.
            var trimMaterial = Clone(material, "Cart " + name + " Trim", painted);
            trimMaterial.SetColor("_EmissionColor", Color.black);
            string labelInfo = label.Attach(body.transform, material);

            AddTrim(body, renderer, mesh, trimMaterial);
            renderer.sharedMaterial = material;
            return $"Look: {pixels} panel pixels painted, trim {mesh.vertexCount} vertices, {labelInfo}";
        }

        /// <summary>
        /// BIG BOII: champagne gold padding with dark seams, three gold dollar signs on both sides (<see cref="CartDollars"/>). The body keeps its shiny material; its cushion triangles become
        /// a second submesh with a matt material, because the shine makes the gold a dirty orange. PhysGrabCart only uses the first material.
        /// </summary>
        public static string ApplyBigBoii(MeshFilter body)
        {
            var renderer = body.GetComponent<MeshRenderer>();
            var shiny = renderer.sharedMaterial;
            var atlas = shiny.GetTexture("_MainTex");
            if (atlas == null)
                throw new InvalidOperationException("the body material has no _MainTex");
            var signs = new Mesh[DollarGlow.Limits.Length];
            for (int i = 0; i < signs.Length; i++)
                signs[i] = CartMeshData.Load($"BigBoiiDollar{i + 1}.bcmesh", $"BigBoii Dollar {i + 1}");
            var painted = Paint(atlas, "BigBoii", BigBoiiPaint.Paint);

            var padding = Clone(shiny, "Cart BigBoii Padding", painted);
            SetSurface(padding, 0f, 0.35f);
            padding.SetFloat("_BumpScale", 0.4f);      // the game's stains and seams are in the normal map too
            var trimMaterial = Clone(shiny, "Cart BigBoii Trim", painted);
            SetSurface(trimMaterial, 0.4f, 0.58f);
            trimMaterial.SetTexture("_EmissionMap", null);      // the whole sign glows, not the lamps of the game's atlas
            trimMaterial.EnableKeyword("_EMISSION");

            int cushions = SplitCushions(body.sharedMesh);
            renderer.sharedMaterials = new[] { shiny, padding };
            for (int i = 0; i < signs.Length; i++)
                AddTrim(body, renderer, signs[i], trimMaterial, CartDollars.SignName + (i + 1));
            body.gameObject.AddComponent<CartDollars>();
            return $"Look: {cushions} padding triangles, {signs.Length} dollar signs lit at {string.Join(" / ", DollarGlow.Limits)}";
        }

        private static void SetSurface(Material material, float metallic, float smoothness)
        {
            material.SetFloat("_Metallic", metallic);
            material.SetFloat("_Glossiness", smoothness);
            material.SetColor("_EmissionColor", Color.black);
        }

        /// <summary>Moves the triangles that show the cushions into submesh 1.</summary>
        private static int SplitCushions(Mesh mesh)
        {
            var triangles = mesh.GetTriangles(0);
            var uv = mesh.uv;
            var rest = new List<int>(triangles.Length);
            var cushions = new List<int>();
            for (int i = 0; i < triangles.Length; i += 3)
            {
                bool inside = true;
                for (int k = 0; k < 3; k++)
                {
                    var p = uv[triangles[i + k]];
                    inside &= BigBoiiPaint.IsCushion(p.x * CartPaint.AtlasSize, (1f - p.y) * CartPaint.AtlasSize);
                }
                var target = inside ? cushions : rest;
                for (int k = 0; k < 3; k++)
                    target.Add(triangles[i + k]);
            }
            if (cushions.Count == 0)
                throw new InvalidOperationException("the body mesh has no cushion triangles");
            mesh.subMeshCount = 2;
            mesh.SetTriangles(rest, 0);
            mesh.SetTriangles(cushions, 1);
            return cushions.Count / 3;
        }

        private static void AddTrim(MeshFilter body, MeshRenderer renderer, Mesh mesh, Material material, string name = "BetterCarts Trim")
        {
            var trim = new GameObject(name) { layer = body.gameObject.layer };
            trim.transform.SetParent(body.transform, false);
            trim.AddComponent<MeshFilter>().sharedMesh = mesh;
            var trimRenderer = trim.AddComponent<MeshRenderer>();
            trimRenderer.sharedMaterial = material;
            trimRenderer.shadowCastingMode = renderer.shadowCastingMode;
            trimRenderer.receiveShadows = renderer.receiveShadows;
        }

        private static Material Clone(Material source, string name, Texture albedo)
        {
            var material = new Material(source) { name = name };
            material.hideFlags |= HideFlags.DontUnloadUnusedAsset;
            material.SetTexture("_MainTex", albedo);
            return material;
        }

        private static Texture2D Paint(Texture source, string name, Action<byte[]> paint)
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
            paint(rgba);
            for (int i = 0; i < pixels.Length; i++)
                pixels[i] = new Color32(rgba[i * 4], rgba[i * 4 + 1], rgba[i * 4 + 2], pixels[i].a);
            return AtlasPixels.MakeTexture($"{source.name} (BetterCarts {name})", atlas.Width, atlas.Height, pixels, source);
        }
    }
}
