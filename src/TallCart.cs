using BetterCarts.Core;
using System.Collections.Generic;
using UnityEngine;

namespace BetterCarts
{
    /// <summary>TALL C.A.R.T.: the C.A.R.T. with walls ~0.28 m higher (body mesh TallCartBody.bcmesh).</summary>
    internal sealed class TallCart : CartVariant
    {
        private const string MeshResource = "TallCartBody.bcmesh";

        // Heights below the top of the body mesh (root space, metres, Unity Y). TALL: the rim is at 0.59-0.64, so the wall
        // colliders end at 0.60 and the In Cart box at 0.62; BIG BOII is 0.092 m higher. The original walls end at 0.318.
        private const float WallBelowTop = 0.041f;
        private const float InCartBelowTop = 0.021f;

        // V-shaped notches in the middle of the raised front and back wall (root space, measured on both body meshes): they
        // start at the top of the game's wall and are this far from the middle at the height of the wall colliders.
        private const float FrontNotchHalfWidth = 0.42f;
        private const float BackNotchHalfWidth = 0.08f;
        // The back of the notch in the back wall: the panel with the screen stands behind this root Z.
        private const float BackNotchEnd = -0.90f;

        public override string ItemName => CartNames.Tall;
        public override string DisplayName => "TALL C.A.R.T.";
        protected override string Description => "A C.A.R.T. with higher walls: more loot stays inside.";
        public override string StartMarker => CartNames.TallMarker;
        public override CartVariantConfig Config => CartConfig.Tall;

        protected override void Rebuild(Transform root)
        {
            // body mesh (the cables and the gas can are children of "Cart Mesh" and stay as they are)
            var bodyMesh = CartMeshData.Load(MeshResource, "Tall Cart Base");
            BodyFilter(root).sharedMesh = bodyMesh;
            Plugin.Log.LogInfo($"{Tag} Body mesh {bodyMesh.vertexCount} vertices; {RaiseWalls(root)}");
            Look("Look", () => CartDressing.Apply(BodyFilter(root), "Tall", CartPaint.Petrol, "TallCartTrim.bcmesh", FrontLabel.Tall));
        }

        /// <summary>
        /// Fits the wall colliders to the raised walls of the (already swapped) body mesh, up to just below its top, and raises
        /// the "In Cart" box. Side walls are stretched. The front and back wall have a V-shaped notch: the game's collider stays
        /// as the part under the notch and <see cref="AddNotchSides"/> adds the parts beside it. The block behind the screen
        /// keeps its height and is shortened so it does not fill the notch. The slanted panel under the handle starts higher
        /// and stays. Used by BIG BOII too (before lengthening, which moves the added parts along with the front wall).
        /// </summary>
        internal static string RaiseWalls(Transform root)
        {
            var body = BodyFilter(root);
            CartGeometry.MeshRootRange(root, body.transform, body.sharedMesh, 1, out _, out float rimTop);
            float wallTop = rimTop - WallBelowTop;
            float inCartTop = rimTop - InCartBelowTop;
            int walls = 0, notched = 0;
            var children = new List<Transform>();       // a copy: AddNotchSides adds children to root
            foreach (Transform child in root)
                children.Add(child);
            foreach (var child in children)
            {
                if (!child.name.Contains("Cart Wall Collider"))
                    continue;
                var shape = child.Find("Semi Box Collider");
                var box = shape != null ? shape.GetComponent<BoxCollider>() : null;
                if (box == null)
                    continue;
                CartGeometry.RootRange(root, shape, box.center, box.size, 1, out float bottom, out float top);
                if (bottom > 0f || top >= wallTop)
                    continue;
                CartGeometry.RootRange(root, shape, box.center, box.size, 0, out float left, out float right);
                CartGeometry.RootRange(root, shape, box.center, box.size, 2, out float back, out float front);
                if (left > 0f || right < 0f)            // side wall
                {
                    CartGeometry.StretchTo(root, child, shape, box.center, box.size, 1, wallTop);
                    walls++;
                }
                else if (right - left > 1f)             // front / back wall
                {
                    AddNotchSides(root, child, new Vector3(left, top, back), new Vector3(right, wallTop, front),
                        back > 0f ? FrontNotchHalfWidth : BackNotchHalfWidth);
                    notched++;
                }
                else if (front > BackNotchEnd)          // block behind the screen
                    CartGeometry.StretchTo(root, child, shape, box.center, box.size, 2, BackNotchEnd);
            }

            var inCart = root.Find("In Cart");
            if (inCart == null)
                throw new System.InvalidOperationException("template has no 'In Cart'");
            // PhysGrabCart counts loot with OverlapBox(position, localScale / 2): the unit box of the transform
            CartGeometry.StretchTo(root, inCart, inCart, Vector3.zero, Vector3.one, 1, inCartTop);

            CartGeometry.RootRange(root, inCart, Vector3.zero, Vector3.one, 1, out float inBottom, out float inTop);
            return $"rim {rimTop:F3} m: raised {walls} side and {notched} notched wall colliders to {wallTop:F3} m; In Cart box {inBottom:F2}..{inTop:F3} m";
        }

        /// <summary>
        /// Fills the space <paramref name="min"/>..<paramref name="max"/> above <paramref name="wall"/> except a V with its tip at
        /// the bottom in the middle (x = 0) and <paramref name="halfWidth"/> to each side at the top. Each side gets a slanted box
        /// along the edge of the V, just thick enough to reach the corner under its upper end, and an upright box next to it.
        /// </summary>
        private static void AddNotchSides(Transform root, Transform wall, Vector3 min, Vector3 max, float halfWidth)
        {
            float height = max.y - min.y, depth = max.z - min.z, midZ = (min.z + max.z) * 0.5f;
            float edge = Mathf.Sqrt(halfWidth * halfWidth + height * height);
            float thickness = halfWidth * height / edge;
            for (int side = -1; side <= 1; side += 2)
            {
                var outward = new Vector3(side * height, -halfWidth, 0f) / edge;      // away from the notch, across its edge
                var edgeMiddle = new Vector3(side * halfWidth * 0.5f, min.y + height * 0.5f, midZ);
                AddWallPart(root, wall, edgeMiddle + outward * (thickness * 0.5f),
                    Quaternion.Euler(0f, 0f, side * Mathf.Atan2(height, halfWidth) * Mathf.Rad2Deg),
                    new Vector3(edge, thickness, depth));

                float end = side < 0 ? -min.x : max.x;
                AddWallPart(root, wall, new Vector3(side * (halfWidth + end) * 0.5f, min.y + height * 0.5f, midZ),
                    Quaternion.identity, new Vector3(end - halfWidth, height, depth));
            }
        }

        /// <summary>A copy of the game's wall collider with another box. Same name: PhysGrabCart finds the walls by it.</summary>
        private static void AddWallPart(Transform root, Transform wall, Vector3 center, Quaternion rotation, Vector3 size)
        {
            var part = Object.Instantiate(wall.gameObject, root, false).transform;
            part.name = wall.name;
            part.localPosition = center;
            part.localRotation = rotation;
            part.localScale = size;
            if (part.GetComponent<MeshRenderer>() is MeshRenderer renderer)
                renderer.enabled = false;               // only a collider, never visible
            var shape = part.Find("Semi Box Collider");
            shape.localPosition = Vector3.zero;
            shape.localRotation = Quaternion.identity;
            shape.localScale = Vector3.one;
            var box = shape.GetComponent<BoxCollider>();
            box.center = Vector3.zero;
            box.size = Vector3.one;
        }
    }
}
