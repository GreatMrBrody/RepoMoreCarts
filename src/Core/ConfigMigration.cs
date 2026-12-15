using System.Collections.Generic;
using System.Linq;

namespace BetterCarts.Core
{
    /// <summary>
    /// Config sections and moving old settings to them. BepInEx writes sections in alphabetical order, so they are
    /// numbered to keep the carts together; settings from before 2026-12-15 (sections without numbers, the dead SHINY BIG
    /// BOII) are read from the file's orphaned entries before binding.
    /// </summary>
    public static class ConfigMigration
    {
        public const string General = "1. General";
        public const string Tall = "2. TALL C.A.R.T.";
        public const string Long = "3. LONG C.A.R.T.";
        public const string BigBoii = "4. BIG BOII C.A.R.T.";
        public const string MobileGrave = "5. MOBILE GRAVE";
        public const string Debug = "6. Debug";

        /// <summary>Old section → new one; null = the section is gone.</summary>
        public static readonly IReadOnlyDictionary<string, string> Sections = new Dictionary<string, string>
        {
            ["General"] = General,
            ["TallCart"] = Tall,
            ["LongCart"] = Long,
            ["BigBoiiCart"] = BigBoii,
            ["MobileGraveCart"] = MobileGrave,
            ["Debug"] = Debug,
            ["BigBoiiShinyCart"] = null,
        };

        /// <summary>Settings that no longer exist (old section, key).</summary>
        public static readonly (string Section, string Key)[] DeadKeys =
        {
            ("Debug", "SpawnKey"),
            ("Debug", "SpawnBigBoiiShinyKey"),
        };

        /// <summary>
        /// Moves the orphaned entries (section, key) → raw value of old sections to the new sections, drops dead ones and
        /// fixes old StartingCart values. A value already in a new section wins. Returns one line per change.
        /// </summary>
        public static List<string> Migrate(IDictionary<(string Section, string Key), string> orphans)
        {
            var log = new List<string>();
            foreach (var entry in orphans.ToList())
            {
                var (section, key) = entry.Key;
                if (!Sections.TryGetValue(section, out string newSection))
                    continue;
                orphans.Remove(entry.Key);
                if (newSection == null || DeadKeys.Contains((section, key)))
                {
                    log.Add($"[{section}] {key}: removed (no longer used)");
                    continue;
                }
                string value = section == "General" && key == "StartingCart" ? FixStartingCart(entry.Value) : entry.Value;
                if (orphans.ContainsKey((newSection, key)))
                {
                    log.Add($"[{section}] {key}: dropped, [{newSection}] already has a value");
                    continue;
                }
                orphans[(newSection, key)] = value;
                log.Add($"[{section}] {key} = {value} -> [{newSection}]");
            }
            return log;
        }

        /// <summary>"TallCart, BigBoiiShinyCart" → "TallCart, BigBoiiCart" (the SHINY BIG BOII became the BIG BOII).</summary>
        public static string FixStartingCart(string raw)
        {
            var parts = raw.Split(',').Select(p => p.Trim()).Where(p => p.Length > 0)
                .Select(p => p == "BigBoiiShinyCart" ? "BigBoiiCart" : p).Distinct().ToList();
            return parts.Count == 0 ? raw : string.Join(", ", parts);
        }
    }
}
