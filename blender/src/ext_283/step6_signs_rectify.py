"""Step 6 (ext_283): full sign / window-decal / poster single-texture verification.

Pure system-Python (NOT Blender). Zero geometry/material changes, zero tree work.

Pipeline per sign (AGENTS.md rule 4 compliant: NO PIL/system-font redraw of any sign content):
  1. Crop painted quad from official enza 00018.jpg (perspective).
  2. Homography rectify (cv2.getPerspectiveTransform + warpPerspective, Lanczos 4x).
  3. Light JPEG de-noise (fastNlMeansDenoisingColored h=4) + mild unsharp -> "rect_x4.png".
     Raw (no denoise) Lanczos rectification also exported for Gemini web super-resolution -> "for_gemini/".
  4. Official orthographic sources shown side-by-side:
       - T_office_Window.png (SCSP 0010 official, mirrored for exterior view)
       - SCSP 0381 official atlas t_2296319347065079091.png native crops (exact-match located).
  5. Existing textures (custom Flow + legacy T_Ext283_* currently wired in materials_ext283.py) shown for audit.
  6. step6_signs_compare.png + step6_signs_audit.json.

Fonts are used ONLY for sheet annotations (labels), never baked into any sign texture.
"""
from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SEISEKI = Path(r"D:\DeepSeek-Workspaces\default-workspace\projects\shinycolors\output\seiseki_283_world")
REF = SEISEKI / "references" / "enza_bg_all"
ATLAS = SEISEKI / "assets" / "scsp_scenes" / "0381" / "assets" / "t_2296319347065079091.png"
ATLAS_STREET = SEISEKI / "assets" / "scsp_scenes" / "0381" / "assets" / "t_-452713458084815106.png"
TEX = Path(r"D:\283_World\blender\textures\ext_283")
OUT_TEX = TEX / "step6_招牌" / "03_资料备查" / "拉正与官方原图"   # reorganized 2026-11-27 (was step6_rectified)
OUT_GEM = OUT_TEX / "for_gemini"
OUT_REN = Path(r"D:\283_World\blender\renders\gate2_ext_283\step6_signs")
FONT = r"C:\Windows\Fonts\msyh.ttc"
FONT_B = r"C:\Windows\Fonts\msyhbd.ttc"

for d in (OUT_TEX, OUT_GEM, OUT_REN):
    d.mkdir(parents=True, exist_ok=True)

