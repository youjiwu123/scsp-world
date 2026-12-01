"""Compose v42 Step 8 Rework delivery sheets:
  1. v42_step8_00018_compare_sheet.png     (00018.jpg same-camera comparison + bottom street-strip zoom + CAM_HERO_SHOWCASE!)
  2. v42_step8_street_4closeups_sheet.png  (1:1 street-photo 4-panel close-up: Curb/Tactile Corner, Vending/Crates, West Alley, East Curb/Utility)
  3. v42_step8_turntable_mp4_verify.png    (Real ffmpeg 4-frame decoded verification of 1080p 360-deg turntable MP4)
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path(r"D:\283_World\blender\renders\v42_video_archive\03_step8_v42")
REF_00018 = Path(r"D:\DeepSeek-Workspaces\default-workspace\projects\shinycolors\output\seiseki_283_world\references\enza_bg_all\00018.jpg")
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
    pad, hdr, cap = 16, 68, 32
    im_s = Image.new("RGB", (cw * cols + pad * (cols + 1), ch * rows + hdr + cap * rows + pad * (rows + 1)), (242, 245, 249))
    d = ImageDraw.Draw(im_s)
    d.text((pad, 10), title, fill=(15, 23, 42), font=_font(24))
    d.text((pad, 42), sub, fill=(51, 65, 85), font=_font(15))
    for i, (fp, label) in enumerate(specs):
        if not fp.exists():
            continue
        ci, ri = i % cols, i // cols
        x = pad + ci * (cw + pad)
        y = hdr + pad + ri * (ch + cap + pad)
        d.rectangle((x, y, x + cw, y + cap), fill=(30, 41, 59))
        d.text((x + 10, y + 6), label, fill=(248, 250, 252), font=_font(16))
        im = Image.open(fp).convert("RGB")
        im.thumbnail((cw, ch), Image.Resampling.LANCZOS)
        tile = Image.new("RGB", (cw, ch), (220, 232, 244))
        tile.paste(im, ((cw - im.width) // 2, (ch - im.height) // 2))
        im_s.paste(tile, (x, y + cap))
    im_s.save(dst)
    print(f"Composed: {dst}")


def extract_mp4_verify_frames(mp4_path: Path) -> list[tuple[Path, str]]:
    tmp_dir = OUT_DIR / "_mp4_verify_tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    specs = []
    for idx, (f_num, deg_lbl) in enumerate([(0, "0° (NW 45° 起始帧)"), (30, "90° (NE 45°)"), (60, "180° (SE 45° 南东无遮挡)"), (90, "270° (SW 45° 三级退台)")]):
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
    audit_path = OUT_DIR / "v42_step8_audit.json"
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    assert audit["overall_step8_pass"], "Step 8 rework audit failed!"

    tb = audit["triangle_budget"]
    sub_bvh = (
        f"Dual BVH: 5室内(0mm)={audit['total_indoor_overlaps_strict0mm']} ({audit['total_indoor_ref_tris']:,} tris) | "
        f"路沿道具对283主楼(>4mm/0mm)={audit['step8_vs_sealed_283']['overlaps_gt4mm_count']}/{audit['step8_vs_sealed_283']['overlaps_strict0mm_count']} | "
        f"tree_intrusions={audit['tree_intrusions']} | 周边占位楼已独立收纳隐藏({tb['hidden_placeholder_objects']}对象)"
    )

    # Create zoomed bottom street-strip crop pair for crystal-clear tactile/paver/bollard alignment comparison!
    v_img_path = OUT_DIR / "v42_step8_verify_00018_day.png"
    z_our = OUT_DIR / "_tmp_zoom_our.png"
    z_ref = OUT_DIR / "_tmp_zoom_ref.png"
    if v_img_path.exists() and REF_00018.exists():
        Image.open(v_img_path).crop((0, 380, 1136, 640)).resize((1136, 480), Image.Resampling.LANCZOS).save(z_our)
        Image.open(REF_00018).crop((0, 380, 1136, 640)).resize((1136, 480), Image.Resampling.LANCZOS).save(z_ref)

    # 1. 00018.jpg Same-Camera Comparison + Street-Strip Zoom + CAM_HERO_SHOWCASE Sheet
    _make_sheet(
        [
            (v_img_path, "① CAM_VERIFY_00018 同机位精修成图（29.98mm · 盲道贴近宠物店与立式灯箱转角 · 2K石板砖）"),
            (REF_00018,  "② 官方原画 00018.jpg 基准（对照盲道位置、转角折弯、石板铺砖、车挡与宠物店货架双球）"),
            (z_our,      "③ 门前路沿放大对照（本版：宠物店货架双球 / 贴前盲道与西北角点块转折 / 2K方砖与西巷地砖）"),
            (z_ref,      "④ 门前路沿放大对照（00018.jpg 原画底部路沿与西巷口）"),
            (OUT_DIR / "v42_step8_cam_hero_showcase.png", "⑤ CAM_HERO_SHOWCASE（纯净 283 + 精修路沿全景 · 周边占位楼已隐藏）"),
            (OUT_DIR / "v42_step8_cam_iso_sw_setback.png", "⑥ CAM_ISO_SW_SETBACK（西南三级退台 + 西巷/南巷精修石板地砖 · 周边占位楼已隐藏）"),
        ],
        2, 1136, 640,
        "P2.2 (ext_283) v42 Step 8 返工精修 · 00018.jpg 同机位与门前路沿精校对比总检",
        sub_bvh,
        OUT_DIR / "v42_step8_00018_compare_sheet.png",
    )

    for tmp_z in (z_our, z_ref):
        if tmp_z.exists():
            tmp_z.unlink()

    # 2. 1:1 Street-Photography 4-Panel Close-Up Sheet (Curb/Tactile Corner, Vending/Crates, West Alley, East Curb/Utility)
    _make_sheet(
        [
            (OUT_DIR / "v42_step8_cu_curb_tactile_corner.png", "① 门前路沿与西北盲道转角 1:1 特写（5×5点块折弯接斑马线 / 2K石板砖 / 树池石围边 / 雨水篦子 / 宠物店货架）"),
            (OUT_DIR / "v42_step8_cu_south_vending.png",       "② 南墙 1F 精修自动贩卖机与周转箱 1:1 特写（内照明立体饮品窗 / 冷热按键投币口 / 透明翻板取货口 / 加强筋倒角周转箱）"),
            (OUT_DIR / "v42_step8_cu_west_alley_pavers.png",   "③ 西巷精修 1:1 特写（2K工字石板砖缝 / 暖砂岩双车挡 / 盲道衔接 / 靴屋与本书店落地）"),
            (OUT_DIR / "v42_step8_cu_east_curb_utility.png",   "④ 东侧路沿与外设 1:1 特写（分段花岗岩路缘石 / 铸铁雨水篦子 / 落地街灯电线杆 / 冷媒管槽与 283 铭牌外机）"),
        ],
        2, 1136, 730,
        "P2.2 (ext_283) v42 Step 8 返工精修 · 路沿 / 盲道转角 / 贩卖机 / 西巷与东侧 1:1 近景四拼图",
        sub_bvh,
        OUT_DIR / "v42_step8_street_4closeups_sheet.png",
    )

    # 3. Real Decoded 4-Frame MP4 Verification Sheet
    mp4_path = OUT_DIR / "v42_step8_turntable_360.mp4"
    if mp4_path.exists():
        frame_specs = extract_mp4_verify_frames(mp4_path)
        tt = audit.get("turntable_mp4", {})
        _make_sheet(
            frame_specs,
            2, 960, 540,
            "P2.2 (ext_283) v42 Step 8 返工精修 · 同轨 1080p 360° 环绕视频实解码 4 帧校验",
            f"1920×1080 {tt.get('fps', 24)}fps {tt.get('frames', 120)}帧 ({tt.get('duration_s', 5.0)}s) | {tt.get('mp4_bytes', 0)/1e6:.2f} MB | 纯净 283+精修路沿 360° 零遮挡",
            OUT_DIR / "v42_step8_turntable_mp4_verify.png",
        )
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
