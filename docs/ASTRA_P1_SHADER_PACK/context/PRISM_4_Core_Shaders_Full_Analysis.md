# 《SONG for PRISM》四大核心角色 Shader 完整逆向与数学重建报告

> **数据源**：Unity 2022.3 URP 原始 Shader 资产（`compressedBlob` LZ4 解压 + `0x0c0a75ba` `SerializedProgramParameters` 0 字节残留精确解析）与用户上传的 `PRISM_DXBC_解编初步结果.zip`（277 个去重 DXBC 容器，**SHA-256 100.00% 一一匹配**），并交叉核验了全库 **17,497 份真实材质 `.mat.json`**。
>
> **配套产出文件**（均位于 `D:\prism_game\05_Decoded_Extras\07_shader_analysis\`）：
> - `characteroutline_full_mapping.json` / `hair_full_mapping.json` / `eyeball_full_mapping.json` / `fakeshadow_full_mapping.json`：完整属性、Pass、Keyword、CB 偏移与贴图/Buffer 槽位映射表
> - `annotated_representatives/*_ANNOTATED.asm`：8 份代表性 VS/PS 的逐指令带真实变量名反汇编

---

## 1. 总览：四大家族的真实分工与全库材质占比

| Shader 名 | 全库真实材质数 | 用途 | 关键机制 |
|---|---:|---|---|
| `Anim2D3D/CharacterOutline` | **8,265** | 脸部、皮肤、服装、配饰、大部分角色部件 | 距离自适应双通道描边 + 自阴影(1~16 tap PCF) + 二阶 Toon + 软化 GGX/IBL + 屏幕空间深度偏移边缘光 + 暗场自发光 |
| `Anim2D3D/Hair` | **694** | 全部角色发型 | 继承 CharacterOutline 全部光照 + **虚拟球面解析投影 Cubemap 天使光环 (`_AngelRingTex`)** + **刘海防穿脸平面深度偏移** |
| `Anim2D3D/EyeBall` | **610** | 全部左右眼球 (`m_eye_l` / `m_eye_r`) | 透视校正 `_ZBias` + `_Flip` 镜像 + 虹膜/高光双 UV 偏移 + 序列帧 + **基于 `_Time` 伪随机噪声的瞳孔高光微颤 (`_HighlightShakingBuffer`)** |
| `Anim2D3D/FakeShadow` | **40** | **刘海投射在脸上的假阴影 (`XX_hairshadow.mat`)** | **不是地面贴图投影！** 是无贴图、靠 **Stencil == 1（仅限脸部）+ 乘法混合 (`Zero, SrcColor`)**、沿 `-_MainLightPosition * _FakeShadowOffset` 做裁剪空间偏移的刘海阴影网格 |

> **彻底解开初报第 4 节的 `FakeShadow` vs `PlaneDropShadow` 悬案**：
> - 全库 17,497 个材质中，使用 `Anim2D3D/FakeShadow` 的全部 40 个材质命名均为 `XX_hairshadow.mat`（如 `19_hairshadow.mat`、`10_hairshadow.mat`），贴图槽为空（`textures: {}`）。
> - 脸部材质 `m_face.mat` 先渲染并写入模板值 `_StencilRef = 1`（`Comp = Always`, `Pass = Replace`）。
> - 随后 `XX_hairshadow.mat` 在 VS 中将刘海阴影网格沿 `-_MainLightPosition.xyz * _FakeShadowOffset (0.006)` 投影到裁剪空间偏移 `clipPos.xy`，在 PS 中直接输出温暖肤色阴影乘色 `_Color ≈ (0.918, 0.792, 0.765)`，配合 `_StencilComp = 3 (Equal), _StencilRef = 1` 与 `_BlendSrcFactor = 0 (Zero), _BlendDstFactor = 3 (SrcColor)`，**把刘海阴影精准“正片叠底”到脸部区域内，完全不会漏到空气或眼睛上**。

---

## 2. 四个 Shader 共享的全局渲染基础设施（PRISM 管线特色）

四个 Shader 全部通过材质字段 `_CharacterIndex`（角色槽位 ID，0..27）索引同一套全局 StructuredBuffer 与数组：

1. **Bayer 4×4 角色淡出抖动 (`_DitherStrengthBuffer`, stride=4B)**：
   ```hlsl
   static const float Bayer4x4[16] = {
        1/17.,  9/17.,  3/17., 11/17.,
       13/17.,  5/17., 15/17.,  7/17.,
        4/17., 12/17.,  2/17., 10/17.,
       16/17.,  8/17., 14/17.,  6/17.
   };
   float dither = _DitherStrengthBuffer[_CharacterIndex];
   uint2 px = (uint2)SV_Position.xy;
   if (Bayer4x4[((px.y & 3u) << 2u) | (px.x & 3u)] - dither < 0.0) discard;
   ```
2. **3D OBB 空间裁剪盒 (`_WarpBoxInverseMatrices`, stride=64B + `_WarpCubeCount`)**：
   遍历 `i = 0 .. _WarpCubeCount - 1`，将 `worldPos` 乘以逆矩阵变换到盒体局部坐标 `p`，若 `max(abs(p.x)-0.5, abs(p.y)-0.5, abs(p.z)-0.5) < 0` 则 `discard`（用于舞台传送门/空间切面隐藏角色）。
3. **角色专属补光 (`_PersonalLightBuffer`, stride=16B)**：
   ```hlsl
   float3 personalLight = _SaturateLightColorAmbientSky.rgb
                        + (_PersonalLightBuffer[_CharacterIndex].rgb - 0.5) * 2.0;
   ```
   随后按材质 `_LightInfluence`（脸/发/眼多为 `1.0`，部分道具为 `0.0`）混合：`col = lerp(col, col * personalLight, _LightInfluence)`。
4. **暗场自发光 (`_GlowInDarkness`)**：
   当 `_GlowInDarkness != 0` 时，按 `personalLight` 亮度 `luma = dot(personalLight, float3(0.2126729, 0.7151522, 0.072175))` 计算暗度因子 `dark = smoothstep(0, 1, 1.0 - luma)`，仅在暗场中将 `_EmissionMap.rgb * _EmissionColor.rgb` 按 `_EmissionMap.a * dark` 混入（舞台熄灯荧光效果）；否则常规加法 `col += _EmissionMap.r * _EmissionColor.rgb`。
5. **全局黑白化 (`_GlobalMonochrome`)**：
   最终输出统一执行 `col = lerp(col, dot(col, float3(0.299, 0.587, 0.114)), _GlobalMonochrome)`。

---

## 3. 逐 Shader 精确公式重建（可直接用于 Three.js GLSL 移植）

### 3.1 `Anim2D3D/CharacterOutline`

#### A. 描边 Pass（`Pass[5] FORWARD_OUTLINE`, `LightMode = LB_Outline02`，即 `characteroutline_VS_largest.asm`）
- **法线来源**：使用预先烘焙平滑法线的 **`TANGENT0.xyz`**（非 `NORMAL`），经 `unity_WorldToObject` × `unity_MatrixInvV` 转至观察空间归一化为 `viewN`，再经 `glstate_matrix_projection` 投影为屏幕方向 `projXY`。
- **双通道距离自适应线宽（防远景糊成黑团）**：
  在 VS 中以 LOD `cb0[173 + _CharacterIndex].y` 采样 `_OutlineTex`（`R` = 近景线宽权重，`G` = 远景线宽权重）：
  ```hlsl
  float t = smoothstep(0.72, 0.85, _ScaleZBuffer[_CharacterIndex]); // 1/0.13 = 7.692308
  float baseW = _OutlineWidth * _OutlineTex.r * _OutlineScale[_CharacterIndex].x;
  float distScale = 1.0 + ((_OutlineTex.r - _OutlineTex.g) / max(_OutlineTex.r, 0.1)) * (t - 1.0);
  // 化简等价于：t=0(近景)取 G/R 校正，t=1(远景)取 1.0，实现近远景双阈值平滑过渡
  clipPos.xy += projXY * baseW * distScale;
  clipPos.z  += -(_ZBias + min(viewN.z * 0.01, 0.0)) * _CameraClipBias / clipPos.w;
  ```

#### B. 主渲染 Pass（`Pass[0] FORWARD`, `UniversalForward`，即 `characteroutline_PS_largest.asm`）
1. **自定义角色自阴影 (`_PrismCharSelfShadowMapRT`)**：
   - 法线偏移 + 光向偏移：`pos + N * (1.1 - NdotL) * 2 * _PrismGlobalSelfShadowReceiverNormalBias + L_self * (1.1 - NdotL) * _PrismGlobalSelfShadowReceiverDepthBias`。
   - 3 档可配 PCF（`_PrismSelfShadowSoftShadowParam.x`：`0`=1 tap，`1`=4 tap 2×2，`2`=9 tap 5×5 tent，`>2`=16 tap 7×7 tent），乘 `1.375` 后可选经 `smoothstep(0.5-z, 0.5+z, atten)` 锐化边界，再结合 `_PrismSelfShadowRange` 距离淡出与 `smoothstep(0.1, 0.2, NdotL)` 终结线修正。
2. **二阶 Toon 漫反射**：
   ```hlsl
   float shade = _ShadeTex.r * 0.5;
   if (_ShadeOn != 0) shade = (dot(N, _MainLightPosition.xyz) * 0.5 + 0.5) * _ShadeTex.r;
   float lo = _DiffuseBorder - 0.5 * _DiffuseBlur;
   float hi = _DiffuseBorder + 0.5 * _DiffuseBlur;
   float ramp = saturate((shade * selfShadow - lo) / max(hi - lo, 0.01));
   float3 shadeTint = lerp(_DarkColor.rgb, _BrightColor.rgb, ramp);
   float3 diffFactor = shadeTint * _ShadeEffect + (1.0 - 0.5 * _ShadeEffect);
   ```
   *(注：默认 `_DarkColor = _BrightColor = 0.5` 时 `diffFactor ≡ 1.0`，纯平涂明度；角色脸部 `m_face.mat` 设 `_ShadeOn = 0`，靠 `_ShadeTex` 手绘固定阴影与自阴影驱动。)*
3. **风格化软化 GGX 高光 + IBL (`_SPECULAR_ON`)**：
   - `_SpecularMap` 通道打包：**R = 高光/反射遮罩，G = 粗糙度乘数，B = 金属度乘数**。
   - 直接高光：标准 GGX NDF × Schlick Fresnel（`F0 = lerp(0.04, albedo, metallic)`）× 近似可见性项，**最后额外取 `sqrt(spec)`（对高光曲线做 γ=0.5 柔化以契合赛璐璐观感！）**，乘 `_SpecularColor * _SpecularMap.r * selfShadow * NdotL`。
   - 间接光：Unity L2 球谐 (`unity_SHAr..SHC`，内部转 sRGB) + `unity_SpecCube0`（`mip = roughness * (1.7 - 0.7 * roughness) * 6`）× Schlick Fresnel，整体乘 `_SpecularMap.r` 叠加。
4. **屏幕空间深度偏移边缘光 (`ENABLE_DEPTH_OFFSET_RIM_LIGHT`)**：
   ```hlsl
   float2 offsetUV = screenUV + viewN.xy * _RimWidth * 0.001;
   float depthDiff = LinearEyeDepth(_CameraDepthTexture.Sample(offsetUV)) - SV_Position.w;
   float rimRaw = depthDiff / max(_RimSpread * 0.01, 0.00048828);
   float rim = saturate((rimRaw - (_RimFeather - 0.5*_RimBlur)) / max(_RimBlur, 0.01));
   rim = lerp(rim, rim * max(dot(N, _RimLightDirection), 0.0), _RimDiffuseRate);
   // 同样乘以 _RimEffectTex.r 与远近景 _RimEffectTex.g 过渡，并乘以 selfShadow
   ```
5. **多光源 (`_ADDITIONAL_LIGHTS`) 边缘光加亮**：
   遍历 `AdditionalLights` 点光/聚光灯，衰减 × `dot(N, L)` × 光色后，**直接乘在边缘光颜色项 `rimColor` 上叠加**（舞台聚光灯轮廓勾边效果），最后 clamp 到 `[0, 8]`。
6. **双输出目标 (`SV_Target0`, `SV_Target1`)**：
   `SV_Target1.x = (unity_RenderingLayer & _RenderingLayerMaxInt) * _RenderingLayerRcpMaxInt`（对应关键字 `_WRITE_RENDERING_LAYERS`，供 URP 灯光分层与后处理使用）。

---

### 3.2 `Anim2D3D/Hair`

#### A. 头发描边 Pass（`Pass[1] FORWARD_OUTLINE`，即 `hair_VS_largest.asm`）
- 除与 `CharacterOutline` 相同的 `TANGENT0` 挤出 + `_OutlineTex` 采样外，新增 **刘海防穿脸深度偏移**：
  读取角色头面参考平面 4 组向量（来自材质/全局缓冲 `_ReferencePoint`、`_PlanePoint`、`_PlaneNormal`、`_CameraDir`，占 `cb0[201..204 + 4*_CharacterIndex]`），计算顶点位于参考平面正侧的投影距离 × `_BiasRate`（上限 `_BiasMax`，一般为 `0.02`，`nozbias` 材质为 `0.0`），在面向相机时叠加到 `_ZBias`，防止刘海黑线刺穿脸部或遮挡眼睛。

#### B. 主渲染 Pass（`Pass[0] FORWARD`，即 `hair_PS_largest.asm`）
- 完整继承 `CharacterOutline` 的自阴影、Toon 漫反射、GGX+IBL（全库 694 份真实头发材质中 **145 份开启 `_SPECULAR=1`，549 份关闭 `_SPECULAR=0`**，即高光分支在部分服装/特殊发型上真实生效，但大多数日常发型仅靠天使光环）、深度偏移边缘光、PersonalLight、GlowInDarkness。
- **核心独有技术——虚拟头球解析投影 Cubemap 天使光环（第 462~502 行）**：
  `_AngelRingBuffer[_CharacterIndex]`（`stride = 80B`）存储：`float3x4 invHeadRot (48B)` + `float radius (0.12)` + `float3 headCenterWorld`。
  ```hlsl
  float3 d = worldPos - headCenterWorld;
  float proj = dot(V, normalize(d)) * length(d);
  float3 perp = d - proj * V;
  float tHit = sqrt(max(radius * radius - dot(perp, perp), 0.0));
  float3 sphereDir = normalize(perp + tHit * V);         // 沿视线解析投射到虚拟球面
  float3 localDir  = mul(invHeadRot3x3, sphereDir);      // 转入头部局部坐标系
  float noiseMod   = _NoiseTex.Sample(uv2).r * _AngelRingNoiseScale + _AngelRingNoiseOffset;
  localDir.xz     *= noiseMod;                           // 用 UV2 噪声图(如 21_hair_00_rnoise)打破齐边
  float3 ring      = _AngelRingTex.Sample(localDir).rgb; // 采样 Cubemap (dim=8, 如 hair_ring_b)
  color           += ring * _AngelRingColor.rgb * _MaskTex.Sample(uv2).a * selfShadow;
  ```
  > 这种**解析视线-球面交点 + Cubemap** 的方案彻底避免了普通各向异性高光在刘海分叉和双马尾拐弯处断带的问题，移植到 Three.js 时只需要用角色头部骨骼世界矩阵和约 `0.12` 半径即可 1:1 复现。

---

### 3.3 `Anim2D3D/EyeBall`

- **VS（`eyeball_VS_largest.asm`）**：
  - 透视校正深度偏移：`clipPos.z += (-_ZBias * _CameraClipBias) / clipPos.w`（真实材质 `_ZBias = 0.02`，`renderQueue = 2011`，`_StencilRef = 16`）。
  - 左右眼镜像：`uv.x = lerp(v1.x, 1.0 - v1.x, _Flip)`（此前初报观察到的 `TEXCOORD0` 仿射变换就是 `_Flip`，而非 `_IrisUV`）。
- **PS（`eyeball_PS_largest.asm`）**：
  1. **虹膜 UV + 序列帧**：`irisUV = frac((uv + _IrisUV.xy) * _IrisTex_ST.xy + _IrisTex_ST.zw)`，若启用 `_ENABLE_SPRITE_ANIMATION` 则按 `_Columns` / `_Rows` / `floor(_Time.y * _Speed)` 切分图集采样 `_IrisTex`。
  2. **高光微颤动画**：
     ```hlsl
     float shake = sin(frac(sin(dot(_Time.ww, float2(12.9898, 78.233))) * 43758.55));
     float2 hlUV = (uv + _IrisUV.zw) + shake * _HighlightShakingBuffer[_CharacterIndex];
     float4 hl   = _HighLightTex.Sample(hlUV);
     ```
  3. **三层合成与眼部提亮 (`_EyeParameterBuffer`, stride=12B)**：
     `eyeParam = (raiseBase, hlRaise, hlTarget)`（对应材质默认 `_RaiseBaseLightInfluence = 0.08`, `_HighlightLightInfluence = 0.4`）：
     ```hlsl
     float3 baseLight = lerp(personalLight, 1.0, eyeParam.x);
     float3 hlLight   = lerp(personalLight, eyeParam.z, eyeParam.y);
     float3 col = lerp(_BaseTex.rgb * _Color.rgb, iris.rgb, iris.a) * baseLight;
     col        = lerp(col, hl.rgb * hlLight, hl.a);
     ```
     随后接暗场自发光 `_GlowInDarkness` 与 `_GlobalMonochrome`。

---

## 4. Three.js GLSL 移植落地清单（最省事路径）

若目标是在 Three.js 中高还原 PRISM 角色，建议按优先级分 4 层实现：
1. **核心层（立即可见 90% 还原度）**：
   - `CharacterOutline`：二阶 Toon（`_MainTex` + `_ShadeTex` + `_DarkColor`/`_BrightColor`/`_ShadeEffect`）+ `TANGENT` 挤出背面描边（`_OutlineTex.r/g` + `_OutlineColor` + `_OutlineWidth`）。
   - `Hair`：用头部骨骼位置 + `radius = 0.12` 复现 **虚拟球面 Cubemap 天使光环**（`_AngelRingTex` + `_NoiseTex(UV2)` + `_MaskTex.a(UV2)`）。
   - `EyeBall`：`_BaseTex` + `_IrisTex(uv + _IrisUV.xy)` + `_HighLightTex(uv + _IrisUV.zw + shake)` 三层叠加 + `_Flip` 镜像。
   - `FakeShadow`：给脸部写入 `stencilRef = 1`，刘海阴影网格开 `stencilFunc = EqualStencilFunc (1)` + 乘法混合 `Zero / SrcColor`，裁剪空间偏移 `-lightDir * 0.006`。
2. **进阶质感层（还原舞台/演出光感）**：
   - 屏幕空间深度偏移边缘光（`WebGLRenderTarget` 深度图偏移 `viewN.xy * _RimWidth * 0.001`）。
   - 软化 `sqrt(GGX)` 高光（对开启 `_SPECULAR=1` 的服装/145 份高光发型材质生效）。
   - Bayer 4×4 淡出与 `_GlowInDarkness` 暗场荧光。
3. **可安全忽略的引擎专有项**：
   - `_WRITE_RENDERING_LAYERS`（`SV_Target1`）、`_WarpBoxInverseMatrices`（除非要做舞台传送门切面）、`16-tap PCF`（Three.js 标准 PCFSoftShadowMap 即可替代）。
