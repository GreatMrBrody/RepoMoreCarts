using System;
using BetterCarts.Core;
using Xunit;

namespace BetterCarts.Tests
{
    public class CartPaintTests
    {
        private static byte[] Atlas(byte r, byte g, byte b)
        {
            var px = new byte[1024 * 1024 * 4];
            for (int i = 0; i < px.Length; i += 4) { px[i] = r; px[i + 1] = g; px[i + 2] = b; px[i + 3] = 77; }
            return px;
        }

        private static byte[] At(byte[] px, int x, int yFromTop) => px.AsSpan(((1023 - yFromTop) * 1024 + x) * 4, 4).ToArray();

        [Fact]
        public void Orange_panels_become_yellow_or_petrol()
        {
            var a = Atlas(206, 130, 57);
            Assert.True(CartPaint.Recolor(a, CartPaint.SignalYellow) > 0);
            var y = At(a, 300, 840);
            Assert.True(y[0] > 150 && y[1] > 120 && y[2] < 60, string.Join(",", y));
            Assert.Equal(77, y[3]);
            var b = Atlas(206, 130, 57);
            CartPaint.Recolor(b, CartPaint.Petrol);
            var p = At(b, 900, 900);
            Assert.True(p[2] > p[0] * 2 && p[1] > p[0] * 2, string.Join(",", p));
        }

        [Fact]
        public void Outside_the_panels_nothing_changes()
        {
            var a = Atlas(206, 130, 57);
            CartPaint.Recolor(a, CartPaint.Petrol);
            foreach (var (x, y) in new[] { (300, 600), (300, 935), (131, 840), (640, 840), (900, 990) })
                Assert.Equal(new byte[] { 206, 130, 57, 77 }, At(a, x, y));
        }

        [Fact]
        public void Grey_metal_in_the_panels_stays()
        {
            var a = Atlas(65, 66, 75);
            Assert.Equal(0, CartPaint.Recolor(a, CartPaint.SignalYellow));
        }

        [Fact]
        public void Another_atlas_size_is_refused() =>
            Assert.Throws<ArgumentException>(() => CartPaint.Recolor(new byte[16], CartPaint.Petrol));
    }
}
