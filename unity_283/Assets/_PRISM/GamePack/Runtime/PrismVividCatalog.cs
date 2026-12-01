using System;
using System.Collections.Generic;
using System.Linq;
using Newtonsoft.Json;

namespace Prism283.GamePack
{
    public sealed class PrismVividCatalog
    {
        public string schemaVersion;
        public string source;
        public PrismVividFamily[] families = Array.Empty<PrismVividFamily>();
        public PrismVividPreset[] presets = Array.Empty<PrismVividPreset>();

        Dictionary<string, PrismVividFamily> familyById;

        public PrismVividFamily Find(string id)
        {
            if (string.IsNullOrEmpty(id)) return null;
            if (familyById == null)
            {
                familyById = new Dictionary<string, PrismVividFamily>(StringComparer.OrdinalIgnoreCase);
                foreach (var f in families)
                {
                    if (f != null && !string.IsNullOrEmpty(f.id) && !familyById.ContainsKey(f.id))
                        familyById[f.id] = f;
                }
            }
            return familyById.TryGetValue(id, out var found) ? found : null;
        }

        public PrismVividPreset FindPreset(string id) =>
            string.IsNullOrEmpty(id)
                ? null
                : presets.FirstOrDefault(p => p != null && string.Equals(p.id, id, StringComparison.OrdinalIgnoreCase));

        /// <summary>
        /// Returns curated scenario presets (the 8 newly validated presets: 5 stand + 3 sit) first,
        /// optionally filtered to those valid for the requested posture.
        /// </summary>
        public PrismVividPreset[] GetCuratedPresets(bool? seatedFilter = null)
        {
            var curated = presets.Where(p => p != null && p.IsCuratedScenario).ToArray();
            var pool = curated.Length > 0 ? curated : presets.Where(p => p != null).ToArray();
            if (!seatedFilter.HasValue)
            {
                // Order standing presets first (5), then seated presets (3)
                return pool.OrderBy(p => p.IsSeatedPosture ? 1 : 0).ToArray();
            }
            return pool.Where(p => p.IsSeatedPosture == seatedFilter.Value).ToArray();
        }

        public PrismVividPreset GetDefaultPreset(bool seated)
        {
            string preferredId = seated ? "sofa_chat" : "office_daily";
            var preferred = FindPreset(preferredId);
            if (preferred != null && preferred.IsSeatedPosture == seated) return preferred;
            return GetCuratedPresets(seated).FirstOrDefault()
                ?? presets.FirstOrDefault(p => p != null && p.IsSeatedPosture == seated)
                ?? presets.FirstOrDefault();
        }
    }

    public sealed class PrismVividFamily
    {
        public string id, displayName, category, posture, mood, physicsFamilyId;
        public string[] tags = Array.Empty<string>();
        public Dictionary<string, string> physicsFamilyIds;
        public bool allowSeatedOverlay, slowBlend;
        public string mask = "upperbody";
        public float holdSeconds = 1.2f;
        public PrismVividVariant[] variants = Array.Empty<PrismVividVariant>();

        [JsonIgnore]
        public string EffectivePosture =>
            !string.IsNullOrWhiteSpace(posture) ? posture : "stand";

        [JsonIgnore]
        public bool IsSeatedPosture =>
            string.Equals(EffectivePosture, "sit", StringComparison.OrdinalIgnoreCase) ||
            string.Equals(EffectivePosture, "ground_sit", StringComparison.OrdinalIgnoreCase);

        public PrismVividVariant ForType(int type) =>
            variants.FirstOrDefault(v => v.motionType == type) ?? variants.FirstOrDefault(v => v.motionType == 0);

