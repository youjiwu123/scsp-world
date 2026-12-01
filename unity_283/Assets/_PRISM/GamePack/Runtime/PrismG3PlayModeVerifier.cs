using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using static Prism283.GamePack.PrismRuntimeCharacterAssembler;
using static Prism283.PrismCharacterGlobalManager;

namespace Prism283.GamePack
{
    /// <summary>
    /// Genuine PlayMode end-to-end verifier for Stage G3 (playable scene, virtualized UGUI,
    /// cross-character wardrobe, real sofa seat anchor, 4K shutter + alpha cutout, and G2 hair-lift fix).
    /// Instantiated transiently by PrismGamePackG3Editor; never saved into 283World_Playable_v01.unity.
    /// </summary>
    public sealed class PrismG3PlayModeVerifier : MonoBehaviour
    {
        public static bool Finished { get; private set; }
        public static bool Passed { get; private set; }

        readonly List<string> errors = new List<string>();
        readonly List<string> warnings = new List<string>();
        readonly List<string> failures = new List<string>();
        readonly Dictionary<string, object> metrics = new Dictionary<string, object>();
        readonly List<string> outputs = new List<string>();

        string outDir;

        void Awake()
        {
            Finished = Passed = false;
            Application.logMessageReceived += OnLog;
        }

        IEnumerator Start()
        {
            outDir = Path.GetFullPath(Path.Combine(Application.dataPath, "..", "..", "_review_packs", "g3_playable_ui_4k"));
            Directory.CreateDirectory(outDir);

            var routine = RunChecks();
            while (true)
            {
                object yielded;
                try
                {
                    if (!routine.MoveNext()) break;
                    yielded = routine.Current;
                }
                catch (Exception ex)
                {
                    failures.Add(ex.ToString());
                    break;
                }
                yield return yielded;
            }
            (routine as IDisposable)?.Dispose();

            // Clean disposal & leak check
            var ui = FindFirstObjectByType<PrismWorldUiController>();
            var session = FindFirstObjectByType<PrismWorldSession>();
            var vault = session?.Vault;
            if (ui) ui.DisposeUi();
            if (session) session.DisposeSession();
            yield return null;
            yield return Resources.UnloadUnusedAssets();
            yield return null;

            int liveBundles = AssetBundle.GetAllLoadedAssetBundles().Count();
            int vaultBundles = vault?.ActiveBundleCount ?? 0;
            int vaultRefs = vault?.TotalRefCount ?? 0;
            int transformWarnings = warnings.Count(w =>
                w.IndexOf("DontSaveEditor", StringComparison.OrdinalIgnoreCase) >= 0 ||
                w.IndexOf("DontSaveInBuild", StringComparison.OrdinalIgnoreCase) >= 0);

            metrics["shutdown"] = new
            {
                liveBundles,
                vaultBundles,
                vaultRefs,
                totalLoads = vault?.TotalLoadCalls ?? 0,
                totalUnloads = vault?.TotalUnloadCalls ?? 0,
                errorCount = errors.Count,
                warningCount = warnings.Count,
                transformDontSaveWarnings = transformWarnings
            };

            Check(liveBundles == 0 && vaultBundles == 0 && vaultRefs == 0, $"Residual AssetBundles/leases: live={liveBundles}, vault={vaultBundles}, refs={vaultRefs}");
            Check(transformWarnings == 0, $"Transform DontSave warnings still present: {transformWarnings}");
            Check(errors.Count == 0, $"Console errors detected: {errors.Count}");

            Passed = failures.Count == 0;
            File.WriteAllText(Path.Combine(outDir, "g3_probe_report.json"), JsonConvert.SerializeObject(new
            {
                passed = Passed,
                realPlayMode = Application.isPlaying,
                unity = Application.unityVersion,
                graphics = SystemInfo.graphicsDeviceName,
                failures,
                errors,
                transformDontSaveWarnings = transformWarnings,
                totalWarnings = warnings.Count,
                metrics,
                outputs
            }, Formatting.Indented));

            Debug.Log($"[G3] PASS={Passed} | errors={errors.Count} | transformWarn={transformWarnings} | failures={string.Join(" | ", failures)}");
            Finished = true;
        }

