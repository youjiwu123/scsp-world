using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.UI;
using UnityEngine.UI;
using Debug = UnityEngine.Debug;
using Object = UnityEngine.Object;
using static Prism283.PrismCharacterGlobalManager;

namespace Prism283.GamePack
{
    public enum PrismUiTab { Wardrobe, PoseFace, SceneLighting, PhotoCam, Presets }

    public enum PrismWardrobeCategory
    {
        CostumeSets,
        Costumes,
        Hairstyles,
        Glasses,
        Earrings,
        Makeup,
        RightContactLens,
        LeftContactLens,
        TeethJewelry,
        SwitchModels
    }

    public enum PrismShutterOption { Landscape4K, Portrait4K, TransparentCutout, Landscape8K }

    sealed class PrismCleanExitHoverFader : MonoBehaviour, IPointerEnterHandler, IPointerExitHandler
    {
        public CanvasGroup group;
        public float idleAlpha = 0.40f;
        public float hoverAlpha = 0.96f;

        void OnEnable()
        {
            if (group) group.alpha = idleAlpha;
        }

        public void OnPointerEnter(PointerEventData eventData)
        {
            if (group) group.alpha = hoverAlpha;
        }

        public void OnPointerExit(PointerEventData eventData)
        {
            if (group) group.alpha = idleAlpha;
        }
    }

    /// <summary>
    /// Modern collapsible anime frosted-glass UGUI for 283 World v0.1.5.
    /// Zero OnGUI, zero UnityEditor dependencies, virtualized 3,000+ icon grid with immediate IconLease disposal.
    /// </summary>
    public sealed partial class PrismWorldUiController : MonoBehaviour
    {
        public PrismWorldSession session;

        public PrismUiTab ActiveTab { get; private set; } = PrismUiTab.Wardrobe;
        public PrismWardrobeCategory ActiveCategory { get; private set; } = PrismWardrobeCategory.Costumes;
        public PrismShutterOption ShutterOption { get; private set; } = PrismShutterOption.Landscape4K;
        public bool IsDrawerExpanded { get; private set; } = true;
        public bool IsCleanView { get; private set; }
        public bool AllowCrossCharacter { get; private set; }
        public PrismVirtualGrid WardrobeGrid => wardrobeGrid;
        public Canvas RootCanvas => rootCanvas;
        public PrismDialogueBoxView DialogueBox { get; private set; }
        public bool CleanViewExitPillActive => cleanViewExitBar && cleanViewExitBar.activeSelf;
        public float IdolStripNormalizedX => idolStripScroll ? idolStripScroll.horizontalNormalizedPosition : 0f;
        public bool DofManualDistanceInteractable => dofDistSlider && dofDistSlider.interactable;
        public float MotionScrollPreferredHeight => motionListLayout ? motionListLayout.preferredHeight : 0f;

        PrismUiTheme theme;
        Canvas rootCanvas;
        GameObject uiRoot;
        GameObject cleanViewExitBar;
        GameObject drawerPanel;
        RectTransform drawerRect;
        Button collapseBtn;
        Button topFullscreenBtn;
        Button topBgmMuteBtn;
        Image idolColorDot;
        Text topIdolText;
        Text topModeText;
        Text statusToastText;
        Image shutterFlashOverlay;
        GameObject photoToastCard;
        RawImage photoToastImage;
        Text photoToastLabel;
        Texture2D photoToastTex;
        Coroutine toastRoutine;
        Coroutine flashRoutine;

        readonly Dictionary<PrismUiTab, Button> railButtons = new Dictionary<PrismUiTab, Button>();
        readonly Dictionary<PrismUiTab, GameObject> tabPages = new Dictionary<PrismUiTab, GameObject>();
        readonly Dictionary<PrismShutterOption, Button> shutterModeButtons = new Dictionary<PrismShutterOption, Button>();
        readonly List<PrismIconCache.IconLease> idolIconLeases = new List<PrismIconCache.IconLease>();
        readonly Dictionary<int, Image> idolChipBgs = new Dictionary<int, Image>();
        readonly Dictionary<int, RectTransform> idolChipRects = new Dictionary<int, RectTransform>();
        readonly Dictionary<int, Text> idolChipLabels = new Dictionary<int, Text>();
        ScrollRect idolStripScroll;
        RectTransform idolStripContent;
        int lastScrolledIdolId = -1;

        // Wardrobe tab widgets
        readonly Dictionary<PrismWardrobeCategory, Button> categoryButtons = new Dictionary<PrismWardrobeCategory, Button>();
        Button crossModeBtn;
        Button unequipBtn;
        InputField searchInput;
        Text wardrobeCountText;
        GameObject virtualGridContainer;
        PrismVirtualGrid wardrobeGrid;
        GameObject switchModelContainer;
        RectTransform switchModelContent;
        Text switchSummaryText;
        string searchQuery = "";

