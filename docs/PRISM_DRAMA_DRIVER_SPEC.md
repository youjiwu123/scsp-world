# PRISM 角色演出驱动手册 · v1.0

适用工程为 283_World 的 Unity 6 URP 角色装配。本文定义导演协议与后续实现的验收条件。官方索引、原始曲线、装配测量和人工近景裁决分别留证。原型中的硬编码哈希、示例坐标和注释时长不能发布为目录事实。

## 1　职责和执行顺序

| 环节 | 输入 → 输出 | 写入权限 |
|---|---|---|
| 离线编目 | 官方索引、内容缓存、Unity 场景、真实衣装 → 内容寻址目录 | 记录引用、接点、根运动、双脚、世界包围盒、骨架与预设；独立记录认证范围 |
| LLM | 剧本及已签发的角色/场景词表 → PrismDramaScript | 选择演员、语义站位、走停、姿态、目标、离散表情、台词与节奏。协议拒绝骨骼旋转、眼皮浮点数、坐标和任意资源路径 |
| 编译器 | 剧本与同版目录 → 逐帧计划 | 填全进入/循环/退出片段、求路径与官方转身、分配通道所有权、选择合法镜头；自动修复须记录原值、改值和原因 |
| 校验器 | 完整编译计划 → 检查结果及最坏帧 | PASS、REPAIRED、BLOCKED。修复后全段复查，只有 PASS 可以签发；预览另带 PREVIEW_UNALIGNED |
| Unity Runtime | 已签发计划与相同资产指纹 → 演出 | 按逻辑帧采样；运行期发现资源不一致即报错，不能临时换近似资源 |

每帧顺序为官方身体与根运动、叠加 faceact 与颈部、同步模块约束、按最终头部变换求双眼目标偏角并写入 `_IrisUV`、统一表情与发音、二级链碰撞、更新镜头。Neck 与 Head 分担转角。**视线追踪（LookAt）严禁直接旋转 `EYE_L/EYE_R` 骨骼**（实测旋转 `+10°` 即引发虹膜边缘 Z-clip 缺口与外侧黑边）；统一在 `eyesclera_L/R` 保持静息姿态下，通过运行时克隆眼部材质实例修改 `PRISM/EyeBall` 的 `_IrisUV = baseIrisUV + (du, dv, du, dv)` 实现（因 `_IrisUV` 位于 `UnityPerMaterial` CBUFFER，URP SRP Batcher 会忽略 `MaterialPropertyBlock` 写入）。演员相向时用对方的实测双眼中点。正式执行须锁定目录、策略、语音与随机种子；跳转从检查点追算。跨硬件逐帧复现的二级链使用烘焙结果。

真实入口：PrismCharacterAssemblerEditor.Assemble(int charaId,int? costumeSetId,int? dressResId,int? hairStyleId,int[] acceResIds,int? makeupId=null)。718001、20032 是 costumeSetId。前者对应 dress resource 21，后者 896。Step 1 复用已装配 prefab，打开现有基准场景的内存实例。PrismExpressionAndMouthDriver.RefreshParts 绑定实际网格，SetExpression 接受去 FBX 前缀的通道，SetVowels 接受 A/I/U/E/O，SetWink 参与左右闭眼合成。驱动内部负责归一化、口腔显隐和蒙皮刷新。原型 PrismDramaActor 位于 Editor；批处理导出器独立于验收器。将来播放入口属于 Runtime。

## 2　导演协议

机器格式见同目录 prism_drama_script.schema.json（Draft 2020-12）。米、Y 向上、XZ 地面。时间均为 60 Hz 整数帧，[start,end) 左闭右开。Schema 拒绝未知属性。default 是注解，规范化加载器须填入默认值后再做指纹。目录型键在基础 Schema 检查拼写，在发布的场景/角色词表中检查枚举成员与作用域。尚无认证的词条不发给 LLM。

