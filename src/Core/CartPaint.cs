using System;

namespace BetterCarts.Core
{
    /// <summary>
    /// Paints the orange panels of the C.A.R.T. atlas (1024×1024) in another colour; dirt, rust and everything else stay.
    /// 1:1 port of blender/trim/recolor_cart.py.
    /// </summary>
    public static class CartPaint
    {
        public const int AtlasSize = 1024;
        public static readonly double[] SignalYellow = { 222, 184, 44 };
        public static readonly double[] Petrol = { 38, 122, 138 };

        // panel areas: x0, y0, x1, y1 in px, origin top left
        private static readonly int[][] Panels = { new[] { 132, 804, 640, 878 }, new[] { 788, 858, 1024, 942 } };

        /// <summary>Recolours RGBA bytes in place, rows bottom to top (Unity order). Returns the number of changed pixels.</summary>
        public static int Recolor(byte[] rgba, double[] target)
        {
            if (rgba == null || rgba.Length != AtlasSize * AtlasSize * 4)
                throw new ArgumentException("RGBA bytes of the 1024×1024 atlas expected", nameof(rgba));
            int changed = 0;
            foreach (var p in Panels)
                for (int y = p[1]; y < p[3]; y++)
                    for (int x = p[0]; x < p[2]; x++)
                    {
                        int i = ((AtlasSize - 1 - y) * AtlasSize + x) * 4;
                        double r = rgba[i], g = rgba[i + 1], b = rgba[i + 2];
                        double blend = Clamp((r - g - 12) / 28, 0, 1) * Clamp((g - b - 8) / 35, 0, 1) * Clamp((r - 65) / 45, 0, 1);
                        if (blend <= 0)
                            continue;
                        double shade = Clamp((.2126 * r + .7152 * g + .0722 * b) / 160, .35, 1.45);
                        rgba[i] = Mix(r, target[0] * shade, blend);
                        rgba[i + 1] = Mix(g, target[1] * shade, blend);
                        rgba[i + 2] = Mix(b, target[2] * shade, blend);
                        changed++;
                    }
            return changed;
        }

        private static byte Mix(double from, double to, double blend) =>
            (byte)Clamp(Math.Floor(from * (1 - blend) + Clamp(to, 0, 255) * blend + .5), 0, 255);

        private static double Clamp(double v, double lo, double hi) => v < lo ? lo : v > hi ? hi : v;
    }
}
