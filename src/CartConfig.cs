using System.Collections.Generic;
using BetterCarts.Core;
using BepInEx.Configuration;
using UnityEngine;

namespace BetterCarts
{
    /// <summary>Settings shared by every cart of the mod, one config section per cart.</summary>
    internal sealed class CartVariantConfig
    {
        public readonly ConfigEntry<bool> Enabled;
        public readonly ConfigEntry<float> PriceMultiplier;
        public readonly ConfigEntry<int> MaxInShop;

        public CartVariantConfig(ConfigFile config, string section, string displayName, string what, float price = 1.5f,
            int maxInShop = 1)
        {
            Enabled = config.Bind(section, "Enabled", true,
                $"Sell the {displayName} in the shop ({what}). Needs a game restart. All players need the mod.");
            PriceMultiplier = config.Bind(section, "PriceMultiplier", price,
                new ConfigDescription("Price relative to the normal C.A.R.T.", new AcceptableValueRange<float>(0.1f, 10f)));
            MaxInShop = config.Bind(section, "MaxInShop", maxInShop,
                new ConfigDescription("How many can be in the shop at once. 0 = same as the normal C.A.R.T.",
                    new AcceptableValueRange<int>(0, 10)));
        }
    }

    internal static class CartConfig
    {
        public static ConfigEntry<StartingCartType> StartingCart;
        public static CartVariantConfig Tall;
        public static CartVariantConfig Long;
        public static CartVariantConfig BigBoii;
        public static CartVariantConfig MobileGrave;
        public static ConfigEntry<int> MobileGraveCapacity;
        public static ConfigEntry<bool> DebugEnabled;
        public static ConfigEntry<KeyboardShortcut> DebugSpawnTallKey;
        public static ConfigEntry<KeyboardShortcut> DebugSpawnLongKey;
        public static ConfigEntry<KeyboardShortcut> DebugSpawnBigBoiiKey;
        public static ConfigEntry<KeyboardShortcut> DebugSpawnMobileGraveKey;
        public static ConfigEntry<KeyboardShortcut> DebugSpawnOrbKey;

        /// <summary>Puts Capacity on a whole step (the change is saved; setting the same value raises no event).</summary>
        private static void SnapCapacity()
        {
            int snapped = Core.MobileGraveCapacity.Snap(MobileGraveCapacity.Value);
            if (snapped != MobileGraveCapacity.Value)
                MobileGraveCapacity.Value = snapped;
        }

        /// <summary>
        /// Settings from before the numbered sections (see <see cref="ConfigMigration"/>): BepInEx keeps values of unbound
        /// settings in OrphanedEntries (private, publicized); they are moved there before binding, so Bind picks them up.
        /// </summary>
        private static void MigrateOldSections(ConfigFile config)
        {
            var bepinex = config.OrphanedEntries;
            var orphans = new Dictionary<(string Section, string Key), string>();
            foreach (var kv in bepinex)
                orphans[(kv.Key.Section, kv.Key.Key)] = kv.Value;
            var log = ConfigMigration.Migrate(orphans);
            if (log.Count == 0)
                return;
            bepinex.Clear();
            foreach (var kv in orphans)
                bepinex[new ConfigDefinition(kv.Key.Section, kv.Key.Key)] = kv.Value;
            foreach (var line in log)
                Plugin.Log.LogInfo("[Config] " + line);
        }

        public static void Bind(ConfigFile config)
        {
            MigrateOldSections(config);
            StartingCart = config.Bind(ConfigMigration.General, "StartingCart", StartingCartType.Standard,
                "The cart(s) the team gets at the start of a new run (first level). " +
                "Standard = the game's normal C.A.R.T., TallCart = TALL C.A.R.T., LongCart = LONG C.A.R.T., " +
                "BigBoiiCart = BIG BOII C.A.R.T. " +
                "Several of the mod's carts can be combined, separated by commas (e.g. LongCart, BigBoiiCart); " +
                "they spawn in the truck's cart places, as many as there are. A chosen cart must be enabled in its section. " +
                "Only the host's setting counts. Applies to new runs; a loaded save keeps the carts it had.");
            Tall = new CartVariantConfig(config, ConfigMigration.Tall, "TALL C.A.R.T.", "a C.A.R.T. with higher walls");
            Long = new CartVariantConfig(config, ConfigMigration.Long, "LONG C.A.R.T.", "a longer C.A.R.T.");
            BigBoii = new CartVariantConfig(config, ConfigMigration.BigBoii, "BIG BOII C.A.R.T.",
                "long like the LONG and with the walls of the TALL C.A.R.T., shiny with gold padding", 3f);
            MobileGrave = new CartVariantConfig(config, ConfigMigration.MobileGrave, "MOBILE GRAVE",
                "a Pocket C.A.R.T. that stores monster orbs like the Hauler", 3f);
            MobileGraveCapacity = config.Bind(ConfigMigration.MobileGrave, "Capacity", Core.MobileGraveCapacity.Default,
                new ConfigDescription(
                    $"Total orb value ($) the MOBILE GRAVE can hold, {Core.MobileGraveCapacity.Min}-{Core.MobileGraveCapacity.Max} " +
                    $"in steps of {Core.MobileGraveCapacity.Step} (other values are rounded). Applies right away. " +
                    "Only the host's setting counts.",
                    new AcceptableValueRange<int>(Core.MobileGraveCapacity.Min, Core.MobileGraveCapacity.Max),
                    "REPOConfigStep=" + Core.MobileGraveCapacity.Step));
            SnapCapacity();
            MobileGraveCapacity.SettingChanged += (_, __) => SnapCapacity();
            DebugEnabled = config.Bind(ConfigMigration.Debug, "Enabled", false,
                "Debug keys for testing (host only).");
            DebugSpawnTallKey = config.Bind(ConfigMigration.Debug, "SpawnTallKey", new KeyboardShortcut(KeyCode.F6),
                "Spawns a TALL C.A.R.T. in front of you (host only, Debug Enabled must be true).");
            DebugSpawnLongKey = config.Bind(ConfigMigration.Debug, "SpawnLongKey", new KeyboardShortcut(KeyCode.F8),
                "Spawns a LONG C.A.R.T. in front of you (host only, Debug Enabled must be true).");
            DebugSpawnBigBoiiKey = config.Bind(ConfigMigration.Debug, "SpawnBigBoiiKey", new KeyboardShortcut(KeyCode.F9),
                "Spawns a BIG BOII C.A.R.T. in front of you (host only, Debug Enabled must be true).");
            DebugSpawnMobileGraveKey = config.Bind(ConfigMigration.Debug, "SpawnMobileGraveKey", new KeyboardShortcut(KeyCode.F7),
                "Spawns a MOBILE GRAVE in front of you (host only, Debug Enabled must be true).");
            DebugSpawnOrbKey = config.Bind(ConfigMigration.Debug, "SpawnOrbKey", new KeyboardShortcut(KeyCode.F10),
                "Spawns an enemy orb of random size (small / medium / big) in front of you, like a killed monster drops " +
                "(host only, in a level, Debug Enabled must be true). For testing the MOBILE GRAVE.");
            config.Save();      // without the moved and removed old settings
        }
    }
}
