using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using Prism283.GamePack;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Rendering.Universal;
using Debug = UnityEngine.Debug;
using Object = UnityEngine.Object;

namespace Prism283.Editor
{
    /// <summary>
    /// Step A2 (P0 + P2 + P3) Unity verification & comparison capture runner.
    /// Drives actors exclusively via lightweight DramaTimeline v2.0 (~20KB, zero perFrame)
    /// through PrismDirectorRuntime + PlayableGraph(ApplyFootIK=true, 0.17s CrossFade)
    /// + 5-channel PrismExpressionAndMouthDriver + SCSP telephoto DramaCameraMicroMove
    /// + read-only Dialogue B PrismClothAndColliderDriver swayReset hook.
    /// </summary>
    public static class PrismDramaStep4RunnerEditor
    {
        const string CacheDir = @"D:\SCSPDownloader\SCSPDownloader\.scsp-cache";
        const string ScenePath = "Assets/_PRISM/Generated/Fuyuko18AKZN_Office0010.unity";
        static readonly string RootDir = Path.GetFullPath(Application.dataPath + "/../..");
        static readonly string SamplesDir = Path.Combine(RootDir, "tools/prism_drama_compiler/samples_out");
        static readonly string OutBaseDir = Path.Combine(RootDir, "_review_packs/drama_step4_v2_replay");

        static object Gate(string name, params object[] args)
        {
            var m = typeof(PrismGateC1VerifierEditor).GetMethod(name, BindingFlags.NonPublic | BindingFlags.Static)
                ?? throw new MissingMethodException(name);
            return m.Invoke(null, args);
        }

