# SCSP 官方剧情分类与车厢 / 室内 3D 资产只读盘点报告

- **盘点日期**：2026-11-27
- **作业纪律**：100% 只读离线分析，未修改或删除任何原始游戏/下载器/汉化文件，未启动 Unity。
- **实测数据源（6 处交叉核验）**：
  1. 资产全量索引：[official-current-index.json](file:///D:/SCSPDownloader/SCSPDownloader/official-current-index.json)（资源版本 `20006200`，共 **190,388** 条记录）
  2. IL2CPP 引擎符号表：[dump-2.19.1.cs](file:///D:/xue/SONGforPRISM/_prism-kit/baseline/il2cpp/dump-2.19.1.cs)（`91.59 MB`，实证提取 `ScenarioId` 25 类枚举与 `ScenarioScriptParser` 指令集）
  3. 已解密主数据库与日文本地化：[masterdata.bytes](file:///d:/DeepSeek-Workspaces/default-workspace/eidolon-sc/eidolon-sc-main/.scratch/corpus/scsp_raw/masterdata.bytes)（MemoryPack 179 表全量字节精确解码，含 `MstAdvInfo` **4,399** 条）与 [localizetext.bytes](file:///d:/DeepSeek-Workspaces/default-workspace/eidolon-sc/eidolon-sc-main/.scratch/corpus/scsp_raw/localizetext.bytes)（**5,647** 类别 / **138,266** 条日文）
  4. 汉化标题与剧本库：[localify.json](file:///D:/xue/SONGforPRISM/scsp_localify/localify.json)（**5,807** 类别）与 [scsp_localify/scenario](file:///D:/xue/SONGforPRISM/scsp_localify/scenario)（**5,133** 份中文剧本 JSON）
  5. 已解密日文剧本与日志：[scsp_raw](file:///d:/DeepSeek-Workspaces/default-workspace/eidolon-sc/eidolon-sc-main/.scratch/corpus/scsp_raw)（**5,133** 份 ADV v1 日文 JSON + **528** 份 ADV v2 `_storylog.bytes`）
  6. 未加密 LZ4 指令流与动作序列：`<SCSP_DMM_DIR>` 中全部 **5,143** 份 `sXX_*.bytes`、**5,181** 份 `_unit.json`、`_motionsequence.json` 及 `scenariotable.txt`（含 `bgTable` 912 条、`sndTable` 648 条、`actTable` 451 条）

---

## §0 核心结论摘要与实测边界（先说人话）

### 先列边界、瑕疵与避坑提醒（重要）
1. **ADV v2 的 528 篇 3D 剧情目前没有现成的中文对白 JSON**：`scsp_localify/scenario/` 的 **5,133 份**中文剧本 **100% 覆盖 ADV v1**，但 **0% 覆盖 ADV v2**（`IsNewAdv=True` 的 528 篇把台词编进了 `.unity` / `.playable` 与 `_storylog.bytes`）。不过它们的**章节/剧集标题**在 `localify.json` 中依然有 **99.64%** 命中率（仅最新 3rd Anniversary 等 16 篇未翻）。
2. **“纯 2D 对话”在 SCSP 中分为两层，必须区分清楚**：
   - **层 A（引擎内轻量 2D 背景 ADV，1,717 篇）**：`s03`/`s06`/`s07` 全部以及部分 `s61`/`s70` 虽然沿用 ADV v1 `.bytes` 格式，但脚本里调用了 `Command_bg_2dset (cmd=33, arg=1)`（用 `material2DBg` 平面 2D 背景图+固定预设机位，没有自由 3D 运镜 `_camera.json`），或 `bg3d=0` 完全无 3D 场景（193 篇）。
   - **层 B（独立纯 2D 非 ADV 系统，317 篇）**：`ChainTalks` **316 篇**纯 2D 手机聊天对话（3,136 条消息 + 588 个 `s60` 语音包）+ `discussionscenario_9999.txt` **1 套**多结局纯 2D 文字推理剧（配 88 个 `s43_06060000_*.acb` 语音包）。
   - 另：`s20`（支援卡事件）后期有 **315 条**在 `MstSupportCharacterEvent` 中标记为 `IsInvisible=True, IsNonTitle=True` 的**无剧本空占位**（无 JSON、无指令流），统计时必须与真实可游玩剧集剥离。
3. **`283_World` 现有首批动作目录尚未收录任何坐姿/乘车动作**：核对 [actions_v1.catalog.json](file:///D:/283_World/docs/drama_catalog_v1/actions_v1.catalog.json)（45 条片段）确认 **0 条**包含 `*sit*` 或 `*carout*`，本次从官方全库新挖出 **300 个**坐姿/车内相关 `.anim`（含 7 条专属 `carout` 乘车动作、6 套按偶像 `MotionType` 分型的通用坐姿待机 `chara_initial_sitwait01~06_lp.anim`、制作人 `motion91_sit_a/b/c_lp.anim` 及 **123 条防裙摆穿模的 `admot_dress_sitwait*` 服装附加轨**），可直接补录供摄影棚副驾驶坐姿复用。
4. **ADV v2 的 283 事务所主区不是用 `bgmodel_0010.prefab` 挂载的**：ADV v2 的 **182 篇**事务所剧集把 `office_living.fbx` / `office_kitchen.fbx` / `office_corridor.fbx` / `office_pdesk.fbx` 直接打进 `.unity` 场景依赖（同时常搭配新版沙发家具 `bgmodel_3214`），如果只搜 `bgmodel_0010` 会漏掉全部 ADV v2 事务所剧集。

### 一句话核心数字速览
- **可游玩 ADV 剧情总计 5,659 篇**（含 2 篇 `s61` v1/v2 双残留去重）：**ADV v1 全 3D JSON 占 3,414 篇（60.3%）**、**ADV v2 `.playable` 全 3D Timeline 占 528 篇（9.3%）**、**ADV 内 2D 背景/无 3D 场景轻对话占 1,717 篇（30.3%）**；若加上 Chain/Discussion 纯 2D 系统（317 篇），全作剧情对话共 **5,976 篇**。
- **283 事务所楼内核心 3D 房间**（主办公起居/茶水间/走廊 + 门厅特写 + 舞蹈/声乐练习室群 + 会议白板室）共覆盖 **1,503 篇去重 3D 剧集**（ADV v1 全 3D **1,250 篇** + ADV v2 **254 篇**，含 1 篇双残留去重）。
- **官方车厢/汽车内饰 3D 场景**共实证挖出 **4 大类道路车辆 + 1 类通勤电车**：制作人轿车 `bgmodel_2080~2082`（昼/夕/夜）、出租车/车内变体 `bgmodel_2083~2089`、商务保姆车/豪华车 `bgmodel_0170`、外景大巴/合宿巴士 `bgmodel_0280~0283`，道路车辆合计覆盖 **266 篇去重 3D 剧集**（ADV v1 **173 篇** + ADV v2 **93 篇**）；另含通勤电车 `bgmodel_0690~0695`（18 篇 3D 剧集）。
- **官方章节中日标题映射命中率**：核心 `mlADVInfo_Title_*` 表 **4,383 / 4,399（99.64%）**，`mlStory_*` 主线/偶像/活动/Episode Zero 四大主表均为 **100.0%**，ADV v1 剧本正文中日一一对应 **5,133 / 5,133（100.00%）**。

---

## §1 问题一：`s01~s80` 与 `produce_*` 前缀及 8 位数字解码表

### 1.1 文件名通用结构（源码实证：`PRISM.Scenario.ScenarioId`）
SCSP 几乎所有剧情/语音资产均遵循统一三段式命名：
```text
s<2位类型前缀>_<8位核心编码>_<2位尾号>
例如：s10_30100900_02
      │   │        └─ 尾号 02：该卡第 2 话（00=序章, 01~08=正篇, 99=终章/尾声）
      │   └────────── 8位核心：3(SSR) + 01(樱木真乃) + 009(该人第9张SSR) + 00(保留位)
      └────────────── 前缀 s10：ProduceIdol（P卡个人剧情）
```

### 1.2 `s00~s90` 与 `produce_*` 全前缀解码总表
下表严格对照 `dump-2.19.1.cs` 的 `ScenarioId.ScenarioType`（TypeDefIndex `13959`）与各子类属性（TypeDefIndex `13961~13989`），并结合 `official-current-index.json` 与 `masterdata.bytes` 全量实测核验：

| 前缀 | 源码枚举名 (`ScenarioType`) | 大白话含义（对应游戏板块） | 8 位核心编码 `AABBCCDD` 逐段拆解 | 2 位尾号 `_EE` 含义 | 实测唯一 ID 数（含纯语音/资产） | 典型真实样本 |
|---|---|---|---|---|---:|---|
| **`s01`** | `Main` (`MainScenario`) | **养成·组合主线剧本**（Produce 8 组合各 3 章） | `AA`=组合 ID (`01~08`)，`BB`=章节号 (`01~03`)，`CCDD`=`0000` | 话数：`00`=序章、`01~06`=正篇、`99`=终章 | 192 | `s01_01010000_00`（illumination STARS 第1章序章） |
| **`s02`** | `MainIdol` (`MainIdol`) | **养成·个人主线剧本**（28 人 × 3 章 × 4 话） | `AA`=篇章号 (`01~03`)，`BB`=偶像 ID (`01~28`)，`CCDD`=`0000` | 话数：`01~04` | 336 | `s02_01010000_01`（第1章·樱木真乃第1话） |
| **`s03`** | `UnitCommunication` | **养成·组合日常交流短篇**（8 组合 × 10 篇，带选项分支） | `AA`=组合 ID (`01~08`)，`BB`=交流编号 (`01~10`)，`CCDD`=`0000` | 选项/分支号：`00`（脚本内嵌 `00~03` 选项跳转） | 80 | `s03_01010000_00`（illumination STARS 交流1） |
| **`s04` / `s05`** | `Event` / `Schedule` | **养成·通用训练/日程演出动作资产**（无独立剧情文本） | `AA`=事件/训练类型，`BB`=编号 | 仅存在 `.asset`/`.anim` 动作配置，无台词 JSON | — | `s04_*.asset`(104) / `s05_*.asset`(76) |
| **`s06`** | `ScheduleRecommended` | **养成·日程推荐日常短篇**（28 人 × 12 种日程 × 3 档周次） | `AA`=偶像 ID (`01~28`)，`BB`=日程类型 (`01~12`)，`CCDD`=`0000` | 周次/阶段：`01~03` | 1,008 | `s06_01010000_01`（真乃·日程01·阶段1） |
| **`s07`** | `SupportEvent` | **养成·通用支援小事件**（28 偶像 + 90叶月 + 93社长，各 10 篇） | `AA`=角色 ID (`01~28, 90, 93`)，`BBCCDD`=`000000` | 事件序号：`01~10`（注：其中 10 篇仅有指令无文本） | 300 | `s07_01000000_01`（真乃通用支援事件1） |
| **`s08`** | `SubSeasonEvent` | **养成·副赛季（合宿/外景等）组合开闭幕剧情** | `AA`=组合 ID (`01~08`)，`BB`=篇章 (`01~03`)，`CC`=副赛季序号 (`01~02`)，`DD`=`00` | `00`=开幕、`99`=闭幕 | 80 | `s08_01010100_00`（illumination STARS 第1章副赛季1开幕） |
| **`s09`** | `SubSeasonIdolEvent` | **养成·副赛季个人事件**（28 人 × 5 个副赛季 × 3 话） | `AA`=篇章 (`01~03`)，`BB`=副赛季序号 (`01~02`)，`CC`=偶像 ID (`01~28`)，`DD`=`00` | 话数：`01~03` | 420 | `s09_01010100_01`（第1章副赛季1·真乃第1话） |
| **`s10`** | `ProduceIdol` | **P 卡（育成偶像）个人卡面剧情**（含 1星/2星/3星 SSR） | `A`=稀有度 (`1`=★1, `2`=★2, `3`=★3 SSR)，`BB`=偶像 ID (`01~28`)，`CCC`=该卡序号 (`001~010`)，`DD`=`00`（前6位=`MstProduceIdolId`） | 话数：`01~03` | 1,290（`MstAdvInfo` 1,284） | `s10_30100900_02`（★3真乃第9卡·婚纱卡第2话） |
| **`s20`** | `SupportCharacter` | **S 卡（支援角色）卡面剧情**（含 R/SR/SSR，含 90叶月） | `A`=稀有度 (`1`=R, `2`=SR, `3`=SSR)，`BB`=角色 ID (`01~28, 90`)，`CCC`=卡序号 (`001~007`)，`DD`=`00`（前6位=`MstSupportCharacterId`） | 话数：`01~04`（含早期 `11` 分支） | 1,080（765 有剧本 + 315 无剧本占位） | `s20_10900100_01`（R卡果穗001·第1话） |
| **`s40`** | `MainStory` | **官方主线剧情**（8 组合各 5 话，共 40 话） | `AA`=章节号 (`01~08`)，`BB`=组合 ID (`01~08`)，`CCDD`=`0000` | 话数：`01~05` | 40 | `s40_01010000_01`（第1章 illumination STARS 第1话） |
| **`s41`** | `IdolStory` | **偶像个人亲密度剧情**（28 人，每人 2~3 话，共 82 话） | `AA`=偶像 ID (`01~28`)，`BBCCDD`=`000000` | 话数：`01~03` | 82 | `s41_01000000_01`（樱木真乃亲密度剧情第1话） |
| **`s42`** | `EventStory` | **限时活动剧情**（含组合箱活与越界混编活动） | `AA`=活动类型 (`01`)，`BB`=组合/混编组 ID (`01~08` 为 8 组合，`21~28`/`89` 等为跨组混编/联动)，`CC`=该组活动序次 (`01~03`)，`DD`=`00` | `00`=序章、`01~08`=正篇、`99`=尾声 | 341（`MstEventStory` 340） | `s42_01240100_06`（活动《十瞬》第6话） |
| **`s43`** | `ExtraStory` | **额外/特别剧情**（周年纪念、TV 动画纪念、季节活动、特别企划） | `AA`=特别分类 (`01`~`07`：如 `01`开服/动画、`02`季节、`03`周年、`04`动画2期、`06`推理辩论语音、`07`PJ:REFRAC7IONS)，`BB`=篇序号，`CCDD`=`0000` | 话数：`00~12`/`99`（注：`s43_06060000_01~89` 为纯 2D 辩论剧语音包） | 181（`MstAdvInfo` 93 + 辩论语音 88） | `s43_03020000_00`（周年《Lost Line·地图》序章） |
| **`s44`** | `EpisodeZero` | **Episode Zero 个人起源长篇**（28 人 × 7 话 = 196 话，全 ADV v2） | `AA`=类型 (`01`)，`BB`=偶像 ID (`01~28`)，`CC`=章节 (`01`)，`DD`=话数 (`00`=序章、`01~05`=正篇、`99`=终章) | 场景段号：`00`（主场景；`01~06` 为同话子变体/后处理资产） | 453（`MstEpisodeZeroStory` 196 正式话） | `s44_01280100_00`（郁田春希 Episode Zero 序章） |
| **`s60`** | `Chain` | **Chain 手机聊天语音/通话包**（无 ADV 场景，文本存 `MstChainTalkText`） | `A`=场景 (`3`)，`BB`=类型 (`01~02`)，`CC`=角色 ID (`01~28, 90, 93`)，`DDD`=序号 | 段号：`01~03` | 588（全为 `.acb` 语音） | `s60_30101001_01.acb` |
| **`s61`** | `SystemVoice` | **偶像生日 & 制作人生日特别剧情**（第 1~3 年共 170 篇，另含活动系统语音） | `A`=类型 (`1`=生日ADV, `2`=活动语音)，`BB`=子类型 (`01`=制作人生日, `02`=偶像生日)，`CC`=角色 ID (`01~28, 90`)，`DDD`=年份 (`001`=第1年, `002`=第2年, `003`=第3年) | `00` | 255（`MstAdvInfo` 170 + 语音/过渡 85） | `s61_10201001_00`（第1年真乃生日） / `s61_10201003_00`（第3年真乃生日 ADV v2） |
| **`s62`** | （索引实测补充） | **礼物/特别语音包**（仅 `.acb` 语音，未入 `MstAdvInfo`） | `A`=`1`，`BB`=`01~02`，`CC`=角色 ID (`01~28, 90`)，`DDD`=`001` | `00` | 58（全为 `.acb`） | `s62_10101001_00.acb` |
| **`s70` / `s71` / `s72`** | `Voice` / `ProduceIdolVoice` / `SupportCharacterVoice` | **主页/试衣间/养成语音与 OffSkit 轻量小剧场** | `s70`：`AA`=角色 ID (`01~28, 90, 93`)，`BBB`=场景 (`001`主页~`014`箱庭/`090`其他)，`CCC`=语音序号；`s71`/`s72` 为 P卡/S卡专属语音 `.acb` | `00` | `s70`: 665（含 248 份轻量对话 JSON）；`s71`: 833 `.acb`；`s72`: 264 `.acb` | `s70_01001001_00` / `s70_01010025_00` |
| **`s80`** | `Tutorial` | **新手教程剧情**（开场引导与系统教学） | `AA`=教学阶段 (`01~03`)，`BB`=序号 (`01~03`)，`CCDD`=`0000` | `00` | 7（`MstAdvInfo` 6） | `s80_01010000_00`（迈向闪耀舞台的第一步） |
| **`produce_*` 与 `scenario_produce*`** | 非 `sXX` 系统专用前缀 | **养成 UI 特效/结算过场（并非主线剧情库！）** | 索引中共 **231** 条含 `produce_` 资源，绝大部分是养成教学图（`how_to_play_produce_*.asset` 47 条）、UI/卡牌特效（`eff_ui_*` / `produce_card_*` 175 条）；**真正与 ADV 相关的仅 4 组结算/选策过场脚本** | 无 8 位编码 | 4 组系统过场脚本（2 份短 JSON + 4 份 `.bytes`） | `scenario_producepolicy.json/.bytes`、`scenario_producesubseasonselect.json/.bytes`、`scenario_produce_audition_result.bytes`、`scenario_produce_finish_result.bytes/.playable` |

> **关键纠偏**：早期文档中曾将 2D 剧情统称举例如 `produce_*_storylog.bytes`，经本次对 190,388 条索引全量检索证实：**索引中不存在任何 `produce_*_storylog.bytes`**；真正的养成剧情全部分布在 **`s01`（组合主线）、`s02`（个人主线）、`s03`（组合日常）、`s06`（日程推荐）、`s07`（通用支援）、`s08`/`s09`（副赛季）、`s10`（P卡）、`s20`（S卡）** 中，而 `scenario_produce*` 仅是养成结算/选策的 4 段固定系统过场。

### 1.3 8 组合 ID 与 28 名偶像 / 事务所人员数字速查表（`masterdata.bytes` 实测）

| 组合 ID (`MstUnitId`) | 组合日文 / 中文名 | 成员 `CharacterInfoId`（8 位码中的 2 位角色 ID） |
|---:|---|---|
| **`01`** | イルミネーションスターズ / **illumination STARS** | `01` 樱木真乃、`02` 风野灯织、`03` 八宫巡 |
| **`02`** | アンティーカ / **L'Antica** | `04` 月冈恋钟、`05` 田中摩美美、`06` 白濑咲耶、`07` 三峰结华、`08` 幽谷雾子 |
| **`03`** | 放課後クライマックスガールズ / **放课后CLIMAX GIRLS** | `09` 小宫果穗、`10` 园田智代子、`11` 西城树里、`12` 杜野凛世、`13` 有栖川夏叶 |
| **`04`** | アルストロメリア / **ALSTROEMERIA** | `14` 大崎甘奈、`15` 大崎甜花、`16` 桑山千雪 |
| **`05`** | ストレイライト / **Straylight** | `17` 芹泽朝日、`18` 黛冬优子、`19` 和泉爱依 |
| **`06`** | ノクチル / **noctchill** | `20` 浅仓透、`21` 樋口圆香、`22` 福丸小糸、`23` 市川雏菜 |
| **`07`** | シーズ / **SHHis** | `24` 七草日花、`25` 绯田美琴 |
| **`08`** | コメティック / **CoMETIK** | `26` 斑鸠露卡、`27` 铃木羽那、`28` 郁田春希 |
| **`70`** | 765PRO 全明星（联动） | `78` 真美、`79` 亚美、`80` 梓、`81` 律子、`83` 伊织、`84` 弥生、`85` 美希、`86` 千早、`87` 贵音、`88` 真、`89` 春香 |
| **`00`** | 283 事务所职员 | `90` 七草叶月（事务员）、`91` 制作人（P）、`93` 天井努（社长） |

---

## §2 问题二：各大类【ADV v1 3D JSON】、【ADV v2 `.playable` Timeline】与【纯 2D 对话】准确篇数与占比

### 2.1 三套底层演出机制的精确判据（大白话 + 引擎实证）
1. **ADV v1 全 3D JSON（3,414 篇）**：
   - `MstAdvInfo.IsNewAdv = False`；由 `sXX.json`（台词）+ `sXX.bytes`（二进制指令流，`Command_bg_change=22` 加载真 3D `BgModel_XXXX.prefab`，且**未调用** `Command_bg_2dset=33`）+ `_unit.json`（出场角色服装）+ `_camera.json`（自由 3D 运镜）+ `_position.json`（站位）+ `_motionsequence.json`（动作与表情时间轴）组成。
   - *注*：部分 ADV v1 剧集中会穿插少量 `cut_sXX_*_ncs_*.playable` 过场片段，但整集仍由 ADV v1 引擎驱动，归入 ADV v1 全 3D。
2. **ADV v2 `.playable` Timeline 全 3D（528 篇）**：
   - `MstAdvInfo.IsNewAdv = True`；每一话打包成独立的 **`sXX_########_##.unity` 3D 场景** + **`sXX_########_##.playable` 多轨道 Timeline**（518 篇外挂 `.playable`，10 篇内嵌于 `.unity` 场景中，全部 **528/528 = 100%** 依赖 3D 场景与 `.anim` 动画）+ **`sXX_########_##_storylog.bytes`**（含说话人+台词+语音 Cue 的回看日志）。
   - SCSP 从约 2025 年起的新增重磅内容全面切换至 ADV v2：包括全部 **Episode Zero (`s44`)**、后期 **SSR P卡 (`s10`)**、后期 **活动剧情 (`s42`)**、第 3 年 **生日剧情 (`s61`)** 及 **2.5/3 周年特别剧情 (`s43`)**。
3. **2D 背景 / 纯 2D 对话（ADV 内 1,717 篇 + 非 ADV 纯 2D 系统 317 篇 = 2,034 篇）**：
   - **ADV 内轻量 2D 背景（`bg_2dset=1`，1,524 篇）**：脚本执行 `Command_bg_2dset (cmd=33, arg=1)`，底层 `ScenarioManager._funcSet2Dbg()` 将背景渲染为 `material2DBg` 平面 2D 图，角色使用 `chara_preset` / `camera_preset` 固定机位（无 `_camera.json`），集中出现在养成日常短篇（`s03`/`s06`/`s07` 全员 100% 如此）和早期部分生日/小剧场（`s61` 88 篇、`s70` 56 篇）。
   - **ADV 内无 3D 背景轻对话（`bg3d=0`，193 篇）**：`Command_bg_change` 参数为 `0`（空场景），集中为 `s70`（192 篇纯语音文字框小剧场）与 1 篇 `s10` 特殊黑屏独白。
   - **非 ADV 独立纯 2D 系统（317 篇）**：`MstChainTalk` **316 篇**手机聊天记录（3,136 条消息）+ `discussionscenario_9999.txt` **1 套**纯 2D 辩论推理文字剧（89 个分支选项、5 张 `disc_bg_*.png`、88 个 `s43_06060000_*.acb` 语音包）。
   - *注*：游戏 UI 另提供 `StoryMode.Novel = 2`（小说模式），玩家可手动把任意 3D 剧集切为纯文字阅读，此处按**官方原生制作形态**统计。

### 2.2 全类别精确篇数与占比统计表（逐项核平至个位数）

| 类别前缀 | 中文板块名称 | ADV v1 全 3D JSON | ADV v2 `.playable` Timeline | 2D 背景 / 无 3D 场景 / 纯 2D 对话 | 有效可游玩合计 | ADV v1 3D 占比 | ADV v2 占比 | 2D 对话占比 | 备注（无剧本占位 / 特殊项） |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| **`s01`** | 养成·组合主线 | **191** | 0 | 1 | **192** | 99.5% | 0.0% | 0.5% | 1 篇含 `bg_2dset=1` |
| **`s02`** | 养成·个人主线 | **336** | 0 | 0 | **336** | 100.0% | 0.0% | 0.0% | 全 3D |
| **`s03`** | 养成·组合日常交流 | 0 | 0 | **80** | **80** | 0.0% | 0.0% | 100.0% | 全部 `bg_2dset=1` |
| **`s06`** | 养成·日程推荐短篇 | 0 | 0 | **1,008** | **1,008** | 0.0% | 0.0% | 100.0% | 全部 `bg_2dset=1` |
| **`s07`** | 养成·通用支援小事件 | 0 | 0 | **290** | **290** | 0.0% | 0.0% | 100.0% | 全部 `bg_2dset=1`；另 10 条无 JSON 残留 |
| **`s08`** | 养成·副赛季组合幕 | **80** | 0 | 0 | **80** | 100.0% | 0.0% | 0.0% | 全 3D |
| **`s09`** | 养成·副赛季个人事件 | **420** | 0 | 0 | **420** | 100.0% | 0.0% | 0.0% | 全 3D |
| **`s10`** | P 卡个人剧情 | **1,142** | **141** | 1 | **1,284** | 88.9% | 11.0% | 0.1% | 后期 SSR 起转 ADV v2（141 篇）；1 篇 `bg3d=0` |
| **`s20`** | S 卡支援角色剧情 | **765** | 0 | 0 | **765** | 100.0% | 0.0% | 0.0% | 另 **315** 条为后期 `IsInvisible=True` 无剧本占位 |
| **`s40`** | 官方主线剧情 | **40** | 0 | 0 | **40** | 100.0% | 0.0% | 0.0% | 8 组合 × 5 话全 3D |
| **`s41`** | 偶像个人亲密度剧情 | **82** | 0 | 0 | **82** | 100.0% | 0.0% | 0.0% | 28 人全 3D |
| **`s42`** | 限时活动剧情 | **240** | **100** | 0 | **340** | 70.6% | 29.4% | 0.0% | 后期活动全面切换为 ADV v2（100 篇） |
| **`s43`** | 额外/周年/季节特别剧 | **59** | **33** | 1 | **93** | 63.4% | 35.5% | 1.1% | 2.5/3 周年等 33 篇为 ADV v2；另 88 个 `.acb` 归下方辩论剧 |
| **`s44`** | Episode Zero 起源长篇 | 0 | **196** | 0 | **196** | 0.0% | 100.0% | 0.0% | 28 人 × 7 话，**100% ADV v2 3D** |
| **`s61`** | 偶像/制作人生日特别剧 | **55** | **56** | **88** | **199** | 27.6% | 28.1% | 44.2% | 第 1~2 年混用 v1 3D/2D 背景；第 3 年 56 篇全切 ADV v2（含 2 篇双残留已去重） |
| **`s70`** | 语音小剧场 / OffSkit | 0 | 0 | **248** | **248** | 0.0% | 0.0% | 100.0% | 56 篇 `bg_2dset=1` + 192 篇 `bg3d=0` |
| **`s80`** | 新手教程剧情 | **4** | **2** | 0 | **6** | 66.7% | 33.3% | 0.0% | 4 篇 v1 + 2 篇 v2 |
| **小计（ADV 引擎内）** | **`s01~s80` 全部可游玩 ADV** | **3,414** | **528** | **1,717** | **5,659** | **60.3%** | **9.3%** | **30.3%** | 2D 列含 `1,524` 篇 `bg_2dset=1` + `193` 篇 `bg3d=0`；另计 325 占位/无文本 |
| **`Chain`** | 手机聊天（`MstChainTalk`） | 0 | 0 | **316** | **316** | 0.0% | 0.0% | 100.0% | 纯 2D 对话（3,136 条消息 + 588 个 `s60` 语音包） |
| **`Discussion`** | 推理辩论文字剧（`9999`） | 0 | 0 | **1** | **1** | 0.0% | 0.0% | 100.0% | 纯 2D 明文剧本（`discussionscenario_9999.txt` + 88 个 `s43` 语音包） |
| **全作总计** | **ADV + 纯 2D 系统** | **3,414** | **528** | **2,034** | **5,976** | **57.1%** | **8.8%** | **34.0%** | 核平校验：`3,414 + 1,717 + 2(s61双残留) = 5,133` 份 `s*.json`；`528 = 528` 份 `.unity` / `_storylog.bytes` |

---

## §3 问题三：发生在 283 事务所各房间内的 3D 剧集清单与数量

通过对全部 **5,143 份 ADV v1 `.bytes`** 的 `Command_bg_change (22)` 指令（查 `scenariotable.txt` 的 `bgTable`）与全部 **528 份 ADV v2 `.unity`** 的场景依赖图进行全量扫描并按剧集 ID 去重（同一集可能切换昼/夜或切换多个房间，因此分房间之和大于总去重数），283 事务所各房间 3D 剧集分布如下：

### 3.1 283 事务所楼内核心房间（直接服务 `D:\283_World` 室内 3D 复刻）

| 房间区域 | 对应官方 3D 资产编号与关键 FBX/材质实证 | ADV v1 全 3D 剧集数 | ADV v2 全 3D 剧集数 | 3D 剧集去重合计 | （附：v1 `bg_2dset=1` 轻对话数） | 3D 剧集按大类分布 | 典型剧集样本 |
|---|---|---:|---:|---:|---:|---|---|
| **1. 事务所主办公区**<br>（起居沙发/茶水间/制作人办公桌/内走廊连通楼层） | • ADV v1：`bgmodel_0010`(昼,763)、`0011`(夜,93)、`0012`(夕/含 `office_pdesk.fbx`,51)、`0013`(变体,21)、`0014`(1)、`0017`(圣诞装饰,25)、`3212`(3)、`3213`(1)、`cs_bgmodel_0014`(1)<br>• ADV v2：直接挂载 `office_living.fbx` / `office_kitchen.fbx` / `office_corridor.fbx` / `office_pdesk.fbx`（**182 篇**）及新版变体 `bgmodel_0012`(16)、`0018`(新版厨房,12)、`3210`(2)、`3211`(3)、`3212`(1)、`3214`(沙发木饰新版,94)、`3215`(7)、`3217`(2) | **939** | **183** | **1,121** | 1,443 | `s10`(379)、`s20`(188)、`s02`(122)、`s08`(80)、`s42`(77)、`s44`(73)、`s01`(63)、`s43`(45)、`s41`(41)、`s61`(30)、`s40`(10)、`s09`(7)、`s80`(6) | v1: `s01_01010000_00`, `s10_31900100_01`(圣诞), `s40_01010000_01`<br>v2: `s10_30100900_01`, `s10_30501000_01`, `s44_01080199_00` |
| **2. 舞蹈 / 声乐练习室群** | `bgmodel_0070`(`m_room_dance_a_00.mat` 昼, v1:212/v2:78)、`0071`(`room_dance_b`+镜面, v1:16/v2:1)、`0072`(`room_dance_a_01` 夕/夜, v1:20/v2:27)、`0073`(大练习室, v1:35/v2:21)、`0074`(夜练习室, v1:18/v2:28)、`0075`(复用 `0070.fbx`, v1:46)、`0078`(v2 稽古场, v2:9) | **323** | **119** | **442** | 1 | `s10`(86)、`s09`(66)、`s44`(66)、`s42`(65)、`s20`(38)、`s01`(36)、`s43`(34)、`s02`(33)、`s41`(10)、`s61`(5)、`s40`(3) | v1: `s01_01010000_02`, `s01_05010000_04`, `s02_03170000_04`<br>v2: `s10_30201000_01`, `s42_01890300_01` |
| **3. 会议室 / 作战白板室** | `bgmodel_0200`(v1:22)、`bgmodel_0201`(v1:6, v2:1)，均含独立 `.fbx`（搭配 `amb_office_kitchen_day` / 企划白板/模造纸讨论戏） | **28** | **1** | **29** | 0 | `s10`(12)、`s01`(5)、`s20`(4)、`s02`(3)、`s61`(2)、`s09`(1)、`s43`(1)、`s44`(1) | v1: `s01_03020000_02`(夏叶贴计划模造纸), `s01_02020000_01`<br>v2: `s44_01240100_00` |
| **4. 事务所走廊与门厅特写** | `bgmodel_0270`（复用 `office_door.fbx` + `m_office_corridor.mat` + `t_office_corridor.png`） | **5** | **1** | **6** | 0 | `s10`(2)、`s02`(1)、`s20`(1)、`s41`(1)、`s44`(1) | v1: `s02_02180000_03`, `s41_25000000_03`<br>v2: `s44_01140102_00` |
| **5. 社长室 / 独立办公桌景** | `bgmodel_0015` / `cs_bgmodel_0015`（含 `pc`/`paper`/`pod`/`wood` 材质） | **0** | **0** | **0**（未在常规剧情调用） | 0 | 仅在抽卡过场 `gashaeffect.unity` 与 18 个卡片觉醒/UCS 演出预制体（`cut_s10_*_pcs_*.prefab` 等）中作为 3D 办公桌/面试背景调用 | `gashaeffect.unity`、`cut_s10_30100400_03_pcs_01_01.prefab`（共 19 处演出引用） |
| **核心楼内 3D 去重总计** | **房间 1~4 跨集去重合并** | **1,250** | **254** | **1,503** | **1,444** | 占全作 3,942 篇真 3D 剧集的 **38.1%** | 另注：箱庭/拍照模式另有 `dioramabackground_0001_0101/0201/0301.unity`（事务所昼/夕/夜） |

### 3.2 283 关联外围场景（外观/屋顶、乐屋/休息室、283 宿舍）

| 关联场景 | 对应 3D 资产编号与实测判据 | ADV v1 全 3D | ADV v2 全 3D | 3D 去重合计 | 典型剧集样本 |
|---|---|---:|---:|---:|---|
| **事务所外观 / 入口 / 门口街道** | `bgmodel_0180~0181`(3D 网格，强关联 `amb_office_exterior` 45 次)、`0182~0183` & `0920~0922`(平面远景板) | 231 | 77 | **308** | `s01_02030000_99`, `s01_01030000_03`, `s10_30300800_01` |
| **休息室 / 后台乐屋群** | `bgmodel_0050`(`m_room_0039_trot_00.mat`)、`0053`、`0054`、`0055`、`0056`（含部分事务所休息区与演出后台共用） | 352 | 73 | **425** | `s01_02020000_05`, `s01_02030000_02`, `s10_30101000_01` |
| **283 宿舍起居室 / 餐厨 / 和室** | `bgmodel_2620`(宿舍起居与开放吧台)、`bgmodel_0060~0062`(`m_room_0231_dining_00.mat`)、`bgmodel_0470` | 51 | 44 | **95** | `s01_03010000_00`, `s01_01030000_02`, `s10_32200800_01` |

---

## §4 问题四：官方所有车厢 / 汽车内饰 3D 场景与坐姿动画复用清单

### 4.1 官方车厢 / 汽车内饰 3D 场景全景表（经音效共现 + 台词检索 + 依赖图三重实证）
通过对 190,388 条索引、`scenariotable.txt` 车内音效（`amb_inside_car` / `driving_inside_car` / `door_open_car` / `amb_inside_bus` / `amb_inside_train_commuter`）以及全量台词检索，官方 3D 车厢资产分为 **4 大道路车辆家族 + 1 个通勤电车家族 + 专属车窗/道具补件**：

| 车辆类别与用途 | 官方 `BgModel` 编号与昼夜变体 | 核心 3D 网格 (`.fbx`) 与本地 DMM 哈希 (`<SCSP_DMM_DIR>\`) | 实证音效/台词特征 | ADV v1 3D 集数 | ADV v2 3D 集数 | 典型剧情样本 |
|---|---|---|---|---:|---:|---|
| **1. 283 制作人社用车 / 普通轿车内饰（最主力！）** | `bgmodel_2080`（昼）<br>`bgmodel_2081`（夕）<br>`bgmodel_2082`（夜） | 3 者共用 **`bgmodel_2080.fbx`**，仅切换昼/夕/夜材质贴图：<br>• `2080`: `FS/FSLDTHYIPF5UEE7MFSSJL3O73U`<br>• `2081`: `4Q/4QPDYVBKHK4IB6ADTPAO7BSNCY`<br>• `2082`: `7J/7JCQZQE6AG7NKIB5YPXMHSDS6Q` | **92.3%** 的 v1 剧集播放 `amb_inside_car` / `driving_inside_car` / `door_close_car`；明确出现制作人开车载真乃/恋钟/露卡移动戏 | **104**（`2080`:52, `2081`:14, `2082`:41 去重前） | **85+**（`2080`:85, `2081`:21, `2082`:21，多集跨昼夜） | `s10_30100900_02`（真乃婚纱卡轿车绕路）<br>`s01_02020000_00`（恋钟忘带便当上车）<br>`s01_08010000_05`（夜车送露卡） |
| **2. 出租车 / 轿车车内变体系列** | `bgmodel_2084` / `2085` / `2086`（昼/夕/夜，共用 `2084.fbx`）<br>`bgmodel_2083` / `2087` / `2088` / `2089` | • `2084`: `RG/RGHTP4X6IRWHKDQZVAO23ORPNU`<br>• `2085`: `CQ/CQS5NRFPLED53RPZYQIHJHY5YA`<br>• `2086`: `L7/L7LD2KXXEMUF3PZA4V6RZVFR4U`<br>• `2083`: `H4/H4OLGJ3DK2N6E7VWA6PLN4CMN4`<br>• `2087`: `SG/SG3PPDXDCITF4QT76TDXIQNRXQ`<br>• `2089`: `MZ/MZN5B76KLAHALZE33F65TZ7WCQ` | `s20_32500200_01` 明确出现说话人 `タクシー運転手`（出租车司机）；`2084`/`2087` **100%** 绑定 `amb_inside_car` / `window_open_car` | **14**（去重） | **12**（去重） | `s20_32500200_01`（美琴出租车）<br>`s02_01240000_02`（日花车窗戏，调用 `caroutA_lp`）<br>`s10_30901000_02` |
| **3. 商务保姆车 / 豪华车（ロケバス/加长车）** | `bgmodel_0170` | **`bgmodel_0170.fbx`**<br>• `0170`: `SL/SLJCWWCOEATWL4JOBIQT6JQEZQ` | **94.4%**（34/36 集）播放 `amb_inside_car` / `driving_inside_car`；`s01_02030000_05` 台词明确提及 5 人同乘豪华车/保姆车 | **36** | **8** | `s01_02030000_05`（L'Antica 5 人乘车）<br>`s10_30101000_03`<br>`s42_01240100_04` / `07` |
| **4. 外景大巴 / 合宿大巴 / 公交车厢** | `bgmodel_0280` / `0281` / `0282` / `0283` | `bgmodel_0280.fbx`~`0282.fbx`<br>• `0280`: `H6/H6GK37VHYRDO6Q3BSOSUBKWYOY`<br>• `0281`: `AR/ARKSOTGIOONVS2XVMEAOK2FVIE`<br>• `0282`: `5Y/5YAUGE24I7VR5UG4TZCAOB7GGQ`<br>• `0283`: `MG/MGV7VBPVBDSUAJ3QJGPNLYUPII` | 强关联 `amb_inside_bus`、`door_open_bus`、`door_close_bus`（多用于组合合宿大巴与远征车厢） | **17**（去重） | **3**（去重） | `s01_03010000_01`（放クラ坐大巴去合宿）<br>`s43_03030000_00` / `99`<br>`s44_01140102_00` |
| **道路车辆去重合计（1~4）** | **15 个 `BgModel` 变体** | 全部未加密 UnityFS（含 4 字节固定头） | — | **173** | **93** | **共 266 篇去重 3D 汽车/保姆车/大巴剧集** |
| **5.（补充）通勤电车车厢** | `bgmodel_0690` / `0691` / `0692` / `0693` / `0695`（另 `0698` 为平面板） | `bgmodel_0690.fbx`~`0693.fbx`（`0690`: `SO/SO5TLUWKEHX4OJDWSDQR5FF5ZQ`） | `amb_inside_train_commuter`、`train_leave_station`、`bgmodel_0690.anim` 车厢摇晃动画 | **12** | **6** | `s40_05050000_04`、`s10_32301000_03`、`s42_01230100_07` |
| **6.（补充）独立车辆道具与车窗特效** | • `s43_02030000_02_car.prefab` (`ouqjwhi/car.mesh`)<br>• `bgmodel_3250` / `3251` (`car01/02.mat`)<br>• 专属车窗材质：`mt_s10_32201000_02_carwindow.mat`、`s42_01890300_02_carmirror.mat`、`s42_01240100_06_bus_window01_000_d.mat`、`s42_01240100_05_car_phone_screen_000.mat` | • `s43_02030000_02_car.prefab`: `W3/W3XOW2MNQAL52ZREOZPJASSW5M`<br>• `bgmodel_3250.prefab`: `WX/WXM5QODOHFHGXPWFTASQJ6LEHY`（注：`3250/3251` 为带停放车辆的户外街景/停车场，非车厢内饰，用于 24 篇 v2 剧集） | 含独立后视镜、流动车窗景、车载手机屏材质，适合做车窗动态背景参考 | — | 28 篇引用 | `s43_02030000_02`、`s42_01890300_02`、`s10_32201000_02`、`s42_01240100_05~08` |

---

### 4.2 官方车厢剧情实际调用的坐姿 / 乘车动画清单（供摄影棚副驾驶坐姿直接复用）

全库共检索出 **300 个**坐姿/车内 `.anim`（全部为标准 Unity Mecanim Humanoid 95-DoF 肌肉曲线，**全员 28 位偶像零重定向通用**，直接可被 `SCSPPoseWorker` 或 Unity 6 `Animator`/`PlayableGraph` 播放）。按摄影棚副驾驶复用优先级分 5 组列出：

#### 第一优先级：6 套官方标准角色坐姿待机（车厢剧最高频！直接按偶像 `MotionType` 匹配）
实测在轿车（`2080~2082`）、保姆车（`0170`）、大巴（`0280`）与电车（`0690`）中，官方使用 `chara_initial_sitwait01_lp.anim` ~ `06_lp.anim` 作为**最核心的车内常驻坐姿**（覆盖 100+ 车厢剧集）：

| 动画文件名 | 索引路径与本地 DMM 哈希 | 车厢剧实测频次（v1+v2） | 对应的官方 `MotionType` 与适配偶像（`MstCharacterInfo` 实测） |
|---|---|---:|---|
| **`chara_initial_sitwait01_lp.anim`** | `root/assetbundles/chara_initial_sitwait01_lp.anim`<br>`3P/3PVY6FGHXDU2FOLL44HQHYMQCI` | 30+ 集 | **Type 1（温柔/自然）**：`01`真乃、`10`智代子、`22`小糸、`23`雏菜、`27`羽那、`28`春希 |
| **`chara_initial_sitwait02_lp.anim`** | `root/assetbundles/chara_initial_sitwait02_lp.anim`<br>`YO/YOLV4JKT3HWEDLQX7R5ZBYXGQM` | 45+ 集 | **Type 2（文静/内敛）**：`08`雾子、`12`凛世、`15`甜花 |
| **`chara_initial_sitwait03_lp.anim`** | `root/assetbundles/chara_initial_sitwait03_lp.anim`<br>`ZR/ZR2UUSSWJMPT63UGINIK6DOKTQ` | 48+ 集 | **Type 3（元气/活泼）**：`03`巡、`07`结华、`09`果穗、`11`树里、`14`甘奈 |
| **`chara_initial_sitwait04_lp.anim`** | `root/assetbundles/chara_initial_sitwait04_lp.anim`<br>`XT/XTE4XAH3Y5H5QES7GG4TBHYKWI` | 25+ 集 | **Type 4（随性/慵懒）**：`05`摩美美、`17`朝日、`20`透、`24`日花 |
| **`chara_initial_sitwait05_lp.anim`** | `root/assetbundles/chara_initial_sitwait05_lp.anim`<br>`XF/XF3ZLYP4ZZYITKBEVM4MXZ4SJU` | 40+ 集 | **Type 5（飒爽/端庄）**：`02`灯织、`06`咲耶、`19`爱依、`21`圆香、`25`美琴、`26`露卡 |
| **`chara_initial_sitwait06_lp.anim`** | `root/assetbundles/chara_initial_sitwait06_lp.anim`<br>`Z5/Z54WJMIVDW74EB4FLM4UDVPIQI` | 20+ 集 | **Type 6（优雅/大姐）**：`04`恋钟、`13`夏叶、`16`千雪、`18`冬优子 |

> 另配套 6 条起立衔接过渡循环：`chara_initial_sitwait01_lp_for_standup.anim` ~ `06_lp_for_standup.anim`（在 `s42_01220100_*`、`s43_03030000_*` 等 ADV v2 车厢下车桥段使用）。

#### 第二优先级：7 条官方专属“车内/车窗”动画（`chara_initial_carout*`）
官方专门为乘车靠窗/下车前张望制作的 7 条原生动作（例如 `s02_01240000_02` 在 `bgmodel_0170` / `2087` 中调用 `chara_initial_caroutA_lp`）：
- `chara_initial_carout_wait.anim`（`TM/TM3TE2HVIF6K4CVXFKYMUZ5BGM`，16.4 KB）—— 车内靠窗待机
- `chara_initial_carouta_in.anim`（`I2/I2WOCLS7LUESUW22NTYLSRESLY`） / `chara_initial_carouta_lp.anim`（`CJ/CJFPUQWIG3IREPO7A6QL4JQHZY`） / `chara_initial_carouta_out.anim`（`Z2/Z2HWXA76K3KFAK4ZCN3BGMPDQ4`）—— 乘车眺望/探身 A 套完整入-循环-出
- `chara_initial_caroutc_in.anim`（`4A/4AHJQS4X22SU2DZRBW4E6VD3XM`） / `chara_initial_caroutc_lp.anim`（`LR/LRM5MA47YLRCXWJE32Q3MPR4OY`） / `chara_initial_caroutc_out.anim`（`5I/5IFT76AZLVRSB6FANKGPDTK7N4`）—— 乘车眺望/探身 C 套完整入-循环-出

#### 第三优先级：车厢高频生活互动坐姿（手机 / 打盹 / 看窗外 / 看台本 / 挥手）
全部在 `bgmodel_2080~2089`、`0170`、`0280`、`0690` 实测调用过，极适合副驾驶丰富微表演：
- **坐姿看手机 / 发消息（34 条）**：`chara_initial_sitphonewait01~06_in/lp/out.anim`（含 `02`/`04` 的 `_mirror` 镜像版）、`chara_initial_sitphone01~06_in/lp/out.anim`（含 `03b`）、`chara_initial_phonecall_sit02.anim`
- **坐姿打盹 / 车上小憩（7 条）**：`chara_initial_sitsleepa01_in/lp/out.anim`、`chara_initial_sitsleepb01_lp/out.anim`、`chara_initial_sitsleepb01_2_lp/out.anim`（实测在 `s10_22101200_02`、`s10_30900300_03`、`s42_01890300_99` 等长途车戏调用）
- **坐姿看窗外 / 观望（6 条）**：`chara_initial_sitwatch01~06_lp.anim`（如 `s10_32400300_03` 轿车内调用 `sitwatch04_lp`）
- **坐姿看台本 / 翻页（11 条）**：`chara_initial_sitread01~06_lp.anim`、`chara_initial_sitreada01_in/lp/turnlp/out.anim`、`chara_initial_sitreadb01_lp.anim`
- **坐姿挥手（4 条）**：`chara_initial_sitwavehands01_lp.anim`、`chara_initial_sitwavehands02_in/lp/out.anim`
- **定制剧情坐姿（42 条 `mota_*_adsit` / `sit_lp` / `sofa`）**：如轿车剧实测复用过的 `Mota_s10_21800100_03_18_03_adsit.anim`、`mota_s43_03020000_99_10_sit_lp.anim`、`mota_s44_01070103_sleep01~03_adsit.anim`

#### 第四优先级：制作人（主驾驶 / 坐姿）专用动画（`motion91_sit*`，共 16 条）
- `motion91_sit_a_lp.anim`（`2O/2OXGVOI2VTJRO7YNAI5BZJW5AQ`）—— 实测在 `s10_30100900_02`、`s10_30101000_03`、`s10_30300900_02` 等 **9 集 ADV v2 轿车剧**中直接调用
- `motion91_sit_b_lp.anim`（`GF/GFWSB65ABW5ZQVOJPVU4GPVHN4`）、`motion91_sit_c_lp.anim`（`OE/OEZ4IL5TF6L7RLIF25CVU2I2TA`）及配套 `standup`、`joinhands`、`typing`、`presseye`、`sleep` 变体

#### 第五优先级（关键防穿模诀窍！）：123 条服装裙摆修正附加轨（`admot_dress_sitwait*`）
- 命名规律：`admot_dress_sitwait<01~06>_<4位服装ID>_<2位偶像+服装码>.anim`（例如樱木真乃私服 `admot_dress_sitwait01_0004_01sc01.anim`、黛冬优子 `admot_dress_sitwait06_0021_18pl01.anim`、浅仓透 `admot_dress_sitwait04_0023_20sc01.anim`）。
- **为什么必须留意**：官方 ADV v2 车厢剧在给偶像播放 `chara_initial_sitwait0X_lp.anim` 时，几乎都会**同时叠加一条对应服装的 `admot_dress_sitwait*` 附加骨骼动画**，用于把裙摆骨骼自然折平在腿面/座椅上，避免短裙或百褶裙直接穿过大腿与副驾座椅靠背。摄影棚做副驾驶坐姿时，如果角色穿裙装，直接叠加同款 `admot_dress_sitwait*` 可省去大量手工修布料穿模。

---

## §5 问题五：官方章节中日标题映射表命中率与 5 个完整关联样本

### 5.1 官方章节 / 剧集中日标题映射命中率实测表
将已解密的日文原表 [localizetext.bytes](file:///d:/DeepSeek-Workspaces/default-workspace/eidolon-sc/eidolon-sc-main/.scratch/corpus/scsp_raw/localizetext.bytes) 与汉化表 [localify.json](file:///D:/xue/SONGforPRISM/scsp_localify/localify.json)、以及日/中剧本目录进行全量逐条比对：

| 映射表 / 资产层 | 关联主键方式 | 日文有效条目数 | 中文表命中数 | **键命中率** | 中文≠日文（实译率） | 缺失 / 未译原因说明 |
|---|---|---:|---:|---:|---:|---|
| **`mlADVInfo_Title_<sXX_########>`**（全剧集小节标题，1,545 张子表汇总） | 表名=`sXX_########`，Key=`int(尾号)` | **4,399** | **4,383** | **99.64%** | 3,628 (82.47%) | 仅缺 16 条：`s43` 缺 10 条（最新 3rd Anniv.）、`s20` 缺 4 条、`s61` 缺 2 条；另有部分纯英文标题如 `STIMULATION`、`Distance` 保留原文故 ZH==JP |
| **`mlADVInfo_Summary_<sXX_########>`**（剧集剧情简介） | 同上 | **3,897** | **3,883** | **99.64%** | 3,542 (90.89%) | 与 `Title` 同批仅缺最新 14 条 |
| **`mlStory_MainStoryChapterTitle`**（主线 8 组合章名） | `MstMainStoryChapter.Id` (`1~8`) | **8** | **8** | **100.0%** | 8 (100.0%) | 全覆盖 |
| **`mlStory_MainStoryTitle`**（主线 40 话标题） | `MstMainStory.Id` (`1~40`) | **40** | **40** | **100.0%** | 40 (100.0%) | 全覆盖 |
| **`mlStory_IdolStoryTitle`**（偶像个人亲密度 82 话标题） | `MstIdolStory.Id` (`1~82`) | **82** | **82** | **100.0%** | 82 (100.0%) | 全覆盖 |
| **`mlStory_EventStoryTitle`**（活动 340 话话数标题） | `MstEventStory.Id` | **340** | **340** | **100.0%** | 340 (100.0%) | 全覆盖 |
| **`mlEvent_Title`**（112 期活动大标题） | `MstEvent.Id` | **112** | **108** | **96.4%** | 86 (76.8%) | 缺最新 4 期活动 |
| **`mlStory_EpisodeZeroStoryTitle`**（Episode Zero 196 话标题） | `MstEpisodeZeroStory.Id` | **196** | **196** | **100.0%** | 166 (84.7%) | 全覆盖（30 条为汉字/英文保留原形） |
| **`mlStory_ExtraStoryCategoryTitle`** / **`SubCategoryTitle`** / **`Title`** | `MstExtraStory* .Id` | **5 / 21 / 263** | **5 / 20 / 251** | **100% / 95.2% / 95.4%** | 5 / 17 / 247 | 缺 SubCat 21 `3rd Anniversary Story` 及其 10 话 |
| **`mlProduceIdolText_Name`** / **`mlSupportCharaText_Name`**（P卡/S卡名） | 6 位卡 ID（即 `s10`/`s20` 核心前 6 位） | **833 / 292** | **829 / 291** | **99.5% / 99.7%** | 806 / 237 | 仅缺最新 4 张 P 卡与 1 张 S 卡 |
| **ADV v1 剧本正文 JSON**（`scsp_raw` vs `scsp_localify/scenario/`） | 路径 `<前缀>/<8位码>/<完整ID>.json` | **5,133** | **5,133** | **100.00%** | — | **ADV v1 100% 双语对齐**；ADV v2 528 篇仅日文 `_storylog.bytes` |

> **分前缀 `mlADVInfo_Title_*` 命中明细**：`s01`(192/192, 100%)、`s02`(336/336, 100%)、`s03`(80/80, 100%)、`s08`(80/80, 100%)、`s09`(420/420, 100%)、`s10`(1284/1284, 100%)、`s20`(1076/1080, 99.6%)、`s40`(40/40, 100%)、`s41`(82/82, 100%)、`s42`(340/340, 100%)、`s43`(83/93, 89.2%)、`s44`(196/196, 100%)、`s61`(168/170, 98.8%)、`s80`(6/6, 100%)。

---

### 5.2 5 个端到端完整关联样本（覆盖五大类 + ADV v1/v2 + 283 事务所 & 车厢实证）

#### 样本 1：养成组合主线（ADV v1 全 3D · 283 事务所主区）
- **Scenario ID**：`s01_01010000_00`
- **编码解码**：`s01`（养成组合主线） + `01`（illumination STARS） + `01`（第 1 章） + `0000` + `_00`（序章）
- **引擎判定**：`MstAdvInfo.IsNewAdv = False`；含 `.json` + `.bytes` + `_camera.json` + `_position.json` + `_motionsequence.json` + `_unit.json`（全 3D ADV v1）
- **官方中日标题与简介**（表 `mlADVInfo_Title_s01_01010000[0]` / `Summary`）：
  - 日文：**輝きの始まり**
  - 中文：**光辉的开始**
  - 中文简介：被制作人告知要组建组合的真乃、灯织、巡的 3 人……仍不了解彼此的 3 人开始了自我介绍。
- **3D 场景与动作调用**：`.bytes` 指令 `Command_bg_change(22, 3)` → `bgTable3 = Prefabs/BG/BgModel_0010`（**283 事务所主区·昼**）；动作序列调用 `chara_initial_wait01_lp` 等。
- **双语剧本实录验证**（`scsp_raw/s01_01010000_00.json` ↔ `scsp_localify/scenario/s01/01010000/s01_01010000_00.json`）：
  - `SCENARIO_s01_01010000_00_0010`：「今日は集まってくれてありがとう / 実は、３人に大事な話があるんだ」↔「今天谢谢你们能聚过来 / 其实，我有件重要的事要跟你们三个人说」

#### 样本 2：官方主线剧情（ADV v1 全 3D）
- **Scenario ID**：`s40_01010000_01`
- **编码解码**：`s40`（官方主线） + `01`（第 1 章） + `01`（illumination STARS） + `0000` + `_01`（第 1 话）
- **MasterData 关联**：`MstMainStory[Id=1, Chapter=1]` → 章名 `イルミネーションスターズ` / **illumination STARS**；话名 `イルミネメインストーリー1話` / **illumination STARS主线剧情1话**
- **官方中日副标题与简介**（表 `mlADVInfo_Title_s40_01010000[1]`）：
  - 日文：**雲と光のラプソディア**
  - 中文：**云与光的Rhapsodia**
  - 中文简介：天空还没有太阳，一片昏暗。真乃似乎正在床上睡着……距离起床闹钟响起还有一会儿。
- **双语剧本实录验证**（`scsp_localify/scenario/s40/01010000/s40_01010000_01.json`）：
  - `SCENARIO_s40_01010000_01_0030`：「おはよう、ピーちゃん / ごめんね……起こしちゃった……？」↔「早上好，小P / 对不起……把你吵醒了……？」

#### 样本 3：P 卡 SSR 个人剧情（ADV v2 `.playable` Timeline · 制作人轿车内饰 + 283 事务所）
- **Scenario ID**：`s10_30100900_02`
- **编码解码**：`s10`（P 卡剧情） + `3`（★3 SSR） + `01`（樱木真乃） + `009`（第 9 张 SSR） + `00` + `_02`（第 2 话）
- **MasterData 与卡名关联**：`MstProduceIdolEvent[Id=1320, MstProduceIdolId=301009]` → 卡名 `【この大地に息吹くこころ】` / **【在这大地上呼吸的心】**
- **官方中日标题与简介**（表 `mlADVInfo_Title_s10_30100900[2]`）：
  - 日文：**これまでに向けて**
  - 中文：**向着过往的时光**
  - 中文简介：真乃为该以怎样的心情走上红毯而苦恼。新的启程也许意味着与『至今为止』的告别……
- **引擎判定与 3D 车厢/坐姿实测**（`IsNewAdv=True`，Bundle `GB/GBPG6A66WVYHKIBC3RAE3BNKIA`）：
  - Timeline：`s10_30100900_02.playable`
  - 3D 场景：**`bgmodel_2080` + `bgmodel_2081`（制作人轿车内饰昼/夕）** + 23 个 `office_*.fbx`（283 事务所）+ `bgmodel_0854`/`0858` 等
  - 实测调用坐姿动画：**`chara_initial_sitwait01_lp.anim`**（真乃 Type 1 坐姿）、**`motion91_sit_a_lp.anim`**（制作人坐姿）、**`admot_dress_sitwait01_0004_01sc01.anim`**（真乃私服裙摆防穿模轨）
  - `_storylog.bytes` 日文开场实录：プロデューサー「…………なあ、真乃」「少しさ、寄り道していいかな」

#### 样本 4：限时活动剧情（ADV v2 `.playable` Timeline · 轿车/巴士车窗戏）
- **Scenario ID**：`s42_01240100_06`
- **编码解码**：`s42`（限时活动） + `01`（活动型） + `24`（跨组混编组 24：雾子 & 浅仓透） + `01`（第 1 次） + `00` + `_06`（第 6 话）
- **MasterData 与活动名关联**：`MstEventStory[Id=103207, MstEventId=32]` → 活动名 `十瞬` / **十瞬**；话数 `第6話` / **第6话**
- **官方中日小节标题**（表 `mlADVInfo_Title_s42_01240100[6]`）：
  - 日文：**霧のなかの風景**
  - 中文：**雾中的风景**
- **引擎判定与 3D 车厢/坐姿实测**（`IsNewAdv=True`，Bundle `I6/I6NKOVNAY6PYR6SWT4QG6TDHSE`）：
  - Timeline：`s42_01240100_06.playable`
  - 3D 场景与车内特写材质：**`bgmodel_2080` / `2081`（轿车内饰）** + `s42_01240100_06_bus_window01_000_d.mat`（巴士流动车窗）+ `s42_01240100_05_car_phone_screen_000.mat`（车内手机屏）
  - 实测调用坐姿动画：**`chara_initial_sitwait02_lp.anim`**（雾子 Type 2 坐姿）、`admot_dress_sitwait02_0147_08pl01.anim`、`admot_dress_sitwait04_0023_20sc01.anim`（浅仓透私服裙摆坐姿轨）

#### 样本 5：Episode Zero 个人起源长篇（ADV v2 `.playable` Timeline · CoMETIK 郁田春希）
- **Scenario ID**：`s44_01280100_00`
- **编码解码**：`s44`（Episode Zero） + `01`（类型） + `28`（郁田春希） + `01`（第 1 章） + `00`（序章） + `_00`（主场景）
- **MasterData 关联**：`MstEpisodeZeroStory[Id=190, MstIdolId=28, EpisodeNumber=0]`
- **官方中日标题**（表 `mlStory_EpisodeZeroStoryTitle[190]` & `mlADVInfo_Title_s44_01280100[0]`）：
  - 日文：**見えない足**
  - 中文：**看不见的脚**
- **引擎判定与 3D 资产实测**（`IsNewAdv=True`，Bundle `QD/QD5WGLMJQ633YVXGXZ4MFWS4CA`）：
  - Timeline：`s44_01280100_00.playable`
  - 3D 场景：`bgmodel_0353`、`bgmodel_0680` 等 13 组场景/背景板；调用 `admot_dress_sitwait01_0330_28pl02.anim`（春希 Type 1 服装坐姿轨）与 `admot_dress_sitwait01_2183_28jhsh.anim`
  - `_storylog.bytes` 日文开场实录：「静かで、何も見えない場所」「どこかへ続く、小さな階段を探して……」「足をばたつかせても、何も触れないまま」
