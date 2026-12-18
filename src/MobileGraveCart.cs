using BetterCarts.Core;
using System;
using System.Collections;
using System.Collections.Generic;
using System.Reflection;
using UnityEngine;
using Object = UnityEngine.Object;

namespace BetterCarts
{
    /// <summary>
    /// MOBILE GRAVE: the game's Pocket C.A.R.T. ("Items/Item Cart Small"), painted in Halloween colours (<see cref="HalloweenPaint"/>),
    /// with a copy of the Hauler's valuable box ("Items/Item Vehicle Semiscooter" → "Mesh/Item Valuable Box": PhotonView,
    /// ItemValuableBox, RoomVolumeCheck, hatches, text screen, PhysGrabObjectComponentInsideBoxChecker) filling the
    /// cart's opening as its lid (hatch flush with the rim, the box's own value console hidden). Absorbing, the value, its RPCs
    /// and extraction are the game's ItemValuableBox; <see cref="OrbBoxPatches"/> limits the box to enemy orbs and shows its
    /// value on the cart's own screen.
    /// </summary>
    internal sealed class MobileGraveCart : CartVariant
    {
        private const string HaulerPath = "Items/Item Vehicle Semiscooter";
        private const string BoxPath = "Mesh/Item Valuable Box";
        private const float LidClearance = 0.002f;   // gap between the lid and each wall (m)
        private const string BaseMesh = "MobileGraveBoxBase.bcmesh";
        // Visible inner edge of the Pocket C.A.R.T.'s side walls at the rim (mesh "Portable Cart", root space). The side wall
        // colliders reach ~1 cm further in (x −0.279 / 0.324), so the lid width comes from the mesh.
        private const float RimInnerLeft = -0.292f, RimInnerRight = 0.333f;

        public override string ItemName => CartNames.MobileGrave;
        public override string DisplayName => "MOBILE GRAVE";
        protected override string Description => "A Pocket C.A.R.T. with a hatch that swallows monster orbs and keeps their value.";
        public override string StartMarker => CartNames.MobileGraveMarker;
        public override CartVariantConfig Config => CartConfig.MobileGrave;
        protected override string TemplatePath => "Items/Item Cart Small";

        protected override void Rebuild(Transform root)
        {
            var body = Paint(root);
            try
            {
                Plugin.Log.LogInfo($"{Tag} {MobileGraveDecor.Attach(root, body)}");
            }
            catch (Exception e)
            {
                Plugin.Log.LogError($"{Tag} Decorations failed, the cart works without them: {e}");
            }
            var box = MountBox(root);
            Plugin.Log.LogInfo($"{Tag} {AuditReferences(box, root)}");
            // the cart's own value screen (by the handle) also shows what the box holds: OrbBoxPatches
            root.gameObject.AddComponent<MobileGraveLink>().box = box.GetComponent<ItemValuableBox>();
        }

        private Material Paint(Transform root)
        {
            var renderer = BodyFilter(root).GetComponent<MeshRenderer>();
            if (renderer == null || renderer.sharedMaterial == null)
                throw new InvalidOperationException("'Cart Mesh' has no MeshRenderer with a material");
            var material = new Material(renderer.sharedMaterial) { name = "Cart Mobile Grave" };
            material.hideFlags |= HideFlags.DontUnloadUnusedAsset;
            var mainTex = material.GetTexture("_MainTex");
            if (mainTex == null)
                throw new InvalidOperationException("'Cart Mesh' material has no _MainTex");
            material.SetTexture("_MainTex", HalloweenPaint.Make(mainTex));
            material.SetFloat("_Glossiness", HalloweenPalette.Glossiness);
            renderer.sharedMaterial = material;
            Plugin.Log.LogInfo($"{Tag} Material '{material.name}' (shader {material.shader.name}) Halloween paint from '{mainTex.name}'");
            return material;
        }

