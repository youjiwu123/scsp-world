using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.UI;
using static Prism283.PrismCharacterGlobalManager;

namespace Prism283.GamePack
{
    public sealed partial class PrismWorldUiController
    {
        static readonly (PrismWardrobeCategory cat, string label)[] WardrobeCategories =
        {
            (PrismWardrobeCategory.CostumeSets, "套装"),
            (PrismWardrobeCategory.Costumes, "服装"),
            (PrismWardrobeCategory.Hairstyles, "发型"),
            (PrismWardrobeCategory.Makeup, "妆容"),
            (PrismWardrobeCategory.SwitchModels, "部件开关"),
            (PrismWardrobeCategory.Glasses, "眼镜"),
            (PrismWardrobeCategory.Earrings, "耳饰"),
            (PrismWardrobeCategory.RightContactLens, "右美瞳"),
            (PrismWardrobeCategory.LeftContactLens, "左美瞳"),
            (PrismWardrobeCategory.TeethJewelry, "牙饰")
        };

        // =========================================================================
        // TAB 1: IDOLS & FULL VIRTUALIZED WARDROBE
        // =========================================================================
        GameObject BuildWardrobeTab(Transform drawerParent)
        {
            var page = PrismUiTheme.CreateRect("Tab_Wardrobe", drawerParent);
            PrismUiTheme.Stretch(page, 10f, 10f, 14f, 10f);
            var vlg = page.gameObject.AddComponent<VerticalLayoutGroup>();
            vlg.spacing = 7f;
            vlg.childControlWidth = true;
            vlg.childControlHeight = true;
            vlg.childForceExpandWidth = true;
            vlg.childForceExpandHeight = false;

            theme.CreateSectionHeader(page, "28 名偶像切换");

            // Horizontal 28-idol strip (exact 6-chip window + soft edge feathering + auto-scroll to active idol)
            var stripRoot = PrismUiTheme.CreateRect("IdolStrip", page);
            var stripLe = stripRoot.gameObject.AddComponent<LayoutElement>();
            stripLe.minHeight = 76f;
            stripLe.preferredHeight = 76f;
            stripLe.flexibleHeight = 0f;
            var hScroll = stripRoot.gameObject.AddComponent<ScrollRect>();
            hScroll.horizontal = true;
            hScroll.vertical = false;
            hScroll.movementType = ScrollRect.MovementType.Clamped;
            hScroll.scrollSensitivity = 32f;
            idolStripScroll = hScroll;

            var hVp = PrismUiTheme.CreateRect("Viewport", stripRoot);
            PrismUiTheme.Stretch(hVp);
            hVp.gameObject.AddComponent<RectMask2D>();
            hVp.gameObject.AddComponent<Image>().color = new Color(0f, 0f, 0f, 0.001f);

            var hContent = PrismUiTheme.CreateRect("Content", hVp);
            hContent.anchorMin = new Vector2(0f, 0f);
            hContent.anchorMax = new Vector2(0f, 1f);
            hContent.pivot = new Vector2(0f, 0.5f);
            hContent.sizeDelta = new Vector2(0f, 0f);
            var hLayout = hContent.gameObject.AddComponent<HorizontalLayoutGroup>();
            hLayout.spacing = 6f;
            hLayout.padding = new RectOffset(4, 4, 2, 2);
            hLayout.childControlWidth = true;
            hLayout.childControlHeight = true;
            hLayout.childForceExpandWidth = false;
            hLayout.childForceExpandHeight = true;
            hContent.gameObject.AddComponent<ContentSizeFitter>().horizontalFit = ContentSizeFitter.FitMode.PreferredSize;
            hScroll.viewport = hVp;
            hScroll.content = hContent;
            idolStripContent = hContent;

            foreach (var ch in session.Catalog.Ui.characters.OrderBy(c => c.id))
            {
                var chip = theme.CreatePanel("Idol_" + ch.id, hContent, PrismUiTheme.CardWhiteBg, theme.CardSprite);
                var chipLe = chip.gameObject.AddComponent<LayoutElement>();
                chipLe.minWidth = 62f;
                chipLe.preferredWidth = 62f;
                chipLe.preferredHeight = 72f;
                idolChipBgs[ch.id] = chip;
                idolChipRects[ch.id] = chip.rectTransform;

                var btn = chip.gameObject.AddComponent<Button>();
                btn.targetGraphic = chip;
                int capturedId = ch.id;
                btn.onClick.AddListener(() => session.SelectCharacter(capturedId));

                var iconRt = PrismUiTheme.CreateRect("Avatar", chip.transform);
                iconRt.anchorMin = new Vector2(0.5f, 1f);
                iconRt.anchorMax = new Vector2(0.5f, 1f);
                iconRt.pivot = new Vector2(0.5f, 1f);
                iconRt.anchoredPosition = new Vector2(0f, -4f);
                iconRt.sizeDelta = new Vector2(44f, 44f);
                var avatarImg = iconRt.gameObject.AddComponent<Image>();
                avatarImg.preserveAspect = true;
                avatarImg.raycastTarget = false;
                if (!string.IsNullOrEmpty(ch.iconBundle))
                {
                    try
                    {
                        var lease = session.Icons.Acquire(ch.iconBundle);
                        idolIconLeases.Add(lease);
                        avatarImg.sprite = lease.Sprite;
                    }
                    catch { avatarImg.enabled = false; }
                }

                string shortName = ch.nameZh.Length > 3 ? ch.nameZh.Substring(ch.nameZh.Length - 2) : ch.nameZh;
                var nameLbl = theme.CreateText("Name", chip.transform, shortName, 11, PrismUiTheme.TextPrimary, false, TextAnchor.LowerCenter);
                nameLbl.rectTransform.anchorMin = new Vector2(0f, 0f);
                nameLbl.rectTransform.anchorMax = new Vector2(1f, 0f);
                nameLbl.rectTransform.pivot = new Vector2(0.5f, 0f);
                nameLbl.rectTransform.anchoredPosition = new Vector2(0f, 3f);
                nameLbl.rectTransform.sizeDelta = new Vector2(-4f, 16f);
                idolChipLabels[ch.id] = nameLbl;
            }

            // Soft left/right edge feather overlays eliminate harsh mid-card clipping when scrolling
            var fadeL = PrismUiTheme.CreateRect("EdgeFadeLeft", stripRoot).gameObject.AddComponent<Image>();
            fadeL.sprite = theme.EdgeFadeLeftSprite;
            fadeL.raycastTarget = false;
            fadeL.rectTransform.anchorMin = new Vector2(0f, 0f);
            fadeL.rectTransform.anchorMax = new Vector2(0f, 1f);
            fadeL.rectTransform.pivot = new Vector2(0f, 0.5f);
            fadeL.rectTransform.sizeDelta = new Vector2(14f, 0f);
            fadeL.rectTransform.anchoredPosition = Vector2.zero;

            var fadeR = PrismUiTheme.CreateRect("EdgeFadeRight", stripRoot).gameObject.AddComponent<Image>();
            fadeR.sprite = theme.EdgeFadeRightSprite;
            fadeR.raycastTarget = false;
            fadeR.rectTransform.anchorMin = new Vector2(1f, 0f);
            fadeR.rectTransform.anchorMax = new Vector2(1f, 1f);
            fadeR.rectTransform.pivot = new Vector2(1f, 0.5f);
            fadeR.rectTransform.sizeDelta = new Vector2(14f, 0f);
            fadeR.rectTransform.anchoredPosition = Vector2.zero;

            // 2x5 Category Pills Grid
            var catGrid = PrismUiTheme.CreateRect("CategoryGrid", page);
            var catLe = catGrid.gameObject.AddComponent<LayoutElement>();
            catLe.minHeight = 64f;
            catLe.preferredHeight = 64f;
            catLe.flexibleHeight = 0f;
            var glg = catGrid.gameObject.AddComponent<GridLayoutGroup>();
            glg.constraint = GridLayoutGroup.Constraint.FixedColumnCount;
            glg.constraintCount = 5;
            glg.cellSize = new Vector2(76f, 29f);
            glg.spacing = new Vector2(5f, 5f);

            foreach (var (cat, label) in WardrobeCategories)
            {
                var capturedCat = cat;
                var btn = theme.CreateButton("Cat_" + cat, catGrid, label, () => SelectWardrobeCategory(capturedCat),
                    PrismUiTheme.CardBg, PrismUiTheme.TextSecondary, 12, true, theme.PillSprite, 29f);
                categoryButtons[cat] = btn;
            }

            // Filter & Actions Row
            var filterRow = PrismUiTheme.CreateRect("FilterRow", page);
            var filterLe = filterRow.gameObject.AddComponent<LayoutElement>();
            filterLe.minHeight = 32f;
            filterLe.preferredHeight = 32f;
            filterLe.flexibleHeight = 0f;
            var fHlg = filterRow.gameObject.AddComponent<HorizontalLayoutGroup>();
            fHlg.spacing = 6f;
            fHlg.childControlWidth = true;
            fHlg.childControlHeight = true;
            fHlg.childForceExpandWidth = false;
            fHlg.childForceExpandHeight = false;

            crossModeBtn = theme.CreateButton("CrossToggle", filterRow, "仅当前角色", ToggleCrossCharacterMode,
                PrismUiTheme.CardBg, PrismUiTheme.TextPrimary, 12, true, theme.PillSprite, 32f);
            crossModeBtn.GetComponent<LayoutElement>().preferredWidth = 114f;

            unequipBtn = theme.CreateButton("UnequipBtn", filterRow, "卸下槽位", UnequipCurrentAccessorySlot,
                PrismUiTheme.CardBg, PrismUiTheme.TextSecondary, 12, false, theme.PillSprite, 32f);
            unequipBtn.GetComponent<LayoutElement>().preferredWidth = 76f;

            var resetBtn = theme.CreateButton("ResetDefault", filterRow, "恢复默认", () =>
            {
                if (session.Actor != null) session.SelectCharacter(session.Actor.CharacterId, live: false);
            }, PrismUiTheme.CardBg, PrismUiTheme.TextSecondary, 12, false, theme.PillSprite, 32f);
            resetBtn.GetComponent<LayoutElement>().preferredWidth = 76f;

            wardrobeCountText = theme.CreateText("Count", filterRow, "0 项", 11, PrismUiTheme.TextMuted, false, TextAnchor.MiddleRight);
            wardrobeCountText.gameObject.AddComponent<LayoutElement>().flexibleWidth = 1f;

            // Search bar
            searchInput = theme.CreateInputField("SearchInput", page, "搜索原名 / 偶像名 / 编号 / 代码...", v =>
            {
                searchQuery = (v ?? "").Trim();
                RefreshWardrobeGrid(resetScroll: true);
            }, 32f);

            // Virtualized Grid Container (flexibleHeight = 1)
            var (gridScroll, _) = theme.CreateVerticalScroll("VirtualWardrobeScroll", page);
            virtualGridContainer = gridScroll.gameObject;
            var gridLe = virtualGridContainer.AddComponent<LayoutElement>();
            gridLe.flexibleHeight = 1f;
            gridLe.minHeight = 200f;
            wardrobeGrid = virtualGridContainer.AddComponent<PrismVirtualGrid>();
            wardrobeGrid.Initialize(theme, session.Icons, gridScroll, columns: 3, cellWidth: 124f, cellHeight: 138f, spacing: 7f);

            // SwitchModel Container (shown only when SwitchModels sub-tab is active)
            var (swScroll, swContent) = theme.CreateVerticalScroll("SwitchModelScroll", page);
            switchModelContainer = swScroll.gameObject;
            var swLe = switchModelContainer.AddComponent<LayoutElement>();
            swLe.flexibleHeight = 1f;
            swLe.minHeight = 200f;
            switchModelContent = swContent;
            var swVlg = swContent.gameObject.AddComponent<VerticalLayoutGroup>();
            swVlg.spacing = 8f;
            swVlg.padding = new RectOffset(4, 4, 4, 4);
            swVlg.childControlWidth = true;
            swVlg.childControlHeight = true;
            swVlg.childForceExpandWidth = true;
            swVlg.childForceExpandHeight = false;
            swContent.gameObject.AddComponent<ContentSizeFitter>().verticalFit = ContentSizeFitter.FitMode.PreferredSize;
            switchModelContainer.SetActive(false);

            return page.gameObject;
        }

