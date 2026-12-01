# 283 World 动作驱动系统 · M1 双层契约 Schema 冻结规范与 ADV v2 道具参考实证

- **冻结日期**：2026-11-29
- **作业红线核验**：100% 纯离线只读提取 + Schema/样例落盘与自动化校验；**未启动 `Unity.exe`**，未破坏既有 `tools/prism_drama_compiler/` 单测与 `v1.0`/`v2.0` 回归资产。
- **核心前提（M0 签收结论 + Step 1 官方样本实证全部吸收）**：
  - 锁死 **Mode B 掌长缩放（`palmScale`）**，不强制施加 `fingerCurlScale`（保留为默认 `1.0` 的可选参数）；
  - 锁死 **纯手指遮罩（`RightFingersOnly`/`LeftFingersOnly`/`BothFingersOnly`，`allowHandIK: false`）**；
  - 锁死 **`Hips` 级持久 `admot_dress_sitwait*` + L1-B 布料裙摆静音（保留头发/领结物理）**；
  - 锁死 **世界尺度 `1.0×` 道具（严禁 `SetParent` 到手骨）+ `12°` 腕部俯抓仰角 + 绕桌进退场弧 + 自动下降对齐放杯帧 + `G7`（`32 mm` 袖口包络）桌面 3D 防穿门禁**；
  - 吸收 Step 1 实证：把顶层逐骨微调正式定型为 **`humanoidOffsetEvents`**（支持单手/双手 15 指 + `spine`/`chest`/`upperChest`/`shoulder`/`upperArm`/`lowerArm`/`hand`，同时**硬禁止 `hips`/`neck`/`head`** 以零冲突保护根运动与视线通道）。

---

## §0 遗留风险、边界与一期红线（先列未尽项）

1. **M1 仅冻结契约与黄金样例，M4 编译器与 M5 Unity 内核尚未改写**：
   - 现有 `compile_drama.py`（v2.0）与 `PrismDirectorRuntime.cs` 仍按旧版执行；`golden_01/02/03` 的 `v2.1` 时间轴为手工/M0 实测对齐的黄金契约样例，待 **M4** 实现 `v1.1 → v2.1` 自动编译，**M5** 实现 Unity 7 层正式播发。
2. **双手共持刚体道具的精确对位留待 M3/M4 补齐**：
   - Step 1 证实官方在拿手机、双页文件、翻开笔记本时确实存在双手 15 指同时微调（5 个片段），因此 M1 Schema 已预留 `hand: "both"`、`BothFingersOnly` 与 `leftFingers + rightFingers` 字段；但 M0 只实测验证了单手拿马克杯，**双手同步约束（副手跟随主手道具第二锚点）**须在 M3 标定手机/台本时实测落地。
