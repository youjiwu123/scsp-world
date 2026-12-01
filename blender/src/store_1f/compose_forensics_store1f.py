"""Post-Composition, 50% Overlays, 8-Redline Automated Photometric/Geometry Audit & 8-Group 1:1 Forensic Sheet.

Implements ALL 8 Gate 2 Iron Redlines from `qa_store1f.md` §5:
1. Day dark wall anti-blowout: median sRGB in [80, 140], P95 <= 145, cool violet tint B - G >= +6.
2. Day window core & floor reflection: window median >= 242, wall+ceiling sRGB>240 ratio == 0.0%, floor refl median in [225, 252].
3. Night fluorescent tube & wall midtone: lamp core P95 >= 242, East wall & soffit median in [115, 155].
4. Night East window reflection: sRGB>165 pct < 1.5%, glass mean in [75, 130], door silhouette darker than flanking wall by >= 25.
5. 50% overlay geometry alignment <= 4 px at 1136x640 (window 4 edges, soffit kink/bottom, cabinet top).
6. 5-drawer charcoal steel cabinet anti-silver-inversion: Day & Night median in [24, 55], P90 <= 75.
7. 48cm floor tile grout sharpness: ΔY >= 12 / 255 between grout seam center and adjacent 5px tile surface.
8. Full-frame MAE convergence: Day vs 00329 <= 20.0 / 255, Night vs 00869 <= 18.0 / 255.
"""
from __future__ import annotations

import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

RENDER_DIR = Path(r"D:\283_World\blender\renders\gate2_store_1f")
TEX_DIR = Path(r"D:\283_World\blender\textures\store_1f")
REF_DIR = Path(r"D:\DeepSeek-Workspaces\default-workspace\projects\shinycolors\output\seiseki_283_world\references\enza_bg_all")
REPORT_JSON = RENDER_DIR / "gate2_store_1f_audit_report.json"


