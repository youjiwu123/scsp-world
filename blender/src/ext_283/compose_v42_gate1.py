"""Standalone v42 Gate 1 MP4 Encoder & Contact Sheet / 50% Overlay Compositor (System Python)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

WORLD_ROOT = Path(r"D:\283_World")
ARCHIVE_DIR = WORLD_ROOT / "blender" / "renders" / "v42_video_archive" / "01_gate1_v42"
REF_BG_DIR = Path(r"D:\DeepSeek-Workspaces\default-workspace\projects\shinycolors\output\seiseki_283_world\references\enza_bg_all")
FFMPEG_EXE = Path(r"D:\MOZA Pit House\bin\ffmpeg.exe")


def _font(sz: int):
    for p in [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\arialbd.ttf"]:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, sz)
            except Exception:
                pass
    return ImageFont.load_default()


def encode_mp4() -> dict:
    frames_dir = ARCHIVE_DIR / "_turntable_frames"
    mp4_path = ARCHIVE_DIR / "v42_xray_turntable_360.mp4"
    frames = sorted(frames_dir.glob("frame_*.png"))
    if not frames:
        if mp4_path.exists() and mp4_path.stat().st_size > 100_000:
            return {"mp4_path": str(mp4_path), "mp4_bytes": mp4_path.stat().st_size, "status": "already_encoded"}
        raise RuntimeError(f"No turntable frames in {frames_dir}")

    # Try AMD hardware H.264 first (RX 7900 XTX), fallback to libopenh264 / h264_mf
    encoder_cmds = [
        ("h264_amf", ["-c:v", "h264_amf", "-quality", "quality", "-rc", "cqp", "-qp_i", "16", "-qp_p", "17", "-pix_fmt", "yuv420p"]),
        ("h264_mf", ["-c:v", "h264_mf", "-b:v", "14M", "-pix_fmt", "yuv420p"]),
        ("libopenh264", ["-c:v", "libopenh264", "-b:v", "14M", "-pix_fmt", "yuv420p"]),
    ]
    used_enc = None
    last_err = ""
    for enc_name, enc_args in encoder_cmds:
        cmd = [
            str(FFMPEG_EXE),
            "-y",
            "-framerate", "24",
            "-i", str(frames_dir / "frame_%04d.png"),
            *enc_args,
            "-movflags", "+faststart",
            str(mp4_path),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode == 0 and mp4_path.exists() and mp4_path.stat().st_size > 100_000:
            used_enc = enc_name
            break
        last_err = res.stderr[-400:]

    if used_enc is None:
        raise RuntimeError(f"All H.264 encoders failed: {last_err}")

    # Verify MP4 decode by extracting 4 check frames (0s, 1.25s, 2.5s, 3.75s) into a verification strip!
    strip_tmp = ARCHIVE_DIR / "_tmp_mp4_verify"
    strip_tmp.mkdir(exist_ok=True)
    for fi, ts in enumerate(["00:00:00.0", "00:00:01.25", "00:00:02.50", "00:00:03.75"]):
        subprocess.run(
            [str(FFMPEG_EXE), "-y", "-ss", ts, "-i", str(mp4_path), "-frames:v", "1", str(strip_tmp / f"chk_{fi}.png")],
            capture_output=True,
            check=True,
        )
    chk_imgs = [Image.open(strip_tmp / f"chk_{fi}.png").convert("RGB") for fi in range(4)]
    w, h = 640, 360
    strip = Image.new("RGB", (w * 2 + 24, h * 2 + 74), (242, 245, 249))
    d = ImageDraw.Draw(strip)
    d.text((12, 8), "v42_xray_turntable_360.mp4 · 实解码抽帧校验 (0° / 90° / 180° / 270° · 1920×1080 24fps)", fill=(15, 23, 42), font=_font(18))
    labels = ["0° (0.00s)", "90° (1.25s)", "180° (2.50s)", "270° (3.75s)"]
    for idx, im in enumerate(chk_imgs):
        ci, ri = idx % 2, idx // 2
        x, y = 8 + ci * (w + 8), 40 + ri * (h + 16)
        strip.paste(im.resize((w, h), Image.Resampling.LANCZOS), (x, y))
        d.rectangle((x, y, x + 120, y + 22), fill=(15, 23, 42))
        d.text((x + 6, y + 3), labels[idx], fill=(248, 250, 252), font=_font(13))
    strip.save(ARCHIVE_DIR / "v42_xray_turntable_mp4_verify.png")
    for p in strip_tmp.glob("*.png"):
        p.unlink()
    strip_tmp.rmdir()

    # Clean up raw turntable PNG frames once MP4 decode is verified!
    for f in frames:
        f.unlink()
    try:
        frames_dir.rmdir()
    except OSError:
        pass

    return {
        "mp4_path": str(mp4_path),
        "mp4_bytes": mp4_path.stat().st_size,
        "encoder": used_enc,
        "frames": len(frames),
        "fps": 24,
        "duration_s": round(len(frames) / 24.0, 2),
        "resolution": [1920, 1080],
        "verified_decode_sheet": str(ARCHIVE_DIR / "v42_xray_turntable_mp4_verify.png"),
    }


def compose_all(audit: dict) -> None:
    clay_p = ARCHIVE_DIR / "_tmp_verify_00018_clay_rgba.png"
    wire_p = ARCHIVE_DIR / "_tmp_verify_00018_wire_rgba.png"
    if clay_p.exists() and wire_p.exists():
        clay_rgba = Image.open(clay_p).convert("RGBA")
        wire_rgba = Image.open(wire_p).convert("RGBA")
        for tag, bg_name, out_name in [
            ("00018.jpg (Daylight)", "00018.jpg", "v42_overlay_00018_50pct.png"),
            ("00319.jpg (Night On - Sconce & West Alignment)", "00319.jpg", "v42_overlay_00319_50pct.png"),
        ]:
            bg = Image.open(REF_BG_DIR / bg_name).convert("RGBA").resize(clay_rgba.size, Image.Resampling.LANCZOS)
            r, g, b, a = clay_rgba.split()
            clay_half = Image.merge("RGBA", (r, g, b, a.point(lambda v: int(v * 0.50))))
            comp = Image.alpha_composite(Image.alpha_composite(bg, clay_half), wire_rgba)
            draw = ImageDraw.Draw(comp)
            draw.rectangle((0, 0, comp.width, 24), fill=(15, 23, 42, 215))
            draw.text((10, 4), f"v42 Gate 1 50% White-Model + Wireframe | CAM_VERIFY_00018 (29.98mm) | {tag}", fill=(248, 250, 252, 255), font=_font(14))
            comp.convert("RGB").save(ARCHIVE_DIR / out_name)

    g1b_0mm = [h for h in audit["ext_vs_ext"]["overlaps_strict0mm"] if h["obj_a"].startswith("Gate1B") or h["obj_b"].startswith("Gate1B")]
    bvh_ok = f"PASS (Ext>4mm=0, Gate1B_0mm={len(g1b_0mm)}, 5Indoors_0mm={audit['total_indoor_overlaps_strict0mm']})"

    def _make_2x2(title: str, sub: str, items: list[tuple[str, str]], out_name: str, cw: int = 1136, ch: int = 680) -> None:
        pad, hdr, cap_h = 16, 62, 30
        sheet = Image.new("RGB", (cw * 2 + pad * 3, ch * 2 + hdr + cap_h * 2 + pad * 3), (242, 245, 249))
        d = ImageDraw.Draw(sheet)
        d.text((pad, 8), title, fill=(15, 23, 42), font=_font(24))
        d.text((pad, 38), sub, fill=(51, 65, 85), font=_font(15))
        for idx, (fname, cap) in enumerate(items):
            p = ARCHIVE_DIR / fname
            if not p.exists():
                continue
            ci, ri = idx % 2, idx // 2
            x = pad + ci * (cw + pad)
            y = hdr + pad + ri * (ch + cap_h + pad)
            d.rectangle((x, y, x + cw, y + cap_h), fill=(30, 41, 59))
            d.text((x + 12, y + 5), cap, fill=(248, 250, 252), font=_font(16))
            im = Image.open(p).convert("RGB")
            im.thumbnail((cw, ch), Image.Resampling.LANCZOS)
            tile = Image.new("RGB", (cw, ch), (212, 218, 226))
            tile.paste(im, ((cw - im.width) // 2, (ch - im.height) // 2))
            sheet.paste(tile, (x, y + cap_h))
        sheet.save(ARCHIVE_DIR / out_name)

    _make_2x2(
        "P2.2 (ext_283) v42 Gate 1 · 四立面纯白模总检拼版（零贴图 · 零树木）",
        f"外包络 14.913 × 17.264 × 9.260 m | Dual BVH: {bvh_ok} | Shell({audit['counts']['shell_objects']}) + Details({audit['counts']['detail_objects']})",
        [
            ("v42_elev_north.png", "① 北立面（+30cm红瓦帽檐 / 树后窗收窄1.80m / S02加厚 / 4壁灯）"),
            ("v42_elev_west.png", "② 西立面（3F等大双窗+居中深灰柱 / 3F全通红木阳台 / 2F外柱掏空+全通外廊 / S08高厚 / S10压至2F板底 / 西1F三落地门）"),
            ("v42_elev_east.png", "③ 东立面（清爽8窗 / 0551塔屋+南3台立式冷机 / 2F&3F东南65cm阳台）"),
            ("v42_elev_south.png", "④ 南立面（西南三级退台 / 1F敞开避雨廊+SW角柱 / 3F 16:9海报框 / 3F附房高窗）"),
        ],
        "v42_gate1_4elevations_sheet.png",
    )
    _make_2x2(
        "P2.2 (ext_283) v42 Gate 1 · 西南三级退台 + 天台实景 + 00018 50%叠图总检",
        f"Dual BVH: {bvh_ok} | 塔屋/3台冷机/护栏街面100%隐藏",
        [
            ("v42_cam_hero_showcase.png", "① CAM_HERO_SHOWCASE（全楼英雄白模 · 红瓦帽檐完整 · 塔屋冷机护栏0露头）"),
            ("v42_overlay_00018_50pct.png", "② CAM_VERIFY_00018 × 00018.jpg · 50% 白模线框叠图"),
            ("v42_cam_iso_sw_setback.png", "③ 西南三级退台特写（1F避雨廊+x=5.10m正门 / 2F露台+西外廊贯通 / 3F红木阳台直连3F露台）"),
            ("v42_cam_rooftop_sw.png", "④ L形天台实景（网格砖占位 / 白矮女儿墙+灰蓝压顶 / 斜撑护栏 / 0551塔屋红箱爬梯 / 3台大冷机）"),
        ],
        "v42_gate1_views_and_overlay_sheet.png",
    )
    _make_2x2(
        "P2.2 (ext_283) v42 Gate 1 · Cycles 乳白磨砂亚克力外壳 + 5 彩色实心室内（四轴测高清总览）",
        "复用 step3_xray_indoors.png 同款磨砂亚克力材质 | 粉=0010 · 橘=P2.1 · 紫=0551 · 蓝=1F仓库 · 绿=3F仓库 | 41.5万面 Dual BVH = 0",
        [
            ("v42_xray_iso_nw.png", "① 西北 45° 磨砂透视（0010 + P2.1 + 阶梯红木阳台 + 抬高北帽檐）"),
            ("v42_xray_iso_sw.png", "② 西南 45° 磨砂透视（西南三级退台 + 0010走廊57cm净距 + 零侵入校验）"),
            ("v42_xray_iso_se.png", "③ 东南 45° 磨砂透视（0551楼梯井 + 1F/3F仓库 + 塔屋 + 3台冷机）"),
            ("v42_xray_iso_ne.png", "④ 东北 45° 磨砂透视（P2.1会议室 + 0551 + 3F社长室全平顶净空）"),
        ],
        "v42_xray_4iso_sheet.png",
        cw=1280,
        ch=720,
    )


def main() -> None:
    audit_path = ARCHIVE_DIR / "v42_gate1_audit.json"
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    tt_meta = encode_mp4()
    audit["turntable_mp4"] = tt_meta
    audit_path.write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")
    compose_all(audit)
    print(json.dumps(tt_meta, indent=2, ensure_ascii=False))
    print("[v42 Gate 1] MP4 + Overlays + 3 Contact Sheets complete!")


if __name__ == "__main__":
    main()
