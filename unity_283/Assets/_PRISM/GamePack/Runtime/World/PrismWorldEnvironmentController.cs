using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using static Prism283.PrismCharacterGlobalManager;

namespace Prism283.GamePack
{
    [Serializable]
    public sealed class PrismDualCircuitMaterialEntry
    {
        public string materialName;
        public Material material;
        public Color emitColor = Color.white;
        public float dayStrength;
        public float duskStrength;
        public float nightOnStrength;
        public float nightOffStrength;
        public bool scaleBaseColorAtNight;
    }

    /// <summary>
    /// Stage G4 runtime environment controller for 283 World:
    /// - Drives Day (00018) / Dusk (00351) / Night Lights On (00319) / Night Lights Off (00320)
    /// - Synchronizes LightGroup_Office_2F and LightGroup_Street_AlwaysOn dual-circuit materials &amp; lights
    /// - Applies the 3 official .cube 3D LUTs via URP Global Volume (priority 50, non-conflicting with DOF)
    /// - Keeps 0010 legacy fake sky / fake outdoor tree cards permanently hidden
    /// - Toggles Step8_Street_OverheadWires cleanly on demand
    /// Zero UnityEditor dependencies, zero OnGUI.
    /// </summary>
    public sealed class PrismWorldEnvironmentController : MonoBehaviour
    {
        public GameObject ext283ShellRoot;
        public GameObject ext283PropsRoot;
        public GameObject overheadWiresObject;
        public GameObject officeRoot;
        public List<GameObject> hiddenOfficeBackdropObjects = new List<GameObject>();

        [Header("URP 3D LUT Global Volume")]
        public Volume lutGlobalVolume;
        public Texture dayLutTexture;
        public Texture duskLutTexture;
        public Texture nightLutTexture;
        [Range(0f, 1f)] public float lutContribution = 0.72f;

        [Header("Dual-Circuit Materials & Lights")]
        public List<PrismDualCircuitMaterialEntry> office2FMaterials = new List<PrismDualCircuitMaterialEntry>();
        public List<PrismDualCircuitMaterialEntry> streetAlwaysOnMaterials = new List<PrismDualCircuitMaterialEntry>();
        public List<Light> office2FSpillLights = new List<Light>();
        public List<Light> streetAlwaysOnLights = new List<Light>();
        public ReflectionProbe exteriorReflectionProbe;

        public bool OverheadWiresVisible { get; private set; } = true;
        public LightingPreset ActivePreset { get; private set; } = LightingPreset.Day;
        public Texture ActiveLutTexture { get; private set; }

        // Interactive v0.1.5 lighting controls
        public float SunYawOffsetDeg { get; private set; }
        public float SunPitchDeg { get; private set; } = 43f;
        public float SunIntensityScale { get; private set; } = 1f;
        public float ShadowStrengthOverride { get; private set; } = 0.56f;
        public float FaceFillIntensity { get; private set; }
        public float CharacterBrightnessScale { get; private set; } = 1f;
        public Color LastAppliedCharacterLight { get; private set; } = Color.white;
        public bool ActorIsIndoor { get; private set; } = true;
        public Transform FillLightTargetActor { get; set; }
        public Camera FillLightReferenceCamera { get; set; }
        public PrismCharacterGlobalManager CharacterGlobals { get; set; }

        // Character SelfShadows & Matte Cloth Anti-Blowout controls
        public bool CharacterSelfShadowsEnabled { get; private set; } = true;
        public bool CharacterShadowFollowSun { get; private set; } = false;
        public float CharacterShadowYawDeg { get; private set; } = -24f;
        public float CharacterShadowPitchDeg { get; private set; } = 32f;
        public float CharacterShadowSharpness { get; private set; } = 0.55f;
        public bool MatteClothProtectEnabled { get; private set; } = true;

        struct MatBackup
        {
            public bool hadEmissionKeyword;
            public Color emissionColor;
            public Color baseColor;
        }

        readonly Dictionary<Material, MatBackup> matBackups = new Dictionary<Material, MatBackup>();
        readonly List<float> office2FBaseIntensities = new List<float>();
        readonly List<float> streetBaseIntensities = new List<float>();
        VolumeProfile runtimeProfile;
        ColorLookup colorLookup;
        Bloom envBloom;
        Light activeSun;
        Light faceFillLight;
        float presetBaseSunYawDeg = -136f;
        float presetBaseSunPitchDeg = 43f;
        float presetBaseSunIntensity = 0.96f;
        float presetBaseShadowStrength = 0.56f;
        float presetBaseFaceFill = 0f;
        bool hasUserSunOverride;
        bool initialized;

