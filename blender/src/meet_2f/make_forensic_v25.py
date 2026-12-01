"""Generate Gate 2.5 1:1 Macro Forensic Comparison Sheets (`forensic_5_details_v25.png` & `forensic_more_details_v25.png`).

Strictly replicates the 5-row (`forensic_5_details.png`) and 4-row (`forensic_more_details.png`) side-by-side
1:1 macro inspection layout comparing official references (`00623.jpg`, `f_015`, `f_028`, `f_045`, `f_060`)
against the Gate 2.5 rendered suite.
"""

from __future__ import annotations

import shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

RENDER_DIR = Path(r"D:\283_World\blender\renders\gate2_meet")
REF_00623 = Path(
    r"D:\DeepSeek-Workspaces\default-workspace\projects\shinycolors\output\seiseki_283_world\references\enza_bg_all\00623.jpg"
)
REF_BV17_DIR = Path(
    r"<USER_HOME>\.gemini\antigravity\brain\95a25776-cff8-4ecf-b662-59c69325e1f7\scratch\bv17_analysis\frames_mp4"
)
BRAIN_DIR = Path(r"<USER_HOME>\.gemini\antigravity\brain\95a25776-cff8-4ecf-b662-59c69325e1f7")


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in (r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _crop_frac(img: Image.Image, box: tuple[float, float, float, float]) -> Image.Image:
    w, h = img.size
    x0 = max(0, int(round(box[0] * w)))
    y0 = max(0, int(round(box[1] * h)))
    x1 = min(w, int(round(box[2] * w)))
    y1 = min(h, int(round(box[3] * h)))
    return img.crop((x0, y0, x1, y1))


def _fit_box(im: Image.Image, max_w: int, max_h: int) -> Image.Image:
    sc = min(max_w / max(1, im.width), max_h / max(1, im.height))
    nw = max(1, int(round(im.width * sc)))
    nh = max(1, int(round(im.height * sc)))
    return im.resize((nw, nh), Image.Resampling.LANCZOS)


def compose_forensic_sheet(
    rows: list[dict],
    out_path: Path,
    brain_copy_path: Path | None = None,
) -> None:
    W = 1780
    pad_x = 24
    col_gap = 28
    col_w = (W - 2 * pad_x - col_gap) // 2  # 852 px per column
    hdr_h = 42
    row_pad_y = 18

    f_hdr = _font(16)
    total_h = row_pad_y + sum(hdr_h + r["row_h"] + row_pad_y for r in rows)
    canvas = Image.new("RGB", (W, total_h), (18, 22, 28))
    draw = ImageDraw.Draw(canvas)

    y_cur = row_pad_y
    for r in rows:
        rh = r["row_h"]
        draw.text((pad_x, y_cur + 8), f"【原版参考】{r['title']}", fill=(246, 224, 152), font=f_hdr)
        draw.text((pad_x + col_w + col_gap, y_cur + 8), f"【Gate 2.5 精雕】{r['title']}", fill=(146, 232, 255), font=f_hdr)

        im_ref = Image.open(r["ref_path"]).convert("RGB")
        im_ren = Image.open(r["ren_path"]).convert("RGB")

        c_ref = _fit_box(_crop_frac(im_ref, r["ref_box"]), col_w, rh)
        c_ren = _fit_box(_crop_frac(im_ren, r["ren_box"]), col_w, rh)

        # Center horizontally inside each column
        rx = pad_x + (col_w - c_ref.width) // 2
        ry = y_cur + hdr_h + (rh - c_ref.height) // 2
        nx = pad_x + col_w + col_gap + (col_w - c_ren.width) // 2
        ny = y_cur + hdr_h + (rh - c_ren.height) // 2

        canvas.paste(c_ref, (rx, ry))
        canvas.paste(c_ren, (nx, ny))
        y_cur += hdr_h + rh + row_pad_y

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, quality=96)
    print(f"[Forensic v2.5] Saved {out_path} ({canvas.size[0]}x{canvas.size[1]})")
    if brain_copy_path is not None:
        brain_copy_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(out_path, brain_copy_path)
        print(f"[Forensic v2.5] Copied -> {brain_copy_path}")


