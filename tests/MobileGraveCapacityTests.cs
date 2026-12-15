using BetterCarts.Core;
using Xunit;

namespace BetterCarts.Tests
{
    public class MobileGraveCapacityTests
    {
        [Theory]
        [InlineData(100000, 100000)]
        [InlineData(26096, 30000)]
        [InlineData(114318, 110000)]
        [InlineData(115000, 120000)]
        [InlineData(0, 20000)]
        [InlineData(-5, 20000)]
        [InlineData(1000000, 200000)]
        [InlineData(int.MaxValue, 200000)]
        public void Values_are_rounded_to_a_step_and_kept_in_range(int value, int expected)
        {
            Assert.Equal(expected, MobileGraveCapacity.Snap(value));
        }

        [Fact]
        public void The_default_is_an_allowed_value()
        {
            Assert.Equal(MobileGraveCapacity.Default, MobileGraveCapacity.Snap(MobileGraveCapacity.Default));
        }
    }
}