        private Transform MountBox(Transform root)
        {
            var hauler = Resources.Load<GameObject>(HaulerPath);
            if (hauler == null)
                throw new InvalidOperationException("Hauler prefab not found: " + HaulerPath);
            var source = hauler.transform.Find(BoxPath);
            if (source == null || source.GetComponent<ItemValuableBox>() == null)
                throw new InvalidOperationException($"'{BoxPath}' with an ItemValuableBox not found in {HaulerPath}");

            var box = Object.Instantiate(source.gameObject, root, false).transform;
            box.name = "Mobile Grave Box";
            box.gameObject.AddComponent<MobileGraveBox>();
            // In the Hauler the box is pitched −11.7° about X; in the flat basket it stands level (yaw is 0 in both).
            box.localRotation = Quaternion.identity;
            box.localScale = source.lossyScale;
            // The railing sticks out ~0.23 m towards the handle and has no collider: only decoration, left out.
            var railing = box.Find("Railing");
            if (railing != null)
                railing.gameObject.SetActive(false);
            HideConsole(box);
            // body without its side "ears" (tools/export_box_base.py): stretched to the walls they would poke through them
            var baseFilter = box.Find("Item Valuable Box Base")?.GetComponent<MeshFilter>()
                             ?? throw new InvalidOperationException("box has no 'Item Valuable Box Base' MeshFilter");
            baseFilter.sharedMesh = CartMeshData.Load(BaseMesh, "Mobile Grave Box Base");

            // The box fills the cart's opening and its hatch lies flush with the rim: it is the cart's lid.
            // Fit from the visible box (body + hatch doors), scaled separately in x / z to the opening between the walls,
            // in y so it fits between the floor and the rim.
            var opening = Opening(root, out float rim);
            if (RimInnerLeft < opening.min.x && RimInnerRight > opening.max.x)
                opening = new Bounds(new Vector3((RimInnerLeft + RimInnerRight) / 2f, opening.center.y, opening.center.z),
                    new Vector3(RimInnerRight - RimInnerLeft, opening.size.y, opening.size.z));
            float floor = FloorTop(root);
            var bounds = BoxBounds(root, box);
            var scale = box.localScale;
            float sx = (opening.size.x - 2 * LidClearance) / bounds.size.x;
            float sz = (opening.size.z - 2 * LidClearance) / bounds.size.z;
            float sy = Mathf.Min((sx + sz) / 2f, (rim - floor) / bounds.size.y);
            box.localScale = new Vector3(scale.x * sx, scale.y * sy, scale.z * sz);
            bounds = BoxBounds(root, box);
            box.localPosition += new Vector3(opening.center.x - bounds.center.x, rim - bounds.max.y,
                opening.center.z - bounds.center.z);
            bounds = BoxBounds(root, box);
            AddBodyCollider(root, bounds);

            var valuableBox = box.GetComponent<ItemValuableBox>();
            var marker = box.GetComponent<MobileGraveBox>();
            marker.box = valuableBox;
            marker.ApplyCapacity();

            Plugin.Log.LogInfo($"{Tag} Box from '{HaulerPath}/{BoxPath}': scale x{box.localScale.x:F2} y{box.localScale.y:F2} " +
                               $"z{box.localScale.z:F2}, at {box.localPosition:F3}, bounds {bounds.min:F3}..{bounds.max:F3}, " +
                               $"opening {opening.min:F3}..{opening.max:F3}, rim {rim:F3}, floor {floor:F3}, " +
                               $"value limit {valuableBox.valueLimit:F0}");
            return box;
        }

        /// <summary>
        /// The box's own value console (text screen on the hatch) is not wanted: its renderers and light are switched off.
        /// The objects stay active because ItemValuableBox keeps driving the screen.
        /// </summary>
        private static void HideConsole(Transform box)
        {
            var console = box.Find("Text Screen Animator")
                          ?? throw new InvalidOperationException("box has no 'Text Screen Animator'");
            foreach (var r in console.GetComponentsInChildren<Renderer>(true))
                r.enabled = false;
            foreach (var l in console.GetComponentsInChildren<Light>(true))
                l.enabled = false;
        }

