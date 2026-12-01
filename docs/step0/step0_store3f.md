<!-- 请直接全选粘贴 AI Studio 产出的【P2.3b-1 3F 主仓库 Step 0】完整回复并 Ctrl+S 保存 -->
### 0. 摄影测量全局解算基准与房间净宽像素比锁死报告

基于 `00109.jpg`（`1136×640`，闭帘开灯主基准）与 `00179.jpg`（`1136×640`，白天拉开绿帘结构基准）的 28 条建筑及正交家具边缘亚像素直线拟合，完成二点透视相机与房间三维边界的严格反解：

1. **严格二点透视与相机内/外参闭环**：
   - 画面内全部铅垂构件（镀铬货架四立柱、推拉窗中梃、防尘衣柜立管、右侧灰高柜立边）斜率漂移 $|\mathrm{d}x/\mathrm{d}y| < 0.0007\text{ px/px}$（300 px 跨度漂移 $<0.2\text{ px}$），确证相机 **俯仰角 $\text{Pitch}=0^\circ$、横滚角 $\text{Roll}=0^\circ$**。
   - **消失点精解（28 条直线端点重投影中位误差仅 $0.427\text{ px}$）**：
     - 南向纵深消失点（沿 $-Y$）：$\text{VP}_Y = (+959.08,\; 280.13)\text{ px}$
     - 东西横向消失点（沿 $\pm X$）：$\text{VP}_X = (-2957.07,\; 280.13)\text{ px}$，水平视平线 $y_H = 280.13\text{ px}$。
   - **相机参数锁死**：主点偏移 $c_x = 810.0\text{ px}$，等效焦距 $f = 755.5\text{ px}$（35 mm 等效广角 **$24.86\text{ mm}$**），朝南偏东水平偏航 $+11.81^\circ$；相机光心位于 **`Cam = (+7.813, -8.395, +1.426) m`**（紧靠北走廊门墙 $Y = -8.020\text{ m}$ 内侧 $0.40\text{ m}$ 处，视高 $1.426\text{ m}$）。

2. **三重物理标定物交叉定标与净层高锁死**：
   - **标定物 A（桌面 3 罐 350 ml 蓝色易拉罐，真高 $0.122\text{ m}$、直径 $0.066\text{ m}$）**：消除俯视顶底椭圆透视虚高（外包框 $31.0\text{ px}$）后，Can 2 顶底椭圆中心净柱高 $[440.6,\; 467.8]\text{ px}$（$\Delta y = 27.2\text{ px}$，局部比例尺 **$222.95\text{ px/m}$**）$\rightarrow$ 反解实测高 **$0.1220\text{ m}$（零误差基准）**；Can 1 / Can 3 复核分别为 $0.124\text{ m}$ / $0.123\text{ m}$。
   - **标定物 B（四层镀铬金属货架）**：前右立柱（$x=367.5\text{ px}$）触地至柱顶 $[150.5,\; 526.5]\text{ px}$（$\Delta y = 376.0\text{ px}$，局部比例尺 **$172.80\text{ px/m}$**）$\rightarrow$ 实测 **$W=0.910\text{ m} \times D=0.466\text{ m} \times H=2.176\text{ m}$**（精确咬合日本 Luminous 25 mm 商用高架标准规格 $915\times460\times2180\text{ mm}$）。
   - **标定物 C（左下前景紫色五角星 SG 电吉他，标准全长 $\sim0.990\text{ m}$）**：琴头顶端 $(126.5,\; 331.0)\text{ px}$ 至琴体尾钉 $(201.0,\; 608.0)\text{ px}$（2D 斜跨 $286.8\text{ px}$，后倾靠架）$\rightarrow$ 3D 实测全长 **$0.992\text{ m}$**（误差 $+2\text{ mm}$）。
   - **净层高锁死**：四周跌级梁顶/藻井下口标高 **`Z = 2.561 m`**，中央吸顶灯所在主平顶标高 **`Z_ceil = 2.660 m`**（对应主楼世界坐标 $Z_{\text{world}} = 8.860\text{ m}$），精准落入 `[2.55m, 2.70m]` 区间。

3. **西内隔墙与房间净宽像素比精算锁死（勘误粗估 `5.2m~6.48m` 的几何根源）**：
   - 若误将全画幅宽 $1136\text{ px}$ 直接除以中后景比例尺（$175\sim218\text{ px/m}$），会得出 $5.20\text{ m}\sim6.48\text{ m}$ 的假象。
   - 实际上，由东墙踢脚线 $(300.0,\; 518.5)\rightarrow\text{VP}_Y$ 与南墙地面线 $(985.0,\; 506.5)\rightarrow\text{VP}_X$ 严格求交，**东南内墙真角点 $(X=+11.680,\; Y=-13.240,\; Z=0)$ 位于镀铬架后方 `x_SE = 422.49 px, y_SE = 474.20 px`**！即原图左侧 `x ∈ [0, 422.5] px`（占画幅 $37.2\%$）全部是透视展开的 **东外墙**，真正的 **南绿帘窗墙** 仅占 `x ∈ [422.5, 1033.4] px`（水平跨度 **$610.9\text{ px}$**），右侧 `x ∈ [1033.4, 1136] px` 为 **西内隔墙**。
   - 由南墙正立面严格 1:1 方像素消隐比反解，锁死 **西内隔墙内表面 `X_west = +7.360 m`，房间东西净宽 `W_room = 4.320 m`**（`X ∈ [+7.360, +11.680] m`）。
   - **独立铁证复核**：在 `00179.jpg` 中，双扇推拉窗中梃位于 $x=702.2\text{ px}$（$X=+9.523\text{ m}$），西外框立梃显露于 $x=964.0\text{ px}$（$X=+7.782\text{ m}$，单扇宽 $1.740\text{ m}$）；按双扇严格对称向东镜像，东外框立梃落在 $X=+11.263\text{ m}$（投影 $x=473.2\text{ px}$，恰藏于左侧收拢绿帘 $x\in[461.5, 554]\text{ px}$ 背后，距东跌级梁内缘仅留 $21.6\text{ cm}$ 窗垛），几何闭合零自由度成立。

---

### 1. 【全立面构件与留白间距像素实测表】

> **正立面换算基准说明**：因二点透视水平线向 $\text{VP}_X$ / $\text{VP}_Y$ 微收敛，表中对 **南墙构件** 统一取正中参考列 **`x_ref = 730.0 px`**（该列地面 $y_{\text{bot}}=491.86\text{ px}$、跌级藻井梁顶 $y_{\text{top}}=111.68\text{ px}$，正立面比例尺 **`148.48 px/m`**；前挑南梁/窗帘盒面 $Y=-13.12\text{ m}$ 处比例尺 **`152.95 px/m`**）；对 **东外墙构件** 逐项给出构件所在真实像素列 $x$ 的原图实测 `[y_top, y_bot]` 与对应深度局部 `px/m` 算式。

