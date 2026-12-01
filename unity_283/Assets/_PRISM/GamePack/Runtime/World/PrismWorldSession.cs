using System;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using static Prism283.PrismCharacterGlobalManager;

namespace Prism283.GamePack
{
    public enum PrismFrameRateMode
    {
        Fps60 = 60,
        Fps120 = 120,
        Unlimited = 0
    }

    /// <summary>
    /// Playable 283 World v0.1 runtime session controller.
    /// Owns CatalogStore, BundleVault, WardrobeController, IconCache, PresetManager, and PhotoShutter;
    /// coordinates location anchors, actor offsets, dual-mode camera, four-state environment lighting,
    /// frame-rate cap, and 4K photo output.
    /// </summary>
    public sealed class PrismWorldSession : MonoBehaviour
    {
        public int initialCharacterId = 18;
        public string initialAnchorId = "office_center_stand";
        public int iconCacheCapacity = 48;
        public bool autoInitializeOnStart = true;

        public PrismWorldLocationRegistry locationRegistry;
        public PrismWorldEnvironmentController environmentController;
        public PrismCameraController cameraController;
        public PrismCharacterGlobalManager globalManager;
        public Camera mainCamera;

        public PrismCatalogStore Catalog { get; private set; }
        public PrismBundleVault Vault { get; private set; }
        public PrismWardrobeController Wardrobe { get; private set; }
        public PrismIconCache Icons { get; private set; }
        public PrismPresetManager Presets { get; private set; }
        public PrismPhotoShutter Shutter { get; private set; }
        public PrismBgmPlayer Bgm { get; private set; }
        public PrismRuntimeActor Actor => Wardrobe?.Actor;
        public bool IsInitialized { get; private set; }
        public PrismFrameRateMode FrameRateMode { get; private set; } = PrismFrameRateMode.Fps60;
        public float RealTimeRenderScale { get; private set; } = 1.5f;
        public bool IsFullscreen => Screen.fullScreenMode != FullScreenMode.Windowed;
        public bool OverheadWiresVisible => !environmentController || environmentController.OverheadWiresVisible;

        public float ActorOffsetX { get; private set; }
        public float ActorOffsetZ { get; private set; }
        public float ActorOffsetYaw { get; private set; }
        public string CustomAlbumDirectory { get; set; }
        public string CustomPresetDirectory { get; set; }

        public event Action OnStateChanged;
        public event Action<string, bool> OnPhotoCaptured;

        Transform actorContainer;
        int savedWindowWidth = 1600;
        int savedWindowHeight = 900;
        bool disposed;

        void Start()
        {
            if (autoInitializeOnStart && !IsInitialized)
                InitializeSession();
        }

