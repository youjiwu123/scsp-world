using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Playables;

namespace Prism283.Editor
{
    public static class PrismOfficialAuditPackV2Editor
    {
        static readonly string OutDirV2 = @"D:\283_World\_review_packs\multi_audit_pack_v2";
        static readonly string RawDirV2 = @"D:\283_World\_review_packs\multi_audit_pack_v2\raw";
        const string CacheDir = @"D:\SCSPDownloader\SCSPDownloader\.scsp-cache";

        static readonly MethodInfo LateUpdateMethod =
            typeof(PrismExpressionAndMouthDriver).GetMethod("LateUpdate", BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public);

        // =====================================================================
        // Official SCSP Facial Presets (verbatim from face_and_rig_v1.catalog.json)
        // =====================================================================
        static Dictionary<string, float> GetOfficialPreset(string presetName)
        {
            switch (presetName)
            {
                case "Preset_Reset_00":
                    return new Dictionary<string, float>
                    {
                        { "eye_L_close", 0.0f }, { "eye_R_close", 0.0f },
                        { "eyebrow_L_unique", 0.0f }, { "eyebrow_R_unique", 0.0f }
                    };
                case "Preset_Smile_00":
                    return new Dictionary<string, float>
                    {
                        { "eye_L_smile", 1.0f }, { "eye_R_smile", 1.0f }
                    };
                case "Preset_LittleSmile_25":
                    return new Dictionary<string, float>
                    {
                        { "eye_L_smile", 0.3f }, { "eye_R_smile", 0.3f },
                        { "eyebrow_L_up", 0.2f }, { "eyebrow_R_up", 0.2f }
                    };
                case "Preset_Serious_00":
                    return new Dictionary<string, float>
                    {
                        { "eyebrow_L_serious", 1.0f }, { "eyebrow_R_serious", 1.0f }
                    };
                case "Preset_Sad_00":
                    return new Dictionary<string, float>
                    {
                        { "eyebrow_L_sad", 1.0f }, { "eyebrow_R_sad", 1.0f }
                    };
                case "Preset_Surprise_00":
                    return new Dictionary<string, float>
                    {
                        { "eyebrow_L_unique", 1.0f }, { "eyebrow_R_unique", 1.0f }
                    };
                case "Preset_OnlyLipLaugh_00":
                    return new Dictionary<string, float>();
                case "Preset_Up_00":
                    return new Dictionary<string, float>
                    {
                        { "eyebrow_L_up", 1.0f }, { "eyebrow_R_up", 1.0f }
                    };
                default:
                    throw new ArgumentException("Unknown official preset: " + presetName);
            }
        }