        /// <summary>Root-space bounds of the visible box: body and both hatch doors.</summary>
        private static Bounds BoxBounds(Transform root, Transform box)
        {
            var b = MeshBounds(root, box.Find("Item Valuable Box Base")
                                     ?? throw new InvalidOperationException("box has no 'Item Valuable Box Base'"));
            foreach (var hinge in new[] { "Storage Box Hinge 1", "Storage Box Hinge 2" })
            {
                var t = box.Find(hinge) ?? throw new InvalidOperationException("box has no '" + hinge + "'");
                b.Encapsulate(MeshBounds(root, t));
            }
            return b;
        }

        /// <summary>
        /// The opening between the inner faces of the cart walls (the solid "Semi Box Collider"s under "Cart Wall Collider")
        /// in root space, and the rim height (top of the side walls). Pocket C.A.R.T.: x −0.279..0.324, z −0.328..0.329,
        /// rim 0.424. Walls are told apart by their thin axis; low pieces (the handle top, &lt; 0.3 m high) are skipped.
        /// </summary>
        private static Bounds Opening(Transform root, out float rim)
        {
            float xMin = float.MinValue, xMax = float.MaxValue, zMin = float.MinValue, zMax = float.MaxValue;
            rim = float.MaxValue;
            foreach (Transform wall in root)
            {
                if (wall.name != "Cart Wall Collider")
                    continue;
                foreach (var c in wall.GetComponentsInChildren<BoxCollider>(true))
                {
                    if (c.isTrigger)
                        continue;
                    var b = Encapsulate(root, c.transform, new Bounds(c.center, c.size), null);
                    if (b.size.y < 0.3f)
                        continue;
                    if (b.size.x < b.size.z * 0.5f)          // side wall
                    {
                        if (b.center.x < 0) xMin = Mathf.Max(xMin, b.max.x);
                        else xMax = Mathf.Min(xMax, b.min.x);
                        rim = Mathf.Min(rim, b.max.y);
                    }
                    else if (b.size.z < b.size.x * 0.5f)     // front / back wall (and the handle post)
                    {
                        if (b.center.z < 0) zMin = Mathf.Max(zMin, b.max.z);
                        else zMax = Mathf.Min(zMax, b.min.z);
                    }
                }
            }
            if (xMin == float.MinValue || xMax == float.MaxValue || zMin == float.MinValue || zMax == float.MaxValue ||
                rim == float.MaxValue || xMax <= xMin || zMax <= zMin)
                throw new InvalidOperationException("could not find the cart's walls");
            var opening = new Bounds();
            opening.SetMinMax(new Vector3(xMin, float.MinValue / 4, zMin), new Vector3(xMax, rim, zMax));
            return new Bounds(new Vector3(opening.center.x, rim, opening.center.z), new Vector3(xMax - xMin, 0, zMax - zMin));
        }

        /// <summary>
        /// The box copy has no solid collider (in the Hauler those are under the vehicle's own "Colliders"), so anything
        /// would fall through its lid and disappear inside the mesh. A copy of the basket floor's collider object (same layer
        /// and cart collider components as the game's) is resized to the box body: things rest visibly on the lid, inside
        /// the box detector's volume, so orbs are absorbed and other loot stays reachable.
        /// </summary>
        private static void AddBodyCollider(Transform root, Bounds body)
        {
            var floorCollider = root.Find("Inside")?.GetComponentInChildren<BoxCollider>(true)
                                ?? throw new InvalidOperationException("'Inside' has no BoxCollider");
            var go = Object.Instantiate(floorCollider.gameObject, root, false);
            go.name = "Mobile Grave Box Collider";
            var t = go.transform;
            t.localRotation = Quaternion.identity;
            t.localPosition = body.center;
            t.localScale = body.size;
            var collider = go.GetComponent<BoxCollider>();
            collider.center = Vector3.zero;
            collider.size = Vector3.one;
            collider.isTrigger = false;
        }

