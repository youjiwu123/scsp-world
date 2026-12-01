# PRISM 自然语言驱动 3D 演出 & 舞蹈/Live 管线 — 专项交接单（2026-11-27）

> **适用范围**：供「**新对话 C：自然语言驱动 3D 演出与舞蹈/Live 管线**」首读接续，受「统筹主对话」统一协调，与「对话 A（渲染/Shader 参数精调）」及「对话 B（建模网格与布料物理）」并行协作、文件严格解耦。

---

## 0. 强制铁律与四对话防冲突边界

1. **零抢跑铁律**：未获用户明确指令（“开始改/执行/跑测试”）前，禁止擅自改代码、跑 Unity、写脚本或派发子代理。
2. **Unity 单实例锁互斥（最高注意）**：当前 3 个专项对话共用 `D:\283_World\unity_283`。**任何时候跑 `Unity.exe -batchmode` 前，必须先检查 `Get-Process Unity` 为 0 且 `D:\283_World\unity_283\Temp\UnityLockfile` 不存在**。
   - Unity 路径：`D:\Programs\Unity\Hub\Editor\6000.1.16f1\Editor\Unity.exe`（PowerShell 必须用 `Start-Process -Wait -PassThru`）。
   - 视频编码器：`D:\MOZA Pit House\bin\ffmpeg.exe`（`h264_nvenc`）。
