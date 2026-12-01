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
using UnityEngine.Experimental.Rendering;
using Object = UnityEngine.Object;

namespace Prism283.Editor
{
    public static class PrismDramaStep3RunnerEditor
    {
        const string CacheDir = @"D:\SCSPDownloader\SCSPDownloader\.scsp-cache";
        const string ScenePath = "Assets/_PRISM/Generated/Fuyuko18AKZN_Office0010.unity";
        static readonly string RootDir = Path.GetFullPath(Application.dataPath + "/../..");
        static readonly string CatalogDir = Path.Combine(RootDir, "docs/drama_catalog_v1");
        static readonly string SamplesDir = Path.Combine(RootDir, "tools/prism_drama_compiler/samples_out");
        static readonly string OutBaseDir = Path.Combine(RootDir, "_review_packs/drama_step3_replay");

        static object Gate(string name, params object[] args)
        {
            var m = typeof(PrismGateC1VerifierEditor).GetMethod(name, BindingFlags.NonPublic | BindingFlags.Static)
                ?? throw new MissingMethodException(name);
            return m.Invoke(null, args);
        }

        static GameObject SpawnInitializedPrefab(string assetPath)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(assetPath);
            if (!prefab) throw new IOException("Missing character prefab: " + assetPath);
            var holder = new GameObject("Step3InitHolder");
            holder.SetActive(false);
            GameObject go;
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

        static Dictionary<string, float> LoadPresetWeights(JObject faceCatalog, string presetName)
        {
            var res = new Dictionary<string, float>(StringComparer.OrdinalIgnoreCase);
            var presets = faceCatalog["presets"] as JObject;
            var p = presets?[presetName]?["terminalDriverWeights"] as JObject;
            if (p != null)
            {
                foreach (var prop in p.Properties())
                    res[prop.Name] = (float)prop.Value;
            }
            return res;
        }

        sealed class ActorPlayback
        {
            public string Id;
            public JObject PlanActor;
            public PrismDramaCharacterRig Rig;
            public Avatar Avatar;
            public List<JObject> BodySegments;
            public List<JObject> ExprSegments;
            public float[] X, Z, Yaw, NeckYaw, NeckPitch, NeckRoll, EyeClose;
            public Vector4[] IrisL, IrisR;
            public float[][] Vowels;
            public Vector3 PrevLeftFoot, PrevRightFoot;
            public bool HasPrevFeet;
        }

        public static void BatchStep3ReplaySamples()
        {
            Directory.CreateDirectory(OutBaseDir);
            ReplayOnePlan(
                Path.Combine(SamplesDir, "sample_standing_plan.json"),
                "sample_standing",
                new[] { 0, 35, 130, 240, 360, 495 }
            );
            ReplayOnePlan(
                Path.Combine(SamplesDir, "sample_walkin_plan.json"),
                "sample_walkin",
                new[] { 0, 48, 135, 240, 420, 540 }
            );
            Debug.Log("[Drama Step 3] REPLAY_ALL_COMPLETE");
        }

        static void ReplayOnePlan(string planPath, string runName, int[] keyFrames)
        {
            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var bench = Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            if (bench) bench.gameObject.SetActive(false);
            var cam = Camera.main;
            var office = GameObject.Find("DioramaBackground_0001_0101");
            if (!cam || !office) throw new InvalidOperationException("Missing main camera or office scene");

            var plan = JObject.Parse(File.ReadAllText(planPath, Encoding.UTF8));
            var sceneCat = JObject.Parse(File.ReadAllText(Path.Combine(CatalogDir, "scene_office_0001_0101.catalog.json"), Encoding.UTF8));
            var faceCat = JObject.Parse(File.ReadAllText(Path.Combine(CatalogDir, "face_and_rig_v1.catalog.json"), Encoding.UTF8));

            float groundY = (float)sceneCat["floor"]["bounds"]["max"][1];
            int duration = (int)plan["durationFrames"];
            string camKey = (string)plan["scene"]["camera"]["key"];
            var camCfg = ((JArray)sceneCat["cameras"]).Single(c => (string)c["key"] == camKey);
            Vector3 Vec3(JToken t) => new Vector3((float)t[0], (float)t[1], (float)t[2]);

            // Apply scene prop visibility (Office_pdesk visually hidden for living_window_front)
            Transform pdesk = office.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "Office_pdesk");
            bool pdeskOrig = pdesk && pdesk.gameObject.activeSelf;
            var hiddenProps = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            if (plan["scene"]["props"] is JArray propsArr)
            {
                foreach (var p in propsArr)
                    if (((string)p["visibility"]) == "hidden") hiddenProps.Add((string)p["key"]);
            }
            if (pdesk) pdesk.gameObject.SetActive(!hiddenProps.Contains("Office_pdesk"));

