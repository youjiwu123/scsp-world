"""Gate 2 Anime Hand-Painted 2K Texture Generator & Official PRISM Texture Collector.

Generates clean, knot-free, anime-grade 2K textures in `D:\\283_World\\blender\\textures\\meet_2f\\`:
1. `T_Meet2F_WoodFloor_2K.png`      (2048x2048) - Seamless N-S warm honey-oak narrow planks (0.125m/plank, 0 knots!)
2. `T_Meet2F_BluePartition_2K.png`  (2048x2048) - Soft gouache/watercolor dusty sky-blue acoustic felt
3. `T_Meet2F_Screen283_2K.png`      (2048x1328) - Exact 1.542:1 vector-crisp 283 PRODUCTION broadcast screen (f_060 match)
4. `T_Meet2F_Posters_Schedules_2K.png` (2048x2048) - 4-region atlas: 3 JP schedules, 00623 watercolor art, f_015 idol poster
5. `T_Meet2F_DropShadow_Soft.png`   (512x512 RGBA) - Soft warm brown-grey contact shadow decal for movable furniture
6. Copies 7 official PRISM prop diffuse PNGs (read-only) into `textures\\meet_2f\\official\\`
7. Outputs `D:\\283_World\\blender\\renders\\gate2_meet\\gate2_meet_textures_sheet.png` (1920x1080)
"""

from __future__ import annotations

import json
import math
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

TEX_DIR = Path(r"D:\283_World\blender\textures\meet_2f")
OFFICIAL_TEX_DIR = TEX_DIR / "official"
RENDER_DIR = Path(r"D:\283_World\blender\renders\gate2_meet")
MEASURED_JSON = Path(r"D:\283_World\docs\official_props_measured.json")

OFFICIAL_BINDER_PNG = Path(
    r"D:\prism_game\01_3D_Models\05_meshes\5eo7tiy\ob_30660_binder\ob_30660_binder.png"
)
OFFICIAL_HANDYCAM_PNG = Path(
    r"D:\prism_game\01_3D_Models\05_meshes\jdmpvvq\ob_10300_handycam\bgmodel_0473_02.png"
)

OFFICIAL_PROP_IDS = [
    "ob_10310_tvstand",
    "ob_10351_whiteboardanime",
    "ob_31730_kagamimochi",
    "ob_10550_notepc",
    "ob_10370_tabletpc",
    "ob_10612_file",
    "ob_30660_binder",
]


def _load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in candidates:
        p = Path(path)
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                continue
    return ImageFont.load_default()


def _smooth_tileable_noise(h: int, w: int, gh: int, gw: int, seed: int) -> np.ndarray:
    """Generate smooth periodic 2D bicubic/bilinear value noise in [0, 1] seamlessly tileable in both X and Y."""
    rng = np.random.default_rng(seed)
    grid = rng.random((gh, gw), dtype=np.float32)

    ys = np.linspace(0, gh, h, endpoint=False, dtype=np.float32)
    xs = np.linspace(0, gw, w, endpoint=False, dtype=np.float32)
    y0 = np.floor(ys).astype(np.int32) % gh
    x0 = np.floor(xs).astype(np.int32) % gw
    y1 = (y0 + 1) % gh
    x1 = (x0 + 1) % gw
    fy = ys - np.floor(ys)
    fx = xs - np.floor(xs)
    # Smoothstep (quintic fade)
    sy = (fy * fy * fy * (fy * (fy * 6.0 - 15.0) + 10.0))[:, None]
    sx = (fx * fx * fx * (fx * (fx * 6.0 - 15.0) + 10.0))[None, :]

    v00 = grid[np.ix_(y0, x0)]
    v10 = grid[np.ix_(y0, x1)]
    v01 = grid[np.ix_(y1, x0)]
    v11 = grid[np.ix_(y1, x1)]

    top = v00 * (1.0 - sx) + v10 * sx
    bot = v01 * (1.0 - sx) + v11 * sx
    return top * (1.0 - sy) + bot * sy


