using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.UI;

namespace Prism283.GamePack
{
    public sealed partial class PrismWorldUiController
    {
        static readonly (string key, string label)[] MoodFilters =
        {
            ("", "全部"),
            ("happy", "开心"),
            ("energetic", "元气"),
            ("calm", "温柔"),
            ("shy", "害羞"),
            ("playful", "俏皮"),
            ("thinking", "思考"),
            ("surprised", "惊讶"),
            ("sad", "失落"),
            ("angry", "生气"),
            ("neutral", "自然")
        };

        static readonly Dictionary<string, string> MoodLabelsZh = MoodFilters
            .Where(x => !string.IsNullOrEmpty(x.key))
            .ToDictionary(x => x.key, x => x.label, StringComparer.OrdinalIgnoreCase);

        Button vividButton, vividPresetButton, dressReactionButton;
        RectTransform presetChoices;
        Text blinkStatus, motionCountBadge;
        InputField motionSearchInput;
        GameObject moodFilterContainer;
        RectTransform motionCategoryContent;
        LayoutElement motionListLayout;
        readonly List<(Button button, PrismVividPreset preset)> vividPresetButtons = new();
        readonly List<(Button button, PrismVividFamily family)> vividMotionButtons = new();
        readonly Dictionary<string, Button> motionCategoryButtons = new();
        readonly Dictionary<string, Button> moodFilterButtons = new(StringComparer.OrdinalIgnoreCase);
        string motionCategory = "daily";
        string motionMoodFilter = "";
        string motionSearchQuery = "";
        bool? lastMotionListSeated;

        void BuildVividControls(Transform parent)
        {
            theme.CreateSectionHeader(parent, "生动动态与情景预设 (8 套官方情景)");

            var row = CreateMotionRow("VividControls", parent);
            vividButton = MakeMotionButton(row, "VividToggle", "生动模式 · 开", () =>
            {
                var pose = session.Actor?.PoseAndFace;
                if (pose == null) return;
                pose.ConfigureVivid(!pose.VividEnabled, pose.VividPresetId);
                RefreshVividPanel();
            });
            vividPresetButton = MakeMotionButton(row, "VividPreset", "情景预设 ▾", () =>
                SetPresetChoicesVisible(!presetChoices.gameObject.activeSelf));

            // 2-column grid displaying the 8 curated scenario presets (5 stand + 3 sit),
            // automatically enabling only presets valid for current stand/sit posture.
            presetChoices = PrismUiTheme.CreateRect("VividPresetOptions", parent);
            var pGrid = presetChoices.gameObject.AddComponent<GridLayoutGroup>();
            pGrid.constraint = GridLayoutGroup.Constraint.FixedColumnCount;
            pGrid.constraintCount = 2;
            pGrid.cellSize = new Vector2(192f, 28f);
            pGrid.spacing = new Vector2(6f, 5f);
            presetChoices.gameObject.AddComponent<ContentSizeFitter>().verticalFit = ContentSizeFitter.FitMode.PreferredSize;

            vividPresetButtons.Clear();
            foreach (var preset in session.Catalog.Vivid.GetCuratedPresets(null))
            {
                var captured = preset;
                string tag = preset.IsSeatedPosture ? "[坐] " : "[站] ";
                var btn = theme.CreateButton("Preset_" + preset.id, presetChoices, tag + preset.displayName, () =>
                {
                    var pose = session.Actor?.PoseAndFace;
                    if (pose == null) return;
                    if (pose.ConfigureVivid(true, captured.id))
                        ShowStatus($"情景预设: {captured.displayName}");
                    else
                        ShowStatus(captured.IsSeatedPosture ? "请先切换到坐姿落点再使用坐姿预设" : "请先切换到站姿落点再使用站姿预设");
                    RefreshVividPanel();
                }, PrismUiTheme.CardWhiteBg, PrismUiTheme.TextPrimary, 12, true, theme.PillSprite, 28f);
                vividPresetButtons.Add((btn, captured));
            }
            presetChoices.gameObject.SetActive(true);

            var freezeRow = CreateMotionRow("SnapshotControls", parent);
            poseFreezeBtn = theme.CreateButton("PoseFreeze", freezeRow, "一键定格 · F", ToggleSnapshot,
                PrismUiTheme.AccentBlue, Color.white, 13, true, theme.PillSprite, 32f);
            MakeMotionButton(freezeRow, "Snapshot4K", "定格并拍 4K", () =>
            {
                session.Actor?.PoseAndFace.SetFrozen(true);
                RefreshVividPanel();
                TriggerShutterCapture();
            });

            blinkStatus = theme.CreateText("AutoBlinkStatus", parent, "", 12, PrismUiTheme.TextSecondary);
            blinkStatus.gameObject.AddComponent<LayoutElement>().preferredHeight = 19f;
        }

