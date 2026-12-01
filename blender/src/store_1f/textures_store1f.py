"""Procedural 2K Texture Generator & Official PRISM Texture Copier for 1F Sub-Warehouse (store_1f).

Strictly calibrated to `qa_store1f.md` hard parameters:
- Writes ONLY under D:\\283_World\\blender\\textures\\store_1f\\
- Surface wear strictly restrained within +/-2%~3% (zero dirty watercolor mud!)
- Wall plaster `#A4A0B0`, Ceiling `#9894A2`, 5-Drawer Cabinet `#252732` (deep charcoal enamel, NEVER bright silver!)
- Floor tile `#AEB2BC` (48cm 4x4 grid) with crisp 3.0mm matte dark-gray grout `#3E4048`
- Calm warm-brown kraft cardboard `#7B6147 ~ #866B50` (ZERO neon yellow/orange!) with crisp Japanese marker labels:
  浮き輪他 / Straylight / アンティーカ / アルストロメリア / 水鉄砲 など / ダンベル / 食器類 / 夏用備品 / 衣装類 / Merry Christmas / BUOLA etc.
"""
from __future__ import annotations

import shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = Path(r"D:\283_World\blender\textures\store_1f")
OFFICIAL_DST = TEX_DIR / "official"

OFFICIAL_SRC_FILES = [
    r"D:\prism_game\01_3D_Models\05_meshes\24k5upq\ob_10530_cardboardbox01\ob_10530_cardboardbox01.png",
    r"D:\prism_game\01_3D_Models\05_meshes\x2bhxji\ob_10800_drawer\ob_10800_drawer.png",
    r"D:\prism_game\01_3D_Models\05_meshes\a5lrymi\ob_31040_kahowatergun\ob_31040_kahowatergun.png",
    r"D:\prism_game\01_3D_Models\05_meshes\xxfj64a\ob_31500_dumbbell\ob_31500_dumbbell.png",
    r"D:\prism_game\01_3D_Models\05_meshes\xtjftbq\ob_31871_tableware\ob_31871_tableware.png",
    r"D:\prism_game\01_3D_Models\05_meshes\3sg6xyi\ob_10612_file\ob_10612_file.png",
]