        static GameObject SpawnInitializedPrefab(string assetPath, int charaId, int costumeSetId, bool forceAssemble = false)
        {
            var prefab = forceAssemble ? null : AssetDatabase.LoadAssetAtPath<GameObject>(assetPath);
            bool hasCloth = !forceAssemble && prefab != null && prefab.GetComponentInChildren<PrismClothAndColliderDriver>(true) != null;
            GameObject go;
            if ((!hasCloth || forceAssemble) && charaId > 0 && costumeSetId > 0)
            {
                // Read-only invocation of Dialogue B's official Assembler to ensure PrismClothAndColliderDriver is attached!
                go = PrismCharacterAssemblerEditor.Assemble(charaId, costumeSetId, null, null, null);
                foreach (var smr in go.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                {
                    if (!smr.sharedMesh) continue;
                    var so = new SerializedObject(smr);
                    var weights = so.FindProperty("m_BlendShapeWeights");
                    int count = smr.sharedMesh.blendShapeCount;
                    if (weights.arraySize >= count) continue;
                    int prev = weights.arraySize;
                    weights.arraySize = count;
                    for (int j = prev; j < count; j++) weights.GetArrayElementAtIndex(j).floatValue = 0f;
                    so.ApplyModifiedPropertiesWithoutUndo();
                }
                go.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
                return go;
            }
            if (!prefab) throw new IOException("Missing character prefab: " + assetPath);
            var holder = new GameObject("Step4InitHolder");
            holder.SetActive(false);
            try
            {
                go = Object.Instantiate(prefab, holder.transform, false);
                foreach (var smr in go.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                {
                    if (!smr.sharedMesh) continue;
                    var so = new SerializedObject(smr);
                    var weights = so.FindProperty("m_BlendShapeWeights");
                    int count = smr.sharedMesh.blendShapeCount;
                    if (weights.arraySize >= count) continue;
                    int prev = weights.arraySize;
                    weights.arraySize = count;
                    for (int j = prev; j < count; j++) weights.GetArrayElementAtIndex(j).floatValue = 0f;
                    so.ApplyModifiedPropertiesWithoutUndo();
                }
                go.transform.SetParent(null, false);
            }
            finally { Object.DestroyImmediate(holder); }
            go.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
            return go;
        }

        static AssetBundle LoadUnityFsBundle(string hash)
        {
            string path = Path.Combine(CacheDir, hash);
            if (!File.Exists(path)) throw new FileNotFoundException("Missing SCSP cache bundle: " + path);
            using var fs = File.OpenRead(path);
            var header = new byte[128];
            int n = fs.Read(header, 0, header.Length);
            int offset = Encoding.ASCII.GetString(header, 0, n).IndexOf("UnityFS\0", StringComparison.Ordinal);
            if (offset < 0) throw new InvalidDataException("No UnityFS header in " + path);
            return AssetBundle.LoadFromFile(path, 0u, (ulong)offset)
                ?? throw new IOException("AssetBundle.LoadFromFile failed: " + path);
        }

        public static void BatchStep4ReplayStandingV2()
        {
            Directory.CreateDirectory(OutBaseDir);
            ReplayTimelineV2(
                Path.Combine(SamplesDir, "sample_standing_timeline_v2.json"),
                "sample_standing_v2",
                new[] { 0, 120, 210, 255, 470, 620 }
            );
            Debug.Log("[Drama Step 4 V2] REPLAY_STANDING_V2_COMPLETE");
        }

        public static void BatchStep4SwimsuitDialogue4K60()
        {
            string outDir = Path.Combine(RootDir, "blender/renders/v42_video_archive/02_drama_4k60");
            Directory.CreateDirectory(outDir);
            ReplayTimelineV2HighRes(
                Path.Combine(SamplesDir, "swimsuit_office_25s_timeline_v2.json"),
                outDir,
                "swimsuit_office_clean_25s_4K60",
                width: 3840,
                height: 2160,
                fps: 60,
                enableDialogueBox: false,
                keyFrames: new[] { 30, 290, 540, 860, 1200, 1420 }
            );
            Debug.Log("[Drama Step 4 4K60] SWIMSUIT_DIALOGUE_4K60_COMPLETE");
        }

        public static void BatchStep4NichikaEasterEgg4K60()
        {
            const string FfmpegExe = @"D:\MOZA Pit House\bin\ffmpeg.exe";
            const string SitClipName = "chara_initial_sitwait01_lp";
            const string SitClipHash = "3PVY6FGHXDU2FOLL44HQHYMQCI";
            // Use peacew1_02_lp (symmetric upright V-sign fingers on both hands!)
            const string PeaceClipName = "chara_initial_peacew1_02_lp";
            const string PeaceClipHash = "J5DMG2EZUBRM4UU52C77V3GJNQ";
            const int Width = 3840;
            const int Height = 2160;
            const int Fps = 60;

            string lipPath = Path.Combine(SamplesDir, "nichika_easter_egg_lipsync.json");
            if (!File.Exists(lipPath)) throw new FileNotFoundException("Missing lipsync JSON: " + lipPath);
            var lipJson = JObject.Parse(File.ReadAllText(lipPath, Encoding.UTF8));
            var lipFrames = (JArray)lipJson["frames"];
            int duration = lipFrames.Count;

            string outDir = Path.Combine(RootDir, "blender/renders/v42_video_archive/02_drama_4k60");
            string keysDir = Path.Combine(outDir, "nichika_pdesk_easter_egg_4K60_keyframes");
            Directory.CreateDirectory(outDir);
            Directory.CreateDirectory(keysDir);
            string silentMp4 = Path.Combine(outDir, "nichika_pdesk_easter_egg_silent_4K60.mp4");

            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var bench = Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            if (bench) bench.gameObject.SetActive(false);
            var cam = Camera.main;
            var office = GameObject.Find("DioramaBackground_0001_0101");
            if (!cam || !office) throw new InvalidOperationException("Missing main camera or office scene");

            var origCamPos = cam.transform.position;
            var origCamRot = cam.transform.rotation;
            float origCamFov = cam.fieldOfView;
            float origCamNear = cam.nearClipPlane;
            float origCamFar = cam.farClipPlane;

            // Keep Producer's desk & chair VISIBLE!
            Transform pdesk = office.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "Office_pdesk");
            bool pdeskOrig = pdesk && pdesk.gameObject.activeSelf;
            if (pdesk) pdesk.gameObject.SetActive(true);

            var chairMr = office.GetComponentsInChildren<Renderer>(true).FirstOrDefault(r => r.name == "Pdesk_chair");
            Bounds chairBounds = chairMr ? chairMr.bounds : new Bounds(new Vector3(0.504f, 0.55f, 3.083f), new Vector3(0.74f, 1.10f, 0.54f));
            Debug.Log($"[Nichika EasterEgg] Pdesk_chair bounds min={chairBounds.min} max={chairBounds.max} center={chairBounds.center}");

            AssetBundle bSit = null, bPeace = null;
            AvatarMask armFingerMask = null;
            GameObject nichikaGo = null;
            Avatar nichikaAvatar = null;
            PrismDramaCharacterRig rig = null;
            RenderTexture rtVid = null;
            Texture2D texVid = null;
            Process ffmpegProc = null;

            try
            {
                // Assemble Nichika (24) in 24015 【もちもちドラゴン着ぐるみ】(full dinosaur kigurumi + hood!)
                nichikaGo = SpawnInitializedPrefab("", 24, 24015, forceAssemble: true);
                var dress = nichikaGo.transform.GetChild(0);
                nichikaAvatar = (Avatar)Gate("BuildPrismHumanoidAvatar", dress.gameObject);
                rig = new PrismDramaCharacterRig(nichikaGo, nichikaAvatar);

                bSit = LoadUnityFsBundle(SitClipHash);
                var sitClip = bSit.LoadAllAssets<AnimationClip>().FirstOrDefault(c => c.name.Equals(SitClipName, StringComparison.OrdinalIgnoreCase))
                    ?? bSit.LoadAllAssets<AnimationClip>().First();

                bPeace = LoadUnityFsBundle(PeaceClipHash);
                var peaceClip = bPeace.LoadAllAssets<AnimationClip>().FirstOrDefault(c => c.name.Equals(PeaceClipName, StringComparison.OrdinalIgnoreCase))
                    ?? bPeace.LoadAllAssets<AnimationClip>().First();

                // Build a pure Arms + Fingers AvatarMask so Torso, Spine, Neck, and Head stay 100% upright seated!
                armFingerMask = new AvatarMask();
                for (int part = 0; part < (int)AvatarMaskBodyPart.LastBodyPart; part++)
                    armFingerMask.SetHumanoidBodyPartActive((AvatarMaskBodyPart)part, false);
                armFingerMask.SetHumanoidBodyPartActive(AvatarMaskBodyPart.LeftArm, true);
                armFingerMask.SetHumanoidBodyPartActive(AvatarMaskBodyPart.RightArm, true);
                armFingerMask.SetHumanoidBodyPartActive(AvatarMaskBodyPart.LeftFingers, true);
                armFingerMask.SetHumanoidBodyPartActive(AvatarMaskBodyPart.RightFingers, true);

                Debug.Log($"[Nichika EasterEgg] Loaded sit={sitClip.name}({sitClip.length:F2}s) peace={peaceClip.name}({peaceClip.length:F2}s) upright Arms+Fingers mask");
                rig.ConfigureTwoLayerMixer(sitClip, peaceClip, armFingerMask);

                // Sit straight & centered in Pdesk_chair facing straight forward (-Z)!
                Vector3 seatPos = new Vector3(chairBounds.center.x, 0.04f, chairBounds.center.z - 0.08f);
                rig.SetAnchorPose(seatPos, 180f);

                // Arm & finger bones for exact straight-forward outstretched double-peace pose
                Transform lUpper = rig.Animator.GetBoneTransform(HumanBodyBones.LeftUpperArm);
                Transform lLower = rig.Animator.GetBoneTransform(HumanBodyBones.LeftLowerArm);
                Transform lHand = rig.Animator.GetBoneTransform(HumanBodyBones.LeftHand);
                Transform lIdxP = rig.Animator.GetBoneTransform(HumanBodyBones.LeftIndexProximal);
                Transform lIdxD = rig.Animator.GetBoneTransform(HumanBodyBones.LeftIndexDistal)
                    ?? rig.Animator.GetBoneTransform(HumanBodyBones.LeftIndexIntermediate);
                Transform lMidD = rig.Animator.GetBoneTransform(HumanBodyBones.LeftMiddleDistal)
                    ?? rig.Animator.GetBoneTransform(HumanBodyBones.LeftMiddleIntermediate);
                Transform lLitP = rig.Animator.GetBoneTransform(HumanBodyBones.LeftLittleProximal);

                Transform rUpper = rig.Animator.GetBoneTransform(HumanBodyBones.RightUpperArm);
                Transform rLower = rig.Animator.GetBoneTransform(HumanBodyBones.RightLowerArm);
                Transform rHand = rig.Animator.GetBoneTransform(HumanBodyBones.RightHand);
                Transform rIdxP = rig.Animator.GetBoneTransform(HumanBodyBones.RightIndexProximal);
                Transform rIdxD = rig.Animator.GetBoneTransform(HumanBodyBones.RightIndexDistal)
                    ?? rig.Animator.GetBoneTransform(HumanBodyBones.RightIndexIntermediate);
                Transform rMidD = rig.Animator.GetBoneTransform(HumanBodyBones.RightMiddleDistal)
                    ?? rig.Animator.GetBoneTransform(HumanBodyBones.RightMiddleIntermediate);
                Transform rLitP = rig.Animator.GetBoneTransform(HumanBodyBones.RightLittleProximal);

                void AimStraightPeaceArm(
                    Transform upper, Transform lower, Transform hand,
                    Transform idxP, Transform idxD, Transform midD, Transform litP,
                    Vector3 targetUpperDir, Vector3 targetForeDir, Vector3 targetVUp, Vector3 targetIdxMinusLit)
                {
                    if (!upper || !lower || !hand) return;
                    // 1) Aim UpperArm straight forward-and-slightly-outward
                    Vector3 curU = (lower.position - upper.position).normalized;
                    if (curU.sqrMagnitude > 1e-4f)
                        upper.rotation = Quaternion.FromToRotation(curU, targetUpperDir.normalized) * upper.rotation;

                    // 2) Aim Forearm nearly straight forward (only tiny natural softness, no bent elbow!)
                    Vector3 curF = (hand.position - lower.position).normalized;
                    if (curF.sqrMagnitude > 1e-4f)
                        lower.rotation = Quaternion.FromToRotation(curF, targetForeDir.normalized) * lower.rotation;

                    // 3) Orient Hand so V-sign fingers point cleanly UP & slightly outward and PALM faces straight forward!
                    if (idxD && midD)
                    {
                        Vector3 vTip = (idxD.position + midD.position) * 0.5f;
                        Vector3 curV = (vTip - hand.position).normalized;
                        if (curV.sqrMagnitude > 1e-4f)
                            hand.rotation = Quaternion.FromToRotation(curV, targetVUp.normalized) * hand.rotation;
                    }
                    if (idxP && litP)
                    {
                        Vector3 axis = targetVUp.normalized;
                        Vector3 curAcross = Vector3.ProjectOnPlane(idxP.position - litP.position, axis);
                        Vector3 tgtAcross = Vector3.ProjectOnPlane(targetIdxMinusLit, axis);
                        if (curAcross.sqrMagnitude > 1e-5f && tgtAcross.sqrMagnitude > 1e-5f)
                        {
                            float twist = Vector3.SignedAngle(curAcross.normalized, tgtAcross.normalized, axis);
                            // Distribute gentle twist across forearm (35%) and wrist (65%) so sleeve never pinches!
                            Vector3 foreAxis = (hand.position - lower.position).normalized;
                            lower.rotation = Quaternion.AngleAxis(twist * 0.35f, foreAxis) * lower.rotation;
                            // Re-verify finger orientation after forearm twist
                            if (idxD && midD)
                            {
                                Vector3 vTip2 = (idxD.position + midD.position) * 0.5f;
                                Vector3 curV2 = (vTip2 - hand.position).normalized;
                                if (curV2.sqrMagnitude > 1e-4f)
                                    hand.rotation = Quaternion.FromToRotation(curV2, axis) * hand.rotation;
                            }
                            Vector3 curAcross2 = Vector3.ProjectOnPlane(idxP.position - litP.position, axis);
                            if (curAcross2.sqrMagnitude > 1e-5f)
                            {
                                float remTwist = Vector3.SignedAngle(curAcross2.normalized, tgtAcross.normalized, axis);
                                hand.rotation = Quaternion.AngleAxis(remTwist, axis) * hand.rotation;
                            }
                        }
                    }
                }

                void ApplyUprightStraightPeacePose(float tSec, float armBob, float headNodDeg, bool forceReskin, Vector3 lookTarget)
                {
                    double sitT = (tSec * 0.65) % Math.Max(0.1, sitClip.length);
                    // Hold steady mid-clip of peacew1_02_lp where both hands hold crisp open V-sign fingers
                    double peaceT = 0.50 * peaceClip.length;
                    rig.EvaluateTwoLayer(sitT, peaceT, 1.0f);

                    Vector3 fwd = rig.Root.transform.forward;  // (0, 0, -1) straight toward camera!
                    Vector3 right = rig.Root.transform.right;  // (-1, 0, 0) character's right (viewer's left)
                    Vector3 up = Vector3.up;

                    // Match reference photo: both arms extended STRAIGHT forward toward camera, splayed ~20 deg outward,
                    // held around chest/shoulder height, palms facing straight forward, V-fingers pointing upright!
                    float lift = 0.06f + armBob;
                    Vector3 lUpperDir = (fwd * 0.93f - right * 0.34f + up * (lift - 0.04f)).normalized;
                    Vector3 lForeDir  = (fwd * 0.94f - right * 0.28f + up * (lift + 0.05f)).normalized;
                    Vector3 lVUp      = (up * 0.95f - right * 0.24f + fwd * 0.14f).normalized;

                    Vector3 rUpperDir = (fwd * 0.93f + right * 0.34f + up * (lift - 0.04f)).normalized;
                    Vector3 rForeDir  = (fwd * 0.94f + right * 0.28f + up * (lift + 0.05f)).normalized;
                    Vector3 rVUp      = (up * 0.95f + right * 0.24f + fwd * 0.14f).normalized;

                    // Left hand palm forward => (Index - Little) points toward +right; Right hand palm forward => -right!
                    AimStraightPeaceArm(lUpper, lLower, lHand, lIdxP, lIdxD, lMidD, lLitP, lUpperDir, lForeDir, lVUp, right);
                    AimStraightPeaceArm(rUpper, rLower, rHand, rIdxP, rIdxD, rMidD, rLitP, rUpperDir, rForeDir, rVUp, -right);

                    // Upright straight head facing camera (zero sideways tilt, tiny expressive talk bob!)
                    rig.ApplyNeckHeadAndSync(0f, headNodDeg, 0f, forceReskin);

                    // Compute _IrisUV gaze lock onto camera lens (zero EYE_L/R bone rotation!)
                    Vector3 eyePos = rig.GetLiveEyeMidpointWorld();
                    Vector3 toCam = lookTarget - eyePos;
                    Vector3 localDir = rig.Head ? rig.Head.InverseTransformDirection(toCam) : rig.Root.transform.InverseTransformDirection(toCam);
                    float distXZ = Mathf.Max(1e-4f, Mathf.Sqrt(localDir.x * localDir.x + localDir.z * localDir.z));
                    float eyeYaw = Mathf.Clamp(Mathf.Atan2(localDir.x, localDir.z) * Mathf.Rad2Deg, -10f, 10f);
                    float eyePitch = Mathf.Clamp(-Mathf.Atan2(localDir.y, distXZ) * Mathf.Rad2Deg, -6f, 6f);
                    float du = Mathf.Clamp(rig.YawDegToDu * eyeYaw, -rig.MaxAbsDu, rig.MaxAbsDu);
                    float dv = Mathf.Clamp(rig.PitchDegToDv * eyePitch, -rig.MaxAbsDv, rig.MaxAbsDv);
                    float hlDu = (Mathf.Sin(tSec * 4.7f) * 0.6f + Mathf.Sin(tSec * 11.3f) * 0.4f) * 0.0014f;
                    float hlDv = (Mathf.Cos(tSec * 5.9f) * 0.6f + Mathf.Sin(tSec * 9.1f) * 0.4f) * 0.0012f;
                    rig.SetIrisUV(new Vector4(du, dv, du + hlDu, dv + hlDv), new Vector4(du, dv, du + hlDu, dv + hlDv));
                }

                // Warmup pose on frame 0 to inspect exact upright Head & outstretched Hand positions
                ApplyUprightStraightPeacePose(0f, 0f, 0f, true, new Vector3(0.504f, 1.18f, 1.10f));
                rig.TriggerClothSwayReset(20);
                Vector3 head0 = rig.Head.position;
                Vector3 hips0 = rig.Hips.position;
                Vector3 lh0 = lHand ? lHand.position : head0;
                Vector3 rh0 = rHand ? rHand.position : head0;
                Debug.Log($"[Nichika EasterEgg] Upright Frame0 live coords: hips={hips0} head={head0} LHand={lh0} RHand={rh0}");

                // Level frontal shot right in front of Producer's desk (desk only bottom ~12%, full torso + outstretched straight arms + hood!)
                Vector3 camPosStart = new Vector3(head0.x, head0.y - 0.02f, 1.08f);
                Vector3 camPosEnd   = new Vector3(head0.x, head0.y - 0.02f, 1.18f);
                Vector3 camAim      = new Vector3(head0.x, head0.y - 0.06f, head0.z);

                var desc = new RenderTextureDescriptor(Width, Height, GraphicsFormat.R8G8B8A8_UNorm, GraphicsFormat.D32_SFloat_S8_UInt)
                { msaaSamples = 1, useMipMap = false, autoGenerateMips = false, sRGB = false };
                rtVid = new RenderTexture(desc);
                rtVid.Create();
                texVid = new Texture2D(Width, Height, TextureFormat.RGBA32, false, false);
                var frameBytes = new byte[Width * Height * 4];

                var psi = new ProcessStartInfo
                {
                    FileName = FfmpegExe,
                    Arguments = $"-y -f rawvideo -pix_fmt rgba -s {Width}x{Height} -r {Fps} -i - -vf vflip -c:v h264_mf -b:v 45M -maxrate 65M -pix_fmt yuv420p -movflags +faststart \"{silentMp4}\"",
                    UseShellExecute = false,
                    RedirectStandardInput = true,
                    RedirectStandardError = true,
                    CreateNoWindow = true,
                };
                ffmpegProc = Process.Start(psi) ?? throw new IOException("Failed to start ffmpeg.exe");
                var ffmpegErr = new StringBuilder();
                ffmpegProc.ErrorDataReceived += (_, ev) => { if (ev.Data != null && ffmpegErr.Length < 4096) ffmpegErr.AppendLine(ev.Data); };
                ffmpegProc.BeginErrorReadLine();
                var pipeStream = ffmpegProc.StandardInput.BaseStream;

                var keySet = new HashSet<int> { 10, 30, 70, 105, 140, 175, 208 };

                for (int f = 0; f < duration; f++)
                {
                    float tSec = f / (float)Fps;
                    float u = f / (float)Math.Max(1, duration - 1);
                    float smoothU = u * u * (3f - 2f * u);

                    Vector3 cPos = Vector3.Lerp(camPosStart, camPosEnd, smoothU);
                    cam.transform.position = cPos;
                    cam.transform.rotation = Quaternion.LookRotation((camAim - cPos).normalized, Vector3.up);
                    cam.fieldOfView = Mathf.Lerp(31.0f, 29.0f, smoothU);
                    cam.nearClipPlane = 0.15f;
                    cam.farClipPlane = 60f;

                    // Subtle cheerful bounce on outstretched arms + gentle talk nod synced to the two phrases!
                    float pulse1 = (f >= 18 && f <= 95) ? Mathf.Sin((f - 18) / 77f * Mathf.PI * 2f) * 0.035f : 0f;
                    float pulse2 = (f >= 112 && f <= 195) ? Mathf.Sin((f - 112) / 83f * Mathf.PI) * 0.045f : 0f;
                    float armBob = pulse1 + pulse2 + Mathf.Sin(tSec * 4.5f) * 0.012f;
                    float headNod = -2.0f + Mathf.Sin(tSec * 6.0f) * 1.4f;

                    ApplyUprightStraightPeacePose(tSec, armBob, headNod, true, cPos);

                    // Cheeky playful expression + single quick blink during pause (f96..f108) + audio-aligned lip-sync!
                    var vf = (JArray)lipFrames[f];
                    float vA = Mathf.Clamp01((float)vf[0] * 1.25f);
                    float vI = Mathf.Clamp01((float)vf[1] * 1.25f);
                    float vU = Mathf.Clamp01((float)vf[2] * 1.25f);
                    float vE = Mathf.Clamp01((float)vf[3] * 1.25f);
                    float vO = Mathf.Clamp01((float)vf[4] * 1.25f);

                    float blink = 0f;
                    if (f >= 96 && f <= 108)
                    {
                        float bu = (f - 96) / 12f;
                        blink = Mathf.Sin(bu * Mathf.PI);
                    }

                    var exprWeights = new Dictionary<string, float>
                    {
                        ["eyebrow_L_angry"] = 0.28f,
                        ["eyebrow_R_angry"] = 0.28f,
                        ["eye_L_smile"] = 0.18f,
                        ["eye_R_smile"] = 0.18f,
                    };
                    bool mouthClosed = (vA + vI + vU + vE + vO) < 0.04f;
                    rig.ApplyFaceState(exprWeights, closedMouth: mouthClosed, eyeClose: blink, vA, vI, vU, vE, vO, pumpSteps: 2);

                    var prevT = cam.targetTexture;
                    var prevA = RenderTexture.active;
                    try
                    {
                        cam.targetTexture = rtVid;
                        cam.Render();
                        RenderTexture.active = rtVid;
                        texVid.ReadPixels(new Rect(0, 0, Width, Height), 0, 0, false);
                        var raw = texVid.GetRawTextureData<byte>();
                        raw.CopyTo(frameBytes);
                        pipeStream.Write(frameBytes, 0, frameBytes.Length);

                        if (keySet.Contains(f))
                            File.WriteAllBytes(Path.Combine(keysDir, $"key_f{f:D4}.png"), texVid.EncodeToPNG());
                    }
                    finally
                    {
                        cam.targetTexture = prevT;
                        RenderTexture.active = prevA;
                    }

                    if (f % 60 == 0)
                        Debug.Log($"[Nichika EasterEgg 4K60] Progress {f}/{duration}");
                }

                pipeStream.Flush();
                pipeStream.Close();
                ffmpegProc.WaitForExit(120000);
                if (ffmpegProc.ExitCode != 0)
                    throw new IOException($"ffmpeg exited {ffmpegProc.ExitCode}: {ffmpegErr}");

                Debug.Log($"[Nichika EasterEgg 4K60] Wrote {silentMp4} ({new FileInfo(silentMp4).Length / 1024f / 1024f:F2} MB)");
                Debug.Log("[Nichika EasterEgg 4K60] NICHIKA_EASTER_EGG_4K60_COMPLETE");
            }
            finally
            {
                if (ffmpegProc != null)
                {
                    try { if (!ffmpegProc.HasExited) ffmpegProc.Kill(); } catch { }
                    ffmpegProc.Dispose();
                }
                if (pdesk) pdesk.gameObject.SetActive(pdeskOrig);
                cam.transform.SetPositionAndRotation(origCamPos, origCamRot);
                cam.fieldOfView = origCamFov;
                cam.nearClipPlane = origCamNear;
                cam.farClipPlane = origCamFar;
                if (rtVid) { rtVid.Release(); Object.DestroyImmediate(rtVid); }
                if (texVid) Object.DestroyImmediate(texVid);
                rig?.Dispose();
                if (nichikaGo) Object.DestroyImmediate(nichikaGo);
                if (nichikaAvatar) Object.DestroyImmediate(nichikaAvatar);
                if (armFingerMask) Object.DestroyImmediate(armFingerMask);
                if (bSit) bSit.Unload(true);
                if (bPeace) bPeace.Unload(true);
            }
        }

        static void ReplayTimelineV2HighRes(
            string timelinePath,
            string outputDir,
            string runName,
            int width,
            int height,
            int fps,
            bool enableDialogueBox,
            int[] keyFrames)
        {
            const string FfmpegExe = @"D:\MOZA Pit House\bin\ffmpeg.exe";
            if (!File.Exists(FfmpegExe)) throw new FileNotFoundException("Missing ffmpeg.exe: " + FfmpegExe);

            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var bench = Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            if (bench) bench.gameObject.SetActive(false);
            var cam = Camera.main;
            var office = GameObject.Find("DioramaBackground_0001_0101");
            if (!cam || !office) throw new InvalidOperationException("Missing main camera or office scene");

            var origCamPos = cam.transform.position;
            var origCamRot = cam.transform.rotation;
            float origCamFov = cam.fieldOfView;
            float origCamNear = cam.nearClipPlane;
            float origCamFar = cam.farClipPlane;

            var timeline = JObject.Parse(File.ReadAllText(timelinePath, Encoding.UTF8));
            int duration = (int)timeline["durationFrames"];
            float groundY = (float?)timeline["scene"]?["groundY"] ?? 0f;

            Transform pdesk = office.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "Office_pdesk");
            bool pdeskOrig = pdesk && pdesk.gameObject.activeSelf;
            var hiddenProps = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            if (timeline["scene"]?["props"] is JArray propsArr)
            {
                foreach (var p in propsArr)
                    if (((string)p["visibility"]) == "hidden") hiddenProps.Add((string)p["key"]);
            }
            if (pdesk) pdesk.gameObject.SetActive(!hiddenProps.Contains("Office_pdesk"));

            string keysDir = Path.Combine(outputDir, runName + "_keyframes");
            Directory.CreateDirectory(keysDir);
            string outMp4 = Path.Combine(outputDir, runName + ".mp4");

            var bundlesByHash = new Dictionary<string, AssetBundle>();
            var clipsByKey = new Dictionary<string, AnimationClip>();
            var rigsByActor = new Dictionary<string, PrismDramaCharacterRig>(StringComparer.OrdinalIgnoreCase);
            var avatarsByActor = new Dictionary<string, Avatar>(StringComparer.OrdinalIgnoreCase);

            RenderTexture rtVid = null;
            Texture2D texVid = null;
            PrismDialogueBoxView dialogueView = null;
            Camera uiCam = null;
            GameObject dialogueRigRoot = null;
            Process ffmpegProc = null;

            try
            {
                AnimationClip ResolveClip(string cname, string hash)
                {
                    if (clipsByKey.TryGetValue(cname, out var cached)) return cached;
                    if (!bundlesByHash.TryGetValue(hash, out var b))
                    {
                        b = LoadUnityFsBundle(hash);
                        bundlesByHash[hash] = b;
                    }
                    var clip = b.LoadAllAssets<AnimationClip>()
                        .FirstOrDefault(c => c.name.Equals(cname, StringComparison.OrdinalIgnoreCase))
                        ?? b.LoadAllAssets<AnimationClip>().First();
                    clipsByKey[cname] = clip;
                    return clip;
                }

                var dialogueCues = new List<PrismDialogueBoxView.DialogueCue>();
                var actorsObj = (JObject)timeline["actors"];
                foreach (var prop in actorsObj.Properties())
                {
                    var aJson = (JObject)prop.Value;
                    string chStr = (string)aJson["character"];
                    int cid = int.TryParse(chStr, out var cParsed) ? cParsed : 0;
                    int baseCostId = int.TryParse((string)aJson["costume"], out var kParsed) ? kParsed : 0;
                    int rtCostId = (int?)aJson["runtimeCostumeSetId"] ?? baseCostId;
                    bool forceSwim = rtCostId > 0 && rtCostId != baseCostId;

                    var go = SpawnInitializedPrefab((string)aJson["prefab"], cid, rtCostId, forceAssemble: forceSwim);
                    var dress = go.transform.GetChild(0);
                    var av = (Avatar)Gate("BuildPrismHumanoidAvatar", dress.gameObject);
                    var rig = new PrismDramaCharacterRig(go, av);
                    rigsByActor[prop.Name] = rig;
                    avatarsByActor[prop.Name] = av;

                    // Collect dialogue cues from actor lipEvents
                    var (defName, defUnit, defCol) = PrismDialogueBoxView.ResolveSpeakerStyle(prop.Name, chStr);
                    string spName = (string)aJson["displayName"] ?? defName;
                    string spUnit = (string)aJson["unitLabel"] ?? defUnit;
                    if (aJson["lipEvents"] is JArray lipArr)
                    {
                        foreach (JObject le in lipArr)
                        {
                            string txt = (string)le["text"] ?? "";
                            if (string.IsNullOrWhiteSpace(txt)) continue;
                            dialogueCues.Add(new PrismDialogueBoxView.DialogueCue
                            {
                                ActorId = prop.Name,
                                SpeakerName = spName,
                                UnitLabel = spUnit,
                                AccentColor = defCol,
                                Text = txt,
                                StartFrame = (int)le["startFrame"],
                                EndFrame = (int)le["endFrame"],
                            });
                        }
                    }
                }

                var director = new PrismDirectorRuntime();
                director.LoadTimelineV2(timeline, rigsByActor, ResolveClip);

                int origCamMask = cam.cullingMask;
                UniversalAdditionalCameraData baseCamData = null;
                if (enableDialogueBox)
                {
                    (dialogueView, uiCam, dialogueRigRoot) = PrismDialogueBoxView.CreateForOffscreenCapture(layer: 5);
                    dialogueView.SetTimelineCues(dialogueCues);
                    // Configure URP Overlay CameraStack so 4K UGUI composites cleanly over the 3D scene
                    cam.cullingMask = origCamMask & ~(1 << 5);
                    var uiCamData = uiCam.GetUniversalAdditionalCameraData();
                    uiCamData.renderType = CameraRenderType.Overlay;
                    uiCamData.renderPostProcessing = false;
                    baseCamData = cam.GetUniversalAdditionalCameraData();
                    baseCamData.cameraStack.Add(uiCam);
                }

                var desc = new RenderTextureDescriptor(width, height, GraphicsFormat.R8G8B8A8_UNorm, GraphicsFormat.D32_SFloat_S8_UInt)
                { msaaSamples = 1, useMipMap = false, autoGenerateMips = false, sRGB = false };
                rtVid = new RenderTexture(desc);
                rtVid.Create();
                texVid = new Texture2D(width, height, TextureFormat.RGBA32, false, false);
                var frameBytes = new byte[width * height * 4];

                // Start ffmpeg raw RGBA -> 4K60 NVENC H.264 pipe (zero disk intermediate bloat!)
                var psi = new ProcessStartInfo
                {
                    FileName = FfmpegExe,
                    Arguments = $"-y -f rawvideo -pix_fmt rgba -s {width}x{height} -r {fps} -i - -vf vflip -c:v h264_mf -b:v 45M -maxrate 65M -pix_fmt yuv420p -movflags +faststart \"{outMp4}\"",
                    UseShellExecute = false,
                    RedirectStandardInput = true,
                    RedirectStandardError = true,
                    CreateNoWindow = true,
                };
                ffmpegProc = Process.Start(psi) ?? throw new IOException("Failed to start ffmpeg.exe");
                var ffmpegErr = new StringBuilder();
                ffmpegProc.ErrorDataReceived += (_, ev) => { if (ev.Data != null && ffmpegErr.Length < 4096) ffmpegErr.AppendLine(ev.Data); };
                ffmpegProc.BeginErrorReadLine();
                var pipeStream = ffmpegProc.StandardInput.BaseStream;

                var keySet = new HashSet<int>(keyFrames);
                var prevFeet = new Dictionary<string, (Vector3 l, Vector3 r)>();
                float maxSecondaryStretchPct = 0f, maxEyeBoneDriftDeg = 0f;
                float maxEyeYawDeg = 0f, maxEyePitchDeg = 0f, maxNeckYawDeg = 0f, maxNeckPitchDeg = 0f;
                float maxPlantedFootDriftM = 0f, minFootYRelGround = float.PositiveInfinity;
                int blinkFramesObserved = 0;

                for (int f = 0; f < duration; f++)
                {
                    director.StepTimelineFrame(f, cam, forceReskin: true, out _);

                    if (dialogueView != null)
                    {
                        dialogueView.EvaluateFrame(f, fps);
                        Canvas.ForceUpdateCanvases();
                    }

                    foreach (var kv in rigsByActor)
                    {
                        string aid = kv.Key;
                        var rig = kv.Value;
                        maxEyeYawDeg = Mathf.Max(maxEyeYawDeg, Mathf.Abs(rig.CurrentEyeYawDeg));
                        maxEyePitchDeg = Mathf.Max(maxEyePitchDeg, Mathf.Abs(rig.CurrentEyePitchDeg));
                        maxNeckYawDeg = Mathf.Max(maxNeckYawDeg, Mathf.Abs(rig.CurrentNeckYawDeg));
                        maxNeckPitchDeg = Mathf.Max(maxNeckPitchDeg, Mathf.Abs(rig.CurrentNeckPitchDeg));
                        if (rig.FaceDriver.CurrentAutoBlinkWeight > 0.2f) blinkFramesObserved++;

                        var g12 = rig.MeasureG12Live();
                        if (g12.maxStretchPct > maxSecondaryStretchPct) maxSecondaryStretchPct = g12.maxStretchPct;
                        if (g12.maxEyeBoneDriftDeg > maxEyeBoneDriftDeg) maxEyeBoneDriftDeg = g12.maxEyeBoneDriftDeg;

                        var (lf, rf) = rig.MeasureFeetLive();
                        float lowY = Math.Min(lf.y, rf.y) - groundY;
                        if (lowY < minFootYRelGround) minFootYRelGround = lowY;
                        if (prevFeet.TryGetValue(aid, out var pf) && !director.IsActorWalkingOrTurning(aid))
                        {
                            float dL = Vector2.Distance(new Vector2(lf.x, lf.z), new Vector2(pf.l.x, pf.l.z));
                            float dR = Vector2.Distance(new Vector2(rf.x, rf.z), new Vector2(pf.r.x, pf.r.z));
                            float minPlanted = Math.Min(dL, dR);
                            if (minPlanted > maxPlantedFootDriftM) maxPlantedFootDriftM = minPlanted;
                        }
                        prevFeet[aid] = (lf, rf);
                    }

                    // Render 3D scene + URP Overlay 4K UGUI dialogue box -> ReadPixels -> Pipe to ffmpeg
                    var prevT = cam.targetTexture;
                    var prevA = RenderTexture.active;
                    try
                    {
                        cam.targetTexture = rtVid;
                        cam.Render();
                        RenderTexture.active = rtVid;
                        texVid.ReadPixels(new Rect(0, 0, width, height), 0, 0, false);
                        // NOTE: Do NOT call texVid.Apply() here! ReadPixels already populated CPU bytes;
                        // Apply() would pointlessly re-upload 33MB back to D3D12 and overflow its 16MB upload ring!

                        var raw = texVid.GetRawTextureData<byte>();
                        raw.CopyTo(frameBytes);
                        pipeStream.Write(frameBytes, 0, frameBytes.Length);

                        if (keySet.Contains(f))
                            File.WriteAllBytes(Path.Combine(keysDir, $"key_f{f:D4}.png"), texVid.EncodeToPNG());
                    }
                    finally
                    {
                        cam.targetTexture = prevT;
                        RenderTexture.active = prevA;
                    }

                    if (f % 300 == 0)
                        Debug.Log($"[Drama 4K60] Progress {f}/{duration} ({100f * f / duration:F0}%)");
                }

                pipeStream.Flush();
                pipeStream.Close();
                ffmpegProc.WaitForExit(120000);
                if (ffmpegProc.ExitCode != 0)
                    throw new IOException($"ffmpeg exited {ffmpegProc.ExitCode}: {ffmpegErr}");

                bool g09Pass = maxEyeYawDeg <= 12.05f && maxEyePitchDeg <= 7.05f && maxNeckYawDeg <= 26.05f && maxEyeBoneDriftDeg <= 0.01f;
                bool g12Pass = maxSecondaryStretchPct <= 5.0f && maxEyeBoneDriftDeg <= 0.01f;
                bool g14Pass = maxPlantedFootDriftM <= 0.020f && minFootYRelGround >= -0.06f;

                var report = new JObject
                {
                    ["runName"] = runName,
                    ["outputMp4"] = outMp4,
                    ["mp4Bytes"] = new FileInfo(outMp4).Length,
                    ["resolution"] = $"{width}x{height}",
                    ["fps"] = fps,
                    ["durationFrames"] = duration,
                    ["durationSec"] = Math.Round(duration / (double)fps, 2),
                    ["dialogueCues"] = dialogueCues.Count,
                    ["G09_status"] = g09Pass ? "PASS" : "WARN",
                    ["G12_status"] = g12Pass ? "PASS" : "WARN",
                    ["G14_status"] = g14Pass ? "PASS" : "WARN",
                    ["maxEyeYawDeg"] = Math.Round(maxEyeYawDeg, 3),
                    ["maxSecondaryStretchPct"] = Math.Round(maxSecondaryStretchPct, 3),
                    ["maxPlantedFootDriftM"] = Math.Round(maxPlantedFootDriftM, 5),
                    ["minFootYRelGroundM"] = Math.Round(minFootYRelGround, 4),
                    ["blinkFramesObserved"] = blinkFramesObserved,
                };
                File.WriteAllText(Path.Combine(outputDir, $"{runName}_report.json"),
                    report.ToString(Formatting.Indented), new UTF8Encoding(false));
                Debug.Log($"[Drama 4K60] Wrote {outMp4} ({new FileInfo(outMp4).Length / 1024f / 1024f:F2} MB) | G09={report["G09_status"]} G12={report["G12_status"]} G14={report["G14_status"]} footMinY={minFootYRelGround:F4}m");
            }
            finally
            {
                if (ffmpegProc != null)
                {
                    try { if (!ffmpegProc.HasExited) ffmpegProc.Kill(); } catch { }
                    ffmpegProc.Dispose();
                }
                if (uiCam != null && cam != null)
                {
                    var bd = cam.GetUniversalAdditionalCameraData();
                    if (bd != null) bd.cameraStack.Remove(uiCam);
                    cam.cullingMask |= (1 << 5);
                }
                if (dialogueRigRoot) Object.DestroyImmediate(dialogueRigRoot);
                if (pdesk) pdesk.gameObject.SetActive(pdeskOrig);
                cam.transform.SetPositionAndRotation(origCamPos, origCamRot);
                cam.fieldOfView = origCamFov;
                cam.nearClipPlane = origCamNear;
                cam.farClipPlane = origCamFar;
                if (rtVid) { rtVid.Release(); Object.DestroyImmediate(rtVid); }
                if (texVid) Object.DestroyImmediate(texVid);
                foreach (var kv in rigsByActor)
                {
                    kv.Value?.Dispose();
                    if (kv.Value?.Root) Object.DestroyImmediate(kv.Value.Root);
                }
                foreach (var av in avatarsByActor.Values) if (av) Object.DestroyImmediate(av);
                foreach (var b in bundlesByHash.Values) if (b) b.Unload(true);
            }
        }