def generate_wood_floor_2k(out_path: Path) -> None:
    """Generate 4096x4096 ultra-crisp anime warm golden-amber honey-oak narrow-plank wood floor (16 planks = 2.00m tile).

    Aligned to 00623.jpg & BV17 f_015.png:
    - Planks run vertically (along V -> world Y North-South), 256px wide (= 0.125m).
    - Rich warm amber-honey oak base calibrated to f_015 & 00623, ±4.8% plank-to-plank warmth variation.
    - Razor-sharp anime hand-painted dark warm-umber longitudinal & staggered transverse plank seams so every
      individual plank stays crystal-clear even at steep grazing angles in f_015 & 00623!
    - STRICTLY ZERO dark knots or photographic bark noise!
    """
    W, H = 4096, 4096
    n_cols = 16
    col_w = W // n_cols  # 256 px = 0.125m

    # Rich warm golden-amber honey oak (calibrated to f_015 & 00623 under bright Cycles anime daylight)
    base_rgb = np.array([196.0, 140.0, 84.0], dtype=np.float32)
    groove_rgb = np.array([76.0, 44.0, 20.0], dtype=np.float32)

    img = np.zeros((H, W, 3), dtype=np.float32)
    rng = np.random.default_rng(28301)

    # Smooth anime wood-grain sheets generated at 2048 & upscaled cleanly for fast crisp fiber flow
    g_h, g_w = 2048, 2048
    grain_fine = _smooth_tileable_noise(g_h, g_w, 16, 320, seed=101)
    grain_mid = _smooth_tileable_noise(g_h, g_w, 8, 128, seed=102)
    grain_broad = _smooth_tileable_noise(g_h, g_w, 4, 48, seed=103)
    # Repeat 2x along H/W via simple indexing (tileable!)
    grain_fine = np.repeat(np.repeat(grain_fine, 2, axis=0), 2, axis=1)
    grain_mid = np.repeat(np.repeat(grain_mid, 2, axis=0), 2, axis=1)
    grain_broad = np.repeat(np.repeat(grain_broad, 2, axis=0), 2, axis=1)

    y_norm = np.linspace(0.0, 2.0 * math.pi, H, endpoint=False, dtype=np.float32)[:, None]
    x_norm = np.linspace(0.0, 1.0, col_w, endpoint=False, dtype=np.float32)[None, :]

    stagger_fracs = [
        0.12, 0.58, 0.27, 0.74, 0.41, 0.86, 0.19, 0.63,
        0.35, 0.79, 0.08, 0.52, 0.24, 0.69, 0.45, 0.91,
    ]
    ys = np.arange(H)
    xs_col = np.arange(col_w, dtype=np.float32)
    dx_edge = np.minimum(xs_col, col_w - 1.0 - xs_col)

    # Crisp anime ink-line longitudinal plank seam (core ~5px + tapered dark bevel -> ~11px total across joint)
    seam_v = np.clip(1.0 - np.maximum(0.0, dx_edge - 2.4) / 4.2, 0.0, 1.0) ** 1.35
    # Bright warm golden chamfer highlight just inside left bevel
    rim_l = np.exp(-0.5 * ((dx_edge - 8.5) / 2.6) ** 2) * 0.055
    # Subtle soft shading across plank width
    pillow = np.sin(x_norm * math.pi) ** 0.30
    edge_shade = 0.925 + 0.075 * pillow

    for c in range(n_cols):
        x0 = c * col_w
        x1 = x0 + col_w
        joint_y = int(round(stagger_fracs[c] * H))
        joint_y2 = (joint_y + H // 2) % H

        if joint_y < joint_y2:
            plank_id = ((ys >= joint_y) & (ys < joint_y2)).astype(np.int32)
        else:
            plank_id = ((ys >= joint_y) | (ys < joint_y2)).astype(np.int32)

        # Noticeable yet refined anime ±5.5% brightness & warm honey-to-caramel hue shift per plank
        val_a = 1.0 + rng.uniform(-0.055, 0.055)
        val_b = 1.0 + rng.uniform(-0.055, 0.055)
        warm_a = np.array([rng.uniform(-6.0, 7.0), rng.uniform(-4.5, 5.0), rng.uniform(-5.5, 4.0)], dtype=np.float32)
        warm_b = np.array([rng.uniform(-6.0, 7.0), rng.uniform(-4.5, 5.0), rng.uniform(-5.5, 4.0)], dtype=np.float32)

        ox_a = int(rng.integers(0, W - col_w))
        ox_b = int(rng.integers(0, W - col_w))
        oy_a = int(rng.integers(0, H))
        oy_b = int(rng.integers(0, H))

        gf_a = np.roll(grain_fine[:, ox_a : ox_a + col_w], oy_a, axis=0)
        gm_a = np.roll(grain_mid[:, ox_a : ox_a + col_w], oy_a, axis=0)
        gb_a = np.roll(grain_broad[:, ox_a : ox_a + col_w], oy_a, axis=0)

        gf_b = np.roll(grain_fine[:, ox_b : ox_b + col_w], oy_b, axis=0)
        gm_b = np.roll(grain_mid[:, ox_b : ox_b + col_w], oy_b, axis=0)
        gb_b = np.roll(grain_broad[:, ox_b : ox_b + col_w], oy_b, axis=0)

        freq_a = rng.uniform(5.5, 9.5)
        phase_a = rng.uniform(0.0, 6.28)
        wave_a = 0.5 + 0.5 * np.sin((x_norm * freq_a + 0.14 * np.sin(y_norm + phase_a)) * 2.0 * math.pi)
        freq_b = rng.uniform(5.5, 9.5)
        phase_b = rng.uniform(0.0, 6.28)
        wave_b = 0.5 + 0.5 * np.sin((x_norm * freq_b + 0.14 * np.sin(y_norm + phase_b)) * 2.0 * math.pi)

        g_a = 0.40 * gf_a + 0.30 * gm_a + 0.16 * gb_a + 0.14 * wave_a - 0.50
        g_b = 0.40 * gf_b + 0.30 * gm_b + 0.16 * gb_b + 0.14 * wave_b - 0.50

        col_a = (base_rgb * val_a + warm_a)[None, None, :] + g_a[:, :, None] * np.array([28.0, 22.0, 15.0], dtype=np.float32)
        col_b = (base_rgb * val_b + warm_b)[None, None, :] + g_b[:, :, None] * np.array([28.0, 22.0, 15.0], dtype=np.float32)

        mask_b = (plank_id == 1)[:, None, None]
        col_img = np.where(mask_b, col_b, col_a) * edge_shade[:, :, None]

        # Crisp hand-painted dark warm-umber longitudinal seam + subtle chamfer highlight
        col_img = col_img * (1.0 - 0.90 * seam_v[None, :, None]) + groove_rgb[None, None, :] * (0.90 * seam_v[None, :, None])
        col_img = col_img + rim_l[None, :, None] * np.array([255.0, 232.0, 195.0], dtype=np.float32)

        # Crisp staggered horizontal butt-joint seams (super clear in f_015 & 00623!)
        for jy in (joint_y, joint_y2):
            dy = np.minimum(np.abs(ys - jy), H - np.abs(ys - jy)).astype(np.float32)
            seam_h = np.clip(1.0 - np.maximum(0.0, dy - 1.8) / 3.6, 0.0, 1.0) ** 1.4
            col_img = col_img * (1.0 - 0.86 * seam_h[:, None, None]) + groove_rgb[None, None, :] * (0.86 * seam_h[:, None, None])

        img[:, x0:x1, :] = col_img

    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), mode="RGB")
    out.save(out_path, optimize=True)
    print(f"[Textures Gate2.5] Saved {out_path} ({W}x{H} sharp anime honey-oak)")


def generate_blue_partition_2k(out_path: Path) -> None:
    """Generate 2048x2048 clean semi-matte sky-blue frosted PVC/polycarbonate plastic board (subtle ±2.2% light aging only!).

    Calibrated to 00623.jpg & BV17 f_017..f_025:
    - Physical material: semi-matte frosted sky-blue PVC/polycarbonate resin partition board (NOT dirty cloth felt!).
    - Noise grids use 3.1:1 vertical-to-horizontal frequency compensation (gh=16, gw=5) so 0.83m x 2.60m tall panels
      stays 100% isotropic in 3D world space (STRICTLY ZERO vertical brush streaks!).
    - Pure, clean cool sky-blue hue with ZERO warm/yellow stain drift; only gentle ±2.2% slight plastic usage/aging
      and fine matte PVC micro-grain.
    """
    W, H = 2048, 2048
    # Clean semi-matte cool sky-blue PVC board base calibrated to 00623.jpg & BV17 f_018
    base = np.array([129.0, 170.0, 206.0], dtype=np.float32)

    # Aspect-compensated (3.1:1 panel H:W) smooth isotropic plastic sheen/aging variation (zero vertical streaking!)
    n_broad = _smooth_tileable_noise(H, W, 13, 4, seed=211)
    n_mid = _smooth_tileable_noise(H, W, 28, 9, seed=212)
    n_fine_cloud = _smooth_tileable_noise(H, W, 62, 20, seed=213)

    # Fine frosted PVC micro-bead matte finish (±1.0 sRGB clean plastic micro-pebble)
    rng = np.random.default_rng(215)
    pvc_micro = rng.normal(0.0, 1.0, (H // 2, W // 2)).astype(np.float32)
    pvc_img = Image.fromarray(np.clip(pvc_micro * 16.0 + 128.0, 0, 255).astype(np.uint8), mode="L")
    pvc_img = pvc_img.filter(ImageFilter.GaussianBlur(radius=0.65)).resize((W, H), Image.Resampling.BILINEAR)
    micro = (np.array(pvc_img, dtype=np.float32) - 128.0) / 16.0

    # Gentle ±2.2% (~±4.2 sRGB) subtle plastic board aging / faint hand-wipe matte variation — clean & understated!
    wear = (0.50 * n_broad + 0.34 * n_mid + 0.16 * n_fine_cloud) - 0.50

    yy = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, W, dtype=np.float32)[None, :]

    # Delicate narrow aluminum-rail gasket edge shadow (matched in physical ~14mm width on all 4 sides: x/0.017, y/0.0055)
    edge_x = np.minimum(xx, 1.0 - xx) / 0.017
    edge_y = np.minimum(yy, 1.0 - yy) / 0.0055
    edge_d = np.minimum(edge_x, edge_y)
    inner_ao = 1.0 - 0.042 * np.exp(-edge_d)

    # Clean natural top-to-bottom daylight gradient + ultra-soft slight middle-height usage lift
    mid_lift = 0.014 * np.exp(-((yy - 0.52) / 0.28) ** 2) * np.sin(xx * math.pi)
    vert_grad = 1.032 - 0.068 * yy + mid_lift

    img = base[None, None, :] * (inner_ao * vert_grad)[:, :, None]
    # Strictly clean monochrome-cool sky-blue subtle variation (ZERO yellow/brown mud!)
    img += wear[:, :, None] * np.array([7.6, 8.8, 9.8], dtype=np.float32)
    img += micro[:, :, None] * 0.95

    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), mode="RGB")
    out.save(out_path, optimize=True)
    print(f"[Textures Gate2.5] Saved {out_path} ({W}x{H} clean semi-matte sky-blue PVC plastic board)")


