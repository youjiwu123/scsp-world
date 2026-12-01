using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using Newtonsoft.Json;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Playables;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Object = UnityEngine.Object;

namespace Prism283.GamePack
{
    /// <summary>
    /// Stage G0 Runtime Minimal Feasibility Probe (runs in TRUE PlayMode, zero UnityEditor API).
    /// Verifies:
    ///   1. Direct .scsp-cache UnityFS\0 AssetBundle streaming & dynamic assembly (head+dress+hair+acce)
    ///   2. Native material takeover to sealed PRISM/* shaders + ShaderVariantCollection warmup
    ///   3. Dialogue B P2 rules (heterochromia _IrisUV clone, makeup skin sync, tinted lens StencilReadMask,
    ///      eyepatch applyMaterialDataList, TeethJewelry head teeth hide, vogr01 SwitchModel)
    ///   4. Runtime JSON cloth/collider feed into PrismClothAndColliderDriver during live PlayMode LateUpdate
    ///   5. 10x consecutive wardrobe swap stress test with RefCounted AssetBundle.Unload(true) & 0 leaks/errors
    /// </summary>
    public sealed class PrismG0PlayModeProbe : MonoBehaviour
    {
        public GameObject sealedReferencePrefab;
        public string manifestPath = "Assets/_PRISM/GamePack/StreamingData/g0_manifest.json";
        public string outputDir = "../_review_packs/g0_runtime_wardrobe_4k";
        public string poseBundleHash = "ZAT4RZW5UH7VQUP5QTR52NBXZE"; // motp_00_00105_lp.anim (Tokonatsu-B)

        public static bool ProbeFinished { get; private set; }
        public static bool ProbePassed { get; private set; }
        public static string ProbeFailureReason { get; private set; }

        readonly List<string> consoleErrors = new List<string>();
        readonly List<string> consoleWarnings = new List<string>();

        sealed class SwapTelemetry
        {
            public int swapIndex;
            public string label;
            public double totalMs;
            public double bundleLoadMs;
            public double instantiateAndBindMs;
            public double materialRemapMs;
            public double clothBindMs;
            public int vaultBundlesAfterSwap;
            public int vaultRefsAfterSwap;
            public int unityLoadedBundlesAfterSwap;
            public int pinkMaterials;
            public int clothGroups;
            public int capsuleColliders;
            public int headOverridesApplied;
            public bool teethReplaced;
            public int missingTangentMeshes;
            public int totalSkinnedMeshes;
            public float maxClothBoneStretchPct;
            public List<string> switchModelLog;
            public int meshObjCount;
            public int texObjCount;
            public int matObjCount;
        }

        sealed class ProbeReport
        {
            public string timestamp;
            public bool isPlaying;
            public string unityVersion;
            public bool shaderRegistryLoaded;
            public int registeredShadersCount;
            public bool variantCollectionWarmedUp;
            public int variantCollectionVariantCount;
            public int baselineMeshCount;
            public int baselineTexCount;
            public int baselineMatCount;
            public int finalMeshCount;
            public int finalTexCount;
            public int finalMatCount;
            public int finalVaultBundles;
            public int finalVaultRefs;
            public int finalUnityLoadedBundles;
            public int totalVaultLoadCalls;
            public int totalVaultUnloadCalls;
            public double avgSwapMs;
            public double warmSwapAvgMs;
            public double refVsRuntimeMeanRgbDiff;
            public double refVsRuntimePctWithinTol5;
            public int consoleErrorCount;
            public int consoleWarningCount;
            public List<string> consoleErrorSamples = new List<string>();
            public List<string> consoleWarningSamples = new List<string>();
            public List<SwapTelemetry> swaps = new List<SwapTelemetry>();
            public bool allHardCriteriaPass;
            public List<string> failures = new List<string>();
        }

        void OnEnable()
        {
            Application.logMessageReceived += HandleLog;
        }

        void OnDisable()
        {
            Application.logMessageReceived -= HandleLog;
        }

        void HandleLog(string condition, string stackTrace, LogType type)
        {
            if (type == LogType.Error || type == LogType.Exception || type == LogType.Assert)
                consoleErrors.Add($"[{type}] {condition}");
            else if (type == LogType.Warning)
                consoleWarnings.Add(condition);
        }

        IEnumerator Start()
        {
            Debug.Log("[G0 Probe] Start() entered in PlayMode=" + Application.isPlaying);
            ProbeFinished = false;
            ProbePassed = false;
            ProbeFailureReason = null;

            yield return RunProbeCoroutine();
        }

