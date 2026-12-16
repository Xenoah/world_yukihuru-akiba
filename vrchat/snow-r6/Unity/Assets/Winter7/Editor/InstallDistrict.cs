// Manual, additive edit of the active scene only. No file opens, saves or uploads.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UdonSharpEditor;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using VRC.SDK3.Components;
using VRC.Udon;

namespace WinterDistrict.R7
{
    public static class InstallDistrict
    {
        private const string Menu = "Winter/R7/";
        private const string Folder = "Assets/Winter7/";
        private const string RootName = "[Winter R7] Crowd and market";
        private const string Program = Folder + "Runtime/CrowdObserver.asset";

        private sealed class Batch
        {
            public string name;
            public Mesh mesh;
            public Material material;
            public bool crowd;
        }

        private static void Check(bool ok, string message)
        {
            if (!ok) throw new InvalidOperationException("[Winter R7] " + message);
        }

        private static GameObject Locate()
        {
            Scene scene = SceneManager.GetActiveScene();
            Check(!EditorApplication.isPlayingOrWillChangePlaymode && !EditorApplication.isCompiling &&
                  !EditorApplication.isUpdating && PrefabStageUtility.GetCurrentPrefabStage() == null &&
                  SceneManager.sceneCount == 1 && scene.IsValid() && scene.isLoaded,
                  "Open the City scene alone in Edit mode and wait for the import to finish.");
            GameObject[] roots = scene.GetRootGameObjects();
            var descriptors = roots.SelectMany(g => g.GetComponentsInChildren<VRCSceneDescriptor>(true)).ToArray();
            Check(descriptors.Length == 1 && descriptors[0].spawns != null && descriptors[0].spawns.Length > 0 &&
                  new[] { "WinterJump", "WinterSound", "NightTrain" }.All(n => roots.Any(g => g.name == n)),
                  "Expected an r6.1 City with its descriptor, spawns, train, sound and jump.");
            var patches = roots.Where(g => g.name == RootName).ToArray();
            var observers = roots.SelectMany(g => g.GetComponentsInChildren<CrowdObserver>(true)).ToArray();
            Check((patches.Length == 0 && observers.Length == 0) ||
                  (patches.Length == 1 && observers.Length == 1 && observers[0].gameObject == patches[0]),
                  "Duplicate, moved or unrelated R7 object. Inspect the hierarchy before continuing.");
            return patches.FirstOrDefault();
        }

        private static List<Batch> ReadAssets()
        {
            var program = UdonSharpEditorUtility.GetUdonSharpProgramAsset(typeof(CrowdObserver));
            Check(program && AssetDatabase.GetAssetPath(program) == Program,
                  "Import the CrowdObserver UdonSharp program and compile all UdonSharp programs first.");
            var compiled = new SerializedObject(program).FindProperty("serializedUdonProgramAsset")
                           ?.objectReferenceValue as AbstractSerializedUdonProgramAsset;
            Check(compiled && compiled.GetSerializedProgramSize() > 0,
                  "Missing CrowdObserver bytecode. Compile all UdonSharp programs first.");
            const string meshFolder = Folder + "Meshes";
            Check(AssetDatabase.IsValidFolder(meshFolder), "Missing " + meshFolder);
            var result = new List<Batch>();
            foreach (string path in AssetDatabase.FindAssets("t:Mesh", new[] { meshFolder })
                         .Select(AssetDatabase.GUIDToAssetPath).OrderBy(p => p, StringComparer.Ordinal))
            {
                string name = Path.GetFileNameWithoutExtension(path);
                bool crowd = name.StartsWith("Crowd7_", StringComparison.Ordinal);
                Check((crowd || name.StartsWith("Market7", StringComparison.Ordinal) && name.Contains("_")) &&
                      path == meshFolder + "/" + name + ".asset", "Unexpected mesh " + path);
                Mesh mesh = AssetDatabase.LoadAssetAtPath<Mesh>(path);
                Check(mesh && mesh.vertexCount > 0 && mesh.subMeshCount == 1 &&
                      mesh.GetTopology(0) == MeshTopology.Triangles && mesh.GetIndexCount(0) > 0 &&
                      mesh.bounds.size.sqrMagnitude > 0, "Invalid mesh " + path);
                string suffix = name.Substring(name.LastIndexOf('_') + 1);
                string matPath = crowd ? Folder + "Materials/Crowd.mat" : "Assets/City/Materials/" + suffix + ".mat";
                Material mat = AssetDatabase.LoadAssetAtPath<Material>(matPath);
                Check(mat && mat.shader && mat.shader.name != "Hidden/InternalErrorShader" &&
                      !ShaderUtil.ShaderHasError(mat.shader), "Missing material or shader error at " + matPath);
                if (crowd)
                    Check(mat.HasProperty("_LocalFeet") && mat.HasProperty("_Density") &&
                          mat.GetVector("_LocalFeet").w == 0f, "Invalid crowd material " + matPath);
                result.Add(new Batch { name = name, mesh = mesh, material = mat, crowd = crowd });
            }
            Check(result.Any(b => b.crowd) && result.Any(b => !b.crowd), "Missing crowd or market meshes.");
            return result;
        }