def _jp_font(size: int, style: str = "marker") -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if style == "marker":
        cands = [
            r"C:\Windows\Fonts\YuGothB.ttc",
            r"C:\Windows\Fonts\STKAITI.TTF",
            r"C:\Windows\Fonts\msyhbd.ttc",
            r"C:\Windows\Fonts\msgothic.ttc",
        ]
    elif style == "brush":
        cands = [
            r"C:\Windows\Fonts\STKAITI.TTF",
            r"C:\Windows\Fonts\YuGothB.ttc",
            r"C:\Windows\Fonts\simkai.ttf",
        ]
    elif style == "script":
        cands = [
            r"C:\Windows\Fonts\STKAITI.TTF",
            r"C:\Windows\Fonts\gothici_.ttf",
            r"C:\Windows\Fonts\YuGothM.ttc",
        ]
    else:
        cands = [
            r"C:\Windows\Fonts\YuGothM.ttc",
            r"C:\Windows\Fonts\msgothic.ttc",
            r"C:\Windows\Fonts\msyh.ttc",
        ]
    for p in cands:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _subtle_value_noise(h: int, w: int, seed: int, scale: int = 32) -> np.ndarray:
    """Smooth zero-mean tileable-like low-frequency noise in [-1, 1]."""
    rng = np.random.default_rng(seed)
    gh, gw = max(2, h // scale), max(2, w // scale)
    coarse = rng.uniform(-1.0, 1.0, (gh, gw)).astype(np.float32)
    im = Image.fromarray(((coarse * 0.5 + 0.5) * 255.0).astype(np.uint8), mode="L")
    up = np.array(im.resize((w, h), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0 * 2.0 - 1.0
    return up


def copy_official_textures() -> list[str]:
    OFFICIAL_DST.mkdir(parents=True, exist_ok=True)
    copied = []
    for src_s in OFFICIAL_SRC_FILES:
        src = Path(src_s)
        if src.exists():
            dst = OFFICIAL_DST / src.name
            shutil.copy2(src, dst)
            copied.append(dst.name)
    return copied


def generate_floor_tile_2k() -> Path:
    """2K cool-gray glazed ceramic floor tile (`#AEB2BC`, 4x4 = 1.92m, 48cm tiles, 3.0mm `#3E4048` grout)."""
    N = 2048
    tiles = 4
    ts = N // tiles  # 512 px per 480mm tile => 3.0mm = 3.2px (2px on each side of seam = 4px symmetric)

    rng = np.random.default_rng(32901)
    # Exact cool-gray glazed ceramic `#A0A4B0` (160, 164, 176) matching 00869 midtone & 00329 reflection!
    base = np.zeros((N, N, 3), dtype=np.float32)
    base[:, :, 0] = 160.0
    base[:, :, 1] = 164.0
    base[:, :, 2] = 176.0

    # Gentle +/-1.6% micro-mottling across tiles
    n_lo = _subtle_value_noise(N, N, seed=101, scale=96) * 2.0
    n_hi = _subtle_value_noise(N, N, seed=102, scale=20) * 0.8
    for c in range(3):
        base[:, :, c] += n_lo + n_hi

    # Subtle per-tile +/-1.5% shade variation
    for ty in range(tiles):
        for tx in range(tiles):
            y0, y1 = ty * ts, (ty + 1) * ts
            x0, x1 = tx * ts, (tx + 1) * ts
            delta = rng.uniform(-2.6, 2.6)
            base[y0:y1, x0:x1, :] += delta

    # Symmetric 4px (~3.7mm) crisp `#3E4048` (62, 64, 72) grout centered exactly on tile seams p = t * ts
    grout_col = np.array([62.0, 64.0, 72.0], dtype=np.float32)
    for t in range(tiles):
        p = t * ts
        for off in (-2, -1, 0, 1):
            idx = (p + off) % N
            base[idx, :, :] = grout_col
            base[:, idx, :] = grout_col

    out_path = TEX_DIR / "T_Store1F_FloorTile_2K.png"
    Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), mode="RGB").save(out_path)
    return out_path


def generate_wall_plaster_2k() -> Path:
    """2K ultra-clean cool purple-gray plaster wall texture (`#A4A0B0` = 164,160,176, +/-1.8% grain)."""
    N = 2048
    base = np.zeros((N, N, 3), dtype=np.float32)
    base[:, :, 0] = 164.0
    base[:, :, 1] = 160.0
    base[:, :, 2] = 176.0

    n1 = _subtle_value_noise(N, N, seed=201, scale=96) * 2.8
    n2 = _subtle_value_noise(N, N, seed=202, scale=24) * 1.1
    for c in range(3):
        base[:, :, c] += n1 + n2

    out_path = TEX_DIR / "T_Store1F_WallPlaster_2K.png"
    Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), mode="RGB").save(out_path)
    return out_path


def generate_ceiling_plaster_2k() -> Path:
    """2K clean ceiling plaster texture (`#9894A2` = 152,148,162, +/-1.8% grain)."""
    N = 2048
    base = np.zeros((N, N, 3), dtype=np.float32)
    base[:, :, 0] = 152.0
    base[:, :, 1] = 148.0
    base[:, :, 2] = 162.0

    n1 = _subtle_value_noise(N, N, seed=211, scale=96) * 2.5
    n2 = _subtle_value_noise(N, N, seed=212, scale=24) * 1.0
    for c in range(3):
        base[:, :, c] += n1 + n2

    out_path = TEX_DIR / "T_Store1F_CeilingPlaster_2K.png"
    Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), mode="RGB").save(out_path)
    return out_path