        // Pose & Face tab widgets
        RectTransform anchorButtonsRoot;
        readonly Dictionary<string, Button> anchorButtons = new Dictionary<string, Button>(StringComparer.OrdinalIgnoreCase);
        readonly Dictionary<PrismMotionMode, Button> motionButtons = new Dictionary<PrismMotionMode, Button>();
        readonly Dictionary<PrismGazeMode, Button> gazeButtons = new Dictionary<PrismGazeMode, Button>();
        readonly Dictionary<int, Button> expressionButtons = new Dictionary<int, Button>();
        Slider poseTimeSlider;
        Text poseTimeValue;
        Button poseFreezeBtn;
        Text skirtFoldBadge;
        RectTransform photoPoseListContent;
        Slider eyeCloseLSlider, eyeSmileLSlider, eyeCloseRSlider, eyeSmileRSlider;
        Slider browSeriousSlider, browSadSlider, browUpSlider;
        Slider mouthASlider, mouthSmileSlider, mouthSurpSlider;
        Slider gazeYawSlider, gazePitchSlider;
        GameObject manualGazeRow;

        // Scene & Lighting tab widgets
        readonly Dictionary<LightingPreset, Button> lightingButtons = new Dictionary<LightingPreset, Button>();
        readonly Dictionary<QualityTier, Button> qualityButtons = new Dictionary<QualityTier, Button>();
        readonly Dictionary<PrismFrameRateMode, Button> fpsButtons = new Dictionary<PrismFrameRateMode, Button>();
        readonly Dictionary<float, Button> renderScaleButtons = new Dictionary<float, Button>();
        Button overheadWiresBtn;
        Button tabFullscreenBtn;
        Button charSelfShadowBtn;
        Button charShadowDirBtn;
        Button matteClothProtectBtn;
        Button bgmMuteBtn;
        Button bgmAutoBtn;
        Text bgmTrackText;
        Slider bgmVolumeSlider;
        Text bgmVolumeValText;
        Slider sunYawSlider, sunPitchSlider, sunIntSlider, shadowStrSlider, faceFillSlider, charBrightSlider;
        Text sunYawValText, sunPitchValText, sunIntValText, shadowStrValText, faceFillValText, charBrightValText;
        Slider charShadowYawSlider, charShadowPitchSlider, charShadowSharpSlider;
        Text charShadowYawValText, charShadowPitchValText, charShadowSharpValText;
        RectTransform locationListContent;

        // Photo & Camera tab widgets
        Button modeRoamBtn, modePhotoBtn;
        Slider fovSlider, rollSlider, actorXSlider, actorZSlider, actorYawSlider;
        Text fovValText, rollValText, actorXValText, actorZValText, actorYawValText;
        Button dofToggleBtn, dofAutoFocusBtn;
        Slider dofDistSlider, dofApertureSlider;
        Text dofDistValText, dofApertureValText;

        // Presets tab widgets
        InputField presetNameInput;
        RectTransform presetListContent;
        Text presetStatusText;

        bool uiBuilt;
        bool suppressCallbacks;

        void Start()
        {
            if (!session) session = FindFirstObjectByType<PrismWorldSession>();
            StartCoroutine(WaitAndBuildUi());
        }

        IEnumerator WaitAndBuildUi()
        {
            while (session && !session.IsInitialized) yield return null;
            if (session && !uiBuilt) BuildUi();
        }

        public void BuildUi()
        {
            if (uiBuilt || !session || !session.IsInitialized) return;
            EnsureEventSystem();

            theme = new PrismUiTheme();
            var canvasGo = new GameObject("283World_UGUI_Canvas", typeof(RectTransform), typeof(Canvas), typeof(CanvasScaler), typeof(GraphicRaycaster));
            canvasGo.transform.SetParent(transform, false);
            rootCanvas = canvasGo.GetComponent<Canvas>();
            rootCanvas.renderMode = RenderMode.ScreenSpaceOverlay;
            rootCanvas.sortingOrder = 50;

            var scaler = canvasGo.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920f, 1080f);
            scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
            scaler.matchWidthOrHeight = 0.5f;

            uiRoot = PrismUiTheme.CreateRect("UiRoot", canvasGo.transform).gameObject;
            PrismUiTheme.Stretch(uiRoot.GetComponent<RectTransform>());

            BuildLeftRailAndDrawer();
            BuildTopRightHud();
            BuildBottomRightShutterBar();
            DialogueBox = PrismDialogueBoxView.CreateOnCanvas(canvasGo.transform, theme);
            BuildCleanViewExitBar(canvasGo.transform);
            BuildShutterFlashAndToast(canvasGo.transform);

            session.OnStateChanged += RefreshAllState;
            session.OnPhotoCaptured += HandlePhotoCaptured;
            if (session.cameraController)
                session.cameraController.OnCameraChanged += SyncCameraSliders;

            uiBuilt = true;
            SelectTab(PrismUiTab.Wardrobe);
            SelectWardrobeCategory(PrismWardrobeCategory.Costumes);
            RefreshAllState();
            ScrollIdolStripToSelected();
            StartCoroutine(ScrollIdolStripNextFrame());
            if (Environment.GetCommandLineArgs().Any(a => string.Equals(a, "-g4-smoke-shutter", StringComparison.OrdinalIgnoreCase)))
                StartCoroutine(RunSmokeShutterRoutine());
        }

