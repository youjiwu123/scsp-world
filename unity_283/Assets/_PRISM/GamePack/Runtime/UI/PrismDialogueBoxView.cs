using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using Object = UnityEngine.Object;

namespace Prism283.GamePack
{
    /// <summary>
    /// Reusable Shiny Colors Song for Prism (SCSP) pearl-white frosted-crystal ADV dialogue box.
    /// Zero UnityEditor dependencies; supports both live playable gameplay (real-time 65ms/char typewriter)
    /// and deterministic frame-accurate 4K60 video rendering (EvaluateFrame on a ScreenSpaceCamera UI pass).
    /// </summary>
    public sealed class PrismDialogueBoxView : MonoBehaviour
    {
        public sealed class DialogueCue
        {
            public string ActorId;
            public string SpeakerName;
            public string UnitLabel;
            public Color AccentColor;
            public string Text;
            public int StartFrame;
            public int EndFrame;
        }

        const float DefaultCharsPerSec = 1000f / 65f; // ~15.4 chars/sec (matching AGENTS.md 65ms/char spec)

        PrismUiTheme theme;
        bool ownsTheme;
        Canvas hostCanvas;
        RectTransform rootRect;
        CanvasGroup canvasGroup;
        Image accentStripe;
        Image hexEmblem;
        Text speakerText;
        Text unitText;
        Text bodyText;
        Text nextGlyph;
        RectTransform nameplateRect;

        // Live playback state (for playable game runtime)
        bool liveVisible;
        string liveFullText = "";
        float liveElapsed;
        float liveFade;
        float liveCharsPerSec = DefaultCharsPerSec;

        // Timeline cue playback state (for deterministic 60fps drama capture)
        readonly List<DialogueCue> timelineCues = new List<DialogueCue>();

        public bool IsVisible => canvasGroup && canvasGroup.alpha > 0.01f;
        public Canvas HostCanvas => hostCanvas;

        /// <summary>
        /// Attach directly onto an existing ScreenSpaceOverlay UI Canvas (e.g. PrismWorldUiController).
        /// </summary>
        public static PrismDialogueBoxView CreateOnCanvas(Transform canvasTransform, PrismUiTheme sharedTheme)
        {
            var go = new GameObject("PrismDialogueBoxView", typeof(RectTransform), typeof(PrismDialogueBoxView));
            go.transform.SetParent(canvasTransform, false);
            var view = go.GetComponent<PrismDialogueBoxView>();
            view.Initialize(sharedTheme, ownsThemeInstance: false, canvas: canvasTransform.GetComponentInParent<Canvas>());
            return view;
        }

        /// <summary>
        /// Create a standalone orthographic UI camera + ScreenSpaceCamera Canvas for razor-sharp
        /// 4K60 compositing on top of a 3D RenderTexture without being affected by main camera NearClip/FOV.
        /// </summary>
        public static (PrismDialogueBoxView view, Camera uiCamera, GameObject rigRoot) CreateForOffscreenCapture(int layer = 5)
        {
            var rigRoot = new GameObject("PrismDialogueCaptureRig");

            var uiCamGo = new GameObject("PrismDialogueUiCamera", typeof(Camera));
            uiCamGo.transform.SetParent(rigRoot.transform, false);
            var uiCam = uiCamGo.GetComponent<Camera>();
            uiCam.orthographic = true;
            uiCam.orthographicSize = 5f;
            uiCam.nearClipPlane = -10f;
            uiCam.farClipPlane = 10f;
            uiCam.clearFlags = CameraClearFlags.Depth;
            uiCam.cullingMask = 1 << layer;
            uiCam.depth = 100f;
            uiCam.allowHDR = false;
            uiCam.allowMSAA = false;
            uiCam.enabled = true; // Must be enabled for URP Base CameraStack overlay rendering!

            var canvasGo = new GameObject("PrismDialogueCaptureCanvas", typeof(RectTransform), typeof(Canvas), typeof(CanvasScaler));
            canvasGo.transform.SetParent(rigRoot.transform, false);
            canvasGo.layer = layer;

            var canvas = canvasGo.GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceCamera;
            canvas.worldCamera = uiCam;
            canvas.planeDistance = 1f;
            canvas.sortingOrder = 200;

            var scaler = canvasGo.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920f, 1080f);
            scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
            scaler.matchWidthOrHeight = 0.5f;

