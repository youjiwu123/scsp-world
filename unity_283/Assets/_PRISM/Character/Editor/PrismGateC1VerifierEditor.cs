using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using Newtonsoft.Json;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Playables;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Prism283.Editor
{
    public static class PrismGateC1VerifierEditor
    {
        static readonly string CaptureDir = Path.GetFullPath(Path.Combine(Application.dataPath, "..", "_gate_c1_captures"));
        static readonly MethodInfo LateUpdateMethod =
            typeof(PrismExpressionAndMouthDriver).GetMethod("LateUpdate", BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public);

        [MenuItem("PRISM/Run Gate C1 Full Capture & Verification")]
        public static void RunGateC1Interactive()
        {
            RunGateC1Internal(reassemble: true);
            Debug.Log("[PRISM Gate C1] Capture & diagnostics complete -> " + CaptureDir);
        }

        // Entry point for headless/batchmode execution (without -nographics so GPU can render).
        public static void BatchRunGateC1()
        {
            RunGateC1Internal(reassemble: true);
            Debug.Log("[PRISM Gate C1] Batch capture & diagnostics complete -> " + CaptureDir);
        }

        [MenuItem("PRISM/Capture 20-Angle Multi-Distance Reference Pack")]
        public static void BatchCaptureMultiAnglePack()
        {
            string outDir = @"D:\283_World\_review_packs\pass6_multi_angle_for_ingame";
            Directory.CreateDirectory(outDir);
            foreach (var old in Directory.GetFiles(outDir, "*.png")) File.Delete(old);
            string scenePath = "Assets/_PRISM/Fuyuko18AKZN_Office0010.unity";
            if (File.Exists(Path.Combine(Application.dataPath, "..", scenePath)))
                EditorSceneManager.OpenScene(scenePath, OpenSceneMode.Single);
            else
                PrismCharacterAssemblerEditor.Benchmark();

            var globals = UnityEngine.Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            var driver = UnityEngine.Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            var cam = Camera.main ?? UnityEngine.Object.FindFirstObjectByType<Camera>();
            if (!globals || !driver || !cam)
                throw new InvalidOperationException("Scene missing GlobalManager, Driver, or Camera.");

            globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
            driver.SetHairVariant(false);
            driver.SetLimitedMakeup(false);
            driver.SetExpression(null, closedMouth: true);
            driver.SetVowels(0, 0, 0, 0, 0);
            driver.SetWink(0, 0);
            PumpDriver(driver, 20);

            var character = driver.gameObject;
            Bounds charBounds = ComputeBounds(character);
            float cx = character.transform.position.x, cz = character.transform.position.z;
            float crownY = charBounds.max.y;   // ~1.55m
            float feetY = Mathf.Max(charBounds.min.y, 0f); // ~0.00m
            Vector3 fwd = character.transform.forward;
            Vector3 right = character.transform.right;
            Vector3 up = Vector3.up;

            Vector3 origPos = cam.transform.position;
            Quaternion origRot = cam.transform.rotation;
            float origFov = cam.fieldOfView;

            // Automatically computes camera distance so [yMin, yMax] ALWAYS fits inside frame with zero cropped heads.
            void ShootFramed(string name, float yMin, float yMax, float yawDeg, float pitchDeg, float fov, float extraDistScale = 1.0f)
            {
                float targetY = 0.5f * (yMin + yMax);
                float halfH = 0.5f * (yMax - yMin);
                float tanHalf = Mathf.Tan(fov * 0.5f * Mathf.Deg2Rad);
                float pitchMargin = 1.0f + 0.35f * Mathf.Abs(Mathf.Sin(pitchDeg * Mathf.Deg2Rad));
                float dist = (halfH / tanHalf) * pitchMargin * extraDistScale;
                Vector3 target = new Vector3(cx, targetY, cz);
                Quaternion rot = Quaternion.AngleAxis(yawDeg, up) * Quaternion.AngleAxis(-pitchDeg, right);
                Vector3 dir = (rot * fwd).normalized;
                AimCamera(cam, target + dir * dist, target, fov);
                PumpDriver(driver, 3);
                CaptureToDir(cam, 1920, 1080, outDir, name);
            }

            try
            {
                // Row 1: Whole-head + shoulders closeups (crownY + 0.08m headroom guaranteed!)
                float hMin = crownY - 0.38f, hMax = crownY + 0.08f;
                ShootFramed("B01_head_front_0deg.png",      hMin, hMax,    0f,   3f, 34f);
                ShootFramed("B02_head_front_top25.png",     hMin, hMax,    0f,  25f, 34f);
                ShootFramed("B03_head_front_top50.png",     hMin, hMax,    0f,  50f, 36f);
                ShootFramed("B04_head_front_low12.png",     hMin, hMax,    0f, -12f, 34f);
                ShootFramed("B05_head_left35_closeup.png",  hMin, hMax,  -35f,   5f, 34f);

                // Row 2: Upper-body 360 orbit (skirt/thigh to crownY + 0.11m headroom!)
                float uMin = crownY - 0.88f, uMax = crownY + 0.11f;
                ShootFramed("B06_upper_front_0deg.png",      uMin, uMax,    0f,   5f, 38f);
                ShootFramed("B07_upper_left45.png",          uMin, uMax,  -45f,   6f, 38f);
                ShootFramed("B08_upper_right45.png",         uMin, uMax,   45f,   6f, 38f);
                ShootFramed("B09_upper_left90_profile.png",  uMin, uMax,  -90f,   5f, 38f);
                ShootFramed("B10_upper_right90_profile.png", uMin, uMax,   90f,   5f, 38f);

                // Row 3: Rear + high-angle upper-body (crownY + 0.11m headroom!)
                ShootFramed("B11_upper_back_left135.png",    uMin, uMax, -135f,   6f, 38f);
                ShootFramed("B12_upper_back_right135.png",   uMin, uMax,  135f,   6f, 38f);
                ShootFramed("B13_upper_back_180.png",        uMin, uMax,  180f,   6f, 38f);
                ShootFramed("B14_upper_front_top35.png",     uMin, uMax,    0f,  35f, 38f);
                ShootFramed("B15_upper_left45_top35.png",    uMin, uMax,  -45f,  35f, 38f);

                // Row 4: Full-body 360 + far wide (boots + PlaneDropShadow to crownY + 0.14m headroom!)
                float fMin = feetY - 0.12f, fMax = crownY + 0.14f;
                ShootFramed("B16_full_front_0deg.png",       fMin, fMax,    0f,   4f, 36f);
                ShootFramed("B17_full_left45.png",           fMin, fMax,  -45f,   6f, 36f);
                ShootFramed("B18_full_right45.png",          fMin, fMax,   26f,   6f, 44f);
                ShootFramed("B19_full_back_180.png",         fMin, fMax,  180f,   5f, 36f);
                ShootFramed("B20_far_front_wide.png",        fMin, fMax,    0f,   5f, 40f, extraDistScale: 1.45f);
            }
            finally
            {
                cam.transform.SetPositionAndRotation(origPos, origRot);
                cam.fieldOfView = origFov;
            }
            Debug.Log("[PRISM Multi-Angle] 20-angle full-headroom pack complete -> " + outDir);
        }

        [MenuItem("PRISM/Capture Pose SelfShadow Test (Official Tokonatsu B)")]
        public static void BatchCapturePoseShadowTest()
        {
            string outDir = @"D:\283_World\_review_packs\pass6_pose_shadow_test";
            Directory.CreateDirectory(outDir);
            string scenePath = "Assets/_PRISM/Fuyuko18AKZN_Office0010.unity";
            if (File.Exists(Path.Combine(Application.dataPath, "..", scenePath)))
                EditorSceneManager.OpenScene(scenePath, OpenSceneMode.Single);
            else
                PrismCharacterAssemblerEditor.Benchmark();

            var globals = UnityEngine.Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            var driver = UnityEngine.Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            var cam = Camera.main ?? UnityEngine.Object.FindFirstObjectByType<Camera>();
            if (!globals || !driver || !cam)
                throw new InvalidOperationException("Scene missing GlobalManager, Driver, or Camera.");

            var character = driver.gameObject;
            var dressRoot = character.transform.Find("m_dress_2163_18akzn_00")?.gameObject ?? character;
            var animator = dressRoot.GetComponent<Animator>() ?? dressRoot.AddComponent<Animator>();

            // Build canonical 55-bone Humanoid Avatar on the T-pose dress skeleton so official PRISM Humanoid clips play natively!
            Avatar avatar = BuildPrismHumanoidAvatar(dressRoot);
            if (!avatar || !avatar.isValid || !avatar.isHuman)
                throw new InvalidOperationException("Failed to build valid Humanoid Avatar for PRISM dress.");
            animator.avatar = avatar;
            animator.applyRootMotion = false;

            // Load official PRISM Tokonatsu-B loop pose clip (m2xiwvi/motp_00_00105_lp.anim) directly from SCSP cache bundle!
            // SCSP bundles carry a 4-byte prefix before the native Unity 6000.1.16f1 "UnityFS\0" header.
            const string bundlePath = @"D:\SCSPDownloader\SCSPDownloader\.scsp-cache\ZAT4RZW5UH7VQUP5QTR52NBXZE";
            byte[] headerBuf = new byte[64];
            using (var fs = File.OpenRead(bundlePath)) fs.Read(headerBuf, 0, headerBuf.Length);
            int fsOffset = System.Text.Encoding.ASCII.GetString(headerBuf).IndexOf("UnityFS\0", StringComparison.Ordinal);
            if (fsOffset < 0) throw new InvalidDataException("Missing UnityFS header: " + bundlePath);
            AssetBundle bundle = AssetBundle.LoadFromFile(bundlePath, 0u, (ulong)fsOffset);
            if (!bundle) throw new FileNotFoundException("Official Tokonatsu-B bundle failed to load: " + bundlePath);
            PlayableGraph graph = default;
            try
            {
                var clips = bundle.LoadAllAssets<AnimationClip>();
                if (clips == null || clips.Length == 0)
                    throw new InvalidOperationException("No AnimationClip inside Tokonatsu-B bundle.");
                var clip = clips[0];
                Debug.Log($"[PRISM Pose] Loaded official clip '{clip.name}' (len={clip.length:F2}s, human={clip.isHumanMotion})");

                graph = PlayableGraph.Create("PRISM_PoseSample");
                var output = AnimationPlayableOutput.Create(graph, "Anim", animator);
                var clipPlayable = AnimationClipPlayable.Create(graph, clip);
                clipPlayable.SetApplyFootIK(true);
                output.SetSourcePlayable(clipPlayable);
                graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                clipPlayable.SetTime(0.0);
                graph.Evaluate(0f);

                // Sync ParentConstraint-linked head/hair/accessory transforms in EditMode!
                SyncConstraintsAndSkin(character);

                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
                driver.SetExpression(null, closedMouth: true);
                driver.SetVowels(0, 0, 0, 0, 0);
                PumpDriver(driver, 10);

                Vector3 fwd = character.transform.forward;
                Vector3 right = character.transform.right;
                Vector3 up = Vector3.up;
                Vector3 headPos = driver.head ? driver.head.position + up * 0.08f : character.transform.position + up * 1.40f;
                // Match the user's in-game Tokonatsu-B camera angle (slightly high front, upper body to thighs, full headroom!)
                Vector3 target = new Vector3(character.transform.position.x, headPos.y - 0.24f, character.transform.position.z);
                Vector3 camDir = (Quaternion.AngleAxis(-4f, up) * Quaternion.AngleAxis(-10f, right) * fwd).normalized;
                AimCamera(cam, target + camDir * 1.48f, target, 40f);

                // Shot 1: selfShadows = false
                globals.selfShadows = false;
                PumpDriver(driver, 3);
                CaptureToDir(cam, 1920, 1080, outDir, "OFFICIAL_POSE_01_selfShadow_OFF.png");

                // Shot 2: selfShadows = true (PRISM dedicated character self-shadow map!)
                globals.selfShadows = true;
                globals.shadowFilter = 2;
                globals.receiverNormalBias = 0.015f;
                globals.receiverDepthBias = 0.015f;
                PumpDriver(driver, 3);
                CaptureToDir(cam, 1920, 1080, outDir, "OFFICIAL_POSE_02_selfShadow_ON.png");

                // Shot 3: Closeup on head/neck/chest/arms with selfShadows = true
                Vector3 closeTarget = new Vector3(headPos.x, headPos.y - 0.08f, headPos.z);
                AimCamera(cam, closeTarget + camDir * 0.88f, closeTarget, 36f);
                PumpDriver(driver, 3);
                CaptureToDir(cam, 1920, 1080, outDir, "OFFICIAL_POSE_03_closeup_selfShadow_ON.png");

                Debug.Log("[PRISM Pose] Official Tokonatsu-B self-shadow test complete -> " + outDir);
            }
            finally
            {
                if (graph.IsValid()) graph.Destroy();
                bundle.Unload(true);
                if (avatar) UnityEngine.Object.DestroyImmediate(avatar);
            }
        }

        [MenuItem("PRISM/Capture 19-Shot Matched SpinningMomo Pack (2:3 Portrait)")]
        public static void BatchCaptureSpinningMomoMatchedPack()
        {
            string outDir = Environment.GetEnvironmentVariable("PRISM_CAPTURE_DIR") ?? @"D:\283_World\_review_packs\pass7_matched_spinning_momo\ours_raw";
            Directory.CreateDirectory(outDir);

            // Reassemble once so selfShadows=true and centered PlaneDropShadow are baked cleanly into the benchmark scene.
            PrismCharacterAssemblerEditor.Benchmark();

            var globals = UnityEngine.Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            var driver = UnityEngine.Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            var cam = Camera.main ?? UnityEngine.Object.FindFirstObjectByType<Camera>();
            if (!globals || !driver || !cam)
                throw new InvalidOperationException("Scene missing GlobalManager, Driver, or Camera.");

            globals.selfShadows = false;
            globals.shadowFilter = 2;
            globals.receiverNormalBias = 0.025f;
            globals.receiverDepthBias = 0.020f;
            globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);

            var character = driver.gameObject;
            var dressRoot = character.transform.Find("m_dress_2163_18akzn_00")?.gameObject ?? character;
            var animator = dressRoot.GetComponent<Animator>() ?? dressRoot.AddComponent<Animator>();
            Avatar avatar = BuildPrismHumanoidAvatar(dressRoot);
            if (!avatar || !avatar.isValid || !avatar.isHuman)
                throw new InvalidOperationException("Failed to build valid Humanoid Avatar.");
            animator.avatar = avatar;
            animator.applyRootMotion = false;

            const string cacheDir = @"D:\SCSPDownloader\SCSPDownloader\.scsp-cache";
            var loadedBundles = new List<AssetBundle>();
            PlayableGraph activeGraph = default;

            void ApplyOfficialPose(string bundleHash, float sampleTime = 0.0f)
            {
                if (activeGraph.IsValid()) activeGraph.Destroy();
                string bp = Path.Combine(cacheDir, bundleHash);
                byte[] hdr = new byte[64];
                using (var fs = File.OpenRead(bp)) fs.Read(hdr, 0, hdr.Length);
                int off = System.Text.Encoding.ASCII.GetString(hdr).IndexOf("UnityFS\0", StringComparison.Ordinal);
                if (off < 0) throw new InvalidDataException("Missing UnityFS header: " + bp);
                var b = AssetBundle.LoadFromFile(bp, 0u, (ulong)off);
                if (!b) throw new IOException("Failed to load bundle: " + bp);
                loadedBundles.Add(b);
                var clip = b.LoadAllAssets<AnimationClip>().First();
                activeGraph = PlayableGraph.Create("PRISM_MomoMatch");
                var output = AnimationPlayableOutput.Create(activeGraph, "Anim", animator);
                var playable = AnimationClipPlayable.Create(activeGraph, clip);
                playable.SetApplyFootIK(true);
                output.SetSourcePlayable(playable);
                activeGraph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                playable.SetTime(sampleTime);
                activeGraph.Evaluate(0f);
                SyncConstraintsAndSkin(character);
                PumpDriver(driver, 6);
            }

            Quaternion bindRotation = character.transform.rotation;
            Vector3 fwd = character.transform.forward;
            Vector3 right = character.transform.right;
            Vector3 up = Vector3.up;

            // Shoot in native 2:3 vertical portrait (1440x2160) matching SpinningMomo's exact aspect ratio!
            void Shoot23(string file, float yMin, float yMax, float yawDeg, float pitchDeg, float fov, float distScale = 1.0f)
            {
                float cx = character.transform.position.x, cz = character.transform.position.z;
                float targetY = 0.5f * (yMin + yMax);
                float halfH = 0.5f * (yMax - yMin);
                float tanHalf = Mathf.Tan(fov * 0.5f * Mathf.Deg2Rad);
                float pitchMargin = 1.0f + 0.25f * Mathf.Abs(Mathf.Sin(pitchDeg * Mathf.Deg2Rad));
                float dist = (halfH / tanHalf) * pitchMargin * distScale;
                Vector3 target = new Vector3(cx, targetY, cz);
                // The room stays fixed throughout each official turntable series.
                character.transform.rotation = Quaternion.AngleAxis(-yawDeg, up) * bindRotation;
                SyncConstraintsAndSkin(character);
                Quaternion rot = Quaternion.AngleAxis(-pitchDeg, right);
                Vector3 dir = (rot * fwd).normalized;
                AimCamera(cam, target + dir * dist, target, fov);
                PumpDriver(driver, 3);
                try { CaptureToDir(cam, 1440, 2160, outDir, file); }
                finally { character.transform.rotation = bindRotation; SyncConstraintsAndSkin(character); }
            }

            try
            {
                // === 1. 常夏B (PoseId 104: I5ZHO6JUAX2HVEOD36CCAE4JBM) — Matches G01..G21 ===
                ApplyOfficialPose("I5ZHO6JUAX2HVEOD36CCAE4JBM", 0.0f);
                driver.SetExpression(null, closedMouth: true);
                driver.SetVowels(0, 0, 0, 0, 0);
                driver.SetWink(0, 0);
                PumpDriver(driver, 15);

                // G01..G06: Full-body 360° turntable
                Shoot23("M01_G01_tokonatsuB_full_front.png", -0.04f, 2.04f, 15f, 21f, 48f);
                Shoot23("M02_G02_tokonatsuB_full_backL.png", -0.04f, 2.04f, -155f, 21f, 48f);
                Shoot23("M03_G03_tokonatsuB_full_back180.png", -0.04f, 2.04f, 180f, 21f, 48f);
                Shoot23("M04_G04_tokonatsuB_full_backR.png", -0.04f, 2.04f, 148f, 21f, 48f);
                Shoot23("M05_G05_tokonatsuB_full_sideR.png", -0.04f, 2.04f, 112f, 21f, 48f);
                Shoot23("M06_G06_tokonatsuB_full_frontR.png", -0.04f, 2.04f, 55f, 21f, 48f);

                // G08..G12: Mid/upper-body 360° (match official G08 ~15 deg high camera pitch!)
                Shoot23("M07_G08_tokonatsuB_upper_front.png", 0.42f, 1.68f, 29f, 23f, 45f);
                Shoot23("M08_G09_tokonatsuB_upper_frontL.png", 0.42f, 1.68f, 0f, 23f, 45f);
                Shoot23("M09_G10_tokonatsuB_upper_sideL.png", 0.42f, 1.68f, -56f, 23f, 45f);
                Shoot23("M10_G12_tokonatsuB_upper_backL.png", 0.42f, 1.68f, -132f, 23f, 45f);

                // G14..G15: Far-distance full-body
                // G14 crown/sole at y=122/247 on a 450px-tall reference. Solve the
                // framing height and distance from those marks using the M11 projection.
                Shoot23("M11_G14_tokonatsuB_far_front.png", -2.48f, 3.02f, 0f, 10f, 68f);
                Shoot23("M12_G15_tokonatsuB_far_back.png", -2.48f, 3.02f, 135f, 10f, 68f);

                // G18, G20, G21: Expressions in 常夏B closeup (eye_close and eye_smile are mutually exclusive full-close shapes!)
                driver.SetExpression(null, closedMouth: false);
                driver.SetVowels(0.65f, 0, 0, 0, 0);
                driver.SetWink(0, 0);
                PumpDriver(driver, 25);
                Shoot23("M13_G18_tokonatsuB_expr_openSmile.png", 0.54f, 1.78f, 0f, 18f, 44f);

                // G20: 闭上眼睛 — pure eye_L_close=1.0, eye_R_close=1.0 (zero eye_smile!)
                driver.SetExpression(new Dictionary<string, float> { { "eye_L_close", 1.0f }, { "eye_R_close", 1.0f } }, closedMouth: true);
                driver.SetVowels(0, 0, 0, 0, 0);
                driver.SetWink(0, 0);
                PumpDriver(driver, 25);
                Shoot23("M14_G20_tokonatsuB_expr_wink.png", 0.54f, 1.78f, 0f, 18f, 44f);

                // G21: 试着笑起来 — pure eye_L_smile=1.0, eye_R_smile=1.0 (zero eye_close!) + open smile mouth
                driver.SetExpression(new Dictionary<string, float> { { "eye_L_smile", 1.0f }, { "eye_R_smile", 1.0f } }, closedMouth: false);
                driver.SetVowels(0.75f, 0, 0, 0, 0);
                driver.SetWink(0, 0);
                PumpDriver(driver, 25);
                Shoot23("M15_G21_tokonatsuB_expr_happyLaugh.png", 0.54f, 1.78f, 0f, 18f, 44f);

                // Reset neutral expression for remaining official poses
                driver.SetExpression(null, closedMouth: true);
                driver.SetVowels(0, 0, 0, 0, 0);
                driver.SetWink(0, 0);
                PumpDriver(driver, 20);

                // === 2. 眺望远方 (PoseId 5: 5PN5M6LC2ESV2ZG5Z7RBOJP3S4) — Matches G22 ===
                ApplyOfficialPose("5PN5M6LC2ESV2ZG5Z7RBOJP3S4", 0.0f);
                Shoot23("M16_G22_pose_lookFar.png", 0.54f, 1.78f, 0f, 18f, 44f);

                // === 3. 像模特一样 (PoseId 1: A2YVGD2C5UD6OSO7FZYJDTQTF4) — Matches G23 ===
                ApplyOfficialPose("A2YVGD2C5UD6OSO7FZYJDTQTF4", 0.0f);
                Shoot23("M17_G23_pose_model.png", 0.54f, 1.78f, 0f, 18f, 44f);

                // === 4. 比心 (PoseId 7: 6LFDBZ4U24ZYOAYCKH3Y6U5AIQ) — Matches G24 ===
                ApplyOfficialPose("6LFDBZ4U24ZYOAYCKH3Y6U5AIQ", 0.0f);
                Shoot23("M18_G24_pose_heart.png", 0.54f, 1.78f, 0f, 18f, 44f);

                // === 5. 晩夏C (PoseId 108: HUKC3W7V3Z3YTUSEU5MG24PHLE) — Matches G25 ===
                ApplyOfficialPose("HUKC3W7V3Z3YTUSEU5MG24PHLE", 0.0f);
                Shoot23("M19_G25_pose_lateSummerC.png", 0.52f, 1.76f, 0f, 20f, 44f);

                Debug.Log("[PRISM MomoMatch] 19-shot 2:3 portrait matched pack complete -> " + outDir);
            }
            finally
            {
                if (activeGraph.IsValid()) activeGraph.Destroy();
                foreach (var b in loadedBundles) if (b) b.Unload(true);
                if (avatar) UnityEngine.Object.DestroyImmediate(avatar);
            }
        }

        static Avatar BuildPrismHumanoidAvatar(GameObject root)
        {
            var map = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
            {
                {"Hips","Hips"}, {"Spine","Spine"}, {"Chest","Spine1"}, {"UpperChest","Spine2"},
                {"Neck","Neck"}, {"Head","Head"},
                {"LeftShoulder","LeftShoulder"}, {"LeftUpperArm","LeftArm"}, {"LeftLowerArm","LeftForeArm"}, {"LeftHand","LeftHand"},
                {"RightShoulder","RightShoulder"}, {"RightUpperArm","RightArm"}, {"RightLowerArm","RightForeArm"}, {"RightHand","RightHand"},
                {"LeftUpperLeg","LeftUpLeg"}, {"LeftLowerLeg","LeftLeg"}, {"LeftFoot","LeftFoot"}, {"LeftToes","LeftToe"},
                {"RightUpperLeg","RightUpLeg"}, {"RightLowerLeg","RightLeg"}, {"RightFoot","RightFoot"}, {"RightToes","RightToe"},
                {"Left Thumb Proximal","LeftHandThumb1"}, {"Left Thumb Intermediate","LeftHandThumb2"}, {"Left Thumb Distal","LeftHandThumb3"},
                {"Left Index Proximal","LeftHandIndex1"}, {"Left Index Intermediate","LeftHandIndex2"}, {"Left Index Distal","LeftHandIndex3"},
                {"Left Middle Proximal","LeftHandMiddle1"}, {"Left Middle Intermediate","LeftHandMiddle2"}, {"Left Middle Distal","LeftHandMiddle3"},
                {"Left Ring Proximal","LeftHandRing1"}, {"Left Ring Intermediate","LeftHandRing2"}, {"Left Ring Distal","LeftHandRing3"},
                {"Left Little Proximal","LeftHandPinky1"}, {"Left Little Intermediate","LeftHandPinky2"}, {"Left Little Distal","LeftHandPinky3"},
                {"Right Thumb Proximal","RightHandThumb1"}, {"Right Thumb Intermediate","RightHandThumb2"}, {"Right Thumb Distal","RightHandThumb3"},
                {"Right Index Proximal","RightHandIndex1"}, {"Right Index Intermediate","RightHandIndex2"}, {"Right Index Distal","RightHandIndex3"},
                {"Right Middle Proximal","RightHandMiddle1"}, {"Right Middle Intermediate","RightHandMiddle2"}, {"Right Middle Distal","RightHandMiddle3"},
                {"Right Ring Proximal","RightHandRing1"}, {"Right Ring Intermediate","RightHandRing2"}, {"Right Ring Distal","RightHandRing3"},
                {"Right Little Proximal","RightHandPinky1"}, {"Right Little Intermediate","RightHandPinky2"}, {"Right Little Distal","RightHandPinky3"},
            };

            var transforms = root.GetComponentsInChildren<Transform>(true);
            var byName = new Dictionary<string, Transform>(StringComparer.OrdinalIgnoreCase);
            foreach (var t in transforms)
                if (!byName.ContainsKey(t.name)) byName[t.name] = t;

            var humanBones = new List<HumanBone>();
            foreach (var kv in map)
            {
                if (byName.TryGetValue(kv.Value, out var t))
                    humanBones.Add(new HumanBone { humanName = kv.Key, boneName = t.name, limit = new HumanLimit { useDefaultValues = true } });
            }

            var skeletonBones = new List<SkeletonBone>();
            foreach (var t in transforms)
                skeletonBones.Add(new SkeletonBone { name = t.name, position = t.localPosition, rotation = t.localRotation, scale = t.localScale });

            var desc = new HumanDescription
            {
                human = humanBones.ToArray(),
                skeleton = skeletonBones.ToArray(),
                upperArmTwist = 0.5f, lowerArmTwist = 0.5f, upperLegTwist = 0.5f, lowerLegTwist = 0.5f,
                armStretch = 0.05f, legStretch = 0.05f, feetSpacing = 0f, hasTranslationDoF = false
            };
            return AvatarBuilder.BuildHumanAvatar(root, desc);
        }

        static void SyncConstraintsAndSkin(GameObject character)
        {
            var driver = character.GetComponentInChildren<PrismExpressionAndMouthDriver>(true);
            if (driver) driver.ApplyTwistBones();
            foreach (var pc in character.GetComponentsInChildren<ParentConstraint>(true))
            {
                if (pc.sourceCount == 0) continue;
                var src = pc.GetSource(0).sourceTransform;
                if (!src) continue;
                var posOff = pc.GetTranslationOffset(0);
                var rotOff = Quaternion.Euler(pc.GetRotationOffset(0));
                pc.transform.position = src.TransformPoint(posOff);
                pc.transform.rotation = src.rotation * rotOff;
            }
            foreach (var smr in character.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                if (!smr.gameObject.activeInHierarchy) continue;
                smr.quality = SkinQuality.Bone4;
                smr.enabled = false;
                smr.enabled = true;
            }
        }

        static void RunGateC1Internal(bool reassemble)
        {
            Directory.CreateDirectory(CaptureDir);
            if (reassemble)
            {
                PrismCharacterAssemblerEditor.Benchmark();
            }

            var globals = UnityEngine.Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            var driver = UnityEngine.Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            var benchCam = Camera.main ?? UnityEngine.Object.FindFirstObjectByType<Camera>();
            if (!globals || !driver || !benchCam)
                throw new InvalidOperationException("Benchmark scene missing GlobalManager, Driver, or Camera.");

            var office = GameObject.Find("dioramabackground_0001_0101");
            var character = driver.gameObject;

            // Ensure components are awake & initialized in Edit Mode.
            PumpDriver(driver, 5);

            // Compute exact character & office world bounds.
            Bounds charBounds = ComputeBounds(character);
            Bounds officeBounds = office ? ComputeBounds(office) : default;
            var faceRenderer = character.GetComponentsInChildren<Renderer>(true)
                .FirstOrDefault(r => r.name.Equals("face_close", StringComparison.OrdinalIgnoreCase) || r.name.Equals("face", StringComparison.OrdinalIgnoreCase));
            Vector3 headPos = faceRenderer ? faceRenderer.bounds.center : (driver.head ? driver.head.position + Vector3.up * 0.08f : new Vector3(charBounds.center.x, charBounds.max.y - 0.14f, charBounds.center.z));
            Vector3 charFwd = character.transform.forward;
            Vector3 charRight = character.transform.right;

            // Save original camera state so benchmark scene stays canonical.
            Vector3 origCamPos = benchCam.transform.position;
            Quaternion origCamRot = benchCam.transform.rotation;
            float origFov = benchCam.fieldOfView;
            CameraClearFlags origClear = benchCam.clearFlags;
            Color origBg = benchCam.backgroundColor;

            try
            {
                // 01-03: Exact benchmark camera across Day / NightLightsOn / Evening.
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
                PumpDriver(driver, 3);
                Capture(benchCam, 2560, 1440, "01_bench_day.png");

                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.NightLightsOn);
                PumpDriver(driver, 3);
                Capture(benchCam, 2560, 1440, "02_bench_night_on.png");

                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Evening);
                PumpDriver(driver, 3);
                Capture(benchCam, 2560, 1440, "03_bench_evening.png");

                // Restore Day for all remaining shots.
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
                PumpDriver(driver, 3);

                // 04: Full-body front view (feet + PlaneDropShadow to crown).
                Vector3 bodyCenter = new Vector3(charBounds.center.x, charBounds.min.y + charBounds.size.y * 0.50f, charBounds.center.z);
                float bodyH = Mathf.Max(charBounds.size.y, 0.5f);
                AimCamera(benchCam, bodyCenter + charFwd * (bodyH * 1.95f) + Vector3.up * (bodyH * 0.03f), bodyCenter, 35f);
                PumpDriver(driver, 2);
                Capture(benchCam, 1920, 1080, "04_fullbody_front.png");

                // 05: Upper-body front 18AKZN (matches 0c71e5d2 — primary pixel audit frame).
                Vector3 upperTarget = headPos - Vector3.up * 0.16f;
                Vector3 upperCamPos = upperTarget + (charFwd * 0.985f + charRight * 0.17f).normalized * 0.95f + Vector3.up * 0.08f;
                AimCamera(benchCam, upperCamPos, upperTarget, 38f);
                PumpDriver(driver, 2);
                Capture(benchCam, 1920, 1080, "05_upper_front_18akzn.png");

                // 05b: Same upper-body frame with Office hidden & solid magenta clear color for exact foreground pixel masking.
                if (office) office.SetActive(false);
                benchCam.clearFlags = CameraClearFlags.SolidColor;
                benchCam.backgroundColor = new Color(1f, 0f, 1f, 1f);
                Capture(benchCam, 1920, 1080, "05b_upper_front_char_only.png");
                if (office) office.SetActive(true);
                benchCam.clearFlags = origClear;
                benchCam.backgroundColor = origBg;

                // 06: Side 3/4 view (matches c6800d1d — burgundy dress skirt + side hair).
                Vector3 sideTarget = headPos - Vector3.up * 0.28f;
                Vector3 sideDir = (charFwd * 0.45f - charRight * 0.89f).normalized;
                AimCamera(benchCam, sideTarget + sideDir * 1.45f + Vector3.up * 0.12f, sideTarget, 38f);
                PumpDriver(driver, 2);
                Capture(benchCam, 1920, 1080, "06_side_34_18akzn.png");

                // 07: Rear 3/4 view (matches 38595a0d — back charcoal-blue hair & dress back).
                Vector3 backTarget = headPos - Vector3.up * 0.26f;
                Vector3 backDir = (-charFwd * 0.78f + charRight * 0.62f).normalized;
                AimCamera(benchCam, backTarget + backDir * 1.45f + Vector3.up * 0.15f, backTarget, 38f);
                PumpDriver(driver, 2);
                Capture(benchCam, 1920, 1080, "07_back_hair_dress.png");

                // 08: High top-front angle (matches 31cc22e7 — AngelRing on crown & twin-tail roots).
                Vector3 crownTarget = headPos + Vector3.up * 0.04f;
                Vector3 topDir = (charFwd * 0.58f + Vector3.up * 0.81f).normalized;
                AimCamera(benchCam, crownTarget + topDir * 0.68f, crownTarget, 36f);
                PumpDriver(driver, 2);
                Capture(benchCam, 1920, 1080, "08_top_angelring.png");

                // 09: Close-up face neutral (matches 83283b13 — brow through bangs, FakeShadow, outline, eyes).
                Vector3 faceTarget = headPos + Vector3.up * 0.01f;
                Vector3 faceCamPos = faceTarget + (charFwd * 0.99f + charRight * 0.12f).normalized * 0.56f + Vector3.up * 0.03f;
                AimCamera(benchCam, faceCamPos, faceTarget, 32f);
                driver.SetExpression(null, closedMouth: true);
                driver.SetVowels(0, 0, 0, 0, 0);
                driver.SetWink(0, 0);
                PumpDriver(driver, 25);
                Capture(benchCam, 1920, 1080, "09_closeup_face_neutral.png");

                // 10: Close-up closed-mouth smile (also passes mouth_open=0.5 to prove driver clamps it to 0!).
                driver.SetExpression(new Dictionary<string, float>
                {
                    { "eye_L_smile", 0.35f },
                    { "eye_R_smile", 0.35f },
                    { "mouth_open", 0.50f }
                }, closedMouth: true);
                driver.SetVowels(0, 0, 0, 0, 0);
                PumpDriver(driver, 25);
                Capture(benchCam, 1920, 1080, "10_closeup_smile_closed.png");

                // 11: Close-up open mouth Vowel A (0.85) — soft pink cavity [246,187,181] & Stencil 32.
                driver.SetExpression(null, closedMouth: false);
                driver.SetVowels(0.85f, 0, 0, 0, 0);
                PumpDriver(driver, 30);
                Capture(benchCam, 1920, 1080, "11_closeup_mouth_A.png");

                // 12: Close-up Vowel I (0.85) — teeth visibility & clean mouthline.
                driver.SetVowels(0, 0.85f, 0, 0, 0);
                PumpDriver(driver, 30);
                Capture(benchCam, 1920, 1080, "12_closeup_mouth_I.png");

                // 13: Close-up Vowel O (0.85).
                driver.SetVowels(0, 0, 0, 0, 0.85f);
                PumpDriver(driver, 30);
                Capture(benchCam, 1920, 1080, "13_closeup_mouth_O.png");

                // 14: Close-up independent Left Wink (matches 25bec9af).
                driver.SetExpression(null, closedMouth: true);
                driver.SetVowels(0, 0, 0, 0, 0);
                driver.SetWink(1f, 0f);
                PumpDriver(driver, 30);
                Capture(benchCam, 1920, 1080, "14_closeup_wink_L.png");

                // 15: Alternate wolf-ear hair (m_hair_18_022_42162) + limited red-lip makeup (18_face_2162_col).
                driver.SetWink(0f, 0f);
                driver.SetHairVariant(true);
                driver.SetLimitedMakeup(true);
                PumpDriver(driver, 10);
                AimCamera(benchCam, upperCamPos, upperTarget + Vector3.up * 0.08f, 38f);
                Capture(benchCam, 1920, 1080, "15_variant_wolfhair_makeup.png");

                // Restore neutral state & canonical camera.
                driver.SetHairVariant(false);
                driver.SetLimitedMakeup(false);
                driver.SetExpression(null, closedMouth: true);
                driver.SetVowels(0, 0, 0, 0, 0);
                driver.SetWink(0, 0);
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
                PumpDriver(driver, 25);

                // Write comprehensive JSON diagnostics.
                WriteDiagnostics(globals, driver, benchCam, office, character, charBounds, officeBounds, headPos, origCamPos, origCamRot);
            }
            finally
            {
                if (office) office.SetActive(true);
                benchCam.transform.SetPositionAndRotation(origCamPos, origCamRot);
                benchCam.fieldOfView = origFov;
                benchCam.clearFlags = origClear;
                benchCam.backgroundColor = origBg;
            }
        }

        static void PumpDriver(PrismExpressionAndMouthDriver driver, int steps)
        {
            for (int i = 0; i < steps; i++)
                LateUpdateMethod?.Invoke(driver, null);
        }

        static void AimCamera(Camera cam, Vector3 pos, Vector3 target, float fov)
        {
            cam.transform.position = pos;
            cam.transform.LookAt(target, Vector3.up);
            cam.fieldOfView = fov;
        }

        static void Capture(Camera cam, int width, int height, string fileName)
        {
            CaptureToDir(cam, width, height, CaptureDir, fileName);
        }

        static void CaptureToDir(Camera cam, int width, int height, string dir, string fileName)
        {
            var desc = new RenderTextureDescriptor(width, height, GraphicsFormat.R8G8B8A8_UNorm, GraphicsFormat.D32_SFloat_S8_UInt)
            {
                msaaSamples = 1,
                useMipMap = false,
                autoGenerateMips = false,
                sRGB = false
            };
            var rt = new RenderTexture(desc);
            rt.Create();
            var prevTarget = cam.targetTexture;
            var prevActive = RenderTexture.active;
            try
            {
                cam.targetTexture = rt;
                cam.Render();
                RenderTexture.active = rt;
                var tex = new Texture2D(width, height, TextureFormat.RGBA32, false, false);
                try
                {
                    tex.ReadPixels(new Rect(0, 0, width, height), 0, 0);
                    tex.Apply(false, false);
                    File.WriteAllBytes(Path.Combine(dir, fileName), tex.EncodeToPNG());
                }
                finally
                {
                    UnityEngine.Object.DestroyImmediate(tex);
                }
            }
            finally
            {
                cam.targetTexture = prevTarget;
                RenderTexture.active = prevActive;
                rt.Release();
                UnityEngine.Object.DestroyImmediate(rt);
            }
        }

        static Bounds ComputeBounds(GameObject root)
        {
            Bounds b = default;
            bool init = false;
            foreach (var r in root.GetComponentsInChildren<Renderer>(false))
            {
                if (!r.enabled || r.name.IndexOf("PlaneDropShadow", StringComparison.OrdinalIgnoreCase) >= 0) continue;
                if (!init) { b = r.bounds; init = true; }
                else b.Encapsulate(r.bounds);
            }
            return b;
        }

        static void WriteDiagnostics(
            PrismCharacterGlobalManager globals,
            PrismExpressionAndMouthDriver driver,
            Camera benchCam,
            GameObject office,
            GameObject character,
            Bounds charBounds,
            Bounds officeBounds,
            Vector3 headPos,
            Vector3 origCamPos,
            Quaternion origCamRot)
        {
            var pipeline = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
            var graph = GraphicsSettings.GetRenderPipelineSettings<RenderGraphSettings>();
            var camData = benchCam.GetUniversalAdditionalCameraData();

            var shaderErrors = new Dictionary<string, bool>();
            foreach (string name in new[] { "PRISM/CharacterOutline", "PRISM/Hair", "PRISM/EyeBall", "PRISM/FakeShadow", "PRISM/HoleMouth", "PRISM/PlaneDropShadow" })
            {
                var s = Shader.Find(name);
                shaderErrors[name] = !s || ShaderUtil.ShaderHasError(s);
            }

            var renderers = new List<object>();
            foreach (var r in character.GetComponentsInChildren<Renderer>(true))
            {
                var smr = r as SkinnedMeshRenderer;
                Mesh mesh = smr ? smr.sharedMesh : r.GetComponent<MeshFilter>()?.sharedMesh;
                renderers.Add(new
                {
                    name = r.name,
                    path = GetHierarchyPath(r.transform, character.transform),
                    activeSelf = r.gameObject.activeSelf,
                    activeInHierarchy = r.gameObject.activeInHierarchy,
                    enabled = r.enabled,
                    boundsMin = Vec(r.bounds.min),
                    boundsMax = Vec(r.bounds.max),
                    boundsSize = Vec(r.bounds.size),
                    vertexCount = mesh ? mesh.vertexCount : 0,
                    hasUV2 = mesh && mesh.HasVertexAttribute(VertexAttribute.TexCoord1),
                    hasTangents = mesh && mesh.HasVertexAttribute(VertexAttribute.Tangent),
                    blendShapeCount = mesh ? mesh.blendShapeCount : 0,
                    blendShapeNames = mesh && mesh.blendShapeCount > 0 ? Enumerable.Range(0, mesh.blendShapeCount).Select(k => mesh.GetBlendShapeName(k)).ToArray() : null,
                    materials = r.sharedMaterials.Select(m => m ? new
                    {
                        name = m.name,
                        shader = m.shader ? m.shader.name : null,
                        renderQueue = m.renderQueue,
                        specularOn = m.IsKeywordEnabled("_SPECULAR_ON"),
                        outlineWidth = m.HasProperty("_OutlineWidth") ? m.GetFloat("_OutlineWidth") : (float?)null,
                        outlineAdjust = m.HasProperty("_OutlineAdjust") ? m.GetFloat("_OutlineAdjust") : (float?)null,
                        shadeOn = m.HasProperty("_ShadeOn") ? m.GetFloat("_ShadeOn") : (float?)null,
                        shadeEffect = m.HasProperty("_ShadeEffect") ? m.GetFloat("_ShadeEffect") : (float?)null,
                        brightColor = m.HasProperty("_BrightColor") ? Col(m.GetColor("_BrightColor")) : null,
                        darkColor = m.HasProperty("_DarkColor") ? Col(m.GetColor("_DarkColor")) : null,
                        stencilRef = m.HasProperty("_StencilRef") ? m.GetFloat("_StencilRef") : (float?)null,
                        mainTex = m.HasProperty("_MainTex") && m.GetTexture("_MainTex") ? m.GetTexture("_MainTex").name : null
                    } : null).ToArray()
                });
            }

            var diag = new
            {
                timestamp = DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss"),
                unityVersion = Application.unityVersion,
                colorSpace = PlayerSettings.colorSpace.ToString(),
                qualityLevel = QualitySettings.names[QualitySettings.GetQualityLevel()],
                urp = pipeline ? new
                {
                    name = pipeline.name,
                    supportsHDR = pipeline.supportsHDR,
                    msaaSampleCount = pipeline.msaaSampleCount,
                    renderScale = pipeline.renderScale,
                    upscalingFilter = pipeline.upscalingFilter.ToString(),
                    shadowDistance = pipeline.shadowDistance,
                    supportsCameraDepthTexture = pipeline.supportsCameraDepthTexture,
                    compatibilityMode = graph != null && graph.enableRenderCompatibilityMode
                } : null,
                camera = new
                {
                    pos = Vec(origCamPos),
                    euler = Vec(origCamRot.eulerAngles),
                    fov = benchCam.fieldOfView,
                    near = benchCam.nearClipPlane,
                    far = benchCam.farClipPlane,
                    antialiasing = camData ? camData.antialiasing.ToString() : null,
                    aaQuality = camData ? camData.antialiasingQuality.ToString() : null,
                    postProcessing = camData && camData.renderPostProcessing
                },
                lighting = new
                {
                    preset = globals.preset.ToString(),
                    lightDirToLight = globals.mainLight ? Vec(-globals.mainLight.transform.forward) : null,
                    lightIntensity = globals.mainLight ? globals.mainLight.intensity : 0f,
                    lightShadows = globals.mainLight ? globals.mainLight.shadows.ToString() : null,
                    ambientMode = RenderSettings.ambientMode.ToString(),
                    ambientSky = Col(RenderSettings.ambientSkyColor),
                    ambientEquator = Col(RenderSettings.ambientEquatorColor),
                    ambientGround = Col(RenderSettings.ambientGroundColor),
                    selfShadows = globals.selfShadows,
                    depthOffsetRim = globals.depthOffsetRim
                },
                scaleCheck = new
                {
                    characterRootPos = Vec(character.transform.position),
                    characterRootScale = Vec(character.transform.lossyScale),
                    characterBoundsMin = Vec(charBounds.min),
                    characterBoundsMax = Vec(charBounds.max),
                    characterBoundsSize = Vec(charBounds.size),
                    headWorldPos = Vec(headPos),
                    headBonePos = driver.head ? Vec(driver.head.position) : null,
                    headHeightY = headPos.y,
                    officeBoundsMin = Vec(officeBounds.min),
                    officeBoundsMax = Vec(officeBounds.max),
                    officeBoundsSize = Vec(officeBounds.size),
                    camToHeadDist = Vector3.Distance(origCamPos, headPos)
                },
                shaderErrors,
                renderers
            };

            File.WriteAllText(Path.Combine(CaptureDir, "gate_c1_scene_diag.json"),
                JsonConvert.SerializeObject(diag, Formatting.Indented));
        }

        static string GetHierarchyPath(Transform t, Transform root)
        {
            var stack = new Stack<string>();
            while (t && t != root) { stack.Push(t.name); t = t.parent; }
            return string.Join("/", stack);
        }

        static float[] Vec(Vector3 v) => new[] { (float)Math.Round(v.x, 4), (float)Math.Round(v.y, 4), (float)Math.Round(v.z, 4) };
        static float[] Col(Color c) => new[] { (float)Math.Round(c.r, 4), (float)Math.Round(c.g, 4), (float)Math.Round(c.b, 4), (float)Math.Round(c.a, 4) };

        public static void BatchCaptureAstraUltraCloseups()
        {
            string outDir = Environment.GetEnvironmentVariable("PRISM_CAPTURE_DIR") ?? @"D:\283_World\_review_packs\astra_audit_pack_v1\raw_ours_31shots";
            Directory.CreateDirectory(outDir);

            string scenePath = "Assets/_PRISM/Generated/Fuyuko18AKZN_Office0010.unity";
            EditorSceneManager.OpenScene(scenePath, OpenSceneMode.Single);
            var globals = UnityEngine.Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            var driver = UnityEngine.Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            var cam = Camera.main ?? UnityEngine.Object.FindFirstObjectByType<Camera>();
            if (!globals || !driver || !cam)
                throw new InvalidOperationException("Scene missing GlobalManager, Driver, or Camera.");

            globals.selfShadows = false;
            globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);

            var character = driver.gameObject;
            var dressRoot = character.transform.Find("m_dress_2163_18akzn_00")?.gameObject ?? character;
            var animator = dressRoot.GetComponent<Animator>() ?? dressRoot.AddComponent<Animator>();
            Avatar avatar = BuildPrismHumanoidAvatar(dressRoot);
            animator.avatar = avatar;
            animator.applyRootMotion = false;

            const string cacheDir = @"D:\SCSPDownloader\SCSPDownloader\.scsp-cache";
            AssetBundle bundle = null;
            PlayableGraph graph = default;

            try
            {
                // Official 常夏B pose (matches SpinningMomo G01..G21)
                string bp = Path.Combine(cacheDir, "I5ZHO6JUAX2HVEOD36CCAE4JBM");
                byte[] hdr = new byte[64];
                using (var fs = File.OpenRead(bp)) fs.Read(hdr, 0, hdr.Length);
                int off = System.Text.Encoding.ASCII.GetString(hdr).IndexOf("UnityFS\0", StringComparison.Ordinal);
                bundle = AssetBundle.LoadFromFile(bp, 0u, (ulong)off);
                var clip = bundle.LoadAllAssets<AnimationClip>().First();
                graph = PlayableGraph.Create("PRISM_AstraUltra");
                var output = AnimationPlayableOutput.Create(graph, "Anim", animator);
                var playable = AnimationClipPlayable.Create(graph, clip);
                playable.SetApplyFootIK(true);
                output.SetSourcePlayable(playable);
                graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                playable.SetTime(0f);
                graph.Evaluate(0f);
                SyncConstraintsAndSkin(character);

                driver.SetExpression(null, closedMouth: true);
                driver.SetVowels(0, 0, 0, 0, 0);
                driver.SetWink(0, 0);
                PumpDriver(driver, 15);

                Vector3 fwd = character.transform.forward;
                Vector3 right = character.transform.right;
                Vector3 up = Vector3.up;

                void Shoot(string file, float yMin, float yMax, float yawDeg, float pitchDeg, float fov, float distScale = 1.0f)
                {
                    float cx = character.transform.position.x, cz = character.transform.position.z;
                    float targetY = 0.5f * (yMin + yMax);
                    float halfH = 0.5f * (yMax - yMin);
                    float dist = (halfH / Mathf.Tan(fov * 0.5f * Mathf.Deg2Rad)) * (1.0f + 0.25f * Mathf.Abs(Mathf.Sin(pitchDeg * Mathf.Deg2Rad))) * distScale;
                    Vector3 target = new Vector3(cx, targetY, cz);
                    Quaternion rot = Quaternion.AngleAxis(yawDeg, up) * Quaternion.AngleAxis(-pitchDeg, right);
                    AimCamera(cam, target + (rot * fwd).normalized * dist, target, fov);
                    PumpDriver(driver, 3);
                    CaptureToDir(cam, 1440, 2160, outDir, file);
                }

                // 12 ultra-closeup & extreme-angle forensic shots across entire character
                Shoot("U01_head_front_level_0deg.png",      1.16f, 1.62f,    0f,   0f, 30f);
                Shoot("U02_head_front_high28deg.png",       1.16f, 1.62f,    0f,  28f, 30f);
                Shoot("U03_head_front_low12deg.png",        1.16f, 1.62f,    0f, -12f, 30f);
                Shoot("U04_head_frontL45_closeup.png",      1.16f, 1.62f,  -45f,  12f, 30f);
                Shoot("U05_head_frontR45_closeup.png",      1.16f, 1.62f,   45f,  12f, 30f);
                Shoot("U06_head_sideL90_closeup.png",       1.16f, 1.62f,  -90f,  10f, 30f);
                Shoot("U07_head_back180_closeup.png",       1.08f, 1.62f,  180f,  12f, 30f);
                Shoot("U08_head_back180_high32deg.png",     1.08f, 1.62f,  180f,  32f, 30f);
                Shoot("U09_torso_arms_closeup.png",         0.86f, 1.44f,    0f,  14f, 34f);
                Shoot("U10_skirt_basket_tassels.png",       0.42f, 1.06f,   10f,  14f, 34f);
                Shoot("U11_legs_boots_shadow_closeup.png", -0.06f, 0.56f,    8f,  16f, 34f);
                Shoot("U12_fullbody_far_wide_front.png",   -0.25f, 1.90f,    0f,   8f, 42f, 1.65f);

                Debug.Log("[PRISM AstraUltra] 12 ultra-closeup shots complete -> " + outDir);
            }
            finally
            {
                if (graph.IsValid()) graph.Destroy();
                if (bundle) bundle.Unload(true);
                if (avatar) UnityEngine.Object.DestroyImmediate(avatar);
            }
        }

        [MenuItem("PRISM/Capture 44-Shot Multi-Idol Variety Audit Pack")]
        public static void BatchCaptureMultiVarietyPack()
        {
            string outDir = @"D:\283_World\_review_packs\multi_audit_pack_v1\raw";
            Directory.CreateDirectory(outDir);
            foreach (var old in Directory.GetFiles(outDir, "*.png")) File.Delete(old);

            // Start from clean benchmark office scene
            PrismCharacterAssemblerEditor.Benchmark();

            var globals = UnityEngine.Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            var benchDriver = UnityEngine.Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            var cam = Camera.main ?? UnityEngine.Object.FindFirstObjectByType<Camera>();
            if (!globals || !benchDriver || !cam)
                throw new InvalidOperationException("Benchmark scene missing GlobalManager, Driver, or Camera.");

            globals.selfShadows = false;
            globals.shadowFilter = 2;
            globals.receiverNormalBias = 0.025f;
            globals.receiverDepthBias = 0.020f;
            globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);

            Vector3 anchorPos = benchDriver.transform.position;
            Quaternion anchorRot = benchDriver.transform.rotation;
            Vector3 fwd = benchDriver.transform.forward;
            Vector3 right = benchDriver.transform.right;
            Vector3 up = Vector3.up;

            // Remove initial Fuyuko 18AKZN before spawning our multi-idol test roster
            UnityEngine.Object.DestroyImmediate(benchDriver.gameObject);

            const string cacheDir = @"D:\SCSPDownloader\SCSPDownloader\.scsp-cache";
            var loadedBundles = new List<AssetBundle>();
            var bundleClipCache = new Dictionary<string, AnimationClip>();

            AnimationClip LoadOfficialClip(string bundleHash)
            {
                if (bundleClipCache.TryGetValue(bundleHash, out var cached)) return cached;
                string bp = Path.Combine(cacheDir, bundleHash);
                byte[] hdr = new byte[64];
                using (var fs = File.OpenRead(bp)) fs.Read(hdr, 0, hdr.Length);
                int off = System.Text.Encoding.ASCII.GetString(hdr).IndexOf("UnityFS\0", StringComparison.Ordinal);
                if (off < 0) throw new InvalidDataException("Missing UnityFS header: " + bp);
                var b = AssetBundle.LoadFromFile(bp, 0u, (ulong)off);
                if (!b) throw new IOException("Failed to load bundle: " + bp);
                loadedBundles.Add(b);
                var clip = b.LoadAllAssets<AnimationClip>().First();
                bundleClipCache[bundleHash] = clip;
                return clip;
            }

            // Pose helper returning Avatar + PlayableGraph so callers can pose 1 or 5 idols concurrently
            void ApplyPose(GameObject go, string animHash, float sampleTime, List<PlayableGraph> graphs, List<Avatar> avatars)
            {
                var dressRoot = go.transform.childCount > 0 ? go.transform.GetChild(0).gameObject : go;
                var animator = dressRoot.GetComponent<Animator>() ?? dressRoot.AddComponent<Animator>();
                var avatar = BuildPrismHumanoidAvatar(dressRoot);
                animator.avatar = avatar;
                animator.applyRootMotion = false;
                avatars.Add(avatar);
                var clip = LoadOfficialClip(animHash);
                var g = PlayableGraph.Create("PRISM_Multi_" + go.name);
                var output = AnimationPlayableOutput.Create(g, "Anim", animator);
                var playable = AnimationClipPlayable.Create(g, clip);
                playable.SetApplyFootIK(true);
                output.SetSourcePlayable(playable);
                g.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                playable.SetTime(sampleTime);
                g.Evaluate(0f);
                graphs.Add(g);
                SyncConstraintsAndSkin(go);
            }

            // Spawn & cache assembled idol prefabs by key
            var spawnedRoster = new List<GameObject>();
            var soloGraphs = new List<PlayableGraph>();
            var soloAvatars = new List<Avatar>();

            void ClearCharacters()
            {
                foreach (var g in soloGraphs) if (g.IsValid()) g.Destroy();
                soloGraphs.Clear();
                foreach (var a in soloAvatars) if (a) UnityEngine.Object.DestroyImmediate(a);
                soloAvatars.Clear();
                foreach (var go in spawnedRoster) if (go) UnityEngine.Object.DestroyImmediate(go);
                spawnedRoster.Clear();
            }

            GameObject SpawnIdol(int charaId, int costumeSetId, Vector3 pos, Quaternion rot)
            {
                var go = PrismCharacterAssemblerEditor.Assemble(charaId, costumeSetId, null, null, null);
                go.transform.SetPositionAndRotation(pos, rot);
                spawnedRoster.Add(go);
                var drv = go.GetComponent<PrismExpressionAndMouthDriver>();
                if (drv) PumpDriver(drv, 5);
                return go;
            }

            // Frame a single idol tightly using their actual Head/Bounds height
            void ShootSolo(GameObject go, string file, string framing, float yawDeg, float pitchDeg, float fov, float distScale = 1.0f, int w = 1440, int h = 2160)
            {
                var drv = go.GetComponent<PrismExpressionAndMouthDriver>();
                float headY = drv && drv.head ? drv.head.position.y : 1.32f;
                float crownY = headY + 0.25f;
                float soleY = go.transform.position.y;
                float yMin, yMax;
                switch (framing)
                {
                    case "macro":  yMin = headY - 0.11f; yMax = crownY + 0.02f; break;
                    case "head":   yMin = headY - 0.28f; yMax = crownY + 0.07f; break;
                    case "upper":  yMin = 0.48f;         yMax = crownY + 0.10f; break;
                    case "far":    yMin = soleY - 1.20f; yMax = crownY + 1.10f; break;
                    default:       yMin = soleY - 0.08f; yMax = crownY + 0.14f; break;
                }
                float targetY = 0.5f * (yMin + yMax);
                float halfH = 0.5f * (yMax - yMin);
                float tanHalf = Mathf.Tan(fov * 0.5f * Mathf.Deg2Rad);
                float pitchMargin = 1.0f + 0.22f * Mathf.Abs(Mathf.Sin(pitchDeg * Mathf.Deg2Rad));
                float dist = (halfH / tanHalf) * pitchMargin * distScale;
                Vector3 target = new Vector3(go.transform.position.x, targetY, go.transform.position.z);

                Quaternion savedRot = go.transform.rotation;
                go.transform.rotation = Quaternion.AngleAxis(-yawDeg, up) * anchorRot;
                SyncConstraintsAndSkin(go);
                Vector3 camDir = (Quaternion.AngleAxis(-pitchDeg, right) * fwd).normalized;
                AimCamera(cam, target + camDir * dist, target, fov);
                if (drv) PumpDriver(drv, 4);
                try { CaptureToDir(cam, w, h, outDir, file); }
                finally { go.transform.rotation = savedRot; SyncConstraintsAndSkin(go); }
            }

            // Cache office Sky/Window groups & materials for clean Day / Evening / Night / NightDim transitions
            var office = GameObject.Find("dioramabackground_0001_0101");
            Transform FindOfficeNode(string name) => office ? office.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name.Equals(name, StringComparison.OrdinalIgnoreCase)) : null;
            var skyDay      = FindOfficeNode("Sky_ScatteredClouds_Group");
            var winDay      = FindOfficeNode("Window_ScatteredClouds");
            var skyDusk     = FindOfficeNode("Sky_Dusk_Group");
            var winDusk     = FindOfficeNode("Window_Dusk_Group");
            var skyNight    = FindOfficeNode("Sky_NightFine_Group");
            var winNight    = FindOfficeNode("Window_NightFine");
            var winSummer   = FindOfficeNode("Window_Summer_Group");
            var pdeskNode   = FindOfficeNode("Office_pdesk");
            bool pdeskWasActive = pdeskNode && pdeskNode.gameObject.activeSelf;

            // Ensure alpha cloud overlay meshes (Sky_Dusk_Cloud / Sky_NightFine_Cloud) render Transparent before Window glass
            foreach (var cloudNodeName in new[] { "Sky_Dusk_Cloud", "Sky_NightFine_Cloud" })
            {
                var cn = FindOfficeNode(cloudNodeName);
                var mr = cn ? cn.GetComponent<MeshRenderer>() : null;
                if (!mr) continue;
                foreach (var m in mr.sharedMaterials)
                {
                    if (!m) continue;
                    m.SetFloat("_Surface", 1f);
                    m.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
                    m.SetOverrideTag("RenderType", "Transparent");
                    m.SetFloat("_SrcBlend", 5f);
                    m.SetFloat("_DstBlend", 10f);
                    m.SetFloat("_ZWrite", 0f);
                    m.renderQueue = 2900;
                }
            }

            // Load 0201 warm sunset room textures once & backup 0101 Day textures
            var officeDayTex = new Dictionary<Material, Texture>();
            var officeDayCol = new Dictionary<Material, Color>();
            var eveningLivingTex  = new Texture2D(2, 2, TextureFormat.RGBA32, true, false);
            var eveningKitchenTex = new Texture2D(2, 2, TextureFormat.RGBA32, true, false);
            ImageConversion.LoadImage(eveningLivingTex,  File.ReadAllBytes(@"D:\prism_game\01_3D_Models\06_scenes\dioramabackground_0001_0201\t_bgmodel_0012_living.png"));
            ImageConversion.LoadImage(eveningKitchenTex, File.ReadAllBytes(@"D:\prism_game\01_3D_Models\06_scenes\dioramabackground_0001_0201\t_bgmodel_0012_kitchen.png"));
            if (office)
            {
                foreach (var mr in office.GetComponentsInChildren<MeshRenderer>(true))
                {
                    foreach (var m in mr.sharedMaterials)
                    {
                        if (!m || officeDayTex.ContainsKey(m)) continue;
                        if (m.HasProperty("_BaseMap")) officeDayTex[m] = m.GetTexture("_BaseMap");
                        if (m.HasProperty("_BaseColor")) officeDayCol[m] = m.GetColor("_BaseColor");
                    }
                }
            }

            void SetOfficeTime(string mode)
            {
                bool isDay   = mode == "Day";
                bool isEve   = mode == "Evening";
                bool isNight = mode == "NightLightsOn" || mode == "NightDim";
                if (skyDay)   skyDay.gameObject.SetActive(isDay);
                if (winDay)   winDay.gameObject.SetActive(isDay);
                if (skyDusk)  skyDusk.gameObject.SetActive(isEve);
                if (winDusk)  winDusk.gameObject.SetActive(isEve);
                if (skyNight) skyNight.gameObject.SetActive(isNight);
                if (winNight) winNight.gameObject.SetActive(isNight);
                if (winSummer) winSummer.gameObject.SetActive(true);

                foreach (var kv in officeDayTex)
                {
                    Material m = kv.Key;
                    string mn = m.name.ToLowerInvariant();
                    if (isEve && (mn.Contains("living") || mn.Contains("armrest")) && !mn.Contains("obj") && !mn.Contains("tv") && !mn.Contains("sofa") && !mn.Contains("prop") && !mn.Contains("school"))
                        m.SetTexture("_BaseMap", eveningLivingTex);
                    else if (isEve && mn.Contains("kicthen") && !mn.Contains("alpha"))
                        m.SetTexture("_BaseMap", eveningKitchenTex);
                    else
                        m.SetTexture("_BaseMap", kv.Value);
                }
                foreach (var kv in officeDayCol)
                {
                    Material m = kv.Key;
                    string mn = m.name.ToLowerInvariant();
                    if (isNight && mn.Contains("window_summer"))
                        m.SetColor("_BaseColor", kv.Value * new Color(0.24f, 0.28f, 0.40f, 1f));
                    else if (isEve && mn.Contains("window_summer"))
                        m.SetColor("_BaseColor", kv.Value * new Color(0.95f, 0.70f, 0.52f, 1f));
                    else if (mode == "NightDim" && !mn.Contains("sky") && !mn.Contains("window"))
                        m.SetColor("_BaseColor", kv.Value * new Color(0.42f, 0.45f, 0.58f, 1f));
                    else if (mode == "NightLightsOn" && mn.Contains("window"))
                        m.SetColor("_BaseColor", kv.Value * new Color(0.68f, 0.78f, 0.96f, 1f));
                    else
                        m.SetColor("_BaseColor", kv.Value);
                }

                if (isDay) globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
                else if (isEve) globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Evening);
                else globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.NightLightsOn);

                foreach (var drv in UnityEngine.Object.FindObjectsByType<PrismExpressionAndMouthDriver>(FindObjectsSortMode.None))
                {
                    if (drv.CharacterSlot >= 0)
                    {
                        Color pl = mode == "NightDim" ? new Color(0.38f, 0.42f, 0.54f, 1f) : new Color(0.5f, 0.5f, 0.5f, 1f);
                        globals.SetSlot(drv.CharacterSlot, pl, 0f, 0.6f, 0f);
                    }
                }
            }

            try
            {
                SetOfficeTime("Day");

                // =========================================================================
                // GROUP A (C01..C16): 8 Diverse Idols x Hair Colors x Outfits x Accessories
                // =========================================================================
                var groupA = new (string fileBase, int cid, int setId, string anim, float t, float headYaw, float headPitch)[]
                {
                    ("C01_Mano_BOWG",       1,  1002,   "I5ZHO6JUAX2HVEOD36CCAE4JBM", 0.0f,  18f, 14f), // Brown hair (ring_a), white/blue metallic stage
                    ("C02_Meguru_RMPG",     3,  3001,   "ZTLOIUKCX5BN2PKHTNPVWGFRYA", 0.0f, -20f, 14f), // Golden blonde (ring_c!), side-tail + headwear + acc
                    ("C03_Sakuya_NBBR",     6,  6001,   "A2YVGD2C5UD6OSO7FZYJDTQTF4", 0.0f,  15f, 12f), // Tall dark indigo-blue (ring_b) + gothic navy metallic
                    ("C04_Yuika_Glasses",   7,  707001, "5PN5M6LC2ESV2ZG5Z7RBOJP3S4", 0.0f, -18f, 12f), // Casual PL01 + GLASSES + wavy brown hair
                    ("C05_Kaho_PTBT",       9,  9001,   "6LFDBZ4U24ZYOAYCKH3Y6U5AIQ", 0.0f,  12f, 14f), // Short bright orange twin-tails (ring_a) + colorful stage
                    ("C06_Rinze_School",   12,  712002, "JKXAKWKD3ATJAFXNDVOJRT47PI", 0.0f, -15f, 12f), // Jet-black hime-cut straight + school uniform
                    ("C07_Toru_Jersey",    20,  20032,  "RXJAJALG6IGW36OY2AXR4NV36Y", 0.0f,  22f, 14f), // Silver-white hair (ring_a) + red jersey tracksuit + choker
                    ("C08_Koito_Beret",    22,  22004,  "HUKC3W7V3Z3YTUSEU5MG24PHLE", 0.0f, -14f, 14f), // Ash-blonde bob + beret hat
                };

                int shotNum = 1;
                foreach (var g in groupA)
                {
                    ClearCharacters();
                    var go = SpawnIdol(g.cid, g.setId, anchorPos, anchorRot);
                    ApplyPose(go, g.anim, g.t, soloGraphs, soloAvatars);
                    ShootSolo(go, $"{g.fileBase}_full.png", "full", 10f, 12f, 40f);
                    ShootSolo(go, $"{g.fileBase}_head.png", "head", g.headYaw, g.headPitch, 32f);
                    shotNum += 2;
                }

                // =========================================================================
                // GROUP B (C17..C24): Live Dances (mot_ / ucs_) + Swimsuit + Alt Hairstyles
                // =========================================================================
                ClearCharacters();
                var hana = SpawnIdol(27, 27001, anchorPos, anchorRot); // Bright pink hair + pink stage dress + headwear
                ApplyPose(hana, "BYDWA7DWNBN67EQWXFCK7JDLUE", 0.8f, soloGraphs, soloAvatars); // 010_omygod_ucs_01_01
                ShootSolo(hana, "C17_Hana_PinkDance_front.png", "full", 15f, 10f, 40f);
                ShootSolo(hana, "C18_Hana_PinkDance_backR.png", "upper", 145f, 18f, 38f);

                ClearCharacters();
                var luca = SpawnIdol(26, 26001, anchorPos, anchorRot); // Luca dark/cool rock dress + choker
                ApplyPose(luca, "IYV6NYGZ5KJ7J23VCPEMFUJKNE", 1.4f, soloGraphs, soloAvatars); // 009_wanddc_ucs_99_01
                ShootSolo(luca, "C19_Luca_RockDance_front34.png", "full", -28f, 10f, 40f);
                ShootSolo(luca, "C20_Luca_RockDance_back180.png", "upper", 180f, 15f, 38f);

                ClearCharacters();
                var manoSwim = SpawnIdol(1, 1015, anchorPos, anchorRot); // Mano _0715_SLRMZG swimsuit (heavy skin/elbow/knee check!)
                ApplyPose(manoSwim, "BLNWOTCL63RRB4BMMLCZ7WE6LM", 0.6f, soloGraphs, soloAvatars); // motp_03_00005_act
                ShootSolo(manoSwim, "C21_Mano_Swimsuit_front.png", "full", 12f, 12f, 40f);
                ShootSolo(manoSwim, "C22_Mano_Swimsuit_sideL.png", "upper", -70f, 12f, 36f);

                ClearCharacters();
                var fuyukoCas = SpawnIdol(18, 718001, anchorPos, anchorRot); // Fuyuko Private Casual PL01
                ApplyPose(fuyukoCas, "YCLIQEPAWVA77OXIYXH2GME2TY", 0.0f, soloGraphs, soloAvatars);
                ShootSolo(fuyukoCas, "C23_Fuyuko_CasualPL01_front.png", "full", 10f, 12f, 40f);
                ShootSolo(fuyukoCas, "C24_Fuyuko_CasualPL01_back.png",  "upper", 160f, 14f, 36f);

                // =========================================================================
                // GROUP C (C25..C30): Diverse Expressions & Lip-Sync Matrix
                // =========================================================================
                void ShootExpr(int cid, int setId, string anim, string file, Dictionary<string, float> expr, bool closed, float a, float iV, float u, float e, float o, float lWink, float rWink, float yaw = 0f, float pitch = 10f)
                {
                    ClearCharacters();
                    var go = SpawnIdol(cid, setId, anchorPos, anchorRot);
                    ApplyPose(go, anim, 0.0f, soloGraphs, soloAvatars);
                    var drv = go.GetComponent<PrismExpressionAndMouthDriver>();
                    drv.SetExpression(expr, closed);
                    drv.SetVowels(a, iV, u, e, o);
                    drv.SetWink(lWink, rWink);
                    PumpDriver(drv, 30);
                    ShootSolo(go, file, "head", yaw, pitch, 30f);
                }

                ShootExpr(27, 27001, "6LFDBZ4U24ZYOAYCKH3Y6U5AIQ", "C25_Expr_Hana_WinkSmile.png",
                    new Dictionary<string, float> { { "eye_R_smile", 0.25f } }, false, 0.6f, 0, 0, 0, 0, 1.0f, 0f, -10f, 10f);
                ShootExpr(9, 9001, "I5ZHO6JUAX2HVEOD36CCAE4JBM", "C26_Expr_Kaho_HappyLaugh.png",
                    new Dictionary<string, float> { { "eye_L_smile", 1f }, { "eye_R_smile", 1f } }, false, 0.8f, 0, 0, 0, 0, 0f, 0f, 8f, 10f);
                ShootExpr(6, 6001, "A2YVGD2C5UD6OSO7FZYJDTQTF4", "C27_Expr_Sakuya_Serious.png",
                    new Dictionary<string, float> { { "eyebrow_L_serious", 1f }, { "eyebrow_R_serious", 1f }, { "mouth_serious", 0.85f } }, true, 0, 0, 0, 0, 0, 0f, 0f, 12f, 10f);
                ShootExpr(22, 22004, "5PN5M6LC2ESV2ZG5Z7RBOJP3S4", "C28_Expr_Koito_SurprisedO.png",
                    new Dictionary<string, float> { { "eyebrow_L_up", 1f }, { "eyebrow_R_up", 1f }, { "mouth_surp", 0.85f } }, false, 0, 0, 0, 0, 0.6f, 0f, 0f, -10f, 8f);
                ShootExpr(18, 718001, "HUKC3W7V3Z3YTUSEU5MG24PHLE", "C29_Expr_Fuyuko_ShySad.png",
                    new Dictionary<string, float> { { "eyebrow_L_sad", 0.8f }, { "eyebrow_R_sad", 0.8f }, { "mouth_shy", 0.9f } }, true, 0, 0, 0, 0, 0, 0f, 0f, 6f, 10f);
                ShootExpr(20, 20032, "ZTLOIUKCX5BN2PKHTNPVWGFRYA", "C30_Expr_Toru_VowelE_BrowsHigh.png",
                    null, false, 0, 0.35f, 0, 0.65f, 0, 0f, 0f, 0f, 20f);

                // =========================================================================
                // GROUP D (C31..C34): Extreme Angles & Distances (Low, Crown, Macro, Far)
                // =========================================================================
                ClearCharacters();
                var sak = SpawnIdol(6, 6001, anchorPos, anchorRot);
                ApplyPose(sak, "A2YVGD2C5UD6OSO7FZYJDTQTF4", 0.0f, soloGraphs, soloAvatars);
                ShootSolo(sak, "C31_Angle_Sakuya_LowUp18.png", "full", 24f, -18f, 40f);

                ClearCharacters();
                var rin = SpawnIdol(12, 712002, anchorPos, anchorRot);
                ApplyPose(rin, "JKXAKWKD3ATJAFXNDVOJRT47PI", 0.0f, soloGraphs, soloAvatars);
                ShootSolo(rin, "C32_Angle_Rinze_CrownHigh38.png", "head", 0f, 38f, 32f);

                ClearCharacters();
                var hanaM = SpawnIdol(27, 27001, anchorPos, anchorRot);
                ApplyPose(hanaM, "6LFDBZ4U24ZYOAYCKH3Y6U5AIQ", 0.0f, soloGraphs, soloAvatars);
                ShootSolo(hanaM, "C33_Dist_Hana_EyeBrowMacro.png", "macro", 8f, 6f, 26f);

                ClearCharacters();
                var manoFar = SpawnIdol(1, 1002, anchorPos, anchorRot);
                ApplyPose(manoFar, "I5ZHO6JUAX2HVEOD36CCAE4JBM", 0.0f, soloGraphs, soloAvatars);
                ShootSolo(manoFar, "C34_Dist_Mano_FarRoomWide.png", "far", 0f, 10f, 52f);

                // =========================================================================
                // GROUP E (C35..C40): Time-of-Day Matrix (Day vs Evening vs NightOn vs NightDim)
                // Stand on open living floor in front of sofa facing +Z so the giant 283 panoramic window is visible behind idol!
                // =========================================================================
                void ShootWindowBackdrop(GameObject go, string file, float yMin, float yMax, float fov, Vector3 camOffset)
                {
                    var drv = go.GetComponent<PrismExpressionAndMouthDriver>();
                    Vector3 pos = go.transform.position;
                    float targetY = 0.5f * (yMin + yMax);
                    float dist = (0.5f * (yMax - yMin)) / Mathf.Tan(fov * 0.5f * Mathf.Deg2Rad);
                    Vector3 target = new Vector3(pos.x, targetY, pos.z);
                    Vector3 camPos = pos + camOffset.normalized * dist + Vector3.up * (targetY + 0.14f);
                    AimCamera(cam, camPos, target, fov);
                    if (drv) PumpDriver(drv, 4);
                    CaptureToDir(cam, 1440, 2160, outDir, file);
                }

                ClearCharacters();
                if (pdeskNode) pdeskNode.gameObject.SetActive(false); // Unobstructed full-body + window view for Group E & F
                Vector3 winIdolPos = new Vector3(0.55f, 0f, -0.10f);
                Quaternion winIdolRot = Quaternion.Euler(0f, 10f, 0f);
                var fuyTime = SpawnIdol(18, 718001, winIdolPos, winIdolRot);
                ApplyPose(fuyTime, "I5ZHO6JUAX2HVEOD36CCAE4JBM", 0.0f, soloGraphs, soloAvatars);
                SetOfficeTime("Day");
                ShootWindowBackdrop(fuyTime, "C35_Time_Day_FuyukoCasual.png", -0.06f, 1.72f, 43f, new Vector3(0.18f, 0.08f, 2.35f));
                SetOfficeTime("Evening");
                ShootWindowBackdrop(fuyTime, "C36_Time_Evening_FuyukoCasual.png", -0.06f, 1.72f, 43f, new Vector3(0.18f, 0.08f, 2.35f));
                SetOfficeTime("NightLightsOn");
                ShootWindowBackdrop(fuyTime, "C37_Time_NightLightsOn_FuyukoCasual.png", -0.06f, 1.72f, 43f, new Vector3(0.18f, 0.08f, 2.35f));
                SetOfficeTime("NightDim");
                ShootWindowBackdrop(fuyTime, "C38_Time_NightDim_FuyukoCasual.png", -0.06f, 1.72f, 43f, new Vector3(0.18f, 0.08f, 2.35f));

                ClearCharacters();
                var toruTime = SpawnIdol(20, 20032, winIdolPos, Quaternion.Euler(0f, -20f, 0f));
                ApplyPose(toruTime, "RXJAJALG6IGW36OY2AXR4NV36Y", 0.0f, soloGraphs, soloAvatars);
                SetOfficeTime("Evening");
                ShootWindowBackdrop(toruTime, "C39_Time_Evening_ToruSilverHair.png", 1.04f, 1.62f, 34f, new Vector3(-0.22f, 0.14f, 1.15f));

                ClearCharacters();
                var sakTime = SpawnIdol(6, 6001, winIdolPos, Quaternion.Euler(0f, 14f, 0f));
                ApplyPose(sakTime, "A2YVGD2C5UD6OSO7FZYJDTQTF4", 0.0f, soloGraphs, soloAvatars);
                SetOfficeTime("NightLightsOn");
                ShootWindowBackdrop(sakTime, "C40_Time_NightOn_SakuyaMetallic.png", 0.48f, 1.74f, 38f, new Vector3(0.24f, 0.12f, 1.75f));

                // =========================================================================
                // GROUP F (C41..C44): Multi-Character Same-Frame on Verified Open Living Floor
                // Open rug/floor Z >= -0.20 (well clear of sofa Z<=-0.83 and coffee table Z<=-0.47)
                // =========================================================================
                SetOfficeTime("Day");
                ClearCharacters();
                // C41 Duo: Illumination Stars — Mano + Meguru side-by-side in front of coffee table/sofa/window
                var d1 = SpawnIdol(1, 1002, new Vector3(0.22f, 0f, 0.05f), Quaternion.Euler(0,  8f, 0));
                var d2 = SpawnIdol(3, 3001, new Vector3(0.78f, 0f, 0.05f), Quaternion.Euler(0, -8f, 0));
                ApplyPose(d1, "I5ZHO6JUAX2HVEOD36CCAE4JBM", 0.0f, soloGraphs, soloAvatars);
                ApplyPose(d2, "6LFDBZ4U24ZYOAYCKH3Y6U5AIQ", 0.0f, soloGraphs, soloAvatars);
                foreach (var go in spawnedRoster) { var drv = go.GetComponent<PrismExpressionAndMouthDriver>(); if (drv) PumpDriver(drv, 8); }
                AimCamera(cam, new Vector3(0.50f, 1.08f, 2.40f), new Vector3(0.50f, 0.86f, 0.05f), 43f);
                foreach (var go in spawnedRoster) { var drv = go.GetComponent<PrismExpressionAndMouthDriver>(); if (drv) PumpDriver(drv, 4); }
                CaptureToDir(cam, 1440, 2160, outDir, "C41_Group_Duo_Mano_Meguru_Day.png");

                // C42 Trio: Height + Hair Contrast (Kaho short orange + Mano med brown + Sakuya tall dark-blue)
                ClearCharacters();
                var t1 = SpawnIdol(9, 9001, new Vector3(-0.15f, 0f,  0.10f), Quaternion.Euler(0,  12f, 0));
                var t2 = SpawnIdol(1, 1002, new Vector3( 0.45f, 0f, -0.05f), Quaternion.identity);
                var t3 = SpawnIdol(6, 6001, new Vector3( 1.05f, 0f,  0.10f), Quaternion.Euler(0, -12f, 0));
                ApplyPose(t1, "6LFDBZ4U24ZYOAYCKH3Y6U5AIQ", 0.0f, soloGraphs, soloAvatars);
                ApplyPose(t2, "I5ZHO6JUAX2HVEOD36CCAE4JBM", 0.0f, soloGraphs, soloAvatars);
                ApplyPose(t3, "A2YVGD2C5UD6OSO7FZYJDTQTF4", 0.0f, soloGraphs, soloAvatars);
                foreach (var go in spawnedRoster) { var drv = go.GetComponent<PrismExpressionAndMouthDriver>(); if (drv) PumpDriver(drv, 8); }
                AimCamera(cam, new Vector3(0.45f, 1.06f, 2.45f), new Vector3(0.45f, 0.86f, 0.05f), 45f);
                foreach (var go in spawnedRoster) { var drv = go.GetComponent<PrismExpressionAndMouthDriver>(); if (drv) PumpDriver(drv, 4); }
                CaptureToDir(cam, 1920, 1280, outDir, "C42_Group_Trio_Kaho_Mano_Sakuya_Day.png");

                // C43 5-Idol Unit in 283 Office Daytime (landscape 3:2 wide, nearly coplanar + 38 deg tele lens so heights stay true)
                ClearCharacters();
                var g1 = SpawnIdol(12, 712002, new Vector3(-0.74f, 0f, -0.04f), Quaternion.Euler(0,  10f, 0)); // Rinze 155cm
                var g2 = SpawnIdol(3,  3001,   new Vector3(-0.22f, 0f,  0.00f), Quaternion.Euler(0,   5f, 0)); // Meguru 157cm
                var g3 = SpawnIdol(18, 718001, new Vector3( 0.32f, 0f,  0.02f), Quaternion.identity);          // Fuyuko 163cm
                var g4 = SpawnIdol(20, 20032,  new Vector3( 0.86f, 0f,  0.00f), Quaternion.Euler(0,  -5f, 0)); // Toru 160cm
                var g5 = SpawnIdol(27, 27001,  new Vector3( 1.38f, 0f, -0.04f), Quaternion.Euler(0, -10f, 0)); // Hana 158cm
                ApplyPose(g1, "JKXAKWKD3ATJAFXNDVOJRT47PI", 0.0f, soloGraphs, soloAvatars);
                ApplyPose(g2, "6LFDBZ4U24ZYOAYCKH3Y6U5AIQ", 0.0f, soloGraphs, soloAvatars);
                ApplyPose(g3, "I5ZHO6JUAX2HVEOD36CCAE4JBM", 0.0f, soloGraphs, soloAvatars);
                ApplyPose(g4, "RXJAJALG6IGW36OY2AXR4NV36Y", 0.0f, soloGraphs, soloAvatars);
                ApplyPose(g5, "5PN5M6LC2ESV2ZG5Z7RBOJP3S4", 0.0f, soloGraphs, soloAvatars);
                g3.GetComponent<PrismExpressionAndMouthDriver>().SetExpression(new Dictionary<string, float> { { "eye_L_smile", 1f }, { "eye_R_smile", 1f } }, false);
                g3.GetComponent<PrismExpressionAndMouthDriver>().SetVowels(0.7f, 0, 0, 0, 0);
                g2.GetComponent<PrismExpressionAndMouthDriver>().SetWink(1f, 0f);
                foreach (var go in spawnedRoster) { var drv = go.GetComponent<PrismExpressionAndMouthDriver>(); if (drv) PumpDriver(drv, 12); }

                SetOfficeTime("Day");
                AimCamera(cam, new Vector3(0.32f, 1.08f, 3.28f), new Vector3(0.32f, 0.86f, 0.00f), 38f);
                foreach (var go in spawnedRoster) { var drv = go.GetComponent<PrismExpressionAndMouthDriver>(); if (drv) PumpDriver(drv, 4); }
                CaptureToDir(cam, 2160, 1440, outDir, "C43_Group_5Idols_OfficeDay.png");

                // C44 Same 5-Idol Lineup in Evening Dusk Office!
                SetOfficeTime("Evening");
                AimCamera(cam, new Vector3(0.32f, 1.05f, 3.05f), new Vector3(0.32f, 0.90f, 0.00f), 38f);
                foreach (var go in spawnedRoster) { var drv = go.GetComponent<PrismExpressionAndMouthDriver>(); if (drv) PumpDriver(drv, 4); }
                CaptureToDir(cam, 2160, 1440, outDir, "C44_Group_5Idols_OfficeEvening.png");

                Debug.Log("[PRISM MultiAudit] 44-shot multi-idol variety audit pack complete -> " + outDir);
            }
            finally
            {
                if (pdeskNode) pdeskNode.gameObject.SetActive(pdeskWasActive);
                SetOfficeTime("Day");
                ClearCharacters();
                foreach (var b in loadedBundles) if (b) b.Unload(true);
                UnityEngine.Object.DestroyImmediate(eveningLivingTex);
                UnityEngine.Object.DestroyImmediate(eveningKitchenTex);
            }
        }

        [MenuItem("PRISM/Render 2-Idol Office Motion Video")]
        public static void RenderTwoIdolMotionVideo()
        {
            string frameDir = @"D:\283_World\_review_packs\multi_audit_pack_v1\video_frames";
            Directory.CreateDirectory(frameDir);
            foreach (var old in Directory.GetFiles(frameDir, "*.png")) File.Delete(old);

            PrismCharacterAssemblerEditor.Benchmark();
            var globals = UnityEngine.Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            var benchDriver = UnityEngine.Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            var cam = Camera.main ?? UnityEngine.Object.FindFirstObjectByType<Camera>();
            if (!globals || !benchDriver || !cam)
                throw new InvalidOperationException("Benchmark scene missing GlobalManager, Driver, or Camera.");

            globals.selfShadows = true;
            globals.shadowFilter = 2;
            globals.receiverNormalBias = 0.025f;
            globals.receiverDepthBias = 0.020f;
            globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
            UnityEngine.Object.DestroyImmediate(benchDriver.gameObject);

            var office = GameObject.Find("dioramabackground_0001_0101");
            Transform pdeskNode = office ? office.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name.Equals("Office_pdesk", StringComparison.OrdinalIgnoreCase)) : null;
            bool pdeskWasActive = pdeskNode && pdeskNode.gameObject.activeSelf;
            if (pdeskNode) pdeskNode.gameObject.SetActive(false);

            const string cacheDir = @"D:\SCSPDownloader\SCSPDownloader\.scsp-cache";
            var bundles = new List<AssetBundle>();
            AnimationClip LoadClip(string hash)
            {
                string bp = Path.Combine(cacheDir, hash);
                byte[] hdr = new byte[64];
                using (var fs = File.OpenRead(bp)) fs.Read(hdr, 0, hdr.Length);
                int off = System.Text.Encoding.ASCII.GetString(hdr).IndexOf("UnityFS\0", StringComparison.Ordinal);
                var b = AssetBundle.LoadFromFile(bp, 0u, (ulong)off);
                bundles.Add(b);
                return b.LoadAllAssets<AnimationClip>().First();
            }

            // 2 Idols side-by-side on open living room floor: Mano (Birth of Wing) + Meguru (Rhythmical Preppy Girl)
            var mano = PrismCharacterAssemblerEditor.Assemble(1, 1002, null, null, null);
            var meguru = PrismCharacterAssemblerEditor.Assemble(3, 3001, null, null, null);
            mano.transform.SetPositionAndRotation(new Vector3(0.06f, 0f, -0.02f), Quaternion.Euler(0f, 8f, 0f));
            meguru.transform.SetPositionAndRotation(new Vector3(0.84f, 0f, -0.02f), Quaternion.Euler(0f, -8f, 0f));

            var drvs = new[] { mano.GetComponent<PrismExpressionAndMouthDriver>(), meguru.GetComponent<PrismExpressionAndMouthDriver>() };
            foreach (var d in drvs) if (d) PumpDriver(d, 5);

            // Bind synced unit dance choreography clips (002_yumeas_ucs1_01 & 002_yumeas_ucs1_02)
            var clip1 = LoadClip("2VLBXSH55I3YVCQA3RSJNZUWAQ");
            var clip2 = LoadClip("US266X2BLOGBVZLM3KWZIWX4SE");

            (PlayableGraph g, AnimationClipPlayable p, Avatar av, AnimationClip clip) SetupAnim(GameObject go, AnimationClip clip)
            {
                var dressRoot = go.transform.GetChild(0).gameObject;
                var anim = dressRoot.GetComponent<Animator>() ?? dressRoot.AddComponent<Animator>();
                var av = BuildPrismHumanoidAvatar(dressRoot);
                anim.avatar = av;
                anim.applyRootMotion = false;
                var g = PlayableGraph.Create("PRISM_Video_" + go.name);
                var outp = AnimationPlayableOutput.Create(g, "Anim", anim);
                var p = AnimationClipPlayable.Create(g, clip);
                p.SetApplyFootIK(true);
                outp.SetSourcePlayable(p);
                g.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                return (g, p, av, clip);
            }

            var a1 = SetupAnim(mano, clip1);
            var a2 = SetupAnim(meguru, clip2);
            var hips1 = mano.transform.GetChild(0).GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name.Equals("Hips", StringComparison.OrdinalIgnoreCase));
            var hips2 = meguru.transform.GetChild(0).GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name.Equals("Hips", StringComparison.OrdinalIgnoreCase));

            try
            {
                const int fps = 30;
                const int totalFrames = 180; // 6.0s smooth 1080p video
                float BlinkCurve(float t, float center)
                {
                    float d = Mathf.Abs(t - center);
                    return d < 0.09f ? Mathf.Cos((d / 0.09f) * Mathf.PI * 0.5f) : 0f;
                }

                for (int f = 0; f < totalFrames; f++)
                {
                    float t = f / (float)fps;
                    float animT = 1.0f + t; // start inside active dance choreography

                    a1.p.SetTime(animT % Mathf.Max(a1.clip.length, 0.5f));
                    a1.g.Evaluate(0f);
                    if (hips1) hips1.localPosition = new Vector3(0f, hips1.localPosition.y, 0f);
                    SyncConstraintsAndSkin(mano);

                    a2.p.SetTime(animT % Mathf.Max(a2.clip.length, 0.5f));
                    a2.g.Evaluate(0f);
                    if (hips2) hips2.localPosition = new Vector3(0f, hips2.localPosition.y, 0f);
                    SyncConstraintsAndSkin(meguru);

                    // Natural blink + expressive smile + subtle singing mouth motion
                    float blink1 = Mathf.Max(BlinkCurve(t, 1.5f), BlinkCurve(t, 4.3f));
                    drvs[0].SetExpression(new Dictionary<string, float> { { "eye_L_smile", 0.45f * (1f - blink1) }, { "eye_R_smile", 0.45f * (1f - blink1) } }, false);
                    drvs[0].SetWink(blink1, blink1);
                    float sing1 = 0.25f + 0.25f * Mathf.Sin(t * 5.2f);
                    drvs[0].SetVowels(Mathf.Max(0f, sing1), 0.12f * Mathf.Max(0f, Mathf.Cos(t * 3.8f)), 0f, 0f, 0.18f * Mathf.Max(0f, -Mathf.Sin(t * 4.1f)));

                    float blink2 = Mathf.Max(BlinkCurve(t, 0.9f), BlinkCurve(t, 5.0f));
                    float wink2 = (t > 2.4f && t < 3.4f) ? Mathf.Clamp01(Mathf.Sin(((t - 2.4f) / 1.0f) * Mathf.PI) * 1.4f) : 0f;
                    float l2 = Mathf.Max(blink2, wink2);
                    drvs[1].SetExpression(new Dictionary<string, float> { { "eye_L_smile", 0.50f * (1f - l2) }, { "eye_R_smile", 0.50f * (1f - blink2) } }, false);
                    drvs[1].SetWink(l2, blink2);
                    float sing2 = 0.22f + 0.24f * Mathf.Sin(t * 5.2f + 0.8f);
                    drvs[1].SetVowels(Mathf.Max(0f, sing2), 0f, 0f, 0.15f * Mathf.Max(0f, Mathf.Sin(t * 3.4f)), 0.16f * Mathf.Max(0f, Mathf.Cos(t * 4.4f)));

                    // Smooth gentle camera arc across the living room
                    float pan = Mathf.Sin((t / 6.0f) * Mathf.PI * 2f) * 0.28f;
                    float dolly = Mathf.Sin((t / 6.0f) * Mathf.PI) * 0.25f;
                    AimCamera(cam, new Vector3(0.45f + pan, 1.08f + 0.05f * Mathf.Sin(t), 2.52f - dolly), new Vector3(0.45f, 0.90f, -0.02f), 42f - dolly * 4f);

                    PumpDriver(drvs[0], 2);
                    PumpDriver(drvs[1], 2);
                    CaptureToDir(cam, 1920, 1080, frameDir, $"frame_{f:0000}.png");
                }
                Debug.Log($"[PRISM Video] Rendered {totalFrames} frames -> {frameDir}");
            }
            finally
            {
                if (a1.g.IsValid()) a1.g.Destroy();
                if (a2.g.IsValid()) a2.g.Destroy();
                if (a1.av) UnityEngine.Object.DestroyImmediate(a1.av);
                if (a2.av) UnityEngine.Object.DestroyImmediate(a2.av);
                if (mano) UnityEngine.Object.DestroyImmediate(mano);
                if (meguru) UnityEngine.Object.DestroyImmediate(meguru);
                if (pdeskNode) pdeskNode.gameObject.SetActive(pdeskWasActive);
                foreach (var b in bundles) if (b) b.Unload(true);
            }
        }

        sealed class SpringChain
        {
            public readonly Transform[] bones;
            public readonly Quaternion[] restLocalRots;
            public readonly Vector3[] localAimAxes;
            public readonly float[] segLens;
            public readonly Vector3[] worldPos;
            public readonly Vector3[] worldVel;
            public readonly float stiffness, damping, gravity, maxAngleDeg;
            public bool initialized;

            public SpringChain(Transform[] chainBones, float stiffness, float damping, float gravity, float maxAngleDeg)
            {
                bones = chainBones;
                int n = bones.Length;
                restLocalRots = new Quaternion[n];
                localAimAxes = new Vector3[n];
                segLens = new float[n];
                worldPos = new Vector3[n];
                worldVel = new Vector3[n];
                this.stiffness = stiffness;
                this.damping = damping;
                this.gravity = gravity;
                this.maxAngleDeg = maxAngleDeg;
                for (int i = 0; i < n; i++)
                {
                    restLocalRots[i] = bones[i].localRotation;
                    if (i < n - 1)
                    {
                        Vector3 d = bones[i + 1].position - bones[i].position;
                        segLens[i] = Mathf.Max(d.magnitude, 0.01f);
                        localAimAxes[i] = bones[i].InverseTransformDirection(d.normalized);
                    }
                }
            }

            public void ResetToRest()
            {
                for (int i = 0; i < bones.Length; i++) bones[i].localRotation = restLocalRots[i];
            }

            public void Step(float dt)
            {
                int n = bones.Length;
                if (n < 2) return;
                if (!initialized)
                {
                    for (int i = 0; i < n; i++) { worldPos[i] = bones[i].position; worldVel[i] = Vector3.zero; }
                    initialized = true;
                    return;
                }
                for (int i = 0; i < n - 1; i++)
                {
                    Transform b = bones[i];
                    Vector3 anchor = b.position;
                    Vector3 restDir = b.TransformDirection(localAimAxes[i]).normalized;
                    Vector3 targetPos = anchor + restDir * segLens[i];
                    Vector3 pos = worldPos[i + 1] + worldVel[i + 1] * dt;
                    Vector3 acc = (targetPos - pos) * stiffness + Vector3.down * gravity;
                    Vector3 vel = (worldVel[i + 1] + acc * dt) * damping;
                    pos += vel * dt;
                    Vector3 dir = pos - anchor;
                    dir = dir.sqrMagnitude > 1e-8f ? dir.normalized : restDir;
                    dir = Vector3.RotateTowards(restDir, dir, maxAngleDeg * Mathf.Deg2Rad, 0f).normalized;
                    worldPos[i + 1] = anchor + dir * segLens[i];
                    worldVel[i + 1] = vel;
                    b.rotation = Quaternion.FromToRotation(restDir, dir) * b.rotation;
                }
            }
        }

        sealed class PrismDramaActor : IDisposable
        {
            public struct SeqEntry
            {
                public AnimationClip clip;
                public float startTime;
                public float endTime;
                public float fadeIn;
                public float offset;
                public bool loop;
            }

            public readonly GameObject go;
            public readonly PrismExpressionAndMouthDriver driver;
            public readonly Transform dressNeck, dressHead, eyeHead, eyeL, eyeR;
            public readonly Transform[] bodyBones;
            readonly PlayableGraph graph;
            readonly AnimationMixerPlayable mixer;
            readonly AnimationClipPlayable[] clipPlayables;
            readonly Avatar avatar;
            readonly SeqEntry[] seq;
            readonly List<SpringChain> springs = new List<SpringChain>();
            readonly Vector3 dressHeadRestFwd, dressHeadRestUp, eyeRestFwdInHead, eyeRestUpInHead;
            readonly Quaternion eyeLRestLocal, eyeRRestLocal;
            float curNeckYaw, curNeckPitch, curEyeYaw, curEyePitch;

            public PrismDramaActor(GameObject root, SeqEntry[] sequence)
            {
                go = root;
                seq = sequence;
                driver = go.GetComponent<PrismExpressionAndMouthDriver>();
                var dressRoot = go.transform.GetChild(0).gameObject;
                bodyBones = dressRoot.GetComponentsInChildren<Transform>(true);
                dressNeck = bodyBones.FirstOrDefault(t => t.name.Equals("Neck", StringComparison.Ordinal));
                dressHead = bodyBones.FirstOrDefault(t => t.name.Equals("Head", StringComparison.Ordinal));

                var allTransforms = go.GetComponentsInChildren<Transform>(true);
                eyeL = allTransforms.FirstOrDefault(t => t.name.Equals("EYE_L", StringComparison.OrdinalIgnoreCase));
                eyeR = allTransforms.FirstOrDefault(t => t.name.Equals("EYE_R", StringComparison.OrdinalIgnoreCase));
                eyeHead = eyeL ? eyeL.parent : dressHead;

                if (dressHead)
                {
                    dressHeadRestFwd = dressHead.InverseTransformDirection(Vector3.forward);
                    dressHeadRestUp  = dressHead.InverseTransformDirection(Vector3.up);
                }
                if (eyeHead && eyeL && eyeR)
                {
                    eyeRestFwdInHead = eyeHead.InverseTransformDirection(Vector3.forward);
                    eyeRestUpInHead  = eyeHead.InverseTransformDirection(Vector3.up);
                    eyeLRestLocal = eyeL.localRotation;
                    eyeRRestLocal = eyeR.localRotation;
                }

                // Collect secondary spring chains (HAIR_*, Skirt_*, Necktie_*) starting at depth roots (*0)
                foreach (var t in allTransforms)
                {
                    string n = t.name;
                    bool isHair = n.StartsWith("HAIR_", StringComparison.Ordinal) && n.EndsWith("0", StringComparison.Ordinal);
                    bool isSkirt = n.StartsWith("Skirt_", StringComparison.Ordinal) && n.EndsWith("0", StringComparison.Ordinal);
                    bool isTie = n.StartsWith("Necktie_", StringComparison.Ordinal) && n.EndsWith("0", StringComparison.Ordinal);
                    if (!isHair && !isSkirt && !isTie) continue;

                    var chain = new List<Transform> { t };
                    Transform cur = t;
                    while (cur.childCount > 0)
                    {
                        Transform next = cur.GetChild(0);
                        chain.Add(next);
                        cur = next;
                    }
                    if (chain.Count >= 2)
                    {
                        float stiff = isHair ? 180f : (isSkirt ? 210f : 230f);
                        float damp  = isHair ? 0.84f : 0.80f;
                        float grav  = isHair ? 1.4f : 1.8f;
                        float maxA  = isHair ? 14f : 16f;
                        springs.Add(new SpringChain(chain.ToArray(), stiff, damp, grav, maxA));
                    }
                }

                var anim = dressRoot.GetComponent<Animator>() ?? dressRoot.AddComponent<Animator>();
                avatar = BuildPrismHumanoidAvatar(dressRoot);
                anim.avatar = avatar;
                anim.applyRootMotion = false;
                graph = PlayableGraph.Create("PRISM_Drama_" + go.name);
                var outp = AnimationPlayableOutput.Create(graph, "Anim", anim);
                mixer = AnimationMixerPlayable.Create(graph, seq.Length);
                clipPlayables = new AnimationClipPlayable[seq.Length];
                for (int i = 0; i < seq.Length; i++)
                {
                    clipPlayables[i] = AnimationClipPlayable.Create(graph, seq[i].clip);
                    clipPlayables[i].SetApplyFootIK(true);
                    graph.Connect(clipPlayables[i], 0, mixer, i);
                    mixer.SetInputWeight(i, i == 0 ? 1f : 0f);
                }
                outp.SetSourcePlayable(mixer);
                graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
            }

            public Vector3 EyeCenterWorld =>
                (eyeL && eyeR) ? 0.5f * (eyeL.position + eyeR.position)
                : (dressHead ? dressHead.position + Vector3.up * 0.08f : go.transform.position + Vector3.up * 1.42f);

            public void Evaluate(float t, float dt, Vector3 neckLookWorld, float neckWeight, float addPitchDeg, float addYawDeg, float addRollDeg, Vector3 eyeLookWorld, float eyeWeight)
            {
                // Layer 1: In -> Loop -> Out official body clip state sequence
                float wSum = 0f;
                float[] w = new float[seq.Length];
                for (int i = 0; i < seq.Length; i++)
                {
                    var s = seq[i];
                    float localT = t - s.startTime;
                    if (localT < 0f || (i < seq.Length - 1 && t > seq[i + 1].startTime + Mathf.Max(seq[i + 1].fadeIn, 0.01f) + 0.05f))
                    {
                        w[i] = 0f;
                        continue;
                    }
                    float enter = s.fadeIn > 1e-4f ? Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(localT / s.fadeIn)) : 1f;
                    float exit = 1f;
                    if (i < seq.Length - 1 && t >= seq[i + 1].startTime)
                    {
                        float nextFade = Mathf.Max(seq[i + 1].fadeIn, 0.01f);
                        exit = 1f - Mathf.SmoothStep(0f, 1f, Mathf.Clamp01((t - seq[i + 1].startTime) / nextFade));
                    }
                    w[i] = enter * exit;
                    wSum += w[i];

                    float clipT = localT + s.offset;
                    float dur = Mathf.Max(s.clip.length, 0.01f);
                    clipPlayables[i].SetTime(s.loop ? (clipT % dur) : Mathf.Clamp(clipT, 0f, dur - 0.001f));
                }
                if (wSum < 1e-4f) { w[0] = 1f; wSum = 1f; }
                for (int i = 0; i < seq.Length; i++) mixer.SetInputWeight(i, w[i] / wSum);

                foreach (var sp in springs) sp.ResetToRest();
                graph.Evaluate(0f);

                // Layer 2 & 4: Neck IK + faceact procedural 3-axis head motion (35% Neck / 65% Head)
                if (dressHead && dressNeck)
                {
                    Vector3 curFwd = dressHead.TransformDirection(dressHeadRestFwd).normalized;
                    Vector3 curUp  = dressHead.TransformDirection(dressHeadRestUp).normalized;
                    Vector3 curRight = Vector3.Cross(curUp, curFwd).normalized;

                    Vector3 targetDir = (neckLookWorld - EyeCenterWorld).normalized;
                    Vector3 fwdHoriz = Vector3.ProjectOnPlane(curFwd, Vector3.up).normalized;
                    Vector3 tgtHoriz = Vector3.ProjectOnPlane(targetDir, Vector3.up).normalized;
                    float rawYaw = (fwdHoriz.sqrMagnitude > 1e-4f && tgtHoriz.sqrMagnitude > 1e-4f)
                        ? Mathf.Clamp(Vector3.SignedAngle(fwdHoriz, tgtHoriz, Vector3.up), -26f, 26f) : 0f;
                    float tgtElev = Mathf.Asin(Mathf.Clamp(targetDir.y, -0.95f, 0.95f)) * Mathf.Rad2Deg;
                    float fwdElev = Mathf.Asin(Mathf.Clamp(curFwd.y, -0.95f, 0.95f)) * Mathf.Rad2Deg;
                    float rawPitch = Mathf.Clamp(-(tgtElev - fwdElev), -9f, 9f);

                    float targetYaw   = rawYaw * neckWeight + addYawDeg;
                    float targetPitch = rawPitch * neckWeight + addPitchDeg;
                    float alpha = 1f - Mathf.Exp(-8f * dt);
                    curNeckYaw   = Mathf.Lerp(curNeckYaw, targetYaw, alpha);
                    curNeckPitch = Mathf.Lerp(curNeckPitch, targetPitch, alpha);

                    Quaternion neckDelta = Quaternion.AngleAxis(curNeckYaw * 0.35f, Vector3.up) * Quaternion.AngleAxis(curNeckPitch * 0.35f, curRight);
                    dressNeck.rotation = neckDelta * dressNeck.rotation;

                    Vector3 headUpNow = dressHead.TransformDirection(dressHeadRestUp).normalized;
                    Vector3 headFwdNow = dressHead.TransformDirection(dressHeadRestFwd).normalized;
                    Vector3 headRightNow = Vector3.Cross(headUpNow, headFwdNow).normalized;
                    Quaternion headDelta = Quaternion.AngleAxis(curNeckYaw * 0.65f, Vector3.up)
                                         * Quaternion.AngleAxis(curNeckPitch * 0.65f, headRightNow)
                                         * Quaternion.AngleAxis(addRollDeg, headFwdNow);
                    dressHead.rotation = headDelta * dressHead.rotation;
                }

                // Propagate ParentConstraints so face_boneGp/Head & HAIR follow Dress Head before Eye & Spring steps
                if (driver) driver.ApplyTwistBones();
                foreach (var pc in go.GetComponentsInChildren<ParentConstraint>(true))
                {
                    if (pc.sourceCount == 0) continue;
                    var src = pc.GetSource(0).sourceTransform;
                    if (!src) continue;
                    pc.transform.position = src.TransformPoint(pc.GetTranslationOffset(0));
                    pc.transform.rotation = src.rotation * Quaternion.Euler(pc.GetRotationOffset(0));
                }

                // Layer 3: Eye LookAt (EYE_L & EYE_R bone convergence inside Head space, clamped +/-12 deg yaw, +/-7 deg pitch)
                if (eyeHead && eyeL && eyeR)
                {
                    Vector3 eFwd   = eyeHead.TransformDirection(eyeRestFwdInHead).normalized;
                    Vector3 eUp    = eyeHead.TransformDirection(eyeRestUpInHead).normalized;
                    Vector3 eRight = Vector3.Cross(eUp, eFwd).normalized;
                    Vector3 lookDir = (eyeLookWorld - EyeCenterWorld).normalized;

                    Vector3 eFwdH = Vector3.ProjectOnPlane(eFwd, eUp).normalized;
                    Vector3 dirH  = Vector3.ProjectOnPlane(lookDir, eUp).normalized;
                    float rawEYaw = (eFwdH.sqrMagnitude > 1e-4f && dirH.sqrMagnitude > 1e-4f)
                        ? Mathf.Clamp(Vector3.SignedAngle(eFwdH, dirH, eUp), -12f, 12f) : 0f;
                    Vector3 yawedFwd = Quaternion.AngleAxis(rawEYaw, eUp) * eFwd;
                    float rawEPitch = Mathf.Clamp(Vector3.SignedAngle(yawedFwd, lookDir, eRight), -7f, 7f);

                    float eAlpha = 1f - Mathf.Exp(-18f * dt);
                    curEyeYaw   = Mathf.Lerp(curEyeYaw,   rawEYaw * eyeWeight,   eAlpha);
                    curEyePitch = Mathf.Lerp(curEyePitch, rawEPitch * eyeWeight, eAlpha);

                    Quaternion eyeWorldDelta = Quaternion.AngleAxis(curEyePitch, eRight) * Quaternion.AngleAxis(curEyeYaw, eUp);
                    eyeL.rotation = eyeWorldDelta * (eyeHead.rotation * eyeLRestLocal);
                    eyeR.rotation = eyeWorldDelta * (eyeHead.rotation * eyeRRestLocal);
                }

                // Layer 6: Hair, Skirt & Necktie damped spring physics
                foreach (var sp in springs) sp.Step(dt);

                // Flush all SkinnedMeshRenderers so updated head, eyeballs, hair, and skirt skin cleanly
                foreach (var smr in go.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                {
                    if (!smr.gameObject.activeInHierarchy) continue;
                    smr.quality = SkinQuality.Bone4;
                    smr.enabled = false;
                    smr.enabled = true;
                }
            }

            public void Dispose()
            {
                if (graph.IsValid()) graph.Destroy();
                if (avatar) UnityEngine.Object.DestroyImmediate(avatar);
                if (go) UnityEngine.Object.DestroyImmediate(go);
            }
        }

        [MenuItem("PRISM/Render Official Drama 4K60 Video")]
        public static void RenderOfficialDrama4K60()
        {
            string rawPath = @"D:\283_World\_review_packs\multi_audit_pack_v1\video_4k60.rgba";
            if (File.Exists(rawPath)) File.Delete(rawPath);

            PrismCharacterAssemblerEditor.Benchmark();
            var globals = UnityEngine.Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            var benchDriver = UnityEngine.Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            var cam = Camera.main ?? UnityEngine.Object.FindFirstObjectByType<Camera>();
            if (!globals || !benchDriver || !cam)
                throw new InvalidOperationException("Benchmark scene missing GlobalManager, Driver, or Camera.");

            globals.selfShadows = true;
            globals.shadowFilter = 2;
            globals.receiverNormalBias = 0.025f;
            globals.receiverDepthBias = 0.020f;
            globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
            UnityEngine.Object.DestroyImmediate(benchDriver.gameObject);

            var office = GameObject.Find("dioramabackground_0001_0101");
            Transform pdeskNode = office ? office.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name.Equals("Office_pdesk", StringComparison.OrdinalIgnoreCase)) : null;
            bool pdeskWasActive = pdeskNode && pdeskNode.gameObject.activeSelf;
            if (pdeskNode) pdeskNode.gameObject.SetActive(false);

            const string cacheDir = @"D:\SCSPDownloader\SCSPDownloader\.scsp-cache";
            var bundles = new List<AssetBundle>();
            AnimationClip LoadClip(string hash)
            {
                string bp = Path.Combine(cacheDir, hash);
                byte[] hdr = new byte[64];
                using (var fs = File.OpenRead(bp)) fs.Read(hdr, 0, hdr.Length);
                int off = System.Text.Encoding.ASCII.GetString(hdr).IndexOf("UnityFS\0", StringComparison.Ordinal);
                var b = AssetBundle.LoadFromFile(bp, 0u, (ulong)off);
                bundles.Add(b);
                return b.LoadAllAssets<AnimationClip>().First();
            }

            // Load official In -> Loop -> Out body animation chains
            var fuyukoSeq = new[]
            {
                new PrismDramaActor.SeqEntry { clip = LoadClip("AGNNWASQTRMQMBBTFPYI2WGSSA"), startTime = 0.00f, fadeIn = 0.00f, offset = 0.00f, loop = true }, // wait06_lp
                new PrismDramaActor.SeqEntry { clip = LoadClip("LIJERZCIZDX4YSCT5D2D4TDLEI"), startTime = 1.00f, fadeIn = 0.30f, offset = 0.00f, loop = false }, // wavehands01_in
                new PrismDramaActor.SeqEntry { clip = LoadClip("DWJ4E7OILPFHKVC52U5XTCHV4E"), startTime = 2.00f, fadeIn = 0.20f, offset = 0.00f, loop = true }, // wavehands01_lp
                new PrismDramaActor.SeqEntry { clip = LoadClip("LTTGPS3B4K2OFMKT25G4WHFPSE"), startTime = 3.00f, fadeIn = 0.20f, offset = 0.00f, loop = false }, // wavehands01_out
                new PrismDramaActor.SeqEntry { clip = LoadClip("AGNNWASQTRMQMBBTFPYI2WGSSA"), startTime = 3.90f, fadeIn = 0.25f, offset = 0.00f, loop = true }, // wait06_lp
                new PrismDramaActor.SeqEntry { clip = LoadClip("GTM5NFJPKYCQVFJBNJ7FJEKSFA"), startTime = 4.45f, fadeIn = 0.30f, offset = 0.00f, loop = false }, // motion18_happy_in
                new PrismDramaActor.SeqEntry { clip = LoadClip("LP56B7TIIUTLQ37K5SCF2SOUNM"), startTime = 5.75f, fadeIn = 0.20f, offset = 0.00f, loop = true }, // motion18_happy_loop
                new PrismDramaActor.SeqEntry { clip = LoadClip("5ZCLAJEQZDWXCBMPJMTKLREGRM"), startTime = 6.95f, fadeIn = 0.20f, offset = 0.00f, loop = false }, // motion18_happy_out
            };
            var toruSeq = new[]
            {
                new PrismDramaActor.SeqEntry { clip = LoadClip("DCL36ZGFGLBNLA4OUGP7V52ORU"), startTime = 0.00f, fadeIn = 0.00f, offset = 2.75f, loop = false }, // walk_frontstop01 (stops ~2.22s)
                new PrismDramaActor.SeqEntry { clip = LoadClip("IHQYRJ4TU3MHUEZBRD5BHRRCGQ"), startTime = 2.18f, fadeIn = 0.35f, offset = 0.00f, loop = true }, // motion20_wait_a_lp
                new PrismDramaActor.SeqEntry { clip = LoadClip("B5FVVI2RML3N6LXIDB7H52XPVE"), startTime = 3.55f, fadeIn = 0.30f, offset = 0.00f, loop = false }, // motion20_happy_in
                new PrismDramaActor.SeqEntry { clip = LoadClip("BPWOMQ4XAR4HV7LQX3C5FMBZLI"), startTime = 4.85f, fadeIn = 0.20f, offset = 0.00f, loop = true }, // motion20_happy_loop
                new PrismDramaActor.SeqEntry { clip = LoadClip("FPQPKEPEHTS3QLCH7DBTDCLFN4"), startTime = 6.15f, fadeIn = 0.20f, offset = 0.00f, loop = false }, // motion20_happy_out
                new PrismDramaActor.SeqEntry { clip = LoadClip("QFRO632Q574LBJDU6WN6SXXGD4"), startTime = 7.25f, fadeIn = 0.25f, offset = 0.00f, loop = true }, // wait01_lp
            };

            // Assemble both in identity pose first so eye & head rest axes match +Z forward cleanly
            var fuyukoGo = PrismCharacterAssemblerEditor.Assemble(18, 718001, null, null, null);
            var toruGo   = PrismCharacterAssemblerEditor.Assemble(20, 20032, null, null, null);
            var fActor = new PrismDramaActor(fuyukoGo, fuyukoSeq);
            var tActor = new PrismDramaActor(toruGo,   toruSeq);

            // Place on open floor / rug aisle completely clear of sofa (no fake root turntable rotation!)
            fuyukoGo.transform.SetPositionAndRotation(new Vector3(0.76f, 0f, 0.08f), Quaternion.Euler(0f, -26f, 0f));
            toruGo.transform.SetPositionAndRotation(new Vector3(-0.18f, 0f, 0.24f), Quaternion.Euler(0f, 52f, 0f));
            if (fActor.driver) PumpDriver(fActor.driver, 5);
            if (tActor.driver) PumpDriver(tActor.driver, 5);

            // Fixed static medium shot framing the 283 Office living room cleanly
            AimCamera(cam, new Vector3(0.32f, 1.12f, 2.75f), new Vector3(0.32f, 0.90f, -0.05f), 43f);

            const int W = 3840, H = 2160, fps = 60, totalFrames = 480; // 8.0s 4K60
            const float dt = 1f / fps;
            var desc = new RenderTextureDescriptor(W, H, GraphicsFormat.R8G8B8A8_UNorm, GraphicsFormat.D32_SFloat_S8_UInt)
            { msaaSamples = 1, useMipMap = false, autoGenerateMips = false, sRGB = false };
            var rt = new RenderTexture(desc);
            rt.Create();
            var tex = new Texture2D(W, H, TextureFormat.RGBA32, false, false);
            var prevTarget = cam.targetTexture;
            var prevActive = RenderTexture.active;

            // Official faceact_00 timings (00_Blink = 0.33s, 00_Yes nod = -14 deg over 0.75s, 00_TalkingA micro-sway, 00_SmileIn/Out full 1.0)
            float OfficialBlink(float t, float center)
            {
                float u = t - center;
                if (u < -0.15f || u > 0.18f) return 0f;
                return u < 0f ? Mathf.SmoothStep(0f, 1f, (u + 0.15f) / 0.15f) : Mathf.SmoothStep(1f, 0f, u / 0.18f);
            }
            float FullSmilePulse(float t, float tIn, float tOut, float ramp = 0.25f)
            {
                if (t < tIn || t > tOut + ramp) return 0f;
                if (t < tIn + ramp) return Mathf.SmoothStep(0f, 1f, (t - tIn) / ramp);
                if (t > tOut) return 1f - Mathf.SmoothStep(0f, 1f, (t - tOut) / ramp);
                return 1f;
            }
            float NodPitch(float t, float start)
            {
                float u = t - start;
                if (u < 0f || u > 0.75f) return 0f;
                return u < 0.24f ? -13f * Mathf.SmoothStep(0f, 1f, u / 0.24f) : -13f * (1f - Mathf.SmoothStep(0f, 1f, (u - 0.24f) / 0.51f));
            }
            (float a, float i, float u, float e, float o) SpeechVowels(float t, float t0, float t1)
            {
                if (t < t0 || t > t1) return (0, 0, 0, 0, 0);
                float env = Mathf.SmoothStep(0f, 1f, Mathf.Clamp01((t - t0) / 0.15f)) * (1f - Mathf.SmoothStep(0f, 1f, Mathf.Clamp01((t - (t1 - 0.15f)) / 0.15f)));
                float pause = Mathf.Clamp01(Mathf.Sin(t * 2.7f) + 0.65f);
                float amp = env * pause * 0.62f;
                float s = t * 9.5f;
                float wa = Mathf.Max(0f, Mathf.Sin(s)) * amp;
                float wi = Mathf.Max(0f, Mathf.Sin(s + 2.1f)) * amp * 0.65f;
                float wo = Mathf.Max(0f, Mathf.Sin(s + 4.2f)) * amp * 0.75f;
                return (wa, wi, 0f, 0f, wo);
            }

            try
            {
                using (var fs = new FileStream(rawPath, FileMode.Create, FileAccess.Write, FileShare.None, 1 << 20))
                {
                    for (int f = 0; f < totalFrames; f++)
                    {
                        float t = f / (float)fps;

                        // Partner gaze positions
                        Vector3 camEyeTarget = cam.transform.position - Vector3.up * 0.05f;
                        Vector3 fEyePos = fActor.EyeCenterWorld;
                        Vector3 tEyePos = tActor.EyeCenterWorld;

                        // TalkingA 3-axis breathing micro-sway when speaking
                        bool fSpeaking = (t > 1.35f && t < 3.10f) || (t > 5.05f && t < 7.20f);
                        float fSpeakGain = fSpeaking ? 1f : 0.25f;
                        float fPitch = 3.2f * Mathf.Sin(t * 2.2f) * fSpeakGain;
                        float fYaw   = 2.0f * Mathf.Sin(t * 1.6f + 0.7f) * fSpeakGain;
                        float fRoll  = 3.4f * Mathf.Sin(t * 1.4f + 1.5f) * fSpeakGain;

                        bool tSpeaking = (t > 3.25f && t < 4.95f);
                        float tSpeakGain = tSpeaking ? 1f : 0.25f;
                        float tPitch = NodPitch(t, 2.55f) + 2.6f * Mathf.Sin(t * 2.0f + 1.1f) * tSpeakGain;
                        float tYaw   = 1.8f * Mathf.Sin(t * 1.5f + 2.1f) * tSpeakGain;
                        float tRoll  = 2.6f * Mathf.Sin(t * 1.3f + 0.4f) * tSpeakGain;

                        // Gaze leads head (eyeTarget starts earlier than neckIK, glance to camera briefly at start/end)
                        Vector3 fGaze = tEyePos;
                        Vector3 tGaze = (t > 7.25f) ? Vector3.Lerp(fEyePos, camEyeTarget, Mathf.SmoothStep(0f, 1f, (t - 7.25f) / 0.55f)) : fEyePos;
                        float fNeckW = Mathf.SmoothStep(0f, 1f, Mathf.Clamp01((t - 0.15f) / 0.90f));
                        float tNeckW = Mathf.SmoothStep(0f, 1f, Mathf.Clamp01((t - 1.45f) / 1.00f));

                        fActor.Evaluate(t, dt, tEyePos, fNeckW, fPitch, fYaw, fRoll, fGaze, 1.0f);
                        tActor.Evaluate(t, dt, fEyePos, tNeckW, tPitch, tYaw, tRoll, tGaze, 1.0f);

                        // Layer 5: Crisp open eyes (eye_smile = 0.0 default) + fast 0.33s blinks + clean full 1.0 happy smile peaks + paired eyebrows
                        float fBlink = Mathf.Max(OfficialBlink(t, 0.90f), Mathf.Max(OfficialBlink(t, 4.10f), OfficialBlink(t, 7.15f)));
                        float fSmile = Mathf.Max(FullSmilePulse(t, 1.80f, 2.75f, 0.22f), FullSmilePulse(t, 5.45f, 6.45f, 0.22f));
                        var fExpr = new Dictionary<string, float>
                        {
                            { "eye_L_smile", fSmile }, { "eye_R_smile", fSmile },
                            { "eyebrow_L_up", 0.22f * fSmile }, { "eyebrow_R_up", 0.22f * fSmile }
                        };
                        fActor.driver.SetExpression(fExpr, false);
                        fActor.driver.SetWink(fBlink, fBlink);
                        var fv = t < 3.10f ? SpeechVowels(t, 1.40f, 2.95f) : SpeechVowels(t, 5.05f, 7.15f);
                        fActor.driver.SetVowels(fv.a, fv.i, fv.u, fv.e, fv.o);

                        float tBlink = Mathf.Max(OfficialBlink(t, 0.55f), Mathf.Max(OfficialBlink(t, 2.68f), OfficialBlink(t, 6.50f)));
                        float tSmile = FullSmilePulse(t, 4.45f, 5.55f, 0.24f);
                        var tExpr = new Dictionary<string, float>
                        {
                            { "eye_L_smile", tSmile }, { "eye_R_smile", tSmile },
                            { "eyebrow_L_up", 0.20f * tSmile }, { "eyebrow_R_up", 0.20f * tSmile }
                        };
                        tActor.driver.SetExpression(tExpr, false);
                        tActor.driver.SetWink(tBlink, tBlink);
                        var tv = SpeechVowels(t, 3.25f, 4.90f);
                        tActor.driver.SetVowels(tv.a, tv.i, tv.u, tv.e, tv.o);

                        PumpDriver(fActor.driver, 2);
                        PumpDriver(tActor.driver, 2);

                        cam.targetTexture = rt;
                        cam.Render();
                        RenderTexture.active = rt;
                        tex.ReadPixels(new Rect(0, 0, W, H), 0, 0);
                        tex.Apply(false, false);
                        byte[] raw = tex.GetRawTextureData();
                        fs.Write(raw, 0, raw.Length);
                    }
                }
                Debug.Log($"[PRISM OfficialDrama4K60] Streamed {totalFrames} frames -> {rawPath}");
            }
            finally
            {
                cam.targetTexture = prevTarget;
                RenderTexture.active = prevActive;
                rt.Release();
                UnityEngine.Object.DestroyImmediate(rt);
                UnityEngine.Object.DestroyImmediate(tex);
                fActor.Dispose();
                tActor.Dispose();
                if (pdeskNode) pdeskNode.gameObject.SetActive(pdeskWasActive);
                foreach (var b in bundles) if (b) b.Unload(true);
            }
        }

        // Replaced by RenderOfficialDrama4K60 above.
    }
}
