# PRISM 角色渲染精调 & 建模/布料优化 — 唯一主交接单（V2，2026-11-27）

> **适用范围**：接续本轮已完成验收的 **Batch 1（装配/场景/表情/机位）** 与 **Batch 2（Shader/光照/原生 4K 出图）**，供「**新对话 A：渲染与着色参数精调**」与「**新对话 B：建模网格优化与布料物理**」双线协作共享。
> **每次切对话或完成里程碑前，必须将最新冻结参数与产出路径写回本文件。**

---

## 0. 强制铁律与双对话防冲突协议

1. **零抢跑铁律**：未获用户明确指令（“开始改/执行/跑图”）前，禁止擅自修改文件、跑 Unity、写脚本或派发子代理。
2. **Unity 单实例锁互斥（极重要）**：两个新对话共用同一个 Unity 工程 `D:\283_World\unity_283`。**任何时候启动 `Unity.exe -batchmode` 前，必须先检查 `Get-Process Unity` 为 0 且 `D:\283_World\unity_283\Temp\UnityLockfile` 不存在**；严禁双对话同时跑 Unity 批处理。
   - Unity 可执行文件：`D:\Programs\Unity\Hub\Editor\6000.1.16f1\Editor\Unity.exe`（PowerShell 必须用 `Start-Process -Wait -PassThru`，不能直接 `& $unity`）。