        IEnumerator RunSmokeShutterRoutine()
        {
            yield return new WaitForSecondsRealtime(2.5f);
            string saved = TriggerShutterCapture();
            Debug.Log("[283World] Standalone 4K smoke shutter result: " + (saved ?? "null"));
        }

        IEnumerator ScrollIdolStripNextFrame()
        {
            yield return null;
            ScrollIdolStripToSelected();
        }

        void EnsureEventSystem()
        {
            var es = FindFirstObjectByType<EventSystem>();
            if (!es)
            {
                var esGo = new GameObject("EventSystem", typeof(EventSystem), typeof(InputSystemUIInputModule));
                esGo.transform.SetParent(transform, false);
            }
            else if (!es.GetComponent<InputSystemUIInputModule>())
            {
                var legacy = es.GetComponent<StandaloneInputModule>();
                if (legacy) Destroy(legacy);
                es.gameObject.AddComponent<InputSystemUIInputModule>();
            }
        }

        void BuildLeftRailAndDrawer()
        {
            // Left slim pearl-white rail (always visible unless CleanView)
            var rail = theme.CreatePanel("LeftRail", uiRoot.transform, PrismUiTheme.RailBg, theme.PanelGlassSprite, addSoftShadow: true);
            var railRt = rail.rectTransform;
            railRt.anchorMin = new Vector2(0f, 0f);
            railRt.anchorMax = new Vector2(0f, 1f);
            railRt.pivot = new Vector2(0f, 0.5f);
            railRt.offsetMin = new Vector2(14f, 14f);
            railRt.offsetMax = new Vector2(82f, -14f);

            var railLayout = rail.gameObject.AddComponent<VerticalLayoutGroup>();
            railLayout.padding = new RectOffset(6, 6, 10, 10);
            railLayout.spacing = 8f;
            railLayout.childControlWidth = true;
            railLayout.childControlHeight = true;
            railLayout.childForceExpandWidth = true;
            railLayout.childForceExpandHeight = false;

            // Official SCSP crystal prism hexagon emblem at rail top
            var emblemRt = PrismUiTheme.CreateRect("PrismEmblem", rail.transform);
            var embLe = emblemRt.gameObject.AddComponent<LayoutElement>();
            embLe.minHeight = 48f;
            embLe.preferredHeight = 48f;
            embLe.flexibleHeight = 0f;
            if (theme.OfficialHexFrame)
            {
                var hexImg = PrismUiTheme.CreateRect("HexBg", emblemRt).gameObject.AddComponent<Image>();
                hexImg.sprite = theme.OfficialHexFrame;
                hexImg.preserveAspect = true;
                hexImg.color = new Color(0.92f, 0.97f, 1f, 0.98f);
                hexImg.raycastTarget = false;
                PrismUiTheme.Stretch(hexImg.rectTransform, 2f, 2f, 0f, 0f);
            }
            var brand = theme.CreateText("Brand", emblemRt, "283", 16, PrismUiTheme.AccentBlue, true, TextAnchor.MiddleCenter);
            PrismUiTheme.Stretch(brand.rectTransform);

            AddRailButton(rail.transform, PrismUiTab.Wardrobe, "换装");
            AddRailButton(rail.transform, PrismUiTab.PoseFace, "姿势");
            AddRailButton(rail.transform, PrismUiTab.SceneLighting, "光影");
            AddRailButton(rail.transform, PrismUiTab.PhotoCam, "构图");
            AddRailButton(rail.transform, PrismUiTab.Presets, "预设");

            var spacer = PrismUiTheme.CreateRect("Spacer", rail.transform);
            spacer.gameObject.AddComponent<LayoutElement>().flexibleHeight = 1f;

            collapseBtn = theme.CreateButton("CollapseBtn", rail.transform, "收起", ToggleDrawer,
                PrismUiTheme.CardBg, PrismUiTheme.TextSecondary, 12, true, theme.PillSprite, 36f);

            // Main collapsible pearl-white frosted crystal drawer
            var drawer = theme.CreatePanel("MainDrawer", uiRoot.transform, PrismUiTheme.PanelBg, theme.PanelGlassSprite, addSoftShadow: true);
            drawerPanel = drawer.gameObject;
            drawerRect = drawer.rectTransform;
            drawerRect.anchorMin = new Vector2(0f, 0f);
            drawerRect.anchorMax = new Vector2(0f, 1f);
            drawerRect.pivot = new Vector2(0f, 0.5f);
            drawerRect.offsetMin = new Vector2(90f, 14f);
            drawerRect.offsetMax = new Vector2(520f, -14f);

            // Signature iridescent PRISM accent ribbon along drawer top edge
            var ribbonRt = PrismUiTheme.CreateRect("DrawerPrismRibbon", drawer.transform);
            ribbonRt.anchorMin = new Vector2(0f, 1f);
            ribbonRt.anchorMax = new Vector2(1f, 1f);
            ribbonRt.pivot = new Vector2(0.5f, 1f);
            ribbonRt.anchoredPosition = new Vector2(0f, -2f);
            ribbonRt.sizeDelta = new Vector2(-18f, 4f);
            var ribbonImg = ribbonRt.gameObject.AddComponent<Image>();
            ribbonImg.sprite = theme.PrismRibbonSprite;
            ribbonImg.raycastTarget = false;

            // Build all 5 tab pages inside drawer
            tabPages[PrismUiTab.Wardrobe] = BuildWardrobeTab(drawer.transform);
            tabPages[PrismUiTab.PoseFace] = BuildPoseFaceTab(drawer.transform);
            tabPages[PrismUiTab.SceneLighting] = BuildSceneLightingTab(drawer.transform);
            tabPages[PrismUiTab.PhotoCam] = BuildPhotoCamTab(drawer.transform);
            tabPages[PrismUiTab.Presets] = BuildPresetsTab(drawer.transform);
        }

