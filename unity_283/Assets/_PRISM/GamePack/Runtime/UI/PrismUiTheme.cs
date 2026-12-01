using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using Object = UnityEngine.Object;

namespace Prism283.GamePack
{
    /// <summary>
    /// Authentic Shiny Colors Song for Prism (SCSP) pearl-white frosted-crystal UGUI theme.
    /// Features luminous white glass panels, sky-cyan &amp; iridescent prism gradient accents,
    /// official SCSP crystal hex frame sprites, soft drop shadows, and bundled DengXian CJK fonts.
    /// Zero UnityEditor dependencies.
    /// </summary>
    public sealed class PrismUiTheme : IDisposable
    {
        public Font RegularFont { get; }
        public Font BoldFont { get; }

        public Sprite PanelGlassSprite { get; }
        public Sprite CardSprite { get; }
        public Sprite IconFrameSprite { get; }
        public Sprite PillSprite { get; }
        public Sprite SliderTrackSprite { get; }
        public Sprite EdgeFadeLeftSprite { get; }
        public Sprite EdgeFadeRightSprite { get; }
        public Sprite CircleSprite { get; }
        public Sprite KnobRingSprite { get; }
        public Sprite InputSprite { get; }
        public Sprite PrismRibbonSprite { get; }
        public Sprite CameraGlyphSprite { get; }
        public Sprite OfficialHexFrame { get; }

        // Official Shiny Colors Song for Prism light pearl-crystal palette
        public static readonly Color PanelBg = new Color(0.976f, 0.988f, 1.000f, 0.91f);
        public static readonly Color RailBg = new Color(1.000f, 1.000f, 1.000f, 0.94f);
        public static readonly Color CardBg = new Color(0.945f, 0.969f, 0.992f, 0.94f);
        public static readonly Color CardWhiteBg = new Color(1.000f, 1.000f, 1.000f, 0.97f);
        public static readonly Color CardHoverBg = new Color(0.894f, 0.957f, 0.996f, 0.98f);
        public static readonly Color CardSelectedBg = new Color(0.855f, 0.957f, 1.000f, 0.99f);
        public static readonly Color InputBg = new Color(1.000f, 1.000f, 1.000f, 0.98f);

        // Signature Shiny Colors Cyan / Prism Blue / Warm Amber / Rose
        public static readonly Color AccentCyan = new Color(0.118f, 0.686f, 0.949f, 1.00f);   // #1EAFF2
        public static readonly Color AccentBlue = new Color(0.082f, 0.616f, 0.922f, 1.00f);   // #159DEB
        public static readonly Color AccentDeep = new Color(0.047f, 0.443f, 0.855f, 1.00f);   // #0C71DA
        public static readonly Color AccentGold = new Color(0.961f, 0.565f, 0.118f, 1.00f);   // #F5901E (official Dress Order orange)
        public static readonly Color AccentPink = new Color(0.949f, 0.478f, 0.698f, 1.00f);   // #F27AB2 (prism pink)
        public static readonly Color AccentDanger = new Color(0.918f, 0.314f, 0.388f, 0.96f);
        public static readonly Color DisabledBg = new Color(0.902f, 0.925f, 0.953f, 0.72f);

        // High-contrast crisp dark-slate typography on pearl white glass
        public static readonly Color TextPrimary = new Color(0.165f, 0.212f, 0.294f, 1.00f);  // #2A364B
        public static readonly Color TextSecondary = new Color(0.392f, 0.467f, 0.565f, 1.00f);// #647790
        public static readonly Color TextMuted = new Color(0.565f, 0.635f, 0.718f, 1.00f);    // #90A2B7
        public static readonly Color DividerColor = new Color(0.765f, 0.855f, 0.937f, 0.75f);
        public static readonly Color ShadowTint = new Color(0.110f, 0.220f, 0.380f, 0.14f);

        readonly List<Object> owned = new List<Object>();
        bool disposed;

