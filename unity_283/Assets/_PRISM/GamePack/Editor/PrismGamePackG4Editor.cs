using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace Prism283.GamePack.Editor
{
    [InitializeOnLoad]
    public static class PrismGamePackG4Editor
    {
        public const string Ext283RootAssetDir = "Assets/_PRISM/GamePack/Environment/Ext283_v42";
        public const string Ext283TexturesDir = Ext283RootAssetDir + "/textures";
        public const string Ext283LutsDir = Ext283RootAssetDir + "/luts";
        public const string Ext283MaterialsDir = Ext283RootAssetDir + "/Materials";
        public const string ShellFbxPath = Ext283RootAssetDir + "/ext283_building_shell.fbx";
        public const string PropsFbxPath = Ext283RootAssetDir + "/ext283_curb_trees_props.fbx";
        public const string AlignmentJsonPath = Ext283RootAssetDir + "/ext283_unity_alignment_and_anchors.json";
        public const string DualCircuitJsonPath = Ext283RootAssetDir + "/ext283_dual_circuit_materials.json";
        public const string PlayableScenePath = PrismGamePackG3Editor.PlayableScenePath;

        public static string StandaloneBuildDir => Path.GetFullPath(Path.Combine(Application.dataPath, "..", "..", "builds", "283_World_v0.1"));
        public static string StandaloneExePath => Path.Combine(StandaloneBuildDir, "283_World_v0.1.exe");

        static readonly Vector3 Ext283AlignOffset = new Vector3(0.955f, -3.2f, 0.235f);

        const string PendingKey = "Prism.G4.Pending";
        const string ExitKey = "Prism.G4.Exit";
        const string StartedKey = "Prism.G4.Started";

        static PrismGamePackG4Editor()
        {
            EditorApplication.update += WatchPlayMode;
            EditorApplication.playModeStateChanged += OnPlayModeStateChanged;
        }

        [MenuItem("PRISM/GamePack/G4 - 1. Import Ext283 Assets & Build Playable Scene")]
        public static void ImportAndBuildG4Scene()
        {
            try
            {
                AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                var luts = GenerateAndImportUrpLuts();
                ConfigureExt283Textures();
                ConfigureFbxImporters();
                var matByName = ExtractAndConfigureMaterials();
                BuildG4PlayableScene(luts, matByName);
                Debug.Log("[G4] Ext283 import, material tuning, and 283World_Playable_v01 scene assembly completed.");
            }
            catch (Exception ex)
            {
                Debug.LogException(ex);
                if (Application.isBatchMode) EditorApplication.Exit(1);
                throw;
            }
        }

        [MenuItem("PRISM/GamePack/G4 - 2. Run PlayMode Verification & Capture Shots")]
        public static void RunG4PlayModeVerification()
        {
            try
            {
                ImportAndBuildG4Scene();
                EditorSceneManager.OpenScene(PlayableScenePath, OpenSceneMode.Single);

                SessionState.SetBool(PendingKey, true);
                SessionState.SetInt(ExitKey, -1);
                SessionState.SetFloat(StartedKey, (float)EditorApplication.timeSinceStartup);
                EditorApplication.EnterPlaymode();
            }
            catch (Exception ex)
            {
                SessionState.SetBool(PendingKey, false);
                Debug.LogException(ex);
                if (Application.isBatchMode) EditorApplication.Exit(1);
            }
        }

        [MenuItem("PRISM/GamePack/G4 - 3. Build Standalone 283_World_v0.1.exe")]
        public static void BuildStandaloneWindows64()
        {
            try
            {
                if (!File.Exists(Path.GetFullPath(PlayableScenePath)))
                    ImportAndBuildG4Scene();

                Directory.CreateDirectory(StandaloneBuildDir);

                var opts = new BuildPlayerOptions
                {
                    scenes = new[] { PlayableScenePath },
                    locationPathName = StandaloneExePath,
                    target = BuildTarget.StandaloneWindows64,
                    options = BuildOptions.None
                };

                BuildReport report = BuildPipeline.BuildPlayer(opts);
                if (report.summary.result != BuildResult.Succeeded)
                {
                    throw new InvalidOperationException(
                        $"BuildPlayer failed: result={report.summary.result}, errors={report.summary.totalErrors}, warnings={report.summary.totalWarnings}");
                }

                // Copy CatalogV1 into standalone StreamingAssets/CatalogV1 so .exe runs completely self-contained
                string srcCatalog = Path.GetFullPath("Assets/_PRISM/GamePack/StreamingData/CatalogV1");
                string dstCatalog = Path.Combine(StandaloneBuildDir, "283_World_v0.1_Data", "StreamingAssets", "CatalogV1");
                CopyDirectoryRecursive(srcCatalog, dstCatalog);

                // Create empty portable AssetCache folder with README (zero 4.89GB copy locally!)
                string assetCacheDir = Path.Combine(StandaloneBuildDir, "AssetCache");
                Directory.CreateDirectory(assetCacheDir);
                File.WriteAllText(Path.Combine(assetCacheDir, "README.txt"),
                    "283 World v0.1 Portable AssetCache\r\n" +
                    "----------------------------------\r\n" +
                    "Priority 1: Place SCSP bundle cache files in this AssetCache/ folder (flat <hash> or <aa>/<hash> layout).\r\n" +
                    "Priority 2: Optionally configure gamepack_config.json or the SCSP_CACHE_DIR environment variable to point to an external cache folder.\r\n");

                Debug.Log($"[G4] BuildPlayer SUCCEEDED: {StandaloneExePath} | size={report.summary.totalSize / (1024.0 * 1024.0):F1} MB | time={report.summary.totalTime.TotalSeconds:F1}s | warnings={report.summary.totalWarnings}");
            }
            catch (Exception ex)
            {
                Debug.LogException(ex);
                if (Application.isBatchMode) EditorApplication.Exit(1);
                throw;
            }
        }

        // =========================================================================
        // 1. PARSE .CUBE 3D LUT -> URP 1024x32 2D STRIP TEXTURE2D
        // =========================================================================
        struct LutSet
        {
            public Texture2D day;
            public Texture2D dusk;
            public Texture2D night;
        }

        static LutSet GenerateAndImportUrpLuts()
        {
            return new LutSet
            {
                day = ConvertCubeToUrpStrip32(Ext283LutsDir + "/LUT_283_Day_v3_Natural.cube"),
                dusk = ConvertCubeToUrpStrip32(Ext283LutsDir + "/LUT_283_Dusk_v3_Natural.cube"),
                night = ConvertCubeToUrpStrip32(Ext283LutsDir + "/LUT_283_Night_v3_Natural.cube")
            };
        }

        static Texture2D ConvertCubeToUrpStrip32(string cubeAssetPath)
        {
            string fullCubePath = Path.GetFullPath(cubeAssetPath);
            if (!File.Exists(fullCubePath))
                throw new FileNotFoundException("Missing .cube LUT: " + fullCubePath);

            int srcSize = 0;
            var entries = new List<Color>(33 * 33 * 33);
            foreach (string rawLine in File.ReadLines(fullCubePath))
            {
                string line = rawLine.Trim();
                if (string.IsNullOrEmpty(line) || line.StartsWith("#") || line.StartsWith("TITLE") || line.StartsWith("DOMAIN_"))
                    continue;
                if (line.StartsWith("LUT_3D_SIZE", StringComparison.OrdinalIgnoreCase))
                {
                    var parts = line.Split(new[] { ' ', '\t' }, StringSplitOptions.RemoveEmptyEntries);
                    srcSize = int.Parse(parts[1], CultureInfo.InvariantCulture);
                    continue;
                }
                var tok = line.Split(new[] { ' ', '\t' }, StringSplitOptions.RemoveEmptyEntries);
                if (tok.Length >= 3 &&
                    float.TryParse(tok[0], NumberStyles.Float, CultureInfo.InvariantCulture, out float r) &&
                    float.TryParse(tok[1], NumberStyles.Float, CultureInfo.InvariantCulture, out float g) &&
                    float.TryParse(tok[2], NumberStyles.Float, CultureInfo.InvariantCulture, out float b))
                {
                    entries.Add(new Color(Mathf.Clamp01(r), Mathf.Clamp01(g), Mathf.Clamp01(b), 1f));
                }
            }

            if (srcSize <= 1 || entries.Count < srcSize * srcSize * srcSize)
                throw new InvalidDataException($"Invalid .cube LUT {cubeAssetPath}: size={srcSize}, entries={entries.Count}");

            const int dstSize = 32;
            var tex = new Texture2D(dstSize * dstSize, dstSize, TextureFormat.RGBA32, mipChain: false, linear: true);
            Color SampleCube(int r, int g, int b) => entries[b * srcSize * srcSize + g * srcSize + r];

            Color Trilinear(float u, float v, float w)
            {
                float fx = Mathf.Clamp01(u) * (srcSize - 1);
                float fy = Mathf.Clamp01(v) * (srcSize - 1);
                float fz = Mathf.Clamp01(w) * (srcSize - 1);
                int x0 = Mathf.FloorToInt(fx), x1 = Mathf.Min(srcSize - 1, x0 + 1);
                int y0 = Mathf.FloorToInt(fy), y1 = Mathf.Min(srcSize - 1, y0 + 1);
                int z0 = Mathf.FloorToInt(fz), z1 = Mathf.Min(srcSize - 1, z0 + 1);
                float tx = fx - x0, ty = fy - y0, tz = fz - z0;

                Color c000 = SampleCube(x0, y0, z0);
                Color c100 = SampleCube(x1, y0, z0);
                Color c010 = SampleCube(x0, y1, z0);
                Color c110 = SampleCube(x1, y1, z0);
                Color c001 = SampleCube(x0, y0, z1);
                Color c101 = SampleCube(x1, y0, z1);
                Color c011 = SampleCube(x0, y1, z1);
                Color c111 = SampleCube(x1, y1, z1);

                Color c00 = Color.Lerp(c000, c100, tx);
                Color c10 = Color.Lerp(c010, c110, tx);
                Color c01 = Color.Lerp(c001, c101, tx);
                Color c11 = Color.Lerp(c011, c111, tx);
                Color c0 = Color.Lerp(c00, c10, ty);
                Color c1 = Color.Lerp(c01, c11, ty);
                return Color.Lerp(c0, c1, tz);
            }

            for (int b = 0; b < dstSize; b++)
            {
                float w = b / (float)(dstSize - 1);
                for (int g = 0; g < dstSize; g++)
                {
                    float v = g / (float)(dstSize - 1);
                    for (int r = 0; r < dstSize; r++)
                    {
                        float u = r / (float)(dstSize - 1);
                        tex.SetPixel(b * dstSize + r, g, Trilinear(u, v, w));
                    }
                }
            }
            tex.Apply(false, false);

            string stripAssetPath = Path.ChangeExtension(cubeAssetPath, null) + "_Strip32.png";
            File.WriteAllBytes(Path.GetFullPath(stripAssetPath), tex.EncodeToPNG());
            Object.DestroyImmediate(tex);

            AssetDatabase.ImportAsset(stripAssetPath, ImportAssetOptions.ForceSynchronousImport);
            var ti = AssetImporter.GetAtPath(stripAssetPath) as TextureImporter;
            if (ti != null)
            {
                ti.textureType = TextureImporterType.Default;
                ti.sRGBTexture = false;
                ti.mipmapEnabled = false;
                ti.wrapMode = TextureWrapMode.Clamp;
                ti.filterMode = FilterMode.Bilinear;
                ti.anisoLevel = 0;
                ti.npotScale = TextureImporterNPOTScale.None;
                ti.textureCompression = TextureImporterCompression.Uncompressed;
                ti.maxTextureSize = 2048;
                ti.SaveAndReimport();
            }

            var loaded = AssetDatabase.LoadAssetAtPath<Texture2D>(stripAssetPath);
            if (!loaded || loaded.width != 1024 || loaded.height != 32)
                throw new InvalidOperationException("Failed to generate valid 1024x32 URP LUT strip: " + stripAssetPath);
            return loaded;
        }

        // =========================================================================
        // 2. CONFIGURE 241 TEXTURES & 2 FBX MODEL IMPORTERS
        // =========================================================================
        static void ConfigureExt283Textures()
        {
            string fullDir = Path.GetFullPath(Ext283TexturesDir);
            if (!Directory.Exists(fullDir)) throw new DirectoryNotFoundException(fullDir);

            AssetDatabase.StartAssetEditing();
            try
            {
                foreach (string file in Directory.GetFiles(fullDir, "*.png"))
                {
                    string fileName = Path.GetFileName(file);
                    string assetPath = Ext283TexturesDir + "/" + fileName;
                    var ti = AssetImporter.GetAtPath(assetPath) as TextureImporter;
                    if (ti == null) continue;

                    string low = fileName.ToLowerInvariant();
                    bool isNormal = low.Contains("_normal");
                    bool isRough = low.Contains("_rough") || low.Contains("rough_");
                    bool isLightmap = low.Contains("lightmap");
                    bool isSign = low.Contains("sign_") || low.Contains("vending") || low.Contains("plate") || low.Contains("glass");

                    bool dirty = false;
                    var desiredType = isNormal ? TextureImporterType.NormalMap : TextureImporterType.Default;
                    if (ti.textureType != desiredType) { ti.textureType = desiredType; dirty = true; }

                    bool desiredSrgb = !isNormal && !isRough && !isLightmap;
                    if (ti.sRGBTexture != desiredSrgb) { ti.sRGBTexture = desiredSrgb; dirty = true; }

                    int desiredMax = (isSign || isLightmap || low.Contains("pavers")) ? 2048 : 1024;
                    if (ti.maxTextureSize != desiredMax) { ti.maxTextureSize = desiredMax; dirty = true; }

                    if (ti.anisoLevel != 8) { ti.anisoLevel = 8; dirty = true; }

                    var desiredComp = isSign ? TextureImporterCompression.CompressedHQ : TextureImporterCompression.Compressed;
                    if (ti.textureCompression != desiredComp) { ti.textureCompression = desiredComp; dirty = true; }

                    if (dirty) ti.SaveAndReimport();
                }
            }
            finally
            {
                AssetDatabase.StopAssetEditing();
            }
        }

        static void ConfigureFbxImporters()
        {
            foreach (string fbxPath in new[] { ShellFbxPath, PropsFbxPath })
            {
                var mi = AssetImporter.GetAtPath(fbxPath) as ModelImporter;
                if (mi == null) throw new FileNotFoundException("Missing FBX ModelImporter: " + fbxPath);

                bool dirty = false;
                if (!mi.isReadable) { mi.isReadable = true; dirty = true; }
                if (mi.importCameras) { mi.importCameras = false; dirty = true; }
                if (mi.importLights) { mi.importLights = false; dirty = true; }
                if (mi.generateSecondaryUV) { mi.generateSecondaryUV = false; dirty = true; }
                if (mi.materialImportMode != ModelImporterMaterialImportMode.ImportStandard)
                {
                    mi.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
                    dirty = true;
                }
                if (mi.materialName != ModelImporterMaterialName.BasedOnMaterialName)
                {
                    mi.materialName = ModelImporterMaterialName.BasedOnMaterialName;
                    dirty = true;
                }
                if (dirty) mi.SaveAndReimport();
            }
        }

        // =========================================================================
        // 3. EXTRACT & TUNE ALL 165 URP MATERIALS + 11 GLASS SLOTS
        // =========================================================================
        static Dictionary<string, Material> ExtractAndConfigureMaterials()
        {
            Directory.CreateDirectory(Path.GetFullPath(Ext283MaterialsDir));

            // Index all 241 textures by filename stem
            var texByStem = new Dictionary<string, Texture2D>(StringComparer.OrdinalIgnoreCase);
            foreach (string file in Directory.GetFiles(Path.GetFullPath(Ext283TexturesDir), "*.png"))
            {
                string stem = Path.GetFileNameWithoutExtension(file);
                string assetPath = Ext283TexturesDir + "/" + Path.GetFileName(file);
                var tex = AssetDatabase.LoadAssetAtPath<Texture2D>(assetPath);
                if (tex) texByStem[stem] = tex;
            }

            // Extract embedded materials from both FBXs into Ext283_v42/Materials/
            foreach (string fbxPath in new[] { ShellFbxPath, PropsFbxPath })
            {
                var assets = AssetDatabase.LoadAllAssetsAtPath(fbxPath);
                bool anyExtracted = false;
                foreach (var obj in assets)
                {
                    if (obj is Material mat)
                    {
                        string dstPath = Ext283MaterialsDir + "/" + SanitizeFileName(mat.name) + ".mat";
                        if (!File.Exists(Path.GetFullPath(dstPath)))
                        {
                            string err = AssetDatabase.ExtractAsset(mat, dstPath);
                            if (string.IsNullOrEmpty(err)) anyExtracted = true;
                        }
                        else
                        {
                            // Remap FBX to existing extracted material
                            var importer = AssetImporter.GetAtPath(fbxPath);
                            var existing = AssetDatabase.LoadAssetAtPath<Material>(dstPath);
                            if (importer && existing)
                            {
                                importer.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), mat.name), existing);
                                anyExtracted = true;
                            }
                        }
                    }
                }
                if (anyExtracted)
                {
                    AssetDatabase.WriteImportSettingsIfDirty(fbxPath);
                    AssetDatabase.ImportAsset(fbxPath, ImportAssetOptions.ForceUpdate);
                }
            }

            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

            var urpLit = Shader.Find("Universal Render Pipeline/Lit");
            if (!urpLit) throw new InvalidOperationException("Cannot find Universal Render Pipeline/Lit shader.");

            var dualJson = JObject.Parse(File.ReadAllText(Path.GetFullPath(DualCircuitJsonPath)));
            var glassSlotSet = new HashSet<string>(
                dualJson["Glass_Transparent_Slots"]?.Select(t => t.ToString()) ?? Array.Empty<string>(),
                StringComparer.OrdinalIgnoreCase);
            var office2FNames = new HashSet<string>(
                ((JObject)dualJson["LightGroup_Office_2F"]?["materials"])?.Properties().Select(p => p.Name) ?? Array.Empty<string>(),
                StringComparer.OrdinalIgnoreCase);
            var streetNames = new HashSet<string>(
                ((JObject)dualJson["LightGroup_Street_AlwaysOn"]?["materials"])?.Properties().Select(p => p.Name) ?? Array.Empty<string>(),
                StringComparer.OrdinalIgnoreCase);

            var matByName = new Dictionary<string, Material>(StringComparer.OrdinalIgnoreCase);
            int glassCount = 0;

            foreach (string matFile in Directory.GetFiles(Path.GetFullPath(Ext283MaterialsDir), "*.mat"))
            {
                string matPath = Ext283MaterialsDir + "/" + Path.GetFileName(matFile);
                var mat = AssetDatabase.LoadAssetAtPath<Material>(matPath);
                if (!mat) continue;

                matByName[mat.name] = mat;
                if (mat.shader != urpLit) mat.shader = urpLit;

                string mn = mat.name;
                string low = mn.ToLowerInvariant();

                // Bind albedo / normal textures by Step 10 naming convention
                Texture2D albedo = FindTexture(texByStem,
                    "T_" + mn + "_albedo",
                    "T_" + mn,
                    mn + "_albedo",
                    mn);
                Texture2D normal = FindTexture(texByStem,
                    "T_" + mn + "_normal",
                    mn + "_normal");

                if (albedo && mat.GetTexture("_BaseMap") == null)
                    mat.SetTexture("_BaseMap", albedo);
                else if (albedo)
                    mat.SetTexture("_BaseMap", albedo);

                if (normal)
                {
                    mat.SetTexture("_BumpMap", normal);
                    mat.SetFloat("_BumpScale", 0.72f);
                    mat.EnableKeyword("_NORMALMAP");
                }

                // Special explicit texture bindings for pavers & glass
                if (low.Contains("alley") && low.Contains("paver") && texByStem.TryGetValue("alley_west_pavers_albedo", out var ap))
                {
                    mat.SetTexture("_BaseMap", ap);
                    if (texByStem.TryGetValue("alley_west_pavers_normal", out var an))
                    {
                        mat.SetTexture("_BumpMap", an);
                        mat.SetFloat("_BumpScale", 0.65f);
                        mat.EnableKeyword("_NORMALMAP");
                    }
                }
                else if (low.Contains("sidewalk") && low.Contains("paver") && texByStem.TryGetValue("sidewalk_north_pavers_albedo", out var sp))
                {
                    mat.SetTexture("_BaseMap", sp);
                    if (texByStem.TryGetValue("sidewalk_north_pavers_normal", out var sn))
                    {
                        mat.SetTexture("_BumpMap", sn);
                        mat.SetFloat("_BumpScale", 0.65f);
                        mat.EnableKeyword("_NORMALMAP");
                    }
                }

                bool isGlass = glassSlotSet.Contains(mn) ||
                    (low.Contains("glass") && !low.Contains("glasstext")) ||
                    low.Contains("sheercurtain") ||
                    low.Contains("vendingflaptint");

                if (isGlass)
                {
                    glassCount++;
                    ConfigureGlassMaterial(mat, mn, texByStem);
                }
                else
                {
                    // Clean anime-matte opaque surface calibration (prevent plastic specular glare)
                    ConfigureOpaqueMaterial(mat, mn, low);
                }

                // Wire _EmissionMap = _BaseMap on textured dual-circuit signs so backlit text stays razor sharp!
                bool isDualCircuit = office2FNames.Contains(mn) || streetNames.Contains(mn);
                if (isDualCircuit)
                {
                    Texture baseTex = mat.GetTexture("_BaseMap");
                    bool isTexturedSign = baseTex != null &&
                        (low.Contains("sign") || low.Contains("vendingheader") || low.Contains("lightbox") || low.Contains("booksdvd"));
                    if (isTexturedSign)
                        mat.SetTexture("_EmissionMap", baseTex);
                }

                EditorUtility.SetDirty(mat);
            }

            AssetDatabase.SaveAssets();
            Debug.Log($"[G4] Configured {matByName.Count} Ext283 URP materials (including {glassCount} tuned glass/transparent slots).");
            return matByName;
        }

        static Texture2D FindTexture(Dictionary<string, Texture2D> map, params string[] keys)
        {
            foreach (string k in keys)
                if (!string.IsNullOrEmpty(k) && map.TryGetValue(k, out var t) && t) return t;
            return null;
        }

        static void ConfigureOpaqueMaterial(Material mat, string mn, string low)
        {
            mat.SetFloat("_Surface", 0f);
            mat.SetFloat("_Blend", 0f);
            mat.SetInt("_SrcBlend", (int)BlendMode.One);
            mat.SetInt("_DstBlend", (int)BlendMode.Zero);
            mat.SetInt("_ZWrite", 1);
            mat.DisableKeyword("_SURFACE_TYPE_TRANSPARENT");

            // Ensure base color is clean white when albedo texture drives the look (Blender FBX sometimes imports grey baseColor)
            if (mat.GetTexture("_BaseMap") != null)
            {
                Color cur = mat.GetColor("_BaseColor");
                if (cur.r < 0.85f && cur.g < 0.85f && cur.b < 0.85f && !low.Contains("dark"))
                    mat.SetColor("_BaseColor", Color.white);
            }

            bool isTransparentDecal = low.Contains("sign_s01_283") ||
                                      low.Contains("petglasstext") ||
                                      low.Contains("petshopwhite") ||
                                      low.Contains("cleandiscount");
            bool isLeafOrAlphaCut = low.Contains("leaf") || low.Contains("leaves") || low.Contains("foliage") ||
                                    low.Contains("canopy") || low.Contains("shrub");
            bool isMetal = low.Contains("metal") || low.Contains("chrome") || low.Contains("steel") ||
                           low.Contains("alu") || low.Contains("rail") || low.Contains("gold") ||
                           low.Contains("pole") || low.Contains("pipe") || low.Contains("frame");
            bool isGlossy = low.Contains("sign") || low.Contains("vending") ||
                            low.Contains("opal") || low.Contains("lens");

            if (isTransparentDecal)
            {
                // Transparent alpha window signage (2 8 3 window lettering, Dogs & Cats, 20% discount, Pet Shop text)
                mat.SetFloat("_Surface", 1f);
                mat.SetFloat("_Blend", 0f);
                mat.SetInt("_SrcBlend", (int)BlendMode.SrcAlpha);
                mat.SetInt("_DstBlend", (int)BlendMode.OneMinusSrcAlpha);
                mat.SetInt("_ZWrite", 0);
                mat.SetFloat("_AlphaClip", 0f);
                mat.DisableKeyword("_ALPHATEST_ON");
                mat.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
                mat.SetFloat("_Cull", low.Contains("sign_s01_283") ? 0f : 2f); // 2 8 3 visible from both inside 0010 & outside street!
                mat.renderQueue = (int)RenderQueue.Transparent + 10;
                mat.SetFloat("_Smoothness", 0.25f);
                mat.SetFloat("_Metallic", 0f);
                mat.SetColor("_BaseColor", Color.white);
                return;
            }

            if (isLeafOrAlphaCut && !low.Contains("wire"))
            {
                mat.SetFloat("_AlphaClip", 1f);
                mat.SetFloat("_Cutoff", 0.35f);
                mat.EnableKeyword("_ALPHATEST_ON");
                mat.SetFloat("_Cull", 0f); // Double-sided foliage
                mat.renderQueue = (int)RenderQueue.AlphaTest;
                mat.SetFloat("_Smoothness", 0.14f);
                mat.SetFloat("_Metallic", 0f);
            }
            else
            {
                mat.SetFloat("_AlphaClip", 0f);
                mat.DisableKeyword("_ALPHATEST_ON");
                mat.SetFloat("_Cull", 2f); // Backface cull for solid architecture
                mat.renderQueue = (int)RenderQueue.Geometry;

                if (isMetal)
                {
                    mat.SetFloat("_Metallic", 0.45f);
                    mat.SetFloat("_Smoothness", 0.56f);
                }
                else if (isGlossy)
                {
                    mat.SetFloat("_Metallic", 0.05f);
                    mat.SetFloat("_Smoothness", 0.42f);
                }
                else
                {
                    // Clean anime architectural plaster/concrete/wood/road
                    mat.SetFloat("_Metallic", 0.0f);
                    mat.SetFloat("_Smoothness", 0.14f);
                }
            }
        }

        static void ConfigureGlassMaterial(Material mat, string mn, Dictionary<string, Texture2D> texByStem)
        {
            mat.SetFloat("_Surface", 1f);
            mat.SetFloat("_Blend", 0f);
            mat.SetInt("_SrcBlend", (int)BlendMode.SrcAlpha);
            mat.SetInt("_DstBlend", (int)BlendMode.OneMinusSrcAlpha);
            mat.SetInt("_ZWrite", 0);
            mat.SetFloat("_AlphaClip", 0f);
            mat.DisableKeyword("_ALPHATEST_ON");
            mat.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            mat.EnableKeyword("_ENVIRONMENTREFLECTIONS_ON");
            mat.EnableKeyword("_SPECULARHIGHLIGHTS_ON");
            mat.renderQueue = (int)RenderQueue.Transparent;
            mat.SetFloat("_Cull", 0f); // Double-sided glass panes look clean from all angles

            if (mn.Equals("Mat_S7_Glass_283Clear", StringComparison.OrdinalIgnoreCase))
            {
                // Crystal-clear 283 office window glass: natural subtle sky tint, crisp inside-out visibility
                mat.SetTexture("_BaseMap", null);
                mat.SetColor("_BaseColor", new Color(0.84f, 0.93f, 1.00f, 0.11f));
                mat.SetFloat("_Smoothness", 0.94f);
                mat.SetFloat("_Metallic", 0.14f);
            }
            else if (mn.Equals("Mat_S7_Glass_CleanBlueGrey", StringComparison.OrdinalIgnoreCase))
            {
                // Dry cleaners window: moderate cool blue-grey reflection toning down the interior poster
                if (texByStem.TryGetValue("T_Glass_CleanBlueGrey_RGBA", out var t))
                    mat.SetTexture("_BaseMap", t);
                mat.SetColor("_BaseColor", new Color(0.46f, 0.58f, 0.72f, 0.66f));
                mat.SetFloat("_Smoothness", 0.90f);
                mat.SetFloat("_Metallic", 0.24f);
            }
            else if (mn.Equals("Mat_S91_PetGlass_SplitFrosted", StringComparison.OrdinalIgnoreCase))
            {
                if (texByStem.TryGetValue("T_Glass_PetSplitFrosted_RGBA", out var t))
                    mat.SetTexture("_BaseMap", t);
                mat.SetColor("_BaseColor", new Color(0.82f, 0.89f, 0.94f, 0.78f));
                mat.SetFloat("_Smoothness", 0.78f);
                mat.SetFloat("_Metallic", 0.16f);
            }
            else if (mn.Equals("Mat_S7_Glass_Frosted", StringComparison.OrdinalIgnoreCase))
            {
                // Frosted privacy glass (completely hides unbuilt interiors)
                mat.SetTexture("_BaseMap", null);
                mat.SetColor("_BaseColor", new Color(0.84f, 0.89f, 0.93f, 0.86f));
                mat.SetFloat("_Smoothness", 0.50f);
                mat.SetFloat("_Metallic", 0.06f);
            }
            else if (mn.Equals("Mat_S7_Glass_UpperSky", StringComparison.OrdinalIgnoreCase))
            {
                // 3F & unbuilt upper windows: deep sky-reflective glass (zero hollowness!)
                mat.SetTexture("_BaseMap", null);
                mat.SetColor("_BaseColor", new Color(0.32f, 0.45f, 0.62f, 0.88f));
                mat.SetFloat("_Smoothness", 0.93f);
                mat.SetFloat("_Metallic", 0.34f);
            }
            else if (mn.Equals("Mat_S9_Glass_2FTreeOffice", StringComparison.OrdinalIgnoreCase))
            {
                // 2F Tree-side office window: reflective day, warm glowing night_on, dark night_off
                mat.SetTexture("_BaseMap", null);
                mat.SetColor("_BaseColor", new Color(0.38f, 0.48f, 0.60f, 0.84f));
                mat.SetFloat("_Smoothness", 0.88f);
                mat.SetFloat("_Metallic", 0.24f);
            }
            else if (mn.Equals("Mat_S7_Glass_StoreClear", StringComparison.OrdinalIgnoreCase))
            {
                mat.SetTexture("_BaseMap", null);
                mat.SetColor("_BaseColor", new Color(0.68f, 0.78f, 0.86f, 0.40f));
                mat.SetFloat("_Smoothness", 0.90f);
                mat.SetFloat("_Metallic", 0.18f);
            }
            else if (mn.Equals("Mat_S8v42_VendingGlass", StringComparison.OrdinalIgnoreCase))
            {
                mat.SetTexture("_BaseMap", null);
                mat.SetColor("_BaseColor", new Color(0.84f, 0.93f, 1.00f, 0.24f));
                mat.SetFloat("_Smoothness", 0.95f);
                mat.SetFloat("_Metallic", 0.15f);
            }
            else if (mn.Equals("Mat_S8v42_VendingFlapTint", StringComparison.OrdinalIgnoreCase))
            {
                mat.SetTexture("_BaseMap", null);
                mat.SetColor("_BaseColor", new Color(0.24f, 0.30f, 0.38f, 0.72f));
                mat.SetFloat("_Smoothness", 0.82f);
                mat.SetFloat("_Metallic", 0.12f);
            }
            else if (mn.Equals("Mat_S92_283_SheerCurtain", StringComparison.OrdinalIgnoreCase))
            {
                mat.SetTexture("_BaseMap", null);
                mat.SetColor("_BaseColor", new Color(0.97f, 0.95f, 0.90f, 0.06f));
                mat.SetFloat("_Smoothness", 0.14f);
                mat.SetFloat("_Metallic", 0.0f);
                mat.renderQueue = (int)RenderQueue.Transparent - 2;
            }
            else
            {
                // Any additional preserved glass slot (e.g. 11th glass slot)
                mat.SetColor("_BaseColor", new Color(0.66f, 0.78f, 0.88f, 0.46f));
                mat.SetFloat("_Smoothness", 0.90f);
                mat.SetFloat("_Metallic", 0.20f);
            }
        }

        static string SanitizeFileName(string name)
        {
            foreach (char c in Path.GetInvalidFileNameChars())
                name = name.Replace(c, '_');
            return name;
        }

        // =========================================================================
        // 4. ASSEMBLE 283World_Playable_v01.unity FOR STAGE G4
        // =========================================================================
        static void BuildG4PlayableScene(LutSet luts, Dictionary<string, Material> matByName)
        {
            // Start from clean G3 baseline (preserves all 0010 anchors, PRISM globals, and verified setup)
            var scene = PrismGamePackG3Editor.BuildPlayableScene();

            var office = GameObject.Find("DioramaBackground_0001_0101");
            var worldRoot = GameObject.Find("283World_Locations");
            var registry = worldRoot ? worldRoot.GetComponent<PrismWorldLocationRegistry>() : null;
            var session = Object.FindFirstObjectByType<PrismWorldSession>();
            var globals = Object.FindFirstObjectByType<PrismCharacterGlobalManager>();

            if (!office || !worldRoot || !registry || !session || !globals)
                throw new InvalidOperationException("Missing core G3 objects in 283World_Playable_v01.");

            // Remove old G3 empty HotPlug_* placeholders
            foreach (string oldSlot in new[] { "HotPlug_Meeting_2F", "HotPlug_Entrance_1F_North", "HotPlug_Porch_1F_SW", "HotPlug_Street_Corner", "HotPlug_Rooftop_RF" })
            {
                var tr = worldRoot.transform.Find(oldSlot);
                if (tr) Object.DestroyImmediate(tr.gameObject);
            }

            // Instantiate Ext283_v42 Building Shell & Curb/Trees/Props aligned to 0010 at origin
            var extRoot = new GameObject("Ext283_v42_Root");
            extRoot.transform.SetParent(worldRoot.transform, false);

            var shellPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(ShellFbxPath);
            var propsPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(PropsFbxPath);
            if (!shellPrefab || !propsPrefab)
                throw new InvalidOperationException("Failed to load Ext283 FBX prefabs.");

            var shellGo = (GameObject)PrefabUtility.InstantiatePrefab(shellPrefab, extRoot.transform);
            shellGo.name = "ext283_building_shell";
            shellGo.transform.localPosition = Ext283AlignOffset;
            shellGo.transform.localRotation = Quaternion.identity;
            shellGo.transform.localScale = Vector3.one;

            var propsGo = (GameObject)PrefabUtility.InstantiatePrefab(propsPrefab, extRoot.transform);
            propsGo.name = "ext283_curb_trees_props";
            propsGo.transform.localPosition = Ext283AlignOffset;
            propsGo.transform.localRotation = Quaternion.identity;
            propsGo.transform.localScale = Vector3.one;

            // Find Step8_Street_OverheadWires
            GameObject overheadWiresGo = FindChildByName(propsGo.transform, "Step8_Street_OverheadWires");
            if (!overheadWiresGo)
                Debug.LogWarning("[G4] Step8_Street_OverheadWires node not found inside ext283_curb_trees_props.");

            // Hide 0010 fake outdoor sky, fake outdoor trees, and duplicate 0010 Moji/Window overlays
            var hiddenBackdrops = Hide0010FakeBackdrops(office);

            // Add solid MeshColliders to building shell & structural curb props + guard rails + hollow-floor blockers
            int meshColCount = AddExteriorMeshColliders(shellGo, propsGo);
            var safetyRoot = CreateSafetyRailAndHollowBlockers(extRoot.transform);
            Debug.Log($"[G4] Added {meshColCount} exterior MeshColliders + safety rails & hollow interior blockers.");

            // Build Dual-Circuit Lighting & Environment Controller
            var envGo = new GameObject("283World_EnvironmentController");
            envGo.transform.SetParent(worldRoot.transform, false);
            var envCtrl = envGo.AddComponent<PrismWorldEnvironmentController>();
            envCtrl.ext283ShellRoot = shellGo;
            envCtrl.ext283PropsRoot = propsGo;
            envCtrl.overheadWiresObject = overheadWiresGo;
            envCtrl.officeRoot = office;
            envCtrl.hiddenOfficeBackdropObjects = hiddenBackdrops;
            envCtrl.dayLutTexture = luts.day;
            envCtrl.duskLutTexture = luts.dusk;
            envCtrl.nightLutTexture = luts.night;
            envCtrl.lutContribution = 0.52f;

            PopulateDualCircuitDataAndLights(envCtrl, matByName, extRoot.transform);

            // Add Exterior ReflectionProbe for anime glass sky reflections
            var probeGo = new GameObject("Ext283_ReflectionProbe");
            probeGo.transform.SetParent(extRoot.transform, false);
            probeGo.transform.localPosition = new Vector3(3.5f, 3.0f, -4.0f);
            var probe = probeGo.AddComponent<ReflectionProbe>();
            probe.mode = ReflectionProbeMode.Realtime;
            probe.refreshMode = ReflectionProbeRefreshMode.ViaScripting;
            probe.timeSlicingMode = ReflectionProbeTimeSlicingMode.NoTimeSlicing;
            probe.size = new Vector3(45f, 30f, 45f);
            probe.resolution = 256;
            probe.clearFlags = ReflectionProbeClearFlags.Skybox;
            envCtrl.exteriorReflectionProbe = probe;

            // Update Location Registry with all 7 unlocked solid locations + 1 greyed Meeting Room
            ConfigureG4LocationRegistry(registry, office, extRoot);

            // Wire session
            session.environmentController = envCtrl;

            // Apply Day lighting once in edit mode so scene opens bright & clean
            envCtrl.ApplyLightingPreset(PrismCharacterGlobalManager.LightingPreset.Day, globals);

            // Preserve official G0/G3 nearClipPlane=0.01f for PRISM Hair ZBias parity while covering exterior far views
            if (session.mainCamera)
            {
                session.mainCamera.nearClipPlane = 0.01f;
                session.mainCamera.farClipPlane = 200f;
            }

            if (!EditorSceneManager.SaveScene(scene, PlayableScenePath))
                throw new IOException("Failed to save G4 playable scene: " + PlayableScenePath);

            AssetDatabase.SaveAssets();
        }

        static List<GameObject> Hide0010FakeBackdrops(GameObject office)
        {
            var hidden = new List<GameObject>();
            foreach (var t in office.GetComponentsInChildren<Transform>(true))
            {
                string n = t.name;
                // Hide 0010 fake sky domes, fake tree cards, and duplicate 0010 Moji_283 planes
                // (keep windowfream_wood and all real 0010 indoor furniture/walls active!)
                if (n.Equals("Office_Sky_Group", StringComparison.OrdinalIgnoreCase) ||
                    n.Equals("Office_Window_Group", StringComparison.OrdinalIgnoreCase))
                {
                    t.gameObject.SetActive(false);
                    hidden.Add(t.gameObject);
                }
                else if (n.Equals("Tree", StringComparison.OrdinalIgnoreCase) ||
                         n.Equals("Tree01", StringComparison.OrdinalIgnoreCase) ||
                         n.Equals("Tree02", StringComparison.OrdinalIgnoreCase) ||
                         n.Equals("Tree03", StringComparison.OrdinalIgnoreCase))
                {
                    t.gameObject.SetActive(false);
                    hidden.Add(t.gameObject);
                }
            }
            Debug.Log($"[G4] Hid {hidden.Count} legacy 0010 fake sky/tree backdrop nodes.");
            return hidden;
        }

        static int AddExteriorMeshColliders(GameObject shellGo, GameObject propsGo)
        {
            int count = 0;

            bool ShouldSkipCollider(string goName, bool isProps)
            {
                string low = goName.ToLowerInvariant();
                if (low.Contains("overheadwire") || low.Contains("wire")) return true;
                if (low.Contains("leaf") || low.Contains("leaves") || low.Contains("canopy") || low.Contains("foliage")) return true;
                if (low.Contains("curtain") || low.Contains("sheer")) return true;
                if (low.Contains("lamp_lens") || low.Contains("bulb") || low.Contains("decal")) return true;
                // Keep street tree trunks solid if desired, skip delicate twigs/shrubs in props
                if (isProps && (low.Contains("bush") || low.Contains("shrub") || low.Contains("hedge") || low.Contains("weed"))) return true;
                return false;
            }

            foreach (var mf in shellGo.GetComponentsInChildren<MeshFilter>(true))
            {
                if (!mf.sharedMesh || mf.sharedMesh.vertexCount < 3) continue;
                if (ShouldSkipCollider(mf.name, false)) continue;
                if (!mf.GetComponent<Collider>())
                {
                    var mc = mf.gameObject.AddComponent<MeshCollider>();
                    mc.sharedMesh = mf.sharedMesh;
                    count++;
                }
            }

            foreach (var mf in propsGo.GetComponentsInChildren<MeshFilter>(true))
            {
                if (!mf.sharedMesh || mf.sharedMesh.vertexCount < 3) continue;
                if (ShouldSkipCollider(mf.name, true)) continue;
                if (!mf.GetComponent<Collider>())
                {
                    var mc = mf.gameObject.AddComponent<MeshCollider>();
                    mc.sharedMesh = mf.sharedMesh;
                    count++;
                }
            }

            return count;
        }

        static Vector3 BlenderToUnity0010(float bx, float by, float bz)
        {
            // Unity_ext283(X, Y, Z) = (-bx, bz, -by); plus Ext283AlignOffset (0.955, -3.2, 0.235)
            return new Vector3(-bx + Ext283AlignOffset.x, bz + Ext283AlignOffset.y, -by + Ext283AlignOffset.z);
        }

        static GameObject CreateSafetyRailAndHollowBlockers(Transform parent)
        {
            var root = new GameObject("Ext283_SafetyColliders_And_HollowBlockers");
            root.transform.SetParent(parent, false);

            void AddBlenderBox(string name, float bxMin, float bxMax, float byMin, float byMax, float bzMin, float bzMax)
            {
                Vector3 p0 = BlenderToUnity0010(bxMin, byMin, bzMin);
                Vector3 p1 = BlenderToUnity0010(bxMax, byMax, bzMax);
                Vector3 min = Vector3.Min(p0, p1);
                Vector3 max = Vector3.Max(p0, p1);
                Vector3 size = max - min;
                if (size.x < 0.02f || size.y < 0.02f || size.z < 0.02f) return;

                var go = new GameObject(name);
                go.transform.SetParent(root.transform, false);
                go.transform.position = (min + max) * 0.5f;
                var bc = go.AddComponent<BoxCollider>();
                bc.size = size;
            }

            // 1. Solid Hollow-Interior Blockers (prevent camera/idol from ever clipping into unbuilt rooms!)
            //    Coordinates in Blender space (shrunk 0.16m inward from shell walls so outer walkways remain clear)
            //    - 1F North Shops hollow interior (Dry Cleaners + Pet Shop + Hon Bookstore)
            AddBlenderBox("Blocker_Hollow_1F_Shops", -2.55f, 11.40f, -11.30f, 3.65f, 0.10f, 2.95f);
            //    - 2F Meeting Room P21 & East Stairwell 0551 hollow interior
            AddBlenderBox("Blocker_Hollow_2F_MeetingP21", 6.55f, 11.45f, -4.55f, 3.55f, 3.10f, 6.02f);
            AddBlenderBox("Blocker_Hollow_Stairwell_0551", 6.55f, 11.45f, -7.80f, -4.75f, 0.10f, 9.20f);
            //    - 2F South unbuilt bay behind 0010 (south of Y = -4.2)
            AddBlenderBox("Blocker_Hollow_2F_SouthCore", -2.45f, 6.35f, -10.80f, -4.35f, 3.15f, 6.02f);
            //    - 3F Unbuilt entire floor interior (north of 3F SW Terrace at Y = -9.6)
            AddBlenderBox("Blocker_Hollow_3F_NorthCore", -2.55f, 11.45f, -9.45f, 3.65f, 6.25f, 9.15f);
            //    - 3F East Store_3F room interior
            AddBlenderBox("Blocker_Hollow_3F_Store3F", 7.38f, 11.45f, -13.05f, -8.10f, 6.25f, 8.95f);

            // 2. Rooftop RF Perimeter Invisible Guard Rails (prevent falling off roof at Z=9.315)
            AddBlenderBox("GuardRail_RF_North", -3.10f, 11.90f, 4.05f, 4.45f, 9.20f, 12.20f);
            AddBlenderBox("GuardRail_RF_South", -3.10f, 11.90f, -10.60f, -10.20f, 9.20f, 12.20f);
            AddBlenderBox("GuardRail_RF_West", -3.15f, -2.75f, -10.60f, 4.45f, 9.20f, 12.20f);
            AddBlenderBox("GuardRail_RF_East", 11.50f, 11.90f, -10.60f, 4.45f, 9.20f, 12.20f);

            // 3. 3F SW Terrace Guard Rails (Blender X ~ -2.8..2.6, Y ~ -13.3..-9.6, Z = 6.20)
            AddBlenderBox("GuardRail_3FSW_South", -3.05f, 3.10f, -13.45f, -13.10f, 6.10f, 8.80f);
            AddBlenderBox("GuardRail_3FSW_West", -3.10f, -2.75f, -13.45f, -9.40f, 6.10f, 8.80f);

            // 4. 2F West Corridor Outer Railing Guard (Blender X ~ -4.35, Y ~ -9.6..4.0, Z = 3.20)
            AddBlenderBox("GuardRail_2FWest_Outer", -4.65f, -4.30f, -9.80f, 4.10f, 3.10f, 5.85f);

            return root;
        }

        static void PopulateDualCircuitDataAndLights(
            PrismWorldEnvironmentController envCtrl,
            Dictionary<string, Material> matByName,
            Transform extRoot)
        {
            var dualJson = JObject.Parse(File.ReadAllText(Path.GetFullPath(DualCircuitJsonPath)));

            // 1. LightGroup_Office_2F materials
            envCtrl.office2FMaterials.Clear();
            var officeMatsObj = (JObject)dualJson["LightGroup_Office_2F"]?["materials"];
            if (officeMatsObj != null)
            {
                foreach (var prop in officeMatsObj.Properties())
                {
                    if (!matByName.TryGetValue(prop.Name, out var mat) || !mat) continue;
                    var v = (JObject)prop.Value;
                    if (v["night_on_emit"] == null) continue;
                    var emitArr = v["night_on_emit"].Select(x => x.Value<float>()).ToArray();
                    float nightOn = v["night_on_strength"]?.Value<float>() ?? 1.0f;
                    float nightOff = v["night_off_strength"]?.Value<float>() ?? 0.0f;
                    float dayStr = v["day_strength"]?.Value<float>() ?? 0.0f;

                    envCtrl.office2FMaterials.Add(new PrismDualCircuitMaterialEntry
                    {
                        materialName = prop.Name,
                        material = mat,
                        emitColor = new Color(emitArr[0], emitArr[1], emitArr[2], 1f),
                        dayStrength = prop.Name.Contains("SheerCurtain") ? 0f : (prop.Name.Contains("Sign_S01_283") ? 0.12f : dayStr),
                        duskStrength = nightOn * 0.42f,
                        nightOnStrength = nightOn,
                        nightOffStrength = nightOff,
                        scaleBaseColorAtNight = prop.Name.Contains("TreeOffice") || prop.Name.Contains("SheerCurtain")
                    });
                }
            }

            // 2. LightGroup_Street_AlwaysOn materials
            envCtrl.streetAlwaysOnMaterials.Clear();
            var streetMatsObj = (JObject)dualJson["LightGroup_Street_AlwaysOn"]?["materials"];
            if (streetMatsObj != null)
            {
                foreach (var prop in streetMatsObj.Properties())
                {
                    if (!matByName.TryGetValue(prop.Name, out var mat) || !mat) continue;
                    var v = (JObject)prop.Value;
                    if (v["night_emit"] == null) continue;
                    var emitArr = v["night_emit"].Select(x => x.Value<float>()).ToArray();
                    float nightStr = v["night_strength"]?.Value<float>() ?? 1.0f;

                    envCtrl.streetAlwaysOnMaterials.Add(new PrismDualCircuitMaterialEntry
                    {
                        materialName = prop.Name,
                        material = mat,
                        emitColor = new Color(emitArr[0], emitArr[1], emitArr[2], 1f),
                        dayStrength = 0f,
                        duskStrength = nightStr * 0.72f,
                        nightOnStrength = nightStr,
                        nightOffStrength = nightStr,
                        scaleBaseColorAtNight = false
                    });
                }
            }

            // 3. Create 2F Office Spill Point Lights from unity_lights_ref
            var lightsRoot = new GameObject("Ext283_DualCircuit_Lights");
            lightsRoot.transform.SetParent(extRoot, false);

            envCtrl.office2FSpillLights.Clear();
            var refLights = (JArray)dualJson["LightGroup_Office_2F"]?["unity_lights_ref"];
            if (refLights != null)
            {
                foreach (JObject item in refLights)
                {
                    string lname = item["name"]?.ToString() ?? "Office2F_Spill";
                    var loc = item["loc_blender"].Select(x => x.Value<float>()).ToArray();
                    var col = item["color"].Select(x => x.Value<float>()).ToArray();
                    float energy = item["energy"]?.Value<float>() ?? 60f;

                    var lgo = new GameObject(lname);
                    lgo.transform.SetParent(lightsRoot.transform, false);
                    // Nudge slightly outside the window plane so URP Point Light illuminates the facade & 283 sign
                    Vector3 uPos = BlenderToUnity0010(loc[0], loc[1], loc[2]);
                    if (lname.Contains("North")) uPos.z -= 0.45f;
                    else if (lname.Contains("West")) uPos.x += 0.45f;
                    lgo.transform.position = uPos;

                    var l = lgo.AddComponent<Light>();
                    l.type = LightType.Point;
                    l.color = new Color(col[0], col[1], col[2], 1f);
                    l.range = 8.5f;
                    l.intensity = Mathf.Clamp(energy * 0.022f, 0.85f, 2.2f);
                    l.shadows = LightShadows.None;
                    envCtrl.office2FSpillLights.Add(l);
                }
            }

            // 4. Create 1F Always-On Street / Shop / Lamp Lights (Gamma-calibrated: warm pools without white hotspots!)
            envCtrl.streetAlwaysOnLights.Clear();
            void AddStreetLight(string lname, float bx, float by, float bz, Color color, float range, float intensity)
            {
                var lgo = new GameObject(lname);
                lgo.transform.SetParent(lightsRoot.transform, false);
                lgo.transform.position = BlenderToUnity0010(bx, by, bz);
                var l = lgo.AddComponent<Light>();
                l.type = LightType.Point;
                l.color = color;
                l.range = range;
                l.intensity = intensity;
                l.shadows = LightShadows.None;
                envCtrl.streetAlwaysOnLights.Add(l);
            }

            // Street corner lamp / north sidewalk pool
            AddStreetLight("Street_Lamp_NW_Pool", -4.8f, 5.4f, 4.4f, new Color(1.00f, 0.94f, 0.80f), 13.0f, 1.85f);
            // 1F Cleaners cool-white fascia & window spill
            AddStreetLight("Street_1F_Cleaners_Spill", -0.6f, 4.9f, 2.4f, new Color(0.90f, 0.95f, 1.00f), 7.5f, 1.25f);
            // 1F Pet shop / Hon corner warm lightbox spill
            AddStreetLight("Street_1F_PetHon_Spill", 5.8f, 4.9f, 2.3f, new Color(1.00f, 0.92f, 0.78f), 8.0f, 1.35f);
            // West alley vending machine + corner lightbox spill
            AddStreetLight("Street_West_Vending_Spill", -4.3f, 1.2f, 1.9f, new Color(0.94f, 0.97f, 1.00f), 6.5f, 1.05f);
            // 1F SW Main Door porch warm sconce
            AddStreetLight("Street_1F_SWPorch_Sconce", 0.5f, -12.4f, 2.4f, new Color(1.00f, 0.88f, 0.68f), 7.0f, 1.15f);
            // 3F SW Terrace gentle warm wall sconce (subtle ambient glow, zero wall blowout!)
            AddStreetLight("Terrace_3F_SW_Fill", -0.8f, -11.8f, 8.2f, new Color(1.00f, 0.85f, 0.65f), 6.0f, 0.42f);

            Debug.Log($"[G4] Wired Dual-Circuit: Office2F={envCtrl.office2FMaterials.Count} mats / {envCtrl.office2FSpillLights.Count} lights | StreetAlwaysOn={envCtrl.streetAlwaysOnMaterials.Count} mats / {envCtrl.streetAlwaysOnLights.Count} lights.");
        }

        static void ConfigureG4LocationRegistry(PrismWorldLocationRegistry registry, GameObject office, GameObject extRoot)
        {
            // Keep existing 0010 office location (index 0) and ensure it stays active when unselected
            var officeLoc = registry.locations.FirstOrDefault(l => l.id == "office_2f");
            if (officeLoc == null)
                throw new InvalidOperationException("Missing office_2f location in G3 registry.");
            officeLoc.keepActiveWhenUnselected = true;
            officeLoc.lockedPlaceholder = false;
            officeLoc.isAvailable = true;
            officeLoc.sceneRoot = office;
            // Refine 0010 bounds so camera can step closer to the 283 north window (-Z) without clipping outside
            officeLoc.boundsMin = new Vector3(-4.80f, 0.35f, -2.95f);
            officeLoc.boundsMax = new Vector3(3.50f, 2.40f, 3.35f);

            // Parse exact official anchors from ext283_unity_alignment_and_anchors.json
            var alignJson = JObject.Parse(File.ReadAllText(Path.GetFullPath(AlignmentJsonPath)));
            var anchorMap = new Dictionary<string, (Vector3 pos, float yaw, string label)>(StringComparer.OrdinalIgnoreCase);
            foreach (JObject a in (JArray)alignJson["gameplay_anchors"])
            {
                string name = a["name"].ToString();
                var p = a["unity_pos_0010_origin"].Select(x => x.Value<float>()).ToArray();
                float yaw = a["unity_yaw_deg"].Value<float>();
                string label = a["label_zh"].ToString();
                anchorMap[name] = (new Vector3(p[0], p[1], p[2]), yaw, label);
            }

            Vector3 SnapFloorY(Vector3 pos, float maxDrop = 0.6f)
            {
                Vector3 probeStart = pos + Vector3.up * 0.65f;
                if (Physics.Raycast(probeStart, Vector3.down, out RaycastHit hit, 0.65f + maxDrop, ~0, QueryTriggerInteraction.Ignore))
                {
                    if (Mathf.Abs(hit.point.y - pos.y) <= 0.45f)
                        return new Vector3(pos.x, hit.point.y, pos.z);
                }
                return pos;
            }

            PrismWorldLocation BuildExteriorLocation(
                string id,
                string displayName,
                string zoneTag,
                string anchorKey,
                Vector3 boundsMin,
                Vector3 boundsMax,
                Vector3 camOffset,
                float lookHeight,
                float? yawOverride = null)
            {
                if (!anchorMap.TryGetValue(anchorKey, out var info))
                    throw new KeyNotFoundException("Missing anchor in alignment JSON: " + anchorKey);

                Vector3 snapped = SnapFloorY(info.pos);
                float yaw = yawOverride ?? info.yaw;
                return new PrismWorldLocation
                {
                    id = id,
                    displayName = displayName,
                    zoneTag = zoneTag,
                    isAvailable = true,
                    lockedPlaceholder = false,
                    keepActiveWhenUnselected = true,
                    unavailableReason = "",
                    sceneRoot = extRoot,
                    boundsMin = boundsMin,
                    boundsMax = boundsMax,
                    defaultAnchorId = id + "_main",
                    anchors = new List<PrismPoseAnchor>
                    {
                        new PrismPoseAnchor
                        {
                            id = id + "_main",
                            displayName = displayName,
                            isSeated = false,
                            position = snapped,
                            yaw = yaw,
                            floorY = snapped.y,
                            seatCushionTopY = 0f,
                            defaultCameraOffset = camOffset,
                            defaultLookHeight = lookHeight
                        }
                    }
                };
            }

            // 7 Unlocked 100% Solid Locations + 1 Locked Greyed Meeting Room Placeholder
            registry.locations = new List<PrismWorldLocation>
            {
                // 1. 2F 大办公室 (0010)
                officeLoc,

                // 2. 楼下街角 (facing camera on NW street corner with full 283 building behind idol!)
                BuildExteriorLocation(
                    "street_corner", "楼下街角", "街道外景", "ANC_Gameplay_Street_Spawn",
                    boundsMin: new Vector3(-16.0f, -3.05f, -16.0f),
                    boundsMax: new Vector3(16.0f, 11.5f, 18.0f),
                    camOffset: new Vector3(0.55f, 1.48f, 3.10f),
                    lookHeight: 1.05f,
                    yawOverride: 135f), // Idol stands facing NW camera so full 283 facade rises behind her!

                // 3. 1F 北门禁
                BuildExteriorLocation(
                    "entrance_1f_north", "1F 北门禁", "1F 入口", "ANC_Gameplay_1F_NorthGate",
                    boundsMin: new Vector3(-14.0f, -3.05f, -14.0f),
                    boundsMax: new Vector3(14.0f, 4.5f, 4.0f),
                    camOffset: new Vector3(0.42f, 1.38f, 2.35f),
                    lookHeight: 1.02f,
                    yawOverride: 180f), // Face North (-Z) toward sidewalk camera

                // 4. 1F 西南门廊/正门
                BuildExteriorLocation(
                    "porch_1f_sw", "1F 西南门廊/正门", "1F 外景", "ANC_Gameplay_1F_SWMainDoor",
                    boundsMin: new Vector3(-12.0f, -3.00f, 6.0f),
                    boundsMax: new Vector3(12.0f, 4.5f, 18.5f),
                    camOffset: new Vector3(0.45f, 1.38f, 2.40f),
                    lookHeight: 1.02f,
                    yawOverride: 90f), // Face West (+X) / SW street

                // 5. 2F 西外廊
                BuildExteriorLocation(
                    "corridor_2f_west", "2F 西外廊", "2F 外廊", "ANC_Gameplay_2F_WestCorridor",
                    boundsMin: new Vector3(3.75f, 0.25f, -5.5f),
                    boundsMax: new Vector3(5.35f, 2.75f, 10.5f),
                    camOffset: new Vector3(0.15f, 1.38f, 2.15f),
                    lookHeight: 1.02f,
                    yawOverride: 180f), // Face along corridor toward North camera

                // 6. 3F 西南露台
                BuildExteriorLocation(
                    "terrace_3f_sw", "3F 西南露台", "3F 露台", "ANC_Gameplay_3F_SWTerrace",
                    boundsMin: new Vector3(-2.10f, 3.25f, 10.60f),
                    boundsMax: new Vector3(3.65f, 5.90f, 13.10f),
                    camOffset: new Vector3(0.42f, 1.42f, 2.15f),
                    lookHeight: 1.04f,
                    yawOverride: -75f), // Face East along open 3F terrace deck so SW railing & golden sky frame behind idol!

                // 7. 天台 RF
                BuildExteriorLocation(
                    "rooftop_rf", "天台 RF", "天台外景", "ANC_Gameplay_RF_Rooftop",
                    boundsMin: new Vector3(-10.50f, 6.35f, -3.70f),
                    boundsMax: new Vector3(3.65f, 9.50f, 10.40f),
                    camOffset: new Vector3(0.65f, 1.45f, 2.55f),
                    lookHeight: 1.05f,
                    yawOverride: 145f),

                // 8. Locked greyed placeholder (NEVER unlocked in G4!)
                new PrismWorldLocation
                {
                    id = "meeting_2f",
                    displayName = "2F 会议室",
                    zoneTag = "2F 室内",
                    isAvailable = false,
                    lockedPlaceholder = true,
                    keepActiveWhenUnselected = true,
                    unavailableReason = "待二期 Room Pod 接入",
                    sceneRoot = null,
                    defaultAnchorId = "meeting_2f_placeholder",
                    anchors = new List<PrismPoseAnchor>()
                }
            };
        }

        static GameObject FindChildByName(Transform root, string targetName)
        {
            foreach (var t in root.GetComponentsInChildren<Transform>(true))
                if (t.name.Equals(targetName, StringComparison.OrdinalIgnoreCase))
                    return t.gameObject;
            return null;
        }

        static void CopyDirectoryRecursive(string srcDir, string dstDir)
        {
            if (Directory.Exists(dstDir)) Directory.Delete(dstDir, true);
            Directory.CreateDirectory(dstDir);
            foreach (string file in Directory.GetFiles(srcDir))
            {
                if (file.EndsWith(".meta", StringComparison.OrdinalIgnoreCase)) continue;
                File.Copy(file, Path.Combine(dstDir, Path.GetFileName(file)), true);
            }
            foreach (string sub in Directory.GetDirectories(srcDir))
                CopyDirectoryRecursive(sub, Path.Combine(dstDir, Path.GetFileName(sub)));
        }

        // =========================================================================
        // PLAYMODE WATCHER FOR BATCHMODE VERIFICATION
        // =========================================================================
        static void WatchPlayMode()
        {
            if (!SessionState.GetBool(PendingKey, false) || SessionState.GetInt(ExitKey, -1) >= 0) return;
            bool timedOut = EditorApplication.timeSinceStartup - SessionState.GetFloat(StartedKey, 0f) > 600;
            if (timedOut)
            {
                Debug.LogError("[G4] PlayMode verification timed out.");
                End(2);
            }
            else if (EditorApplication.isPlaying && PrismG4PlayModeVerifier.Finished)
            {
                End(PrismG4PlayModeVerifier.Passed ? 0 : 1);
            }
        }

        static void End(int code)
        {
            SessionState.SetInt(ExitKey, code);
            if (EditorApplication.isPlaying) EditorApplication.ExitPlaymode();
            else Finish(code);
        }

        static void OnPlayModeStateChanged(PlayModeStateChange state)
        {
            if (state == PlayModeStateChange.EnteredPlayMode && SessionState.GetBool(PendingKey, false))
            {
                if (!Object.FindFirstObjectByType<PrismG4PlayModeVerifier>())
                    new GameObject("G4_TransientPlayModeVerifier").AddComponent<PrismG4PlayModeVerifier>();
            }
            else if (state == PlayModeStateChange.EnteredEditMode && SessionState.GetBool(PendingKey, false))
            {
                int code = SessionState.GetInt(ExitKey, 1);
                Finish(code >= 0 ? code : 1);
            }
        }

        static void Finish(int code)
        {
            SessionState.SetBool(PendingKey, false);
            if (Application.isBatchMode) EditorApplication.Exit(code);
        }
    }
}