| 字段 | 允许值和缺省行为 |
|---|---|
| version、catalog、duration | 必填。版本 1.0、不可变联合快照键、正整数帧数。快照依赖三类目录和策略版本 |
| seed、speechMode | seed 默认为 0，范围 0 至 2147483647。speechMode 默认为 audioAligned；另可显式选择 previewCadence |
| scene.id、time、light | 场景键，morning/day/dusk/night，场景和时段认证的灯光键，均必填 |
| scene.camera | mode 为 anchor/rail，key 为相同类型目录项，均必填。轨道必须提供校验过的全时段采样 |
| scene.props | 默认空列表。每项 key 是可切换组，visibility 为 visible/hidden；渲染可见性与实体碰撞分别维护 |
| cast | 至少一人。id 是剧内唯一键；character、costume、anchor、facing 均为必填目录键，朝向须属于该站位。数字资源 ID 在导演协议中用字符串；目录中保留原始类型 |
| tracks | 每位演员恰有一组，actor 引用 cast.id。move/action/lookAt/expression/speech 各默认空列表 |
| 所有事件 | start、end 必填。0 ≤ start < end ≤ duration；动作与走停窗口包含收势与收脚 |
| move | walk 必填 to，可选 facing，缺省用抵达站位的许可默认朝向；turn 只需 facing；hold 不含目标与朝向。空档维持支撑位置 |
| action | key 为当前角色、衣装、姿态的官方认证动作包。空档用同姿态待机；循环只在许可出口离开 |
| lookAt | target.kind 为 actorEyes 或 scenePoint，id 按类型解析。follow 为 eyesFirst（默认）或 keepFocus（仅续同目标）。新目标先眼后颈，建议领先 24 帧，许可范围 15–30 帧，颈缓动通常 30–120 帧。空档承接站位注视点 |
| expression | 必填 preset。默认空档回 Preset_Reset_00；Preset_Smile_00 使用完整笑眼。Preset_LittleSmile_25 逐角色验收后再决定基础白名单；其他已编目预设需独立审核。曲线过渡使用官方键与切线 |
| speech | line 是台词资源键，text 是非空台词，pace 为 slow/normal/brisk，默认 normal。听者发音通道始终为零，并保持闭口。句内停顿应可见 |
 
**口型的两个编译模式。** audioAligned 为正式有声模式。发言人、文本、音频采样数和对齐轨指纹一致，才可安排音素。previewCadence 只用于无声预览，按字数、标点和短停顿生成离散开合与非周期口型节奏，输出标签 PREVIEW_UNALIGNED，不能作为有声成片验收。两种模式均禁止给听者生成口型。

## 3　G01–G14 的签发规则