            var theme = new PrismUiTheme();
            var viewGo = new GameObject("PrismDialogueBoxView", typeof(RectTransform), typeof(PrismDialogueBoxView));
            viewGo.transform.SetParent(canvasGo.transform, false);
            var view = viewGo.GetComponent<PrismDialogueBoxView>();
            view.Initialize(theme, ownsThemeInstance: true, canvas: canvas);
            SetLayerRecursive(rigRoot, layer);

            return (view, uiCam, rigRoot);
        }

        static void SetLayerRecursive(GameObject go, int layer)
        {
            go.layer = layer;
            foreach (Transform ch in go.transform)
                SetLayerRecursive(ch.gameObject, layer);
        }

        void Initialize(PrismUiTheme uiTheme, bool ownsThemeInstance, Canvas canvas)
        {
            theme = uiTheme ?? new PrismUiTheme();
            ownsTheme = ownsThemeInstance || uiTheme == null;
            hostCanvas = canvas;

            rootRect = GetComponent<RectTransform>();
            PrismUiTheme.Stretch(rootRect);

            canvasGroup = gameObject.AddComponent<CanvasGroup>();
            canvasGroup.alpha = 0f;
            canvasGroup.blocksRaycasts = false;
            canvasGroup.interactable = false;

            // Main centered bottom dialogue frame (1220 x 168 on 1920x1080 reference -> crisp 2440 x 336 on 4K!)
            var box = theme.CreatePanel("DialogueFrame", rootRect, new Color(0.985f, 0.994f, 1.000f, 0.91f), theme.PanelGlassSprite, addSoftShadow: true);
            var boxRt = box.rectTransform;
            boxRt.anchorMin = new Vector2(0.5f, 0f);
            boxRt.anchorMax = new Vector2(0.5f, 0f);
            boxRt.pivot = new Vector2(0.5f, 0f);
            boxRt.anchoredPosition = new Vector2(0f, 40f);
            boxRt.sizeDelta = new Vector2(1240f, 164f);

            // Top iridescent SCSP prism gradient hairline across the box
            var ribbon = new GameObject("TopPrismRibbon", typeof(RectTransform), typeof(Image)).GetComponent<Image>();
            ribbon.transform.SetParent(boxRt, false);
            ribbon.sprite = theme.PrismRibbonSprite;
            ribbon.color = new Color(1f, 1f, 1f, 0.95f);
            ribbon.raycastTarget = false;
            var ribRt = ribbon.rectTransform;
            ribRt.anchorMin = new Vector2(0f, 1f);
            ribRt.anchorMax = new Vector2(1f, 1f);
            ribRt.pivot = new Vector2(0.5f, 1f);
            ribRt.offsetMin = new Vector2(14f, -4f);
            ribRt.offsetMax = new Vector2(-14f, 0f);

            // Left vertical character-color accent stripe inside box
            accentStripe = theme.CreatePanel("AccentStripe", boxRt, PrismUiTheme.AccentCyan, theme.PillSprite);
            accentStripe.raycastTarget = false;
            var stRt = accentStripe.rectTransform;
            stRt.anchorMin = new Vector2(0f, 0f);
            stRt.anchorMax = new Vector2(0f, 1f);
            stRt.pivot = new Vector2(0f, 0.5f);
            stRt.offsetMin = new Vector2(18f, 22f);
            stRt.offsetMax = new Vector2(24f, -24f);

            // Protruding top-left Speaker Nameplate Pill
            var plate = theme.CreatePanel("SpeakerNameplate", boxRt, new Color(1.000f, 1.000f, 1.000f, 0.97f), theme.PillSprite, addSoftShadow: true);
            plate.raycastTarget = false;
            nameplateRect = plate.rectTransform;
            nameplateRect.anchorMin = new Vector2(0f, 1f);
            nameplateRect.anchorMax = new Vector2(0f, 1f);
            nameplateRect.pivot = new Vector2(0f, 0.5f);
            nameplateRect.anchoredPosition = new Vector2(26f, 2f);
            nameplateRect.sizeDelta = new Vector2(310f, 44f);

            // SCSP Crystal Hex Icon on nameplate left
            hexEmblem = new GameObject("HexEmblem", typeof(RectTransform), typeof(Image)).GetComponent<Image>();
            hexEmblem.transform.SetParent(nameplateRect, false);
            hexEmblem.sprite = theme.OfficialHexFrame != null ? theme.OfficialHexFrame : theme.CircleSprite;
            hexEmblem.color = PrismUiTheme.AccentCyan;
            hexEmblem.preserveAspect = true;
            hexEmblem.raycastTarget = false;
            var hexRt = hexEmblem.rectTransform;
            hexRt.anchorMin = new Vector2(0f, 0.5f);
            hexRt.anchorMax = new Vector2(0f, 0.5f);
            hexRt.pivot = new Vector2(0.5f, 0.5f);
            hexRt.anchoredPosition = new Vector2(26f, 0f);
            hexRt.sizeDelta = new Vector2(24f, 24f);

            // Speaker Name (Bold CJK)
            speakerText = theme.CreateText("SpeakerName", nameplateRect, "", 23, PrismUiTheme.TextPrimary, true, TextAnchor.MiddleLeft);
            speakerText.horizontalOverflow = HorizontalWrapMode.Overflow;
            speakerText.raycastTarget = false;
            var spRt = speakerText.rectTransform;
            spRt.anchorMin = new Vector2(0f, 0f);
            spRt.anchorMax = new Vector2(1f, 1f);
            spRt.offsetMin = new Vector2(46f, 0f);
            spRt.offsetMax = new Vector2(-112f, 0f);

            // Unit Sub-Tag (Right side of nameplate)
            unitText = theme.CreateText("UnitLabel", nameplateRect, "", 14, PrismUiTheme.TextSecondary, true, TextAnchor.MiddleRight);
            unitText.horizontalOverflow = HorizontalWrapMode.Overflow;
            unitText.raycastTarget = false;
            var unRt = unitText.rectTransform;
            unRt.anchorMin = new Vector2(0f, 0f);
            unRt.anchorMax = new Vector2(1f, 1f);
            unRt.offsetMin = new Vector2(160f, 0f);
            unRt.offsetMax = new Vector2(-16f, 0f);

            // Dialogue Body Text (High-contrast, generous breathing room)
            bodyText = theme.CreateText("DialogueBody", boxRt, "", 28, new Color(0.133f, 0.176f, 0.255f, 1f), false, TextAnchor.UpperLeft);
            bodyText.lineSpacing = 1.32f;
            bodyText.horizontalOverflow = HorizontalWrapMode.Wrap;
            bodyText.verticalOverflow = VerticalWrapMode.Overflow;
            bodyText.raycastTarget = false;
            PrismUiTheme.Stretch(bodyText.rectTransform, left: 44f, right: 56f, top: 38f, bottom: 20f);

            // Bottom-right continuation prism caret
            nextGlyph = theme.CreateText("NextGlyph", boxRt, "▼", 16, PrismUiTheme.AccentCyan, true, TextAnchor.LowerRight);
            nextGlyph.raycastTarget = false;
            var ngRt = nextGlyph.rectTransform;
            ngRt.anchorMin = new Vector2(1f, 0f);
            ngRt.anchorMax = new Vector2(1f, 0f);
            ngRt.pivot = new Vector2(1f, 0f);
            ngRt.anchoredPosition = new Vector2(-24f, 14f);
            ngRt.sizeDelta = new Vector2(28f, 24f);
        }

