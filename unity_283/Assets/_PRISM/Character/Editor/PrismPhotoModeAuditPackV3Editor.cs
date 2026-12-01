using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Playables;

namespace Prism283.Editor
{
    public static class PrismPhotoModeAuditPackV3Editor
    {
        static readonly string OutDirV3 = @"D:\283_World\_review_packs\multi_audit_pack_v3";
        static readonly string RawDirV3 = @"D:\283_World\_review_packs\multi_audit_pack_v3\raw";
        const string TablePath = @"D:\283_World\docs\drama_catalog_v1\photo_mode_official_table.json";
        const string CacheDir = @"D:\SCSPDownloader\SCSPDownloader\.scsp-cache";

        static readonly MethodInfo LateUpdateMethod =
            typeof(PrismExpressionAndMouthDriver).GetMethod("LateUpdate", BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public);

        // =====================================================================
        // Official Photo Mode Table Loader & Expression Mapper
        // =====================================================================
        sealed class PhotoModeTable
        {
            public JObject Root;
            public Dictionary<int, int> CharacterMotionTypes = new Dictionary<int, int>();
            public Dictionary<int, string> PoseNames = new Dictionary<int, string>();
            public Dictionary<int, string> FaceNames = new Dictionary<int, string>();

            public static PhotoModeTable Load()
            {
                var json = File.ReadAllText(TablePath);
                var root = JObject.Parse(json);
                var t = new PhotoModeTable { Root = root };
                foreach (var kv in (JObject)root["characterMotionTypes"])
                    t.CharacterMotionTypes[int.Parse(kv.Key)] = kv.Value.Value<int>();
                foreach (var kv in (JObject)root["poseNames"])
                    t.PoseNames[int.Parse(kv.Key)] = kv.Value.Value<string>();
                foreach (var kv in (JObject)root["faceNames"])
                    t.FaceNames[int.Parse(kv.Key)] = kv.Value.Value<string>();
                return t;
            }

            public int GetMotionType(int charaId)
            {
                if (!CharacterMotionTypes.TryGetValue(charaId, out int mt))
                    throw new KeyNotFoundException($"No MotionType for charaId={charaId} in photo_mode_official_table.json");
                return mt;
            }

            public string GetPoseHash(int charaId, int poseId)
            {
                int mt = GetMotionType(charaId);
                string mtKey = poseId >= 100 ? "00" : mt.ToString("00");
                var poses = (JObject)Root["poses"];
                var mtObj = (JObject)poses[mtKey];
                if (mtObj == null || mtObj[poseId.ToString()] == null)
                    throw new KeyNotFoundException($"Missing pose hash for mt={mtKey}, poseId={poseId}");
                return mtObj[poseId.ToString()].Value<string>();
            }

            public string GetPoseName(int poseId) =>
                PoseNames.TryGetValue(poseId, out var n) ? n : $"Pose_{poseId}";

            public string GetFaceName(int faceId) =>
                FaceNames.TryGetValue(faceId, out var n) ? n : $"Face_{faceId}";

            public void ApplyOfficialFace(PrismExpressionAndMouthDriver drv, int charaId, int faceId)
            {
                if (!drv) return;
                int mt = GetMotionType(charaId);
                string mtKey = mt.ToString("00");
                var fb = (JObject)Root["faceBehaviours"]?[mtKey]?[faceId.ToString()];
                if (fb == null)
                    throw new KeyNotFoundException($"Missing faceBehaviour for mt={mtKey}, faceId={faceId}");

                float F(string key) => fb[key]?.Value<float>() ?? 0f;

                var weights = new Dictionary<string, float>(StringComparer.OrdinalIgnoreCase)
                {
                    { "eyebrow_L_serious", F("eyeBlowSeriousL") },
                    { "eyebrow_R_serious", F("eyeBlowSeriousR") },
                    { "eyebrow_L_sad",     F("eyeBlowSadL") },
                    { "eyebrow_R_sad",     F("eyeBlowSadR") },
                    { "eyebrow_L_unique",  F("eyeBlowUniqueL") },
                    { "eyebrow_R_unique",  F("eyeBlowUniqueR") },
                    { "eyebrow_L_up",      F("eyeBlowUpL") },
                    { "eyebrow_R_up",      F("eyeBlowUpR") },
                    { "eyebrow_L_down",    F("eyeBlowDownL") },
                    { "eyebrow_R_down",    F("eyeBlowDownR") },
                    { "eye_L_close",       F("eyeCloseL") },
                    { "eye_R_close",       F("eyeCloseR") },
                    { "eye_L_smile",       F("eyeSmileL") },
                    { "eye_R_smile",       F("eyeSmileR") },
                    { "A",                 F("mouthA") },
                    { "I",                 F("mouthI") },
                    { "U",                 F("mouthU") },
                    { "E",                 F("mouthE") },
                    { "O",                 F("mouthO") },
                    { "SI",                F("mouthSI") },
                    { "SE",                F("mouthSE") },
                    { "mouth_serious",     F("mouthSerious") },
                    { "mouth_shy",         F("mouthShy") },
                    { "mouth_surp",        F("mouthSurp") },
                    { "mouth_anger",       F("mouthAnger") },
                };

                float mouthOpenSum = F("mouthA") + F("mouthI") + F("mouthU") + F("mouthE") + F("mouthO") + F("mouthSI") + F("mouthSE");
                bool closedMouth = !(mouthOpenSum > 0.01f);

                drv.SetVowels(0f, 0f, 0f, 0f, 0f);
                drv.SetWink(0f, 0f);
                drv.SetExpression(weights, closedMouth);
                PumpDriver(drv, 12);
            }
        }

