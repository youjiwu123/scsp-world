"""Generate Step 9.2 Authentic Retail & Weathered Textures:
  1. T_PetRack_Packaging_v2.png   (Muted realistic Japanese pet retail packaging - 3 distinct Tier 3 bags,
                                   slender Tier 4 bottles/sachets, navy-white Tier 2 boxes, grey-white Tier 1 packs!)
  2. T_CatIgloo_Plum.png & T_CatIgloo_Mint.png (Soft quilted plush fabric with delicate dark lace/motif trim!)
  3. T_Glass_Grime_Rough_v2.png & T_Glass_Grime_Mask_v2.png (Visibly realistic dust/streak/bottom-haze storefront glass!)
"""

from __future__ import annotations

import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

TEX_OUT = Path(r"D:\283_World\blender\textures\ext_283\step9_2_polish")


def _fbm(h: int, w: int, seed: int, octaves: list[tuple[int, float]]) -> np.ndarray:
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), dtype=np.float32)
    ws = 0.0
    for grid, weight in octaves:
        gh = max(2, grid)
        gw = max(2, int(round(grid * (w / float(h)))))
        base = rng.random((gh, gw), dtype=np.float32)
        im = Image.fromarray((base * 255.0).astype(np.uint8), mode="L").resize((w, h), Image.Resampling.BICUBIC)
        acc += (np.asarray(im, dtype=np.float32) / 255.0) * weight
        ws += weight
    return np.clip(acc / max(ws, 1e-6), 0.0, 1.0)


def generate_realistic_dirty_glass_maps() -> tuple[Path, Path]:
    """Visibly realistic lived-in Tokyo storefront glass micro-dust, rain runoff streaks & bottom grime haze."""
    sz = 1024
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32) / float(sz)

    # Multi-scale dust/air-pollution film
    dust = _fbm(sz, sz, 29201, [(5, 0.40), (14, 0.30), (36, 0.18), (96, 0.12)])
    # Distinct vertical rain-runoff water streaks
    rng = np.random.default_rng(29202)
    st_raw = rng.random((22, 260), dtype=np.float32)
    st_im = Image.fromarray((st_raw * 255.0).astype(np.uint8), mode="L").resize((sz, sz), Image.Resampling.BICUBIC)
    streaks = np.clip((np.asarray(st_im, dtype=np.float32) / 255.0 - 0.50) * 2.8, 0.0, 1.0)

    # Water-spot speckles
    spots = _fbm(sz, sz, 29203, [(64, 0.55), (140, 0.45)])
    spots = np.clip((spots - 0.58) * 3.2, 0.0, 1.0)

    # Edge & bottom splash/humidity grime (noticeable in lower 35% and along mullions!)
    edge_d = np.minimum(np.minimum(xx, 1.0 - xx), np.minimum(yy, 1.0 - yy))
    edge_grime = np.clip((0.14 - edge_d) / 0.14, 0.0, 1.0) ** 1.5
    bot_grime = np.clip((0.36 - (1.0 - yy)) / 0.36, 0.0, 1.0) ** 1.5

    rough = 0.025 + 0.14 * (dust ** 1.2) + 0.11 * streaks + 0.08 * spots + 0.12 * edge_grime + 0.10 * bot_grime
    rough = np.clip(rough, 0.02, 0.42)
    rp = TEX_OUT / "T_Glass_Grime_Rough_v2.png"
    Image.fromarray((rough * 255.0).astype(np.uint8), mode="L").save(rp)

    # Grime visibility mask (drives subtle dusty surface tint on glass so it NEVER looks like sterile plastic!)
    gmask = np.clip(0.18 * dust + 0.32 * streaks + 0.22 * spots + 0.35 * edge_grime + 0.30 * bot_grime, 0.0, 1.0)
    mp = TEX_OUT / "T_Glass_Grime_Mask_v2.png"
    Image.fromarray((gmask * 255.0).astype(np.uint8), mode="L").save(mp)
    return rp, mp