# -----------------------------------------------------------------------------
# Sign inventory. quad = TL, TR, BR, BL in 00018.jpg pixel coords (hand-picked on 4-7x zooms).
# aspect = output W/H of rectified master (content-faithful: official ortho / frontal measured).
# gate1 = (W, H) metres of the sealed Gate 1 white-model panel that will receive the texture (None = not modelled).
# atlas = native box (x0, y0, x1, y1) in the SCSP 0381 official 2048 atlas.
# -----------------------------------------------------------------------------
SIGNS = [
    dict(id="S01", name="2 8 3 窗贴（2F 北窗）", src="00018.jpg",
         quad=[(431, 224), (683, 222), (683, 310), (431, 310)], aspect=4.101 / 1.317,
         gate1=(4.101, 1.317), official="T_office_Window", atlas=(1532, 1918, 1826, 2038),
         custom=None, legacy="T_Ext283_Win283Digits_R5.png", legacy_note="R5 削细笔画衍生版（非原生，交接单要求回退原版）"),
    dict(id="S02", name="クリーニング 主灯箱", src="00018.jpg",
         quad=[(12, 357), (307, 354.5), (307, 431), (12, 431)], aspect=340 / 76,
         gate1=(7.000, 0.935), atlas=(1204, 794, 1544, 870),
         custom="sign_cleaning_fascia_custom.png", legacy="T_Ext283_CleaningFasciaClean.png",
         legacy_note="系统字体重排字距 → 禁用"),
    dict(id="S03", name="クリーニング 价目黄条", src="00018.jpg",
         quad=[(44, 442.5), (316, 442.5), (316, 461.5), (44, 461.5)], aspect=272 / 19,
         gate1=None, atlas=(1024, 1398, 1358, 1424),
         custom="sign_cleaning_promo_custom.png", legacy="T_Ext283_CleaningPromoSoft.png",
         legacy_note="PIL 字体臆造价目 → 禁用"),
    dict(id="S04", name="クリーニング 粉色竖牌", src="00018.jpg",
         quad=[(20, 446), (40, 446), (40, 571.5), (20, 571.5)], aspect=20 / 125.5,
         gate1=None, atlas=(288, 1776, 340, 1984),
         custom=None, legacy="T_Ext283_CleaningVertSign.png", legacy_note="PIL 字体重绘 → 禁用"),
    dict(id="S05", name="クリーニング 橱窗贴（120円/20%off）", src="00018.jpg",
         quad=[(60, 465), (316, 465), (316, 569), (60, 569)], aspect=256 / 104,
         gate1=None, atlas=(1024, 1424, 1358, 1574),
         custom=None, legacy="T_Ext283_CleaningBannerAtlas.png", legacy_note="臆造 SALE/20%OFF 字体海报 → 禁用"),
    dict(id="S06", name="pet shop / Dogs & Cats 玻璃字", src="00018.jpg",
         quad=[(384, 427.5), (707.5, 427.5), (707.5, 592.5), (384, 592.5)], aspect=323.5 / 165,
         gate1=None, atlas=(462, 1318, 968, 1530),
         custom=None, legacy="T_Ext283_PetShopGlassDecal.png", legacy_note="系统衬线字体重打 → 禁用"),
    dict(id="S07", name="Dogs & Cats 小狗小猫海报", src="00018.jpg",
         quad=[(596.25, 492.5), (655.75, 492.5), (655.75, 573.75), (596.25, 573.75)], aspect=0.76,
         gate1=None, atlas=(658, 1788, 800, 1974),
         custom="poster_dogs_cats_custom.png", legacy="T_Ext283_PosterDogsCatsFramed.png",
         legacy_note="= custom 加白框（AI 生成画）"),
    dict(id="S08", name="靴屋 招牌（西立面）", src="00018.jpg",
         quad=[(815, 297), (891, 328), (889, 418), (815, 406)], aspect=170 / 112,
         gate1=(3.200, 1.800), atlas=(1654, 1152, 1824, 1264),
         custom="sign_kutsuya_custom.png", legacy="T_Ext283_KutsuyaWide.png", legacy_note="代码画鞋 + 系统字体 → 禁用"),
    dict(id="S09", name="本 书店招牌（西立面）", src="00018.jpg",
         quad=[(892, 343), (937, 354), (937, 412), (892, 406.5)], aspect=310 / 116,
         gate1=(5.200, 1.100), atlas=(1362, 878, 1672, 994),
         custom="sign_book_hon_custom.png", legacy="T_Ext283_BookHon_Teal.png", legacy_note="臆造「書店 BOOKS & STATIONERY」→ 禁用"),
    dict(id="S10", name="BOOKS DVD 竖向刀牌", src="00018.jpg",
         quad=[(958, 389), (971, 389), (971, 484), (958, 484)], aspect=13 / 95,
         gate1=(0.640, 2.100), atlas=(1411, 630, 1423, 698),
         custom="sign_books_dvd_custom.png", legacy="T_Ext283_BooksVert_Brick.png", legacy_note="系统字体重绘 → 禁用"),
    dict(id="S11", name="本 红色立式灯箱（人行道）", src="00018.jpg",
         quad=[(893, 524), (917, 524), (917, 557.5), (893, 557.5)], aspect=24 / 33.5,
         gate1=None, atlas=(290, 947, 323, 998),
         custom=None, legacy="T_Ext283_HonRedStand.png", legacy_note="臆造「書籍・雑誌 BOOKS・DVD」→ 禁用"),
    dict(id="S12", name="书店黑板立牌", src="00018.jpg",
         quad=[(943.75, 504.5), (972.5, 504.5), (971, 555), (942, 553.75)], aspect=29 / 50,
         gate1=None, atlas=(339, 1242, 380, 1308),
         custom=None, legacy="T_Ext283_BookChalkStand.png", legacy_note="PIL 缺字□豆腐块 → 禁用"),
    dict(id="S13", name="邻楼运动鞋线稿招牌（背景）", src="00018.jpg",
         quad=[(971.4, 342), (1023.6, 357.9), (1023.6, 433), (971.4, 433)], aspect=1.25,
         gate1=None, atlas=(657, 1017, 702, 1268), atlas_file=ATLAS_STREET.name, atlas_rot="cw",
         custom="sign_sneakers_custom.png", legacy=None, legacy_note=""),
    dict(id="S14", name="宠物店门口立式灯箱", src="00018.jpg",
         quad=[(707, 512), (730, 512), (730, 593), (707, 593)], aspect=23 / 81,
         gate1=None, atlas=(729, 435, 789, 590),
         custom=None, legacy="T_Ext283_PetStandLightbox.png", legacy_note="臆造爪印+系统字体 → 禁用"),
]

