"""v42 Step 9.3 Mandatory 1:1 Official-vs-Render Side-by-Side Composer & Natural v3 Grading (`ext_283`).

Produces:
  1. `step9_3_1to1_sidebyside_day_sheet.png`:
     6 zoomed 1:1 zones side-by-side: LEFT = Official 00018.jpg, RIGHT = Our Step 9.3 Render (Day)!
  2. `step9_3_1to1_sidebyside_night_sheet.png`:
     6 zoomed 1:1 zones side-by-side: LEFT = Official 00319.jpg, RIGHT = Our Step 9.3 Graded Render (Night)!
  3. `step9_3_4states_compare_sheet.png`:
     Full 4-state comparison (Step 9.3 Physical | Step 9.3 Natural v3 | Official 00018/00351/00319/00320).
  4. `step9_3_hero_4states_natural_sheet.png`:
     CAM_HERO_SHOWCASE 4-state showcase sheet.
"""

from __future__ import annotations

import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

SRC_ROOT = Path(__file__).resolve().parent.parent
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ext_283.compose_step9_2_v42 import apply_v3_grade as apply_natural_grade_v3

OUT_DIR = Path(r"D:\283_World\blender\renders\v42_video_archive\04_step9_v42\step9_3_pixel_match")
REF_DIR = Path(r"D:\DeepSeek-Workspaces\default-workspace\projects\shinycolors\output\seiseki_283_world\references\enza_bg_all")


def _font(sz: int):
    for p in [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\arialbd.ttf"]:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, sz)
            except Exception:
                pass
    return ImageFont.load_default()


def _crop_fit(im: Image.Image, box: tuple[float, float, float, float], tw: int, th: int) -> Image.Image:
    w, h = im.size
    c = im.crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)))
    # Preserve aspect ratio with centered crop to (tw, th)
    src_ar = c.width / max(c.height, 1)
    dst_ar = tw / max(th, 1)
    if src_ar > dst_ar:
        nw = int(c.height * dst_ar)
        x0 = (c.width - nw) // 2
        c = c.crop((x0, 0, x0 + nw, c.height))
    else:
        nh = int(c.width / dst_ar)
        y0 = (c.height - nh) // 2
        c = c.crop((0, y0, c.width, y0 + nh))
    return c.resize((tw, th), Image.Resampling.LANCZOS)


def _make_1to1_sidebyside_sheet(
    ref_im: Image.Image,
    ren_im: Image.Image,
    title: str,
    subtitle: str,
    out_path: Path,
) -> None:
    """3x2 grid of 6 zoomed 1:1 zones; EACH cell has LEFT = Official 1:1 Crop | RIGHT = Our Render 1:1 Crop."""
    zones = [
        ("① 宠物店木架・双猫窝・内藏白玩偶・四层商品",   (0.30, 0.56, 0.43, 0.97), (0.31, 0.58, 0.44, 0.99)),
        ("② 宠物店大门・清晰S07海报・镀铬拉手・花盆",      (0.40, 0.54, 0.67, 0.96), (0.41, 0.52, 0.68, 0.96)),
        ("③ 入口门洞・三级亮青绿台阶与暗走廊",             (0.25, 0.57, 0.39, 0.97), (0.24, 0.60, 0.39, 0.99)),
        ("④ 干洗店玻璃・青蓝双横条・拱顶20%off・暗树干",   (0.00, 0.40, 0.34, 0.95), (0.00, 0.39, 0.34, 0.95)),
        ("⑤ 283大窗・玻璃斜反光・浓密NW垂藤・红木挂板",    (0.30, 0.16, 0.72, 0.59), (0.30, 0.16, 0.72, 0.59)),
        ("⑥ 西角与西巷・2F磨砂吊灯・S14灯箱・靴屋/本",     (0.62, 0.34, 0.98, 0.96), (0.62, 0.34, 0.98, 0.96)),
    ]
    pw, ph = 520, 480  # each half (Left=Ref, Right=Render)
    cell_w = pw * 2 + 8
    cell_h = ph + 56
    pad = 22
    hdr = 94
    W = pad * 3 + cell_w * 2
    H = hdr + pad * 4 + cell_h * 3
    cv = Image.new("RGB", (W, H), (17, 20, 27))
    dr = ImageDraw.Draw(cv)
    dr.text((pad, 18), title, fill=(244, 246, 250), font=_font(28))
    dr.text((pad, 56), subtitle, fill=(170, 186, 204), font=_font(16))

    f_lbl = _font(18)
    f_tag = _font(14)
    for idx, (lbl, b_ref, b_ren) in enumerate(zones):
        r, c = idx // 2, idx % 2
        x0 = pad + c * (cell_w + pad)
        y0 = hdr + pad + r * (cell_h + pad)
        dr.text((x0 + 4, y0 + 2), lbl, fill=(236, 240, 246), font=f_lbl)
        dr.text((x0 + 6, y0 + 28), "左：官方原画 1:1 放大", fill=(154, 214, 242), font=f_tag)
        dr.text((x0 + pw + 14, y0 + 28), "右：Step 9.3 渲染 1:1 放大", fill=(176, 234, 178), font=f_tag)
        c_ref = _crop_fit(ref_im, b_ref, pw, ph)
        c_ren = _crop_fit(ren_im, b_ren, pw, ph)
        cv.paste(c_ref, (x0, y0 + 50))
        cv.paste(c_ren, (x0 + pw + 8, y0 + 50))
        dr.rectangle((x0 + pw, y0 + 50, x0 + pw + 7, y0 + 50 + ph), fill=(246, 210, 96))

    cv.save(out_path, optimize=True)
    print("Saved:", out_path)


