using System.IO;
using System.Reflection;
using UnityEngine;
using UnityEngine.Rendering;

namespace BetterCarts
{
    /// <summary>
    /// Halloween decorations on the MOBILE GRAVE's front rim (user 2026-12-18): headstone "R.I.P.", candles with flames and
    /// a flickering light, a cobweb. Meshes from tools/make_grave_decor.py (Blender), exported to BCM1 in the cart root's
    /// space; textures from tools/make_decor_textures.py. No colliders, nothing networked: every client builds them from the
    /// prefab. Materials are clones of the painted body material (shader Standard).
    /// </summary>
    internal static class MobileGraveDecor
    {
        public const string ObjectName = "Grave Decor";
        private const string ResourcePrefix = "BetterCarts.assets.";

        // GraveDecor_LightAnchor (Blender) in the cart root's space: Unity = (−x, z, −y) of Blender
        internal static Vector3 LightAnchor = new Vector3(-0.326f, 0.56f, 0.36f);
        private static readonly Color FlameColor = new Color(1f, 0.55f, 0.16f);
        private const float FlameEmission = 2.2f;

        private static Material _atlas, _cobweb, _flame;

        public static string Attach(Transform root, Material bodyMaterial)
        {
            var holder = new GameObject(ObjectName).transform;
            holder.SetParent(root, false);
            int layer = root.gameObject.layer;
            holder.gameObject.layer = layer;

            int triangles = 0;
            triangles += Part(holder, "GraveDecor_Headstone", Atlas(bodyMaterial), ShadowCastingMode.On);
            triangles += Part(holder, "GraveDecor_Candles", Atlas(bodyMaterial), ShadowCastingMode.On);
            triangles += Part(holder, "GraveDecor_Flames", Flame(bodyMaterial), ShadowCastingMode.Off);
            triangles += Part(holder, "GraveDecor_Cobweb", Cobweb(bodyMaterial), ShadowCastingMode.Off);

            var lightGo = new GameObject("Grave Candle Light");
            lightGo.layer = layer;
            lightGo.transform.SetParent(holder, false);
            lightGo.transform.localPosition = LightAnchor;
            var light = lightGo.AddComponent<Light>();
            light.type = LightType.Point;
            light.color = FlameColor;
            light.range = GraveCandleLight.Range;
            light.intensity = GraveCandleLight.Intensity;
            light.shadows = LightShadows.None;
            light.renderMode = LightRenderMode.ForcePixel;
            lightGo.AddComponent<GraveCandleLight>();

            return $"decorations: {triangles} triangles, candle light at {LightAnchor}";
        }

        private static int Part(Transform holder, string name, Material material, ShadowCastingMode shadows)
        {
            var go = new GameObject(name);
            go.layer = holder.gameObject.layer;
            go.transform.SetParent(holder, false);
            var mesh = CartMeshData.Load(name + ".bcmesh", name);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var renderer = go.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            renderer.shadowCastingMode = shadows;
            return mesh.triangles.Length / 3;
        }

        private static Material Clone(Material body, string name, Texture2D texture)
        {
            var m = new Material(body) { name = "Mobile Grave " + name };
            m.hideFlags |= HideFlags.DontUnloadUnusedAsset;
            m.SetTexture("_MainTex", texture);
            m.SetTextureScale("_MainTex", Vector2.one);
            m.SetTextureOffset("_MainTex", Vector2.zero);
            m.SetColor("_Color", Color.white);
            if (m.HasProperty("_BumpMap"))
                m.SetTexture("_BumpMap", null);
            if (m.HasProperty("_EmissionMap"))
                m.SetTexture("_EmissionMap", null);
            if (m.HasProperty("_MetallicGlossMap"))
                m.SetTexture("_MetallicGlossMap", null);
            m.DisableKeyword("_NORMALMAP");
            m.DisableKeyword("_METALLICGLOSSMAP");
            m.DisableKeyword("_EMISSION");
            m.SetColor("_EmissionColor", Color.black);
            m.SetFloat("_Metallic", 0f);
            m.SetFloat("_Glossiness", 0.1f);
            return m;
        }

