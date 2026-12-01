using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace Prism283.GamePack.Editor
{
    /// <summary>
    /// Stage G0 Editor Orchestrator (strictly isolated under Assets/_PRISM/GamePack/Editor/).
    /// 1. Generates PrismShaderRegistry.asset + PrismCharacterShaders.shadervariants in GamePack/Resources/.
    /// 2. Creates a dedicated G0 PlayMode probe scene inside GamePack/Scenes/ without modifying any existing scene.
    /// 3. Launches TRUE PlayMode in batchmode, survives Domain Reload via SessionState, exits PlayMode and terminates Unity cleanly.
    /// </summary>
    [InitializeOnLoad]
    public static class PrismGamePackG0Editor
    {
        const string GamePackRoot = "Assets/_PRISM/GamePack";
        const string ResourcesDir = GamePackRoot + "/Resources";
        const string ScenesDir = GamePackRoot + "/Scenes";
        const string RegistryAssetPath = ResourcesDir + "/PrismShaderRegistry.asset";
        const string SvcAssetPath = ResourcesDir + "/PrismCharacterShaders.shadervariants";
        const string ProbeScenePath = ScenesDir + "/G0_RuntimeWardrobeProbe.unity";
        const string SourceOfficeScene = "Assets/_PRISM/Generated/Fuyuko18AKZN_Office0010.unity";
        const string SealedRefPrefabPath = "Assets/_PRISM/Generated/Characters/m_dress_0021_18pl01_00_m_hair_18_001_00000.prefab";

        const string BatchRunKey = "GamePackG0_BatchRun";
        const string BatchStartKey = "GamePackG0_StartTime";
        const string BatchExitCodeKey = "GamePackG0_ExitCode";

        static PrismGamePackG0Editor()
        {
            EditorApplication.update += WatchPlayModeProbe;
            EditorApplication.playModeStateChanged += OnPlayModeChanged;
        }

        static readonly string[] RequiredShaders =
        {
            "PRISM/CharacterOutline",
            "PRISM/Hair",
            "PRISM/HairBloom",
            "PRISM/EyeBall",
            "PRISM/FakeShadow",
            "PRISM/HoleMouth",
            "PRISM/MaskedRigid",
            "PRISM/CharacterUnlit",
            "PRISM/CharacterUnlitBloom",
            "PRISM/NormalTextureMaskBlend",
            "PRISM/TextureAddScrollCustom",
            "PRISM/TextureAddScrollLightAdjust",
            "PRISM/UnlitTransparent",
            "PRISM/PlaneDropShadow",
            "PRISM/AnimeSkybox",
            "Universal Render Pipeline/Unlit",
            "Universal Render Pipeline/Lit",
        };

        static void EnsureFolder(string path)
        {
            if (AssetDatabase.IsValidFolder(path)) return;
            string parent = Path.GetDirectoryName(path).Replace('\\', '/');
            EnsureFolder(parent);
            AssetDatabase.CreateFolder(parent, Path.GetFileName(path));
        }

        [MenuItem("PRISM/GamePack/G0 - Build Shader Registry & VariantCollection")]
        public static PrismShaderRegistry BuildShaderRegistryAndSvc()
        {
            EnsureFolder(ResourcesDir);

            var svc = AssetDatabase.LoadAssetAtPath<ShaderVariantCollection>(SvcAssetPath);
            if (!svc)
            {
                svc = new ShaderVariantCollection();
                AssetDatabase.CreateAsset(svc, SvcAssetPath);
            }
            else
            {
                svc.Clear();
            }

            var resolvedShaders = new List<Shader>();
            foreach (string sName in RequiredShaders)
            {
                var sh = Shader.Find(sName);
                if (!sh)
                {
                    Debug.LogError($"[GamePack G0] Required shader not found: {sName}");
                    continue;
                }
                resolvedShaders.Add(sh);

                TryAddVariant(svc, sh, PassType.ScriptableRenderPipeline, Array.Empty<string>());
                TryAddVariant(svc, sh, PassType.ScriptableRenderPipeline, new[] { "_PRISM_RECEIVE_SELF_SHADOW" });

                if (sName == "PRISM/CharacterOutline" || sName == "PRISM/Hair" || sName == "PRISM/HairBloom")
                {
                    TryAddVariant(svc, sh, PassType.ScriptableRenderPipeline, new[] { "_SPECULAR_ON" });
                    TryAddVariant(svc, sh, PassType.ScriptableRenderPipeline, new[] { "_SPECULAR_ON", "_PRISM_RECEIVE_SELF_SHADOW" });
                    TryAddVariant(svc, sh, PassType.ScriptableRenderPipeline, new[] { "_PRISM_RECEIVE_SELF_SHADOW", "ENABLE_DEPTH_OFFSET_RIM_LIGHT" });
                    TryAddVariant(svc, sh, PassType.ScriptableRenderPipeline, new[] { "_SPECULAR_ON", "_PRISM_RECEIVE_SELF_SHADOW", "ENABLE_DEPTH_OFFSET_RIM_LIGHT" });
                    TryAddVariant(svc, sh, PassType.ScriptableRenderPipeline, new[] { "_PRISM_RECEIVE_SELF_SHADOW", "ENABLE_TOON_RIM_LIGHT" });
                    TryAddVariant(svc, sh, PassType.ShadowCaster, Array.Empty<string>());
                }
                else if (sName == "Universal Render Pipeline/Unlit")
                {
                    TryAddVariant(svc, sh, PassType.ScriptableRenderPipeline, new[] { "_SURFACE_TYPE_TRANSPARENT" });
                    TryAddVariant(svc, sh, PassType.ScriptableRenderPipeline, new[] { "_ALPHATEST_ON" });
                }
            }
            EditorUtility.SetDirty(svc);

            var reg = AssetDatabase.LoadAssetAtPath<PrismShaderRegistry>(RegistryAssetPath);
            if (!reg)
            {
                reg = ScriptableObject.CreateInstance<PrismShaderRegistry>();
                AssetDatabase.CreateAsset(reg, RegistryAssetPath);
            }
            reg.variantCollection = svc;
            reg.shaders = resolvedShaders;
            reg.planeDropShadowTexture = AssetDatabase.LoadAssetAtPath<Texture2D>(
                "Assets/_PRISM/Generated/Textures/ml4ak5a/tx_lv_000_planedropshadow01.png");
            reg.hairRingA = AssetDatabase.LoadAssetAtPath<Cubemap>("Assets/_PRISM/Generated/Textures/Cubemaps/hair_ring_a.asset");
            reg.hairRingB = AssetDatabase.LoadAssetAtPath<Cubemap>("Assets/_PRISM/Character/HairRingB.asset");
            reg.hairRingC = AssetDatabase.LoadAssetAtPath<Cubemap>("Assets/_PRISM/Generated/Textures/Cubemaps/hair_ring_c.asset");
            reg.hairRingD = AssetDatabase.LoadAssetAtPath<Cubemap>("Assets/_PRISM/Generated/Textures/Cubemaps/hair_ring_d.asset");
            reg.hairRingE = AssetDatabase.LoadAssetAtPath<Cubemap>("Assets/_PRISM/Generated/Textures/Cubemaps/hair_ring_e.asset");

            EditorUtility.SetDirty(reg);
            AssetDatabase.SaveAssets();
            Debug.Log($"[GamePack G0] Built {RegistryAssetPath}: {resolvedShaders.Count} shaders, {svc.variantCount} SVC variants.");
            return reg;
        }

        static void TryAddVariant(ShaderVariantCollection svc, Shader sh, PassType passType, string[] keywords)
        {
            try
            {
                var sv = new ShaderVariantCollection.ShaderVariant(sh, passType, keywords);
                svc.Add(sv);
            }
            catch
            {
                // Ignore pass/keyword combinations not defined on this particular shader
            }
        }

        [MenuItem("PRISM/GamePack/G0 - Prepare Probe Scene")]
        public static void PrepareG0ProbeScene()
        {
            BuildShaderRegistryAndSvc();
            EnsureFolder(ScenesDir);

            // Open benchmark office scene read-only and save a separate isolated copy inside GamePack/Scenes/
            var scene = EditorSceneManager.OpenScene(SourceOfficeScene, OpenSceneMode.Single);
            foreach (var drv in Object.FindObjectsByType<PrismExpressionAndMouthDriver>(FindObjectsSortMode.None))
                Object.DestroyImmediate(drv.gameObject);

            var runnerGo = new GameObject("G0_RuntimeWardrobeProbeRunner");
            var probe = runnerGo.AddComponent<PrismG0PlayModeProbe>();
            probe.sealedReferencePrefab = AssetDatabase.LoadAssetAtPath<GameObject>(SealedRefPrefabPath);

            if (!EditorSceneManager.SaveScene(scene, ProbeScenePath))
                throw new IOException("Failed to save G0 probe scene: " + ProbeScenePath);

            Debug.Log("[GamePack G0] Prepared isolated probe scene: " + ProbeScenePath);
        }

        /// <summary>
        /// Batchmode entry point: builds registry + probe scene, enters TRUE PlayMode,
        /// survives domain reload via SessionState, exits PlayMode and terminates Unity cleanly.
        /// Invoke WITHOUT -quit so Unity stays alive across PlayMode frames.
        /// </summary>
        public static void RunG0PlayModeProbeBatch()
        {
            try
            {
                PrepareG0ProbeScene();
                EditorSceneManager.OpenScene(ProbeScenePath, OpenSceneMode.Single);
                SessionState.SetBool(BatchRunKey, true);
                SessionState.SetFloat(BatchStartKey, (float)EditorApplication.timeSinceStartup);
                SessionState.SetInt(BatchExitCodeKey, -1);
                EditorApplication.EnterPlaymode();
            }
            catch (Exception ex)
            {
                SessionState.SetBool(BatchRunKey, false);
                Debug.LogException(ex);
                EditorApplication.Exit(1);
            }
        }

        static void OnPlayModeChanged(PlayModeStateChange state)
        {
            if (state == PlayModeStateChange.EnteredEditMode && SessionState.GetBool(BatchRunKey, false))
            {
                int code = SessionState.GetInt(BatchExitCodeKey, -1);
                if (code >= 0)
                {
                    SessionState.SetBool(BatchRunKey, false);
                    Debug.Log($"[GamePack G0] Back in EditMode. Exiting Unity cleanly with code {code}.");
                    EditorApplication.Exit(code);
                }
            }
        }

        static void WatchPlayModeProbe()
        {
            if (!SessionState.GetBool(BatchRunKey, false)) return;
            if (SessionState.GetInt(BatchExitCodeKey, -1) >= 0) return;

            float start = SessionState.GetFloat(BatchStartKey, 0f);
            double elapsed = EditorApplication.timeSinceStartup - start;
            if (elapsed > 300.0)
            {
                SessionState.SetInt(BatchExitCodeKey, 2);
                Debug.LogError("[GamePack G0] Timeout (>300s) waiting for PlayMode probe.");
                if (EditorApplication.isPlaying) EditorApplication.ExitPlaymode();
                else { SessionState.SetBool(BatchRunKey, false); EditorApplication.Exit(2); }
                return;
            }

            if (EditorApplication.isPlaying && PrismG0PlayModeProbe.ProbeFinished)
            {
                bool passed = PrismG0PlayModeProbe.ProbePassed;
                int exitCode = passed ? 0 : 1;
                SessionState.SetInt(BatchExitCodeKey, exitCode);
                Debug.Log($"[GamePack G0] PlayMode probe finished. passed={passed}, reason={PrismG0PlayModeProbe.ProbeFailureReason}");
                EditorApplication.ExitPlaymode();
            }
        }

        [MenuItem("PRISM/GamePack/G1 - Verify CatalogV1 Runtime Store")]
        public static void VerifyG1CatalogStoreBatch()
        {
            var swBoot = System.Diagnostics.Stopwatch.StartNew();
            var store = new PrismCatalogStore();
            swBoot.Stop();

            if (store.Ui.characters.Count != 28)
                throw new InvalidOperationException($"Expected 28 characters, got {store.Ui.characters.Count}");
            if (store.Motions.admotSitwaitByDressId.Count != 122)
                throw new InvalidOperationException($"Expected 122 admots, got {store.Motions.admotSitwaitByDressId.Count}");

            string[] samples =
            {
                "m_head_01", "m_head_18", "m_head_28",
                "m_dress_0021_18pl01_00", "m_dress_0791_vogr01_00", "m_dress_0617_bowgil_00",
                "m_hair_06_001_00000", "m_hair_18_003_00000", "m_hair_28_001_00000",
                "m_acce_10055_06uvbk_00_06", "m_acce_71000_nonedr_00_06", "m_acce_80234_01ftsr_l1_01", "m_acce_92387_03anwu_00_03"
            };

            var swCold = System.Diagnostics.Stopwatch.StartNew();
            foreach (var name in samples)
            {
                var mod = store.GetModule(name);
                if (mod == null) throw new InvalidOperationException("Missing module in CatalogV1: " + name);
                foreach (var md in mod.matDeps)
                {
                    var mm = store.GetMaterial(md);
                    if (mm == null || string.IsNullOrEmpty(mm.shader))
                        throw new InvalidOperationException($"Missing/empty shader for {md} on {name}");
                }
            }
            swCold.Stop();

            var swWarm = System.Diagnostics.Stopwatch.StartNew();
            for (int r = 0; r < 100; r++)
            {
                foreach (var name in samples)
                    if (store.GetModule(name) == null) throw new InvalidOperationException("Warm miss: " + name);
            }
            swWarm.Stop();

            string summary = $"[GamePack G1] PASS | Boot={swBoot.Elapsed.TotalMilliseconds:F1}ms | Cold13Mods={swCold.Elapsed.TotalMilliseconds:F1}ms (avg={swCold.Elapsed.TotalMilliseconds / samples.Length:F2}ms/mod) | Warm1300Lookups={swWarm.Elapsed.TotalMilliseconds:F3}ms | Chars={store.Ui.characters.Count} | Costumes={store.Ui.costumes.Count} | Hairs={store.Ui.hairstyles.Count} | Acces={store.Ui.accessories.Count} | Admots={store.Motions.admotSitwaitByDressId.Count} | LoadedShards={store.LoadedShardCount}";
            Debug.Log(summary);
            File.AppendAllText(@"D:\283_World\_review_packs\g1_full_catalog\g1_catalog_audit.txt", "\n\nUnity C# Runtime Verification:\n" + summary + "\n");
        }
    }
}
