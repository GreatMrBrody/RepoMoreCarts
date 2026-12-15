using System;

namespace BetterCarts.Core
{
    /// <summary>[MobileGraveCart] Capacity: total orb value ($) the MOBILE GRAVE holds, in steps of <see cref="Step"/>.</summary>
    public static class MobileGraveCapacity
    {
        public const int Min = 20000;
        public const int Max = 200000;
        public const int Step = 10000;
        public const int Default = 50000;

        /// <summary>The nearest allowed value: rounded to a whole step (halves up), then kept in Min..Max.</summary>
        public static int Snap(int value)
        {
            long steps = (long)Math.Floor((double)value / Step + 0.5);
            long snapped = steps * Step;
            return (int)Math.Max(Min, Math.Min(Max, snapped));
        }
    }
}
