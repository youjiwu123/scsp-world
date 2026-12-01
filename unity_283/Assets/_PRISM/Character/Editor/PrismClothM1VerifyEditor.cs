using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Playables;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Object = UnityEngine.Object;

namespace Prism283.Editor
{
    /// <summary>
    /// M1 Cloth Physics & Capsule Anti-Clipping Verification Pack (4K MSAA4, Before vs After):
    /// Verifies PrismClothAndColliderDriver across both MagicaCloth2 (BoneCloth/BoneSpring + SkirtConstraint)
    /// and PRISM.SwayString (skirts/streamers/coats/chains) without modifying Dialogue A's files.
    /// </summary>
    public static class PrismClothM1VerifyEditor
    {
        const string CacheDir = @"D:\SCSPDownloader\SCSPDownloader\.scsp-cache";
        const string TablePath = @"D:\283_World\docs\drama_catalog_v1\photo_mode_official_table.json";
        const string OutDir = @"D:\283_World\_review_packs\m1_cloth_physics_4k\raw";
        const string AuditPath = @"D:\283_World\_review_packs\m1_cloth_physics_4k\m1_cloth_audit.txt";

        static object Gate(string name, params object[] args)
        {
            var m = typeof(PrismGateC1VerifierEditor).GetMethod(name, BindingFlags.NonPublic | BindingFlags.Static)
                ?? throw new MissingMethodException(name);
            return m.Invoke(null, args);
        }

        static AssetBundle LoadBundle(string hash, Dictionary<string, AssetBundle> cache)
        {
            if (cache.TryGetValue(hash, out var existing) && existing) return existing;
            string path = Path.Combine(CacheDir, hash);
            using var fs = File.OpenRead(path);
            var hdr = new byte[128];
            int n = fs.Read(hdr, 0, hdr.Length);
            int off = Encoding.ASCII.GetString(hdr, 0, n).IndexOf("UnityFS\0", StringComparison.Ordinal);
            if (off < 0) throw new InvalidDataException("No UnityFS header in " + path);
            var b = AssetBundle.LoadFromFile(path, 0u, (ulong)off) ?? throw new IOException("Failed load " + path);
            cache[hash] = b;
            return b;
        }

        static void ApplyPerCharaPhotoFace(PrismExpressionAndMouthDriver drv, JObject table, int charaId, int faceId)
        {
            var beh = (JObject)table["faceBehavioursByChara"]?[$"{charaId:00}"]?[faceId.ToString()];
            if (beh == null) return;
            var weights = new Dictionary<string, float>(StringComparer.OrdinalIgnoreCase);
            float GetF(string k) => (float?)beh[k] ?? 0f;
            void Put(string behKey, string drvKey)
            {
                float v = GetF(behKey);
                if (v > 1e-4f) weights[drvKey] = v;
            }
            Put("eyeBlowSeriousL", "eyebrow_L_serious"); Put("eyeBlowSeriousR", "eyebrow_R_serious");
            Put("eyeBlowSadL", "eyebrow_L_sad");         Put("eyeBlowSadR", "eyebrow_R_sad");
            Put("eyeBlowUniqueL", "eyebrow_L_unique");   Put("eyeBlowUniqueR", "eyebrow_R_unique");
            Put("eyeBlowUpL", "eyebrow_L_up");           Put("eyeBlowUpR", "eyebrow_R_up");
            Put("eyeBlowDownL", "eyebrow_L_down");       Put("eyeBlowDownR", "eyebrow_R_down");
            Put("eyeCloseL", "eye_L_close");             Put("eyeCloseR", "eye_R_close");
            Put("eyeSmileL", "eye_L_smile");             Put("eyeSmileR", "eye_R_smile");
            Put("mouthA", "A"); Put("mouthI", "I"); Put("mouthU", "U"); Put("mouthE", "E"); Put("mouthO", "O");
            Put("mouthSI", "SI"); Put("mouthSE", "SE");
            Put("mouthSerious", "mouth_serious"); Put("mouthShy", "mouth_shy");
            Put("mouthSurp", "mouth_surp");       Put("mouthAnger", "mouth_anger");

            float openSum = GetF("mouthA") + GetF("mouthI") + GetF("mouthU") + GetF("mouthE") + GetF("mouthO") + GetF("mouthSI") + GetF("mouthSE");
            drv.SetVowels(0f, 0f, 0f, 0f, 0f);
            drv.SetWink(0f, 0f);
            drv.SetExpression(weights, openSum <= 0.01f);
            Gate("PumpDriver", drv, 14);
        }

        static void AlignDropShadowUnderFeet(GameObject actor, float shadowY)
        {
            var plane = actor.transform.Find("PlaneDropShadow");
            if (!plane) return;
            Transform lf = null, rf = null;
            foreach (var t in actor.GetComponentsInChildren<Transform>(true))
            {
                if (t.name.Equals("LeftFoot", StringComparison.OrdinalIgnoreCase)) lf = t;
                else if (t.name.Equals("RightFoot", StringComparison.OrdinalIgnoreCase)) rf = t;
            }
            Vector3 mid = (lf && rf) ? (lf.position + rf.position) * 0.5f : actor.transform.position;
            float spread = (lf && rf) ? Vector3.Distance(new Vector3(lf.position.x, 0, lf.position.z), new Vector3(rf.position.x, 0, rf.position.z)) : 0.25f;
            float sx = Mathf.Clamp(0.62f + spread * 0.85f, 0.72f, 1.15f);
            plane.position = new Vector3(mid.x, shadowY, mid.z);
            plane.rotation = Quaternion.Euler(90f, actor.transform.eulerAngles.y, 0f);
            float invScale = actor.transform.lossyScale.x > 1e-4f ? 1f / actor.transform.lossyScale.x : 1f;
            plane.localScale = new Vector3(sx * invScale, 0.76f * invScale, 1f);
        }

        static void Capture4KMSAA4(Camera cam, int width, int height, string dir, string file)
        {
            Directory.CreateDirectory(dir);
            var urp = cam.GetUniversalAdditionalCameraData();
            if (urp)
            {
                urp.antialiasing = AntialiasingMode.None;
                urp.requiresDepthTexture = true;
            }
            var desc = new RenderTextureDescriptor(width, height, GraphicsFormat.R8G8B8A8_UNorm, 24)
            {
                msaaSamples = 4,
                useMipMap = false,
                autoGenerateMips = false,
                sRGB = false,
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
                var tex = new Texture2D(width, height, TextureFormat.RGBA32, false, false);
                tex.ReadPixels(new Rect(0, 0, width, height), 0, 0, false);
                tex.Apply(false, false);
                File.WriteAllBytes(Path.Combine(dir, file), tex.EncodeToPNG());
                Object.DestroyImmediate(tex);
            }
            finally
            {
                cam.targetTexture = prevT;
                cam.allowMSAA = prevMsaa;
                RenderTexture.active = prevA;
                rt.Release();
                Object.DestroyImmediate(rt);
            }
        }

        static void ApplyLegPoseFlex(GameObject actor, float leftHipFlexDeg, float leftKneeFlexDeg, float rightHipFlexDeg, float rightKneeFlexDeg, float hipDropY = 0f)
        {
            var dress = actor.transform.GetChild(0);
            Transform Find(string n) => dress.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name.Equals(n, StringComparison.OrdinalIgnoreCase));
            var hips = Find("Hips");
            var lUp = Find("LeftUpLeg");
            var lLow = Find("LeftLeg");
            var rUp = Find("RightUpLeg");
            var rLow = Find("RightLeg");

            Vector3 rightAxis = actor.transform.right;
            Vector3 fwd = actor.transform.forward;
            // Verify sign that rotates world-down toward character forward
            Quaternion testQ = Quaternion.AngleAxis(-45f, rightAxis);
            float flexSign = Vector3.Dot(testQ * Vector3.down, fwd) >= 0f ? -1f : 1f;

