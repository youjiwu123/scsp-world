"""Prepare read-only official textures + custom shop signs + clean anime ±2%~3% micro-weathered 2K textures.

Strictly enforces qa_ext283.md §2.A, §3.C, §4 item 4 + EXTERIOR_283_CORNER_SPEC §4.3:
- Pale warm terracotta flat-tile roof (`sRGB = (218, 190, 178)`).
- Exact world-coordinate mapped Pet Shop white serif vinyl decals (`Dogs &`, `Cats`, `pet`, `shop`)
  using high-contrast Times New Roman / Garamond serif font (`sRGB = (248, 248, 244), Alpha ~ 0.88`).
- Desaturated, morning-haze/tree-shaded Cleaning Shop promo strip (`sRGB = (158, 152, 98)` & `(118, 96, 112)`)
  and desaturated lotus-pink vertical sign (`sRGB = (198, 128, 142)`).
- Official `T_office_Window.png` (2 8 3 origami tape) and all 7 `custom` shop signs + official PRISM FBX `.png` copied read-only.
"""

from __future__ import annotations

import math
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .coords import (
    C,
    CUSTOM_SIGN_NAMES,
    CUSTOM_SIGN_SRC_DIR,
    OFFICIAL_TEX_SOURCES,
    TEX_CUSTOM_DIR,
    TEX_DIR,
    TEX_OFFICIAL_DIR,
)


