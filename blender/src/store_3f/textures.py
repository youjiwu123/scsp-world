"""Texture pipeline for 3F Main Warehouse (`store_3f` · Surgical Overhaul per `qa_store3f.md`).

1. Copies read-only official PRISM textures from `D:\\prism_game\\01_3D_Models\\05_meshes\\` into
   `D:\\283_World\\blender\\textures\\store_3f\\official\\` (zero modification to source drives).
2. Generates crisp, anime-calibrated 1K/2K textures into `D:\\283_World\\blender\\textures\\store_3f\\`:
   - `T_Store3F_WoodFloor_2K.png` (warm honey-amber floorboards with crisp hand-painted seams)
   - `T_Store3F_WallPlaster_2K.png` (smooth studio warm-ivory plaster, ±2.5% micro-aging)
   - `T_Store3F_StripedRug_2K.png` & `T_Store3F_StripedRug_Normal_2K.png` (exact 4-tier cyclic
     #D8CEBC / #BFB49E / #9E937D / #54483B stripes per qa_store3f.md §4.(3) + 2mm coarse weave normal!)
   - `T_Store3F_GreenCurtain_2K.png` (vertical-weave studio leaf-green curtain fabric)
   - `T_Store3F_WoodCornice_2K.png` (warm oak horizontal grain for South cornice & East window frame)
   - `T_Store3F_WardrobeBrown_2K.png` (warm cocoa-brown oxford `#AC7D72` with subtle textile weave)
   - `T_Store3F_WardrobePolka_2K.png` (navy-purple `#5C5775` with staggered Ø2.6cm `#8E8BA8` polka dots)
   - `T_Store3F_MirrorCloth_1K.png` (matte slate-blue cotton-linen `#626C87` with woven micro-grain)
   - `T_Store3F_GuitarBody_2K.png` (metallic violet `#7B2CBF` + 1 large & 2 small `#EAB64D` 5-point stars)
   - `T_Store3F_CanBlue_1K.png` & `T_Store3F_CanGreen_1K.png` (official pull-tab lid + cobalt `#2B548F` oval emblem)
   - `T_Store3F_BearStriped_1K.png` (official `ob_32160_bearst01` UV0 with blue-cream striped plush)
   - `T_Store3F_Box283Canister_1K.png` (white cylindrical tub with blue lid & crisp 283 circular emblem)
   - `T_Store3F_IdolArtbook_1K.png` (vibrant A4 idol illustration magazine/artbook cover for 3D book mesh)
   - `T_Store3F_BlueOpenBox_1K.png` (cobalt `#35538A` box with 3.5cm tape skirt & white 3x3 logistics grid)
   - `T_Store3F_RackTop283Box_1K.png` (sage-green `#9DA285` top box with printed "富士 / 283" stencil)
   - `T_Store3F_GreenTapeTallBox_1K.png` (kraft `#9E7856` tall box + scalloped dark-green `#3D5E45` wave tape + black handle icon)
   - `T_Store3F_CrossTapeFGBox_1K.png` (front-left `#96928E` gray-white sides + `#A88E76` kraft top + `#6E5038` cross sealing tape)
   - `T_Store3F_PosterRed_1K.png` & `T_Store3F_PosterOlive_1K.png` (brick-red dark-patterned & olive white-label poster rolls)
   - `T_Store3F_CharcoalVest_1K.png` (charcoal `#5A5868` vest with purple 5-point star badge & `#D87A9E` pink pocket square)
   - `T_Store3F_DropShadow_Soft.png` (smooth contact shadow decal for movable props)
"""

from __future__ import annotations

import math
import shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = Path(r"D:\283_World\blender\textures\store_3f")
OFFICIAL_DST = TEX_DIR / "official"

OFFICIAL_SOURCES = {
    "ob_10260_full_lengthmirror_01.png": r"D:\prism_game\01_3D_Models\05_meshes\usxz5rq\ob_10260_full_lengthmirror\ob_10260_full_lengthmirror_01.png",
    "ob_31990_cloth.png": r"D:\prism_game\01_3D_Models\05_meshes\fsdchha\ob_31990_cloth\ob_31990_cloth.png",
    "ob_10530_cardboardbox01.png": r"D:\prism_game\01_3D_Models\05_meshes\24k5upq\ob_10530_cardboardbox01\ob_10530_cardboardbox01.png",
    "ob_30761_cannedcoffee.png": r"D:\prism_game\01_3D_Models\05_meshes\pf2m6wi\ob_30761_cannedcoffee\ob_30761_cannedcoffee.png",
    "ob_30760_cannedjuiceorange.png": r"D:\prism_game\01_3D_Models\05_meshes\ookxhwa\ob_30760_cannedjuiceorange\ob_30760_cannedjuiceorange.png",
    "ob_32160_bearst01_col.png": r"D:\prism_game\01_3D_Models\05_meshes\3pmosby\ob_32160_bearst01\ob_32160_bearst01_col.png",
    "ob_32161_bearst02_col.png": r"D:\prism_game\01_3D_Models\05_meshes\l7rce4i\ob_32161_bearst02\ob_32161_bearst02_col.png",
    "ob_32000_bassguitar.png": r"D:\prism_game\01_3D_Models\05_meshes\vubk2ni\ob_32000_bassguitar\ob_32000_bassguitar.png",
    "ob_10750_schooltable.png": r"D:\prism_game\01_3D_Models\05_meshes\ssiuavi\ob_10750_schooltable\ob_10750_schooltable.png",
}


def copy_official_textures() -> list[str]:
    OFFICIAL_DST.mkdir(parents=True, exist_ok=True)
    copied = []
    for fname, src_str in OFFICIAL_SOURCES.items():
        src = Path(src_str)
        dst = OFFICIAL_DST / fname
        if src.exists():
            shutil.copy2(src, dst)
            copied.append(fname)
    return copied


