using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json;
using UnityEngine;

namespace Prism283.GamePack
{
    public sealed class PrismGamePackPathConfig
    {
        public string cacheDir;
        public string dmmFallbackDir;
        public string catalogDir;
    }

    public sealed class CatalogMeta
    {
        public string schemaVersion;
        public string gameVersion;
        public string defaultCacheDir;
        public string dmmFallbackDir;
        public string generatedAt;
    }

    public sealed class CatalogCharacterEntry
    {
        public int id;
        public string nameZh;
        public string nameKana;
        public string nameRoma;
        public int unitId;
        public string unitName;
        public string colorCode;
        public int motionType = 1;
        public string height;
        public float heightScale = 1f;
        public float shape;
        public float headShape = 1f;
        public string faceSkinBright;
        public string faceSkinDark;
        public string bodySkinBright;
        public string bodySkinDark;
        public int defaultCasualCostumeSetId;
        public int defaultLiveCostumeSetId;
        public string headModule;
        public string iconBundle;

        public CharacterProfile ToProfile() => new CharacterProfile
        {
            id = id,
            heightScale = heightScale,
            shape = shape,
            headShape = headShape,
            faceSkinBright = faceSkinBright,
            faceSkinDark = faceSkinDark,
            bodySkinBright = bodySkinBright,
            bodySkinDark = bodySkinDark
        };
    }

    public sealed class CatalogCostumeTagCategory
    {
        public int Id;
        public string Name;
    }

    public sealed class CatalogCostumeTag
    {
        public int Id;
        public string Name;
        public int CategoryId;
    }

    public sealed class CatalogCostumeEntry
    {
        public int id;
        public int charaId;
        public int costumeType;
        public int resourceId;
        public string dressModule;
        public string prefabCode;
        public bool isWearableLive = true;
        public List<int> tagIds = new List<int>();
        public string iconBundle;
        public List<string> switchIds = new List<string>();
        public string admotDressId;
        public string name;
        public string shortName;
        public int originalCostumeId;
    }

    public sealed class CatalogCostumeSetEntry
    {
        public int id;
        public int costumeId;
        public int hairstyleId;
        public List<int> accessoryIds = new List<int>();
        public int sortId;
        public string name;
        public string shortName;
        public bool isVariantSet;
    }

    public sealed class CatalogHairstyleEntry
    {
        public int id;
        public int charaId;
        public int costumeType;
        public string hairModule;
        public int hairId;
        public int headWearId;
        public List<string> hairAcceModules = new List<string>();
        public string iconBundle;
        public List<string> switchIds = new List<string>();
        public string name;
        public string shortName;
    }

    public sealed class CatalogAccessoryEntry
    {
        public int id;
        public int charaId;
        public int accessoryType; // 1=Glasses, 2=Earrings, 3=Makeup, 4=RightContactLens, 5=LeftContactLens, 6=TeethJewelry
        public int resourceId;
        public string acceModule;
        public string prefabCode;
        public bool isCommon;
        public string iconBundle;
        public bool hasHeadOverrides;
        public List<string> switchIds = new List<string>();
        public string name;
        public string shortName;
    }

    public sealed class CatalogUiData
    {
        public List<CatalogCharacterEntry> characters = new List<CatalogCharacterEntry>();
        public List<CatalogCostumeTagCategory> costumeTagCategories = new List<CatalogCostumeTagCategory>();
        public List<CatalogCostumeTag> costumeTags = new List<CatalogCostumeTag>();
        public List<CatalogCostumeEntry> costumes = new List<CatalogCostumeEntry>();
        public List<CatalogCostumeSetEntry> costumeSets = new List<CatalogCostumeSetEntry>();
        public List<CatalogHairstyleEntry> hairstyles = new List<CatalogHairstyleEntry>();
        public List<CatalogAccessoryEntry> accessories = new List<CatalogAccessoryEntry>();
    }

    public sealed class CatalogMotpEntry
    {
        public string clipName;
        public string bundle;
    }

    public sealed class CatalogAdmotEntry
    {
        public string sitType;
        public string dressId;
        public string tag;
        public string bundle;
    }

