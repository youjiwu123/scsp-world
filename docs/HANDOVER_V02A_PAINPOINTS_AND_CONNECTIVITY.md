# 283 World `v0.2-A` 下一阶段施工交接单（核心体验痛点全清 & 全楼连通前置）

> **交接时间**：2026-12-01  
> **基准版本**：`v0.1.5`（Git 公开仓 `master` & tag `v0.1.5` = `c70a16a`，`808` 文件 / `13.06 MB`，零违规资产 / 零私人路径）  
> **目标引擎**：Unity `6000.1.16f1`（URP Gamma 管线，已锁死不迁 UE）  
> **强约束提醒**：新对话必须严格遵守工作区铁律——**零抢跑**（讨论/审图未获明确允许不动手）、**先列瑕疵后列完成**、**说人话**、**交付截图全部亲自 `read_file` 肉眼核验**、**严禁硬编码私人盘符路径**（本机开发路径走已忽略的 `unity_283/gamepack_config.json` 或环境变量）。

---

## 一、当前已封板基线（`v0.1.5`）与待补收尾项

1. **已发布与打包现状**：
   - 公开 Git 仓：`https://github.com/youjiwu123/scsp-world`（仅源码/着色器/场景/文档，历史与旧标签已清空，仅存 `master` 与 `v0.1.5`）。
   - 对外双包已就绪并完成 CRC 校验（位于本地发布目录 `283_World_Release`）：
     - 客户端本体：`283_World_v0.1.5_本体.zip`（`115.2 MB`，挂 GitHub Releases `v0.1.5`）
     - 统一全量资源包：`283_World_v0.1.5_全量资源包.zip`（`5.58 GB`，顶层含 `AssetCache/` + `Assets/`，玩家与开发者共用同 1 个网盘链接）
   - 本地工作区已清理 `6.70 GB` 历史审片与冗余备份；`blender/scenes/` 保留 4 个终版 `.blend`（`gate2_ext_283.blend`、`gate2_meet_stream_2f.blend`、`gate2_store_3f.blend`、`gate2_store_1f.blend`）。
2. **网盘与 Release 状态**：
   - `README.md` 已回填百度网盘分享链接（含本体 + 统一全量资源包，提取码 `scsp`）；请确认 GitHub Release `v0.1.5` 正文也已同步填入同一网盘链接并点击发布。

---

## 二、本阶段（`v0.2-A`）主攻任务：5 项实机痛点全清（严格按顺序，每步停闸验收）

> **原则**：先用 5 个独立小步把玩家实机最影响手感的 5 个痛点修干净，每步完成后用 Unity PlayMode 实机截图验收并停闸，确认过关再进下一步。

### Step 1：根治「移动时灯光闪烁」
- **已查明根因**：
  1. 当前 URP 配置（`unity_283/Assets/Settings/PC_RPAsset.asset` & `PC_Renderer.asset`）走传统 Forward 路径，`m_AdditionalLightsPerObjectLimit = 4`。外立面大墙面/地面周边存在超过 4 盏实时附加灯（窗灯、路灯、门廊灯），相机或角色移动时每帧重排最近 4 盏灯，导致第 4/5 盏灯反复顶替闪烁。
  2. `unity_283/Assets/_PRISM/GamePack/Runtime/World/PrismWorldEnvironmentController.cs` 的 `SyncCharacterLocationLighting()` 在门框/室内外边缘切补光与遮挡时缺少时间平滑过渡（瞬变）。
- **施工要点**：
  1. 在 `PC_Renderer.asset` / `Mobile_Renderer.asset` 将渲染路径切换为 **`Forward+`**（Unity 6 URP 原生支持，彻底解除单物体 4 盏实时灯上限），同步核查 `PC_RPAsset.asset` 阴影级联稳定参数与 Shadow Distance，压住细树叶/栏杆移动时的阴影抖动。
  2. 给 `PrismWorldEnvironmentController.cs` 中的人物室内外亮度、室外近灯补光系数加上约 `0.25s` 平滑缓动（`Lerp`），禁止单帧跳变；验证开启 `Forward+` 后，原有 `0010` 室内、角色自阴影、五态光影（白昼/黄昏/夜亮/夜灭/舞台）与透明底拍照均无回归异常。
- **停闸验收标准**：夜亮/夜灭/白昼在 2F 走廊、1F 街角连续走动与转镜头的多帧连拍无墙面跳闪、无人物突然明暗跳变。

