using System;
using BetterCarts.Core;
using Xunit;

namespace BetterCarts.Tests
{
    public class HalloweenPaletteTests
    {
        private const int Size = 512;

        // 512×512 RGBA, rows bottom to top (Unity order); atlas coordinates have their origin top left
        private static byte[] Image(byte r, byte g, byte b)
        {
            var px = new byte[Size * Size * 4];
            for (int i = 0; i < Size * Size; i++)
            {
                px[i * 4] = r;
                px[i * 4 + 1] = g;
                px[i * 4 + 2] = b;
                px[i * 4 + 3] = 255;
            }
            return px;
        }

        private static int Index(int atlasX, int atlasY) => ((Size - 1 - atlasY) * Size + atlasX) * 4;

        private static void Set(byte[] px, int atlasX, int atlasY, byte r, byte g, byte b)
        {
            int i = Index(atlasX, atlasY);
            px[i] = r;
            px[i + 1] = g;
            px[i + 2] = b;
        }

        private static (byte, byte, byte) Get(byte[] px, int atlasX, int atlasY)
        {
            int i = Index(atlasX, atlasY);
            return (px[i], px[i + 1], px[i + 2]);
        }

        private static byte Expected(float colour, float k) => (byte)Math.Floor(Math.Clamp(colour * k, 0f, 1f) * 255f + 0.5f);

        [Fact]
        public void Grey_metal_at_the_median_becomes_stone()
        {
            var px = Image(100, 100, 100);   // all grey outside the cushions → median = this pixel
            var result = HalloweenPalette.Recolor(px, Size, Size);

            float k = MathF.Pow(1f / HalloweenPalette.StoneRefFactor, HalloweenPalette.Gamma);
            Assert.Equal((Expected(0x7E / 255f, k), Expected(0x87 / 255f, k), Expected(0x80 / 255f, k)), Get(px, 10, 400));
            Assert.Equal(100f / 255f, result.StoneMedian, 3);
        }

        [Fact]
        public void Blue_panels_at_their_median_become_pumpkin()
        {
            var px = Image(100, 100, 100);
            for (int x = 0; x < 100; x++)
                Set(px, x, 60, 20, 30, 90);
            HalloweenPalette.Recolor(px, Size, Size);

            Assert.Equal((Expected(0xE0 / 255f, 1f), Expected(0x7A / 255f, 1f), Expected(0x1F / 255f, 1f)), Get(px, 50, 60));
        }

        [Fact]
        public void Cushions_become_plum_on_the_stone_curve()
        {
            var px = Image(100, 100, 100);
            Set(px, 300, 200, 200, 190, 170);   // inside the cushion block x 248..490, y 118..314
            var result = HalloweenPalette.Recolor(px, Size, Size);

            float lum = (0.299f * 200 + 0.587f * 190 + 0.114f * 170) / 255f;
            float k = MathF.Pow(Math.Clamp(lum / result.StoneRef, 0f, HalloweenPalette.KMax), HalloweenPalette.Gamma);
            Assert.Equal((Expected(0x58 / 255f, k), Expected(0x34 / 255f, k), Expected(0x53 / 255f, k)), Get(px, 300, 200));
        }

        [Fact]
        public void Saturated_pixels_outside_the_cushions_stay()
        {
            var px = Image(100, 100, 100);
            Set(px, 20, 450, 200, 40, 30);
            HalloweenPalette.Recolor(px, Size, Size);

            Assert.Equal(((byte)200, (byte)40, (byte)30), Get(px, 20, 450));
        }

        [Fact]
        public void Alpha_is_kept()
        {
            var px = Image(100, 100, 100);
            px[Index(5, 5) + 3] = 17;
            HalloweenPalette.Recolor(px, Size, Size);

            Assert.Equal(17, px[Index(5, 5) + 3]);
        }

        [Fact]
        public void Cushion_block_scales_with_the_texture_size()
        {
            const int half = Size / 2;
            var px = new byte[half * half * 4];
            for (int i = 0; i < px.Length; i++)
                px[i] = i % 4 == 3 ? (byte)255 : (byte)100;
            // atlas (300, 200) in 512 px → (150, 100) in 256 px; Unity row = 255 − 100
            int c = ((half - 1 - 100) * half + 150) * 4;
            HalloweenPalette.Recolor(px, half, half);

            Assert.True(px[c] > px[c + 1], "cushion pixel should be plum (red above green)");
        }
    }
}
