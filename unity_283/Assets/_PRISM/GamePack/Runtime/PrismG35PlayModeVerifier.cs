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
    /// Genuine PlayMode end-to-end verifier for Stage G3.5-B:
    /// - Vivid catalog contract & 12 sit gaze rules
    /// - Dual-slot smooth CrossFade + 4-mode state machine (in_lp_out, in_lp_blendout, pure_loop, oneshot_blendout)
    /// - Official 20-frame auto-blink sequence + manual eye-close yielding
    /// - Wardrobe dress_a / dress_b try-on reaction + rapid-swap resilience + 28-idol strip auto-scroll
    /// - Seated UpperBody.mask overlay + 36-bone admot skirt protection + hips/legs zero-drift
    /// - UI polish (autofocus manual distance disabled/greyed, clean capsule sliders, expanded motion list, 77 photo pose Chinese names)
    /// - Decoupled freeze + Clean View [H] 4K shutter + chara_initial_jump01 audit
    /// Zero UnityEditor, zero OnGUI.
    /// </summary>
    public sealed class PrismG35PlayModeVerifier : MonoBehaviour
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
            outDir = Path.GetFullPath(Path.Combine(Application.dataPath, "..", "..", "_review_packs", "g35_vivid_runtime_4k"));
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

            Check(liveBundles == 0 && vaultBundles == 0 && vaultRefs == 0,
                $"Residual AssetBundles/leases: live={liveBundles}, vault={vaultBundles}, refs={vaultRefs}");
            Check(transformWarnings == 0, $"Transform DontSave warnings: {transformWarnings}");
            Check(errors.Count == 0, $"Console errors detected: {errors.Count}");

            Passed = failures.Count == 0;
            File.WriteAllText(Path.Combine(outDir, "g35_probe_report.json"), JsonConvert.SerializeObject(new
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

            Debug.Log($"[G3.5-B] PASS={Passed} | errors={errors.Count} | transformWarn={transformWarnings} | failures={string.Join(" | ", failures)}");
            Finished = true;
        }

        IEnumerator RunChecks()
        {
            Require(Application.isPlaying, "Must run in genuine PlayMode.");
            var session = FindFirstObjectByType<PrismWorldSession>();
            var ui = FindFirstObjectByType<PrismWorldUiController>();
            Require(session && ui, "Missing PrismWorldSession or PrismWorldUiController.");

            session.CustomPresetDirectory = Path.Combine(outDir, "Presets");
            session.CustomAlbumDirectory = Path.Combine(outDir, "4k");
            if (!session.IsInitialized)
                session.InitializeSession(session.CustomPresetDirectory, session.CustomAlbumDirectory);
            ui.BuildUi();

            for (int i = 0; i < 12; i++) yield return null;
            Require(session.Actor != null && ui.RootCanvas != null, "Actor or UGUI Canvas failed to initialize.");
            CheckPinkMaterials(session.Actor, "initial-load");

            var cam = session.mainCamera;
            var pose = session.Actor.PoseAndFace;
            var catalog = session.Catalog;

            // ------------------------------------------------------------------
            // 0. Data Contract Alignment & Posture Gate Checks
            // ------------------------------------------------------------------
            var curatedAll = catalog.Vivid.GetCuratedPresets(null);
            var curatedStand = catalog.Vivid.GetCuratedPresets(false);
            var curatedSit = catalog.Vivid.GetCuratedPresets(true);
            int sitGazeCount = catalog.SitGazeRules?.rules?.Count ?? 0;

            bool standRejectedSitPreset = !pose.ConfigureVivid(true, "sofa_chat");
            bool standAcceptedStandPreset = pose.ConfigureVivid(true, "office_daily");

            // Verify all 6 motionTypes have playable dress_a & dress_b
            var dressA = catalog.Vivid.Find("dress_a");
            var dressB = catalog.Vivid.Find("dress_b");
            bool dressAll6 = dressA != null && dressB != null &&
                Enumerable.Range(1, 6).All(mt => dressA.ForType(mt) != null && dressB.ForType(mt) != null);

            metrics["dataContract"] = new
            {
                schemaVersion = catalog.Vivid.schemaVersion,
                source = catalog.Vivid.source,
                families = catalog.Vivid.families.Length,
                totalPresets = catalog.Vivid.presets.Length,
                curatedPresets = curatedAll.Length,
                curatedStand = curatedStand.Select(p => p.id).ToArray(),
                curatedSit = curatedSit.Select(p => p.id).ToArray(),
                sitGazeRulesCount = sitGazeCount,
                standRejectedSitPreset,
                standAcceptedStandPreset,
                dressReactionAll6MotionTypes = dressAll6,
                photoPoseOfficialNamesCount = catalog.Motions.poseNames.Count,
                photoPoseClipsTotal = catalog.Motions.allMotpClips.Count
            };

            Check(catalog.Vivid.families.Length == 482, $"Expected 482 vivid families, got {catalog.Vivid.families.Length}.");
            Check(curatedAll.Length == 8 && curatedStand.Length == 5 && curatedSit.Length == 3,
                $"Expected 8 curated presets (5 stand + 3 sit), got {curatedAll.Length} ({curatedStand.Length}+{curatedSit.Length}).");
            Check(sitGazeCount == 12, $"Expected 12 sit gaze rules, got {sitGazeCount}.");
            Check(standRejectedSitPreset && standAcceptedStandPreset, "Standing posture preset gating failed.");
            Check(dressAll6, "dress_a / dress_b do not cover all 6 motionTypes.");

            // ------------------------------------------------------------------
            // 1. Verify all 4 playModes smoothly run & return to baseIdleLoop
            // ------------------------------------------------------------------
            var fourModeResults = new Dictionary<string, object>();
            var testFamilies = new[]
            {
                ("in_lp_out", "chara_initial_wavehands01"),
                ("in_lp_blendout", "chara_initial_handframe"),
                ("pure_loop", "chara_initial_circlehand_r_03"),
                ("oneshot_blendout", "chara_initial_bow01")
            };
            foreach (var (expectedMode, famId) in testFamilies)
            {
                bool started = pose.TryPlayInteraction(famId, holdSeconds: 0.45f, continuous: false);
                var observedPhases = new List<string>();
                float elapsed = 0f;
                bool sawActive = false;
                while (elapsed < 8f)
                {
                    if (pose.IsInteracting)
                    {
                        sawActive = true;
                        string ph = pose.InteractionPhase ?? "";
                        if (observedPhases.Count == 0 || observedPhases[observedPhases.Count - 1] != ph)
                            observedPhases.Add(ph);
                    }
                    else if (sawActive)
                    {
                        break;
                    }
                    elapsed += Time.deltaTime;
                    yield return null;
                }
                bool returnedToIdle = !pose.IsInteracting && pose.MotionBundle != null &&
                    pose.MotionBundle.IndexOf("wait", StringComparison.OrdinalIgnoreCase) >= 0;
                fourModeResults[expectedMode] = new
                {
                    family = famId,
                    started,
                    sawActive,
                    observedPhases,
                    returnedToIdle,
                    finalMotionBundle = pose.MotionBundle,
                    elapsedSec = Math.Round(elapsed, 2)
                };
                Check(started && sawActive && returnedToIdle,
                    $"4-mode test failed for {expectedMode} ({famId}): started={started}, sawActive={sawActive}, returned={returnedToIdle}, phases={string.Join("->", observedPhases)}");
            }
            metrics["fourPlayModes"] = fourModeResults;

            // ------------------------------------------------------------------
            // 2. 01_vivid_standing_and_ui.png — Upgraded Pose/Vivid Panel + Live Standing Gesture
            // ------------------------------------------------------------------
            var standAnchor = session.locationRegistry.GetAnchor("office_center_stand");
            session.ApplyAnchor(standAnchor, autoSwitchPose: true, snapCamera: false);
            pose.ConfigureVivid(true, "cheerful_chat");
            pose.SetExpression(1);
            pose.SetGaze(PrismGazeMode.Camera);

            ui.SetCleanView(false);
            ui.SetDrawerExpanded(true);
            ui.SelectTab(PrismUiTab.PoseFace);
            ui.SetPresetChoicesVisible(true);
            ui.ChangeMotionCategory("daily");
            ui.SelectMoodFilter("");
            ui.SetMotionSearchQuery("");

            // Verify photo pose tab preserves official Chinese names before switching back to daily
            ui.ChangeMotionCategory("photo");
            yield return null;
            bool hasOfficialPhotoNames = ui.RootCanvas.GetComponentsInChildren<UnityEngine.UI.Text>(true)
                .Any(t => t.text.Contains("摆剪刀手") || t.text.Contains("比心"));
            Check(hasOfficialPhotoNames, "Official Chinese photo pose names missing in Photo category.");

            // Test mood filter & keyword search cleanly, then return to daily + all moods for clean screenshot
            ui.ChangeMotionCategory("daily");
            ui.SelectMoodFilter("happy");
            yield return null;
            int happyCount = ui.RootCanvas.GetComponentsInChildren<UnityEngine.UI.Button>(true)
                .Count(b => b.name.StartsWith("Motion_", StringComparison.Ordinal));
            ui.SelectMoodFilter("");
            yield return null;
            int allDailyCount = ui.RootCanvas.GetComponentsInChildren<UnityEngine.UI.Button>(true)
                .Count(b => b.name.StartsWith("Motion_", StringComparison.Ordinal));
            Check(happyCount > 0 && happyCount < allDailyCount,
                $"Mood filter did not narrow daily motions: happy={happyCount}, all={allDailyCount}.");
            Check(ui.MotionScrollPreferredHeight >= 280f,
                $"Motion scroll height not expanded: {ui.MotionScrollPreferredHeight}.");

            session.cameraController.LookAt(
                new Vector3(1.42f, 1.38f, 0.35f),
                new Vector3(-0.65f, 0.96f, -0.58f),
                fov: 40f, roll: 0f);

            // Play a cheerful standing gesture (hand wave) and capture mid-loop
            pose.TryPlayInteraction("chara_initial_wavehands01", holdSeconds: 2.5f, continuous: false);
            float waitWave = 0f;
            while (waitWave < 2.5f && pose.InteractionPhase != "Loop")
            {
                waitWave += Time.deltaTime;
                yield return null;
            }
            for (int i = 0; i < 14; i++) yield return null;
            Canvas.ForceUpdateCanvases();
            CaptureCompositeWithUi(cam, ui.RootCanvas, Path.Combine(outDir, "01_vivid_standing_and_ui.png"), 1920, 1080);
            pose.StopInteraction();
            float stopWave = 0f;
            while (pose.IsInteracting && stopWave < 5f)
            {
                stopWave += Mathf.Min(Time.deltaTime, 1f / 24f);
                yield return null;
            }
            for (int i = 0; i < 15; i++) yield return null;

            // ------------------------------------------------------------------
            // 3. 02_vivid_blink_sequence.png — 3-frame close-up (Open -> 20f Blink Peak -> Reopen) + Manual Yield
            // ------------------------------------------------------------------
            ui.SetCleanView(true);
            pose.SetFrozen(false);
            pose.SetExpression(0);
            pose.SetGaze(PrismGazeMode.Camera);
            // Frame close-up on Fuyuko's face
            var headTf = session.Actor.Head.GetComponentsInChildren<Transform>(true)
                .FirstOrDefault(t => t.name.Equals("Head", StringComparison.OrdinalIgnoreCase)) ?? session.Actor.Head.transform;
            Vector3 facePos = headTf.position + Vector3.up * 0.04f;
            Vector3 faceForward = session.Actor.Root.transform.forward;
            session.cameraController.LookAt(
                facePos + faceForward * 0.62f + Vector3.up * 0.01f,
                facePos,
                fov: 28f, roll: 0f);
            for (int i = 0; i < 12; i++) yield return null;

            // Ensure eyes start open before capturing Frame 1
            float blinkTimeout = 0f;
            while (pose.AutoBlinkWeight > 0.05f && blinkTimeout < 2f)
            {
                blinkTimeout += Time.deltaTime;
                yield return null;
            }
            var texOpen = RenderSceneToTexture(cam, 640, 720);
            float openWeight = pose.AutoBlinkWeight;

            // Wait for genuine real-time 20-frame auto-blink peak (weight >= 0.88)
            float peakWeight = 0f;
            Texture2D texClosed = null;
            blinkTimeout = 0f;
            while (blinkTimeout < 6.0f)
            {
                float w = pose.AutoBlinkWeight;
                if (w > peakWeight) peakWeight = w;
                if (w >= 0.88f)
                {
                    texClosed = RenderSceneToTexture(cam, 640, 720);
                    peakWeight = w;
                    break;
                }
                blinkTimeout += Time.deltaTime;
                yield return null;
            }

            // Wait for blink to reopen back to < 0.05
            blinkTimeout = 0f;
            while (pose.AutoBlinkWeight > 0.05f && blinkTimeout < 2.0f)
            {
                blinkTimeout += Time.deltaTime;
                yield return null;
            }
            for (int i = 0; i < 3; i++) yield return null;
            var texReopen = RenderSceneToTexture(cam, 640, 720);
            float reopenWeight = pose.AutoBlinkWeight;

            // Verify manual eye-close yielding (Expression 9: 闭上眼睛)
            pose.SetExpression(9);
            yield return null;
            bool yieldedOnClosedExpr = pose.AutoBlinkYielded && !pose.AutoBlinkRunning;
            pose.SetExpression(1);
            yield return null;
            bool resumedAfterOpenExpr = !pose.AutoBlinkYielded && pose.AutoBlinkRunning;

            metrics["autoBlink"] = new
            {
                openWeight = Math.Round(openWeight, 3),
                peakWeight = Math.Round(peakWeight, 3),
                reopenWeight = Math.Round(reopenWeight, 3),
                yieldedOnClosedExpr,
                resumedAfterOpenExpr
            };
            Check(texClosed != null && peakWeight >= 0.88f && openWeight < 0.05f && reopenWeight < 0.05f,
                $"Auto-blink 3-frame capture failed: open={openWeight:F2}, peak={peakWeight:F2}, reopen={reopenWeight:F2}");
            Check(yieldedOnClosedExpr && resumedAfterOpenExpr,
                $"Auto-blink manual yield failed: yielded={yieldedOnClosedExpr}, resumed={resumedAfterOpenExpr}");

            string blinkStripPath = Path.Combine(outDir, "02_vivid_blink_sequence.png");
            SaveThreePanelHorizontal(texOpen, texClosed ?? texOpen, texReopen, blinkStripPath);
            outputs.Add(blinkStripPath);
            DestroyRuntimeObject(texOpen);
            if (texClosed) DestroyRuntimeObject(texClosed);
            DestroyRuntimeObject(texReopen);

            // ------------------------------------------------------------------
            // 4. 03_wardrobe_dress_reaction.png — Wardrobe Auto-Scroll + Dress Reaction + Rapid Swap Stress
            // ------------------------------------------------------------------
            ui.SetCleanView(false);
            ui.SetDrawerExpanded(true);
            ui.SelectTab(PrismUiTab.Wardrobe);
            ui.SetAllowCrossCharacter(false);
            ui.SelectWardrobeCategory(PrismWardrobeCategory.Costumes);
            ui.ScrollIdolStripToSelected(18);
            for (int i = 0; i < 6; i++) yield return null;

            float idolScrollX = ui.IdolStripNormalizedX;
            Check(idolScrollX > 0.35f && idolScrollX < 0.90f,
                $"28-idol strip did not auto-scroll to chara #18: normalizedX={idolScrollX:F3}");

            // Regression check: collapsing/expanding drawer & toggling CleanView [H] must NOT blank WardrobeGrid
            ui.SetDrawerExpanded(false);
            yield return null;
            int cellsWhileCollapsed = ui.WardrobeGrid.ActiveCellCount;
            ui.SetDrawerExpanded(true);
            yield return null;
            int cellsAfterExpand = ui.WardrobeGrid.ActiveCellCount;
            ui.SetCleanView(true);
            yield return null;
            ui.SetCleanView(false);
            yield return null;
            int cellsAfterCleanRestore = ui.WardrobeGrid.ActiveCellCount;
            Check(cellsWhileCollapsed == 0 && cellsAfterExpand > 0 && cellsAfterCleanRestore > 0,
                $"WardrobeGrid OnEnable restore failed: collapsed={cellsWhileCollapsed}, expand={cellsAfterExpand}, cleanRestore={cellsAfterCleanRestore}");
            metrics["virtualGridLifecycle"] = new
            {
                cellsWhileCollapsed,
                cellsAfterExpand,
                cellsAfterCleanRestore
            };

            // Pick 3 distinct dresses for Fuyuko (#18) to verify rapid swap + dress_a/dress_b reaction
            var fuyukoDresses = catalog.Ui.costumes
                .Where(c => c.charaId == 18 && c.dressModule != session.Actor.Wardrobe.dressModule)
                .Take(3)
                .ToArray();
            Require(fuyukoDresses.Length >= 2, "Not enough Fuyuko dresses for dress reaction test.");

            // Rapidly swap dresses 2 times in quick succession (tests cancellation & zero errors)
            int countBefore = pose.DressReactionCount;
            session.Wardrobe.SetDress(fuyukoDresses[0].id);
            for (int i = 0; i < 4; i++) yield return null;
            session.Wardrobe.SetDress(fuyukoDresses[1].id);
            session.NotifyExternalStateChange();

            // Refresh pose ref (same actor instance)
            pose = session.Actor.PoseAndFace;
            int countAfterRapid = pose.DressReactionCount;
            string rapidFamily = pose.LastDressReactionFamily;
            Check(countAfterRapid >= countBefore + 2,
                $"Rapid dress swaps did not trigger dress reactions: before={countBefore}, after={countAfterRapid}");

            // Frame Fuyuko cleanly in right viewport while dress reaction plays + Wardrobe drawer open
            session.cameraController.LookAt(
                new Vector3(1.42f, 1.38f, 0.35f),
                new Vector3(-0.65f, 0.96f, -0.58f),
                fov: 40f, roll: 0f);
            // Ensure we capture clearly during active dress_a (in_lp_out for motionType 6)
            pose.PlayDressReaction("dress_a");
            float waitDress = 0f;
            while (waitDress < 2.2f && pose.InteractionPhase != "Loop")
            {
                waitDress += Time.deltaTime;
                yield return null;
            }
            for (int i = 0; i < 8; i++) yield return null;
            bool dressActiveDuringShot = pose.IsInteracting && pose.ActiveInteractionFamilyId == "dress_a";
            ui.ScrollIdolStripToSelected(18);
            ui.WardrobeGrid.RefreshVisible();
            Canvas.ForceUpdateCanvases();
            yield return null;

            CaptureCompositeWithUi(cam, ui.RootCanvas, Path.Combine(outDir, "03_wardrobe_dress_reaction.png"), 1920, 1080);

            // Wait for dress reaction to smoothly blend back to idle (motdrs_action06a is 7.5s in + 0.9s lp + 1.83s out)
            float dressReturnSec = 0f;
            while (pose.IsInteracting && dressReturnSec < 14f)
            {
                dressReturnSec += Mathf.Min(Time.deltaTime, 1f / 24f);
                yield return null;
            }
            bool dressReturnedIdle = !pose.IsInteracting;
            Check(dressActiveDuringShot && dressReturnedIdle,
                $"Dress reaction check failed: activeDuringShot={dressActiveDuringShot}, returnedIdle={dressReturnedIdle}, waitSec={dressReturnSec:F2}");
            metrics["wardrobeDressReaction"] = new
            {
                idolStripNormalizedX = Math.Round(idolScrollX, 3),
                rapidReactionCountDelta = countAfterRapid - countBefore,
                rapidLastFamily = rapidFamily,
                activeDuringShot = dressActiveDuringShot,
                returnedToIdle = dressReturnedIdle,
                returnWaitSec = Math.Round(dressReturnSec, 2),
                finalMotionBundle = pose.MotionBundle
            };

            // ------------------------------------------------------------------
            // 5. 04_seated_upperbody_overlay.png — Seated Sofa admot Skirt + UpperBody.mask Overlay
            // ------------------------------------------------------------------
            session.Wardrobe.WearCostumeSet(718001);
            session.Wardrobe.SetDress(718002); // Official 36-bone admot_dress_sitwait06_0117_18pl06
            session.NotifyExternalStateChange();
            yield return null;

            pose = session.Actor.PoseAndFace;
            var sofaAnchor = session.locationRegistry.GetAnchor("office_sofa_main");
            Require(sofaAnchor != null && sofaAnchor.isSeated, "Missing office_sofa_main anchor.");
            session.ApplyAnchor(sofaAnchor, autoSwitchPose: true, snapCamera: false, teleport: true);
            pose.SetExpression(1);
            pose.SetGaze(PrismGazeMode.Camera);
            for (int i = 0; i < 20; i++) yield return null;

            bool sitRejectedStandPreset = !pose.ConfigureVivid(true, "office_daily");
            bool sitAcceptedSofaPreset = pose.ConfigureVivid(true, "sofa_cheerful");
            string sitGazeTarget = pose.ActiveSitGazeTarget;

            var animator = session.Actor.Dress.GetComponent<Animator>();
            var hipsTf = animator.GetBoneTransform(HumanBodyBones.Hips);
            var legLTf = animator.GetBoneTransform(HumanBodyBones.LeftUpperLeg);
            var legRTf = animator.GetBoneTransform(HumanBodyBones.RightUpperLeg);
            Vector3 hipsBefore = hipsTf.position;
            Vector3 legLBefore = legLTf.position;
            Vector3 legRBefore = legRTf.position;

            // Trigger seated UpperBody.mask overlay gesture (V-sign / wave from sofa_cheerful)
            bool seatedOverlayStarted = pose.TryPlayInteraction("chara_initial_peacer2_03", holdSeconds: 2.5f, continuous: false);
            float waitUpper = 0f;
            while (waitUpper < 3.0f && (pose.UpperLayerWeight < 0.95f || pose.InteractionPhase != "Loop"))
            {
                waitUpper += Time.deltaTime;
                yield return null;
            }
            for (int i = 0; i < 12; i++) yield return null;

            float hipsDrift = Vector3.Distance(hipsBefore, hipsTf.position);
            float legLDrift = Vector3.Distance(legLBefore, legLTf.position);
            float legRDrift = Vector3.Distance(legRBefore, legRTf.position);
            float peakUpperWeight = pose.UpperLayerWeight;
            string upperBundle = pose.UpperMotionBundle;
            int admotBones = pose.AnimatedSkirtBones;
            bool skirtMuted = session.Actor.Cloth.AreSkirtGroupsMuted;

            ui.SelectTab(PrismUiTab.PoseFace);
            ui.SetPresetChoicesVisible(true);
            session.cameraController.LookAt(
                new Vector3(1.52f, 1.18f, -0.25f),
                new Vector3(-0.08f, 0.74f, -1.88f),
                fov: 40f, roll: 0f);
            for (int i = 0; i < 6; i++) yield return null;
            Canvas.ForceUpdateCanvases();
            CaptureCompositeWithUi(cam, ui.RootCanvas, Path.Combine(outDir, "04_seated_upperbody_overlay.png"), 1920, 1080);

            // Fade overlay smoothly back to sitwait (using animation-clamped dt)
            pose.StopInteraction();
            float fadeOutWait = 0f;
            while ((pose.UpperLayerWeight > 0.001f || pose.IsInteracting) && fadeOutWait < 8f)
            {
                fadeOutWait += Mathf.Min(Time.deltaTime, 1f / 24f);
                yield return null;
            }
            bool upperFadedOut = pose.UpperLayerWeight <= 0.001f && !pose.IsInteracting;

            metrics["seatedOverlay"] = new
            {
                sitRejectedStandPreset,
                sitAcceptedSofaPreset,
                sitGazeTarget,
                admotBones,
                skirtMuted,
                seatedOverlayStarted,
                upperBundle,
                peakUpperWeight = Math.Round(peakUpperWeight, 3),
                hipsDriftMeters = Math.Round(hipsDrift, 4),
                legLDriftMeters = Math.Round(legLDrift, 4),
                legRDriftMeters = Math.Round(legRDrift, 4),
                upperFadedOut
            };
            Check(sitRejectedStandPreset && sitAcceptedSofaPreset, "Seated preset posture gating failed.");
            Check(!string.IsNullOrEmpty(sitGazeTarget), "Sit gaze rule target was not resolved.");
            Check(admotBones >= 30 && skirtMuted, $"Admot skirt protection failed: bones={admotBones}, muted={skirtMuted}");
            Check(seatedOverlayStarted && peakUpperWeight >= 0.95f && upperFadedOut,
                $"Seated UpperBody overlay failed: started={seatedOverlayStarted}, peakW={peakUpperWeight:F2}, fadedOut={upperFadedOut}");
            Check(hipsDrift < 0.025f && legLDrift < 0.025f && legRDrift < 0.025f,
                $"Seated UpperBody overlay moved lower body! hips={hipsDrift:F4}m, L={legLDrift:F4}m, R={legRDrift:F4}m");

            // ------------------------------------------------------------------
            // 6. 05_ui_polish_autofocus_slider.png — Autofocus Disables Manual Slider + Clean Capsule Sliders
            // ------------------------------------------------------------------
            session.Presets.SetLighting(LightingPreset.NightLightsOn);
            session.Presets.SetDepthOfField(true);
            session.globalManager.dofAutoFocusCharacter = false;
            ui.SelectTab(PrismUiTab.PhotoCam);
            ui.RefreshAllState();
            yield return null;
            bool manualEnabledWhenAfOff = ui.DofManualDistanceInteractable;

            session.globalManager.dofAutoFocusCharacter = true;
            session.globalManager.dofAperture = 3.2f;
            session.cameraController.SetMode(PrismCameraMode.Photo);
            session.cameraController.LookAt(
                new Vector3(1.22f, 1.16f, -0.52f),
                new Vector3(-0.02f, 0.80f, -1.88f),
                fov: 36f, roll: -3.5f);
            ui.RefreshAllState();
            for (int i = 0; i < 16; i++) yield return null;
            bool manualDisabledWhenAfOn = !ui.DofManualDistanceInteractable;
            Canvas.ForceUpdateCanvases();
            CaptureCompositeWithUi(cam, ui.RootCanvas, Path.Combine(outDir, "05_ui_polish_autofocus_slider.png"), 1920, 1080);

            metrics["uiPolish"] = new
            {
                manualEnabledWhenAfOff,
                manualDisabledWhenAfOn,
                motionScrollPreferredHeight = ui.MotionScrollPreferredHeight,
                idolStripNormalizedX = Math.Round(idolScrollX, 3)
            };
            Check(manualEnabledWhenAfOff && manualDisabledWhenAfOn,
                $"Autofocus manual distance interactable toggle failed: off={manualEnabledWhenAfOff}, onDisabled={manualDisabledWhenAfOn}");

            // ------------------------------------------------------------------
            // 7. 06_freeze_4k_shutter.png — Mid-Vivid Freeze + Clean View [H] 4K Capture
            //    + 06b_jump01_audit.png — Explicit audit of chara_initial_jump01 in cheerful_chat
            // ------------------------------------------------------------------
            session.Presets.SetLighting(LightingPreset.Day);
            session.Presets.SetDepthOfField(true);
            session.globalManager.dofAutoFocusCharacter = true;
            session.globalManager.dofAperture = 4.0f;
            session.ApplyAnchor(standAnchor, autoSwitchPose: true, snapCamera: false, teleport: true);
            // Use Expression 1 (eyeSmile=0.15 < 0.25) so auto-blink is active before freeze & resumes after unfreeze
            pose.ConfigureVivid(true, "cheerful_chat");
            pose.SetExpression(1);
            pose.SetGaze(PrismGazeMode.Camera);
            for (int i = 0; i < 16; i++) yield return null;

            // Play a lively vivid gesture, freeze mid-motion, hide UI [H], capture genuine 4K 3840x2160
            pose.TryPlayInteraction("chara_initial_peacer2_03", holdSeconds: 2.5f, continuous: false);
            float waitPeace = 0f;
            while (waitPeace < 3.0f && pose.InteractionPhase != "Loop")
            {
                waitPeace += Mathf.Min(Time.deltaTime, 1f / 24f);
                yield return null;
            }
            for (int i = 0; i < 10; i++) yield return null;

            bool blinkRunningBeforeFreeze = pose.AutoBlinkRunning;
            pose.SetFrozen(true);
            bool frozenMidAction = blinkRunningBeforeFreeze && pose.IsFrozen && !pose.AutoBlinkRunning;
            int frozenCharSlot = pose.ActiveCharacterSlot;
            Check(frozenCharSlot >= 0, $"AngelRingUpdater slot lost on freeze! slot={frozenCharSlot}");

            // Regression check: manual gaze sliders must keep working while frozen
            Vector4 uvBeforeGaze = pose.IrisMaterials.Count > 0 ? pose.IrisMaterials[0].GetVector("_IrisUV") : Vector4.zero;
            pose.SetGaze(PrismGazeMode.Manual, 10f, -4f);
            yield return null;
            Vector4 uvAfterManualGaze = pose.IrisMaterials.Count > 0 ? pose.IrisMaterials[0].GetVector("_IrisUV") : Vector4.zero;
            bool frozenManualGazeWorked = Vector4.Distance(uvBeforeGaze, uvAfterManualGaze) > 0.01f;
            pose.SetGaze(PrismGazeMode.Camera);
            Check(frozenManualGazeWorked, "Manual gaze failed to update iris UV while frozen.");

            ui.SetCleanView(true);
            session.cameraController.LookAt(
                new Vector3(1.18f, 1.32f, 0.25f),
                new Vector3(-0.65f, 1.02f, -0.25f),
                fov: 34f, roll: 0f);
            for (int i = 0; i < 8; i++) yield return null;

            ui.SetShutterOption(PrismShutterOption.Landscape4K);
            string shot4k = ui.TriggerShutterCapture();
            bool selfShadowEnabledIn4k = Shader.IsKeywordEnabled("_PRISM_RECEIVE_SELF_SHADOW");
            Check(selfShadowEnabledIn4k, "PRISM self-shadow keyword was disabled during frozen 4K shutter capture!");
            Require(!string.IsNullOrEmpty(shot4k) && File.Exists(shot4k), "4K freeze shutter capture failed.");
            string shot4kDst = Path.Combine(outDir, "06_freeze_4k_shutter.png");
            WriteBytesSafe(shot4kDst, File.ReadAllBytes(shot4k));
            outputs.Add(shot4kDst);

            // Regression check: swapping dress while frozen must keep new cloth simulation frozen
            int prevDressId = 718002;
            var altDress = catalog.Ui.costumes.First(c => c.charaId == 18 && c.id != prevDressId);
            session.Wardrobe.SetDress(altDress.id);
            for (int i = 0; i < 4; i++) yield return null;
            bool frozenSwapKeptClothFrozen = session.Actor.PoseAndFace.IsFrozen && !session.Actor.Cloth.enableSimulation;
            Check(frozenSwapKeptClothFrozen, "Swapping dress while frozen left new cloth simulation enabled.");
            session.Wardrobe.SetDress(prevDressId);
            for (int i = 0; i < 3; i++) yield return null;
            pose = session.Actor.PoseAndFace;

            var tex4k = new Texture2D(2, 2, TextureFormat.RGBA32, false);
            try
            {
                Require(ImageConversion.LoadImage(tex4k, File.ReadAllBytes(shot4kDst)), "Failed to decode 4K PNG.");
                Check(tex4k.width == 3840 && tex4k.height == 2160,
                    $"Expected 3840x2160, got {tex4k.width}x{tex4k.height}.");
                metrics["freeze4k"] = new
                {
                    frozenMidAction,
                    frozenCharSlot,
                    selfShadowEnabledIn4k,
                    frozenManualGazeWorked,
                    frozenSwapKeptClothFrozen,
                    width = tex4k.width,
                    height = tex4k.height,
                    file = shot4kDst
                };
            }
            finally { DestroyRuntimeObject(tex4k); }

            // Unfreeze and verify smooth resumption
            pose.SetFrozen(false);
            for (int i = 0; i < 6; i++) yield return null;
            bool resumedFromFreeze = !pose.IsFrozen && pose.AutoBlinkRunning;
            Check(frozenMidAction && resumedFromFreeze,
                $"Freeze/resume decoupling failed: frozen={frozenMidAction}, resumed={resumedFromFreeze}");

            // Explicit chara_initial_jump01 audit (Fuyuko in skirt 718002, full-body view across full In+Loop to capture true jump peak)
            pose.StopInteraction();
            float stopPeace = 0f;
            while (pose.IsInteracting && stopPeace < 5f)
            {
                stopPeace += Mathf.Min(Time.deltaTime, 1f / 24f);
                yield return null;
            }
            for (int i = 0; i < 12; i++) yield return null;
            pose.SetExpression(1);
            var hipsJumpTf = session.Actor.Dress.GetComponent<Animator>().GetBoneTransform(HumanBodyBones.Hips);
            float baseHipsY = hipsJumpTf.position.y;
            float maxJumpLift = -1f;
            pose.TryPlayInteraction("chara_initial_jump01", holdSeconds: 2.0f, continuous: false);
            session.cameraController.LookAt(
                new Vector3(1.50f, 1.12f, 0.35f),
                new Vector3(-0.65f, 0.85f, -0.25f),
                fov: 40f, roll: 0f);

            float jumpElapsed = 0f;
            Texture2D peakJumpTex = null;
            while (jumpElapsed < 4.5f && (pose.IsInteracting || jumpElapsed < 1.5f))
            {
                float lift = hipsJumpTf.position.y - baseHipsY;
                if (lift > maxJumpLift)
                {
                    maxJumpLift = lift;
                    if (peakJumpTex) DestroyRuntimeObject(peakJumpTex);
                    peakJumpTex = RenderSceneToTexture(cam, 1280, 720);
                }
                jumpElapsed += Mathf.Min(Time.deltaTime, 1f / 24f);
                yield return null;
            }
            string jumpAuditPath = Path.Combine(outDir, "06b_jump01_audit.png");
            if (peakJumpTex != null)
            {
                WriteBytesSafe(jumpAuditPath, peakJumpTex.EncodeToPNG());
                outputs.Add(jumpAuditPath);
                DestroyRuntimeObject(peakJumpTex);
            }
            metrics["jump01Audit"] = new
            {
                family = "chara_initial_jump01",
                baseHipsY = Math.Round(baseHipsY, 4),
                maxHipsLiftMeters = Math.Round(maxJumpLift, 4),
                auditImage = jumpAuditPath
            };

            CheckPinkMaterials(session.Actor, "final-check");
        }

        Texture2D RenderSceneToTexture(Camera sceneCam, int width, int height)
        {
            var desc = new RenderTextureDescriptor(width, height, GraphicsFormat.R8G8B8A8_UNorm, GraphicsFormat.D32_SFloat_S8_UInt)
            {
                msaaSamples = 4
            };
            var rt = new RenderTexture(desc);
            var resolved = new RenderTexture(width, height, 0, GraphicsFormat.R8G8B8A8_UNorm);
            var tex = new Texture2D(width, height, TextureFormat.RGBA32, false);
            var prevTarget = sceneCam.targetTexture;
            var prevActive = RenderTexture.active;
            var prevRect = sceneCam.rect;
            try
            {
                rt.Create();
                resolved.Create();
                sceneCam.targetTexture = rt;
                sceneCam.rect = new Rect(0f, 0f, 1f, 1f);
                sceneCam.Render();
                rt.ResolveAntiAliasedSurface(resolved);
                RenderTexture.active = resolved;
                tex.ReadPixels(new Rect(0, 0, width, height), 0, 0, false);
                tex.Apply(false);
                return tex;
            }
            finally
            {
                sceneCam.targetTexture = prevTarget;
                sceneCam.rect = prevRect;
                RenderTexture.active = prevActive;
                rt.Release();
                resolved.Release();
                DestroyRuntimeObject(rt);
                DestroyRuntimeObject(resolved);
            }
        }

        void SaveThreePanelHorizontal(Texture2D left, Texture2D mid, Texture2D right, string savePath)
        {
            int w = left.width;
            int h = left.height;
            const int sep = 4;
            var board = new Texture2D(w * 3 + sep * 2, h, TextureFormat.RGBA32, false);
            try
            {
                var white = new Color32(255, 255, 255, 255);
                var fill = Enumerable.Repeat(white, board.width * board.height).ToArray();
                board.SetPixels32(fill);
                board.SetPixels32(0, 0, w, h, left.GetPixels32());
                board.SetPixels32(w + sep, 0, w, h, mid.GetPixels32());
                board.SetPixels32((w + sep) * 2, 0, w, h, right.GetPixels32());
                board.Apply(false);
                WriteBytesSafe(savePath, board.EncodeToPNG());
            }
            finally
            {
                DestroyRuntimeObject(board);
            }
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

            var uiCamGo = new GameObject("G35_TempUiCaptureCam");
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

        void CheckPinkMaterials(PrismRuntimeActor actor, string step)
        {
            int pink = actor.Root.GetComponentsInChildren<Renderer>(false)
                .Where(r => r.enabled).SelectMany(r => r.sharedMaterials)
                .Count(m => !m || !m.shader || !m.shader.isSupported || m.shader.name == "Hidden/InternalErrorShader");
            Check(pink == 0, $"{step} produced {pink} pink/invalid materials.");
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
            catch
            {
                File.Copy(tmp, path, true);
            }
            finally
            {
                if (File.Exists(tmp)) File.Delete(tmp);
            }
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
