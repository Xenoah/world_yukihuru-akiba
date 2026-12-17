// Reversible, scene-only overlay. The base meshes and materials remain assets
// of their original packages. Leave both packages in place until Remove runs.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using VRC.SDK3.Components;

namespace WinterDistrict.R8
{
    public static class InstallFrontage
    {
        private const string Menu = "Winter/R8/";
        private const string Folder = "Assets/Winter8/";
        private const string City = "Assets/City/";
        private const string Market = "Assets/Winter7/Meshes/";
        private const string RootName = "[Winter R8] Street frontages";
        private const string MarketRoot = "[Winter R7] Crowd and market";

        [Serializable] private sealed class Row
        {
            public string original = null, mesh = null, material = null;
        }

        [Serializable] private sealed class Plan
        {
            public Row[] replace = null, add = null;
            public bool requiresR7 = false;
        }

        private sealed class State
        {
            public GameObject root;
            public readonly List<(MeshFilter filter, Mesh before, Mesh after)> swaps =
                new List<(MeshFilter, Mesh, Mesh)>();
            public readonly List<(string name, Mesh mesh, Material material)> additions =
                new List<(string, Mesh, Material)>();
        }

        private static void Require(bool ok, string why)
        {
            if (!ok) throw new InvalidOperationException("[Winter R8] " + why);
        }

        private static T Asset<T>(string path) where T : UnityEngine.Object
        {
            var asset = AssetDatabase.LoadAssetAtPath<T>(path);
            Require(asset && AssetDatabase.GetAssetPath(asset) == path, "Missing or mistyped asset: " + path);
            return asset;
        }

        private static bool InFolder(string path, string folder, string extension)
        {
            return !string.IsNullOrEmpty(path) && path.StartsWith(folder, StringComparison.Ordinal) &&
                   path.EndsWith(extension, StringComparison.Ordinal) && path == folder + Path.GetFileName(path) &&
                   !path.Contains("\\") && !path.Contains("..");
        }

        private static void VerifyIdentity(Mesh mesh, string path)
        {
            // Same deterministic .meta convention as tools/unity/defaults.py.
            // Reject a same-name copy, a rename or a reassigned import GUID.
            string expected;
            using (var sha = System.Security.Cryptography.SHA256.Create())
            {
                byte[] bytes = System.Text.Encoding.UTF8.GetBytes("sc2026/" + path);
                expected = BitConverter.ToString(sha.ComputeHash(bytes), 0, 16).Replace("-", "").ToLowerInvariant();
            }
            Require(mesh && mesh.name == Path.GetFileNameWithoutExtension(path) &&
                    AssetDatabase.GetAssetPath(mesh) == path && AssetDatabase.AssetPathToGUID(path) == expected &&
                    AssetDatabase.GUIDToAssetPath(expected) == path, "Wrong mesh or GUID. Restore its original .meta: " + path);
        }

        private static Mesh Geometry(string path)
        {
            Mesh mesh = Asset<Mesh>(path);
            VerifyIdentity(mesh, path);
            Require(mesh.vertexCount > 0 && mesh.subMeshCount == 1 && mesh.GetTopology(0) == MeshTopology.Triangles &&
                    mesh.GetIndexCount(0) > 0 && mesh.GetIndexCount(0) % 3 == 0 &&
                    mesh.bounds.size.sqrMagnitude > 0 && mesh.HasVertexAttribute(VertexAttribute.Normal) &&
                    mesh.GetVertexAttributeDimension(VertexAttribute.TexCoord0) >= 2 &&
                    mesh.GetVertexAttributeDimension(VertexAttribute.TexCoord1) == 4,
                    "Invalid render mesh or UV channels: " + path);
            return mesh;
        }

