"""v42 Step 9 Anime Post-Processing Filter & Unity URP 3D LUT (.cube) Generator (`ext_283`).

Zero 3D re-render required! Applies Unity-URP-compatible point-wise Color Grading (exported as standard
33x33x33 `.cube` 3D LUTs for direct Unity URP Volume -> Color Lookup import!) + Dual-Radius Black Pro-Mist
Bloom + subtle anime atmospheric sun/night veil to produce presentation-grade anime key-art looks across:
  - Day   (`00018`): Airy cyan-lifted shadows + fresh emerald/sky pop + soft top-left morning sun haze
  - Dusk  (`00351`): Warm plum shadows + golden-apricot sunset mids/highs + dreamy top-left sunset bloom
  - Night (`00319`/`00320`): Indigo-violet lifted shadows + magenta-lavender tint + twilight blue-shifted foliage
                             + warm golden Black Pro-Mist bloom (identical filter applied to 00319 & 00320!)
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT_DIR = Path(r"D:\283_World\blender\renders\v42_video_archive\04_step9_v42")
REF_DIR = Path(r"D:\DeepSeek-Workspaces\default-workspace\projects\shinycolors\output\seiseki_283_world\references\enza_bg_all")
LUT_DIR = OUT_DIR / "luts"


def _font(sz: int):
    for p in [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\arialbd.ttf"]:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, sz)
            except Exception:
                pass
    return ImageFont.load_default()


def _smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / max(edge1 - edge0, 1e-6), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _adjust_saturation(rgb: np.ndarray, sat: float) -> np.ndarray:
    lum = (0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2])[..., None]
    return np.clip(lum + (rgb - lum) * sat, 0.0, 1.0)


def _s_curve(x: np.ndarray, strength: float) -> np.ndarray:
    # Subtle filmic contrast S-curve centered at 0.5
    sc = x * x * (3.0 - 2.0 * x)
    return np.clip(x * (1.0 - strength) + sc * strength, 0.0, 1.0)


def grade_color_lut(rgb01: np.ndarray, mode: str) -> np.ndarray:
    """Pure point-wise RGB [0..1] -> RGB [0..1] color grade (100% representable as a 3D .cube LUT in Unity URP!)."""
    x = np.clip(rgb01.astype(np.float32), 0.0, 1.0)
    r, g, b = x[..., 0], x[..., 1], x[..., 2]
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b

    if mode == "night":
        # 1. Selective twilight foliage shift: green-dominant shadow/mid pixels shift toward cool indigo-teal
        green_excess = np.clip(g - np.maximum(r, b), 0.0, 1.0)
        dark_mask = 1.0 - _smoothstep(0.45, 0.85, lum)
        fol_w = np.clip(green_excess * 2.8, 0.0, 1.0) * dark_mask
        r = r * (1.0 - 0.14 * fol_w) + 0.05 * fol_w
        g = g * (1.0 - 0.34 * fol_w)
        b = np.clip(b + 0.22 * fol_w, 0.0, 1.0)
        x = np.stack([r, g, b], axis=-1)

        # 2. White-balance magenta-violet shift on shadows & midtones (removes physical yellow-grey cast!)
        w_hi = _smoothstep(0.68, 0.98, lum)[..., None]
        w_sh = (1.0 - _smoothstep(0.0, 0.72, lum))[..., None] ** 1.25
        w_mid = (4.0 * lum * (1.0 - lum))[..., None]

        # Midtone lavender-violet tint (preserves pure bright lightboxes at w_hi -> 1!)
        wb_night = np.array([1.03, 0.88, 1.18], dtype=np.float32)
        x = x * (wb_night * (1.0 - 0.75 * w_hi) + 0.75 * w_hi)

        # 3. Anime Indigo-Violet Shadow Lift + Soft Matte Black Floor (matches 00319/00320 purple-indigo ambient!)
        # Screen-like soft violet lift so darks lift cleanly to ~(42, 32, 82) without crushing bright highlights
        violet_lift = np.array([0.165, 0.125, 0.325], dtype=np.float32)
        x = x + (1.0 - x) * violet_lift * (0.85 * w_sh + 0.22 * w_mid)

        # Gentle plum-violet midtone glaze on neutral/unlit surfaces (low saturation midtones)
        sat_est = (np.max(x, axis=-1) - np.min(x, axis=-1))[..., None]
        neutral_mid = (1.0 - _smoothstep(0.18, 0.55, sat_est)) * w_mid
        plum_glaze = np.array([0.46, 0.34, 0.66], dtype=np.float32)
        x = x * (1.0 - 0.16 * neutral_mid) + plum_glaze * (0.16 * neutral_mid)

        # 4. Warm golden-amber polish on warm lit highlights (283 window, 4 sconces, pet shop) while preserving white/cyan S02!
        warmth = np.clip((x[..., 0] - x[..., 2]) * 2.2, 0.0, 1.0)[..., None]
        gold_hi = np.array([1.06, 1.02, 0.80], dtype=np.float32)
        x = x * (1.0 + (gold_hi - 1.0) * warmth * _smoothstep(0.42, 0.92, lum)[..., None])

        x = _s_curve(np.clip(x, 0.0, 1.0), 0.14)
        x = _adjust_saturation(x, 1.15)
        return np.clip(x, 0.0, 1.0)

    elif mode == "dusk":
        # 1. Warm golden-hour foliage shift (green leaves -> sunlit olive-gold / dusky warm brown)
        green_excess = np.clip(g - np.maximum(r, b), 0.0, 1.0)
        fol_w = np.clip(green_excess * 2.4, 0.0, 1.0)
        r = np.clip(r + 0.16 * fol_w, 0.0, 1.0)
        g = g * (1.0 - 0.08 * fol_w)
        b = b * (1.0 - 0.28 * fol_w)
        x = np.stack([r, g, b], axis=-1)

        w_sh = (1.0 - _smoothstep(0.0, 0.65, lum))[..., None] ** 1.35
        w_mid = (4.0 * lum * (1.0 - lum))[..., None]
        w_hi = _smoothstep(0.50, 0.96, lum)[..., None]

        # 2. Sunset Split Toning: warm plum-burgundy shadows + rich orange-apricot mids + golden peach highlights
        plum_lift = np.array([0.16, 0.065, 0.095], dtype=np.float32)
        x = x + (1.0 - x) * plum_lift * (0.72 * w_sh)

        mid_warm = np.array([1.14, 0.95, 0.76], dtype=np.float32)
        x = x * (1.0 + (mid_warm - 1.0) * (0.78 * w_mid + 0.45 * w_sh))

        hi_gold = np.array([1.06, 0.99, 0.87], dtype=np.float32)
        x = x * (1.0 + (hi_gold - 1.0) * w_hi)

        # Slightly enrich contrast so sunlit clapboard & dappled shadows pop like 00351.jpg
        x = _s_curve(np.clip(x, 0.0, 1.0), 0.22)
        x = _adjust_saturation(x, 1.24)
        return np.clip(x, 0.0, 1.0)

    else:
        # Day (00018.jpg): crisp anime cyan-lifted shadows + sunlit warm-white highlights + vibrant sky/foliage
        w_sh = (1.0 - _smoothstep(0.0, 0.62, lum))[..., None] ** 1.4
        w_hi = _smoothstep(0.58, 0.98, lum)[..., None]

        # Cool airy sky-teal shadow lift (eliminates flat grey shadow mud)
        cyan_lift = np.array([0.04, 0.105, 0.155], dtype=np.float32)
        x = x + (1.0 - x) * cyan_lift * (0.65 * w_sh)

        # Crisp sunny highlight lift
        sun_hi = np.array([1.03, 1.02, 0.98], dtype=np.float32)
        x = x * (1.0 + (sun_hi - 1.0) * w_hi)

        x = _s_curve(np.clip(x, 0.0, 1.0), 0.16)
        x = _adjust_saturation(x, 1.15)
        return np.clip(x, 0.0, 1.0)


def export_unity_cube_lut(mode: str, dst: Path, size: int = 33) -> None:
    """Export standard Adobe/Unity URP 33x33x33 .cube 3D LUT file."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    grid = np.linspace(0.0, 1.0, size, dtype=np.float32)
    # Standard .cube order: R varies fastest, then G, then B
    bb, gg, rr = np.meshgrid(grid, grid, grid, indexing="ij")
    pts = np.stack([rr, gg, bb], axis=-1).reshape(-1, 3)
    out = grade_color_lut(pts, mode)

    lines = [
        f"# 283 World ext_283 Anime Post-Grade 3D LUT ({mode})",
        f"# Ready for Unity URP Global Volume -> Color Lookup (LDR 33x33x33)",
        f"TITLE \"283_World_{mode}\"",
        f"LUT_3D_SIZE {size}",
        "DOMAIN_MIN 0.0 0.0 0.0",
        "DOMAIN_MAX 1.0 1.0 1.0",
    ]
    for r, g, b in out:
        lines.append(f"{r:.6f} {g:.6f} {b:.6f}")
    dst.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Exported Unity URP LUT: {dst}")