| Gate | 可执行判据与处理 |
|---|---|
| G01 引用和时钟 | 解析每个目录键；演员、轨和道具组唯一。对每个窗口验证上下界，对事件按起帧稳定排序；错配给出字段路径、角色及帧 |
| G02 地面 | 每帧支撑足有地面，脚底高差在鞋底标定容差内。足部投影须落在可走多边形按半径 r+ε 腐蚀后的区域。矩形地面边界只用于粗查 |
| G03 家具 | 只接受真实加载 Unity 场景的全量 3D 世界 AABB，逐项含 min/max XYZ。纳入电视/电视柜、办公桌、沙发、茶几、冰箱、橱柜、隔断、墙体。禁止手估。对根平移与偏航做矩形连续扫掠，旋转使用最大角步长和保守外扩。AABB 命中后按高度与网格精查复合房间、衣袖和桌面。可见性关闭不移除碰撞 |
| G04 双人距离 | 同时刻满足水平中心距 ≥ rA(t)+rB(t)+εpair 时可粗查放行。挥手、袖口、头发与转身扩大 r。临界或重叠时做分部代理体连续测量，失败则重排站位或时间 |
| G05 根运动与脚底 | 积分真实位移和偏航，核对抵达位置、朝向和每段支撑脚漂移。rootMotion.source 限 hipsCurve / animatorRoot / inPlace；inPlace 禁止硬加平移模拟走路，原地待机禁止用根节点 Slerp 充当转身。水平摆髋不能单独证明可导航 |
| G06 接点 | 官方允许边、姿态簇、骨盆高度、支撑脚、关节角差与根速度共同通过。普通包补齐真实 in → lp/loop → out → wait。缺真实片段即封禁。一次性片段、起停各走自己的图 |
| G07 节奏 | 窗口 ≥ 进入 + 最短合法驻留 + 退出，对齐真实循环接点。普通大姿态可取 90 帧作为初始策略下限，官方短微动用自身时序。容纳不下须换动作或延长窗口 |
| G08 通道所有权 | 对每人每帧的根、身体、颈、眼、表情、嘴形建立写入表。绝对写入最多一个；认证加法层固定蒙版、基线与顺序。全身走路和全身挥手默认互斥 |
| G09 角限 | 每只眼相对最终头部的水平/垂直角限 ±12°/±7°；Neck+Head 合成限 ±26°/±9°。脊柱额外角取标定值，未标定为零。水平超限先编排有脚步的官方转身，再求剩余角；垂直超限则改目标或站位 |
| G10 眼颈与眨眼 | 新目标先眼后颈 15–30 帧。去重自动眨眼与 00_Yes 自带眨眼，角色用独立相位。分开检测眼骨方向和眼睑权重；正常睁眼归零，自定义 0.2–0.5 驻留封禁 |
| G11 发言 | audioAligned 强制真音频对齐。previewCadence 必须无声并标 PREVIEW_UNALIGNED。两者均验证逐帧发音归属、句间停顿、闭口听者与尾帧归零。v1 普通对话的两人发言窗互斥 |
| G12 二级链 | 固定 60 Hz 阻尼弹簧，复用装配模型自带 Head_Collider、Neck_Collider、HairFront_Collider、HairBack_Collider1/2 等官方节点。按真实形状、半径、轴与层级排斥，保持骨长并限最大摆角。头发对头肩、裙摆对骨盆腿、领结对胸颈。每步满足 signedDistance ≥ 链半径−ε，投影后重检骨长和角限。只有节点无形状参数时保留缺项，禁止猜半径签发 |
| G13 镜头 | 对当前身体姿态测脸部构图、安全边界与连续遮挡。对双眼中点、左右脸边缘等多点射线检测，移动镜头逐帧测试。标明参与遮挡的前景与可切换组 |
| G14 总验 | 用最终装配、服装、动作、二级链和镜头复演；记录最近家具、最小人际净距、最大穿透深度、眼颈角、鞋底漂移及对应帧。关键量缺测即阻断。Step 1 静态站位不能替代整段认证 |

## 4　资产目录契约

