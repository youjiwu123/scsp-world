#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
P2.2 外立面与街角 Step 0 摄影测量与建筑制图审批图生成脚本
仅依赖 PIL (Pillow) + 标准库，一键生成 3200x2400 1:1 米制网格 CAD 总图：
  1) 左图：283 街角 1:1 米制总平面图（含行道树防穿模边界、街具正交 Yaw、6 个 ANC_Street_* 交互锚点）
  2) 右上图：北立面 1:1 米制与原画像素留白标尺审批图（精确到 cm 级留白与锁死标高）
  3) 右下图：西巷剖立面 1:1 米制标尺图（含靴屋斜布遮阳棚波浪垂边、书店、283西玄关包络、Sneakers邻楼）
输出路径：D:\\283_World\\blender\\renders\\gate1_ext_283\\step0_ext283_cad_plan.png
"""

import os
import math
from PIL import Image, ImageDraw, ImageFont

# ===================== 输出配置 =====================
OUTPUT_PATH = r"D:\283_World\blender\renders\gate1_ext_283\step0_ext283_cad_plan.png"
W, H = 3200, 2400

# 配色方案（深蓝建筑蓝图 CAD 制图标准色）
BG_MAIN = (14, 20, 30)
BG_PANEL = (19, 27, 40)
GRID_MINOR = (28, 40, 58)
GRID_MAJOR = (40, 58, 84)
GRID_AXIS = (75, 115, 165)
BORDER_COL = (95, 135, 185)

COL_WHITE = (238, 244, 252)
COL_MUTED = (155, 175, 200)
COL_WALL = (215, 225, 238)
COL_FILL_283 = (36, 52, 76)
COL_CLAP = (148, 72, 86)       # 2F/3F 暗紫红木挂板
COL_WIN = (88, 190, 245)       # 玻璃窗蓝
COL_GOLD = (255, 212, 78)      # 283 发光黄 / 重点标尺
COL_DIM = (255, 128, 92)       # 留白厘米尺寸线
COL_GREEN = (76, 198, 118)     # 绿植与防穿模安全圈
COL_ANCHOR = (255, 82, 198)    # ANC_Street_* 交互锚点洋红
COL_ROAD = (24, 30, 40)
COL_SIDEWALK = (34, 45, 62)
COL_NEIGHBOR = (48, 58, 74)


def load_fonts():
    """跨平台自动加载中英文字体（Windows 优先微软雅黑/黑体，Linux/macOS 自动回退）"""
    candidates = [
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/System/Library/Fonts/PingFang.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    font_path = None
    for p in candidates:
        if os.path.exists(p):
            font_path = p
            break

    if font_path:
        return {
            "title": ImageFont.truetype(font_path, 34),
            "sub": ImageFont.truetype(font_path, 24),
            "sec": ImageFont.truetype(font_path, 22),
            "lbl": ImageFont.truetype(font_path, 17),
            "sm": ImageFont.truetype(font_path, 14),
            "xs": ImageFont.truetype(font_path, 12),
        }
    default_f = ImageFont.load_default()
    return {k: default_f for k in ["title", "sub", "sec", "lbl", "sm", "xs"]}


def draw_dashed_line(draw, p1, p2, fill, width=2, dash=10, gap=6):
    x1, y1 = p1
    x2, y2 = p2
    dist = math.hypot(x2 - x1, y2 - y1)
    if dist < 1e-3:
        return
    dx, dy = (x2 - x1) / dist, (y2 - y1) / dist
    pos = 0.0
    while pos < dist:
        end = min(pos + dash, dist)
        draw.line(
            [(x1 + dx * pos, y1 + dy * pos), (x1 + dx * end, y1 + dy * end)],
            fill=fill,
            width=width,
        )
        pos += dash + gap


def draw_dashed_poly(draw, pts, fill, width=2, dash=10, gap=6, closed=True):
    n = len(pts)
    limit = n if closed else n - 1
    for i in range(limit):
        draw_dashed_line(draw, pts[i], pts[(i + 1) % n], fill, width, dash, gap)


def draw_arrow(draw, p1, p2, fill, width=2, head=9):
    draw.line([p1, p2], fill=fill, width=width)
    ang = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
    for side in (-1, 1):
        a = ang + math.pi + side * 0.45
        hx = p2[0] + head * math.cos(a)
        hy = p2[1] + head * math.sin(a)
        draw.line([p2, (hx, hy)], fill=fill, width=width)


def draw_dim_v(draw, x_px, y1_px, y2_px, text, font, col=COL_DIM, text_side="right"):
    """绘制竖向尺寸标注线（双箭头 + 延伸界线 + 厘米留白读数）"""
    top_y, bot_y = min(y1_px, y2_px), max(y1_px, y2_px)
    draw.line([(x_px - 6, top_y), (x_px + 6, top_y)], fill=col, width=2)
    draw.line([(x_px - 6, bot_y), (x_px + 6, bot_y)], fill=col, width=2)
    draw.line([(x_px, top_y), (x_px, bot_y)], fill=col, width=2)
    if bot_y - top_y >= 16:
        draw_arrow(draw, (x_px, (top_y + bot_y) / 2), (x_px, top_y), col, 2, 6)
        draw_arrow(draw, (x_px, (top_y + bot_y) / 2), (x_px, bot_y), col, 2, 6)
    mid_y = (top_y + bot_y) / 2 - 8
    tx = x_px + 9 if text_side == "right" else x_px - 9
    anchor = "la" if text_side == "right" else "ra"
    try:
        draw.text((tx, mid_y), text, fill=col, font=font, anchor=anchor)
    except ValueError:
        draw.text((tx if text_side == "right" else tx - 120, mid_y), text, fill=col, font=font)


def draw_dim_h(draw, x1_px, x2_px, y_px, text, font, col=COL_GOLD):
    """绘制水平尺寸标注线"""
    lx, rx = min(x1_px, x2_px), max(x1_px, x2_px)
    draw.line([(lx, y_px - 6), (lx, y_px + 6)], fill=col, width=2)
    draw.line([(rx, y_px - 6), (rx, y_px + 6)], fill=col, width=2)
    draw.line([(lx, y_px), (rx, y_px)], fill=col, width=2)
    if rx - lx >= 20:
        draw_arrow(draw, ((lx + rx) / 2, y_px), (lx, y_px), col, 2, 6)
        draw_arrow(draw, ((lx + rx) / 2, y_px), (rx, y_px), col, 2, 6)
    draw.text(((lx + rx) / 2 - len(text) * 4, y_px - 20), text, fill=col, font=font)


class Viewport1to1:
    """严格 1:1 等比例米制视口映射器（确保 X/Y 或 X/Z 纵横比严格等于 1.000）"""
    def __init__(self, px_box, u_range, v_range, flip_u=False):
        self.x0, self.y0, self.x1, self.y1 = px_box
        self.u_min, self.u_max = u_range
        self.v_min, self.v_max = v_range
        self.flip_u = flip_u
        pad = 55
        avail_w = (self.x1 - self.x0) - 2 * pad
        avail_h = (self.y1 - self.y0) - 2 * pad - 30
        self.scale = min(avail_w / (self.u_max - self.u_min), avail_h / (self.v_max - self.v_min))
        used_w = (self.u_max - self.u_min) * self.scale
        used_h = (self.v_max - self.v_min) * self.scale
        self.ox = self.x0 + ((self.x1 - self.x0) - used_w) / 2.0
        self.oy = self.y0 + 36 + ((self.y1 - self.y0 - 36) - used_h) / 2.0
        self.used_w = used_w
        self.used_h = used_h

    def pt(self, u, v):
        if self.flip_u:
            px = self.ox + (self.u_max - u) * self.scale
        else:
            px = self.ox + (u - self.u_min) * self.scale
        py = self.oy + (self.v_max - v) * self.scale
        return (px, py)

    def draw_grid(self, draw, font, u_label="X", v_label="Y"):
        draw.rectangle([self.x0, self.y0, self.x1, self.y1], fill=BG_PANEL, outline=BORDER_COL, width=2)
        # 0.5m 次网格
        u = math.ceil(self.u_min * 2) / 2.0
        while u <= self.u_max + 1e-6:
            p1, p2 = self.pt(u, self.v_min), self.pt(u, self.v_max)
            is_zero = abs(u) < 1e-4
            is_int = abs(u - round(u)) < 1e-4
            col = GRID_AXIS if is_zero else (GRID_MAJOR if is_int else GRID_MINOR)
            w = 2 if is_zero else 1
            draw.line([p1, p2], fill=col, width=w)
            if is_int and int(round(u)) % 2 == 0:
                draw.text((p1[0] - 14, p1[1] + 5), f"{int(round(u)):+d}m", fill=COL_MUTED, font=font)
            u += 0.5

        v = math.ceil(self.v_min * 2) / 2.0
        while v <= self.v_max + 1e-6:
            p1, p2 = self.pt(self.u_min, v), self.pt(self.u_max, v)
            is_zero = abs(v) < 1e-4
            is_int = abs(v - round(v)) < 1e-4
            col = GRID_AXIS if is_zero else (GRID_MAJOR if is_int else GRID_MINOR)
            w = 2 if is_zero else 1
            draw.line([p1, p2], fill=col, width=w)
            if is_int and int(round(v)) % 2 == 0:
                draw.text((self.ox - 42, p1[1] - 8), f"{int(round(v)):+d}m", fill=COL_MUTED, font=font)
            v += 0.5

        draw.text((self.ox + self.used_w - 65, self.oy + self.used_h + 22), f"轴: {u_label}(m)", fill=COL_GOLD, font=font)
        draw.text((self.ox - 46, self.oy - 22), f"{v_label}(m)", fill=COL_GOLD, font=font)


def build_cad_sheet():
    img = Image.new("RGB", (W, H), BG_MAIN)
    draw = ImageDraw.Draw(img)
    F = load_fonts()

    # ===================== 顶部总图签栏 =====================
    draw.rectangle([20, 16, W - 20, 96], fill=(22, 33, 50), outline=BORDER_COL, width=2)
    draw.text(
        (42, 26),
        "《偶像大师 闪耀色彩》283 事务所 3D 世界工程 — P2.2 外立面与街角 Step 0 摄影测量与像素留白标尺审批总图",
        fill=COL_WHITE,
        font=F["title"],
    )
    draw.text(
        (42, 65),
        "基准坐标系: Blender (+X=东, +Y=北临街主立面, +Z=上) | 源图: 1136x640 四时态原画实测 | 灭点 VP_X=(-5785,472), VP_Y=(+1645,468), y_H=470px (Z_cam=+1.863m)",
        fill=COL_GOLD,
        font=F["lbl"],
    )

    # =========================================================================
    # 视口 1（左侧大幅）：1:1 米制总平面图 (X ∈ [-10.5, +12.5]m, Y ∈ [-18.5, +9.5]m)
    # =========================================================================
    vp_plan = Viewport1to1((20, 112, 1520, 2380), (-10.5, 12.5), (-18.5, 9.5), flip_u=False)
    vp_plan.draw_grid(draw, F["xs"], u_label="+X 东", v_label="+Y 北")
    draw.text(
        (40, 120),
        "【图 1】283 街角 1:1 米制正交总平面图 (Site Plan — 含防穿模树冠安全界与 6 个 ANC_Street_* 交互锚点)",
        fill=COL_WHITE,
        font=F["sec"],
    )

    # 1. 车行道与人行道铺装
    p_road_nw, p_road_se = vp_plan.pt(-10.5, 9.5), vp_plan.pt(12.5, 7.35)
    draw.rectangle([p_road_nw, p_road_se], fill=COL_ROAD)
    draw.text(vp_plan.pt(1.5, 8.7), "北侧市政车行道 (沥青面 Z = -0.100m)", fill=COL_MUTED, font=F["lbl"])

    # 北人行道 & 西步行巷
    draw.rectangle([vp_plan.pt(-9.253, 7.350), vp_plan.pt(12.5, 3.844)], fill=COL_SIDEWALK, outline=(85, 105, 130), width=2)
    draw.rectangle([vp_plan.pt(-9.253, 7.350), vp_plan.pt(-3.053, -18.5)], fill=COL_SIDEWALK, outline=(85, 105, 130), width=2)
    draw_dim_v(draw, vp_plan.pt(11.2, 0)[0], vp_plan.pt(11.2, 7.350)[1], vp_plan.pt(11.2, 3.844)[1], "北人行道宽 3.506m", F["sm"], COL_GOLD, "left")
    draw_dim_h(draw, vp_plan.pt(-9.253, -12.2)[0], vp_plan.pt(-3.053, -12.2)[0], vp_plan.pt(0, -12.2)[1], "西步行巷宽 6.200m", F["sm"], COL_GOLD)

    # 黄色盲道与西巷口过街导流白条
    draw_dashed_line(draw, vp_plan.pt(-5.2, 5.65), vp_plan.pt(12.2, 5.65), COL_GOLD, width=3, dash=12, gap=5)
    draw_dashed_line(draw, vp_plan.pt(-5.2, 5.65), vp_plan.pt(-5.2, -16.0), COL_GOLD, width=3, dash=12, gap=5)
    for sx in [-7.8, -6.9, -6.0, -5.1, -4.2]:
        draw.rectangle([vp_plan.pt(sx, 7.05), vp_plan.pt(sx + 0.45, 5.25)], fill=(195, 205, 220))

    # 2. 283 主楼已锁死水平包络与分区
    draw.rectangle([vp_plan.pt(-3.053, 3.844), vp_plan.pt(11.860, -13.420)], fill=COL_FILL_283, outline=COL_WALL, width=3)
    # 1F 宠物店与洗衣店平面分界
    draw.rectangle([vp_plan.pt(-3.053, 3.844), vp_plan.pt(2.550, -1.200)], fill=(45, 68, 96), outline=COL_WIN, width=2)
    draw.text(vp_plan.pt(-2.2, 2.1), "1F 宠物店 Dogs & Cats\n(北4格窗 X:-2.24~+2.48m\n 西转角3格窗 Y:+1.42~+3.42m)", fill=COL_WHITE, font=F["sm"])

    draw.rectangle([vp_plan.pt(3.180, 3.844), vp_plan.pt(10.900, -2.500)], fill=(42, 62, 88), outline=COL_WIN, width=2)
    draw.text(vp_plan.pt(4.5, 1.8), "1F 东侧洗衣店 クリーニング\n(X:+3.18 ~ +10.90m)", fill=COL_WHITE, font=F["sm"])

    # 西巷商业裙房面 (靴屋 & 书店) 与 283 1F 西玄关包络
    draw.rectangle([vp_plan.pt(-3.053, 1.150), vp_plan.pt(-0.800, -2.850)], fill=(62, 54, 48), outline=COL_GOLD, width=2)
    draw.rectangle([vp_plan.pt(-3.973, 1.150), vp_plan.pt(-3.053, -2.850)], outline=COL_GOLD, width=2)
    draw.text(vp_plan.pt(-2.9, -0.4), "靴屋 (Y:-2.85~+1.15m)\n斜布棚西挑 ΔX=0.92m", fill=COL_GOLD, font=F["xs"])

    draw.rectangle([vp_plan.pt(-3.053, -2.850), vp_plan.pt(-0.800, -7.200)], fill=(42, 68, 62), outline=COL_GREEN, width=2)
    draw.text(vp_plan.pt(-2.9, -4.6), "书店 本 / Books DVD\n(Y:-7.20~-2.85m)", fill=COL_GREEN, font=F["xs"])

    # 西巷 283 一楼玄关入口凹廊 (视野外锁死包络)
    draw.rectangle([vp_plan.pt(-3.053, -7.600), vp_plan.pt(-1.850, -9.800)], fill=(68, 46, 78), outline=COL_ANCHOR, width=2)
    draw.rectangle([vp_plan.pt(-3.350, -7.850), vp_plan.pt(-3.053, -9.550)], outline=COL_WHITE, width=1)
    draw.text(vp_plan.pt(-1.7, -8.3), "283 1F 西巷玄关凹廊\n门宽1.10m (Y:-9.15~-8.05m)\n[待00351特写复核]", fill=COL_ANCHOR, font=F["xs"])
    # 自贩机
    draw.rectangle([vp_plan.pt(-3.050, -9.850), vp_plan.pt(-2.350, -10.850)], fill=(90, 140, 210), outline=COL_WHITE, width=1)
    draw.text(vp_plan.pt(-2.2, -10.5), "自贩机 Yaw=-90°", fill=COL_WHITE, font=F["xs"])

    # 2F 挂板外挑虚线 & 3F 西北 45° 切角阳台虚线投影
    clap_pts = [vp_plan.pt(2.60, 4.024), vp_plan.pt(-2.21, 4.024), vp_plan.pt(-3.903, 3.10), vp_plan.pt(-3.903, 1.20)]
    draw_dashed_poly(draw, clap_pts, COL_CLAP, width=2, closed=False)

    balc_pts = [
        vp_plan.pt(-1.000, 3.844),
        vp_plan.pt(-1.000, 4.804),
        vp_plan.pt(-3.223, 4.804),
        vp_plan.pt(-4.073, 3.954),
        vp_plan.pt(-4.073, -1.500),
        vp_plan.pt(-3.053, -1.500),
    ]
    draw_dashed_poly(draw, balc_pts, COL_GOLD, width=3, closed=False)
    draw.text(vp_plan.pt(-4.0, 5.35), "3F西北45°切角阳台\nX:-4.073~-1.000, Y≤+4.804", fill=COL_GOLD, font=F["xs"])

    # 南邻 Sneakers 5F 大楼
    draw.rectangle([vp_plan.pt(-3.200, -14.800), vp_plan.pt(6.500, -18.300)], fill=COL_NEIGHBOR, outline=COL_MUTED, width=2)
    draw.text(vp_plan.pt(-1.8, -16.8), "南邻 Sneakers 5F 商业楼 (X:-3.20~+6.50m, Y≤-14.80m, 隔1.38m巷道)", fill=COL_WHITE, font=F["sm"])

    # 3. 花坛、防穿模行道树与街具
    # 北侧路缘绿植池
    draw.rectangle([vp_plan.pt(1.85, 7.20), vp_plan.pt(9.80, 6.15)], fill=(26, 62, 44), outline=COL_GREEN, width=2)
    # 西巷方形混凝土树池
    draw.rectangle([vp_plan.pt(-8.70, 0.40), vp_plan.pt(-7.10, -1.20)], fill=(34, 68, 52), outline=COL_GREEN, width=2)
    draw.text(vp_plan.pt(-9.1, -1.6), "西巷方形树池\n1.6x1.6m Z=+0.48m", fill=COL_GREEN, font=F["xs"])
    # 远景西巷口切角红砖花坛包络
    brick_pts = [vp_plan.pt(x, y) for x, y in [(-6.4, 4.6), (-8.8, 4.6), (-8.8, 6.2), (-8.0, 7.0), (-6.4, 7.0)]]
    draw_dashed_poly(draw, brick_pts, COL_DIM, width=2, closed=True)
    draw.text(vp_plan.pt(-9.0, 7.25), "转角花坛预留[00018]", fill=COL_DIM, font=F["xs"])

    # 主北墙防穿模安全红线 Y = +4.300m
    draw_dashed_line(draw, vp_plan.pt(0.5, 4.300), vp_plan.pt(9.8, 4.300), COL_GREEN, width=2, dash=6, gap=4)
    draw.text(vp_plan.pt(7.2, 4.55), "树冠南界防穿模锁死线 Y≥+4.30m (0穿墙)", fill=COL_GREEN, font=F["xs"])

    trees = [
        (6.92, 6.68, 0.22, 2.33, "Tree_1 大榉树\nDBH=0.44m Z_branch=2.82m"),
        (3.88, 6.62, 0.16, 2.30, "Tree_2 丛生树\nD=0.32m Z_branch=2.15m"),
        (-7.90, -0.40, 0.14, 1.85, "Tree_3 西巷树\nDBH=0.28m"),
    ]
    for tx, ty, r_trunk, r_crown, t_lbl in trees:
        c_px = vp_plan.pt(tx, ty)
        rc_px = r_crown * vp_plan.scale
        rt_px = max(4, r_trunk * vp_plan.scale)
        # 裁剪北侧树冠不越过 Y=4.30m
        max_south_px = vp_plan.pt(tx, 4.30)[1] if ty > 4.0 else c_px[1] + rc_px
        draw.ellipse([c_px[0] - rc_px, c_px[1] - rc_px, c_px[0] + rc_px, min(c_px[1] + rc_px, max_south_px)], outline=COL_GREEN, width=2)
        draw.ellipse([c_px[0] - rt_px, c_px[1] - rt_px, c_px[0] + rt_px, c_px[1] + rt_px], fill=COL_GREEN)
        draw.text((c_px[0] - 45, c_px[1] - 28), t_lbl, fill=COL_GREEN, font=F["xs"])

    # 车止石柱、立式招牌、落水管
    for bx, by in [(-5.65, 1.65), (-7.25, 1.65)]:
        bp = vp_plan.pt(bx, by)
        draw.ellipse([bp[0] - 6, bp[1] - 6, bp[0] + 6, bp[1] + 6], fill=COL_WHITE, outline=COL_GOLD, width=2)
    draw.text(vp_plan.pt(-7.6, 2.15), "车止石柱x2 (Ø0.30x0.82m)", fill=COL_WHITE, font=F["xs"])

    # 宠物店立牌 & 落水管
    draw.rectangle([vp_plan.pt(-2.63, 4.66), vp_plan.pt(-2.21, 4.18)], fill=COL_GOLD)
    dp = vp_plan.pt(-2.98, 3.88)
    draw.ellipse([dp[0] - 4, dp[1] - 4, dp[0] + 4, dp[1] + 4], fill=COL_DIM)

    # 4. 6 个 ANC_Street_* 交互锚点（含朝向箭头）
    anchors = [
        ("ANC_Street_PetShop", 0.10, 4.95, -90, "Yaw=180°(看猫狗橱窗)"),
        ("ANC_Street_Bench01", 5.00, 5.95, -90, "Yaw=180°(官方长椅)"),
        ("ANC_Street_Lotto", 10.40, 5.35, -90, "Yaw=180°(刮刮乐摊)"),
        ("ANC_Street_SpawnCrosswalk", -4.60, 5.40, -45, "Yaw=135°(00018经典出生位)"),
        ("ANC_Street_283Gate", -3.85, -8.60, 0, "Yaw=+90°(283玄关迎送)"),
        ("ANC_Street_Vending", -3.65, -10.35, 0, "Yaw=+90°(130日元自贩机)"),
    ]
    for a_id, ax, ay, dir_deg, a_desc in anchors:
        ap = vp_plan.pt(ax, ay)
        draw.ellipse([ap[0] - 8, ap[1] - 8, ap[0] + 8, ap[1] + 8], fill=COL_ANCHOR, outline=COL_WHITE, width=2)
        # 屏幕空间方向：0°=+X右, -90°=-Y下(南), -45°=东南
        rad = math.radians(-dir_deg)
        ep = (ap[0] + 24 * math.cos(rad), ap[1] + 24 * math.sin(rad))
        draw_arrow(draw, ap, ep, COL_ANCHOR, width=3, head=8)
        draw.text((ap[0] + 10, ap[1] - 16), f"{a_id}\n({ax:+.2f},{ay:+.2f}) {a_desc}", fill=COL_ANCHOR, font=F["xs"])

    # =========================================================================
    # 视口 2（右上）：北立面 1:1 米制与像素留白标尺审批图
    # 观测视角：由北向南正视主立面 -> 左东(+X=12.2m) 至 右西(-X=-4.6m)，flip_u=True 与原画左右完全一致！
    # =========================================================================
    vp_north = Viewport1to1((1545, 112, 3180, 1245), (-4.6, 12.2), (-0.4, 10.3), flip_u=True)
    vp_north.draw_grid(draw, F["xs"], u_label="X(左东+→右西-)", v_label="Z标高")
    draw.text(
        (1565, 120),
        "【图 2】北立面 1:1 米制与原画像素留白标尺审批图 (与原画左右同向：左东 +X / 右西 -X)",
        fill=COL_WHITE,
        font=F["sec"],
    )

    # 锁死水平标高基准线
    locked_z = [
        (0.000, "人行道 Z=0.000m"),
        (2.850, "LINTEL_1F=2.850m"),
        (4.180, "CLAP_TOP=4.180m"),
        (6.000, "SOFFIT_3F=6.000m"),
        (8.620, "EAVE_Z0=8.620m"),
        (9.920, "EAVE_MAX=9.920m"),
    ]
    for zv, zlbl in locked_z:
        draw_dashed_line(draw, vp_north.pt(12.0, zv), vp_north.pt(-4.4, zv), (70, 95, 130), width=1, dash=8, gap=6)
        draw.text((vp_north.pt(-4.45, zv)[0] + 6, vp_north.pt(-4.45, zv)[1] - 8), zlbl, fill=COL_MUTED, font=F["xs"])

    # 主楼北外墙体块
    draw.rectangle([vp_north.pt(11.860, 8.620), vp_north.pt(-3.053, 0.000)], fill=COL_FILL_283, outline=COL_WALL, width=2)
    # 赤陶斜屋顶 (Z=8.620..9.920m)
    roof_poly = [vp_north.pt(11.86, 8.62), vp_north.pt(11.2, 9.92), vp_north.pt(-0.2, 9.92), vp_north.pt(-1.00, 8.62)]
    draw.polygon(roof_poly, fill=(135, 82, 68), outline=COL_WALL)
    draw.text(vp_north.pt(6.2, 9.35), "赤陶斜屋面 EAVE_Z = 8.620 ~ 9.920m", fill=COL_WHITE, font=F["sm"])

    # 3F 连续四格长窗 (X=+0.185..+5.680m, Z=7.242..8.406m) & 3F灰腰线 (6.000..6.505m)
    draw.rectangle([vp_north.pt(11.86, 6.505), vp_north.pt(-1.00, 6.000)], fill=(65, 75, 92), outline=COL_MUTED, width=1)
    draw.rectangle([vp_north.pt(3.250, 8.406), vp_north.pt(-0.350, 7.242)], fill=(32, 85, 120), outline=COL_WIN, width=2)
    for i in range(1, 4):
        mx = -0.350 + i * (3.600 / 4.0)
        draw.line([vp_north.pt(mx, 8.406), vp_north.pt(mx, 7.242)], fill=COL_WHITE, width=2)
    draw.rectangle([vp_north.pt(4.950, 8.406), vp_north.pt(3.850, 7.242)], fill=(28, 68, 98), outline=COL_MUTED, width=1)
    draw.rectangle([vp_north.pt(10.750, 8.406), vp_north.pt(7.150, 7.242)], fill=(28, 68, 98), outline=COL_MUTED, width=1)
    draw.text(vp_north.pt(3.20, 7.95), "3F 主四格窗 X:[-0.35,+3.25]", fill=COL_WHITE, font=F["xs"])

    # 3F 西北切角阳台 (X=-4.073..-1.000m, 11条挂板 Z=6.036..7.223m, 3根白栏杆顶 Z=7.554m)
    draw.rectangle([vp_north.pt(-1.000, 7.223), vp_north.pt(-4.073, 6.000)], fill=COL_CLAP, outline=COL_WHITE, width=2)
    for p_i in range(1, 11):
        pz = 6.036 + p_i * 0.108
        draw.line([vp_north.pt(-1.000, pz), vp_north.pt(-4.073, pz)], fill=(105, 45, 58), width=1)
    for rz in [7.328, 7.429, 7.532]:
        draw.line([vp_north.pt(-1.000, rz), vp_north.pt(-4.073, rz)], fill=COL_WHITE, width=3)
    draw.line([vp_north.pt(-3.223, 7.554), vp_north.pt(-3.223, 6.000)], fill=COL_GOLD, width=2)
    draw.text(vp_north.pt(-1.3, 8.15), "3F阳台:11挂板(1.187m)\n+3白栏杆(顶Z=7.554m,距10.1cm)", fill=COL_GOLD, font=F["xs"])

    # 2F 六格 283 大窗 (X=-1.947..+2.154m, Z=4.224..5.541m) + 窗顶留白双带
    draw.rectangle([vp_north.pt(2.154, 5.809), vp_north.pt(-1.947, 5.541)], fill=(78, 88, 102), outline=COL_MUTED, width=1)
    draw.rectangle([vp_north.pt(2.154, 5.541), vp_north.pt(-1.947, 4.224)], fill=(65, 95, 115), outline=COL_GOLD, width=3)
    mullions_283 = [1.724, 1.004, 0.144, -0.716, -1.467]
    for mx in mullions_283:
        draw.line([vp_north.pt(mx, 5.541), vp_north.pt(mx, 4.224)], fill=COL_WHITE, width=2)
    draw.text(vp_north.pt(1.35, 5.15), "2   8   3", fill=COL_GOLD, font=F["title"])

    # 2F 12条暗紫红木挂板腰带 (Z=2.850..4.180m, X=+2.60..-3.903m) + 3盏圆筒壁灯真实位置!
    draw.rectangle([vp_north.pt(2.600, 4.180), vp_north.pt(-3.903, 2.850)], fill=COL_CLAP, outline=COL_WHITE, width=2)
    for p_i in range(1, 12):
        pz = 2.850 + p_i * (1.330 / 12.0)
        draw.line([vp_north.pt(2.600, pz), vp_north.pt(-3.903, pz)], fill=(102, 42, 54), width=1)
    for sx in [1.465, 0.118, -1.273]:
        sp1, sp2 = vp_north.pt(sx + 0.131, 3.217), vp_north.pt(sx - 0.131, 2.925)
        draw.ellipse([sp1[0], sp1[1], sp2[0], sp2[1]], fill=COL_GOLD, outline=COL_WHITE, width=2)
    draw.text(vp_north.pt(2.5, 3.65), "2F 12条木挂板 H=1.330m (11.08cm/条) | 3盏圆筒壁灯实测 Z=3.071m!", fill=COL_WHITE, font=F["xs"])

    # 2F 东翼会议室北1号窗 (已锁死 X=7.150..10.750m, Z=4.302..5.580m)
    draw.rectangle([vp_north.pt(10.750, 5.580), vp_north.pt(7.150, 4.302)], fill=(36, 82, 115), outline=COL_WIN, width=2)
    draw.text(vp_north.pt(10.6, 5.1), "东2F会议室窗 [7.15,10.75]", fill=COL_WIN, font=F["xs"])

    # 1F 宠物店 4格窗 (X=-2.235..+2.475m, Z=0.030..2.330m, 踢脚 9.0cm)
    draw.rectangle([vp_north.pt(2.65, 2.695), vp_north.pt(-2.55, 2.330)], fill=(82, 96, 118), outline=COL_WHITE, width=1)
    draw.rectangle([vp_north.pt(2.475, 2.330), vp_north.pt(-2.235, 0.120)], fill=(34, 68, 92), outline=COL_WIN, width=2)
    draw.rectangle([vp_north.pt(2.475, 0.120), vp_north.pt(-2.235, 0.030)], fill=(120, 95, 72), outline=COL_GOLD, width=1)
    for px_m in [1.430, 0.488, -0.396]:
        draw.line([vp_north.pt(px_m, 2.330), vp_north.pt(px_m, 0.030)], fill=COL_WHITE, width=2)
    draw.text(vp_north.pt(2.2, 1.45), "1F 宠物店4格玻璃 (总宽4.71m, 底踢脚9.0cm)", fill=COL_WHITE, font=F["xs"])

    # 1F 东侧洗衣店 (灯箱 Z=2.415..3.610m, 橱窗 Z=0.05..1.825m)
    draw.rectangle([vp_north.pt(10.50, 3.610), vp_north.pt(3.28, 2.415)], fill=(215, 232, 248), outline=COL_WIN, width=2)
    draw.text(vp_north.pt(9.2, 3.15), "洗衣店灯箱 クリーニング Z:2.415~3.610m", fill=(20, 45, 75), font=F["xs"])
    draw.rectangle([vp_north.pt(8.30, 1.825), vp_north.pt(3.46, 0.050)], fill=(38, 72, 98), outline=COL_WIN, width=2)

    # 必查竖向留白厘米尺寸线标注！
    draw_dim_v(draw, vp_north.pt(6.15, 0)[0], vp_north.pt(6.15, 8.620)[1], vp_north.pt(6.15, 8.406)[1], "窗顶留白 21.4cm (11px)", F["xs"], COL_DIM, "left")
    draw_dim_v(draw, vp_north.pt(6.15, 0)[0], vp_north.pt(6.15, 7.242)[1], vp_north.pt(6.15, 6.505)[1], "窗底留白 73.7cm (38px)", F["xs"], COL_DIM, "left")
    draw_dim_v(draw, vp_north.pt(2.95, 0)[0], vp_north.pt(2.95, 6.000)[1], vp_north.pt(2.95, 5.541)[1], "283窗顶留白 45.9cm(26.8+19.1)", F["xs"], COL_DIM, "left")
    draw_dim_v(draw, vp_north.pt(2.95, 0)[0], vp_north.pt(2.95, 4.224)[1], vp_north.pt(2.95, 4.180)[1], "窗台泛水 4.4cm", F["xs"], COL_GOLD, "left")

    # =========================================================================
    # 视口 3（右下）：西立面与西巷展开 1:1 米制标尺图 (左北 +Y=+6.0m → 右南 -Y=-18.0m)
    # =========================================================================
    vp_west = Viewport1to1((1545, 1265, 3180, 2380), (-18.0, 6.0), (-0.4, 10.3), flip_u=True)
    vp_west.draw_grid(draw, F["xs"], u_label="Y(左北+→右南-)", v_label="Z标高")
    draw.text(
        (1565, 1273),
        "【图 3】西立面与西巷展开 1:1 米制标尺图 (X_W = -3.053m 主西墙：左北街角 +Y → 右南西巷纵深 -Y)",
        fill=COL_WHITE,
        font=F["sec"],
    )

    # 283 主楼西外墙包络 (Y=+3.844 .. -13.420m)
    draw.rectangle([vp_west.pt(3.844, 8.620), vp_west.pt(-13.420, 0.000)], fill=COL_FILL_283, outline=COL_WALL, width=2)
    # 3F 阳台西侧面 (Y=+4.804 .. -1.500m)
    draw.rectangle([vp_west.pt(4.804, 7.223), vp_west.pt(-1.500, 6.000)], fill=COL_CLAP, outline=COL_GOLD, width=2)
    for rz in [7.328, 7.429, 7.532]:
        draw.line([vp_west.pt(4.804, rz), vp_west.pt(-1.500, rz)], fill=COL_WHITE, width=2)

    # 2F 西墙挂板与双竖窗 + 垂藤 (Z_min=3.53m)
    draw.rectangle([vp_west.pt(4.024, 4.180), vp_west.pt(1.150, 2.850)], fill=COL_CLAP, outline=COL_WHITE, width=2)
    draw.polygon([vp_west.pt(3.9, 4.25), vp_west.pt(2.6, 4.25), vp_west.pt(3.3, 3.53)], fill=COL_GREEN)
    draw.text(vp_west.pt(5.7, 3.7), "垂藤底 Z=3.53m", fill=COL_GREEN, font=F["xs"])
    for wy in [2.65, 1.85]:
        draw.rectangle([vp_west.pt(wy + 0.45, 5.35), vp_west.pt(wy, 4.35)], fill=(195, 155, 85), outline=COL_WHITE, width=1)

    # 1F 宠物店西转角3格窗 (Y=+1.42..+3.42m, 混凝土地垄 18cm)
    draw.rectangle([vp_west.pt(3.420, 2.330), vp_west.pt(1.420, 0.180)], fill=(38, 78, 105), outline=COL_WIN, width=2)
    draw.rectangle([vp_west.pt(3.420, 0.180), vp_west.pt(1.420, 0.000)], fill=(125, 130, 140), outline=COL_WHITE, width=1)
    # 竖向落水管
    draw.line([vp_west.pt(3.82, 6.00), vp_west.pt(3.82, 0.00)], fill=COL_DIM, width=3)

    # 西巷靴屋 (Y=-2.85..+1.15m) + 斜布遮阳棚(顶2.66m, 前底2.185m, 波浪垂边14.5cm -> 2.04m)
    draw.rectangle([vp_west.pt(1.15, 4.38), vp_west.pt(-2.85, 2.70)], fill=(165, 135, 95), outline=COL_WHITE, width=2)
    draw.text(vp_west.pt(0.7, 3.75), "靴屋大招牌", fill=(25, 20, 15), font=F["sm"])
    draw.polygon([vp_west.pt(1.15, 2.66), vp_west.pt(-2.85, 2.66), vp_west.pt(-2.85, 2.185), vp_west.pt(1.15, 2.185)], fill=COL_GOLD, outline=COL_WHITE)
    draw.rectangle([vp_west.pt(1.15, 2.185), vp_west.pt(-2.85, 2.040)], fill=COL_DIM, outline=COL_WHITE, width=1)
    draw.rectangle([vp_west.pt(0.95, 2.04), vp_west.pt(-2.65, 0.05)], fill=(45, 78, 98), outline=COL_WIN, width=1)
    draw_dim_v(draw, vp_west.pt(1.35, 0)[0], vp_west.pt(1.35, 2.660)[1], vp_west.pt(1.35, 2.040)[1], "斜棚2.66→2.19+垂边14.5cm", F["xs"], COL_GOLD, "left")

    # 西巷书店 (Y=-7.20..-2.85m)
    draw.rectangle([vp_west.pt(-2.85, 4.05), vp_west.pt(-7.20, 2.65)], fill=(48, 118, 76), outline=COL_WHITE, width=2)
    draw.text(vp_west.pt(-3.5, 3.55), "书店 本 (Y:-7.20~-2.85m)", fill=COL_WHITE, font=F["xs"])
    draw.rectangle([vp_west.pt(-2.85, 2.55), vp_west.pt(-7.20, 2.10)], fill=(45, 105, 195), outline=COL_WHITE, width=1)
    draw.rectangle([vp_west.pt(-3.10, 2.10), vp_west.pt(-7.00, 0.05)], fill=(42, 68, 86), outline=COL_WIN, width=1)

    # 283 1F 西巷玄关入口包络 (Y=-9.80..-7.60m, 门宽1.10m x 高2.20m) & 自贩机
    draw.rectangle([vp_west.pt(-7.60, 2.65), vp_west.pt(-9.80, 0.05)], fill=(58, 42, 72), outline=COL_ANCHOR, width=2)
    draw.rectangle([vp_west.pt(-8.05, 2.25), vp_west.pt(-9.15, 0.05)], fill=(95, 145, 185), outline=COL_WHITE, width=2)
    draw.rectangle([vp_west.pt(-9.85, 1.83), vp_west.pt(-10.85, 0.00)], fill=(80, 130, 205), outline=COL_WHITE, width=2)
    draw.text(vp_west.pt(-7.5, 3.25), "283玄关门 1.1x2.2m\n+自贩机 [待00351复核]", fill=COL_ANCHOR, font=F["xs"])

    # 南邻 Sneakers 5层现代楼 (Y<=-14.80m)
    draw.rectangle([vp_west.pt(-14.80, 10.10), vp_west.pt(-17.80, 0.00)], fill=COL_NEIGHBOR, outline=COL_MUTED, width=2)
    draw.rectangle([vp_west.pt(-15.20, 5.20), vp_west.pt(-15.65, 2.80)], fill=(85, 240, 225), outline=COL_WHITE, width=1)
    draw.text(vp_west.pt(-14.85, 6.2), "Sneakers\n5F邻楼\nY≤-14.8m", fill=COL_WHITE, font=F["xs"])

    # 保存输出
    out_dir = os.path.dirname(OUTPUT_PATH)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    img.save(OUTPUT_PATH, "PNG")
    print(f"[OK] Step 0 3200x2400 CAD 审批图已生成: {OUTPUT_PATH}")


if __name__ == "__main__":
    build_cad_sheet()