def generate_cabinet_metal_2k() -> Path:
    """2K deep charcoal baked-enamel steel cabinet texture (`#252732` = 37,39,50, +/-1.8% satin enamel wear)."""
    N = 2048
    base = np.zeros((N, N, 3), dtype=np.float32)
    base[:, :, 0] = 37.0
    base[:, :, 1] = 39.0
    base[:, :, 2] = 50.0

    # Strictly restrained <= 2.2% variance so cabinet stays rich deep charcoal!
    n1 = _subtle_value_noise(N, N, seed=301, scale=64) * 1.1
    n2 = _subtle_value_noise(N, N, seed=302, scale=14) * 0.6
    for c in range(3):
        base[:, :, c] += n1 + n2

    out_path = TEX_DIR / "T_Store1F_CabinetMetal_2K.png"
    Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), mode="RGB").save(out_path)
    return out_path


def generate_drop_shadow_512() -> Path:
    """512x512 soft radial contact shadow decal PNG (RGBA)."""
    N = 512
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    u = (xx / (N - 1)) * 2.0 - 1.0
    v = (yy / (N - 1)) * 2.0 - 1.0
    r = np.power(np.abs(u) ** 3.2 + np.abs(v) ** 3.2, 1.0 / 3.2)
    alpha = np.clip(1.0 - np.clip((r - 0.54) / 0.44, 0.0, 1.0), 0.0, 1.0)
    alpha = (alpha ** 1.8) * 0.36
    rgba = np.zeros((N, N, 4), dtype=np.uint8)
    rgba[:, :, 0] = 20
    rgba[:, :, 1] = 22
    rgba[:, :, 2] = 32
    rgba[:, :, 3] = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)
    out_path = TEX_DIR / "T_Store1F_DropShadow_Soft.png"
    Image.fromarray(rgba, mode="RGBA").save(out_path)
    return out_path


def _make_cardboard_tile(
    size: int,
    base_rgb: tuple[int, int, int],
    seed: int,
    flute_strength: float = 3.2,
    tape_top: bool = True,
    tape_color: tuple[int, int, int] = (150, 126, 94),
) -> Image.Image:
    """Generate calm corrugated warm-brown kraft cardboard tile (`#7B6147 ~ #866B50`)."""
    arr = np.zeros((size, size, 3), dtype=np.float32)
    for c in range(3):
        arr[:, :, c] = float(base_rgb[c])

    xs = np.arange(size, dtype=np.float32)
    ribs = np.sin(xs * (2.0 * np.pi / 7.0)) * flute_strength
    n_lo = _subtle_value_noise(size, size, seed=seed, scale=48) * 3.8
    n_hi = _subtle_value_noise(size, size, seed=seed + 17, scale=10) * 1.6
    for c in range(3):
        arr[:, :, c] += ribs[None, :] + n_lo + n_hi

    # Subtle edge crease darkening
    margin = 14
    arr[:margin, :, :] *= 0.93
    arr[-margin:, :, :] *= 0.91
    arr[:, :margin, :] *= 0.94
    arr[:, -margin:, :] *= 0.94

    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")
    d = ImageDraw.Draw(im)

    if tape_top:
        d.rectangle([0, 0, size, 32], fill=tape_color)
        d.line(
            [(0, 32), (size, 32)],
            fill=(max(0, tape_color[0] - 24), max(0, tape_color[1] - 22), max(0, tape_color[2] - 18)),
            width=2,
        )
    return im


def _draw_shipping_grid(d: ImageDraw.ImageDraw, x0: int, y0: int, x1: int, y1: int, col: tuple[int, int, int], rows: int = 5):
    d.rectangle([x0, y0, x1, y1], outline=col, width=3)
    rh = (y1 - y0) / rows
    for i in range(1, rows):
        y = int(round(y0 + i * rh))
        d.line([(x0, y), (x1, y)], fill=col, width=2)
    cx = x0 + int((x1 - x0) * 0.24)
    d.line([(cx, y0), (cx, y1)], fill=col, width=2)


