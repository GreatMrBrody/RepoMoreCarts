using System;
using System.IO;
using System.Reflection;
using UnityEngine;
using UnityEngine.Rendering;

namespace BetterCarts
{
    /// <summary>
    /// Look of the MOBILE GRAVE (blender/mobileGrave/MobileGrave.blend, exported by blender/mobileGrave/export.ps1): body, stained
    /// glass and the two leaves of the coffin lid, one 1024 px texture set. Only visuals: colliders, screen, handle icons and
    /// the box logic stay the game's.
    /// The glass is an object of its own because PhysGrabCart writes the cart state (green / yellow / red) into _EmissionColor
    /// of the "Cart Mesh" material, which would turn the violet windows dark; the state stays visible on the handle icons.
    /// </summary>
    internal static class GothicLook
    {
        private const float GlassGlow = 1.4f;
        private static Material _stone, _glass;

        public static string Apply(Transform root, MeshFilter body, Transform box)
        {
            var renderer = body.GetComponent<MeshRenderer>();
            if (renderer == null || renderer.sharedMaterial == null)
                throw new InvalidOperationException("'Cart Mesh' has no MeshRenderer with a material");
            MakeMaterials(renderer.sharedMaterial);

            body.sharedMesh = CartMeshData.Load("MobileGraveBody.bcmesh", "Mobile Grave Body");
            renderer.sharedMaterial = _stone;

            var glass = new GameObject("Mobile Grave Glass") { layer = body.gameObject.layer };
            glass.transform.SetParent(body.transform, false);
            glass.AddComponent<MeshFilter>().sharedMesh = CartMeshData.Load("MobileGraveGlass.bcmesh", "Mobile Grave Glass");
            var glassRenderer = glass.AddComponent<MeshRenderer>();
            glassRenderer.sharedMaterial = _glass;
            glassRenderer.shadowCastingMode = ShadowCastingMode.Off;

            // The Hauler's box body and the black plane below its hatch would cover the velvet inside the cart.
            Hide(box, "Item Valuable Box Base");
            Hide(box, "Inside Darkness");
            string lid1 = Leaf(root, box, "Storage Box Hinge 1");
            string lid2 = Leaf(root, box, "Storage Box Hinge 2");
            return $"Gothic look: body {body.sharedMesh.vertexCount} vertices, shader {_stone.shader.name}, {lid1}, {lid2}";
        }

        /// <summary>
        /// Puts a leaf of the coffin lid on a hatch hinge (ItemValuableBox.hatch1/2Transform, which it only rotates about z and
        /// scales in x). The mesh file is in the cart's root space (closed lid), so it is brought into the door's local space;
        /// the hinge moves to the leaf's outer top edge first, so the opening leaf does not cut into the rim.
        /// </summary>
        private static string Leaf(Transform root, Transform box, string hingeName)
        {
            var hinge = box.Find(hingeName) ?? throw new InvalidOperationException($"box has no '{hingeName}'");
            var door = hinge.GetComponentInChildren<MeshFilter>(true);
            var renderer = door != null ? door.GetComponent<MeshRenderer>() : null;
            if (renderer == null)
                throw new InvalidOperationException($"'{hingeName}' has no door mesh");
            bool positiveX = root.InverseTransformPoint(hinge.position).x > 0f;
            var mesh = CartMeshData.Load(positiveX ? "MobileGraveLidL.bcmesh" : "MobileGraveLidR.bcmesh",
                "Mobile Grave Lid " + (positiveX ? "L" : "R"));

            var b = mesh.bounds;
            hinge.position = root.TransformPoint(new Vector3(positiveX ? b.max.x : b.min.x, b.max.y, b.center.z));

            var toDoor = door.transform.worldToLocalMatrix * root.localToWorldMatrix;
            var normalMatrix = toDoor.inverse.transpose;
            var vertices = mesh.vertices;
            var normals = mesh.normals;
            for (int i = 0; i < vertices.Length; i++)
            {
                vertices[i] = toDoor.MultiplyPoint3x4(vertices[i]);
                normals[i] = normalMatrix.MultiplyVector(normals[i]).normalized;
            }
            mesh.vertices = vertices;
            mesh.normals = normals;
            if (toDoor.determinant < 0f)
            {
                var triangles = mesh.triangles;
                Array.Reverse(triangles);
                mesh.triangles = triangles;
            }
            mesh.RecalculateTangents();
            mesh.RecalculateBounds();
            door.sharedMesh = mesh;
            renderer.sharedMaterials = new[] { _stone };
            return $"{mesh.name} on '{hingeName}' at {root.InverseTransformPoint(hinge.position):F3}";
        }

        private static void Hide(Transform box, string child)
        {
            var renderer = box.Find(child)?.GetComponent<MeshRenderer>()
                           ?? throw new InvalidOperationException($"box has no '{child}' renderer");
            renderer.enabled = false;
        }

        private static void MakeMaterials(Material template)
        {
            if (_stone != null && _glass != null)
                return;
            var albedo = LoadTexture("MobileGraveAlbedo.png", false);
            var normal = LoadTexture("MobileGraveNormal.png", true);

            // Keyword sets the game itself uses with Standard (others may be stripped from the build):
            // normal + metallic map ("Displays and Buttons"), normal + emission (the carts).
            _stone = Clone(template, "Cart Mobile Grave", albedo, normal);
            _stone.SetTexture("_EmissionMap", null);
            _stone.DisableKeyword("_EMISSION");
            _stone.SetTexture("_MetallicGlossMap", LoadTexture("MobileGraveMetallicGloss.png", true));
            _stone.SetFloat("_GlossMapScale", 1f);
            _stone.EnableKeyword("_METALLICGLOSSMAP");

            _glass = Clone(template, "Cart Mobile Grave Glass", albedo, normal);
            _glass.SetTexture("_EmissionMap", LoadTexture("MobileGraveEmission.png", false));
            _glass.SetColor("_EmissionColor", new Color(GlassGlow, GlassGlow, GlassGlow, 1f));
            _glass.EnableKeyword("_EMISSION");
            _glass.SetFloat("_Glossiness", 0.8f);
        }

        private static Material Clone(Material template, string name, Texture albedo, Texture normal)
        {
            var material = new Material(template) { name = name };
            material.hideFlags |= HideFlags.DontUnloadUnusedAsset;
            material.SetTexture("_MainTex", albedo);
            material.SetTexture("_BumpMap", normal);
            material.EnableKeyword("_NORMALMAP");
            return material;
        }

        private static Texture2D LoadTexture(string file, bool linear)
        {
            using (var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("BetterCarts.assets." + file))
            {
                if (stream == null)
                    throw new FileNotFoundException("Embedded resource not found: " + file);
                using (var memory = new MemoryStream())
                {
                    stream.CopyTo(memory);
                    var texture = new Texture2D(2, 2, TextureFormat.RGBA32, true, linear)
                    {
                        name = Path.GetFileNameWithoutExtension(file),
                        wrapMode = TextureWrapMode.Clamp,
                        anisoLevel = 4,
                        hideFlags = HideFlags.HideAndDontSave,
                    };
                    if (!texture.LoadImage(memory.ToArray(), true))
                        throw new InvalidDataException(file + ": not a readable image");
                    return texture;
                }
            }
        }
    }
}