            if (hips && Mathf.Abs(hipDropY) > 1e-4f)
                hips.position += new Vector3(0f, hipDropY, 0f);
            if (lUp && Mathf.Abs(leftHipFlexDeg) > 1e-3f)
                lUp.rotation = Quaternion.AngleAxis(flexSign * leftHipFlexDeg, rightAxis) * lUp.rotation;
            if (lLow && Mathf.Abs(leftKneeFlexDeg) > 1e-3f)
                lLow.rotation = Quaternion.AngleAxis(-flexSign * leftKneeFlexDeg, rightAxis) * lLow.rotation;
            if (rUp && Mathf.Abs(rightHipFlexDeg) > 1e-3f)
                rUp.rotation = Quaternion.AngleAxis(flexSign * rightHipFlexDeg, rightAxis) * rUp.rotation;
            if (rLow && Mathf.Abs(rightKneeFlexDeg) > 1e-3f)
                rLow.rotation = Quaternion.AngleAxis(-flexSign * rightKneeFlexDeg, rightAxis) * rLow.rotation;
        }

        static string MeasureSkirtLegPenetration(PrismClothAndColliderDriver drv, string phaseLabel)
        {
            if (!drv) return $"[{phaseLabel}] no driver";
            // Measure minimum signed clearance of skirt bone nodes against LeftLeg / RightLeg capsules
            int skirtNodes = 0, penetrated = 0;
            float worstPenMm = 0f;
            float charScale = Mathf.Max(0.01f, Mathf.Abs(drv.transform.lossyScale.x));

            var legCaps = new List<(Vector3 p0, Vector3 p1, float r0, float r1)>();
            foreach (var c in drv.colliders)
            {
                if (c == null || !c.bone) continue;
                if (!string.Equals(c.category, "LeftLeg", StringComparison.OrdinalIgnoreCase) &&
                    !string.Equals(c.category, "RightLeg", StringComparison.OrdinalIgnoreCase)) continue;
                Vector3 ls = c.bone.lossyScale;
                float sc = (Mathf.Abs(ls.x) + Mathf.Abs(ls.y) + Mathf.Abs(ls.z)) / 3f;
                Vector3 wp = c.bone.localToWorldMatrix.MultiplyPoint3x4(c.localPosition);
                Quaternion wr = c.bone.rotation * c.localRotation;
                float r0 = c.startRadius * sc;
                float r1 = (c.radiusSeparation ? c.endRadius : c.startRadius) * sc;
                float seg = Mathf.Max(0f, c.length * sc - r0 - r1);
                Vector3 ax = c.direction == 1 ? Vector3.up : (c.direction == 2 ? Vector3.forward : Vector3.right);
                if (c.reverseDirection) ax = -ax;
                Vector3 wax = wr * ax;
                Vector3 wc = wp + wr * (c.center * sc);
                Vector3 p0 = c.alignedOnCenter ? wc - wax * (seg * 0.5f) : wc;
                Vector3 p1 = c.alignedOnCenter ? wc + wax * (seg * 0.5f) : wc - wax * seg;
                legCaps.Add((p0, p1, r0, r1));
            }

            foreach (var g in drv.clothGroups)
            {
                if (!g.isSkirtGroup) continue;
                foreach (var ch in g.chains)
                {
                    for (int i = 1; i < ch.nodes.Count; i++)
                    {
                        var b = ch.nodes[i].bone;
                        if (!b) continue;
                        skirtNodes++;
                        Vector3 pt = b.position;
                        float pRad = g.radius * charScale;
                        foreach (var cap in legCaps)
                        {
                            Vector3 ab = cap.p1 - cap.p0;
                            float abSq = ab.sqrMagnitude;
                            float t = abSq > 1e-8f ? Mathf.Clamp01(Vector3.Dot(pt - cap.p0, ab) / abSq) : 0f;
                            Vector3 q = cap.p0 + ab * t;
                            float r = Mathf.Lerp(cap.r0, cap.r1, t) + pRad;
                            float d = Vector3.Distance(pt, q);
                            if (d < r)
                            {
                                penetrated++;
                                worstPenMm = Mathf.Max(worstPenMm, (r - d) * 1000f);
                            }
                        }
                    }
                }
            }
            return $"[{phaseLabel}] skirtNodes={skirtNodes}, legHits={penetrated}, worstPen={worstPenMm:F1}mm";
        }

        [MenuItem("PRISM/M1 Verify Cloth Physics 4K")]
        public static void BatchRunM1ClothVerify4K()
        {
            Directory.CreateDirectory(OutDir);
            PrismCharacterAssemblerEditor.Benchmark();

            var table = JObject.Parse(File.ReadAllText(TablePath, Encoding.UTF8));
            var globals = Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            var bench = Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            var cam = Camera.main ?? Object.FindFirstObjectByType<Camera>();
            if (!globals || !bench || !cam) throw new InvalidOperationException("Missing benchmark scene objects");

            globals.selfShadows = false;
            globals.shadowFilter = 2;
            globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
            Object.DestroyImmediate(bench.gameObject);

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
            Vector3 kitchenStand = new Vector3(-0.85f, groundY, -0.30f);
            Quaternion kitchenRot = Quaternion.Euler(0f, 84f, 0f);
            Vector3 camPos00 = new Vector3(1.12f, 1.82f, -0.10f);
            Vector3 camAim00 = new Vector3(-0.85f, 0.99f, -0.34f);
            float fov00 = 46f;

            var bundles = new Dictionary<string, AssetBundle>();
            GameObject activeActor = null;
            PlayableGraph activeGraph = default;
            Avatar activeAvatar = null;
            var audit = new StringBuilder();
            audit.AppendLine("=== PRISM M1 Cloth Physics & Capsule Collider Audit ===");

            void ClearActor()
            {
                if (activeGraph.IsValid()) activeGraph.Destroy();
                if (activeAvatar) Object.DestroyImmediate(activeAvatar);
                if (activeActor) Object.DestroyImmediate(activeActor);
                activeActor = null; activeAvatar = null;
            }

            GameObject SpawnAndPose(string tag, int cid, int? setId, int? dressResId, int? overrideHairStyleId, int[] extraAcceResIds, int poseId, int faceId, float sampleTime = 0.05f)
            {
                ClearActor();
                activeActor = PrismCharacterAssemblerEditor.Assemble(cid, setId, dressResId, overrideHairStyleId, extraAcceResIds, null);
                activeActor.transform.SetPositionAndRotation(kitchenStand, kitchenRot);

                var dress = activeActor.transform.GetChild(0);
                var anim = dress.GetComponent<Animator>();
                activeAvatar = (Avatar)Gate("BuildPrismHumanoidAvatar", dress.gameObject);
                anim.avatar = activeAvatar;
                anim.applyRootMotion = false;
                anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;

                int mt = (int)table["characterMotionTypes"][cid.ToString()];
                string poseBucket = poseId >= 100 ? "00" : $"{mt:00}";
                string hash = (string)table["poses"][poseBucket][poseId.ToString()];
                var b = LoadBundle(hash, bundles);
                var clip = b.LoadAllAssets<AnimationClip>().First();

                activeGraph = PlayableGraph.Create("M1Cloth_" + cid);
                activeGraph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                var output = AnimationPlayableOutput.Create(activeGraph, "Anim", anim);
                var playable = AnimationClipPlayable.Create(activeGraph, clip);
                playable.SetApplyFootIK(true);
                output.SetSourcePlayable(playable);
                activeGraph.Play();
                playable.SetTime(sampleTime);
                activeGraph.Evaluate(0f);

                var hips = dress.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name.Equals("Hips", StringComparison.OrdinalIgnoreCase));
                if (hips)
                {
                    Vector3 d = hips.position - kitchenStand;
                    activeActor.transform.position = new Vector3(kitchenStand.x - d.x, kitchenStand.y, kitchenStand.z - d.z);
                }

                var drv = activeActor.GetComponent<PrismExpressionAndMouthDriver>();
                ApplyPerCharaPhotoFace(drv, table, cid, faceId);
                Gate("SyncConstraintsAndSkin", activeActor);
                AlignDropShadowUnderFeet(activeActor, shadowY);

                var cloth = activeActor.GetComponent<PrismClothAndColliderDriver>();
                if (cloth)
                {
                    cloth.floorY = groundY;
                    int totalChains = cloth.clothGroups.Sum(g => g.chains.Count);
                    int totalLinks = cloth.clothGroups.Sum(g => g.horizontalLinks.Count);
                    int scCount = cloth.clothGroups.Count(g => g.hasSkirtConstraint);
                    audit.AppendLine($"\n[{tag}] cols={cloth.colliders.Count}, groups={cloth.clothGroups.Count}, chains={totalChains}, hLinks={totalLinks}, skirtCons={scCount}");
                    foreach (var g in cloth.clothGroups)
                        audit.AppendLine($"  - {g.groupName} ({g.sourceType}, skirt={g.isSkirtGroup}, hair={g.isHairGroup}, chains={g.chains.Count}, links={g.horizontalLinks.Count}, cats=[{string.Join(",", g.collideCategories)}])");
                }
                return activeActor;
            }