1. 从 official-current-index.json 顶层 entries 按 catalog、完整资源名提取 file 缓存键；basename 重名停止并报告。分别保存官方索引 SHA-256、缓存 SHA-256、索引原名及文件键。动作包头在前 64 字节定位 UnityFS NUL，以真实偏移调用 LoadFromFile。每个包卸载后再开下一个。
2. root/raw 按 LZ4 Frame 解压，保留官方键、时间、斜率、权重、持续时间、预设引用。EyeBrowUp 映射两侧 eyebrow_*_up；EyeLSmile/EyeRSmile 映射 eye_L_smile/eye_R_smile；MouthSurprise 映射 mouth_surp。LipSyncRate 是发音增益元数据。实际驱动的通道集合来自蒙皮网格，对缺失通道应列明。
3. 场景目录的 renderers 记录路径、网格、活动性、世界 Bounds；activeGroupBounds 聚合组件。floor 保留语义键及真实层级，anchors 记录脚底、许可朝向、最近实体/净空、挥手包络条件。cameras 记录位置、目标、FOV、宽高比、射线采样点与道具状态。合并网格的大 AABB 可以包住整个房间，站位须以相应高度的真实三角形净空复核。静态可用半径是站位能力，换衣装后按实际动态包络复验。
4. 动作目录 clips 以真实资源键寻址，保存 hash、lengthSec、durationFrames60、sourceSampleRate、isLooping、isHuman。rigMeasurements 分别保存角色与服装、rootMotion.source、Animator 位移/偏航、Hips 首尾及路径长、最大水平手展、双脚最低点范围、首尾姿态与逐帧 trace 指纹。最后一个样本用于接点，不重复计入片长。由根与骨盆分别测量，保留带符号 X/Z、展开偏航、全程轨迹及坐标基准。
5. 每个动作包记录真实 segments、wait 候选及每条 edges 的接点差。合法循环需要同源入口、循环自身、出口、回待机全部满足，且检查支撑与速度。保留边的拒绝原因，禁止取相近名称补缺。站立中立、坐姿、步态起止簇用骨盆高度、关键关节、支撑与速度定义；未定簇保持待认证。单次转头、面部程序曲线单独归类。
6. face_and_rig 保存原始曲线、实际驱动通道、左右眼完整路径及各自静息基向量、官方碰撞节点与所有二级链父子路径。记录姿态使用的角色朝向和局部/世界空间。角色换装后重新测量。表情准入按角色和装配指纹留证。
7. 每份结果保存 sourceIndexDigest、inputSnapshot 与本目录有效载荷 SHA-256；执行计划应引用联合快照。核对每个逐帧旁文件的 SHA-256。比较片长、步幅、眼角时必须给出源片段、角色、服装和采样策略。不同角色的实测值分开使用。

## 5　可复核的现场记录与眼部闸门

资产源已确认 00_Blink 为 20 帧，00_TalkingA/B 各 180 帧，00_Yes 为 60 帧，00_YesYes 为 120 帧。程序曲线的实际非零区间可短于整段 duration。Preset_LittleSmile_25 的双侧笑眼终值为 0.30，双眉上扬终值为 0.20。以上只证明曲线内容。

**实拍裁决（2026-11-26，已含 `_IrisUV` 返工复验）。** 已查看 `eye_presets_audit.png` 与 2 倍放大局部核验图 `eye_lookat_zoom_audit.png`。
1. **离散表情白名单**：冬优子的 `Preset_LittleSmile_25` 收窄眼裂，浅仓透上眼睑对虹膜上缘的覆盖更明显、静止对话显困；基础白名单正式保留 `Preset_Reset_00`、`Preset_Smile_00`，剔出 `Preset_LittleSmile_25`（原曲线保留供导演显式点选与另审）。
2. **眼神 LookAt 机制裁决**：初版直接旋转 `EYE_L/EYE_R` 骨骼 `+10°` 经局部放大证实会导致虹膜左上缘 Z-clip 缺口与外侧粗黑缝隙，**正式封禁骨骼硬转**；改用 `PRISM/EyeBall` 运行时克隆材质实例写入 `_IrisUV = baseIrisUV + (du, dv, du, dv)`（标定 `yawDegToDu = +0.00625`、`pitchDegToDv = +0.00643`，限幅 `|du| ≤ 0.075`、`±12°` 与 `|dv| ≤ 0.045`、`±7°`）后，经 `eye_lookat_zoom_audit.png` 五向（`0° / +10° / -10° / Up -6° / Down +6°`）局部 2 倍放大实拍核验，双角色全向滑动平滑、无缺口、无穿模黑边、高光随动自然，**LookAt 项验收通过**。

### 示例时序与容量检查

无声预览中，冬优子与透相遇。透先看向冬优子，冬优子收脚后挥手说“刚到吗？”，透停一拍答“嗯，刚到。”两人交替说话。协议使用 previewCadence，正式有声须换为 audioAligned 并提供对齐轨。同一演员可以在挥手时说话，听者保持闭口。挥手官方 in/lp/out 分别 90/60/130 帧，若播放一整圈至少需要 280 帧；若策略要求驻留 90 帧且只允许整圈退出，则需两圈，共 340 帧。早期设计中的 186 帧窗口比一圈还短，应在编译期明确拒绝。