        public void InitializeSession(string presetDirectory = null, string albumDirectory = null)
        {
            if (IsInitialized) return;
            if (!locationRegistry) locationRegistry = FindFirstObjectByType<PrismWorldLocationRegistry>();
            if (!environmentController) environmentController = FindFirstObjectByType<PrismWorldEnvironmentController>();
            if (!globalManager) globalManager = FindFirstObjectByType<PrismCharacterGlobalManager>();
            if (!mainCamera) mainCamera = Camera.main ?? FindFirstObjectByType<Camera>();
            if (!cameraController && mainCamera)
                cameraController = mainCamera.GetComponent<PrismCameraController>() ?? mainCamera.gameObject.AddComponent<PrismCameraController>();

            var registry = PrismShaderRegistry.LoadDefault();
            Catalog = new PrismCatalogStore();
            Vault = Catalog.CreateVault();

            var holderGo = new GameObject("PRISM Actor Container");
            holderGo.transform.SetParent(transform, false);
            actorContainer = holderGo.transform;

            Wardrobe = new PrismWardrobeController(Catalog, Vault, registry, actorContainer);
            Icons = new PrismIconCache(Catalog, Vault, Mathf.Max(24, iconCacheCapacity));
            Presets = new PrismPresetManager(Wardrobe, globalManager, mainCamera,
                presetDirectory ?? CustomPresetDirectory ?? Path.Combine(Application.persistentDataPath, "283World_Presets"));
            Shutter = new PrismPhotoShutter(
                albumDirectory ?? CustomAlbumDirectory ?? Path.Combine(Application.persistentDataPath, "283World_Photos"));

            Presets.CaptureCamera = () => cameraController ? cameraController.CapturePreset(globalManager) : null;
            Presets.ApplyCamera = camPreset => { if (cameraController) cameraController.ApplyPreset(camPreset, globalManager); };
            Presets.CapturePlacement = CapturePlacement;
            Presets.ApplyPlacement = ApplyPlacement;
            Presets.OnLightingChanged += HandleLightingChanged;

            if (locationRegistry)
            {
                locationRegistry.Initialize();
                if (locationRegistry.ActiveLocation != null && cameraController)
                    cameraController.SetBounds(locationRegistry.ActiveLocation.boundsMin, locationRegistry.ActiveLocation.boundsMax);
            }

            if (mainCamera)
            {
                mainCamera.clearFlags = CameraClearFlags.Skybox;
                mainCamera.fieldOfView = 42f;
            }
            Bgm = GetComponent<PrismBgmPlayer>() ?? gameObject.AddComponent<PrismBgmPlayer>();
            Bgm.Initialize();
            Bgm.OnBgmChanged += HandleBgmChanged;

            if (!IsFullscreen && Screen.width >= 640 && Screen.height >= 480)
            {
                savedWindowWidth = Screen.width;
                savedWindowHeight = Screen.height;
            }

            if (environmentController)
                environmentController.CharacterGlobals = globalManager;
            SetFrameRateMode(FrameRateMode);
            SetQualityTier(QualityTier.High4K, overrideRenderScale: false);
            Presets.SetLighting(LightingPreset.Day);

            // Spawn initial idol cleanly onto initial anchor
            Wardrobe.SetCharacter(initialCharacterId, live: false);
            if (Actor != null)
            {
                Actor.PoseAndFace.Camera = mainCamera;
                Actor.PoseAndFace.DressReactionEnabled = true;
                Actor.PoseAndFace.ConfigureVivid(true, "office_daily");
                Actor.PoseAndFace.SetGaze(PrismGazeMode.Camera);
                SyncFillLightTargets();
            }

            var startAnchor = locationRegistry?.GetAnchor(initialAnchorId) ?? locationRegistry?.ActiveAnchor;
            if (startAnchor != null)
                ApplyAnchor(startAnchor, autoSwitchPose: true, snapCamera: true);

            IsInitialized = true;
            OnStateChanged?.Invoke();
        }

        void HandleLightingChanged(LightingPreset preset)
        {
            if (environmentController)
            {
                bool indoor = IsCurrentLocationIndoor();
                // Set indoor flag WITHOUT syncing under the previous preset first, then apply the new preset!
                environmentController.SetActorIndoorState(indoor, syncNow: false);
                environmentController.ApplyLightingPreset(preset, globalManager);
            }
            if (Bgm)
                Bgm.ApplyLightingPreset(preset);
            ApplyRealTimeSharpness();
        }

        public bool IsCurrentLocationIndoor()
        {
            string locId = locationRegistry?.ActiveLocation?.id;
            return string.IsNullOrEmpty(locId) ||
                   string.Equals(locId, "office_2f", StringComparison.OrdinalIgnoreCase) ||
                   string.Equals(locId, "meeting_2f", StringComparison.OrdinalIgnoreCase);
        }

        void HandleBgmChanged() => OnStateChanged?.Invoke();

        void SyncFillLightTargets()
        {
            if (!environmentController) return;
            environmentController.FillLightTargetActor = Actor != null && Actor.Root ? Actor.Root.transform : null;
            environmentController.FillLightReferenceCamera = mainCamera;
        }

