using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json;
using UnityEngine;
using static Prism283.PrismCharacterGlobalManager;

namespace Prism283.GamePack
{
    [Serializable]
    public sealed class PrismCameraPreset
    {
        public float[] position;
        public float yaw;
        public float pitch;
        public float roll;
        public float fov = 42f;
        public bool photoMode;
        public bool dofAutoFocus = true;
        public float dofFocusDistance = 1.5f;
        public float dofAperture = 5.6f;
    }

    [Serializable]
    public sealed class PrismPlacementPreset
    {
        public string locationId;
        public string anchorId;
        public float offsetX;
        public float offsetZ;
        public float offsetYaw;
    }

    [Serializable]
    public sealed class PrismPersonalPreset
    {
        public int version = 1;
        public PrismWardrobeState wardrobe;
        public PrismPoseAndFaceState pose;
        public LightingPreset lighting = LightingPreset.Day;
        public QualityTier quality = QualityTier.High4K;
        public bool depthOfField;
        [JsonProperty(NullValueHandling = NullValueHandling.Ignore)]
        public PrismCameraPreset camera;
        [JsonProperty(NullValueHandling = NullValueHandling.Ignore)]
        public PrismPlacementPreset placement;
    }

    public sealed class PrismPresetManager
    {
        readonly PrismWardrobeController wardrobe;
        readonly PrismCharacterGlobalManager globals;
        readonly Camera camera;

        public Func<PrismCameraPreset> CaptureCamera { get; set; }
        public Action<PrismCameraPreset> ApplyCamera { get; set; }
        public Func<PrismPlacementPreset> CapturePlacement { get; set; }
        public Action<PrismPlacementPreset> ApplyPlacement { get; set; }

        public string DirectoryPath { get; }
        public LightingPreset Lighting { get; private set; }
        public QualityTier Quality => globals.qualityTier;
        public bool DepthOfField => globals.enablePhotoDof;
        public event Action<LightingPreset> OnLightingChanged;

        public PrismPresetManager(PrismWardrobeController wardrobe, PrismCharacterGlobalManager globals,
            Camera camera, string presetDirectory = null)
        {
            this.wardrobe = wardrobe ?? throw new ArgumentNullException(nameof(wardrobe));
            this.globals = globals ? globals : throw new ArgumentNullException(nameof(globals));
            this.camera = camera;
            Lighting = globals.preset;
            DirectoryPath = Path.GetFullPath(presetDirectory ?? Path.Combine(Application.persistentDataPath, "Presets"));
        }

        public void SetLighting(LightingPreset preset)
        {
            if (!Enum.IsDefined(typeof(LightingPreset), preset)) throw new ArgumentOutOfRangeException(nameof(preset));
            bool depthOfField = globals.enablePhotoDof;
            globals.SetPreset(preset);
            if (globals.enablePhotoDof != depthOfField) SetDepthOfField(depthOfField);
            Lighting = preset;
            OnLightingChanged?.Invoke(preset);
        }

        public void SetQuality(QualityTier tier)
        {
            if (!Enum.IsDefined(typeof(QualityTier), tier)) throw new ArgumentOutOfRangeException(nameof(tier));
            globals.ApplyQualityTier(tier, camera);
        }

        public void SetDepthOfField(bool enabled)
        {
            globals.enablePhotoDof = enabled;
            globals.ApplyQualityTier(globals.qualityTier, camera);
        }

        public PrismPersonalPreset Snapshot()
        {
            var actor = wardrobe.Actor ?? throw new InvalidOperationException("Select a character first.");
            return new PrismPersonalPreset
            {
                wardrobe = actor.Wardrobe,
                pose = actor.PoseAndFace.State,
                lighting = Lighting,
                quality = Quality,
                depthOfField = DepthOfField,
                camera = CaptureCamera?.Invoke(),
                placement = CapturePlacement?.Invoke()
            };
        }

        public void Save(string name)
        {
            string path = PresetPath(name);
            string json = JsonConvert.SerializeObject(Snapshot(), Formatting.Indented);
            Directory.CreateDirectory(DirectoryPath);
            string pending = path + "." + Guid.NewGuid().ToString("N") + ".tmp";
            try
            {
                File.WriteAllText(pending, json);
                if (File.Exists(path)) File.Replace(pending, path, null);
                else File.Move(pending, path);
            }
            finally { if (File.Exists(pending)) File.Delete(pending); }
        }

        public PrismPersonalPreset Read(string name)
        {
            var preset = JsonConvert.DeserializeObject<PrismPersonalPreset>(File.ReadAllText(PresetPath(name)));
            if (preset == null || preset.version != 1 || preset.wardrobe == null || preset.pose == null ||
                !Enum.IsDefined(typeof(LightingPreset), preset.lighting) || !Enum.IsDefined(typeof(QualityTier), preset.quality))
                throw new InvalidDataException("Invalid personal preset.");
            return preset;
        }

        public void Load(string name)
        {
            var preset = Read(name);
            wardrobe.Apply(preset.wardrobe, preset.pose);
            if (preset.placement != null) ApplyPlacement?.Invoke(preset.placement);
            if (preset.camera != null) ApplyCamera?.Invoke(preset.camera);
            wardrobe.Actor.PoseAndFace.Camera = camera;
            wardrobe.Actor.PoseAndFace.RequestClothWarmup(1, 48);
            SetLighting(preset.lighting);
            globals.enablePhotoDof = preset.depthOfField;
            SetQuality(preset.quality);
        }

        public IReadOnlyList<string> List() => Directory.Exists(DirectoryPath)
            ? Directory.EnumerateFiles(DirectoryPath, "*.json").Select(Path.GetFileNameWithoutExtension)
                .OrderBy(n => n, StringComparer.OrdinalIgnoreCase).ToArray()
            : Array.Empty<string>();

        public void Delete(string name) => File.Delete(PresetPath(name));

        string PresetPath(string name)
        {
            if (string.IsNullOrWhiteSpace(name) || name.Length > 100 || name != name.Trim() || name.EndsWith(".") ||
                name.IndexOfAny(Path.GetInvalidFileNameChars()) >= 0 || name.Contains("/") || name.Contains("\\"))
                throw new ArgumentException("Invalid preset filename.", nameof(name));
            return Path.Combine(DirectoryPath, name + ".json");
        }
    }
}
