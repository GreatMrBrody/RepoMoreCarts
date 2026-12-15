namespace BetterCarts.Core
{
    /// <summary>Starting carts; several of the mod's carts can be combined ("LongCart, BigBoiiCart").</summary>
    [System.Flags]
    public enum StartingCartType
    {
        /// <summary>The game's normal starting cart, the C.A.R.T. ("Item Cart Medium").</summary>
        Standard = 0,
        /// <summary>The TALL C.A.R.T. of this mod.</summary>
        TallCart = 1,
        /// <summary>The LONG C.A.R.T. of this mod.</summary>
        LongCart = 2,
        /// <summary>The BIG BOII C.A.R.T. of this mod (long and tall, shiny, gold padding).</summary>
        BigBoiiCart = 4,
        // 8 was BigBoiiShinyCart (the SHINY BIG BOII, merged into the BIG BOII); old configs are fixed by ConfigMigration.
    }
}