        // =====================================================================
        // Step 1: Camera Height & Pitch Match against User Reference Screenshot
        // =====================================================================
        [MenuItem("PRISM/V2 Capture Camera Height Match")]
        public static void CaptureCameraHeightMatch()
        {
            Directory.CreateDirectory(RawDirV2);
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
                // Mano at NW rug corner (-0.85, 0, -0.30) facing +X (+85 deg)
                Vector3 manoPos = new Vector3(-0.85f, 0f, -0.30f);
                Quaternion manoRot = Quaternion.Euler(0f, 85f, 0f);
                mano = PrismCharacterAssemblerEditor.Assemble(1, 1002, null, null, null);
                mano.transform.SetPositionAndRotation(manoPos, manoRot);
                var drv = mano.GetComponent<PrismExpressionAndMouthDriver>();
                if (drv)
                {
                    drv.SetExpression(GetOfficialPreset("Preset_Smile_00"), false);
                    PumpDriver(drv, 12);
                }

                // Apply Mano's own official clip: motion01_happy_loop
                ApplyPose(mano, "S66ZWNEXGVAQTYX5B37A2ONUX4", 0.35f, bundles, graphs, avatars);
                if (drv) PumpDriver(drv, 6);

                // Producer eye height ~ 1.78m, ~20 deg downward pitch, fovY = 40 deg
                // Looking from +X/+Z toward -X/-Z (Office_Kitchen behind Mano, fridge left -Z, corkboard right +Z)
                Vector3 target = new Vector3(-0.85f, 0.86f, -0.38f);
                Vector3 camPos = new Vector3(1.48f, 1.78f, 0.18f);
                AimCamera(cam, camPos, target, 40f);
                if (drv) PumpDriver(drv, 4);

                CaptureToDir(cam, 1200, 1200, RawDirV2, "00_OURS_CAMERA_MATCH.png");
                Debug.Log($"[PRISM V2] Camera match captured at camPos={camPos}, target={target}, fov=40");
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

        public static void RunAllV2()
        {
            CaptureCameraHeightMatch();
            BatchCaptureMultiVarietyPackV2();
        }

        public static void CaptureGroupBOnlyV2()
        {
            Directory.CreateDirectory(RawDirV2);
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
                try { CaptureToDir(cam, w, h, RawDirV2, file); }
                finally { go.transform.rotation = savedRot; SyncConstraintsAndSkin(go); }
            }

            try
            {
                ClearCharacters();
                var hana = SpawnIdol(27, 27001, anchorPos, anchorRot);
                ApplyPose(hana, "CLSMGSDL2AQ2WKBSRNCOYA6ZFY", 0.35f, loadedBundles, soloGraphs, soloAvatars); // motion27_special_loop (Hana own!)
                ShootSolo(hana, "C17_Hana_PinkDance_front.png", "full", 15f, 18f, 38f);
                ShootSolo(hana, "C18_Hana_PinkDance_backR.png", "upper", 145f, 18f, 38f);

                ClearCharacters();
                var luca = SpawnIdol(26, 26001, anchorPos, anchorRot);
                ApplyPose(luca, "32ATODYU4GN6KPD43ZTMFK6ROA", 0.35f, loadedBundles, soloGraphs, soloAvatars); // motion26_song_action (Luca own!)
                ShootSolo(luca, "C19_Luca_RockDance_front34.png", "full", -28f, 18f, 38f);
                ShootSolo(luca, "C20_Luca_RockDance_back180.png", "upper", 180f, 16f, 38f);
            }
            finally
            {
                ClearCharacters();
                foreach (var b in loadedBundles) if (b) b.Unload(true);
                s_ClipCache.Clear();
            }
        }

        // =====================================================================
        // Step 2: Full 44-Shot V2 Multi-Variety Audit Pack
        // =====================================================================
        [MenuItem("PRISM/V2 Capture 44-Shot Multi-Variety Audit Pack")]
        public static void BatchCaptureMultiVarietyPackV2()
        {
            Directory.CreateDirectory(RawDirV2);
            foreach (var old in Directory.GetFiles(RawDirV2, "*.png"))
            {
                if (!Path.GetFileName(old).StartsWith("00_")) File.Delete(old);
            }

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

            // Frame a single idol using natural Producer eye-height / downward pitch (~18-20 deg for full body)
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
                try { CaptureToDir(cam, w, h, RawDirV2, file); }
                finally { go.transform.rotation = savedRot; SyncConstraintsAndSkin(go); }
            }

