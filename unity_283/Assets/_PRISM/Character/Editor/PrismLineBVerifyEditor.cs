using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Playables;
using UnityEngine.Animations;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Object = UnityEngine.Object;

namespace Prism283.Editor
{
    /// <summary>
    /// Dialogue B (Modeling / Assembler / Texture Import / Cloth) P0+P1 Verification Pack.
    /// Uses Dialogue A's Stage 5c Balanced 4K profile via PrismCharacterGlobalManager without modifying any A-line file.
    /// </summary>
    public static class PrismLineBVerifyEditor
    {
        const string CacheDir = @"D:\SCSPDownloader\SCSPDownloader\.scsp-cache";
        const string TablePath = @"D:\283_World\docs\drama_catalog_v1\photo_mode_official_table.json";
        const string OutRoot = @"D:\283_World\_review_packs\lineb_p0p1_verify_4k";
        const string OutDir = OutRoot + @"\4k";
        const string AuditPath = OutRoot + @"\lineb_p0p1_audit.txt";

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

        static void CaptureSharpSSAA4K(Camera cam, int outW, int outH, float ssaaScale, string dir, string file, bool enablePostProcess)
        {
            Directory.CreateDirectory(dir);
            var urp = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
            if (urp)
            {
                urp.renderScale = 1.0f;
                urp.upscalingFilter = UpscalingFilterSelection.Point;
                urp.msaaSampleCount = 4;
            }
            var camData = cam.GetUniversalAdditionalCameraData();
            bool prevPP = camData ? camData.renderPostProcessing : false;
            if (camData)
            {
                camData.antialiasing = AntialiasingMode.None;
                camData.requiresDepthTexture = true;
                camData.renderPostProcessing = enablePostProcess;
            }
            int rw = Mathf.RoundToInt(outW * ssaaScale);
            int rh = Mathf.RoundToInt(outH * ssaaScale);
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
                if (camData) camData.renderPostProcessing = prevPP;
                RenderTexture.active = prevA;
                rt.Release();
                Object.DestroyImmediate(rt);
            }
        }

        static void AuditRendererFeatures(StringBuilder audit)
        {
            var pipeline = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
            if (!pipeline) return;
            var so = new SerializedObject(pipeline);
            int idx = so.FindProperty("m_DefaultRendererIndex").intValue;
            var renderer = so.FindProperty("m_RendererDataList").GetArrayElementAtIndex(idx).objectReferenceValue as UniversalRendererData;
            if (!renderer) return;
            audit.AppendLine("\n=== RendererFeatures Audit (post-ConfigureRenderer) ===");
            foreach (var f in renderer.rendererFeatures)
            {
                if (!f) continue;
                audit.AppendLine($"  Feature: {f.name} | isActive={f.isActive}");
            }
        }