def generate_cat_igloo_fabric_textures() -> tuple[Path, Path]:
    """Soft muted plush cat-bed fabrics with delicate dark decorative motif trim (matching 00018.jpg!)."""
    out_paths = []
    for fname, base_c, dark_c, lace_c in [
        ("T_CatIgloo_Plum.png", (148, 102, 128), (114, 72, 98), (74, 48, 66)),
        ("T_CatIgloo_Mint.png", (128, 168, 152), (96, 134, 120), (62, 86, 78)),
    ]:
        sz = 512
        noise = _fbm(sz, sz, 29210 if "Plum" in fname else 29211, [(12, 0.45), (48, 0.35), (128, 0.20)])
        arr = np.zeros((sz, sz, 3), dtype=np.float32)
        for c in range(3):
            arr[..., c] = dark_c[c] + (base_c[c] - dark_c[c]) * (0.35 + 0.65 * noise)
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")
        d = ImageDraw.Draw(im)
        # Subtle quilted vertical stitching + delicate dark lace/paw-scroll band around mid-belly
        for x in range(0, sz, 42):
            d.line((x, 0, x, sz), fill=dark_c, width=2)
        for x in range(16, sz, 48):
            y_band = 240
            d.ellipse((x - 10, y_band - 8, x + 10, y_band + 8), outline=lace_c, width=3)
            d.ellipse((x - 3, y_band - 22, x + 3, y_band - 14), fill=lace_c)
            d.ellipse((x - 12, y_band - 18, x - 6, y_band - 11), fill=lace_c)
            d.ellipse((x + 6, y_band - 18, x + 12, y_band - 11), fill=lace_c)
        im = im.filter(ImageFilter.GaussianBlur(radius=0.8))
        p = TEX_OUT / fname
        im.save(p)
        out_paths.append(p)
    return out_paths[0], out_paths[1]


