"""v42 Step 9.2 Calm, Natural, Low-Saturation Key-Art Grade v3 + Unity .cube LUTs & Verification Sheets.

Fixes #35 (over-cooked electric-blue night sky & harsh neon dusk from v2) by keeping:
  - Restrained, painterly low-saturation twilight grey-indigo shadows (#2c325e feel, ZERO electric blue!)
  - Soft warm golden highlights & subtle localized lamp bloom
  - Balanced natural contrast without crunchy oversaturated edges
"""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT_DIR = Path(r"D:\283_World\blender\renders\v42_video_archive\04_step9_v42\step9_2_full_fixes")
REF_DIR = Path(r"D:\DeepSeek-Workspaces\default-workspace\projects\shinycolors\output\seiseki_283_world\references\enza_bg_all")
LUT_DIR = OUT_DIR / "luts_v3_natural"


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


def grade_natural_anime_v3(rgb01: np.ndarray, mode: str) -> np.ndarray:
    """Restrained, cohesive anime key-art color grade (NO electric blue, NO neon orange, NO grey fog!)."""
    x = np.clip(rgb01.astype(np.float32), 0.0, 1.0)
    r, g, b = x[..., 0], x[..., 1], x[..., 2]
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b

    if mode == "night":
        # 1. Calm twilight foliage shift (green -> dusty twilight blue-slate, NOT neon cyan)
        green_ex = np.clip(g - np.maximum(r, b), 0.0, 1.0)
        fol_w = np.clip(green_ex * 2.4, 0.0, 1.0) * (1.0 - _smoothstep(0.45, 0.85, lum))
        r = r * (1.0 - 0.12 * fol_w) + 0.03 * fol_w
        g = g * (1.0 - 0.30 * fol_w)
        b = np.clip(b + 0.14 * fol_w, 0.0, 1.0)
        x = np.stack([r, g, b], axis=-1)

        # 2. Restrained dusty grey-indigo-violet shadow toning (calm #2c325e feel — desaturate overly intense blues!)
        blue_ex = np.clip(b - np.maximum(r, g), 0.0, 1.0)
        # Pull electric royal blue softly toward dusty violet-indigo
        x[..., 0] = np.clip(x[..., 0] + 0.14 * blue_ex, 0.0, 1.0)
        x[..., 2] = x[..., 2] * (1.0 - 0.14 * blue_ex)

        w_sh = (1.0 - _smoothstep(0.05, 0.65, lum))[..., None]
        w_hi = _smoothstep(0.62, 0.96, lum)[..., None]

        # Subtle plum-indigo gamma shift (no grey fog!)
        x_s = np.maximum(x, 1e-5)
        x = np.concatenate([
            np.power(x_s[..., 0:1], 1.0 - 0.05 * w_sh),
            np.power(x_s[..., 1:2], 1.0 + 0.14 * w_sh),
            np.power(x_s[..., 2:3], 1.0 - 0.12 * w_sh),
        ], axis=-1)

        # Gentle deep-plum black anchor (subtle matte anime finish without fogging midtones)
        anchor = np.array([0.055, 0.045, 0.105], dtype=np.float32)
        x = x + (1.0 - x) * anchor * (w_sh ** 1.7)

        # Warm golden highlights
        warmth = np.clip((x[..., 0] - x[..., 2]) * 1.8 + 0.12, 0.0, 1.0)[..., None]
        x = x * (1.0 + (np.array([1.05, 1.00, 0.86], dtype=np.float32) - 1.0) * warmth * w_hi)

        x = _s_curve(np.clip(x, 0.0, 1.0), 0.12)
        x = _adjust_sat(x, 0.96)  # Calm, refined saturation matching hand-painted anime key art!
        return np.clip(x, 0.0, 1.0)

    elif mode == "dusk":
        green_ex = np.clip(g - np.maximum(r, b), 0.0, 1.0)
        fol_w = np.clip(green_ex * 2.0, 0.0, 1.0)
        r = np.clip(r + 0.12 * fol_w, 0.0, 1.0)
        g = g * (1.0 - 0.06 * fol_w)
        b = b * (1.0 - 0.22 * fol_w)
        x = np.stack([r, g, b], axis=-1)

        w_sh = (1.0 - _smoothstep(0.05, 0.58, lum))[..., None]
        w_hi = _smoothstep(0.55, 0.96, lum)[..., None]
        x_s = np.maximum(x, 1e-5)
        x = np.concatenate([
            np.power(x_s[..., 0:1], 1.0 - 0.10 * w_sh),
            np.power(x_s[..., 1:2], 1.0 + 0.09 * w_sh),
            np.power(x_s[..., 2:3], 1.0 + 0.10 * w_sh),
        ], axis=-1)
        x = x * (1.0 + (np.array([1.04, 0.99, 0.88], dtype=np.float32) - 1.0) * w_hi)
        x = _s_curve(np.clip(x, 0.0, 1.0), 0.14)
        x = _adjust_sat(x, 1.04)  # Restrained golden-hour warmth (NO neon red clapboard!)
        return np.clip(x, 0.0, 1.0)

    else:
        # Day: clean airy pastel anime daylight (subtle cool shadow depth, restrained saturation!)
        w_sh = (1.0 - _smoothstep(0.05, 0.55, lum))[..., None]
        x_s = np.maximum(x, 1e-5)
        x = np.concatenate([
            np.power(x_s[..., 0:1], 1.0 + 0.05 * w_sh),
            np.power(x_s[..., 1:2], 1.0 - 0.01 * w_sh),
            np.power(x_s[..., 2:3], 1.0 - 0.08 * w_sh),
        ], axis=-1)
        x = _s_curve(np.clip(x, 0.0, 1.0), 0.10)
        x = _adjust_sat(x, 1.02)
        return np.clip(x, 0.0, 1.0)


