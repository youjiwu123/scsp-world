import os
"""Build final 4K60 showcase video + final Cover B + fixed Roadmap + layered photo album:

Outputs in D:\\283_World\\blender\\renders\\v42_video_archive\\04_final_showcase\\ :
  1. cover_B_final_4K.png                  — Final 4K cover: big 「自制拍照功能扩展」 + small 「+ 3D 怪文书制作器（待开发中）」
  2. roadmap_final_4K.png                  — Fixed 4K Roadmap (aligned pills)
  3. seg2_roadmap_callouts_album_4K60.mp4  — Standalone 4K60 middle module (Roadmap -> 4 Feature Callouts -> 9 Layered Photos -> End Card -> 0.8s Black) with bgm_001_calm_piano
  4. 283World_Showcase_4K60_Final.mp4      — Complete ready-to-upload 4K60 master:
        [00:00-00:25] 25s Swimsuit Office Dialogue + Prism Box + bgm_003
        [00:25-00:32] 7.0s Future Roadmap (3 stages) + bgm_001_calm_piano
        [00:32-00:40] 8.0s 4 Feature Callouts (sliding in 1-by-1 cleanly, zero debug text)
        [00:40-01:09] 29.0s 9-Photo Layered Physical Photo Album (offset positions & tilts, previous cards stacked beneath!)
        [01:09-01:12] 2.4s Closing Card + 0.8s Black Pause (BGM fades to silence)
        [01:12-01:16] 3.67s Nichika 24015 Dinosaur Kigurumi Easter Egg (original voice, no subtitles!)
  5. verify_keyframes/*.png                — Keyframe snapshots for mandatory visual verification.
"""
from __future__ import annotations

import math
import subprocess
import time
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

FFMPEG = Path(r"D:\MOZA Pit House\bin\ffmpeg.exe")
PHOTOS_DIR = Path(os.path.expandvars(r"%USERPROFILE%\AppData\LocalLow\DefaultCompany\unity_283\283World_Photos"))
PREV_DIR = Path(r"D:\283_World\blender\renders\v42_video_archive\03_showcase_previews")
DRAMA_DIR = Path(r"D:\283_World\blender\renders\v42_video_archive\02_drama_4k60")
OUT_DIR = Path(r"D:\283_World\blender\renders\v42_video_archive\04_final_showcase")
KEYS_DIR = OUT_DIR / "verify_keyframes"

HEX_FRAME_PNG = Path(r"D:\283_World\unity_283\Assets\_PRISM\GamePack\Resources\UiSprites\PrismHexFrame.png")
BGM_PIANO = Path(r"D:\283_World\unity_283\Assets\_PRISM\GamePack\Resources\BGM\bgm_001_calm_piano.ogg")
FONT_DISPLAY = Path(r"D:\DeepSeek-Workspaces\default-workspace\projects\shinycolors\eventviewer\assets\AlimamaShuHeiTi.ttf")
FONT_NOTO_VF = Path(r"C:\Windows\Fonts\NotoSansSC-VF.ttf")

SEG1_DIALOGUE = DRAMA_DIR / "swimsuit_office_dialogue_25s_4K60_bgm.mp4"
SEG4_EASTER   = DRAMA_DIR / "nichika_pdesk_easter_egg_4K60.mp4"

W, H, FPS = 3840, 2160, 60

# Exact PrismUiTheme palette
C_PANEL_BG   = (250, 253, 255, 240)
C_BORDER     = (186, 217, 245, 232)
C_CYAN       = (30, 175, 242)
C_BLUE       = (21, 146, 224)
C_GOLD       = (242, 142, 28)
C_PINK       = (238, 114, 172)
C_TEXT_MAIN  = (38, 50, 72)
C_TEXT_SUB   = (92, 110, 136)
C_TEXT_MUTED = (132, 148, 170)


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 4 * t * t * t if t < 0.5 else 1 - ((-2 * t + 2) ** 3) / 2


def load_display_font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_DISPLAY), size)


def load_ui_font(size: int, weight: int = 500) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(FONT_NOTO_VF), size)
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


def make_prism_ribbon(w: int, h: int) -> Image.Image:
    stops = [
        (0.00, (20, 163, 245)),
        (0.30, (82, 214, 252)),
        (0.58, (194, 209, 255)),
        (0.84, (250, 166, 209)),
        (1.00, (255, 214, 115)),
    ]
    im = Image.new("RGBA", (w, h))
    px = im.load()
    for x in range(w):
        t = x / max(1, w - 1)
        c = stops[-1][1]
        for i in range(len(stops) - 1):
            t0, c0 = stops[i]
            t1, c1 = stops[i + 1]
            if t0 <= t <= t1:
                u = (t - t0) / max(1e-6, t1 - t0)
                c = tuple(int(c0[k] + (c1[k] - c0[k]) * u) for k in range(3))
                break
        for y in range(h):
            px[x, y] = (c[0], c[1], c[2], 248)
    return im


def load_tinted_hex(size: int, rgb: tuple[int, int, int]) -> Image.Image | None:
    if not HEX_FRAME_PNG.exists():
        return None
    src = Image.open(HEX_FRAME_PNG).convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
    r, g, b = rgb
    out = Image.new("RGBA", src.size)
    sp, dp = src.load(), out.load()
    for y in range(src.height):
        for x in range(src.width):
            sr, sg, sb, sa = sp[x, y]
            lum = (sr * 0.299 + sg * 0.587 + sb * 0.114) / 255.0
            dp[x, y] = (
                int(min(255, r * (0.45 + 0.55 * lum))),
                int(min(255, g * (0.45 + 0.55 * lum))),
                int(min(255, b * (0.45 + 0.55 * lum))),
                sa,
            )
    return out


