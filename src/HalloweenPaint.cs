using BetterCarts.Core;
using UnityEngine;

namespace BetterCarts
{
    /// <summary>
    /// Halloween colours for the MOBILE GRAVE: a runtime copy of the Pocket C.A.R.T. albedo recoloured by
    /// <see cref="HalloweenPalette"/> (rules and preview: tools/preview_halloween.py). The game texture is not shipped.
    /// </summary>
    internal static class HalloweenPaint
    {
        private static Texture2D _cached;
        private static Texture _cachedSource;

        public static Texture2D Make(Texture source)
        {
            if (_cached != null && _cachedSource == source)
                return _cached;

            var atlas = AtlasPixels.Read(source);
            int w = atlas.Width, h = atlas.Height;
            var src = atlas.Pixels;
            var rgba = new byte[src.Length * 4];
            for (int i = 0; i < src.Length; i++)
            {
                var c = src[i];
                rgba[i * 4] = c.r;
                rgba[i * 4 + 1] = c.g;
                rgba[i * 4 + 2] = c.b;
                rgba[i * 4 + 3] = c.a;
            }

            var result = HalloweenPalette.Recolor(rgba, w, h);

            var pixels = new Color32[src.Length];
            for (int i = 0; i < pixels.Length; i++)
                pixels[i] = new Color32(rgba[i * 4], rgba[i * 4 + 1], rgba[i * 4 + 2], rgba[i * 4 + 3]);

            _cached = AtlasPixels.MakeTexture(source.name + " (BetterCarts Halloween)", w, h, pixels, source);
            _cachedSource = source;
            Plugin.Log.LogInfo($"[HalloweenPaint] '{source.name}' {w}×{h}: stone {result.StonePixels} px (ref {result.StoneRef:F3}), " +
                               $"pumpkin {result.PanelPixels} px (ref {result.PanelRef:F3}), plum {result.CushionPixels} px");
            return _cached;
        }
    }
}
