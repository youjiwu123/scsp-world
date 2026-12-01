using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace Prism283.GamePack
{
    public sealed class PrismGridItem
    {
        public string key;
        public int numericId;
        public string title;
        public string subtitle;
        public string iconBundle;
        public Color accentColor;
        public bool isCrossCharacter;
        public object payload;
    }

    /// <summary>
    /// High-performance virtualized object-pooled UGUI grid for 3,000+ wardrobe/hairstyle/accessory items.
    /// Instantiates only visible cells (~20-32) and disposes PrismIconCache.IconLease immediately on scroll-out.
    /// </summary>
    public sealed class PrismVirtualGrid : MonoBehaviour
    {
        sealed class CellView
        {
            public GameObject root;
            public RectTransform rect;
            public Image bg;
            public Image iconImage;
            public Image accentBar;
            public Text titleLabel;
            public Text subLabel;
            public Button button;
            public int boundIndex = -1;
            public PrismIconCache.IconLease lease;

            public void ReleaseLease()
            {
                if (lease != null)
                {
                    lease.Dispose();
                    lease = null;
                }
                if (iconImage)
                {
                    iconImage.sprite = null;
                    iconImage.enabled = false;
                }
            }
        }

        PrismUiTheme theme;
        PrismIconCache iconCache;
        ScrollRect scrollRect;
        RectTransform viewport;
        RectTransform content;

        int columns = 3;
        float cellWidth = 104f;
        float cellHeight = 122f;
        float spacingX = 7f;
        float spacingY = 7f;
        float paddingTop = 6f;
        float paddingLeft = 6f;

        IReadOnlyList<PrismGridItem> items = Array.Empty<PrismGridItem>();
        string selectedKey;
        Action<PrismGridItem> onSelect;

        readonly Dictionary<int, CellView> activeCells = new Dictionary<int, CellView>();
        readonly Stack<CellView> pool = new Stack<CellView>();
        readonly List<int> recycleScratch = new List<int>();
        bool dirtyLayout;
        float lastViewportHeight;

        public int ItemCount => items?.Count ?? 0;
        public int ActiveCellCount => activeCells.Count;
        public int PoolSize => activeCells.Count + pool.Count;
        public int ActiveLeaseCount
        {
            get
            {
                int count = 0;
                foreach (var c in activeCells.Values)
                    if (c.lease != null) count++;
                return count;
            }
        }
        public int TotalRecycles { get; private set; }

        public void Initialize(PrismUiTheme theme, PrismIconCache iconCache, ScrollRect scrollRect,
            int columns = 3, float cellWidth = 106f, float cellHeight = 124f, float spacing = 7f)
        {
            this.theme = theme ?? throw new ArgumentNullException(nameof(theme));
            this.iconCache = iconCache ?? throw new ArgumentNullException(nameof(iconCache));
            this.scrollRect = scrollRect ? scrollRect : throw new ArgumentNullException(nameof(scrollRect));
            viewport = scrollRect.viewport;
            content = scrollRect.content;
            this.columns = Mathf.Max(1, columns);
            this.cellWidth = cellWidth;
            this.cellHeight = cellHeight;
            spacingX = spacing;
            spacingY = spacing;

            scrollRect.onValueChanged.AddListener(_ => RefreshVisible());
        }

        public void SetItems(IReadOnlyList<PrismGridItem> newItems, string currentSelectedKey, Action<PrismGridItem> selectCallback, bool resetScroll = true)
        {
            ReleaseAllActive();
            items = newItems ?? Array.Empty<PrismGridItem>();
            selectedKey = currentSelectedKey;
            onSelect = selectCallback;

            int rows = items.Count == 0 ? 0 : Mathf.CeilToInt(items.Count / (float)columns);
            float totalH = paddingTop * 2f + rows * cellHeight + Mathf.Max(0, rows - 1) * spacingY;
            content.sizeDelta = new Vector2(0f, Mathf.Max(totalH, 10f));
            if (resetScroll)
                content.anchoredPosition = Vector2.zero;

            dirtyLayout = true;
            RefreshVisible();
        }

        public void SetSelectedKey(string key)
        {
            selectedKey = key;
            foreach (var kv in activeCells)
                ApplySelectionVisual(kv.Value, items[kv.Key]);
        }

        /// <summary>Scrolls programmatically to normalized vertical position (0=top, 1=bottom) and refreshes immediately.</summary>
        public void ScrollToNormalizedTop(float t01)
        {
            if (!content || !viewport) return;
            float vpH = viewport.rect.height > 10f ? viewport.rect.height : 560f;
            float maxY = Mathf.Max(0f, content.sizeDelta.y - vpH);
            content.anchoredPosition = new Vector2(0f, Mathf.Clamp01(t01) * maxY);
            RefreshVisible();
        }

        public void Clear()
        {
            ReleaseAllActive();
            items = Array.Empty<PrismGridItem>();
            if (content) content.sizeDelta = new Vector2(0f, 10f);
        }

        void LateUpdate()
        {
            if (!viewport) return;
            float h = viewport.rect.height;
            if (dirtyLayout || Mathf.Abs(h - lastViewportHeight) > 2f)
            {
                lastViewportHeight = h;
                dirtyLayout = false;
                RefreshVisible();
            }
        }

        public void RefreshVisible()
        {
            if (items == null || items.Count == 0 || !content || !viewport)
            {
                ReleaseAllActive();
                return;
            }

            float vpH = viewport.rect.height;
            if (vpH < 20f) vpH = 560f;
            float vpW = viewport.rect.width;
            float actualCellW = vpW > 80f
                ? Mathf.Floor((vpW - paddingLeft * 2f - spacingX * (columns - 1)) / columns)
                : cellWidth;
            actualCellW = Mathf.Max(72f, actualCellW);

            float scrollY = Mathf.Max(0f, content.anchoredPosition.y);
            float rowStride = cellHeight + spacingY;
            int totalRows = Mathf.CeilToInt(items.Count / (float)columns);

            int firstRow = Mathf.Clamp(Mathf.FloorToInt((scrollY - paddingTop) / rowStride) - 1, 0, Mathf.Max(0, totalRows - 1));
            int lastRow = Mathf.Clamp(Mathf.CeilToInt((scrollY + vpH - paddingTop) / rowStride), 0, Mathf.Max(0, totalRows - 1));
            int firstIndex = firstRow * columns;
            int lastIndex = Mathf.Min(items.Count - 1, (lastRow + 1) * columns - 1);

            // 1. Immediately recycle out-of-range cells and release their IconLeases
            recycleScratch.Clear();
            foreach (var kv in activeCells)
            {
                if (kv.Key < firstIndex || kv.Key > lastIndex)
                    recycleScratch.Add(kv.Key);
            }
            for (int i = 0; i < recycleScratch.Count; i++)
            {
                int idx = recycleScratch[i];
                var cell = activeCells[idx];
                activeCells.Remove(idx);
                cell.ReleaseLease();
                cell.boundIndex = -1;
                cell.root.SetActive(false);
                pool.Push(cell);
                TotalRecycles++;
            }

            // 2. Bind visible range
            for (int idx = firstIndex; idx <= lastIndex; idx++)
            {
                int row = idx / columns;
                int col = idx % columns;
                float x = paddingLeft + col * (actualCellW + spacingX);
                float y = -(paddingTop + row * rowStride);

                if (activeCells.TryGetValue(idx, out var existing))
                {
                    existing.rect.sizeDelta = new Vector2(actualCellW, cellHeight);
                    existing.rect.anchoredPosition = new Vector2(x, y);
                    continue;
                }

                var cell = pool.Count > 0 ? pool.Pop() : CreateCell();
                cell.root.SetActive(true);
                cell.boundIndex = idx;
                cell.rect.sizeDelta = new Vector2(actualCellW, cellHeight);
                cell.rect.anchoredPosition = new Vector2(x, y);
                BindCell(cell, items[idx]);
                activeCells.Add(idx, cell);
            }
        }

        CellView CreateCell()
        {
            var bg = theme.CreatePanel("GridCell", content, PrismUiTheme.CardWhiteBg, theme.CardSprite);
            var rt = bg.rectTransform;
            rt.anchorMin = new Vector2(0f, 1f);
            rt.anchorMax = new Vector2(0f, 1f);
            rt.pivot = new Vector2(0f, 1f);

            var btn = bg.gameObject.AddComponent<Button>();
            btn.targetGraphic = bg;
            var colors = btn.colors;
            colors.highlightedColor = new Color(0.95f, 0.985f, 1.0f, 1f);
            colors.pressedColor = new Color(0.86f, 0.94f, 0.99f, 1f);
            colors.fadeDuration = 0.06f;
            btn.colors = colors;

            var accent = theme.CreatePanel("Accent", rt, PrismUiTheme.AccentCyan, theme.PillSprite);
            accent.rectTransform.anchorMin = new Vector2(0f, 1f);
            accent.rectTransform.anchorMax = new Vector2(1f, 1f);
            accent.rectTransform.pivot = new Vector2(0.5f, 1f);
            accent.rectTransform.anchoredPosition = new Vector2(0f, -1f);
            accent.rectTransform.sizeDelta = new Vector2(-12f, 3f);
            accent.raycastTarget = false;

            // Official SCSP Dress-Up Room inspired crystal-cyan icon backdrop frame
            var frameImg = theme.CreatePanel("IconFrame", rt, Color.white, theme.IconFrameSprite);
            frameImg.rectTransform.anchorMin = new Vector2(0.5f, 1f);
            frameImg.rectTransform.anchorMax = new Vector2(0.5f, 1f);
            frameImg.rectTransform.pivot = new Vector2(0.5f, 1f);
            frameImg.rectTransform.anchoredPosition = new Vector2(0f, -6f);
            frameImg.rectTransform.sizeDelta = new Vector2(82f, 82f);
            frameImg.raycastTarget = false;

            var iconRt = PrismUiTheme.CreateRect("Icon", frameImg.transform);
            PrismUiTheme.Stretch(iconRt, 3f, 3f, 3f, 3f);
            var iconImg = iconRt.gameObject.AddComponent<Image>();
            iconImg.preserveAspect = true;
            iconImg.raycastTarget = false;

            var title = theme.CreateText("Title", rt, "", 10, PrismUiTheme.TextPrimary, true, TextAnchor.MiddleCenter);
            title.lineSpacing = 0.92f;
            title.horizontalOverflow = HorizontalWrapMode.Wrap;
            title.verticalOverflow = VerticalWrapMode.Truncate;
            title.rectTransform.anchorMin = new Vector2(0f, 0f);
            title.rectTransform.anchorMax = new Vector2(1f, 0f);
            title.rectTransform.pivot = new Vector2(0.5f, 0f);
            title.rectTransform.anchoredPosition = new Vector2(0f, 17f);
            title.rectTransform.sizeDelta = new Vector2(-8f, 28f);

            var sub = theme.CreateText("Sub", rt, "", 10, PrismUiTheme.TextSecondary, false, TextAnchor.LowerCenter);
            sub.rectTransform.anchorMin = new Vector2(0f, 0f);
            sub.rectTransform.anchorMax = new Vector2(1f, 0f);
            sub.rectTransform.pivot = new Vector2(0.5f, 0f);
            sub.rectTransform.anchoredPosition = new Vector2(0f, 3f);
            sub.rectTransform.sizeDelta = new Vector2(-8f, 14f);

            var cell = new CellView
            {
                root = bg.gameObject,
                rect = rt,
                bg = bg,
                iconImage = iconImg,
                accentBar = accent,
                titleLabel = title,
                subLabel = sub,
                button = btn
            };
            btn.onClick.AddListener(() =>
            {
                if (cell.boundIndex >= 0 && cell.boundIndex < items.Count)
                    onSelect?.Invoke(items[cell.boundIndex]);
            });
            return cell;
        }

        void BindCell(CellView cell, PrismGridItem item)
        {
            cell.ReleaseLease();
            cell.titleLabel.text = item.title ?? "";
            cell.subLabel.text = item.subtitle ?? "";
            cell.accentBar.color = item.accentColor.a > 0.01f ? item.accentColor : PrismUiTheme.AccentCyan;

            if (!string.IsNullOrEmpty(item.iconBundle))
            {
                try
                {
                    cell.lease = iconCache.Acquire(item.iconBundle);
                    if (cell.lease?.Sprite)
                    {
                        cell.iconImage.sprite = cell.lease.Sprite;
                        cell.iconImage.color = Color.white;
                        cell.iconImage.enabled = true;
                    }
                }
                catch
                {
                    cell.ReleaseLease();
                }
            }
            ApplySelectionVisual(cell, item);
        }

        void ApplySelectionVisual(CellView cell, PrismGridItem item)
        {
            bool selected = !string.IsNullOrEmpty(selectedKey) &&
                string.Equals(selectedKey, item.key, StringComparison.OrdinalIgnoreCase);
            cell.bg.color = selected ? PrismUiTheme.CardSelectedBg : PrismUiTheme.CardWhiteBg;
            cell.accentBar.enabled = selected || item.isCrossCharacter;
            if (selected) cell.accentBar.color = PrismUiTheme.AccentCyan;
            else if (item.isCrossCharacter) cell.accentBar.color = PrismUiTheme.AccentGold;
        }

        void ReleaseAllActive()
        {
            foreach (var cell in activeCells.Values)
            {
                cell.ReleaseLease();
                cell.boundIndex = -1;
                if (cell.root) cell.root.SetActive(false);
                pool.Push(cell);
            }
            activeCells.Clear();
        }

        void OnEnable()
        {
            if (items != null && items.Count > 0 && content && viewport)
            {
                dirtyLayout = true;
                RefreshVisible();
            }
        }

        void OnDisable() => ReleaseAllActive();
        void OnDestroy() => ReleaseAllActive();
    }
}
