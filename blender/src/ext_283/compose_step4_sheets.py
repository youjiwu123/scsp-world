"""Standalone Pillow compositor for Step 4 (Gate 1-B) 50% overlays and 9-view whitebox sheets."""

from __future__ import annotations

import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path(r"D:\283_World\blender\renders\gate2_ext_283\step4_gate1b")
REF_DIR = Path(r"D:\DeepSeek-Workspaces\default-workspace\projects\shinycolors\output\seiseki_283_world\references\enza_bg_all")


def _font(sz: int):
    for p in [
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\arialbd.ttf",
    ]:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, sz)
            except Exception:
                pass
    return ImageFont.load_default()


def compose_all() -> None:
    audit = json.loads((OUT_DIR / "step4_gate1b_audit.json").read_text(encoding="utf-8"))

    clay_rgba = Image.open(OUT_DIR / "step4_verify_00018_clay_rgba.png").convert("RGBA")
    wire_rgba = Image.open(OUT_DIR / "step4_verify_00018_wire_rgba.png").convert("RGBA")

    for tag, bg_name, out_name in [
        ("00018.jpg (Daylight)", "00018.jpg", "step4_overlay_00018_50pct.png"),
        ("00319.jpg (Night On - 4 Sconces & West Pendants)", "00319.jpg", "step4_overlay_00319_50pct.png"),
    ]:
        bg = Image.open(REF_DIR / bg_name).convert("RGBA").resize(clay_rgba.size, Image.Resampling.LANCZOS)
        r, g, b, a = clay_rgba.split()
        a_half = a.point(lambda v: int(v * 0.50))
        clay_half = Image.merge("RGBA", (r, g, b, a_half))
        comp = Image.alpha_composite(bg, clay_half)
        comp = Image.alpha_composite(comp, wire_rgba)

        draw = ImageDraw.Draw(comp)
        draw.rectangle((0, 0, comp.width, 24), fill=(15, 23, 42, 210))
        draw.text(
            (10, 4),
            f"Step 4 (Gate 1-B) 50% White-Model + Wireframe Overlay | CAM_VERIFY_00018 (29.98mm) | {tag}",
            fill=(248, 250, 252, 255),
            font=_font(14),
        )
        comp.convert("RGB").save(OUT_DIR / out_name)

    im_orig = Image.open(REF_DIR / "00018.jpg").convert("RGB").resize((1136, 640), Image.Resampling.LANCZOS)
    im_ov18 = Image.open(OUT_DIR / "step4_overlay_00018_50pct.png").convert("RGB")
    im_ov319 = Image.open(OUT_DIR / "step4_overlay_00319_50pct.png").convert("RGB")
    im_hero = Image.open(OUT_DIR / "step4_hero_showcase_clay.png").convert("RGB")

    pad, hdr, cap_h = 18, 66, 30
    tw, th = 1136, 640
    sheet = Image.new("RGB", (tw * 2 + pad * 3, th * 2 + hdr + cap_h * 2 + pad * 3), (242, 245, 249))
    d = ImageDraw.Draw(sheet)
    f_title, f_sub, f_cap = _font(24), _font(15), _font(16)

    ext_n = audit["ext_vs_ext"]["overlaps_gt4mm_count"]
    ind_n = audit["total_indoor_overlaps_gt4mm"]
    bvh_str = f"PASS (Ext={ext_n}, 5Indoors={ind_n})" if audit["overall_dual_bvh_pass"] else f"FAIL (Ext={ext_n}, 5Indoors={ind_n})"
    sc_h = audit["camera_audit"]["cam_hero_showcase"]["building_height_px"]
    ph_hid = "100%隐藏" if audit["camera_audit"]["cam_hero_showcase"]["penthouse_100pct_hidden"] else "露头!"

    d.text((pad, 10), "P2.2 (ext_283) Step 5 · Gate 1 封板终版（v41.1 3F切角收窄1.35m）纯白模叠图与英雄总检图", fill=(15, 23, 42), font=f_title)
    d.text(
        (pad, 40),
        f"Dual BVH: {bvh_str} | 3F切角(-2.853,5.694)→(-4.203,4.344) 平行45° | 吊灯Y=+2.85/+1.85 | 西巷雨棚&竖牌X≥-4.20m | 全楼{sc_h}px·塔屋{ph_hid}",
        fill=(51, 65, 85),
        font=f_sub,
    )

    panels = [
        (0, 0, im_orig, "① 官方原画基准 · 00018.jpg (1136×640)"),
        (1, 0, im_ov18, "② CAM_VERIFY_00018 × 00018.jpg · 50% 纯白模 + 线框叠图"),
        (0, 1, im_ov319, "③ CAM_VERIFY_00018 × 00319.jpg · 50% 叠图（验证4壁灯右移收齐宠物店 + 2F西吊灯）"),
        (1, 1, im_hero, "④ 新增 CAM_HERO_SHOWCASE · 全楼完整纯白模（红瓦顶+蓝天余量完整，塔屋零露头）"),
    ]
    for ci, ri, im, title in panels:
        x = pad + ci * (tw + pad)
        y = hdr + pad + ri * (th + cap_h + pad)
        d.rectangle((x, y, x + tw, y + cap_h), fill=(30, 41, 59))
        d.text((x + 12, y + 5), title, fill=(248, 250, 252), font=f_cap)
        sheet.paste(im, (x, y + cap_h))
    sheet.save(OUT_DIR / "step4_overlay_compare_sheet.png")

    v_specs = [
        ("step4_hero_showcase_clay.png", "① CAM_HERO_SHOWCASE（全楼英雄白模）"),
        ("step4_verify_00018_clay_opaque.png", "② CAM_VERIFY_00018（00018校验机位）"),
        ("step4_iso_nw.png", "③ 西北 45° 鸟瞰（阶梯阳台/外机卫星锅/排水管）"),
        ("step4_elev_north.png", "④ 北立面（主街 · 4壁灯/跨走廊贯通/红瓦斜坡）"),
        ("step4_elev_west.png", "⑤ 西立面（3F止练舞北墙/2F止中柱2/倒E框/雨棚）"),
        ("step4_elev_east.png", "⑥ 东立面（清爽8窗/东侧塔屋/南阳台侧视）"),
        ("step4_elev_south.png", "⑦ 南立面（高级4洞/3F仓库65cm护栏阳台）"),
        ("step4_elev_top.png", "⑧ 顶视屋面（0.95m红瓦檐带/L台阶/塔屋/机组）"),
        ("step4_iso_se.png", "⑨ 东南 45° 鸟瞰（东/南立面+屋顶设备）"),
    ]
    cw, ch = 800, 500
    gpad, ghdr, gcap = 14, 58, 28
    grid = Image.new("RGB", (cw * 3 + gpad * 4, ch * 3 + ghdr + gcap * 3 + gpad * 4), (242, 245, 249))
    gd = ImageDraw.Draw(grid)
    gd.text((gpad, 10), "P2.2 (ext_283) Step 4 · Gate 1-B 九视角纯白模全景体检图（无贴图 · 无树木）", fill=(15, 23, 42), font=f_title)
    gd.text(
        (gpad, 38),
        f"外包络 14.913 × 17.264 × 9.260 m（v40零改动）| Shell({audit['counts']['shell_objects']}) + Details({audit['counts']['detail_objects']}) | Dual BVH: {bvh_str}",
        fill=(51, 65, 85),
        font=f_sub,
    )
    for idx, (fname, cap) in enumerate(v_specs):
        ci, ri = idx % 3, idx // 3
        x = gpad + ci * (cw + gpad)
        y = ghdr + gpad + ri * (ch + gcap + gpad)
        gd.rectangle((x, y, x + cw, y + gcap), fill=(30, 41, 59))
        gd.text((x + 10, y + 4), cap, fill=(248, 250, 252), font=_font(15))
        im = Image.open(OUT_DIR / fname).convert("RGB")
        im.thumbnail((cw, ch), Image.Resampling.LANCZOS)
        tile = Image.new("RGB", (cw, ch), (206, 212, 220))
        tile.paste(im, ((cw - im.width) // 2, (ch - im.height) // 2))
        grid.paste(tile, (x, y + gcap))
    grid.save(OUT_DIR / "step4_9views_sheet.png")
    print(f"[compose_step4_sheets] OK -> {OUT_DIR}")


if __name__ == "__main__":
    compose_all()
