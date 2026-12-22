using BetterCarts.Core;
using UnityEngine;

namespace BetterCarts
{
    /// <summary>
    /// Lights up the dollar signs of the BIG BOII by the value of the loot in it (<see cref="DollarGlow"/>). Every client counts
    /// PhysGrabCart.haulCurrent (the number on the cart's screen) itself, so nothing is sent over the network. The game counts only
    /// while a player is within 12 m; farther away the signs keep their last state.
    /// </summary>
    internal sealed class CartDollars : MonoBehaviour
    {
        public const string SignName = "BetterCarts Dollar ";       // + 1..3, left to right on both sides

        private static readonly int EmissionColor = Shader.PropertyToID("_EmissionColor");
        private static readonly int AlbedoColor = Shader.PropertyToID("_Color");
        private static readonly Color Glow = new Color(1f, 0.70f, 0.20f);
        private const float Unlit = 0.6f, Strength = 1.4f, FadeSeconds = 0.6f, Pulse = 0.18f, PulseSpeed = 3f;

        private readonly Renderer[] _signs = new Renderer[DollarGlow.Limits.Length];
        private readonly float[] _level = new float[DollarGlow.Limits.Length];
        private MaterialPropertyBlock _block;
        private PhysGrabCart _cart;

        // found here and not when the prefab is built: private references are not copied to its instances
        private void Start()
        {
            _cart = GetComponentInParent<PhysGrabCart>();
            _block = new MaterialPropertyBlock();
            bool complete = _cart != null;
            for (int i = 0; i < _signs.Length; i++)
            {
                var sign = transform.Find(SignName + (i + 1));
                _signs[i] = sign != null ? sign.GetComponent<Renderer>() : null;
                complete &= _signs[i] != null;
            }
            if (!complete)
            {
                Plugin.Log.LogWarning("[CartDollars] cart or dollar signs not found, they stay unlit");
                enabled = false;
                return;
            }
            for (int i = 0; i < _signs.Length; i++)
                Show(i, 0f);
        }

        private void Update()
        {
            int value = _cart.haulCurrent;
            bool pulse = DollarGlow.AllLit(value);
            for (int i = 0; i < _signs.Length; i++)
            {
                float target = DollarGlow.Level(i, value);
                if (!pulse && Mathf.Approximately(_level[i], target))
                    continue;
                _level[i] = Mathf.MoveTowards(_level[i], target, Time.deltaTime / FadeSeconds);
                float wave = pulse && _level[i] >= 1f ? 1f - Pulse * (0.5f + 0.5f * Mathf.Sin(Time.time * PulseSpeed)) : 1f;
                Show(i, _level[i] * wave);
            }
        }

        private void Show(int i, float glow)
        {
            float albedo = Mathf.Lerp(Unlit, 1f, glow);
            _block.SetColor(AlbedoColor, new Color(albedo, albedo, albedo, 1f));
            _block.SetColor(EmissionColor, Glow * (glow * Strength));
            _signs[i].SetPropertyBlock(_block);
        }
    }
}