以下为协议示例。demo_snapshot、许可朝向与台词键需要由已发布的场景目录绑定。动作窗口包含进出片段。示例不声明场景、机位或服装已经通过验收。

```json
{
  "version":"1.0","catalog":"demo_snapshot","duration":720,"seed":283,"speechMode":"previewCadence",
  "scene":{"id":"dioramabackground_0001_0101","time":"day","light":"office_day","camera":{"mode":"anchor","key":"living_two_shot"}},
  "cast":[
    {"id":"fu","character":"18","costume":"718001","anchor":"greet_mark","facing":"toward_listener"},
    {"id":"to","character":"20","costume":"20032","anchor":"listener_mark","facing":"toward_greeter"}],
  "tracks":[
    {"actor":"fu","move":[{"start":0,"end":720,"kind":"hold"}],
     "action":[{"start":90,"end":430,"key":"chara_initial_wavehands01"}],
     "lookAt":[{"start":12,"end":720,"target":{"kind":"actorEyes","id":"to"},"follow":"eyesFirst"}],
     "expression":[{"start":0,"end":720,"preset":"Preset_Reset_00"}],
     "speech":[{"start":185,"end":279,"line":"fu_greet","text":"刚到吗？"}]},
    {"actor":"to","move":[{"start":0,"end":720,"kind":"hold"}],
     "lookAt":[{"start":0,"end":720,"target":{"kind":"actorEyes","id":"fu"}}],
     "speech":[{"start":329,"end":466,"line":"to_reply","text":"嗯，刚到。","pace":"normal"}]}
  ]
}
```

此段示例从两人已经站稳的时刻开始。要增加走入镜头，应先选有实测位移及合法收脚接点的行走片段，使用该片段的真实终点确定起始锚，再延后挥手与台词，重新验证家具扫掠与双人构图。

## 6　Step 1 重现入口

在已登录 Unity 的 Windows 会话运行 `python D:\283_World\docs\drama_catalog_v1\run_step1.py`；支持本地 PowerShell 脚本的环境也可运行同目录 run_step1.ps1。脚本先重建输入索引，确认项目锁不存在，再以 batchmode、quit、projectPath、executeMethod、logFile 启动 Unity。打开现有 Benchmark 场景，保持基线灯光，实例化两套已装配 prefab。眼部单图在原始分辨率写出，另拼两行四列带标签图。成功必须有三个完成标记、退出码 0、零报错、锁已释放，最终还需人工看图。生成工具、官方源数据和 C# 编译成功本身不足以通过此闸门。

### 首批动作实测表（2026-11-26 21:19，Unity 6000.1.16f1）

45 条官方片段各在 18/718001 与 20/20032 装配采样，90 条轨迹共 18,096 个样本（含尾部接点）。两套装配的来源分类逐片一致。dx、dz 和 yaw 为冬优子 Hips 首尾差；转身片段的 Hips 偏航不等于演员根节点的永久改向。时长取 Unity clip.length。完整双人轨迹与双脚极值见 actions_v1.catalog.json。

表中臂展采用相对当帧骨盆投影的 maxPelvisRelativeReachXZ_M，单位米。目录的 maxArmReachXZ_M 按 Animator 根测量，hipsCurve 走远时会计入整段平移；家具窄相检查应结合逐帧手轨迹或身体相对半径。

