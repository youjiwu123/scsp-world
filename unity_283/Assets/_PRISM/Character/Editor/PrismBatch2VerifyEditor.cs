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
    /// Batch 2 Shader & 4K UHD Verification Pack (10 compact, ultra-crisp 2160x2880 / 2160x2160 MSAA4 renders):
    /// Verifies ALL Batch 2 shader upgrades at native 4K (renderScale=1.0, zero FSR blur):
    /// - Warm indoor skin exposure & Gloss double-diffuse fix (Mano 00BOWG vivid yellow cloth)
    /// - Forehead bangs cast shadow (PRISM_FAKE world-space offset)
    /// - Official Depth + Fresnel Rim Light
    /// - Eye sclera upper-eyelid cast shadow
    /// - Soft translucent brow-through-bangs
    /// - Dark/Red hair adaptive Angel Ring + smooth crown sheen
    /// - Close-up outline width clamping
    /// - Nylon stocking/tights translucent skin-bleed Fresnel (Rinze, Meguru, Fuyuko, Koito)
    /// - Evening warm sunset lighting preset
    /// </summary>
    public static class PrismBatch2VerifyEditor
    {
        const string CacheDir = @"D:\SCSPDownloader\SCSPDownloader\.scsp-cache";
        const string TablePath = @"D:\283_World\docs\drama_catalog_v1\photo_mode_official_table.json";
        const string OutDir = @"D:\283_World\_review_packs\batch2_shader_4k\raw";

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
            var beh = (JObject)table["faceBehavioursByChara"][$"{charaId:00}"][faceId.ToString()];
            var weights = new Dictionary<string, float>(StringComparer.OrdinalIgnoreCase);
            float GetF(string k) => (float?)beh?[k] ?? 0f;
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

        static Mesh BuildOvalLensMesh(int segments = 28)
        {
            var mesh = new Mesh { name = "PrismOvalLensDisc" };
            var verts = new Vector3[segments + 1];
            var uvs = new Vector2[segments + 1];
            var norms = new Vector3[segments + 1];
            var tris = new int[segments * 3];
            verts[0] = Vector3.zero;
            uvs[0] = new Vector2(0.5f, 0.5f);
            norms[0] = Vector3.back;
            for (int i = 0; i < segments; i++)
            {
                float a = (i / (float)segments) * Mathf.PI * 2f;
                float cx = Mathf.Cos(a) * 0.5f;
                float cy = Mathf.Sin(a) * 0.5f;
                verts[i + 1] = new Vector3(cx, cy, 0f);
                uvs[i + 1] = new Vector2(0.5f + cx, 0.5f + cy);
                norms[i + 1] = Vector3.back;
                tris[i * 3 + 0] = 0;
                tris[i * 3 + 1] = i + 1;
                tris[i * 3 + 2] = (i + 1) % segments + 1;
            }
            mesh.vertices = verts; mesh.uv = uvs; mesh.normals = norms; mesh.triangles = tris;
            mesh.RecalculateBounds();
            return mesh;
        }

        static Texture2D BuildGlassesSheenTexture()
        {
            const int sz = 128;
            var tex = new Texture2D(sz, sz, TextureFormat.RGBA32, false, false) { name = "GlassesLensSheen_4K", wrapMode = TextureWrapMode.Clamp };
            for (int y = 0; y < sz; y++)
            {
                float v = (y + 0.5f) / sz;
                for (int x = 0; x < sz; x++)
                {
                    float u = (x + 0.5f) / sz;
                    float dx = (u - 0.5f) * 2f;
                    float dy = (v - 0.5f) * 2f;
                    float r = Mathf.Sqrt(dx * dx + dy * dy);
                    float edge = 1f - Mathf.SmoothStep(0.86f, 0.99f, r);
                    float d1 = Mathf.Abs((u + v) - 1.18f);
                    float d2 = Mathf.Abs((u + v) - 0.88f);
                    float band1 = Mathf.Exp(-d1 * d1 / 0.009f) * 0.24f;
                    float band2 = Mathf.Exp(-d2 * d2 / 0.0025f) * 0.14f;
                    float a = Mathf.Clamp01((0.07f + band1 + band2) * edge);
                    tex.SetPixel(x, y, new Color(0.86f, 0.96f, 1.0f, a));
                }
            }
            tex.Apply(false, false);
            return tex;
        }

        static void AddSubtleGlassesLenses(GameObject actor, List<Object> cleanupAssets)
        {
            var glassesSmr = actor.GetComponentsInChildren<SkinnedMeshRenderer>(true)
                .FirstOrDefault(s => s.name.Equals("glasses", StringComparison.OrdinalIgnoreCase));
            if (!glassesSmr) return;
            Transform anchor = glassesSmr.rootBone ? glassesSmr.rootBone : glassesSmr.transform.parent;
            if (!anchor || anchor.Find("PrismGlassesLensL")) return;

            var urpUnlit = Shader.Find("Universal Render Pipeline/Unlit");
            if (!urpUnlit) return;
            var sheenTex = BuildGlassesSheenTexture();
            var ovalMesh = BuildOvalLensMesh(28);
            var lensMat = new Material(urpUnlit) { name = "GlassesLensCoating_4K" };
            lensMat.SetFloat("_Surface", 1f);
            lensMat.SetFloat("_Blend", 0f);
            lensMat.SetFloat("_SrcBlend", (float)BlendMode.SrcAlpha);
            lensMat.SetFloat("_DstBlend", (float)BlendMode.OneMinusSrcAlpha);
            lensMat.SetFloat("_ZWrite", 0f);
            lensMat.SetFloat("_Cull", 0f);
            lensMat.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            lensMat.SetOverrideTag("RenderType", "Transparent");
            lensMat.SetFloat("_QueueOffset", 10f);
            lensMat.renderQueue = 3010;
            lensMat.SetTexture("_BaseMap", sheenTex);
            lensMat.SetColor("_BaseColor", Color.white);
            cleanupAssets.Add(sheenTex); cleanupAssets.Add(ovalMesh); cleanupAssets.Add(lensMat);

            Bounds b = glassesSmr.localBounds;
            float halfW = b.extents.x;
            float lensW = halfW * 0.72f;
            float lensH = b.extents.y * 1.44f;
            float zOff = b.center.z + b.extents.z * 0.42f;
            foreach (float sign in new[] { -1f, 1f })
            {
                var q = new GameObject(sign < 0 ? "PrismGlassesLensL" : "PrismGlassesLensR");
                q.transform.SetParent(anchor, false);
                q.transform.localPosition = new Vector3(b.center.x + sign * (halfW * 0.47f), b.center.y, zOff);
                q.transform.localRotation = Quaternion.Euler(0f, 180f, 0f);
                q.transform.localScale = new Vector3(lensW, lensH, 1f);
                q.AddComponent<MeshFilter>().sharedMesh = ovalMesh;
                var mr = q.AddComponent<MeshRenderer>();
                mr.sharedMaterial = lensMat;
                mr.shadowCastingMode = ShadowCastingMode.Off;
                mr.receiveShadows = false;
            }
        }

        static void AlignDropShadowUnderFeet(GameObject actor, float shadowY)
        {
            var shadow = actor.transform.Find("PlaneDropShadow");
            if (!shadow) return;
            var bones = actor.GetComponentsInChildren<Transform>(true);
            var lf = bones.FirstOrDefault(t => t.name.Equals("LeftFoot", StringComparison.OrdinalIgnoreCase));
            var rf = bones.FirstOrDefault(t => t.name.Equals("RightFoot", StringComparison.OrdinalIgnoreCase));
            if (lf && rf)
            {
                Vector3 mid = (lf.position + rf.position) * 0.5f;
                Vector2 delta = new Vector2(rf.position.x - lf.position.x, rf.position.z - lf.position.z);
                float footSpan = delta.magnitude;
                float angleY = footSpan > 0.02f ? Mathf.Atan2(delta.x, delta.y) * Mathf.Rad2Deg : actor.transform.eulerAngles.y;
                float major = Mathf.Clamp(0.88f + footSpan * 0.90f, 0.92f, 1.32f);
                float minor = Mathf.Clamp(0.76f + footSpan * 0.35f, 0.78f, 1.02f);
                float hs = Mathf.Max(actor.transform.lossyScale.x, 0.01f);
                shadow.position = new Vector3(mid.x, shadowY, mid.z);
                shadow.rotation = Quaternion.Euler(90f, angleY, 0f);
                shadow.localScale = new Vector3(minor / hs, major / hs, 1f);
            }
        }

        static void Capture4KMSAA4(Camera cam, int width, int height, string dir, string file)
        {
            // Force 100% native resolution (ZERO FSR downscale blur!) with 4x MSAA
            if (GraphicsSettings.currentRenderPipeline is UniversalRenderPipelineAsset urp)
            {
                urp.renderScale = 1.0f;
                urp.upscalingFilter = UpscalingFilterSelection.Point;
                urp.msaaSampleCount = 4;
            }
            var camData = cam.GetUniversalAdditionalCameraData();
            if (camData)
            {
                camData.antialiasing = AntialiasingMode.None; // Hardware 4x MSAA is crisper than post SMAA at 4K
                camData.requiresDepthTexture = true;
            }

            var desc = new RenderTextureDescriptor(width, height, GraphicsFormat.R8G8B8A8_UNorm, GraphicsFormat.D32_SFloat_S8_UInt)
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

        static Texture2D LoadPngExternal(string path, string name)
        {
            var tex = new Texture2D(2, 2, TextureFormat.RGBA32, true, false) { name = name, anisoLevel = 16 };
            ImageConversion.LoadImage(tex, File.ReadAllBytes(path), false);
            return tex;
        }

        static List<(Material mat, Texture origTex, Color origCol)> ApplyOfficialEveningOffice(GameObject office, List<Object> cleanupAssets)
        {
            var backup = new List<(Material, Texture, Color)>();
            if (!office) return backup;
            const string dir0201 = @"D:\prism_game\01_3D_Models\06_scenes\dioramabackground_0001_0201";
            var eveLiving = LoadPngExternal(Path.Combine(dir0201, "t_bgmodel_0012_living.png"), "t_bgmodel_0012_living_eve");
            var eveKitchen = LoadPngExternal(Path.Combine(dir0201, "t_bgmodel_0012_kitchen.png"), "t_bgmodel_0012_kitchen_eve");
            cleanupAssets.Add(eveLiving);
            cleanupAssets.Add(eveKitchen);
            Color sunsetPropTint = new Color(0.916f, 0.658f, 0.507f, 1f);

            var visited = new HashSet<Material>();
            foreach (var mr in office.GetComponentsInChildren<MeshRenderer>(true))
            {
                foreach (var mat in mr.sharedMaterials)
                {
                    if (!mat || !visited.Add(mat)) continue;
                    Texture origT = mat.HasProperty("_BaseMap") ? mat.GetTexture("_BaseMap") : null;
                    Color origC = mat.HasProperty("_BaseColor") ? mat.GetColor("_BaseColor") : Color.white;
                    backup.Add((mat, origT, origC));

                    string mn = mat.name.ToLowerInvariant();
                    if (mn.Contains("living") && !mn.Contains("floor") && !mn.Contains("tv") && !mn.Contains("prop") && !mn.Contains("sofa") && !mn.Contains("door"))
                    {
                        if (mat.HasProperty("_BaseMap")) mat.SetTexture("_BaseMap", eveLiving);
                    }
                    else if (mn.Contains("kitchen") && !mn.Contains("alpha") && !mn.Contains("fabric"))
                    {
                        if (mat.HasProperty("_BaseMap")) mat.SetTexture("_BaseMap", eveKitchen);
                    }
                    else if (!mn.Contains("sky") && !mn.Contains("window"))
                    {
                        if (mat.HasProperty("_BaseColor"))
                            mat.SetColor("_BaseColor", new Color(origC.r * sunsetPropTint.r, origC.g * sunsetPropTint.g, origC.b * sunsetPropTint.b, origC.a));
                    }
                    else if (mn.Contains("window") || mn.Contains("sky"))
                    {
                        if (mat.HasProperty("_BaseColor"))
                            mat.SetColor("_BaseColor", new Color(origC.r * 1.0f, origC.g * 0.62f, origC.b * 0.42f, origC.a));
                    }
                }
            }
            return backup;
        }

        public static void BatchRunBatch2Verify4K()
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
            var cleanupAssets = new List<Object>();
            var office = GameObject.Find("DioramaBackground_0001_0101") ?? GameObject.Find("dioramabackground_0001_0101");
            if (office)
            {
                foreach (var mr in office.GetComponentsInChildren<MeshRenderer>(true))
                {
                    if (mr.name.Equals("Office_Living_floormat", StringComparison.OrdinalIgnoreCase))
                        floorTopY = Mathf.Max(floorTopY, mr.bounds.max.y);
                }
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

            void ClearActor()
            {
                if (activeGraph.IsValid()) activeGraph.Destroy();
                if (activeAvatar) Object.DestroyImmediate(activeAvatar);
                if (activeActor) Object.DestroyImmediate(activeActor);
                activeActor = null; activeAvatar = null;
            }

            GameObject SpawnAndPose(int cid, int? setId, int? dressResId, int? overrideHairStyleId, int[] extraAcceResIds, int poseId, int faceId, float sampleTime = 0.05f)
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

                var mtTok = table["characterMotionTypes"][cid.ToString()] ?? table["characterMotionTypes"][$"{cid:00}"];
                int mt = mtTok != null ? (int)mtTok : 1;
                string poseBucket = poseId >= 100 ? "00" : $"{mt:00}";
                string hash = (string)table["poses"][poseBucket][poseId.ToString()];
                var b = LoadBundle(hash, bundles);
                var clip = b.LoadAllAssets<AnimationClip>().First();

                activeGraph = PlayableGraph.Create("Batch2Verify4K_" + cid);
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
                if (cid == 7) AddSubtleGlassesLenses(activeActor, cleanupAssets);
                ApplyPerCharaPhotoFace(drv, table, cid, faceId);
                Gate("SyncConstraintsAndSkin", activeActor);
                AlignDropShadowUnderFeet(activeActor, shadowY);
                return activeActor;
            }

            void ShootHead4K(GameObject actor, string file, float fov = 26f, float yawOffset = 0f)
            {
                var drv = actor.GetComponent<PrismExpressionAndMouthDriver>();
                Vector3 headPos = drv && drv.head ? drv.head.position : actor.transform.position + Vector3.up * 1.38f;
                Vector3 fwd = Quaternion.Euler(0f, yawOffset, 0f) * actor.transform.forward;
                Vector3 cPos = headPos + fwd * 1.05f + Vector3.up * 0.14f;
                Gate("AimCamera", cam, cPos, headPos - Vector3.up * 0.03f, fov);
                Capture4KMSAA4(cam, 2160, 2880, OutDir, file);
            }

            void ShootFull4K(string file, int w = 2160, int h = 2880)
            {
                Gate("AimCamera", cam, camPos00, camAim00, fov00);
                Capture4KMSAA4(cam, w, h, OutDir, file);
            }

            var eveBackup = new List<(Material mat, Texture origTex, Color origCol)>();
            try
            {
                // 00: 4K Square (2160x2160) Mano set=1010 (0617_BOWGIL — exact Illumination Stars lemon-yellow dress in Ref-01!)
                var mano0 = SpawnAndPose(1, 1010, null, null, null, 6, 1, 0.05f);
                ShootFull4K("00_Mano_Kitchen_4K.png", 2160, 2160);

                // B01: 4K Portrait Head Mano 0617_BOWGIL — Neutral White Day Light + HairShadow + Eye Shadow + Rim + Lemon-Yellow Cloth!
                var mano1 = SpawnAndPose(1, 1010, null, null, null, 2, 1, 0.05f);
                ShootHead4K(mano1, "B01_Mano_Head_4K.png", 28f, -6f);

                // B02: 4K Full Meguru RMPG — Blonde Hair + Rim Light + Black Thigh-High Fresnel + Pure White Right Shoe!
                SpawnAndPose(3, 3001, null, null, null, 4, 8, 0.05f);
                ShootFull4K("B02_Meguru_Full_4K.png");

                // B03: 4K Portrait Head Sakuya NBBR — Dark Navy Hair Angel Ring + Brow-Through-Hair + Eye Shadow + Close Outline!
                var sakuya = SpawnAndPose(6, 6001, null, null, null, 1, 1, 0.05f);
                ShootHead4K(sakuya, "B03_Sakuya_Head_4K.png", 26f, 4f);

                // B04: 4K Portrait Head Yuika Glasses — Dark Brown Hair Ring + Oval Glasses + HairShadow + Skin/Nose Balance!
                var yuika = SpawnAndPose(7, 707001, null, null, null, 6, 1, 0.05f);
                ShootHead4K(yuika, "B04_Yuika_Head_4K.png", 25f, 0f);

                // B05: 4K Full Kaho PTBT — Vivid Red Hair Angel Ring + Saturated Red/Orange Costume + Open Laugh!
                SpawnAndPose(9, 9001, null, null, null, 2, 2, 0.05f);
                ShootFull4K("B05_Kaho_Full_4K.png");

                // B06: 4K Full Rinze School — Sheer Black Tights Skin-Bleed Fresnel + Dark Navy Hair Ring + Slippers!
                SpawnAndPose(12, 712002, null, null, null, 0, 1, 0.05f);
                ShootFull4K("B06_Rinze_Full_4K.png");

                // B07: 4K Full Fuyuko AKZN — Sheer Black Tights Fresnel + Gothic Black/Red Specular + Dark Hair Ring!
                SpawnAndPose(18, null, 2163, null, Array.Empty<int>(), 1, 1, 0.05f);
                ShootFull4K("B07_Fuyuko_AKZN_Full_4K.png");

                // B08: 4K Full Koito WYRF — Twin-Tails + Gray Stocking Fresnel + White Sandals + Rim Light!
                SpawnAndPose(22, 22004, null, 622001, new[] { 2215200, 215200 }, 3, 1, 0.05f);
                ShootFull4K("B08_Koito_Full_4K.png");

                // B09: 4K Full Mano 0617_BOWGIL Official Evening Sunset — Synced with official 0001_0201 sunset room textures & golden-amber light!
                eveBackup = ApplyOfficialEveningOffice(office, cleanupAssets);
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Evening);
                SpawnAndPose(1, 1010, null, null, null, 6, 1, 0.05f);
                ShootFull4K("B09_Mano_Evening_4K.png");

                Debug.Log("[Batch2Verify4K] COMPLETE_10_4K_SHOTS");
            }
            finally
            {
                foreach (var (mat, origTex, origCol) in eveBackup)
                {
                    if (!mat) continue;
                    if (mat.HasProperty("_BaseMap") && origTex) mat.SetTexture("_BaseMap", origTex);
                    if (mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor", origCol);
                }
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
                ClearActor();
                foreach (var a in cleanupAssets) if (a) Object.DestroyImmediate(a);
                foreach (var b in bundles.Values) if (b) b.Unload(true);
            }
        }

        const string TessOutDir = @"D:\283_World\_review_packs\stage1_tess_4k\raw";

        static void AuditActorTessProfiles(GameObject actor, PrismCharacterGlobalManager globals, StringBuilder audit, string label)
        {
            audit.AppendLine($"=== {label} ({actor.name}) ===");
            foreach (var r in actor.GetComponentsInChildren<Renderer>(true))
            {
                if (!r || !r.enabled || !r.gameObject.activeInHierarchy) continue;
                var mats = r.sharedMaterials;
                for (int i = 0; i < mats.Length; i++)
                {
                    var m = mats[i];
                    string sName = m && m.shader ? m.shader.name : "null";
                    string prof = globals.ResolveTessProfile(r, m, out float tf, out float ps);
                    audit.AppendLine($"  [{prof,-8}] renderer={r.name} | mat={(m ? m.name : "null")} | shader={sName} | tess={tf:0.00} phong={ps:0.00}");
                }
            }
        }

        public static void BatchRunTess4KVerify()
        {
            Directory.CreateDirectory(TessOutDir);
            PrismCharacterAssemblerEditor.Benchmark();

            var table = JObject.Parse(File.ReadAllText(TablePath, Encoding.UTF8));
            var globals = Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            var bench = Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            var cam = Camera.main ?? Object.FindFirstObjectByType<Camera>();
            if (!globals || !bench || !cam) throw new InvalidOperationException("Missing benchmark scene objects");

            // Verify zero shader compilation errors on PRISM shaders first.
            foreach (string sn in new[] { "PRISM/CharacterOutline", "PRISM/Hair", "PRISM/EyeBall", "PRISM/FakeShadow" })
            {
                var sh = Shader.Find(sn);
                if (!sh || ShaderUtil.ShaderHasError(sh))
                    throw new InvalidOperationException("Shader error or missing: " + sn);
            }

            globals.selfShadows = false;
            globals.shadowFilter = 2;
            globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
            globals.bodySkinTessFactor = 3.5f;
            globals.bodySkinPhongShape = 0.50f;
            globals.dressTessFactor = 3.0f;
            globals.dressPhongShape = 0.35f;
            globals.hairTessFactor = 1.0f;
            globals.hairPhongShape = 0.0f;
            globals.tessMinDist = 2.5f;
            globals.tessMaxDist = 7.0f;
            globals.enablePhongTessellation = true;
            Object.DestroyImmediate(bench.gameObject);

            float floorTopY = 0f;
            var cleanupAssets = new List<Object>();
            var office = GameObject.Find("DioramaBackground_0001_0101") ?? GameObject.Find("dioramabackground_0001_0101");
            if (office)
            {
                foreach (var mr in office.GetComponentsInChildren<MeshRenderer>(true))
                {
                    if (mr.name.Equals("Office_Living_floormat", StringComparison.OrdinalIgnoreCase))
                        floorTopY = Mathf.Max(floorTopY, mr.bounds.max.y);
                }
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

            void ClearActor()
            {
                if (activeGraph.IsValid()) activeGraph.Destroy();
                if (activeAvatar) Object.DestroyImmediate(activeAvatar);
                if (activeActor) Object.DestroyImmediate(activeActor);
                activeActor = null; activeAvatar = null;
            }

            GameObject SpawnAndPose(int cid, int? setId, int? dressResId, int? overrideHairStyleId, int[] extraAcceResIds, int poseId, int faceId, float sampleTime = 0.05f)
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

                var mtTok = table["characterMotionTypes"][cid.ToString()] ?? table["characterMotionTypes"][$"{cid:00}"];
                int mt = mtTok != null ? (int)mtTok : 1;
                string poseBucket = poseId >= 100 ? "00" : $"{mt:00}";
                string hash = (string)table["poses"][poseBucket][poseId.ToString()];
                var b = LoadBundle(hash, bundles);
                var clip = b.LoadAllAssets<AnimationClip>().First();

                activeGraph = PlayableGraph.Create("Stage1Tess4K_" + cid);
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
                if (cid == 7) AddSubtleGlassesLenses(activeActor, cleanupAssets);
                ApplyPerCharaPhotoFace(drv, table, cid, faceId);
                Gate("SyncConstraintsAndSkin", activeActor);
                AlignDropShadowUnderFeet(activeActor, shadowY);
                return activeActor;
            }

            void SetTess(bool on)
            {
                globals.enablePhongTessellation = on;
                globals.ApplyTessellationToAllOwners();
            }

            void ShootClose4K(GameObject actor, float targetHeightY, float dist, float camHeightOffset, float yawOffset, float fov, string file)
            {
                Vector3 basePos = actor.transform.position;
                Vector3 target = new Vector3(basePos.x, basePos.y + targetHeightY, basePos.z);
                Vector3 fwd = Quaternion.Euler(0f, yawOffset, 0f) * actor.transform.forward;
                Vector3 cPos = target + fwd * dist + Vector3.up * camHeightOffset;
                Gate("AimCamera", cam, cPos, target, fov);
                Capture4KMSAA4(cam, 2160, 2880, TessOutDir, file);
            }

            void ShootHead4K(GameObject actor, string file, float fov = 28f, float yawOffset = -6f)
            {
                var drv = actor.GetComponent<PrismExpressionAndMouthDriver>();
                Vector3 headPos = drv && drv.head ? drv.head.position : actor.transform.position + Vector3.up * 1.38f;
                Vector3 fwd = Quaternion.Euler(0f, yawOffset, 0f) * actor.transform.forward;
                Vector3 cPos = headPos + fwd * 1.05f + Vector3.up * 0.14f;
                Gate("AimCamera", cam, cPos, headPos - Vector3.up * 0.03f, fov);
                Capture4KMSAA4(cam, 2160, 2880, TessOutDir, file);
            }

            try
            {
                // 1) Mano 1010 (0617_BOWGIL): Legs/Skirt OFF vs ON, Arm/Shoulder OFF vs ON, Head/Face/Hair OFF vs ON
                var mano = SpawnAndPose(1, 1010, null, null, null, 6, 1, 0.05f);
                SetTess(true);
                AuditActorTessProfiles(mano, globals, audit, "Mano_1010");

                // T01 & T02: Legs, knees, skirt hem close-up (OFF vs ON)
                SetTess(false);
                ShootClose4K(mano, 0.48f, 1.15f, 0.08f, -12f, 36f, "T01_Mano_LegsSkirt_OFF_4K.png");
                SetTess(true);
                ShootClose4K(mano, 0.48f, 1.15f, 0.08f, -12f, 36f, "T02_Mano_LegsSkirt_ON_4K.png");

                // T03 & T04: Upper body, shoulders, arms, sleeves & neck seam close-up (OFF vs ON)
                SetTess(false);
                ShootClose4K(mano, 1.14f, 0.92f, 0.06f, 18f, 34f, "T03_Mano_ArmShoulder_OFF_4K.png");
                SetTess(true);
                ShootClose4K(mano, 1.14f, 0.92f, 0.06f, 18f, 34f, "T04_Mano_ArmShoulder_ON_4K.png");

                // T09 & T10: Headshot face/hair zero-regression proof (OFF vs ON)
                var manoHead = SpawnAndPose(1, 1010, null, null, null, 2, 1, 0.05f);
                SetTess(false);
                ShootHead4K(manoHead, "T09_Mano_Head_OFF_4K.png", 28f, -6f);
                SetTess(true);
                ShootHead4K(manoHead, "T10_Mano_Head_ON_4K.png", 28f, -6f);

                // 2) Meguru 3001 (RMPG): Bent knee & thigh-high black tights + skirt close-up (OFF vs ON)
                var meguru = SpawnAndPose(3, 3001, null, null, null, 4, 8, 0.05f);
                SetTess(true);
                AuditActorTessProfiles(meguru, globals, audit, "Meguru_3001");
                SetTess(false);
                ShootClose4K(meguru, 0.52f, 1.18f, 0.06f, -18f, 36f, "T05_Meguru_LegsTights_OFF_4K.png");
                SetTess(true);
                ShootClose4K(meguru, 0.52f, 1.18f, 0.06f, -18f, 36f, "T06_Meguru_LegsTights_ON_4K.png");

                // 3) Fuyuko AKZN (2163): Complex multi-layered gothic skirt + ribbons + black tights stress test (ON)
                var fuyuko = SpawnAndPose(18, null, 2163, null, Array.Empty<int>(), 1, 1, 0.05f);
                SetTess(true);
                AuditActorTessProfiles(fuyuko, globals, audit, "Fuyuko_2163");
                ShootClose4K(fuyuko, 0.68f, 1.38f, 0.10f, 24f, 38f, "T07_Fuyuko_SkirtArc_ON_4K.png");

                // 4) Koito WYRF (22004): Full body check — gray stockings, white sandals, twin-tails hair crispness (ON)
                var koito = SpawnAndPose(22, 22004, null, 622001, new[] { 2215200, 215200 }, 3, 1, 0.05f);
                SetTess(true);
                AuditActorTessProfiles(koito, globals, audit, "Koito_22004");
                Gate("AimCamera", cam, camPos00, camAim00, fov00);
                Capture4KMSAA4(cam, 2160, 2880, TessOutDir, "T08_Koito_Full_ON_4K.png");

                File.WriteAllText(Path.Combine(Path.GetDirectoryName(TessOutDir), "tess_profile_audit.txt"), audit.ToString(), Encoding.UTF8);
                Debug.Log("[Stage1Tess4K] COMPLETE_10_4K_SHOTS");
            }
            finally
            {
                globals.enablePhongTessellation = true;
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
                ClearActor();
                foreach (var a in cleanupAssets) if (a) Object.DestroyImmediate(a);
                foreach (var b in bundles.Values) if (b) b.Unload(true);
            }
        }

        const string Time4OutDir = @"D:\283_World\_review_packs\stage2_time4_4k\raw";

        public static void BatchRunFourTimeStates4K()
        {
            Directory.CreateDirectory(Time4OutDir);
            PrismCharacterAssemblerEditor.Benchmark();

            var table = JObject.Parse(File.ReadAllText(TablePath, Encoding.UTF8));
            var globals = Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            var bench = Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            var cam = Camera.main ?? Object.FindFirstObjectByType<Camera>();
            if (!globals || !bench || !cam) throw new InvalidOperationException("Missing benchmark scene objects");

            foreach (string sn in new[] { "PRISM/CharacterOutline", "PRISM/Hair", "PRISM/AnimeSkybox" })
            {
                var sh = Shader.Find(sn);
                if (!sh || ShaderUtil.ShaderHasError(sh))
                    throw new InvalidOperationException("Shader error or missing: " + sn);
            }

            cam.clearFlags = CameraClearFlags.Skybox;
            globals.selfShadows = false;
            globals.shadowFilter = 2;
            globals.enablePhongTessellation = true;
            globals.skyMode = PrismCharacterGlobalManager.OfficeSkyMode.AnimeProceduralSkybox;
            globals.syncOfficeInterior = true;
            globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
            Object.DestroyImmediate(bench.gameObject);

            float floorTopY = 0f;
            var cleanupAssets = new List<Object>();
            var office = GameObject.Find("DioramaBackground_0001_0101") ?? GameObject.Find("dioramabackground_0001_0101");
            if (office)
            {
                foreach (var mr in office.GetComponentsInChildren<MeshRenderer>(true))
                {
                    if (mr.name.Equals("Office_Living_floormat", StringComparison.OrdinalIgnoreCase))
                        floorTopY = Mathf.Max(floorTopY, mr.bounds.max.y);
                }
            }

            float groundY = -0.001f;
            float shadowY = Mathf.Max(groundY, floorTopY) + 0.004f;

            // 1) Classic 00 Kitchen camera (locked baseline)
            Vector3 kitchenStand = new Vector3(-0.85f, groundY, -0.30f);
            Quaternion kitchenRot = Quaternion.Euler(0f, 84f, 0f);
            Vector3 camPos00 = new Vector3(1.12f, 1.82f, -0.10f);
            Vector3 camAim00 = new Vector3(-0.85f, 0.99f, -0.34f);
            float fov00 = 46f;

            // 2) Living room wide camera facing the iconic 283 window (-Z)
            Vector3 livingStand = new Vector3(-0.08f, groundY, 0.25f);
            Quaternion livingRot = Quaternion.Euler(0f, 18f, 0f);
            Vector3 livingCamPos = new Vector3(0.84f, 1.46f, 2.22f);
            Vector3 livingCamAim = new Vector3(0.72f, 1.32f, -3.20f);
            float livingFov = 46f;

            var bundles = new Dictionary<string, AssetBundle>();
            GameObject activeActor = null;
            PlayableGraph activeGraph = default;
            Avatar activeAvatar = null;

            void ClearActor()
            {
                if (activeGraph.IsValid()) activeGraph.Destroy();
                if (activeAvatar) Object.DestroyImmediate(activeAvatar);
                if (activeActor) Object.DestroyImmediate(activeActor);
                activeActor = null; activeAvatar = null;
            }

            GameObject SpawnAt(int cid, int? setId, int? dressResId, int poseId, int faceId, Vector3 standPos, Quaternion standRot)
            {
                ClearActor();
                activeActor = PrismCharacterAssemblerEditor.Assemble(cid, setId, dressResId, null, null, null);
                activeActor.transform.SetPositionAndRotation(standPos, standRot);

                var dress = activeActor.transform.GetChild(0);
                var anim = dress.GetComponent<Animator>();
                activeAvatar = (Avatar)Gate("BuildPrismHumanoidAvatar", dress.gameObject);
                anim.avatar = activeAvatar;
                anim.applyRootMotion = false;
                anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;

                var mtTok = table["characterMotionTypes"][cid.ToString()] ?? table["characterMotionTypes"][$"{cid:00}"];
                int mt = mtTok != null ? (int)mtTok : 1;
                string poseBucket = poseId >= 100 ? "00" : $"{mt:00}";
                string hash = (string)table["poses"][poseBucket][poseId.ToString()];
                var b = LoadBundle(hash, bundles);
                var clip = b.LoadAllAssets<AnimationClip>().First();

                activeGraph = PlayableGraph.Create("Stage2Time4_" + cid);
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
                    Vector3 d = hips.position - standPos;
                    activeActor.transform.position = new Vector3(standPos.x - d.x, standPos.y, standPos.z - d.z);
                }

                var drv = activeActor.GetComponent<PrismExpressionAndMouthDriver>();
                ApplyPerCharaPhotoFace(drv, table, cid, faceId);
                Gate("SyncConstraintsAndSkin", activeActor);
                AlignDropShadowUnderFeet(activeActor, shadowY);
                globals.ApplyTessellationToAllOwners();
                return activeActor;
            }

            try
            {
                // Part A: Living room wide 16:9 4K (2880x1620) facing the 283 window across all 4 time states
                SpawnAt(1, 1010, null, 6, 1, livingStand, livingRot);
                var states = new[]
                {
                    (PrismCharacterGlobalManager.LightingPreset.Day, "S01_LivingWindow_Day_4K.png"),
                    (PrismCharacterGlobalManager.LightingPreset.Evening, "S02_LivingWindow_Evening_4K.png"),
                    (PrismCharacterGlobalManager.LightingPreset.NightLightsOn, "S03_LivingWindow_NightLightsOn_4K.png"),
                    (PrismCharacterGlobalManager.LightingPreset.NightDark, "S04_LivingWindow_NightDark_4K.png"),
                };
                foreach (var (st, file) in states)
                {
                    globals.SetPreset(st);
                    Gate("AimCamera", cam, livingCamPos, livingCamAim, livingFov);
                    Capture4KMSAA4(cam, 2880, 1620, Time4OutDir, file);
                }

                // Part B: Classic 00 Kitchen 4K portrait (2160x2880) across Day / Evening / NightLightsOn
                SpawnAt(1, 1010, null, 6, 1, kitchenStand, kitchenRot);
                var kitchenStates = new[]
                {
                    (PrismCharacterGlobalManager.LightingPreset.Day, "S05_Kitchen_Day_4K.png"),
                    (PrismCharacterGlobalManager.LightingPreset.Evening, "S06_Kitchen_Evening_4K.png"),
                    (PrismCharacterGlobalManager.LightingPreset.NightLightsOn, "S07_Kitchen_NightLightsOn_4K.png"),
                };
                foreach (var (st, file) in kitchenStates)
                {
                    globals.SetPreset(st);
                    Gate("AimCamera", cam, camPos00, camAim00, fov00);
                    Capture4KMSAA4(cam, 2160, 2880, Time4OutDir, file);
                }

                // S08: NightDark in Kitchen with Rinze (dark navy hair + sheer black tights + white shirt contrast)
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.NightDark);
                SpawnAt(12, 712002, null, 0, 1, kitchenStand, kitchenRot);
                Gate("AimCamera", cam, camPos00, camAim00, fov00);
                Capture4KMSAA4(cam, 2160, 2880, Time4OutDir, "S08_Kitchen_NightDark_Rinze_4K.png");

                // S09: NightDark headshot close-up (Mano) — verify eyes, bangs shadow, brow-through-hair & rim separation
                var manoHead = SpawnAt(1, 1010, null, 2, 1, kitchenStand, kitchenRot);
                var drv = manoHead.GetComponent<PrismExpressionAndMouthDriver>();
                Vector3 headPos = drv && drv.head ? drv.head.position : manoHead.transform.position + Vector3.up * 1.38f;
                Vector3 fwd = Quaternion.Euler(0f, -6f, 0f) * manoHead.transform.forward;
                Gate("AimCamera", cam, headPos + fwd * 1.05f + Vector3.up * 0.14f, headPos - Vector3.up * 0.03f, 28f);
                Capture4KMSAA4(cam, 2160, 2880, Time4OutDir, "S09_NightDark_HeadClose_4K.png");

                Debug.Log("[Stage2Time4] COMPLETE_9_4K_SHOTS");
            }
            finally
            {
                globals.RestoreOfficeMaterials();
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
                ClearActor();
                foreach (var a in cleanupAssets) if (a) Object.DestroyImmediate(a);
                foreach (var b in bundles.Values) if (b) b.Unload(true);
            }
        }

        const string VarietyOutDir = @"D:\283_World\_review_packs\variety_poses_4k\raw";

        public static void BatchRenderVarietyShowcase4K()
        {
            Directory.CreateDirectory(VarietyOutDir);
            PrismCharacterAssemblerEditor.Benchmark();

            var table = JObject.Parse(File.ReadAllText(TablePath, Encoding.UTF8));
            var globals = Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            var bench = Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            var cam = Camera.main ?? Object.FindFirstObjectByType<Camera>();
            if (!globals || !bench || !cam) throw new InvalidOperationException("Missing benchmark scene objects");

            cam.clearFlags = CameraClearFlags.Skybox;
            globals.selfShadows = false;
            globals.shadowFilter = 2;
            globals.enablePhongTessellation = true;
            globals.skyMode = PrismCharacterGlobalManager.OfficeSkyMode.AnimeProceduralSkybox;
            globals.syncOfficeInterior = true;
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

            // Complete official MotionType map from CharacterInfos.json (1..28)
            var motionTypes = new Dictionary<int, int>
            {
                {1,1},{2,5},{3,3},{4,6},{5,4},{6,5},{7,3},{8,2},{9,3},{10,1},
                {11,3},{12,2},{13,6},{14,3},{15,2},{16,6},{17,4},{18,6},{19,5},{20,4},
                {21,5},{22,1},{23,1},{24,4},{25,5},{26,5},{27,1},{28,1}
            };

            // 8 diverse combinations: character + distinctive outfit + official fun pose + expressive official face + unobstructed wide full-body framing + 4 time-of-day states
            var specs = new[]
            {
                new {
                    file = "P01_Fuyuko_ValentineMaid_Heart_Day_4K.png",
                    cid = 18, setId = 18054, poseId = 7, faceId = 6,
                    preset = PrismCharacterGlobalManager.LightingPreset.Day,
                    stand = new Vector3(0.42f, groundY, -0.22f), yaw = 10f,
                    camPos = new Vector3(0.66f, 1.04f, 1.78f), camAim = new Vector3(0.44f, 0.78f, -0.25f), fov = 56f
                },
                new {
                    file = "P02_Mamimi_Private_CheekPose_Evening_4K.png",
                    cid = 5, setId = 705003, poseId = 3, faceId = 5,
                    preset = PrismCharacterGlobalManager.LightingPreset.Evening,
                    stand = new Vector3(-0.78f, groundY, -0.32f), yaw = 82f,
                    camPos = new Vector3(1.88f, 1.24f, 0.06f), camAim = new Vector3(-0.78f, 0.86f, -0.32f), fov = 45f
                },
                new {
                    file = "P03_Luca_Private_ModelPose_NightLights_4K.png",
                    cid = 26, setId = 726001, poseId = 1, faceId = 5,
                    preset = PrismCharacterGlobalManager.LightingPreset.NightLightsOn,
                    stand = new Vector3(0.45f, groundY, -0.22f), yaw = -14f,
                    camPos = new Vector3(0.26f, 1.06f, 1.78f), camAim = new Vector3(0.47f, 0.80f, -0.25f), fov = 55f
                },
                new {
                    file = "P04_Toru_Bridal_GazeFar_NightLights_4K.png",
                    cid = 20, setId = 20029, poseId = 5, faceId = 8,
                    preset = PrismCharacterGlobalManager.LightingPreset.NightLightsOn,
                    stand = new Vector3(0.44f, groundY, -0.22f), yaw = 14f,
                    camPos = new Vector3(0.84f, 1.06f, 1.78f), camAim = new Vector3(0.46f, 0.80f, -0.25f), fov = 56f
                },
                new {
                    file = "P05_Kaho_Private_Energetic_Day_4K.png",
                    cid = 9, setId = 709001, poseId = 2, faceId = 2,
                    preset = PrismCharacterGlobalManager.LightingPreset.Day,
                    stand = new Vector3(0.48f, groundY, -0.22f), yaw = 8f,
                    camPos = new Vector3(0.64f, 1.02f, 1.78f), camAim = new Vector3(0.50f, 0.76f, -0.25f), fov = 56f
                },
                new {
                    file = "P06_Hana_Birthday_PeaceSign_Evening_4K.png",
                    cid = 27, setId = 227011, poseId = 4, faceId = 6,
                    preset = PrismCharacterGlobalManager.LightingPreset.Evening,
                    stand = new Vector3(0.40f, groundY, -0.22f), yaw = 12f,
                    camPos = new Vector3(0.76f, 1.04f, 1.78f), camAim = new Vector3(0.42f, 0.78f, -0.25f), fov = 56f
                },
                new {
                    file = "P07_Haruki_Private_StrikePose_NightDark_4K.png",
                    cid = 28, setId = 728001, poseId = 6, faceId = 7,
                    preset = PrismCharacterGlobalManager.LightingPreset.NightDark,
                    stand = new Vector3(0.45f, groundY, -0.22f), yaw = 10f,
                    camPos = new Vector3(0.74f, 1.04f, 1.78f), camAim = new Vector3(0.47f, 0.78f, -0.25f), fov = 56f
                },
                new {
                    file = "P08_Rinze_Private_SummerB_Day_4K.png",
                    cid = 12, setId = 712001, poseId = 101, faceId = 4,
                    preset = PrismCharacterGlobalManager.LightingPreset.Day,
                    stand = new Vector3(-0.78f, groundY, -0.32f), yaw = 84f,
                    camPos = new Vector3(1.90f, 1.24f, 0.04f), camAim = new Vector3(-0.78f, 0.86f, -0.32f), fov = 45f
                },
            };

            var bundles = new Dictionary<string, AssetBundle>();
            GameObject activeActor = null;
            PlayableGraph activeGraph = default;
            Avatar activeAvatar = null;

            void ClearActor()
            {
                if (activeGraph.IsValid()) activeGraph.Destroy();
                if (activeAvatar) Object.DestroyImmediate(activeAvatar);
                if (activeActor) Object.DestroyImmediate(activeActor);
                activeActor = null; activeAvatar = null;
            }

            try
            {
                foreach (var sp in specs)
                {
                    ClearActor();
                    globals.SetPreset(sp.preset);

                    activeActor = PrismCharacterAssemblerEditor.Assemble(sp.cid, sp.setId, null, null, null, null);
                    Quaternion rot = Quaternion.Euler(0f, sp.yaw, 0f);
                    activeActor.transform.SetPositionAndRotation(sp.stand, rot);

                    var dress = activeActor.transform.GetChild(0);
                    var anim = dress.GetComponent<Animator>();
                    activeAvatar = (Avatar)Gate("BuildPrismHumanoidAvatar", dress.gameObject);
                    anim.avatar = activeAvatar;
                    anim.applyRootMotion = false;
                    anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;

                    int mt = motionTypes.TryGetValue(sp.cid, out var mtv) ? mtv : (int)table["characterMotionTypes"][sp.cid.ToString()];
                    string poseBucket = sp.poseId >= 100 ? "00" : $"{mt:00}";
                    string hash = (string)table["poses"][poseBucket][sp.poseId.ToString()];
                    var b = LoadBundle(hash, bundles);
                    var clip = b.LoadAllAssets<AnimationClip>().First();
                    Debug.Log($"[Variety4K] {sp.file}: clip={clip.name} len={clip.length:F2}s");

                    activeGraph = PlayableGraph.Create("Variety4K_" + sp.cid);
                    activeGraph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                    var output = AnimationPlayableOutput.Create(activeGraph, "Anim", anim);
                    var playable = AnimationClipPlayable.Create(activeGraph, clip);
                    playable.SetApplyFootIK(true);
                    output.SetSourcePlayable(playable);
                    activeGraph.Play();
                    playable.SetTime(0.05f);
                    activeGraph.Evaluate(0f);

                    var hips = anim.GetBoneTransform(HumanBodyBones.Hips);
                    if (hips)
                    {
                        Vector3 d = hips.position - sp.stand;
                        activeActor.transform.position = new Vector3(sp.stand.x - d.x, sp.stand.y, sp.stand.z - d.z);
                    }

                    var drv = activeActor.GetComponent<PrismExpressionAndMouthDriver>();
                    ApplyPerCharaPhotoFace(drv, table, sp.cid, sp.faceId);
                    Gate("SyncConstraintsAndSkin", activeActor);

                    var clothDriver = activeActor.GetComponent("PrismClothAndColliderDriver");
                    if (clothDriver != null)
                    {
                        var m = clothDriver.GetType().GetMethod("ResetToRestAndWarmup");
                        if (m != null)
                        {
                            var ps = m.GetParameters();
                            if (ps.Length == 2) m.Invoke(clothDriver, new object[] { 24, 1f / 60f });
                            else if (ps.Length == 1) m.Invoke(clothDriver, new object[] { 24 });
                            else if (ps.Length == 0) m.Invoke(clothDriver, null);
                        }
                    }

                    AlignDropShadowUnderFeet(activeActor, shadowY);
                    globals.ApplyTessellationToAllOwners();

                    Gate("AimCamera", cam, sp.camPos, sp.camAim, sp.fov);
                    Capture4KMSAA4(cam, 2160, 2880, VarietyOutDir, sp.file);
                }

                Debug.Log("[Variety4K] COMPLETE_8_4K_SHOTS");
            }
            finally
            {
                globals.RestoreOfficeMaterials();
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
                ClearActor();
                foreach (var b in bundles.Values) if (b) b.Unload(true);
            }
        }

        const string ArtisticDofOutDir = @"D:\283_World\_review_packs\artistic_dof_4k\raw";

        static void CaptureArtisticDofSSAA(Camera cam, int outW, int outH, float ssaaScale,
            float focusDist, float aperture, float focalLength, string dir, string file)
        {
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
            var prevAAQ = camData ? camData.antialiasingQuality : AntialiasingQuality.Low;
            if (camData)
            {
                camData.renderPostProcessing = true;
                camData.antialiasing = AntialiasingMode.SubpixelMorphologicalAntiAliasing;
                camData.antialiasingQuality = AntialiasingQuality.High;
                camData.requiresDepthTexture = true;
            }

            var volGo = new GameObject("TempArtisticDofVolume") { hideFlags = HideFlags.HideAndDontSave };
            var vol = volGo.AddComponent<Volume>();
            vol.isGlobal = true;
            vol.priority = 1000f;
            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            profile.hideFlags = HideFlags.HideAndDontSave;
            var dof = profile.Add<DepthOfField>(true);
            dof.mode.Override(DepthOfFieldMode.Bokeh);
            dof.focusDistance.Override(Mathf.Max(0.25f, focusDist));
            dof.aperture.Override(aperture);
            dof.focalLength.Override(focalLength);
            dof.bladeCount.Override(7);
            dof.bladeCurvature.Override(1.0f);
            dof.bladeRotation.Override(15f);
            vol.sharedProfile = profile;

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
                    camData.antialiasingQuality = prevAAQ;
                }
                Object.DestroyImmediate(volGo);
                Object.DestroyImmediate(profile);
            }
        }

        public static void BatchRenderArtisticDof4K()
        {
            Directory.CreateDirectory(ArtisticDofOutDir);
            PrismCharacterAssemblerEditor.Benchmark();

            var table = JObject.Parse(File.ReadAllText(TablePath, Encoding.UTF8));
            var globals = Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            var bench = Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            var cam = Camera.main ?? Object.FindFirstObjectByType<Camera>();
            if (!globals || !bench || !cam) throw new InvalidOperationException("Missing benchmark scene objects");

            cam.clearFlags = CameraClearFlags.Skybox;
            globals.selfShadows = false;
            globals.shadowFilter = 2;
            globals.enablePhongTessellation = true;
            globals.skyMode = PrismCharacterGlobalManager.OfficeSkyMode.AnimeProceduralSkybox;
            globals.syncOfficeInterior = true;
            globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
            Object.DestroyImmediate(bench.gameObject);

            float floorTopY = 0f;
            var office = GameObject.Find("DioramaBackground_0001_0101") ?? GameObject.Find("dioramabackground_0001_0101");
            var propBounds = new Dictionary<string, Bounds>(StringComparer.OrdinalIgnoreCase);
            if (office)
            {
                foreach (var mr in office.GetComponentsInChildren<MeshRenderer>(true))
                {
                    propBounds[mr.name] = mr.bounds;
                    if (mr.name.Equals("Office_Living_floormat", StringComparison.OrdinalIgnoreCase))
                        floorTopY = Mathf.Max(floorTopY, mr.bounds.max.y);
                }
                foreach (var kw in new[] { "Pdesk_PC", "Pdesk_pod", "Pdesk_paper", "Pdesk_desk", "Ob_10500_FlowerPot01", "Office_Living_TV", "Office_Living_sofa", "Office_Living_obj01", "Office_Living_obj02", "Office_Living_obj03", "Office_Living_obj04", "Office_Living_obj05" })
                {
                    if (propBounds.TryGetValue(kw, out var b))
                        Debug.Log($"[ArtisticDof4K] Prop {kw}: center={b.center}, size={b.size}");
                }
            }
            float groundY = -0.001f;
            float shadowY = Mathf.Max(groundY, floorTopY) + 0.004f;

            var motionTypes = new Dictionary<int, int>
            {
                {1,1},{2,5},{3,3},{4,6},{5,4},{6,5},{7,3},{8,2},{9,3},{10,1},
                {11,3},{12,2},{13,6},{14,3},{15,2},{16,6},{17,4},{18,6},{19,5},{20,4},
                {21,5},{22,1},{23,1},{24,4},{25,5},{26,5},{27,1},{28,1}
            };

            bool TryPropCenter(string name, Vector3 fallback, out Vector3 center)
            {
                if (propBounds.TryGetValue(name, out var b)) { center = b.center; return true; }
                center = fallback; return false;
            }

            TryPropCenter("Pdesk_pod", new Vector3(1.15f, 0.85f, 2.15f), out var mugCenter);
            TryPropCenter("Pdesk_PC1", new Vector3(0.65f, 0.90f, 2.25f), out var laptopCenter);
            TryPropCenter("Pdesk_paper3", new Vector3(1.45f, 0.84f, 2.20f), out var calCenter);
            TryPropCenter("Pdesk_pod2", new Vector3(-0.08f, 0.88f, 1.35f), out var plantCenter);
            TryPropCenter("Ob_10500_FlowerPot01", new Vector3(-0.55f, 0.85f, -1.60f), out var roseCenter);
            TryPropCenter("Office_Living_obj01", new Vector3(0.75f, 0.55f, -0.85f), out var tableCenter);

            var bundles = new Dictionary<string, AssetBundle>();
            GameObject activeActor = null;
            PlayableGraph activeGraph = default;
            Avatar activeAvatar = null;

            void ClearActor()
            {
                if (activeGraph.IsValid()) activeGraph.Destroy();
                if (activeAvatar) Object.DestroyImmediate(activeAvatar);
                if (activeActor) Object.DestroyImmediate(activeActor);
                activeActor = null; activeAvatar = null;
            }

            // Creative shot spec:
            // focusMode: 0 = focus on idol eyes/face plane (foreground prop blurs!), 1 = focus on foreground prop (rack-focus background idol blurs!)
            var specs = new[]
            {
                // 4 Widescreen 16:9 Cinema Frames (rendered at 4320x2430 -> downsampled to crisp 2880x1620 4K)
                new {
                    file = "C01_DeskBokeh_Hiori_OverLaptop_Day_4K.png",
                    cid = 2, setId = 702002, poseId = 5, faceId = 6,
                    preset = PrismCharacterGlobalManager.LightingPreset.Day,
                    outW = 2880, outH = 1620, fov = 36f, aperture = 3.2f, focalLen = 50f, focusMode = 0,
                    stand = new Vector3(0.35f, groundY, -0.30f), yaw = 22f,
                    camPos = laptopCenter + new Vector3(-0.18f, 0.14f, 0.42f),
                    camAimOffset = new Vector3(-0.12f, -0.10f, 0f)
                },
                new {
                    file = "C02_RoseForeground_Kiriko_Evening_4K.png",
                    cid = 8, setId = 708001, poseId = 3, faceId = 1,
                    preset = PrismCharacterGlobalManager.LightingPreset.Evening,
                    outW = 2880, outH = 1620, fov = 34f, aperture = 3.2f, focalLen = 52f, focusMode = 0,
                    stand = new Vector3(0.82f, groundY, -0.45f), yaw = 164f, // Face reverse-angle camera across rose flowerpot & warm P-desk room!
                    camPos = roseCenter + new Vector3(-0.34f, 0.22f, 0.34f),
                    camAimOffset = new Vector3(-0.08f, -0.06f, 0f)
                },
                new {
                    file = "C03_KitchenDoorway_Nichika_Peek_NightLights_4K.png",
                    cid = 25, setId = 725001, poseId = 6, faceId = 6,
                    preset = PrismCharacterGlobalManager.LightingPreset.NightLightsOn,
                    outW = 2880, outH = 1620, fov = 38f, aperture = 3.2f, focalLen = 48f, focusMode = 0,
                    stand = new Vector3(-0.92f, groundY, -0.35f), yaw = 68f,
                    camPos = new Vector3(1.12f, 1.18f, 0.48f),
                    camAimOffset = new Vector3(0.05f, -0.08f, 0f)
                },
                new {
                    file = "C04_MoonlitLeaves_Mikoto_NightDark_4K.png",
                    cid = 24, setId = 24018, poseId = 1, faceId = 5,
                    preset = PrismCharacterGlobalManager.LightingPreset.NightDark,
                    outW = 2880, outH = 1620, fov = 32f, aperture = 3.2f, focalLen = 54f, focusMode = 0,
                    stand = new Vector3(0.76f, groundY, -0.32f), yaw = -14f,
                    camPos = plantCenter + new Vector3(-0.30f, 0.20f, 0.58f),
                    camAimOffset = new Vector3(-0.08f, -0.06f, 0f)
                },

                // 4 Vertical 3:4 Editorial Portraits (rendered at 3240x4320 -> downsampled to crisp 2160x2880 4K)
                new {
                    file = "C05_CreamyBokeh_Hinana_CloseHeart_Day_4K.png",
                    cid = 23, setId = 23015, poseId = 7, faceId = 2,
                    preset = PrismCharacterGlobalManager.LightingPreset.Day,
                    outW = 2160, outH = 2880, fov = 36f, aperture = 3.8f, focalLen = 38f, focusMode = 0,
                    stand = new Vector3(0.45f, groundY, -0.15f), yaw = 14f,
                    camPos = new Vector3(0.74f, 1.32f, 1.38f),
                    camAimOffset = new Vector3(0f, -0.10f, 0f)
                },
                new {
                    file = "C06_RackFocus_DeskSharp_TenkaBlur_Evening_4K.png",
                    cid = 16, setId = 716001, poseId = 4, faceId = 6,
                    preset = PrismCharacterGlobalManager.LightingPreset.Evening,
                    outW = 2160, outH = 2880, fov = 38f, aperture = 1.6f, focalLen = 58f, focusMode = 1,
                    stand = new Vector3(0.55f, groundY, -0.42f), yaw = 12f,
                    camPos = mugCenter + new Vector3(0.18f, 0.22f, 0.56f),
                    camAimOffset = new Vector3(-0.06f, -0.14f, 0f)
                },
                new {
                    file = "C07_HighAngle_Chiyoko_Energetic_NightLights_4K.png",
                    cid = 10, setId = 710003, poseId = 2, faceId = 2,
                    preset = PrismCharacterGlobalManager.LightingPreset.NightLightsOn,
                    outW = 2160, outH = 2880, fov = 46f, aperture = 2.8f, focalLen = 42f, focusMode = 0,
                    stand = new Vector3(0.45f, groundY, -0.05f), yaw = 12f,
                    camPos = new Vector3(0.95f, 1.88f, 1.56f),
                    camAimOffset = new Vector3(0f, -0.32f, 0f)
                },
                new {
                    file = "C08_SideLow_Koito_Moonlit_NightDark_4K.png",
                    cid = 22, setId = 22004, poseId = 3, faceId = 2,
                    preset = PrismCharacterGlobalManager.LightingPreset.NightDark,
                    outW = 2160, outH = 2880, fov = 42f, aperture = 3.0f, focalLen = 44f, focusMode = 0,
                    stand = new Vector3(0.58f, groundY, -0.25f), yaw = -20f,
                    camPos = new Vector3(-0.46f, 1.08f, 1.68f),
                    camAimOffset = new Vector3(0.06f, -0.22f, 0f)
                },
            };

            try
            {
                foreach (var sp in specs)
                {
                    ClearActor();
                    globals.SetPreset(sp.preset);

                    activeActor = PrismCharacterAssemblerEditor.Assemble(sp.cid, sp.setId, null, null, null, null);
                    Quaternion rot = Quaternion.Euler(0f, sp.yaw, 0f);
                    activeActor.transform.SetPositionAndRotation(sp.stand, rot);

                    var dress = activeActor.transform.GetChild(0);
                    var anim = dress.GetComponent<Animator>();
                    activeAvatar = (Avatar)Gate("BuildPrismHumanoidAvatar", dress.gameObject);
                    anim.avatar = activeAvatar;
                    anim.applyRootMotion = false;
                    anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;

                    int mt = motionTypes.TryGetValue(sp.cid, out var mtv) ? mtv : (int)table["characterMotionTypes"][sp.cid.ToString()];
                    string poseBucket = sp.poseId >= 100 ? "00" : $"{mt:00}";
                    string hash = (string)table["poses"][poseBucket][sp.poseId.ToString()];
                    var b = LoadBundle(hash, bundles);
                    var clip = b.LoadAllAssets<AnimationClip>().First();

                    activeGraph = PlayableGraph.Create("ArtisticDof_" + sp.cid);
                    activeGraph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                    var output = AnimationPlayableOutput.Create(activeGraph, "Anim", anim);
                    var playable = AnimationClipPlayable.Create(activeGraph, clip);
                    playable.SetApplyFootIK(true);
                    output.SetSourcePlayable(playable);
                    activeGraph.Play();
                    playable.SetTime(0.05f);
                    activeGraph.Evaluate(0f);

                    var hips = anim.GetBoneTransform(HumanBodyBones.Hips);
                    if (hips)
                    {
                        Vector3 d = hips.position - sp.stand;
                        activeActor.transform.position = new Vector3(sp.stand.x - d.x, sp.stand.y, sp.stand.z - d.z);
                    }

                    var drv = activeActor.GetComponent<PrismExpressionAndMouthDriver>();
                    ApplyPerCharaPhotoFace(drv, table, sp.cid, sp.faceId);
                    Gate("SyncConstraintsAndSkin", activeActor);

                    var clothDriver = activeActor.GetComponent("PrismClothAndColliderDriver");
                    if (clothDriver != null)
                    {
                        var m = clothDriver.GetType().GetMethod("ResetToRestAndWarmup");
                        if (m != null)
                        {
                            var ps = m.GetParameters();
                            if (ps.Length == 2) m.Invoke(clothDriver, new object[] { 24, 1f / 60f });
                            else if (ps.Length == 1) m.Invoke(clothDriver, new object[] { 24 });
                            else if (ps.Length == 0) m.Invoke(clothDriver, null);
                        }
                    }

                    AlignDropShadowUnderFeet(activeActor, shadowY);
                    globals.ApplyTessellationToAllOwners();

                    var headBone = anim.GetBoneTransform(HumanBodyBones.Head);
                    Vector3 headP = headBone ? headBone.position : (sp.stand + Vector3.up * 1.42f);
                    // Lock focus onto the front face/eye plane (+0.09m forward) rather than the skull pivot so eyes & bangs stay tack-sharp
                    Vector3 faceFocusP = headP + activeActor.transform.forward * 0.09f;
                    Vector3 aimPt = headP + sp.camAimOffset;
                    float focusDist = sp.focusMode == 1
                        ? Vector3.Distance(sp.camPos, mugCenter)
                        : Vector3.Distance(sp.camPos, faceFocusP);

                    Debug.Log($"[ArtisticDof4K] {sp.file}: cam={sp.camPos}, head={headP}, focusDist={focusDist:F2}m, f/{sp.aperture:F1}, {sp.focalLen}mm");
                    Gate("AimCamera", cam, sp.camPos, aimPt, sp.fov);
                    CaptureArtisticDofSSAA(cam, sp.outW, sp.outH, 1.5f, focusDist, sp.aperture, sp.focalLen, ArtisticDofOutDir, sp.file);
                }

                Debug.Log("[ArtisticDof4K] COMPLETE_8_SHOTS");
            }
            finally
            {
                globals.RestoreOfficeMaterials();
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
                ClearActor();
                foreach (var b in bundles.Values) if (b) b.Unload(true);
            }
        }

        const string Mega20OutDir = @"D:\283_World\_review_packs\mega_20_showcase_4k\raw";

        static void CaptureSharpSSAA4K(Camera cam, int outW, int outH, float ssaaScale, string dir, string file, bool useSmaa = false, bool enablePostProcess = false)
        {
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
            var prevAAQ = camData ? camData.antialiasingQuality : AntialiasingQuality.Low;
            if (camData)
            {
                camData.renderPostProcessing = useSmaa || enablePostProcess;
                camData.antialiasing = useSmaa ? AntialiasingMode.SubpixelMorphologicalAntiAliasing : AntialiasingMode.None;
                camData.antialiasingQuality = AntialiasingQuality.High;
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
                    camData.antialiasingQuality = prevAAQ;
                }
            }
        }

        public static void BatchRenderMega20Pack4K()
        {
            Directory.CreateDirectory(Mega20OutDir);
            PrismCharacterAssemblerEditor.Benchmark();

            var table = JObject.Parse(File.ReadAllText(TablePath, Encoding.UTF8));
            var globals = Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            var bench = Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            var cam = Camera.main ?? Object.FindFirstObjectByType<Camera>();
            if (!globals || !bench || !cam) throw new InvalidOperationException("Missing benchmark scene objects");

            cam.clearFlags = CameraClearFlags.Skybox;
            globals.selfShadows = false;
            globals.shadowFilter = 2;
            globals.enablePhongTessellation = true;
            globals.skyMode = PrismCharacterGlobalManager.OfficeSkyMode.AnimeProceduralSkybox;
            globals.syncOfficeInterior = true;
            globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
            Object.DestroyImmediate(bench.gameObject);

            float floorTopY = 0f;
            var office = GameObject.Find("DioramaBackground_0001_0101") ?? GameObject.Find("dioramabackground_0001_0101");
            var propBounds = new Dictionary<string, Bounds>(StringComparer.OrdinalIgnoreCase);
            if (office)
            {
                foreach (var mr in office.GetComponentsInChildren<MeshRenderer>(true))
                {
                    propBounds[mr.name] = mr.bounds;
                    if (mr.name.Equals("Office_Living_floormat", StringComparison.OrdinalIgnoreCase))
                        floorTopY = Mathf.Max(floorTopY, mr.bounds.max.y);
                }
            }
            float groundY = -0.001f;
            float shadowY = Mathf.Max(groundY, floorTopY) + 0.004f;

            Vector3 PropC(string n, Vector3 fb) => propBounds.TryGetValue(n, out var b) ? b.center : fb;
            Vector3 laptopC = PropC("Pdesk_PC1", new Vector3(0.65f, 0.90f, 2.25f));
            Vector3 mugC = PropC("Pdesk_pod", new Vector3(1.15f, 0.85f, 2.15f));
            Vector3 roseC = PropC("Ob_10500_FlowerPot01", new Vector3(1.91f, 1.03f, -2.91f));

            var motionTypes = new Dictionary<int, int>
            {
                {1,1},{2,5},{3,3},{4,6},{5,4},{6,5},{7,3},{8,2},{9,3},{10,1},
                {11,3},{12,2},{13,6},{14,3},{15,2},{16,6},{17,4},{18,6},{19,5},{20,4},
                {21,5},{22,1},{23,1},{24,4},{25,5},{26,5},{27,1},{28,1}
            };

            // 20 bold, 100% tack-sharp compositions (10 widescreen 16:9 + 10 portrait 3:4):
            // high-angle bird's-eye, worm's-eye low-angle, Dutch tilts, over-the-desk laptop/mug framing, partition peek, corridor reverse, kitchen doorway, macro close-up
            var specs = new[]
            {
                // --- 10 Widescreen 16:9 (2880x1620) ---
                new { file="M01_Mano_OverDesk_HighWide_Day_4K.png", cid=1, setId=1010, fbCid=1, fbSet=1010, poseId=2, faceId=2,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day, outW=2880, outH=1620, fov=48f, roll=0f,
                      stand=new Vector3(0.42f, groundY, -0.25f), yaw=12f,
                      camPos=laptopC + new Vector3(-0.22f, 0.34f, 0.56f), aimOff=new Vector3(0.02f, -0.28f, 0f) },

                new { file="M02_Kiriko_ReverseRoom_Evening_4K.png", cid=8, setId=708001, fbCid=8, fbSet=708001, poseId=3, faceId=1,
                      preset=PrismCharacterGlobalManager.LightingPreset.Evening, outW=2880, outH=1620, fov=46f, roll=0f,
                      stand=new Vector3(0.75f, groundY, -0.30f), yaw=162f,
                      camPos=roseC + new Vector3(-0.32f, 0.28f, 0.42f), aimOff=new Vector3(-0.08f, -0.22f, 0f) },

                new { file="M03_Nichika_SofaPeekKitchen_NightLights_4K.png", cid=25, setId=725001, fbCid=25, fbSet=725001, poseId=6, faceId=6,
                      preset=PrismCharacterGlobalManager.LightingPreset.NightLightsOn, outW=2880, outH=1620, fov=44f, roll=0f,
                      stand=new Vector3(-0.90f, groundY, -0.34f), yaw=70f,
                      camPos=new Vector3(1.18f, 1.24f, 0.52f), aimOff=new Vector3(0.05f, -0.20f, 0f) },

                new { file="M04_Mikoto_WormsEye_Dino_NightDark_4K.png", cid=24, setId=24018, fbCid=24, fbSet=24018, poseId=1, faceId=5,
                      preset=PrismCharacterGlobalManager.LightingPreset.NightDark, outW=2880, outH=1620, fov=54f, roll=-6f,
                      stand=new Vector3(0.60f, groundY, -0.18f), yaw=-10f,
                      camPos=new Vector3(0.18f, 0.32f, 1.22f), aimOff=new Vector3(0f, -0.18f, 0f) },

                new { file="M05_Luca_DutchLow_NightLights_4K.png", cid=26, setId=726001, fbCid=26, fbSet=726001, poseId=5, faceId=5,
                      preset=PrismCharacterGlobalManager.LightingPreset.NightLightsOn, outW=2880, outH=1620, fov=48f, roll=13f,
                      stand=new Vector3(0.45f, groundY, -0.15f), yaw=-18f,
                      camPos=new Vector3(1.18f, 0.52f, 1.28f), aimOff=new Vector3(0f, -0.24f, 0f) },

                new { file="M06_Hiori_PartitionPeek_Day_4K.png", cid=2, setId=702002, fbCid=2, fbSet=702002, poseId=1, faceId=6,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day, outW=2880, outH=1620, fov=45f, roll=0f,
                      stand=new Vector3(0.55f, groundY, -0.28f), yaw=24f,
                      camPos=new Vector3(-0.38f, 1.22f, 1.68f), aimOff=new Vector3(0.04f, -0.20f, 0f) },

                new { file="M07_Kaho_BirdsEye_CeilingHigh_Day_4K.png", cid=9, setId=709001, fbCid=9, fbSet=709001, poseId=6, faceId=1,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day, outW=2880, outH=1620, fov=56f, roll=0f,
                      stand=new Vector3(0.50f, groundY, -0.10f), yaw=10f,
                      camPos=new Vector3(1.15f, 2.26f, 1.48f), aimOff=new Vector3(0f, -0.45f, 0f) },

                new { file="M08_Hana_WideClose_SunsetWindow_Evening_4K.png", cid=27, setId=227011, fbCid=27, fbSet=227011, poseId=4, faceId=6,
                      preset=PrismCharacterGlobalManager.LightingPreset.Evening, outW=2880, outH=1620, fov=64f, roll=-9f,
                      stand=new Vector3(0.55f, groundY, -0.12f), yaw=16f,
                      camPos=new Vector3(0.22f, 0.82f, 1.02f), aimOff=new Vector3(0.02f, -0.14f, 0f) },

                new { file="M09_Tenka_KitchenSide_Heart_Evening_4K.png", cid=16, setId=716001, fbCid=16, fbSet=716001, poseId=7, faceId=2,
                      preset=PrismCharacterGlobalManager.LightingPreset.Evening, outW=2880, outH=1620, fov=50f, roll=0f,
                      stand=new Vector3(-0.76f, groundY, -0.28f), yaw=78f,
                      camPos=new Vector3(1.42f, 1.56f, -1.05f), aimOff=new Vector3(0f, -0.32f, 0f) },

                new { file="M10_Toru_WideRoom_MoonlitBridal_NightDark_4K.png", cid=20, setId=20029, fbCid=20, fbSet=20029, poseId=5, faceId=8,
                      preset=PrismCharacterGlobalManager.LightingPreset.NightDark, outW=2880, outH=1620, fov=58f, roll=0f,
                      stand=new Vector3(0.48f, groundY, -0.25f), yaw=14f,
                      camPos=new Vector3(-0.85f, 1.65f, 1.85f), aimOff=new Vector3(0.08f, -0.36f, 0f) },

                // --- 10 Portrait 3:4 (2160x2880) ---
                new { file="M11_Fuyuko_High45_MaidHeart_Day_4K.png", cid=18, setId=18054, fbCid=18, fbSet=18054, poseId=7, faceId=6,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day, outW=2160, outH=2880, fov=50f, roll=0f,
                      stand=new Vector3(0.45f, groundY, -0.15f), yaw=8f,
                      camPos=new Vector3(0.75f, 2.08f, 1.38f), aimOff=new Vector3(0f, -0.56f, 0f) },

                new { file="M12_Mamimi_FloorWormsEye_Dutch_Evening_4K.png", cid=5, setId=705003, fbCid=5, fbSet=705003, poseId=3, faceId=5,
                      preset=PrismCharacterGlobalManager.LightingPreset.Evening, outW=2160, outH=2880, fov=50f, roll=-10f,
                      stand=new Vector3(-0.76f, groundY, -0.30f), yaw=82f,
                      camPos=new Vector3(0.98f, 0.28f, 0.24f), aimOff=new Vector3(0f, -0.28f, 0f) },

                new { file="M13_Hinana_CloseHeart_Crisp_Day_4K.png", cid=23, setId=23015, fbCid=23, fbSet=23015, poseId=2, faceId=2,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day, outW=2160, outH=2880, fov=32f, roll=4f,
                      stand=new Vector3(0.45f, groundY, -0.15f), yaw=14f,
                      camPos=new Vector3(0.78f, 1.32f, 1.35f), aimOff=new Vector3(0f, -0.14f, 0f) },

                new { file="M14_Chiyoko_OverFlowerVase_NightLights_4K.png", cid=10, setId=710003, fbCid=10, fbSet=710003, poseId=6, faceId=2,
                      preset=PrismCharacterGlobalManager.LightingPreset.NightLightsOn, outW=2160, outH=2880, fov=48f, roll=0f,
                      stand=new Vector3(0.42f, groundY, -0.05f), yaw=10f,
                      camPos=new Vector3(0.95f, 1.88f, 1.56f), aimOff=new Vector3(0f, -0.42f, 0f) },

                new { file="M15_Koito_MoonCenter_LowHero_NightDark_4K.png", cid=22, setId=22004, fbCid=22, fbSet=22004, poseId=4, faceId=7,
                      preset=PrismCharacterGlobalManager.LightingPreset.NightDark, outW=2160, outH=2880, fov=50f, roll=0f,
                      stand=new Vector3(0.50f, groundY, -0.18f), yaw=4f,
                      camPos=new Vector3(0.55f, 0.56f, 1.48f), aimOff=new Vector3(0f, -0.30f, 0f) },

                new { file="M16_Rinze_FridgeFrame_SummerB_Day_4K.png", cid=12, setId=712001, fbCid=12, fbSet=712001, poseId=101, faceId=4,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day, outW=2160, outH=2880, fov=46f, roll=0f,
                      stand=new Vector3(-0.78f, groundY, -0.32f), yaw=84f,
                      camPos=new Vector3(1.65f, 1.02f, 0.35f), aimOff=new Vector3(0f, -0.38f, 0f) },

                new { file="M17_Haruki_LowDutch_SummerC_Evening_4K.png", cid=28, setId=728001, fbCid=28, fbSet=728001, poseId=102, faceId=2,
                      preset=PrismCharacterGlobalManager.LightingPreset.Evening, outW=2160, outH=2880, fov=52f, roll=11f,
                      stand=new Vector3(0.46f, groundY, -0.12f), yaw=-12f,
                      camPos=new Vector3(-0.12f, 0.48f, 1.48f), aimOff=new Vector3(0.02f, -0.28f, 0f) },

                new { file="M18_Meguru_HighDiagonal_Peace_Day_4K.png", cid=3, setId=3001, fbCid=3, fbSet=3001, poseId=4, faceId=6,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day, outW=2160, outH=2880, fov=48f, roll=-7f,
                      stand=new Vector3(0.48f, groundY, -0.18f), yaw=-18f,
                      camPos=new Vector3(-0.35f, 1.98f, 1.48f), aimOff=new Vector3(0.04f, -0.48f, 0f) },

                new { file="M19_Asahi_KitchenLow_Energetic_NightLights_4K.png", cid=17, setId=717003, fbCid=18, fbSet=718001, poseId=2, faceId=8,
                      preset=PrismCharacterGlobalManager.LightingPreset.NightLightsOn, outW=2160, outH=2880, fov=50f, roll=0f,
                      stand=new Vector3(-0.78f, groundY, -0.32f), yaw=80f,
                      camPos=new Vector3(1.55f, 0.62f, -0.82f), aimOff=new Vector3(0f, -0.30f, 0f) },

                new { file="M20_Hana_OverMugDesk_MoonWindow_NightDark_4K.png", cid=27, setId=727003, fbCid=27, fbSet=727003, poseId=3, faceId=1,
                      preset=PrismCharacterGlobalManager.LightingPreset.NightDark, outW=2160, outH=2880, fov=42f, roll=0f,
                      stand=new Vector3(0.46f, groundY, -0.32f), yaw=10f,
                      camPos=mugC + new Vector3(0.16f, 0.24f, 0.58f), aimOff=new Vector3(-0.04f, -0.18f, 0f) },
            };

            var bundles = new Dictionary<string, AssetBundle>();
            GameObject activeActor = null;
            PlayableGraph activeGraph = default;
            Avatar activeAvatar = null;

            void ClearActor()
            {
                if (activeGraph.IsValid()) activeGraph.Destroy();
                if (activeAvatar) Object.DestroyImmediate(activeAvatar);
                if (activeActor) Object.DestroyImmediate(activeActor);
                activeActor = null; activeAvatar = null;
            }

            try
            {
                foreach (var sp in specs)
                {
                    ClearActor();
                    globals.SetPreset(sp.preset);

                    int useCid = sp.cid, useSet = sp.setId;
                    try
                    {
                        activeActor = PrismCharacterAssemblerEditor.Assemble(useCid, useSet, null, null, null, null);
                    }
                    catch (Exception ex)
                    {
                        Debug.LogWarning($"[Mega20_4K] Assemble failed for cid={useCid} set={useSet} ({ex.Message}); using fallback cid={sp.fbCid} set={sp.fbSet}");
                        if (activeActor) Object.DestroyImmediate(activeActor);
                        useCid = sp.fbCid; useSet = sp.fbSet;
                        activeActor = PrismCharacterAssemblerEditor.Assemble(useCid, useSet, null, null, null, null);
                    }

                    Quaternion rot = Quaternion.Euler(0f, sp.yaw, 0f);
                    activeActor.transform.SetPositionAndRotation(sp.stand, rot);

                    var dress = activeActor.transform.GetChild(0);
                    var anim = dress.GetComponent<Animator>();
                    activeAvatar = (Avatar)Gate("BuildPrismHumanoidAvatar", dress.gameObject);
                    anim.avatar = activeAvatar;
                    anim.applyRootMotion = false;
                    anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;

                    int mt = motionTypes.TryGetValue(useCid, out var mtv) ? mtv : (int)table["characterMotionTypes"][useCid.ToString()];
                    string poseBucket = sp.poseId >= 100 ? "00" : $"{mt:00}";
                    string hash = (string)table["poses"][poseBucket][sp.poseId.ToString()];
                    var b = LoadBundle(hash, bundles);
                    var clip = b.LoadAllAssets<AnimationClip>().First();

                    activeGraph = PlayableGraph.Create("Mega20_" + useCid);
                    activeGraph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                    var output = AnimationPlayableOutput.Create(activeGraph, "Anim", anim);
                    var playable = AnimationClipPlayable.Create(activeGraph, clip);
                    playable.SetApplyFootIK(true);
                    output.SetSourcePlayable(playable);
                    activeGraph.Play();
                    playable.SetTime(0.05f);
                    activeGraph.Evaluate(0f);

                    var hips = anim.GetBoneTransform(HumanBodyBones.Hips);
                    if (hips)
                    {
                        Vector3 d = hips.position - sp.stand;
                        activeActor.transform.position = new Vector3(sp.stand.x - d.x, sp.stand.y, sp.stand.z - d.z);
                    }

                    var drv = activeActor.GetComponent<PrismExpressionAndMouthDriver>();
                    ApplyPerCharaPhotoFace(drv, table, useCid, sp.faceId);
                    Gate("SyncConstraintsAndSkin", activeActor);

                    var clothDriver = activeActor.GetComponent("PrismClothAndColliderDriver");
                    if (clothDriver != null)
                    {
                        var m = clothDriver.GetType().GetMethod("ResetToRestAndWarmup");
                        if (m != null)
                        {
                            var ps = m.GetParameters();
                            if (ps.Length == 2) m.Invoke(clothDriver, new object[] { 24, 1f / 60f });
                            else if (ps.Length == 1) m.Invoke(clothDriver, new object[] { 24 });
                            else if (ps.Length == 0) m.Invoke(clothDriver, null);
                        }
                    }

                    AlignDropShadowUnderFeet(activeActor, shadowY);
                    globals.ApplyTessellationToAllOwners();

                    var headBone = anim.GetBoneTransform(HumanBodyBones.Head);
                    Vector3 headP = headBone ? headBone.position : (sp.stand + Vector3.up * 1.42f);
                    Vector3 aimPt = headP + sp.aimOff;

                    Gate("AimCamera", cam, sp.camPos, aimPt, sp.fov);
                    if (Mathf.Abs(sp.roll) > 0.01f)
                        cam.transform.Rotate(0f, 0f, sp.roll, Space.Self);

                    CaptureSharpSSAA4K(cam, sp.outW, sp.outH, 1.5f, Mega20OutDir, sp.file);
                    Debug.Log($"[Mega20_4K] Rendered {sp.file}");
                }

                Debug.Log("[Mega20_4K] COMPLETE_20_4K_SHOTS");
            }
            finally
            {
                globals.RestoreOfficeMaterials();
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
                ClearActor();
                foreach (var b in bundles.Values) if (b) b.Unload(true);
            }
        }

        const string Random40OutDir = @"D:\283_World\_review_packs\random_40_4k\raw";

        public static void BatchRenderRandom40Pack4K()
        {
            Directory.CreateDirectory(Random40OutDir);
            PrismCharacterAssemblerEditor.Benchmark();

            var table = JObject.Parse(File.ReadAllText(TablePath, Encoding.UTF8));
            var globals = Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            var bench = Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            var cam = Camera.main ?? Object.FindFirstObjectByType<Camera>();
            if (!globals || !bench || !cam) throw new InvalidOperationException("Missing benchmark scene objects");

            cam.clearFlags = CameraClearFlags.Skybox;
            globals.selfShadows = false;
            globals.shadowFilter = 2;
            globals.enablePhongTessellation = true;
            globals.skyMode = PrismCharacterGlobalManager.OfficeSkyMode.AnimeProceduralSkybox;
            globals.syncOfficeInterior = true;
            globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
            Object.DestroyImmediate(bench.gameObject);

            float floorTopY = 0f;
            var office = GameObject.Find("DioramaBackground_0001_0101") ?? GameObject.Find("dioramabackground_0001_0101");
            var propBounds = new Dictionary<string, Bounds>(StringComparer.OrdinalIgnoreCase);
            if (office)
            {
                foreach (var mr in office.GetComponentsInChildren<MeshRenderer>(true))
                {
                    propBounds[mr.name] = mr.bounds;
                    if (mr.name.Equals("Office_Living_floormat", StringComparison.OrdinalIgnoreCase))
                        floorTopY = Mathf.Max(floorTopY, mr.bounds.max.y);
                }
            }
            float groundY = -0.001f;
            float shadowY = Mathf.Max(groundY, floorTopY) + 0.004f;

            Vector3 PropC(string n, Vector3 fb) => propBounds.TryGetValue(n, out var b) ? b.center : fb;
            Vector3 laptopC = PropC("Pdesk_PC1", new Vector3(0.65f, 0.90f, 2.25f));
            Vector3 mugC = PropC("Pdesk_pod", new Vector3(1.15f, 0.85f, 2.15f));
            Vector3 roseC = PropC("Ob_10500_FlowerPot01", new Vector3(1.91f, 1.03f, -2.91f));

            var motionTypes = new Dictionary<int, int>
            {
                {1,1},{2,5},{3,3},{4,6},{5,4},{6,5},{7,3},{8,2},{9,3},{10,1},
                {11,3},{12,2},{13,6},{14,3},{15,2},{16,6},{17,4},{18,6},{19,5},{20,4},
                {21,5},{22,1},{23,1},{24,4},{25,5},{26,5},{27,1},{28,1}
            };

            // 40 validated non-repeating outfits across 27 valid idols (20 widescreen 16:9 + 20 portrait 3:4), 1.5x SSAA -> 4K, DOF OFF
            var specs = new[]
            {
                // --- 20 Widescreen 16:9 (2880x1620) ---
                new { file="R01_Madoka_21prsd_OverLaptop_Day.png", cid=21, setId=221018, dress="m_dress_2343_21prsd_00", poseId=5, faceId=5,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day, outW=2880, outH=1620, fov=46f, roll=0f,
                      stand=new Vector3(0.42f, groundY, -0.25f), yaw=12f,
                      camPos=laptopC + new Vector3(-0.22f, 0.34f, 0.56f), aimOff=new Vector3(0.02f, -0.28f, 0f) },

                new { file="R02_Juri_slrmzg_ReverseRose_Evening.png", cid=11, setId=11016, dress="m_dress_0715_slrmzg_00", poseId=3, faceId=2,
                      preset=PrismCharacterGlobalManager.LightingPreset.Evening, outW=2880, outH=1620, fov=46f, roll=0f,
                      stand=new Vector3(0.75f, groundY, -0.30f), yaw=162f,
                      camPos=roseC + new Vector3(-0.32f, 0.28f, 0.42f), aimOff=new Vector3(-0.08f, -0.22f, 0f) },

                new { file="R03_Yuika_07opmd_SofaKitchen_NightLights.png", cid=7, setId=7004, dress="m_dress_2137_07opmd_00", poseId=6, faceId=6,
                      preset=PrismCharacterGlobalManager.LightingPreset.NightLightsOn, outW=2880, outH=1620, fov=44f, roll=0f,
                      stand=new Vector3(-0.88f, groundY, -0.34f), yaw=70f,
                      camPos=new Vector3(1.18f, 1.24f, 0.52f), aimOff=new Vector3(0.05f, -0.20f, 0f) },

                new { file="R04_Hinana_23snfw_WormsEye_NightDark.png", cid=23, setId=23001, dress="m_dress_0156_23snfw_00", poseId=2, faceId=2,
                      preset=PrismCharacterGlobalManager.LightingPreset.NightDark, outW=2880, outH=1620, fov=54f, roll=-6f,
                      stand=new Vector3(0.28f, groundY, -0.20f), yaw=14f,
                      camPos=new Vector3(1.02f, 0.34f, 1.18f), aimOff=new Vector3(0f, -0.20f, 0f) },

                new { file="R05_Fuyuko_18usgn_DutchLow_NightLights.png", cid=18, setId=318013, dress="m_dress_2622_18usgn_00", poseId=1, faceId=2,
                      preset=PrismCharacterGlobalManager.LightingPreset.NightLightsOn, outW=2880, outH=1620, fov=48f, roll=12f,
                      stand=new Vector3(0.45f, groundY, -0.15f), yaw=8f,
                      camPos=new Vector3(1.12f, 0.52f, 1.28f), aimOff=new Vector3(0f, -0.24f, 0f) },

                new { file="R06_Koito_22ncns_PartitionPeek_Day.png", cid=22, setId=222006, dress="m_dress_0678_22ncns_00", poseId=4, faceId=7,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day, outW=2880, outH=1620, fov=45f, roll=0f,
                      stand=new Vector3(0.55f, groundY, -0.28f), yaw=24f,
                      camPos=new Vector3(-0.38f, 1.22f, 1.68f), aimOff=new Vector3(0.04f, -0.20f, 0f) },

                new { file="R07_Haruki_28prsd_BirdsEye_Day.png", cid=28, setId=228016, dress="m_dress_2322_28prsd_00", poseId=5, faceId=2,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day, outW=2880, outH=1620, fov=54f, roll=0f,
                      stand=new Vector3(0.50f, groundY, -0.14f), yaw=12f,
                      camPos=new Vector3(1.12f, 1.88f, 1.46f), aimOff=new Vector3(0f, -0.38f, 0f) },

                new { file="R08_Chiyuki_16scfl_WideClose_Evening.png", cid=16, setId=316010, dress="m_dress_2473_16scfl_00", poseId=1, faceId=2,
                      preset=PrismCharacterGlobalManager.LightingPreset.Evening, outW=2880, outH=1620, fov=62f, roll=-8f,
                      stand=new Vector3(0.55f, groundY, -0.12f), yaw=16f,
                      camPos=new Vector3(0.22f, 0.84f, 1.04f), aimOff=new Vector3(0.02f, -0.14f, 0f) },

                new { file="R09_Rinze_12anpr_KitchenHigh_Evening.png", cid=12, setId=12050, dress="m_dress_2545_12anpr_00", poseId=3, faceId=4,
                      preset=PrismCharacterGlobalManager.LightingPreset.Evening, outW=2880, outH=1620, fov=50f, roll=0f,
                      stand=new Vector3(-0.76f, groundY, -0.28f), yaw=78f,
                      camPos=new Vector3(1.42f, 1.56f, -1.05f), aimOff=new Vector3(0f, -0.32f, 0f) },

                new { file="R10_Kogane_kmtsbl_WideRoom_NightDark.png", cid=4, setId=4053, dress="m_dress_2612_kmtsbl_00", poseId=100, faceId=6,
                      preset=PrismCharacterGlobalManager.LightingPreset.NightDark, outW=2880, outH=1620, fov=58f, roll=0f,
                      stand=new Vector3(0.48f, groundY, -0.25f), yaw=14f,
                      camPos=new Vector3(-0.85f, 1.65f, 1.85f), aimOff=new Vector3(0.08f, -0.36f, 0f) },

                new { file="R11_Tenka_seveno_OverMugDesk_Day.png", cid=15, setId=15012, dress="m_dress_0585_seveno_00", poseId=2, faceId=7,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day, outW=2880, outH=1620, fov=44f, roll=0f,
                      stand=new Vector3(0.54f, groundY, -0.25f), yaw=10f,
                      camPos=mugC + new Vector3(-0.34f, 0.34f, 0.52f), aimOff=new Vector3(-0.02f, -0.22f, 0f) },

                new { file="R12_Mano_01kiky_CeilingDiagonal_Day.png", cid=1, setId=201016, dress="m_dress_2055_01kiky_00", poseId=4, faceId=2,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day, outW=2880, outH=1620, fov=52f, roll=-6f,
                      stand=new Vector3(0.32f, groundY, -0.14f), yaw=-16f,
                      camPos=new Vector3(-0.62f, 2.08f, 1.44f), aimOff=new Vector3(0.03f, -0.44f, 0f) },

                new { file="R13_Nichika_24mcdg_DutchCounter_NightLights.png", cid=24, setId=24015, dress="m_dress_0704_24mcdg_00", poseId=6, faceId=5,
                      preset=PrismCharacterGlobalManager.LightingPreset.NightLightsOn, outW=2880, outH=1620, fov=48f, roll=9f,
                      stand=new Vector3(-0.78f, groundY, -0.30f), yaw=82f,
                      camPos=new Vector3(1.22f, 0.48f, 0.42f), aimOff=new Vector3(0f, -0.26f, 0f) },

                new { file="R14_Asahi_17spat_SummerC_WideHero_Evening.png", cid=17, setId=17001, dress="m_dress_0144_17spat_00", poseId=102, faceId=6,
                      preset=PrismCharacterGlobalManager.LightingPreset.Evening, outW=2880, outH=1620, fov=48f, roll=4f,
                      stand=new Vector3(0.46f, groundY, -0.18f), yaw=-10f,
                      camPos=new Vector3(0.18f, 0.72f, 1.44f), aimOff=new Vector3(0.02f, -0.24f, 0f) },

                new { file="R15_Hana_27syou_MoonCenterLow_NightDark.png", cid=27, setId=27001, dress="m_dress_0680_27syou_00", poseId=3, faceId=1,
                      preset=PrismCharacterGlobalManager.LightingPreset.NightDark, outW=2880, outH=1620, fov=52f, roll=0f,
                      stand=new Vector3(0.66f, groundY, -0.24f), yaw=6f,
                      camPos=new Vector3(0.10f, 0.50f, 1.54f), aimOff=new Vector3(0f, -0.28f, 0f) },

                new { file="R16_Meguru_shytny_CorridorDepth_Day.png", cid=3, setId=3053, dress="m_dress_2609_shytny_00", poseId=2, faceId=6,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day, outW=2880, outH=1620, fov=44f, roll=0f,
                      stand=new Vector3(-0.74f, groundY, -0.28f), yaw=84f,
                      camPos=new Vector3(1.68f, 1.12f, 0.28f), aimOff=new Vector3(0f, -0.32f, 0f) },

                new { file="R17_Luca_utkt02_LowDutch_NightLights.png", cid=26, setId=226023, dress="m_dress_2684_utkt02_00", poseId=5, faceId=5,
                      preset=PrismCharacterGlobalManager.LightingPreset.NightLightsOn, outW=2880, outH=1620, fov=50f, roll=-11f,
                      stand=new Vector3(0.32f, groundY, -0.20f), yaw=12f,
                      camPos=new Vector3(1.08f, 0.42f, 1.24f), aimOff=new Vector3(0f, -0.22f, 0f) },

                new { file="R18_Kiriko_08fots_ReverseWarm_Evening.png", cid=8, setId=8005, dress="m_dress_0152_08fots_00", poseId=1, faceId=1,
                      preset=PrismCharacterGlobalManager.LightingPreset.Evening, outW=2880, outH=1620, fov=48f, roll=0f,
                      stand=new Vector3(0.72f, groundY, -0.28f), yaw=158f,
                      camPos=roseC + new Vector3(-0.28f, 0.46f, 0.54f), aimOff=new Vector3(-0.06f, -0.26f, 0f) },

                new { file="R19_Natsuha_axms02_BirdsEyeAngle_NightLights.png", cid=13, setId=13028, dress="m_dress_0710_axms02_00", poseId=6, faceId=2,
                      preset=PrismCharacterGlobalManager.LightingPreset.NightLightsOn, outW=2880, outH=1620, fov=54f, roll=7f,
                      stand=new Vector3(0.46f, groundY, -0.16f), yaw=-14f,
                      camPos=new Vector3(0.95f, 2.22f, 1.38f), aimOff=new Vector3(0f, -0.52f, 0f) },

                new { file="R20_Mikoto_an30c1_MoonWindowWide_NightDark.png", cid=25, setId=425005, dress="m_dress_0664_an30c1_00", poseId=4, faceId=8,
                      preset=PrismCharacterGlobalManager.LightingPreset.NightDark, outW=2880, outH=1620, fov=42f, roll=0f,
                      stand=new Vector3(0.44f, groundY, -0.22f), yaw=8f,
                      camPos=laptopC + new Vector3(-0.14f, 0.28f, 0.64f), aimOff=new Vector3(0.02f, -0.20f, 0f) },

                // --- 20 Portrait 3:4 (2160x2880) ---
                new { file="R21_Sakuya_06gfyu_High45_Day.png", cid=6, setId=306009, dress="m_dress_2670_06gfyu_00", poseId=5, faceId=6,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day, outW=2160, outH=2880, fov=50f, roll=0f,
                      stand=new Vector3(0.45f, groundY, -0.15f), yaw=8f,
                      camPos=new Vector3(0.75f, 2.08f, 1.38f), aimOff=new Vector3(0f, -0.56f, 0f) },

                new { file="R22_Mamimi_05wdsb_FloorWormsEye_Evening.png", cid=5, setId=305002, dress="m_dress_0460_05wdsb_00", poseId=3, faceId=5,
                      preset=PrismCharacterGlobalManager.LightingPreset.Evening, outW=2160, outH=2880, fov=50f, roll=-10f,
                      stand=new Vector3(-0.76f, groundY, -0.30f), yaw=82f,
                      camPos=new Vector3(0.98f, 0.28f, 0.24f), aimOff=new Vector3(0f, -0.28f, 0f) },

                new { file="R23_Mei_8thasy_CloseCrisp_Day.png", cid=19, setId=19036, dress="m_dress_2031_8thasy_00", poseId=2, faceId=6,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day, outW=2160, outH=2880, fov=32f, roll=4f,
                      stand=new Vector3(0.45f, groundY, -0.15f), yaw=14f,
                      camPos=new Vector3(0.78f, 1.32f, 1.35f), aimOff=new Vector3(0f, -0.14f, 0f) },

                new { file="R24_Chiyoko_10anpr_OverFlower_NightLights.png", cid=10, setId=10050, dress="m_dress_2571_10anpr_00", poseId=6, faceId=2,
                      preset=PrismCharacterGlobalManager.LightingPreset.NightLightsOn, outW=2160, outH=2880, fov=48f, roll=0f,
                      stand=new Vector3(0.42f, groundY, -0.05f), yaw=10f,
                      camPos=new Vector3(0.95f, 1.88f, 1.56f), aimOff=new Vector3(0f, -0.42f, 0f) },

                new { file="R25_Kaho_chmspy_MoonCenterLow_NightDark.png", cid=9, setId=209023, dress="m_dress_2257_chmspy_00", poseId=4, faceId=6,
                      preset=PrismCharacterGlobalManager.LightingPreset.NightDark, outW=2160, outH=2880, fov=50f, roll=0f,
                      stand=new Vector3(0.68f, groundY, -0.22f), yaw=4f,
                      camPos=new Vector3(0.18f, 0.56f, 1.48f), aimOff=new Vector3(0f, -0.30f, 0f) },

                new { file="R26_Toru_20bdbj_FridgeFrame_Day.png", cid=20, setId=320003, dress="m_dress_0513_20bdbj_00", poseId=101, faceId=8,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day, outW=2160, outH=2880, fov=46f, roll=0f,
                      stand=new Vector3(-0.78f, groundY, -0.32f), yaw=84f,
                      camPos=new Vector3(1.65f, 1.02f, 0.35f), aimOff=new Vector3(0f, -0.38f, 0f) },

                new { file="R27_Hiori_anwl01_LowDutch_Evening.png", cid=2, setId=2022, dress="m_dress_0893_anwl01_00", poseId=7, faceId=2,
                      preset=PrismCharacterGlobalManager.LightingPreset.Evening, outW=2160, outH=2880, fov=52f, roll=10f,
                      stand=new Vector3(0.32f, groundY, -0.14f), yaw=-12f,
                      camPos=new Vector3(0.98f, 0.46f, 1.42f), aimOff=new Vector3(0f, -0.28f, 0f) },

                new { file="R28_Mano_bd2501_HighDiagonal_Day.png", cid=1, setId=301012, dress="m_dress_2233_bd2501_00", poseId=1, faceId=2,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day, outW=2160, outH=2880, fov=48f, roll=-7f,
                      stand=new Vector3(0.48f, groundY, -0.18f), yaw=-18f,
                      camPos=new Vector3(-0.35f, 1.98f, 1.48f), aimOff=new Vector3(0.04f, -0.48f, 0f) },

                new { file="R29_Yuika_07rdrm_KitchenLow_NightLights.png", cid=7, setId=207005, dress="m_dress_0180_07rdrm_00", poseId=2, faceId=5,
                      preset=PrismCharacterGlobalManager.LightingPreset.NightLightsOn, outW=2160, outH=2880, fov=50f, roll=0f,
                      stand=new Vector3(-0.78f, groundY, -0.32f), yaw=80f,
                      camPos=new Vector3(1.55f, 0.62f, -0.82f), aimOff=new Vector3(0f, -0.30f, 0f) },

                new { file="R30_Chiyuki_intcsy_OverMugDesk_NightDark.png", cid=16, setId=16008, dress="m_dress_0509_intcsy_00", poseId=3, faceId=1,
                      preset=PrismCharacterGlobalManager.LightingPreset.NightDark, outW=2160, outH=2880, fov=42f, roll=0f,
                      stand=new Vector3(0.46f, groundY, -0.32f), yaw=10f,
                      camPos=mugC + new Vector3(0.16f, 0.24f, 0.58f), aimOff=new Vector3(-0.04f, -0.18f, 0f) },

                new { file="R31_Nichika_24wsdr_PartitionPortrait_Day.png", cid=24, setId=324015, dress="m_dress_2784_24wsdr_00", poseId=100, faceId=6,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day, outW=2160, outH=2880, fov=44f, roll=0f,
                      stand=new Vector3(0.54f, groundY, -0.26f), yaw=22f,
                      camPos=new Vector3(-0.28f, 1.24f, 1.62f), aimOff=new Vector3(0.04f, -0.26f, 0f) },

                new { file="R32_Haruki_28anpr_ReversePortrait_Evening.png", cid=28, setId=28048, dress="m_dress_2561_28anpr_00", poseId=6, faceId=4,
                      preset=PrismCharacterGlobalManager.LightingPreset.Evening, outW=2160, outH=2880, fov=46f, roll=0f,
                      stand=new Vector3(0.74f, groundY, -0.30f), yaw=160f,
                      camPos=roseC + new Vector3(-0.30f, 0.34f, 0.46f), aimOff=new Vector3(-0.06f, -0.26f, 0f) },

                new { file="R33_Kiriko_08rsbk_BirdsEyeTop_NightLights.png", cid=8, setId=208004, dress="m_dress_0057_08rsbk_00", poseId=5, faceId=1,
                      preset=PrismCharacterGlobalManager.LightingPreset.NightLightsOn, outW=2160, outH=2880, fov=54f, roll=-5f,
                      stand=new Vector3(0.48f, groundY, -0.14f), yaw=12f,
                      camPos=new Vector3(1.06f, 2.24f, 1.36f), aimOff=new Vector3(0f, -0.54f, 0f) },

                new { file="R34_Fuyuko_anbd18_SummerC_NightDark.png", cid=18, setId=418012, dress="m_dress_2282_anbd18_00", poseId=102, faceId=2,
                      preset=PrismCharacterGlobalManager.LightingPreset.NightDark, outW=2160, outH=2880, fov=48f, roll=4f,
                      stand=new Vector3(0.46f, groundY, -0.18f), yaw=-8f,
                      camPos=new Vector3(0.18f, 0.92f, 1.48f), aimOff=new Vector3(0f, -0.26f, 0f) },

                new { file="R35_Mei_fliwbl_SofaPeek_Day.png", cid=19, setId=19021, dress="m_dress_0683_fliwbl_00", poseId=4, faceId=6,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day, outW=2160, outH=2880, fov=42f, roll=0f,
                      stand=new Vector3(-0.86f, groundY, -0.34f), yaw=74f,
                      camPos=new Vector3(1.16f, 1.28f, 0.56f), aimOff=new Vector3(0.04f, -0.26f, 0f) },

                new { file="R36_Toru_ncsecd_OverLaptopPortrait_Evening.png", cid=20, setId=20033, dress="m_dress_2042_ncsecd_00", poseId=3, faceId=8,
                      preset=PrismCharacterGlobalManager.LightingPreset.Evening, outW=2160, outH=2880, fov=44f, roll=0f,
                      stand=new Vector3(0.42f, groundY, -0.24f), yaw=12f,
                      camPos=laptopC + new Vector3(-0.20f, 0.32f, 0.60f), aimOff=new Vector3(0.02f, -0.28f, 0f) },

                new { file="R37_Meguru_03srus_ClosePeace_NightLights.png", cid=3, setId=3005, dress="m_dress_0127_03srus_00", poseId=2, faceId=6,
                      preset=PrismCharacterGlobalManager.LightingPreset.NightLightsOn, outW=2160, outH=2880, fov=36f, roll=-5f,
                      stand=new Vector3(0.46f, groundY, -0.16f), yaw=-14f,
                      camPos=new Vector3(0.14f, 1.38f, 1.32f), aimOff=new Vector3(0f, -0.18f, 0f) },

                new { file="R38_Juri_11desr_WormsEyeMoon_NightDark.png", cid=11, setId=311010, dress="m_dress_2425_11desr_00", poseId=5, faceId=5,
                      preset=PrismCharacterGlobalManager.LightingPreset.NightDark, outW=2160, outH=2880, fov=52f, roll=8f,
                      stand=new Vector3(0.30f, groundY, -0.20f), yaw=14f,
                      camPos=new Vector3(0.96f, 0.36f, 1.34f), aimOff=new Vector3(0f, -0.24f, 0f) },

                new { file="R39_Natsuha_30ms01_KitchenDoorHigh_Evening.png", cid=13, setId=313005, dress="m_dress_0399_30ms01_00", poseId=7, faceId=2,
                      preset=PrismCharacterGlobalManager.LightingPreset.Evening, outW=2160, outH=2880, fov=48f, roll=0f,
                      stand=new Vector3(-0.76f, groundY, -0.28f), yaw=78f,
                      camPos=new Vector3(1.44f, 1.84f, -0.92f), aimOff=new Vector3(0f, -0.44f, 0f) },

                new { file="R40_Mamimi_05anwh_WideLowHero_NightDark.png", cid=5, setId=405008, dress="m_dress_2262_05anwh_00", poseId=1, faceId=5,
                      preset=PrismCharacterGlobalManager.LightingPreset.NightDark, outW=2160, outH=2880, fov=58f, roll=-9f,
                      stand=new Vector3(0.68f, groundY, -0.18f), yaw=-12f,
                      camPos=new Vector3(0.16f, 0.64f, 1.24f), aimOff=new Vector3(0f, -0.28f, 0f) },
            };

            var bundles = new Dictionary<string, AssetBundle>();
            GameObject activeActor = null;
            PlayableGraph activeGraph = default;
            Avatar activeAvatar = null;

            void ClearActor()
            {
                if (activeGraph.IsValid()) activeGraph.Destroy();
                if (activeAvatar) Object.DestroyImmediate(activeAvatar);
                if (activeActor) Object.DestroyImmediate(activeActor);
                activeActor = null; activeAvatar = null;
            }

            try
            {
                foreach (var sp in specs)
                {
                    if (File.Exists(Path.Combine(Random40OutDir, sp.file))) continue;
                    ClearActor();
                    globals.SetPreset(sp.preset);

                    int useCid = sp.cid, useSet = sp.setId;
                    try
                    {
                        activeActor = PrismCharacterAssemblerEditor.Assemble(useCid, useSet, null, null, null, null);
                    }
                    catch (Exception ex)
                    {
                        Debug.LogWarning($"[Random40_4K] Assemble failed for cid={useCid} set={useSet} dress={sp.dress} ({ex.Message}); using fallback cid=18 set=18054");
                        if (activeActor) Object.DestroyImmediate(activeActor);
                        useCid = 18; useSet = 18054;
                        activeActor = PrismCharacterAssemblerEditor.Assemble(useCid, useSet, null, null, null, null);
                    }

                    Quaternion rot = Quaternion.Euler(0f, sp.yaw, 0f);
                    activeActor.transform.SetPositionAndRotation(sp.stand, rot);

                    var dress = activeActor.transform.GetChild(0);
                    var anim = dress.GetComponent<Animator>();
                    activeAvatar = (Avatar)Gate("BuildPrismHumanoidAvatar", dress.gameObject);
                    anim.avatar = activeAvatar;
                    anim.applyRootMotion = false;
                    anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;

                    int mt = motionTypes.TryGetValue(useCid, out var mtv) ? mtv : (int)table["characterMotionTypes"][useCid.ToString()];
                    string poseBucket = sp.poseId >= 100 ? "00" : $"{mt:00}";
                    string hash = (string)table["poses"][poseBucket][sp.poseId.ToString()];
                    var b = LoadBundle(hash, bundles);
                    var clip = b.LoadAllAssets<AnimationClip>().First();

                    activeGraph = PlayableGraph.Create("Random40_" + useCid);
                    activeGraph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                    var output = AnimationPlayableOutput.Create(activeGraph, "Anim", anim);
                    var playable = AnimationClipPlayable.Create(activeGraph, clip);
                    playable.SetApplyFootIK(true);
                    output.SetSourcePlayable(playable);
                    activeGraph.Play();
                    playable.SetTime(0.05f);
                    activeGraph.Evaluate(0f);

                    var hips = anim.GetBoneTransform(HumanBodyBones.Hips);
                    if (hips)
                    {
                        Vector3 d = hips.position - sp.stand;
                        activeActor.transform.position = new Vector3(sp.stand.x - d.x, sp.stand.y, sp.stand.z - d.z);
                    }

                    var drv = activeActor.GetComponent<PrismExpressionAndMouthDriver>();
                    ApplyPerCharaPhotoFace(drv, table, useCid, sp.faceId);
                    Gate("SyncConstraintsAndSkin", activeActor);

                    var clothDriver = activeActor.GetComponent("PrismClothAndColliderDriver");
                    if (clothDriver != null)
                    {
                        var m = clothDriver.GetType().GetMethod("ResetToRestAndWarmup");
                        if (m != null)
                        {
                            var ps = m.GetParameters();
                            if (ps.Length == 2) m.Invoke(clothDriver, new object[] { 24, 1f / 60f });
                            else if (ps.Length == 1) m.Invoke(clothDriver, new object[] { 24 });
                            else if (ps.Length == 0) m.Invoke(clothDriver, null);
                        }
                    }

                    AlignDropShadowUnderFeet(activeActor, shadowY);
                    globals.ApplyTessellationToAllOwners();

                    var headBone = anim.GetBoneTransform(HumanBodyBones.Head);
                    Vector3 headP = headBone ? headBone.position : (sp.stand + Vector3.up * 1.42f);
                    Vector3 aimPt = headP + sp.aimOff;

                    Gate("AimCamera", cam, sp.camPos, aimPt, sp.fov);
                    if (Mathf.Abs(sp.roll) > 0.01f)
                        cam.transform.Rotate(0f, 0f, sp.roll, Space.Self);

                    CaptureSharpSSAA4K(cam, sp.outW, sp.outH, 1.5f, Random40OutDir, sp.file);
                    Debug.Log($"[Random40_4K] Rendered {sp.file} (cid={useCid} set={useSet} dress={sp.dress})");
                }

                Debug.Log("[Random40_4K] COMPLETE_40_4K_SHOTS");
            }
            finally
            {
                globals.RestoreOfficeMaterials();
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
                ClearActor();
                foreach (var b in bundles.Values) if (b) b.Unload(true);
            }
        }

        const string Stage3OutDir = @"D:\283_World\_review_packs\stage3_verify_4k\raw";

        [MenuItem("PRISM/Render Stage 3 Verification Pack 4K")]
        public static void BatchRenderStage3VerifyPack4K()
        {
            Directory.CreateDirectory(Stage3OutDir);
            PrismCharacterAssemblerEditor.Benchmark();

            var table = JObject.Parse(File.ReadAllText(TablePath, Encoding.UTF8));
            var globals = Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            var bench = Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            var cam = Camera.main ?? Object.FindFirstObjectByType<Camera>();
            if (!globals || !bench || !cam) throw new InvalidOperationException("Missing benchmark scene objects");

            cam.clearFlags = CameraClearFlags.Skybox;
            globals.selfShadows = false;
            globals.shadowFilter = 2;
            globals.enablePhongTessellation = true;
            globals.skyMode = PrismCharacterGlobalManager.OfficeSkyMode.AnimeProceduralSkybox;
            globals.syncOfficeInterior = true;
            globals.SetRimEnvironment(PrismCharacterGlobalManager.RimEnvironmentMode.TightInterior, 1f, 0.85f);
            globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
            Object.DestroyImmediate(bench.gameObject);

            float floorTopY = 0f;
            var office = GameObject.Find("DioramaBackground_0001_0101") ?? GameObject.Find("dioramabackground_0001_0101");
            Bounds sofaBounds = new Bounds(new Vector3(0.15f, 0.40f, -1.05f), new Vector3(1.8f, 0.8f, 0.8f));
            bool foundSofa = false;
            if (office)
            {
                foreach (var mr in office.GetComponentsInChildren<MeshRenderer>(true))
                {
                    if (mr.name.Equals("Office_Living_floormat", StringComparison.OrdinalIgnoreCase))
                        floorTopY = Mathf.Max(floorTopY, mr.bounds.max.y);
                    if (mr.name.ToLowerInvariant().Contains("sofa"))
                    {
                        if (!foundSofa) { sofaBounds = mr.bounds; foundSofa = true; }
                        else sofaBounds.Encapsulate(mr.bounds);
                    }
                }
            }
            float groundY = -0.001f;
            float shadowY = Mathf.Max(groundY, floorTopY) + 0.004f;
            // Place idol right next to the left-wing sofa front cushion (clear of coffee table) so background depth jump is ~0.25-0.45m
            Vector3 tightSofaStand = new Vector3(-0.78f, groundY, -0.58f);

            var motionTypes = new Dictionary<int, int>
            {
                {1,1},{2,5},{3,3},{4,6},{5,4},{6,5},{7,3},{8,2},{9,3},{10,1},
                {11,3},{12,2},{13,6},{14,3},{15,2},{16,6},{17,4},{18,6},{19,5},{20,4},
                {21,5},{22,1},{23,1},{24,4},{25,5},{26,5},{27,1},{28,1}
            };

            // Stage 3 verification shots:
            // 01: 24imcf blackcube cubemap unlock
            // 02: Kiriko birds-eye overhead nose-highlight & limb-overlap rim fix
            // 03 vs 04: Tight sofa DepthRim TightInterior vs OpenOrStage A/B
            // 05/06/07: Black/Red/Blonde AngelRing + Brow-through-bangs + Black stocking sheer
            // 08/09: Gray stocking + Luca sheer pareo Evening
            // 10a/10b/10c: 4x MSAA vs 1.5x SSAA (No SMAA) vs 1.5x SSAA (SMAA High)
            var specs = new[]
            {
                new { file="V01_Nichika_24imcf_BlackcubeUnlock.png", cid=24, setId=324010, poseId=6, faceId=5,
                      preset=PrismCharacterGlobalManager.LightingPreset.NightLightsOn,
                      rim=PrismCharacterGlobalManager.RimEnvironmentMode.TightInterior, aaMode=1,
                      outW=2160, outH=2880, fov=46f, roll=0f,
                      stand=new Vector3(0.32f, groundY, -0.35f), yaw=8f,
                      camPos=new Vector3(0.55f, 0.96f, 1.48f), aimOff=new Vector3(0f, -0.45f, 0f) },

                new { file="V02_Kiriko_08rsbk_BirdsEyeOverhead_NoseFix.png", cid=8, setId=208004, poseId=5, faceId=1,
                      preset=PrismCharacterGlobalManager.LightingPreset.NightLightsOn,
                      rim=PrismCharacterGlobalManager.RimEnvironmentMode.TightInterior, aaMode=1,
                      outW=2160, outH=2880, fov=54f, roll=-5f,
                      stand=new Vector3(0.48f, groundY, -0.14f), yaw=12f,
                      camPos=new Vector3(1.06f, 2.24f, 1.36f), aimOff=new Vector3(0f, -0.54f, 0f) },

                new { file="V03_Meguru_TightSofa_RimTightInterior.png", cid=3, setId=3001, poseId=4, faceId=6,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day,
                      rim=PrismCharacterGlobalManager.RimEnvironmentMode.TightInterior, aaMode=1,
                      outW=2160, outH=2880, fov=40f, roll=0f,
                      stand=tightSofaStand, yaw=10f,
                      camPos=tightSofaStand + new Vector3(0.28f, 0.78f, 1.68f), aimOff=new Vector3(0f, -0.52f, 0f) },

                new { file="V04_Meguru_TightSofa_RimOpenCompare.png", cid=3, setId=3001, poseId=4, faceId=6,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day,
                      rim=PrismCharacterGlobalManager.RimEnvironmentMode.OpenOrStage, aaMode=1,
                      outW=2160, outH=2880, fov=40f, roll=0f,
                      stand=tightSofaStand, yaw=10f,
                      camPos=tightSofaStand + new Vector3(0.28f, 0.78f, 1.68f), aimOff=new Vector3(0f, -0.52f, 0f) },

                new { file="V05_Sakuya_BlackHair_AngelRing_Brow_Close.png", cid=6, setId=6001, poseId=1, faceId=1,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day,
                      rim=PrismCharacterGlobalManager.RimEnvironmentMode.TightInterior, aaMode=1,
                      outW=2160, outH=2880, fov=28f, roll=0f,
                      stand=new Vector3(0.30f, groundY, -0.15f), yaw=6f,
                      camPos=new Vector3(0.44f, 1.56f, 0.88f), aimOff=new Vector3(0f, -0.02f, 0f) },

                new { file="V06_Kaho_RedHair_AngelRing_Brow_Close.png", cid=9, setId=209023, poseId=4, faceId=6,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day,
                      rim=PrismCharacterGlobalManager.RimEnvironmentMode.TightInterior, aaMode=1,
                      outW=2160, outH=2880, fov=28f, roll=0f,
                      stand=new Vector3(0.30f, groundY, -0.15f), yaw=-8f,
                      camPos=new Vector3(0.18f, 1.50f, 0.92f), aimOff=new Vector3(0f, -0.02f, 0f) },

                new { file="V07_Meguru_BlondeHair_BlackStocking_Full.png", cid=3, setId=3001, poseId=4, faceId=8,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day,
                      rim=PrismCharacterGlobalManager.RimEnvironmentMode.TightInterior, aaMode=1,
                      outW=2160, outH=2880, fov=48f, roll=0f,
                      stand=new Vector3(-0.35f, groundY, -0.45f), yaw=-6f,
                      camPos=new Vector3(-0.42f, 0.92f, 1.46f), aimOff=new Vector3(0f, -0.52f, 0f) },

                new { file="V08_Koito_GrayStocking_TwinTail_Full.png", cid=22, setId=22004, poseId=3, faceId=2,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day,
                      rim=PrismCharacterGlobalManager.RimEnvironmentMode.TightInterior, aaMode=1,
                      outW=2160, outH=2880, fov=48f, roll=0f,
                      stand=new Vector3(-0.30f, groundY, -0.45f), yaw=8f,
                      camPos=new Vector3(-0.15f, 0.90f, 1.46f), aimOff=new Vector3(0f, -0.48f, 0f) },

                new { file="V09_Luca_SheerSkirt_Evening.png", cid=26, setId=226023, poseId=5, faceId=5,
                      preset=PrismCharacterGlobalManager.LightingPreset.Evening,
                      rim=PrismCharacterGlobalManager.RimEnvironmentMode.TightInterior, aaMode=1,
                      outW=2160, outH=2880, fov=48f, roll=0f,
                      stand=new Vector3(0.20f, groundY, -0.42f), yaw=-12f,
                      camPos=new Vector3(-0.08f, 0.94f, 1.46f), aimOff=new Vector3(0f, -0.46f, 0f) },

                new { file="V10a_Mano_AA_4xMSAA_Native.png", cid=1, setId=1010, poseId=2, faceId=2,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day,
                      rim=PrismCharacterGlobalManager.RimEnvironmentMode.TightInterior, aaMode=0,
                      outW=2880, outH=1620, fov=36f, roll=0f,
                      stand=new Vector3(0.30f, groundY, -0.10f), yaw=6f,
                      camPos=new Vector3(0.45f, 1.38f, 1.42f), aimOff=new Vector3(0f, -0.06f, 0f) },

                new { file="V10b_Mano_AA_15xSSAA_MSAA4_NoSMAA.png", cid=1, setId=1010, poseId=2, faceId=2,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day,
                      rim=PrismCharacterGlobalManager.RimEnvironmentMode.TightInterior, aaMode=1,
                      outW=2880, outH=1620, fov=36f, roll=0f,
                      stand=new Vector3(0.30f, groundY, -0.10f), yaw=6f,
                      camPos=new Vector3(0.45f, 1.38f, 1.42f), aimOff=new Vector3(0f, -0.06f, 0f) },

                new { file="V10c_Mano_AA_15xSSAA_MSAA4_SMAAHigh.png", cid=1, setId=1010, poseId=2, faceId=2,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day,
                      rim=PrismCharacterGlobalManager.RimEnvironmentMode.TightInterior, aaMode=2,
                      outW=2880, outH=1620, fov=36f, roll=0f,
                      stand=new Vector3(0.30f, groundY, -0.10f), yaw=6f,
                      camPos=new Vector3(0.45f, 1.38f, 1.42f), aimOff=new Vector3(0f, -0.06f, 0f) },
            };

            var bundles = new Dictionary<string, AssetBundle>();
            GameObject activeActor = null;
            PlayableGraph activeGraph = default;
            Avatar activeAvatar = null;

            void ClearActor()
            {
                if (activeGraph.IsValid()) activeGraph.Destroy();
                if (activeAvatar) Object.DestroyImmediate(activeAvatar);
                if (activeActor) Object.DestroyImmediate(activeActor);
                activeActor = null; activeAvatar = null;
            }

            try
            {
                foreach (var sp in specs)
                {
                    ClearActor();
                    globals.SetRimEnvironment(sp.rim, 1f, 0.85f);
                    globals.SetPreset(sp.preset);

                    activeActor = PrismCharacterAssemblerEditor.Assemble(sp.cid, sp.setId, null, null, null, null);
                    Quaternion rot = Quaternion.Euler(0f, sp.yaw, 0f);
                    activeActor.transform.SetPositionAndRotation(sp.stand, rot);

                    var dress = activeActor.transform.GetChild(0);
                    var anim = dress.GetComponent<Animator>();
                    activeAvatar = (Avatar)Gate("BuildPrismHumanoidAvatar", dress.gameObject);
                    anim.avatar = activeAvatar;
                    anim.applyRootMotion = false;
                    anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;

                    int mt = motionTypes.TryGetValue(sp.cid, out var mtv) ? mtv : (int)table["characterMotionTypes"][sp.cid.ToString()];
                    string poseBucket = sp.poseId >= 100 ? "00" : $"{mt:00}";
                    string hash = (string)table["poses"][poseBucket][sp.poseId.ToString()];
                    var b = LoadBundle(hash, bundles);
                    var clip = b.LoadAllAssets<AnimationClip>().First();

                    activeGraph = PlayableGraph.Create("Stage3_" + sp.cid);
                    activeGraph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                    var output = AnimationPlayableOutput.Create(activeGraph, "Anim", anim);
                    var playable = AnimationClipPlayable.Create(activeGraph, clip);
                    playable.SetApplyFootIK(true);
                    output.SetSourcePlayable(playable);
                    activeGraph.Play();
                    playable.SetTime(0.05f);
                    activeGraph.Evaluate(0f);

                    var hips = anim.GetBoneTransform(HumanBodyBones.Hips);
                    if (hips)
                    {
                        Vector3 d = hips.position - sp.stand;
                        activeActor.transform.position = new Vector3(sp.stand.x - d.x, sp.stand.y, sp.stand.z - d.z);
                    }

                    var drv = activeActor.GetComponent<PrismExpressionAndMouthDriver>();
                    ApplyPerCharaPhotoFace(drv, table, sp.cid, sp.faceId);
                    Gate("SyncConstraintsAndSkin", activeActor);

                    var clothDriver = activeActor.GetComponent("PrismClothAndColliderDriver");
                    if (clothDriver != null)
                    {
                        var m = clothDriver.GetType().GetMethod("ResetToRestAndWarmup");
                        if (m != null)
                        {
                            var ps = m.GetParameters();
                            if (ps.Length == 2) m.Invoke(clothDriver, new object[] { 24, 1f / 60f });
                            else if (ps.Length == 1) m.Invoke(clothDriver, new object[] { 24 });
                            else if (ps.Length == 0) m.Invoke(clothDriver, null);
                        }
                    }

                    AlignDropShadowUnderFeet(activeActor, shadowY);
                    globals.ApplyTessellationToAllOwners();

                    var headBone = anim.GetBoneTransform(HumanBodyBones.Head);
                    Vector3 headP = headBone ? headBone.position : (sp.stand + Vector3.up * 1.42f);
                    Vector3 aimPt = headP + sp.aimOff;

                    Gate("AimCamera", cam, sp.camPos, aimPt, sp.fov);
                    if (Mathf.Abs(sp.roll) > 0.01f)
                        cam.transform.Rotate(0f, 0f, sp.roll, Space.Self);

                    if (sp.aaMode == 0)
                        Capture4KMSAA4(cam, sp.outW, sp.outH, Stage3OutDir, sp.file);
                    else
                        CaptureSharpSSAA4K(cam, sp.outW, sp.outH, 1.5f, Stage3OutDir, sp.file, sp.aaMode == 2);

                    Debug.Log($"[Stage3_4K] Rendered {sp.file} (cid={sp.cid} set={sp.setId} rim={sp.rim} aa={sp.aaMode})");
                }

                Debug.Log("[Stage3_4K] COMPLETE_STAGE3_PACK");
            }
            finally
            {
                globals.RestoreOfficeMaterials();
                globals.SetRimEnvironment(PrismCharacterGlobalManager.RimEnvironmentMode.TightInterior, 1f, 0.85f);
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
                ClearActor();
                foreach (var b in bundles.Values) if (b) b.Unload(true);
            }
        }

        const string KirikoAngleOutDir = @"D:\283_World\_review_packs\stage3_kiriko_angle_check\raw";

        [MenuItem("PRISM/Render Kiriko Angle & Nose Check 4K")]
        public static void BatchRenderKirikoAngleCheck4K()
        {
            Directory.CreateDirectory(KirikoAngleOutDir);
            PrismCharacterAssemblerEditor.Benchmark();

            var table = JObject.Parse(File.ReadAllText(TablePath, Encoding.UTF8));
            var globals = Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            var bench = Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            var cam = Camera.main ?? Object.FindFirstObjectByType<Camera>();
            if (!globals || !bench || !cam) throw new InvalidOperationException("Missing benchmark scene objects");

            cam.clearFlags = CameraClearFlags.Skybox;
            globals.selfShadows = false;
            globals.shadowFilter = 2;
            globals.enablePhongTessellation = true;
            globals.skyMode = PrismCharacterGlobalManager.OfficeSkyMode.AnimeProceduralSkybox;
            globals.syncOfficeInterior = true;
            globals.SetRimEnvironment(PrismCharacterGlobalManager.RimEnvironmentMode.TightInterior, 1f, 0.85f);
            globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.NightLightsOn);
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

            // Compare safe ~18deg high angle vs ~28deg smiling vs old ~45deg steep overhead
            var specs = new[]
            {
                new { file="K01_Kiriko_08rsbk_SafeHigh18deg_face1.png", poseId=5, faceId=1,
                      fov=42f, roll=0f, stand=new Vector3(0.48f, groundY, -0.14f), yaw=12f,
                      camPos=new Vector3(0.76f, 1.56f, 1.15f), aimOff=new Vector3(0f, -0.18f, 0f) },
                new { file="K02_Kiriko_08rsbk_High28deg_Smile_face2.png", poseId=5, faceId=2,
                      fov=48f, roll=-4f, stand=new Vector3(0.48f, groundY, -0.14f), yaw=12f,
                      camPos=new Vector3(0.92f, 1.88f, 1.28f), aimOff=new Vector3(0f, -0.34f, 0f) },
                new { file="K03_Kiriko_08rsbk_OldSteep_CleanNose_face1.png", poseId=5, faceId=1,
                      fov=54f, roll=-5f, stand=new Vector3(0.48f, groundY, -0.14f), yaw=12f,
                      camPos=new Vector3(1.06f, 2.24f, 1.36f), aimOff=new Vector3(0f, -0.54f, 0f) },
            };

            var bundles = new Dictionary<string, AssetBundle>();
            GameObject activeActor = null;
            PlayableGraph activeGraph = default;
            Avatar activeAvatar = null;

            void ClearActor()
            {
                if (activeGraph.IsValid()) activeGraph.Destroy();
                if (activeAvatar) Object.DestroyImmediate(activeAvatar);
                if (activeActor) Object.DestroyImmediate(activeActor);
                activeActor = null; activeAvatar = null;
            }

            try
            {
                foreach (var sp in specs)
                {
                    ClearActor();
                    activeActor = PrismCharacterAssemblerEditor.Assemble(8, 208004, null, null, null, null);
                    activeActor.transform.SetPositionAndRotation(sp.stand, Quaternion.Euler(0f, sp.yaw, 0f));

                    var dress = activeActor.transform.GetChild(0);
                    var anim = dress.GetComponent<Animator>();
                    activeAvatar = (Avatar)Gate("BuildPrismHumanoidAvatar", dress.gameObject);
                    anim.avatar = activeAvatar;
                    anim.applyRootMotion = false;
                    anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;

                    string hash = (string)table["poses"]["02"][sp.poseId.ToString()];
                    var b = LoadBundle(hash, bundles);
                    var clip = b.LoadAllAssets<AnimationClip>().First();

                    activeGraph = PlayableGraph.Create("KirikoCheck_" + sp.file);
                    activeGraph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                    var output = AnimationPlayableOutput.Create(activeGraph, "Anim", anim);
                    var playable = AnimationClipPlayable.Create(activeGraph, clip);
                    playable.SetApplyFootIK(true);
                    output.SetSourcePlayable(playable);
                    activeGraph.Play();
                    playable.SetTime(0.05f);
                    activeGraph.Evaluate(0f);

                    var hips = anim.GetBoneTransform(HumanBodyBones.Hips);
                    if (hips)
                    {
                        Vector3 d = hips.position - sp.stand;
                        activeActor.transform.position = new Vector3(sp.stand.x - d.x, sp.stand.y, sp.stand.z - d.z);
                    }

                    var drv = activeActor.GetComponent<PrismExpressionAndMouthDriver>();
                    ApplyPerCharaPhotoFace(drv, table, 8, sp.faceId);
                    Gate("SyncConstraintsAndSkin", activeActor);

                    var clothDriver = activeActor.GetComponent("PrismClothAndColliderDriver");
                    if (clothDriver != null)
                    {
                        var m = clothDriver.GetType().GetMethod("ResetToRestAndWarmup");
                        if (m != null)
                        {
                            var ps = m.GetParameters();
                            if (ps.Length == 2) m.Invoke(clothDriver, new object[] { 24, 1f / 60f });
                            else if (ps.Length == 1) m.Invoke(clothDriver, new object[] { 24 });
                            else if (ps.Length == 0) m.Invoke(clothDriver, null);
                        }
                    }

                    AlignDropShadowUnderFeet(activeActor, shadowY);
                    globals.ApplyTessellationToAllOwners();

                    var headBone = anim.GetBoneTransform(HumanBodyBones.Head);
                    Vector3 headP = headBone ? headBone.position : (sp.stand + Vector3.up * 1.42f);
                    Vector3 aimPt = headP + sp.aimOff;

                    Gate("AimCamera", cam, sp.camPos, aimPt, sp.fov);
                    if (Mathf.Abs(sp.roll) > 0.01f)
                        cam.transform.Rotate(0f, 0f, sp.roll, Space.Self);

                    CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, KirikoAngleOutDir, sp.file, false);
                    Debug.Log($"[KirikoCheck_4K] Rendered {sp.file}");
                }
            }
            finally
            {
                globals.RestoreOfficeMaterials();
                globals.SetRimEnvironment(PrismCharacterGlobalManager.RimEnvironmentMode.TightInterior, 1f, 0.85f);
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
                ClearActor();
                foreach (var b in bundles.Values) if (b) b.Unload(true);
            }
        }

        const string HanaStainFixOutDir = @"D:\283_World\_review_packs\stage3_hana_stain_fix_4k\raw";

        [MenuItem("PRISM/Render Hana Skirt Stain Fix Verify 4K")]
        public static void BatchRenderHanaStainFixVerify4K()
        {
            Directory.CreateDirectory(HanaStainFixOutDir);
            PrismCharacterAssemblerEditor.Benchmark();

            var table = JObject.Parse(File.ReadAllText(TablePath, Encoding.UTF8));
            var globals = Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            var bench = Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            var cam = Camera.main ?? Object.FindFirstObjectByType<Camera>();
            if (!globals || !bench || !cam) throw new InvalidOperationException("Missing benchmark scene objects");

            cam.clearFlags = CameraClearFlags.Skybox;
            globals.selfShadows = false;
            globals.shadowFilter = 2;
            globals.enablePhongTessellation = true;
            globals.skyMode = PrismCharacterGlobalManager.OfficeSkyMode.AnimeProceduralSkybox;
            globals.syncOfficeInterior = true;
            globals.SetRimEnvironment(PrismCharacterGlobalManager.RimEnvironmentMode.TightInterior, 1f, 0.85f);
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

            var motionTypes = new Dictionary<int, int>
            {
                {1,1},{14,3},{27,1}
            };

            var specs = new[]
            {
                // H01: Tight close-up of Hana 27SYOU white skirt slit & side straps (Tess ON, matching hana_slit_diag)
                new { file="H01_Hana_27syou_SlitClose_TessON_Fixed.png", cid=27, setId=27001, poseId=3, faceId=1,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day, outW=2160, outH=2160, fov=28f, roll=0f,
                      stand=new Vector3(0.35f, groundY, -0.20f), yaw=12f,
                      camPos=new Vector3(0.55f, 0.72f, 1.05f), aimPt=new Vector3(0.32f, 0.72f, -0.20f), useAbsAim=true },

                // H02: Full-body Hana 27SYOU NightDark low-angle (R15 regression check)
                new { file="H02_Hana_27syou_R15_NightDark_Fixed.png", cid=27, setId=27001, poseId=3, faceId=1,
                      preset=PrismCharacterGlobalManager.LightingPreset.NightDark, outW=2880, outH=1620, fov=48f, roll=0f,
                      stand=new Vector3(0.45f, groundY, -0.25f), yaw=6f,
                      camPos=new Vector3(0.62f, 0.62f, 1.38f), aimPt=new Vector3(0.45f, 0.96f, -0.25f), useAbsAim=true },

                // H03: Full-body Hana 27SYOU bright Daylight front view (verify clean skirt & crisp outer outlines)
                new { file="H03_Hana_27syou_Full_Day_Fixed.png", cid=27, setId=27001, poseId=3, faceId=6,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day, outW=2160, outH=2880, fov=46f, roll=0f,
                      stand=new Vector3(0.20f, groundY, -0.40f), yaw=8f,
                      camPos=new Vector3(0.32f, 0.92f, 1.48f), aimPt=new Vector3(0.20f, 0.88f, -0.40f), useAbsAim=true },

                // H04: Amana 14ANJR full-body Daylight (verify thin hanging ribbons & ruffles stay spotless with crisp outlines)
                new { file="H04_Amana_14anjr_ThinRibbons_Day.png", cid=14, setId=14001, poseId=2, faceId=2,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day, outW=2160, outH=2880, fov=46f, roll=0f,
                      stand=new Vector3(0.20f, groundY, -0.40f), yaw=6f,
                      camPos=new Vector3(0.32f, 0.92f, 1.48f), aimPt=new Vector3(0.20f, 0.88f, -0.40f), useAbsAim=true },

                // H05: Mano 0617_BOWGIL close-up skirt & jacket (verify pleated skirt & flap outlines NOT lost!)
                new { file="H05_Mano_0617_OutlineRetention_Close.png", cid=1, setId=1010, poseId=2, faceId=2,
                      preset=PrismCharacterGlobalManager.LightingPreset.Day, outW=2160, outH=2880, fov=36f, roll=0f,
                      stand=new Vector3(0.25f, groundY, -0.35f), yaw=10f,
                      camPos=new Vector3(0.42f, 0.92f, 1.15f), aimPt=new Vector3(0.25f, 0.90f, -0.35f), useAbsAim=true },
            };

            var bundles = new Dictionary<string, AssetBundle>();
            GameObject activeActor = null;
            PlayableGraph activeGraph = default;
            Avatar activeAvatar = null;

            void ClearActor()
            {
                if (activeGraph.IsValid()) activeGraph.Destroy();
                if (activeAvatar) Object.DestroyImmediate(activeAvatar);
                if (activeActor) Object.DestroyImmediate(activeActor);
                activeActor = null; activeAvatar = null;
            }

            try
            {
                foreach (var sp in specs)
                {
                    ClearActor();
                    globals.SetRimEnvironment(PrismCharacterGlobalManager.RimEnvironmentMode.TightInterior, 1f, 0.85f);
                    globals.SetPreset(sp.preset);

                    activeActor = PrismCharacterAssemblerEditor.Assemble(sp.cid, sp.setId, null, null, null, null);
                    activeActor.transform.SetPositionAndRotation(sp.stand, Quaternion.Euler(0f, sp.yaw, 0f));

                    var dress = activeActor.transform.GetChild(0);
                    var anim = dress.GetComponent<Animator>();
                    activeAvatar = (Avatar)Gate("BuildPrismHumanoidAvatar", dress.gameObject);
                    anim.avatar = activeAvatar;
                    anim.applyRootMotion = false;
                    anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;

                    int mt = motionTypes.TryGetValue(sp.cid, out var mtv) ? mtv : (int)table["characterMotionTypes"][sp.cid.ToString()];
                    string hash = (string)table["poses"][$"{mt:00}"][sp.poseId.ToString()];
                    var b = LoadBundle(hash, bundles);
                    var clip = b.LoadAllAssets<AnimationClip>().First();

                    activeGraph = PlayableGraph.Create("HanaFix_" + sp.file);
                    activeGraph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                    var output = AnimationPlayableOutput.Create(activeGraph, "Anim", anim);
                    var playable = AnimationClipPlayable.Create(activeGraph, clip);
                    playable.SetApplyFootIK(true);
                    output.SetSourcePlayable(playable);
                    activeGraph.Play();
                    playable.SetTime(0.05f);
                    activeGraph.Evaluate(0f);

                    var hips = anim.GetBoneTransform(HumanBodyBones.Hips);
                    if (hips)
                    {
                        Vector3 d = hips.position - sp.stand;
                        activeActor.transform.position = new Vector3(sp.stand.x - d.x, sp.stand.y, sp.stand.z - d.z);
                    }

                    var drv = activeActor.GetComponent<PrismExpressionAndMouthDriver>();
                    ApplyPerCharaPhotoFace(drv, table, sp.cid, sp.faceId);
                    Gate("SyncConstraintsAndSkin", activeActor);

                    var clothDriver = activeActor.GetComponent("PrismClothAndColliderDriver");
                    if (clothDriver != null)
                    {
                        var m = clothDriver.GetType().GetMethod("ResetToRestAndWarmup");
                        if (m != null)
                        {
                            var ps = m.GetParameters();
                            if (ps.Length == 2) m.Invoke(clothDriver, new object[] { 24, 1f / 60f });
                            else if (ps.Length == 1) m.Invoke(clothDriver, new object[] { 24 });
                            else if (ps.Length == 0) m.Invoke(clothDriver, null);
                        }
                    }

                    AlignDropShadowUnderFeet(activeActor, shadowY);
                    globals.ApplyTessellationToAllOwners();

                    Gate("AimCamera", cam, sp.camPos, sp.aimPt, sp.fov);
                    CaptureSharpSSAA4K(cam, sp.outW, sp.outH, 1.5f, HanaStainFixOutDir, sp.file, false);
                    Debug.Log($"[HanaStainFix_4K] Rendered {sp.file}");
                }
                Debug.Log("[HanaStainFix_4K] COMPLETE_5_SHOTS");
            }
            finally
            {
                globals.RestoreOfficeMaterials();
                globals.SetRimEnvironment(PrismCharacterGlobalManager.RimEnvironmentMode.TightInterior, 1f, 0.85f);
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
                ClearActor();
                foreach (var b in bundles.Values) if (b) b.Unload(true);
            }
        }

        const string OfficialParityOutDir = @"D:\283_World\_review_packs\stage4_official_parity_4k\4k";

        [MenuItem("PRISM/Verify/Render Official Parity Compare Pack (6 Shots)")]
        public static void BatchRenderOfficialParityCompare4K()
        {
            Directory.CreateDirectory(OfficialParityOutDir);
            PrismCharacterAssemblerEditor.Benchmark();

            var table = JObject.Parse(File.ReadAllText(TablePath, Encoding.UTF8));
            foreach (var r in Object.FindObjectsByType<PrismExpressionAndMouthDriver>(FindObjectsSortMode.None))
                Object.DestroyImmediate(r.gameObject);

            var cam = Camera.main ?? Object.FindFirstObjectByType<Camera>();
            var globals = Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            if (!cam || !globals) throw new InvalidOperationException("Missing Camera or PrismCharacterGlobalManager.");
            cam.clearFlags = CameraClearFlags.Skybox;
            globals.skyMode = PrismCharacterGlobalManager.OfficeSkyMode.AnimeProceduralSkybox;
            globals.syncOfficeInterior = true;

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

            var bundles = new Dictionary<string, AssetBundle>();
            var activeActors = new List<GameObject>();
            var activeGraphs = new List<PlayableGraph>();
            var activeAvatars = new List<Avatar>();

            void ClearAllActors()
            {
                foreach (var g in activeGraphs) if (g.IsValid()) g.Destroy();
                foreach (var av in activeAvatars) if (av) Object.DestroyImmediate(av);
                foreach (var ac in activeActors) if (ac) Object.DestroyImmediate(ac);
                activeGraphs.Clear(); activeAvatars.Clear(); activeActors.Clear();
            }

            void SpawnActor(int cid, int? setId, int? dressResId, int poseId, int faceId, Vector3 stand, float yaw, int slotIdx)
            {
                var actor = dressResId.HasValue
                    ? PrismCharacterAssemblerEditor.Assemble(cid, null, dressResId, null, Array.Empty<int>(), null)
                    : PrismCharacterAssemblerEditor.Assemble(cid, setId, null, null, null, null);
                actor.transform.SetPositionAndRotation(stand, Quaternion.Euler(0f, yaw, 0f));
                activeActors.Add(actor);

                var dress = actor.transform.GetChild(0);
                var anim = dress.GetComponent<Animator>();
                var avatar = (Avatar)Gate("BuildPrismHumanoidAvatar", dress.gameObject);
                activeAvatars.Add(avatar);
                anim.avatar = avatar;
                anim.applyRootMotion = false;
                anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;

                var mtTok = table["characterMotionTypes"][cid.ToString()] ?? table["characterMotionTypes"][$"{cid:00}"];
                int mt = mtTok != null ? (int)mtTok : 1;
                string hash = (string)table["poses"][$"{mt:00}"][poseId.ToString()];
                var b = LoadBundle(hash, bundles);
                var clip = b.LoadAllAssets<AnimationClip>().First();

                var graph = PlayableGraph.Create($"Parity_{cid}_{slotIdx}");
                activeGraphs.Add(graph);
                graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                var output = AnimationPlayableOutput.Create(graph, "Anim", anim);
                var playable = AnimationClipPlayable.Create(graph, clip);
                playable.SetApplyFootIK(true);
                output.SetSourcePlayable(playable);
                graph.Play();
                playable.SetTime(0.05f);
                graph.Evaluate(0f);

                var hips = anim.GetBoneTransform(HumanBodyBones.Hips);
                if (hips)
                {
                    Vector3 d = hips.position - stand;
                    actor.transform.position = new Vector3(stand.x - d.x, stand.y, stand.z - d.z);
                }

                var drv = actor.GetComponent<PrismExpressionAndMouthDriver>();
                if (drv)
                {
                    drv.preferredSlot = slotIdx;
                    drv.RefreshParts();
                    ApplyPerCharaPhotoFace(drv, table, cid, faceId);
                }
                Gate("SyncConstraintsAndSkin", actor);

                var clothDriver = actor.GetComponent("PrismClothAndColliderDriver");
                if (clothDriver != null)
                {
                    var m = clothDriver.GetType().GetMethod("ResetToRestAndWarmup");
                    if (m != null)
                    {
                        var ps = m.GetParameters();
                        if (ps.Length == 2) m.Invoke(clothDriver, new object[] { 24, 1f / 60f });
                        else if (ps.Length == 1) m.Invoke(clothDriver, new object[] { 24 });
                        else if (ps.Length == 0) m.Invoke(clothDriver, null);
                    }
                }
                AlignDropShadowUnderFeet(actor, shadowY);
            }

            try
            {
                globals.ApplyQualityTier(PrismCharacterGlobalManager.QualityTier.UltraOffline4K, cam);
                globals.officialParityMode = true;
                globals.useWindowSideKeyLight = false;
                globals.selfShadows = true;
                globals.useMainLightAsCastShadowDirection = false;
                globals.verticalShadowAngle = 30.0f;
                globals.horizontalShadowAngle = 10.0f;
                globals.shadowResolution = 4096;
                globals.shadowFilter = 2;
                globals.shadowDepthBiasTexels = 1.0f;
                globals.shadowNormalBiasTexels = 1.85f;
                globals.useSoftShadowResharpen = false;
                globals.shadowResharpenStrength = 0.5f;
                globals.shadowRange = 10.0f;
                globals.terminatorFix = true;
                globals.outlineAdjust = 0.7f;
                globals.outlineResizeRate = 0.5f;
                globals.officialDefaultHairRadius = 0.12f;
                globals.officialHairCenterNudge = new Vector3(0f, 0.008f, 0.018f);
                globals.restoreOfficialHairRingColor = true;
                globals.enablePhotoDof = false;
                globals.enableLdrBloom = false;
                globals.SetRimEnvironment(PrismCharacterGlobalManager.RimEnvironmentMode.Off, 0f, 0.85f);
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);

                // P01: Toru Front 3/4 (compare official 021653_549.png: AngelRing left-right gradient + shirt/hair/hand outlines)
                ClearAllActors();
                SpawnActor(20, 720002, null, 1, 1, new Vector3(0.20f, groundY, -0.35f), -35f, 0);
                globals.ApplyTessellationToAllOwners();
                Gate("AimCamera", cam, new Vector3(0.28f, 1.32f, 1.15f), new Vector3(0.20f, 1.26f, -0.35f), 36f);
                CaptureSharpSSAA4K(cam, 2560, 1440, 1.5f, OfficialParityOutDir, "P01_Toru_Front_AngelRing_Outlines.png", false, false);

                // P02: Toru Back (compare official 021714_844.png: back-of-head AngelRing left-right gradient + skirt/legs outlines)
                ClearAllActors();
                SpawnActor(20, 720002, null, 1, 1, new Vector3(0.20f, groundY, -0.35f), 145f, 0);
                globals.ApplyTessellationToAllOwners();
                Gate("AimCamera", cam, new Vector3(0.22f, 1.24f, 1.25f), new Vector3(0.20f, 1.12f, -0.35f), 40f);
                CaptureSharpSSAA4K(cam, 2560, 1440, 1.5f, OfficialParityOutDir, "P02_Toru_Back_AngelRing_Outlines.png", false, false);

                // P03: Kogane + Fuyuko Side-by-Side (compare official 021826_467.png: brown hair vs pure black hair AngelRing)
                ClearAllActors();
                SpawnActor(4, 704001, null, 1, 2, new Vector3(0.55f, groundY, -0.35f), -10f, 0);
                SpawnActor(18, 718001, null, 2, 1, new Vector3(-0.18f, groundY, -0.35f), 12f, 1);
                globals.ApplyTessellationToAllOwners();
                Gate("AimCamera", cam, new Vector3(0.20f, 1.34f, 1.15f), new Vector3(0.18f, 1.28f, -0.35f), 38f);
                CaptureSharpSSAA4K(cam, 2560, 1440, 1.5f, OfficialParityOutDir, "P03_Kogane_Fuyuko_HairRing_Compare.png", false, false);

                // P04: Near Kogane (1.5m) + Far Yuika (3.3m) (compare official 021506_030.png: near/far outline width parity + pleats)
                ClearAllActors();
                SpawnActor(7, 707001, null, 1, 1, new Vector3(0.95f, groundY, -0.45f), 6f, 0);
                SpawnActor(4, 4001, null, 2, 2, new Vector3(-0.22f, groundY, 0.85f), 115f, 1);
                globals.ApplyTessellationToAllOwners();
                Gate("AimCamera", cam, new Vector3(0.25f, 1.18f, 2.35f), new Vector3(0.32f, 1.02f, -0.30f), 42f);
                CaptureSharpSSAA4K(cam, 2560, 1440, 1.5f, OfficialParityOutDir, "P04_NearFar_OutlineScale_Kogane_Yuika.png", false, false);

                // P05: Fuyuko 18AKZN Red Silk Dress (full body + clean collarbone + restored black-hair AngelRing)
                ClearAllActors();
                SpawnActor(18, null, 2163, 2, 2, new Vector3(0.20f, groundY, -0.35f), 12f, 0);
                globals.ApplyTessellationToAllOwners();
                Gate("AimCamera", cam, new Vector3(0.32f, 1.05f, 1.45f), new Vector3(0.20f, 0.96f, -0.35f), 44f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, OfficialParityOutDir, "P05_Fuyuko_18AKZN_Gloss_SelfShadow.png", false, false);

                // P06: Hana 27SYOU Regression Check (clean thighs, clean puff sleeves, crisp outlines, restored AngelRing)
                ClearAllActors();
                SpawnActor(27, 27001, null, 3, 6, new Vector3(0.20f, groundY, -0.40f), 8f, 0);
                globals.ApplyTessellationToAllOwners();
                Gate("AimCamera", cam, new Vector3(0.32f, 0.92f, 1.48f), new Vector3(0.20f, 0.88f, -0.40f), 46f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, OfficialParityOutDir, "P06_Hana_27SYOU_ParityRegression.png", false, false);

                // P07: Fuyuko 18AKZN Photo-Mode Close-Up with official Bokeh DOF (directly matching user's Fuyuko ref #1 & #4!)
                ClearAllActors();
                SpawnActor(18, null, 2163, 2, 1, new Vector3(0.20f, groundY, -0.35f), 10f, 0);
                globals.ApplyTessellationToAllOwners();
                globals.enablePhotoDof = true;
                globals.dofAutoFocusCharacter = true;
                globals.dofAperture = 5.6f;
                globals.dofFocalLength = 50f;
                globals.enableLdrBloom = false;
                var fuyukoDrv = activeActors[0].GetComponent<PrismExpressionAndMouthDriver>();
                Vector3 fHead = fuyukoDrv && fuyukoDrv.head ? fuyukoDrv.head.position : new Vector3(0.20f, 1.38f, -0.35f);
                Gate("AimCamera", cam, fHead + new Vector3(0.14f, 0.04f, 0.96f), fHead + new Vector3(0f, -0.02f, 0f), 28f);
                CaptureSharpSSAA4K(cam, 2160, 2160, 1.5f, OfficialParityOutDir, "P07_Fuyuko_18AKZN_PhotoClose_DOF.png", false, true);

                // P08: Hana 27SYOU StageLive Preset (DepthOffset Rim Light + Non-HDR LdrBloom + Bokeh DOF — matching user's 2 stage refs!)
                ClearAllActors();
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.StageLive);
                SpawnActor(27, 27001, null, 3, 1, new Vector3(0.20f, groundY, -0.40f), 10f, 0);
                globals.ApplyTessellationToAllOwners();
                var hanaDrv = activeActors[0].GetComponent<PrismExpressionAndMouthDriver>();
                Vector3 hHead = hanaDrv && hanaDrv.head ? hanaDrv.head.position : new Vector3(0.20f, 1.38f, -0.40f);
                Gate("AimCamera", cam, hHead + new Vector3(0.10f, -0.10f, 1.48f), hHead + new Vector3(0f, -0.22f, 0f), 38f);
                CaptureSharpSSAA4K(cam, 2160, 2160, 1.5f, OfficialParityOutDir, "P08_Hana_StageLive_Rim_Bloom_DOF.png", false, true);

                // Reset back to Day Office clean defaults
                globals.enablePhotoDof = false;
                globals.enableLdrBloom = false;
                globals.SetRimEnvironment(PrismCharacterGlobalManager.RimEnvironmentMode.Off, 0f, 0.85f);
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);

                Debug.Log("[OfficialParity_4K] COMPLETE_8_SHOTS");
            }
            finally
            {
                globals.RestoreOfficeMaterials();
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
                ClearAllActors();
                foreach (var b in bundles.Values) if (b) b.Unload(true);
            }
        }

        static void DisableNonOfficialBrowFeatures()
        {
            var rendererData = AssetDatabase.LoadAssetAtPath<UnityEngine.Rendering.Universal.ScriptableRendererData>("Assets/Settings/PC_Renderer.asset");
            if (!rendererData) return;
            bool changed = false;
            foreach (var f in rendererData.rendererFeatures)
            {
                if (!f) continue;
                if (f.name == "PRISM GreaterDepth" || f.name == "PRISM PrismVisibleHair")
                {
                    if (f.isActive)
                    {
                        f.SetActive(false);
                        EditorUtility.SetDirty(f);
                        changed = true;
                    }
                }
            }
            if (changed)
            {
                EditorUtility.SetDirty(rendererData);
                AssetDatabase.SaveAssets();
                Debug.Log("[Stage5_Parity] Disabled non-official PRISM GreaterDepth & PRISM PrismVisibleHair on PC_Renderer.asset");
            }
        }

        const string Stage5PhotoOutDir = @"D:\283_World\_review_packs\stage5_verified_parity_photo_4k\4k";

        [MenuItem("PRISM/Verify/Render Stage5 Verified Parity + Room & Corridor Photo Pack (12 Shots)")]
        public static void BatchRenderStage5VerifiedParityAndPhoto4K()
        {
            Directory.CreateDirectory(Stage5PhotoOutDir);
            PrismCharacterAssemblerEditor.Benchmark();
            DisableNonOfficialBrowFeatures();

            var table = JObject.Parse(File.ReadAllText(TablePath, Encoding.UTF8));
            foreach (var r in Object.FindObjectsByType<PrismExpressionAndMouthDriver>(FindObjectsSortMode.None))
                Object.DestroyImmediate(r.gameObject);

            var cam = Camera.main ?? Object.FindFirstObjectByType<Camera>();
            var globals = Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            if (!cam || !globals) throw new InvalidOperationException("Missing Camera or PrismCharacterGlobalManager.");
            cam.clearFlags = CameraClearFlags.Skybox;
            globals.skyMode = PrismCharacterGlobalManager.OfficeSkyMode.AnimeProceduralSkybox;
            globals.syncOfficeInterior = true;

            float floorTopY = 0f;
            bool hasCorridorFloor = false;
            Bounds corridorFloorBounds = default;
            var propBounds = new Dictionary<string, Bounds>(StringComparer.OrdinalIgnoreCase);
            var office = GameObject.Find("DioramaBackground_0001_0101") ?? GameObject.Find("dioramabackground_0001_0101");
            if (office)
            {
                foreach (var mr in office.GetComponentsInChildren<MeshRenderer>(true))
                {
                    propBounds[mr.name] = mr.bounds;
                    if (mr.name.Equals("Office_Living_floormat", StringComparison.OrdinalIgnoreCase))
                        floorTopY = Mathf.Max(floorTopY, mr.bounds.max.y);
                    if (mr.name.StartsWith("Office_Corridor_floor", StringComparison.OrdinalIgnoreCase))
                    {
                        if (!hasCorridorFloor) { corridorFloorBounds = mr.bounds; hasCorridorFloor = true; }
                        else corridorFloorBounds.Encapsulate(mr.bounds);
                    }
                }
            }
            float groundY = -0.001f;
            float shadowY = Mathf.Max(groundY, floorTopY) + 0.004f;
            Vector3 PropC(string n, Vector3 fb) => propBounds.TryGetValue(n, out var b) ? b.center : fb;
            Vector3 laptopC = PropC("Pdesk_PC1", new Vector3(0.65f, 0.90f, 2.25f));
            Vector3 doorC = PropC("Office_Door", PropC("Base_door1_mesh_op", new Vector3(-2.5f, 1.0f, 0f)));
            Debug.Log($"[Stage5_Parity] CorridorFloor has={hasCorridorFloor} center={corridorFloorBounds.center} size={corridorFloorBounds.size} min={corridorFloorBounds.min} max={corridorFloorBounds.max} doorC={doorC}");

            var bundles = new Dictionary<string, AssetBundle>();
            var activeActors = new List<GameObject>();
            var activeGraphs = new List<PlayableGraph>();
            var activeAvatars = new List<Avatar>();

            void ClearAllActors()
            {
                foreach (var g in activeGraphs) if (g.IsValid()) g.Destroy();
                foreach (var av in activeAvatars) if (av) Object.DestroyImmediate(av);
                foreach (var ac in activeActors) if (ac) Object.DestroyImmediate(ac);
                activeGraphs.Clear(); activeAvatars.Clear(); activeActors.Clear();
            }

            void SpawnActor(int cid, int? setId, int? dressResId, string prefabFallback, int poseId, int faceId, Vector3 stand, float yaw, int slotIdx, float dropShadowY)
            {
                GameObject actor = null;
                try
                {
                    actor = dressResId.HasValue
                        ? PrismCharacterAssemblerEditor.Assemble(cid, null, dressResId, null, Array.Empty<int>(), null)
                        : PrismCharacterAssemblerEditor.Assemble(cid, setId, null, null, null, null);
                }
                catch (Exception ex)
                {
                    Debug.LogWarning($"[Stage5_Parity] Assemble fallback for cid={cid} set={setId} dress={dressResId}: {ex.Message}");
                    if (!string.IsNullOrEmpty(prefabFallback))
                    {
                        var prefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_PRISM/Generated/Characters/" + prefabFallback);
                        if (prefab) actor = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
                    }
                    if (!actor) throw;
                }
                actor.transform.SetPositionAndRotation(stand, Quaternion.Euler(0f, yaw, 0f));
                activeActors.Add(actor);

                var dress = actor.transform.GetChild(0);
                var anim = dress.GetComponent<Animator>();
                var avatar = (Avatar)Gate("BuildPrismHumanoidAvatar", dress.gameObject);
                activeAvatars.Add(avatar);
                anim.avatar = avatar;
                anim.applyRootMotion = false;
                anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;

                var mtTok = table["characterMotionTypes"][cid.ToString()] ?? table["characterMotionTypes"][$"{cid:00}"];
                int mt = mtTok != null ? (int)mtTok : 1;
                string poseBucket = poseId >= 100 ? "00" : $"{mt:00}";
                string hash = (string)table["poses"][poseBucket][poseId.ToString()];
                var b = LoadBundle(hash, bundles);
                var clip = b.LoadAllAssets<AnimationClip>().First();

                var graph = PlayableGraph.Create($"Stage5_{cid}_{slotIdx}");
                activeGraphs.Add(graph);
                graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                var output = AnimationPlayableOutput.Create(graph, "Anim", anim);
                var playable = AnimationClipPlayable.Create(graph, clip);
                playable.SetApplyFootIK(true);
                output.SetSourcePlayable(playable);
                graph.Play();
                playable.SetTime(0.05f);
                graph.Evaluate(0f);

                var hips = anim.GetBoneTransform(HumanBodyBones.Hips);
                if (hips)
                {
                    Vector3 d = hips.position - stand;
                    actor.transform.position = new Vector3(stand.x - d.x, stand.y, stand.z - d.z);
                }

                var drv = actor.GetComponent<PrismExpressionAndMouthDriver>();
                if (drv)
                {
                    drv.preferredSlot = slotIdx;
                    drv.RefreshParts();
                    ApplyPerCharaPhotoFace(drv, table, cid, faceId);
                }
                Gate("SyncConstraintsAndSkin", actor);

                var clothDriver = actor.GetComponent("PrismClothAndColliderDriver");
                if (clothDriver != null)
                {
                    var m = clothDriver.GetType().GetMethod("ResetToRestAndWarmup");
                    if (m != null)
                    {
                        var ps = m.GetParameters();
                        if (ps.Length == 2) m.Invoke(clothDriver, new object[] { 24, 1f / 60f });
                        else if (ps.Length == 1) m.Invoke(clothDriver, new object[] { 24 });
                        else if (ps.Length == 0) m.Invoke(clothDriver, null);
                    }
                }
                AlignDropShadowUnderFeet(actor, dropShadowY);
            }

            Vector3 GetHeadPos(GameObject actor, Vector3 fallback)
            {
                var drv = actor ? actor.GetComponent<PrismExpressionAndMouthDriver>() : null;
                return (drv && drv.head) ? drv.head.position : fallback;
            }

            void ApplyOfficialOfficeDefaults(PrismCharacterGlobalManager.LightingPreset preset, bool dofOn, float dofAp = 5.6f, float dofFocal = 50f)
            {
                globals.officialParityMode = true;
                globals.ApplyQualityTier(PrismCharacterGlobalManager.QualityTier.StandardOfficial, cam);
                globals.enablePhongTessellation = false;
                globals.globalMipBias = 0f;
                globals.useOfficeDayProbe = true;
                globals.useWindowSideKeyLight = false;
                globals.selfShadows = true;
                globals.useMainLightAsCastShadowDirection = false;
                globals.verticalShadowAngle = 30.0f;
                globals.horizontalShadowAngle = 0.0f; // Official DefaultVolumeProfile PrismShadowControlVolume
                globals.shadowResolution = 4096;
                globals.shadowFilter = 2; // 9-tap 5x5 tent PCF
                globals.shadowDepthBiasTexels = 1.0f;
                globals.shadowNormalBiasTexels = 1.85f;
                globals.useSoftShadowResharpen = false;
                globals.shadowResharpenStrength = 0.5f;
                globals.shadowRange = 10.0f;
                globals.terminatorFix = true;
                globals.outlineAdjust = 0.7f;
                globals.outlineResizeRate = 0.5f;
                globals.officialDefaultHairRadius = 0.12f;
                globals.officialHairCenterNudge = new Vector3(0f, 0.008f, 0.018f);
                globals.restoreOfficialHairRingColor = true;
                globals.enablePhotoDof = dofOn;
                globals.dofAutoFocusCharacter = true;
                globals.dofAperture = dofAp;
                globals.dofFocalLength = dofFocal;
                globals.enableLdrBloom = false;
                globals.SetRimEnvironment(PrismCharacterGlobalManager.RimEnvironmentMode.Off, 0f, 0.85f);
                globals.SetPreset(preset);
            }

            // Compute safe corridor stand & camera inside Office_Corridor_floor bounds
            Vector3 corStand = new Vector3(-2.60f, groundY, 0.20f);
            Vector3 corCam = new Vector3(-2.60f, 1.25f, 2.00f);
            float corYaw = 0f;
            float corFloorY = groundY;
            if (hasCorridorFloor)
            {
                corFloorY = corridorFloorBounds.max.y;
                float corDropY = corFloorY + 0.004f;
                bool longAlongZ = corridorFloorBounds.size.z >= corridorFloorBounds.size.x;
                if (longAlongZ)
                {
                    float standZ = Mathf.Lerp(corridorFloorBounds.min.z, corridorFloorBounds.max.z, 0.32f);
                    float camZ = Mathf.Min(corridorFloorBounds.max.z - 0.35f, standZ + 1.85f);
                    corStand = new Vector3(corridorFloorBounds.center.x, corFloorY, standZ);
                    corCam = new Vector3(corridorFloorBounds.center.x + 0.08f, corFloorY + 1.15f, camZ);
                    corYaw = 8f;
                }
                else
                {
                    float standX = Mathf.Lerp(corridorFloorBounds.min.x, corridorFloorBounds.max.x, 0.32f);
                    float camX = Mathf.Min(corridorFloorBounds.max.x - 0.35f, standX + 1.85f);
                    corStand = new Vector3(standX, corFloorY, corridorFloorBounds.center.z);
                    corCam = new Vector3(camX, corFloorY + 1.15f, corridorFloorBounds.center.z + 0.08f);
                    corYaw = 82f;
                }
                Debug.Log($"[Stage5_Parity] Computed Corridor pose: stand={corStand} cam={corCam} yaw={corYaw} longAlongZ={longAlongZ} dropY={corDropY}");
            }

            try
            {
                // === GROUP 1: DEFECT REGRESSION & OFFICIAL PARITY (4 SHOTS) ===

                // S01: Toru Simple Casual (20pl01) Front 3/4 — Chin/Jawline + AngelRing + Outlines
                ClearAllActors();
                ApplyOfficialOfficeDefaults(PrismCharacterGlobalManager.LightingPreset.Day, false);
                SpawnActor(20, 720002, null, "m_dress_0384_20pl01_00_m_hair_20_001_00000_2038400.prefab", 1, 1, new Vector3(0.20f, groundY, -0.35f), -35f, 0, shadowY);
                globals.ApplyTessellationToAllOwners();
                Gate("AimCamera", cam, new Vector3(0.28f, 1.32f, 1.15f), new Vector3(0.20f, 1.26f, -0.35f), 36f);
                CaptureSharpSSAA4K(cam, 2560, 1440, 1.5f, Stage5PhotoOutDir, "S01_Toru_20pl01_Simple_ChinJawline_RoomDay.png", false, false);

                // S02: Fuyuko Ornate Red Silk (18akzn) Photo Close-Up DOF — Neckline Shadow + Close Bangs Outlines
                ClearAllActors();
                ApplyOfficialOfficeDefaults(PrismCharacterGlobalManager.LightingPreset.Day, true, 5.6f, 50f);
                SpawnActor(18, null, 2163, "m_dress_2163_18akzn_00_m_hair_18_001_00000.prefab", 2, 1, new Vector3(0.20f, groundY, -0.35f), 10f, 0, shadowY);
                globals.ApplyTessellationToAllOwners();
                Vector3 fHead = GetHeadPos(activeActors[0], new Vector3(0.20f, 1.38f, -0.35f));
                Gate("AimCamera", cam, fHead + new Vector3(0.14f, 0.04f, 0.96f), fHead + new Vector3(0f, -0.02f, 0f), 28f);
                CaptureSharpSSAA4K(cam, 2160, 2160, 1.5f, Stage5PhotoOutDir, "S02_Fuyuko_18akzn_Ornate_CloseDOF_NecklineCheck.png", false, true);

                // S03: Kaho (09pl01) Full-Body Official Compare — Hair & Bangs Outline Parity vs Official Kaho Ref
                ClearAllActors();
                ApplyOfficialOfficeDefaults(PrismCharacterGlobalManager.LightingPreset.Day, false);
                SpawnActor(9, null, 12, "m_dress_0012_09pl01_00_m_hair_09_001_00000.prefab", 1, 2, new Vector3(0.20f, groundY, -0.35f), 8f, 0, shadowY);
                globals.ApplyTessellationToAllOwners();
                Gate("AimCamera", cam, new Vector3(0.28f, 1.00f, 1.58f), new Vector3(0.20f, 0.92f, -0.35f), 44f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, Stage5PhotoOutDir, "S03_Kaho_09pl01_Simple_FullBody_OfficialCompare.png", false, false);

                // S04: Hana Ornate Lattice Dress (27syou) True Dark StageLive — Dark Backdrop + Balanced Char Light + Rim/Bloom/DOF
                ClearAllActors();
                ApplyOfficialOfficeDefaults(PrismCharacterGlobalManager.LightingPreset.Day, true, 5.6f, 50f);
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.StageLive);
                SpawnActor(27, 27001, null, "m_dress_0680_27syou_00_m_hair_27_012_40680_2068000.prefab", 3, 1, new Vector3(0.20f, groundY, -0.40f), 10f, 0, shadowY);
                globals.ApplyTessellationToAllOwners();
                Vector3 hHead = GetHeadPos(activeActors[0], new Vector3(0.20f, 1.38f, -0.40f));
                Gate("AimCamera", cam, hHead + new Vector3(0.10f, -0.10f, 1.48f), hHead + new Vector3(0f, -0.22f, 0f), 38f);
                CaptureSharpSSAA4K(cam, 2160, 2160, 1.5f, Stage5PhotoOutDir, "S04_Hana_27syou_Ornate_StageLive_TrueDark.png", false, true);

                // === GROUP 2: ROOM PHOTOGRAPHY — ORNATE & SIMPLE OUTFITS (5 SHOTS) ===

                // S05: Ornate Bridal Gown — Toru (0921_bridal) by 283 Room Window (Day + Bokeh DOF, clear of coffee table)
                ClearAllActors();
                ApplyOfficialOfficeDefaults(PrismCharacterGlobalManager.LightingPreset.Day, true, 4.0f, 50f);
                SpawnActor(20, 20029, null, "m_dress_0921_bridal_00_m_hair_20_004_00000_2092100_9092100_92100.prefab", 5, 8, new Vector3(-0.08f, groundY, -0.45f), 14f, 0, shadowY);
                globals.ApplyTessellationToAllOwners();
                Vector3 bHead = GetHeadPos(activeActors[0], new Vector3(-0.08f, 1.40f, -0.45f));
                Gate("AimCamera", cam, new Vector3(0.32f, 1.12f, 1.38f), bHead + new Vector3(0f, -0.34f, 0f), 44f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, Stage5PhotoOutDir, "S05_Toru_Bridal_Ornate_RoomWindow_DayDOF.png", false, true);

                // S06: Ornate Stage Dress — Mano (2055_01kiky) in 283 Room over P-Desk (Warm Evening, clear of coffee table)
                ClearAllActors();
                ApplyOfficialOfficeDefaults(PrismCharacterGlobalManager.LightingPreset.Evening, true, 4.5f, 50f);
                SpawnActor(1, 201016, null, "m_dress_2055_01kiky_00_m_hair_01_018_00000_2205500_9205500_8205501_8205502_205500.prefab", 4, 2, new Vector3(-0.18f, groundY, -0.45f), 16f, 0, shadowY);
                globals.ApplyTessellationToAllOwners();
                Vector3 mHead = GetHeadPos(activeActors[0], new Vector3(-0.18f, 1.38f, -0.45f));
                Gate("AimCamera", cam, laptopC + new Vector3(-0.22f, 0.34f, 0.56f), mHead + new Vector3(0.02f, -0.28f, 0f), 46f);
                CaptureSharpSSAA4K(cam, 2560, 1440, 1.5f, Stage5PhotoOutDir, "S06_Mano_01kiky_Ornate_RoomDesk_Evening.png", false, true);

                // S07: Ornate Elaborate Dress — Fuyuko (2622_18usgn) in 283 Kitchen/Dining Room (Day)
                ClearAllActors();
                ApplyOfficialOfficeDefaults(PrismCharacterGlobalManager.LightingPreset.Day, true, 4.5f, 50f);
                SpawnActor(18, 318013, null, "m_dress_2622_18usgn_00_m_hair_18_031_00000_2262100_9262100_8262101_8262102_262200.prefab", 1, 2, new Vector3(-0.76f, groundY, -0.28f), 78f, 0, shadowY);
                globals.ApplyTessellationToAllOwners();
                Vector3 fkHead = GetHeadPos(activeActors[0], new Vector3(-0.76f, 1.38f, -0.28f));
                Gate("AimCamera", cam, new Vector3(1.18f, 1.15f, 0.35f), fkHead + new Vector3(0f, -0.32f, 0f), 44f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, Stage5PhotoOutDir, "S07_Fuyuko_18usgn_Ornate_KitchenRoom_Day.png", false, true);

                // S08: Simple Jersey — Toru (0896_jrsyrd) in 283 Living Room Open Carpet (Day, clear of coffee table)
                ClearAllActors();
                ApplyOfficialOfficeDefaults(PrismCharacterGlobalManager.LightingPreset.Day, false);
                SpawnActor(20, null, 896, "m_dress_0896_jrsyrd_00_m_hair_20_001_00000_2100400.prefab", 2, 1, new Vector3(-0.18f, groundY, -0.45f), 10f, 0, shadowY);
                globals.ApplyTessellationToAllOwners();
                Vector3 tjHead = GetHeadPos(activeActors[0], new Vector3(-0.18f, 1.40f, -0.45f));
                Gate("AimCamera", cam, new Vector3(0.45f, 1.08f, 1.36f), tjHead + new Vector3(0f, -0.34f, 0f), 44f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, Stage5PhotoOutDir, "S08_Toru_Jersey_Simple_RoomSofa_Day.png", false, false);

                // S09: Simple School Uniform — Rinze (0246_12sc01) in 283 Kitchen/Living Open Floor (Warm Evening, clear of table)
                ClearAllActors();
                ApplyOfficialOfficeDefaults(PrismCharacterGlobalManager.LightingPreset.Evening, true, 5.0f, 50f);
                SpawnActor(12, null, 246, "m_dress_0246_12sc01_00_m_hair_12_001_00000.prefab", 3, 4, new Vector3(-0.76f, groundY, -0.28f), 78f, 0, shadowY);
                globals.ApplyTessellationToAllOwners();
                Vector3 rHead = GetHeadPos(activeActors[0], new Vector3(-0.76f, 1.38f, -0.28f));
                Gate("AimCamera", cam, new Vector3(1.18f, 1.12f, 0.35f), rHead + new Vector3(0f, -0.34f, 0f), 44f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, Stage5PhotoOutDir, "S09_Rinze_School_Simple_RoomSofa_Evening.png", false, true);

                // === GROUP 3: CORRIDOR PHOTOGRAPHY — ORNATE & SIMPLE OUTFITS (3 SHOTS) ===

                // S10: Ornate Dress — Sakuya (2670_06gfyu) inside 283 Office Corridor (Day + Bokeh DOF)
                ClearAllActors();
                ApplyOfficialOfficeDefaults(PrismCharacterGlobalManager.LightingPreset.Day, true, 4.5f, 50f);
                SpawnActor(6, 306009, null, "m_dress_2670_06gfyu_00_m_hair_06_023_00000_2267000_9267000_8267001_8267002_267000.prefab", 5, 6, corStand, corYaw, 0, corFloorY + 0.004f);
                globals.ApplyTessellationToAllOwners();
                Vector3 skHead = GetHeadPos(activeActors[0], corStand + Vector3.up * 1.48f);
                Gate("AimCamera", cam, corCam, skHead + new Vector3(0f, -0.32f, 0f), 44f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, Stage5PhotoOutDir, "S10_Sakuya_06gfyu_Ornate_Corridor_DayDOF.png", false, true);

                // S11: Simple Casual — Meguru (0127_03srus) inside 283 Office Corridor (Warm Evening)
                ClearAllActors();
                ApplyOfficialOfficeDefaults(PrismCharacterGlobalManager.LightingPreset.Evening, true, 5.0f, 50f);
                SpawnActor(3, 3005, null, "m_dress_0127_03srus_00_m_hair_03_001_00000_12700.prefab", 2, 6, corStand, corYaw, 0, corFloorY + 0.004f);
                globals.ApplyTessellationToAllOwners();
                Vector3 mgHead = GetHeadPos(activeActors[0], corStand + Vector3.up * 1.38f);
                Gate("AimCamera", cam, corCam + new Vector3(0f, 0.08f, 0f), mgHead + new Vector3(0f, -0.24f, 0f), 46f);
                CaptureSharpSSAA4K(cam, 2560, 1440, 1.5f, Stage5PhotoOutDir, "S11_Meguru_03srus_Simple_Corridor_Evening.png", false, true);

                // S12: Two-Character Room Depth Shot (Kogane near-left + Fuyuko far-right — clear lateral separation, zero overlap!)
                ClearAllActors();
                ApplyOfficialOfficeDefaults(PrismCharacterGlobalManager.LightingPreset.Day, false);
                SpawnActor(4, 704001, null, "m_dress_0164_04pl01_00_m_hair_04_003_00000_100600.prefab", 1, 2, new Vector3(0.42f, groundY, 0.35f), 55f, 0, shadowY);
                SpawnActor(18, 718001, null, "m_dress_0021_18pl01_00_m_hair_18_001_00000.prefab", 2, 1, new Vector3(-0.78f, groundY, -0.52f), 80f, 1, shadowY);
                globals.ApplyTessellationToAllOwners();
                Gate("AimCamera", cam, new Vector3(1.68f, 1.16f, -0.05f), new Vector3(-0.18f, 1.04f, -0.10f), 46f);
                CaptureSharpSSAA4K(cam, 2560, 1440, 1.5f, Stage5PhotoOutDir, "S12_Kogane_Fuyuko_CorridorDepth_TwoShot_Day.png", false, false);

                // Reset back to clean Day Office defaults
                ApplyOfficialOfficeDefaults(PrismCharacterGlobalManager.LightingPreset.Day, false);
                Debug.Log("[Stage5_Parity] COMPLETE_12_SHOTS");
            }
            finally
            {
                globals.RestoreOfficeMaterials();
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
                ClearAllActors();
                foreach (var b in bundles.Values) if (b) b.Unload(true);
            }
        }

        const string Stage5bHybridOutDir = @"D:\283_World\_review_packs\stage5b_hybrid_mod_compare_4k\4k";

        [MenuItem("PRISM/Verify/Render Stage5b Hybrid V2 Mod Compare Pack (8 Shots)")]
        public static void BatchRenderStage5bHybridModCompare4K()
        {
            Directory.CreateDirectory(Stage5bHybridOutDir);
            PrismCharacterAssemblerEditor.Benchmark();
            DisableNonOfficialBrowFeatures();

            var table = JObject.Parse(File.ReadAllText(TablePath, Encoding.UTF8));
            foreach (var r in Object.FindObjectsByType<PrismExpressionAndMouthDriver>(FindObjectsSortMode.None))
                Object.DestroyImmediate(r.gameObject);

            var cam = Camera.main ?? Object.FindFirstObjectByType<Camera>();
            var globals = Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            if (!cam || !globals) throw new InvalidOperationException("Missing Camera or PrismCharacterGlobalManager.");
            cam.clearFlags = CameraClearFlags.Skybox;
            globals.skyMode = PrismCharacterGlobalManager.OfficeSkyMode.AnimeProceduralSkybox;
            globals.syncOfficeInterior = true;

            float floorTopY = 0f;
            bool hasCorridorFloor = false;
            Bounds corridorFloorBounds = default;
            var office = GameObject.Find("DioramaBackground_0001_0101") ?? GameObject.Find("dioramabackground_0001_0101");
            if (office)
            {
                foreach (var mr in office.GetComponentsInChildren<MeshRenderer>(true))
                {
                    if (mr.name.Equals("Office_Living_floormat", StringComparison.OrdinalIgnoreCase))
                        floorTopY = Mathf.Max(floorTopY, mr.bounds.max.y);
                    if (mr.name.StartsWith("Office_Corridor_floor", StringComparison.OrdinalIgnoreCase))
                    {
                        if (!hasCorridorFloor) { corridorFloorBounds = mr.bounds; hasCorridorFloor = true; }
                        else corridorFloorBounds.Encapsulate(mr.bounds);
                    }
                }
            }
            float groundY = -0.001f;
            float shadowY = Mathf.Max(groundY, floorTopY) + 0.004f;
            float corFloorY = hasCorridorFloor ? corridorFloorBounds.max.y : groundY;
            Vector3 corStand = hasCorridorFloor
                ? new Vector3(corridorFloorBounds.center.x, corFloorY, Mathf.Lerp(corridorFloorBounds.min.z, corridorFloorBounds.max.z, 0.32f))
                : new Vector3(-3.18f, groundY, 5.00f);
            Vector3 corCam = hasCorridorFloor
                ? new Vector3(corridorFloorBounds.center.x + 0.08f, corFloorY + 1.15f, Mathf.Min(corridorFloorBounds.max.z - 0.35f, corStand.z + 1.85f))
                : new Vector3(-3.10f, 1.15f, 6.85f);

            var bundles = new Dictionary<string, AssetBundle>();
            var activeActors = new List<GameObject>();
            var activeGraphs = new List<PlayableGraph>();
            var activeAvatars = new List<Avatar>();

            void ClearAllActors()
            {
                foreach (var g in activeGraphs) if (g.IsValid()) g.Destroy();
                foreach (var av in activeAvatars) if (av) Object.DestroyImmediate(av);
                foreach (var ac in activeActors) if (ac) Object.DestroyImmediate(ac);
                activeGraphs.Clear(); activeAvatars.Clear(); activeActors.Clear();
            }

            void SpawnActor(int cid, int? setId, int? dressResId, string prefabFallback, int poseId, int faceId, Vector3 stand, float yaw, int slotIdx, float dropShadowY)
            {
                GameObject actor = null;
                try
                {
                    actor = dressResId.HasValue
                        ? PrismCharacterAssemblerEditor.Assemble(cid, null, dressResId, null, Array.Empty<int>(), null)
                        : PrismCharacterAssemblerEditor.Assemble(cid, setId, null, null, null, null);
                }
                catch
                {
                    var prefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_PRISM/Generated/Characters/" + prefabFallback);
                    if (prefab) actor = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
                    if (!actor) throw;
                }
                actor.transform.SetPositionAndRotation(stand, Quaternion.Euler(0f, yaw, 0f));
                activeActors.Add(actor);

                var dress = actor.transform.GetChild(0);
                var anim = dress.GetComponent<Animator>();
                var avatar = (Avatar)Gate("BuildPrismHumanoidAvatar", dress.gameObject);
                activeAvatars.Add(avatar);
                anim.avatar = avatar;
                anim.applyRootMotion = false;
                anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;

                var mtTok = table["characterMotionTypes"][cid.ToString()] ?? table["characterMotionTypes"][$"{cid:00}"];
                int mt = mtTok != null ? (int)mtTok : 1;
                string poseBucket = poseId >= 100 ? "00" : $"{mt:00}";
                string hash = (string)table["poses"][poseBucket][poseId.ToString()];
                var b = LoadBundle(hash, bundles);
                var clip = b.LoadAllAssets<AnimationClip>().First();

                var graph = PlayableGraph.Create($"Stage5b_{cid}_{slotIdx}");
                activeGraphs.Add(graph);
                graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                var output = AnimationPlayableOutput.Create(graph, "Anim", anim);
                var playable = AnimationClipPlayable.Create(graph, clip);
                playable.SetApplyFootIK(true);
                output.SetSourcePlayable(playable);
                graph.Play();
                playable.SetTime(0.05f);
                graph.Evaluate(0f);

                var hips = anim.GetBoneTransform(HumanBodyBones.Hips);
                if (hips)
                {
                    Vector3 d = hips.position - stand;
                    actor.transform.position = new Vector3(stand.x - d.x, stand.y, stand.z - d.z);
                }

                var drv = actor.GetComponent<PrismExpressionAndMouthDriver>();
                if (drv)
                {
                    drv.preferredSlot = slotIdx;
                    drv.RefreshParts();
                    ApplyPerCharaPhotoFace(drv, table, cid, faceId);
                }
                Gate("SyncConstraintsAndSkin", actor);

                var clothDriver = actor.GetComponent("PrismClothAndColliderDriver");
                if (clothDriver != null)
                {
                    var m = clothDriver.GetType().GetMethod("ResetToRestAndWarmup");
                    if (m != null)
                    {
                        var ps = m.GetParameters();
                        if (ps.Length == 2) m.Invoke(clothDriver, new object[] { 24, 1f / 60f });
                        else if (ps.Length == 1) m.Invoke(clothDriver, new object[] { 24 });
                        else if (ps.Length == 0) m.Invoke(clothDriver, null);
                    }
                }
                AlignDropShadowUnderFeet(actor, dropShadowY);
            }

            Vector3 GetHeadPos(GameObject actor, Vector3 fallback)
            {
                var drv = actor ? actor.GetComponent<PrismExpressionAndMouthDriver>() : null;
                return (drv && drv.head) ? drv.head.position : fallback;
            }

            // Hybrid Enhanced Profile: keeps exact official core (CameraClipBias, OutlineController tan,
            // AngelRing (q1*q2)*q3, clean Eyebrow without GreaterDepth, unconditional TANGENT0 outlines),
            // while enabling our V2 visual upgrades: StockingSheer Fresnel, Phong Tessellation (body/dress/hair),
            // EyelidShadow, OverheadNoseSoften, and selectable self-shadow mode (7x7 Soft vs Clean Off).
            void ApplyHybridModDefaults(bool selfShadowOn, bool dofOn, float dofAp = 5.6f, float dofFocal = 50f)
            {
                globals.officialParityMode = true;
                globals.ApplyQualityTier(PrismCharacterGlobalManager.QualityTier.UltraOffline4K, cam);
                globals.enablePhongTessellation = true;
                globals.bodySkinTessFactor = 3.5f;
                globals.bodySkinPhongShape = 0.38f;
                globals.dressTessFactor = 3.5f;
                globals.dressPhongShape = 0.36f;
                globals.hairTessFactor = 2.5f;
                globals.hairPhongShape = 0.24f;
                globals.enableStockingSheer = true;
                globals.enableEyelidShadow = true;
                globals.enableOverheadNoseSoften = true;
                globals.enableAngelRingDarkBoost = false;
                globals.hairFallbackNdotL = true;
                globals.diffuseBlurOverride = selfShadowOn ? 0.105f : 0.085f;
                globals.globalMipBias = 0f;
                globals.useOfficeDayProbe = true;
                globals.useWindowSideKeyLight = false;
                globals.selfShadows = selfShadowOn;
                globals.useMainLightAsCastShadowDirection = false;
                globals.verticalShadowAngle = 30.0f;
                globals.horizontalShadowAngle = 0.0f;
                globals.shadowResolution = 4096;
                globals.shadowFilter = 3; // 16-tap 7x7 tent PCF (smoother shadow edges than 5x5)
                globals.shadowDepthBiasTexels = 1.0f;
                globals.shadowNormalBiasTexels = 2.25f;
                globals.useSoftShadowResharpen = false;
                globals.shadowRange = 10.0f;
                globals.terminatorFix = true;
                globals.outlineAdjust = 0.7f;
                globals.outlineResizeRate = 0.5f;
                globals.officialDefaultHairRadius = 0.12f;
                globals.officialHairCenterNudge = new Vector3(0f, 0.008f, 0.018f);
                globals.restoreOfficialHairRingColor = true;
                globals.enablePhotoDof = dofOn;
                globals.dofAutoFocusCharacter = true;
                globals.dofAperture = dofAp;
                globals.dofFocalLength = dofFocal;
                globals.enableLdrBloom = false;
                globals.SetRimEnvironment(PrismCharacterGlobalManager.RimEnvironmentMode.Off, 0f, 0.85f);
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
            }

            try
            {
                // M01: Kaho (09pl01) — Hybrid V2 + 7x7 Soft SelfShadow (check armpit silhouette + neck shadow smoothness!)
                ClearAllActors();
                ApplyHybridModDefaults(true, false);
                SpawnActor(9, null, 12, "m_dress_0012_09pl01_00_m_hair_09_001_00000.prefab", 1, 2, new Vector3(0.20f, groundY, -0.35f), 8f, 0, shadowY);
                globals.ApplyTessellationToAllOwners();
                Gate("AimCamera", cam, new Vector3(0.28f, 1.00f, 1.58f), new Vector3(0.20f, 0.92f, -0.35f), 44f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, Stage5bHybridOutDir, "M01_Kaho_Hybrid_SoftShadow7x7.png", false, false);

                // M02: Kaho (09pl01) — Hybrid V2 + Clean No SelfShadow (Stage 3 style: 0% jagged shadows, crisp anime look!)
                ApplyHybridModDefaults(false, false);
                globals.ApplyTessellationToAllOwners();
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, Stage5bHybridOutDir, "M02_Kaho_Hybrid_CleanNoSelfShadow.png", false, false);

                // M03: Toru Jersey (0896_jrsyrd) — Hybrid V2 + 7x7 Soft SelfShadow (check collarbone/chest!)
                ClearAllActors();
                ApplyHybridModDefaults(true, false);
                SpawnActor(20, null, 896, "m_dress_0896_jrsyrd_00_m_hair_20_001_00000_2100400.prefab", 2, 1, new Vector3(-0.18f, groundY, -0.45f), 10f, 0, shadowY);
                globals.ApplyTessellationToAllOwners();
                Vector3 tjHead = GetHeadPos(activeActors[0], new Vector3(-0.18f, 1.40f, -0.45f));
                Gate("AimCamera", cam, new Vector3(0.45f, 1.08f, 1.36f), tjHead + new Vector3(0f, -0.34f, 0f), 44f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, Stage5bHybridOutDir, "M03_ToruJersey_Hybrid_SoftShadow7x7.png", false, false);

                // M04: Toru Jersey (0896_jrsyrd) — Hybrid V2 + Clean No SelfShadow (check collarbone/chest smoothness!)
                ApplyHybridModDefaults(false, false);
                globals.ApplyTessellationToAllOwners();
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, Stage5bHybridOutDir, "M04_ToruJersey_Hybrid_CleanNoSelfShadow.png", false, false);

                // M05: Kogane + Fuyuko Two-Shot — Hybrid V2 (check Kogane smooth ponytail + Fuyuko translucent stockings!)
                ClearAllActors();
                ApplyHybridModDefaults(false, false);
                SpawnActor(4, 704001, null, "m_dress_0164_04pl01_00_m_hair_04_003_00000_100600.prefab", 1, 2, new Vector3(0.42f, groundY, 0.35f), 55f, 0, shadowY);
                SpawnActor(18, 718001, null, "m_dress_0021_18pl01_00_m_hair_18_001_00000.prefab", 2, 1, new Vector3(-0.78f, groundY, -0.52f), 80f, 1, shadowY);
                globals.ApplyTessellationToAllOwners();
                Gate("AimCamera", cam, new Vector3(1.68f, 1.16f, -0.05f), new Vector3(-0.18f, 1.04f, -0.10f), 46f);
                CaptureSharpSSAA4K(cam, 2560, 1440, 1.5f, Stage5bHybridOutDir, "M05_Kogane_Fuyuko_Hybrid_Ponytail_StockingSheer.png", false, false);

                // M06: Toru Front 3/4 — Hybrid V2 Regression Check (verify chin-neck jawline stays 100% clean with Tess ON!)
                ClearAllActors();
                ApplyHybridModDefaults(false, false);
                SpawnActor(20, 720002, null, "m_dress_0384_20pl01_00_m_hair_20_001_00000_2038400.prefab", 1, 1, new Vector3(0.20f, groundY, -0.35f), -35f, 0, shadowY);
                globals.ApplyTessellationToAllOwners();
                Gate("AimCamera", cam, new Vector3(0.28f, 1.32f, 1.15f), new Vector3(0.20f, 1.26f, -0.35f), 36f);
                CaptureSharpSSAA4K(cam, 2560, 1440, 1.5f, Stage5bHybridOutDir, "M06_Toru_20pl01_Hybrid_ChinCheck.png", false, false);

                // M07: Fuyuko 18AKZN Close-Up DOF — Hybrid V2 (check neckline + bangs + eyelid shadow!)
                ClearAllActors();
                ApplyHybridModDefaults(false, true, 5.6f, 50f);
                SpawnActor(18, null, 2163, "m_dress_2163_18akzn_00_m_hair_18_001_00000.prefab", 2, 1, new Vector3(0.20f, groundY, -0.35f), 10f, 0, shadowY);
                globals.ApplyTessellationToAllOwners();
                Vector3 fHead = GetHeadPos(activeActors[0], new Vector3(0.20f, 1.38f, -0.35f));
                Gate("AimCamera", cam, fHead + new Vector3(0.14f, 0.04f, 0.96f), fHead + new Vector3(0f, -0.02f, 0f), 28f);
                CaptureSharpSSAA4K(cam, 2160, 2160, 1.5f, Stage5bHybridOutDir, "M07_Fuyuko_18akzn_Hybrid_CloseDOF.png", false, true);

                // M08: Sakuya Ornate Corridor DOF — Hybrid V2 (check ornate dress + smooth silhouettes in corridor!)
                ClearAllActors();
                ApplyHybridModDefaults(false, true, 4.5f, 50f);
                SpawnActor(6, 306009, null, "m_dress_2670_06gfyu_00_m_hair_06_023_00000_2267000_9267000_8267001_8267002_267000.prefab", 5, 6, corStand, 8f, 0, corFloorY + 0.004f);
                globals.ApplyTessellationToAllOwners();
                Vector3 skHead = GetHeadPos(activeActors[0], corStand + Vector3.up * 1.48f);
                Gate("AimCamera", cam, corCam, skHead + new Vector3(0f, -0.32f, 0f), 44f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, Stage5bHybridOutDir, "M08_Sakuya_06gfyu_Hybrid_CorridorDOF.png", false, true);

                // Reset clean defaults
                globals.enableStockingSheer = false;
                globals.enableEyelidShadow = false;
                globals.enableOverheadNoseSoften = false;
                globals.diffuseBlurOverride = 0f;
                globals.enablePhongTessellation = false;
                globals.enablePhotoDof = false;
                Debug.Log("[Stage5b_Hybrid] COMPLETE_8_SHOTS");
            }
            finally
            {
                globals.RestoreOfficeMaterials();
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
                ClearAllActors();
                foreach (var b in bundles.Values) if (b) b.Unload(true);
            }
        }

        const string Stage5cSheerOutDir = @"D:\283_World\_review_packs\stage5c_new_sheer_translucent_4k\4k";

        [MenuItem("PRISM/Verify/Render Stage5c New Translucent & Balanced 4K Pack (8 Shots)")]
        public static void BatchRenderStage5cNewSheerAndTranslucent4K()
        {
            Directory.CreateDirectory(Stage5cSheerOutDir);
            PrismCharacterAssemblerEditor.Benchmark();
            DisableNonOfficialBrowFeatures();

            var table = JObject.Parse(File.ReadAllText(TablePath, Encoding.UTF8));
            foreach (var r in Object.FindObjectsByType<PrismExpressionAndMouthDriver>(FindObjectsSortMode.None))
                Object.DestroyImmediate(r.gameObject);

            var cam = Camera.main ?? Object.FindFirstObjectByType<Camera>();
            var globals = Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            if (!cam || !globals) throw new InvalidOperationException("Missing Camera or PrismCharacterGlobalManager.");
            cam.clearFlags = CameraClearFlags.Skybox;
            globals.skyMode = PrismCharacterGlobalManager.OfficeSkyMode.AnimeProceduralSkybox;
            globals.syncOfficeInterior = true;

            float floorTopY = 0f;
            bool hasCorridorFloor = false;
            Bounds corridorFloorBounds = default;
            var office = GameObject.Find("DioramaBackground_0001_0101") ?? GameObject.Find("dioramabackground_0001_0101");
            if (office)
            {
                foreach (var mr in office.GetComponentsInChildren<MeshRenderer>(true))
                {
                    if (mr.name.Equals("Office_Living_floormat", StringComparison.OrdinalIgnoreCase))
                        floorTopY = Mathf.Max(floorTopY, mr.bounds.max.y);
                    if (mr.name.StartsWith("Office_Corridor_floor", StringComparison.OrdinalIgnoreCase))
                    {
                        if (!hasCorridorFloor) { corridorFloorBounds = mr.bounds; hasCorridorFloor = true; }
                        else corridorFloorBounds.Encapsulate(mr.bounds);
                    }
                }
            }
            float groundY = -0.001f;
            float shadowY = Mathf.Max(groundY, floorTopY) + 0.004f;
            float corFloorY = hasCorridorFloor ? corridorFloorBounds.max.y : groundY;
            Vector3 corStand = hasCorridorFloor
                ? new Vector3(corridorFloorBounds.center.x, corFloorY, Mathf.Lerp(corridorFloorBounds.min.z, corridorFloorBounds.max.z, 0.32f))
                : new Vector3(-3.18f, groundY, 5.00f);
            Vector3 corCam = hasCorridorFloor
                ? new Vector3(corridorFloorBounds.center.x + 0.08f, corFloorY + 1.15f, Mathf.Min(corridorFloorBounds.max.z - 0.35f, corStand.z + 1.85f))
                : new Vector3(-3.10f, 1.15f, 6.85f);

            var bundles = new Dictionary<string, AssetBundle>();
            var activeActors = new List<GameObject>();
            var activeGraphs = new List<PlayableGraph>();
            var activeAvatars = new List<Avatar>();

            void ClearAllActors()
            {
                foreach (var g in activeGraphs) if (g.IsValid()) g.Destroy();
                foreach (var av in activeAvatars) if (av) Object.DestroyImmediate(av);
                foreach (var ac in activeActors) if (ac) Object.DestroyImmediate(ac);
                activeGraphs.Clear(); activeAvatars.Clear(); activeActors.Clear();
            }

            void SpawnActor(int cid, int? setId, string prefabFallback, int poseId, int faceId, Vector3 stand, float yaw, int slotIdx, float dropShadowY)
            {
                GameObject actor = null;
                if (setId.HasValue)
                {
                    try { actor = PrismCharacterAssemblerEditor.Assemble(cid, setId, null, null, null, null); }
                    catch (Exception ex) { Debug.LogWarning($"[Stage5c] Assemble fallback cid={cid} set={setId}: {ex.Message}"); }
                }
                if (!actor && !string.IsNullOrEmpty(prefabFallback))
                {
                    var prefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_PRISM/Generated/Characters/" + prefabFallback);
                    if (prefab) actor = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
                }
                if (!actor) throw new InvalidOperationException($"Failed to spawn cid={cid} prefab={prefabFallback}");
                actor.transform.SetPositionAndRotation(stand, Quaternion.Euler(0f, yaw, 0f));
                activeActors.Add(actor);

                var dress = actor.transform.GetChild(0);
                var anim = dress.GetComponent<Animator>();
                var avatar = (Avatar)Gate("BuildPrismHumanoidAvatar", dress.gameObject);
                activeAvatars.Add(avatar);
                anim.avatar = avatar;
                anim.applyRootMotion = false;
                anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;

                var mtTok = table["characterMotionTypes"][cid.ToString()] ?? table["characterMotionTypes"][$"{cid:00}"];
                int mt = mtTok != null ? (int)mtTok : 1;
                string poseBucket = poseId >= 100 ? "00" : $"{mt:00}";
                string hash = (string)table["poses"][poseBucket][poseId.ToString()];
                var b = LoadBundle(hash, bundles);
                var clip = b.LoadAllAssets<AnimationClip>().First();

                var graph = PlayableGraph.Create($"Stage5c_{cid}_{slotIdx}");
                activeGraphs.Add(graph);
                graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                var output = AnimationPlayableOutput.Create(graph, "Anim", anim);
                var playable = AnimationClipPlayable.Create(graph, clip);
                playable.SetApplyFootIK(true);
                output.SetSourcePlayable(playable);
                graph.Play();
                playable.SetTime(0.05f);
                graph.Evaluate(0f);

                var hips = anim.GetBoneTransform(HumanBodyBones.Hips);
                if (hips)
                {
                    Vector3 d = hips.position - stand;
                    actor.transform.position = new Vector3(stand.x - d.x, stand.y, stand.z - d.z);
                }

                var drv = actor.GetComponent<PrismExpressionAndMouthDriver>();
                if (drv)
                {
                    drv.preferredSlot = slotIdx;
                    drv.RefreshParts();
                    ApplyPerCharaPhotoFace(drv, table, cid, faceId);
                }
                Gate("SyncConstraintsAndSkin", actor);

                var clothDriver = actor.GetComponent("PrismClothAndColliderDriver");
                if (clothDriver != null)
                {
                    var m = clothDriver.GetType().GetMethod("ResetToRestAndWarmup");
                    if (m != null)
                    {
                        var ps = m.GetParameters();
                        if (ps.Length == 2) m.Invoke(clothDriver, new object[] { 24, 1f / 60f });
                        else if (ps.Length == 1) m.Invoke(clothDriver, new object[] { 24 });
                        else if (ps.Length == 0) m.Invoke(clothDriver, null);
                    }
                }
                AlignDropShadowUnderFeet(actor, dropShadowY);
            }

            Vector3 GetHeadPos(GameObject actor, Vector3 fallback)
            {
                var drv = actor ? actor.GetComponent<PrismExpressionAndMouthDriver>() : null;
                return (drv && drv.head) ? drv.head.position : fallback;
            }

            // Balanced 4K Profile: Official lighting & selfShadows ON (16-tap 7x7 soft PCF so characters NEVER wash out
            // too white!), gentle Phong Tessellation (0.28/0.32/0.22 so curves stay silky without chin-neck bulge),
            // StockingSheer OFF (let modern costumes speak naturally!), EyelidShadow + OverheadNoseSoften ON.
            void ApplyBalanced4K(PrismCharacterGlobalManager.LightingPreset preset, bool dofOn, float dofAp = 5.0f, float dofFocal = 50f)
            {
                globals.officialParityMode = true;
                globals.ApplyQualityTier(PrismCharacterGlobalManager.QualityTier.UltraOffline4K, cam);
                globals.enablePhongTessellation = true;
                globals.bodySkinTessFactor = 3.5f;
                globals.bodySkinPhongShape = 0.28f;
                globals.dressTessFactor = 3.5f;
                globals.dressPhongShape = 0.32f;
                globals.hairTessFactor = 2.5f;
                globals.hairPhongShape = 0.22f;
                globals.enableStockingSheer = false;
                globals.enableEyelidShadow = true;
                globals.enableOverheadNoseSoften = true;
                globals.enableAngelRingDarkBoost = false;
                globals.diffuseBlurOverride = 0.085f;
                globals.globalMipBias = 0f;
                globals.useOfficeDayProbe = true;
                globals.useWindowSideKeyLight = false;
                globals.selfShadows = true;
                globals.useMainLightAsCastShadowDirection = false;
                globals.verticalShadowAngle = 30.0f;
                globals.horizontalShadowAngle = 0.0f;
                globals.shadowResolution = 4096;
                globals.shadowFilter = 3; // 16-tap 7x7 tent PCF
                globals.shadowDepthBiasTexels = 1.0f;
                globals.shadowNormalBiasTexels = 2.0f;
                globals.useSoftShadowResharpen = false;
                globals.shadowRange = 10.0f;
                globals.terminatorFix = true;
                globals.outlineAdjust = 0.7f;
                globals.outlineResizeRate = 0.5f;
                globals.officialDefaultHairRadius = 0.12f;
                globals.officialHairCenterNudge = new Vector3(0f, 0.008f, 0.018f);
                globals.restoreOfficialHairRingColor = true;
                globals.enablePhotoDof = dofOn;
                globals.dofAutoFocusCharacter = true;
                globals.dofAperture = dofAp;
                globals.dofFocalLength = dofFocal;
                globals.enableLdrBloom = false;
                globals.SetRimEnvironment(PrismCharacterGlobalManager.RimEnvironmentMode.Off, 0f, 0.85f);
                globals.SetPreset(preset);
            }

            try
            {
                // N01: Nichika 2784_24wsdr (5 semi-transparent fabric layers!) — 283 Room Day + DOF
                ClearAllActors();
                ApplyBalanced4K(PrismCharacterGlobalManager.LightingPreset.Day, true, 4.5f, 50f);
                SpawnActor(24, 324015, "m_dress_2784_24wsdr_00_m_hair_24_029_00000_2278400_9278400_8278401_8278402_278400.prefab", 100, 6, new Vector3(-0.15f, groundY, -0.45f), 12f, 0, shadowY);
                globals.ApplyTessellationToAllOwners();
                Vector3 h1 = GetHeadPos(activeActors[0], new Vector3(-0.15f, 1.38f, -0.45f));
                Gate("AimCamera", cam, new Vector3(0.35f, 1.08f, 1.45f), h1 + new Vector3(0f, -0.34f, 0f), 44f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, Stage5cSheerOutDir, "N01_Nichika_2784wsdr_5LayerSheer_RoomDay.png", false, true);

                // N02: Luca 2684_utkt02 (modern translucent chiffon/organza) — 283 Corridor Day + DOF
                ClearAllActors();
                ApplyBalanced4K(PrismCharacterGlobalManager.LightingPreset.Day, true, 4.5f, 50f);
                SpawnActor(26, 226023, "m_dress_2684_utkt02_00_m_hair_26_020_00000_2268400_9268400_268400.prefab", 5, 5, corStand, 8f, 0, corFloorY + 0.004f);
                globals.ApplyTessellationToAllOwners();
                Vector3 h2 = GetHeadPos(activeActors[0], corStand + Vector3.up * 1.42f);
                Gate("AimCamera", cam, corCam, h2 + new Vector3(0f, -0.32f, 0f), 44f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, Stage5cSheerOutDir, "N02_Luca_2684utkt02_Translucent_CorridorDay.png", false, true);

                // N03: Fuyuko 2643_vltdmd (newer 2026 Valentine maid sheer/tights) — Kitchen/Living Day + DOF
                ClearAllActors();
                ApplyBalanced4K(PrismCharacterGlobalManager.LightingPreset.Day, true, 4.5f, 50f);
                SpawnActor(18, null, "m_dress_2643_vltdmd_00_m_hair_18_008_00000_264300.prefab", 2, 2, new Vector3(-0.76f, groundY, -0.28f), 78f, 0, shadowY);
                globals.ApplyTessellationToAllOwners();
                Vector3 h3 = GetHeadPos(activeActors[0], new Vector3(-0.76f, 1.38f, -0.28f));
                Gate("AimCamera", cam, new Vector3(1.18f, 1.12f, 0.35f), h3 + new Vector3(0f, -0.34f, 0f), 44f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, Stage5cSheerOutDir, "N03_Fuyuko_2643vltdmd_NewMaidSheer_KitchenDay.png", false, true);

                // N04: Mamimi 2262_05anwh (pure alpha-blended sheer lace) — 283 Room Evening + DOF
                ClearAllActors();
                ApplyBalanced4K(PrismCharacterGlobalManager.LightingPreset.Evening, true, 4.5f, 50f);
                SpawnActor(5, null, "m_dress_2262_05anwh_00_m_hair_05_026_42262_2226200_9226200.prefab", 3, 5, new Vector3(-0.15f, groundY, -0.45f), 14f, 0, shadowY);
                globals.ApplyTessellationToAllOwners();
                Vector3 h4 = GetHeadPos(activeActors[0], new Vector3(-0.15f, 1.40f, -0.45f));
                Gate("AimCamera", cam, new Vector3(0.38f, 1.06f, 1.46f), h4 + new Vector3(0f, -0.34f, 0f), 44f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, Stage5cSheerOutDir, "N04_Mamimi_2262anwh_SheerLace_RoomEvening.png", false, true);

                // N05: Koito 2152_22wyrf (newer sheer tulle/stocking) — 283 Corridor Evening + DOF
                ClearAllActors();
                ApplyBalanced4K(PrismCharacterGlobalManager.LightingPreset.Evening, true, 4.5f, 50f);
                SpawnActor(22, null, "m_dress_2152_22wyrf_00_m_hair_22_006_42152_2215200_215200.prefab", 4, 7, corStand, 10f, 0, corFloorY + 0.004f);
                globals.ApplyTessellationToAllOwners();
                Vector3 h5 = GetHeadPos(activeActors[0], corStand + Vector3.up * 1.32f);
                Gate("AimCamera", cam, corCam, h5 + new Vector3(0f, -0.30f, 0f), 44f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, Stage5cSheerOutDir, "N05_Koito_2152wyrf_SheerTulle_CorridorEvening.png", false, true);

                // N06: Yuika 2128_cscn01 (iridescent translucent crystal fabric) — 283 Room Day + DOF
                ClearAllActors();
                ApplyBalanced4K(PrismCharacterGlobalManager.LightingPreset.Day, true, 4.5f, 50f);
                SpawnActor(7, null, "m_dress_2128_cscn01_00_m_hair_07_002_00000_212800.prefab", 6, 6, new Vector3(-0.76f, groundY, -0.28f), 76f, 0, shadowY);
                globals.ApplyTessellationToAllOwners();
                Vector3 h6 = GetHeadPos(activeActors[0], new Vector3(-0.76f, 1.38f, -0.28f));
                Gate("AimCamera", cam, new Vector3(1.18f, 1.12f, 0.35f), h6 + new Vector3(0f, -0.32f, 0f), 44f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, Stage5cSheerOutDir, "N06_Yuika_2128cscn01_IridescentSheer_KitchenDay.png", false, true);

                // N07: Fuyuko 2282_anbd18 (3 semi-transparent layers + modern tights) — 283 Room Day
                ClearAllActors();
                ApplyBalanced4K(PrismCharacterGlobalManager.LightingPreset.Day, true, 4.5f, 50f);
                SpawnActor(18, 418012, "m_dress_2282_anbd18_00_m_hair_18_026_00000_9223300_228200.prefab", 2, 1, new Vector3(-0.15f, groundY, -0.45f), 10f, 0, shadowY);
                globals.ApplyTessellationToAllOwners();
                Vector3 h7 = GetHeadPos(activeActors[0], new Vector3(-0.15f, 1.38f, -0.45f));
                Gate("AimCamera", cam, new Vector3(0.32f, 1.06f, 1.48f), h7 + new Vector3(0f, -0.36f, 0f), 44f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, Stage5cSheerOutDir, "N07_Fuyuko_2282anbd18_3LayerSheer_RoomDay.png", false, true);

                // N08: Toru Chin + Balanced Shadow Regression (bodySkinPhongShape=0.28 + 7x7 Soft Shadow ON!)
                ClearAllActors();
                ApplyBalanced4K(PrismCharacterGlobalManager.LightingPreset.Day, false);
                SpawnActor(20, 720002, "m_dress_0384_20pl01_00_m_hair_20_001_00000_2038400.prefab", 1, 1, new Vector3(0.20f, groundY, -0.35f), -35f, 0, shadowY);
                globals.ApplyTessellationToAllOwners();
                Gate("AimCamera", cam, new Vector3(0.28f, 1.32f, 1.15f), new Vector3(0.20f, 1.26f, -0.35f), 36f);
                CaptureSharpSSAA4K(cam, 2560, 1440, 1.5f, Stage5cSheerOutDir, "N08_Toru_Balanced4K_ChinShadowCheck.png", false, false);

                globals.diffuseBlurOverride = 0f;
                globals.enablePhotoDof = false;
                Debug.Log("[Stage5c_Sheer] COMPLETE_8_SHOTS");
            }
            finally
            {
                globals.RestoreOfficeMaterials();
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
                ClearAllActors();
                foreach (var b in bundles.Values) if (b) b.Unload(true);
            }
        }

        const string Stage5dOutDir = @"D:\283_World\_review_packs\stage5d_sheer_tess_test_4k\4k";

        [MenuItem("PRISM/Render Stage 5d Sheer Cloth Tess Test 4K")]
        public static void BatchRenderStage5dSheerTessTest4K()
        {
            Directory.CreateDirectory(Stage5dOutDir);
            PrismCharacterAssemblerEditor.Benchmark();
            DisableNonOfficialBrowFeatures();
            var table = JObject.Parse(File.ReadAllText(TablePath, Encoding.UTF8));
            foreach (var r in Object.FindObjectsByType<PrismExpressionAndMouthDriver>(FindObjectsSortMode.None))
                Object.DestroyImmediate(r.gameObject);

            var cam = Camera.main ?? Object.FindFirstObjectByType<Camera>();
            var globals = Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            if (!cam || !globals) throw new InvalidOperationException("Missing Camera or PrismCharacterGlobalManager.");
            cam.clearFlags = CameraClearFlags.Skybox;
            globals.skyMode = PrismCharacterGlobalManager.OfficeSkyMode.AnimeProceduralSkybox;
            globals.syncOfficeInterior = true;

            float floorTopY = 0f;
            bool hasCorridorFloor = false;
            Bounds corridorFloorBounds = default;
            var office = GameObject.Find("DioramaBackground_0001_0101") ?? GameObject.Find("dioramabackground_0001_0101");
            if (office)
            {
                foreach (var mr in office.GetComponentsInChildren<MeshRenderer>(true))
                {
                    if (mr.name.Equals("Office_Living_floormat", StringComparison.OrdinalIgnoreCase))
                        floorTopY = Mathf.Max(floorTopY, mr.bounds.max.y);
                    if (mr.name.StartsWith("Office_Corridor_floor", StringComparison.OrdinalIgnoreCase))
                    {
                        if (!hasCorridorFloor) { corridorFloorBounds = mr.bounds; hasCorridorFloor = true; }
                        else corridorFloorBounds.Encapsulate(mr.bounds);
                    }
                }
            }
            float groundY = -0.001f;
            float shadowY = Mathf.Max(groundY, floorTopY) + 0.004f;
            float corFloorY = hasCorridorFloor ? corridorFloorBounds.max.y : groundY;
            Vector3 corStand = hasCorridorFloor
                ? new Vector3(corridorFloorBounds.center.x, corFloorY, Mathf.Lerp(corridorFloorBounds.min.z, corridorFloorBounds.max.z, 0.32f))
                : new Vector3(-3.18f, groundY, 5.00f);
            Vector3 corCam = hasCorridorFloor
                ? new Vector3(corridorFloorBounds.center.x + 0.08f, corFloorY + 1.15f, Mathf.Min(corridorFloorBounds.max.z - 0.35f, corStand.z + 1.85f))
                : new Vector3(-3.10f, 1.15f, 6.85f);

            var bundles = new Dictionary<string, AssetBundle>();
            var activeActors = new List<GameObject>();
            var activeGraphs = new List<PlayableGraph>();
            var activeAvatars = new List<Avatar>();

            void ClearAllActors()
            {
                foreach (var g in activeGraphs) if (g.IsValid()) g.Destroy();
                foreach (var av in activeAvatars) if (av) Object.DestroyImmediate(av);
                foreach (var ac in activeActors) if (ac) Object.DestroyImmediate(ac);
                activeGraphs.Clear(); activeAvatars.Clear(); activeActors.Clear();
            }

            void SpawnActor(int cid, int? setId, string prefabFallback, int poseId, int faceId, Vector3 stand, float yaw, int slotIdx, float dropShadowY)
            {
                GameObject actor = null;
                if (!string.IsNullOrEmpty(prefabFallback))
                {
                    var prefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_PRISM/Generated/Characters/" + prefabFallback);
                    if (prefab) actor = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
                }
                if (!actor && setId.HasValue)
                    actor = PrismCharacterAssemblerEditor.Assemble(cid, setId, null, null, null, null);
                if (!actor) throw new InvalidOperationException($"Failed to spawn cid={cid} set={setId}");
                actor.transform.SetPositionAndRotation(stand, Quaternion.Euler(0f, yaw, 0f));
                activeActors.Add(actor);

                var dress = actor.transform.GetChild(0);
                var anim = dress.GetComponent<Animator>();
                var avatar = (Avatar)Gate("BuildPrismHumanoidAvatar", dress.gameObject);
                activeAvatars.Add(avatar);
                anim.avatar = avatar;
                anim.applyRootMotion = false;
                anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;

                var mtTok = table["characterMotionTypes"][cid.ToString()] ?? table["characterMotionTypes"][$"{cid:00}"];
                int mt = mtTok != null ? (int)mtTok : 1;
                string poseBucket = poseId >= 100 ? "00" : $"{mt:00}";
                string hash = (string)table["poses"][poseBucket][poseId.ToString()];
                var b = LoadBundle(hash, bundles);
                var clip = b.LoadAllAssets<AnimationClip>().First();

                var graph = PlayableGraph.Create($"Stage5d_{cid}_{slotIdx}");
                activeGraphs.Add(graph);
                graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                var output = AnimationPlayableOutput.Create(graph, "Anim", anim);
                var playable = AnimationClipPlayable.Create(graph, clip);
                playable.SetApplyFootIK(true);
                output.SetSourcePlayable(playable);
                graph.Play();
                playable.SetTime(0.05f);
                graph.Evaluate(0f);

                var hips = anim.GetBoneTransform(HumanBodyBones.Hips);
                if (hips)
                {
                    Vector3 d = hips.position - stand;
                    actor.transform.position = new Vector3(stand.x - d.x, stand.y, stand.z - d.z);
                }

                var drv = actor.GetComponent<PrismExpressionAndMouthDriver>();
                if (drv)
                {
                    drv.preferredSlot = slotIdx;
                    drv.RefreshParts();
                    ApplyPerCharaPhotoFace(drv, table, cid, faceId);
                }
                Gate("SyncConstraintsAndSkin", actor);

                var clothDriver = actor.GetComponent("PrismClothAndColliderDriver");
                if (clothDriver != null)
                {
                    var m = clothDriver.GetType().GetMethod("ResetToRestAndWarmup");
                    if (m != null)
                    {
                        var ps = m.GetParameters();
                        if (ps.Length == 2) m.Invoke(clothDriver, new object[] { 24, 1f / 60f });
                        else if (ps.Length == 1) m.Invoke(clothDriver, new object[] { 24 });
                        else if (ps.Length == 0) m.Invoke(clothDriver, null);
                    }
                }
                AlignDropShadowUnderFeet(actor, dropShadowY);
            }

            Vector3 GetHeadPos(GameObject actor, Vector3 fallback)
            {
                var drv = actor ? actor.GetComponent<PrismExpressionAndMouthDriver>() : null;
                return (drv && drv.head) ? drv.head.position : fallback;
            }

            void ApplyTier1WithSheerTess(bool dofOn = true)
            {
                globals.officialParityMode = true;
                globals.ApplyQualityTier(PrismCharacterGlobalManager.QualityTier.UltraOffline4K, cam);
                globals.enableSheerClothTessellation = true;
                globals.sheerClothTessFactor = 3.0f;
                globals.sheerClothPhongShape = 0.28f;
                globals.enableClothOutlinePushback = true;
                globals.useOfficeDayProbe = true;
                globals.useWindowSideKeyLight = false;
                globals.selfShadows = true;
                globals.useMainLightAsCastShadowDirection = false;
                globals.verticalShadowAngle = 30.0f;
                globals.horizontalShadowAngle = 0.0f;
                globals.useSoftShadowResharpen = false;
                globals.shadowRange = 10.0f;
                globals.terminatorFix = true;
                globals.outlineAdjust = 0.7f;
                globals.outlineResizeRate = 0.5f;
                globals.officialDefaultHairRadius = 0.12f;
                globals.officialHairCenterNudge = new Vector3(0f, 0.008f, 0.018f);
                globals.restoreOfficialHairRingColor = true;
                globals.enablePhotoDof = dofOn;
                globals.dofAutoFocusCharacter = true;
                globals.dofAperture = 4.5f;
                globals.dofFocalLength = 50f;
                globals.enableLdrBloom = false;
                globals.SetRimEnvironment(PrismCharacterGlobalManager.RimEnvironmentMode.Off, 0f, 0.85f);
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
            }

            try
            {
                // T01: Luca 2684_utkt02 (exact N02 framing) — puff sleeves & iridescent wrap skirt smoothing test
                ClearAllActors();
                ApplyTier1WithSheerTess(true);
                SpawnActor(26, 226023, "m_dress_2684_utkt02_00_m_hair_26_020_00000_2268400_9268400_268400.prefab", 5, 5, corStand, 8f, 0, corFloorY + 0.004f);
                globals.ApplyTessellationToAllOwners();
                Vector3 h1 = GetHeadPos(activeActors[0], corStand + Vector3.up * 1.42f);
                Gate("AimCamera", cam, corCam, h1 + new Vector3(0f, -0.32f, 0f), 44f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, Stage5dOutDir, "T01_Luca_2684utkt02_SheerTessON_CorridorDay.png", false, true);

                // T02: Nichika 2784_24wsdr (exact N01 framing) — 5-layer translucent skirt & frills check
                ClearAllActors();
                ApplyTier1WithSheerTess(true);
                SpawnActor(24, 324015, "m_dress_2784_24wsdr_00_m_hair_24_029_00000_2278400_9278400_8278401_8278402_278400.prefab", 100, 6, new Vector3(-0.15f, groundY, -0.45f), 12f, 0, shadowY);
                globals.ApplyTessellationToAllOwners();
                Vector3 h2 = GetHeadPos(activeActors[0], new Vector3(-0.15f, 1.38f, -0.45f));
                Gate("AimCamera", cam, new Vector3(0.35f, 1.08f, 1.45f), h2 + new Vector3(0f, -0.34f, 0f), 44f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, Stage5dOutDir, "T02_Nichika_2784wsdr_SheerTessON_RoomDay.png", false, true);

                // T03: Hana 27SYOU (historical double-layer slit + gingham cutout puff sleeve stress test!)
                ClearAllActors();
                ApplyTier1WithSheerTess(false);
                SpawnActor(27, 27001, null, 3, 6, new Vector3(0.20f, groundY, -0.40f), 8f, 0, shadowY);
                globals.ApplyTessellationToAllOwners();
                Gate("AimCamera", cam, new Vector3(0.32f, 0.96f, 1.38f), new Vector3(0.20f, 0.92f, -0.40f), 42f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, Stage5dOutDir, "T03_Hana_27syou_GinghamSlit_SheerTessStress.png", false, false);

                // T04: Fuyuko 2643_vltdmd (exact N03 framing) — sheer black lace cuff & translucent grey petticoat
                ClearAllActors();
                ApplyTier1WithSheerTess(true);
                SpawnActor(18, null, "m_dress_2643_vltdmd_00_m_hair_18_008_00000_264300.prefab", 2, 2, new Vector3(-0.76f, groundY, -0.28f), 78f, 0, shadowY);
                globals.ApplyTessellationToAllOwners();
                Vector3 h4 = GetHeadPos(activeActors[0], new Vector3(-0.76f, 1.38f, -0.28f));
                Gate("AimCamera", cam, new Vector3(1.18f, 1.12f, 0.35f), h4 + new Vector3(0f, -0.34f, 0f), 44f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, Stage5dOutDir, "T04_Fuyuko_2643vltdmd_SheerTessON_KitchenDay.png", false, true);

                Debug.Log("[Stage5d_SheerTess] COMPLETE_4_SHOTS");
            }
            finally
            {
                globals.RestoreOfficeMaterials();
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
                ClearAllActors();
                foreach (var b in bundles.Values) if (b) b.Unload(true);
            }
        }

        const string Stage6OutDir = @"D:\283_World\_review_packs\stage6_final_closeout_4k\4k";

        [MenuItem("PRISM/Render Stage 6 Final Closeout 4K")]
        public static void BatchRenderStage6FinalCloseout4K()
        {
            Directory.CreateDirectory(Stage6OutDir);
            PrismCharacterAssemblerEditor.Benchmark();
            DisableNonOfficialBrowFeatures();
            var table = JObject.Parse(File.ReadAllText(TablePath, Encoding.UTF8));
            foreach (var r in Object.FindObjectsByType<PrismExpressionAndMouthDriver>(FindObjectsSortMode.None))
                Object.DestroyImmediate(r.gameObject);

            var cam = Camera.main ?? Object.FindFirstObjectByType<Camera>();
            var globals = Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            if (!cam || !globals) throw new InvalidOperationException("Missing Camera or PrismCharacterGlobalManager.");
            cam.clearFlags = CameraClearFlags.Skybox;
            globals.skyMode = PrismCharacterGlobalManager.OfficeSkyMode.AnimeProceduralSkybox;
            globals.syncOfficeInterior = true;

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

            var bundles = new Dictionary<string, AssetBundle>();
            var activeActors = new List<GameObject>();
            var activeGraphs = new List<PlayableGraph>();
            var activeAvatars = new List<Avatar>();

            void ClearAllActors()
            {
                foreach (var g in activeGraphs) if (g.IsValid()) g.Destroy();
                foreach (var av in activeAvatars) if (av) Object.DestroyImmediate(av);
                foreach (var ac in activeActors) if (ac) Object.DestroyImmediate(ac);
                activeGraphs.Clear(); activeAvatars.Clear(); activeActors.Clear();
            }

            GameObject SpawnFresh(int cid, int? setId, int? dressId, int? hairId, int[] acceIds, int poseId, int faceId, Vector3 stand, float yaw, int slotIdx)
            {
                var actor = PrismCharacterAssemblerEditor.Assemble(cid, setId, dressId, hairId, acceIds, null);
                actor.transform.SetPositionAndRotation(stand, Quaternion.Euler(0f, yaw, 0f));
                activeActors.Add(actor);

                var dress = actor.transform.GetChild(0);
                var anim = dress.GetComponent<Animator>();
                var avatar = (Avatar)Gate("BuildPrismHumanoidAvatar", dress.gameObject);
                activeAvatars.Add(avatar);
                anim.avatar = avatar;
                anim.applyRootMotion = false;
                anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;

                var mtTok = table["characterMotionTypes"][cid.ToString()] ?? table["characterMotionTypes"][$"{cid:00}"];
                int mt = mtTok != null ? (int)mtTok : 1;
                string poseBucket = poseId >= 100 ? "00" : $"{mt:00}";
                string hash = (string)table["poses"][poseBucket][poseId.ToString()];
                var b = LoadBundle(hash, bundles);
                var clip = b.LoadAllAssets<AnimationClip>().First();

                var graph = PlayableGraph.Create($"Stage6_{cid}_{slotIdx}");
                activeGraphs.Add(graph);
                graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                var output = AnimationPlayableOutput.Create(graph, "Anim", anim);
                var playable = AnimationClipPlayable.Create(graph, clip);
                playable.SetApplyFootIK(true);
                output.SetSourcePlayable(playable);
                graph.Play();
                playable.SetTime(0.05f);
                graph.Evaluate(0f);

                var hips = anim.GetBoneTransform(HumanBodyBones.Hips);
                if (hips)
                {
                    Vector3 d = hips.position - stand;
                    actor.transform.position = new Vector3(stand.x - d.x, stand.y, stand.z - d.z);
                }

                var drv = actor.GetComponent<PrismExpressionAndMouthDriver>();
                if (drv)
                {
                    drv.preferredSlot = slotIdx;
                    drv.RefreshParts();
                    ApplyPerCharaPhotoFace(drv, table, cid, faceId);
                }
                Gate("SyncConstraintsAndSkin", actor);

                var clothDriver = actor.GetComponent("PrismClothAndColliderDriver");
                if (clothDriver != null)
                {
                    var m = clothDriver.GetType().GetMethod("ResetToRestAndWarmup");
                    if (m != null)
                    {
                        var ps = m.GetParameters();
                        if (ps.Length == 2) m.Invoke(clothDriver, new object[] { 24, 1f / 60f });
                        else if (ps.Length == 1) m.Invoke(clothDriver, new object[] { 24 });
                        else if (ps.Length == 0) m.Invoke(clothDriver, null);
                    }
                }
                AlignDropShadowUnderFeet(actor, shadowY);
                return actor;
            }

            Vector3 GetHeadPos(GameObject actor, Vector3 fallback)
            {
                var drv = actor ? actor.GetComponent<PrismExpressionAndMouthDriver>() : null;
                return (drv && drv.head) ? drv.head.position : fallback;
            }

            void ApplyStage6Preset(PrismCharacterGlobalManager.LightingPreset preset, bool? forceEmissive = null, bool dofOn = false)
            {
                globals.officialParityMode = true;
                globals.ApplyQualityTier(PrismCharacterGlobalManager.QualityTier.UltraOffline4K, cam);
                globals.useOfficeDayProbe = true;
                globals.useWindowSideKeyLight = false;
                globals.selfShadows = true;
                globals.useMainLightAsCastShadowDirection = false;
                globals.verticalShadowAngle = 30.0f;
                globals.horizontalShadowAngle = 0.0f;
                globals.useSoftShadowResharpen = false;
                globals.shadowRange = 10.0f;
                globals.terminatorFix = true;
                globals.outlineAdjust = 0.7f;
                globals.outlineResizeRate = 0.5f;
                globals.officialDefaultHairRadius = 0.12f;
                globals.officialHairCenterNudge = new Vector3(0f, 0.008f, 0.018f);
                globals.restoreOfficialHairRingColor = true;
                globals.enablePhotoDof = dofOn;
                globals.dofAutoFocusCharacter = true;
                globals.dofAperture = 5.0f;
                globals.dofFocalLength = 50f;
                globals.enableLdrBloom = (preset == PrismCharacterGlobalManager.LightingPreset.StageLive);
                globals.SetRimEnvironment(PrismCharacterGlobalManager.RimEnvironmentMode.Off, 0f, 0.85f);
                globals.autoEmissiveByPreset = !forceEmissive.HasValue;
                globals.SetPreset(preset);
                if (forceEmissive.HasValue)
                    globals.enableEmissiveColor = forceEmissive.Value;
                if (preset == PrismCharacterGlobalManager.LightingPreset.StageLive)
                {
                    cam.clearFlags = CameraClearFlags.SolidColor;
                    cam.backgroundColor = new Color(0.26f, 0.23f, 0.38f, 1f);
                    if (office) office.SetActive(false);
                }
                else
                {
                    cam.clearFlags = CameraClearFlags.Skybox;
                    if (office) office.SetActive(true);
                }
            }

            try
            {
                // F01 & F02: Fuyuko m_hair_18_003_00000 (HairBloom green streak) Day BEFORE (Emissive ON) vs AFTER (Emissive OFF)
                ClearAllActors();
                var fuyuko = SpawnFresh(18, null, 617, 218001, new int[0], 2, 1, new Vector3(-0.10f, groundY, -0.45f), 8f, 0);
                Vector3 fh = GetHeadPos(fuyuko, new Vector3(-0.10f, 1.38f, -0.45f));
                Gate("AimCamera", cam, new Vector3(0.18f, fh.y + 0.02f, 0.65f), fh + new Vector3(0f, -0.06f, 0f), 34f);

                ApplyStage6Preset(PrismCharacterGlobalManager.LightingPreset.Day, true, false);
                globals.ApplyTessellationToAllOwners();
                CaptureSharpSSAA4K(cam, 2160, 2160, 1.5f, Stage6OutDir, "F01_Fuyuko_HairBloom_Day_EmissiveON_Before.png", false, false);

                ApplyStage6Preset(PrismCharacterGlobalManager.LightingPreset.Day, false, false);
                globals.ApplyTessellationToAllOwners();
                CaptureSharpSSAA4K(cam, 2160, 2160, 1.5f, Stage6OutDir, "F02_Fuyuko_HairBloom_Day_EmissiveOFF_Fixed.png", false, false);

                // F03: Same Fuyuko in StageLive (Emissive AUTO ON) — verify emissive green streak glows cleanly in dark stage!
                ApplyStage6Preset(PrismCharacterGlobalManager.LightingPreset.StageLive, null, false);
                globals.ApplyTessellationToAllOwners();
                CaptureSharpSSAA4K(cam, 2160, 2160, 1.5f, Stage6OutDir, "F03_Fuyuko_HairBloom_StageLive_EmissiveAutoON.png", false, false);

                // F04: Mano 0791_vogr01 (SwitchModel VOYGER01 default unit=0 — verify ZERO Z-fighting on chest/skirt/hat!)
                ClearAllActors();
                ApplyStage6Preset(PrismCharacterGlobalManager.LightingPreset.Day, null, false);
                var manoVogr = SpawnFresh(1, 1020, null, null, null, 2, 2, new Vector3(-0.12f, groundY, -0.45f), 10f, 0);
                globals.ApplyTessellationToAllOwners();
                Vector3 mh = GetHeadPos(manoVogr, new Vector3(-0.12f, 1.38f, -0.45f));
                Gate("AimCamera", cam, new Vector3(0.32f, 1.06f, 1.35f), mh + new Vector3(0f, -0.34f, 0f), 44f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, Stage6OutDir, "F04_Mano_0791vogr01_SwitchModel_Clean.png", false, false);

                // F05: Juri (cid=11) with glowing contact lenses 8242501/8242502 in NightDark (Emissive AUTO ON, _GlowInDarkness=1!)
                ClearAllActors();
                ApplyStage6Preset(PrismCharacterGlobalManager.LightingPreset.NightDark, null, false);
                var juri = SpawnFresh(11, null, 259, null, new[] { 8242501, 8242502 }, 1, 1, new Vector3(-0.10f, groundY, -0.45f), 4f, 0);
                globals.ApplyTessellationToAllOwners();
                Vector3 jh = GetHeadPos(juri, new Vector3(-0.10f, 1.40f, -0.45f));
                Gate("AimCamera", cam, new Vector3(0.05f, jh.y + 0.02f, 0.32f), jh + new Vector3(0f, 0.00f, 0f), 28f);
                CaptureSharpSSAA4K(cam, 2160, 2160, 1.5f, Stage6OutDir, "F05_Juri_82425_GlowingContacts_NightDark.png", false, false);

                // F06: Nichika 2784_24wsdr freshly re-assembled (MaterialHolder contacts + makeup + zero neck/face seam!)
                ClearAllActors();
                ApplyStage6Preset(PrismCharacterGlobalManager.LightingPreset.Day, null, false);
                var nichika = SpawnFresh(24, 324015, null, null, null, 100, 1, new Vector3(-0.12f, groundY, -0.45f), 8f, 0);
                globals.ApplyTessellationToAllOwners();
                Vector3 nh = GetHeadPos(nichika, new Vector3(-0.12f, 1.38f, -0.45f));
                Gate("AimCamera", cam, new Vector3(0.12f, nh.y + 0.02f, 0.42f), nh + new Vector3(0f, -0.02f, 0f), 30f);
                CaptureSharpSSAA4K(cam, 2160, 2160, 1.5f, Stage6OutDir, "F06_Nichika_2784_ContactsMakeup_Day.png", false, false);

                // F07: Two-shot close-up: Sakuya eyepatch (1005500 applyMaterialDataList) + Mano HairMetaComponent eyebrow (601021)
                ClearAllActors();
                ApplyStage6Preset(PrismCharacterGlobalManager.LightingPreset.Day, null, false);
                var sakuya = SpawnFresh(6, null, 259, null, new[] { 1005500 }, 1, 1, new Vector3(-0.32f, groundY, -0.45f), -8f, 0);
                var manoBrow = SpawnFresh(1, null, 259, 601021, new int[0], 2, 1, new Vector3(0.26f, groundY, -0.45f), 8f, 1);
                globals.ApplyTessellationToAllOwners();
                Vector3 sh = GetHeadPos(sakuya, new Vector3(-0.32f, 1.48f, -0.45f));
                Vector3 mbh = GetHeadPos(manoBrow, new Vector3(0.26f, 1.38f, -0.45f));
                Vector3 mid = 0.5f * (sh + mbh);
                Gate("AimCamera", cam, new Vector3(mid.x, mid.y + 0.02f, 0.88f), mid + new Vector3(0f, -0.02f, 0f), 34f);
                CaptureSharpSSAA4K(cam, 2560, 1440, 1.5f, Stage6OutDir, "F07_SakuyaEyepatch_ManoHairEyebrow_Day.png", false, false);

                Debug.Log("[Stage6_FinalCloseout] COMPLETE_7_SHOTS");
            }
            finally
            {
                if (office) office.SetActive(true);
                cam.clearFlags = CameraClearFlags.Skybox;
                globals.autoEmissiveByPreset = true;
                globals.RestoreOfficeMaterials();
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
                ClearAllActors();
                foreach (var b in bundles.Values) if (b) b.Unload(true);
            }
        }
    }
}
