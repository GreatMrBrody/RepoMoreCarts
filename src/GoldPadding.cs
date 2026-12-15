using UnityEngine;

namespace BetterCarts
{
    /// <summary>
    /// Gold padding for the BIG BOII: a copy of the game's cart albedo texture (_MainTex of the C.A.R.T. body,
    /// "Cart Medium New Again_Cart Base.003_BaseColor", 1024×1024) where the white cushions inside the cart are recoloured
    /// gold. Nothing of the game is shipped: the texture is copied at runtime (<see cref="AtlasPixels"/>) and the copy is
    /// used only by the shiny material.
    ///
    /// Recolour: in the cushion rectangles of the UV atlas, gold × (luminance / 0.78)^1.1, so the shading, stains and the
    /// dark seams between the cushions stay. Prototype and preview: the same formula in Python (Pillow).
    /// </summary>
    internal static class GoldPadding
    {
        /// <summary>Cushion areas of the atlas in pixels of the 1024×1024 texture, origin top left (x0, y0, x1, y1).</summary>
        private static readonly RectInt[] CushionRects =
        {
            new RectInt(378, 402, 520 - 378, 514 - 402),   // single cushion top right
            new RectInt(70, 512, 520 - 70, 764 - 512),     // 3 × 2 cushions
        };

        private const float AtlasSize = 1024f;
        private static readonly Vector3 Gold = new Vector3(0.88f, 0.64f, 0.25f);   // sRGB albedo (a slightly dark gold)
        private const float WhiteLuminance = 0.78f;
        private const float Gamma = 1.1f;

        private static Texture2D _cached;
        private static Texture _cachedSource;

        /// <summary>Returns the gold copy of <paramref name="source"/> (made once and cached).</summary>
        public static Texture2D Make(Texture source)
        {
            if (_cached != null && _cachedSource == source)
                return _cached;

            var atlas = AtlasPixels.Read(source);
            int w = atlas.Width, h = atlas.Height;
            var pixels = (Color32[])atlas.Pixels.Clone();
            int changed = 0;
            foreach (var r in CushionRects)
            {
                // atlas pixels (top-left origin) -> texture rows (bottom-left origin), scaled to the real size
                int x0 = Mathf.RoundToInt(r.xMin / AtlasSize * w), x1 = Mathf.RoundToInt(r.xMax / AtlasSize * w);
                int y0 = Mathf.RoundToInt((AtlasSize - r.yMax) / AtlasSize * h), y1 = Mathf.RoundToInt((AtlasSize - r.yMin) / AtlasSize * h);
                for (int y = Mathf.Max(0, y0); y < Mathf.Min(h, y1); y++)
                for (int x = Mathf.Max(0, x0); x < Mathf.Min(w, x1); x++)
                {
                    int i = y * w + x;
                    var c = pixels[i];
                    float lum = (0.299f * c.r + 0.587f * c.g + 0.114f * c.b) / 255f;
                    float k = Mathf.Pow(Mathf.Clamp(lum / WhiteLuminance, 0f, 1.25f), Gamma);
                    pixels[i] = new Color32(AtlasPixels.ToByte(Gold.x * k), AtlasPixels.ToByte(Gold.y * k),
                        AtlasPixels.ToByte(Gold.z * k), c.a);
                    changed++;
                }
            }

            _cached = AtlasPixels.MakeTexture(source.name + " (BetterCarts gold padding)", w, h, pixels, source);
            _cachedSource = source;
            Plugin.Log.LogInfo($"[GoldPadding] '{source.name}' {w}×{h}: {changed} cushion pixels recoloured gold");
            return _cached;
        }
    }
}