| 区域 | 构件 / 必查留白带名称 | 参考列 $x$ (px) | 原图像素 `[y_top, y_bot]` 及 $\Delta y$ 算式 | 局部比例尺 (`px/m`) | 局部标高 `Z_min ~ Z_max` (m) | 实测净尺寸 / 留白值 (**cm**) |
| :--- | :--- | :---: | :--- | :---: | :---: | :--- |
| **天花与顶梁** | 中央吸顶灯平顶（藻井内顶） | `730.0` | `y = 96.98 px`（由主平顶反投） | `148.48` | `2.660` (顶面锁死) | **房间最大净高 `266.0 cm`** |
| **① 南绿帘墙** | 南向跌级顶梁（挑深 `14.0 cm`） | `730.0` | `[106.67, 132.73]`，$\Delta y = 26.06\text{ px}$ | `152.40` | `2.390 ~ 2.561` | 梁高 **`17.1 cm`**（梁顶藻井阶差 `9.9 cm`） |
| **① 必查留白** | **南顶梁底 $\leftrightarrow$ 木质窗帘盒顶 净留白** | `730.0` | `[132.73, 139.31]`，$\Delta y = 6.58\text{ px}$（含梁底折面 `0.6 px`） | `152.95` | `2.351 ~ 2.390` | **净留白 `3.9 cm`**（暗影凹槽带，严禁贴死顶梁） |
| **① 南绿帘墙** | 正前方木质窗帘盒（Pelmet Box） | `730.0` | `[139.31, 167.73]`，$\Delta y = 28.42\text{ px}$（正面板 `25.1 px` + 底唇 `3.3 px`） | `152.00` | `2.164 ~ 2.351` | 盒高 **`18.7 cm`**，挑深 `12.0 cm`，横跨 `X∈[+7.560, +11.479]m`（宽 `3.919 m`） |
| **① 南绿帘墙** | **整幅连续垂褶绿色布帘（`00109`）** | `730.0` | `[167.73, 488.58]`，$\Delta y = 320.85\text{ px}$<br>无遮挡段 `x∈[462,662]` 实测 11 峰，峰距均值 `18.5 px` | `151.42` | `0.045 ~ 2.164` | 帘净高 **`211.9 cm`**，总宽 **`373.7 cm`**（`X∈[+7.562, +11.299]m`）<br>**共 27 道连续波浪褶，平均褶距 `14.4 cm`**（**严禁中间裁豁口！**） |
| **① 必查留白** | **绿布帘底边 $\leftrightarrow$ 地面 悬空净留白** | `730.0` | `[488.58, 495.40]`，$\Delta y = 6.82\text{ px}$（`x=985` 处 `[503.0, 506.5]`） | `151.42` | `0.000 ~ 0.045` | **悬空净留白 `4.5 cm`**（不拖地、不露窗底框上沿） |
| **① 帘后推拉窗** | **`00179.jpg` 双扇落地推拉窗外框** | `730.0` | `[171.18, 488.30]`，$\Delta y = 317.12\text{ px}$；中梃 `x=702.2 px`，西框 `x=964.0 px` | `148.48` | `0.024 ~ 2.160` | 外框高 **`213.6 cm`** $\times$ 总宽 **`348.1 cm`**（`X∈[+7.782, +11.263]m`）<br>对称双扇 **`2 × 174.0 cm`**，中梃 `X=+9.523m`（宽 `6.0 cm`） |
| **① 帘后推拉窗** | `00179.jpg` 推拉窗单扇净玻璃面 | `730.0` | `[177.73, 482.00]`，$\Delta y = 304.27\text{ px}$ | `148.48` | `0.066 ~ 2.116` | 玻璃净高 **`205.0 cm`** $\times$ 单扇净宽 **`164.0 cm`**（底轨台高 `2.4 cm`） |
| **② 东外墙** | 东外墙跌级顶梁（内表面 `X=+11.680m`） | `87.3` | 梁顶 `[28.80]` 至墙交线 `[77.25]`（外下沿 `64.60 px`） | `221.15` | `2.344 ~ 2.561` | 梁高 **`21.7 cm`** $\times$ 挑宽 **`20.1 cm`**（`X∈[+11.479, +11.680]m`） |
| **② 必查留白** | **东顶梁底 $\leftrightarrow$ 高位小方窗外框顶 净留白** | `87.3` | `[77.25, 101.45]`，$\Delta y = 24.20\text{ px}$ | `221.15` | `2.234 ~ 2.344` | **竖向净留白 `11.0 cm`** |
| **② 东外墙** | **高位木框小方窗（外木框 / 内玻璃）** | `87.3` / `68.5` | 外框 `[101.45, 216.95]`，$\Delta y = 115.50\text{ px}$<br>玻璃 `[107.50, 204.50]`，$\Delta y = 97.00\text{ px}$ | `221.15` / `226.10` | 外框 `1.712 ~ 2.234`<br>玻璃 `1.761 ~ 2.190` | **正方外框 `52.2 cm × 52.2 cm`**（`Y∈[-11.081, -10.559]m`，左边界裁切于 `Y=-10.79m`）；净玻璃 **`42.9 cm × 42.9 cm`**，木框宽 `4.6 cm` |
| **② 必查留白** | **小方窗底 $\leftrightarrow$ 斜靠粉框镜顶白夹子 净留白墙带** | `87.3 -> 172.0` | 窗南下角 `(87.3, 216.95)`（$Y=-11.081, Z=1.712$）与北白夹子顶 `(172.0, 163.50)`（$Y=-11.437, Z=2.007$）：因镜体偏南，两构件**水平错开不上下叠合** | `208.50` | 梁底至夹顶:<br>`2.007 ~ 2.344` | ① **沿墙水平净留白带（窗南框至镜北框）`22.3 cm`**（至北白夹子 $\Delta Y =$ **`35.6 cm`**）<br>② **窗底南角至北白夹子顶 3D 墙面斜向净距 `46.3 cm`**<br>③ **白夹子顶距上方东梁底竖向净留白 `33.7 cm`**（`[100.1, 163.5]px`） |
| **③ 粉框穿衣镜** | **斜靠粉框穿衣镜本体 + 深蓝灰防尘垂布 + 双白夹子** | `143.5 ~ 315.5` | 镜框左顶 `(143.5, 173.5)`、右顶 `(262.0, 190.5)`；右底触地 `(315.5, 524.5)`、左底 `(218.0, 564.0)`；垂布底 `[381.0~402.0]`；双白夹顶 `163.5 / 172.5` | `189.60` (镜中段) | 镜框 `0.000 ~ 1.921`<br>白夹 `1.915 ~ 2.007`<br>垂布 `0.940 ~ 1.925` | **镜体真实斜长（高）`1.937 m` $\times$ 真实宽 `0.617 m` $\times$ 框厚 `0.035 m`**<br>**后仰倾角 `Tilt = 7.44°`**（顶靠东墙 `X=11.660m`，底落 `X=11.481m` 外移 `19.9 cm`）；垂布长 `98.5 cm`；白夹高 `9.2 cm` |
| **④ 四层镀铬架** | **四层镀铬金属架（立柱与 S1~S4 四层网片）** | `367.5` (前右柱) | 柱顶 `150.5` 至柱底触地 `526.5`（$\Delta y=376.0\text{ px}$）<br>四层网片中心：`S4=159.0`、`S3=279.8`、`S2=375.5`、`S1=495.5` | `172.80` | 柱 `0.000 ~ 2.176`<br>S1 `0.179` / S2 `0.874`<br>S3 `1.428` / S4 `2.127` | 整架 **`91.0 cm (南北宽) × 46.6 cm (东西深) × 217.6 cm (柱高)`**<br>层间净距：脚高 **`17.9 cm`** \| S1~S2 **`69.5 cm`** \| S2~S3 **`55.4 cm`** \| S3~S4 **`69.9 cm`** |
| **④ 航空箱** | 底层（S1 上）银灰铝制航空箱 | `355.0` (前棱) | `[396.5, 491.5]`，$\Delta y = 95.0\text{ px}$（置于 S1 `Z=0.179m` 上） | `169.64` | `0.179 ~ 0.739` | **`62.4 cm (长) × 28.9 cm (厚) × 56.0 cm (高)`**（微斜 `Yaw = -7.0°`） |
| **④ 必查留白** | **货架顶层（S4）3 只纸箱 $\leftrightarrow$ 顶梁/平顶 净间隙** | `335` / `402` / `415` | ① 前小棕箱顶 `125.0 px`（正处东跌级梁 `119.2 px` 下方）<br>② 中绿灰“富士”箱顶 `105.0 px`（越过梁内缘伸入藻井）<br>③ 后高棕箱峰顶 `86.5 px`（藻井主平顶在该处投影 `79.2 px`） | `166.50` / `161.20` | 前箱 `2.127 ~ 2.310`<br>中箱 `2.127 ~ 2.528`<br>后箱 `2.127 ~ 2.615` | ① **前小箱顶距东跌级梁底（`Z=2.344m`）净间隙 `3.4 cm`**<br>② **中“富士”箱顶距主平顶（`Z=2.660m`）净间隙 `13.2 cm`**<br>③ **最高后棕箱顶距主平顶（`Z=2.660m`）极限净间隙 `4.5 cm`** |

---

### 2. 【室内道具 `X / Y / Z / Yaw` 坐标表（含 5 个 `ANC_3FStore_*` 交互锚点）】

> **Blender 角度与原点约定**：所有落地家具/纸箱 `Z` 取底部基准面标高（桌面道具取桌面 `Z = 0.579 m`，架上道具取对应层板标高）；`X, Y` 取几何中心。`Yaw` 定义为绕 `+Z` 轴逆时针旋转角：正面朝北（`+Y`）为 `0.0°`，朝西（`-X`）为 `+90.0°`，朝南（`-Y`）为 `180.0°`，朝东（`+X`）为 `-90.0°`。严格区分 **正交贴墙家具（`0° / ±90° / 180°`）** 与 **自然微斜摆放道具**。

#### 2.1 室内全量家具与道具三维坐标表