        // =====================================================================
        // Entry Point: Run V3 Camera Match + 44-Shot Photo Mode Audit Pack
        // =====================================================================
        [MenuItem("PRISM/V3 Run All Photo Mode Audit Pack")]
        public static void RunAllV3()
        {
            CaptureCameraHeightMatchV3();
            BatchCapturePhotoModePackV3();
        }

        [MenuItem("PRISM/V3 Capture Camera Height Match")]
        public static void CaptureCameraHeightMatchV3()
        {
            Directory.CreateDirectory(RawDirV3);
            var table = PhotoModeTable.Load();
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
            UnityEngine.Object.DestroyImmediate(benchDriver.gameObject);

            var bundles = new List<AssetBundle>();
            var graphs = new List<PlayableGraph>();
            var avatars = new List<Avatar>();
            GameObject mano = null;
            try
            {
                Vector3 manoPos = new Vector3(-0.85f, 0f, -0.30f);
                Quaternion manoRot = Quaternion.Euler(0f, 85f, 0f);
                Vector3 target = new Vector3(-0.85f, 0.86f, -0.38f);
                Vector3 camPos = new Vector3(1.48f, 1.78f, 0.18f);

                // Render PoseId=2 ('充满活力') and PoseId=6 ('来，摆个姿势！') for 1:1 comparison with user ref
                foreach (int poseId in new[] { 2, 6 })
                {
                    foreach (var g in graphs) if (g.IsValid()) g.Destroy();
                    graphs.Clear();
                    foreach (var a in avatars) if (a) UnityEngine.Object.DestroyImmediate(a);
                    avatars.Clear();
                    if (mano) UnityEngine.Object.DestroyImmediate(mano);

                    mano = PrismCharacterAssemblerEditor.Assemble(1, 1002, null, null, null);
                    mano.transform.SetPositionAndRotation(manoPos, manoRot);
                    var drv = mano.GetComponent<PrismExpressionAndMouthDriver>();
                    table.ApplyOfficialFace(drv, 1, 1); // FaceId=1 ('试着微笑')
                    ApplyPose(mano, table.GetPoseHash(1, poseId), 0.25f, bundles, graphs, avatars);
                    if (drv) PumpDriver(drv, 6);

                    AimCamera(cam, camPos, target, 40f);
                    if (drv) PumpDriver(drv, 4);

                    string fn = $"00_OURS_CAMERA_MATCH_Pose{poseId}.png";
                    CaptureToDir(cam, 1200, 1200, RawDirV3, fn);
                    if (poseId == 2)
                        File.Copy(Path.Combine(RawDirV3, fn), Path.Combine(RawDirV3, "00_OURS_CAMERA_MATCH.png"), true);
                }
                Debug.Log("[PRISM V3] Camera match Pose2 & Pose6 captured.");
            }
            finally
            {
                foreach (var g in graphs) if (g.IsValid()) g.Destroy();
                foreach (var a in avatars) if (a) UnityEngine.Object.DestroyImmediate(a);
                if (mano) UnityEngine.Object.DestroyImmediate(mano);
                foreach (var b in bundles) if (b) b.Unload(true);
                s_ClipCache.Clear();
            }
        }