        public void ScrollIdolStripToSelected(int? charaIdOverride = null)
        {
            if (!idolStripScroll || !idolStripContent) return;
            int targetId = charaIdOverride ?? (session?.Actor?.CharacterId ?? -1);
            if (targetId <= 0 || !idolChipRects.TryGetValue(targetId, out var chipRect) || !chipRect) return;

            Canvas.ForceUpdateCanvases();
            LayoutRebuilder.ForceRebuildLayoutImmediate(idolStripContent);
            float viewportW = idolStripScroll.viewport ? idolStripScroll.viewport.rect.width : 410f;
            if (viewportW <= 1f) viewportW = 410f;
            float contentW = idolStripContent.rect.width;
            if (contentW <= 1f) contentW = 4f + idolChipRects.Count * 68f;
            float maxScroll = Mathf.Max(0f, contentW - viewportW);
            if (maxScroll <= 1f)
            {
                idolStripScroll.horizontalNormalizedPosition = 0f;
                lastScrolledIdolId = targetId;
                return;
            }

            // Use layout index as deterministic fallback if anchoredPosition hasn't settled yet
            int idx = chipRect.GetSiblingIndex();
            float chipWidth = chipRect.rect.width > 1f ? chipRect.rect.width : 62f;
            float chipCenter = chipRect.anchoredPosition.x > 0.5f
                ? chipRect.anchoredPosition.x
                : (4f + idx * (chipWidth + 6f) + chipWidth * 0.5f);
            // Snap to chip boundaries so the 6 visible chips sit cleanly without mid-face edge cuts
            float desiredLeft = Mathf.Clamp(chipCenter - viewportW * 0.5f, 0f, maxScroll);
            float stride = chipWidth + 6f;
            float snappedLeft = Mathf.Clamp(Mathf.Round(desiredLeft / stride) * stride, 0f, maxScroll);
            idolStripScroll.horizontalNormalizedPosition = Mathf.Clamp01(snappedLeft / maxScroll);
            lastScrolledIdolId = targetId;
        }

        public void SetAllowCrossCharacter(bool allow)
        {
            AllowCrossCharacter = allow;
            if (session?.Wardrobe != null)
                session.Wardrobe.AllowCrossCharacter = allow;
            if (crossModeBtn)
            {
                var lbl = crossModeBtn.GetComponentInChildren<Text>(true);
                if (lbl) lbl.text = allow ? "全员跨穿: 开" : "仅当前角色";
                PrismUiTheme.SetButtonStyle(crossModeBtn,
                    allow ? PrismUiTheme.AccentGold : PrismUiTheme.CardWhiteBg,
                    allow ? Color.white : PrismUiTheme.TextPrimary);
            }
            RefreshWardrobeGrid(resetScroll: true);
        }

        public void ToggleCrossCharacterMode() => SetAllowCrossCharacter(!AllowCrossCharacter);

        public void SelectWardrobeCategory(PrismWardrobeCategory category)
        {
            ActiveCategory = category;
            foreach (var kv in categoryButtons)
            {
                bool active = kv.Key == category;
                PrismUiTheme.SetButtonStyle(kv.Value,
                    active ? PrismUiTheme.AccentBlue : PrismUiTheme.CardBg,
                    active ? Color.white : PrismUiTheme.TextSecondary);
            }
            UpdateSwitchCategoryBadge();
            bool isSwitch = category == PrismWardrobeCategory.SwitchModels;
            if (virtualGridContainer) virtualGridContainer.SetActive(!isSwitch);
            if (switchModelContainer) switchModelContainer.SetActive(isSwitch);
            if (unequipBtn) unequipBtn.interactable = TryCategoryToSlot(category, out _);

            if (isSwitch) RefreshSwitchModelsView();
            else RefreshWardrobeGrid(resetScroll: true);
        }

        void UpdateSwitchCategoryBadge()
        {
            if (!categoryButtons.TryGetValue(PrismWardrobeCategory.SwitchModels, out var btn) || !btn) return;
            int swCount = session?.Actor != null ? session.Actor.GetSwitchModels().Count : 0;
            var lbl = btn.GetComponentInChildren<Text>(true);
            if (lbl) lbl.text = swCount > 0 ? $"部件({swCount})" : "部件切换";
            bool active = ActiveCategory == PrismWardrobeCategory.SwitchModels;
            if (!active)
            {
                PrismUiTheme.SetButtonStyle(btn,
                    swCount > 0 ? PrismUiTheme.CardSelectedBg : PrismUiTheme.CardBg,
                    swCount > 0 ? PrismUiTheme.AccentGold : PrismUiTheme.TextSecondary);
            }
        }

        public void RefreshWardrobeGrid(bool resetScroll)
        {
            if (!uiBuilt || session?.Actor == null) return;
            UpdateSwitchCategoryBadge();
            if (ActiveCategory == PrismWardrobeCategory.SwitchModels)
            {
                RefreshSwitchModelsView();
                return;
            }

            var actor = session.Actor;
            var wardrobe = actor.Wardrobe;
            int currentChara = actor.CharacterId;
            string q = searchQuery;
            var list = new List<PrismGridItem>(256);
            string selectedKey = "";

            string CharaLabel(int cid)
            {
                var c = session.Catalog.GetCharacter(cid);
                return c != null ? c.nameZh : ("#" + cid);
            }
            Color CharaAccent(int cid)
            {
                var c = session.Catalog.GetCharacter(cid);
                return c != null && ColorUtility.TryParseHtmlString(c.colorCode, out var col) ? col : PrismUiTheme.AccentCyan;
            }
            bool MatchesQuery(string a, string b, string c = null, string d = null)
            {
                if (string.IsNullOrEmpty(q)) return true;
                return (a != null && a.IndexOf(q, StringComparison.OrdinalIgnoreCase) >= 0) ||
                       (b != null && b.IndexOf(q, StringComparison.OrdinalIgnoreCase) >= 0) ||
                       (c != null && c.IndexOf(q, StringComparison.OrdinalIgnoreCase) >= 0) ||
                       (d != null && d.IndexOf(q, StringComparison.OrdinalIgnoreCase) >= 0);
            }
            static string PickDisplayName(string shortName, string fullName, string fallback)
            {
                if (!string.IsNullOrEmpty(shortName)) return shortName;
                if (!string.IsNullOrEmpty(fullName)) return fullName;
                return fallback ?? "";
            }

            switch (ActiveCategory)
            {
                case PrismWardrobeCategory.CostumeSets:
                {
                    var costumeById = session.Catalog.Ui.costumes.ToDictionary(e => e.id);
                    var hairById = session.Catalog.Ui.hairstyles.ToDictionary(e => e.id);
                    foreach (var s in session.Catalog.Ui.costumeSets)
                    {
                        if (!costumeById.TryGetValue(s.costumeId, out var c)) continue;
                        if (!AllowCrossCharacter && c.charaId != currentChara) continue;
                        if (string.Equals(c.dressModule, wardrobe.dressModule, StringComparison.OrdinalIgnoreCase) &&
                            s.hairstyleId == wardrobe.hairstyleId)
                            selectedKey = "set_" + s.id;
                        string owner = CharaLabel(c.charaId);
                        string title = PickDisplayName(s.shortName, s.name, PickDisplayName(c.shortName, c.name, c.prefabCode));
                        if (!MatchesQuery(s.name, c.prefabCode, owner, s.id.ToString())) continue;
                        bool hasSw = (c.switchIds != null && c.switchIds.Count > 0) ||
                            (hairById.TryGetValue(s.hairstyleId, out var sh) && sh.switchIds != null && sh.switchIds.Count > 0);
                        string sub = hasSw ? (owner + "·可切部件") : owner;
                        list.Add(new PrismGridItem
                        {
                            key = "set_" + s.id,
                            numericId = s.id,
                            title = title,
                            subtitle = sub,
                            iconBundle = c.iconBundle,
                            accentColor = CharaAccent(c.charaId),
                            isCrossCharacter = c.charaId != currentChara,
                            payload = s
                        });
                    }
                    break;
                }
                case PrismWardrobeCategory.Costumes:
                {
                    selectedKey = wardrobe.dressModule;
                    foreach (var c in session.Catalog.Ui.costumes)
                    {
                        if (!AllowCrossCharacter && c.charaId != currentChara) continue;
                        string owner = CharaLabel(c.charaId);
                        string title = PickDisplayName(c.shortName, c.name, c.prefabCode);
                        if (!MatchesQuery(c.name, c.prefabCode, owner + " " + c.dressModule, c.id.ToString())) continue;
                        bool hasSw = c.switchIds != null && c.switchIds.Count > 0;
                        string sub = hasSw ? (owner + "·可切部件") : owner;
                        list.Add(new PrismGridItem
                        {
                            key = c.dressModule,
                            numericId = c.id,
                            title = title,
                            subtitle = sub,
                            iconBundle = c.iconBundle,
                            accentColor = CharaAccent(c.charaId),
                            isCrossCharacter = c.charaId != currentChara,
                            payload = c
                        });
                    }
                    break;
                }
                case PrismWardrobeCategory.Hairstyles:
                {
                    selectedKey = "hair_" + wardrobe.hairstyleId;
                    foreach (var h in session.Catalog.Ui.hairstyles)
                    {
                        if (!AllowCrossCharacter && h.charaId != currentChara) continue;
                        string owner = CharaLabel(h.charaId);
                        string title = PickDisplayName(h.shortName, h.name, $"发型 #{h.hairId:000}");
                        if (!MatchesQuery(h.name, h.hairModule, owner, h.id.ToString() + " #" + h.hairId.ToString("000"))) continue;
                        string tag = h.headWearId > 0
                            ? "·含帽饰"
                            : (h.hairAcceModules != null && h.hairAcceModules.Count > 0 ? "·含发饰" : "");
                        if (h.switchIds != null && h.switchIds.Count > 0) tag += "·可切";
                        list.Add(new PrismGridItem
                        {
                            key = "hair_" + h.id,
                            numericId = h.id,
                            title = title,
                            subtitle = owner + tag,
                            iconBundle = h.iconBundle,
                            accentColor = CharaAccent(h.charaId),
                            isCrossCharacter = h.charaId != currentChara,
                            payload = h
                        });
                    }
                    break;
                }
                default:
                {
                    if (TryCategoryToSlot(ActiveCategory, out var slot))
                    {
                        wardrobe.accessories.TryGetValue(slot, out selectedKey);
                        bool freeCrossSlot = slot == PrismAccessorySlot.Makeup ||
                            slot == PrismAccessorySlot.LeftContactLens ||
                            slot == PrismAccessorySlot.RightContactLens;
                        foreach (var a in session.Catalog.Ui.accessories)
                        {
                            if (a.accessoryType != (int)slot) continue;
                            if (!AllowCrossCharacter && !freeCrossSlot && !a.isCommon && a.charaId != currentChara) continue;
                            string owner = a.isCommon ? "通用" : CharaLabel(a.charaId);
                            string title = PickDisplayName(a.shortName, a.name, string.IsNullOrEmpty(a.prefabCode) ? ("#" + a.id) : a.prefabCode);
                            if (!MatchesQuery(a.name, a.prefabCode, owner + " " + a.acceModule, a.id.ToString())) continue;
                            bool hasSw = a.switchIds != null && a.switchIds.Count > 0;
                            list.Add(new PrismGridItem
                            {
                                key = a.acceModule,
                                numericId = a.id,
                                title = title,
                                subtitle = hasSw ? (owner + "·可切部件") : owner,
                                iconBundle = a.iconBundle,
                                accentColor = a.isCommon ? PrismUiTheme.AccentCyan : CharaAccent(a.charaId),
                                isCrossCharacter = !a.isCommon && a.charaId != currentChara,
                                payload = a
                            });
                        }
                    }
                    break;
                }
            }

            if (wardrobeCountText) wardrobeCountText.text = $"{list.Count:N0} 项";
            wardrobeGrid.SetItems(list, selectedKey, OnWardrobeItemClicked, resetScroll);
        }