        static void AuditPropPaper11(GameObject office, StringBuilder audit)
        {
            audit.AppendLine("\n=== prop_paper11 Mesh & Material Diagnostics ===");
            if (!office) { audit.AppendLine("  No office object found."); return; }
            var paper11 = office.GetComponentsInChildren<Transform>(true)
                .FirstOrDefault(t => t.name.Equals("prop_paper11", StringComparison.OrdinalIgnoreCase));
            if (!paper11) { audit.AppendLine("  prop_paper11 not found in office."); return; }
            var mf = paper11.GetComponent<MeshFilter>();
            var mr = paper11.GetComponent<MeshRenderer>();
            audit.AppendLine($"  Path: {paper11.name}, active={paper11.gameObject.activeInHierarchy}, worldPos={paper11.position}, scale={paper11.lossyScale}");
            if (mr)
            {
                audit.AppendLine($"  Bounds: center={mr.bounds.center}, size={mr.bounds.size}");
                audit.AppendLine($"  Materials ({mr.sharedMaterials.Length}): " + string.Join(", ", mr.sharedMaterials.Select(m => m ? $"{m.name}[shader={m.shader?.name},rq={m.renderQueue},cull={(m.HasProperty("_Cull") ? m.GetFloat("_Cull").ToString() : "?")},tex={(m.HasProperty("_BaseMap") ? m.GetTexture("_BaseMap")?.name : "?")}]" : "null")));
            }
            if (mf && mf.sharedMesh)
            {
                var mesh = mf.sharedMesh;
                var verts = mesh.vertices;
                var tris = mesh.triangles;
                var uvs = mesh.uv;
                var cols = mesh.colors;
                var norms = mesh.normals;
                audit.AppendLine($"  Mesh '{mesh.name}': verts={verts.Length}, tris={tris.Length / 3}, submeshes={mesh.subMeshCount}, hasColors={cols.Length > 0}, hasUV={uvs.Length > 0}, hasUV2={mesh.uv2.Length > 0}");
                if (uvs.Length > 0)
                {
                    Vector2 uvMin = new Vector2(float.MaxValue, float.MaxValue), uvMax = new Vector2(float.MinValue, float.MinValue);
                    foreach (var uv in uvs) { uvMin = Vector2.Min(uvMin, uv); uvMax = Vector2.Max(uvMax, uv); }
                    audit.AppendLine($"  UV0 range: ({uvMin.x:F4},{uvMin.y:F4}) .. ({uvMax.x:F4},{uvMax.y:F4})");
                }
                if (cols.Length > 0)
                {
                    Color cMin = new Color(1,1,1,1), cMax = new Color(0,0,0,0);
                    foreach (var c in cols)
                    {
                        cMin = new Color(Mathf.Min(cMin.r, c.r), Mathf.Min(cMin.g, c.g), Mathf.Min(cMin.b, c.b), Mathf.Min(cMin.a, c.a));
                        cMax = new Color(Mathf.Max(cMax.r, c.r), Mathf.Max(cMax.g, c.g), Mathf.Max(cMax.b, c.b), Mathf.Max(cMax.a, c.a));
                    }
                    audit.AppendLine($"  VertexColor range: min={cMin} max={cMax}");
                }
                // Check for overlapping/coplanar sibling meshes within bounds
                if (mr)
                {
                    var expanded = mr.bounds;
                    expanded.Expand(0.01f);
                    var overlapping = new List<string>();
                    foreach (var other in office.GetComponentsInChildren<MeshRenderer>(true))
                    {
                        if (other == mr || !other.gameObject.activeInHierarchy) continue;
                        if (other.bounds.Intersects(expanded))
                            overlapping.Add($"{other.name}(center={other.bounds.center}, size={other.bounds.size})");
                    }
                    audit.AppendLine($"  Intersecting active renderers ({overlapping.Count}): " + string.Join("; ", overlapping.Take(10)));
                }
                // Check for coincident or back-to-back triangles inside prop_paper11
                int backToBack = 0;
                var triCentroids = new List<(Vector3 c, Vector3 n)>();
                for (int i = 0; i < tris.Length; i += 3)
                {
                    Vector3 a = verts[tris[i]], b = verts[tris[i + 1]], c = verts[tris[i + 2]];
                    Vector3 n = Vector3.Cross(b - a, c - a).normalized;
                    Vector3 cen = (a + b + c) / 3f;
                    for (int j = 0; j < triCentroids.Count; j++)
                    {
                        if (Vector3.Distance(cen, triCentroids[j].c) < 0.002f)
                            backToBack++;
                    }
                    triCentroids.Add((cen, n));
                }
                audit.AppendLine($"  Internal near-coincident triangle pairs (<2mm): {backToBack}");
            }
        }

        static void AuditActorMaterials(string tag, GameObject actor, StringBuilder audit)
        {
            var drv = actor.GetComponent<PrismExpressionAndMouthDriver>();
            if (drv)
                audit.AppendLine($"[{tag}] AngelRing: offset=({drv.headCenterOffset.x:F4},{drv.headCenterOffset.y:F4},{drv.headCenterOffset.z:F4}), radius={drv.radius:F4}, tiltTopRate={drv.tiltTopRate:F3}");
            var mats = new HashSet<Material>();
            foreach (var r in actor.GetComponentsInChildren<Renderer>(true))
                foreach (var m in r.sharedMaterials) if (m) mats.Add(m);
            foreach (var m in mats.OrderBy(x => x.name))
            {
                string sh = m.shader ? m.shader.name : "null";
                string extra = "";
                if (m.name.Equals("m_teeth_tongue", StringComparison.OrdinalIgnoreCase) || m.name.Equals("m_mouth_inner", StringComparison.OrdinalIgnoreCase))
                {
                    float sr = m.HasProperty("_StencilRef") ? m.GetFloat("_StencilRef") : -1;
                    float sc = m.HasProperty("_StencilComp") ? m.GetFloat("_StencilComp") : -1;
                    float ow = m.HasProperty("_OutlineWidth") ? m.GetFloat("_OutlineWidth") : -1;
                    extra = $" [rq={m.renderQueue}, stencilRef={sr}, stencilComp={sc}, outlineW={ow}]";
                }
                else if (sh == "PRISM/Hair" || sh == "PRISM/HairBloom")
                {
                    Color arc = m.HasProperty("_AngelRingColor") ? m.GetColor("_AngelRingColor") : Color.clear;
                    Color dc = m.HasProperty("_DarkColor") ? m.GetColor("_DarkColor") : Color.clear;
                    Texture ringTex = m.HasProperty("_AngelRingTex") ? m.GetTexture("_AngelRingTex") : null;
                    extra = $" [ringCol=({arc.r:F2},{arc.g:F2},{arc.b:F2}), dark=({dc.r:F3},{dc.g:F3},{dc.b:F3}), ringTex={(ringTex ? ringTex.name : "null")}]";
                }
                else if (m.name.ToLowerInvariant().Contains("_skin_"))
                {
                    float ss = m.HasProperty("_StockingSheer") ? m.GetFloat("_StockingSheer") : -1;
                    extra = $" [_StockingSheer={ss}]";
                }
                else if (m.name.Equals("planedropshadow", StringComparison.OrdinalIgnoreCase))
                {
                    Color bc = m.HasProperty("_BaseColor") ? m.GetColor("_BaseColor") : Color.clear;
                    extra = $" [rq={m.renderQueue}, baseCol=({bc.r:F3},{bc.g:F3},{bc.b:F3},{bc.a:F3})]";
                }
                if (!string.IsNullOrEmpty(extra) || sh != "PRISM/CharacterOutline")
                    audit.AppendLine($"  mat {m.name} -> {sh}{extra}");
            }
        }