# Legacy textures with NO identifiable source in 00018 / 00319 / SCSP 0381 atlas.
ORPHANS = [
    ("T_Ext283_Plaque283.png", "臆造「283 PRO ツバサプロダクション 2F」"),
    ("T_Ext283_LottoSign.png", "臆造彩票牌，文字被截断"),
    ("T_Ext283_PetRackHeader.png", "臆造「PET FOOD SALE!」"),
    ("T_Ext283_PetSideNoticeWhite.png", "灰条假字告示"),
    ("T_Ext283_PetSideNoticeYellow.png", "臆造 トリミング/PET HOTEL"),
    ("T_Ext283_KutsuyaAFrame.png", "臆造「靴修理・合鍵」价目"),
]

# Ratings (judged by eye on zooms + texel density); see report.
RATING = {
    "S01": ("A", "官方原版直接可用（外立面需水平镜像）"),
    "S02": ("C", "原画被树干/树冠遮挡 ≈45% → 以 SCSP 官方正交为母版，丢 Gemini 超分"),
    "S03": ("C", "原画被树干遮挡、字高 ≈6px → 官方正交母版 + Gemini 超分"),
    "S04": ("B", "原画 20px 宽、底部被灌木挡 → 官方正交母版 + Gemini 超分"),
    "S05": ("C", "原画被树枝/灌木大面积遮挡 → 官方正交母版 + Gemini 超分"),
    "S06": ("B", "原画正视清晰、字形完整 → 拉正版可作母版，建议 Gemini 超分+抠透明字"),
    "S07": ("B", "原画 60×81px 可辨 → 拉正版母版，建议 Gemini 超分（或签收 custom）"),
    "S08": ("B", "大斜角（横向仅 76px 跨 3.2m）→ 拉正后发糊，必须丢 Gemini 超分"),
    "S09": ("B", "大斜角（横向仅 45px）+ 下缘被蓝棚遮挡 ≈15% → 右侧小字不可辨，必须丢 Gemini 超分"),
    "S10": ("B", "原画 13×95px，字母可辨 → 拉正母版丢 Gemini 超分"),
    "S11": ("B", "原画 24×34px，仅「本」字可辨 → 官方/拉正母版丢 Gemini 超分"),
    "S12": ("B", "已拍板：官方黑板为底，Gemini 写方案 A 粉笔字「★本日入荷★/コミック新刊/各誌 最新号/文庫フェア開催中/OPEN 10:00〜20:00」"),
    "S13": ("C", "原画被电线遮挡 → 官方街景图集找到原牌（≈5.6:1 横条，仅鞋子线稿无字）→ 官方母版+Gemini，不加字"),
    "S14": ("B", "官方图集找到原牌（白底+两段竖排棕字）→ 已拍板写「トリミング / ホテル」，Gemini 超分"),
}
RATING_COLOR = {"A": (40, 170, 80), "B": (230, 160, 20), "C": (220, 110, 30), "D": (200, 50, 50)}
RATING_LABEL = {"A": "A 直接可用", "B": "B 建议丢 Gemini 超分", "C": "C 原画遮挡→官方母版+Gemini", "D": "D 原画不可辨/需拍板"}


