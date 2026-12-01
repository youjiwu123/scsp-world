"""Encode Step 3 Unity replay frames to H.264 MP4 and stitch 3x2 labeled keyframe contact sheets."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FFMPEG = Path(r"D:\MOZA Pit House\bin\ffmpeg.exe")
BASE_DIR = Path(r"D:\283_World\_review_packs\drama_step3_replay")

RUN_META = {
    "sample_standing": [
        (0,   "f000 (0.0s) | V-Shape 3/4 Stand, Reset"),
        (35,  "f035 (0.6s) | eyesFirst 24f Lead -> _IrisUV"),
        (130, "f130 (2.2s) | Fuyuko wavehands01_in"),
        (240, "f240 (4.0s) | Fuyuko Wave+Smile+Speech"),
        (360, "f360 (6.0s) | Toru 00_Yes Nod+Reply"),
        (495, "f495 (8.2s) | Toru Smile+Speech Finish"),
    ],
    "sample_walkin": [
        (0,   "f000 (0.0s) | Toru West Entry hipsCurve"),
        (48,  "f048 (0.8s) | Toru Mid-Stride + eyesFirst"),
        (135, "f135 (2.2s) | Toru Arrived greet_stop (V-3/4)"),
        (240, "f240 (4.0s) | Fuyuko Wave+Smile+Greet"),
        (420, "f420 (7.0s) | Toru 00_Yes Nod+Reply"),
        (540, "f540 (9.0s) | Toru Smile+Dialogue End"),
    ],
}


def load_font(size: int):
    for name in ("segoeui.ttf", "arial.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def build_sheet(run_name: str, run_dir: Path, report: dict) -> Path:
    items = RUN_META[run_name]
    tw, th = 800, 450
    pad = 16
    hdr = 82
    cap_h = 34
    cols, rows = 3, 2
    sw = cols * tw + (cols + 1) * pad
    sh = hdr + rows * (th + cap_h) + (rows + 1) * pad

    canvas = Image.new("RGB", (sw, sh), (15, 23, 42))
    draw = ImageDraw.Draw(canvas)
    f_title = load_font(26)
    f_sub = load_font(17)
    f_cap = load_font(17)

    g12 = report["G12"]
    g14 = report["G14"]
    draw.text((pad, 12), f"PRISM Drama Step 3 Live Unity Replay — {run_name} (V-Shaped 3/4 Staging, living_window_front)", fill=(248, 250, 252), font=f_title)
    draw.text(
        (pad, 48),
        f"Live G12={g12['status']} (secondaryStretch={g12['maxSecondaryBoneStretchPct']}%, eyeBoneDrift={g12['maxEyeBoneRotationDriftDeg']}deg, links={g12['secondaryBoneLinksChecked']}) | "
        f"Live G14={g14['status']} (plantedFootDrift={g14['maxPlantedFootStepDriftM']}m, lowFootY={g14['minLowestFootBoneYRelGroundM']}..{g14['maxLowestFootBoneYRelGroundM']}m)",
        fill=(125, 211, 252),
        font=f_sub,
    )

    for idx, (frame_no, label) in enumerate(items):
        p = run_dir / "keyframes" / f"key_f{frame_no:04d}.png"
        if not p.exists():
            raise FileNotFoundError(p)
        im = Image.open(p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        c = idx % cols
        r = idx // cols
        x = pad + c * (tw + pad)
        y = hdr + pad + r * (th + cap_h + pad)
        canvas.paste(im, (x, y))
        draw.rectangle([x, y + th, x + tw, y + th + cap_h], fill=(30, 41, 59))
        draw.text((x + 10, y + th + 6), label, fill=(226, 232, 240), font=f_cap)

    out_path = BASE_DIR / f"{run_name}_keyframes_sheet.png"
    canvas.save(out_path, optimize=True)
    return out_path


def encode_mp4(run_name: str, run_dir: Path) -> Path:
    out_mp4 = BASE_DIR / f"{run_name}_preview_720p30.mp4"
    encoders = [
        ["-c:v", "h264_nvenc", "-preset", "p4", "-cq", "19"],
        ["-c:v", "h264_mf", "-b:v", "6M"],
        ["-c:v", "libopenh264", "-b:v", "6M"],
    ]
    last_err = ""
    for enc_args in encoders:
        cmd = [
            str(FFMPEG), "-y",
            "-framerate", "30",
            "-i", str(run_dir / "frames" / "f_%04d.jpg"),
            *enc_args,
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(out_mp4),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode == 0:
            return out_mp4
        last_err = res.stderr[-500:]
    raise RuntimeError(f"ffmpeg failed for {run_name}: {last_err}")


def main() -> None:
    for run_name in ("sample_standing", "sample_walkin"):
        run_dir = BASE_DIR / run_name
        rep_path = run_dir / f"{run_name}_step3_runtime_report.json"
        if not rep_path.exists():
            raise FileNotFoundError(rep_path)
        report = json.loads(rep_path.read_text(encoding="utf-8"))
        sheet = build_sheet(run_name, run_dir, report)
        mp4 = encode_mp4(run_name, run_dir)
        print(f"[{run_name}] sheet={sheet} ({sheet.stat().st_size//1024} KB) | mp4={mp4} ({mp4.stat().st_size//1024} KB)")


if __name__ == "__main__":
    main()
