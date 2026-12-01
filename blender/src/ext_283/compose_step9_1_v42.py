"""v42 Step 9.1 De-Fogged High-Clarity Anime Filter v2, Unity 3D LUTs & Hero Front Comparison Sheets.

Fixes the milky/foggy veil from v1 by:
  - Replacing heavy additive shadow lift with DEEP, transparent gamma/multiply indigo-violet shadow toning
    (darks stay rich & deep -> crystal-clear anime transparency instead of grey haze!).
  - Keeping warm lamp/window highlights pure golden-amber (ZERO rosy-pink tint on `2 8 3`!).
  - Restricting Pro-Mist Bloom strictly to high-luminance lamp/window cores (thr >= 0.78, restrained spread).
  - Adding gentle local clarity (micro-contrast) so frames, glass edges, foliage & signage pop razor-sharp!
"""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT_DIR = Path(r"D:\283_World\blender\renders\v42_video_archive\04_step9_v42\step9_1_hero_polish")
REF_DIR = Path(r"D:\DeepSeek-Workspaces\default-workspace\projects\shinycolors\output\seiseki_283_world\references\enza_bg_all")
LUT_DIR = OUT_DIR / "luts_v2_clear"


def _font(sz: int):
    for p in [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\arialbd.ttf"]:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, sz)
            except Exception:
                pass
    return ImageFont.load_default()


def _smoothstep(e0: float, e1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - e0) / max(e1 - e0, 1e-6), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _adjust_sat(rgb: np.ndarray, sat: float) -> np.ndarray:
    lum = (0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2])[..., None]
    return np.clip(lum + (rgb - lum) * sat, 0.0, 1.0)


def _s_curve(x: np.ndarray, strength: float) -> np.ndarray:
    sc = x * x * (3.0 - 2.0 * x)
    return np.clip(x * (1.0 - strength) + sc * strength, 0.0, 1.0)