        /// <summary>Top of the basket floor: the BoxCollider under "Inside" in root space.</summary>
        private static float FloorTop(Transform root)
        {
            var inside = root.Find("Inside");
            var collider = inside != null ? inside.GetComponentInChildren<BoxCollider>(true) : null;
            if (collider == null)
                throw new InvalidOperationException("'Inside' has no BoxCollider");
            float top = float.MinValue;
            foreach (var p in Corners(new Bounds(collider.center, collider.size)))
                top = Mathf.Max(top, root.InverseTransformPoint(collider.transform.TransformPoint(p)).y);
            return top;
        }

        /// <summary>Root-space bounds of every MeshFilter mesh under <paramref name="t"/> (works on inactive objects).</summary>
        private static Bounds MeshBounds(Transform root, Transform t)
        {
            Bounds? b = null;
            foreach (var mf in t.GetComponentsInChildren<MeshFilter>(true))
                if (mf.sharedMesh != null && mf.GetComponent<MeshRenderer>() != null)
                    b = Encapsulate(root, mf.transform, mf.sharedMesh.bounds, b);
            return b ?? throw new InvalidOperationException($"'{t.name}' has no meshes");
        }

        private static Bounds Encapsulate(Transform root, Transform t, Bounds local, Bounds? into)
        {
            var b = into;
            foreach (var p in Corners(local))
            {
                var q = root.InverseTransformPoint(t.TransformPoint(p));
                if (b == null) b = new Bounds(q, Vector3.zero);
                else { var c = b.Value; c.Encapsulate(q); b = c; }
            }
            return b.Value;
        }

        private static IEnumerable<Vector3> Corners(Bounds b)
        {
            for (int i = 0; i < 8; i++)
                yield return new Vector3((i & 1) == 0 ? b.min.x : b.max.x, (i & 2) == 0 ? b.min.y : b.max.y,
                    (i & 4) == 0 ? b.min.z : b.max.z);
        }

        // ---------------------------------------------------------------- reference audit

        /// <summary>
        /// The copied box must not point back into the Hauler prefab (it would e.g. send RPCs through the asset's PhotonView).
        /// Every serialized object reference of the copy whose object belongs to the Hauler but not to the copy is
        /// repointed to the cart root's component of the same type, AudioSources are cleared; anything else throws.
        /// </summary>
        private string AuditReferences(Transform box, Transform root)
        {
            var hauler = Resources.Load<GameObject>(HaulerPath).transform;
            int checkedRefs = 0, repointed = 0;
            var notes = new List<string>();
            foreach (var component in box.GetComponentsInChildren<Component>(true))
            {
                if (component == null || component is Transform)
                    continue;
                Walk(component, component, 0);
            }
            if (notes.Count > 0)
                Plugin.Log.LogInfo($"{Tag} Repointed: {string.Join("; ", notes)}");
            return $"Reference audit: {checkedRefs} references checked, {repointed} repointed, 0 unresolved";

            void Walk(Component owner, object target, int depth)
            {
                if (target == null || depth > 4)
                    return;
                for (var type = target.GetType(); type != null && type != typeof(MonoBehaviour) && type != typeof(object); type = type.BaseType)
                {
                    foreach (var field in type.GetFields(BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.DeclaredOnly))
                    {
                        if (field.IsNotSerialized || (!field.IsPublic && field.GetCustomAttribute<SerializeField>() == null))
                            continue;
                        var value = field.GetValue(target);
                        if (value is Object unityObject)
                        {
                            checkedRefs++;
                            var fixedValue = Fix(owner, field, unityObject);
                            if (!ReferenceEquals(fixedValue, unityObject))
                                field.SetValue(target, fixedValue);
                        }
                        else if (value is IList list && !(value is string))
                        {
                            for (int i = 0; i < list.Count; i++)
                            {
                                if (list[i] is Object item)
                                {
                                    checkedRefs++;
                                    var fixedItem = Fix(owner, field, item);
                                    if (!ReferenceEquals(fixedItem, item))
                                        list[i] = fixedItem;
                                }
                                else if (IsSerializableClass(list[i]))
                                    Walk(owner, list[i], depth + 1);
                            }
                        }
                        else if (IsSerializableClass(value))
                            Walk(owner, value, depth + 1);
                    }
                }
            }

            Object Fix(Component owner, FieldInfo field, Object value)
            {
                Transform t = value is Component c ? c.transform : value is GameObject g ? g.transform : null;
                if (t == null || t.IsChildOf(box) || t.root != hauler)
                    return value;      // an asset, another prefab or part of the copy
                string what = $"{owner.GetType().Name}.{field.Name} -> Hauler '{t.name}'";
                if (value.GetType().Name == "AudioSource")
                {
                    notes.Add(what + " (cleared)");
                    repointed++;
                    return null;
                }
                if (value is Component && (value.GetType().Name == "PhotonView" || value is RoomVolumeCheck || value is PhysGrabObject))
                {
                    var own = root.GetComponent(value.GetType());
                    if (own != null)
                    {
                        notes.Add(what + $" (-> cart '{own.GetType().Name}')");
                        repointed++;
                        return own;
                    }
                }
                throw new InvalidOperationException("Box copy keeps a reference into the Hauler: " + what);
            }
        }