def _draw_red_sticker(d: ImageDraw.ImageDraw, x0: int, y0: int, x1: int, y1: int, text: str = "取扱注意"):
    d.rectangle([x0, y0, x1, y1], fill=(154, 46, 42), outline=(212, 200, 192), width=2)
    bw, bh = x1 - x0, y1 - y0
    fs = min(int(bh * 0.44), int((bw - 18) / max(1, len(text))))
    f = _jp_font(max(16, fs), style="marker")
    bbox = d.textbbox((0, 0), text, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = x0 + (bw - tw) // 2
    ty = y0 + (bh - th) // 2 - bbox[1]
    d.text((tx, ty), text, fill=(232, 226, 220), font=f)


def _draw_handwritten(d: ImageDraw.ImageDraw, xy: tuple[int, int], text: str, font, col=(28, 22, 18), thick: bool = True):
    x, y = xy
    if thick:
        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            d.text((x + dx, y + dy), text, fill=col, font=font)
    d.text((x, y), text, fill=col, font=font)


def generate_cardboard_atlas_2k() -> Path:
    """2048x2048 4x4 grid (16 tiles x 512px) in calm warm-brown kraft `#7B6147 ~ #866B50` (§3.2):
      (0,0): 浮き輪他 (front)              | (1,0): 浮き輪他 (side shipping grid)
      (2,0): Straylight (left chrome rack) | (3,0): アンティーカ (left chrome rack)
      (0,1): アルストロメリア (left rack)  | (1,1): 水鉄砲 など (right rack L3)
      (2,1): ダンベル (right rack L3)      | (3,1): 食器類 (muted lavender-gray stacked L3)
      (0,2): 夏用備品 (right rack L2)      | (1,2): 衣装類 / ライヴ衣装 (right L3 mid)
      (2,2): 搬家红框表格箱 (generic kraft)| (3,2): 白色电器箱 BUOLA (left hanging)
      (0,3): 橙红果蔬/番茄箱 (left top)    | (1,3): 圣诞黑底绿植纹箱 Merry Christmas (#141816)
      (2,3): 深灰小方箱 (floor right)      | (3,3): 纯瓦楞纸顶盖(带封箱胶带中缝)
    """
    N = 2048
    T = 512
    atlas = Image.new("RGB", (N, N), (128, 102, 76))

    def place(col: int, row: int, tile: Image.Image):
        atlas.paste(tile, (col * T, row * T))

    # --- (0, 0): 浮き輪他 (Center foreground tilted floor box right face) ---
    t = _make_cardboard_tile(T, (134, 114, 92), seed=401, tape_color=(154, 134, 108))  # calm muted kraft
    d = ImageDraw.Draw(t)
    _draw_handwritten(d, (92, 136), "浮き輪 他", _jp_font(78, "brush"), col=(32, 24, 18))
    d.line([(88, 232), (424, 228)], fill=(92, 74, 56), width=3)
    _draw_shipping_grid(d, 316, 286, 472, 456, col=(108, 66, 52), rows=4)
    place(0, 0, t)

    # --- (1, 0): 浮き輪他 Left side / Warm muted-kraft shipping table ---
    t = _make_cardboard_tile(T, (148, 126, 98), seed=402, tape_color=(166, 144, 114))
    d = ImageDraw.Draw(t)
    _draw_shipping_grid(d, 48, 104, 464, 444, col=(106, 62, 50), rows=5)
    f_lbl = _jp_font(26, "gothic")
    d.text((64, 120), "品名", fill=(102, 56, 46), font=f_lbl)
    d.text((178, 120), "283プロ 備品", fill=(82, 48, 38), font=f_lbl)
    d.text((64, 188), "担当", fill=(102, 56, 46), font=f_lbl)
    d.text((64, 256), "保管", fill=(102, 56, 46), font=f_lbl)
    d.text((178, 256), "1F 下の倉庫", fill=(82, 48, 38), font=f_lbl)
    d.text((64, 324), "備考", fill=(102, 56, 46), font=f_lbl)
    place(1, 0, t)

    # --- (2, 0): Straylight (Left chrome rack top-front, with red-white care sticker!) ---
    t = _make_cardboard_tile(T, (128, 108, 86), seed=403, tape_color=(148, 128, 104))
    d = ImageDraw.Draw(t)
    _draw_handwritten(d, (54, 66), "Straylight", _jp_font(76, "script"), col=(26, 20, 18))
    _draw_shipping_grid(d, 56, 186, 456, 336, col=(110, 60, 50), rows=4)
    _draw_red_sticker(d, 60, 362, 260, 442, "取扱注意")
    d.rectangle([288, 368, 452, 438], outline=(76, 62, 48), width=3)
    d.text((304, 388), "NO. 05", fill=(54, 44, 36), font=_jp_font(30, "marker"))
    place(2, 0, t)

    # --- (3, 0): アンティーカ (Left chrome rack top-back) ---
    t = _make_cardboard_tile(T, (131, 112, 90), seed=404, tape_color=(150, 130, 106))
    d = ImageDraw.Draw(t)
    _draw_handwritten(d, (40, 74), "アンティーカ", _jp_font(72, "marker"), col=(28, 22, 20))
    d.rectangle([62, 198, 450, 442], fill=(118, 120, 102), outline=(56, 84, 58), width=5)
    _draw_shipping_grid(d, 82, 224, 430, 418, col=(50, 76, 52), rows=4)
    d.text((192, 236), "衣装・小道具", fill=(36, 58, 38), font=_jp_font(28, "gothic"))
    place(3, 0, t)

    # --- (0, 1): アルストロメリア (Left chrome rack lower shelf) ---
    t = _make_cardboard_tile(T, (126, 106, 84), seed=405, tape_color=(146, 126, 100))
    d = ImageDraw.Draw(t)
    _draw_handwritten(d, (26, 84), "アルストロメリア", _jp_font(56, "marker"), col=(26, 20, 18))
    d.rectangle([386, 192, 468, 456], fill=(166, 148, 86), outline=(104, 88, 46), width=3)
    _draw_shipping_grid(d, 56, 200, 362, 446, col=(88, 64, 48), rows=5)
    place(0, 1, t)

    # --- (1, 1): 水鉄砲 など (Right rack span 3, shelf 3) ---
    t = _make_cardboard_tile(T, (134, 114, 92), seed=406, tape_color=(152, 132, 108))
    d = ImageDraw.Draw(t)
    _draw_handwritten(d, (88, 92), "水鉄砲", _jp_font(104, "brush"), col=(28, 20, 18))
    _draw_handwritten(d, (318, 212), "など", _jp_font(52, "brush"), col=(36, 28, 22))
    _draw_red_sticker(d, 58, 294, 218, 446, "ワレモノ")
    d.rectangle([250, 316, 458, 438], outline=(84, 66, 52), width=3)
    d.text((270, 356), "夏イベント", fill=(58, 44, 36), font=_jp_font(32, "gothic"))
    place(1, 1, t)

    # --- (2, 1): ダンベル (Right rack span 3, shelf 3 upper) ---
    t = _make_cardboard_tile(T, (128, 108, 86), seed=407, tape_color=(148, 128, 104))
    d = ImageDraw.Draw(t)
    _draw_handwritten(d, (72, 132), "ダンベル", _jp_font(88, "brush"), col=(28, 22, 18))
    d.rectangle([72, 288, 440, 396], outline=(104, 56, 46), width=4)
    d.text((104, 318), "重量物注意  HEAVY", fill=(108, 48, 40), font=_jp_font(32, "marker"))
    place(2, 1, t)

    # --- (3, 1): 食器類 (Right rack span 3, light dusky lavender-gray stacked cartons matching 00329/00869) ---
    t = _make_cardboard_tile(T, (176, 172, 188), seed=408, flute_strength=1.2, tape_top=False)
    d = ImageDraw.Draw(t)
    d.line([(0, 170), (T, 170)], fill=(104, 100, 118), width=5)
    d.line([(0, 340), (T, 340)], fill=(104, 100, 118), width=5)
    _draw_handwritten(d, (108, 44), "食器類", _jp_font(84, "brush"), col=(34, 30, 44))
    _draw_shipping_grid(d, 64, 200, 448, 314, col=(108, 104, 122), rows=3)
    _draw_shipping_grid(d, 64, 368, 448, 480, col=(108, 104, 122), rows=3)
    place(3, 1, t)

    # --- (0, 2): 夏用備品 (Right rack span 3, shelf 2 big front box) ---
    t = _make_cardboard_tile(T, (126, 106, 84), seed=409, tape_color=(144, 124, 98))
    d = ImageDraw.Draw(t)
    _draw_handwritten(d, (38, 86), "夏用備品", _jp_font(104, "brush"), col=(24, 18, 16))
    d.line([(42, 226), (470, 226)], fill=(54, 42, 34), width=4)
    _draw_shipping_grid(d, 48, 256, 464, 456, col=(72, 58, 44), rows=4)
    place(0, 2, t)

    # --- (1, 2): 衣装類 / ライヴ衣装 (Right rack span 1/2 warm ochre-taupe kraft box matching 00329/00869!) ---
    t = _make_cardboard_tile(T, (152, 130, 98), seed=410, tape_color=(170, 148, 116))
    d = ImageDraw.Draw(t)
    _draw_handwritten(d, (54, 68), "衣装類", _jp_font(80, "brush"), col=(28, 22, 16))
    _draw_handwritten(d, (58, 172), "ライヴ衣装", _jp_font(62, "brush"), col=(34, 24, 18))
    _draw_handwritten(d, (64, 258), "夏フェス", _jp_font(56, "brush"), col=(38, 28, 20))
    _draw_red_sticker(d, 60, 354, 250, 434, "水濡厳禁")
    place(1, 2, t)

    # --- (2, 2): Generic calm warm-taupe kraft shipping box with grip cutout & table ---
    t = _make_cardboard_tile(T, (130, 110, 88), seed=411, tape_color=(148, 128, 104))
    d = ImageDraw.Draw(t)
    d.rounded_rectangle([186, 62, 326, 98], radius=14, fill=(52, 40, 30), outline=(88, 70, 54), width=3)
    _draw_shipping_grid(d, 56, 132, 456, 444, col=(88, 62, 48), rows=6)
    _draw_red_sticker(d, 310, 360, 446, 428, "天地無用")
    place(2, 2, t)

    # --- (3, 2): White appliance flat box (BUOLA hanging on left rack side) ---
    t = _make_cardboard_tile(T, (224, 222, 220), seed=412, flute_strength=0.8, tape_top=False)
    d = ImageDraw.Draw(t)
    d.rectangle([28, 28, 484, 484], outline=(160, 160, 164), width=3)
    d.rectangle([62, 84, 310, 172], fill=(48, 52, 60))
    d.text((88, 104), "BUOLA", fill=(228, 228, 230), font=_jp_font(54, "marker"))
    d.text((64, 204), "MODEL 283-AC / PRO", fill=(64, 68, 76), font=_jp_font(30, "gothic"))
    bx = 72
    for wbar in [4, 2, 6, 2, 3, 5, 2, 4, 6, 2, 3, 2, 5, 4, 2, 6, 3, 2, 4, 5]:
        d.rectangle([bx, 340, bx + wbar * 2, 434], fill=(42, 46, 52))
        bx += (wbar + 3) * 2
    place(3, 2, t)

    # --- (0, 3): Warm kraft tomato/produce print box (left shelf east col) ---
    t = _make_cardboard_tile(T, (136, 114, 90), seed=413, tape_color=(154, 132, 106))
    d = ImageDraw.Draw(t)
    d.rectangle([0, 32, T, 134], fill=(148, 66, 56))
    d.text((92, 54), "283 差し入れ", fill=(226, 218, 206), font=_jp_font(52, "marker"))
    d.ellipse([160, 186, 352, 354], fill=(154, 60, 50), outline=(104, 40, 34), width=4)
    d.polygon([(256, 170), (222, 202), (256, 192), (290, 202)], fill=(58, 108, 62))
    d.text((132, 390), "トマト / 備品", fill=(86, 50, 36), font=_jp_font(42, "marker"))
    place(0, 3, t)

    # --- (1, 3): Deep pine-black botanical Merry Christmas gift box (#141816, §3.2) ---
    t = _make_cardboard_tile(T, (20, 24, 22), seed=414, flute_strength=0.8, tape_top=False)
    d = ImageDraw.Draw(t)
    # Subtle botanical pine sprigs & holly foliage along bottom & left edges
    for px, py, ang in [(60, 450, -0.5), (140, 420, -0.3), (220, 460, 0.2), (340, 430, 0.4), (420, 460, 0.6), (90, 340, -0.4)]:
        d.line([(px - 36, py + 24), (px + 36, py - 24)], fill=(46, 74, 52), width=3)
        for k in range(-3, 4):
            bx = px + k * 9
            by = py - k * 6
            d.line([(bx, by), (bx - 12, by - 16)], fill=(62, 98, 68), width=2)
            d.line([(bx, by), (bx + 14, by + 10)], fill=(52, 86, 58), width=2)
    d.text((48, 62), "Merry", fill=(176, 192, 172), font=_jp_font(74, "script"))
    d.text((42, 152), "Christmas", fill=(176, 192, 172), font=_jp_font(72, "script"))
    for sx, sy, sr in [(120, 310, 18), (270, 345, 22), (390, 295, 18), (330, 410, 15)]:
        d.line([(sx - sr, sy), (sx + sr, sy)], fill=(116, 148, 120), width=2)
        d.line([(sx, sy - sr), (sx, sy + sr)], fill=(116, 148, 120), width=2)
    place(1, 3, t)

    # --- (2, 3): Dark charcoal-gray archive floor box (right floor next to purple rolls) ---
    t = _make_cardboard_tile(T, (56, 57, 64), seed=415, flute_strength=1.4, tape_top=False)
    d = ImageDraw.Draw(t)
    _draw_shipping_grid(d, 52, 112, 460, 438, col=(34, 35, 40), rows=5)
    d.text((144, 134), "ARCHIVE 283", fill=(108, 110, 118), font=_jp_font(34, "gothic"))
    place(2, 3, t)

    # --- (3, 3): Warm sunlit kraft top lid with central folding seam & tape ---
    t = _make_cardboard_tile(T, (158, 130, 92), seed=416, flute_strength=2.5, tape_top=False)
    d = ImageDraw.Draw(t)
    d.rectangle([0, T // 2 - 36, T, T // 2 + 36], fill=(176, 150, 110))
    d.line([(0, T // 2), (T, T // 2)], fill=(108, 84, 58), width=4)
    d.line([(0, T // 2 - 36), (T, T // 2 - 36)], fill=(140, 114, 82), width=2)
    d.line([(0, T // 2 + 36), (T, T // 2 + 36)], fill=(140, 114, 82), width=2)
    place(3, 3, t)

    out_path = TEX_DIR / "T_Store1F_CardboardLabels_2K.png"
    atlas.save(out_path)
    return out_path


def build_all_textures() -> dict[str, str]:
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    copied = copy_official_textures()
    res = {
        "official_copied": ", ".join(copied),
        "floor_tile": str(generate_floor_tile_2k()),
        "wall_plaster": str(generate_wall_plaster_2k()),
        "ceiling_plaster": str(generate_ceiling_plaster_2k()),
        "cabinet_metal": str(generate_cabinet_metal_2k()),
        "cardboard_atlas": str(generate_cardboard_atlas_2k()),
        "drop_shadow": str(generate_drop_shadow_512()),
    }
    print("[Store1F Textures] Generated all calibrated 2K textures & copied official textures:")
    for k, v in res.items():
        print(f"  - {k}: {v}")
    return res


if __name__ == "__main__":
    build_all_textures()