            // Office lighting setup (copied cleanly from PrismGateC1VerifierEditor)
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
                // GROUP A (C01..C16): 8 Diverse Idols — 100% character-authentic motion{cid}_*
                // Natural Producer eye-height pitch (~19 deg for full body, ~12 deg for head)
                // =========================================================================
                var groupA = new (string fileBase, int cid, int setId, string animHash, float t, float headYaw, float headPitch)[]
                {
                    ("C01_Mano_BOWG",     1,  1002,   "S66ZWNEXGVAQTYX5B37A2ONUX4", 0.35f,  16f, 12f), // motion01_happy_loop
                    ("C02_Meguru_RMPG",   3,  3001,   "P7A7WW64RSSMHENUB7EP25E6T4", 0.25f, -18f, 12f), // motion03_happy_loop
                    ("C03_Sakuya_NBBR",   6,  6001,   "MHIYCPUEIFYDLYKVEOOJMQWCFM", 0.0f,   14f, 12f), // motion06_wait_a_lp
                    ("C04_Yuika_Glasses", 7,  707001, "UMJD62VKD3MVW5ZJ2HEFHRI5NI", 0.25f, -16f, 12f), // motion07_happy_loop
                    ("C05_Kaho_PTBT",     9,  9001,   "ABDVEXORLFRWYEMKRMN6HRP7QQ", 0.25f,  12f, 12f), // motion09_happy_loop
                    ("C06_Rinze_School", 12,  712002, "LGD2QG5AAM2MD562M7FTD3UJMY", 0.0f,  -14f, 12f), // motion12_wait_a_lp
                    ("C07_Toru_Jersey",  20,  20032,  "IHQYRJ4TU3MHUEZBRD5BHRRCGQ", 0.0f,   20f, 12f), // motion20_wait_a_lp
                    ("C08_Koito_Beret",  22,  22004,  "OVO2635DBPFS4AGKKO2ZUW4QSY", 0.0f,  -14f, 12f), // motion22_wait_a_lp
                };

                foreach (var g in groupA)
                {
                    ClearCharacters();
                    var go = SpawnIdol(g.cid, g.setId, anchorPos, anchorRot);
                    ApplyPose(go, g.animHash, g.t, loadedBundles, soloGraphs, soloAvatars);
                    ShootSolo(go, $"{g.fileBase}_full.png", "full", 10f, 19f, 38f);
                    ShootSolo(go, $"{g.fileBase}_head.png", "head", g.headYaw, g.headPitch, 32f);
                }

                // =========================================================================
                // GROUP B (C17..C24): Own Special/Song + Swimsuit (Mano own!) + Fuyuko Casual (own!)
                // =========================================================================
                ClearCharacters();
                var hana = SpawnIdol(27, 27001, anchorPos, anchorRot);
                ApplyPose(hana, "CLSMGSDL2AQ2WKBSRNCOYA6ZFY", 0.35f, loadedBundles, soloGraphs, soloAvatars); // motion27_special_loop (Hana own!)
                ShootSolo(hana, "C17_Hana_PinkDance_front.png", "full", 15f, 18f, 38f);
                ShootSolo(hana, "C18_Hana_PinkDance_backR.png", "upper", 145f, 18f, 38f);

                ClearCharacters();
                var luca = SpawnIdol(26, 26001, anchorPos, anchorRot);
                ApplyPose(luca, "32ATODYU4GN6KPD43ZTMFK6ROA", 0.35f, loadedBundles, soloGraphs, soloAvatars); // motion26_song_action (Luca own!)
                ShootSolo(luca, "C19_Luca_RockDance_front34.png", "full", -28f, 18f, 38f);
                ShootSolo(luca, "C20_Luca_RockDance_back180.png", "upper", 180f, 16f, 38f);

                ClearCharacters();
                var manoSwim = SpawnIdol(1, 1015, anchorPos, anchorRot);
                ApplyPose(manoSwim, "GLZILIBSUJTWQTYG6NGYFITMOA", 0.3f, loadedBundles, soloGraphs, soloAvatars); // motion01_shy_loop (Mano own!)
                ShootSolo(manoSwim, "C21_Mano_Swimsuit_front.png", "full", 12f, 19f, 38f);
                ShootSolo(manoSwim, "C22_Mano_Swimsuit_sideL.png", "upper", -70f, 14f, 36f);

                ClearCharacters();
                var fuyukoCas = SpawnIdol(18, 718001, anchorPos, anchorRot);
                ApplyPose(fuyukoCas, "AQLRB7RAAZKSWYWRSUGFN3BXNQ", 0.0f, loadedBundles, soloGraphs, soloAvatars); // motion18_wait_a_lp (Fuyuko own!)
                ShootSolo(fuyukoCas, "C23_Fuyuko_CasualPL01_front.png", "full", 10f, 19f, 38f);
                ShootSolo(fuyukoCas, "C24_Fuyuko_CasualPL01_back.png",  "upper", 160f, 16f, 36f);

