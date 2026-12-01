"""Generate 4-option visual comparison for S02 & S09 inside fixed Gate 1 B-option boxes."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

READY = Path(r"D:\283_World\blender\textures\ext_283\step6_招牌\02_直接能用")
OUT = Path(r"D:\283_World\blender\renders\gate2_ext_283\step6_signs\step6_width_compare.png")
FONT = r"C:\Windows\Fonts\msyh.ttc"
FONT_B = r"C:\Windows\Fonts\msyhbd.ttc"


def pad_LR(im: Image.Image, tw: int, col_l=None, col_r=None) -> Image.Image:
    im = im.convert("RGB")
    w, h = im.size
    if tw <= w:
        return im.resize((tw, h), Image.LANCZOS)
    arr = np.array(im, dtype=np.float32)
    if col_l is None:
        col_l = np.median(arr[:, 4:min(24, w)], axis=(0, 1))
    if col_r is None:
        col_r = np.median(arr[:, max(0, w - 24):w - 4], axis=(0, 1))
    add_l = (tw - w) // 2
    add_r = tw - w - add_l
    out = np.empty((h, tw, 3), dtype=np.float32)
    out[:, :add_l] = col_l
    out[:, add_l:add_l + w] = arr
    out[:, add_l + w:] = col_r
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


def tile_h(strip: Image.Image, tw: int, lk: int, rk: int) -> Image.Image:
    w, h = strip.size
    mid = strip.crop((lk, 0, w - rk, h))
    pair = Image.new("RGB", (mid.width * 2, h))
    pair.paste(mid, (0, 0))
    pair.paste(mid.transpose(Image.FLIP_LEFT_RIGHT), (mid.width, 0))
    out = Image.new("RGB", (tw, h))
    x = lk
    while x < tw - rk:
        out.paste(pair, (x, 0))
        x += pair.width
    out.paste(strip.crop((0, 0, lk, h)), (0, 0))
    out.paste(strip.crop((w - rk, 0, w, h)), (tw - rk, 0))
    return out


def make_s02_opts(im0: Image.Image):
    im2 = im0.convert("RGB").resize((im0.width * 2, im0.height * 2), Image.LANCZOS)
    w, h = im2.size
    tw = int(round(h * (7.000 / 0.935)))  # 3354
    # Opt 1: current (1.35x wide + 8.8% white pad each side)
    o1 = pad_LR(im2.resize((int(round(w * 1.35)), h), Image.LANCZOS), tw)
    # Opt 2: gentler 1.15x wide + 15.5% white pad each side
    o2 = pad_LR(im2.resize((int(round(w * 1.15)), h), Image.LANCZOS), tw)
    # Opt 3: widen SHORT side of texture (+25% height) -> fit into fixed h -> 27% white pad each side
    sh_h = int(round(h * 1.25))
    im_tall = im2.resize((w, sh_h), Image.LANCZOS)
    im_fit = im_tall.resize((int(round(w * h / sh_h)), h), Image.LANCZOS)
    o3 = pad_LR(im_fit, tw)
    # Opt 4: keep letters tight (1.18x whole core), extend top/bottom orange bars full width
    arr = np.array(im2, dtype=np.float32)
    mid_strip = arr[80:386, 390:460]
    bg = np.median(mid_strip[mid_strip.min(2) > 235], axis=0)
    o4 = Image.new("RGB", (tw, h), tuple(int(round(v)) for v in bg))
    top_bar = im2.crop((150, 24, 2000, 74))
    bot_bar = im2.crop((150, 394, 2000, 438))
    o4.paste(tile_h(top_bar, tw - 170, 120, 120), (85, 24))
    o4.paste(tile_h(bot_bar, tw - 170, 120, 120), (85, 394))
    core = im2.crop((88, 80, 1860, 386))  # icon + tight クリーニング
    cw = int(round(core.width * 1.18))
    core_w = core.resize((cw, core.height), Image.LANCZOS)
    # key near-white background of core onto bg cleanly
    ca = np.array(core_w, dtype=np.float32)
    sat_b = ca[:, :, 2] - ca[:, :, 0]
    dark = 255.0 - ca.min(2)
    # keep left icon fully opaque
    icon_end = int(round((385 - 88) * 1.18))
    alpha = np.clip((np.maximum(sat_b * 1.8, dark * 1.4) - 18.0) / 36.0, 0.0, 1.0)
    alpha[:, :icon_end] = 1.0
    c_rgba = Image.fromarray(np.dstack([np.clip(ca, 0, 255), np.round(alpha * 255)]).astype(np.uint8), "RGBA")
    o4_rgba = o4.convert("RGBA")
    o4_rgba.alpha_composite(c_rgba, ((tw - cw) // 2, 80))
    return [
        ("版1：整牌加宽 1.35× + 8.8% 白边（当前）", o1),
        ("版2：整牌微宽 1.15× + 15% 白边（更不扁）", o2),
        ("版3：按“拉高短边(+25%)”缩进原盒（左右空27%）", o3),
        ("版4：字距不变(微宽1.18×) + 橙条延满全框", o4_rgba.convert("RGB")),
    ]


def make_s09_opts(im0: Image.Image):
    im = im0.convert("RGB")
    w, h = im.size
    tw = int(round(h * (5.200 / 1.100)))  # 5805
    o1 = pad_LR(im.resize((int(round(w * 1.42)), h), Image.LANCZOS), tw)
    o2 = pad_LR(im.resize((int(round(w * 1.18)), h), Image.LANCZOS), tw)
    sh_h = int(round(h * 1.25))
    im_fit = im.resize((int(round(w * h / sh_h)), h), Image.LANCZOS)
    o3 = pad_LR(im_fit, tw)
    # Opt 4: keep inner layout tight (1.18x), extend light-green outer frame
    arr = np.array(im, dtype=np.float32)
    y0, y1 = 165, 1068
    txt_roi = arr[y0:y1, 1345:2960]
    dg = np.median(txt_roi[txt_roi.mean(2) < 90], axis=0)
    o4 = Image.new("RGB", (tw, h), tuple(int(round(v)) for v in dg))
    bw = tw - 160
    o4.paste(tile_h(im.crop((78, 76, w - 78, 136)), bw, 180, 180), (80, 76))
    o4.paste(tile_h(im.crop((78, 1096, w - 78, 1156)), bw, 180, 180), (80, 1096))
    o4.paste(im.crop((78, 136, 150, 1096)), (80, 136))
    o4.paste(im.crop((w - 150, 136, w - 78, 1096)), (tw - 152, 136))
    core = im.crop((395, y0, 2960, y1))  # 本 + gap + 3 lines together
    cw = int(round(core.width * 1.18))
    core_w = core.resize((cw, core.height), Image.LANCZOS)
    ca = np.array(core_w, dtype=np.float32)
    alpha = np.clip((ca.mean(2) - 85.0) / 35.0, 0.0, 1.0)
    # keep Hon white square opaque
    hon_end = int(round((1255 - 395) * 1.18))
    alpha[:, :hon_end] = 1.0
    c_rgba = Image.fromarray(np.dstack([np.clip(ca, 0, 255), np.round(alpha * 255)]).astype(np.uint8), "RGBA")
    o4_rgba = o4.convert("RGBA")
    o4_rgba.alpha_composite(c_rgba, ((tw - cw) // 2, y0))
    return [
        ("版1：整牌加宽 1.42× + 11.6% 绿边（当前）", o1),
        ("版2：整牌微宽 1.18× + 18% 绿边（更端正）", o2),
        ("版3：按“拉高短边(+25%)”缩进原盒（左右空29%）", o3),
        ("版4：内布局不变(微宽1.18×) + 绿框延满全框", o4_rgba.convert("RGB")),
    ]


def main():
    s02 = Image.open(READY / "S02_洗衣店主灯箱_成品_原比例.png")
    s09 = Image.open(READY / "S09_本书店_成品_原比例.png")
    opts2 = make_s02_opts(s02)
    opts9 = make_s09_opts(s09)
    f_t = ImageFont.truetype(FONT_B, 28)
    f_l = ImageFont.truetype(FONT, 20)
    W = 1600
    PAD = 20
    y = 70
    items = []
    for title, group in [("S02 洗衣店主灯箱（白模固定 7.00 × 0.935 m = 7.49:1）", opts2),
                         ("S09 本书店招牌（白模固定 5.20 × 1.10 m = 4.73:1）", opts9)]:
        items.append(("hdr", title, None, y)); y += 44
        for lbl, im in group:
            rw = W - 2 * PAD
            rh = int(round(rw * im.height / im.width))
            items.append(("img", lbl, im.resize((rw, rh), Image.LANCZOS), y))
            y += rh + 42
        y += 16
    cv = Image.new("RGB", (W, y + 10), (36, 38, 42))
    dr = ImageDraw.Draw(cv)
    dr.text((PAD, 16), "不动 Gate 1 白模前提下：4 种比例与补边方案实图对照", font=f_t, fill=(255, 255, 255))
    for kind, txt, im, yy in items:
        if kind == "hdr":
            dr.text((PAD, yy), txt, font=f_t, fill=(255, 230, 120))
        else:
            dr.text((PAD, yy), txt, font=f_l, fill=(210, 230, 255))
            cv.paste(im, (PAD, yy + 28))
    cv.save(OUT, optimize=True)
    print("saved", OUT, cv.size)


if __name__ == "__main__":
    main()
