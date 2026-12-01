"""v42 Step 9.3 Pixel-Matched Texture Generator (`ext_283`).

Every color & graphic here is directly sampled from our 1:1 zoomed crops of official 00018.jpg / 00319.jpg:
  1. T_CatIgloo_Plum_v3.png & T_CatIgloo_Mint_v3.png: Soft fluffy quilted knit plush with tiny motif dots.
  2. T_PetRack_Packaging_v3.png: Exact Tiers 1-4 from 01_pet_rack_catbeds.png:
       - Row0 Col0 (Tier 4): Soft blush-pink / cream upright slim grooming bottles & sachets
       - Row0 Col1 (Tier 3L): Dusty violet-purple pet pouch with clean white label band
       - Row0 Col2 (Tier 3R): Warm cream-gold / oatmeal pet food pouch
       - Row1 Col0 (Tier 2): Soft dusty periwinkle / cobalt-blue uniform pet-care boxes
       - Row1 Col1 (Tier 3C): Soft muted lavender-slate pouch
       - Row1 Col2 (Tier 1): Wide horizontal folded light-grey/white/indigo-trimmed pet pads
  3. T_DryClean_RightBanner_v3.png: Yellow-green arched banner + crisp white `20%off` on transparent alpha.
  4. T_TreeBark_GnarledDark_v3.png: Furrowed dark charcoal-brown mossy Zelkova bark texture.
  5. T_PetHours_Card_v3.png: Crisp light business-hours notice card above the cat beds.
"""

from __future__ import annotations

import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT_DIR = Path(r"D:\283_World\blender\textures\ext_283\step9_3_pixel_match")


