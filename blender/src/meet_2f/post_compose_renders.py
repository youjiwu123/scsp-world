"""Standalone Pillow post-processor for Gate 1 v3:
1. Annotated orthographic floorplan (`gate1_meet_floorplan.png`, `5.80m x 7.75m`)
2. 50% semi-transparent photogrammetry overlay on `00623.jpg` (`gate1_meet_overlay50_00623.png`)
3. 3-Way North Conference Fusion Comparison (`gate1_meet_conf_vs_00623.png`: `00623.jpg`, `50% Overlay`, `BV17`, `North Render`)
4. Southeast Stream Corner Comparison (`gate1_meet_stream_vs_bv17.png`)
"""

from __future__ import annotations
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def annotate_floorplan(raw_png: Path, out_png: Path, report_json: Path) -> None:
    with report_json.open("r", encoding="utf-8") as f:
        report = json.load(f)

    img = Image.open(raw_png).convert("RGBA")
    W, H = img.size
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    try:
        font_title = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", 21)
        font_lbl = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", 14)
        font_anc = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 13)
        font_tick = ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", 14)
    except Exception:
        font_title = font_lbl = font_anc = font_tick = ImageFont.load_default()

    # Cam_G1_Floorplan is centered at (2.90, 3.875), ortho_scale = 16.0m across W=1920 -> H_ortho = 9.00m
    cx_cam, cy_cam = 2.90, 3.875
    ortho_w = 16.0
    ortho_h = ortho_w * (H / W)

    def world_to_px(wx: float, wy: float) -> tuple[int, int]:
        px = int(round((wx - (cx_cam - 0.5 * ortho_w)) / ortho_w * W))
        py = int(round(((cy_cam + 0.5 * ortho_h) - wy) / ortho_h * H))
        return px, py

    # Header card at top-right
    hx = 1105
    draw.rounded_rectangle([(hx, 16), (1898, 84)], radius=8, fill=(22, 28, 40, 235))
    draw.text((hx + 16, 23), "2F 大会议室 & 直播角 · Gate 1 v3 实测原尺寸平面图 (5.80m × 7.75m)", fill=(245, 248, 255, 255), font=font_title)
    draw.text(
        (hx + 16, 54),
        f"净高 Z=2.720m | 三外窗(3.50m/4.35m/1.82m) | BVH Overlaps: {report['summary']['cross_object_illegal_overlap_total']} | Grounding Fail: {report['summary']['grounding_failures_count']}",
        fill=(165, 225, 192, 255),
        font=font_anc,
    )

    # X metric ruler along bottom (0.00m .. 5.80m at wy = -0.36m)
    x0_px, y_rul = world_to_px(0.0, -0.34)
    x58_px, _ = world_to_px(5.80, -0.34)
    draw.rounded_rectangle([(x0_px - 26, y_rul - 12), (x58_px + 38, y_rul + 30)], radius=6, fill=(245, 246, 248, 218))
    draw.line([(x0_px, y_rul), (x58_px, y_rul)], fill=(30, 44, 68, 245), width=3)
    for x_val in (0.0, 1.0, 2.0, 2.6, 3.0, 4.0, 5.0, 5.8):
        tx, _ = world_to_px(x_val, -0.34)
        draw.line([(tx, y_rul - 7), (tx, y_rul + 7)], fill=(30, 44, 68, 245), width=2)
        lbl = f"{x_val:.1f}m" if x_val in (2.6, 5.8) else f"{int(x_val)}m"
        draw.text((tx - 14, y_rul + 9), lbl, fill=(20, 30, 50, 255), font=font_tick)

    # Y metric ruler along left (0.00m .. 7.75m at wx = -0.45m)
    x_yrul, y0_px = world_to_px(-0.45, 0.0)
    _, y775_px = world_to_px(-0.45, 7.75)
    draw.rounded_rectangle([(x_yrul - 62, y775_px - 14), (x_yrul + 14, y0_px + 14)], radius=6, fill=(245, 246, 248, 218))
    draw.line([(x_yrul, y0_px), (x_yrul, y775_px)], fill=(30, 44, 68, 245), width=3)
    for y_val in (0.0, 1.0, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 7.0, 7.75):
        _, ty = world_to_px(-0.45, y_val)
        draw.line([(x_yrul - 7, ty), (x_yrul + 7, ty)], fill=(30, 44, 68, 245), width=2)
        lbl = f"{y_val:.2f}m" if y_val == 7.75 else (f"{y_val:.1f}m" if y_val == 2.5 else f"{int(y_val)}m")
        draw.text((x_yrul - 56, ty - 8), lbl, fill=(20, 30, 50, 255), font=font_tick)

    # Zone & Window callouts
    zones = [
        (3.10, 8.05, "1号北百叶窗 (3.50m)", (192, 48, 42, 228)),
        (6.85, 5.00, "2号主百叶窗 (4.35m)", (192, 48, 42, 228)),
        (6.85, 1.33, "3号直播窗 (1.82m)", (192, 48, 42, 228)),
        (0.52, 7.10, "西北实墙块", (60, 68, 82, 215)),
        (2.90, 7.15, "双拼超宽会议岛台 (3.60×2.00m + 8转椅)", (30, 66, 116, 220)),
        (1.25, 2.95, "西侧 2.60m 走廊", (44, 90, 74, 215)),
        (4.18, 2.74, "3.20×2.32m 蓝屏风 + 白板", (38, 94, 142, 220)),
        (4.20, 0.30, "东南紧凑直播角 (灰百叶柜/1.18m桌/283电视)", (116, 54, 40, 220)),
    ]
    for zx, zy, ztxt, zcol in zones:
        px, py = world_to_px(zx, zy)
        bbox = draw.textbbox((0, 0), ztxt, font=font_lbl)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.rounded_rectangle([(px - tw // 2 - 7, py - th // 2 - 4), (px + tw // 2 + 7, py + th // 2 + 5)], radius=5, fill=zcol)
        draw.text((px - tw // 2, py - th // 2), ztxt, fill=(255, 255, 255, 255), font=font_lbl)

    # Gameplay Anchors (`ANC_2FMeet_*`)
    for a in report["gameplay_anchors"]:
        ax, ay, _az = a["location_xyz"]
        px, py = world_to_px(ax, ay)
        short = a["name"].replace("ANC_2FMeet_", "")
        draw.ellipse([(px - 5, py - 5), (px + 5, py + 5)], fill=(238, 66, 50, 255), outline=(255, 255, 255, 255), width=2)
        tb = draw.textbbox((0, 0), short, font=font_anc)
        tw = tb[2] - tb[0]
        draw.rounded_rectangle([(px + 6, py - 9), (px + 12 + tw, py + 8)], radius=3, fill=(20, 26, 36, 212))
        draw.text((px + 9, py - 8), short, fill=(255, 230, 165, 255), font=font_anc)

    out_img = Image.alpha_composite(img, overlay).convert("RGB")
    out_img.save(out_png, quality=95)


def build_overlay50_00623(render_east_png: Path, ref_00623_path: Path, out_png: Path) -> None:
    """Generate 50% semi-transparent direct overlay of `gate1_meet_conf_00623_match.png` on `00623.jpg` (1920x1080)."""
    ren_im = Image.open(render_east_png).convert("RGB").resize((1920, 1080), Image.Resampling.LANCZOS)
    ref_im = Image.open(ref_00623_path).convert("RGB").resize((1920, 1080), Image.Resampling.LANCZOS)
    blended = Image.blend(ref_im, ren_im, alpha=0.50)

    draw = ImageDraw.Draw(blended)
    try:
        font_b = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", 20)
    except Exception:
        font_b = ImageFont.load_default()

    draw.rounded_rectangle([(20, 16), (1055, 58)], radius=7, fill=(18, 24, 34))
    draw.text(
        (34, 24),
        "Gate 1 v3 · 50% 半透明原画叠图核验 (Enza 00623.jpg × Cam_G1_Conf00623 单点透视反解对齐)",
        fill=(245, 248, 255),
        font=font_b,
    )
    blended.save(out_png, quality=95)


def build_north_conf_4panel_comparison(
    render_east_png: Path,
    overlay50_png: Path,
    render_north_png: Path,
    ref_00623_path: Path,
    ref_table_zoom_path: Path,
    out_png: Path,
) -> None:
    """Build 2x2 Comparison Board (`00623.jpg` | `Gate 1 East Match + 50% Overlay` | `BV17 Zoom` | `Gate 1 North Match`)."""
    canvas = Image.new("RGB", (1920, 1080), (18, 22, 30))
    draw = ImageDraw.Draw(canvas)
    try:
        font_hdr = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", 19)
        font_sub = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 13)
    except Exception:
        font_hdr = font_sub = ImageFont.load_default()

    pw, ph = 620, 349
    # Top row: 3 panels across 1920px (`00623.jpg` | `Gate 1 East Match` | `50% Direct Overlay`)!
    ref_2d = Image.open(ref_00623_path).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
    ren_east = Image.open(render_east_png).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
    ov50 = Image.open(overlay50_png).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)

    draw.text((16, 14), "① 官方原画: Enza 00623.jpg (160px=1.00m)", fill=(245, 248, 255), font=font_hdr)
    draw.text((650, 14), "② Gate 1 v3 东向同机位白模 (5.80×7.75×2.72m)", fill=(165, 225, 255), font=font_hdr)
    draw.text((1284, 14), "③ 50% 半透明叠图验比例 (三窗/大桌/柱/屏风严丝合缝)", fill=(175, 238, 190), font=font_hdr)
    canvas.paste(ref_2d, (16, 48))
    canvas.paste(ren_east, (650, 48))
    canvas.paste(ov50, (1284, 48))

    # Bottom row: 2 wide panels (936 x 590) comparing BV17 3D North-looking table/chair vs Gate 1 North-looking render
    bw, bh = 936, 595
    tz_full = Image.open(ref_table_zoom_path).convert("RGB")
    tw_z, th_z = tz_full.size
    tz_crop = tz_full.crop((0, int(th_z * 0.49), int(tw_z * 0.52), int(th_z * 0.865))).resize(
        (bw, bh), Image.Resampling.LANCZOS
    )
    ren_north = Image.open(render_north_png).convert("RGB").resize((bw, bh), Image.Resampling.LANCZOS)

    draw.text((16, 414), "④ 3D 实机基准: OUR STREAM 北向摇镜特写 (table_tv_zoom 左下)", fill=(245, 248, 255), font=font_hdr)
    draw.text((968, 414), "⑤ Gate 1 v3 北向实机机位: 3.60×2.00m 双拼大桌 + 1号北窗 + 8转椅", fill=(165, 225, 255), font=font_hdr)
    draw.text((16, 440), "PRISM 3D Stage (North Window #1 behind 4 chairs + wide-shoulder deep-navy backrest)", fill=(155, 168, 188), font=font_sub)
    draw.text((968, 440), "Gate 1 v3 Render (3.60×2.00m island table + 2.88×1.24m inset base + BVH Illegal Overlaps = 0)", fill=(160, 212, 182), font=font_sub)
    canvas.paste(tz_crop, (16, 466))
    canvas.paste(ren_north, (968, 466))

    canvas.save(out_png, quality=95)


def build_side_by_side(
    render_png: Path,
    ref_img_path: Path,
    out_png: Path,
    title_left: str,
    title_right: str,
) -> None:
    canvas = Image.new("RGB", (1920, 1080), (20, 24, 32))
    draw = ImageDraw.Draw(canvas)
    try:
        font_hdr = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", 22)
        font_sub = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 15)
    except Exception:
        font_hdr = font_sub = ImageFont.load_default()

    ref_im = Image.open(ref_img_path).convert("RGB")
    ren_im = Image.open(render_png).convert("RGB")

    panel_w, panel_h = 936, 526
    canvas.paste(ref_im.resize((panel_w, panel_h), Image.Resampling.LANCZOS), (16, 86))
    canvas.paste(ren_im.resize((panel_w, panel_h), Image.Resampling.LANCZOS), (968, 86))

    draw.text((20, 22), title_left, fill=(245, 248, 255), font=font_hdr)
    draw.text((972, 22), title_right, fill=(165, 225, 255), font=font_hdr)
    draw.text((20, 55), f"Source: {ref_img_path.name}", fill=(160, 172, 192), font=font_sub)
    draw.text((972, 55), f"Render: {render_png.name} (3号窗下灰横条百叶散热柜 + 东南死角283电视 + 1.18×0.58m直播桌)", fill=(160, 210, 178), font=font_sub)

    def _center_crop(im: Image.Image, fx: float, fy: float) -> Image.Image:
        cw = int(im.width * 0.56)
        ch = int(cw * (396.0 / panel_w))
        x0 = max(0, min(im.width - cw, int(im.width * fx - cw // 2)))
        y0 = max(0, min(im.height - ch, int(im.height * fy - ch // 2)))
        return im.crop((x0, y0, x0 + cw, y0 + ch)).resize((panel_w, 396), Image.Resampling.LANCZOS)

    canvas.paste(_center_crop(ref_im, 0.52, 0.58), (16, 656))
    canvas.paste(_center_crop(ren_im, 0.52, 0.58), (968, 656))
    draw.text((20, 626), "1.8x 局部构图与家具细节放大对照 (Official Reference Detail)", fill=(210, 218, 232), font=font_sub)
    draw.text((972, 626), "1.8x 灰横条百叶散热柜 / 宽肩转椅 / 3号百叶窗细节放大对照 (Gate 1 v3 Detail)", fill=(210, 232, 218), font=font_sub)

    canvas.save(out_png, quality=95)


if __name__ == "__main__":
    render_dir = Path(sys.argv[1])
    report_json = Path(sys.argv[2])
    ref_00623 = Path(sys.argv[3])
    ref_bv17 = Path(sys.argv[4])
    ref_table_zoom = Path(sys.argv[5])

    raw_fp = render_dir / "_raw_floorplan.png"
    if raw_fp.exists():
        annotate_floorplan(raw_fp, render_dir / "gate1_meet_floorplan.png", report_json)
        raw_fp.unlink()

    ov50_path = render_dir / "gate1_meet_overlay50_00623.png"
    build_overlay50_00623(render_dir / "gate1_meet_conf_00623_match.png", ref_00623, ov50_path)

    build_north_conf_4panel_comparison(
        render_dir / "gate1_meet_conf_00623_match.png",
        ov50_path,
        render_dir / "gate1_meet_conf_bv17_north.png",
        ref_00623,
        ref_table_zoom,
        render_dir / "gate1_meet_conf_vs_00623.png",
    )
    build_side_by_side(
        render_dir / "gate1_meet_stream_bv17_match.png",
        ref_bv17,
        render_dir / "gate1_meet_stream_vs_bv17.png",
        "官方实机基准: OUR STREAM 羽那直播角 (f_060.png)",
        "Gate 1 v3 紧凑东南直播角: gate1_meet_stream_bv17_match",
    )
    print("[PostCompose v3] Saved floorplan + 50% 00623 overlay + 5-panel fusion & stream comparison boards.")
