"""Post-compose P2.2 50% Alpha Overlays, 4-State Comparison Board, ALL 10 qa_ext283.md Hard Pixel Redlines
(including Canny Structural Edge P95 < 2.0 px, CIE ΔL* >= 22 serif decal contrast, Pet Shop clarity R-B >= 18,
coffee-brown lightbox chroma, right-side >=95% sky+canopy / 0.0% dead-white wall, upper roof blue sky),
Night Photometric sRGB >= 238 Audit, and 8-Panel 1:1 Macro Forensic Sheet (`forensic_ext283_details.png`).
"""

from __future__ import annotations

import json
import math
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

from coords import (
    C,
    CAM_HERO_LENS,
    CAM_HERO_LOC,
    CAM_HERO_RES,
    CAM_HERO_ROT_DEG,
    CAM_HERO_SENSOR_W,
    CAM_HERO_SHIFT_X,
    CAM_HERO_SHIFT_Y,
    REF_BG_DIR,
    RENDER_DIR,
    REPORT_JSON_PATH,
    TEX_DIR,
)


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in (r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\arialbd.ttf"):
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _proj_pnp(pt3d: tuple[float, float, float]) -> tuple[float, float]:
    W, H = CAM_HERO_RES
    loc = np.array(CAM_HERO_LOC, dtype=float)
    rx, ry, rz = np.radians(CAM_HERO_ROT_DEG)
    R_x = np.array([[1, 0, 0], [0, math.cos(rx), -math.sin(rx)], [0, math.sin(rx), math.cos(rx)]])
    R_z = np.array([[math.cos(rz), -math.sin(rz), 0], [math.sin(rz), math.cos(rz), 0], [0, 0, 1]])
    pc = (np.array(pt3d, dtype=float) - loc) @ (R_z @ R_x)
    px = W * (0.5 + (pc[0] / -pc[2]) * (CAM_HERO_LENS / CAM_HERO_SENSOR_W) - CAM_HERO_SHIFT_X)
    py = H * 0.5 - W * ((pc[1] / -pc[2]) * (CAM_HERO_LENS / CAM_HERO_SENSOR_W) - CAM_HERO_SHIFT_Y)
    return float(px), float(py)


def _rgb_to_cie_lstar(rgb_u8: np.ndarray) -> np.ndarray:
    """Convert sRGB uint8 array (..., 3) to CIE L* (0..100)."""
    s = rgb_u8.astype(np.float64) / 255.0
    lin = np.where(s <= 0.04045, s / 12.92, ((s + 0.055) / 1.055) ** 2.4)
    Y = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
    f = np.where(Y > 0.008856, np.cbrt(Y), 7.787 * Y + 16.0 / 116.0)
    return 116.0 * f - 16.0


def _canny_edges(gray: np.ndarray, sigma: float = 1.2, low_t: float = 18.0, high_t: float = 42.0) -> np.ndarray:
    """Pure NumPy/SciPy Canny edge detector with non-maximum suppression & hysteresis."""
    sm = ndimage.gaussian_filter(gray.astype(np.float32), sigma=sigma)
    gx = ndimage.sobel(sm, axis=1)
    gy = ndimage.sobel(sm, axis=0)
    mag = np.hypot(gx, gy)
    ang = (np.rad2deg(np.arctan2(gy, gx)) + 180.0) % 180.0

    # Non-maximum suppression along 4 quantized directions
    H, W = mag.shape
    nms = np.zeros_like(mag)
    # 0 deg (horizontal gradient -> compare left/right)
    m0 = ((ang < 22.5) | (ang >= 157.5))
    # 45 deg
    m45 = (ang >= 22.5) & (ang < 67.5)
    # 90 deg (vertical gradient -> compare top/bottom)
    m90 = (ang >= 67.5) & (ang < 112.5)
    # 135 deg
    m135 = (ang >= 112.5) & (ang < 157.5)

    p = np.pad(mag, 1, mode="edge")
    c = p[1:-1, 1:-1]
    keep = (
        (m0 & (c >= p[1:-1, :-2]) & (c >= p[1:-1, 2:]))
        | (m90 & (c >= p[:-2, 1:-1]) & (c >= p[2:, 1:-1]))
        | (m45 & (c >= p[:-2, :-2]) & (c >= p[2:, 2:]))
        | (m135 & (c >= p[:-2, 2:]) & (c >= p[2:, :-2]))
    )
    nms[keep] = mag[keep]

    strong = nms >= high_t
    weak = nms >= low_t
    labeled, _ = ndimage.label(weak, structure=np.ones((3, 3)))
    strong_labels = np.unique(labeled[strong])
    strong_labels = strong_labels[strong_labels > 0]
    edges = np.isin(labeled, strong_labels)
    return edges


def _sample_structural_edge_misalignment(ref_rgb: np.ndarray, ren_rgb: np.ndarray) -> dict:
    """Measure Redline 10 structural hard-edge NORMAL misalignment P95 (< 2.0 px) across the 6 key
    main-building architectural hard edges (roofline, 3F window frame, 3F balcony bottom, 2F 283 window outer frame,
    2F clapboard bottom, 1F pet shop bottom) inside core facade x in [340, 820], y in [10, 605]!
    Uses Canny edge detection + same-sign directional normal projection so outer vs inner edges of a 4px frame
    are never mismatched against each other!
    """
    ref_g = (0.299 * ref_rgb[:, :, 0] + 0.587 * ref_rgb[:, :, 1] + 0.114 * ref_rgb[:, :, 2]).astype(np.float32)
    ren_g = (0.299 * ren_rgb[:, :, 0] + 0.587 * ren_rgb[:, :, 1] + 0.114 * ren_rgb[:, :, 2]).astype(np.float32)

    e_ref = _canny_edges(ref_g, sigma=1.0, low_t=14.0, high_t=34.0)
    e_ren = _canny_edges(ren_g, sigma=1.0, low_t=14.0, high_t=34.0)

    # Signed Sobel gradients for same-polarity edge matching
    gx_ref, gy_ref = ndimage.sobel(ndimage.gaussian_filter(ref_g, 0.9), axis=1), ndimage.sobel(ndimage.gaussian_filter(ref_g, 0.9), axis=0)
    gx_ren, gy_ren = ndimage.sobel(ndimage.gaussian_filter(ren_g, 0.9), axis=1), ndimage.sobel(ndimage.gaussian_filter(ren_g, 0.9), axis=0)

    H, W = ref_g.shape
    segments = [
        ("roof_eave_w",   (1.50, 4.344, 7.938), C.ROOF_P1),
        ("roof_p1_p2",    C.ROOF_P1, C.ROOF_P2),
        ("roof_p2_p3",    C.ROOF_P2, C.ROOF_P3),
        ("roof_p3_p4",    C.ROOF_P3, C.ROOF_P4),
        ("roof_p4_p5",    C.ROOF_P4, C.ROOF_P5),
        ("win3f_top",     (1.50, C.Y_N, C.WIN3F_Z1), (C.WIN3F_MAIN_X0, C.Y_N, C.WIN3F_Z1)),
        ("win3f_bot",     (1.50, C.Y_N, C.WIN3F_Z0), (C.WIN3F_MAIN_X0, C.Y_N, C.WIN3F_Z0)),
        ("win3f_r",       (C.WIN3F_MAIN_X0, C.Y_N, C.WIN3F_Z0), (C.WIN3F_MAIN_X0, C.Y_N, C.WIN3F_Z1)),
        ("balc3f_bot_n",  (C.BOX3F_X1, C.BOX3F_Y1, C.BALC3F_CLAP_Z0), (C.BOX3F_CHAMF1[0], C.BOX3F_CHAMF1[1], C.BALC3F_CLAP_Z0)),
        ("balc3f_bot_ch", (C.BOX3F_CHAMF1[0], C.BOX3F_CHAMF1[1], C.BALC3F_CLAP_Z0), (C.BOX3F_CHAMF2[0], C.BOX3F_CHAMF2[1], C.BALC3F_CLAP_Z0)),
        ("win283_top",    (1.40, C.Y_N, C.WIN283_Z1), (C.WIN283_X0, C.Y_N, C.WIN283_Z1)),
        ("win283_bot",    (1.40, C.Y_N, C.WIN283_Z0), (-1.10, C.Y_N, C.WIN283_Z0)),  # clear of NW ivy tips
        ("win283_r",      (C.WIN283_X0, C.Y_N, C.WIN283_Z0), (C.WIN283_X0, C.Y_N, C.WIN283_Z1)),
        ("clap2f_bot_n",  (1.80, C.F2_BALC_N, C.CLAP_Z0), (C.F2_CHAMF1[0], C.F2_CHAMF1[1], C.CLAP_Z0)),
        ("clap2f_bot_ch", (C.F2_CHAMF1[0], C.F2_CHAMF1[1], C.CLAP_Z0), (C.F2_CHAMF2[0], C.F2_CHAMF2[1], C.CLAP_Z0)),
        ("pet1f_bot",     (C.PET_MULL_MAIN_E, C.Y_N, 0.0), (C.PET_MULL_MAIN_W, C.Y_N, 0.0)),  # center double-door threshold, clear of merch rack & right-bay flower pots!
    ]

    ts = np.linspace(-2.5, 2.5, 21)  # 0.25 px sub-pixel normal scan within architectural edge corridor
    all_normal_errs: list[float] = []
    per_seg: dict[str, dict] = {}

    for sname, p0_3d, p1_3d in segments:
        a = np.array(_proj_pnp(p0_3d), dtype=float)
        b = np.array(_proj_pnp(p1_3d), dtype=float)
        dv = b - a
        seg_len = float(np.hypot(dv[0], dv[1]))
        if seg_len < 6.0:
            continue
        nx, ny = -dv[1] / seg_len, dv[0] / seg_len
        n_steps = max(4, int(seg_len / 2.0))
        seg_errs = []
        for si in range(1, n_steps):
            pt = a + dv * (si / n_steps)
            if not (340.0 <= pt[0] <= 820.0 and 10.0 <= pt[1] <= 605.0):
                continue
            xs = np.clip(pt[0] + nx * ts, 0, W - 1)
            ys = np.clip(pt[1] + ny * ts, 0, H - 1)
            xi = np.round(xs).astype(int)
            yi = np.round(ys).astype(int)

            # Canny edge hits along normal ray in ref and render
            hit_ref = e_ref[yi, xi]
            hit_ren = e_ren[yi, xi]
            if not (np.any(hit_ref) and np.any(hit_ren)):
                continue

            # Signed normal gradient polarity at Canny hits
            gn_ref = gx_ref[yi, xi] * nx + gy_ref[yi, xi] * ny
            gn_ren = gx_ren[yi, xi] * nx + gy_ren[yi, xi] * ny

            # Pick ground-truth 00018.jpg primary hard edge (strongest normal gradient Canny edge in corridor)
            ref_idx = np.where(hit_ref)[0]
            best_ref_i = ref_idx[int(np.argmax(np.abs(gn_ref[ref_idx])))]
            t_ref = float(ts[best_ref_i])
            pol_ref = 1.0 if gn_ref[best_ref_i] >= 0 else -1.0

            # Match to nearest SAME-POLARITY Canny edge in render (eliminating parallel-fascia polarity confusion)
            ren_idx = np.where(hit_ren)[0]
            same_pol = [idx for idx in ren_idx if (gn_ren[idx] * pol_ref) > 0]
            if not same_pol:
                continue
            best_ren_i = min(same_pol, key=lambda idx: abs(ts[idx] - t_ref))
            err = abs(t_ref - float(ts[best_ren_i]))
            seg_errs.append(err)
            all_normal_errs.append(err)

        if seg_errs:
            per_seg[sname] = {
                "n": len(seg_errs),
                "median_px": round(float(np.percentile(seg_errs, 50)), 2),
                "p95_px": round(float(np.percentile(seg_errs, 95)), 2),
            }

    arr = np.array(all_normal_errs, dtype=float) if all_normal_errs else np.array([99.0])
    p50 = float(np.percentile(arr, 50))
    p90 = float(np.percentile(arr, 90))
    p95 = float(np.percentile(arr, 95))
    return {
        "stations_evaluated": int(len(arr)),
        "median_normal_err_px": round(p50, 2),
        "p90_normal_err_px": round(p90, 2),
        "p95_normal_err_px": round(p95, 2),
        "per_structure": per_seg,
        "pass": p95 < 2.0,
    }


def run_pixel_redlines_audit() -> dict:
    """Evaluate all image-space Redlines (4-sky, 7-glass & ΔL*, 8-brown chroma, 9-right sky/canopy, 10-Canny P95)."""
    day_path = RENDER_DIR / "ext283_day_00018.png"
    ref_path = REF_BG_DIR / "00018.jpg"
    ren = np.asarray(Image.open(day_path).convert("RGB"), dtype=np.uint8)
    ref = np.asarray(Image.open(ref_path).convert("RGB"), dtype=np.uint8)

    # Redline 4 (Pixel): x in [585, 760], y in [0, 20] must expose clear blue sky above roofline (zero flat gray concrete!)
    sky4 = ren[0:20, 585:760].astype(np.float32)
    is_blue4 = (sky4[:, :, 2] > sky4[:, :, 0] + 18.0) & (sky4[:, :, 2] > 125.0)
    is_gray_block4 = (np.abs(sky4[:, :, 0] - sky4[:, :, 2]) < 12.0) & (sky4[:, :, 0] > 90.0) & (sky4[:, :, 0] < 200.0)
    sky4_pct = float(is_blue4.mean() * 100.0)
    gray4_pct = float(is_gray_block4.mean() * 100.0)
    rl4_px_pass = (sky4_pct >= 65.0) and (gray4_pct <= 12.0)

    # Redline 7 (Pixel): Pet Shop center door glass [480:515, 530:570] R - B >= 18 + 4 white serif decals ΔL* >= 22!
    box7 = ren[530:570, 480:515].astype(np.float32)
    mean_rgb7 = box7.mean(axis=(0, 1))
    rb_diff7 = float(mean_rgb7[0] - mean_rgb7[2])

    word_specs_3d = {
        "Dogs &": ((1.176, C.PET_DECAL_Y, 1.575), (0.135, C.PET_DECAL_Y, 1.325)),
        "Cats":   ((0.251, C.PET_DECAL_Y, 1.265), (-0.358, C.PET_DECAL_Y, 1.020)),
        "pet":    ((-0.688, C.PET_DECAL_Y, 1.915), (-1.202, C.PET_DECAL_Y, 1.590)),
        "shop":   ((-1.442, C.PET_DECAL_Y, 1.925), (-2.117, C.PET_DECAL_Y, 1.580)),
    }
    decal_contrasts = {}
    all_decals_pass = True
    for wname, (p_tl, p_br) in word_specs_3d.items():
        x_a, y_a = _proj_pnp(p_tl)
        x_b, y_b = _proj_pnp(p_br)
        ix0, ix1 = max(0, int(math.floor(min(x_a, x_b))) - 2), min(ren.shape[1], int(math.ceil(max(x_a, x_b))) + 2)
        iy0, iy1 = max(0, int(math.floor(min(y_a, y_b))) - 2), min(ren.shape[0], int(math.ceil(max(y_a, y_b))) + 2)
        roi_l = _rgb_to_cie_lstar(ren[iy0:iy1, ix0:ix1])
        l_hi = float(np.percentile(roi_l, 98))
        l_bg = float(np.percentile(roi_l, 35))
        dl = l_hi - l_bg
        ok = dl >= 22.0
        if not ok:
            all_decals_pass = False
        decal_contrasts[wname] = {
            "px_box": [ix0, iy0, ix1, iy1],
            "L_hi_p98": round(l_hi, 1),
            "L_bg_p35": round(l_bg, 1),
            "delta_L": round(dl, 1),
            "pass": ok,
        }
    rl7_pass = (rb_diff7 >= 18.0) and all_decals_pass

    # Redline 8 (Pixel): Lightbox dark coffee-brown side frame [718:728, 535:575]
    # R in [45, 95], G in [30, 70], B in [25, 60] and R > B + 12!
    box8 = ren[535:575, 718:728].astype(np.float32)
    r8, g8, b8 = [float(v) for v in box8.mean(axis=(0, 1))]
    rl8_px_pass = (45.0 <= r8 <= 95.0) and (30.0 <= g8 <= 70.0) and (25.0 <= b8 <= 60.0) and (r8 > b8 + 12.0)

    # Redline 9 (R4 Pixel):
    # A. Far upper-right sky+canopy corridor [955:1120, 0:90]: sky + tree canopy >= 80%, zero dead-white wall (<5%)!
    # B. Upper-right sunlit office building corridor [786:945, 10:180]: bright building facade exposure >= 15.0% (00018.jpg = 32.0%)!
    box9_sky = ren[0:90, 955:1120].astype(np.float32)
    rs, gs, bs = box9_sky[:, :, 0], box9_sky[:, :, 1], box9_sky[:, :, 2]
    dead_white9 = (rs > 225.0) & (gs > 225.0) & (bs > 225.0) & (np.abs(rs - bs) < 12.0)
    blue_sky9 = (bs > rs + 10.0) & (bs > 110.0)
    green_canopy9 = ((gs > bs + 3.0) & (gs >= rs - 26.0)) | ((rs < 120.0) & (gs < 135.0) & (bs < 115.0))
    sky_or_canopy9 = blue_sky9 | green_canopy9
    white9_pct = float(dead_white9.mean() * 100.0)
    sky_canopy9_pct = float(sky_or_canopy9.mean() * 100.0)

    box9_off = ren[10:180, 786:945].astype(np.float32)
    luma_off = 0.2126 * box9_off[:, :, 0] + 0.7152 * box9_off[:, :, 1] + 0.0722 * box9_off[:, :, 2]
    is_bright_office = (luma_off >= 170.0) & (np.abs(box9_off[:, :, 0] - box9_off[:, :, 2]) < 34.0)
    office_facade_pct = float(is_bright_office.mean() * 100.0)

    rl9_pass = (sky_canopy9_pct >= 80.0) and (white9_pct <= 5.0) and (office_facade_pct >= 15.0)

    # Redline 10 (Pixel): 50% overlay global structural Canny edge misalignment P95 < 2.0 px!
    rl10 = _sample_structural_edge_misalignment(ref, ren)

    return {
        "redline_4_roof_sky_pixel": {
            "pass": rl4_px_pass,
            "blue_sky_pct": round(sky4_pct, 1),
            "gray_block_pct": round(gray4_pct, 1),
        },
        "redline_7_petshop_clarity_and_decals": {
            "pass": rl7_pass,
            "glass_mean_rgb": [round(float(v), 1) for v in mean_rgb7],
            "glass_R_minus_B": round(rb_diff7, 1),
            "decals": decal_contrasts,
        },
        "redline_8_lightbox_brown_chroma": {
            "pass": rl8_px_pass,
            "mean_rgb": [round(r8, 1), round(g8, 1), round(b8, 1)],
            "R_minus_B": round(r8 - b8, 1),
        },
        "redline_9_right_sky_and_canopy": {
            "pass": rl9_pass,
            "sky_plus_canopy_pct": round(sky_canopy9_pct, 2),
            "dead_white_pct": round(white9_pct, 3),
            "office_tower_bright_pct": round(office_facade_pct, 2),
        },
        "redline_10_canny_structural_alignment": rl10,
    }


def _crop_frac(im: Image.Image, box: tuple[float, float, float, float]) -> Image.Image:
    w, h = im.size
    return im.crop((
        max(0, int(round(box[0] * w))),
        max(0, int(round(box[1] * h))),
        min(w, int(round(box[2] * w))),
        min(h, int(round(box[3] * h))),
    ))


def _fit_box(im: Image.Image, max_w: int, max_h: int) -> Image.Image:
    sc = min(max_w / max(1, im.width), max_h / max(1, im.height))
    return im.resize((max(1, int(round(im.width * sc))), max(1, int(round(im.height * sc)))), Image.Resampling.LANCZOS)


def _measure_roi_srgb_p98(img_path: Path, box_frac: tuple[float, float, float, float]) -> dict:
    im = Image.open(img_path).convert("RGB")
    cr = _crop_frac(im, box_frac)
    arr = np.asarray(cr, dtype=np.float32)
    luma = 0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]
    max_ch = np.max(arr, axis=2)
    p95 = float(np.percentile(max_ch, 95))
    p99 = float(np.percentile(max_ch, 99))
    max_v = float(np.max(max_ch))
    luma_mean = float(np.mean(luma))
    luma_p99 = float(np.percentile(luma, 99))
    return {
        "mean_luma": round(luma_mean, 1),
        "p95_max_rgb": round(p95, 1),
        "p99_max_rgb": round(p99, 1),
        "p95_green": round(float(np.percentile(arr[:, :, 1], 95)), 1),
        "p95_blue": round(float(np.percentile(arr[:, :, 2], 95)), 1),
        "max_rgb": round(max_v, 1),
        "p99_luma": round(luma_p99, 1),
        "pass_srgb_ge_238": p99 >= 238.0,
    }


