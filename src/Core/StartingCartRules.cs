using System;
using System.Collections.Generic;

namespace BetterCarts.Core
{
    /// <summary>A cart of the mod as the starting-cart rules see it.</summary>
    public readonly struct CartKey
    {
        public readonly string ItemName;
        public readonly string StartMarker;

        public CartKey(string itemName, string startMarker)
        {
            ItemName = itemName;
            StartMarker = startMarker;
        }
    }

    /// <summary>
    /// [General] StartingCart without the game: which carts a new run gets and how a save is loaded.
    ///
    /// The game gives the starting C.A.R.T. in StatsManager.RunStartStats (itemsPurchased and itemsPurchasedTotal
    /// ["Item Cart Medium"] = 1). With carts of this mod that entry is swapped for them and the run is marked in runStats.
    /// StatsManager.LoadGame only MERGES the saved values into those dictionaries, and entries with value 0 are not saved.
    /// So before loading the starting carts and markers are removed (<see cref="BeforeLoad"/>) and after loading the
    /// game's C.A.R.T. = 1 is put back only for runs without a marker (<see cref="AfterLoad"/>).
    /// </summary>
    public static class StartingCartRules
    {
        /// <summary>Old item name -> current one. The SHINY BIG BOII became the BIG BOII on 2026-12-04.</summary>
        public static readonly (string Old, string New)[] RenamedItems =
        {
            ("Item Cart BigBoii Shiny", CartNames.BigBoii),
        };

        /// <summary>Old start marker -> current one.</summary>
        public static readonly (string Old, string New)[] RenamedMarkers =
        {
            ("BetterCartsStartBigBoiiShiny", CartNames.BigBoiiMarker),
        };

        /// <summary>Item names of the mod's carts chosen in a (combined) StartingCart value, in a fixed order.</summary>
        public static List<string> ChosenItems(StartingCartType type)
        {
            var list = new List<string>();
            if ((type & StartingCartType.TallCart) != 0) list.Add(CartNames.Tall);
            if ((type & StartingCartType.LongCart) != 0) list.Add(CartNames.Long);
            if ((type & StartingCartType.BigBoiiCart) != 0) list.Add(CartNames.BigBoii);
            return list;
        }

        /// <summary>A new run: the standard C.A.R.T. is replaced by <paramref name="available"/> (must not be empty).</summary>
        public static void ApplyRunStart(IEnumerable<Dictionary<string, int>> purchased, Dictionary<string, int> runStats,
            IReadOnlyList<CartKey> available)
        {
            if (available.Count == 0)
                throw new ArgumentException("no cart available", nameof(available));
            foreach (var dict in purchased)
            {
                dict.Remove(CartNames.Standard);
                foreach (var cart in available)
                    dict[cart.ItemName] = 1;
            }
            foreach (var cart in available)
                runStats[cart.StartMarker] = 1;
        }

        /// <summary>Before StatsManager.LoadGame: removes the starting carts and markers RunStartStats put in.</summary>
        public static void BeforeLoad(IEnumerable<Dictionary<string, int>> purchased, Dictionary<string, int> runStats,
            IEnumerable<CartKey> all)
        {
            var carts = new List<CartKey>(all);
            foreach (var dict in purchased)
            {
                dict.Remove(CartNames.Standard);
                foreach (var cart in carts)
                    dict.Remove(cart.ItemName);
                foreach (var (old, _) in RenamedItems)
                    dict.Remove(old);
            }
            foreach (var cart in carts)
                runStats.Remove(cart.StartMarker);
            foreach (var (old, _) in RenamedMarkers)
                runStats.Remove(old);
        }

        /// <summary>
        /// After StatsManager.LoadGame: renamed carts and markers are moved to the current names; a run without a marker
        /// gets the game's C.A.R.T. = 1 unless the save has its own value. Returns the item name of the first mod cart
        /// the run started with, or null. <paramref name="log"/> gets one line per renamed entry.
        /// </summary>
        public static string AfterLoad(IEnumerable<Dictionary<string, int>> purchased, Dictionary<string, int> runStats,
            IEnumerable<CartKey> all, Action<string> log = null)
        {
            var dicts = new List<Dictionary<string, int>>(purchased);
            foreach (var dict in dicts)
                Merge(dict, RenamedItems, log);
            Merge(runStats, RenamedMarkers, log);
            foreach (var cart in all)
                if (runStats.ContainsKey(cart.StartMarker))
                    return cart.ItemName;
            foreach (var dict in dicts)
                if (!dict.ContainsKey(CartNames.Standard))
                    dict[CartNames.Standard] = 1;
            return null;
        }

        private static void Merge(Dictionary<string, int> dict, (string Old, string New)[] renamed, Action<string> log)
        {
            foreach (var (old, now) in renamed)
            {
                if (!dict.TryGetValue(old, out int count))
                    continue;
                dict.Remove(old);
                dict.TryGetValue(now, out int existing);
                dict[now] = existing + count;
                log?.Invoke($"'{old}' x{count} -> '{now}'");
            }
        }
    }
}
