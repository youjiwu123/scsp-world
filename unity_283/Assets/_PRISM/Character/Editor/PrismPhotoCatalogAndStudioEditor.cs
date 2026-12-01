using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Playables;
using Object = UnityEngine.Object;

namespace Prism283.Editor
{
    /// <summary>
    /// Stage 1 Phase 1 (48-pose measurement + thumbnail contact sheet) and
    /// 4-Slot Mix-and-Match AI Photo Studio 4K real-shot verification runner.
    /// Strictly uses Dialogue B's public Assemble() & PrismClothAndColliderDriver.ResetToRestAndWarmup(30).
    /// </summary>
    public static class PrismPhotoCatalogAndStudioEditor
    {
        const string CacheDir = @"D:\SCSPDownloader\SCSPDownloader\.scsp-cache";
        const string ScenePath = "Assets/_PRISM/Generated/Fuyuko18AKZN_Office0010.unity";
        const string FuyukoClothPrefab = "Assets/_PRISM/Generated/Characters/m_dress_2163_18akzn_00_m_hair_18_001_00000.prefab";

        static readonly string RootDir = Path.GetFullPath(Application.dataPath + "/../..");
        static readonly string CatalogDir = Path.Combine(RootDir, "docs/drama_catalog_v1");
        static readonly string Phase1OutDir = Path.Combine(RootDir, "_review_packs/photo_studio_phase1");
        static readonly string Studio4KOutDir = Path.Combine(RootDir, "_review_packs/photo_studio_4k_samples");

        static object Gate(string name, params object[] args)
        {
            var m = typeof(PrismGateC1VerifierEditor).GetMethod(name, BindingFlags.NonPublic | BindingFlags.Static)
                ?? throw new MissingMethodException(name);
            return m.Invoke(null, args);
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

        static void FixBlendShapeArraySizes(GameObject go)
        {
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
        }

        static GameObject SpawnCharacterWithCloth(string preferredPrefab, int charaId, int? costumeSetId, int? dressResId = null)
        {
            var prefab = !string.IsNullOrEmpty(preferredPrefab)
                ? AssetDatabase.LoadAssetAtPath<GameObject>(preferredPrefab)
                : null;
            bool hasCloth = prefab != null && prefab.GetComponentInChildren<PrismClothAndColliderDriver>(true) != null;

            GameObject go;
            if (hasCloth)
            {
                var holder = new GameObject("StudioInitHolder");
                holder.SetActive(false);
                try
                {
                    go = Object.Instantiate(prefab, holder.transform, false);
                    FixBlendShapeArraySizes(go);
                    go.transform.SetParent(null, false);
                }
                finally { Object.DestroyImmediate(holder); }
            }
            else
            {
                // Read-only invocation of Dialogue B's official Assembler to attach PrismClothAndColliderDriver
                go = PrismCharacterAssemblerEditor.Assemble(charaId, costumeSetId, dressResId, null, null);
                FixBlendShapeArraySizes(go);
            }
            go.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
            return go;
        }

        static RenderTexture MakeRT(int w, int h)
        {
            var d = new RenderTextureDescriptor(w, h, GraphicsFormat.R8G8B8A8_UNorm, GraphicsFormat.D32_SFloat_S8_UInt)
            { msaaSamples = 1, useMipMap = false, autoGenerateMips = false, sRGB = false };
            var rt = new RenderTexture(d);
            rt.Create();
            return rt;
        }

        static void RenderToFile(Camera cam, RenderTexture rt, Texture2D tex, string outPath, bool asPng)
        {
            var prevT = cam.targetTexture;
            var prevA = RenderTexture.active;
            try
            {
                cam.targetTexture = rt;
                cam.Render();
                RenderTexture.active = rt;
                tex.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0, false);
                tex.Apply(false, false);
                File.WriteAllBytes(outPath, asPng ? tex.EncodeToPNG() : tex.EncodeToJPG(93));
            }
            finally
            {
                cam.targetTexture = prevT;
                RenderTexture.active = prevA;
            }
        }

        // =========================================================================
        // DIAGNOSTIC PROBE: Measure Sofa Cross-Section, Car 2080 Bounds, Stand FootY
        // =========================================================================
        public static void BatchInspectGeometryAndPoses()
        {
            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var office = GameObject.Find("DioramaBackground_0001_0101");
            if (!office) throw new InvalidOperationException("Missing office scene");

            var sb = new StringBuilder();
            sb.AppendLine("=== SOFA RAYCAST PROFILE (X = -0.45, -0.08, +0.20) ===");
            var tempCols = new List<MeshCollider>();
            foreach (var mf in office.GetComponentsInChildren<MeshFilter>(true))
            {
                if (!mf.sharedMesh) continue;
                string n = mf.name;
                if (n.IndexOf("sofa", StringComparison.OrdinalIgnoreCase) < 0 && n.IndexOf("table_wood", StringComparison.OrdinalIgnoreCase) < 0)
                    continue;
                var mc = mf.gameObject.GetComponent<MeshCollider>();
                if (!mc) mc = mf.gameObject.AddComponent<MeshCollider>();
                mc.sharedMesh = mf.sharedMesh;
                tempCols.Add(mc);
            }
            Physics.SyncTransforms();
            foreach (float sx in new[] { -0.45f, -0.08f, 0.20f })
            {
                sb.AppendLine($"  Slice X={sx:F2}:");
                // Vertical rays from Y=1.2 down to Y=0 along Z = -2.25 .. -0.80 step 0.10
                for (float sz = -2.25f; sz <= -0.80f; sz += 0.10f)
                {
                    if (Physics.Raycast(new Vector3(sx, 1.20f, sz), Vector3.down, out var hit, 1.3f))
                    {
                        if (hit.collider.name.IndexOf("sofa", StringComparison.OrdinalIgnoreCase) >= 0 ||
                            hit.collider.name.IndexOf("table_wood", StringComparison.OrdinalIgnoreCase) >= 0)
                            sb.AppendLine($"    Z={sz:F2} -> topY={hit.point.y:F3} ({hit.collider.name})");
                    }
                }
                // Horizontal ray forward (+Z) at shin height Y=0.25 from Z=-2.1 to Z=-0.8
                if (Physics.Raycast(new Vector3(sx, 0.25f, -0.80f), Vector3.back, out var shinHit, 1.5f))
                    sb.AppendLine($"    Front hit at Y=0.25 from front: Z={shinHit.point.z:F3} ({shinHit.collider.name})");
                if (Physics.Raycast(new Vector3(sx, 0.56f, -1.30f), Vector3.back, out var backHit, 1.2f))
                    sb.AppendLine($"    Backrest front hit at Y=0.56: Z={backHit.point.z:F3} ({backHit.collider.name})");
            }
            foreach (var mc in tempCols) Object.DestroyImmediate(mc);

            // Inspect BgModel_2080.fbx * 100 with queriesHitBackfaces=true to map car seats, floor, and dashboard
            sb.AppendLine("\n=== BGMODEL_2080 CAR INTERIOR RAYCAST (Scale=100) ===");
            string carFbxSrc = @"D:\prism_game\01_3D_Models\04_accessories_props\bgmodel_2080\BgModel_2080.fbx";
            string carAssetDir = "Assets/_PRISM/Generated/Scenes/BgModel_2080";
            PrismCharacterAssemblerEditor.Folder(carAssetDir);
            string carAssetPath = carAssetDir + "/BgModel_2080.fbx";
            PrismCharacterAssemblerEditor.WriteAsset(carAssetPath, File.ReadAllBytes(carFbxSrc));
            var carPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(carAssetPath);
            if (carPrefab)
            {
                var carInst = (GameObject)PrefabUtility.InstantiatePrefab(carPrefab);
                carInst.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
                carInst.transform.localScale = Vector3.one * 100f;
                bool prevBackface = Physics.queriesHitBackfaces;
                Physics.queriesHitBackfaces = true;
                try
                {
                    foreach (var mf in carInst.GetComponentsInChildren<MeshFilter>(true))
                    {
                        var r = mf.GetComponent<Renderer>();
                        var b = r ? r.bounds : new Bounds();
                        sb.AppendLine($"  {mf.name}: boundsMin={b.min:F3} boundsMax={b.max:F3}");
                        if (mf.sharedMesh)
                        {
                            var mc = mf.gameObject.GetComponent<MeshCollider>();
                            if (!mc) mc = mf.gameObject.AddComponent<MeshCollider>();
                            mc.sharedMesh = mf.sharedMesh;
                        }
                    }
                    Physics.SyncTransforms();
                    foreach (float cx in new[] { -0.42f, -0.32f, 0.0f, 0.32f, 0.42f })
                    {
                        for (float cz = -0.10f; cz <= 2.50f; cz += 0.20f)
                        {
                            var hits = Physics.RaycastAll(new Vector3(cx, 1.35f, cz), Vector3.down, 1.4f)
                                .OrderByDescending(h => h.point.y).ToArray();
                            string hs = string.Join(", ", hits.Select(h => $"{h.point.y:F3}({h.collider.name})"));
                            if (!string.IsNullOrEmpty(hs))
                                sb.AppendLine($"    CarIn({cx:F2}, {cz:F2}) -> {hs}");
                        }
                    }
                }
                finally
                {
                    Physics.queriesHitBackfaces = prevBackface;
                    Object.DestroyImmediate(carInst);
                }
            }

            // Verify admot_dress_sitwait06_0021_18pl01 applied to Hips.gameObject!
            var admB = LoadUnityFsBundle("4JWPX6HLVFMSTNDRXFCSFEIJN4");
            try
            {
                var admClip = admB.LoadAllAssets<AnimationClip>().FirstOrDefault();
                if (admClip)
                {
                    var go21 = SpawnCharacterWithCloth("Assets/_PRISM/Generated/Characters/m_dress_0021_18pl01_00_m_hair_18_001_00000.prefab", 18, 718001);
                    var hips21 = go21.GetComponentsInChildren<Transform>(true).First(t => t.name.Equals("Hips", StringComparison.OrdinalIgnoreCase)).gameObject;
                    var skirtBefore = go21.GetComponentsInChildren<Transform>(true).Where(t => t.name.StartsWith("Skirt_")).ToDictionary(t => t.name, t => t.localEulerAngles);
                    admClip.SampleAnimation(hips21, 0.5f);
                    var skirtAfterHips = go21.GetComponentsInChildren<Transform>(true).Where(t => t.name.StartsWith("Skirt_")).ToDictionary(t => t.name, t => t.localEulerAngles);
                    int changedHips = skirtBefore.Count(kv => Vector3.Distance(kv.Value, skirtAfterHips[kv.Key]) > 0.1f);
                    sb.AppendLine($"\n=== ADMOT SAMPLE ON HIPS ({admClip.name}) changedOnHips={changedHips}/{skirtBefore.Count} ===");
                    foreach (var kv in skirtBefore.Take(12))
                        sb.AppendLine($"  {kv.Key}: before={kv.Value:F1} -> afterHips={skirtAfterHips[kv.Key]:F1}");
                    Object.DestroyImmediate(go21);
                }
            }
            finally { admB.Unload(true); }

            string probeOut = Path.Combine(Studio4KOutDir, "geometry_and_pose_probe.txt");
            Directory.CreateDirectory(Studio4KOutDir);
            File.WriteAllText(probeOut, sb.ToString(), new UTF8Encoding(false));
            Debug.Log("[Probe] WROTE " + probeOut);
        }

        public static void BatchRunPhotoMenuAnd4K()
        {
            BatchMeasureAndRenderPhotoMenu48();
            BatchRender4KPhotoStudioSamples();
            Debug.Log("[PhotoStudio] MENU_AND_4K_COMPLETE");
        }