def draw_frosted_panel(
    canvas: Image.Image,
    x: int, y: int, bw: int, bh: int,
    radius: int = 34,
    blur_bg: bool = True,
    ribbon_h: int = 10,
    shadow_alpha: int = 72,
    fill_rgba: tuple[int, int, int, int] = C_PANEL_BG,
    border_rgba: tuple[int, int, int, int] = C_BORDER,
    border_w: int = 3,
) -> Image.Image:
    out = canvas.copy()
    sh = Image.new("RGBA", (bw + 88, bh + 88), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([40, 50, 40 + bw, 50 + bh], radius=radius, fill=(24, 52, 92, shadow_alpha))
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(20)), (x - 40, y - 38))

    if blur_bg:
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(out.width, x + bw), min(out.height, y + bh)
        crop = out.crop((x0, y0, x1, y1))
        blurred = crop.filter(ImageFilter.GaussianBlur(20))
        mask = Image.new("L", (crop.width, crop.height), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, crop.width - 1, crop.height - 1], radius=radius, fill=255)
        out.paste(blurred, (x0, y0), mask)

    ov = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    ImageDraw.Draw(ov).rounded_rectangle([0, 0, bw - 1, bh - 1], radius=radius, fill=fill_rgba, outline=border_rgba, width=border_w)
    if ribbon_h > 0:
        ov.alpha_composite(make_prism_ribbon(max(10, bw - radius * 2), ribbon_h), (radius, 3))
    out.alpha_composite(ov, (x, y))
    return out


def measure_pill(text: str, font: ImageFont.FreeTypeFont, pad_x: int = 30, pad_y: int = 14, solid_tint: bool = False) -> tuple[int, int]:
    tmp = ImageDraw.Draw(Image.new("RGBA", (16, 16)))
    tb = tmp.textbbox((0, 0), text, font=font)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    dot_w = 0 if solid_tint else 26
    return int(tw + pad_x * 2 + dot_w), int(th + pad_y * 2)