        [MenuItem("PRISM/Verify/Run Line B P0+P1 Fix & 4K Verify Pack")]
        public static void RunLineBP0P1Verify4K()
        {
            Directory.CreateDirectory(OutDir);
            var audit = new StringBuilder();
            audit.AppendLine("=== PRISM Dialogue B P0+P1 Verification Audit ===");
            audit.AppendLine($"Timestamp: {DateTime.Now:yyyy-MM-dd HH:mm:ss}");

            // 1. P0-1: Reimport all existing data textures (sRGB=false; Uncompressed for _ShadeTex & _OutlineTex)
            var (srgbFixed, uncompFixed) = PrismMaterialBuilder.ReimportAllExistingDataTextures();
            audit.AppendLine($"ReimportAllExistingDataTextures: srgbFixed={srgbFixed}, uncompressedFixed={uncompFixed}");

            // 2. P0-4: Unify hair_ring_a..e.asset m_ColorSpace=1 (sRGB) and generate d/e
            var ringBuilder = new PrismMaterialBuilder();
            ringBuilder.EnsureAllHairRingCubemaps();
            foreach (var stem in new[] { "hair_ring_a", "hair_ring_c", "hair_ring_d", "hair_ring_e" })
            {
                string ap = $"Assets/_PRISM/Generated/Textures/Cubemaps/{stem}.asset";
                var c = AssetDatabase.LoadAssetAtPath<Cubemap>(ap);
                audit.AppendLine($"HairRing {stem}: exists={c != null}, format={(c ? c.graphicsFormat.ToString() : "null")}, width={(c ? c.width : 0)}");
            }
            var ringB = AssetDatabase.LoadAssetAtPath<Cubemap>("Assets/_PRISM/Character/HairRingB.asset");
            audit.AppendLine($"HairRing hair_ring_b: exists={ringB != null}, format={(ringB ? ringB.graphicsFormat.ToString() : "null")}, width={(ringB ? ringB.width : 0)}");

            // 3. P0-2 & P1-2: Rebuild Benchmark scene (verifies ConfigureRenderer keeps GreaterDepth/PrismVisibleHair OFF + updates BindOffice)
            PrismCharacterAssemblerEditor.Benchmark();
            AuditRendererFeatures(audit);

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
                AuditPropPaper11(office, audit);
            }

            // Audit BindOffice alphatest materials
            audit.AppendLine("\n=== BindOffice AlphaTest Materials Audit ===");
            foreach (var omn in new[] { "m_office_living_obj01", "m_office_living_obj04", "ob_10502_asagaopot_01" })
            {
                string p = $"Assets/_PRISM/Generated/OfficeMaterials/{omn}.mat";
                var m = AssetDatabase.LoadAssetAtPath<Material>(p);
                if (m)
                    audit.AppendLine($"  {omn}: _AlphaClip={(m.HasProperty("_AlphaClip") ? m.GetFloat("_AlphaClip") : -1)}, _Cutoff={(m.HasProperty("_Cutoff") ? m.GetFloat("_Cutoff") : -1)}, kwAlphaTest={m.IsKeywordEnabled("_ALPHATEST_ON")}, rq={m.renderQueue}");
                else
                    audit.AppendLine($"  {omn}: NOT FOUND at {p}");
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

            GameObject SpawnActor(string tag, int cid, int? setId, int? dressResId, int poseId, int faceId, Vector3 stand, float yaw, float dropShadowY)
            {
                GameObject actor = dressResId.HasValue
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
                string poseBucket = poseId >= 100 ? "00" : $"{mt:00}";
                string hash = (string)table["poses"][poseBucket][poseId.ToString()];
                var b = LoadBundle(hash, bundles);
                var clip = b.LoadAllAssets<AnimationClip>().First();

                var graph = PlayableGraph.Create($"LineB_{tag}");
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
                    drv.preferredSlot = 0;
                    drv.RefreshParts();
                    ApplyPerCharaPhotoFace(drv, table, cid, faceId);
                }
                Gate("SyncConstraintsAndSkin", actor);

                var clothDriver = actor.GetComponent<PrismClothAndColliderDriver>();
                if (clothDriver) clothDriver.ResetToRestAndWarmup(24);
                AlignDropShadowUnderFeet(actor, dropShadowY);
                AuditActorMaterials(tag, actor, audit);
                return actor;
            }