3. **文件所有权切分（严禁越界踩雷）**：
   - **本对话（对话 C）独占**：
     - `D:\283_World\docs\PRISM_DRAMA_DRIVER_SPEC.md`、`D:\283_World\docs\prism_drama_script.schema.json`、`D:\283_World\docs\drama_catalog_v1\`
     - `D:\283_World\tools\prism_drama_compiler\`（`compile_drama.py`、`validator.py`、`catalog_loader.py`、`visualize_plan.py`、`finalize_*.py` 及新建的自然语言→剧本编译/舞蹈解析器）
     - `D:\283_World\unity_283\Assets\_PRISM\Character\Runtime\PrismDramaCharacterRig.cs`、`PrismExpressionAndMouthDriver.cs`（升级多通道解耦时注意保持既有 `SetExpression`/`SetVowels`/`SetWink` 向后兼容！）及新建演出/舞蹈/镜头运行时组件（如 `PrismDirectorRuntime.cs`、`PrismDanceStageDriver.cs`、`DramaCameraMicroMove.cs`）
     - `D:\283_World\unity_283\Assets\_PRISM\Character\Editor\PrismDramaStep3RunnerEditor.cs`、`PrismDramaCatalogExporter.cs` 及新建 Step 4/5 跑测与出片脚本
   - **严禁修改（归对话 A 与对话 B）**：
     - `Assets/_PRISM/Shaders/`、`PrismCharacterGlobalManager.cs`、`PrismBatch2VerifyEditor.cs`（对话 A 独占）
     - `PrismClothAndColliderDriver.cs`、`PrismClothPhysicsBakerEditor.cs`、`PrismModelPostprocessor.cs`、`PrismCharacterAssemblerEditor.cs`（对话 B 独占；对话 C 只读调用 `PrismCharacterAssemblerEditor.Assemble()`，并调用对话 B 暴露的布料 Reset/Simulate 接口，**不要重复自写布料引擎**！）
     - `PrismGateC1VerifierEditor.cs` 的 `BatchCaptureMultiVarietyPack`（保护基线）。

---

## 1. 已完成并验收的基线资产（Step 1 ~ Step 3）

1. **设计规范与 Schema**：
   - [PRISM_DRAMA_DRIVER_SPEC.md](file:///D:/283_World/docs/PRISM_DRAMA_DRIVER_SPEC.md)（含 §1~§6 协议与 G01–G14 门禁、§7 演出模式 Cutscene vs 实时互动模式 Interactive 共底座规范）
   - [prism_drama_script.schema.json](file:///D:/283_World/docs/prism_drama_script.schema.json)（Draft 2020-12，语义级导演协议，禁止 LLM 输出骨骼旋转/眼皮浮点/世界坐标）
2. **离线实测编目（Step 1，已签发）**：`D:\283_World\docs\drama_catalog_v1\`
   - `actions_v1.catalog.json`（首批 45 条官方片段 × 18/20 双角色共 90 条 18,096 帧轨迹实测，含 `rootMotion.source`、臂展、脚底极值与接点差）
   - `scene_office_0001_0101.catalog.json`（真实加载 Unity 283 事务所全量 3D 世界 AABB、可行走地面、锚点与机位）
   - `face_and_rig_v1.catalog.json`（官方表情曲线、实际通道、碰撞体与二级链路径）
   - `photo_mode_official_table.json`（全 28 人官方 `MotionType` 姿势哈希表 + 28 人 × 10 档独立拍照表情 `faceBehavioursByChara`）
3. **Python 编译器与门禁校验（Step 2，9/9 无放宽 PASS）**：`D:\283_World\tools\prism_drama_compiler\`
   - `compile_drama.py`（已含相机感知 22° V 字开角 Open-Up）、`validator.py`、`catalog_loader.py`、`visualize_plan.py`
4. **Unity 运行时核与 Step 3 实机跑通（G12 / G14 PASS）**：
   - `PrismDramaCharacterRig.cs` + `PrismDramaStep3RunnerEditor.cs`
   - 已产出并通过验证的预览 MP4：`sample_standing`、`sample_walkin`、`office_dance_fuyuko`
5. **已实拍裁决的生理与视觉铁律（严禁违背）**：
   - **视线 LookAt 禁转 `EYE_L/EYE_R` 骨骼**：必须克隆 `PRISM/EyeBall` 材质实例写 `_IrisUV = baseIrisUV + (du, dv, du, dv)`（`yawDegToDu=+0.00625`, `pitchDegToDv=+0.00643`, 限幅 `±12°/±7°`）；`Neck+Head` 合成限 `±26°/±9°`；新目标先眼后颈领先 15~30 帧。
   - **基础表情白名单**：`Preset_Reset_00`、`Preset_Smile_00`；`Preset_LittleSmile_25` 静止显困已剔出默认白名单。
   - **双人 V 字开角**：固定正面双人机位下，双人躯干相对连线向机位打开 `22°~25°`（与官方 `s20_10100100_01_position.json` 实测 `335.4° / 17.8°` 完全一致）。
   - **舞蹈舞台坐标系铁律**：官方编舞全员生成在 `(0,0,0), rotY=0°`（面向 `+Z`），由 `*_root.asset` 写绝对 `pos_x/pos_z`；适配不同朝向的房间时**只能整体旋转舞台父容器，严禁单改单个角色的 `rotationY`**！

---

## 2. 下一阶段核心重构路线（对齐官方 SCSP 逆向实证 P0–P5）

> 完整官方只读逆向报告必读：[scsp_architecture_analysis.md](file:///C:/Users/10455/.gemini/antigravity/brain/11a8c4f5-4589-4377-b881-29c4c63feb3a/scsp_architecture_analysis.md)（基于 190,388 条缓存 + `remote_monoscript.bundle` 2,469 个 C# `MonoScript` 实证）。

目标架构：**「自然语言 / LLM 导演 → 轻量语义剧本 JSON → Python 轻量编译与 G01–G07 门禁 → 轻量事件时间轴 JSON (~10~30KB) → Unity `PlayableGraph` 实时内核（Cutscene 与 Interactive 100% 复用同一套内核）」**。

| 优先级 | 改造任务 | 核心要点与验收标准 |
| :--- | :--- | :--- |
| **P0（架构核心）** | **废除离线 `perFrame` 逐帧骨骼烘焙，切换为轻量事件协议 + Unity `PlayableGraph` 实时混合器** | `compile_drama.py` 输出轻量事件轨（`bodyEvents / upperBodyEvents / faceEvents / lipEvents / lookAtEvents / cameraEvents`）；Unity 侧 `PlayableGraph` + `AnimationMixerPlayable`（0.17s 平滑 CrossFade）+ 强制 `SetApplyFootIK(true)` 消除滑步悬空；支持随时打断切 `out` 收势，打通 Cutscene 与 Interactive 共核。 |
| **P1（与对话 B 协作）** | **对接对话 B 的实时二级物理驱动 + 切镜 `swayReset`** | **不重复造轮子**：直接对接对话 B 已建立的 `PrismClothAndColliderDriver.cs`（读官方 `MagicaCloth2` 骨骼链与大腿胶囊碰撞体），在镜头切换/瞬移事件触发 `ResetCloth(stabilize=0.1s)` 防炸毛。 |
| **P2（反面瘫核心）** | **面部 5 通道解耦 + 独立非周期眨眼 + 语音口型对齐** | 将 `PrismExpressionAndMouthDriver` 拆为独立权重通道（`Eyebrow / EyeL / EyeR / EmotionMouth / LipSyncA-O`），用 `LipWeight` / `SeriousWeight` 混合 + `0.15~0.25s` 平滑阻尼 + 独立相位眨眼 + 眼高光微颤；支持真音频/Fish TTS `audioAligned`（含 `db` 包络与 `offsetFrame=8` 提前 133ms 张口，兼容 `AGENTS.md` 实录时长公式 `0.668 + 0.1681 × 日文去空格字数 + 0.049`）。 |
| **P3（电影镜头语言）** | **SCSP 长焦镜头标准 + Smoothstep 微推拉 + NearClip 裁前景** | 对话默认长焦 **`FOV 15°~20°`**（特写 `10°~12°`）、镜内 `0.05~0.15m` Smoothstep 缓推拉、前景遮挡优先动态调大 `NearClipPlane`（`0.31~1.0m`）而非暴力删家具、可选浅景深 DoF 与角色专属 `PersonalLight`。 |
| **P4（躯体活人感）** | **官方 8 套 `AvatarMask` 上半身覆盖 + `HumanoidTransformOffset` 加性微动** | 复用缓存 `4z6365i/upperbody.mask`、`bothhands.mask`、`neck.mask` 等，在 `PlayableGraph` 挂 `AnimationLayerMixerPlayable`（L1 上半身手势覆盖 + L2 Additive 呼吸/重心微摆 + `Spine/Chest/Neck/Head` 倾听微歪头）。 |
| **P5（舞蹈/Live 复用）** | **封装 `PrismDanceStageDriver` 整包同步播放官方编舞** | 按 `*_scenecreate.json` 同步拉起 `*_01..03.anim` + `*_root.asset`（`pos_x/pos_z`）+ `*_exp.json` + `LipSyncTable` + `*_camera.json`（60fps 绝对帧时钟锁死），全员 `(0,0,0), rotY=0` 仅旋舞台父容器。 |
| **NL 导演闭环** | **自然语言一句话 → 4K60 成片 / 实时互动意图** | 建立面向 LLM 的精简安全词表（扩充 `actions_v1` 动作库、28 人角色卡、283 事务所站位/机位枚举），实现「自然语言描述 → `PrismDramaScript` → 门禁编译/自修 → Unity 4K 渲染或实时试演」端到端闭环。 |

---

## 3. 推荐推进顺序（供新对话首轮与用户确认）
1. **先做 P0 + P2 + P3 最小闭环**：把现有双人对话样本（冬优子 & 透 / 真乃 & 爱依）从“离线逐帧查表 + 广角固定机位 + 扁平面部”升级为“**轻量事件 JSON + `PlayableGraph` (`ApplyFootIK=1`, 0.17s 混合) + 5 通道解耦表情/眨眼 + 18° 长焦微缓动镜头**”，接入对话 B 的布料驱动和对话 A 的 4K 渲染基线，出一条 10~15 秒 1080p/4K60 对比 MP4 验收“活人感”跃升；
2. 再补 **P4（上半身 Mask + 呼吸/歪头微动）** 与 **NL 自然语言→剧本端到端编译器（对接语音/TTS 口型）**；
3. 最后封装 **P5（`PrismDanceStageDriver` 多人官方舞蹈/Live 整包播放）**。