            Gate("AimCamera", cam, Vec3(camCfg["position"]), Vec3(camCfg["aim"]), (float)camCfg["fovY"]);

            var runDir = Path.Combine(OutBaseDir, runName);
            var framesDir = Path.Combine(runDir, "frames");
            var keysDir = Path.Combine(runDir, "keyframes");
            Directory.CreateDirectory(framesDir);
            Directory.CreateDirectory(keysDir);

            var bundlesByHash = new Dictionary<string, AssetBundle>();
            var clipsByKey = new Dictionary<string, AnimationClip>();
            var presetCache = new Dictionary<string, Dictionary<string, float>>();
            var actors = new List<ActorPlayback>();

            RenderTexture rtVid = null, rtKey = null;
            Texture2D texVid = null, texKey = null;

            try
            {
                // Preload presets
                foreach (string pk in new[] { "Preset_Reset_00", "Preset_Smile_00" })
                    presetCache[pk] = LoadPresetWeights(faceCat, pk);

                var actorsObj = (JObject)plan["actors"];
                foreach (var prop in actorsObj.Properties())
                {
                    var act = (JObject)prop.Value;
                    bool boneForbidden = (bool?)act["eyeLookAtDriver"]?["boneRotationForbidden"] ?? false;
                    if (!boneForbidden)
                        throw new InvalidOperationException($"Actor {prop.Name} plan missing boneRotationForbidden=true");

                    var bodySegs = ((JArray)act["bodySegments"]).Cast<JObject>().ToList();
                    foreach (var seg in bodySegs)
                    {
                        string cname = (string)seg["clip"];
                        string hash = (string)seg["hash"];
                        if (!clipsByKey.ContainsKey(cname))
                        {
                            if (!bundlesByHash.TryGetValue(hash, out var b))
                            {
                                b = LoadUnityFsBundle(hash);
                                bundlesByHash[hash] = b;
                            }
                            var clip = b.LoadAllAssets<AnimationClip>()
                                .FirstOrDefault(c => c.name.Equals(cname, StringComparison.OrdinalIgnoreCase))
                                ?? b.LoadAllAssets<AnimationClip>().First();
                            clipsByKey[cname] = clip;
                        }
                    }

                    var go = SpawnInitializedPrefab((string)act["prefab"]);
                    var dress = go.transform.GetChild(0);
                    var av = (Avatar)Gate("BuildPrismHumanoidAvatar", dress.gameObject);
                    var rig = new PrismDramaCharacterRig(go, av);

                    var pf = (JObject)act["perFrame"];
                    float[] ToF(string k) => ((JArray)pf[k]).Select(v => (float)v).ToArray();
                    Vector4[] ToV4(string k) => ((JArray)pf[k]).Select(v => new Vector4((float)v[0], (float)v[1], (float)v[2], (float)v[3])).ToArray();
                    float[][] ToVowels() => ((JArray)pf["mouthVowels"]).Select(r => ((JArray)r).Select(v => (float)v).ToArray()).ToArray();

                    actors.Add(new ActorPlayback
                    {
                        Id = prop.Name,
                        PlanActor = act,
                        Rig = rig,
                        Avatar = av,
                        BodySegments = bodySegs,
                        ExprSegments = ((JArray)act["expressionSegments"]).Cast<JObject>().ToList(),
                        X = ToF("x"),
                        Z = ToF("z"),
                        Yaw = ToF("yawDeg"),
                        NeckYaw = ToF("neckYawDeg"),
                        NeckPitch = ToF("neckPitchDeg"),
                        NeckRoll = ToF("neckRollDeg"),
                        EyeClose = ToF("eyeClose"),
                        IrisL = ToV4("irisUvL"),
                        IrisR = ToV4("irisUvR"),
                        Vowels = ToVowels(),
                    });
                }

                // Reusable capture buffers (zero per-frame GC)
                RenderTexture MakeRT(int w, int h)
                {
                    var d = new RenderTextureDescriptor(w, h, GraphicsFormat.R8G8B8A8_UNorm, GraphicsFormat.D32_SFloat_S8_UInt)
                    { msaaSamples = 1, useMipMap = false, autoGenerateMips = false, sRGB = false };
                    var rt = new RenderTexture(d);
                    rt.Create();
                    return rt;
                }
                rtVid = MakeRT(1280, 720);
                texVid = new Texture2D(1280, 720, TextureFormat.RGBA32, false, false);
                rtKey = MakeRT(1920, 1080);
                texKey = new Texture2D(1920, 1080, TextureFormat.RGBA32, false, false);

                void RenderAndSave(RenderTexture rt, Texture2D tex, string filePath, bool asPng)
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
                        File.WriteAllBytes(filePath, asPng ? tex.EncodeToPNG() : tex.EncodeToJPG(92));
                    }
                    finally
                    {
                        cam.targetTexture = prevT;
                        RenderTexture.active = prevA;
                    }
                }