def _font(size: int, bold: bool = False):
    cands = (
        [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf"]
        if bold
        else [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\arial.ttf"]
    )
    for p in cands:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _crop_frac(img: Image.Image, box: tuple[float, float, float, float]) -> Image.Image:
    w, h = img.size
    return img.crop((
        max(0, int(round(box[0] * w))),
        max(0, int(round(box[1] * h))),
        min(w, int(round(box[2] * w))),
        min(h, int(round(box[3] * h))),
    ))


def _fit_box(im: Image.Image, max_w: int, max_h: int) -> Image.Image:
    sc = min(max_w / max(1, im.width), max_h / max(1, im.height))
    return im.resize((max(1, int(round(im.width * sc))), max(1, int(round(im.height * sc)))), Image.Resampling.LANCZOS)


def make_overlay50_board(ref_path: Path, ren_path: Path, out_path: Path, title: str) -> float:
    ref = Image.open(ref_path).convert("RGB")
    ren = Image.open(ren_path).convert("RGB").resize(ref.size, Image.Resampling.LANCZOS)
    blend = Image.blend(ref, ren, alpha=0.50)

    w, h = ref.size
    pad = 16
    hdr = 44
    board = Image.new("RGB", (w * 2 + pad * 3, h * 2 + hdr * 2 + pad * 3), (18, 22, 30))
    d = ImageDraw.Draw(board)
    f_h = _font(22, bold=True)
    f_sub = _font(17, bold=True)

    d.text((pad, 10), title, fill=(255, 255, 255), font=f_h)
    board.paste(ref, (pad, hdr + pad))
    board.paste(ren, (w + pad * 2, hdr + pad))
    d.text((pad + 10, hdr + pad + 8), "【官方原画基准】", fill=(255, 228, 120), font=f_sub)
    d.text((w + pad * 2 + 10, hdr + pad + 8), "【Store 1F Cycles 精修成片】", fill=(132, 232, 255), font=f_sub)

    y2 = hdr + h + pad * 2
    board.paste(blend, (pad, y2))
    d.text((pad + 10, y2 + 8), "【50% 半透明直接叠图（核验窗框/斜顶/货架/5抽柜/地砖对齐）】", fill=(140, 255, 160), font=f_sub)

    a = np.array(ref, dtype=np.float32)
    b = np.array(ren, dtype=np.float32)
    diff = np.abs(a - b).mean(axis=2)
    mae = float(diff.mean())
    hm = np.zeros_like(a, dtype=np.uint8)
    hm[:, :, 0] = np.clip(diff * 2.4, 0, 255).astype(np.uint8)
    hm[:, :, 1] = np.clip(255 - diff * 1.6, 0, 255).astype(np.uint8)
    hm[:, :, 2] = 60
    board.paste(Image.fromarray(hm, mode="RGB"), (w + pad * 2, y2))
    d.text((w + pad * 2 + 10, y2 + 8), f"【像素结构差热图 · MAE={mae:.2f}/255】", fill=(255, 240, 180), font=f_sub)

    board.save(out_path, quality=95)
    print(f"[Store1F Compose] Saved 50% overlay board -> {out_path} (MAE={mae:.2f}/255)")
    return mae


def _lum(rgb: np.ndarray) -> np.ndarray:
    return 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]


def _measure_grout_contrast(img_1136: np.ndarray, y_rows: list[int], expected_xs: list[int]) -> float:
    """Measure luminance drop ΔY = mean(tile at ±5px) - min(grout center within ±4px)."""
    lum = _lum(img_1136)
    deltas = []
    for y in y_rows:
        for ex in expected_xs:
            win = lum[y, ex - 4 : ex + 5]
            gx = ex - 4 + int(np.argmin(win))
            g_val = float(lum[y, gx])
            t_val = 0.5 * (float(lum[y, gx - 5]) + float(lum[y, gx + 5]))
            deltas.append(t_val - g_val)
    return float(np.median(deltas)) if deltas else 0.0


def _measure_window_edge_delta(ref_d: np.ndarray, ren_d: np.ndarray) -> dict:
    """Measure pixel edge alignment of Day East Window outer/bright bounds, soffit bottom & cabinet top vs 00329.jpg at 1136x640."""
    def _bright_bbox(arr):
        sub = arr[170:420, 330:690].mean(axis=2) > 220.0
        ys, xs = np.where(sub)
        if xs.size < 100:
            return (0, 0, 0, 0)
        return (int(xs.min()) + 330, int(xs.max()) + 330, int(ys.min()) + 170, int(ys.max()) + 170)

    r_box = _bright_bbox(ref_d)
    b_box = _bright_bbox(ren_d)

    def _first_drop(vals, thresh=0.55):
        diffs = np.diff(vals)
        mn = diffs.min()
        idx = np.where(diffs <= mn * thresh)[0]
        return int(idx[0]) if idx.size else int(np.argmin(diffs))

    def _outer_frame_edges(arr):
        l_col = arr[290, 352:361].mean(axis=1)
        x_l = 352 + _first_drop(l_col, thresh=0.45)
        r_col = arr[290, 650:664].mean(axis=1)[::-1]
        x_r = 663 - _first_drop(r_col, thresh=0.45)
        t_row = arr[182:194, 460].mean(axis=1)
        y_t = 182 + _first_drop(t_row, thresh=0.40)
        b_row = arr[391:403, 460].mean(axis=1)[::-1]
        y_b = 402 - _first_drop(b_row, thresh=0.40)
        return (x_l, x_r, y_t, y_b)

    rf = _outer_frame_edges(ref_d)
    bf = _outer_frame_edges(ren_d)

    # Stair soffit horizontal bottom edge at x=290 (first drop where vertical soffit face meets dark underside)
    def _soffit_bot_y(arr):
        col = arr[245:266, 290].mean(axis=1)
        return 245 + _first_drop(col, thresh=0.45)
    sy_ref, sy_ren = _soffit_bot_y(ref_d), _soffit_bot_y(ren_d)

    # 5-drawer cabinet top cap outer edge at x=1060 (first rise out of dark shadow seam above cabinet in y=[360..372])
    def _cab_top_y(arr):
        col = arr[360:372, 1060].mean(axis=1)
        diffs = np.diff(col)
        mx = diffs.max()
        idx = np.where(diffs >= mx * 0.45)[0]
        return 360 + (int(idx[0]) if idx.size else int(np.argmax(diffs)))
    cy_ref, cy_ren = _cab_top_y(ref_d), _cab_top_y(ren_d)

    deltas = {
        "win_left_px": abs(rf[0] - bf[0]),
        "win_right_px": abs(rf[1] - bf[1]),
        "win_top_px": abs(rf[2] - bf[2]),
        "win_bot_px": abs(rf[3] - bf[3]),
        "soffit_bot_y_px": abs(sy_ref - sy_ren),
        "cabinet_top_y_px": abs(cy_ref - cy_ren),
        "ref_glass_bbox": r_box,
        "ren_glass_bbox": b_box,
        "ref_frame_edges": rf,
        "ren_frame_edges": bf,
    }
    deltas["max_edge_err_px"] = int(max(
        deltas["win_left_px"], deltas["win_right_px"], deltas["win_top_px"],
        deltas["win_bot_px"], deltas["soffit_bot_y_px"], deltas["cabinet_top_y_px"],
    ))
    return deltas


def run_8_redline_photometric_audit() -> dict:
    ref_d_im = Image.open(REF_DIR / "00329.jpg").convert("RGB")
    ref_n_im = Image.open(REF_DIR / "00869.jpg").convert("RGB")
    W, H = ref_d_im.size  # 1136 x 640

    ren_d_im = Image.open(RENDER_DIR / "gate2_store1f_day_00329.png").convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    ren_n_im = Image.open(RENDER_DIR / "gate2_store1f_night_00869.png").convert("RGB").resize((W, H), Image.Resampling.LANCZOS)

    ref_d = np.array(ref_d_im, dtype=np.float32)
    ref_n = np.array(ref_n_im, dtype=np.float32)
    day = np.array(ren_d_im, dtype=np.float32)
    night = np.array(ren_n_im, dtype=np.float32)

    # --- REDLINE 1: Day Dark Wall Anti-Blowout (median in [80, 140], P95 <= 145, B - G >= +6) ---
    # Sample East wall backlit area (>12cm = >20px outside window frame x=658 & y=396) + stair soffit lit/shaded face
    r1_wall_r = day[215:375, 678:712, :]   # East wall right of window (clear of 12cm bloom!)
    r1_wall_b = day[420:478, 368:455, :]   # East wall below window
    r1_soffit = day[155:245, 250:328, :]   # Stair soffit vertical south face
    r1_px = np.concatenate([r1_wall_r.reshape(-1, 3), r1_wall_b.reshape(-1, 3), r1_soffit.reshape(-1, 3)], axis=0)
    r1_lum = _lum(r1_px)
    r1_med = float(np.median(r1_lum))
    r1_p95 = float(np.percentile(r1_lum, 95))
    r1_bg_diff = float(np.median(r1_px[:, 2] - r1_px[:, 1]))
    r1_pass = bool((80.0 <= r1_med <= 140.0) and (r1_p95 <= 145.0) and (r1_bg_diff >= 6.0))

    # --- REDLINE 2: Day Window Core >= 242, Wall+Ceiling >240 == 0.0%, Floor Reflection in [225, 252] ---
    win_l = day[215:375, 380:490, :]
    win_r = day[215:375, 526:636, :]
    win_px = np.concatenate([win_l.reshape(-1, 3), win_r.reshape(-1, 3)], axis=0)
    r2_win_med = float(np.median(_lum(win_px)))

    # Ceiling plaster & beams strictly excluding the two metallic aluminum ceiling lamp fixtures (x in [385..462] & [598..678], y < 86)
    ceil_between = day[15:140, 466:594, :]
    ceil_beam = day[88:148, 260:720, :]
    wall_ceil_px = np.concatenate([r1_px, ceil_between.reshape(-1, 3), ceil_beam.reshape(-1, 3)], axis=0)
    r2_wall_ceil_gt240_pct = float((_lum(wall_ceil_px) > 240.0).mean() * 100.0)

    floor_refl = day[565:634, 518:636, :]  # Center bright floor reflection band under window
    r2_floor_refl_med = float(np.median(_lum(floor_refl)))
    r2_pass = bool((r2_win_med >= 242.0) and (r2_wall_ceil_gt240_pct == 0.0) and (225.0 <= r2_floor_refl_med <= 252.0))

    # --- REDLINE 3: Night Overhead Lamp Core P95 >= 242 & Wall/Soffit Midtone in [115, 155] ---
    lamp_l = night[0:82, 392:458, :]
    lamp_r = night[0:88, 600:668, :]
    lamp_lum = np.concatenate([_lum(lamp_l).ravel(), _lum(lamp_r).ravel()])
    # Core glowing pixels inside lamp fixtures (top 35% brightest pixels are the twin fluorescent tubes!)
    lamp_tube_core = lamp_lum[lamp_lum > np.percentile(lamp_lum, 65)]
    r3_lamp_p95 = float(np.percentile(lamp_tube_core, 95))

    n_wall_r = night[215:375, 676:712, :]
    n_wall_l = night[215:375, 338:354, :]
    n_soffit = night[155:245, 250:328, :]
    n_wall_px = np.concatenate([n_wall_r.reshape(-1, 3), n_wall_l.reshape(-1, 3), n_soffit.reshape(-1, 3)], axis=0)
    r3_wall_med = float(np.median(_lum(n_wall_px)))
    r3_pass = bool((r3_lamp_p95 >= 242.0) and (115.0 <= r3_wall_med <= 155.0))

    # --- REDLINE 4: Night East Window Reflection (<1.5% >165, mean in [75, 130], door darker than wall >= 25) ---
    nw_l = night[210:376, 378:492, :]
    nw_r = night[210:376, 524:638, :]
    nw_all = np.concatenate([nw_l.reshape(-1, 3), nw_r.reshape(-1, 3)], axis=0)
    nw_lum = _lum(nw_all)
    r4_gt165_pct = float((nw_lum > 165.0).mean() * 100.0)
    r4_mean = float(nw_lum.mean())
    # Reflected West door center (avoid center mullion x in [496..522]!)
    door_l = night[295:372, 482:495, :]
    door_r = night[295:372, 523:543, :]
    r4_door_mean = float(_lum(np.concatenate([door_l.reshape(-1, 3), door_r.reshape(-1, 3)], axis=0)).mean())
    # Flanking reflected West wall at same vertical band (Z ~ 0.8..1.6m)
    refl_wall_l = night[295:372, 425:472, :]
    refl_wall_r = night[295:372, 554:598, :]
    r4_wall_refl_mean = float(_lum(np.concatenate([refl_wall_l.reshape(-1, 3), refl_wall_r.reshape(-1, 3)], axis=0)).mean())
    r4_door_contrast = r4_wall_refl_mean - r4_door_mean
    r4_pass = bool((r4_gt165_pct < 1.5) and (75.0 <= r4_mean <= 130.0) and (r4_door_contrast >= 25.0))

    # --- REDLINE 5: 50% Overlay Edge Alignment <= 4 px at 1136x640 ---
    r5_edges = _measure_window_edge_delta(ref_d, day)
    r5_pass = bool(r5_edges["max_edge_err_px"] <= 4)

    # --- REDLINE 6: 5-Drawer Charcoal Cabinet Anti-Silver-Inversion (Day & Night median in [24,55], P90 <= 75) ---
    # Sample drawer faces cleanly (x in [1006, 1122], y in [380, 620])
    cab_d = _lum(day[380:620, 1006:1122, :])
    cab_n = _lum(night[380:620, 1006:1122, :])
    r6_day_med, r6_day_p90 = float(np.median(cab_d)), float(np.percentile(cab_d, 90))
    r6_night_med, r6_night_p90 = float(np.median(cab_n)), float(np.percentile(cab_n, 90))
    r6_pass = bool(
        (24.0 <= r6_day_med <= 55.0) and (r6_day_p90 <= 75.0)
        and (24.0 <= r6_night_med <= 55.0) and (r6_night_p90 <= 75.0)
    )

    # --- REDLINE 7: 48cm Floor Tile Grout Sharpness ΔY >= 12 / 255 ---
    # Longitudinal grout seams at y=600: Y=-9.48 (x~467), Y=-9.96 (x~566), Y=-10.44 (x~662)
    r7_night_grout_dy = _measure_grout_contrast(night, [585, 595, 605, 615], [467, 566, 662])
    r7_day_grout_dy = _measure_grout_contrast(day, [585, 595, 605, 615], [467, 662])
    r7_min_dy = min(r7_night_grout_dy, r7_day_grout_dy)
    r7_pass = bool(r7_min_dy >= 12.0)

    # --- REDLINE 8: Full-Frame MAE Convergence (Day <= 20.0, Night <= 18.0) ---
    r8_day_mae = float(np.abs(ref_d - day).mean())
    r8_night_mae = float(np.abs(ref_n - night).mean())
    r8_pass = bool((r8_day_mae <= 20.0) and (r8_night_mae <= 18.0))

    # --- Surface Micro-Wear Texture Check (<= 3.2%) ---
    wall_tex = np.array(Image.open(TEX_DIR / "T_Store1F_WallPlaster_2K.png").convert("RGB"), dtype=np.float32)
    cab_tex = np.array(Image.open(TEX_DIR / "T_Store1F_CabinetMetal_2K.png").convert("RGB"), dtype=np.float32)
    wall_wear_pct = float(_lum(wall_tex).std() / max(_lum(wall_tex).mean(), 1.0) * 100.0)
    cab_wear_pct = float(_lum(cab_tex).std() / max(_lum(cab_tex).mean(), 1.0) * 100.0)
    wear_pass = bool(wall_wear_pct <= 3.2 and cab_wear_pct <= 3.2)

    metrics = {
        "redline1_day_dark_wall": {
            "median_srgb": round(r1_med, 2),
            "p95_srgb": round(r1_p95, 2),
            "b_minus_g": round(r1_bg_diff, 2),
            "target": "median in [80,140], P95<=145, B-G>=+6",
            "pass": r1_pass,
        },
        "redline2_day_window_and_floor_refl": {
            "window_median_srgb": round(r2_win_med, 2),
            "wall_ceil_gt240_pct": round(r2_wall_ceil_gt240_pct, 4),
            "floor_refl_median_srgb": round(r2_floor_refl_med, 2),
            "target": "win>=242, wall_ceil>240==0.0%, floor_refl in [225,252]",
            "pass": r2_pass,
        },
        "redline3_night_lamps_and_wall": {
            "lamp_core_p95_srgb": round(r3_lamp_p95, 2),
            "wall_soffit_median_srgb": round(r3_wall_med, 2),
            "target": "lamp_p95>=242, wall_med in [115,155]",
            "pass": r3_pass,
        },
        "redline4_night_window_reflection": {
            "glass_gt165_pct": round(r4_gt165_pct, 3),
            "glass_mean_srgb": round(r4_mean, 2),
            "door_silhouette_srgb": round(r4_door_mean, 2),
            "flanking_wall_refl_srgb": round(r4_wall_refl_mean, 2),
            "door_contrast_delta": round(r4_door_contrast, 2),
            "target": "gt165<1.5%, mean in [75,130], door_delta>=25",
            "pass": r4_pass,
        },
        "redline5_overlay_alignment_px": {
            **r5_edges,
            "target": "max_edge_err_px <= 4",
            "pass": r5_pass,
        },
        "redline6_cabinet_charcoal": {
            "day_median_srgb": round(r6_day_med, 2),
            "day_p90_srgb": round(r6_day_p90, 2),
            "night_median_srgb": round(r6_night_med, 2),
            "night_p90_srgb": round(r6_night_p90, 2),
            "target": "day/night median in [24,55], P90<=75",
            "pass": r6_pass,
        },
        "redline7_floor_grout_sharpness": {
            "night_grout_delta_y": round(r7_night_grout_dy, 2),
            "day_grout_delta_y": round(r7_day_grout_dy, 2),
            "min_grout_delta_y": round(r7_min_dy, 2),
            "target": "delta_y >= 12.0",
            "pass": r7_pass,
        },
        "redline8_fullframe_mae": {
            "day_mae": round(r8_day_mae, 2),
            "night_mae": round(r8_night_mae, 2),
            "target": "day_mae<=20.0, night_mae<=18.0",
            "pass": r8_pass,
        },
        "micro_wear": {
            "wall_plaster_micro_wear_pct": round(wall_wear_pct, 2),
            "cabinet_metal_micro_wear_pct": round(cab_wear_pct, 2),
            "pass": wear_pass,
        },
        "all_8_redlines_passed": bool(
            r1_pass and r2_pass and r3_pass and r4_pass and r5_pass and r6_pass and r7_pass and r8_pass and wear_pass
        ),
    }

    print("=== [Store1F 8-REDLINE PHOTOMETRIC & GEOMETRY AUDIT] ===")
    for k, v in metrics.items():
        if isinstance(v, dict):
            tag = "PASS" if v.get("pass") else "FAIL"
            print(f"  [{tag}] {k}: {json.dumps(v, ensure_ascii=False)}")
    print(f"  >>> ALL_8_REDLINES_PASSED = {metrics['all_8_redlines_passed']}")
    return metrics


def make_8group_forensic_sheet() -> Path:
    ref_day = REF_DIR / "00329.jpg"
    ref_night = REF_DIR / "00869.jpg"
    ren_day = RENDER_DIR / "gate2_store1f_day_00329.png"
    ren_night = RENDER_DIR / "gate2_store1f_night_00869.png"

    rows = [
        {
            "title": "1. 左侧楼梯底斜面吊顶(X_kink=10.22m 转 146cm 平顶) 与 镀铬圆管网架留白 [含顶梁+斜顶底沿硬参照]",
            "ref_path": ref_day, "ren_path": ren_day,
            "ref_box": (0.00, 0.00, 0.38, 0.62), "ren_box": (0.00, 0.00, 0.38, 0.62), "row_h": 340,
        },
        {
            "title": "2. 左镀铬网架顶编织筐+账册红罐 & 组合标签纸箱 + Merry Christmas 礼盒 [含斜顶+地面硬参照]",
            "ref_path": ref_day, "ren_path": ren_day,
            "ref_box": (0.00, 0.36, 0.34, 1.00), "ren_box": (0.00, 0.36, 0.34, 1.00), "row_h": 350,
        },
        {
            "title": "3. 正中双扇紫灰铝窗(顶24cm/底90cm) + 6度斜靠发泡板 + 浮き輪他纸箱(-44°) [含顶梁+地砖硬参照]",
            "ref_path": ref_day, "ren_path": ren_day,
            "ref_box": (0.26, 0.14, 0.68, 0.98), "ren_box": (0.26, 0.14, 0.68, 0.98), "row_h": 380,
        },
        {
            "title": "4. 右侧三跨冲孔角钢架 + 吹塑玫瑰粉水壶 + 镂空深靛蓝周转筐 + 暗橄榄箱 [含顶梁+立柱硬参照]",
            "ref_path": ref_day, "ren_path": ren_day,
            "ref_box": (0.61, 0.06, 0.94, 0.94), "ren_box": (0.61, 0.06, 0.94, 0.94), "row_h": 380,
        },
        {
            "title": "5. 右前景 5 抽深炭灰铁皮柜(Z=1.28m, #252732) 真4mm暗槽+黑弧拉手银卡座+菱格蓝盘 [含立柱+地边参照]",
            "ref_path": ref_day, "ren_path": ren_day,
            "ref_box": (0.76, 0.38, 1.00, 1.00), "ren_box": (0.76, 0.38, 1.00, 1.00), "row_h": 340,
        },
        {
            "title": "6. 48cm 冷灰釉面地砖锐利3mm砖缝 + 东窗倒影 + 紫银卷轴筒(薄荷青齿棱端盖) + 黑灰档案盒",
            "ref_path": ref_day, "ren_path": ren_day,
            "ref_box": (0.25, 0.56, 0.72, 1.00), "ren_box": (0.25, 0.56, 0.72, 1.00), "row_h": 320,
        },
        {
            "title": "7. 顶面双列格栅日光灯夜间纯自发光(P95>=242) + 东墙顶梁2cm凹槽交界线 [含天花顶+窗上沿参照]",
            "ref_path": ref_night, "ren_path": ren_night,
            "ref_box": (0.24, 0.00, 0.74, 0.36), "ren_box": (0.24, 0.00, 0.74, 0.36), "row_h": 320,
        },
        {
            "title": "8. 00869 夜间东窗 18.5% 微磨砂半透明反射西墙深紫炭入口门剪影(Δ>=25, 无窗外假亮房)",
            "ref_path": ref_night, "ren_path": ren_night,
            "ref_box": (0.27, 0.22, 0.64, 0.72), "ren_box": (0.27, 0.22, 0.64, 0.72), "row_h": 360,
        },
    ]

    W = 1840
    pad_x = 24
    col_gap = 28
    col_w = (W - 2 * pad_x - col_gap) // 2
    hdr_h = 40
    row_pad_y = 16
    f_title = _font(22, bold=True)
    f_hdr = _font(15, bold=True)

    total_h = 58 + row_pad_y + sum(hdr_h + r["row_h"] + row_pad_y for r in rows)
    canvas = Image.new("RGB", (W, total_h), (18, 22, 30))
    d = ImageDraw.Draw(canvas)
    d.rectangle([0, 0, W, 54], fill=(28, 36, 52))
    d.text((pad_x, 14), "Gate 2 门禁 ④ · 1F 副仓库 (store_1f / 00329 & 00869) — 8 组 1:1 微距尸检图（精修返工版）", fill=(255, 255, 255), font=f_title)

    y_cur = 58 + row_pad_y
    for r in rows:
        rh = r["row_h"]
        d.text((pad_x, y_cur + 8), f"【官方原画】{r['title']}", fill=(248, 224, 148), font=f_hdr)
        d.text((pad_x + col_w + col_gap, y_cur + 8), f"【Store 1F 精修】{r['title']}", fill=(138, 232, 255), font=f_hdr)

        c_ref = _fit_box(_crop_frac(Image.open(r["ref_path"]).convert("RGB"), r["ref_box"]), col_w, rh)
        c_ren = _fit_box(_crop_frac(Image.open(r["ren_path"]).convert("RGB"), r["ren_box"]), col_w, rh)

        canvas.paste(c_ref, (pad_x + (col_w - c_ref.width) // 2, y_cur + hdr_h + (rh - c_ref.height) // 2))
        canvas.paste(c_ren, (pad_x + col_w + col_gap + (col_w - c_ren.width) // 2, y_cur + hdr_h + (rh - c_ren.height) // 2))
        y_cur += hdr_h + rh + row_pad_y

    out_path = RENDER_DIR / "forensic_store1f_details.png"
    canvas.save(out_path, quality=96)
    print(f"[Store1F Forensic] Saved 8-group 1:1 forensic sheet -> {out_path} ({canvas.size[0]}x{canvas.size[1]})")
    return out_path


def main() -> None:
    make_overlay50_board(
        REF_DIR / "00329.jpg",
        RENDER_DIR / "gate2_store1f_day_00329.png",
        RENDER_DIR / "gate2_store1f_overlay50_00329.png",
        "Store 1F · 白天东窗逆光 (00329) 对拍与 50% 叠图校验 (AgX 0.0 EV)",
    )
    make_overlay50_board(
        REF_DIR / "00869.jpg",
        RENDER_DIR / "gate2_store1f_night_00869.png",
        RENDER_DIR / "gate2_store1f_overlay50_00869.png",
        "Store 1F · 夜间顶灯 + 窗玻璃 18.5% 倒映后门 (00869) 对拍与 50% 叠图校验 (AgX 0.0 EV)",
    )
    make_8group_forensic_sheet()
    photo = run_8_redline_photometric_audit()

    if REPORT_JSON.exists():
        rep = json.loads(REPORT_JSON.read_text(encoding="utf-8"))
    else:
        rep = {"summary": {}}
    rep["photometric_audit"] = photo
    rep["summary"]["all_8_redlines_passed"] = photo["all_8_redlines_passed"]
    rep["summary"]["day_mae"] = photo["redline8_fullframe_mae"]["day_mae"]
    rep["summary"]["night_mae"] = photo["redline8_fullframe_mae"]["night_mae"]
    rep["summary"]["all_gates_passed"] = bool(
        rep["summary"].get("geometry_audit_passed", False)
        and photo["all_8_redlines_passed"]
    )
    REPORT_JSON.write_text(json.dumps(rep, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[Store1F Audit Final] Updated {REPORT_JSON} -> ALL_GATES_PASSED={rep['summary']['all_gates_passed']}")


if __name__ == "__main__":
    main()