        void AddRailButton(Transform parent, PrismUiTab tab, string label)
        {
            var btn = theme.CreateButton("Rail_" + tab, parent, label, () =>
            {
                if (!IsDrawerExpanded) SetDrawerExpanded(true);
                SelectTab(tab);
            }, PrismUiTheme.CardBg, PrismUiTheme.TextPrimary, 14, true, theme.CardSprite, 50f);
            railButtons[tab] = btn;
        }

        void BuildTopRightHud()
        {
            var hud = theme.CreatePanel("TopRightHud", uiRoot.transform, PrismUiTheme.RailBg, theme.PillSprite, addSoftShadow: true);
            var rt = hud.rectTransform;
            rt.anchorMin = new Vector2(1f, 1f);
            rt.anchorMax = new Vector2(1f, 1f);
            rt.pivot = new Vector2(1f, 1f);
            rt.anchoredPosition = new Vector2(-14f, -14f);
            rt.sizeDelta = new Vector2(728f, 44f);

            var hlg = hud.gameObject.AddComponent<HorizontalLayoutGroup>();
            hlg.padding = new RectOffset(14, 10, 6, 6);
            hlg.spacing = 6f;
            hlg.childAlignment = TextAnchor.MiddleLeft;
            hlg.childControlWidth = true;
            hlg.childControlHeight = true;
            hlg.childForceExpandWidth = false;
            hlg.childForceExpandHeight = false;

            // Active idol official theme-color indicator dot
            var dotHolder = PrismUiTheme.CreateRect("IdolDotHolder", hud.transform);
            var dotLe = dotHolder.gameObject.AddComponent<LayoutElement>();
            dotLe.minWidth = 12f;
            dotLe.preferredWidth = 12f;
            idolColorDot = theme.CreatePanel("Dot", dotHolder, PrismUiTheme.AccentCyan, theme.CircleSprite);
            idolColorDot.rectTransform.anchorMin = new Vector2(0.5f, 0.5f);
            idolColorDot.rectTransform.anchorMax = new Vector2(0.5f, 0.5f);
            idolColorDot.rectTransform.sizeDelta = new Vector2(10f, 10f);
            idolColorDot.raycastTarget = false;

            topIdolText = theme.CreateText("IdolBadge", hud.transform, "283 事务所", 13, PrismUiTheme.TextPrimary, true, TextAnchor.MiddleLeft);
            var idolLe = topIdolText.gameObject.AddComponent<LayoutElement>();
            idolLe.preferredWidth = 196f;
            idolLe.flexibleWidth = 1f;

            topModeText = theme.CreateText("ModeBadge", hud.transform, "漫游视角", 12, PrismUiTheme.AccentBlue, true, TextAnchor.MiddleCenter);
            topModeText.gameObject.AddComponent<LayoutElement>().preferredWidth = 114f;

            topBgmMuteBtn = theme.CreateButton("TopBgmBtn", hud.transform, "BGM", () =>
            {
                if (session?.Bgm) session.Bgm.ToggleMute();
                RefreshAllState();
            }, PrismUiTheme.CardSelectedBg, PrismUiTheme.AccentCyan, 12, true, theme.PillSprite, 30f);
            topBgmMuteBtn.GetComponent<LayoutElement>().preferredWidth = 64f;

            topFullscreenBtn = theme.CreateButton("FullscreenBtn", hud.transform, "全屏 [F11]", () =>
            {
                session?.ToggleFullscreen();
                ShowStatus(session != null && session.IsFullscreen ? "已切换无边框全屏" : "已切换窗口模式");
            }, PrismUiTheme.CardBg, PrismUiTheme.TextPrimary, 12, true, theme.PillSprite, 30f);
            topFullscreenBtn.GetComponent<LayoutElement>().preferredWidth = 92f;

            var cleanBtn = theme.CreateButton("CleanViewBtn", hud.transform, "纯净 [H]", ToggleCleanView,
                PrismUiTheme.CardBg, PrismUiTheme.TextPrimary, 12, true, theme.PillSprite, 30f);
            cleanBtn.GetComponent<LayoutElement>().preferredWidth = 86f;

            var hideDrawerTop = theme.CreateButton("DrawerQuickBtn", hud.transform, "抽屉", ToggleDrawer,
                PrismUiTheme.CardBg, PrismUiTheme.TextSecondary, 12, false, theme.PillSprite, 30f);
            hideDrawerTop.GetComponent<LayoutElement>().preferredWidth = 54f;
        }