        IEnumerator RunProbeCoroutine()
        {
            Directory.CreateDirectory(outputDir);
            string shotDir = Path.Combine(outputDir, "4k");
            Directory.CreateDirectory(shotDir);

            var report = new ProbeReport
            {
                timestamp = DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss"),
                isPlaying = Application.isPlaying,
                unityVersion = Application.unityVersion
            };

            PrismBundleVault vault = null;
            AssetBundle poseAb = null;
            PrismRuntimeCharacterHandle activeHandle = null;
            PlayableGraph activeGraph = default;
            Avatar activeAvatar = null;
            GameObject activeRefInstance = null;

            void CleanupPose()
            {
                if (activeGraph.IsValid()) activeGraph.Destroy();
                activeGraph = default;
                if (activeAvatar) { Destroy(activeAvatar); activeAvatar = null; }
            }

            try
            {
                var cam = Camera.main ?? FindFirstObjectByType<Camera>();
                var globals = FindFirstObjectByType<PrismCharacterGlobalManager>();
                if (!cam || !globals)
                    throw new InvalidOperationException("Missing Camera or PrismCharacterGlobalManager in G0 probe scene.");

                // Apply Dialogue A's sealed High4K Day profile
                cam.clearFlags = CameraClearFlags.Skybox;
                cam.allowHDR = false;
                cam.allowMSAA = true;
                globals.skyMode = PrismCharacterGlobalManager.OfficeSkyMode.AnimeProceduralSkybox;
                globals.syncOfficeInterior = true;
                globals.ApplyQualityTier(PrismCharacterGlobalManager.QualityTier.High4K, cam);
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);

                float floorTopY = 0f;
                var office = GameObject.Find("DioramaBackground_0001_0101") ?? GameObject.Find("dioramabackground_0001_0101");
                if (office)
                {
                    foreach (var mr in office.GetComponentsInChildren<MeshRenderer>(true))
                        if (mr.name.Equals("Office_Living_floormat", StringComparison.OrdinalIgnoreCase))
                            floorTopY = Mathf.Max(floorTopY, mr.bounds.max.y);
                }
                float groundY = -0.001f;
                float shadowY = Mathf.Max(groundY, floorTopY) + 0.004f;

                // Standard Office 00 kitchen calibration shot (matches Dialogue A+B 4K framing)
                Vector3 standPos = new Vector3(-0.85f, groundY, -0.30f);
                float standYaw = 84f;
                Vector3 fullBodyCamPos = new Vector3(1.12f, 1.48f, -0.10f);
                Vector3 fullBodyAim = new Vector3(-0.85f, 0.94f, -0.34f);

                // Load Shader Registry & warm up ShaderVariantCollection
                var registry = PrismShaderRegistry.LoadDefault();
                if (!registry) throw new InvalidOperationException("PrismShaderRegistry asset missing in Resources!");
                registry.WarmUpIfNeeded();
                report.shaderRegistryLoaded = true;
                report.registeredShadersCount = registry.shaders != null ? registry.shaders.Count : 0;
                report.variantCollectionWarmedUp = registry.variantCollection != null && registry.variantCollection.isWarmedUp;
                report.variantCollectionVariantCount = registry.variantCollection != null ? registry.variantCollection.variantCount : 0;

                var manifest = PrismG0Manifest.LoadFromFile(manifestPath);
                vault = new PrismBundleVault(manifest.cacheDir, manifest.dmmFallbackDir, manifest.bundles);
                var assembler = new PrismRuntimeCharacterAssembler(manifest, vault, registry);

                // Load pose clip directly from .scsp-cache via UnityFS\0 offset
                string posePath = Path.Combine(manifest.cacheDir, poseBundleHash);
                ulong poseOff = PrismBundleVault.DetectUnityFsOffset(posePath);
                poseAb = AssetBundle.LoadFromFile(posePath, 0u, poseOff);
                AnimationClip poseClip = poseAb ? poseAb.LoadAllAssets<AnimationClip>().FirstOrDefault() : null;
                if (!poseClip) throw new InvalidOperationException("Failed to load pose clip from " + posePath);

                // =========================================================================
                // PART A: 1:1 Reference Capture (Dialogue A+B Sealed Prefab)
                // =========================================================================
                byte[] refPngBytes = null;
                if (sealedReferencePrefab != null)
                {
                    activeRefInstance = Instantiate(sealedReferencePrefab);
                    activeRefInstance.name = "SealedRef_Fuyuko_18pl01";
                    ApplyPoseAndSmile(activeRefInstance, poseClip, standPos, standYaw, shadowY, 0.12f, openMouthSmile: false, ref activeGraph, ref activeAvatar);

                    var refCloth = activeRefInstance.GetComponentInChildren<PrismClothAndColliderDriver>(true);
                    if (refCloth) { refCloth.floorY = groundY; refCloth.ResetToRestAndWarmup(30, 1f / 60f); }
                    for (int f = 0; f < 10; f++) yield return null;

                    PositionCamera(cam, fullBodyCamPos, fullBodyAim, 42f);
                    yield return null;
                    refPngBytes = Capture4K(cam, 2160, 2880, Path.Combine(shotDir, "01_REF_SealedPrefab_Fuyuko_18pl01.png"));

                    CleanupPose();
                    Destroy(activeRefInstance);
                    activeRefInstance = null;
                    yield return null;
                }

                // Snapshot clean memory baseline BEFORE starting the 10-swap stress test
                yield return Resources.UnloadUnusedAssets();
                GC.Collect();
                yield return null;
                report.baselineMeshCount = Resources.FindObjectsOfTypeAll<Mesh>().Length;
                report.baselineTexCount = Resources.FindObjectsOfTypeAll<Texture2D>().Length;
                report.baselineMatCount = Resources.FindObjectsOfTypeAll<Material>().Length;

                // =========================================================================
                // PART B: 10-Swap Continuous PlayMode Stress Test + 4K Captures
                // =========================================================================
                var swapPlan = new List<PrismRuntimeCharacterRequest>
                {
                    // Swap 1: 1:1 Parity Match vs Sealed Prefab (Fuyuko 18pl01)
                    new PrismRuntimeCharacterRequest
                    {
                        label = "01_Fuyuko_18pl01_ParityMatch",
                        charaId = 18,
                        dressModule = "m_dress_0021_18pl01_00",
                        hairModule = "m_hair_18_001_00000",
                        isLiveWearable = true
                    },
                    // Swap 2: Fuyuko dress + hair swap + lens + teeth
                    new PrismRuntimeCharacterRequest
                    {
                        label = "02_Fuyuko_18akzn_HairSwap_Lens_Teeth",
                        charaId = 18,
                        dressModule = "m_dress_2163_18akzn_00",
                        hairModule = "m_hair_18_003_00000",
                        accessoryModules = new List<string> { "m_acce_81007_nonedr_l1_18", "m_acce_71000_nonedr_00_18" }
                    },
                    // Swap 3: High-Difficulty Combo #1 (Sakuya vogr01 Unit1 + AltHair + Heterochromia L/R + Makeup + Tinted Sunglasses + TeethJewelry!)
                    new PrismRuntimeCharacterRequest
                    {
                        label = "03_Sakuya_vogr01_U1_Hetero_Sunglasses_Teeth",
                        charaId = 6,
                        dressModule = "m_dress_0791_vogr01_00",
                        hairModule = "m_hair_06_003_00000",
                        accessoryModules = new List<string>
                        {
                            "m_acce_80234_01ftsr_l1_01",
                            "m_acce_81007_nonedr_r1_06",
                            "m_acce_90133_06nbbr_all_06",
                            "m_acce_11033_nonedr_00_01",
                            "m_acce_71000_nonedr_00_06"
                        },
                        switchSelections = new Dictionary<string, int> { { "VOYGER01", 1 } }
                    },
                    // Swap 4: High-Difficulty Combo #2 (Sakuya vogr01 Unit3 + Eyepatch applyMaterialDataList + Right Lens + Makeup)
                    new PrismRuntimeCharacterRequest
                    {
                        label = "04_Sakuya_vogr01_U3_Eyepatch_Makeup_LensR",
                        charaId = 6,
                        dressModule = "m_dress_0791_vogr01_00",
                        hairModule = "m_hair_06_001_00000",
                        accessoryModules = new List<string>
                        {
                            "m_acce_81007_nonedr_r1_06",
                            "m_acce_90055_06uvbk_00_06",
                            "m_acce_10055_06uvbk_00_06"
                        },
                        switchSelections = new Dictionary<string, int> { { "VOYGER01", 3 } }
                    },
                    // Swap 5: Sakuya 06nbbr + Pink Tinted Glasses + Heterochromia
                    new PrismRuntimeCharacterRequest
                    {
                        label = "05_Sakuya_06nbbr_PinkLens_Hetero",
                        charaId = 6,
                        dressModule = "m_dress_0133_06nbbr_00",
                        hairModule = "m_hair_06_003_00000",
                        accessoryModules = new List<string>
                        {
                            "m_acce_80234_01ftsr_l1_01",
                            "m_acce_81007_nonedr_r1_06",
                            "m_acce_11036_nonedr_00_20"
                        }
                    },
                    // Swap 6: Fuyuko SwayString dress (0617_bowgil) + HairSwap + Lens + Teeth
                    new PrismRuntimeCharacterRequest
                    {
                        label = "06_Fuyuko_0617bowgil_SwayString_ClothSim",
                        charaId = 18,
                        dressModule = "m_dress_0617_bowgil_00",
                        hairModule = "m_hair_18_003_00000",
                        accessoryModules = new List<string> { "m_acce_81007_nonedr_l1_18", "m_acce_71000_nonedr_00_18" }
                    },
                    // Swap 7: Sakuya vogr01 Unit0 + Sunglasses
                    new PrismRuntimeCharacterRequest
                    {
                        label = "07_Sakuya_vogr01_U0_Sunglasses",
                        charaId = 6,
                        dressModule = "m_dress_0791_vogr01_00",
                        hairModule = "m_hair_06_001_00000",
                        accessoryModules = new List<string> { "m_acce_11033_nonedr_00_01" },
                        switchSelections = new Dictionary<string, int> { { "VOYGER01", 0 } }
                    },
                    // Swap 8: Fuyuko 18pl01 RoomShoes + AltHair + Pink Glasses
                    new PrismRuntimeCharacterRequest
                    {
                        label = "08_Fuyuko_18pl01_RoomShoes_PinkGlasses",
                        charaId = 18,
                        dressModule = "m_dress_0021_18pl01_00",
                        hairModule = "m_hair_18_003_00000",
                        accessoryModules = new List<string> { "m_acce_11036_nonedr_00_20" },
                        isLiveWearable = false
                    },
                    // Swap 9: Sakuya vogr01 Unit2 + Eyepatch + Makeup + Teeth
                    new PrismRuntimeCharacterRequest
                    {
                        label = "09_Sakuya_vogr01_U2_Eyepatch_Makeup_Teeth",
                        charaId = 6,
                        dressModule = "m_dress_0791_vogr01_00",
                        hairModule = "m_hair_06_003_00000",
                        accessoryModules = new List<string>
                        {
                            "m_acce_10055_06uvbk_00_06",
                            "m_acce_90055_06uvbk_00_06",
                            "m_acce_71000_nonedr_00_06"
                        },
                        switchSelections = new Dictionary<string, int> { { "VOYGER01", 2 } }
                    },
                    // Swap 10: Return to Fuyuko 18pl01 baseline
                    new PrismRuntimeCharacterRequest
                    {
                        label = "10_Fuyuko_18pl01_FinalReturn",
                        charaId = 18,
                        dressModule = "m_dress_0021_18pl01_00",
                        hairModule = "m_hair_18_001_00000",
                        isLiveWearable = true
                    }
                };

                byte[] runtimeParityPngBytes = null;

                for (int i = 0; i < swapPlan.Count; i++)
                {
                    var req = swapPlan[i];

                    // Dispose previous character cleanly BEFORE assembling next
                    CleanupPose();
                    if (activeHandle != null)
                    {
                        activeHandle.Dispose();
                        activeHandle = null;
                    }

                    // Assemble new character dynamically from .scsp-cache
                    activeHandle = assembler.Assemble(req);

                    bool wantOpenSmile = req.accessoryModules.Any(a => a.StartsWith("m_acce_7", StringComparison.OrdinalIgnoreCase));
                    ApplyPoseAndSmile(activeHandle.Root, poseClip, standPos, standYaw, shadowY, 0.12f, wantOpenSmile, ref activeGraph, ref activeAvatar);

                    if (activeHandle.ClothDriver)
                    {
                        activeHandle.ClothDriver.floorY = groundY;
                        activeHandle.ClothDriver.ResetToRestAndWarmup(30, 1f / 60f);
                    }

                    // Record rest lengths of cloth bones and step live PlayMode frames!
                    var clothLinks = CollectClothBoneLinks(activeHandle.Root);
                    int simFrames = (i == 0 || i == 2 || i == 3 || i == 5) ? 12 : 4;
                    for (int f = 0; f < simFrames; f++) yield return null;

                    float maxStretch = MeasureMaxBoneStretchPct(clothLinks);

                    // Capture 4K comparison & high-difficulty combo shots
                    if (i == 0)
                    {
                        PositionCamera(cam, fullBodyCamPos, fullBodyAim, 42f);
                        yield return null;
                        runtimeParityPngBytes = Capture4K(cam, 2160, 2880, Path.Combine(shotDir, "02_RUNTIME_ScspCache_Fuyuko_18pl01.png"));
                    }
                    else if (i == 2)
                    {
                        PositionCamera(cam, fullBodyCamPos, fullBodyAim, 42f);
                        yield return null;
                        Capture4K(cam, 2160, 2880, Path.Combine(shotDir, "03_RUNTIME_Combo1_Sakuya_vogr01_U1_Hetero_Sunglasses_Teeth.png"));

                        // Close-up portrait on Sakuya's face (heterochromia + brown sunglasses + makeup + fangs!)
                        Vector3 headPos = activeHandle.FaceDriver && activeHandle.FaceDriver.head
                            ? activeHandle.FaceDriver.head.position + Vector3.up * 0.05f
                            : standPos + Vector3.up * 1.56f;
                        Vector3 fwd = activeHandle.Root.transform.forward;
                        PositionCamera(cam, headPos + fwd * 0.62f + Vector3.up * 0.02f, headPos, 30f);
                        yield return null;
                        Capture4K(cam, 2160, 2160, Path.Combine(shotDir, "03b_CLOSEUP_Sakuya_Hetero_Sunglasses_Fangs.png"));
                    }
                    else if (i == 3)
                    {
                        PositionCamera(cam, fullBodyCamPos, fullBodyAim, 42f);
                        yield return null;
                        Capture4K(cam, 2160, 2880, Path.Combine(shotDir, "04_RUNTIME_Combo2_Sakuya_vogr01_U3_Eyepatch_Makeup.png"));

                        Vector3 headPos = activeHandle.FaceDriver && activeHandle.FaceDriver.head
                            ? activeHandle.FaceDriver.head.position + Vector3.up * 0.05f
                            : standPos + Vector3.up * 1.56f;
                        Vector3 fwd = activeHandle.Root.transform.forward;
                        PositionCamera(cam, headPos + fwd * 0.62f + Vector3.up * 0.02f, headPos, 30f);
                        yield return null;
                        Capture4K(cam, 2160, 2160, Path.Combine(shotDir, "04b_CLOSEUP_Sakuya_Eyepatch_Makeup_LensR.png"));
                    }
                    else if (i == 5)
                    {
                        PositionCamera(cam, fullBodyCamPos, fullBodyAim, 42f);
                        yield return null;
                        Capture4K(cam, 2160, 2880, Path.Combine(shotDir, "05_RUNTIME_ClothSim_0617bowgil_SwayString.png"));
                    }

                    var st = activeHandle.Stats;
                    report.swaps.Add(new SwapTelemetry
                    {
                        swapIndex = i + 1,
                        label = req.label,
                        totalMs = Math.Round(st.totalMs, 2),
                        bundleLoadMs = Math.Round(st.bundleLoadMs, 2),
                        instantiateAndBindMs = Math.Round(st.instantiateAndBindMs, 2),
                        materialRemapMs = Math.Round(st.materialRemapMs, 2),
                        clothBindMs = Math.Round(st.clothBindMs, 2),
                        vaultBundlesAfterSwap = vault.ActiveBundleCount,
                        vaultRefsAfterSwap = vault.TotalRefCount,
                        unityLoadedBundlesAfterSwap = AssetBundle.GetAllLoadedAssetBundles().Count(),
                        pinkMaterials = st.pinkMaterialCount,
                        clothGroups = st.clothGroupsCount,
                        capsuleColliders = st.capsuleCollidersCount,
                        headOverridesApplied = st.headOverridesApplied,
                        teethReplaced = st.accessoryTeethReplacedHeadTeeth,
                        missingTangentMeshes = st.missingTangentMeshes,
                        totalSkinnedMeshes = st.totalSkinnedMeshes,
                        maxClothBoneStretchPct = (float)Math.Round(maxStretch, 3),
                        switchModelLog = new List<string>(st.switchModelLog),
                        meshObjCount = Resources.FindObjectsOfTypeAll<Mesh>().Length,
                        texObjCount = Resources.FindObjectsOfTypeAll<Texture2D>().Length,
                        matObjCount = Resources.FindObjectsOfTypeAll<Material>().Length
                    });
                }

                // Compute 1:1 pixel diff between Sealed Prefab vs Runtime .scsp-cache
                if (refPngBytes != null && runtimeParityPngBytes != null)
                {
                    ComputeImageDiff(refPngBytes, runtimeParityPngBytes, out double meanDiff, out double pctWithin5);
                    report.refVsRuntimeMeanRgbDiff = Math.Round(meanDiff, 3);
                    report.refVsRuntimePctWithinTol5 = Math.Round(pctWithin5, 2);
                }

                // Final full teardown & memory leak check
                CleanupPose();
                if (activeHandle != null) { activeHandle.Dispose(); activeHandle = null; }
                if (poseAb) { poseAb.Unload(true); poseAb = null; }

                yield return null;
                yield return Resources.UnloadUnusedAssets();
                GC.Collect();
                GC.WaitForPendingFinalizers();
                yield return null;

                report.finalVaultBundles = vault.ActiveBundleCount;
                report.finalVaultRefs = vault.TotalRefCount;
                report.finalUnityLoadedBundles = AssetBundle.GetAllLoadedAssetBundles().Count();
                report.totalVaultLoadCalls = vault.TotalLoadCalls;
                report.totalVaultUnloadCalls = vault.TotalUnloadCalls;
                report.finalMeshCount = Resources.FindObjectsOfTypeAll<Mesh>().Length;
                report.finalTexCount = Resources.FindObjectsOfTypeAll<Texture2D>().Length;
                report.finalMatCount = Resources.FindObjectsOfTypeAll<Material>().Length;

                report.avgSwapMs = Math.Round(report.swaps.Average(s => s.totalMs), 2);
                report.warmSwapAvgMs = Math.Round(report.swaps.Skip(1).Average(s => s.totalMs), 2);

                report.consoleErrorCount = consoleErrors.Count;
                report.consoleWarningCount = consoleWarnings.Count;
                report.consoleErrorSamples = consoleErrors.Take(15).ToList();
                report.consoleWarningSamples = consoleWarnings.Take(15).ToList();

                // Evaluate hard pass criteria
                if (!report.isPlaying) report.failures.Add("Not running in PlayMode");
                if (report.consoleErrorCount > 0) report.failures.Add($"Console errors = {report.consoleErrorCount}");
                if (report.swaps.Sum(s => s.pinkMaterials) > 0) report.failures.Add("Pink materials detected");
                if (report.finalVaultBundles != 0 || report.finalVaultRefs != 0)
                    report.failures.Add($"Vault leak: bundles={report.finalVaultBundles}, refs={report.finalVaultRefs}");
                if (report.finalUnityLoadedBundles != 0)
                    report.failures.Add($"Unity loaded AssetBundles remaining: {report.finalUnityLoadedBundles}");
                if (report.swaps.Any(s => s.clothGroups == 0))
                    report.failures.Add("One or more swaps had 0 clothGroups bound");
                if (report.swaps.Any(s => s.maxClothBoneStretchPct > 5.0f))
                    report.failures.Add("Cloth bone stretch exceeded 5%");
                if (!report.variantCollectionWarmedUp)
                    report.failures.Add("ShaderVariantCollection not warmed up");

                report.allHardCriteriaPass = report.failures.Count == 0;
                ProbePassed = report.allHardCriteriaPass;
                ProbeFailureReason = string.Join("; ", report.failures);
            }
            finally
            {
                if (!ProbePassed && report.failures.Count == 0 && consoleErrors.Count > 0)
                {
                    report.consoleErrorCount = consoleErrors.Count;
                    report.consoleErrorSamples = consoleErrors.Take(15).ToList();
                    report.failures.Add("Aborted due to exception: " + consoleErrors[0]);
                    ProbeFailureReason = consoleErrors[0];
                }
                CleanupPose();
                if (activeHandle != null) activeHandle.Dispose();
                if (activeRefInstance) Destroy(activeRefInstance);
                if (poseAb) poseAb.Unload(true);
                vault?.Dispose();

                string jsonPath = Path.Combine(outputDir, "g0_probe_report.json");
                File.WriteAllText(jsonPath, JsonConvert.SerializeObject(report, Formatting.Indented), Encoding.UTF8);

                var sb = new StringBuilder();
                sb.AppendLine("=== STAGE G0 RUNTIME WARDROBE PROBE REPORT ===");
                sb.AppendLine($"Timestamp: {report.timestamp} | PlayMode={report.isPlaying} | Unity={report.unityVersion}");
                sb.AppendLine($"PASS={report.allHardCriteriaPass} | Errors={report.consoleErrorCount} | Warnings={report.consoleWarningCount}");
                sb.AppendLine($"ShaderRegistry: loaded={report.shaderRegistryLoaded}, shaders={report.registeredShadersCount}, SVC_warmed={report.variantCollectionWarmedUp} ({report.variantCollectionVariantCount} variants)");
                sb.AppendLine($"AvgSwapMs={report.avgSwapMs:F1}ms (WarmAvg={report.warmSwapAvgMs:F1}ms)");
                sb.AppendLine($"Ref vs Runtime 4K Parity: MeanRGBDiff={report.refVsRuntimeMeanRgbDiff:F3}, Within5/255={report.refVsRuntimePctWithinTol5:F2}%");
                sb.AppendLine($"Vault Lifecycle: loads={report.totalVaultLoadCalls}, unloads={report.totalVaultUnloadCalls}, finalVaultBundles={report.finalVaultBundles}, finalUnityBundles={report.finalUnityLoadedBundles}");
                sb.AppendLine($"Memory Objects (Before -> After): Mesh {report.baselineMeshCount}->{report.finalMeshCount}, Tex2D {report.baselineTexCount}->{report.finalTexCount}, Mat {report.baselineMatCount}->{report.finalMatCount}");
                if (report.failures.Count > 0)
                    sb.AppendLine("FAILURES: " + string.Join(" | ", report.failures));
                sb.AppendLine("\nPer-Swap Telemetry:");
                foreach (var s in report.swaps)
                {
                    sb.AppendLine($"  #{s.swapIndex:00} {s.label}: total={s.totalMs:F1}ms (bundle={s.bundleLoadMs:F1}, inst={s.instantiateAndBindMs:F1}, mat={s.materialRemapMs:F1}, cloth={s.clothBindMs:F1}) | bundles={s.vaultBundlesAfterSwap} | pink={s.pinkMaterials} | cloth={s.clothGroups}g/{s.capsuleColliders}c (stretch={s.maxClothBoneStretchPct:F2}%) | headOv={s.headOverridesApplied} | teethRep={s.teethReplaced} | noTan={s.missingTangentMeshes}/{s.totalSkinnedMeshes} | sw=[{string.Join(",", s.switchModelLog)}]");
                }
                if (report.consoleWarningSamples.Count > 0)
                {
                    sb.AppendLine("\nWarning Samples:");
                    foreach (var w in report.consoleWarningSamples) sb.AppendLine("  WARN: " + w);
                }
                if (report.consoleErrorSamples.Count > 0)
                {
                    sb.AppendLine("\nError Samples:");
                    foreach (var e in report.consoleErrorSamples) sb.AppendLine("  ERR: " + e);
                }

                File.WriteAllText(Path.Combine(outputDir, "g0_probe_summary.txt"), sb.ToString(), Encoding.UTF8);
                Debug.Log(sb.ToString());
                ProbeFinished = true;
            }
        }