        public static void BatchRunStage1All()
        {
            PrismDramaStep4RunnerEditor.BatchStep4ReplayStandingV2();
            BatchMeasureAndRenderPhotoMenu48();
            BatchRender4KPhotoStudioSamples();
            Debug.Log("[Stage1All] ALL_3_STEPS_COMPLETE");
        }

        // =========================================================================
        // STEP 2: Measure all 48 curated SCSP photo poses & batch-render thumbnails
        // =========================================================================
        public static void BatchMeasureAndRenderPhotoMenu48()
        {
            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var bench = Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            if (bench) bench.gameObject.SetActive(false);
            var cam = Camera.main;
            var office = GameObject.Find("DioramaBackground_0001_0101");
            if (!cam || !office) throw new InvalidOperationException("Missing camera or office scene");

            var origCamPos = cam.transform.position;
            var origCamRot = cam.transform.rotation;
            float origFov = cam.fieldOfView;
            float origNear = cam.nearClipPlane;
            float origFar = cam.farClipPlane;

            var candPath = Path.Combine(CatalogDir, "photo_poses_v1_candidates.json");
            var candDoc = JObject.Parse(File.ReadAllText(candPath, Encoding.UTF8));
            var sceneCat = JObject.Parse(File.ReadAllText(Path.Combine(CatalogDir, "scene_office_0001_0101.catalog.json"), Encoding.UTF8));
            float groundY = (float)sceneCat["floor"]["bounds"]["max"][1];

            var thumbsDir = Path.Combine(Phase1OutDir, "thumbs");
            Directory.CreateDirectory(thumbsDir);

            GameObject go = null;
            Avatar av = null;
            PrismPhotoStudioRig rig = null;
            RenderTexture rt = null;
            Texture2D tex = null;

            try
            {
                // Use Dialogue B's cloth-baked Fuyuko 18AKZN puffy-skirt dress so big-skirt clearance & cloth drape are real!
                go = SpawnCharacterWithCloth(FuyukoClothPrefab, 18, null, 2163);
                av = (Avatar)Gate("BuildPrismHumanoidAvatar", go.transform.GetChild(0).gameObject);
                rig = new PrismPhotoStudioRig(go, av);

                // Clean open living-room spot with sunlit window background, clear of furniture
                Vector3 stagePos = new Vector3(0.55f, groundY, 0.25f);
                float stageYaw = 12f; // slight flattering 3/4 turn toward +Z camera

                rt = MakeRT(512, 640);
                tex = new Texture2D(512, 640, TextureFormat.RGBA32, false, false);

                var measuredPoses = new JArray();
                int clothCount = 0;

                foreach (JObject p in (JArray)candDoc["poses"])
                {
                    string code = (string)p["code"];
                    string clipName = (string)p["clip"];
                    string hash = (string)p["hash"];
                    string category = (string)p["category"];
                    string cnHint = (string)p["cnHint"];
                    float normT = (float?)p["sampleNormalizedTime"] ?? 0.5f;

                    AssetBundle b = null;
                    try
                    {
                        b = LoadUnityFsBundle(hash);
                        var clip = b.LoadAllAssets<AnimationClip>()
                            .FirstOrDefault(c => c.name.Equals(clipName, StringComparison.OrdinalIgnoreCase))
                            ?? b.LoadAllAssets<AnimationClip>().FirstOrDefault();
                        if (!clip)
                        {
                            Debug.LogWarning($"[PhotoMenu48] Missing AnimationClip in bundle {hash} for {clipName}");
                            continue;
                        }

                        // Camera position depends on rough expected category; refine after measuring pelvis height
                        Vector3 camPos = new Vector3(0.55f, groundY + 1.15f, 4.95f);
                        Vector3 camAim = new Vector3(0.55f, groundY + 0.88f, 0.25f);
                        float fov = 23.0f;
                        float nearClip = 3.85f; // slice foreground Office_pdesk cleanly!

                        var req = new PrismPhotoStudioRig.FourSlotPoseRequest
                        {
                            BaseClip = clip,
                            BaseNormalizedTime = normT,
                            WorldPos = stagePos,
                            WorldYawDeg = stageYaw,
                            RecenterHipsXZ = (category == "ucs_closeup"),
                            EnableLookAt = true,
                            LookTargetWorld = camPos,
                            HeadTiltRollDeg = 0f,
                            ClosedMouth = true,
                            ClothSettleSteps = 30, // 0.50s natural cloth settle!
                        };
                        var audit = rig.ApplyFourSlotPose(req);
                        if (audit.ClothDriverDetected) clothCount++;

                        // Auto-classify stand vs sit cluster from real measured pelvis height
                        string measuredCluster = audit.PelvisHeightRelRootM < 0.72f ? "sit" : "stand";
                        if (measuredCluster == "sit")
                        {
                            camPos = new Vector3(0.85f, groundY + 0.92f, 4.25f);
                            camAim = new Vector3(0.55f, groundY + 0.66f, 0.25f);
                            fov = 21.0f;
                            nearClip = 3.15f;
                            req.LookTargetWorld = camPos;
                            audit = rig.ApplyFourSlotPose(req);
                        }
                        else if (category == "gesture_upper" || category == "ucs_closeup")
                        {
                            // Waist-up portrait framing so hand gestures are unmistakable on contact sheet!
                            camPos = new Vector3(0.65f, groundY + 1.24f, 3.85f);
                            camAim = new Vector3(0.55f, groundY + 1.12f, 0.25f);
                            fov = 20.0f;
                            nearClip = 2.75f;
                            req.LookTargetWorld = camPos;
                            audit = rig.ApplyFourSlotPose(req);
                        }

                        // Big-skirt anti-clipping grade: check hand radial clearance relative to hips/skirt envelope (~0.25m)
                        float lHandY = rig.LeftHand ? rig.LeftHand.position.y - stagePos.y : 1.0f;
                        float rHandY = rig.RightHand ? rig.RightHand.position.y - stagePos.y : 1.0f;
                        float pelvisY = audit.PelvisHeightRelRootM;
                        float lowFootRelY = audit.LowestFootY - stagePos.y;
                        bool airborneStandBlocked = (measuredCluster == "stand" && lowFootRelY > 0.145f);
                        bool hasAdmotFor18Akzn = candDoc["admotDressSitwaitByDressTag"]?["18akzn"] != null;
                        bool sitAllowedForBigPuffySkirt = (measuredCluster != "sit") || hasAdmotFor18Akzn;
                        string bigSkirtSitPolicy = (measuredCluster == "sit" && !hasAdmotFor18Akzn) ? "BIG_PUFFY_SKIRT_SIT_BLOCKED" : "OK";
                        bool lInSkirtZone = (lHandY < pelvisY + 0.08f && lHandY > pelvisY - 0.36f && audit.LeftHandDistToHipsXZ_M < 0.25f);
                        bool rInSkirtZone = (rHandY < pelvisY + 0.08f && rHandY > pelvisY - 0.36f && audit.RightHandDistToHipsXZ_M < 0.25f);
                        string skirtSafety = (measuredCluster == "sit" && !hasAdmotFor18Akzn)
                            ? "BIG_PUFFY_SKIRT_SIT_BLOCKED"
                            : ((lInSkirtZone || rInSkirtZone) ? "SLIM_OUTFIT_PREFERRED" : "SAFE_BIG_SKIRT");

                        cam.transform.position = camPos;
                        cam.transform.rotation = Quaternion.LookRotation((camAim - camPos).normalized, Vector3.up);
                        cam.fieldOfView = fov;
                        cam.nearClipPlane = nearClip;
                        cam.farClipPlane = 150f;

                        string thumbRel = $"thumbs/{code}_{clipName}.png";
                        RenderToFile(cam, rt, tex, Path.Combine(Phase1OutDir, thumbRel), asPng: true);

                        measuredPoses.Add(JObject.FromObject(new
                        {
                            code,
                            clip = clipName,
                            assetName = (string)p["assetName"],
                            hash,
                            category,
                            cnHint,
                            lengthSec = Math.Round(clip.length, 3),
                            sampleNormalizedTime = normT,
                            measuredCluster,
                            pelvisHeightM = Math.Round(audit.PelvisHeightRelRootM, 4),
                            lowestFootYRelRootM = Math.Round(lowFootRelY, 4),
                            airborneStandBlocked,
                            maxArmReachXZ_M = Math.Round(audit.MaxArmReachXZ_M, 4),
                            leftHandDistToHipsXZ_M = Math.Round(audit.LeftHandDistToHipsXZ_M, 4),
                            rightHandDistToHipsXZ_M = Math.Round(audit.RightHandDistToHipsXZ_M, 4),
                            bigSkirtSafety = skirtSafety,
                            sitAllowedForBigPuffySkirt,
                            bigSkirtSitPolicy,
                            allowUpperBodyMaskOverlay = (bool)p["allowUpperBodyMaskOverlay"],
                            clothDriverDetected = audit.ClothDriverDetected,
                            clothGroupsCount = audit.ClothGroupsCount,
                            eyeBoneDriftDeg = Math.Round(audit.EyeBoneDriftDeg, 5),
                            thumbPath = thumbRel,
                        }));
                    }
                    finally { if (b) b.Unload(true); }
                }

                var catalogOut = new JObject
                {
                    ["schemaVersion"] = "1.1",
                    ["measuredWithPrefab"] = FuyukoClothPrefab,
                    ["clothSettleSteps"] = 30,
                    ["clothSettleSec"] = 0.5,
                    ["poseCount"] = measuredPoses.Count,
                    ["clothDetectedCount"] = clothCount,
                    ["airborneStandBlockedCount"] = measuredPoses.OfType<JObject>().Count(x => (bool)x["airborneStandBlocked"]),
                    ["bigPuffySkirtSitBlockedCount"] = measuredPoses.OfType<JObject>().Count(x => !(bool)x["sitAllowedForBigPuffySkirt"]),
                    ["admotDressSitwaitCount"] = candDoc["admotDressSitwaitCount"],
                    ["admotDressSitwaitByDressTag"] = candDoc["admotDressSitwaitByDressTag"],
                    ["officialMasks"] = candDoc["officialMasks"],
                    ["poses"] = measuredPoses,
                };
                string catOutPath = Path.Combine(CatalogDir, "photo_poses_v1.catalog.json");
                File.WriteAllText(catOutPath, catalogOut.ToString(Formatting.Indented), new UTF8Encoding(false));
                Debug.Log($"[PhotoMenu48] COMPLETE | measured={measuredPoses.Count} | clothDetected={clothCount} | out={catOutPath}");
            }
            finally
            {
                cam.transform.SetPositionAndRotation(origCamPos, origCamRot);
                cam.fieldOfView = origFov;
                cam.nearClipPlane = origNear;
                cam.farClipPlane = origFar;
                if (rt) { rt.Release(); Object.DestroyImmediate(rt); }
                if (tex) Object.DestroyImmediate(tex);
                rig?.Dispose();
                if (go) Object.DestroyImmediate(go);
                if (av) Object.DestroyImmediate(av);
            }
        }