def _make_grid(cells: list[tuple[str, Image.Image]], cols: int, cw: int, ch: int, title: str, subtitle: str, out_path: Path) -> None:
    rows = (len(cells) + cols - 1) // cols
    pad, hdr, lbl_h = 18, 86, 36
    W = pad * (cols + 1) + cw * cols
    H = hdr + pad * (rows + 1) + (ch + lbl_h) * rows
    cv = Image.new("RGB", (W, H), (17, 20, 27))
    dr = ImageDraw.Draw(cv)
    dr.text((pad, 16), title, fill=(244, 246, 250), font=_font(26))
    dr.text((pad, 52), subtitle, fill=(170, 186, 204), font=_font(15))
    f_l = _font(16)
    for i, (lbl, im) in enumerate(cells):
        r, c = i // cols, i % cols
        x0 = pad + c * (cw + pad)
        y0 = hdr + pad + r * (ch + lbl_h + pad)
        dr.text((x0 + 4, y0 + 6), lbl, fill=(230, 236, 244), font=f_l)
        cv.paste(im.resize((cw, ch), Image.Resampling.LANCZOS), (x0, y0 + lbl_h))
    cv.save(out_path, optimize=True)
    print("Saved:", out_path)


def main() -> None:
    ref_day = Image.open(REF_DIR / "00018.jpg").convert("RGB")
    ref_dsk = Image.open(REF_DIR / "00351.jpg").convert("RGB")
    ref_n1 = Image.open(REF_DIR / "00319.jpg").convert("RGB")
    ref_n0 = Image.open(REF_DIR / "00320.jpg").convert("RGB")

    # Load & natural-grade all 4 verify & hero views
    v_raw = {}
    v_grd = {}
    h_grd = {}
    for tag, mode in [
        ("00018_day", "day"),
        ("00351_dusk", "dusk"),
        ("00319_night_on", "night"),
        ("00320_night_off", "night"),
    ]:
        im_v = Image.open(OUT_DIR / f"s93_verify_{tag}.png").convert("RGB")
        im_h = Image.open(OUT_DIR / f"s93_hero_{tag}.png").convert("RGB")
        v_raw[tag] = im_v
        v_grd[tag] = apply_natural_grade_v3(im_v, mode)
        h_grd[tag] = apply_natural_grade_v3(im_h, mode)
        v_grd[tag].save(OUT_DIR / f"s93_verify_{tag}_natural.png")
        h_grd[tag].save(OUT_DIR / f"s93_hero_{tag}_natural.png")

    # 1. MANDATORY 1:1 SIDE-BY-SIDE OFFICIAL VS RENDER SHEETS (DAY + NIGHT)
    _make_1to1_sidebyside_sheet(
        ref_day, v_grd["00018_day"],
        "P2.2 (ext_283) v42 Step 9.3 • 白天 (00018) 6区 1:1 官方原画 vs 渲染逐块并排硬核验收",
        "每格左=官方00018.jpg 1:1放大 | 右=Step 9.3自然调色 1:1放大 | 零改367主楼 | Dual BVH=0 | 零生图",
        OUT_DIR / "step9_3_1to1_sidebyside_day_sheet.png",
    )
    _make_1to1_sidebyside_sheet(
        ref_n1, v_grd["00319_night_on"],
        "P2.2 (ext_283) v42 Step 9.3 • 夜景 (00319) 6区 1:1 官方原画 vs 渲染逐块并排硬核验收",
        "每格左=官方00319.jpg 1:1放大 | 右=Step 9.3自然调色 1:1放大 | 零改367主楼 | Dual BVH=0 | 零生图",
        OUT_DIR / "step9_3_1to1_sidebyside_night_sheet.png",
    )

    # 2. Full 4-State Comparison Sheet
    _make_grid(
        [
            ("昼 (00018) • Step 9.3 物理直出", v_raw["00018_day"]),
            ("昼 (00018) • Step 9.3 自然调色 v3", v_grd["00018_day"]),
            ("昼 (00018) • 官方原画基准 (00018.jpg)", ref_day),
            ("昏 (00351) • Step 9.3 物理直出", v_raw["00351_dusk"]),
            ("昏 (00351) • Step 9.3 自然调色 v3", v_grd["00351_dusk"]),
            ("昏 (00351) • 官方原画基准 (00351.jpg)", ref_dsk),
            ("夜亮 (00319) • Step 9.3 物理直出", v_raw["00319_night_on"]),
            ("夜亮 (00319) • Step 9.3 自然调色 v3", v_grd["00319_night_on"]),
            ("夜亮 (00319) • 官方原画基准 (00319.jpg)", ref_n1),
            ("夜灭 (00320) • Step 9.3 物理直出", v_raw["00320_night_off"]),
            ("夜灭 (00320) • Step 9.3 自然调色 v3", v_grd["00320_night_off"]),
            ("夜灭 (00320) • 官方原画基准 (00320.jpg)", ref_n0),
        ],
        cols=3, cw=820, ch=462,
        title="P2.2 (ext_283) v42 Step 9.3 像素级 1:1 对齐修复 • 四态对照总检",
        subtitle="零改367主楼 | Dual BVH=0 (415,025室内面) | 木架双猫窝+清透S07+三级青绿高台阶+干洗店青蓝双横条+暗粗糙树干+白昼磨砂吊灯",
        out_path=OUT_DIR / "step9_3_4states_compare_sheet.png",
    )

    # 3. Hero 4-State Sheet
    _make_grid(
        [
            ("① 昼 (00018) • 全楼自然清透日光", h_grd["00018_day"]),
            ("② 昏 (00351) • 柔和橘粉黄昏 + 斑驳树影", h_grd["00351_dusk"]),
            ("③ 夜亮 (00319) • 灰靛夜空 + 283金光 + 清透S07", h_grd["00319_night_on"]),
            ("④ 夜灭 (00320) • 2F熄灯纵深 + 1F常亮", h_grd["00320_night_off"]),
        ],
        cols=2, cw=1180, ch=708,
        title="P2.2 (ext_283) v42 Step 9.3 • CAM_HERO_SHOWCASE 四态演示版",
        subtitle="零改367主楼 | Dual BVH=0 | tree_intrusions=0 | 全部正面细节逐块 1:1 对齐官方原画",
        out_path=OUT_DIR / "step9_3_hero_4states_natural_sheet.png",
    )


if __name__ == "__main__":
    main()