        static void ApplyPoseAndSmile(
            GameObject actor,
            AnimationClip poseClip,
            Vector3 standPos,
            float yawDeg,
            float shadowY,
            float clipTimeSec,
            bool openMouthSmile,
            ref PlayableGraph graph,
            ref Avatar avatar)
        {
            actor.transform.SetPositionAndRotation(standPos, Quaternion.Euler(0f, yawDeg, 0f));
            var dress = actor.transform.GetChild(0).gameObject;
            var anim = dress.GetComponent<Animator>();
            if (!anim) anim = dress.AddComponent<Animator>();

            avatar = PrismRuntimeAvatarBuilder.BuildHumanoidAvatar(dress);
            anim.avatar = avatar;
            anim.applyRootMotion = false;
            anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;

            graph = PlayableGraph.Create("G0_Pose_" + actor.name);
            graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
            var output = AnimationPlayableOutput.Create(graph, "Anim", anim);
            var playable = AnimationClipPlayable.Create(graph, poseClip);
            playable.SetApplyFootIK(true);
            output.SetSourcePlayable(playable);
            graph.Play();
            playable.SetTime(clipTimeSec);
            graph.Evaluate(0f);

            var hips = anim.GetBoneTransform(HumanBodyBones.Hips);
            if (hips)
            {
                Vector3 d = hips.position - standPos;
                actor.transform.position = new Vector3(standPos.x - d.x, standPos.y, standPos.z - d.z);
            }

            // Align feet drop shadow
            var plane = actor.transform.Find("PlaneDropShadow");
            if (plane)
            {
                var lf = anim.GetBoneTransform(HumanBodyBones.LeftFoot);
                var rf = anim.GetBoneTransform(HumanBodyBones.RightFoot);
                Vector3 mid = (lf && rf) ? (lf.position + rf.position) * 0.5f : actor.transform.position;
                float spread = (lf && rf)
                    ? Vector3.Distance(new Vector3(lf.position.x, 0, lf.position.z), new Vector3(rf.position.x, 0, rf.position.z))
                    : 0.25f;
                float sx = Mathf.Clamp(0.62f + spread * 0.85f, 0.72f, 1.15f);
                plane.position = new Vector3(mid.x, shadowY, mid.z);
                plane.rotation = Quaternion.Euler(90f, actor.transform.eulerAngles.y, 0f);
                float invScale = actor.transform.lossyScale.x > 1e-4f ? 1f / actor.transform.lossyScale.x : 1f;
                plane.localScale = new Vector3(sx * invScale, 0.76f * invScale, 1f);
            }

            var drv = actor.GetComponent<PrismExpressionAndMouthDriver>();
            if (drv)
            {
                drv.ConfigureAutoBlink(false, 0);
                drv.EnableSmoothExpressionChannels(false);
                var weights = new Dictionary<string, float>(StringComparer.OrdinalIgnoreCase);
                if (openMouthSmile)
                {
                    weights["I"] = 0.85f;
                    weights["mouth_smile"] = 0.35f;
                    drv.SetExpression(weights, closedMouth: false);
                }
                else
                {
                    weights["mouth_smile"] = 0.55f;
                    drv.SetExpression(weights, closedMouth: true);
                }
                drv.SetVowels(0f, 0f, 0f, 0f, 0f);
                drv.SetWink(0f, 0f);
                for (int k = 0; k < 10; k++) drv.StepDriver(1f / 30f, -1);
            }
        }