        public void SetQualityTier(QualityTier tier, bool overrideRenderScale = true)
        {
            Presets?.SetQuality(tier);
            if (overrideRenderScale)
            {
                RealTimeRenderScale = tier switch
                {
                    QualityTier.LowSpec => 0.85f,
                    QualityTier.StandardOfficial => 1.0f,
                    QualityTier.UltraOffline4K => 1.75f,
                    _ => 1.5f
                };
            }
            ApplyRealTimeSharpness();
            environmentController?.EnsureUrpShadowsEnabled();
            OnStateChanged?.Invoke();
        }

        public void SetRealTimeRenderScale(float scale)
        {
            RealTimeRenderScale = Mathf.Clamp(scale, 0.75f, 2.0f);
            ApplyRealTimeSharpness();
            OnStateChanged?.Invoke();
        }

        public void ApplyRealTimeSharpness()
        {
            var urp = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
            if (urp)
            {
                urp.renderScale = RealTimeRenderScale;
                urp.msaaSampleCount = RealTimeRenderScale >= 0.99f ? 4 : 1;
                // Linear filter for >1.0x gives crisp SSAA downsampling without Point stair-stepping!
                urp.upscalingFilter = RealTimeRenderScale > 1.01f
                    ? UpscalingFilterSelection.Linear
                    : UpscalingFilterSelection.Auto;
            }
            if (mainCamera)
            {
                mainCamera.allowMSAA = RealTimeRenderScale >= 0.99f;
                var camData = mainCamera.GetUniversalAdditionalCameraData();
                if (camData)
                {
                    if (RealTimeRenderScale >= 1.24f)
                    {
                        camData.antialiasing = AntialiasingMode.None;
                    }
                    else
                    {
                        camData.antialiasing = AntialiasingMode.SubpixelMorphologicalAntiAliasing;
                        camData.antialiasingQuality = AntialiasingQuality.High;
                    }
                }
            }
        }

        public void SetFullscreen(bool fullscreen)
        {
            if (fullscreen)
            {
                if (!IsFullscreen && Screen.width >= 640 && Screen.height >= 480)
                {
                    savedWindowWidth = Screen.width;
                    savedWindowHeight = Screen.height;
                }
                int w = Display.main != null && Display.main.systemWidth > 0
                    ? Display.main.systemWidth
                    : Screen.currentResolution.width;
                int h = Display.main != null && Display.main.systemHeight > 0
                    ? Display.main.systemHeight
                    : Screen.currentResolution.height;
                Screen.SetResolution(w, h, FullScreenMode.FullScreenWindow);
            }
            else
            {
                int w = Mathf.Clamp(savedWindowWidth, 1280, 2560);
                int h = Mathf.Clamp(savedWindowHeight, 720, 1440);
                Screen.SetResolution(w, h, FullScreenMode.Windowed);
            }
            ApplyRealTimeSharpness();
            OnStateChanged?.Invoke();
        }

        public void ToggleFullscreen() => SetFullscreen(!IsFullscreen);

        public void SetFrameRateMode(PrismFrameRateMode mode)
        {
            FrameRateMode = mode;
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = mode switch
            {
                PrismFrameRateMode.Fps60 => 60,
                PrismFrameRateMode.Fps120 => 120,
                _ => -1
            };
            OnStateChanged?.Invoke();
        }

        public void SetOverheadWiresVisible(bool visible)
        {
            if (environmentController)
                environmentController.SetOverheadWiresVisible(visible);
            OnStateChanged?.Invoke();
        }

        public bool SelectLocation(string locationId)
        {
            if (locationRegistry == null || !locationRegistry.SelectLocation(locationId)) return false;
            var loc = locationRegistry.ActiveLocation;
            if (cameraController && loc != null)
                cameraController.SetBounds(loc.boundsMin, loc.boundsMax);
            if (environmentController)
                environmentController.SetActorIndoorState(IsCurrentLocationIndoor());
            var anchor = locationRegistry.ActiveAnchor;
            if (anchor != null) ApplyAnchor(anchor, autoSwitchPose: true, snapCamera: true, teleport: true);
            OnStateChanged?.Invoke();
            return true;
        }

