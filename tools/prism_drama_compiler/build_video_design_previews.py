import os
"""Generate 4K game-styled visual design previews (v2 — upgraded ACG game typography:
AlimamaShuHeiTi display titles + NotoSansSC Medium/Bold UI copy, exact SCSP pearl-crystal PrismUiTheme):
1. cover_B_v2_4K.png          — 4K Cover using Photo B (202504 dusk office) highlighting
                                「3D 怪文书制作器（待开发）+ 自制拍照功能扩展」.
2. preview_roadmap_4K.png     — 4K Pre-menu Roadmap / Future Plan slide:
                                01 283 事务所大楼及附近街区 -> 02 圣迹樱丘站河堤-合宿寮-山顶瞭望台中型地图
                                -> 03 演出 / 培育 / 好感度 / 电话 / 互动玩法.
3. preview_ui_callouts_v2_4K.png — 4K UI feature callouts + transition card in upgraded game font.
4. preview_photo_card_v2_4K.png  — 4K single framed photo card enter/exit style in upgraded game font.
"""
from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

PHOTOS_DIR = Path(os.path.expandvars(r"%USERPROFILE%\AppData\LocalLow\DefaultCompany\unity_283\283World_Photos"))
HEX_FRAME_PNG = Path(r"D:\283_World\unity_283\Assets\_PRISM\GamePack\Resources\UiSprites\PrismHexFrame.png")
OUT_DIR = Path(r"D:\283_World\blender\renders\v42_video_archive\03_showcase_previews")

FONT_DISPLAY = Path(r"D:\DeepSeek-Workspaces\default-workspace\projects\shinycolors\eventviewer\assets\AlimamaShuHeiTi.ttf")
FONT_NOTO_VF = Path(r"C:\Windows\Fonts\NotoSansSC-VF.ttf")

W, H = 3840, 2160

# Exact PrismUiTheme.cs palette
C_PANEL_BG   = (250, 253, 255, 240)
C_BORDER     = (186, 217, 245, 232)
C_CYAN       = (30, 175, 242)   # #1EAFF2
C_BLUE       = (21, 146, 224)   # #1592E0
C_GOLD       = (242, 142, 28)   # #F28E1C
C_PINK       = (238, 114, 172)  # #EE72AC
C_TEXT_MAIN  = (38, 50, 72)     # #263248
C_TEXT_SUB   = (92, 110, 136)   # #5C6E88
C_TEXT_MUTED = (132, 148, 170)


def load_display_font(size: int) -> ImageFont.FreeTypeFont:
    if FONT_DISPLAY.exists():
        return ImageFont.truetype(str(FONT_DISPLAY), size)
    return load_ui_font(size, weight=800)