        private static Material Surface(string path)
        {
            Require(InFolder(path, Folder + "Materials/", ".mat") || InFolder(path, City + "Materials/", ".mat"),
                    "Unexpected material path: " + path);
            Material mat = Asset<Material>(path);
            Require(mat.shader && mat.shader.name != "Hidden/InternalErrorShader" && !ShaderUtil.ShaderHasError(mat.shader),
                    "Missing or invalid shader on " + path);
            if (mat.shader.name == "Winter/City")
            {
                Require(mat.GetTexture("_Field") && mat.GetTexture("_UpperField"), "Missing lighting maps on " + path);
                float mode = mat.GetFloat("_Mode");
                if (mode == 1f || mode == 2f || mode == 5f)
                    Require(mat.mainTexture, "Missing main texture on " + path);
            }
            if (mat.shader.name == "Winter/WetPrint")
                Require(mat.mainTexture && mat.GetTexture("_Grain"), "Missing reflection textures on " + path);
            return mat;
        }

        private static bool Identity(Transform t)
        {
            return t.localPosition == Vector3.zero && t.localRotation == Quaternion.identity &&
                   t.localScale == Vector3.one;
        }

        private static MeshRenderer RendererFor(MeshFilter filter, Material expected)
        {
            MeshRenderer renderer = filter.GetComponent<MeshRenderer>();
            Require(renderer && renderer.enabled && filter.gameObject.activeInHierarchy &&
                    !PrefabUtility.IsPartOfPrefabInstance(filter) && !renderer.isPartOfStaticBatch &&
                    Identity(filter.transform) && renderer.sharedMaterials.Length == 1 &&
                    renderer.sharedMaterial == expected, "Unexpected transform or renderer: " + filter.name);
            return renderer;
        }

        // The new sign faces attach to cabinets and racks built by R7. Invoke
        // its public editor validator without a compile-time dependency so R8
        // removal still works after an accidental R7 uninstall.
        private static void CheckMarket(GameObject[] roots, ILookup<Mesh, MeshFilter> users)
        {
            var market = roots.Where(g => g.name == MarketRoot).ToArray();
            var type = typeof(InstallFrontage).Assembly.GetType("WinterDistrict.R7.InstallDistrict");
            var validate = type?.GetMethod("Validate", Type.EmptyTypes);
            Require(market.Length == 1 && market[0].activeInHierarchy && market[0].transform.childCount == 20 &&
                    validate != null && validate.IsStatic, "Install the complete R7 overlay first (Winter/R7).");
            try
            {
                validate.Invoke(null, null);
            }
            catch (System.Reflection.TargetInvocationException e)
            {
                throw new InvalidOperationException("[Winter R8] R7 validation failed. " + e.InnerException?.Message, e);
            }

            var expected = new HashSet<string> { "Market7Gate_solid" };
            foreach (string zone in new[] { "Arcade", "ChuoNorth", "ChuoSouth", "JunkNorth", "JunkSouth" })
                foreach (string kind in new[] { "print", "solid" }) expected.Add("Market7" + zone + "_" + kind);
            for (int i = 0; i < 9; i++) expected.Add("Crowd7_0" + i);
            foreach (Transform t in market[0].transform)
            {
                var filter = t.GetComponent<MeshFilter>();
                var renderer = t.GetComponent<MeshRenderer>();
                Require(expected.Remove(t.name) && filter && filter.sharedMesh && users[filter.sharedMesh].Count() == 1 &&
                        renderer && renderer.enabled && t.gameObject.activeInHierarchy,
                        "Missing, duplicated or inactive R7 fitting: " + t.name);
                VerifyIdentity(filter.sharedMesh, Market + t.name + ".asset");
            }
            Require(expected.Count == 0, "Incomplete R7 assets.");
        }