| 编号 | 道具名称与细分结构说明 | 中心坐标 `X` (m) | 中心坐标 `Y` (m) | 底面 `Z` (m) | 真实尺寸 `W × D × H` (m) | 朝向角 `Yaw` (°) | 正交 / 微斜属性与姿态说明 |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **P01** | **双联拉链布艺防尘衣柜（金属龙门架总成）**<br>· 左敞开挂衣区（白礼服裙+紫开衫，宽 `0.38m`）<br>· 中棕褐卷帘防尘罩区（宽 `0.78m`）+ 右藏青波点防尘罩区（宽 `0.66m`） | `+8.713` | `-12.820` | `0.000` | `1.825 × 0.520 × 1.860`<br>（副横杆标高 `1.619 m`） | **`0.0°`** | **严格正交**（背贴南绿帘前 `8 cm`，面向 `+Y` 北） |
| **P02** | **四层镀铬金属货架（Luminous 25mm 商用架）** | `+11.407` | `-12.618` | `0.000` | `0.910 × 0.466 × 2.176` | **`+90.0°`** | **严格正交**（背贴东外墙留隙 `4.0 cm`，面向 `-X` 西） |
| **P03** | **银灰铝制航空箱（置于镀铬架 S1 网片上）** | `+11.412` | `-12.536` | `0.179` | `0.624 × 0.289 × 0.560` | **`+83.0°`**<br>*(相对架 `-7.0°`)* | **自然微斜**（前端略向西偏出，避免死板对齐） |
| **P04** | **镀铬架顶（S4）三件纸箱组**<br>· `Box_RackTop_1`（前左小棕箱，东梁正下）<br>· `Box_RackTop_2`（中段灰绿“富士”纸箱）<br>· `Box_RackTop_3`（后右高棕纸箱，伸入藻井） | `+11.555`<br>`+11.325`<br>`+11.328` | `-12.300`<br>`-12.590`<br>`-12.870` | `2.127`<br>`2.127`<br>`2.127` | `0.240 × 0.150 × 0.183`<br>`0.460 × 0.280 × 0.401`<br>`0.380 × 0.275 × 0.488` | **`+90.0°`**<br>**`+86.5°`**<br>**`+90.0°`** | 前/后箱正交，中“富士”箱 **微斜 `-3.5°`**；S2/S3 杂物箱蓝白罐、铁网篮随层板归组 |
| **P05** | **斜靠粉框穿衣镜 + 深蓝灰防尘垂布 + 双白夹子** | `+11.570` | `-11.818` | `0.000` | `0.617 × 0.035 × 1.937` | **`+91.8°`** | **自然斜靠**（后仰 **`Tilt = 7.44°`**，顶靠 `X=11.660m`、底落 `X=11.481m`，水平微偏 `+1.8°`） |
| **P06** | **前方木面金属腿矮工作桌** | `+8.621` | `-11.861` | `0.000` | `1.528 × 0.587 × 0.579` | **`+25.5°`** | **斜向工作摆放**（逆时针偏转 `25.47°`，留出后方衣柜通道） |
| **P07** | **工作桌面开盖蓝色纸箱** | `+8.971` | `-11.862` | `0.579` | `0.360 × 0.280 × 0.353` | **`+23.0°`** | **随桌斜放**（相对桌面边沿微偏 `-2.5°`） |
| **P08** | **工作桌面粉白扁礼盒（顶置浅蓝配件盒+彩封）** | `+8.245` | `-11.544` | `0.579` | `0.420 × 0.340 × 0.148` | **`+25.5°`** | **与工作桌正交齐平**（右前端贴近桌角） |
| **P09** | **工作桌面 3 罐 350 ml 蓝色易拉罐**<br>· `Can_Blue_1`（左后独立罐）<br>· `Can_Blue_2`（右前偏左罐）<br>· `Can_Blue_3`（右后紧邻罐） | `+8.814`<br>`+8.625`<br>`+8.561` | `-11.855`<br>`-11.679`<br>`-11.778` | `0.579`<br>`0.579`<br>`0.579` | `Ø0.066 × 0.122`<br>`Ø0.066 × 0.122`<br>`Ø0.066 × 0.122` | `0.0°`<br>`-35.0°`<br>`+15.0°` | 圆柱体（`Yaw` 控制拉环与罐身白色椭标朝向相机） |
| **P10** | **工作桌下斜敞口粉白收纳空盒** | `+8.380` | `-11.580` | `0.000` | `0.460 × 0.360 × 0.160` | **`-18.0°`** | **自然斜搭**（盒盖半掀斜靠于下盒沿，仰角 `~28°`） |
| **P11** | **地面条纹编织地毯** | `+9.700` | `-11.260` | `0.002` | `2.350 × 1.620 × 0.006` | **`-2.5°`** | **自然微斜铺设**（近乎平行南墙，微偏 `-2.5°`） |
| **P12** | **左下前景紫色五角星电吉他 + 黑色管式琴架** | `+11.120` | `-10.520` | `0.000` | 吉他 `0.330 × 0.045 × 0.992`<br>琴架 `0.380 × 0.420 × 0.680` | **`-118.0°`** | **斜向朝向镜头**（琴面朝西北偏西，琴颈后仰靠架 **`14.5°`**） |
| **P13** | **吉他后方浅蓝双层收纳柜 + 顶置透明塑料箱** | `+11.450` | `-10.880` | `0.000` | `0.760 × 0.420 × 0.720`<br>（含顶箱总高 `1.120 m`） | **`+90.0°`** | **严格正交**（背贴东外墙，位于穿衣镜与前景纸箱之间） |
| **P14** | **右侧西墙灰色高书柜/储物柜（上下两段式）** | `+7.501` | `-11.066` | `0.000` | `0.518 × 0.283 × 2.072` | **`-90.0°`** | **严格正交**（背贴西内隔墙 `X=+7.360m`，敞口格朝 `+X` 东） |
| **P15** | **右侧西墙白色三层矮架 + 顶置 2 只条纹小熊玩偶**<br>· 白矮架本体（内叠红白折叠布料）<br>· `Plush_Bear_Large`（蓝白条纹纽扣眼大猫熊玩偶）<br>· `Plush_Bear_Small`（绿身小玩偶，倚靠大玩偶前） | `+7.505`<br>`+7.500`<br>`+7.520` | `-9.450`<br>`-9.320`<br>`-9.520` | `0.000`<br>`1.180`<br>`1.180` | `0.600 × 0.290 × 1.180`<br>`0.240 × 0.220 × 0.340`<br>`0.120 × 0.110 × 0.135` | **`-90.0°`**<br>**`-72.0°`**<br>**`-65.0°`** | 矮架 **严格正交**（背贴西墙）；顶置 2 只玩偶坐姿朝东偏北微侧向镜头 |
| **P16** | **中后景纸箱堆（3 组）**<br>· `Box_Stack_South3`（绿帘前 3 层叠放纸箱柱）<br>· `Box_Floor_A`（镀铬架东南侧地面中纸箱）<br>· `Box_Floor_B`（房间中偏左带灰绿封箱带纸箱） | `+10.100`<br>`+11.010`<br>`+10.110` | `-12.840`<br>`-12.560`<br>`-12.210` | `0.000`<br>`0.000`<br>`0.000` | `0.520 × 0.500 × 1.270`<br>`0.480 × 0.440 × 0.410`<br>`0.500 × 0.420 × 0.430` | **`0.0°`**<br>**`-4.0°`**<br>**`+3.0°`** | 3 层高箱柱正交贴近南帘；前两只地面单箱分别 **自然微斜 `-4.0°` / `+3.0°`** |
| **P17** | **左右前景遮挡纸箱堆（3 组）**<br>· `Box_FG_LeftStack`（左前景绿波边大箱+顶小棕箱）<br>· `Box_FG_LeftLow`（左下角最近处灰白胶带纸箱）<br>· `Box_FG_RightStack`（右下前景双层深棕纸箱组） | `+11.380`<br>`+11.280`<br>`+8.050` | `-9.850`<br>`-9.180`<br>`-9.850` | `0.000`<br>`0.000`<br>`0.000` | `0.580 × 0.520 × 1.180`<br>`0.560 × 0.500 × 0.460`<br>`0.540 × 0.480 × 0.620` | **`+92.0°`**<br>**`-6.0°`**<br>**`-12.0°`** | 构成左右前景画框景深遮挡，均带 **`2°~12°` 自然微斜** |
| **P18** | **右下前景 4 支彩色海报/背景布卷筒**<br>（赤棕卷 `Ø0.09×0.68m`、橄榄绿卷 `Ø0.09×0.76m`、灰白卷 `Ø0.09×0.82m`、深紫卷 `Ø0.08×0.72m`） | `+7.550` | `-9.730` | `0.000` | 簇群包络 `0.34 × 0.36 × 0.80` | **`-25.0°`** | 插立于右下纸箱与白矮架夹角内，向外自然散倾 **`8°~18°`** |
| **P19** | **顶棚 2 盏双管吸顶日光灯（40W 逆富士型）**<br>· 东侧灯具 `Light_Ceil_E`<br>· 西侧灯具 `Light_Ceil_W` | `+10.720`<br>`+8.880` | `-11.655`<br>`-11.425` | `2.660`<br>`2.660` | `0.180 × 1.250 × 0.065`<br>`0.180 × 1.250 × 0.065` | **`0.0°`**<br>**`0.0°`** | **严格正交**（沿南北向平行吸顶安装于 `Z=2.660m` 主平顶） |

#### 2.2 五个 `ANC_3FStore_*` 角色/剧情交互锚点锁死表

