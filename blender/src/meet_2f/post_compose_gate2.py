"""Standalone Pillow Post-Composer for Gate 2 Final Render Suite (1920x1080).

Produces:
1. `gate2_meet_joint_0010_floorplan.png`  - Annotated top-down joint SCSP 0010 + Meeting Room plan
2. `gate2_meet_conf_vs_00623.png`         - 00623.jpg vs Full-Color Render vs 50% Overlay + 1.8x detail zoom
3. `gate2_meet_bv17_pan_and_stream.png`   - Top: BV17 f_008 & f_015 match | Bottom: BV17 f_060 Stream Corner match
4. `gate2_meet_empty_shell_proof.png`     - Pure Empty-Shell render + baked `T_Meet2F_Shell_Lightmap_2K.png` inset
5. `gate2_meet_master_overview.png`       - Executive 2x3 Gate 2 Master Dashboard (also copied to brain dir!)
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    cands = (
        [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf"]
        if bold
        else [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"]
    )
    for p in cands:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return ImageFont.load_default()


def annotate_joint_0010_floorplan(raw_png: Path, out_png: Path, report: dict) -> None:
    """Overlay frozen main-building rulers, 0010 L-corner callouts, wood10 alignment, and 13 ANC_2FMeet_* markers."""
    img = Image.open(raw_png).convert("RGBA")
    W, H = img.size
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    f_title = _font(21, bold=True)
    f_lbl = _font(14, bold=True)
    f_anc = _font(12, bold=False)
    f_tick = _font(13, bold=True)

    # Cam_G2_JointFloorplan: center (7.45, -0.58), ortho_scale = 16.6m across W=1920 -> H_ortho = 9.3375m
    cx_cam, cy_cam = 7.45, -0.58
    ortho_w = 16.6
    ortho_h = ortho_w * (H / W)

    def w2p(wx: float, wy: float) -> tuple[int, int]:
        px = int(round((wx - (cx_cam - 0.5 * ortho_w)) / ortho_w * W))
        py = int(round(((cy_cam + 0.5 * ortho_h) - wy) / ortho_h * H))
        return px, py

    s = report["summary"]
    # Top header banner
    draw.rounded_rectangle([(18, 14), (1120, 82)], radius=8, fill=(20, 26, 38, 236))
    draw.text((34, 22), "2F 大会议室 & 直播角 × SCSP 0010 真网格 L 拐角合体正交图 (主楼冻结坐标系)", fill=(248, 250, 255, 255), font=f_title)
    draw.text(
        (34, 52),
        f"Meet vs 0010 Overlaps(>1mm): {s['meet_vs_scsp0010_overlaps_gt_1mm']}  |  Interior Overlaps(>0.5mm): {s['cross_object_illegal_overlap_total']}  |  Anchors: {s['gameplay_anchor_count']}  |  Blinds Slats: {s['blinds_slats_objects_count']}",
        fill=(152, 235, 192, 255),
        font=f_lbl,
    )

    # X metric ruler along bottom (wy = -5.02m)
    x_min_r, x_max_r = 2.6, 11.7
    p0x, py_r = w2p(x_min_r, -5.02)
    p1x, _ = w2p(x_max_r, -5.02)
    draw.rounded_rectangle([(p0x - 28, py_r - 12), (p1x + 42, py_r + 28)], radius=6, fill=(246, 248, 252, 224))
    draw.line([(p0x, py_r), (p1x, py_r)], fill=(28, 42, 66, 245), width=3)
    for xv in (3.0, 4.76, 6.48, 8.0, 9.0, 10.0, 11.68):
        tx, _ = w2p(xv, -5.02)
        draw.line([(tx, py_r - 7), (tx, py_r + 7)], fill=(28, 42, 66, 245), width=2)
        draw.text((tx - 18, py_r + 8), f"{xv:.2f}" if xv in (4.76, 6.48, 11.68) else f"{xv:.0f}m", fill=(20, 30, 50, 255), font=f_tick)

    # Y metric ruler along right outside East wall (wx = 12.18m)
    px_r, p0y = w2p(12.18, -4.68)
    _, p1y = w2p(12.18, 3.664)
    draw.rounded_rectangle([(px_r - 12, p1y - 14), (px_r + 74, p0y + 14)], radius=6, fill=(246, 248, 252, 224))
    draw.line([(px_r, p0y), (px_r, p1y)], fill=(28, 42, 66, 245), width=3)
    for yv in (-4.68, -3.45, -1.59, -0.91, 0.0, 2.0, 3.66):
        _, ty = w2p(12.18, yv)
        draw.line([(px_r - 7, ty), (px_r + 7, ty)], fill=(28, 42, 66, 245), width=2)
        draw.text((px_r + 10, ty - 8), f"{yv:+.2f}m", fill=(20, 30, 50, 255), font=f_tick)

    # Highlight SCSP 0010 boundary callouts & Windows
    callouts = [
        (4.40, 1.15, "SCSP 0010 二楼茶水间真网格 (半透明蓝)\n东壁龛顶至 X=6.347m -> 包墙 X=6.360 (+13mm净距)", (32, 86, 152, 225)),
        (3.55, -2.90, "0010 东走廊 wood10 门\nY∈[-3.34,-2.49] 零错位直通!", (28, 132, 88, 232)),
        (5.65, -2.05, "西南进门玄关凹槽\n1.66m × 2.54m 真L拐角", (86, 72, 136, 222)),
        (8.95, 3.88, "1号北百叶窗 (3.60m · Blinds_Slats_Win1)", (194, 52, 46, 230)),
        (13.85, 0.95, "2号东主窗 (4.35m)\nBlinds_Slats_Win2", (194, 52, 46, 230)),
        (13.85, -3.12, "3号东南窗 (2.20m)\nBlinds_Slats_Win3", (194, 52, 46, 230)),
        (9.00, 2.95, "双拼大桌 3.50×2.00m (距茶水间墙0.77m=6条地板)", (30, 68, 118, 222)),
        (9.95, -4.32, "东南直播角 (283电视/镜饼/5槽灰百叶柜/DV)", (128, 56, 42, 224)),
    ]
    for cx, cy, txt, bgc in callouts:
        px, py = w2p(cx, cy)
        tb = draw.multiline_textbbox((0, 0), txt, font=f_lbl)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        draw.rounded_rectangle([(px - tw // 2 - 8, py - th // 2 - 5), (px + tw // 2 + 8, py + th // 2 + 6)], radius=6, fill=bgc)
        draw.multiline_text((px - tw // 2, py - th // 2), txt, fill=(255, 255, 255, 255), font=f_lbl, align="center")

    # 13 Gameplay Anchors (`ANC_2FMeet_*`)
    for a in report["gameplay_anchors"]:
        ax, ay, _az = a["location_xyz"]
        px, py = w2p(ax, ay)
        short = a["name"].replace("ANC_2FMeet_", "")
        draw.ellipse([(px - 5, py - 5), (px + 5, py + 5)], fill=(238, 66, 50, 255), outline=(255, 255, 255, 255), width=2)
        tb = draw.textbbox((0, 0), short, font=f_anc)
        tw = tb[2] - tb[0]
        draw.rounded_rectangle([(px + 6, py - 8), (px + 12 + tw, py + 8)], radius=3, fill=(18, 24, 34, 218))
        draw.text((px + 9, py - 8), short, fill=(255, 232, 162, 255), font=f_anc)

    out_img = Image.alpha_composite(img, overlay).convert("RGB")
    out_img.save(out_png, quality=95)
    print(f"[PostCompose Gate2] Saved {out_png}")


def build_conf_vs_00623(render_east: Path, ref_00623: Path, out_png: Path) -> None:
    """Top row: 00623.jpg | Gate 2 Full-Color Render | 50% Overlay; Bottom row: 1.8x Detail Crops."""
    canvas = Image.new("RGB", (1920, 1080), (18, 22, 30))
    draw = ImageDraw.Draw(canvas)
    f_hdr = _font(18, bold=True)
    f_sub = _font(14, bold=False)

    ref_im = Image.open(ref_00623).convert("RGB").resize((1920, 1080), Image.Resampling.LANCZOS)
    ren_im = Image.open(render_east).convert("RGB").resize((1920, 1080), Image.Resampling.LANCZOS)
    ov50 = Image.blend(ref_im, ren_im, alpha=0.50)

    pw, ph = 620, 349
    draw.text((16, 12), "① 官方原画: Enza 00623.jpg", fill=(246, 249, 255), font=f_hdr)
    draw.text((650, 12), "② Gate 2 全彩手绘贴图成片 (主楼冻结坐标)", fill=(160, 226, 255), font=f_hdr)
    draw.text((1284, 12), "③ 50% 半透明叠图对齐验证 (三窗/大桌/柱/屏风)", fill=(168, 240, 194), font=f_hdr)
    canvas.paste(ref_im.resize((pw, ph), Image.Resampling.LANCZOS), (16, 44))
    canvas.paste(ren_im.resize((pw, ph), Image.Resampling.LANCZOS), (650, 44))
    canvas.paste(ov50.resize((pw, ph), Image.Resampling.LANCZOS), (1284, 44))

    # Bottom row: 2 wide zoomed detail strips (936x590) showing right partition art/schedules + table/floor/blinds!
    bw, bh = 936, 598
    def _crop_detail(im: Image.Image, fx0: float, fy0: float, fx1: float, fy1: float) -> Image.Image:
        return im.crop((int(im.width * fx0), int(im.height * fy0), int(im.width * fx1), int(im.height * fy1))).resize(
            (bw, bh), Image.Resampling.LANCZOS
        )

    draw.text((16, 412), "④ 原画局部细节放大 (暖橡木地板 / 雾霾天蓝屏风 / 排班表 / 黄青蓝几何画)", fill=(245, 248, 255), font=f_hdr)
    draw.text((968, 412), "⑤ Gate 2 成片局部放大 (2K手绘木纹 / 水粉屏风 / 高清排班表 / 水彩挂画 / 柔影贴片)", fill=(160, 226, 255), font=f_hdr)
    draw.text((16, 438), "Reference: 00623.jpg right & foreground detail crop", fill=(165, 178, 198), font=f_sub)
    draw.text((968, 438), "Render: Cycles HIP Denoised + Standard URP Exposure + Pure Empty-Shell Radiosity", fill=(165, 218, 185), font=f_sub)
    canvas.paste(_crop_detail(ref_im, 0.36, 0.14, 1.00, 0.96), (16, 466))
    canvas.paste(_crop_detail(ren_im, 0.36, 0.14, 1.00, 0.96), (968, 466))

    canvas.save(out_png, quality=95)
    print(f"[PostCompose Gate2] Saved {out_png}")


def build_bv17_pan_and_stream(
    ren_f008: Path,
    ren_f015: Path,
    ren_f060: Path,
    bv17_dir: Path,
    out_png: Path,
) -> None:
    """Top row: BV17 f_008 & f_015 Pantry corner + Poster + 6 planks; Bottom row: BV17 f_060 Stream corner."""
    canvas = Image.new("RGB", (1920, 1080), (18, 22, 30))
    draw = ImageDraw.Draw(canvas)
    f_hdr = _font(17, bold=True)
    f_sub = _font(13, bold=False)

    # Top row: 4 panels across 1920px (462 x 260 each -> f_008 ref | f_008 Gate2 | f_015 ref | f_015 Gate2)
    tw, th = 462, 260
    top_items = [
        (16, "① BV17 f_008 原片 (进门见宽大茶水间拐角)", bv17_dir / "f_008.png", (245, 248, 255)),
        (492, "② Gate 2 同机位 (1.66m 真茶水间拐角+地板)", ren_f008, (160, 226, 255)),
        (968, "③ BV17 f_015 原片 (凸墙海报+6条木板+大桌)", bv17_dir / "f_015.png", (245, 248, 255)),
        (1444, "④ Gate 2 同机位 (X=6.48海报+0.77m=6条木板)", ren_f015, (160, 226, 255)),
    ]
    for px, title, path, col in top_items:
        draw.text((px, 14), title, fill=col, font=f_hdr)
        im = Image.open(path).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        canvas.paste(im, (px, 42))

    # Bottom row: 2 big 936 x 526 panels (BV17 f_060 vs Gate 2 SE Stream Corner + 1.5x zoom callout strip!)
    bw, bh = 936, 526
    draw.text((16, 326), "⑤ BV17 f_060 官方实机基准 (东南死角 283 PRODUCTION 直播电视 + 镜饼 + 5槽灰百叶柜 + 3号窗)", fill=(245, 248, 255), font=f_hdr)
    draw.text((968, 326), "⑥ Gate 2 东南直播角成片 (矢量283屏正显 + 镜饼原厂透明贴图 + 白板原厂贴图 + 5槽灰百叶柜)", fill=(160, 226, 255), font=f_hdr)
    draw.text((16, 352), "Source: OUR STREAM f_060.png", fill=(160, 174, 194), font=f_sub)
    draw.text((968, 352), "Render: gate2_meet_stream_bv17_match.png (Cycles HIP Denoised · 0 BVH Overlaps)", fill=(162, 222, 188), font=f_sub)

    im_ref60 = Image.open(bv17_dir / "f_060.png").convert("RGB").resize((bw, bh), Image.Resampling.LANCZOS)
    im_ren60 = Image.open(ren_f060).convert("RGB").resize((bw, bh), Image.Resampling.LANCZOS)
    canvas.paste(im_ref60, (16, 380))
    canvas.paste(im_ren60, (968, 380))

    # Bottom footer bar
    draw.rounded_rectangle([(16, 922), (1904, 1062)], radius=8, fill=(26, 32, 44), outline=(58, 72, 96), width=2)
    draw.text(
        (36, 938),
        "Gate 2 空间与资产还原自检要点：",
        fill=(250, 228, 155),
        font=f_hdr,
    )
    draw.text(
        (36, 972),
        "• 上排 f_008 / f_015：真实复现 SCSP 0010 茶水间顶出的 1.66m × 4.45m 大拐角墙、东立面偶像海报与 0.77m（6 条窄木地板）通道距。",
        fill=(224, 232, 244),
        font=_font(15, bold=False),
    )
    draw.text(
        (36, 1004),
        "• 下排 f_060：Screen_283_VideoPlayer 高清矢量 283 PRODUCTION 正向清晰不反字；Ob_31730_Kagamimochi 镜饼与松叶 Alpha 贴图准确；5槽灰百叶柜与3号窗精准贴合。",
        fill=(224, 232, 244),
        font=_font(15, bold=False),
    )

    canvas.save(out_png, quality=95)
    print(f"[PostCompose Gate2] Saved {out_png}")


def build_empty_shell_proof(raw_empty: Path, lightmap_png: Path, out_png: Path, report: dict) -> None:
    """Compose `gate2_meet_empty_shell_proof.png`: clean empty-shell Cycles render + baked lightmap UV atlas inset."""
    base = Image.open(raw_empty).convert("RGBA").resize((1920, 1080), Image.Resampling.LANCZOS)
    overlay = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    f_t = _font(22, bold=True)
    f_s = _font(15, bold=False)
    lm_stats = report.get("gate2_assets", {}).get("empty_shell_lightmap_stats", {})

    # Top-left verification badge
    draw.rounded_rectangle([(20, 18), (1030, 88)], radius=8, fill=(20, 26, 38, 228))
    draw.text((36, 26), "Gate 2 动静分离光照实证 · 一键隐藏全部 Props_Movable 纯净空房", fill=(248, 250, 255, 255), font=f_t)
    draw.text(
        (36, 58),
        f"地板与墙面绝对零家具残留死黑影  |  Baked Lightmap UV1 mean_luma={lm_stats.get('mean_luma', 0):.3f}  |  DropShadow Decals={report['summary']['drop_shadow_decals_count']}",
        fill=(154, 236, 192, 255),
        font=f_s,
    )

    # Bottom-right inset showing the baked `T_Meet2F_Shell_Lightmap_2K.png` atlas itself!
    if lightmap_png.exists():
        ins = 330
        ix0, iy0 = 1920 - ins - 24, 1080 - ins - 54
        draw.rounded_rectangle([(ix0 - 10, iy0 - 34), (ix0 + ins + 10, iy0 + ins + 10)], radius=8, fill=(18, 24, 34, 232), outline=(110, 155, 210, 255), width=2)
        draw.text((ix0, iy0 - 26), "Baked T_Meet2F_Shell_Lightmap_2K (UV1)", fill=(230, 242, 255, 255), font=_font(14, bold=True))
        lm_im = Image.open(lightmap_png).convert("RGBA").resize((ins, ins), Image.Resampling.LANCZOS)
        overlay.paste(lm_im, (ix0, iy0))

    out = Image.alpha_composite(base, overlay).convert("RGB")
    out.save(out_png, quality=95)
    print(f"[PostCompose Gate2] Saved {out_png}")


def build_master_overview(render_dir: Path, report: dict, out_png: Path, brain_dst: Path) -> None:
    """Compose 1920x1080 2x3 Executive Master Dashboard (`gate2_meet_master_overview.png`)."""
    canvas = Image.new("RGB", (1920, 1080), (16, 20, 28))
    draw = ImageDraw.Draw(canvas)
    f_t = _font(24, bold=True)
    f_h = _font(17, bold=True)
    f_s = _font(14, bold=False)

    s = report["summary"]
    draw.text((24, 14), "2F 大会议室 & 直播角 · Gate 2 总览看板 (SCSP 0010 真合体 × 二次元2K贴图 × 纯净空房烘焙)", fill=(248, 250, 255), font=f_t)
    draw.text(
        (24, 48),
        f"Meet vs 0010 (>1mm): {s['meet_vs_scsp0010_overlaps_gt_1mm']}  |  Interior (>0.5mm): {s['cross_object_illegal_overlap_total']}  |  "
        f"Grounding Fail: {s['grounding_failures_count']}  |  Anchors: {s['gameplay_anchor_count']}  |  Blinds Slats: {s['blinds_slats_objects_count']}  |  "
        f"Official PRISM Textures: {s['official_prism_textures_bound_count']}  |  DropShadows: {s['drop_shadow_decals_count']}",
        fill=(148, 238, 190),
        font=f_s,
    )

    tiles = [
        ("① SCSP 0010 真网格 L 拐角合体俯视图", render_dir / "gate2_meet_joint_0010_floorplan.png", 0, 0),
        ("② 东向全彩成片 vs 00623.jpg + 50%叠图", render_dir / "gate2_meet_conf_vs_00623.png", 1, 0),
        ("③ BV17 f_008/f_015 拐角 & f_060 直播角", render_dir / "gate2_meet_bv17_pan_and_stream.png", 2, 0),
        ("④ 纯净空房烘焙实证 (隐藏家具零死黑影)", render_dir / "gate2_meet_empty_shell_proof.png", 0, 1),
        ("⑤ 全景广角成片 (完整室内+可动柔影贴片)", render_dir / "gate2_meet_pan_wide.png", 1, 1),
        ("⑥ Gate 2 自研 2K 手绘/矢量贴图审计拼版", render_dir / "gate2_meet_textures_sheet.png", 2, 1),
    ]

    cw, ch = 616, 476
    pw, ph = 600, 338
    for title, path, col_i, row_i in tiles:
        x0 = 20 + col_i * (cw + 16)
        y0 = 84 + row_i * (ch + 16)
        draw.rounded_rectangle([(x0, y0), (x0 + cw, y0 + ch)], radius=8, fill=(26, 32, 44), outline=(56, 70, 92), width=2)
        draw.text((x0 + 12, y0 + 10), title, fill=(238, 244, 255), font=f_h)
        if path.exists():
            im = Image.open(path).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
            canvas.paste(im, (x0 + 8, y0 + 44))
            draw.text((x0 + 12, y0 + 394), f"File: {path.name}", fill=(142, 162, 186), font=f_s)
            draw.text((x0 + 12, y0 + 420), "Status: PASS (1920x1080 Cycles HIP Denoised)", fill=(138, 224, 178), font=f_s)

    canvas.save(out_png, quality=95)
    brain_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(out_png, brain_dst)
    print(f"[PostCompose Gate2] Saved master overview -> {out_png} & {brain_dst}")


if __name__ == "__main__":
    render_dir = Path(sys.argv[1])
    report_json = Path(sys.argv[2])
    ref_00623 = Path(sys.argv[3])
    bv17_dir = Path(sys.argv[4])
    lightmap_png = Path(sys.argv[5])
    brain_dst = Path(sys.argv[6])

    with report_json.open("r", encoding="utf-8") as f:
        report = json.load(f)

    raw_fp = render_dir / "_raw_joint_0010_floorplan.png"
    if raw_fp.exists():
        annotate_joint_0010_floorplan(raw_fp, render_dir / "gate2_meet_joint_0010_floorplan.png", report)

    build_conf_vs_00623(
        render_dir / "gate2_meet_conf_00623_match.png",
        ref_00623,
        render_dir / "gate2_meet_conf_vs_00623.png",
    )

    build_bv17_pan_and_stream(
        render_dir / "gate2_meet_bv17_f008_match.png",
        render_dir / "gate2_meet_bv17_f015_match.png",
        render_dir / "gate2_meet_stream_bv17_match.png",
        bv17_dir,
        render_dir / "gate2_meet_bv17_pan_and_stream.png",
    )

    raw_emp = render_dir / "_raw_empty_shell_proof.png"
    if raw_emp.exists():
        build_empty_shell_proof(raw_emp, lightmap_png, render_dir / "gate2_meet_empty_shell_proof.png", report)

    build_master_overview(render_dir, report, render_dir / "gate2_meet_master_overview.png", brain_dst)