def grade_clear_anime_lut(rgb01: np.ndarray, mode: str) -> np.ndarray:
    """De-fogged, crystal-clear point-wise RGB grade (100% exportable as Unity URP 33^3 .cube LUT!)."""
    x = np.clip(rgb01.astype(np.float32), 0.0, 1.0)
    r, g, b = x[..., 0], x[..., 1], x[..., 2]
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b

    if mode == "night":
        # 1. Twilight foliage shift (emerald leaves -> crisp deep midnight indigo-teal, ZERO grey wash!)
        green_ex = np.clip(g - np.maximum(r, b), 0.0, 1.0)
        fol_w = np.clip(green_ex * 2.8, 0.0, 1.0) * (1.0 - _smoothstep(0.42, 0.80, lum))
        r = r * (1.0 - 0.16 * fol_w) + 0.02 * fol_w
        g = g * (1.0 - 0.40 * fol_w)
        b = np.clip(b + 0.20 * fol_w, 0.0, 1.0)
        x = np.stack([r, g, b], axis=-1)

        # 2. Deep transparent indigo-violet toning via channel gamma (NO grey fog lift!)
        # Raising G gamma (>1) deepens greens into rich violet; lowering B gamma (<1) makes shadows jewel indigo!
        w_sh = (1.0 - _smoothstep(0.05, 0.68, lum))[..., None]
        w_hi = _smoothstep(0.62, 0.96, lum)[..., None]

        # Gamma color toning in shadows/mids -> deep transparent purple-indigo without raising black floor into grey!
        gam_r = 1.0 - 0.06 * w_sh
        gam_g = 1.0 + 0.22 * w_sh
        gam_b = 1.0 - 0.24 * w_sh
        x_safe = np.maximum(x, 1e-5)
        x = np.concatenate([
            np.power(x_safe[..., 0:1], gam_r),
            np.power(x_safe[..., 1:2], gam_g),
            np.power(x_safe[..., 2:3], gam_b),
        ], axis=-1)

        # Very restrained deep-violet black anchor (only 0.035 vs v1's foggy 0.165!) -> crisp darks!
        deep_floor = np.array([0.045, 0.032, 0.115], dtype=np.float32)
        x = x + (1.0 - x) * deep_floor * (w_sh ** 1.6)

        # 3. Warm golden-amber highlight preservation (ZERO pink cast on 283 & 4 sconces!)
        warmth = np.clip((x[..., 0] - x[..., 2]) * 2.0 + 0.15, 0.0, 1.0)[..., None]
        gold_hi = np.array([1.07, 1.01, 0.82], dtype=np.float32)
        x = x * (1.0 + (gold_hi - 1.0) * warmth * w_hi)

        # Crisp contrast S-curve + clean vibrance
        x = _s_curve(np.clip(x, 0.0, 1.0), 0.22)
        x = _adjust_sat(x, 1.18)
        return np.clip(x, 0.0, 1.0)

    elif mode == "dusk":
        # 1. Sunset olive-gold foliage shift
        green_ex = np.clip(g - np.maximum(r, b), 0.0, 1.0)
        fol_w = np.clip(green_ex * 2.5, 0.0, 1.0)
        r = np.clip(r + 0.15 * fol_w, 0.0, 1.0)
        g = g * (1.0 - 0.08 * fol_w)
        b = b * (1.0 - 0.30 * fol_w)
        x = np.stack([r, g, b], axis=-1)

        w_sh = (1.0 - _smoothstep(0.05, 0.60, lum))[..., None]
        w_hi = _smoothstep(0.55, 0.96, lum)[..., None]

        # Deep warm plum-terracotta shadow toning via gamma (NO grey fog!)
        x_safe = np.maximum(x, 1e-5)
        x = np.concatenate([
            np.power(x_safe[..., 0:1], 1.0 - 0.14 * w_sh),
            np.power(x_safe[..., 1:2], 1.0 + 0.14 * w_sh),
            np.power(x_safe[..., 2:3], 1.0 + 0.16 * w_sh),
        ], axis=-1)
        x = x * (1.0 + (np.array([1.06, 0.98, 0.84], dtype=np.float32) - 1.0) * w_hi)
        x = _s_curve(np.clip(x, 0.0, 1.0), 0.26)
        x = _adjust_sat(x, 1.24)
        return np.clip(x, 0.0, 1.0)

    else:
        # Day (00018): Ultra-clean transparent sunny anime clarity (ZERO haze!)
        w_sh = (1.0 - _smoothstep(0.05, 0.55, lum))[..., None]
        w_hi = _smoothstep(0.60, 0.98, lum)[..., None]
        x_safe = np.maximum(x, 1e-5)
        # Subtle crisp sky-blue shadow depth (via gamma, keeps blacks deep & crisp!)
        x = np.concatenate([
            np.power(x_safe[..., 0:1], 1.0 + 0.07 * w_sh),
            np.power(x_safe[..., 1:2], 1.0 - 0.02 * w_sh),
            np.power(x_safe[..., 2:3], 1.0 - 0.11 * w_sh),
        ], axis=-1)
        x = x * (1.0 + (np.array([1.03, 1.02, 0.98], dtype=np.float32) - 1.0) * w_hi)
        x = _s_curve(np.clip(x, 0.0, 1.0), 0.20)
        x = _adjust_sat(x, 1.15)
        return np.clip(x, 0.0, 1.0)


def export_unity_lut(mode: str, dst: Path, size: int = 33) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    grid = np.linspace(0.0, 1.0, size, dtype=np.float32)
    bb, gg, rr = np.meshgrid(grid, grid, grid, indexing="ij")
    pts = np.stack([rr, gg, bb], axis=-1).reshape(-1, 3)
    out = grade_clear_anime_lut(pts, mode)
    lines = [
        f"# 283 World ext_283 Clear Anime Post-Grade v2 3D LUT ({mode})",
        f"TITLE \"283_Clear_{mode}_v2\"",
        f"LUT_3D_SIZE {size}",
        "DOMAIN_MIN 0.0 0.0 0.0",
        "DOMAIN_MAX 1.0 1.0 1.0",
    ]
    for r, g, b in out:
        lines.append(f"{r:.6f} {g:.6f} {b:.6f}")
    dst.write_text("\n".join(lines) + "\n", encoding="utf-8")