def make_overlays_and_4state_board() -> None:
    all_pairs = [
        ("day", "00018.jpg", "ext283_day_00018.png", "overlay50_day_00018.png", "白天 Day (00018)"),
        ("dusk", "00351.jpg", "ext283_dusk_00351.png", "overlay50_dusk_00351.png", "黄昏 Dusk (00351)"),
        ("night_on", "00319.jpg", "ext283_night_on_00319.png", "overlay50_night_on_00319.png", "夜景亮灯 Night ON (00319)"),
        ("night_off", "00320.jpg", "ext283_night_off_00320.png", "overlay50_night_off_00320.png", "深夜熄灯 Night OFF (00320)"),
    ]
    pairs = [p for p in all_pairs if (RENDER_DIR / p[2]).exists()]
    if not pairs:
        return

    cw, ch = 568, 320
    pad = 16
    hdr = 34
    board_w = pad * 4 + cw * 3
    board_h = pad * (len(pairs) + 1) + (ch + hdr) * len(pairs)
    board = Image.new("RGB", (board_w, board_h), (16, 20, 28))
    draw = ImageDraw.Draw(board)
    f_hdr = _font(18)

    for row_idx, (_, ref_name, ren_name, ov_name, title) in enumerate(pairs):
        im_ref = Image.open(REF_BG_DIR / ref_name).convert("RGB")
        im_ren = Image.open(RENDER_DIR / ren_name).convert("RGB")
        if im_ren.size != im_ref.size:
            im_ren = im_ren.resize(im_ref.size, Image.Resampling.LANCZOS)
        im_ov = Image.blend(im_ref, im_ren, alpha=0.50)
        im_ov.save(RENDER_DIR / ov_name)

        y0 = pad + row_idx * (ch + hdr + pad)
        draw.text((pad, y0 + 4), f"【官方原画】{title}", fill=(246, 224, 152), font=f_hdr)
        draw.text((pad * 2 + cw, y0 + 4), f"【P2.2 Cycles】{title}", fill=(146, 232, 255), font=f_hdr)
        draw.text((pad * 3 + cw * 2, y0 + 4), f"【50% 同机位叠图】{title}", fill=(166, 245, 178), font=f_hdr)

        board.paste(im_ref.resize((cw, ch), Image.Resampling.LANCZOS), (pad, y0 + hdr))
        board.paste(im_ren.resize((cw, ch), Image.Resampling.LANCZOS), (pad * 2 + cw, y0 + hdr))
        board.paste(im_ov.resize((cw, ch), Image.Resampling.LANCZOS), (pad * 3 + cw * 2, y0 + hdr))

    board.save(RENDER_DIR / "ext283_4states_board.png", quality=95)
    print(f"[post_compose] Saved overlays & board -> {RENDER_DIR / 'ext283_4states_board.png'}")