    public sealed class CatalogFreeRoamClips
    {
        public Dictionary<string, string> waitByMotionType = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        public Dictionary<string, string> walkByMotionType = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        public Dictionary<string, string> runByMotionType = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        public Dictionary<string, string> turnByMotionType = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        public Dictionary<string, string> sitwaitByMotionType = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        public Dictionary<string, string> genericFallback = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
    }

    public sealed class CatalogMotionsData
    {
        public Dictionary<string, string> poseNames = new Dictionary<string, string>();
        public Dictionary<string, string> faceNames = new Dictionary<string, string>();
        public Dictionary<string, Dictionary<string, string>> officialPhotoPoses = new Dictionary<string, Dictionary<string, string>>();
        public List<CatalogMotpEntry> allMotpClips = new List<CatalogMotpEntry>();
        public Dictionary<string, string> officialMasks = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        public Dictionary<string, CatalogAdmotEntry> admotSitwaitByDressId = new Dictionary<string, CatalogAdmotEntry>(StringComparer.OrdinalIgnoreCase);
        public CatalogFreeRoamClips freeRoamClips = new CatalogFreeRoamClips();
        public Dictionary<string, Dictionary<string, Dictionary<string, float>>> faceBehavioursByChara =
            new Dictionary<string, Dictionary<string, Dictionary<string, float>>>();
    }

    /// <summary>
    /// Pure runtime sharded catalog store for Stage G1/G2+ (zero UnityEditor dependency).
    /// Loads compact startup tables once and lazy-loads module shards via LRU cache on demand.
    /// Supports portable Standalone .exe path resolution via gamepack_config.json.
    /// </summary>
    public sealed class PrismCatalogStore
    {
        public string CatalogRootDir { get; }
        public string CacheDir { get; }
        public string DmmFallbackDir { get; }

        public CatalogMeta Meta { get; }
        public CatalogUiData Ui { get; }
        public CatalogMotionsData Motions { get; }
        public PrismVividCatalog Vivid { get; }
        public PrismSitGazeCatalog SitGazeRules { get; }
        public Dictionary<string, string> BundlesMap { get; }
        public Dictionary<string, MaterialMeta> MaterialsMap { get; }
        public Dictionary<string, string> ModuleShardIndex { get; }

        readonly Dictionary<int, CatalogCharacterEntry> charById = new Dictionary<int, CatalogCharacterEntry>();
        readonly Dictionary<string, Dictionary<string, ModuleMeta>> shardCache = new Dictionary<string, Dictionary<string, ModuleMeta>>(StringComparer.OrdinalIgnoreCase);
        readonly LinkedList<string> shardLru = new LinkedList<string>();
        readonly int maxCachedShards;

        public int LoadedShardCount => shardCache.Count;

        public PrismCatalogStore(string catalogRootDir = null, int maxCachedShards = 12)
        {
            this.maxCachedShards = Mathf.Max(2, maxCachedShards);
            var cfg = TryLoadPathConfig();
            CatalogRootDir = ResolveCatalogDir(catalogRootDir, cfg);

            Meta = LoadJson<CatalogMeta>(Path.Combine(CatalogRootDir, "catalog_meta.json"));
            Ui = LoadJson<CatalogUiData>(Path.Combine(CatalogRootDir, "catalog_ui.json"));
            Motions = LoadJson<CatalogMotionsData>(Path.Combine(CatalogRootDir, "catalog_motions.json"));

            var rawBundles = LoadJson<Dictionary<string, string>>(Path.Combine(CatalogRootDir, "bundles_map.json"));
            BundlesMap = new Dictionary<string, string>(rawBundles, StringComparer.OrdinalIgnoreCase);
            Vivid = LoadVividCatalog();
            SitGazeRules = LoadSitGazeRules();

            var rawMats = LoadJson<Dictionary<string, MaterialMeta>>(Path.Combine(CatalogRootDir, "materials_map.json"));
            MaterialsMap = new Dictionary<string, MaterialMeta>(rawMats, StringComparer.OrdinalIgnoreCase);

            var rawIdx = LoadJson<Dictionary<string, string>>(Path.Combine(CatalogRootDir, "module_shard_index.json"));
            ModuleShardIndex = new Dictionary<string, string>(rawIdx, StringComparer.OrdinalIgnoreCase);

            string exeRoot = Directory.GetParent(Application.dataPath)?.FullName ?? "";
            ExeAssetCacheDir = !string.IsNullOrEmpty(exeRoot) ? Path.Combine(exeRoot, "AssetCache") : "";
            CacheDir = ResolveCacheDir(cfg?.cacheDir, Meta?.defaultCacheDir);
            DmmFallbackDir = ResolveFallbackDir(cfg?.dmmFallbackDir, Meta?.dmmFallbackDir);

            foreach (var c in Ui.characters)
                charById[c.id] = c;
        }

