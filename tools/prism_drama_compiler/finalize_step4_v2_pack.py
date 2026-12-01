"""Encode Step 4 v2 Unity replay frames to 1080p30 H.264 MP4 and stitch keyframe + A/B comparison sheets."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FFMPEG = Path(r"D:\MOZA Pit House\bin\ffmpeg.exe")
BASE_DIR = Path(r"D:\283_World\_review_packs\drama_step4_v2_replay")
STEP3_DIR = Path(r"D:\283_World\_review_packs\drama_step3_replay\sample_standing\keyframes")

KEY_META = [
    (0,   "f000 (0.0s) | Shot 1 TwoShot FOV 20.0 (NearClip Pdesk)"),
    (120, "f120 (2.0s) | Shot 1 Micro-Dolly + Fuyuko Wave + FootIK"),
    (210, "f210 (3.5s) | Shot 2 Fuyuko BustUp FOV 16.0 Smile+Talk"),
    (255, "f255 (4.2s) | Shot 2 Fuyuko Peak Speech + 5ch Face"),
    (470, "f470 (7.8s) | Shot 3 Toru BustUp FOV 15.6 Smile+Reply"),
    (620, "f620 (10.3s)| Shot 4 Closing TwoShot FOV 19.5"),
]


def load_font(size: int):
    for name in ("segoeui.ttf", "arial.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def build_sheet(run_name: str, run_dir: Path, report: dict) -> Path:
    tw, th = 800, 450
    pad = 16
    hdr = 90
    cap_h = 34
    cols, rows = 3, 2
    sw = cols * tw + (cols + 1) * pad
    sh = hdr + rows * (th + cap_h) + (rows + 1) * pad

    canvas = Image.new("RGB", (sw, sh), (15, 23, 42))
    draw = ImageDraw.Draw(canvas)
    f_title = load_font(25)
    f_sub = load_font(16)
    f_cap = load_font(16)

    g09 = report["G09_Live"]
    g12 = report["G12"]
    g14 = report["G14"]
    tl_kb = report["timelineBytes"] / 1024.0
    draw.text(
        (pad, 10),
        f"PRISM Drama v2.0 (P0+P2+P3) — {run_name} | Timeline={tl_kb:.1f}KB (zero perFrame) | FootIK=ON | Pdesk=Visible+NearClip",
        fill=(248, 250, 252),
        font=f_title,
    )
    draw.text(
        (pad, 48),
        f"G09={g09['status']} (eye={g09['maxEyeYawDeg']}deg, boneDrift={g09['maxEyeBoneRotationDriftDeg']}deg) | "
        f"G12={g12['status']} (stretch={g12['maxSecondaryBoneStretchPct']}%, swayResets={report['clothSwayResetCalls']}) | "
        f"G14={g14['status']} (footDrift={g14['maxPlantedFootStepDriftM']}m) | Blinks={report['autoBlinkActiveFrames']}f | Interrupt={report['interactiveInterruptToOutVerified']}",
        fill=(125, 211, 252),
        font=f_sub,
    )

    for idx, (frame_no, label) in enumerate(KEY_META):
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


def build_ab_sheet(run_dir: Path) -> Path | None:
    pairs = [
        (STEP3_DIR / "key_f0000.png", run_dir / "keyframes" / "key_f0000.png", "Old Step3: 43deg Static Wide (Pdesk Hidden)", "New v2: 20deg Telephoto TwoShot (NearClip Pdesk)"),
        (STEP3_DIR / "key_f0240.png", run_dir / "keyframes" / "key_f0255.png", "Old Step3: Fuyuko Far Wide + Flat Face", "New v2: 16deg Fuyuko BustUp + 5ch Smile/Talk"),
        (STEP3_DIR / "key_f0495.png", run_dir / "keyframes" / "key_f0470.png", "Old Step3: Toru Far Wide Static", "New v2: 16deg Toru 3/4 BustUp + 5ch Smile/Talk"),
    ]
    if not all(a.exists() and b.exists() for a, b, _, _ in pairs):
        return None

    tw, th = 840, 472
    pad = 16
    hdr = 64
    cap_h = 32
    sw = 2 * tw + 3 * pad
    sh = hdr + 3 * (th + cap_h) + 4 * pad
    canvas = Image.new("RGB", (sw, sh), (15, 23, 42))
    draw = ImageDraw.Draw(canvas)
    f_title = load_font(24)
    f_cap = load_font(16)
    draw.text((pad, 16), "A/B Comparison: Step 3 (802KB perFrame + 43deg Wide)  vs  Step 4 v2 (20.5KB Events + PlayableGraph FootIK + 5ch Face + 16-20deg Telephoto)", fill=(248, 250, 252), font=f_title)

    for row_i, (p_old, p_new, lbl_old, lbl_new) in enumerate(pairs):
        y = hdr + pad + row_i * (th + cap_h + pad)
        for col_i, (path, lbl, bg) in enumerate(((p_old, lbl_old, (51, 65, 85)), (p_new, lbl_new, (14, 116, 144)))):
            x = pad + col_i * (tw + pad)
            im = Image.open(path).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
            canvas.paste(im, (x, y))
            draw.rectangle([x, y + th, x + tw, y + th + cap_h], fill=bg)
            draw.text((x + 10, y + th + 6), lbl, fill=(248, 250, 252), font=f_cap)

    out_path = BASE_DIR / "sample_standing_v2_vs_step3_AB.png"
    canvas.save(out_path, optimize=True)
    return out_path


def encode_mp4(run_name: str, run_dir: Path) -> Path:
    out_mp4 = BASE_DIR / f"{run_name}_1080p30.mp4"
    encoders = [
        ["-c:v", "h264_nvenc", "-preset", "p4", "-cq", "18"],
        ["-c:v", "h264_mf", "-b:v", "10M"],
        ["-c:v", "libopenh264", "-b:v", "10M"],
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
    run_name = "sample_standing_v2"
    run_dir = BASE_DIR / run_name
    rep_path = run_dir / f"{run_name}_step4_runtime_report.json"
    if not rep_path.exists():
        raise FileNotFoundError(rep_path)
    report = json.loads(rep_path.read_text(encoding="utf-8"))
    sheet = build_sheet(run_name, run_dir, report)
    ab = build_ab_sheet(run_dir)
    mp4 = encode_mp4(run_name, run_dir)
    print(f"[{run_name}] sheet={sheet} ({sheet.stat().st_size // 1024} KB) | ab={ab} | mp4={mp4} ({mp4.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
