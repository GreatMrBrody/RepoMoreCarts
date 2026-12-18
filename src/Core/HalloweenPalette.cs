using System;

namespace BetterCarts.Core
{
    /// <summary>
    /// Halloween paint of the MOBILE GRAVE (approved by the user 2026-12-18): recolours the Pocket C.A.R.T. albedo
    /// ("PORTABLE CART_Cart Base.001_BaseColor", 512×512) by luminance, so shading and scratches stay. Same rules and
    /// constants as tools/preview_halloween.py (pixels of the 512 px atlas, origin top left, scaled to the real size):
    /// <list type="bullet">
    /// <item>cushion block x 248..490, y 118..314 → plum #583453 on the stone curve;</item>
    /// <item>blue panels (b &gt; r + 0.12) → pumpkin #E07A1F × clamp(lum / panelRef, 0, 1.3)^0.9,
    /// panelRef = median luminance of the panel pixels;</item>
    /// <item>low saturation ((max − min) / max &lt; 0.25), not cushion, not panel → stone #7E8780 ×
    /// clamp(lum / stoneRef, 0, 1.3)^0.9, stoneRef = 1.2 × median luminance of the stone pixels;</item>
    /// <item>everything else unchanged.</item>
    /// </list>
    /// Colour values are sRGB 0..1 (the project is in Gamma space).
    /// </summary>
    public static class HalloweenPalette
    {
        public static readonly float[] Stone = { 0x7E / 255f, 0x87 / 255f, 0x80 / 255f };    // #7E8780
        public static readonly float[] Pumpkin = { 0xE0 / 255f, 0x7A / 255f, 0x1F / 255f };  // #E07A1F
        public static readonly float[] Plum = { 0x58 / 255f, 0x34 / 255f, 0x53 / 255f };     // #583453
        public const float SatMax = 0.25f;
        public const float BlueMargin = 0.12f;
        public const float StoneRefFactor = 1.2f;
        public const float PanelRefFactor = 1.0f;
        public const float Gamma = 0.9f;
        public const float KMax = 1.3f;
        /// <summary>Unity Standard <c>_Glossiness</c> of the painted material (the game's is 0.283).</summary>
        public const float Glossiness = 0.12f;
        private const float AtlasSize = 512f;
        private const int CushionX0 = 248, CushionY0 = 118, CushionX1 = 490, CushionY1 = 314;
        private const float FallbackRef = 0.2f;

        public readonly struct Result
        {
            public readonly float StoneMedian, StoneRef, PanelRef;
            public readonly int StonePixels, PanelPixels, CushionPixels;

            public Result(float stoneMedian, float stoneRef, float panelRef, int stone, int panel, int cushion)
            {
                StoneMedian = stoneMedian;
                StoneRef = stoneRef;
                PanelRef = panelRef;
                StonePixels = stone;
                PanelPixels = panel;
                CushionPixels = cushion;
            }
        }

        private const byte Keep = 0, StoneKind = 1, PanelKind = 2, CushionKind = 3;

        /// <summary>
        /// Recolours <paramref name="rgba"/> in place (8-bit sRGB RGBA, rows bottom to top as Unity's GetPixels32).
        /// Alpha is kept.
        /// </summary>
        public static Result Recolor(byte[] rgba, int width, int height)
        {
            if (rgba == null)
                throw new ArgumentNullException(nameof(rgba));
            if (width <= 0 || height <= 0 || rgba.Length < width * height * 4)
                throw new ArgumentException("pixel buffer does not match the size");

            int n = width * height;
            var kind = new byte[n];
            var lum = new float[n];
            float cx0 = CushionX0 * width / AtlasSize, cx1 = CushionX1 * width / AtlasSize;
            float cy0 = CushionY0 * height / AtlasSize, cy1 = CushionY1 * height / AtlasSize;
            int stoneCount = 0, panelCount = 0, cushionCount = 0;

            for (int y = 0; y < height; y++)
            {
                int top = height - 1 - y;   // atlas row, origin top left
                bool cushionRow = top >= cy0 && top < cy1;
                for (int x = 0; x < width; x++)
                {
                    int i = y * width + x, p = i * 4;
                    float r = rgba[p] / 255f, g = rgba[p + 1] / 255f, b = rgba[p + 2] / 255f;
                    lum[i] = 0.299f * r + 0.587f * g + 0.114f * b;
                    if (cushionRow && x >= cx0 && x < cx1)
                    {
                        kind[i] = CushionKind;
                        cushionCount++;
                        continue;
                    }
                    if (b > r + BlueMargin)
                    {
                        kind[i] = PanelKind;
                        panelCount++;
                        continue;
                    }
                    float mx = Math.Max(r, Math.Max(g, b)), mn = Math.Min(r, Math.Min(g, b));
                    float sat = (mx - mn) / Math.Max(mx, 1e-4f);
                    if (sat < SatMax)
                    {
                        kind[i] = StoneKind;
                        stoneCount++;
                    }
                }
            }

            float stoneMedian = Median(lum, kind, StoneKind, stoneCount);
            float stoneRef = Math.Max(StoneRefFactor * stoneMedian, 1e-4f);
            float panelRef = Math.Max(PanelRefFactor * Median(lum, kind, PanelKind, panelCount), 1e-4f);

            for (int i = 0; i < n; i++)
            {
                float[] colour;
                float reference;
                switch (kind[i])
                {
                    case StoneKind: colour = Stone; reference = stoneRef; break;
                    case PanelKind: colour = Pumpkin; reference = panelRef; break;
                    case CushionKind: colour = Plum; reference = stoneRef; break;
                    default: continue;
                }
                float k = MathF.Pow(Math.Clamp(lum[i] / reference, 0f, KMax), Gamma);
                int p = i * 4;
                rgba[p] = ToByte(colour[0] * k);
                rgba[p + 1] = ToByte(colour[1] * k);
                rgba[p + 2] = ToByte(colour[2] * k);
            }

            return new Result(stoneMedian, stoneRef, panelRef, stoneCount, panelCount, cushionCount);
        }

        /// <summary>Like numpy's (out * 255 + 0.5).astype(uint8) after clip(0, 1).</summary>
        private static byte ToByte(float v) => (byte)Math.Floor(Math.Clamp(v, 0f, 1f) * 255f + 0.5f);

        /// <summary>Exact median (mean of the two middle values for an even count), as numpy.median.</summary>
        private static float Median(float[] lum, byte[] kind, byte which, int count)
        {
            if (count == 0)
                return FallbackRef;
            var values = new float[count];
            int j = 0;
            for (int i = 0; i < lum.Length; i++)
                if (kind[i] == which)
                    values[j++] = lum[i];
            Array.Sort(values);
            return count % 2 == 1 ? values[count / 2] : (values[count / 2 - 1] + values[count / 2]) / 2f;
        }
    }
}