        void Awake()
        {
            InitializeIfNeeded();
            EnforceHideOfficeFakeBackdrops();
            if (overheadWiresObject)
                OverheadWiresVisible = overheadWiresObject.activeSelf;
        }

        void LateUpdate()
        {
            UpdateFaceFillLightTransform();
            SyncCharacterLocationLighting();
        }

        void InitializeIfNeeded()
        {
            if (initialized) return;
            initialized = true;

            BackupList(office2FMaterials);
            BackupList(streetAlwaysOnMaterials);

            office2FBaseIntensities.Clear();
            foreach (var l in office2FSpillLights)
                office2FBaseIntensities.Add(l ? l.intensity : 0f);

            streetBaseIntensities.Clear();
            foreach (var l in streetAlwaysOnLights)
                streetBaseIntensities.Add(l ? l.intensity : 0f);

            ConfigureShadowReceivers();
            EnsureFaceFillLight();
            EnsureLutVolume();
        }

        void ConfigureShadowReceivers()
        {
            // Keep pre-lit 0010 office interior clean from exterior roof shadow darkening,
            // while enabling crisp real-time tree/eave soft shadows on the 283 exterior shell & props.
            if (officeRoot)
            {
                foreach (var mr in officeRoot.GetComponentsInChildren<MeshRenderer>(true))
                    if (mr) mr.receiveShadows = false;
            }
            if (ext283ShellRoot)
            {
                foreach (var mr in ext283ShellRoot.GetComponentsInChildren<MeshRenderer>(true))
                {
                    if (!mr) continue;
                    string n = mr.name ?? "";
                    bool isTransparentGlass = n.IndexOf("Glass", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                              n.IndexOf("Window", StringComparison.OrdinalIgnoreCase) >= 0;
                    mr.receiveShadows = !isTransparentGlass;
                }
            }
            if (ext283PropsRoot)
            {
                foreach (var mr in ext283PropsRoot.GetComponentsInChildren<MeshRenderer>(true))
                {
                    if (!mr) continue;
                    mr.shadowCastingMode = ShadowCastingMode.On;
                    mr.receiveShadows = true;
                }
            }
        }

        void EnsureFaceFillLight()
        {
            if (faceFillLight) return;
            var go = new GameObject("Ext283_PortraitFaceFillLight");
            go.transform.SetParent(transform, false);
            faceFillLight = go.AddComponent<Light>();
            // Tight SpotLight aimed only at the idol's face/upper body when user manually enables FaceFill
            // (NEVER an omnidirectional 6.5m PointLight that sweeps across corridor walls!).
            faceFillLight.type = LightType.Spot;
            faceFillLight.spotAngle = 40f;
            faceFillLight.innerSpotAngle = 20f;
            faceFillLight.color = new Color(1.00f, 0.97f, 0.93f);
            faceFillLight.range = 2.6f;
            faceFillLight.intensity = 0f;
            faceFillLight.shadows = LightShadows.None;
            faceFillLight.enabled = false;
        }

        void UpdateFaceFillLightTransform()
        {
            if (!faceFillLight || !faceFillLight.enabled) return;
            Vector3 targetPos = FillLightTargetActor
                ? FillLightTargetActor.position + Vector3.up * 1.32f
                : Vector3.up * 1.32f;
            Vector3 towardCam = FillLightReferenceCamera
                ? (FillLightReferenceCamera.transform.position - targetPos)
                : Vector3.forward;
            towardCam.y = Mathf.Clamp(towardCam.y, -0.25f, 0.60f);
            if (towardCam.sqrMagnitude < 0.001f) towardCam = Vector3.forward;
            Vector3 pos = targetPos + towardCam.normalized * 1.35f + Vector3.up * 0.18f;
            faceFillLight.transform.position = pos;
            faceFillLight.transform.LookAt(targetPos);
        }

        public void SetActorIndoorState(bool isIndoor, bool syncNow = true)
        {
            ActorIsIndoor = isIndoor;
            if (syncNow) SyncCharacterLocationLighting();
        }

        public void SyncCharacterLocationLighting()
        {
            // Calibrated character lighting per time-of-day and indoor/outdoor state:
            // - Day & Evening keep exact official parity.
            // - NightLightsOn (00319): bright indoor fluorescent in 2F office, cool moonlit night outdoors
            //   + real-time proximity warm spill from nearby active 2F windows / street lamps!
            // - NightDark (00320): darkened cool night tone harmonizing with unlit dark room (0.30/0.35/0.49)
            //   while keeping facial features crisp & legible, and slightly brighter outdoors under moonlight/streetlamps.
            Color baseLight;
            switch (ActivePreset)
            {
                case LightingPreset.Evening:
                    baseLight = new Color(1.00f, 0.825f, 0.655f, 1f);
                    break;
                case LightingPreset.NightLightsOn:
                    baseLight = ActorIsIndoor
                        ? new Color(0.955f, 0.960f, 0.990f, 1f)
                        : new Color(0.500f, 0.545f, 0.690f, 1f);
                    break;
                case LightingPreset.NightDark:
                    baseLight = ActorIsIndoor
                        ? new Color(0.430f, 0.475f, 0.615f, 1f)
                        : new Color(0.470f, 0.515f, 0.665f, 1f);
                    break;
                case LightingPreset.StageLive:
                    baseLight = new Color(0.720f, 0.710f, 0.780f, 1f);
                    break;
                default: // Day
                    baseLight = Color.white;
                    break;
            }

            // Real-time local light spill on outdoor character (e.g. standing outside a lit 2F window
            // in NightLightsOn, or directly under a street/porch lamp) so the idol's face & outfit
            // naturally catch nearby warm light instead of staying frozen in flat night blue.
            Color localSpill = Color.black;
            bool allowOutdoorSpill = !ActorIsIndoor &&
                (ActivePreset == LightingPreset.NightLightsOn || ActivePreset == LightingPreset.NightDark);
            if (allowOutdoorSpill && FillLightTargetActor)
            {
                Vector3 samplePos = FillLightTargetActor.position + Vector3.up * 1.30f;
                localSpill += SampleLightGroupSpill(office2FSpillLights, samplePos, maxRadius: 5.8f, gain: 0.32f, warmBias: true);
                localSpill += SampleLightGroupSpill(streetAlwaysOnLights, samplePos, maxRadius: 5.5f, gain: 0.14f, warmBias: false);
                localSpill.r = Mathf.Min(localSpill.r, 0.28f);
                localSpill.g = Mathf.Min(localSpill.g, 0.23f);
                localSpill.b = Mathf.Min(localSpill.b, 0.14f);
            }

            // Manual FaceFill slider also softly lifts & warms character light (since PRISM toon shader
            // masks Unity AdditionalLights by rim shadow when Rim is OFF).
            Color manualFill = Color.black;
            if (FaceFillIntensity > 0.01f)
            {
                Color fillTint = ActivePreset == LightingPreset.Evening
                    ? new Color(1.00f, 0.88f, 0.72f)
                    : new Color(1.00f, 0.96f, 0.90f);
                float lift = Mathf.Clamp(FaceFillIntensity * 0.24f, 0f, 0.36f);
                manualFill = fillTint * lift;
            }

            float scale = Mathf.Clamp(CharacterBrightnessScale, 0.40f, 1.60f);
            Color combined = new Color(
                (baseLight.r + localSpill.r + manualFill.r) * scale,
                (baseLight.g + localSpill.g + manualFill.g) * scale,
                (baseLight.b + localSpill.b + manualFill.b) * scale,
                1f);
            Color finalLight = new Color(
                Mathf.Clamp(combined.r, 0.12f, 1.38f),
                Mathf.Clamp(combined.g, 0.12f, 1.38f),
                Mathf.Clamp(combined.b, 0.12f, 1.38f),
                1f);
            LastAppliedCharacterLight = finalLight;
            Shader.SetGlobalVector("_SaturateLightColorAmbientSky", finalLight);
        }

        static Color SampleLightGroupSpill(List<Light> lights, Vector3 samplePos, float maxRadius, float gain, bool warmBias)
        {
            if (lights == null || lights.Count == 0) return Color.black;
            Color accum = Color.black;
            for (int i = 0; i < lights.Count; i++)
            {
                var l = lights[i];
                if (!l || !l.enabled || !l.gameObject.activeInHierarchy || l.intensity <= 0.01f) continue;
                Vector3 lPos = l.transform.position;
                float dist = Vector3.Distance(lPos, samplePos);
                float effRange = Mathf.Min(l.range, maxRadius);
                if (dist >= effRange || effRange <= 0.1f) continue;

                // Occlusion guard so lights behind solid building walls/floors never bleed through
                if (dist > 0.45f)
                {
                    Vector3 rayStart = Vector3.MoveTowards(lPos, samplePos, 0.28f);
                    if (Physics.Linecast(rayStart, samplePos, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore))
                        continue;
                }

                float t = 1f - dist / effRange;
                float att = t * t;
                Color col = l.color;
                if (warmBias)
                    col = new Color(Mathf.Min(1f, col.r * 1.06f), col.g * 0.96f, col.b * 0.78f, 1f);
                accum += col * (l.intensity * att * gain);
            }
            return accum;
        }

        public void SetSunTuning(float yawOffsetDeg, float pitchDeg, float intensityScale, float shadowStrength, float faceFill, float characterBrightness = 1f)
        {
            InitializeIfNeeded();
            hasUserSunOverride = true;
            SunYawOffsetDeg = Mathf.Clamp(yawOffsetDeg, -180f, 180f);
            SunPitchDeg = Mathf.Clamp(pitchDeg, 8f, 80f);
            SunIntensityScale = Mathf.Clamp(intensityScale, 0.2f, 2.0f);
            ShadowStrengthOverride = Mathf.Clamp01(shadowStrength);
            FaceFillIntensity = Mathf.Clamp(faceFill, 0f, 1.5f);
            CharacterBrightnessScale = Mathf.Clamp(characterBrightness, 0.40f, 1.60f);
            ApplySunParameters();
            SyncCharacterLocationLighting();
        }

        public void ResetLightingOverrides()
        {
            hasUserSunOverride = false;
            SunYawOffsetDeg = 0f;
            SunPitchDeg = presetBaseSunPitchDeg;
            SunIntensityScale = 1f;
            ShadowStrengthOverride = presetBaseShadowStrength;
            FaceFillIntensity = presetBaseFaceFill;
            CharacterBrightnessScale = 1f;
            CharacterSelfShadowsEnabled = true;
            CharacterShadowFollowSun = false;
            CharacterShadowYawDeg = -24f;
            CharacterShadowPitchDeg = 32f;
            CharacterShadowSharpness = 0.55f;
            MatteClothProtectEnabled = true;
            ApplySunParameters();
            ApplyCharacterShadowSettings();
            SyncCharacterLocationLighting();
        }

        public void SetCharacterShadowTuning(
            bool selfShadows,
            bool followSun,
            float yawDeg,
            float pitchDeg,
            float sharpness,
            bool matteClothProtect)
        {
            InitializeIfNeeded();
            CharacterSelfShadowsEnabled = selfShadows;
            CharacterShadowFollowSun = followSun;
            CharacterShadowYawDeg = Mathf.Clamp(yawDeg, -90f, 90f);
            CharacterShadowPitchDeg = Mathf.Clamp(pitchDeg, 8f, 75f);
            CharacterShadowSharpness = Mathf.Clamp01(sharpness);
            MatteClothProtectEnabled = matteClothProtect;
            ApplyCharacterShadowSettings();
        }

        public void ApplyCharacterShadowSettings(PrismCharacterGlobalManager globalsOverride = null)
        {
            if (globalsOverride) CharacterGlobals = globalsOverride;
            var g = CharacterGlobals ? CharacterGlobals : PrismCharacterGlobalManager.Active;
            if (!g) return;
            g.selfShadows = CharacterSelfShadowsEnabled;
            g.useMainLightAsCastShadowDirection = CharacterShadowFollowSun;
            g.horizontalShadowAngle = CharacterShadowYawDeg;
            g.verticalShadowAngle = CharacterShadowPitchDeg;
            g.useSoftShadowResharpen = CharacterShadowSharpness > 0.02f;
            g.shadowResharpenStrength = Mathf.Clamp01(CharacterShadowSharpness);
            g.suppressMatteIndirectBlowout = MatteClothProtectEnabled;
            g.matteIndirectSuppress = 0.88f;
            Shader.SetGlobalFloat("_PrismMatteIndirectSuppress", MatteClothProtectEnabled ? g.matteIndirectSuppress : 0f);
        }

        public void EnsureUrpShadowsEnabled()
        {
            var urp = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
            if (!urp) return;
            bool needShadows = ActivePreset != LightingPreset.StageLive && ShadowStrengthOverride > 0.01f;
            urp.shadowDistance = needShadows ? 68f : 0f;
            if (urp.shadowCascadeCount < 4)
                urp.shadowCascadeCount = 4;
        }

        void ApplySunParameters()
        {
            EnsureUrpShadowsEnabled();
            if (activeSun)
            {
                float yaw = presetBaseSunYawDeg + SunYawOffsetDeg;
                float pitch = Mathf.Clamp(SunPitchDeg, 8f, 80f);
                activeSun.transform.rotation = Quaternion.Euler(pitch, yaw, 0f);
                activeSun.intensity = presetBaseSunIntensity * SunIntensityScale;
                bool shadowsOn = ActivePreset != LightingPreset.StageLive && ShadowStrengthOverride > 0.01f;
                activeSun.shadows = shadowsOn ? LightShadows.Soft : LightShadows.None;
                activeSun.shadowStrength = ShadowStrengthOverride;
                activeSun.shadowBias = 0.045f;
                activeSun.shadowNormalBias = 0.38f;
                activeSun.shadowNearPlane = 0.25f;
            }
            if (faceFillLight)
            {
                bool fillOn = FaceFillIntensity > 0.01f;
                faceFillLight.enabled = fillOn;
                faceFillLight.intensity = FaceFillIntensity * 1.6f;
                faceFillLight.color = ActivePreset == LightingPreset.Evening
                    ? new Color(1.00f, 0.90f, 0.78f)
                    : new Color(1.00f, 0.97f, 0.94f);
                UpdateFaceFillLightTransform();
            }
        }

        void BackupList(List<PrismDualCircuitMaterialEntry> list)
        {
            if (list == null) return;
            for (int i = 0; i < list.Count; i++)
            {
                var mat = list[i]?.material;
                if (!mat || matBackups.ContainsKey(mat)) continue;
                matBackups[mat] = new MatBackup
                {
                    hadEmissionKeyword = mat.IsKeywordEnabled("_EMISSION"),
                    emissionColor = mat.HasProperty("_EmissionColor") ? mat.GetColor("_EmissionColor") : Color.black,
                    baseColor = mat.HasProperty("_BaseColor") ? mat.GetColor("_BaseColor") : Color.white
                };
            }
        }

        void EnsureLutVolume()
        {
            if (!lutGlobalVolume)
            {
                var go = new GameObject("Ext283_LUT_GlobalVolume");
                go.transform.SetParent(transform, false);
                lutGlobalVolume = go.AddComponent<Volume>();
                lutGlobalVolume.isGlobal = true;
                lutGlobalVolume.priority = 50f;
            }
            if (!runtimeProfile)
            {
                runtimeProfile = ScriptableObject.CreateInstance<VolumeProfile>();
                runtimeProfile.name = "Ext283_RuntimeLutProfile";
                runtimeProfile.hideFlags = HideFlags.HideAndDontSave;
                lutGlobalVolume.sharedProfile = runtimeProfile;
            }
            if (!runtimeProfile.TryGet(out colorLookup))
                colorLookup = runtimeProfile.Add<ColorLookup>(true);
            if (!runtimeProfile.TryGet(out envBloom))
                envBloom = runtimeProfile.Add<Bloom>(true);
        }

        public void SetOverheadWiresVisible(bool visible)
        {
            OverheadWiresVisible = visible;
            if (overheadWiresObject)
                overheadWiresObject.SetActive(visible);
        }

        public void EnforceHideOfficeFakeBackdrops()
        {
            if (hiddenOfficeBackdropObjects != null)
            {
                for (int i = 0; i < hiddenOfficeBackdropObjects.Count; i++)
                {
                    var go = hiddenOfficeBackdropObjects[i];
                    if (go && go.activeSelf) go.SetActive(false);
                }
            }

            // Defensive sweep on 0010 Office_Sky_Group & fake outdoor trees so PrismCharacterGlobalManager
            // SyncOfficeTimeOfDay can never re-enable flat sky/tree cards over the real 3D exterior.
            if (!officeRoot) return;
            foreach (var t in officeRoot.GetComponentsInChildren<Transform>(true))
            {
                string n = t.name;
                if (n.Equals("Office_Sky_Group", StringComparison.OrdinalIgnoreCase) ||
                    n.Equals("Office_Window_Group", StringComparison.OrdinalIgnoreCase))
                {
                    if (t.gameObject.activeSelf) t.gameObject.SetActive(false);
                }
                else if (n.StartsWith("Sky_", StringComparison.OrdinalIgnoreCase) ||
                         n.StartsWith("Tree", StringComparison.OrdinalIgnoreCase) ||
                         n.StartsWith("Moji_283_", StringComparison.OrdinalIgnoreCase))
                {
                    var mr = t.GetComponent<MeshRenderer>();
                    if (mr && mr.enabled) mr.enabled = false;
                }
            }
        }

        public void ApplyLightingPreset(LightingPreset preset, PrismCharacterGlobalManager globals = null)
        {
            InitializeIfNeeded();
            ActivePreset = preset;
            if (globals) CharacterGlobals = globals;

            // Keep both 0010 indoor and Ext283 exterior active so window through-view works both ways
            if (ext283ShellRoot && !ext283ShellRoot.activeSelf) ext283ShellRoot.SetActive(true);
            if (ext283PropsRoot && !ext283PropsRoot.activeSelf) ext283PropsRoot.SetActive(true);
            if (officeRoot && !officeRoot.activeSelf) officeRoot.SetActive(true);
            EnforceHideOfficeFakeBackdrops();

            // 1. Apply URP 3D LUT + subtle night-only bloom
            Texture lut = dayLutTexture;
            float lutWeight = lutContribution;
            bool nightBloom = false;
            float bloomInt = 0f;

            switch (preset)
            {
                case LightingPreset.Evening:
                    lut = duskLutTexture ? duskLutTexture : dayLutTexture;
                    lutWeight = Mathf.Clamp01(lutContribution * 0.92f);
                    nightBloom = true;
                    bloomInt = 0.08f;
                    break;
                case LightingPreset.NightLightsOn:
                    lut = nightLutTexture ? nightLutTexture : dayLutTexture;
                    lutWeight = Mathf.Clamp01(lutContribution * 0.88f);
                    nightBloom = true;
                    bloomInt = 0.12f;
                    break;
                case LightingPreset.NightDark:
                    lut = nightLutTexture ? nightLutTexture : dayLutTexture;
                    lutWeight = Mathf.Clamp01(lutContribution * 0.88f);
                    nightBloom = true;
                    bloomInt = 0.10f;
                    break;
                case LightingPreset.StageLive:
                    lut = nightLutTexture ? nightLutTexture : dayLutTexture;
                    lutWeight = Mathf.Clamp01(lutContribution * 0.55f);
                    nightBloom = false;
                    break;
                default: // Day
                    lut = dayLutTexture;
                    lutWeight = Mathf.Clamp01(lutContribution * 0.78f);
                    nightBloom = false;
                    break;
            }

            if (globals && preset != LightingPreset.StageLive)
                globals.enableLdrBloom = false;

            ActiveLutTexture = lut;
            if (colorLookup)
            {
                colorLookup.active = lut != null;
                colorLookup.texture.Override(lut);
                colorLookup.contribution.Override(lut != null ? lutWeight : 0f);
            }
            if (envBloom)
            {
                // High threshold (>1.05) ensures ONLY genuine emissive night lightboxes/lamps bloom;
                // white walls, whiteboards, and white outfits stay 100% crisp with ZERO milky halo.
                envBloom.active = nightBloom;
                envBloom.threshold.Override(1.08f);
                envBloom.intensity.Override(bloomInt);
                envBloom.scatter.Override(0.55f);
                envBloom.highQualityFiltering.Override(true);
            }

            // 2. Tune directional sun/moon & trilight ambient for 283 exterior architecture
            //    with real URP 4-cascade soft tree/eave shadows (PC_RPAsset had shadowDistance=0!).
            Light sun = globals && globals.mainLight ? globals.mainLight : RenderSettings.sun;
            activeSun = sun;
            if (sun)
            {
                sun.type = LightType.Directional;
                // NOTE: Project runs in Gamma color space (m_ActiveColorSpace=0) + URP LDR!
                // Calibrate NE-to-SW diagonal sun so left street trees cast dappled shadows across
                // the 283 red-wood facade, pet shop, and north sidewalk with ZERO blowout.
                switch (preset)
                {
                    case LightingPreset.Day:
                        presetBaseSunYawDeg = -136f;
                        presetBaseSunPitchDeg = 43f;
                        presetBaseSunIntensity = 0.96f;
                        presetBaseShadowStrength = 0.56f;
                        presetBaseFaceFill = 0f;
                        sun.color = new Color(1.00f, 0.97f, 0.90f);
                        RenderSettings.ambientMode = AmbientMode.Trilight;
                        RenderSettings.ambientSkyColor = new Color(0.36f, 0.44f, 0.54f);
                        RenderSettings.ambientEquatorColor = new Color(0.31f, 0.34f, 0.39f);
                        RenderSettings.ambientGroundColor = new Color(0.19f, 0.19f, 0.21f);
                        break;

                    case LightingPreset.Evening:
                        presetBaseSunYawDeg = -124f;
                        presetBaseSunPitchDeg = 20f;
                        presetBaseSunIntensity = 0.86f;
                        presetBaseShadowStrength = 0.64f;
                        presetBaseFaceFill = 0f;
                        sun.color = new Color(1.00f, 0.66f, 0.38f);
                        RenderSettings.ambientMode = AmbientMode.Trilight;
                        RenderSettings.ambientSkyColor = new Color(0.24f, 0.21f, 0.34f);
                        RenderSettings.ambientEquatorColor = new Color(0.32f, 0.21f, 0.16f);
                        RenderSettings.ambientGroundColor = new Color(0.14f, 0.10f, 0.09f);
                        break;

                    case LightingPreset.NightLightsOn:
                        presetBaseSunYawDeg = -142f;
                        presetBaseSunPitchDeg = 46f;
                        presetBaseSunIntensity = 0.19f;
                        presetBaseShadowStrength = 0.42f;
                        presetBaseFaceFill = 0f;
                        sun.color = new Color(0.38f, 0.50f, 0.80f);
                        RenderSettings.ambientMode = AmbientMode.Trilight;
                        RenderSettings.ambientSkyColor = new Color(0.12f, 0.16f, 0.28f);
                        RenderSettings.ambientEquatorColor = new Color(0.09f, 0.12f, 0.22f);
                        RenderSettings.ambientGroundColor = new Color(0.05f, 0.06f, 0.10f);
                        break;

                    case LightingPreset.NightDark:
                        presetBaseSunYawDeg = -142f;
                        presetBaseSunPitchDeg = 46f;
                        presetBaseSunIntensity = 0.14f;
                        presetBaseShadowStrength = 0.40f;
                        presetBaseFaceFill = 0f;
                        sun.color = new Color(0.32f, 0.44f, 0.72f);
                        RenderSettings.ambientMode = AmbientMode.Trilight;
                        RenderSettings.ambientSkyColor = new Color(0.075f, 0.105f, 0.19f);
                        RenderSettings.ambientEquatorColor = new Color(0.055f, 0.078f, 0.14f);
                        RenderSettings.ambientGroundColor = new Color(0.035f, 0.045f, 0.075f);
                        break;

                    case LightingPreset.StageLive:
                        presetBaseSunYawDeg = -140f;
                        presetBaseSunPitchDeg = 48f;
                        presetBaseSunIntensity = 0.18f;
                        presetBaseShadowStrength = 0f;
                        presetBaseFaceFill = 0f;
                        sun.color = new Color(0.38f, 0.36f, 0.60f);
                        RenderSettings.ambientMode = AmbientMode.Trilight;
                        RenderSettings.ambientSkyColor = new Color(0.12f, 0.11f, 0.22f);
                        RenderSettings.ambientEquatorColor = new Color(0.09f, 0.08f, 0.16f);
                        RenderSettings.ambientGroundColor = new Color(0.05f, 0.05f, 0.09f);
                        break;
                }
                if (!hasUserSunOverride)
                {
                    SunYawOffsetDeg = 0f;
                    SunPitchDeg = presetBaseSunPitchDeg;
                    SunIntensityScale = 1f;
                    ShadowStrengthOverride = presetBaseShadowStrength;
                    FaceFillIntensity = presetBaseFaceFill;
                    CharacterBrightnessScale = 1f;
                }
                ApplySunParameters();
                RenderSettings.sun = sun;
                DynamicGI.UpdateEnvironment();
            }

            // 3. Apply dual-circuit material emissions
            ApplyDualCircuitMaterials(office2FMaterials, preset, isOffice2F: true);
            ApplyDualCircuitMaterials(streetAlwaysOnMaterials, preset, isOffice2F: false);

            // 4. Apply dual-circuit real-time URP point lights
            float officeLightScale = preset switch
            {
                LightingPreset.NightLightsOn => 1.0f,
                LightingPreset.Evening => 0.38f,
                _ => 0f // Completely OFF in Day (00018) & NightDark (00320) & StageLive
            };
            for (int i = 0; i < office2FSpillLights.Count; i++)
            {
                var l = office2FSpillLights[i];
                if (!l) continue;
                float baseInt = i < office2FBaseIntensities.Count ? office2FBaseIntensities[i] : l.intensity;
                bool active = officeLightScale > 0.01f;
                l.enabled = active;
                if (active) l.intensity = baseInt * officeLightScale;
            }

            float streetLightScale = preset switch
            {
                LightingPreset.NightLightsOn => 1.0f,
                LightingPreset.NightDark => 1.0f,
                LightingPreset.Evening => 0.72f,
                LightingPreset.StageLive => 0.45f,
                _ => 0f // OFF in bright Day (00018)
            };
            for (int i = 0; i < streetAlwaysOnLights.Count; i++)
            {
                var l = streetAlwaysOnLights[i];
                if (!l) continue;
                float baseInt = i < streetBaseIntensities.Count ? streetBaseIntensities[i] : l.intensity;
                bool active = streetLightScale > 0.01f;
                l.enabled = active;
                if (active) l.intensity = baseInt * streetLightScale;
            }

            SyncCharacterLocationLighting();
            ApplyCharacterShadowSettings(globals);

            if (exteriorReflectionProbe && exteriorReflectionProbe.mode == ReflectionProbeMode.Realtime)
                exteriorReflectionProbe.RenderProbe();
        }

        void ApplyDualCircuitMaterials(List<PrismDualCircuitMaterialEntry> entries, LightingPreset preset, bool isOffice2F)
        {
            if (entries == null) return;
            for (int i = 0; i < entries.Count; i++)
            {
                var e = entries[i];
                if (e == null || !e.material) continue;
                float strength;
                if (isOffice2F)
                {
                    strength = preset switch
                    {
                        LightingPreset.Day => e.dayStrength,
                        LightingPreset.Evening => e.duskStrength,
                        LightingPreset.NightLightsOn => e.nightOnStrength,
                        LightingPreset.NightDark => e.nightOffStrength,
                        _ => 0f
                    };
                }
                else
                {
                    // LightGroup_Street_AlwaysOn: ON in Evening, NightLightsOn (00319), NightDark (00320)
                    strength = preset switch
                    {
                        LightingPreset.Day => e.dayStrength,
                        LightingPreset.Evening => e.duskStrength,
                        LightingPreset.NightLightsOn => e.nightOnStrength,
                        LightingPreset.NightDark => e.nightOffStrength,
                        LightingPreset.StageLive => e.nightOffStrength * 0.45f,
                        _ => 0f
                    };
                }

                // Calibrate Blender emission strength for Unity Gamma LDR so lightboxes stay crisp & vibrant
                bool isSheerMat = e.materialName != null && e.materialName.IndexOf("SheerCurtain", StringComparison.OrdinalIgnoreCase) >= 0;
                float urpStrength = strength <= 0.001f ? 0f : Mathf.Min(strength * (isSheerMat ? 0.17f : 0.32f), isSheerMat ? 0.65f : 1.35f);
                Color hdrEmit = e.emitColor * urpStrength;

                if (e.material.HasProperty("_EmissionColor"))
                {
                    if (urpStrength > 0.001f)
                    {
                        e.material.EnableKeyword("_EMISSION");
                        e.material.SetColor("_EmissionColor", hdrEmit);
                    }
                    else
                    {
                        e.material.SetColor("_EmissionColor", Color.black);
                    }
                }

                // Keep 2F Tree Office window & 283 sheer curtain crystal-clear in Day,
                // warmly lit in NightLightsOn (00319), and dark in NightDark (00320).
                if (e.scaleBaseColorAtNight && matBackups.TryGetValue(e.material, out var bk) && e.material.HasProperty("_BaseColor"))
                {
                    Color c = bk.baseColor;
                    bool isSheer = e.materialName != null && e.materialName.IndexOf("SheerCurtain", StringComparison.OrdinalIgnoreCase) >= 0;
                    if (isSheer)
                    {
                        c = preset switch
                        {
                            LightingPreset.Day => new Color(c.r, c.g, c.b, 0.05f),
                            LightingPreset.Evening => new Color(1.0f, 0.90f, 0.72f, 0.12f),
                            LightingPreset.NightLightsOn => new Color(1.0f, 0.88f, 0.60f, 0.16f),
                            LightingPreset.NightDark => new Color(0.18f, 0.22f, 0.30f, 0.12f),
                            _ => new Color(c.r, c.g, c.b, 0.06f)
                        };
                    }
                    else
                    {
                        if (preset == LightingPreset.NightDark)
                            c = new Color(c.r * 0.22f, c.g * 0.25f, c.b * 0.34f, c.a);
                        else if (preset == LightingPreset.NightLightsOn)
                            c = new Color(Mathf.Min(1f, c.r * 1.15f), Mathf.Min(1f, c.g * 1.05f), c.b * 0.85f, c.a);
                    }
                    e.material.SetColor("_BaseColor", c);
                }
            }
        }

        void OnDestroy()
        {
            foreach (var kv in matBackups)
            {
                var mat = kv.Key;
                if (!mat) continue;
                var bk = kv.Value;
                if (mat.HasProperty("_EmissionColor")) mat.SetColor("_EmissionColor", bk.emissionColor);
                if (mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor", bk.baseColor);
                if (bk.hadEmissionKeyword) mat.EnableKeyword("_EMISSION");
                else mat.DisableKeyword("_EMISSION");
            }
            matBackups.Clear();

            if (runtimeProfile)
            {
                if (Application.isPlaying) Destroy(runtimeProfile);
                else DestroyImmediate(runtimeProfile);
                runtimeProfile = null;
            }
        }
    }
}