        public void ApplyAnchor(PrismPoseAnchor anchor, bool autoSwitchPose = true, bool snapCamera = false, bool teleport = false)
        {
            if (anchor == null) return;
            var controller = Actor?.PoseAndFace;
            var previousAnchor = locationRegistry?.ActiveAnchor;
            if (autoSwitchPose && !teleport && previousAnchor?.isSeated == true &&
                !anchor.isSeated && controller != null &&
                controller.TryStandUp(() => CompleteAnchor(anchor, false, snapCamera),
                    alternate: previousAnchor.id == "office_sofa_wing"))
                return;
            CompleteAnchor(anchor, autoSwitchPose, snapCamera);
        }

        void CompleteAnchor(PrismPoseAnchor anchor, bool autoSwitchPose, bool snapCamera)
        {
            bool moved = locationRegistry?.ActiveAnchor != anchor || ActorOffsetX != 0f ||
                ActorOffsetZ != 0f || ActorOffsetYaw != 0f;
            locationRegistry?.SetActiveAnchor(anchor);
            ActorOffsetX = 0f;
            ActorOffsetZ = 0f;
            ActorOffsetYaw = 0f;
            ApplyActorTransform();

            if (Actor != null)
            {
                if (autoSwitchPose) Actor.PoseAndFace.SelectAnchorMotion(anchor.isSeated);
                if (moved || snapCamera) Actor.PoseAndFace.RequestClothWarmup(1, 48);
            }

            if (snapCamera && cameraController)
            {
                Quaternion rot = Quaternion.Euler(0f, anchor.yaw, 0f);
                Vector3 camPos = anchor.position + rot * anchor.defaultCameraOffset;
                Vector3 aim = anchor.position + Vector3.up * anchor.defaultLookHeight;
                cameraController.LookAt(camPos, aim, 42f, 0f);
                cameraController.SaveDefaultView();
            }

            OnStateChanged?.Invoke();
        }

        public void SetActorOffsets(float offsetX, float offsetZ, float offsetYaw)
        {
            ActorOffsetX = Mathf.Clamp(offsetX, -1.5f, 1.5f);
            ActorOffsetZ = Mathf.Clamp(offsetZ, -1.5f, 1.5f);
            ActorOffsetYaw = Mathf.Clamp(offsetYaw, -180f, 180f);
            ApplyActorTransform();
            OnStateChanged?.Invoke();
        }

        public void ApplyActorTransform()
        {
            if (Actor == null || !Actor.Root) return;
            var anchor = locationRegistry?.ActiveAnchor;
            var chara = Catalog?.GetCharacter(Actor.CharacterId);
            float hScale = chara != null ? chara.heightScale : 1f;
            if (anchor != null)
            {
                Vector3 pos = anchor.ResolveActorPosition(hScale, ActorOffsetX, ActorOffsetZ);
                Actor.Root.transform.SetPositionAndRotation(pos, Quaternion.Euler(0f, anchor.yaw + ActorOffsetYaw, 0f));
                if (Actor.Cloth) Actor.Cloth.floorY = anchor.floorY;
            }
            else
            {
                Actor.Root.transform.SetPositionAndRotation(new Vector3(ActorOffsetX, 0f, ActorOffsetZ), Quaternion.Euler(0f, ActorOffsetYaw, 0f));
            }
        }