3. **文件所有权切分（避免互相覆盖）**：
   - **对话 A（参数与渲染精调）独占**：
     - `D:\283_World\unity_283\Assets\_PRISM\Shaders\`（`PrismCharacterCommon.hlsl`、`PRISM_CharacterOutline.shader`、`PRISM_Hair.shader`、`PRISM_EyeBall.shader`、`PRISM_FakeShadow_And_DropShadow.shader`）
     - `D:\283_World\unity_283\Assets\_PRISM\Character\Runtime\PrismCharacterGlobalManager.cs`
     - `D:\283_World\unity_283\Assets\_PRISM\Character\Editor\PrismBatch2VerifyEditor.cs`（4K 验证包脚本）
   - **对话 B（建模网格优化与布料物理）独占**：
     - `D:\283_World\unity_283\Assets\_PRISM\Character\Editor\PrismModelPostprocessor.cs`
     - `D:\283_World\unity_283\Assets\_PRISM\Character\Editor\PrismCharacterAssemblerEditor.cs`（仅装配/网格/布料挂载逻辑；**严禁回退其中已冻结的 `renderScale=1.0`、`anisoLevel=16`、`PlaneDropShadow`、`RoomShoes`、`HairAccessory` 与 28 人独立肤色 `_c{cid:00}.mat` 逻辑**；旧 `_StockingSheer=1` 强开备注已由 Stage 5c 正式作废并移除）
     - 新建布料物理/碰撞驱动脚本（如 `PrismClothAndColliderDriver.cs`）及场景道具/网格修复脚本
   - **保护基线（两对话均严禁破坏）**：`PrismGateC1VerifierEditor.cs` 中的 `BatchCaptureMultiVarietyPack`、`D:\283_World\blender\` 已有门禁产出。
4. **交付规范**：
   - 所有 4K 验证包保持 **8~10 张高信号小包**（避免 44 张拉锯战），所有产出图必须亲自 `read_file` 肉眼核查，**先列瑕疵与风险，再列完成项**。

---

## 1. 已封板基线（Batch 1 + Batch 2 全部通过 4K 肉眼验收，严禁回退）

### 1.1 4K 清晰度管线（已锁定）
- `PrismCharacterAssemblerEditor.cs` (`ConfigureRenderer` / `ImportTexture`)：
  - `PlayerSettings.colorSpace = ColorSpace.Gamma`
  - `pipeline.renderScale = 1.0f`，`pipeline.upscalingFilter = UpscalingFilterSelection.Point`（**已根除旧 `0.9f + FSR` 模糊**）
  - `pipeline.msaaSampleCount = 4`，贴图 `anisoLevel = 16`
- 离线截图口径（`PrismBatch2VerifyEditor.Capture4KMSAA4`）：
  - 4K 竖图 `2160 × 2880`、4K 方图 `2160 × 2160`，4× 硬件 MSAA，`camData.antialiasing = AntialiasingMode.None`（关闭后处理 SMAA，硬件 MSAA 在 4K 下最锐利）。

### 1.2 Batch 1 装配 / 场景 / 表情 / 机位已封板项
- **脚底接触阴影 (`P0-1`) & 白鞋防染灰 (`P0-4`)**：
  - `Office_Living_floormat` 地毯是透明队列 `q=3000`。`planedropshadow.mat` 已改用 `Universal Render Pipeline/Unlit` Transparent（`q=3002`, `_QueueOffset=2`, `ZWrite=Off`, `ZTest=LEqual`, `_Cull=0`, `_BaseColor=(0.04, 0.04, 0.06, 0.72)`），复用官方 `tx_lv_000_planedropshadow01.png`，放置于 `shadowY = max(groundY, floorTopY) + 0.004f` 并按双脚站距拉伸椭圆。
  - **禁止改回 `_ZTest=8` 或 `q=2010`**（否则地毯会盖掉阴影且把爱依/小糸右脚白鞋染灰）。
- **室内拖鞋 vs 室外鞋互斥 (`P0-2`)**：按 `Costumes.json["IsWearableLive"]` 互斥开关 `shoes` 与 `RoomShoes`（凛世、透室内仅显示 `RoomShoes`）。
- **发型发饰挂载 (`P0-3`)**：装配器合并读取 `Hairstyles.json["HairAccessoryResourceIdListForClient"]`。
- **真乃实机 `Ref-01` 服装核实**：
  - `Ref-01` 亮柠檬黄套装是 **`set=1010`（`_0617_BOWGIL`，配套发饰 `61700`）**；`set=1002`（`_0259_00BOWG`）原贴图本身是奶白+粉内衬，不是掉色。
- **28 人独立官方拍照表情表**：[photo_mode_official_table.json](file:///D:/283_World/docs/drama_catalog_v1/photo_mode_official_table.json)
  - 姿势按 `CharacterInfos.MotionType` (`01..06` / 季节 `00`) 索引；
  - 表情 **`faceBehavioursByChara` 必须按 `CharacterId` (`01..28`) 索引**（已修复结华睁眼微笑、果穗大笑）。
- **结华圆框眼镜镜片**：28 段程序化椭圆网格 + 128×128 对角青白反光贴图，严密内嵌于圆框内。
- **00 厨房校准机位**：`kitchenStand=(-0.85, -0.001, -0.30)`, `rotY=84°`, `camPos=(1.12, 1.82, -0.10)`, `aim=(-0.85, 0.99, -0.34)`, `fov=46°`。

### 1.3 Batch 2 Shader & 光照已封板项（严禁回退）
- **日间 / 黄昏 / 夜晚主光 (`PrismCharacterGlobalManager.cs`)**：
  - `Day`：`Color.white (1, 1, 1)`（**禁止加偏粉色调**，保证白手套、白裙与柠檬黄纯净）。
  - `Evening`：金橙色 `new Color(1.00f, 0.825f, 0.655f)`，并同步将 283 事务所背景替换至官方黄昏版 `vc7nsui` 全套 6 张手绘夕阳贴图（`living`/`kitchen`/`pdesk`/`prop`/`corridor`/`flowerpot`）+ 其余小道具夕阳比值 `(0.916, 0.658, 0.507)`。
  - `NightLightsOn`：`new Color(0.955f, 0.960f, 0.990f)`，室内保持官方 `0301` 亮灯并同步换用官方夜景厨房贴图 `xq66dmq/t_office_kitchen_02.png`（去白昼亮青色）。
  - `NightDark`：`new Color(0.582f, 0.619f, 0.733f)`（月光冷蓝白，温和下收与暗室融洽且保持五官通透），室内压暗 `(0.30, 0.35, 0.49)`、顶灯熄灭 `(0.22, 0.26, 0.38)`。
- **刘海投射阴影 (`PRISM_FAKE` in `PrismCharacterCommon.hlsl`)**：
  - 在 `TransformWorldToHClip` 之前于**世界空间**沿 `-lightDir * (_FakeShadowOffset * 1.45) + viewDir * 0.0055` 偏移（彻底避开 DX11 Clip-Y 翻转），配合 `Stencil == 1` 严限额头裸肤。
- **修复 `Gloss()` 双倍漫反射冲白**：移除了非金属布料上重复叠加的 `irradiance * albedo`，非金属环境反射系数压至 `0.08`（金属保持 `0.85`）。
- **边缘光 `DepthRim()` 的 MSAA 深度缓冲保护**：
  - 先检验 `abs(selfDepth - viewDist) < 0.25`，且跳过 `_ShadeOn < 0.5`（面部内部，防 `fo_rim1` 鼻梁竖线）；离屏 4× MSAA 下 `_CameraDepthTexture` 为空时安全回落至高次外轮廓 Fresnel（`pow(1 - nv, 4.5)`）。
- **眼白上沿阴影 (`PRISM_EYE`)**：在高光 `hl` 叠加前对 `uv.y ∈ [0.56, 0.94]` 施加柔和冷薰衣草阴影 `(0.75, 0.74, 0.84)`。
- **刘海透眉 (`PRISM_BROW`)**：柔化视角淡出，微提 RGB 避免死黑浮于发丝，有效透明度 `0.72 * _BrowOpacity`。
- **全发色自适应天使环 (`AngelRing`)**：`SAMPLE_TEXTURECUBE_LOD(..., 0.75)` 去锯齿 + 按发色底亮度自适应增益（暗发最高 `1.55×`）+ 融入发色微染 + 头顶球面柔光。
- **近景描边收细 (`PRISM_OUTLINE`)**：`closeOutlineScale = lerp(0.60, 1.0, smoothstep(0.75, 2.1, abs(o.positionCS.w)))`。
- **黑丝 / 灰袜透肉 Fresnel (`_StockingSheer`)**：仅对 `*_skin_*` 开启，自动检测 `bodyskin` 上低亮度丝袜区域（`baseLuma < 0.66`），正面 `N·V→1` 透出暖肤色、边缘 `N·V→0` 压深绒感。

---

## 2. 两个新对话的明确任务边界与待办清单

### 新对话 A：【PRISM 渲染与着色参数精调】
1. **Shader 级分部位曲面细分（方案 A：DX11 Phong Tessellation）— 已验收封板**：
   - **已封板配置**：`#pragma target 4.6` + `[partitioning("fractional_odd")]` + 焊接平滑法线 `v.tangentOS.xyz` 世界空间对称 Phong 投影，在 `PRISM_CharacterOutline.shader`（`FORWARD`、`LB_Outline02`、`ShadowCaster`、`DepthOnly`、`PrismSelfShadowCaster`）与 `PRISM_Hair.shader`（含 `PrismVisibleHair`）全 Pass 同步细分。
   - **分部位默认值（`PrismCharacterGlobalManager.cs` 自动经 `MaterialPropertyBlock` 下发，不修改对话 B 文件）**：
     - `m_face` / 五官 / `glasses`：`face_off`（严格 `tess=1.0, phong=0.0`，4K 实测纯脸区域 `446,400 px` 差异 `0`，`max_diff=0`）；
     - `PRISM/Hair`：`hair_off`（默认 `tess=1.0, phong=0.0`，保留 `hairTessFactor`/`hairPhongShape` 开关以备按需做 A/B）；
     - 细小硬边配饰（`earring`/`hairclip`/`pierce`）：`acce_off`（`tess=1.0, phong=0.0`）；
     - `bodyskin`（`*_skin_*` / `_StockingSheer>0.5`）：`tess=3.50, phong=0.50`；
     - `dress`（裙摆/衣身/袖口/宽发带等大弧面）：`tess=3.00, phong=0.35`；距离衰减 `tessMinDist=2.5m`, `tessMaxDist=7.0m`。
   - **4K 验证包产出**：`D:\283_World\_review_packs\stage1_tess_4k\`（`raw/` 10 张原生 4K PNG：`T01~T10`、`01~04` OFF/ON/8× 差分对比板、`05~08` 原生 1:1 裁切图、`tess_profile_audit.txt`）。
2. **四时态闭环与通用二次元天空盒（阶段 2）— 已完成 L0 定点收口并正式封板（2026-11-27 11:00）**：
   - **四时态打光与室内同步（`PrismCharacterGlobalManager.cs`，已封板参数）**：
     - `Day`（锁定）：主光 `(1.0, 1.0, 1.0)` 纯白，283 事务所无损还原白天原贴图与原色；
     - `Evening`（锁定）：主光 `(1.00, 0.825, 0.655)` 金橙，按原贴图名精准替换官方 `vc7nsui` 全套 6 张手绘夕阳贴图（`living`/`kitchen`/`pdesk`/`prop`/`corridor`/`flowerpot`），其余小道具乘 `(0.916, 0.658, 0.507)`；
     - `NightLightsOn`（锁定，对齐 `0301` 实测比值 `1.000`）：主光 `(0.955, 0.960, 0.990)` 冷白荧光灯，室内保持亮灯，厨房同步替换官方原装夜景贴图 `xq66dmq/t_office_kitchen_02.png`（消除厨房侧窗与瓷砖白昼亮青色），窗外树影压冷夜绿 `(0.36, 0.44, 0.58)`；
     - `NightDark`（锁定，深夜关灯）：主光由 `(0.640, 0.680, 0.805)` 等比温和下收 9% 至 `(0.582, 0.619, 0.733)`，`eqColor=(0.062, 0.079, 0.127)`、`gndColor=(0.024, 0.029, 0.048)`（白裙与暗室融洽不刺眼，同时五官通透、自然触发 `_GlowInDarkness`）；室内同步换用 `t_office_kitchen_02.png` 并整体压暗 `(0.30, 0.35, 0.49)`、顶灯熄灭 `(0.22, 0.26, 0.38)`。
   - **解耦天空盒策略（`OfficeSkyMode`）+ 自研 `PRISM/AnimeSkybox` (`Assets/_PRISM/Shaders/PRISM_AnimeSkybox.shader`，已封板)**：
     - `AnimeProceduralSkybox`（默认）：隐藏官方 2D 天空背板、保留透明 `283` 窗字，360° 渲染 Gamma 校准的日系渐变、蓬松双色云、黄昏落日与夜晚满月繁星；**夜间满月已精调至 `_CelestialDir=(0.064, 0.094, -0.9935)`、`_CelestialSize=0.0235`（悬停于“3”与“8”之间纯蓝空隙，零碰字零遮挡），夜空星点提亮至 `_StarIntensity=2.15`、`_StarDensity=92`、`_CloudOpacity=0.46`（全景与 1:1 窗口均清晰可读）**；原生支持拖入任意 CC0 4K 2:1 全景图（`externalDay/Evening/NightPanorama`）一键接管；
     - `ExternalSkybox`：隐藏官方背板，直接透出自定义天空盒或 `ext_283` 室外 3D 世界；
     - `OfficialOfficeSky`：一键切回官方 `Office_Sky_Group` 内置子组作风格基准对比。
   - **4K 封板复验包产出**：`D:\283_World\_review_packs\stage2_time4_4k\`（[00_STAGE2_FOUR_TIMESTATES_BOARD.png](file:///D:/283_World/_review_packs/stage2_time4_4k/00_STAGE2_FOUR_TIMESTATES_BOARD.png)、[01_STAGE2_KITCHEN_FOUR_STATES.png](file:///D:/283_World/_review_packs/stage2_time4_4k/01_STAGE2_KITCHEN_FOUR_STATES.png)、[02_STAGE2_S03_WINDOW_1TO1_CROP.png](file:///D:/283_World/_review_packs/stage2_time4_4k/02_STAGE2_S03_WINDOW_1TO1_CROP.png)、`raw/` 9 张原生 4K PNG：`S01~S09`）。
3. **着色与全服装系统性精调（阶段 3）— 对话 A 侧已实施并完成 12 张 4K 复验（待补 `Assembler` 5 行 CAB 映射后做最终 40/全量封板）**：
   - **渲染管线与 4K 抗锯齿口径定稿**（`PrismBatch2VerifyEditor.CaptureSharpSSAA4K`，经 `V10a/V10b/V10c` `1:1` 像素对比与梯度实测锁定）：
     - 终版离线 4K 出图采用 **`1.5× SSAA + 4× 硬件 MSAA（关闭 SMAA 后处理）+ Lanczos 降采样`**（`V10b` 细节锐度梯度 `gradX=3.947 / gradY=3.379`，高于 `SMAA High` 的 `3.789 / 3.227` 与原生 `4× MSAA` 的 `3.684 / 3.165`；彻底根除发丝与金边斜线锯齿，同时保留眼睫毛与织纹零模糊）。
   - **狭窄空间 / 车厢防误触深度边缘光（`PrismCharacterGlobalManager.cs` + `PrismCharacterCommon.hlsl`）**：
     - 新增 `RimEnvironmentMode`（`OpenOrStage` / `TightInterior`[默认] / `Off`）、`rimIntensity`、`tightSpaceMinDepthJump = 0.85f`（米）、`tightSpaceSkinRimScale = 0.45f`、`allowDepthlessRimFallback = false` 及公开方法 `SetRimEnvironment(...)`；
     - `SetPreset()` 不再强行覆盖用户/场景设置的 `rimMode = Off` 或 `depthOffsetRim = false`；
     - `DepthRim()` 在 `TightInterior` 下对 `<0.85m` 近距靠垫/车身/肢体自遮挡跳变平滑归零（`V03` vs `V04` 实测消除小腿靠沙发边假白条，`changed_px=10,180, max_diff=42`），并默认禁止深度失效时把高次 Fresnel 涂满大腿/肚皮。
   - **高俯拍鼻梁高光防“老鼠脸”（`PrismCharacterCommon.hlsl` + `AngelRingUpdater.AssignSlot()`）**：
     - `AssignSlot()` 通过 `MaterialPropertyBlock` 精确标记 `_PrismIsFace` 与 `_PrismIsSkin`；
     - 官方人脸贴图 `*_face_00_col.png` 在鼻梁处均预烤约 `450~900 px` 纯白高光圆点。高俯拍视角（`v.y > 0.20`）下自动将该纯白鼻点向暖肤色柔和收敛（平视/仰视保持原貌），`V02` 复验消除 `R33` 桐子俯拍白三角鼻尖（`R33 vs V02` `changed_px=48,171, max_diff=84`）。
   - **发丝/眉/丝袜/轮廓常规校准（`PrismCharacterCommon.hlsl`）**：
     - `AngelRing`：改用按最大通道归一的发色微染并重调暗发/红发/金发亮度曲线（`lerp(1.90, 0.82, smoothstep(0.06, 0.72, baseLuma))`），`V05` 深紫黑发咲耶、`V06` 红发果穗、`V07` 金发巡光泽均通透不溢出；
     - `PRISM_BROW`：有效透明度调至 `0.88 * _BrowOpacity` 兼顾黑发与浅发透眉；
     - `_StockingSheer`：黑丝中心透肉增益微提至 `0.68`、灰袜收至 `0.44` 并绑定受光衰减（`V07`、`V08` 复验通过）；
     - `PRISM_OUTLINE`：皮肤/面部轮廓在夜景保留暖棕倾向，近景缩边平滑收细至 `lerp(0.56, 1.0, smoothstep(0.75, 2.2, abs(w)))`；
     - 路加半透轻纱与裙摆（`V09` 黄昏）通透自然。
   - **高阶演出服缺失资产与着色属性补齐（边界说明）**：
     - **已完成**：补齐 `D:\DeepSeek-Workspaces\default-workspace\projects\shinycolors\output\seiseki_283_world\assets\chara\shared\blackcube_{px,nx,py,ny,pz,nz}.png`，已通过 `V01` 解锁 `24imcf`（零回退）；并在 `PRISM_CharacterOutline.shader` / `PRISM_Hair.shader` / `PrismCharacterCommon.hlsl` 中正式支持 `_LightTex`、`_Intensity`、`_SpeedL/LY/M/MY`、`_BloomThreshold`、`_BloomIntensity`。
     - **已由对话 B 于第 3 棒合并（2026-11-28）**：`PrismCharacterAssemblerEditor.cs` (`MaterialFrom`) 已合入全部 5 行 CAB 映射（`cab-ab4ab8ce...` `*_bloom`、`cab-4f44a886...` `cscn01`、`cab-74eb907c...` `hair_01_bloom`、`cab-9a5ce73d...`、`cab-bb97489a...`），全库剩余未知角色着色器 CAB 为 **`0`**（另 82 份历史未解出 Bundle 的 `"shader": ""` 空字串材质如 `2133_03brst` 非着色器映射缺失）。
   - **阶段 3 4K 复验包产出**：`D:\283_World\_review_packs\stage3_verify_4k\`（`4k/` 与 `raw/` 共 12 张：`V01~V10c` 及 `crops/` 1:1 裁切）。
4. **阶段 4-R2：实机 `GameAssembly.dll` X86-64 控制器反汇编 100% 落盘 + 4K 几何解耦（2026-11-29 05:01 已完成并肉眼复验 6 张 4K 图 + 7 张 1:1 裁切，待用户签字）**：
   - **反汇编依据**：直接用 `Il2CppDumper` + `capstone` 反汇编实机 `<SCSP_GAME_DIR>\GameAssembly.dll`（160,661 方法）与 DXBC，替换了阶段 4 首版中所有拍脑袋近似式：
     - **官方 `_CameraClipBias`（`RenderManager._onUpdateLdrOrHdr`, `0x523E850`）**：`(near * far) / (far - near) * (usesReversedZBuffer ? -1 : 1)`（修正旧 `near * 0.12` 小 8.3 倍的问题；同时恢复眉毛 `_ZBias=0.02` 2cm 前移与服装内折描边 `min(viewN.z*0.01,0)` 8mm 后推）。
     - **官方 `OutlineController.CalculateAdjustValue`（`0x4C2CA10`）+ `SetOutlineAdjust`（`0x5222230`）**：`outlineAdjust=0.7f, outlineResizeRate=0.5f`，`s = dist * sin(fov*0.5*Deg2Rad) * 5.0`，`adj = Lerp(1, s, resizeRate) * adjust`，`_OutlineAdjustBuffer[i] = (adj, Max(0, adj-1), 0, 0)`；`_ScaleZBuffer` 按 `CharacterShaderManager..cctor` 默认保持 `0.0f`（取 `_OutlineTex.g` 细描边通道）；删除旧 `outlineBaseCalibration=1.65f` 与 `Pow` 近似。
     - **官方 283 事务所主光 + 相机相对自阴影（`PrismShadowMapPass`, `0x522F830..0x52337F0`）**：主光恢复实测正顶微前 `ToLight=(0, 0.99452, 0.10453)`（关闭旧假侧窗光 `useWindowSideKeyLight=false`）；专用自阴影图采用官方相机相对角度 `verticalShadowAngle=30°, horizontalShadowAngle=10°`、`4096×4096`、`5×5 Tent`、`useSoftShadowResharpen=false`、`shadowRange=10m` 与逐纹素缩放偏移 `texelSizeWS=(2/proj.m00)/size`（`receiverDepthBias=1.0*texel`, `receiverNormalBias=1.85*texel`），消除衣褶杂影与羽那大腿斜条伪影。
     - **官方 `AngelRingController.CalculateRingMatrix`（`0x4C18B50`）**：严格按汇编四元数顺序 `(q1 * q2) * q3`（适配直立 `Head` 骨 `headDir = head.up`），与官方 `HairRingB.asset`（`+Y/+Z` 亮翼）完美对齐，前/后/侧 360° 还原自然左亮右柔天使环；同步对齐 `HairZBiasController`（`planeCameraDir = -camera.transform.forward`）。
     - **官方眉毛与镂空网纱修复（`PC_Renderer.asset` + `PrismCharacterCommon.hlsl`）**：在 `PC_Renderer.asset` 关闭非官方 `PRISM PrismVisibleHair` 与 `PRISM GreaterDepth`（与官方 `Prism Default Renderer` 一致）；`_PrismBrow > 0.5` 在官方对齐态按 `CharacterUnlit` 输出原深色并剔除透明边与多余描边/自阴影投射（根除黑发灰白假眉）；`PRISM_OUTLINE` 对 `_UseAlphaClip != 0` 材质补做 `AlphaCut`（消除羽那格子泡泡袖镂空孔里的棕色背面描边三角）。
     - **4K 几何平滑与官方着色解耦**：`enablePhongTessellation` 与 `officialParityMode` 解耦，4K 出图开启分部位 Phong Tessellation（`bodyskin=3.5/0.38`, `dress=3.5/0.40`, `hair=2.5/0.25`），并严格排除五官、细配饰以及双面/镂空/半透布料（`_Cull==0` / `_UseAlphaClip==1` / `_BlendDstFactor>0`），消除 4K 下袖口/发丝折线棱角且羽那裙衩与泡泡袖零脏斑。
     - **阶段 4-R3 细节精调、后处理与 4 档运行画质（2026-11-29 05:24 落盘并完成 8 张 4K 对照图 + 9 张局部放大核查）**：
       - **黑发天使环亮度与半径还原（零修改 B 线文件）**：在 `AngelRingUpdater.AssignSlot()` 通过 `MaterialPropertyBlock` 自动识别并无损抵消旧装配器对黑发的 `0.76` 压暗与暖棕 `_DarkColor` 覆盖；将通用旧默认半径 `0.14` 回归官方 `0.12` 并前移中心偏移 `(0, +0.008, +0.018)`，冬优子近景（`P07`/`C01`/`C04`）刘海与双马尾光环清晰明亮。
       - **下巴底面重影根治 + 自阴影紧包围盒**：`PRISM_OUTLINE` 为面部下颌底面（`viewN.z < -0.20`）与皮肤锁骨凹槽（`viewN.z < -0.18`）增加内折深度后推，彻底消除透 `C00` 下巴下方断续重影线且不伤任何外轮廓；自阴影改用阴影视角紧 AABB 包围盒，提升双人同屏阴影精度。
       - **官方拍照景深（Bokeh DOF）+ 非 HDR 泛光（`LdrBloom`）+ `StageLive` 舞台预设**：`PrismCharacterGlobalManager` 新增运行时托管全局 `Volume`（`enablePhotoDof` 自动对焦角色头部、`f/5.6`、`50mm`；`enableLdrBloom` 白天默认关闭，舞台仅对 `>=0.96` 边缘光与发光部位轻微泛光），新增 `LightingPreset.StageLive`（平衡舞台聚光 `0.88/0.87/0.92` + 官方 `DepthOffset` 外轮廓白边 + 轻泛光 + 景深，根除夜场人像自发光感）。
       - **运行时 4 档画质预设**：新增 `QualityTier`（`LowSpec` / `StandardOfficial` / `High4K` / `UltraOffline4K`）与 `ApplyQualityTier()` 一键切换分辨率倍率、抗锯齿、阴影图尺寸、曲面细分与贴图 Mip 上限。
   - **尚待后续跟进项（诚实留档）**：
     - **大角度弯曲手肘棱角（`P08` 羽那）**：属手游低模关节段数与线性蒙皮塌陷（Shader 曲面细分无法凭空新增关节循环边），需对话 B 做选择性网格细分及 `TwoBoneConstrain` 手肘约束。
     - **中景低机位锁骨细线（`P05`/`C04`）**：`P07` 近景已干净，`P05` 中景低角度锁骨窝仍有一丝极细阴影折线；另官方皮肤贴图本身在心形吊坠下方绘有两条柔和锁骨线。
     - 对话 B 侧待切换 8 个新 `PRISM/*` Shader（含 `CAB-c6520ec0...` → `PRISM/CharacterUnlit`）、按发型读 `m_hair_*.prefab.json` 的 `offset/tiltTopRate/sphereRadius`，以及 `PlaneDropShadow` 官方透明度（`0.29`）。
     - 场景原生低模背景（如窗户 “283” 立体字与旧贴图）在 4K 放大后本身露棱角，属场景资产侧而非角色着色侧。
   - **阶段 4-R3 8 张 4K 复验原图 + 9 张 1:1 放大裁切**：
     - 原图：`D:\283_World\_review_packs\stage4_official_parity_4k\4k\`（`P01`~`P08`，日志 `unity_parity_r10.log`，`EXIT=0`）
     - 局部放大：`D:\283_World\_review_packs\stage4_official_parity_4k\crops\`（`C00`~`C08`）
5. **阶段 5：Hydrogen 蜂群全链路只读深查 + 零私货官方对齐修复 + 12 张华丽/简洁服装与房间/走廊 4K 拍照包（2026-11-29 06:20 已完成并逐张肉眼验图）**：
   - **4 路 Hydrogen (`gemini-4-hydrogen-high`) 全链路只读审计（全部用完即 `kill`）**：
     - 场景与全局配置全量实提：全库无 `OutlineSetting` 独立资产（0 命中）；Live / 3D Home / 剧情实场挂 `OutlineParameterHolder(0.8 / 0.8)`，283 事务所 Diorama 相机未挂回落 `0.7 / 0.5`，精确公式为 **`5.0 * dist * tan(fov * 0.5 * Deg2Rad)`**（修正旧代码 `sin`）；`DefaultVolumeProfile` 全场景开启角色自阴影并覆盖 **`horizontalShadowAngle = 0.0`**、`verticalShadowAngle = 30.0`、`shadowRange = 10`、`shadowMapSize = 4096 -> 4095`、`softShadowQuality = 2 (9-tap 5×5 tent)`、**`useSoftShadowResharpen = false`**、`receiverNormalBias = 1.85`、`useNdotLFix = true`；283 事务所三态统一 `OfficeDaySH`（DC `0.1803, 0.2257, 0.3069`）、LDR 无 Bloom/无 Tonemapping/无 Rim 关键字。
     - 全部官方角色 Shader（13 个核心/扩展 + 5 个舞台）逐 Pass / 逐 DXBC 比对：确认 `hair_050_VS` & `characteroutline_205_VS` 输入不含 `NORMAL0`、无条件用 `TANGENT0` 挤出；官方自阴影读 **`_PrismSelfShadowParam`**；官方无 `PrismVisibleHair` / `GreaterDepth` Pass。
     - 1041/1041 材质 + 1445/1445 `.png.meta` + FBX UV0 全量实测：`hair_linemask.png` 与官方 MD5 一致；透 `20_face_lmask.png` 将颈底 12 顶点压至 `R=0.000`；发现对话 B 导入器将全部 1445 张贴图（含 `_OutlineTex`/`_ShadeTex`/`_MaskTex`/`_RimEffectTex`）均设为 `sRGBTexture=1`。
     - 本地代码清查：揪出 `Benchmark()` 每次重置 `PC_Renderer.asset` 强开 `GreaterDepth` 与 `PrismVisibleHair`，以及 `officialParityMode=true` 下仍生效的 8 处非官方私货。
   - **对话 A 已落地修复（零修改对话 B 文件）**：删除 `_PrismIsFace`/`_PrismIsSkin` 下巴后推私货；`PRISM_OUTLINE` 无条件使用 `TANGENT0`；`SelfShadow` 读 `_PrismSelfShadowParam`；`PRISM_BROW` (`GreaterDepth`) 在 `Parity=1` 下 `discard`；`CalculateAdjustValue` `sin → tan`；`horizontalShadowAngle = 0f`；`Parity=1` 关 Phong 细分（且 `hairTessFactor=1.0/0.0`）、关 `-0.20` MipBias、关 `hairFallbackNdotL`、开 `useOfficeDayProbe`；`PRISM/HairBloom` 纳入天使环还原；`StageLive` 还原真暗背景 (`0.26/0.23/0.38`) 并压低角色光 `(0.72, 0.71, 0.78)`；`DisableNonOfficialBrowFeatures()` 在 `Benchmark()` 后关闭非官方双 Pass；补修 `EyeBall` / `CharacterUnlit` / `NormalTextureMaskBlend` / `PrismSelfShadowCaster`。
   - **阶段 5 产出（已全部 `read_file` 肉眼核查通过）**：
     - 12 张 4K 原图：`D:\283_World\_review_packs\stage5_verified_parity_photo_4k\4k\`（`S01`~`S12`，日志 `unity_stage5_r2.log`，`EXIT=0`）
     - 7 张 1:1 微距：`D:\283_World\_review_packs\stage5_verified_parity_photo_4k\crops\`（`C01`, `C01b`, `C02`~`C06`）
     - 4 份原始审计报告：`scratch\report_01_scene_configs.md`、`report_02_shaders_dxbc.md`、`report_03_materials_textures.md`、`report_04_local_code_audit.md`。
   - **待对话 B 接手与已知局限**：对话 B `ImportTexture()` 需对数据贴图关闭 `sRGBTexture`，`ConfigureRenderer()` 需停止强开 `GreaterDepth`/`PrismVisibleHair`，并修复 `m_teeth_tongue` Stencil 与 `m_mouth_inner` 描边归零；`C02` 极近特写白袖子斜面的轻微阴影步进属官方 4096 9-tap PCF + `_DiffuseBlur=0.05` 原生表现；羽那大角度弯肘棱角仍需对话 B 网格/约束处理。
6. **阶段 5b / 5c：魔改对比定位“太白”根因 + 关闭假透肉 + 7 套新款半透/新丝袜实测 + 剩余 5 个辅助 Shader DXBC 清零（2026-11-29 06:40 已完成并逐张肉眼验图）**：
   - **定位 Stage 5b “偏白”真因（像素实测定案）**：
     - 实测面部受光 RGB 与官方原图几乎完全一致（误差 `±1/255`：果穗官方 `(253,233,225)` vs 本机 `(255,235,228)`；冬优子官方 `(254,236,222)` vs 本机 `(254,237,222)`）。
     - Stage 5b 观感发白纯粹是因为实验时关闭了角色自阴影（`selfShadows = false`），导致脖子、裙下、手臂与躯干的官方投影全部消失。
     - **Stage 5c 平衡 4K 预设（已实测）**：保持 **`selfShadows = true`** 并切到 **`16-tap 7×7 Tent` (`shadowFilter = 3`) + `shadowNormalBiasTexels = 2.0f` + `diffuseBlurOverride = 0.085f`**，同时保留温和分部位 Phong Tessellation（`bodySkin = 3.5 / 0.28`, `dress = 3.5 / 0.32`, `hair = 2.5 / 0.22`）去身体/腿部/马尾折线，并默认关闭假透肉叠加（`enableStockingSheer = false`）。
   - **剩余 5 个辅助 Shader DXBC 差异全部清零（零编译报错）**：
     - `PRISM_CharacterUnlitBloom.shader`：`RenderType="Opaque"`、`LDRBloom` 改用官方 Rec.709 亮度（去 `_BloomIntensity` 与重复 `ApplyEmission`）、`ShadowCaster` 改用 `ZWrite [_ZWrite]` 与普通 VP `PRISM_DEPTH`。
     - `PRISM_HairBloom.shader`：`LDRBloom` 对齐 `Cull Back` / `ZWrite [_ZWrite]` / 官方 Blend 与完整 `PrismFrag`（去非官方阈值裁剪与 `_BloomIntensity`）。
     - `PRISM_MaskedRigid.shader`：补齐官方 4 通道 `Blend [_BlendSrcFactor] [_BlendDstFactor], [_BlendSrcFactor] [_BlendDstFactor]`。
     - `PRISM_TextureAddScrollCustom.shader`：补齐官方 `(_ZBias + 0.01)` 深度偏移并移除多余 `_Color` 乘法。
     - `PRISM_TextureAddScrollLightAdjust.shader`：补齐官方 `_ZBias` 偏移与 `_EmissionMap` 采样。
   - **Stage 5b / 5c 产出（全部 4K 原图 + 1:1 裁切均已 `read_file` 核查）**：
     - Stage 5b 魔改对比包：`D:\283_World\_review_packs\stage5b_hybrid_mod_compare_4k\`（`4k/` `M01~M08` + `crops/` 7 张 A/B 对比图，日志 `unity_stage5b_r1.log`）
     - Stage 5c 新款半透/新丝袜与平衡 4K 包：`D:\283_World\_review_packs\stage5c_new_sheer_translucent_4k\`（`4k/` `N01~N08` + `crops/` `C01~C04`，日志 `unity_stage5c_r1.log`，`EXIT=0`）
   - **肉眼复验残余微瑕（如实留档）**：
     - `C04_N08_Toru_Chin_028.png`（透下巴 1:1 微距）：`bodySkinPhongShape=0.28` 大幅改善了 `0.38` 时的鼓包，正常观看无感知，但 4K 1:1 放大下巴底沿仍可见几像素极细断续发丝级接缝痕（脖子细分 vs 脸部不细分交界所致）；
     - `C01_N01_Nichika_SheerSkirt.png` 腹部与 `C03_N03_Fuyuko_NewMaid_Legs.png` 大腿上沿阴影边界在 1:1 放大下仍有轻微锯齿（对话 B 关闭 `*_sd.png` DXT 压缩后可进一步干净）；
     - `C02_N02_Luca_Translucent.png` 右袖口荷叶边底侧有一处极小黑色碎三角（薄双面袖边背面描边露角）。
7. **阶段 5d：第一档画质默认落盘 + 半透泡泡袖曲面平滑与描边后推实测定论（2026-11-29 12:01 已完成并肉眼验收）**：
   - **第一档画质已锁定为 `PrismCharacterGlobalManager` 与 `High4K` / `UltraOffline4K` 默认值**：`enablePhongTessellation = true`（`bodySkin 3.5/0.28`, `dress 3.5/0.32`, `hair 2.5/0.22`）、`shadowFilter = 3`（16-tap 7×7 软阴影）、`shadowNormalBiasTexels = 2.0f`、`diffuseBlurOverride = 0.085f`、`enableEyelidShadow = true`、`enableOverheadNoseSoften = true`、`AnimeProceduralSkybox`；第三档全部保持默认关闭；`StandardOfficial` 仍保留一键纯官方基线。
   - **第二档试测（`stage5d_sheer_tess_test_4k`，`T01~T04` + `C01~C04`）实测结论**：
     - **半透低模泡泡袖（路加 `2684utkt02`）**：放开 `enableSheerClothTessellation`（`3.0 / 0.28`）后直边略微拱圆，但因 GPU Phong 细分**无法移动原始低模顶点位置**，6~8 边形泡泡袖最外侧尖折角仍保留——**证实此类极低面数泡泡袖必须由对话 B 离线网格细分（如 Loop / Catmull-Clark，真正平滑顶点位置）治本**。
     - **布料背面描边后推（`enableClothOutlinePushback`）**：虽可消除路加右袖口小黑点、胸口宝石描边锯齿，且羽那 `T03` 格子袖与白裙衩零脏斑，但肉眼复核发现它会把日花 `T02/C04` 裙面上的白色小蝴蝶结描边推淡/丢失。
     - **安全回退默认**：两项试测代码与独立开关均保留在 `PrismCharacterGlobalManager.cs` / `PrismCharacterCommon.hlsl`（按需可随时单开），但默认保持关闭（`enableSheerClothTessellation = false`, `enableClothOutlinePushback = false`），确保零回归。
   - **Stage 5d 产出**：`D:\283_World\_review_packs\stage5d_sheer_tess_test_4k\`（`4k/` `T01~T04` + `crops/` `C01~C04`，日志 `unity_stage5d_r1.log`，`EXIT=0`）。
8. **阶段 6（终版全收口，2026-11-29 14:28 获用户授权统合收口，全部 7 张 4K + 3 张 1:1 裁切肉眼验收通过）**：
   - **缺口 ①：`ENABLE_EMISSIVE_COLOR` 全局关键字门控（彻底治好冬优子绿发白天冲白变荧光绿）**：
     - 反汇编实锤 `PRISM.Rendering.RenderManager._onUpdateLdrOrHdr @ 0x523E850` 同步写 `Shader.SetKeyword(EmissiveGlobalKeyword, isHdr)` 与 `UrpAsset.m_SupportsHDR (0x4D) = isHdr`；全部 5 个官方角色 Shader（`Hair`/`HairBloom`/`CharacterOutline`/`CharacterUnlitBloom`/`EyeBall`）中 `ENABLE_EMISSIVE_COLOR` 均为全局关键字（`m_KeywordFlags=0`），LDR 白天 283 事务所关闭该关键字时 Forward Pass 0 条 Emission 指令；
     - 已在 5 个 Shader + `PrismCharacterCommon.hlsl` 补齐 `#pragma multi_compile_fragment _ ENABLE_EMISSIVE_COLOR` 门控（且 `PRISM_HairBloom` `LDRBloom` Pass 对齐官方不采 `_EmissionMap`），`PrismCharacterGlobalManager` 在 `Day`/`Evening`/`NightLightsOn` 默认关闭、在 `NightDark`/`StageLive` 自动开启（并支持手动覆盖）。
     - **像素实测验证（冬优子 `m_hair_18_003_00000` 绿发区）**：修复前 `F01` 中位 `(34,246,30)`、`p90=(99,255,99)`、`G>=254` 占 **`42.4%`**；修复后 `F02` 中位 **`(23,155,30)`**、`p90=(99,215,99)`、`G>=254` 降至 **`0.0%`**，绿发渐变完整回归；`F03` 舞台暗场自动点亮自发光正常。
   - **缺口 ②：`HairMetaComponent` 染眉替换补全（解锁全库 868 套特殊发型染眉）**：
     - 在对话 B 已实现的 `AccessoryMetaComponent` / `MaterialHolderComponent` 基础上，于 `PrismCharacterAssemblerEditor.cs` 补齐 `m_hair_*` 的 `HairMetaComponent.materialHolderMeshRenderers` 收集（`applyOrder = -10`，先于配饰/眼罩生效）与 `m_eyebrow_off_l`/`m_eyebrow_off_r` 槽位映射；`F07` 实测真乃 `601021` 黑发黑眉、`F06` 日花 `2784wsdr` 粉色蝴蝶结美瞳+妆容、`F05` 树里 `82425` 暗场发光紫环美瞳、`F07` 咲耶 `1005500` 眼罩遮眼全部生效无穿模。
   - **缺口 ③：`SwitchModel` 默认第 0 组互斥（治好全库 254+ 套多形态服装/配饰闪面穿插）**：
     - 在 `PrismCharacterAssemblerEditor.BindModule()` 新增 `ApplyDefaultSwitchModels()`，按官方 `SwitchModel.Awake() -> DoSwitch(0)` 启用 `unit[0]` 并隐藏 `unit[1..N] \ unit[0]`，同时严格跳过 `Shoes` / `RoomShoes` 以保留已封板室内鞋互斥规则；`F04` 实测真乃 `0791_vogr01`（`VOYGER01` 4 形态，隐藏 14 个重叠衣件 + 6 个重叠帽件）胸口/裙面/帽子 100% 零闪面。
   - **Stage 6 产出**：`D:\283_World\_review_packs\stage6_final_closeout_4k\`（`4k/` `F01~F07` + `crops/` `C01~C03`，日志 `unity_stage6_r1.log`，`EXIT=0`）。

### 新对话 B：【PRISM 建模网格优化与布料物理】
0. **官方对齐与装配收口（P0 + P1 已于 2026-11-29 07:07 实施并完成 8 张 4K + 10 张 1:1 裁切肉眼验收，零修改对话 A 文件）**：
   - **P0-1 数据贴图去 sRGB + 精控贴图去压缩（`PrismCharacterAssemblerEditor.ImportTexture` + `ReimportAllExistingDataTextures`）**：
     - 所有非颜色数据贴图（`_OutlineTex`/`_ShadeTex`/`_MaskTex`/`_RimEffectTex`/`_SpecularMap`/`_NoiseTex`/`_BumpMap`/`_ParallaxMap` 及对应文件名如 `*_lmask*`/`*linemask*`/`*_ot_*`/`*_sd*`/`*_bs_b*`/`*_st*`/`*_rmask*`/`*_spmap*`/`*_rnoise*`）强制 `sRGBTexture = false`；
     - 所有 `_ShadeTex`（含 512px `*_face_sd` / `*_bs_b` / `*_st`）与 `_OutlineTex`（`*_lmask*` / `hair_linemask`）同步设为 `TextureImporterCompression.Uncompressed`；
     - 已对存量 `Assets/_PRISM/Generated/Textures` 完成全量重导：**`srgbFixed = 661`，`uncompressedFixed = 154`**。
   - **P0-2 `ConfigureRenderer()` 停止强开非官方双 Pass**：移除对 `PrismVisibleHair` 与 `GreaterDepth` 的 `InstallPass` 重置，仅保留 `PRISM LB_Outline02`（`PC_Renderer.asset` 实测 `PRISM LB_Outline02: 1`, `PRISM PrismVisibleHair: 0`, `PRISM GreaterDepth: 0`）。
   - **P0-3 `MaterialFrom()` 全面切换至对话 A 的 8 个 DXBC 对齐 `PRISM/*` Shader**：`TextureAddScrollCustom`（`vogr01..06`）、`TextureAddScrollLightAdjust`（`cscn01` 实测裙内星空流光从黑块恢复为半透蓝星流光）、`UnlitTransparent`、`CharacterUnlit`（眉毛/睫毛/丝带）、`CharacterUnlitBloom`、`MaskedRigid`（`m_mouth_inner`）、`NormalTextureMaskBlend`、`HairBloom`。
   - **P0-4 移除材质强行篡改 + 口腔/天使环/Cubemap 对齐**：
     - 移除黑发暖棕 `_DarkColor` 覆写、`0.76` `_AngelRingColor` 压暗、`_StockingSheer = 1` 强开与 `FakeShadow._ZWrite = 0` 篡改；保留 28 人独立肤色 `_c{cid:00}.mat`；
     - 取消 `m_teeth_tongue` 强改 Stencil 32 与 `m_mouth_inner` 描边归零，还原官方 `HoleMouth(Stencil=32) -> MaskedRigid(ZTest=Always, RQ=2011) -> teeth_tongue(StencilComp=Always, ZTest=LEqual, RQ=2012)` 口腔管线（`B01`/`B07`/`B08` 大笑/张嘴复验干净）；
     - 新增 `ApplyOfficialAngelRingFromPrefab()` 从每套 `m_hair_*.prefab.json` 读取 `PRISM.AngelRingController` 的 `offset`（从 `hair_boneGp` 空间转换到直立 `Head` 局部空间）、`tiltTopRate` 与 `sphereRadius` 写入 `AngelRingUpdater`；
     - `RingCube()` 改用 `GraphicsFormat.R8G8B8A8_SRGB` + `SetPixelData` 原始字节写入，统一 `hair_ring_a..e.asset` 全部 5 份 Cubemap 的 `m_ColorSpace = 1`（并补齐 `hair_ring_d.asset` 与 `hair_ring_e.asset`）。
   - **P1 装配扫尾（`2162_18AKZN` / `BindOffice` / `PlaneDropShadow` / `prop_paper11`）**：
     - **`2162_18AKZN` (`setId=318008`) 零崩溃**：定位根因为 `m_acce_92162_18akzn_00_18`（及全库 9 套 `m_acce_9xxxx_*` 妆容配件）的 `MaterialHolder` 下含 2 个同名 `M_eyelash`（Unity FBX 导入后自动追加 `" 1"` 后缀为 `M_eyelash 1`）；`BindModule()` 已升级为相对层级路径 + 同名序号消费 + 末尾 `" \d+"` 后缀归一化匹配，`setId=318008` 零报错装配出图（`B08` / `C07`）；
     - **`BindOffice` 透明裁剪 + `PlaneDropShadow` 官方透明度**：对 `cab-4a06ea77...` 及 `m_office_living_obj01`/`m_office_living_obj04`/`ob_10502_asagaopot_01` 开启 `_AlphaClip=1`、`_Cutoff=0.5`、`_ALPHATEST_ON`、`RQ=2450`（`B08` 窗边季节植物实测镂空锐利无黑框）；`PlaneDropShadow` 保持 `URP/Unlit` Transparent（`q=3002`, `ZTest=LEqual`, `ZWrite=Off`）并将 `_BaseColor` 调为官方色值 `(0.04717, 0.0465, 0.0465, 0.28)`（`B05` 实测白靴无染灰且地毯脚影自然柔和）；
     - **`prop_paper11` 排查结论**：运行时网格与 UV 体检证实其为干净单子网格（`194 verts / 210 tris`、0 重叠/共面三角、无顶点色、无相邻重叠道具，`UV0 (0.755..0.965, 0.701..0.875)` 对应 `t_office_living_prop.png` 干净白纸堆区域，见 `C10_PropPaper11_UV_Patch.png`），网格本身无菱形伪影缺陷。
   - **4K 验收包与诚实残余记录**：
     - 新增 B 线专用验收脚本：[PrismLineBVerifyEditor.cs](file:///D:/283_World/unity_283/Assets/_PRISM/Character/Editor/PrismLineBVerifyEditor.cs)
     - 产出路径：`D:\283_World\_review_packs\lineb_p0p1_verify_4k\`（`4k/` 下 `B01~B08` 共 8 张、`crops/` 下 `C01~C10` 共 10 张 1:1 裁切与前后对比板、审计单 [lineb_p0p1_audit.txt](file:///D:/283_World/_review_packs/lineb_p0p1_verify_4k/lineb_p0p1_audit.txt)，日志 `unity_lineb_r3.log`，`UNITY_EXIT=0`）。
     - **诚实留档残余项**：① `B01` 果穗脖子、`B03` 日花腹部（其 `_ShadeTex` 为纯白 `white.png`）与 `B04` 冬优子女仆大腿在 4K 1:1 放大下仍有轻微阴影阶梯——实测证实这是 4096 实时自阴影图 + 卡通硬切 `smoothstep(_DiffuseBlur=0.085)` 及 512px 贴图本身分辨率限制所致，而非贴图压缩块；② `B05` `0791_vogr01` 已解决崩溃且流光环正常渲染，但胸口/裙面存在红蓝白 Z-fighting，原因为该服装自带 `Element0..3` 四套同位变体子网格（官方由 `SwitchModel` 运行时互斥切换，留待后续 M2 `SwitchModel` 支持一并收口）。
   - **P2 配饰与美瞳完整实装（已于 2026-11-29 12:56 实施并完成 6 张 4K + 7 张 1:1 裁切肉眼验收，零修改对话 A 文件）**：
     - **P2-1 `MaterialHolder` 材质替换机制（解锁 1,006 份左右美瞳 `m_acce_8xxxx` + 1,016 份脸部妆容 `m_acce_9xxxx`）**：
       - 在 `PrismCharacterAssemblerEditor.cs` 新增 `CollectHeadMaterialOverrides()` / `CollectHeadMaterialOverridesOnly()` / `ApplyHeadMaterialOverrides(head)`（在 `driver.RefreshParts()` 前执行），全量解析 `PRISM.AccessoryMetaComponent.materialHolderMeshRenderers` 按名替换 `m_head_XX` 对应渲染器（`M_eye_L`/`M_eye_R`/`M_face`/`M_eyelash`/`M_eyebrow`/`M_eyehole`/`M_eyelash_R`/`M_eyelash_L`），且全部 `MaterialHolder` 载体节点保持 `activeSelf=False`（`lineb_p2_audit.txt` 逐项验证）。
       - **右眼/跨角色美瞳 `_IrisUV` 保护（`CloneEyeMaterialWithIrisUV`）**：针对全库 984/998 份美瞳共用 `m_eye_l_*.mat`，替换到 `M_eye_R`（或跨角色换左眼）时自动克隆隔离资产 `*_eyeR_c{cid:00}.mat` 并继承原眼 `_IrisUV`，同时完整保留 `_IrisTex`、`_HighLightTex`、`_BaseTex`、`_EmissionMap`、`_EmissionColor`、`_GlowInDarkness`、`_UseSpriteAnimation` 与 `renderQueue`。
       - **妆容换脸同步 28 人官方肤色**：`MaterialFrom()` 的 `isFaceMat`/`isFaceLogical` 放开匹配全部 `m_face_*.mat`（排除 `m_faceop_*`）并按 `_c{cid:00}.mat` 隔离，自动套用该角色 `FaceSkinBrightCode`/`FaceSkinDarkCode`（`P2_01` 树里、`P2_02` 日花、`P2_06` 咲耶均实测头身零色差）。
     - **P2-2 `applyMaterialDataList` 材质覆盖 + 240 副有色镜片 Stencil 修复 + 牙饰防遮挡替换**：
       - 解析 `PRISM.MaterialHolderComponent.applyMaterialDataList`（`id`/`materials`/`applyOrder`），按 `(applyOrder, seq)` 升序覆盖 `m_head_XX` 对应渲染器，并对单眼眼罩的 `*_off_l`/`*_off_r` 材质做左右侧精准映射（只藏被遮眼侧睫毛/眼球，保留另一只眼完整）；`P2_06` 咲耶 `m_acce_10055_06uvbk_00_06` 实测 `eyelash_L` 切 `M_eyelash_off_L (zBias=-0.020)`、`eyesclera_L` 切 `M_eye_off_L_eyeL (zBias=0.001)`，左眼罩零穿模且右眼完整。
       - **`PRISM/NormalTextureMaskBlend` 镜片修复（B 线材质侧）**：240 副眼镜镜片 `.mat.json` 设 `_StencilRef=0` 且省略 `_StencilReadMask`（Shader 默认 `1` 导致反抠黑块），已在 `MaterialFrom()` 对缺失 `_StencilReadMask` 自动补齐 `= _StencilRef`；`P2_04` 真乃 `11033` 棕渐变正片叠底墨镜与 `P2_05` 透 `11036` 粉渐变半透镜片均实测透光自然、零黑块零深度异常。
       - **`TeethJewelry` (`m_acce_7xxxx`) 骨骼直绑与底牙防遮挡**：`Skeleton.AddMissingBonesFrom(head)` 使 `m_acce_7xxxx` 直绑 `m_head_XX/MOUTH`（并同步 `HeadShape` 缩放）；实测全 28 人中 12 人 `m_acce_71000` 位于原 `m_head_XX/teeth` 后方 `0.00~2.52mm`（同 `RQ=2012` 会被原白牙完全遮挡），已在装配器增加“检测到配饰含激活 `teeth` 网格时自动隐藏 `m_head_XX/teeth`”的互斥替换逻辑，并在 `P2_06` / `C06b` 1:1 微距实测 `m_acce_71000` 银色犬齿獠牙清晰显现、零 Z-fighting。
     - **P2-3 自由混搭接口**：新增 `PrismAccessoryType`（`1=Glasses`..`6=TeethJewelry`）、`PrismAccessoryMixOptions` 与 `AssembleWithAccessoryMix()`，支持继承 `CostumeSets` 默认配饰 + 按槽位覆盖/清空 + `extraAcceResIds`/`extraPrefabNames` 跨角色自由叠戴（含异色瞳与长文件名哈希防截断）。
     - **P2 4K 验收包与诚实残余记录**：
       - 产出路径：`D:\283_World\_review_packs\lineb_p2_accessory_verify_4k\`（`4k/` 下 `P2_01~P2_06` 共 6 张、`crops/` 下 `C01~C06b` 共 7 张 1:1 裁切、审计单 [lineb_p2_audit.txt](file:///D:/283_World/_review_packs/lineb_p2_accessory_verify_4k/lineb_p2_audit.txt)，最终日志 `unity_p2_r3.log`，`UNITY_EXIT=0`）。
       - **诚实留档注意点**：① `m_acce_71000` 牙饰网格在静息态缩成单点、仅在 `I`/`SI` 露齿表情展开，且其银色獠牙仅位于上犬齿两侧，因此在 `I=0.85` 微笑下露出的主要是上唇沿下方两枚银色獠牙尖（全排银钻牙套属路加专属 `m_acce_72429_26desr`）；② `P2_06` 咲耶右侧一缕垂发与白毛领静态交叠属既有静态 Pose 头发与衣领接触，非 P2 配饰问题；③ 仅 `2` 份序列帧动画美瞳（`_UseSpriteAnimation=1`）未在静态单帧里测时间推进，运行时由对话 A `PRISM_EyeBall` 驱动。
1. **官方布料物理与防穿模系统补齐（阶段 M1 已实现并通过 R4 4K 肉眼核查）**：
   - **全游只读普查基线**（扫描 `9,215` 份 `m_*.prefab.json`）：全游 `MeshCloth (clothType=0)` 为 **`0`**（100% 为骨骼物理，无顶点索引绑定限制）；服装采用 `MagicaCloth2 (BoneCloth=1 / BoneSpring=10)` + `PRISM.SwayString` + `SkirtConstraint (811套)` + `ConeConstrain (1,603套)` + 身体/头部 `MagicaCapsuleCollider`（`alignedOnCenter=0` 沿局部 `-axis` 延伸）。
   - **新增文件（零商业插件依赖）**：
     - [PrismClothAndColliderDriver.cs](file:///D:/283_World/unity_283/Assets/_PRISM/Character/Runtime/PrismClothAndColliderDriver.cs)：统一 PBD/Verlet 骨骼链求解器（兼容 `MagicaBoneCloth`/`MagicaBoneSpring`/`PRISM.SwayString`、官方 `SkirtConstraint` 抬腿预抬裙、环形横向结构约束、两端不等半径胶囊碰撞 + 中段防穿检测 + 外推防卡死、精确 `1 - gravityFalloff` 刘海零下坠、静态 `ResetToRestAndWarmup` 与实时 `LateUpdate`；非 PlayMode 下自动刷新 `SkinnedMeshRenderer` 蒙皮缓冲）。
     - [PrismClothPhysicsBakerEditor.cs](file:///D:/283_World/unity_283/Assets/_PRISM/Character/Editor/PrismClothPhysicsBakerEditor.cs)：在 `PrismCharacterAssemblerEditor.Assemble()` 中自动解析并烘焙官方 `.prefab.json` 全量物理/碰撞体/体型插值参数（严格遵循官方 `collideCategories`，不强塞 `Hip` 或 `HAIR_Front` 碰撞体）。
     - [PrismClothM1VerifyEditor.cs](file:///D:/283_World/unity_283/Assets/_PRISM/Character/Editor/PrismClothM1VerifyEditor.cs)：独立 M1 前后对比 4K MSAA4 验证包。
   - **M1 验证包产出**：`D:\283_World\_review_packs\m1_cloth_physics_4k\`（[00_M1_BEFORE_AFTER_SKIRTS.png](file:///D:/283_World/_review_packs/m1_cloth_physics_4k/00_M1_BEFORE_AFTER_SKIRTS.png)、[01_M1_MANO_BEFORE_AFTER.png](file:///D:/283_World/_review_packs/m1_cloth_physics_4k/01_M1_MANO_BEFORE_AFTER.png)、[02_M1_MULTI_CHARA_CLOTH.png](file:///D:/283_World/_review_packs/m1_cloth_physics_4k/02_M1_MULTI_CHARA_CLOTH.png)、[m1_cloth_audit.txt](file:///D:/283_World/_review_packs/m1_cloth_physics_4k/m1_cloth_audit.txt)）。
   - **28 人官方独立肤色表接入（已封板）**：[PrismCharacterAssemblerEditor.cs](file:///D:/283_World/unity_283/Assets/_PRISM/Character/Editor/PrismCharacterAssemblerEditor.cs) 装配时自动读取 `CharacterInfos.json` 的 `BodySkinBrightCode` / `BodySkinDarkCode` / `FaceSkinBrightCode` / `FaceSkinDarkCode` 并按 `_c{charaId:00}.mat` 隔离皮肤材质资产（根除羽那头身肤色割裂与偏暗暖棕影，同时自动还原爱依 `#663735/#4A0C0D` 小麦肤色等 28 人专属肤色；验收对比板：[03_SKIN_TONE_FIX_BEFORE_AFTER.png](file:///D:/283_World/_review_packs/m1_cloth_physics_4k/03_SKIN_TONE_FIX_BEFORE_AFTER.png)）。
   - **演出/拍照线标准预制体全量重装覆盖（2026-11-27 10:55 已完成并冷加载自检全绿）**：通过 `PrismClothM1VerifyEditor.BatchRebuildStandardPrefabs` 使用最新装配器重装并覆盖以下 4 份预制体（均自带完整 `PrismClothAndColliderDriver` 烘焙数据、25 枚零空引用胶囊体、`_c{cid:00}.mat` 独立肤色、`PlaneDropShadow` URP/Unlit `q=3002` 与已封板鞋履规则，冷加载自检 `failCount=0`，审计单：[standard_prefabs_rebuild_audit.txt](file:///D:/283_World/_review_packs/m1_cloth_physics_4k/standard_prefabs_rebuild_audit.txt)）：
     - 冬优子（`18 / 718001`）：`Assets/_PRISM/Generated/Characters/m_dress_0021_18pl01_00_m_hair_18_001_00000.prefab`（8 组布料含 `Skirt`+`SkirtConstraint`+27 条环形约束、33 链 123 节点，`shoes=True / RoomShoes=False`）
     - 浅仓透（`20 / 20032`）：`Assets/_PRISM/Generated/Characters/m_dress_0896_jrsyrd_00_m_hair_20_001_00000_2100400.prefab`（8 组布料含 7 组头发+`OPAI`、21 链 51 节点，`shoes=False / RoomShoes=True`）
     - 樱木真乃（`01 / 1010` Ref-01）：`Assets/_PRISM/Generated/Characters/m_dress_0617_bowgil_00_m_hair_01_001_00000_61700.prefab`（10 组布料含 `SwaySkirt`+`SwayRibbons`+7 组头发+`OPAI`、35 链 109 节点 25 条环形约束，含发饰 `61700`）
     - 樱木真乃（`01 / 1002` 标准 `00BOWG`）：`Assets/_PRISM/Generated/Characters/m_dress_0259_00bowg_00_m_hair_01_001_00000_25900.prefab`（10 组布料、35 链 109 节点 25 条环形约束，含发饰 `25900`）
   - **第 3 棒：全服装解锁合并 + 28 人装配扫尾 + R15 羽那裙衩核查（2026-11-28 00:17 已完成并 4K 复验通过）**：
     - **5 行高阶服装 CAB 合并 + `_skin_00_bloom` 防误染**：在 [PrismCharacterAssemblerEditor.cs](file:///D:/283_World/unity_283/Assets/_PRISM/Character/Editor/PrismCharacterAssemblerEditor.cs) 合入阶段 3 全部 5 项 CAB 映射，同时 `isBodySkinMat` 排除 `*_bloom`（避免 `m_0498_17lnct_skin_00_bloom` 发光环被误套肤色与丝袜透肉）。
     - **大崎甘奈（`cid=14`）`shadow_00` 装配崩坏根治 + 全员 28 人防呆扫测 `28/28 PASS`**：根因为仅 `m_head_14` 含一个官方停用（`m_IsActive=False`）的 `ATAMA_shadow` 节点，其材质槽指向内嵌 `4im5mmq/shadow_00.fbx`（非 `.mat` 文件）；已在 `BindModule()` 改为前置判停用 + 非 `.mat`/缺失槽安全回退保留 FBX 原材质（同步保护 `m_hair_23_011_00000/band`）。全员 `cid=01..28` + 甘奈 4 套额外服装（`14001/14002/14004/14010`）实跑 **`28/28 PASS, FAIL=0`**（审计单：[leg3_audit.txt](file:///D:/283_World/_review_packs/leg3_unlock_verify_4k/leg3_audit.txt)）。
     - **阶段 3 口径（`1.5×SSAA + 4×MSAA + Lanczos`）4 张 4K 复验包**：`D:\283_World\_review_packs\leg3_unlock_verify_4k\`（[00_LEG3_UNLOCK_VERIFY_4K_BOARD.png](file:///D:/283_World/_review_packs/leg3_unlock_verify_4k/00_LEG3_UNLOCK_VERIFY_4K_BOARD.png)、`4k/` 下 `L01_Yuika_2128_cscn01_Iridescent.png`、`L02_Asahi_0498_17lnct_Bloom.png`、`L03_Meguru_2077_tourms_Bloom.png`、`L04_Amana_0141_14anjr_HeadFix.png`），均肉眼核查通过。
     - **R15 羽那（`27SYOU`）左腿裙衩与薄布脏斑根治（对话 B + 对话 A 联合收口，待用户肉眼终验）**：
       - **定因（`hana_slit_diag/01..05.png`）**：并非露肉穿模，而是超薄双层白内衬（`thinOpposingLayerPairs<4mm = 231`）在开启 Phong Tessellation 时 `LB_Outline02` 背面描边向前顶穿。
       - **对话 B 侧**：[PrismModelPostprocessor.cs](file:///D:/283_World/unity_283/Assets/_PRISM/Character/Editor/PrismModelPostprocessor.cs#L62-L106) 已升级为同向半球焊接法线修复 `624` 对对向顶点（注：`GetVersion()` 暂保 `2`）。
       - **对话 A 侧（2026-11-28 已实施）**：在 [PrismCharacterCommon.hlsl](file:///D:/283_World/unity_283/Assets/_PRISM/Shaders/PrismCharacterCommon.hlsl) 新增 ① **GPU 切线同向半球兜底**（`PrismVert`/`PrismTessVert` 对 `dot(normalize(tangentOS), normalOS) <= 0.25` 的旧缓存反转切线自动回退面法线，全库旧 FBX 无需重导即生效）；② **服装背面描边按背向角平滑 Z 后推**（仅对服装布料 `isCloth = 1 - saturate(_PrismIsSkin + _PrismIsFace)` 施加 `0.010 + 0.072 * pow(saturate(-viewN.z), 0.75)` 后推，剪影与褶皱折边仅退 `1.2mm` 保线锐利、正面背后薄内衬退 `~8~10mm` 彻底埋没背面描边）。
       - **4K 复验原图产出**：`D:\283_World\_review_packs\stage3_hana_stain_fix_4k\4k\`（`H01` 羽那裙衩特写、`H02` `R15` 夜关灯复原、`H03` 羽那白天全身、`H04` 甘奈薄飘带、`H05` 真乃多层荷叶边轮廓保真检查；均已 `read_file` 自检无脏斑且无丢描边，待用户验收）。
2. **选择性高模网格优化（方案 B：Crease-Aware 1 级 Loop Subdivision A/B 对比，待审批启动）**：
   - 因全游无 `MeshCloth`，`bodyskin` 与带锐边保护的 `dress` 均技术可行；但**注意对话 A 已封板 Stage 1 DX11 Phong Tessellation（`bodyskin=3.5`, `dress=3.0`）**，如启用方案 B 必须与对话 A 互斥（避免 ×36~64 倍双重细分）。
3. **场景道具与模型微瑕清理（待启动）**：
   - 核查并修复 `prop_paper11`（已确认原贴图 `t_office_living_prop.png` 无菱形，需排查网格/重叠子面/顶点色）。
   - 核查 M2 剩余关节约束（`TwoBoneConstrain` 手肘 / `AimConstraint`）及特殊角色（路加透纱链条、羽那、泳装、`SwitchModel`）装配完整性。

---

## 3. 关键资产与参考路径速查
- **最新 4K 验证包**：`D:\283_World\_review_packs\batch2_shader_4k\`（[00_BATCH2_4K_CAMERA_MATCH.png](file:///D:/283_World/_review_packs/batch2_shader_4k/00_BATCH2_4K_CAMERA_MATCH.png)、[01_BATCH2_4K_HEAD_SHADERS.png](file:///D:/283_World/_review_packs/batch2_shader_4k/01_BATCH2_4K_HEAD_SHADERS.png)、[02_BATCH2_4K_FULLBODY_SHADERS.png](file:///D:/283_World/_review_packs/batch2_shader_4k/02_BATCH2_4K_FULLBODY_SHADERS.png)、`raw/` 10 张 4K PNG）
- **上一轮 Batch 1/2 验收报告 Artifact（本轮历史留档）**：
  - [batch1_fix_verify_review.md](file:///C:/Users/10455/.gemini/antigravity/brain/c6852126-c1a0-4e29-8416-7d892e06524a/batch1_fix_verify_review.md)
  - [batch2_shader_4k_review.md](file:///C:/Users/10455/.gemini/antigravity/brain/c6852126-c1a0-4e29-8416-7d892e06524a/batch2_shader_4k_review.md)
- **官方 SCSP 3D 架构逆向完整报告**（ADV v1/v2 + DanceLesson/Live 管线）：[scsp_architecture_analysis.md](file:///C:/Users/10455/.gemini/antigravity/brain/11a8c4f5-4589-4377-b881-29c4c63feb3a/scsp_architecture_analysis.md)
- **PRISM 3D 剧情驱动设计规范与已验证 Step 2/3 代码**：
  - 规范：[PRISM_DRAMA_DRIVER_SPEC.md](file:///D:/283_World/docs/PRISM_DRAMA_DRIVER_SPEC.md)
  - 编译器（9/9 门禁 PASS）：`D:\283_World\tools\prism_drama_compiler\compile_drama.py`
  - 运行时核 & Step 3 跑测（G12/G14 PASS）：`Assets/_PRISM/Character/Runtime/PrismDramaCharacterRig.cs`、`Assets/_PRISM/Character/Editor/PrismDramaStep3RunnerEditor.cs`
  - FFmpeg NVENC 编码器：`D:\MOZA Pit House\bin\ffmpeg.exe`（`h264_nvenc`）
- **官方本地资产根**：`D:\prism_game\`（`01_3D_Models/`、`04_Assets_By_Path/`、`05_Decoded_Extras/06_masterdata_tables/`）与 `D:\SCSPDownloader\SCSPDownloader\.scsp-cache`

---

## 4. 新统筹主对话（Coordinator）交接状态快照（截至 2026-11-27 02:01）

### 4.1 三对话协同架构
- **统筹主对话（新主控）**：
  - 负责全局进度统筹、审核对话 A 与对话 B 的阶段性方案与 4K 验收图、协调文件接口契约与 Unity 单实例锁排程、维护本主交接单；
  - 待渲染（对话 A）与布料/网格（对话 B）封板后，主导下一条大主线：**基于 `scsp_architecture_analysis.md` 实施官方 3D 演出（ADV v1/v2 `DramaScene` / 38 层表情 / `PRISM.EyeController`）与舞蹈/Live（`RootAnimationAsset` + `LipSyncTable` + `exp.json`）P0–P5 重构**。
- **子对话 A（渲染与着色参数精调）**：独占 `Shaders/`、`PrismCharacterGlobalManager.cs`、`PrismBatch2VerifyEditor.cs`；待做 **方案 A 分部位 Phong Tessellation（保脸保发、仅润身体与裙弧）+ 四时态闭环（补夜景开灯/暗灯）+ 外审微调**。
- **子对话 B（建模网格优化与布料物理）**：独占 `PrismModelPostprocessor.cs`、装配/布料逻辑、新布料碰撞驱动与场景道具修复；待做 **官方 `MagicaCloth2` 参数/大腿碰撞体还原（零写实跑偏、修结华抬腿与坐姿穿裙）+ 按需 `bodyskin` 边界锁定细分 + `prop_paper11` 修复**。

### 4.2 交接时刻环境卫生确认（截至 2026-11-29 14:28）
- 后台任务 / Swarm Worker：**0 个运行中**。
- `D:\283_World\unity_283\Temp\UnityLockfile`：**不存在（干净）**，`Unity.exe` 进程数 = `0`。
- **角色静态外观与渲染大线已全部收口**（含 `ENABLE_EMISSIVE_COLOR` 全局门控、全 6 类配饰与发型 `MaterialHolder`/`applyMaterialDataList` 材质替换、254+ 套 `SwitchModel` 消闪面、阶段 1~6 4K 渲染基线）；后续可按需进入 **M2 动作/演出主线（`EyeController`/38 层表情/舞蹈）** 或 **独立离线 FBX 网格细分专项（路加泡泡袖/羽那大角度弯肘）**。

