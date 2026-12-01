"""Process, archive, alpha-cut, slice, and zero-stretch pad the 5 AI Studio textures for v42 Step 9.4 (`ext_283`)."""

from __future__ import annotations

from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

UP_DIR = Path(r"<USER_HOME>\.gemini\antigravity\brain\bd90ade4-975b-4787-a04e-cb5407085908\.user_uploaded")
OUT_DIR = Path(r"D:\283_World\blender\textures\ext_283\step9_4_aistudio")

SRC_S05B = UP_DIR / "media_1795943521835_4fc50b90.jpg"
SRC_RACK = UP_DIR / "media_1795944072753_56ce6729.jpg"
SRC_CATS = UP_DIR / "media_1795944127308_e8a81437.jpg"
SRC_GLASS = UP_DIR / "media_1795944226989_b52a455e.jpg"
SRC_S03 = UP_DIR / "media_1795944963203_8ee5d024.jpg"


def process_s05b_rgba() -> None:
    """Alpha-cut flat #1A1D22 charcoal background from AI Studio S05b while preserving olive-brown kanji & dark outline."""
    im = Image.open(SRC_S05B).convert("RGB")
    arr = np.asarray(im, dtype=np.float32)
    # Sample exact background color from 4 corners
    bg = np.median(np.concatenate([
        arr[:24, :24].reshape(-1, 3),
        arr[:24, -24:].reshape(-1, 3),
        arr[-24:, :24].reshape(-1, 3),
        arr[-24:, -24:].reshape(-1, 3),
    ], axis=0), axis=0)
    dist = np.linalg.norm(arr - bg[None, None, :], axis=-1)
    # Smooth feathered alpha: dist <= 16 -> 0 (bg), dist >= 34 -> 255 (fg)
    # Note: dark olive-brown kanji inside ribbon has R~65,G~58,B~22 (dist > 48) -> 100% preserved!
    alpha = np.clip((dist - 16.0) / 18.0, 0.0, 1.0)
    # Clean stray 1px JPEG compression dust in pure background
    alpha_im = Image.fromarray((alpha * 255.0).astype(np.uint8), mode="L")
    alpha_im = alpha_im.filter(ImageFilter.MedianFilter(size=3))
    a_np = np.asarray(alpha_im, dtype=np.float32) / 255.0

    # Trim transparent margins with neat 4% padding
    ys, xs = np.where(a_np > 0.15)
    x0, x1 = max(0, int(xs.min()) - 24), min(im.width, int(xs.max()) + 24)
    y0, y1 = max(0, int(ys.min()) - 24), min(im.height, int(ys.max()) + 24)

    rgba = np.dstack([arr.astype(np.uint8), (a_np * 255.0).astype(np.uint8)])
    out = Image.fromarray(rgba[y0:y1, x0:x1], mode="RGBA")
    out.save(OUT_DIR / "S05b_aistudio_20off_rgba.png")
    print("Saved S05b RGBA:", out.size, "bg_sampled:", np.round(bg, 1))


def process_pet_rack_2x2() -> None:
    im = Image.open(SRC_RACK).convert("RGB")
    im.save(OUT_DIR / "T_PetRack_AIStudio_2x2.png")
    print("Saved Pet Rack 2x2:", im.size)


def process_cat_beds_split() -> None:
    im = Image.open(SRC_CATS).convert("RGB")
    w, h = im.size
    mid = w // 2
    plum = im.crop((0, 0, mid - 4, h))
    mint = im.crop((mid + 4, 0, w, h))
    plum.save(OUT_DIR / "T_CatIgloo_Plum_AI.png")
    mint.save(OUT_DIR / "T_CatIgloo_Mint_AI.png")
    print("Saved Cat Beds Plum & Mint:", plum.size, mint.size)


def process_glass_grime_and_roughness() -> None:
    im = Image.open(SRC_GLASS).convert("L")
    arr = np.asarray(im, dtype=np.float32) / 255.0
    # 1. Clean grime mask (subtle gentle curve so rainwater drips & dust read naturally without looking abandoned)
    grime = np.clip(np.power(arr, 1.15), 0.0, 1.0)
    Image.fromarray((grime * 255.0).astype(np.uint8), mode="L").save(OUT_DIR / "T_Glass_Grime_AI.png")
    # 2. PBR Roughness map: clean glass = 0.035 (razor sharp reflections!), grime/rain/dust = up to 0.44
    rough = np.clip(0.035 + 0.405 * grime, 0.03, 0.55)
    Image.fromarray((rough * 255.0).astype(np.uint8), mode="L").save(OUT_DIR / "T_Glass_Rough_AI.png")
    print("Saved Glass Grime & Roughness AI:", im.size)