                var keySet = new HashSet<int>(keyFrames);

                // Live G12 / G14 telemetry accumulators
                float maxSecondaryStretchPct = 0f;
                float maxEyeBoneDriftDeg = 0f;
                int totalSecondaryLinks = 0;
                float maxPlantedFootDriftM = 0f;
                float minFootYRelGround = float.PositiveInfinity;
                float maxLowFootYRelGround = float.NegativeInfinity;
                int worstFootDriftFrame = -1;
                string worstFootDriftActor = "";
                int videoFramesWritten = 0;

                for (int f = 0; f < duration; f++)
                {
                    bool captureVid = (f % 2 == 0);
                    bool captureKey = keySet.Contains(f);
                    bool needRender = captureVid || captureKey;

                    foreach (var a in actors)
                    {
                        // 1) Find active body segment & optional fade-in from previous segment
                        int segIdx = 0;
                        for (int s = 0; s < a.BodySegments.Count; s++)
                        {
                            int s0 = (int)a.BodySegments[s]["startFrame"];
                            int s1 = (int)a.BodySegments[s]["endFrame"];
                            if (f >= s0 && f < s1) { segIdx = s; break; }
                        }
                        var seg = a.BodySegments[segIdx];
                        string cname = (string)seg["clip"];
                        var clip = clipsByKey[cname];
                        int sStart = (int)seg["startFrame"];
                        int clipOff = (int?)seg["clipOffsetFrame"] ?? 0;
                        bool loop = (bool?)seg["loop"] ?? false;
                        int fadeIn = (int?)seg["fadeInFrames"] ?? 0;
                        double tPrimary = (f - sStart + clipOff) / 60.0;
                        if (loop && clip.length > 0.001f) tPrimary %= clip.length;
                        else tPrimary = Math.Min(clip.length, Math.Max(0.0, tPrimary));

                        AnimationClip prevClip = null;
                        double tPrev = 0.0;
                        float alpha = 1f;
                        if (fadeIn > 0 && segIdx > 0 && (f - sStart) < fadeIn)
                        {
                            var prevSeg = a.BodySegments[segIdx - 1];
                            prevClip = clipsByKey[(string)prevSeg["clip"]];
                            int pStart = (int)prevSeg["startFrame"];
                            int pOff = (int?)prevSeg["clipOffsetFrame"] ?? 0;
                            bool pLoop = (bool?)prevSeg["loop"] ?? false;
                            tPrev = (f - pStart + pOff) / 60.0;
                            if (pLoop && prevClip.length > 0.001f) tPrev %= prevClip.length;
                            else tPrev = Math.Min(prevClip.length, Math.Max(0.0, tPrev));
                            alpha = (f - sStart + 1f) / (fadeIn + 1f);
                        }

                        // 2) Fixed execution order: Body -> Root Align -> Neck/Head IK + Sync -> _IrisUV -> Face/Mouth
                        a.Rig.EvaluateBody(clip, tPrimary, prevClip, tPrev, alpha);
                        a.Rig.AlignRootToTargetHipsXZ(new Vector3(a.X[f], groundY, a.Z[f]), a.Yaw[f]);
                        a.Rig.ApplyNeckHeadAndSync(a.NeckYaw[f], a.NeckPitch[f], a.NeckRoll[f], forceReskin: needRender);
                        a.Rig.SetIrisUV(a.IrisL[f], a.IrisR[f]);

                        // Expression preset lookup
                        string presetName = "Preset_Reset_00";
                        foreach (var es in a.ExprSegments)
                        {
                            if (f >= (int)es["startFrame"] && f < (int)es["endFrame"])
                            {
                                presetName = (string)es["preset"];
                                break;
                            }
                        }
                        if (!presetCache.TryGetValue(presetName, out var exprW)) exprW = presetCache["Preset_Reset_00"];
                        var vw = a.Vowels[f];
                        a.Rig.ApplyFaceState(exprW, closedMouth: true, eyeClose: a.EyeClose[f],
                            vA: vw[0], vI: vw[1], vU: vw[2], vE: vw[3], vO: vw[4], pumpSteps: needRender ? 4 : 1);

                        // 3) Live G12 & G14 telemetry
                        var g12 = a.Rig.MeasureG12Live();
                        if (g12.maxStretchPct > maxSecondaryStretchPct) maxSecondaryStretchPct = g12.maxStretchPct;
                        if (g12.maxEyeBoneDriftDeg > maxEyeBoneDriftDeg) maxEyeBoneDriftDeg = g12.maxEyeBoneDriftDeg;
                        if (f == 0) totalSecondaryLinks += g12.linkCount;

                        var (lf, rf) = a.Rig.MeasureFeetLive();
                        float lowY = Math.Min(lf.y, rf.y) - groundY;
                        if (lowY < minFootYRelGround) minFootYRelGround = lowY;
                        if (lowY > maxLowFootYRelGround) maxLowFootYRelGround = lowY;

                        bool isWalk = ((string)seg["role"]) == "walk" || ((string)seg["role"]) == "turn";
                        if (a.HasPrevFeet && !isWalk)
                        {
                            float dL = Vector2.Distance(new Vector2(lf.x, lf.z), new Vector2(a.PrevLeftFoot.x, a.PrevLeftFoot.z));
                            float dR = Vector2.Distance(new Vector2(rf.x, rf.z), new Vector2(a.PrevRightFoot.x, a.PrevRightFoot.z));
                            float minPlanted = Math.Min(dL, dR);
                            if (minPlanted > maxPlantedFootDriftM)
                            {
                                maxPlantedFootDriftM = minPlanted;
                                worstFootDriftFrame = f;
                                worstFootDriftActor = a.Id;
                            }
                        }
                        a.PrevLeftFoot = lf;
                        a.PrevRightFoot = rf;
                        a.HasPrevFeet = true;
                    }

                    if (captureVid)
                    {
                        RenderAndSave(rtVid, texVid, Path.Combine(framesDir, $"f_{videoFramesWritten:D4}.jpg"), asPng: false);
                        videoFramesWritten++;
                    }
                    if (captureKey)
                    {
                        RenderAndSave(rtKey, texKey, Path.Combine(keysDir, $"key_f{f:D4}.png"), asPng: true);
                    }
                }

