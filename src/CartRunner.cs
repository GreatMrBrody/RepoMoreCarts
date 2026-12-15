using System;
using Photon.Pun;
using RepoItems = REPOLib.Modules.Items;
using UnityEngine;

namespace BetterCarts
{
    /// <summary>
    /// Lives on a DontDestroyOnLoad object: retries building the carts until it worked (the game's resources may not be
    /// loaded when the plugin wakes up), and handles the debug spawn keys.
    /// </summary>
    internal sealed class CartRunner : MonoBehaviour
    {
        private const float RetryInterval = 2f;
        private const int MaxRetries = 30;

        private float _nextRetry;
        private int _retries;
        private bool _gaveUp;

        /// <summary>Builds every enabled cart that is not registered yet. True when all of them are registered.</summary>
        internal static bool TryBuild(string reason)
        {
            bool all = true;
            foreach (var cart in Carts.All)
            {
                if (!cart.Config.Enabled.Value || cart.Registered)
                    continue;
                try
                {
                    cart.BuildAndRegister();
                }
                catch (Exception e)
                {
                    Plugin.Log.LogWarning($"[{cart.GetType().Name}] Building failed ({reason}): {e.Message}");
                }
                all &= cart.Registered;
            }
            return all;
        }

        private static bool Pending()
        {
            foreach (var cart in Carts.All)
                if (cart.Config.Enabled.Value && !cart.Registered)
                    return true;
            return false;
        }

        private void Update()
        {
            try
            {
                Retry();
                DebugKeys();
            }
            catch (Exception e)
            {
                Plugin.Log.LogError("[Runner] " + e);
            }
        }

        private void Retry()
        {
            if (_gaveUp || Time.unscaledTime < _nextRetry || !Pending())
                return;
            if (RunManager.instance == null)      // the game's resources are certainly loaded once RunManager exists
                return;
            _nextRetry = Time.unscaledTime + RetryInterval;
            if (TryBuild("retry " + (_retries + 1)))
            {
                Plugin.Log.LogInfo("[Runner] All carts registered on retry.");
                return;
            }
            if (++_retries >= MaxRetries)
            {
                _gaveUp = true;
                Plugin.Log.LogError($"[Runner] Giving up after {MaxRetries} attempts.");
            }
        }

        private static void DebugKeys()
        {
            if (!CartConfig.DebugEnabled.Value)
                return;
            if (CartConfig.DebugSpawnMobileGraveKey.Value.IsDown())
                Spawn(Carts.MobileGrave);
            if (CartConfig.DebugSpawnOrbKey.Value.IsDown())
                SpawnOrb();
            if (CartConfig.DebugSpawnTallKey.Value.IsDown())
                Spawn(Carts.Tall);
            if (CartConfig.DebugSpawnLongKey.Value.IsDown())
                Spawn(Carts.Long);
            if (CartConfig.DebugSpawnBigBoiiKey.Value.IsDown())
                Spawn(Carts.BigBoii);
        }

        /// <summary>
        /// An enemy orb of random size in front of the player, spawned like EnemyParent.Despawn does it: the prefabs
        /// AssetManager.enemyValuableSmall/Medium/Big; multiplayer PhotonNetwork.InstantiateRoomObject("Valuables/" + name),
        /// singleplayer Object.Instantiate. Value, haul goal and the 10-orb limit are the game's (EnemyValuable / ValuableObject).
        /// </summary>
        private static void SpawnOrb()
        {
            if (!SemiFunc.IsMasterClientOrSingleplayer()) { Plugin.Log.LogWarning("[Debug] Spawning is host only."); return; }
            if (!SemiFunc.RunIsLevel()) { Plugin.Log.LogWarning("[Debug] Orbs can only be spawned in a level."); return; }
            var player = PlayerAvatar.instance;
            var assets = AssetManager.instance;
            if (player == null || assets == null) return;

            var sizes = new[] { ("small", assets.enemyValuableSmall), ("medium", assets.enemyValuableMedium), ("big", assets.enemyValuableBig) };
            var (size, prefab) = sizes[UnityEngine.Random.Range(0, sizes.Length)];
            if (prefab == null) { Plugin.Log.LogWarning($"[Debug] No {size} orb prefab."); return; }

            var forward = Vector3.ProjectOnPlane(player.transform.forward, Vector3.up).normalized;
            var pos = player.transform.position + forward * 1.5f + Vector3.up * 1.2f;
            var orb = SemiFunc.IsMultiplayer()
                ? PhotonNetwork.InstantiateRoomObject("Valuables/" + prefab.name, pos, Quaternion.identity, 0, null)
                : Instantiate(prefab, pos, Quaternion.identity);
            Plugin.Log.LogInfo(orb != null ? $"[Debug] Spawned {size} orb '{prefab.name}' at {pos}" : "[Debug] Orb spawn failed.");
        }

        private static void Spawn(CartVariant cart)
        {
            if (!cart.Registered) { Plugin.Log.LogWarning($"[Debug] {cart.DisplayName} is not registered."); return; }
            if (!SemiFunc.IsMasterClientOrSingleplayer()) { Plugin.Log.LogWarning("[Debug] Spawning is host only."); return; }
            var player = PlayerAvatar.instance;
            if (player == null) return;

            var forward = Vector3.ProjectOnPlane(player.transform.forward, Vector3.up).normalized;
            var pos = player.transform.position + forward * 2.5f + Vector3.up * 0.5f;
            var rot = Quaternion.LookRotation(forward, Vector3.up);
            var spawned = RepoItems.SpawnItem(cart.ItemAsset, pos, rot);
            Plugin.Log.LogInfo(spawned != null ? $"[Debug] Spawned {cart.DisplayName} at {pos}" : "[Debug] Spawn failed.");
        }
    }
}