| 片段 | 秒 | 60 Hz 帧 | 循环 | 来源 | dx / dz（m） | yaw（°） | 臂展 18 / 20（m） |
|---|---:|---:|---|---|---|---:|---|
| `chara_initial_wait01_lp` | 2.0000 | 120 | true | inPlace | -0.000 / +0.000 | +0.01 | 0.202 / 0.198 |
| `chara_initial_wait04_lp` | 2.0000 | 120 | true | inPlace | -0.000 / -0.000 | +0.04 | 0.202 / 0.198 |
| `chara_initial_wait06_lp` | 2.0000 | 120 | true | inPlace | +0.000 / -0.000 | -0.01 | 0.211 / 0.207 |
| `motion20_wait_a_lp` | 2.0000 | 120 | true | inPlace | -0.000 / -0.000 | +0.04 | 0.202 / 0.198 |
| `chara_initial_walk_frontstop01` | 4.9667 | 298 | false | hipsCurve | -0.046 / +4.004 | -0.09 | 0.368 / 0.361 |
| `chara_initial_walk_frontstop02` | 5.2500 | 315 | false | hipsCurve | -0.045 / +4.045 | +1.32 | 0.368 / 0.361 |
| `chara_initial_walk_frontstop03` | 5.2500 | 315 | false | hipsCurve | -0.009 / +4.027 | +16.70 | 0.367 / 0.360 |
| `chara_initial_walk_frontstop04` | 5.0000 | 300 | false | hipsCurve | -0.050 / +4.007 | -16.99 | 0.367 / 0.360 |
| `chara_initial_walk_frontstop05` | 5.0000 | 300 | false | hipsCurve | -0.038 / +4.042 | +2.59 | 0.383 / 0.376 |
| `chara_initial_walk_frontstop06` | 5.0000 | 300 | false | hipsCurve | -0.045 / +4.007 | -19.76 | 0.368 / 0.361 |
| `chara_initial_walkin_r_01` | 7.3333 | 440 | false | hipsCurve | +3.633 / +0.030 | -90.51 | 0.304 / 0.299 |
| `chara_initial_walkin_r_02` | 7.3333 | 440 | false | hipsCurve | +3.638 / +0.054 | -88.69 | 0.314 / 0.308 |
| `chara_initial_walkin_r_03` | 7.3333 | 440 | false | hipsCurve | +3.773 / +0.136 | -90.43 | 0.306 / 0.300 |
| `chara_initial_walkin_l_01` | 6.6667 | 400 | false | hipsCurve | -3.132 / +0.062 | +94.13 | 0.319 / 0.313 |
| `chara_initial_walkin_l_02` | 6.6667 | 400 | false | hipsCurve | -3.127 / +0.086 | +94.01 | 0.317 / 0.311 |
| `chara_initial_walkin_l_03` | 6.6667 | 400 | false | hipsCurve | -3.018 / +0.019 | +94.08 | 0.326 / 0.319 |
| `motion91_walkstart` | 2.3667 | 142 | false | hipsCurve | +0.003 / +2.060 | +3.59 | 0.273 / 0.268 |
| `motion91_walkstop` | 2.7167 | 163 | false | hipsCurve | -0.003 / +1.500 | -3.65 | 0.270 / 0.264 |
| `motion91_turnl45_in` | 2.6667 | 160 | false | hipsCurve | -0.029 / -0.052 | -61.23 | 0.216 / 0.212 |
| `motion91_turnl45_lp` | 3.0000 | 180 | true | inPlace | +0.000 / +0.000 | -0.00 | 0.204 / 0.201 |
| `motion91_turnl45_out` | 3.3333 | 200 | false | hipsCurve | +0.029 / +0.052 | +61.29 | 0.214 / 0.210 |
| `motion91_turnr45_in` | 2.6667 | 160 | false | hipsCurve | +0.029 / -0.051 | +61.24 | 0.205 / 0.201 |
| `motion91_turnr45_lp` | 3.0000 | 180 | true | inPlace | +0.000 / +0.000 | +0.00 | 0.198 / 0.194 |
| `motion91_turnr45_out` | 3.3333 | 200 | false | hipsCurve | -0.029 / +0.051 | -61.29 | 0.211 / 0.207 |
| `chara_initial_wavehands01_in` | 1.5000 | 90 | false | inPlace | +0.008 / -0.001 | -3.47 | 0.339 / 0.332 |
| `chara_initial_wavehands01_lp` | 1.0000 | 60 | true | inPlace | -0.000 / +0.000 | +0.01 | 0.215 / 0.211 |
| `chara_initial_wavehands01_out` | 2.1667 | 130 | false | inPlace | -0.007 / +0.002 | +3.53 | 0.395 / 0.388 |
| `chara_initial_talkhand01_01_r_in` | 1.3333 | 80 | false | inPlace | -0.000 / -0.000 | -0.08 | 0.413 / 0.405 |
| `chara_initial_talkhand01_01_r_lp` | 3.0000 | 180 | true | inPlace | +0.000 / +0.000 | -0.02 | 0.413 / 0.405 |
| `chara_initial_talkhand01_01_r_out` | 1.5000 | 90 | false | inPlace | +0.000 / +0.000 | -0.05 | 0.412 / 0.404 |
| `chara_initial_nod01_01_r_in` | 1.6667 | 100 | false | inPlace | -0.000 / -0.000 | -0.12 | 0.324 / 0.318 |
| `chara_initial_nod01_01_r_lp` | 2.7500 | 165 | true | inPlace | -0.000 / -0.000 | -0.00 | 0.185 / 0.182 |
| `chara_initial_nod01_01_r_out` | 1.5833 | 95 | false | inPlace | +0.000 / +0.001 | +0.11 | 0.342 / 0.336 |
| `motion18_happy_in` | 2.0000 | 120 | false | inPlace | +0.051 / +0.006 | +10.60 | 0.265 / 0.260 |
| `motion18_happy_loop` | 3.8333 | 230 | true | inPlace | +0.000 / -0.000 | -0.01 | 0.216 / 0.212 |
| `motion18_happy_out` | 1.5000 | 90 | false | inPlace | -0.051 / -0.006 | -10.34 | 0.278 / 0.273 |
| `motion18_shy_in` | 3.0000 | 180 | false | inPlace | -0.012 / +0.014 | -7.98 | 0.286 / 0.280 |
| `motion18_shy_loop` | 3.1667 | 190 | true | inPlace | -0.000 / +0.000 | +0.13 | 0.151 / 0.149 |
| `motion18_shy_out` | 1.5000 | 90 | false | inPlace | +0.012 / -0.013 | +8.05 | 0.314 / 0.308 |
| `motion20_happy_in` | 2.0000 | 120 | false | inPlace | +0.002 / -0.003 | +0.24 | 0.197 / 0.193 |
| `motion20_happy_loop` | 3.6667 | 220 | true | inPlace | +0.000 / -0.000 | -0.02 | 0.195 / 0.191 |
| `motion20_happy_out` | 1.3333 | 80 | false | inPlace | -0.002 / +0.003 | -0.41 | 0.251 / 0.247 |
| `motion20_surprise_in` | 2.8333 | 170 | false | inPlace | -0.020 / +0.003 | +0.50 | 0.202 / 0.199 |
| `motion20_surprise_loop` | 3.8333 | 230 | true | inPlace | -0.000 / -0.000 | +0.02 | 0.201 / 0.197 |
| `motion20_surprise_out` | 1.3333 | 80 | false | inPlace | +0.020 / -0.003 | -0.35 | 0.205 / 0.201 |