        public static Color GetDefaultSpeakerColor(string actorIdOrChara)
        {
            if (string.IsNullOrEmpty(actorIdOrChara)) return PrismUiTheme.AccentCyan;
            string k = actorIdOrChara.ToLowerInvariant();
            if (k.Contains("fuyuko") || k == "18") return new Color(0.220f, 0.780f, 0.350f, 1f); // Fuyuko emerald green
            if (k.Contains("toru") || k == "20") return new Color(0.165f, 0.725f, 0.785f, 1f);   // Toru noctchill cyan
            if (k.Contains("mano") || k == "1") return new Color(0.976f, 0.565f, 0.678f, 1f);
            if (k.Contains("madoka") || k == "21") return new Color(0.235f, 0.502f, 0.784f, 1f);
            return PrismUiTheme.AccentCyan;
        }

        public static (string displayName, string unitLabel, Color accent) ResolveSpeakerStyle(string actorId, string charaId)
        {
            string key = !string.IsNullOrEmpty(charaId) ? charaId : (actorId ?? "");
            switch (key.ToLowerInvariant())
            {
                case "18":
                case "fuyuko":
                    return ("黛 冬优子", "Straylight", GetDefaultSpeakerColor("18"));
                case "20":
                case "toru":
                    return ("浅仓 透", "noctchill", GetDefaultSpeakerColor("20"));
                case "1":
                case "mano":
                    return ("樱木 真乃", "illumination STARS", GetDefaultSpeakerColor("1"));
                case "19":
                case "mei":
                    return ("和泉 爱依", "Straylight", new Color(0.86f, 0.25f, 0.68f, 1f));
                case "21":
                case "madoka":
                    return ("樋口 圆香", "noctchill", GetDefaultSpeakerColor("21"));
                default:
                    return (string.IsNullOrEmpty(actorId) ? "283 偶像" : actorId, "283 Pro", PrismUiTheme.AccentCyan);
            }
        }