### Step 2：修复「模型单面可见 / 另一面透明」
- **已查明根因**：
  1. 角色着色器（`Assets/_PRISM/Shaders/PRISM_CharacterOutline.shader`、`PRISM_Hair.shader`、`PRISM_CharacterUnlit.shader` 等）默认 `_Cull = 2`（背面剔除），且部分主色渲染通道写死了 `Cull Back`，导致原游戏本应双面显示的裙摆内侧、披风背面、发带/荷叶边从背面看透明。
  2. `Ext283_v42` 中部分薄片构件（雨棚、树叶、窗帘、护栏薄片等）若未设双面也会单面透视。
- **施工要点**：
  1. **角色侧**：核查 `PrismRuntimeCharacterAssembler*.cs` 与 `materials_map.json` 中的原厂 `cullMode` 字段；将角色着色器中写死 `Cull Back` 的**主色/高光通道**改为尊重 `[_Cull]`，对双面材质透传 `_Cull = 0`（**严禁破坏 `Cull Front` 描边通道与 Stencil 深度预写通道**，防止描边糊脸或 Z-fighting）。
  2. **建筑/道具侧**：梳理 `Ext283_v42` 中所有应两面可见的薄片材质（雨棚、树叶、围栏、窗帘等）改为双面或补厚度；**保持官方 `0010` 室内外墙壳体单面特性不变**（防止相机拉出墙外时被挡镜头）。
- **停闸验收标准**：选取典型长裙、披风、双马尾发带服装从背面与低角度实拍对比图，确认背面不透明且描边干净；外立面薄片两面正常可见。

### Step 3：实现「`Tab` 一键切换：操纵小偶像漫游 ↔ 自由摄影机」
- **已查明底座**：
  - 全员官方待机/走路/跑步/转身动作索引 `freeRoamClips`（`waitByMotionType / walkByMotionType / runByMotionType / turnByMotionType / sitwaitByMotionType`）**已在 `PrismCatalogStore.cs` 与 `PrismRuntimePoseAndFaceController.cs` 中接好**，无需从零找动作。
- **施工要点**：
  1. 为当前出场的 `PrismRuntimeActor` 增加可控漫游移动模块（`CharacterController` 或等价胶囊碰撞移动），支持 `WASD` 按镜头朝向平滑转向移动、`Shift` 小跑、台阶/地面贴合与建筑防穿墙碰撞；根据实际水平移动速度自动在 `Wait / Walk / Run` 动作间平滑过渡，避免滑步。
  2. 在 `PrismCameraController.cs` + `PrismWorldSession.cs` + `PrismWorldUiController.cs` 中新增 **`Tab` 键双模式切换**：
     - **偶像漫游态**：第三人称可旋转跟随相机（带球体防穿墙回拉）+ 靠近可坐点弹出按 `F` 坐下提示；
     - **制作人自由摄影机态**：完整保留现有自由飞行与构图手感；
     - 屏幕角落显示简洁低干扰的当前模式小徽标（并在 `H` 纯净视角下自动隐藏）。
- **停闸验收标准**：分别用矮个子（~145cm）和高个子（~170cm）偶像从 2F 走到阳台与 1F 街角实测行走/跑步/转身，脚底贴地不滑步、不卡墙、不穿地、相机不穿墙。

### Step 4：修复「默认待机穿模 + 沙发/座椅按身高自动对齐坐姿」
- **已查明根因**：
  - 28 名偶像身高跨度 `142cm`~`175cm`，且不同坐姿动画（`sitwait` / `admot`）骨盆偏移不同，固定坐标落座会导致矮个子陷进坐垫、高个子悬空。
  - 默认待机动作未区分厚蓬裙/长外套，部分手臂贴身待机容易插进裙摆。
- **施工要点**：
  1. **座椅自适应吸附**：在 `PrismWorldLocationRegistry.cs` 中为所有沙发、办公椅、露台座椅标定统一结构数据（`seatSurfaceY` 坐垫顶面世界高度、`seatForward` 朝向、`frontEdgeOffset` 沙发前沿距离）；落座时在动画首帧/稳定帧采样角色 `HumanBodyBones.Hips` 与双脚踝（`LeftFoot`/`RightFoot`）的世界坐标，自动解算根节点 `Y` 与前后偏移，确保不同身高均能臀部贴齐坐垫面、小腿不穿入沙发前沿。
  2. **默认待机安全分级**：整理默认待机池，过滤手部紧贴躯干易穿蓬裙的动作；结合服装标签/宽度信息，对蓬裙与长外套优先选出手臂微外展的安全待机。