        private static bool IsSerializableClass(object value) =>
            value != null && !(value is Object) && !(value is string) && value.GetType().IsClass &&
            value.GetType().IsSerializable && value.GetType().Namespace?.StartsWith("UnityEngine") != true;
    }

    /// <summary>
    /// Marks the MOBILE GRAVE's box so <see cref="OrbBoxPatches"/> limits it to enemy orbs, and keeps its value limit at
    /// [MobileGraveCart] Capacity, also when the setting changes during the game (REPOConfig). Only the host decides about
    /// the limit (ItemValuableBox checks it on the host); a lower limit than the stored value just makes the box full.
    /// </summary>
    internal sealed class MobileGraveBox : MonoBehaviour
    {
        public ItemValuableBox box;

        public void ApplyCapacity()
        {
            if (box == null)
                return;
            float limit = Core.MobileGraveCapacity.Snap(CartConfig.MobileGraveCapacity.Value);
            if (Mathf.Approximately(box.valueLimit, limit))
                return;
            box.valueLimit = limit;
            if (isActiveAndEnabled)     // not while building the prefab
                Plugin.Log.LogInfo($"[MobileGrave] Value limit {limit:F0} (holds {box.currentValue:F0})");
        }

        private void Update()
        {
            if (SemiFunc.IsMasterClientOrSingleplayer())
                ApplyCapacity();
        }
    }

    /// <summary>
    /// On the MOBILE GRAVE's root: its box, for the cart's value screen (<see cref="OrbBoxPatches"/>). A serialized field,
    /// so Instantiate points it at the box of each spawned cart. Also shows a red "FULL" on the value screen for a moment
    /// when an orb would go over the box's value limit (<see cref="ShowFull"/>, called on every player).
    /// </summary>
    internal sealed class MobileGraveLink : MonoBehaviour
    {
        private const float FullDuration = 2f;
        private const string FullText = "FULL";

        public ItemValuableBox box;

        private ValueScreen _screen;
        private float _fullTimer;

        public void ShowFull() => _fullTimer = FullDuration;

        // After ValueScreen.Update (DisplayLogic), so the text stays ours while the timer runs.
        private void LateUpdate()
        {
            if (_fullTimer <= 0f)
                return;
            if (_screen == null)
                _screen = GetComponentInChildren<ValueScreen>(true);
            if (_screen == null || _screen.displayText == null)
            {
                _fullTimer = 0f;
                return;
            }
            _fullTimer -= Time.deltaTime;
            if (_fullTimer > 0f)
            {
                _screen.displayText.text = FullText;
                _screen.displayText.color = Color.red;
            }
            else
            {
                _screen.resetText = false;     // DisplayLogic puts back the colour and the value next frame
            }
        }
    }
}
