using System.Collections.Generic;
using BetterCarts.Core;
using Xunit;

namespace BetterCarts.Tests
{
    public class ConfigMigrationTests
    {
        /// <summary>The orphaned entries of the dev profile's BetterCarts.cfg on 2026-12-15.</summary>
        private static Dictionary<(string, string), string> DevProfile() => new()
        {
            [("BigBoiiCart", "Enabled")] = "true",
            [("BigBoiiCart", "PriceMultiplier")] = "2",
            [("BigBoiiCart", "MaxInShop")] = "0",
            [("BigBoiiShinyCart", "Enabled")] = "true",
            [("BigBoiiShinyCart", "PriceMultiplier")] = "2",
            [("BigBoiiShinyCart", "MaxInShop")] = "0",
            [("Debug", "Enabled")] = "true",
            [("Debug", "SpawnLongKey")] = "F8",
            [("Debug", "SpawnKey")] = "F7",
            [("Debug", "SpawnBigBoiiShinyKey")] = "F10",
            [("General", "StartingCart")] = "TallCart, BigBoiiShinyCart",
            [("MobileGraveCart", "Capacity")] = "5421",
            [("TallCart", "PriceMultiplier")] = "1.5",
            [("SomeOtherSection", "Key")] = "kept",
        };

        [Fact]
        public void Old_sections_move_to_the_numbered_ones()
        {
            var orphans = DevProfile();

            ConfigMigration.Migrate(orphans);

            Assert.Equal("true", orphans[(ConfigMigration.Debug, "Enabled")]);
            Assert.Equal("F8", orphans[(ConfigMigration.Debug, "SpawnLongKey")]);
            Assert.Equal("2", orphans[(ConfigMigration.BigBoii, "PriceMultiplier")]);
            Assert.Equal("5421", orphans[(ConfigMigration.MobileGrave, "Capacity")]);
            Assert.Equal("1.5", orphans[(ConfigMigration.Tall, "PriceMultiplier")]);
            Assert.Equal("TallCart, BigBoiiCart", orphans[(ConfigMigration.General, "StartingCart")]);
        }

        [Fact]
        public void The_SHINY_BIG_BOII_and_dead_keys_are_removed_and_nothing_old_stays()
        {
            var orphans = DevProfile();

            ConfigMigration.Migrate(orphans);

            foreach (var (section, key) in orphans.Keys)
            {
                Assert.False(ConfigMigration.Sections.ContainsKey(section), $"[{section}] {key} left behind");
                Assert.NotEqual("SpawnKey", key);
                Assert.NotEqual("SpawnBigBoiiShinyKey", key);
            }
            Assert.Equal("kept", orphans[("SomeOtherSection", "Key")]);
            Assert.Equal(9, orphans.Count);     // 14 - 3 SHINY - 2 dead keys
        }

        [Fact]
        public void A_value_already_in_the_new_section_wins()
        {
            var orphans = new Dictionary<(string, string), string>
            {
                [("TallCart", "Enabled")] = "false",
                [(ConfigMigration.Tall, "Enabled")] = "true",
            };

            ConfigMigration.Migrate(orphans);

            Assert.Equal("true", orphans[(ConfigMigration.Tall, "Enabled")]);
            Assert.Single(orphans);
        }

        [Fact]
        public void A_new_config_has_nothing_to_migrate()
        {
            Assert.Empty(ConfigMigration.Migrate(new Dictionary<(string, string), string>()));
        }

        [Theory]
        [InlineData("BigBoiiShinyCart", "BigBoiiCart")]
        [InlineData("BigBoiiCart, BigBoiiShinyCart", "BigBoiiCart")]
        [InlineData("TallCart,BigBoiiShinyCart", "TallCart, BigBoiiCart")]
        [InlineData("LongCart", "LongCart")]
        [InlineData("Standard", "Standard")]
        public void Old_starting_cart_values_are_fixed(string raw, string expected)
        {
            Assert.Equal(expected, ConfigMigration.FixStartingCart(raw));
        }

        [Fact]
        public void Numbered_sections_sort_in_cart_order()
        {
            var sections = new List<string>
            {
                ConfigMigration.Debug, ConfigMigration.MobileGrave, ConfigMigration.BigBoii,
                ConfigMigration.Long, ConfigMigration.Tall, ConfigMigration.General,
            };
            sections.Sort(System.StringComparer.Ordinal);

            Assert.Equal(new[]
            {
                ConfigMigration.General, ConfigMigration.Tall, ConfigMigration.Long, ConfigMigration.BigBoii,
                ConfigMigration.MobileGrave, ConfigMigration.Debug,
            }, sections);
        }
    }
}