def main() -> None:
    ren_00623 = RENDER_DIR / "gate2_meet_conf_00623_match.png"
    ren_f060 = RENDER_DIR / "gate2_meet_stream_bv17_match.png"
    ren_f028 = RENDER_DIR / "gate2_meet_bv17_f028_match.png"
    ren_f015 = RENDER_DIR / "gate2_meet_bv17_f015_match.png"

    rows_5 = [
        {
            "title": "1. 电视高度 vs 窗台/灰柜/人头对比 (f_060)",
            "ref_path": REF_BV17_DIR / "f_060.png",
            "ref_box": (0.28, 0.04, 1.00, 0.90),
            "ren_path": ren_f060,
            "ren_box": (0.26, 0.08, 1.00, 0.94),
            "row_h": 370,
        },
        {
            "title": "2. 纤细竹羽散尾葵 & 小绿植 & 柱面阳光斑 (00623)",
            "ref_path": REF_00623,
            "ref_box": (0.01, 0.16, 0.49, 0.72),
            "ren_path": ren_00623,
            "ren_box": (0.01, 0.16, 0.49, 0.72),
            "row_h": 370,
        },
        {
            "title": "3. 斜口镂空文件盒 / 12叶白百叶矮柜 / 3层橡木活页夹 & 垂叶绿萝 (00623)",
            "ref_path": REF_00623,
            "ref_box": (0.49, 0.40, 0.80, 0.82),
            "ren_path": ren_00623,
            "ren_box": (0.49, 0.40, 0.80, 0.82),
            "row_h": 370,
        },
        {
            "title": "4. 桌面拼缝 / 走线盒盖 / 合盖银本 / 倒影高光 / 双层封边 / 底座中缝 / 椅背质感 (00623)",
            "ref_path": REF_00623,
            "ref_box": (0.04, 0.58, 0.76, 0.99),
            "ren_path": ren_00623,
            "ren_box": (0.04, 0.58, 0.76, 0.99),
            "row_h": 360,
        },
        {
            "title": "5. 2.675m准通顶半哑光天蓝塑料屏风(微旧) / 顶边参照系 / 4张排班表 / 水彩挂画 (00623)",
            "ref_path": REF_00623,
            "ref_box": (0.71, 0.00, 0.99, 0.99),
            "ren_path": ren_00623,
            "ren_box": (0.71, 0.00, 0.99, 0.99),
            "row_h": 400,
        },
    ]

    rows_more = [
        {
            "title": "6. 无框柔白吸顶圆盘灯与暖米白吊顶 + 百叶窗分幅/拉绳/转棒/晴空透光 (00623)",
            "ref_path": REF_00623,
            "ref_box": (0.08, 0.00, 0.76, 0.40),
            "ren_path": ren_00623,
            "ren_box": (0.08, 0.00, 0.76, 0.40),
            "row_h": 370,
        },
        {
            "title": "7. 官方 Ob_10300_Handycam 手持DV机+云台三脚架 + 干净纯白板面 (f_028)",
            "ref_path": REF_BV17_DIR / "f_028.png",
            "ref_box": (0.00, 0.00, 0.50, 0.98),
            "ren_path": ren_f028,
            "ren_box": (0.00, 0.04, 0.54, 0.98),
            "row_h": 380,
        },
        {
            "title": "8. 3号窗下风机盘管散热柜 (银灰顶盖/4片亮银斜百叶) (f_045)",
            "ref_path": REF_BV17_DIR / "f_045.png",
            "ref_box": (0.58, 0.02, 0.98, 0.98),
            "ren_path": ren_f028,
            "ren_box": (0.42, 0.02, 0.92, 0.98),
            "row_h": 380,
        },
        {
            "title": "9. 茶水间凸墙无框薄贴海报 & 锐化二次元手绘暖橡木地板板缝 (f_015)",
            "ref_path": REF_BV17_DIR / "f_015.png",
            "ref_box": (0.05, 0.00, 0.72, 0.99),
            "ren_path": ren_f015,
            "ren_box": (0.06, 0.00, 0.78, 0.99),
            "row_h": 380,
        },
    ]

    compose_forensic_sheet(
        rows_5,
        RENDER_DIR / "forensic_5_details_v25.png",
        BRAIN_DIR / "forensic_5_details_v25.png",
    )
    compose_forensic_sheet(
        rows_more,
        RENDER_DIR / "forensic_more_details_v25.png",
        BRAIN_DIR / "forensic_more_details_v25.png",
    )


if __name__ == "__main__":
    main()
