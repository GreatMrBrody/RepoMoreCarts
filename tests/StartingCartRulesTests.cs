using System.Collections.Generic;
using BetterCarts.Core;
using Xunit;

namespace BetterCarts.Tests
{
    public class StartingCartRulesTests
    {
        private static readonly CartKey Tall = new CartKey(CartNames.Tall, CartNames.TallMarker);
        private static readonly CartKey Long = new CartKey(CartNames.Long, CartNames.LongMarker);
        private static readonly CartKey BigBoii = new CartKey(CartNames.BigBoii, CartNames.BigBoiiMarker);
        private static readonly CartKey MobileGrave = new CartKey(CartNames.MobileGrave, CartNames.MobileGraveMarker);
        private static readonly CartKey[] All = { Tall, Long, BigBoii, MobileGrave };

        private static Dictionary<string, int> Standard() => new Dictionary<string, int> { [CartNames.Standard] = 1 };

        [Fact]
        public void Item_names_and_markers_never_change()
        {
            // saved with runs and used as network prefab ids; GuardianAngel reads the markers too
            Assert.Equal("Item Cart Tall", CartNames.Tall);
            Assert.Equal("Item Cart Long", CartNames.Long);
            Assert.Equal("Item Cart BigBoii", CartNames.BigBoii);
            Assert.Equal("Item Cart Mobile Grave", CartNames.MobileGrave);
            Assert.Equal("BetterCartsStartTall", CartNames.TallMarker);
            Assert.Equal("BetterCartsStartLong", CartNames.LongMarker);
            Assert.Equal("BetterCartsStartBigBoii", CartNames.BigBoiiMarker);
            Assert.Equal("BetterCartsStartMobileGrave", CartNames.MobileGraveMarker);
        }

        [Theory]
        [InlineData(StartingCartType.Standard, new string[0])]
        [InlineData(StartingCartType.LongCart, new[] { CartNames.Long })]
        [InlineData(StartingCartType.BigBoiiCart, new[] { CartNames.BigBoii })]
        [InlineData(StartingCartType.BigBoiiCart | StartingCartType.TallCart, new[] { CartNames.Tall, CartNames.BigBoii })]
        public void Chosen_items_follow_the_flags(StartingCartType type, string[] expected)
        {
            Assert.Equal(expected, StartingCartRules.ChosenItems(type));
        }

        [Fact]
        public void A_new_run_swaps_the_CART_for_the_chosen_carts_and_marks_the_run()
        {
            var purchased = Standard();
            var total = Standard();
            var runStats = new Dictionary<string, int>();

            StartingCartRules.ApplyRunStart(new[] { purchased, total }, runStats, new[] { Long, BigBoii });

            foreach (var dict in new[] { purchased, total })
            {
                Assert.False(dict.ContainsKey(CartNames.Standard));
                Assert.Equal(1, dict[CartNames.Long]);
                Assert.Equal(1, dict[CartNames.BigBoii]);
            }
            Assert.Equal(1, runStats[CartNames.LongMarker]);
            Assert.Equal(1, runStats[CartNames.BigBoiiMarker]);
        }

        [Fact]
        public void An_old_save_without_a_marker_loads_with_the_CART()
        {
            var purchased = Standard();
            var runStats = new Dictionary<string, int>();
            StartingCartRules.BeforeLoad(new[] { purchased }, runStats, All);
            Assert.Empty(purchased);

            // the save has no cart entry (value 0 is not saved) -> the game default comes back
            string started = StartingCartRules.AfterLoad(new[] { purchased }, runStats, All);

            Assert.Null(started);
            Assert.Equal(1, purchased[CartNames.Standard]);
        }

        [Fact]
        public void A_save_keeps_its_own_CART_count()
        {
            var purchased = Standard();
            var runStats = new Dictionary<string, int>();
            StartingCartRules.BeforeLoad(new[] { purchased }, runStats, All);
            purchased[CartNames.Standard] = 3;     // merged from the save

            StartingCartRules.AfterLoad(new[] { purchased }, runStats, All);

            Assert.Equal(3, purchased[CartNames.Standard]);
        }

        [Fact]
        public void A_run_started_with_a_mod_cart_gets_no_extra_CART()
        {
            // RunStartStats of the current config put in a TALL; the save is a run that started with a LONG
            var purchased = new Dictionary<string, int> { [CartNames.Tall] = 1 };
            var runStats = new Dictionary<string, int> { [CartNames.TallMarker] = 1 };
            StartingCartRules.BeforeLoad(new[] { purchased }, runStats, All);
            Assert.Empty(purchased);
            Assert.Empty(runStats);
            purchased[CartNames.Long] = 1;
            runStats[CartNames.LongMarker] = 1;

            string started = StartingCartRules.AfterLoad(new[] { purchased }, runStats, All);

            Assert.Equal(CartNames.Long, started);
            Assert.False(purchased.ContainsKey(CartNames.Standard));
            Assert.Equal(1, purchased[CartNames.Long]);
        }

        [Fact]
        public void The_SHINY_BIG_BOII_of_old_saves_becomes_the_BIG_BOII()
        {
            var purchased = new Dictionary<string, int> { ["Item Cart BigBoii Shiny"] = 1, [CartNames.BigBoii] = 1 };
            var runStats = new Dictionary<string, int> { ["BetterCartsStartBigBoiiShiny"] = 1 };
            var log = new List<string>();

            string started = StartingCartRules.AfterLoad(new[] { purchased }, runStats, All, log.Add);

            Assert.Equal(CartNames.BigBoii, started);
            Assert.Equal(2, purchased[CartNames.BigBoii]);
            Assert.False(purchased.ContainsKey("Item Cart BigBoii Shiny"));
            Assert.True(runStats.ContainsKey(CartNames.BigBoiiMarker));
            Assert.Equal(2, log.Count);
        }
    }
}