        /// <summary>Live playable-game API: display a dialogue line with smooth 65ms/char typewriter reveal.</summary>
        public void ShowLine(string speakerName, string unitLabel, Color accentColor, string text, float charsPerSec = DefaultCharsPerSec)
        {
            ApplySpeakerStyle(speakerName, unitLabel, accentColor);
            liveFullText = text ?? "";
            liveElapsed = 0f;
            liveCharsPerSec = Mathf.Max(4f, charsPerSec);
            liveVisible = true;
            if (bodyText) bodyText.text = "";
            if (nextGlyph) nextGlyph.enabled = false;
        }

        /// <summary>Live playable-game API: smoothly fade out and hide dialogue box.</summary>
        public void HideImmediate()
        {
            liveVisible = false;
            liveFade = 0f;
            if (canvasGroup) canvasGroup.alpha = 0f;
        }

        public void Hide()
        {
            liveVisible = false;
        }

        /// <summary>Load deterministic dialogue cues for 60fps DramaTimeline v2 video capture.</summary>
        public void SetTimelineCues(IEnumerable<DialogueCue> cues)
        {
            timelineCues.Clear();
            if (cues != null) timelineCues.AddRange(cues);
            timelineCues.Sort((a, b) => a.StartFrame.CompareTo(b.StartFrame));
        }