        private static Material Atlas(Material body) =>
            _atlas != null ? _atlas : _atlas = Clone(body, "Decor", LoadTexture("grave_decor_atlas.png"));

        private static Material Cobweb(Material body)
        {
            if (_cobweb != null)
                return _cobweb;
            var m = Clone(body, "Cobweb", LoadTexture("grave_cobweb.png"));
            // Standard shader "Cutout" mode
            m.SetFloat("_Mode", 1f);
            m.SetFloat("_Cutoff", 0.5f);
            m.SetInt("_SrcBlend", (int)BlendMode.One);
            m.SetInt("_DstBlend", (int)BlendMode.Zero);
            m.SetInt("_ZWrite", 1);
            m.EnableKeyword("_ALPHATEST_ON");
            m.DisableKeyword("_ALPHABLEND_ON");
            m.DisableKeyword("_ALPHAPREMULTIPLY_ON");
            m.SetOverrideTag("RenderType", "TransparentCutout");
            m.renderQueue = (int)RenderQueue.AlphaTest;
            return _cobweb = m;
        }

        private static Material Flame(Material body)
        {
            if (_flame != null)
                return _flame;
            var m = Clone(body, "Flame", Texture2D.whiteTexture);
            m.SetColor("_Color", FlameColor);
            m.EnableKeyword("_EMISSION");
            m.SetColor("_EmissionColor", FlameColor * FlameEmission);
            m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
            return _flame = m;
        }

        private static Texture2D LoadTexture(string fileName)
        {
            var asm = Assembly.GetExecutingAssembly();
            using (var stream = asm.GetManifestResourceStream(ResourcePrefix + fileName))
            {
                if (stream == null)
                    throw new FileNotFoundException("Embedded resource not found: " + ResourcePrefix + fileName);
                var bytes = new byte[stream.Length];
                int read = 0;
                while (read < bytes.Length)
                {
                    int n = stream.Read(bytes, read, bytes.Length - read);
                    if (n <= 0)
                        throw new EndOfStreamException(fileName);
                    read += n;
                }
                var tex = new Texture2D(2, 2, TextureFormat.RGBA32, true, false)
                {
                    name = "Mobile Grave " + fileName,
                    hideFlags = HideFlags.HideAndDontSave,
                    wrapMode = TextureWrapMode.Clamp,
                    filterMode = FilterMode.Bilinear,
                    anisoLevel = 4,
                };
                if (!tex.LoadImage(bytes, true))
                    throw new InvalidDataException(fileName + ": not a PNG");
                return tex;
            }
        }
    }

    /// <summary>
    /// Flickers the candle light (local only, every client on its own) and turns it off while the MOBILE GRAVE is in a
    /// player's inventory, so it does not glow from a pocket.
    /// </summary>
    internal sealed class GraveCandleLight : MonoBehaviour
    {
        public const float Range = 1.4f;
        public const float Intensity = 0.9f;
        private Light _light;
        private ItemEquippable _equippable;
        private float _seed;

        private void Awake()
        {
            _light = GetComponent<Light>();
            _equippable = GetComponentInParent<ItemEquippable>();
            _seed = Random.Range(0f, 100f);
        }

        private void Update()
        {
            if (_light == null)
                return;
            // Equipping / Equipped / Unequipping: on its way into, in or out of the inventory
            bool pocketed = _equippable != null && _equippable.currentState != ItemEquippable.ItemState.Idle;
            _light.enabled = !pocketed;
            if (pocketed)
                return;
            float t = Time.time;
            float flicker = 0.75f + 0.35f * Mathf.PerlinNoise(t * 6f, _seed) + 0.08f * Mathf.Sin(t * 23f + _seed);
            _light.intensity = Intensity * flicker;
        }
    }
}