        [MenuItem("PRISM/V3 Capture 44-Shot Photo Mode Audit Pack")]
        public static void BatchCapturePhotoModePackV3()
        {
            Directory.CreateDirectory(RawDirV3);
            foreach (var old in Directory.GetFiles(RawDirV3, "*.png"))
            {
                if (!Path.GetFileName(old).StartsWith("00_")) File.Delete(old);
            }

            var table = PhotoModeTable.Load();
            var manifest = new List<object>();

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

            UnityEngine.Object.DestroyImmediate(benchDriver.gameObject);

            var loadedBundles = new List<AssetBundle>();
            var soloGraphs = new List<PlayableGraph>();
            var soloAvatars = new List<Avatar>();
            var spawnedRoster = new List<GameObject>();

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

            void ApplyPhotoMode(GameObject go, int charaId, int poseId, int faceId, float sampleT = 0.25f)
            {
                string hash = table.GetPoseHash(charaId, poseId);
                ApplyPose(go, hash, sampleT, loadedBundles, soloGraphs, soloAvatars);
                var drv = go.GetComponent<PrismExpressionAndMouthDriver>();
                table.ApplyOfficialFace(drv, charaId, faceId);
            }

            void RecordSolo(string shotId, string file, int cid, int setId, int poseId, int faceId, string group, string notes = "")
            {
                manifest.Add(new
                {
                    shotId,
                    file,
                    group,
                    charaId = cid,
                    costumeSetId = setId,
                    motionType = table.GetMotionType(cid),
                    poseId,
                    poseName = table.GetPoseName(poseId),
                    faceId,
                    faceName = table.GetFaceName(faceId),
                    notes
                });
            }

            void ShootSolo(GameObject go, string file, string framing, float yawDeg, float pitchDeg, float fov, float distScale = 1.0f, int w = 1440, int h = 2160)
            {
                var drv = go.GetComponent<PrismExpressionAndMouthDriver>();
                float headY = drv && drv.head ? drv.head.position.y : 1.32f;
                float crownY = headY + 0.25f;
                float soleY = go.transform.position.y;
                float yMin, yMax;
                switch (framing)
                {
                    case "macro": yMin = headY - 0.11f; yMax = crownY + 0.02f; break;
                    case "head":  yMin = headY - 0.28f; yMax = crownY + 0.07f; break;
                    case "upper": yMin = 0.48f;         yMax = crownY + 0.10f; break;
                    case "far":   yMin = soleY - 1.20f; yMax = crownY + 1.10f; break;
                    default:      yMin = soleY - 0.08f; yMax = crownY + 0.14f; break;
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
                try { CaptureToDir(cam, w, h, RawDirV3, file); }
                finally { go.transform.rotation = savedRot; SyncConstraintsAndSkin(go); }
            }

            // Office lighting setup
            var office = GameObject.Find("dioramabackground_0001_0101");
            Transform FindOfficeNode(string name) => office ? office.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name.Equals(name, StringComparison.OrdinalIgnoreCase)) : null;
            var skyDay    = FindOfficeNode("Sky_ScatteredClouds_Group");
            var winDay    = FindOfficeNode("Window_ScatteredClouds");
            var skyDusk   = FindOfficeNode("Sky_Dusk_Group");
            var winDusk   = FindOfficeNode("Window_Dusk_Group");
            var skyNight  = FindOfficeNode("Sky_NightFine_Group");
            var winNight  = FindOfficeNode("Window_NightFine");
            var winSummer = FindOfficeNode("Window_Summer_Group");
            var pdeskNode = FindOfficeNode("Office_pdesk");
            bool pdeskWasActive = pdeskNode && pdeskNode.gameObject.activeSelf;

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
                // GROUP A (C01..C16): 8 Diverse Idols — 100% Official Photo Mode Pose & Face
                // =========================================================================
                var groupA = new (string fullId, string headId, string nameTag, int cid, int setId, int poseId, int faceId, float headYaw, float headPitch)[]
                {
                    ("C01", "C09", "Mano_BOWG",     1,  1002,   2, 1,  16f, 12f),
                    ("C02", "C10", "Meguru_RMPG",   3,  3001,   4, 8, -18f, 12f),
                    ("C03", "C11", "Sakuya_NBBR",   6,  6001,   1, 0,  14f, 12f),
                    ("C04", "C12", "Yuika_Glasses", 7,  707001, 6, 1, -16f, 12f),
                    ("C05", "C13", "Kaho_PTBT",     9,  9001,   2, 8,  12f, 12f),
                    ("C06", "C14", "Rinze_School", 12,  712002, 0, 1, -14f, 12f),
                    ("C07", "C15", "Toru_Jersey",  20,  20032,  5, 0,  20f, 12f),
                    ("C08", "C16", "Koito_Beret",  22,  22004,  3, 1, -14f, 12f),
                };

                foreach (var g in groupA)
                {
                    ClearCharacters();
                    var go = SpawnIdol(g.cid, g.setId, anchorPos, anchorRot);
                    ApplyPhotoMode(go, g.cid, g.poseId, g.faceId, 0.25f);

                    string fullFile = $"{g.fullId}_{g.nameTag}_full.png";
                    string headFile = $"{g.headId}_{g.nameTag}_head.png";
                    ShootSolo(go, fullFile, "full", 10f, 19f, 38f);
                    ShootSolo(go, headFile, "head", g.headYaw, g.headPitch, 32f);

                    RecordSolo(g.fullId, fullFile, g.cid, g.setId, g.poseId, g.faceId, "Group A Full");
                    RecordSolo(g.headId, headFile, g.cid, g.setId, g.poseId, g.faceId, "Group A Head/AngelRing");
                }

                // =========================================================================
                // GROUP B (C17..C24): 4 Idols Front/Back — Seasonal & Heart Poses
                // =========================================================================
                ClearCharacters();
                var hana = SpawnIdol(27, 27001, anchorPos, anchorRot);
                ApplyPhotoMode(hana, 27, 7, 1, 0.25f);
                ShootSolo(hana, "C17_Hana_Heart_front.png", "full", 15f, 18f, 38f);
                ShootSolo(hana, "C18_Hana_Heart_backR.png", "upper", 145f, 18f, 38f);
                RecordSolo("C17", "C17_Hana_Heart_front.png", 27, 27001, 7, 1, "Group B");
                RecordSolo("C18", "C18_Hana_Heart_backR.png", 27, 27001, 7, 1, "Group B");

                ClearCharacters();
                var luca = SpawnIdol(26, 26001, anchorPos, anchorRot);
                ApplyPhotoMode(luca, 26, 1, 3, 0.25f);
                ShootSolo(luca, "C19_Luca_Model_front34.png", "full", -28f, 18f, 38f);
                ShootSolo(luca, "C20_Luca_Model_back180.png", "upper", 180f, 16f, 38f);
                RecordSolo("C19", "C19_Luca_Model_front34.png", 26, 26001, 1, 3, "Group B");
                RecordSolo("C20", "C20_Luca_Model_back180.png", 26, 26001, 1, 3, "Group B");

                ClearCharacters();
                var manoSwim = SpawnIdol(1, 1015, anchorPos, anchorRot);
                ApplyPhotoMode(manoSwim, 1, 100, 1, 0.25f);
                ShootSolo(manoSwim, "C21_Mano_Swimsuit_SummerA_front.png", "full", 12f, 19f, 38f);
                ShootSolo(manoSwim, "C22_Mano_Swimsuit_SummerA_sideL.png", "upper", -70f, 14f, 36f);
                RecordSolo("C21", "C21_Mano_Swimsuit_SummerA_front.png", 1, 1015, 100, 1, "Group B");
                RecordSolo("C22", "C22_Mano_Swimsuit_SummerA_sideL.png", 1, 1015, 100, 1, "Group B");

                ClearCharacters();
                var fuyukoCas = SpawnIdol(18, 718001, anchorPos, anchorRot);
                ApplyPhotoMode(fuyukoCas, 18, 3, 1, 0.25f);
                ShootSolo(fuyukoCas, "C23_Fuyuko_CasualPL01_front.png", "full", 10f, 19f, 38f);
                ShootSolo(fuyukoCas, "C24_Fuyuko_CasualPL01_back.png",  "upper", 160f, 16f, 36f);
                RecordSolo("C23", "C23_Fuyuko_CasualPL01_front.png", 18, 718001, 3, 1, "Group B");
                RecordSolo("C24", "C24_Fuyuko_CasualPL01_back.png",  18, 718001, 3, 1, "Group B");

                // =========================================================================
                // GROUP C (C25..C30): 6 Distinct Official Photo Mode Expressions (NO hand edits!)
                // =========================================================================
                void ShootGroupC(string shotId, int cid, int setId, int poseId, int faceId, string file, float yaw, float pitch)
                {
                    ClearCharacters();
                    var go = SpawnIdol(cid, setId, anchorPos, anchorRot);
                    ApplyPhotoMode(go, cid, poseId, faceId, 0.25f);
                    ShootSolo(go, file, "head", yaw, pitch, 30f);
                    RecordSolo(shotId, file, cid, setId, poseId, faceId, "Group C Expressions");
                }

                ShootGroupC("C25", 27, 27001,  7, 6, "C25_Expr_Hana_Wink.png",        -10f, 12f);
                ShootGroupC("C26",  9,  9001,  2, 2, "C26_Expr_Kaho_Laugh.png",         8f, 12f);
                ShootGroupC("C27",  6,  6001,  1, 3, "C27_Expr_Sakuya_Serious.png",    12f, 12f);
                ShootGroupC("C28", 22, 22004,  3, 7, "C28_Expr_Koito_Surprise.png",   -10f, 10f);
                ShootGroupC("C29", 18, 718001, 0, 4, "C29_Expr_Fuyuko_Sad.png",        6f, 12f);
                ShootGroupC("C30", 20, 20032,  5, 5, "C30_Expr_Toru_Smug.png",         0f, 14f);

                // =========================================================================
                // GROUP D (C31..C34): Angle & Distance Matrix
                // =========================================================================
                ClearCharacters();
                var sak = SpawnIdol(6, 6001, anchorPos, anchorRot);
                ApplyPhotoMode(sak, 6, 1, 0, 0.25f);
                ShootSolo(sak, "C31_Angle_Sakuya_LowUp18.png", "full", 24f, -18f, 40f);
                RecordSolo("C31", "C31_Angle_Sakuya_LowUp18.png", 6, 6001, 1, 0, "Group D Angles");

                ClearCharacters();
                var rin = SpawnIdol(12, 712002, anchorPos, anchorRot);
                ApplyPhotoMode(rin, 12, 0, 9, 0.25f);
                ShootSolo(rin, "C32_Angle_Rinze_CrownHigh38.png", "head", 0f, 38f, 32f);
                RecordSolo("C32", "C32_Angle_Rinze_CrownHigh38.png", 12, 712002, 0, 9, "Group D Angles");

                ClearCharacters();
                var hanaM = SpawnIdol(27, 27001, anchorPos, anchorRot);
                ApplyPhotoMode(hanaM, 27, 0, 8, 0.25f);
                ShootSolo(hanaM, "C33_Dist_Hana_EyeBrowMacro.png", "macro", 8f, 6f, 26f);
                RecordSolo("C33", "C33_Dist_Hana_EyeBrowMacro.png", 27, 27001, 0, 8, "Group D Angles");

                ClearCharacters();
                var manoFar = SpawnIdol(1, 1002, anchorPos, anchorRot);
                ApplyPhotoMode(manoFar, 1, 2, 1, 0.25f);
                ShootSolo(manoFar, "C34_Dist_Mano_FarRoomWide.png", "far", 0f, 16f, 48f);
                RecordSolo("C34", "C34_Dist_Mano_FarRoomWide.png", 1, 1002, 2, 1, "Group D Angles");

                // =========================================================================
                // GROUP E (C35..C40): Time-of-Day Matrix
                // =========================================================================
                void ShootWindowBackdrop(GameObject go, string file, float yMin, float yMax, float fov, Vector3 camOffset)
                {
                    var drv = go.GetComponent<PrismExpressionAndMouthDriver>();
                    Vector3 pos = go.transform.position;
                    float targetY = 0.5f * (yMin + yMax);
                    float dist = (0.5f * (yMax - yMin)) / Mathf.Tan(fov * 0.5f * Mathf.Deg2Rad);
                    Vector3 target = new Vector3(pos.x, targetY, pos.z);
                    Vector3 camPos = pos + camOffset.normalized * dist + Vector3.up * (targetY + 0.35f);
                    AimCamera(cam, camPos, target, fov);
                    if (drv) PumpDriver(drv, 4);
                    CaptureToDir(cam, 1440, 2160, RawDirV3, file);
                }

                ClearCharacters();
                if (pdeskNode) pdeskNode.gameObject.SetActive(false);
                Vector3 winIdolPos = new Vector3(0.55f, 0f, -0.10f);
                Quaternion winIdolRot = Quaternion.Euler(0f, 10f, 0f);
                var fuyTime = SpawnIdol(18, 718001, winIdolPos, winIdolRot);
                ApplyPhotoMode(fuyTime, 18, 6, 1, 0.25f);

                SetOfficeTime("Day");
                ShootWindowBackdrop(fuyTime, "C35_Time_Day_FuyukoCasual.png", -0.06f, 1.72f, 40f, new Vector3(0.18f, 0.22f, 2.35f));
                RecordSolo("C35", "C35_Time_Day_FuyukoCasual.png", 18, 718001, 6, 1, "Group E TimeOfDay", "Day");

                SetOfficeTime("Evening");
                ShootWindowBackdrop(fuyTime, "C36_Time_Evening_FuyukoCasual.png", -0.06f, 1.72f, 40f, new Vector3(0.18f, 0.22f, 2.35f));
                RecordSolo("C36", "C36_Time_Evening_FuyukoCasual.png", 18, 718001, 6, 1, "Group E TimeOfDay", "Evening");

                SetOfficeTime("NightLightsOn");
                ShootWindowBackdrop(fuyTime, "C37_Time_NightLightsOn_FuyukoCasual.png", -0.06f, 1.72f, 40f, new Vector3(0.18f, 0.22f, 2.35f));
                RecordSolo("C37", "C37_Time_NightLightsOn_FuyukoCasual.png", 18, 718001, 6, 1, "Group E TimeOfDay", "NightLightsOn");

                SetOfficeTime("NightDim");
                ShootWindowBackdrop(fuyTime, "C38_Time_NightDim_FuyukoCasual.png", -0.06f, 1.72f, 40f, new Vector3(0.18f, 0.22f, 2.35f));
                RecordSolo("C38", "C38_Time_NightDim_FuyukoCasual.png", 18, 718001, 6, 1, "Group E TimeOfDay", "NightDim");

                ClearCharacters();
                var toruTime = SpawnIdol(20, 20032, winIdolPos, Quaternion.Euler(0f, -20f, 0f));
                ApplyPhotoMode(toruTime, 20, 5, 0, 0.25f);
                SetOfficeTime("Evening");
                ShootWindowBackdrop(toruTime, "C39_Time_Evening_ToruSilverHair.png", 1.04f, 1.62f, 34f, new Vector3(-0.22f, 0.14f, 1.15f));
                RecordSolo("C39", "C39_Time_Evening_ToruSilverHair.png", 20, 20032, 5, 0, "Group E TimeOfDay", "Evening");

                ClearCharacters();
                var sakTime = SpawnIdol(6, 6001, winIdolPos, Quaternion.Euler(0f, 14f, 0f));
                ApplyPhotoMode(sakTime, 6, 1, 5, 0.25f);
                SetOfficeTime("NightLightsOn");
                ShootWindowBackdrop(sakTime, "C40_Time_NightOn_SakuyaMetallic.png", 0.48f, 1.74f, 38f, new Vector3(0.24f, 0.18f, 1.75f));
                RecordSolo("C40", "C40_Time_NightOn_SakuyaMetallic.png", 6, 6001, 1, 5, "Group E TimeOfDay", "NightLightsOn");

                // =========================================================================
                // GROUP F (C41..C44): Multi-Idol Same-Frame
                // =========================================================================
                SetOfficeTime("Day");
                ClearCharacters();
                var d1 = SpawnIdol(3, 3001, new Vector3(0.22f, 0f, 0.05f), Quaternion.Euler(0,  8f, 0));
                var d2 = SpawnIdol(1, 1002, new Vector3(0.78f, 0f, 0.05f), Quaternion.Euler(0, -8f, 0));
                ApplyPhotoMode(d1, 3, 4, 2, 0.25f);
                ApplyPhotoMode(d2, 1, 7, 8, 0.25f);
                AimCamera(cam, new Vector3(0.50f, 1.76f, 2.50f), new Vector3(0.50f, 0.86f, 0.05f), 40f);
                foreach (var go in spawnedRoster) { var drv = go.GetComponent<PrismExpressionAndMouthDriver>(); if (drv) PumpDriver(drv, 4); }
                CaptureToDir(cam, 1440, 2160, RawDirV3, "C41_Group_Duo_Meguru_Mano_Day.png");
                manifest.Add(new
                {
                    shotId = "C41",
                    file = "C41_Group_Duo_Meguru_Mano_Day.png",
                    group = "Group F Multi-Idol",
                    idols = new[]
                    {
                        new { charaId = 3, costumeSetId = 3001, motionType = table.GetMotionType(3), poseId = 4, poseName = table.GetPoseName(4), faceId = 2, faceName = table.GetFaceName(2) },
                        new { charaId = 1, costumeSetId = 1002, motionType = table.GetMotionType(1), poseId = 7, poseName = table.GetPoseName(7), faceId = 8, faceName = table.GetFaceName(8) },
                    }
                });

                ClearCharacters();
                var t1 = SpawnIdol(6, 6001, new Vector3(-0.15f, 0f,  0.10f), Quaternion.Euler(0,  12f, 0));
                var t2 = SpawnIdol(1, 1002, new Vector3( 0.45f, 0f, -0.05f), Quaternion.identity);
                var t3 = SpawnIdol(9, 9001, new Vector3( 1.05f, 0f,  0.10f), Quaternion.Euler(0, -12f, 0));
                ApplyPhotoMode(t1, 6, 1, 1, 0.25f);
                ApplyPhotoMode(t2, 1, 2, 8, 0.25f);
                ApplyPhotoMode(t3, 9, 6, 2, 0.25f);
                AimCamera(cam, new Vector3(0.45f, 1.76f, 2.55f), new Vector3(0.45f, 0.86f, 0.05f), 42f);
                foreach (var go in spawnedRoster) { var drv = go.GetComponent<PrismExpressionAndMouthDriver>(); if (drv) PumpDriver(drv, 4); }
                CaptureToDir(cam, 1920, 1280, RawDirV3, "C42_Group_Trio_Sakuya_Mano_Kaho_Day.png");
                manifest.Add(new
                {
                    shotId = "C42",
                    file = "C42_Group_Trio_Sakuya_Mano_Kaho_Day.png",
                    group = "Group F Multi-Idol",
                    idols = new[]
                    {
                        new { charaId = 6, costumeSetId = 6001, motionType = table.GetMotionType(6), poseId = 1, poseName = table.GetPoseName(1), faceId = 1, faceName = table.GetFaceName(1) },
                        new { charaId = 1, costumeSetId = 1002, motionType = table.GetMotionType(1), poseId = 2, poseName = table.GetPoseName(2), faceId = 8, faceName = table.GetFaceName(8) },
                        new { charaId = 9, costumeSetId = 9001, motionType = table.GetMotionType(9), poseId = 6, poseName = table.GetPoseName(6), faceId = 2, faceName = table.GetFaceName(2) },
                    }
                });

                ClearCharacters();
                var g1 = SpawnIdol(27, 27001,  new Vector3(-0.74f, 0f, -0.04f), Quaternion.Euler(0,  10f, 0)); // Hana
                var g2 = SpawnIdol(20, 20032,  new Vector3(-0.22f, 0f,  0.00f), Quaternion.Euler(0,   5f, 0)); // Toru
                var g3 = SpawnIdol(18, 718001, new Vector3( 0.32f, 0f,  0.02f), Quaternion.identity);          // Fuyuko
                var g4 = SpawnIdol( 3,  3001,  new Vector3( 0.86f, 0f,  0.00f), Quaternion.Euler(0,  -5f, 0)); // Meguru
                var g5 = SpawnIdol(12, 712002, new Vector3( 1.38f, 0f, -0.04f), Quaternion.Euler(0, -10f, 0)); // Rinze
                ApplyPhotoMode(g1, 27, 7, 6, 0.25f);
                ApplyPhotoMode(g2, 20, 5, 0, 0.25f);
                ApplyPhotoMode(g3, 18, 3, 1, 0.25f);
                ApplyPhotoMode(g4,  3, 4, 2, 0.25f);
                ApplyPhotoMode(g5, 12, 0, 1, 0.25f);

                var fiveIdolMeta = new[]
                {
                    new { charaId = 27, costumeSetId = 27001,  motionType = table.GetMotionType(27), poseId = 7, poseName = table.GetPoseName(7), faceId = 6, faceName = table.GetFaceName(6) },
                    new { charaId = 20, costumeSetId = 20032,  motionType = table.GetMotionType(20), poseId = 5, poseName = table.GetPoseName(5), faceId = 0, faceName = table.GetFaceName(0) },
                    new { charaId = 18, costumeSetId = 718001, motionType = table.GetMotionType(18), poseId = 3, poseName = table.GetPoseName(3), faceId = 1, faceName = table.GetFaceName(1) },
                    new { charaId =  3, costumeSetId = 3001,   motionType = table.GetMotionType(3),  poseId = 4, poseName = table.GetPoseName(4), faceId = 2, faceName = table.GetFaceName(2) },
                    new { charaId = 12, costumeSetId = 712002, motionType = table.GetMotionType(12), poseId = 0, poseName = table.GetPoseName(0), faceId = 1, faceName = table.GetFaceName(1) },
                };

                SetOfficeTime("Day");
                AimCamera(cam, new Vector3(0.32f, 1.78f, 3.30f), new Vector3(0.32f, 0.86f, 0.00f), 38f);
                foreach (var go in spawnedRoster) { var drv = go.GetComponent<PrismExpressionAndMouthDriver>(); if (drv) PumpDriver(drv, 4); }
                CaptureToDir(cam, 2160, 1440, RawDirV3, "C43_Group_5Idols_OfficeDay.png");
                manifest.Add(new { shotId = "C43", file = "C43_Group_5Idols_OfficeDay.png", group = "Group F Multi-Idol", time = "Day", idols = fiveIdolMeta });

                SetOfficeTime("Evening");
                AimCamera(cam, new Vector3(0.32f, 1.78f, 3.15f), new Vector3(0.32f, 0.88f, 0.00f), 38f);
                foreach (var go in spawnedRoster) { var drv = go.GetComponent<PrismExpressionAndMouthDriver>(); if (drv) PumpDriver(drv, 4); }
                CaptureToDir(cam, 2160, 1440, RawDirV3, "C44_Group_5Idols_OfficeEvening.png");
                manifest.Add(new { shotId = "C44", file = "C44_Group_5Idols_OfficeEvening.png", group = "Group F Multi-Idol", time = "Evening", idols = fiveIdolMeta });

                Directory.CreateDirectory(OutDirV3);
                File.WriteAllText(
                    Path.Combine(OutDirV3, "v3_shot_manifest.json"),
                    JsonConvert.SerializeObject(manifest, Formatting.Indented),
                    new System.Text.UTF8Encoding(false));

                Debug.Log("[PRISM V3] 44-shot Photo Mode audit pack + manifest complete -> " + OutDirV3);
            }
            finally
            {
                if (pdeskNode) pdeskNode.gameObject.SetActive(pdeskWasActive);
                SetOfficeTime("Day");
                ClearCharacters();
                foreach (var b in loadedBundles) if (b) b.Unload(true);
                s_ClipCache.Clear();
                UnityEngine.Object.DestroyImmediate(eveningLivingTex);
                UnityEngine.Object.DestroyImmediate(eveningKitchenTex);
            }
        }

