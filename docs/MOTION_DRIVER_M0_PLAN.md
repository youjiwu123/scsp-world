# 283 World 动作驱动系统：M0 引擎最小实测探针方案与修订版 M0→M6 路线图

- **编写日期**：2026-11-29
- **作业红线核验**：100% 只读扫描 `D:\283_World\unity_283\Assets\`、`D:\283_World\tools\prism_drama_compiler\` 与 `D:\283_World\docs\drama_catalog_v1\`；未启动 `Unity.exe`，未修改任何 C#、Python 或工程文件。
- **核心前提（5 项硬纠偏已全部吸收）**：
  1. **M0 探针前置**：先在 Unity 6 真跑通最小竖直探针并拿到实拍与遥测数据，再冻结 M1 Schema；
  2. **零平行轮子**：全面承接并扩展现有 `PrismDramaCharacterRig` / `PrismDirectorRuntime` / `PrismClothAndColliderDriver` / `PrismExpressionAndMouthDriver` 与 `tools/prism_drama_compiler`；
  3. **桌面拿放道具对位方案**：明确对比并分层采用“以人定物 + 10~15 帧短时单臂 IK + 切镜/手持兜底”；
  4. **跨身高手部防穿模修正**：实测 148cm~175cm 骨架缩放差异，用掌长比例缩放解剖偏移 + 刚体半径定值 + `HandMask` 统一起始手型 + 逐指偏置；
  5. **一期锁死范围**：一期只做**离线确定性 60fps 剧情演出闭环**，保留现有可打断接口不动，实时自由互动状态机留到二期。

---

## §0 先列只读扫描发现的 4 个关键事实与坑点（实事求是）

在写 M0 探针前，对现有工程实测扫描发现了 **4 个直接影响方案成败的硬事实**：

1. **工程里已有完整可运行的 `DramaTimeline v2.0` 编译器与 Unity 播放器（绝不能重写一套！）**：
   - Python 侧已有 `D:\283_World\tools\prism_drama_compiler\`（`compile_drama.py` 72.8 KB、`validator.py` 22.4 KB、`catalog_loader.py` 10.4 KB、`prism_drama_script.schema.json` 及单测 `tests/`），已能把剧本编成 `planVersion: "2.0"` JSON。
   - Unity 侧已有 `PrismDramaCharacterRig.cs`（623 行）和 `PrismDirectorRuntime.cs`（698 行），以及 `PrismDramaStep4RunnerEditor.cs`（批处理 60fps 渲染 + G09/G12/G14 自动体检）。
   - **真正缺的只是把 v2.0 升级到支持“多遮罩层 + 坐姿裙摆附加轨 + 桌面道具/单臂 IK + 逐指防穿模偏置”**，而不是推倒重做。
2. **`admot_dress_sitwait*` 与 L1-B 布料物理存在已证实的逐帧覆盖冲突（M0 头号必测项）**：
   - 核查 [PrismPhotoStudioRig.cs](file:///D:/283_World/unity_283/Assets/_PRISM/Character/Runtime/PrismPhotoStudioRig.cs#L394-L461) 与 [PrismClothAndColliderDriver.cs](file:///D:/283_World/unity_283/Assets/_PRISM/Character/Runtime/PrismClothAndColliderDriver.cs#L314-L381) 发现两个硬机制：
     - `admot_dress_sitwait*` 的 36 条 Generic 裙摆曲线**相对 `Hips` 绑定**（不是相对 `DressRoot`），需要挂在 `Hips` 节点上的独立 `Animator`/`PlayableGraph` 采样；
     - `PrismClothAndColliderDriver` 在 `ResetToRestAndWarmup()` 和 `LateUpdate()`（`DefaultExecutionOrder(1050)`）里都会先用 `restLocalRotation` 重算并覆盖所有 `isSkirtGroup` 骨骼。在静态拍照里 `PrismPhotoStudioRig` 是通过“临时把裙摆组 `blendWeight` 置 0 → 跑完头发/领结预热 → 最后再叠 `admot_dress_sitwait*`”绕过的；但在 **60fps 连续动画**里，必须由 M0 实测确认**每帧“头发/领结继续物理飘动 + 坐姿裙摆组交由 `admot` 主导（或以 `admot` 为基准做限幅防穿腿）”** 能否连续 180 帧无跳变、无互相覆盖。
3. **极端矮/高角色实测纠正与手部骨骼两处陷阱**：
   - **身高口径实测纠偏**：扫描 `D:\283_World\unity_283\Assets\_PRISM\Generated\Characters\` 112 个已装配预制体确认，**小宫果穗（`09`）实为 163cm（根缩放 `1.05`）**；真正覆盖全员极端身高跨度的对照样本是：**最矮 `22` 福丸小糸（148cm，根缩放 `0.95`）vs 最高 `06` 白濑咲耶（175cm，根缩放 `1.12`）**，中间基准用 **`18` 黛冬优子（163cm，根缩放 `1.05`，且已有坐姿裙摆 `admot_dress_sitwait06_0021_18pl01`）**。
   - **实测手掌尺寸差 `+17.9%`**：SCSP 28 人共用同一套本地骨骼（本地 `RightHand → RightHandMiddle1 = 0.06277` 完全一致），差异来自累计世界缩放：`22` 小糸在 `RightHand` 处累计缩放为 **`0.855`**（世界掌长 **`5.367 cm`**），`18` 冬优子为 **`0.945`**（**`5.932 cm`**），`06` 咲耶为 **`1.008`**（**`6.328 cm`**）。
   - **两处极易踩雷的骨骼陷阱**：
     - **严禁直接 `prop.SetParent(RightHand)`**：否则小糸拿的马克杯会被缩水到 `0.855×`，咲耶拿的会膨胀到 `1.008×`！道具必须留在世界层级（保持 `worldScale = 1.0`），只同步世界位姿；
     - **无名指与小指不在 `RightHand` 一级子节点下**：实测 PRISM 手骨层级为 `RightHand → RightRing → RightHandRing1 / RightHandPinky1`（中间多一层 `RightRing` 掌骨），写逐指偏置必须通过 `Animator.GetBoneTransform(HumanBodyBones.*)` 获取 15 根指骨，绝不能按一级子节点硬找。
4. **`PrismDramaStep4RunnerEditor` 目前在离线逐帧步进中仅在切镜时调用 `TriggerClothSwayReset(30)`**：
   - `PrismClothAndColliderDriver.StepSimulation()` 当前是 `private`，仅在 PlayMode 的 `LateUpdate()` 自动跑；离线 EditMode 逐帧渲染时若想让头发/领结在非切镜帧也自然随动（而非冻结在热身帧），后续只需给 `PrismClothAndColliderDriver` 暴露一个极薄的公开单步方法（不改其任何内部物理算法与参数），这也在 M0 一并确认。

---

## §1 现有代码与底座资产复用清单（禁止重造平行轮子）

### 1.1 Unity 侧既有脚本盘点（`D:\283_World\unity_283\Assets\_PRISM\Character\`）

| 现有脚本 | 当前已验证能力 | 在新驱动体系中的定位 | 改造原则（最小侵入） |
|---|---|---|---|
| [PrismDramaCharacterRig.cs](file:///D:/283_World/unity_283/Assets/_PRISM/Character/Runtime/PrismDramaCharacterRig.cs) | `PlayableGraph` 单层 `AnimationMixerPlayable`（`ApplyFootIK` + Smoothstep 淡入淡出 + `hipsCurve` 根对齐）、`eyesFirst` 颈头 IK + 克隆材质 `_IrisUV`（禁转眼骨）、`ParentConstraint` 同步、G12 实时遥测、`InterruptToOut` | **唯一角色执行内核（核心复用并扩展）** | 把单层 `AnimationMixerPlayable` 升级为 `AnimationLayerMixerPlayable`（支持 Layer 0 底轨 + Layer 1..3 `AvatarMask` 叠加轨）；新增 `Hips` 级 `admot` 副图、逐指偏置、道具同步与短时单臂 IK 槽位；**保留全部既有公共接口兼容 Step4** |
| [PrismDirectorRuntime.cs](file:///D:/283_World/unity_283/Assets/_PRISM/Character/Runtime/PrismDirectorRuntime.cs) | 加载 `DramaTimeline v2.0` JSON，驱动 `bodyEvents` / `faceEvents` / `faceactEvents` / `lipEvents`（含 `audioAligned` + `offsetFrame` + dB）/ `lookAtEvents` / `cameraEvents` / `blinkPolicy` | **唯一剧情时间轴导演器（核心复用并扩展）** | 在 `planVersion` 向后兼容扩出 `2.1`（或 `3.0`），增加 `overlayEvents` / `dressAdditiveEvents` / `propEvents` / `fingerOffsetEvents` / `armIkEvents` 分发；**一期只打磨 `StepTimelineFrame`，保留既有 `SendLive*` 接口冻结不动** |
| [PrismClothAndColliderDriver.cs](file:///D:/283_World/unity_283/Assets/_PRISM/Character/Runtime/PrismClothAndColliderDriver.cs) | L1-B 官方布料与胶囊体碰撞求解器（`MagicaBoneCloth` / `PrismSwayString` / `SkirtConstraint` / `ResetToRestAndWarmup`） | **唯一二级链物理驱动（严格复用，严禁重写）** | 零修改其求解公式；仅加 2 个轻量控制钩子：① 按 `isSkirtGroup` 静音开关（坐姿 `admot` 接管期间不覆盖裙摆）；② 公开 `StepOfflineFrame(dt)` 供离线 60fps 逐帧渲染调用 |
| [PrismExpressionAndMouthDriver.cs](file:///D:/283_World/unity_283/Assets/_PRISM/Character/Runtime/PrismExpressionAndMouthDriver.cs) | 5 通道独立表情/嘴型/自动眨眼抑制/`ApplyTwistBones()` | **100% 原样复用** | 零改动 |
| [PrismPhotoStudioRig.cs](file:///D:/283_World/unity_283/Assets/_PRISM/Character/Runtime/PrismPhotoStudioRig.cs) | L1-C 摄影棚 4-Slot 实测样板（已验证 `AnimationLayerMixerPlayable` + `AvatarMask`、`Hips` 相对 `admot_dress_sitwait*`、解析 2-Bone 腿部 IK、家具狭相碰撞） | **保持摄影棚独立运行 + 抽取 3 项成熟算法复用** | 不破坏现有摄影棚功能；把其已验证的 `Hips` `admot` 采样模式与 2-Bone 解析 IK 数学复用到 `PrismDramaCharacterRig` |
| [DramaCameraMicroMove.cs](file:///D:/283_World/unity_283/Assets/_PRISM/Character/Runtime/DramaCameraMicroMove.cs) & [PrismCharacterGlobalManager.cs](file:///D:/283_World/unity_283/Assets/_PRISM/Character/Runtime/PrismCharacterGlobalManager.cs) | 镜头微推拉/切镜 `swayReset`、全局灯光/轮廓/Tessellation 管理 | **100% 原样复用** | 零改动 |
| [PrismCharacterAssemblerEditor.cs](file:///D:/283_World/unity_283/Assets/_PRISM/Character/Editor/PrismCharacterAssemblerEditor.cs) & [PrismDramaCatalogExporter.cs](file:///D:/283_World/unity_283/Assets/_PRISM/Character/Editor/PrismDramaCatalogExporter.cs) & [PrismDramaStep4RunnerEditor.cs](file:///D:/283_World/unity_283/Assets/_PRISM/Character/Editor/PrismDramaStep4RunnerEditor.cs) | 角色装配唯一入口、动作/场景/眼部抽帧编目、Step 4 批处理 60fps 渲染与 G09/G12/G14 验收 | **直接复用/增量扩展** | M0 新增独立最小探针 `PrismMotionM0ProbeEditor.cs`（参考 Step4 的场景打开、安全释放与截图结构，零改动旧 Runner）；M2 增量扩展 `PrismDramaCatalogExporter` 批量抽帧 |

### 1.2 Python 与目录资产底座（`D:\283_World\tools\prism_drama_compiler\` & `D:\283_World\docs\`）

- **直接承接的现有编译器底座**：`compile_drama.py`（72.8 KB）、`validator.py`（22.4 KB）、`catalog_loader.py`（10.4 KB）、`prism_drama_script.schema.json`、`tests/test_compiler_gates.py`、`tests/test_timeline_v2.py`。后续 M1/M4 直接在其之上向后兼容迭代，不另建平行编译器目录。
- **直接复用的目录数据源**：
  - 既有 Unity 实测目录：`actions_v1.catalog.json`（45 片段）、`face_and_rig_v1.catalog.json`、`scene_office_0001_0101.catalog.json`（114 障碍物与锚点）、`photo_poses_v1.catalog.json`（已含 `admotDressSitwaitByDressTag` 122 条索引）；
  - 本轮全库离线盘点底座：`D:\283_World\docs\drama_catalog_v1\motion_driver_full_audit\` 全部 5 份 JSON（`01`~`05`）。

---

## §2 M0 引擎最小竖直探针设计方案（先真跑、后定 Schema）

### 2.1 M0 的核心使命（大白话）
在写任何正式 Schema 和大规模编译器代码之前，用 **1 个极简独立 Unity Editor 批处理探针脚本（`PrismMotionM0ProbeEditor.cs`）**，在现有的 283 事务所基准场景（`Fuyuko18AKZN_Office0010.unity`）里，直接跑通 **180 帧（3 秒 @ 60fps）的“最苛刻全栈同框测试”**，亲眼验证所有层叠在一起不会互相打架、覆盖或穿模。

### 2.2 探针测试阵容与剧本（3 名实测角色对照）

| 测试组 | 选用已装配预制体（本地已有，无需重装） | 身高与实测右掌长 | 测试重点 |
|---|---|---|---|
| **主测试（全栈 7 层同框）** | `18` 黛冬优子（`m_dress_0021_18pl01_00_m_hair_18_001_00000.prefab`） | 163cm / `5.932 cm`（`0.945×`） | **坐姿沙发** `chara_initial_sitwait06_lp` + **坐姿裙摆** `admot_dress_sitwait06_0021_18pl01` + **头发/领结 L1-B 物理** + **`RightShoulder.mask`** 叠 `chara_initial_drinkr_01_in/lp/out` + **`RightHand.mask`** 叠 `chara_initial_takeb_far_lp` + **逐指偏置** + **马克杯 `ob_10600_mugcup` 桌面拿起/喝/放回** + **`_IrisUV` 看镜头** + **微笑+口型** |
| **极矮对照（手掌缩放验证）** | `22` 福丸小糸（`m_dress_0678_22ncns_00_m_hair_22_003_00000_67800.prefab`） | **148cm** / **`5.367 cm`**（`0.855×`） | 同一套 `Grip_Mug_R` 预设，对比“写死 `localPos`” vs “掌长缩放公式”的手指贴杯身效果（近景特写对比图） |
| **极高对照（手掌缩放验证）** | `06` 白濑咲耶（`m_dress_0133_06nbbr_00_m_hair_06_001_00000_2013300.prefab`） | **175cm** / **`6.328 cm`**（`1.008×`） | 同上，验证全员 27cm 身高跨度、+17.9% 掌长差下，不改单个角度参数是否都能贴杯不穿模 |

### 2.3 M0 必须验证的 6 步单帧固定管线顺序（待探针实证定型）

每步 60Hz 逻辑帧按严格顺序执行，检查相邻步骤是否存在“后一步把前一步冲掉”：
1. **Step 1 — 主 `PlayableGraph`（`AnimationLayerMixerPlayable`）**：
   - `Layer 0`：全身底轨 `chara_initial_sitwait06_lp`（`ApplyFootIK=true`）；
   - `Layer 1`：`RightShoulder.mask` 叠加 `chara_initial_drinkr_01_*`（带 15 帧平滑权重淡入淡出）；
   - `Layer 2`：`RightHand.mask` 叠加 `chara_initial_takeb_far_lp`（统一抓握基础手型，屏蔽原动画各异手指姿势）；
   - `graph.Evaluate(0f)`。
2. **Step 2 — 短窗口单臂 IK（仅桌面触碰前后 10~15 帧生效，见 §3）**：
   - 解析 2-Bone Arm IK（`RightUpperArm → RightLowerArm → RightHand`）在触碰窗口内按 Smoothstep 权重 `0 → 1 → 0` 把手掌平滑拉向桌上杯子的拾取点，保证杯子离开/落回桌面瞬间**零隔空瞬移**。
3. **Step 3 — 逐指防穿模偏置（`FingersTransformRotationOffset`）**：
   - 在 `PlayableGraph` 与 Arm IK 之后，通过 `Animator.GetBoneTransform(HumanBodyBones.*)` 对右手 5 指 × 3 节（含 `RightRing` 子树下的无名指/小指）按当帧握持权重叠加局部欧拉旋转偏置。
4. **Step 4 — 道具世界位姿同步（不改父物体、不缩放道具）**：
   - 拾取前/放回后：杯子锁定桌面世界锚点；
   - 手持期间：杯子保持 `worldScale = (1,1,1)`，用 §4 的“掌长缩放解剖偏移 + 刚体半径定值”公式同步到 `RightHand` 世界坐标与旋转。
5. **Step 5 — 视线、表情、口型与 TwistBones**：
   - 复用 `PrismDramaCharacterRig.StepLookAtAndNeck()`（`Neck 35% + Head 65%` + `_IrisUV`，锁死 `EYE_L/R` 零骨转）+ `PrismExpressionAndMouthDriver.StepDriver()` + `ApplyTwistBones()` + 头部 `ParentConstraint` 同步。
6. **Step 6 — 二级链物理与坐姿裙摆 `admot` 协同（关键冲突实测点！）**：
   - `PrismClothAndColliderDriver` 暂停 `isSkirtGroup`（`blendWeight=0`），对**头发、刘海、领结/丝带**正常执行单帧 60Hz 物理步进；
   - 随后通过持久化的 `Hips` 级副 `PlayableGraph` 评估 `admot_dress_sitwait06_0021_18pl01`（注意：验证是否需要短暂禁用根 `Animator` 或直接共存，以及连续 180 帧是否无 GC 抖动、无恢复默认姿态闪回！）。

---

## §3 桌面拿放道具的世界空间对位方案（正面对比与一期定案）

官方持物动画（如 `chara_initial_drinkr_01_in/out`）的手掌轨迹是按官方默认茶几高度写死的；换成 283 事务所茶几或不同身高角色坐沙发，动画伸手最低点与桌上杯子往往差 `5~20 cm`。如果到第 50 帧硬切 `ParentConstraint`，画面就会出现**“杯子自己从桌上凭空瞬移飞进手里”**的严重穿帮。

### 3.1 三种对位策略正面对比

| 方案 | 原理（大白话） | 优点 | 缺点 / 风险 |
|---|---|---|---|
| **① 以人定物固定锚点** | 离线采样出该角色在当前座位播 `drinkr_01_in` 最低接触帧的手掌世界位置，直接把杯子摆到这个点上 | **0 IK 失真**、手臂动作 100% 原汁原味、零计算开销 | 仅适合单人固定座位且桌面够宽的场景；如果换角色（矮 15cm）或者桌面本来就固定了咖啡杯位置，不能总把杯子跟着人瞬移 |
| **② 触碰前后 10~15 帧短时单臂 IK** | 杯子老老实实摆在真实桌面锚点；在“手伸向杯子前 12 帧 → 抓起后 12 帧”（以及放回前 12 帧 → 放回后 12 帧）叠加极轻量的解析 2-Bone Arm IK（限最大修正距离 `≤ 18 cm`），把 `RightHand` 精准吸到杯把位置再松开回原动画 | **杯子 0 瞬移**、兼容任意真实桌高和不同身高角色、算法复用现有 `SolveTwoBoneLegIK` 不到 50 行代码 | 若杯子离手太远（`> 20 cm`）或超出臂展，强拉会导致手肘反折、肩膀拉脱或身体前倾不够自然 |
| **③ 切镜 / 手持入镜兜底** | 起手就处于手持态，或利用切特写镜头（如切对面听者反打 20 帧）跳过拿放瞬间 | **100% 绝对零穿帮**，影视动画最常用的低成本神招 | 不能覆盖“全景一镜到底看角色从桌上端杯”的导演需求 |

### 3.2 一期明确落地的三层分级规则（编译器自动判定，不靠猜）

1. **优先默认（距离 `≤ 3 cm`）→ 走方案 ①（纯锚点对齐 / 零 IK）**：若是道具初始摆放可微调（如茶几空位），编译器优先把杯子放于角色接触点±3cm 内的合法桌面区，完全不动手臂原动画。
2. **标准桌面拾取（桌面位置固定且手-杯偏差 `3 cm ~ 18 cm`）→ 走方案 ②（12 帧短时单臂 2-Bone IK）**：
   - 在接触帧 `f_contact` 前后各 `12 帧`（Smoothstep 钟形权重 `0→1→0`）开启单臂解析 IK，并锁死肘部极向量（朝角色外后下方，防肘部内翻/穿胸）与上臂最大伸展率 `≤ 96%`（防绷直锁死）；
   - 同时保留极简前倾补偿接口（若偏差 `12~18 cm`，允许 `Spine/Chest` 微前倾 `≤ 8°` 分担）。
3. **超限硬拦截（手-杯偏差 `> 18 cm` 或超出臂展 96%）→ 编译器自动亮红灯 / 建议降级方案 ③**：
   - 编译器绝不硬拉脱臼手臂！直接报错 `PROP_OUT_OF_REACH` 并给出修复建议：要么移近座位/桌面锚点，要么切换为“手持入镜 / 切镜拿取”。

---

## §4 跨身高（148cm~175cm）手掌缩放与手部防穿模设计

针对“手型预设标一次、28 人不能无脑写死 `localPos`”的硬纠偏，结合实测的 `22` 小糸（`0.855×`）与 `06` 咲耶（`1.008×`）骨骼数据，定出如下 **4 条硬规则**：

1. **道具绝对禁止做 `RightHand` 子节点**：
   - 道具始终挂在场景根下保持 `localScale = (1, 1, 1)`，每帧由驱动器计算目标世界位姿直接赋值（避免杯子/手机随角色缩放忽大忽小）。
2. **先用 `RightHand/LeftHand/BothHands.mask` 统一基础手型，再叠逐指偏置**：
   - 原因：如果不同底轨动画本身手指一个张大、一个半握，单靠相对旋转偏置（Additive Euler Offset）会出现结果不一致；
   - 解法：凡持物窗口，先在 `Layer 2` 挂 `RightHand.mask` 播放统一基准手型剪辑（如 `chara_initial_takeb_far_lp` 或 `motion01_angry_loop`）把五指拉到确定起点，再叠加 `FingersTransformRotationOffset` 局部偏置贴合道具表面。
3. **把道具手心偏移拆成“随掌长缩放项 + 刚体半径定值项”**：
   - 离线以基准角色（`18` 冬优子，世界掌长 $L_{\text{ref}} = \|P_{\text{MiddleProx}} - P_{\text{Hand}}\| = 0.05932\text{ m}$）标定某道具（如马克杯）：
     - 解剖手心基准点 $\mathbf{p}_{\text{palm}}$（在 `RightHand` 去缩放纯旋转坐标系下的米制坐标，决定“握在手掌前中后哪个位置”）；
     - 道具刚体半径补偿 $\mathbf{p}_{\text{prop}}$（沿掌心法向推开杯把/手机半厚度，单位米，**是道具物理尺寸，不随人缩放**）。
   - 运行时对任意偶像（实测世界掌长 $L_{\text{actor}}$，缩放比 $s = L_{\text{actor}} / L_{\text{ref}}$，范围约 `0.905 ~ 1.067`）：
     $$\mathbf{P}_{\text{prop\_world}} = \mathbf{P}_{\text{Hand}} + \mathbf{R}_{\text{Hand}} \cdot \left( s \cdot \mathbf{p}_{\text{palm}} + \mathbf{p}_{\text{prop}} \right)$$
   - 这样矮个子小糸手掌小 `9.5%`，杯子会贴着她较短的手心往手腕方向收近约 `5.5 mm`，同时杯把半径不被误压缩，手指弯下来刚好环抱杯把而不是戳进杯壁。
4. **15 根指骨统一经 `HumanBodyBones` 获取**：
   - 规避 PRISM 中间掌骨 `RightRing` / `LeftRing` 层级陷阱；M0 探针直接输出小糸（148cm）、冬优子（163cm）、咲耶（175cm）三人的手掌世界长与杯身特写对比图，实证该公式是否覆盖全部 28 人，若极端个体仍需微调，再决定 Schema 是否增加可选的 `fingerCurlScale` 系数。

---

## §5 修订版 M0 → M6 落地路线图（一期锁死离线确定性剧情闭环）

> **范围硬边界**：一期（M0~M6）**只死磕“自然语言/剧本 → Python 确定性编译器 → 60fps 离线驱动 JSON → Unity 6 稳定演出”闭环**。现有 `PrismDramaCharacterRig.InterruptToOut` 与 `PrismDirectorRuntime.SendLive*` 可打断接口保持不动（作为预留钩子），**二期再在外层封装实时自由互动状态机与 NavMesh**，绝不在一期混复杂度。

| 阶段 | 核心任务与产出物 | 复用既有底座 | 过关硬停闸标准 | 推荐模型（省额度） |
|---|---|---|---|---|
| **M0（本步待拍板）** | **Unity 6 最小竖直探针**（`PrismMotionM0ProbeEditor.cs` + 轻量挂钩）：180 帧全栈 7 层同框实测 + 小糸(148cm)/冬优子(163cm)/咲耶(175cm) 持杯特写对照 | 复用 `PrismDramaCharacterRig`、`PrismClothAndColliderDriver`、`PrismExpressionAndMouthDriver`、`PrismPhotoStudioRig` 算法 | 见 §6 全部 7 项量化指标 PASS + 肉眼审过关键帧与 3 体型手部特写图 | **Opus** 写探针与挂钩 + 人工/AI Studio 审图 |
| **M1** | **冻结双层契约 Schema（吸收 M0 实测结论）**：升级 [prism_drama_script.schema.json](file:///D:/283_World/docs/prism_drama_script.schema.json)（意图层）并正式冻结 `DramaTimeline v2.1/v3.0` Schema（驱动层，含遮罩/裙摆/道具/单臂 IK/逐指偏置/掌长缩放字段）+ 通道所有权铁律 | 承接现有 `prism_drama_script.schema.json` 与 `sample_standing_timeline_v2.json` 结构 | Schema 自检 + 3 个手工黄金样例 JSON 校验通过 | **Astra** 落盘 + 人工/AI Studio 核对 |
| **M2** | **全量日常动作 + 裙摆 + 遮罩自动化编目管道**：合并 5 份 `motion_driver_full_audit` JSON，升级 [PrismDramaCatalogExporter.cs](file:///D:/283_World/unity_283/Assets/_PRISM/Character/Editor/PrismDramaCatalogExporter.cs) 增量批量抽帧（先覆全 6 型站/坐待机 + 123 条坐姿裙摆 + Top 100 高频动作家族），标注残缺包退场策略 | 扩展既有 `PrismDramaCatalogExporter.cs` 与 `drama_catalog_v1/*.catalog.json` | 自动化管道一键跑通、支持增量追加不返工，抽帧物理指标零报错 | 写管道 **Opus**；增量扩库 **Astra** |
| **M3** | **道具与手型标定预设库（HandGripPreset）**：沉淀 M0 验证通过的掌长缩放与 5指×3节偏置格式，做轻量 Unity 调试/导出小工具，首批标定事务所高频 5 道具（马克杯、手机、台本、笔、雨伞） | 挂载在 `PrismDramaCharacterRig` 的手指/道具子模块上 | 5 道具均在小糸(148cm)+咲耶(175cm) 极端对照下近景验收无穿模 | 写小工具 **Opus**；调各道具预设 **Astra** |
| **M4** | **升级 Python 确定性编译器与 G01~G13 校验器**：在 [tools/prism_drama_compiler/](file:///D:/283_World/tools/prism_drama_compiler/) 上直接迭代，支持多遮罩层展开、缺 `_out` 自动降级、坐姿自动配 `admot`、桌面拾取三级对位判定（含 12 帧单臂 IK 与 `PROP_OUT_OF_REACH` 拦截）、通道冲突体检 | 直接扩展现有 `compile_drama.py`、`validator.py`、`catalog_loader.py` | 现有单测全绿 + 新增 ≥15 个边界用例（残缺包/坐姿裙摆/桌面拾取超限/遮罩冲突/跨体型手型）100% PASS | **Opus**（核心时序与门禁逻辑） |
| **M5** | **Unity 6 正式 6 步确定性驱动内核封板**：把 M0 探针验证通过的 6 步管线正式并入 [PrismDramaCharacterRig.cs](file:///D:/283_World/unity_283/Assets/_PRISM/Character/Runtime/PrismDramaCharacterRig.cs) 与 [PrismDirectorRuntime.cs](file:///D:/283_World/unity_283/Assets/_PRISM/Character/Runtime/PrismDirectorRuntime.cs)，升级 `PrismDramaStep4RunnerEditor` 回归 3 支黄金测试剧（站聊 / 走入转身 / 坐沙发端杯喝茶说话） | 全面承接现有 Runtime 内核（零平行轮子） | 3 支 60fps 实拍视频 + G09/G12/G14 + 坐姿腿/手净空全 PASS，肉眼逐帧零穿模 | **Opus** |
| **M6** | **自然语言指令 → 自动编译体检闭环（一期收官）**：接上上层 LLM 翻译（自然语言 → M1 意图单 JSON → M4 编译器自动校验，若 `BLOCKED` 则携精确帧号与原因回流自纠，通过后送 M5 渲染）；二期再包实时互动状态机 | 直接调用 M4 编译器与 M5 批处理入口 | 输入自然语言演出指令，端到端全自动产出零穿模 60fps 演出，无需手工改参数 | **Astra** |

---

## §6 M0 过关硬停闸标准（7 项全部 PASS 才允许进入 M1）

M0 探针跑完后，必须自动输出 `m0_probe_report.json` + 关键帧拼图（全景 + 坐姿裙摆侧特写 + 拾取接触前/中/后 3 帧 + 小糸/冬优子/咲耶 3 人手部持杯 2 倍特写），满足以下 **7 项硬门槛** 才签字放行：

1. **多层 PlayableGraph 共存无覆盖**：`Layer 0 (sitwait06_lp)` + `Layer 1 (RightShoulder drinkr)` + `Layer 2 (RightHand takeb_far)` 连续 180 帧平滑淡入淡出，下半身坐姿稳定零抖动，右手腕/手指按预期被 Layer 1/2 接管。
2. **坐姿裙摆 `admot` 与头发/领结 L1-B 物理零打架**：180 帧内 `admot_dress_sitwait06_0021_18pl01` 持续把裙摆折平在腿面（实测变动裙骨数 `> 0` 且无单帧闪回默认态），同时头发/领结二级链正常物理随动、骨长拉伸率 `≤ 5.0%`、无穿透大腿或沙发靠背。
3. **逐指偏置在 `LateUpdate` 生效且覆盖无名指/小指**：15 根指骨均通过 `HumanBodyBones` 命中，无 `PlayableGraph` 次帧回弹现象。
4. **桌面拿放 0 隔空瞬移**：接触前后各 12 帧单臂解析 IK 平滑衔接，接触帧手心-杯把位置误差 `≤ 3 mm`，肘部无反折、上臂无过伸锁死。
5. **极端身高 3 人对照（148cm 小糸 / 163cm 冬优子 / 175cm 咲耶）同预设贴杯不穿模**：同一套 `Grip_Mug_R` 预设在 3 人持杯近景特写下，道具世界尺寸完全一致（`1.0×` 不缩水），肉眼核验手指贴合杯身无明显扎穿或悬空。
6. **既有 G09 / G12 生理红线零退化**：`_IrisUV` 眼神滑动正常、`EYE_L/R` 骨骼偏转漂移 `≤ 0.01°`、表情与口型驱动正常。
7. **工程零污染**：不修改任何原有场景资产、不破坏现有 Step 4 回归入口、Unity 批处理退出码为 `0` 且日志零报错、进程锁正常释放。

---

## §7 二期预研备忘：正式自由游玩下的“泛化抓取与防超纲交互”设计（2026-11-29 记档）

> **阶段归属**：明确归属 **二期（正式自由游玩 / 实时开放互动）**；一期（M0~M6）继续锁死“离线确定性 60fps 剧情闭环”，但一期内核预留挂钩、二期直接往上叠积木，**无需推倒重做**。

1. **解决“抓取没有预设位置的物品”（任意桌位/货架/地面）**：
   - **NavMesh 自动走近与转向**：按物品世界坐标在周围 `45~55 cm` 自动求解无碰撞站位，角色自主走过去面向物体（消除坐死沙发硬够的局限）；
   - **按离地高度自动分档选底动画**：`< 45 cm` 弯腰/下蹲、`45~135 cm` 平伸、`> 135 cm` 抬手高拿；
   - **末端误差收敛**：沿用 M0 跑通的 `12 帧` 短时 2-Bone Arm IK + 脊柱微前倾（`≤ 10°`）吃掉最后 `5~18 cm`；
   - **实时可达性硬门禁**：NavMesh 不可达、距离超过臂展 `95%` 或中间射线被家具遮挡时，直接隐藏交互按钮，绝不强行播穿模动作。
2. **解决“抓取没有逐个手调预设的新道具”（按大类自动贴合）**：
   - **显式可交互白名单（`InteractableProp`）**：只有挂组件的可拿道具响应交互，从源头杜绝去抓纯背景墙/连体书柜/花篮等死模型；
   - **6 大类通用抓握原型**：圆柱/瓶罐（按半径 `R` 调张合）、扁平薄片（手机/台本/书，按厚度 `T` 调捏距）、细长杆状（笔/筷子）、带把环状（马克杯/提袋，走 M0 扣把公式）、双手捧抱大件（纸箱/托盘，按宽度 `W` 把双手贴至 `±W/2`）、掌心托/三指捏小物；
   - **手指碰撞碰停（Finger SphereCast Auto-Curl）**：新道具只需归入 6 大类并标出抓握中心，抓起时 5 指从张开向握拳方向合拢，单指一碰到道具 Collider 表面即停在表面外 `+2 mm` 处，跨 148cm~175cm 体型自动贴合免逐件手调 15 指角度。
3. **解决“玩家/自然语言提出做不到的超纲动作”**：
   - **物理边界转角色人设台词**：对零标注装饰物、物理够不到的高处、强变形精细双手操作（系鞋带/剥橘子/单手翻软页）及超纲指令，由能力白名单校验器提前拦截，将具体受阻原因（太高/挡住了/固定在柜子上/动作未支持）返回对话层，由偶像用符合人设的自然台词婉拒，把技术边界转化为沉浸交互。
4. **283 核心 3D 小镇扩建与城外探索总路线（2026-11-29 定案，Blender/Unity 严格分工，绝不焊死返工）**：
   - **当前阶段（v0.1 优先落地）**：
     - **Blender 侧（`ext_283`）**：`v42 Step 8` 已收口封板——精细做好 **283 主楼 + 门前/西巷/东侧一圈精细路沿、2K 石板砖、贴前盲道、雨水篦子、树木与街边道具**（南墙自动贩卖机保留独立占位，后期以现成精模原位替换）；旧版周边方块占位楼已拆入独立隐藏集合 `Env_Surroundings_Placeholder`，**绝不与 283 路沿焊死**；
     - **Unity 侧（`v0.1` 可玩版封装新线）**：先做 **Runtime 直读 `.scsp-cache` 全量动态换装（全服装/全发型/全配饰/全美瞳/个人预设）** + 283 室内/楼下/天台漫游 + 摆姿势 4K 拍照 `.exe`。
   - **二期核心 3D 连续箱庭小镇路线（`~250 m × 300 m` 紧凑圣迹樱丘，全程在 Unity 内按分区地块拼装）**：
     - **空间布局（利用高架与山坡视线遮挡，避免微缩玩具感）**：
       - 正中原点：**283 事务所街区**（保留日常小商铺清静感，不把娱乐场所硬堆门口）；
       - 向北 `60~100 m`：**繁华駅前商业带**（电影院、电玩厅/游艺厅、特色商店、酒吧/咖啡馆）→ **圣迹樱丘站与高架电车桥**（天然视线挡板）→ 过桥底上堤即达 **多摩川河岸公园与跨河大桥**；
       - 向东/东南 `30~90 m`：**安静生活住宅带**（传统日式澡堂/钱汤、街心小公园、便利店、**283 偶像宿舍/合宿楼**）；
       - 向西 `15~50 m`：**复古后街小巷**（隐蔽小酒馆、旧书唱片店、深夜氛围街）；
       - 向南 `110~160 m`（抬高 `22~28 m`）：**いろは坂盘山樱花阶梯 → 山顶瞭望处（ゆうひの丘）**俯瞰全镇与多摩川。
     - **无缝增补机制（Modular Plot Grid）**：在 Unity 铺设标准红线规格地块槽位（小店 `8×10 m`、中型 `14×16 m`、地标 `22×24 m`）；未做功能前放高颜值纯外观模块化楼壳，以后想做澡堂/电影院/电玩厅等哪一栋，在 Blender 单独按红线尺寸建模后一键热插拔替换，马路/路沿/283 主楼零返工。
   - **跨场景体验规则（绝不强制切 2D 制造割裂）**：
     - **与偶像同行直奔目的地（如去河边散步、去远途海边/山间合宿、坐电车/轿车）**：走 **`3D → 3D` 轻转场直达**（可复用 SCSP 现成局部 3D 场景盒），情感与画面全程连贯；
     - **2D 像素小镇 + 原版 `D:\enza` Spine 骨骼立绘对话框**：保留为玩家主动切换的**可选「全城寻人 / 自由逛街 / 轻量日常」模式**，不做强制必经走廊，亦不替换 3D 底座。
5. **二期室内精模重建与「外墙不动、室内内胆热插拔」规范（2026-11-29 记档）**：
   - **架构解耦原则（Room Pod 规范）**：`ext_283`（`v42`）作为永久外墙壳只负责外墙皮、外窗框、红木阳台、屋顶与街区；每间室内作为独立 **Room Pod（净空内壁 + 室内门窗套 + 家具软装）** 按统一世界原点 `(0, 0, 0)` 导出并在 Unity 中一键热替换，绝不影响外景、灯光、换装与游戏程序。
   - **零返工红线与窗户改动分级**：
     - **严守骨架**：不改大楼外包络、楼层层高与 `0551` 楼梯井位置；
     - **可控局改（允许按二期精模视觉需求调整）**：东墙、南墙、3F 练舞室西窗，以及二期重制 `0010` 办公室时的 **2F `2 8 3` 大窗（预留后期适度扩大窗洞，并重做高精度立体窗框与分格中柱细节，连带局改北立面 2F 单片开洞 + `S01` 窗贴比例）**；日常纯室内比例微调优先用室内窗帘盒/深窗台/百叶消化，确需扩窗则集中到二期一次性局改，不打断当前 `v0.1` 进度。
   - **各房间重建优先级**：
     - **`0010` 2F 大办公室/茶水间/走廊（最高优先重制）**：以官方低模为白模比例尺，保持原布局与窗位，全面重构高精度二次元硬表面模型、2K 材质与可交互小道具，打通窗外真实街景透视；
     - **`3F 练舞室` / `3F 社长室`（零沉没成本直接精建）**：直接按 `v42` 已挖好开洞与尺寸高标准新建；
     - **`P2.1` 会议室 / `1F & 3F 仓库`（按需翻新或重制）**：优先换清爽二次元材质/灯光/替换局部道具；若决定推倒重做，顺手裁掉旧版室内自带的 `18 cm` 多余外墙外皮（仅留内壁），同步消除 `ext_283` 局部 `8 mm` 外饰薄皮接缝。
6. **跨资产 3D 舞台 / 场景 / 家具道具借用库与 120 FPS 演出备忘（2026-11-29 记档）**：
   - **第一顺位（本地 SCSP 原生现成资产，零下载、零画风差、Shader 原生兼容）**：
     - 索引位置：`D:\prism_export\asset_path_index.json`（源文件位于 `D:\SCSPDownloader`）；
     - 已盘点可用：`267` 个 3D Live 舞台预制体（主舞台 `stage_*`、选拔/巡演舞台、聚光灯/桁架/音响/台阶）、`1,201` 个 3D 剧情场景（`bgmodel_*` 室内/街道/公园/河岸/海边/后台）、`60+` 组 3D 道具（`prop_*`）。
   - **第二顺位（学マス Gakumas 稀缺好货按需单下，绝不全盘盲拖）**：
     - 清单与工具位置：`D:\gakumas_export\manifest\manifest_v76.db` + `download.py` / `gkmasToolkit`（当前本地 `raw/` 未下载 3D 包）；
     - 重点可拆件复用清单：
       - **3D Live/大礼堂/露天舞台**：`env_3d_live_*`、`fbx_mdl_env_cmn-parts_live-*`（99 组）、`outdoorstage` / `hifstage` / `auditorium` / `live_courtyard`；
       - **二期紧缺功能场景（`env_3d` 230 套）**：温泉澡堂（`hotspring`）、河岸（`adv_riverbed` ×4）、宿舍与露台（`adv_dormitory` / `adv_dormterrace` ×8）、练舞室/声乐室/摄影棚/拍照棚/化妆间（`danceroom` / `vocalroom` / `visualroom` / `adv_studio` / `photobooth` / `dressroom`）、巡演商街（`tour_shibuya/osaka/nagoya`）；
       - **模块化街景与室内家具库（`fbx_mdl_env_*` 381 组）**：`city-building`（14 套日式街区楼壳）、`furniture`（47 套家具）、`electronics`（18 套空调/音响电器）、`plant-common`（11 套绿植）、`office`/`cosmetics`/`cloth`/`instrument`；
       - **独立 3D 道具与动作库**：`105` 件 3D 小道具（`mdl_prp_*`）+ 可选 Humanoid 重定向动作（`mot_live` 358 条舞蹈、`mot_photo` 100 姿势、`mot_all` 935 动作，表情/手指需二次适配）；
     - **搬运红线**：学マス原包为 QualiArts URP 定制 Shader，导入时须走「网格+贴图拆解 → 重绑 URP/PRISM 场景材质 + 轻度降饱和对齐 SCSP 色调 + 舞台大屏/灯光简化或适配」。
   - **学マス Live 舞蹈跨角色重定向方案（`v0.1` 封装落地后再启单曲探针）**：
     - **先跑单曲最小探针**：仅从 `manifest_v76.db` 单下 1 首学マス曲目（`mot_live` 舞蹈 + 原参考骨架 + `tln_live`/相机轨 + 音乐，几十 MB），打通一次后可批处理复用全部 `358` 条舞蹈供 28 名 283 偶像表演；
     - **四层落地要点**：① 身体与手部走 Unity Humanoid 肌肉空间重定向（一次性修正大拇指轴向偏移，贴身摸脸/抱胸动作容许 `1~3 cm` 体型差微调）；② 相机轨增加「按偶像身高自动补偿相机 Y 高度」防止不同身高切头；③ 头发/裙摆由现有 `PrismClothAndColliderDriver` 自动实时飘动，激烈高踢腿舞步优先配短裙/裤装并按需微调腿部碰撞体半径；④ 面部表情与口型写一次性「学マス曲线 → `PrismRuntimePoseAndFaceController` 映射翻译桥」（口型亦可直接由人声音轨驱动 A/I/U/E/O 权重）。
   - **高帧率（120 FPS）实时演出支持**：Unity 原生曲线插值可直接跑真 120 FPS（无需视频补帧）；落地时须把 `PrismClothAndColliderDriver` 锁死在固定物理时间步长 + 渲染插值（防止 120 FPS 下头发/裙摆变硬或高频抖动），`.exe` 内提供 `60 / 120 / 无上限` 帧率切换。
7. **二期可玩性扩展：场景小游戏库 + 「圣迹樱丘 283 大富翁 / 派对双六」总串联玩法（2026-11-29 记档）**：
   - **工程接入红线**：严禁将 GitHub 旧版 Unity 工程整包拖入 `unity_283`（防污染 Unity 6 URP 配置）；**一律只抽取纯 C# 规则引擎、状态机与 AI 算法**，表现层统一接本工程清爽 UGUI + 283 3D 偶像表情/动作 + 30 人人设 LLM 与 29 人 TTS 语音反应。
   - **总串联骨架（圣迹樱丘大富翁 / 日式双六派对模式）**：
     - 参考规则：`GDxU/richman-2`（中式道具：路障/炸弹/机器娃娃）、`iam567/rich4-renew-app`（《大富翁 4》完整卡片/股市/神仙/地产状态机）、`eojink1/Unity-3D-monopoly` / `charlie2099/Monopoly-Clone`；
     - 玩法联动：以 283 事务所茶几微缩棋盘或整张圣迹樱丘小镇（283 事务所、宠物店、干洗店、澡堂、电玩厅、酒吧、电影院、车站、多摩川河岸、山顶瞭望台）作为棋盘，偶像走格买店、用道具整蛊、交过路费触发人设语音吐槽，踩到功能格直接无缝切入对应场景小游戏。
   - **按场景归类的高契合开源小游戏候选池**：
     - **283 休息区 / 酒吧 / 赌场（牌桌博弈）**：骗子酒吧吹牛牌（`GabrielGameDev/LiarsBar2D` + `LYiHub/liars-bar-llm` 接偶像人设 LLM 吹牛）、UNO（`Yuulis/UNO-Game`）、21 点（`joaokucera/unity-blackjack`）、德州扑克（`CragonGame/CasinosClient`）、通用手牌 UI（`ycarowr/UiCard`）、麻将（`xelnagamiao/open_mahjong_unity`）；
     - **后街小酒馆 / 咖啡馆 / 茶水间**：VA-11 Hall-A 剧情向调酒谈心（`KennardWang/Girls-Frontline-Valhalla-Bartender`）、胡闹厨房料理（`HyagoOliveira/KitchenChaos`）；
     - **駅前电玩厅 / 游艺机**：3D 抓娃娃机（`oleegarch/unity3d-claw-machine`）、推币机（`178inaba/CoinPusher`）、柏青哥（`JoeChen2/unity-pachinko`）、太鼓音游（`OurTaikoPlay/OurTaikoPlay`，可导入闪耀色彩曲谱）、4 键音游（`s890081tonyhsu/Unity-Rhythm-Game`）、街机 13 合一（`maybebool/unity-minigame-collection`）；
     - **公园 / 河岸 / 休闲馆**：星露谷风河岸钓鱼（`evskii/UnityFishingMinigame` / `sachitnjk/Project_GoFish`）、将棋/国际象棋/黑白棋（`NicholasSebastian/Shogi-Game` / `ErkrodC/UnityChess` / `shayff/Reversi`）、3D 台球与保龄球（`happy-cat-coder/billiard_unity3D` / `balikovja/UnityBowlingProject`）。
8. **外挂影音播放器 + 低门槛高粘性“即插小玩法”清单（2026-11-29 记档，纯解耦外挂、零重工拖累）**：
   - **游戏内 3D 影音播放器（办公室电视 / 3F 16:9 大屏 / 电影院巨幕 / 咖啡馆点唱机）**：
     - 轻量化首版（零依赖）：Unity 6 原生 `VideoPlayer`（本地 MP4/WebM 贴 `RenderTexture`）+ 3D 空间衰减 `AudioSource`（直接挂载本地 `392` 首闪耀色彩原声与歌单 + `TagLib` 读封面歌词）；
     - 全格式升级版：`videolan/vlc-unity`（LibVLCSharp 官方开源，通吃 MKV/HEVC/AV1/外挂字幕/网络流，可配 `yt-dlp`；参考轻量封装 `bosqmode/UnityVLCPlayer`）+ `filoe/cscore`（FLAC 无损解码）+ 实时 3D 音频频谱可视化（`Ellimaaac/Audio-Spectrum-Visualizer` / `mheine/Spectra`）；如需游戏内直接刷网页视频，可选 `Voltstro-Studios/UnityWebBrowser`。
   - **8 个低开发成本 × 高情绪价值外挂小玩法（全部吃透已有资产，随时逐个插拔）**：
     1. **相片墙 & 杂志封面/拍立得相框**：快门叠加 2D 透明画框/签名日期，拍出的 4K 图可一键真实挂上 283 办公室软木板、桌面相框与 3F 南墙 `16:9` 大屏；
     2. **穿搭盲盒 / 主题抽签 + 偶像人设锐评**：一键从全量 3,260 服装/发型/配饰随机混搭或按主题抽签，并由对应偶像按人设文字/TTS 语音评价穿搭；
     3. **自定义海报/视频 DIY 文件夹（`CustomPosters/`）**：拖入任意本地图片或 MP4 自动轮播到办公室电脑屏、电视与外墙大屏；
     4. **「听歌识曲 / 猜台词 / 听声辨人」无限题库**：直接读取本地 `389,855` 句语料、`392` 首原声与语音库自动出 4 选 1 测验，答对赚虚拟零花钱；
     5. **制作人随身手机（SNS 朋友圈 + 283 午间小广播）**：随昼/昏/夜刷新偶像动态（可自动配玩家相册实拍图）并点赞互动，BGM 切歌间隙随机插播 TTS 闲聊小广播；
     6. **283 陪伴挂机 / 番茄钟学习办公模式（Chill / Pomodoro）**：副屏/小窗模式让 1~3 名偶像在办公室看书喝茶发呆，配晴/雨/夜白噪音混音 + 25 分钟番茄钟，到点由偶像 TTS 语音提醒休息；
     7. **楼下街角扭蛋机 & 今日运势签（轻量经济闭环）**：消耗打牌/大富翁/猜歌/钓鱼赢来的零花钱，抽取今日运势签（带偶像人设吐槽）、限定拍照相框贴纸或办公桌 Q 版摆件；
     8. **套皮极简经典小游戏（办公室电脑 / 电玩厅机台）**：复用开源极简模板快速换皮为「283 偶像头像合成大西瓜」、2048、俄罗斯方块、扫雷、连连看等即开即玩小品。
9. **服务器离线批量推理高性价比任务清单（2026-11-29 记档，零 IDE 额度、一次跑完永久离线复用）**：
   - **硬边界红线**：物理位移/碰撞/防穿模判定、Shader 参数、3D 坐标尺寸、官方文件名与包路径一律由本地脚本实测锁死；服务器大模型只做**白名单内的语义命名、标签分类、情景编排与人设文案生成**，且产出必须过本地 Schema 硬校验。
   - **已立项（G3.5 优先）**：安全动作白名单中文命名 + 情绪/气质标签 + 8 套「生动模式情景行为预设 JSON」（`catalog_vivid_motions.json`）。
   - **后续高 ROI 批量推理候选（按优先级）**：
     1. **万件穿搭资产中文标签与主题盲盒池**：为 `3,260` 服装 + `3,781` 发型 + `3,061` 配饰/美瞳批量生成中文通俗名、风格/季节/色系标签与 20 套主题穿搭盲盒池，解决 UI 搜索筛选痛点；
     2. **28 名偶像全场景离线有声台词包（配合 29 人 TTS 离线发声）**：结合 30 人 v2 人设卡与称呼表，离线批量生成每人 ~100 句（全员 ~3,000 句）短台词，覆盖时段问候、换装评价、拍照互动、番茄钟提醒、扭蛋运势签吐槽、大富翁/牌桌输赢反应，送 TTS 合成后供 `.exe` 零延迟纯离线播放；
     3. **39 万句官游语料高辨识度名台词筛查**：批量打分剔除口水话，筛出每人 100 句高辨识度经典台词供「猜台词/听声辨人」小游戏与相片墙贴纸语录复用；
     4. **制作人手机 SNS 朋友圈 / 群聊日常贴文库**：按人设与组合关系批量产出 200~300 条带昼/昏/夜标签、可挂玩家相册实拍图与回复分支的日常动态 JSON；
     5. **二期大富翁事件卡与酒吧调酒点单剧情**：按 28 人人设批量生成 100+ 张圣迹樱丘本地梗事件卡及专属特饮对话树。

---

> **当前进度状态（2026-11-29 更新）**：
> - **M0 引擎最小竖直探针**：✅ 已完成 7/7 门禁实测并通过肉眼核验（锁死 Mode B 掌长缩放、纯手指遮罩、`Hips` 级 `admot` + 头发物理共存、`G7` 桌面防穿）。
> - **M1 双层契约 Schema 冻结**：✅ 已完成 15 篇 ADV v2 道具样本提取、3 份向后兼容 Schema 冻结、3 组黄金样例与 18/18 自动化校验（含 7 项红线对抗拦截）；详见 [MOTION_DRIVER_M1_SCHEMA_SPEC.md](file:///D:/283_World/docs/MOTION_DRIVER_M1_SCHEMA_SPEC.md)。
> - **M2 全量动作编目与物理实测**：✅ 已完成 926 动作族编目 + 123 条坐姿裙摆 + 135 族/347 片段 Unity 物理实测（0 失败），当前停闸待放行 M3。