        void OnWardrobeItemClicked(PrismGridItem item)
        {
            if (item == null || session?.Wardrobe == null) return;
            try
            {
                if (item.payload is CatalogCostumeSetEntry setEntry)
                {
                    session.Wardrobe.WearCostumeSet(setEntry.id, keepCurrentCharacter: AllowCrossCharacter);
                }
                else if (item.payload is CatalogCostumeEntry costume)
                {
                    session.Wardrobe.SetDress(costume.id, allowCrossCharacter: AllowCrossCharacter);
                }
                else if (item.payload is CatalogHairstyleEntry hair)
                {
                    session.Wardrobe.SetHair(hair.id, allowCrossCharacter: AllowCrossCharacter);
                }
                else if (item.payload is CatalogAccessoryEntry acce && TryCategoryToSlot(ActiveCategory, out var slot))
                {
                    session.Wardrobe.SetAccessory(slot, acce.id, allowCrossCharacter: AllowCrossCharacter);
                }
                session.NotifyExternalStateChange();
                int swCount = session.Actor != null ? session.Actor.GetSwitchModels().Count : 0;
                string swHint = swCount > 0 ? $" · 含 {swCount} 组可切部件(点「部件」)" : "";
                ShowStatus($"已换装: {item.title} ({session.Wardrobe.LastSwapMilliseconds:F0}ms){swHint}");
            }
            catch (Exception ex)
            {
                Debug.LogWarning("[283World] Wardrobe swap error: " + ex.Message);
                ShowStatus("换装失败: " + ex.Message);
            }
        }

        void UnequipCurrentAccessorySlot()
        {
            if (!TryCategoryToSlot(ActiveCategory, out var slot) || session?.Wardrobe == null) return;
            session.Wardrobe.SetAccessory(slot, null);
            session.NotifyExternalStateChange();
            ShowStatus("已卸下当前饰品槽位");
        }

        void RefreshSwitchModelsView()
        {
            if (!switchModelContent || session?.Actor == null) return;
            ClearChildren(switchModelContent);

            var w = session.Actor.Wardrobe;
            var chara = session.Catalog.GetCharacter(w.charaId);
            var dressEntry = session.Catalog.Ui.costumes.FirstOrDefault(c => string.Equals(c.dressModule, w.dressModule, StringComparison.OrdinalIgnoreCase));
            var hairEntry = session.Catalog.Ui.hairstyles.FirstOrDefault(h => h.id == w.hairstyleId);
            string dressLabel = dressEntry != null && !string.IsNullOrEmpty(dressEntry.shortName) ? dressEntry.shortName : w.dressModule;
            string hairLabel = hairEntry != null && !string.IsNullOrEmpty(hairEntry.shortName) ? hairEntry.shortName : w.hairModule;
            string leftEye = w.accessories.TryGetValue(PrismAccessorySlot.LeftContactLens, out var l) ? l : "原瞳";
            string rightEye = w.accessories.TryGetValue(PrismAccessorySlot.RightContactLens, out var r) ? r : "原瞳";
            string makeup = w.accessories.TryGetValue(PrismAccessorySlot.Makeup, out var mk) ? mk : "默认妆容";

            var summaryCard = theme.CreatePanel("CurrentMixCard", switchModelContent, PrismUiTheme.CardBg, theme.CardSprite);
            var sumVlg = summaryCard.gameObject.AddComponent<VerticalLayoutGroup>();
            sumVlg.padding = new RectOffset(10, 10, 8, 8);
            sumVlg.spacing = 4f;
            sumVlg.childControlWidth = true;
            sumVlg.childControlHeight = true;
            sumVlg.childForceExpandWidth = true;
            sumVlg.childForceExpandHeight = false;
            summaryCard.gameObject.AddComponent<ContentSizeFitter>().verticalFit = ContentSizeFitter.FitMode.PreferredSize;

            var sHead = theme.CreateText("SumHead", summaryCard.transform, $"当前穿搭总览 · {chara?.nameZh}", 13, PrismUiTheme.AccentCyan, true);
            sHead.gameObject.AddComponent<LayoutElement>().preferredHeight = 20f;
            switchSummaryText = theme.CreateText("SumBody", summaryCard.transform,
                $"服装: {dressLabel}\n发型: {hairLabel}\n左眼美瞳: {leftEye}\n右眼美瞳: {rightEye}\n妆容: {makeup}",
                11, PrismUiTheme.TextSecondary, false, TextAnchor.UpperLeft);
            switchSummaryText.gameObject.AddComponent<LayoutElement>().preferredHeight = 82f;

            theme.CreateSectionHeader(switchModelContent, "服装与配饰部件开关 (SwitchModel)");

            var switches = session.Actor.GetSwitchModels();
            if (wardrobeCountText) wardrobeCountText.text = $"{switches.Count} 组部件";
            if (switches.Count == 0)
            {
                var empty = theme.CreateText("Empty", switchModelContent, "当前服装组合无可切换子部件（试试带包袋/鞋履/帽饰的服装）",
                    12, PrismUiTheme.TextMuted, false, TextAnchor.MiddleLeft);
                empty.gameObject.AddComponent<LayoutElement>().preferredHeight = 36f;
                return;
            }

            foreach (var sw in switches)
            {
                var card = theme.CreatePanel("Sw_" + sw.Id, switchModelContent, PrismUiTheme.CardBg, theme.CardSprite);
                var cVlg = card.gameObject.AddComponent<VerticalLayoutGroup>();
                cVlg.padding = new RectOffset(10, 10, 8, 8);
                cVlg.spacing = 6f;
                cVlg.childControlWidth = true;
                cVlg.childControlHeight = true;
                cVlg.childForceExpandWidth = true;
                cVlg.childForceExpandHeight = false;
                card.gameObject.AddComponent<ContentSizeFitter>().verticalFit = ContentSizeFitter.FitMode.PreferredSize;

                bool isShoes = sw.Id.Equals("Shoes", StringComparison.OrdinalIgnoreCase);
                string swTitle = isShoes ? $"鞋履切换 ({sw.Id})" : $"{sw.Id}  ({sw.Module})";
                var title = theme.CreateText("Title", card.transform, swTitle, 12, PrismUiTheme.TextPrimary, true);
                title.gameObject.AddComponent<LayoutElement>().preferredHeight = 18f;

                var row = PrismUiTheme.CreateRect("Units", card.transform);
                row.gameObject.AddComponent<LayoutElement>().preferredHeight = 30f;
                var hlg = row.gameObject.AddComponent<HorizontalLayoutGroup>();
                hlg.spacing = 6f;
                hlg.childControlWidth = true;
                hlg.childControlHeight = true;
                hlg.childForceExpandWidth = true;

                for (int u = 0; u < sw.UnitCount; u++)
                {
                    int unitIdx = u;
                    string swKey = sw.Key;
                    bool isSel = sw.Selected == unitIdx;
                    string label = isShoes && sw.UnitCount == 2
                        ? (unitIdx == 0 ? "室外鞋 (Live)" : "室内鞋 (日常)")
                        : (sw.UnitCount == 2 ? (unitIdx == 0 ? "形态 A (默认)" : "形态 B (切换)") : $"形态 {unitIdx + 1}");
                    theme.CreateButton($"Unit_{u}", row, label, () =>
                    {
                        session.Wardrobe.SetSwitchModel(swKey, unitIdx);
                        RefreshSwitchModelsView();
                        ShowStatus($"部件 {sw.Id} 已切换至 {label}");
                    }, isSel ? PrismUiTheme.AccentBlue : PrismUiTheme.CardWhiteBg, isSel ? Color.white : PrismUiTheme.TextPrimary, 12, isSel, theme.PillSprite, 30f);
                }
            }
        }

        static bool TryCategoryToSlot(PrismWardrobeCategory cat, out PrismAccessorySlot slot)
        {
            switch (cat)
            {
                case PrismWardrobeCategory.Glasses: slot = PrismAccessorySlot.Glasses; return true;
                case PrismWardrobeCategory.Earrings: slot = PrismAccessorySlot.Earrings; return true;
                case PrismWardrobeCategory.Makeup: slot = PrismAccessorySlot.Makeup; return true;
                case PrismWardrobeCategory.RightContactLens: slot = PrismAccessorySlot.RightContactLens; return true;
                case PrismWardrobeCategory.LeftContactLens: slot = PrismAccessorySlot.LeftContactLens; return true;
                case PrismWardrobeCategory.TeethJewelry: slot = PrismAccessorySlot.TeethJewelry; return true;
                default: slot = default; return false;
            }
        }

