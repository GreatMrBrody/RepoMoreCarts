# BetterCarts

A [BepInEx](https://github.com/BepInEx/BepInEx) mod for **R.E.P.O.**: new carts in the shop (TALL, LONG and BIG BOII C.A.R.T.,
MOBILE GRAVE) and a choice of the starting cart.

![The four carts in the shop: TALL, BIG BOII, LONG and MOBILE GRAVE](screenshots/carts-in-shop.png)

The player-facing description is in [thunderstore/README.md](thunderstore/README.md).

## Building

Requirements: a recent .NET SDK, R.E.P.O. installed, and a Thunderstore Mod Manager profile `BetterCarts-dev` with
BepInExPack and REPOLib.

1. Check the paths at the top of `BetterCarts.csproj`:
   - `GamePath` – the game folder (default Steam locations are tried),
   - `ProfilePath` – the Mod Manager profile that provides BepInEx and REPOLib. The built DLL is also copied there.
2. Build: `dotnet build BetterCarts.csproj -c Release` (add `-p:NoDeploy=true` to skip the copy into the profile)
3. Unit tests: `dotnet test tests` (the game API tests read `Assembly-CSharp.dll`; set `REPO_GAME_PATH` if the game is
   elsewhere, without the game they are skipped)
4. Thunderstore package: `.\build.ps1` → `dist\BetterCarts-<version>.zip`

## How the carts are made

No asset bundle. At start the game's cart prefab (`Items/Item Cart Medium`, for the MOBILE GRAVE `Items/Item Cart Small`) is
cloned below an inactive holder, its body mesh is swapped for one from `assets/*.bcmesh` (embedded in the DLL, same material
and UV atlas as the game), the colliders are adapted, and the item is registered with REPOLib. Textures are recoloured at
runtime from the game's own (the panel colours of LONG and TALL, the padding of the BIG BOII, the name labels). The MOBILE GRAVE has its own model and textures
(`blender/mobileGrave`, `src/GothicLook.cs`).

Meshes are edited in Blender and exported with `blender/export_mesh.ps1`. The `.blend` files are not in this repository:
they contain the game's own models and textures. The scripts in `blender/` and `tools/` show how the exported meshes were
made from the game's C.A.R.T.

## Project layout

| Path | Contents |
|---|---|
| `src/Core` | Pure logic without game dependencies: item names and run markers, starting cart rules |
| `src/CartVariant.cs` | Cloning the prefab, the item and the REPOLib registration, shared by every cart |
| `src/TallCart.cs`, `LongCart.cs`, `BigBoiiCart.cs`, `MobileGraveCart.cs` | Mesh and collider changes of each cart |
| `src/StartingCartPatches.cs` | `StatsManager.RunStartStats` / `LoadGame` patches for the starting cart |
| `src/OrbBoxPatches.cs` | MOBILE GRAVE: the hatch takes only orbs, the value screen counts them |
| `src/CartRunner.cs` | Retries the build until the game's resources are loaded; debug keys |
| `assets` | Exported meshes, material values, label mask |
| `blender`, `tools` | Scripts that produce `assets` (the Blender files themselves are not included) |
| `tests` | xUnit tests of `src/Core` and of the game API the patches use |
| `thunderstore` | Package manifest, icon, README and changelog |

## License

[MIT](LICENSE). The font Black Ops One in `tools/fonts` (used for the names and dollar signs on the carts) is under the SIL Open Font License,
see `tools/fonts/OFL-BlackOpsOne.txt`.