3. **非马克杯道具的 15 指角度仍为官方参考占位，未做 Unity 3 体型肉眼终验**：
   - [golden_grip_catalog_v1.json](file:///D:/283_World/tools/prism_drama_compiler/samples_m1/golden_grip_catalog_v1.json) 中仅 `Grip_Mug_R_ob10560` 标为 `m0_3body_verified`；手机与台本预设均显式标为 `adv2_reference_pending_m3_calib`，待 M3 在小糸/冬优子/咲耶三体型上实拍过关。
4. **`golden_02_walkin_turn` 的转身剪辑 hash 为 M2 编目槽位**：
   - 既有 `actions_v1.catalog.json` 仅有 45 个片段，尚未编目 `chara_initial_turn_r90` 的完整抽帧记录，待 M2 增量编目补全真实 hash 与根位移曲线。
5. **一期范围硬锁死**：一期只做离线确定性 60fps 剧情闭环；`InterruptToOut` / `SendLive*` 实时交互接口保持冻结不动，二期再包。

---

## §1 Step 1 实证：15 篇官方 ADV v2 真实 `ob_*` 道具剧集样本对照

全量原始抽取数据落盘于 [06_adv2_prop_grip_samples.json](file:///D:/283_World/docs/drama_catalog_v1/motion_driver_full_audit/06_adv2_prop_grip_samples.json)（从缓存中筛选出 79 篇杯饮、166 篇手机、76 篇纸张台本、87 篇书本剧集，按道具多样性精选 15 篇深度解码）。

### 1.1 关键结构发现（为什么必须跑这一步再冻结 Schema？）

1. **官方 `HumanoidTransformOffsetPlayableAsset.behaviour` 完整包含 16 组槽位**（绝不只是手指！）：
   - 躯干与头颈（6 槽）：`hips`、`spine`、`chest`、`upperChest`、`neck`、`head`
   - 左臂与左手（5 槽）：`leftShoulder`、`leftUpperArm`、`leftLowerArm`、`leftHand`、`leftFingers`
   - 右臂与右手（5 槽）：`rightShoulder`、`rightUpperArm`、`rightLowerArm`、`rightHand`、`rightFingers`
2. **实测这 15 篇持物剧集共含 `1,037` 个非零偏置片段**：
   - **手指偏置**：单右手 `46` 次、单左手 `27` 次、**双手同时 `5` 次**（手机、文件、翻开笔记本）；
   - **非手指骨骼偏置高频命中**：`head`(414)、`neck`(286)、**`chest`(112)、`rightLowerArm`(89)、`rightShoulder`(81)、`upperChest`(71)、`rightHand`(68)、`leftLowerArm`(68)、`rightUpperArm`(67)、`leftShoulder`(59)、`spine`(51)、`leftHand`(38)、`leftUpperArm`(37)**、`hips`(14)。
   - **直接修正 M1 设计**：如果 M1 只做 `fingerOffsetEvents`，就会漏掉官方高频使用的“拿书/拿茶杯时微低胸腔 `chest/spine`、微旋肩肘腕避穿模”能力！但同时官方大量用它拧 `head`/`neck` 会与我们的 `_IrisUV` LookAt 冲突，因此 M1 正式将底层槽位定为 **`humanoidOffsetEvents`（含 `leftFingers` / `rightFingers` + `upperBodyOffsets`，且在 Schema 层硬禁止 `hips`/`neck`/`head`）**。
3. **遮罩使用频率（15 篇样本内）**：`RightShoulder`(13) > `LeftShoulder`(11) > `UpperBody`(10) > `RightHand`(7) > `LeftHand`(5) > `Neck`(3) > `BothHands`(1)。证实“**单臂遮罩叠持物动作 + 纯手遮罩借基础手型 + 顶层逐骨偏置微调**”是官方唯一标准范式。

### 1.2 15 个典型官方样本精简对照表

| 类别 | 剧集编号 | 实测 `ob_*` 道具 | 底轨典型动画 | 叠加 `AvatarMask` 与代表剪辑 | 手指偏置（L/R/双） | 是否动脊柱/手臂（高频骨） |
|---|---|---|---|---|---|---|
| **杯饮** | `s10_30300800_03` | `ob_30765_milktea.fbx` | `sitwait03_lp`, `deskelbow_wait01_lp` | `R/LShoulder`(`drinkW_lp`), `R/LHand`(`takeC01_lp1`, `take`) | `0 / 2 / 0` | **是**：`chest/spine/upperChest` + 双肩臂腕 |
| **杯饮** | `s10_30800800_01` | `ob_10230_cup.fbx` | `motion91_sit_a_lp` | `UpperBody`(`sitreadA01_turnlp`), `R/LShoulder`(`HandsOut_in`) | `0 / 1 / 0` | **是**：`chest(10)/upperChest(6)` + 双肩/前臂 |
| **杯饮** | `s10_31401000_03` | `ob_30113_teacupill.fbx` | `motion91_wait_a_lp`, `walk_frontstop01` | `RShoulder`, `RHand`(`motion08_angry_loop`), `UpperBody`(`phonewait02_in`) | `0 / 1 / 0` | **是**：`spine(4)/chest(4)` + 右大小臂/手腕 |
| **杯饮** | `s10_31601000_02` | `ob_30112_teapot.fbx`, `ob_30113_teacupill.fbx` | `chara_initial_sitwait06_lp` | `R/LShoulder`, `Neck` | `0 / 8 / 0` | **是**：`chest(9)/spine(7)/upperChest(7)` + 右全臂(8~9) |
| **手机** | `s10_30100900_01` | `ob_30220_manosmp.fbx` | 站姿/手机待机 | `BothHands`, `LeftShoulder`, `UpperBody` | **`5 / 0 / 1`** | **是**：双肩 + 双前臂（手持看屏姿态） |
| **手机** | `s10_30300900_02` | `ob_30040_megurusmp.fbx`, `ob_30460_p_smp.fbx` | 站姿对话 | `R/LHand`, `R/LShoulder`, `UpperBody` | `1 / 2 / 0` | **是**：`chest` + 右肩/左前臂/右手腕 |
| **手机** | `s10_30300900_03` | `ob_30042_megurusmpblack.fbx`, `ob_30460_p_smp.fbx` | 站姿对话 | `R/LHand`, `RShoulder`, `UpperBody`, `Neck` | `2 / 4 / 0` | **是**：`chest` + 双肩/右前臂 |
| **手机** | `s10_30500900_02` | `ob_30250_mamimismp.fbx`, `ob_30460_p_smp.fbx` | `motion91_WalkStop` | `RShoulder`(`phonecall05_lp`), `RHand`(`phonecall_take`), `LShoulder` | `0 / 2 / 0` | **是**：`spine(5)/chest(5)/upperChest(4)` + 右手腕(6)/右臂 |
| **纸张/台本** | `s10_30300900_01` | `ob_30030_schedulepaper.fbx` | `motion91_sit_a_lp`, `wait_a_lp` | `RShoulder`(`RhandOut_in`), `LHand`(`drinkW_lp`), `UpperBody` | `1 / 0 / 0` | **是**：`chest(21)/spine(4)` + 右肩臂腕 |
| **纸张/台本** | `s10_30601000_03` | `ob_10613_document03.fbx`, `ob_30030_schedulepaper.fbx` | `sit_a_lp`, `walk_frontstop01` | `R/LShoulder`(`HandsOut_in`), `RHand`(`motion08_angry_loop`) | **`1 / 1 / 1`** | **是**：`upperChest(20)` + 双前臂(7~8)/双肩 |
| **纸张/台本** | `s44_01020103_00` | `ob_10610_document_normal.fbx`, `ob_30030_schedulepaper.fbx` | `sitwait01_lp`, `sitphonewait04_lp` | `UpperBody`(`sitreadA01_in`) | **`0 / 0 / 2`** | **是**：`chest(5)/hips(3)` + 双肩臂 |
| **书本** | `s10_30201000_02` | `ob_30090_bookbandle.fbx`, `ob_30200_opennotebook.fbx` | `sitwait05_lp`, `turnA_05` | `UpperBody`(`HandsOut_lp`), `RShoulder`(`give_a_01_lp`) | **`11 / 15 / 0`** | **是**：`chest(14)/spine(7)` + 双全臂与双腕(14~19) |
| **书本** | `s10_30500900_01` | `ob_10460_magazine.fbx` | `wait04_other_lp`, `walkout_R_04` | `R/LShoulder`(`HandsOut_in/lp`), `R/LHand`(`happy/sad_loop`) | `2 / 0 / 0` | **是**：`upperChest(4)/spine(2)/chest(2)` + 双臂 |
| **书本** | `s10_30701000_02` | `ob_10340_scenariobook01.fbx`, `ob_10342_scenariobook03.fbx` | `walk_frontstop02`, `wait05_lp` | `UpperBody`(`sitread02_lp`), `RShoulder`(`give_d_R_02_in`) | **`4 / 10 / 0`** | **是**：`spine(2)/chest(2)` + 双前臂/双腕 |
| **书本** | `s10_31201000_01` | `ob_30202_opennotebook02.fbx` | `sitwait02_lp`, `CrossArms_lp` | `UpperBody`(`sitphone02_in`), `RShoulder`(`sitwavehands02_in`) | **`0 / 0 / 1`** | **是**：`upperChest(2)` + 双大小臂/双腕 |

---

## §2 冻结的 7 层单帧执行顺序与通道所有权矩阵

Unity `PrismDramaCharacterRig`（M5）与 Python 编译器校验器（M4）严格遵守以下 **唯一执行顺序与通道归属铁律**：

| 执行次序 | 驱动层（Timeline 字段） | 唯一拥有的骨骼 / 通道 | 硬性互斥与防穿模规则 |
|---:|---|---|---|
| **1** | **Layer 0 全身底轨** (`bodyEvents`) | `Hips` 根位移/旋转 + 全身基线姿势 + `ApplyFootIK` | 唯一允许驱动 `Hips` 根运动的层；`humanoidOffsetEvents` 禁写 `hips` |
| **2** | **Layer 1~2 遮罩叠加轨** (`overlayEvents`) | `UpperBody` / `LeftShoulder` / `RightShoulder` / `LeftFingersOnly` / `RightFingersOnly` / `BothFingersOnly` / `Neck` | **`allowHandIK` 强制为 `false`**；手型层只准用纯手指遮罩（防拽腕）；`Neck` 遮罩严禁与 `lookAtEvents` 时间重叠 |
| **3** | **Layer 3A 短时单臂 IK** (`armIkEvents`) | 仅接触窗内的 `UpperArm` + `LowerArm` + `Hand` | 必须同时对大臂、小臂与肘部极向量按 `ikW` 平滑 Slerp；`maxReachRatio ≤ 0.96`；空手进退场走 C1 绕桌弧，接触帧前后 `+18 mm` 垂直起落；`orientSlerpFrames ≥ ikHalfWindowFrames` |
| **4** | **Layer 4 逐骨偏置微调** (`humanoidOffsetEvents`) | 15 指（经 `HumanBodyBones` 解析，绕过 `RightRing`/`LeftRing`）+ 可选 `upperBodyOffsets`（脊柱/胸/肩/臂/腕） | **Schema 硬禁止 `hips` / `neck` / `head`**；`fingerCurlScale` 默认 `1.0`（不强制缩放） |
| **5** | **Layer 3B 世界空间道具同步** (`propTimelineEvents`) | 场景根级道具世界坐标与旋转（`worldScaleLocked: [1,1,1]`） | **严禁 `SetParent` 到手骨**；统一走 **Mode B 掌长缩放公式** $\mathbf{P}_{\text{world}} = \mathbf{P}_{\text{Hand}} + \mathbf{R}_{\text{Hand}}(s\cdot \mathbf{p}_{\text{palm}} + \mathbf{p}_{\text{prop}})$；液体道具启用 `uprightConstraintWeight`（0.95 持行 / 0.78 啜饮） |
| **6** | **Layer 6~7 视线、表情、口型与扭转骨** (`lookAtEvents` + `faceEvents` + `faceactEvents` + `lipEvents`) | `Neck`(35%) + `Head`(65%) + 克隆材质 `_IrisUV` + 5 通道 BlendShape + `ApplyTwistBones()` + 头部 `ParentConstraint` | **`boneRotationForbidden: true`（严禁旋转 `EYE_L/R` 骨骼）**；唯一拥有 `Neck`/`Head` 转向权 |
| **7** | **Layer 5 二级链物理与坐姿裙摆** (`dressAdditiveEvents` + L1-B 物理) | 头发/刘海/领结走 `PrismClothAndColliderDriver.StepOfflineFrame()`；坐姿裙摆由 `Hips` 级持久 `admot_dress_sitwait*` 独占 | `dressAdditiveEvents` 强制 `bindBone: "Hips"`、`muteClothSkirtGroups: true`、`keepHairNecktieClothActive: true` |

---

## §3 固化进 M1 的 M0 物理与人机常量

1. **基准角色与 Mode B 掌长缩放**：以 `18` 冬优子（163cm，世界掌长 `0.05932 m`）为基准，$s = L_{\text{actor}} / 0.05932$ 仅缩放解剖挂点 `pPalmRefM`，刚体偏移 `pPropFixedM` 恒定不缩放，实测跨 148cm~175cm 误差收敛至 `0.33 mm`。
2. **手掌自然坐标系 + `12°` 腕部俯抓仰角**：道具标定不依赖底动画世界姿态，直接在 `(LittleProx→IndexProx, Wrist→Knuckles, PalmOut)` 局部正交架中固化 `12°` 腕部仰角，自动抬离小指与长袖袖口。
3. **桌面拿放三级对位**：`≤ 3 cm` 走 `tier1_actorAnchor`（零 IK）；`3~18 cm` 且伸展 `≤ 96%` 走 `tier2_shortArmIk`（12 帧 IK + 16 帧朝向 Slerp + 下降段自动搜寻桌高穿越帧 `autoHeightCrossing`）；`> 18 cm` 或超伸展则硬拦截 `PROP_OUT_OF_REACH` 降级 `tier3_cutawayOrHandheld`。
4. **桌面防穿硬门禁 `G7`（`tabletopClearanceG7`）**：凡引用 `surfaceId` 的桌面拿放演出，强制开启 `G7`，按**袖口半径 `32 mm`、手腕 `18 mm`、小指掌沿 `12 mm`、手指 `4.5 mm`**对桌面 3D 包围盒做全窗口检测，要求 `minAllowedClearanceMm ≥ 0.0`。

---

## §4 产出文件与自动化校验总账

- **三大冻结 Schema（JSON Schema Draft 2020-12，100% 向后兼容 `v1.0`/`v2.0`）**：
  1. 导演意图层（`v1.0` + `v1.1`）：[prism_drama_script.schema.json](file:///D:/283_World/docs/prism_drama_script.schema.json)
  2. 7 层编译驱动层（`v2.0` + `v2.1`）：[prism_drama_timeline.schema.json](file:///D:/283_World/docs/prism_drama_timeline.schema.json)
  3. 动作家族与手型预设契约：[prism_motion_and_grip_catalog.schema.json](file:///D:/283_World/docs/prism_motion_and_grip_catalog.schema.json)
- **Step 1 官方 ADV v2 道具参考 JSON**：[06_adv2_prop_grip_samples.json](file:///D:/283_World/docs/drama_catalog_v1/motion_driver_full_audit/06_adv2_prop_grip_samples.json)
- **3 组 M1 黄金样例 + 1 份预设词典样本**（`D:\283_World\tools\prism_drama_compiler\samples_m1\`）：
  - 站聊：[golden_01_standing_chat_script.json](file:///D:/283_World/tools/prism_drama_compiler/samples_m1/golden_01_standing_chat_script.json) / [golden_01_standing_chat_timeline_v2_1.json](file:///D:/283_World/tools/prism_drama_compiler/samples_m1/golden_01_standing_chat_timeline_v2_1.json)
  - 走入转身：[golden_02_walkin_turn_script.json](file:///D:/283_World/tools/prism_drama_compiler/samples_m1/golden_02_walkin_turn_script.json) / [golden_02_walkin_turn_timeline_v2_1.json](file:///D:/283_World/tools/prism_drama_compiler/samples_m1/golden_02_walkin_turn_timeline_v2_1.json)
  - 坐沙发拿杯说话：[golden_03_sofa_mug_talk_script.json](file:///D:/283_World/tools/prism_drama_compiler/samples_m1/golden_03_sofa_mug_talk_script.json) / [golden_03_sofa_mug_talk_timeline_v2_1.json](file:///D:/283_World/tools/prism_drama_compiler/samples_m1/golden_03_sofa_mug_talk_timeline_v2_1.json)
  - 动作与手型预设词典样本：[golden_grip_catalog_v1.json](file:///D:/283_World/tools/prism_drama_compiler/samples_m1/golden_grip_catalog_v1.json)
- **零依赖 Schema 校验器与自动化回归套件**：
  - [schema_validator.py](file:///D:/283_World/tools/prism_drama_compiler/schema_validator.py)
  - [test_m1_schemas.py](file:///D:/283_World/tools/prism_drama_compiler/tests/test_m1_schemas.py)（4 项旧版向后兼容 + 7 项 M1 黄金样例 + 7 项对抗红线拦截全部 PASS；既有 `test_timeline_v2.py` 与 `test_compiler_gates.py` 全绿零回归）