def load_ui_font(size: int, weight: int = 500) -> ImageFont.FreeTypeFont:
    if FONT_NOTO_VF.exists():
        f = ImageFont.truetype(str(FONT_NOTO_VF), size)
        try:
            f.set_variation_by_axes([weight])
        except Exception:
            pass
        return f
    return ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc" if weight >= 650 else r"C:\Windows\Fonts\msyh.ttc", size)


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

    # Soft drop shadow
    sh = Image.new("RGBA", (bw + 88, bh + 88), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([40, 50, 40 + bw, 50 + bh], radius=radius, fill=(24, 52, 92, shadow_alpha))
    sh = sh.filter(ImageFilter.GaussianBlur(20))
    out.alpha_composite(sh, (x - 40, y - 38))

    # Frosted backdrop blur
    if blur_bg:
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(out.width, x + bw), min(out.height, y + bh)
        crop = out.crop((x0, y0, x1, y1))
        blurred = crop.filter(ImageFilter.GaussianBlur(20))
        mask = Image.new("L", (crop.width, crop.height), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, crop.width - 1, crop.height - 1], radius=radius, fill=255)
        out.paste(blurred, (x0, y0), mask)

    # Translucent pearl fill + crisp border
    ov = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=radius, fill=fill_rgba, outline=border_rgba, width=border_w)

    if ribbon_h > 0:
        rib = make_prism_ribbon(max(10, bw - radius * 2), ribbon_h)
        ov.alpha_composite(rib, (radius, 3))

    out.alpha_composite(ov, (x, y))
    return out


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
        fill = (*accent, 235)
        outline = (*accent, 255)
        txt_col = (255, 255, 255, 255)
        d.rounded_rectangle([0, 0, pw - 1, ph - 1], radius=ph // 2, fill=fill, outline=outline, width=2)
        d.text((pad_x - tb[0], (ph - th) // 2 - tb[1]), text, font=font, fill=txt_col)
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


def build_cover_b_v2() -> Path:
    bg = Image.open(PHOTOS_DIR / "20261129_202504_174_Landscape8K_3ed4bf.png").convert("RGBA").resize((W, H), Image.Resampling.LANCZOS)

    f_eyebrow = load_ui_font(38, weight=700)
    f_title   = load_display_font(124)
    f_sub     = load_display_font(68)
    f_badge   = load_ui_font(38, weight=800)
    f_pill    = load_ui_font(38, weight=600)

    # Card on bottom-left (leaves rose basket, golden 283 window, and Fuyuko on right sofa 100% unobstructed!)
    bw, bh = 1660, 610
    bx, by = 104, H - bh - 104

    canvas = draw_frosted_panel(bg, bx, by, bw, bh, radius=44, blur_bg=True, ribbon_h=14, shadow_alpha=100)
    d = ImageDraw.Draw(canvas)

    # Left vertical cyan accent bar
    d.rounded_rectangle([bx + 44, by + 64, bx + 58, by + bh - 56], radius=7, fill=(*C_CYAN, 255))

    # Eyebrow: Hex emblem + 283 World label
    hx = load_tinted_hex(62, C_CYAN)
    if hx:
        canvas.alpha_composite(hx, (bx + 88, by + 56))
    d.text((bx + 168, by + 66), "283 World · 自制 3D 事务所工具", font=f_eyebrow, fill=(*C_BLUE, 255))

    # Main Title: 「3D 怪文书制作器」 + crisp 「待开发」 pill
    t_main = "3D 怪文书制作器"
    tx0, ty0 = bx + 88, by + 150
    # Subtle soft white glow behind display title for extra punch
    d.text((tx0, ty0), t_main, font=f_title, fill=(*C_TEXT_MAIN, 255))
    tb = d.textbbox((tx0, ty0), t_main, font=f_title)
    canvas, _, _ = draw_pill(canvas, int(tb[2] + 34), int(ty0 + 36), "待开发", f_badge, accent=C_GOLD, pad_x=30, pad_y=12, solid_tint=True)

    # Secondary Highlight Line: 「+ 自制拍照功能扩展」
    d2 = ImageDraw.Draw(canvas)
    d2.text((bx + 92, by + 324), "+ 自制拍照功能扩展", font=f_sub, fill=(*C_BLUE, 255))

    # Bottom 3 restrained feature capsules
    px, py = bx + 92, by + 462
    for label, col in [("室内外漫游", C_CYAN), ("换装与动作", C_PINK), ("高分拍照 / 演出测试", C_GOLD)]:
        canvas, pw, _ = draw_pill(canvas, px, py, label, f_pill, accent=col, pad_x=28, pad_y=14)
        px += pw + 22

    # Top-right subtle HUD pill
    badge_w, badge_h = 440, 76
    canvas = draw_frosted_panel(canvas, W - badge_w - 92, 74, badge_w, badge_h, radius=38, blur_bg=True, ribbon_h=0, shadow_alpha=52, fill_rgba=(255, 255, 255, 228))
    d3 = ImageDraw.Draw(canvas)
    hx_sm = load_tinted_hex(42, C_CYAN)
    if hx_sm:
        canvas.alpha_composite(hx_sm, (W - badge_w - 64, 91))
    d3.text((W - badge_w - 8, 92), "实机预览 · 4K 60fps", font=load_ui_font(34, weight=700), fill=(*C_TEXT_MAIN, 255))

    out = OUT_DIR / "cover_B_v2_4K.png"
    canvas.convert("RGB").save(out, optimize=True)
    print(f"Saved {out}")
    return out


def build_roadmap_4k() -> Path:
    """Pre-menu 4K Roadmap / Future Plan slide in exact SCSP pearl-crystal style."""
    bg_raw = Image.open(PHOTOS_DIR / "20261129_202326_857_Landscape8K_d34ae3.png").convert("RGBA").resize((W, H), Image.Resampling.LANCZOS)
    # Soft warm-luminous frosted backdrop so the roadmap reads cleanly like an in-game briefing modal
    bg_blur = bg_raw.resize((W // 4, H // 4), Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(14)).resize((W, H), Image.Resampling.BILINEAR)
    wash = Image.new("RGBA", (W, H), (244, 249, 255, 132))
    canvas = Image.alpha_composite(bg_blur, wash)

    # Center master pearl glass board
    bw, bh = 3260, 1660
    bx, by = (W - bw) // 2, (H - bh) // 2
    canvas = draw_frosted_panel(canvas, bx, by, bw, bh, radius=48, blur_bg=False, ribbon_h=14, shadow_alpha=90, fill_rgba=(250, 253, 255, 238))
    d = ImageDraw.Draw(canvas)

    # Header bar inside modal
    hx = load_tinted_hex(88, C_CYAN)
    if hx:
        canvas.alpha_composite(hx, (bx + 110, by + 92))
    d.text((bx + 224, by + 84), "283 World · 后续开发计划", font=load_display_font(92), fill=(*C_TEXT_MAIN, 255))
    d.text((bx + 228, by + 200), "在展示当前实机界面之前，简要说明一下接下来的场景与玩法规划", font=load_ui_font(42, weight=500), fill=(*C_TEXT_SUB, 255))

    # Thin divider line
    d.line([(bx + 110, by + 286), (bx + bw - 110, by + 286)], fill=(195, 222, 245, 220), width=3)

    # Three crisp vertical milestone cards (01 -> 02 -> 03)
    steps = [
        (
            "01", "当前重点", "进行中", C_CYAN,
            "283 事务所大楼\n及附近街区",
            "打通可互动的 283 事务所大楼与周边街区，持续完善换装、动作、高分拍照扩展与 3D 怪文书制作器基础功能。",
            ["室内外可互动建筑", "拍照扩展 & 换装动作", "3D 怪文书制作器（待开发）"],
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

        # Top colored accent bar on each milestone card
        cd.rounded_rectangle([cx + 42, cy0 + 28, cx + 190, cy0 + 38], radius=5, fill=(*col, 255))

        # Step hex badge + phase label + status pill
        hx_c = load_tinted_hex(72, col)
        if hx_c:
            canvas.alpha_composite(hx_c, (cx + 46, cy0 + 66))
        nb = cd.textbbox((0, 0), num, font=f_step)
        cd.text((cx + 46 + (72 - (nb[2] - nb[0])) // 2 - nb[0], cy0 + 66 + (72 - (nb[3] - nb[1])) // 2 - nb[1]), num, font=f_step, fill=(255, 255, 255, 255))
        cd.text((cx + 138, cy0 + 78), phase, font=load_ui_font(42, weight=700), fill=(*col, 255))

        # Right status pill
        tmp_b = cd.textbbox((0, 0), badge, font=f_tag)
        bpw = int((tmp_b[2] - tmp_b[0]) + 48)
        canvas, _, _ = draw_pill(canvas, cx + cw - bpw - 46, cy0 + 70, badge, f_tag, accent=col, pad_x=24, pad_y=10, solid_tint=(idx == 0))
        cd = ImageDraw.Draw(canvas)

        # Card Title (2 lines crisp AlimamaShuHeiTi)
        draw_wrapped_text(cd, cx + 52, cy0 + 186, title, f_ctit, cw - 104, 86, (*C_TEXT_MAIN, 255))

        # Card Description
        draw_wrapped_text(cd, cx + 52, cy0 + 394, desc, f_cdes, cw - 104, 62, (*C_TEXT_SUB, 255))

        # Subtle inner divider
        cd.line([(cx + 52, cy0 + 720), (cx + cw - 52, cy0 + 720)], fill=(212, 230, 246, 210), width=2)

        # 3 clean bullet rows at bottom of each milestone card
        by_b = cy0 + 762
        for bl in bullets:
            # Small colored diamond
            cd.polygon([(cx + 66, by_b + 16), (cx + 76, by_b + 26), (cx + 66, by_b + 36), (cx + 56, by_b + 26)], fill=(*col, 255))
            cd.text((cx + 96, by_b + 2), bl, font=f_chip, fill=(*C_TEXT_MAIN, 255))
            by_b += 92

        # Draw sleek chevron arrow between cards
        if idx < 2:
            ax = cx + cw + gap // 2
            ay = cy0 + ch // 2
            cd.line([(ax - 14, ay - 26), (ax + 12, ay), (ax - 14, ay + 26)], fill=(*C_CYAN, 215), width=9, joint="curve")

    # Bottom honest disclaimer
    d_end = ImageDraw.Draw(canvas)
    note = "※ 以上为个人同人自制项目的阶段性构想，具体内容随实机开发进度逐步推进"
    f_ft = load_ui_font(34, weight=500)
    nb = d_end.textbbox((0, 0), note, font=f_ft)
    d_end.text(((W - (nb[2] - nb[0])) // 2, by + bh - 118), note, font=f_ft, fill=(*C_TEXT_MUTED, 255))

    out = OUT_DIR / "preview_roadmap_4K.png"
    canvas.convert("RGB").save(out, optimize=True)
    print(f"Saved {out}")
    return out


def draw_feature_callout_v2(
    canvas: Image.Image,
    x: int, y: int,
    step_num: str,
    title: str,
    desc: str,
    accent: tuple[int, int, int],
) -> Image.Image:
    bw, bh = 1080, 224
    canvas = draw_frosted_panel(canvas, x, y, bw, bh, radius=32, blur_bg=True, ribbon_h=9, shadow_alpha=72)
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([x + 30, y + 38, x + 42, y + bh - 34], radius=6, fill=(*accent, 255))
    hx = load_tinted_hex(70, accent)
    if hx:
        canvas.alpha_composite(hx, (x + 68, y + 38))
    f_num = load_ui_font(28, weight=800)
    nb = d.textbbox((0, 0), step_num, font=f_num)
    d.text((x + 68 + (70 - (nb[2] - nb[0])) // 2 - nb[0], y + 38 + (70 - (nb[3] - nb[1])) // 2 - nb[1]), step_num, font=f_num, fill=(255, 255, 255, 255))

    d.text((x + 158, y + 40), title, font=load_display_font(56), fill=(*C_TEXT_MAIN, 255))
    d.text((x + 68, y + 130), desc, font=load_ui_font(38, weight=500), fill=(*C_TEXT_SUB, 255))
    return canvas


def build_ui_callouts_v2() -> Path:
    bg = Image.open(PHOTOS_DIR / "20261129_202304_388_Landscape8K_bf4c51.png").convert("RGBA").resize((W, H), Image.Resampling.LANCZOS)
    canvas = bg.copy()

    cards = [
        ("01", "场景漫游",   "客厅、走廊、天台与楼下可自由走动",     C_CYAN),
        ("02", "时间与光影", "支持白昼、黄昏、夜景切换与对应 BGM",   C_GOLD),
        ("03", "外观搭配",   "可切换角色、服装、发型与配饰",         C_PINK),
        ("04", "拍照模式",   "支持动作、表情、视线调整与高清截图",   C_BLUE),
    ]
    for i, (num, title, desc, col) in enumerate(cards):
        cx = 104 if i < 2 else W - 1080 - 104
        cy = 128 + (i % 2) * 268
        canvas = draw_feature_callout_v2(canvas, cx, cy, num, title, desc, col)

    # Bottom-center transition card preview
    tw, th = 1360, 296
    tx, ty = (W - tw) // 2, H - th - 110
    canvas = draw_frosted_panel(canvas, tx, ty, tw, th, radius=40, blur_bg=True, ribbon_h=10, shadow_alpha=90)
    d = ImageDraw.Draw(canvas)
    hx = load_tinted_hex(82, C_CYAN)
    if hx:
        canvas.alpha_composite(hx, (tx + 72, ty + 106))
    d.text((tx + 184, ty + 58), "283 World", font=load_display_font(94), fill=(*C_TEXT_MAIN, 255))
    d.text((tx + 188, ty + 184), "实机界面与功能简览（片内过渡卡样式）", font=load_ui_font(42, weight=500), fill=(*C_TEXT_SUB, 255))

    # Top note pill
    pw, ph = 1160, 76
    canvas = draw_frosted_panel(canvas, (W - pw) // 2, 32, pw, ph, radius=38, blur_bg=True, ribbon_h=0, shadow_alpha=50, fill_rgba=(255, 255, 255, 236))
    d2 = ImageDraw.Draw(canvas)
    txt = "游戏字体总览（阿里妈妈数黑体 + 思源黑体）：成片里每次只滑出 1 张"
    f_note = load_ui_font(32, weight=700)
    nb = d2.textbbox((0, 0), txt, font=f_note)
    d2.text(((W - (nb[2] - nb[0])) // 2, 32 + (ph - (nb[3] - nb[1])) // 2 - nb[1]), txt, font=f_note, fill=(*C_TEXT_MAIN, 255))

    out = OUT_DIR / "preview_ui_callouts_v2_4K.png"
    canvas.convert("RGB").save(out, optimize=True)
    print(f"Saved {out}")
    return out


def build_photo_card_v2() -> Path:
    photo = Image.open(OUT_DIR / "tenka_223929_cropped_16x9.png").convert("RGBA")
    bg = photo.resize((W // 4, H // 4), Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(22)).resize((W, H), Image.Resampling.BILINEAR)
    canvas = Image.alpha_composite(bg, Image.new("RGBA", (W, H), (246, 250, 255, 118)))

    inner_w = int(W * 0.74)
    inner_h = int(inner_w * 9 / 16)
    pad_side, pad_top, pad_bottom = 42, 42, 126
    card_w, card_h = inner_w + pad_side * 2, inner_h + pad_top + pad_bottom

    card = Image.new("RGBA", (card_w, card_h), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    cd.rounded_rectangle([0, 0, card_w - 1, card_h - 1], radius=22, fill=(252, 253, 255, 255), outline=(218, 232, 246, 255), width=3)
    card.alpha_composite(make_prism_ribbon(360, 7), (pad_side, 14))

    card.paste(photo.resize((inner_w, inner_h), Image.Resampling.LANCZOS), (pad_side, pad_top))
    cd.rectangle([pad_side, pad_top, pad_side + inner_w - 1, pad_top + inner_h - 1], outline=(210, 224, 238, 180), width=2)

    hx = load_tinted_hex(46, C_GOLD)
    if hx:
        card.alpha_composite(hx, (pad_side, pad_top + inner_h + 38))
    cd.text((pad_side + 66, pad_top + inner_h + 36), "事务所 · 黄昏", font=load_display_font(44), fill=(*C_TEXT_MAIN, 255))

    meta_txt = "283 World 实机拍照 · 03 / 09"
    f_meta = load_ui_font(34, weight=500)
    mb = cd.textbbox((0, 0), meta_txt, font=f_meta)
    cd.text((card_w - pad_side - (mb[2] - mb[0]), pad_top + inner_h + 42), meta_txt, font=f_meta, fill=(*C_TEXT_SUB, 255))

    pad_rot = 140
    holder = Image.new("RGBA", (card_w + pad_rot * 2, card_h + pad_rot * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", holder.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([pad_rot, pad_rot + 24, pad_rot + card_w, pad_rot + card_h + 24], radius=24, fill=(22, 46, 82, 82))
    holder.alpha_composite(sh.filter(ImageFilter.GaussianBlur(28)), (0, 0))
    holder.alpha_composite(card, (pad_rot, pad_rot))
    rotated = holder.rotate(-1.35, resample=Image.Resampling.BICUBIC, expand=False)

    canvas.alpha_composite(rotated, ((W - rotated.width) // 2, (H - rotated.height) // 2))
    out = OUT_DIR / "preview_photo_card_v2_4K.png"
    canvas.convert("RGB").save(out, optimize=True)
    print(f"Saved {out}")
    return out


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    build_cover_b_v2()
    build_roadmap_4k()
    build_ui_callouts_v2()
    build_photo_card_v2()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
