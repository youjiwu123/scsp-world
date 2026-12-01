# SCSP 全库动作资产、驱动管线与手部防穿模机制只读盘点报告

- **盘点角色**：L1-MotionData · SCSP 全库动作与驱动关系只读盘点员
- **盘点日期**：2026-11-29
- **作业红线核验**：100% 纯只读离线 Python 分析；未修改/删除任何原始游戏资产、下载器缓存、汉化库或 Unity 工程；未启动 `Unity.exe`；临时脚本仅留存会话 scratch 目录。
- **实测数据源（6 处全量交叉核验）**：
  1. 官方全量索引：[official-current-index.json](file:///D:/SCSPDownloader/SCSPDownloader/official-current-index.json)（共 **190,388** 条记录，含 **17,437** 个 `.anim`、**8** 个 `.mask`、**282** 个 `.controller`、**4,810** 个 `.playable`、**140** 条 `admot_*`）
  2. 本地缓存与未加密 DMM 包：`D:\SCSPDownloader\SCSPDownloader\.scsp-cache` 与 `<SCSP_DMM_DIR>`（实测零缺失解码全部 **5,260** 份 `_motionsequence.json`、**2,012** 份 `sXX_*.playable`、全部 **8** 份 `.mask`、核心 `.controller` 及 `scenariotable.txt`）
  3. IL2CPP 引擎符号源码：[dump-2.19.1.cs](file:///D:/xue/SONGforPRISM/_prism-kit/baseline/il2cpp/dump-2.19.1.cs)（`91.59 MB`，提取 `MotionSequence`、`ScenarioCharacterActionManager`、`AttachBoneObject`、`DramaSceneProps`、`HumanoidTransformOffset`、`FingersTransformRotationOffset` 等完整字段）
  4. ADV v1 中文剧本库：`<SCSP_GAME_DIR>\scsp_localify\scenario\`（全量索引 **5,133** 份中文剧本 JSON，用于动作语义与台词反查）
  5. 既有基线对照：[SCSP_STORY_CATEGORY_CATALOG.md](file:///D:/283_World/docs/SCSP_STORY_CATEGORY_CATALOG.md)、[PRISM_DRAMA_DRIVER_SPEC.md](file:///D:/283_World/docs/PRISM_DRAMA_DRIVER_SPEC.md)、[photo_mode_official_table.json](file:///D:/283_World/docs/drama_catalog_v1/photo_mode_official_table.json)
- **机器可读全量 JSON 目录**：`D:\283_World\docs\drama_catalog_v1\motion_driver_full_audit\`（共 5 份全量审计 JSON，详见 §6）

---

## §0 先列盲区、异常、瑕疵与边界（实事求是）

在看任何规律与结论之前，必须先把本次离线盘点的**实测盲区、数据异常与口径差异**摊开说明：

1. **为什么之前做“抓东西”疯狂穿模——核心真相与盲区先说透**：
   - **官方库里根本没有独立的“抓杯子/拿笔/握持手型” `.anim` 动作库**（全库 17,437 个 `.anim` 中 `handpose_*` / `grip_*` 均为 **0 条**，且 ADV v1 的 `handIK` 字段在全部 86,825 条序列中仅残留 **19 条**且 `leftTarget=-1, rightTarget=-1`，等于**废弃未用**）。
   - 如果直接把道具绑在手骨上、只播常规全身动作，动作自带的默认手指曲线一定会把手指戳进物体里穿模。SCSP 官方在 ADV v2 中靠的是**“三层叠罗汉”**：① 用 `RightHand.mask` / `LeftHand.mask` / `BothHands.mask`（或单臂 `Shoulder.mask`）借用**别的全身动作里的手指形状**（例如借 `motion01_angry_loop` 的握拳手指）；② 用 `DramaSceneProps`（`ParentConstraint`）或 `AttachBoneObject` 挂道具；③ **最关键的一层**：在 Timeline 顶层叠加 **`HumanoidTransformOffsetTrack`（`FingersTransformRotationOffset`）逐根手指、逐节指骨（近节/中节/远节）手动旋角度微调贴合道具表面**（抽检 150 篇 ADV v2 剧集，**100%** 挂了该轨，**61.3%** 实际写了非零手指偏转角！）。详见 §4.3 破案专题。
2. **`_motionsequence.json` 总数为 5,260 份（而非早期口径 5,181 份）**：
   - `official-current-index.json` 中实测共 **5,260** 份 `_motionsequence.json`（零缺失全部解析成功）：包含 `sXX_*` 剧情与语音序列 **5,259** 份（其中 `s70` 占 383 份，比本地已解密剧本多出后续版本增量）+ `scenario_home_add_motionsequence.json` **1** 份。
3. **ADV v2 528 篇剧集无现成中文对白 JSON，语义反查底座仅覆盖 ADV v1（2,168 个动作中的 2,073 个）**：
   - ADV v2 新增的 **10,051** 条专属时间轴剪辑（如每话一次性的 `s44_01010100_00_0320_01mano.anim`、局部表情轨 `06_sakuya_facial_*`）无法通过 `scsp_localify/scenario/` 直接反查中文台词；但 ADV v2 依然大量复用 ADV v1 的通用动作库（跨管线共享 **1,229** 个 `.anim`）。
4. **静态依赖盲区（1,405 个 `ZERO_REF` 动画中绝大多数是运行时按字符串查表加载的 Live/养成动作）**：
   - 全库 17,437 个 `.anim` 中有 **1,405** 个在 `official-current-index.json` 的静态 `dependencies` 边、ADV v1 序列与 ADV v2 `.playable` 中均无显式引用；其中 **1,383** 个属于 Live 舞曲/卡面过场（`mot_*`、`001~2xx_*`）或运行期由 `MasterData` 按表名字符串动态加载的资产，**不能误判为废弃废片**。真正属于“剧情角色身体动作库（`chara_initial_*` / `motionXX_*` / `mota_*`）”且全库零引用的孤立动作实测仅 **22 个**（`chara_initial_sitwatch02/03/05_lp` 3 条 + 765PRO 联动角色 `motion78~89_*` 19 条），已单列标为 **`待 Unity 抽帧`**。
5. **官方动作家族残缺率高达 53.7%（481 / 896 套动作缺 `in` 或 `out`）**：
   - 全库 896 组带 `_in/_lp(_loop)/_out` 后缀的角色身体动作家族中，只有 **415 组（46.3%）** 凑齐完整的 `in + lp + out` 三件套；其余 **481 组** 缺头或少尾（其中 `in+lp` 缺 `out` 占 238 组、纯 `lp` 占 205 组、`lp+out` 占 18 组、`in+out` 占 14 组、纯 `in` 占 6 组）。编译器执行 `PRISM_DRAMA_DRIVER_SPEC.md` 的 G06 接点规则时，对这 481 组必须走淡出回待机或单次播放策略，**严禁假设所有动作都有 `_out`**。
6. **`admot_dress_sitwait*` 精确数量为 122 + 1 = 123 条（口径已核平）**：
   - 命名规范为 `admot_dress_sitwait01~06_*` 的标准坐姿裙摆轨共 **122 条**，加上 1 条定制剧情坐姿裙摆轨 `admot_dress_mota_s4303020000_99_17_sit_lp_0020_17sc01.anim`，合计 **123 条坐姿裙摆防穿模轨**；另含 17 条非坐姿 `admot_dress_*`（UV 动画/换装/麦克风架/UCS）与 `admot_acce_*`（配饰动画），全库 `admot_*` 精确总计 **140 条**。
7. **离线抽样边界声明**：
   - `HumanoidTransformOffsetPlayableAsset`（逐指旋转微调）的详细数值统计基于 **150 篇 ADV v2 主剧 `.playable` + 150 份 `diorama_pose_*.playable`** 实测抽样（全库 2,012 份 `sXX_*.playable` 的 `AvatarMask`、轨道名、Blend 时长与 `admot_*` 共现均为 **100% 全量扫描**）；所有 `.anim` 的物理位移/脚底漂移仍须依赖 Unity 采样（本报告严格不启动 Unity、不凭空估测骨骼坐标）。

---

## §1 目标一：全库动作资产 4 桶精确分拣与 `in/lp/out` 家族配对

详细机器清单见 [01_asset_4bucket_catalog.json](file:///D:/283_World/docs/drama_catalog_v1/motion_driver_full_audit/01_asset_4bucket_catalog.json)。

### 1.1 四套驱动管线资产总账（精确至个位数，互斥主桶求和 = 100%）

| 资产类型 | 全库总计 | ① ADV v1 剧情管线 | ② ADV v2 `.playable` 管线 | ③ 拍照 / 主页 / 养成 / UI 状态机 | ④ 隔离剔除：Live 舞曲 & 抽卡过场 | 核平说明 |
|---|---:|---:|---:|---:|---:|---|
| **`.anim` 动画剪辑** | **17,437** | **2,850** (16.34%) | **10,051** (57.64%) | **778** (4.46%) | **3,758** (21.55%) | `2850+10051+778+3758 = 17437` |
| **`.mask` 骨骼遮罩** | **8** | 0 | **8** (100%) | 0（注：少量 `s70.playable` 复用） | 0 | 全部 8 张为纯 Humanoid 13 位遮罩 |
| **`.controller` 状态机** | **282** | **9** | 0（改用 Timeline） | **228** | **45** | `9+228+45 = 282` |
| **`admot_*` 附加轨** | **140** | 0 | **127**（122 `sitwait` + 1 `mota_sit` + 4 ADV2 服装轨） | **13**（服装/配饰预制体 UV/换装） | 0 | 140 条全包含于 `.anim` 总账内 |
| **`.playable` 时间轴** | **4,810** | **168**（`cut_sXX_*_ncs_*` 过场） | **1,818**（主剧+子景时间轴） | **1,255**（`diorama` 1041 + `s70` 194 + `home` 19 + `scenario` 1） | **1,569**（Live/抽卡/UCS/PCS） | `168+1818+1255+1569 = 4810` |

### 1.2 各桶细分子类与跨管线复用真相

1. **① ADV v1 剧情管线（2,850 条 `.anim`）—— 283 World 日常演出最核心底座**：
   - `chara_initial_*` 通用日常动作库：**1,012 条**（站姿待机/坐姿/走路/转身/挥手/接电话/喝水/拿伞/打盹/翻台本等，按 6 种 `MotionType` 分型）。
   - `motion01~99_*` 角色专属与制作人/叶月动作库：**795 条**（28 位偶像各约 20~38 条情绪动作 + 制作人 `motion91_*` 78 条 + 叶月 `motion90_*` 39 条 + 765PRO 联动 `motion78~89_*`）。
   - `mota_*` ADV v1 剧本定制身体动作：**427 条**。
   - `adv1_other_driven`：**555 条**——经实测核查，这一类由 **`motr_*`（321 条，全数被 `_motionsequence.json` 实际调用 1,098 次，覆盖 `s10`/`s43`/`s70`）+ `motsd_*`（222 条，全数登记在 `scenariotable.txt` 的 `actTable` 供养成日程 `Command_chara_do` 调用）+ 12 条 `result_*` 等**构成。
   - `adv1_face_mouth_anim`（`face_*` / `mouthanim_*`）：**61 条**（供 `faceanimationdrama.controller` 与 `faceanimation.controller` 驱动面部骨骼/口型）。
   - **关键跨管线复用实证**：全库有 **1,110 条** `.anim` 被 `ADV1 + ADV2` 共同调用，另有 **119 条** 被 `ADV1 + ADV2 + PHOTO_HOME_PROD` 三端共用（合计 **1,229 条**）。这意味着**吃透 ADV v1 的通用动作库，天然就拿下了 ADV v2 里 90% 以上的日常复用动作**。
2. **② ADV v2 `.playable` Timeline 管线（10,051 条 `.anim`）**：
   - 单话一次性定制时间轴剪辑占绝大多数：`s44` Episode Zero（**4,835**）、`s42` 活动（**1,396**）、`s10` 后期 P 卡（**1,368**）、`s43` 周年特别剧（**723**）、`s61` 第 3 年生日（**322**）。
   - 独立面部微调轨 `NN_<角色>_facial_*`：**527 条**；ADV v2 专属 `mota_*` 定制身体动作：**318 条**；`admot_dress_sitwait*` 裙摆轨：**122 条**（+ 1 条 `admot_dress_mota_*`）；道具/相机/画中画位移轨（`picture_*`/`ekdo_*`/`aim_ani_*`/`transform_*`）：**47 条**；其他 ADV v2 依赖杂项：**366 条**。
3. **③ 拍照 / 主页 / 养成 / UI 状态机（778 条 `.anim`）**：
   - UI / 养成界面动画（`live_*view/overlay`、`cmn_*`、`produce*`、`ingame_*`、`giftevent_*` 等）：**492 条**（含 `ui_produce_menu_anim` 232 + `dep_ui_produce_home` 132 + `misc_ui_or_prop_anim` 128）。
   - 语音小剧场 `s70_*`：**116 条**；箱庭拍照姿势 `motp_*`：**77 条**（搭配 `diorama_pose_*.playable` 749 份）；试衣间动作 `motdrs_*`：**40 条**（另 1 条入 `actTable`）；背景/其他：**40 条**；服装/配饰预制体 UV 与换装 `admot_*`：**13 条**。
4. **④ 隔离剔除的 Live 舞曲与抽卡过场（3,758 条 `.anim`）**：
   - Live 舞台灯光/特效/运镜（`an_lv_*`、`an_mv_*`）：**1,601 条**；卡面觉醒/抽卡特写过场（`*_ucs_*`、`*_pcs_*`、`cut_s*`、`pi_*`）：**784 条**；Live 歌曲编舞身体动作（3 位曲号 `001~2xx_*` 等）：**607 条**；Live 900 号通用演出/服装/运镜（`900_*`、`cut_###`）：**386 条**；抽卡界面过场（`gasha*`、`an_gasha*`）：**85 条**；其余 Live/UCS 依赖与未引用舞曲剪辑：**295 条**。**283 World 日常对话与室内摄影棚直接全桶隔离剔除。**

### 1.3 `*_in / *_lp(_loop) / *_out` 动作家族配对与残缺包统计

对全库带 `_in` / `_lp` / `_loop` / `_out` 后缀的动作按词干自动归并：
- **全库所有带后缀家族**：共 **1,280 组**（`lp` 单段 480、`in+lp+out` 完整三段 419、`in+lp` 缺收势 315、`in` 单段 31、`lp+out` 18、`in+out` 16、`out` 单段 1）。
- **聚焦角色身体动作家族**（`chara_initial_*`、`motionXX_*`、`mota_*`、`motp_*`、`motr_*`、`motdrs_*`）：共 **896 组**：

| 家族完整度签名 | 组数 | 占比 | 典型样本 | 编译器处理建议（对应 G06 接点规则） |
|---|---:|---:|---|---|
| **`in + lp + out`（完整三件套）** | **415** | **46.3%** | `chara_initial_wavehands01`、`motion18_happy`、`chara_initial_wait02b` | 直接进入白名单候选，完整走 `in → lp → out → wait` |
| **`in + lp`（缺 `out` 收势段！）** | **238** | **26.6%** | `chara_initial_extendhand_05`、`chara_initial_drinkl_01`、`chara_initial_bedlounging` | **不可强求 `_out`**，退出时必须按官方习惯用 `0.5s~1.0s` 淡出回同姿态 `wait` |
| **`lp`（纯常驻循环，无进出段）** | **205** | **22.9%** | `chara_initial_wait01~06`、`chara_initial_sitwait01~06`、`chara_initial_carddraw_l` | 作为基线待机姿态，靠跨剪辑 `CrossFade` 切入切出 |
| **`lp + out`（缺 `in` 进入段）** | **18** | **2.0%** | `chara_initial_drinkr_02take`、`chara_initial_micw06`、`chara_initial_give_d_l_06` | 切入时由相近持物姿态淡入，退出走真实 `_out` |
| **`in + out`（缺中间 `lp` 循环段）** | **14** | **1.6%** | `chara_initial_clapd01`、`chara_initial_clothchecka`、`chara_initial_runstop04` | 仅作单次起止演出，禁止拉长驻留窗口 |
| **`in`（孤立入口段）** | **6** | **0.7%** | `chara_initial_drinkwa`、`chara_initial_photoposea_01`、`chara_initial_takec01` | 单次一次性动作或残缺废包，须单审 |

---

## §2 目标二：三大驱动机制、层级优先级与混合时长解剖

详细 IL2CPP 源码字段、解码控制器与轨道审计见 [02_driver_architecture_audit.json](file:///D:/283_World/docs/drama_catalog_v1/motion_driver_full_audit/02_driver_architecture_audit.json)。

### 2.1 三套管线的底层数据与引擎驱动结构（大白话对照）

| 维度 | ① ADV v1 剧情系统 | ② ADV v2 `.playable` Timeline | ③ 拍照 / 主页 / 养成系统 |
|---|---|---|---|
| **核心驱动文件** | `sXX_*.bytes`（二进制指令流，`Command_chara_do=17` / `Command_chara_exp=18`）+ `sXX_*_motionsequence.json` + `_unit.json` + `scenariotable.txt`（`actTable` 451 条、`expTable` 23 条） | 每话独立 `sXX_########_##.unity` 场景 + `sXX_########_##.playable` 多轨 Timeline（PlayableDirector 驱动） | • 拍照：`diorama_pose_<偶像>_<姿势>.playable`（749 份）+ `MstDioramaPoseVariation`<br>• 主页：`HomeCharacterManager` + `MstOutgameVoiceMotion` + `SofaMotionType`<br>• 试衣/T台：`MstDressUpRoomVoice` / `MstRunwayMotion`<br>• 养成 Q 版：`actTable` + `motsd_*` |
| **关键 IL2CPP 驱动类** | `ScenarioManager`、`ScenarioCharacterActionManager`、`MotionSequence.SequenceData`、`FaceAnimParam`、`EyeController`、`AttachBoneObject` | `DramaScene`、`DramaSceneProps`（`ParentConstraint`）、`HumanoidTransformOffset`、`HumanoidTransformOffsetTrack`、`FingersTransformRotationOffset` | `HomeCharacterManager`、`MstDioramaPoseVariation`、`MstOutgameVoiceMotion`、`MstRunwayMotion` |
| **动作指令核心字段** | `actDataBody[]`：`{actionID, startFrame, transitionFrame, offsetFrame, rate}`（`rate=100` 为原速，60fps 帧计数）；另带 `actDataFace[]`、`customFaceAct.faceAnim[].faceAnimParamID`、`neckIK[]`、`eyeTarget[]`、`handIK[]` | 标准 Unity Timeline `AnimationTrack` 挂 `AnimationPlayableAsset`（剪辑名 `m_DisplayName`、混合时长 `m_BlendInDuration` / `m_BlendOutDuration` 秒）+ 8 张 `AvatarMask` + 自定义 `HumanoidTransformOffsetPlayableAsset` | 拍照 `.playable` 仅 3 条极简轨：`Body` + `Body Animation Track`（播 `Motp_*`）+ `Body Humanoid Transform Offset Track`（微调姿势/手指） |
| **身体状态机控制器** | `scenarioac.controller`（实测 **1 层** Base Layer，所有动作在运行时按 `actionID` 动态覆盖/交叉淡化切换） | 无 AnimatorController 状态机；全靠 Timeline 轨道从上到下分层混叠 | UI/养成面板用 228 个 `.controller`；3D 拍照已全面切至 `.playable` |
| **表情/口型分层** | `faceanimationdrama.controller`（实测 **38 层**独立叠加层：`FaceBase`、`FaceMouth`、`FaceEyeL`、`FaceEyeR`、`FaceEyebrow` 等分部位权重叠加）+ `FaceAnimParam` 驱动 `Preset_*` 曲线 | 在 Timeline 中按器官拆分独立轨道：`Face Animation Track`（1,648 条）+ `Lip Animation Track`（1,943 条）+ `眉`（1,134）+ `口`（1,039）+ `目`（813）+ `まぶた`（492）+ `目線/視線`（515） | 拍照使用 `photo_mode_official_table.json` 中的 10 套 `faceBehaviours` 离散参数包驱动眉/眼/口 |

### 2.2 官方动画分层优先级（从底层到顶层，后层覆写前层）

经 2,012 份 ADV v2 `.playable` 全量解码与 `dump-2.19.1.cs` 交叉证实，SCSP 角色一帧的最终姿态严格按 **7 层叠加栈** 合成：

```text
Layer 1 [全身底轨] Body Animation Track（无 Mask，Humanoid 95-DoF 全身驱动：站/坐/走/主表演）
  ↓ 覆写局部肢体
Layer 2 [上半身/单臂覆写轨] Override 0/1 / 上半身 / 左肩 / 右肩（挂 UpperBody / LeftShoulder / RightShoulder.mask）
  ↓ 覆写纯手指与手腕 IK
Layer 3 [手型覆写轨] Override 1~3 / 右手 / 左手 / 両手 / OR_LeftHand（挂 RightHand / LeftHand / BothHands.mask，仅 Fingers+HandIK）
  ↓ 覆写头部/颈部
Layer 4 [头部覆写轨] Override / 首（挂 Neck.mask，仅 Head）——注：ADV v1 用独立 neckIK(27,459次) + eyeTarget(31,244次)
  ↓ LateUpdate 逐骨骼欧拉偏置（防穿模神器！）
Layer 5 [逐关节微调轨] Body Humanoid Transform Offset Track（HumanoidTransformOffsetPlayableAsset：逐指 proximal/intermediate/distal 旋转偏置）
  ↓ 独立 Generic 骨骼轨道（不走 Humanoid，无 Mask）
Layer 6 [服装裙摆附加轨] Animation Track (1)/(2)（挂 admot_dress_sitwait*，仅写 36 个 Generic 裙摆骨骼通道，压平裙摆防穿腿穿椅）
  ↓ 独立面部 BlendShape / 材质层
Layer 7 [表情与口型轨] Face / Lip / 眉 / まぶた / 口 / 目線（ADV v1 走 38 层 FaceAnimationDrama + FaceAnimParam，ADV v2 走分器官 Timeline 轨）
```

### 2.3 官方常用淡入淡出混合时长分布（实测硬数据）

- **ADV v1（`_motionsequence.json` 的 `transitionFrame`，60fps 帧数，共 79,219 次调用）**：
  - **`60 帧 (1.00s)`**：**18,649 次 (23.5%)** —— 最常用的缓慢/抒情动作切换
  - **`10 帧 (0.17s)`**：**18,044 次 (22.8%)** —— 快速切镜/进场默认过渡（也是 `FaceAnimParam` 表情预设的绝对默认档：`Preset_*` 过渡中 10 帧占 **2,372 / 3,440 = 69.0%**！）
  - **`30 帧 (0.50s)`**：**11,250 次 (14.2%)** —— 标准对话手势切换
  - **`100 帧 (1.67s)`**：**5,545 次 (7.0%)**；**`50 帧 (0.83s)`**：**4,780 次 (6.0%)**；**`0 帧 (硬切)`**：**4,318 次 (5.5%)**（用于镜头切换首帧瞬移摆位）。
- **ADV v2（2,012 份 `.playable` 的 `m_BlendInDuration` / `m_BlendOutDuration`，单位秒）**：
  - 高度集中于 **`0.17s (10 帧, 671 次)`**、**`0.50s (30 帧, 662 次)`**、**`0.33s (20 帧, 581 次)`**、**`1.00s (60 帧, 425 次)`**、**`0.42s (25 帧, 415 次)`**、**`0.25s (15 帧, 401 次)`**。
  - **对 283 World 编译器的直接启示**：常规动作衔接首选 **`0.33s~0.50s`（20~30 帧）**，情绪缓切或大姿态回待机用 **`1.00s`（60 帧）**，切镜首帧硬切 **`0 帧`**，表情预设切换默认 **`10 帧（0.17s）`**。

---

## §3 目标三：动作衔接、状态转移与角色分型规律（5,260 份全量实测）

全量 Top 100 日常动作、Top 150 状态转移边、Top 100 动作 Markov 转移概率表与 28 人分型矩阵见 [03_motionsequence_transitions_and_types.json](file:///D:/283_World/docs/drama_catalog_v1/motion_driver_full_audit/03_motionsequence_transitions_and_types.json)。

### 3.1 `in → lp → out` 成套调用模式实测统计

统计全部 5,260 份 `_motionsequence.json` 中 **86,825 条序列**、**79,219 次身体动作调用**（覆盖 **2,168 个**唯一 `actionID`）：

| 序列内编排模式 | 出现次数 | 直观含义与官方用法规律 |
|---|---:|---|
| **`single:lp`**（单段循环待机/持续态） | **17,305** | 一句台词直接切入或维持某个 `_lp` 常驻姿态（多为 6 套 `wait01~06_lp` 或情绪持续态） |
| **`in → lp`**（同源进入 + 循环） | **11,435** | **官方最标准的“起势”写法**：同一句台词内先播 `X_in`，无缝接 `X_lp` 保持到后续若干句台词 |
| **`mixed:out → lp`**（上个动作收势 → 回待机循环） | **5,400** | **官方最标准的“收势”写法**：先播上一个情绪动作的 `X_out`，立刻接回 `chara_initial_wait0X_lp` |
| **`single:oneshot`**（单次一次性动作） | **1,818** | 如 `chara_initial_nod*`、`mota_*` 定制演出等无循环动作 |
| **`mixed:in → lp → out → lp`**（单句内完整起-停-收-回待机） | **1,271** | 长台词内一次走完完整三件套并收回到待机 |
| **`mixed:out → in → lp`**（先收前势、再起新势） | **1,244** | 连续切换两种大情绪动作时，官方会显式插入前一个动作的 `_out` 再接下一个的 `_in → _lp`，避免硬切抖动 |

### 3.2 高频动作前后状态转移图谱（A → B Top 15）

官方状态转移呈现极强的**“星型枢纽（Hub-and-Spoke）”结构**：6 套基础站姿待机 `chara_initial_wait01~06_lp` 是中心枢纽，所有情绪与手势动作严格沿 `wait_lp → X_in → X_lp → X_out → wait_lp` 往返：

| 排名 | 前置动作 A | → | 后继动作 B | 总转移次数 | 同句衔接 | 跨句衔接 | 转移语义类型 |
|---:|---|---|---|---:|---:|---:|---|
| 1 | `chara_initial_wait02b_in` | → | `chara_initial_wait02b_lp` | **535** | 532 | 3 | Type 2 害羞/抱臂待机变体 B 起势 |
| 2 | `motion02_happy_in` | → | `motion02_happy_loop` | **456** | 456 | 0 | 灯织系开心动作起势（全员高频借用！） |
| 3 | `chara_initial_wait05b_in` | → | `chara_initial_wait05b_lp` | **406** | 404 | 2 | Type 5 端庄/飒爽待机变体 B 起势 |
| 4 | `motion12_happy_in` | → | `motion12_happy_loop` | **350** | 348 | 2 | 凛世系温和开心动作起势 |
| 5 | `chara_initial_jump01_in` | → | `chara_initial_jump01_loop` | **348** | 347 | 1 | 惊喜/兴奋微跳起势 |
| 6 | `motion09_happy_in` | → | `motion09_happy_loop` | **303** | 303 | 0 | 果穗系元气开心起势 |
| 7 | `chara_initial_jump03_in` | → | `chara_initial_jump03_loop` | **289** | 288 | 1 | 活泼欢呼跳起势 |
| 8 | `motion08_shy_in` | → | `motion08_shy_loop` | **258** | 258 | 0 | 雾子系害羞内敛起势 |
| 9 | `motion03_shy_in` | → | `motion03_shy_loop` | **240** | 239 | 1 | 巡系不好意思挠头/羞怯起势 |
| 10 | **`chara_initial_wait02b_out`** | → | **`chara_initial_wait02_lp`** | **240** | 240 | 0 | **典型收势回枢纽**（变体 B 收回标准 Type 2 待机） |
| 11 | `motion14_angry_in` | → | `motion14_angry_loop` | **219** | 219 | 0 | 甘奈系鼓腮/生气起势 |
| 12 | `motion28_happy_in` | → | `motion28_happy_loop` | **218** | 218 | 0 | 春希系轻快开心起势 |
| 13 | `motion03_happy2_in` | → | `motion03_happy2_loop` | **207** | 207 | 0 | 巡系开心变体 2 起势 |
| 14 | `motion27_shy_in` | → | `motion27_shy_loop` | **200** | 200 | 0 | 羽那系害羞起势 |
| 15 | **`chara_initial_wait05b_out`** | → | **`chara_initial_wait05_lp`** | **195** | 194 | 1 | **典型收势回枢纽**（变体 B 收回标准 Type 5 待机） |

### 3.3 通用 `MotionType (01~06)` 与 28 人专属 `motion01~28_*` 对应规律（打破“一刀切”误区！）

实测发现：**官方并不死板锁死“某角色只能用自己编号的动作”**，而是“主型打底 + 跨型/跨人按戏借用”：

1. **通用动作 `MotionType 01~06` 本型命中率（62.6% ~ 80.7%）**：
   | 官方 `MotionType` | 归属偶像（28 人全覆） | 通用 01~06 调用总次 | 命中本型次数 | **本型匹配率** | 跨型借用特征 |
   |---|---|---:|---:|---:|---|
   | **Type 01（温柔/自然）** | `01`真乃、`10`智代子、`22`小糸、`23`雏菜、`27`羽那、`28`春希 | 3,536 | 2,406 | **68.0%** | 紧张时常借 Type 02，开心时借 Type 03 |
   | **Type 02（文静/内敛）** | `08`雾子、`12`凛世、`15`甜花 | 1,589 | 1,282 | **80.7%** | **本型忠诚度最高**，极少借用外放型动作 |
   | **Type 03（元气/活泼）** | `03`巡、`07`结华、`09`果穗、`11`树里、`14`甘奈 | 3,548 | 2,231 | **62.9%** | 严肃/平静桥段高频借用 Type 01 / 05 |
   | **Type 04（随性/慵懒）** | `05`摩美美、`17`朝日、`20`透、`24`日花 | 2,161 | 1,391 | **64.4%** | 认真谈话时常借用 Type 05 |
   | **Type 05（飒爽/端庄）** | `02`灯织、`06`咲耶、`19`爱依、`21`圆香、`25`美琴、`26`露卡 | 3,046 | 2,183 | **71.7%** | 软化/害羞时偶借 Type 01 / 02 |
   | **Type 06（优雅/大姐）** | `04`恋钟、`13`夏叶、`16`千雪、`18`冬优子 | 2,088 | 1,308 | **62.6%** | 活泼戏借 Type 03，严肃戏借 Type 05 |

2. **28 人专属 `motion01~28_*` 跨人借用率高达 41.3%（本角色命中率仅 58.69%）**：
   - 虽然文件名写了 `motion02_*`（灯织）、`motion21_*`（圆香），但全部是标准 Humanoid 95-DoF 通用骨架，官方剧本组为了丰富表演**频繁跨角色借用气质相近者的专属情绪动作**！
   - **最典型官方跨借 Top 6**：`01`真乃 借 `motion02`灯织（**99 次**）、`06`咲耶 借 `motion02`灯织（**87 次**）、`09`果穗 借 `motion03`巡（**76 次**）、`07`结华 借 `motion14`甘奈（**65 次**）、`26`露卡 借 `motion21`圆香（**60 次**）、`25`美琴 借 `motion21`圆香（**49 次**）。
   - **对 283 World 导演层的红利**：完全不必为每个偶像局限于她自己的 `motionXX_*`，按“**同气质簇共享情绪库**”（如冷静组共用 `motion02/21`、元气组共用 `motion03/09/14`、文静组共用 `motion08/12`）可直接把单角色可用动作池扩容 3~4 倍！

---

## §4 目标四 + 专题破案：防穿模附加轨、`AvatarMask` 与「手部驱动 / 抓物穿模」全解

全量数据见 [04_admot_masks_and_hand_driver_audit.json](file:///D:/283_World/docs/drama_catalog_v1/motion_driver_full_audit/04_admot_masks_and_hand_driver_audit.json)。

### 4.1 全部 140 条 `admot_*` 服装/配饰防穿模附加轨实证规律

全库共 **140 条** `admot_*`（100% 非空引用），按用途分为 3 类：
1. **标准坐姿裙摆防穿模轨（122 条 `admot_dress_sitwait01~06_<4位服装ID>_<2位角色+服装码>.anim` + 1 条定制 `admot_dress_mota_s4303020000_99_17_sit_lp_0020_17sc01.anim` = 123 条）**：
   - **按坐姿型分布**：`sitwait01`（29 条）、`sitwait05`（22 条）、`sitwait03`（21 条）、`sitwait04`（20 条）、`sitwait06`（16 条）、`sitwait02`（14 条）——与 6 套 `chara_initial_sitwait01~06_lp.anim` 一一对应！
   - **覆盖服装类型**：以裙装私服（`sc01` 校服/日常裙、`pl01`/`pl02`/`pl08` 私人便服裙、`jhsh` 制服裙等）为主，涵盖 28 名偶像 + `90`叶月（`admot_dress_sitwait01_0707_90pl01.anim`）。
   - **轨道触发机制实测**：实测解包 `admot_dress_sitwait01_0004_01sc01.anim` 证实：**其 Humanoid 肌肉通道激活数为 `0`，仅包含 `36` 条 Generic 非人形骨骼曲线（直写 `Skirt_*` 等裙摆骨骼），时长 15.0s**；在 ADV v2 `.playable` 中，**100% 放置在无 AvatarMask（`mask=None`）的独立副轨（`Animation Track (1)` / `Animation Track (2)`）**上，直接绑定到服装子节点 Animator，与底轨 `chara_initial_sitwait0X_lp` 同步触发！
2. **非坐姿服装特效/换装/麦克风架轨（13 条 `admot_dress_*`）**：
   - 含 UV 滚动材质动画（`2128_cscn01_uv`、`2239/2240/2293_14plst_uv`、`2248_20fmge_uv`，挂在 `m_dress_*.prefab`）、换装过渡（`0791/0792/2061/2082_vogr*_dresschange`）、UCS 淋浴骨骼/网格（`iuka_00_122shower_ucs_sm/bone`）、以及 ADV v2 麦克风架联动（`184_ringrr_mikestand_ch01/02`）。
3. **配饰附加轨（4 条 `admot_acce_*`）**：挂在 `m_acce_*.prefab`（如 `0791_vogr01_dresschange` 被 57 个配饰预制体复用）。

### 4.2 全部 8 张官方 `AvatarMask` 逐位解码与 2,012 份 `.playable` 实测用途

全部 8 张 `.mask` 均为**纯 Unity Humanoid 13 位部位掩码**（`m_Elements` 骨骼路径表均为 `0` 项，完全依托 Humanoid 标准部位开关），且 **100% 仅用于 ADV v2 `.playable`（及极少量 `s70.playable`）的 `Override` 覆盖轨**：

| 官方 `.mask` 名称 | 13 位 Humanoid 开启部位（精准实测） | ADV v2 命中剧集数 | 命中轨道数 | 轨道内剪辑总次 | 官方最常叠加的 Top 4 剪辑（证明真实用途！） |
|---|---|---:|---:|---:|---|
| **`UpperBody`** | `Body + Head + LeftArm + RightArm + LeftFingers + RightFingers + LeftHandIK + RightHandIK`（屏蔽 Root 与双腿） | **331** | **1,092** | **2,097** | `chara_initial_wait02b`(64)、`wait01_lp`(51)、`wait02_lp`(43)、`motion28_happy_loop`(29) —— **坐着/走路时叠加站姿上半身表演！** |
| **`RightHand`** | **`RightFingers + RightHandIK`（纯右手手指+手腕IK！）** | **184** | **322** | **422** | `chara_initial_takeb_far_in`(17)、`extendhand_05_lp`(15)、`motion01_angry_loop`(14)、`motion27_angry_loop`(12) —— **只取这些动作的右手握拳/伸张手型！** |
| **`LeftShoulder`** | `LeftArm + LeftFingers + LeftHandIK`（整条左臂含手指） | **175** | **488** | **1,078** | `motion91_handsout_in`(32)、`handsout_lp`(27)、`motion12_happy_loop`(23)、`wait06_lp`(23) —— **单左臂递物/抬手/自然垂放！** |
| **`RightShoulder`** | `RightArm + RightFingers + RightHandIK`（整条右臂含手指） | **168** | **528** | **1,354** | `motion91_handsout_lp`(40)、`chara_initial_siteata_r_01_eatlp`(32)、`handsout_in`(29)、`siteata_r_01_waitlp`(24) —— **单右臂吃饭/递物/拿东西！** |
| **`LeftHand`** | **`LeftFingers + LeftHandIK`（纯左手手指+手腕IK！）** | **124** | **203** | **224** | `motion04_happy_loop`(18)、`motion08_angry_loop`(8)、`motion01_angry_loop`(8)、`chara_initial_take`(7) —— **只取左手张开/握拳/抓取手型！** |
| **`BothHands`** | **`LeftFingers + RightFingers + LeftHandIK + RightHandIK`（纯双手手指！）** | **35** | **50** | **94** | `motion01_angry_loop`(6)、`motion01_happy_loop`(5)、`motion10_angry_loop`(5)、`chara_initial_phonewait03_lp`(4) —— **双手同时切换握拳/持手机手型！** |
| **`All`** | `Body + Head + 双腿 + 双臂 + 双手手指 + 双手IK`（仅屏蔽 Root 位移与 FootIK） | **25** | **39** | **33** | `sitwait01_lp`(2)、`wait05_lp`(2)、`clothchecka_in/out` —— **锁死原地根节点覆盖全身姿态** |
| **`Neck`** | `Head`（仅头颈） | **20** | **25** | **18** | `wait02_lp`(4)、`wait06b_lp`(2)、`motion15_wait_a_lp`(2) —— **局部微调头颈朝向** |

---

### 4.3 【专题破案】手部驱动动作全查清：为什么之前抓东西疯狂穿模？官方到底怎么做的？

先说大白话结论：**SCSP 官方并没有做一套“按物体分类的抓杯子/拿笔/握手机专用 `.anim` 手部动作库”，而是靠「遮罩借手型 + 道具挂点约束 + 逐指三节欧拉角偏置微调」三板斧防穿模。**

#### 实测排查证据链（4 条铁证）
1. **铁证 1（常规 `.anim` 已自带全套 40 个手指肌肉曲线，但没有独立 `handpose_*.anim`）**：
   - 全库 17,437 条 `.anim` 中搜索 `handpose` / `grip` 均为 **0 条**；真正与手/持物直接相关的身体动作集中在 `chara_initial_*` 家族中（均为全身 Humanoid 剪辑，实测 `m_MuscleClip` 激活满额 **137 通道**，含左右手全部 40 个手指屈伸肌肉）：
     - **递物 / 伸手 / 拿取**：`chara_initial_takeb_far_in/lp`、`chara_initial_takeb_open`、`chara_initial_extendhand_05_in/lp`、`motion91_handsout_in/lp/out`、`motion91_rhandout_in/lp/out`、`motion91_rhandforward_in/lp/out`、`chara_initial_give_d_l_06_lp/out`
     - **持手机 / 打电话（97 条）**：`chara_initial_phone01~06_in/lp/out`、`chara_initial_sitphonewait01~06_in/lp/out`、`chara_initial_phonecall_sit02`
     - **喝水 / 饮食（39 条）**：`chara_initial_drinkr_01~03_in/lp/out`、`chara_initial_drinkl_01_in/lp`、`chara_initial_siteata_r_01_eatin/eatlp/eatout/waitlp`
     - **握麦 / 拿伞 / 写字 / 抱盒 / 手工**：`chara_initial_micl/micr/micw*_in/lp`（34 条）、`chara_initial_umbrellaa_hand_in/lp/out`（9 条）、`chara_initial_deskwritea_lp/stop`、`chara_initial_handworksa~d`、`mot_s43_02030000_99_boxhold_lp`、`chara_initial_watergun_bothhand*/onehand*`（21 条）
2. **铁证 2（ADV v1 的 `handIK` 实测已基本废弃；ADV v1 靠 `AttachBoneObject` 硬锁手骨 + `handPose` TextAsset）**：
   - 5,260 份 `_motionsequence.json`（86,825 条序列）中仅 **19 条** 出现非空 `handIK` 数组，且抽查全部样本均为 `leftTarget: -1, rightTarget: -1`（未指定目标的编辑器残留空键）。
   - `dump-2.19.1.cs` 实证：ADV v1 / Live 持物由 **`PRISM.AttachBoneObject`** 驱动——把 `attachObject` 挂到 `HumanBodyBones bone` + `(offsetPos, offsetRot)`，并在 `_lateUpdate()` 中执行 `ToHandValue()` 将 `handTransform` 字典里的每根手指本地旋转强行覆写为目标握持姿势（彻底绕开原身体动画的手指曲线）。
3. **铁证 3（ADV v2 靠 `RightHand/LeftHand/BothHands.mask` 借手型 + `DramaSceneProps` 挂道具）**：
   - 如 §4.2 表所示，ADV v2 在 **184 篇** 剧集使用 `RightHand.mask`、**124 篇** 使用 `LeftHand.mask`、**35 篇** 使用 `BothHands.mask`，在 **Override 轨** 上直接播放 `motion01_angry_loop`（握紧拳头）、`chara_initial_takeb_far_in`（抓取弧度）、`motion04_happy_loop`（舒展张开）等全身剪辑，**只截取其中的手指与 HandIK 通道**，叠加到任何坐姿/站姿上；道具 `ob_*` 则通过 **`DramaSceneProps`** 身上的 Unity `ParentConstraint` 跟随手掌运动。
4. **铁证 4（真正消灭手指穿模的终极绝招：`HumanoidTransformOffsetTrack` 逐指三节微调！）**：
   - `dump-2.19.1.cs` 实证：`PRISM.Interactions.FingersTransformRotationOffset` 定义了 5 根手指（`thumb / index / middle / ring / little`）× 每指 3 节（`proximal / intermediate / distal`）的 `Vector3` 旋转偏置，挂载在 **`HumanoidTransformOffsetTrack`** 顶层轨上。
   - **实测抽样 150 篇 ADV v2 主剧 `.playable`**：**150 / 150（100%）** 都挂载了 `HumanoidTransformOffsetPlayableAsset`，其中 **92 / 150（61.3%，共 536 个片段）** 显式填写了**非零手指关节偏转角**！例如 `s10_30100900_01.playable` 实测记录：`leftFingers.thumb.proximal=[-30°,0,-12°]`, `index=[0,0,+10°]`, `rightFingers.thumb=[0,0,-51°]`, `index=[0,0,-26°]`, `middle=[0,0,-18°]`——这正是官方在把 `ob_*` 道具挂到手掌后，为贴合杯身/书脊/伞柄尺寸而逐指收紧或外扩、消除手指插进物体的标准做法！

#### 给 283 World Unity 6 抓物防穿模的直接落地方案
如果要在 283 World 里让偶像拿马克杯、手机、台本不穿模，**不要指望单靠找一条“万能抓物 `.anim`”解决**，直接照抄 SCSP ADV v2 官方三步法：
1. **底层选臂型**：全身播站/坐待机，单臂叠 `RightShoulder.mask` / `LeftShoulder.mask` 播持物手臂轨（如 `chara_initial_drinkr_01_lp` / `chara_initial_phone01_lp` / `motion91_handsout_lp`）。
2. **中层借手型**：若原动画手指太松或太紧，在更高一层叠 `RightHand.mask` / `LeftHand.mask`（仅 `Fingers + HandIK`）借用 `motion01_angry_loop`（紧握）或 `chara_initial_takeb_far_lp`（半握）。
3. **顶层 LateUpdate 逐指微调 + 道具挂载**：在 `PrismDramaCharacterRig` 的 `LateUpdate`（PlayableGraph 评估之后）增加一个轻量 **`FingersTransformRotationOffset` 预设表**（按道具类型标定一套 5指×3节 的固定角度偏置，如 `Grip_Mug`、`Grip_Phone`、`Grip_Script`），并将道具以 `ParentConstraint` 挂到 `RightHand`/`LeftHand` 标定偏移点上——一套标定全员 28 人 Humanoid 通用，彻底根治手指穿模！

---

## §5 目标五：动作语义反查底座与孤立动作清册

全量 2,168 个 ADV v1 驱动动作语义字典与孤立清册见 [05_semantic_alignment_and_orphans.json](file:///D:/283_World/docs/drama_catalog_v1/motion_driver_full_audit/05_semantic_alignment_and_orphans.json)。

### 5.1 语义对齐覆盖率汇总
- **ADV v1 实际被调用的唯一身体动作**：**2,168 个**
  - 成功自动对齐 **5,133 份中文剧本台词**：**2,073 个（95.6%）**（其余 95 个仅出现在无对白开场/过场或最新未汉化 `s70` 中）
  - 成功对齐同帧 `actDataFace` 表情动作（如 `00_Blink`/`00_SmileIn`/`00_Serious`）：**2,054 个（94.7%）**
  - 成功对齐同帧 `customFaceAct` 的 `Preset_*` 离散表情预设（共 41 种 `Preset_*`，累计 3,440 次调用）：**770 个（35.5%）**

### 5.2 高频日常动作语义反查底座精粹表（Top 25，严禁按文件名猜义，全部台词实证）

| 排名 | 官方 `actionID` | 调用次 | 覆盖集数 | 最高频角色（Top 2） | 同帧高频表情 / `Preset_*` | 实测最典型中文台词样本（来自 5,133 份汉化剧本，完整 3 句见 JSON） |
|---:|---|---:|---:|---|---|---|
| 1 | `chara_initial_wait05_lp` | 3,974 | 1,609 | 绯田美琴(384) / 白濑咲耶(356) | `00_Blink` / `Preset_Reset_00` | 「一定会成为很好的经验—— 怎么样，愿意做吗？」（飒爽端庄型常驻站姿） |
| 2 | `chara_initial_wait01_lp` | 3,938 | 1,523 | 市川雏菜(408) / 福丸小糸(364) | `00_Reset` / `Preset_Reset_00` | 「当然愿意啦！请多关照，制作人！ 还有——」（温柔自然型常驻站姿） |
| 3 | `chara_initial_wait03_lp` | 3,805 | 1,462 | 小宫果穗(497) / 大崎甘奈(417) | `00_Reset` / `Preset_Reset_00` | 「好，到这里！ 真乃……！好厉害，进步好大哦！」（元气活泼型常驻站姿） |
| 4 | `chara_initial_wait02_lp` | 2,620 | 1,153 | 幽谷雾子(364) / 杜野凛世(349) | `00_Blink` / `Preset_Reset_00` | 「啊，好的……！ 怎么了，灯织同学……？」（文静内敛型常驻站姿） |
| 5 | `chara_initial_wait06_lp` | 2,051 | 852 | 有栖川夏叶(382) / 桑山千雪(311) | `00_Reset` / `Preset_Reset_00` | 「哈哈，我就猜到你会这么说 练习室已经给你们空出来了」（优雅大姐型常驻站姿） |
| 6 | `chara_initial_wait04_lp` | 2,012 | 932 | 七草日花(331) / 芹泽朝日(238) | `00_Blink` / `Preset_Reset_00` | 「话说回来 真的要那样来吗——？」（随性慵懒型常驻站姿） |
| 7 | `chara_initial_wait02b_lp` | 805 | 611 | 杜野凛世(58) / 樱木真乃(51) | `00_Blink` / `Preset_Up_00` | 「组、组合活动……吗？」（拘谨/小紧张站姿变体 B，常由 `wait02b_in` 切入） |
| 8 | `chara_initial_wait05b_lp` | 707 | 587 | 白濑咲耶(86) / 西城树里(82) | `00_Blink` / `Preset_Reset_00` | 「真乃，刚才那个地方 我想跟你商量一下……」（认真商讨/沉稳站姿变体 B） |
| 9 | `motion02_happy_loop` | 627 | 513 | 樱木真乃(33) / 风野灯织(30) | `00_Blink` / `Preset_Surprise_00` | 「我……为了成为偶像一直在练习 ……今后也会一直这样下去」（克制欣喜/坚定微笑） |
| 10 | `chara_initial_wait02b_in` | 549 | 443 | 樱木真乃(30) / 杜野凛世(27) | `00_Blink` / `Preset_Up_00` | 「组、组合活动……吗？」（`wait02b` 起势段，97% 紧接 `wait02b_lp`） |
| 11 | `chara_initial_wait02c_lp` | 510 | 342 | 杜野凛世(91) / 幽谷雾子(40) | `00_Blink` / `Preset_Reset_00` | 「那、那个……我是樱木真乃 请多关照……！」（初次见面/羞怯低姿态站姿 C） |
| 12 | `motion02_happy_in` | 476 | 403 | 樱木真乃(23) / 风野灯织(18) | `00_Blink` / `Preset_Surprise_00` | 「我……为了成为偶像一直在练习 ……今后也会一直这样下去」（`motion02_happy` 起势） |
| 13 | `chara_initial_jump01_loop` | 447 | 368 | 福丸小糸(16) / 樱木真乃(8) | `00_Blink` / `Preset_Surprise_00` | 「嗯，是啊……！ 为了学园祭能成功……」（惊喜振奋微跳持续态） |
| 14 | `motion12_happy_loop` | 444 | 386 | 杜野凛世(57) / 樱木真乃(10) | `00_Blink` / `Preset_Surprise_00` | 「被抓到的时候有没有受伤？ 得在鬼来之前赶紧逃…………」（温和关怀/微喜持续态） |
| 15 | `motion08_shy_loop` | 422 | 360 | 幽谷雾子(70) / 福丸小糸(12) | `00_Blink` / `Preset_Reset_00` | 「那个，我虽然才刚刚开始当偶像， 但我会努力跟上你们俩的，全力以赴！」（羞怯谦逊） |
| 16 | `chara_initial_wait05b_in` | 416 | 365 | 西城树里(27) / 白濑咲耶(21) | `00_Blink` / `Preset_Reset_00` | 「真乃，刚才那个地方 我想跟你商量一下……」（`wait05b` 起势段） |
| 17 | `chara_initial_jump01_in` | 386 | 337 | 福丸小糸(13) / 风野灯织(4) | `00_Blink` / `Preset_Surprise_00` | 「嗯，是啊……！ 为了学园祭能成功……」（`jump01` 起跳段） |
| 18 | `chara_initial_jump03_in` | 370 | 306 | 小宫果穗(14) / 八宫巡(12) | `00_SmileIn` / `Preset_Up_00` | 「好，到这里！ 真乃……！好厉害，进步好大哦！」（元气大幅欢呼起跳） |
| 19 | `chara_initial_jump03_loop` | 362 | 300 | 小宫果穗(16) / 八宫巡(10) | `00_SmileIn` / `Preset_Up_00` | 「好，到这里！ 真乃……！好厉害，进步好大哦！」（元气欢呼持续态） |
| 20 | `motion12_happy_in` | 362 | 321 | 杜野凛世(38) / 樱木真乃(6) | `00_Blink` / `Preset_Surprise_00` | 「被抓到的时候有没有受伤？ 得在鬼来之前赶紧逃…………」（`motion12_happy` 起势） |
| 21 | `motion13_happy_loop` | 285 | 209 | 有栖川夏叶(78) / 黛冬优子(8) | `00_Blink` / `Preset_Reset_00` | 「是啊 我们加上制作人，不是六个人吗！」（爽朗自信大姐型开心） |
| 22 | `chara_initial_wait02b_out` | 281 | 249 | 樱木真乃(23) / 幽谷雾子(23) | `00_Blink` / `Preset_ResetEyebrow_00` | 「对不起灯织同学……！ 那个，是刚才那个地方对吧……」（紧张缓和收势） |
| 23 | `chara_initial_wait04_other_lp` | 279 | 161 | 七草日花(46) / 浅仓透(38) | `00_Reset` / `Preset_ResetEyebrow_00` | 「啊哈哈， 没关系的，制作人」（随性歪身/另类站姿待机） |
| 24 | `chara_initial_wait04c_lp` | 278 | 243 | 芹泽朝日(35) / 浅仓透(27) | `00_Blink` / `Preset_Sad_00` | 「诶——……？ 请不要把我卷进来好吗——」（嫌麻烦/无奈随性站姿 C） |
| 25 | `motion02_sad_loop` | 276 | 241 | 风野灯织(18) / 白濑咲耶(13) | `00_Blink` / `Preset_Sad_00` | 「（她一定觉得……不想跟我这样的人一起吧）」（低落自责/忧伤持续态） |

*(其余 Top 26 ~ Top 2,168 全部完整语义条目含 Top 5 角色、Top 5 表情、Top 5 `Preset_*` 与 3 句典型中文台词，均已落盘至 `05_semantic_alignment_and_orphans.json`。)*

### 5.3 无驱动引用的孤立剧情角色动作清册（全部标为 **`待 Unity 抽帧`**）

经全库四管线与静态依赖图交叉核销，属于日常剧情角色动作池（`chara_initial_*`、`motionXX_*`、`mota_*`）且在 ADV v1、ADV v2、拍照表及全库 `dependencies` 中均为 **0 引用**的孤立动作共精确 **22 条**：

- **通用坐姿观望缺失项（3 条）**：`chara_initial_sitwatch02_lp.anim`、`chara_initial_sitwatch03_lp.anim`、`chara_initial_sitwatch05_lp.anim`（`01`/`04`/`06` 均有剧集调用，`02`/`03`/`05` 未被官方剧情调用，但作为完整 6 型坐姿窗外眺望补件极有复用价值，标为 **`待 Unity 抽帧`**）。
- **765PRO 联动角色未调用情绪片段（19 条）**：`motion78_angry_loop`、`motion78_sad_in/loop`、`motion78_wait_a_lp`、`motion79_angry_loop`、`motion79_wait_a_lp`、`motion80_angry_loop`、`motion80_sad_in/loop`、`motion80_wait_a_lp`、`motion81_wait_a_lp`、`motion83_sad_in/loop`、`motion85_wait_a_lp`、`motion86_angry_loop`、`motion87_angry_loop`、`motion88_happy_in` 等（共 19 条，均归入 `05_semantic_alignment_and_orphans.json` 清册标为 **`待 Unity 抽帧`**）。

---

## §6 机器可读全量 JSON 产出清单

全部 5 份结构化审计 JSON 已落盘至 `D:\283_World\docs\drama_catalog_v1\motion_driver_full_audit\`：

1. [01_asset_4bucket_catalog.json](file:///D:/283_World/docs/drama_catalog_v1/motion_driver_full_audit/01_asset_4bucket_catalog.json) —— 全库 17,437 `.anim` / 8 `.mask` / 282 `.controller` / 140 `admot_*` / 4,810 `.playable` 精确 4 桶分拣总账、跨管线复用矩阵、896 组角色动作 `in/lp/out` 完整与残缺家族全清单。
2. [02_driver_architecture_audit.json](file:///D:/283_World/docs/drama_catalog_v1/motion_driver_full_audit/02_driver_architecture_audit.json) —— 三大管线 IL2CPP 核心类字段、`scenarioac` / `faceanimationdrama`（38 层）解码结果、ADV v2 7 层轨道优先级、混合时长分布、以及 `HumanoidTransformOffset`（逐指偏置）150 篇 ADV v2 + 150 份拍照实测抽样。
3. [03_motionsequence_transitions_and_types.json](file:///D:/283_World/docs/drama_catalog_v1/motion_driver_full_audit/03_motionsequence_transitions_and_types.json) —— 5,260 份 `_motionsequence.json` 全量统计、Top 100 高频日常动作、`in→lp→out` 模式分布、Top 150 状态转移边、Top 100 动作 Markov 转移概率图、`MotionType 01~06` 与 28 人专属动作借用矩阵、`actTable` 451 条全表及 `handIK` 19 条全样本。
4. [04_admot_masks_and_hand_driver_audit.json](file:///D:/283_World/docs/drama_catalog_v1/motion_driver_full_audit/04_admot_masks_and_hand_driver_audit.json) —— 8 张 `AvatarMask` 13 位 Humanoid 解码与 2,012 份 `.playable` 全量轨道/剪辑命中清单、140 条 `admot_*` 完整目录与 ADV v2 坐姿共现表、代表性 `.anim` 137 通道曲线与 `ob_*` 道具预制体实测。
5. [05_semantic_alignment_and_orphans.json](file:///D:/283_World/docs/drama_catalog_v1/motion_driver_full_audit/05_semantic_alignment_and_orphans.json) —— 全量 2,168 个 ADV v1 驱动动作语义底座（频次 + Top 5 角色 + Top 5 `actDataFace` + Top 5 `Preset_*` + 最典型 3 句中文台词）及 22 条零驱动引用孤立剧情角色动作清册（`待 Unity 抽帧`）。