        void BuildMotionCategories(Transform parent)
        {
            var headerRow = PrismUiTheme.CreateRect("MotionSectionRow", parent);
            headerRow.gameObject.AddComponent<LayoutElement>().preferredHeight = 22f;
            var hHlg = headerRow.gameObject.AddComponent<HorizontalLayoutGroup>();
            hHlg.spacing = 6f;
            hHlg.childControlWidth = true;
            hHlg.childControlHeight = true;
            hHlg.childForceExpandWidth = false;

            var hdr = theme.CreateSectionHeader(headerRow, "生动动作与官方拍照姿势");
            hdr.GetComponent<LayoutElement>().flexibleWidth = 1f;

            motionCountBadge = theme.CreateText("MotionCount", headerRow, "", 11, PrismUiTheme.TextMuted, false, TextAnchor.MiddleRight);
            motionCountBadge.gameObject.AddComponent<LayoutElement>().preferredWidth = 86f;

            var row = CreateMotionRow("MotionCategories", parent);
            foreach (var (key, label) in new[]
            {
                ("daily", "日常互动"),
                ("emotion", "偶像情绪"),
                ("dress", "试衣展示"),
                ("photo", "拍照姿势")
            })
            {
                string capturedKey = key;
                motionCategoryButtons[key] = MakeMotionButton(row, "Category_" + key, label, () => ChangeMotionCategory(capturedKey));
            }

            // Keyword search for vivid actions & official photo poses
            motionSearchInput = theme.CreateInputField("MotionSearchInput", parent, "搜索动作中文名 / 标签 / 情绪...", v =>
            {
                motionSearchQuery = (v ?? "").Trim();
                RebuildMotionList();
            }, 30f);

            // Mood quick-filter pill grid (2 rows x 6 cols)
            var moodRoot = PrismUiTheme.CreateRect("MoodFilterGrid", parent);
            moodFilterContainer = moodRoot.gameObject;
            var mGrid = moodRoot.gameObject.AddComponent<GridLayoutGroup>();
            mGrid.constraint = GridLayoutGroup.Constraint.FixedColumnCount;
            mGrid.constraintCount = 6;
            mGrid.cellSize = new Vector2(61f, 24f);
            mGrid.spacing = new Vector2(4f, 4f);
            moodRoot.gameObject.AddComponent<ContentSizeFitter>().verticalFit = ContentSizeFitter.FitMode.PreferredSize;

            moodFilterButtons.Clear();
            foreach (var (moodKey, moodLabel) in MoodFilters)
            {
                string capturedMood = moodKey;
                var btn = theme.CreateButton("Mood_" + (string.IsNullOrEmpty(moodKey) ? "all" : moodKey), moodRoot,
                    moodLabel, () => SelectMoodFilter(capturedMood),
                    PrismUiTheme.CardBg, PrismUiTheme.TextSecondary, 11, false, theme.PillSprite, 24f);
                moodFilterButtons[moodKey] = btn;
            }

            // Expanded visible scroll area (~9 rows clearly visible instead of ~4.5)
            var (scroll, content) = theme.CreateVerticalScroll("MotionList", parent);
            motionListLayout = scroll.gameObject.AddComponent<LayoutElement>();
            motionListLayout.minHeight = 296f;
            motionListLayout.preferredHeight = 296f;
            motionListLayout.flexibleHeight = 0f;
            motionCategoryContent = content;
            var layout = content.gameObject.AddComponent<VerticalLayoutGroup>();
            layout.spacing = 4f;
            layout.padding = new RectOffset(0, 4, 2, 4);
            layout.childControlWidth = layout.childForceExpandWidth = layout.childControlHeight = true;
            layout.childForceExpandHeight = false;
            content.gameObject.AddComponent<ContentSizeFitter>().verticalFit = ContentSizeFitter.FitMode.PreferredSize;
            photoPoseListContent = content;

            ChangeMotionCategory(motionCategory);
        }

