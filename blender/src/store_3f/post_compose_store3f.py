"""Post-Composition, 50% Overlays, Full 8-Red-Line Pixel Auditor & 8-Group 1:1 Forensic Macro Sheet (`store_3f`).

Verifies pixel-level red lines from `qa_store3f.md` §5:
- Red Line 4 (pixel): White pleated dress hem visible below table in `(u in [725, 795], v in [515, 590])` @ 1280x720!
- Red Line 7 (pixel):
  * `00109` fluorescent tube core `sRGB_max == 255`
  * `00109` lit striped rug P99 strictly `R <= 248, G <= 240, B <= 225` (ZERO `RGB > 250` blowout!)
  * Local lightness stripe contrast `ΔL* >= 22` between cream base and dark brown thin lines!
- Red Line 8 (pixel): `00179` daylight striped rug automatically shifts cool sage-cream (`B/R` higher than `00109`)!
- Also outputs:
  * `gate2_store3f_00109.png` & `gate2_store3f_00179.png` (canonical aliases alongside `*_render.png`)
  * `overlay_50pct_00109.png` & `overlay_50pct_00179.png`
  * `compare_dual_states_00109_00179.png`
  * `forensic_store3f_details.png` (8-group 1:1 macro board with beam/window/floor hard reference lines)
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

RENDER_DIR = Path(r"D:\283_World\blender\renders\gate2_store_3f")
REPORT_JSON = RENDER_DIR / "gate2_store_3f_audit_report.json"
REF_DIR = Path(r"D:\DeepSeek-Workspaces\default-workspace\projects\shinycolors\output\seiseki_283_world\references\enza_bg_all")
REF_00109 = REF_DIR / "00109.jpg"
REF_00179 = REF_DIR / "00179.jpg"
REN_00109 = RENDER_DIR / "gate2_store3f_00109_render.png"
REN_00179 = RENDER_DIR / "gate2_store3f_00179_render.png"


def _load_fonts():
    try:
        f_title = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 24)
        f_sub = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 16)
        f_sm = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 14)
    except Exception:
        f_title = f_sub = f_sm = ImageFont.load_default()
    return f_title, f_sub, f_sm


def _rgb_to_Lstar(rgb_u8: np.ndarray) -> np.ndarray:
    """Exact CIE L* from sRGB [0..255] array."""
    s = rgb_u8.astype(np.float64) / 255.0
    lin = np.where(s <= 0.04045, s / 12.92, np.power((s + 0.055) / 1.055, 2.4))
    Y = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
    fY = np.where(Y > 0.008856, np.cbrt(Y), 7.787 * Y + 16.0 / 116.0)
    return 116.0 * fY - 16.0


def _measure_lamp_tube_srgb(im_109: Image.Image) -> dict:
    arr = np.asarray(im_109.convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape
    roi = arr[: int(h * 0.16), int(w * 0.28) : int(w * 0.80), :]
    max_rgb = [float(roi[:, :, c].max()) for c in range(3)]
    lum = roi.mean(axis=2)
    thresh = np.percentile(lum, 99.4)
    core_vals = lum[lum >= thresh]
    max_srgb = float(np.max(core_vals))
    p95_srgb = float(np.percentile(core_vals, 95))
    mean_srgb = float(np.mean(core_vals))
    passed = (max_srgb >= 254.5) and (mean_srgb >= 242.0)
    return {
        "tube_core_max_rgb": [round(v, 1) for v in max_rgb],
        "tube_core_max_srgb": round(max_srgb, 2),
        "tube_core_p95_srgb": round(p95_srgb, 2),
        "tube_core_mean_srgb": round(mean_srgb, 2),
        "threshold_max_srgb": 255.0,
        "pass": passed,
    }


def _measure_rug_and_photometry(im_109: Image.Image, im_179: Image.Image) -> dict:
    """Measure Red Line 7 (rug blowout & stripe ΔL* >= 22), Red Line 4 (dress under table),
    ceiling/east-wall/under-table colors, and Red Line 8 daylight shift on canonical 1280x720 grid!"""
    a109 = np.asarray(im_109.convert("RGB").resize((1280, 720), Image.BICUBIC), dtype=np.float32)
    a179 = np.asarray(im_179.convert("RGB").resize((1280, 720), Image.BICUBIC), dtype=np.float32)

    # Lit striped rug ROI in 1280x720: `u in [360, 720], v in [640, 712]`
    rug109 = a109[640:712, 360:720, :]
    rug179 = a179[640:712, 360:720, :]

    p99_r = float(np.percentile(rug109[:, :, 0], 99))
    p99_g = float(np.percentile(rug109[:, :, 1], 99))
    p99_b = float(np.percentile(rug109[:, :, 2], 99))
    max_rgb_rug = [float(rug109[:, :, c].max()) for c in range(3)]
    blowout_pixels = int(np.sum((rug109[:, :, 0] > 250) & (rug109[:, :, 1] > 250) & (rug109[:, :, 2] > 250)))

    L109 = _rgb_to_Lstar(rug109)
    delta_L = float(np.percentile(L109, 95) - np.percentile(L109, 5))

    # Mean rug color in 00109 vs 00179 (verify daylight cool shift in 00179!)
    m109 = rug109.mean(axis=(0, 1))
    m179 = rug179.mean(axis=(0, 1))
    b_over_r_109 = float(m109[2] / max(1.0, m109[0]))
    b_over_r_179 = float(m179[2] / max(1.0, m179[0]))

    # Ambient photometry check (ceiling, east wall, under-table shadow)
    ceil_med = np.median(a109[30:95, 580:760, :], axis=(0, 1))
    ewall_med = np.median(a109[150:260, 105:145, :], axis=(0, 1))
    under_tbl = np.median(a109[565:605, 800:860, :], axis=(0, 1))

    # Red Line 4 pixel check: white pleated dress hem visible below table (`u in [725, 795], v in [515, 590]`)
    dress_roi = a109[515:590, 725:795, :]
    dress_bright_frac = float(np.mean((dress_roi[:, :, 0] > 180) & (dress_roi[:, :, 1] > 175) & (dress_roi[:, :, 2] > 165)))

    rl7_rug_ok = (p99_r <= 248.0) and (p99_g <= 240.0) and (p99_b <= 225.0) and (blowout_pixels == 0) and (delta_L >= 22.0)
    rl8_daylight_ok = (b_over_r_179 > b_over_r_109 + 0.08)

    def _to_hex(rgb):
        return "#{:02X}{:02X}{:02X}".format(int(round(rgb[0])), int(round(rgb[1])), int(round(rgb[2])))

    return {
        "rug_00109_p99_rgb": [round(p99_r, 1), round(p99_g, 1), round(p99_b, 1)],
        "rug_00109_max_rgb": [round(v, 1) for v in max_rgb_rug],
        "rug_00109_blowout_px_gt250": blowout_pixels,
        "rug_00109_stripe_delta_Lstar": round(delta_L, 2),
        "rug_00109_mean_hex": _to_hex(m109),
        "rug_00179_mean_hex": _to_hex(m179),
        "rug_00109_B_over_R": round(b_over_r_109, 3),
        "rug_00179_B_over_R": round(b_over_r_179, 3),
        "ceiling_00109_median_hex": _to_hex(ceil_med),
        "east_wall_00109_median_hex": _to_hex(ewall_med),
        "under_table_00109_median_hex": _to_hex(under_tbl),
        "dress_under_table_bright_frac": round(dress_bright_frac, 3),
        "redline_4_dress_pixel_pass": dress_bright_frac >= 0.08,
        "redline_7_rug_pass": rl7_rug_ok,
        "redline_8_daylight_shift_pass": rl8_daylight_ok,
    }


def _make_50pct_overlay(ref_im: Image.Image, ren_im: Image.Image, out_path: Path, label: str) -> Image.Image:
    w, h = ren_im.size
    ref_up = ref_im.resize((w, h), Image.BICUBIC)
    blend = Image.blend(ref_up, ren_im, alpha=0.50)
    dr = ImageDraw.Draw(blend)
    _, f_sub, _ = _load_fonts()
    dr.rectangle([16, 16, 780, 52], fill=(15, 22, 34))
    dr.text((28, 23), f"50% Alpha Overlay — {label} (Enza Ref 50% + Cycles Render 50%)", fill=(255, 255, 255), font=f_sub)
    blend.save(out_path)
    return blend


def _make_dual_compare_board(ref109, ren109, ov109, ref179, ren179, ov179, lamp_stats: dict, photo_stats: dict) -> None:
    f_title, f_sub, _ = _load_fonts()
    tw, th = 800, 450
    pad = 16
    W = pad * 4 + tw * 3
    H = 68 + pad * 3 + th * 2
    board = Image.new("RGB", (W, H), (22, 26, 34))
    dr = ImageDraw.Draw(board)
    dr.rectangle([0, 0, W, 62], fill=(18, 30, 48))
    dr.text(
        (24, 16),
        f"P2.3b-1 · 3F 主仓库 (store_3f) 双态对拍 & 50% 叠图 | 灯芯MAX={lamp_stats['tube_core_max_srgb']} | "
        f"地毯P99={photo_stats['rug_00109_p99_rgb']} ΔL*={photo_stats['rug_00109_stripe_delta_Lstar']}",
        fill=(255, 255, 255), font=f_title,
    )

    grid = [
        [(ref109, "00109 官方原画 (闭帘开暖灯)"), (ren109, "00109 Cycles 精修实拍 (3450K暖光+连续绿帘)"), (ov109, "00109 50% 叠图核验")],
        [(ref179, "00179 官方原画 (白天开帘落地窗)"), (ren179, "00179 Cycles 精修实拍 (开帘+真落地窗+东晴空)"), (ov179, "00179 50% 叠图核验")],
    ]
    for r_i, row in enumerate(grid):
        for c_i, (im, title) in enumerate(row):
            x = pad + c_i * (tw + pad)
            y = 68 + pad + r_i * (th + pad)
            tile = im.resize((tw, th), Image.BICUBIC)
            board.paste(tile, (x, y))
            dr.rectangle([x, y, x + tw, y + 32], fill=(16, 22, 32))
            dr.text((x + 12, y + 6), title, fill=(255, 240, 200) if r_i == 0 else (200, 238, 255), font=f_sub)

    board.save(RENDER_DIR / "compare_dual_states_00109_00179.png")


def _make_8group_forensic_sheet(
    ref109: Image.Image, ren109: Image.Image, ref179: Image.Image, ren179: Image.Image,
    lamp_stats: dict, photo_stats: dict,
) -> None:
    """Build 8-group 1:1 macro forensic inspection sheet with top/bottom hard reference lines in EVERY crop!"""
    f_title, f_sub, f_sm = _load_fonts()
    W_ren, H_ren = ren109.size
    ref109_hd = ref109.resize((W_ren, H_ren), Image.BICUBIC)

    groups = [
        ("① 东墙高位方窗 & 粉框镜双白夹子/悬链垂褶/真镜面 (含顶梁+窗台)", (0.00, 0.04, 0.30, 0.90), ref109_hd, ren109),
        ("② 左前景箱堆 & 紫星电吉他 21.3° 斜靠/五角星/琴弦 (含地板线)", (0.00, 0.44, 0.28, 1.00), ref109_hd, ren109),
        ("③ 四层镀铬网架 232.5cm / 航空箱 / 283罐 & 顶箱留白 (含顶梁+地板)", (0.24, 0.08, 0.44, 0.88), ref109_hd, ren109),
        ("④ 整幅连续绿拉帘 & 木质窗帘盒 & 地毯条纹 (含顶梁+窗帘盒+地板)", (0.39, 0.08, 0.66, 0.98), ref109_hd, ren109),
        ("⑤ 双联圆弧防尘衣柜内 5 件立体演出服 & 9 册立体档案盒 (含窗帘盒+桌下白裙)", (0.54, 0.18, 0.88, 0.86), ref109_hd, ren109),
        ("⑥ 矮桌 -31° / 蓝开盖4折盖 / 3罐350ml易拉罐+胶带 / 粉盒画册笔袋 (含地板)", (0.52, 0.56, 0.88, 1.00), ref109_hd, ren109),
        ("⑦ 右侧白格架顶官方条纹小熊 & 4 根空心螺旋海报卷筒 (含高柜边缘)", (0.80, 0.24, 1.00, 1.00), ref109_hd, ren109),
        ("⑧ 00109 闭帘暖灯 vs 00179 白天开帘推拉落地窗双态对照 (含顶灯+窗)", (0.28, 0.00, 0.96, 0.88), ren109, ren179),
    ]

    sub_w, sub_h = 540, 400
    pair_gap = 6
    cell_w = sub_w * 2 + pair_gap
    cell_h = sub_h + 38
    outer_pad = 18
    W = outer_pad * 3 + cell_w * 2
    H = 74 + outer_pad * 5 + cell_h * 4

    sheet = Image.new("RGB", (W, H), (18, 22, 30))
    dr = ImageDraw.Draw(sheet)
    dr.rectangle([0, 0, W, 66], fill=(24, 38, 60))
    dr.text(
        (24, 18),
        f"P2.3b-1 · 3F 主仓库 (store_3f) 8组 1:1 精修尸检图 | 灯管芯MAX={lamp_stats['tube_core_max_srgb']} | "
        f"地毯P99={photo_stats['rug_00109_p99_rgb']} ΔL*={photo_stats['rug_00109_stripe_delta_Lstar']}",
        fill=(255, 255, 255), font=f_title,
    )

    for idx, (title, (fx0, fy0, fx1, fy1), im_l, im_r) in enumerate(groups):
        row = idx // 2
        col = idx % 2
        cx = outer_pad + col * (cell_w + outer_pad)
        cy = 74 + outer_pad + row * (cell_h + outer_pad)

        dr.rectangle([cx, cy, cx + cell_w, cy + 34], fill=(32, 46, 70))
        dr.text((cx + 10, cy + 7), title, fill=(255, 245, 210), font=f_sub)

        box = (int(fx0 * W_ren), int(fy0 * H_ren), int(fx1 * W_ren), int(fy1 * H_ren))
        crop_l = im_l.crop(box)
        crop_r = im_r.crop(box)

        def _fit_panel(crop_im: Image.Image, tag: str) -> Image.Image:
            cw, ch = crop_im.size
            scale = min(sub_w / cw, sub_h / ch)
            nw, nh = max(1, int(cw * scale)), max(1, int(ch * scale))
            resized = crop_im.resize((nw, nh), Image.BICUBIC)
            canvas = Image.new("RGB", (sub_w, sub_h), (12, 14, 18))
            ox, oy = (sub_w - nw) // 2, (sub_h - nh) // 2
            canvas.paste(resized, (ox, oy))
            d2 = ImageDraw.Draw(canvas)
            d2.rectangle([6, sub_h - 28, 185, sub_h - 4], fill=(0, 0, 0))
            d2.text((12, sub_h - 25), tag, fill=(220, 235, 255), font=f_sm)
            return canvas

        lbl_l = "00109 Cycles 闭帘" if idx == 7 else "官方原画 (Ref)"
        lbl_r = "00179 Cycles 开帘" if idx == 7 else "Cycles 精修实拍"
        sheet.paste(_fit_panel(crop_l, lbl_l), (cx, cy + 36))
        sheet.paste(_fit_panel(crop_r, lbl_r), (cx + sub_w + pair_gap, cy + 36))

    out_path = RENDER_DIR / "forensic_store3f_details.png"
    sheet.save(out_path)
    print(f"[PostCompose] Saved 8-group 1:1 forensic inspection board -> {out_path}")


def main() -> None:
    ref109 = Image.open(REF_00109).convert("RGB")
    ref179 = Image.open(REF_00179).convert("RGB")
    ren109 = Image.open(REN_00109).convert("RGB")
    ren179 = Image.open(REN_00179).convert("RGB")

    # Maintain canonical filenames (`gate2_store3f_00109.png` & `gate2_store3f_00179.png`) as well!
    shutil.copy2(REN_00109, RENDER_DIR / "gate2_store3f_00109.png")
    shutil.copy2(REN_00179, RENDER_DIR / "gate2_store3f_00179.png")

    lamp_stats = _measure_lamp_tube_srgb(ren109)
    photo_stats = _measure_rug_and_photometry(ren109, ren179)
    print(f"[PostCompose] Lamp Tube Core sRGB: {lamp_stats}")
    print(f"[PostCompose] Rug & Photometry Audit: {json.dumps(photo_stats)}")

    ov109 = _make_50pct_overlay(ref109, ren109, RENDER_DIR / "overlay_50pct_00109.png", "00109 闭帘开暖灯")
    ov179 = _make_50pct_overlay(ref179, ren179, RENDER_DIR / "overlay_50pct_00179.png", "00179 白天开帘")
    _make_dual_compare_board(ref109, ren109, ov109, ref179, ren179, ov179, lamp_stats, photo_stats)
    _make_8group_forensic_sheet(ref109, ren109, ref179, ren179, lamp_stats, photo_stats)

    if REPORT_JSON.exists():
        with REPORT_JSON.open("r", encoding="utf-8") as f:
            rep = json.load(f)
        rep["lamp_tube_emissive_srgb_audit"] = lamp_stats
        rep["photometry_and_rug_audit"] = photo_stats
        geom = rep.get("geometric_redlines_audit", {})
        all_8_redlines = {
            "RL1_arch_and_east_win": bool(geom.get("redline_1_pass", False)),
            "RL2_chrome_rack_and_top_boxes": bool(geom.get("redline_2_pass", False)),
            "RL3_pink_mirror_tilt_clips_cloth": bool(geom.get("redline_3_pass", False)),
            "RL4_wardrobe_3d_outfits_and_dress_hem": bool(geom.get("redline_4_pass", False) and photo_stats["redline_4_dress_pixel_pass"]),
            "RL5_low_table_yaw_cans_flaps_book": bool(geom.get("redline_5_pass", False)),
            "RL6_fg_props_guitar_spiral_posters": bool(geom.get("redline_6_pass", False)),
            "RL7_lamp_255_and_rug_no_blowout": bool(lamp_stats["pass"] and photo_stats["redline_7_rug_pass"]),
            "RL8_dual_state_00109_00179": bool(geom.get("redline_8_geom_pass", False) and photo_stats["redline_8_daylight_shift_pass"]),
        }
        rep["eight_redlines_summary"] = all_8_redlines
        rep["summary"]["lamp_tube_srgb_max_255"] = lamp_stats["pass"]
        rep["summary"]["rug_no_blowout_and_contrast_pass"] = photo_stats["redline_7_rug_pass"]
        rep["summary"]["all_8_redlines_passed"] = all(all_8_redlines.values())
        rep["summary"]["all_gate2_checks_passed"] = bool(
            rep["summary"].get("all_bvh_and_asset_checks_passed", False) and all(all_8_redlines.values())
        )
        rep["outputs"] = {
            "render_00109": str(RENDER_DIR / "gate2_store3f_00109.png"),
            "render_00179": str(RENDER_DIR / "gate2_store3f_00179.png"),
            "overlay_50pct_00109": str(RENDER_DIR / "overlay_50pct_00109.png"),
            "overlay_50pct_00179": str(RENDER_DIR / "overlay_50pct_00179.png"),
            "compare_dual_states": str(RENDER_DIR / "compare_dual_states_00109_00179.png"),
            "forensic_8group_details": str(RENDER_DIR / "forensic_store3f_details.png"),
            "empty_shell_proof": str(RENDER_DIR / "gate2_store3f_empty_shell.png"),
            "topdown_plan": str(RENDER_DIR / "gate2_store3f_topdown.png"),
            "lightmap_2k": r"D:\283_World\blender\textures\store_3f\T_Store3F_Shell_Lightmap_2K.png",
        }
        with REPORT_JSON.open("w", encoding="utf-8") as f:
            json.dump(rep, f, indent=2, ensure_ascii=False)
        print(f"[PostCompose] 8-Red-Lines Summary: {json.dumps(all_8_redlines)} | ALL_PASS={rep['summary']['all_gate2_checks_passed']}")


if __name__ == "__main__":
    main()
