# 283 World (`scsp-world`)

基于 Unity 6 (URP) 打造的 **283 事务所 3D 实景漫游、全员换装与高分辨率摄影客户端**（《偶像大师 闪耀色彩 Song for Prism》同人非盈利二创工程）。

> **说明**：本仓库**仅包含自研代码、着色器、场景配置、Blender 建模脚本与设计文档**，不包含任何商业字体或原游戏贴图/模型/音频资源。游玩与源码编译所需的全部美术与运行时资源，统一打包在网盘的 **1 个全量资源包** 中。

---

## 核心功能

- **283 事务所内外打通实景**：二楼办公室（`0010`）与三层自建外景大楼无缝衔接，解锁 7 处可传送落点（2F 办公室、楼下街角、1F 北门禁、1F 西南门廊、2F 西外廊、3F 西南露台、天台 RF），带防穿模与天台护栏碰撞。
- **全 28 名偶像换装与多形态套装**：完整支持 3,260 套套装（含 `(フードオフ)` / `(キャストオフ)` / `(ローブオフ)` 多形态与 `キャンバス·ホワイト`）、3,781 个发型、3,061 件饰品（含异色美瞳、妆容、眼镜、耳饰、牙饰）、官方日文原名检索及 `SwitchModel` 部件开关。
- **生动待机与摆拍系统**：支持坐姿自动折裙（`admot`）、自然眨眼与视线跟随、多组心情/动作池、全表情滑条微调。
- **四态光影 + 人物自阴影 + 实时树影**：支持白昼 / 黄昏 / 夜亮 / 夜灭 / 舞台五种预设，室外窗灯/路灯实时近灯感应、4 级软树影、人物 `SelfShadows` 开关与角度/锐度微调、以及浅色哑光布料防过曝保护。
- **高清实时渲染与 4K / 8K 摄影**：默认 `1.5×` 实时线性超采 + `4× MSAA`，支持横版 4K（2× SSAA 超采）、横版 8K 直出、竖版 4K 与透明背景抠图拍照。
- **日常 BGM 与便捷交互**：6 首 283 事务所日常 BGM 随昼夜自动切换、无边框全屏（`F11`）、纯净视角浮动退出条（`H` / `Esc`）。

---

## 下载获取（玩家与开发者共用同 1 个网盘链接）

- **百度网盘（含客户端本体 `115 MB` + 统一全量资源包 `5.58 GB` 共 2 个文件）**：
  - 链接：https://pan.baidu.com/s/1hAWq2r_vir7lSADKVq-CcQ?pwd=scsp
  - 提取码：`scsp`
- **客户端本体 GitHub 镜像**：也可在 GitHub [Releases](https://github.com/youjiwu123/scsp-world/releases) 单独下载 `283_World_v0.1.5` 客户端本体（后续小版本更新同样优先发在 Releases）。

---

## 玩家游玩指南（无需安装 Unity）

1. **下载客户端本体**：从上方百度网盘或 GitHub [Releases](https://github.com/youjiwu123/scsp-world/releases) 下载 `283_World_v0.1.5_本体.zip`（约 `115 MB`），解压到任意不含中文特殊符号的目录。
2. **下载并解压全量资源包**：将上方网盘下载的 `283_World_v0.1.5_全量资源包.zip` 解压到与 `283_World_v0.1.exe` **同级**的目录：
   ```text
   283_World_v0.1.5/
   ├── 283_World_v0.1.exe
   ├── 283_World_v0.1_Data/
   └── AssetCache/          <-- 运行必需（内含 2 字符分片目录）
   ```
   > 提示：同包解出的 `Assets/` 目录仅用于 Unity 源码编译；普通玩家不删不影响运行，也可以直接删掉节省约 `947 MB` 硬盘空间。
3. 双击 `283_World_v0.1.exe` 启动游玩。后续版本更新只需覆盖新的本体包（及少量增量资源补丁），无需重复下载完整资源包。

### 常用快捷键

| 按键 | 功能 |
| :--- | :--- |
| `WASD` + 按住鼠标右键拖动 | 漫游移动与旋转视角（`Shift` 加速） |
| 鼠标滚轮 | 缩放镜头距离 |
| `Q` / `E` | 拍照构图模式下升降机位 |
| `F11` / `Alt+Enter` | 切换原生无边框全屏 / 窗口 |
| `H` / `Esc` | 进入 / 退出纯净视角 |
| `F12` | 一键拍照（保存至用户文档/相册目录） |
| `M` | BGM 静音 / 取消静音 |

---

## 开发者从源码编译指南

### 环境要求
- **Unity `6000.1.16f1`**（Unity 6 LTS，含 Windows Build Support）
- Python 3.10+（仅运行目录构建/校验工具脚本时需要）

### 恢复完整工程步骤
1. 克隆本仓库：
   ```bash
   git clone https://github.com/youjiwu123/scsp-world.git
   ```
2. 将上方网盘下载的 **`283_World_v0.1.5_全量资源包.zip`** 直接解压覆盖到仓库的 **`unity_283/`** 目录内（**切勿删除其中的 `.meta` 文件**）：
   ```text
   scsp-world/
   └── unity_283/
       ├── Assets/          <-- 与源码中的 Assets/_PRISM/... 合并，自动补齐全部 7,681 个美术/索引资产与 .meta
       ├── AssetCache/      <-- 代码自动识别此路径（已被 .gitignore 忽略），无需额外配置
       ├── Packages/
       └── ProjectSettings/
   ```
   > 如需将 `AssetCache` 放在其他盘符，也可在 `unity_283/` 下新建 `gamepack_config.json`（`{"cacheDir": "你的路径"}`）或设置环境变量 `SCSP_CACHE_DIR`。
3. 用 Unity `6000.1.16f1` 打开 `unity_283/` 工程，打开主场景 `Assets/_PRISM/GamePack/Scenes/283World_Playable_v01.unity` 即可运行调试，或通过菜单 `PRISM/GamePack/G4 - 3. Build Standalone 283_World_v0.1.exe` 构建独立可执行程序。

---

## 仓库目录结构

```text
scsp-world/
├── unity_283/
│   ├── Assets/_PRISM/
│   │   ├── Character/     # 角色全局光照、自阴影、布料与表情驱动
│   │   ├── GamePack/      # 客户端核心：实时换装、漫游相机、UGUI、四态环境、拍照快门、BGM
│   │   └── Shaders/       # URP 二次元卡通角色着色器与天空球
│   ├── Packages/          # Unity 依赖清单
│   └── ProjectSettings/   # 工程与图形管线设置
├── blender/src/           # 283 事务所建筑建模与烘焙 Python 脚本
├── tools/                 # 剧本与动作编排辅助工具
├── docs/                  # 场景建筑规范与系统设计文档
└── MASTER_PLAN.md         # 项目总进度与阶段里程碑
```

---

## 版权与免责声明

- 本项目为个人同人技术学习与非盈利二次创作作品，**不用于任何商业用途**。
- 《アイドルマスター シャイニーカラーズ Song for Prism》（THE iDOLM@STER SHINY COLORS Song for Prism）相关角色、服装设计、音乐及美术资产版权归 **Bandai Namco Entertainment Inc.** 及相关权利方所有。
- 本 Git 仓库仅托管自研源码与文档，未包含商业字体或原游戏二进制资源文件。如有侵权请联系立即下架处理。