        // =========================================================================
        // TAB 2: POSE, REAL SEAT ANCHORS, EXPRESSION & GAZE
        // =========================================================================
        GameObject BuildPoseFaceTab(Transform drawerParent)
        {
            var (scroll, content) = theme.CreateVerticalScroll("Tab_PoseFace", drawerParent);
            PrismUiTheme.Stretch(scroll.GetComponent<RectTransform>(), 10f, 10f, 14f, 10f);
            var vlg = content.gameObject.AddComponent<VerticalLayoutGroup>();
            vlg.spacing = 7f;
            vlg.padding = new RectOffset(2, 6, 4, 16);
            vlg.childControlWidth = true;
            vlg.childControlHeight = true;
            vlg.childForceExpandWidth = true;
            vlg.childForceExpandHeight = false;
            content.gameObject.AddComponent<ContentSizeFitter>().verticalFit = ContentSizeFitter.FitMode.PreferredSize;

            BuildVividControls(content);

            theme.CreateSectionHeader(content, "摆拍落点");
            anchorButtonsRoot = PrismUiTheme.CreateRect("AnchorsGrid", content);
            var aGrid = anchorButtonsRoot.gameObject.AddComponent<GridLayoutGroup>();
            aGrid.constraint = GridLayoutGroup.Constraint.FixedColumnCount;
            aGrid.constraintCount = 2;
            aGrid.cellSize = new Vector2(192f, 32f);
            aGrid.spacing = new Vector2(6f, 6f);
            anchorButtonsRoot.gameObject.AddComponent<ContentSizeFitter>().verticalFit = ContentSizeFitter.FitMode.PreferredSize;

            theme.CreateSectionHeader(content, "动作模式与坐姿折裙");
            var mRow = PrismUiTheme.CreateRect("MotionRow", content);
            mRow.gameObject.AddComponent<LayoutElement>().preferredHeight = 32f;
            var mHlg = mRow.gameObject.AddComponent<HorizontalLayoutGroup>();
            mHlg.spacing = 6f;
            mHlg.childControlWidth = true;
            mHlg.childControlHeight = true;
            mHlg.childForceExpandWidth = true;

            AddMotionBtn(mRow, PrismMotionMode.Idle, "待机");
            AddMotionBtn(mRow, PrismMotionMode.Sit, "坐姿(自动折裙)");
            AddMotionBtn(mRow, PrismMotionMode.Photo, "拍照姿势");

            skirtFoldBadge = theme.CreateText("SkirtBadge", content, "坐姿折裙状态: 待机", 11, PrismUiTheme.TextSecondary);
            skirtFoldBadge.gameObject.AddComponent<LayoutElement>().preferredHeight = 18f;

            (poseTimeSlider, poseTimeValue) = theme.CreateSliderRow("PoseTime", content, "动作定格进度", 0f, 1f, 0.45f, "0.00", v =>
            {
                if (suppressCallbacks || session.Actor == null) return;
                var st = session.Actor.PoseAndFace.State;
                st.normalizedTime = v;
                st.freeze = true;
                session.Actor.PoseAndFace.Apply(st);
            });

            BuildMotionCategories(content);

            theme.CreateSectionHeader(content, "视线跟踪");
            var gRow = PrismUiTheme.CreateRect("GazeRow", content);
            gRow.gameObject.AddComponent<LayoutElement>().preferredHeight = 32f;
            var gHlg = gRow.gameObject.AddComponent<HorizontalLayoutGroup>();
            gHlg.spacing = 6f;
            gHlg.childControlWidth = true;
            gHlg.childControlHeight = true;
            gHlg.childForceExpandWidth = true;
            AddGazeBtn(gRow, PrismGazeMode.Camera, "看镜头");
            AddGazeBtn(gRow, PrismGazeMode.Neutral, "自由视线");
            AddGazeBtn(gRow, PrismGazeMode.Manual, "手动视线");

            var mgRoot = PrismUiTheme.CreateRect("ManualGaze", content);
            manualGazeRow = mgRoot.gameObject;
            var mgVlg = mgRoot.gameObject.AddComponent<VerticalLayoutGroup>();
            mgVlg.spacing = 4f;
            mgVlg.childControlWidth = true;
            mgVlg.childControlHeight = true;
            mgVlg.childForceExpandWidth = true;
            mgVlg.childForceExpandHeight = false;
            mgRoot.gameObject.AddComponent<ContentSizeFitter>().verticalFit = ContentSizeFitter.FitMode.PreferredSize;
            (gazeYawSlider, _) = theme.CreateSliderRow("GazeYaw", mgRoot, "视线左右 Yaw", -12f, 12f, 0f, "0.0°", _ => ApplyManualGaze());
            (gazePitchSlider, _) = theme.CreateSliderRow("GazePitch", mgRoot, "视线上下 Pitch", -7f, 7f, 0f, "0.0°", _ => ApplyManualGaze());

            theme.CreateSectionHeader(content, "快捷表情预设 (10 套官方)");
            var exprGrid = PrismUiTheme.CreateRect("ExprGrid", content);
            var eGlg = exprGrid.gameObject.AddComponent<GridLayoutGroup>();
            eGlg.constraint = GridLayoutGroup.Constraint.FixedColumnCount;
            eGlg.constraintCount = 2;
            eGlg.cellSize = new Vector2(192f, 28f);
            eGlg.spacing = new Vector2(5f, 5f);
            exprGrid.gameObject.AddComponent<ContentSizeFitter>().verticalFit = ContentSizeFitter.FitMode.PreferredSize;

            foreach (var kv in session.Catalog.Motions.faceNames.OrderBy(k => int.Parse(k.Key)))
            {
                int exprId = int.Parse(kv.Key);
                var btn = theme.CreateButton("Expr_" + exprId, exprGrid, $"{exprId}. {kv.Value}", () =>
                {
                    if (session.Actor == null) return;
                    session.Actor.PoseAndFace.SetExpression(exprId);
                    RefreshPoseTab();
                }, PrismUiTheme.CardBg, PrismUiTheme.TextPrimary, 12, false, theme.PillSprite, 28f);
                expressionButtons[exprId] = btn;
            }

            theme.CreateSectionHeader(content, "眉 / 眼 / 口型微调");
            (eyeCloseLSlider, _) = theme.CreateSliderRow("EyeCL", content, "左眼闭合", 0f, 1f, 0f, "0.00", _ => ApplyFaceSliders());
            (eyeSmileLSlider, _) = theme.CreateSliderRow("EyeSL", content, "左眼笑眼", 0f, 1f, 0f, "0.00", _ => ApplyFaceSliders());
            (eyeCloseRSlider, _) = theme.CreateSliderRow("EyeCR", content, "右眼闭合", 0f, 1f, 0f, "0.00", _ => ApplyFaceSliders());
            (eyeSmileRSlider, _) = theme.CreateSliderRow("EyeSR", content, "右眼笑眼", 0f, 1f, 0f, "0.00", _ => ApplyFaceSliders());
            (browSeriousSlider, _) = theme.CreateSliderRow("BrowSer", content, "眉形 · 严肃", 0f, 1f, 0f, "0.00", _ => ApplyFaceSliders());
            (browSadSlider, _) = theme.CreateSliderRow("BrowSad", content, "眉形 · 哀伤", 0f, 1f, 0f, "0.00", _ => ApplyFaceSliders());
            (browUpSlider, _) = theme.CreateSliderRow("BrowUp", content, "眉形 · 扬眉", 0f, 1f, 0f, "0.00", _ => ApplyFaceSliders());
            (mouthASlider, _) = theme.CreateSliderRow("MouthA", content, "口型 · 张口 (A)", 0f, 1f, 0f, "0.00", _ => ApplyFaceSliders());
            (mouthSmileSlider, _) = theme.CreateSliderRow("MouthSI", content, "口型 · 微笑 (SI)", 0f, 1f, 0f, "0.00", _ => ApplyFaceSliders());
            (mouthSurpSlider, _) = theme.CreateSliderRow("MouthSurp", content, "口型 · 惊讶", 0f, 1f, 0f, "0.00", _ => ApplyFaceSliders());

            return scroll.gameObject;
        }

        void AddMotionBtn(Transform parent, PrismMotionMode mode, string label)
        {
            motionButtons[mode] = theme.CreateButton("Mot_" + mode, parent, label, () =>
            {
                if (session.Actor == null) return;
                if (mode == PrismMotionMode.Photo)
                    session.Actor.PoseAndFace.SetPhotoPose("0", 0.42f);
                else
                    session.Actor.PoseAndFace.SetMotion(mode);
                RefreshPoseTab();
            }, PrismUiTheme.CardBg, PrismUiTheme.TextPrimary, 12, true, theme.PillSprite, 32f);
        }

        void AddGazeBtn(Transform parent, PrismGazeMode mode, string label)
        {
            gazeButtons[mode] = theme.CreateButton("Gaze_" + mode, parent, label, () =>
            {
                if (session.Actor == null) return;
                session.Actor.PoseAndFace.SetGaze(mode, gazeYawSlider ? gazeYawSlider.value : 0f, gazePitchSlider ? gazePitchSlider.value : 0f);
                RefreshPoseTab();
            }, PrismUiTheme.CardBg, PrismUiTheme.TextPrimary, 12, true, theme.PillSprite, 32f);
        }

        void PopulatePhotoPosesList(string filterQuery = null)
        {
            if (!photoPoseListContent) return;
            ClearChildren(photoPoseListContent);

            string q = (filterQuery ?? "").Trim();
            bool Matches(string text, string code) =>
                string.IsNullOrEmpty(q) ||
                (!string.IsNullOrEmpty(text) && text.IndexOf(q, StringComparison.OrdinalIgnoreCase) >= 0) ||
                (!string.IsNullOrEmpty(code) && code.IndexOf(q, StringComparison.OrdinalIgnoreCase) >= 0);

            var poseNames = session.Catalog.Motions.poseNames;

            // 1. Official named poses 0-7 + shared 100-102 (preserving official Chinese names)
            foreach (var kv in poseNames.OrderBy(k => int.Parse(k.Key)))
            {
                string key = kv.Key;
                string caption = $"[{key}] {kv.Value}  ·  官方拍照";
                if (!Matches(caption, key)) continue;
                theme.CreateButton("PoseKey_" + key, photoPoseListContent, caption, () =>
                {
                    if (session.Actor == null) return;
                    session.Actor.PoseAndFace.SetPhotoPose(key, 0.45f);
                    RefreshPoseTab();
                    ShowStatus($"拍照姿势: {kv.Value}");
                }, PrismUiTheme.CardSelectedBg, PrismUiTheme.TextPrimary, 11, true, theme.PillSprite, 28f);
            }

            // 2. All 77 official motp clips (showing unique loop/one-shot entries with official Chinese pose names preserved)
            for (int i = 0; i < session.Catalog.Motions.allMotpClips.Count; i++)
            {
                var clip = session.Catalog.Motions.allMotpClips[i];
                if (clip.clipName.EndsWith("_in", StringComparison.OrdinalIgnoreCase) ||
                    clip.clipName.EndsWith("_out", StringComparison.OrdinalIgnoreCase)) continue;
                string bundle = clip.bundle;
                string label = FormatOfficialPhotoPoseLabel(clip.clipName, poseNames);
                if (!Matches(label, clip.clipName)) continue;
                theme.CreateButton("Motp_" + i, photoPoseListContent, label, () =>
                {
                    if (session.Actor == null) return;
                    session.Actor.PoseAndFace.SetPhotoPose(bundle, 0.5f);
                    RefreshPoseTab();
                    ShowStatus($"拍照姿势: {label}");
                }, PrismUiTheme.CardBg, PrismUiTheme.TextSecondary, 11, false, theme.PillSprite, 28f);
            }
        }

        static string FormatOfficialPhotoPoseLabel(string clipName, Dictionary<string, string> poseNames)
        {
            // motp_01_00004_lp -> 官方中文名 "摆剪刀手 · 性格型01"
            var parts = clipName.Split('_');
            if (parts.Length >= 3 && parts[0].Equals("motp", StringComparison.OrdinalIgnoreCase) &&
                int.TryParse(parts[2], out int poseNum))
            {
                string groupTag = parts[1] == "00" ? "通用" : $"型{parts[1]}";
                string suffix = parts.Length >= 4 && parts[3].Equals("act", StringComparison.OrdinalIgnoreCase) ? " · 动作" : "";
                if (poseNames != null && poseNames.TryGetValue(poseNum.ToString(), out string officialName))
                    return $"{officialName} ({groupTag}{suffix})";
                return $"官方拍照 #{poseNum:000} ({groupTag}{suffix})";
            }
            return clipName.Replace("motp_", "官方拍照 ");
        }

        void ApplyManualGaze()
        {
            if (suppressCallbacks || session.Actor == null) return;
            session.Actor.PoseAndFace.SetGaze(PrismGazeMode.Manual, gazeYawSlider.value, gazePitchSlider.value);
        }

        void ApplyFaceSliders()
        {
            if (suppressCallbacks || session.Actor == null) return;
            var pf = session.Actor.PoseAndFace;
            pf.SetEye(true, eyeCloseLSlider.value, eyeSmileLSlider.value);
            pf.SetEye(false, eyeCloseRSlider.value, eyeSmileRSlider.value);
            pf.SetEyebrows(new Dictionary<string, float>
            {
                ["eyebrow_L_serious"] = browSeriousSlider.value,
                ["eyebrow_R_serious"] = browSeriousSlider.value,
                ["eyebrow_L_sad"] = browSadSlider.value,
                ["eyebrow_R_sad"] = browSadSlider.value,
                ["eyebrow_L_up"] = browUpSlider.value,
                ["eyebrow_R_up"] = browUpSlider.value
            });
            pf.SetEmotionMouth(new Dictionary<string, float>
            {
                ["SI"] = mouthSmileSlider.value,
                ["mouth_surp"] = mouthSurpSlider.value
            }, closed: mouthASlider.value < 0.02f && mouthSurpSlider.value < 0.02f);
            pf.SetVowels(mouthASlider.value, 0f, 0f, 0f, 0f);
        }