def rectify(img_bgr: np.ndarray, quad, aspect: float, scale: int = 4, min_long: int = 512):
    q = np.float32(quad)
    w_top = np.linalg.norm(q[1] - q[0]); w_bot = np.linalg.norm(q[2] - q[3])
    h_l = np.linalg.norm(q[3] - q[0]); h_r = np.linalg.norm(q[2] - q[1])
    src_w, src_h = max(w_top, w_bot), max(h_l, h_r)
    long_px = max(min_long, int(round(scale * max(src_w, src_h))))
    if aspect >= 1:
        W, H = long_px, int(round(long_px / aspect))
    else:
        W, H = int(round(long_px * aspect)), long_px
    dst = np.float32([[0, 0], [W - 1, 0], [W - 1, H - 1], [0, H - 1]])
    M = cv2.getPerspectiveTransform(q, dst)
    raw = cv2.warpPerspective(img_bgr, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
    # native-resolution rectification (1 texel ~ 1 source pixel) for honest sharpness judgement
    nW = max(4, int(round(src_w))) if aspect >= 1 else max(4, int(round(src_h * aspect)))
    nH = max(4, int(round(nW / aspect)))
    Mn = cv2.getPerspectiveTransform(q, np.float32([[0, 0], [nW - 1, 0], [nW - 1, nH - 1], [0, nH - 1]]))
    native = cv2.warpPerspective(img_bgr, Mn, (nW, nH), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
    den = cv2.fastNlMeansDenoisingColored(raw, None, 4, 4, 7, 21)
    blur = cv2.GaussianBlur(den, (0, 0), 1.4)
    sharp = cv2.addWeighted(den, 1.55, blur, -0.55, 0)
    return raw, sharp, native, (float(src_w), float(src_h))


def lap_var(img_bgr: np.ndarray) -> float:
    g = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    return float(cv2.Laplacian(g, cv2.CV_64F).var())


def to_pil(bgr):
    return Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))


def fit(im: Image.Image, bw: int, bh: int, nearest=False) -> Image.Image:
    s = min(bw / im.width, bh / im.height)
    nw, nh = max(1, int(im.width * s)), max(1, int(im.height * s))
    return im.resize((nw, nh), Image.NEAREST if nearest else Image.LANCZOS)


def checker(w, h, c=12):
    a = np.indices((h, w)).sum(0) // c % 2
    arr = np.where(a[..., None] == 0, 205, 160).astype(np.uint8).repeat(3, 2)
    return Image.fromarray(arr).convert("RGBA")


def fold(im: Image.Image, bw: int, bh: int) -> Image.Image:
    """Display-only: split extreme strips into stacked segments so they are readable in the sheet."""
    im = im.convert("RGBA")
    box_a = bw / bh
    a = im.width / im.height
    if a > box_a * 6:
        n = max(2, min(4, int(round((a / box_a) ** 0.5))))
        seg = int(np.ceil(im.width / n))
        out = Image.new("RGBA", (seg, n * im.height + (n - 1) * 6), (0, 0, 0, 0))
        for i in range(n):
            out.alpha_composite(im.crop((i * seg, 0, min(im.width, (i + 1) * seg), im.height)), (0, i * (im.height + 6)))
        return out
    if a < box_a / 6:
        n = max(2, min(4, int(round((box_a / a) ** 0.5))))
        seg = int(np.ceil(im.height / n))
        out = Image.new("RGBA", (n * im.width + (n - 1) * 6, seg), (0, 0, 0, 0))
        for i in range(n):
            out.alpha_composite(im.crop((0, i * seg, im.width, min(im.height, (i + 1) * seg))), (i * (im.width + 6), 0))
        return out
    return im


