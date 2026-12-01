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
    /// Stage G4 end-to-end PlayMode verifier &amp; real-engine screenshot capture driver.
    /// Zero UnityEditor dependencies, zero OnGUI.
    /// </summary>
    public sealed class PrismG4PlayModeVerifier : MonoBehaviour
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
            outDir = Path.GetFullPath(Path.Combine(Application.dataPath, "..", "..", "_review_packs", "g4_release_v01"));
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

            // Clean teardown & zero-leak check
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

            metrics["shutdown"] = new
            {
                liveBundles,
                vaultBundles,
                vaultRefs,
                totalLoads = vault?.TotalLoadCalls ?? 0,
                totalUnloads = vault?.TotalUnloadCalls ?? 0,
                errorCount = errors.Count,
                warningCount = warnings.Count
            };

            Check(liveBundles == 0 && vaultBundles == 0 && vaultRefs == 0,
                $"Residual AssetBundles/leases: live={liveBundles}, vault={vaultBundles}, refs={vaultRefs}");
            Check(errors.Count == 0, $"Console errors detected: {errors.Count}");

            Passed = failures.Count == 0;
            File.WriteAllText(Path.Combine(outDir, "g4_probe_report.json"), JsonConvert.SerializeObject(new
            {
                passed = Passed,
                realPlayMode = Application.isPlaying,
                unity = Application.unityVersion,
                graphics = SystemInfo.graphicsDeviceName,
                failures,
                errors,
                warningsCount = warnings.Count,
                warningsSample = warnings.Take(20).ToArray(),
                metrics,
                outputs
            }, Formatting.Indented));

            Debug.Log($"[G4] PASS={Passed} | errors={errors.Count} | warnings={warnings.Count} | failures={string.Join(" | ", failures)}");
            Finished = true;
        }

        IEnumerator RunChecks()
        {
            Require(Application.isPlaying, "Must run in genuine PlayMode.");
            var session = FindFirstObjectByType<PrismWorldSession>();
            var ui = FindFirstObjectByType<PrismWorldUiController>();
            var env = FindFirstObjectByType<PrismWorldEnvironmentController>();
            Require(session && ui && env, "Missing PrismWorldSession, PrismWorldUiController, or PrismWorldEnvironmentController.");

            session.CustomPresetDirectory = Path.Combine(outDir, "Presets");
            session.CustomAlbumDirectory = Path.Combine(outDir, "4k");
            if (!session.IsInitialized)
                session.InitializeSession(session.CustomPresetDirectory, session.CustomAlbumDirectory);
            ui.BuildUi();

            for (int i = 0; i < 12; i++) yield return null;
            Require(session.Actor != null && ui.RootCanvas != null, "Actor or UGUI Canvas failed to initialize.");

            var cam = session.mainCamera;
            var camCtrl = session.cameraController;
            var registry = session.locationRegistry;

            // ------------------------------------------------------------------
            // 1. Scene Integrity: 395 Ext283 Meshes, 0 Pink Materials, 0010 Backdrops Hidden
            // ------------------------------------------------------------------
            int shellMeshes = env.ext283ShellRoot ? env.ext283ShellRoot.GetComponentsInChildren<MeshRenderer>(true).Length : 0;
            int propsMeshes = env.ext283PropsRoot ? env.ext283PropsRoot.GetComponentsInChildren<MeshRenderer>(true).Length : 0;
            int totalExtColliders = (env.ext283ShellRoot ? env.ext283ShellRoot.GetComponentsInChildren<Collider>(true).Length : 0)
                                  + (env.ext283PropsRoot ? env.ext283PropsRoot.GetComponentsInChildren<Collider>(true).Length : 0);
            int pinkSceneMats = CountPinkMaterials(FindObjectsByType<Renderer>(FindObjectsSortMode.None));
            bool fakeBackdropsHidden = env.hiddenOfficeBackdropObjects != null &&
                env.hiddenOfficeBackdropObjects.Count > 0 &&
                env.hiddenOfficeBackdropObjects.All(g => !g || !g.activeInHierarchy);

            metrics["sceneIntegrity"] = new
            {
                shellMeshes,
                propsMeshes,
                totalExtMeshes = shellMeshes + propsMeshes,
                totalExtColliders,
                pinkSceneMats,
                fakeBackdropsHidden,
                hiddenBackdropsCount = env.hiddenOfficeBackdropObjects?.Count ?? 0,
                overheadWiresFound = env.overheadWiresObject != null,
                dayLut = env.dayLutTexture ? $"{env.dayLutTexture.name} ({env.dayLutTexture.width}x{env.dayLutTexture.height})" : "null",
                duskLut = env.duskLutTexture ? $"{env.duskLutTexture.name} ({env.duskLutTexture.width}x{env.duskLutTexture.height})" : "null",
                nightLut = env.nightLutTexture ? $"{env.nightLutTexture.name} ({env.nightLutTexture.width}x{env.nightLutTexture.height})" : "null",
                office2FMaterials = env.office2FMaterials?.Count ?? 0,
                streetAlwaysOnMaterials = env.streetAlwaysOnMaterials?.Count ?? 0,
                office2FSpillLights = env.office2FSpillLights?.Count ?? 0,
                streetAlwaysOnLights = env.streetAlwaysOnLights?.Count ?? 0
            };

            Check(shellMeshes == 363, $"Expected 363 building shell meshes, got {shellMeshes}.");
            Check(propsMeshes == 32, $"Expected 32 curb/props meshes, got {propsMeshes}.");
            Check(pinkSceneMats == 0, $"Detected {pinkSceneMats} pink/broken materials in scene.");
            Check(fakeBackdropsHidden, "Legacy 0010 fake sky/tree backdrops were not completely hidden.");
            Check(env.overheadWiresObject != null, "Step8_Street_OverheadWires node missing.");
            Check(env.dayLutTexture && env.duskLutTexture && env.nightLutTexture, "One or more 3D LUT strip textures missing.");

            // ------------------------------------------------------------------
            // 2. Vault Distributable Priority Check
            // ------------------------------------------------------------------
            var searchDirs = session.Vault.SearchDirectories.ToArray();
            bool assetCacheFirst = searchDirs.Length >= 2 &&
                searchDirs[0].EndsWith("AssetCache", StringComparison.OrdinalIgnoreCase);
            metrics["bundleVault"] = new
            {
                searchDirs,
                lastResolvedSourceDir = session.Vault.LastResolvedSourceDir,
                assetCacheFirst
            };
            Check(assetCacheFirst, $"Expected AssetCache as priority #1 in PrismBundleVault, got: {string.Join(" | ", searchDirs)}");

            // ------------------------------------------------------------------
            // 3. Location Registry Check (7 Unlocked Solid + 1 Locked Meeting Room)
            // ------------------------------------------------------------------
            var unlockedLocs = registry.locations.Where(l => l.CheckAvailable()).Select(l => l.id).ToArray();
            var lockedLocs = registry.locations.Where(l => !l.CheckAvailable()).Select(l => l.id).ToArray();
            bool meetingRejected = !session.SelectLocation("meeting_2f");

            // Overhead wires toggle test
            session.SetOverheadWiresVisible(false);
            bool wiresOffOk = env.overheadWiresObject && !env.overheadWiresObject.activeSelf;
            session.SetOverheadWiresVisible(true);
            bool wiresOnOk = env.overheadWiresObject && env.overheadWiresObject.activeSelf;

            metrics["locationsAndWires"] = new
            {
                unlockedCount = unlockedLocs.Length,
                unlockedLocs,
                lockedCount = lockedLocs.Length,
                lockedLocs,
                meetingRejected,
                wiresOffOk,
                wiresOnOk
            };

            Check(unlockedLocs.Length == 7, $"Expected 7 unlocked solid locations, got {unlockedLocs.Length}: {string.Join(",", unlockedLocs)}");
            Check(lockedLocs.Length == 1 && lockedLocs[0] == "meeting_2f" && meetingRejected,
                $"Expected only meeting_2f locked, got locked=[{string.Join(",", lockedLocs)}], rejected={meetingRejected}");
            Check(wiresOffOk && wiresOnOk, "Overhead wires toggle failed.");

            // ------------------------------------------------------------------
            // 4. Anti-Hollow & Rooftop Guard Rail Collision Probe
            // ------------------------------------------------------------------
            bool blockedHollow1F = Physics.Linecast(new Vector3(6.5f, -1.8f, -5.5f), new Vector3(0.0f, -1.8f, 0.5f));
            bool blockedHollow2FP21 = Physics.Linecast(new Vector3(-7.0f, 1.5f, -5.5f), new Vector3(-8.0f, 1.5f, 0.5f));
            bool blockedRooftopEdge = Physics.Linecast(new Vector3(-0.5f, 7.6f, 4.7f), new Vector3(-0.5f, 7.6f, -6.0f));
            metrics["collisionGuards"] = new
            {
                blockedHollow1F,
                blockedHollow2FP21,
                blockedRooftopEdge
            };
            Check(blockedHollow1F && blockedHollow2FP21 && blockedRooftopEdge,
                $"Anti-hollow / rooftop collider check failed: 1F={blockedHollow1F}, 2FP21={blockedHollow2FP21}, RF={blockedRooftopEdge}");

            // ------------------------------------------------------------------
            // 5. FPS Toggle (60 / 120 / Unlimited) + Fixed 60Hz Cloth Physics Check
            // ------------------------------------------------------------------
            var clothRunner = session.Actor.Root.GetComponent<PrismFixedStepClothRunner>();
            Require(clothRunner != null, "Missing PrismFixedStepClothRunner on runtime actor.");

            session.SetFrameRateMode(PrismFrameRateMode.Fps60);
            int target60 = Application.targetFrameRate;
            clothRunner.ResetTelemetry();
            for (int f = 0; f < 24; f++) yield return null;
            float hz60 = clothRunner.EffectiveStepRateHz;
            float maxDelta60 = clothRunner.LastMaxBoneDeltaDeg;

            session.SetFrameRateMode(PrismFrameRateMode.Fps120);
            int target120 = Application.targetFrameRate;
            clothRunner.ResetTelemetry();
            for (int f = 0; f < 36; f++) yield return null;
            float hz120 = clothRunner.EffectiveStepRateHz;
            float maxDelta120 = clothRunner.LastMaxBoneDeltaDeg;

            session.SetFrameRateMode(PrismFrameRateMode.Unlimited);
            int targetUnlim = Application.targetFrameRate;
            session.SetFrameRateMode(PrismFrameRateMode.Fps120);

            metrics["fpsAndFixedCloth"] = new
            {
                target60,
                target120,
                targetUnlim,
                clothDriverNativeDisabled = !session.Actor.Cloth.enabled,
                clothDriverSimulationActive = session.Actor.Cloth.enableSimulation,
                hz60 = Math.Round(hz60, 2),
                hz120 = Math.Round(hz120, 2),
                maxDelta60Deg = Math.Round(maxDelta60, 3),
                maxDelta120Deg = Math.Round(maxDelta120, 3)
            };

            Check(target60 == 60 && target120 == 120 && targetUnlim == -1,
                $"Unexpected targetFrameRate values: 60={target60}, 120={target120}, unlim={targetUnlim}");
            Check(!session.Actor.Cloth.enabled && session.Actor.Cloth.enableSimulation,
                "PrismFixedStepClothRunner did not take clean ownership of cloth stepping.");

            // ------------------------------------------------------------------
            // SHOT 3 FIRST (while already in 0010 Office): 03_0010_window_through_view.png
            // ------------------------------------------------------------------
            session.SelectLocation("office_2f");
            session.Presets.SetLighting(LightingPreset.Day);
            var winAnchor = registry.GetAnchor("office_window_stand");
            if (winAnchor != null) session.ApplyAnchor(winAnchor, autoSwitchPose: true, snapCamera: false);
            session.SetActorOffsets(-0.25f, 0.35f, 165f);
            session.Actor.PoseAndFace.SetEye(true, 0f, 0.15f);
            session.Actor.PoseAndFace.SetEye(false, 0f, 0.15f);
            for (int f = 0; f < 10; f++) yield return null;

            // Diagnostic raycast straight North (-Z) through the 2 8 3 window to verify unobstructed view
            var winHits = Physics.RaycastAll(new Vector3(0.42f, 1.48f, 0.42f), Vector3.back, 25f)
                .OrderBy(h => h.distance)
                .Select(h => $"{h.collider.name}@{h.distance:F2}m")
                .ToArray();
            metrics["windowThroughRaycast"] = winHits;

            // Camera inside 0010 looking North (-Z) straight through the 2 8 3 window to real 3D exterior trees & skybox
            camCtrl.SetPose(new Vector3(0.35f, 1.44f, 0.55f), 178f, 2.5f, 0f, 48f);
            ui.SetCleanView(true);
            for (int f = 0; f < 6; f++) yield return null;
            CaptureCameraPng(cam, Path.Combine(outDir, "03_0010_window_through_view.png"), 2560, 1440);

            // ------------------------------------------------------------------
            // SHOT 1: 01_ext_day_street_idol.png (Daylight street corner + full-body idol + full 283 building)
            // ------------------------------------------------------------------
            session.SelectLocation("street_corner");
            session.Presets.SetLighting(LightingPreset.Day);
            session.Actor.PoseAndFace.SetExpression(1);
            for (int f = 0; f < 10; f++) yield return null;

            var streetPos = registry.ActiveAnchor.position;
            // Frame full-body idol (head to shoes) on NW sidewalk with full 283 facade, 2 8 3 window, shops & trees
            camCtrl.LookAt(
                streetPos + new Vector3(4.20f, 1.65f, -5.20f),
                streetPos + new Vector3(-2.60f, 2.30f, 2.80f),
                fov: 48f);
            ui.SetCleanView(true);
            for (int f = 0; f < 6; f++) yield return null;
            // Lock open smiling eyes right before shutter so auto-blink never catches mid-blink
            session.Actor.PoseAndFace.SetEye(true, 0f, 0.25f);
            session.Actor.PoseAndFace.SetEye(false, 0f, 0.25f);
            yield return null;
            CaptureCameraPng(cam, Path.Combine(outDir, "01_ext_day_street_idol.png"), 2560, 1440);

            // ------------------------------------------------------------------
            // SHOT 2: 02_ext_night_on_vs_off.png (00319 Night ON vs 00320 Night OFF side-by-side)
            // ------------------------------------------------------------------
            // Hero exterior architectural camera at NW intersection framing 1F shops + 2F 283 window + 2F tree window + 3F
            Vector3 heroCamPos = new Vector3(10.80f, -0.35f, -13.60f);
            Vector3 heroAim = new Vector3(-1.20f, 1.55f, -0.80f);
            camCtrl.LookAt(heroCamPos, heroAim, fov: 44f);

            session.Presets.SetLighting(LightingPreset.NightLightsOn);
            for (int f = 0; f < 8; f++) yield return null;
            var nightOnTex = RenderCameraToTexture(cam, 1280, 1080);

            session.Presets.SetLighting(LightingPreset.NightDark);
            for (int f = 0; f < 8; f++) yield return null;
            var nightOffTex = RenderCameraToTexture(cam, 1280, 1080);

            // Measure 2F upper-middle brightness vs 1F lower-middle brightness for objective dual-circuit verification
            float lum2FOn = SampleRegionLuma(nightOnTex, 0.20f, 0.44f, 0.78f, 0.66f);
            float lum2FOff = SampleRegionLuma(nightOffTex, 0.20f, 0.44f, 0.78f, 0.66f);
            float lum1FOn = SampleRegionLuma(nightOnTex, 0.18f, 0.16f, 0.80f, 0.40f);
            float lum1FOff = SampleRegionLuma(nightOffTex, 0.18f, 0.16f, 0.80f, 0.40f);

            SaveSideBySidePng(nightOnTex, nightOffTex, Path.Combine(outDir, "02_ext_night_on_vs_off.png"));
            DestroyRuntimeObject(nightOnTex);
            DestroyRuntimeObject(nightOffTex);

            metrics["dualCircuitNight"] = new
            {
                heroCamPos = new[] { heroCamPos.x, heroCamPos.y, heroCamPos.z },
                actualCamPos = new[] { cam.transform.position.x, cam.transform.position.y, cam.transform.position.z },
                lum2F_NightOn = Math.Round(lum2FOn, 4),
                lum2F_NightOff = Math.Round(lum2FOff, 4),
                lum2F_Delta = Math.Round(lum2FOn - lum2FOff, 4),
                lum1F_NightOn = Math.Round(lum1FOn, 4),
                lum1F_NightOff = Math.Round(lum1FOff, 4),
                lum1F_RetainedRatio = lum1FOn > 1e-4f ? Math.Round(lum1FOff / lum1FOn, 3) : 0.0
            };
            Check(lum2FOn > lum2FOff + 0.012f, $"Dual-circuit 2F contrast too weak: on={lum2FOn:F4}, off={lum2FOff:F4}");
            Check(lum1FOff > 0.04f, $"1F Always-On street circuit too dark in NightDark: {lum1FOff:F4}");

            // ------------------------------------------------------------------
            // SHOT 5: 05_sw_terrace_and_dusk.png (3F SW Terrace at Dusk 00351)
            // ------------------------------------------------------------------
            session.SelectLocation("terrace_3f_sw");
            session.Presets.SetLighting(LightingPreset.Evening);
            session.Actor.PoseAndFace.SetExpression(1);
            for (int f = 0; f < 10; f++) yield return null;

            var tPos = registry.ActiveAnchor.position;
            // Stand on the open East side of the 3F SW terrace deck (Blender X=+1.70, Y=-11.95)
            // looking West-Southwest past idol toward terrace railing & golden-orange Dusk skybox!
            camCtrl.LookAt(
                tPos + new Vector3(-2.15f, 1.45f, 0.50f),
                tPos + new Vector3(0.35f, 1.08f, 0.15f),
                fov: 50f);
            ui.SetCleanView(true);
            for (int f = 0; f < 6; f++) yield return null;
            session.Actor.PoseAndFace.SetEye(true, 0f, 0.20f);
            session.Actor.PoseAndFace.SetEye(false, 0f, 0.20f);
            yield return null;
            CaptureCameraPng(cam, Path.Combine(outDir, "05_sw_terrace_and_dusk.png"), 2560, 1440);

            // ------------------------------------------------------------------
            // SHOT 4: 04_rooftop_and_teleport_ui.png (Rooftop RF + Expanded Scene/Lighting/Teleport Tab)
            // ------------------------------------------------------------------
            session.SelectLocation("rooftop_rf");
            session.Presets.SetLighting(LightingPreset.Day);
            session.SetFrameRateMode(PrismFrameRateMode.Fps120);
            session.SetActorOffsets(0f, 0f, -85f); // Turn idol 3/4 toward rooftop camera!
            session.Actor.PoseAndFace.SetExpression(1);
            for (int f = 0; f < 10; f++) yield return null;

            var rfPos = registry.ActiveAnchor.position;
            // Place idol slightly right of center so left UGUI drawer does not cover her!
            camCtrl.LookAt(
                rfPos + new Vector3(2.85f, 1.62f, 2.55f),
                rfPos + new Vector3(-0.95f, 1.15f, -0.40f),
                fov: 45f);
            ui.SetCleanView(false);
            ui.SetDrawerExpanded(true);
            ui.SelectTab(PrismUiTab.SceneLighting);
            Canvas.ForceUpdateCanvases();
            for (int f = 0; f < 6; f++) yield return null;
            session.Actor.PoseAndFace.SetEye(true, 0f, 0.20f);
            session.Actor.PoseAndFace.SetEye(false, 0f, 0.20f);
            yield return null;
            CaptureWithUi(cam, ui.RootCanvas, Path.Combine(outDir, "04_rooftop_and_teleport_ui.png"), 1920, 1080);

            // Quick teleport smoke across remaining solid points (1F NorthGate, 1F SW Porch, 2F West Corridor)
            var visitedIds = new List<string>();
            foreach (string id in new[] { "entrance_1f_north", "porch_1f_sw", "corridor_2f_west", "office_2f" })
            {
                bool ok = session.SelectLocation(id);
                Check(ok, "Failed to teleport to solid location: " + id);
                visitedIds.Add(id);
                yield return null;
                yield return null;
            }
            metrics["allSolidTeleportsVerified"] = visitedIds;

            // ------------------------------------------------------------------
            // v0.1.5 Verification: Real-time SSAA, URP Shadows, BGM, CleanView Exit Pill, 4K SSAA & 8K Shutter
            // ------------------------------------------------------------------
            var urpAsset = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
            session.Presets.SetLighting(LightingPreset.Day);
            session.SetQualityTier(QualityTier.High4K, overrideRenderScale: true);
            for (int f = 0; f < 4; f++) yield return null;

            float rtScale = urpAsset ? urpAsset.renderScale : 0f;
            float rtShadowDist = urpAsset ? urpAsset.shadowDistance : 0f;
            bool rtLinearFilter = urpAsset && urpAsset.upscalingFilter == UpscalingFilterSelection.Linear;
            Check(rtScale >= 1.49f, $"Expected High4K real-time renderScale >= 1.5, got {rtScale}");
            Check(rtShadowDist >= 60f, $"Expected URP shadowDistance >= 60m for tree shadows, got {rtShadowDist}");
            Check(rtLinearFilter, "Expected URP upscalingFilter == Linear for crisp SSAA downsampling.");

            // BGM verification (Day -> Evening -> NightLightsOn -> Manual Next -> Mute)
            var bgm = session.Bgm;
            Check(bgm != null, "Missing PrismBgmPlayer on session.");
            string bgmDay = bgm ? bgm.CurrentTrackTitle : "";
            bool bgmPlayingDay = bgm && bgm.IsPlaying;
            session.Presets.SetLighting(LightingPreset.Evening);
            yield return null;
            string bgmDusk = bgm ? bgm.CurrentTrackTitle : "";
            session.Presets.SetLighting(LightingPreset.NightLightsOn);
            yield return null;
            string bgmNight = bgm ? bgm.CurrentTrackTitle : "";
            session.Presets.SetLighting(LightingPreset.Day);
            yield return null;
            if (bgm)
            {
                bgm.SetMuted(true);
                Check(bgm.IsMuted && !bgm.IsPlaying, "BGM mute failed.");
                bgm.SetMuted(false);
            }
            Check(bgmPlayingDay && bgmDay != bgmDusk && bgmDusk != bgmNight,
                $"BGM auto-match failed: day={bgmDay}, dusk={bgmDusk}, night={bgmNight}");

            // CleanView floating exit pill capture
            ui.SetCleanView(true);
            Canvas.ForceUpdateCanvases();
            yield return null;
            yield return null;
            bool exitPillVisibleInClean = ui.CleanViewExitPillActive;
            Check(exitPillVisibleInClean, "CleanView floating exit pill should be active in CleanView.");
            CaptureWithUi(cam, ui.RootCanvas, Path.Combine(outDir, "07_clean_view_exit_pill.png"), 1920, 1080);
            ui.SetCleanView(false);
            yield return null;
            Check(!ui.CleanViewExitPillActive, "CleanView floating exit pill should hide when exiting CleanView.");

            // 2x SSAA 4K capture + Direct 8K capture at full-body office distance for 1:1 distant face sharpness audit
            ui.SetShutterOption(PrismShutterOption.Landscape4K);
            string photo4kSsaa = ui.TriggerShutterCapture();
            Check(!string.IsNullOrEmpty(photo4kSsaa) && File.Exists(photo4kSsaa), "4K SSAA shutter capture failed.");
            ui.SetShutterOption(PrismShutterOption.Landscape8K);
            string photo8k = ui.TriggerShutterCapture();
            Check(!string.IsNullOrEmpty(photo8k) && File.Exists(photo8k), "8K direct shutter capture failed.");
            ui.SetShutterOption(PrismShutterOption.Landscape4K);

            // Regression checks for night lighting:
            // 1) FaceFill default == 0 (no camera-following wall glow!)
            // 2) Outdoor NightLightsOn on 2F West Corridor receives natural warm window spill from lit 2F office window
            // 3) Indoor NightDark stays properly darkened (no NightLightsOn->NightDark fluorescent overwrite!)
            // 4) CharacterBrightnessScale slider scales character light cleanly and resets to 1.0
            session.SelectLocation("corridor_2f_west");
            session.Presets.SetLighting(LightingPreset.NightLightsOn);
            for (int f = 0; f < 4; f++) yield return null;
            Check(env.FaceFillIntensity <= 0.001f, $"Expected default FaceFillIntensity == 0 in NightLightsOn, got {env.FaceFillIntensity}");
            Check(!env.ActorIsIndoor, "Expected ActorIsIndoor == false on corridor_2f_west.");
            Color corridorNightOnCharLight = env.LastAppliedCharacterLight;
            CaptureCameraPng(cam, Path.Combine(outDir, "09_night_on_outdoor_corridor_fixed.png"), 1920, 1080);

            session.SelectLocation("office_2f");
            session.Presets.SetLighting(LightingPreset.NightDark);
            for (int f = 0; f < 4; f++) yield return null;
            Check(env.FaceFillIntensity <= 0.001f, $"Expected default FaceFillIntensity == 0 in NightDark, got {env.FaceFillIntensity}");
            Check(env.ActorIsIndoor, "Expected ActorIsIndoor == true in office_2f.");
            Color indoorNightDarkCharLight = env.LastAppliedCharacterLight;
            Check(indoorNightDarkCharLight.r <= 0.48f && indoorNightDarkCharLight.g <= 0.52f,
                $"Expected darkened indoor NightDark character light (r<=0.48, g<=0.52), got {indoorNightDarkCharLight}");
            CaptureCameraPng(cam, Path.Combine(outDir, "10_night_dark_indoor_no_glow.png"), 1920, 1080);

            // Verify CharacterBrightnessScale slider
            env.SetSunTuning(0f, env.SunPitchDeg, 1f, env.ShadowStrengthOverride, 0f, 0.75f);
            Color dimmedCharLight = env.LastAppliedCharacterLight;
            Check(dimmedCharLight.r < indoorNightDarkCharLight.r - 0.05f,
                $"Expected CharacterBrightnessScale=0.75 to dim character light, before={indoorNightDarkCharLight}, after={dimmedCharLight}");
            env.ResetLightingOverrides();
            Check(Mathf.Abs(env.CharacterBrightnessScale - 1f) < 0.01f,
                $"Expected ResetLightingOverrides to restore CharacterBrightnessScale=1.0, got {env.CharacterBrightnessScale}");

            session.Presets.SetLighting(LightingPreset.Day);
            yield return null;

            // Verify official original JP names + 133 synthesized variant sets (e.g. Meguru 303009/303011/303013)
            Check(session.Catalog.Ui.costumeSets.Count == 3260,
                $"Expected 3260 costumeSets (including 133 synthesized variants), got {session.Catalog.Ui.costumeSets.Count}");
            var megSet303009 = session.Catalog.Ui.costumeSets.FirstOrDefault(s => s.id == 303009);
            var megSet303011 = session.Catalog.Ui.costumeSets.FirstOrDefault(s => s.id == 303011);
            Check(megSet303009 != null && !string.IsNullOrEmpty(megSet303009.shortName), "Missing official name on Meguru set 303009.");
            Check(megSet303011 != null && megSet303011.shortName.Contains("フードオフ"),
                $"Expected synthesized Meguru hood-off set 303011, got {megSet303011?.shortName}");

            session.Wardrobe.WearCostumeSet(303009);
            session.NotifyExternalStateChange();
            ui.SetCleanView(false);
            ui.SelectTab(PrismUiTab.Wardrobe);
            ui.SelectWardrobeCategory(PrismWardrobeCategory.CostumeSets);
            Canvas.ForceUpdateCanvases();
            for (int f = 0; f < 6; f++) yield return null;
            CaptureWithUi(cam, ui.RootCanvas, Path.Combine(outDir, "11_wardrobe_jp_names_and_meguru_hood.png"), 1920, 1080);

            // Verify Kiriko Ready to Voyage (8020) self-shadows & matte-cloth anti-blowout fix
            session.SelectLocation("office_2f");
            session.Presets.SetLighting(LightingPreset.Day);
            session.SelectCharacter(8, live: false);
            session.Wardrobe.SetDress(8020);
            session.NotifyExternalStateChange();
            ui.SetCleanView(true);
            for (int f = 0; f < 6; f++) yield return null;

            // Left: SelfShadows ON + MatteClothProtect ON (fixed)
            var gMgr = session.globalManager;
            Check(gMgr && gMgr.selfShadows && env.CharacterSelfShadowsEnabled, "Expected SelfShadows ON by default.");
            Check(gMgr && gMgr.suppressMatteIndirectBlowout && env.MatteClothProtectEnabled, "Expected MatteClothProtect ON by default.");
            var shotFixed = RenderCameraToTexture(cam, 1280, 1080);

            // Right: SelfShadows OFF + MatteClothProtect OFF (previous flat-white behavior)
            env.SetCharacterShadowTuning(false, false, 0f, 30f, 0f, false);
            yield return null;
            Check(gMgr && !gMgr.selfShadows && !gMgr.suppressMatteIndirectBlowout, "Expected SelfShadows/MatteProtect toggle OFF to apply to globals.");
            var shotBefore = RenderCameraToTexture(cam, 1280, 1080);

            SaveSideBySidePng(shotFixed, shotBefore, Path.Combine(outDir, "12_kiriko_ready_to_voyage_selfshadow.png"));
            DestroyRuntimeObject(shotFixed);
            DestroyRuntimeObject(shotBefore);
            env.ResetLightingOverrides();
            Check(gMgr && gMgr.selfShadows && gMgr.suppressMatteIndirectBlowout, "Expected ResetLightingOverrides to restore SelfShadows/MatteProtect.");

            // Restore Fuyuko cleanly
            session.SelectCharacter(18, live: false);
            yield return null;

            metrics["v015Upgrades"] = new
            {
                realTimeRenderScale = rtScale,
                realTimeLinearUpscaling = rtLinearFilter,
                urpShadowDistance = rtShadowDist,
                bgmDay,
                bgmDusk,
                bgmNight,
                bgmPlayingDay,
                exitPillVisibleInClean,
                photo4kSsaaPath = photo4kSsaa,
                photo4kSsaaBytes = File.Exists(photo4kSsaa) ? new FileInfo(photo4kSsaa).Length : 0L,
                photo8kPath = photo8k,
                photo8kBytes = File.Exists(photo8k) ? new FileInfo(photo8k).Length : 0L
            };
        }

        static float SampleRegionLuma(Texture2D tex, float x0, float y0, float x1, float y1)
        {
            int ix0 = Mathf.Clamp(Mathf.RoundToInt(x0 * tex.width), 0, tex.width - 1);
            int ix1 = Mathf.Clamp(Mathf.RoundToInt(x1 * tex.width), 0, tex.width - 1);
            int iy0 = Mathf.Clamp(Mathf.RoundToInt(y0 * tex.height), 0, tex.height - 1);
            int iy1 = Mathf.Clamp(Mathf.RoundToInt(y1 * tex.height), 0, tex.height - 1);
            var px = tex.GetPixels32();
            double sum = 0.0;
            int cnt = 0;
            for (int y = iy0; y < iy1; y += 2)
            {
                int row = y * tex.width;
                for (int x = ix0; x < ix1; x += 2)
                {
                    Color32 c = px[row + x];
                    sum += (0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b) / 255.0;
                    cnt++;
                }
            }
            return cnt > 0 ? (float)(sum / cnt) : 0f;
        }

        Texture2D RenderCameraToTexture(Camera cam, int width, int height)
        {
            var desc = new RenderTextureDescriptor(width, height, GraphicsFormat.R8G8B8A8_UNorm, GraphicsFormat.D32_SFloat_S8_UInt) { msaaSamples = 4 };
            var rt = new RenderTexture(desc);
            desc.msaaSamples = 1;
            desc.depthStencilFormat = GraphicsFormat.None;
            var resolved = new RenderTexture(desc);
            var tex = new Texture2D(width, height, TextureFormat.RGBA32, false);

            var prevTarget = cam.targetTexture;
            var prevActive = RenderTexture.active;
            var prevRect = cam.rect;
            try
            {
                rt.Create();
                resolved.Create();
                cam.targetTexture = rt;
                cam.rect = new Rect(0f, 0f, 1f, 1f);
                cam.Render();
                rt.ResolveAntiAliasedSurface(resolved);
                RenderTexture.active = resolved;
                tex.ReadPixels(new Rect(0, 0, width, height), 0, 0, false);
                tex.Apply(false);
                return tex;
            }
            finally
            {
                cam.targetTexture = prevTarget;
                cam.rect = prevRect;
                RenderTexture.active = prevActive;
                rt.Release();
                resolved.Release();
                DestroyRuntimeObject(rt);
                DestroyRuntimeObject(resolved);
            }
        }

        void CaptureCameraPng(Camera cam, string savePath, int width, int height)
        {
            var tex = RenderCameraToTexture(cam, width, height);
            try
            {
                WriteBytesSafe(savePath, tex.EncodeToPNG());
                outputs.Add(savePath);
            }
            finally
            {
                DestroyRuntimeObject(tex);
            }
        }

        void SaveSideBySidePng(Texture2D left, Texture2D right, string savePath)
        {
            int w = left.width + right.width + 8;
            int h = Mathf.Max(left.height, right.height);
            var combined = new Texture2D(w, h, TextureFormat.RGBA32, false);
            var bg = new Color32[w * h];
            var divider = new Color32(28, 34, 48, 255);
            for (int i = 0; i < bg.Length; i++) bg[i] = divider;
            combined.SetPixels32(bg);
            combined.SetPixels32(0, 0, left.width, left.height, left.GetPixels32());
            combined.SetPixels32(left.width + 8, 0, right.width, right.height, right.GetPixels32());
            combined.Apply(false);
            WriteBytesSafe(savePath, combined.EncodeToPNG());
            outputs.Add(savePath);
            DestroyRuntimeObject(combined);
        }

        void CaptureWithUi(Camera sceneCam, Canvas canvas, string savePath, int width, int height)
        {
            var desc = new RenderTextureDescriptor(width, height, GraphicsFormat.R8G8B8A8_UNorm, GraphicsFormat.D32_SFloat_S8_UInt) { msaaSamples = 4 };
            var sceneRt = new RenderTexture(desc);
            var uiRt = new RenderTexture(desc);
            desc.msaaSamples = 1;
            desc.depthStencilFormat = GraphicsFormat.None;
            var sceneResolved = new RenderTexture(desc);
            var uiResolved = new RenderTexture(desc);
            var sceneTex = new Texture2D(width, height, TextureFormat.RGBA32, false);
            var uiTex = new Texture2D(width, height, TextureFormat.RGBA32, false);

            var uiCamGo = new GameObject("G4_TransientUiCam");
            var uiCam = uiCamGo.AddComponent<Camera>();
            uiCam.clearFlags = CameraClearFlags.SolidColor;
            uiCam.backgroundColor = new Color(0f, 0f, 0f, 0f);
            uiCam.cullingMask = 1 << 5;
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

                bool canvasWasEnabled = canvas.enabled;
                canvas.enabled = false;
                sceneCam.targetTexture = sceneRt;
                sceneCam.rect = new Rect(0f, 0f, 1f, 1f);
                sceneCam.Render();
                sceneRt.ResolveAntiAliasedSurface(sceneResolved);
                RenderTexture.active = sceneResolved;
                sceneTex.ReadPixels(new Rect(0, 0, width, height), 0, 0, false);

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

                var bg = sceneTex.GetPixels32();
                var fg = uiTex.GetPixels32();
                for (int i = 0; i < bg.Length; i++)
                {
                    int a = fg[i].a;
                    if (a == 0) continue;
                    if (a == 255)
                        bg[i] = new Color32(fg[i].r, fg[i].g, fg[i].b, 255);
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
                WriteBytesSafe(savePath, sceneTex.EncodeToPNG());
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

        static int CountPinkMaterials(Renderer[] renderers)
        {
            int pink = 0;
            foreach (var r in renderers)
            {
                if (!r || !r.enabled || !r.gameObject.activeInHierarchy) continue;
                foreach (var m in r.sharedMaterials)
                {
                    if (!m || !m.shader || !m.shader.isSupported || m.shader.name == "Hidden/InternalErrorShader")
                        pink++;
                }
            }
            return pink;
        }

        void Check(bool ok, string msg) { if (!ok) failures.Add(msg); }
        static void Require(bool ok, string msg) { if (!ok) throw new InvalidOperationException(msg); }

        static void WriteBytesSafe(string path, byte[] bytes)
        {
            string tmp = path + "." + Guid.NewGuid().ToString("N") + ".tmp";
            File.WriteAllBytes(tmp, bytes);
            try
            {
                if (File.Exists(path)) File.Replace(tmp, path, null);
                else File.Move(tmp, path);
            }
            catch { File.Copy(tmp, path, true); }
            finally { if (File.Exists(tmp)) File.Delete(tmp); }
        }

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