        public void SelectCharacter(int charaId, bool live = false)
        {
            if (Wardrobe == null) return;
            var previousController = Actor?.PoseAndFace;
            var prevPose = previousController?.State;
            bool vivid = previousController?.VividEnabled ?? true;
            bool dressReaction = previousController?.DressReactionEnabled ?? true;
            string presetId = previousController?.VividPresetId;
            Wardrobe.SetCharacter(charaId, live);
            if (Actor != null)
            {
                Actor.PoseAndFace.Camera = mainCamera;
                Actor.PoseAndFace.DressReactionEnabled = dressReaction;
                ApplyActorTransform();
                if (prevPose != null)
                {
                    if (prevPose.motion == PrismMotionMode.Sit)
                        Actor.PoseAndFace.SetMotion(PrismMotionMode.Sit, prevPose.normalizedTime, prevPose.freeze);
                    else if (prevPose.motion == PrismMotionMode.Photo && !string.IsNullOrEmpty(prevPose.photoPose))
                        Actor.PoseAndFace.Apply(prevPose);
                    Actor.PoseAndFace.ConfigureVivid(vivid, presetId);
                    Actor.PoseAndFace.SetExpression(prevPose.expression);
                    Actor.PoseAndFace.SetGaze(prevPose.gaze, prevPose.yaw, prevPose.pitch);
                }
                else
                {
                    Actor.PoseAndFace.ConfigureVivid(vivid, presetId);
                    Actor.PoseAndFace.SetGaze(PrismGazeMode.Camera);
                }
                Actor.PoseAndFace.RequestClothWarmup(1, 48);
                SyncFillLightTargets();
            }
            OnStateChanged?.Invoke();
        }

        public void NotifyExternalStateChange()
        {
            ApplyActorTransform();
            if (Actor != null) Actor.PoseAndFace.Camera = mainCamera;
            OnStateChanged?.Invoke();
        }

        public string CapturePhoto(PrismPhotoFormat format, bool supersample = true, bool transparentCutout = false)
        {
            if (Shutter == null || !mainCamera) return null;
            string path = transparentCutout && Actor != null && Actor.Root
                ? Shutter.CaptureActorCutout(mainCamera, Actor.Root, format, supersample)
                : Shutter.Capture(mainCamera, format, supersample, transparent: false);
            ApplyRealTimeSharpness();
            environmentController?.EnsureUrpShadowsEnabled();
            OnPhotoCaptured?.Invoke(path, transparentCutout);
            return path;
        }

        PrismPlacementPreset CapturePlacement() => new PrismPlacementPreset
        {
            locationId = locationRegistry?.ActiveLocation?.id,
            anchorId = locationRegistry?.ActiveAnchor?.id,
            offsetX = ActorOffsetX,
            offsetZ = ActorOffsetZ,
            offsetYaw = ActorOffsetYaw
        };

        void ApplyPlacement(PrismPlacementPreset p)
        {
            if (p == null || locationRegistry == null) return;
            if (!string.IsNullOrEmpty(p.locationId) &&
                !string.Equals(locationRegistry.ActiveLocation?.id, p.locationId, StringComparison.OrdinalIgnoreCase))
            {
                locationRegistry.SelectLocation(p.locationId);
                if (cameraController && locationRegistry.ActiveLocation != null)
                    cameraController.SetBounds(locationRegistry.ActiveLocation.boundsMin, locationRegistry.ActiveLocation.boundsMax);
            }
            var anchor = locationRegistry.GetAnchor(p.anchorId);
            if (anchor != null) locationRegistry.SetActiveAnchor(anchor);
            if (environmentController)
                environmentController.SetActorIndoorState(IsCurrentLocationIndoor());
            ActorOffsetX = p.offsetX;
            ActorOffsetZ = p.offsetZ;
            ActorOffsetYaw = p.offsetYaw;
            ApplyActorTransform();
        }

        public void DisposeSession()
        {
            if (disposed) return;
            disposed = true;
            if (Bgm) Bgm.OnBgmChanged -= HandleBgmChanged;
            Icons?.Dispose();
            Icons = null;
            Wardrobe?.Dispose();
            Wardrobe = null;
            Vault?.Dispose();
            Vault = null;
            IsInitialized = false;
        }

        void OnDestroy() => DisposeSession();
    }
}
