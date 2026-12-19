using System;
using System.IO;
using BetterCarts.Core;
using Xunit;

namespace BetterCarts.Tests
{
    public class GothLidPaletteTests
    {
        private static byte[] One(byte r, byte g, byte b, byte a = 255)
        {
            var px = new[] { r, g, b, a };
            GothLidPalette.Recolor(px);
            return px;
        }

        [Fact]
        public void Grey_metal_becomes_dark_iron_and_keeps_its_scratches()
        {
            var dark = One(40, 40, 40);
            var light = One(170, 170, 170);
            Assert.InRange(dark[0], 27, 46);
            Assert.InRange(light[0], dark[0] + 5, 46);
        }

        [Fact]
        public void Purple_and_yellow_become_dark_blood_red()
        {
            foreach (var px in new[] { One(90, 40, 95), One(180, 110, 30) })
            {
                Assert.InRange(px[0], 46, 90);
                Assert.True(px[0] > 3 * px[1] && px[0] > 2 * px[2], string.Join(",", px));
            }
        }

        [Fact]
        public void Black_stays_black_and_alpha_is_kept() => Assert.Equal(new byte[] { 0, 0, 0, 17 }, One(0, 0, 0, 17));
    }

    /// <summary>The embedded gothic assets are complete and in the cart's local space.</summary>
    public class GothAssetTests
    {
        private static string Asset(string name)
        {
            for (var d = new DirectoryInfo(AppContext.BaseDirectory); d != null; d = d.Parent)
                if (File.Exists(Path.Combine(d.FullName, "BetterCarts.csproj")))
                    return Path.Combine(d.FullName, "assets", name);
            throw new DirectoryNotFoundException("repository root");
        }

        // Unity local space of "Cart Mesh": x = -Blender x, y = Blender z, z = -Blender y (checked against the colliders' opening)
        [Theory]
        [InlineData("MobileGraveBody.bcmesh", 5501)]
        [InlineData("MobileGraveHandle.bcmesh", 154)]
        public void Mesh_is_valid(string name, int triangles)
        {
            using var r = new BinaryReader(File.OpenRead(Asset(name)));
            Assert.Equal("BCM1", new string(r.ReadChars(4)));
            int v = r.ReadInt32(), n = r.ReadInt32();
            Assert.Equal(triangles * 3, n);
            for (int i = 0; i < v * 3; i++)
                Assert.InRange(r.ReadSingle(), -1.2f, 1.2f);
            for (int i = 0; i < v; i++)
            {
                float x = r.ReadSingle(), y = r.ReadSingle(), z = r.ReadSingle();
                Assert.InRange(MathF.Sqrt(x * x + y * y + z * z), 0.99f, 1.01f);
            }
            for (int i = 0; i < v * 2; i++)
                Assert.InRange(r.ReadSingle(), -0.001f, 1.001f);
            for (int i = 0; i < n; i++)
                Assert.InRange(r.ReadInt32(), 0, v - 1);
            Assert.Equal(r.BaseStream.Length, r.BaseStream.Position);
        }

        [Theory]
        [InlineData("goth_body_albedo.png")]
        [InlineData("goth_body_normal.png")]
        [InlineData("goth_body_mask.png")]
        [InlineData("goth_body_emission.png")]
        public void Texture_is_1024(string name)
        {
            var b = File.ReadAllBytes(Asset(name));
            Assert.Equal(new byte[] { 0x89, 0x50, 0x4E, 0x47 }, b[..4]);
            Assert.Equal(1024, (b[18] << 8) | b[19]);
            Assert.Equal(1024, (b[22] << 8) | b[23]);
        }
    }
}
