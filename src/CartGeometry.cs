using UnityEngine;

namespace BetterCarts
{
    /// <summary>Measuring and stretching the cart's colliders in the space of the cart root (metres; Y up, +Z = front).</summary>
    internal static class CartGeometry
    {
        /// <summary>
        /// The collider shape of a direct child of the cart root: the BoxCollider of its child "Semi Box Collider" (walls,
        /// floor), or its own Box/CapsuleCollider. <paramref name="shape"/> is the transform the box is measured on.
        /// </summary>
        public static bool TryGetShape(Transform child, out Transform shape, out Vector3 center, out Vector3 size)
        {
            shape = child.Find("Semi Box Collider");
            if (shape != null && shape.GetComponent<BoxCollider>() is BoxCollider semi)
            {
                center = semi.center; size = semi.size;
                return true;
            }
            shape = child;
            if (child.GetComponent<BoxCollider>() is BoxCollider box)
            {
                center = box.center; size = box.size;
                return true;
            }
            if (child.GetComponent<CapsuleCollider>() is CapsuleCollider cap)
            {
                center = cap.center;
                size = Vector3.one * (2f * cap.radius);
                size[cap.direction] = Mathf.Max(cap.height, 2f * cap.radius);
                return true;
            }
            center = size = Vector3.zero;
            return false;
        }

        /// <summary>Range along root axis <paramref name="axis"/> (0 x, 1 y, 2 z) of the box center/size on <paramref name="t"/>.</summary>
        public static void RootRange(Transform root, Transform t, Vector3 center, Vector3 size, int axis, out float min, out float max)
        {
            min = float.MaxValue;
            max = float.MinValue;
            for (int i = 0; i < 8; i++)
            {
                var corner = center + Vector3.Scale(size * 0.5f,
                    new Vector3((i & 1) == 0 ? -1 : 1, (i & 2) == 0 ? -1 : 1, (i & 4) == 0 ? -1 : 1));
                float v = root.InverseTransformPoint(t.TransformPoint(corner))[axis];
                min = Mathf.Min(min, v);
                max = Mathf.Max(max, v);
            }
        }

        /// <summary>Range along root axis <paramref name="axis"/> of a mesh shown by <paramref name="t"/>.</summary>
        public static void MeshRootRange(Transform root, Transform t, Mesh mesh, int axis, out float min, out float max) =>
            RootRange(root, t, mesh.bounds.center, mesh.bounds.size, axis, out min, out max);

        /// <summary>
        /// Stretches <paramref name="scaled"/> (a direct child of root) along its local axis closest to root axis
        /// <paramref name="axis"/>, so the box on <paramref name="shape"/> keeps its lower end and ends at <paramref name="newMax"/>.
        /// </summary>
        public static void StretchTo(Transform root, Transform scaled, Transform shape, Vector3 center, Vector3 size, int axis, float newMax)
        {
            RootRange(root, shape, center, size, axis, out float min, out float max);
            if (max - min < 1e-4f)
                return;

            int local = 0;
            float best = -1f;
            for (int i = 0; i < 3; i++)
            {
                var dir = root.InverseTransformDirection(scaled.TransformDirection(Unit(i))).normalized;
                float along = Mathf.Abs(dir[axis]);
                if (along > best) { best = along; local = i; }
            }

            var s = scaled.localScale;
            s[local] *= (newMax - min) / (max - min);
            scaled.localScale = s;

            RootRange(root, shape, center, size, axis, out float newMin, out _);
            scaled.localPosition += Unit(axis) * (min - newMin);
        }

        private static Vector3 Unit(int i) => i == 0 ? Vector3.right : i == 1 ? Vector3.up : Vector3.forward;
    }
}
