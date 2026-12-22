using System;
using BepInEx;
using BepInEx.Logging;
using HarmonyLib;
using UnityEngine;

namespace BetterCarts
{
    [BepInPlugin(PluginGuid, PluginName, PluginVersion)]
    [BepInDependency("REPOLib", BepInDependency.DependencyFlags.HardDependency)]
    public class Plugin : BaseUnityPlugin
    {
        public const string PluginGuid = "BetterCarts";
        public const string PluginName = "BetterCarts";
        public const string PluginVersion = "0.2.0";

        internal static ManualLogSource Log;

        private void Awake()
        {
            Log = Logger;
            CartConfig.Bind(Config);
            ApplyPatches(new Harmony(PluginGuid));

            // Runner: retries building the carts until the game's resources are loaded, plus the debug spawn key.
            var runner = new GameObject("BetterCarts.Runner") { hideFlags = HideFlags.HideAndDontSave };
            DontDestroyOnLoad(runner);
            runner.AddComponent<CartRunner>();

            // First attempt right away: registering before REPOLib's RunStartStats postfix is the normal path.
            CartRunner.TryBuild("Awake");
            Log.LogInfo($"{PluginName} {PluginVersion} loaded");
        }

        /// <summary>Each patch class on its own: a failed one is logged and the rest still works.</summary>
        private static void ApplyPatches(Harmony harmony)
        {
            int ok = 0, failed = 0;
            foreach (var type in new[] { typeof(StartingCartPatches), typeof(OrbBoxPatches) })
            {
                try
                {
                    harmony.PatchAll(type);
                    ok++;
                }
                catch (Exception e)
                {
                    failed++;
                    Log.LogError($"Patch {type.Name} failed: {e}");
                }
            }
            Log.LogInfo($"Patches: {ok} OK, {failed} failed");
        }
    }
}
