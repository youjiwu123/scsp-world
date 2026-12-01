"""Compose Step 7 bare-building overview & close-up inspection contact sheets."""

from __future__ import annotations

import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path(r"D:\283_World\blender\renders\gate2_ext_283\step7_bare_building")


def _font(sz: int):
    for p in [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\arialbd.ttf"]:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, sz)
            except Exception:
                pass
    return ImageFont.load_default()


def _make_sheet(specs: list[tuple[str, str]], cols: int, cw: int, ch: int, title: str, sub: str, dst: str) -> None:
    rows = (len(specs) + cols - 1) // cols
    pad, hdr, cap = 16, 66, 30
    im_s = Image.new("RGB", (cw * cols + pad * (cols + 1), ch * rows + hdr + cap * rows + pad * (rows + 1)), (242, 245, 249))
    d = ImageDraw.Draw(im_s)
    d.text((pad, 10), title, fill=(15, 23, 42), font=_font(24))
    d.text((pad, 40), sub, fill=(51, 65, 85), font=_font(15))
    for i, (fn, label) in enumerate(specs):
        ci, ri = i % cols, i // cols
        x = pad + ci * (cw + pad)
        y = hdr + pad + ri * (ch + cap + pad)
        d.rectangle((x, y, x + cw, y + cap), fill=(30, 41, 59))
        d.text((x + 10, y + 5), label, fill=(248, 250, 252), font=_font(16))
        im = Image.open(OUT_DIR / fn).convert("RGB")
        im.thumbnail((cw, ch), Image.Resampling.LANCZOS)
        tile = Image.new("RGB", (cw, ch), (220, 232, 244))
        tile.paste(im, ((cw - im.width) // 2, (ch - im.height) // 2))
        im_s.paste(tile, (x, y + cap))
    im_s.save(OUT_DIR / dst)
    print(f"Composed: {OUT_DIR / dst}")


def main() -> None:
    audit = json.loads((OUT_DIR / "step7_audit.json").read_text(encoding="utf-8"))
    assert audit["overall_dual_bvh_pass"], "Dual BVH failed!"
    bvh_str = (
        f"Dual BVH(>4mm): Ext={audit['ext_vs_ext']['overlaps_gt4mm_count']} / "
        f"5-Indoors={audit['total_indoor_overlaps_gt4mm']} "
        f"(0mm indoors={audit['total_indoor_overlaps_strict0mm']})"
    )
    _make_sheet(
        [
            ("step7_verify_00018_day.png", "① CAM_VERIFY_00018 白昼裸楼（无树无杂物 · 29.98mm）"),
            ("step7_hero_showcase_day.png", "② CAM_HERO_SHOWCASE 全楼英雄视角（红瓦顶完整）"),
            ("step7_elev_north.png", "③ 北立面正交（主街 · 283/宠物店/暗廊/干洗店）"),
            ("step7_elev_west.png", "④ 西立面正交（靴屋波浪棚/本蓝棚/BooksDVD/练舞双窗）"),
            ("step7_elev_east.png", "⑤ 东立面正交（清爽8窗 + 立体错位窗框与水切板）"),
            ("step7_elev_south.png", "⑥ 南立面正交（高级4洞 + 3F仓库65cm护栏阳台）"),
        ],
        2, 1136, 640,
        "P2.2 (ext_283) Step 7 · 无树裸楼材质与全套招牌总检图（主视角 + 四立面）",
        f"{bvh_str} | S02=1.18m / S09=1.40m / S10=0.40m 零拉伸 | 严禁行道树与街景杂物",
        "step7_overview_sheet.png",
    )
    _make_sheet(
        [
            ("step7_closeup_1f_petshop.png", "① 1F 正面宠物店特写（S06透明字 / S07海报 / 浅景货架 / S14立箱）"),
            ("step7_closeup_1f_corridor_clean.png", "② 1F 暗廊青灰台阶 + 干洗店特写（S02/S03/S04/S05ab / 冷灰蓝玻璃门）"),
            ("step7_closeup_1f_west_shops.png", "③ 西侧 1F 靴屋 + 本书店特写（S08/S09/S10/S11/S12 / 波浪棚 / 浅景书架）"),
            ("step7_closeup_2f_283_vines.png", "④ 2F 283窗贴 + 错位推拉窗框/水切板 + 西北切角垂瀑绿藤特写"),
        ],
        2, 1136, 710,
        "P2.2 (ext_283) Step 7 · 1F 商铺、立体窗框、Step 6 招牌与垂藤近景特写",
        f"{bvh_str} | 13 块楼体/店面招牌零拉伸上楼（S13 邻楼留 Step 8）",
        "step7_closeups_sheet.png",
    )


if __name__ == "__main__":
    main()
