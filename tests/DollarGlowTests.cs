using BetterCarts.Core;
using Xunit;

namespace BetterCarts.Tests
{
    public class DollarGlowTests
    {
        private static int Lit(int value)
        {
            int n = 0;
            for (int i = 0; i < 3; i++)
                if (DollarGlow.Level(i, value) >= 1f) n++;
            return n;
        }

        [Theory]
        [InlineData(0, 0)]
        [InlineData(29999, 0)]
        [InlineData(30000, 1)]
        [InlineData(59999, 1)]
        [InlineData(60000, 2)]
        [InlineData(99999, 2)]
        [InlineData(100000, 3)]
        [InlineData(2000000, 3)]
        public void Signs_light_up_at_30K_60K_and_100K(int value, int lit)
        {
            Assert.Equal(lit, Lit(value));
            Assert.Equal(lit == 3, DollarGlow.AllLit(value));
        }

        [Fact]
        public void An_empty_cart_does_not_glow()
        {
            for (int i = 0; i < 3; i++)
                Assert.Equal(0f, DollarGlow.Level(i, 0));
        }

        [Fact]
        public void Only_the_next_sign_warms_up_and_stays_clearly_darker_than_a_lit_one()
        {
            Assert.Equal(0.15f, DollarGlow.Level(1, 45000), 3);
            Assert.Equal(0f, DollarGlow.Level(2, 45000));
            for (int v = 0; v < 110000; v += 500)
                for (int i = 0; i < 3; i++)
                {
                    float level = DollarGlow.Level(i, v);
                    Assert.True(level >= 0f && level <= DollarGlow.WarmUp || level == 1f);
                    Assert.True(DollarGlow.Level(i, v + 500) >= level);
                }
        }
    }
}