        static void ReplayTimelineV2(string timelinePath, string runName, int[] keyFrames)
        {
            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var bench = Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            if (bench) bench.gameObject.SetActive(false);
            var cam = Camera.main;
            var office = GameObject.Find("DioramaBackground_0001_0101");
            if (!cam || !office) throw new InvalidOperationException("Missing main camera or office scene");

            var origCamPos = cam.transform.position;
            var origCamRot = cam.transform.rotation;
            float origCamFov = cam.fieldOfView;
            float origCamNear = cam.nearClipPlane;
            float origCamFar = cam.farClipPlane;

            var timeline = JObject.Parse(File.ReadAllText(timelinePath, Encoding.UTF8));
            int duration = (int)timeline["durationFrames"];
            float groundY = (float?)timeline["scene"]?["groundY"] ?? 0f;

            // Keep Office_pdesk visible according to timeline v2 (foreground cleared via NearClipPlane!)
            Transform pdesk = office.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "Office_pdesk");
            bool pdeskOrig = pdesk && pdesk.gameObject.activeSelf;
            var hiddenProps = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            if (timeline["scene"]?["props"] is JArray propsArr)
            {
                foreach (var p in propsArr)
                    if (((string)p["visibility"]) == "hidden") hiddenProps.Add((string)p["key"]);
            }
            if (pdesk) pdesk.gameObject.SetActive(!hiddenProps.Contains("Office_pdesk"));