            Vector3 GetHeadPos(GameObject actor, Vector3 fallback)
            {
                var drv = actor ? actor.GetComponent<PrismExpressionAndMouthDriver>() : null;
                return (drv && drv.head) ? drv.head.position : fallback;
            }

            // Dialogue A's exact Stage 5c Balanced 4K profile (read-only usage of PrismCharacterGlobalManager)
            void ApplyBalanced4K(PrismCharacterGlobalManager.LightingPreset preset, bool dofOn, float dofAp = 4.5f, float dofFocal = 50f)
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
                // B01: Kaho 09pl01 — Neck shadow (512px _ShadeTex uncompressed + linear) + Open Laugh Mouth (faceId=2, mouthA=0.80)
                ClearAllActors();
                ApplyBalanced4K(PrismCharacterGlobalManager.LightingPreset.Day, false);
                var a1 = SpawnActor("B01_Kaho", 9, null, 12, 1, 2, new Vector3(0.20f, groundY, -0.35f), 8f, shadowY);
                globals.ApplyTessellationToAllOwners();
                Gate("AimCamera", cam, new Vector3(0.28f, 1.00f, 1.58f), new Vector3(0.20f, 0.92f, -0.35f), 44f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, OutDir, "B01_Kaho_09pl01_NeckShadow_LaughMouth.png", false);

                // B02: Toru Jersey 0896_jrsyrd — Chest/collarbone shadow + RoomShoes + 20_face_lmask uncompressed
                ClearAllActors();
                ApplyBalanced4K(PrismCharacterGlobalManager.LightingPreset.Day, false);
                var a2 = SpawnActor("B02_Toru", 20, 20032, null, 2, 1, new Vector3(-0.18f, groundY, -0.45f), 10f, shadowY);
                globals.ApplyTessellationToAllOwners();
                Vector3 h2 = GetHeadPos(a2, new Vector3(-0.18f, 1.40f, -0.45f));
                Gate("AimCamera", cam, new Vector3(0.45f, 1.08f, 1.36f), h2 + new Vector3(0f, -0.34f, 0f), 44f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, OutDir, "B02_Toru_0896jrsyrd_ChestShadow.png", false);

                // B03: Nichika 2784_24wsdr — Abdomen shadow + 5-layer sheer
                ClearAllActors();
                ApplyBalanced4K(PrismCharacterGlobalManager.LightingPreset.Day, true, 4.5f, 50f);
                var a3 = SpawnActor("B03_Nichika", 24, 324015, null, 100, 6, new Vector3(-0.15f, groundY, -0.45f), 12f, shadowY);
                globals.ApplyTessellationToAllOwners();
                Vector3 h3 = GetHeadPos(a3, new Vector3(-0.15f, 1.38f, -0.45f));
                Gate("AimCamera", cam, new Vector3(0.35f, 1.08f, 1.45f), h3 + new Vector3(0f, -0.34f, 0f), 44f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, OutDir, "B03_Nichika_2784wsdr_AbdomenShadow.png", true);

                // B04: Fuyuko 2643_vltdmd (setId=18054) — Thigh shadow uncompressed + no fake StockingSheer + dark hair brows/ring
                ClearAllActors();
                ApplyBalanced4K(PrismCharacterGlobalManager.LightingPreset.Day, true, 4.5f, 50f);
                var a4 = SpawnActor("B04_Fuyuko_Maid", 18, 18054, null, 2, 2, new Vector3(-0.76f, groundY, -0.28f), 78f, shadowY);
                globals.ApplyTessellationToAllOwners();
                Vector3 h4 = GetHeadPos(a4, new Vector3(-0.76f, 1.38f, -0.28f));
                Gate("AimCamera", cam, new Vector3(1.18f, 1.12f, 0.35f), h4 + new Vector3(0f, -0.34f, 0f), 44f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, OutDir, "B04_Fuyuko_2643vltdmd_ThighShadow.png", true);

                // B05: Mano 0791_vogr01 (setId=1020) — PRISM/TextureAddScrollCustom + CharacterUnlitBloom (previously crashed!)
                ClearAllActors();
                ApplyBalanced4K(PrismCharacterGlobalManager.LightingPreset.Day, true, 4.5f, 50f);
                var a5 = SpawnActor("B05_Mano_vogr01", 1, 1020, null, 1, 2, new Vector3(-0.15f, groundY, -0.45f), 10f, shadowY);
                globals.ApplyTessellationToAllOwners();
                Vector3 h5 = GetHeadPos(a5, new Vector3(-0.15f, 1.36f, -0.45f));
                Gate("AimCamera", cam, new Vector3(0.32f, 1.06f, 1.48f), h5 + new Vector3(0f, -0.34f, 0f), 44f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, OutDir, "B05_Mano_0791vogr01_AddScrollCustom.png", true);