        public CatalogCharacterEntry GetCharacter(int charaId) =>
            charById.TryGetValue(charaId, out var c) ? c : null;

        public MaterialMeta GetMaterial(string logicalPath) =>
            !string.IsNullOrEmpty(logicalPath) && MaterialsMap.TryGetValue(logicalPath, out var mm) ? mm : null;

        public ModuleMeta GetModule(string moduleName)
        {
            if (string.IsNullOrEmpty(moduleName)) return null;
            if (!ModuleShardIndex.TryGetValue(moduleName, out string shardRel)) return null;

            if (!shardCache.TryGetValue(shardRel, out var shard))
            {
                string shardPath = Path.Combine(CatalogRootDir, shardRel.Replace('/', Path.DirectorySeparatorChar));
                var raw = LoadJson<Dictionary<string, ModuleMeta>>(shardPath);
                shard = new Dictionary<string, ModuleMeta>(raw, StringComparer.OrdinalIgnoreCase);
                shardCache[shardRel] = shard;
                shardLru.AddFirst(shardRel);

                while (shardLru.Count > maxCachedShards)
                {
                    string oldest = shardLru.Last.Value;
                    shardLru.RemoveLast();
                    shardCache.Remove(oldest);
                }
            }
            else
            {
                shardLru.Remove(shardRel);
                shardLru.AddFirst(shardRel);
            }

            return shard.TryGetValue(moduleName, out var mod) ? mod : null;
        }

        public string ExeAssetCacheDir { get; }

        public PrismBundleVault CreateVault()
        {
            // Distributable lookup priority:
            // 1) .exe sibling AssetCache/ (zero-copy locally if empty; unpack-and-play for friends)
            // 2) Configured/local SCSPDownloader .scsp-cache fallback
            // 3) DMM fallback directory
            var dirs = new List<string>();
            if (!string.IsNullOrEmpty(ExeAssetCacheDir)) dirs.Add(ExeAssetCacheDir);
            if (!string.IsNullOrEmpty(CacheDir)) dirs.Add(CacheDir);
            if (!string.IsNullOrEmpty(DmmFallbackDir)) dirs.Add(DmmFallbackDir);
            return new PrismBundleVault(dirs, BundlesMap);
        }

        PrismVividCatalog LoadVividCatalog()
        {
            string path = Path.Combine(CatalogRootDir, "catalog_vivid_motions.json");
            if (!File.Exists(path)) return new PrismVividCatalog();
            try
            {
                var vivid = LoadJson<PrismVividCatalog>(path) ?? new PrismVividCatalog();
                vivid.families = (vivid.families ?? Array.Empty<PrismVividFamily>())
                    .Where(f => f != null && !string.IsNullOrWhiteSpace(f.id)).ToArray();
                foreach (var family in vivid.families)
                {
                    family.tags ??= Array.Empty<string>();
                    family.variants = (family.variants ?? Array.Empty<PrismVividVariant>())
                        .Where(v => v != null && v.IsPlayable && v.Bundles().All(BundlesMap.ContainsKey)).ToArray();
                }
                vivid.presets = (vivid.presets ?? Array.Empty<PrismVividPreset>())
                    .Where(p => p != null && !string.IsNullOrWhiteSpace(p.id)).ToArray();
                return vivid;
            }
            catch (Newtonsoft.Json.JsonException ex)
            {
                Debug.LogWarning("Vivid motion catalog disabled: " + ex.Message);
                return new PrismVividCatalog();
            }
        }

