using UnityEngine;

namespace BetterCarts
{
    /// <summary>
    /// Saturated yellow (#FFBA00) for the MOBILE GRAVE: a runtime copy of the Pocket C.A.R.T. albedo
    /// ("PORTABLE CART_Cart Base.001_BaseColor", 512×512) with the grey metal recoloured by luminance, so shading,
    /// scratches and dark parts stay. Same rules as tools/preview_yellow.py (pixels of the 512 px atlas, origin top left):
    /// low saturation ((max − min) / max &lt; 0.25) outside the cushion block x 248..490, y 118..314 →
    /// yellow × clamp(lum / ref, 0, 1.3)^0.9 with ref = 1.25 × median luminance of those pixels; blue panels
    /// (b &gt; r + 0.12) → charcoal lum × 0.35; the rest unchanged.
    /// </summary>
    internal static class YellowPaint
    {
        private static readonly Vector3 Yellow = new Vector3(1.0f, 0.729f, 0.0f);
        private const float SatMax = 0.25f, BlueMargin = 0.12f, Charcoal = 0.35f;
        private const float RefFactor = 1.25f, Gamma = 0.9f, KMax = 1.3f;
        private const float AtlasSize = 512f;
        private static readonly RectInt Cushions = new RectInt(248, 118, 490 - 248, 314 - 118);

        private static Texture2D _cached;
        private static Texture _cachedSource;

        public static Texture2D Make(Texture source)
        {
            if (_cached != null && _cachedSource == source)
                return _cached;

            var atlas = AtlasPixels.Read(source);
            int w = atlas.Width, h = atlas.Height;
            var pixels = (Color32[])atlas.Pixels.Clone();
            var kind = new byte[pixels.Length];     // 0 keep, 1 metal, 2 blue
            var histogram = new int[256];
            int metalCount = 0;

            // cushion rectangle in texture rows (bottom-left origin), scaled to the real size
            int cx0 = Mathf.RoundToInt(Cushions.xMin / AtlasSize * w), cx1 = Mathf.RoundToInt(Cushions.xMax / AtlasSize * w);
            int cy0 = Mathf.RoundToInt((AtlasSize - Cushions.yMax) / AtlasSize * h);
            int cy1 = Mathf.RoundToInt((AtlasSize - Cushions.yMin) / AtlasSize * h);

            for (int y = 0; y < h; y++)
            for (int x = 0; x < w; x++)
            {
                int i = y * w + x;
                var c = pixels[i];
                if (c.b / 255f > c.r / 255f + BlueMargin) { kind[i] = 2; continue; }
                bool cushion = x >= cx0 && x < cx1 && y >= cy0 && y < cy1;
                int mx = Mathf.Max(c.r, Mathf.Max(c.g, c.b)), mn = Mathf.Min(c.r, Mathf.Min(c.g, c.b));
                float sat = mx > 0 ? (mx - mn) / (float)mx : 0f;
                if (cushion || sat >= SatMax)
                    continue;
                kind[i] = 1;
                histogram[Mathf.Clamp(Mathf.RoundToInt(Lum(c) * 255f), 0, 255)]++;
                metalCount++;
            }

            float reference = RefFactor * Median(histogram, metalCount);
            for (int i = 0; i < pixels.Length; i++)
            {
                if (kind[i] == 0)
                    continue;
                var c = pixels[i];
                float lum = Lum(c);
                if (kind[i] == 2)
                {
                    byte g = AtlasPixels.ToByte(lum * Charcoal);
                    pixels[i] = new Color32(g, g, g, c.a);
                    continue;
                }
                float k = Mathf.Pow(Mathf.Clamp(lum / reference, 0f, KMax), Gamma);
                pixels[i] = new Color32(AtlasPixels.ToByte(Yellow.x * k), AtlasPixels.ToByte(Yellow.y * k),
                    AtlasPixels.ToByte(Yellow.z * k), c.a);
            }

            _cached = AtlasPixels.MakeTexture(source.name + " (BetterCarts yellow)", w, h, pixels, source);
            _cachedSource = source;
            Plugin.Log.LogInfo($"[YellowPaint] '{source.name}' {w}×{h}: {metalCount} px yellow, reference luminance {reference:F3}");
            return _cached;
        }

        private static float Lum(Color32 c) => (0.299f * c.r + 0.587f * c.g + 0.114f * c.b) / 255f;

        private static float Median(int[] histogram, int count)
        {
            if (count == 0)
                return 0.2f;
            int half = (count + 1) / 2, sum = 0;
            for (int i = 0; i < histogram.Length; i++)
            {
                sum += histogram[i];
                if (sum >= half)
                    return Mathf.Max(i / 255f, 0.01f);
            }
            return 0.2f;
        }
    }
}