        public bool MatchesQuery(string query)
        {
            if (string.IsNullOrWhiteSpace(query)) return true;
            string q = query.Trim();
            if (!string.IsNullOrEmpty(displayName) && displayName.IndexOf(q, StringComparison.OrdinalIgnoreCase) >= 0) return true;
            if (!string.IsNullOrEmpty(id) && id.IndexOf(q, StringComparison.OrdinalIgnoreCase) >= 0) return true;
            if (!string.IsNullOrEmpty(mood) && mood.IndexOf(q, StringComparison.OrdinalIgnoreCase) >= 0) return true;
            if (tags != null)
            {
                for (int i = 0; i < tags.Length; i++)
                {
                    if (!string.IsNullOrEmpty(tags[i]) && tags[i].IndexOf(q, StringComparison.OrdinalIgnoreCase) >= 0)
                        return true;
                }
            }
            return false;
        }
    }

    public sealed class PrismVividVariant
    {
        public int motionType;
        public string playMode, lp, oneshot;
        [JsonProperty("in")] public string entry;
        [JsonProperty("out")] public string exit;

        internal IEnumerable<string> Bundles()
        {
            foreach (string bundle in new[] { entry, lp, exit, oneshot })
                if (!string.IsNullOrEmpty(bundle)) yield return bundle;
        }

        internal bool IsPlayable => playMode switch
        {
            "in_lp_out" => Present(entry) && Present(lp) && Present(exit),
            "in_lp_blendout" => Present(entry) && Present(lp),
            "oneshot_blendout" => Present(oneshot),
            "pure_loop" => Present(lp),
            _ => false
        };

        static bool Present(string value) => !string.IsNullOrEmpty(value);
    }

    public sealed class PrismVividPreset
    {
        public string id, displayName, posture, baseIdleLoop;
        public float minCooldown = 10f, maxCooldown = 20f;
        public PrismVividAction[] actions = Array.Empty<PrismVividAction>();

        [JsonIgnore]
        public bool IsSeatedPosture =>
            string.Equals(posture, "sit", StringComparison.OrdinalIgnoreCase);

        [JsonIgnore]
        public bool IsCuratedScenario =>
            !string.IsNullOrWhiteSpace(baseIdleLoop) &&
            !string.Equals(id, "seated", StringComparison.OrdinalIgnoreCase);
    }

    public sealed class PrismVividAction
    {
        public string family;
        public float weight = 1f;
        public string layer;

        [JsonIgnore]
        public bool IsUpperBodyLayer =>
            string.Equals(layer, "upperBody", StringComparison.OrdinalIgnoreCase);

        [JsonIgnore]
        public bool IsFullBodyLayer =>
            string.IsNullOrWhiteSpace(layer) ||
            string.Equals(layer, "fullBody", StringComparison.OrdinalIgnoreCase);
    }

    public sealed class PrismSitGazeCatalog
    {
        public string schemaVersion;
        public Dictionary<string, PrismSitGazeRuleEntry> rules =
            new Dictionary<string, PrismSitGazeRuleEntry>(StringComparer.OrdinalIgnoreCase);

        public string ResolveInitialTarget(string clipStemOrBundle)
        {
            if (string.IsNullOrWhiteSpace(clipStemOrBundle) || rules == null || rules.Count == 0)
                return null;
            string key = System.IO.Path.GetFileNameWithoutExtension(clipStemOrBundle);
            if (!rules.TryGetValue(key, out var entry) || entry?.rules?.events == null)
                return null;
            foreach (var ev in entry.rules.events)
            {
                if (ev != null && string.Equals(ev.eventName, "ChangeTarget", StringComparison.OrdinalIgnoreCase) &&
                    !string.IsNullOrWhiteSpace(ev.arg1))
                    return ev.arg1;
            }
            return null;
        }
    }

    public sealed class PrismSitGazeRuleEntry
    {
        public string bundle;
        public string hash;
        public PrismSitGazeRuleData rules;
    }

    public sealed class PrismSitGazeRuleData
    {
        public int defaultCharacterID;
        public PrismSitGazeEvent[] events = Array.Empty<PrismSitGazeEvent>();
    }

    public sealed class PrismSitGazeEvent
    {
        public string eventName;
        public int startFrame;
        public string arg1;
        public string arg2;
    }
}