def generate_authentic_pet_rack_atlas() -> Path:
    """Muted, realistic Japanese pet-shop retail packaging atlas (3x2 grid = 6 distinct authentic products!).
    Layout (1536 x 1024 -> 3 cols x 2 rows of 512x512 tiles):
      Row 0 (top, v=[0.5..1.0]):
        Col 0 (u[0.00..0.33]): Tier 3 Bag A (muted deep plum-indigo dog food pouch)
        Col 1 (u[0.33..0.67]): Tier 3 Bag B (dusty slate-lavender cat food pouch)
        Col 2 (u[0.67..1.00]): Tier 3 Bag C (warm muted oatmeal-cream treat pouch)
      Row 1 (bot, v=[0.0..0.5]):
        Col 0 (u[0.00..0.33]): Tier 4 Slender white/pastel hanging pet-care bottle/sachet
        Col 1 (u[0.33..0.67]): Tier 2 Muted Japanese navy-cobalt pet box (fine white graphic lines, NO loud red/yellow!)
        Col 2 (u[0.67..1.00]): Tier 1 Muted pale grey-white & slate-navy stacked bulk pad/litter bag!
    """
    w, h = 1536, 1024
    im = Image.new("RGB", (w, h), (222, 220, 214))
    d = ImageDraw.Draw(im)

    # Helper for soft realistic fabric/paper shading on a 512x512 tile
    def _draw_pouch(ox: int, oy: int, bg: tuple[int, int, int], header: tuple[int, int, int], accent: tuple[int, int, int], card: tuple[int, int, int]):
        d.rectangle((ox, oy, ox + 512, oy + 512), fill=bg)
        d.rectangle((ox, oy, ox + 512, oy + 82), fill=header)
        d.rectangle((ox, oy + 82, ox + 512, oy + 96), fill=accent)
        d.rounded_rectangle((ox + 44, oy + 124, ox + 468, oy + 382), radius=24, fill=card)
        d.rectangle((ox + 72, oy + 150, ox + 440, oy + 206), fill=accent)
        d.ellipse((ox + 178, oy + 224, ox + 334, oy + 356), fill=bg)
        d.rectangle((ox + 84, oy + 412, ox + 428, oy + 436), fill=card)
        d.rectangle((ox + 132, oy + 452, ox + 380, oy + 470), fill=header)

    # Row 0 (PIL y=0..512 -> Blender UV v=0.5..1.0): 3 DIFFERENT Tier 3 bags!
    _draw_pouch(0,    0, (82, 74, 122),  (118, 104, 148), (192, 168, 134), (228, 224, 218))  # Deep muted plum-indigo
    _draw_pouch(512,  0, (92, 106, 146), (126, 142, 178), (186, 176, 148), (232, 230, 224))  # Dusty slate-lavender
    _draw_pouch(1024, 0, (198, 176, 136),(164, 138, 102), (118, 104, 86),  (238, 234, 222))  # Warm oatmeal-tan

    # Row 1 (PIL y=512..1024 -> Blender UV v=0.0..0.5):
    # Col 0: Tier 4 slender white/cream pet-care sachet/bottle (clean muted look)
    ox, oy = 0, 512
    d.rectangle((ox, oy, ox + 512, oy + 512), fill=(234, 232, 226))
    d.rectangle((ox, oy, ox + 512, oy + 96), fill=(198, 152, 158))
    d.rounded_rectangle((ox + 74, oy + 136, ox + 438, oy + 372), radius=20, fill=(246, 245, 240), outline=(188, 184, 176), width=5)
    d.rectangle((ox + 112, oy + 178, ox + 400, oy + 220), fill=(134, 168, 184))
    d.rectangle((ox + 128, oy + 246, ox + 384, oy + 272), fill=(176, 182, 188))
    d.rectangle((ox + 148, oy + 292, ox + 364, oy + 314), fill=(196, 198, 202))
    d.rectangle((ox + 110, oy + 412, ox + 402, oy + 444), fill=(142, 154, 168))

    # Col 1: Tier 2 muted Japanese navy-cobalt box (fine white graphic lines - NO cartoon red/yellow!)
    ox, oy = 512, 512
    d.rectangle((ox, oy, ox + 512, oy + 512), fill=(62, 88, 148))
    d.rectangle((ox, oy, ox + 512, oy + 76), fill=(46, 68, 118))
    d.rounded_rectangle((ox + 52, oy + 112, ox + 460, oy + 332), radius=18, fill=(224, 230, 238))
    d.rectangle((ox + 82, oy + 142, ox + 430, oy + 188), fill=(76, 108, 168))
    d.rectangle((ox + 82, oy + 214, ox + 356, oy + 240), fill=(122, 142, 178))
    d.rectangle((ox + 82, oy + 260, ox + 392, oy + 284), fill=(156, 168, 190))
    d.rectangle((ox + 68, oy + 376, ox + 444, oy + 412), fill=(182, 196, 218))
    d.rectangle((ox + 104, oy + 432, ox + 408, oy + 458), fill=(96, 122, 176))

    # Col 2: Tier 1 muted grey-white / slate-navy / pale-cream bulk pet-pad bag (authentic 00018.jpg bottom shelf!)
    ox, oy = 1024, 512
    d.rectangle((ox, oy, ox + 512, oy + 512), fill=(214, 216, 218))
    d.rectangle((ox, oy, ox + 512, oy + 118), fill=(196, 186, 146))   # muted pale straw-tan top band
    d.rectangle((ox, oy + 118, ox + 512, oy + 172), fill=(68, 82, 112))  # muted slate-navy stripe
    d.rounded_rectangle((ox + 48, oy + 204, ox + 464, oy + 448), radius=18, fill=(228, 230, 232), outline=(112, 124, 144), width=5)
    d.rectangle((ox + 84, oy + 244, ox + 428, oy + 292), fill=(84, 102, 134))
    d.rectangle((ox + 108, oy + 318, ox + 404, oy + 352), fill=(144, 156, 174))
    d.rectangle((ox + 132, oy + 378, ox + 380, oy + 404), fill=(176, 182, 192))

    # Soft subtle paper grain across entire atlas so it never looks like flat vector CG
    grain = _fbm(h, w, 29220, [(32, 0.5), (128, 0.5)])
    arr = np.asarray(im, dtype=np.float32) * (0.93 + 0.11 * grain[..., None])
    out_im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").filter(ImageFilter.SMOOTH)
    p = TEX_OUT / "T_PetRack_Packaging_v2.png"
    out_im.save(p)
    return p


def main() -> None:
    TEX_OUT.mkdir(parents=True, exist_ok=True)
    r, m = generate_realistic_dirty_glass_maps()
    p1, p2 = generate_cat_igloo_fabric_textures()
    a = generate_authentic_pet_rack_atlas()
    print("Generated Step 9.2 realistic textures:")
    for x in (r, m, p1, p2, a):
        print(" ", x)


if __name__ == "__main__":
    main()