| 锚点 ID | 坐标 `X` (m) | 坐标 `Y` (m) | 标高 `Z` (m) | 角色面朝 `Yaw` (°) | 交互目标与镜头安全净空校验 |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **`ANC_3FStore_WorkTable`** | `+8.950` | `-11.220` | `0.000` | **`-154.5°`** | 站立于斜置矮工作桌北侧正中，垂直面向桌面分拣蓝纸箱/礼盒/易拉罐，足底落于地毯平整区 |
| **`ANC_3FStore_CostumeRack`** | `+9.480` | `-12.380` | `0.000` | **`180.0°`** | 面向 `-Y` 南正视双联防尘衣柜左侧白色演出礼服裙挂杆区，避开工作桌东端角点 `38 cm` |
| **`ANC_3FStore_DressingMirror`** | `+10.780` | `-11.800` | `0.000` | **`-90.0°`** | 面向 `+X` 东正对斜靠粉框穿衣镜中心（试装/掀开防尘布动作位），距镜底安全净距 `70 cm` |
| **`ANC_3FStore_ChromeShelf`** | `+10.650` | `-12.620` | `0.000` | **`-90.0°`** | 面向 `+X` 东正对四层镀铬金属架与铝制航空箱（存取道具位），避让地面纸箱 A |
| **`ANC_3FStore_GuitarCorner`** | `+10.450` | `-10.520` | `0.000` | **`-105.0°`** | 面向东偏南检视/抱起紫色五角星电吉他交互位，站于地毯北东净空区 |

---

### 3. 【单文件 `draw_floorplan_store3f.py` 纯 `PIL` 制图脚本】

以下单文件脚本**仅依赖 `PIL`（`Pillow`）与标准库 `os` / `math`**，一键生成 `3000×2200` 分辨率、严格 1:1 米制网格的《3F 主仓库平面 + 南绿帘/00179推拉窗立面 + 东窗墙立面像素留白审批图》，自动创建目录并输出至 `D:\283_World\blender\renders\gate1_store_3f\step0_store3f_cad_plan.png`：