            var runDir = Path.Combine(OutBaseDir, runName);
            var framesDir = Path.Combine(runDir, "frames");
            var keysDir = Path.Combine(runDir, "keyframes");
            Directory.CreateDirectory(framesDir);
            Directory.CreateDirectory(keysDir);

            var bundlesByHash = new Dictionary<string, AssetBundle>();
            var clipsByKey = new Dictionary<string, AnimationClip>();
            var rigsByActor = new Dictionary<string, PrismDramaCharacterRig>(StringComparer.OrdinalIgnoreCase);
            var avatarsByActor = new Dictionary<string, Avatar>(StringComparer.OrdinalIgnoreCase);

            RenderTexture rtVid = null;
            Texture2D texVid = null;

            try
            {
                AnimationClip ResolveClip(string cname, string hash)
                {
                    if (clipsByKey.TryGetValue(cname, out var cached)) return cached;
                    if (!bundlesByHash.TryGetValue(hash, out var b))
                    {
                        b = LoadUnityFsBundle(hash);
                        bundlesByHash[hash] = b;
                    }
                    var clip = b.LoadAllAssets<AnimationClip>()
                        .FirstOrDefault(c => c.name.Equals(cname, StringComparison.OrdinalIgnoreCase))
                        ?? b.LoadAllAssets<AnimationClip>().First();
                    clipsByKey[cname] = clip;
                    return clip;
                }

                var actorsObj = (JObject)timeline["actors"];
                foreach (var prop in actorsObj.Properties())
                {
                    var aJson = (JObject)prop.Value;
                    int cid = int.TryParse((string)aJson["character"], out var cParsed) ? cParsed : 0;
                    int costId = int.TryParse((string)aJson["costume"], out var kParsed) ? kParsed : 0;
                    var go = SpawnInitializedPrefab((string)aJson["prefab"], cid, costId);
                    var dress = go.transform.GetChild(0);
                    var av = (Avatar)Gate("BuildPrismHumanoidAvatar", dress.gameObject);
                    var rig = new PrismDramaCharacterRig(go, av);
                    rigsByActor[prop.Name] = rig;
                    avatarsByActor[prop.Name] = av;
                }

                var director = new PrismDirectorRuntime();
                director.LoadTimelineV2(timeline, rigsByActor, ResolveClip);

                var desc = new RenderTextureDescriptor(1920, 1080, GraphicsFormat.R8G8B8A8_UNorm, GraphicsFormat.D32_SFloat_S8_UInt)
                { msaaSamples = 1, useMipMap = false, autoGenerateMips = false, sRGB = false };
                rtVid = new RenderTexture(desc);
                rtVid.Create();
                texVid = new Texture2D(1920, 1080, TextureFormat.RGBA32, false, false);

                void RenderAndSave(string filePath, bool asPng)
                {
                    var prevT = cam.targetTexture;
                    var prevA = RenderTexture.active;
                    try
                    {
                        cam.targetTexture = rtVid;
                        cam.Render();
                        RenderTexture.active = rtVid;
                        texVid.ReadPixels(new Rect(0, 0, rtVid.width, rtVid.height), 0, 0, false);
                        texVid.Apply(false, false);
                        File.WriteAllBytes(filePath, asPng ? texVid.EncodeToPNG() : texVid.EncodeToJPG(92));
                    }
                    finally
                    {
                        cam.targetTexture = prevT;
                        RenderTexture.active = prevA;
                    }
                }

                var keySet = new HashSet<int>(keyFrames);
                var prevFeet = new Dictionary<string, (Vector3 l, Vector3 r)>();

                float maxSecondaryStretchPct = 0f;
                float maxEyeBoneDriftDeg = 0f;
                float maxEyeYawDeg = 0f, maxEyePitchDeg = 0f;
                float maxNeckYawDeg = 0f, maxNeckPitchDeg = 0f;
                int totalSecondaryLinks = 0;
                float maxPlantedFootDriftM = 0f;
                float minFootYRelGround = float.PositiveInfinity;
                float maxLowFootYRelGround = float.NegativeInfinity;
                int worstFootDriftFrame = -1;
                string worstFootDriftActor = "";
                int blinkFramesObserved = 0;
                int videoFramesWritten = 0;
                var shotSummary = new JArray();
                string lastLoggedShot = "";

                for (int f = 0; f < duration; f++)
                {
                    bool captureVid = (f % 2 == 0);
                    bool captureKey = keySet.Contains(f);
                    bool needRender = captureVid || captureKey;

                    director.StepTimelineFrame(f, cam, forceReskin: needRender, out var activeShot);

                    if (activeShot != null && activeShot.ShotId != lastLoggedShot)
                    {
                        lastLoggedShot = activeShot.ShotId;
                        shotSummary.Add(JObject.FromObject(new
                        {
                            shotId = activeShot.ShotId,
                            shotType = activeShot.ShotType,
                            startFrame = activeShot.StartFrame,
                            endFrame = activeShot.EndFrame,
                            fovStart = activeShot.FovStart,
                            fovEnd = activeShot.FovEnd,
                            nearClip = activeShot.NearClip,
                            swayReset = activeShot.SwayReset,
                        }));
                    }

                    foreach (var kv in rigsByActor)
                    {
                        string aid = kv.Key;
                        var rig = kv.Value;

                        maxEyeYawDeg = Mathf.Max(maxEyeYawDeg, Mathf.Abs(rig.CurrentEyeYawDeg));
                        maxEyePitchDeg = Mathf.Max(maxEyePitchDeg, Mathf.Abs(rig.CurrentEyePitchDeg));
                        maxNeckYawDeg = Mathf.Max(maxNeckYawDeg, Mathf.Abs(rig.CurrentNeckYawDeg));
                        maxNeckPitchDeg = Mathf.Max(maxNeckPitchDeg, Mathf.Abs(rig.CurrentNeckPitchDeg));
                        if (rig.FaceDriver.CurrentAutoBlinkWeight > 0.2f) blinkFramesObserved++;

                        var g12 = rig.MeasureG12Live();
                        if (g12.maxStretchPct > maxSecondaryStretchPct) maxSecondaryStretchPct = g12.maxStretchPct;
                        if (g12.maxEyeBoneDriftDeg > maxEyeBoneDriftDeg) maxEyeBoneDriftDeg = g12.maxEyeBoneDriftDeg;
                        if (f == 0) totalSecondaryLinks += g12.linkCount;

                        var (lf, rf) = rig.MeasureFeetLive();
                        float lowY = Math.Min(lf.y, rf.y) - groundY;
                        if (lowY < minFootYRelGround) minFootYRelGround = lowY;
                        if (lowY > maxLowFootYRelGround) maxLowFootYRelGround = lowY;

                        if (prevFeet.TryGetValue(aid, out var pf) && !director.IsActorWalkingOrTurning(aid))
                        {
                            float dL = Vector2.Distance(new Vector2(lf.x, lf.z), new Vector2(pf.l.x, pf.l.z));
                            float dR = Vector2.Distance(new Vector2(rf.x, rf.z), new Vector2(pf.r.x, pf.r.z));
                            float minPlanted = Math.Min(dL, dR);
                            if (minPlanted > maxPlantedFootDriftM)
                            {
                                maxPlantedFootDriftM = minPlanted;
                                worstFootDriftFrame = f;
                                worstFootDriftActor = aid;
                            }
                        }
                        prevFeet[aid] = (lf, rf);
                    }

                    if (captureVid)
                    {
                        RenderAndSave(Path.Combine(framesDir, $"f_{videoFramesWritten:D4}.jpg"), asPng: false);
                        videoFramesWritten++;
                    }
                    if (captureKey)
                    {
                        RenderAndSave(Path.Combine(keysDir, $"key_f{f:D4}.png"), asPng: true);
                    }
                }

                // Interactive shared-kernel InterruptToOut smoke verification
                bool interactiveInterruptVerified = false;
                if (rigsByActor.TryGetValue("fuyuko", out var fuRig) &&
                    clipsByKey.TryGetValue("chara_initial_wavehands01_in", out var waveIn) &&
                    clipsByKey.TryGetValue("chara_initial_wavehands01_out", out var waveOut) &&
                    clipsByKey.TryGetValue("chara_initial_wait06_lp", out var waitLp))
                {
                    director.SendLiveAction("fuyuko", waveIn, waveOut, loop: false, transitionSec: 10f / 60f);
                    for (int k = 0; k < 20; k++) director.StepInteractive(1f / 60f, k / 60f);
                    bool triggered = director.SendLiveInterrupt("fuyuko", waitLp, transitionSec: 10f / 60f);
                    bool inOut = fuRig.IsPlayingInterruptOut;
                    for (int k = 0; k < 150; k++) director.StepInteractive(1f / 60f, (20 + k) / 60f);
                    bool returnedToIdle = !fuRig.IsPlayingInterruptOut;
                    interactiveInterruptVerified = triggered && inOut && returnedToIdle;
                }

                bool g09Pass = maxEyeYawDeg <= 12.05f && maxEyePitchDeg <= 7.05f && maxNeckYawDeg <= 26.05f && maxEyeBoneDriftDeg <= 0.01f;
                bool g12Pass = maxSecondaryStretchPct <= 5.0f && maxEyeBoneDriftDeg <= 0.01f;
                bool g14Pass = maxPlantedFootDriftM <= 0.020f && minFootYRelGround >= -0.04f;

                var runtimeReport = new JObject
                {
                    ["runName"] = runName,
                    ["timelinePath"] = timelinePath,
                    ["timelineBytes"] = new FileInfo(timelinePath).Length,
                    ["planVersion"] = "2.0",
                    ["applyFootIK"] = true,
                    ["officePdeskVisible"] = pdesk && pdesk.gameObject.activeSelf,
                    ["durationFrames60"] = duration,
                    ["videoFrames30fps"] = videoFramesWritten,
                    ["resolution"] = "1920x1080",
                    ["shots"] = shotSummary,
                    ["clothSwayResetCalls"] = director.ClothResetCount,
                    ["autoBlinkActiveFrames"] = blinkFramesObserved,
                    ["interactiveInterruptToOutVerified"] = interactiveInterruptVerified,
                    ["G09_Live"] = JObject.FromObject(new
                    {
                        status = g09Pass ? "PASS" : "BLOCKED",
                        maxEyeYawDeg = Math.Round(maxEyeYawDeg, 3),
                        maxEyePitchDeg = Math.Round(maxEyePitchDeg, 3),
                        maxNeckYawDeg = Math.Round(maxNeckYawDeg, 3),
                        maxNeckPitchDeg = Math.Round(maxNeckPitchDeg, 3),
                        maxEyeBoneRotationDriftDeg = Math.Round(maxEyeBoneDriftDeg, 5),
                    }),
                    ["G12"] = JObject.FromObject(new
                    {
                        status = g12Pass ? "PASS" : "BLOCKED",
                        secondaryBoneLinksChecked = totalSecondaryLinks,
                        maxSecondaryBoneStretchPct = Math.Round(maxSecondaryStretchPct, 4),
                        maxEyeBoneRotationDriftDeg = Math.Round(maxEyeBoneDriftDeg, 5),
                        boneRotationForbiddenVerified = maxEyeBoneDriftDeg <= 0.01f,
                        dialogueBClothDriverDetected = rigsByActor.Values.Count(r => r.ClothDriver != null),
                        clothSwayResetCalls = director.ClothResetCount,
                    }),
                    ["G14"] = JObject.FromObject(new
                    {
                        status = g14Pass ? "PASS" : "BLOCKED",
                        maxPlantedFootStepDriftM = Math.Round(maxPlantedFootDriftM, 5),
                        worstFootDriftFrame,
                        worstFootDriftActor,
                        minLowestFootBoneYRelGroundM = Math.Round(minFootYRelGround, 4),
                        maxLowestFootBoneYRelGroundM = Math.Round(maxLowFootYRelGround, 4),
                    }),
                    ["keyFramesCaptured"] = JArray.FromObject(keyFrames),
                };

                File.WriteAllText(Path.Combine(runDir, $"{runName}_step4_runtime_report.json"),
                    runtimeReport.ToString(Formatting.Indented), new UTF8Encoding(false));
                Debug.Log($"[Drama Step 4 V2] {runName} DONE | G09={(g09Pass ? "PASS" : "BLOCKED")} | G12={(g12Pass ? "PASS" : "BLOCKED")} (stretch={maxSecondaryStretchPct:F2}%, resets={director.ClothResetCount}) | G14={(g14Pass ? "PASS" : "BLOCKED")} (plantedDrift={maxPlantedFootDriftM:F5}m) | interrupt={interactiveInterruptVerified} | blinks={blinkFramesObserved}f");
            }
            finally
            {
                if (pdesk) pdesk.gameObject.SetActive(pdeskOrig);
                cam.transform.SetPositionAndRotation(origCamPos, origCamRot);
                cam.fieldOfView = origCamFov;
                cam.nearClipPlane = origCamNear;
                cam.farClipPlane = origCamFar;
                if (rtVid) { rtVid.Release(); Object.DestroyImmediate(rtVid); }
                if (texVid) Object.DestroyImmediate(texVid);
                foreach (var kv in rigsByActor)
                {
                    kv.Value?.Dispose();
                    if (kv.Value?.Root) Object.DestroyImmediate(kv.Value.Root);
                }
                foreach (var av in avatarsByActor.Values) if (av) Object.DestroyImmediate(av);
                foreach (var b in bundlesByHash.Values) if (b) b.Unload(true);
            }
        }
    }
}