        // =====================================================================
        // Shared Helpers (Standalone, MSAA 4x, FootIK=true, EYE_L/R untouched)
        // =====================================================================
        static readonly Dictionary<string, AnimationClip> s_ClipCache = new Dictionary<string, AnimationClip>();

        static void ApplyPose(GameObject go, string animHash, float sampleTime, List<AssetBundle> loadedBundles, List<PlayableGraph> graphs, List<Avatar> avatars)
        {
            var dressRoot = go.transform.childCount > 0 ? go.transform.GetChild(0).gameObject : go;
            var animator = dressRoot.GetComponent<Animator>() ?? dressRoot.AddComponent<Animator>();
            var avatar = BuildPrismHumanoidAvatar(dressRoot);
            animator.avatar = avatar;
            animator.applyRootMotion = false;
            avatars.Add(avatar);

            if (!s_ClipCache.TryGetValue(animHash, out var clip) || !clip)
            {
                string bp = Path.Combine(CacheDir, animHash);
                byte[] hdr = new byte[64];
                using (var fs = File.OpenRead(bp)) fs.Read(hdr, 0, hdr.Length);
                int off = System.Text.Encoding.ASCII.GetString(hdr).IndexOf("UnityFS\0", StringComparison.Ordinal);
                if (off < 0) throw new InvalidDataException("Missing UnityFS header: " + bp);
                var b = AssetBundle.LoadFromFile(bp, 0u, (ulong)off);
                if (!b) throw new IOException("Failed to load bundle: " + bp);
                loadedBundles.Add(b);
                clip = b.LoadAllAssets<AnimationClip>().First();
                s_ClipCache[animHash] = clip;
            }

            var g = PlayableGraph.Create("PRISM_V3_" + go.name);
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

        static void CaptureToDir(Camera cam, int width, int height, string dir, string fileName)
        {
            var desc = new RenderTextureDescriptor(width, height, GraphicsFormat.R8G8B8A8_UNorm, GraphicsFormat.D32_SFloat_S8_UInt)
            {
                msaaSamples = 4,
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
    }
}