                // B06: Yuika 2128_cscn01 (setId=7040) — PRISM/TextureAddScrollLightAdjust transparent iridescent scroll
                ClearAllActors();
                ApplyBalanced4K(PrismCharacterGlobalManager.LightingPreset.Day, true, 4.5f, 50f);
                var a6 = SpawnActor("B06_Yuika_cscn01", 7, 7040, null, 6, 6, new Vector3(-0.76f, groundY, -0.28f), 76f, shadowY);
                globals.ApplyTessellationToAllOwners();
                Vector3 h6 = GetHeadPos(a6, new Vector3(-0.76f, 1.38f, -0.28f));
                Gate("AimCamera", cam, new Vector3(1.18f, 1.12f, 0.35f), h6 + new Vector3(0f, -0.32f, 0f), 44f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, OutDir, "B06_Yuika_2128cscn01_AddScrollLightAdjust.png", true);

                // B07: Sakuya Close-Up (cid=6, setId=6001) — Black hair PRISM/CharacterUnlit brows + Official AngelRing + Open-Mouth teeth/MaskedRigid
                ClearAllActors();
                ApplyBalanced4K(PrismCharacterGlobalManager.LightingPreset.Day, false);
                var a7 = SpawnActor("B07_Sakuya_Close", 6, 6001, null, 1, 2, new Vector3(0.20f, groundY, -0.35f), 8f, shadowY);
                globals.ApplyTessellationToAllOwners();
                Vector3 h7 = GetHeadPos(a7, new Vector3(0.20f, 1.50f, -0.35f));
                Gate("AimCamera", cam, h7 + new Vector3(0.10f, 0.03f, 0.90f), h7 + new Vector3(0f, -0.02f, 0f), 26f);
                CaptureSharpSSAA4K(cam, 2160, 2160, 1.5f, OutDir, "B07_Sakuya_BlackHair_Brow_AngelRing_MouthClose.png", false);

                // B08: Fuyuko 2162_18AKZN (setId=318008) — Duplicate M_eyelash zero-crash + Wide open laugh (faceId=8, mouthA=0.92) + DropShadow alpha 0.28 + AlphaTest plant
                ClearAllActors();
                ApplyBalanced4K(PrismCharacterGlobalManager.LightingPreset.Day, false);
                // Temporarily enable Ob_10502_AsagaoPot & Office_Living_obj01 to visually verify BindOffice unlit-alphatest cutout
                var toggledPlants = new List<GameObject>();
                if (office)
                {
                    foreach (var pName in new[] { "Ob_10502_AsagaoPot", "Office_Living_obj01", "Office_Living_obj04" })
                    {
                        var tr = office.GetComponentsInChildren<Transform>(true)
                            .FirstOrDefault(t => t.name.Equals(pName, StringComparison.OrdinalIgnoreCase));
                        if (tr && !tr.gameObject.activeSelf)
                        {
                            tr.gameObject.SetActive(true);
                            toggledPlants.Add(tr.gameObject);
                            var pmr = tr.GetComponentInChildren<MeshRenderer>(true);
                            if (pmr) audit.AppendLine($"  Temporarily activated plant '{pName}' bounds={pmr.bounds.center} size={pmr.bounds.size}");
                        }
                    }
                }
                var a8 = SpawnActor("B08_Fuyuko_318008", 18, 318008, null, 2, 8, new Vector3(-0.18f, groundY, -0.32f), 10f, shadowY);
                globals.ApplyTessellationToAllOwners();
                Vector3 h8 = GetHeadPos(a8, new Vector3(-0.18f, 1.38f, -0.32f));
                Gate("AimCamera", cam, new Vector3(0.28f, 1.04f, 1.56f), h8 + new Vector3(0f, -0.38f, 0f), 46f);
                CaptureSharpSSAA4K(cam, 2160, 2880, 1.5f, OutDir, "B08_Fuyuko_318008_2162akzn_DropShadow_OfficePlants.png", false);

                // Restore temporarily activated seasonal plants
                foreach (var go in toggledPlants) if (go) go.SetActive(false);

