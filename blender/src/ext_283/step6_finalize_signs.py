"""Step 6 (ext_283) finalize: post-process all 13 AI Studio sign outputs + official S01,
apply 1B board padding where needed, and generate final 1:1 comparison sheet for sign-off.

Zero Blender scene/geometry edits, zero trees, zero PIL font redraw on sign textures.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

TEX = Path(r"D:\283_World\blender\textures\ext_283")
STEP6 = TEX / "step6_招牌"
JOBS = STEP6 / "01_丢AIStudio"
READY = STEP6 / "02_直接能用"
ARCH = STEP6 / "03_资料备查"
ORIG = ARCH / "拉正与官方原图"
GEM_REF = ORIG / "for_gemini"
SEISEKI_REF = Path(r"D:\DeepSeek-Workspaces\default-workspace\projects\shinycolors\output\seiseki_283_world\references\enza_bg_all\00018.jpg")
OUT_REN = Path(r"D:\283_World\blender\renders\gate2_ext_283\step6_signs")
FONT = r"C:\Windows\Fonts\msyh.ttc"
FONT_B = r"C:\Windows\Fonts\msyhbd.ttc"

READY.mkdir(parents=True, exist_ok=True)
OUT_REN.mkdir(parents=True, exist_ok=True)


def find_user_output(folder: Path) -> Path:
    """Return the non-template image file placed by the user in a job folder."""
    cands = [
        p for p in sorted(folder.iterdir())
        if p.is_file()
        and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
        and not p.name.startswith("上传")
    ]
    if not cands:
        raise FileNotFoundError(f"No output image found in {folder}")
    # prefer 成品.png if present, else newest
    for p in cands:
        if p.stem == "成品":
            return p
    return max(cands, key=lambda p: p.stat().st_mtime)


def crop_by_mask(im: Image.Image, mask: np.ndarray, pad: int = 0) -> Image.Image:
    ys, xs = np.where(mask)
    h, w = mask.shape
    x0 = max(0, int(xs.min()) - pad)
    y0 = max(0, int(ys.min()) - pad)
    x1 = min(w, int(xs.max()) + 1 + pad)
    y1 = min(h, int(ys.max()) + 1 + pad)
    return im.crop((x0, y0, x1, y1))


def make_solid_strip(color: np.ndarray, w: int, h: int, grain_std: float = 1.8, seed: int = 0) -> Image.Image:
    rng = np.random.default_rng(seed)
    base = np.broadcast_to(color.astype(np.float32), (h, w, 3)).copy()
    if grain_std > 0:
        base += rng.normal(0.0, grain_std, (h, w, 1))
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")


def widen_and_pad_1b(im: Image.Image, target_aspect: float, widen_scale: float,
                       left_frac: float = 0.5, feather: int = 10, seed: int = 0) -> Image.Image:
    """Compromise 1B: keep original layout & letter spacing 100% intact, moderately widen
    the whole sign by widen_scale, then pad modest matching edges to target_aspect."""
    im = im.convert("RGB")
    w_widened = int(round(im.width * widen_scale))
    im_w = im.resize((w_widened, im.height), Image.LANCZOS)
    return pad_horizontal_1b(im_w, target_aspect, left_frac=left_frac, feather=feather, seed=seed)


def pad_horizontal_1b(im: Image.Image, target_aspect: float, left_frac: float = 0.5,
                      feather: int = 10, seed: int = 0) -> Image.Image:
    """Pad horizontally with edge-sampled color (1B rule: never stretch sign typography)."""
    im = im.convert("RGB")
    w, h = im.size
    tw = int(round(h * target_aspect))
    if tw <= w:
        return im
    add = tw - w
    add_l = int(round(add * left_frac))
    add_r = add - add_l
    arr = np.array(im, dtype=np.float32)
    col_l = np.median(arr[:, 4:min(24, w)], axis=(0, 1))
    col_r = np.median(arr[:, max(0, w - 24):w - 4], axis=(0, 1))
    canvas = Image.new("RGB", (tw, h))
    if add_l > 0:
        canvas.paste(make_solid_strip(col_l, add_l + feather, h, seed=seed), (0, 0))
    if add_r > 0:
        canvas.paste(make_solid_strip(col_r, add_r + feather, h, seed=seed + 1), (add_l + w - feather, 0))
    canvas.paste(im, (add_l, 0))
    # soft blend at seams using original edge column -> sampled color
    out = np.array(canvas, dtype=np.float32)
    if add_l > 0 and feather > 0:
        for i in range(feather):
            t = i / feather
            out[:, add_l - feather + i] = (1 - t) * out[:, add_l - feather + i] + t * arr[:, 0]
    if add_r > 0 and feather > 0:
        for i in range(feather):
            t = i / feather
            out[:, add_l + w + i] = (1 - t) * arr[:, -1] + t * out[:, add_l + w + i]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


def black_to_alpha_white(im: Image.Image, lo: int = 18, hi: int = 210) -> Image.Image:
    """Convert pure-black-background white lettering into true RGBA alpha (clean white RGB)."""
    arr = np.array(im.convert("RGB"), dtype=np.float32)
    lum = arr.max(axis=2)
    alpha = np.clip((lum - lo) / max(1, hi - lo), 0.0, 1.0)
    out = np.zeros((arr.shape[0], arr.shape[1], 4), dtype=np.uint8)
    out[..., :3] = 255
    out[..., 3] = np.round(alpha * 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def black_to_alpha_color(im: Image.Image, lo: int = 18, hi: int = 75) -> Image.Image:
    """Convert pure-black-background colored sticker into true RGBA alpha (preserves colors)."""
    arr = np.array(im.convert("RGB"), dtype=np.float32)
    lum = arr.max(axis=2)
    alpha = np.clip((lum - lo) / max(1, hi - lo), 0.0, 1.0)
    # un-premultiply RGB slightly on anti-aliased edge so no dark fringe remains
    safe_a = np.maximum(alpha[..., None], 0.15)
    rgb = np.where(alpha[..., None] > 0.02, np.clip(arr / safe_a, 0, 255), 0)
    # keep interior pixels (high alpha) exact original color
    rgb = np.where(alpha[..., None] > 0.95, arr, rgb)
    out = np.zeros((arr.shape[0], arr.shape[1], 4), dtype=np.uint8)
    out[..., :3] = np.round(rgb).astype(np.uint8)
    out[..., 3] = np.round(alpha * 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def checker(w: int, h: int, c: int = 14) -> Image.Image:
    a = np.indices((h, w)).sum(0) // c % 2
    arr = np.where(a[..., None] == 0, 200, 150).astype(np.uint8).repeat(3, 2)
    return Image.fromarray(arr).convert("RGBA")


def fit(im: Image.Image, bw: int, bh: int) -> Image.Image:
    s = min(bw / im.width, bh / im.height)
    return im.resize((max(1, int(round(im.width * s))), max(1, int(round(im.height * s)))), Image.LANCZOS)


def main():
    audit_src = json.loads((OUT_REN / "step6_signs_audit.json").read_text(encoding="utf-8"))
    ref_00018 = Image.open(SEISEKI_REF).convert("RGB")
    by_id = {s["id"]: s for s in audit_src["signs"]}

    results = []

    # S01: Official T_office_Window (mirrored exterior)
    s01_tex = READY / "283窗贴_官方原版_外立面镜像_透明.png"
    s01_im = Image.open(s01_tex).convert("RGBA")
    results.append(("S01", "2 8 3 窗贴（2F 北窗）", "02_直接能用", s01_tex, s01_im, None, "官方原版直接可用（1024×309 镜像，Gate 1 比例偏差 0%）"))

    # Helper to load raw from 01_丢AIStudio
    def load_job(folder_name: str):
        p = find_user_output(JOBS / folder_name)
        return p, Image.open(p)

    # 01_靴屋 -> S08 (1.49:1 -> 1B pad to 3.20/1.80 = 1.778:1; 53% pad on left red, 47% on right cream)
    p, im = load_job("01_靴屋")
    im_clean = im.convert("RGB")
    im_1b = pad_horizontal_1b(im_clean, 3.200 / 1.800, left_frac=0.54, feather=8, seed=8)
    out = READY / "S08_靴屋_成品_1B板面适配.png"
    im_1b.save(out)
    im_clean.save(READY / "S08_靴屋_成品_原比例.png")
    results.append(("S08", "靴屋 招牌（西立面）", "01_靴屋", out, im_clean, im_1b,
                    f"原图 {im_clean.width}×{im_clean.height} → 1B 左红右米补边至 {im_1b.width}×{im_1b.height} (1.78:1)"))

    # 02_本书店招牌 -> S09 (crop smudge/left, pad bottom green to center inner border, then 1B pad to 5.20/1.10 = 4.727:1)
    p, im = load_job("02_本书店招牌")
    arr = np.array(im.convert("RGB"))
    # clean crop: x 172..3312 (80px left & right of inner border [251..3233]), y 100..1248 (80px top of inner border 180)
    im_crop = im.convert("RGB").crop((172, 100, 3312, 1248))
    dg = np.median(arr[1140:1220, 20:100], axis=(0, 1))
    im_centered = Image.new("RGB", (im_crop.width, im_crop.height + 80))
    im_centered.paste(make_solid_strip(dg, im_crop.width, 80, grain_std=1.5, seed=9), (0, im_crop.height))
    im_centered.paste(im_crop, (0, 0))
    # S09 (3140x1228 = 2.56:1) -> Step 7 restrained height 1.40 m (Z=2.65..4.05, 5.20/1.40 = 3.71:1):
    # zero distortion (1.00x) + modest 15.5% deep-green pad each side
    im_1b = widen_and_pad_1b(im_centered, 5.200 / 1.400, widen_scale=1.00, left_frac=0.5, feather=10, seed=19)
    out = READY / "S09_本书店_成品_1B板面适配.png"
    im_1b.save(out)
    im_centered.save(READY / "S09_本书店_成品_原比例.png")
    results.append(("S09", "本 书店招牌（西立面）", "02_本书店招牌", out, im_centered, im_1b,
                    f"配合盒高增至1.40m(3.71:1)：零拉伸+每边仅补15.5%绿边至 {im_1b.width}×{im_1b.height}"))

    # S02 (1024x224 = 4.57:1) -> Step 7 restrained height 1.18 m (Z=2.75..3.93, 7.00/1.18 = 5.93:1):
    # zero distortion (1.00x) + modest 11.5% warm-white pad each side
    p, im = load_job("03_洗衣店主灯箱")
    im_rgb = im.convert("RGB")
    im_2x = im_rgb.resize((im_rgb.width * 2, im_rgb.height * 2), Image.LANCZOS)
    im_1b = widen_and_pad_1b(im_2x, 7.000 / 1.180, widen_scale=1.00, left_frac=0.5, feather=10, seed=2)
    out = READY / "S02_洗衣店主灯箱_成品_1B板面适配.png"
    im_1b.save(out)
    im_rgb.save(READY / "S02_洗衣店主灯箱_成品_原比例.png")
    results.append(("S02", "クリーニング 主灯箱", "03_洗衣店主灯箱", out, im_rgb, im_1b,
                    f"配合盒高增至1.18m(5.93:1)：零拉伸+每边仅补11.5%白边至 {im_1b.width}×{im_1b.height}"))

    # 04_小狗小猫海报 -> S07
    p, im = load_job("04_小狗小猫海报")
    im_rgb = im.convert("RGB")
    out = READY / "S07_小狗小猫海报_成品.png"
    im_rgb.save(out)
    results.append(("S07", "Dogs & Cats 小狗小猫海报", "04_小狗小猫海报", out, im_rgb, None,
                    f"满幅 3:4 ({im_rgb.width}×{im_rgb.height})，字图无误"))

    # 05_宠物店玻璃字 -> S06 (pure black -> RGBA white)
    p, im = load_job("05_宠物店玻璃字")
    im_rgba = black_to_alpha_white(im)
    out = READY / "S06_宠物店玻璃字_成品_透明.png"
    im_rgba.save(out)
    results.append(("S06", "pet shop / Dogs & Cats 玻璃字", "05_宠物店玻璃字", out, im_rgba, None,
                    f"已抠出真透明通道 RGBA ({im_rgba.width}×{im_rgba.height})"))

    # 06_BOOKS DVD竖牌 -> S10 (crop white margin, 1B pad coral pink to 0.64/2.10 = 0.3048:1)
    p, im = load_job("06_BOOKS DVD竖牌")
    arr = np.array(im.convert("RGB"))
    # tight trim inside salmon-pink frame [285..900, 76..3508]
    im_crop = crop_by_mask(im.convert("RGB"), arr.min(2) < 225, pad=0)
    # trim 2px outer anti-aliased edge
    im_crop = im_crop.crop((2, 2, im_crop.width - 2, im_crop.height - 2))
    # S10 (612x3429 = 0.178:1) -> Step 7 narrowed blade 0.40 m x 2.10 m (0.190:1):
    # zero distortion (1.00x) + ~3% coral-pink side pad
    im_1b = widen_and_pad_1b(im_crop, 0.400 / 2.100, widen_scale=1.00, left_frac=0.5, feather=6, seed=10)
    out = READY / "S10_BOOKS_DVD竖牌_成品_1B板面适配.png"
    im_1b.save(out)
    im_crop.save(READY / "S10_BOOKS_DVD竖牌_成品_原比例.png")
    results.append(("S10", "BOOKS DVD 竖向刀牌", "06_BOOKS DVD竖牌", out, im_crop, im_1b,
                    f"配合盒宽收窄至0.40m(0.190:1)：零拉伸+每边仅补3%粉至 {im_1b.width}×{im_1b.height}"))

    # 07_洗衣店价目黄条 -> S03 (trim thin white outer margin)
    p, im = load_job("07_洗衣店价目黄条")
    arr = np.array(im.convert("RGB"))
    im_crop = crop_by_mask(im.convert("RGB"), (arr[:, :, 0].astype(int) - arr[:, :, 2].astype(int)) > 40, pad=2)
    out = READY / "S03_洗衣店价目黄条_成品.png"
    im_crop.save(out)
    results.append(("S03", "クリーニング 价目黄条", "07_洗衣店价目黄条", out, im_crop, None,
                    f"裁净白边 {im_crop.width}×{im_crop.height} (6.1:1)，已补回 320"))

    # 08_洗衣店粉色竖牌 -> S04 (trim white outer margins around pink strip)
    p, im = load_job("08_洗衣店粉色竖牌")
    arr = np.array(im.convert("RGB"))
    mask_pk = (arr[:, :, 0].astype(int) - arr[:, :, 2].astype(int)) > 35
    im_crop = crop_by_mask(im.convert("RGB"), mask_pk, pad=-2 if False else 0)
    im_crop = im_crop.crop((3, 3, im_crop.width - 3, im_crop.height - 3))
    out = READY / "S04_洗衣店粉色竖牌_成品.png"
    im_crop.save(out)
    results.append(("S04", "クリーニング 粉色竖牌", "08_洗衣店粉色竖牌", out, im_crop, None,
                    f"裁净白边 {im_crop.width}×{im_crop.height} (竖排长音已竖写)"))

    # 09_洗衣店橱窗贴 -> S05 (split left white poster + right transparent RGBA glass sticker)
    p, im = load_job("09_洗衣店橱窗贴")
    im_rgb = im.convert("RGB")
    left_im = im_rgb.crop((170, 102, 1249, 1280))  # clean inside white poster edges
    right_crop = im_rgb.crop((1780, 90, 2830, 1265))
    right_rgba = black_to_alpha_color(right_crop)
    out_l = READY / "S05a_洗衣店衬衫海报_成品.png"
    out_r = READY / "S05b_洗衣店折扣贴纸_成品_透明.png"
    left_im.save(out_l)
    right_rgba.save(out_r)
    # combine preview side-by-side on transparent canvas for comparison sheet
    comb = Image.new("RGBA", (left_im.width + 80 + right_rgba.width, max(left_im.height, right_rgba.height)), (0, 0, 0, 0))
    comb.paste(left_im.convert("RGBA"), (0, (comb.height - left_im.height) // 2))
    comb.alpha_composite(right_rgba, (left_im.width + 80, (comb.height - right_rgba.height) // 2))
    results.append(("S05", "クリーニング 橱窗贴 (左海报+右透明贴)", "09_洗衣店橱窗贴", out_l, comb, None,
                    f"拆成两张：左海报 {left_im.width}×{left_im.height} + 右透明贴 {right_rgba.width}×{right_rgba.height}"))

    # 10_本红色立式灯箱 -> S11
    p, im = load_job("10_本红色立式灯箱")
    im_rgb = im.convert("RGB")
    out = READY / "S11_本红色立式灯箱_成品.png"
    im_rgb.save(out)
    results.append(("S11", "本 红色立式灯箱（人行道）", "10_本红色立式灯箱", out, im_rgb, None,
                    f"满幅 2:3 ({im_rgb.width}×{im_rgb.height})"))

    # 11_书店小黑板 -> S12
    p, im = load_job("11_书店小黑板")
    im_rgb = im.convert("RGB")
    out = READY / "S12_书店小黑板_成品.png"
    im_rgb.save(out)
    results.append(("S12", "书店黑板立牌（今月のオススメ）", "11_书店小黑板", out, im_rgb, None,
                    f"满幅 ({im_rgb.width}×{im_rgb.height})，还原「今月のオススメ」"))

    # 12_邻楼鞋子招牌 -> S13
    p, im = load_job("12_邻楼鞋子招牌")
    im_rgb = im.convert("RGB")
    out = READY / "S13_邻楼鞋子招牌_成品.png"
    im_rgb.save(out)
    results.append(("S13", "邻楼运动鞋线稿招牌（无字）", "12_邻楼鞋子招牌", out, im_rgb, None,
                    f"满幅 5.63:1 ({im_rgb.width}×{im_rgb.height})，无字无电线"))

    # 13_宠物店立式灯箱 -> S14 (trim outer white sliver)
    p, im = load_job("13_宠物店立式灯箱")
    arr = np.array(im.convert("RGB"))
    im_crop = crop_by_mask(im.convert("RGB"), arr.mean(2) < 210, pad=0)
    im_crop = im_crop.crop((2, 2, im_crop.width - 2, im_crop.height - 2))
    out = READY / "S14_宠物店立式灯箱_成品.png"
    im_crop.save(out)
    results.append(("S14", "街角立式内照灯箱（去糊还原）", "13_宠物店立式灯箱", out, im_crop, None,
                    f"裁净白边 {im_crop.width}×{im_crop.height}，纯还原无编造"))

    # ------------------------------------------------- compose final comparison sheet
    f_t = ImageFont.truetype(FONT_B, 36)
    f_h = ImageFont.truetype(FONT_B, 22)
    f_s = ImageFont.truetype(FONT, 17)
    f_xs = ImageFont.truetype(FONT, 15)
    COLS = [
        ("A 原画 00018 裁切", 270),
        ("B 官方正交参照", 300),
        ("C 本轮最终成品（已裁边/抠透明）", 450),
        ("D 1B 板面补边预览（仅 4 块）", 410),
    ]
    INFO_W = 460
    RH = 250
    PAD = 14
    W = PAD + sum(c[1] + PAD for c in COLS) + INFO_W + PAD
    HEAD = 135
    H = HEAD + len(results) * (RH + PAD) + 20
    sheet = Image.new("RGBA", (W, H), (34, 36, 40, 255))
    d = ImageDraw.Draw(sheet)
    d.text((PAD, 14), "ext_283 · Step 6 终版招牌单验总表（共 14 块 · 待一次性签收进 Step 7）", font=f_t, fill=(255, 255, 255))
    d.text((PAD, 62), "S01 为官方原版镜像；其余 13 块由 AI Studio 生成并已完成裁边 / 居中补边 / 纯黑抠真透明 / 1B 同色补边（零字体拉伸、零旧臆造图）。",
           font=f_s, fill=(200, 220, 200))
    x = PAD
    for title, cw in COLS:
        d.text((x, 98), title, font=f_h, fill=(255, 230, 120))
        x += cw + PAD
    d.text((x, 98), "成品规格与说明", font=f_h, fill=(255, 230, 120))

    y = HEAD
    for sid, name, src_tag, out_p, im_main, im_1b, note in results:
        d.rectangle([PAD // 2, y - 6, W - PAD // 2, y + RH + 6], outline=(70, 74, 80), width=2)
        s = by_id[sid]
        x = PAD
        # A: 00018 crop
        cw = COLS[0][1]
        q = np.array(s["quad_00018"], dtype=np.float32)
        x0, y0 = max(0, int(np.floor(q[:, 0].min())) - 5), max(0, int(np.floor(q[:, 1].min())) - 5)
        x1, y1 = min(ref_00018.width, int(np.ceil(q[:, 0].max())) + 5), min(ref_00018.height, int(np.ceil(q[:, 1].max())) + 5)
        cropA = fit(ref_00018.crop((x0, y0, x1, y1)), cw, RH - 28)
        sheet.paste(cropA, (x, y))
        d.text((x, y + RH - 24), f"原画 ≈ {s['src_px'][0]:.0f}×{s['src_px'][1]:.0f} px", font=f_xs, fill=(180, 210, 255))
        x += cw + PAD
        # B: official
        cw = COLS[1][1]
        off_raw = s.get("official")
        off_p = Path(str(off_raw).replace("\\step6_rectified\\", "\\step6_招牌\\03_资料备查\\拉正与官方原图\\")) if off_raw else None
        if off_p and off_p.exists():
            off_im = fit(Image.open(off_p).convert("RGBA"), cw, RH - 28)
            bg = checker(*off_im.size)
            bg.alpha_composite(off_im)
            sheet.alpha_composite(bg, (x, y))
            d.text((x, y + RH - 24), off_p.name[:34], font=f_xs, fill=(180, 255, 180))
        else:
            d.text((x + 10, y + RH // 2 - 10), "— 无 —", font=f_s, fill=(140, 140, 140))
        x += cw + PAD
        # C: final main
        cw = COLS[2][1]
        mc = fit(im_main.convert("RGBA"), cw, RH - 28)
        bg = checker(*mc.size) if im_main.mode == "RGBA" else Image.new("RGBA", mc.size, (50, 50, 50, 255))
        bg.alpha_composite(mc)
        sheet.alpha_composite(bg, (x, y))
        d.text((x, y + RH - 24), f"{im_main.width}×{im_main.height} ({im_main.mode})", font=f_xs, fill=(160, 255, 200))
        x += cw + PAD
        # D: 1B padded preview
        cw = COLS[3][1]
        if im_1b is not None:
            m1 = fit(im_1b.convert("RGBA"), cw, RH - 28)
            sheet.alpha_composite(m1, (x, y))
            d.text((x, y + RH - 24), f"1B 补边后 {im_1b.width}×{im_1b.height}", font=f_xs, fill=(255, 220, 140))
        else:
            d.text((x + 10, y + RH // 2 - 10), "— 无需 1B 补边 —", font=f_s, fill=(140, 140, 140))
        x += cw + PAD
        # info
        d.rectangle([x, y, x + INFO_W - 6, y + 34], fill=(40, 155, 75))
        d.text((x + 8, y + 4), f"{sid} {name}", font=f_h, fill=(255, 255, 255))
        ty = y + 44
        for ln in [f"来源：{src_tag}", f"输出：{out_p.name}", note]:
            buf = ""
            for ch in ln:
                if d.textlength(buf + ch, font=f_s) > INFO_W - 16:
                    d.text((x + 8, ty), buf, font=f_s, fill=(230, 230, 230)); ty += 24; buf = ""
                buf += ch
            d.text((x + 8, ty), buf, font=f_s, fill=(230, 230, 230)); ty += 26
        y += RH + PAD

    out_sheet = OUT_REN / "step6_final_compare.png"
    sheet.convert("RGB").save(out_sheet, optimize=True)
    shutil.copy2(out_sheet, ARCH / "step6_final_compare.png")
    summary = [
        {"id": sid, "name": name, "file": str(out_p), "size": [im_main.width, im_main.height],
         "1b_size": [im_1b.width, im_1b.height] if im_1b else None, "note": note}
        for sid, name, _, out_p, im_main, im_1b, note in results
    ]
    (OUT_REN / "step6_final_audit.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("DONE", out_sheet, sheet.size)


if __name__ == "__main__":
    main()