def export_lut(mode: str, dst: Path, size: int = 33) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    grid = np.linspace(0.0, 1.0, size, dtype=np.float32)
    bb, gg, rr = np.meshgrid(grid, grid, grid, indexing="ij")
    pts = np.stack([rr, gg, bb], axis=-1).reshape(-1, 3)
    out = grade_natural_anime_v3(pts, mode)
    lines = [
        f"# 283 World ext_283 Natural Anime Grade v3 3D LUT ({mode})",
        f"TITLE \"283_Natural_{mode}_v3\"",
        f"LUT_3D_SIZE {size}",
        "DOMAIN_MIN 0.0 0.0 0.0",
        "DOMAIN_MAX 1.0 1.0 1.0",
    ]
    for r, g, b in out:
        lines.append(f"{r:.6f} {g:.6f} {b:.6f}")
    dst.write_text("\n".join(lines) + "\n", encoding="utf-8")


def apply_v3_grade(im_pil: Image.Image, mode: str) -> Image.Image:
    arr = np.asarray(im_pil.convert("RGB"), dtype=np.float32) / 255.0
    h, w = arr.shape[:2]
    graded = grade_natural_anime_v3(arr, mode)

    # Restrained localized lamp/window glow (soft, natural, zero fog!)
    lum = 0.2126 * graded[..., 0] + 0.7152 * graded[..., 1] + 0.0722 * graded[..., 2]
    if mode == "night":
        thr, r1, r2, w1, w2 = 0.76, max(4, w // 180), max(18, w // 44), 0.22, 0.26
        bt = np.array([1.06, 0.98, 0.82], dtype=np.float32)
    elif mode == "dusk":
        thr, r1, r2, w1, w2 = 0.80, max(4, w // 180), max(16, w // 48), 0.16, 0.20
        bt = np.array([1.06, 0.94, 0.78], dtype=np.float32)
    else:
        thr, r1, r2, w1, w2 = 0.86, max(3, w // 220), max(12, w // 60), 0.10, 0.10
        bt = np.array([0.98, 1.00, 1.03], dtype=np.float32)

    mask = _smoothstep(thr, 0.995, lum)[..., None]
    bright = np.clip(graded * mask, 0.0, 1.0)
    b_im = Image.fromarray((bright * 255.0).astype(np.uint8), mode="RGB")
    b1 = np.asarray(b_im.filter(ImageFilter.GaussianBlur(radius=r1)), dtype=np.float32) / 255.0
    b2 = np.asarray(b_im.filter(ImageFilter.GaussianBlur(radius=r2)), dtype=np.float32) / 255.0
    bloom = (b1 * w1 + b2 * w2) * bt
    out = 1.0 - (1.0 - graded) * (1.0 - np.clip(bloom, 0.0, 0.58))
    return Image.fromarray((np.clip(out, 0.0, 1.0) * 255.0).astype(np.uint8), mode="RGB")


def _make_grid(panels: list[tuple[Image.Image, str]], cols: int, cw: int, ch: int, title: str, sub: str, dst: Path) -> None:
    rows = (len(panels) + cols - 1) // cols
    pad, hdr, cap = 14, 74, 34
    canvas = Image.new("RGB", (cw * cols + pad * (cols + 1), ch * rows + hdr + cap * rows + pad * (rows + 1)), (14, 20, 34))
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
    audit = json.loads((OUT_DIR / "step9_2_bvh_audit.json").read_text(encoding="utf-8"))
    bvh = audit["bvh_audit"]
    sub = (
        f"零改367主楼 | Dual BVH=0 (415,025室内面) | tree_intrusions={bvh['tree_intrusions']} | "
        f"左双树入画+茂密灌木+青绿台阶+双猫窝纠反+写实货架+2.5倍3D花盆+脏感玻璃+283内贴纱帘+旧红木地砖+克制自然v3调色"
    )

    export_lut("day",   LUT_DIR / "LUT_283_Day_v3_Natural.cube")
    export_lut("dusk",  LUT_DIR / "LUT_283_Dusk_v3_Natural.cube")
    export_lut("night", LUT_DIR / "LUT_283_Night_v3_Natural.cube")

    # 1. 4-State 3-Column Comparison (Step 9.2 Raw | Natural v3 Grade | Official Key Art)
    panels_3 = []
    for mode, code, fn, lbl in [
        ("day",   "00018", "s92_verify_00018_day.png",       "昼（00018）"),
        ("dusk",  "00351", "s92_verify_00351_dusk.png",      "昏（00351）"),
        ("night", "00319", "s92_verify_00319_night_on.png",  "夜亮（00319）"),
        ("night", "00320", "s92_verify_00320_night_off.png", "夜灭（00320）"),
    ]:
        raw = Image.open(OUT_DIR / fn).convert("RGB")
        nat = apply_v3_grade(raw, mode)
        nat.save(OUT_DIR / fn.replace(".png", "_nat_v3.png"))
        ref = Image.open(REF_DIR / f"{code}.jpg").convert("RGB")
        panels_3.extend([
            (raw, f"{lbl} · Step 9.2 物理直出（左双树/绿台阶/微脏玻璃/做旧红木）"),
            (nat, f"{lbl} · 自然低饱和二次元调色 v3（柔灰靛紫夜空+克制反差）"),
            (ref, f"{lbl} · 官方原画基准（{code}.jpg）"),
        ])
    _make_grid(
        panels_3, 3, 760, 428,
        "P2.2 (ext_283) v42 Step 9.2 非结构全项修复 · 四态对照总检",
        sub,
        OUT_DIR / "step9_2_4states_compare_sheet.png",
    )

    # 2. CAM_HERO_SHOWCASE 2x2 Natural v3
    hero_panels = []
    for mode, fn, lbl in [
        ("day",   "s92_hero_00018_day.png",       "① 昼（00018）· 全楼自然清透日光"),
        ("dusk",  "s92_hero_00351_dusk.png",      "② 昏（00351）· 柔和橘粉黄昏 + 斑驳树影"),
        ("night", "s92_hero_00319_night_on.png",  "③ 夜亮（00319）· 灰靛暮蓝夜空 + 283纱帘暖光 + 深字Dogs&Cats"),
        ("night", "s92_hero_00320_night_off.png", "④ 夜灭（00320）· 2F熄灯纵深 + 1F/4壁灯常亮"),
    ]:
        raw = Image.open(OUT_DIR / fn).convert("RGB")
        nat = apply_v3_grade(raw, mode)
        nat.save(OUT_DIR / fn.replace(".png", "_nat_v3.png"))
        hero_panels.append((nat, lbl))
    _make_grid(
        hero_panels, 2, 1280, 720,
        "P2.2 (ext_283) v42 Step 9.2 · CAM_HERO_SHOWCASE 四态自然演示版",
        sub,
        OUT_DIR / "step9_2_hero_4states_natural_sheet.png",
    )

    # 3. 1:1 Front Details Audit Sheet (Pet Rack/Pots Day & Night + 283 Sheer 0010 Day & Night + Dry Cleaner/Green Steps Day!)
    d_panels = []
    for mode, fn, lbl in [
        ("day",   "s92_cu_pet_rack_pots_00018_day.png",     "① 昼 · 宠物店1:1（左紫右绿花纹猫窝+6款写实包装+2.5倍3D花盆+脏感树影玻璃+去白灯饼）"),
        ("night", "s92_cu_pet_rack_pots_00319_night_on.png","② 夜亮 · 宠物店1:1（深紫灰Dogs&Cats高可读性+真实脏膜暖光+花盆货架）"),
        ("day",   "s92_cu_283_sheer0010_00018_day.png",     "③ 昼 · 283窗1:1（黄字内贴吃玻璃斜反光+柔纱帘统一0010纵深+做旧红木底沿泛白+柔垂藤）"),
        ("night", "s92_cu_283_sheer0010_00319_night_on.png","④ 夜亮 · 283窗1:1（统一暖金0010内光+柔垂藤+4壁灯）"),
        ("day",   "s92_cu_clean_steps_00018_day.png",       "⑤ 昼 · 干洗店与入口1:1（青碧绿台阶+缩小柔和20%off+暗暖黄S03+左双树与满铺灌木）"),
        ("day",   "s92_verify_00018_day_nat_v3.png",        "⑥ 昼 · 00018机位全貌（核查左一/左二双树、右树框景、满铺灌木与绿台阶）"),
    ]:
        p = OUT_DIR / fn
        im = Image.open(p).convert("RGB")
        if not fn.endswith("_nat_v3.png"):
            im = apply_v3_grade(im, mode)
            im.save(OUT_DIR / fn.replace(".png", "_nat_v3.png"))
        d_panels.append((im, lbl))
    _make_grid(
        d_panels, 2, 1200, 820,
        "P2.2 (ext_283) v42 Step 9.2 · 正面 1:1 全项修复验收图（货架/花盆/绿台阶/干洗店/脏玻璃/283/双树）",
        sub,
        OUT_DIR / "step9_2_front_fixes_audit_sheet.png",
    )


if __name__ == "__main__":
    main()
