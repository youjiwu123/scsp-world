# PRISM 角色渲染与整人换装线正式工程契约（Unity 6 URP 落地总纲）

> **文档状态**：Gate C1 执行契约（零废话工程定稿）｜**最后核验**：2026-11-25  
> **证据溯源**：会话 `eeb1854c`（17 张实机像素诊断与嘴巴/法线/导出器体检）、会话 `158b4895`（[PRISM_4_Core_Shaders_Full_Analysis.md](file:///D:/prism_game/05_Decoded_Extras/07_shader_analysis/PRISM_4_Core_Shaders_Full_Analysis.md) 277 份 DXBC 100% SHA-256 匹配反汇编）、已验证公式参考 [prism_step1_4_fixed.js](file:///d:/DeepSeek-Workspaces/default-workspace/projects/shinycolors/output/seiseki_283_world/app/js/prism_step1_4_fixed.js)，以及 `D:\prism_game` 实盘抽检。

---

## 1. 引擎基线勘误与渲染总纲

### 1.1 引擎版本实盘勘误（强制对齐）
- **权威实测结论**：读取离线客户端 [globalgamemanagers](file:///D:/xue/SONGforPRISM/.selfmade-client/imasscprism_Data/globalgamemanagers) 二进制头，确认《SONG for PRISM》（v2.19.1）真实运行引擎为 **Unity `6000.1.16f1`（Unity 6 URP 17）+ `Gamma` 色彩空间**。
- **正式勘误**：作废旧会话文档中误写的 `Unity 2022.3`。新建工程必须锁定 **Unity `6000.1.16f1`（或同分支 `6000.1.x`）URP 模板**，避免 RenderGraph API、Mesh 顶点流与 AssetPostprocessor 行为差异。

### 1.2 Unity 6 URP 管线与相机硬性配置
对齐原版 `Prism Universal Render Pipeline Asset`（PathID `10183`）与 RGP 抓帧（Frame `8998`）实测状态：

| 配置维度 | 工程锁定值 | 实盘依据与工程目的 |
| :--- | :--- | :--- |
| **Color Space** | **`Gamma`**（严禁 `Linear`） | 角色贴图、6 面 Cubemap、Toon Ramp、颜色常量均在 Gamma 空间直接运算 |
| **URP RenderGraph** | 开启 **`Compatibility Mode`** 或标准 `ScriptableRendererFeature` | 无缝挂载角色专属自阴影 RT 与透刘海眉毛 `GreaterDepth` Pass |
| **HDR & 主缓冲格式** | **`HDR = Off`**（`R8G8B8A8_UNORM` + `D32_FLOAT_S8X24_UINT`） | RGP 实锤 8-bit LDR 管线；强制保留 `S8` 模板位供脸部/刘海影/口腔分层 |
| **抗锯齿 & 超分** | **`MSAA = Off`**，Camera 开 **`SMAA High`**（或 `FinalPass` FXAA），`RenderScale = 0.9` + `FSR` | 将 `1.6 px` 物理细描边自然柔化至官方实测中位 `2.0 px`，杜绝断齿 |
| **Tonemapping / Bloom** | **`Tonemapping = None`**，日常室内 **`Bloom = Off`**（强度 `0`） | 保持瓷白肤色 `[254, 236, 222]` 不被色调映射压灰或泛白 |
| **主光实时阴影** | **`Shadow Distance = 0`**（主光 `Shadows = None`） | 官方室内无主光场景阴影；角色立体感由专属自阴影 RT + `FakeShadow` + `PlaneDropShadow` 提供 |
| **景深 & 调色** | 按需开启 **Bokeh DOF**（`1.5m / f5.6 / 50mm / 5 blades`），日常无 LUT | 互动特写对齐官方虚化参数；常规态 `ColorLookup` 权重为 `0` |

### 1.3 着色器路线裁决：废弃 `lilToon`，直写 4 套原生 PRISM HLSL
- **严禁使用 `lilToon` 近似拼凑**：全库 `17,497` 份真实材质（`.mat.json`）的参数名、通道打包与 Stencil 掩码均严格绑定官方 Shader。
- 直接基于 DXBC 反汇编编写 **4 套原生 URP HLSL Shader**（`PRISM/CharacterOutline`、`PRISM/Hair`、`PRISM/EyeBall`、`PRISM/FakeShadow`）及脚底 `PlaneDropShadow`，由 Editor 脚本读取 `.mat.json` 全自动生成材质球，实现**零人工猜参**。

---

## 2. 4 大核心原生 Shader 公式与通道契约

### 2.0 四大 Shader 共享全局基础设施（按材质 `_CharacterIndex` `0..27` 索引）
1. **`PersonalLight` 专属补光（必须在漫反射 + 高光 + 天使环 + 边缘光全部相加之后执行后乘！）**：
   ```hlsl
   float3 personalLight = _SaturateLightColorAmbientSky.rgb + (_PersonalLightBuffer[_CharacterIndex].rgb - 0.5) * 2.0;
   col = lerp(col, col * personalLight, saturate(_LightInfluence));
   ```
2. **Bayer 4×4 抖动淡出**：采样 `_DitherStrengthBuffer[_CharacterIndex]`，当 `Bayer4x4[(px.y & 3) * 4 + (px.x & 3)] - dither < 0` 时直接 `discard`（禁止用半透明混合做角色渐隐）。
3. **暗场自发光与全局去饱和**：`_GlowInDarkness > 0` 时按 `dark = smoothstep(0, 1, 1.0 - dot(personalLight, float3(0.2126729, 0.7151522, 0.072175)))` 将 `_EmissionMap.rgb * _EmissionColor.rgb` 以 `_EmissionMap.a * dark` 执行 `lerp`；常态执行 `col += _EmissionMap.r * _EmissionColor.rgb`；末尾输出 `lerp(col, dot(col, float3(0.299, 0.587, 0.114)), _GlobalMonochrome)`。

### 2.1 `PRISM/CharacterOutline`（全库 `8,265` 份材质：脸 / 皮肤 / 服装 / 配饰 / 嘴线 / 齿舌）
- **二阶 Toon 漫反射公式（`UniversalForward` Pass）**：
  ```hlsl
  float shade = (_ShadeOn != 0) ? (dot(N, L) * 0.5 + 0.5) * _ShadeTex.r : _ShadeTex.r * 0.5; // 严禁漏掉 _ShadeOn==0 时的 *0.5
  float lo = _DiffuseBorder - 0.5 * _DiffuseBlur, hi = _DiffuseBorder + 0.5 * _DiffuseBlur;
  float ramp = saturate((shade * selfShadow - lo) / max(hi - lo, 0.01));
  float3 tone = lerp(_DarkColor.rgb, _BrightColor.rgb, ramp) * _ShadeEffect + (1.0 - 0.5 * _ShadeEffect);
  float3 color = (_MainTex.rgb * _Color.rgb) * tone;
  ```
  - 脸部 `m_face.mat` 固定 `_ShadeOn = 0, _ShadeEffect = 1.0`，完全由 [18_face_sd.png](file:///D:/prism_game/01_3D_Models/01_heads/m_head_18/18_face_sd.png)（正脸 `1.0` 瓷白、下颌底与耳窝 `0.0` 吃暖桃影）与 `selfShadow` 驱动，保证正脸 360° 永不劈阴阳脸。
- **服装丝绸软化 GGX 高光 + 球谐/IBL（`_SPECULAR_ON` 变体，如 [m_2163_18akzn_dress_00_01.mat.json](file:///D:/prism_game/04_Assets_By_Path/uh5onqy/m_2163_18akzn_dress_00_01.mat.json)）**：
  - `_SpecularMap`（`*_spmap_*.png`）通道契约：**`R` = 高光与环境反射遮罩，`G` = 粗糙度乘数，`B` = 金属度乘数**。
  - **直接高光**：标准 Trowbridge-Reitz GGX `D` × 仅依赖 `L·H` 的近似可见性 `Vis` × Schlick `F`（`F0 = lerp(0.04, albedo, _Metallic)`），**最终必须开方取 `sqrt(max(Vis * D * F, 0.0))`**（γ = 0.5 柔化高光边缘），再乘 `_SpecularColor.rgb * _SpecularMap.r * selfShadow * saturate(dot(N, L))`。
  - **间接光抬底（仅在 `_SPECULAR_ON` 内生效，救活深色礼服暗部的核心！）**：计算 `irr = LinearToSRGB(SampleSH(N))` 叠加 `SAMPLE_TEXTURECUBE_LOD(unity_SpecCube0, ..., R, mip)` × Fresnel，整体乘 `_SpecularMap.r` 并入 `color`。
- **双通道 `TANGENT0` 平滑法线描边 Pass（`LightMode = LB_Outline02`，`Cull Front`）**：
  - 从 `TANGENT0.xyz` 读取预烘焙平滑法线（**严禁覆写主着色的 `NORMAL`**），变换至观察空间 `viewN` 后投影 `projXY = mul((float2x2)UNITY_MATRIX_P, viewN.xy)`。
  - **近远景双通道自适应等宽公式**（`_OutlineTex.r` = 近景权重，`_OutlineTex.g` = 远景权重；官方 [face_lmask.png](file:///D:/prism_game/01_3D_Models/01_heads/m_head_18/face_lmask.png) 外缘灰度仅 `~0.50`、鼻梁与内发丝为 `0`，**严禁人为放大 `om` 或加保底线宽**）：
    ```hlsl
    float t = smoothstep(0.72, 0.85, _ScaleZBuffer[_CharacterIndex]);
    float baseW = _OutlineWidth * om.r * _OutlineAdjust; // 像素宽 ≈ _OutlineWidth * ScreenWidth * om.r
    float distScale = 1.0 + ((om.r - om.g) / max(om.r, 0.1)) * (t - 1.0);
    clipPos.xy += projXY * baseW * distScale; // 精确裁剪空间直加，严禁乘 2 * clipPos.w！
    clipPos.z  -= (_ZBias + min(viewN.z * 0.01, 0.0)) * _CameraClipBias / max(abs(clipPos.w), 1e-5);
    ```
  - **内线剔除与防穿嘴模板**：开启内线裁剪且 `om.r < 0.06` 时 `discard`；`m_face` 描边配置 `_OutlineStencilComp = 6 (NotEqual), _OutlineStencilRef = 32, _OutlineStencilReadMask = 32`，防止张嘴时脸部描边横穿口腔。
- **自阴影与 `DepthOffsetRim` 接口**：预留 `_PrismCharSelfShadowMapRT`（法线+光向双偏移，支持 1/4/9/16-tap PCF × `1.375` 与 `smoothstep(0.1, 0.2, NdotL)`）与 `ENABLE_DEPTH_OFFSET_RIM_LIGHT`（沿 `screenUV + viewN.xy * _RimWidth * 0.001` 采样 `_CameraDepthTexture` 深度差，并支持乘算 `_ADDITIONAL_LIGHTS` 聚光灯勾边，结果 clamp `[0, 8]`）。

### 2.2 `PRISM/Hair`（全库 `694` 份材质：虚拟头球 Cubemap 天使环 + 原始法线丝绒高光）
- **每帧 `Head` 骨骼驱动的虚拟头球解析求交公式**（C# `AngelRingUpdater.LateUpdate` 每帧将 `Head` 骨骼世界球心 `headCenterWorld`、逆旋转矩阵 `invHeadRot3x3` 与虚拟头球半径 `radius = 0.12` 写入 80B `_AngelRingBuffer`）：
  ```hlsl
  float3 d = worldPos - headCenterWorld;
  float proj = dot(V, normalize(d)) * length(d);
  float3 perp = d - proj * V;
  float tHit = sqrt(max(radius * radius - dot(perp, perp), 0.0));
  float3 sphereDir = normalize(perp + tHit * V);
  float3 localDir = mul(invHeadRot3x3, sphereDir); // 列点积转入 Head 骨骼局部空间
  float noiseMod = SAMPLE_TEXTURE2D(_NoiseTex, sampler_NoiseTex, uv2).r * _AngelRingNoiseScale + _AngelRingNoiseOffset; // 0.2, 0.9
  localDir.xz *= noiseMod;
  float3 ring = SAMPLE_TEXTURECUBE(_AngelRingTex, sampler_AngelRingTex, localDir).rgb;
  color += ring * _AngelRingColor.rgb * SAMPLE_TEXTURE2D(_MaskTex, sampler_MaskTex, uv2).a * selfShadow;
  ```
- **三条死规矩**：
  1. **`UV2` 强制绑定**：`_NoiseTex`（如 `18_hair_00_rnoise.png`）与 `_MaskTex`（[hair_ringmask.png](file:///D:/prism_game/04_Assets_By_Path/cvhxcxi/hair_ringmask.png)）**必须使用第二套 UV（Unity `TEXCOORD1` / `uv2`）采样**！头发 `uv0` 全部位于 `v < 0.5`，误用 `uv0` 会丢失竖向梳齿锯齿并被遮罩截断。
  2. **真 6 面 Cubemap**：`_AngelRingTex` 必须组装完整 6 面 `128²` Cubemap `hair_ring_b`（`sRGB = Off`），严禁只贴几乎全黑的 `face0`。
  3. **保留未磨平主法线 + 刘海防穿脸平面偏移**：FBX 必须保留每缕发片锋利的原始主法线 `NORMAL`（配合 L2 球谐恢复整头丝绒反光，平滑法线只放 `TANGENT0`）；描边 VS 读取 `(_ReferencePoint, _PlanePoint, _PlaneNormal, _CameraDir)` 将前刘海沿头面参考平面叠加 `planeBias`（上限 `_BiasMax = 0.02~0.03`，`*_nozbias.mat` 为 `0`）防止黑线刺穿眼脸。

### 2.3 `PRISM/EyeBall`（全库 `610` 份材质）与眉毛/睫毛透刘海 `GreaterDepth` Pass
- **`PRISM/EyeBall`（如 [m_eye_l.mat.json](file:///D:/prism_game/04_Assets_By_Path/ohbuayq/m_eye_l.mat.json)，`Queue = 2011`，`_StencilRef = 16`，无描边无投影）**：
  - VS：透视校正深度偏移 `clipPos.z -= (_ZBias * _CameraClipBias) / clipPos.w`（`_ZBias = 0.003~0.02`），左右镜像 `uv.x = lerp(uv.x, 1.0 - uv.x, _Flip)`。
  - PS：虹膜采样 `irisUV = (uv + _IrisUV.xy) * _IrisTex_ST.xy + _IrisTex_ST.zw`（支持 `_Columns/_Rows/_Speed` 序列帧）；瞳孔高光微颤 `shake = sin(frac(sin(dot(_Time.ww, float2(12.9898, 78.233))) * 43758.55))`，以 `uv + _IrisUV.zw + shake * _HighlightShakingBuffer[_CharacterIndex]` 采 `_HighLightTex`；眼部独立提亮 `baseLight = lerp(personalLight, 1.0, 0.08)`、`hlLight = lerp(personalLight, 1.0, 0.40)`，执行 `_BaseTex * _Color` → `iris` → `hl` 三层 `lerp` 合成。
- **眉毛/睫毛透刘海 Pass**：[m_eyebrow.mat.json](file:///D:/prism_game/04_Assets_By_Path/ohbuayq/m_eyebrow.mat.json)（`_ZBias = 0.02, _StencilRef = 1`）与 `m_eyelash.mat`（`_ZBias = 0.025`）在 `Queue = 2000` 正常绘制后，由 URP `RenderObjects` Feature 在 `Hair`（`Queue = 2001`）之后追加一条 **`ZTest Greater`、`ZWrite Off`、`Blend SrcAlpha OneMinusSrcAlpha`（透明度乘 `0.35~0.45`）** 的透刘海 Pass，确保前刘海遮挡处透出柔和眉眼且脑后不穿帮。

### 2.4 `PRISM/FakeShadow`（额头刘海影）与脚底 `PlaneDropShadow`
- **模板接力契约**：① [m_face.mat.json](file:///D:/prism_game/04_Assets_By_Path/ohbuayq/m_face.mat.json)（`Queue = 2000`）写入 **`_StencilRef = 1`**（`Comp = Always (8), Pass = Replace (2)`）；② [m_hair_00.mat.json](file:///D:/prism_game/04_Assets_By_Path/ohbuayq/m_hair_00.mat.json)（`Queue = 2001`）写入 **`_StencilRef = 0`**（`Pass = Replace`）；③ 独立网格绑定 [18_hairshadow.mat.json](file:///D:/prism_game/04_Assets_By_Path/ohbuayq/18_hairshadow.mat.json)（无贴图），VS 沿 `-normalize(_MainLightPosition.xyz) * _FakeShadowOffset`（实测 **`0.006`**）偏移 `clipPos.xy`，PS 输出暖桃色 `_Color`（冬优子实盘 `[0.937, 0.792, 0.796, 1.0]`，全库均值 `[0.918, 0.792, 0.765, 1.0]`），状态锁死 **`StencilRef = 1, Comp = Equal (3), Pass = Zero (1), ReadMask = 1, WriteMask = 1`**（`Pass = Zero` 杜绝多层阴影发片叠加二次变黑！）+ **`Blend Zero SrcColor`** + `Cull Back, ZWrite Off`。
- **脚底 `PlaneDropShadow`**：[planedropshadow.mat.json](file:///D:/prism_game/04_Assets_By_Path/j52sxoy/planedropshadow.mat.json)（`Queue = 2010`），采样 [tx_lv_000_planedropshadow01.png](file:///D:/prism_game/04_Assets_By_Path/ml4ak5a/tx_lv_000_planedropshadow01.png)（共享副本 [planedropshadow.png](file:///d:/DeepSeek-Workspaces/default-workspace/projects/shinycolors/output/seiseki_283_world/assets/chara/shared/planedropshadow.png)），`Blend SrcAlpha OneMinusSrcAlpha, ZWrite Off, _ZBias = 0.02`，暗灰黑底色配室内实测 **`alpha ≈ 0.287`**（静态资产初值 `0.2549`）。

---

## 3. 表情、口型与嘴巴 5 项必修工程 Bug 清单

### 3.1 `eeb1854c` 实锤的嘴巴发怪 5 大根因与 Unity 必修做法
| # | 旧管线实锤根因 | 底层资产证据 | Unity 6 侧唯一正确做法 |
| :-: | :--- | :--- | :--- |
| **1** | **微笑预设误写 `mouth_open: 0.12`，嘴唇扒裂且嘴线悬空横切** | 实查 [face.asset.json](file:///D:/prism_game/04_Assets_By_Path/rd5kv6i/face.asset.json) 与 `mouthline.asset.json`：`mouth_open` 仅移动 `face/mouth_inner/mouth_hole`（`18.8mm`），**`mouthline` 与 `teeth/tongue` 完全无此通道（`0mm`）**！而 `A/I/U/E/O` 同步驱动全部口腔层 | 所有闭嘴表情（`smile` 等）强制 **`mouth_open = 0`**；一切常规张嘴与口型统一走 **`A/I/U/E/O`** 通道 |
| **2** | **`M_mouth_inner` 被硬编码乘 `[0.90, 0.66, 0.66]` 变脏暗砖红** | 官图张嘴特写口腔实测为清透柔粉 RGB **`[246, 187, 181]`**（原贴图舌区 `[214, 134, 127]`），乘暗后掉成 `[170, 60, 59]` | 严格按 [m_mouth_inner.mat.json](file:///D:/prism_game/04_Assets_By_Path/ohbuayq/m_mouth_inner.mat.json) 保持 `_Color = [1, 1, 1, 1]`，禁止任何暗化乘子 |
| **3** | **张嘴时口腔/齿舌与 `M_face` 深度缓冲冲突穿模、同层互盖** | `M_face`（`Queue=2000`）已写闭唇深度，`holeMouth` 未清深度导致内腔被裁成碎条 | 严格复刻官方队列与 Stencil `32`：① 张嘴权重 `> 0.05` 时激活 [holemouth.mat.json](file:///D:/prism_game/04_Assets_By_Path/j52sxoy/holemouth.mat.json)（`Queue=2010, ColorMask 0, ZWrite Off, StencilRef=32, Pass=Replace`）；② `M_mouth_inner`（`Queue=2011`, **`ZTest Always (8)`**, `Stencil==32`）先画内壁；③ `M_teeth_tongue`（`Queue=2012, Stencil==32`）后画齿舌 |
| **4** | **`M_mouthline` 误设 `DoubleSide` + 强 `polygonOffset` 变粗硬** | 双面渲染把上下唇内折背面顶出唇缝 | 按 [m_mouthline.mat.json](file:///D:/prism_game/04_Assets_By_Path/ohbuayq/m_mouthline.mat.json) 锁死 `_Cull = 2 (Back)` 单面渲染、`Queue = 2012`、`_OutlineWidth = 0` |
| **5** | **限定卡浓红唇妆直接覆盖常服淡唇贴图** | 常服 [18_face_00_col.png](file:///D:/prism_game/04_Assets_By_Path/riji2sy/18_face_00_col.png) 为裸粉 `[255, 203, 189]`，而 [18_face_2162_col.png](file:///D:/prism_game/04_Assets_By_Path/riji2sy/18_face_2162_col.png) 为浓红口红 `[222, 121, 107]` | 头部永远默认绑定 `XX_face_00_col.png`；限定妆通过 `MaterialPropertyBlock` 按套装配置动态切换 `_MainTex`，绝不覆写基础贴图 |

### 3.2 原生 BlendShape 通道保护与 `uLipSync` / `faceact` 对接规则
- **修复旧导出器阉割问题**：旧版 `CharaExport.cs` 仅截取 17 个合并通道（`A, I, U, E, O, mouth_open, mouth_serious, mouth_shy, mouth_surp, mouth_anger, eye_close, eye_smile, brow_serious, brow_sad, brow_unique, brow_up, brow_down`），强行把 `eye_L_close / eye_R_close` 合并成单通道导致**无法眨单眼（Wink）**。Unity 直接导入 [M_Head_18_fbx.fbx](file:///D:/prism_game/01_3D_Models/01_heads/m_head_18/M_Head_18_fbx.fbx)，完整保留 `face_GP.*`（18 通道：含独立左右眼闭合/微笑、`A/I/U/E/O`、`SA/SI/SE`、`joe_draw`、`mouth_*`）、`eyebrow_L/R_GP.*`、`eyelash_L/R_GP.*`、`mouthline_GP.*`（12 通道）、`tongue_GP.*`（11 通道）与 `teeth_GP.*`（`I, SI`）。
- **`uLipSync` 映射规范**：音素 `A / I / U / E / O` 同步驱动 `face`、`mouth_inner`、`mouth_hole`、`mouthline`、`tongue`、`teeth`（`I` 同步驱动 `teeth_GP.I`）同名通道，峰值权重限制在 `0.85`、平滑时间 `0.04s`，静音归零，**严禁映射至 `mouth_open`**。表情层读取 [faceact_18_faceactset.json](file:///D:/prism_game/04_Assets_By_Path/faceact_18_faceactset.json) 驱动眉眼，语音播放期间自动对表情预设中的口型通道做互斥衰减。

---

## 4. 室内外光照对接与像素级量化验收红线

### 4.1 室内外光照对接规范（联动 [HANDOVER_LIGHTING_283.md](file:///d:/DeepSeek-Workspaces/default-workspace/projects/shinycolors/output/seiseki_283_world/docs/HANDOVER_LIGHTING_283.md)）
1. **84° 固定室内近正顶光（严禁随镜头旋转！）**：唯一主方向光光线来源方向锁死 **`L = (0.0, +0.99452, +0.10453)`**（即 Transform `forward = (0.0, -0.99452, -0.10453)`，`Intensity = 1.0`）。配合服装固有遮罩（如 [dress_2163_18akzn_bs_b.png](file:///D:/prism_game/01_3D_Models/03_dresses/m_dress_2163_18akzn_00/dress_2163_18akzn_bs_b.png)），阴影仅干净落在下巴底、胸下、袖底与裙底，360° 环拍零阴阳脸。
2. **室内默认零边缘光**：日常室内强制 **`_RimColor = [0, 0, 0, 0]`**，消除塑料白边；仅室外逆光或 Live 舞台开启 `DepthOffsetRim`。
3. **三时段光色与环境三色**：
   - **昼（Day）与夜开灯（Night Lights-On）**：主光与 `_SaturateLightColorAmbientSky` 均为纯白 **`[1.0, 1.0, 1.0]`**（官方昼夜开灯同机位像素比 `0.997~1.004`，**严禁在室内开灯时混入室外夜街深蓝探针！**）；
   - **黄昏（Evening）**：主光切换暖白 **`[1.0, 0.922, 0.882]`**（室内关灯态再由房间局部探针接管 `_PersonalLightBuffer`）；
   - **Flat/Trilight 环境基准**：`sky = [0, 0, 0]`，`equator = [0.114, 0.125, 0.133]`，`ground = [0.047, 0.043, 0.035]`。
4. **防过曝与暗部抬底铁律**：**严禁全员将 `_BrightColor` 从 `0.502` 拉高到 `0.56`！** `face / skin` 必须保持 `_BrightColor = [0.502, 0.502, 0.502]`、`_DarkColor = [0.408, 0.278, 0.271]`（产出暖桃杏肤影），否则脸颊直接顶穿 `255` 冲毁腮红；深色服装与黑发靠 **开启 `_SPECULAR_ON` 的 `LinearToSRGB(SH)` 球谐间接光 + 柔和 `ramp`（`_DiffuseBorder = 0.44, _DiffuseBlur = 0.26`）+ `_LightInfluence = 0.70~1.0`** 托起暗部。

| 部位材质（`18AKZN` 标杆） | `_ShadeOn` | `_ShadeEffect` | `_DarkColor`（运行时实测） | `_OutlineColor` | `_OutlineWidth` | 高光 / 特殊状态 |
| :--- | :-: | :-: | :--- | :--- | :-: | :--- |
| `M_face`（`ohbuayq/m_face`） | `0` | `1.0` | `(0.408, 0.278, 0.271)` | `(0.435, 0.345, 0.302)` | `0.0017` | `_SPECULAR=0`, `StencilRef=1` |
| `M_2163_18AKZN_skin_00` | `1` | `1.0` | `(0.408, 0.275, 0.263)` | `(0.435, 0.345, 0.302)` | `0.0006` | `_SPECULAR=0`, 暖桃杏二分影 |
| `M_2163_18AKZN_dress_00_01` | `1` | `0.3` | `(0.189, 0.040, 0.050)` | `(0.149, 0.004, 0.007)` | `0.0006` | **`_SPECULAR=1, _Metallic=0.4`** |
| `M_hair_00` / `M_hair_2162` | `0` | `0.2` | `(0.408, 0.275, 0.263)` | `(0.176, 0.169, 0.235)` | `0.0018` | `_SPECULAR=0`, `AngelRing` 开启 |
| `M_acce_*`（配饰通用基准） | `1` | `0.2` | `(0.408, 0.275, 0.263)` | `(0.123, 0.102, 0.092)` | `0.0006` | 按 `.mat.json` 决定金属高光 |

### 4.2 像素级量化验收红线（以 `18AKZN` 同机位对比官图为标尺）
| 验收部位 / 统计项 | 官方实机基准值 | 工程放行红线 | 典型失败特征（触线即打回） |
| :--- | :---: | :---: | :--- |
| **脸颊（`Face`）RGB 中位数** | **`[254, 236, 222]`** | 各通道偏差 **`≤ ±3`**，且 `R < 255` | 误提 `_BrightColor=0.56` 导致 `R=255` 死白、腮红消失 |
| **酒红礼服（`Dress_2163`）RGB 中位数** | **`[130, 31, 39]`** | 各通道偏差 **`≤ ±6`** | 漏掉 `_SPECULAR_ON` 球谐间接光掉回 `[105, 19, 28]` |
| **炭蓝头发（`Hair`）分层 RGB** | 中位 **`[81, 82, 95]`** / 天使环峰值 **`[123, 121, 134]`** | 中位 `±5`；光环纯白增量 **`+50 ~ +56`** | 磨平主法线变平灰，或光环糊满后脑勺（背面长发须保持 `~[82, 84, 96]`） |
| **暗部死黑（`< 40`）像素占比** | 全局 **`2.5%`**（红裙仅 `0.42%`） | 全局 **`≤ 3.0%`**，深色礼服局部 **`≤ 2.5%`** | 缺环境抬底导致红裙 `<40` 死黑飙升至 `30%+` |
| **整体中位亮度 & 标准差 `std`** | 中位 **`172`** / `std = 61.1` | 中位 **`165 ~ 175`** / `std ≤ 63` | 调子偏暗偏硬（中位 `< 150`、`std > 67`） |
| **描边视觉中位线宽（1440p）** | **`2.0 px`**（物理 `1.6 px` + SMAA） | **`1.6 ~ 2.2 px`**，内发丝/鼻梁 `0 px` | 强乘 `om` 导致五官与发丝发黑发脏 |

---

## 5. 全量角色资产路径与「41人 × 1,596套服装」自动拼装器规格

### 5.1 权威实盘路径总表与旧导出器 9 处废案红线
> **严禁读取旧导出残件（`eeb1854c` 查实的 9 处历史导出 Bug）**：  
> - **旧角色导出器 `CharaExport.cs`（5 处）**：① 漏导 `_AngelRingTex` / `_MaskTex` / `_RimTex` / `_SpecularMap` / `_EmissionMap`；② 平滑法线直接覆写主着色 `normals` 磨平发束折光；③ `continue` 丢弃 `hairshadow` 额头投影网格；④ 强行合并 `eye_L_close / eye_R_close` 丧失单眼 Wink，且漏导 `UV2` 与材质常量；⑤ 将 `Head+Hair+Dress+Acce` 焊死成巨型文本 `model.json` 并覆写原脸淡妆贴图。  
> - **旧全库脚本 `D:\prism_export`（4 处）**：⑥ 按首段数字分桶导致 42 人 `M_face / M_hair_00 / M_eye_*` 全撞入 `shared/` 互相覆盖；⑦ `hair_ring_a~e` Cubemap 仅导出近全黑的 `face0` 丢失其余 5 面；⑧ 跨包贴图丢失 `m_Externals + m_PathID` 全部退化为 `"<dep>"`；⑨ 80 份 `.exr` 探针被降为 8-bit `.png` 且每 100 文件重启进程拖慢 10 倍。  
> - **唯一权威源**：以下 `D:\prism_game` 目录已按原始逻辑路径无损解包（482,706 文件，零撞名），Unity 装配器直接从此读取：

| 模块分类 | 规模 | 权威实盘路径（已核验冬优子 `18` 真实样本） |
| :--- | ---: | :--- |
| **头部基础库** | 41 套 | [01_heads](file:///D:/prism_game/01_3D_Models/01_heads)（如 [M_Head_18_fbx.fbx](file:///D:/prism_game/01_3D_Models/01_heads/m_head_18/M_Head_18_fbx.fbx) + 眼/脸/遮罩 PNG） |
| **全发型变体库** | 1,675 套 | [02_hairs](file:///D:/prism_game/01_3D_Models/02_hairs)（如常服 [M_Hair_18_001_00000.fbx](file:///D:/prism_game/01_3D_Models/02_hairs/m_hair_18_001_00000/M_Hair_18_001_00000.fbx)、狼耳 [M_Hair_18_022_42162.fbx](file:///D:/prism_game/01_3D_Models/02_hairs/m_hair_18_022_42162/M_Hair_18_022_42162.fbx)，含完整 `UV2` 与 `hairshadow`） |
| **全服装骨架库** | 1,596 套 | [03_dresses](file:///D:/prism_game/01_3D_Models/03_dresses)（如无兜帽 [M_Dress_2163_18AKZN_00.fbx](file:///D:/prism_game/01_3D_Models/03_dresses/m_dress_2163_18akzn_00/M_Dress_2163_18AKZN_00.fbx)、有兜帽 `m_dress_2162_18akzn_00`，含主骨架与 `spmap/bs_b`） |
| **全配饰道具库** | 8,887 套 | [04_accessories_props](file:///D:/prism_game/01_3D_Models/04_accessories_props)（如 `m_acce_22162_18akzn_00_18`） |
| **材质 / 预制体 / 妆容** | 17,497 `.mat.json` | [04_Assets_By_Path](file:///D:/prism_game/04_Assets_By_Path)（冬优子头/发材质 `ohbuayq/*.mat.json`、服装材质 `uh5onqy/*.mat.json`、全套妆容 `riji2sy/18_face_*_col.png`、预制体 `m_head_18.prefab.json` / `m_dress_2163_18akzn_00.prefab.json`） |
| **共享 6 面 Cubemap & 遮罩** | 全局共用 | 已拆 6 面直用源：[assets/chara/shared](file:///d:/DeepSeek-Workspaces/default-workspace/projects/shinycolors/output/seiseki_283_world/assets/chara/shared)（`hair_ring_b_{px,nx,py,ny,pz,nz}.png`、`hair_ringmask.png`、`planedropshadow.png`）；原包源：`04_Assets_By_Path/cvhxcxi/` |
| **换装主数据关系表** | 179 张表 | [CostumeResources.json](file:///D:/prism_game/05_Decoded_Extras/06_masterdata_tables/CostumeResources.json)（1,597 条）、[HairstyleResources.json](file:///D:/prism_game/05_Decoded_Extras/06_masterdata_tables/HairstyleResources.json)（1,676 条）、[AccessoryResources.json](file:///D:/prism_game/05_Decoded_Extras/06_masterdata_tables/AccessoryResources.json)（2,653 条）、[CostumeSets.json](file:///D:/prism_game/05_Decoded_Extras/06_masterdata_tables/CostumeSets.json)（3,185 条） |

### 5.2 Unity Editor C# 一键装配器（`PrismCharacterAssembler.cs`）规范
1. **输入参数契约**：`Assemble(int charaId, int? costumeSetId, int? dressResId, int? hairStyleId, int[] acceResIds, int? makeupId = null)`。
   - 查表链路：`CostumeSets` → `Costumes.ResourceId` → `CostumeResources.PrefabName`（如 `Id=2163` → `"_2163_18AKZN"` → `m_dress_2163_18akzn_00`）；`Hairstyles` → `HairstyleResources`（`MstCharacterInfoId=18, HairId=1, HeadWearId=0` → `m_hair_18_001_00000`）；`AccessoryResources.PrefabName` → `m_acce_*`。
2. **FBX 导入后处理器（`PrismModelPostprocessor`）**：
   - 强制 `importBlendShapes = true`、`importNormals = ModelImporterNormals.Import`（保护头发原始折面法线）、保留 `UV0` 与 `UV2`（`mesh.uv2`）。
   - 在 `OnPostprocessModel` 中按重合顶点位置聚类计算角度加权平均平滑法线，写入 **`mesh.tangents`（`TANGENT0.xyz`）** 专供描边 Pass 使用。
3. **材质自动构建器（`PrismMaterialBuilder`）**：
   - 解析 `.mat.json` 的 `shader` 映射至 4 套 `PRISM/*` Shader，原样灌入 `colors`、`floats`、`renderQueue` 与 Stencil/Blend/Cull；对 `.mat.json` 中存静态默认值 `[0.5, 0.5, 0.5]` 的脸/皮/发 `_DarkColor`，自动覆写运行时实测角色色表（皮肤 `[0.408, 0.275, 0.263]`、脸 `[0.408, 0.278, 0.271]`）。
4. **模块化骨骼重绑输出（严禁合并焊死网格！）**：
   - 实例化 `m_dress_*` 作为主骨架根节点（挂 `Animator`），实例化 `m_head_{charaId:02d}`、`m_hair_*`（保留 `XX_hairshadow` 子渲染器）与 `m_acce_*`，将全部子部件 `SkinnedMeshRenderer.bones` 与 `rootBone` 按骨骼名（`Hips` ~ `Neck` / `Head`）重绑至主骨架 Transform 字典；自动挂载 `AngelRingUpdater`（绑定 `Head` 骨骼）、`PrismExpressionDriver`（绑定 `uLipSync` + `faceact`）、脚底 `PlaneDropShadow` Quad，并按 `.prefab.json` 恢复 `MagicaCloth2` 物理组件，输出可毫秒级自由换发/换衣/换妆的标准 Unity Prefab。

---

## 6. 最小验证闭环（Gate C1）

在铺开全量 41 人批处理前，必须先以 **冬优子 `18AKZN` 单人单景标杆** 通过以下 100% 闭环验收：
1. **标杆场景与机位复刻**：
   - 导入官方 283 事务所等身 3D 场景 [dioramabackground_0001_0101.fbx](file:///D:/prism_game/01_3D_Models/06_scenes/dioramabackground_0001_0101/dioramabackground_0001_0101.fbx)（昼，`0301` 夜，`0201` 黄昏含 `t_bgmodel_0012_*`；对应网页端 `0010` 场景副本 [assets/scsp_scenes/0010](file:///d:/DeepSeek-Workspaces/default-workspace/projects/shinycolors/output/seiseki_283_world/assets/scsp_scenes/0010)。**避坑：勿误用 `dioramabackground_0010_*` 水泡舞台或 `05_meshes/em7xe7y/cb_bgmodel_0010` Q版场景**）。
   - 场景挂 `Prism/Unlit/Texture` 直出预绘光影贴图；相机对齐运行时实测参数（`FOV = 75, Near = 0.01, Far = 150, pos = (0.2447, 1.6200, -0.2010), euler = (14.75, 247.45, 0)`）与 84° 固定顶光。
2. **标杆角色装配**：用 `PrismCharacterAssembler` 一键拼出 `m_head_18` + `m_dress_2163_18akzn_00` + 常服双马尾 `m_hair_18_001_00000` + `18_hairshadow`（并测试一键切 `m_hair_18_022_42162` 狼耳发型与 `18_face_2162_col.png` 限定红唇妆）。
3. **同机位并排对比 17 张官图逐项签收**（原图位于 `<LOCAL_ARCHIVE_REF>`，辅以 [03_2F主事务所客厅与办公区](file:///d:/DeepSeek-Workspaces/default-workspace/projects/shinycolors/output/seiseki_283_world/references/enza_bg_by_place/01_283事务所/03_2F主事务所客厅与办公区) 18 张原图）：
   - [ ] **批次 A（5 张事务所昼/夜开灯实机图，`fd39cd67` ~ `0ee6dffe`）**：室内 `_RimColor = 0` 零塑料白边；夜晚开灯角色保持纯白 `[1,1,1]` 不偏蓝不发黄；脚底 `PlaneDropShadow (alpha ≈ 0.287)` 柔和接地；`SMAA High + 0.9 FSR` 下细描边中位宽 `~2.0 px` 零断齿。
   - [ ] **批次 B（7 张冬优子 `18AKZN` 全角度实机图，`31cc22e7` ~ `b10dc983`）**：俯视/正脸/侧面下 `hair_ring_b` 锯齿光环牢牢钉在头骨冠部与双马尾发根弧顶；正背面垂落长发干净无灰带且具一束束丝绒折光；额头暖桃色 `FakeShadow (offset=0.006)` 精准贴脸不漏入眼球；像素脚本复测满足脸颊 `[254, 236, 222] (±3)`、红裙 `[130, 31, 39] (±6)`、`<40` 暗像素 `≤ 2.5%`。
   - [ ] **批次 C（5 张表情与张嘴大特写，`83283b13` ~ `25bec9af`）**：闭嘴 `smile` 零裂口且单面细嘴线干净；张嘴 `A/I/O` 口腔柔粉 `[246, 187, 181]` 零深度穿模；左右眼支持独立单眼 Wink；接入 [02_Audio_MP3](file:///D:/prism_game/02_Audio_MP3) 冬优子语音跑 `uLipSync` 时口型与齿舌同步自然。
