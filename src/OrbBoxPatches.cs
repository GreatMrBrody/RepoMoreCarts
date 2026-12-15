using HarmonyLib;

namespace BetterCarts
{
    /// <summary>
    /// The MOBILE GRAVE's box takes only enemy orbs. PhysGrabObjectComponentInsideBoxChecker (the box's detector) fills
    /// cachedTypes in Start from componentTypesToFind and later reports only objects that have one of those components
    /// (HasAnyComponentType, GetComponentInParent). For our box the list becomes just EnemyValuable, so everything else
    /// stays a normal object in the cart. The cart's value screen also counts the box (ValueScreenPrefix).
    ///
    /// Full box: the game opens the hatch for every orb in the box, also for one that would go over valueLimit, and only
    /// then reports "Too full" on the box's own (here hidden) screen. For the MOBILE GRAVE such orbs are dropped from the
    /// list the hatch opens for (ObjectsFoundPostfix, host), and the "Too full" message, which the box sends to every player
    /// (ScreenMessage → ScreenMessageRPC → ScreenMessageLocal), shows a red "FULL" on the cart's screen (ScreenMessagePostfix).
    /// </summary>
    [HarmonyPatch]
    internal static class OrbBoxPatches
    {
        [HarmonyPatch(typeof(ItemValuableBox), nameof(ItemValuableBox.OnObjectsFound))]
        [HarmonyPostfix]
        private static void ObjectsFoundPostfix(ItemValuableBox __instance)
        {
            try
            {
                var tooFull = __instance.tooFullOffenders;
                if (tooFull.Count == 0 || __instance.GetComponent<MobileGraveBox>() == null)
                    return;
                __instance.validObjectsInBox.RemoveAll(o => tooFull.Contains(o));
            }
            catch (System.Exception e)
            {
                Plugin.Log.LogError("[MobileGrave] Objects found: " + e);
            }
        }

        [HarmonyPatch(typeof(ItemValuableBox), nameof(ItemValuableBox.ScreenMessageLocal))]
        [HarmonyPostfix]
        private static void ScreenMessagePostfix(ItemValuableBox __instance, ItemValuableBox.Message message)
        {
            try
            {
                if (message != ItemValuableBox.Message.TooFull || __instance.GetComponent<MobileGraveBox>() == null)
                    return;
                var link = __instance.GetComponentInParent<MobileGraveLink>();
                if (link != null)
                    link.ShowFull();
                Plugin.Log.LogInfo("[MobileGrave] Box full: orb not taken");
            }
            catch (System.Exception e)
            {
                Plugin.Log.LogError("[MobileGrave] Screen message: " + e);
            }
        }

        [HarmonyPatch(typeof(PhysGrabObjectComponentInsideBoxChecker), "Start")]
        [HarmonyPostfix]
        private static void CheckerStartPostfix(PhysGrabObjectComponentInsideBoxChecker __instance)
        {
            try
            {
                if (__instance.GetComponentInParent<MobileGraveBox>(true) == null)
                    return;
                __instance.cachedTypes.Clear();
                __instance.cachedTypes.Add(typeof(EnemyValuable));
                Plugin.Log.LogDebug("[MobileGrave] Box detector limited to EnemyValuable");
            }
            catch (System.Exception e)
            {
                Plugin.Log.LogError("[MobileGrave] Box detector: " + e);
            }
        }

        /// <summary>
        /// The MOBILE GRAVE's own value screen (by the handle) shows the loose loot in the cart (PhysGrabCart.ObjectsInCart
        /// → valueScreen.UpdateValue(haulCurrent)) plus what the box holds (ItemValuableBox.CurrentValue, synced to every
        /// player by the box's RPC). The box's own console is hidden (MobileGraveCart.HideConsole).
        /// </summary>
        [HarmonyPatch(typeof(ValueScreen), nameof(ValueScreen.UpdateValue))]
        [HarmonyPrefix]
        private static void ValueScreenPrefix(ValueScreen __instance, ref int newValue)
        {
            try
            {
                var link = __instance.GetComponentInParent<MobileGraveLink>();
                if (link != null && link.box != null)
                    newValue += UnityEngine.Mathf.RoundToInt(link.box.CurrentValue);
            }
            catch (System.Exception e)
            {
                Plugin.Log.LogError("[MobileGrave] Value screen: " + e);
            }
        }
    }
}