def _extract_official_283_circle_mask(target_diameter: int) -> Image.Image:
    """Extract razor-sharp anti-aliased alpha mask of the official circular 283 emblem + dotted ring from ob_30660_binder.png."""
    im = Image.open(OFFICIAL_BINDER_PNG).convert("RGBA")
    arr = np.array(im, dtype=np.float32)

    # In ob_30660_binder.png (1024x1024): cyan bg = (76, 206, 255), white emblem = (255, 255, 255).
    # Circle emblem (including outer dotted ring) sits in x:[548..765], y:[548..765]; 'PRODUCTION' text is below y=772!
    crop = arr[544:768, 544:768, :]
    r_ch = crop[:, :, 0]
    alpha_f = np.clip((r_ch - 76.0) / (255.0 - 76.0), 0.0, 1.0)

    # Tighten tightest bounding box of the circular emblem
    ys, xs = np.where(alpha_f > 0.12)
    y0, y1 = max(0, ys.min() - 2), min(alpha_f.shape[0], ys.max() + 3)
    x0, x1 = max(0, xs.min() - 2), min(alpha_f.shape[1], xs.max() + 3)
    sub = alpha_f[y0:y1, x0:x1]

    # Pad to exact square centered on the circle
    sh, sw = sub.shape
    side = max(sh, sw)
    sq = np.zeros((side, side), dtype=np.float32)
    oy = (side - sh) // 2
    ox = (side - sw) // 2
    sq[oy : oy + sh, ox : ox + sw] = sub

    # Upscale at 2x target with Lanczos, apply clean crisp anti-aliased S-curve sharpening (vector-like crispness!)
    mask_u8 = np.clip(sq * 255.0, 0, 255).astype(np.uint8)
    mask_hi = Image.fromarray(mask_u8, mode="L").resize(
        (target_diameter * 2, target_diameter * 2), Image.Resampling.LANCZOS
    )
    arr_hi = np.array(mask_hi, dtype=np.float32) / 255.0
    # Crisp logistic edge restoration around 0.48 threshold (eliminates upscale blur while preserving smooth AA!)
    arr_sharp = 1.0 / (1.0 + np.exp(-18.0 * (arr_hi - 0.47)))
    arr_sharp = np.clip((arr_sharp - 0.015) / 0.97, 0.0, 1.0)
    out_mask = Image.fromarray((arr_sharp * 255.0).astype(np.uint8), mode="L").resize(
        (target_diameter, target_diameter), Image.Resampling.LANCZOS
    )
    return out_mask


def generate_screen_283_2k(out_path: Path) -> None:
    """Generate 2048x1328 (exact 1.542:1 Screen_283_VideoPlayer aspect) matching BV17 f_060.png!

    Drawn at 2x supersampling (4096x2656) and LANCZOS-downsampled for crisp broadcast-grade edges:
    - Luminous clean white screen background with delicate corner vignette
    - Concentric light-grey dynamic sweeping orbit arcs & rounded dash segments (exact f_060 motion graphic feel)
    - Authentic official 283 star-wing emblem + outer dotted ring in deep charcoal (#14171D)
    - Crisp bold tracked-out 'PRODUCTION' below the emblem
    """
    W_out, H_out = 2048, 1328
    S = 2
    W, H = W_out * S, H_out * S

    # Clean bright white broadcast background with ultra-subtle cool vignette
    yy = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    rad2 = 0.55 * (xx * xx) + 0.45 * (yy * yy)
    bg_lum = 250.0 - 9.0 * np.clip(rad2, 0.0, 1.4)
    bg = np.stack([bg_lum - 1.5, bg_lum, bg_lum + 2.0], axis=-1)
    canvas = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8), mode="RGB")
    draw = ImageDraw.Draw(canvas)

    cx = W * 0.50
    cy = H * 0.445  # Centered slightly high to leave room for PRODUCTION below (exact f_060 layout!)

    def _draw_rounded_arc(radius: float, start_deg: float, end_deg: float, width_px: int, color: tuple[int, int, int]) -> None:
        bbox = [cx - radius, cy - radius, cx + radius, cy + radius]
        draw.arc(bbox, start=start_deg, end=end_deg, fill=color, width=width_px)
        # PIL draw.arc strokes INWARD from bbox radius, so centerline is at (radius - width_px * 0.5)!
        r_mid = radius - width_px * 0.5
        cap_r = width_px * 0.5
        for ang_deg in (start_deg, end_deg):
            ar = math.radians(ang_deg)
            ex = cx + r_mid * math.cos(ar)
            ey = cy + r_mid * math.sin(ar)
            draw.ellipse([ex - cap_r, ey - cap_r, ex + cap_r, ey + cap_r], fill=color)

    # Dynamic concentric light-grey sweeping orbit arcs (strictly modeled after f_060.png, keeping PRODUCTION clear!)
    arc_specs = [
        # (radius_frac_H, start_deg, end_deg, width_frac_H, grey_color)
        (0.395, 146, 184, 0.017, (176, 179, 184)),
        (0.395, 206, 250, 0.017, (176, 179, 184)),
        (0.395, 292, 338, 0.017, (186, 189, 194)),
        (0.395, 8, 36, 0.017, (186, 189, 194)),
        (0.475, 134, 174, 0.021, (184, 187, 192)),
        (0.475, 205, 252, 0.015, (194, 197, 202)),
        (0.475, 315, 355, 0.020, (184, 187, 192)),
        (0.475, 14, 46, 0.015, (196, 199, 204)),
        (0.560, 145, 212, 0.023, (192, 195, 200)),
        (0.560, 234, 266, 0.016, (200, 203, 208)),
        (0.560, 332, 32, 0.022, (192, 195, 200)),
        (0.560, 118, 136, 0.018, (202, 205, 210)),
        (0.645, 128, 168, 0.024, (200, 203, 208)),
        (0.645, 196, 248, 0.024, (202, 205, 210)),
        (0.645, 305, 358, 0.024, (200, 203, 208)),
        (0.645, 34, 62, 0.018, (206, 209, 214)),
        (0.730, 142, 195, 0.026, (208, 211, 216)),
        (0.730, 322, 18, 0.026, (208, 211, 216)),
    ]
    for r_frac, a0, a1, w_frac, col in arc_specs:
        _draw_rounded_arc(r_frac * H, a0, a1, max(4, int(round(w_frac * H))), col)

    # Composite authentic official 283 star-wing emblem + outer dotted ring!
    logo_diam = int(round(H * 0.565))
    emblem_mask = _extract_official_283_circle_mask(logo_diam)
    ink_layer = Image.new("RGB", (logo_diam, logo_diam), (20, 22, 28))
    lx0 = int(round(cx - logo_diam * 0.5))
    ly0 = int(round(cy - logo_diam * 0.5))
    canvas.paste(ink_layer, (lx0, ly0), emblem_mask)

    # Crisp bold tracked-out 'PRODUCTION' below the circular emblem (matches f_060.png!)
    font_prod = _load_font(
        [
            r"C:\Windows\Fonts\segoeuib.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
            r"C:\Windows\Fonts\calibrib.ttf",
        ],
        size=int(round(H * 0.068)),
    )
    word = "PRODUCTION"
    tracking = int(round(H * 0.024))
    char_widths = [draw.textbbox((0, 0), ch, font=font_prod)[2] for ch in word]
    total_w = sum(char_widths) + tracking * (len(word) - 1)
    tx = cx - total_w * 0.5
    ty = cy + logo_diam * 0.5 + H * 0.048
    for ch, cw in zip(word, char_widths):
        draw.text((tx, ty), ch, fill=(24, 27, 34), font=font_prod)
        tx += cw + tracking

    out = canvas.resize((W_out, H_out), Image.Resampling.LANCZOS)
    out.save(out_path, optimize=True)
    print(f"[Textures Gate2] Saved {out_path} ({W_out}x{H_out})")