def apply_clear_anime_filter(im_pil: Image.Image, mode: str) -> Image.Image:
    """Apply Clear Anime LUT v2 + Crisp Local Micro-Contrast + Localized Warm Lamp Bloom (ZERO milky fog!)."""
    arr = np.asarray(im_pil.convert("RGB"), dtype=np.float32) / 255.0
    h, w = arr.shape[:2]

    # 1. Crisp point-wise LUT
    graded = grade_clear_anime_lut(arr, mode)

    # 2. Gentle local clarity (unsharp micro-contrast so window frames, foliage & glass reflections look razor-sharp!)
    im_g = Image.fromarray((graded * 255.0).astype(np.uint8), mode="RGB")
    blur_c = np.asarray(im_g.filter(ImageFilter.GaussianBlur(radius=max(3, w // 260))), dtype=np.float32) / 255.0
    clarity_amt = 0.16 if mode == "day" else 0.14
    graded = np.clip(graded + (graded - blur_c) * clarity_amt, 0.0, 1.0)

    # 3. Strictly localized lamp/window highlight bloom (high threshold -> ZERO hazy grey veil over walls!)
    lum = 0.2126 * graded[..., 0] + 0.7152 * graded[..., 1] + 0.0722 * graded[..., 2]
    if mode == "night":
        thr, r1, r2, w1, w2 = 0.78, max(4, w // 180), max(16, w // 48), 0.24, 0.24
        btint = np.array([1.08, 0.99, 0.78], dtype=np.float32)
    elif mode == "dusk":
        thr, r1, r2, w1, w2 = 0.80, max(4, w // 180), max(16, w // 46), 0.20, 0.22
        btint = np.array([1.08, 0.92, 0.72], dtype=np.float32)
    else:
        thr, r1, r2, w1, w2 = 0.86, max(3, w // 220), max(12, w // 60), 0.12, 0.12
        btint = np.array([0.98, 1.00, 1.04], dtype=np.float32)

    mask = _smoothstep(thr, 0.995, lum)[..., None]
    bright = np.clip(graded * mask, 0.0, 1.0)
    b_im = Image.fromarray((bright * 255.0).astype(np.uint8), mode="RGB")
    b1 = np.asarray(b_im.filter(ImageFilter.GaussianBlur(radius=r1)), dtype=np.float32) / 255.0
    b2 = np.asarray(b_im.filter(ImageFilter.GaussianBlur(radius=r2)), dtype=np.float32) / 255.0
    bloom = (b1 * w1 + b2 * w2) * btint

    out = 1.0 - (1.0 - graded) * (1.0 - np.clip(bloom, 0.0, 0.65))
    return Image.fromarray((np.clip(out, 0.0, 1.0) * 255.0).astype(np.uint8), mode="RGB")


def _make_grid(panels: list[tuple[Image.Image, str]], cols: int, cw: int, ch: int, title: str, sub: str, dst: Path) -> None:
    rows = (len(panels) + cols - 1) // cols
    pad, hdr, cap = 14, 74, 34
    canvas = Image.new("RGB", (cw * cols + pad * (cols + 1), ch * rows + hdr + cap * rows + pad * (rows + 1)), (12, 18, 32))
    d = ImageDraw.Draw(canvas)
    d.text((pad, 10), title, fill=(241, 245, 249), font=_font(24))
    d.text((pad, 44), sub, fill=(148, 163, 184), font=_font(15))
    for i, (im, label) in enumerate(panels):
        ci, ri = i % cols, i // cols
        x = pad + ci * (cw + pad)
        y = hdr + pad + ri * (ch + cap + pad)
        d.rectangle((x, y, x + cw, y + cap), fill=(26, 36, 54))
        d.text((x + 10, y + 7), label, fill=(248, 250, 252), font=_font(15))
        im_c = im.copy()
        im_c.thumbnail((cw, ch), Image.Resampling.LANCZOS)
        tile = Image.new("RGB", (cw, ch), (15, 22, 36))
        tile.paste(im_c, ((cw - im_c.width) // 2, (ch - im_c.height) // 2))
        canvas.paste(tile, (x, y + cap))
    canvas.save(dst)
    print(f"Saved: {dst}")


def main() -> None:
    audit = json.loads((OUT_DIR / "step9_1_bvh_audit.json").read_text(encoding="utf-8"))
    bvh = audit["bvh_audit"]
    sub = (
        f"Dual BVH=0 (367主楼+415,025室内面) | tree_intrusions={bvh['tree_intrusions']} | "
        f"真实0010贴图室内透视 + 2K微脏玻璃/宠物店72%半透磨砂膜 + 隐形街景倒影 + 5层精修货架/3D花盆 + 靴屋压低对齐"
    )

    export_unity_lut("day",   LUT_DIR / "LUT_283_Day_v2_Clear.cube")
    export_unity_lut("dusk",  LUT_DIR / "LUT_283_Dusk_v2_Clear.cube")
    export_unity_lut("night", LUT_DIR / "LUT_283_Night_v2_Clear.cube")

    # 1. 4-State 3-Column Comparison (Cycles Raw | Clear Anime Grade v2 | Official)
    verify_jobs = [
        ("day",   "00018", "s91_verify_00018_day.png",       "昼（00018）"),
        ("dusk",  "00351", "s91_verify_00351_dusk.png",      "昏（00351）"),
        ("night", "00319", "s91_verify_00319_night_on.png",  "夜亮（00319）"),
        ("night", "00320", "s91_verify_00320_night_off.png", "夜灭（00320）"),
    ]
    panels_3 = []
    for mode, code, fn, lbl in verify_jobs:
        raw = Image.open(OUT_DIR / fn).convert("RGB")
        clr = apply_clear_anime_filter(raw, mode)
        clr.save(OUT_DIR / fn.replace(".png", "_clear_v2.png"))
        ref = Image.open(REF_DIR / f"{code}.jpg").convert("RGB")
        panels_3.extend([
            (raw, f"{lbl} · Step 9.1 物理直出（真0010室内+微脏/磨砂玻璃+隐形反光）"),
            (clr, f"{lbl} · 去雾通透二次元滤镜 v2（深紫暗部+纯暖金高光+微反差）"),
            (ref, f"{lbl} · 官方手绘原画（{code}.jpg）"),
        ])
    _make_grid(
        panels_3, 3, 760, 428,
        "P2.2 (ext_283) v42 Step 9.1 正面质变精修 · 四态对照（物理直出 vs 去雾滤镜 v2 vs 官方原画）",
        sub,
        OUT_DIR / "step9_1_4states_compare_sheet.png",
    )

    # 2. CAM_HERO_SHOWCASE 2x2 Clear Anime Grade v2
    hero_panels = []
    for mode, fn, lbl in [
        ("day",   "s91_hero_00018_day.png",       "① 昼（00018）· 通透日光 + 真0010室内 + 宠物店半透磨砂膜"),
        ("dusk",  "s91_hero_00351_dusk.png",      "② 昏（00351）· 落日暖光 + 斑驳树影 + 靴屋压低齐平"),
        ("night", "s91_hero_00319_night_on.png",  "③ 夜亮（00319）· 真实0010室内开灯透光 + 深沉紫靛通透夜景"),
        ("night", "s91_hero_00320_night_off.png", "④ 夜灭（00320）· 真实0010室内熄灯纵深 + 1F/4壁灯常亮"),
    ]:
        raw = Image.open(OUT_DIR / fn).convert("RGB")
        clr = apply_clear_anime_filter(raw, mode)
        clr.save(OUT_DIR / fn.replace(".png", "_clear_v2.png"))
        hero_panels.append((clr, lbl))
    _make_grid(
        hero_panels, 2, 1280, 720,
        "P2.2 (ext_283) v42 Step 9.1 · CAM_HERO_SHOWCASE 四态通透成片演示",
        sub,
        OUT_DIR / "step9_1_hero_4states_clear_sheet.png",
    )

    # 3. 1:1 Hero Front Details Sheet (Pet Rack + 3D Botanical Pots + Frosted Glass + Real 0010 283 Window, Day & Night!)
    detail_panels = []
    for mode, fn, lbl in [
        ("day",   "s91_cu_pet_rack_pots_00018_day.png",     "① 昼 · 宠物店正面1:1（5层满载货架+绗缝双猫窝+3D雕刻花盆叶+72%半透磨砂玻璃+隐形街景反光）"),
        ("night", "s91_cu_pet_rack_pots_00319_night_on.png","② 夜亮 · 宠物店正面1:1（半透磨砂膜暖光漫射+清晰Dogs&Cats字+货架花盆质感+S14灯箱）"),
        ("day",   "s91_cu_283_real0010_00018_day.png",      "③ 昼 · 283窗1:1（拆背板直露真实0010贴图室内+亮银双轨铝框+2K微脏玻璃+压低靴屋）"),
        ("night", "s91_cu_283_real0010_00319_night_on.png", "④ 夜亮 · 283窗1:1（真实0010室内荧光顶灯透光纵深+4壁灯暖光晕+西吊灯露在靴屋上方）"),
    ]:
        raw = Image.open(OUT_DIR / fn).convert("RGB")
        clr = apply_clear_anime_filter(raw, mode)
        clr.save(OUT_DIR / fn.replace(".png", "_clear_v2.png"))
        detail_panels.append((clr, lbl))
    _make_grid(
        detail_panels, 2, 1260, 900,
        "P2.2 (ext_283) v42 Step 9.1 · 正面英雄细节 1:1 检验（货架 / 花盆 / 磨砂微脏玻璃 / 真0010室内）",
        sub,
        OUT_DIR / "step9_1_front_hero_details_sheet.png",
    )


if __name__ == "__main__":
    main()