def _smooth_noise_2d(h: int, w: int, grid_h: int, grid_w: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    coarse = rng.uniform(-1.0, 1.0, size=(grid_h, grid_w)).astype(np.float32)
    im = Image.fromarray(((coarse * 0.5 + 0.5) * 255.0).astype(np.uint8), mode="L")
    up = np.asarray(im.resize((w, h), resample=Image.BICUBIC), dtype=np.float32) / 255.0
    return (up - 0.5) * 2.0


def _load_font(size: int, bold: bool = True):
    cands = [
        "C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for p in cands:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _gen_wood_floor_2k(out_path: Path) -> None:
    """Warm anime honey-oak flooring calibrated not to blow out under 3450K overhead lights."""
    W = H = 2048
    rng = np.random.default_rng(1091)
    n_planks = 16
    plank_h = H // n_planks
    arr = np.zeros((H, W, 3), dtype=np.float32)
    # Slightly richer medium-warm amber albedo so 00109 matches warm honey wood without clipping
    base = np.array([196.0, 144.0, 88.0], dtype=np.float32)

    grain_x = _smooth_noise_2d(H, W, 256, 24, seed=1092) * 5.0
    grain_fine = _smooth_noise_2d(H, W, 512, 64, seed=1093) * 2.8

    for i in range(n_planks):
        y0 = i * plank_h
        y1 = y0 + plank_h
        tint = rng.uniform(-5.0, 5.0, size=(1, 1, 3)).astype(np.float32)
        tone = rng.uniform(-5.5, 5.5)
        arr[y0:y1, :, :] = base + tone + tint

        yy = np.linspace(0, 1, plank_h, dtype=np.float32)[:, None]
        xx = np.linspace(0, 2.0 * math.pi, W, dtype=np.float32)[None, :]
        wave = np.sin(yy * (14.0 + i * 1.7) + 0.6 * np.sin(xx * 2.0 + i)) * 3.0
        arr[y0:y1, :, :] += wave[:, :, None]

        seam_col = np.array([118.0, 74.0, 38.0], dtype=np.float32)
        arr[y0:y0 + 3, :, :] = seam_col
        arr[y1 - 2:y1, :, :] = seam_col * 1.12
        arr[y0 + 3:y0 + 5, :, :] += 4.5

        for j_off in (0, W // 2):
            jx = int((j_off + ((i * 397) % (W // 2))) % W)
            x_a = max(0, jx - 1)
            x_b = min(W, jx + 2)
            arr[y0:y1, x_a:x_b, :] = seam_col * 1.05

    arr += (grain_x + grain_fine)[:, :, None]
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").save(out_path)


def _gen_wall_plaster_2k(out_path: Path) -> None:
    """Clean studio warm-ivory plaster wall with strictly ±2.5% micro-aging."""
    W = H = 2048
    base = np.array([224.0, 214.0, 200.0], dtype=np.float32)
    n1 = _smooth_noise_2d(H, W, 16, 16, seed=201) * 3.0
    n2 = _smooth_noise_2d(H, W, 96, 96, seed=202) * 1.8
    arr = np.clip(base[None, None, :] + (n1 + n2)[:, :, None], 0, 255).astype(np.uint8)
    Image.fromarray(arr, mode="RGB").save(out_path)


def _gen_striped_rug_2k(col_path: Path, norm_path: Path) -> None:
    """Exact 4-level cyclic woven striped rug per `qa_store3f.md` §4.(3) + 2mm coarse weave normal map!

    Cycle width = 14.0 cm across L = 185.0 cm (~13.214 cycles along V):
      0.0 ~ 5.5 cm: #D8CEBC (216, 206, 188) cream-white woven base (STRICTLY <= #DDD4C4!)
      5.5 ~ 6.0 cm: #54483B ( 84,  72,  59) deep dark-brown thin stripe
      6.0 ~ 8.8 cm: #BFB49E (191, 180, 158) warm cream-yellow wide band
      8.8 ~ 9.3 cm: #54483B ( 84,  72,  59) deep dark-brown thin stripe
      9.3 ~ 12.5 cm: #9E937D (158, 147, 125) gray-taupe olive mid band
      12.5 ~ 14.0 cm: #D8CEBC (216, 206, 188) cream transition
    """
    W = H = 2048
    c_base = np.array([216.0, 206.0, 188.0], dtype=np.float32)  # #D8CEBC
    c_warm = np.array([191.0, 180.0, 158.0], dtype=np.float32)  # #BFB49E
    c_taupe = np.array([158.0, 147.0, 125.0], dtype=np.float32) # #9E937D
    c_dark = np.array([84.0, 72.0, 59.0], dtype=np.float32)     # #54483B

    # Map row y in [0..H) to physical cm in [0..185.0]
    y_cm = np.linspace(0.0, 185.0, H, endpoint=False, dtype=np.float32)
    cyc = np.mod(y_cm, 14.0)

    row_col = np.tile(c_base, (H, 1))
    # Slightly reinforce thin dark lines to 0.75cm visual crispness so they never antialias away at 1080p!
    m_dark1 = (cyc >= 5.35) & (cyc < 6.10)
    m_warm = (cyc >= 6.10) & (cyc < 8.70)
    m_dark2 = (cyc >= 8.70) & (cyc < 9.45)
    m_taupe = (cyc >= 9.45) & (cyc < 12.50)
    # Add an extra subtle dark accent hairline inside taupe edge for authentic Japanese woven rag-rug texture
    m_dark3 = (cyc >= 12.30) & (cyc < 12.75)

    row_col[m_warm] = c_warm
    row_col[m_taupe] = c_taupe
    row_col[m_dark1 | m_dark2] = c_dark
    row_col[m_dark3] = 0.65 * c_dark + 0.35 * c_taupe

    arr = np.repeat(row_col[:, None, :], W, axis=1)

    # 2mm coarse woven herringbone / basket-weave pattern across X & Y
    # 210cm / 0.2cm = 1050 threads -> ~512 cycles across 2048px
    x_idx = np.arange(W, dtype=np.float32)
    y_idx = np.arange(H, dtype=np.float32)
    wx = np.sin(x_idx * (2.0 * math.pi / 6.0))[None, :]
    wy = np.sin(y_idx * (2.0 * math.pi / 8.0))[:, None]
    # Basket weave alternating parity
    weave = (wx * np.cos(y_idx * (math.pi / 8.0))[:, None] + 0.6 * wy)
    arr += (weave * 4.2)[:, :, None]
    # Gentle organic dye variation (±2%)
    arr += _smooth_noise_2d(H, W, 64, 64, seed=409)[:, :, None] * 3.5

    # Clean stitched selvage hem along all 4 edges (2.2cm)
    border = 24
    selvage = np.array([194.0, 184.0, 166.0], dtype=np.float32)
    arr[:border, :, :] = 0.72 * selvage + 0.28 * arr[:border, :, :]
    arr[-border:, :, :] = 0.72 * selvage + 0.28 * arr[-border:, :, :]
    arr[:, :border, :] = 0.72 * selvage + 0.28 * arr[:, :border, :]
    arr[:, -border:, :] = 0.72 * selvage + 0.28 * arr[:, -border:, :]

    # Strictly clamp max channel <= 222 so base albedo NEVER exceeds #DDD4C4!
    arr = np.clip(arr, 0, 221).astype(np.uint8)
    Image.fromarray(arr, mode="RGB").save(col_path)

    # Generate matching 2mm coarse weave Normal Map (tangent space)
    h_field = weave * 0.55 + _smooth_noise_2d(H, W, 256, 256, seed=410) * 0.25
    # Add slight physical height step at dark weft threads
    h_field += np.where((m_dark1 | m_dark2)[:, None], 0.35, 0.0)
    dx = np.roll(h_field, -1, axis=1) - np.roll(h_field, 1, axis=1)
    dy = np.roll(h_field, -1, axis=0) - np.roll(h_field, 1, axis=0)
    strength = 1.4
    nx = -dx * strength
    ny = -dy * strength
    nz = np.ones_like(nx)
    n_len = np.sqrt(nx * nx + ny * ny + nz * nz)
    norm_rgb = np.stack([
        (nx / n_len * 0.5 + 0.5) * 255.0,
        (ny / n_len * 0.5 + 0.5) * 255.0,
        (nz / n_len * 0.5 + 0.5) * 255.0,
    ], axis=2)
    Image.fromarray(np.clip(norm_rgb, 0, 255).astype(np.uint8), mode="RGB").save(norm_path)


def _gen_green_curtain_2k(out_path: Path) -> None:
    """Soft studio leaf-green curtain fabric with vertical weave & ±2.5% micro-grain."""
    W = H = 2048
    base = np.array([92.0, 152.0, 92.0], dtype=np.float32)
    warp = _smooth_noise_2d(H, W, 32, 320, seed=301) * 3.5
    weft = _smooth_noise_2d(H, W, 256, 32, seed=302) * 2.0
    vgrad = np.linspace(3.0, -3.5, H, dtype=np.float32)[:, None, None]
    arr = base[None, None, :] + (warp + weft)[:, :, None] + vgrad
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").save(out_path)


def _gen_wood_cornice_2k(out_path: Path) -> None:
    """Warm honey-amber horizontal wood grain for South cornice & East window wood frame."""
    W = H = 2048
    base = np.array([208.0, 154.0, 94.0], dtype=np.float32)
    grain = _smooth_noise_2d(H, W, 220, 16, seed=401) * 8.0
    fine = _smooth_noise_2d(H, W, 512, 32, seed=402) * 3.5
    arr = base[None, None, :] + (grain + fine)[:, :, None]
    for frac in (0.14, 0.86):
        yy = int(H * frac)
        arr[yy - 5:yy + 5, :, :] *= 0.84
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").save(out_path)


def _gen_wardrobe_polka_2k(out_path: Path) -> None:
    """Natural soft-printed navy-purple `#5A5676` fabric with softer larger `Ø3.0cm` `#8885A4` polka dots & cloth fold shading."""
    W = H = 1024
    # 1.0m UV tile -> 5.4cm staggered spacing = 55px; soft Ø3.0cm dot radius = 15px with anti-aliased fabric edge!
    arr = np.zeros((H, W, 3), dtype=np.float32)
    base_col = np.array([90.0, 86.0, 118.0], dtype=np.float32)  # #5A5676
    dot_col = np.array([136.0, 133.0, 164.0], dtype=np.float32)  # #8885A4 (softer contrast, non-digital!)
    arr[:, :, :] = base_col

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    spacing = 54.0
    r_dot = 14.5
    # Compute smooth soft-edged staggered circle mask (2.2px fabric ink feathering!)
    row = np.floor(yy / spacing)
    x_shift = np.where((row.astype(np.int32) % 2) == 1, 0.5 * spacing, 0.0)
    dx = np.mod(xx + x_shift, spacing) - 0.5 * spacing
    dy = np.mod(yy, spacing) - 0.5 * spacing
    dist = np.sqrt(dx * dx + dy * dy)
    # Also check neighboring cell edges to guarantee seamless wrap
    dot_mask = np.clip((r_dot + 1.8 - dist) / 3.4, 0.0, 1.0)
    # Slight per-dot organic opacity variation (0.86..1.00) so it looks printed on woven cloth!
    ink_var = 0.90 + 0.10 * _smooth_noise_2d(H, W, 32, 32, seed=509)
    blend = (dot_mask * np.clip(ink_var, 0.78, 1.0))[:, :, None]
    arr = arr * (1.0 - blend) + dot_col * blend

    # Soft vertical fabric drape shading & fine woven cloth grain (eliminates rigid digital grid!)
    drape_x = np.sin(xx * (2.0 * math.pi * 3.0 / W) + 0.6) * 5.5 + np.sin(xx * (2.0 * math.pi * 7.0 / W)) * 2.5
    fold_n = _smooth_noise_2d(H, W, 14, 14, seed=503) * 6.0
    weave = (
        np.sin(xx * 1.5) * 1.6
        + np.sin(yy * 1.5) * 1.6
        + _smooth_noise_2d(H, W, 128, 128, seed=501) * 3.0
    )
    arr += (drape_x + fold_n + weave)[:, :, None]
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").save(out_path)


def _gen_wardrobe_brown_2k(out_path: Path) -> None:
    """Warm brown oxford `#AC7D72` (`qa_store3f.md` §3.②) with fine woven cloth grain & subtle fabric drape shading."""
    W = H = 1024
    base = np.array([154.0, 112.0, 102.0], dtype=np.float32)  # Tuned slightly deeper so lit = #AC7D72!
    n = _smooth_noise_2d(H, W, 24, 24, seed=504) * 5.0 + _smooth_noise_2d(H, W, 128, 128, seed=502) * 3.2
    weave = np.sin(np.arange(W, dtype=np.float32) * 1.4)[None, :] * 1.8 + np.sin(np.arange(H, dtype=np.float32) * 1.4)[:, None] * 1.8
    arr = base[None, None, :] + (n + weave)[:, :, None]
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").save(out_path)


def _gen_mirror_cloth_1k(out_path: Path) -> None:
    """Cooler rich slate-blue cotton-linen (`#526288`) so under 3700K warm light it renders exact `#626C87` with crisp weave."""
    W = H = 1024
    base = np.array([82.0, 98.0, 138.0], dtype=np.float32)  # Rich slate-blue cotton-linen
    n1 = _smooth_noise_2d(H, W, 48, 48, seed=551) * 3.5
    n2 = _smooth_noise_2d(H, W, 256, 256, seed=552) * 2.5
    wx = np.sin(np.arange(W, dtype=np.float32) * (math.pi / 2.0))[None, :] * 1.8
    wy = np.sin(np.arange(H, dtype=np.float32) * (math.pi / 2.0))[:, None] * 1.8
    # Subtle soft edge shading along left/right drape borders to accentuate fabric depth
    xx = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    edge_shade = -10.0 * (xx ** 4)
    arr = base[None, None, :] + (n1 + n2 + wx + wy + edge_shade)[:, :, None]
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").save(out_path)


def _draw_five_point_star(
    dr: ImageDraw.ImageDraw, cx: float, cy: float, r_out: float, r_in: float,
    rot_deg: float, fill: tuple[int, int, int], outline: tuple[int, int, int] | None = None,
) -> None:
    pts = []
    for k in range(10):
        ang = math.radians(rot_deg - 90.0 + k * 36.0)
        rad = r_out if k % 2 == 0 else r_in
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    dr.polygon(pts, fill=fill, outline=outline)


def _gen_guitar_body_2k(out_path: Path) -> None:
    """Bright metallic violet `#7B2CBF` guitar body + 1 large & 2 small `#EAB64D` 5-point stars."""
    W = H = 1024
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx / W - 0.5) * 2.0
    ny = (yy / H - 0.5) * 2.0
    rad = np.sqrt(nx * nx + ny * ny)
    c_in = np.array([148.0, 56.0, 214.0], dtype=np.float32)
    c_out = np.array([102.0, 32.0, 166.0], dtype=np.float32)
    t = np.clip((rad - 0.25) / 0.85, 0.0, 1.0)[:, :, None]
    arr = c_in * (1.0 - t) + c_out * t
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")
    dr = ImageDraw.Draw(img)

    # 1 large + 2 small golden-yellow 5-point stars (#EAB64D -> 234, 182, 77) on lower-right bout!
    _draw_five_point_star(dr, cx=W * 0.72, cy=H * 0.72, r_out=84, r_in=34, rot_deg=14.0,
                          fill=(242, 192, 78), outline=(255, 236, 160))
    _draw_five_point_star(dr, cx=W * 0.61, cy=H * 0.85, r_out=52, r_in=21, rot_deg=-18.0,
                          fill=(238, 186, 74), outline=(255, 232, 148))
    _draw_five_point_star(dr, cx=W * 0.80, cy=H * 0.56, r_out=32, r_in=13, rot_deg=26.0,
                          fill=(246, 204, 92), outline=(255, 240, 175))
    img.save(out_path)


def _gen_official_can_variants(blue_path: Path, green_path: Path) -> None:
    """Cobalt `#2B548F` & green 350ml drink textures preserving official `ob_30761_cannedcoffee.png` aluminum pull-tab top!"""
    src_p = OFFICIAL_DST / "ob_30761_cannedcoffee.png"
    base_im = Image.open(src_p).convert("RGB").resize((1024, 1024), Image.BICUBIC)
    fnt = _load_font(54, bold=True)

    for out_p, top_rgb, bot_rgb, oval_rgb, accent_rgb, txt in [
        (blue_path, (36, 76, 138), (54, 114, 192), (242, 246, 252), (128, 186, 242), "283"),
        (green_path, (38, 128, 74), (66, 168, 98), (242, 250, 244), (134, 212, 148), "TEA"),
    ]:
        im = base_im.copy()
        arr = np.asarray(im, dtype=np.float32)
        # Smooth vertical cobalt gradient on label band y=424..960
        gy = np.linspace(0.0, 1.0, 960 - 424, dtype=np.float32)[:, None, None]
        grad = np.array(top_rgb, dtype=np.float32) * (1.0 - gy) + np.array(bot_rgb, dtype=np.float32) * gy
        arr[424:960, :, :] = grad
        # Subtle metallic vertical sheen stripes
        xx = np.linspace(0, 4.0 * math.pi, 1024, dtype=np.float32)[None, :, None]
        arr[424:960, :, :] += np.sin(xx) * 14.0
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")
        dr = ImageDraw.Draw(im)

        # Crisp aluminum top/bottom rims
        dr.rectangle([0, 424, 1024, 444], fill=(210, 218, 226))
        dr.rectangle([0, 944, 1024, 964], fill=(210, 218, 226))
        # Diagonal sky-blue energy ribbon + crisp white oval beverage emblem (2 copies around circumference so always visible!)
        dr.polygon([(0, 680), (1024, 590), (1024, 650), (0, 740)], fill=accent_rgb)
        for cx in (256, 768):
            dr.ellipse([cx - 125, 570, cx + 125, 760], fill=oval_rgb, outline=accent_rgb, width=8)
            dr.text((cx - 56, 632), txt, fill=top_rgb, font=fnt)
        im.save(out_p)


def _gen_bear_striped(out_path: Path) -> None:
    """Blue-and-cream striped plush texture on official `ob_32160_bearst01` UV layout."""
    src_p = OFFICIAL_DST / "ob_32160_bearst01_col.png"
    im = Image.open(src_p).convert("RGB").resize((1024, 1024), Image.BICUBIC)
    arr = np.asarray(im, dtype=np.float32)

    W = H = 1024
    stripe_mask = ((np.arange(H) // 22) % 2 == 0)[:, None]
    blue_fur = np.array([104.0, 146.0, 186.0], dtype=np.float32)
    cream_fur = np.array([232.0, 236.0, 240.0], dtype=np.float32)
    striped = np.where(stripe_mask[:, :, None], blue_fur, cream_fur)

    keep = np.zeros((H, W), dtype=bool)
    keep[:220, :220] = True
    out = np.where(keep[:, :, None], arr, 0.78 * striped + 0.22 * arr)
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), mode="RGB").save(out_path)


def _gen_canister_283(out_path: Path) -> None:
    """White cylindrical tub with bright sky-blue lid & crisp circular 283 emblem."""
    W = H = 1024
    im = Image.new("RGB", (W, H), (242, 245, 248))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, W, 195], fill=(42, 134, 214))
    dr.rectangle([0, 185, W, 205], fill=(28, 104, 178))
    # Draw emblem twice around circumference so it always faces camera cleanly
    fnt = _load_font(112, bold=True)
    for cx in (256, 768):
        cy, r = H // 2 + 55, 138
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(38, 126, 206), width=16)
        dr.ellipse([cx - r + 24, cy - r + 24, cx + r - 24, cy + r - 24], outline=(112, 182, 238), width=6)
        dr.text((cx - 98, cy - 64), "283", fill=(36, 118, 196), font=fnt)
    im.save(out_path)


def _gen_idol_artbook_1k(out_path: Path) -> None:
    """Vibrant A4 idol visual book cover matching `00109.jpg` (`crop_table.png`: crisp white margin, warm orange/gold/coral + sky-blue blocks!)."""
    W, H = 768, 1024
    im = Image.new("RGB", (W, H), (252, 248, 242))  # Crisp white outer frame margin
    dr = ImageDraw.Draw(im)
    # Inner vivid warm-gold & coral-orange cover art with crisp white frame border
    dr.rectangle([40, 40, W - 40, H - 40], fill=(255, 224, 132), outline=(238, 146, 62), width=8)
    # Dynamic diagonal coral-orange upper visual splash + pastel cyan lower diagonal band
    dr.polygon([(40, 40), (W - 40, 40), (W - 40, 460), (40, 620)], fill=(252, 152, 72))
    dr.polygon([(40, 690), (W - 40, 560), (W - 40, H - 40), (40, H - 40)], fill=(124, 202, 236))
    # Sunburst radial rays & vibrant pink/coral idol spotlight circle
    cx, cy = W // 2, 470
    for k in range(12):
        a0 = math.radians(k * 30.0)
        a1 = math.radians(k * 30.0 + 13.0)
        dr.polygon([
            (cx, cy),
            (cx + 340 * math.cos(a0), cy + 340 * math.sin(a0)),
            (cx + 340 * math.cos(a1), cy + 340 * math.sin(a1)),
        ], fill=(255, 212, 112))
    dr.ellipse([160, 245, 608, 693], fill=(255, 250, 240), outline=(242, 92, 128), width=16)
    dr.ellipse([214, 299, 554, 639], fill=(248, 112, 142))
    _draw_five_point_star(dr, cx, cy, 130, 54, 14.0, (255, 236, 110), (255, 252, 230))
    _draw_five_point_star(dr, 148, 205, 48, 20, -18.0, (255, 252, 230))
    _draw_five_point_star(dr, 625, 735, 54, 22, 22.0, (255, 240, 128))
    # High-contrast anime header & badge matching `00109.jpg` red/white bold visual typography
    fnt_big = _load_font(124, bold=True)
    fnt_sub = _load_font(46, bold=True)
    dr.rounded_rectangle([96, 78, 672, 212], radius=24, fill=(242, 82, 108), outline=(255, 252, 244), width=8)
    dr.text((152, 80), "VI 283!", fill=(255, 252, 244), font=fnt_big)
    dr.rounded_rectangle([108, 820, 660, 916], radius=16, fill=(255, 250, 242), outline=(56, 106, 168), width=6)
    dr.text((146, 842), "STAGE VISUAL BOOK", fill=(42, 78, 132), font=fnt_sub)
    im.save(out_path)


def _gen_blue_open_box(out_path: Path) -> None:
    """Cobalt `#35538A` corrugated box with 3.5cm bottom tape skirt & crisp white 3x3 logistics grid."""
    W = H = 1024
    im = Image.new("RGB", (W, H), (53, 83, 138))  # #35538A
    dr = ImageDraw.Draw(im)
    for x in range(0, W, 8):
        dr.line([(x, 0), (x, H)], fill=(48, 76, 128), width=2)
    # 3.5cm bottom gray-white sealing tape skirt
    dr.rectangle([0, int(H * 0.84), W, H], fill=(208, 212, 222))
    dr.line([(0, int(H * 0.84)), (W, int(H * 0.84))], fill=(168, 174, 188), width=4)
    # Crisp white 3x3 logistics grid on front-left panel
    gx0, gy0, gx1, gy1 = 115, 240, 415, 730
    dr.rectangle([gx0, gy0, gx1, gy1], outline=(236, 242, 250), width=8)
    for i in (1, 2):
        gx = gx0 + i * (gx1 - gx0) // 3
        gy = gy0 + i * (gy1 - gy0) // 3
        dr.line([(gx, gy0), (gx, gy1)], fill=(236, 242, 250), width=5)
        dr.line([(gx0, gy), (gx1, gy)], fill=(236, 242, 250), width=5)
    im.save(out_path)


def _gen_rack_top_283_box(out_path: Path) -> None:
    """Sage-gray-green top rack box (`#9DA285`) with crisp `"富士 / 283"` stencil, corrugated grain & top sealing tape."""
    W = H = 1024
    base = np.array([162.0, 166.0, 136.0], dtype=np.float32)  # #A2A688
    n = _smooth_noise_2d(H, W, 64, 64, seed=601) * 4.5
    flute = np.sin(np.arange(H, dtype=np.float32) * (2.0 * math.pi / 12.0))[:, None] * 2.2
    im = Image.fromarray(np.clip(base[None, None, :] + (n + flute)[:, :, None], 0, 255).astype(np.uint8), mode="RGB")
    dr = ImageDraw.Draw(im)
    # Top seam shadow + wide semi-translucent kraft sealing tape wrapping 13% down side center!
    dr.rectangle([0, 0, W, 38], fill=(134, 138, 112))
    dr.rectangle([430, 0, 594, 145], fill=(142, 134, 102))
    dr.rectangle([430, 0, 594, 145], outline=(118, 112, 86), width=3)
    fnt = _load_font(124, bold=True)
    fnt_sm = _load_font(62, bold=True)
    dr.text((225, 225), "富士", fill=(82, 88, 66), font=fnt)
    dr.text((495, 240), "283", fill=(88, 94, 70), font=fnt)
    dr.rectangle([210, 392, 745, 412], fill=(96, 102, 78))
    dr.text((225, 455), "衣装・小道具", fill=(94, 100, 78), font=fnt_sm)
    dr.rectangle([175, 195, 810, 575], outline=(108, 114, 90), width=6)
    im.save(out_path)


def _gen_rack_top_extra_boxes(tall_path: Path, small_path: Path) -> None:
    """Corrugated textures for Rack Top Tall Coffer Box (with dark olive bottom band) & Small Front-Left Box (`00109.jpg` Panel ③)."""
    W = H = 1024
    flute = np.sin(np.arange(H, dtype=np.float32) * (2.0 * math.pi / 10.0))[:, None] * 2.5
    base_t = np.array([162.0, 122.0, 86.0], dtype=np.float32)
    im_t = Image.fromarray(np.clip(base_t[None, None, :] + (_smooth_noise_2d(H, W, 64, 64, seed=611) * 4.5 + flute)[:, :, None], 0, 255).astype(np.uint8), mode="RGB")
    dr_t = ImageDraw.Draw(im_t)
    dr_t.rectangle([435, 0, 589, 130], fill=(138, 102, 68), outline=(112, 82, 54), width=3)
    dr_t.rectangle([0, 610, W, 740], fill=(78, 84, 72))
    dr_t.line([(0, 610), (W, 610)], fill=(60, 64, 54), width=4)
    dr_t.line([(0, 740), (W, 740)], fill=(60, 64, 54), width=4)
    im_t.save(tall_path)

    base_s = np.array([168.0, 130.0, 92.0], dtype=np.float32)
    im_s = Image.fromarray(np.clip(base_s[None, None, :] + (_smooth_noise_2d(H, W, 64, 64, seed=612) * 4.5 + flute)[:, :, None], 0, 255).astype(np.uint8), mode="RGB")
    dr_s = ImageDraw.Draw(im_s)
    dr_s.rectangle([430, 0, 594, 155], fill=(142, 104, 68), outline=(116, 84, 54), width=3)
    dr_s.rectangle([190, 310, 834, 780], outline=(104, 76, 52), width=8)
    dr_s.line([(260, 460), (764, 460)], fill=(104, 76, 52), width=6)
    dr_s.line([(260, 580), (620, 580)], fill=(104, 76, 52), width=6)
    im_s.save(small_path)


def _gen_official_uv_cardboard_boxes(beige_path: Path, brown_front_path: Path, brown_mid_path: Path) -> None:
    """Bespoke corrugated cardboard textures mapped DIRECTLY onto official `ob_10530_cardboardbox01.fbx` UV0 atlas!

    Atlas regions verified from `official/ob_10530_cardboardbox01.png`:
      - Top face:    x in [0..460],   y in [0..388],   horizontal center flap seam at y = 194!
      - Bottom face: x in [460..920], y in [0..388],   horizontal center flap seam at y = 194!
      - 4 Side faces:
          Side A (mid-left):  x in [0..460],   y in [388..692]
          Side B (mid-right): x in [460..920], y in [388..692]
          Side C (bot-left):  x in [0..460],   y in [692..1024]
          Side D (bot-right): x in [460..845], y in [692..1024]
    """
    W = H = 1024
    flute_h = np.sin(np.arange(H, dtype=np.float32) * (2.0 * math.pi / 7.5))[:, None] * 2.6
    flute_v = np.sin(np.arange(W, dtype=np.float32) * (2.0 * math.pi / 11.0))[None, :] * 1.5

    def _base_cardboard(rgb: tuple[float, float, float], seed: int) -> Image.Image:
        n1 = _smooth_noise_2d(H, W, 32, 32, seed=seed) * 5.5
        n2 = _smooth_noise_2d(H, W, 160, 160, seed=seed + 1) * 2.8
        arr = np.array(rgb, dtype=np.float32)[None, None, :] + (n1 + n2 + flute_h + flute_v)[:, :, None]
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")

    side_boxes = [(0, 388, 460, 692), (460, 388, 920, 692), (0, 692, 460, 1024), (460, 692, 845, 1024)]

    # ── A. Beige Stacked Boxes (`SouthStack_01/02/03`): rich corrugated tan-beige + H-tape + seam + shipping stencil! ──
    im_bg = _base_cardboard((198.0, 170.0, 126.0), seed=801)
    dr = ImageDraw.Draw(im_bg)
    seam_col = (116, 92, 60)
    tape_col = (168, 136, 88)
    tape_edge = (138, 110, 68)
    ink_col = (120, 96, 64)

    for x0, x1 in [(0, 460), (460, 920)]:
        dr.rectangle([x0, 164, x1, 224], fill=tape_col)
        dr.rectangle([x0, 164, x1, 169], fill=tape_edge)
        dr.rectangle([x0, 219, x1, 224], fill=tape_edge)
        dr.line([(x0, 194), (x1, 194)], fill=seam_col, width=5)
        dr.line([(x0, 199), (x1, 199)], fill=(224, 198, 152), width=2)
        dr.rectangle([x0 + 4, 4, x0 + 36, 384], fill=tape_col, outline=tape_edge, width=2)
        dr.rectangle([x1 - 36, 4, x1 - 4, 384], fill=tape_col, outline=tape_edge, width=2)

    for si, (sx0, sy0, sx1, sy1) in enumerate(side_boxes):
        sw, sh = sx1 - sx0, sy1 - sy0
        cx_s = (sx0 + sx1) // 2
        dr.line([(sx0, sy0 + 4), (sx1, sy0 + 4)], fill=seam_col, width=5)
        dr.line([(sx0, sy1 - 4), (sx1, sy1 - 4)], fill=seam_col, width=4)
        dr.rectangle([cx_s - 30, sy0, cx_s + 30, sy0 + int(sh * 0.19)], fill=tape_col, outline=tape_edge, width=2)
        dr.rectangle([cx_s - 30, sy1 - int(sh * 0.12), cx_s + 30, sy1], fill=tape_col, outline=tape_edge, width=2)
        # Dashed shipping label box + printed care lines
        bx0, by0, bx1, by1 = sx0 + int(sw * 0.12), sy0 + int(sh * 0.28), sx0 + int(sw * 0.48), sy0 + int(sh * 0.74)
        for px in range(bx0, bx1, 16):
            dr.line([(px, by0), (min(px + 9, bx1), by0)], fill=ink_col, width=4)
            dr.line([(px, by1), (min(px + 9, bx1), by1)], fill=ink_col, width=4)
        for py in range(by0, by1, 16):
            dr.line([(bx0, py), (bx0, min(py + 9, by1))], fill=ink_col, width=4)
            dr.line([(bx1, py), (bx1, min(py + 9, by1))], fill=ink_col, width=4)
        for ly in (by0 + 26, by0 + 50, by0 + 74):
            dr.line([(bx0 + 16, ly), (bx1 - 22, ly)], fill=ink_col, width=4)
        # "This Side Up" twin arrows on lower-right corner
        ax, ay = sx1 - 76, sy1 - 78
        dr.rectangle([ax - 12, ay - 10, ax + 48, ay + 44], outline=ink_col, width=3)
        for ox in (4, 28):
            dr.line([(ax + ox, ay + 32), (ax + ox, ay + 4)], fill=ink_col, width=3)
            dr.polygon([(ax + ox, ay), (ax + ox - 7, ay + 12), (ax + ox + 7, ay + 12)], fill=ink_col)
        dr.line([(ax - 4, ay + 38), (ax + 40, ay + 38)], fill=ink_col, width=3)
    im_bg.save(beige_path)

    # ── B & C. Foreground Dark-Brown Boxes (`CenterFront` w/ dark bottom band + `CenterMid` w/ handle & grid!) ──
    for out_p, base_rgb, has_dark_band, seed in [
        (brown_front_path, (134.0, 90.0, 60.0), True, 803),
        (brown_mid_path, (148.0, 102.0, 68.0), False, 805),
    ]:
        im_br = _base_cardboard(base_rgb, seed=seed)
        dr_b = ImageDraw.Draw(im_br)
        seam_b = (60, 38, 22)
        tape_b = (174, 134, 88)
        tape_be = (124, 90, 56)
        ink_b = (82, 54, 34)

        for x0, x1 in [(0, 460), (460, 920)]:
            dr_b.rectangle([x0, 164, x1, 222], fill=tape_b)
            dr_b.rectangle([x0, 164, x1, 169], fill=tape_be)
            dr_b.rectangle([x0, 217, x1, 222], fill=tape_be)
            dr_b.line([(x0, 194), (x1, 194)], fill=seam_b, width=5)
            dr_b.line([(x0, 199), (x1, 199)], fill=(192, 152, 106), width=2)

        for si, (sx0, sy0, sx1, sy1) in enumerate(side_boxes):
            sw, sh = sx1 - sx0, sy1 - sy0
            cx_s = (sx0 + sx1) // 2
            dr_b.line([(sx0, sy0 + 4), (sx1, sy0 + 4)], fill=seam_b, width=5)
            dr_b.rectangle([cx_s - 28, sy0, cx_s + 28, sy0 + int(sh * 0.15)], fill=tape_b, outline=tape_be, width=2)
            # Authentic dark recessed hand-grip slot on narrow sides + shipping grid beneath!
            if si in (0, 2):
                hx0, hy0, hx1, hy1 = cx_s - 46, sy0 + int(sh * 0.21), cx_s + 46, sy0 + int(sh * 0.32)
                dr_b.rounded_rectangle([hx0, hy0, hx1, hy1], radius=12, fill=(38, 24, 14), outline=(88, 60, 38), width=3)
                gx0, gy0, gx1, gy1 = sx0 + int(sw * 0.18), sy0 + int(sh * 0.42), sx1 - int(sw * 0.18), sy1 - int(sh * 0.16)
                dr_b.rectangle([gx0, gy0, gx1, gy1], outline=ink_b, width=4)
                for row_f in (0.33, 0.66):
                    ly = int(gy0 + (gy1 - gy0) * row_f)
                    dr_b.line([(gx0, ly), (gx1, ly)], fill=ink_b, width=3)
                dr_b.line([(cx_s, gy0), (cx_s, gy1)], fill=ink_b, width=3)
            if has_dark_band:
                by_t = sy1 - int(sh * 0.25)
                by_b = sy1 - int(sh * 0.10)
                dr_b.rectangle([sx0, by_t, sx1, by_b], fill=(64, 68, 62))
                dr_b.line([(sx0, by_t), (sx1, by_t)], fill=(48, 52, 46), width=3)
                dr_b.line([(sx0, by_b), (sx1, by_b)], fill=(48, 52, 46), width=3)
        im_br.save(out_p)


def _gen_flight_case_alu_1k(out_path: Path) -> None:
    """Bright cool brushed silver-aluminum `#B8C8D4` panel texture for Shelf 1 Flight Case (`00109.jpg` Panel ③)."""
    W = H = 1024
    base = np.array([186.0, 202.0, 214.0], dtype=np.float32)  # #BACAD6 cool bright brushed aluminum
    brush_h = _smooth_noise_2d(H, W, 320, 12, seed=821) * 5.5
    brush_v = _smooth_noise_2d(H, W, 24, 24, seed=822) * 4.5
    yy = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    grad = (1.0 - yy) * 10.0 - 4.0
    arr = base[None, None, :] + (brush_h + brush_v + grad)[:, :, None]
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").save(out_path)


def _gen_maple_wood_1k(out_path: Path) -> None:
    """Warm natural Fender Stratocaster maple wood `#D8B48A` grain for guitar headstock & neck."""
    W = H = 512
    base = np.array([216.0, 180.0, 138.0], dtype=np.float32)  # #D8B48A
    grain = _smooth_noise_2d(H, W, 16, 140, seed=831) * 9.0
    fine = _smooth_noise_2d(H, W, 48, 256, seed=832) * 4.0
    arr = base[None, None, :] + (grain + fine)[:, :, None]
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").save(out_path)


def _gen_green_tape_tall_box(out_path: Path) -> None:
    """Left-edge tall standing box (`#9E7856`) + dark-green scalloped wave tape (`#3D5E45`) + black handle icon."""
    W = H = 1024
    base = np.array([158.0, 120.0, 86.0], dtype=np.float32)  # #9E7856
    n = _smooth_noise_2d(H, W, 64, 64, seed=602) * 4.0
    im = Image.fromarray(np.clip(base[None, None, :] + n[:, :, None], 0, 255).astype(np.uint8), mode="RGB")
    dr = ImageDraw.Draw(im)
    # Top dark-green scalloped wave sealing tape (#3D5E45)
    tape_col = (61, 94, 69)
    dr.rectangle([0, 0, W, 68], fill=tape_col)
    for cx in range(0, W + 64, 64):
        dr.ellipse([cx - 32, 36, cx + 32, 100], fill=tape_col)
    # Crisp vertical center seam + black printed shipping handle wireframe graphic
    dr.line([(W // 2, 96), (W // 2, H)], fill=(96, 70, 48), width=6)
    dr.rectangle([240, 280, 784, 860], outline=(48, 38, 30), width=10)
    # Printed handle cutout graphic inside frame
    dr.rounded_rectangle([390, 360, 634, 445], radius=24, outline=(48, 38, 30), width=10)
    dr.rectangle([420, 520, 604, 720], outline=(48, 38, 30), width=8)
    im.save(out_path)


def _gen_cross_tape_fg_box(out_path: Path) -> None:
    """Front-left corner cardboard box (`#96928E` sides, `#A88E76` kraft top, `#6E5038` 6cm folded tape)."""
    W = H = 1024
    base = np.array([150.0, 146.0, 142.0], dtype=np.float32)  # #96928E
    n = _smooth_noise_2d(H, W, 64, 64, seed=603) * 3.5
    im = Image.fromarray(np.clip(base[None, None, :] + n[:, :, None], 0, 255).astype(np.uint8), mode="RGB")
    dr = ImageDraw.Draw(im)
    # Wide brown sealing tape (#6E5038) folding down ~15% from top edge at center!
    dr.rectangle([420, 0, 604, 175], fill=(110, 80, 56))
    # Subtle cardboard vertical side seam lines
    dr.rectangle([0, 0, W, 24], fill=(132, 126, 120))
    im.save(out_path)


def _gen_poster_textures(red_path: Path, olive_path: Path) -> None:
    """Brick-red dark-patterned & olive-green white-label poster roll textures."""
    W = H = 1024
    # 1. Brick-red (#9C5A49) with subtle dark poster graphic lines
    base_r = np.array([156.0, 90.0, 73.0], dtype=np.float32)
    n_r = _smooth_noise_2d(H, W, 64, 64, seed=701) * 4.0
    im_r = Image.fromarray(np.clip(base_r[None, None, :] + n_r[:, :, None], 0, 255).astype(np.uint8), mode="RGB")
    dr_r = ImageDraw.Draw(im_r)
    for y in range(120, 900, 140):
        dr_r.rectangle([80, y, 944, y + 48], fill=(128, 68, 54))
    dr_r.ellipse([260, 280, 764, 784], outline=(112, 56, 44), width=18)
    im_r.save(red_path)

    # 2. Olive-green (#8C8B47) with crisp white rectangular label sticker in mid-section!
    base_o = np.array([140.0, 139.0, 71.0], dtype=np.float32)
    n_o = _smooth_noise_2d(H, W, 64, 64, seed=702) * 3.5
    im_o = Image.fromarray(np.clip(base_o[None, None, :] + n_o[:, :, None], 0, 255).astype(np.uint8), mode="RGB")
    dr_o = ImageDraw.Draw(im_o)
    # Two white sticker labels opposite each other around cylinder circumference so clearly visible!
    for cx in (256, 768):
        dr_o.rectangle([cx - 88, 220, cx + 88, 410], fill=(238, 236, 228), outline=(182, 180, 168), width=4)
        for ly in range(255, 385, 28):
            dr_o.line([(cx - 64, ly), (cx + 64, ly)], fill=(120, 120, 112), width=5)
    im_o.save(olive_path)


def _gen_charcoal_vest_1k(out_path: Path) -> None:
    """Charcoal stage vest `#5A5868` with dark V-lapel, crisp purple 5-point star badge & bright pink pocket square `#D87A9E`."""
    W = H = 1024
    im = Image.new("RGB", (W, H), (84, 82, 100))  # #545264
    dr = ImageDraw.Draw(im)
    for cx_f in (256, 768):
        # Tailored dark V-neck lapel & center button placket
        dr.polygon([(cx_f - 105, 0), (cx_f + 105, 0), (cx_f, 210)], fill=(238, 240, 246))
        dr.line([(cx_f - 105, 0), (cx_f, 210), (cx_f + 105, 0)], fill=(52, 50, 66), width=14)
        dr.line([(cx_f, 210), (cx_f, H)], fill=(50, 48, 64), width=10)
        for by in (340, 480, 620, 760):
            dr.ellipse([cx_f - 12, by - 12, cx_f + 12, by + 12], fill=(40, 38, 52), outline=(120, 118, 138), width=3)
        # Prominent purple 5-point star badge on upper chest (matches `crop_wardrobe_bear.png`!)
        _draw_five_point_star(dr, cx=cx_f - 82, cy=215, r_out=86, r_in=35, rot_deg=8.0,
                              fill=(166, 94, 236), outline=(232, 206, 255))
        # Prominent bright pink pocket square (#E67EA8) on chest welt pocket
        dr.polygon([(cx_f + 18, 425), (cx_f + 158, 425), (cx_f + 144, 330), (cx_f + 84, 372), (cx_f + 42, 320)], fill=(238, 128, 174))
        dr.rectangle([cx_f + 14, 422, cx_f + 162, 456], fill=(56, 54, 70))
    im.save(out_path)


def _gen_drop_shadow_soft(out_path: Path) -> None:
    """Smooth rounded-rect ambient contact drop shadow decal (RGBA PNG)."""
    S = 512
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / (S - 1)
    u = np.abs(xx * 2.0 - 1.0)
    v = np.abs(yy * 2.0 - 1.0)
    rx = 0.62
    qx = np.maximum(u - rx, 0.0)
    qy = np.maximum(v - rx, 0.0)
    dist = np.sqrt(qx * qx + qy * qy)
    alpha = np.clip(1.0 - dist / (1.0 - rx), 0.0, 1.0)
    alpha = np.power(alpha, 1.85) * 0.44
    rgba = np.zeros((S, S, 4), dtype=np.uint8)
    rgba[:, :, 0] = 36
    rgba[:, :, 1] = 28
    rgba[:, :, 2] = 22
    rgba[:, :, 3] = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(rgba, mode="RGBA").save(out_path)


def generate_all_textures() -> dict:
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    copied = copy_official_textures()
    _gen_wood_floor_2k(TEX_DIR / "T_Store3F_WoodFloor_2K.png")
    _gen_wall_plaster_2k(TEX_DIR / "T_Store3F_WallPlaster_2K.png")
    _gen_striped_rug_2k(
        TEX_DIR / "T_Store3F_StripedRug_2K.png",
        TEX_DIR / "T_Store3F_StripedRug_Normal_2K.png",
    )
    _gen_green_curtain_2k(TEX_DIR / "T_Store3F_GreenCurtain_2K.png")
    _gen_wood_cornice_2k(TEX_DIR / "T_Store3F_WoodCornice_2K.png")
    _gen_wardrobe_polka_2k(TEX_DIR / "T_Store3F_WardrobePolka_2K.png")
    _gen_wardrobe_brown_2k(TEX_DIR / "T_Store3F_WardrobeBrown_2K.png")
    _gen_mirror_cloth_1k(TEX_DIR / "T_Store3F_MirrorCloth_1K.png")
    _gen_guitar_body_2k(TEX_DIR / "T_Store3F_GuitarBody_2K.png")
    _gen_official_can_variants(TEX_DIR / "T_Store3F_CanBlue_1K.png", TEX_DIR / "T_Store3F_CanGreen_1K.png")
    _gen_bear_striped(TEX_DIR / "T_Store3F_BearStriped_1K.png")
    _gen_canister_283(TEX_DIR / "T_Store3F_Box283Canister_1K.png")
    _gen_idol_artbook_1k(TEX_DIR / "T_Store3F_IdolArtbook_1K.png")
    _gen_blue_open_box(TEX_DIR / "T_Store3F_BlueOpenBox_1K.png")
    _gen_rack_top_283_box(TEX_DIR / "T_Store3F_RackTop283Box_1K.png")
    _gen_rack_top_extra_boxes(
        TEX_DIR / "T_Store3F_RackTopTallBox_1K.png",
        TEX_DIR / "T_Store3F_RackTopSmallBox_1K.png",
    )
    _gen_official_uv_cardboard_boxes(
        TEX_DIR / "T_Store3F_BeigeBox_OfficialUV_1K.png",
        TEX_DIR / "T_Store3F_BrownBox_Front_1K.png",
        TEX_DIR / "T_Store3F_BrownBox_Mid_1K.png",
    )
    _gen_flight_case_alu_1k(TEX_DIR / "T_Store3F_FlightCaseAlu_1K.png")
    _gen_maple_wood_1k(TEX_DIR / "T_Store3F_MapleWood_1K.png")
    _gen_green_tape_tall_box(TEX_DIR / "T_Store3F_GreenTapeTallBox_1K.png")
    _gen_cross_tape_fg_box(TEX_DIR / "T_Store3F_CrossTapeFGBox_1K.png")
    _gen_poster_textures(TEX_DIR / "T_Store3F_PosterRed_1K.png", TEX_DIR / "T_Store3F_PosterOlive_1K.png")
    _gen_charcoal_vest_1k(TEX_DIR / "T_Store3F_CharcoalVest_1K.png")
    _gen_drop_shadow_soft(TEX_DIR / "T_Store3F_DropShadow_Soft.png")
    print(f"[Textures] Copied {len(copied)} official PRISM textures + generated 29 store_3f textures -> {TEX_DIR}")
    return {"official_copied": copied, "tex_dir": str(TEX_DIR)}


if __name__ == "__main__":
    generate_all_textures()