                bool g12Pass = maxSecondaryStretchPct <= 5.0f && maxEyeBoneDriftDeg <= 0.01f;
                bool g14Pass = maxPlantedFootDriftM <= 0.020f && minFootYRelGround >= -0.04f;

                var runtimeReport = new JObject
                {
                    ["runName"] = runName,
                    ["planPath"] = planPath,
                    ["durationFrames60"] = duration,
                    ["videoFrames30fps"] = videoFramesWritten,
                    ["camera"] = camKey,
                    ["G12"] = JObject.FromObject(new
                    {
                        status = g12Pass ? "PASS" : "BLOCKED",
                        secondaryBoneLinksChecked = totalSecondaryLinks,
                        maxSecondaryBoneStretchPct = Math.Round(maxSecondaryStretchPct, 4),
                        maxEyeBoneRotationDriftDeg = Math.Round(maxEyeBoneDriftDeg, 5),
                        boneRotationForbiddenVerified = maxEyeBoneDriftDeg <= 0.01f,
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
                File.WriteAllText(Path.Combine(runDir, $"{runName}_step3_runtime_report.json"),
                    runtimeReport.ToString(Formatting.Indented), new UTF8Encoding(false));
                Debug.Log($"[Drama Step 3] {runName} DONE | G12={(g12Pass ? "PASS" : "BLOCKED")} (stretch={maxSecondaryStretchPct:F2}%, eyeBoneDrift={maxEyeBoneDriftDeg:F4}deg) | G14={(g14Pass ? "PASS" : "BLOCKED")} (plantedDrift={maxPlantedFootDriftM:F5}m)");
            }
            finally
            {
                if (pdesk) pdesk.gameObject.SetActive(pdeskOrig);
                if (rtVid) { rtVid.Release(); Object.DestroyImmediate(rtVid); }
                if (rtKey) { rtKey.Release(); Object.DestroyImmediate(rtKey); }
                if (texVid) Object.DestroyImmediate(texVid);
                if (texKey) Object.DestroyImmediate(texKey);
                foreach (var a in actors)
                {
                    a.Rig?.Dispose();
                    if (a.Rig?.Root) Object.DestroyImmediate(a.Rig.Root);
                    if (a.Avatar) Object.DestroyImmediate(a.Avatar);
                }
                foreach (var b in bundlesByHash.Values) if (b) b.Unload(true);
            }
        }

        public static void BatchMeasureAndRunOfficeDance()
        {
            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var bench = Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            if (bench) bench.gameObject.SetActive(false);
            var cam = Camera.main;
            var office = GameObject.Find("DioramaBackground_0001_0101");
            if (!cam || !office) throw new InvalidOperationException("Missing main camera or office scene");

            var sceneCat = JObject.Parse(File.ReadAllText(Path.Combine(CatalogDir, "scene_office_0001_0101.catalog.json"), Encoding.UTF8));
            var faceCat = JObject.Parse(File.ReadAllText(Path.Combine(CatalogDir, "face_and_rig_v1.catalog.json"), Encoding.UTF8));
            float groundY = (float)sceneCat["floor"]["bounds"]["max"][1];
            var camCfg = ((JArray)sceneCat["cameras"]).Single(c => (string)c["key"] == "living_window_front");
            Vector3 Vec3(JToken t) => new Vector3((float)t[0], (float)t[1], (float)t[2]);

            Transform pdesk = office.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "Office_pdesk");
            bool pdeskOrig = pdesk && pdesk.gameObject.activeSelf;
            if (pdesk) pdesk.gameObject.SetActive(false);
            Gate("AimCamera", cam, Vec3(camCfg["position"]), Vec3(camCfg["aim"]), (float)camCfg["fovY"]);

            var candidates = new (string name, string hash, string unit)[]
            {
                ("009_wanddc_dancelesson_01", "XNKZDFCQRZAX6AYSJSXC5BGQ5I", "Straylight - Wandering Dream Chaser (Pos 1)"),
                ("009_wanddc_dancelesson_02", "MNNQFWNZGCLJBIGYF3LPCZWPZM", "Straylight - Wandering Dream Chaser (Pos 2)"),
                ("013_hideat_dancelesson_01", "FAM57WLY5VAYDHJRVHYEDBFWTA", "Straylight - Hide & Attack (Pos 1)"),
                ("007_itubok_dancelesson_01", "DDSHM2OLMVXJKXDA6MWE2SD2TE", "Noctchill - Itsudatte Bokura wa (Pos 1)"),
                ("003_hikari_dancelesson_01", "YDCVUBHNDRQJZTX52YJ7J3FB6M", "Illumination Stars - Hikari no Destination (Pos 1)"),
                ("008_alstro_dancelesson_01", "ZZCHBKTZG5CDAF3D7CDWW3WTSQ", "Alstroemeria - Alstroemeria (Pos 1)"),
                ("000_speciallesson_05_01",   "JX6K3WCWL24BKDPGWYYBZFYAF4", "283 Special Lesson 05 (Pos 1)"),
            };

            string fuyukoPrefab = "Assets/_PRISM/Generated/Characters/m_dress_0021_18pl01_00_m_hair_18_001_00000.prefab";
            var danceDir = Path.Combine(OutBaseDir, "office_dance_fuyuko");
            var framesDir = Path.Combine(danceDir, "frames");
            var keysDir = Path.Combine(danceDir, "keyframes");
            Directory.CreateDirectory(framesDir);
            Directory.CreateDirectory(keysDir);

            GameObject go = null;
            Avatar av = null;
            PrismDramaCharacterRig rig = null;
            RenderTexture rtVid = null, rtKey = null;
            Texture2D texVid = null, texKey = null;

            try
            {
                go = SpawnInitializedPrefab(fuyukoPrefab);
                av = (Avatar)Gate("BuildPrismHumanoidAvatar", go.transform.GetChild(0).gameObject);
                rig = new PrismDramaCharacterRig(go, av);

                var measured = new JArray();
                string bestName = null, bestHash = null, bestUnit = null;
                float bestScore = float.PositiveInfinity;
                Vector3 bestAnchor = new Vector3(0.56f, groundY, 0.34f);
                float bestYaw = 0f;
                int bestStartFrame = 0;
                int bestPlayFrames = 720;

                // Safe open-aisle living room box (with 0.34m stand radius clear of table_wood1 Z=-0.47, Pdesk Z=+1.19, west shelf X=-1.47, TV X=+1.51)
                const float SafeXMin = -0.85f, SafeXMax = 1.95f;
                const float SafeZMin = -0.10f, SafeZMax = 0.82f;
                Vector3 aisleCenter = new Vector3(0.56f, groundY, 0.14f);

                foreach (var cand in candidates)
                {
                    AssetBundle b = null;
                    try
                    {
                        b = LoadUnityFsBundle(cand.hash);
                        var clip = b.LoadAllAssets<AnimationClip>().FirstOrDefault();
                        if (!clip) continue;
                        int totalF = Mathf.Min(900, Mathf.RoundToInt(clip.length * 60f));
                        if (totalF < 180) continue;

                        // SCSP stage-front dance clips face +Z natively (directly toward living_window_front at Z=+2.72)
                        float alignYaw = 0f;

                        // Sample full clip at 10Hz to measure true XZ footprint & find tightest 15s (900f) window
                        var xs = new List<float>();
                        var zs = new List<float>();
                        go.transform.SetPositionAndRotation(new Vector3(0f, groundY, 0f), Quaternion.Euler(0f, alignYaw, 0f));
                        int step = 6;
                        for (int f = 0; f < totalF; f += step)
                        {
                            rig.EvaluateBody(clip, f / 60.0);
                            xs.Add(rig.Hips.position.x);
                            zs.Add(rig.Hips.position.z);
                        }
                        float minX = xs.Min(), maxX = xs.Max(), minZ = zs.Min(), maxZ = zs.Max();
                        float spanX = maxX - minX, spanZ = maxZ - minZ;
                        Vector3 midOff = new Vector3((minX + maxX) * 0.5f, 0f, (minZ + maxZ) * 0.5f);
                        Vector3 anchor = aisleCenter - midOff;
                        anchor.y = groundY;

                        bool fitsAisle = (minX + anchor.x >= SafeXMin) && (maxX + anchor.x <= SafeXMax) &&
                                         (minZ + anchor.z >= SafeZMin) && (maxZ + anchor.z <= SafeZMax);

                        int winF = Mathf.Min(900, totalF);
                        measured.Add(JObject.FromObject(new
                        {
                            clip = cand.name,
                            hash = cand.hash,
                            unit = cand.unit,
                            lengthSec = Math.Round(clip.length, 3),
                            sampledFrames60 = totalF,
                            alignYawDeg = Math.Round(alignYaw, 1),
                            spanXM = Math.Round(spanX, 3),
                            spanZM = Math.Round(spanZ, 3),
                            fitsOfficeAisle = fitsAisle,
                            recommendedAnchor = new[] { Math.Round(anchor.x, 3), Math.Round(anchor.y, 4), Math.Round(anchor.z, 3) },
                        }));

                        // Score: strongly prefer fitsOfficeAisle + Straylight unit + compact Z span
                        float score = (fitsAisle ? 0f : 100f) + spanZ * 2.5f + spanX * 0.8f - (cand.unit.StartsWith("Straylight") ? 0.35f : 0f);
                        if (score < bestScore)
                        {
                            bestScore = score;
                            bestName = cand.name;
                            bestHash = cand.hash;
                            bestUnit = cand.unit;
                            bestAnchor = anchor;
                            bestYaw = alignYaw;
                            bestStartFrame = 0;
                            bestPlayFrames = winF;
                        }
                    }
                    finally { if (b) b.Unload(true); }
                }

                if (bestHash == null) throw new InvalidOperationException("No valid official dance clip found");

                // Now perform and render the winning compact dance in the 283 Office!
                var winBundle = LoadUnityFsBundle(bestHash);
                try
                {
                    var winClip = winBundle.LoadAllAssets<AnimationClip>().First();
                    var smileW = LoadPresetWeights(faceCat, "Preset_Smile_00");

                    RenderTexture MakeRT(int w, int h)
                    {
                        var d = new RenderTextureDescriptor(w, h, GraphicsFormat.R8G8B8A8_UNorm, GraphicsFormat.D32_SFloat_S8_UInt)
                        { msaaSamples = 1, useMipMap = false, autoGenerateMips = false, sRGB = false };
                        var rt = new RenderTexture(d);
                        rt.Create();
                        return rt;
                    }
                    rtVid = MakeRT(1280, 720);
                    texVid = new Texture2D(1280, 720, TextureFormat.RGBA32, false, false);
                    rtKey = MakeRT(1920, 1080);
                    texKey = new Texture2D(1920, 1080, TextureFormat.RGBA32, false, false);

                    void RenderAndSave(RenderTexture rt, Texture2D tex, string filePath, bool asPng)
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
                            File.WriteAllBytes(filePath, asPng ? tex.EncodeToPNG() : tex.EncodeToJPG(92));
                        }
                        finally { cam.targetTexture = prevT; RenderTexture.active = prevA; }
                    }

                    int[] danceKeys = { 0, bestPlayFrames / 6, bestPlayFrames * 2 / 6, bestPlayFrames * 3 / 6, bestPlayFrames * 4 / 6, bestPlayFrames * 5 / 6 };
                    var keySet = new HashSet<int>(danceKeys);

                    float worldMinX = float.PositiveInfinity, worldMaxX = float.NegativeInfinity;
                    float worldMinZ = float.PositiveInfinity, worldMaxZ = float.NegativeInfinity;
                    float minViewportU = float.PositiveInfinity, maxViewportU = float.NegativeInfinity;
                    float maxStretchPct = 0f, maxEyeDrift = 0f, minFootY = float.PositiveInfinity;
                    int vidCount = 0;

                    for (int f = 0; f < bestPlayFrames; f++)
                    {
                        bool capVid = (f % 2 == 0);
                        bool capKey = keySet.Contains(f);
                        bool needRender = capVid || capKey;

                        go.transform.SetPositionAndRotation(bestAnchor, Quaternion.Euler(0f, bestYaw, 0f));
                        rig.EvaluateBody(winClip, (bestStartFrame + f) / 60.0);
                        // Keep natural dance head/body animation; sync twist bones, constraints, and enforce eye bone rest
                        rig.ApplyNeckHeadAndSync(0f, 0f, 0f, forceReskin: needRender);
                        rig.ResetIrisUV();

                        // Natural periodic blink (~every 220f) + happy idol performance smile
                        float blink = 0f;
                        int bf = f % 220;
                        if (bf >= 90 && bf < 98) blink = Mathf.Sin((bf - 90f) / 8f * Mathf.PI);
                        rig.ApplyFaceState(smileW, closedMouth: true, eyeClose: blink, 0f, 0f, 0f, 0f, 0f, pumpSteps: needRender ? 4 : 1);

                        Vector3 hp = rig.Hips.position;
                        if (hp.x < worldMinX) worldMinX = hp.x;
                        if (hp.x > worldMaxX) worldMaxX = hp.x;
                        if (hp.z < worldMinZ) worldMinZ = hp.z;
                        if (hp.z > worldMaxZ) worldMaxZ = hp.z;

                        Vector3 vp = cam.WorldToViewportPoint(hp + Vector3.up * 0.45f);
                        if (vp.x < minViewportU) minViewportU = vp.x;
                        if (vp.x > maxViewportU) maxViewportU = vp.x;

                        var g12 = rig.MeasureG12Live();
                        if (g12.maxStretchPct > maxStretchPct) maxStretchPct = g12.maxStretchPct;
                        if (g12.maxEyeBoneDriftDeg > maxEyeDrift) maxEyeDrift = g12.maxEyeBoneDriftDeg;
                        var (lf, rf) = rig.MeasureFeetLive();
                        float ly = Mathf.Min(lf.y, rf.y) - groundY;
                        if (ly < minFootY) minFootY = ly;

                        if (capVid)
                        {
                            RenderAndSave(rtVid, texVid, Path.Combine(framesDir, $"f_{vidCount:D4}.jpg"), asPng: false);
                            vidCount++;
                        }
                        if (capKey)
                        {
                            RenderAndSave(rtKey, texKey, Path.Combine(keysDir, $"key_f{f:D4}.png"), asPng: true);
                        }
                    }

                    bool stayedInAisle = worldMinX >= SafeXMin && worldMaxX <= SafeXMax && worldMinZ >= SafeZMin && worldMaxZ <= SafeZMax;
                    bool stayedInFrame = minViewportU >= 0.05f && maxViewportU <= 0.95f;

                    var report = new JObject
                    {
                        ["selectedClip"] = bestName,
                        ["selectedHash"] = bestHash,
                        ["selectedUnit"] = bestUnit,
                        ["actor"] = "fuyuko (18/718001)",
                        ["camera"] = "living_window_front",
                        ["durationFrames60"] = bestPlayFrames,
                        ["videoFrames30fps"] = vidCount,
                        ["worldHipsBoundsXZ"] = JObject.FromObject(new
                        {
                            minX = Math.Round(worldMinX, 3),
                            maxX = Math.Round(worldMaxX, 3),
                            minZ = Math.Round(worldMinZ, 3),
                            maxZ = Math.Round(worldMaxZ, 3),
                            spanXM = Math.Round(worldMaxX - worldMinX, 3),
                            spanZM = Math.Round(worldMaxZ - worldMinZ, 3),
                        }),
                        ["stayedInOfficeAisle"] = stayedInAisle,
                        ["stayedInCameraFrame"] = stayedInFrame,
                        ["viewportURange"] = new JArray(Math.Round(minViewportU, 3), Math.Round(maxViewportU, 3)),
                        ["G12"] = JObject.FromObject(new
                        {
                            status = (maxStretchPct <= 5f && maxEyeDrift <= 0.01f) ? "PASS" : "BLOCKED",
                            maxSecondaryBoneStretchPct = Math.Round(maxStretchPct, 4),
                            maxEyeBoneRotationDriftDeg = Math.Round(maxEyeDrift, 5),
                        }),
                        ["minLowestFootYRelGroundM"] = Math.Round(minFootY, 4),
                        ["keyFramesCaptured"] = JArray.FromObject(danceKeys),
                        ["allMeasuredCandidates"] = measured,
                    };
                    File.WriteAllText(Path.Combine(danceDir, "office_dance_measure_and_report.json"),
                        report.ToString(Formatting.Indented), new UTF8Encoding(false));
                    Debug.Log($"[Drama Step 3] OFFICE_DANCE_COMPLETE | clip={bestName} ({bestUnit}) | span=({worldMaxX - worldMinX:F2}m x {worldMaxZ - worldMinZ:F2}m) | inAisle={stayedInAisle} | inFrame={stayedInFrame}");
                }
                finally { if (winBundle) winBundle.Unload(true); }
            }
            finally
            {
                if (pdesk) pdesk.gameObject.SetActive(pdeskOrig);
                if (rtVid) { rtVid.Release(); Object.DestroyImmediate(rtVid); }
                if (rtKey) { rtKey.Release(); Object.DestroyImmediate(rtKey); }
                if (texVid) Object.DestroyImmediate(texVid);
                if (texKey) Object.DestroyImmediate(texKey);
                rig?.Dispose();
                if (go) Object.DestroyImmediate(go);
                if (av) Object.DestroyImmediate(av);
            }
        }
    }
}