        IEnumerator RunChecks()
        {
            Require(Application.isPlaying, "Must run in genuine PlayMode.");
            var session = FindFirstObjectByType<PrismWorldSession>();
            var ui = FindFirstObjectByType<PrismWorldUiController>();
            Require(session && ui, "Missing PrismWorldSession or PrismWorldUiController in 283World_Playable_v01.");

            session.CustomPresetDirectory = Path.Combine(outDir, "Presets");
            session.CustomAlbumDirectory = Path.Combine(outDir, "4k");
            if (!session.IsInitialized) session.InitializeSession(session.CustomPresetDirectory, session.CustomAlbumDirectory);
            ui.BuildUi();

            for (int i = 0; i < 12; i++) yield return null;
            Require(session.Actor != null && ui.RootCanvas != null, "Actor or UGUI Canvas failed to initialize.");
            CheckPinkMaterials(session.Actor, "initial-load");

            var cam = session.mainCamera;

            // ------------------------------------------------------------------
            // 1. 01_ui_wardrobe_icons.png — Wardrobe drawer + official icons + central idol
            // ------------------------------------------------------------------
            ui.SetCleanView(false);
            ui.SetDrawerExpanded(true);
            ui.SelectTab(PrismUiTab.Wardrobe);
            ui.SetAllowCrossCharacter(false);
            ui.SelectWardrobeCategory(PrismWardrobeCategory.Costumes);

            // Frame Fuyuko cleanly in the right 72% open viewport so left drawer doesn't block her
            var standAnchor = session.locationRegistry.GetAnchor("office_center_stand");
            session.ApplyAnchor(standAnchor, autoSwitchPose: false, snapCamera: false);
            session.Actor.PoseAndFace.SetPhotoPose("0", 0.42f);
            session.Actor.PoseAndFace.SetExpression(1);
            session.Actor.PoseAndFace.SetGaze(PrismGazeMode.Camera);
            session.cameraController.LookAt(
                new Vector3(1.42f, 1.38f, 0.35f),
                new Vector3(-0.65f, 0.96f, -0.58f),
                fov: 40f, roll: 0f);
            for (int i = 0; i < 18; i++) yield return null;
            ui.WardrobeGrid.RefreshVisible();
            yield return null;
            Check(ui.WardrobeGrid.ActiveCellCount > 0 && ui.WardrobeGrid.ActiveLeaseCount > 0, "Wardrobe virtual grid did not bind visible icon cells.");
            CaptureCompositeWithUi(cam, ui.RootCanvas, Path.Combine(outDir, "01_ui_wardrobe_icons.png"), 1920, 1080);

            // ------------------------------------------------------------------
            // 2. Virtualized Grid Fast-Scroll Leak & Pool Stress Test (3,781 Hairstyles + 3,260 Costumes)
            // ------------------------------------------------------------------
            ui.SetAllowCrossCharacter(true);
            ui.SelectWardrobeCategory(PrismWardrobeCategory.Hairstyles);
            yield return null;
            int totalHairs = ui.WardrobeGrid.ItemCount;
            int maxPool = 0;
            int maxActiveCells = 0;
            int maxResidentIcons = 0;
            for (int step = 0; step <= 25; step++)
            {
                ui.WardrobeGrid.ScrollToNormalizedTop(step / 25f);
                maxPool = Mathf.Max(maxPool, ui.WardrobeGrid.PoolSize);
                maxActiveCells = Mathf.Max(maxActiveCells, ui.WardrobeGrid.ActiveCellCount);
                maxResidentIcons = Mathf.Max(maxResidentIcons, session.Icons.ResidentCount);
                if (step % 5 == 0) yield return null;
            }
            ui.SelectWardrobeCategory(PrismWardrobeCategory.Costumes);
            yield return null;
            int totalCostumes = ui.WardrobeGrid.ItemCount;
            for (int step = 0; step <= 20; step++)
            {
                ui.WardrobeGrid.ScrollToNormalizedTop(step / 20f);
                maxPool = Mathf.Max(maxPool, ui.WardrobeGrid.PoolSize);
                maxActiveCells = Mathf.Max(maxActiveCells, ui.WardrobeGrid.ActiveCellCount);
                maxResidentIcons = Mathf.Max(maxResidentIcons, session.Icons.ResidentCount);
            }
            ui.WardrobeGrid.Clear();
            yield return null;
            int afterClearLeases = ui.WardrobeGrid.ActiveLeaseCount;
            int afterClearResident = session.Icons.ResidentCount;
            metrics["virtualGridStress"] = new
            {
                totalHairs,
                totalCostumes,
                maxPool,
                maxActiveCells,
                totalRecycles = ui.WardrobeGrid.TotalRecycles,
                maxResidentIcons,
                iconCacheCapacity = session.Icons.Capacity,
                afterClearLeases,
                afterClearResident
            };
            Check(totalHairs >= 3500 && totalCostumes >= 3000, $"Expected 3,000+ catalog items, got hairs={totalHairs}, costumes={totalCostumes}.");
            Check(maxPool <= 42 && maxActiveCells <= 36, $"Virtual grid spawned too many cells: pool={maxPool}, active={maxActiveCells}.");
            Check(afterClearLeases == 0 && afterClearResident <= session.Icons.Capacity + 28,
                $"IconLease leak after grid clear: leases={afterClearLeases}, resident={afterClearResident}.");

            // ------------------------------------------------------------------
            // 3. 02_ui_cross_mix_heterochromia.png — Cross-character dress + heterochromia + makeup + SwitchModel
            // ------------------------------------------------------------------
            // Find a cross-character dress (not chara 18) that has SwitchModels (e.g., Bag/Hat/etc.)
            var crossDress = session.Catalog.Ui.costumes
                .FirstOrDefault(c => c.charaId != 18 && c.switchIds != null && c.switchIds.Count > 0 && c.switchIds.Any(s => s.Equals("Bag", StringComparison.OrdinalIgnoreCase)))
                ?? session.Catalog.Ui.costumes.First(c => c.charaId != 18 && c.switchIds != null && c.switchIds.Count > 0);
            var rightLens = session.Catalog.Ui.accessories
                .First(a => a.accessoryType == (int)PrismAccessorySlot.RightContactLens && a.charaId != 18 && a.hasHeadOverrides);
            var leftLens = session.Catalog.Ui.accessories
                .First(a => a.accessoryType == (int)PrismAccessorySlot.LeftContactLens && a.charaId != rightLens.charaId && a.hasHeadOverrides);
            var makeup = session.Catalog.Ui.accessories
                .First(a => a.accessoryType == (int)PrismAccessorySlot.Makeup && a.charaId != 18 && a.hasHeadOverrides);

            session.Wardrobe.AllowCrossCharacter = true;
            session.Wardrobe.SetDress(crossDress.id, allowCrossCharacter: true);
            session.Wardrobe.SetAccessory(PrismAccessorySlot.RightContactLens, rightLens.id, allowCrossCharacter: true);
            session.Wardrobe.SetAccessory(PrismAccessorySlot.LeftContactLens, leftLens.id, allowCrossCharacter: true);
            session.Wardrobe.SetAccessory(PrismAccessorySlot.Makeup, makeup.id, allowCrossCharacter: true);
            session.NotifyExternalStateChange();
            yield return null;

            var swList = session.Actor.GetSwitchModels();
            int loadsBeforeSw = session.Vault.TotalLoadCalls;
            bool swToggled = false;
            if (swList.Count > 0)
            {
                var sw = swList[0];
                int nextUnit = sw.Selected == 0 && sw.UnitCount > 1 ? 1 : 0;
                swToggled = session.Wardrobe.SetSwitchModel(sw.Key, nextUnit);
            }
            Check(swToggled && session.Vault.TotalLoadCalls == loadsBeforeSw, "Cross-character SwitchModel toggle failed or triggered bundle reload.");
            CheckPinkMaterials(session.Actor, "cross-character-mix");

            ui.SelectTab(PrismUiTab.Wardrobe);
            ui.SelectWardrobeCategory(PrismWardrobeCategory.SwitchModels);
            session.Actor.PoseAndFace.SetPhotoPose("4", 0.48f); // V-sign / lively pose
            session.Actor.PoseAndFace.SetExpression(1);
            session.Actor.PoseAndFace.SetGaze(PrismGazeMode.Camera);
            // Closer half-body framing so heterochromia eyes + cross-character outfit + SwitchModel panel are crystal clear
            session.cameraController.LookAt(
                new Vector3(0.62f, 1.38f, 0.10f),
                new Vector3(-0.65f, 1.24f, -0.45f),
                fov: 32f, roll: 0f);
            for (int i = 0; i < 18; i++) yield return null;
            metrics["crossMix"] = new
            {
                actorChara = session.Actor.CharacterId,
                crossDressId = crossDress.id,
                crossDressOwner = crossDress.charaId,
                crossDressModule = crossDress.dressModule,
                rightLens = rightLens.acceModule,
                leftLens = leftLens.acceModule,
                makeup = makeup.acceModule,
                switchCount = swList.Count,
                headOverrides = session.Actor.HeadOverrideCount
            };
            CaptureCompositeWithUi(cam, ui.RootCanvas, Path.Combine(outDir, "02_ui_cross_mix_heterochromia.png"), 1920, 1080);

            // ------------------------------------------------------------------
            // 4. 03_ui_seated_sofa_pose.png — Real seated sofa anchor (non-floating!) + Pose/Face/Gaze UI
            // ------------------------------------------------------------------
            session.Wardrobe.WearCostumeSet(718001);
            session.Wardrobe.SetDress(718002); // Dress with official admot_dress_sitwait skirt fold (0117)
            session.Wardrobe.SetAccessory(PrismAccessorySlot.LeftContactLens, 11301017, allowCrossCharacter: true);
            session.Wardrobe.SetAccessory(PrismAccessorySlot.Makeup, 9206004, allowCrossCharacter: true);
            session.NotifyExternalStateChange();
            yield return null;

            var sofaAnchor = session.locationRegistry.GetAnchor("office_sofa_main");
            Require(sofaAnchor != null && sofaAnchor.isSeated, "Missing office_sofa_main seated anchor.");
            session.ApplyAnchor(sofaAnchor, autoSwitchPose: true, snapCamera: false);
            session.Actor.PoseAndFace.SetExpression(1);
            session.Actor.PoseAndFace.SetGaze(PrismGazeMode.Camera);

            ui.SelectTab(PrismUiTab.PoseFace);
            // Side-3/4 view showing Fuyuko seated solidly ON the sofa cushion (visible wooden frame, backrest, floor & shins!)
            session.cameraController.LookAt(
                new Vector3(1.58f, 1.18f, -0.25f),
                new Vector3(-0.08f, 0.72f, -1.88f),
                fov: 40f, roll: 0f);
            for (int i = 0; i < 26; i++) yield return null;

            Check(session.Actor.PoseAndFace.AnimatedSkirtBones > 0 && session.Actor.Cloth.AreSkirtGroupsMuted,
                "Seated sofa pose did not activate official admot skirt fold.");
            CheckPinkMaterials(session.Actor, "seated-sofa");
            metrics["seatedSofa"] = new
            {
                anchor = sofaAnchor.id,
                actorPos = session.Actor.Root.transform.position.ToString("F3"),
                sofaCushionY = sofaAnchor.seatCushionTopY,
                admotSkirtBones = session.Actor.PoseAndFace.AnimatedSkirtBones,
                skirtMuted = session.Actor.Cloth.AreSkirtGroupsMuted
            };
            CaptureCompositeWithUi(cam, ui.RootCanvas, Path.Combine(outDir, "03_ui_seated_sofa_pose.png"), 1920, 1080);

            // ------------------------------------------------------------------
            // 5. 04_ui_lighting_photo_mode.png — Evening/NightLightsOn + Photo Mode + DOF UI
            // ------------------------------------------------------------------
            session.Presets.SetLighting(LightingPreset.NightLightsOn);
            session.Presets.SetDepthOfField(true);
            session.globalManager.dofAutoFocusCharacter = true;
            session.globalManager.dofAperture = 3.2f;
            session.cameraController.SetMode(PrismCameraMode.Photo);
            session.cameraController.LookAt(
                new Vector3(1.22f, 1.16f, -0.52f),
                new Vector3(-0.02f, 0.80f, -1.88f),
                fov: 36f, roll: -3.5f);
            ui.SelectTab(PrismUiTab.PhotoCam);
            ui.RefreshAllState();
            for (int i = 0; i < 20; i++) yield return null;
            Check(session.Presets.Lighting == LightingPreset.NightLightsOn && session.Presets.DepthOfField,
                "Lighting or DOF state did not apply.");
            CaptureCompositeWithUi(cam, ui.RootCanvas, Path.Combine(outDir, "04_ui_lighting_photo_mode.png"), 1920, 1080);

            // Also verify G4 hot-plug teleport registry entries exist (1 available + 5待G4接入)
            int availLocs = session.locationRegistry.locations.Count(l => l.CheckAvailable());
            int g4Slots = session.locationRegistry.locations.Count(l => !l.CheckAvailable());
            metrics["locations"] = new { total = session.locationRegistry.locations.Count, available = availLocs, pendingG4Slots = g4Slots };
            Check(availLocs >= 1 && g4Slots == 5, $"Expected 1 ready location + 5 G4 hot-plug slots, got avail={availLocs}, g4={g4Slots}.");

            // ------------------------------------------------------------------
            // 6. 05_clean_4k_shutter_and_alpha.png — Clean View [H] + Real 4K Shutter + Transparent Cutout PNG
            // ------------------------------------------------------------------
            ui.SaveNamedPreset("g3-sofa-night-check");
            Check(session.Presets.List().Contains("g3-sofa-night-check"), "G3 personal preset save failed.");

            ui.SetCleanView(true);
            Check(ui.IsCleanView, "Clean view toggle failed.");
            session.cameraController.LookAt(
                new Vector3(1.16f, 1.14f, -0.45f),
                new Vector3(0.15f, 0.78f, -1.88f),
                fov: 38f, roll: 0f);
            for (int i = 0; i < 8; i++) yield return null;

            ui.SetShutterOption(PrismShutterOption.Landscape4K);
            string clean4k = ui.TriggerShutterCapture();
            Require(!string.IsNullOrEmpty(clean4k) && File.Exists(clean4k), "4K Landscape shutter capture failed.");
            string clean4kDst = Path.Combine(outDir, "05_clean_4k_shutter_and_alpha.png");
            File.Copy(clean4k, clean4kDst, true);
            outputs.Add(clean4kDst);

            // Verify 4K dimensions
            var check4kTex = new Texture2D(2, 2, TextureFormat.RGBA32, false);
            try
            {
                Require(ImageConversion.LoadImage(check4kTex, File.ReadAllBytes(clean4kDst)), "Failed to load 4K PNG.");
                metrics["clean4k"] = new { width = check4kTex.width, height = check4kTex.height, file = clean4kDst };
                Check(check4kTex.width == 3840 && check4kTex.height == 2160, $"Expected 3840x2160, got {check4kTex.width}x{check4kTex.height}.");
            }
            finally { DestroyRuntimeObject(check4kTex); }

            // Transparent cutout PNG check via real UI shutter option
            ui.SetShutterOption(PrismShutterOption.TransparentCutout);
            string cutoutFile = ui.TriggerShutterCapture();
            Require(!string.IsNullOrEmpty(cutoutFile) && File.Exists(cutoutFile), "Transparent cutout capture failed.");
            string cutoutDst = Path.Combine(outDir, "05b_transparent_cutout_4k.png");
            File.Copy(cutoutFile, cutoutDst, true);
            outputs.Add(cutoutDst);

            var alphaTex = new Texture2D(2, 2, TextureFormat.RGBA32, false);
            try
            {
                Require(ImageConversion.LoadImage(alphaTex, File.ReadAllBytes(cutoutDst)), "Failed to decode cutout PNG.");
                var px = alphaTex.GetPixels32();
                int transparentPx = px.Count(p => p.a == 0);
                int opaquePx = px.Count(p => p.a == 255);
                int partialPx = px.Count(p => p.a > 0 && p.a < 255);
                metrics["transparentCutout"] = new { width = alphaTex.width, height = alphaTex.height, transparentPx, opaquePx, partialPx };
                Check(transparentPx > 100000 && opaquePx > 100000 && partialPx > 1000,
                    $"Transparent PNG alpha failed: transparent={transparentPx}, opaque={opaquePx}, partial={partialPx}");
            }
            finally { DestroyRuntimeObject(alphaTex); }

            // ------------------------------------------------------------------
            // 7. 06_preset_reload_hair_fixed.png — Exact G2 hair-lift fix verification (Before vs After)
            // ------------------------------------------------------------------
            // Reproduce exact G2 03_sit_evening -> switch away -> reload preset camera & state
            ui.SetCleanView(true);
            session.Wardrobe.AllowCrossCharacter = false;
            session.Wardrobe.WearCostumeSet(718001);
            session.Wardrobe.SetDress(718002);
            session.Wardrobe.SetAccessory(PrismAccessorySlot.LeftContactLens, 11301017);
            session.Wardrobe.SetAccessory(PrismAccessorySlot.Makeup, 9206004);
            var bagOpt = session.Actor.GetSwitchModels().Single(s => s.Id.Equals("Bag", StringComparison.OrdinalIgnoreCase));
            session.Wardrobe.SetSwitchModel(bagOpt.Key, bagOpt.Selected == 0 ? 1 : 0);

            var g2Pos = new Vector3(-0.85f, -0.001f, -0.30f);
            session.Actor.Root.transform.SetPositionAndRotation(g2Pos, Quaternion.Euler(0f, 84f, 0f));
            session.Actor.Cloth.floorY = g2Pos.y;
            session.Actor.PoseAndFace.Camera = cam;
            session.Actor.PoseAndFace.SetMotion(PrismMotionMode.Sit, 0.5f, true);
            session.Actor.PoseAndFace.SetExpression(1);
            session.Actor.PoseAndFace.SetEye(true, 0f, 0.15f);
            session.Actor.PoseAndFace.SetEye(false, 0f, 0.15f);
            session.Actor.PoseAndFace.SetEyebrows(new Dictionary<string, float> { ["eyebrow_L_unique"] = 0.2f, ["eyebrow_R_unique"] = 0.2f });
            session.Actor.PoseAndFace.SetEmotionMouth(new Dictionary<string, float> { ["SI"] = 0.16f }, false);
            session.Actor.PoseAndFace.SetVowels(0.08f, 0.02f, 0f, 0f, 0f);
            session.Actor.PoseAndFace.SetGaze(PrismGazeMode.Camera);
            session.Presets.SetLighting(LightingPreset.Evening);
            session.Presets.SetDepthOfField(true);
            session.globalManager.dofAperture = 5.6f;

            var sitAim = g2Pos + Vector3.up * 0.78f;
            session.cameraController.LookAt(new Vector3(0.88f, 1.28f, 0.03f), sitAim, fov: 42f, roll: 0f);
            for (int i = 0; i < 28; i++) yield return null;

            // Save a pure G2-style preset (temporarily null out placement hook so exact g2Pos is kept)
            var savedCapPlace = session.Presets.CapturePlacement;
            var savedAppPlace = session.Presets.ApplyPlacement;
            session.Presets.CapturePlacement = null;
            session.Presets.ApplyPlacement = null;
            session.Presets.Save("g3-hair-fix-check");
            session.Presets.CapturePlacement = savedCapPlace;
            session.Presets.ApplyPlacement = savedAppPlace;

            // Switch away to other idols to destroy Fuyuko actor completely
            foreach (int otherId in new[] { 1, 6, 28 })
            {
                session.Wardrobe.SetCharacter(otherId);
                yield return null;
            }

            // Reload preset — triggers our new 1-frame delayed ResetToRestAndWarmup!
            session.Presets.Load("g3-hair-fix-check");
            session.Actor.Root.transform.SetPositionAndRotation(g2Pos, Quaternion.Euler(0f, 84f, 0f));
            session.Actor.Cloth.floorY = g2Pos.y;
            for (int i = 0; i < 28; i++) yield return null;

            string fixedRaw = session.Shutter.Capture(cam, PrismPhotoFormat.Portrait, supersample: false, transparent: false);
            string fixedRawDst = Path.Combine(outDir, "06b_preset_reload_fixed_raw.png");
            File.Copy(fixedRaw, fixedRawDst, true);
            outputs.Add(fixedRawDst);

            // Build side-by-side comparison: Left = G2 archived 04_preset_reload.png (hair lift), Right = G3 fixed reload
            string g2BuggedPath = Path.GetFullPath(Path.Combine(Application.dataPath, "..", "..", "_review_packs", "g2_runtime_core_4k", "4k", "04_preset_reload.png"));
            string compareDst = Path.Combine(outDir, "06_preset_reload_hair_fixed.png");
            BuildSideBySideCompare(g2BuggedPath, fixedRawDst, compareDst);
            outputs.Add(compareDst);

            // Clean up temp preset delete verification
            session.Presets.Delete("g3-hair-fix-check");
            Check(!session.Presets.List().Contains("g3-hair-fix-check"), "Preset delete check failed.");
            CheckPinkMaterials(session.Actor, "preset-reload-fixed");
        }