def process_s03_zero_stretch_banner() -> None:
    """Extract the exact inner ~8:1 S03 banner from the dark 21:9 canvas and zero-stretch pad left off-screen
    side to match the exact 14.41:1 3D transom (6.572m x 0.456m) so 00018.jpg shows ZERO stretching!
    """
    im = Image.open(SRC_S03).convert("RGB")
    arr = np.asarray(im, dtype=np.float32)
    bg = np.median(arr[:24, :24].reshape(-1, 3), axis=0)
    dist = np.linalg.norm(arr - bg[None, None, :], axis=-1)
    mask = dist > 28.0
    ys, xs = np.where(mask)
    # Trim 14px off the left worn edge so the seamless butter-yellow left extension has ZERO visible join line!
    x0, x1 = int(xs.min()) + 14, int(xs.max()) - 3
    y0, y1 = int(ys.min()) + 3, int(ys.max()) - 3
    crop = im.crop((x0, y0, x1, y1))
    cw, ch = crop.size
    print(f"Extracted raw S03 banner: {cw}x{ch} (AR={cw/ch:.2f}:1)")
    crop.save(OUT_DIR / "S03_aistudio_extracted_raw.png")

    # Target exact 3D transom aspect ratio: 6.572m / 0.456m = 14.412:1!
    # In 00018.jpg, the visible right portion of the transom is ~3.65m / 0.456m = 8.0:1 -> matches our extracted banner ~7.5..8.0:1!
    # So we keep the extracted banner at 100% NATIVE UNSTRETCHED pixels on the RIGHT (u -> 1.0, i.e. -X near corridor),
    # and seamlessly pad the LEFT off-screen portion (u -> 0.0, i.e. +X far left) with matching butter-yellow!
    target_w = int(round(ch * (6.572 / 0.456)))
    if target_w < cw:
        target_w = cw
    pad_left = target_w - cw

    # Sample clean butter-yellow column from the left margin of the extracted banner (between 120円 and セーター!)
    crop_np = np.asarray(crop, dtype=np.uint8)
    # Pick a clean vertical slice around x = int(cw * 0.19) (clean butter-yellow gap between 120円 and セーター!)
    gx = int(cw * 0.19)
    yel_col = np.median(crop_np[:, gx - 6 : gx + 6, :], axis=1, keepdims=True).astype(np.uint8)
    pad_strip = np.repeat(yel_col, pad_left, axis=1)

    full_np = np.concatenate([pad_strip, crop_np], axis=1)
    full_im = Image.fromarray(full_np, mode="RGB")
    full_im.save(OUT_DIR / "S03_aistudio_padded_14to1.png")
    print(f"Saved zero-stretch S03 14.41:1 banner: {full_im.size} (pad_left={pad_left}px, native_right={cw}px)")


def make_qc_preview() -> None:
    """Create a single quick QC contact sheet of all 5 processed textures so we inspect them before Blender!"""
    s5 = Image.open(OUT_DIR / "S05b_aistudio_20off_rgba.png")
    # Composite S05b onto a bright mid-blue-grey checkerboard to expose any leftover dark halo!
    chk = Image.new("RGB", s5.size, (120, 140, 165))
    dr = ImageDraw.Draw(chk)
    step = 32
    for y in range(0, s5.height, step):
        for x in range(0, s5.width, step):
            if ((x // step) + (y // step)) % 2 == 0:
                dr.rectangle((x, y, x + step, y + step), fill=(150, 170, 195))
    chk.paste(s5, (0, 0), s5)

    rk = Image.open(OUT_DIR / "T_PetRack_AIStudio_2x2.png").convert("RGB")
    cp = Image.open(OUT_DIR / "T_CatIgloo_Plum_AI.png").convert("RGB")
    cm = Image.open(OUT_DIR / "T_CatIgloo_Mint_AI.png").convert("RGB")
    gl = Image.open(OUT_DIR / "T_Glass_Grime_AI.png").convert("RGB")
    s3 = Image.open(OUT_DIR / "S03_aistudio_padded_14to1.png").convert("RGB")

    cv = Image.new("RGB", (1800, 1080), (20, 24, 32))
    cv.paste(chk.resize((420, 420), Image.Resampling.LANCZOS), (20, 20))
    cv.paste(rk.resize((420, 420), Image.Resampling.LANCZOS), (460, 20))
    cv.paste(cp.resize((205, 420), Image.Resampling.LANCZOS), (900, 20))
    cv.paste(cm.resize((205, 420), Image.Resampling.LANCZOS), (1115, 20))
    cv.paste(gl.resize((420, 420), Image.Resampling.LANCZOS), (1350, 20))
    # Full 14.4:1 S03 across bottom
    s3_h = int(1760 * s3.height / s3.width)
    cv.paste(s3.resize((1760, s3_h), Image.Resampling.LANCZOS), (20, 480))
    # Raw extracted S03 below it for close check
    s3r = Image.open(OUT_DIR / "S03_aistudio_extracted_raw.png").convert("RGB")
    s3r_h = int(1760 * s3r.height / s3r.width)
    cv.paste(s3r.resize((1760, s3r_h), Image.Resampling.LANCZOS), (20, 480 + s3_h + 30))
    cv.save(OUT_DIR / "step9_4_textures_qc.png")
    print("Saved QC sheet:", OUT_DIR / "step9_4_textures_qc.png")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    process_s05b_rgba()
    process_pet_rack_2x2()
    process_cat_beds_split()
    process_glass_grime_and_roughness()
    process_s03_zero_stretch_banner()
    make_qc_preview()


if __name__ == "__main__":
    main()