        void RefreshPoseTab()
        {
            if (!uiBuilt || session?.Actor == null) return;

            // Rebuild anchor buttons for active location
            if (anchorButtonsRoot && session.locationRegistry?.ActiveLocation != null)
            {
                ClearChildren(anchorButtonsRoot);
                anchorButtons.Clear();
                var activeAnchor = session.locationRegistry.ActiveAnchor;
                foreach (var anchor in session.locationRegistry.ActiveLocation.anchors)
                {
                    var captured = anchor;
                    bool selected = activeAnchor != null && activeAnchor.id == anchor.id;
                    string tag = anchor.isSeated ? "[坐] " : "[站] ";
                    var btn = theme.CreateButton("Anchor_" + anchor.id, anchorButtonsRoot, tag + anchor.displayName, () =>
                    {
                        session.ApplyAnchor(captured, autoSwitchPose: true, snapCamera: true);
                        ShowStatus("已切换点位: " + captured.displayName);
                    }, selected ? PrismUiTheme.AccentBlue : PrismUiTheme.CardBg, selected ? Color.white : PrismUiTheme.TextPrimary, 12, selected, theme.PillSprite, 32f);
                    anchorButtons[anchor.id] = btn;
                }
            }

            var pf = session.Actor.PoseAndFace;
            var st = pf.State;
            foreach (var kv in motionButtons)
                PrismUiTheme.SetButtonStyle(kv.Value, kv.Key == st.motion ? PrismUiTheme.AccentBlue : PrismUiTheme.CardBg,
                    kv.Key == st.motion ? Color.white : PrismUiTheme.TextPrimary);
            foreach (var kv in gazeButtons)
                PrismUiTheme.SetButtonStyle(kv.Value, kv.Key == st.gaze ? PrismUiTheme.AccentBlue : PrismUiTheme.CardBg,
                    kv.Key == st.gaze ? Color.white : PrismUiTheme.TextPrimary);
            foreach (var kv in expressionButtons)
                PrismUiTheme.SetButtonStyle(kv.Value, kv.Key == st.expression ? PrismUiTheme.CardSelectedBg : PrismUiTheme.CardBg,
                    kv.Key == st.expression ? PrismUiTheme.AccentCyan : PrismUiTheme.TextPrimary);

            if (manualGazeRow) manualGazeRow.SetActive(st.gaze == PrismGazeMode.Manual);
            if (poseTimeSlider)
            {
                poseTimeSlider.SetValueWithoutNotify(st.normalizedTime);
                PrismUiTheme.SyncSliderFillVisibility(poseTimeSlider);
                if (poseTimeValue) poseTimeValue.text = st.normalizedTime.ToString("0.00");
            }
            RefreshVividPanel();
            if (skirtFoldBadge)
            {
                skirtFoldBadge.text = st.motion == PrismMotionMode.Sit
                    ? (pf.AnimatedSkirtBones > 0 ? $"坐姿折裙: 已启用 admot ({pf.AnimatedSkirtBones} 骨骼)" : "坐姿折裙: 常规坐姿布料")
                    : "坐姿折裙: 仅坐姿自动联动";
            }
        }

        // =========================================================================
        // TAB 3: LIGHTING, QUALITY & 283 WORLD TELEPORT REGISTRY
        // =========================================================================
        GameObject BuildSceneLightingTab(Transform drawerParent)
        {
            var (scroll, content) = theme.CreateVerticalScroll("Tab_SceneLighting", drawerParent);
            PrismUiTheme.Stretch(scroll.GetComponent<RectTransform>(), 10f, 10f, 14f, 10f);
            var vlg = content.gameObject.AddComponent<VerticalLayoutGroup>();
            vlg.spacing = 8f;
            vlg.padding = new RectOffset(2, 6, 4, 16);
            vlg.childControlWidth = true;
            vlg.childControlHeight = true;
            vlg.childForceExpandWidth = true;
            vlg.childForceExpandHeight = false;
            content.gameObject.AddComponent<ContentSizeFitter>().verticalFit = ContentSizeFitter.FitMode.PreferredSize;

            theme.CreateSectionHeader(content, "四态光影一键切换");
            var lGrid = PrismUiTheme.CreateRect("LightingGrid", content);
            var lGlg = lGrid.gameObject.AddComponent<GridLayoutGroup>();
            lGlg.constraint = GridLayoutGroup.Constraint.FixedColumnCount;
            lGlg.constraintCount = 2;
            lGlg.cellSize = new Vector2(192f, 36f);
            lGlg.spacing = new Vector2(6f, 6f);
            lGrid.gameObject.AddComponent<ContentSizeFitter>().verticalFit = ContentSizeFitter.FitMode.PreferredSize;

            AddLightingBtn(lGrid, LightingPreset.Day, "白昼 · 00018");
            AddLightingBtn(lGrid, LightingPreset.Evening, "黄昏 · 00351");
            AddLightingBtn(lGrid, LightingPreset.NightLightsOn, "夜亮 · 00319");
            AddLightingBtn(lGrid, LightingPreset.NightDark, "夜灭 · 00320");
            AddLightingBtn(lGrid, LightingPreset.StageLive, "舞台 · Live 光效");

            theme.CreateSectionHeader(content, "光照、树影与人物明暗");
            (sunYawSlider, sunYawValText) = theme.CreateSliderRow("SunYaw", content, "太阳方向偏移", -180f, 180f, 0f, "0°", _ => ApplyLightingSliders());
            (sunPitchSlider, sunPitchValText) = theme.CreateSliderRow("SunPitch", content, "太阳高度角", 8f, 80f, 43f, "0°", _ => ApplyLightingSliders());
            (sunIntSlider, sunIntValText) = theme.CreateSliderRow("SunInt", content, "阳光强度倍率", 0.2f, 2.0f, 1.0f, "0.00x", _ => ApplyLightingSliders());
            (shadowStrSlider, shadowStrValText) = theme.CreateSliderRow("ShadowStr", content, "树影与阴影浓淡", 0f, 1.0f, 0.56f, "0.00", _ => ApplyLightingSliders());
            (charBrightSlider, charBrightValText) = theme.CreateSliderRow("CharBright", content, "人物整体明暗", 0.40f, 1.60f, 1.00f, "0.00x", _ => ApplyLightingSliders());
            (faceFillSlider, faceFillValText) = theme.CreateSliderRow("FaceFill", content, "人物正面温柔补光", 0f, 1.5f, 0.00f, "0.00", _ => ApplyLightingSliders());

            theme.CreateButton("ResetSunBtn", content, "恢复当前时段默认光影", () =>
            {
                session.environmentController?.ResetLightingOverrides();
                RefreshSceneLightingTab();
                ShowStatus("已恢复当前时段默认光影与树影");
            }, PrismUiTheme.CardBg, PrismUiTheme.TextSecondary, 12, false, theme.PillSprite, 30f);

            theme.CreateSectionHeader(content, "人物自阴影与浅色布料立体感");
            var ssToggleRow = PrismUiTheme.CreateRect("SelfShadowToggleRow", content);
            ssToggleRow.gameObject.AddComponent<LayoutElement>().preferredHeight = 32f;
            var ssToggleHlg = ssToggleRow.gameObject.AddComponent<HorizontalLayoutGroup>();
            ssToggleHlg.spacing = 6f;
            ssToggleHlg.childControlWidth = true;
            ssToggleHlg.childControlHeight = true;
            ssToggleHlg.childForceExpandWidth = true;

            charSelfShadowBtn = theme.CreateButton("SelfShadowToggle", ssToggleRow, "人物自阴影: 开启", () =>
            {
                var env = session.environmentController;
                if (!env) return;
                env.SetCharacterShadowTuning(!env.CharacterSelfShadowsEnabled, env.CharacterShadowFollowSun,
                    env.CharacterShadowYawDeg, env.CharacterShadowPitchDeg, env.CharacterShadowSharpness, env.MatteClothProtectEnabled);
                RefreshSceneLightingTab();
                ShowStatus(env.CharacterSelfShadowsEnabled ? "人物自阴影已开启" : "人物自阴影已关闭");
            }, PrismUiTheme.CardSelectedBg, PrismUiTheme.AccentCyan, 12, true, theme.PillSprite, 32f);

            charShadowDirBtn = theme.CreateButton("SelfShadowDir", ssToggleRow, "方向: 随镜头侧光", () =>
            {
                var env = session.environmentController;
                if (!env) return;
                env.SetCharacterShadowTuning(env.CharacterSelfShadowsEnabled, !env.CharacterShadowFollowSun,
                    env.CharacterShadowYawDeg, env.CharacterShadowPitchDeg, env.CharacterShadowSharpness, env.MatteClothProtectEnabled);
                RefreshSceneLightingTab();
                ShowStatus(env.CharacterShadowFollowSun ? "人物自阴影已改为跟随场景太阳" : "人物自阴影已改为随镜头斜侧光");
            }, PrismUiTheme.CardBg, PrismUiTheme.TextPrimary, 12, true, theme.PillSprite, 32f);

            matteClothProtectBtn = theme.CreateButton("MatteClothProtect", content, "浅色布料防过曝 (护影): 开启", () =>
            {
                var env = session.environmentController;
                if (!env) return;
                env.SetCharacterShadowTuning(env.CharacterSelfShadowsEnabled, env.CharacterShadowFollowSun,
                    env.CharacterShadowYawDeg, env.CharacterShadowPitchDeg, env.CharacterShadowSharpness, !env.MatteClothProtectEnabled);
                RefreshSceneLightingTab();
                ShowStatus(env.MatteClothProtectEnabled ? "已开启浅色布料防过曝，恢复白衣明暗层次" : "已关闭浅色布料防过曝（原始高光加法）");
            }, PrismUiTheme.CardSelectedBg, PrismUiTheme.AccentCyan, 12, true, theme.PillSprite, 30f);

            (charShadowYawSlider, charShadowYawValText) = theme.CreateSliderRow("CharShadowYaw", content, "自阴影水平侧光角", -90f, 90f, -24f, "0°", _ => ApplyCharacterShadowSliders());
            (charShadowPitchSlider, charShadowPitchValText) = theme.CreateSliderRow("CharShadowPitch", content, "自阴影竖直高度角", 8f, 75f, 32f, "0°", _ => ApplyCharacterShadowSliders());
            (charShadowSharpSlider, charShadowSharpValText) = theme.CreateSliderRow("CharShadowSharp", content, "自阴影边缘锐度", 0f, 1f, 0.55f, "0.00", _ => ApplyCharacterShadowSliders());

            theme.CreateSectionHeader(content, "283 事务所日常 BGM");
            bgmTrackText = theme.CreateText("BgmTrackLabel", content, "♪ 悠闲茶歇 · 事务所日常", 12, PrismUiTheme.AccentBlue, true, TextAnchor.MiddleLeft);
            bgmTrackText.gameObject.AddComponent<LayoutElement>().preferredHeight = 22f;

            var bgmRow = PrismUiTheme.CreateRect("BgmRow", content);
            bgmRow.gameObject.AddComponent<LayoutElement>().preferredHeight = 32f;
            var bgmHlg = bgmRow.gameObject.AddComponent<HorizontalLayoutGroup>();
            bgmHlg.spacing = 6f;
            bgmHlg.childControlWidth = true;
            bgmHlg.childControlHeight = true;
            bgmHlg.childForceExpandWidth = true;

            theme.CreateButton("BgmPrev", bgmRow, "上一首", () =>
            {
                session.Bgm?.PreviousTrack();
                RefreshSceneLightingTab();
            }, PrismUiTheme.CardBg, PrismUiTheme.TextPrimary, 12, true, theme.PillSprite, 32f);

            theme.CreateButton("BgmNext", bgmRow, "下一首", () =>
            {
                session.Bgm?.NextTrack();
                RefreshSceneLightingTab();
            }, PrismUiTheme.CardBg, PrismUiTheme.TextPrimary, 12, true, theme.PillSprite, 32f);

            bgmMuteBtn = theme.CreateButton("BgmMute", bgmRow, "静音 [M]", () =>
            {
                session.Bgm?.ToggleMute();
                RefreshAllState();
            }, PrismUiTheme.CardSelectedBg, PrismUiTheme.AccentCyan, 12, true, theme.PillSprite, 32f);

            bgmAutoBtn = theme.CreateButton("BgmAuto", content, "跟随昼夜自动换曲: 开", () =>
            {
                if (!session.Bgm) return;
                bool next = !session.Bgm.AutoMatchTimeOfDay;
                session.Bgm.SetAutoMatchTimeOfDay(next);
                if (next) session.Bgm.ApplyLightingPreset(session.Presets.Lighting);
                RefreshSceneLightingTab();
            }, PrismUiTheme.CardSelectedBg, PrismUiTheme.AccentCyan, 12, true, theme.PillSprite, 30f);

            (bgmVolumeSlider, bgmVolumeValText) = theme.CreateSliderRow("BgmVol", content, "BGM 音量", 0f, 1f, 0.36f, "0%", v =>
            {
                if (suppressCallbacks || !session.Bgm) return;
                session.Bgm.SetVolume(v);
                RefreshAllState();
            });

            theme.CreateSectionHeader(content, "实时清晰度、全屏与帧率");
            tabFullscreenBtn = theme.CreateButton("TabFullscreenToggle", content, "全屏模式 [F11]: 窗口", () =>
            {
                session.ToggleFullscreen();
                RefreshAllState();
                ShowStatus(session.IsFullscreen ? "已进入原生无边框全屏" : "已切回窗口模式");
            }, PrismUiTheme.CardBg, PrismUiTheme.TextPrimary, 12, true, theme.PillSprite, 34f);

            var ssRow = PrismUiTheme.CreateRect("RenderScaleRow", content);
            ssRow.gameObject.AddComponent<LayoutElement>().preferredHeight = 32f;
            var ssHlg = ssRow.gameObject.AddComponent<HorizontalLayoutGroup>();
            ssHlg.spacing = 5f;
            ssHlg.childControlWidth = true;
            ssHlg.childControlHeight = true;
            ssHlg.childForceExpandWidth = true;

            AddRenderScaleBtn(ssRow, 1.0f, "1.0× 原生");
            AddRenderScaleBtn(ssRow, 1.25f, "1.25×");
            AddRenderScaleBtn(ssRow, 1.5f, "1.5× 清晰");
            AddRenderScaleBtn(ssRow, 2.0f, "2.0× 极致");

            var fpsRow = PrismUiTheme.CreateRect("FpsRow", content);
            fpsRow.gameObject.AddComponent<LayoutElement>().preferredHeight = 34f;
            var fpsHlg = fpsRow.gameObject.AddComponent<HorizontalLayoutGroup>();
            fpsHlg.spacing = 6f;
            fpsHlg.childControlWidth = true;
            fpsHlg.childControlHeight = true;
            fpsHlg.childForceExpandWidth = true;

            AddFpsBtn(fpsRow, PrismFrameRateMode.Fps60, "60 FPS");
            AddFpsBtn(fpsRow, PrismFrameRateMode.Fps120, "120 FPS");
            AddFpsBtn(fpsRow, PrismFrameRateMode.Unlimited, "无上限");

            overheadWiresBtn = theme.CreateButton("OverheadWiresToggle", content, "架空电线: 显示", () =>
            {
                bool next = !session.OverheadWiresVisible;
                session.SetOverheadWiresVisible(next);
                RefreshSceneLightingTab();
                ShowStatus(next ? "已显示街景架空电线" : "已隐藏街景架空电线");
            }, PrismUiTheme.CardSelectedBg, PrismUiTheme.AccentCyan, 12, true, theme.PillSprite, 32f);

            theme.CreateSectionHeader(content, "实时画质档位");
            var qGrid = PrismUiTheme.CreateRect("QualityGrid", content);
            var qGlg = qGrid.gameObject.AddComponent<GridLayoutGroup>();
            qGlg.constraint = GridLayoutGroup.Constraint.FixedColumnCount;
            qGlg.constraintCount = 2;
            qGlg.cellSize = new Vector2(192f, 34f);
            qGlg.spacing = new Vector2(6f, 6f);
            qGrid.gameObject.AddComponent<ContentSizeFitter>().verticalFit = ContentSizeFitter.FitMode.PreferredSize;

            AddQualityBtn(qGrid, QualityTier.LowSpec, "流畅档 (LowSpec)");
            AddQualityBtn(qGrid, QualityTier.StandardOfficial, "标准官方 (Standard)");
            AddQualityBtn(qGrid, QualityTier.High4K, "高清 4K (High4K)");
            AddQualityBtn(qGrid, QualityTier.UltraOffline4K, "极致 4K (Ultra)");

            theme.CreateSectionHeader(content, "283 事务所空间传送注册表 (7 实心点位)");
            var note = theme.CreateText("SlotNote", content,
                "已解锁 7 处 100% 实心点位（含 0010 内外实景打通与天台 RF）；2F 会议室保留灰显占位待二期 Room Pod 接入。",
                11, PrismUiTheme.TextSecondary);
            note.gameObject.AddComponent<LayoutElement>().preferredHeight = 32f;

            locationListContent = PrismUiTheme.CreateRect("LocationsList", content);
            var locVlg = locationListContent.gameObject.AddComponent<VerticalLayoutGroup>();
            locVlg.spacing = 6f;
            locVlg.childControlWidth = true;
            locVlg.childControlHeight = true;
            locVlg.childForceExpandWidth = true;
            locVlg.childForceExpandHeight = false;
            locationListContent.gameObject.AddComponent<ContentSizeFitter>().verticalFit = ContentSizeFitter.FitMode.PreferredSize;

            return scroll.gameObject;
        }

