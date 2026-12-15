using BetterCarts.Core;
using Xunit;

namespace BetterCarts.Tests
{
    public class ShopShrinkTests
    {
        [Fact]
        public void Shrinks_as_soon_as_it_is_in_the_zone()
        {
            float outside = 0.7f;
            Assert.True(ShopShrink.WantShrunk(inZone: true, shrunk: false, dt: 0.25f, ref outside));
            Assert.Equal(0f, outside);
        }

        [Fact]
        public void Grows_back_only_after_the_delay_out_of_the_zone()
        {
            float outside = 0f;
            bool shrunk = true;
            int checks = 0;
            while (shrunk)
            {
                shrunk = ShopShrink.WantShrunk(inZone: false, shrunk: true, dt: 0.25f, ref outside);
                checks++;
            }
            Assert.Equal(4, checks);     // 4 × 0.25 s = GrowDelay 1 s
        }

        [Fact]
        public void Stepping_back_into_the_zone_resets_the_delay()
        {
            float outside = 0f;
            ShopShrink.WantShrunk(false, true, 0.75f, ref outside);
            Assert.True(ShopShrink.WantShrunk(true, true, 0.25f, ref outside));
            Assert.True(ShopShrink.WantShrunk(false, true, 0.75f, ref outside));
        }

        [Fact]
        public void A_full_size_cart_out_of_the_zone_stays_full_size()
        {
            float outside = 0f;
            Assert.False(ShopShrink.WantShrunk(false, false, 0.25f, ref outside));
        }

        [Fact]
        public void The_size_reaches_the_target_in_the_duration_and_stops_there()
        {
            float f = 1f;
            for (int i = 0; i < 30; i++)
                f = ShopShrink.Step(f, shrunk: true, dt: ShopShrink.Duration / 30f);
            Assert.Equal(ShopShrink.Factor, f, 4);
            Assert.Equal(ShopShrink.Factor, ShopShrink.Step(f, true, 1f));
            Assert.Equal(1f, ShopShrink.Step(f, false, 10f));
        }
    }
}
