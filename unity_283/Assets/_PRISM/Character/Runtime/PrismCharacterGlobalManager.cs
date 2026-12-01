using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Prism283
{
    [ExecuteAlways, DisallowMultipleComponent]
    public sealed class PrismCharacterGlobalManager : MonoBehaviour
    {
        public enum LightingPreset { Day, NightLightsOn, Evening, NightDark, StageLive }
        public enum OfficeSkyMode { AnimeProceduralSkybox, ExternalSkybox, OfficialOfficeSky }
        public enum RimEnvironmentMode { OpenOrStage = 0, TightInterior = 1, Off = 2 }
        public enum RimShaderMode { NoneFresnel = 0, DepthOffset = 1, ToonRim = 2 }
        public enum QualityTier { LowSpec = 0, StandardOfficial = 1, High4K = 2, UltraOffline4K = 3 }
        public const int Capacity = 28;
        public LightingPreset preset;
        [Header("Runtime Quality Tier (Low / Standard Official / High 4K / Ultra Offline)")]
        public QualityTier qualityTier = QualityTier.High4K;
        [Header("Official Parity Mode (100% DXBC-Faithful Switch)")]
        [Tooltip("When true, disables all V2 non-official shader tweaks (eyelid shadow, dark hair boost, close outline damp, cloth pushback, nose soften, stocking sheer) and uses official 1862/1862 CharacterLighting defaults.")]
        public bool officialParityMode = true;
        public bool enableEyelidShadow = true;
        public bool enableOverheadNoseSoften = true;
        public bool enableClothOutlinePushback = false;
        public bool enableCloseOutlineDamp = false;
        public bool enableAngelRingDarkBoost = false;
        public bool enableStockingSheer = false;
        [Tooltip("Optional override for _DiffuseBlur (>0 overrides official 0.05 to soften cel-shadow transitions without breaking official parity formulas).")]
        [Range(0f, 0.25f)] public float diffuseBlurOverride = 0.085f;
        [Tooltip("Keeps official Hair N.L terminator shading active even when selfShadows RT is disabled.")]
        public bool hairFallbackNdotL = true;
        [Tooltip("Suppresses excessive bright-sky SH indirect blowout on non-metallic matte fabrics (e.g. white outfits) while keeping metallic specular intact.")]
        public bool suppressMatteIndirectBlowout = true;
        [Range(0f, 1f)] public float matteIndirectSuppress = 0.88f;
        [Header("Official AngelRing Calibration (GameAssembly.dll 0x4C193FE..0x4C19486)")]
        [Tooltip("Official AngelRingController..ctor default sphereRadius=0.12 (replaces old generic 0.14 so halo focuses cleanly on crown/bangs).")]
        public float officialDefaultHairRadius = 0.12f;
        [Tooltip("Forward/vertical nudge aligning old (0,0.092,-0.012) center to official ATAMA offset (0,0.103,+0.01) so halo lands on bangs & twin-tails.")]
        public Vector3 officialHairCenterNudge = new Vector3(0f, 0.008f, 0.018f);
        [Tooltip("Non-destructively restores official _AngelRingColor=(1,1,1) & _DarkColor=(0.5,0.5,0.5) via MPB when legacy 0.76 dark-hair dimming is detected.")]
        public bool restoreOfficialHairRingColor = true;
        [Header("Official Emissive Global Keyword (PRISM.Rendering.RenderManager._onUpdateLdrOrHdr @ 0x523E850)")]
        [Tooltip("Official ENABLE_EMISSIVE_COLOR GlobalKeyword: OFF in daytime 283 Office LDR (prevents HairBloom/CharacterUnlitBloom green/neon blowouts), ON in NightDark/StageLive HDR/emissive scenes.")]
        public bool enableEmissiveColor = false;
        [Tooltip("When true, SetPreset() automatically sets enableEmissiveColor OFF for Day/Evening/NightLightsOn (LDR) and ON for NightDark/StageLive.")]
        public bool autoEmissiveByPreset = true;
        [Header("Official Post-Processing (Photo Bokeh DOF & Non-HDR LdrBloom)")]
        public bool enablePhotoDof = false;
        public bool dofAutoFocusCharacter = true;
        [Min(0.2f)] public float dofFocusDistance = 1.5f;
        [Range(1.4f, 16f)] public float dofAperture = 5.6f;
        [Range(15f, 150f)] public float dofFocalLength = 50f;
        public bool enableLdrBloom = false;
        [Range(0f, 1.5f)] public float ldrBloomIntensity = 0.35f;
        [Range(0.4f, 1.2f)] public float ldrBloomThreshold = 0.84f;
        [Range(0.2f, 0.95f)] public float ldrBloomScatter = 0.72f;
        public Color ldrBloomTint = Color.white;
        [Header("Official Outline Controller (PRISM.OutlineController — GameAssembly.dll 0x4C2CA10)")]
        [Range(0.1f, 3.0f)] public float outlineAdjust = 0.7f;
        [Range(0.0f, 1.0f)] public float outlineResizeRate = 0.5f;
        [Header("Directional Key Light (Official 283 Office 84-deg Overhead Default)")]
        [Tooltip("Official 283 office main directional light is strictly overhead (0, 0.99452, 0.10453). Leave false for official parity.")]
        public bool useWindowSideKeyLight = false;
        public Vector3 windowSideLightDir = new Vector3(0.46f, 0.84f, 0.28f);
        [Header("Four-Time-State & Skybox")]
        public OfficeSkyMode skyMode = OfficeSkyMode.AnimeProceduralSkybox;
        public bool syncOfficeInterior = true;
        public Material customExternalSkybox;
        public Texture2D externalDayPanorama, externalEveningPanorama, externalNightPanorama;
        public Light mainLight;
        public bool useOfficeDayProbe = true;
        [Header("Dedicated character self-shadow map (Official PRISM.Rendering.PrismShadowMapPass)")]
        public bool selfShadows = true;
        [Tooltip("Official DefaultVolumeProfile PrismShadowControlVolume: false (camera-relative verticalShadowAngle=30, horizontalShadowAngle=0).")]
        public bool useMainLightAsCastShadowDirection = false;
        [Range(-89f, 89f)] public float verticalShadowAngle = 30.0f;
        [Range(-180f, 180f)] public float horizontalShadowAngle = 0.0f;
        [Range(0,3)] public int shadowFilter = 3;
        [Min(0)] public float shadowDepthBiasTexels = 1.0f;
        [Min(0)] public float shadowNormalBiasTexels = 2.0f;
        public bool useSoftShadowResharpen = false;
        [Range(0f, 1f)] public float shadowResharpenStrength = 0.5f;
        [Min(0)] public float receiverNormalBias = 0.001f;
        [Min(0)] public float receiverDepthBias = 0.0005f;
        [Min(1)] public float shadowRange = 10f;
        [Range(0,0.5f)] public float shadowEdge;
        public bool terminatorFix = true;
        [Min(128)] public int shadowResolution = 4096;
        [Header("Stage lighting & Official Rim (PRISM.Rendering.CharacterLighting)")]
        [Range(0,1)] public float monochrome;
        public float globalMipBias = 0f;
        public bool depthOffsetRim = false;
        public RimEnvironmentMode rimMode = RimEnvironmentMode.Off;
        public RimShaderMode rimShaderMode = RimShaderMode.DepthOffset;
        public Color globalRimColor = Color.white;
        [Range(0f,1f)] public float rimIntensity = 1.0f;
        [Min(0f)] public float tightSpaceMinDepthJump = 0.85f;
        [Range(0f,1f)] public float tightSpaceSkinRimScale = 0.45f;
        public bool allowDepthlessRimFallback = false;
        public Vector3 rimDirection = Vector3.up;
        public float rimWidth = 2.0f, rimSpread = 1.0f, rimFeather = 0.8f, rimBlur = 0.65f;
        public float rimPower = 3.0f, rimFresnelIntensity = 5.0f, rimBorder = 0.5f;
        [Range(0,1)] public float rimDiffuseRate = 0.75f;
        [Tooltip("Non-parity legacy clip-space bias multiplier. OfficialParityMode uses exact RenderManager formula (near*far)/(far-near).")]
        public float cameraClipBias = 0.12f;
        [Header("4K DX11 Phong Tessellation (Optional Non-Official Smoothing; Faces/Eyes/Brows Strictly Excluded)")]
        public bool enablePhongTessellation = true;
        [Range(1f, 6f)] public float bodySkinTessFactor = 3.5f;
        [Range(0f, 1f)] public float bodySkinPhongShape = 0.28f;
        [Range(1f, 6f)] public float dressTessFactor = 3.5f;
        [Range(0f, 1f)] public float dressPhongShape = 0.32f;
        [Range(1f, 6f)] public float hairTessFactor = 2.5f;
        [Range(0f, 1f)] public float hairPhongShape = 0.22f;
        [Tooltip("Allow gentle Phong smoothing on translucent / double-sided sheer sleeves & tulle skirts (paired with cloth outline pushback & outline AlphaCut).")]
        public bool enableSheerClothTessellation = false;
        [Range(1f, 6f)] public float sheerClothTessFactor = 3.0f;
        [Range(0f, 1f)] public float sheerClothPhongShape = 0.28f;
        [Min(0.1f)] public float tessMinDist = 2.5f;
        [Min(0.5f)] public float tessMaxDist = 7.0f;
        public static PrismCharacterGlobalManager Active { get; private set; }

        [StructLayout(LayoutKind.Sequential)]
        internal struct HeadData { public Vector4 row0,row1,row2,reserved,radiusCenter; }
        readonly HeadData[] heads = new HeadData[Capacity];
        readonly Vector4[] planeReference = new Vector4[Capacity], planePoint = new Vector4[Capacity], planeNormal = new Vector4[Capacity], planeCameraDir = new Vector4[Capacity];
        readonly Vector4[] personal = new Vector4[Capacity], outlineAdjustBuf = new Vector4[Capacity], outlineColorAddBuf = new Vector4[Capacity], eyeParamBuf = new Vector4[Capacity];
        readonly float[] dither = new float[Capacity], scaleZ = new float[Capacity], shaking = new float[Capacity];
        readonly AngelRingUpdater[] owners = new AngelRingUpdater[Capacity];
        ComputeBuffer headBuffer, warpBuffer;
        static readonly Matrix4x4[] NeutralWarp = { Matrix4x4.identity };
        RenderTexture shadowMap;
        bool dataDirty = true, headsDirty = true;
        LightingPreset appliedPreset;
        OfficeSkyMode appliedSkyMode;
        int appliedTessHash = int.MinValue;
        static readonly Vector3 ToLight = new Vector3(0,0.99452f,0.10453f).normalized;
        static readonly Vector3 StageToLight = new Vector3(-0.42f, 0.82f, 0.39f).normalized;

        // Runtime URP Post-Process Volume (official Photo Bokeh DOF + Non-HDR LdrBloom; zero scene pollution)
        GameObject postVolumeGo;
        Volume postVolume;
        VolumeProfile postProfile;
        DepthOfField postDof;
        Bloom postBloom;

        // Runtime 4-time-state office & skybox caches (non-destructive; restored on Day / OnDisable)
        struct OfficeMatBackup { public Texture baseMap; public Color baseColor; public string origTexName; }
        readonly Dictionary<Material, OfficeMatBackup> officeMatBackups = new Dictionary<Material, OfficeMatBackup>();
        readonly Dictionary<string, Texture2D> eveningTexCache = new Dictionary<string, Texture2D>(StringComparer.OrdinalIgnoreCase);
        Material animeSkyboxMat;
        Material prevSkyboxMat;
        bool hasPrevSkybox;

        // Serialized RenderSettings of dioramabackground_0001_0101, in Unity's RGB/L2 order.
        static readonly float[] OfficeDaySH = {
                0.180283785f, -0.00568231149f, -0.0125606805f, 0.00725201517f, 0.00569996797f, -0.00987242255f, 0.0103301583f, -0.010436317f, 0.0250355694f,
                0.225714117f, 0.0413438305f, -0.0197532624f, 0.0114032608f, 0.00911197346f, -0.0157832708f, 0.014379967f, -0.0152235953f, 0.034436062f,
                0.306922853f, 0.127484947f, -0.0340533927f, 0.0196566433f, 0.016365191f, -0.02834915f, 0.0177155528f, -0.0220852569f, 0.0404654965f
        };

        void OnEnable()
        {
            if (Active && Active != this)
            {
                Debug.LogError("Only one PRISM global manager can own the pipeline globals.", this);
                return;
            }
            Active = this;
            for (int i=0; i<Capacity; i++) ResetSlot(i);
            headBuffer = new ComputeBuffer(Capacity, Marshal.SizeOf<HeadData>());
            SetWarpBoxes(Array.Empty<Matrix4x4>());
            SetPreset(preset);
            RenderPipelineManager.beginCameraRendering += BeforeCamera;
            Publish();
        }

        public void SetWarpBoxes(Matrix4x4[] worldToBox)
        {
            int count=worldToBox?.Length ?? 0;
            int capacity=Math.Max(1,count);
            if (warpBuffer==null || warpBuffer.count!=capacity)
            {
                warpBuffer?.Release();
                warpBuffer=new ComputeBuffer(capacity,64);
            }
            warpBuffer.SetData(count==0 ? NeutralWarp : worldToBox);
            Shader.SetGlobalBuffer("_WarpBoxInverseMatrices",warpBuffer);
            Shader.SetGlobalInt("_WarpCubeCount",count);
        }
        void ResetSlot(int i)
        {
            personal[i] = new Vector4(0.5f,0.5f,0.5f,1);
            outlineAdjustBuf[i] = new Vector4(1f, 0f, 0f, 0f);
            outlineColorAddBuf[i] = Vector4.zero;
            eyeParamBuf[i] = new Vector4(0.08f, 0.4f, 1.0f, 0f);
            planeCameraDir[i] = Vector4.zero;
            dither[i] = scaleZ[i] = shaking[i] = 0;
            heads[i] = new HeadData { row0=new Vector4(1,0,0,0), row1=new Vector4(0,1,0,0), row2=new Vector4(0,0,1,0) };
            dataDirty = headsDirty = true;
        }
        internal int Claim(AngelRingUpdater who, int preferred)
        {
            int current = Array.IndexOf(owners, who);
            if (current >= 0) return current;
            int slot = Mathf.Clamp(preferred,0,Capacity-1);
            if (owners[slot]) slot = Array.FindIndex(owners, owner => !owner);
            if (slot < 0) return -1;
            owners[slot] = who;
            return slot;
        }
        internal void Release(AngelRingUpdater who)
        {
            int i = Array.IndexOf(owners,who);
            if (i < 0) return;
            owners[i] = null;
            ResetSlot(i);
        }
        public void SetSlot(int slot, Color light, float fade, float outlineScaleZ, float eyeShake)
        {
            if ((uint)slot >= Capacity) throw new ArgumentOutOfRangeException(nameof(slot));
            personal[slot] = light;
            dither[slot] = Mathf.Clamp01(fade);
            scaleZ[slot] = outlineScaleZ;
            shaking[slot] = eyeShake;
            dataDirty = true;
        }
        internal bool Owns(AngelRingUpdater who,int slot) => (uint)slot<Capacity && owners[slot]==who;
        internal void SetHead(int slot, Transform head, Vector3 centerOffset, float radius, Vector3 localForward)
        {
            Matrix4x4 inv = Matrix4x4.Rotate(Quaternion.Inverse(head.rotation));
            Vector3 p = head.TransformPoint(centerOffset);
            heads[slot] = new HeadData { row0=inv.GetColumn(0),row1=inv.GetColumn(1),row2=inv.GetColumn(2),
                reserved=head.TransformDirection(localForward).normalized, radiusCenter=new Vector4(radius,p.x,p.y,p.z) };
            planeReference[slot]=head.position;
            planePoint[slot]=head.TransformPoint(owners[slot].headPlaneOffset);
            planeNormal[slot]=head.TransformDirection(owners[slot].headPlaneNormal).normalized;
            headsDirty = true;
        }
        public Vector3 GetActiveLightDirection()
        {
            if (preset == LightingPreset.StageLive) return StageToLight;
            if (useWindowSideKeyLight && windowSideLightDir.sqrMagnitude > 1e-4f)
                return windowSideLightDir.normalized;
            return ToLight;
        }

        public void ApplyQualityTier(QualityTier tier, Camera targetCamera = null)
        {
            qualityTier = tier;
            var urp = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
            var cam = targetCamera ? targetCamera : Camera.main;
            var camData = cam ? cam.GetUniversalAdditionalCameraData() : null;
            switch (tier)
            {
                case QualityTier.LowSpec:
                    if (urp) { urp.renderScale = 0.80f; urp.msaaSampleCount = 1; urp.upscalingFilter = UpscalingFilterSelection.Auto; }
                    if (camData) { camData.antialiasing = AntialiasingMode.SubpixelMorphologicalAntiAliasing; camData.antialiasingQuality = AntialiasingQuality.Medium; }
                    QualitySettings.globalTextureMipmapLimit = 1;
                    shadowResolution = 1024;
                    enablePhongTessellation = false;
                    globalMipBias = 0f;
                    break;
                case QualityTier.StandardOfficial:
                    if (urp) { urp.renderScale = 1.0f; urp.msaaSampleCount = 4; urp.upscalingFilter = UpscalingFilterSelection.Point; }
                    if (camData) { camData.antialiasing = AntialiasingMode.None; }
                    QualitySettings.globalTextureMipmapLimit = 0;
                    shadowResolution = 2048;
                    shadowFilter = 2;
                    shadowNormalBiasTexels = 1.85f;
                    diffuseBlurOverride = 0f;
                    enablePhongTessellation = false;
                    enableEyelidShadow = false;
                    enableOverheadNoseSoften = false;
                    enableClothOutlinePushback = false;
                    globalMipBias = 0f;
                    break;
                case QualityTier.High4K:
                case QualityTier.UltraOffline4K:
                    if (urp) { urp.renderScale = 1.0f; urp.msaaSampleCount = 4; urp.upscalingFilter = UpscalingFilterSelection.Point; }
                    if (camData) { camData.antialiasing = AntialiasingMode.None; }
                    QualitySettings.globalTextureMipmapLimit = 0;
                    shadowResolution = 4096;
                    shadowFilter = 3;
                    shadowNormalBiasTexels = 2.0f;
                    diffuseBlurOverride = 0.085f;
                    enablePhongTessellation = true;
                    bodySkinTessFactor = 3.5f; bodySkinPhongShape = 0.28f;
                    dressTessFactor = 3.5f; dressPhongShape = 0.32f;
                    hairTessFactor = 2.5f; hairPhongShape = 0.22f;
                    enableSheerClothTessellation = false;
                    sheerClothTessFactor = 3.0f; sheerClothPhongShape = 0.28f;
                    enableEyelidShadow = true;
                    enableOverheadNoseSoften = true;
                    enableClothOutlinePushback = false;
                    enableStockingSheer = false;
                    enableAngelRingDarkBoost = false;
                    enableCloseOutlineDamp = false;
                    globalMipBias = 0f;
                    break;
            }
            ApplyTessellationToAllOwners();
            Publish(cam);
        }

        void EnsurePostVolume()
        {
            if (postVolume && postProfile && postDof && postBloom) return;
            if (!postVolumeGo)
            {
                postVolumeGo = new GameObject("PRISM_RuntimePostVolume") { hideFlags = HideFlags.HideAndDontSave };
                postVolume = postVolumeGo.AddComponent<Volume>();
                postVolume.isGlobal = true;
                postVolume.priority = 60f;
            }
            if (!postProfile)
            {
                postProfile = ScriptableObject.CreateInstance<VolumeProfile>();
                postProfile.hideFlags = HideFlags.HideAndDontSave;
                postVolume.sharedProfile = postProfile;
            }
            if (!postProfile.TryGet(out postDof))
                postDof = postProfile.Add<DepthOfField>(true);
            if (!postProfile.TryGet(out postBloom))
                postBloom = postProfile.Add<Bloom>(true);
        }

        void UpdatePostProcessing(Camera camera)
        {
            bool wantAny = enablePhotoDof || (enableLdrBloom && ldrBloomIntensity > 0.001f);
            if (!wantAny)
            {
                if (postVolume) postVolume.enabled = false;
                return;
            }
            EnsurePostVolume();
            postVolume.enabled = true;

            // 1. Official SCSP Photo-Mode Bokeh DepthOfField (focusDistance=1.5m or auto-tracked to slot 0 head, f/5.6, 50mm, 5 blades)
            postDof.active = enablePhotoDof;
            if (enablePhotoDof)
            {
                float focus = dofFocusDistance;
                if (dofAutoFocusCharacter && camera)
                {
                    for (int i = 0; i < Capacity; i++)
                    {
                        if (owners[i] && owners[i].head)
                        {
                            focus = Mathf.Clamp(Vector3.Distance(camera.transform.position, owners[i].head.position), 0.35f, 12f);
                            break;
                        }
                    }
                }
                postDof.mode.Override(DepthOfFieldMode.Bokeh);
                postDof.focusDistance.Override(focus);
                postDof.aperture.Override(dofAperture);
                postDof.focalLength.Override(dofFocalLength);
                postDof.bladeCount.Override(5);
                postDof.bladeCurvature.Override(1f);
                postDof.bladeRotation.Override(0f);
                postDof.highQualitySampling.Override(true);
            }

            // 2. Official-style Non-HDR LdrBloom (soft anime glow above ldrBloomThreshold, 0 in Day Office, active in Stage/Night)
            bool bloomOn = enableLdrBloom && ldrBloomIntensity > 0.001f;
            postBloom.active = bloomOn;
            if (bloomOn)
            {
                postBloom.threshold.Override(ldrBloomThreshold);
                postBloom.intensity.Override(ldrBloomIntensity);
                postBloom.scatter.Override(ldrBloomScatter);
                postBloom.tint.Override(ldrBloomTint);
                postBloom.highQualityFiltering.Override(true);
            }
        }

        public void SetEyeParameters(int slot, float raiseBase, float hlRaise, float hlTarget, bool enabled = true)
        {
            if ((uint)slot >= Capacity) throw new ArgumentOutOfRangeException(nameof(slot));
            eyeParamBuf[slot] = new Vector4(raiseBase, hlRaise, hlTarget, enabled ? 1f : 0f);
            dataDirty = true;
        }

        public void SetOutlineColorAdd(int slot, Color addColor)
        {
            if ((uint)slot >= Capacity) throw new ArgumentOutOfRangeException(nameof(slot));
            outlineColorAddBuf[slot] = addColor;
            dataDirty = true;
        }

        public void SetRimEnvironment(RimEnvironmentMode mode, float intensity = 1f, float minDepthJumpMeters = 0.85f)
        {
            rimMode = mode;
            depthOffsetRim = mode != RimEnvironmentMode.Off;
            rimIntensity = Mathf.Clamp01(intensity);
            tightSpaceMinDepthJump = Mathf.Max(0f, minDepthJumpMeters);
            Publish();
            foreach (var owner in owners)
                if (owner) owner.RefreshSlotProperties();
        }

        [ContextMenu("Day")] void Day() => SetPreset(LightingPreset.Day);
        [ContextMenu("Night Lights On")] void Night() => SetPreset(LightingPreset.NightLightsOn);
        [ContextMenu("Evening")] void Evening() => SetPreset(LightingPreset.Evening);
        [ContextMenu("Night Dark")] void NightDark() => SetPreset(LightingPreset.NightDark);

        public void SetPreset(LightingPreset value)
        {
            preset = appliedPreset = value;
            appliedSkyMode = skyMode;
            // Official SCSP / PRISM 4-time-state character lighting:
            // - Day: locked pure neutral white (1,1,1) so white fabrics & lemon-yellow stay crisp.
            // - Evening: locked golden-amber sunset (1.00, 0.825, 0.655).
            // - NightLightsOn: cool-neutral indoor fluorescent (0.955, 0.960, 0.990) matching bright indoor 0301.
            // - NightDark: cool moonlit blue-white (0.582, 0.619, 0.733) keeping facial features legible & harmonizing white fabrics with dark room.
            Color light;
            Color eqColor;
            Color gndColor;
            Vector3 rimDir;
            switch (value)
            {
                case LightingPreset.Evening:
                    light = new Color(1.00f, 0.825f, 0.655f);
                    eqColor = new Color(0.165f, 0.112f, 0.088f);
                    gndColor = new Color(0.075f, 0.048f, 0.038f);
                    rimDir = new Vector3(-0.28f, 0.45f, -0.84f).normalized;
                    break;
                case LightingPreset.NightLightsOn:
                    light = new Color(0.955f, 0.960f, 0.990f);
                    eqColor = new Color(0.110f, 0.118f, 0.135f);
                    gndColor = new Color(0.045f, 0.045f, 0.052f);
                    rimDir = new Vector3(-0.35f, 0.82f, 0.45f).normalized;
                    break;
                case LightingPreset.NightDark:
                    light = new Color(0.582f, 0.619f, 0.733f);
                    eqColor = new Color(0.062f, 0.079f, 0.127f);
                    gndColor = new Color(0.024f, 0.029f, 0.048f);
                    rimDir = new Vector3(-0.28f, 0.35f, -0.89f).normalized;
                    break;
                case LightingPreset.StageLive:
                    // Official Live/Stage dark-backdrop mood: restrained character spotlight (~0.72 so pale skin sits
                    // naturally in a dark stage without self-glowing), crisp DepthOffset Rim Light, and subtle Rim-only LdrBloom.
                    light = new Color(0.72f, 0.71f, 0.78f);
                    eqColor = new Color(0.14f, 0.13f, 0.24f);
                    gndColor = new Color(0.08f, 0.07f, 0.14f);
                    rimDir = new Vector3(-0.55f, 0.72f, 0.42f).normalized;
                    break;
                default: // Day
                    light = Color.white;
                    eqColor = new Color(0.114f, 0.125f, 0.133f);
                    gndColor = new Color(0.047f, 0.043f, 0.035f);
                    rimDir = new Vector3(-0.35f, 0.82f, 0.45f).normalized;
                    break;
            }
            if (mainLight)
            {
                Vector3 keyDir = GetActiveLightDirection();
                mainLight.type = LightType.Directional;
                mainLight.transform.rotation = Quaternion.LookRotation(-keyDir, Mathf.Abs(keyDir.y) > 0.98f ? Vector3.forward : Vector3.up);
                mainLight.color = light;
                mainLight.intensity = 1;
                mainLight.shadows = LightShadows.None;
                RenderSettings.sun = mainLight;
            }
            if (autoEmissiveByPreset)
            {
                enableEmissiveColor = (value == LightingPreset.StageLive || value == LightingPreset.NightDark);
            }
            if (value == LightingPreset.StageLive)
            {
                depthOffsetRim = true;
                rimMode = RimEnvironmentMode.OpenOrStage;
                rimShaderMode = RimShaderMode.DepthOffset;
                globalRimColor = new Color(1.00f, 1.00f, 1.00f, 1f);
                rimIntensity = 1.0f;
                rimWidth = 4.2f;
                rimSpread = 2.2f;
                rimFeather = 0.45f;
                rimBlur = 0.25f;
                rimDiffuseRate = 0.45f;
                rimDirection = rimDir;
                enableLdrBloom = true;
                ldrBloomIntensity = 0.22f;
                ldrBloomThreshold = 0.96f;
                ldrBloomScatter = 0.65f;
                enablePhotoDof = true;
            }
            else if (officialParityMode)
            {
                // Official 1,862/1,862 CharacterLighting defaults (Diorama indoor): Rim OFF by default unless enabled.
                rimWidth = 2.0f;
                rimSpread = 1.0f;
                rimFeather = 0.8f;
                rimBlur = 0.65f;
                rimDiffuseRate = 0.75f;
                rimPower = 3.0f;
                rimFresnelIntensity = 5.0f;
                rimBorder = 0.5f;
                rimDirection = GetActiveLightDirection();
                if (value == LightingPreset.Day) enableLdrBloom = false;
            }
            else
            {
                rimWidth = 2.0f;
                rimSpread = 32.0f;
                rimFeather = 0.65f;
                rimBlur = 0.25f;
                rimDiffuseRate = value == LightingPreset.NightDark ? 0.18f : 0.30f;
                rimDirection = rimDir;
            }
            bool officeDay = useOfficeDayProbe && value == LightingPreset.Day;
            RenderSettings.ambientMode = officeDay ? AmbientMode.Flat : AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = value == LightingPreset.StageLive
                ? new Color(0.14f, 0.12f, 0.24f)
                : (value == LightingPreset.NightDark ? new Color(0.05f, 0.07f, 0.14f) : Color.black);
            RenderSettings.ambientEquatorColor = eqColor;
            RenderSettings.ambientGroundColor = gndColor;
            if (officeDay)
            {
                var probe = new SphericalHarmonicsL2();
                for (int channel=0; channel<3; channel++)
                    for (int band=0; band<9; band++)
                        probe[channel,band] = OfficeDaySH[channel*9+band];
                RenderSettings.ambientProbe = probe;
            }
            else DynamicGI.UpdateEnvironment();
            Shader.SetGlobalVector("_SaturateLightColorAmbientSky",light);
            Shader.SetGlobalFloat("_PrismRimEnabled",1);
            SyncOfficeTimeOfDay(value);
        }

        static GameObject FindOfficeRoot()
        {
            return GameObject.Find("DioramaBackground_0001_0101")
                ?? GameObject.Find("dioramabackground_0001_0101")
                ?? GameObject.Find("BgModel_3350");
        }

        Texture2D LoadOfficeTimeTexture(string fileName)
        {
            if (eveningTexCache.TryGetValue(fileName, out var cached) && cached) return cached;
            string prismGameDir = Environment.GetEnvironmentVariable("PRISM_GAME_DIR");
            var candidates = new List<string>
            {
                Path.Combine(Application.dataPath, "_PRISM", "Generated", "Textures", fileName),
                Path.Combine(Application.streamingAssetsPath, "OfficeTimeTextures", fileName),
            };
            if (!string.IsNullOrEmpty(prismGameDir))
            {
                candidates.Add(Path.Combine(prismGameDir, "04_Assets_By_Path", "vc7nsui", fileName));
                candidates.Add(Path.Combine(prismGameDir, "04_Assets_By_Path", "xq66dmq", fileName));
                candidates.Add(Path.Combine(prismGameDir, "01_3D_Models", "06_scenes", "dioramabackground_0001_0201", fileName));
            }
            foreach (string path in candidates)
            {
                if (!File.Exists(path)) continue;
                var tex = new Texture2D(2, 2, TextureFormat.RGBA32, true, false)
                {
                    name = Path.GetFileNameWithoutExtension(fileName) + "_tod",
                    anisoLevel = 16,
                    hideFlags = HideFlags.HideAndDontSave
                };
                if (ImageConversion.LoadImage(tex, File.ReadAllBytes(path), false))
                {
                    eveningTexCache[fileName] = tex;
                    return tex;
                }
                DestroyRuntimeObject(tex);
            }
            return null;
        }

        void UpdateAnimeSkybox(LightingPreset value)
        {
            if (skyMode == OfficeSkyMode.OfficialOfficeSky)
            {
                if (hasPrevSkybox && RenderSettings.skybox == animeSkyboxMat)
                    RenderSettings.skybox = prevSkyboxMat;
                return;
            }
            if (skyMode == OfficeSkyMode.ExternalSkybox)
            {
                if (customExternalSkybox)
                {
                    if (!hasPrevSkybox) { prevSkyboxMat = RenderSettings.skybox; hasPrevSkybox = true; }
                    RenderSettings.skybox = customExternalSkybox;
                }
                return;
            }

            if (!animeSkyboxMat)
            {
                var sh = Shader.Find("PRISM/AnimeSkybox");
                if (!sh) return;
                animeSkyboxMat = new Material(sh) { name = "PRISM_AnimeSkybox_Runtime", hideFlags = HideFlags.HideAndDontSave };
            }
            if (!hasPrevSkybox) { prevSkyboxMat = RenderSettings.skybox; hasPrevSkybox = true; }

            Texture2D pano = value == LightingPreset.Evening ? externalEveningPanorama
                : (value == LightingPreset.Day ? externalDayPanorama : externalNightPanorama);
            if (pano)
            {
                animeSkyboxMat.SetFloat("_UsePanoramaTex", 1f);
                animeSkyboxMat.SetTexture("_PanoramaTex", pano);
                animeSkyboxMat.SetFloat("_PanoramaExposure", value == LightingPreset.NightDark ? 0.85f : 1.0f);
                animeSkyboxMat.SetColor("_PanoramaTint", Color.white);
            }
            else
            {
                animeSkyboxMat.SetFloat("_UsePanoramaTex", 0f);
                switch (value)
                {
                    case LightingPreset.Evening:
                        animeSkyboxMat.SetColor("_ZenithColor", new Color(0.24f, 0.28f, 0.56f));
                        animeSkyboxMat.SetColor("_MidSkyColor", new Color(0.95f, 0.54f, 0.34f));
                        animeSkyboxMat.SetColor("_HorizonColor", new Color(1.00f, 0.80f, 0.48f));
                        animeSkyboxMat.SetColor("_GroundColor", new Color(0.76f, 0.48f, 0.36f));
                        animeSkyboxMat.SetFloat("_HorizonSharpness", 5.2f);
                        animeSkyboxMat.SetVector("_CelestialDir", new Vector4(-0.18f, 0.065f, -0.98f, 0f));
                        animeSkyboxMat.SetColor("_CelestialColor", new Color(1.00f, 0.96f, 0.82f));
                        animeSkyboxMat.SetColor("_CelestialGlowColor", new Color(1.00f, 0.70f, 0.34f));
                        animeSkyboxMat.SetFloat("_CelestialSize", 0.034f);
                        animeSkyboxMat.SetFloat("_CelestialGlowPower", 7.0f);
                        animeSkyboxMat.SetFloat("_CelestialGlowIntensity", 0.65f);
                        animeSkyboxMat.SetFloat("_IsMoon", 0f);
                        animeSkyboxMat.SetColor("_CloudLightColor", new Color(1.00f, 0.84f, 0.60f));
                        animeSkyboxMat.SetColor("_CloudShadowColor", new Color(0.68f, 0.40f, 0.42f));
                        animeSkyboxMat.SetFloat("_CloudCoverage", 0.52f);
                        animeSkyboxMat.SetFloat("_CloudOpacity", 0.90f);
                        animeSkyboxMat.SetFloat("_CloudSoftness", 0.14f);
                        animeSkyboxMat.SetFloat("_CloudScale", 0.92f);
                        animeSkyboxMat.SetVector("_CloudSeed", new Vector4(0.38f, 0.62f, 0f, 0f));
                        animeSkyboxMat.SetFloat("_StarIntensity", 0.08f);
                        break;

                    case LightingPreset.StageLive:
                        animeSkyboxMat.SetColor("_ZenithColor", new Color(0.09f, 0.08f, 0.24f));
                        animeSkyboxMat.SetColor("_MidSkyColor", new Color(0.16f, 0.14f, 0.36f));
                        animeSkyboxMat.SetColor("_HorizonColor", new Color(0.32f, 0.22f, 0.44f));
                        animeSkyboxMat.SetColor("_GroundColor", new Color(0.12f, 0.09f, 0.22f));
                        animeSkyboxMat.SetFloat("_HorizonSharpness", 4.5f);
                        animeSkyboxMat.SetVector("_CelestialDir", new Vector4(-0.35f, 0.42f, -0.84f, 0f));
                        animeSkyboxMat.SetColor("_CelestialColor", new Color(1.00f, 0.96f, 1.00f));
                        animeSkyboxMat.SetColor("_CelestialGlowColor", new Color(0.65f, 0.55f, 0.98f));
                        animeSkyboxMat.SetFloat("_CelestialSize", 0.018f);
                        animeSkyboxMat.SetFloat("_CelestialGlowPower", 10.0f);
                        animeSkyboxMat.SetFloat("_CelestialGlowIntensity", 0.55f);
                        animeSkyboxMat.SetFloat("_IsMoon", 1f);
                        animeSkyboxMat.SetColor("_CloudLightColor", new Color(0.42f, 0.36f, 0.68f));
                        animeSkyboxMat.SetColor("_CloudShadowColor", new Color(0.14f, 0.12f, 0.28f));
                        animeSkyboxMat.SetFloat("_CloudCoverage", 0.35f);
                        animeSkyboxMat.SetFloat("_CloudOpacity", 0.38f);
                        animeSkyboxMat.SetFloat("_CloudSoftness", 0.22f);
                        animeSkyboxMat.SetFloat("_CloudScale", 0.85f);
                        animeSkyboxMat.SetVector("_CloudSeed", new Vector4(0.50f, 0.35f, 0f, 0f));
                        animeSkyboxMat.SetFloat("_StarIntensity", 1.80f);
                        animeSkyboxMat.SetFloat("_StarDensity", 80f);
                        break;

                    case LightingPreset.NightLightsOn:
                    case LightingPreset.NightDark:
                        animeSkyboxMat.SetColor("_ZenithColor", new Color(0.022f, 0.038f, 0.105f));
                        animeSkyboxMat.SetColor("_MidSkyColor", new Color(0.045f, 0.078f, 0.195f));
                        animeSkyboxMat.SetColor("_HorizonColor", new Color(0.095f, 0.155f, 0.305f));
                        animeSkyboxMat.SetColor("_GroundColor", new Color(0.040f, 0.060f, 0.130f));
                        animeSkyboxMat.SetFloat("_HorizonSharpness", 5.5f);
                        // Positioned in the open sky gap between '3' and '8' of the 283 window so full moon has clean clearance.
                        animeSkyboxMat.SetVector("_CelestialDir", new Vector4(0.064f, 0.094f, -0.9935f, 0f));
                        animeSkyboxMat.SetColor("_CelestialColor", new Color(0.95f, 0.96f, 1.00f));
                        animeSkyboxMat.SetColor("_CelestialGlowColor", new Color(0.34f, 0.52f, 0.86f));
                        animeSkyboxMat.SetFloat("_CelestialSize", 0.0235f);
                        animeSkyboxMat.SetFloat("_CelestialGlowPower", 16.0f);
                        animeSkyboxMat.SetFloat("_CelestialGlowIntensity", 0.48f);
                        animeSkyboxMat.SetFloat("_IsMoon", 1f);
                        animeSkyboxMat.SetColor("_CloudLightColor", new Color(0.24f, 0.35f, 0.56f));
                        animeSkyboxMat.SetColor("_CloudShadowColor", new Color(0.06f, 0.10f, 0.21f));
                        animeSkyboxMat.SetFloat("_CloudCoverage", 0.44f);
                        animeSkyboxMat.SetFloat("_CloudOpacity", 0.46f);
                        animeSkyboxMat.SetFloat("_CloudSoftness", 0.18f);
                        animeSkyboxMat.SetFloat("_CloudScale", 0.88f);
                        animeSkyboxMat.SetVector("_CloudSeed", new Vector4(0.68f, 0.28f, 0f, 0f));
                        animeSkyboxMat.SetFloat("_StarIntensity", 2.15f);
                        animeSkyboxMat.SetFloat("_StarDensity", 92f);
                        break;

                    default: // Day
                        animeSkyboxMat.SetColor("_ZenithColor", new Color(0.10f, 0.52f, 0.96f));
                        animeSkyboxMat.SetColor("_MidSkyColor", new Color(0.28f, 0.74f, 0.99f));
                        animeSkyboxMat.SetColor("_HorizonColor", new Color(0.76f, 0.92f, 1.00f));
                        animeSkyboxMat.SetColor("_GroundColor", new Color(0.66f, 0.80f, 0.92f));
                        animeSkyboxMat.SetFloat("_HorizonSharpness", 6.0f);
                        animeSkyboxMat.SetVector("_CelestialDir", new Vector4(-0.28f, 0.34f, -0.90f, 0f));
                        animeSkyboxMat.SetColor("_CelestialColor", new Color(1.00f, 0.99f, 0.94f));
                        animeSkyboxMat.SetColor("_CelestialGlowColor", new Color(0.95f, 0.98f, 1.00f));
                        animeSkyboxMat.SetFloat("_CelestialSize", 0.028f);
                        animeSkyboxMat.SetFloat("_CelestialGlowPower", 12.0f);
                        animeSkyboxMat.SetFloat("_CelestialGlowIntensity", 0.28f);
                        animeSkyboxMat.SetFloat("_IsMoon", 0f);
                        animeSkyboxMat.SetColor("_CloudLightColor", new Color(1.00f, 1.00f, 1.00f));
                        animeSkyboxMat.SetColor("_CloudShadowColor", new Color(0.66f, 0.82f, 0.96f));
                        animeSkyboxMat.SetFloat("_CloudCoverage", 0.54f);
                        animeSkyboxMat.SetFloat("_CloudOpacity", 0.94f);
                        animeSkyboxMat.SetFloat("_CloudSoftness", 0.12f);
                        animeSkyboxMat.SetFloat("_CloudScale", 0.95f);
                        animeSkyboxMat.SetVector("_CloudSeed", new Vector4(0.22f, 0.45f, 0f, 0f));
                        animeSkyboxMat.SetFloat("_StarIntensity", 0.0f);
                        break;
                }
            }
            RenderSettings.skybox = animeSkyboxMat;
        }

        public void SyncOfficeTimeOfDay(LightingPreset value)
        {
            UpdateAnimeSkybox(value);
            var office = FindOfficeRoot();
            if (!office) return;

            // 1. Toggle Office_Sky_Group backdrops vs transparent 283 window lettering
            Transform skyGroup = null;
            foreach (var t in office.GetComponentsInChildren<Transform>(true))
            {
                if (t.name.Equals("Office_Sky_Group", StringComparison.OrdinalIgnoreCase)) { skyGroup = t; break; }
            }
            if (skyGroup)
            {
                string officialGroupName = value == LightingPreset.Evening ? "Sky_Dusk_Group"
                    : ((value == LightingPreset.NightLightsOn || value == LightingPreset.NightDark) ? "Sky_NightFine_Group" : "Sky_ScatteredClouds_Group");
                bool useSkyboxCutout = skyMode != OfficeSkyMode.OfficialOfficeSky;
                string activeGroupName = useSkyboxCutout ? "Sky_ScatteredClouds_Group" : officialGroupName;

                for (int i = 0; i < skyGroup.childCount; i++)
                {
                    var child = skyGroup.GetChild(i);
                    bool keepGroup = child.name.Equals(activeGroupName, StringComparison.OrdinalIgnoreCase);
                    child.gameObject.SetActive(keepGroup);
                    if (!keepGroup) continue;
                    foreach (var mr in child.GetComponentsInChildren<MeshRenderer>(true))
                    {
                        string rn = mr.name.ToLowerInvariant();
                        bool isWindowMoji = rn.Contains("moji") || rn.Contains("window");
                        mr.enabled = !useSkyboxCutout || isWindowMoji;
                    }
                }
            }

            if (!syncOfficeInterior) return;

            // 2. Backup & update 283 office interior materials non-destructively
            Color sunsetPropTint = new Color(0.916f, 0.658f, 0.507f, 1f);
            Color nightDarkInteriorTint = new Color(0.30f, 0.35f, 0.49f, 1f);
            Color nightDarkLampTint = new Color(0.22f, 0.26f, 0.38f, 1f);
            Color nightTreeTint = value == LightingPreset.NightDark ? new Color(0.24f, 0.30f, 0.44f, 1f) : new Color(0.36f, 0.44f, 0.58f, 1f);

            var visited = new HashSet<Material>();
            foreach (var mr in office.GetComponentsInChildren<MeshRenderer>(true))
            {
                foreach (var mat in mr.sharedMaterials)
                {
                    if (!mat || !visited.Add(mat)) continue;
                    string texProp = mat.HasProperty("_BaseMap") ? "_BaseMap" : (mat.HasProperty("_MainTex") ? "_MainTex" : null);
                    string colProp = mat.HasProperty("_BaseColor") ? "_BaseColor" : (mat.HasProperty("_Color") ? "_Color" : null);
                    if (texProp == null && colProp == null) continue;

                    if (!officeMatBackups.TryGetValue(mat, out var bk))
                    {
                        Texture origT = texProp != null ? mat.GetTexture(texProp) : null;
                        Color origC = colProp != null ? mat.GetColor(colProp) : Color.white;
                        bk = new OfficeMatBackup { baseMap = origT, baseColor = origC, origTexName = origT ? origT.name.ToLowerInvariant() : "" };
                        officeMatBackups[mat] = bk;
                    }

                    // Always restore baseline first so transitions between any pair of states stay clean
                    if (texProp != null && bk.baseMap) mat.SetTexture(texProp, bk.baseMap);
                    if (colProp != null) mat.SetColor(colProp, bk.baseColor);

                    string mn = mat.name.ToLowerInvariant();
                    bool isSkyMat = mn.Contains("sky");
                    bool isWindowMojiMat = mn == "m_office_window" || mn.Contains("window_moji");
                    bool isWindowTreeMat = mn.Contains("window_") && !isWindowMojiMat;
                    bool isCeilingLightMat = mn.Contains("_light") && (mn.Contains("living") || mn.Contains("kitchen") || mn.Contains("kicthen"));

                    if (value == LightingPreset.Day || isSkyMat) continue;

                    if (value == LightingPreset.Evening)
                    {
                        Texture2D eveTex = null;
                        if (bk.origTexName == "t_office_living") eveTex = LoadOfficeTimeTexture("t_bgmodel_0012_living.png");
                        else if (bk.origTexName == "t_office_kitchen") eveTex = LoadOfficeTimeTexture("t_bgmodel_0012_kitchen.png");
                        else if (bk.origTexName == "t_office_pdesk") eveTex = LoadOfficeTimeTexture("t_bgmodel_0012_pdesk.png");
                        else if (bk.origTexName == "t_office_living_prop") eveTex = LoadOfficeTimeTexture("t_bgmodel_0012_prop.png");
                        else if (bk.origTexName == "t_office_corridor") eveTex = LoadOfficeTimeTexture("t_bgmodel_0012_corridor.png");
                        else if (bk.origTexName == "ob_10500_flowerpot01") eveTex = LoadOfficeTimeTexture("ob_10500_flowerpot01.png");

                        if (eveTex && texProp != null)
                        {
                            mat.SetTexture(texProp, eveTex);
                        }
                        else if (isWindowTreeMat || isWindowMojiMat)
                        {
                            if (colProp != null)
                                mat.SetColor(colProp, new Color(bk.baseColor.r * 1.0f, bk.baseColor.g * 0.72f, bk.baseColor.b * 0.56f, bk.baseColor.a));
                        }
                        else if (colProp != null)
                        {
                            mat.SetColor(colProp, new Color(bk.baseColor.r * sunsetPropTint.r, bk.baseColor.g * sunsetPropTint.g, bk.baseColor.b * sunsetPropTint.b, bk.baseColor.a));
                        }
                    }
                    else if (value == LightingPreset.NightLightsOn)
                    {
                        // Official 0301 keeps bright indoor lights (Night/Day = 1.000), uses t_office_kitchen_02 for the starry night side window,
                        // and harmonizes outdoor trees & 283 glass with the night sky.
                        if (bk.origTexName == "t_office_kitchen" && texProp != null)
                        {
                            var nightKitchenTex = LoadOfficeTimeTexture("t_office_kitchen_02.png");
                            if (nightKitchenTex) mat.SetTexture(texProp, nightKitchenTex);
                        }
                        if (isWindowTreeMat && colProp != null)
                            mat.SetColor(colProp, new Color(bk.baseColor.r * nightTreeTint.r, bk.baseColor.g * nightTreeTint.g, bk.baseColor.b * nightTreeTint.b, bk.baseColor.a));
                        else if (isWindowMojiMat && colProp != null)
                            mat.SetColor(colProp, new Color(bk.baseColor.r * 0.90f, bk.baseColor.g * 0.92f, bk.baseColor.b * 0.96f, bk.baseColor.a));
                    }
                    else if (value == LightingPreset.StageLive)
                    {
                        if (colProp == null) continue;
                        if (isWindowTreeMat || isWindowMojiMat)
                            mat.SetColor(colProp, new Color(bk.baseColor.r * 0.30f, bk.baseColor.g * 0.27f, bk.baseColor.b * 0.44f, bk.baseColor.a));
                        else
                            mat.SetColor(colProp, new Color(bk.baseColor.r * 0.26f, bk.baseColor.g * 0.23f, bk.baseColor.b * 0.38f, bk.baseColor.a));
                    }
                    else if (value == LightingPreset.NightDark)
                    {
                        if (bk.origTexName == "t_office_kitchen" && texProp != null)
                        {
                            var nightKitchenTex = LoadOfficeTimeTexture("t_office_kitchen_02.png");
                            if (nightKitchenTex) mat.SetTexture(texProp, nightKitchenTex);
                        }
                        if (colProp == null) continue;
                        if (isWindowTreeMat)
                            mat.SetColor(colProp, new Color(bk.baseColor.r * nightTreeTint.r, bk.baseColor.g * nightTreeTint.g, bk.baseColor.b * nightTreeTint.b, bk.baseColor.a));
                        else if (isWindowMojiMat)
                            mat.SetColor(colProp, new Color(bk.baseColor.r * 0.56f, bk.baseColor.g * 0.62f, bk.baseColor.b * 0.78f, bk.baseColor.a));
                        else if (isCeilingLightMat)
                            mat.SetColor(colProp, new Color(bk.baseColor.r * nightDarkLampTint.r, bk.baseColor.g * nightDarkLampTint.g, bk.baseColor.b * nightDarkLampTint.b, bk.baseColor.a));
                        else
                            mat.SetColor(colProp, new Color(bk.baseColor.r * nightDarkInteriorTint.r, bk.baseColor.g * nightDarkInteriorTint.g, bk.baseColor.b * nightDarkInteriorTint.b, bk.baseColor.a));
                    }
                }
            }
        }

        public void RestoreOfficeMaterials()
        {
            foreach (var kv in officeMatBackups)
            {
                var mat = kv.Key;
                if (!mat) continue;
                var bk = kv.Value;
                string texProp = mat.HasProperty("_BaseMap") ? "_BaseMap" : (mat.HasProperty("_MainTex") ? "_MainTex" : null);
                string colProp = mat.HasProperty("_BaseColor") ? "_BaseColor" : (mat.HasProperty("_Color") ? "_Color" : null);
                if (texProp != null && bk.baseMap) mat.SetTexture(texProp, bk.baseMap);
                if (colProp != null) mat.SetColor(colProp, bk.baseColor);
            }
            officeMatBackups.Clear();
            if (hasPrevSkybox)
            {
                RenderSettings.skybox = prevSkyboxMat;
                hasPrevSkybox = false;
            }
        }

        static void DestroyRuntimeObject(UnityEngine.Object obj)
        {
            if (!obj) return;
            if (Application.isPlaying) Destroy(obj); else DestroyImmediate(obj);
        }
        void Publish(Camera camera = null)
        {
            if (appliedPreset != preset || appliedSkyMode != skyMode) SetPreset(preset);
            if (headsDirty)
            {
                headBuffer.SetData(heads);
                Shader.SetGlobalBuffer("_AngelRingBuffer",headBuffer);
                Shader.SetGlobalVectorArray("_PrismPlaneReference",planeReference);
                Shader.SetGlobalVectorArray("_PrismPlanePoint",planePoint);
                Shader.SetGlobalVectorArray("_PrismPlaneNormal",planeNormal);
                Shader.SetGlobalVectorArray("_PrismPlaneCameraDir",planeCameraDir);
                headsDirty = false;
            }
            if (dataDirty)
            {
                Shader.SetGlobalVectorArray("_PersonalLightBuffer",personal);
                Shader.SetGlobalVectorArray("_OutlineAdjustBuffer",outlineAdjustBuf);
                Shader.SetGlobalVectorArray("_OutlineColorAddBuffer",outlineColorAddBuf);
                Shader.SetGlobalVectorArray("_EyeParameterBuffer",eyeParamBuf);
                Shader.SetGlobalFloatArray("_DitherStrengthBuffer",dither);
                Shader.SetGlobalFloatArray("_ScaleZBuffer",scaleZ);
                Shader.SetGlobalFloatArray("_HighlightShakingBuffer",shaking);
                dataDirty = false;
            }
            float near = camera ? camera.nearClipPlane : 0.01f;
            float far = camera ? camera.farClipPlane : 150f;
            bool parity = officialParityMode;
            // Exact official PRISM.Rendering.RenderManager._onUpdateLdrOrHdr (GameAssembly.dll 0x523E850):
            // _CameraClipBias = (near * far) / (far - near) * (usesReversedZBuffer ? -1 : 1)
            float officialClipBias = (near * far) / Mathf.Max(far - near, 1e-4f);
            float scaledBias = parity ? officialClipBias : (near * cameraClipBias);
            Shader.SetGlobalFloat("_PrismGlobalsReady",1);
            Shader.SetGlobalFloat("_PrismOfficialParity", parity ? 1f : 0f);
            // Allow opt-in visual enhancements (eyelid shadow, nose soften, stocking sheer) to be toggled explicitly
            // without losing official _CameraClipBias / AngelRing / OutlineController / Eyebrow parity.
            Shader.SetGlobalFloat("_PrismEnableEyelidShadow", enableEyelidShadow ? 1f : 0f);
            Shader.SetGlobalFloat("_PrismEnableNoseSoften", enableOverheadNoseSoften ? 1f : 0f);
            Shader.SetGlobalFloat("_PrismEnableClothPushback", enableClothOutlinePushback ? 1f : 0f);
            Shader.SetGlobalFloat("_PrismEnableCloseOutlineDamp", (!parity && enableCloseOutlineDamp) ? 1f : 0f);
            Shader.SetGlobalFloat("_PrismEnableAngelRingBoost", enableAngelRingDarkBoost ? 1f : 0f);
            Shader.SetGlobalFloat("_PrismEnableStockingSheer", enableStockingSheer ? 1f : 0f);
            Shader.SetGlobalFloat("_PrismHairFallbackNdotL", hairFallbackNdotL ? 1f : 0f);
            Shader.SetGlobalFloat("_PrismMatteIndirectSuppress", suppressMatteIndirectBlowout ? Mathf.Clamp01(matteIndirectSuppress) : 0f);
            Shader.SetGlobalFloat("_GlobalMonochrome",monochrome);
            Shader.SetGlobalVector("_GlobalMipBias", new Vector4(parity ? 0f : globalMipBias, 0f, 0f, 0f));
            Shader.SetGlobalFloat("_CameraClipBias",SystemInfo.usesReversedZBuffer ? -scaledBias : scaledBias);
            // Official 1,862/1,862 CharacterLighting serialized values: 0.45 / 0.05 (optional diffuseBlurOverride softens self-shadow stairsteps)
            Shader.SetGlobalFloat("_DiffuseBorder", parity ? 0.45f : 0.43f);
            float effectiveDiffuseBlur = diffuseBlurOverride > 0.001f ? diffuseBlurOverride : (parity ? 0.05f : 0.085f);
            Shader.SetGlobalFloat("_DiffuseBlur", effectiveDiffuseBlur);
            // Compute exact official SelfShadow light direction (camera-relative 30deg/10deg unless main-light mode).
            Vector3 activeShadowL = ComputeSelfShadowLightDirection(camera);
            Shader.SetGlobalVector("_PrismSelfShadowLightDirection", activeShadowL);
            Shader.SetGlobalFloat("_PrismSelfShadowUseNdotLFix", terminatorFix ? 1f : 0f);

            bool rimActive = depthOffsetRim && rimMode != RimEnvironmentMode.Off && rimIntensity > 0.001f;
            Shader.SetGlobalFloat("_PrismRimEnabled", rimActive ? rimIntensity : 0f);
            Color effectiveRimCol = rimActive ? (globalRimColor * rimIntensity) : Color.clear;
            Shader.SetGlobalVector("_PrismGlobalRimColor", effectiveRimCol);
            Shader.SetGlobalFloat("_PrismRimMinJump", rimMode == RimEnvironmentMode.TightInterior ? tightSpaceMinDepthJump : 0f);
            Shader.SetGlobalFloat("_PrismRimSkinScale", rimMode == RimEnvironmentMode.TightInterior ? tightSpaceSkinRimScale : 1f);
            Shader.SetGlobalFloat("_PrismRimAllowFallback", allowDepthlessRimFallback ? 1f : 0f);
            Shader.SetGlobalFloat("_RimWidth",rimWidth);
            Shader.SetGlobalFloat("_RimSpread",rimSpread);
            Shader.SetGlobalFloat("_RimFeather",rimFeather);
            Shader.SetGlobalFloat("_RimBlur",rimBlur);
            Shader.SetGlobalFloat("_RimPower",rimPower);
            Shader.SetGlobalFloat("_RimIntensity",rimFresnelIntensity);
            Shader.SetGlobalFloat("_RimBorder",rimBorder);
            Shader.SetGlobalFloat("_RimDiffuseRate",rimDiffuseRate);
            Shader.SetGlobalVector("_RimLightDirection",rimDirection.sqrMagnitude > 1e-4f ? rimDirection.normalized : Vector3.up);
            // 4K Phong Tessellation is a pure geometry smoothing switch decoupled from official shading parity.
            bool tessActive = enablePhongTessellation;
            Shader.SetGlobalFloat("_PrismTessGlobalEnable", tessActive ? 1f : 0f);
            Shader.SetGlobalFloat("_PrismTessMinDist", tessMinDist);
            Shader.SetGlobalFloat("_PrismTessMaxDist", tessMaxDist);
            if (rimActive && rimShaderMode == RimShaderMode.DepthOffset)
            {
                Shader.EnableKeyword("ENABLE_DEPTH_OFFSET_RIM_LIGHT");
                Shader.DisableKeyword("ENABLE_TOON_RIM_LIGHT");
            }
            else if (rimActive && rimShaderMode == RimShaderMode.ToonRim)
            {
                Shader.DisableKeyword("ENABLE_DEPTH_OFFSET_RIM_LIGHT");
                Shader.EnableKeyword("ENABLE_TOON_RIM_LIGHT");
            }
            else
            {
                Shader.DisableKeyword("ENABLE_DEPTH_OFFSET_RIM_LIGHT");
                Shader.DisableKeyword("ENABLE_TOON_RIM_LIGHT");
            }
            if (enableEmissiveColor)
                Shader.EnableKeyword("ENABLE_EMISSIVE_COLOR");
            else
                Shader.DisableKeyword("ENABLE_EMISSIVE_COLOR");
        }

        int ComputeTessHash()
        {
            unchecked
            {
                int h = enablePhongTessellation ? 17 : 31;
                h = h * 31 + Mathf.RoundToInt(bodySkinTessFactor * 1000f);
                h = h * 31 + Mathf.RoundToInt(bodySkinPhongShape * 1000f);
                h = h * 31 + Mathf.RoundToInt(dressTessFactor * 1000f);
                h = h * 31 + Mathf.RoundToInt(dressPhongShape * 1000f);
                h = h * 31 + Mathf.RoundToInt(hairTessFactor * 1000f);
                h = h * 31 + Mathf.RoundToInt(hairPhongShape * 1000f);
                h = h * 31 + (enableSheerClothTessellation ? 7 : 13);
                h = h * 31 + Mathf.RoundToInt(sheerClothTessFactor * 1000f);
                h = h * 31 + Mathf.RoundToInt(sheerClothPhongShape * 1000f);
                return h;
            }
        }

        public string ResolveTessProfile(Renderer part, Material mat, out float tessFactor, out float phongShape)
        {
            tessFactor = 1f;
            phongShape = 0f;
            if (!enablePhongTessellation || !mat || !mat.shader) return "off";
            string shaderName = mat.shader.name;
            bool isOutline = shaderName == "PRISM/CharacterOutline";
            bool isHair = shaderName == "PRISM/Hair";
            if (!isOutline && !isHair) return "off";

            string mn = mat.name != null ? mat.name.ToLowerInvariant() : "";
            string rn = part && part.name != null ? part.name.ToLowerInvariant() : "";

            // Strict face/head-feature protection: m_face, brows, lashes, mouth, eyes, glasses stay strictly OFF.
            if (mn.Contains("face") || rn.Contains("face") ||
                mn.Contains("brow") || rn.Contains("brow") ||
                mn.Contains("lash") || rn.Contains("lash") ||
                mn.Contains("mouth") || rn.Contains("mouth") ||
                mn.Contains("teeth") || rn.Contains("teeth") ||
                mn.Contains("tongue") || rn.Contains("tongue") ||
                mn.Contains("eye") || rn.Contains("eye") ||
                mn.Contains("cheek") || rn.Contains("cheek") ||
                mn.Contains("glass") || rn.Contains("glass") ||
                mn.Contains("lens") || rn.Contains("lens") ||
                mn.Contains("hairshadow") || rn.Contains("hairshadow") ||
                (mat.HasProperty("_PrismBrow") && mat.GetFloat("_PrismBrow") > 0.5f))
            {
                return "face_off";
            }

            if (isHair)
            {
                tessFactor = Mathf.Clamp(hairTessFactor, 1f, 6f);
                phongShape = Mathf.Clamp01(hairPhongShape);
                return tessFactor > 1.001f ? "hair_on" : "hair_off";
            }

            if (mat.HasProperty("_ShadeOn") && mat.GetFloat("_ShadeOn") < 0.5f)
            {
                return "flat_off";
            }

            // Tiny rigid accessories (earrings, hairclips) stay crisp without Phong puffing.
            if (mn.Contains("earring") || rn.Contains("earring") ||
                mn.Contains("hairclip") || rn.Contains("hairclip") ||
                mn.Contains("pierce") || rn.Contains("pierce"))
            {
                return "acce_off";
            }

            // Double-sided (_Cull==0), alpha-cutout (_UseAlphaClip==1), or transparent (_BlendDstFactor>0)
            // puff sleeves, tulle skirts & lace frills: optionally apply gentle Phong smoothing (paired with outline
            // AlphaCut + hemisphere tangent guard + cloth outline pushback) instead of hard-skipping them.
            bool isDoubleSided = mat.HasProperty("_Cull") && mat.GetFloat("_Cull") < 0.5f;
            bool isAlphaCutOrBlend = (mat.HasProperty("_UseAlphaClip") && mat.GetFloat("_UseAlphaClip") > 0.5f)
                || (mat.HasProperty("_BlendDstFactor") && mat.GetFloat("_BlendDstFactor") > 0.5f);
            if (isDoubleSided || isAlphaCutOrBlend)
            {
                if (!enableSheerClothTessellation) return "thin_off";
                tessFactor = Mathf.Clamp(sheerClothTessFactor, 1f, 6f);
                phongShape = Mathf.Clamp01(sheerClothPhongShape);
                return tessFactor > 1.001f ? "sheer_cloth" : "thin_off";
            }

            // Body skin (legs, knees, arms, shoulders, painted tights on *_skin_*): priority smoothing.
            if (mn.Contains("_skin_") || mn.Contains("bodyskin") || mn.Contains("body_skin") ||
                rn.Contains("bodyskin") || rn.Contains("body_skin") ||
                (mat.HasProperty("_StockingSheer") && mat.GetFloat("_StockingSheer") > 0.5f))
            {
                tessFactor = Mathf.Clamp(bodySkinTessFactor, 1f, 6f);
                phongShape = Mathf.Clamp01(bodySkinPhongShape);
                return "bodyskin";
            }

            // Remaining PRISM/CharacterOutline costume meshes (skirts, sleeves, ribbons, shoes).
            tessFactor = Mathf.Clamp(dressTessFactor, 1f, 6f);
            phongShape = Mathf.Clamp01(dressPhongShape);
            return "dress";
        }

        public void ApplyTessellationToAllOwners()
        {
            appliedTessHash = ComputeTessHash();
            Shader.SetGlobalFloat("_PrismTessGlobalEnable", enablePhongTessellation ? 1f : 0f);
            Shader.SetGlobalFloat("_PrismTessMinDist", tessMinDist);
            Shader.SetGlobalFloat("_PrismTessMaxDist", tessMaxDist);
            foreach (var owner in owners)
                if (owner) owner.RefreshSlotProperties();
        }

        Vector3 ComputeSelfShadowLightDirection(Camera camera)
        {
            // Exact official PRISM.Rendering.PrismShadowMapPass (GameAssembly.dll 0x523273C..0x523285C):
            // When useMainLightAsCastShadowDirection == false (default), build a camera-relative shadow view
            // tilted by (verticalShadowAngle=30, horizontalShadowAngle=10) so self-shadow & hair shading
            // keep consistent upper-side depth from every camera angle while main Toon light stays overhead.
            if (!useMainLightAsCastShadowDirection && camera)
            {
                Quaternion q = Quaternion.Euler(verticalShadowAngle, horizontalShadowAngle, 0f);
                Matrix4x4 shadowView = Matrix4x4.Rotate(q) * camera.worldToCameraMatrix;
                Vector3 dir = shadowView.inverse.MultiplyVector(Vector3.forward);
                if (dir.sqrMagnitude > 1e-6f) return dir.normalized;
            }
            return (mainLight ? -mainLight.transform.forward : GetActiveLightDirection()).normalized;
        }

        void BeforeCamera(ScriptableRenderContext context, Camera camera)
        {
            if (camera)
            {
                float tanHalfFov = Mathf.Tan(camera.fieldOfView * 0.5f * Mathf.Deg2Rad);
                Vector3 negCamForward = -camera.transform.forward;
                for (int i = 0; i < Capacity; i++)
                {
                    if (!owners[i]) continue;
                    Vector3 headPos = new Vector3(heads[i].radiusCenter.y, heads[i].radiusCenter.z, heads[i].radiusCenter.w);
                    Vector3 basePos = owners[i].head ? owners[i].head.position : headPos;
                    float dist = Vector3.Distance(basePos, camera.transform.position);
                    // Official CharacterShaderManager..cctor leaves _ScaleZBuffer at 0.0f by default
                    // (selecting the clean thin green channel of _OutlineTex).
                    float nextScaleZ = officialParityMode
                        ? 0f
                        : Mathf.Clamp01(0.22f / Mathf.Max(dist * tanHalfFov, 0.05f));
                    if (Mathf.Abs(scaleZ[i] - nextScaleZ) > 0.001f)
                    {
                        scaleZ[i] = nextScaleZ;
                        dataDirty = true;
                    }
                    // Exact official PRISM.OutlineController.CalculateAdjustValue (GameAssembly.dll 0x4C2CA10)
                    // + CharacterShaderManager.SetOutlineAdjust (0x5222230):
                    //   s = dist * tan(fov * 0.5 * Deg2Rad) * 5.0
                    //   adj = Lerp(1.0, s, Clamp01(outlineResizeRate)) * outlineAdjust
                    //   buffer[i] = (adj, Max(0, adj - 1), 0, 0)
                    float s = dist * tanHalfFov * 5.0f;
                    float nextAdjX = Mathf.Lerp(1.0f, s, Mathf.Clamp01(outlineResizeRate)) * outlineAdjust;
                    float nextAdjY = Mathf.Max(0.0f, nextAdjX - 1.0f);
                    if (Mathf.Abs(outlineAdjustBuf[i].x - nextAdjX) > 0.001f || Mathf.Abs(outlineAdjustBuf[i].y - nextAdjY) > 0.005f)
                    {
                        outlineAdjustBuf[i] = new Vector4(nextAdjX, nextAdjY, 0f, 0f);
                        dataDirty = true;
                    }
                    // Exact official PRISM.HairZBiasController (GameAssembly.dll 0x4C29AF0): cameraDir = -camera.transform.forward.
                    if ((new Vector3(planeCameraDir[i].x, planeCameraDir[i].y, planeCameraDir[i].z) - negCamForward).sqrMagnitude > 1e-6f)
                    {
                        planeCameraDir[i] = negCamForward;
                        headsDirty = true;
                    }
                    // Exact official PRISM.AngelRingController.CalculateRingMatrix (GameAssembly.dll 0x4C18B50)
                    // adapted to our upright Head bone (headDir = head.up instead of Maya ATAMA -X):
                    if (owners[i].head)
                    {
                        Vector3 localOffset = owners[i].headCenterOffset + (officialParityMode ? officialHairCenterNudge : Vector3.zero);
                        Vector3 baseCenter = owners[i].head.TransformPoint(localOffset);
                        Vector3 viewDir = (owners[i].head.position - camera.transform.position).normalized;
                        Vector3 headDir = owners[i].head.up.normalized;
                        Vector3 viewXZ = new Vector3(viewDir.x, 0f, viewDir.z);
                        if (viewXZ.sqrMagnitude > 1e-6f)
                        {
                            Vector3 cross = Vector3.Cross(viewXZ, headDir);
                            float absHeadY = Mathf.Abs(headDir.y);
                            float angle = Vector3.Angle(-Vector3.forward, viewXZ);
                            float sign = (0f > -viewDir.x) ? -1f : 1f;
                            angle *= sign;
                            angle += -180f; // official default left == false
                            Quaternion q1 = Quaternion.AngleAxis(-angle - 90f, Vector3.up);
                            Quaternion q2 = Quaternion.AngleAxis(owners[i].tiltTopRate * -90f * absHeadY, cross);
                            Quaternion q3 = Quaternion.FromToRotation(headDir, Vector3.up);
                            // Exact ASM order from GameAssembly.dll 0x4C18E5C..0x4C19075: (q1 * q2) * q3
                            // (q3 aligns headDir->+Y, q2 tilts +Y toward camera along cross, q1 aligns HairRingB +Z bright wing to left/right).
                            Matrix4x4 ringRot = Matrix4x4.TRS(Vector3.zero, (q1 * q2) * q3, Vector3.one);
                            heads[i].row0 = ringRot.GetColumn(0);
                            heads[i].row1 = ringRot.GetColumn(1);
                            heads[i].row2 = ringRot.GetColumn(2);
                            float headWorldScale = Mathf.Abs(owners[i].head.lossyScale.y);
                            // Official AngelRingController..ctor default sphereRadius=0.12 (0x3DF5C28F); replace old generic 0.14
                            float effRadius = (officialParityMode && owners[i].radius >= 0.135f) ? officialDefaultHairRadius : owners[i].radius;
                            heads[i].radiusCenter = new Vector4(effRadius * headWorldScale, baseCenter.x, baseCenter.y, baseCenter.z);
                            headsDirty = true;
                        }
                    }
                }
            }
            UpdatePostProcessing(camera);
            int tessHash = ComputeTessHash();
            if (tessHash != appliedTessHash) ApplyTessellationToAllOwners();
            Publish(camera);
            var casterBounds = new List<Bounds>();
            if (selfShadows)
            {
                foreach (var owner in owners)
                {
                    if (!owner) continue;
                    foreach (var r in owner.Casters)
                    {
                        if (!r || !r.enabled || !r.gameObject.activeInHierarchy) continue;
                        casterBounds.Add(r.bounds);
                    }
                }
            }
            if (casterBounds.Count == 0) { Shader.DisableKeyword("_PRISM_RECEIVE_SELF_SHADOW"); return; }
            int size = Mathf.Clamp(Mathf.NextPowerOfTwo(shadowResolution),128,4096);
            if (!shadowMap || shadowMap.width != size)
            {
                ReleaseMap();
                shadowMap = new RenderTexture(size,size,24,RenderTextureFormat.Shadowmap)
                { name="PRISM character shadows", filterMode=FilterMode.Bilinear, wrapMode=TextureWrapMode.Clamp,
                  hideFlags=HideFlags.HideAndDontSave };
                if (!shadowMap.Create()) { ReleaseMap(); Shader.DisableKeyword("_PRISM_RECEIVE_SELF_SHADOW"); return; }
            }
            Vector3 l = ComputeSelfShadowLightDirection(camera);
            // Tight shadow-view-space AABB fit (matches official PrismShadowMapPass, maximizes texel density on multi-character shots).
            Quaternion rotation = Quaternion.LookRotation(-l, Mathf.Abs(l.y)>0.99f ? Vector3.forward : Vector3.up);
            Matrix4x4 baseRotInv = Matrix4x4.Rotate(Quaternion.Inverse(rotation));
            Vector3 lsMin = new Vector3(float.MaxValue, float.MaxValue, float.MaxValue);
            Vector3 lsMax = new Vector3(float.MinValue, float.MinValue, float.MinValue);
            foreach (var b in casterBounds)
            {
                Vector3 c = b.center, e = b.extents;
                for (int sx = -1; sx <= 1; sx += 2)
                for (int sy = -1; sy <= 1; sy += 2)
                for (int sz = -1; sz <= 1; sz += 2)
                {
                    Vector3 pt = baseRotInv.MultiplyPoint3x4(new Vector3(c.x + sx * e.x, c.y + sy * e.y, c.z + sz * e.z));
                    lsMin = Vector3.Min(lsMin, pt);
                    lsMax = Vector3.Max(lsMax, pt);
                }
            }
            Vector3 lsCenter = 0.5f * (lsMin + lsMax);
            float halfW = Mathf.Max(0.05f, 0.5f * (lsMax.x - lsMin.x));
            float halfH = Mathf.Max(0.05f, 0.5f * (lsMax.y - lsMin.y));
            float halfXY = Mathf.Max(halfW, halfH) * (1f + 12f / size);
            float depthSpan = Mathf.Max(0.2f, (lsMax.z - lsMin.z) + 0.25f);
            Vector3 camWorldCenter = Matrix4x4.Rotate(rotation).MultiplyPoint3x4(new Vector3(lsCenter.x, lsCenter.y, lsMin.z - 0.10f));
            Matrix4x4 view = Matrix4x4.Scale(new Vector3(1,1,-1)) *
                Matrix4x4.TRS(camWorldCenter, rotation, Vector3.one).inverse;
            Matrix4x4 proj = Matrix4x4.Ortho(-halfXY, halfXY, -halfXY, halfXY, 0.01f, depthSpan);
            Matrix4x4 vp = GL.GetGPUProjectionMatrix(proj,true) * view;
            // Exact official PRISM.Rendering.PrismShadowMapPass texel-scaled biases (GameAssembly.dll 0x523344B..0x5233755):
            // texelSizeWS = (2.0 / proj.m00) / shadowMapSize  (== (2 * extent) / size)
            float texelSizeWS = (2.0f / Mathf.Max(proj.m00, 1e-5f)) / size;
            float recDepthBias = officialParityMode ? (shadowDepthBiasTexels * texelSizeWS) : receiverDepthBias;
            float recNormalBias = officialParityMode ? (shadowNormalBiasTexels * texelSizeWS) : receiverNormalBias;
            float resharpenEdge = officialParityMode
                ? (0.5f - 0.45f * Mathf.Clamp01(shadowResharpenStrength))
                : shadowEdge;
            bool resharpenOn = officialParityMode ? useSoftShadowResharpen : (shadowEdge > 0f);
            var cmd = CommandBufferPool.Get("PRISM self-shadow");
            try
            {
                cmd.SetGlobalMatrix("_PrismSelfShadowWorldToClip",vp);
                cmd.SetRenderTarget(shadowMap);
                cmd.ClearRenderTarget(true,false,Color.clear);
                foreach (var owner in owners) if (owner) owner.DrawCasters(cmd);
                cmd.SetGlobalTexture("_PrismCharSelfShadowMapRT",shadowMap);
                var shadowParam = new Vector4(1f/size,1f/size,size,size);
                cmd.SetGlobalVector("_PrismCharSelfShadowMapRT_TexelSize", shadowParam);
                cmd.SetGlobalVector("_PrismSelfShadowParam", shadowParam);
                cmd.SetGlobalVector("_PrismSelfShadowLightDirection",l);
                cmd.SetGlobalFloat("_PrismSelfShadowRange",shadowRange);
                cmd.SetGlobalFloat("_PrismSelfShadowUseNdotLFix",terminatorFix ? 1 : 0);
                cmd.SetGlobalFloat("_PrismGlobalSelfShadowReceiverDepthBias",recDepthBias);
                cmd.SetGlobalFloat("_PrismGlobalSelfShadowReceiverNormalBias",recNormalBias);
                cmd.SetGlobalVector("_PrismSelfShadowSoftShadowParam",new Vector4(shadowFilter,resharpenOn ? 1f : 0f,resharpenEdge,0f));
                context.ExecuteCommandBuffer(cmd);
                Shader.EnableKeyword("_PRISM_RECEIVE_SELF_SHADOW");
            }
            finally { CommandBufferPool.Release(cmd); }
        }
        void ReleaseMap()
        {
            if (!shadowMap) return;
            shadowMap.Release();
            if (Application.isPlaying) Destroy(shadowMap); else DestroyImmediate(shadowMap);
            shadowMap = null;
        }
        void OnDisable()
        {
            if (Active != this) return;
            RenderPipelineManager.beginCameraRendering -= BeforeCamera;
            Shader.DisableKeyword("_PRISM_RECEIVE_SELF_SHADOW");
            Shader.DisableKeyword("ENABLE_DEPTH_OFFSET_RIM_LIGHT");
            Shader.SetGlobalFloat("_PrismGlobalsReady",0);
            Shader.SetGlobalFloat("_PrismTessGlobalEnable",0);
            headBuffer?.Release();
            headBuffer = null;
            Shader.SetGlobalInt("_WarpCubeCount",0);
            warpBuffer?.Release(); warpBuffer=null;
            ReleaseMap();
            RestoreOfficeMaterials();
            foreach (var tex in eveningTexCache.Values) DestroyRuntimeObject(tex);
            eveningTexCache.Clear();
            DestroyRuntimeObject(animeSkyboxMat);
            animeSkyboxMat = null;
            DestroyRuntimeObject(postProfile); postProfile = null;
            DestroyRuntimeObject(postVolumeGo); postVolumeGo = null;
            postVolume = null; postDof = null; postBloom = null;
            Array.Clear(owners,0,Capacity);
            Active = null;
        }
    }

    // The concrete, serializable component is PrismExpressionAndMouthDriver. Inheriting
    // this behaviour keeps a single MonoScript identity per physical source file.
    public abstract class AngelRingUpdater : MonoBehaviour
    {
        public Transform head;
        public Vector3 headLocalForward=Vector3.forward;
        public Vector3 headCenterOffset=new Vector3(0f,0.092f,-0.012f);
        public Vector3 headPlaneOffset=new Vector3(0,-0.08242f,-0.00117f);
        public Vector3 headPlaneNormal=new Vector3(0,0.11326f,0.99356f);
        [Min(0)] public float radius = 0.14f;
        [Range(0,0.95f)] public float tiltTopRate = 0.3f;
        [Range(0,27)] public int preferredSlot;
        public int CharacterSlot { get; private set; } = -1;
        bool appliedRim;
        PrismCharacterGlobalManager manager;
        protected Renderer[] parts = Array.Empty<Renderer>();
        internal readonly List<Renderer> Casters = new List<Renderer>();
        readonly List<(Renderer renderer, Material material, int submesh, int pass)> draws = new List<(Renderer,Material,int,int)>();
        protected MaterialPropertyBlock block;
        protected virtual void OnEnable() => RefreshParts();
        public virtual void RefreshParts()
        {
            block ??= new MaterialPropertyBlock();
            parts = GetComponentsInChildren<Renderer>(true);
            Casters.Clear();
            draws.Clear();
            foreach (var part in parts)
            {
                var materials = part.sharedMaterials;
                for (int i=0;i<materials.Length;i++)
                {
                    var mat = materials[i];
                    if (!mat) continue;
                    int pass = mat.FindPass("PrismSelfShadowCaster");
                    if (pass < 0 || mat.renderQueue > 2001) continue;
                    if (!Casters.Contains(part)) Casters.Add(part);
                    draws.Add((part,mat,i,pass));
                }
            }
            AssignSlot();
        }
        internal void RefreshSlotProperties() => AssignSlot();
        void AssignSlot()
        {
            if (manager != PrismCharacterGlobalManager.Active || !manager || !manager.Owns(this,CharacterSlot))
            {
                if (manager) manager.Release(this);
                manager = PrismCharacterGlobalManager.Active;
                CharacterSlot = manager ? manager.Claim(this,preferredSlot) : -1;
            }
            if (CharacterSlot < 0) return;
            appliedRim = manager.depthOffsetRim && manager.rimMode != PrismCharacterGlobalManager.RimEnvironmentMode.Off;
            foreach (var part in parts)
            {
                if (!part) continue;
                var materials=part.sharedMaterials;
                for (int i=0;i<materials.Length;i++)
                {
                    var mat = materials[i];
                    part.GetPropertyBlock(block,i);
                    block.SetFloat("_CharacterIndex",CharacterSlot);
                    string mn = mat && mat.name != null ? mat.name.ToLowerInvariant() : "";
                    bool isFaceMat = !mn.Contains("faceline") && (mn == "m_face" || mn.StartsWith("m_face_"));
                    bool isSkinMat = mn.Contains("_skin_") || mn.Contains("bodyskin");
                    block.SetFloat("_PrismIsFace", isFaceMat ? 1f : 0f);
                    block.SetFloat("_PrismIsSkin", isSkinMat ? 1f : 0f);
                    if (mat && mat.HasProperty("_RimColor"))
                        block.SetColor("_RimColor",appliedRim ? mat.GetColor("_RimColor") : Color.clear);
                    // Non-destructively undo legacy dark-hair 0.76 AngelRing dimming & warm-brown DarkColor override in official parity mode.
                    bool isHairShader = mat && mat.shader && (mat.shader.name == "PRISM/Hair" || mat.shader.name == "PRISM/HairBloom");
                    if (manager.officialParityMode && manager.restoreOfficialHairRingColor && isHairShader)
                    {
                        if (mat.HasProperty("_AngelRingColor"))
                        {
                            Color arc = mat.GetColor("_AngelRingColor");
                            if (Mathf.Abs(arc.r - 0.76f) < 0.015f && Mathf.Abs(arc.g - 0.76f) < 0.015f && Mathf.Abs(arc.b - 0.76f) < 0.015f)
                                block.SetColor("_AngelRingColor", Color.white);
                        }
                        if (mat.HasProperty("_DarkColor"))
                        {
                            Color dc = mat.GetColor("_DarkColor");
                            if (Mathf.Abs(dc.r - 0.422f) < 0.01f && Mathf.Abs(dc.g - 0.29f) < 0.01f && Mathf.Abs(dc.b - 0.276f) < 0.01f)
                                block.SetColor("_DarkColor", new Color(0.5f, 0.5f, 0.5f, 1f));
                        }
                    }
                    if (mat && mat.HasProperty("_TessFactor"))
                    {
                        manager.ResolveTessProfile(part, mat, out float tf, out float ps);
                        block.SetFloat("_TessFactor", tf);
                        block.SetFloat("_PhongShape", ps);
                    }
                    part.SetPropertyBlock(block,i);
                }
            }
        }
        internal void DrawCasters(CommandBuffer cmd)
        {
            foreach (var d in draws)
                if (d.renderer && d.renderer.enabled && d.renderer.gameObject.activeInHierarchy)
                    cmd.DrawRenderer(d.renderer,d.material,d.submesh,d.pass);
        }
        protected virtual void LateUpdate()
        {
            bool curRim = manager && manager.depthOffsetRim && manager.rimMode != PrismCharacterGlobalManager.RimEnvironmentMode.Off;
            if (manager != PrismCharacterGlobalManager.Active || !manager || !manager.Owns(this,CharacterSlot) ||
                appliedRim != curRim) AssignSlot();
            if (head && manager && CharacterSlot >= 0) manager.SetHead(CharacterSlot,head,headCenterOffset,radius,headLocalForward);
        }
        protected virtual void OnDisable()
        {
            if (manager) manager.Release(this);
            CharacterSlot = -1;
            manager = null;
        }
    }
}