        void AddRenderScaleBtn(Transform parent, float scale, string label)
        {
            renderScaleButtons[scale] = theme.CreateButton("Scale_" + scale.ToString("0.00"), parent, label, () =>
            {
                session.SetRealTimeRenderScale(scale);
                RefreshSceneLightingTab();
                ShowStatus($"实时超采已切换: {scale:0.00}× (4× MSAA + 线性超采)");
            }, PrismUiTheme.CardBg, PrismUiTheme.TextPrimary, 11, true, theme.PillSprite, 32f);
        }

        void ApplyLightingSliders()
        {
            if (suppressCallbacks || !session?.environmentController) return;
            session.environmentController.SetSunTuning(
                sunYawSlider ? sunYawSlider.value : 0f,
                sunPitchSlider ? sunPitchSlider.value : 43f,
                sunIntSlider ? sunIntSlider.value : 1f,
                shadowStrSlider ? shadowStrSlider.value : 0.56f,
                faceFillSlider ? faceFillSlider.value : 0f,
                charBrightSlider ? charBrightSlider.value : 1f);
        }

        void ApplyCharacterShadowSliders()
        {
            if (suppressCallbacks || !session?.environmentController) return;
            var env = session.environmentController;
            env.SetCharacterShadowTuning(
                env.CharacterSelfShadowsEnabled,
                env.CharacterShadowFollowSun,
                charShadowYawSlider ? charShadowYawSlider.value : -24f,
                charShadowPitchSlider ? charShadowPitchSlider.value : 32f,
                charShadowSharpSlider ? charShadowSharpSlider.value : 0.55f,
                env.MatteClothProtectEnabled);
        }

        void AddLightingBtn(Transform parent, LightingPreset preset, string label)
        {
            lightingButtons[preset] = theme.CreateButton("Light_" + preset, parent, label, () =>
            {
                session.environmentController?.ResetLightingOverrides();
                session.Presets.SetLighting(preset);
                RefreshSceneLightingTab();
                ShowStatus("光影已切换: " + label);
            }, PrismUiTheme.CardBg, PrismUiTheme.TextPrimary, 13, true, theme.CardSprite, 36f);
        }

        void AddFpsBtn(Transform parent, PrismFrameRateMode mode, string label)
        {
            fpsButtons[mode] = theme.CreateButton("Fps_" + mode, parent, label, () =>
            {
                session.SetFrameRateMode(mode);
                RefreshSceneLightingTab();
                ShowStatus("帧率上限: " + label + " (布料固定 60Hz 步进)");
            }, PrismUiTheme.CardBg, PrismUiTheme.TextPrimary, 12, true, theme.PillSprite, 34f);
        }

        void AddQualityBtn(Transform parent, QualityTier tier, string label)
        {
            qualityButtons[tier] = theme.CreateButton("Qual_" + tier, parent, label, () =>
            {
                session.SetQualityTier(tier, overrideRenderScale: true);
                RefreshSceneLightingTab();
                ShowStatus($"画质档位: {label} (实时超采 {session.RealTimeRenderScale:0.00}×)");
            }, PrismUiTheme.CardBg, PrismUiTheme.TextPrimary, 12, true, theme.PillSprite, 34f);
        }

