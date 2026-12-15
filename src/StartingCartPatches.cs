using System;
using System.Collections.Generic;
using BetterCarts.Core;
using HarmonyLib;

namespace BetterCarts
{
    /// <summary>
    /// [General] StartingCart: which cart the team gets at the start of a new run. The rules (swapping the C.A.R.T.,
    /// loading saves, renamed carts) are in <see cref="StartingCartRules"/>; here they are applied to StatsManager.
    /// </summary>
    [HarmonyPatch]
    internal static class StartingCartPatches
    {
        [HarmonyPatch(typeof(StatsManager), nameof(StatsManager.RunStartStats))]
        [HarmonyPostfix]
        private static void RunStartStatsPostfix(StatsManager __instance)
        {
            try
            {
                var chosen = Carts.For(CartConfig.StartingCart.Value);
                if (chosen.Count == 0)
                    return;
                var available = chosen.FindAll(c => c.Config.Enabled.Value && c.Registered);
                foreach (var cart in chosen)
                    if (!available.Contains(cart))
                        Plugin.Log.LogWarning($"[StartingCart] {cart.DisplayName} chosen, but it is not available (disabled or not built)");
                if (available.Count == 0)
                {
                    Plugin.Log.LogWarning("[StartingCart] None of the chosen carts is available -> standard C.A.R.T.");
                    return;
                }
                StartingCartRules.ApplyRunStart(Purchased(__instance), __instance.runStats, available.ConvertAll(c => c.Key));
                Plugin.Log.LogInfo("[StartingCart] New run starts with: " +
                                   string.Join(", ", available.ConvertAll(c => c.DisplayName)));
            }
            catch (Exception e)
            {
                Plugin.Log.LogError("[StartingCart] RunStartStats: " + e);
            }
        }

        [HarmonyPatch(typeof(StatsManager), nameof(StatsManager.LoadGame))]
        [HarmonyPrefix]
        private static void LoadGamePrefix(StatsManager __instance)
        {
            try
            {
                if (!SemiFunc.IsMasterClientOrSingleplayer())    // LoadGame does nothing on clients
                    return;
                StartingCartRules.BeforeLoad(Purchased(__instance), __instance.runStats, Carts.Keys());
            }
            catch (Exception e)
            {
                Plugin.Log.LogError("[StartingCart] LoadGame prefix: " + e);
            }
        }

        [HarmonyPatch(typeof(StatsManager), nameof(StatsManager.LoadGame))]
        [HarmonyPostfix]
        private static void LoadGamePostfix(StatsManager __instance)
        {
            try
            {
                if (!SemiFunc.IsMasterClientOrSingleplayer())
                    return;
                string started = StartingCartRules.AfterLoad(Purchased(__instance), __instance.runStats, Carts.Keys(),
                    line => Plugin.Log.LogInfo("[StartingCart] Save: " + line));
                if (started != null)
                    Plugin.Log.LogInfo($"[StartingCart] Loaded a run that started with the {Carts.ByItemName(started)?.DisplayName ?? started}");
            }
            catch (Exception e)
            {
                Plugin.Log.LogError("[StartingCart] LoadGame postfix: " + e);
            }
        }

        private static IEnumerable<Dictionary<string, int>> Purchased(StatsManager stats)
        {
            yield return stats.itemsPurchased;
            yield return stats.itemsPurchasedTotal;
        }
    }
}
