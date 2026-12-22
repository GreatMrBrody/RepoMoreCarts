using System;
using System.IO;
using Xunit;

namespace BetterCarts.Tests
{
    /// <summary>The embedded gothic assets are complete.</summary>
    public class GothAssetTests
    {
        internal static string Asset(string name)
        {
            for (var d = new DirectoryInfo(AppContext.BaseDirectory); d != null; d = d.Parent)
                if (File.Exists(Path.Combine(d.FullName, "BetterCarts.csproj")))
                    return Path.Combine(d.FullName, "assets", name);
            throw new DirectoryNotFoundException("repository root");
        }

        // Body and glass are in the local space of "Cart Mesh", the lid leaves in the cart's root space.
        // "Cart Mesh": x = -Blender x, y = Blender z, z = -Blender y (checked against the colliders' opening)
        [Theory]
        [InlineData("LongCartTrim.bcmesh", 724)]
        [InlineData("TallCartTrim.bcmesh", 1780)]
        [InlineData("BigBoiiDollar1.bcmesh", 168)]
        [InlineData("BigBoiiDollar2.bcmesh", 168)]
        [InlineData("BigBoiiDollar3.bcmesh", 168)]
        [InlineData("MobileGraveBody.bcmesh", 6769)]
        [InlineData("MobileGraveGlass.bcmesh", 88)]
        [InlineData("MobileGraveLidL.bcmesh", 362)]
        [InlineData("MobileGraveLidR.bcmesh", 362)]
        public void Mesh_is_valid(string name, int triangles)
        {
            using var r = new BinaryReader(File.OpenRead(Asset(name)));
            Assert.Equal("BCM1", new string(r.ReadChars(4)));
            int v = r.ReadInt32(), n = r.ReadInt32();
            Assert.Equal(triangles * 3, n);
            for (int i = 0; i < v * 3; i++)
                Assert.InRange(r.ReadSingle(), -1.8f, 1.8f);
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

        /// <summary>The raised inner side walls lean the same at the front and at the back (they were twisted until 2026-12-22).</summary>
        [Theory]
        [InlineData("TallCartBody.bcmesh")]
        [InlineData("BigBoiiCartBody.bcmesh")]
        public void Raised_inner_walls_are_straight(string name)
        {
            using var r = new BinaryReader(File.OpenRead(Asset(name)));
            r.ReadInt32();
            int v = r.ReadInt32();
            r.ReadInt32();
            var p = new (float X, float Y, float Z)[v];
            for (int i = 0; i < v; i++)
                p[i] = (r.ReadSingle(), r.ReadSingle(), r.ReadSingle());
            int wall = 0;
            for (int i = 0; i < v; i++)
            {
                float nx = r.ReadSingle(), ny = r.ReadSingle(), nz = r.ReadSingle();
                float x = MathF.Abs(p[i].X);
                if (nx * p[i].X >= 0 || MathF.Abs(nx) < 0.9f || x < 0.41f || x > 0.49f || p[i].Y < 0.26f)
                    continue;
                wall++;
                Assert.InRange(x, 0.473f, 0.483f);
                Assert.InRange(MathF.Abs(nz), 0f, 0.002f);
            }
            Assert.True(wall >= 8, $"{wall} wall vertices");
        }

        [Theory]
        [InlineData("MobileGraveAlbedo.png")]
        [InlineData("MobileGraveNormal.png")]
        [InlineData("MobileGraveMetallicGloss.png")]
        [InlineData("MobileGraveEmission.png")]
        public void Texture_is_1024(string name)
        {
            var b = File.ReadAllBytes(Asset(name));
            Assert.Equal(new byte[] { 0x89, 0x50, 0x4E, 0x47 }, b[..4]);
            Assert.Equal(1024, (b[18] << 8) | b[19]);
            Assert.Equal(1024, (b[22] << 8) | b[23]);
        }
    }
}
