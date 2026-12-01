"""Encode Fuyuko 283 Office dance frames to H.264 MP4 and stitch 3x2 labeled keyframe sheet."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FFMPEG = Path(r"D:\MOZA Pit House\bin\ffmpeg.exe")
BASE_DIR = Path(r"D:\283_World\_review_packs\drama_step3_replay")
DANCE_DIR = BASE_DIR / "office_dance_fuyuko"


def load_font(size: int):
    for name in ("segoeui.ttf", "arial.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def main() -> None:
    rep_path = DANCE_DIR / "office_dance_measure_and_report.json"
    rep = json.loads(rep_path.read_text(encoding="utf-8"))
    keys = [int(k) for k in rep["keyFramesCaptured"]]

    tw, th = 800, 450
    pad = 16
    hdr = 84
    cap_h = 34
    cols, rows = 3, 2
    sw = cols * tw + (cols + 1) * pad
    sh = hdr + rows * (th + cap_h) + (rows + 1) * pad

    canvas = Image.new("RGB", (sw, sh), (15, 23, 42))
    draw = ImageDraw.Draw(canvas)
    f_title = load_font(25)
    f_sub = load_font(17)
    f_cap = load_font(17)

    b = rep["worldHipsBoundsXZ"]
    g12 = rep["G12"]
    draw.text(
        (pad, 12),
        f"PRISM 283 Office Dance Test — Fuyuko (18/718001) | {rep['selectedClip']} ({rep['selectedUnit']})",
        fill=(248, 250, 252),
        font=f_title,
    )
    draw.text(
        (pad, 48),
        f"Footprint XZ={b['spanXM']:.2f}m x {b['spanZM']:.2f}m | InOfficeAisle={rep['stayedInOfficeAisle']} | InFrame={rep['stayedInCameraFrame']} (u={rep['viewportURange'][0]}..{rep['viewportURange'][1]}) | G12={g12['status']} (stretch={g12['maxSecondaryBoneStretchPct']}%)",
        fill=(134, 239, 172) if (rep["stayedInOfficeAisle"] and rep["stayedInCameraFrame"]) else (252, 165, 165),
        font=f_sub,
    )

    for idx, fno in enumerate(keys[:6]):
        p = DANCE_DIR / "keyframes" / f"key_f{fno:04d}.png"
        im = Image.open(p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        c = idx % cols
        r = idx // cols
        x = pad + c * (tw + pad)
        y = hdr + pad + r * (th + cap_h + pad)
        canvas.paste(im, (x, y))
        draw.rectangle([x, y + th, x + tw, y + th + cap_h], fill=(30, 41, 59))
        draw.text((x + 10, y + th + 6), f"f{fno:04d} ({fno/60.0:.1f}s) | {rep['selectedClip']}", fill=(226, 232, 240), font=f_cap)

    out_sheet = BASE_DIR / "office_dance_fuyuko_keyframes_sheet.png"
    canvas.save(out_sheet, optimize=True)

    out_mp4 = BASE_DIR / "office_dance_fuyuko_720p30.mp4"
    encoders = [
        ["-c:v", "h264_nvenc", "-preset", "p4", "-cq", "19"],
        ["-c:v", "h264_mf", "-b:v", "6M"],
        ["-c:v", "libopenh264", "-b:v", "6M"],
    ]
    for enc_args in encoders:
        cmd = [
            str(FFMPEG), "-y",
            "-framerate", "30",
            "-i", str(DANCE_DIR / "frames" / "f_%04d.jpg"),
            *enc_args,
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(out_mp4),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode == 0:
            break
    else:
        raise RuntimeError("ffmpeg encoding failed for office dance")

    print(f"Dance sheet={out_sheet} ({out_sheet.stat().st_size//1024} KB) | mp4={out_mp4} ({out_mp4.stat().st_size//1024} KB)")


if __name__ == "__main__":
    main()