def main():
    ref = {n: cv2.imread(str(REF / n)) for n in ("00018.jpg", "00319.jpg")}
    atlas = cv2.imread(str(ATLAS), cv2.IMREAD_UNCHANGED)
    atlases = {ATLAS.name: atlas,
               ATLAS_STREET.name: cv2.imread(str(ATLAS_STREET), cv2.IMREAD_UNCHANGED)}
    office = Image.open(TEX / "official" / "T_office_Window.png").convert("RGBA")
    # official top band (digits on transparent) rows bounded by alpha, then mirrored for exterior view
    oa = np.array(office)[..., 3]
    rows = np.where(oa[:340].max(1) > 0)[0]
    office_band = office.crop((0, 18, 1024, 327)).transpose(Image.FLIP_LEFT_RIGHT)
    office_band_frost = office.crop((0, 678, 1024, 988)).transpose(Image.FLIP_LEFT_RIGHT)
    office_band.save(OUT_TEX / "S01_T_office_Window_digits_exterior_mirrored.png")
    office_band_frost.save(OUT_TEX / "S01_T_office_Window_frosted_exterior_mirrored.png")

    audit = {"step": 6, "source_ref": str(REF / "00018.jpg"), "atlas": str(ATLAS), "signs": [], "orphans": []}
    rows_data = []
    for s in SIGNS:
        img = ref[s["src"]]
        raw, sharp, native, (sw, sh) = rectify(img, s["quad"], s["aspect"])
        stem = f"{s['id']}"
        p_rect = OUT_TEX / f"{stem}_rect_x4.png"
        p_raw = OUT_GEM / f"{stem}_rect_raw_x4.png"
        p_nat = OUT_GEM / f"{stem}_rect_native.png"
        cv2.imwrite(str(p_rect), sharp)
        cv2.imwrite(str(p_raw), raw)
        cv2.imwrite(str(p_nat), native)
        # original crop with quad outline
        q = np.array(s["quad"], dtype=np.float32)
        x0, y0 = np.floor(q.min(0)).astype(int) - 6
        x1, y1 = np.ceil(q.max(0)).astype(int) + 6
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(img.shape[1], x1), min(img.shape[0], y1)
        crop = to_pil(img[y0:y1, x0:x1]).convert("RGBA")
        # official / atlas
        off_img, off_desc, p_off = None, "", None
        if s.get("official") == "T_office_Window":
            off_img = office_band
            off_desc = "T_office_Window.png 1024×1024（上带 1024×309，已水平镜像）"
            p_off = OUT_TEX / "S01_T_office_Window_digits_exterior_mirrored.png"
        if s["atlas"] is not None:
            ax0, ay0, ax1, ay1 = s["atlas"]
            src_atlas = atlases[s.get("atlas_file", ATLAS.name)]
            a = src_atlas[ay0:ay1, ax0:ax1]
            if s.get("atlas_rot") == "cw":
                a = cv2.rotate(a, cv2.ROTATE_90_CLOCKWISE)
            a_rgb = cv2.cvtColor(a, cv2.COLOR_BGRA2RGBA) if a.shape[2] == 4 else cv2.cvtColor(a, cv2.COLOR_BGR2RGBA)
            atlas_pil = Image.fromarray(a_rgb)
            p_at = OUT_GEM / f"{stem}_scsp0381_official_native.png"
            atlas_pil.save(p_at)
            a4 = cv2.resize(a, (a.shape[1] * 4, a.shape[0] * 4), interpolation=cv2.INTER_LANCZOS4)
            cv2.imwrite(str(OUT_GEM / f"{stem}_scsp0381_official_x4.png"), a4)
            tag = "（街景图集，已转正）" if s.get("atlas_rot") else ""
            if off_img is None:
                off_img = atlas_pil
                off_desc = f"SCSP 0381 官方图集 原生 {a.shape[1]}×{a.shape[0]}{tag}"
                p_off = p_at
            else:
                off_desc += f"\n+ SCSP 0381 窗 {ax1 - ax0}×{ay1 - ay0}"
        cust = Image.open(TEX / "custom" / s["custom"]).convert("RGBA") if s["custom"] else None
        leg = Image.open(TEX / s["legacy"]).convert("RGBA") if s["legacy"] else None
        r, rtxt = RATING[s["id"]]
        tex_density = None
        if s["gate1"]:
            tex_density = round(sw / s["gate1"][0], 1)
        g1 = s["gate1"]
        g1_aspect = round(g1[0] / g1[1], 3) if g1 else None
        aspect_dev = round((s["aspect"] / g1_aspect - 1) * 100, 1) if g1 else None
        entry = dict(id=s["id"], name=s["name"], quad_00018=s["quad"], src_px=[round(sw, 1), round(sh, 1)],
                     rect_aspect=round(s["aspect"], 3), gate1_panel_m=g1, gate1_aspect=g1_aspect,
                     aspect_dev_pct=aspect_dev, src_px_per_m=tex_density,
                     rect_x4=str(p_rect), rect_raw_x4_for_gemini=str(p_raw), rect_native=str(p_nat),
                     rect_size=[int(sharp.shape[1]), int(sharp.shape[0])],
                     official=str(p_off) if p_off else None,
                     custom=str(TEX / "custom" / s["custom"]) if s["custom"] else None,
                     legacy=str(TEX / s["legacy"]) if s["legacy"] else None,
                     lapvar_native=round(lap_var(native), 1), rating=r, rating_note=rtxt,
                     legacy_note=s["legacy_note"])
        audit["signs"].append(entry)
        rows_data.append((s, entry, crop, to_pil(sharp).convert("RGBA"), off_img, off_desc, cust, leg))

    for fn, note in ORPHANS:
        audit["orphans"].append(dict(file=str(TEX / fn), note=note, verdict="无原画出处 → Step 7 建议停用"))

    # ---------------------------------------------------------------- compose sheet
    f_t = ImageFont.truetype(FONT_B, 40)
    f_h = ImageFont.truetype(FONT_B, 22)
    f_s = ImageFont.truetype(FONT, 18)
    f_xs = ImageFont.truetype(FONT, 15)
    COLS = [("A 原画 00018（青框=拉正四角）", 330), ("B 本轮 Homography 拉正×4+去噪", 420),
            ("C 官方正交贴图（原生裁切放大）", 380), ("D 现有 custom（Flow AI 生成）", 330),
            ("E 现有 T_Ext283（管线在用）", 330)]
    INFO_W = 560
    RH = 300
    PAD = 14
    W = PAD + sum(c[1] + PAD for c in COLS) + INFO_W + PAD
    HEAD = 150
    H = HEAD + len(rows_data) * (RH + PAD) + 330
    sheet = Image.new("RGBA", (W, H), (34, 36, 40, 255))
    d = ImageDraw.Draw(sheet)
    d.text((PAD, 14), "ext_283 · Step 6 全套招牌 / 窗贴 / 海报单验对照单（不上楼 · 零建筑材质 · 零树木）", font=f_t, fill=(255, 255, 255))
    d.text((PAD, 66), "原画：enza 00018.jpg 1136×640（无更高清版本）｜官方：T_office_Window.png + SCSP 0381 官方图集 t_2296319347065079091.png（2048²，原生裁切）"
           "｜所有招牌零 PIL 字体重绘，文字仅为本对照单标注", font=f_s, fill=(200, 200, 200))
    x = PAD
    for title, cw in COLS:
        d.text((x, 108), title, font=f_h, fill=(255, 230, 120))
        x += cw + PAD
    d.text((x, 108), "规格 / 比例 / 评级", font=f_h, fill=(255, 230, 120))

    y = HEAD
    for s, e, crop, rect, off_img, off_desc, cust, leg in rows_data:
        d.rectangle([PAD // 2, y - 6, W - PAD // 2, y + RH + 6], outline=(70, 74, 80), width=2)
        x = PAD
        # A: crop with quad
        cw = COLS[0][1]
        sc = min(cw / crop.width, (RH - 40) / crop.height)
        A = crop.resize((int(crop.width * sc), int(crop.height * sc)), Image.NEAREST)
        dA = ImageDraw.Draw(A)
        q = np.array(s["quad"], dtype=np.float32)
        x0c = max(0, int(np.floor(q[:, 0].min())) - 6); y0c = max(0, int(np.floor(q[:, 1].min())) - 6)
        P = [((px - x0c + 0.5) * sc, (py - y0c + 0.5) * sc) for px, py in s["quad"]]
        dA.line(P + [P[0]], fill=(0, 255, 255, 255), width=2)
        sheet.alpha_composite(A, (x, y))
        d.text((x, y + RH - 34), f"原画四边形 ≈ {e['src_px'][0]:.0f}×{e['src_px'][1]:.0f} px", font=f_xs, fill=(180, 220, 255))
        x += cw + PAD
        # B
        cw = COLS[1][1]
        B = fit(fold(rect, cw, RH - 40), cw, RH - 40)
        sheet.alpha_composite(B, (x, y))
        d.text((x, y + RH - 34), f"{e['rect_size'][0]}×{e['rect_size'][1]}（真实信息量仅 {e['src_px'][0]:.0f}×{e['src_px'][1]:.0f} px）", font=f_xs, fill=(180, 220, 255))
        x += cw + PAD
        # C
        cw = COLS[2][1]
        if off_img is not None:
            Cf = fold(off_img, cw, RH - 54)
            C = fit(Cf, cw, RH - 54, nearest=False)
            bg = checker(*C.size)
            bg.alpha_composite(C)
            sheet.alpha_composite(bg, (x, y))
            d.multiline_text((x, y + RH - 50), off_desc, font=f_xs, fill=(180, 255, 180), spacing=2)
        else:
            d.text((x + 10, y + RH // 2 - 10), "— 官方图集中无此牌 —", font=f_s, fill=(150, 150, 150))
        x += cw + PAD
        # D
        cw = COLS[3][1]
        if cust is not None:
            Dm = fit(fold(cust, cw, RH - 40), cw, RH - 40)
            bg = checker(*Dm.size)
            bg.alpha_composite(Dm)
            sheet.alpha_composite(bg, (x, y))
            d.text((x, y + RH - 34), f"{cust.width}×{cust.height} 注意: AI 臆造细节需你判定", font=f_xs, fill=(255, 200, 120))
        else:
            d.text((x + 10, y + RH // 2 - 10), "— 无 custom —", font=f_s, fill=(150, 150, 150))
        x += cw + PAD
        # E
        cw = COLS[4][1]
        if leg is not None:
            Em = fit(fold(leg, cw, RH - 40), cw, RH - 40)
            bg = checker(*Em.size)
            bg.alpha_composite(Em)
            sheet.alpha_composite(bg, (x, y))
            dd = ImageDraw.Draw(sheet)
            bad = "禁用" in s["legacy_note"]
            if bad:
                dd.line([(x, y), (x + bg.width, y + bg.height)], fill=(255, 40, 40, 255), width=4)
                dd.line([(x + bg.width, y), (x, y + bg.height)], fill=(255, 40, 40, 255), width=4)
            d.text((x, y + RH - 34), f"{leg.width}×{leg.height} {s['legacy_note']}", font=f_xs,
                   fill=(255, 120, 120) if bad else (255, 200, 120))
        else:
            d.text((x + 10, y + RH // 2 - 10), "— 无 —", font=f_s, fill=(150, 150, 150))
        x += cw + PAD
        # info
        r = e["rating"]
        d.rectangle([x, y, x + INFO_W - 6, y + 40], fill=RATING_COLOR[r])
        d.text((x + 10, y + 6), f"{e['id']} {e['name']}", font=f_h, fill=(255, 255, 255))
        lines = [f"评级：{RATING_LABEL[r]}"]
        lines.append(f"拉正母版比例 {e['rect_aspect']:.3f}:1（按官方正交/正视实测，不变形）")
        if e["gate1_panel_m"]:
            gw, gh = e["gate1_panel_m"]
            lines.append(f"Gate1 白模板面 {gw:.3f}×{gh:.3f} m → {e['gate1_aspect']:.3f}:1")
            if off_img is not None:
                lines.append(f"官方母版横向密度 ≈{off_img.width / gw:.0f} px/m（近景微距需 ≥200）")
            lines.append(f"母版 vs 板面 比例偏差 {e['aspect_dev_pct']:+.1f}%｜原画密度 ≈{e['src_px_per_m']} px/m")
        else:
            lines.append("Gate1 白模无独立板面（Step 7 再定尺寸）")
        lines.append(e["rating_note"])
        ty = y + 48
        for ln in lines:
            # wrap long lines
            buf = ""
            for ch in ln:
                if d.textlength(buf + ch, font=f_s) > INFO_W - 20:
                    d.text((x + 8, ty), buf, font=f_s, fill=(230, 230, 230)); ty += 25; buf = ""
                buf += ch
            d.text((x + 8, ty), buf, font=f_s, fill=(230, 230, 230)); ty += 27
        y += RH + PAD

    # orphans strip
    d.text((PAD, y + 6), "无原画出处的旧 T_Ext283 贴图（Step 7 建议全部停用）：", font=f_h, fill=(255, 120, 120))
    x = PAD
    for fn, note in ORPHANS:
        im = Image.open(TEX / fn).convert("RGBA")
        t = fit(im, 300, 200)
        sheet.alpha_composite(t, (x, y + 44))
        d.line([(x, y + 44), (x + t.width, y + 44 + t.height)], fill=(255, 40, 40), width=3)
        d.text((x, y + 250), fn.replace("T_Ext283_", "").replace(".png", ""), font=f_xs, fill=(220, 220, 220))
        d.text((x, y + 272), note, font=f_xs, fill=(255, 140, 140))
        x += 330
    out = OUT_REN / "step6_signs_compare.png"
    sheet.convert("RGB").save(out, optimize=True)
    audit["compare_sheet"] = str(out)
    audit["sheet_size"] = [W, H]
    (OUT_REN / "step6_signs_audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print("sheet", out, W, H)
    for e in audit["signs"]:
        print(e["id"], e["rating"], e["src_px"], e["rect_size"], e["aspect_dev_pct"], e["lapvar_native"])


if __name__ == "__main__":
    main()