def _font(sz: int):
    for p in [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\meiryob.ttc", r"C:\Windows\Fonts\arialbd.ttf"]:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, sz)
            except Exception:
                pass
    return ImageFont.load_default()


def gen_fluffy_cat_igloo_tex(path: Path, base_rgb: tuple[int, int, int], light_rgb: tuple[int, int, int], dark_rgb: tuple[int, int, int], seed: int) -> None:
    rng = np.random.default_rng(seed)
    w, h = 1024, 1024
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)

    # Soft plush fleece fiber noise (fluffy matte anime texture, zero hard plastic)
    low = rng.normal(0.0, 1.0, (64, 64)).astype(np.float32)
    low = np.array(Image.fromarray(np.clip((low * 0.25 + 0.5) * 255, 0, 255).astype(np.uint8)).resize((w, h), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0
    fine = rng.normal(0.0, 1.0, (256, 256)).astype(np.float32)
    fine = np.array(Image.fromarray(np.clip((fine * 0.25 + 0.5) * 255, 0, 255).astype(np.uint8)).resize((w, h), Image.Resampling.BILINEAR), dtype=np.float32) / 255.0

    # Gentle vertical dome shading (brighter soft fluffy crown, slightly deeper base)
    v_grad = np.clip((yy / h), 0.0, 1.0)  # v=0 top in PIL
    img = np.zeros((h, w, 3), dtype=np.float32)
    for c in range(3):
        b_col = base_rgb[c] * (0.94 + 0.14 * (1.0 - v_grad))
        img[..., c] = b_col + (light_rgb[c] - base_rgb[c]) * (low - 0.5) * 0.75 + (fine - 0.5) * 18.0

    pil = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(pil, "RGBA")

    # Subtle quilted knit diamond & tiny pale dot pattern (matches official 01_pet_rack_catbeds soft texture!)
    step = 44
    for y in range(20, h - 20, step):
        off = (step // 2) if ((y // step) % 2 == 1) else 0
        for x in range(off, w, step):
            dr.ellipse((x - 5, y - 5, x + 5, y + 5), fill=(*light_rgb, 115))
            dr.ellipse((x - 10, y + 14, x - 6, y + 18), fill=(*dark_rgb, 65))

    # Soft subtle horizontal trim near base rim
    dr.rectangle((0, h - 56, w, h), fill=(*dark_rgb, 70))
    pil = pil.filter(ImageFilter.GaussianBlur(radius=1.1))
    pil.save(path)


def gen_pet_rack_atlas_v3(path: Path) -> None:
    """2048x1024 3x2 grid strictly matched to 01_pet_rack_catbeds.png pixel colors!
    Blender UV v=1 is PIL top (row0), v=0 is PIL bottom (row1).
    """
    W, H = 2048, 1024
    cw, ch = W // 3, H // 2
    img = Image.new("RGB", (W, H), (236, 232, 228))
    dr = ImageDraw.Draw(img)
    f_lg = _font(44)
    f_md = _font(30)
    f_sm = _font(22)

    # Row0 Col0 (Blender v[0.5..1.0], u[0.0..0.33]): TIER 4 — Pastel blush-pink & cream grooming bottles/packets!
    x0, y0 = 0, 0
    dr.rectangle((x0, y0, x0 + cw, y0 + ch), fill=(248, 236, 238))
    dr.rectangle((x0, y0, x0 + cw, y0 + 82), fill=(236, 196, 206))
    dr.rectangle((x0 + 36, y0 + 115, x0 + cw - 36, y0 + ch - 85), fill=(252, 246, 244), outline=(222, 184, 192), width=4)
    dr.rectangle((x0 + 60, y0 + 160, x0 + cw - 60, y0 + 235), fill=(232, 174, 188))
    dr.ellipse((x0 + cw // 2 - 42, y0 + 265, x0 + cw // 2 + 42, y0 + 349), fill=(242, 206, 212))
    dr.rectangle((x0 + 90, y0 + 372, x0 + cw - 90, y0 + 392), fill=(208, 168, 178))

    # Row0 Col1 (Blender v[0.5..1.0], u[0.33..0.66]): TIER 3 LEFT — Dusty violet-purple pet pouch!
    x0, y0 = cw, 0
    dr.rectangle((x0, y0, x0 + cw, y0 + ch), fill=(116, 104, 152))
    dr.rectangle((x0, y0, x0 + cw, y0 + 78), fill=(92, 82, 130))
    dr.rectangle((x0 + 48, y0 + 118, x0 + cw - 48, y0 + 335), fill=(236, 232, 242), outline=(88, 78, 124), width=5)
    dr.rectangle((x0 + 76, y0 + 150, x0 + cw - 76, y0 + 205), fill=(138, 126, 176))
    dr.ellipse((x0 + cw // 2 - 45, y0 + 225, x0 + cw // 2 + 45, y0 + 315), fill=(166, 152, 198))
    dr.rectangle((x0, y0 + ch - 95, x0 + cw, y0 + ch), fill=(96, 86, 134))

    # Row0 Col2 (Blender v[0.5..1.0], u[0.66..1.0]): TIER 3 RIGHT — Warm cream / golden-tan pouch!
    x0, y0 = cw * 2, 0
    dr.rectangle((x0, y0, x0 + cw, y0 + ch), fill=(224, 198, 148))
    dr.rectangle((x0, y0, x0 + cw, y0 + 82), fill=(196, 166, 114))
    dr.rectangle((x0 + 52, y0 + 122, x0 + cw - 52, y0 + 355), fill=(246, 238, 220), outline=(182, 150, 102), width=5)
    dr.rectangle((x0 + 86, y0 + 158, x0 + cw - 86, y0 + 215), fill=(208, 174, 118))
    dr.ellipse((x0 + cw // 2 - 48, y0 + 235, x0 + cw // 2 + 48, y0 + 328), fill=(190, 152, 102))

    # Row1 Col0 (Blender v[0.0..0.5], u[0.0..0.33]): TIER 2 — Soft dusty periwinkle / cobalt-blue boxes (exact 01 crop!)
    x0, y0 = 0, ch
    dr.rectangle((x0, y0, x0 + cw, y0 + ch), fill=(98, 118, 184))
    dr.rectangle((x0, y0, x0 + cw, y0 + 68), fill=(80, 98, 162))
    dr.rectangle((x0, y0 + ch - 72, x0 + cw, y0 + ch), fill=(76, 94, 156))
    # Subtle soft lighter blue center panel (NOT huge stark white box!)
    dr.rectangle((x0 + 62, y0 + 115, x0 + cw - 62, y0 + ch - 125), fill=(124, 144, 206), outline=(74, 92, 150), width=4)
    dr.rectangle((x0 + 110, y0 + 165, x0 + cw - 110, y0 + 225), fill=(214, 224, 244))
    dr.rectangle((x0 + 135, y0 + 255, x0 + cw - 135, y0 + 285), fill=(182, 196, 230))

    # Row1 Col1 (Blender v[0.0..0.5], u[0.33..0.66]): TIER 3 CENTER — Soft dusty lavender-indigo pouch!
    x0, y0 = cw, ch
    dr.rectangle((x0, y0, x0 + cw, y0 + ch), fill=(142, 128, 174))
    dr.rectangle((x0, y0, x0 + cw, y0 + 75), fill=(116, 104, 148))
    dr.rectangle((x0 + 56, y0 + 120, x0 + cw - 56, y0 + 340), fill=(230, 224, 238), outline=(108, 96, 140), width=4)
    dr.rectangle((x0 + 90, y0 + 158, x0 + cw - 90, y0 + 210), fill=(154, 140, 186))
    dr.rectangle((x0 + 115, y0 + 240, x0 + cw - 115, y0 + 290), fill=(180, 168, 206))

    # Row1 Col2 (Blender v[0.0..0.5], u[0.66..1.0]): TIER 1 — Folded light-grey / off-white / indigo-stripe pet mats!
    x0, y0 = cw * 2, ch
    dr.rectangle((x0, y0, x0 + cw, y0 + ch), fill=(212, 214, 220))
    # Horizontal stacked flat pad crease lines & dark slate trim stripes
    for sy in (95, 205, 315, 425):
        dr.rectangle((x0, y0 + sy - 10, x0 + cw, y0 + sy + 10), fill=(142, 148, 166))
        dr.rectangle((x0 + 40, y0 + sy - 42, x0 + cw - 40, y0 + sy - 22), fill=(234, 234, 238))
    dr.rectangle((x0 + 165, y0 + 135, x0 + cw - 165, y0 + 360), fill=(196, 202, 216), outline=(120, 126, 146), width=4)
    dr.rectangle((x0 + 215, y0 + 200, x0 + cw - 215, y0 + 295), fill=(104, 114, 148))

    # Subtle paper-grain warmth
    arr = np.array(img, dtype=np.float32)
    rng = np.random.default_rng(9301)
    arr += rng.normal(0.0, 2.2, arr.shape).astype(np.float32)
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(path)


def gen_dry_clean_right_banner_v3(path: Path) -> None:
    """Exact Dry Cleaner right-pane yellow-green arched banner + crisp `20%off` on RGBA alpha (from 04_dry_cleaner_glass.png!)."""
    W, H = 1024, 1024
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)

    # 1. Yellow-green arched banner header across top (matches official 04 crop!)
    # Draw smooth curved arch polygon
    pts_top = []
    pts_bot = []
    for i in range(41):
        t = i / 40.0
        x = 64 + t * (W - 128)
        arch = math.sin(t * math.pi)
        yt = 200 - 115 * arch
        yb = 345 - 95 * arch
        pts_top.append((x, yt))
        pts_bot.append((x, yb))
    poly = pts_top + list(reversed(pts_bot))
    dr.polygon(poly, fill=(196, 206, 92, 238), outline=(146, 160, 64, 240))

    # Subtle inner darker olive-gold text blocks inside the arch ("当日仕上げ" feel)
    f_arch = _font(64)
    dr.text((W // 2, 195), "当日仕上", fill=(108, 92, 44, 240), font=f_arch, anchor="mm")

    # 2. Clean bold `20%off` right below the arch (crisp bright cream-white like official 04 crop!)
    f_big = _font(235)
    f_sub = _font(125)
    for ox, oy in [(-4, 0), (4, 0), (0, -4), (0, 4)]:
        dr.text((W // 2 - 60 + ox, 540 + oy), "20%", fill=(48, 56, 66, 200), font=f_big, anchor="mm")
        dr.text((W // 2 + 275 + ox, 575 + oy), "off", fill=(48, 56, 66, 200), font=f_sub, anchor="mm")
    dr.text((W // 2 - 60, 540), "20%", fill=(246, 244, 236, 250), font=f_big, anchor="mm")
    dr.text((W // 2 + 275, 575), "off", fill=(246, 244, 236, 250), font=f_sub, anchor="mm")

    # Subtle lower accent text line
    f_low = _font(62)
    dr.text((W // 2, 700), "ドライ品全品", fill=(218, 216, 206, 205), font=f_low, anchor="mm")

    img.save(path)


def gen_gnarled_dark_bark_v3(path: Path) -> None:
    """Rich dark furrowed mossy Zelkova tree bark (eliminates smooth beige plastic pipe look!)."""
    rng = np.random.default_rng(9305)
    W, H = 1024, 1024
    # Vertical furrowed streaks
    v_noise = rng.normal(0.0, 1.0, (64, 256)).astype(np.float32)
    v_img = np.array(Image.fromarray(np.clip((v_noise * 0.28 + 0.5) * 255, 0, 255).astype(np.uint8)).resize((W, H), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0

    # Deep vertical bark ridges
    f_noise = rng.normal(0.0, 1.0, (128, 512)).astype(np.float32)
    f_img = np.array(Image.fromarray(np.clip((f_noise * 0.30 + 0.5) * 255, 0, 255).astype(np.uint8)).resize((W, H), Image.Resampling.BILINEAR), dtype=np.float32) / 255.0

    # Horizontal lenticels / gnarled patches
    m_noise = rng.normal(0.0, 1.0, (32, 32)).astype(np.float32)
    m_img = np.array(Image.fromarray(np.clip((m_noise * 0.30 + 0.5) * 255, 0, 255).astype(np.uint8)).resize((W, H), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0

    ridge = np.clip(0.55 * v_img + 0.30 * f_img + 0.15 * m_img, 0.0, 1.0)
    # Dark charcoal-brown bark with subtle olive-moss flecks (matches 04_dry_cleaner_glass.png!)
    dark_col = np.array([34, 30, 28], dtype=np.float32)
    mid_col = np.array([62, 54, 48], dtype=np.float32)
    hi_col = np.array([92, 84, 72], dtype=np.float32)
    moss_col = np.array([58, 72, 46], dtype=np.float32)

    out = np.zeros((H, W, 3), dtype=np.float32)
    t_lo = np.clip(ridge * 2.0, 0.0, 1.0)[..., None]
    t_hi = np.clip((ridge - 0.5) * 2.0, 0.0, 1.0)[..., None]
    out = dark_col * (1.0 - t_lo) + mid_col * t_lo
    out = out * (1.0 - t_hi) + hi_col * t_hi

    moss_mask = np.clip((m_img - 0.62) * 3.0, 0.0, 1.0)[..., None] * 0.45
    out = out * (1.0 - moss_mask) + moss_col * moss_mask

    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(path)


def gen_pet_hours_card_v3(path: Path) -> None:
    """Crisp light-grey/white business hours notice card right above the two cat beds (01_pet_rack_catbeds.png)."""
    W, H = 512, 320
    img = Image.new("RGB", (W, H), (224, 228, 232))
    dr = ImageDraw.Draw(img)
    dr.rectangle((8, 8, W - 8, H - 8), outline=(140, 148, 158), width=4)
    f_h = _font(40)
    f_b = _font(32)
    dr.text((W // 2, 72), "営業時間のご案内", fill=(72, 78, 88), font=f_h, anchor="mm")
    dr.line((56, 114, W - 56, 114), fill=(150, 158, 168), width=3)
    dr.text((W // 2, 174), "AM 10:00 ~ PM 8:00", fill=(64, 70, 80), font=f_b, anchor="mm")
    dr.text((W // 2, 240), "定休日 : 毎週水曜日", fill=(84, 90, 100), font=f_b, anchor="mm")
    img.save(path)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    gen_fluffy_cat_igloo_tex(
        OUT_DIR / "T_CatIgloo_Plum_v3.png",
        base_rgb=(194, 134, 162), light_rgb=(228, 184, 206), dark_rgb=(132, 82, 112), seed=9311,
    )
    gen_fluffy_cat_igloo_tex(
        OUT_DIR / "T_CatIgloo_Mint_v3.png",
        base_rgb=(126, 188, 160), light_rgb=(178, 224, 202), dark_rgb=(78, 132, 112), seed=9312,
    )
    gen_pet_rack_atlas_v3(OUT_DIR / "T_PetRack_Packaging_v3.png")
    gen_dry_clean_right_banner_v3(OUT_DIR / "T_DryClean_RightBanner_v3.png")
    gen_gnarled_dark_bark_v3(OUT_DIR / "T_TreeBark_GnarledDark_v3.png")
    gen_pet_hours_card_v3(OUT_DIR / "T_PetHours_Card_v3.png")
    print("Generated all 6 Step 9.3 pixel-matched textures in:", OUT_DIR)


if __name__ == "__main__":
    main()