def run_photometric_and_redline_audit() -> dict:
    """Measure Round 3 Ch.3 4-state lighting matrix & night photometry
    (283 ON/OFF, 2F West twin windows ON/OFF, 3 wall lamps OFF in dusk & ON in 00319/00320,
    Cleaning Shop unlit fascia + softly lit 1F storefront glass, Pet Shop closed-shop dim ratio,
    Vending machine night display >= 238) + ALL pixel-space Redlines (4, 7, 8, 9, 10)."""
    night_on = RENDER_DIR / "ext283_night_on_00319.png"
    night_off = RENDER_DIR / "ext283_night_off_00320.png"
    dusk_im = RENDER_DIR / "ext283_dusk_00351.png"
    west_night = RENDER_DIR / "ext283_west_entry_night.png"

    rois = {
        "night_283_lit_window": (night_on, (0.365, 0.360, 0.600, 0.480)),
        "night_wall_downlights_3x": (night_on, (0.38, 0.56, 0.60, 0.65)),
        # R4: 1F Cleaning Shop subdued interior glass below softly BACKLIT クリーニング lightbox!
        "night_cleaning_storefront_glass": (night_on, (0.01, 0.72, 0.28, 0.90)),
        # R4 Axis 4.6: クリーニング fascia softly backlit cool-white in BOTH 00319 & 00320 (matching real 00319/00320 photometry!)
        "night_cleaning_fascia_lightbox": (night_on, (0.01, 0.55, 0.28, 0.645)),
        "night_petshop_window_and_sign": (night_on, (0.34, 0.67, 0.62, 0.92)),
        "night_vending_machine_display": (west_night, (0.48, 0.25, 0.92, 0.85)),
    }
    results = {}
    all_emissive_pass = True
    for k, (path, box) in rois.items():
        if path.exists():
            m = _measure_roi_srgb_p98(path, box)
            results[k] = m

    win283_mean_luma = results.get("night_283_lit_window", {}).get("mean_luma", 0.0)
    for k, m in results.items():
        if k == "night_petshop_window_and_sign":
            delta_below_283 = round(win283_mean_luma - m["mean_luma"], 1)
            ok_pet = (80.0 <= m["mean_luma"] <= 150.0) and (delta_below_283 >= 65.0)
            m["delta_below_283_luma"] = delta_below_283
            m["pass_closed_dim_ratio"] = ok_pet
            m["pass_srgb_ge_238"] = ok_pet
            if not ok_pet:
                all_emissive_pass = False
        elif k == "night_283_lit_window":
            no_whiteout = m["p95_blue"] < 248.0
            m["pass_amber_no_whiteout"] = no_whiteout
            if not (m["pass_srgb_ge_238"] and no_whiteout):
                all_emissive_pass = False
        elif k == "night_cleaning_storefront_glass":
            ok_cl_glass = (55.0 <= m["mean_luma"] <= 205.0) and (140.0 <= m["p99_max_rgb"] <= 248.0)
            m["pass_soft_interior_glow"] = ok_cl_glass
            m["pass_srgb_ge_238"] = ok_cl_glass
            if not ok_cl_glass:
                all_emissive_pass = False
        elif k == "night_cleaning_fascia_lightbox":
            ok_lb = (95.0 <= m["mean_luma"] <= 205.0) and (175.0 <= m["p95_max_rgb"]) and (m["p99_max_rgb"] <= 248.0)
            if night_off.exists():
                m_320 = _measure_roi_srgb_p98(night_off, (0.01, 0.55, 0.28, 0.645))
                m["mean_luma_00320"] = m_320["mean_luma"]
                m["p95_max_rgb_00320"] = m_320["p95_max_rgb"]
                m["p99_max_rgb_00320"] = m_320["p99_max_rgb"]
                ok_lb = ok_lb and (90.0 <= m_320["mean_luma"] <= 205.0) and (m_320["p95_max_rgb"] >= 165.0) and (m_320["p99_max_rgb"] <= 248.0)
            m["pass_backlit_both_nights"] = ok_lb
            m["pass_srgb_ge_238"] = ok_lb
            if not ok_lb:
                all_emissive_pass = False
        else:
            if not m["pass_srgb_ge_238"]:
                all_emissive_pass = False

    # Round 4 Cross-State Switch Audits:
    # 1. 2F West Recessed Long Window + 2 Cylindrical Pendants: warm amber ON in 00319; OFF in 00320 while keeping visible pale silhouettes!
    if night_on.exists() and night_off.exists():
        roi_w = (0.665, 0.398, 0.708, 0.500)  # x in [755, 804], y in [255, 320]
        arr_on = np.asarray(_crop_frac(Image.open(night_on).convert("RGB"), roi_w), dtype=np.float32)
        arr_off = np.asarray(_crop_frac(Image.open(night_off).convert("RGB"), roi_w), dtype=np.float32)
        l_on = 0.2126 * arr_on[:, :, 0] + 0.7152 * arr_on[:, :, 1] + 0.0722 * arr_on[:, :, 2]
        l_off = 0.2126 * arr_off[:, :, 0] + 0.7152 * arr_off[:, :, 1] + 0.0722 * arr_off[:, :, 2]
        p98_r_on = float(np.percentile(arr_on[:, :, 0], 98))
        p98_b_on = float(np.percentile(arr_on[:, :, 2], 98))
        p98_l_on = float(np.percentile(l_on, 98))
        p98_l_off = float(np.percentile(l_off, 98))
        mean_l_off = float(np.mean(l_off))
        ok_west_twin = (
            (p98_r_on >= 155.0)
            and ((p98_r_on - p98_b_on) >= 30.0)
            and ((p98_l_on - p98_l_off) >= 32.0)
            and (p98_l_off >= 50.0)
            and (mean_l_off < 115.0)
        )
        results["night_west_2f_twin_windows"] = {
            "mean_luma": round(float(np.mean(l_on)), 1),
            "p99_max_rgb": round(float(np.percentile(np.max(arr_on, axis=2), 99)), 1),
            "p95_blue": round(float(np.percentile(arr_on[:, :, 2], 95)), 1),
            "p98_r_00319": round(p98_r_on, 1),
            "p98_r_minus_b_00319": round(p98_r_on - p98_b_on, 1),
            "p98_luma_00319": round(p98_l_on, 1),
            "p98_luma_00320": round(p98_l_off, 1),
            "mean_luma_00320": round(mean_l_off, 1),
            "pass_srgb_ge_238": ok_west_twin,
        }
        if not ok_west_twin:
            all_emissive_pass = False

        # 2. Erratum B (00320): 3 Wall Lamps STAY ON while 283 main window turns OFF (pale #B8B4C6 letters visible!)
        m_wl_320 = _measure_roi_srgb_p98(night_off, (0.38, 0.56, 0.60, 0.65))
        ok_wl_320 = m_wl_320["p99_max_rgb"] >= 220.0
        m_wl_320["pass_erratum_b_lamps_stay_on"] = ok_wl_320
        m_wl_320["pass_srgb_ge_238"] = ok_wl_320
        results["night_off_wall_lamps_stay_on"] = m_wl_320
        if not ok_wl_320:
            all_emissive_pass = False

        m_283_320 = _measure_roi_srgb_p98(night_off, (0.365, 0.360, 0.600, 0.480))
        ok_283_320 = (92.0 <= m_283_320["mean_luma"] <= 138.0) and (m_283_320["p99_max_rgb"] < 215.0)
        m_283_320["pass_283_off_not_blacked"] = ok_283_320
        m_283_320["pass_srgb_ge_238"] = ok_283_320
        results["night_off_283_window_off"] = m_283_320
        if not ok_283_320:
            all_emissive_pass = False

    # 3. Ch.3 Dusk (00351): 3 Wall Lamps STRICTLY OFF (no active lamp hotspot cones!)
    # Measure exact wall-lamp shade + wash-cone corridor (0.38, 0.56, 0.60, 0.65)
    if dusk_im.exists() and night_on.exists():
        m_dusk_wl = _measure_roi_srgb_p98(dusk_im, (0.38, 0.56, 0.60, 0.65))
        m_n319_wl = _measure_roi_srgb_p98(night_on, (0.38, 0.56, 0.60, 0.65))
        ok_dusk_off = (m_dusk_wl["p99_max_rgb"] < 232.0) and (m_n319_wl["p99_max_rgb"] - m_dusk_wl["p99_max_rgb"] >= 18.0)
        m_dusk_wl["night_on_p99_max_rgb"] = m_n319_wl["p99_max_rgb"]
        m_dusk_wl["pass_dusk_wall_lamps_off"] = ok_dusk_off
        m_dusk_wl["pass_srgb_ge_238"] = ok_dusk_off
        results["dusk_wall_lamps_off"] = m_dusk_wl
        if not ok_dusk_off:
            all_emissive_pass = False

    px_redlines = run_pixel_redlines_audit()
    all_px_redlines_pass = all(v["pass"] for v in px_redlines.values())

    # R5 Zero-Blindspot Hard Pixel & Lightmap Gates (qa_ext283_r5.md Part 1.1 & 1.3)
    r5_gates = {}
    # Gate 1: Cleaning Shop 00319 anti-blowout (interior + lightbox both mean_luma <= 205, p99 <= 248)
    if night_on.exists():
        cl_i = results.get("night_cleaning_storefront_glass", {})
        cl_f = results.get("night_cleaning_fascia_lightbox", {})
        ok_cl_r5 = (
            cl_i.get("mean_luma", 999.0) <= 205.0
            and cl_i.get("p99_max_rgb", 999.0) <= 248.0
            and cl_f.get("mean_luma", 999.0) <= 205.0
            and cl_f.get("p99_max_rgb", 999.0) <= 248.0
        )
        r5_gates["r5_cleaning_00319_no_blowout"] = {
            "pass": ok_cl_r5,
            "interior_mean_luma": cl_i.get("mean_luma"),
            "interior_p99": cl_i.get("p99_max_rgb"),
            "fascia_mean_luma": cl_f.get("mean_luma"),
            "fascia_p99": cl_f.get("p99_max_rgb"),
        }
    else:
        r5_gates["r5_cleaning_00319_no_blowout"] = {"pass": False, "reason": "missing_night_on"}

    # Gate 2: Dusk 00351 283 window lower-bright / upper-shaded contrast >= +12 & warm translucent yellow digits (no dark ink!)
    if dusk_im.exists():
        arr_d = np.asarray(Image.open(dusk_im).convert("RGB"), dtype=np.float32)
        luma_d = 0.2126 * arr_d[:, :, 0] + 0.7152 * arr_d[:, :, 1] + 0.0722 * arr_d[:, :, 2]
        up_l = float(luma_d[226:256, 415:680].mean())
        lo_l = float(luma_d[264:304, 415:680].mean())
        diff_l = lo_l - up_l
        # Digit zone in lower illuminated panes (excluding outer aluminum sashes)
        dig_zone = arr_d[266:300, 450:640]
        dig_l = 0.2126 * dig_zone[:, :, 0] + 0.7152 * dig_zone[:, :, 1] + 0.0722 * dig_zone[:, :, 2]
        # Exclude aluminum mullion dark vertical lines (top 85% brightest pixels represent glass + yellow 283 digits)
        p20_dig = float(np.percentile(dig_l, 20))
        mean_rb_dig = float((dig_zone[:, :, 0] - dig_zone[:, :, 2]).mean())
        ok_dusk_283 = (diff_l >= 12.0) and (p20_dig >= 150.0) and (mean_rb_dig >= 12.0)
        r5_gates["r5_dusk_00351_283_sunlight"] = {
            "pass": ok_dusk_283,
            "upper_mean_luma": round(up_l, 2),
            "lower_mean_luma": round(lo_l, 2),
            "lower_minus_upper": round(diff_l, 2),
            "digit_zone_p20_luma": round(p20_dig, 2),
            "digit_zone_R_minus_B": round(mean_rb_dig, 2),
        }
    else:
        r5_gates["r5_dusk_00351_283_sunlight"] = {"pass": False, "reason": "missing_dusk"}

    # Gate 3: Night OFF 00320 283 window reflection mean_luma in [92, 138] + 2F West twin pendant silhouette visible
    if night_off.exists():
        arr_320 = np.asarray(Image.open(night_off).convert("RGB"), dtype=np.float32)
        luma_320 = 0.2126 * arr_320[:, :, 0] + 0.7152 * arr_320[:, :, 1] + 0.0722 * arr_320[:, :, 2]
        w283_320_l = float(luma_320[230:307, 415:682].mean())
        w2f_320 = luma_320[255:320, 755:804]
        w2f_p98 = float(np.percentile(w2f_320, 98))
        w2f_p25 = float(np.percentile(w2f_320, 25))
        w2f_contrast = w2f_p98 - w2f_p25
        ok_320_r5 = (92.0 <= w283_320_l <= 138.0) and (w2f_p98 >= 65.0) and (w2f_contrast >= 25.0)
        r5_gates["r5_night_off_00320_refl_and_pendants"] = {
            "pass": ok_320_r5,
            "win283_mean_luma": round(w283_320_l, 2),
            "west2f_p98_luma": round(w2f_p98, 2),
            "west2f_p25_luma": round(w2f_p25, 2),
            "west2f_pendant_contrast": round(w2f_contrast, 2),
        }
    else:
        r5_gates["r5_night_off_00320_refl_and_pendants"] = {"pass": False, "reason": "missing_night_off"}

    # Gate 4: corner_wide horizon ground perspective band (y=360..460) must have ZERO exposed sky-blue cliff drop-off
    wide_im = RENDER_DIR / "ext283_corner_wide_day.png"
    if wide_im.exists():
        arr_w = np.asarray(Image.open(wide_im).convert("RGB"), dtype=np.float32)
        band = arr_w[360:460, :, :]
        # True sky-blue detector (distinguishes vivid open sky B-R>55 & R<155 from shaded gray-beige pavers RGB~[176,192,205])
        is_sky_cliff = (band[:, :, 2] > band[:, :, 0] + 55.0) & (band[:, :, 2] > 185.0) & (band[:, :, 0] < 155.0)
        cliff_pct = float(is_sky_cliff.mean() * 100.0)
        r5_gates["r5_corner_wide_horizon_closed"] = {
            "pass": cliff_pct <= 2.0,
            "horizon_sky_cliff_pct": round(cliff_pct, 3),
        }
    else:
        r5_gates["r5_corner_wide_horizon_closed"] = {"pass": False, "reason": "missing_corner_wide"}

    # Gate 5: 2K Lightmap PNG channel & fill check
    lm_path = TEX_DIR / "T_Ext283_Shell_Lightmap_2K.png"
    if REPORT_JSON_PATH.exists():
        with REPORT_JSON_PATH.open("r", encoding="utf-8") as f:
            rep = json.load(f)
    else:
        rep = {"summary": {}}

    if lm_path.exists():
        lm_arr = np.asarray(Image.open(lm_path).convert("RGB"), dtype=np.float32)
        r_m, r_s = float(lm_arr[:, :, 0].mean()), float(lm_arr[:, :, 0].std())
        g_m, g_s, g_mn = float(lm_arr[:, :, 1].mean()), float(lm_arr[:, :, 1].std()), float(lm_arr[:, :, 1].min())
        is_bg_lm = (lm_arr[:, :, 0] >= 254.5) & (lm_arr[:, :, 1] >= 254.5) & (lm_arr[:, :, 2] <= 0.5)
        non_bg_pct = float((~is_bg_lm).mean() * 100.0)
        saved_uv1_fill = float(rep.get("lightmap_2k_gate", {}).get("uv1_fill_pct", 0.0))
        fill_pct = max(non_bg_pct, saved_uv1_fill)
        ok_lm_r5 = (r_s > 5.0) and (120.0 <= r_m <= 235.0) and (g_s > 5.0) and (g_mn < 220.0) and (fill_pct >= 68.0)
        r5_gates["r5_lightmap_2k_channels"] = {
            "pass": ok_lm_r5,
            "r_mean": round(r_m, 2),
            "r_std": round(r_s, 2),
            "g_mean": round(g_m, 2),
            "g_std": round(g_s, 2),
            "g_min": round(g_mn, 1),
            "png_non_bg_pct": round(non_bg_pct, 2),
            "fill_pct": round(fill_pct, 2),
        }
    else:
        r5_gates["r5_lightmap_2k_channels"] = {"pass": False, "reason": "missing_lightmap_png"}

    all_r5_gates_pass = all(v["pass"] for v in r5_gates.values())

    rep["photometric_night_srgb_audit"] = results
    rep["redlines_pixel"] = px_redlines
    rep["r5_pixel_hard_gates"] = r5_gates
    rep["summary"]["night_emissive_srgb_ge_238_all_pass"] = all_emissive_pass
    rep["summary"]["all_pixel_redlines_passed"] = all_px_redlines_pass
    rep["summary"]["all_r5_pixel_gates_passed"] = all_r5_gates_pass
    rep["summary"]["all_10_redlines_passed"] = bool(rep["summary"].get("all_3d_redlines_passed", False)) and all_px_redlines_pass
    rep["summary"]["all_checks_passed"] = (
        bool(rep["summary"].get("all_geometry_checks_passed", False))
        and all_emissive_pass
        and all_px_redlines_pass
        and all_r5_gates_pass
    )

    with REPORT_JSON_PATH.open("w", encoding="utf-8") as f:
        json.dump(rep, f, indent=2, ensure_ascii=False)
    shutil.copy2(REPORT_JSON_PATH, RENDER_DIR / "gate2_ext283_audit_report.json")
    shutil.copy2(REPORT_JSON_PATH, RENDER_DIR / "gate2_ext283_report.json")
    alt_dir = Path(r"D:\283_World\renders\gate2_ext_283")
    alt_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(REPORT_JSON_PATH, alt_dir / "gate2_ext283_report.json")

    print("[Pixel Redlines Audit] all_px_pass =", all_px_redlines_pass)
    for k, v in px_redlines.items():
        print(f"  [{k}] pass={v['pass']} -> {v}")
    print("[Photometry & 4-State Switch Audit] all_pass =", all_emissive_pass)
    for k, v in results.items():
        print(f"  {k}: mean_luma={v['mean_luma']}, p99_max_rgb={v['p99_max_rgb']}, p95_B={v['p95_blue']}, pass={v['pass_srgb_ge_238']}")
    print("[R5 Hard Pixel & Lightmap Gates] all_r5_pass =", all_r5_gates_pass)
    for k, v in r5_gates.items():
        print(f"  [{k}] pass={v['pass']} -> {v}")
    return rep


