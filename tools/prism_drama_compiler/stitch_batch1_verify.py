"""Stitch Batch 1 10-shot verification pack: 00 Ref-vs-Ours side-by-side + 2x5 contact sheet."""
from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

USER_REF = Path(r"<USER_HOME>\.gemini\antigravity\brain\c6852126-c1a0-4e29-8416-7d892e06524a\.user_uploaded\media_1795705445925_753ae2cd.jpg")
BASE = Path(r"D:\283_World\_review_packs\batch1_fix_verify")
RAW = BASE / "raw"

ITEMS = [
    ("00_Kitchen_Camera_Match.png", "00 Mano | P6:来,摆个姿势! F1:试着微笑 [Cam+Bag+Shadow]"),
    ("B01_Mano_BOWG_Full.png",      "B01 Mano | P2:充满活力 F1:试着微笑 [Hairwear+Shadow]"),
    ("B02_Mano_BOWG_Head.png",      "B02 Mano Head | Hairwear + Armpit Check"),
    ("B03_Meguru_RMPG_Full.png",    "B03 Meguru | P4:摆剪刀手 F8:笑容再大一点 [WhiteRShoe+Clips]"),
    ("B04_Yuika_Glasses_Full.png",  "B04 Yuika | P6:来,摆个姿势! F1:试着微笑 [OpenEye+Lenses]"),
    ("B05_Yuika_Glasses_Head.png",  "B05 Yuika Head | Per-Chara Open Smile + Lens Glint"),
    ("B06_Kaho_PTBT_Full.png",      "B06 Kaho | P2:充满活力 F2:试着笑出来 [Per-Chara Laugh]"),
    ("B07_Rinze_School_Full.png",   "B07 Rinze | P0:自然的感觉 F1:试着微笑 [Slippers+Sakura]"),
    ("B08_Toru_Jersey_Full.png",    "B08 Toru | P5:眺望远方 F0:自然的感觉 [Slippers Only]"),
    ("B09_Koito_WYRF_Full.png",     "B09 Koito | P3:手贴脸颊 F1:试着微笑 [Twintail+Star+WhiteShoe]"),
]


def font(sz: int):
    for n in ("msyh.ttc", "simhei.ttf", "segoeui.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(n, sz)
        except OSError:
            continue
    return ImageFont.load_default()


def main() -> None:
    # 1. Side-by-side 00 Camera Match
    ref = Image.open(USER_REF).convert("RGB").resize((1024, 1024), Image.Resampling.LANCZOS)
    ours = Image.open(RAW / "00_Kitchen_Camera_Match.png").convert("RGB").resize((1024, 1024), Image.Resampling.LANCZOS)
    pad = 20
    hdr = 64
    cmp_img = Image.new("RGB", (1024 * 2 + pad * 3, 1024 + hdr + pad * 2), (18, 22, 30))
    d = ImageDraw.Draw(cmp_img)
    ft = font(26)
    fc = font(18)
    d.text((pad, 16), "Batch 1 Fix Verify — 00 Kitchen Camera Match (Pitch+FOV + DropShadow + PaperBag + Hairwear)", fill=(248, 250, 252), font=ft)
    cmp_img.paste(ref, (pad, hdr))
    cmp_img.paste(ours, (pad * 2 + 1024, hdr))
    cmp_img.save(BASE / "00_BATCH1_CAMERA_MATCH.png", optimize=True)

    # 2. 2x5 Contact Sheet
    tw, th = 540, 720
    cap = 34
    cols, rows = 5, 2
    sw = cols * tw + (cols + 1) * pad
    sh = hdr + rows * (th + cap) + (rows + 1) * pad
    sheet = Image.new("RGB", (sw, sh), (18, 22, 30))
    sd = ImageDraw.Draw(sheet)
    sd.text((pad, 16), "Batch 1 Assembly/Scene/Face Fix Verify — Compact 10-Shot Diagnostic Pack (Zero Shader Changes)", fill=(248, 250, 252), font=ft)

    for idx, (fname, label) in enumerate(ITEMS):
        im = Image.open(RAW / fname).convert("RGB")
        # Fit preserving aspect ratio centered on dark slate
        im.thumbnail((tw, th), Image.Resampling.LANCZOS)
        tile = Image.new("RGB", (tw, th), (24, 30, 42))
        tile.paste(im, ((tw - im.width) // 2, (th - im.height) // 2))
        c, r = idx % cols, idx // cols
        x = pad + c * (tw + pad)
        y = hdr + pad + r * (th + cap + pad)
        sheet.paste(tile, (x, y))
        sd.rectangle([x, y + th, x + tw, y + th + cap], fill=(30, 41, 59))
        sd.text((x + 8, y + th + 7), label, fill=(226, 232, 240), font=fc)

    sheet.save(BASE / "01_BATCH1_10SHOT_VERIFY_SHEET.png", optimize=True)
    print("Stitched Batch 1 sheets in:", BASE)


if __name__ == "__main__":
    main()
