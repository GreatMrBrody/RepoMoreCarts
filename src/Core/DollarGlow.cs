namespace BetterCarts.Core
{
    /// <summary>
    /// How brightly the three dollar signs of the BIG BOII glow for the value of the loot in the cart. A sign warms up a little on the
    /// way to its limit and lights up fully when the limit is reached.
    /// </summary>
    public static class DollarGlow
    {
        /// <summary>Value at which the 1st, 2nd and 3rd sign (left to right) is fully lit.</summary>
        public static readonly int[] Limits = { 30000, 60000, 100000 };

        /// <summary>Glow just below the limit; 1 = fully lit.</summary>
        public const float WarmUp = 0.3f;

        public static float Level(int sign, int value)
        {
            int limit = Limits[sign], from = sign == 0 ? 0 : Limits[sign - 1];
            if (value >= limit)
                return 1f;
            return value <= from ? 0f : WarmUp * (value - from) / (limit - from);
        }

        public static bool AllLit(int value) => value >= Limits[Limits.Length - 1];
    }
}
