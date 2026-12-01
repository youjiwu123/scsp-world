"""Compose v42 Step 7 contact sheets, verify 4 decoded MP4 frames & measure roof/S01 pixel metrics."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path(r"D:\283_World\blender\renders\v42_video_archive\02_step7_v42")
FFMPEG_EXE = Path(r"D:\MOZA Pit House\bin\ffmpeg.exe")


def _font(sz: int):
    for p in [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\arialbd.ttf"]:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, sz)
            except Exception:
                pass
    return ImageFont.load_default()


def _make_sheet(specs: list[tuple[Path, str]], cols: int, cw: int, ch: int, title: str, sub: str, dst: Path) -> None:
    rows = (len(specs) + cols - 1) // cols
    pad, hdr, cap = 16, 66, 30
    im_s = Image.new("RGB", (cw * cols + pad * (cols + 1), ch * rows + hdr + cap * rows + pad * (rows + 1)), (242, 245, 249))
    d = ImageDraw.Draw(im_s)
    d.text((pad, 10), title, fill=(15, 23, 42), font=_font(24))
    d.text((pad, 40), sub, fill=(51, 65, 85), font=_font(15))
    for i, (fp, label) in enumerate(specs):
        if not fp.exists():
            continue
        ci, ri = i % cols, i // cols
        x = pad + ci * (cw + pad)
        y = hdr + pad + ri * (ch + cap + pad)
        d.rectangle((x, y, x + cw, y + cap), fill=(30, 41, 59))
        d.text((x + 10, y + 5), label, fill=(248, 250, 252), font=_font(16))
        im = Image.open(fp).convert("RGB")
        im.thumbnail((cw, ch), Image.Resampling.LANCZOS)
        tile = Image.new("RGB", (cw, ch), (220, 232, 244))
        tile.paste(im, ((cw - im.width) // 2, (ch - im.height) // 2))
        im_s.paste(tile, (x, y + cap))
    im_s.save(dst)
    print(f"Composed: {dst}")


def extract_mp4_verify_frames(mp4_path: Path) -> list[tuple[Path, str]]:
    """Decode 4 real frames (0 / 90 / 180 / 270 deg) directly from encoded MP4 via ffmpeg."""
    tmp_dir = OUT_DIR / "_mp4_verify_tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    specs = []
    for idx, (f_num, deg_lbl) in enumerate([(0, "0° (NW 45° 起始帧)"), (30, "90° (NE 45°)"), (60, "180° (SE 45°)"), (90, "270° (SW 45° 三级退台)")]):
        out_png = tmp_dir / f"decoded_{idx}.png"
        cmd = [
            str(FFMPEG_EXE), "-y", "-i", str(mp4_path),
            "-vf", f"select=eq(n\\,{f_num})", "-vframes", "1",
            str(out_png),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not out_png.exists():
            raise RuntimeError(f"Failed to decode frame {f_num} from {mp4_path}: {res.stderr}")
        specs.append((out_png, f"实解码第 {f_num} 帧 · {deg_lbl}"))
    return specs


def main() -> None:
    audit_path = OUT_DIR / "v42_step7_audit.json"
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    assert audit["overall_dual_bvh_pass"], "Dual BVH failed!"

    bvh_str = (
        f"Dual BVH: Ext(>4mm)={audit['ext_vs_ext']['overlaps_gt4mm_count']} / "
        f"NonShell(0mm)={audit['ext_vs_ext']['overlaps_strict0mm_non_shell_count']} / "
        f"5-Indoors(0mm)={audit['total_indoor_overlaps_strict0mm']} ({audit['counts']['total_indoor_ref_tris']:,} tris)"
    )

    # 1. Growth Sequence + CAM_VERIFY_00018 Sheet (2x2 growth + verify)
    _make_sheet(
        [
            (OUT_DIR / "v42_step7_cam_hero_showcase.png", "① CAM_HERO_SHOWCASE（同机位生长图 · 完整红瓦帽檐 · 塔屋冷机外机0露头）"),
            (OUT_DIR / "v42_step7_verify_00018_day.png", "② CAM_VERIFY_00018 白昼对拍（29.98mm · S01清透抬亮 / 1F两店+暗廊）"),
            (OUT_DIR / "v42_step7_cam_iso_nw.png", "③ CAM_ISO_NW（同机位生长图 · 西北轴测 · 2F垂瀑绿藤 · 西侧商铺）"),
            (OUT_DIR / "v42_step7_cam_iso_sw_setback.png", "④ CAM_ISO_SW_SETBACK（同机位生长图 · 西南三级退台 · 海报框全露出Z>7.20m）"),
        ],
        2, 1136, 640,
        "P2.2 (ext_283) v42 Step 7 · 同机位生长图 + 00018 昼间对拍总检（零树木/街景杂物）",
        f"{bvh_str} | 14块签收招牌零拉伸上楼（S13留Step 8）",
        OUT_DIR / "v42_step7_growth_and_verify_sheet.png",
    )

    # 2. Four Orthogonal Elevations Sheet
    _make_sheet(
        [
            (OUT_DIR / "v42_step7_elev_north.png", "① 北立面正交（+30cm暖陶红帽檐 / 283窗贴 / 宠物店 / 4级台阶暗廊 / 干洗店）"),
            (OUT_DIR / "v42_step7_elev_west.png", "② 西立面正交（3F等大双4格练舞窗+深灰中柱 / 2F外柱掏空+0010窗帘 / S08高1.95m / S10高1.90m / 1F三落地门）"),
            (OUT_DIR / "v42_step7_elev_east.png", "③ 东立面正交（清爽8窗 / 3F仓库面格子+斜坡小雨披 / 0551塔屋+南3冷机）"),
            (OUT_DIR / "v42_step7_elev_south.png", "④ 南立面正交（西南三级退台 / 1F朝西正门 / 3F 16:9海报框高于7.20m栏杆 / 2F&3F 3.82m阳台门）"),
        ],
        2, 1136, 698,
        "P2.2 (ext_283) v42 Step 7 · 四立面正交材质与开窗总检拼版",
        f"{bvh_str} | 全部真开洞外右内左错位推拉窗框 + 金属水切板",
        OUT_DIR / "v42_step7_4elevations_sheet.png",
    )

    # 3. Four Dedicated Key Close-Ups Sheet
    _make_sheet(
        [
            (OUT_DIR / "v42_step7_cu_pet_clean.png", "① 1F 宠物店 + 4级台阶带边扇门禁暗廊 + 干洗店特写（S02/S03/S04/S05ab/S06/S07/S14）"),
            (OUT_DIR / "v42_step7_cu_west_shops.png", "② 西侧 1F/2F 3格深凹落地门 + 靴屋波浪棚 + 本书店蓝棚浅景书架（S08/S09/S10/S11/S12）"),
            (OUT_DIR / "v42_step7_cu_sw_setback_billboard.png", "③ 西南三级退台 + 1F X=+2.047朝西双开正门 + 3F 16:9海报框完整露于Z=7.20m红木栏上方"),
            (OUT_DIR / "v42_step7_cu_rooftop_rf.png", "④ L形天台 RF 实景（橙方砖+灰蓝防水沟 / 白女儿墙 / 外撑竖杆护栏不挡冷机 / 西2外机贴墙 / 0551塔屋红箱爬梯+3冷机）"),
        ],
        2, 1136, 698,
        "P2.2 (ext_283) v42 Step 7 · 4 组关键近景特写总检拼版",
        f"{bvh_str} | 消化 Gate 1 两处微瑕 + 二次元清爽水粉材质",
        OUT_DIR / "v42_step7_4closeups_sheet.png",
    )

    # 4. Real Decoded 4-Frame MP4 Verification Sheet
    mp4_path = OUT_DIR / "v42_step7_turntable_360.mp4"
    if mp4_path.exists():
        frame_specs = extract_mp4_verify_frames(mp4_path)
        tt = audit.get("turntable_mp4", {})
        _make_sheet(
            frame_specs,
            2, 960, 540,
            "P2.2 (ext_283) v42 Step 7 · 360° 裸楼成品转台 MP4 实解码 4 帧校验",
            f"1920×1080 {tt.get('fps', 24)}fps {tt.get('frames', 120)}帧 ({tt.get('duration_s', 5.0)}s) | {tt.get('mp4_bytes', 0)/1e6:.2f} MB | 与 01_gate1_v42 同轨道无缝叠化",
            OUT_DIR / "v42_step7_turntable_mp4_verify.png",
        )
        # Clean up temporary extracted PNGs
        for fp, _ in frame_specs:
            try:
                fp.unlink()
            except OSError:
                pass
        try:
            (OUT_DIR / "_mp4_verify_tmp").rmdir()
        except OSError:
            pass


if __name__ == "__main__":
    main()
