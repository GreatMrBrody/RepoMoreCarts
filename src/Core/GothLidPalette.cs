using System;

namespace BetterCarts.Core
{
    /// <summary>
    /// Gothic colours of the MOBILE GRAVE's lid: recolours the albedo of the Hauler's valuable box pixel by pixel.
    /// 1:1 port of tools/goth/goth_lid.py (grey metal to black iron, purple panels and hazard stripes to dark blood red).
    /// </summary>
    public static class GothLidPalette
    {
        private const double BlackMax = 20.0;
        private static readonly double[] IronDark = { 27, 28, 32 }, IronLight = { 46, 48, 53 };
        private static readonly double[] BloodDark = { 58, 10, 18 }, BloodLight = { 90, 15, 28 };
        private static readonly double[] StripeDark = { 46, 12, 19 };

        // The script brightens the stored bytes once more with the sRGB curve before it classifies them; its thresholds
        // and the approved preview are based on that, so it is kept.
        private static readonly double[] Curve = BuildCurve();

        private static double[] BuildCurve()
        {
            var t = new double[256];
            for (int i = 0; i < 256; i++)
            {
                double v = i / 255.0;
                t[i] = Math.Clamp((v <= 0.0031308 ? v * 12.92 : 1.055 * Math.Pow(v, 1 / 2.4) - 0.055) * 255.0, 0, 255);
            }
            return t;
        }

        public readonly struct Result
        {
            public readonly int Iron, Panels, Stripes;
            public Result(int iron, int panels, int stripes) { Iron = iron; Panels = panels; Stripes = stripes; }
        }

        /// <summary>Recolours RGBA bytes in place; alpha stays.</summary>
        public static Result Recolor(byte[] rgba)
        {
            if (rgba == null || rgba.Length % 4 != 0)
                throw new ArgumentException("RGBA bytes expected", nameof(rgba));
            int iron = 0, panels = 0, stripes = 0;
            for (int i = 0; i < rgba.Length; i += 4)
            {
                double r = Curve[rgba[i]], g = Curve[rgba[i + 1]], b = Curve[rgba[i + 2]];
                double hi = Math.Max(r, Math.Max(g, b)), sat = hi - Math.Min(r, Math.Min(g, b));
                double lum = 0.299 * r + 0.587 * g + 0.114 * b;
                double[] from = null, to = null;
                double t = 0;
                if (hi > BlackMax)
                {
                    if (r > g * 1.12 && g > b * 1.22 && r > 55)
                    {
                        from = StripeDark; to = BloodLight; t = (lum - 55) / 150; stripes++;
                    }
                    else if (b > g + 15 && r > g + 10 && sat > 20)
                    {
                        from = BloodDark; to = BloodLight; t = (lum - 34) / 145; panels++;
                    }
                    else if (sat < 48)
                    {
                        from = IronDark; to = IronLight; t = (lum - 20) / 220; iron++;
                    }
                }
                if (from != null)
                {
                    t = Math.Clamp(t, 0, 1);
                    r = from[0] + (to[0] - from[0]) * t;
                    g = from[1] + (to[1] - from[1]) * t;
                    b = from[2] + (to[2] - from[2]) * t;
                }
                rgba[i] = ToByte(r);
                rgba[i + 1] = ToByte(g);
                rgba[i + 2] = ToByte(b);
            }
            return new Result(iron, panels, stripes);
        }

        private static byte ToByte(double v) => (byte)Math.Floor(Math.Clamp(v, 0, 255) + 0.5);
    }
}