        // Match both directions by shared asset reference, including inactive and
        // duplicate users. Never search for an arbitrary object with a matching name.
        private static State Inspect(bool removing = false)
        {
            Scene scene = SceneManager.GetActiveScene();
            Require(!EditorApplication.isPlayingOrWillChangePlaymode && !EditorApplication.isCompiling &&
                    !EditorApplication.isUpdating && PrefabStageUtility.GetCurrentPrefabStage() == null &&
                    SceneManager.sceneCount == 1 && scene.IsValid() && scene.isLoaded,
                    "Open only the City scene in Edit mode and wait for imports to finish.");
            GameObject[] roots = scene.GetRootGameObjects();
            var descriptors = roots.SelectMany(g => g.GetComponentsInChildren<VRCSceneDescriptor>(true)).ToArray();
            Require(descriptors.Length == 1 && descriptors[0].spawns != null && descriptors[0].spawns.Length > 0 &&
                    descriptors[0].spawns.All(t => t) &&
                    new[] { "WinterJump", "WinterSound", "NightTrain" }.All(n => roots.Any(g => g.name == n)),
                    "Expected the r6.1 or r7 City scene with spawns, train, jump and sound.");

            Plan plan = JsonUtility.FromJson<Plan>(Asset<TextAsset>(Folder + "plan.json").text);
            Require(plan != null && plan.replace != null && plan.replace.Length > 0 &&
                    plan.add != null && plan.add.Length > 0, "Invalid or incomplete plan.json.");
            var overlay = roots.SelectMany(g => g.GetComponentsInChildren<Transform>(true))
                               .Where(t => t.name == RootName).ToArray();
            Require(overlay.Length <= 1, "Duplicate R8 roots.");
            var state = new State { root = overlay.Length == 0 ? null : overlay[0].gameObject };
            bool installed = state.root;
            if (installed)
                Require(!state.root.transform.parent && Identity(state.root.transform) &&
                        state.root.transform.childCount == plan.add.Length && state.root.GetComponents<Component>().Length == 1 &&
                        !PrefabUtility.IsPartOfPrefabInstance(state.root), "Modified or incomplete R8 hierarchy.");

            var users = roots.SelectMany(g => g.GetComponentsInChildren<MeshFilter>(true))
                             .Where(f => f.sharedMesh).ToLookup(f => f.sharedMesh);
            if (!removing)
            {
                Require(plan.requiresR7, "Use the matching R8 plan with its R7 dependency.");
                CheckMarket(roots, users);
            }
            var sources = new HashSet<Mesh>();
            var payload = new HashSet<string>(StringComparer.Ordinal);
            Mesh Next(Row row)
            {
                Require(row != null && InFolder(row.mesh, Folder + "Meshes/", ".asset") && payload.Add(row.mesh),
                        "Invalid or duplicate R8 mesh in plan.json.");
                return Geometry(row.mesh);
            }

            foreach (Row row in plan.replace)
            {
                Mesh after = Next(row);
                string name = Path.GetFileNameWithoutExtension(row.original);
                bool mirror = row.original == City + "Meshes/ReflectedPrint.asset";
                Require(string.IsNullOrEmpty(row.material) && (mirror ||
                        (InFolder(row.original, City + "Meshes/", ".asset") && name.StartsWith("District_", StringComparison.Ordinal) &&
                         !name.EndsWith("_train", StringComparison.Ordinal))), "Unexpected source: " + row.original);
                Mesh before = Geometry(row.original);
                Require(sources.Add(before) && (!mirror || after.GetVertexAttributeDimension(VertexAttribute.TexCoord2) == 4),
                        "Duplicate source or missing reflection UV bounds: " + name);
                var active = users[installed ? after : before];
                Require(active.Count() == 1 && !users[installed ? before : after].Any(),
                        "Missing, duplicated or partially replaced " + name);
                MeshFilter filter = active.Single();
                Require(filter.name == name && !filter.transform.parent, "Wrong source hierarchy: " + name);
                string material = mirror ? "reflection" : name.Substring(name.LastIndexOf('_') + 1);
                RendererFor(filter, Surface(City + "Materials/" + material + ".mat"));
                state.swaps.Add((filter, before, after));
            }

            foreach (Row row in plan.add)
            {
                Mesh mesh = Next(row);
                string name = Path.GetFileNameWithoutExtension(row.mesh);
                Material material = Surface(row.material);
                if (material.shader.name == "Winter/WetPrint")
                    Require(mesh.GetVertexAttributeDimension(VertexAttribute.TexCoord2) == 4,
                            "Missing reflection UV bounds: " + name);
                Require(string.IsNullOrEmpty(row.original) && users[mesh].Count() == (installed ? 1 : 0),
                        "Invalid, reused or missing addition: " + name);
                if (installed)
                {
                    MeshFilter filter = users[mesh].Single();
                    var renderer = RendererFor(filter, material);
                    Require(filter.transform.parent == state.root.transform && filter.name == name &&
                            filter.transform.childCount == 0 && filter.GetComponents<Component>().Length == 3 &&
                            renderer.shadowCastingMode == ShadowCastingMode.Off && !renderer.receiveShadows &&
                            renderer.lightProbeUsage == LightProbeUsage.Off &&
                            renderer.reflectionProbeUsage == ReflectionProbeUsage.Off,
                            "Modified or foreign object under R8: " + name);
                }
                state.additions.Add((name, mesh, material));
            }
            Require(payload.SetEquals(AssetDatabase.FindAssets("t:Mesh", new[] { Folder + "Meshes" })
                    .Select(AssetDatabase.GUIDToAssetPath)), "R8 mesh inventory differs from plan.json.");
            return state;
        }