                // =========================================================================
                // GROUP C (C25..C30): Official SCSP Presets + Matching Character-Own Motion
                // =========================================================================
                void ShootOfficialExpr(int cid, int setId, string animHash, float sampleT, string file, string presetName, bool closed, float a, float iV, float u, float e, float o, float lWink, float rWink, float yaw = 0f, float pitch = 12f)
                {
                    ClearCharacters();
                    var go = SpawnIdol(cid, setId, anchorPos, anchorRot);
                    ApplyPose(go, animHash, sampleT, loadedBundles, soloGraphs, soloAvatars);
                    var drv = go.GetComponent<PrismExpressionAndMouthDriver>();
                    drv.SetExpression(GetOfficialPreset(presetName), closed);
                    drv.SetVowels(a, iV, u, e, o);
                    drv.SetWink(lWink, rWink);
                    PumpDriver(drv, 30);
                    ShootSolo(go, file, "head", yaw, pitch, 30f);
                }

                // C25: Hana (27) Preset_Smile_00 + motion27_happy2_loop + wink
                ShootOfficialExpr(27, 27001, "PM7J7WGLDMV2OIZYOY3GYSQKYE", 0.25f, "C25_Expr_Hana_PresetSmile_Wink.png",
                    "Preset_Smile_00", false, 0.55f, 0, 0, 0, 0, 1.0f, 0f, -10f, 12f);
                // C26: Kaho (9) Preset_OnlyLipLaugh_00 + motion09_happy_loop + vowel A
                ShootOfficialExpr(9, 9001, "ABDVEXORLFRWYEMKRMN6HRP7QQ", 0.25f, "C26_Expr_Kaho_PresetOnlyLipLaugh.png",
                    "Preset_OnlyLipLaugh_00", false, 0.85f, 0, 0, 0, 0, 0f, 0f, 8f, 12f);
                // C27: Sakuya (6) Preset_Serious_00 + motion06_angry_loop
                ShootOfficialExpr(6, 6001, "JVVBBCFX5QMZ3Y2IUB7WDQCFYQ", 0.25f, "C27_Expr_Sakuya_PresetSerious.png",
                    "Preset_Serious_00", false, 0, 0, 0, 0, 0, 0f, 0f, 12f, 12f);
                // C28: Koito (22) Preset_Surprise_00 + motion22_surprise_loop + vowel O
                ShootOfficialExpr(22, 22004, "OY7HOJ4QVBVEV5S6PJSP4PJBA4", 0.25f, "C28_Expr_Koito_PresetSurprise.png",
                    "Preset_Surprise_00", false, 0, 0, 0, 0, 0.65f, 0f, 0f, -10f, 10f);
                // C29: Fuyuko (18) Preset_Sad_00 + motion18_sad_loop
                ShootOfficialExpr(18, 718001, "W6NXRP4EROWY4V4J3TWOOIK4BM", 0.25f, "C29_Expr_Fuyuko_PresetSad.png",
                    "Preset_Sad_00", false, 0, 0, 0, 0, 0, 0f, 0f, 6f, 12f);
                // C30: Toru (20) Preset_Reset_00 + motion20_wait_a_lp + vowel E
                ShootOfficialExpr(20, 20032, "IHQYRJ4TU3MHUEZBRD5BHRRCGQ", 0.25f, "C30_Expr_Toru_PresetReset_VowelE.png",
                    "Preset_Reset_00", false, 0, 0.35f, 0, 0.65f, 0, 0f, 0f, 0f, 14f);

