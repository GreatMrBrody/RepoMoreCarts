using System.IO;
using System.Reflection;
using UnityEngine;

namespace BetterCarts
{
    /// <summary>
    /// Mesh in format "BCM1", written by blender/export_cart_mesh.py (layout described there):
    /// positions, normals and UVs in the local space of the game object it replaces, one submesh.
    /// </summary>
    internal static class CartMeshData
    {
        private const string ResourcePrefix = "BetterCarts.assets.";

        public static Mesh Load(string fileName, string meshName)
        {
            var asm = Assembly.GetExecutingAssembly();
            using (var stream = asm.GetManifestResourceStream(ResourcePrefix + fileName))
            {
                if (stream == null)
                    throw new FileNotFoundException("Embedded resource not found: " + ResourcePrefix + fileName);
                using (var r = new BinaryReader(stream))
                {
                    if (r.ReadByte() != 'B' || r.ReadByte() != 'C' || r.ReadByte() != 'M' || r.ReadByte() != '1')
                        throw new InvalidDataException(fileName + ": bad magic");
                    int vertexCount = r.ReadInt32();
                    int indexCount = r.ReadInt32();
                    if (vertexCount <= 0 || indexCount <= 0 || indexCount % 3 != 0)
                        throw new InvalidDataException($"{fileName}: bad counts {vertexCount}/{indexCount}");

                    var positions = new Vector3[vertexCount];
                    var normals = new Vector3[vertexCount];
                    var uvs = new Vector2[vertexCount];
                    var indices = new int[indexCount];
                    for (int i = 0; i < vertexCount; i++) positions[i] = new Vector3(r.ReadSingle(), r.ReadSingle(), r.ReadSingle());
                    for (int i = 0; i < vertexCount; i++) normals[i] = new Vector3(r.ReadSingle(), r.ReadSingle(), r.ReadSingle());
                    for (int i = 0; i < vertexCount; i++) uvs[i] = new Vector2(r.ReadSingle(), r.ReadSingle());
                    for (int i = 0; i < indexCount; i++) indices[i] = r.ReadInt32();

                    var mesh = new Mesh { name = meshName };
                    if (vertexCount > 65000)
                        mesh.indexFormat = UnityEngine.Rendering.IndexFormat.UInt32;
                    mesh.SetVertices(positions);
                    mesh.SetNormals(normals);
                    mesh.SetUVs(0, uvs);
                    mesh.SetTriangles(indices, 0, true);
                    mesh.RecalculateTangents();     // the cart material has a normal map
                    mesh.hideFlags = HideFlags.HideAndDontSave;
                    return mesh;
                }
            }
        }

        /// <summary>
        /// Surface settings written by blender/export_material.py: lines "&lt;name&gt; &lt;value&gt;" (metallic, smoothness).
        /// </summary>
        public static System.Collections.Generic.Dictionary<string, float> LoadMaterialValues(string fileName)
        {
            var asm = Assembly.GetExecutingAssembly();
            using (var stream = asm.GetManifestResourceStream(ResourcePrefix + fileName))
            {
                if (stream == null)
                    throw new FileNotFoundException("Embedded resource not found: " + ResourcePrefix + fileName);
                var values = new System.Collections.Generic.Dictionary<string, float>();
                using (var reader = new StreamReader(stream))
                {
                    string line;
                    while ((line = reader.ReadLine()) != null)
                    {
                        var parts = line.Split(new[] { ' ' }, System.StringSplitOptions.RemoveEmptyEntries);
                        if (parts.Length == 2 && float.TryParse(parts[1], System.Globalization.NumberStyles.Float,
                                System.Globalization.CultureInfo.InvariantCulture, out float v))
                            values[parts[0]] = v;
                    }
                }
                return values;
            }
        }
    }
}
