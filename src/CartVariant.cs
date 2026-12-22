using System;
using System.Collections.Generic;
using BetterCarts.Core;
using RepoItems = REPOLib.Modules.Items;
using UnityEngine;
using Object = UnityEngine.Object;

namespace BetterCarts
{
    /// <summary>
    /// A cart of this mod, built at runtime from the game's own C.A.R.T. prefab (no asset bundle) and registered with REPOLib.
    ///
    ///  1. Copy the "Items/Item Cart Medium" prefab below an INACTIVE DontDestroyOnLoad holder (the copy never runs Awake).
    ///     All cart logic stays: PhysGrabCart, value screen, grab handle, In Cart box, sounds, PhotonView.
    ///  2. <see cref="Rebuild"/>: the variant swaps meshes (same material and UV atlas) and adapts the colliders.
    ///  3. Clone the Item ScriptableObject (own name, price), then REPOLib.Items.RegisterItem: network prefab
    ///     "Items/&lt;ItemName&gt;", added to StatsManager.itemDictionary in REPOLib's RunStartStats postfix.
    /// </summary>
    internal abstract class CartVariant
    {
        /// <summary>Resources path of the game prefab this cart is cloned from.</summary>
        protected virtual string TemplatePath => "Items/Item Cart Medium";
        /// <summary>Too long for the shop's extraction tube: shrinks in the extraction zone (<see cref="ShopShrinkCart"/>).</summary>
        protected virtual bool ShrinkInShop => false;
        private static GameObject _holder;

        /// <summary>Item name (key in itemDictionary, itemsPurchased, saves and the network prefab id). Never change it.</summary>
        public abstract string ItemName { get; }
        public abstract string DisplayName { get; }
        protected abstract string Description { get; }
        /// <summary>runStats key saved with runs that started with this cart. Never change it.</summary>
        public abstract string StartMarker { get; }
        public abstract CartVariantConfig Config { get; }

        public CartKey Key => new CartKey(ItemName, StartMarker);
        public Item ItemAsset { get; private set; }
        public bool Registered => ItemAsset != null;
        protected string Tag => "[" + GetType().Name + "]";

        /// <summary>Swaps meshes and adapts colliders of the inactive prefab copy.</summary>
        protected abstract void Rebuild(Transform root);

        /// <summary>Builds and registers the cart once. Throws when something fails (the runner retries later).</summary>
        public void BuildAndRegister()
        {
            if (Registered)
                return;

            var template = Resources.Load<GameObject>(TemplatePath);
            if (template == null)
                throw new InvalidOperationException("template prefab not found: " + TemplatePath);
            var templateAttributes = template.GetComponent<ItemAttributes>();
            if (templateAttributes == null || templateAttributes.item == null)
                throw new InvalidOperationException("template prefab has no ItemAttributes.item");

            if (_holder == null)
            {
                _holder = new GameObject("BetterCarts.ItemPrefabs");
                _holder.SetActive(false);
                Object.DontDestroyOnLoad(_holder);
            }

            var go = Object.Instantiate(template, _holder.transform);
            go.name = ItemName;
            go.transform.localPosition = Vector3.zero;
            go.transform.localRotation = Quaternion.identity;
            try
            {
                Rebuild(go.transform);
                if (ShrinkInShop)
                {
                    go.AddComponent<ShopShrinkCart>();
                    var room = go.GetComponent<RoomVolumeCheck>();
                    Plugin.Log.LogInfo($"{Tag} Shrinks in the shop extraction: PhotonView {go.GetComponent<Photon.Pun.PhotonView>() != null}, " +
                                       (room != null ? $"room check size {room.currentSize:F2} at {room.CheckPosition:F2}" : "no RoomVolumeCheck"));
                }
                var attributes = go.GetComponent<ItemAttributes>();
                attributes.item = CloneItem(templateAttributes.item);

                var prefabRef = RepoItems.RegisterItem(attributes);
                if (prefabRef == null)
                    throw new InvalidOperationException("REPOLib refused to register " + ItemName);
                ItemAsset = attributes.item;
                Plugin.Log.LogInfo($"{Tag} Registered '{ItemName}' (prefab id '{prefabRef.ResourcePath}')");
            }
            catch
            {
                Object.DestroyImmediate(go);
                throw;
            }
        }

        /// <summary>Runs a visual step; when it fails the cart keeps the game's look there and works on.</summary>
        protected void Look(string what, Func<string> step)
        {
            try
            {
                Plugin.Log.LogInfo($"{Tag} {step()}");
            }
            catch (Exception e)
            {
                Plugin.Log.LogError($"{Tag} {what} failed, the cart works without it: {e}");
            }
        }

        /// <summary>The MeshFilter of the direct child "Cart Mesh" (the cart body).</summary>
        protected static MeshFilter BodyFilter(Transform root)
        {
            foreach (Transform child in root)
                if (child.name == "Cart Mesh" && child.GetComponent<MeshFilter>() != null)
                    return child.GetComponent<MeshFilter>();
            throw new InvalidOperationException("template has no 'Cart Mesh' with a MeshFilter");
        }

        private Item CloneItem(Item template)
        {
            var item = Object.Instantiate(template);
            item.name = ItemName;
            item.hideFlags |= HideFlags.DontUnloadUnusedAsset;
            item.status = Item.Status.Finalized;
            item.disabled = false;
            item.itemName = DisplayName;
            item.itemNameLocalized = null;     // otherwise the game shows the localized "C.A.R.T."
            item.description = Description;
            if (Config.MaxInShop.Value > 0)
                item.maxAmountInShop = Config.MaxInShop.Value;

            float k = Mathf.Clamp(Config.PriceMultiplier.Value, 0.1f, 10f);
            var value = ScriptableObject.CreateInstance<Value>();
            value.name = ItemName + " Value";
            value.hideFlags |= HideFlags.DontUnloadUnusedAsset;
            value.valueMin = (template.value != null ? template.value.valueMin : 1000f) * k;
            value.valueMax = (template.value != null ? template.value.valueMax : 1000f) * k;
            item.value = value;
            item.prefab = new PrefabRef();      // filled in by REPOLib

            Plugin.Log.LogInfo($"{Tag} Item '{ItemName}' from '{template.name}': type {item.itemType}, volume {item.itemVolume}, " +
                               $"value {value.valueMin:F0}-{value.valueMax:F0} (x{k:F2}), shop max {item.maxAmountInShop}");
            return item;
        }
    }

    /// <summary>The carts of this mod.</summary>
    internal static class Carts
    {
        public static readonly TallCart Tall = new TallCart();
        public static readonly LongCart Long = new LongCart();
        public static readonly BigBoiiCart BigBoii = new BigBoiiCart();
        public static readonly MobileGraveCart MobileGrave = new MobileGraveCart();
        public static readonly CartVariant[] All = { Tall, Long, BigBoii, MobileGrave };

        /// <summary>The mod's carts chosen in a (combined) StartingCart value (<see cref="StartingCartRules.ChosenItems"/>).</summary>
        public static List<CartVariant> For(StartingCartType type) =>
            StartingCartRules.ChosenItems(type).ConvertAll(ByItemName).FindAll(c => c != null);

        public static CartVariant ByItemName(string itemName) => Array.Find(All, c => c.ItemName == itemName);

        public static IEnumerable<CartKey> Keys()
        {
            foreach (var cart in All)
                yield return cart.Key;
        }
    }
}
