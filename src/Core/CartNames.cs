namespace BetterCarts.Core
{
    /// <summary>
    /// Item names and run markers of the carts. They are saved with runs and used as network prefab ids:
    /// <b>never change them</b> (the tests pin them).
    /// </summary>
    public static class CartNames
    {
        /// <summary>The game's normal starting cart, the C.A.R.T.</summary>
        public const string Standard = "Item Cart Medium";

        public const string Tall = "Item Cart Tall";
        public const string Long = "Item Cart Long";
        public const string BigBoii = "Item Cart BigBoii";
        public const string MobileGrave = "Item Cart Mobile Grave";

        /// <summary>runStats keys saved with runs that started with the cart.</summary>
        public const string TallMarker = "BetterCartsStartTall";
        public const string LongMarker = "BetterCartsStartLong";
        public const string BigBoiiMarker = "BetterCartsStartBigBoii";
        public const string MobileGraveMarker = "BetterCartsStartMobileGrave";
    }
}
