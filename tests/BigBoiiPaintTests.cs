using System;
using System.IO;
using BetterCarts.Core;
using Xunit;

namespace BetterCarts.Tests
{
    public class BigBoiiPaintTests
    {
        private static byte[] Painted()
        {
            var px = new byte[1024 * 1024 * 4];
            for (int i = 0; i < px.Length; i += 4) { px[i] = 100; px[i + 1] = 90; px[i + 2] = 80; px[i + 3] = 77; }
            BigBoiiPaint.Paint(px);
            return px;
        }

        private static byte[] At(byte[] px, int x, int yFromTop) => px.AsSpan(((1023 - yFromTop) * 1024 + x) * 4, 4).ToArray();

        [Fact]
        public void Cushions_are_champagne_and_seams_dark_without_gaps()
        {
            var px = Painted();
            foreach (var (x, y) in new[] { (150, 570), (296, 690), (440, 570), (447, 460) })
                Assert.Equal(new byte[] { 219, 189, 128, 77 }, At(px, x, y));
            for (int y = 512; y < 764; y++)
                foreach (int x in new[] { 224, 368 })
                    Assert.Equal(new byte[] { 41, 28, 15, 77 }, At(px, x, y));
            for (int x = 71; x < 519; x++)
                Assert.Equal(new byte[] { 41, 28, 15, 77 }, At(px, x, 622));
        }

        [Fact]
        public void Outside_the_painted_areas_nothing_changes()
        {
            var px = Painted();
            foreach (var (x, y) in new[] { (69, 600), (521, 600), (300, 780), (300, 840), (300, 935), (900, 900), (300, 1015) })
                Assert.Equal(new byte[] { 100, 90, 80, 77 }, At(px, x, y));
        }

        [Fact]
        public void Another_atlas_size_is_refused() => Assert.Throws<ArgumentException>(() => BigBoiiPaint.Paint(new byte[16]));

        /// <summary>The faces that get the padding material are the inside of the basket and nothing else.</summary>
        [Fact]
        public void Cushion_triangles_of_the_body_are_inside_the_basket()
        {
            using var r = new BinaryReader(File.OpenRead(GothAssetTests.Asset("BigBoiiCartBody.bcmesh")));
            r.ReadInt32();
            int v = r.ReadInt32(), n = r.ReadInt32();
            var f = new float[v * 8];
            for (int i = 0; i < f.Length; i++) f[i] = r.ReadSingle();
            int count = 0;
            for (int t = 0; t < n / 3; t++)
            {
                var k = new[] { r.ReadInt32(), r.ReadInt32(), r.ReadInt32() };
                if (!Array.TrueForAll(k, i => BigBoiiPaint.IsCushion(f[v * 6 + i * 2] * 1024, (1 - f[v * 6 + i * 2 + 1]) * 1024)))
                    continue;
                count++;
                foreach (int i in k)
                {
                    Assert.InRange(f[i * 3], -.483f, .483f);
                    Assert.InRange(f[i * 3 + 1], -.142f, .6f);
                    Assert.InRange(f[i * 3 + 2], -1.57f, .80f);
                }
            }
            Assert.Equal(206, count);
        }
    }
}