        private static void AddBatches(State state, string label)
        {
            // The exporter already groups static geometry by location/material.
            // Do not request a scene-wide rebake, static batching or new colliders.
            var root = new GameObject(RootName);
            Undo.RegisterCreatedObjectUndo(root, label);
            foreach (var item in state.additions)
            {
                var child = new GameObject(item.name);
                Undo.RegisterCreatedObjectUndo(child, label);
                Undo.SetTransformParent(child.transform, root.transform, label);
                var filter = Undo.AddComponent<MeshFilter>(child);
                var renderer = Undo.AddComponent<MeshRenderer>(child);
                Undo.RecordObjects(new UnityEngine.Object[] { filter, renderer }, label);
                filter.sharedMesh = item.mesh;
                renderer.sharedMaterial = item.material;
                renderer.shadowCastingMode = ShadowCastingMode.Off;
                renderer.receiveShadows = false;
                renderer.lightProbeUsage = LightProbeUsage.Off;
                renderer.reflectionProbeUsage = ReflectionProbeUsage.Off;
                renderer.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
            }
        }

        private static void Report(State state)
        {
            long removed = state.swaps.Sum(x => (long)x.before.GetIndexCount(0) / 3);
            long replaced = state.swaps.Sum(x => (long)x.after.GetIndexCount(0) / 3);
            long added = state.additions.Sum(x => (long)x.mesh.GetIndexCount(0) / 3);
            Debug.Log($"[Winter R8] {(state.root ? "Installed" : "Base scene")}. " +
                      $"{state.swaps.Count} swaps, {state.additions.Count} additional batches. " +
                      $"Triangle change from base: {replaced} - {removed} + {added} = {replaced - removed + added}.");
        }

        private static void Apply(bool install)
        {
            State state = Inspect(removing: !install);
            if ((bool)state.root == install)
            {
                Report(state);
                return;
            }

            string label = install ? "Install Winter R8" : "Restore original meshes and remove Winter R8";
            Undo.IncrementCurrentGroup();
            int group = Undo.GetCurrentGroup();
            Undo.SetCurrentGroupName(label);
            try
            {
                Undo.RegisterCompleteObjectUndo(state.swaps.Select(x => (UnityEngine.Object)x.filter).ToArray(), label);
                foreach (var item in state.swaps)
                    item.filter.sharedMesh = install ? item.after : item.before;
                if (install) AddBatches(state, label);
                else Undo.DestroyObjectImmediate(state.root);
                Undo.FlushUndoRecordObjects();
                State verified = Inspect(removing: !install);
                Require((bool)verified.root == install, "R8 post-check failed.");
                Undo.CollapseUndoOperations(group);
                EditorSceneManager.MarkSceneDirty(SceneManager.GetActiveScene());
                Report(verified);
                Debug.Log("[Winter R8] Review and save manually or use Undo. Remove R8 before R7.");
            }
            catch
            {
                Undo.FlushUndoRecordObjects();
                Undo.RevertAllDownToGroup(group);
                throw;
            }
            finally
            {
                Undo.IncrementCurrentGroup();
            }
        }

        [MenuItem(Menu + "Check active city")]
        public static void Preflight() => Report(Inspect());

        [MenuItem(Menu + "Install in active city")]
        public static void Install() => Apply(true);

        [MenuItem(Menu + "Validate installation")]
        public static void Validate()
        {
            State state = Inspect();
            Require(state.root, "R8 is not installed.");
            Report(state);
        }

        [MenuItem(Menu + "Remove from active city")]
        public static void Remove() => Apply(false);
    }
}