                // =========================================================================
                // GROUP D (C31..C34): Angle & Distance Matrix (with own motions)
                // =========================================================================
                ClearCharacters();
                var sak = SpawnIdol(6, 6001, anchorPos, anchorRot);
                ApplyPose(sak, "MHIYCPUEIFYDLYKVEOOJMQWCFM", 0.0f, loadedBundles, soloGraphs, soloAvatars); // motion06_wait_a_lp
                ShootSolo(sak, "C31_Angle_Sakuya_LowUp18.png", "full", 24f, -18f, 40f);

                ClearCharacters();
                var rin = SpawnIdol(12, 712002, anchorPos, anchorRot);
                ApplyPose(rin, "32RW4DW36OWPQTXTJW6XHDTVB4", 0.2f, loadedBundles, soloGraphs, soloAvatars); // motion12_shy_loop
                ShootSolo(rin, "C32_Angle_Rinze_CrownHigh38.png", "head", 0f, 38f, 32f);

                ClearCharacters();
                var hanaM = SpawnIdol(27, 27001, anchorPos, anchorRot);
                ApplyPose(hanaM, "2PGWZYH2L4F5XB3MORQN7SXHCA", 0.2f, loadedBundles, soloGraphs, soloAvatars); // motion27_happy_loop
                ShootSolo(hanaM, "C33_Dist_Hana_EyeBrowMacro.png", "macro", 8f, 6f, 26f);

                ClearCharacters();
                var manoFar = SpawnIdol(1, 1002, anchorPos, anchorRot);
                ApplyPose(manoFar, "S66ZWNEXGVAQTYX5B37A2ONUX4", 0.35f, loadedBundles, soloGraphs, soloAvatars); // motion01_happy_loop
                ShootSolo(manoFar, "C34_Dist_Mano_FarRoomWide.png", "far", 0f, 16f, 48f);

                // =========================================================================
                // GROUP E (C35..C40): Time-of-Day Matrix (Producer eye-height pitch)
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
                    CaptureToDir(cam, 1440, 2160, RawDirV2, file);
                }

                ClearCharacters();
                if (pdeskNode) pdeskNode.gameObject.SetActive(false);
                Vector3 winIdolPos = new Vector3(0.55f, 0f, -0.10f);
                Quaternion winIdolRot = Quaternion.Euler(0f, 10f, 0f);
                var fuyTime = SpawnIdol(18, 718001, winIdolPos, winIdolRot);
                ApplyPose(fuyTime, "SG7MOK7WQP6DXGYT62LILTE37Q", 0.25f, loadedBundles, soloGraphs, soloAvatars); // motion18_happy_idol_loop
                SetOfficeTime("Day");
                ShootWindowBackdrop(fuyTime, "C35_Time_Day_FuyukoCasual.png", -0.06f, 1.72f, 40f, new Vector3(0.18f, 0.22f, 2.35f));
                SetOfficeTime("Evening");
                ShootWindowBackdrop(fuyTime, "C36_Time_Evening_FuyukoCasual.png", -0.06f, 1.72f, 40f, new Vector3(0.18f, 0.22f, 2.35f));
                SetOfficeTime("NightLightsOn");
                ShootWindowBackdrop(fuyTime, "C37_Time_NightLightsOn_FuyukoCasual.png", -0.06f, 1.72f, 40f, new Vector3(0.18f, 0.22f, 2.35f));
                SetOfficeTime("NightDim");
                ShootWindowBackdrop(fuyTime, "C38_Time_NightDim_FuyukoCasual.png", -0.06f, 1.72f, 40f, new Vector3(0.18f, 0.22f, 2.35f));

                ClearCharacters();
                var toruTime = SpawnIdol(20, 20032, winIdolPos, Quaternion.Euler(0f, -20f, 0f));
                ApplyPose(toruTime, "BPWOMQ4XAR4HV7LQX3C5FMBZLI", 0.25f, loadedBundles, soloGraphs, soloAvatars); // motion20_happy_loop
                SetOfficeTime("Evening");
                ShootWindowBackdrop(toruTime, "C39_Time_Evening_ToruSilverHair.png", 1.04f, 1.62f, 34f, new Vector3(-0.22f, 0.14f, 1.15f));

