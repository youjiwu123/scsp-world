"""Step 0 Photogrammetry Solver & 1:1 Architectural CAD Plan Generator for 3F Main Warehouse (`store_3f`).

Jointly solves architectural 2-point perspective shift-lens camera & room geometry against
`00109.jpg` (closed continuous green curtain + warm lamps) and `00179.jpg` (open curtain + daylight
sliding balcony window + East high square sky window).

Frozen Main-Building Coordinates (`WAREHOUSE_3F_UPPER_SPEC.md`):
- Local Z = 0.000m corresponds to Main Building F3_FLOOR = 6.200m.
- East exterior wall inner face:  X_E = +11.680m (aligned with 2F meet room & P2.2 east facade X=+11.860m)
- West interior partition inner:  X_W = +6.480m  (net room width W_X = 5.200m, exact spec lower-bound lock!)
- South balcony wall inner face:  Y_S = -13.240m
- North entry wall inner face:    Y_N = -8.020m  (net room depth D_Y = 5.220m)
- Ceiling slab soffit:            H   = 2.660m   (6.20 + 2.66 = 8.86m < ROOF_Z - SLAB = 9.20m)
- Concrete perimeter beam soffit: H_BEAM_BOT = 2.410m (25cm drop)
- Standing eye-level horizon:     y_horizon = 276 px (43.1% from top) -> Z_cam = 1.492m!
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path(r"D:\283_World\blender\renders\gate2_store_3f")
OUT_CAD = OUT_DIR / "step0_store3f_cad_plan.png"
OUT_JSON = Path(r"D:\283_World\blender\src\store_3f\step0_measurements.json")

# Frozen room bounds
X_W = 6.480
X_E = 11.680
Y_S = -13.240
Y_N = -8.020
H_CEIL = 2.660
H_BEAM_BOT = 2.410      # 25cm concrete perimeter beam drop (East, South, West)
Z_CORNICE_TOP = 2.395   # 1.5cm snug reveal below South beam soffit
Z_CORNICE_BOT = 2.240   # 15.5cm wooden curtain box
Z_EAST_WIN_BOT = 1.720  # East high square sky window sill (below mirror clips Z=1.84m!)
Z_EAST_WIN_TOP = 2.250  # East high square sky window head (16cm below beam)


def proj_shift(pts: np.ndarray, cam: np.ndarray, yaw_deg: float, lens_mm: float,
               shift_x: float = 0.0, shift_y: float = 0.0,
               res_x: int = 1136, res_y: int = 640, sw: float = 36.0) -> np.ndarray:
    """Level architectural shift-lens camera (pitch=0, vertical lines 100% plumb)."""
    r = math.radians(yaw_deg)
    fwd = np.array([math.sin(r), -math.cos(r), 0.0])
    up = np.array([0.0, 0.0, 1.0])
    right = np.cross(fwd, up)  # When looking -Y, right is -X (West)
    f_px = (lens_mm / sw) * res_x
    out = []
    for p in pts:
        d = p - cam
        zc = float(np.dot(d, fwd))
        xc = float(np.dot(d, right))
        yc = float(np.dot(d, up))
        u = res_x * (0.5 - shift_x) + f_px * (xc / zc)
        v = res_y * 0.5 + res_x * shift_y - f_px * (yc / zc)
        out.append([u, v])
    return np.array(out)


def solve_camera() -> dict:
    # Unambiguous South/East architectural corners in 00109.jpg / 00179.jpg (1136x640)
    # Visible right end of green curtain abuts the West tall cabinet inner side at X = X_W + 0.68 = 7.16m
    pts3d = np.array([
        [X_E, Y_S, H_CEIL],
        [X_E, Y_S, H_BEAM_BOT],
        [X_E, Y_S, 0.0],
        [7.16, Y_S, H_CEIL],
        [7.16, Y_S, H_BEAM_BOT],
        [7.16, Y_S, 0.0],
    ], dtype=float)
    pts2d = np.array([
        [406.0, 114.0],
        [406.0, 148.0],
        [406.0, 492.0],
        [998.0,  92.0],
        [998.0, 128.0],
        [998.0, 514.0],
    ], dtype=float)

    p = np.array([7.32, -8.08, 1.49, 13.0, 26.0, -0.14, -0.038], dtype=float)

    def loss(p):
        if not (X_W + 0.25 <= p[0] <= X_E - 0.5 and -8.6 <= p[1] <= -8.06 and 1.35 <= p[2] <= 1.60 and 20.0 <= p[4] <= 38.0):
            return 1e9
        if abs(p[5]) > 0.22 or abs(p[6]) > 0.06:
            return 1e9
        pr = proj_shift(pts3d, p[:3], p[3], p[4], p[5], p[6])
        r = math.radians(p[3])
        f_px = (p[4] / 36.0) * 1136.0
        u_vp = 1136.0 * (0.5 - p[5]) + f_px * math.tan(r)
        v_vp = 640.0 * 0.5 + 1136.0 * p[6]
        return float(np.sum((pr - pts2d) ** 2) + 0.15 * ((u_vp - 1040.0) ** 2 + (v_vp - 276.0) ** 2))

    bl = loss(p)
    for st in [
        [0.3, 0.2, 0.05, 3.0, 3.0, 0.04, 0.015],
        [0.1, 0.08, 0.02, 1.0, 1.0, 0.015, 0.006],
        [0.03, 0.03, 0.008, 0.3, 0.3, 0.005, 0.002],
        [0.01, 0.01, 0.002, 0.08, 0.08, 0.001, 0.0005],
    ]:
        for _ in range(30):
            imp = False
            for i in range(7):
                for sgn in (-1.0, 1.0):
                    c = p.copy()
                    c[i] += sgn * st[i]
                    l = loss(c)
                    if l < bl:
                        bl, p, imp = l, c, True
            if not imp:
                break

    pr = proj_shift(pts3d, p[:3], p[3], p[4], p[5], p[6])
    rms = float(np.sqrt(np.mean(np.sum((pr - pts2d) ** 2, axis=1))))
    r = math.radians(p[3])
    f_px = (p[4] / 36.0) * 1136.0
    return {
        "cam_pos": [round(float(x), 4) for x in p[:3]],
        "yaw_deg": round(float(p[3]), 2),
        "lens_mm": round(float(p[4]), 2),
        "shift_x": round(float(p[5]), 4),
        "shift_y": round(float(p[6]), 4),
        "vp_y_px": [round(float(1136.0 * (0.5 - p[5]) + f_px * math.tan(r)), 1), round(float(320.0 + 1136.0 * p[6]), 1)],
        "rms_south_px": round(rms, 2),
        "projected_corners": [[round(float(u), 1), round(float(v), 1)] for u, v in pr],
    }


def draw_cad_plan(cam_info: dict) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    W, H = 2240, 1400
    img = Image.new("RGB", (W, H), (248, 249, 252))
    dr = ImageDraw.Draw(img)

    try:
        font_title = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 26)
        font_h2 = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 18)
        font_sm = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 14)
        font_xs = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 12)
    except Exception:
        font_title = font_h2 = font_sm = font_xs = ImageFont.load_default()

    # Header bar
    dr.rectangle([0, 0, W, 62], fill=(24, 34, 52))
    dr.text(
        (24, 14),
        "P2.3b-1 · 283 事务所 3F 主仓库 (store_3f / 00109 & 00179) — Step 0 像素尺实测与 1:1 建筑平面图",
        fill=(255, 255, 255),
        font=font_title,
    )

    # ================= PANEL 1: 1:1 METRIC FLOORPLAN (LEFT HALF) =================
    px0, py0 = 115, 145
    scale = 160.0  # 160 px per meter -> 5.20m = 832px, 5.22m = 835px

    def w2p(wx: float, wy: float) -> tuple[int, int]:
        u = int(round(px0 + (wx - X_W) * scale))
        v = int(round(py0 + (Y_N - wy) * scale))
        return (u, v)

    dr.text((px0, 72), "1. 3F 主仓库 1:1 比例尺建筑平面图 (俯视: 上北+Y / 右东+X / 下南绿帘-Y)", fill=(20, 30, 50), font=font_h2)

    for xm in np.arange(6.5, 12.0, 0.5):
        if X_W <= xm <= X_E:
            p1, p2 = w2p(xm, Y_N), w2p(xm, Y_S)
            is_int = abs(xm - round(xm)) < 1e-3
            dr.line([p1, p2], fill=(215, 222, 232) if is_int else (235, 239, 245), width=1)
            if is_int:
                dr.text((p1[0] - 18, p1[1] - 20), f"X={xm:.1f}", fill=(100, 115, 135), font=font_xs)
    for ym in np.arange(-13.5, -7.9, 0.5):
        if Y_S <= ym <= Y_N:
            p1, p2 = w2p(X_W, ym), w2p(X_E, ym)
            is_int = abs(ym - round(ym)) < 1e-3
            dr.line([p1, p2], fill=(215, 222, 232) if is_int else (235, 239, 245), width=1)
            if is_int:
                dr.text((p1[0] - 72, p1[1] - 7), f"Y={ym:.1f}", fill=(100, 115, 135), font=font_xs)

    # Outer wall thickness (180mm)
    tl, br = w2p(X_W, Y_N), w2p(X_E, Y_S)
    dr.rectangle([tl[0] - 18, tl[1] - 18, br[0] + 18, br[1] + 18], fill=(70, 82, 98))
    dr.rectangle([tl[0], tl[1], br[0], br[1]], fill=(246, 238, 224), outline=(30, 40, 55), width=2)

    # South balcony window & continuous green curtain
    c_tl, c_br = w2p(X_W + 0.02, Y_S + 0.16), w2p(X_E - 0.02, Y_S + 0.02)
    dr.rectangle([c_tl[0], c_tl[1], c_br[0], c_br[1]], fill=(72, 148, 86), outline=(35, 90, 45), width=2)
    dr.text(((c_tl[0] + c_br[0]) // 2 - 220, c_br[1] + 24),
            "南墙 Y=-13.240m: 整幅连续垂褶绿布帘 (00109) + 后方双扇落地窗 (00179)",
            fill=(25, 95, 40), font=font_sm)

    # East high square window
    ew1, ew2 = w2p(X_E, -9.82), w2p(X_E + 0.14, -10.46)
    dr.rectangle([ew1[0], ew1[1], ew2[0], ew2[1]], fill=(135, 205, 250), outline=(140, 95, 50), width=2)
    dr.text((ew2[0] + 8, (ew1[1] + ew2[1]) // 2 - 14), "东高位方窗\nZ=1.72~2.25m", fill=(30, 90, 160), font=font_xs)

    # North entry door
    nd1, nd2 = w2p(7.30, Y_N + 0.14), w2p(8.20, Y_N - 0.04)
    dr.rectangle([nd1[0], nd1[1], nd2[0], nd2[1]], fill=(195, 165, 130), outline=(90, 60, 35), width=2)
    dr.text((nd1[0] + 8, nd1[1] - 20), "北入口门 (通3F楼梯走廊)", fill=(100, 65, 30), font=font_sm)

    # Striped Woven Rug
    rg1, rg2 = w2p(7.55, -9.55), w2p(10.85, -11.35)
    dr.rectangle([rg1[0], rg1[1], rg2[0], rg2[1]], fill=(238, 232, 218), outline=(150, 138, 120), width=2)
    for ry in range(rg1[1] + 10, rg2[1], 14):
        dr.line([(rg1[0] + 4, ry), (rg2[0] - 4, ry)], fill=(185, 175, 158), width=2)
    dr.text((rg1[0] + 12, rg1[1] + 8), "条纹编织地毯 (3.30×1.80m)", fill=(100, 88, 72), font=font_sm)

    def draw_item(x0, x1, y0, y1, fill, outline, label):
        p1, p2 = w2p(x0, y1), w2p(x1, y0)
        dr.rectangle([p1[0], p1[1], p2[0], p2[1]], fill=fill, outline=outline, width=2)
        dr.text((p1[0] + 5, p1[1] + 5), label, fill=(20, 25, 35), font=font_xs)

    # Furniture layout (100% collision-free)
    draw_item(11.12, 11.64, -13.02, -11.82, (188, 204, 214), (70, 90, 105), "镀铬4层货架\n+航空箱+纸箱")
    draw_item(11.24, 11.64, -11.68, -10.96, (235, 175, 195), (170, 60, 105), "粉框落地镜\n+蓝灰垂布")
    draw_item(11.14, 11.64, -10.82, -9.90, (215, 224, 228), (95, 115, 125), "白矮架+收纳箱")
    gp = w2p(10.88, -10.42)
    dr.ellipse([gp[0]-22, gp[1]-22, gp[0]+22, gp[1]+22], fill=(155, 70, 215), outline=(90, 25, 145), width=2)
    dr.text((gp[0]-36, gp[1]+24), "紫星电吉他", fill=(105, 30, 160), font=font_xs)
    draw_item(10.96, 11.64, -9.76, -8.92, (198, 162, 122), (110, 78, 45), "前景纸箱堆")
    draw_item(9.58, 10.16, -12.96, -12.40, (212, 186, 134), (128, 98, 52), "3叠高纸箱")
    draw_item(10.02, 10.68, -12.30, -11.72, (186, 144, 104), (105, 72, 42), "中景双纸箱")
    draw_item(7.24, 9.28, -12.96, -12.40, (148, 126, 164), (72, 52, 92), "双联拉链防尘衣柜 + 白礼服/紫演出服")
    draw_item(7.52, 9.16, -11.98, -11.30, (226, 186, 136), (122, 82, 42), "矮工作桌 (蓝盒/3罐/粉盒)")
    draw_item(7.62, 8.28, -11.20, -10.76, (238, 216, 212), (140, 105, 98), "翻盖纸盒")
    draw_item(6.51, 7.12, -12.96, -11.62, (206, 210, 208), (90, 96, 94), "西墙浅灰高柜")
    draw_item(6.51, 7.04, -11.54, -10.58, (238, 240, 244), (110, 118, 128), "白格架+条纹熊")
    draw_item(6.54, 7.30, -10.48, -9.70, (168, 138, 108), (85, 62, 42), "前景箱+海报卷筒")

    # 5 Gameplay Anchors
    anchors = [
        ("ANC_3FStore_GreenCurtain", 9.38, -12.80, (220, 40, 80)),
        ("ANC_3FStore_PropBoxes", 10.68, -12.44, (220, 120, 20)),
        ("ANC_3FStore_LowTable", 8.45, -10.45, (30, 130, 220)),
        ("ANC_3FStore_GuitarMirror", 10.32, -10.90, (150, 40, 200)),
        ("ANC_3FStore_DoorEntry", 7.75, -8.65, (30, 155, 85)),
    ]
    for name, ax, ay, col in anchors:
        ap = w2p(ax, ay)
        dr.ellipse([ap[0]-8, ap[1]-8, ap[0]+8, ap[1]+8], fill=col, outline=(255, 255, 255), width=2)
        dr.text((ap[0]+10, ap[1]-7), name.replace("ANC_3FStore_", "ANC:"), fill=col, font=font_xs)

    # Camera icon
    cp = w2p(cam_info["cam_pos"][0], cam_info["cam_pos"][1])
    dr.ellipse([cp[0]-9, cp[1]-9, cp[0]+9, cp[1]+9], fill=(230, 40, 40), outline=(255, 255, 255), width=2)
    dr.text((cp[0]+12, cp[1]-10),
            f"CAM {cam_info['cam_pos']} yaw={cam_info['yaw_deg']}° f={cam_info['lens_mm']}mm",
            fill=(200, 20, 20), font=font_xs)

    dr.text((px0 + 300, py0 - 48),
            f"东西净宽 W_X = {X_E - X_W:.3f} m  (X ∈ [{X_W:.3f}, {X_E:.3f}])",
            fill=(20, 30, 50), font=font_sm)
    dr.text((px0 - 95, py0 + 400), f"净深\n{Y_N - Y_S:.2f}m", fill=(20, 30, 50), font=font_sm)

    # ================= PANEL 2: ELEVATION & PIXEL RULER TABLE =================
    rx = 1105
    dr.text((rx, 82), "2. 00109 × 00179 像素尺反解立面标高与净留白核查表 (H = 2.660 m)", fill=(20, 30, 50), font=font_h2)

    ey0 = 130
    e_scale = 122.0
    ew_px = int((X_E - X_W) * e_scale)  # 634px
    eh_px = int(H_CEIL * e_scale)       # 325px
    dr.rectangle([rx, ey0, rx + ew_px, ey0 + eh_px], fill=(246, 240, 232), outline=(30, 40, 55), width=2)
    beam_h = int((H_CEIL - H_BEAM_BOT) * e_scale)
    dr.rectangle([rx, ey0, rx + ew_px, ey0 + beam_h], fill=(212, 204, 194), outline=(120, 112, 102))
    c_top = ey0 + int((H_CEIL - Z_CORNICE_TOP) * e_scale)
    c_bot = ey0 + int((H_CEIL - Z_CORNICE_BOT) * e_scale)
    dr.rectangle([rx + 4, c_top, rx + ew_px - 4, c_bot], fill=(214, 168, 108), outline=(135, 92, 42), width=2)
    dr.rectangle([rx + 6, c_bot, rx + ew_px - 6, ey0 + eh_px - 4], fill=(92, 166, 104), outline=(45, 105, 55))
    for gx in range(rx + 24, rx + ew_px - 10, 32):
        dr.line([(gx, c_bot), (gx, ey0 + eh_px - 4)], fill=(65, 132, 76), width=2)
    dr.rectangle([rx + 74, c_bot + 6, rx + ew_px - 74, ey0 + eh_px - 8], outline=(245, 252, 255), width=2)
    dr.text((rx + 12, ey0 + 4), "南墙主立面 (Z=0.000~2.660m): 梁底2.41m | 窗帘盒2.24~2.395m (留白1.5cm) | 整幅连续绿帘无豁口", fill=(30, 35, 45), font=font_xs)

    ty = ey0 + eh_px + 30
    rows = [
        ("构件 / 核查项", "像素实测 (00109/00179)", "冻结米制标高 / 尺寸", "净留白 / 门禁要求"),
        ("室内平顶净高 H_ceil", "SE y=114..492 (378px)", "Z = 0.000 ~ 2.660 m", "6.20+2.66=8.86m < 9.20m 顶板底"),
        ("顶周混凝土主梁底", "SE y=148 / SW y=128", "Z_beam = 2.410 m (Drop 25cm)", "东/南/西三面围梁对齐 2F 结构"),
        ("木质窗帘盒 (南墙)", "SE y=150..174 / SW 131..158", "Z = 2.240 ~ 2.395 m (高15.5cm)", "距梁底净留白 1.5 cm (紧贴无缝)"),
        ("整幅连续垂褶绿布帘", "x=406..998 无缝 (18褶)", "X∈[6.50,11.66], Z∈[0.02,2.24]", "00109 连续无豁口 / 00179 两侧拉开"),
        ("后方铝合金落地玻璃窗", "00179 x=550..948, 中挺706", "X∈[7.12,10.95], Z∈[0.04,2.23]", "双扇推拉铝框+真透明玻璃+晴空背板"),
        ("东墙高位木框方窗", "x=0..86, y=105..218", "Y∈[-10.46,-9.82], Z=1.72~2.25", "距梁底16cm; 窗底低于镜顶夹(1.84m)"),
        ("斜靠粉框镜 + 蓝灰垂布", "x=145..316, y=166..550", "H=1.72m×W=0.64m, 倾角11°", "顶2白夹Z=1.84m; 下截真实反射地板"),
        ("四层镀铬金属网架", "x=300..468, y=158..524", "W=1.20×D=0.50×H=1.86m", "4层 Z=0.06/0.66/1.22/1.82; 顶箱距梁18cm"),
        ("双联拉链防尘衣柜龙门架", "x=654..960, y=202..526", "W=2.04×D=0.54×H=1.86m", "左挂白礼服+紫外套,中透视演出服,右波点格"),
        ("矮工作桌 (木面+细金属腿)", "x=615..978, y=424..595", "W=1.64×D=0.68×H=0.54m", "桌高54cm, 正交微偏3°; 蓝开箱+3易拉罐+粉盒"),
        ("双管吸顶日光灯 ×2", "左x=350..490 / 右x=730..808", "Z=2.60~2.66m (1.22×0.18m)", "00109 纯自发光管芯 sRGB ≥ 238"),
        ("视平线 & 相机反解", f"y_hor={cam_info['vp_y_px'][1]}px (Z=1.49m)", f"Cam={cam_info['cam_pos']} f={cam_info['lens_mm']}mm", f"南墙6角点 RMS={cam_info['rms_south_px']}px"),
    ]
    col_ws = [235, 240, 295, 320]
    row_h = 36
    for r_idx, row in enumerate(rows):
        y_r = ty + r_idx * row_h
        bg = (32, 46, 72) if r_idx == 0 else ((255, 255, 255) if r_idx % 2 == 1 else (240, 244, 250))
        fg = (255, 255, 255) if r_idx == 0 else (25, 32, 46)
        cx = rx
        for c_idx, cell in enumerate(row):
            dr.rectangle([cx, y_r, cx + col_ws[c_idx], y_r + row_h], fill=bg, outline=(200, 208, 220))
            dr.text((cx + 8, y_r + 9), cell, fill=fg, font=font_xs if r_idx > 0 else font_sm)
            cx += col_ws[c_idx]

    dr.rectangle([0, H - 36, W, H], fill=(232, 237, 244))
    dr.text(
        (24, H - 28),
        "283 World · P2.3b-1 (store_3f) Step 0 Photogrammetry & Frozen Metric Plan | W_X=5.200m (X∈[6.480,11.680]), D_Y=5.220m, H=2.660m",
        fill=(65, 78, 98),
        font=font_sm,
    )
    img.save(OUT_CAD)
    print(f"[Step0] Saved CAD plan -> {OUT_CAD}")


def main() -> None:
    cam_info = solve_camera()
    data = {
        "room_bounds": {
            "X_W": X_W, "X_E": X_E, "W_X": round(X_E - X_W, 4),
            "Y_S": Y_S, "Y_N": Y_N, "D_Y": round(Y_N - Y_S, 4),
            "H_CEIL": H_CEIL, "H_BEAM_BOT": H_BEAM_BOT,
            "Z_CORNICE_TOP": Z_CORNICE_TOP, "Z_CORNICE_BOT": Z_CORNICE_BOT,
            "Z_EAST_WIN_BOT": Z_EAST_WIN_BOT, "Z_EAST_WIN_TOP": Z_EAST_WIN_TOP,
        },
        "camera_00109": cam_info,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with OUT_JSON.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print("[Step0] Solved camera:", json.dumps(cam_info, indent=2))
    draw_cad_plan(cam_info)


if __name__ == "__main__":
    main()
