using BetterCarts.Core;
using System;
using UnityEngine;

namespace BetterCarts
{
    /// <summary>
    /// LONG C.A.R.T.: the C.A.R.T. made longer at the front (meshes LongCartBody.bcmesh + LongCartCables.bcmesh from
    /// blender/longCart.blend). The model was cut across between <see cref="Cut"/> and the back and the front part moved
    /// forward (blender/lengthen_cart_tiled.py repeats a slab of the middle).
    ///
    /// The extra length is not hard-coded: it is the difference between the front of the new body mesh and the original one,
    /// so changing the length in Blender only needs a new export. Colliders in front of the cut (front wall) move forward by
    /// it, colliders across the cut (side walls, floor "Inside", "Phys Object Collider", the capsules, the "In Cart" box)
    /// stretch forward, keeping their back end; so does the "Thrust Effect" glow. The back (screen, handle, grab area,
    /// gas can) stays.
    /// </summary>
    internal sealed class LongCart : CartVariant
    {
        /// <summary>Colliders whose back end is in front of this root Z move, the others stretch (front wall starts at 0.81).</summary>
        private const float Cut = 0.41f;
        private const string CablesChild = "GameObject (1)";      // child of "Cart Mesh": the cables on both sides

        public override string ItemName => CartNames.Long;
        public override string DisplayName => "LONG C.A.R.T.";
        protected override string Description => "A longer C.A.R.T.: room for more loot.";
        public override string StartMarker => CartNames.LongMarker;
        public override CartVariantConfig Config => CartConfig.Long;

        protected override bool ShrinkInShop => true;

        protected override void Rebuild(Transform root)
        {
            var info = SwapLongMeshes(root, "LongCartBody.bcmesh", "LongCartCables.bcmesh", "Long Cart", out float extra);
            Plugin.Log.LogInfo($"{Tag} {info}; {Lengthen(root, extra)}");
            Look("Look", () => CartDressing.Apply(BodyFilter(root), "Long", CartPaint.SignalYellow, "LongCartTrim.bcmesh", FrontLabel.Long));
        }

        /// <summary>Swaps the body and cable meshes; <paramref name="extra"/> = how much longer the new body is (root Z).</summary>
        internal static string SwapLongMeshes(Transform root, string bodyResource, string cablesResource, string meshName,
            out float extra)
        {
            var body = BodyFilter(root);
            var cables = body.transform.Find(CablesChild)?.GetComponent<MeshFilter>();
            if (cables == null)
                throw new InvalidOperationException($"template has no 'Cart Mesh/{CablesChild}' with a MeshFilter");

            var bodyMesh = CartMeshData.Load(bodyResource, meshName + " Base");
            var cablesMesh = CartMeshData.Load(cablesResource, meshName + " Cables");

            CartGeometry.MeshRootRange(root, body.transform, body.sharedMesh, 2, out _, out float oldFront);
            CartGeometry.MeshRootRange(root, body.transform, bodyMesh, 2, out _, out float newFront);
            extra = newFront - oldFront;
            body.sharedMesh = bodyMesh;
            cables.sharedMesh = cablesMesh;
            return $"Body mesh {bodyMesh.vertexCount} vertices, front {oldFront:F2} -> {newFront:F2} m (+{extra:F3} m)";
        }

        /// <summary>
        /// The root's RoomVolumeCheck box (room, truck and extraction detection: OverlapBox of currentSize at position +
        /// rotation * CheckPosition, in root axes) still covers the 2 m C.A.R.T.: its front end moves forward by
        /// <paramref name="extra"/>, the back end stays.
        /// </summary>
        internal static string StretchRoomCheck(Transform root, float extra)
        {
            var room = root.GetComponent<RoomVolumeCheck>();
            if (room == null || room.currentSize == Vector3.zero)
                return "room check unchanged (none or sized by the transform)";
            float oldLength = room.currentSize.z;
            room.currentSize = new Vector3(room.currentSize.x, room.currentSize.y, oldLength + extra);
            room.CheckPosition += Vector3.forward * (extra / 2f);
            float back = room.CheckPosition.z - room.currentSize.z / 2f, front = room.CheckPosition.z + room.currentSize.z / 2f;
            return $"room check {oldLength:F2} -> {room.currentSize.z:F2} m (z {back:F2}..{front:F2})";
        }

        /// <summary>Moves / stretches the colliders and the thrust glow forward by <paramref name="extra"/>. Used by BIG BOII too.</summary>
        internal static string Lengthen(Transform root, float extra)
        {
            if (extra < 0.01f)
                return "body mesh is not longer than the C.A.R.T., colliders unchanged";

            int moved = 0, stretched = 0;
            foreach (Transform child in root)
            {
                if (!(child.name.Contains("Cart Wall Collider") || child.name.Contains("Inside") ||
                      child.name.Contains("Phys Object Collider") || child.name.Contains("Capsule") || child.name == "In Cart"))
                    continue;
                Transform shape;
                Vector3 center, size;
                if (child.name == "In Cart")
                {
                    // PhysGrabCart counts loot with OverlapBox(position, localScale / 2): the unit box of the transform
                    shape = child; center = Vector3.zero; size = Vector3.one;
                }
                else if (!CartGeometry.TryGetShape(child, out shape, out center, out size))
                    continue;

                CartGeometry.RootRange(root, shape, center, size, 2, out float back, out float front);
                if (back >= Cut)
                {
                    child.localPosition += Vector3.forward * extra;
                    moved++;
                }
                else if (front > Cut)
                {
                    CartGeometry.StretchTo(root, child, shape, center, size, 2, front + extra);
                    stretched++;
                }
            }

            // the glow under the cart (PhysGrabCart reads its localScale in Awake, i.e. after this)
            var thrust = root.Find("Thrust Effect");
            var thrustMesh = thrust != null ? thrust.GetComponent<MeshFilter>()?.sharedMesh : null;
            string thrustInfo = "no thrust effect";
            if (thrustMesh != null)
            {
                var b = thrustMesh.bounds;
                CartGeometry.RootRange(root, thrust, b.center, b.size, 2, out _, out float tFront);
                CartGeometry.StretchTo(root, thrust, thrust, b.center, b.size, 2, tFront + extra);
                CartGeometry.RootRange(root, thrust, b.center, b.size, 2, out float tBack, out tFront);
                thrustInfo = $"thrust effect {tBack:F2}..{tFront:F2} m";
            }
            return $"colliders moved {moved}, stretched {stretched}; {thrustInfo}; {StretchRoomCheck(root, extra)}";
        }
    }
}