                ClearCharacters();
                var sakTime = SpawnIdol(6, 6001, winIdolPos, Quaternion.Euler(0f, 14f, 0f));
                ApplyPose(sakTime, "4FJV6CXGSHKYBN3LJV63FKJUHQ", 0.25f, loadedBundles, soloGraphs, soloAvatars); // motion06_happy_loop
                SetOfficeTime("NightLightsOn");
                ShootWindowBackdrop(sakTime, "C40_Time_NightOn_SakuyaMetallic.png", 0.48f, 1.74f, 38f, new Vector3(0.24f, 0.18f, 1.75f));

                // =========================================================================
                // GROUP F (C41..C44): Multi-Character Same-Frame (100% Own Motions & Official Presets)
                // =========================================================================
                SetOfficeTime("Day");
                ClearCharacters();
                var d1 = SpawnIdol(1, 1002, new Vector3(0.22f, 0f, 0.05f), Quaternion.Euler(0,  8f, 0));
                var d2 = SpawnIdol(3, 3001, new Vector3(0.78f, 0f, 0.05f), Quaternion.Euler(0, -8f, 0));
                ApplyPose(d1, "S66ZWNEXGVAQTYX5B37A2ONUX4", 0.35f, loadedBundles, soloGraphs, soloAvatars); // motion01_happy_loop
                ApplyPose(d2, "P7A7WW64RSSMHENUB7EP25E6T4", 0.25f, loadedBundles, soloGraphs, soloAvatars); // motion03_happy_loop
                d1.GetComponent<PrismExpressionAndMouthDriver>().SetExpression(GetOfficialPreset("Preset_Smile_00"), false);
                d2.GetComponent<PrismExpressionAndMouthDriver>().SetExpression(GetOfficialPreset("Preset_Smile_00"), false);
                foreach (var go in spawnedRoster) { var drv = go.GetComponent<PrismExpressionAndMouthDriver>(); if (drv) PumpDriver(drv, 8); }
                AimCamera(cam, new Vector3(0.50f, 1.76f, 2.50f), new Vector3(0.50f, 0.86f, 0.05f), 40f);
                foreach (var go in spawnedRoster) { var drv = go.GetComponent<PrismExpressionAndMouthDriver>(); if (drv) PumpDriver(drv, 4); }
                CaptureToDir(cam, 1440, 2160, RawDirV2, "C41_Group_Duo_Mano_Meguru_Day.png");

                ClearCharacters();
                var t1 = SpawnIdol(9, 9001, new Vector3(-0.15f, 0f,  0.10f), Quaternion.Euler(0,  12f, 0));
                var t2 = SpawnIdol(1, 1002, new Vector3( 0.45f, 0f, -0.05f), Quaternion.identity);
                var t3 = SpawnIdol(6, 6001, new Vector3( 1.05f, 0f,  0.10f), Quaternion.Euler(0, -12f, 0));
                ApplyPose(t1, "ABDVEXORLFRWYEMKRMN6HRP7QQ", 0.25f, loadedBundles, soloGraphs, soloAvatars); // motion09_happy_loop
                ApplyPose(t2, "S66ZWNEXGVAQTYX5B37A2ONUX4", 0.35f, loadedBundles, soloGraphs, soloAvatars); // motion01_happy_loop
                ApplyPose(t3, "MHIYCPUEIFYDLYKVEOOJMQWCFM", 0.0f,  loadedBundles, soloGraphs, soloAvatars); // motion06_wait_a_lp
                foreach (var go in spawnedRoster) { var drv = go.GetComponent<PrismExpressionAndMouthDriver>(); if (drv) PumpDriver(drv, 8); }
                AimCamera(cam, new Vector3(0.45f, 1.76f, 2.55f), new Vector3(0.45f, 0.86f, 0.05f), 42f);
                foreach (var go in spawnedRoster) { var drv = go.GetComponent<PrismExpressionAndMouthDriver>(); if (drv) PumpDriver(drv, 4); }
                CaptureToDir(cam, 1920, 1280, RawDirV2, "C42_Group_Trio_Kaho_Mano_Sakuya_Day.png");