        /// <summary>
        /// Deterministically update dialogue box appearance & typewriter progress for frame `f` at `fps`.
        /// </summary>
        public void EvaluateFrame(int frame, float fps = 60f)
        {
            if (timelineCues.Count == 0 || !canvasGroup)
            {
                if (canvasGroup) canvasGroup.alpha = 0f;
                return;
            }

            const int fadeInFrames = 10;
            const int holdAfterFrames = 24;
            const int fadeOutFrames = 12;

            DialogueCue active = null;
            float alpha = 0f;

            for (int i = 0; i < timelineCues.Count; i++)
            {
                var c = timelineCues[i];
                int nextStart = (i + 1 < timelineCues.Count) ? timelineCues[i + 1].StartFrame : int.MaxValue;
                int cueShowStart = Mathf.Max(0, c.StartFrame - fadeInFrames);
                int cueHoldEnd = Mathf.Min(nextStart - 6, c.EndFrame + holdAfterFrames);
                int cueFadeEnd = Mathf.Min(nextStart - 1, cueHoldEnd + fadeOutFrames);

                if (frame >= cueShowStart && frame <= cueFadeEnd)
                {
                    active = c;
                    if (frame < c.StartFrame)
                        alpha = Mathf.Clamp01((frame - cueShowStart) / (float)Mathf.Max(1, fadeInFrames));
                    else if (frame <= cueHoldEnd)
                        alpha = 1f;
                    else
                        alpha = Mathf.Clamp01(1f - (frame - cueHoldEnd) / (float)Mathf.Max(1, cueFadeEnd - cueHoldEnd));
                    break;
                }
            }

            if (active == null || alpha <= 0.005f)
            {
                canvasGroup.alpha = 0f;
                return;
            }

            canvasGroup.alpha = alpha;
            ApplySpeakerStyle(active.SpeakerName, active.UnitLabel, active.AccentColor);

            string full = active.Text ?? "";
            if (frame <= active.StartFrame || full.Length == 0)
            {
                bodyText.text = "";
                if (nextGlyph) nextGlyph.enabled = false;
                return;
            }

            // Typewriter completes slightly before speech endFrame (at ~65ms/char, capped to 82% of speech duration)
            float speechDurSec = Mathf.Max(0.4f, (active.EndFrame - active.StartFrame) / fps);
            float naturalTypeSec = full.Length / DefaultCharsPerSec;
            float typeDurSec = Mathf.Min(naturalTypeSec, speechDurSec * 0.82f);
            float elapsedSec = (frame - active.StartFrame) / fps;
            int shown = typeDurSec <= 0.01f
                ? full.Length
                : Mathf.Clamp(Mathf.CeilToInt((elapsedSec / typeDurSec) * full.Length), 1, full.Length);

            bodyText.text = full.Substring(0, shown);
            if (nextGlyph)
            {
                bool done = shown >= full.Length;
                nextGlyph.enabled = done;
                if (done)
                {
                    float bob = Mathf.Sin((frame / fps) * 6.5f) * 3.0f;
                    nextGlyph.rectTransform.anchoredPosition = new Vector2(-24f, 14f + bob);
                }
            }
        }

        void ApplySpeakerStyle(string speakerName, string unitLabel, Color accent)
        {
            if (speakerText) speakerText.text = speakerName ?? "";
            if (unitText) unitText.text = unitLabel ?? "";
            if (accentStripe) accentStripe.color = accent;
            if (hexEmblem) hexEmblem.color = accent;
            if (nextGlyph) nextGlyph.color = accent;
        }

        void Update()
        {
            if (timelineCues.Count > 0 || !canvasGroup) return;

            float dt = Time.unscaledDeltaTime;
            float targetAlpha = liveVisible ? 1f : 0f;
            liveFade = Mathf.MoveTowards(liveFade, targetAlpha, dt * 6f);
            canvasGroup.alpha = liveFade;

            if (liveVisible && !string.IsNullOrEmpty(liveFullText))
            {
                liveElapsed += dt;
                int shown = Mathf.Clamp(Mathf.FloorToInt(liveElapsed * liveCharsPerSec) + 1, 1, liveFullText.Length);
                if (bodyText) bodyText.text = liveFullText.Substring(0, shown);
                if (nextGlyph)
                {
                    bool done = shown >= liveFullText.Length;
                    nextGlyph.enabled = done;
                    if (done)
                    {
                        float bob = Mathf.Sin(Time.unscaledTime * 6.5f) * 3.0f;
                        nextGlyph.rectTransform.anchoredPosition = new Vector2(-24f, 14f + bob);
                    }
                }
            }
        }

        void OnDestroy()
        {
            if (ownsTheme && theme != null)
            {
                theme.Dispose();
                theme = null;
            }
        }
    }
}