        static void PositionCamera(Camera cam, Vector3 pos, Vector3 aim, float fov)
        {
            cam.fieldOfView = fov;
            cam.nearClipPlane = 0.01f;
            cam.farClipPlane = 150f;
            cam.transform.position = pos;
            cam.transform.LookAt(aim, Vector3.up);
        }

        static byte[] Capture4K(Camera cam, int w, int h, string outPath)
        {
            var camData = cam.GetUniversalAdditionalCameraData();
            if (camData)
            {
                camData.antialiasing = AntialiasingMode.None;
                camData.requiresDepthTexture = true;
                camData.renderPostProcessing = false;
            }
            var desc = new RenderTextureDescriptor(w, h, GraphicsFormat.R8G8B8A8_UNorm, GraphicsFormat.D32_SFloat_S8_UInt)
            {
                msaaSamples = 4,
                useMipMap = false,
                autoGenerateMips = false,
                sRGB = false
            };
            var rt = new RenderTexture(desc);
            rt.Create();
            var prevT = cam.targetTexture;
            var prevA = RenderTexture.active;
            bool prevMsaa = cam.allowMSAA;
            try
            {
                cam.allowMSAA = true;
                cam.targetTexture = rt;
                cam.Render();
                RenderTexture.active = rt;
                var tex = new Texture2D(w, h, TextureFormat.RGBA32, false, false);
                tex.ReadPixels(new Rect(0, 0, w, h), 0, 0, false);
                tex.Apply(false, false);
                byte[] png = tex.EncodeToPNG();
                File.WriteAllBytes(outPath, png);
                Destroy(tex);
                return png;
            }
            finally
            {
                cam.targetTexture = prevT;
                cam.allowMSAA = prevMsaa;
                RenderTexture.active = prevA;
                rt.Release();
                Destroy(rt);
            }
        }