                File.WriteAllText(AuditPath, audit.ToString(), new UTF8Encoding(false));
                Debug.Log("[LineB_P0P1] COMPLETE_8_SHOTS_AND_AUDIT");
            }
            finally
            {
                globals.RestoreOfficeMaterials();
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
                ClearAllActors();
                foreach (var b in bundles.Values) if (b) b.Unload(true);
                AssetDatabase.SaveAssets();
            }
        }

        const string P2OutRoot = @"D:\283_World\_review_packs\lineb_p2_accessory_verify_4k";
        const string P2OutDir = P2OutRoot + @"\4k";
        const string P2AuditPath = P2OutRoot + @"\lineb_p2_audit.txt";

        static void AuditP2ActorHeadAndAccessories(string tag, GameObject actor, StringBuilder audit)
        {
            audit.AppendLine($"\n[{tag}] Head & Accessory Material Audit:");
            foreach (var r in actor.GetComponentsInChildren<Renderer>(true))
            {
                string rn = r.name.ToLowerInvariant();
                if (rn == "eyesclera_l" || rn == "eyesclera_r" || rn == "face" || rn == "face_close" ||
                    rn == "eyelash_l" || rn == "eyelash_r" || rn == "eyebrow_l" || rn == "eyebrow_r" ||
                    rn == "eye_hole_l" || rn == "eye_hole_r" || rn.Contains("glass") || rn == "headacce_eye" ||
                    rn == "face_ship" || (rn == "teeth" && tag.Contains("Teeth")))
                {
                    var matsDesc = r.sharedMaterials.Select(m =>
                    {
                        if (!m) return "null";
                        string sh = m.shader ? m.shader.name : "null";
                        var sb = new StringBuilder($"{m.name}({sh},rq={m.renderQueue}");
                        if (m.HasProperty("_IrisUV"))
                        {
                            Vector4 uv = m.GetVector("_IrisUV");
                            sb.Append($",irisUV=({uv.x:F4},{uv.y:F4})");
                        }
                        if (m.HasProperty("_IrisTex") && m.GetTexture("_IrisTex"))
                            sb.Append($",iris={m.GetTexture("_IrisTex").name}");
                        if (m.HasProperty("_GlowInDarkness") && m.GetFloat("_GlowInDarkness") > 0.5f)
                            sb.Append($",glowDark=1,emMap={(m.GetTexture("_EmissionMap") ? m.GetTexture("_EmissionMap").name : "null")}");
                        if (m.HasProperty("_MainTex") && m.GetTexture("_MainTex") && (rn == "face_close" || rn == "face" || rn.Contains("glass")))
                            sb.Append($",mainTex={m.GetTexture("_MainTex").name}");
                        if (m.HasProperty("_DarkColor") && (rn == "face_close" || rn == "face"))
                        {
                            Color dc = m.GetColor("_DarkColor");
                            sb.Append($",dark=({dc.r:F3},{dc.g:F3},{dc.b:F3})");
                        }
                        if (m.HasProperty("_ZBias") && (rn.Contains("eyelash") || rn.Contains("eyebrow") || rn.Contains("eyesclera")))
                            sb.Append($",zBias={m.GetFloat("_ZBias"):F3}");
                        if (sh == "PRISM/NormalTextureMaskBlend")
                            sb.Append($",blend=({m.GetFloat("_BlendSrcFactor")},{m.GetFloat("_BlendDstFactor")}),stencilRef={m.GetFloat("_StencilRef")},readMask={m.GetFloat("_StencilReadMask")}");
                        sb.Append(")");
                        return sb.ToString();
                    });
                    string boneInfo = "";
                    if (r is SkinnedMeshRenderer smr && smr.bones != null && smr.bones.Length > 0 && rn == "teeth")
                    {
                        var bsList = new List<string>();
                        if (smr.sharedMesh)
                        {
                            for (int bi = 0; bi < smr.sharedMesh.blendShapeCount; bi++)
                                bsList.Add($"{smr.sharedMesh.GetBlendShapeName(bi)}={smr.GetBlendShapeWeight(bi):F1}");
                        }
                        boneInfo = $" bones=[{string.Join(",", smr.bones.Select(b => b ? b.name : "null"))}] bs=[{string.Join(",", bsList)}]";
                    }
                    audit.AppendLine($"  {r.transform.parent?.name}/{r.name} (active={r.gameObject.activeInHierarchy},en={r.enabled}){boneInfo}: {string.Join(" | ", matsDesc)}");
                }
            }
            // Verify all MaterialHolder nodes remain strictly inactive
            foreach (var t in actor.GetComponentsInChildren<Transform>(true))
            {
                if (t.name.Equals("MaterialHolder", StringComparison.OrdinalIgnoreCase))
                    audit.AppendLine($"  CarrierCheck {t.parent?.name}/{t.name}: activeSelf={t.gameObject.activeSelf}");
            }
        }

        [MenuItem("PRISM/Verify/Run Line B P2 Accessories & ContactLens 4K Verify Pack")]
        public static void RunLineBP2AccessoryVerify4K()
        {
            Directory.CreateDirectory(P2OutDir);
            var audit = new StringBuilder();
            audit.AppendLine("=== PRISM Dialogue B P2 Accessories, Contact Lenses & Eyepatches Audit ===");
            audit.AppendLine($"Timestamp: {DateTime.Now:yyyy-MM-dd HH:mm:ss}");

            PrismCharacterAssemblerEditor.Benchmark();
            AuditRendererFeatures(audit);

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

            GameObject SpawnMixActor(string tag, int cid, int? setId, PrismAccessoryMixOptions mix, int poseId, int faceId,
                Vector3 stand, float yaw, float dropShadowY, Dictionary<string, float> customExpr = null)
            {
                GameObject actor = mix != null
                    ? PrismCharacterAssemblerEditor.AssembleWithAccessoryMix(cid, setId, null, null, mix, null)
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
                string poseBucket = poseId >= 100 ? "00" : $"{mt:00}";
                string hash = (string)table["poses"][poseBucket][poseId.ToString()];
                var b = LoadBundle(hash, bundles);
                var clip = b.LoadAllAssets<AnimationClip>().First();

                var graph = PlayableGraph.Create($"LineBP2_{tag}");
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
                    drv.preferredSlot = 0;
                    drv.RefreshParts();
                    if (customExpr != null)
                    {
                        drv.SetVowels(0f, 0f, 0f, 0f, 0f);
                        drv.SetWink(0f, 0f);
                        drv.SetExpression(customExpr, false);
                        Gate("PumpDriver", drv, 14);
                    }
                    else
                    {
                        ApplyPerCharaPhotoFace(drv, table, cid, faceId);
                    }
                }
                Gate("SyncConstraintsAndSkin", actor);

                var clothDriver = actor.GetComponent<PrismClothAndColliderDriver>();
                if (clothDriver) clothDriver.ResetToRestAndWarmup(24);
                AlignDropShadowUnderFeet(actor, dropShadowY);
                AuditP2ActorHeadAndAccessories(tag, actor, audit);
                return actor;
            }

            Vector3 GetHeadPos(GameObject actor, Vector3 fallback)
            {
                var drv = actor ? actor.GetComponent<PrismExpressionAndMouthDriver>() : null;
                return (drv && drv.head) ? drv.head.position : fallback;
            }

            void ApplyBalanced4K(PrismCharacterGlobalManager.LightingPreset preset, bool dofOn = false)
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
                globals.shadowFilter = 3;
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
                globals.enableLdrBloom = false;
                globals.SetRimEnvironment(PrismCharacterGlobalManager.RimEnvironmentMode.Off, 0f, 0.85f);
                globals.SetPreset(preset);
            }

            Vector3 stand = new Vector3(0.20f, groundY, -0.35f);

            try
            {
                // P2_01: Juri 2425_11DESR (setId=311010) — Dark-glowing contact lenses (_GlowInDarkness=1 + 11_eye_2425_blm.png) in NightDark
                ClearAllActors();
                ApplyBalanced4K(PrismCharacterGlobalManager.LightingPreset.NightDark, false);
                var a1 = SpawnMixActor("P2_01_Juri_GlowLens", 11, 311010, null, 0, 1, stand, 6f, shadowY);
                globals.ApplyTessellationToAllOwners();
                Vector3 h1 = GetHeadPos(a1, stand + Vector3.up * 1.44f);
                Gate("AimCamera", cam, h1 + new Vector3(0.06f, 0.02f, 0.78f), h1 + new Vector3(0f, 0.00f, 0f), 26f);
                CaptureSharpSSAA4K(cam, 2160, 2160, 1.5f, P2OutDir, "P2_01_Juri_11desr_GlowLens_NightDark.png", false);

                // P2_02: Nichika 2784_24WSDR (setId=324015) — Custom contact lenses (m_eye_l_2784) + Makeup (m_face_2784_24_c24.mat, head/neck zero seam)
                ClearAllActors();
                ApplyBalanced4K(PrismCharacterGlobalManager.LightingPreset.Day, false);
                var a2 = SpawnMixActor("P2_02_Nichika_LensMakeup", 24, 324015, null, 0, 1, stand, 6f, shadowY);
                globals.ApplyTessellationToAllOwners();
                Vector3 h2 = GetHeadPos(a2, stand + Vector3.up * 1.40f);
                Gate("AimCamera", cam, h2 + new Vector3(0.06f, 0.01f, 0.88f), h2 + new Vector3(0f, -0.04f, 0f), 28f);
                CaptureSharpSSAA4K(cam, 2160, 2160, 1.5f, P2OutDir, "P2_02_Nichika_24wsdr_Lens_Makeup_Day.png", false);

                // P2_03: Mano (setId=1010) — Free Mix-and-Match Heterochromia (Left=8101102 glowing/special lens, Right=8242501 Juri lens)
                ClearAllActors();
                ApplyBalanced4K(PrismCharacterGlobalManager.LightingPreset.Day, false);
                var heteroMix = new PrismAccessoryMixOptions
                {
                    inheritCostumeSetAccessories = true,
                    slotOverrides = new Dictionary<PrismAccessoryType, int?>
                    {
                        { PrismAccessoryType.LeftContactLens, 8101102 },
                        { PrismAccessoryType.RightContactLens, 8242501 },
                    }
                };
                var a3 = SpawnMixActor("P2_03_Mano_Heterochromia", 1, 1010, heteroMix, 0, 1, stand, 6f, shadowY);
                globals.ApplyTessellationToAllOwners();
                Vector3 h3 = GetHeadPos(a3, stand + Vector3.up * 1.38f);
                Gate("AimCamera", cam, h3 + new Vector3(0.06f, 0.02f, 0.78f), h3 + new Vector3(0f, 0.00f, 0f), 26f);
                CaptureSharpSSAA4K(cam, 2160, 2160, 1.5f, P2OutDir, "P2_03_Mano_Heterochromia_MixMatch.png", false);

                // P2_04: Mano (setId=1010) — Tinted Multiply Sunglasses 11033 (PRISM/NormalTextureMaskBlend, _BlendSrcFactor=2, _StencilRef=0)
                ClearAllActors();
                ApplyBalanced4K(PrismCharacterGlobalManager.LightingPreset.Day, false);
                var sunMix = new PrismAccessoryMixOptions
                {
                    inheritCostumeSetAccessories = true,
                    slotOverrides = new Dictionary<PrismAccessoryType, int?>
                    {
                        { PrismAccessoryType.Glasses, 1103300 },
                    }
                };
                var a4 = SpawnMixActor("P2_04_Mano_Sunglasses11033", 1, 1010, sunMix, 0, 1, stand, 10f, shadowY);
                globals.ApplyTessellationToAllOwners();
                Vector3 h4 = GetHeadPos(a4, stand + Vector3.up * 1.38f);
                Gate("AimCamera", cam, h4 + new Vector3(0.10f, 0.02f, 0.84f), h4 + new Vector3(0f, -0.01f, 0f), 27f);
                CaptureSharpSSAA4K(cam, 2160, 2160, 1.5f, P2OutDir, "P2_04_Mano_Sunglasses11033_MultiplyLens.png", false);

                // P2_05: Toru (setId=720002) — Translucent Glasses 11036 (PRISM/NormalTextureMaskBlend, SrcAlpha/OneMinusSrcAlpha, RQ=3000)
                ClearAllActors();
                ApplyBalanced4K(PrismCharacterGlobalManager.LightingPreset.Day, false);
                var glassMix = new PrismAccessoryMixOptions
                {
                    inheritCostumeSetAccessories = true,
                    slotOverrides = new Dictionary<PrismAccessoryType, int?>
                    {
                        { PrismAccessoryType.Glasses, 1103600 },
                    }
                };
                var a5 = SpawnMixActor("P2_05_Toru_Glasses11036", 20, 720002, glassMix, 0, 1, stand, -10f, shadowY);
                globals.ApplyTessellationToAllOwners();
                Vector3 h5 = GetHeadPos(a5, stand + Vector3.up * 1.42f);
                Gate("AimCamera", cam, h5 + new Vector3(-0.10f, 0.02f, 0.84f), h5 + new Vector3(0f, -0.01f, 0f), 27f);
                CaptureSharpSSAA4K(cam, 2160, 2160, 1.5f, P2OutDir, "P2_05_Toru_Glasses11036_TranslucentLens.png", false);

                // P2_06: Sakuya 0055_06UVBK (setId=206004) — Left Eyepatch (applyMaterialDataList) + Stacked TeethJewelry 71000 (wide smile!)
                ClearAllActors();
                ApplyBalanced4K(PrismCharacterGlobalManager.LightingPreset.Day, false);
                var eyeTeethMix = new PrismAccessoryMixOptions
                {
                    inheritCostumeSetAccessories = true,
                    slotOverrides = new Dictionary<PrismAccessoryType, int?>
                    {
                        { PrismAccessoryType.TeethJewelry, 7100000 },
                    }
                };
                var wideSmile = new Dictionary<string, float>
                {
                    { "I", 0.85f },
                };
                var a6 = SpawnMixActor("P2_06_Sakuya_Eyepatch_TeethJewelry", 6, 206004, eyeTeethMix, 0, 8, stand, 8f, shadowY, wideSmile);
                globals.ApplyTessellationToAllOwners();
                Vector3 h6 = GetHeadPos(a6, stand + Vector3.up * 1.50f);
                Gate("AimCamera", cam, h6 + new Vector3(0.08f, 0.01f, 0.78f), h6 + new Vector3(0f, -0.01f, 0f), 26f);
                CaptureSharpSSAA4K(cam, 2160, 2160, 1.5f, P2OutDir, "P2_06_Sakuya_Eyepatch10055_TeethJewelry71000.png", false);

                File.WriteAllText(P2AuditPath, audit.ToString(), new UTF8Encoding(false));
                Debug.Log("[LineB_P2] COMPLETE_6_SHOTS_AND_AUDIT");
            }
            finally
            {
                globals.RestoreOfficeMaterials();
                globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
                ClearAllActors();
                foreach (var b in bundles.Values) if (b) b.Unload(true);
                AssetDatabase.SaveAssets();
            }
        }
    }
}