- **停闸验收标准**：用最矮（如桃子/果穗/小糸）与最高（如美琴/夏叶/爱依）偶像分别穿常服与大蓬裙测试默认站姿 + 坐 2F 沙发，4 组同机位近景实拍全部通过。

### Step 5：楼下街角 & 走廊「去方盒子化」（低成本高质感）
- **已查明根因**：近人视距（1~2m）下墙面与走廊过于平直、缺乏近景生活杂物与建筑交界收边。
- **施工要点**：
  1. **优先复用官方高精二次元道具（零违和）**：检索本地 `_index/scene_props_ob_prop.txt` 与 `_index/scene_props_bgmodel.txt` 中的官方 `ob_*` / `bgmodel_*` 道具，挑选并布置一批贴近生活的街角与走廊物件（自贩机、空调外机与管槽、自行车、灭火器箱、电表箱、告示板、店铺立牌、花盆、门垫、井盖等）。
  2. **建筑近景破平直**：在 1F 门廊、2F/3F 走廊墙脚与转角补踢脚线凹凸、墙面分格缝与门套进深收边。
  3. 同步确保新增物件参与 Step 3 漫游碰撞（不挡通行主路，不穿墙）。
- **停闸验收标准**：切至 Step 3 小偶像漫游视角，在 1F 街角、1F 门廊、2F 走廊以 1.5~2m 人眼视距拍摄多角度验收图，对比 `v0.1.5` 明显消除“塑料方块感”。

---

## 三、`v0.2-A` 之后的衔接路线（先备忘，本阶段切勿跨步偷跑）

1. **`v0.2-B`（全楼连通骨架 + 已有 3 间室内 Unity 同屏裁决）**：
   - 拼通 `0551` 1F→2F→3F→RF 四层楼梯井 + `2F 沉降玄关` + 1F/3F 公区走廊与门洞；
   - 将 Blender 已封板且实测 `Dual BVH = 0` 的 3 间室内（`gate2_meet_stream_2f.blend`、`gate2_store_1f.blend`、`gate2_store_3f.blend`）导入 Unity，直接从官方 `0010` 推门走入同屏盲测（注意隐藏 `P2.1` 北/东与 `store_3f` 东/南重复外墙外皮）——**画风/质感跟 `0010` 有落差就局部重做贴图或重做单间，绝不妥协**。
2. **`v0.2-C`（核心缺口房间逐间新建）**：
   - 按一房一新窗严格门禁新建 `3F 练舞室 (dance_3f)`（参考 `docs/step0/step0_dance3f.md`）→ `3F 社长室 (0130)`（参考 `docs/step0/step0_pres3f.md`）；其余预留房先用实体木门封口。
3. **`v0.3`（多人同屏合照 + P3 活体化）**：
   - 在走通全楼与角色漫游底座上，扩展 2~5 人同屏合照、一键召组合与 P3 日常活体互动。

---

## 四、模型分工建议（省额度，把好钢用在刀刃上）

- **Step 1（Forward+ 灭闪烁）& Step 2（双面材质）**：常规施工用 **Astra**，若遇复杂 URP 阴影/Stencil 通道冲突再切 **Opus**；
- **Step 3（小偶像漫游碰撞）& Step 4（跨身高骨骼自动坐姿吸附）**：涉及 3D 骨骼空间解算与物理碰撞防卡死，优先 **Opus** 一次写稳；
- **Step 5（街角/走廊摆景去方盒子）**：**Astra** 施工 + **AI Studio** 零额度冷血挑刺审图；
- **发版策略**：Step 1~4 只需给老玩家发 `115 MB` 本体更新包；Step 5 若新增了官方小道具进 `unity_283/Assets/`，另打一个小体积增量补丁覆盖即可，无需重传 `5.58 GB` 全量包。

---

## 五、新对话直接复制即用的开场指令

```text
请先只读 D:\283_World\docs\HANDOVER_V02A_PAINPOINTS_AND_CONNECTIVITY.md，严格遵守 AGENTS.md 铁律（零抢跑、说人话、先列瑕疵后列完成、每步停闸验收）。
先不要修改任何文件，请先核查 Step 1（URP 切 Forward+ 根治移动灯光闪烁 + 人物进出补光平滑缓动）涉及的 PC_Renderer.asset、PC_RPAsset.asset 与 PrismWorldEnvironmentController.cs 当前参数，给我出简明的改动方案，我确认后再开始 Step 1。
```
