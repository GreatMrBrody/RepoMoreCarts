using System;

namespace BetterCarts.Core
{
    /// <summary>
    /// Turns the C.A.R.T. atlas (1024×1024) into the texture of the BIG BOII's padding and extra parts: clean white cushions with
    /// straight blue seams, blue panels, silver metal. 1:1 port of blender/trim/paint_big.py. The body itself keeps the game's atlas.
    /// </summary>
    public static class BigBoiiPaint
    {
        private const int Size = CartPaint.AtlasSize;
        // x0, y0, x1, y1 in px, origin top left
        private static readonly int[] Single = { 378, 402, 520, 516 }, Grid = { 70, 511, 520, 765 };
        private static readonly int[] Silver = { 48, 966, 720, 1010 }, Panel = { 132, 804, 640, 878 };
        // seam centre lines
        private static readonly double[] SingleX = { 382, 513 }, SingleY = { 408, 516 };
        private static readonly double[] GridX = { 81, 224.5, 368, 513 }, GridY = { 516, 622.5, 756 };
        private const double Seam = 3.5, Radius = 15, Shade = 16;
        private static readonly double[] White = { 236, 237, 238 }, Blue = { 20, 66, 190 };
        private static readonly double[] Metal = { 158, 166, 178 }, PanelBlue = { 30, 84, 200 };

        /// <summary>True when the atlas position (px, origin top left) lies in the cushion areas.</summary>
        public static bool IsCushion(double x, double y) => In(Single, x, y) || In(Grid, x, y);

        private static bool In(int[] r, double x, double y) => x >= r[0] - 1 && x <= r[2] + 1 && y >= r[1] - 1 && y <= r[3] + 1;

        /// <summary>Paints RGBA bytes in place, rows bottom to top (Unity order); alpha stays.</summary>
        public static void Paint(byte[] rgba)
        {
            if (rgba == null || rgba.Length != Size * Size * 4)
                throw new ArgumentException("RGBA bytes of the 1024×1024 atlas expected", nameof(rgba));
            Cushions(rgba, Single, SingleX, SingleY);
            Cushions(rgba, Grid, GridX, GridY);
            Tint(rgba, Silver, Metal, .86, .14, 72, .88, 1.06);
            Tint(rgba, Panel, PanelBlue, .6, .4, 145, .65, 1.1);
        }

        private static void Cushions(byte[] rgba, int[] area, double[] xs, double[] ys)
        {
            for (int py = area[1]; py < area[3]; py++)
                for (int px = area[0]; px < area[2]; px++)
                {
                    double d = 1e9;     // signed distance to the nearest cushion, a rounded rectangle (negative inside)
                    for (int a = 0; a + 1 < xs.Length; a++)
                        for (int b = 0; b + 1 < ys.Length; b++)
                        {
                            double qx = Math.Abs(px + .5 - (xs[a] + xs[a + 1]) / 2) - ((xs[a + 1] - xs[a]) / 2 - Seam - Radius);
                            double qy = Math.Abs(py + .5 - (ys[b] + ys[b + 1]) / 2) - ((ys[b + 1] - ys[b]) / 2 - Seam - Radius);
                            double ox = Math.Max(qx, 0), oy = Math.Max(qy, 0);
                            d = Math.Min(d, Math.Sqrt(ox * ox + oy * oy) + Math.Min(Math.Max(qx, qy), 0) - Radius);
                        }
                    double seam = Clamp(d + .5, 0, 1), t = Clamp(-d / Shade, 0, 1), light = .74 + .26 * t * (2 - t);
                    int i = Index(px, py);
                    for (int c = 0; c < 3; c++)
                        rgba[i + c] = (byte)Math.Floor(White[c] * light * (1 - seam) + Blue[c] * seam + .5);
                }
        }

        private static void Tint(byte[] rgba, int[] area, double[] colour, double flat, double dirt, double mean, double lo, double hi)
        {
            for (int py = area[1]; py < area[3]; py++)
                for (int px = area[0]; px < area[2]; px++)
                {
                    int i = Index(px, py);
                    double lum = .2126 * rgba[i] + .7152 * rgba[i + 1] + .0722 * rgba[i + 2];
                    double shade = Clamp(flat + dirt * lum / mean, lo, hi);
                    for (int c = 0; c < 3; c++)
                        rgba[i + c] = (byte)Math.Floor(colour[c] * shade + .5);
                }
        }

        private static int Index(int x, int yFromTop) => ((Size - 1 - yFromTop) * Size + x) * 4;
        private static double Clamp(double v, double lo, double hi) => v < lo ? lo : v > hi ? hi : v;
    }
}
