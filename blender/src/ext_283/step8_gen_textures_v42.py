"""Generate v42 Step 8 high-res anime streetscape PBR textures in system Python (PIL + numpy + cv2):
  1. sidewalk_north_pavers_{albedo,bump,rough}.png (2048x2048 crisp 00018.jpg large light-grey square stone slabs)
  2. alley_west_pavers_{albedo,bump,rough}.png     (2048x2048 crisp 00018.jpg running-bond cool stone pavers)
  3. vending_display_panel_v42.png                 (1024x512 crisp Japanese anime drink machine header & COLD/HOT bar)
  4. Keeps existing city_window_atlas & seirei_clinic_sign_official intact for isolated Env_Surroundings_Placeholder.
"""

from __future__ import annotations

import math
import random
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

STEP8_TEX_DIR = Path(r"D:\283_World\blender\textures\ext_283\step8_v42_city")


def _soft_watercolor_noise(h: int, w: int, seed: int, scale: int = 32) -> np.ndarray:
    """Smooth tileable-friendly gouache mottling field in [-1, 1]."""
    rng = np.random.default_rng(seed)
    gh, gw = max(4, h // scale), max(4, w // scale)
    grid = rng.uniform(-1.0, 1.0, (gh, gw)).astype(np.float32)
    up = cv2.resize(grid, (w, h), interpolation=cv2.INTER_CUBIC)
    grid2 = rng.uniform(-1.0, 1.0, (gh * 2, gw * 2)).astype(np.float32)
    up2 = cv2.resize(grid2, (w, h), interpolation=cv2.INTER_CUBIC)
    return 0.65 * up + 0.35 * up2


def generate_stone_paver_set(
    prefix: str,
    cols: int,
    rows: int,
    running_bond: bool,
    base_rgb: tuple[int, int, int],
    grout_rgb: tuple[int, int, int],
    seed: int,
    size: int = 2048,
) -> dict[str, str]:
    """Generate crisp 2048x2048 anime gouache stone paver albedo, bump & roughness maps."""
    STEP8_TEX_DIR.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)

    albedo = np.zeros((size, size, 3), dtype=np.float32)
    albedo[:, :] = np.array(grout_rgb, dtype=np.float32)
    bump = np.full((size, size), 72.0, dtype=np.float32)    # recessed grout joint
    rough = np.full((size, size), 232.0, dtype=np.float32)  # matte grout

    cw = size / float(cols)
    ch = size / float(rows)
    joint = max(6, int(round(size * 0.0042)))  # ~8-9 px crisp joint on 2048 -> ~6 mm real grout line!
    bev = max(4, joint // 2 + 2)

    mottle = _soft_watercolor_noise(size, size, seed + 17, scale=48)
    fine_grain = _soft_watercolor_noise(size, size, seed + 31, scale=12)

    for r in range(rows):
        y0 = int(round(r * ch))
        y1 = int(round((r + 1) * ch))
        x_shift = (0.5 * cw) if (running_bond and (r % 2 == 1)) else 0.0
        for c in range(-1, cols + 1):
            x0 = int(round(c * cw + x_shift))
            x1 = int(round((c + 1) * cw + x_shift))
            if x1 <= 0 or x0 >= size:
                continue
            # Deterministic tile identity wrapping horizontally for seamless tiling!
            tile_c = c % cols
            trng = random.Random(seed * 1009 + r * 97 + tile_c * 31)
            # Clean anime per-slab brightness & subtle warm/cool shift (±4~6%)
            dv = trng.uniform(-11.0, 11.0)
            dw = trng.uniform(-4.5, 4.5)
            slab_col = np.array(
                [
                    np.clip(base_rgb[0] + dv + dw, 140, 245),
                    np.clip(base_rgb[1] + dv + dw * 0.3, 140, 245),
                    np.clip(base_rgb[2] + dv - dw * 0.7, 140, 245),
                ],
                dtype=np.float32,
            )
            slab_r = trng.uniform(184.0, 212.0)

            ix0 = max(0, x0 + joint // 2)
            ix1 = min(size, x1 - joint // 2)
            iy0 = max(0, y0 + joint // 2)
            iy1 = min(size, y1 - joint // 2)
            if ix1 <= ix0 or iy1 <= iy0:
                continue

            # Beveled outer lip (subtle lighter chamfer catches sunlight cleanly!)
            albedo[iy0:iy1, ix0:ix1] = np.clip(slab_col + 5.0, 0, 255)
            bump[iy0:iy1, ix0:ix1] = 185.0
            rough[iy0:iy1, ix0:ix1] = slab_r

            bx0, bx1 = min(ix1, ix0 + bev), max(ix0, ix1 - bev)
            by0, by1 = min(iy1, iy0 + bev), max(iy0, iy1 - bev)
            if bx1 > bx0 and by1 > by0:
                albedo[by0:by1, bx0:bx1] = slab_col
                bump[by0:by1, bx0:bx1] = 228.0

    # Add gentle anime gouache brushstroke mottling & subtle mineral grain
    for ch_i in range(3):
        albedo[:, :, ch_i] = np.clip(albedo[:, :, ch_i] + mottle * 6.0 + fine_grain * 2.8, 0, 255)
    bump = np.clip(bump + fine_grain * 10.0, 0, 255)
    rough = np.clip(rough + mottle * 12.0, 150, 248)

    # Slight gaussian soften on bump edges for smooth Cycles bevel shading
    bump_img = Image.fromarray(bump.astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(radius=1.2))
    alb_path = STEP8_TEX_DIR / f"{prefix}_albedo.png"
    bmp_path = STEP8_TEX_DIR / f"{prefix}_bump.png"
    rgh_path = STEP8_TEX_DIR / f"{prefix}_rough.png"
    Image.fromarray(albedo.astype(np.uint8), mode="RGB").save(alb_path)
    bump_img.save(bmp_path)
    Image.fromarray(rough.astype(np.uint8), mode="L").save(rgh_path)
    print(f"Generated 2K paver PBR set: {prefix} ({cols}x{rows}, bond={running_bond})")
    return {"albedo": str(alb_path), "bump": str(bmp_path), "rough": str(rgh_path)}


def generate_vending_graphics() -> str:
    """Generate clean anime Japanese drink vending machine header & glowing wave graphic (ZERO crude system text!)."""
    STEP8_TEX_DIR.mkdir(parents=True, exist_ok=True)
    out_path = STEP8_TEX_DIR / "vending_header_anime_v42.png"
    W, H = 1024, 320
    im = Image.new("RGB", (W, H), (242, 248, 254))
    d = ImageDraw.Draw(im)

    # Refreshing sky-blue to aqua anime diagonal wave header (like classic Japanese beverage vending machines!)
    for y in range(H):
        t = y / float(H)
        r = int(42 + 68 * t)
        g = int(146 + 78 * t)
        b = int(218 + 30 * t)
        d.line((0, y, W, y), fill=(r, g, b))

    # Crisp stylized sweeping white & pale-cyan wave ribbons + sparkling fizz bubbles
    pts_w1 = [(0, 210), (220, 145), (520, 225), (820, 130), (W, 175), (W, H), (0, H)]
    d.polygon(pts_w1, fill=(238, 248, 254))
    pts_w2 = [(0, 250), (280, 195), (620, 265), (900, 185), (W, 220), (W, H), (0, H)]
    d.polygon(pts_w2, fill=(172, 224, 246))
    # Subtle red-coral horizontal accent stripe near bottom
    d.rectangle((0, H - 22, W, H), fill=(224, 78, 72))

    # Crisp anime sparkling bubbles
    bubbles = [
        (140, 88, 36), (195, 62, 18), (245, 110, 24), (410, 74, 28), (470, 115, 14),
        (680, 70, 40), (745, 108, 20), (880, 68, 26), (930, 112, 16),
    ]
    for bx, by, br in bubbles:
        d.ellipse((bx - br, by - br, bx + br, by + br), outline=(245, 252, 255), width=5)
        d.ellipse((bx - br // 2, by - br // 2, bx - br // 6, by - br // 6), fill=(255, 255, 255))

    im.save(out_path)
    print(f"Generated vending anime header: {out_path}")
    return str(out_path)


if __name__ == "__main__":
    # North sidewalk: 00018.jpg large square light warm-grey stone slabs (8x8 slabs per 3.4m tile -> 0.425m slabs!)
    generate_stone_paver_set(
        "sidewalk_north_pavers",
        cols=8, rows=8, running_bond=False,
        base_rgb=(210, 208, 204), grout_rgb=(156, 156, 158),
        seed=28381, size=2048,
    )
    # West alley: 00018.jpg crisp cool-grey running-bond stone pavers (6x8 slabs per 3.2m tile!)
    generate_stone_paver_set(
        "alley_west_pavers",
        cols=6, rows=8, running_bond=True,
        base_rgb=(202, 206, 212), grout_rgb=(146, 152, 160),
        seed=28382, size=2048,
    )
    generate_vending_graphics()

    # Clean up temporary probe crop
    tmp_p = STEP8_TEX_DIR / "_00018_bottom_ref.png"
    if tmp_p.exists():
        tmp_p.unlink()