        public PrismUiTheme()
        {
            RegularFont = LoadCjkFont("Fonts/DengXian", false);
            BoldFont = LoadCjkFont("Fonts/DengXianBold", true) ?? RegularFont;

            // Subtle crystal-blue hairline borders on crisp rounded white surfaces
            PanelGlassSprite = CreateRoundedSprite(64, 16, 1.6f, Color.white, new Color(0.73f, 0.85f, 0.96f, 0.85f));
            CardSprite = CreateRoundedSprite(48, 11, 1.3f, Color.white, new Color(0.76f, 0.87f, 0.96f, 0.82f));
            IconFrameSprite = CreateRoundedSprite(48, 9, 1.6f, new Color(0.91f, 0.97f, 1.00f, 1f), new Color(0.53f, 0.83f, 0.96f, 0.92f));
            PillSprite = CreateRoundedSprite(36, 16, 1.1f, Color.white, new Color(0.74f, 0.86f, 0.96f, 0.70f));
            SliderTrackSprite = CreateSliderCapsuleSprite(32, 12);
            EdgeFadeLeftSprite = CreateHorizontalFadeSprite(24, leftToRight: true);
            EdgeFadeRightSprite = CreateHorizontalFadeSprite(24, leftToRight: false);
            CircleSprite = CreateRoundedSprite(36, 17, 0f, Color.white, Color.clear);
            KnobRingSprite = CreateRoundedSprite(36, 17, 2.4f, Color.white, AccentCyan);
            InputSprite = CreateRoundedSprite(40, 10, 1.5f, Color.white, new Color(0.58f, 0.81f, 0.96f, 0.90f));
            PrismRibbonSprite = CreatePrismGradientSprite(256, 8);
            CameraGlyphSprite = CreateCameraGlyphSprite(48);
            OfficialHexFrame = LoadSpriteResource("UiSprites/PrismHexFrame");
        }