        PrismSitGazeCatalog LoadSitGazeRules()
        {
            string path = Path.Combine(CatalogRootDir, "g35_sit_gaze_rules.json");
            if (!File.Exists(path)) return new PrismSitGazeCatalog();
            try
            {
                var loaded = LoadJson<PrismSitGazeCatalog>(path) ?? new PrismSitGazeCatalog();
                loaded.rules = loaded.rules != null
                    ? new Dictionary<string, PrismSitGazeRuleEntry>(loaded.rules, StringComparer.OrdinalIgnoreCase)
                    : new Dictionary<string, PrismSitGazeRuleEntry>(StringComparer.OrdinalIgnoreCase);
                return loaded;
            }
            catch (Newtonsoft.Json.JsonException ex)
            {
                Debug.LogWarning("Sit gaze rules disabled: " + ex.Message);
                return new PrismSitGazeCatalog();
            }
        }

        static T LoadJson<T>(string path)
        {
            if (!File.Exists(path))
                throw new FileNotFoundException("CatalogV1 file missing: " + path);
            return JsonConvert.DeserializeObject<T>(File.ReadAllText(path));
        }

        static PrismGamePackPathConfig TryLoadPathConfig()
        {
            string[] candidates =
            {
                Path.Combine(Directory.GetParent(Application.dataPath)?.FullName ?? "", "gamepack_config.json"),
                Path.Combine(Application.streamingAssetsPath, "gamepack_config.json"),
                Path.Combine(Application.dataPath, "_PRISM", "GamePack", "StreamingData", "gamepack_config.json"),
            };
            foreach (var p in candidates)
            {
                if (!string.IsNullOrEmpty(p) && File.Exists(p))
                {
                    try { return JsonConvert.DeserializeObject<PrismGamePackPathConfig>(File.ReadAllText(p)); }
                    catch { /* ignore malformed user config */ }
                }
            }
            return null;
        }

        static string ResolveCatalogDir(string explicitDir, PrismGamePackPathConfig cfg)
        {
            string exeRoot = Directory.GetParent(Application.dataPath)?.FullName ?? "";
            string envCatalog = Environment.GetEnvironmentVariable("PRISM_CATALOG_DIR");
            string[] candidates =
            {
                explicitDir,
                cfg?.catalogDir,
                envCatalog,
                Path.Combine(Application.streamingAssetsPath, "CatalogV1"),
                Path.Combine(exeRoot, "CatalogV1"),
                Path.Combine(Application.dataPath, "_PRISM", "GamePack", "StreamingData", "CatalogV1"),
            };
            foreach (var c in candidates)
            {
                if (!string.IsNullOrEmpty(c) && File.Exists(Path.Combine(c, "catalog_meta.json")))
                    return c;
            }
            throw new DirectoryNotFoundException("Could not locate CatalogV1 directory. Place CatalogV1 in StreamingAssets or configure gamepack_config.json / PRISM_CATALOG_DIR.");
        }

        static string ResolveCacheDir(string cfgDir, string defaultDir)
        {
            string exeRoot = Directory.GetParent(Application.dataPath)?.FullName ?? "";
            string envCache = Environment.GetEnvironmentVariable("SCSP_CACHE_DIR");
            string[] candidates =
            {
                cfgDir,
                envCache,
                Path.Combine(exeRoot, "AssetCache"),
                Path.Combine(exeRoot, "Data", ".scsp-cache"),
                Path.Combine(exeRoot, ".scsp-cache"),
                defaultDir,
            };
            foreach (var c in candidates)
            {
                if (!string.IsNullOrEmpty(c) && Directory.Exists(c)) return c;
            }
            return defaultDir ?? "";
        }

        static string ResolveFallbackDir(string cfgDir, string defaultDir)
        {
            string envDmm = Environment.GetEnvironmentVariable("SCSP_DMM_DIR");
            string[] candidates = { cfgDir, envDmm, defaultDir };
            foreach (var c in candidates)
            {
                if (!string.IsNullOrEmpty(c) && Directory.Exists(c)) return c;
            }
            return "";
        }
    }
}