        static void ComputeImageDiff(byte[] pngA, byte[] pngB, out double meanRgbDiff, out double pctWithin5)
        {
            var tA = new Texture2D(2, 2, TextureFormat.RGBA32, false, false);
            var tB = new Texture2D(2, 2, TextureFormat.RGBA32, false, false);
            try
            {
                ImageConversion.LoadImage(tA, pngA, false);
                ImageConversion.LoadImage(tB, pngB, false);
                var pA = tA.GetPixels32();
                var pB = tB.GetPixels32();
                int n = Mathf.Min(pA.Length, pB.Length);
                double sum = 0;
                int within5 = 0;
                for (int i = 0; i < n; i++)
                {
                    int dr = Mathf.Abs(pA[i].r - pB[i].r);
                    int dg = Mathf.Abs(pA[i].g - pB[i].g);
                    int db = Mathf.Abs(pA[i].b - pB[i].b);
                    int mx = Mathf.Max(dr, Mathf.Max(dg, db));
                    sum += (dr + dg + db) / 3.0;
                    if (mx <= 5) within5++;
                }
                meanRgbDiff = n > 0 ? sum / n : 0;
                pctWithin5 = n > 0 ? (within5 * 100.0 / n) : 0;
            }
            finally
            {
                Destroy(tA);
                Destroy(tB);
            }
        }