九组三段动作中，两套装配均有七组通过静态接点兼容检查。motion91_turnl45、motion91_turnr45 的 out 到当前最接近的 wait01_lp 最大关节差分别为 26.4°、26.3°，超过 15°。保留片段，封禁这两条回待机边。

本次三个完成标记齐全，Unity 退出码 0，项目锁已释放，BlendShape 越界为零。宿主机 Licensing 模块记录一条 Access token is unavailable 错误。按整份日志零报错条件，Step 1 暂缓签发。

---

## 7　演出模式（Cutscene）vs 实时互动模式（Interactive）架构规范

演出与互动**不是两套底层引擎**，而是共享约 85% 同一套已认证骨架、动作、视线与防穿模底座，仅在上层导演循环与站位/机位策略上切换。

### 7.1 共享底座 vs 可插拔上层

| 层 | 演出模式（Staged Cutscene / 二创成片） | 实时互动模式（Interactive 283 World / 实时对话） |
|---|---|---|
| **资产编目与生理红线（Step 1）** | 100% 共享：官方片段接点、动态臂展包络、114 个场景实体障碍物、`PRISM/EyeBall _IrisUV`（禁转眼骨）、`±12° / ±26°` 眼颈红线、表情白名单 | **完全复用** |
| **Unity 执行内核（Step 3 Core）** | 100% 共享：Body Playable + `hipsCurve` 根对齐 + `eyesFirst` 颈头 IK + `_IrisUV` 克隆材质驱动 + `PrismExpressionAndMouthDriver` 单一写入口 + 二级链 60Hz 碰撞 | **完全复用**（`PrismDramaCharacterRig` 运行时内核） |
| **物理与动作门禁（G02–G12）** | 离线静态拦截（`PASS / REPAIRED / BLOCKED`），未过闸门不进渲染 | 转为**运行时防穿模守卫（Runtime Gatekeeper）**：当前位置净距不足时自动将大挥手降级为原地安全手势或先退半步再执行 |
| **上层导演源（Director）** | `CompiledDramaPlan` 确定性 60fps 离线时间轴（适合 4K60 成片复现） | 双层实时循环：慢思考层 LLM（0.5–2s 输出同一套安全白名单短意图）+ 快执行层 60Hz 动作/寻路状态机（支持随时打断平滑切 `out` 收势） |