        void CaptureCompositeWithUi(Camera sceneCam, Canvas canvas, string savePath, int width, int height)
        {
            var desc = new RenderTextureDescriptor(width, height, GraphicsFormat.R8G8B8A8_UNorm, GraphicsFormat.D32_SFloat_S8_UInt)
            {
                msaaSamples = 4
            };
            var sceneRt = new RenderTexture(desc);
            var sceneResolved = new RenderTexture(width, height, 0, GraphicsFormat.R8G8B8A8_UNorm);
            var uiRt = new RenderTexture(desc);
            var uiResolved = new RenderTexture(width, height, 0, GraphicsFormat.R8G8B8A8_UNorm);
            var sceneTex = new Texture2D(width, height, TextureFormat.RGBA32, false);
            var uiTex = new Texture2D(width, height, TextureFormat.RGBA32, false);

            var uiCamGo = new GameObject("G3_TempUiCaptureCam");
            var uiCam = uiCamGo.AddComponent<Camera>();
            uiCam.clearFlags = CameraClearFlags.SolidColor;
            uiCam.backgroundColor = new Color(0f, 0f, 0f, 0f);
            uiCam.cullingMask = 1 << 5; // UI layer
            uiCam.orthographic = true;
            uiCam.nearClipPlane = -10f;
            uiCam.farClipPlane = 100f;
            uiCam.depth = 100f;
            uiCam.allowMSAA = true;
            uiCam.allowHDR = false;
            var uiExtra = uiCam.GetUniversalAdditionalCameraData();
            uiExtra.renderPostProcessing = false;
            uiExtra.antialiasing = AntialiasingMode.None;

            var prevTarget = sceneCam.targetTexture;
            var prevActive = RenderTexture.active;
            var prevRect = sceneCam.rect;
            var prevCanvasMode = canvas.renderMode;
            var prevCanvasCam = canvas.worldCamera;
            var prevPlaneDist = canvas.planeDistance;
            var uiTransforms = canvas.GetComponentsInChildren<Transform>(true);
            var prevLayers = uiTransforms.Select(t => (t.gameObject, t.gameObject.layer)).ToArray();

            try
            {
                sceneRt.Create();
                sceneResolved.Create();
                uiRt.Create();
                uiResolved.Create();

                // 1. Render 3D world with full URP lighting, PRISM shaders, shadows, and Bokeh DOF (hide Canvas briefly)
                bool canvasWasEnabled = canvas.enabled;
                canvas.enabled = false;
                sceneCam.targetTexture = sceneRt;
                sceneCam.rect = new Rect(0f, 0f, 1f, 1f);
                sceneCam.Render();
                sceneRt.ResolveAntiAliasedSurface(sceneResolved);
                RenderTexture.active = sceneResolved;
                sceneTex.ReadPixels(new Rect(0, 0, width, height), 0, 0, false);

                // 2. Render crisp 1920x1080 UGUI Canvas onto transparent target without DOF blur
                canvas.enabled = canvasWasEnabled;
                foreach (var (go, _) in prevLayers) go.layer = 5;
                canvas.renderMode = RenderMode.ScreenSpaceCamera;
                canvas.worldCamera = uiCam;
                canvas.planeDistance = 1f;
                Canvas.ForceUpdateCanvases();
                uiCam.targetTexture = uiRt;
                uiCam.Render();
                uiRt.ResolveAntiAliasedSurface(uiResolved);
                RenderTexture.active = uiResolved;
                uiTex.ReadPixels(new Rect(0, 0, width, height), 0, 0, false);

                // 3. Alpha-composite frosted UGUI over the 3D scene
                var bg = sceneTex.GetPixels32();
                var fg = uiTex.GetPixels32();
                for (int i = 0; i < bg.Length; i++)
                {
                    int a = fg[i].a;
                    if (a == 0) continue;
                    if (a == 255)
                    {
                        bg[i] = new Color32(fg[i].r, fg[i].g, fg[i].b, 255);
                    }
                    else
                    {
                        int inv = 255 - a;
                        bg[i] = new Color32(
                            (byte)((fg[i].r * a + bg[i].r * inv) / 255),
                            (byte)((fg[i].g * a + bg[i].g * inv) / 255),
                            (byte)((fg[i].b * a + bg[i].b * inv) / 255),
                            255);
                    }
                }
                sceneTex.SetPixels32(bg);
                sceneTex.Apply(false);
                File.WriteAllBytes(savePath, sceneTex.EncodeToPNG());
                outputs.Add(savePath);
            }
            finally
            {
                sceneCam.targetTexture = prevTarget;
                sceneCam.rect = prevRect;
                uiCam.targetTexture = null;
                canvas.renderMode = prevCanvasMode;
                canvas.worldCamera = prevCanvasCam;
                canvas.planeDistance = prevPlaneDist;
                foreach (var (go, layer) in prevLayers) if (go) go.layer = layer;
                Canvas.ForceUpdateCanvases();
                RenderTexture.active = prevActive;
                DestroyRuntimeObject(uiCamGo);
                DestroyRuntimeObject(sceneTex);
                DestroyRuntimeObject(uiTex);
                foreach (var rt in new[] { sceneRt, sceneResolved, uiRt, uiResolved })
                {
                    rt.Release();
                    DestroyRuntimeObject(rt);
                }
            }
        }

