"""Stitch the 4 Unity Step 2 camera preview PNGs into a clean labeled 2x2 contact sheet."""
from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path(r"D:\283_World\_review_packs\drama_step2_audit")
SHOTS = [
    ("unity_shot1_standing_window_front.png", "1) sample_standing — living_window_front (Office_pdesk hidden) | Fuyuko wave + Smile, Toru listen"),
    ("unity_shot2_walkin_start_window_front.png", "2) sample_walkin START f=0 — living_window_front | Toru enters west (-0.82, 0.24) via hipsCurve"),
    ("unity_shot3_walkin_arrived_window_front.png", "3) sample_walkin ARRIVED f=240 — living_window_front | Toru at greet_stop (0.02, 0.44), Fuyuko waves"),
    ("unity_shot4_standing_two_shot_ref.png", "4) Reference: living_two_shot (Office_pdesk visible) | Same standing pose for A/B framing audit"),
]


def load_font(size: int):
    for name in ("segoeui.ttf", "arial.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def main() -> None:
    tile_w, tile_h = 1280, 720
    pad = 18
    hdr = 64
    cap_h = 36
    sheet_w = tile_w * 2 + pad * 3
    sheet_h = hdr + (tile_h + cap_h) * 2 + pad * 3

    canvas = Image.new("RGB", (sheet_w, sheet_h), (15, 23, 42))
    draw = ImageDraw.Draw(canvas)
    f_title = load_font(28)
    f_cap = load_font(19)

    draw.text(
        (pad, 16),
        "PRISM Drama Step 2 — Unity 283 Office Real-Engine Camera & Placement Audit (living_window_front vs living_two_shot)",
        fill=(248, 250, 252),
        font=f_title,
    )

    for idx, (fname, caption) in enumerate(SHOTS):
        p = OUT_DIR / fname
        if not p.exists():
            raise FileNotFoundError(f"Missing Unity capture: {p}")
        img = Image.open(p).convert("RGB").resize((tile_w, tile_h), Image.Resampling.LANCZOS)
        col = idx % 2
        row = idx // 2
        x = pad + col * (tile_w + pad)
        y = hdr + pad + row * (tile_h + cap_h + pad)
        canvas.paste(img, (x, y))
        draw.rectangle([x, y + tile_h, x + tile_w, y + tile_h + cap_h], fill=(30, 41, 59))
        draw.text((x + 12, y + tile_h + 7), caption, fill=(226, 232, 240), font=f_cap)

    out_path = OUT_DIR / "step2_unity_camera_preview.png"
    canvas.save(out_path, optimize=True)
    print("Wrote:", out_path)


if __name__ == "__main__":
    main()
