using System;
using System.IO;
using System.Reflection;
using BetterCarts.Core;
using UnityEngine;

namespace BetterCarts
{
    /// <summary>
    /// Gothic look of the MOBILE GRAVE (user 2026-12-19): own body mesh and textures (tools/goth, blender/mobileGrave.blend),
    /// the game's handle kept on "Cart Mesh" with the game's material, and the lid recoloured by
    /// <see cref="GothLidPalette"/>. Visual only: colliders, value screen and all logic stay the game's.
    /// </summary>
    internal static class MobileGraveGoth
    {
        private const string ResourcePrefix = "BetterCarts.assets.";
        private const string LidTexture = "item valuable box";

        /// <summary>
        /// Swaps the body. Everything is loaded before the cart is touched, so a failure leaves the game's look.
        /// Keywords: _NORMALMAP + _METALLICGLOSSMAP + _EMISSION is a Standard variant the game ships (e.g. "Desert Minecart").
        /// </summary>
        public static string ApplyBody(MeshFilter filter)
        {
            var renderer = filter.GetComponent<MeshRenderer>();
            if (renderer == null || renderer.sharedMaterial == null)
                throw new InvalidOperationException("'Cart Mesh' has no MeshRenderer with a material");
            var gameMaterial = renderer.sharedMaterial;
            var bodyMesh = CartMeshData.Load("MobileGraveBody.bcmesh", "Mobile Grave Body");
            var handleMesh = CartMeshData.Load("MobileGraveHandle.bcmesh", "Mobile Grave Handle");
            var material = BodyMaterial(gameMaterial);

            // PhysGrabCart tints the emission of the "Cart Mesh" material by the cart's state (green / orange / red), which would
            // recolour the windows. So "Cart Mesh" keeps the game's material and only the handle; the body is its own object.
            var body = new GameObject("Mobile Grave Body") { layer = filter.gameObject.layer };
            body.transform.SetParent(filter.transform, false);
            body.AddComponent<MeshFilter>().sharedMesh = bodyMesh;
            var bodyRenderer = body.AddComponent<MeshRenderer>();
            bodyRenderer.sharedMaterial = material;
            bodyRenderer.shadowCastingMode = renderer.shadowCastingMode;
            bodyRenderer.receiveShadows = renderer.receiveShadows;
            filter.sharedMesh = handleMesh;
            return $"Gothic body: {bodyMesh.vertexCount} vertices, bounds {bodyMesh.bounds.min:F3}..{bodyMesh.bounds.max:F3}, " +
                   $"handle {handleMesh.vertexCount} vertices, shader {material.shader.name} [{string.Join(" ", material.shaderKeywords)}]";
        }

        private static Material BodyMaterial(Material game)
        {
            var albedo = LoadTexture("goth_body_albedo.png", false);
            var normal = LoadTexture("goth_body_normal.png", true);
            var mask = LoadTexture("goth_body_mask.png", true);
            var emission = LoadTexture("goth_body_emission.png", false);

            var m = new Material(game) { name = "Cart Mobile Grave" };
            m.hideFlags |= HideFlags.DontUnloadUnusedAsset;
            m.SetTexture("_MainTex", albedo);
            m.SetTextureScale("_MainTex", Vector2.one);
            m.SetTextureOffset("_MainTex", Vector2.zero);
            m.SetColor("_Color", Color.white);
            m.SetTexture("_BumpMap", normal);
            m.SetFloat("_BumpScale", 1f);
            m.SetTexture("_MetallicGlossMap", mask);      // R metallic, A smoothness
            m.SetFloat("_GlossMapScale", 1f);
            m.SetFloat("_SmoothnessTextureChannel", 0f);
            m.SetTexture("_EmissionMap", emission);
            m.SetColor("_EmissionColor", Color.white);    // the game's cart has green here
            m.EnableKeyword("_NORMALMAP");
            m.EnableKeyword("_METALLICGLOSSMAP");
            m.EnableKeyword("_EMISSION");
            m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
            return m;
        }

        /// <summary>Recolours the renderers under the box copy that use the Hauler box's texture.</summary>
        public static string PaintLid(Transform box)
        {
            Texture source = null, painted = null;
            int renderers = 0;
            var counts = default(GothLidPalette.Result);
            foreach (var renderer in box.GetComponentsInChildren<MeshRenderer>(true))
            {
                var game = renderer.sharedMaterial;
                if (game == null || !game.HasProperty("_MainTex"))
                    continue;
                var texture = game.GetTexture("_MainTex");
                if (texture == null || !texture.name.StartsWith(LidTexture, StringComparison.OrdinalIgnoreCase))
                    continue;
                if (painted == null)
                {
                    source = texture;
                    painted = Recolor(texture, out counts);
                }
                if (texture != source)
                    continue;
                var m = new Material(game) { name = "Mobile Grave Lid" };
                m.hideFlags |= HideFlags.DontUnloadUnusedAsset;
                m.SetTexture("_MainTex", painted);
                renderer.sharedMaterial = m;
                renderers++;
            }
            if (renderers == 0)
                throw new InvalidOperationException($"no renderer with a '{LidTexture}' texture");
            return $"Gothic lid: {renderers} renderers, '{source.name}' {source.width}×{source.height}: iron {counts.Iron} px, " +
                   $"panels {counts.Panels} px, stripes {counts.Stripes} px";
        }

        private static Texture2D Recolor(Texture texture, out GothLidPalette.Result counts)
        {
            var atlas = AtlasPixels.Read(texture);
            var rgba = new byte[atlas.Pixels.Length * 4];
            for (int i = 0; i < atlas.Pixels.Length; i++)
            {
                var c = atlas.Pixels[i];
                rgba[i * 4] = c.r;
                rgba[i * 4 + 1] = c.g;
                rgba[i * 4 + 2] = c.b;
                rgba[i * 4 + 3] = c.a;
            }
            counts = GothLidPalette.Recolor(rgba);
            var pixels = new Color32[atlas.Pixels.Length];
            for (int i = 0; i < pixels.Length; i++)
                pixels[i] = new Color32(rgba[i * 4], rgba[i * 4 + 1], rgba[i * 4 + 2], rgba[i * 4 + 3]);
            return AtlasPixels.MakeTexture(texture.name + " (BetterCarts goth)", atlas.Width, atlas.Height, pixels, texture);
        }

        private static Texture2D LoadTexture(string fileName, bool linear)
        {
            using (var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream(ResourcePrefix + fileName))
            {
                if (stream == null)
                    throw new FileNotFoundException("Embedded resource not found: " + ResourcePrefix + fileName);
                using (var memory = new MemoryStream())
                {
                    stream.CopyTo(memory);
                    var tex = new Texture2D(2, 2, TextureFormat.RGBA32, true, linear)
                    {
                        name = "Mobile Grave " + fileName,
                        hideFlags = HideFlags.HideAndDontSave,
                        wrapMode = TextureWrapMode.Clamp,
                        filterMode = FilterMode.Trilinear,
                        anisoLevel = 4,
                    };
                    if (!tex.LoadImage(memory.ToArray(), true))
                        throw new InvalidDataException(fileName + ": not a PNG");
                    return tex;
                }
            }
        }
    }
}