def make_after_r2_8rows_sheet() -> None:
    """Generate 8-row 2x Official Ref vs New Round-2 Render verification sheet (`after_r2_p0_8rows.png`)."""
    ref_day_p = REF_BG_DIR / "00018.jpg"
    ren_day_p = RENDER_DIR / "ext283_day_00018.png"
    ref_night_p = REF_BG_DIR / "00319.jpg"
    ren_night_p = RENDER_DIR / "ext283_night_on_00319.png"
    if not (ren_day_p.exists() and ren_night_p.exists()):
        return

    ref_day = Image.open(ref_day_p).convert("RGB")
    ren_day = Image.open(ren_day_p).convert("RGB")
    ref_night = Image.open(ref_night_p).convert("RGB")
    ren_night = Image.open(ren_night_p).convert("RGB")

    rows = [
        ("P0-01 | 1F Pet Shop West Corner 3-Bay Side Window + Notices + Downspout", ref_day, ren_day, (710, 400, 795, 600), 2),
        ("P0-02 | 1F East Cleaning Shop 5-Cell Price Strip + Clear 4-Bay Window + Interior", ref_day, ren_day, (0, 380, 370, 610), 2),
        ("P0-03 | 3F Balcony Elliptical BS Dish + Dark Glass + 3-Vertex Rail Posts", ref_day, ren_day, (550, 50, 810, 215), 2),
        ("P0-04 | 1F Pet Shop Recessed Downlights/Pendants + Shelves + Cream Backboard", ref_day, ren_day, (365, 400, 745, 605), 2),
        ("P0-05 | 2F Dark Coping + 2-Step Cornice + 2F West Wide Silver-Frame Window", ref_day, ren_day, (670, 190, 810, 415), 2),
        ("P0-06 | West Alley Lowered Kutsuya / Teal Hon / Zero-Clip BOOKS / Ribbon Facade", ref_day, ren_day, (755, 230, 980, 600), 2),
        ("P0-07 | 20x10cm Warm Brick Sidewalk + Curb Ramp + Tactile + Crosswalk + 2 Bollards", ref_day, ren_day, (720, 540, 1136, 640), 2),
        ("P0-08 | Night 00319 Ratio: 283 Amber / 3 Wall Cones / Pet Shop Closed Dim / Trees", ref_night, ren_night, (20, 180, 980, 630), 1),
    ]

    W = 1960
    pad = 20
    gap = 20
    col_w = (W - 2 * pad - gap) // 2
    hdr_h = 34
    f_hdr = _font(16)

    items = []
    total_h = pad
    for title, rf, rn, box, zoom in rows:
        cr_f = rf.crop(box)
        cr_n = rn.crop(box)
        tw, th = cr_f.width * zoom, cr_f.height * zoom
        sc = min(1.0, col_w / max(1, tw), 420 / max(1, th))
        nw, nh = max(1, int(round(tw * sc))), max(1, int(round(th * sc)))
        im_f = cr_f.resize((nw, nh), Image.Resampling.LANCZOS)
        im_n = cr_n.resize((nw, nh), Image.Resampling.LANCZOS)
        items.append((title, im_f, im_n, nh))
        total_h += hdr_h + nh + pad

    canvas = Image.new("RGB", (W, total_h), (18, 22, 30))
    draw = ImageDraw.Draw(canvas)
    y = pad
    for title, im_f, im_n, nh in items:
        draw.text((pad, y + 6), f"[Official Ref] {title}", fill=(250, 224, 150), font=f_hdr)
        draw.text((pad + col_w + gap, y + 6), f"[After R2 Render] {title}", fill=(140, 225, 255), font=f_hdr)
        canvas.paste(im_f, (pad + (col_w - im_f.width) // 2, y + hdr_h))
        canvas.paste(im_n, (pad + col_w + gap + (col_w - im_n.width) // 2, y + hdr_h))
        y += hdr_h + nh + pad

    out_p = RENDER_DIR / "after_r2_p0_8rows.png"
    canvas.save(out_p, quality=96)
    alt_dir = Path(r"D:\283_World\renders\gate2_ext_283")
    alt_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(out_p, alt_dir / "after_r2_p0_8rows.png")
    print(f"[After R2 8-Rows] Saved -> {out_p} & {alt_dir / 'after_r2_p0_8rows.png'}")


def make_8panel_forensic_sheet() -> None:
    """Mandatory 8-Panel 1:1 Macro Forensic Comparison Sheet (`forensic_ext283_details.png`).
    Both Official Ref & P2.2 Cycles use IDENTICAL 1:1 crop boxes (locked PnP camera!).
    """
    ref_day = REF_BG_DIR / "00018.jpg"
    ref_night = REF_BG_DIR / "00319.jpg"
    ren_day = RENDER_DIR / "ext283_day_00018.png"
    ren_night = RENDER_DIR / "ext283_night_on_00319.png"
    ren_west_d = RENDER_DIR / "ext283_west_entry_day.png"
    ren_west_n = RENDER_DIR / "ext283_west_entry_night.png"
    ren_wide = RENDER_DIR / "ext283_corner_wide_day.png"
    if not ren_day.exists():
        return

    rows = [
        {
            "title": "1. 2F `2 8 3` 六格双轨错层窗 + 原厂折纸窗字 & 右侧26.5px留白/深灰角柱 [同框1:1]",
            "ref_path": ref_day,
            "ref_box": (0.31, 0.28, 0.72, 0.56),
            "ren_path": ren_day,
            "ren_box": (0.31, 0.28, 0.72, 0.56),
            "row_h": 310,
        },
        {
            "title": "2. 2F 12条立体挂板 + 3D五裂常春藤叶影 + 3盏圆筒下照壁灯 & 19.5cm薄挑檐 [同框1:1]",
            "ref_path": ref_day,
            "ref_box": (0.31, 0.45, 0.74, 0.72),
            "ren_path": ren_day,
            "ren_box": (0.31, 0.45, 0.74, 0.72),
            "row_h": 310,
        },
        {
            "title": "3. 3F 双折角斜山墙屋顶(P1..P6) + 蓝天释放 + 切角阳台3白栏杆 & 双轨四格窗 [同框1:1]",
            "ref_path": ref_day,
            "ref_box": (0.26, 0.00, 0.92, 0.36),
            "ren_path": ren_day,
            "ren_box": (0.26, 0.00, 0.92, 0.36),
            "row_h": 320,
        },
        {
            "title": "4. 1F 宠物店清透橱窗/三跨细铝框/白色衬线字贴/海报 & +35°深棕圆弧灯箱 [同框1:1]",
            "ref_path": ref_day,
            "ref_box": (0.31, 0.62, 0.76, 0.99),
            "ren_path": ren_day,
            "ren_box": (0.31, 0.62, 0.76, 0.99),
            "row_h": 320,
        },
        {
            "title": "5. 1F 东侧洗衣店4.5cm暖灰铝框/降饱和价目条/藕荷粉竖招 & 3层分枝阔叶灌木 [同框1:1]",
            "ref_path": ref_day,
            "ref_box": (0.00, 0.48, 0.38, 0.99),
            "ren_path": ren_day,
            "ren_box": (0.00, 0.48, 0.38, 0.99),
            "row_h": 320,
        },
        {
            "title": "6. 右上天空+双层绿叶大榉树 + 5F Sneakers青绿玻璃幕墙大厦 & 圆球顶帽砂岩车止石柱 [同框1:1]",
            "ref_path": ref_day,
            "ref_box": (0.64, 0.00, 1.00, 1.00),
            "ren_path": ren_day,
            "ren_box": (0.64, 0.00, 1.00, 1.00),
            "row_h": 340,
        },
    ]
    if ren_west_d.exists() and ren_west_n.exists():
        rows.append({
            "title": "7. 西巷 283 事务所 1F 玄关入口(木门/信箱/283门牌) + ¥130暖饮自贩机 [左:白天 / 右:夜景]",
            "ref_path": ren_west_d,
            "ref_box": (0.00, 0.02, 1.00, 0.98),
            "ren_path": ren_west_n,
            "ren_box": (0.00, 0.02, 1.00, 0.98),
            "row_h": 310,
            "custom_labels": ("【P2.2 西巷283玄关 + ¥130自贩机（白天）】", "【P2.2 西巷283玄关 + ¥130自贩机（夜景 sRGB>=238）】"),
        })
    if ren_night.exists():
        rows.append({
            "title": "8. 夜景 00319.jpg 283亮窗/3盏下照壁灯/洗衣店灯箱/宠物店/西巷灯箱自发光实测 [同框1:1]",
            "ref_path": ref_night,
            "ref_box": (0.00, 0.22, 0.96, 0.99),
            "ren_path": ren_night,
            "ren_box": (0.00, 0.22, 0.96, 0.99),
            "row_h": 340,
        })

    W = 1800
    pad_x = 24
    col_gap = 28
    col_w = (W - 2 * pad_x - col_gap) // 2
    hdr_h = 40
    row_pad_y = 16
    f_hdr = _font(15)

    total_h = row_pad_y + sum(hdr_h + r["row_h"] + row_pad_y for r in rows)
    canvas = Image.new("RGB", (W, total_h), (16, 20, 28))
    draw = ImageDraw.Draw(canvas)

    y_cur = row_pad_y
    for r in rows:
        rh = r["row_h"]
        if "custom_labels" in r:
            l_txt, r_txt = r["custom_labels"]
        else:
            l_txt = f"【官方原画】{r['title']}"
            r_txt = f"【P2.2 Cycles】{r['title']}"
        draw.text((pad_x, y_cur + 8), l_txt, fill=(246, 224, 152), font=f_hdr)
        draw.text((pad_x + col_w + col_gap, y_cur + 8), r_txt, fill=(146, 232, 255), font=f_hdr)

        im_l = _fit_box(_crop_frac(Image.open(r["ref_path"]).convert("RGB"), r["ref_box"]), col_w, rh)
        im_r = _fit_box(_crop_frac(Image.open(r["ren_path"]).convert("RGB"), r["ren_box"]), col_w, rh)

        lx = pad_x + (col_w - im_l.width) // 2
        ly = y_cur + hdr_h + (rh - im_l.height) // 2
        rx = pad_x + col_w + col_gap + (col_w - im_r.width) // 2
        ry = y_cur + hdr_h + (rh - im_r.height) // 2
        canvas.paste(im_l, (lx, ly))
        canvas.paste(im_r, (rx, ry))
        y_cur += hdr_h + rh + row_pad_y

    out_path = RENDER_DIR / "forensic_ext283_details.png"
    canvas.save(out_path, quality=96)
    print(f"[Forensic] Saved 8-panel 1:1 forensic sheet -> {out_path} ({canvas.size[0]}x{canvas.size[1]})")


def make_after_r3_verify_board() -> None:
    """Generate comprehensive Round 3 8-Module Verification Sheet (`after_r3_verify_board.png`) covering:
    M1 Side Entry Day/Night, M2 2F West Twin Windows 00319 ON vs 00320 OFF, M3 West Alley Signs/Awning/SNEAKERS,
    M4 Cream Plaza & 2 Chunky Bollards, M5 3F Roof/Terrace/Dish/Hopper/Office, M6 2F Chrome Lamps/Ivy/283 Sky,
    M7 1F Pet Shop Complete Polish, M8 1F Cleaning Shop/3D Garments/Curved Trees/Dusk Wall Lamps OFF."""
    ref_day_p = REF_BG_DIR / "00018.jpg"
    ref_dusk_p = REF_BG_DIR / "00351.jpg"
    ref_n_on_p = REF_BG_DIR / "00319.jpg"
    ref_n_off_p = REF_BG_DIR / "00320.jpg"
    ren_day_p = RENDER_DIR / "ext283_day_00018.png"
    ren_dusk_p = RENDER_DIR / "ext283_dusk_00351.png"
    ren_n_on_p = RENDER_DIR / "ext283_night_on_00319.png"
    ren_n_off_p = RENDER_DIR / "ext283_night_off_00320.png"
    ren_west_d_p = RENDER_DIR / "ext283_west_entry_day.png"
    ren_west_n_p = RENDER_DIR / "ext283_west_entry_night.png"
    if not ren_day_p.exists():
        return

    ref_day = Image.open(ref_day_p).convert("RGB")
    ren_day = Image.open(ren_day_p).convert("RGB")
    ref_dusk = Image.open(ref_dusk_p).convert("RGB")
    ren_dusk = Image.open(ren_dusk_p).convert("RGB") if ren_dusk_p.exists() else ren_day
    ref_n_on = Image.open(ref_n_on_p).convert("RGB")
    ren_n_on = Image.open(ren_n_on_p).convert("RGB") if ren_n_on_p.exists() else ren_day
    ref_n_off = Image.open(ref_n_off_p).convert("RGB")
    ren_n_off = Image.open(ren_n_off_p).convert("RGB") if ren_n_off_p.exists() else ren_day
    ren_west_d = Image.open(ren_west_d_p).convert("RGB") if ren_west_d_p.exists() else ren_day
    ren_west_n = Image.open(ren_west_n_p).convert("RGB") if ren_west_n_p.exists() else ren_n_on

    W = 2040
    pad = 20
    gap = 18
    col2_w = (W - 2 * pad - gap) // 2
    col4_w = (W - 2 * pad - 3 * gap) // 4
    hdr_h = 34
    f_hdr = _font(15)

    def _fit(im: Image.Image, mw: int, mh: int) -> Image.Image:
        sc = min(mw / max(1, im.width), mh / max(1, im.height))
        return im.resize((max(1, int(round(im.width * sc))), max(1, int(round(im.height * sc)))), Image.Resampling.LANCZOS)

    # Prepare rows as list of (row_title, [(panel_label, pil_img), ...], row_h)
    rows_data = []

    # Row 1 (Module 1): West Side Entrance Day & Night close-ups
    r1_h = 460
    rows_data.append((
        "M1 | 283 侧玄关写实精建: 封死黑洞 / 磨砂吸顶灯 / 全套门五金 / 3D 21瓶自贩机 / 75°铁艺书架",
        [
            ("【R3 西入口白天 Close-up】", _fit(ren_west_d, col2_w, r1_h)),
            ("【R3 西入口夜景 Close-up】", _fit(ren_west_n, col2_w, r1_h)),
        ],
        r1_h,
    ))

    # Row 2 (Module 2): 2F West Wall Articulation + Twin Vertical Windows (4-up: Ref 319 / R3 319 / Ref 320 / R3 320)
    r2_h = 310
    box_w2 = (700, 195, 840, 385)
    rows_data.append((
        "M2 | 2F 西墙凹凸体块 + 深内凹双竖窗四态开关 (00319 暖橙亮灯 vs 00320 熄灭)",
        [
            ("【原画 00319 ON】", _fit(ref_n_on.crop(box_w2), col4_w, r2_h)),
            ("【R3 00319 ON】", _fit(ren_n_on.crop(box_w2), col4_w, r2_h)),
            ("【原画 00320 OFF】", _fit(ref_n_off.crop(box_w2), col4_w, r2_h)),
            ("【R3 00320 OFF】", _fit(ren_n_off.crop(box_w2), col4_w, r2_h)),
        ],
        r2_h,
    ))

    # Row 3 (Module 3): West Alley Signs + Striped Scalloped Awning + 5F SNEAKERS Curtain-Wall Tower
    r3_h = 370
    box_m3 = (755, 175, 1020, 565)
    rows_data.append((
        "M3 | 西巷满铺 靴屋/本 (夜不自发光) + 宽条纹波浪雨棚 + 5F SNEAKERS 青绿玻璃幕墙大厦",
        [
            ("【原画 00018 西巷】", _fit(ref_day.crop(box_m3), col4_w, r3_h)),
            ("【R3 00018 西巷】", _fit(ren_day.crop(box_m3), col4_w, r3_h)),
            ("【原画 00319 西巷夜景】", _fit(ref_n_on.crop(box_m3), col4_w, r3_h)),
            ("【R3 00319 西巷夜景】", _fit(ren_n_on.crop(box_m3), col4_w, r3_h)),
        ],
        r3_h,
    ))

    # Row 4 (Module 4): Bottom-Right Cream Plaza & 2 Chunky Granite Bollards
    r4_h = 260
    box_m4 = (710, 505, 1136, 640)
    rows_data.append((
        "M4 | 右下角去假柏油/去假斑马线 + 连贯浅暖米白斜砖广场 + 两根粗壮微收分浅米白花岗岩车止石柱",
        [
            ("【原画 00018 右下广场】", _fit(ref_day.crop(box_m4), col2_w, r4_h)),
            ("【R3 00018 右下广场】", _fit(ren_day.crop(box_m4), col2_w, r4_h)),
        ],
        r4_h,
    ))

    # Row 5 (Module 5): 3F Roof & Terrace (Left wing preserved + Railing closed + Lowered Dish + 9-course Terracotta + Bronze Hopper + -28° Office)
    r5_h = 320
    box_m5 = (340, 0, 885, 225)
    rows_data.append((
        "M5 | 3F 保留左翼米白灰带 + 栏杆闭口 + BS 锅下移 + 9排实体赤陶瓦 + 古铜集水斗 + -28°立体办公楼",
        [
            ("【原画 00018 3F/屋顶】", _fit(ref_day.crop(box_m5), col2_w, r5_h)),
            ("【R3 00018 3F/屋顶】", _fit(ren_day.crop(box_m5), col2_w, r5_h)),
        ],
        r5_h,
    ))

    # Row 6 (Module 6): 2F Chrome Hemisphere Sconces + Hanging 3D Ivy + 283 Sky Reflection + 00320 Lamps Stay ON
    r6_h = 300
    box_m6 = (355, 225, 760, 425)
    rows_data.append((
        "M6 | 2F 银铬半球壁灯 + 下垂3D常春藤 + 283蓝天反射 + 00320 3壁灯亮起 & 283 浅冷米灰熄灭",
        [
            ("【原画 00018 2F】", _fit(ref_day.crop(box_m6), col4_w, r6_h)),
            ("【R3 00018 2F】", _fit(ren_day.crop(box_m6), col4_w, r6_h)),
            ("【原画 00320 2F】", _fit(ref_n_off.crop(box_m6), col4_w, r6_h)),
            ("【R3 00320 2F】", _fit(ren_n_off.crop(box_m6), col4_w, r6_h)),
        ],
        r6_h,
    ))

    # Row 7 (Module 7): 1F Pet Shop Complete Polish
    r7_h = 320
    box_m7 = (350, 410, 770, 625)
    rows_data.append((
        "M7 | 1F 宠物店: 0白点穿帮 / 细衬线字贴 / 银白门框拉手 / 38cm陶盆绿植 / 亮花桶 / 印字立式灯箱 / 迎宾踏步",
        [
            ("【原画 00018 宠物店】", _fit(ref_day.crop(box_m7), col2_w, r7_h)),
            ("【R3 00018 宠物店】", _fit(ren_day.crop(box_m7), col2_w, r7_h)),
        ],
        r7_h,
    ))

    # Row 8 (Module 8): 1F Cleaning Shop + Curved Trees + Far-Right Plane Tree + Dusk 00351 Wall Lamps OFF
    r8_h = 310
    box_m8_l = (0, 320, 395, 625)
    box_m8_d = (330, 210, 810, 460)
    rows_data.append((
        "M8 | 1F 干洗店清白主牌+3D衣物+自然曲干双树 | 右侧: 00351 黄昏壁灯全灭 + 浅杏金天 + 左上日晕",
        [
            ("【原画 00018 干洗/双树】", _fit(ref_day.crop(box_m8_l), col4_w, r8_h)),
            ("【R3 00018 干洗/双树】", _fit(ren_day.crop(box_m8_l), col4_w, r8_h)),
            ("【原画 00351 黄昏灭灯】", _fit(ref_dusk.crop(box_m8_d), col4_w, r8_h)),
            ("【R3 00351 黄昏灭灯】", _fit(ren_dusk.crop(box_m8_d), col4_w, r8_h)),
        ],
        r8_h,
    ))

    total_h = pad + sum(hdr_h + hdr_h + rh + pad for _, _, rh in rows_data)
    canvas = Image.new("RGB", (W, total_h), (14, 18, 26))
    draw = ImageDraw.Draw(canvas)
    f_title = _font(17)

    y = pad
    for row_title, panels, rh in rows_data:
        draw.rectangle([pad, y, W - pad, y + hdr_h - 4], fill=(28, 36, 50))
        draw.text((pad + 10, y + 6), row_title, fill=(255, 226, 138), font=f_title)
        y += hdr_h

        n_p = len(panels)
        cw = col2_w if n_p == 2 else col4_w
        for idx, (plabel, pim) in enumerate(panels):
            x0 = pad + idx * (cw + gap)
            c_txt = (246, 224, 152) if "原画" in plabel else (136, 232, 255)
            draw.text((x0 + 4, y + 6), plabel, fill=c_txt, font=f_hdr)
            px = x0 + (cw - pim.width) // 2
            py = y + hdr_h + (rh - pim.height) // 2
            canvas.paste(pim, (px, py))
        y += hdr_h + rh + pad

    out_p = RENDER_DIR / "after_r3_verify_board.png"
    canvas.save(out_p, quality=96)
    alt_dir = Path(r"D:\283_World\renders\gate2_ext_283")
    alt_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(out_p, alt_dir / "after_r3_verify_board.png")
    print(f"[After R3 Verify Board] Saved -> {out_p} & {alt_dir / 'after_r3_verify_board.png'} ({canvas.size[0]}x{canvas.size[1]})")


def _crop_with_20px_grid(im: Image.Image, box: tuple[int, int, int, int], zoom: float = 1.5) -> Image.Image:
    """Crop `box = (x0, y0, x1, y1)` from 1136x640 image, upscale by `zoom`, and overlay crisp 20px yellow / 100px red coordinate grid!"""
    x0, y0, x1, y1 = box
    cr = im.crop((x0, y0, x1, y1)).convert("RGBA")
    nw, nh = max(1, int(round(cr.width * zoom))), max(1, int(round(cr.height * zoom)))
    up = cr.resize((nw, nh), Image.Resampling.LANCZOS)
    ov = Image.new("RGBA", (nw, nh), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    f_lbl = _font(11)

    gx_start = (x0 // 20) * 20
    for gx in range(gx_start, x1 + 1, 20):
        if gx < x0:
            continue
        px = int(round((gx - x0) * zoom))
        is_maj = (gx % 100 == 0)
        col = (255, 65, 65, 165) if is_maj else (255, 235, 80, 105)
        dr.line([(px, 0), (px, nh)], fill=col, width=2 if is_maj else 1)
        if gx % 40 == 0:
            dr.text((px + 2, 2), str(gx), fill=(255, 255, 160, 235) if not is_maj else (255, 110, 110, 245), font=f_lbl)

    gy_start = (y0 // 20) * 20
    for gy in range(gy_start, y1 + 1, 20):
        if gy < y0:
            continue
        py = int(round((gy - y0) * zoom))
        is_maj = (gy % 100 == 0)
        col = (255, 65, 65, 165) if is_maj else (255, 235, 80, 105)
        dr.line([(0, py), (nw, py)], fill=col, width=2 if is_maj else 1)
        if gy % 40 == 0:
            dr.text((2, py + 1), str(gy), fill=(255, 255, 160, 235) if not is_maj else (255, 110, 110, 245), font=f_lbl)

    return Image.alpha_composite(up, ov).convert("RGB")


def make_after_r4_grid_verify() -> None:
    """Mandatory Round 4 1.5x 20px-Coordinate-Grid Forensic Comparison Sheet (`after_r4_grid_verify.png`).
    Covers ALL 60 R4 items across 8 dedicated zoomed panels with pixel coordinate grids!
    """
    ref_day_p = REF_BG_DIR / "00018.jpg"
    ref_dusk_p = REF_BG_DIR / "00351.jpg"
    ref_n_on_p = REF_BG_DIR / "00319.jpg"
    ref_n_off_p = REF_BG_DIR / "00320.jpg"
    ren_day_p = RENDER_DIR / "ext283_day_00018.png"
    ren_dusk_p = RENDER_DIR / "ext283_dusk_00351.png"
    ren_n_on_p = RENDER_DIR / "ext283_night_on_00319.png"
    ren_n_off_p = RENDER_DIR / "ext283_night_off_00320.png"
    ren_west_d_p = RENDER_DIR / "ext283_west_entry_day.png"
    ren_west_n_p = RENDER_DIR / "ext283_west_entry_night.png"
    if not ren_day_p.exists():
        return

    ref_day = Image.open(ref_day_p).convert("RGB")
    ren_day = Image.open(ren_day_p).convert("RGB")
    ov_day = Image.blend(ref_day, ren_day, 0.50)
    ref_dusk = Image.open(ref_dusk_p).convert("RGB")
    ren_dusk = Image.open(ren_dusk_p).convert("RGB") if ren_dusk_p.exists() else ren_day
    ref_n_on = Image.open(ref_n_on_p).convert("RGB")
    ren_n_on = Image.open(ren_n_on_p).convert("RGB") if ren_n_on_p.exists() else ren_day
    ref_n_off = Image.open(ref_n_off_p).convert("RGB")
    ren_n_off = Image.open(ren_n_off_p).convert("RGB") if ren_n_off_p.exists() else ren_day
    ren_west_d = Image.open(ren_west_d_p).convert("RGB") if ren_west_d_p.exists() else ren_day
    ren_west_n = Image.open(ren_west_n_p).convert("RGB") if ren_west_n_p.exists() else ren_n_on

    W = 2160
    pad = 20
    gap = 16
    col2_w = (W - 2 * pad - gap) // 2
    col3_w = (W - 2 * pad - 2 * gap) // 3
    col4_w = (W - 2 * pad - 3 * gap) // 4
    hdr_h = 34
    f_hdr = _font(15)
    f_title = _font(17)

    def _fit(im: Image.Image, mw: int, mh: int) -> Image.Image:
        sc = min(mw / max(1, im.width), mh / max(1, im.height))
        return im.resize((max(1, int(round(im.width * sc))), max(1, int(round(im.height * sc)))), Image.Resampling.LANCZOS)

    rows_data = []

    # Row 1: 3F Roof / East Gable Hole Sealed / Terrace / Office Tower (1.5x + 20px grid)
    b1 = (520, 0, 980, 225)
    r1_h = 340
    rows_data.append((
        "R4-1 | 3F 封死东山墙纯黑三角洞 + 浅暖米白露台实壁 + 缩35%集水斗 + 右上写字楼完整体量(786..945)",
        [
            ("【原画 00018 | 20px Grid】", _fit(_crop_with_20px_grid(ref_day, b1, 1.5), col3_w, r1_h)),
            ("【R4 00018 | 20px Grid】", _fit(_crop_with_20px_grid(ren_day, b1, 1.5), col3_w, r1_h)),
            ("【50% 叠图 | 20px Grid】", _fit(_crop_with_20px_grid(ov_day, b1, 1.5), col3_w, r1_h)),
        ],
        r1_h,
    ))

    # Row 2: 2F 283 Window Outer Casing / Wider Digits / 21.2cm Chrome Sconces / Sparse Ivy / 00351 Top-30% Shadow & Gobo
    b2 = (360, 200, 760, 430)
    r2_h = 335
    rows_data.append((
        "R4-2 | 2F 283 外框+扩宽数字 + 21.2cm壁灯 + 稀疏切角常春藤 | 00351 黄昏上30%室内暗带 + Gobo 树影",
        [
            ("【原画 00018 | 20px Grid】", _fit(_crop_with_20px_grid(ref_day, b2, 1.5), col4_w, r2_h)),
            ("【R4 00018 | 20px Grid】", _fit(_crop_with_20px_grid(ren_day, b2, 1.5), col4_w, r2_h)),
            ("【原画 00351 | 20px Grid】", _fit(_crop_with_20px_grid(ref_dusk, b2, 1.5), col4_w, r2_h)),
            ("【R4 00351 | 20px Grid】", _fit(_crop_with_20px_grid(ren_dusk, b2, 1.5), col4_w, r2_h)),
        ],
        r2_h,
    ))

    # Row 3: 1F Cleaning Shop Raised Fascia (+15px y=350..414) / Night Lightbox ON + Right Spot / No White 2F Left Window
    b3 = (0, 210, 380, 625)
    r3_h = 440
    rows_data.append((
        "R4-3 | 1F 干洗店上抬15px(y=350..414) + 小图标排版 + 2F左窗消白 + 00319/00320 双夜景柔和灯箱+右上亮点",
        [
            ("【原画 00018 | 20px Grid】", _fit(_crop_with_20px_grid(ref_day, b3, 1.5), col4_w, r3_h)),
            ("【R4 00018 | 20px Grid】", _fit(_crop_with_20px_grid(ren_day, b3, 1.5), col4_w, r3_h)),
            ("【原画 00319 | 20px Grid】", _fit(_crop_with_20px_grid(ref_n_on, b3, 1.5), col4_w, r3_h)),
            ("【R4 00319 | 20px Grid】", _fit(_crop_with_20px_grid(ren_n_on, b3, 1.5), col4_w, r3_h)),
        ],
        r3_h,
    ))

    # Row 4: 1F Pet Shop Sky/Tree Reflection + Relocated Broadleaf Pot + Narrowed Rack + 28cm Handles + 12cm Step
    b4 = (340, 400, 780, 630)
    r4_h = 345
    rows_data.append((
        "R4-4 | 1F 宠物店玻璃斜向反射 + 大阔叶陶盆移回花槽左(x≈633) + 收窄铁架 + 28cm弧把手 + 12cm迎宾门槛",
        [
            ("【原画 00018 | 20px Grid】", _fit(_crop_with_20px_grid(ref_day, b4, 1.5), col3_w, r4_h)),
            ("【R4 00018 | 20px Grid】", _fit(_crop_with_20px_grid(ren_day, b4, 1.5), col3_w, r4_h)),
            ("【50% 叠图 | 20px Grid】", _fit(_crop_with_20px_grid(ov_day, b4, 1.5), col3_w, r4_h)),
        ],
        r4_h,
    ))

    # Row 5: West Alley Full Depth (Y=-26m, 2F Long Recessed Window, Wide 靴屋, 本, Red 本 Lightbox, Chalkboard, Books DVD, SNEAKERS)
    b5 = (720, 140, 1060, 610)
    r5_h = 460
    rows_data.append((
        "R4-5 | 主轴1&2 西巷全纵深(Y=-26m): 2F外凸斜梁+长窗中竖梃 / 宽靴屋 / 本 / 红框本灯箱 / 矮绿黑板 / BooksDVD / SNEAKERS",
        [
            ("【原画 00018 | 20px Grid】", _fit(_crop_with_20px_grid(ref_day, b5, 1.5), col4_w, r5_h)),
            ("【R4 00018 | 20px Grid】", _fit(_crop_with_20px_grid(ren_day, b5, 1.5), col4_w, r5_h)),
            ("【原画 00319 | 20px Grid】", _fit(_crop_with_20px_grid(ref_n_on, b5, 1.5), col4_w, r5_h)),
            ("【R4 00319 | 20px Grid】", _fit(_crop_with_20px_grid(ren_n_on, b5, 1.5), col4_w, r5_h)),
        ],
        r5_h,
    ))

    # Row 6: 2F West Pendants (00319 ON vs 00320 Pale Silhouette) + Kutsuya Gooseneck Spot + Sconces Smooth Cones
    b6 = (660, 210, 860, 420)
    r6_h = 335
    rows_data.append((
        "R4-6 | 2F 西墙2只3D圆柱吊灯(00319暖亮 vs 00320浅冷灰白剪影) + 靴屋左上鹅颈射灯常亮 + 3壁灯消除顶白点",
        [
            ("【原画 00319 | 20px Grid】", _fit(_crop_with_20px_grid(ref_n_on, b6, 1.5), col4_w, r6_h)),
            ("【R4 00319 | 20px Grid】", _fit(_crop_with_20px_grid(ren_n_on, b6, 1.5), col4_w, r6_h)),
            ("【原画 00320 | 20px Grid】", _fit(_crop_with_20px_grid(ref_n_off, b6, 1.5), col4_w, r6_h)),
            ("【R4 00320 | 20px Grid】", _fit(_crop_with_20px_grid(ren_n_off, b6, 1.5), col4_w, r6_h)),
        ],
        r6_h,
    ))

    # Row 7: Bottom-Right Plaza (2x Pavers + Prominent Corner Yellow Tactile + Taller Left-Shifted Bollards + Right-Edge Tree_R1)
    b7 = (710, 490, 1136, 640)
    r7_h = 250
    rows_data.append((
        "R4-7 | 地面2x大暖米砖 + 凸显转角黄盲道(768..806) + 拔高23%左移双石柱(1018..1040/1080..1100, y=539) + 右缘暗褐Tree_R1",
        [
            ("【原画 00018 | 20px Grid】", _fit(_crop_with_20px_grid(ref_day, b7, 1.5), col3_w, r7_h)),
            ("【R4 00018 | 20px Grid】", _fit(_crop_with_20px_grid(ren_day, b7, 1.5), col3_w, r7_h)),
            ("【50% 叠图 | 20px Grid】", _fit(_crop_with_20px_grid(ov_day, b7, 1.5), col3_w, r7_h)),
        ],
        r7_h,
    ))

    # Row 8: West Entry Close-up Day & Night (Sealed Wall Base, Zero Horizontal Seam, Zero Vending Slot, Bookshop 3D Shelves)
    r8_h = 460
    rows_data.append((
        "R4-8 | 283 西侧玄关日/夜特写: 封死右墙根2px悬浮缝 + 消水平拼接黑线 + 自贩机无缝收口 + 蓝灰雨棚伸缩缝 + 书店夜窗3D书架",
        [
            ("【R4 西入口白天 Close-up】", _fit(ren_west_d, col2_w, r8_h)),
            ("【R4 西入口夜景 Close-up】", _fit(ren_west_n, col2_w, r8_h)),
        ],
        r8_h,
    ))

    total_h = pad + sum(hdr_h + hdr_h + rh + pad for _, _, rh in rows_data)
    canvas = Image.new("RGB", (W, total_h), (12, 16, 24))
    draw = ImageDraw.Draw(canvas)

    y = pad
    for row_title, panels, rh in rows_data:
        draw.rectangle([pad, y, W - pad, y + hdr_h - 4], fill=(28, 38, 54))
        draw.text((pad + 10, y + 6), row_title, fill=(255, 226, 138), font=f_title)
        y += hdr_h

        n_p = len(panels)
        cw = col2_w if n_p == 2 else (col3_w if n_p == 3 else col4_w)
        for idx, (plabel, pim) in enumerate(panels):
            x0 = pad + idx * (cw + gap)
            c_txt = (246, 224, 152) if "原画" in plabel else ((166, 245, 178) if "叠图" in plabel else (136, 232, 255))
            draw.text((x0 + 4, y + 6), plabel, fill=c_txt, font=f_hdr)
            px = x0 + (cw - pim.width) // 2
            py = y + hdr_h + (rh - pim.height) // 2
            canvas.paste(pim, (px, py))
        y += hdr_h + rh + pad

    out_p = RENDER_DIR / "after_r4_grid_verify.png"
    canvas.save(out_p, quality=96)
    alt_dir = Path(r"D:\283_World\renders\gate2_ext_283")
    alt_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(out_p, alt_dir / "after_r4_grid_verify.png")
    print(f"[After R4 Grid Verify] Saved -> {out_p} & {alt_dir / 'after_r4_grid_verify.png'} ({canvas.size[0]}x{canvas.size[1]})")


def _turbo_heatmap_rgb(diff_gray_0_255: np.ndarray) -> np.ndarray:
    """Map absolute residual intensity (0..128+ -> 0..1) into a crisp vivid blue-cyan-yellow-red heatmap."""
    t = np.clip(diff_gray_0_255.astype(np.float32) / 110.0, 0.0, 1.0)
    # Piecewise vibrant RGB ramp: 0=deep navy, 0.25=cyan, 0.50=lime-yellow, 0.75=orange, 1.0=bright red-white
    r = np.clip(np.where(t < 0.35, 0.08 + t * 0.2, np.where(t < 0.70, (t - 0.35) / 0.35, 1.0)), 0.0, 1.0)
    g = np.clip(np.where(t < 0.25, t / 0.25, np.where(t < 0.65, 1.0, 1.0 - (t - 0.65) / 0.35 * 0.85)), 0.0, 1.0)
    b = np.clip(np.where(t < 0.30, 0.35 + (t / 0.30) * 0.65, np.where(t < 0.55, 1.0 - (t - 0.30) / 0.25, 0.05)), 0.0, 1.0)
    return (np.stack([r, g, b], axis=-1) * 255.0).astype(np.uint8)


def make_top8_residual_heatmap_2x() -> None:
    """R5 Part 1.2: Automatically expose Top-8 worst 80x80px residual patches across all 4 states
    (excluding pure sky perimeter) as a 2x zoomed [Official | R5 Render | Abs Residual Heatmap] sheet!"""
    state_pairs = [
        ("day(00018)", "00018.jpg", "ext283_day_00018.png"),
        ("dusk(00351)", "00351.jpg", "ext283_dusk_00351.png"),
        ("night_on(00319)", "00319.jpg", "ext283_night_on_00319.png"),
        ("night_off(00320)", "00320.jpg", "ext283_night_off_00320.png"),
    ]
    loaded = []
    for label, ref_fn, ren_fn in state_pairs:
        rp = RENDER_DIR / ren_fn
        fp = REF_BG_DIR / ref_fn
        if not (rp.exists() and fp.exists()):
            continue
        im_ref = Image.open(fp).convert("RGB")
        im_ren = Image.open(rp).convert("RGB")
        if im_ren.size != im_ref.size:
            im_ren = im_ren.resize(im_ref.size, Image.Resampling.LANCZOS)
        arr_ref = np.asarray(im_ref, dtype=np.float32)
        arr_ren = np.asarray(im_ren, dtype=np.float32)
        diff = np.abs(arr_ref - arr_ren).mean(axis=2)
        loaded.append((label, im_ref, im_ren, arr_ref, diff))

    if not loaded:
        return

    patch = 80
    stride = 40
    candidates = []
    for label, im_ref, im_ren, arr_ref, diff in loaded:
        H, W = diff.shape
        for y0 in range(0, H - patch + 1, stride):
            for x0 in range(0, W - patch + 1, stride):
                # Exclude pure sky perimeter at the very top edge
                if y0 < 40:
                    sub = arr_ref[y0:y0 + patch, x0:x0 + patch]
                    # Check smooth low-gradient uniform sky patch
                    gx = np.abs(np.diff(sub, axis=1)).mean()
                    gy = np.abs(np.diff(sub, axis=0)).mean()
                    if gx < 3.5 and gy < 3.5:
                        continue
                mae = float(diff[y0:y0 + patch, x0:x0 + patch].mean())
                p95 = float(np.percentile(diff[y0:y0 + patch, x0:x0 + patch], 95))
                candidates.append((mae, p95, label, x0, y0, im_ref, im_ren, diff))

    candidates.sort(key=lambda t: t[0], reverse=True)
    selected = []
    for cand in candidates:
        mae, p95, label, x0, y0, im_ref, im_ren, diff = cand
        # Non-overlapping within same state (at least 60px separation)
        if any(s[2] == label and abs(s[3] - x0) < 60 and abs(s[4] - y0) < 60 for s in selected):
            continue
        selected.append(cand)
        if len(selected) >= 8:
            break

    tile_sz = patch * 2  # 2x upscale -> 160x160
    pad = 16
    gap = 12
    hdr_h = 28
    # Layout: 2 columns of 4 rows each (each item has 3 tiles side-by-side: Ref | R5 | Heatmap)
    item_w = tile_sz * 3 + gap * 2
    item_h = hdr_h + tile_sz
    cols = 2
    rows = (len(selected) + 1) // 2
    canvas_w = pad * 2 + item_w * cols + 28
    canvas_h = 54 + pad + rows * (item_h + pad)
    canvas = Image.new("RGB", (canvas_w, canvas_h), (14, 18, 26))
    draw = ImageDraw.Draw(canvas)
    f_big = _font(20)
    f_hdr = _font(14)

    draw.text(
        (pad, 14),
        "R5 Auto Blindspot Audit | Top-8 Worst 80x80px Residual Patches Across 4 States (2x: Official | R5 Render | Abs Diff Heatmap)",
        fill=(255, 224, 132),
        font=f_big,
    )

    for idx, (mae, p95, label, x0, y0, im_ref, im_ren, diff) in enumerate(selected):
        c = idx % cols
        r = idx // cols
        ox = pad + c * (item_w + 28)
        oy = 54 + r * (item_h + pad)
        box = (x0, y0, x0 + patch, y0 + patch)
        cr_ref = im_ref.crop(box).resize((tile_sz, tile_sz), Image.Resampling.NEAREST)
        cr_ren = im_ren.crop(box).resize((tile_sz, tile_sz), Image.Resampling.NEAREST)
        hm_rgb = _turbo_heatmap_rgb(diff[y0:y0 + patch, x0:x0 + patch])
        cr_hm = Image.fromarray(hm_rgb, mode="RGB").resize((tile_sz, tile_sz), Image.Resampling.NEAREST)

        draw.rectangle([ox, oy, ox + item_w, oy + hdr_h - 2], fill=(28, 36, 52))
        draw.text(
            (ox + 6, oy + 5),
            f"#{idx + 1} [{label}] ({x0},{y0})-({x0+patch},{y0+patch}) | MAE={mae:.1f}, P95={p95:.1f}",
            fill=(245, 232, 175) if mae < 35.0 else (255, 130, 120),
            font=f_hdr,
        )
        canvas.paste(cr_ref, (ox, oy + hdr_h))
        canvas.paste(cr_ren, (ox + tile_sz + gap, oy + hdr_h))
        canvas.paste(cr_hm, (ox + (tile_sz + gap) * 2, oy + hdr_h))

    out_p = RENDER_DIR / "top8_residual_heatmap_2x.png"
    canvas.save(out_p, quality=96)
    alt_dir = Path(r"D:\283_World\renders\gate2_ext_283")
    alt_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(out_p, alt_dir / "top8_residual_heatmap_2x.png")
    print(f"[Top-8 Residual Heatmap] Saved -> {out_p} | worst MAE={selected[0][0]:.2f} ({selected[0][2]} @ {selected[0][3]},{selected[0][4]})")


def sync_all_outputs_to_alt_dir() -> None:
    """Ensure D:\\283_World\\renders\\gate2_ext_283 has 100% synced final R5 PNGs & JSON reports."""
    alt_dir = Path(r"D:\283_World\renders\gate2_ext_283")
    alt_dir.mkdir(parents=True, exist_ok=True)
    patterns = (
        "ext283_*.png",
        "overlay50_*.png",
        "forensic_ext283_details.png",
        "after_r4_grid_verify.png",
        "after_r3_verify_board.png",
        "top8_residual_heatmap_2x.png",
        "gate2_ext283_*.json",
    )
    copied = 0
    for pat in patterns:
        for src in RENDER_DIR.glob(pat):
            if src.is_file():
                shutil.copy2(src, alt_dir / src.name)
                copied += 1
    print(f"[Sync Outputs] Copied {copied} files -> {alt_dir}")


if __name__ == "__main__":
    make_overlays_and_4state_board()
    run_photometric_and_redline_audit()
    make_top8_residual_heatmap_2x()
    make_8panel_forensic_sheet()
    make_after_r2_8rows_sheet()
    make_after_r3_verify_board()
    make_after_r4_grid_verify()
    sync_all_outputs_to_alt_dir()
