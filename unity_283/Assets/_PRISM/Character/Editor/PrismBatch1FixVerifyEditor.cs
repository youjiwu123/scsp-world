using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Playables;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace Prism283.Editor
{
    /// <summary>
    /// Compact, high-signal 10-shot Batch 1 verification pack (ZERO shader changes):
    /// Verifies P0-1 DropShadow, P0-2 indoor/outdoor shoe mutual exclusion, P0-3 hair accessories & Koito twin-tails,
    /// P0-4 white right shoe (no gray dye from DropShadow ZTest=Always), P0-6 per-character diorama_face (Yuika open smile
    /// & Kaho big laugh) + Yuika glasses lens sheen, P1-7 white paper bag shadow acne & kitchen hood/cabinets framing,
    /// and P1-8 calibrated 00 kitchen Producer camera pitch & FOV.
    /// </summary>
    public static class PrismBatch1FixVerifyEditor
    {
        const string CacheDir = @"D:\SCSPDownloader\SCSPDownloader\.scsp-cache";
        const string TablePath = @"D:\283_World\docs\drama_catalog_v1\photo_mode_official_table.json";
        const string OutDir = @"D:\283_World\_review_packs\batch1_fix_verify\raw";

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
            bool closedMouth = openSum <= 0.01f;

            drv.SetVowels(0f, 0f, 0f, 0f, 0f);
            drv.SetWink(0f, 0f);
            drv.SetExpression(weights, closedMouth);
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
            mesh.vertices = verts;
            mesh.uv = uvs;
            mesh.normals = norms;
            mesh.triangles = tris;
            mesh.RecalculateBounds();
            return mesh;
        }

        static Texture2D BuildGlassesSheenTexture()
        {
            const int sz = 64;
            var tex = new Texture2D(sz, sz, TextureFormat.RGBA32, false, false) { name = "GlassesLensSheen_Runtime", wrapMode = TextureWrapMode.Clamp };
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
                    // Subtle anime diagonal glass coating glint
                    float d1 = Mathf.Abs((u + v) - 1.18f);
                    float d2 = Mathf.Abs((u + v) - 0.88f);
                    float band1 = Mathf.Exp(-d1 * d1 / 0.009f) * 0.24f;
                    float band2 = Mathf.Exp(-d2 * d2 / 0.0025f) * 0.14f;
                    float baseTint = 0.07f;
                    float a = Mathf.Clamp01((baseTint + band1 + band2) * edge);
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
            if (!anchor) return;
            if (anchor.Find("PrismGlassesLensL")) return;

            var urpUnlit = Shader.Find("Universal Render Pipeline/Unlit");
            if (!urpUnlit) return;
            var sheenTex = BuildGlassesSheenTexture();
            var ovalMesh = BuildOvalLensMesh(28);
            var lensMat = new Material(urpUnlit) { name = "GlassesLensCoating_Runtime" };
            lensMat.SetFloat("_Surface", 1f); // Transparent
            lensMat.SetFloat("_Blend", 0f);   // Alpha
            lensMat.SetFloat("_SrcBlend", (float)BlendMode.SrcAlpha);
            lensMat.SetFloat("_DstBlend", (float)BlendMode.OneMinusSrcAlpha);
            lensMat.SetFloat("_ZWrite", 0f);
            lensMat.SetFloat("_Cull", 0f);
            lensMat.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            lensMat.SetOverrideTag("RenderType", "Transparent");
            lensMat.renderQueue = 3010;
            lensMat.SetTexture("_BaseMap", sheenTex);
            lensMat.SetColor("_BaseColor", Color.white);
            cleanupAssets.Add(sheenTex);
            cleanupAssets.Add(ovalMesh);
            cleanupAssets.Add(lensMat);

            // Fit oval disc lenses cleanly INSIDE the circular rims so zero corners poke outside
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
                var mf = q.AddComponent<MeshFilter>();
                mf.sharedMesh = ovalMesh;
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
                // Slightly elliptical shadow aligned with stance width so both shoes sit grounded inside the soft umbra
                float major = Mathf.Clamp(0.88f + footSpan * 0.90f, 0.92f, 1.32f);
                float minor = Mathf.Clamp(0.76f + footSpan * 0.35f, 0.78f, 1.02f);
                float hs = Mathf.Max(actor.transform.lossyScale.x, 0.01f);
                shadow.position = new Vector3(mid.x, shadowY, mid.z);
                shadow.rotation = Quaternion.Euler(90f, angleY, 0f);
                shadow.localScale = new Vector3(minor / hs, major / hs, 1f);
                var smr = shadow.GetComponent<MeshRenderer>();
                Debug.Log($"[Batch1Shadow] actor={actor.name} pos={shadow.position} lf={lf.position} rf={rf.position} scale={shadow.lossyScale} mat={smr?.sharedMaterial?.shader?.name} q={smr?.sharedMaterial?.renderQueue}");
            }
        }

        static void CaptureMSAA4(Camera cam, int width, int height, string dir, string file)
        {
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

        public static void BatchRunBatch1Verify()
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

            // Measure Office_Living_floormat top Y for calibrated DropShadow elevation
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
            Quaternion kitchenRot = Quaternion.Euler(0f, 84f, 0f); // Facing +X (camera side)

            // Fix P1-8: Calibrated Producer kitchen camera matching Ref-01/02
            // (+3.2 deg higher pitch + wider FOV 46 deg to include range hood, upper cabinet, doorframe top beam,
            // microwave + top boxes, and crop cleanly at mid sofa leg)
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

            GameObject SpawnAndPose(int cid, int setId, int? overrideHairStyleId, int[] extraAcceResIds, int poseId, int faceId, float sampleTime = 0.05f)
            {
                ClearActor();
                int[] acceArg = extraAcceResIds;
                activeActor = PrismCharacterAssemblerEditor.Assemble(cid, setId, null, overrideHairStyleId, acceArg, null);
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

                activeGraph = PlayableGraph.Create("Batch1Verify_" + cid);
                activeGraph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                var output = AnimationPlayableOutput.Create(activeGraph, "Anim", anim);
                var playable = AnimationClipPlayable.Create(activeGraph, clip);
                playable.SetApplyFootIK(true);
                output.SetSourcePlayable(playable);
                activeGraph.Play();
                playable.SetTime(sampleTime);
                activeGraph.Evaluate(0f);

                // Keep character anchored at kitchenStand XZ while preserving natural pose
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

            void ShootHead(GameObject actor, string file, float fov = 28f, float yawOffset = 0f)
            {
                var drv = actor.GetComponent<PrismExpressionAndMouthDriver>();
                Vector3 headPos = drv && drv.head ? drv.head.position : actor.transform.position + Vector3.up * 1.38f;
                Vector3 fwd = Quaternion.Euler(0f, yawOffset, 0f) * actor.transform.forward;
                Vector3 cPos = headPos + fwd * 1.10f + Vector3.up * 0.16f;
                Gate("AimCamera", cam, cPos, headPos - Vector3.up * 0.04f, fov);
                CaptureMSAA4(cam, 1200, 1600, OutDir, file);
            }

            void ShootFullKitchen(string file, int w = 1200, int h = 1600)
            {
                Gate("AimCamera", cam, camPos00, camAim00, fov00);
                CaptureMSAA4(cam, w, h, OutDir, file);
            }

            try
            {
                // 00: 1:1 Square Kitchen Match (Mano 1/1002, Pose 6 '来，摆个姿势！', Face 1 '试着微笑')
                SpawnAndPose(1, 1002, null, null, 6, 1, 0.05f);
                ShootFullKitchen("00_Kitchen_Camera_Match.png", 1440, 1440);

                // B01 + B02: Mano BOWG Full & Head (Pose 2 '充满活力', Face 1 '试着微笑')
                var mano = SpawnAndPose(1, 1002, null, null, 2, 1, 0.05f);
                ShootFullKitchen("B01_Mano_BOWG_Full.png");
                ShootHead(mano, "B02_Mano_BOWG_Head.png", 30f, -6f);

                // B03: Meguru RMPG Full (Pose 4 '摆剪刀手', Face 8 '笑容再大一点') — checks white right shoe + hairpins + drop shadow!
                SpawnAndPose(3, 3001, null, null, 4, 8, 0.05f);
                ShootFullKitchen("B03_Meguru_RMPG_Full.png");

                // B04 + B05: Yuika Glasses Full & Head (Pose 6 '来，摆个姿势！', Face 1 '试着微笑') — checks open eyes + glasses lenses!
                var yuika = SpawnAndPose(7, 707001, null, null, 6, 1, 0.05f);
                ShootFullKitchen("B04_Yuika_Glasses_Full.png");
                ShootHead(yuika, "B05_Yuika_Glasses_Head.png", 26f, 0f);

                // B06: Kaho PTBT Full (Pose 2 '充满活力', Face 2 '试着笑出来') — checks per-chara big open laugh!
                SpawnAndPose(9, 9001, null, null, 2, 2, 0.05f);
                ShootFullKitchen("B06_Kaho_PTBT_Full.png");

                // B07: Rinze School Full (Pose 0 '自然的感觉', Face 1 '试着微笑') — checks indoor slippers only + pink sakura hairpin!
                SpawnAndPose(12, 712002, null, null, 0, 1, 0.05f);
                ShootFullKitchen("B07_Rinze_School_Full.png");

                // B08: Toru Jersey Full (Pose 5 '眺望远方', Face 0 '自然的感觉') — checks indoor slippers only!
                SpawnAndPose(20, 20032, null, null, 5, 0, 0.05f);
                ShootFullKitchen("B08_Toru_Jersey_Full.png");

                // B09: Koito WYRF Full — default twin-tails (622001) + 22004 blue star hairpin (215200) + earring (2215200)!
                // Checks twin-tails + star hairpin + WHITE right sandal (no gray tint!) + drop shadow!
                SpawnAndPose(22, 22004, 622001, new[] { 2215200, 215200 }, 3, 1, 0.05f);
                ShootFullKitchen("B09_Koito_WYRF_Full.png");

                Debug.Log("[Batch1FixVerify] COMPLETE_10_SHOTS");
            }
            finally
            {
                ClearActor();
                foreach (var a in cleanupAssets) if (a) Object.DestroyImmediate(a);
                foreach (var b in bundles.Values) if (b) b.Unload(true);
            }
        }
    }
}
