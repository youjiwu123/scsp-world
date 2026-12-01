# 283事务所全楼光照与烘焙交接文档（Lighting Handover · Seiseki 283 World）

> 最后更新：2026-11-24 03:08（`v5_clean_meet` 稳定存档点）  
> 当前版本：**`v5_clean_meet` 已完整落地、重烘、通过全部静态审计并经浏览器实机近景/全景三态复验（零报错）**。  
> **接手最高红线（严守！）**：  
> **每当用户提问或提出反馈但未明确说「开始 / 试试 / 可以的 / 直接改」时，必须先分析、查清原因并停下来等用户确认，永远不允许未获确认就私自改代码或触发 3 分钟重烘！**

---

## 1. 全楼光照总体架构（`v5_clean_meet` 稳定版）

### 1.1 已踩坑并彻底废弃的 8 条弯路（严禁重走！）
1. **❌ Full-GI Cycles Lightmap（`DIFFUSE DIRECT+INDIRECT` 全贴图替换材质）**：间接反弹角落黑点、接缝毛刺、贴图发糊。
2. **❌ 逐房间动态开关实时 ShadowMap 灯光 / 点光源**：改变 `NUM_DIR_LIGHTS` / `NUM_DIR_LIGHT_SHADOWS` 宏，触发主线程 GLSL 重编译卡顿与明暗骤跳。
3. **❌ 纯无向短距几何 AO（无直射投影）**：桌下/椅下缺乏投影轮廓，整体偏平。
4. **❌ 房间居中圆顶区域光斜投（`MainDome` + `SouthDome`）**：入射角 `~40°` 在西走道地板拉出 82cm 斑马条纹长影。
5. **❌ 强向上补光 `indoorBounceUp=0.58` + 纯白均匀 `hemi`**：抹平家具底面与三大面立体感。
6. **❌ 【v2–v4 新踩坑】对垂直墙面 / 桌柱（`TablePed`）跑面光 `occ/unocc` 掠射除法**：顶面大软箱以 `~85°` 掠射角擦过垂直面，`unocc_l < 0.12` 做除法放大蒙特卡洛噪点 25 倍，在北墙窗楣、西北柱和灰色桌柱上产生严重脏水泥斑（实测 `std=10.0`）。**铁律：`G` 通道 `direct_receive_objs` 永远只放水平向上面（`Floor` + `TableTop_*`），垂直墙面和桌柱只吃 100% 零噪点的纯几何 AO（`R` 通道）！**
7. **❌ 【v4 新踩坑】Shader 内 `pow(ao, 1.55) * pow(lamp, 1.95)` 双重乘方 + 乘法叠黑**：不仅把噪点放大 3.5 倍，还把椅轮接触区压成 `p5=12.7/255` 的死黑墨点，严重偏离办公室清透柔影（办公室实测沙发底阴影比仅为 `0.704`）。**铁律：禁止 `pow` 强拉对比，改用线性直采 + `soft-min` 柔和融合！**
8. **❌ 【v2 新踩坑】进室内后抬高全局 `hemi` / `indoorKey`**：导致切到夜景时，窗外树木和马路对面大楼也被室内顶灯照成大白天，透过百叶窗/283 大窗看出去一片惨白！**铁律：室内光照必须隔离进室内专属 Shader（`uUseLocalIndoor`），全局 `hemi` 永远保留真实室外昼/昏/夜！**