        void BuildCleanViewExitBar(Transform canvasRoot)
        {
            var bar = theme.CreatePanel("CleanViewExitBar", canvasRoot, PrismUiTheme.RailBg, theme.PillSprite, addSoftShadow: true);
            cleanViewExitBar = bar.gameObject;
            var rt = bar.rectTransform;
            rt.anchorMin = new Vector2(1f, 1f);
            rt.anchorMax = new Vector2(1f, 1f);
            rt.pivot = new Vector2(1f, 1f);
            rt.anchoredPosition = new Vector2(-14f, -14f);
            rt.sizeDelta = new Vector2(256f, 40f);

            var cg = cleanViewExitBar.AddComponent<CanvasGroup>();
            cg.alpha = 0.40f;
            var fader = cleanViewExitBar.AddComponent<PrismCleanExitHoverFader>();
            fader.group = cg;
            fader.idleAlpha = 0.40f;
            fader.hoverAlpha = 0.96f;

            var hlg = cleanViewExitBar.AddComponent<HorizontalLayoutGroup>();
            hlg.padding = new RectOffset(8, 8, 5, 5);
            hlg.spacing = 6f;
            hlg.childAlignment = TextAnchor.MiddleCenter;
            hlg.childControlWidth = true;
            hlg.childControlHeight = true;
            hlg.childForceExpandWidth = false;

            var exitBtn = theme.CreateButton("ExitCleanViewBtn", bar.transform, "退出纯净 [H / Esc]", () => SetCleanView(false),
                PrismUiTheme.AccentBlue, Color.white, 12, true, theme.PillSprite, 30f);
            exitBtn.GetComponent<LayoutElement>().preferredWidth = 148f;

            var snapBtn = theme.CreateButton("CleanQuickShutterBtn", bar.transform, "拍照 [F12]", () => TriggerShutterCapture(),
                PrismUiTheme.CardBg, PrismUiTheme.TextPrimary, 12, true, theme.PillSprite, 30f);
            snapBtn.GetComponent<LayoutElement>().preferredWidth = 86f;

            cleanViewExitBar.SetActive(false);
        }

        void BuildBottomRightShutterBar()
        {
            var bar = theme.CreatePanel("ShutterBar", uiRoot.transform, PrismUiTheme.RailBg, theme.PanelGlassSprite, addSoftShadow: true);
            var rt = bar.rectTransform;
            rt.anchorMin = new Vector2(1f, 0f);
            rt.anchorMax = new Vector2(1f, 0f);
            rt.pivot = new Vector2(1f, 0f);
            rt.anchoredPosition = new Vector2(-14f, 14f);
            rt.sizeDelta = new Vector2(574f, 58f);

            var hlg = bar.gameObject.AddComponent<HorizontalLayoutGroup>();
            hlg.padding = new RectOffset(10, 10, 8, 8);
            hlg.spacing = 6f;
            hlg.childAlignment = TextAnchor.MiddleCenter;
            hlg.childControlWidth = true;
            hlg.childControlHeight = true;
            hlg.childForceExpandWidth = false;
            hlg.childForceExpandHeight = false;

            AddShutterModeBtn(bar.transform, PrismShutterOption.Landscape4K, "横版4K", 72f);
            AddShutterModeBtn(bar.transform, PrismShutterOption.Landscape8K, "横版8K", 72f);
            AddShutterModeBtn(bar.transform, PrismShutterOption.Portrait4K, "竖版4K", 72f);
            AddShutterModeBtn(bar.transform, PrismShutterOption.TransparentCutout, "透明抠图", 82f);

            // Signature glossy Shiny-Cyan 4K/8K Shutter Button with crisp camera glyph
            var captureBtn = theme.CreateButton("ShutterBtn", bar.transform, "    拍照 [F12]", () => TriggerShutterCapture(),
                PrismUiTheme.AccentBlue, Color.white, 13, true, theme.PillSprite, 40f);
            captureBtn.GetComponent<LayoutElement>().preferredWidth = 132f;
            var camGlyphRt = PrismUiTheme.CreateRect("CameraGlyph", captureBtn.transform);
            camGlyphRt.anchorMin = new Vector2(0f, 0.5f);
            camGlyphRt.anchorMax = new Vector2(0f, 0.5f);
            camGlyphRt.pivot = new Vector2(0f, 0.5f);
            camGlyphRt.anchoredPosition = new Vector2(12f, 0f);
            camGlyphRt.sizeDelta = new Vector2(22f, 22f);
            var camGlyphImg = camGlyphRt.gameObject.AddComponent<Image>();
            camGlyphImg.sprite = theme.CameraGlyphSprite;
            camGlyphImg.preserveAspect = true;
            camGlyphImg.raycastTarget = false;

            var albumBtn = theme.CreateButton("AlbumBtn", bar.transform, "相册", OpenAlbumFolder,
                PrismUiTheme.CardBg, PrismUiTheme.TextPrimary, 13, true, theme.PillSprite, 40f);
            albumBtn.GetComponent<LayoutElement>().preferredWidth = 72f;
        }