        // =========================================================================
        // STEP 3: 4-Slot Mix-and-Match AI Photo Studio 4K Real-Shot Verification
        // =========================================================================
        public static void BatchRender4KPhotoStudioSamples()
        {
            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var bench = Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            if (bench) bench.gameObject.SetActive(false);
            var cam = Camera.main;
            var office = GameObject.Find("DioramaBackground_0001_0101");
            if (!cam || !office) throw new InvalidOperationException("Missing camera or office scene");

            var origCamPos = cam.transform.position;
            var origCamRot = cam.transform.rotation;
            float origFov = cam.fieldOfView;
            float origNear = cam.nearClipPlane;
            float origFar = cam.farClipPlane;

            var candDoc = JObject.Parse(File.ReadAllText(Path.Combine(CatalogDir, "photo_poses_v1_candidates.json"), Encoding.UTF8));
            var sceneCat = JObject.Parse(File.ReadAllText(Path.Combine(CatalogDir, "scene_office_0001_0101.catalog.json"), Encoding.UTF8));
            float groundY = (float)sceneCat["floor"]["bounds"]["max"][1];

            Directory.CreateDirectory(Studio4KOutDir);

            var bundles = new Dictionary<string, AssetBundle>();
            AnimationClip LoadClipByStem(string stem)
            {
                var p = ((JArray)candDoc["poses"]).OfType<JObject>()
                    .FirstOrDefault(x => string.Equals((string)x["clip"], stem, StringComparison.OrdinalIgnoreCase))
                    ?? throw new KeyNotFoundException("Pose stem not in candidates: " + stem);
                string hash = (string)p["hash"];
                if (!bundles.TryGetValue(hash, out var b))
                {
                    b = LoadUnityFsBundle(hash);
                    bundles[hash] = b;
                }
                return b.LoadAllAssets<AnimationClip>()
                    .FirstOrDefault(c => c.name.Equals(stem, StringComparison.OrdinalIgnoreCase))
                    ?? b.LoadAllAssets<AnimationClip>().First();
            }

            AvatarMask LoadOfficialMask(string maskKey, out bool loadedFromOfficialCache)
            {
                string hash = (string)candDoc["officialMasks"]?[maskKey]?["hash"];
                if (!string.IsNullOrEmpty(hash))
                {
                    if (!bundles.TryGetValue(hash, out var b))
                    {
                        b = LoadUnityFsBundle(hash);
                        bundles[hash] = b;
                    }
                    var mask = b.LoadAllAssets<AvatarMask>().FirstOrDefault();
                    if (mask != null)
                    {
                        loadedFromOfficialCache = true;
                        return mask;
                    }
                }
                loadedFromOfficialCache = false;
                var fb = new AvatarMask();
                for (int i = 0; i < (int)AvatarMaskBodyPart.LastBodyPart; i++)
                    fb.SetHumanoidBodyPartActive((AvatarMaskBodyPart)i, false);
                fb.SetHumanoidBodyPartActive(AvatarMaskBodyPart.Body, true);
                fb.SetHumanoidBodyPartActive(AvatarMaskBodyPart.Head, true);
                fb.SetHumanoidBodyPartActive(AvatarMaskBodyPart.LeftArm, true);
                fb.SetHumanoidBodyPartActive(AvatarMaskBodyPart.RightArm, true);
                fb.SetHumanoidBodyPartActive(AvatarMaskBodyPart.LeftFingers, true);
                fb.SetHumanoidBodyPartActive(AvatarMaskBodyPart.RightFingers, true);
                return fb;
            }

            GameObject fuyukoGo = null, fuyuko18Pl01Go = null, toruGo = null, toruSwimGo = null, carInst = null;
            Avatar fuyukoAv = null, fuyuko18Pl01Av = null, toruAv = null, toruSwimAv = null;
            PrismPhotoStudioRig fuyukoRig = null, fuyuko18Pl01Rig = null, toruRig = null, toruSwimRig = null;
            RenderTexture rt4k = null;
            Texture2D tex4k = null;
            var tempAssets = new List<Object>();
            var origClearFlags = cam.clearFlags;
            var origBgColor = cam.backgroundColor;

            try
            {
                // Spawn Fuyuko 18AKZN (puffy idol skirt + Dialogue B cloth) & Toru 20/20032 (assembled with Dialogue B cloth!)
                fuyukoGo = SpawnCharacterWithCloth(FuyukoClothPrefab, 18, null, 2163);
                fuyukoAv = (Avatar)Gate("BuildPrismHumanoidAvatar", fuyukoGo.transform.GetChild(0).gameObject);
                fuyukoRig = new PrismPhotoStudioRig(fuyukoGo, fuyukoAv);

                toruGo = SpawnCharacterWithCloth(null, 20, 20032);
                toruAv = (Avatar)Gate("BuildPrismHumanoidAvatar", toruGo.transform.GetChild(0).gameObject);
                toruRig = new PrismPhotoStudioRig(toruGo, toruAv);

                var upperMask = LoadOfficialMask("upperbody", out bool officialMaskLoaded);

                var wait06 = LoadClipByStem("chara_initial_wait06_lp");
                var peaceR = LoadClipByStem("chara_initial_peacer1_03_lp");
                var handFrame = LoadClipByStem("chara_initial_handframe_lp");
                var sit04 = LoadClipByStem("chara_initial_sitwait04_lp");
                var sit06 = LoadClipByStem("chara_initial_sitwait06_lp");
                var wave01 = LoadClipByStem("chara_initial_wavehands01_lp");
                var toruHappyUpper = LoadClipByStem("motion20_happy_loop");

                rt4k = MakeRT(3840, 2160);
                tex4k = new Texture2D(3840, 2160, TextureFormat.RGBA32, false, false);

                var audits = new JArray();

                // ------------------------------------------------------------------
                // Sample 1: Fuyuko (18AKZN puffy skirt) — 4-Slot Stand + Peace Overlay + Wink + 0.5s Cloth
                // ------------------------------------------------------------------
                toruGo.SetActive(false);
                fuyukoGo.SetActive(true);
                Vector3 fuPos = new Vector3(0.45f, groundY, 0.20f);
                Vector3 cam1Pos = new Vector3(0.95f, groundY + 1.24f, 4.45f);
                Vector3 cam1Aim = new Vector3(0.45f, groundY + 1.05f, 0.20f);
                cam.transform.position = cam1Pos;
                cam.transform.rotation = Quaternion.LookRotation((cam1Aim - cam1Pos).normalized, Vector3.up);
                cam.fieldOfView = 19.5f;
                cam.nearClipPlane = 3.25f; // slices Office_pdesk cleanly
                cam.farClipPlane = 150f;

                var aud1 = fuyukoRig.ApplyFourSlotPose(new PrismPhotoStudioRig.FourSlotPoseRequest
                {
                    BaseClip = wait06,
                    BaseNormalizedTime = 0.25f,
                    WorldPos = fuPos,
                    WorldYawDeg = 18f,
                    UpperBodyClip = peaceR,
                    UpperBodyMask = upperMask,
                    UpperNormalizedTime = 0.50f,
                    UpperWeight = 1.0f,
                    // 5-channel cute Wink (left eye happy smile, right eye open gazing via _IrisUV!)
                    EyebrowWeights = new Dictionary<string, float> { ["eyebrow_L_up"] = 0.22f, ["eyebrow_R_up"] = 0.22f },
                    EyeLSmile = 0.95f,
                    EyeRClose = 0.0f,
                    EyeRSmile = 0.0f,
                    ClosedMouth = false,
                    VowelA = 0.22f,
                    VowelI = 0.10f,
                    EnableLookAt = true,
                    LookTargetWorld = cam1Pos,
                    HeadTiltRollDeg = 6.0f,
                    EnableGentleBreathing = true,
                    BreathingTimeSec = 0.4f,
                    ClothSettleSteps = 30,
                });
                string p1 = Path.Combine(Studio4KOutDir, "sample_01_fuyuko_stand_mix_4k.png");
                RenderToFile(cam, rt4k, tex4k, p1, asPng: true);
                audits.Add(JObject.FromObject(new { sample = "sample_01_fuyuko_stand_mix_4k", actor = "fuyuko_18akzn", officialMaskLoaded, audit = aud1 }));

                // ------------------------------------------------------------------
                // Sample 2: Toru (20/20032) — Reclined Sofa (-10 deg), tucked against backrest + extended shins + narrow-phase collision pass
                // ------------------------------------------------------------------
                fuyukoGo.SetActive(false);
                toruGo.SetActive(true);
                // Sofa profile at X=-0.08: backrest front Z=-2.127, cushion top Y=0.379, front lip Z=-1.648
                Vector3 toruSofaPos = new Vector3(-0.08f, groundY - 0.015f, -1.96f);
                var sofaAndTableBoxes = new List<Bounds>
                {
                    // Sofa solid lower front frame & kickboard below cushion (Z=-2.23..-1.648, Y=0..0.34)
                    new Bounds(new Vector3(0.0f, groundY + 0.17f, -1.94f), new Vector3(2.20f, 0.34f, 0.584f)),
                    // Coffee table_wood1 bounds (X:0.219..0.883, Y:0..0.351, Z:-1.132..-0.468)
                    new Bounds(new Vector3(0.551f, groundY + 0.1755f, -0.800f), new Vector3(0.664f, 0.351f, 0.664f)),
                };

                // Clear side-3/4 view showing back against cushion + shins well clear of sofa front wood beam
                Vector3 cam2Pos = new Vector3(1.36f, groundY + 0.98f, 0.55f);
                Vector3 cam2Aim = new Vector3(-0.08f, groundY + 0.56f, -1.78f);
                cam.transform.position = cam2Pos;
                cam.transform.rotation = Quaternion.LookRotation((cam2Aim - cam2Pos).normalized, Vector3.up);
                cam.fieldOfView = 22.5f;
                cam.nearClipPlane = 0.35f;
                cam.farClipPlane = 150f;

                var aud2 = toruRig.ApplyFourSlotPose(new PrismPhotoStudioRig.FourSlotPoseRequest
                {
                    BaseClip = sit04,
                    BaseNormalizedTime = 0.50f,
                    WorldPos = toruSofaPos,
                    WorldYawDeg = 0f,
                    SeatedReclinePitchDeg = -10.0f,
                    AlignFeetToFootrest = true,
                    FootrestWorldY = groundY,
                    FootrestForwardFromHipsM = 0.48f, // places ankles at Z=-1.48, clearing sofa front Z=-1.648!
                    FurnitureCollisionBoxes = sofaAndTableBoxes,
                    UpperBodyClip = wave01,
                    UpperBodyMask = upperMask,
                    UpperNormalizedTime = 0.45f,
                    UpperWeight = 0.75f,
                    EyebrowWeights = new Dictionary<string, float> { ["eyebrow_L_up"] = 0.15f, ["eyebrow_R_up"] = 0.15f },
                    EyeLClose = 0.0f,
                    EyeLSmile = 0.0f,
                    EyeRClose = 0.0f,
                    EyeRSmile = 0.0f,
                    ClosedMouth = false,
                    VowelI = 0.18f,
                    EnableLookAt = true,
                    LookTargetWorld = cam2Pos,
                    HeadTiltRollDeg = -6.0f,
                    EnableGentleBreathing = true,
                    BreathingTimeSec = 1.1f,
                    ClothSettleSteps = 30,
                });
                string p2 = Path.Combine(Studio4KOutDir, "sample_02_toru_sofa_recline_4k.png");
                RenderToFile(cam, rt4k, tex4k, p2, asPng: true);
                audits.Add(JObject.FromObject(new { sample = "sample_02_toru_sofa_recline_4k", actor = "toru_20_20032", officialMaskLoaded, audit = aud2 }));

                // ------------------------------------------------------------------
                // Sample 3: Duo 4K Portrait — Fuyuko (standing + handframe gesture) + Toru (reclined sofa, clean shins!)
                // ------------------------------------------------------------------
                fuyukoGo.SetActive(true);
                toruGo.SetActive(true);
                Vector3 cam3Pos = new Vector3(0.42f, groundY + 1.16f, 3.35f);
                Vector3 cam3Aim = new Vector3(0.28f, groundY + 0.88f, -1.25f);
                cam.transform.position = cam3Pos;
                cam.transform.rotation = Quaternion.LookRotation((cam3Aim - cam3Pos).normalized, Vector3.up);
                cam.fieldOfView = 21.5f;
                cam.nearClipPlane = 2.25f; // cleanly slices Office_pdesk!
                cam.farClipPlane = 150f;

                var aud3Fu = fuyukoRig.ApplyFourSlotPose(new PrismPhotoStudioRig.FourSlotPoseRequest
                {
                    BaseClip = wait06,
                    BaseNormalizedTime = 0.25f,
                    WorldPos = new Vector3(0.95f, groundY, -0.65f),
                    WorldYawDeg = -18f,
                    UpperBodyClip = handFrame,
                    UpperBodyMask = upperMask,
                    UpperNormalizedTime = 0.50f,
                    UpperWeight = 1.0f,
                    EyebrowWeights = new Dictionary<string, float> { ["eyebrow_L_up"] = 0.20f, ["eyebrow_R_up"] = 0.20f },
                    EyeLSmile = 0.95f,
                    EyeRSmile = 0.95f,
                    ClosedMouth = false,
                    VowelA = 0.26f,
                    EnableLookAt = true,
                    LookTargetWorld = cam3Pos,
                    HeadTiltRollDeg = 5.0f,
                    ClothSettleSteps = 30,
                });
                var aud3To = toruRig.ApplyFourSlotPose(new PrismPhotoStudioRig.FourSlotPoseRequest
                {
                    BaseClip = sit04,
                    BaseNormalizedTime = 0.50f,
                    WorldPos = toruSofaPos,
                    WorldYawDeg = 4f,
                    SeatedReclinePitchDeg = -10.0f,
                    AlignFeetToFootrest = true,
                    FootrestWorldY = groundY,
                    FootrestForwardFromHipsM = 0.48f,
                    FurnitureCollisionBoxes = sofaAndTableBoxes,
                    UpperBodyClip = null,
                    EyebrowWeights = new Dictionary<string, float> { ["eyebrow_L_up"] = 0.12f, ["eyebrow_R_up"] = 0.12f },
                    ClosedMouth = true,
                    EnableLookAt = true,
                    LookTargetWorld = cam3Pos,
                    HeadTiltRollDeg = -5.0f,
                    ClothSettleSteps = 30,
                });
                string p3 = Path.Combine(Studio4KOutDir, "sample_03_duo_sofa_and_stand_4k.png");
                RenderToFile(cam, rt4k, tex4k, p3, asPng: true);
                audits.Add(JObject.FromObject(new { sample = "sample_03_duo_sofa_and_stand_4k", fuyuko = aud3Fu, toru = aud3To }));

                // ------------------------------------------------------------------
                // Sample 4: Fuyuko 18PL01 + Official admot_dress_sitwait06_0021_18pl01 Pressed Skirt Fold on Sofa
                // ------------------------------------------------------------------
                fuyukoGo.SetActive(false);
                toruGo.SetActive(false);
                fuyuko18Pl01Go = SpawnCharacterWithCloth("Assets/_PRISM/Generated/Characters/m_dress_0021_18pl01_00_m_hair_18_001_00000.prefab", 18, null, 21);
                fuyuko18Pl01Av = (Avatar)Gate("BuildPrismHumanoidAvatar", fuyuko18Pl01Go.transform.GetChild(0).gameObject);
                fuyuko18Pl01Rig = new PrismPhotoStudioRig(fuyuko18Pl01Go, fuyuko18Pl01Av);

                string admHash = (string)candDoc["admotDressSitwaitByDressTag"]?["18pl01"]?["sitwait06"]?["hash"]
                    ?? "4JWPX6HLVFMSTNDRXFCSFEIJN4";
                if (!bundles.TryGetValue(admHash, out var admBun))
                {
                    admBun = LoadUnityFsBundle(admHash);
                    bundles[admHash] = admBun;
                }
                var admSit06Clip = admBun.LoadAllAssets<AnimationClip>().FirstOrDefault();

                Vector3 cam4Pos = new Vector3(0.76f, groundY + 1.06f, 1.38f);
                Vector3 cam4Aim = new Vector3(0.04f, groundY + 0.68f, -1.78f);
                cam.transform.position = cam4Pos;
                cam.transform.rotation = Quaternion.LookRotation((cam4Aim - cam4Pos).normalized, Vector3.up);
                cam.fieldOfView = 22.0f;
                cam.nearClipPlane = 0.55f;

                var aud4 = fuyuko18Pl01Rig.ApplyFourSlotPose(new PrismPhotoStudioRig.FourSlotPoseRequest
                {
                    BaseClip = sit06,
                    BaseNormalizedTime = 0.50f,
                    WorldPos = new Vector3(0.06f, groundY - 0.015f, -1.96f),
                    WorldYawDeg = 0f,
                    SeatedReclinePitchDeg = -8.0f,
                    AlignFeetToFootrest = true,
                    FootrestWorldY = groundY,
                    FootrestForwardFromHipsM = 0.48f,
                    DressSitOverlayClip = admSit06Clip,
                    DressSitOverlayNormalizedTime = 0.50f,
                    FurnitureCollisionBoxes = sofaAndTableBoxes,
                    UpperBodyClip = peaceR,
                    UpperBodyMask = upperMask,
                    UpperNormalizedTime = 0.50f,
                    UpperWeight = 0.85f,
                    EyebrowWeights = new Dictionary<string, float> { ["eyebrow_L_up"] = 0.18f, ["eyebrow_R_up"] = 0.18f },
                    EyeLSmile = 0.25f,
                    EyeRSmile = 0.25f,
                    ClosedMouth = false,
                    VowelA = 0.18f,
                    EnableLookAt = true,
                    LookTargetWorld = cam4Pos,
                    HeadTiltRollDeg = 5.0f,
                    ClothSettleSteps = 30,
                });
                string p4 = Path.Combine(Studio4KOutDir, "sample_04_fuyuko_18pl01_admot_sit_4k.png");
                RenderToFile(cam, rt4k, tex4k, p4, asPng: true);
                audits.Add(JObject.FromObject(new { sample = "sample_04_fuyuko_18pl01_admot_sit_4k", actor = "fuyuko_18pl01", admotClip = admSit06Clip ? admSit06Clip.name : "null", audit = aud4 }));

                // ------------------------------------------------------------------
                // Sample 5: Official Producer Sedan (BgModel_2080/2081 Warm Sunset) Front-Passenger 4K Shot
                // ------------------------------------------------------------------
                fuyuko18Pl01Go.SetActive(false);
                toruGo.SetActive(true);
                office.SetActive(false);

                var carPrefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_PRISM/Generated/Scenes/BgModel_2080/BgModel_2080.fbx")
                    ?? throw new InvalidOperationException("Missing Assets/_PRISM/Generated/Scenes/BgModel_2080/BgModel_2080.fbx");
                carInst = Object.Instantiate(carPrefab);
                carInst.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
                carInst.transform.localScale = Vector3.one * 100f;

                Texture2D LoadPngTex(string path)
                {
                    var t = new Texture2D(2, 2, TextureFormat.RGBA32, true, false);
                    t.LoadImage(File.ReadAllBytes(path), false);
                    t.wrapMode = TextureWrapMode.Repeat;
                    tempAssets.Add(t);
                    return t;
                }
                var texCarExt = LoadPngTex(@"D:\prism_game\01_3D_Models\04_accessories_props\bgmodel_2081\bgmodel_2081_01.png");
                var texCarInt = LoadPngTex(@"D:\prism_game\01_3D_Models\04_accessories_props\bgmodel_2081\bgmodel_2081_02.png");
                var unlitShader = Shader.Find("Universal Render Pipeline/Unlit") ?? Shader.Find("Unlit/Texture");

                bool prevBackface = Physics.queriesHitBackfaces;
                Physics.queriesHitBackfaces = true;
                float driverX = 0.34f;
                float passengerX = -0.34f;
                bool camLineClear = true;
                float wheelHitNegZ = 99f, wheelHitPosZ = 99f;

                try
                {
                    foreach (var mr in carInst.GetComponentsInChildren<MeshRenderer>(true))
                    {
                        var tx = mr.name.IndexOf("_02", StringComparison.OrdinalIgnoreCase) >= 0 ? texCarInt : texCarExt;
                        var mat = new Material(unlitShader);
                        mat.mainTexture = tx;
                        if (mat.HasProperty("_BaseMap")) mat.SetTexture("_BaseMap", tx);
                        if (mat.HasProperty("_MainTex")) mat.SetTexture("_MainTex", tx);
                        if (mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor", Color.white);
                        if (mat.HasProperty("_Color")) mat.SetColor("_Color", Color.white);
                        tempAssets.Add(mat);
                        int nSlots = Math.Max(1, mr.sharedMaterials.Length);
                        var mats = new Material[nSlots];
                        for (int mi = 0; mi < nSlots; mi++) mats[mi] = mat;
                        mr.sharedMaterials = mats;
                    }
                    foreach (var mf in carInst.GetComponentsInChildren<MeshFilter>(true))
                    {
                        if (!mf.sharedMesh) continue;
                        var mc = mf.gameObject.GetComponent<MeshCollider>();
                        if (!mc) mc = mf.gameObject.AddComponent<MeshCollider>();
                        mc.sharedMesh = mf.sharedMesh;
                    }
                    Physics.SyncTransforms();

                    // Auto-detect driver side (+X vs -X) by casting forward along +Z at steering-wheel height Y=1.08
                    if (Physics.Raycast(new Vector3(-0.34f, 1.08f, 1.95f), Vector3.forward, out var hitNeg, 0.70f))
                        wheelHitNegZ = hitNeg.point.z;
                    if (Physics.Raycast(new Vector3(0.34f, 1.08f, 1.95f), Vector3.forward, out var hitPos, 0.70f))
                        wheelHitPosZ = hitPos.point.z;
                    if (wheelHitNegZ < wheelHitPosZ - 0.05f)
                    {
                        driverX = -0.34f;
                        passengerX = 0.34f;
                    }
                    else
                    {
                        driverX = 0.34f;
                        passengerX = -0.34f;
                    }

                    // Warm golden sunset directional lighting on character matching bgmodel_2081 interior
                    var dirLights = Object.FindObjectsByType<Light>(FindObjectsSortMode.None).Where(l => l.type == LightType.Directional).ToArray();
                    foreach (var dl in dirLights)
                    {
                        dl.color = new Color(1.0f, 0.80f, 0.56f, 1f);
                        dl.intensity = 1.25f;
                    }

                    cam.clearFlags = CameraClearFlags.SolidColor;
                    cam.backgroundColor = new Color(0.95f, 0.65f, 0.38f, 1f);

                    Vector3 carSeatPos = new Vector3(passengerX, 0.419f - 0.02f, 1.82f);
                    var carObstacleBoxes = new List<Bounds>
                    {
                        // Center console / gearstick tunnel between driver & passenger
                        new Bounds(new Vector3(0.0f, 0.66f, 2.08f), new Vector3(0.24f, 0.48f, 0.76f)),
                        // Lower dashboard / glovebox firewall ahead of feet
                        new Bounds(new Vector3(passengerX, 0.75f, 2.68f), new Vector3(0.85f, 0.65f, 0.50f)),
                    };

                    // Driver-side over-the-dash / A-pillar corner POV looking back at front passenger Toru (full head clearance!)
                    Vector3 cam5Pos = new Vector3(driverX * 0.60f, 1.38f, 2.45f);
                    Vector3 cam5Aim = new Vector3(passengerX * 0.72f, 1.24f, 1.82f);
                    // Verify line of sight inside cabin
                    Vector3 rayDir5 = (cam5Aim - cam5Pos);
                    if (Physics.Raycast(cam5Pos + rayDir5.normalized * 0.05f, rayDir5.normalized, out var camObst, rayDir5.magnitude - 0.10f))
                    {
                        camLineClear = false;
                        Debug.LogWarning($"[CarCam] Line hit {camObst.collider.name} at {camObst.point}, shifting slightly inward");
                        cam5Pos = new Vector3(driverX * 0.25f, 1.38f, 2.45f);
                    }
                    cam.transform.position = cam5Pos;
                    cam.transform.rotation = Quaternion.LookRotation((cam5Aim - cam5Pos).normalized, Vector3.up);
                    cam.fieldOfView = 43.0f;
                    cam.nearClipPlane = 0.12f;
                    cam.farClipPlane = 80f;

                    var aud5 = toruRig.ApplyFourSlotPose(new PrismPhotoStudioRig.FourSlotPoseRequest
                    {
                        BaseClip = sit04,
                        BaseNormalizedTime = 0.50f,
                        WorldPos = carSeatPos,
                        WorldYawDeg = 0f, // seated facing windshield (+Z)
                        SeatedReclinePitchDeg = -10.5f,
                        AlignFeetToFootrest = true,
                        FootrestWorldY = 0.419f,
                        FootrestForwardFromHipsM = 0.44f, // ankles at Z=2.26 in footwell!
                        FurnitureCollisionBoxes = carObstacleBoxes,
                        UpperBodyClip = toruHappyUpper,
                        UpperBodyMask = upperMask,
                        UpperNormalizedTime = 0.50f,
                        UpperWeight = 0.85f,
                        EyebrowWeights = new Dictionary<string, float> { ["eyebrow_L_up"] = 0.16f, ["eyebrow_R_up"] = 0.16f },
                        EyeLSmile = 0.12f,
                        EyeRSmile = 0.12f,
                        ClosedMouth = false,
                        VowelI = 0.14f,
                        EnableLookAt = true,
                        LookTargetWorld = cam5Pos,
                        HeadTiltRollDeg = -6.5f,
                        EnableGentleBreathing = true,
                        BreathingTimeSec = 0.7f,
                        ClothSettleSteps = 30,
                    });
                    string p5 = Path.Combine(Studio4KOutDir, "sample_05_toru_car_passenger_4k.png");
                    RenderToFile(cam, rt4k, tex4k, p5, asPng: true);
                    audits.Add(JObject.FromObject(new
                    {
                        sample = "sample_05_toru_car_passenger_4k",
                        actor = "toru_20_20032",
                        scene = "bgmodel_2081_sunset_sedan",
                        driverX,
                        passengerX,
                        wheelHitNegZ,
                        wheelHitPosZ,
                        camLineClear,
                        audit = aud5,
                    }));

                    // ------------------------------------------------------------------
                    // Sample 6: Official Producer Sedan Front-Passenger — Toru Swimsuit (CostumeSet 220015 / 0970_20SW02)
                    // ------------------------------------------------------------------
                    toruGo.SetActive(false);
                    toruSwimGo = SpawnCharacterWithCloth(null, 20, 220015);
                    toruSwimAv = (Avatar)Gate("BuildPrismHumanoidAvatar", toruSwimGo.transform.GetChild(0).gameObject);
                    toruSwimRig = new PrismPhotoStudioRig(toruSwimGo, toruSwimAv);

                    Vector3 cam6Pos = new Vector3(driverX * 0.78f, 1.36f, 2.46f);
                    Vector3 cam6Aim = new Vector3(passengerX * 0.80f, 1.15f, 1.82f);
                    Vector3 rayDir6 = (cam6Aim - cam6Pos);
                    bool cam6LineClear = true;
                    if (Physics.Raycast(cam6Pos + rayDir6.normalized * 0.05f, rayDir6.normalized, out var cam6Obst, rayDir6.magnitude - 0.10f))
                    {
                        cam6LineClear = false;
                        Debug.LogWarning($"[CarCam6] Line hit {cam6Obst.collider.name} at {cam6Obst.point}, shifting slightly inward");
                        cam6Pos = new Vector3(driverX * 0.30f, 1.36f, 2.46f);
                    }
                    cam.transform.position = cam6Pos;
                    cam.transform.rotation = Quaternion.LookRotation((cam6Aim - cam6Pos).normalized, Vector3.up);
                    cam.fieldOfView = 48.0f;
                    cam.nearClipPlane = 0.12f;
                    cam.farClipPlane = 80f;

                    var aud6 = toruSwimRig.ApplyFourSlotPose(new PrismPhotoStudioRig.FourSlotPoseRequest
                    {
                        BaseClip = sit04,
                        BaseNormalizedTime = 0.50f,
                        WorldPos = carSeatPos,
                        WorldYawDeg = 0f,
                        SeatedReclinePitchDeg = -10.5f,
                        AlignFeetToFootrest = true,
                        FootrestWorldY = 0.419f,
                        FootrestForwardFromHipsM = 0.44f,
                        FurnitureCollisionBoxes = carObstacleBoxes,
                        UpperBodyClip = toruHappyUpper,
                        UpperBodyMask = upperMask,
                        UpperNormalizedTime = 0.50f,
                        UpperWeight = 0.78f,
                        EyebrowWeights = new Dictionary<string, float> { ["eyebrow_L_up"] = 0.18f, ["eyebrow_R_up"] = 0.18f },
                        EyeLSmile = 0.18f,
                        EyeRSmile = 0.18f,
                        ClosedMouth = false,
                        VowelI = 0.16f,
                        EnableLookAt = true,
                        LookTargetWorld = cam6Pos,
                        HeadTiltRollDeg = -6.5f,
                        EnableGentleBreathing = true,
                        BreathingTimeSec = 0.7f,
                        ClothSettleSteps = 30,
                    });
                    string p6 = Path.Combine(Studio4KOutDir, "sample_06_toru_car_swimsuit_4k.png");
                    RenderToFile(cam, rt4k, tex4k, p6, asPng: true);
                    audits.Add(JObject.FromObject(new
                    {
                        sample = "sample_06_toru_car_swimsuit_4k",
                        actor = "toru_20_220015_0970_20sw02",
                        scene = "bgmodel_2081_sunset_sedan",
                        driverX,
                        passengerX,
                        camLineClear = cam6LineClear,
                        audit = aud6,
                    }));
                }
                finally
                {
                    Physics.queriesHitBackfaces = prevBackface;
                    if (carInst) Object.DestroyImmediate(carInst);
                    office.SetActive(true);
                }

                var report = new JObject
                {
                    ["resolution"] = "3840x2160",
                    ["officialUpperBodyMaskLoaded"] = officialMaskLoaded,
                    ["clothSettleSteps"] = 30,
                    ["samples"] = audits,
                };
                string repPath = Path.Combine(Studio4KOutDir, "photo_studio_4k_audit_report.json");
                File.WriteAllText(repPath, report.ToString(Formatting.Indented), new UTF8Encoding(false));
                Debug.Log($"[PhotoStudio4K] COMPLETE | officialMask={officialMaskLoaded} | sofaLegClear={aud2.MinSeatedLegClearanceM:F3}m | admotChanged={aud4.DressSitChangedBones} | carPass={driverX}/{passengerX}");
            }
            finally
            {
                cam.clearFlags = origClearFlags;
                cam.backgroundColor = origBgColor;
                cam.transform.SetPositionAndRotation(origCamPos, origCamRot);
                cam.fieldOfView = origFov;
                cam.nearClipPlane = origNear;
                cam.farClipPlane = origFar;
                if (rt4k) { rt4k.Release(); Object.DestroyImmediate(rt4k); }
                if (tex4k) Object.DestroyImmediate(tex4k);
                fuyukoRig?.Dispose();
                fuyuko18Pl01Rig?.Dispose();
                toruRig?.Dispose();
                toruSwimRig?.Dispose();
                if (fuyukoGo) Object.DestroyImmediate(fuyukoGo);
                if (fuyuko18Pl01Go) Object.DestroyImmediate(fuyuko18Pl01Go);
                if (toruGo) Object.DestroyImmediate(toruGo);
                if (toruSwimGo) Object.DestroyImmediate(toruSwimGo);
                if (fuyukoAv) Object.DestroyImmediate(fuyukoAv);
                if (fuyuko18Pl01Av) Object.DestroyImmediate(fuyuko18Pl01Av);
                if (toruAv) Object.DestroyImmediate(toruAv);
                if (toruSwimAv) Object.DestroyImmediate(toruSwimAv);
                foreach (var a in tempAssets) if (a) Object.DestroyImmediate(a);
                foreach (var b in bundles.Values) if (b) b.Unload(true);
            }
        }

        static GameObject LoadOrImportVehicleFbx(string bgId)
        {
            string fbxName = $"BgModel_{bgId}.fbx";
            string assetRel = $"Assets/_PRISM/Generated/Scenes/BgModel_{bgId}/{fbxName}";
            string fullDst = Path.Combine(Application.dataPath, $"_PRISM/Generated/Scenes/BgModel_{bgId}/{fbxName}");
            if (!File.Exists(fullDst))
            {
                string src = $@"D:\prism_game\01_3D_Models\04_accessories_props\bgmodel_{bgId}\{fbxName}";
                if (!File.Exists(src)) throw new FileNotFoundException("Missing vehicle FBX: " + src);
                Directory.CreateDirectory(Path.GetDirectoryName(fullDst));
                File.Copy(src, fullDst, true);
                AssetDatabase.ImportAsset(assetRel, ImportAssetOptions.ForceSynchronousImport);
            }
            return AssetDatabase.LoadAssetAtPath<GameObject>(assetRel)
                ?? throw new InvalidOperationException("Failed to load FBX: " + assetRel);
        }

        public static void BatchProbeAllVehicles()
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var sb = new StringBuilder();
            bool prevBack = Physics.queriesHitBackfaces;
            Physics.queriesHitBackfaces = true;
            try
            {
                foreach (string bid in new[] { "0170", "0280", "2084" })
                {
                    var prefab = LoadOrImportVehicleFbx(bid);
                    var inst = Object.Instantiate(prefab);
                    inst.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
                    inst.transform.localScale = Vector3.one * 100f;
                    sb.AppendLine($"=== BGMODEL_{bid} ===");
                    foreach (var mr in inst.GetComponentsInChildren<MeshRenderer>(true))
                    {
                        var b = mr.bounds;
                        string matNames = string.Join(", ", mr.sharedMaterials.Select(m => m ? m.name : "null"));
                        sb.AppendLine($"  MR {mr.name}: min=({b.min.x:F3},{b.min.y:F3},{b.min.z:F3}) max=({b.max.x:F3},{b.max.y:F3},{b.max.z:F3}) mats=[{matNames}]");
                    }
                    foreach (var mf in inst.GetComponentsInChildren<MeshFilter>(true))
                    {
                        if (!mf.sharedMesh) continue;
                        var mc = mf.gameObject.GetComponent<MeshCollider>();
                        if (!mc) mc = mf.gameObject.AddComponent<MeshCollider>();
                        mc.sharedMesh = mf.sharedMesh;
                    }
                    Physics.SyncTransforms();

                    Bounds total = new Bounds(Vector3.zero, Vector3.zero);
                    bool init = false;
                    foreach (var mr in inst.GetComponentsInChildren<MeshRenderer>(true))
                    {
                        if (!init) { total = mr.bounds; init = true; }
                        else total.Encapsulate(mr.bounds);
                    }
                    float[] xs = { -0.60f, -0.35f, 0.0f, 0.35f, 0.60f };
                    float startY = total.min.y + total.size.y * 0.65f;
                    float zMin = bid == "2084" ? 0.10f : total.min.z;
                    float zMax = bid == "2084" ? 2.40f : total.max.z;
                    float zStep = bid == "0170" ? 0.15f : 0.25f;
                    sb.AppendLine($"  RayStartY={startY:F2}");
                    for (float z = zMin; z <= zMax; z += zStep)
                    {
                        string row = $"  Z={z:F2}: ";
                        foreach (float x in xs)
                        {
                            var hits = Physics.RaycastAll(new Vector3(x, startY, z), Vector3.down, startY - total.min.y + 0.3f)
                                .OrderByDescending(h => h.point.y)
                                .Select(h => $"{h.point.y:F2}")
                                .Take(3);
                            row += $"x={x:F2}[{string.Join("/", hits)}] ";
                        }
                        sb.AppendLine(row);
                    }
                    Object.DestroyImmediate(inst);
                }
            }
            finally { Physics.queriesHitBackfaces = prevBack; }

            string outTxt = Path.Combine(RootDir, "_review_packs/photo_studio_car_swimsuit_showcase/vehicle_probe.txt");
            Directory.CreateDirectory(Path.GetDirectoryName(outTxt));
            File.WriteAllText(outTxt, sb.ToString(), new UTF8Encoding(false));
            Debug.Log("[VehicleProbe] WROTE " + outTxt);
        }