### 1.2 现行稳定架构：恒定宏零卡顿 + 室内光隔离 + 紧缩视锥实时太阳 + 正交三通道 UV1
- **常量宏永久锁定（[app/walk.html](file:///d:/DeepSeek-Workspaces/default-workspace/projects/shinycolors/output/seiseki_283_world/app/walk.html#L213-L250)）**：
  - 全程 4 盏 `visible = true` 的 `DirectionalLight`（仅 `sun` 一盏 `castShadow = true`，`NUM_DIR_LIGHT_SHADOWS = 1`，`NUM_POINT_LIGHTS = 0`），零 GLSL 重编译。
- **室内光隔离（`isInIsolatedIndoorZone` + `uUseLocalIndoor`）**：
  - 在 `2F 主事务所`（Unlit `SCSPInt_*`）与 `2F 会议室`（`rt_room_id='meet_00623'`）内，全局 `hemi` 保持真实室外 `TOD_LIGHT[currentTod]`，全局 `indoorKey/indoorWin = 0`；
  - 室内顶灯（`uInKeyCol/Dir`）、窗侧补光（`uInWinCol/Dir`）与室内半球光（`uInHemiSky/Gnd`）在 `patchIndoorAnimeMaterial` 内独立计算 → **夜景透过百叶窗与 283 大窗看到的室外树木/街景 100% 为真实暗夜！**
- **紧缩视锥实时 `sun` ShadowMap（真实外部日照动态联动）**：
  - 室外视锥 `±36m`，进入 283 室内后通过 `getIndoorShadowAnchor(pos)` 按房间分区锚定并紧缩至 **`±9.5m`**（`2048×2048` 精度提升 4 倍，零抖动、零 Shader 重编译）；
  - `streamer.setShadowScope('__indoor_sun__')`：保留实心外墙/楼板/窗框/大件家具投射阴影，关闭室外树叶、室内细叶绿植（`*Plant*`）与 3D 百叶窗细片（`O2F_Meet_Blinds3D_*`）投影，杜绝锯齿树影与摩尔纹；
  - **太阳方位统一在建筑北立面偏东侧（Three.js `+X, -Z`，与 `00018` / `00351` / `00070` / `00623` 四图几何 100% 自洽）**：
    - `day` 室外 `[28, 28, -18]`，室内 `[30, 15, -24]`（绕过 3F 北挑檐 `Y3F=5.513, Z=7.74`，在会议室左墙投出 `00623.jpg` 同款柔和暖阳）；
    - `dusk` 室外/室内统一修正为东偏北低仰角 `[32, 9.5, -24]`（穿过北窗 82% 高度，在左墙、公告板与桌角切出真实金色夕阳窗框光斑与动态斜影）。

---

## 2. 官方实测光照黄金标尺（基于 11 张 SCSP 实机 + 18 张 Enza 原图）

### 2.1 官方 SCSP 2F 办公室实机实测数据
1. **晴天开灯 ↔ 夜晚开灯（同机位对比）**：
   - 天花板 `(192,172,148)`、右墙 `(205,191,165)`、窗框 `(223,201,172)`、沙发 `(188,178,166)`、角色服装 `(145,107,107)` 的夜/昼比值全在 **`0.997 – 1.004`**（误差 `< 0.4%`）！
   - 结论：**夜晚开灯 = 与白天同色温同明度的中性暖白基准（绝不发黄！），仅窗外切换真实暗夜 + 撤去窗光**。
2. **白天厨房 ↔ 黄昏厨房（同机位对比）**：
   - 室内非直射区（白墙/木桌/地板）统一乘 **`sRGB (0.75, 0.58, 0.45)`**（线性约 `0.53, 0.30, 0.17`）暖琥珀暗调；
   - 被窗外低角度夕阳直射到的碗柜/墙面矩形光斑比白天同位置**更亮 `+10%`**。
3. **办公室近景地面阴影实测（用户近景图）**：
   - 开阔地毯 `[159, 136, 104]` → 沙发正下方阴影 `[111, 95, 75]` → **清透柔和 sRGB 比 `0.704`**；
   - 沙发腿落地接触点 `[136, 119, 91]` → **克制接触 sRGB 比 `0.867`**（无黑斑、零噪点）。

### 2.2 官方会议室原画 [00623.jpg](file:///d:/DeepSeek-Workspaces/default-workspace/projects/shinycolors/output/seiseki_283_world/references/enza_bg_all/00623.jpg) 目标与 `v5` 实机验收对照
| 区域 | 官方 `00623.jpg` / 办公室标杆 | **`v5_clean_meet` 实机实测** | 状态 |
|---|---|---|---:|
| 灰色桌柱平滑度（`TablePed`） | 零噪点平滑灰面 | **`std = 0.90`**（从 `v4` 的 `10.0` 降了 11 倍） | ✅ PASS |
| 灰色桌柱明度 RGB | `(111, 112, 117)` / 檐下 `96` | **`(119, 116, 112)`** + 柔和檐下渐变 | ✅ PASS |
| 北墙窗楣 & 西北柱 | 干净无斑奶油白 `(214, 208, 185)` | 100% 干净零噪点（`G` 通道 `std=0.0009`） | ✅ PASS |
| 桌檐下地板柔影比 | 办公室沙发底 `0.704` | **`0.676`**（均匀清透矩形桌影） | ✅ PASS |
| 椅底与滚轮接触影比 | 柔和接地、无死黑 | **`0.593`**（彻底消灭 `12/255` 黑点） | ✅ PASS |
| 3D 百叶窗（昼/昏/夜） | `00623` 银灰 `(183, 191, 188)` | 昼清亮银灰 / 昏夕阳暖金 / 夜冷灰+真暗夜室外 | ✅ PASS |

---

## 3. 离线正交三通道烘焙规范（[lightmap_baker.py](file:///d:/DeepSeek-Workspaces/default-workspace/projects/shinycolors/output/seiseki_283_world/blender/src/w283/lightmap_baker.py) & [rooms_canon_283.py](file:///d:/DeepSeek-Workspaces/default-workspace/projects/shinycolors/output/seiseki_283_world/blender/src/w283/rooms_canon_283.py)）

### 3.1 严格正交三通道定义（UV1，`flipY=false`，`NoColorSpace`，背景填充 `[1, 1, 0]` 亮黄 + 12 轮扩张）
- **`R` 通道 = 双尺度纯几何 AO（`s_ao`）**：
  - 近距 `0.14m` 接触 + 远距 `0.95m` 宽幅墙角/天花板阴角，双 Pass OIDN 降噪；
  - 曲线：`s_near = 0.56 + 0.44 * near^1.05`、`s_far = 0.60 + 0.40 * far^0.95`、`ao_floor = 0.34`（零噪点、零黑泥）。
- **`G` 通道 = 顶灯软阴影（仅水平面）+ 天花板解析光晕**：
  - `direct_receive_objs` **仅限 `O2F_Meet_Floor` 与 `O2F_Meet_TableTop_*`**；
  - 灯源：`OverheadSoftSun`（`SUN`, `direction=(0.04, -0.12, -1.0)`, `angle_deg=16.0`, `128 spp` + OIDN），掠射截断 `unocc_l >= 0.12`，`dir_floor = 0.44`（对应 sRGB `0.69` 清透矩形桌影与椅影）；
  - 天花板 `O2F_Meet_Ceil` 使用 1-sample `POSITION`（`clamp_nonneg=False`）写入双灯解析高斯光晕 `0.70 + 0.30 * halo`，`indoor_ceil_lift = 1.55`。
- **`B` 通道 = 窗洞天光进深图（`NorthWindowPortal`）**：
  - 0-bounce 矩形面光 `64 spp` + OIDN，97 分位归一化 + `pow(..., 0.85)`；实时乘室外天空色，无窗房间自然为 0。

### 3.2 会议室两张成品烘焙图与静态审计基线
- 建筑主图：[assets/textures/ao_meet_00623.png](file:///d:/DeepSeek-Workspaces/default-workspace/projects/shinycolors/output/seiseki_283_world/assets/textures/ao_meet_00623.png)（`2048×2048`，覆盖墙/地/顶/隔断/桌面/桌柱）
- 英雄家具图：[assets/textures/ao_meet_00623_props.png](file:///d:/DeepSeek-Workspaces/default-workspace/projects/shinycolors/output/seiseki_283_world/assets/textures/ao_meet_00623_props.png)（`2048×2048`，`area_lights=None` 零噪点；已剥离极碎薄页网格 `CubeBinders` / `FileRacks` / `CabLouver_Details`，消除紫红碎岛；结束时务必将 `rt_room_id` 恢复为 `'meet_00623'`）
- **最近一次红线审计（2026-11-24 02:58 实测全绿）**：
  - `prepare_node3_manifest.py`：`budget_status=PASS`, `tris=273533`, `mats=267`, `tex_mb=72.5`, `missing_uv0=0`, `tod_groups=7`, `portals=6`
  - `scan_3d_defects.py`：`remaining_0610=0`, `bad_glass=0`, `missing_tex=0`, `spawns_bad=[]`, `tree_intrusions=0`, `new_room_overlaps=0`

---

## 4. 实时二次元着色器（`w283_indoor_anime_v5`，[world_streamer.js](file:///d:/DeepSeek-Workspaces/default-workspace/projects/shinycolors/output/seiseki_283_world/app/js/world_streamer.js) & [walk.html](file:///d:/DeepSeek-Workspaces/default-workspace/projects/shinycolors/output/seiseki_283_world/app/walk.html)）

1. **Three.js r160 曝光标定（`scaleFactor = 1` + `BRDF_Lambert = 1/π`）**：
   - `day`：`keyE=1.32, winE=0.34, hemiE=1.24, winPortalInt=0.48, sunInE=0.42, lampScale=1.0`
   - `dusk`：`keyE=1.04, winE=0.32, hemiE=0.98, winPortalInt=0.72, sunInE=2.55, lampScale=0.68`
   - `night`：`keyE=1.40, winE=0.00, hemiE=1.38, winPortalInt=0.02, sunInE=0.00, lampScale=1.0`
2. **核心防黑融合公式（替换 `lights_fragment_begin` & `aomap_fragment`）**：
   - 阴影方向光 `sun`（`UNROLLED_LOOP_INDEX < NUM_DIR_LIGHT_SHADOWS`）仅吃实时 ShadowMap + 轻度 `occAO`（weight `0.42`），**不受 `uLampScale` 和 `occLamp` 衰减**，确保黄昏关/压顶灯时夕阳窗光斑依然 100% 明亮；
   - 室内光与半球光使用无放大的柔和取暗：`w283Combined = min(occAO, occLamp) * mix(1.0, max(occAO, occLamp), 0.32)`，暗部色偏中性微冷 `[0.96, 0.98, 1.03]`；
   - `O2F_Meet_Blinds3D_Slats` 接入 `patchIndoorAnimeMaterial`，并按昼/昏/夜动态切换银灰基色与柔和背光自发光（昼 `0xb6c0ca / 0.24`、昏 `0xc6a68c / 0.26`、夜 `0x7c8694 / 0.03`）；
   - `SCSPInt_*`（`0010`）夜晚染色与人物室内夜间探针均已回调为纯白 `0xffffff` / `[1, 1, 1]`，彻底消除夜晚偏黄。

---

## 5. 给另一会话（2F 办公室重新建模 & 后续房间复用）的 4 条硬规范

后续重建模 `2F 主事务所` 以及推进 `3F 社长室 (0130)`、`3F 主仓库 (00109)`、`1F 副仓库 (00329)` 时，直接复用本套管线即可一键出同等质感与全时段动态光影，只需遵守：
1. **贴图彻底去影（Delight Albedo）**：UV0 只保留纯净高饱和固有色与木纹/布纹色差，不画死家具底影与窗光斑；
2. **真实开窗洞 + 玻璃与窗框分网**：外墙保持厚度（≥18cm）并真实镂空，玻璃 `castShadow=false`、窗框 `castShadow=true`；
3. **UV1 资产分级打包**：大中件建筑与大家具进干净 `2048` UV1；极碎薄页/细百叶/细树叶小件不进 UV1 图集、不投射实时太阳影；
4. **家具严密贴地（0–2mm 缝）**：确保 `0.14m` 近距 AO 与 `16°` 顶灯柔影自然咬合。

---

## 6. 【明日待办】已调研完备、等待用户拍板的扩展光效清单（均为纯前端 JS，免重烘！）

已逐张盘点 `references/enza_bg_by_place/01_283事务所/03_2F主事务所客厅与办公区` 全部 18 张官方原图，待用户从以下 3 档中拍板后再动手：

- **档位 1 — 💡 室内开关灯（3 时段 × 开/关 = 6 态 + 街角窗灯联动）**：
  - ☀️ 晴天：开灯（`00001`） / 关灯（纯窗光 + 实时太阳自然采光）；
  - 🌇 黄昏：开灯（**`01127.jpg`** 亮暖室内） / 关灯（**`00070.jpg` / `00467.jpg`** 深暗夕阳灌窗强对比）；
  - 🌙 夜晚：开灯（**`00002.jpg`**） / 关灯（**`00060.jpg` / `00903.jpg`** 深夜冷靛蓝窗微光）；
  - 街角外观联动：夜晚关灯同步熄灭 2F 外立面窗灯（还原 **`00319 ↔ 00320`**）。
- **档位 2 — 扩展天气/天象光效（在档位 1 基础上增加）**：
  - 🌧️ **阴雨 / 阴天**（`00034.jpg` / `01144.jpg`）：关 `sun` 直射斑 + 冷灰白 `B 通道` 天光 + 支持开关灯；
  - 🟣 **紫红晚霞**（`00083.jpg`）：洋红靛紫暮色天空 + 淡紫粉窗洞天光；
  - 🌕 **满月月光斜射**（`00273.jpg`）：夜晚关灯下复用紧缩视锥 `sun` 投射低角度冷银/微暖月光与月影。
- **档位 3 — 📺 深夜屏幕局部微光（`00472.jpg`）**：
  - 夜晚关灯时点亮电视/笔记本屏幕自发光 + 1 盏恒定宏无影 `PointLight`（平时强度 0，开启时 `~0.6`，零重编译），照亮屏幕前方小片桌面/地板。
- **说明**：以上全套物理分层效果在 `2F 会议室` 与未来所有重建模房间中 100% 真实生效；旧版 Unlit `SCSPInt_0010` 暂以全局调色/压暗近似模拟，待办公室重建模接入后无缝升级。