        void RefreshSceneLightingTab()
        {
            if (!uiBuilt || session?.Presets == null) return;
            bool prevSuppress = suppressCallbacks;
            suppressCallbacks = true;
            try
            {
                foreach (var kv in lightingButtons)
                    PrismUiTheme.SetButtonStyle(kv.Value, kv.Key == session.Presets.Lighting ? PrismUiTheme.AccentBlue : PrismUiTheme.CardBg,
                        kv.Key == session.Presets.Lighting ? Color.white : PrismUiTheme.TextPrimary);

                var env = session.environmentController;
                if (env)
                {
                    if (sunYawSlider) sunYawSlider.SetValueWithoutNotify(env.SunYawOffsetDeg);
                    if (sunYawValText) sunYawValText.text = $"{env.SunYawOffsetDeg:0}°";
                    if (sunPitchSlider) sunPitchSlider.SetValueWithoutNotify(env.SunPitchDeg);
                    if (sunPitchValText) sunPitchValText.text = $"{env.SunPitchDeg:0}°";
                    if (sunIntSlider) sunIntSlider.SetValueWithoutNotify(env.SunIntensityScale);
                    if (sunIntValText) sunIntValText.text = $"{env.SunIntensityScale:0.00}x";
                    if (shadowStrSlider) shadowStrSlider.SetValueWithoutNotify(env.ShadowStrengthOverride);
                    if (shadowStrValText) shadowStrValText.text = $"{env.ShadowStrengthOverride:0.00}";
                    if (charBrightSlider) charBrightSlider.SetValueWithoutNotify(env.CharacterBrightnessScale);
                    if (charBrightValText) charBrightValText.text = $"{env.CharacterBrightnessScale:0.00}x";
                    if (faceFillSlider) faceFillSlider.SetValueWithoutNotify(env.FaceFillIntensity);
                    if (faceFillValText) faceFillValText.text = $"{env.FaceFillIntensity:0.00}";

                    if (charSelfShadowBtn)
                    {
                        bool ssOn = env.CharacterSelfShadowsEnabled;
                        var lbl = charSelfShadowBtn.GetComponentInChildren<Text>(true);
                        if (lbl) lbl.text = ssOn ? "人物自阴影: 开启" : "人物自阴影: 关闭";
                        PrismUiTheme.SetButtonStyle(charSelfShadowBtn,
                            ssOn ? PrismUiTheme.AccentBlue : PrismUiTheme.CardBg,
                            ssOn ? Color.white : PrismUiTheme.TextSecondary);
                    }
                    if (charShadowDirBtn)
                    {
                        bool followSun = env.CharacterShadowFollowSun;
                        var lbl = charShadowDirBtn.GetComponentInChildren<Text>(true);
                        if (lbl) lbl.text = followSun ? "方向: 跟随场景太阳" : "方向: 随镜头侧光";
                        PrismUiTheme.SetButtonStyle(charShadowDirBtn,
                            followSun ? PrismUiTheme.CardSelectedBg : PrismUiTheme.CardBg,
                            followSun ? PrismUiTheme.AccentCyan : PrismUiTheme.TextPrimary);
                    }
                    if (matteClothProtectBtn)
                    {
                        bool protect = env.MatteClothProtectEnabled;
                        var lbl = matteClothProtectBtn.GetComponentInChildren<Text>(true);
                        if (lbl) lbl.text = protect ? "浅色布料防过曝 (护影): 开启" : "浅色布料防过曝 (护影): 关闭";
                        PrismUiTheme.SetButtonStyle(matteClothProtectBtn,
                            protect ? PrismUiTheme.CardSelectedBg : PrismUiTheme.CardBg,
                            protect ? PrismUiTheme.AccentCyan : PrismUiTheme.TextSecondary);
                    }
                    if (charShadowYawSlider)
                    {
                        charShadowYawSlider.interactable = env.CharacterSelfShadowsEnabled && !env.CharacterShadowFollowSun;
                        charShadowYawSlider.SetValueWithoutNotify(env.CharacterShadowYawDeg);
                    }
                    if (charShadowYawValText) charShadowYawValText.text = env.CharacterShadowFollowSun ? "太阳" : $"{env.CharacterShadowYawDeg:0}°";
                    if (charShadowPitchSlider)
                    {
                        charShadowPitchSlider.interactable = env.CharacterSelfShadowsEnabled && !env.CharacterShadowFollowSun;
                        charShadowPitchSlider.SetValueWithoutNotify(env.CharacterShadowPitchDeg);
                    }
                    if (charShadowPitchValText) charShadowPitchValText.text = env.CharacterShadowFollowSun ? "太阳" : $"{env.CharacterShadowPitchDeg:0}°";
                    if (charShadowSharpSlider)
                    {
                        charShadowSharpSlider.interactable = env.CharacterSelfShadowsEnabled;
                        charShadowSharpSlider.SetValueWithoutNotify(env.CharacterShadowSharpness);
                    }
                    if (charShadowSharpValText) charShadowSharpValText.text = $"{env.CharacterShadowSharpness:0.00}";
                }

                if (session.Bgm)
                {
                    if (bgmTrackText)
                        bgmTrackText.text = (session.Bgm.IsMuted ? "× [静音] " : "♪ ") + session.Bgm.CurrentTrackTitle;
                    if (bgmMuteBtn)
                    {
                        bool muted = session.Bgm.IsMuted;
                        var lbl = bgmMuteBtn.GetComponentInChildren<Text>(true);
                        if (lbl) lbl.text = muted ? "取消静音" : "静音 [M]";
                        PrismUiTheme.SetButtonStyle(bgmMuteBtn,
                            muted ? PrismUiTheme.CardBg : PrismUiTheme.CardSelectedBg,
                            muted ? PrismUiTheme.TextMuted : PrismUiTheme.AccentCyan);
                    }
                    if (bgmAutoBtn)
                    {
                        bool auto = session.Bgm.AutoMatchTimeOfDay;
                        var lbl = bgmAutoBtn.GetComponentInChildren<Text>(true);
                        if (lbl) lbl.text = auto ? "跟随昼夜自动换曲: 开" : "跟随昼夜自动换曲: 关";
                        PrismUiTheme.SetButtonStyle(bgmAutoBtn,
                            auto ? PrismUiTheme.CardSelectedBg : PrismUiTheme.CardBg,
                            auto ? PrismUiTheme.AccentCyan : PrismUiTheme.TextSecondary);
                    }
                    if (bgmVolumeSlider) bgmVolumeSlider.SetValueWithoutNotify(session.Bgm.Volume);
                    if (bgmVolumeValText) bgmVolumeValText.text = $"{Mathf.RoundToInt(session.Bgm.Volume * 100f)}%";
                }

                if (tabFullscreenBtn)
                {
                    bool fs = session.IsFullscreen;
                    var lbl = tabFullscreenBtn.GetComponentInChildren<Text>(true);
                    if (lbl) lbl.text = fs ? "全屏模式 [F11]: 原生无边框全屏" : "全屏模式 [F11]: 窗口 (点此切全屏)";
                    PrismUiTheme.SetButtonStyle(tabFullscreenBtn,
                        fs ? PrismUiTheme.AccentBlue : PrismUiTheme.CardBg,
                        fs ? Color.white : PrismUiTheme.TextPrimary);
                }

                foreach (var kv in renderScaleButtons)
                {
                    bool active = Mathf.Abs(kv.Key - session.RealTimeRenderScale) < 0.08f;
                    PrismUiTheme.SetButtonStyle(kv.Value,
                        active ? PrismUiTheme.AccentBlue : PrismUiTheme.CardBg,
                        active ? Color.white : PrismUiTheme.TextPrimary);
                }

                foreach (var kv in fpsButtons)
                    PrismUiTheme.SetButtonStyle(kv.Value, kv.Key == session.FrameRateMode ? PrismUiTheme.AccentBlue : PrismUiTheme.CardBg,
                        kv.Key == session.FrameRateMode ? Color.white : PrismUiTheme.TextPrimary);
                if (overheadWiresBtn)
                {
                    bool on = session.OverheadWiresVisible;
                    var lbl = overheadWiresBtn.GetComponentInChildren<Text>(true);
                    if (lbl) lbl.text = on ? "架空电线: 显示" : "架空电线: 隐藏";
                    PrismUiTheme.SetButtonStyle(overheadWiresBtn,
                        on ? PrismUiTheme.CardSelectedBg : PrismUiTheme.CardBg,
                        on ? PrismUiTheme.AccentCyan : PrismUiTheme.TextSecondary);
                }
                foreach (var kv in qualityButtons)
                    PrismUiTheme.SetButtonStyle(kv.Value, kv.Key == session.Presets.Quality ? PrismUiTheme.CardSelectedBg : PrismUiTheme.CardBg,
                        kv.Key == session.Presets.Quality ? PrismUiTheme.AccentCyan : PrismUiTheme.TextPrimary);

                if (!locationListContent || !session.locationRegistry) return;
                ClearChildren(locationListContent);
                var activeLoc = session.locationRegistry.ActiveLocation;
                foreach (var loc in session.locationRegistry.locations)
                {
                    bool avail = loc.CheckAvailable();
                    bool isCurrent = activeLoc != null && activeLoc.id == loc.id;
                    string badge = isCurrent ? "当前所在" : (avail ? "可传送" : loc.unavailableReason);
                    string caption = $"[{loc.zoneTag}]  {loc.displayName}   ·   {badge}";
                    string id = loc.id;
                    var btn = theme.CreateButton("Loc_" + loc.id, locationListContent, caption, () =>
                    {
                        if (session.SelectLocation(id))
                            ShowStatus("已传送至: " + loc.displayName);
                    }, isCurrent ? PrismUiTheme.AccentBlue : (avail ? PrismUiTheme.CardBg : PrismUiTheme.DisabledBg),
                       isCurrent ? Color.white : (avail ? PrismUiTheme.TextPrimary : PrismUiTheme.TextMuted),
                       12, isCurrent, theme.CardSprite, 38f);
                    btn.interactable = avail;
                }
            }
            finally { suppressCallbacks = prevSuppress; }
        }

        // =========================================================================
        // TAB 4: ROAM / PHOTO CAMERA COMPOSITION & DOF
        // =========================================================================
        GameObject BuildPhotoCamTab(Transform drawerParent)
        {
            var (scroll, content) = theme.CreateVerticalScroll("Tab_PhotoCam", drawerParent);
            PrismUiTheme.Stretch(scroll.GetComponent<RectTransform>(), 10f, 10f, 14f, 10f);
            var vlg = content.gameObject.AddComponent<VerticalLayoutGroup>();
            vlg.spacing = 7f;
            vlg.padding = new RectOffset(2, 6, 4, 16);
            vlg.childControlWidth = true;
            vlg.childControlHeight = true;
            vlg.childForceExpandWidth = true;
            vlg.childForceExpandHeight = false;
            content.gameObject.AddComponent<ContentSizeFitter>().verticalFit = ContentSizeFitter.FitMode.PreferredSize;

            theme.CreateSectionHeader(content, "视角模式切换");
            var modeRow = PrismUiTheme.CreateRect("CamModeRow", content);
            modeRow.gameObject.AddComponent<LayoutElement>().preferredHeight = 36f;
            var mHlg = modeRow.gameObject.AddComponent<HorizontalLayoutGroup>();
            mHlg.spacing = 6f;
            mHlg.childControlWidth = true;
            mHlg.childControlHeight = true;
            mHlg.childForceExpandWidth = true;

            modeRoamBtn = theme.CreateButton("ModeRoam", modeRow, "漫游视角 (WASD+右键)", () =>
            {
                session.cameraController?.SetMode(PrismCameraMode.Roam);
                SyncCameraSliders();
                RefreshAllState();
            }, PrismUiTheme.AccentBlue, Color.white, 12, true, theme.PillSprite, 36f);

            modePhotoBtn = theme.CreateButton("ModePhoto", modeRow, "拍照构图 (Q/E升降)", () =>
            {
                session.cameraController?.SetMode(PrismCameraMode.Photo);
                SyncCameraSliders();
                RefreshAllState();
            }, PrismUiTheme.CardBg, PrismUiTheme.TextPrimary, 12, true, theme.PillSprite, 36f);

            var hint = theme.CreateText("CamHint", content,
                "操作提示: 按住右键拖动旋转视角 · 滚轮缩放 · Shift 加速 · 拍照模式下 Q/E 升降机位",
                11, PrismUiTheme.TextSecondary);
            hint.gameObject.AddComponent<LayoutElement>().preferredHeight = 30f;

            theme.CreateSectionHeader(content, "一键快捷构图");
            var fRow = PrismUiTheme.CreateRect("FramingRow", content);
            fRow.gameObject.AddComponent<LayoutElement>().preferredHeight = 32f;
            var fHlg = fRow.gameObject.AddComponent<HorizontalLayoutGroup>();
            fHlg.spacing = 5f;
            fHlg.childControlWidth = true;
            fHlg.childControlHeight = true;
            fHlg.childForceExpandWidth = true;

            AddFramingBtn(fRow, PrismFramingPreset.Wide, "全景");
            AddFramingBtn(fRow, PrismFramingPreset.FullBody, "全身");
            AddFramingBtn(fRow, PrismFramingPreset.HalfBody, "半身");
            AddFramingBtn(fRow, PrismFramingPreset.CloseUp, "特写");
            AddFramingBtn(fRow, PrismFramingPreset.Reset, "回正");

            theme.CreateSectionHeader(content, "镜头焦距与倾角");
            (fovSlider, fovValText) = theme.CreateSliderRow("FovSlider", content, "焦距 FOV", 20f, 75f, 42f, "0.0°", v =>
            {
                if (!suppressCallbacks) session.cameraController?.SetFieldOfView(v);
            });
            (rollSlider, rollValText) = theme.CreateSliderRow("RollSlider", content, "画面旋转倾角 Roll", -45f, 45f, 0f, "0.0°", v =>
            {
                if (!suppressCallbacks) session.cameraController?.SetRoll(v);
            });

            theme.CreateSectionHeader(content, "人物微调站位与朝向");
            (actorXSlider, actorXValText) = theme.CreateSliderRow("ActorX", content, "左右偏移 X", -1.2f, 1.2f, 0f, "0.00m", _ => ApplyActorOffsetSliders());
            (actorZSlider, actorZValText) = theme.CreateSliderRow("ActorZ", content, "前后偏移 Z", -1.2f, 1.2f, 0f, "0.00m", _ => ApplyActorOffsetSliders());
            (actorYawSlider, actorYawValText) = theme.CreateSliderRow("ActorYaw", content, "转身朝向 Yaw", -180f, 180f, 0f, "0°", _ => ApplyActorOffsetSliders());

            theme.CreateSectionHeader(content, "电影感景深 (Bokeh DOF)");
            var dofRow = PrismUiTheme.CreateRect("DofToggleRow", content);
            dofRow.gameObject.AddComponent<LayoutElement>().preferredHeight = 32f;
            var dHlg = dofRow.gameObject.AddComponent<HorizontalLayoutGroup>();
            dHlg.spacing = 6f;
            dHlg.childControlWidth = true;
            dHlg.childControlHeight = true;
            dHlg.childForceExpandWidth = true;

            dofToggleBtn = theme.CreateButton("DofToggle", dofRow, "景深: 关", () =>
            {
                session.Presets.SetDepthOfField(!session.Presets.DepthOfField);
                SyncCameraSliders();
            }, PrismUiTheme.CardBg, PrismUiTheme.TextPrimary, 12, true, theme.PillSprite, 32f);

            dofAutoFocusBtn = theme.CreateButton("DofAuto", dofRow, "自动对焦: 开", () =>
            {
                if (!session.globalManager) return;
                session.globalManager.dofAutoFocusCharacter = !session.globalManager.dofAutoFocusCharacter;
                SyncCameraSliders();
            }, PrismUiTheme.CardSelectedBg, PrismUiTheme.AccentCyan, 12, true, theme.PillSprite, 32f);

            (dofDistSlider, dofDistValText) = theme.CreateSliderRow("DofDist", content, "手动对焦距离", 0.4f, 6.0f, 1.5f, "0.00m", v =>
            {
                if (suppressCallbacks || !session.globalManager) return;
                session.globalManager.dofAutoFocusCharacter = false;
                session.globalManager.dofFocusDistance = v;
                SyncCameraSliders();
            });
            (dofApertureSlider, dofApertureValText) = theme.CreateSliderRow("DofAperture", content, "光圈虚化 (越小越虚)", 1.4f, 16f, 5.6f, "f/0.0", v =>
            {
                if (suppressCallbacks || !session.globalManager) return;
                session.globalManager.dofAperture = v;
            });

            return scroll.gameObject;
        }