        public void SetPresetChoicesVisible(bool visible)
        {
            if (presetChoices) presetChoices.gameObject.SetActive(visible);
        }

        public void SetMotionSearchQuery(string query)
        {
            motionSearchQuery = (query ?? "").Trim();
            if (motionSearchInput && motionSearchInput.text != motionSearchQuery)
                motionSearchInput.SetTextWithoutNotify(motionSearchQuery);
            RebuildMotionList();
        }

        public void SelectMoodFilter(string moodKey)
        {
            motionMoodFilter = moodKey ?? "";
            RebuildMotionList();
        }

        public void ChangeMotionCategory(string category)
        {
            motionCategory = string.IsNullOrEmpty(category) ? "daily" : category;
            RebuildMotionList();
        }

        void RebuildMotionList()
        {
            if (!motionCategoryContent) return;
            ClearChildren(motionCategoryContent);
            vividMotionButtons.Clear();
            dressReactionButton = null;

            foreach (var (key, btn) in motionCategoryButtons)
                PrismUiTheme.SetButtonStyle(btn, key == motionCategory ? PrismUiTheme.AccentBlue : PrismUiTheme.CardBg,
                    key == motionCategory ? Color.white : PrismUiTheme.TextPrimary);

            bool isPhoto = motionCategory == "photo";
            if (moodFilterContainer) moodFilterContainer.SetActive(!isPhoto);

            foreach (var (moodKey, btn) in moodFilterButtons)
            {
                bool active = string.Equals(moodKey, motionMoodFilter, StringComparison.OrdinalIgnoreCase);
                PrismUiTheme.SetButtonStyle(btn,
                    active ? PrismUiTheme.AccentCyan : PrismUiTheme.CardBg,
                    active ? Color.white : PrismUiTheme.TextSecondary);
            }

            if (isPhoto)
            {
                PopulatePhotoPosesList(motionSearchQuery);
                if (motionCountBadge) motionCountBadge.text = $"{photoPoseListContent.childCount} 项";
                RefreshVividPanel();
                return;
            }

            if (motionCategory == "dress")
            {
                dressReactionButton = MakeMotionButton(motionCategoryContent, "DressReaction", "换装试衣反应 · 开", () =>
                {
                    var pose = session.Actor?.PoseAndFace;
                    if (pose == null) return;
                    pose.DressReactionEnabled = !pose.DressReactionEnabled;
                    RefreshVividPanel();
                });
            }

            var actor = session?.Actor;
            bool seated = actor != null && actor.PoseAndFace.IsSeated;
            lastMotionListSeated = seated;
            int motionType = actor != null ? session.Catalog.GetCharacter(actor.CharacterId).motionType : 1;

            var matched = session.Catalog.Vivid.families
                .Where(f => string.Equals(f.category, motionCategory, StringComparison.OrdinalIgnoreCase))
                .Where(f => f.ForType(motionType) != null)
                .Where(f => string.IsNullOrEmpty(motionMoodFilter) ||
                    string.Equals(f.mood, motionMoodFilter, StringComparison.OrdinalIgnoreCase))
                .Where(f => MatchesMotionSearch(f, motionSearchQuery))
                .OrderByDescending(f => seated ? f.allowSeatedOverlay : !f.IsSeatedPosture)
                .ThenBy(f => f.displayName, StringComparer.CurrentCulture)
                .ToArray();

            if (motionCountBadge) motionCountBadge.text = $"{matched.Length} 项";

            if (matched.Length == 0)
            {
                var empty = theme.CreateText("EmptyMotion", motionCategoryContent, "未找到符合当前情绪或关键词的动作",
                    12, PrismUiTheme.TextMuted, false, TextAnchor.MiddleCenter);
                empty.gameObject.AddComponent<LayoutElement>().preferredHeight = 40f;
            }
            else
            {
                foreach (var family in matched)
                {
                    var captured = family;
                    string postureTag = family.allowSeatedOverlay ? "站/坐" : (family.IsSeatedPosture ? "坐姿" : "站姿");
                    string moodZh = !string.IsNullOrEmpty(family.mood) && MoodLabelsZh.TryGetValue(family.mood, out var zh) ? zh : null;
                    string caption = string.IsNullOrEmpty(moodZh)
                        ? $"{family.displayName}  ·  {postureTag}"
                        : $"{family.displayName}  ·  [{moodZh}]  ·  {postureTag}";
                    var button = MakeMotionButton(motionCategoryContent, "Motion_" + family.id, caption, () =>
                    {
                        if (session.Actor?.PoseAndFace.TryPlayInteraction(captured.id) == true)
                            ShowStatus($"播放动作: {captured.displayName}");
                        else
                            ShowStatus("当前姿态或定格状态不支持此动作");
                        RefreshVividPanel();
                    });
                    vividMotionButtons.Add((button, family));
                }
            }

            RefreshVividPanel();
        }