        void AddShutterModeBtn(Transform parent, PrismShutterOption option, string label, float width)
        {
            var btn = theme.CreateButton("ShutterMode_" + option, parent, label, () => SetShutterOption(option),
                PrismUiTheme.CardBg, PrismUiTheme.TextSecondary, 12, true, theme.PillSprite, 38f);
            btn.GetComponent<LayoutElement>().preferredWidth = width;
            shutterModeButtons[option] = btn;
        }

        void BuildShutterFlashAndToast(Transform canvasRoot)
        {
            // Fullscreen soft white flash (lives outside uiRoot so it works even in CleanView!)
            var flashRt = PrismUiTheme.CreateRect("ShutterFlash", canvasRoot);
            PrismUiTheme.Stretch(flashRt);
            shutterFlashOverlay = flashRt.gameObject.AddComponent<Image>();
            shutterFlashOverlay.color = new Color(1f, 1f, 1f, 0f);
            shutterFlashOverlay.raycastTarget = false;
            shutterFlashOverlay.enabled = false;

            // Bottom-left 2-second photo thumbnail toast
            var card = theme.CreatePanel("PhotoToast", canvasRoot, PrismUiTheme.RailBg, theme.CardSprite);
            photoToastCard = card.gameObject;
            var rt = card.rectTransform;
            rt.anchorMin = new Vector2(0f, 0f);
            rt.anchorMax = new Vector2(0f, 0f);
            rt.pivot = new Vector2(0f, 0f);
            rt.anchoredPosition = new Vector2(532f, 18f);
            rt.sizeDelta = new Vector2(288f, 100f);

            var thumbRt = PrismUiTheme.CreateRect("Thumb", rt);
            thumbRt.anchorMin = new Vector2(0f, 0.5f);
            thumbRt.anchorMax = new Vector2(0f, 0.5f);
            thumbRt.pivot = new Vector2(0f, 0.5f);
            thumbRt.anchoredPosition = new Vector2(10f, 0f);
            thumbRt.sizeDelta = new Vector2(80f, 80f);
            photoToastImage = thumbRt.gameObject.AddComponent<RawImage>();
            photoToastImage.raycastTarget = false;

            photoToastLabel = theme.CreateText("Caption", rt, "", 12, PrismUiTheme.TextPrimary, false, TextAnchor.MiddleLeft);
            photoToastLabel.rectTransform.anchorMin = new Vector2(0f, 0f);
            photoToastLabel.rectTransform.anchorMax = new Vector2(1f, 1f);
            photoToastLabel.rectTransform.offsetMin = new Vector2(98f, 8f);
            photoToastLabel.rectTransform.offsetMax = new Vector2(-10f, -8f);
            photoToastCard.SetActive(false);

            // Subtle bottom-center status pill
            var statusRt = PrismUiTheme.CreateRect("StatusText", uiRoot.transform);
            statusRt.anchorMin = new Vector2(0.5f, 0f);
            statusRt.anchorMax = new Vector2(0.5f, 0f);
            statusRt.pivot = new Vector2(0.5f, 0f);
            statusRt.anchoredPosition = new Vector2(0f, 18f);
            statusRt.sizeDelta = new Vector2(440f, 24f);
            statusToastText = theme.CreateText("Label", statusRt, "", 12, PrismUiTheme.TextSecondary, false, TextAnchor.MiddleCenter);
            PrismUiTheme.Stretch(statusToastText.rectTransform);
        }

        void Update()
        {
            if (!uiBuilt) return;
            if (ActiveTab == PrismUiTab.PoseFace) RefreshVividPanel();
            var kb = Keyboard.current;
            if (kb == null) return;
            bool typing = PrismCameraController.IsTypingInInputField();
            if (IsCleanView && kb.escapeKey.wasPressedThisFrame)
                SetCleanView(false);
            if (!typing && (kb.hKey.wasPressedThisFrame || kb.tabKey.wasPressedThisFrame))
                ToggleCleanView();
            if (!typing && kb.fKey.wasPressedThisFrame) ToggleSnapshot();
            if (!typing && kb.mKey.wasPressedThisFrame && session?.Bgm)
            {
                session.Bgm.ToggleMute();
                RefreshAllState();
            }
            bool altHeld = (kb.leftAltKey != null && kb.leftAltKey.isPressed) ||
                           (kb.rightAltKey != null && kb.rightAltKey.isPressed);
            if (kb.f11Key.wasPressedThisFrame || (altHeld && kb.enterKey.wasPressedThisFrame))
                session?.ToggleFullscreen();
            if (kb.f12Key.wasPressedThisFrame)
                TriggerShutterCapture();
        }

