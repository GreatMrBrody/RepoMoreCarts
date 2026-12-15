using System;

namespace BetterCarts.Core
{
    /// <summary>
    /// Long carts in the shop: the extraction tube only fits a ~2 m cart, and what sticks out of it is destroyed. A cart
    /// of this mod that stands in the extraction zone is shrunk to <see cref="Factor"/> and grows back once it has been out of
    /// the zone for <see cref="GrowDelay"/> seconds (so it does not pump at the edge of the zone).
    /// </summary>
    public static class ShopShrink
    {
        /// <summary>Size in the extraction zone: 2.8 m LONG / BIG BOII → 2.1 m, about the C.A.R.T.</summary>
        public const float Factor = 0.75f;
        /// <summary>Seconds a full change (1 ↔ Factor) takes.</summary>
        public const float Duration = 0.3f;
        /// <summary>Seconds out of the zone before the cart grows back.</summary>
        public const float GrowDelay = 1f;

        /// <summary>
        /// Host decision, called regularly: <paramref name="outside"/> is the time spent out of the zone so far (updated).
        /// Returns whether the cart should be shrunk.
        /// </summary>
        public static bool WantShrunk(bool inZone, bool shrunk, float dt, ref float outside)
        {
            if (inZone)
            {
                outside = 0f;
                return true;
            }
            if (!shrunk)
                return false;
            outside += dt;
            return outside < GrowDelay;
        }

        /// <summary>The scale factor after <paramref name="dt"/> seconds of moving towards the target size.</summary>
        public static float Step(float current, bool shrunk, float dt)
        {
            float target = shrunk ? Factor : 1f;
            float speed = (1f - Factor) / Duration;
            float delta = speed * Math.Max(0f, dt);
            if (Math.Abs(target - current) <= delta)
                return target;
            return current + Math.Sign(target - current) * delta;
        }
    }
}