def apply_anime_post_filter(im_pil: Image.Image, mode: str, add_sun_veil: bool = True) -> Image.Image:
    """Apply Unity-equivalent 3D LUT + Dual-Radius Black Pro-Mist Bloom + Subtle Atmospheric Veil."""
    arr = np.asarray(im_pil.convert("RGB"), dtype=np.float32) / 255.0
    h, w = arr.shape[:2]

    # 1. Point-wise 3D LUT Color Grade
    graded = grade_color_lut(arr, mode)

    # 2. Dual-Radius Black Pro-Mist Bloom (driven strictly by bright emissive/sunlit areas!)
    lum = 0.2126 * graded[..., 0] + 0.7152 * graded[..., 1] + 0.0722 * graded[..., 2]
    if mode == "night":
        thr, r1, r2, w1, w2 = 0.64, max(5, w // 150), max(22, w // 32), 0.26, 0.44
        bloom_tint = np.array([1.08, 0.99, 0.82], dtype=np.float32)
    elif mode == "dusk":
        thr, r1, r2, w1, w2 = 0.68, max(5, w // 150), max(24, w // 30), 0.22, 0.38
        bloom_tint = np.array([1.08, 0.92, 0.78], dtype=np.float32)
    else:
        thr, r1, r2, w1, w2 = 0.78, max(4, w // 180), max(18, w // 40), 0.14, 0.22
        bloom_tint = np.array([0.96, 1.00, 1.05], dtype=np.float32)

    mask = _smoothstep(thr, 0.99, lum)[..., None]
    bright = np.clip(graded * mask, 0.0, 1.0)
    bright_im = Image.fromarray((bright * 255.0).astype(np.uint8), mode="RGB")
    b_tight = np.asarray(bright_im.filter(ImageFilter.GaussianBlur(radius=r1)), dtype=np.float32) / 255.0
    b_wide = np.asarray(bright_im.filter(ImageFilter.GaussianBlur(radius=r2)), dtype=np.float32) / 255.0
    bloom = (b_tight * w1 + b_wide * w2) * bloom_tint

    # Screen blend bloom so highlights never clip harshly into ugly flat patches
    out = 1.0 - (1.0 - graded) * (1.0 - np.clip(bloom, 0.0, 0.85))

    # 3. Subtle Anime Atmospheric Sun Haze (Day / Dusk top-left behind trees, matching 00018 & 00351!)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    xn, yn = xx / float(w), yy / float(h)
    if add_sun_veil and mode in ("day", "dusk"):
        dist = np.sqrt(((xn - 0.26) * 1.15) ** 2 + ((yn - 0.06) * 1.35) ** 2)
        veil = np.exp(-dist * dist * 5.2)[..., None]
        if mode == "day":
            veil_col = np.array([0.82, 0.94, 1.00], dtype=np.float32)
            out = 1.0 - (1.0 - out) * (1.0 - veil * 0.22 * veil_col)
        else:
            veil_col = np.array([1.00, 0.78, 0.52], dtype=np.float32)
            out = 1.0 - (1.0 - out) * (1.0 - veil * 0.30 * veil_col)

    # 4. Gentle Colored Anime Edge Vignette (Night = deep indigo-violet, Dusk = warm plum)
    if mode in ("night", "dusk"):
        vr = np.sqrt((xn - 0.5) ** 2 + (yn - 0.5) ** 2)
        vig = _smoothstep(0.38, 0.82, vr)[..., None]
        if mode == "night":
            vig_col = np.array([0.13, 0.11, 0.30], dtype=np.float32)
            out = out * (1.0 - 0.26 * vig) + vig_col * (0.26 * vig)
        else:
            vig_col = np.array([0.24, 0.11, 0.15], dtype=np.float32)
            out = out * (1.0 - 0.18 * vig) + vig_col * (0.18 * vig)

    return Image.fromarray((np.clip(out, 0.0, 1.0) * 255.0).astype(np.uint8), mode="RGB")


def _make_grid(
    panels: list[tuple[Image.Image, str]],
    cols: int,
    cw: int,
    ch: int,
    title: str,
    sub: str,
    dst: Path,
) -> None:
    rows = (len(panels) + cols - 1) // cols
    pad, hdr, cap = 14, 74, 34
    canvas = Image.new("RGB", (cw * cols + pad * (cols + 1), ch * rows + hdr + cap * rows + pad * (rows + 1)), (15, 23, 42))
    d = ImageDraw.Draw(canvas)
    d.text((pad, 10), title, fill=(241, 245, 249), font=_font(24))
    d.text((pad, 44), sub, fill=(148, 163, 184), font=_font(15))
    for i, (im, label) in enumerate(panels):
        ci, ri = i % cols, i // cols
        x = pad + ci * (cw + pad)
        y = hdr + pad + ri * (ch + cap + pad)
        d.rectangle((x, y, x + cw, y + cap), fill=(30, 41, 59))
        d.text((x + 10, y + 7), label, fill=(248, 250, 252), font=_font(15))
        im_c = im.copy()
        im_c.thumbnail((cw, ch), Image.Resampling.LANCZOS)
        tile = Image.new("RGB", (cw, ch), (18, 24, 38))
        tile.paste(im_c, ((cw - im_c.width) // 2, (ch - im_c.height) // 2))
        canvas.paste(tile, (x, y + cap))
    canvas.save(dst)
    print(f"Saved: {dst}")


def main() -> None:
    # 1. Export all 3 Unity-URP-ready 33x33x33 .cube 3D LUTs!
    export_unity_cube_lut("day",   LUT_DIR / "LUT_283_Day_00018.cube")
    export_unity_cube_lut("dusk",  LUT_DIR / "LUT_283_Dusk_00351.cube")
    export_unity_cube_lut("night", LUT_DIR / "LUT_283_Night_00319.cube")

    # 2. Grade all 4 CAM_VERIFY_00018 renders & compose 3-column comparison (Cycles Raw | Anime Filter | Official)
    verify_jobs = [
        ("day",   "00018", "v42_step9_verify_00018_day.png",       "昼（00018）"),
        ("dusk",  "00351", "v42_step9_verify_00351_dusk.png",      "昏（00351）"),
        ("night", "00319", "v42_step9_verify_00319_night_on.png",  "夜亮（00319）"),
        ("night", "00320", "v42_step9_verify_00320_night_off.png", "夜灭（00320）"),
    ]
    panels_3col = []
    for mode, code, fn, lbl in verify_jobs:
        raw = Image.open(OUT_DIR / fn).convert("RGB")
        graded = apply_anime_post_filter(raw, mode, add_sun_veil=True)
        graded.save(OUT_DIR / fn.replace(".png", "_anime_graded.png"))
        ref = Image.open(REF_DIR / f"{code}.jpg").convert("RGB")
        panels_3col.extend([
            (raw,    f"{lbl} · 物理直出（Cycles Raw）"),
            (graded, f"{lbl} · 二次元滤镜版（Unity 3D LUT + 黑柔Bloom + 空气光晕）"),
            (ref,    f"{lbl} · 官方手绘原画（{code}.jpg）"),
        ])

    _make_grid(
        panels_3col, 3, 760, 428,
        "P2.2 (ext_283) v42 Step 9 · 四态二次元风格滤镜预览（物理直出 vs 滤镜调色 vs 官方手绘）",
        "纯后期非破坏滤镜（零改3D灯光与贴图），已同步导出 3 套 Unity URP 通用 33³ .cube 3D LUT（昼/昏/夜一键切换）",
        OUT_DIR / "v42_step9_anime_filter_4states_compare.png",
    )

    # 3. Grade all 4 CAM_HERO_SHOWCASE renders into a presentation 2x2 showcase sheet!
    hero_jobs = [
        ("day",   "v42_step9_hero_00018_day.png",       "① 昼（00018）· 二次元清爽日光滤镜演示版"),
        ("dusk",  "v42_step9_hero_00351_dusk.png",      "② 昏（00351）· 落日橘粉黄金时刻滤镜演示版"),
        ("night", "v42_step9_hero_00319_night_on.png",  "③ 夜亮（00319）· 紫靛梦幻夜景滤镜演示版（双电路全开）"),
        ("night", "v42_step9_hero_00320_night_off.png", "④ 夜灭（00320）· 紫靛梦幻夜景滤镜演示版（2F熄灯/1F常亮）"),
    ]
    hero_panels = []
    for mode, fn, lbl in hero_jobs:
        raw = Image.open(OUT_DIR / fn).convert("RGB")
        graded = apply_anime_post_filter(raw, mode, add_sun_veil=True)
        graded.save(OUT_DIR / fn.replace(".png", "_anime_graded.png"))
        hero_panels.append((graded, lbl))

    _make_grid(
        hero_panels, 2, 1280, 720,
        "P2.2 (ext_283) v42 Step 9 · CAM_HERO_SHOWCASE 四态二次元滤镜演示版（零改3D直出后期）",
        "对应 LUT_283_{Day_00018, Dusk_00351, Night_00319}.cube + 黑柔双层Bloom，可直接复用于演示视频与 Unity URP",
        OUT_DIR / "v42_step9_hero_4states_anime_graded_sheet.png",
    )


if __name__ == "__main__":
    main()