        private static void Edit(string label, Action action)
        {
            Undo.IncrementCurrentGroup();
            int group = Undo.GetCurrentGroup();
            Undo.SetCurrentGroupName(label);
            try
            {
                action();
                Undo.CollapseUndoOperations(group);
                EditorSceneManager.MarkSceneDirty(SceneManager.GetActiveScene());
                Debug.Log("[Winter R7] " + label + ". Review and save manually, or Undo.");
            }
            catch
            {
                Undo.RevertAllDownToGroup(group);
                throw;
            }
        }

        private static void Bind(CrowdObserver observer, MeshRenderer[] batches, float density)
        {
            var backing = UdonSharpEditorUtility.GetBackingUdonBehaviour(observer);
            Check(backing && backing.ProgramSize > 0, "No compiled backing UdonBehaviour.");
            Undo.RecordObjects(new UnityEngine.Object[] { observer, backing }, "Configure local crowd");
            backing.SyncMethod = VRC.SDKBase.Networking.SyncType.None;
            observer.batches = batches;
            observer.density = density;
            UdonSharpEditorUtility.CopyProxyToUdon(observer);
            Check(backing.publicVariables.TryGetVariableValue<MeshRenderer[]>(nameof(observer.batches), out var assigned)
                  && assigned != null && assigned.SequenceEqual(batches) &&
                  backing.publicVariables.TryGetVariableValue<float>(nameof(observer.density), out float assignedDensity)
                  && assignedDensity == density, "Udon public variable transfer failed.");
            EditorUtility.SetDirty(observer);
            EditorUtility.SetDirty(backing);
        }

        [MenuItem(Menu + "Install in active city")]
        public static void Install()
        {
            GameObject existing = Locate();
            var assets = ReadAssets();
            if (existing)
            {
                Verify(existing, assets);
                return;
            }
            Edit("Install Winter R7", () =>
            {
                var root = new GameObject(RootName);
                Undo.RegisterCreatedObjectUndo(root, "Create Winter R7");
                var batches = new List<MeshRenderer>();
                foreach (Batch b in assets)
                {
                    var child = new GameObject(b.name);
                    Undo.RegisterCreatedObjectUndo(child, "Create " + b.name);
                    Undo.SetTransformParent(child.transform, root.transform, "Parent " + b.name);
                    var filter = Undo.AddComponent<MeshFilter>(child);
                    var renderer = Undo.AddComponent<MeshRenderer>(child);
                    Undo.RecordObjects(new UnityEngine.Object[] { filter, renderer }, "Assign " + b.name);
                    filter.sharedMesh = b.mesh;
                    renderer.sharedMaterial = b.material;
                    renderer.shadowCastingMode = ShadowCastingMode.Off;
                    renderer.receiveShadows = false;
                    renderer.lightProbeUsage = LightProbeUsage.Off;
                    renderer.reflectionProbeUsage = ReflectionProbeUsage.Off;
                    renderer.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
                    renderer.allowOcclusionWhenDynamic = !b.crowd;
                    if (b.crowd) batches.Add(renderer);
                }
                var observer = UdonSharpUndo.AddComponent<CrowdObserver>(root);
                Bind(observer, batches.ToArray(), 1f);
                Verify(root, assets);
            });
        }

