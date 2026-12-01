"""Generate Step 9.1 Hero Front Textures:
  1. T_Glass_Realism_Rough_2K.png  (2K realistic architectural glass micro-dust, rain streaks, & edge grime roughness)
  2. T_Glass_Realism_Bump_2K.png   (Subtle architectural pane waviness + micro-grime bump)
  3. T_PetRack_Packaging_Atlas.png (Crisp Japanese pet shop product packaging graphics for the 5-tier outdoor rack)
  4. S08_v42_low_padded.png        (Zero-stretch 1.80:1 padded texture for Option-2 lowered Kutsuya signboard Z[2.52, 4.18])
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

TEX_OUT = Path(r"D:\283_World\blender\textures\ext_283\step9_1_hero")
S08_SRC = Path(r"D:\283_World\blender\textures\ext_283\step6_招牌\02_直接能用\S08_靴屋_成品_1B板面适配.png")


def _fbm_2d(h: int, w: int, seed: int, octaves: list[tuple[int, float]]) -> np.ndarray:
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), dtype=np.float32)
    wsum = 0.0
    for grid, weight in octaves:
        gh = max(2, grid)
        gw = max(2, int(round(grid * (w / float(h)))))
        base = rng.random((gh, gw), dtype=np.float32)
        im = Image.fromarray((base * 255.0).astype(np.uint8), mode="L").resize((w, h), Image.Resampling.BICUBIC)
        acc += (np.asarray(im, dtype=np.float32) / 255.0) * weight
        wsum += weight
    return np.clip(acc / max(wsum, 1e-6), 0.0, 1.0)


def generate_glass_realism_maps() -> tuple[Path, Path]:
    """Build 2K realistic window-glass micro-dust, subtle rain streaks, & edge grime roughness/bump maps."""
    sz = 1024  # crisp 1K tileable across panes (fast load, sharp streaks!)
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32) / float(sz)

    # 1. Soft multi-scale dust & air-film mottling
    dust = _fbm_2d(sz, sz, 28310, [(6, 0.45), (18, 0.30), (48, 0.16), (128, 0.09)])

    # 2. Subtle vertical rain-runoff streaks (anisotropic vertical noise)
    rng = np.random.default_rng(28311)
    streak_base = rng.random((28, 220), dtype=np.float32)
    streak_im = Image.fromarray((streak_base * 255.0).astype(np.uint8), mode="L").resize((sz, sz), Image.Resampling.BICUBIC)
    streaks = np.asarray(streak_im, dtype=np.float32) / 255.0
    streaks = np.clip((streaks - 0.56) * 2.4, 0.0, 1.0)

    # 3. Subtle pane-edge dust accumulation (dirt hugs frame edges & bottom sill slightly more!)
    edge_x = np.minimum(xx, 1.0 - xx)
    edge_y = np.minimum(yy, 1.0 - yy)
    edge_dist = np.minimum(edge_x, edge_y)
    edge_grime = np.clip((0.12 - edge_dist) / 0.12, 0.0, 1.0) ** 1.6
    bottom_grime = np.clip((0.28 - (1.0 - yy)) / 0.28, 0.0, 1.0) ** 1.8

    # Combine into clean roughness [0.015 .. 0.24] -> mostly clear with authentic dusty/streaky catchlights!
    rough = 0.018 + 0.075 * (dust ** 1.4) + 0.065 * streaks * (0.4 + 0.6 * dust) + 0.085 * edge_grime + 0.055 * bottom_grime
    rough = np.clip(rough, 0.015, 0.28)
    rough_path = TEX_OUT / "T_Glass_Realism_Rough.png"
    Image.fromarray((rough * 255.0).astype(np.uint8), mode="L").save(rough_path)

    # Subtle architectural float-glass waviness + micro-grime bump
    wave = _fbm_2d(sz, sz, 28312, [(4, 0.65), (10, 0.25), (32, 0.10)])
    bump = np.clip(0.5 + (wave - 0.5) * 0.45 + (streaks - 0.15) * 0.12, 0.0, 1.0)
    bump_path = TEX_OUT / "T_Glass_Realism_Bump.png"
    Image.fromarray((bump * 255.0).astype(np.uint8), mode="L").save(bump_path)
    return rough_path, bump_path


def generate_pet_rack_packaging_atlas() -> Path:
    """Create crisp Japanese pet-shop product packaging graphics (NO text fonts - clean graphic stripes, badges, silhouettes!)."""
    w, h = 1024, 1024
    im = Image.new("RGB", (w, h), (238, 234, 224))
    d = ImageDraw.Draw(im)

    # Quadrant TL (0..512, 0..512): Tier 4 Hanging Pet-Care Blister Pouches (7 colorful clean strips)
    # Drawn as a repeatable tileable pouch graphic
    d.rectangle((0, 0, 512, 512), fill=(244, 240, 232))
    d.rectangle((0, 0, 512, 118), fill=(232, 134, 154))       # pastel rose-coral header band
    d.rectangle((0, 118, 512, 146), fill=(250, 212, 116))     # warm yellow accent stripe
    d.rounded_rectangle((56, 178, 456, 378), radius=28, fill=(252, 250, 246), outline=(186, 178, 168), width=6)
    # Minimal cute paw/bottle emblem inside pouch label
    d.ellipse((196, 238, 316, 340), fill=(122, 178, 206))
    for px, py in [(178, 210), (228, 192), (284, 192), (334, 210)]:
        d.ellipse((px - 18, py - 20, px + 18, py + 20), fill=(122, 178, 206))
    d.rectangle((86, 408, 426, 434), fill=(96, 112, 136))
    d.rectangle((124, 452, 388, 474), fill=(168, 176, 186))

    # Quadrant TR (512..1024, 0..512): Tier 3 Lavender/Indigo Pet Food Bags
    d.rectangle((512, 0, 1024, 512), fill=(86, 94, 152))
    d.rectangle((512, 0, 1024, 96), fill=(238, 214, 138))     # warm gold top seal
    d.rounded_rectangle((556, 126, 980, 412), radius=34, fill=(246, 242, 232))
    d.rectangle((584, 156, 952, 224), fill=(116, 126, 188))
    d.ellipse((680, 244, 856, 386), fill=(214, 162, 114))     # warm pet biscuit emblem
    d.rectangle((588, 438, 948, 468), fill=(236, 232, 222))

    # Quadrant BL (0..512, 512..1024): Tier 2 Cobalt Royal-Blue Pet Food Boxes
    d.rectangle((0, 512, 512, 1024), fill=(52, 96, 174))
    d.rectangle((0, 512, 512, 594), fill=(36, 68, 134))
    d.rounded_rectangle((46, 620, 466, 868), radius=24, fill=(244, 246, 250))
    d.rectangle((72, 646, 440, 710), fill=(234, 108, 92))     # crisp coral red banner
    d.rectangle((72, 736, 326, 774), fill=(68, 116, 194))
    d.rectangle((72, 792, 412, 824), fill=(154, 168, 192))
    d.rectangle((52, 904, 460, 968), fill=(246, 212, 84))     # bright yellow bottom stripe

    # Quadrant BR (512..1024, 512..1024): Tier 1 Bulk Pet Pad / Litter Bags (Yellow + White + Navy)
    d.rectangle((512, 512, 1024, 1024), fill=(244, 244, 240))
    d.rectangle((512, 512, 1024, 650), fill=(240, 206, 82))   # bright yellow upper band
    d.rectangle((512, 650, 1024, 718), fill=(54, 82, 132))    # deep navy divider bar
    d.rounded_rectangle((566, 746, 970, 964), radius=22, fill=(230, 238, 246), outline=(72, 104, 152), width=6)
    d.rectangle((606, 782, 930, 834), fill=(64, 98, 148))
    d.rectangle((636, 858, 900, 896), fill=(138, 164, 196))
    d.rectangle((666, 916, 870, 940), fill=(182, 194, 210))

    im = im.filter(ImageFilter.SMOOTH)
    atlas_path = TEX_OUT / "T_PetRack_Packaging_Atlas.png"
    im.save(atlas_path)
    return atlas_path


def generate_s08_lowered_texture() -> Path:
    """Zero-stretch 1.80:1 padded texture for Option-2 lowered Kutsuya signboard (3.00 x 1.66 m -> Z[2.52, 4.18])."""
    src = Image.open(S08_SRC).convert("RGB")
    w, h = src.size  # 3015 x 1696 (~1.778:1)
    # Target ratio 3.00 / 1.66 = 1.8072 -> add tiny 1.6% solid-color edge padding left/right (0% glyph stretch!)
    target_w = int(round(h * (3.00 / 1.66)))
    if target_w <= w:
        dst = TEX_OUT / "S08_v42_low_padded.png"
        src.save(dst)
        return dst
    pad_total = target_w - w
    pad_l = pad_total // 2
    pad_r = pad_total - pad_l
    arr = np.asarray(src)
    col_l = tuple(int(v) for v in np.median(arr[:, :6, :].reshape(-1, 3), axis=0))
    col_r = tuple(int(v) for v in np.median(arr[:, -6:, :].reshape(-1, 3), axis=0))
    out = Image.new("RGB", (target_w, h), col_l)
    if pad_r > 0:
        d = ImageDraw.Draw(out)
        d.rectangle((w + pad_l, 0, target_w, h), fill=col_r)
    out.paste(src, (pad_l, 0))
    dst = TEX_OUT / "S08_v42_low_padded.png"
    out.save(dst)
    return dst


def main() -> None:
    TEX_OUT.mkdir(parents=True, exist_ok=True)
    r_p, b_p = generate_glass_realism_maps()
    a_p = generate_pet_rack_packaging_atlas()
    s8_p = generate_s08_lowered_texture()
    print("Generated Step 9.1 textures:")
    print(" ", r_p)
    print(" ", b_p)
    print(" ", a_p)
    print(" ", s8_p)


if __name__ == "__main__":
    main()