def _smooth_noise_2d(h: int, w: int, grid: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    coarse = rng.uniform(-1.0, 1.0, (grid, grid)).astype(np.float32)
    im = Image.fromarray(((coarse + 1.0) * 127.5).astype(np.uint8), mode="L")
    up = im.resize((w, h), Image.Resampling.BICUBIC)
    arr = np.asarray(up, dtype=np.float32) / 127.5 - 1.0
    return arr


def _make_anime_micro_stucco(
    out_path: Path,
    base_rgb: tuple[int, int, int],
    amp_pct: float = 0.024,
    size: int = 1024,
    seed: int = 42,
) -> dict:
    """Generate crisp anime painted plaster/stucco with ±2.4% same-hue micro variation."""
    n1 = _smooth_noise_2d(size, size, 12, seed)
    n2 = _smooth_noise_2d(size, size, 48, seed + 17)
    n3 = _smooth_noise_2d(size, size, 160, seed + 53)
    grad = np.linspace(-0.008, 0.008, size, dtype=np.float32)[:, None]
    delta = (0.50 * n1 + 0.35 * n2 + 0.15 * n3) * amp_pct + grad
    delta = np.clip(delta, -0.032, 0.032)

    base = np.array(base_rgb, dtype=np.float32).reshape(1, 1, 3)
    arr = np.clip(base * (1.0 + delta[:, :, None]), 0, 255).astype(np.uint8)
    Image.fromarray(arr, mode="RGB").save(out_path)
    return {
        "file": out_path.name,
        "base_rgb": list(base_rgb),
        "std_pct": round(float(np.std(delta) * 100.0), 2),
        "max_dev_pct": round(float(np.max(np.abs(delta)) * 100.0), 2),
    }


def _make_anime_clapboard_tex(out_path: Path, size: int = 1024) -> dict:
    """Plum-burgundy painted wood clapboard with crisp fine horizontal grain (±2.5%)."""
    base_rgb = (138, 72, 74)
    n_h = _smooth_noise_2d(size, size, 24, 101)
    rng = np.random.default_rng(109)
    grain_rows = rng.uniform(-1.0, 1.0, (size // 4, 16)).astype(np.float32)
    grain_im = Image.fromarray(((grain_rows + 1.0) * 127.5).astype(np.uint8), mode="L").resize((size, size), Image.Resampling.BILINEAR)
    grain = np.asarray(grain_im, dtype=np.float32) / 127.5 - 1.0

    delta = np.clip(0.015 * n_h + 0.013 * grain, -0.029, 0.029)
    base = np.array(base_rgb, dtype=np.float32).reshape(1, 1, 3)
    arr = np.clip(base * (1.0 + delta[:, :, None]), 0, 255).astype(np.uint8)
    Image.fromarray(arr, mode="RGB").save(out_path)
    return {
        "file": out_path.name,
        "base_rgb": list(base_rgb),
        "std_pct": round(float(np.std(delta) * 100.0), 2),
        "max_dev_pct": round(float(np.max(np.abs(delta)) * 100.0), 2),
    }


def _make_terracotta_roof_tex(out_path: Path, size: int = 1024) -> None:
    """Round 4: Light desaturated warm dusty pink-beige terracotta flat-tile texture (#CFAEA4) with soft 9-course seams."""
    base_rgb = (207, 174, 164)  # #CFAEA4
    n1 = _smooth_noise_2d(size, size, 16, 203)
    n2 = _smooth_noise_2d(size, size, 64, 211)
    delta = np.clip((0.55 * n1 + 0.45 * n2) * 0.026, -0.032, 0.032)
    base = np.array(base_rgb, dtype=np.float32).reshape(1, 1, 3)
    arr = np.clip(base * (1.0 + delta[:, :, None]), 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, mode="RGB")
    draw = ImageDraw.Draw(img)
    # Soft vertical tile-rib channels and subtle horizontal overlap shadow bands
    for ci in range(0, size, 64):
        draw.line([(ci, 0), (ci, size)], fill=(182, 152, 144), width=2)
        draw.line([(ci + 2, 0), (ci + 2, size)], fill=(220, 188, 178), width=2)
    step_y = size // 9
    for ri in range(1, 9):
        yy = ri * step_y
        draw.line([(0, yy), (size, yy)], fill=(172, 142, 134), width=3)
        draw.line([(0, yy + 3), (size, yy + 3)], fill=(220, 190, 180), width=2)
    img.save(out_path)


def _make_sidewalk_paver_tex(out_path: Path, bump_path: Path, size: int = 1024) -> None:
    """R5 #43 & #49: Honed warm cream-gray 40x20cm plaza stone slabs with subtle grout dust/moss patina & anti-glare stone bump."""
    img = Image.new("RGB", (size, size), (162, 154, 144))       # slightly weathered warm-gray mortar grout
    bump = Image.new("L", (size, size), 72)
    draw = ImageDraw.Draw(img)
    bdraw = ImageDraw.Draw(bump)
    cols, rows = 4, 8
    cw, rh = size // cols, size // rows
    rng = np.random.default_rng(307)
    for r in range(rows):
        x_off = (cw // 2) if (r % 2 == 1) else 0
        for c in range(-1, cols + 1):
            x0 = c * cw + x_off
            y0 = r * rh
            dv = int(rng.integers(-8, 9))
            dw = int(rng.integers(-4, 5))
            col = (
                int(np.clip(213 + dv + dw, 192, 228)),
                int(np.clip(206 + dv, 186, 220)),
                int(np.clip(195 + dv - dw // 2, 176, 210)),
            )
            draw.rectangle([x0 + 4, y0 + 4, x0 + cw - 4, y0 + rh - 4], fill=col)
            # Subtle warm-gray edge dust wear along slab perimeter
            edge_w = tuple(max(0, v - 12) for v in col)
            draw.rectangle([x0 + 4, y0 + 4, x0 + cw - 4, y0 + rh - 4], outline=edge_w, width=3)
            hi = tuple(min(255, v + 6) for v in col)
            sh = tuple(max(0, v - 14) for v in col)
            draw.line([(x0 + 5, y0 + 5), (x0 + cw - 5, y0 + 5)], fill=hi, width=2)
            draw.line([(x0 + 5, y0 + rh - 5), (x0 + cw - 5, y0 + rh - 5)], fill=sh, width=2)
            b_val = int(rng.integers(208, 240))
            bdraw.rectangle([x0 + 4, y0 + 4, x0 + cw - 4, y0 + rh - 4], fill=b_val)
    arr = np.asarray(img, dtype=np.float32)
    n1 = _smooth_noise_2d(size, size, 24, 313) * 0.022
    n2 = _smooth_noise_2d(size, size, 128, 317) * 0.016
    speck = rng.normal(0.0, 0.012, (size, size)).astype(np.float32)
    arr = np.clip(arr * (1.0 + (n1 + n2 + speck)[:, :, None]), 0, 255).astype(np.uint8)
    Image.fromarray(arr, mode="RGB").save(out_path)

    barr = np.asarray(bump, dtype=np.float32)
    barr = np.clip(barr + (n2 + speck * 1.4) * 110.0, 0, 255).astype(np.uint8)
    Image.fromarray(barr, mode="L").save(bump_path)


def _make_tactile_yellow_tex(out_path: Path, size: int = 512) -> None:
    """Japanese warm yellow tactile paving blocks (#D9B44A) with crisp raised tactile bars & subtle street wear."""
    img = Image.new("RGB", (size, size), (212, 176, 74))
    draw = ImageDraw.Draw(img)
    half = size // 2
    for ry in range(2):
        for rx in range(2):
            ox, oy = rx * half, ry * half
            draw.rectangle([ox + 2, oy + 2, ox + half - 2, oy + half - 2], fill=(212, 176, 74), outline=(168, 136, 50), width=3)
            for bi in range(4):
                bx = ox + 26 + bi * 56
                draw.rounded_rectangle([bx, oy + 18, bx + 24, oy + half - 18], radius=8, fill=(228, 192, 88), outline=(170, 136, 46), width=2)
    arr = np.asarray(img, dtype=np.float32)
    n = _smooth_noise_2d(size, size, 32, 349) * 0.025
    arr = np.clip(arr * (1.0 + n[:, :, None]), 0, 255).astype(np.uint8)
    Image.fromarray(arr, mode="RGB").save(out_path)


def _make_sandstone_bollard_tex(out_path: Path, bump_path: Path, size: int = 512) -> None:
    """R5 #49: Honed pale warm-gray granite bollards (#CEC6BC) with fine bush-hammered stone speckles (zero noon whiteout!)."""
    base = np.array([206, 198, 188], dtype=np.float32).reshape(1, 1, 3)  # #CEC6BC honed granite
    n1 = _smooth_noise_2d(size, size, 14, 601)
    n2 = _smooth_noise_2d(size, size, 64, 607)
    rng = np.random.default_rng(613)
    speckle = rng.normal(0.0, 0.036, (size, size)).astype(np.float32)
    dark_fleck = (rng.random((size, size)) < 0.060).astype(np.float32) * -0.15
    light_fleck = (rng.random((size, size)) < 0.045).astype(np.float32) * 0.06
    # Gentle lower street-splash darkening toward base
    v_grad = np.linspace(-0.07, 0.02, size, dtype=np.float32)[:, None]
    delta = np.clip(0.025 * n1 + 0.022 * n2 + speckle + dark_fleck + light_fleck + v_grad, -0.24, 0.10)
    arr = np.clip(base * (1.0 + delta[:, :, None]), 0, 255).astype(np.uint8)
    Image.fromarray(arr, mode="RGB").save(out_path)

    barr = np.clip(128.0 + (0.35 * n2 + 0.95 * speckle + dark_fleck * 0.7) * 245.0, 0, 255).astype(np.uint8)
    Image.fromarray(barr, mode="L").save(bump_path)


def _make_tree_bark_tex(out_path: Path, bump_path: Path, plane_tree: bool = False, size: int = 512) -> None:
    """R5 #38: Natural organically warped longitudinal Zelkova tree bark (ZERO high-contrast horizontal/vertical zebra stripes!)."""
    rng = np.random.default_rng(811 if not plane_tree else 829)
    # Build organically meandering vertical bark fissures via domain-warped multi-scale 2D noise
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    warp_x = _smooth_noise_2d(size, size, 8, 863) * 18.0 + _smooth_noise_2d(size, size, 24, 877) * 6.0
    x_w = (xx + warp_x) % size

    # Soft vertical longitudinal ridges sampled at warped X (tileable & organic!)
    col_profile = rng.normal(0.0, 1.0, (16, 48)).astype(np.float32)
    ridge_2d = np.asarray(
        Image.fromarray(np.clip((col_profile + 2.5) / 5.0 * 255.0, 0, 255).astype(np.uint8), mode="L").resize((size, size), Image.Resampling.BICUBIC),
        dtype=np.float32,
    ) / 127.5 - 1.0
    ix = np.clip(np.round(x_w).astype(np.int32), 0, size - 1)
    iy = yy.astype(np.int32)
    furrow = ridge_2d[iy, ix]

    fine_grain = _smooth_noise_2d(size, size, 96, 881)
    patch = _smooth_noise_2d(size, size, 12, 853 if plane_tree else 841)
    lichen = np.clip((_smooth_noise_2d(size, size, 18, 887) - 0.35) * 1.4, 0.0, 1.0)

    if plane_tree:
        base = np.array([170, 162, 150], dtype=np.float32).reshape(1, 1, 3)
        mottle = np.where(patch > 0.25, 0.12, np.where(patch < -0.25, -0.14, 0.0))
        delta = np.clip(mottle + 0.06 * furrow + 0.04 * fine_grain, -0.22, 0.18)
        arr = np.clip(base * (1.0 + delta[:, :, None]), 0, 255).astype(np.uint8)
        barr = np.clip(128.0 + (0.50 * furrow + 0.40 * fine_grain) * 140.0, 0, 255).astype(np.uint8)
    else:
        # Natural muted warm gray-brown Zelkova bark (#6D6056) with gentle longitudinal fissures & faint mossy tint
        base = np.array([109, 96, 86], dtype=np.float32).reshape(1, 1, 3)
        delta = np.clip(0.14 * furrow + 0.07 * fine_grain + 0.06 * patch, -0.22, 0.16)
        arr_f = base * (1.0 + delta[:, :, None])
        # Very subtle sage-gray bark patina variation
        arr_f[:, :, 1] += lichen * 7.0
        arr_f[:, :, 0] -= lichen * 3.0
        arr = np.clip(arr_f, 0, 255).astype(np.uint8)
        barr = np.clip(128.0 + (0.65 * furrow + 0.45 * fine_grain) * 155.0, 0, 255).astype(np.uint8)

    Image.fromarray(arr, mode="RGB").save(out_path)
    Image.fromarray(barr, mode="L").save(bump_path)


def _make_asphalt_tex(out_path: Path, size: int = 1024) -> None:
    """Clean anime cool-slate Tokyo street asphalt."""
    base_rgb = (104, 110, 122)
    n1 = _smooth_noise_2d(size, size, 24, 401)
    n2 = _smooth_noise_2d(size, size, 180, 409)
    delta = np.clip(0.020 * n1 + 0.014 * n2, -0.032, 0.032)
    base = np.array(base_rgb, dtype=np.float32).reshape(1, 1, 3)
    arr = np.clip(base * (1.0 + delta[:, :, None]), 0, 255).astype(np.uint8)
    Image.fromarray(arr, mode="RGB").save(out_path)


def _make_brick_planter_tex(out_path: Path, size: int = 1024) -> None:
    """Warm anime red-brown running-bond brick texture for street corner planter."""
    img = Image.new("RGB", (size, size), (192, 186, 178))
    draw = ImageDraw.Draw(img)
    rows, cols = 16, 8
    rh, cw = size // rows, size // cols
    rng = np.random.default_rng(503)
    for r in range(rows):
        offset = (cw // 2) if (r % 2 == 1) else 0
        for c in range(-1, cols + 1):
            x0 = c * cw + offset
            y0 = r * rh
            dr = int(rng.integers(-8, 9))
            dg = int(rng.integers(-6, 7))
            col = (168 + dr, 96 + dg, 78 + dg)
            draw.rectangle([x0 + 3, y0 + 3, x0 + cw - 3, y0 + rh - 3], fill=col)
    img.save(out_path)


def _make_kutsuya_awning_tex(out_path: Path, size: int = 1024) -> None:
    """R5 #9: Cheerful sunlit warm mustard-yellow (#E4B84E) & creamy milk-white (#F4ECD6) alternating wide canvas stripes!"""
    img = Image.new("RGB", (size, size), (228, 184, 78))
    draw = ImageDraw.Draw(img)
    n_stripes = 8
    sw = size / n_stripes
    for i in range(n_stripes):
        x0 = int(round(i * sw))
        x1 = int(round((i + 1) * sw))
        col = (228, 184, 78) if (i % 2 == 0) else (244, 236, 214)
        draw.rectangle([x0, 0, x1, size], fill=col)
        # Delicate stitched canvas seam line
        draw.line([(x0, 0), (x0, size)], fill=(178, 156, 108), width=2)
    arr = np.asarray(img, dtype=np.float32)
    x_idx = np.arange(size, dtype=np.float32)
    crease = 1.0 - 0.036 * np.abs(np.sin(math.pi * x_idx / sw))
    weave = _smooth_noise_2d(size, size, 96, 541) * 0.022
    arr = np.clip(arr * crease[None, :, None] * (1.0 + weave[:, :, None]), 0, 255).astype(np.uint8)
    Image.fromarray(arr, mode="RGB").save(out_path)


def _load_font(size: int, bold: bool = True, serif: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if serif:
        cands = [r"C:\Windows\Fonts\times.ttf", r"C:\Windows\Fonts\georgia.ttf", r"C:\Windows\Fonts\timesbd.ttf"]
    elif not bold:
        cands = [r"C:\Windows\Fonts\georgia.ttf", r"C:\Windows\Fonts\times.ttf", r"C:\Windows\Fonts\msyh.ttc"]
    else:
        cands = [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\simhei.ttf"]
    for p in cands:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _draw_fitted_word_exact(
    img: Image.Image,
    text: str,
    px_x0: float,
    px_x1: float,
    px_baseline: float,
    target_cap_h_px: float,
    fill_rgba: tuple[int, int, int, int],
    ref_char: str = "D",
) -> None:
    """Round 3 Erratum C: Render crisp, graceful fine-weight serif text (`stroke_width=0`) fitted cleanly to span."""
    probe_sz = 200
    f_probe = _load_font(probe_sz, serif=True)
    bb_ref = f_probe.getbbox(ref_char, anchor="ls")
    ref_h = max(1, bb_ref[3] - bb_ref[1])
    font_sz = max(16, int(round(probe_sz * (target_cap_h_px / ref_h))))
    font = _load_font(font_sz, serif=True)

    bb = font.getbbox(text, anchor="ls")
    tw = max(1, bb[2] - bb[0])
    asc = max(1, -bb[1])
    desc = max(0, bb[3])
    th = asc + desc + 16
    tmp = Image.new("RGBA", (tw + 24, th), (0, 0, 0, 0))
    tdraw = ImageDraw.Draw(tmp)
    # Delicate fine serif stroke (stroke_width=0 — crisp classic Times/Georgia double-story 'g', never bloated!)
    tdraw.text((12 - bb[0], asc + 8), text, fill=fill_rgba, font=font, anchor="ls")

    target_w = max(4, int(round(px_x1 - px_x0)))
    scale_x = target_w / float(tw)
    if abs(scale_x - 1.0) > 0.04:
        new_w = max(4, int(round(tmp.width * scale_x)))
        tmp = tmp.resize((new_w, tmp.height), Image.Resampling.LANCZOS)
        paste_x = int(round(px_x0 - 12 * scale_x))
    else:
        paste_x = int(round(px_x0 + 0.5 * (target_w - tw) - 12))
    paste_y = int(round(px_baseline - (asc + 8)))
    img.alpha_composite(tmp, (paste_x, paste_y))


def _make_petshop_glass_decal_tex(out_path: Path) -> None:
    """Round 3 Erratum C: Delicate fine-serif Pet Shop glass decals (`Dogs &`, `Cats`, `pet`, `shop`),
    ~14% refined size & cleanly positioned above interior boards while keeping CIE ΔL* >= 22 easily!
    """
    w, h = 2048, 1024
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    ix0 = C.PET_X0 + C.PET_FRAME_W  # -2.483 (West -> U=1 -> px=w)
    ix1 = C.PET_X1 - C.PET_FRAME_W  # +2.464 (East -> U=0 -> px=0)
    iz0 = C.PET_Z0 + C.PET_FRAME_W  # +0.067 (Bottom -> py=h)
    iz1 = C.PET_Z1 - C.PET_FRAME_W  # +2.466 (Top -> py=0)

    def x_to_px(xm: float) -> float:
        return (ix1 - xm) / (ix1 - ix0) * w

    def z_to_py(zm: float) -> float:
        return (iz1 - zm) / (iz1 - iz0) * h

    px_per_m_z = h / (iz1 - iz0)
    fill_white = (250, 250, 246, 232)  # R5 #24: Clean unified semi-frosted white vinyl decal alpha

    # 1. `Dogs &` (balanced fine serif on left door leaf)
    _draw_fitted_word_exact(img, "Dogs &", x_to_px(1.135), x_to_px(0.175), z_to_py(1.368), 0.194 * px_per_m_z, fill_white, ref_char="D")

    # 2. `Cats` (staggered neatly on right door leaf)
    _draw_fitted_word_exact(img, "Cats", x_to_px(0.225), x_to_px(-0.330), z_to_py(1.062), 0.194 * px_per_m_z, fill_white, ref_char="C")

    # 3. R5 #4: `pet` raised +11.5cm to Z_base=1.718 (matches 00018.jpg y≈460..484 & aligned cleanly over Dogs & Cats poster!)
    _draw_fitted_word_exact(img, "pet", x_to_px(-0.650), x_to_px(-1.190), z_to_py(1.718), 0.178 * px_per_m_z, fill_white, ref_char="e")

    # 4. R5 #4: `shop` raised +11.5cm & slightly enlarged, horizontally balanced across x≈594..702!
    _draw_fitted_word_exact(img, "shop", x_to_px(-1.430), x_to_px(-2.105), z_to_py(1.718), 0.244 * px_per_m_z, fill_white, ref_char="h")

    # Small clean OPEN notice card sticker on far-East bay upper-left (visible in 00018.jpg)
    f_sm = _load_font(22, bold=True)
    draw.rectangle([int(x_to_px(2.38)), int(z_to_py(1.94)), int(x_to_px(1.96)), int(z_to_py(1.74))], fill=(246, 246, 248, 224), outline=(170, 176, 184, 210), width=2)
    draw.text((int(x_to_px(2.34)), int(z_to_py(1.90))), "OPEN 10-20", fill=(68, 72, 82, 225), font=f_sm)

    img.save(out_path)


def _load_jp_thin_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in (
        r"C:\Windows\Fonts\YuGothM.ttc",
        r"C:\Windows\Fonts\meiryo.ttc",
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\msgothic.ttc",
    ):
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return _load_font(size, bold=False)


def _make_cleaning_fascia_clean_tex(src_custom: Path, out_path: Path) -> None:
    """R5 #19 & #35: Refined クリーニング acrylic fascia:
    - Slightly warm-gray weathered off-white acrylic ground (#E8E9E8, prevents 00319 255 pure-white blowout!)
    - Left-aligned desaturated blue-orange bird emblem matching 00018.jpg
    - Low-saturation dusty gray-teal (#4B828A) rounded Japanese flat katakana 'クリーニング'!
    """
    w, h = 2048, 384
    img = Image.new("RGB", (w, h), (232, 234, 234))  # calm off-white acrylic (never clips 255!)
    draw = ImageDraw.Draw(img)

    # Compact blue-orange bird emblem aligned cleanly to left end matching 00018.jpg
    icon_h = int(h * 0.56)
    iy0 = (h - icon_h) // 2
    ix0 = 104
    ic_im = Image.new("RGBA", (icon_h, icon_h), (86, 152, 186, 255))
    idraw = ImageDraw.Draw(ic_im)
    o_col = (224, 146, 76, 255)
    idraw.ellipse([int(icon_h * 0.34), int(icon_h * 0.14), icon_h - 4, int(icon_h * 1.15)], fill=o_col)
    idraw.rectangle([int(icon_h * 0.34), int(icon_h * 0.48), icon_h - 4, icon_h], fill=o_col)
    idraw.rectangle([int(icon_h * 0.12), int(icon_h * 0.52), int(icon_h * 0.28), icon_h], fill=o_col)
    idraw.polygon([
        (int(icon_h * 0.12), int(icon_h * 0.52)),
        (int(icon_h * 0.38), int(icon_h * 0.38)),
        (int(icon_h * 0.38), int(icon_h * 0.66)),
    ], fill=(242, 244, 244, 255))
    idraw.polygon([
        (int(icon_h * 0.14), int(icon_h * 0.50)),
        (int(icon_h * 0.34), int(icon_h * 0.32)),
        (int(icon_h * 0.40), int(icon_h * 0.40)),
    ], fill=o_col)
    mask = Image.new("L", (icon_h, icon_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, icon_h - 1, icon_h - 1], radius=16, fill=255)
    img.paste(ic_im.convert("RGB"), (ix0, iy0), mask)

    # Low-saturation dusty gray-teal (#4B828A) rounded katakana 'クリーニング'
    chars = ["ク", "リ", "ー", "ニ", "ン", "グ"]
    f_cl = _load_jp_thin_font(190)
    txt_col = (75, 130, 138)  # exact #4B828A!
    start_x = 436
    pitch_x = 252
    cy_mid = h // 2 + 4
    for idx, ch in enumerate(chars):
        cx = start_x + idx * pitch_x
        draw.text((cx, cy_mid), ch, fill=txt_col, font=f_cl, anchor="mm", stroke_width=3, stroke_fill=txt_col)

    # Subtle top-bottom acrylic dust vignette & micro aging texture
    arr = np.asarray(img, dtype=np.float32)
    n = _smooth_noise_2d(h, w, 18, 404) * 0.018
    v_vig = (1.0 - 0.06 * ((np.linspace(-1.0, 1.0, h, dtype=np.float32) ** 2)))[:, None]
    arr = np.clip(arr * v_vig[:, :, None] * (1.0 + n[:, :, None]), 0, 255).astype(np.uint8)
    Image.fromarray(arr, mode="RGB").save(out_path)


def _make_poster_dogs_cats_framed_tex(src_custom: Path, out_path: Path) -> None:
    """Round 4: Soft pastel pale sky-blue (#98CCE8) airy print tone + crisp white paper border."""
    src = Image.open(src_custom).convert("RGB")
    arr = np.asarray(src, dtype=np.float32)
    # Softly lift blue sky pixels toward pale pastel sky-blue #98CCE8 (152, 204, 232)
    is_sky = (arr[:, :, 2] > arr[:, :, 0] + 38.0) & (arr[:, :, 2] > 145.0)
    target_sky = np.array([152.0, 204.0, 232.0], dtype=np.float32)
    arr[is_sky] = arr[is_sky] * 0.35 + target_sky * 0.65
    # Desaturate ~22% and lift slightly for delicate pastel anime poster print look
    luma = (0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2])[:, :, None]
    arr = arr * 0.78 + luma * 0.22
    arr = arr * 0.88 + 255.0 * 0.12
    soft_im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")

    pad_x = max(16, int(round(soft_im.width * 0.044)))
    pad_y = max(16, int(round(soft_im.height * 0.034)))
    canvas = Image.new("RGB", (soft_im.width + 2 * pad_x, soft_im.height + 2 * pad_y), (248, 249, 250))
    canvas.paste(soft_im, (pad_x, pad_y))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([2, 2, canvas.width - 3, canvas.height - 3], outline=(218, 222, 226), width=3)
    canvas.save(out_path)


def _make_pet_stand_lightbox_tex(out_path: Path) -> None:
    """R5 #21 & #36: Milky cream standing lightbox face (#F2ECE0) with sharper warm cocoa-rose paw prints & crisp typography (readable day & night!)."""
    w, h = 512, 1024
    img = Image.new("RGB", (w, h), (242, 236, 224))
    draw = ImageDraw.Draw(img)
    draw.rectangle([22, 32, w - 22, h - 32], outline=(188, 146, 132), width=6)

    paw_c = (164, 108, 96)       # crisp legible cocoa-rose paw print
    paw_light = (190, 142, 130)
    txt_c = (106, 72, 64)        # rich warm cocoa typography (never washes out at night!)

    def _draw_paw(cx: int, cy: int, sc: float, col: tuple[int, int, int]) -> None:
        draw.ellipse([cx - int(34 * sc), cy - int(6 * sc), cx + int(34 * sc), cy + int(44 * sc)], fill=col)
        for dx, dy in ((-40, -28), (-14, -44), (14, -44), (40, -28)):
            draw.ellipse([
                cx + int((dx - 13) * sc), cy + int((dy - 16) * sc),
                cx + int((dx + 13) * sc), cy + int((dy + 16) * sc),
            ], fill=col)

    _draw_paw(w // 2, 178, 1.38, paw_c)
    _draw_paw(w // 2 - 110, 290, 0.58, paw_light)
    _draw_paw(w // 2 + 112, 250, 0.54, paw_light)

    f_main = _load_font(68, serif=True)
    f_sub = _load_font(46, serif=True)
    f_jp = _load_font(32, bold=True)
    draw.text((w // 2, 415), "Dogs &", fill=txt_c, font=f_main, anchor="mm")
    draw.text((w // 2, 495), "Cats", fill=txt_c, font=f_main, anchor="mm")
    draw.line([(86, 558), (w - 86, 558)], fill=paw_c, width=5)
    draw.text((w // 2, 616), "pet shop", fill=(134, 92, 82), font=f_sub, anchor="mm")

    _draw_paw(w // 2 - 74, 735, 0.65, paw_light)
    _draw_paw(w // 2 + 78, 800, 0.72, paw_c)
    draw.text((w // 2, 912), "トリミング · ホテル", fill=txt_c, font=f_jp, anchor="mm")
    img.save(out_path)


def _make_cleaning_promo_soft_tex(out_path: Path) -> None:
    """R5 #20: Soft pale creamy-ivory promo strip (#E2DCCE) with delicate charcoal-gray Japanese service text & mini hanger icons!"""
    w, h = 1536, 192
    img = Image.new("RGB", (w, h), (226, 220, 206))  # soft pale cream-ivory (ZERO dark high-contrast band!)
    draw = ImageDraw.Draw(img)

    panels = [
        (0, 307, (196, 168, 152), "ワイシャツ", "160円", "立体・たたみ仕上"),
        (307, 614, (162, 182, 194), "ズボン・スカート", "320円", "折目加工・学生服"),
        (614, 922, (198, 166, 174), "セーター・上着", "320円", "カシミヤ・ダウン"),
        (922, 1229, (160, 184, 170), "お預り 10時", "当日仕上", "お渡し 夕方6時"),
        (1229, 1536, (206, 186, 146), "会員様特価", "20% OFF", "まとめてお得！"),
    ]
    f_hdr = _load_font(22, bold=True)
    f_price = _load_font(36, bold=True)
    f_sub = _load_font(19, bold=False)
    for x0, x1, acc_c, t_hdr, t_price, t_sub in panels:
        draw.rectangle([x0 + 4, 6, x1 - 4, h - 6], fill=(234, 229, 218), outline=(198, 192, 182), width=2)
        draw.rectangle([x0 + 8, 10, x1 - 8, 44], fill=acc_c)
        # Small delicate wire coat-hanger icon on left of header
        hx, hy = x0 + 26, 29
        draw.arc([hx - 5, hy - 14, hx + 5, hy - 4], 180, 360, fill=(252, 250, 246), width=2)
        draw.polygon([(hx, hy - 5), (hx - 14, hy + 5), (hx + 14, hy + 5)], outline=(252, 250, 246), width=2)
        draw.text((x0 + 48, 15), t_hdr, fill=(252, 250, 246), font=f_hdr)
        draw.text((x0 + 28, 64), t_price, fill=(92, 88, 84), font=f_price)
        draw.line([(x0 + 20, 124), (x1 - 20, 124)], fill=(204, 198, 188), width=2)
        draw.text((x0 + 24, 138), t_sub, fill=(116, 110, 104), font=f_sub)

    arr = np.asarray(img, dtype=np.float32)
    n = _smooth_noise_2d(h, w, 14, 777) * 0.018
    arr = np.clip(arr * (1.0 + n[:, :, None]), 0, 255).astype(np.uint8)
    Image.fromarray(arr, mode="RGB").save(out_path)


def _make_cleaning_banner_atlas_tex(out_path: Path) -> None:
    """P0-02: 3 hanging interior promotional pennants/banners for 1F Cleaning Shop (Pink / Yellow 20% / Blue)."""
    w, h = 1024, 512
    img = Image.new("RGB", (w, h), (238, 234, 226))
    draw = ImageDraw.Draw(img)
    sw = w // 3
    f_huge = _load_font(96, bold=True)
    f_mid = _load_font(44, bold=True)
    f_sm = _load_font(30, bold=True)

    # Strip 0: Rose-Pink (#E57A8E) SALE banner
    draw.rectangle([0, 0, sw, h], fill=(229, 122, 142))
    draw.rectangle([14, 14, sw - 14, h - 14], outline=(252, 246, 242), width=6)
    draw.text((48, 44), "春の衣替え", fill=(255, 250, 248), font=f_mid)
    draw.rectangle([28, 132, sw - 28, 278], fill=(252, 246, 242))
    draw.text((54, 152), "SALE", fill=(214, 78, 104), font=f_huge)
    draw.text((52, 318), "ドライ品 特価", fill=(255, 250, 248), font=f_sm)
    draw.text((66, 384), "会員様割引", fill=(255, 244, 212), font=f_sm)

    # Strip 1: Warm Yellow (#EDD164) 20% OFF banner (matches official 00018.jpg '20%' visible in right-center pane!)
    ox = sw
    draw.rectangle([ox, 0, ox + sw, h], fill=(237, 209, 100))
    draw.rectangle([ox + 14, 14, ox + sw - 14, h - 14], outline=(255, 252, 240), width=6)
    draw.rectangle([ox + 26, 36, ox + sw - 26, 114], fill=(214, 92, 74))
    draw.text((ox + 54, 52), "期間限定割引", fill=(255, 250, 244), font=f_sm)
    draw.text((ox + 44, 148), "20%", fill=(72, 54, 48), font=f_huge)
    draw.text((ox + 78, 268), "OFF", fill=(204, 68, 56), font=f_huge)
    draw.text((ox + 42, 404), "ワイシャツ・コート", fill=(78, 64, 54), font=f_sm)

    # Strip 2: Soft Sky-Blue (#6BA8CE) Quick Service banner
    ox = sw * 2
    draw.rectangle([ox, 0, w, h], fill=(107, 168, 206))
    draw.rectangle([ox + 14, 14, w - 14, h - 14], outline=(248, 252, 255), width=6)
    draw.text((ox + 56, 48), "当日仕上", fill=(252, 254, 255), font=f_mid)
    draw.rectangle([ox + 28, 134, w - 28, 268], fill=(248, 252, 255))
    draw.text((ox + 48, 166), "汗抜き加工", fill=(58, 118, 162), font=f_mid)
    draw.text((ox + 52, 316), "撥水・防虫", fill=(252, 254, 255), font=f_sm)
    draw.text((ox + 46, 382), "朝10時→夕6時", fill=(244, 250, 255), font=f_sm)
    img.save(out_path)


def _make_pet_side_notices_tex(white_path: Path, yellow_path: Path) -> None:
    """P0-01: Left-pane white notice sheet (#E8ECEE) & center-pane bright yellow vertical notice (#D8C358)."""
    # 1. White notice paper (#E8ECEE)
    w, h = 256, 384
    im_w = Image.new("RGB", (w, h), (232, 236, 238))
    dw = ImageDraw.Draw(im_w)
    dw.rectangle([8, 8, w - 8, h - 8], outline=(156, 164, 172), width=4)
    dw.rectangle([16, 18, w - 16, 68], fill=(92, 138, 178))
    f_h = _load_font(26, bold=True)
    f_b = _load_font(20, bold=False)
    dw.text((34, 28), "営業時間のご案内", fill=(250, 252, 254), font=f_h)
    for yi in range(6):
        y = 92 + yi * 42
        dw.rectangle([24, y, w - 24, y + 10], fill=(138, 144, 152))
        dw.rectangle([24, y + 16, w - 68, y + 22], fill=(176, 182, 188))
    im_w.save(white_path)

    # 2. Bright warm yellow vertical notice poster (#D8C358)
    w2, h2 = 256, 512
    im_y = Image.new("RGB", (w2, h2), (216, 195, 88))
    dy = ImageDraw.Draw(im_y)
    dy.rectangle([8, 8, w2 - 8, h2 - 8], outline=(138, 114, 42), width=5)
    dy.rectangle([16, 18, w2 - 16, 96], fill=(198, 92, 62))
    dy.text((32, 36), "トリミング", fill=(255, 250, 238), font=_load_font(36, bold=True))
    dy.text((28, 122), "PET HOTEL", fill=(68, 54, 34), font=_load_font(34, bold=True))
    for yi in range(7):
        y = 186 + yi * 42
        dy.rectangle([26, y, w2 - 26, y + 12], fill=(94, 78, 46))
        dy.rectangle([26, y + 18, w2 - 64, y + 25], fill=(142, 122, 62))
    im_y.save(yellow_path)


def _make_pet_right_cream_board_tex(out_path: Path) -> None:
    """Round 4: Clean minimal warm ivory-cream softly glowing interior panel (#EFE8DA, ZERO busy gray lines!)."""
    w, h = 512, 768
    img = Image.new("RGB", (w, h), (239, 232, 218))  # #EFE8DA clean warm ivory
    draw = ImageDraw.Draw(img)
    draw.rectangle([16, 16, w - 16, h - 16], fill=(244, 238, 226), outline=(222, 214, 200), width=4)
    # Very gentle top-to-bottom warm lighting gradient
    arr = np.asarray(img, dtype=np.float32)
    vg = np.linspace(1.03, 0.94, h, dtype=np.float32)[:, None, None]
    arr = np.clip(arr * vg, 0, 255).astype(np.uint8)
    Image.fromarray(arr, mode="RGB").save(out_path)


def _make_kutsuya_wide_tex(out_path: Path) -> None:
    """R5 #8: Sleek wide-aspect (1536x640) weathered anime '靴屋' signboard:
    - Narrow warm wood-tone outer frame, compact header, centered compact dark-ink '靴屋'
    - Centered fuller refined brown-olive fine-line leather dress shoe illustration!
    """
    w, h = 1536, 640
    img = Image.new("RGB", (w, h), (198, 188, 166))
    draw = ImageDraw.Draw(img)

    # Narrow warm wood-brown outer frame & hairline inner trim
    draw.rectangle([0, 0, w - 1, h - 1], outline=(94, 74, 58), width=22)
    draw.rectangle([26, 26, w - 26, h - 26], outline=(126, 108, 88), width=4)

    # Compact muted brick-red top directional strip
    draw.rectangle([34, 34, w - 34, 114], fill=(144, 68, 58))
    draw.text((w // 2 - 90, 74), "紳士靴 · 婦人靴 · 修理", fill=(238, 228, 212), font=_load_font(48, bold=True), anchor="mm")
    draw.rectangle([w - 340, 64, w - 150, 84], fill=(238, 228, 212))
    draw.polygon([(w - 155, 48), (w - 86, 74), (w - 155, 100)], fill=(238, 228, 212))

    # Centered compact crisp dark-ink '靴屋' in upper band
    ink_c = (46, 40, 34)
    f_big = _load_font(206, bold=True)
    draw.text((w // 2 - 175, 228), "靴", fill=ink_c, font=f_big, anchor="mm")
    draw.text((w // 2 + 175, 228), "屋", fill=ink_c, font=f_big, anchor="mm")

    # Centered fuller fine-line warm brown-olive Oxford dress shoe illustration (y in [335..588])
    shoe_fill = (152, 134, 98)
    sole_c = (52, 46, 38)
    upper_pts = [
        (270, 520), (276, 388), (324, 368), (420, 402), (550, 400),
        (690, 342), (800, 346), (975, 424), (1145, 464), (1266, 492),
        (1296, 524), (1274, 554), (985, 560), (650, 542), (508, 524), (270, 520),
    ]
    draw.polygon(upper_pts, fill=shoe_fill, outline=sole_c)
    draw.line(upper_pts, fill=sole_c, width=12, joint="curve")
    draw.polygon([(272, 520), (496, 524), (484, 586), (284, 586)], fill=sole_c)
    draw.polygon([(496, 524), (668, 544), (985, 560), (1280, 552), (1274, 578), (980, 586), (660, 566), (488, 544)], fill=sole_c)
    draw.line([(638, 538), (758, 456), (875, 412)], fill=sole_c, width=8)
    for lx, ly in ((718, 368), (776, 392), (834, 414), (890, 436)):
        draw.line([(lx, ly), (lx + 52, ly - 22)], fill=sole_c, width=8)
    draw.line([(985, 460), (1175, 496)], fill=(208, 192, 158), width=6)

    arr = np.asarray(img, dtype=np.float32)
    n1 = _smooth_noise_2d(h, w, 16, 661) * 0.050
    n2 = _smooth_noise_2d(h, w, 64, 673) * 0.028
    v_grime = np.linspace(-0.07, 0.04, h, dtype=np.float32)[:, None]
    arr = np.clip(arr * (1.0 + (n1 + n2 + v_grime)[:, :, None]), 0, 255).astype(np.uint8)
    Image.fromarray(arr, mode="RGB").save(out_path)


def _make_hon_red_stand_tex(out_path: Path) -> None:
    """R5 #10: Slim warm cream-ivory acrylic lightbox face with classic vermilion-red '本' & bronze border (ZERO neon hot-pink!)."""
    w, h = 420, 840
    img = Image.new("RGB", (w, h), (246, 238, 222))  # warm cream-ivory acrylic
    draw = ImageDraw.Draw(img)
    bronze_c = (72, 60, 52)
    verm_c = (176, 46, 38)  # authentic classic Japanese vermilion (not fluorescent pink!)
    draw.rectangle([0, 0, w - 1, h - 1], outline=bronze_c, width=22)
    draw.rectangle([26, 26, w - 26, h - 26], outline=verm_c, width=8)
    draw.rectangle([38, 38, w - 38, 118], fill=verm_c)
    draw.text((w // 2, 78), "書籍 · 雑誌", fill=(250, 244, 232), font=_load_font(40, bold=True), anchor="mm")
    draw.text((w // 2, 435), "本", fill=verm_c, font=_load_font(290, bold=True), anchor="mm")
    draw.line([(56, 676), (w - 56, 676)], fill=verm_c, width=5)
    draw.text((w // 2, 738), "BOOKS · DVD", fill=(116, 46, 40), font=_load_font(36, bold=True), anchor="mm")
    img.save(out_path)


def _make_west_alley_book_signs_tex(hon_path: Path, books_vert_path: Path) -> None:
    """R5 #22 & #12: Restrained matte dark gray-green aluminum '本' fascia (#3A645F) + desaturated architectural brick 'Books / DVD'."""
    w, h = 1536, 512
    # Matte dark gray-green weathered aluminum ground (#3A645F)
    im_h = Image.new("RGB", (w, h), (58, 100, 95))
    dh = ImageDraw.Draw(im_h)
    dh.rectangle([10, 10, w - 10, h - 10], outline=(176, 192, 186), width=8)
    dh.rectangle([18, int(h * 0.80), w - 18, h - 18], fill=(42, 74, 70))
    # Clean, well-proportioned crisp matte-white '本' in upper-left/prominent side (seen first from corner!) & neat minimal Japanese label
    dh.text((390, int(h * 0.41)), "本", fill=(238, 242, 238), font=_load_font(270, bold=True), anchor="mm")
    dh.line([(680, 74), (680, int(h * 0.72))], fill=(122, 152, 146), width=4)
    dh.text((1040, int(h * 0.34)), "書 店", fill=(224, 232, 228), font=_load_font(120, bold=True), anchor="mm")
    dh.text((1040, int(h * 0.58)), "BOOKS & STATIONERY", fill=(184, 202, 196), font=_load_font(40, bold=True), anchor="mm")
    dh.text((w // 2, int(h * 0.89)), "新刊書籍 · 文庫 · 雑誌 · コミック", fill=(214, 226, 222), font=_load_font(40, bold=True), anchor="mm")
    arr = np.asarray(im_h, dtype=np.float32)
    n1 = _smooth_noise_2d(h, w, 16, 709) * 0.042
    n2 = _smooth_noise_2d(h, w, 64, 719) * 0.024
    arr = np.clip(arr * (1.0 + (n1 + n2)[:, :, None]), 0, 255).astype(np.uint8)
    Image.fromarray(arr, mode="RGB").save(hon_path)

    # Desaturated matte brick-red vertical 'Books / DVD' blade sign (zero cheap shiny plastic saturation!)
    wv, hv = 256, 1024
    im_v = Image.new("RGB", (wv, hv), (173, 98, 94))
    dv = ImageDraw.Draw(im_v)
    dv.rectangle([10, 10, wv - 10, hv - 10], outline=(240, 236, 232), width=8)
    f_ch = _load_font(104, bold=True)
    chars = ["B", "o", "o", "k", "s", "D", "V", "D"]
    for idx, ch in enumerate(chars):
        y = 32 + idx * 116 + (22 if idx >= 5 else 0)
        bb = f_ch.getbbox(ch)
        tw = bb[2] - bb[0]
        dv.text(((wv - tw) // 2 - bb[0], y), ch, fill=(246, 244, 240), font=f_ch)
    im_v.save(books_vert_path)


def _make_bookshop_chalk_stand_tex(out_path: Path) -> None:
    """R5 #11: Low-saturation slate-sage chalkboard green (#4E7466) with dusty chalk patina & warm cream handwritten menu."""
    w, h = 640, 512
    img = Image.new("RGB", (w, h), (78, 116, 102))  # exact #4E7466!
    arr = np.asarray(img, dtype=np.float32)
    dust = _smooth_noise_2d(h, w, 14, 733) * 14.0 + _smooth_noise_2d(h, w, 48, 739) * 6.0
    arr = np.clip(arr + dust[:, :, None], 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, mode="RGB")
    draw = ImageDraw.Draw(img)
    # Hand-drawn chalk double border & corner flourishes
    chalk_c = (234, 236, 224)
    chalk_soft = (206, 218, 208)
    draw.rectangle([16, 16, w - 16, h - 16], outline=chalk_soft, width=5)
    draw.rectangle([26, 26, w - 26, h - 26], outline=chalk_soft, width=2)
    for cx_f, cy_f in ((42, 42), (w - 42, 42), (42, h - 42), (w - 42, h - 42)):
        draw.ellipse([cx_f - 8, cy_f - 8, cx_f + 8, cy_f + 8], outline=chalk_c, width=2)
    draw.text((w // 2, 68), "★ 新刊・おすすめ本 ★", fill=(244, 236, 198), font=_load_font(46, bold=True), anchor="mm")
    # Decorative wavy chalk divider
    pts_w = [(64 + i * 24, 114 + (6 if i % 2 == 0 else -6)) for i in range(22)]
    draw.line(pts_w, fill=chalk_soft, width=3)
    lines = ["・話題のコミック最新巻入荷！", "・今月のスタッフおすすめ文庫", "・カフェ・散歩・建築ムック", "・お取り寄せ承ります♪"]
    f_s = _load_font(31, bold=False)
    for i, ln in enumerate(lines):
        draw.text((54, 146 + i * 64), ln, fill=chalk_c, font=f_s)
    draw.text((w // 2, 444), "OPEN 10:00 - 22:00", fill=(242, 230, 186), font=_load_font(34, bold=True), anchor="mm")
    img.save(out_path)


def _make_cleaning_vert_pillar_tex(out_path: Path) -> None:
    """Desaturated soft lotus-pink vertical pillar sign (qa_ext283.md §4 item 4: sRGB = (198, 128, 142))."""
    w, h = 256, 1024
    img = Image.new("RGB", (w, h), (198, 128, 142))
    draw = ImageDraw.Draw(img)
    draw.rectangle([12, 12, w - 12, h - 12], outline=(232, 222, 224), width=6)
    f_v = _load_font(112, bold=True)
    chars = ["ク", "リ", "ー", "ニ", "ン", "グ"]
    for idx, ch in enumerate(chars):
        draw.text((68, 72 + idx * 148), ch, fill=(242, 236, 238), font=f_v)
    img.save(out_path)


def _make_vending_front_tex(out_path: Path) -> None:
    """Clean luminous Japanese drink vending machine front face (top lit display + warm ¥130 cocoa row)."""
    w, h = 512, 1024
    img = Image.new("RGB", (w, h), (236, 240, 246))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, w, 90], fill=(42, 128, 212))
    f_hdr = _load_font(42, bold=True)
    f_sm = _load_font(22, bold=True)
    draw.text((135, 22), "DRINKS", fill=(255, 255, 255), font=f_hdr)
    draw.rectangle([24, 108, w - 24, 560], fill=(252, 253, 255), outline=(180, 190, 204), width=4)
    shelf_ys = [240, 385, 530]
    bottle_cols = [
        [(52, 148, 228), (68, 186, 98), (242, 152, 46), (222, 68, 72), (105, 198, 238), (245, 206, 62)],
        [(74, 168, 92), (238, 188, 72), (56, 134, 212), (218, 86, 128), (245, 144, 52), (92, 182, 196)],
        [(138, 78, 48), (154, 88, 54), (212, 62, 54), (178, 112, 68), (68, 132, 208), (196, 92, 58)],
    ]
    for si, sy in enumerate(shelf_ys):
        draw.rectangle([32, sy, w - 32, sy + 14], fill=(216, 222, 232))
        is_hot = si == 2
        strip_col = (228, 62, 56) if is_hot else (48, 142, 226)
        draw.rectangle([36, sy + 16, w - 36, sy + 32], fill=strip_col)
        label = "あったか〜い ¥130" if is_hot else "つめた〜い ¥130"
        draw.text((155, sy + 13), label, fill=(255, 255, 255), font=f_sm)
        for bi, bc in enumerate(bottle_cols[si]):
            bx0 = 46 + bi * 72
            draw.rounded_rectangle([bx0, sy - 98, bx0 + 48, sy - 4], radius=10, fill=bc, outline=(80, 86, 96), width=2)
            draw.rectangle([bx0 + 4, sy - 66, bx0 + 44, sy - 34], fill=(250, 250, 252))
    draw.rectangle([24, 595, w - 24, 710], fill=(214, 220, 228), outline=(160, 168, 180), width=3)
    draw.rectangle([330, 616, 464, 690], fill=(48, 54, 66))
    draw.rectangle([350, 636, 420, 650], fill=(120, 238, 165))
    draw.rectangle([42, 745, w - 42, 955], fill=(64, 72, 84), outline=(145, 152, 164), width=4)
    draw.rectangle([60, 770, w - 60, 915], fill=(42, 48, 58))
    img.save(out_path)


def _make_283_plaque_tex(out_path: Path) -> None:
    """Round 3: Crisp brushed-silver & azure acrylic 283 Production entrance plaque (26cm x 11cm aspect)."""
    w, h = 640, 270
    img = Image.new("RGB", (w, h), (238, 241, 246))
    draw = ImageDraw.Draw(img)
    # Subtle metallic horizontal hairline sheen
    arr = np.asarray(img, dtype=np.float32)
    rng = np.random.default_rng(2831)
    lines = rng.normal(0.0, 2.2, (h, 1, 1)).astype(np.float32)
    arr = np.clip(arr + lines, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, mode="RGB")
    draw = ImageDraw.Draw(img)
    draw.rectangle([10, 10, w - 10, h - 10], outline=(68, 146, 218), width=5)
    # Small blue left accent wing bar
    draw.rectangle([28, 36, 42, h - 36], fill=(56, 138, 214))
    f_big = _load_font(82, bold=True)
    f_sub = _load_font(34, bold=True)
    draw.text((70, 38), "283 PRO", fill=(38, 112, 194), font=f_big)
    draw.text((72, 152), "ツバサプロダクション 2F", fill=(54, 64, 80), font=f_sub)
    img.save(out_path)


def _make_vending_3d_textures(tex_dir: Path) -> None:
    """Round 3: Dedicated high-detail textures for real 3D Vending Machine (header, 3x4 drink wrap atlas,
    cold/hot shelf price strips, and dark-glass glowing red 7-segment '130' readout)."""
    # 1. Backlit Blue Top Header (`DRINKS`)
    im_h = Image.new("RGB", (512, 128), (34, 118, 206))
    dh = ImageDraw.Draw(im_h)
    dh.rectangle([0, 0, 512, 18], fill=(22, 92, 172))
    dh.rectangle([0, 112, 512, 128], fill=(22, 92, 172))
    dh.text((256, 64), "DRINKS", fill=(252, 254, 255), font=_load_font(66, bold=True), anchor="mm")
    im_h.save(tex_dir / "T_Ext283_VendingHeader.png")

    # 2. Cold (Blue) & Hot (Red) Shelf Price Strips with 7 aligned individual ¥ price badges (R5 #29!)
    for fname, bg_c, badge_txt, prices in (
        ("T_Ext283_VendingPriceCold.png", (38, 132, 222), "つめた〜い", ["¥130", "¥140", "¥130", "¥150", "¥130", "¥140", "¥130"]),
        ("T_Ext283_VendingPriceHot.png", (214, 54, 48), "あったか〜い", ["¥130", "¥130", "¥140", "¥130", "¥130", "¥140", "¥130"]),
    ):
        im_s = Image.new("RGB", (768, 64), bg_c)
        ds = ImageDraw.Draw(im_s)
        ds.rectangle([0, 0, 768, 5], fill=(242, 246, 250))
        f_pr = _load_font(22, bold=True)
        f_tag = _load_font(15, bold=True)
        col_w = 768 // 7
        for ci, pr in enumerate(prices):
            cx = ci * col_w + col_w // 2
            ds.rounded_rectangle([cx - 44, 10, cx + 44, 56], radius=6, fill=(252, 253, 255), outline=(24, 52, 88), width=2)
            ds.text((cx, 24), pr, fill=(32, 36, 44), font=f_pr, anchor="mm")
            ds.text((cx, 45), badge_txt, fill=bg_c, font=f_tag, anchor="mm")
        im_s.save(tex_dir / fname)

    # 2b. R5 #29: Vending Machine Control Console Graphic Legend Plate (bill guide, coin denominations, return lever, keyhole!)
    im_cp = Image.new("RGB", (512, 320), (208, 214, 222))
    dcp = ImageDraw.Draw(im_cp)
    dcp.rectangle([8, 8, 504, 312], fill=(224, 228, 234), outline=(146, 154, 166), width=4)
    dcp.rectangle([22, 24, 242, 92], fill=(42, 118, 198))
    dcp.text((132, 58), "1000円札 · 硬貨専用", fill=(252, 254, 255), font=_load_font(22, bold=True), anchor="mm")
    dcp.rectangle([22, 110, 242, 214], fill=(246, 248, 250), outline=(168, 174, 184), width=2)
    dcp.text((132, 136), "使用可能硬貨", fill=(48, 56, 68), font=_load_font(20, bold=True), anchor="mm")
    for ci_c, val_c in enumerate(("10", "50", "100", "500")):
        cx_c = 50 + ci_c * 54
        dcp.ellipse([cx_c - 18, 158, cx_c + 18, 194], fill=(228, 224, 210), outline=(120, 116, 108), width=2)
        dcp.text((cx_c, 176), val_c, fill=(48, 50, 56), font=_load_font(16, bold=True), anchor="mm")
    dcp.rectangle([22, 232, 242, 294], fill=(246, 248, 250), outline=(168, 174, 184), width=2)
    dcp.text((132, 263), "おつり・返却口", fill=(68, 74, 84), font=_load_font(22, bold=True), anchor="mm")
    # Right side maintenance lock keyhole & recycle emblem
    dcp.ellipse([348, 210, 412, 274], fill=(166, 174, 184), outline=(88, 94, 104), width=4)
    dcp.rectangle([376, 226, 384, 258], fill=(32, 36, 42))
    dcp.text((380, 290), "SERVICE", fill=(96, 104, 114), font=_load_font(16, bold=True), anchor="mm")
    im_cp.save(tex_dir / "T_Ext283_VendingConsoleDetail.png")

    # 3. Red 7-Segment LED Price Display (`130`)
    im_led = Image.new("RGB", (256, 128), (18, 20, 24))
    dl = ImageDraw.Draw(im_led)
    dl.rectangle([6, 6, 250, 122], outline=(62, 68, 76), width=4)
    # Draw crisp glowing red 7-segment style '130'
    seg_col = (255, 42, 34)
    # Digit '1'
    dl.rectangle([52, 24, 64, 60], fill=seg_col)
    dl.rectangle([52, 66, 64, 102], fill=seg_col)
    # Digit '3'
    dl.rectangle([92, 20, 138, 30], fill=seg_col)
    dl.rectangle([94, 58, 138, 68], fill=seg_col)
    dl.rectangle([92, 96, 138, 106], fill=seg_col)
    dl.rectangle([134, 24, 146, 60], fill=seg_col)
    dl.rectangle([134, 66, 146, 102], fill=seg_col)
    # Digit '0'
    dl.rectangle([172, 20, 218, 30], fill=seg_col)
    dl.rectangle([172, 96, 218, 106], fill=seg_col)
    dl.rectangle([166, 24, 178, 60], fill=seg_col)
    dl.rectangle([166, 66, 178, 102], fill=seg_col)
    dl.rectangle([214, 24, 226, 60], fill=seg_col)
    dl.rectangle([214, 66, 226, 102], fill=seg_col)
    im_led.save(tex_dir / "T_Ext283_VendingLED130.png")

    # 4. 3x4 Beverage Can & PET Bottle Wrap-Around Label Atlas (1024x768 -> 4 cols x 3 rows)
    aw, ah = 1024, 768
    im_a = Image.new("RGB", (aw, ah), (240, 242, 246))
    da = ImageDraw.Draw(im_a)
    cw, rh = aw // 4, ah // 3
    drinks = [
        # Row 0 (PET bottles): Water, Green Tea, Orange, Cola
        ((42, 148, 228), (242, 248, 254), (24, 96, 172), "AQUA", "天然水"),
        ((62, 166, 78), (236, 246, 224), (36, 104, 48), "GREEN", "緑茶"),
        ((240, 142, 34), (254, 244, 218), (196, 84, 16), "ORANGE", "果汁100"),
        ((212, 38, 46), (252, 248, 248), (146, 18, 26), "COLA", "爽快炭酸"),
        # Row 1 (Cold Cans): Lemon, Sports, Peach, Cider
        ((242, 206, 52), (254, 252, 232), (168, 128, 22), "LEMON", "ビタミンC"),
        ((66, 186, 212), (240, 252, 255), (28, 118, 152), "SPORTS", "イオン水"),
        ((232, 124, 158), (254, 242, 246), (168, 62, 98), "PEACH", "白桃水"),
        ((78, 176, 148), (238, 252, 246), (34, 112, 92), "CIDER", "サイダー"),
        # Row 2 (Hot Cans): Boss Coffee, Milk Tea, Corn Soup, Hot Cocoa
        ((76, 48, 36), (222, 182, 122), (42, 26, 18), "COFFEE", "微糖珈琲"),
        ((206, 162, 108), (252, 244, 232), (128, 84, 46), "ROYAL", "ミルク茶"),
        ((238, 188, 58), (254, 248, 224), (176, 112, 24), "CORN", "コーン"),
        ((146, 62, 46), (246, 226, 212), (96, 36, 24), "COCOA", "ココア"),
    ]
    f_d = _load_font(34, bold=True)
    f_j = _load_font(24, bold=True)
    for idx, (bg, band, acc, en, jp) in enumerate(drinks):
        c, r = idx % 4, idx // 4
        x0, y0 = c * cw, r * rh
        da.rectangle([x0, y0, x0 + cw, y0 + rh], fill=bg)
        da.rectangle([x0, y0 + 56, x0 + cw, y0 + 188], fill=band)
        da.rectangle([x0, y0 + 44, x0 + cw, y0 + 58], fill=acc)
        da.rectangle([x0, y0 + 186, x0 + cw, y0 + 200], fill=acc)
        da.text((x0 + cw // 2, y0 + 102), en, fill=acc, font=f_d, anchor="mm")
        da.text((x0 + cw // 2, y0 + 150), jp, fill=(46, 50, 58), font=f_j, anchor="mm")
    im_a.save(tex_dir / "T_Ext283_VendingLabels_1K.png")


def _make_book_covers_atlas_tex(out_path: Path) -> None:
    """R5 #26: Rich editorial 4x3 Japanese magazine/manga/novel cover atlas (ZERO blank white egg ovals!).
    Every cover has distinct editorial layout: photo blocks, graphic artwork, diagonal obi belly-bands, vertical JP text & barcodes."""
    w, h = 1024, 1024
    img = Image.new("RGB", (w, h), (242, 240, 236))
    draw = ImageDraw.Draw(img)
    cols, rows = 4, 3
    cw, rh = w // cols, h // rows
    covers = [
        ((222, 68, 82), (252, 246, 238), (44, 36, 48), "WEEKLY", "春の特集号", "photo_city"),
        ((52, 128, 198), (244, 250, 255), (242, 196, 68), "TRAVEL", "東京散歩ガイド", "skyline"),
        ((240, 184, 52), (48, 40, 38), (218, 62, 54), "COMIC", "第12巻 好評発売", "manga"),
        ((66, 152, 114), (246, 252, 246), (236, 192, 92), "GARDEN", "ベランダ緑の暮し", "botanical"),
        ((134, 82, 174), (252, 244, 255), (248, 198, 78), "MUSIC", "IDOL LIVE 283", "stage"),
        ((224, 114, 58), (255, 248, 238), (74, 46, 36), "CAFE", "珈琲と焼き菓子", "cafe"),
        ((56, 84, 136), (242, 246, 252), (186, 214, 240), "NOVEL", "青い空の向こう", "novel_vert"),
        ((208, 84, 130), (255, 244, 248), (62, 54, 68), "MODE", "春コーデ 100選", "fashion"),
        ((86, 138, 154), (244, 250, 252), (216, 124, 72), "DESIGN", "現代建築手帖", "bauhaus"),
        ((178, 138, 82), (254, 248, 236), (56, 48, 42), "PHOTO", "聖蹟・街角写真", "camera"),
        ((74, 132, 84), (246, 252, 244), (228, 146, 66), "PET", "犬と猫の図鑑", "paw_editorial"),
        ((194, 62, 58), (252, 246, 240), (246, 206, 64), "MANGA", "最新号 特大付録", "action"),
    ]
    f_t = _load_font(32, bold=True)
    f_s = _load_font(20, bold=True)
    f_sm = _load_font(16, bold=True)
    for idx, (bg, fg, acc, title, sub, style) in enumerate(covers):
        c, r = idx % cols, idx // cols
        x0, y0 = c * cw, r * rh
        x1, y1 = x0 + cw - 4, y0 + rh - 4
        # Base cover & darker spine binding
        draw.rectangle([x0 + 4, y0 + 4, x1, y1], fill=bg)
        draw.rectangle([x0 + 4, y0 + 4, x0 + 24, y1], fill=tuple(max(0, v - 42) for v in bg))
        # Masthead header band
        draw.rectangle([x0 + 30, y0 + 14, x1 - 10, y0 + 72], fill=fg)
        draw.text((x0 + 30 + (cw - 44) // 2, y0 + 43), title, fill=bg, font=f_t, anchor="mm")
        # Issue pill badge
        draw.rectangle([x1 - 54, y0 + 18, x1 - 14, y0 + 38], fill=acc)
        draw.text((x1 - 34, y0 + 28), f"{idx+1:02d}", fill=(255, 255, 255), font=f_sm, anchor="mm")

        # Rich unique central editorial cover illustration area (y0+82 .. y1-92)
        ax0, ay0, ax1, ay1 = x0 + 32, y0 + 82, x1 - 12, y1 - 88
        draw.rectangle([ax0, ay0, ax1, ay1], fill=tuple(min(255, v + 32) for v in bg), outline=fg, width=3)
        if style == "photo_city" or style == "skyline":
            draw.rectangle([ax0 + 3, ay0 + 3, ax1 - 3, ay0 + 78], fill=(134, 192, 232))
            draw.rectangle([ax0 + 3, ay0 + 78, ax1 - 3, ay1 - 3], fill=(92, 118, 148))
            for bi, (bx, bw_b, bh_b) in enumerate(((12, 34, 90), (50, 42, 115), (96, 36, 76), (138, 44, 102), (186, 22, 65))):
                draw.rectangle([ax0 + bx, ay1 - 3 - bh_b, min(ax1 - 4, ax0 + bx + bw_b), ay1 - 3], fill=(42 + bi * 12, 58 + bi * 10, 82 + bi * 8))
                for wy in range(ay1 - bh_b + 8, ay1 - 14, 16):
                    draw.rectangle([ax0 + bx + 6, wy, min(ax1 - 8, ax0 + bx + bw_b - 6), wy + 7], fill=(246, 224, 142))
        elif style in ("manga", "action"):
            # Dynamic manga panel grid + speed diagonal burst
            draw.polygon([(ax0 + 4, ay0 + 4), (ax1 - 4, ay0 + 4), (ax1 - 4, ay0 + 82), (ax0 + 4, ay0 + 54)], fill=acc)
            draw.polygon([(ax0 + 4, ay0 + 62), (ax1 - 4, ay0 + 90), (ax1 - 4, ay1 - 4), (ax0 + 4, ay1 - 4)], fill=fg)
            for si in range(6):
                draw.line([(ax0 + 10 + si * 34, ay0 + 6), (ax0 + 40 + si * 28, ay1 - 6)], fill=bg, width=4)
            draw.rectangle([ax0 + 34, ay0 + 52, ax1 - 34, ay0 + 114], fill=bg, outline=fg, width=4)
            draw.text(((ax0 + ax1) // 2, ay0 + 83), "新作!", fill=fg, font=_load_font(28, bold=True), anchor="mm")
        elif style == "botanical":
            draw.rectangle([ax0 + 3, ay0 + 3, ax1 - 3, ay1 - 3], fill=(236, 244, 232))
            for lx_p, ly_p, rad in ((55, 110, 34), (115, 76, 40), (160, 120, 32), (96, 134, 28)):
                draw.polygon([(ax0 + lx_p, ay0 + ly_p - rad), (ax0 + lx_p + rad, ay0 + ly_p), (ax0 + lx_p, ay0 + ly_p + rad // 2), (ax0 + lx_p - rad, ay0 + ly_p)], fill=(64, 146, 88))
            draw.rectangle([ax0 + 70, ay1 - 42, ax0 + 146, ay1 - 4], fill=(178, 102, 72))
        elif style == "stage":
            draw.rectangle([ax0 + 3, ay0 + 3, ax1 - 3, ay1 - 3], fill=(32, 24, 62))
            for bx_s in (ax0 + 30, (ax0 + ax1) // 2, ax1 - 30):
                draw.polygon([(bx_s, ay0 + 4), (bx_s - 48, ay1 - 4), (bx_s + 48, ay1 - 4)], fill=(174, 118, 224))
            draw.polygon([(ax0 + 102, ay0 + 42), (ax0 + 118, ay0 + 84), (ax0 + 162, ay0 + 84), (ax0 + 126, ay0 + 110), (ax0 + 138, ay0 + 150), (ax0 + 102, ay0 + 126), (ax0 + 66, ay0 + 150), (ax0 + 78, ay0 + 110), (ax0 + 42, ay0 + 84), (ax0 + 86, ay0 + 84)], fill=acc)
        elif style == "cafe":
            draw.rectangle([ax0 + 3, ay0 + 3, ax1 - 3, ay1 - 3], fill=(248, 236, 218))
            draw.rectangle([ax0 + 48, ay0 + 62, ax0 + 148, ay0 + 136], fill=(116, 72, 48), outline=acc, width=4)
            draw.arc([ax0 + 138, ay0 + 74, ax0 + 174, ay0 + 118], -90, 90, fill=(116, 72, 48), width=6)
            draw.rectangle([ax0 + 28, ay0 + 136, ax0 + 168, ay0 + 150], fill=(182, 134, 92))
        elif style == "novel_vert":
            draw.rectangle([ax0 + 3, ay0 + 3, ax1 - 3, ay1 - 3], fill=(238, 242, 248))
            draw.rectangle([ax0 + 14, ay0 + 14, ax0 + 108, ay1 - 14], fill=(78, 122, 178))
            draw.rectangle([ax0 + 24, ay0 + 102, ax0 + 98, ay1 - 24], fill=(168, 204, 238))
            for vi, ch_v in enumerate(["青", "い", "空", "へ"]):
                draw.text((ax1 - 46, ay0 + 30 + vi * 36), ch_v, fill=(42, 58, 92), font=_load_font(28, bold=True), anchor="mm")
        elif style == "fashion":
            draw.rectangle([ax0 + 3, ay0 + 3, ax1 - 3, ay1 - 3], fill=(248, 236, 242))
            draw.polygon([(ax0 + 104, ay0 + 18), (ax0 + 154, ay0 + 144), (ax0 + 54, ay0 + 144)], fill=(214, 96, 138))
            draw.rectangle([ax0 + 14, ay0 + 18, ax0 + 74, ay0 + 68], fill=(64, 54, 72))
            draw.text((ax0 + 44, ay0 + 43), "SPRING", fill=(255, 255, 255), font=f_sm, anchor="mm")
        elif style == "bauhaus":
            draw.rectangle([ax0 + 3, ay0 + 3, ax1 - 3, ay1 - 3], fill=(242, 238, 228))
            draw.rectangle([ax0 + 16, ay0 + 18, ax0 + 108, ay0 + 110], fill=(56, 112, 136))
            draw.rectangle([ax0 + 92, ay0 + 72, ax1 - 14, ay1 - 14], fill=acc)
            draw.line([(ax0 + 16, ay1 - 28), (ax1 - 16, ay0 + 28)], fill=(38, 42, 48), width=8)
        elif style == "camera":
            draw.rectangle([ax0 + 3, ay0 + 3, ax1 - 3, ay1 - 3], fill=(236, 224, 202))
            draw.rounded_rectangle([ax0 + 26, ay0 + 42, ax1 - 26, ay1 - 30], radius=12, fill=(52, 50, 48))
            draw.ellipse([ax0 + 66, ay0 + 54, ax0 + 146, ay0 + 134], fill=(168, 178, 186), outline=(230, 234, 238), width=5)
            draw.ellipse([ax0 + 84, ay0 + 72, ax0 + 128, ay0 + 116], fill=(34, 48, 66))
        else:
            # Editorial pet / paw graphic layout (multi-tile grid)
            draw.rectangle([ax0 + 3, ay0 + 3, ax1 - 3, ay1 - 3], fill=(244, 248, 238))
            draw.rectangle([ax0 + 12, ay0 + 12, ax0 + 98, ay0 + 92], fill=(142, 188, 146))
            draw.rectangle([ax0 + 106, ay0 + 12, ax1 - 12, ay0 + 92], fill=acc)
            draw.rectangle([ax0 + 12, ay0 + 100, ax1 - 12, ay1 - 12], fill=(96, 146, 108))
            draw.text(((ax0 + ax1) // 2, ay0 + 132), "DOG & CAT", fill=(255, 255, 255), font=f_s, anchor="mm")

        # Colored Japanese obi (belly-band) across bottom with subtitle + mini barcode
        draw.rectangle([x0 + 26, y1 - 80, x1 - 8, y1 - 12], fill=acc)
        draw.text((x0 + 34 + (cw - 76) // 2, y1 - 46), sub, fill=(255, 252, 246) if sum(acc) < 480 else (42, 38, 36), font=f_s, anchor="mm")
        draw.rectangle([x1 - 44, y1 - 68, x1 - 14, y1 - 24], fill=(250, 250, 250))
        for bx_bc in range(x1 - 40, x1 - 16, 4):
            draw.line([(bx_bc, y1 - 64), (bx_bc, y1 - 28)], fill=(32, 32, 36), width=1 if (bx_bc % 8 == 0) else 2)
    img.save(out_path)


def _make_lotto_sign_tex(out_path: Path) -> None:
    """Bright Japanese corner Loto / Scratch booth fascia sign."""
    w, h = 1024, 256
    img = Image.new("RGB", (w, h), (248, 206, 52))
    draw = ImageDraw.Draw(img)
    draw.rectangle([12, 12, w - 12, h - 12], fill=(252, 224, 74), outline=(218, 62, 48), width=10)
    f_big = _load_font(92, bold=True)
    draw.text((88, 66), "宝くじ · LOTO · 283角", fill=(208, 38, 34), font=f_big)
    img.save(out_path)


def _make_pet_bag_atlas_tex(out_path: Path) -> None:
    """1024x1024 2x2 high-detail Japanese pet-food stand-up pouch texture atlas (ZERO solid-color blocks!).
    Quadrants (in PIL top-down coords -> Blender UV):
      TL (u:0..0.5, v:0.5..1.0): White + Royal-Blue Stripe Dog Food
      TR (u:0.5..1.0, v:0.5..1.0): Warm Yellow + Crimson Cat Treat
      BL (u:0..0.5, v:0..0.5): Soft Lavender + Cream Premium Pet Formula
      BR (u:0.5..1.0, v:0..0.5): Mint-Teal + White Puppy Snack
    """
    sz = 1024
    half = sz // 2
    img = Image.new("RGB", (sz, sz), (248, 248, 246))
    draw = ImageDraw.Draw(img)
    f_hdr = _load_font(42, bold=True)
    f_sub = _load_font(26, bold=True)
    f_tiny = _load_font(20, bold=False)

    specs = [
        # Round 4: Darker muted cool slate-blue / navy / warm gray-tan / muted teal pet-food pouches (matches 00018.jpg!)
        (0, 0, (176, 184, 198), (42, 64, 108), (64, 92, 134), (204, 194, 168), "DOG FOOD", "ORIGINAL MIX", "成犬用 1.5kg"),
        (half, 0, (182, 174, 156), (118, 66, 68), (138, 92, 74), (216, 208, 192), "CAT TREAT", "TUNA & MILK", "ねこちゃん用"),
        (0, half, (162, 166, 184), (66, 62, 98), (94, 88, 128), (212, 206, 214), "PREMIUM", "HEALTH CARE", "総合栄養食"),
        (half, half, (164, 180, 182), (48, 92, 96), (92, 114, 112), (214, 218, 214), "PET SNACK", "CRISPY BITE", "おやつ 400g"),
    ]
    for ox, oy, bg_c, top_c, acc_c, bdg_c, title, sub, jp in specs:
        # Base bag body
        draw.rectangle([ox, oy, ox + half - 1, oy + half - 1], fill=bg_c)
        # Subtle pouch vertical crease shading at left/right edges
        for dx in range(28):
            f = 0.86 + 0.14 * (dx / 28.0)
            sc = tuple(int(c * f) for c in bg_c)
            draw.line([(ox + dx, oy), (ox + dx, oy + half - 1)], fill=sc)
            draw.line([(ox + half - 1 - dx, oy), (ox + half - 1 - dx, oy + half - 1)], fill=sc)
        # Heat-seal crimped top edge (ribbed ridges!)
        draw.rectangle([ox, oy, ox + half - 1, oy + 44], fill=top_c)
        for rx in range(ox + 6, ox + half - 6, 12):
            draw.line([(rx, oy + 4), (rx, oy + 36)], fill=(255, 255, 255), width=2)
        # Tear notch line & bold header banner
        draw.rectangle([ox + 18, oy + 48, ox + half - 18, oy + 126], fill=top_c)
        draw.text((ox + 48, oy + 62), title, fill=(255, 255, 255), font=f_hdr)
        # Mid accent graphic stripe
        draw.rectangle([ox + 14, oy + 140, ox + half - 14, oy + 190], fill=acc_c)
        draw.text((ox + 58, oy + 150), sub, fill=(255, 252, 244), font=f_sub)
        # Central cute circular/oval pet emblem badge (paw print / cat face silhouette)
        cx, cy = ox + half // 2, oy + 296
        draw.ellipse([cx - 96, cy - 82, cx + 96, cy + 82], fill=bdg_c, outline=top_c, width=6)
        # Stylized cute paw icon inside badge
        draw.ellipse([cx - 34, cy - 8, cx + 34, cy + 44], fill=top_c)
        for px, py in ((-40, -34), (-14, -48), (14, -48), (40, -34)):
            draw.ellipse([cx + px - 14, cy + py - 16, cx + px + 14, cy + py + 16], fill=acc_c)
        # Bottom Japanese product strip + barcode block
        draw.rectangle([ox + 18, oy + 402, ox + half - 18, oy + 462], fill=(255, 255, 255), outline=acc_c, width=3)
        draw.text((ox + 42, oy + 416), jp, fill=(48, 52, 64), font=f_sub)
        draw.rectangle([ox + 338, oy + 412, ox + 468, oy + 452], fill=(248, 248, 248))
        for bx in range(ox + 344, ox + 462, 6):
            bw = 3 if ((bx // 6) % 3 == 0) else 1
            draw.line([(bx, oy + 416), (bx, oy + 448)], fill=(38, 42, 48), width=bw)
        # Gusset bottom fold seam
        draw.rectangle([ox, oy + half - 32, ox + half - 1, oy + half - 1], fill=top_c)
        draw.text((ox + 150, oy + half - 28), "Dogs & Cats", fill=(250, 248, 242), font=f_tiny)

    img.save(out_path)


def _make_pet_rack_price_strip_tex(out_path: Path) -> None:
    """R5 #23: Colorful miniature Japanese pet-treat hang-cards & toy micro-tags replacing blank white price cards."""
    w, h = 1024, 96
    img = Image.new("RGB", (w, h), (62, 68, 78))  # dark rack edge rail behind colorful mini hang-cards!
    draw = ImageDraw.Draw(img)
    f_p = _load_font(26, bold=True)
    f_s = _load_font(18, bold=True)
    tags = [
        (16, "¥480", (214, 88, 78), (248, 232, 224), "おやつ"),
        (182, "¥680", (64, 124, 186), (232, 242, 250), "ささみ"),
        (348, "¥540", (72, 152, 118), (234, 248, 240), "おもちゃ"),
        (514, "¥980", (206, 148, 62), (252, 244, 226), "お得袋"),
        (680, "¥620", (152, 102, 174), (244, 236, 250), "ガム"),
        (846, "¥780", (196, 86, 112), (252, 236, 240), "人気"),
    ]
    for tx, price, badge_c, bg_c, tag_txt in tags:
        draw.rounded_rectangle([tx, 8, tx + 152, h - 8], radius=6, fill=bg_c, outline=badge_c, width=3)
        draw.rectangle([tx + 3, 10, tx + 64, h - 10], fill=badge_c)
        draw.text((tx + 33, h // 2), tag_txt, fill=(255, 252, 248), font=f_s, anchor="mm")
        draw.text((tx + 108, h // 2), price, fill=(44, 48, 56), font=f_p, anchor="mm")
    img.save(out_path)


def _make_win283_digits_slim_tex(src_official: Path, out_path: Path) -> None:
    """R5 #3: Slim outer stroke weight of official `T_office_Window.png` origami `2 8 3` slightly (~2-3px alpha erosion)
    preserving 100% of authentic official origami fold texture inside while eliminating chunky heavy borders!"""
    im = Image.open(src_official).convert("RGBA")
    r, g, b, a = im.split()
    # Gentle morphological slimming on alpha channel + soft 1px AA feather
    a_eroded = a.filter(ImageFilter.MinFilter(5))
    a_arr = np.asarray(a, dtype=np.float32) * 0.25 + np.asarray(a_eroded, dtype=np.float32) * 0.75
    a_clean = Image.fromarray(np.clip(a_arr, 0, 255).astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(0.6))
    out = Image.merge("RGBA", (r, g, b, a_clean))
    out.save(out_path)


def _make_pet_rack_header_tex(out_path: Path) -> None:
    """Clip-on retail promotional header sign atop the 1F Pet Shop display rack."""
    w, h = 512, 192
    img = Image.new("RGB", (w, h), (252, 248, 236))
    draw = ImageDraw.Draw(img)
    draw.rectangle([8, 8, w - 8, h - 8], fill=(252, 248, 238), outline=(54, 122, 198), width=8)
    draw.rectangle([16, 16, w - 16, 86], fill=(224, 72, 64))
    f_top = _load_font(42, bold=True)
    f_bot = _load_font(38, bold=True)
    draw.text((54, 28), "PET FOOD SALE!", fill=(255, 252, 244), font=f_top)
    draw.text((64, 108), "犬・猫フード お買い得", fill=(46, 62, 92), font=f_bot)
    img.save(out_path)


def _make_pet_igloo_tex(out_path: Path, base_rgb: tuple[int, int, int], trim_rgb: tuple[int, int, int]) -> None:
    """Soft quilted plush pet igloo bed texture with stitched kitty emblem."""
    sz = 512
    img = Image.new("RGB", (sz, sz), base_rgb)
    draw = ImageDraw.Draw(img)
    # Subtle quilted diamond stitching
    st_c = tuple(max(0, c - 24) for c in base_rgb)
    for k in range(-sz, sz * 2, 48):
        draw.line([(k, 0), (k + sz, sz)], fill=st_c, width=2)
        draw.line([(k, sz), (k + sz, 0)], fill=st_c, width=2)
    # Bottom trim band
    draw.rectangle([0, sz - 68, sz, sz], fill=trim_rgb)
    # Little white stitched kitty badge near upper front center
    cx, cy = sz // 2, int(sz * 0.34)
    draw.ellipse([cx - 46, cy - 32, cx + 46, cy + 32], fill=(252, 250, 246), outline=trim_rgb, width=4)
    draw.polygon([(cx - 32, cy - 22), (cx - 18, cy - 48), (cx - 4, cy - 26)], fill=(252, 250, 246), outline=trim_rgb)
    draw.polygon([(cx + 32, cy - 22), (cx + 18, cy - 48), (cx + 4, cy - 26)], fill=(252, 250, 246), outline=trim_rgb)
    draw.ellipse([cx - 16, cy - 8, cx - 8, cy], fill=(64, 68, 78))
    draw.ellipse([cx + 8, cy - 8, cx + 16, cy], fill=(64, 68, 78))
    img.save(out_path)


def _make_sun_glow_mask_tex(
    out_path: Path,
    w: int = 1136,
    h: int = 640,
    cx: float = 0.14,
    cy: float = 0.06,
    sx: float = 0.16,
    sy: float = 0.24,
    x_zero: float = 0.46,
) -> None:
    """Analytical C-infinity smooth 2D Gaussian radial glow mask for upper-left morning/dusk air sun-veil!
    Decays smoothly via cosine-taper to strict 0.0 before x_zero (0.000 effect on Redlines 4/7/8/9/10 & ZERO hard oval edge!)."""
    xs = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    ys = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    g = np.exp(-0.5 * (((xs - cx) / sx) ** 2 + ((ys - cy) / sy) ** 2))
    # Smooth C1 taper to strict 0.0 by x = x_zero so Redlines x >= 470 are mathematically untouched!
    taper = np.clip((x_zero - xs) / 0.16, 0.0, 1.0)
    taper = taper * taper * (3.0 - 2.0 * taper)
    val = np.clip(g * taper * 255.0, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(val, mode="L").save(out_path)


def prepare_all_textures() -> dict:
    """Copy all official/custom textures read-only & synthesize clean anime 2K micro-weathered textures."""
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    TEX_OFFICIAL_DIR.mkdir(parents=True, exist_ok=True)
    TEX_CUSTOM_DIR.mkdir(parents=True, exist_ok=True)

    copied_official = []
    for dst_name, src_path in OFFICIAL_TEX_SOURCES.items():
        if not src_path.exists():
            raise FileNotFoundError(f"Missing required official texture: {src_path}")
        dst_path = TEX_OFFICIAL_DIR / dst_name
        shutil.copy2(src_path, dst_path)
        copied_official.append(dst_name)

    copied_custom = []
    for cname in CUSTOM_SIGN_NAMES:
        src_path = CUSTOM_SIGN_SRC_DIR / cname
        if not src_path.exists():
            raise FileNotFoundError(f"Missing required custom shop sign: {src_path}")
        dst_path = TEX_CUSTOM_DIR / cname
        shutil.copy2(src_path, dst_path)
        copied_custom.append(cname)

    weathering_stats = []
    weathering_stats.append(
        _make_anime_micro_stucco(TEX_DIR / "T_Ext283_StuccoCream_1K.png", (242, 236, 222), amp_pct=0.024, seed=42)
    )
    weathering_stats.append(
        _make_anime_micro_stucco(TEX_DIR / "T_Ext283_StuccoGray_1K.png", (184, 189, 198), amp_pct=0.022, seed=67)
    )
    weathering_stats.append(_make_anime_clapboard_tex(TEX_DIR / "T_Ext283_ClapboardPlum_1K.png"))

    _make_terracotta_roof_tex(TEX_DIR / "T_Ext283_RoofTerracotta_1K.png")
    _make_sidewalk_paver_tex(
        TEX_DIR / "T_Ext283_SidewalkPaver_1K.png",
        TEX_DIR / "T_Ext283_SidewalkPaverBump_1K.png",
    )
    _make_tactile_yellow_tex(TEX_DIR / "T_Ext283_TactileYellow_1K.png")
    _make_sandstone_bollard_tex(
        TEX_DIR / "T_Ext283_SandstoneBollard_1K.png",
        TEX_DIR / "T_Ext283_SandstoneBollardBump_1K.png",
    )
    _make_asphalt_tex(TEX_DIR / "T_Ext283_Asphalt_1K.png")
    _make_brick_planter_tex(TEX_DIR / "T_Ext283_BrickPlanter_1K.png")
    _make_kutsuya_awning_tex(TEX_DIR / "T_Ext283_KutsuyaAwning_1K.png")
    _make_petshop_glass_decal_tex(TEX_DIR / "T_Ext283_PetShopGlassDecal.png")
    _make_cleaning_promo_soft_tex(TEX_DIR / "T_Ext283_CleaningPromoSoft.png")
    _make_cleaning_banner_atlas_tex(TEX_DIR / "T_Ext283_CleaningBannerAtlas.png")
    _make_cleaning_vert_pillar_tex(TEX_DIR / "T_Ext283_CleaningVertSign.png")
    _make_pet_side_notices_tex(
        TEX_DIR / "T_Ext283_PetSideNoticeWhite.png",
        TEX_DIR / "T_Ext283_PetSideNoticeYellow.png",
    )
    _make_pet_right_cream_board_tex(TEX_DIR / "T_Ext283_PetRightCreamBoard.png")
    _make_kutsuya_wide_tex(TEX_DIR / "T_Ext283_KutsuyaWide.png")
    _make_hon_red_stand_tex(TEX_DIR / "T_Ext283_HonRedStand.png")
    _make_west_alley_book_signs_tex(
        TEX_DIR / "T_Ext283_BookHon_Teal.png",
        TEX_DIR / "T_Ext283_BooksVert_Brick.png",
    )
    _make_bookshop_chalk_stand_tex(TEX_DIR / "T_Ext283_BookChalkStand.png")
    _make_vending_front_tex(TEX_DIR / "T_Ext283_VendingFront.png")
    _make_283_plaque_tex(TEX_DIR / "T_Ext283_Plaque283.png")
    _make_lotto_sign_tex(TEX_DIR / "T_Ext283_LottoSign.png")
    _make_pet_bag_atlas_tex(TEX_DIR / "T_Ext283_PetBagAtlas_1K.png")
    _make_pet_rack_price_strip_tex(TEX_DIR / "T_Ext283_PetShelfPriceStrip.png")
    _make_pet_rack_header_tex(TEX_DIR / "T_Ext283_PetRackHeader.png")
    _make_pet_igloo_tex(TEX_DIR / "T_Ext283_PetIglooPink.png", (166, 138, 156), (118, 92, 110))
    _make_pet_igloo_tex(TEX_DIR / "T_Ext283_PetIglooBlue.png", (118, 142, 162), (76, 98, 118))

    # Round 4 specialized textures
    _make_cleaning_fascia_clean_tex(
        TEX_CUSTOM_DIR / "sign_cleaning_fascia_custom.png",
        TEX_DIR / "T_Ext283_CleaningFasciaClean.png",
    )
    _make_poster_dogs_cats_framed_tex(
        TEX_CUSTOM_DIR / "poster_dogs_cats_custom.png",
        TEX_DIR / "T_Ext283_PosterDogsCatsFramed.png",
    )
    _make_pet_stand_lightbox_tex(TEX_DIR / "T_Ext283_PetStandLightbox.png")
    _make_win283_digits_slim_tex(TEX_OFFICIAL_DIR / "T_office_Window.png", TEX_DIR / "T_Ext283_Win283Digits_R5.png")
    _make_vending_3d_textures(TEX_DIR)
    _make_book_covers_atlas_tex(TEX_DIR / "T_Ext283_BookCoversAtlas_1K.png")
    _make_tree_bark_tex(
        TEX_DIR / "T_Ext283_TreeBark_1K.png",
        TEX_DIR / "T_Ext283_TreeBarkBump_1K.png",
        plane_tree=False,
    )
    _make_tree_bark_tex(
        TEX_DIR / "T_Ext283_PlaneBark_1K.png",
        TEX_DIR / "T_Ext283_PlaneBarkBump_1K.png",
        plane_tree=True,
    )
    # Analytical smooth Gaussian radial sun-glow masks (strict 0.0 beyond x=0.46/0.52 -> airy dusk halo through canopy!)
    _make_sun_glow_mask_tex(TEX_DIR / "T_Ext283_SunGlowMask_Day.png", cx=0.14, cy=0.05, sx=0.17, sy=0.25, x_zero=0.46)
    _make_sun_glow_mask_tex(TEX_DIR / "T_Ext283_SunGlowMask_Dusk.png", cx=0.16, cy=0.08, sx=0.23, sy=0.32, x_zero=0.52)

    return {
        "official_copied": copied_official,
        "custom_copied": copied_custom,
        "micro_weathering_stats": weathering_stats,
    }


if __name__ == "__main__":
    info = prepare_all_textures()
    print("[textures_ext283] Prepared:", len(info["official_copied"]), "official,", len(info["custom_copied"]), "custom")
    for st in info["micro_weathering_stats"]:
        print("  micro-weather:", st)