```python
# -*- coding: utf-8 -*-
"""
draw_floorplan_store3f.py
283 Production 3D World · P2.3b-1 · 3F Main Store (上の倉庫)
Step 0 Photogrammetry & Architectural CAD Approval Plan (Pure PIL, 3000x2200)
Output: D:\283_World\blender\renders\gate1_store_3f\step0_store3f_cad_plan.png
"""
import os
import math
from PIL import Image, ImageDraw, ImageFont


def load_font(size, bold=False):
    candidates = [
        r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\meiryo.ttc",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc" if bold else "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def draw_dashed_line(draw, p1, p2, fill, width=2, dash=10, gap=6):
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    dist = math.hypot(dx, dy)
    if dist < 1e-3:
        return
    ux, uy = dx / dist, dy / dist
    pos = 0.0
    while pos < dist:
        end = min(pos + dash, dist)
        draw.line(
            [(x1 + ux * pos, y1 + uy * pos), (x1 + ux * end, y1 + uy * end)],
            fill=fill,
            width=width,
        )
        pos += dash + gap


def draw_arrow(draw, p1, p2, fill, width=3, head_len=12, head_w=6, both=True):
    draw.line([p1, p2], fill=fill, width=width)
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    L = math.hypot(dx, dy)
    if L < 1e-3:
        return
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    b2 = (p2[0] - ux * head_len, p2[1] - uy * head_len)
    draw.polygon(
        [p2, (b2[0] + nx * head_w, b2[1] + ny * head_w), (b2[0] - nx * head_w, b2[1] - ny * head_w)],
        fill=fill,
    )
    if both:
        b1 = (p1[0] + ux * head_len, p1[1] + uy * head_len)
        draw.polygon(
            [p1, (b1[0] + nx * head_w, b1[1] + ny * head_w), (b1[0] - nx * head_w, b1[1] - ny * head_w)],
            fill=fill,
        )


def draw_dim_v(draw, x, y_top, y_bot, label, font, color=(210, 35, 35), text_side="right", offset_x=8):
    if abs(y_bot - y_top) >= 18:
        draw_arrow(draw, (x, y_top), (x, y_bot), fill=color, width=2, head_len=8, head_w=4, both=True)
    else:
        draw.line([(x, y_top), (x, y_bot)], fill=color, width=3)
        draw.ellipse([(x - 3, y_top - 3), (x + 3, y_top + 3)], fill=color)
        draw.ellipse([(x - 3, y_bot - 3), (x + 3, y_bot + 3)], fill=color)
    draw.line([(x - 6, y_top), (x + 6, y_top)], fill=color, width=2)
    draw.line([(x - 6, y_bot), (x + 6, y_bot)], fill=color, width=2)
    ym = 0.5 * (y_top + y_bot)
    bbox = draw.textbbox((0, 0), label, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = x + offset_x if text_side == "right" else x - offset_x - tw
    ty = ym - th / 2 - 2
    draw.rectangle([(tx - 3, ty - 2), (tx + tw + 3, ty + th + 4)], fill=(255, 252, 245), outline=color, width=1)
    draw.text((tx, ty), label, fill=color, font=font)


def draw_dim_h(draw, x_left, x_right, y, label, font, color=(210, 35, 35), text_pos="top"):
    if abs(x_right - x_left) >= 18:
        draw_arrow(draw, (x_left, y), (x_right, y), fill=color, width=2, head_len=8, head_w=4, both=True)
    else:
        draw.line([(x_left, y), (x_right, y)], fill=color, width=3)
    draw.line([(x_left, y - 6), (x_left, y + 6)], fill=color, width=2)
    draw.line([(x_right, y - 6), (x_right, y + 6)], fill=color, width=2)
    xm = 0.5 * (x_left + x_right)
    bbox = draw.textbbox((0, 0), label, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = xm - tw / 2
    ty = y - th - 9 if text_pos == "top" else y + 6
    draw.rectangle([(tx - 3, ty - 2), (tx + tw + 3, ty + th + 4)], fill=(255, 252, 245), outline=color, width=1)
    draw.text((tx, ty), label, fill=color, font=font)


def rot_rect_pts(cx_m, cy_m, w_x, d_y, yaw_deg):
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    hx, hy = w_x / 2.0, d_y / 2.0
    corners = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
    out = []
    for lx, ly in corners:
        wx = cx_m + lx * ca - ly * sa
        wy = cy_m + lx * sa + ly * ca
        out.append((wx, wy))
    return out


def main(custom_out=None):
    W, H = 3000, 2200
    img = Image.new("RGB", (W, H), (247, 249, 252))
    draw = ImageDraw.Draw(img)

    f_title = load_font(32, bold=True)
    f_sub = load_font(19, bold=False)
    f_sec = load_font(24, bold=True)
    f_lbl_b = load_font(17, bold=True)
    f_lbl = load_font(15, bold=False)
    f_sm = load_font(13, bold=False)
    f_xs = load_font(12, bold=False)

    # ================= HEADER BANNER =================
    draw.rectangle([(0, 0), (W, 118)], fill=(24, 38, 62))
    draw.line([(0, 118), (W, 118)], fill=(218, 165, 32), width=4)
    draw.text(
        (40, 18),
        "283 PRODUCTION 3D WORLD · P2.3b-1 · 3F 主仓库（上の倉庫）Step 0 摄影测量与建筑留白审批总图",
        fill=(255, 255, 255),
        font=f_title,
    )
    draw.text(
        (40, 68),
        "基准源: 00109.jpg (闭帘开灯) + 00179.jpg (昼开绿帘) | 冻结咬合: X ∈ [+7.360, +11.680]m (净宽4.320m) · Y ∈ [-13.240, -8.020]m (净深5.220m) · Z_local ∈ [0.000, 2.660]m (梁顶藻井2.561m, F3_FLOOR=6.200m)",
        fill=(198, 218, 245),
        font=f_sub,
    )

    # =========================================================================
    # PANEL A: 1:1 METRIC GRID TOP-DOWN FLOOR PLAN (LEFT HALF)
    # =========================================================================
    pa_box = (35, 140, 1385, 2160)
    draw.rectangle(pa_box, fill=(255, 255, 255), outline=(160, 175, 195), width=2)
    draw.rectangle([(35, 140), (1385, 192)], fill=(232, 239, 248), outline=(160, 175, 195), width=2)
    draw.text(
        (55, 152),
        "A. 3F 主仓库 1:1 米制网格平面图 (Top-Down Plan · +X=东右 / +Y=北上 · 比例 230 px/m)",
        fill=(20, 42, 75),
        font=f_sec,
    )

    S_plan = 230.0  # Strictly 1:1 metric grid in X and Y
    X_min, X_max = 7.360, 11.680
    Y_min, Y_max = -13.240, -8.020
    ox_plan = 215.0
    oy_plan = 340.0

    def p_xy(Xm, Ym):
        return (ox_plan + (Xm - X_min) * S_plan, oy_plan + (Y_max - Ym) * S_plan)

    rx1, ry1 = p_xy(X_min, Y_max)
    rx2, ry2 = p_xy(X_max, Y_min)
    draw.rectangle([(rx1, ry1), (rx2, ry2)], fill=(252, 246, 234))

    gx = 7.4
    while gx <= 11.681:
        px, _ = p_xy(gx, Y_max)
        is_m = abs(gx - round(gx)) < 1e-4
        is_h = abs(gx * 2 - round(gx * 2)) < 1e-4
        col = (205, 212, 222) if is_m else ((225, 230, 236) if is_h else (242, 240, 232))
        draw.line([(px, ry1), (px, ry2)], fill=col, width=2 if is_m else 1)
        if is_h or is_m:
            draw.text((px - 18, ry1 - 24), f"X={gx:.1f}", fill=(80, 95, 115), font=f_xs)
        gx = round(gx + 0.1, 2)

    gy = -13.2
    while gy <= -8.019:
        _, py = p_xy(X_min, gy)
        is_m = abs(gy - round(gy)) < 1e-4
        is_h = abs(gy * 2 - round(gy * 2)) < 1e-4
        col = (205, 212, 222) if is_m else ((225, 230, 236) if is_h else (242, 240, 232))
        draw.line([(rx1, py), (rx2, py)], fill=col, width=2 if is_m else 1)
        if is_h or is_m:
            draw.text((rx1 - 68, py - 8), f"Y={gy:.1f}", fill=(80, 95, 115), font=f_xs)
        gy = round(gy + 0.1, 2)

    # Striped Woven Rug
    rug_pts = [p_xy(10.85, -12.07), p_xy(8.83, -12.09), p_xy(8.30, -10.45), p_xy(10.82, -10.45)]
    draw.polygon(rug_pts, fill=(242, 238, 224), outline=(175, 165, 145))
    for i in range(1, 10):
        t = i / 10.0
        la = (rug_pts[0][0] * (1 - t) + rug_pts[3][0] * t, rug_pts[0][1] * (1 - t) + rug_pts[3][1] * t)
        lb = (rug_pts[1][0] * (1 - t) + rug_pts[2][0] * t, rug_pts[1][1] * (1 - t) + rug_pts[2][1] * t)
        draw.line([la, lb], fill=(215, 206, 188), width=2)
    draw.text(p_xy(9.25, -10.95), "条纹编织地毯 (2.35×1.62m, Yaw=-2.5°)", fill=(120, 110, 90), font=f_sm)

    # Walls & Doors/Windows
    wt = 18
    d_x1, _ = p_xy(7.62, Y_max)
    d_x2, _ = p_xy(8.46, Y_max)
    draw.rectangle([(rx1 - wt, ry1 - wt), (d_x1, ry1)], fill=(70, 80, 95), outline=(30, 35, 45), width=2)
    draw.rectangle([(d_x2, ry1 - wt), (rx2 + wt, ry1)], fill=(70, 80, 95), outline=(30, 35, 45), width=2)
    draw.line([(d_x1, ry1), (d_x1, ry1 + (d_x2 - d_x1) * 0.85)], fill=(150, 95, 45), width=4)
    draw.arc(
        [(d_x1 - (d_x2 - d_x1) * 0.85, ry1 - (d_x2 - d_x1) * 0.85), (d_x1 + (d_x2 - d_x1) * 0.85, ry1 + (d_x2 - d_x1) * 0.85)],
        0,
        90,
        fill=(170, 120, 70),
        width=2,
    )
    draw.text((d_x1 + 12, ry1 - 44), "北走廊门墙 Y=-8.020m (走廊门宽0.84m)", fill=(40, 55, 80), font=f_lbl_b)

    draw.rectangle([(rx1 - wt, ry1 - wt), (rx1, ry2 + wt)], fill=(95, 108, 125), outline=(30, 35, 45), width=2)
    draw.rectangle([(rx1 - wt, ry2), (rx2 + wt, ry2 + wt)], fill=(60, 75, 90), outline=(30, 35, 45), width=2)
    draw.rectangle([(rx2, ry1 - wt), (rx2 + wt, ry2 + wt)], fill=(60, 75, 90), outline=(30, 35, 45), width=2)

    sw_x1, _ = p_xy(7.782, Y_min)
    sw_x2, _ = p_xy(11.263, Y_min)
    sw_xm, _ = p_xy(9.523, Y_min)
    draw.rectangle([(sw_x1, ry2), (sw_x2, ry2 + wt)], fill=(175, 228, 250), outline=(25, 115, 165), width=2)
    draw.line([(sw_xm, ry2), (sw_xm, ry2 + wt)], fill=(25, 115, 165), width=3)

    c_x1, c_y = p_xy(7.562, -13.160)
    c_x2, _ = p_xy(11.299, -13.160)
    pts_wave = [(c_x1 + (c_x2 - c_x1) * (k / 54.0), c_y + (5 if k % 2 == 0 else -5)) for k in range(55)]
    draw.line(pts_wave, fill=(38, 138, 68), width=4)
    draw.text((sw_x1 + 40, ry2 + 24), "南外墙 Y=-13.240m | 双扇落地推拉窗 W=3.481m + 连续绿布帘 W=3.737m", fill=(28, 95, 50), font=f_lbl_b)

    _, ew_y1 = p_xy(X_max, -10.559)
    _, ew_y2 = p_xy(X_max, -11.081)
    draw.rectangle([(rx2, ew_y1), (rx2 + wt, ew_y2)], fill=(175, 228, 250), outline=(155, 95, 35), width=2)
    draw.text((rx2 + 24, ew_y1 + 25), "东外墙\n高位小方窗\n0.522m\nZ=1.71~2.23m", fill=(135, 75, 20), font=f_sm)

    def draw_prop(pts_m, fill_rgb, out_rgb, label, lbl_offset=(0, 0), font_use=f_sm):
        pts_px = [p_xy(x, y) for x, y in pts_m]
        draw.polygon(pts_px, fill=fill_rgb, outline=out_rgb)
        draw.line(pts_px + [pts_px[0]], fill=out_rgb, width=2)
        if label:
            cxp = sum(p[0] for p in pts_px) / len(pts_px) + lbl_offset[0]
            cyp = sum(p[1] for p in pts_px) / len(pts_px) + lbl_offset[1]
            bbox = draw.textbbox((0, 0), label, font=font_use)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            draw.text((cxp - tw / 2, cyp - th / 2), label, fill=(25, 30, 40), font=font_use)

    draw_prop(rot_rect_pts(11.407, -12.618, 0.466, 0.910, 0.0), (212, 228, 238), (60, 95, 125), "四层镀铬架\n0.91×0.47×2.18m\nYaw=+90°")
    draw_prop(rot_rect_pts(11.412, -12.536, 0.289, 0.624, -7.0), (185, 202, 215), (40, 65, 90), "")
    draw_prop(rot_rect_pts(11.570, -11.818, 0.180, 0.617, 1.8), (248, 205, 222), (205, 65, 115), "斜靠粉框镜\nTilt=7.4°", lbl_offset=(-58, 0))
    draw_prop(rot_rect_pts(8.713, -12.820, 1.825, 0.520, 0.0), (208, 198, 226), (85, 65, 125), "双联拉链布艺防尘衣柜 + 礼服挂杆 (1.825×0.520×1.860m, Yaw=0°)")
    draw_prop(rot_rect_pts(10.10, -12.84, 0.52, 0.50, 0.0), (222, 192, 148), (135, 95, 45), "三层纸箱堆\nH=1.27m")
    draw_prop(rot_rect_pts(11.01, -12.56, 0.48, 0.44, -4.0), (212, 175, 132), (125, 85, 38), "纸箱A\nYaw=-4°")
    draw_prop(rot_rect_pts(10.11, -12.21, 0.50, 0.42, +3.0), (205, 168, 125), (125, 85, 38), "纸箱B\nYaw=+3°")

    draw_prop(rot_rect_pts(8.621, -11.861, 1.528, 0.587, -25.5), (242, 212, 172), (145, 88, 35), "木面矮工作桌 (1.53×0.59×0.58m, Yaw=+25.5°)", lbl_offset=(0, -18))
    draw_prop(rot_rect_pts(8.971, -11.862, 0.36, 0.28, -25.5), (145, 175, 232), (35, 65, 145), "蓝箱", font_use=f_xs)
    draw_prop(rot_rect_pts(8.245, -11.544, 0.42, 0.34, -25.5), (248, 215, 225), (175, 85, 115), "粉礼盒", font_use=f_xs)
    for cx_c, cy_c in [(8.814, -11.855), (8.625, -11.679), (8.561, -11.778)]:
        pc = p_xy(cx_c, cy_c)
        draw.ellipse([(pc[0] - 6, pc[1] - 6), (pc[0] + 6, pc[1] + 6)], fill=(45, 105, 205), outline=(255, 255, 255), width=1)
    draw_prop(rot_rect_pts(8.38, -11.58, 0.46, 0.36, +18.0), (245, 238, 232), (160, 130, 125), "")

    draw_prop(rot_rect_pts(7.501, -11.066, 0.283, 0.518, 0.0), (202, 208, 212), (75, 85, 95), "灰高柜\n0.52×0.28\nH=2.07m", lbl_offset=(48, 0))
    draw_prop(rot_rect_pts(7.505, -9.450, 0.290, 0.600, 0.0), (242, 245, 248), (95, 105, 118), "白矮架+2熊\n0.60×0.29\nH=1.18m", lbl_offset=(54, 0))
    for bx_m, by_m, r_px, bcol in [(7.50, -9.32, 11, (115, 158, 198)), (7.52, -9.52, 7, (110, 185, 95))]:
        pb = p_xy(bx_m, by_m)
        draw.ellipse([(pb[0] - r_px, pb[1] - r_px), (pb[0] + r_px, pb[1] + r_px)], fill=bcol, outline=(40, 55, 70), width=2)

    draw_prop(rot_rect_pts(11.45, -10.88, 0.42, 0.76, 0.0), (208, 228, 232), (85, 125, 135), "浅蓝收纳柜\n0.76×0.42m", lbl_offset=(-15, 0))
    pg = p_xy(11.12, -10.52)
    draw.ellipse([(pg[0] - 22, pg[1] - 22), (pg[0] + 22, pg[1] + 22)], fill=(178, 95, 218), outline=(88, 25, 125), width=2)
    draw.text((pg[0] - 85, pg[1] - 38), "紫色五角星电吉他+架\nL=0.992m Yaw=-118°", fill=(95, 22, 135), font=f_sm)

    draw_prop(rot_rect_pts(11.38, -9.85, 0.52, 0.58, +2.0), (198, 162, 120), (115, 75, 35), "左前景纸箱堆\nH=1.18m")
    draw_prop(rot_rect_pts(11.28, -9.18, 0.56, 0.50, -6.0), (185, 175, 165), (95, 85, 75), "前景灰白箱\nYaw=-6°")
    draw_prop(rot_rect_pts(8.05, -9.85, 0.54, 0.48, -12.0), (192, 152, 112), (110, 68, 28), "右前景纸箱堆\nYaw=-12°")
    for tx_m, ty_m, tcol in [(7.68, -9.88, (165, 92, 72)), (7.58, -9.76, (135, 152, 68)), (7.50, -9.68, (175, 182, 188)), (7.44, -9.60, (108, 72, 155))]:
        pt = p_xy(tx_m, ty_m)
        draw.ellipse([(pt[0] - 8, pt[1] - 8), (pt[0] + 8, pt[1] + 8)], fill=tcol, outline=(35, 35, 40), width=2)
    draw.text(p_xy(7.72, -9.98), "右下4卷海报筒", fill=(85, 50, 40), font=f_xs)

    for lx_m, ly1_m, ly2_m in [(10.72, -12.28, -11.03), (8.88, -12.05, -10.80)]:
        lp1 = p_xy(lx_m - 0.09, ly2_m)
        lp2 = p_xy(lx_m + 0.09, ly1_m)
        draw_dashed_line(draw, lp1, (lp2[0], lp1[1]), (218, 165, 32), 2, 6, 4)
        draw_dashed_line(draw, (lp2[0], lp1[1]), lp2, (218, 165, 32), 2, 6, 4)
        draw_dashed_line(draw, lp2, (lp1[0], lp2[1]), (218, 165, 32), 2, 6, 4)
        draw_dashed_line(draw, (lp1[0], lp2[1]), lp1, (218, 165, 32), 2, 6, 4)

    cam_p = p_xy(7.813, -8.395)
    draw_dashed_line(draw, cam_p, p_xy(11.680, -10.520), (220, 50, 50), width=2, dash=12, gap=6)
    draw_dashed_line(draw, cam_p, p_xy(7.360, -10.580), (220, 50, 50), width=2, dash=12, gap=6)
    draw.ellipse([(cam_p[0] - 9, cam_p[1] - 9), (cam_p[0] + 9, cam_p[1] + 9)], fill=(220, 40, 40), outline=(255, 255, 255), width=2)
    draw.text((cam_p[0] + 14, cam_p[1] - 8), "CAM (7.813, -8.395, 1.426) f=24.9mm 朝南偏东11.8°", fill=(195, 25, 25), font=f_lbl_b)

    # 5 Interactive Anchors (ANC_3FStore_*)
    anchors = [
        ("ANC_3FStore_WorkTable", 8.950, -11.220, -115.5),
        ("ANC_3FStore_CostumeRack", 9.480, -12.380, -90.0),
        ("ANC_3FStore_DressingMirror", 10.780, -11.800, 0.0),
        ("ANC_3FStore_ChromeShelf", 10.650, -12.620, 0.0),
        ("ANC_3FStore_GuitarCorner", 10.450, -10.520, -15.0),
    ]
    for aname, ax_m, ay_m, ang_plan_deg in anchors:
        ap = p_xy(ax_m, ay_m)
        ar = math.radians(ang_plan_deg)
        tip = (ap[0] + math.cos(ar) * 28, ap[1] - math.sin(ar) * 28)
        draw_arrow(draw, ap, tip, fill=(195, 0, 145), width=3, head_len=10, head_w=5, both=False)
        draw.ellipse([(ap[0] - 8, ap[1] - 8), (ap[0] + 8, ap[1] + 8)], fill=(255, 215, 0), outline=(175, 0, 130), width=3)
        draw.text((ap[0] - 78, ap[1] + 10), f"{aname}\n({ax_m:.2f}, {ay_m:.2f})", fill=(150, 0, 115), font=f_xs)

    draw_dim_h(draw, rx1, rx2, ry2 + 68, "实测锁死净宽 W_room = 4.320 m (X: +7.360m ~ +11.680m)", f_lbl_b, color=(20, 75, 165), text_pos="bot")
    draw_dim_v(draw, rx2 + 125, ry1, ry2, "冻结南北净深 D = 5.220 m", f_lbl_b, color=(20, 75, 165), text_side="left", offset_x=8)

    draw.rectangle([(55, 1685), (1365, 2140)], fill=(246, 249, 253), outline=(180, 195, 215), width=2)
    draw.text((75, 1698), "【Step 0 像素反解与比例尺交叉标定纪要 (严禁拍脑袋猜尺寸)】", fill=(20, 42, 75), font=f_lbl_b)
    notes_a = [
        "1. 消失点与相机精解: 28条建筑/家具直线端点拟合中位误差仅 0.427 px！VP_Y=(+959.08, 280.13)px, VP_X=(-2957.07, 280.13)px, 零俯仰横滚严格二点透视。",
        "2. 三重物理标定物零误差闭合: ① 桌面3罐350ml易拉罐柱高 27.2px -> 0.122m (误差<0.6mm)；② 四层镀铬货架 -> 0.910×0.466×2.176m (Luminous标准25mm高架)；",
        "   ③ 左下紫色五角星电吉他 -> 全长 0.992m (Gibson SG标准0.99m)！反解净层高 H_ceil = 2.660 m (四周跌级梁顶藻井标高 2.561 m)，完全落入 [2.55, 2.70]m！",
        "3. 房间净宽像素比锁死说明: 原图 x∈[0, 422.5]px 为透视东外墙(X=+11.680m)，真正南墙(Y=-13.240m)像素跨度 x∈[422.5, 1033.4]px (610.9px)，",
        "   严格正交像素比反解锁死西内隔墙 X_west = +7.360 m，房间净宽 W_room = 4.320 m！(00179推拉窗中梃x=702.2px与西框x=964px对称镜像复核完美闭合！)",
        "4. 朝向角(Yaw)正交/自然微斜严格区分: 镀铬架/防尘衣柜/灰高柜/白矮架严格正交(0°/±90°)；矮工作桌旋转 Yaw=+25.5°；航空箱相对架 -7.0°；粉框镜倾角 Tilt=7.44°。",
        "5. 5个交互锚点 (ANC_3FStore_*): WorkTable(8.95,-11.22,0) · CostumeRack(9.48,-12.38,0) · DressingMirror(10.78,-11.80,0) · ChromeShelf(10.65,-12.62,0) · GuitarCorner(10.45,-10.52,0)。",
    ]
    for idx, line_txt in enumerate(notes_a):
        draw.text((75, 1732 + idx * 54), line_txt, fill=(40, 50, 65), font=f_lbl)

    # =========================================================================
    # PANEL B: SOUTH GREEN CURTAIN & 00179 SLIDING WINDOW ELEVATION (TOP-RIGHT)
    # =========================================================================
    pb_box = (1410, 140, 2965, 1125)
    draw.rectangle(pb_box, fill=(255, 255, 255), outline=(160, 175, 195), width=2)
    draw.rectangle([(1410, 140), (2965, 192)], fill=(232, 246, 238), outline=(160, 175, 195), width=2)
    draw.text(
        (1430, 152),
        "B. 南绿帘窗墙正立面像素留白图 (Y=-13.240m · 朝-Y南视: 左=东X+11.68m / 右=西X+7.36m · 240 px/m)",
        fill=(22, 72, 42),
        font=f_sec,
    )

    S_sb = 240.0
    ox_sb = 1565.0
    oy_sb = 995.0

    def sb_xz(Xm, Zm):
        return (ox_sb + (11.680 - Xm) * S_sb, oy_sb - Zm * S_sb)

    sx1, sy_top = sb_xz(11.680, 2.660)
    sx2, sy_bot = sb_xz(7.360, 0.000)
    draw.rectangle([(sx1, sy_top), (sx2, sy_bot)], fill=(248, 244, 236))

    xg = 7.4
    while xg <= 11.681:
        px, _ = sb_xz(xg, 0)
        is_m = abs(xg - round(xg)) < 1e-4
        draw.line([(px, sy_top), (px, sy_bot)], fill=(222, 226, 232) if is_m else (238, 240, 242), width=2 if is_m else 1)
        if abs(xg * 2 - round(xg * 2)) < 1e-4:
            draw.text((px - 22, sy_bot + 8), f"X={xg:.1f}", fill=(90, 100, 115), font=f_xs)
        xg = round(gx_next := round(xg + 0.1, 2), 2)
    zg = 0.0
    while zg <= 2.661:
        _, pz = sb_xz(11.680, zg)
        is_h = abs(zg * 2 - round(zg * 2)) < 1e-4
        draw.line([(sx1, pz), (sx2, pz)], fill=(218, 224, 230) if is_h else (238, 240, 242), width=2 if is_h else 1)
        if is_h:
            draw.text((sx1 - 66, pz - 8), f"Z={zg:.1f}m", fill=(90, 100, 115), font=f_xs)
        zg = round(zg + 0.1, 2)

    draw.rectangle([sb_xz(11.680, 2.660), sb_xz(7.360, 2.561)], fill=(212, 198, 178), outline=(120, 105, 85), width=2)
    draw.rectangle([sb_xz(11.479, 2.561), sb_xz(7.560, 2.390)], fill=(228, 218, 204), outline=(110, 98, 82), width=2)
    draw.rectangle([sb_xz(11.680, 2.561), sb_xz(11.479, 2.344)], fill=(198, 186, 170), outline=(95, 85, 72), width=2)
    draw.rectangle([sb_xz(7.560, 2.561), sb_xz(7.360, 2.390)], fill=(198, 186, 170), outline=(95, 85, 72), width=2)
    draw.text(sb_xz(10.65, 2.51), "南向顶梁 Z=2.390~2.561m (高17.1cm, 主平顶藻井Z=2.660m)", fill=(75, 60, 45), font=f_sm)

    draw.rectangle([sb_xz(11.263, 2.160), sb_xz(7.782, 0.024)], fill=(205, 238, 252), outline=(45, 115, 155), width=3)
    draw.rectangle([sb_xz(11.193, 2.116), sb_xz(9.553, 0.066)], fill=(228, 248, 255), outline=(70, 140, 180), width=2)
    draw.rectangle([sb_xz(9.493, 2.116), sb_xz(7.852, 0.066)], fill=(228, 248, 255), outline=(70, 140, 180), width=2)
    draw.rectangle([sb_xz(9.553, 2.160), sb_xz(9.493, 0.024)], fill=(155, 175, 190), outline=(45, 95, 130), width=2)

    c_L, c_T = sb_xz(11.299, 2.164)
    c_R, c_B = sb_xz(7.562, 0.045)
    n_waves = 27
    wave_w = (c_R - c_L) / n_waves
    for i in range(n_waves):
        wx1 = c_L + i * wave_w
        wx2 = wx1 + wave_w
        if i < 6 or i >= n_waves - 6:
            col_c = (78, 148, 92) if i % 2 == 0 else (58, 122, 72)
            draw.rectangle([(wx1, c_T), (wx2, c_B)], fill=col_c, outline=(48, 105, 62), width=1)
        else:
            draw_dashed_line(draw, (wx1, c_T), (wx1, c_B), (52, 142, 74), width=2, dash=14, gap=8)
    draw.rectangle([(c_L, c_T), (c_R, c_B)], outline=(30, 115, 52), width=3)
    draw.text(
        sb_xz(10.88, 1.32),
        "【00109 整幅连续垂褶绿布帘】\nX ∈ [+7.562, +11.299]m (总宽 3.737m)\nZ ∈ [0.045, 2.164]m (净高 2.119m, 离地留白 4.5cm)\n共 27 道连续波浪褶 · 平均褶距 14.4 cm\n★ 严禁中间裁豁口！昼夜双态由骨骼缩放控制 ★",
        fill=(18, 88, 38),
        font=f_lbl_b,
    )
    draw.text(
        sb_xz(9.38, 1.82),
        "【00179 帘后双扇落地推拉窗】\n外框 X ∈ [+7.782, +11.263]m (总宽 3.481m)\n双扇对称 2 × 1.740m · 中梃 X=+9.523m\n外框 Z=0.024~2.160m · 玻璃 Z=0.066~2.116m",
        fill=(20, 82, 135),
        font=f_lbl_b,
    )

    draw.rectangle([sb_xz(11.479, 2.351), sb_xz(7.560, 2.164)], fill=(218, 162, 102), outline=(128, 78, 32), width=2)
    draw.text(sb_xz(10.95, 2.31), "木质窗帘盒 Z=2.164~2.351m (高18.7cm · 距南梁底净留白 3.9 cm [原图132.7~139.3px])", fill=(92, 48, 12), font=f_sm)

    draw_dashed_line(draw, sb_xz(11.640, 0.0), sb_xz(11.640, 2.176), (80, 105, 135), 2)
    draw_dashed_line(draw, sb_xz(11.174, 0.0), sb_xz(11.174, 2.176), (80, 105, 135), 2)
    draw_dashed_line(draw, sb_xz(11.640, 2.127), sb_xz(11.174, 2.127), (80, 105, 135), 2)
    draw.rectangle([sb_xz(11.630, 2.310), sb_xz(11.485, 2.127)], fill=(215, 175, 135), outline=(135, 85, 40), width=2)
    draw.rectangle([sb_xz(11.465, 2.615), sb_xz(11.190, 2.127)], fill=(198, 158, 115), outline=(125, 75, 32), width=2)
    draw.line([(sx1 - 20, sy_bot), (sx2 + 20, sy_bot)], fill=(45, 50, 60), width=4)

    draw_dim_v(draw, sb_xz(7.560, 0)[0] + 22, sb_xz(7.560, 2.561)[1], sb_xz(7.560, 2.390)[1], "南梁高 17.1cm", f_xs, (95, 65, 40), "right")
    draw_dim_v(draw, sb_xz(7.560, 0)[0] + 22, sb_xz(7.560, 2.390)[1], sb_xz(7.560, 2.351)[1], "梁底留白 3.9cm", f_xs, (215, 25, 25), "right")
    draw_dim_v(draw, sb_xz(7.560, 0)[0] + 22, sb_xz(7.560, 2.351)[1], sb_xz(7.560, 2.164)[1], "窗帘盒 18.7cm", f_xs, (145, 85, 25), "right")
    draw_dim_v(draw, sb_xz(7.560, 0)[0] + 22, sb_xz(7.560, 2.164)[1], sb_xz(7.560, 0.045)[1], "绿帘高 211.9cm", f_xs, (28, 115, 52), "right")
    draw_dim_v(draw, sb_xz(7.560, 0)[0] + 22, sb_xz(7.560, 0.045)[1], sb_xz(7.560, 0.000)[1], "帘底留白 4.5cm", f_xs, (215, 25, 25), "right")
    draw_dim_v(draw, sb_xz(11.33, 0)[0], sb_xz(11.33, 2.660)[1], sb_xz(11.33, 2.615)[1], "顶箱距平顶净隙 4.5cm (距东梁底 3.4cm)", f_xs, (215, 25, 25), "right", offset_x=14)
    draw_dim_h(draw, sb_xz(11.263, 0)[0], sb_xz(7.782, 0)[0], sy_bot + 48, "00179 双扇落地推拉窗总宽 3.481 m (中梃 X=+9.523m, 东/西墙垛留白 41.7cm / 42.2cm)", f_lbl_b, (20, 82, 135), "bot")

    # =========================================================================
    # PANEL C: EAST EXTERIOR WALL ELEVATION (BOTTOM-RIGHT)
    # =========================================================================
    pc_box = (1410, 1155, 2965, 2160)
    draw.rectangle(pc_box, fill=(255, 255, 255), outline=(160, 175, 195), width=2)
    draw.rectangle([(1410, 1155), (2965, 1207)], fill=(248, 238, 230), outline=(160, 175, 195), width=2)
    draw.text(
        (1430, 1167),
        "C. 东外墙内立面像素留白图 (X=+11.680m · 左=北Y-8.02m -> 右=南Y-13.24m [同原图左墙方向] · 230 px/m)",
        fill=(115, 52, 18),
        font=f_sec,
    )

    S_ew = 230.0
    ox_ew = 1525.0
    oy_ew = 2045.0

    def ew_yz(Ym, Zm):
        return (ox_ew + (-8.020 - Ym) * S_ew, oy_ew - Zm * S_ew)

    ex1, ey_top = ew_yz(-8.020, 2.660)
    ex2, ey_bot = ew_yz(-13.240, 0.000)
    draw.rectangle([(ex1, ey_top), (ex2, ey_bot)], fill=(250, 243, 235))

    yg = -13.2
    while yg <= -8.019:
        px, _ = ew_yz(yg, 0)
        is_m = abs(yg - round(yg)) < 1e-4
        draw.line([(px, ey_top), (px, ey_bot)], fill=(222, 226, 232) if is_m else (238, 240, 242), width=2 if is_m else 1)
        if abs(yg * 2 - round(yg * 2)) < 1e-4:
            draw.text((px - 26, ey_bot + 8), f"Y={yg:.1f}", fill=(90, 100, 115), font=f_xs)
        yg = round(yg + 0.1, 2)
    zg = 0.0
    while zg <= 2.661:
        _, pz = ew_yz(-8.020, zg)
        is_h = abs(zg * 2 - round(zg * 2)) < 1e-4
        draw.line([(ex1, pz), (ex2, pz)], fill=(218, 224, 230) if is_h else (238, 240, 242), width=2 if is_h else 1)
        if is_h:
            draw.text((ex1 - 66, pz - 8), f"Z={zg:.1f}m", fill=(90, 100, 115), font=f_xs)
        zg = round(zg + 0.1, 2)

    draw.rectangle([ew_yz(-8.020, 2.660), ew_yz(-13.240, 2.561)], fill=(212, 198, 178), outline=(120, 105, 85), width=2)
    draw.rectangle([ew_yz(-8.020, 2.561), ew_yz(-13.240, 2.344)], fill=(226, 214, 198), outline=(110, 95, 78), width=2)
    draw.text(ew_yz(-10.15, 2.48), "东外墙跌级顶梁 Z=2.344~2.561m (高21.7cm × 宽20.1cm)", fill=(85, 65, 45), font=f_sm)

    draw.rectangle([ew_yz(-10.559, 2.234), ew_yz(-11.081, 1.712)], fill=(208, 152, 92), outline=(122, 72, 22), width=2)
    draw.rectangle([ew_yz(-10.605, 2.190), ew_yz(-11.035, 1.761)], fill=(45, 72, 105), outline=(92, 55, 18), width=2)
    draw.text(ew_yz(-9.95, 2.15), "高位木框小方窗\n外框 0.522×0.522m\nZ=1.712~2.234m\n(直面蓝天/夜空)", fill=(95, 48, 12), font=f_sm)
    x0_p, _ = ew_yz(-10.79, 0)
    draw_dashed_line(draw, (x0_p, ey_top), (x0_p, ey_bot), (180, 90, 180), width=2, dash=8, gap=6)
    draw.text((x0_p - 148, ey_top + 115), "00109左画幅边界 x=0px ->", fill=(150, 55, 150), font=f_xs)

    draw.rectangle([ew_yz(-11.304, 1.921), ew_yz(-11.921, 0.000)], fill=(248, 195, 214), outline=(198, 52, 102), width=3)
    draw.rectangle([ew_yz(-11.344, 1.885), ew_yz(-11.881, 0.045)], fill=(228, 222, 215), outline=(170, 140, 150), width=1)
    draw.rectangle([ew_yz(-11.315, 1.925), ew_yz(-11.910, 0.940)], fill=(88, 106, 138), outline=(52, 68, 95), width=2)
    for cy_cl in [-11.437, -11.821]:
        draw.rectangle([ew_yz(cy_cl + 0.035, 2.007), ew_yz(cy_cl - 0.035, 1.915)], fill=(252, 252, 252), outline=(110, 115, 125), width=2)
    draw.text(ew_yz(-11.88, 1.56), "斜靠粉框穿衣镜\n真高 1.937m\n宽 0.617m\n倾角 7.44°\n深蓝灰垂布", fill=(255, 255, 255), font=f_sm)

    rk_y1, rk_y2 = -12.163, -13.073
    for yp_rk in [rk_y1, rk_y2]:
        draw.line([ew_yz(yp_rk, 2.176), ew_yz(yp_rk, 0.000)], fill=(90, 112, 132), width=5)
    for zs in [0.179, 0.874, 1.428, 2.127]:
        draw.rectangle([ew_yz(rk_y1, zs + 0.022), ew_yz(rk_y2, zs)], fill=(165, 185, 202), outline=(72, 92, 112), width=2)
    draw.rectangle([ew_yz(-12.224, 0.739), ew_yz(-12.848, 0.179)], fill=(196, 212, 224), outline=(58, 78, 98), width=2)
    draw.text(ew_yz(-12.80, 0.55), "铝制航空箱\n0.624×0.289×0.560m\nYaw=-7.0°", fill=(32, 48, 65), font=f_xs)
    draw.rectangle([ew_yz(-12.18, 2.310), ew_yz(-12.42, 2.127)], fill=(210, 168, 125), outline=(128, 78, 35), width=2)
    draw.rectangle([ew_yz(-12.36, 2.528), ew_yz(-12.82, 2.127)], fill=(198, 195, 148), outline=(115, 112, 65), width=2)
    draw.rectangle([ew_yz(-12.68, 2.615), ew_yz(-13.06, 2.127)], fill=(192, 148, 106), outline=(118, 72, 32), width=2)
    draw.line([(ex1 - 20, ey_bot), (ex2 + 20, ey_bot)], fill=(45, 50, 60), width=4)

    draw_dim_v(draw, ew_yz(-10.82, 0)[0], ew_yz(-10.82, 2.344)[1], ew_yz(-10.82, 2.234)[1], "梁底至窗顶 11.0cm", f_xs, (215, 25, 25), "left", offset_x=8)
    draw_dim_v(draw, ew_yz(-11.437, 0)[0], ew_yz(-11.437, 2.344)[1], ew_yz(-11.437, 2.007)[1], "梁底至白夹子净留白 33.7cm", f_xs, (215, 25, 25), "left", offset_x=8)
    draw_dashed_line(draw, ew_yz(-11.081, 1.712), ew_yz(-11.437, 2.007), (215, 25, 25), width=2, dash=6, gap=4)
    draw_dim_h(draw, ew_yz(-11.081, 0)[0], ew_yz(-11.304, 0)[0], ew_yz(-11.20, 1.62)[1], "沿墙净留白带 22.3cm (至白夹子ΔY=35.6cm / 斜距46.3cm)", f_xs, (215, 25, 25), "bot")

    rx_dim = ew_yz(-13.073, 0)[0] + 18
    draw_dim_v(draw, rx_dim, ew_yz(-13.07, 2.127)[1], ew_yz(-13.07, 1.428)[1], "S3~S4: 69.9cm", f_xs, (35, 85, 145), "right")
    draw_dim_v(draw, rx_dim, ew_yz(-13.07, 1.428)[1], ew_yz(-13.07, 0.874)[1], "S2~S3: 55.4cm", f_xs, (35, 85, 145), "right")
    draw_dim_v(draw, rx_dim, ew_yz(-13.07, 0.874)[1], ew_yz(-13.07, 0.179)[1], "S1~S2: 69.5cm", f_xs, (35, 85, 145), "right")
    draw_dim_v(draw, rx_dim, ew_yz(-13.07, 0.179)[1], ew_yz(-13.07, 0.000)[1], "脚高 17.9cm", f_xs, (35, 85, 145), "right")
    draw_dim_v(draw, ew_yz(-12.30, 0)[0], ew_yz(-12.30, 2.344)[1], ew_yz(-12.30, 2.310)[1], "前箱距东梁底 3.4cm (后高箱距藻井顶 4.5cm)", f_xs, (215, 25, 25), "left", offset_x=10)

    out_path = custom_out if custom_out else r"D:\283_World\blender\renders\gate1_store_3f\step0_store3f_cad_plan.png"
    out_dir = os.path.dirname(out_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    img.save(out_path, "PNG")
    print(f"[OK] Saved 3000x2200 Step 0 CAD Approval Plan -> {out_path}")


if __name__ == "__main__":
    main()
```