        public void ToggleCleanView() => SetCleanView(!IsCleanView);

        public void SetCleanView(bool clean)
        {
            IsCleanView = clean;
            if (uiRoot) uiRoot.SetActive(!clean);
            if (cleanViewExitBar) cleanViewExitBar.SetActive(clean);
        }

        public void ToggleDrawer() => SetDrawerExpanded(!IsDrawerExpanded);

        public void SetDrawerExpanded(bool expanded)
        {
            IsDrawerExpanded = expanded;
            if (drawerPanel) drawerPanel.SetActive(expanded);
            if (collapseBtn)
            {
                var lbl = collapseBtn.GetComponentInChildren<Text>(true);
                if (lbl) lbl.text = expanded ? "收起" : "展开";
            }
            if (expanded && ActiveTab == PrismUiTab.Wardrobe)
                ScrollIdolStripToSelected();
        }

        public void SelectTab(PrismUiTab tab)
        {
            ActiveTab = tab;
            foreach (var kv in tabPages)
                kv.Value.SetActive(kv.Key == tab);
            foreach (var kv in railButtons)
            {
                bool active = kv.Key == tab;
                PrismUiTheme.SetButtonStyle(kv.Value,
                    active ? PrismUiTheme.AccentBlue : PrismUiTheme.CardBg,
                    active ? Color.white : PrismUiTheme.TextPrimary);
            }
            if (tab == PrismUiTab.Wardrobe)
            {
                RefreshWardrobeGrid(resetScroll: false);
                ScrollIdolStripToSelected();
            }
            else if (tab == PrismUiTab.PoseFace) RefreshPoseTab();
            else if (tab == PrismUiTab.SceneLighting) RefreshSceneLightingTab();
            else if (tab == PrismUiTab.PhotoCam) SyncCameraSliders();
            else if (tab == PrismUiTab.Presets) RefreshPresetsList();
        }

        public void SetShutterOption(PrismShutterOption option)
        {
            ShutterOption = option;
            foreach (var kv in shutterModeButtons)
            {
                bool active = kv.Key == option;
                PrismUiTheme.SetButtonStyle(kv.Value,
                    active ? PrismUiTheme.CardSelectedBg : PrismUiTheme.CardBg,
                    active ? PrismUiTheme.AccentBlue : PrismUiTheme.TextSecondary);
            }
        }

        public string TriggerShutterCapture()
        {
            if (session == null || !session.IsInitialized) return null;
            bool cutout = ShutterOption == PrismShutterOption.TransparentCutout;
            PrismPhotoFormat fmt = ShutterOption switch
            {
                PrismShutterOption.Landscape8K => PrismPhotoFormat.Landscape8K,
                PrismShutterOption.Landscape4K => PrismPhotoFormat.Landscape,
                _ => PrismPhotoFormat.Portrait
            };
            try
            {
                // Always use 2x SSAA supersampling for 4K shots (7680x4320 -> 3840x2160) for razor-sharp distant faces!
                return session.CapturePhoto(fmt, supersample: true, transparentCutout: cutout);
            }
            catch (Exception ex)
            {
                Debug.LogWarning("[283World] Photo capture failed: " + ex.Message);
                ShowStatus("拍照失败: " + ex.Message);
                return null;
            }
        }

        void HandlePhotoCaptured(string filePath, bool transparent)
        {
            if (flashRoutine != null) StopCoroutine(flashRoutine);
            flashRoutine = StartCoroutine(PlayShutterFlash());

            if (toastRoutine != null) StopCoroutine(toastRoutine);
            toastRoutine = StartCoroutine(ShowPhotoToast(filePath, transparent));
        }

        IEnumerator PlayShutterFlash()
        {
            if (!shutterFlashOverlay) yield break;
            shutterFlashOverlay.enabled = true;
            float t = 0f;
            const float duration = 0.24f;
            while (t < duration)
            {
                t += Time.unscaledDeltaTime;
                float a = Mathf.Lerp(0.55f, 0f, t / duration);
                shutterFlashOverlay.color = new Color(1f, 1f, 1f, a);
                yield return null;
            }
            shutterFlashOverlay.color = new Color(1f, 1f, 1f, 0f);
            shutterFlashOverlay.enabled = false;
        }