def draw_pill(
    canvas: Image.Image,
    x: int, y: int, text: str, font: ImageFont.FreeTypeFont,
    accent: tuple[int, int, int] = C_CYAN,
    pad_x: int = 30, pad_y: int = 14,
    solid_tint: bool = False,
) -> tuple[Image.Image, int, int]:
    tmp = ImageDraw.Draw(canvas)
    tb = tmp.textbbox((0, 0), text, font=font)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    dot_w = 0 if solid_tint else 26
    pw = int(tw + pad_x * 2 + dot_w)
    ph = int(th + pad_y * 2)
    ov = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    if solid_tint:
        d.rounded_rectangle([0, 0, pw - 1, ph - 1], radius=ph // 2, fill=(*accent, 238), outline=(*accent, 255), width=2)
        d.text((pad_x - tb[0], (ph - th) // 2 - tb[1]), text, font=font, fill=(255, 255, 255, 255))
    else:
        d.rounded_rectangle([0, 0, pw - 1, ph - 1], radius=ph // 2, fill=(255, 255, 255, 246), outline=(186, 217, 245, 228), width=3)
        cx, cy = pad_x + 4, ph // 2
        d.polygon([(cx, cy - 8), (cx + 8, cy), (cx, cy + 8), (cx - 8, cy)], fill=(*accent, 255))
        d.text((pad_x + 26 - tb[0], (ph - th) // 2 - tb[1]), text, font=font, fill=(*C_TEXT_MAIN, 255))
    canvas.alpha_composite(ov, (x, y))
    return canvas, pw, ph


def draw_wrapped_text(
    d: ImageDraw.ImageDraw,
    x: int, y: int, text: str, font: ImageFont.FreeTypeFont,
    max_w: int, line_h: int, fill: tuple[int, int, int, int],
) -> int:
    lines: list[str] = []
    cur = ""
    for ch in text:
        if ch == "\n":
            lines.append(cur)
            cur = ""
            continue
        test = cur + ch
        if d.textlength(test, font=font) <= max_w or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    cy = y
    for ln in lines:
        d.text((x, cy), ln, font=font, fill=fill)
        cy += line_h
    return cy


def build_cover_b_final() -> Path:
    """Final 4K Cover B: BIG 「自制拍照功能扩展」 + smaller 「+ 3D 怪文书制作器（待开发中）」."""
    bg = Image.open(PHOTOS_DIR / "20261129_202504_174_Landscape8K_3ed4bf.png").convert("RGBA").resize((W, H), Image.Resampling.LANCZOS)

    f_eyebrow = load_ui_font(38, weight=700)
    f_title   = load_display_font(132)
    f_sub     = load_display_font(56)
    f_badge   = load_ui_font(34, weight=800)
    f_pill    = load_ui_font(38, weight=600)

    bw, bh = 1660, 610
    bx, by = 104, H - bh - 104

    canvas = draw_frosted_panel(bg, bx, by, bw, bh, radius=44, blur_bg=True, ribbon_h=14, shadow_alpha=100)
    d = ImageDraw.Draw(canvas)

    # Left vertical cyan accent stripe
    d.rounded_rectangle([bx + 44, by + 64, bx + 58, by + bh - 56], radius=7, fill=(*C_CYAN, 255))

    # Eyebrow
    hx = load_tinted_hex(62, C_CYAN)
    if hx:
        canvas.alpha_composite(hx, (bx + 88, by + 56))
    d.text((bx + 168, by + 66), "283 World · 自制 3D 事务所工具", font=f_eyebrow, fill=(*C_BLUE, 255))

    # BIG MAIN TITLE: 「自制拍照功能扩展」
    d.text((bx + 88, by + 148), "自制拍照功能扩展", font=f_title, fill=(*C_TEXT_MAIN, 255))

    # SMALLER SUBTITLE: 「+ 3D 怪文书制作器」 + crisp 「待开发中」 pill
    sub_txt = "+ 3D 怪文书制作器"
    sx0, sy0 = bx + 92, by + 332
    d.text((sx0, sy0), sub_txt, font=f_sub, fill=(*C_BLUE, 255))
    sb = d.textbbox((sx0, sy0), sub_txt, font=f_sub)
    canvas, _, _ = draw_pill(canvas, int(sb[2] + 28), int(sy0 + 4), "待开发中", f_badge, accent=C_GOLD, pad_x=26, pad_y=10, solid_tint=True)

    # Bottom 3 restrained capsules
    px, py = bx + 92, by + 462
    for label, col in [("室内外漫游", C_CYAN), ("换装与动作", C_PINK), ("高分拍照 / 演出测试", C_GOLD)]:
        canvas, pw, _ = draw_pill(canvas, px, py, label, f_pill, accent=col, pad_x=28, pad_y=14)
        px += pw + 22

    # Top-right minimal HUD badge
    badge_w, badge_h = 440, 76
    canvas = draw_frosted_panel(canvas, W - badge_w - 92, 74, badge_w, badge_h, radius=38, blur_bg=True, ribbon_h=0, shadow_alpha=52, fill_rgba=(255, 255, 255, 228))
    d3 = ImageDraw.Draw(canvas)
    hx_sm = load_tinted_hex(42, C_CYAN)
    if hx_sm:
        canvas.alpha_composite(hx_sm, (W - badge_w - 64, 91))
    d3.text((W - badge_w - 8, 92), "实机预览 · 4K 60fps", font=load_ui_font(34, weight=700), fill=(*C_TEXT_MAIN, 255))

    out = OUT_DIR / "cover_B_final_4K.png"
    canvas.convert("RGB").save(out, optimize=True)
    print(f"Saved {out}")
    return out


def build_roadmap_final() -> Image.Image:
    """Fixed 4K Roadmap slide with pixel-perfect right-aligned status pills."""
    bg_raw = Image.open(PHOTOS_DIR / "20261129_202326_857_Landscape8K_d34ae3.png").convert("RGBA").resize((W, H), Image.Resampling.LANCZOS)
    bg_blur = bg_raw.resize((W // 4, H // 4), Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(14)).resize((W, H), Image.Resampling.BILINEAR)
    canvas = Image.alpha_composite(bg_blur, Image.new("RGBA", (W, H), (244, 249, 255, 132)))

    bw, bh = 3260, 1660
    bx, by = (W - bw) // 2, (H - bh) // 2
    canvas = draw_frosted_panel(canvas, bx, by, bw, bh, radius=48, blur_bg=False, ribbon_h=14, shadow_alpha=90, fill_rgba=(250, 253, 255, 238))
    d = ImageDraw.Draw(canvas)

    hx = load_tinted_hex(88, C_CYAN)
    if hx:
        canvas.alpha_composite(hx, (bx + 110, by + 92))
    d.text((bx + 224, by + 84), "283 World · 后续开发计划", font=load_display_font(92), fill=(*C_TEXT_MAIN, 255))
    d.text((bx + 228, by + 200), "在展示当前功能与实拍照片之前，简要说明一下接下来的场景与玩法规划", font=load_ui_font(42, weight=500), fill=(*C_TEXT_SUB, 255))
    d.line([(bx + 110, by + 286), (bx + bw - 110, by + 286)], fill=(195, 222, 245, 220), width=3)

    steps = [
        (
            "01", "当前重点", "进行中", C_CYAN,
            "283 事务所大楼\n及附近街区",
            "打通可互动的 283 事务所大楼与周边街区，持续完善换装、动作、高分拍照扩展与 3D 怪文书制作器基础功能。",
            ["室内外可互动建筑", "自制拍照功能扩展", "3D 怪文书制作器（待开发中）"],
        ),
        (
            "02", "下一阶段", "中型地图", C_GOLD,
            "圣迹樱丘\n片区中型地图",
            "以「圣迹樱丘站附近河堤 — 合宿寮 — 山顶瞭望台」为基点，串联代表性地标，构建可自由走动的中型地图。",
            ["圣迹樱丘站附近河堤", "283 合宿寮片区", "山顶瞭望台与沿途街景"],
        ),
        (
            "03", "远期构想", "玩法探索", C_PINK,
            "演出、培育与\n日常互动玩法",
            "在场景与角色动作框架稳定后，后续可能逐步加入演出、培育、好感度、电话与日常互动等玩法内容。",
            ["演出 / 剧情编排", "培育 & 好感度系统", "电话与日常互动"],
        ),
    ]

    gap = 92
    cw = (bw - 220 - gap * 2) // 3
    ch = 1100
    cy0 = by + 350

    f_step = load_ui_font(34, weight=800)
    f_tag  = load_ui_font(32, weight=700)
    f_ctit = load_display_font(66)
    f_cdes = load_ui_font(40, weight=500)
    f_chip = load_ui_font(34, weight=600)

    for idx, (num, phase, badge, col, title, desc, bullets) in enumerate(steps):
        cx = bx + 110 + idx * (cw + gap)
        border_c = (*col, 210) if idx == 0 else (196, 222, 245, 220)
        bg_c = (255, 255, 255, 250) if idx == 0 else (246, 250, 255, 244)
        canvas = draw_frosted_panel(canvas, cx, cy0, cw, ch, radius=36, blur_bg=False, ribbon_h=0, shadow_alpha=46, fill_rgba=bg_c, border_rgba=border_c, border_w=4 if idx == 0 else 3)
        cd = ImageDraw.Draw(canvas)

        cd.rounded_rectangle([cx + 42, cy0 + 28, cx + 190, cy0 + 38], radius=5, fill=(*col, 255))
        hx_c = load_tinted_hex(72, col)
        if hx_c:
            canvas.alpha_composite(hx_c, (cx + 46, cy0 + 66))
        nb = cd.textbbox((0, 0), num, font=f_step)
        cd.text((cx + 46 + (72 - (nb[2] - nb[0])) // 2 - nb[0], cy0 + 66 + (72 - (nb[3] - nb[1])) // 2 - nb[1]), num, font=f_step, fill=(255, 255, 255, 255))
        cd.text((cx + 138, cy0 + 78), phase, font=load_ui_font(42, weight=700), fill=(*col, 255))

        # Exact right-aligned status pill using measure_pill!
        is_solid = (idx == 0)
        bpw, _ = measure_pill(badge, f_tag, pad_x=24, pad_y=10, solid_tint=is_solid)
        canvas, _, _ = draw_pill(canvas, cx + cw - bpw - 46, cy0 + 70, badge, f_tag, accent=col, pad_x=24, pad_y=10, solid_tint=is_solid)
        cd = ImageDraw.Draw(canvas)

        draw_wrapped_text(cd, cx + 52, cy0 + 186, title, f_ctit, cw - 104, 86, (*C_TEXT_MAIN, 255))
        draw_wrapped_text(cd, cx + 52, cy0 + 394, desc, f_cdes, cw - 104, 62, (*C_TEXT_SUB, 255))
        cd.line([(cx + 52, cy0 + 720), (cx + cw - 52, cy0 + 720)], fill=(212, 230, 246, 210), width=2)

        by_b = cy0 + 762
        for bl in bullets:
            cd.polygon([(cx + 66, by_b + 16), (cx + 76, by_b + 26), (cx + 66, by_b + 36), (cx + 56, by_b + 26)], fill=(*col, 255))
            cd.text((cx + 96, by_b + 2), bl, font=f_chip, fill=(*C_TEXT_MAIN, 255))
            by_b += 92

        if idx < 2:
            ax = cx + cw + gap // 2
            ay = cy0 + ch // 2
            cd.line([(ax - 14, ay - 26), (ax + 12, ay), (ax - 14, ay + 26)], fill=(*C_CYAN, 215), width=9, joint="curve")

    d_end = ImageDraw.Draw(canvas)
    note = "※ 以上为个人同人自制项目的阶段性构想，具体内容随实机开发进度逐步推进"
    f_ft = load_ui_font(34, weight=500)
    nb = d_end.textbbox((0, 0), note, font=f_ft)
    d_end.text(((W - (nb[2] - nb[0])) // 2, by + bh - 118), note, font=f_ft, fill=(*C_TEXT_MUTED, 255))

    rgb = canvas.convert("RGB")
    out = OUT_DIR / "roadmap_final_4K.png"
    rgb.save(out, optimize=True)
    print(f"Saved {out}")
    return rgb


def make_callout_card_rgba(num: str, title: str, desc: str, col: tuple[int, int, int]) -> Image.Image:
    """Standalone RGBA game-styled feature callout card with soft shadow for smooth slide-in animation."""
    bw, bh = 1080, 224
    pad = 44
    ov = Image.new("RGBA", (bw + pad * 2, bh + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", ov.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([pad, pad + 12, pad + bw, pad + bh + 12], radius=32, fill=(24, 52, 92, 76))
    ov.alpha_composite(sh.filter(ImageFilter.GaussianBlur(18)), (0, 0))

    d = ImageDraw.Draw(ov)
    d.rounded_rectangle([pad, pad, pad + bw - 1, pad + bh - 1], radius=32, fill=(250, 253, 255, 242), outline=C_BORDER, width=3)
    ov.alpha_composite(make_prism_ribbon(bw - 64, 9), (pad + 32, pad + 3))
    d.rounded_rectangle([pad + 30, pad + 38, pad + 42, pad + bh - 34], radius=6, fill=(*col, 255))

    hx = load_tinted_hex(70, col)
    if hx:
        ov.alpha_composite(hx, (pad + 68, pad + 38))
    f_num = load_ui_font(28, weight=800)
    nb = d.textbbox((0, 0), num, font=f_num)
    d.text((pad + 68 + (70 - (nb[2] - nb[0])) // 2 - nb[0], pad + 38 + (70 - (nb[3] - nb[1])) // 2 - nb[1]), num, font=f_num, fill=(255, 255, 255, 255))
    d.text((pad + 158, pad + 40), title, font=load_display_font(56), fill=(*C_TEXT_MAIN, 255))
    d.text((pad + 68, pad + 130), desc, font=load_ui_font(38, weight=500), fill=(*C_TEXT_SUB, 255))
    return ov


def load_curated_photo(path: Path, crop_bottom_pct: float = 0.0, brightness: float = 1.0) -> Image.Image:
    im = Image.open(path).convert("RGB")
    if crop_bottom_pct > 0.0:
        sw, sh = im.size
        nh = int(round(sh * (1.0 - crop_bottom_pct)))
        nw = int(round(nh * 16.0 / 9.0))
        x0 = (sw - nw) // 2
        im = im.crop((x0, 0, x0 + nw, nh))
    if abs(brightness - 1.0) > 1e-3:
        im = ImageEnhance.Brightness(im).enhance(brightness)
        im = ImageEnhance.Contrast(im).enhance(1.05)
    return im


def make_framed_photo_card(
    photo_rgb: Image.Image,
    caption: str,
    idx_str: str,
    accent: tuple[int, int, int],
    width_frac: float,
    angle_deg: float,
    recess_veil: float = 0.0,
) -> Image.Image:
    """Create a tilted white-framed instant photo card (RGBA with soft drop shadow)."""
    inner_w = int(round(W * width_frac))
    inner_h = int(round(inner_w * 9.0 / 16.0))
    pad_s = int(round(inner_w * 0.0155))
    pad_t = pad_s
    pad_b = int(round(pad_s * 2.9))
    card_w = inner_w + pad_s * 2
    card_h = inner_h + pad_t + pad_b

    card = Image.new("RGBA", (card_w, card_h), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    cd.rounded_rectangle([0, 0, card_w - 1, card_h - 1], radius=22, fill=(252, 253, 255, 255), outline=(214, 228, 244, 255), width=3)
    card.alpha_composite(make_prism_ribbon(max(120, int(inner_w * 0.13)), 7), (pad_s, max(8, pad_t // 3)))

    inner = photo_rgb.resize((inner_w, inner_h), Image.Resampling.LANCZOS).convert("RGBA")
    card.paste(inner, (pad_s, pad_t))
    cd.rectangle([pad_s, pad_t, pad_s + inner_w - 1, pad_t + inner_h - 1], outline=(206, 220, 236, 190), width=2)

    # Bottom white lip Chinese stamp + index
    hx_sz = max(34, int(pad_b * 0.38))
    hx = load_tinted_hex(hx_sz, accent)
    lip_y = pad_t + inner_h + (pad_b - hx_sz) // 2
    if hx:
        card.alpha_composite(hx, (pad_s, lip_y))
    f_cap = load_display_font(max(32, int(pad_b * 0.36)))
    f_meta = load_ui_font(max(26, int(pad_b * 0.28)), weight=500)
    cd.text((pad_s + hx_sz + 18, lip_y - 2), caption, font=f_cap, fill=(*C_TEXT_MAIN, 255))
    mb = cd.textbbox((0, 0), idx_str, font=f_meta)
    cd.text((card_w - pad_s - (mb[2] - mb[0]), lip_y + 4), idx_str, font=f_meta, fill=(*C_TEXT_SUB, 255))

    if recess_veil > 0.01:
        veil = Image.new("RGBA", (card_w, card_h), (242, 247, 253, int(round(255 * recess_veil))))
        card = Image.alpha_composite(card, veil)

    # Rotate with shadow padding
    pad_rot = 150
    holder = Image.new("RGBA", (card_w + pad_rot * 2, card_h + pad_rot * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", holder.size, (0, 0, 0, 0))
    sh_alpha = 62 if recess_veil > 0 else 92
    ImageDraw.Draw(sh).rounded_rectangle(
        [pad_rot, pad_rot + 26, pad_rot + card_w, pad_rot + card_h + 26],
        radius=24, fill=(20, 42, 76, sh_alpha),
    )
    holder.alpha_composite(sh.filter(ImageFilter.GaussianBlur(28)), (0, 0))
    holder.alpha_composite(card, (pad_rot, pad_rot))
    rotated = holder.rotate(angle_deg, resample=Image.Resampling.BICUBIC, expand=True)
    # Trim excess fully-transparent border so pasting is super fast!
    bbox = rotated.getbbox()
    if bbox:
        rotated = rotated.crop(bbox)
    return rotated


def make_ambient_bg(photo_rgb: Image.Image, night: bool = False) -> Image.Image:
    small = photo_rgb.resize((W // 6, H // 6), Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(18))
    bg = small.resize((W, H), Image.Resampling.BILINEAR).convert("RGBA")
    tint = (224, 234, 250, 96) if night else (246, 250, 255, 118)
    return Image.alpha_composite(bg, Image.new("RGBA", (W, H), tint)).convert("RGB")


def paste_rgba_centered(base_rgb: Image.Image, ov_rgba: Image.Image, cx: int, cy: int, alpha_mul: float = 1.0) -> None:
    if alpha_mul <= 0.01:
        return
    if alpha_mul < 0.995:
        r, g, b, a = ov_rgba.split()
        a = a.point(lambda v: int(v * alpha_mul))
        ov = Image.merge("RGBA", (r, g, b, a))
    else:
        ov = ov_rgba
    x = int(round(cx - ov.width / 2))
    y = int(round(cy - ov.height / 2))
    base_rgb.paste(ov, (x, y), ov)


def build_endcard_4k() -> Image.Image:
    bg_raw = Image.open(PHOTOS_DIR / "20261129_204200_222_Landscape_e66ca8.png").convert("RGB")
    bg = make_ambient_bg(bg_raw, night=True).convert("RGBA")
    bw, bh = 1480, 380
    bx, by = (W - bw) // 2, (H - bh) // 2
    canvas = draw_frosted_panel(bg, bx, by, bw, bh, radius=44, blur_bg=False, ribbon_h=12, shadow_alpha=90, fill_rgba=(250, 253, 255, 238))
    d = ImageDraw.Draw(canvas)
    hx = load_tinted_hex(78, C_CYAN)
    t1 = "开发中测试版 · 感谢观看"
    f1 = load_display_font(78)
    b1 = d.textbbox((0, 0), t1, font=f1)
    w1 = b1[2] - b1[0]
    start_x = (W - (w1 + 98)) // 2
    if hx:
        canvas.alpha_composite(hx, (start_x, by + 108))
    d.text((start_x + 98, by + 102), t1, font=f1, fill=(*C_TEXT_MAIN, 255))

    t2 = "283 World · 自制拍照功能扩展 & 3D 怪文书制作器（待开发中）"
    f2 = load_ui_font(38, weight=500)
    b2 = d.textbbox((0, 0), t2, font=f2)
    d.text(((W - (b2[2] - b2[0])) // 2, by + 236), t2, font=f2, fill=(*C_TEXT_SUB, 255))
    return canvas.convert("RGB")


def render_middle_segment_4k60(roadmap_img: Image.Image) -> Path:
    """Render Seg2 (Roadmap -> 4 Feature Callouts -> 9 Layered Photos -> EndCard -> 0.8s Black)
    at native 3840x2160 @ 60fps with bgm_001_calm_piano.ogg."""
    t0_all = time.time()
    mid_mp4 = OUT_DIR / "seg2_roadmap_callouts_album_4K60.mp4"
    log_path = OUT_DIR / "seg2_ffmpeg.log"

    # Pre-load Feature Callouts backdrop (8K crisp office Fuyuko) + 4 cards
    callout_bg = Image.open(PHOTOS_DIR / "20261129_202304_388_Landscape8K_bf4c51.png").convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    callout_specs = [
        ("01", "场景漫游",   "客厅、走廊、天台与楼下可自由走动",     C_CYAN, 104,          150, -1),
        ("02", "时间与光影", "支持白昼、黄昏、夜景切换与对应 BGM",   C_GOLD, 104,          420, -1),
        ("03", "外观搭配",   "可切换角色、服装、发型与配饰",         C_PINK, W - 1168 - 60, 150, +1),
        ("04", "拍照模式",   "支持动作、表情、视线调整与高清截图",   C_BLUE, W - 1168 - 60, 420, +1),
    ]
    callout_cards = [
        (make_callout_card_rgba(num, tit, desc, col), tx + 584, ty + 156, side)
        for num, tit, desc, col, tx, ty, side in callout_specs
    ]

    # Pre-load all 9 curated photos + layered desk layout (varied X/Y/angles for genuine physical photo stack depth!)
    photo_plan = [
        # (path, caption, accent, night, crop_bot, bright, cx_off, cy_off, angle, width_frac, enter_dx, enter_dy, hold_sec)
        (PHOTOS_DIR / "20261129_202504_174_Landscape8K_3ed4bf.png", "事务所 · 黄昏",       C_GOLD, False, 0.00, 1.00, -135, -36, -2.6, 0.68, -280,  110, 3.1),
        (PHOTOS_DIR / "20261129_214825_352_Landscape_0f7f8b.png",   "事务所 · 黄昏",       C_PINK, False, 0.00, 1.00,  145,  32,  2.3, 0.68,  280,  110, 2.8),
        (PREV_DIR   / "tenka_223929_cropped_16x9.png",              "事务所 · 黄昏",       C_GOLD, False, 0.00, 1.00,  -95,  46, -1.8, 0.69, -240,  140, 3.0),
        (PHOTOS_DIR / "20261129_202304_388_Landscape8K_bf4c51.png", "事务所 · 客厅",       C_CYAN, False, 0.00, 1.00,  125, -42,  2.6, 0.68,  260, -100, 2.7),
        (PHOTOS_DIR / "20261129_202326_857_Landscape8K_d34ae3.png", "制作人座位 · 黄昏",   C_GOLD, False, 0.00, 1.00, -120,  22, -2.2, 0.68, -260,  100, 2.8),
        (PHOTOS_DIR / "20261129_223819_942_Landscape_ac29a8.png",   "天台 · 晚霞",         C_GOLD, False, 0.06, 1.00, -145, -32, -2.4, 0.68, -280,   90, 3.0),
        (PHOTOS_DIR / "20261129_223643_567_Landscape_3887d7.png",   "天台 · 星空",         C_BLUE, True,  0.00, 1.22,  155,  34,  2.1, 0.68,  280,   90, 3.0),
        (PHOTOS_DIR / "20261129_203654_379_Landscape_24f30c.png",   "制作人座位 · 深夜",   C_BLUE, True,  0.00, 1.06, -110,  28, -2.0, 0.68, -250,  110, 2.7),
        (PHOTOS_DIR / "20261129_204200_222_Landscape_e66ca8.png",   "外走廊 · 夜景",       C_CYAN, True,  0.00, 1.02,    0,  -4, -0.7, 0.74,    0,  190, 4.0),
    ]

    print("Pre-rendering 9 layered photo cards (active + recessed stack tiers)...", flush=True)
    album_items = []
    for i, (p, cap, acc, is_night, cb, br, dx, dy, ang, wf, edx, edy, hsec) in enumerate(photo_plan):
        raw = load_curated_photo(p, crop_bottom_pct=cb, brightness=br)
        idx_str = f"283 World 实机拍照 · {i + 1:02d} / {len(photo_plan):02d}"
        card_top  = make_framed_photo_card(raw, cap, idx_str, acc, wf,        ang, recess_veil=0.00)
        card_mid  = make_framed_photo_card(raw, cap, idx_str, acc, wf * 0.94, ang, recess_veil=0.14)
        card_deep = make_framed_photo_card(raw, cap, idx_str, acc, wf * 0.89, ang, recess_veil=0.28)
        amb = make_ambient_bg(raw, night=is_night)
        album_items.append({
            "top": card_top, "mid": card_mid, "deep": card_deep, "amb": amb,
            "cx": W // 2 + dx, "cy": H // 2 + dy,
            "edx": edx, "edy": edy, "frames": int(round(hsec * FPS)),
        })

    endcard_img = build_endcard_4k()
    black_img = Image.new("RGB", (W, H), (0, 0, 0))

    # Timeline durations (frames @ 60fps)
    f_roadmap  = int(7.0 * FPS)   # 420f
    f_callouts = int(8.0 * FPS)   # 480f
    f_album    = sum(it["frames"] for it in album_items)  # ~1626f (27.1s)
    f_endcard  = int(2.4 * FPS)   # 144f
    f_black    = int(0.8 * FPS)   # 48f
    total_f    = f_roadmap + f_callouts + f_album + f_endcard + f_black
    total_sec  = total_f / FPS
    audio_fade_out_st = max(1.0, (total_f - f_black - int(1.6 * FPS)) / FPS)
    print(f"Middle segment total: {total_f} frames ({total_sec:.2f}s) [roadmap={f_roadmap}, callouts={f_callouts}, album={f_album}, end={f_endcard}, black={f_black}]", flush=True)

    cmd = [
        str(FFMPEG), "-y", "-loglevel", "warning",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-stream_loop", "-1", "-t", f"{total_sec:.3f}", "-i", str(BGM_PIANO),
        "-filter_complex",
        f"[1:a]atrim=0:{total_sec - 0.75:.3f},asetpts=PTS-STARTPTS,volume=0.30,afade=t=in:st=0:d=0.6,afade=t=out:st={audio_fade_out_st:.2f}:d=1.6,apad=whole_dur={total_sec:.3f}[a]",
        "-map", "0:v", "-map", "[a]",
        "-c:v", "h264_mf", "-b:v", "45M", "-maxrate", "65M", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
        "-t", f"{total_sec:.3f}", "-movflags", "+faststart",
        str(mid_mp4),
    ]

    # Pre-cache static frame bytes where frames repeat cleanly!
    with open(log_path, "wb") as log_f:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=log_f)
        assert proc.stdin is not None
        black_bytes = black_img.tobytes()

        # --- PART A: Roadmap (7.0s = 420f, smooth fade-in 0.5s, crisp hold, smooth crossfade 0.5s into Callouts) ---
        rm_bytes = roadmap_img.tobytes()
        for f in range(f_roadmap):
            if f < 30:
                a = ease_out_cubic(f / 30.0)
                frame = Image.blend(black_img, roadmap_img, a)
                proc.stdin.write(frame.tobytes())
            elif f >= f_roadmap - 30:
                a = ease_in_out_cubic((f - (f_roadmap - 30)) / 30.0)
                frame = Image.blend(roadmap_img, callout_bg, a)
                proc.stdin.write(frame.tobytes())
            else:
                if f == 120:
                    roadmap_img.save(KEYS_DIR / "key_01_roadmap.png", optimize=True)
                proc.stdin.write(rm_bytes)

        # --- PART B: 4 Feature Callouts sliding in 1-by-1 cleanly (8.0s = 480f) ---
        # Card 0 enters f=18, Card 1 f=114, Card 2 f=210, Card 3 f=306; hold all 4 until f=444, fade out f=444..480
        enter_frames = [18, 114, 210, 306]
        last_static_call_bytes: bytes | None = None
        for f in range(f_callouts):
            # Check if any card is actively animating this frame
            animating = (f >= f_callouts - 36) or any(ef <= f <= ef + 26 for ef in enter_frames)
            if animating or last_static_call_bytes is None:
                frame = callout_bg.copy()
                for idx_c, (card_rgba, cx, cy, side) in enumerate(callout_cards):
                    ef = enter_frames[idx_c]
                    if f < ef:
                        continue
                    u = ease_out_cubic(min(1.0, (f - ef) / 26.0))
                    ox = int(round((1.0 - u) * side * 180))
                    paste_rgba_centered(frame, card_rgba, cx + ox, cy, alpha_mul=u)
                if f >= f_callouts - 36:
                    u_out = ease_in_out_cubic((f - (f_callouts - 36)) / 36.0)
                    frame = Image.blend(frame, album_items[0]["amb"], u_out)
                if f == 332:
                    frame.save(KEYS_DIR / "key_02_callouts.png", optimize=True)
                b = frame.tobytes()
                last_static_call_bytes = b
                proc.stdin.write(b)
            else:
                proc.stdin.write(last_static_call_bytes)

        # --- PART C: 9-Photo Layered Physical Photo Album (stacked cards underneath for 3D depth!) ---
        # Build flat static base for each photo's hold phase so hold frames stream at memory-copy speed!
        for idx, it in enumerate(album_items):
            n_f = it["frames"]
            enter_f = 34  # 0.57s smooth drop-onto-desk slide!
            prev_amb = album_items[idx - 1]["amb"] if idx > 0 else it["amb"]

            # Pre-build the resting stacked background (cards idx-2 and idx-1 resting on desk!)
            def compose_stack_frame(local_f: int) -> Image.Image:
                u = ease_out_cubic(min(1.0, local_f / float(enter_f)))
                bg_f = Image.blend(prev_amb, it["amb"], u) if (idx > 0 and local_f < enter_f) else it["amb"].copy()

                # Draw deeper recessed cards underneath (depth 2 and depth 1) for authentic tactile stack!
                if idx >= 3 and local_f < enter_f:
                    # Gently fade out card idx-3 as the new card lands
                    old3 = album_items[idx - 3]
                    paste_rgba_centered(bg_f, old3["deep"], old3["cx"], old3["cy"], alpha_mul=1.0 - u)
                if idx >= 2:
                    old2 = album_items[idx - 2]
                    paste_rgba_centered(bg_f, old2["deep"], old2["cx"], old2["cy"], alpha_mul=1.0)
                if idx >= 1:
                    old1 = album_items[idx - 1]
                    paste_rgba_centered(bg_f, old1["mid"], old1["cx"], old1["cy"], alpha_mul=1.0)

                # Draw current active top photo card sliding & settling cleanly onto the pile!
                cur_x = int(round(it["cx"] + (1.0 - u) * it["edx"]))
                cur_y = int(round(it["cy"] + (1.0 - u) * it["edy"]))
                paste_rgba_centered(bg_f, it["top"], cur_x, cur_y, alpha_mul=min(1.0, u * 1.35))
                return bg_f

            hold_bytes: bytes | None = None
            for lf in range(n_f):
                is_last_fade = (idx == len(album_items) - 1) and (lf >= n_f - 36)
                if lf <= enter_f:
                    fr = compose_stack_frame(lf)
                    b = fr.tobytes()
                    if lf == enter_f:
                        hold_bytes = b
                        if idx in (0, 2, 6, 8):
                            fr.save(KEYS_DIR / f"key_03_album_{idx + 1:02d}.png", optimize=True)
                    proc.stdin.write(b)
                elif is_last_fade:
                    u_end = ease_in_out_cubic((lf - (n_f - 36)) / 36.0)
                    fr_last = compose_stack_frame(enter_f)
                    fr = Image.blend(fr_last, endcard_img, u_end)
                    proc.stdin.write(fr.tobytes())
                else:
                    assert hold_bytes is not None
                    proc.stdin.write(hold_bytes)
            print(f"  Album card {idx + 1}/9 encoded", flush=True)

        # --- PART D: Closing Card (2.4s = 144f) + 0.8s Black Silence Pause (48f) ---
        end_bytes = endcard_img.tobytes()
        endcard_img.save(KEYS_DIR / "key_04_endcard.png", optimize=True)
        for f in range(f_endcard):
            if f >= f_endcard - 36:
                u_blk = ease_in_out_cubic((f - (f_endcard - 36)) / 36.0)
                proc.stdin.write(Image.blend(endcard_img, black_img, u_blk).tobytes())
            else:
                proc.stdin.write(end_bytes)

        for _ in range(f_black):
            proc.stdin.write(black_bytes)

        proc.stdin.close()
        rc = proc.wait()

    if rc != 0:
        err = log_path.read_text(encoding="utf-8", errors="replace") if log_path.exists() else ""
        raise RuntimeError(f"seg2 ffmpeg failed rc={rc}: {err[-1500:]}")
    print(f"Wrote {mid_mp4} ({mid_mp4.stat().st_size / 1024 / 1024:.2f} MB) in {time.time() - t0_all:.1f}s", flush=True)
    return mid_mp4


def stitch_final_4k60(mid_mp4: Path) -> Path:
    """Seamlessly stitch Seg1 (25s Dialogue+BGM) + Seg2 (Roadmap+Callouts+9 Layered Photos+Pause) + Seg4 (Nichika Easter Egg)
    into one rock-solid 4K60 stereo-AAC MP4 with zero audio-rate or PTS discontinuity."""
    final_mp4 = OUT_DIR / "283World_Showcase_4K60_Final.mp4"
    log_path = OUT_DIR / "stitch_final_ffmpeg.log"
    t0 = time.time()

    cmd = [
        str(FFMPEG), "-y", "-loglevel", "warning",
        "-i", str(SEG1_DIALOGUE),
        "-i", str(mid_mp4),
        "-i", str(SEG4_EASTER),
        "-filter_complex",
        "[0:v]fps=60,scale=3840:2160,setsar=1,format=yuv420p[v0];"
        "[1:v]fps=60,scale=3840:2160,setsar=1,format=yuv420p[v1];"
        "[2:v]fps=60,scale=3840:2160,setsar=1,format=yuv420p[v2];"
        "[0:a]aformat=sample_rates=48000:channel_layouts=stereo[a0];"
        "[1:a]aformat=sample_rates=48000:channel_layouts=stereo[a1];"
        "[2:a]aformat=sample_rates=48000:channel_layouts=stereo[a2];"
        "[v0][a0][v1][a1][v2][a2]concat=n=3:v=1:a=1[v][a]",
        "-map", "[v]", "-map", "[a]",
        "-c:v", "h264_mf", "-b:v", "45M", "-maxrate", "65M", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
        "-movflags", "+faststart",
        str(final_mp4),
    ]
    with open(log_path, "wb") as lf:
        rc = subprocess.call(cmd, stderr=lf)
    if rc != 0:
        err = log_path.read_text(encoding="utf-8", errors="replace") if log_path.exists() else ""
        raise RuntimeError(f"Final concat failed rc={rc}: {err[-1500:]}")
    print(f"Wrote {final_mp4} ({final_mp4.stat().st_size / 1024 / 1024:.2f} MB) in {time.time() - t0:.1f}s", flush=True)
    return final_mp4


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    KEYS_DIR.mkdir(parents=True, exist_ok=True)
    build_cover_b_final()
    roadmap_img = build_roadmap_final()
    mid_mp4 = render_middle_segment_4k60(roadmap_img)
    stitch_final_4k60(mid_mp4)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