        // =========================================================================
        // MULTI-IDOL × MULTI-SWIMSUIT × MULTI-VEHICLE 4K SHOWCASE
        // =========================================================================
        public static void BatchRenderCarSwimsuitShowcase()
        {
            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var bench = Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            if (bench) bench.gameObject.SetActive(false);
            var cam = Camera.main;
            var office = GameObject.Find("DioramaBackground_0001_0101");
            if (!cam || !office) throw new InvalidOperationException("Missing camera or office scene");
            office.SetActive(false);

            var origCamPos = cam.transform.position;
            var origCamRot = cam.transform.rotation;
            float origFov = cam.fieldOfView;
            float origNear = cam.nearClipPlane;
            float origFar = cam.farClipPlane;
            var origClearFlags = cam.clearFlags;
            var origBgColor = cam.backgroundColor;

            string outDir = Path.Combine(RootDir, "_review_packs/photo_studio_car_swimsuit_showcase");
            Directory.CreateDirectory(outDir);

            var candDoc = JObject.Parse(File.ReadAllText(Path.Combine(CatalogDir, "photo_poses_v1_candidates.json"), Encoding.UTF8));
            var bundles = new Dictionary<string, AssetBundle>();
            var tempAssets = new List<Object>();
            RenderTexture rt4k = null;
            Texture2D tex4k = null;

            AnimationClip LoadClipByStem(string stem)
            {
                var p = ((JArray)candDoc["poses"]).OfType<JObject>()
                    .FirstOrDefault(x => string.Equals((string)x["clip"], stem, StringComparison.OrdinalIgnoreCase))
                    ?? throw new KeyNotFoundException("Pose stem not in candidates: " + stem);
                string hash = (string)p["hash"];
                if (!bundles.TryGetValue(hash, out var b))
                {
                    b = LoadUnityFsBundle(hash);
                    bundles[hash] = b;
                }
                return b.LoadAllAssets<AnimationClip>()
                    .FirstOrDefault(c => c.name.Equals(stem, StringComparison.OrdinalIgnoreCase))
                    ?? b.LoadAllAssets<AnimationClip>().First();
            }

            AvatarMask LoadUpperMask()
            {
                string hash = (string)candDoc["officialMasks"]?["upperbody"]?["hash"];
                if (!bundles.TryGetValue(hash, out var b))
                {
                    b = LoadUnityFsBundle(hash);
                    bundles[hash] = b;
                }
                return b.LoadAllAssets<AvatarMask>().First();
            }

            Texture2D LoadTex(string pngPath)
            {
                var t = new Texture2D(2, 2, TextureFormat.RGBA32, true, false);
                t.LoadImage(File.ReadAllBytes(pngPath), false);
                t.wrapMode = TextureWrapMode.Repeat;
                tempAssets.Add(t);
                return t;
            }

            Material MakeUnlitMat(Texture2D tx, bool transparent)
            {
                var sh = Shader.Find("Universal Render Pipeline/Unlit") ?? Shader.Find("Unlit/Texture");
                var m = new Material(sh);
                m.mainTexture = tx;
                if (m.HasProperty("_BaseMap")) m.SetTexture("_BaseMap", tx);
                if (m.HasProperty("_MainTex")) m.SetTexture("_MainTex", tx);
                if (m.HasProperty("_BaseColor")) m.SetColor("_BaseColor", Color.white);
                if (m.HasProperty("_Color")) m.SetColor("_Color", Color.white);
                if (transparent)
                {
                    if (m.HasProperty("_Surface")) m.SetFloat("_Surface", 1f);
                    if (m.HasProperty("_Blend")) m.SetFloat("_Blend", 0f);
                    if (m.HasProperty("_AlphaClip")) m.SetFloat("_AlphaClip", 0f);
                    if (m.HasProperty("_ZWrite")) m.SetFloat("_ZWrite", 0f);
                    m.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
                    m.SetInt("_SrcBlend", (int)UnityEngine.Rendering.BlendMode.SrcAlpha);
                    m.SetInt("_DstBlend", (int)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
                    m.renderQueue = 3000;
                }
                tempAssets.Add(m);
                return m;
            }

            bool prevBackface = Physics.queriesHitBackfaces;
            Physics.queriesHitBackfaces = true;

            var dirLights = Object.FindObjectsByType<Light>(FindObjectsSortMode.None)
                .Where(l => l.type == LightType.Directional).ToArray();
            var globals = PrismCharacterGlobalManager.Active ?? Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            var origLightRots = dirLights.Select(l => l.transform.rotation).ToArray();
            var origLightCols = dirLights.Select(l => l.color).ToArray();
            var origLightInts = dirLights.Select(l => l.intensity).ToArray();

            // Clean car-cabin anime lighting state applied right AFTER PrismCharacterGlobalManager.BeforeCamera:
            // Disable screen-space DepthRim inside enclosed vehicles (tight 5-40cm seat/window depth jumps trigger
            // false sharp bright patches across shins/forearms/belly!) and use clean angled window light.
            Vector4 activeCabinTint = new Vector4(0.90f, 0.90f, 0.90f, 1f);
            Vector3 activeWindowLightDir = new Vector3(-0.48f, 0.56f, 0.67f).normalized;
            float activeDiffuseBorder = 0.36f;
            float activeDiffuseBlur = 0.24f;
            bool cabinOverrideEnabled = false;

            Action<UnityEngine.Rendering.ScriptableRenderContext, Camera> carCabinLightHook = (ctx, renderCam) =>
            {
                if (!cabinOverrideEnabled) return;
                Shader.SetGlobalVector("_SaturateLightColorAmbientSky", activeCabinTint);
                Shader.SetGlobalFloat("_DiffuseBorder", activeDiffuseBorder);
                Shader.SetGlobalFloat("_DiffuseBlur", activeDiffuseBlur);
                Shader.SetGlobalFloat("_PrismRimEnabled", 0f);
                Shader.DisableKeyword("ENABLE_DEPTH_OFFSET_RIM_LIGHT");
            };
            UnityEngine.Rendering.RenderPipelineManager.beginCameraRendering += carCabinLightHook;

            try
            {
                var upperMask = LoadUpperMask();
                var sit02 = LoadClipByStem("chara_initial_sitwait02_lp");
                var sit03 = LoadClipByStem("chara_initial_sitwait03_lp");
                var sit04 = LoadClipByStem("chara_initial_sitwait04_lp");
                var sit05 = LoadClipByStem("chara_initial_sitwait05_lp");
                var sit06 = LoadClipByStem("chara_initial_sitwait06_lp");
                var peaceR = LoadClipByStem("chara_initial_peacer1_03_lp");
                var peaceL = LoadClipByStem("chara_initial_peacel1_02_lp");
                var wave06 = LoadClipByStem("chara_initial_wavehands06_lp");
                var putHandA = LoadClipByStem("chara_initial_puthanda01_lp");
                var toruHappy = LoadClipByStem("motion20_happy_loop");

                rt4k = MakeRT(3840, 2160);
                tex4k = new Texture2D(3840, 2160, TextureFormat.RGBA32, false, false);
                var audits = new JArray();

                void RunShot(
                    string fileName,
                    string label,
                    int charaId,
                    int costumeSetId,
                    string vehicleFbxId,
                    string vehicleVariantId,
                    PrismCharacterGlobalManager.LightingPreset lightingPreset,
                    Color skyColor,
                    Vector4 cabinTint,
                    Vector3 windowLightDir,
                    float seatCushionTopY,
                    Vector3 seatPos,
                    float seatYawDeg,
                    float reclineDeg,
                    Vector3 camPos,
                    Vector3 camAim,
                    float fov,
                    AnimationClip baseSit,
                    AnimationClip upperClip,
                    float upperWeight,
                    float eyeLSmile,
                    float eyeRSmile,
                    float vowelA,
                    float vowelI,
                    float headRollDeg)
                {
                    GameObject veh = null, charGo = null;
                    Avatar av = null;
                    PrismPhotoStudioRig rig = null;
                    try
                    {
                        var prefab = LoadOrImportVehicleFbx(vehicleFbxId);
                        veh = Object.Instantiate(prefab);
                        veh.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
                        veh.transform.localScale = Vector3.one * 100f;

                        // Bind vehicle textures cleanly
                        if (vehicleFbxId == "2080")
                        {
                            var t1 = LoadTex($@"D:\prism_game\01_3D_Models\04_accessories_props\bgmodel_{vehicleVariantId}\bgmodel_{vehicleVariantId}_01.png");
                            var t2 = LoadTex($@"D:\prism_game\01_3D_Models\04_accessories_props\bgmodel_{vehicleVariantId}\bgmodel_{vehicleVariantId}_02.png");
                            var m1 = MakeUnlitMat(t1, false);
                            var m2 = MakeUnlitMat(t2, false);
                            foreach (var mr in veh.GetComponentsInChildren<MeshRenderer>(true))
                            {
                                var m = mr.name.IndexOf("_02", StringComparison.OrdinalIgnoreCase) >= 0 ? m2 : m1;
                                mr.sharedMaterials = Enumerable.Repeat(m, Math.Max(1, mr.sharedMaterials.Length)).ToArray();
                            }
                        }
                        else if (vehicleFbxId == "2084")
                        {
                            var t1 = LoadTex($@"D:\prism_game\01_3D_Models\04_accessories_props\bgmodel_2084\bgmodel_2084_01.png");
                            var t2 = LoadTex($@"D:\prism_game\01_3D_Models\04_accessories_props\bgmodel_2084\bgmodel_2084_02.png");
                            var t3 = LoadTex($@"D:\prism_game\01_3D_Models\04_accessories_props\bgmodel_2084\bgmodel_2084_03.png");
                            var m1 = MakeUnlitMat(t1, false);
                            var m2 = MakeUnlitMat(t2, false);
                            var m3 = MakeUnlitMat(t3, true);
                            foreach (var mr in veh.GetComponentsInChildren<MeshRenderer>(true))
                            {
                                Material m = mr.name.IndexOf("_03", StringComparison.OrdinalIgnoreCase) >= 0 ? m3
                                    : (mr.name.IndexOf("_02", StringComparison.OrdinalIgnoreCase) >= 0 ? m2 : m1);
                                mr.sharedMaterials = Enumerable.Repeat(m, Math.Max(1, mr.sharedMaterials.Length)).ToArray();
                            }
                        }
                        else if (vehicleFbxId == "0170")
                        {
                            var tMain = LoadTex(@"D:\prism_game\01_3D_Models\04_accessories_props\bgmodel_0170\bgmodel_0170.png");
                            var tGlass = LoadTex(@"D:\prism_game\01_3D_Models\04_accessories_props\bgmodel_0170\bgmodel_0170_u2v1.png");
                            var mMain = MakeUnlitMat(tMain, false);
                            var mGlass = MakeUnlitMat(tGlass, true);
                            foreach (var mr in veh.GetComponentsInChildren<MeshRenderer>(true))
                            {
                                var orig = mr.sharedMaterials;
                                var arr = new Material[orig.Length];
                                for (int i = 0; i < orig.Length; i++)
                                {
                                    bool isGlass = orig[i] && orig[i].name.IndexOf("mat_01", StringComparison.OrdinalIgnoreCase) >= 0;
                                    arr[i] = isGlass ? mGlass : mMain;
                                }
                                mr.sharedMaterials = arr;
                            }
                        }
                        else if (vehicleFbxId == "0280")
                        {
                            var tBus = LoadTex(@"D:\prism_game\01_3D_Models\04_accessories_props\bgmodel_0280\t_bgmodel_0280.png");
                            var mBus = MakeUnlitMat(tBus, false);
                            foreach (var mr in veh.GetComponentsInChildren<MeshRenderer>(true))
                                mr.sharedMaterials = Enumerable.Repeat(mBus, Math.Max(1, mr.sharedMaterials.Length)).ToArray();
                        }

                        foreach (var mr in veh.GetComponentsInChildren<MeshRenderer>(true))
                        {
                            mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                            mr.receiveShadows = false;
                        }
                        foreach (var mf in veh.GetComponentsInChildren<MeshFilter>(true))
                        {
                            if (!mf.sharedMesh) continue;
                            var mc = mf.gameObject.GetComponent<MeshCollider>();
                            if (!mc) mc = mf.gameObject.AddComponent<MeshCollider>();
                            mc.sharedMesh = mf.sharedMesh;
                        }
                        Physics.SyncTransforms();

                        // Sync official PrismCharacterGlobalManager time-of-day preset, then angle soft window diffuse light!
                        if (globals) globals.SetPreset(lightingPreset);
                        activeCabinTint = cabinTint;
                        activeWindowLightDir = windowLightDir.normalized;
                        cabinOverrideEnabled = true;
                        foreach (var dl in dirLights)
                        {
                            dl.transform.rotation = Quaternion.LookRotation(-activeWindowLightDir, Vector3.up);
                            dl.color = new Color(cabinTint.x, cabinTint.y, cabinTint.z, 1f);
                            dl.intensity = 1.0f;
                            dl.shadows = LightShadows.None;
                        }
                        cam.clearFlags = CameraClearFlags.SolidColor;
                        cam.backgroundColor = skyColor;

                        Vector3 rayDir = camAim - camPos;
                        bool lineClear = !Physics.Raycast(camPos + rayDir.normalized * 0.04f, rayDir.normalized, out var hitCam, rayDir.magnitude - 0.12f);
                        if (!lineClear)
                            Debug.LogWarning($"[ShowcaseCam] {fileName} sightline hit {hitCam.collider.name} at {hitCam.point}");

                        cam.transform.position = camPos;
                        cam.transform.rotation = Quaternion.LookRotation(rayDir.normalized, Vector3.up);
                        cam.fieldOfView = fov;
                        cam.nearClipPlane = 0.10f;
                        cam.farClipPlane = 80f;

                        charGo = SpawnCharacterWithCloth(null, charaId, costumeSetId);
                        av = (Avatar)Gate("BuildPrismHumanoidAvatar", charGo.transform.GetChild(0).gameObject);
                        rig = new PrismPhotoStudioRig(charGo, av);

                        var audit = rig.ApplyFourSlotPose(new PrismPhotoStudioRig.FourSlotPoseRequest
                        {
                            BaseClip = baseSit,
                            BaseNormalizedTime = 0.50f,
                            WorldPos = seatPos,
                            WorldYawDeg = seatYawDeg,
                            SeatedReclinePitchDeg = reclineDeg,
                            // Preserve official Bandai Namco mocap seated knee/shin curvature inside car cabins (zero IK knee pinch!)
                            AlignFeetToFootrest = false,
                            CheckHandCushionClearance = true,
                            SeatCushionTopY = seatCushionTopY,
                            HandCushionMinClearanceM = 0.015f,
                            UpperBodyClip = upperClip,
                            UpperBodyMask = upperMask,
                            UpperNormalizedTime = 0.50f,
                            UpperWeight = upperWeight,
                            EyebrowWeights = new Dictionary<string, float> { ["eyebrow_L_up"] = 0.16f, ["eyebrow_R_up"] = 0.16f },
                            EyeLSmile = eyeLSmile,
                            EyeRSmile = eyeRSmile,
                            ClosedMouth = (vowelA < 0.01f && vowelI < 0.01f),
                            VowelA = vowelA,
                            VowelI = vowelI,
                            EnableLookAt = true,
                            LookTargetWorld = camPos,
                            HeadTiltRollDeg = headRollDeg,
                            EnableGentleBreathing = true,
                            BreathingTimeSec = 0.6f,
                            ClothSettleSteps = 30,
                        });

                        string outPng = Path.Combine(outDir, fileName);
                        RenderToFile(cam, rt4k, tex4k, outPng, asPng: true);
                        audits.Add(JObject.FromObject(new
                        {
                            fileName,
                            label,
                            charaId,
                            costumeSetId,
                            vehicle = vehicleVariantId,
                            camLineClear = lineClear,
                            audit,
                        }));
                    }
                    finally
                    {
                        cabinOverrideEnabled = false;
                        rig?.Dispose();
                        if (charGo) Object.DestroyImmediate(charGo);
                        if (av) Object.DestroyImmediate(av);
                        if (veh) Object.DestroyImmediate(veh);
                    }
                }

                // 1. 浅仓透 (20) — 专属泳装 0970_20SW02 — 夕阳制作人轿车副驾（暖金柔和车窗漫反射）
                RunShot("shot_01_toru_0970_sedan_sunset_4k.png", "浅仓透 | 专属泳装 0970 | 夕阳轿车",
                    20, 220015, "2080", "2081", PrismCharacterGlobalManager.LightingPreset.Evening,
                    new Color(0.95f, 0.65f, 0.38f, 1f), new Vector4(0.92f, 0.78f, 0.64f, 1f), new Vector3(-0.48f, 0.56f, 0.67f),
                    0.825f, new Vector3(-0.34f, 0.415f, 1.82f), 0f, -9.5f,
                    new Vector3(0.265f, 1.36f, 2.46f), new Vector3(-0.27f, 1.15f, 1.82f), 48f,
                    sit04, toruHappy, 0.78f, 0.15f, 0.15f, 0f, 0.16f, -6.5f);

                // 2. 樋口圆香 (21) — 专属泳装 0971_21SW02 — 夜晚制作人轿车副驾（柔和夜空与仪表漫反射）
                RunShot("shot_02_madoka_0971_sedan_night_4k.png", "樋口圆香 | 专属泳装 0971 | 夜晚轿车",
                    21, 221015, "2080", "2082", PrismCharacterGlobalManager.LightingPreset.NightDark,
                    new Color(0.07f, 0.09f, 0.16f, 1f), new Vector4(0.68f, 0.73f, 0.85f, 1f), new Vector3(-0.42f, 0.52f, 0.74f),
                    0.825f, new Vector3(-0.34f, 0.415f, 1.82f), 0f, -9.0f,
                    new Vector3(0.265f, 1.35f, 2.46f), new Vector3(-0.27f, 1.15f, 1.82f), 47f,
                    sit05, null, 0f, 0f, 0f, 0f, 0.08f, 5.5f);

                // 3. 黛冬优子 (18) — 专属泳装 0968_18SW02 — 日式出租车后排(白蕾丝头枕，柔和散射光+原生顺滑膝弯)
                RunShot("shot_03_fuyuko_0968_taxi_rear_4k.png", "黛冬优子 | 专属泳装 0968 | 日式出租车",
                    18, 218017, "2084", "2084", PrismCharacterGlobalManager.LightingPreset.Day,
                    new Color(0.72f, 0.86f, 0.96f, 1f), new Vector4(0.86f, 0.86f, 0.87f, 1f), new Vector3(-0.52f, 0.54f, 0.66f),
                    0.825f, new Vector3(-0.34f, 0.420f, 0.63f), 0f, -5.5f,
                    new Vector3(0.24f, 1.24f, 1.44f), new Vector3(-0.28f, 1.08f, 0.62f), 52f,
                    sit06, peaceR, 0.85f, 0.95f, 0f, 0.22f, 0.08f, 6.0f);

                // 4. 月冈恋钟 (04) — 专属泳装 0954_04SW02 — 豪华商务保姆车(略抬坐位清除左手陷垫+焦糖暖漫反射)
                RunShot("shot_04_kogane_0954_luxury_van_4k.png", "月冈恋钟 | 专属泳装 0954 | 豪华保姆车",
                    4, 204015, "0170", "0170", PrismCharacterGlobalManager.LightingPreset.Day,
                    new Color(0.84f, 0.91f, 0.98f, 1f), new Vector4(0.88f, 0.84f, 0.80f, 1f), new Vector3(0.42f, 0.56f, 0.71f),
                    0.215f, new Vector3(0.26f, -0.165f, 0.44f), 0f, -8.5f,
                    new Vector3(-0.36f, 0.80f, 1.78f), new Vector3(0.18f, 0.48f, 0.44f), 40f,
                    sit02, wave06, 0.88f, 0.30f, 0.30f, 0.24f, 0f, -5.0f);

                // 5. 铃木羽那 (27) — 专属泳装 0977_27SW02 — 外景合宿大巴(白窗帘柔和漫反射)
                RunShot("shot_05_hana_0977_tour_bus_4k.png", "铃木羽那 | 专属泳装 0977 | 外景合宿大巴",
                    27, 227012, "0280", "0280", PrismCharacterGlobalManager.LightingPreset.Day,
                    new Color(0.68f, 0.86f, 0.99f, 1f), new Vector4(0.85f, 0.87f, 0.90f, 1f), new Vector3(0.50f, 0.55f, 0.67f),
                    0.345f, new Vector3(0.46f, 0.005f, 0.45f), 0f, -4.0f,
                    new Vector3(-0.44f, 0.92f, 1.58f), new Vector3(0.36f, 0.68f, 0.45f), 44f,
                    sit03, peaceR, 0.85f, 0.35f, 0.35f, 0.20f, 0f, 6.0f);

                // 6. 大崎甘奈 (16) — 水手服泳装 0715_SLRMZG — 白天制作人轿车副驾(清透柔和车窗光)
                RunShot("shot_06_amana_0715_sedan_day_4k.png", "大崎甘奈 | 水手泳装 0715 | 白天轿车",
                    16, 16015, "2080", "2080", PrismCharacterGlobalManager.LightingPreset.Day,
                    new Color(0.72f, 0.88f, 0.99f, 1f), new Vector4(0.88f, 0.88f, 0.89f, 1f), new Vector3(-0.48f, 0.56f, 0.67f),
                    0.825f, new Vector3(-0.34f, 0.415f, 1.82f), 0f, -9.5f,
                    new Vector3(0.265f, 1.38f, 2.46f), new Vector3(-0.27f, 1.20f, 1.82f), 52f,
                    sit03, peaceR, 0.82f, 0.25f, 0.25f, 0.18f, 0.10f, -6.0f);

                var rep = new JObject
                {
                    ["resolution"] = "3840x2160",
                    ["lightingMode"] = "car_cabin_clean_no_false_depthrim_v3",
                    ["depthRimDisabledInCabin"] = true,
                    ["diffuseBorder"] = activeDiffuseBorder,
                    ["diffuseBlur"] = activeDiffuseBlur,
                    ["shotCount"] = audits.Count,
                    ["shots"] = audits,
                };
                File.WriteAllText(Path.Combine(outDir, "showcase_report.json"), rep.ToString(Formatting.Indented), new UTF8Encoding(false));
                Debug.Log($"[CarSwimsuitShowcase] COMPLETE | shots={audits.Count}");
            }
            finally
            {
                UnityEngine.Rendering.RenderPipelineManager.beginCameraRendering -= carCabinLightHook;
                Shader.EnableKeyword("ENABLE_DEPTH_OFFSET_RIM_LIGHT");
                if (globals) globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
                for (int i = 0; i < dirLights.Length; i++)
                {
                    if (!dirLights[i]) continue;
                    dirLights[i].transform.rotation = origLightRots[i];
                    dirLights[i].color = origLightCols[i];
                    dirLights[i].intensity = origLightInts[i];
                }
                Physics.queriesHitBackfaces = prevBackface;
                office.SetActive(true);
                cam.clearFlags = origClearFlags;
                cam.backgroundColor = origBgColor;
                cam.transform.SetPositionAndRotation(origCamPos, origCamRot);
                cam.fieldOfView = origFov;
                cam.nearClipPlane = origNear;
                cam.farClipPlane = origFar;
                if (rt4k) { rt4k.Release(); Object.DestroyImmediate(rt4k); }
                if (tex4k) Object.DestroyImmediate(tex4k);
                foreach (var a in tempAssets) if (a) Object.DestroyImmediate(a);
                foreach (var b in bundles.Values) if (b) b.Unload(true);
            }
        }

        public static void BatchDiagnoseSkinSeam()
        {
            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var bench = Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            if (bench) bench.gameObject.SetActive(false);
            var cam = Camera.main;
            var office = GameObject.Find("DioramaBackground_0001_0101");
            if (office) office.SetActive(false);

            string outDir = Path.Combine(RootDir, "_review_packs/photo_studio_car_swimsuit_showcase/diag");
            Directory.CreateDirectory(outDir);

            var candDoc = JObject.Parse(File.ReadAllText(Path.Combine(CatalogDir, "photo_poses_v1_candidates.json"), Encoding.UTF8));
            string sit02Hash = (string)((JArray)candDoc["poses"]).OfType<JObject>()
                .First(x => string.Equals((string)x["clip"], "chara_initial_sitwait02_lp", StringComparison.OrdinalIgnoreCase))["hash"];
            string waveHash = (string)((JArray)candDoc["poses"]).OfType<JObject>()
                .First(x => string.Equals((string)x["clip"], "chara_initial_wavehands06_lp", StringComparison.OrdinalIgnoreCase))["hash"];
            string maskHash = (string)candDoc["officialMasks"]["upperbody"]["hash"];

            var bSit = LoadUnityFsBundle(sit02Hash);
            var bWave = LoadUnityFsBundle(waveHash);
            var bMask = LoadUnityFsBundle(maskHash);
            var globals = PrismCharacterGlobalManager.Active ?? Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            var dirLights = Object.FindObjectsByType<Light>(FindObjectsSortMode.None).Where(l => l.type == LightType.Directional).ToArray();

            GameObject veh = null, charGo = null;
            Avatar av = null;
            PrismPhotoStudioRig rig = null;
            RenderTexture rt = null;
            Texture2D tex = null;
            int diagMode = 0; // 0=base, 1=rimOff, 2=flatShade, 3=noTess
            Action<UnityEngine.Rendering.ScriptableRenderContext, Camera> hook = (ctx, c) =>
            {
                Shader.SetGlobalVector("_SaturateLightColorAmbientSky", new Vector4(0.88f, 0.84f, 0.80f, 1f));
                Shader.SetGlobalFloat("_DiffuseBorder", 0.30f);
                Shader.SetGlobalFloat("_DiffuseBlur", 0.45f);
                Shader.SetGlobalFloat("_PrismRimEnabled", diagMode == 1 ? 0f : 0.35f);
                if (diagMode == 1) Shader.DisableKeyword("ENABLE_DEPTH_OFFSET_RIM_LIGHT");
            };
            UnityEngine.Rendering.RenderPipelineManager.beginCameraRendering += hook;

            try
            {
                var prefab = LoadOrImportVehicleFbx("0170");
                veh = Object.Instantiate(prefab);
                veh.transform.localScale = Vector3.one * 100f;
                var sh = Shader.Find("Universal Render Pipeline/Unlit");
                var tMain = new Texture2D(2, 2, TextureFormat.RGBA32, true, false);
                tMain.LoadImage(File.ReadAllBytes(@"D:\prism_game\01_3D_Models\04_accessories_props\bgmodel_0170\bgmodel_0170.png"), false);
                var mMain = new Material(sh) { mainTexture = tMain };
                if (mMain.HasProperty("_BaseMap")) mMain.SetTexture("_BaseMap", tMain);
                foreach (var mr in veh.GetComponentsInChildren<MeshRenderer>(true))
                {
                    mr.sharedMaterials = Enumerable.Repeat(mMain, mr.sharedMaterials.Length).ToArray();
                    mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                    mr.receiveShadows = false;
                }

                if (globals) globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
                Vector3 wDir = new Vector3(0.42f, 0.56f, 0.71f).normalized;
                foreach (var dl in dirLights)
                {
                    dl.transform.rotation = Quaternion.LookRotation(-wDir, Vector3.up);
                    dl.intensity = 1f;
                    dl.shadows = LightShadows.None;
                }

                charGo = SpawnCharacterWithCloth(null, 4, 204015);
                av = (Avatar)Gate("BuildPrismHumanoidAvatar", charGo.transform.GetChild(0).gameObject);
                rig = new PrismPhotoStudioRig(charGo, av);

                // Log all active renderers and materials on Kogane 0954!
                var sb = new StringBuilder();
                foreach (var r in charGo.GetComponentsInChildren<Renderer>(true))
                {
                    sb.AppendLine($"R: {r.name} active={r.gameObject.activeInHierarchy} enabled={r.enabled} mats=[{string.Join(", ", r.sharedMaterials.Select(m => m ? $"{m.name}({m.shader.name},ShadeOn={(m.HasProperty("_ShadeOn")?m.GetFloat("_ShadeOn"):-1)},Stocking={(m.HasProperty("_StockingSheer")?m.GetFloat("_StockingSheer"):-1)},RimEff={(m.HasProperty("_RimEffectTex")&&m.GetTexture("_RimEffectTex")?m.GetTexture("_RimEffectTex").name:"null")},ShadeTex={(m.HasProperty("_ShadeTex")&&m.GetTexture("_ShadeTex")?m.GetTexture("_ShadeTex").name:"null")})" : "null"))}]");
                }
                File.WriteAllText(Path.Combine(outDir, "kogane_renderers.txt"), sb.ToString(), new UTF8Encoding(false));

                cam.clearFlags = CameraClearFlags.SolidColor;
                cam.backgroundColor = new Color(0.84f, 0.91f, 0.98f, 1f);
                cam.transform.position = new Vector3(-0.36f, 0.80f, 1.78f);
                cam.transform.rotation = Quaternion.LookRotation((new Vector3(0.18f, 0.42f, 0.44f) - cam.transform.position).normalized, Vector3.up);
                cam.fieldOfView = 35f;
                cam.nearClipPlane = 0.10f;

                rig.ApplyFourSlotPose(new PrismPhotoStudioRig.FourSlotPoseRequest
                {
                    BaseClip = bSit.LoadAllAssets<AnimationClip>().First(),
                    BaseNormalizedTime = 0.50f,
                    WorldPos = new Vector3(0.26f, -0.165f, 0.44f),
                    WorldYawDeg = 0f,
                    SeatedReclinePitchDeg = -8.5f,
                    AlignFeetToFootrest = false,
                    UpperBodyClip = bWave.LoadAllAssets<AnimationClip>().First(),
                    UpperBodyMask = bMask.LoadAllAssets<AvatarMask>().First(),
                    UpperNormalizedTime = 0.50f,
                    UpperWeight = 0.88f,
                    EnableLookAt = true,
                    LookTargetWorld = cam.transform.position,
                    ClothSettleSteps = 30,
                });

                rt = MakeRT(1280, 720);
                tex = new Texture2D(1280, 720, TextureFormat.RGBA32, false, false);

                diagMode = 0; RenderToFile(cam, rt, tex, Path.Combine(outDir, "diag_0_base.png"), true);
                diagMode = 1; RenderToFile(cam, rt, tex, Path.Combine(outDir, "diag_1_rim_off.png"), true);

                // Pass 2: clone skin materials & force _ShadeOn=0 + _StockingSheer=0 to test Toon vs Mesh/Tex!
                var skinSmrs = charGo.GetComponentsInChildren<SkinnedMeshRenderer>(true).Where(s => s.name.IndexOf("bodyskin", StringComparison.OrdinalIgnoreCase) >= 0).ToArray();
                var origMats = skinSmrs.Select(s => s.sharedMaterials).ToArray();
                try
                {
                    foreach (var s in skinSmrs)
                    {
                        var mats = s.sharedMaterials.Select(m => { var c = new Material(m); c.SetFloat("_ShadeOn", 0f); c.SetFloat("_StockingSheer", 0f); return c; }).ToArray();
                        s.sharedMaterials = mats;
                    }
                    diagMode = 1; RenderToFile(cam, rt, tex, Path.Combine(outDir, "diag_2_shade_off.png"), true);

                    // Pass 3: keep _ShadeOn=1, set _ShadeEffect=0.35 (softer anime skin shade) & _DiffuseBlur=0.45 & rimOff!
                    for (int i = 0; i < skinSmrs.Length; i++)
                    {
                        var mats = origMats[i].Select(m => { var c = new Material(m); c.SetFloat("_ShadeOn", 1f); c.SetFloat("_ShadeEffect", 0.35f); c.SetFloat("_StockingSheer", 0f); return c; }).ToArray();
                        skinSmrs[i].sharedMaterials = mats;
                    }
                    diagMode = 1; RenderToFile(cam, rt, tex, Path.Combine(outDir, "diag_3_soft_skin_effect.png"), true);
                }
                finally
                {
                    for (int i = 0; i < skinSmrs.Length; i++) skinSmrs[i].sharedMaterials = origMats[i];
                }
                Debug.Log("[DiagSkinSeam] COMPLETE");
            }
            finally
            {
                UnityEngine.Rendering.RenderPipelineManager.beginCameraRendering -= hook;
                if (rt) { rt.Release(); Object.DestroyImmediate(rt); }
                if (tex) Object.DestroyImmediate(tex);
                rig?.Dispose();
                if (charGo) Object.DestroyImmediate(charGo);
                if (av) Object.DestroyImmediate(av);
                if (veh) Object.DestroyImmediate(veh);
                bSit.Unload(true); bWave.Unload(true); bMask.Unload(true);
            }
        }
    }
}