        static List<(Transform bone, Transform parent, float restLen)> CollectClothBoneLinks(GameObject root)
        {
            var list = new List<(Transform, Transform, float)>();
            foreach (var t in root.GetComponentsInChildren<Transform>(true))
            {
                if (!t.gameObject.activeInHierarchy || !t.parent) continue;
                string n = t.name;
                if (n.StartsWith("HAIR_", StringComparison.OrdinalIgnoreCase) ||
                    n.StartsWith("Skirt_", StringComparison.OrdinalIgnoreCase) ||
                    n.StartsWith("Necktie_", StringComparison.OrdinalIgnoreCase))
                {
                    float len = Vector3.Distance(t.position, t.parent.position);
                    if (len > 0.002f) list.Add((t, t.parent, len));
                }
            }
            return list;
        }

        static float MeasureMaxBoneStretchPct(List<(Transform bone, Transform parent, float restLen)> links)
        {
            float maxPct = 0f;
            for (int i = 0; i < links.Count; i++)
            {
                var lk = links[i];
                if (!lk.bone || !lk.parent) continue;
                float cur = Vector3.Distance(lk.bone.position, lk.parent.position);
                float pct = Mathf.Abs(cur - lk.restLen) / Mathf.Max(0.001f, lk.restLen) * 100f;
                if (pct > maxPct) maxPct = pct;
            }
            return maxPct;
        }
    }
}