        private static bool Identity(Transform t)
        {
            return t.localPosition == Vector3.zero && t.localRotation == Quaternion.identity &&
                   t.localScale == Vector3.one;
        }

        // Refuse to remove anything that the installer cannot account for.
        private static CrowdObserver Verify(GameObject root, List<Batch> assets)
        {
            Check(root, "R7 is not installed.");
            var observer = root.GetComponent<CrowdObserver>();
            var backing = UdonSharpEditorUtility.GetBackingUdonBehaviour(observer);
            Check(backing && backing.gameObject == root && backing.ProgramSize > 0 &&
                  backing.SyncMethod == VRC.SDKBase.Networking.SyncType.None &&
                  AssetDatabase.GetAssetPath(backing.programSource) == Program &&
                  root.GetComponents<Component>().Length == 3 && Identity(root.transform) &&
                  root.transform.childCount == assets.Count, "Modified R7 root or invalid program.");
            var batches = new List<MeshRenderer>();
            long crowdTriangles = 0, marketTriangles = 0;
            foreach (Batch b in assets)
            {
                Transform t = root.transform.Find(b.name);
                Check(t && t.childCount == 0 && t.GetComponents<Component>().Length == 3 &&
                      Identity(t) && !t.gameObject.isStatic, "Modified R7 child " + b.name);
                var filter = t.GetComponent<MeshFilter>();
                var renderer = t.GetComponent<MeshRenderer>();
                Check(filter && filter.sharedMesh == b.mesh && renderer && renderer.sharedMaterials.Length == 1 &&
                      renderer.sharedMaterial == b.material && renderer.shadowCastingMode == ShadowCastingMode.Off &&
                      !renderer.receiveShadows && renderer.lightProbeUsage == LightProbeUsage.Off &&
                      renderer.reflectionProbeUsage == ReflectionProbeUsage.Off, "Invalid batch " + b.name);
                long triangles = b.mesh.GetIndexCount(0) / 3;
                if (b.crowd)
                {
                    batches.Add(renderer);
                    crowdTriangles += triangles;
                }
                else marketTriangles += triangles;
            }
            Check(observer.batches != null && observer.batches.SequenceEqual(batches),
                  "Crowd renderer references do not match the installed batches.");
            Debug.Log($"[Winter R7] Crowd {batches.Count} batches / {crowdTriangles} tris, " +
                      $"market {assets.Count - batches.Count} batches / {marketTriangles} tris, " +
                      $"local density {observer.density}, Udon program {backing.ProgramSize} bytes.");
            return observer;
        }

        [MenuItem(Menu + "Validate installation")]
        public static void Validate() => Verify(Locate(), ReadAssets());

        [MenuItem(Menu + "Remove from active city")]
        public static void Remove()
        {
            GameObject root = Locate();
            Verify(root, ReadAssets());
            Edit("Remove Winter R7", () => Undo.DestroyObjectImmediate(root));
        }

        private static void Density(float value)
        {
            var observer = Verify(Locate(), ReadAssets());
            Edit("Set play-mode crowd density to " + value, () => Bind(observer, observer.batches, value));
        }

        [MenuItem(Menu + "Density/Full")]
        public static void Full() => Density(1f);
        [MenuItem(Menu + "Density/Half")]
        public static void Half() => Density(0.5f);
        [MenuItem(Menu + "Density/Off")]
        public static void Off() => Density(0f);
    }
}