        Sprite LoadSpriteResource(string resourcePath)
        {
            var tex = Resources.Load<Texture2D>(resourcePath);
            if (!tex) return null;
            var sp = Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), new Vector2(0.5f, 0.5f), 100f);
            owned.Add(sp);
            return sp;
        }

        Font LoadCjkFont(string resourcePath, bool bold)
        {
            var bundled = Resources.Load<Font>(resourcePath);
            if (bundled) return bundled;
            var osFont = Font.CreateDynamicFontFromOSFont(
                bold
                    ? new[] { "DengXian Bold", "Microsoft YaHei UI Bold", "Microsoft YaHei", "SimHei" }
                    : new[] { "DengXian", "Microsoft YaHei UI", "Microsoft YaHei", "SimHei" },
                18);
            if (osFont)
            {
                owned.Add(osFont);
                return osFont;
            }
            return Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
        }

        Sprite CreatePrismGradientSprite(int width, int height)
        {
            var tex = new Texture2D(width, height, TextureFormat.RGBA32, false)
            {
                wrapMode = TextureWrapMode.Clamp,
                filterMode = FilterMode.Bilinear,
                name = "PrismIridescentRibbon"
            };
            Color c0 = new Color(0.08f, 0.64f, 0.96f, 1f); // Shiny Sky Blue
            Color c1 = new Color(0.32f, 0.84f, 0.99f, 1f); // Prism Aqua
            Color c2 = new Color(0.76f, 0.82f, 1.00f, 1f); // Crystal Lavender
            Color c3 = new Color(0.98f, 0.65f, 0.82f, 1f); // Sakura Prism Pink
            Color c4 = new Color(1.00f, 0.84f, 0.45f, 1f); // Warm Gold shimmer
            var pixels = new Color32[width * height];
            for (int x = 0; x < width; x++)
            {
                float t = x / (float)(width - 1);
                Color c;
                if (t < 0.30f) c = Color.Lerp(c0, c1, t / 0.30f);
                else if (t < 0.58f) c = Color.Lerp(c1, c2, (t - 0.30f) / 0.28f);
                else if (t < 0.84f) c = Color.Lerp(c2, c3, (t - 0.58f) / 0.26f);
                else c = Color.Lerp(c3, c4, (t - 0.84f) / 0.16f);
                var c32 = (Color32)c;
                for (int y = 0; y < height; y++) pixels[y * width + x] = c32;
            }
            tex.SetPixels32(pixels);
            tex.Apply(false, true);
            var sp = Sprite.Create(tex, new Rect(0, 0, width, height), new Vector2(0.5f, 0.5f), 100f);
            owned.Add(tex);
            owned.Add(sp);
            return sp;
        }

        Sprite CreateCameraGlyphSprite(int size)
        {
            var tex = new Texture2D(size, size, TextureFormat.RGBA32, false)
            {
                wrapMode = TextureWrapMode.Clamp,
                filterMode = FilterMode.Bilinear,
                name = "PrismCameraGlyph"
            };
            var px = new Color32[size * size];
            float cx = size * 0.5f;
            float cy = size * 0.48f;
            for (int y = 0; y < size; y++)
            {
                for (int x = 0; x < size; x++)
                {
                    float dx = (x + 0.5f - cx) / size;
                    float dy = (y + 0.5f - cy) / size;
                    // Body rounded box
                    float bx = Mathf.Max(Mathf.Abs(dx) - 0.29f, 0f);
                    float by = Mathf.Max(Mathf.Abs(dy) - 0.19f, 0f);
                    float bodyDist = Mathf.Sqrt(bx * bx + by * by) - 0.06f;
                    // Top prism viewfinder hump
                    float hx = Mathf.Max(Mathf.Abs(dx) - 0.11f, 0f);
                    float hy = Mathf.Max(Mathf.Abs(dy - 0.23f) - 0.055f, 0f);
                    float humpDist = Mathf.Sqrt(hx * hx + hy * hy) - 0.025f;
                    float shapeDist = Mathf.Min(bodyDist, humpDist);
                    float alpha = Mathf.Clamp01(0.5f - shapeDist * size);
                    // Lens cutout ring
                    float lensR = Mathf.Sqrt(dx * dx + (dy + 0.01f) * (dy + 0.01f));
                    float hole = Mathf.Clamp01((0.135f - lensR) * size + 0.5f);
                    float innerLens = Mathf.Clamp01((0.082f - lensR) * size + 0.5f);
                    alpha = Mathf.Clamp01(alpha * (1f - hole * 0.92f) + innerLens * 0.95f);
                    px[y * size + x] = new Color(1f, 1f, 1f, alpha);
                }
            }
            tex.SetPixels32(px);
            tex.Apply(false, true);
            var sp = Sprite.Create(tex, new Rect(0, 0, size, size), new Vector2(0.5f, 0.5f), 100f);
            owned.Add(tex);
            owned.Add(sp);
            return sp;
        }

        Sprite CreateRoundedSprite(int size, float radius, float borderWidth, Color fill, Color border)
        {
            var tex = new Texture2D(size, size, TextureFormat.RGBA32, false)
            {
                wrapMode = TextureWrapMode.Clamp,
                filterMode = FilterMode.Bilinear,
                name = $"PrismUiRounded_{size}_{radius}"
            };
            float half = size * 0.5f;
            float r = Mathf.Min(radius, half - 1f);
            Vector2 innerHalf = new Vector2(half - r - 0.5f, half - r - 0.5f);
            var pixels = new Color32[size * size];

            for (int y = 0; y < size; y++)
            {
                for (int x = 0; x < size; x++)
                {
                    Vector2 p = new Vector2(x + 0.5f - half, y + 0.5f - half);
                    Vector2 q = new Vector2(Mathf.Abs(p.x) - innerHalf.x, Mathf.Abs(p.y) - innerHalf.y);
                    float dist = new Vector2(Mathf.Max(q.x, 0f), Mathf.Max(q.y, 0f)).magnitude + Mathf.Min(Mathf.Max(q.x, q.y), 0f) - r;
                    float alpha = Mathf.Clamp01(0.5f - dist);
                    Color c = fill;
                    if (borderWidth > 0.01f && border.a > 0.001f)
                    {
                        float borderMask = Mathf.Clamp01(dist + borderWidth + 0.5f);
                        c = Color.Lerp(fill, border, borderMask * border.a);
                        c.a = Mathf.Max(fill.a, border.a * borderMask);
                    }
                    c.a *= alpha;
                    pixels[y * size + x] = c;
                }
            }
            tex.SetPixels32(pixels);
            tex.Apply(false, true);
            int pad = Mathf.Clamp(Mathf.CeilToInt(radius) + 2, 4, size / 2 - 1);
            var sprite = Sprite.Create(tex, new Rect(0, 0, size, size), new Vector2(0.5f, 0.5f), 100f, 0,
                SpriteMeshType.FullRect, new Vector4(pad, pad, pad, pad));
            sprite.name = tex.name;
            owned.Add(tex);
            owned.Add(sprite);
            return sprite;
        }

        Sprite CreateSliderCapsuleSprite(int width, int height)
        {
            var tex = new Texture2D(width, height, TextureFormat.RGBA32, false)
            {
                wrapMode = TextureWrapMode.Clamp,
                filterMode = FilterMode.Bilinear,
                name = $"PrismUiSliderCapsule_{width}x{height}"
            };
            float cy = height * 0.5f;
            float r = cy - 0.5f;
            float leftCx = cy;
            float rightCx = width - cy;
            var pixels = new Color32[width * height];
            for (int y = 0; y < height; y++)
            {
                float dy = y + 0.5f - cy;
                for (int x = 0; x < width; x++)
                {
                    float px = x + 0.5f;
                    float dx = px < leftCx ? (leftCx - px) : (px > rightCx ? (px - rightCx) : 0f);
                    float dist = Mathf.Sqrt(dx * dx + dy * dy) - r;
                    float alpha = Mathf.Clamp01(0.5f - dist);
                    pixels[y * width + x] = new Color(1f, 1f, 1f, alpha);
                }
            }
            tex.SetPixels32(pixels);
            tex.Apply(false, true);
            // Horizontal-only 9-slice caps eliminate vertical squeezing and right-edge 1px seams.
            float cap = Mathf.Ceil(cy);
            var sprite = Sprite.Create(tex, new Rect(0, 0, width, height), new Vector2(0.5f, 0.5f), 100f, 0,
                SpriteMeshType.FullRect, new Vector4(cap, 0f, cap, 0f));
            sprite.name = tex.name;
            owned.Add(tex);
            owned.Add(sprite);
            return sprite;
        }

        Sprite CreateHorizontalFadeSprite(int width, bool leftToRight)
        {
            var tex = new Texture2D(width, 4, TextureFormat.RGBA32, false)
            {
                wrapMode = TextureWrapMode.Clamp,
                filterMode = FilterMode.Bilinear,
                name = leftToRight ? "PrismEdgeFadeLeft" : "PrismEdgeFadeRight"
            };
            var pixels = new Color32[width * 4];
            for (int x = 0; x < width; x++)
            {
                float t = x / (float)(width - 1);
                float a = leftToRight ? Mathf.Pow(1f - t, 1.6f) : Mathf.Pow(t, 1.6f);
                var c = (Color32)new Color(PanelBg.r, PanelBg.g, PanelBg.b, a * 0.96f);
                for (int y = 0; y < 4; y++) pixels[y * width + x] = c;
            }
            tex.SetPixels32(pixels);
            tex.Apply(false, true);
            var sprite = Sprite.Create(tex, new Rect(0, 0, width, 4), new Vector2(0.5f, 0.5f), 100f);
            sprite.name = tex.name;
            owned.Add(tex);
            owned.Add(sprite);
            return sprite;
        }

        public static RectTransform CreateRect(string name, Transform parent)
        {
            var go = new GameObject(name, typeof(RectTransform));
            var rt = go.GetComponent<RectTransform>();
            rt.SetParent(parent, false);
            return rt;
        }

        public Image CreatePanel(string name, Transform parent, Color color, Sprite sprite = null, bool addSoftShadow = false)
        {
            var rt = CreateRect(name, parent);
            var img = rt.gameObject.AddComponent<Image>();
            img.sprite = sprite ? sprite : PanelGlassSprite;
            img.type = Image.Type.Sliced;
            img.color = color;
            if (addSoftShadow)
            {
                var sh = rt.gameObject.AddComponent<Shadow>();
                sh.effectColor = ShadowTint;
                sh.effectDistance = new Vector2(0f, -3f);
            }
            return img;
        }

        public Image CreatePrismRibbon(Transform parent, float height = 4f)
        {
            var rt = CreateRect("PrismRibbon", parent);
            var img = rt.gameObject.AddComponent<Image>();
            img.sprite = PrismRibbonSprite;
            img.raycastTarget = false;
            var le = rt.gameObject.AddComponent<LayoutElement>();
            le.minHeight = height;
            le.preferredHeight = height;
            le.flexibleHeight = 0f;
            return img;
        }

        public Text CreateText(string name, Transform parent, string text, int fontSize = 14,
            Color? color = null, bool bold = false, TextAnchor anchor = TextAnchor.MiddleLeft)
        {
            var rt = CreateRect(name, parent);
            var label = rt.gameObject.AddComponent<Text>();
            label.font = bold ? BoldFont : RegularFont;
            label.fontSize = fontSize;
            label.text = text ?? "";
            label.color = color ?? TextPrimary;
            label.alignment = anchor;
            label.horizontalOverflow = HorizontalWrapMode.Wrap;
            label.verticalOverflow = VerticalWrapMode.Truncate;
            label.raycastTarget = false;
            return label;
        }

        public Button CreateButton(string name, Transform parent, string caption, Action onClick,
            Color? bgColor = null, Color? textColor = null, int fontSize = 13, bool bold = false,
            Sprite sprite = null, float height = 32f)
        {
            var img = CreatePanel(name, parent, bgColor ?? CardWhiteBg, sprite ? sprite : PillSprite);
            var btn = img.gameObject.AddComponent<Button>();
            btn.targetGraphic = img;
            var colors = btn.colors;
            colors.normalColor = Color.white;
            colors.highlightedColor = new Color(0.95f, 0.985f, 1.0f, 1f);
            colors.pressedColor = new Color(0.86f, 0.93f, 0.99f, 1f);
            colors.selectedColor = Color.white;
            colors.disabledColor = new Color(0.85f, 0.88f, 0.92f, 0.70f);
            colors.fadeDuration = 0.08f;
            btn.colors = colors;
            if (onClick != null) btn.onClick.AddListener(() => onClick());

            var le = img.gameObject.AddComponent<LayoutElement>();
            le.minHeight = height;
            le.preferredHeight = height;
            le.flexibleHeight = 0f;

            var lbl = CreateText("Label", img.transform, caption, fontSize, textColor ?? TextPrimary, bold, TextAnchor.MiddleCenter);
            Stretch(lbl.rectTransform, 6f, 6f, 2f, 2f);
            return btn;
        }

        public InputField CreateInputField(string name, Transform parent, string placeholderText, Action<string> onChanged, float height = 32f)
        {
            var bg = CreatePanel(name, parent, InputBg, InputSprite);
            var le = bg.gameObject.AddComponent<LayoutElement>();
            le.minHeight = height;
            le.preferredHeight = height;
            le.flexibleHeight = 0f;

            var text = CreateText("Text", bg.transform, "", 13, TextPrimary, false, TextAnchor.MiddleLeft);
            text.supportRichText = false;
            text.horizontalOverflow = HorizontalWrapMode.Overflow;
            Stretch(text.rectTransform, 10f, 10f, 2f, 2f);

            var placeholder = CreateText("Placeholder", bg.transform, placeholderText, 13, TextMuted, false, TextAnchor.MiddleLeft);
            Stretch(placeholder.rectTransform, 10f, 10f, 2f, 2f);

            var input = bg.gameObject.AddComponent<InputField>();
            input.targetGraphic = bg;
            input.textComponent = text;
            input.placeholder = placeholder;
            input.caretColor = AccentCyan;
            input.selectionColor = new Color(0.12f, 0.69f, 0.95f, 0.25f);
            if (onChanged != null) input.onValueChanged.AddListener(v => onChanged(v));
            return input;
        }

        public (Slider slider, Text valueText) CreateSliderRow(string name, Transform parent, string labelText,
            float min, float max, float initialValue, string format, Action<float> onValueChanged)
        {
            var row = CreateRect(name, parent);
            var le = row.gameObject.AddComponent<LayoutElement>();
            le.minHeight = 36f;
            le.preferredHeight = 36f;
            le.flexibleHeight = 0f;

            var lbl = CreateText("Label", row, labelText, 12, TextSecondary, false, TextAnchor.MiddleLeft);
            lbl.rectTransform.anchorMin = new Vector2(0f, 0.50f);
            lbl.rectTransform.anchorMax = new Vector2(0.70f, 1f);
            lbl.rectTransform.offsetMin = Vector2.zero;
            lbl.rectTransform.offsetMax = Vector2.zero;

            var valTxt = CreateText("Value", row, initialValue.ToString(format), 12, AccentBlue, true, TextAnchor.MiddleRight);
            valTxt.rectTransform.anchorMin = new Vector2(0.70f, 0.50f);
            valTxt.rectTransform.anchorMax = new Vector2(1f, 1f);
            valTxt.rectTransform.offsetMin = Vector2.zero;
            valTxt.rectTransform.offsetMax = Vector2.zero;

            var sliderRt = CreateRect("Slider", row);
            sliderRt.anchorMin = new Vector2(0f, 0f);
            sliderRt.anchorMax = new Vector2(1f, 0.50f);
            sliderRt.offsetMin = new Vector2(2f, 1f);
            sliderRt.offsetMax = new Vector2(-2f, -1f);

            var track = CreatePanel("Background", sliderRt, new Color(0.835f, 0.902f, 0.957f, 0.95f), SliderTrackSprite);
            track.pixelsPerUnitMultiplier = 2f;
            track.rectTransform.anchorMin = new Vector2(0f, 0.5f);
            track.rectTransform.anchorMax = new Vector2(1f, 0.5f);
            track.rectTransform.sizeDelta = new Vector2(0f, 6f);
            track.rectTransform.anchoredPosition = Vector2.zero;

            var fillArea = CreateRect("Fill Area", sliderRt);
            fillArea.anchorMin = new Vector2(0f, 0.5f);
            fillArea.anchorMax = new Vector2(1f, 0.5f);
            fillArea.sizeDelta = new Vector2(0f, 6f);
            fillArea.anchoredPosition = Vector2.zero;
            fillArea.gameObject.AddComponent<RectMask2D>();

            var fill = CreatePanel("Fill", fillArea, AccentCyan, SliderTrackSprite);
            fill.pixelsPerUnitMultiplier = 2f;
            fill.rectTransform.anchorMin = Vector2.zero;
            fill.rectTransform.anchorMax = Vector2.one;
            fill.rectTransform.offsetMin = Vector2.zero;
            fill.rectTransform.offsetMax = Vector2.zero;

            var handleArea = CreateRect("Handle Slide Area", sliderRt);
            handleArea.anchorMin = new Vector2(0f, 0.5f);
            handleArea.anchorMax = new Vector2(1f, 0.5f);
            handleArea.sizeDelta = new Vector2(-14f, 14f);
            handleArea.anchoredPosition = Vector2.zero;

            var handle = CreatePanel("Handle", handleArea, Color.white, KnobRingSprite);
            handle.rectTransform.sizeDelta = new Vector2(14f, 0f);

            var slider = sliderRt.gameObject.AddComponent<Slider>();
            slider.fillRect = fill.rectTransform;
            slider.handleRect = handle.rectTransform;
            slider.targetGraphic = handle;
            slider.minValue = min;
            slider.maxValue = max;
            slider.SetValueWithoutNotify(initialValue);
            SyncSliderFillVisibility(slider);
            slider.onValueChanged.AddListener(v =>
            {
                SyncSliderFillVisibility(slider);
                valTxt.text = v.ToString(format);
                onValueChanged?.Invoke(v);
            });
            return (slider, valTxt);
        }

        public static void SyncSliderFillVisibility(Slider slider)
        {
            if (!slider || !slider.fillRect) return;
            var fillImg = slider.fillRect.GetComponent<Image>();
            if (fillImg) fillImg.enabled = slider.normalizedValue > 0.002f;
        }

        public static void SetSliderInteractable(Slider slider, Text valueText, bool interactable)
        {
            if (!slider) return;
            slider.interactable = interactable;
            SyncSliderFillVisibility(slider);
            var row = slider.transform.parent;
            if (row)
            {
                var lbl = row.Find("Label")?.GetComponent<Text>();
                if (lbl) lbl.color = interactable ? TextSecondary : TextMuted;
            }
            if (valueText) valueText.color = interactable ? AccentBlue : TextMuted;
            var bgImg = slider.transform.Find("Background")?.GetComponent<Image>();
            if (bgImg) bgImg.color = interactable
                ? new Color(0.835f, 0.902f, 0.957f, 0.95f)
                : new Color(0.875f, 0.895f, 0.920f, 0.72f);
            var fillImg = slider.fillRect ? slider.fillRect.GetComponent<Image>() : null;
            if (fillImg) fillImg.color = interactable
                ? AccentCyan
                : new Color(0.725f, 0.765f, 0.815f, 0.65f);
            var handleImg = slider.handleRect ? slider.handleRect.GetComponent<Image>() : null;
            if (handleImg) handleImg.color = interactable
                ? Color.white
                : new Color(0.84f, 0.87f, 0.90f, 0.72f);
        }

        public GameObject CreateSectionHeader(Transform parent, string title)
        {
            var rt = CreateRect("Header_" + title, parent);
            var le = rt.gameObject.AddComponent<LayoutElement>();
            le.minHeight = 22f;
            le.preferredHeight = 22f;
            le.flexibleHeight = 0f;

            var bar = CreatePanel("AccentBar", rt, AccentCyan, PillSprite);
            bar.rectTransform.anchorMin = new Vector2(0f, 0.18f);
            bar.rectTransform.anchorMax = new Vector2(0f, 0.82f);
            bar.rectTransform.sizeDelta = new Vector2(4f, 0f);
            bar.rectTransform.anchoredPosition = new Vector2(2f, 0f);

            var txt = CreateText("Title", rt, title, 13, TextPrimary, true, TextAnchor.MiddleLeft);
            Stretch(txt.rectTransform, 11f, 0f, 0f, 0f);
            return rt.gameObject;
        }

        public (ScrollRect scroll, RectTransform content) CreateVerticalScroll(string name, Transform parent)
        {
            var root = CreateRect(name, parent);
            var scroll = root.gameObject.AddComponent<ScrollRect>();
            scroll.horizontal = false;
            scroll.vertical = true;
            scroll.movementType = ScrollRect.MovementType.Clamped;
            scroll.scrollSensitivity = 36f;

            var viewport = CreateRect("Viewport", root);
            Stretch(viewport, 0f, 0f, 0f, 0f);
            viewport.gameObject.AddComponent<RectMask2D>();
            var vpImg = viewport.gameObject.AddComponent<Image>();
            vpImg.color = new Color(0f, 0f, 0f, 0.001f);

            var content = CreateRect("Content", viewport);
            content.anchorMin = new Vector2(0f, 1f);
            content.anchorMax = new Vector2(1f, 1f);
            content.pivot = new Vector2(0.5f, 1f);
            content.anchoredPosition = Vector2.zero;
            content.sizeDelta = Vector2.zero;

            scroll.viewport = viewport;
            scroll.content = content;
            return (scroll, content);
        }

        public static void Stretch(RectTransform rt, float left = 0f, float right = 0f, float top = 0f, float bottom = 0f)
        {
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.one;
            rt.offsetMin = new Vector2(left, bottom);
            rt.offsetMax = new Vector2(-right, -top);
        }

        public static void SetButtonStyle(Button button, Color bgColor, Color textColor)
        {
            if (!button) return;
            if (button.targetGraphic is Image img) img.color = bgColor;
            var txt = button.GetComponentInChildren<Text>(true);
            if (txt) txt.color = textColor;
        }

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            foreach (var obj in owned)
            {
                if (!obj) continue;
                if (Application.isPlaying) Object.Destroy(obj);
                else Object.DestroyImmediate(obj);
            }
            owned.Clear();
        }
    }
}
