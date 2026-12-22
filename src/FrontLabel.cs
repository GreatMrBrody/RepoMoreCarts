using System.IO;
using System.Reflection;
using UnityEngine;
using UnityEngine.Rendering;

namespace BetterCarts
{
    /// <summary>
    /// The cart's name ("BIG BOII", "LONG", "TALL") on the coloured panel at the front of the cart (Unity −Z end of 'Cart Mesh').
    ///
    /// The panel's two halves share one mirrored piece of the atlas (u 796..971, v 867..933 px; x = 0 → u 971,
    /// |x| = 0.51 m → u 796), so text cannot go into the atlas. Instead a quad 2 mm in front of the panel
    /// (x ±0.51, y −0.051..0.142, z = panelZ in the local space of 'Cart Mesh') gets its own texture: the panel background
    /// rebuilt from the game atlas at runtime plus the letters from an assets/*.mask
    /// (tools/make_label_mask.py, Black Ops One, SIL OFL). Its material is a clone of the body material (same metallic
    /// and smoothness, so it matches the shiny cart), without normal map and emission.
    /// </summary>
    internal sealed class FrontLabel
    {
        private static readonly Vector3 Black = new Vector3(22, 20, 18) / 255f;      // near-black of the hazard stripes
        private static readonly Vector3 OffWhite = new Vector3(214, 208, 190) / 255f;

        public static readonly FrontLabel BigBoii = new FrontLabel("BIG BOII", "BigBoiiLabel.mask", -1.653f, Black);
        public static readonly FrontLabel Long = new FrontLabel("LONG", "LongLabel.mask", -1.653f, Black);
        public static readonly FrontLabel Tall = new FrontLabel("TALL", "TallLabel.mask", -0.926f, OffWhite);

        private const float HalfWidth = 0.51f, Bottom = -0.051f, Top = 0.142f, Offset = 0.002f;
        private const float AtlasUCenter = 971f, AtlasUEdge = 796f, AtlasVTop = 867f, AtlasVBottom = 933f;

        private readonly string _text, _maskFile;
        private readonly float _panelZ;
        private readonly Vector3 _ink;
        private Texture2D _texture;
        private Texture _textureSource;
        private Mesh _mesh;

        private FrontLabel(string text, string maskFile, float panelZ, Vector3 ink)
        {
            _text = text;
            _maskFile = maskFile;
            _panelZ = panelZ;
            _ink = ink;
        }

        public string Attach(Transform cartMesh, Material bodyMaterial)
        {
            var atlas = bodyMaterial.GetTexture("_MainTex");
            if (atlas == null)
                return "no label (body material has no _MainTex)";

            var go = new GameObject($"BetterCarts {_text} Label");
            go.transform.SetParent(cartMesh, false);
            go.layer = cartMesh.gameObject.layer;
            go.AddComponent<MeshFilter>().sharedMesh = GetMesh();
            var renderer = go.AddComponent<MeshRenderer>();
            renderer.shadowCastingMode = ShadowCastingMode.Off;

            var material = new Material(bodyMaterial) { name = bodyMaterial.name + " Label" };
            material.hideFlags |= HideFlags.DontUnloadUnusedAsset;
            material.SetTexture("_MainTex", GetTexture(atlas));
            material.SetTextureScale("_MainTex", Vector2.one);
            material.SetTextureOffset("_MainTex", Vector2.zero);
            if (material.HasProperty("_BumpMap"))
                material.SetTexture("_BumpMap", null);       // shader default "bump" = flat
            if (material.HasProperty("_EmissionColor"))
                material.SetColor("_EmissionColor", Color.black);
            renderer.sharedMaterial = material;
            return $"label '{_text}' on the front panel";
        }

        private Mesh GetMesh()
        {
            if (_mesh != null)
                return _mesh;
            float z = _panelZ - Offset;
            _mesh = new Mesh { name = _text + " Label", hideFlags = HideFlags.HideAndDontSave };
            _mesh.vertices = new[]
            {
                new Vector3(-HalfWidth, Bottom, z), new Vector3(-HalfWidth, Top, z),
                new Vector3(HalfWidth, Top, z), new Vector3(HalfWidth, Bottom, z),
            };
            _mesh.normals = new[] { Vector3.back, Vector3.back, Vector3.back, Vector3.back };
            _mesh.uv = new[] { new Vector2(0, 0), new Vector2(0, 1), new Vector2(1, 1), new Vector2(1, 0) };
            _mesh.triangles = new[] { 0, 1, 2, 0, 2, 3 };   // clockwise seen from −Z (the front)
            _mesh.RecalculateTangents();
            _mesh.RecalculateBounds();
            return _mesh;
        }

        private Texture2D GetTexture(Texture atlasTexture)
        {
            if (_texture != null && _textureSource == atlasTexture)
                return _texture;

            var mask = LoadMask(out int w, out int h);
            var atlas = AtlasPixels.Read(atlasTexture);
            var pixels = new Color32[w * h];
            for (int y = 0; y < h; y++)
            {
                // texture row y (bottom to top) -> panel from bottom (atlas v 933) to top (v 867)
                float v = AtlasVBottom + (y + 0.5f) / h * (AtlasVTop - AtlasVBottom);
                for (int x = 0; x < w; x++)
                {
                    float px = (x + 0.5f) / w * 2f - 1f;    // −1..1 across the panel
                    float u = AtlasUCenter - Mathf.Abs(px) * (AtlasUCenter - AtlasUEdge);
                    var bg = atlas.SampleAtlasPx(u, v);
                    float k = mask[y * w + x] / 255f;
                    var ink = _ink + bg * 0.12f;             // a little of the worn paint shows through
                    var c = bg + (ink - bg) * k;
                    pixels[y * w + x] = new Color32(AtlasPixels.ToByte(c.x), AtlasPixels.ToByte(c.y), AtlasPixels.ToByte(c.z), 255);
                }
            }

            _texture = AtlasPixels.MakeTexture(_text + " Label", w, h, pixels, atlasTexture);
            _texture.wrapMode = TextureWrapMode.Clamp;
            _textureSource = atlasTexture;
            return _texture;
        }

        private byte[] LoadMask(out int w, out int h)
        {
            using (var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("BetterCarts.assets." + _maskFile))
            {
                if (stream == null)
                    throw new FileNotFoundException("Embedded resource not found: " + _maskFile);
                using (var r = new BinaryReader(stream))
                {
                    if (r.ReadByte() != 'B' || r.ReadByte() != 'C' || r.ReadByte() != 'A' || r.ReadByte() != '1')
                        throw new InvalidDataException(_maskFile + ": bad magic");
                    w = r.ReadInt32();
                    h = r.ReadInt32();
                    if (w <= 0 || h <= 0 || w > 4096 || h > 4096)
                        throw new InvalidDataException($"{_maskFile}: bad size {w}×{h}");
                    var data = r.ReadBytes(w * h);
                    if (data.Length != w * h)
                        throw new InvalidDataException(_maskFile + ": truncated");
                    return data;
                }
            }
        }
    }
}