                ClearCharacters();
                var g1 = SpawnIdol(12, 712002, new Vector3(-0.74f, 0f, -0.04f), Quaternion.Euler(0,  10f, 0)); // Rinze 155cm
                var g2 = SpawnIdol(3,  3001,   new Vector3(-0.22f, 0f,  0.00f), Quaternion.Euler(0,   5f, 0)); // Meguru 157cm
                var g3 = SpawnIdol(18, 718001, new Vector3( 0.32f, 0f,  0.02f), Quaternion.identity);          // Fuyuko 163cm
                var g4 = SpawnIdol(20, 20032,  new Vector3( 0.86f, 0f,  0.00f), Quaternion.Euler(0,  -5f, 0)); // Toru 160cm
                var g5 = SpawnIdol(27, 27001,  new Vector3( 1.38f, 0f, -0.04f), Quaternion.Euler(0, -10f, 0)); // Hana 158cm
                ApplyPose(g1, "LGD2QG5AAM2MD562M7FTD3UJMY", 0.0f,  loadedBundles, soloGraphs, soloAvatars); // motion12_wait_a_lp
                ApplyPose(g2, "P7A7WW64RSSMHENUB7EP25E6T4", 0.25f, loadedBundles, soloGraphs, soloAvatars); // motion03_happy_loop
                ApplyPose(g3, "SG7MOK7WQP6DXGYT62LILTE37Q", 0.25f, loadedBundles, soloGraphs, soloAvatars); // motion18_happy_idol_loop
                ApplyPose(g4, "IHQYRJ4TU3MHUEZBRD5BHRRCGQ", 0.0f,  loadedBundles, soloGraphs, soloAvatars); // motion20_wait_a_lp
                ApplyPose(g5, "2PGWZYH2L4F5XB3MORQN7SXHCA", 0.25f, loadedBundles, soloGraphs, soloAvatars); // motion27_happy_loop
                g3.GetComponent<PrismExpressionAndMouthDriver>().SetExpression(GetOfficialPreset("Preset_Smile_00"), false);
                g3.GetComponent<PrismExpressionAndMouthDriver>().SetVowels(0.7f, 0, 0, 0, 0);
                g2.GetComponent<PrismExpressionAndMouthDriver>().SetExpression(GetOfficialPreset("Preset_Smile_00"), false);
                g2.GetComponent<PrismExpressionAndMouthDriver>().SetWink(1f, 0f);
                foreach (var go in spawnedRoster) { var drv = go.GetComponent<PrismExpressionAndMouthDriver>(); if (drv) PumpDriver(drv, 12); }

                SetOfficeTime("Day");
                AimCamera(cam, new Vector3(0.32f, 1.78f, 3.30f), new Vector3(0.32f, 0.86f, 0.00f), 38f);
                foreach (var go in spawnedRoster) { var drv = go.GetComponent<PrismExpressionAndMouthDriver>(); if (drv) PumpDriver(drv, 4); }
                CaptureToDir(cam, 2160, 1440, RawDirV2, "C43_Group_5Idols_OfficeDay.png");

                SetOfficeTime("Evening");
                AimCamera(cam, new Vector3(0.32f, 1.78f, 3.15f), new Vector3(0.32f, 0.88f, 0.00f), 38f);
                foreach (var go in spawnedRoster) { var drv = go.GetComponent<PrismExpressionAndMouthDriver>(); if (drv) PumpDriver(drv, 4); }
                CaptureToDir(cam, 2160, 1440, RawDirV2, "C44_Group_5Idols_OfficeEvening.png");

                Debug.Log("[PRISM V2] 44-shot multi-idol variety audit pack complete -> " + RawDirV2);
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

            var g = PlayableGraph.Create("PRISM_V2_" + go.name);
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
