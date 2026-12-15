using System;
using UnityEngine;

namespace BetterCarts
{
    /// <summary>
    /// CPU copy of a game texture (game textures are not readable, so it goes through a RenderTexture), in sRGB like the
    /// PNGs extracted from the game. Rows bottom to top (Unity order).
    /// </summary>
    internal sealed class AtlasPixels
    {
        public readonly Texture Source;
        public readonly int Width, Height;
        public readonly Color32[] Pixels;

        private AtlasPixels(Texture source, int width, int height, Color32[] pixels)
        {
            Source = source;
            Width = width;
            Height = height;
            Pixels = pixels;
        }

        private static AtlasPixels _cached;

        /// <summary>Reads <paramref name="source"/> once; later calls with the same texture return the cached copy.</summary>
        public static AtlasPixels Read(Texture source)
        {
            if (source == null)
                throw new ArgumentNullException(nameof(source));
            if (_cached != null && _cached.Source == source)
                return _cached;

            int w = source.width, h = source.height;
            var rt = RenderTexture.GetTemporary(w, h, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var previous = RenderTexture.active;
            var tex = new Texture2D(w, h, TextureFormat.RGBA32, false, false);
            try
            {
                Graphics.Blit(source, rt);
                RenderTexture.active = rt;
                tex.ReadPixels(new Rect(0, 0, w, h), 0, 0, false);
                _cached = new AtlasPixels(source, w, h, tex.GetPixels32());
                return _cached;
            }
            finally
            {
                RenderTexture.active = previous;
                RenderTexture.ReleaseTemporary(rt);
                UnityEngine.Object.Destroy(tex);
            }
        }

        /// <summary>
        /// Bilinear sample at atlas pixel coordinates of the 1024×1024 atlas with origin top left (as in the extracted PNG),
        /// scaled to the real texture size.
        /// </summary>
        public Vector3 SampleAtlasPx(float x, float y)
        {
            float fx = x / 1024f * Width - 0.5f;
            float fy = (1024f - y) / 1024f * Height - 0.5f;
            int x0 = Mathf.Clamp(Mathf.FloorToInt(fx), 0, Width - 1), y0 = Mathf.Clamp(Mathf.FloorToInt(fy), 0, Height - 1);
            int x1 = Mathf.Min(x0 + 1, Width - 1), y1 = Mathf.Min(y0 + 1, Height - 1);
            float tx = Mathf.Clamp01(fx - x0), ty = Mathf.Clamp01(fy - y0);
            var a = Lerp(At(x0, y0), At(x1, y0), tx);
            var b = Lerp(At(x0, y1), At(x1, y1), tx);
            return Lerp(a, b, ty);
        }

        private Vector3 At(int x, int y)
        {
            var c = Pixels[y * Width + x];
            return new Vector3(c.r, c.g, c.b) / 255f;
        }

        private static Vector3 Lerp(Vector3 a, Vector3 b, float t) => a + (b - a) * t;

        public static byte ToByte(float v) => (byte)Mathf.RoundToInt(Mathf.Clamp01(v) * 255f);

        /// <summary>A texture with mipmaps from sRGB pixels; the CPU copy is freed.</summary>
        public static Texture2D MakeTexture(string name, int w, int h, Color32[] pixels, Texture like)
        {
            var tex = new Texture2D(w, h, TextureFormat.RGBA32, true, false)
            {
                name = name,
                wrapMode = TextureWrapMode.Clamp,
                filterMode = like != null ? like.filterMode : FilterMode.Bilinear,
                anisoLevel = like != null ? like.anisoLevel : 4,
                hideFlags = HideFlags.HideAndDontSave,
            };
            if (like != null)
                tex.wrapMode = like.wrapMode;
            tex.SetPixels32(pixels);
            tex.Apply(true, true);
            return tex;
        }
    }
}