        IEnumerator ShowPhotoToast(string filePath, bool transparent)
        {
            if (!photoToastCard || string.IsNullOrEmpty(filePath) || !File.Exists(filePath)) yield break;
            if (photoToastTex)
            {
                Destroy(photoToastTex);
                photoToastTex = null;
            }
            try
            {
                var tex = new Texture2D(2, 2, TextureFormat.RGBA32, false);
                if (ImageConversion.LoadImage(tex, File.ReadAllBytes(filePath)))
                {
                    photoToastTex = tex;
                    photoToastImage.texture = tex;
                    string resTag = tex.width >= 7000 ? "8K" : "4K";
                    photoToastLabel.text = $"{resTag} {(transparent ? "透明抠图" : "超采实拍")}已保存\n{tex.width}×{tex.height}\n{Path.GetFileName(filePath)}";
                }
                else
                {
                    Destroy(tex);
                    photoToastLabel.text = "已保存: " + Path.GetFileName(filePath);
                }
            }
            catch
            {
                photoToastLabel.text = "已保存: " + Path.GetFileName(filePath);
            }

            photoToastCard.SetActive(true);
            yield return new WaitForSecondsRealtime(2.2f);
            photoToastCard.SetActive(false);
            if (photoToastImage) photoToastImage.texture = null;
            if (photoToastTex)
            {
                Destroy(photoToastTex);
                photoToastTex = null;
            }
        }

        public void OpenAlbumFolder()
        {
            if (session?.Shutter == null) return;
            string dir = session.Shutter.AlbumDirectory;
            Directory.CreateDirectory(dir);
            try
            {
                Process.Start(new ProcessStartInfo { FileName = dir, UseShellExecute = true });
            }
            catch (Exception ex)
            {
                ShowStatus("相册目录: " + dir + " (" + ex.Message + ")");
            }
        }

        public void ShowStatus(string message)
        {
            if (statusToastText) statusToastText.text = message ?? "";
        }

        public void RefreshAllState()
        {
            if (!uiBuilt || session == null || !session.IsInitialized) return;
            suppressCallbacks = true;
            try
            {
                var actor = session.Actor;
                var chara = actor != null ? session.Catalog.GetCharacter(actor.CharacterId) : null;
                string locName = session.locationRegistry?.ActiveLocation?.displayName ?? "2F 大办公室";
                if (topIdolText)
                    topIdolText.text = chara != null ? $"{chara.nameZh} · {locName}" : locName;
                if (idolColorDot && chara != null && ColorUtility.TryParseHtmlString(chara.colorCode, out var idolCol))
                    idolColorDot.color = idolCol;
                if (topModeText && session.cameraController)
                    topModeText.text = session.cameraController.mode == PrismCameraMode.Photo ? "拍照构图 [Q/E]" : "漫游 [WASD+右键]";
                if (topFullscreenBtn)
                {
                    var lbl = topFullscreenBtn.GetComponentInChildren<Text>(true);
                    if (lbl) lbl.text = session.IsFullscreen ? "窗口 [F11]" : "全屏 [F11]";
                    PrismUiTheme.SetButtonStyle(topFullscreenBtn,
                        session.IsFullscreen ? PrismUiTheme.CardSelectedBg : PrismUiTheme.CardBg,
                        session.IsFullscreen ? PrismUiTheme.AccentBlue : PrismUiTheme.TextPrimary);
                }
                if (topBgmMuteBtn && session.Bgm)
                {
                    bool playing = !session.Bgm.IsMuted && session.Bgm.Volume > 0.001f;
                    var lbl = topBgmMuteBtn.GetComponentInChildren<Text>(true);
                    if (lbl) lbl.text = playing ? "♪ BGM" : "× 静音";
                    PrismUiTheme.SetButtonStyle(topBgmMuteBtn,
                        playing ? PrismUiTheme.CardSelectedBg : PrismUiTheme.CardBg,
                        playing ? PrismUiTheme.AccentCyan : PrismUiTheme.TextMuted);
                }

                foreach (var kv in idolChipBgs)
                {
                    bool sel = actor != null && kv.Key == actor.CharacterId;
                    kv.Value.color = sel ? PrismUiTheme.CardSelectedBg : PrismUiTheme.CardWhiteBg;
                    if (idolChipLabels.TryGetValue(kv.Key, out var lbl) && lbl)
                    {
                        lbl.color = sel ? PrismUiTheme.AccentBlue : PrismUiTheme.TextPrimary;
                        lbl.font = sel ? theme.BoldFont : theme.RegularFont;
                    }
                }
                if (actor != null && actor.CharacterId != lastScrolledIdolId)
                    ScrollIdolStripToSelected(actor.CharacterId);

                SetShutterOption(ShutterOption);
                if (ActiveTab == PrismUiTab.Wardrobe) RefreshWardrobeGrid(resetScroll: false);
                RefreshPoseTab();
                RefreshSceneLightingTab();
                SyncCameraSliders();
                RefreshPresetsList();
            }
            finally { suppressCallbacks = false; }
        }

        public void DisposeUi()
        {
            if (session)
            {
                session.OnStateChanged -= RefreshAllState;
                session.OnPhotoCaptured -= HandlePhotoCaptured;
                if (session.cameraController)
                    session.cameraController.OnCameraChanged -= SyncCameraSliders;
            }
            if (wardrobeGrid) wardrobeGrid.Clear();
            foreach (var lease in idolIconLeases) lease?.Dispose();
            idolIconLeases.Clear();
            if (photoToastTex)
            {
                Destroy(photoToastTex);
                photoToastTex = null;
            }
            theme?.Dispose();
            theme = null;
        }

        void OnDestroy() => DisposeUi();
    }
}