        static bool MatchesMotionSearch(PrismVividFamily family, string query)
        {
            if (string.IsNullOrWhiteSpace(query)) return true;
            if (family.MatchesQuery(query)) return true;
            if (!string.IsNullOrEmpty(family.mood) && MoodLabelsZh.TryGetValue(family.mood, out var zh) &&
                zh.IndexOf(query, StringComparison.OrdinalIgnoreCase) >= 0)
                return true;
            return false;
        }

        internal void ToggleSnapshot()
        {
            var pose = session.Actor?.PoseAndFace;
            if (pose == null) return;
            pose.SetFrozen(!pose.IsFrozen);
            RefreshVividPanel();
        }

        void RefreshVividPanel()
        {
            var actor = session?.Actor;
            if (actor == null || !poseFreezeBtn) return;
            var pose = actor.PoseAndFace;
            bool seated = pose.IsSeated;
            if (lastMotionListSeated.HasValue && lastMotionListSeated.Value != seated && motionCategory != "photo")
            {
                RebuildMotionList();
                return;
            }

            SetMotionLabel(poseFreezeBtn, pose.IsFrozen ? "继续动态 · F" : "一键定格 · F");
            PrismUiTheme.SetButtonStyle(poseFreezeBtn,
                pose.IsFrozen ? PrismUiTheme.AccentGold : PrismUiTheme.AccentBlue,
                Color.white);

            SetMotionLabel(vividButton, pose.VividEnabled ? "生动模式 · 开" : "生动模式 · 关");
            PrismUiTheme.SetButtonStyle(vividButton,
                pose.VividEnabled ? PrismUiTheme.CardSelectedBg : PrismUiTheme.CardBg,
                pose.VividEnabled ? PrismUiTheme.AccentBlue : PrismUiTheme.TextSecondary);

            string presetName = pose.ActiveVividPreset?.displayName
                ?? session.Catalog.Vivid.GetDefaultPreset(seated)?.displayName
                ?? "无情景预设";
            SetMotionLabel(vividPresetButton, $"{presetName} ▾");
            vividPresetButton.interactable = vividPresetButtons.Count > 0;

            foreach (var (btn, preset) in vividPresetButtons)
            {
                bool validPosture = preset.IsSeatedPosture == seated;
                bool active = validPosture && string.Equals(preset.id, pose.VividPresetId, StringComparison.OrdinalIgnoreCase);
                btn.interactable = validPosture;
                PrismUiTheme.SetButtonStyle(btn,
                    active ? PrismUiTheme.AccentBlue : (validPosture ? PrismUiTheme.CardWhiteBg : PrismUiTheme.DisabledBg),
                    active ? Color.white : (validPosture ? PrismUiTheme.TextPrimary : PrismUiTheme.TextMuted));
            }

            if (dressReactionButton)
            {
                SetMotionLabel(dressReactionButton, pose.DressReactionEnabled ? "换装试衣反应 · 开" : "换装试衣反应 · 关");
                PrismUiTheme.SetButtonStyle(dressReactionButton,
                    pose.DressReactionEnabled ? PrismUiTheme.CardSelectedBg : PrismUiTheme.CardBg,
                    pose.DressReactionEnabled ? PrismUiTheme.AccentBlue : PrismUiTheme.TextSecondary);
            }

            string blinkDesc = pose.IsFrozen
                ? "自动眨眼 · 定格暂停"
                : (pose.AutoBlinkYielded ? "自动眨眼 · 表情礼让" : (pose.AutoBlinkRunning ? "自动眨眼 · 运行中" : "自动眨眼 · 暂停"));
            string actDesc = pose.IsInteracting && !string.IsNullOrEmpty(pose.ActiveInteractionFamilyId)
                ? $"  |  当前: {session.Catalog.Vivid.Find(pose.ActiveInteractionFamilyId)?.displayName ?? pose.ActiveInteractionFamilyId}"
                : "";
            if (blinkStatus) blinkStatus.text = blinkDesc + actDesc;

            int type = session.Catalog.GetCharacter(actor.CharacterId).motionType;
            foreach (var (button, family) in vividMotionButtons)
            {
                bool allowed = !pose.IsFrozen && family.ForType(type) != null &&
                    (seated ? family.allowSeatedOverlay : !family.IsSeatedPosture);
                button.interactable = allowed;
                bool playing = string.Equals(pose.ActiveInteractionFamilyId, family.id, StringComparison.OrdinalIgnoreCase);
                PrismUiTheme.SetButtonStyle(button,
                    playing ? PrismUiTheme.CardSelectedBg : (allowed ? PrismUiTheme.CardBg : PrismUiTheme.DisabledBg),
                    playing ? PrismUiTheme.AccentBlue : (allowed ? PrismUiTheme.TextPrimary : PrismUiTheme.TextMuted));
            }
        }

        static void SetMotionLabel(Button button, string label)
        {
            if (!button) return;
            var text = button.GetComponentInChildren<Text>(true);
            if (text && text.text != label) text.text = label;
        }

        Button MakeMotionButton(Transform parent, string name, string label, Action callback) =>
            theme.CreateButton(name, parent, label, callback, PrismUiTheme.CardBg,
                PrismUiTheme.TextPrimary, 12, true, theme.PillSprite, 30f);

        static RectTransform CreateMotionRow(string name, Transform parent)
        {
            var row = PrismUiTheme.CreateRect(name, parent);
            row.gameObject.AddComponent<LayoutElement>().preferredHeight = 32f;
            var layout = row.gameObject.AddComponent<HorizontalLayoutGroup>();
            layout.spacing = 5f;
            layout.childControlWidth = layout.childControlHeight = layout.childForceExpandWidth = true;
            return row;
        }
    }
}
