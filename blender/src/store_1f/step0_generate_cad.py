"""Step 0: Photogrammetry Calibration Table & 1:1 Architectural CAD Floorplan + Section for 1F Sub-Warehouse (store_1f).

Outputs:
- D:\\283_World\\blender\\renders\\gate2_store_1f\\step0_store1f_cad_plan.png
- D:\\283_World\\blender\\renders\\gate2_store_1f\\step0_measurements.json
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path(r"D:\283_World\blender\renders\gate2_store_1f")
OUT_DIR.mkdir(parents=True, exist_ok=True)

# =============================================================================
# Frozen Master Coordinates & Step 0 Measured Dimensions (meters, local Z=0 => F1=0.050m)
# =============================================================================
SPEC = {
    "room_id": "store_1f",
    "references": ["00329.jpg", "00869.jpg", "00330.jpg"],
    "world_bounds_m": {
        "X_W": 6.480,
        "X_E": 11.680,
        "depth_X": 5.200,
        "Y_S": -11.460,
        "Y_N": -7.900,
        "width_Y": 3.560,
        "Z_floor_local": 0.000,
        "Z_floor_world": 0.050,
        "H_ceil": 2.600,
        "Z_beam_bot": 2.380,
        "beam_height": 0.220,
        "beam_depth": 0.140,
    },
    "pixel_scale_00329_east_wall": {
        "image_wh": [1136, 640],
        "y_ceil_px": 114,
        "y_beam_bot_px": 150,
        "y_win_top_px": 191,
        "y_win_bot_px": 398,
        "y_floor_px": 548,
        "y_vp_px": 350,
        "x_vp_px": 518,
        "mm_per_px": round(2600.0 / (548 - 114), 3),
        "camera_eye_z_m": round((548 - 350) / (548 - 114) * 2.600, 3),
    },
    "east_window_m": {
        "X_plane": 11.680,
        "Y_center": -9.680,
        "Y_south": -10.590,
        "Y_north": -8.770,
        "width": 1.820,
        "Z_min": 0.900,
        "Z_max": 2.140,
        "height": 1.240,
        "top_gap_to_beam_cm": 24.0,
        "bottom_gap_to_floor_cm": 90.0,
        "foam_board_height_cm": 84.0,
        "foam_gap_to_sill_cm": 6.0,
    },
    "stair_soffit_north_m": {
        "Y_north": -7.900,
        "Y_south_face": -8.580,
        "overhang_width_cm": 68.0,
        "X_slope_top": 7.800,
        "X_slope_bot": 9.250,
        "X_east_end": 11.680,
        "Z_top": 2.600,
        "Z_soffit_bot": 1.690,
        "slope_angle_deg": round(math.degrees(math.atan2(2.600 - 1.690, 9.250 - 7.800)), 2),
        "left_boxes_max_z_m": 1.540,
        "clearance_to_soffit_cm": 15.0,
    },
    "west_door_m": {
        "X_plane": 6.480,
        "Y_center": -9.680,
        "Y_south": -10.107,
        "Y_north": -9.253,
        "width": 0.854,
        "height": 2.040,
        "source": "00869.jpg window glass mirror reflection + P2.4 corridor standard",
    },
    "right_steel_rack_m": {
        "Y_south": -11.450,
        "Y_north": -10.950,
        "depth": 0.500,
        "X_spans": [[10.660, 11.620], [9.680, 10.660], [8.580, 9.680]],
        "shelf_z_levels": [0.080, 0.560, 1.120, 1.720, 2.440],
        "top_z": 2.480,
    },
    "right_cabinet_5drawer_m": {
        "X_range": [7.880, 8.480],
        "Y_range": [-11.440, -10.880],
        "width": 0.600,
        "depth": 0.560,
        "height": 1.050,
        "drawers": 5,
    },
    "left_chrome_rack_m": {
        "X_range": [8.150, 9.550],
        "Y_range": [-8.540, -7.940],
        "width": 1.400,
        "depth": 0.600,
        "height": 1.240,
        "shelf_z_levels": [0.080, 0.620, 1.210],
    },
    "floor_tile_m": {
        "tile_size_m": 0.480,
    },
    "gameplay_anchors": {
        "ANC_1FStore_Cabinet": [8.200, -10.350, -90.0],
        "ANC_1FStore_UnitBoxes": [8.950, -9.050, 90.0],
        "ANC_1FStore_WindowHide": [10.950, -9.850, 0.0],
        "ANC_1FStore_DoorEntry": [6.950, -9.680, 0.0],
    },
    "camera_00329": {
        "loc": [6.880, -9.740, 1.185],
        "target": [11.680, -9.660, 1.160],
        "lens_mm": 26.5,
        "sensor_width_mm": 36.0,
    },
}


def _font(size: int, bold: bool = False):
    cands = (
        [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf"]
        if bold
        else [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\YuGothM.ttc", r"C:\Windows\Fonts\arial.ttf"]
    )
    for p in cands:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def draw_cad_sheet() -> None:
    W, H = 2200, 1480
    img = Image.new("RGB", (W, H), (247, 249, 252))
    d = ImageDraw.Draw(img)

    f_title = _font(28, bold=True)
    f_h2 = _font(20, bold=True)
    f_txt = _font(15, bold=False)
    f_sm = _font(13, bold=False)
    f_bold = _font(14, bold=True)

    # Header bar
    d.rectangle([0, 0, W, 68], fill=(24, 34, 50))
    d.text((28, 18), "P2.3b-2 · 283 1F 副仓库 (store_1f / 00329 & 00869) — Step 0 像素尺实测与 1:1 建筑 CAD 总图", fill=(255, 255, 255), font=f_title)

    # =========================================================================
    # PANEL A (Top-Left): 1:1 Architectural Floorplan (X: 6.48..11.68, Y: -11.46..-7.90)
    # =========================================================================
    d.rectangle([28, 86, 1260, 860], fill=(255, 255, 255), outline=(180, 192, 208), width=2)
    d.text((48, 98), "A. 1:1 建筑平面图（冻结主楼米制坐标系 · +X 东窗 / +Y 北楼梯井）", fill=(24, 34, 50), font=f_h2)

    # Map world (X, Y) -> canvas (px, py)
    # X in [6.48, 11.68] (5.20m) -> px in [140, 1180] (scale = 200 px/m!)
    # Y in [-11.46, -7.90] (3.56m) -> py in [812, 100]? Wait: +Y is UP (North) -> py decreases!
    SCALE = 180.0  # 180 px per meter -> 5.2m = 936px, 3.56m = 640.8px
    OX = 160
    OY_NORTH = 158  # Y = -7.900 -> py = 158; Y = -11.460 -> py = 158 + 3.56*180 = 799

    def w2p(wx: float, wy: float) -> tuple[int, int]:
        px = int(round(OX + (wx - 6.480) * SCALE))
        py = int(round(OY_NORTH + (-7.900 - wy) * SCALE))
        return px, py

    # 48cm tile grid
    tile = 0.480
    gx = 6.480
    while gx <= 11.681:
        p0, p1 = w2p(gx, -7.900), w2p(gx, -11.460)
        d.line([p0, p1], fill=(230, 236, 244), width=1)
        gx += tile
    gy = -7.900
    while gy >= -11.461:
        p0, p1 = w2p(6.480, gy), w2p(11.680, gy)
        d.line([p0, p1], fill=(230, 236, 244), width=1)
        gy -= tile

    # Outer walls (0.18m exterior E/S, 0.12m interior W/N)
    p_nw = w2p(6.480, -7.900)
    p_se = w2p(11.680, -11.460)
    d.rectangle([p_nw[0] - 22, p_nw[1] - 22, p_se[0] + 32, p_se[1] + 32], fill=(72, 82, 96))
    d.rectangle([p_nw[0], p_nw[1], p_se[0], p_se[1]], fill=(244, 247, 250), outline=(28, 36, 48), width=3)

    # North Stair Soffit projection (dashed blue)
    s0, s1 = w2p(7.800, -7.900), w2p(11.680, -8.580)
    d.rectangle([s0[0], s0[1], s1[0], s1[1]], fill=(228, 238, 252), outline=(42, 108, 200), width=2)
    sx_bend = w2p(9.250, -7.900)[0]
    d.line([(sx_bend, s0[1]), (sx_bend, s1[1])], fill=(42, 108, 200), width=2)
    d.text((s0[0] + 10, s0[1] + 6), "楼梯底斜坡段 32.1° (Z:2.60→1.69m)", fill=(25, 76, 160), font=f_sm)
    d.text((sx_bend + 14, s0[1] + 6), "水平包箱底 Z=1.69m (挑出 68cm)", fill=(25, 76, 160), font=f_sm)

    # East Window (X=11.680, Y in [-10.59, -8.77])
    ew0, ew1 = w2p(11.680, -8.770), w2p(11.680, -10.590)
    d.rectangle([ew0[0] - 2, ew0[1], ew1[0] + 24, ew1[1]], fill=(165, 222, 255), outline=(24, 96, 178), width=3)
    d.line([(ew0[0] + 10, ew0[1]), (ew1[0] + 10, ew1[1])], fill=(24, 96, 178), width=2)
    d.text((ew0[0] + 36, (ew0[1] + ew1[1]) // 2 - 24), "东向采光窗\nW=1.82m\nZ[0.90,2.14]", fill=(18, 76, 150), font=f_bold)

    # West Door (X=6.480, Y in [-10.107, -9.253])
    wd0, wd1 = w2p(6.480, -9.253), w2p(6.480, -10.107)
    d.rectangle([wd0[0] - 22, wd0[1], wd1[0] + 4, wd1[1]], fill=(248, 214, 152), outline=(168, 92, 20), width=3)
    d.text((38, (wd0[1] + wd1[1]) // 2 - 24), "西墙入口门\nW=0.854m\nH=2.040m", fill=(140, 74, 10), font=f_bold)

    # Left Props: Official Drawer near door, Chrome Rack, East Stacked Boxes
    def draw_box(x0, x1, y0, y1, fill, outline, label):
        a = w2p(x0, y1)
        b = w2p(x1, y0)
        d.rectangle([a[0], a[1], b[0], b[1]], fill=fill, outline=outline, width=2)
        d.text((a[0] + 6, a[1] + 6), label, fill=(25, 30, 38), font=f_sm)

    draw_box(6.95, 7.52, -8.50, -7.94, (206, 212, 222), (80, 90, 106), "Ob_10800\nDrawer")
    draw_box(8.15, 9.55, -8.54, -7.94, (226, 204, 166), (138, 94, 34), "左镀铬圆管网架 (1.40×0.60m)\nStraylight / アンティーカ / アルストロメリア")
    draw_box(9.65, 11.52, -8.52, -7.94, (238, 214, 168), (156, 102, 36), "北靠东叠放纸箱列\n(顶高1.54m < 斜顶1.69m)")

    # Right Props: 5-Drawer Charcoal Cabinet & 3-Span Steel Rack
    draw_box(7.88, 8.48, -11.44, -10.88, (118, 126, 142), (34, 40, 52), "5抽深炭灰\n铁皮柜\nH=1.05m")
    for idx, (sx0, sx1) in enumerate(SPEC["right_steel_rack_m"]["X_spans"]):
        lbl = ["跨1 窗侧箱", "跨2 衣装/红壶", "跨3 夏用備品/水鉄砲/ダンベル/食器"][idx]
        draw_box(sx0, sx1, -11.45, -10.95, (206, 222, 214), (56, 98, 82), lbl)

    # Center Floor Props: Ukiwa box (tilted -16deg), Foam boards, Purple rolls, Small dark box
    # Tilted Ukiwa box
    cx, cy = 10.62, -9.18
    ang = math.radians(-16.0)
    hw, hd = 0.31, 0.25
    pts = []
    for dx, dy in [(-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd)]:
        rx = cx + dx * math.cos(ang) - dy * math.sin(ang)
        ry = cy + dx * math.sin(ang) + dy * math.cos(ang)
        pts.append(w2p(rx, ry))
    d.polygon(pts, fill=(242, 204, 134), outline=(146, 86, 22))
    d.text((pts[3][0] + 6, pts[3][1] + 22), "浮き輪他 (-16°)", fill=(120, 62, 10), font=f_bold)

    draw_box(11.55, 11.65, -10.48, -9.60, (242, 244, 232), (120, 130, 108), "")
    d.text((w2p(11.02, -10.22)[0], w2p(11.02, -10.22)[1]), "发泡展板(H=84cm)", fill=(88, 96, 74), font=f_sm)
    # Purple rolls
    for ry in (-10.72, -10.84):
        rc = w2p(11.52, ry)
        d.ellipse([rc[0] - 11, rc[1] - 11, rc[0] + 11, rc[1] + 11], fill=(168, 150, 202), outline=(88, 66, 128), width=2)
    draw_box(10.34, 10.70, -10.72, -10.42, (164, 160, 154), (66, 62, 58), "小灰箱")

    # Ceiling dual fluorescent lights (dashed amber)
    for ly in (-9.12, -10.22):
        la, lb = w2p(8.55, ly + 0.09), w2p(9.85, ly - 0.09)
        d.rectangle([la[0], la[1], lb[0], lb[1]], outline=(228, 156, 12), width=2)
        d.text((la[0] + 24, la[1] + 5), "双管日光灯", fill=(196, 124, 0), font=f_sm)

    # Gameplay Anchors (4 red diamond markers)
    for name, (ax, ay, yaw) in SPEC["gameplay_anchors"].items():
        ap = w2p(ax, ay)
        r = 9
        d.polygon([(ap[0], ap[1] - r), (ap[0] + r, ap[1]), (ap[0], ap[1] + r), (ap[0] - r, ap[1])], fill=(224, 42, 42), outline=(120, 10, 10))
        d.text((ap[0] + 12, ap[1] - 8), name.replace("ANC_1FStore_", "ANC:"), fill=(186, 20, 20), font=f_bold)

    # Camera 00329 icon + FOV cone
    cam = SPEC["camera_00329"]
    cp = w2p(cam["loc"][0], cam["loc"][1])
    d.ellipse([cp[0] - 8, cp[1] - 8, cp[0] + 8, cp[1] + 8], fill=(22, 138, 86), outline=(10, 80, 48), width=2)
    fov_half = math.atan(18.0 / cam["lens_mm"])
    for sgn in (-1, 1):
        ep = w2p(11.68, cam["loc"][1] + sgn * 4.80 * math.tan(fov_half))
        d.line([cp, ep], fill=(22, 138, 86), width=1)
    d.text((cp[0] + 10, cp[1] - 20), f"Cam 00329 (f={cam['lens_mm']}mm, Z={cam['loc'][2]}m)", fill=(12, 108, 62), font=f_bold)

    # Dimensions text
    d.text((p_nw[0] + 340, p_se[1] + 36), "东西净深 X ∈ [+6.480, +11.680]m (L = 5.200m)", fill=(24, 34, 50), font=f_bold)
    d.text((p_nw[0], p_nw[1] - 42), "北墙 Y = -7.900m (紧贴主楼梯井) | 南北净宽 W = 3.560m (Y_S = -11.460m)", fill=(24, 34, 50), font=f_bold)

    # =========================================================================
    # PANEL B (Top-Right): East Wall Elevation (looking +X) with Clearance Callouts
    # =========================================================================
    d.rectangle([1288, 86, 2172, 860], fill=(255, 255, 255), outline=(180, 192, 208), width=2)
    d.text((1308, 98), "B. 东窗立面图（看 +X 方向 · 1:1 竖向留白校核）", fill=(24, 34, 50), font=f_h2)

    ESC = 190.0  # 3.56m = 676px, 2.60m = 494px
    EX0 = 1390   # Y = -7.900 (left = North)
    EZ0 = 760    # Z = 0.000

    def e2p(wy: float, wz: float) -> tuple[int, int]:
        px = int(round(EX0 + (-7.900 - wy) * ESC))
        py = int(round(EZ0 - wz * ESC))
        return px, py

    # Room outline
    e_tl, e_br = e2p(-7.900, 2.600), e2p(-11.460, 0.000)
    d.rectangle([e_tl[0], e_tl[1], e_br[0], e_br[1]], fill=(244, 246, 250), outline=(28, 36, 48), width=3)
    # Top beam (Z: 2.38..2.60)
    b_br = e2p(-11.460, 2.380)
    d.rectangle([e_tl[0], e_tl[1], b_br[0], b_br[1]], fill=(216, 222, 232), outline=(88, 96, 112), width=2)
    d.text((e_tl[0] + 220, e_tl[1] + 10), "东墙顶梁 H=22cm (Z: 2.38~2.60m)", fill=(48, 56, 72), font=f_bold)

    # Left Stair Soffit Box (Y: -7.90..-8.58, Z: 1.69..2.60)
    sf_tl, sf_br = e2p(-7.900, 2.600), e2p(-8.580, 1.690)
    d.rectangle([sf_tl[0], sf_tl[1], sf_br[0], sf_br[1]], fill=(208, 224, 244), outline=(36, 98, 186), width=3)
    d.text((sf_tl[0] + 8, sf_tl[1] + 64), "楼梯底斜顶\n挑出 68cm\n底 Z=1.69m", fill=(24, 68, 146), font=f_bold)

    # Left boxes under soffit (max Z=1.54)
    lb_tl, lb_br = e2p(-7.900, 1.540), e2p(-8.540, 0.000)
    d.rectangle([lb_tl[0], lb_tl[1], lb_br[0], lb_br[1]], fill=(238, 214, 170), outline=(146, 96, 36), width=2)
    d.text((lb_tl[0] + 8, lb_tl[1] + 110), "左箱列\n顶1.54m\n留白15cm", fill=(110, 68, 18), font=f_sm)

    # East Window (Y: -8.77..-10.59, Z: 0.90..2.14)
    w_tl, w_br = e2p(-8.770, 2.140), e2p(-10.590, 0.900)
    d.rectangle([w_tl[0], w_tl[1], w_br[0], w_br[1]], fill=(232, 246, 255), outline=(66, 98, 168), width=4)
    w_mid = (w_tl[0] + w_br[0]) // 2
    d.line([(w_mid, w_tl[1]), (w_mid, w_br[1])], fill=(66, 98, 168), width=3)
    d.text((w_tl[0] + 45, w_tl[1] + 90), "双扇铝合金推拉窗\n1.82m × 1.24m\nZ ∈ [0.90, 2.14]m", fill=(28, 66, 138), font=f_bold)

    # Foam boards under window (Z: 0..0.84)
    fb_tl, fb_br = e2p(-9.800, 0.840), e2p(-10.480, 0.000)
    d.rectangle([fb_tl[0], fb_tl[1], fb_br[0], fb_br[1]], fill=(246, 246, 224), outline=(136, 142, 108), width=2)
    d.text((fb_tl[0] + 8, fb_tl[1] + 45), "发泡展板\nH=84cm\n距窗6cm", fill=(80, 86, 58), font=f_sm)

    # Right 3-Span Steel Rack (Y: -10.95..-11.46, Z: 0..2.48)
    rr_tl, rr_br = e2p(-10.950, 2.480), e2p(-11.460, 0.000)
    d.rectangle([rr_tl[0], rr_tl[1], rr_br[0], rr_br[1]], fill=(204, 220, 214), outline=(46, 86, 72), width=2)
    for sz in SPEC["right_steel_rack_m"]["shelf_z_levels"]:
        py = e2p(-10.950, sz)[1]
        d.line([(rr_tl[0], py), (rr_br[0], py)], fill=(46, 86, 72), width=2)
    d.text((rr_tl[0] + 6, rr_tl[1] + 150), "右角钢架\n5层\nH=2.48m", fill=(30, 68, 56), font=f_sm)

    # Clearance callouts
    d.text((w_tl[0] + 40, e_tl[1] + 46), "↑ 窗顶距梁底留白 24.0 cm ↓", fill=(196, 36, 36), font=f_bold)
    d.text((w_tl[0] + 6, w_br[1] + 20), "窗底距地 90.0 cm", fill=(196, 36, 36), font=f_bold)

    # =========================================================================
    # PANEL C (Bottom-Left): North Stair-Soffit Longitudinal Section (X-Z)
    # =========================================================================
    d.rectangle([28, 882, 1260, 1452], fill=(255, 255, 255), outline=(180, 192, 208), width=2)
    d.text((48, 896), "C. 北侧楼梯底斜顶纵剖面图（X-Z 平面 · 与主楼梯井 32.1° 斜跑自洽校验）", fill=(24, 34, 50), font=f_h2)

    SXS = 180.0
    SX0 = 160
    SZ0 = 1410

    def s2p(wx: float, wz: float) -> tuple[int, int]:
        return int(round(SX0 + (wx - 6.480) * SXS)), int(round(SZ0 - wz * SXS))

    st_tl, st_br = s2p(6.480, 2.600), s2p(11.680, 0.000)
    d.rectangle([st_tl[0], st_tl[1], st_br[0], st_br[1]], fill=(246, 248, 252), outline=(28, 36, 48), width=3)

    # Stair soffit polygon in X-Z
    poly_s = [s2p(7.800, 2.600), s2p(11.680, 2.600), s2p(11.680, 1.690), s2p(9.250, 1.690)]
    d.polygon(poly_s, fill=(208, 224, 244), outline=(36, 98, 186))
    d.line(poly_s + [poly_s[0]], fill=(36, 98, 186), width=3)
    d.text((s2p(9.55, 2.22)[0], s2p(9.55, 2.22)[1]), "楼梯底斜顶包箱 (挑出 68cm)\n斜坡倾角 = 32.1° (兼容 1F→2F 主楼梯跑)", fill=(24, 68, 146), font=f_bold)

    # Left chrome rack + boxes profile
    cr_tl, cr_br = s2p(8.150, 1.240), s2p(9.550, 0.000)
    d.rectangle([cr_tl[0], cr_tl[1], cr_br[0], cr_br[1]], fill=(224, 230, 238), outline=(72, 82, 98), width=2)
    d.text((cr_tl[0] + 12, cr_tl[1] + 70), "左镀铬圆管网架 H=1.24m\nStraylight / アンティーカ / アルストロメリア", fill=(32, 40, 54), font=f_sm)
    bx_tl, bx_br = s2p(9.650, 1.540), s2p(11.520, 0.000)
    d.rectangle([bx_tl[0], bx_tl[1], bx_br[0], bx_br[1]], fill=(240, 214, 168), outline=(146, 96, 36), width=2)
    d.text((bx_tl[0] + 24, bx_tl[1] + 80), "靠东纸箱堆叠列 (顶高 1.54m)\n距斜顶底面净空 = 15.0 cm", fill=(116, 70, 18), font=f_bold)
    # West door elevation projection (dashed)
    dr_tl, dr_br = s2p(6.480, 2.040), s2p(6.580, 0.000)
    d.rectangle([dr_tl[0], dr_tl[1], dr_br[0], dr_br[1]], fill=(248, 214, 152), outline=(168, 92, 20), width=2)

    # =========================================================================
    # PANEL D (Bottom-Right): Step 0 Photogrammetry Calibration Table
    # =========================================================================
    d.rectangle([1288, 882, 2172, 1452], fill=(255, 255, 255), outline=(180, 192, 208), width=2)
    d.text((1308, 896), "D. Step 0 像素尺反解核对表（00329 / 00869 零常识脑补）", fill=(24, 34, 50), font=f_h2)

    rows = [
        ("基准标尺", "00329.jpg (1136×640) 东墙 y_ceil=114, y_floor=548 → Δy=434px"),
        ("室内净高", "H_ceil = 2.600m (< Slab_2F_SE 2.98m) → 比例尺 5.991 mm/px"),
        ("视点高度", "灭点 y_vp=350px → Z_cam = (548-350)/434×2.60 = 1.186m"),
        ("东墙顶梁", "y=[114, 150]px (36px) → H_beam = 22.0 cm (梁底 Z=2.380m)"),
        ("双扇铝窗", "x=[356,659] y=[191,398] → 1.82m × 1.24m, Z∈[0.90, 2.14]m"),
        ("窗顶/底留白", "窗顶距梁底 24.0cm | 窗底距地 90.0cm | 展板高 84cm (留白 6cm)"),
        ("楼梯底斜顶", "北墙挑出 68cm, 底沿 Z=1.69m, X∈[7.80,9.25]斜坡 32.1°"),
        ("左网架间隙", "镀铬网架高 1.24m, 靠东纸箱顶高 1.54m → 距斜顶净空 15.0cm"),
        ("右角钢架", "贴南墙三跨五层 (深 50cm, 高 2.48m), 层 Z=0.08/0.56/1.12/1.72/2.44"),
        ("5抽深炭钢柜", "右前景正交 0°, 0.60×0.56×1.05m, 5真分缝抽屉+弧形黑拉手"),
        ("西墙入口门", "00869 玻璃居中倒影反推: X=6.480m 居中 0.854m × 2.040m"),
        ("冷灰釉面砖", "48cm×48cm 亮面方砖 (低粗糙度 Clearcoat 清晰倒映东窗高光)"),
        ("官方复用件", "Ob_10530/10531 纸箱, Ob_10800 抽屉柜, 水枪/哑铃/餐具/文件彩蛋"),
    ]
    y_t = 942
    for idx, (k, v) in enumerate(rows):
        bg = (244, 248, 253) if idx % 2 == 0 else (255, 255, 255)
        d.rectangle([1306, y_t, 2154, y_t + 36], fill=bg, outline=(224, 230, 240))
        d.text((1318, y_t + 8), k, fill=(24, 62, 128), font=f_bold)
        d.text((1446, y_t + 8), v, fill=(32, 38, 46), font=f_txt)
        y_t += 37

    out_png = OUT_DIR / "step0_store1f_cad_plan.png"
    img.save(out_png)
    out_json = OUT_DIR / "step0_measurements.json"
    out_json.write_text(json.dumps(SPEC, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[Step 0] Saved {out_png} ({W}x{H}) & {out_json}")


if __name__ == "__main__":
    draw_cad_sheet()