        void AddFramingBtn(Transform parent, PrismFramingPreset preset, string label)
        {
            theme.CreateButton("Frame_" + preset, parent, label, () =>
            {
                if (preset == PrismFramingPreset.Reset)
                    session.SetActorOffsets(0f, 0f, 0f);
                session.cameraController?.ApplyFramingPreset(preset, session.Actor, session.locationRegistry?.ActiveAnchor);
                SyncCameraSliders();
                ShowStatus("构图已切换: " + label);
            }, PrismUiTheme.CardBg, PrismUiTheme.TextPrimary, 12, true, theme.PillSprite, 32f);
        }

        void ApplyActorOffsetSliders()
        {
            if (suppressCallbacks) return;
            session.SetActorOffsets(actorXSlider.value, actorZSlider.value, actorYawSlider.value);
        }

        void SyncCameraSliders()
        {
            if (!uiBuilt || !session?.cameraController) return;
            bool prev = suppressCallbacks;
            suppressCallbacks = true;
            try
            {
                var cc = session.cameraController;
                bool isPhoto = cc.mode == PrismCameraMode.Photo;
                PrismUiTheme.SetButtonStyle(modeRoamBtn, !isPhoto ? PrismUiTheme.AccentBlue : PrismUiTheme.CardBg, !isPhoto ? Color.white : PrismUiTheme.TextSecondary);
                PrismUiTheme.SetButtonStyle(modePhotoBtn, isPhoto ? PrismUiTheme.AccentBlue : PrismUiTheme.CardBg, isPhoto ? Color.white : PrismUiTheme.TextSecondary);
                if (topModeText) topModeText.text = isPhoto ? "拍照构图 [Q/E]" : "漫游 [WASD+右键]";

                if (fovSlider) { fovSlider.SetValueWithoutNotify(cc.FieldOfView); PrismUiTheme.SyncSliderFillVisibility(fovSlider); if (fovValText) fovValText.text = cc.FieldOfView.ToString("0.0°"); }
                if (rollSlider) { rollSlider.SetValueWithoutNotify(cc.Roll); PrismUiTheme.SyncSliderFillVisibility(rollSlider); if (rollValText) rollValText.text = cc.Roll.ToString("0.0°"); }
                if (actorXSlider) { actorXSlider.SetValueWithoutNotify(session.ActorOffsetX); PrismUiTheme.SyncSliderFillVisibility(actorXSlider); if (actorXValText) actorXValText.text = session.ActorOffsetX.ToString("0.00m"); }
                if (actorZSlider) { actorZSlider.SetValueWithoutNotify(session.ActorOffsetZ); PrismUiTheme.SyncSliderFillVisibility(actorZSlider); if (actorZValText) actorZValText.text = session.ActorOffsetZ.ToString("0.00m"); }
                if (actorYawSlider) { actorYawSlider.SetValueWithoutNotify(session.ActorOffsetYaw); PrismUiTheme.SyncSliderFillVisibility(actorYawSlider); if (actorYawValText) actorYawValText.text = session.ActorOffsetYaw.ToString("0°"); }

                if (session.globalManager)
                {
                    bool dof = session.Presets.DepthOfField;
                    bool af = session.globalManager.dofAutoFocusCharacter;
                    if (dofToggleBtn)
                    {
                        dofToggleBtn.GetComponentInChildren<Text>(true).text = dof ? "景深: 开" : "景深: 关";
                        PrismUiTheme.SetButtonStyle(dofToggleBtn, dof ? PrismUiTheme.AccentBlue : PrismUiTheme.CardBg, dof ? Color.white : PrismUiTheme.TextSecondary);
                    }
                    if (dofAutoFocusBtn)
                    {
                        dofAutoFocusBtn.GetComponentInChildren<Text>(true).text = af ? "自动对焦: 开" : "自动对焦: 关";
                        PrismUiTheme.SetButtonStyle(dofAutoFocusBtn, af ? PrismUiTheme.CardSelectedBg : PrismUiTheme.CardBg, af ? PrismUiTheme.AccentCyan : PrismUiTheme.TextSecondary);
                    }
                    if (dofDistSlider)
                    {
                        dofDistSlider.SetValueWithoutNotify(session.globalManager.dofFocusDistance);
                        if (dofDistValText)
                            dofDistValText.text = af
                                ? session.globalManager.dofFocusDistance.ToString("0.00m") + " (自动)"
                                : session.globalManager.dofFocusDistance.ToString("0.00m");
                        PrismUiTheme.SetSliderInteractable(dofDistSlider, dofDistValText, !af);
                    }
                    if (dofApertureSlider)
                    {
                        dofApertureSlider.SetValueWithoutNotify(session.globalManager.dofAperture);
                        PrismUiTheme.SyncSliderFillVisibility(dofApertureSlider);
                        if (dofApertureValText) dofApertureValText.text = session.globalManager.dofAperture.ToString("f/0.0");
                    }
                }
            }
            finally { suppressCallbacks = prev; }
        }

        // =========================================================================
        // TAB 5: PERSONAL PRESET LIBRARY
        // =========================================================================
        GameObject BuildPresetsTab(Transform drawerParent)
        {
            var page = PrismUiTheme.CreateRect("Tab_Presets", drawerParent);
            PrismUiTheme.Stretch(page, 10f, 10f, 14f, 10f);
            var vlg = page.gameObject.AddComponent<VerticalLayoutGroup>();
            vlg.spacing = 8f;
            vlg.childControlWidth = true;
            vlg.childControlHeight = true;
            vlg.childForceExpandWidth = true;
            vlg.childForceExpandHeight = false;

            theme.CreateSectionHeader(page, "保存当前完整搭配与机位");
            var desc = theme.CreateText("Desc", page,
                "完整记录：偶像 / 跨穿穿搭 / 异色瞳与妆容 / 部件开关 / 姿势表情 / 光影画质 / 机位与落点",
                11, PrismUiTheme.TextSecondary);
            desc.gameObject.AddComponent<LayoutElement>().preferredHeight = 30f;

            presetNameInput = theme.CreateInputField("PresetNameInput", page, "输入预设名称（如：冬优子_傍晚沙发）...", null, 34f);

            theme.CreateButton("SavePresetBtn", page, "保存为个人预设", () =>
            {
                string name = (presetNameInput ? presetNameInput.text : "").Trim();
                if (string.IsNullOrEmpty(name))
                    name = $"preset_{DateTime.Now:MMdd_HHmmss}";
                SaveNamedPreset(name);
            }, PrismUiTheme.AccentBlue, Color.white, 13, true, theme.PillSprite, 36f);

            presetStatusText = theme.CreateText("PresetStatus", page, "", 11, PrismUiTheme.AccentCyan);
            presetStatusText.gameObject.AddComponent<LayoutElement>().preferredHeight = 18f;

            theme.CreateSectionHeader(page, "已保存预设列表");
            var (scroll, content) = theme.CreateVerticalScroll("PresetScroll", page);
            var sLe = scroll.gameObject.AddComponent<LayoutElement>();
            sLe.flexibleHeight = 1f;
            sLe.minHeight = 200f;
            var pVlg = content.gameObject.AddComponent<VerticalLayoutGroup>();
            pVlg.spacing = 6f;
            pVlg.padding = new RectOffset(2, 4, 2, 12);
            pVlg.childControlWidth = true;
            pVlg.childControlHeight = true;
            pVlg.childForceExpandWidth = true;
            pVlg.childForceExpandHeight = false;
            content.gameObject.AddComponent<ContentSizeFitter>().verticalFit = ContentSizeFitter.FitMode.PreferredSize;
            presetListContent = content;

            return page.gameObject;
        }

        public void SaveNamedPreset(string name)
        {
            if (session?.Presets == null) return;
            try
            {
                session.Presets.Save(name);
                if (presetNameInput) presetNameInput.text = name;
                if (presetStatusText) presetStatusText.text = "已保存预设: " + name;
                RefreshPresetsList();
                ShowStatus("预设已保存: " + name);
            }
            catch (Exception ex)
            {
                if (presetStatusText) presetStatusText.text = "保存失败: " + ex.Message;
            }
        }

        public void LoadNamedPreset(string name)
        {
            if (session?.Presets == null) return;
            try
            {
                session.Presets.Load(name);
                session.NotifyExternalStateChange();
                if (presetStatusText) presetStatusText.text = "已加载预设: " + name;
                ShowStatus("预设已加载: " + name);
            }
            catch (Exception ex)
            {
                if (presetStatusText) presetStatusText.text = "加载失败: " + ex.Message;
            }
        }

        void RefreshPresetsList()
        {
            if (!presetListContent || session?.Presets == null) return;
            ClearChildren(presetListContent);
            var list = session.Presets.List();
            if (list.Count == 0)
            {
                var empty = theme.CreateText("Empty", presetListContent, "暂无已保存预设，在上方输入名称即可保存当前配置。",
                    12, PrismUiTheme.TextMuted);
                empty.gameObject.AddComponent<LayoutElement>().preferredHeight = 36f;
                return;
            }

            foreach (string presetName in list)
            {
                string captured = presetName;
                var row = theme.CreatePanel("Preset_" + captured, presetListContent, PrismUiTheme.CardBg, theme.CardSprite);
                row.gameObject.AddComponent<LayoutElement>().preferredHeight = 40f;
                var hlg = row.gameObject.AddComponent<HorizontalLayoutGroup>();
                hlg.padding = new RectOffset(10, 8, 5, 5);
                hlg.spacing = 5f;
                hlg.childAlignment = TextAnchor.MiddleLeft;
                hlg.childControlWidth = false;
                hlg.childControlHeight = true;

                var lbl = theme.CreateText("Name", row.transform, captured, 12, PrismUiTheme.TextPrimary, true, TextAnchor.MiddleLeft);
                lbl.gameObject.AddComponent<LayoutElement>().flexibleWidth = 1f;

                var loadBtn = theme.CreateButton("Load", row.transform, "加载", () => LoadNamedPreset(captured),
                    PrismUiTheme.AccentBlue, Color.white, 11, true, theme.PillSprite, 28f);
                loadBtn.GetComponent<LayoutElement>().preferredWidth = 50f;

                var overBtn = theme.CreateButton("Overwrite", row.transform, "覆盖", () => SaveNamedPreset(captured),
                    PrismUiTheme.CardSelectedBg, PrismUiTheme.AccentCyan, 11, false, theme.PillSprite, 28f);
                overBtn.GetComponent<LayoutElement>().preferredWidth = 50f;

                var delBtn = theme.CreateButton("Delete", row.transform, "删除", () =>
                {
                    session.Presets.Delete(captured);
                    RefreshPresetsList();
                    if (presetStatusText) presetStatusText.text = "已删除: " + captured;
                }, PrismUiTheme.AccentDanger, Color.white, 11, false, theme.PillSprite, 28f);
                delBtn.GetComponent<LayoutElement>().preferredWidth = 50f;
            }
        }

        static void ClearChildren(Transform parent)
        {
            for (int i = parent.childCount - 1; i >= 0; i--)
                Destroy(parent.GetChild(i).gameObject);
        }
    }
}