            void ShootFull(string file, int w = 1600, int h = 2133)
            {
                Gate("AimCamera", cam, camPos00, camAim00, fov00);
                Capture4KMSAA4(cam, w, h, OutDir, file);
            }

            void ShootSkirtCloseup(GameObject actor, string file, float yawOffset = -22f, float dist = 1.45f, float fov = 34f, float yTarget = 0.72f)
            {
                Vector3 target = new Vector3(actor.transform.position.x, yTarget, actor.transform.position.z);
                Vector3 dir = Quaternion.Euler(0f, yawOffset, 0f) * actor.transform.forward;
                Vector3 cPos = target + dir * dist + Vector3.up * 0.22f;
                Gate("AimCamera", cam, cPos, target, fov);
                Capture4KMSAA4(cam, 1600, 1600, OutDir, file);
            }

            try
            {
                // 1. Mano 0617_BOWGIL (Ref-01 match: SwayString skirt & streamers BEFORE vs AFTER)
                var mano = SpawnAndPose("01_Mano_0617", 1, 1010, null, null, null, 6, 1, 0.05f);
                var clothMano = mano.GetComponent<PrismClothAndColliderDriver>();
                clothMano.RestoreBindPoseClothBones();
                audit.AppendLine("  " + MeasureSkirtLegPenetration(clothMano, "Before"));
                ShootFull("01a_Mano_0617_Before.png", 2160, 2160);
                clothMano.ResetToRestAndWarmup(60);
                audit.AppendLine("  " + MeasureSkirtLegPenetration(clothMano, "After"));
                ShootFull("01b_Mano_0617_After.png", 2160, 2160);

                // 2. Yuika B04 07PL01 Official Leg-Lift Pose (pose=6, MagicaCloth Skirt+Jamper + SkirtConstraint BEFORE vs AFTER)
                var yuika = SpawnAndPose("02_Yuika_B04_Pose6", 7, 707001, null, null, null, 6, 1, 0.05f);
                var clothYuika = yuika.GetComponent<PrismClothAndColliderDriver>();
                clothYuika.RestoreBindPoseClothBones();
                audit.AppendLine("  " + MeasureSkirtLegPenetration(clothYuika, "Before"));
                ShootFull("02a_Yuika_Pose6_Before.png");
                clothYuika.ResetToRestAndWarmup(60);
                audit.AppendLine("  " + MeasureSkirtLegPenetration(clothYuika, "After"));
                ShootFull("02b_Yuika_Pose6_After.png");

                // 3. Yuika B04 07PL01 High-Angle Leg-Lift / Sitting Stress Test (Left leg +72 deg, Right leg +58 deg)
                var yuikaSit = SpawnAndPose("03_Yuika_B04_SitStress", 7, 707001, null, null, null, 0, 1, 0.05f);
                ApplyLegPoseFlex(yuikaSit, leftHipFlexDeg: 74f, leftKneeFlexDeg: 80f, rightHipFlexDeg: 58f, rightKneeFlexDeg: 68f, hipDropY: -0.18f);
                Gate("SyncConstraintsAndSkin", yuikaSit);
                var clothSit = yuikaSit.GetComponent<PrismClothAndColliderDriver>();
                clothSit.RestoreBindPoseClothBones();
                audit.AppendLine("  " + MeasureSkirtLegPenetration(clothSit, "Before"));
                ShootSkirtCloseup(yuikaSit, "03a_Yuika_SitStress_Before.png", yawOffset: -35f, dist: 1.48f, fov: 36f, yTarget: 0.62f);
                clothSit.ResetToRestAndWarmup(70);
                audit.AppendLine("  " + MeasureSkirtLegPenetration(clothSit, "After"));
                ShootSkirtCloseup(yuikaSit, "03b_Yuika_SitStress_After.png", yawOffset: -35f, dist: 1.48f, fov: 36f, yTarget: 0.62f);

                // 4. Rinze 712002 School Pleated Skirt High-Stride Stress (Left leg +52 deg forward)
                var rinze = SpawnAndPose("04_Rinze_School_Stride", 12, 712002, null, null, null, 2, 1, 0.05f);
                ApplyLegPoseFlex(rinze, leftHipFlexDeg: 48f, leftKneeFlexDeg: 45f, rightHipFlexDeg: -12f, rightKneeFlexDeg: 18f, hipDropY: 0f);
                Gate("SyncConstraintsAndSkin", rinze);
                var clothRinze = rinze.GetComponent<PrismClothAndColliderDriver>();
                clothRinze.RestoreBindPoseClothBones();
                audit.AppendLine("  " + MeasureSkirtLegPenetration(clothRinze, "Before"));
                ShootSkirtCloseup(rinze, "04a_Rinze_Stride_Before.png", yawOffset: -28f, dist: 1.45f, fov: 35f, yTarget: 0.72f);
                clothRinze.ResetToRestAndWarmup(60);
                audit.AppendLine("  " + MeasureSkirtLegPenetration(clothRinze, "After"));
                ShootSkirtCloseup(rinze, "04b_Rinze_Stride_After.png", yawOffset: -28f, dist: 1.45f, fov: 35f, yTarget: 0.72f);

                // 5. Fuyuko 2163 AKZN (7 MagicaCloth groups: Skirt + Bows + Tail + Bag + Hair)
                var fuyuko = SpawnAndPose("05_Fuyuko_AKZN", 18, null, 2163, null, Array.Empty<int>(), 1, 1, 0.05f);
                var clothFuyuko = fuyuko.GetComponent<PrismClothAndColliderDriver>();
                clothFuyuko.ResetToRestAndWarmup(60);
                audit.AppendLine("  " + MeasureSkirtLegPenetration(clothFuyuko, "After"));
                ShootFull("05_Fuyuko_AKZN_After.png");

                // 6. Koito 22004 WYRF (Twin-tails Hair + UpLeg_Skirt)
                var koito = SpawnAndPose("06_Koito_WYRF", 22, 22004, null, 622001, new[] { 2215200, 215200 }, 3, 1, 0.05f);
                var clothKoito = koito.GetComponent<PrismClothAndColliderDriver>();
                clothKoito.ResetToRestAndWarmup(60);
                audit.AppendLine("  " + MeasureSkirtLegPenetration(clothKoito, "After"));
                ShootFull("06_Koito_WYRF_After.png");

                // 7. Luka 726001 26PL01 (18 SwayString chains: Coat + Skirt BEFORE vs AFTER)
                var luka = SpawnAndPose("07_Luka_26PL01", 26, 726001, null, null, null, 1, 1, 0.05f);
                var clothLuka = luka.GetComponent<PrismClothAndColliderDriver>();
                clothLuka.RestoreBindPoseClothBones();
                audit.AppendLine("  " + MeasureSkirtLegPenetration(clothLuka, "Before"));
                ShootFull("07a_Luka_26PL01_Before.png");
                clothLuka.ResetToRestAndWarmup(60);
                audit.AppendLine("  " + MeasureSkirtLegPenetration(clothLuka, "After"));
                ShootFull("07b_Luka_26PL01_After.png");

                // 8. Hana 27001 27SYOU (11 SwayString chains: Chains + ForeArm Bows)
                var hana = SpawnAndPose("08_Hana_27SYOU", 27, 27001, null, null, null, 2, 1, 0.05f);
                var clothHana = hana.GetComponent<PrismClothAndColliderDriver>();
                clothHana.ResetToRestAndWarmup(60);
                audit.AppendLine("  " + MeasureSkirtLegPenetration(clothHana, "After"));
                ShootFull("08_Hana_27SYOU_After.png");

                File.WriteAllText(AuditPath, audit.ToString(), Encoding.UTF8);
                Debug.Log("[M1ClothVerify4K] COMPLETE_ALL_SHOTS");
            }
            finally
            {
                ClearActor();
                foreach (var b in bundles.Values) if (b) b.Unload(true);
            }
        }

        [MenuItem("PRISM/Verify 28-Idol Official Skin Tone 4K")]
        public static void BatchRunSkinToneFixVerify4K()
        {
            const string skinDir = @"D:\283_World\_review_packs\m1_cloth_physics_4k\skin_fix_4k";
            Directory.CreateDirectory(skinDir);
            PrismCharacterAssemblerEditor.Benchmark();

            var table = JObject.Parse(File.ReadAllText(TablePath, Encoding.UTF8));
            var globals = Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            var bench = Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            var cam = Camera.main ?? Object.FindFirstObjectByType<Camera>();
            if (!globals || !bench || !cam) throw new InvalidOperationException("Missing benchmark scene objects");

            globals.selfShadows = false;
            globals.shadowFilter = 2;
            globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
            Object.DestroyImmediate(bench.gameObject);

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
            Vector3 kitchenStand = new Vector3(-0.85f, groundY, -0.30f);
            Quaternion kitchenRot = Quaternion.Euler(0f, 84f, 0f);
            Vector3 camPos00 = new Vector3(1.12f, 1.82f, -0.10f);
            Vector3 camAim00 = new Vector3(-0.85f, 0.99f, -0.34f);

            var bundles = new Dictionary<string, AssetBundle>();
            GameObject activeActor = null;
            PlayableGraph activeGraph = default;
            Avatar activeAvatar = null;

            void Clear()
            {
                if (activeGraph.IsValid()) activeGraph.Destroy();
                if (activeAvatar) Object.DestroyImmediate(activeAvatar);
                if (activeActor) Object.DestroyImmediate(activeActor);
                activeActor = null; activeAvatar = null;
            }

            void RenderChar(string file, int cid, int setId, int poseId, int faceId, int w = 1600, int h = 2133)
            {
                Clear();
                activeActor = PrismCharacterAssemblerEditor.Assemble(cid, setId, null, null, null, null);
                activeActor.transform.SetPositionAndRotation(kitchenStand, kitchenRot);
                var dress = activeActor.transform.GetChild(0);
                var anim = dress.GetComponent<Animator>();
                activeAvatar = (Avatar)Gate("BuildPrismHumanoidAvatar", dress.gameObject);
                anim.avatar = activeAvatar; anim.applyRootMotion = false; anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;

                int mt = (int)table["characterMotionTypes"][cid.ToString()];
                string hash = (string)table["poses"][$"{mt:00}"][poseId.ToString()];
                var clip = LoadBundle(hash, bundles).LoadAllAssets<AnimationClip>().First();
                activeGraph = PlayableGraph.Create("SkinFix_" + cid);
                activeGraph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                var output = AnimationPlayableOutput.Create(activeGraph, "Anim", anim);
                var playable = AnimationClipPlayable.Create(activeGraph, clip);
                playable.SetApplyFootIK(true);
                output.SetSourcePlayable(playable);
                activeGraph.Play();
                playable.SetTime(0.05f);
                activeGraph.Evaluate(0f);

                var hips = dress.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name.Equals("Hips", StringComparison.OrdinalIgnoreCase));
                if (hips)
                {
                    Vector3 d = hips.position - kitchenStand;
                    activeActor.transform.position = new Vector3(kitchenStand.x - d.x, kitchenStand.y, kitchenStand.z - d.z);
                }
                ApplyPerCharaPhotoFace(activeActor.GetComponent<PrismExpressionAndMouthDriver>(), table, cid, faceId);
                Gate("SyncConstraintsAndSkin", activeActor);
                AlignDropShadowUnderFeet(activeActor, shadowY);
                var cloth = activeActor.GetComponent<PrismClothAndColliderDriver>();
                if (cloth) { cloth.floorY = groundY; cloth.ResetToRestAndWarmup(60); }

                Gate("AimCamera", cam, camPos00, camAim00, 46f);
                Capture4KMSAA4(cam, w, h, skinDir, file);
            }

            try
            {
                RenderChar("S01_Hana_27SYOU_SkinFix.png", 27, 27001, 2, 1, 1600, 2133);
                RenderChar("S02_Mano_0617_SkinFix.png", 1, 1010, 6, 1, 2160, 2160);
                RenderChar("S03_Yuika_07PL01_SkinFix.png", 7, 707001, 6, 1, 1600, 2133);
                RenderChar("S04_Luka_26PL01_SkinFix.png", 26, 726001, 1, 1, 1600, 2133);
                Debug.Log("[SkinToneFixVerify4K] COMPLETE_4_SHOTS");
            }
            finally
            {
                Clear();
                foreach (var b in bundles.Values) if (b) b.Unload(true);
            }
        }

        [MenuItem("PRISM/Rebuild Standard Prefabs (Fuyuko 718001, Toru 20032, Mano 1010 & 1002)")]
        public static void BatchRebuildStandardPrefabs()
        {
            const string reportPath = @"D:\283_World\_review_packs\m1_cloth_physics_4k\standard_prefabs_rebuild_audit.txt";
            Directory.CreateDirectory(Path.GetDirectoryName(reportPath));

            var targets = new (string label, int charaId, int costumeSetId, bool expectLiveShoes)[]
            {
                ("Fuyuko (18 / 718001)", 18, 718001, true),
                ("Toru (20 / 20032)", 20, 20032, false),
                ("Mano (01 / 1010 Ref-01 BOWGIL)", 1, 1010, true),
                ("Mano (01 / 1002 BOWG)", 1, 1002, true),
            };

            var sb = new StringBuilder();
            sb.AppendLine("=== PRISM Standard Character Prefabs Rebuild & Cold-Load Audit ===");
            sb.AppendLine($"Timestamp: {DateTime.Now:yyyy-MM-dd HH:mm:ss}");
            sb.AppendLine();

            var savedPaths = new List<(string label, int charaId, int costumeSetId, bool expectLiveShoes, string prefabPath)>();
            int failCount = 0;

            // Phase 1: Re-assemble & overwrite prefabs via latest PrismCharacterAssemblerEditor
            foreach (var t in targets)
            {
                GameObject assembled = null;
                try
                {
                    assembled = PrismCharacterAssemblerEditor.Assemble(t.charaId, t.costumeSetId, null, null, null, null);
                    string prefabPath = PrefabUtility.GetPrefabAssetPathOfNearestInstanceRoot(assembled);
                    if (string.IsNullOrEmpty(prefabPath))
                        throw new InvalidOperationException($"Assemble did not connect prefab for {t.label}");
                    savedPaths.Add((t.label, t.charaId, t.costumeSetId, t.expectLiveShoes, prefabPath));
                }
                finally
                {
                    if (assembled) Object.DestroyImmediate(assembled);
                }
            }

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

            // Phase 2: Cold-load each saved prefab from disk and audit all components & materials
            foreach (var item in savedPaths)
            {
                sb.AppendLine($"--- {item.label} ---");
                sb.AppendLine($"PrefabAssetPath: {item.prefabPath}");
                string absPath = Path.GetFullPath(item.prefabPath);
                var fi = new FileInfo(absPath);
                sb.AppendLine($"DiskFile: {absPath} ({fi.Length:N0} bytes, LastWrite={fi.LastWriteTime:yyyy-MM-dd HH:mm:ss})");

                var prefabAsset = AssetDatabase.LoadAssetAtPath<GameObject>(item.prefabPath);
                if (!prefabAsset)
                {
                    sb.AppendLine("[FAIL] AssetDatabase.LoadAssetAtPath returned null!");
                    failCount++;
                    continue;
                }

                GameObject inst = null;
                try
                {
                    inst = Object.Instantiate(prefabAsset);
                    inst.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);

                    // 1. Modules / children
                    var topChildren = Enumerable.Range(0, inst.transform.childCount)
                        .Select(i => inst.transform.GetChild(i).name).ToArray();
                    sb.AppendLine($"Modules ({topChildren.Length}): {string.Join(", ", topChildren)}");
                    sb.AppendLine($"RootScale: {inst.transform.localScale:F4}");

                    // 2. PrismClothAndColliderDriver check
                    var cloth = inst.GetComponent<PrismClothAndColliderDriver>();
                    if (!cloth || !cloth.enabled)
                    {
                        sb.AppendLine("[FAIL] Missing or disabled PrismClothAndColliderDriver!");
                        failCount++;
                    }
                    else
                    {
                        int colTotal = cloth.colliders?.Count ?? 0;
                        int colNull = cloth.colliders?.Count(c => c == null || c.bone == null) ?? 0;
                        int grpTotal = cloth.clothGroups?.Count ?? 0;
                        int magCloth = cloth.clothGroups?.Count(g => g.sourceType == PrismClothAndColliderDriver.ClothSourceType.MagicaBoneCloth) ?? 0;
                        int magSpring = cloth.clothGroups?.Count(g => g.sourceType == PrismClothAndColliderDriver.ClothSourceType.MagicaBoneSpring) ?? 0;
                        int swayCount = cloth.clothGroups?.Count(g => g.sourceType == PrismClothAndColliderDriver.ClothSourceType.PrismSwayString) ?? 0;
                        int skirtGrps = cloth.clothGroups?.Count(g => g.isSkirtGroup) ?? 0;
                        int skirtConstraints = cloth.clothGroups?.Count(g => g.hasSkirtConstraint) ?? 0;
                        int chainTotal = cloth.clothGroups?.Sum(g => g.chains?.Count ?? 0) ?? 0;
                        int nodeTotal = cloth.clothGroups?.Sum(g => g.chains?.Sum(c => c.nodes?.Count ?? 0) ?? 0) ?? 0;
                        int nodeNull = cloth.clothGroups?.Sum(g => g.chains?.Sum(c => c.nodes?.Count(n => n == null || n.bone == null) ?? 0) ?? 0) ?? 0;
                        int hlinkTotal = cloth.clothGroups?.Sum(g => g.horizontalLinks?.Count ?? 0) ?? 0;

                        cloth.ResetToRestAndWarmup(30);
                        string penSummary = MeasureSkirtLegPenetration(cloth, "BindWarmup");

                        bool clothOk = colTotal > 0 && colNull == 0 && grpTotal > 0 && nodeTotal > 0 && nodeNull == 0;
                        if (!clothOk) failCount++;
                        sb.AppendLine($"ClothDriver: {(clothOk ? "PASS" : "FAIL")} | Colliders={colTotal} (nullBones={colNull}) | Groups={grpTotal} (BoneCloth={magCloth}, BoneSpring={magSpring}, SwayString={swayCount}, SkirtGroups={skirtGrps}, SkirtConstraints={skirtConstraints}) | Chains={chainTotal}, Nodes={nodeTotal} (nullBones={nodeNull}), HLinks={hlinkTotal} | {penSummary}");
                        foreach (var g in cloth.clothGroups)
                        {
                            string cats = g.collideCategories != null ? string.Join(",", g.collideCategories) : "";
                            sb.AppendLine($"  - Group [{g.sourceType}] {g.groupName}: chains={g.chains.Count}, hlinks={g.horizontalLinks.Count}, skirt={g.isSkirtGroup}, skirtCstr={g.hasSkirtConstraint}, hair={g.isHairGroup}, grav={g.gravity:F2}, falloff={g.gravityFalloff:F2}, cats=[{cats}]");
                        }
                    }

                    // 3. PrismExpressionAndMouthDriver check
                    var expr = inst.GetComponent<PrismExpressionAndMouthDriver>();
                    bool exprOk = expr && expr.head != null && expr.regularHair != null;
                    if (!exprOk) failCount++;
                    sb.AppendLine($"ExpressionDriver: {(exprOk ? "PASS" : "FAIL")} | head={(expr && expr.head ? expr.head.name : "NULL")}, regularHair={(expr && expr.regularHair ? expr.regularHair.name : "NULL")}");

                    // 4. PlaneDropShadow check (URP/Unlit Transparent q=3002, ZWrite=0, Cull=0, built-in ZTest=LEqual)
                    var dropShadow = inst.transform.Find("PlaneDropShadow");
                    var dsMr = dropShadow ? dropShadow.GetComponent<MeshRenderer>() : null;
                    var dsMat = dsMr ? dsMr.sharedMaterial : null;
                    string dsShader = dsMat && dsMat.shader ? dsMat.shader.name : "NULL";
                    int dsQueue = dsMat ? dsMat.renderQueue : -1;
                    float dsSurface = (dsMat && dsMat.HasProperty("_Surface")) ? dsMat.GetFloat("_Surface") : -1f;
                    float dsZWrite = (dsMat && dsMat.HasProperty("_ZWrite")) ? dsMat.GetFloat("_ZWrite") : -1f;
                    float dsCull = (dsMat && dsMat.HasProperty("_Cull")) ? dsMat.GetFloat("_Cull") : -1f;
                    bool dsHasTex = dsMat && dsMat.HasProperty("_BaseMap") && dsMat.GetTexture("_BaseMap") != null;
                    bool dsOk = dropShadow && dsMat && dsShader == "Universal Render Pipeline/Unlit" && dsQueue == 3002 && dsSurface == 1f && dsZWrite == 0f && dsCull == 0f && dsHasTex;
                    if (!dsOk) failCount++;
                    sb.AppendLine($"PlaneDropShadow: {(dsOk ? "PASS" : "FAIL")} | shader={dsShader}, queue={dsQueue}, Surface={dsSurface}, ZWrite={dsZWrite}, Cull={dsCull}, hasBaseMap={dsHasTex}");

                    // 5. Shoes vs RoomShoes check
                    Transform shoesTr = inst.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name.Equals("shoes", StringComparison.OrdinalIgnoreCase));
                    Transform roomShoesTr = inst.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name.Equals("RoomShoes", StringComparison.OrdinalIgnoreCase));
                    bool shoesOk = true;
                    if (shoesTr && roomShoesTr)
                        shoesOk = (shoesTr.gameObject.activeSelf == item.expectLiveShoes) && (roomShoesTr.gameObject.activeSelf == !item.expectLiveShoes);
                    if (!shoesOk) failCount++;
                    sb.AppendLine($"FootwearRule: {(shoesOk ? "PASS" : "FAIL")} | expectLive={item.expectLiveShoes} | shoes={(shoesTr ? shoesTr.gameObject.activeSelf.ToString() : "N/A")}, RoomShoes={(roomShoesTr ? roomShoesTr.gameObject.activeSelf.ToString() : "N/A")}");

                    // 6. Isolated per-idol skin/face materials check
                    string expectedSuffix = $"_c{item.charaId:00}.mat";
                    var skinMats = new HashSet<Material>();
                    int nullMatSlots = 0, badSkinQuality = 0;
                    foreach (var smr in inst.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                    {
                        if (smr.quality != SkinQuality.Bone4) badSkinQuality++;
                        foreach (var m in smr.sharedMaterials)
                        {
                            if (!m) { nullMatSlots++; continue; }
                            string mp = AssetDatabase.GetAssetPath(m);
                            string mn = m.name.ToLowerInvariant();
                            if (mn.Contains("skin") || mn.Contains("m_face") || mp.EndsWith(expectedSuffix, StringComparison.OrdinalIgnoreCase))
                                skinMats.Add(m);
                        }
                    }
                    bool skinIsolatedOk = skinMats.Count > 0 && skinMats.All(m => AssetDatabase.GetAssetPath(m).EndsWith(expectedSuffix, StringComparison.OrdinalIgnoreCase));
                    if (!skinIsolatedOk || nullMatSlots > 0 || badSkinQuality > 0) failCount++;
                    sb.AppendLine($"SkinToneIsolation: {(skinIsolatedOk ? "PASS" : "FAIL")} | expectedSuffix={expectedSuffix}, matchedMats={skinMats.Count}, nullMatSlots={nullMatSlots}, nonBone4SMR={badSkinQuality}");
                    foreach (var m in skinMats.OrderBy(x => x.name))
                    {
                        string mp = AssetDatabase.GetAssetPath(m);
                        string brightHex = m.HasProperty("_BrightColor") ? "#" + ColorUtility.ToHtmlStringRGB(m.GetColor("_BrightColor")) : "N/A";
                        string darkHex = m.HasProperty("_DarkColor") ? "#" + ColorUtility.ToHtmlStringRGB(m.GetColor("_DarkColor")) : "N/A";
                        float sheer = m.HasProperty("_StockingSheer") ? m.GetFloat("_StockingSheer") : -1f;
                        sb.AppendLine($"  - Mat {Path.GetFileName(mp)}: Bright={brightHex}, Dark={darkHex}, StockingSheer={sheer:F1}");
                    }

                    sb.AppendLine();
                }
                finally
                {
                    if (inst) Object.DestroyImmediate(inst);
                }
            }

            sb.AppendLine($"=== SUMMARY: {savedPaths.Count} prefabs rebuilt, failCount={failCount} ===");
            File.WriteAllText(reportPath, sb.ToString(), new UTF8Encoding(false));
            Debug.Log(sb.ToString());
            if (failCount > 0)
                throw new InvalidOperationException($"[RebuildStandardPrefabs] FAILED with {failCount} audit errors! See {reportPath}");
            Debug.Log("[RebuildStandardPrefabs] COMPLETE_ALL_PASSED");
        }

        static void CaptureSharpSSAA4K(Camera cam, int outW, int outH, float ssaaScale, string dir, string file)
        {
            Directory.CreateDirectory(dir);
            int rw = Mathf.RoundToInt(outW * ssaaScale);
            int rh = Mathf.RoundToInt(outH * ssaaScale);
            if (GraphicsSettings.currentRenderPipeline is UniversalRenderPipelineAsset urp)
            {
                urp.renderScale = 1.0f;
                urp.upscalingFilter = UpscalingFilterSelection.Point;
                urp.msaaSampleCount = 4;
            }
            var camData = cam.GetUniversalAdditionalCameraData();
            bool prevPost = camData && camData.renderPostProcessing;
            var prevAA = camData ? camData.antialiasing : AntialiasingMode.None;
            if (camData)
            {
                camData.renderPostProcessing = false;
                camData.antialiasing = AntialiasingMode.None;
                camData.requiresDepthTexture = true;
            }
            var desc = new RenderTextureDescriptor(rw, rh, GraphicsFormat.R8G8B8A8_UNorm, GraphicsFormat.D32_SFloat_S8_UInt)
            {
                msaaSamples = 4,
                useMipMap = false,
                autoGenerateMips = false,
                sRGB = false,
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
                var tex = new Texture2D(rw, rh, TextureFormat.RGBA32, false, false);
                tex.ReadPixels(new Rect(0, 0, rw, rh), 0, 0, false);
                tex.Apply(false, false);
                File.WriteAllBytes(Path.Combine(dir, file), tex.EncodeToPNG());
                Object.DestroyImmediate(tex);
            }
            finally
            {
                cam.targetTexture = prevT;
                cam.allowMSAA = prevMsaa;
                RenderTexture.active = prevA;
                rt.Release();
                Object.DestroyImmediate(rt);
                if (camData)
                {
                    camData.renderPostProcessing = prevPost;
                    camData.antialiasing = prevAA;
                }
            }
        }

        [MenuItem("PRISM/Leg3 Unlock Audit (28 Idols + 4-Shot SSAA 4K + Hana Slit Diag)")]
        public static void BatchRunLeg3UnlockAuditAndVerify4K()
        {
            const string packRoot = @"D:\283_World\_review_packs\leg3_unlock_verify_4k";
            string rawDir = Path.Combine(packRoot, "raw");
            string auditFile = Path.Combine(packRoot, "leg3_audit.txt");
            Directory.CreateDirectory(rawDir);

            var sb = new StringBuilder();
            sb.AppendLine("=== LEG 3: Full Costume Unlock + 28-Idol Safety Audit + Hana Slit Diagnosis ===");
            sb.AppendLine($"Timestamp: {DateTime.Now:yyyy-MM-dd HH:mm:ss}");
            sb.AppendLine();

            // -----------------------------------------------------------------
            // PART 1: Full 28-idol assembly safety audit (cid 1..28 + extra Amana sets)
            // -----------------------------------------------------------------
            const string tablesDir = @"D:\prism_game\05_Decoded_Extras\06_masterdata_tables";
            var csets = JArray.Parse(File.ReadAllText(Path.Combine(tablesDir, "CostumeSets.json")));
            var costumes = JArray.Parse(File.ReadAllText(Path.Combine(tablesDir, "Costumes.json")))
                .OfType<JObject>().ToDictionary(r => (int)r["Id"]);
            var cres = JArray.Parse(File.ReadAllText(Path.Combine(tablesDir, "CostumeResources.json")))
                .OfType<JObject>().ToDictionary(r => (int)r["Id"]);

            int pass28 = 0, fail28 = 0;
            sb.AppendLine("--- PART 1: 28-Idol Assembly Sweep ---");
            for (int cid = 1; cid <= 28; cid++)
            {
                // Pick first valid CostumeSet for this idol whose dress FBX & prefab.json exist
                int chosenSet = -1;
                string chosenDress = "";
                foreach (JObject s in csets)
                {
                    int mcId = (int)s["MstCostumeId"];
                    if (!costumes.TryGetValue(mcId, out var c)) continue;
                    if ((int?)c["MstCharacterInfoId"] != cid) continue;
                    int rId = (int)c["ResourceId"];
                    if (!cres.TryGetValue(rId, out var cr)) continue;
                    string dn = "m_dress" + ((string)cr["PrefabName"]).ToLowerInvariant() + "_00";
                    if (Directory.Exists(Path.Combine(PrismCharacterAssemblerEditor.Models, "03_dresses", dn)) &&
                        File.Exists(Path.Combine(PrismCharacterAssemblerEditor.ByPath, dn + ".prefab.json")))
                    {
                        chosenSet = (int)s["Id"];
                        chosenDress = dn;
                        break;
                    }
                }
                GameObject go = null;
                try
                {
                    if (chosenSet < 0) throw new InvalidDataException($"No valid CostumeSet found for cid={cid}");
                    go = PrismCharacterAssemblerEditor.Assemble(cid, chosenSet, null, null, null, null);
                    var cloth = go.GetComponent<PrismClothAndColliderDriver>();
                    var expr = go.GetComponent<PrismExpressionAndMouthDriver>();
                    int nullMats = go.GetComponentsInChildren<Renderer>(true)
                        .Where(r => r.gameObject.activeInHierarchy && r.enabled)
                        .Sum(r => r.sharedMaterials.Count(m => m == null));
                    bool ok = cloth != null && expr != null && nullMats == 0;
                    if (ok) pass28++; else fail28++;
                    sb.AppendLine($"  cid={cid:00} set={chosenSet} dress={chosenDress}: {(ok ? "PASS" : "FAIL")} (cols={cloth?.colliders.Count ?? 0}, grps={cloth?.clothGroups.Count ?? 0}, activeNullMats={nullMats})");
                }
                catch (Exception ex)
                {
                    fail28++;
                    sb.AppendLine($"  cid={cid:00} set={chosenSet} dress={chosenDress}: FAIL -> {ex.GetType().Name}: {ex.Message}");
                }
                finally { if (go) Object.DestroyImmediate(go); }
            }

            // Extra Amana (cid=14) multi-costume check
            sb.AppendLine("\n--- Extra Amana (cid=14) Multi-Costume Check ---");
            foreach (int amanaSet in new[] { 14001, 14002, 14004, 14010 })
            {
                GameObject go = null;
                try
                {
                    go = PrismCharacterAssemblerEditor.Assemble(14, amanaSet, null, null, null, null);
                    var atama = go.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name.Equals("ATAMA_shadow", StringComparison.OrdinalIgnoreCase));
                    bool atamaDisabled = atama == null || !atama.gameObject.activeSelf;
                    sb.AppendLine($"  Amana set={amanaSet}: PASS (ATAMA_shadow disabled={atamaDisabled})");
                }
                catch (Exception ex)
                {
                    fail28++;
                    sb.AppendLine($"  Amana set={amanaSet}: FAIL -> {ex.GetType().Name}: {ex.Message}");
                }
                finally { if (go) Object.DestroyImmediate(go); }
            }
            sb.AppendLine($"28-Idol Sweep Summary: PASS={pass28}/28, FAIL={fail28}\n");

            // -----------------------------------------------------------------
            // PART 2: Hana 27SYOU Left-Leg Skirt Slit Mesh / Tangent / Outline Diagnosis
            // -----------------------------------------------------------------
            sb.AppendLine("--- PART 2: Hana 27SYOU (m_dress_0680_27syou_00) Slit Geometry Diagnosis ---");
            GameObject hanaDiag = null;
            try
            {
                hanaDiag = PrismCharacterAssemblerEditor.Assemble(27, 27001, null, null, null, null);
                var dressSmr = hanaDiag.GetComponentsInChildren<SkinnedMeshRenderer>(true)
                    .FirstOrDefault(r => r.name.Equals("dress", StringComparison.OrdinalIgnoreCase));
                if (dressSmr && dressSmr.sharedMesh)
                {
                    var m = dressSmr.sharedMesh;
                    var v = m.vertices;
                    var n = m.normals;
                    var t = m.tangents;
                    var uv = m.uv;
                    var col = m.colors;
                    int opposingVerts = 0, flippedTangents = 0, slitFlipped = 0;
                    // Check coincident vertices with opposing normals!
                    var byPos = new Dictionary<Vector3, List<int>>(v.Length);
                    for (int i = 0; i < v.Length; i++)
                    {
                        if (!byPos.TryGetValue(v[i], out var list)) { list = new List<int>(); byPos[v[i]] = list; }
                        list.Add(i);
                    }
                    foreach (var kv in byPos)
                    {
                        if (kv.Value.Count < 2) continue;
                        for (int a = 0; a < kv.Value.Count; a++)
                            for (int b = a + 1; b < kv.Value.Count; b++)
                                if (Vector3.Dot(n[kv.Value[a]], n[kv.Value[b]]) < -0.3f) opposingVerts++;
                    }
                    for (int i = 0; i < v.Length; i++)
                    {
                        Vector3 tn = new Vector3(t[i].x, t[i].y, t[i].z);
                        float d = Vector3.Dot(n[i], tn);
                        if (d < 0f)
                        {
                            flippedTangents++;
                            // Check if in skirt region (Maya/PRISM bone space or mesh space: print first few)
                            if (slitFlipped < 15)
                                sb.AppendLine($"  FlippedTangent v[{i}] pos={v[i]:F4} n={n[i]:F3} tan={tn:F3} dot={d:F3} uv={uv[i]:F3} col={(col.Length > i ? col[i].ToString("F2") : "none")}");
                            slitFlipped++;
                        }
                    }
                    sb.AppendLine($"  Hana dress mesh: verts={v.Length}, tris={m.triangles.Length / 3}, coincidentOpposingPairs={opposingVerts}, flippedTangents(dot<0)={flippedTangents}");
                    // Also check baked world-space mesh in bind pose for vertices near left-thigh slit
                    var baked = new Mesh();
                    dressSmr.BakeMesh(baked, true);
                    var bv = baked.vertices;
                    var bn = baked.normals;
                    int nearPairs = 0;
                    var skirtVerts = new List<int>();
                    for (int i = 0; i < bv.Length; i++)
                    {
                        Vector3 wp = dressSmr.transform.TransformPoint(bv[i]);
                        if (wp.y > 0.55f && wp.y < 0.90f && wp.x < -0.02f) skirtVerts.Add(i);
                    }
                    for (int a = 0; a < skirtVerts.Count; a++)
                    {
                        int ia = skirtVerts[a];
                        for (int b = a + 1; b < skirtVerts.Count; b++)
                        {
                            int ib = skirtVerts[b];
                            float dist = Vector3.Distance(bv[ia], bv[ib]);
                            if (dist > 0.0001f && dist < 0.004f && Vector3.Dot(bn[ia], bn[ib]) < -0.5f)
                                nearPairs++;
                        }
                    }
                    sb.AppendLine($"  Hana left-skirt zone (y 0.55..0.90, x<-0.02): verts={skirtVerts.Count}, thinOpposingLayerPairs(<4mm)={nearPairs}");
                    Object.DestroyImmediate(baked);
                }
            }
            finally { if (hanaDiag) Object.DestroyImmediate(hanaDiag); }

            // -----------------------------------------------------------------
            // PART 3: 4-Shot Stage 3 1.5x SSAA + 4x MSAA Verification Pack (+ Hana Slit Crop)
            // -----------------------------------------------------------------
            sb.AppendLine("\n--- PART 3: 4-Shot Stage 3 1.5x SSAA + 4x MSAA Verification Pack ---");
            PrismCharacterAssemblerEditor.Benchmark();
            var table = JObject.Parse(File.ReadAllText(TablePath, Encoding.UTF8));
            var globals = Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            var bench = Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            var cam = Camera.main ?? Object.FindFirstObjectByType<Camera>();
            if (bench) Object.DestroyImmediate(bench.gameObject);

            cam.clearFlags = CameraClearFlags.Skybox;
            globals.selfShadows = false;
            globals.shadowFilter = 2;
            globals.enablePhongTessellation = true;
            globals.skyMode = PrismCharacterGlobalManager.OfficeSkyMode.AnimeProceduralSkybox;
            globals.syncOfficeInterior = true;
            globals.SetRimEnvironment(PrismCharacterGlobalManager.RimEnvironmentMode.TightInterior, 1f, 0.85f);
            globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);

            float floorTopY = 0f;
            foreach (var mr in Object.FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None))
            {
                if (mr.name.IndexOf("floormat", StringComparison.OrdinalIgnoreCase) >= 0)
                    floorTopY = Mathf.Max(floorTopY, mr.bounds.max.y);
            }
            float groundY = -0.001f;
            float shadowY = Mathf.Max(groundY, floorTopY) + 0.004f;
            Vector3 kitchenStand = new Vector3(-0.85f, groundY, -0.30f);
            Quaternion kitchenRot = Quaternion.Euler(0f, 84f, 0f);
            Vector3 camPos00 = new Vector3(1.12f, 1.82f, -0.10f);
            Vector3 camAim00 = new Vector3(-0.85f, 0.99f, -0.34f);

            var bundles = new Dictionary<string, AssetBundle>();
            GameObject activeActor = null;
            PlayableGraph activeGraph = default;
            Avatar activeAvatar = null;

            void Clear()
            {
                if (activeGraph.IsValid()) activeGraph.Destroy();
                if (activeAvatar) Object.DestroyImmediate(activeAvatar);
                if (activeActor) Object.DestroyImmediate(activeActor);
                activeActor = null; activeAvatar = null;
            }

            var charInfos = JArray.Parse(File.ReadAllText(Path.Combine(tablesDir, "CharacterInfos.json")))
                .OfType<JObject>().ToDictionary(r => (int)r["Id"]);

            void ShootShot(string file, int cid, int setId, int poseId, int faceId, Vector3? customCamPos = null, Vector3? customAim = null, float fov = 46f)
            {
                Clear();
                activeActor = PrismCharacterAssemblerEditor.Assemble(cid, setId, null, null, null, null);
                activeActor.transform.SetPositionAndRotation(kitchenStand, kitchenRot);
                var dress = activeActor.transform.GetChild(0);
                var anim = dress.GetComponent<Animator>();
                activeAvatar = (Avatar)Gate("BuildPrismHumanoidAvatar", dress.gameObject);
                anim.avatar = activeAvatar; anim.applyRootMotion = false; anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;

                int mt = (int?)table["characterMotionTypes"]?[cid.ToString()]
                    ?? (charInfos.TryGetValue(cid, out var ci) ? ((int?)ci["MotionType"] ?? 1) : 1);
                string hash = (string)table["poses"][$"{mt:00}"][poseId.ToString()];
                var clip = LoadBundle(hash, bundles).LoadAllAssets<AnimationClip>().First();
                activeGraph = PlayableGraph.Create("Leg3_" + cid);
                activeGraph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                var output = AnimationPlayableOutput.Create(activeGraph, "Anim", anim);
                var playable = AnimationClipPlayable.Create(activeGraph, clip);
                playable.SetApplyFootIK(true);
                output.SetSourcePlayable(playable);
                activeGraph.Play();
                playable.SetTime(0.05f);
                activeGraph.Evaluate(0f);

                var hips = dress.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name.Equals("Hips", StringComparison.OrdinalIgnoreCase));
                if (hips)
                {
                    Vector3 d = hips.position - kitchenStand;
                    activeActor.transform.position = new Vector3(kitchenStand.x - d.x, kitchenStand.y, kitchenStand.z - d.z);
                }
                ApplyPerCharaPhotoFace(activeActor.GetComponent<PrismExpressionAndMouthDriver>(), table, cid, faceId);
                Gate("SyncConstraintsAndSkin", activeActor);
                AlignDropShadowUnderFeet(activeActor, shadowY);
                var cloth = activeActor.GetComponent<PrismClothAndColliderDriver>();
                if (cloth) { cloth.floorY = groundY; cloth.ResetToRestAndWarmup(60); }

                Gate("AimCamera", cam, customCamPos ?? camPos00, customAim ?? camAim00, fov);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, rawDir, file);
                sb.AppendLine($"  Rendered {file} (cid={cid}, set={setId}, 1.5xSSAA+4xMSAA 3240x4320)");
            }

            try
            {
                // 1) Yuika cscn01 (previously failed cab-4f44a886 iridescent stage costume with _LightTex!)
                ShootShot("L01_Yuika_2128_cscn01_Iridescent.png", 7, 7040, 2, 1);
                // 2) Asahi 0498_17lnct (previously failed cab-ab4ab8ce *_bloom!)
                ShootShot("L02_Asahi_0498_17lnct_Bloom.png", 17, 217003, 1, 1);
                // 3) Meguru 2077_tourms (previously failed cab-ab4ab8ce *_bloom!)
                ShootShot("L03_Meguru_2077_tourms_Bloom.png", 3, 3043, 3, 1);
                // 4) Amana 0141_14anjr (previously failed m_head_14/ATAMA_shadow -> shadow_00.fbx!)
                ShootShot("L04_Amana_0141_14anjr_HeadFix.png", 14, 14001, 2, 1);
                sb.AppendLine("\n=== LEG 3 AUDIT COMPLETE ===");
                File.WriteAllText(auditFile, sb.ToString(), new UTF8Encoding(false));
                Debug.Log(sb.ToString());
                Debug.Log("[Leg3UnlockAudit4K] COMPLETE_ALL_SHOTS");
            }
            finally
            {
                Clear();
                foreach (var b in bundles.Values) if (b) b.Unload(true);
            }
        }

        public static void BatchDiagnoseHanaSlit()
        {
            const string outDir = @"D:\283_World\_review_packs\leg3_unlock_verify_4k\hana_slit_diag";
            Directory.CreateDirectory(outDir);
            PrismCharacterAssemblerEditor.Benchmark();
            var globals = Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            var bench = Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            var cam = Camera.main ?? Object.FindFirstObjectByType<Camera>();
            if (bench) Object.DestroyImmediate(bench.gameObject);

            cam.clearFlags = CameraClearFlags.Skybox;
            globals.selfShadows = false;
            globals.shadowFilter = 2;
            globals.enablePhongTessellation = true;
            globals.skyMode = PrismCharacterGlobalManager.OfficeSkyMode.AnimeProceduralSkybox;
            globals.syncOfficeInterior = true;
            globals.SetRimEnvironment(PrismCharacterGlobalManager.RimEnvironmentMode.TightInterior, 1f, 0.85f);
            globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);

            var hana = PrismCharacterAssemblerEditor.Assemble(27, 27001, null, null, null, null);
            try
            {
                hana.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
                Gate("SyncConstraintsAndSkin", hana);
                var cloth = hana.GetComponent<PrismClothAndColliderDriver>();
                if (cloth) cloth.ResetToRestAndWarmup(30);

                // Tight camera aimed straight at Hana's left-leg skirt slit (front-left)
                Gate("AimCamera", cam, new Vector3(-0.35f, 0.72f, 0.85f), new Vector3(-0.08f, 0.72f, 0.0f), 32f);
                Capture4KMSAA4(cam, 900, 900, outDir, "01_current_as_is.png");

                var dressSmr = hana.GetComponentsInChildren<SkinnedMeshRenderer>(true)
                    .First(r => r.name.Equals("dress", StringComparison.OrdinalIgnoreCase));
                var origMesh = dressSmr.sharedMesh;
                var mat = new Material(dressSmr.sharedMaterial);
                dressSmr.sharedMaterial = mat;

                // B: Disable LB_Outline02 on dress to isolate whether the dark brown shape is Outline vs Base
                mat.SetShaderPassEnabled("LB_Outline02", false);
                Capture4KMSAA4(cam, 900, 900, outDir, "02_no_outline_on_dress.png");
                mat.SetShaderPassEnabled("LB_Outline02", true);

                // C: Hemisphere-aware tangent welding in memory (no flipped tangents on coincident opposing sheets)
                var fixedMesh = Object.Instantiate(origMesh);
                var p = fixedMesh.vertices;
                var n = fixedMesh.normals;
                var byPos = new Dictionary<Vector3, List<int>>(p.Length);
                for (int i = 0; i < p.Length; i++)
                {
                    if (!byPos.TryGetValue(p[i], out var list)) { list = new List<int>(); byPos[p[i]] = list; }
                    list.Add(i);
                }
                var acc = new Vector3[p.Length];
                var indices = new List<int>();
                for (int sub = 0; sub < fixedMesh.subMeshCount; sub++)
                {
                    if (fixedMesh.GetTopology(sub) != MeshTopology.Triangles) continue;
                    fixedMesh.GetTriangles(indices, sub);
                    for (int i = 0; i < indices.Count; i += 3)
                    {
                        int i0 = indices[i], i1 = indices[i + 1], i2 = indices[i + 2];
                        Vector3 a = p[i0], b = p[i1], c = p[i2];
                        Vector3 cross = Vector3.Cross(b - a, c - a);
                        float area = cross.magnitude;
                        if (area <= 1e-20f) continue;
                        Vector3 triN = cross / area;
                        void AddHemi(int vi, Vector3 e0, Vector3 e1)
                        {
                            float w = Mathf.Atan2(area, Vector3.Dot(e0, e1));
                            foreach (int peer in byPos[p[vi]])
                                if (Vector3.Dot(n[peer], triN) > 0.1f)
                                    acc[peer] += triN * w;
                        }
                        AddHemi(i0, b - a, c - a);
                        AddHemi(i1, c - b, a - b);
                        AddHemi(i2, a - c, b - c);
                    }
                }
                var tans = new Vector4[p.Length];
                int stillFlipped = 0;
                for (int i = 0; i < p.Length; i++)
                {
                    Vector3 sm = acc[i].sqrMagnitude > 1e-12f ? acc[i].normalized : n[i];
                    if (Vector3.Dot(sm, n[i]) < 0f) { sm = n[i]; stillFlipped++; }
                    tans[i] = new Vector4(sm.x, sm.y, sm.z, 1f);
                }
                fixedMesh.tangents = tans;
                dressSmr.sharedMesh = fixedMesh;
                Capture4KMSAA4(cam, 900, 900, outDir, "03_hemi_welded_tangents.png");

                // D: Also test disabling Phong Tessellation (to see if Phong tess on thin double-sided skirt shifts layers)
                globals.enablePhongTessellation = false;
                dressSmr.sharedMesh = origMesh;
                Capture4KMSAA4(cam, 900, 900, outDir, "04_orig_no_tess.png");
                dressSmr.sharedMesh = fixedMesh;
                Capture4KMSAA4(cam, 900, 900, outDir, "05_hemi_no_tess.png");

                Debug.Log($"[HanaSlitDiag] DONE stillFlipped={stillFlipped}");
                Object.DestroyImmediate(fixedMesh);
                Object.DestroyImmediate(mat);
            }
            finally
            {
                if (hana) Object.DestroyImmediate(hana);
            }
        }
    }
}