def _draw_schedule_sheet(
    draw: ImageDraw.ImageDraw,
    x0: int,
    y0: int,
    w: int,
    h: int,
    variant: int,
) -> None:
    """Draw crisp anti-aliased Japanese office schedule/notice sheet inside [x0..x0+w, y0..y0+h]."""
    # Paper fill + crisp border + subtle shadow inside slot
    draw.rectangle([x0, y0, x0 + w, y0 + h], fill=(248, 247, 242), outline=(182, 186, 192), width=3)

    font_h = _load_font([r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\meiryob.ttc", r"C:\Windows\Fonts\yugothb.ttc"], 24)
    font_s = _load_font([r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\meiryo.ttc"], 15)
    font_xs = _load_font([r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\meiryo.ttc"], 13)

    pad = 18
    # Corner silver pin rivets
    for px in (x0 + 14, x0 + w - 14):
        for py in (y0 + 14, y0 + h - 14):
            draw.ellipse([px - 5, py - 5, px + 5, py + 5], fill=(165, 172, 180), outline=(95, 102, 112), width=2)

    if variant == 0:
        # Sheet 1: Weekly Unit Schedule Timetable (fine grid + pastel blocks)
        draw.rectangle([x0 + pad, y0 + 28, x0 + w - pad, y0 + 68], fill=(56, 86, 128))
        draw.text((x0 + pad + 14, y0 + 34), "週間スケジュール", fill=(250, 252, 255), font=font_h)
        gx0, gy0, gx1, gy1 = x0 + pad, y0 + 82, x0 + w - pad, y0 + h - 28
        cols = 6
        rows = 14
        cw = (gx1 - gx0) / cols
        rh = (gy1 - gy0) / rows
        headers = ["時刻", "月", "火", "水", "木", "金"]
        draw.rectangle([gx0, gy0, gx1, gy0 + rh], fill=(224, 234, 245))
        for ci, hd in enumerate(headers):
            draw.text((gx0 + ci * cw + 10, gy0 + 14), hd, fill=(38, 52, 74), font=font_s)
        # Pastel schedule blocks
        blocks = [
            (1, 2, 4, (195, 228, 248), "ボイトレ"),
            (2, 5, 7, (250, 214, 224), "撮影"),
            (3, 1, 3, (252, 238, 186), "会議"),
            (4, 4, 7, (202, 240, 214), "レッスン"),
            (5, 3, 6, (218, 212, 248), "生配信"),
            (1, 8, 11, (252, 232, 195), "収録"),
            (3, 9, 12, (195, 228, 248), "自主練"),
            (5, 10, 13, (250, 214, 224), "衣装合"),
        ]
        for ci, r0, r1, bcol, blbl in blocks:
            bx0, by0 = gx0 + ci * cw + 3, gy0 + r0 * rh + 3
            bx1, by1 = gx0 + (ci + 1) * cw - 3, gy0 + r1 * rh - 3
            draw.rectangle([bx0, by0, bx1, by1], fill=bcol)
            draw.text((bx0 + 3, by0 + 8), blbl[:2], fill=(45, 55, 72), font=font_xs)
        # Grid lines
        for ci in range(cols + 1):
            x = int(round(gx0 + ci * cw))
            draw.line([(x, gy0), (x, gy1)], fill=(138, 148, 160), width=2 if ci in (0, 1, cols) else 1)
        for ri in range(rows + 1):
            y = int(round(gy0 + ri * rh))
            draw.line([(gx0, y), (gx1, y)], fill=(138, 148, 160), width=2 if ri in (0, 1, rows) else 1)
            if 1 <= ri < rows:
                draw.text((gx0 + 4, y + 12), f"{9 + ri}:00", fill=(72, 82, 96), font=font_xs)

    elif variant == 1:
        # Sheet 2: 283PRO Office Notice & Memo Board (matches taller central paper in 00623!)
        draw.rectangle([x0 + pad, y0 + 28, x0 + w - pad, y0 + 68], fill=(42, 64, 96))
        draw.text((x0 + pad + 18, y0 + 34), "283プロ お知らせ", fill=(252, 253, 255), font=font_h)
        y_cur = y0 + 88
        sections = [
            ("■ 今週の連絡事項", [
                "・2F 大会議室の利用予約は前日まで",
                "・配信機材は使用後に電源OFF確認",
                "・茶水间の備品補充は金曜日予定",
            ]),
            ("■ ライブ・収録予定", [
                "・合同リハーサル  14:00～17:30",
                "・OUR STREAM 生放送  19:00～",
                "・衣装フィッティング 翌週火曜",
            ]),
            ("■ スタッフメモ", [
                "・新規楽曲デモ音源 共有フォルダ",
                "・ホワイトボード清掃済み",
            ]),
        ]
        for title, items in sections:
            draw.rectangle([x0 + pad, y_cur, x0 + w - pad, y_cur + 30], fill=(232, 238, 246))
            draw.text((x0 + pad + 8, y_cur + 5), title, fill=(38, 56, 86), font=font_s)
            y_cur += 40
            for ln in items:
                draw.text((x0 + pad + 10, y_cur), ln, fill=(58, 66, 78), font=font_xs)
                draw.line([(x0 + pad + 8, y_cur + 22), (x0 + w - pad - 8, y_cur + 22)], fill=(215, 220, 228), width=1)
                y_cur += 30
            y_cur += 16
        # Bottom compact 4-week calendar grid
        cy0 = y0 + h - 220
        draw.rectangle([x0 + pad, cy0, x0 + w - pad, y0 + h - 30], fill=(244, 246, 250), outline=(145, 154, 168), width=2)
        for r in range(1, 5):
            yy = cy0 + int((y0 + h - 30 - cy0) * r / 5)
            draw.line([(x0 + pad, yy), (x0 + w - pad, yy)], fill=(185, 192, 202), width=1)
        for c in range(1, 7):
            xx = x0 + pad + int((w - 2 * pad) * c / 7)
            draw.line([(xx, cy0), (xx, y0 + h - 30)], fill=(185, 192, 202), width=1)

    else:
        # Sheet 3 / 4: Clean Japanese Office Roster & Notice Memo (crisp high-contrast lines matching 00623!)
        if variant == 2:
            draw.rectangle([x0 + pad, y0 + 26, x0 + w - pad, y0 + 62], fill=(48, 88, 124))
            draw.text((x0 + pad + 14, y0 + 32), "レッスン予定表", fill=(252, 253, 255), font=font_h)
            gx0, gy0, gx1, gy1 = x0 + pad, y0 + 78, x0 + w - pad, y0 + h - 28
            rows, cols = 12, 4
            cw = (gx1 - gx0) / cols
            rh = (gy1 - gy0) / rows
            for ri in range(rows):
                if ri % 2 == 1:
                    draw.rectangle([gx0, gy0 + ri * rh, gx1, gy0 + (ri + 1) * rh], fill=(236, 242, 249))
            rng = np.random.default_rng(309)
            for ri in range(1, rows):
                for ci in range(1, cols):
                    if rng.random() < 0.65:
                        bx = int(gx0 + ci * cw + 6)
                        by = int(gy0 + ri * rh + rh * 0.30)
                        bw = int(rng.uniform(0.45, 0.80) * (cw - 12))
                        draw.rounded_rectangle([bx, by, bx + bw, by + 11], radius=3, fill=(68, 82, 102))
                        if rng.random() < 0.5:
                            draw.rounded_rectangle([bx, by + 17, bx + int(bw * 0.65), by + 25], radius=3, fill=(118, 132, 150))
            for ci in range(cols + 1):
                x = int(round(gx0 + ci * cw))
                draw.line([(x, gy0), (x, gy1)], fill=(96, 108, 124), width=3 if ci in (0, cols) else 2)
            for ri in range(rows + 1):
                y = int(round(gy0 + ri * rh))
                draw.line([(gx0, y), (gx1, y)], fill=(96, 108, 124), width=3 if ri in (0, 1, rows) else 2)
        else:
            # Sheet 4: Upper compact unit memo / broadcast shift notice (00623 panel 1 upper sheet!)
            draw.rectangle([x0 + pad, y0 + 28, x0 + w - pad, y0 + 68], fill=(38, 54, 82))
            draw.text((x0 + pad + 12, y0 + 35), "283 連絡表", fill=(252, 253, 255), font=font_h)
            y_cur = y0 + 92
            for sec_i in range(6):
                draw.rectangle([x0 + pad, y_cur, x0 + w - pad, y_cur + 24], fill=(224, 234, 246))
                draw.rectangle([x0 + pad + 8, y_cur + 6, x0 + pad + int((w - 2 * pad) * 0.56), y_cur + 17], fill=(54, 72, 98))
                y_cur += 36
                for li in range(3):
                    lw = int((w - 2 * pad - 16) * (0.86 if li < 2 else 0.58))
                    draw.rectangle([x0 + pad + 8, y_cur, x0 + pad + 8 + lw, y_cur + 9], fill=(82, 92, 108))
                    draw.line([(x0 + pad, y_cur + 18), (x0 + w - pad, y_cur + 18)], fill=(200, 208, 218), width=1)
                    y_cur += 28
                y_cur += 14


def _generate_00623_abstract_painting(w: int, h: int) -> Image.Image:
    """Generate vivid high-luminance yellow / navy / turquoise-pink-white marbled watercolor painting from 00623.jpg!"""
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]

    wx = _smooth_tileable_noise(h, w, 6, 6, seed=401)
    wy = _smooth_tileable_noise(h, w, 6, 6, seed=402)
    w2 = _smooth_tileable_noise(h, w, 12, 12, seed=403)
    swirl = np.sin((xx * 5.2 + wx * 2.6 + w2 * 0.9) * math.pi) * np.cos((yy * 4.4 + wy * 2.8) * math.pi)
    swirl2 = np.sin((yy * 6.0 - wx * 2.2 + xx * 3.0) * math.pi)

    canvas = np.zeros((h, w, 3), dtype=np.float32)
    # Bright luminous watercolor paper white
    canvas[:, :, :] = np.array([254.0, 253.0, 248.0], dtype=np.float32)

    # Top-left bright pastel sakura-pink & soft butter-yellow watercolor wash
    pink_mask = np.clip((0.55 - yy) * 2.2 + 0.5 * swirl, 0.0, 1.0) * np.clip(0.8 - swirl2, 0.0, 1.0)
    pink_col = np.array([252.0, 198.0, 224.0], dtype=np.float32)
    canvas = canvas * (1.0 - 0.72 * pink_mask[:, :, None]) + pink_col * (0.72 * pink_mask[:, :, None])

    # Electric bright turquoise / aqua-mint marbling across lower-mid left
    cyan_mask = np.clip((yy - 0.18) * 1.9 + 0.72 * swirl, 0.0, 1.0)
    cyan_band = np.clip((swirl + 0.35) * 2.4, 0.0, 1.0) * cyan_mask
    cyan_col = np.array([24.0, 238.0, 212.0], dtype=np.float32)
    mint_col = np.array([150.0, 250.0, 224.0], dtype=np.float32)
    canvas = canvas * (1.0 - 0.90 * cyan_band[:, :, None]) + cyan_col * (0.90 * cyan_band[:, :, None])

    y_mid_ramp = np.clip((yy - 0.14) / 0.22, 0.0, 1.0)
    y_low_ramp = np.clip((yy - 0.24) / 0.20, 0.0, 1.0)
    x_mid_ramp = np.clip((xx - 0.18) / 0.24, 0.0, 1.0)

    mint_band = np.clip((swirl2 + 0.25) * 1.9, 0.0, 1.0) * np.clip(1.0 - cyan_band, 0.0, 1.0) * y_mid_ramp
    canvas = canvas * (1.0 - 0.62 * mint_band[:, :, None]) + mint_col * (0.62 * mint_band[:, :, None])

    vein = np.exp(-((swirl - 0.06) / 0.11) ** 2) * y_low_ramp
    canvas = canvas * (1.0 - 0.88 * vein[:, :, None]) + np.array([255.0, 255.0, 252.0]) * (0.88 * vein[:, :, None])

    yel_splash = np.clip((0.46 - yy) * 2.4 + 0.55 * swirl2, 0.0, 1.0) * x_mid_ramp
    canvas = canvas * (1.0 - 0.62 * yel_splash[:, :, None]) + np.array([252.0, 244.0, 110.0]) * (0.62 * yel_splash[:, :, None])

    # Right 33% vibrant high-key lemon yellow + crisp deep royal navy color block
    split_x = int(w * 0.67)
    split_y = int(h * 0.38)
    tex = (_smooth_tileable_noise(h, w, 24, 24, seed=409) - 0.5) * 8.0
    canvas[:split_y, split_x:, :] = np.array([250.0, 242.0, 74.0]) + tex[:split_y, split_x:, None]
    canvas[split_y:, split_x:, :] = np.array([38.0, 58.0, 124.0]) + tex[split_y:, split_x:, None]

    grain = (_smooth_tileable_noise(h, w, 64, 64, seed=410) - 0.5) * 5.0
    canvas = np.clip(canvas + grain[:, :, None], 0, 255).astype(np.uint8)
    return Image.fromarray(canvas, mode="RGB")


def _generate_idol_promo_poster(w: int, h: int) -> Image.Image:
    """Generate vibrant anime idol promo poster for Kitchen East Wall (`X=6.480m`, matching BV17 f_015.png!)."""
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]

    # Radiant sky-cyan -> pastel sakura -> warm golden-peach diagonal gradient
    t = np.clip(0.65 * yy + 0.35 * xx, 0.0, 1.0)
    c_top = np.array([105.0, 206.0, 252.0], dtype=np.float32)
    c_mid = np.array([252.0, 178.0, 218.0], dtype=np.float32)
    c_bot = np.array([255.0, 224.0, 140.0], dtype=np.float32)
    bg = np.where(
        t[:, :, None] < 0.55,
        c_top * (1.0 - t[:, :, None] / 0.55) + c_mid * (t[:, :, None] / 0.55),
        c_mid * (1.0 - (t[:, :, None] - 0.55) / 0.45) + c_bot * ((t[:, :, None] - 0.55) / 0.45),
    )
    im = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8), mode="RGB")
    draw = ImageDraw.Draw(im)

    # Dynamic diagonal stage light ribbons (anime idol concert poster graphic!)
    draw.polygon([(0, int(h * 0.16)), (w, int(h * 0.04)), (w, int(h * 0.24)), (0, int(h * 0.38))], fill=(255, 255, 255))
    draw.polygon([(0, int(h * 0.62)), (w, int(h * 0.46)), (w, int(h * 0.58)), (0, int(h * 0.74))], fill=(255, 246, 172))
    draw.polygon([(0, int(h * 0.72)), (w, int(h * 0.56)), (w, int(h * 0.62)), (0, int(h * 0.78))], fill=(68, 198, 248))

    # Stylized 3-color prism stage star/diamond centerpiece (representing illumination STARS / 283 idols!)
    cx, cy = w * 0.50, h * 0.48
    # Soft circular spotlight halo
    draw.ellipse([cx - 290, cy - 290, cx + 290, cy + 290], fill=(255, 252, 248), outline=(255, 215, 92), width=10)
    draw.ellipse([cx - 255, cy - 255, cx + 255, cy + 255], fill=(250, 244, 255), outline=(92, 196, 252), width=6)

    # Stylized colorful overlapping prism shards / idol silhouettes motif
    draw.polygon([(cx - 170, cy + 165), (cx - 75, cy - 155), (cx + 18, cy + 145)], fill=(255, 118, 172))
    draw.polygon([(cx - 55, cy + 175), (cx + 25, cy - 185), (cx + 125, cy + 165)], fill=(62, 186, 252))
    draw.polygon([(cx + 15, cy + 165), (cx + 125, cy - 135), (cx + 195, cy + 155)], fill=(255, 208, 68))

    # Crisp 4-point anime sparkles
    def _sparkle(sx: float, sy: float, r: float, col: tuple[int, int, int]) -> None:
        r2 = r * 0.24
        pts = [
            (sx, sy - r), (sx + r2, sy - r2), (sx + r, sy), (sx + r2, sy + r2),
            (sx, sy + r), (sx - r2, sy + r2), (sx - r, sy), (sx - r2, sy - r2),
        ]
        draw.polygon(pts, fill=col)

    for sx, sy, sr, scol in [
        (w * 0.16, h * 0.26, 48, (255, 224, 72)),
        (w * 0.84, h * 0.22, 42, (255, 122, 178)),
        (w * 0.82, h * 0.68, 52, (72, 198, 255)),
        (w * 0.18, h * 0.72, 38, (255, 255, 255)),
        (w * 0.50, h * 0.25, 34, (255, 214, 78)),
    ]:
        _sparkle(sx, sy, sr, scol)

    # Clean bold graphic typography banner
    font_big = _load_font([r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"], 72)
    font_med = _load_font([r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"], 42)
    font_sm = _load_font([r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\arialbd.ttf"], 30)

    # Top title pill
    draw.rounded_rectangle([54, 44, w - 54, 152], radius=22, fill=(36, 56, 114))
    draw.text((104, 62), "SHINY COLORS", fill=(255, 255, 255), font=font_big)

    # Bottom event info banner (cleanly centered inside box!)
    draw.rounded_rectangle([54, h - 228, w - 54, h - 46], radius=22, fill=(255, 255, 255), outline=(56, 112, 188), width=6)
    for txt, fnt, ty, col in [
        ("283 LIVE STAGE", font_med, h - 210, (42, 68, 128)),
        ("OUR STREAM SPECIAL!", font_sm, h - 150, (232, 74, 138)),
        ("283 PRODUCTION", font_sm, h - 104, (86, 118, 162)),
    ]:
        tb = draw.textbbox((0, 0), txt, font=fnt)
        tw = tb[2] - tb[0]
        draw.text(((w - tw) * 0.5, ty), txt, fill=col, font=fnt)

    # Crisp clean outer white margin border
    draw.rectangle([10, 10, w - 10, h - 10], outline=(255, 255, 255), width=16)
    return im


def generate_posters_schedules_atlas_2k(out_path: Path) -> None:
    """Generate 2048x2048 4-quadrant high-res atlas (`T_Meet2F_Posters_Schedules_2K.png`).

    UV layout (Blender UV origin = bottom-left, PIL origin = top-left!):
    - Top-Left    PIL x:[0..1024],    y:[0..1024]    -> Blender U:[0.0, 0.5], V:[0.5, 1.0]: 3 Japanese Schedule Sheets
      * Sheet 0: U:[0.0156, 0.1641], V:[0.5156, 0.9844] (PIL x:[32..336], y:[32..992])
      * Sheet 1: U:[0.1758, 0.3242], V:[0.5156, 0.9844] (PIL x:[360..664], y:[32..992])
      * Sheet 2: U:[0.3359, 0.4844], V:[0.5156, 0.9844] (PIL x:[688..992], y:[32..992])
    - Top-Right   PIL x:[1024..2048], y:[0..1024]    -> Blender U:[0.5, 1.0], V:[0.5, 1.0]: 00623 Abstract Watercolor Art
      * Art:     U:[0.5156, 0.9844], V:[0.5156, 0.9844] (PIL x:[1056..2016], y:[32..992])
    - Bottom-Left PIL x:[0..1024],    y:[1024..2048] -> Blender U:[0.0, 0.5], V:[0.0, 0.5]: Kitchen Wall Idol Promo Poster
      * Poster:  U:[0.0156, 0.4844], V:[0.0156, 0.4844] (PIL x:[32..992], y:[1056..2016])
    - Bottom-Right PIL x:[1024..2048], y:[1024..2048]-> Blender U:[0.5, 1.0], V:[0.0, 0.5]: Warm Cream Wall Plaster + 283 Emblem Accent
    """
    W, H = 2048, 2048
    atlas = Image.new("RGB", (W, H), (238, 236, 230))
    draw = ImageDraw.Draw(atlas)

    # Quadrant 1 (Top-Left): 4 Japanese Schedule & Notice Sheets (matching all 4 sheets on 00623 blue partition!)
    _draw_schedule_sheet(draw, 16, 32, 228, 960, variant=0)
    _draw_schedule_sheet(draw, 260, 32, 228, 960, variant=1)
    _draw_schedule_sheet(draw, 504, 32, 228, 960, variant=2)
    _draw_schedule_sheet(draw, 748, 32, 228, 960, variant=3)

    # Quadrant 2 (Top-Right): 00623 Abstract Watercolor Geometric Framed Art
    art_im = _generate_00623_abstract_painting(960, 960)
    atlas.paste(art_im, (1056, 32))

    # Quadrant 3 (Bottom-Left): Kitchen East Wall Colorful Idol Promo Poster (f_015.png!)
    poster_im = _generate_idol_promo_poster(960, 960)
    atlas.paste(poster_im, (32, 1056))

    # Quadrant 4 (Bottom-Right): Soft Cream Matte Anime Plaster Texture (tileable accent)
    n_p1 = _smooth_tileable_noise(960, 960, 10, 10, seed=501)
    n_p2 = _smooth_tileable_noise(960, 960, 32, 32, seed=502)
    plaster = np.array([232.0, 224.0, 202.0], dtype=np.float32)[None, None, :] + (
        (0.65 * n_p1 + 0.35 * n_p2 - 0.5) * 9.0
    )[:, :, None]
    atlas.paste(Image.fromarray(np.clip(plaster, 0, 255).astype(np.uint8), mode="RGB"), (1056, 1056))

    atlas.save(out_path, optimize=True)
    print(f"[Textures Gate2] Saved {out_path} ({W}x{H})")


def generate_drop_shadow_decal(out_path: Path) -> None:
    """Generate 512x512 RGBA soft warm brown-grey radial/superellipse contact shadow decal for movable props."""
    S = 512
    yy = np.linspace(-1.0, 1.0, S, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, S, dtype=np.float32)[None, :]
    # Superellipse distance (p=2.6: soft rounded rectangle matching tables, chairs, cabinets!)
    d = (np.abs(xx) ** 2.6 + np.abs(yy) ** 2.6) ** (1.0 / 2.6)
    # Smooth Gaussian/quintic falloff: peak alpha = 0.30 -> ~sRGB 0.72 gentle warm darkening, zero hard edge!
    t = np.clip((d - 0.12) / 0.84, 0.0, 1.0)
    smooth = 1.0 - (t * t * t * (t * (t * 6.0 - 15.0) + 10.0))
    alpha = np.clip(smooth * 0.30, 0.0, 1.0)

    rgba = np.zeros((S, S, 4), dtype=np.uint8)
    # Warm translucent brown-grey shadow tint (never muddy black!)
    rgba[:, :, 0] = 58
    rgba[:, :, 1] = 48
    rgba[:, :, 2] = 40
    rgba[:, :, 3] = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)

    Image.fromarray(rgba, mode="RGBA").save(out_path, optimize=True)
    print(f"[Textures Gate2] Saved {out_path} ({S}x{S} RGBA)")


def generate_binder_spines_2k(out_path: Path) -> None:
    """Generate 2048x2048 Japanese King Jim archival ring-binder spine & paper-edge texture (`T_Meet2F_BinderSpines_2K.png`).

    UV layout (Blender UV origin = bottom-left, PIL origin = top-left):
    - Top 75% (PIL y:[0..1536] -> Blender V:[0.25..1.00]): 8 crisp archival binder spines (`x = i*256 .. (i+1)*256`)
      * Distinct off-white / light-cool-grey / pale-blue-grey King Jim color schemes
      * Top color-coded band + crisp framed index label box with horizontal title lines
      * Iconic high-contrast dark circular finger-pull hole with silver metal eyelet ring in lower third!
    - Bottom 25% (PIL y:[1536..2048] -> Blender V:[0.00..0.25]): Fine layered cream/white document page-edge lines
    """
    W, H = 2048, 2048
    spine_h = 1536
    im = Image.new("RGB", (W, H), (234, 236, 240))
    draw = ImageDraw.Draw(im)

    font_code = _load_font([r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"], 28)
    font_jp = _load_font([r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\meiryob.ttc"], 24)

    # 8 King Jim binder styles matching 00623.jpg row 3 left (white/light-grey & pale-ice-blue variants!)
    spine_specs = [
        ((232, 236, 240), (156, 184, 212), (248, 250, 252), "283-01", "企画資料"),
        ((238, 240, 242), (170, 178, 188), (250, 250, 252), "283-02", "楽曲管理"),
        ((224, 232, 242), (124, 162, 202), (248, 250, 254), "283-03", "収録台本"),
        ((240, 241, 243), (186, 192, 200), (252, 252, 254), "283-04", "衣装一覧"),
        ((228, 234, 240), (144, 174, 206), (248, 250, 252), "283-05", "ライブ"),
        ((236, 238, 240), (162, 172, 184), (250, 251, 252), "283-06", "進行表"),
        ((216, 224, 234), (112, 148, 188), (246, 249, 252), "283-07", "経理控"),
        ((234, 236, 238), (150, 160, 174), (250, 250, 252), "283-08", "番組資料"),
    ]

    sw = W // 8  # 256 px per spine
    for i, (body_col, band_col, lbl_col, code, jp_lbl) in enumerate(spine_specs):
        x0 = i * sw
        x1 = x0 + sw
        # Base spine body + gentle left-to-right cylindrical shading
        draw.rectangle([x0, 0, x1 - 1, spine_h - 1], fill=body_col)
        # Left highlight + right shadow edge so adjacent binders separate cleanly!
        draw.rectangle([x0, 0, x0 + 10, spine_h - 1], fill=tuple(min(255, c + 12) for c in body_col))
        draw.rectangle([x1 - 12, 0, x1 - 1, spine_h - 1], fill=tuple(max(0, c - 26) for c in body_col))
        draw.line([(x0, 0), (x0, spine_h - 1)], fill=(120, 128, 140), width=4)
        draw.line([(x1 - 2, 0), (x1 - 2, spine_h - 1)], fill=(95, 104, 116), width=4)

        # Top colored King Jim header band
        draw.rectangle([x0 + 18, 42, x1 - 18, 192], fill=band_col)
        draw.rectangle([x0 + 18, 192, x1 - 18, 206], fill=tuple(max(0, c - 32) for c in band_col))
        draw.text((x0 + 58, 96), code, fill=(252, 253, 255), font=font_code)

        # Crisp framed white spine label card (upper-middle)
        lx0, ly0, lx1, ly1 = x0 + 28, 246, x1 - 28, 760
        draw.rectangle([lx0, ly0, lx1, ly1], fill=lbl_col, outline=(138, 148, 162), width=4)
        # Inner thin horizontal title block + index bars
        draw.rectangle([lx0 + 14, ly0 + 18, lx1 - 14, ly0 + 72], fill=tuple(min(255, c + 28) for c in band_col))
        draw.text((lx0 + 36, ly0 + 30), jp_lbl, fill=(42, 54, 72), font=font_jp)
        for li in range(6):
            ry = ly0 + 110 + li * 62
            draw.line([(lx0 + 16, ry), (lx1 - 16, ry)], fill=(172, 180, 192), width=3)
            bar_w = int((lx1 - lx0 - 44) * (0.78 if li % 2 == 0 else 0.52))
            draw.rectangle([lx0 + 20, ry - 20, lx0 + 20 + bar_w, ry - 8], fill=(98, 108, 122))

        # Lower small rectangular index tag
        draw.rectangle([x0 + 38, 840, x1 - 38, 955], fill=lbl_col, outline=(152, 160, 172), width=3)
        draw.rectangle([x0 + 54, 878, x1 - 54, 894], fill=(116, 126, 140))
        draw.rectangle([x0 + 68, 912, x1 - 68, 924], fill=(154, 162, 174))

        # ICONIC JAPANESE KING JIM FINGER-PULL HOLE (bold dark inner cavity + metallic silver grommet ring!)
        cx = (x0 + x1) // 2
        cy = 1235
        r_ring = 52
        r_hole = 37
        draw.ellipse([cx - r_ring, cy - r_ring, cx + r_ring, cy + r_ring], fill=(182, 190, 200), outline=(92, 100, 112), width=4)
        draw.ellipse([cx - r_hole, cy - r_hole, cx + r_hole, cy + r_hole], fill=(34, 38, 46), outline=(22, 25, 32), width=3)
        # Subtle inner specular arc on bottom rim of eyelet
        draw.arc([cx - r_ring + 4, cy - r_ring + 4, cx + r_ring - 4, cy + r_ring - 4], start=25, end=155, fill=(238, 242, 248), width=4)

        # Bottom subtle reinforcement stripe
        draw.rectangle([x0 + 16, spine_h - 90, x1 - 16, spine_h - 36], fill=tuple(max(0, c - 18) for c in body_col))

    # Bottom 25% (y:[1536..2048]): Fine vertical stacked paper-edge sheet texture
    draw.rectangle([0, spine_h, W - 1, H - 1], fill=(246, 245, 240))
    rng = np.random.default_rng(28399)
    for x in range(0, W, 6):
        shade = int(rng.integers(212, 244))
        draw.line([(x, spine_h), (x, H - 1)], fill=(shade, shade - 1, shade - 4), width=2)
    for y in range(spine_h, H, 18):
        shade = int(rng.integers(228, 248))
        draw.line([(0, y), (W - 1, y)], fill=(shade, shade, shade - 2), width=1)

    im.save(out_path, optimize=True)
    print(f"[Textures Gate2.5] Saved {out_path} ({W}x{H} King Jim binder spines + paper edges)")


def generate_clean_whiteboard_2k(out_path: Path) -> None:
    """Derive clean matte-white dry-erase `T_Meet2F_WhiteBoard_Clean_2K.png` from official `ob_10351_whiteboardanime.png`.

    Preserves 100% of the official aluminum bezel frame, marker tray, rolling legs & casters while replacing
    the W.I.N.G. graffiti interior (`x in [31..2006], y in [1238..2005]`) with clean matte off-white matching f_028/f_060!
    """
    src = OFFICIAL_TEX_DIR / "ob_10351_whiteboardanime.png"
    im = Image.open(src).convert("RGB")
    arr = np.array(im, dtype=np.float32)

    x0, x1 = 31, 2007
    y0, y1 = 1238, 2006
    bh, bw = y1 - y0, x1 - x0

    yy = np.linspace(0.0, 1.0, bh, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, bw, dtype=np.float32)[None, :]

    # Crisp clean anime dry-erase white with ultra-subtle top-down gradient & soft inner bevel AO along aluminum frame
    base = np.array([239.0, 242.0, 246.0], dtype=np.float32)[None, None, :] - yy[:, :, None] * np.array([10.0, 9.0, 7.0], dtype=np.float32)
    edge_x = np.minimum(xx, 1.0 - xx) * bw
    edge_y = np.minimum(yy, 1.0 - yy) * bh
    edge_px = np.minimum(edge_x, edge_y)
    frame_ao = 1.0 - 0.11 * np.exp(-edge_px / 10.0)
    # Tiny gentle top-lip shadow cast by upper frame edge
    top_ao = 1.0 - 0.06 * np.exp(-edge_y / 18.0)

    clean_board = base * (frame_ao * top_ao)[:, :, None]
    arr[y0:y1, x0:x1, :] = clean_board

    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")
    out.save(out_path, optimize=True)
    print(f"[Textures Gate2.5] Saved {out_path} (clean dry-erase board preserving official aluminum frame)")


def collect_official_prism_textures() -> dict[str, str]:
    """Read-only copy of the 8 official PRISM prop diffuse PNGs (incl. Ob_10300_Handycam!) into `textures/meet_2f/official/`."""
    OFFICIAL_TEX_DIR.mkdir(parents=True, exist_ok=True)
    with MEASURED_JSON.open("r", encoding="utf-8") as f:
        data = json.load(f)
    lookup = {entry["prop_id"]: entry for entry in data["props"]}
    copied: dict[str, str] = {}
    for pid in OFFICIAL_PROP_IDS:
        src = Path(lookup[pid]["main_diffuse_texture"])
        dst = OFFICIAL_TEX_DIR / src.name
        if not dst.exists() or dst.stat().st_size != src.stat().st_size:
            shutil.copy2(src, dst)
        copied[pid] = str(dst)
    # 8th official texture: Ob_10300_Handycam (`bgmodel_0473_02.png` -> `official/ob_10300_handycam.png`)
    if OFFICIAL_HANDYCAM_PNG.exists():
        dst_hc = OFFICIAL_TEX_DIR / "ob_10300_handycam.png"
        if not dst_hc.exists() or dst_hc.stat().st_size != OFFICIAL_HANDYCAM_PNG.stat().st_size:
            shutil.copy2(OFFICIAL_HANDYCAM_PNG, dst_hc)
        copied["ob_10300_handycam"] = str(dst_hc)
    print(f"[Textures Gate2.5] Collected {len(copied)} official PRISM textures -> {OFFICIAL_TEX_DIR}")
    return copied


def compose_textures_sheet(out_png: Path) -> None:
    """Compose `gate2_meet_textures_sheet.png` (1920x1080) showcasing the 4 newly authored 2K textures."""
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    canvas = Image.new("RGB", (1920, 1080), (18, 22, 30))
    draw = ImageDraw.Draw(canvas)
    font_t = _load_font([r"C:\Windows\Fonts\msyhbd.ttc"], 24)
    font_h = _load_font([r"C:\Windows\Fonts\msyhbd.ttc"], 18)
    font_s = _load_font([r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\consola.ttf"], 14)

    draw.text((28, 18), "2F 大会议室 & 直播角 · Gate 2 自研 2K 二次元手绘/矢量贴图审计拼版", fill=(246, 249, 255), font=font_t)
    draw.text(
        (28, 50),
        "Output: D:\\283_World\\blender\\textures\\meet_2f\\  |  Zero Knots · Clean Anime Palette · 2x Supersampled Vector Logos",
        fill=(155, 205, 240),
        font=font_s,
    )

    cards = [
        (
            "① T_Meet2F_WoodFloor_2K.png (2048×2048)",
            "二次元暖橡木顺纹窄条地板 (0.125m/条 · 沿Y南北向 · 零树瘤结疤 · ±3%明度层次)",
            TEX_DIR / "T_Meet2F_WoodFloor_2K.png",
            (28, 86, 944, 560),
        ),
        (
            "② T_Meet2F_BluePartition_2K.png (2048×2048)",
            "水粉雾霾天蓝吸音布纹 (还原 00623 右侧4扇屏风柔和羊毛毡云朵肌理)",
            TEX_DIR / "T_Meet2F_BluePartition_2K.png",
            (976, 86, 1892, 560),
        ),
        (
            "③ T_Meet2F_Screen283_2K.png (2048×1328 · 1.542:1)",
            "高清矢量 283 PRODUCTION 直播屏 (严格对照 f_060.png 弧形轨线+圆点环+官方星翼徽章)",
            TEX_DIR / "T_Meet2F_Screen283_2K.png",
            (28, 582, 944, 1056),
        ),
        (
            "④ T_Meet2F_Posters_Schedules_2K.png (2048×2048)",
            "四区合图：3张日文排班通告表 / 00623 黄青蓝水彩几何画 / 茶水间凸墙偶像宣传海报",
            TEX_DIR / "T_Meet2F_Posters_Schedules_2K.png",
            (976, 582, 1892, 1056),
        ),
    ]

    for title, desc, img_path, (x0, y0, x1, y1) in cards:
        draw.rounded_rectangle([x0, y0, x1, y1], radius=10, fill=(28, 34, 46), outline=(58, 70, 92), width=2)
        draw.text((x0 + 14, y0 + 10), title, fill=(242, 246, 255), font=font_h)
        draw.text((x0 + 14, y0 + 36), desc, fill=(168, 184, 206), font=font_s)

        im = Image.open(img_path).convert("RGB")
        box_w = (x1 - x0) - 28
        box_h = (y1 - y0) - 72
        # Preserve aspect ratio cleanly inside card box
        scale = min(box_w / im.width, box_h / im.height)
        nw, nh = int(round(im.width * scale)), int(round(im.height * scale))
        im_fit = im.resize((nw, nh), Image.Resampling.LANCZOS)
        px = x0 + 14 + (box_w - nw) // 2
        py = y0 + 60 + (box_h - nh) // 2
        draw.rectangle([px - 2, py - 2, px + nw + 2, py + nh + 2], outline=(92, 106, 130), width=2)
        canvas.paste(im_fit, (px, py))

    canvas.save(out_png, quality=95)
    print(f"[Textures Gate2] Saved texture audit sheet -> {out_png}")


def generate_all_gate2_textures() -> dict[str, str]:
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    paths = {
        "wood_floor": TEX_DIR / "T_Meet2F_WoodFloor_2K.png",
        "blue_partition": TEX_DIR / "T_Meet2F_BluePartition_2K.png",
        "screen_283": TEX_DIR / "T_Meet2F_Screen283_2K.png",
        "posters_schedules": TEX_DIR / "T_Meet2F_Posters_Schedules_2K.png",
        "binder_spines": TEX_DIR / "T_Meet2F_BinderSpines_2K.png",
        "whiteboard_clean": TEX_DIR / "T_Meet2F_WhiteBoard_Clean_2K.png",
        "drop_shadow": TEX_DIR / "T_Meet2F_DropShadow_Soft.png",
    }
    official = collect_official_prism_textures()
    generate_wood_floor_2k(paths["wood_floor"])
    generate_blue_partition_2k(paths["blue_partition"])
    generate_screen_283_2k(paths["screen_283"])
    generate_posters_schedules_atlas_2k(paths["posters_schedules"])
    generate_binder_spines_2k(paths["binder_spines"])
    generate_clean_whiteboard_2k(paths["whiteboard_clean"])
    generate_drop_shadow_decal(paths["drop_shadow"])
    compose_textures_sheet(RENDER_DIR / "gate2_meet_textures_sheet.png")
    return {k: str(v) for k, v in paths.items()} | {f"official_{k}": v for k, v in official.items()}


if __name__ == "__main__":
    generate_all_gate2_textures()