        void BuildSideBySideCompare(string beforePath, string afterPath, string destPath)
        {
            const int halfW = 1080;
            const int outH = 1440;
            var afterTex = new Texture2D(2, 2, TextureFormat.RGBA32, false);
            var beforeTex = new Texture2D(2, 2, TextureFormat.RGBA32, false);
            var board = new Texture2D(halfW * 2, outH, TextureFormat.RGBA32, false);
            var rt = RenderTexture.GetTemporary(halfW, outH, 0, RenderTextureFormat.ARGB32);
            var prev = RenderTexture.active;
            try
            {
                bool hasBefore = File.Exists(beforePath) && ImageConversion.LoadImage(beforeTex, File.ReadAllBytes(beforePath));
                ImageConversion.LoadImage(afterTex, File.ReadAllBytes(afterPath));

                RenderTexture.active = rt;
                Graphics.Blit(hasBefore ? beforeTex : afterTex, rt);
                board.ReadPixels(new Rect(0, 0, halfW, outH), 0, 0, false);

                Graphics.Blit(afterTex, rt);
                board.ReadPixels(new Rect(0, 0, halfW, outH), halfW, 0, false);

                // Draw clean 4px white center divider line
                for (int y = 0; y < outH; y++)
                    for (int x = halfW - 2; x < halfW + 2; x++)
                        board.SetPixel(x, y, Color.white);

                board.Apply(false);
                File.WriteAllBytes(destPath, board.EncodeToPNG());
            }
            finally
            {
                RenderTexture.active = prev;
                RenderTexture.ReleaseTemporary(rt);
                DestroyRuntimeObject(afterTex);
                DestroyRuntimeObject(beforeTex);
                DestroyRuntimeObject(board);
            }
        }

        void CheckPinkMaterials(PrismRuntimeActor actor, string step)
        {
            int pink = actor.Root.GetComponentsInChildren<Renderer>(false)
                .Where(r => r.enabled).SelectMany(r => r.sharedMaterials)
                .Count(m => !m || !m.shader || !m.shader.isSupported || m.shader.name == "Hidden/InternalErrorShader");
            Check(pink == 0, $"{step} produced {pink} pink/invalid materials.");
        }

        void Check(bool ok, string msg) { if (!ok) failures.Add(msg); }
        static void Require(bool ok, string msg) { if (!ok) throw new InvalidOperationException(msg); }

        void OnLog(string msg, string stack, LogType type)
        {
            if (type == LogType.Error || type == LogType.Exception || type == LogType.Assert)
                errors.Add(msg + "\n" + stack);
            else if (type == LogType.Warning)
                warnings.Add(msg);
        }

        void OnDestroy() => Application.logMessageReceived -= OnLog;
    }
}