### 7.2 演出模式舞台调度纪律（行业 + SCSP 官方标准）

1. **V 字开角（Open-Up / Cheat to Camera）**：
   - 严禁在正面双人机位下让两名偶像呈 `±90°` 纯正侧脸死对站。
   - 当剧本声明双人互看（`toward_listener` / `toward_greeter`）且处于固定机位演出时，编译器自动将双方躯干相对彼此连线各自朝当前机位方向“打开” **`22°~25°`**，剩余角度交由 `Neck (±26°) + Eye _IrisUV (±12°)` 自然补齐对视（总偏航仍在 `±38°` 生理安全区内）。这样双人均可稳定呈现 3/4 正脸与清晰口型。
2. **景别切边纪律**：
   - 全景建立机位（如 `living_window_front`）应保证角色双脚鞋底完整落地、留有画底呼吸余量（客厅对话区优先落于 `Z ≈ 0.15~0.38`），禁止把人物刚好裁切在脚踝或鞋底一半。
   - 密集对白阶段可通过中景双人或发言者单人反打机位（腰上/胸上）切换放大微表情与口型。

### 7.3 实时互动模式调度纪律（未来接入约定）

1. **三段式生理跟随（禁止原地滑冰或拧断脖子）**：
   - 目标相对角色躯干偏角 `≤ ±12°`：仅驱动 `_IrisUV` 眼球追视；
   - `±12° ~ ±38°`：触发 `eyesFirst` 先转眼、再由 Neck/Head 平滑跟转，双脚保持原地不动；
   - `> ±38°`：触发官方转身片段（`motion91_turnl45 / turnr45`）迈步转身面向玩家或目标。
2. **动态社交圈（F-Formation）与实景 NavMesh**：
   - 多偶像自主交流时维持 `130°~150°` 弧形/面对面站位；玩家走入社交半径（如 `< 2.5m`）或插话时，系统先 `eyesFirst` 迎向玩家，再把两人圆阵自然裂开朝向玩家。
   - 互动模式下不得隐藏 `Office_pdesk` 等前景实体家具，须基于真实场景障碍物烘焙 Unity NavMesh（按角色半径 `0.34m` 膨胀）并配合局部避让（RVO）与官方步行根运动（`walkstart → walk → walkstop`）执行移动。
3. **可打断执行与实时口型**：
   - 正在播放 `in / lp` 阶段的身体动作被打断时，立即切入对应 `out` 收势段（或 0.25s 安全姿态融合回 `wait`）；口型直接接入实时 TTS 音频流包络（`audioAligned`）。

