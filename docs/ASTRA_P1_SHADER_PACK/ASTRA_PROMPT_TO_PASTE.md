# ChatGPT `GPT-6.2 Astra` 攻坚任务单（P1-Pre：Unity 6 URP 原生 PRISM 角色渲染与自动装配底座）

## 使用方法（双模式通吃：Agent 新窗口 / 网页端）
- **模式 A（推荐 · 新开 Agent 窗口选 `Astra`）**：
  1. 工作区**只选 `D:\283_World`**（切勿挂载 `D:\prism_game` 以免 48 万文件卡死索引！全套 27 份反汇编与材质样本已提前解压在 `D:\283_World\docs\ASTRA_P1_SHADER_PACK\context\`）。
  2. 直接对它发一句：`请完整阅读 docs/ASTRA_P1_SHADER_PACK/ASTRA_PROMPT_TO_PASTE.md 及同目录 context/ 下的全部实证文件，按要求将全部 9 个生产级源码文件直接写入 D:\283_World\unity_283\bootstrap_staging\ 对应子目录（Shaders/ 与 Character/）。`
- **模式 B（ChatGPT 网页端 `GPT-6.2 Astra`）**：上传同目录 `PRISM_4_Shaders_Astra_Context.zip`，复制下方分割线后的提示词发送。

---

## 【完整提示词正文（从下一行开始复制）】

你现在担任《偶像大师 闪耀色彩 Song for Prism》同人单机工程（`Unity 6000.1.16f1` + `URP 17` + **`Gamma` 色彩空间**）的首席图形学与工具链架构师。

参考实证数据位于本工作区 `D:\283_World\docs\ASTRA_P1_SHADER_PACK\context\`（若在网页端则为上传附件 `PRISM_4_Shaders_Astra_Context.zip`），内含我们从官方 v2.19.1 客户端 100% 精确提取并反汇编的一手硬证据（严禁凭空猜测任何常数、公式或通道定义，一切以实证文件为准；若你有文件写入工具，请将产出的 9 个文件直接写入 `D:\283_World\unity_283\bootstrap_staging\Shaders\` 与 `D:\283_World\unity_283\bootstrap_staging\Character\`）：
1. `PRISM_4_Core_Shaders_Full_Analysis.md`：277 份 DXBC 100% SHA-256 匹配的逐指令数学重建报告；
2. `HANDOVER_CHARACTER_PRISM.md`：17 张实机抓帧标定的 URP 管线状态、嘴巴/表情 5 项必修工程 Bug、像素级 RGB 验收红线及自动拼装契约；
3. `mappings/*.json`：`CharacterOutline`、`Hair`、`EyeBall`、`FakeShadow` 完整属性表、Pass、Keyword、CBuffer 偏移与槽位映射；
4. `annotated_asm/*_ANNOTATED.asm`：8 份核心 VS/PS 逐指令带变量名反汇编；
5. `real_mats_fuyuko18/*.mat.json`：黛冬优子（角色 `18` / `18AKZN`）全套真实材质 JSON（脸、发、刘海影、左右眼、眉、口腔内壁、嘴线、口腔挖洞 `holemouth`、脚底影、开启 `_SPECULAR_ON` 的酒红礼服）。

请你充分利用 128K 长输出能力，**拒绝任何省略号、`// TODO` 或简化占位**，一次性完整交付以下 **两大部分共 9 个生产级源码文件**（每个文件用清晰的文件路径标题与独立代码块包裹）：

### 第一部分：原生 URP 17 (Gamma) HLSL 着色器套件（`Assets/_PRISM/Shaders/`）

**全局硬性要求（所有 Shader 必须严格满足）**：
- 目标环境：**Unity `6000.1.16f1` URP 17**，`Color Space = Gamma`，`HDR = Off`，开启 URP `Compatibility Mode`（基于 `Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl` 与 `Lighting.hlsl` 编写，确保零废弃宏警告、零编译错误）。
- **必须全部支持骨骼蒙皮与 BlendShapes**（标准 Unity MeshRenderer / SkinnedMeshRenderer 顶点输入流：`POSITION`, `NORMAL`, `TANGENT`, `TEXCOORD0`, `TEXCOORD1`）。
- **【前瞻硬约束】必须全部完整内置 Single-Pass Instanced VR 立体渲染支持**（在所有 VS/PS 结构体与入口函数中正确声明并调用 `UNITY_VERTEX_INPUT_INSTANCE_ID`、`UNITY_VERTEX_OUTPUT_STEREO`、`UNITY_SETUP_INSTANCE_ID`、`UNITY_TRANSFER_INSTANCE_ID`、`UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO`、`UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX`；尤其注意 `Hair` 虚拟头球视线 `V` 与 `CharacterOutline` 屏幕空间投影/深度采样在双目 VR 下的正确性！）。
- 属性名（Properties）必须与真实 `.mat.json` 中的键名（`_MainTex`, `_ShadeTex`, `_OutlineTex`, `_SpecularMap`, `_AngelRingTex`, `_NoiseTex`, `_MaskTex`, `_BaseTex`, `_IrisTex`, `_HighLightTex`, `_FakeShadowOffset`, `_StencilRef`, `_StencilComp`, `_StencilPass`, `_OutlineStencilComp` 等）**100% 一字不差对齐**，确保 C# 脚本原样灌入 `.mat.json` 即可直接工作。
- 将共享逻辑（Bayer 4x4 抖动淡出、`_PersonalLightBuffer` 后乘公式、`_GlowInDarkness` 暗场自发光、`_GlobalMonochrome`、二阶 Toon 漫反射、`sqrt(Vis*D*F)` 软化 GGX + `LinearToSRGB(SampleSH(N))` 间接光抬底、`TANGENT0.xyz` 双通道远近景等宽描边 + `om.r < 0.06` 裁剪）抽入干净的 `Assets/_PRISM/Shaders/PrismCharacterCommon.hlsl`。

请依次完整输出以下 5 个着色器文件：
1. `Assets/_PRISM/Shaders/PrismCharacterCommon.hlsl`
2. `Assets/_PRISM/Shaders/PRISM_CharacterOutline.shader`（含 `UniversalForward` 主 Pass + `LB_Outline02` 背面描边 Pass + `ShadowCaster` / `DepthOnly`；完整支持 `_ShadeOn == 0` 时的 `_ShadeTex.r * 0.5`、`_SPECULAR_ON` 变体、可配置 Stencil 与 `_OutlineStencilComp` 防穿嘴、自阴影与 `ENABLE_DEPTH_OFFSET_RIM_LIGHT` 开关）
3. `Assets/_PRISM/Shaders/PRISM_Hair.shader`（完整继承主光照 + 绑定 `Head` 骨骼逆矩阵/球心的虚拟头球解析射线求交 + **强制 `TEXCOORD1 (uv2)`** 采样 `_NoiseTex` 与 `_MaskTex.a` + 采样 6 面 `TEXTURECUBE(_AngelRingTex)` + 描边 Pass 刘海参考平面防穿脸深度偏移）
4. `Assets/_PRISM/Shaders/PRISM_EyeBall.shader`（透视校正 `_ZBias`、`_Flip` 镜像、虹膜 UV/序列帧、基于 `_Time.ww` 的瞳孔高光微颤、眼部三层合成独立提亮）
5. `Assets/_PRISM/Shaders/PRISM_FakeShadow_And_DropShadow.shader`（内含两个完整小 Shader 或独立代码块：`PRISM/FakeShadow`——沿 `-normalize(_MainLightPosition.xyz) * _FakeShadowOffset` 裁剪偏移、`Stencil Equal 1` + `StencilPass Zero` 防叠黑 + `Blend Zero SrcColor`；以及 `PRISM/PlaneDropShadow` 与口腔挖洞专用 `PRISM/HoleMouth`——`Queue 2010, ColorMask 0, ZWrite Off, StencilRef 32 Replace`）

### 第二部分：配套运行时与 Editor 全自动装配 C# 脚本（`Assets/_PRISM/Character/`）

请严格遵照 `HANDOVER_CHARACTER_PRISM.md` 第 3、4、5 章，完整输出以下 4 个零外部依赖（仅依赖 Unity 6 / URP / `System.Text.Json` 或 `Newtonsoft.Json`）的 C# 脚本：
6. `Assets/_PRISM/Character/Runtime/PrismCharacterGlobalManager.cs`：
   - 管理全局 `_PersonalLightBuffer`（28 槽位）、`_DitherStrengthBuffer`、`_ScaleZBuffer`、`_HighlightShakingBuffer` 与 `_SaturateLightColorAmbientSky`；
   - 提供一键预设切换：`Day` / `NightLightsOn`（84° 固定顶光 `L=(0, 0.99452, 0.10453)`，纯白 `[1,1,1]`，`_RimColor=0`）与 `Evening`（`[1.0, 0.922, 0.882]`）；
   - 包含 `AngelRingUpdater` 组件：在 `LateUpdate` 中从角色 `Head` 骨骼提取世界球心、逆旋转 `3x3` 矩阵与 `radius = 0.12` 更新至材质/全局缓冲。
7. `Assets/_PRISM/Character/Runtime/PrismExpressionAndMouthDriver.cs`：
   - 彻底根除嘴巴 5 项 Bug：闭嘴表情强制 `mouth_open = 0`；提供标准 `A / I / U / E / O` 五元音驱动接口（同步驱动 `face`, `mouth_inner`, `mouth_hole`, `mouthline`, `tongue`, `teeth` 同名 BlendShape，预留给 `uLipSync` 一行挂载）；当总张口权重 `> 0.05` 时动态开关 `holeMouth / mouth_inner / teeth_tongue` 渲染器；支持独立左右眼 Wink 与限定唇妆 `MaterialPropertyBlock` 切换。
8. `Assets/_PRISM/Character/Editor/PrismModelPostprocessor.cs`：
   - 对导入 `Assets/_PRISM/ImportedModels/` 的角色 FBX 自动保留原始折面 `NORMAL`、保留 `UV0 + UV2`、`importBlendShapes = true`；
   - 自动按重合顶点位置聚类计算角度加权平均平滑法线并写入 `mesh.tangents`（`TANGENT0.xyz`）供描边 Pass 使用。
9. `Assets/_PRISM/Character/Editor/PrismCharacterAssemblerEditor.cs`：
   - 包含 `PrismMaterialBuilder`（解析 `D:\prism_game\04_Assets_By_Path\**\*.mat.json` 自动创建材质球、组装 `hair_ring_b_{px..nz}.png` 为非 sRGB `Cubemap`、修正脸/皮默认 `_DarkColor` 暖桃影、`M_mouth_inner` 保持纯白、`M_mouthline` 单面背面剔除与口腔 Stencil `32` 队列 `2010->2011->2012`）；
   - 包含 Unity 顶部菜单项 `PRISM / Assemble Benchmark Fuyuko 18AKZN + Office 0010`：一键从 `D:\prism_game` 导入并模块化骨骼重绑拼出冬优子 `18AKZN`（不合并网格！保留随时换发/换衣能力），同时导入 `dioramabackground_0001_0101.fbx` 昼间事务所并架好官方标杆相机（`FOV=75, pos=(0.2447, 1.6200, -0.2010), euler=(14.75, 247.45, 0)`）与 URP `LB_Outline02` + 眉毛透刘海 `GreaterDepth` RendererFeature 配置向导。
