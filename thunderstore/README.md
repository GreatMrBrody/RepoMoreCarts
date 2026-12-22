# BetterCarts

More room for loot. BetterCarts adds four carts to the shop and lets you choose the cart the team starts a run with.

![The four carts in the shop: TALL, BIG BOII, LONG and MOBILE GRAVE](https://raw.githubusercontent.com/GreatMrBrody/RepoMoreCarts/main/screenshots/carts-in-shop.png)

## Carts

| Cart | What it is | Price |
|---|---|---|
| **TALL C.A.R.T.** | The C.A.R.T. with higher walls: more loot stays inside. Petrol blue, like a shipping container. | 1.5 × C.A.R.T. |
| **LONG C.A.R.T.** | The C.A.R.T. made 35 % longer. Yellow, with a striped bumper. | 1.5 × C.A.R.T. |
| **BIG BOII C.A.R.T.** | Long like the LONG, walls like the TALL, shiny, with champagne gold padding and gold dollar signs on the sides that light up at $30K, $60K and $100K of loot. | 3 × C.A.R.T. |
| **MOBILE GRAVE** | A dark gothic Pocket C.A.R.T. (fits in your inventory) with a hatch that swallows monster orbs and keeps their value. Holds $50,000 of orbs by default (configurable). Other loot just rides on top. | 3 × C.A.R.T. |

The LONG and BIG BOII shrink to 75 % while they stand in the shop's extraction zone, so the extraction tube fits
over them; they grow back when pushed out.

The carts work like the game's own: value screen, handle, sounds, extraction. The MOBILE GRAVE's screen shows the loose loot
plus the orbs in the hatch. When an orb would not fit any more, the hatch stays shut and the
screen shows a red FULL.

## Starting cart

`StartingCart` (section `1. General`) chooses what the team gets at the start of a new run: `Standard` (the game's C.A.R.T., default), `TallCart`,
`LongCart` or `BigBoiiCart`. Several can be combined, e.g. `LongCart, BigBoiiCart`. Only the host's setting counts,
and only for new runs: a loaded save keeps the carts it had. Saves made without the mod load as before.

## Config

Every cart has its own section, in this order: `2. TALL C.A.R.T.`, `3. LONG C.A.R.T.`, `4. BIG BOII C.A.R.T.`,
`5. MOBILE GRAVE`:

- `Enabled` – sell the cart in the shop (needs a game restart),
- `PriceMultiplier` – price relative to the C.A.R.T.,
- `MaxInShop` – how many can be in the shop at once (default 1, 0 = like the C.A.R.T.),
- `Capacity` (MOBILE GRAVE only) – the total orb value the MOBILE GRAVE holds: $20,000 to $200,000 in steps of $10,000
  (default $50,000). Changes apply right away; only the host's setting counts.

## Multiplayer

**Every player needs the mod**: the carts are new network objects.

## Credits

The lettering and the dollar signs on the carts use the font Black Ops One, Copyright 2022 The Black-Ops Project Authors (SIL Open Font License 1.1).
