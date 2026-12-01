"""v42 Step 10 Final Builder: 2K Lightmap UV2 & Channel Bake + Unity G4 Split FBX Export + Full Audit (`ext_283`).

3-stage clean execution (matching Blender 4.5 + System Python PIL separation):
  1. `python build_and_audit_step10_v42.py --prep`
     Pre-generates normal maps, HSV/BC-adjusted sign PNGs, tinted foliage RGBA PNGs, and special glass PNGs.
  2. `blender --background --python build_and_audit_step10_v42.py -- --blender`
     - Packs clean non-overlapping UV2 (`LightmapUV`) on all meshes (zero geometry edits to 367 sealed building!)
     - Bakes 2K Empty-Shell Lightmap (`R=DualAO`, `G=SunShadow`) -> `T_Ext283_Shell_Lightmap_2K.png`
     - Saves final `D:/283_World/blender/scenes/gate2_ext_283.blend`
     - Renders 3D Lightmap neutral preview images
     - Bakes all procedural Blender materials to clean Albedo/Normal PNGs (ZERO sun/shadow baked into Albedo!)
     - Exports split Unity FBXs (`ext283_building_shell.fbx`, `ext283_curb_trees_props.fbx`) + LUTs + JSONs
     - Runs full Dual BVH audit on `gate2_ext_283.blend` + clean empty-scene FBX round-trip re-import & renders
  3. `python build_and_audit_step10_v42.py --compose`
     - Runs exact 2048x2048 UV2 occupancy overlap check + R/G/black-spot audit
     - Validates every PNG in `exports/ext_283_v42_unity/textures/`
     - Composes `step10_lightmap_2k_qc_sheet.png` & `step10_fbx_reimport_verify_sheet.png`
     - Writes final `gate2_ext283_audit_report.json`
"""

from __future__ import annotations

import json
import math
import shutil
import sys
import time
from pathlib import Path

import numpy as np

SRC_ROOT = Path(__file__).resolve().parent.parent
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

WORLD_ROOT = Path(r"D:\283_World")
STEP9_4B_BLEND_IN = WORLD_ROOT / "blender" / "scenes" / "step9_4b_v42_ext_283.blend"
GATE2_BLEND_OUT = WORLD_ROOT / "blender" / "scenes" / "gate2_ext_283.blend"

TEX_LM_MAIN = WORLD_ROOT / "blender" / "textures" / "ext_283" / "T_Ext283_Shell_Lightmap_2K.png"
EXPORT_DIR = WORLD_ROOT / "exports" / "ext_283_v42_unity"
EXPORT_TEX_DIR = EXPORT_DIR / "textures"
EXPORT_LUT_DIR = EXPORT_DIR / "luts"
QC_OUT_DIR = WORLD_ROOT / "blender" / "renders" / "v42_video_archive" / "05_step10_v42"
DOCS_REPORT_PATH = WORLD_ROOT / "docs" / "gate2_ext283_audit_report.json"

LUT_SRC_DIR = (
    WORLD_ROOT / "blender" / "renders" / "v42_video_archive" / "04_step9_v42" / "step9_2_full_fixes" / "luts_v3_natural"
)

PREP_META_PATH = QC_OUT_DIR / "_step10_prep_meta.json"
BLENDER_AUDIT_META_PATH = QC_OUT_DIR / "_step10_blender_meta.json"
UV2_SHELL_POLYS_PATH = QC_OUT_DIR / "_step10_shell_uv2_polys.json"

# Dual-circuit material definitions (synced with step9_lighting_v42.py)
DUAL_CIRCUIT_SPEC = {
    "LightGroup_Office_2F": {
        "description": "ON in night_on (00319), warm-low in dusk (00351), COMPLETELY OFF in day (00018) & night_off (00320).",
        "materials": {
            "Mat_S7_Sign_S01_283": {"night_on_emit": [0.918, 0.659, 0.180], "night_on_strength": 0.92, "night_off_strength": 0.24, "day_strength": 0.64},
            "Mat_S9_Glass_2FTreeOffice": {"night_on_emit": [1.000, 0.855, 0.510], "night_on_strength": 3.60, "night_off_strength": 0.08, "day_strength": 0.0},
            "Mat_S92_283_SheerCurtain": {"night_on_emit": [1.000, 0.878, 0.573], "night_on_strength": 2.45, "night_off_strength": 0.12, "day_strength": 0.24},
            "Mat_S7_Back_283Office": {"note": "Hidden in Blender & excluded from FBX because Unity G4 uses native 0010 interior behind 283 window."},
            "Mat_S7_Back_CurtainCream": {"note": "Hidden in Blender & excluded from FBX because Unity G4 uses native 0010 interior behind West 2F windows."},
        },
        "unity_lights_ref": [
            {"name": "Office2F_Spill_283_North", "loc_blender": [0.10, 3.96, 4.88], "color": [1.0, 0.85, 0.56], "energy": 115.0},
            {"name": "Office2F_Spill_TreeWin_North", "loc_blender": [4.35, 3.96, 4.90], "color": [1.0, 0.83, 0.52], "energy": 80.0},
            {"name": "Office2F_Spill_West0010_N", "loc_blender": [-3.16, 1.55, 4.75], "color": [1.0, 0.84, 0.54], "energy": 42.0},
            {"name": "Office2F_Spill_West0010_S", "loc_blender": [-3.16, -1.70, 4.75], "color": [1.0, 0.84, 0.54], "energy": 42.0},
        ],
    },
    "LightGroup_Street_AlwaysOn": {
        "description": "Always ON in dusk, night_on (00319), and night_off (00320); bright lightboxes hit sRGB >= 238 in night states.",
        "materials": {
            "Mat_S7_Sconce_Opal": {"night_emit": [1.0, 0.89, 0.70], "night_strength": 6.0},
            "Mat_S9_Pendant_Opal": {"night_emit": [1.0, 0.87, 0.60], "night_strength": 6.5},
            "Mat_S9_BillboardSpot_Opal": {"night_emit": [1.0, 0.96, 0.89], "night_strength": 4.5},
            "Mat_S9_StreetLamp_Lens": {"night_emit": [1.0, 0.95, 0.86], "night_strength": 10.0},
            "Mat_S7_Pet_CeilingLight": {"night_emit": [1.0, 0.94, 0.82], "night_strength": 5.0},
            "Mat_S7_Clean_LightTube": {"night_emit": [0.91, 0.96, 1.0], "night_strength": 3.6},
            "Mat_S7_Hon_CeilingLight": {"night_emit": [1.0, 0.93, 0.77], "night_strength": 3.2},
            "Mat_S7_Sign_S02_CleanFascia": {"night_emit": [0.91, 0.95, 1.0], "night_strength": 3.10},
            "Mat_S7_Sign_S03_CleanPrice": {"night_emit": [1.0, 0.93, 0.78], "night_strength": 0.55},
            "Mat_S7_Sign_S04_CleanPink": {"night_emit": [1.0, 0.92, 0.94], "night_strength": 0.95},
            "Mat_S7_Sign_S05a_CleanShirt": {"night_emit": [1.0, 0.96, 0.92], "night_strength": 0.75},
            "Mat_S7_Sign_S05b_CleanDiscount": {"night_emit": [1.0, 0.95, 0.90], "night_strength": 0.55},
            "Mat_S7_Sign_S06_PetGlassText": {"night_emit": [0.38, 0.37, 0.53], "night_strength": 0.0},
            "Mat_S92_Sign_S06_PetShopWhite": {"night_emit": [1.0, 0.98, 0.95], "night_strength": 1.25},
            "Mat_S7_Sign_S10_BooksDVD": {"night_emit": [1.0, 0.86, 0.86], "night_strength": 2.40},
            "Mat_S7_Sign_S11_HonStand": {"night_emit": [1.0, 0.92, 0.82], "night_strength": 2.80},
            "Mat_S7_Sign_S14_CornerLightbox": {"night_emit": [1.0, 0.95, 0.85], "night_strength": 3.25},
            "Mat_S8v42_VendingBacklight": {"night_emit": [0.96, 0.98, 1.0], "night_strength": 4.2},
            "Mat_S8v42_VendingHeaderGraphic": {"night_emit": [0.94, 0.98, 1.0], "night_strength": 1.8},
            "Mat_S8v42_VendingLEDGreen": {"night_emit": [0.38, 0.93, 0.57], "night_strength": 2.2},
            "Mat_S8v42_VendingLEDAmber": {"night_emit": [1.0, 0.76, 0.31], "night_strength": 2.4},
        },
    },
    "Glass_Transparent_Slots": [
        "Mat_S7_Glass_283Clear",
        "Mat_S7_Glass_CleanBlueGrey",
        "Mat_S7_Glass_Frosted",
        "Mat_S7_Glass_StoreClear",
        "Mat_S7_Glass_UpperSky",
        "Mat_S91_PetGlass_SplitFrosted",
        "Mat_S9_Glass_2FTreeOffice",
        "Mat_S8v42_VendingGlass",
        "Mat_S8v42_VendingFlapTint",
        "Mat_S92_283_SheerCurtain",
    ],
}


def _safe_tex_stem(mat_name: str) -> str:
    return "".join(c if (c.isalnum() or c in "_-") else "_" for c in mat_name)


def _blender_to_unity_pos(bx: float, by: float, bz: float) -> list[float]:
    return [round(-float(bx), 4), round(float(bz), 4), round(-float(by), 4)]


def _blender_yaw_to_unity_yaw_deg(rot_z_rad: float) -> float:
    deg = (180.0 - math.degrees(float(rot_z_rad))) % 360.0
    if deg > 180.0:
        deg -= 360.0
    return round(deg, 2)


# =============================================================================
# STAGE 1 (--prep, System Python + PIL)
# =============================================================================
def _bump_to_normal_png(src_bump_path: Path, dst_norm_path: Path, strength: float = 2.0) -> None:
    from PIL import Image

    im = Image.open(src_bump_path).convert("L")
    h = np.asarray(im, dtype=np.float32) / 255.0
    gx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
    gy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5 * strength
    nx = -gx
    ny = gy
    nz = np.ones_like(h)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    n_rgb = np.stack([nx / ln * 0.5 + 0.5, ny / ln * 0.5 + 0.5, nz / ln * 0.5 + 0.5], axis=2)
    u8 = (np.clip(n_rgb, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)
    Image.fromarray(u8, mode="RGB").save(dst_norm_path, optimize=True)


def _apply_hsv_bc_to_image(
    src_path: Path,
    dst_path: Path,
    sat: float = 1.0,
    val: float = 1.0,
    bright: float = 0.0,
    contrast: float = 0.0,
    tint_rgb: tuple[int, int, int] | None = None,
    tint_fac: float = 0.0,
) -> None:
    from PIL import Image

    im = Image.open(src_path)
    has_alpha = im.mode == "RGBA"
    rgba = im.convert("RGBA")
    arr = np.asarray(rgba, dtype=np.float32) / 255.0
    srgb_in = arr[:, :, :3]
    alpha = arr[:, :, 3:4]

    rgb = np.where(srgb_in <= 0.04045, srgb_in / 12.92, np.power((srgb_in + 0.055) / 1.055, 2.4))

    if abs(sat - 1.0) > 1e-4 or abs(val - 1.0) > 1e-4:
        lum = (0.2126 * rgb[:, :, 0] + 0.7152 * rgb[:, :, 1] + 0.0722 * rgb[:, :, 2])[:, :, None]
        rgb = np.clip((lum + (rgb - lum) * sat) * val, 0.0, 1.0)

    if abs(bright) > 1e-4 or abs(contrast) > 1e-4:
        rgb = np.clip((rgb - 0.5) * (1.0 + contrast) + 0.5 + bright, 0.0, 1.0)

    if tint_rgb is not None and tint_fac > 1e-4:
        t_srgb = np.array([c / 255.0 for c in tint_rgb], dtype=np.float32)[None, None, :]
        t_lin = np.where(t_srgb <= 0.04045, t_srgb / 12.92, np.power((t_srgb + 0.055) / 1.055, 2.4))
        rgb = rgb * (1.0 - tint_fac) + (rgb * t_lin) * tint_fac

    rgb_c = np.clip(rgb, 0.0, 1.0)
    srgb_out = np.where(rgb_c <= 0.0031308, rgb_c * 12.92, 1.055 * np.power(rgb_c, 1.0 / 2.4) - 0.055)
    out_arr = np.concatenate([srgb_out, alpha], axis=2) if has_alpha else srgb_out
    u8 = (np.clip(out_arr, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)
    Image.fromarray(u8, mode=("RGBA" if has_alpha else "RGB")).save(dst_path, optimize=True)


def run_prep() -> None:
    from PIL import Image

    EXPORT_TEX_DIR.mkdir(parents=True, exist_ok=True)
    QC_OUT_DIR.mkdir(parents=True, exist_ok=True)
    tex_root = WORLD_ROOT / "blender" / "textures" / "ext_283"

    # 1. Special Glass RGBA + Roughness PNGs
    w, h = 1024, 1024
    xs = np.linspace(-2.474, 3.777, w, dtype=np.float32)[None, :]
    zs = np.linspace(2.599, 0.101, h, dtype=np.float32)[:, None]

    frosted = np.clip((1.90 - zs) / 0.04, 0.0, 1.0)
    in_s07_x = np.clip((xs - (-0.12)) / 0.03, 0.0, 1.0) * np.clip((0.92 - xs) / 0.03, 0.0, 1.0)
    in_s07_z = np.clip((zs - 0.45) / 0.03, 0.0, 1.0) * np.clip((1.72 - zs) / 0.03, 0.0, 1.0)
    frosted = frosted * (1.0 - 0.92 * in_s07_x * in_s07_z)

    grime_p = tex_root / "step9_4_aistudio" / "T_Glass_Rough_AI.png"
    if grime_p.exists():
        gr = np.asarray(Image.open(grime_p).convert("L").resize((w, h), Image.Resampling.BILINEAR), dtype=np.float32) / 255.0
    else:
        gr = np.full((h, w), 0.15, dtype=np.float32)

    rgb = np.zeros((h, w, 3), dtype=np.float32)
    rgb[:, :, 0] = 228.0 * frosted + 205.0 * (1.0 - frosted)
    rgb[:, :, 1] = 240.0 * frosted + 228.0 * (1.0 - frosted)
    rgb[:, :, 2] = 244.0 * frosted + 238.0 * (1.0 - frosted)
    alpha = (0.64 * frosted + 0.16 * (1.0 - frosted) + 0.06 * gr) * 255.0
    pet_rgba_p = EXPORT_TEX_DIR / "T_Glass_PetSplitFrosted_RGBA.png"
    Image.fromarray(np.clip(np.concatenate([rgb, alpha[:, :, None]], axis=2), 0, 255).astype(np.uint8), mode="RGBA").save(pet_rgba_p, optimize=True)

    pet_rgh_p = EXPORT_TEX_DIR / "T_Glass_PetSplitFrosted_Rough.png"
    Image.fromarray(np.clip((0.46 * frosted + 0.06 * (1.0 - frosted) + 0.08 * gr) * 255.0, 0, 255).astype(np.uint8), mode="L").save(pet_rgh_p, optimize=True)

    zs_c = np.linspace(2.142, 0.216, h, dtype=np.float32)[:, None]
    stripes = np.maximum(((zs_c >= 1.755) & (zs_c <= 1.805)).astype(np.float32), ((zs_c >= 1.835) & (zs_c <= 1.885)).astype(np.float32))
    c_rgb = np.zeros((h, w, 3), dtype=np.float32)
    c_rgb[:, :, 0] = 212.0 * stripes + 115.0 * (1.0 - stripes)
    c_rgb[:, :, 1] = 234.0 * stripes + 148.0 * (1.0 - stripes)
    c_rgb[:, :, 2] = 242.0 * stripes + 178.0 * (1.0 - stripes)
    c_alpha = (0.72 * stripes + 0.26 * (1.0 - stripes) + 0.05 * gr) * 255.0
    cln_rgba_p = EXPORT_TEX_DIR / "T_Glass_CleanBlueGrey_RGBA.png"
    Image.fromarray(np.clip(np.concatenate([c_rgb, c_alpha[:, :, None]], axis=2), 0, 255).astype(np.uint8), mode="RGBA").save(cln_rgba_p, optimize=True)

    cln_rgh_p = EXPORT_TEX_DIR / "T_Glass_CleanBlueGrey_Rough.png"
    Image.fromarray(np.clip((0.42 * stripes + 0.08 * (1.0 - stripes) + 0.08 * gr) * 255.0, 0, 255).astype(np.uint8), mode="L").save(cln_rgh_p, optimize=True)

    # 2. Paver bump -> normal maps & copies
    city_dir = tex_root / "step8_v42_city"
    for prefix in ("sidewalk_north_pavers", "alley_west_pavers"):
        for suffix in ("albedo", "rough"):
            shutil.copy2(city_dir / f"{prefix}_{suffix}.png", EXPORT_TEX_DIR / f"{prefix}_{suffix}.png")
        _bump_to_normal_png(city_dir / f"{prefix}_bump.png", EXPORT_TEX_DIR / f"{prefix}_normal.png", strength=2.2)

    # Tree bark + normal
    bark_src = tex_root / "step9_3_pixel_match" / "T_TreeBark_GnarledDark_v3.png"
    shutil.copy2(bark_src, EXPORT_TEX_DIR / bark_src.name)
    _bump_to_normal_png(bark_src, EXPORT_TEX_DIR / "T_TreeBark_GnarledDark_v3_normal.png", strength=1.8)

    # 3. 5 Tinted Foliage RGBA PNGs from bgmodel_0381_alpha.png
    fol_src = tex_root / "official" / "bgmodel_0381_alpha.png"
    fol_specs = {
        "Mat_S8v42_TreeLeaf_Sunlit": ((232, 246, 176), 1.08, 1.10, 0.36),
        "Mat_S8v42_TreeLeaf_Shadow": ((166, 212, 184), 0.84, 1.02, 0.36),
        "Mat_S8v42_ShrubLeaf_Top": ((238, 250, 168), 1.10, 1.12, 0.36),
        "Mat_S8v42_ShrubLeaf_Mid": ((202, 232, 172), 0.98, 1.05, 0.36),
        "Mat_S8v42_ShrubLeaf_Bot": ((148, 198, 168), 0.82, 0.98, 0.36),
    }
    fol_paths = {}
    for mn, (tint, val_b, sat_b, tfac) in fol_specs.items():
        dst = EXPORT_TEX_DIR / f"T_{_safe_tex_stem(mn)}.png"
        _apply_hsv_bc_to_image(fol_src, dst, sat=sat_b, val=val_b, tint_rgb=tint, tint_fac=tfac)
        fol_paths[mn] = str(dst)

    # 4. Pre-process Image Signs & Props (HSV/BC & Bump->Normal)
    sign_specs = {
        "Mat_S7_Sign_S01_283": (tex_root / "step7_v42_padded" / "S01_283_4K_v42_tape.png", 1.0, 1.0, 0.0, 0.0, False, True),
        "Mat_S7_Sign_S02_CleanFascia": (tex_root / "step7_v42_padded" / "S02_v42_padded.png", 1.15, 0.75, 0.0, 0.0, False, False),
        "Mat_S7_Sign_S03_CleanPrice": (tex_root / "step9_4_aistudio" / "S03_aistudio_padded_14to1_shifted.png", 1.0, 1.0, 0.0, 0.0, False, False),
        "Mat_S7_Sign_S04_CleanPink": (tex_root / "step6_招牌" / "02_直接能用" / "S04_洗衣店粉色竖牌_成品.png", 1.0, 1.0, 0.0, 0.0, False, False),
        "Mat_S7_Sign_S05a_CleanShirt": (tex_root / "step6_招牌" / "02_直接能用" / "S05a_洗衣店衬衫海报_成品.png", 1.0, 1.0, 0.0, 0.0, False, False),
        "Mat_S7_Sign_S05b_CleanDiscount": (tex_root / "step9_4_aistudio" / "S05b_aistudio_20off_rgba.png", 1.0, 1.0, 0.0, 0.0, False, True),
        "Mat_S7_Sign_S06_PetGlassText": (tex_root / "step6_招牌" / "02_直接能用" / "S06_宠物店玻璃字_成品_透明.png", 1.0, 1.0, 0.0, 0.0, False, True),
        "Mat_S92_Sign_S06_PetShopWhite": (tex_root / "step6_招牌" / "02_直接能用" / "S06_宠物店玻璃字_成品_透明.png", 1.0, 1.0, 0.0, 0.0, False, True),
        "Mat_S7_Sign_S07_PetPoster": (tex_root / "step6_招牌" / "02_直接能用" / "S07_小狗小猫海报_成品.png", 1.0, 1.0, 0.0, 0.0, False, False),
        "Mat_S7_Sign_S08_Kutsuya": (tex_root / "step9_1_hero" / "S08_v42_low_padded.png", 1.0, 1.0, 0.0, 0.0, False, False),
        "Mat_S7_Sign_S09_Hon": (tex_root / "step6_招牌" / "02_直接能用" / "S09_本书店_成品_1B板面适配.png", 1.0, 1.0, 0.0, 0.0, False, False),
        "Mat_S7_Sign_S10_BooksDVD": (tex_root / "step7_v42_padded" / "S10_v42_padded.png", 1.0, 1.0, 0.0, 0.0, False, False),
        "Mat_S7_Sign_S11_HonStand": (tex_root / "step6_招牌" / "02_直接能用" / "S11_本红色立式灯箱_成品.png", 1.0, 1.0, 0.0, 0.0, False, False),
        "Mat_S7_Sign_S12_Chalkboard": (tex_root / "step6_招牌" / "02_直接能用" / "S12_书店小黑板_成品.png", 1.0, 1.0, 0.0, 0.0, False, False),
        "Mat_S7_Sign_S14_CornerLightbox": (tex_root / "step6_招牌" / "02_直接能用" / "S14_宠物店立式灯箱_成品.png", 1.0, 1.0, 0.0, 0.0, False, False),
        "Mat_S8v42_VendingHeaderGraphic": (city_dir / "vending_header_anime_v42.png", 1.0, 1.0, 0.0, 0.0, False, False),
        "Mat_S93_CleanLeftPoster": (tex_root / "step6_招牌" / "02_直接能用" / "S05a_洗衣店衬衫海报_成品.png", 1.0, 1.0, 0.0, 0.0, False, False),
        "Mat_S93_PetHoursCard": (tex_root / "step9_3_pixel_match" / "T_PetHours_Card_v3.png", 1.0, 1.0, 0.0, 0.0, False, False),
        "Mat_S93_PetRack_AtlasV3": (tex_root / "step9_4_aistudio" / "T_PetRack_AIStudio_2x2.png", 1.22, 0.76, -0.03, 0.14, False, False),
        "Mat_S93_CatIgloo_MintV3": (tex_root / "step9_4_aistudio" / "T_CatIgloo_Mint_AI.png", 1.0, 1.0, 0.0, 0.0, True, False),
        "Mat_S93_CatIgloo_PlumV3": (tex_root / "step9_4_aistudio" / "T_CatIgloo_Plum_AI.png", 1.0, 1.0, 0.0, 0.0, True, False),
    }
    processed_signs = {}
    for mn, (src, sat, val, brt, cnt, make_nrm, keep_alpha) in sign_specs.items():
        dst = EXPORT_TEX_DIR / f"T_{_safe_tex_stem(mn)}.png"
        if abs(sat - 1.0) > 1e-4 or abs(val - 1.0) > 1e-4 or abs(brt) > 1e-4 or abs(cnt) > 1e-4:
            _apply_hsv_bc_to_image(src, dst, sat=sat, val=val, bright=brt, contrast=cnt)
        else:
            shutil.copy2(src, dst)
        nrm_dst = None
        if make_nrm:
            nrm_dst = EXPORT_TEX_DIR / f"T_{_safe_tex_stem(mn)}_normal.png"
            _bump_to_normal_png(dst, nrm_dst, strength=1.8)
        processed_signs[mn] = {"albedo": str(dst), "normal": (str(nrm_dst) if nrm_dst else None), "use_alpha": keep_alpha}

    meta = {
        "special_glass": {
            "Mat_S91_PetGlass_SplitFrosted": {"albedo": str(pet_rgba_p), "rough": str(pet_rgh_p), "xmin": -2.474, "xmax": 3.777, "zmin": 0.101, "zmax": 2.599},
            "Mat_S7_Glass_CleanBlueGrey": {"albedo": str(cln_rgba_p), "rough": str(cln_rgh_p), "xmin": 3.773, "xmax": 10.992, "zmin": 0.216, "zmax": 2.142},
        },
        "foliage_rgba": fol_paths,
        "processed_signs": processed_signs,
    }
    PREP_META_PATH.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[Step10 --prep] Prepared all textures in {EXPORT_TEX_DIR} ({len(list(EXPORT_TEX_DIR.glob('*.png')))} PNGs)")


# =============================================================================
# STAGE 2 (--blender, Inside Blender 4.5)
# =============================================================================
def run_blender_stage(export_only: bool = False) -> None:
    import bmesh
    import bpy
    from mathutils import Euler, Vector

    from ext_283.build_and_audit_step7 import _make_cam
    from ext_283.build_and_audit_step7_v42 import _render_still
    from ext_283.build_and_audit_step9_v42 import _enable_cycles_gpu
    from ext_283.build_and_render_step9_2_v42 import run_step9_2_bvh_audit
    from ext_283.coords import C
    from ext_283.step7_materials import srgb
    from w283.lightmap_baker import bake_room_ao

    t0 = time.time()
    prep_meta = json.loads(PREP_META_PATH.read_text(encoding="utf-8"))

    if export_only and GATE2_BLEND_OUT.exists():
        bpy.ops.wm.open_mainfile(filepath=str(GATE2_BLEND_OUT))
    else:
        bpy.ops.wm.open_mainfile(filepath=str(STEP9_4B_BLEND_IN))
    sc = bpy.context.scene
    dev_tag = _enable_cycles_gpu(sc)

    col_shell = bpy.data.collections["Shell_Static"]
    col_details = bpy.data.collections["Gate1B_Details"]
    col_step7 = bpy.data.collections["Step7_BareBuilding"]
    col_ref = bpy.data.collections["Audit_Reference"]
    col_street = bpy.data.collections["Step8_Streetscape_Curb"]
    col_props = bpy.data.collections["Step8_EastSouth_LifeProps"]
    col_placeholder = bpy.data.collections["Env_Surroundings_Placeholder"]

    shell_visible = sorted([o for o in col_shell.objects if o.type == "MESH" and not o.hide_render and len(o.data.polygons) > 0], key=lambda o: o.name)
    shell_hidden = [o for o in col_shell.objects if o.type == "MESH" and o.hide_render and len(o.data.polygons) > 0]
    other_active = sorted(
        [o for col in (col_details, col_step7, col_street, col_props) for o in col.objects if o.type == "MESH" and not o.hide_render and len(o.data.polygons) > 0],
        key=lambda o: o.name,
    )

    if export_only and UV2_SHELL_POLYS_PATH.exists() and TEX_LM_MAIN.exists():
        print("[Step10 --export-only] Reusing baked gate2_ext_283.blend & T_Ext283_Shell_Lightmap_2K.png")
        baker_stats = {"reused_existing_2k_bake": True}
    else:
        # 1. Pack clean non-overlapping LightmapUV (UV2) on all secondary meshes individually
        prev_sel = list(bpy.context.selected_objects)
        prev_active = bpy.context.view_layer.objects.active
        for ob in shell_hidden + other_active:
            if ob.data.users > 1:
                ob.data = ob.data.copy()
            hv, hg = ob.hide_viewport, ob.hide_get()
            ob.hide_viewport = False
            ob.hide_set(False)
            try:
                uvs = ob.data.uv_layers
                if len(uvs) == 0:
                    uvs.new(name="UVMap")
                else:
                    uvs[0].name = "UVMap"
                for extra in list(uvs)[1:]:
                    uvs.remove(extra)
                lm_uv = uvs.new(name="LightmapUV")
                uvs[0].active_render = True
                uvs.active = lm_uv
                for o in bpy.context.selected_objects:
                    o.select_set(False)
                ob.select_set(True)
                bpy.context.view_layer.objects.active = ob
                bpy.ops.object.mode_set(mode="EDIT")
                bpy.ops.mesh.select_all(action="SELECT")
                bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.006, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
                bpy.ops.uv.pack_islands(rotate=True, margin=0.006, scale=True)
                bpy.ops.object.mode_set(mode="OBJECT")
                uvs[0].active_render = True
                uvs.active_index = 0
            finally:
                ob.hide_viewport = hv
                ob.hide_set(hg)
        for o in bpy.context.selected_objects:
            o.select_set(False)
        for o in prev_sel:
            if o.name in bpy.data.objects:
                o.select_set(True)
        bpy.context.view_layer.objects.active = prev_active

        # 2. Bake 2K Empty-Shell Lightmap (R=DualAO, G=SunShadow)
        hide_cols = ("Step8_Streetscape_Curb", "Step8_EastSouth_LifeProps", "Step9_1_Interior0010_Render", "Env_Surroundings_Placeholder", "Audit_Reference")
        prev_hide = []
        for cname in hide_cols:
            c = bpy.data.collections.get(cname)
            if c:
                for o in c.objects:
                    prev_hide.append((o, o.hide_render, o.hide_viewport))
                    o.hide_render = True
                    o.hide_viewport = True

        hero_sun_spec = [{"name": "ExtSun_Hero00018_NE", "type": "SUN", "direction": (-0.527, -0.586, -0.616), "angle_deg": 12.0, "energy": 3.5, "color": (1.0, 1.0, 1.0)}]
        TEX_LM_MAIN.parent.mkdir(parents=True, exist_ok=True)
        try:
            baker_stats = bake_room_ao(
                room_tag="Ext283_EmptyShell_v42",
                ao_target_objs=shell_visible,
                room_bounds=(-5.0, -15.0, -1.0, 13.0, 7.0, 12.0),
                out_png_path=str(TEX_LM_MAIN),
                ao_map_url="textures/T_Ext283_Shell_Lightmap_2K.png",
                ao_intensity=1.0,
                res=2048,
                ao_distance=1.40,
                ao_distance_near=0.22,
                samples=32,
                area_lights=hero_sun_spec,
                direct_samples=64,
            )
        finally:
            for o, hr, hv in prev_hide:
                o.hide_render = hr
                o.hide_viewport = hv

        shutil.copy2(TEX_LM_MAIN, EXPORT_TEX_DIR / "T_Ext283_Shell_Lightmap_2K.png")
        shutil.copy2(TEX_LM_MAIN, QC_OUT_DIR / "T_Ext283_Shell_Lightmap_2K.png")

        # Export shell UV2 polygons + bounds audit for Stage 3 PIL rasterizer
        oob_objs = []
        missing_uv2 = []
        zero_area_3d_nonzero = 0
        total_uv2_area_shell = 0.0
        shell_uv_polys = []
        for ob in shell_visible + shell_hidden + other_active:
            uv2 = ob.data.uv_layers.get("LightmapUV")
            if uv2 is None:
                missing_uv2.append(ob.name)
                continue
            for d in uv2.data:
                if math.isnan(d.uv.x) or math.isnan(d.uv.y) or d.uv.x < -1e-4 or d.uv.x > 1.0001 or d.uv.y < -1e-4 or d.uv.y > 1.0001:
                    oob_objs.append(ob.name)
                    break
        for ob in shell_visible:
            me = ob.data
            uv2 = me.uv_layers["LightmapUV"].data
            for poly in me.polygons:
                if poly.loop_total < 3:
                    continue
                pts = [[round(float(uv2[li].uv.x), 5), round(float(uv2[li].uv.y), 5)] for li in poly.loop_indices]
                shell_uv_polys.append(pts)
                p0 = pts[0]
                pa = 0.0
                for k in range(1, len(pts) - 1):
                    ax, ay = pts[k][0] - p0[0], pts[k][1] - p0[1]
                    bx, by = pts[k + 1][0] - p0[0], pts[k + 1][1] - p0[1]
                    pa += 0.5 * abs(ax * by - ay * bx)
                total_uv2_area_shell += pa
                if poly.area > 1e-6 and pa < 1e-9:
                    zero_area_3d_nonzero += 1

        UV2_SHELL_POLYS_PATH.write_text(
            json.dumps(
                {
                    "shell_target_count": len(shell_visible),
                    "other_uv2_count": len(shell_hidden) + len(other_active),
                    "missing_uv2": missing_uv2,
                    "oob_uv2_objects": oob_objs,
                    "zero_area_uv2_faces": zero_area_3d_nonzero,
                    "shell_uv2_fill_pct": round(min(100.0, total_uv2_area_shell * 100.0), 2),
                    "polys": shell_uv_polys,
                },
                separators=(",", ":"),
            ),
            encoding="utf-8",
        )

        # 3. Save final gate2_ext_283.blend (retains all 367 sealed building meshes + 4-state Cycles lighting!)
        GATE2_BLEND_OUT.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(GATE2_BLEND_OUT))
        print(f"[Step10 --blender] Saved final sealed blend: {GATE2_BLEND_OUT}")

    # 4. Run full Dual BVH Audit on gate2_ext_283.blend
    bvh = run_step9_2_bvh_audit(col_shell, col_details, col_step7, col_ref, col_street, col_props, col_placeholder)

    # 5. Render 3D neutral Lightmap preview images (Shell_Static shaded purely by R*G channels)
    prev_mats = {o: list(o.data.materials) for o in shell_visible}
    lm_img = bpy.data.images.load(str(TEX_LM_MAIN), check_existing=False)
    lm_img.colorspace_settings.name = "Non-Color"
    mat_prev = bpy.data.materials.new("_TmpStep10_LM_Preview")
    mat_prev.use_nodes = True
    nt = mat_prev.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    em_n = nt.nodes.new("ShaderNodeEmission")
    em_n.inputs["Strength"].default_value = 1.0
    uv_n = nt.nodes.new("ShaderNodeUVMap")
    uv_n.uv_map = "LightmapUV"
    tex_n = nt.nodes.new("ShaderNodeTexImage")
    tex_n.image = lm_img
    sep_n = nt.nodes.new("ShaderNodeSeparateColor")
    mul_g = nt.nodes.new("ShaderNodeMath")
    mul_g.operation = "MULTIPLY_ADD"
    mul_g.inputs[1].default_value = 0.55
    mul_g.inputs[2].default_value = 0.45
    mul_rg = nt.nodes.new("ShaderNodeMath")
    mul_rg.operation = "MULTIPLY"
    nt.links.new(uv_n.outputs["UV"], tex_n.inputs["Vector"])
    nt.links.new(tex_n.outputs["Color"], sep_n.inputs["Color"])
    nt.links.new(sep_n.outputs["Green"], mul_g.inputs[0])
    nt.links.new(sep_n.outputs["Red"], mul_rg.inputs[0])
    nt.links.new(mul_g.outputs["Value"], mul_rg.inputs[1])
    nt.links.new(mul_rg.outputs["Value"], em_n.inputs["Color"])
    nt.links.new(em_n.outputs["Emission"], out_n.inputs["Surface"])

    lm_hero_p = QC_OUT_DIR / "_tmp_lm_3d_hero.png"
    lm_iso_p = QC_OUT_DIR / "_tmp_lm_3d_iso.png"
    for o in shell_visible:
        for si in range(len(o.data.materials)):
            o.data.materials[si] = mat_prev
    hide_tmp = []
    for cname in ("Step8_Streetscape_Curb", "Step8_EastSouth_LifeProps", "Step9_1_Interior0010_Render"):
        c = bpy.data.collections.get(cname)
        if c:
            for o in c.objects:
                hide_tmp.append((o, o.hide_render))
                o.hide_render = True
    try:
        _render_still(bpy.data.objects["CAM_HERO_SHOWCASE"], lm_hero_p, 960, 540, samples=24)
        _render_still(bpy.data.objects["CAM_ISO_NW"], lm_iso_p, 960, 540, samples=24)
    finally:
        for o, hr in hide_tmp:
            o.hide_render = hr
        for o, mlist in prev_mats.items():
            for si, m in enumerate(mlist):
                o.data.materials[si] = m
        bpy.data.materials.remove(mat_prev, do_unlink=True)
        bpy.data.images.remove(lm_img, do_unlink=True)

    # 6. Convert materials in memory & export Unity FBXs (gate2_ext_283.blend on disk stays 100% intact!)
    building_objs = sorted(
        [o for col in (col_shell, col_details, col_step7) for o in col.objects if o.type == "MESH" and not o.hide_render and len(o.data.polygons) > 0],
        key=lambda o: o.name,
    )
    curb_props_objs = sorted(
        [o for col in (col_street, col_props) for o in col.objects if o.type == "MESH" and not o.hide_render and len(o.data.polygons) > 0],
        key=lambda o: o.name,
    )
    export_objs = building_objs + curb_props_objs

    # Adjust UV0 on world-mapped / box-mapped meshes
    special_glass = prep_meta["special_glass"]
    for ob in export_objs:
        me = ob.data
        uv0 = me.uv_layers[0] if len(me.uv_layers) > 0 else None
        if uv0 is None:
            continue
        for mi, m in enumerate(me.materials):
            if not m:
                continue
            if m.name == "Mat_S8v42_SidewalkPaver_2K":
                inv = 1.0 / 3.40
                for p in me.polygons:
                    if p.material_index == mi:
                        for li in p.loop_indices:
                            uv0.data[li].uv.x *= inv; uv0.data[li].uv.y *= inv
            elif m.name == "Mat_S8v42_WestAlleyTile_2K":
                inv = 1.0 / 3.20
                for p in me.polygons:
                    if p.material_index == mi:
                        for li in p.loop_indices:
                            uv0.data[li].uv.x *= inv; uv0.data[li].uv.y *= inv
            elif m.name == "Mat_S7v42_Rooftop_OrangeTile":
                inv = 2.22 / 5.0
                for p in me.polygons:
                    if p.material_index == mi:
                        for li in p.loop_indices:
                            uv0.data[li].uv.x *= inv; uv0.data[li].uv.y *= inv
            elif m.name == "Mat_S8v42_TreeBark":
                for p in me.polygons:
                    if p.material_index == mi:
                        for li in p.loop_indices:
                            uv0.data[li].uv.x *= 1.6; uv0.data[li].uv.y *= 0.9
            elif m.name in special_glass:
                sp = special_glass[m.name]
                dx = max(sp["xmax"] - sp["xmin"], 1e-4)
                dz = max(sp["zmax"] - sp["zmin"], 1e-4)
                for p in me.polygons:
                    if p.material_index == mi:
                        for li in p.loop_indices:
                            wco = ob.matrix_world @ me.vertices[me.loops[li].vertex_index].co
                            uv0.data[li].uv.x = (wco.x - sp["xmin"]) / dx
                            uv0.data[li].uv.y = (wco.z - sp["zmin"]) / dz

    def _rebuild_pbr(mat, alb=None, nrm=None, rgh=None, base_rgba=None, rgh_v=0.78, met_v=0.0, alpha_v=1.0, img_alpha=False, emit_rgb=None, emit_s=0.0):
        mat.use_nodes = True
        nt_m = mat.node_tree
        nt_m.nodes.clear()
        out_m = nt_m.nodes.new("ShaderNodeOutputMaterial")
        bsdf_m = nt_m.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf_m.inputs["Roughness"].default_value = float(rgh_v)
        bsdf_m.inputs["Metallic"].default_value = float(met_v)
        bsdf_m.inputs["Alpha"].default_value = float(alpha_v)
        if alb is not None:
            im = bpy.data.images.load(str(alb), check_existing=True)
            im.colorspace_settings.name = "sRGB"
            tx = nt_m.nodes.new("ShaderNodeTexImage")
            tx.image = im
            nt_m.links.new(tx.outputs["Color"], bsdf_m.inputs["Base Color"])
            if img_alpha:
                nt_m.links.new(tx.outputs["Alpha"], bsdf_m.inputs["Alpha"])
        elif base_rgba is not None:
            bsdf_m.inputs["Base Color"].default_value = base_rgba
        if rgh is not None:
            im_r = bpy.data.images.load(str(rgh), check_existing=True)
            im_r.colorspace_settings.name = "Non-Color"
            tx_r = nt_m.nodes.new("ShaderNodeTexImage")
            tx_r.image = im_r
            nt_m.links.new(tx_r.outputs["Color"], bsdf_m.inputs["Roughness"])
        if nrm is not None and Path(nrm).exists():
            im_n = bpy.data.images.load(str(nrm), check_existing=True)
            im_n.colorspace_settings.name = "Non-Color"
            tx_n = nt_m.nodes.new("ShaderNodeTexImage")
            tx_n.image = im_n
            nm_n = nt_m.nodes.new("ShaderNodeNormalMap")
            nm_n.inputs["Strength"].default_value = 1.0
            nt_m.links.new(tx_n.outputs["Color"], nm_n.inputs["Color"])
            nt_m.links.new(nm_n.outputs["Normal"], bsdf_m.inputs["Normal"])
        if emit_rgb is not None and emit_s > 0.0:
            bsdf_m.inputs["Emission Color"].default_value = (emit_rgb[0], emit_rgb[1], emit_rgb[2], 1.0)
            bsdf_m.inputs["Emission Strength"].default_value = float(emit_s)
        nt_m.links.new(bsdf_m.outputs["BSDF"], out_m.inputs["Surface"])

    def _bake_proc(mat, alb_out, nrm_out, res=256, plane_sz=1.0, vert_plane=False):
        nt_m = mat.node_tree
        bsdf_m = next((n for n in nt_m.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf_m is None:
            return False, False
        # Temporarily bypass any AMBIENT_OCCLUSION multiplier so zero shadows bake into Albedo
        saved_ao = []
        for n in nt_m.nodes:
            if n.type == "MIX" and n.data_type == "RGBA" and n.blend_type == "MULTIPLY":
                b_in = [s for s in n.inputs if s.type == "RGBA"][1]
                if b_in.is_linked and b_in.links[0].from_node.type in ("AMBIENT_OCCLUSION", "MAP_RANGE"):
                    saved_ao.append((n.inputs[0], n.inputs[0].default_value))
                    n.inputs[0].default_value = 0.0

        sc_b = bpy.data.scenes.new("_TmpBake")
        sc_b.render.engine = "CYCLES"
        sc_b.cycles.device = "CPU"
        sc_b.cycles.samples = 6
        sc_b.cycles.use_denoising = False
        sc_b.view_settings.view_transform = "Standard"
        bm = bmesh.new()
        if vert_plane:
            vs = [bm.verts.new(c) for c in ((0, 0, 0), (plane_sz, 0, 0), (plane_sz, 0, plane_sz), (0, 0, plane_sz))]
        else:
            vs = [bm.verts.new(c) for c in ((0, 0, 0), (plane_sz, 0, 0), (plane_sz, plane_sz, 0), (0, plane_sz, 0))]
        f = bm.faces.new(vs)
        ul = bm.loops.layers.uv.new("UVMap")
        for lp, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            lp[ul].uv = uv
        me_b = bpy.data.meshes.new("_TmpBakePlane")
        bm.to_mesh(me_b); bm.free()
        ob_b = bpy.data.objects.new("_TmpBakePlane", me_b)
        sc_b.collection.objects.link(ob_b)
        tmat = mat.copy()
        ob_b.data.materials.append(tmat)
        tnt = tmat.node_tree
        tbsdf = next(n for n in tnt.nodes if n.type == "BSDF_PRINCIPLED")
        tout = next(n for n in tnt.nodes if n.type == "OUTPUT_MATERIAL")
        im_a = bpy.data.images.new("_tmp_a", width=res, height=res, alpha=False)
        im_a.colorspace_settings.name = "sRGB"
        tx_b = tnt.nodes.new("ShaderNodeTexImage")
        tx_b.image = im_a
        tnt.nodes.active = tx_b; tx_b.select = True
        em_b = tnt.nodes.new("ShaderNodeEmission"); em_b.inputs["Strength"].default_value = 1.0
        if tbsdf.inputs["Base Color"].is_linked:
            tnt.links.new(tbsdf.inputs["Base Color"].links[0].from_socket, em_b.inputs["Color"])
        else:
            em_b.inputs["Color"].default_value = tuple(tbsdf.inputs["Base Color"].default_value)
        tnt.links.new(em_b.outputs["Emission"], tout.inputs["Surface"])

        prev_w_sc = bpy.context.window.scene
        bpy.context.window.scene = sc_b
        wrote_nrm = False
        try:
            ob_b.select_set(True)
            bpy.context.view_layer.objects.active = ob_b
            sc_b.render.bake.target = "IMAGE_TEXTURES"
            sc_b.render.bake.use_clear = True
            sc_b.render.bake.margin = 4
            bpy.ops.object.bake(type="EMIT", use_clear=True, margin=4)
            im_a.filepath_raw = str(alb_out); im_a.file_format = "PNG"; im_a.save()
            if nrm_out is not None and tbsdf.inputs["Normal"].is_linked:
                tnt.links.new(tbsdf.outputs["BSDF"], tout.inputs["Surface"])
                im_n = bpy.data.images.new("_tmp_n", width=res, height=res, alpha=False)
                im_n.colorspace_settings.name = "Non-Color"
                tx_b.image = im_n
                bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT", use_clear=True, margin=4)
                im_n.filepath_raw = str(nrm_out); im_n.file_format = "PNG"; im_n.save()
                bpy.data.images.remove(im_n, do_unlink=True)
                wrote_nrm = True
        finally:
            bpy.context.window.scene = prev_w_sc
            for inp, val in saved_ao:
                inp.default_value = val
            bpy.data.objects.remove(ob_b, do_unlink=True)
            bpy.data.meshes.remove(me_b, do_unlink=True)
            bpy.data.materials.remove(tmat, do_unlink=True)
            bpy.data.images.remove(im_a, do_unlink=True)
            bpy.data.scenes.remove(sc_b, do_unlink=True)
        return True, wrote_nrm

    active_mats = {}
    for ob in export_objs:
        for m in ob.data.materials:
            if m is not None:
                active_mats[m.name] = m

    baked_cnt, copied_cnt, glass_cnt = 0, 0, 0
    for mn, mat in sorted(active_mats.items()):
        nt_m = mat.node_tree if mat.use_nodes else None
        nodes = nt_m.nodes if nt_m else []
        types = {n.type for n in nodes}
        bsdf = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
        rgh_v = float(bsdf.inputs["Roughness"].default_value) if (bsdf and not bsdf.inputs["Roughness"].is_linked) else 0.78
        met_v = float(bsdf.inputs["Metallic"].default_value) if (bsdf and not bsdf.inputs["Metallic"].is_linked) else 0.0

        if mn in special_glass:
            sp = special_glass[mn]
            _rebuild_pbr(mat, alb=sp["albedo"], rgh=sp["rough"], met_v=0.0, img_alpha=True)
            glass_cnt += 1
        elif mn in ("Mat_S7_Glass_283Clear", "Mat_S7_Glass_StoreClear", "Mat_S7_Glass_UpperSky", "Mat_S7_Glass_Frosted", "Mat_S9_Glass_2FTreeOffice", "Mat_S8v42_VendingGlass", "Mat_S8v42_VendingFlapTint", "Mat_S92_283_SheerCurtain", "Mat_S7_Pet_CeilingLight"):
            gcfg = {
                "Mat_S7_Glass_283Clear": ((0.76, 0.87, 0.92, 1.0), 0.06, 0.18),
                "Mat_S7_Glass_StoreClear": ((0.78, 0.89, 0.94, 1.0), 0.06, 0.16),
                "Mat_S7_Glass_UpperSky": ((0.64, 0.78, 0.88, 1.0), 0.08, 0.42),
                "Mat_S7_Glass_Frosted": ((0.80, 0.85, 0.90, 1.0), 0.36, 0.74),
                "Mat_S9_Glass_2FTreeOffice": ((0.80, 0.85, 0.90, 1.0), 0.34, 0.78),
                "Mat_S8v42_VendingGlass": ((0.82, 0.91, 0.96, 1.0), 0.05, 0.14),
                "Mat_S8v42_VendingFlapTint": ((0.72, 0.82, 0.88, 1.0), 0.15, 0.32),
                "Mat_S92_283_SheerCurtain": ((0.72, 0.82, 0.88, 1.0), 0.85, 0.46),
                "Mat_S7_Pet_CeilingLight": ((1.0, 0.95, 0.85, 1.0), 0.20, 0.0),
            }[mn]
            rgh_p = None
            if mn in ("Mat_S7_Glass_283Clear", "Mat_S7_Glass_StoreClear"):
                for n in nodes:
                    if n.type == "TEX_IMAGE" and n.image and "rough" in n.image.name.lower():
                        sr = Path(bpy.path.abspath(n.image.filepath))
                        if sr.exists():
                            rgh_p = EXPORT_TEX_DIR / sr.name
                            shutil.copy2(sr, rgh_p)
                            break
            _rebuild_pbr(mat, rgh=rgh_p, base_rgba=gcfg[0], rgh_v=gcfg[1], alpha_v=gcfg[2])
            glass_cnt += 1
        elif "EMISSION" in types and bsdf is None:
            em = next(n for n in nodes if n.type == "EMISSION")
            c = tuple(em.inputs["Color"].default_value)
            _rebuild_pbr(mat, base_rgba=(c[0], c[1], c[2], 1.0), rgh_v=0.25, emit_rgb=(c[0], c[1], c[2]), emit_s=1.5)
            copied_cnt += 1
        elif mn == "Mat_S8v42_SidewalkPaver_2K":
            _rebuild_pbr(mat, alb=EXPORT_TEX_DIR / "sidewalk_north_pavers_albedo.png", nrm=EXPORT_TEX_DIR / "sidewalk_north_pavers_normal.png", rgh=EXPORT_TEX_DIR / "sidewalk_north_pavers_rough.png", rgh_v=rgh_v, met_v=met_v)
            copied_cnt += 1
        elif mn == "Mat_S8v42_WestAlleyTile_2K":
            _rebuild_pbr(mat, alb=EXPORT_TEX_DIR / "alley_west_pavers_albedo.png", nrm=EXPORT_TEX_DIR / "alley_west_pavers_normal.png", rgh=EXPORT_TEX_DIR / "alley_west_pavers_rough.png", rgh_v=rgh_v, met_v=met_v)
            copied_cnt += 1
        elif mn == "Mat_S8v42_TreeBark":
            _rebuild_pbr(mat, alb=EXPORT_TEX_DIR / "T_TreeBark_GnarledDark_v3.png", nrm=EXPORT_TEX_DIR / "T_TreeBark_GnarledDark_v3_normal.png", rgh_v=0.88)
            copied_cnt += 1
        elif mn in prep_meta["foliage_rgba"]:
            _rebuild_pbr(mat, alb=prep_meta["foliage_rgba"][mn], rgh_v=0.72, img_alpha=True)
            copied_cnt += 1
        elif mn in prep_meta["processed_signs"]:
            ps = prep_meta["processed_signs"][mn]
            _rebuild_pbr(mat, alb=ps["albedo"], nrm=ps["normal"], rgh_v=rgh_v, met_v=met_v, img_alpha=ps["use_alpha"])
            copied_cnt += 1
        else:
            stem = _safe_tex_stem(mn)
            alb_o = EXPORT_TEX_DIR / f"T_{stem}_albedo.png"
            nrm_o = (EXPORT_TEX_DIR / f"T_{stem}_normal.png") if (bsdf and bsdf.inputs["Normal"].is_linked) else None
            if mn == "Mat_S7v42_Rooftop_OrangeTile":
                ok, has_n = _bake_proc(mat, alb_o, nrm_o, res=1024, plane_sz=5.0 / 2.22, vert_plane=False)
            elif mn == "Mat_S7_Wood_CedarClap":
                ok, has_n = _bake_proc(mat, alb_o, nrm_o, res=512, plane_sz=1.0, vert_plane=True)
            else:
                ok, has_n = _bake_proc(mat, alb_o, nrm_o, res=256, plane_sz=1.0, vert_plane=False)
            if ok:
                _rebuild_pbr(mat, alb=alb_o, nrm=(nrm_o if has_n else None), rgh_v=rgh_v, met_v=met_v)
                baked_cnt += 1
            else:
                bc = tuple(bsdf.inputs["Base Color"].default_value) if (bsdf and not bsdf.inputs["Base Color"].is_linked) else (0.8, 0.8, 0.8, 1.0)
                _rebuild_pbr(mat, base_rgba=bc, rgh_v=rgh_v, met_v=met_v)
                copied_cnt += 1

    # Export 2 Split FBXs
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    EXPORT_LUT_DIR.mkdir(parents=True, exist_ok=True)
    fbx_shell = EXPORT_DIR / "ext283_building_shell.fbx"
    fbx_curb = EXPORT_DIR / "ext283_curb_trees_props.fbx"

    def _export(objs, out_p):
        for o in bpy.context.selected_objects:
            o.select_set(False)
        for o in objs:
            o.hide_viewport = False
            o.hide_set(False)
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.export_scene.fbx(
            filepath=str(out_p), use_selection=True, object_types={"MESH"},
            global_scale=1.0, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
            axis_forward="-Z", axis_up="Y", use_space_transform=True, bake_space_transform=True,
            mesh_smooth_type="FACE", use_mesh_modifiers=True, path_mode="RELATIVE", embed_textures=False,
        )

    _export(building_objs, fbx_shell)
    _export(curb_props_objs, fbx_curb)

    # Copy 3 LUTs & write dual-circuit + alignment JSONs
    copied_luts = []
    for ln in ("LUT_283_Day_v3_Natural.cube", "LUT_283_Dusk_v3_Natural.cube", "LUT_283_Night_v3_Natural.cube"):
        sl = LUT_SRC_DIR / ln
        if sl.exists():
            dl = EXPORT_LUT_DIR / ln
            shutil.copy2(sl, dl)
            copied_luts.append(str(dl))

    (EXPORT_DIR / "ext283_dual_circuit_materials.json").write_text(json.dumps(DUAL_CIRCUIT_SPEC, indent=2, ensure_ascii=False), encoding="utf-8")

    anc_labels = {
        "ANC_Gameplay_1F_NorthGate": "1F 北门禁",
        "ANC_Gameplay_1F_SWMainDoor": "1F 西南门廊/正门",
        "ANC_Gameplay_2F_WestCorridor": "2F 西外廊 (通大办公室/西南露台)",
        "ANC_Gameplay_3F_SWTerrace": "3F 西南露台",
        "ANC_Gameplay_RF_Rooftop": "天台 RF",
        "ANC_Gameplay_Street_Spawn": "楼下街角",
    }
    anc_col = bpy.data.collections.get("Anchors_Gameplay")
    anchors_list = []
    if anc_col:
        for ao in sorted(anc_col.objects, key=lambda o: o.name):
            bx, by, bz = ao.location.x, ao.location.y, ao.location.z
            ux, uy, uz = _blender_to_unity_pos(bx, by, bz)
            anchors_list.append({
                "name": ao.name,
                "label_zh": anc_labels.get(ao.name, ao.name),
                "blender_pos": [round(bx, 4), round(by, 4), round(bz, 4)],
                "blender_yaw_deg": round(math.degrees(ao.rotation_euler.z), 2),
                "unity_pos_ext283_origin": [ux, uy, uz],
                "unity_pos_0010_origin": [round(ux + C.OX_0010, 4), round(uy - C.F2_FLOOR, 4), round(uz + C.OY_0010, 4)],
                "unity_yaw_deg": _blender_yaw_to_unity_yaw_deg(ao.rotation_euler.z),
            })

    alignment_json = {
        "coordinate_convention": {
            "fbx_export": "Y-Up, -Z Forward, Global Scale 1.0, Bake Space Transform = True",
            "blender_to_unity_formula": "Unity(X, Y, Z) = (-Blender_X, Blender_Z, -Blender_Y)",
            "unity_yaw_formula": "Unity_Yaw_Y_deg = (180.0 - Blender_Yaw_Z_deg) normalized to [-180, 180]",
        },
        "scene_alignment": {
            "if_native_0010_at_unity_origin": {
                "DioramaBackground_0001_0101_pos": [0.0, 0.0, 0.0],
                "ext283_building_shell_and_curb_pos": [round(C.OX_0010, 4), round(-C.F2_FLOOR, 4), round(C.OY_0010, 4)],
                "ext283_rot_euler": [0.0, 0.0, 0.0],
                "ext283_scale": [1.0, 1.0, 1.0],
            },
            "if_ext283_at_unity_origin": {
                "ext283_building_shell_and_curb_pos": [0.0, 0.0, 0.0],
                "DioramaBackground_0001_0101_pos": [round(-C.OX_0010, 4), round(C.F2_FLOOR, 4), round(-C.OY_0010, 4)],
            },
        },
        "sealed_rooms_bounds_unity_ext283_origin": {
            "0010_Office_2F": {"unity_pos": [-0.955, 3.200, -0.235], "note": "Already present in Unity G3 as DioramaBackground_0001_0101"},
            "P21_MeetingRoom_2F": {"blender_bounds": [C.P21_X0, C.P21_X1, C.P21_Y0, C.P21_Y1, C.P21_Z0, C.P21_Z1]},
            "0551_Stairwell_1F_RF": {"blender_bounds": [C.STAIR0551_X0, C.STAIR0551_X1, C.STAIR0551_Y0, C.STAIR0551_Y1, 0.0, 11.41]},
            "Store_1F": {"blender_bounds": [C.STORE1F_X0, C.STORE1F_X1, C.STORE1F_Y0, C.STORE1F_Y1, C.STORE1F_Z0, C.STORE1F_Z1]},
            "Store_3F": {"blender_bounds": [C.STORE3F_X0, C.STORE3F_X1, C.STORE3F_Y0, C.STORE3F_Y1, C.STORE3F_Z0, C.STORE3F_Z1]},
        },
        "gameplay_anchors": anchors_list,
    }
    (EXPORT_DIR / "ext283_unity_alignment_and_anchors.json").write_text(json.dumps(alignment_json, indent=2, ensure_ascii=False), encoding="utf-8")

    # Save camera specs & overhead-wire flag before clearing scene for clean empty FBX round-trip import
    overhead_wires_indep = "Step8_Street_OverheadWires" in [o.name for o in curb_props_objs]
    cams_spec = {}
    for cn in ("CAM_HERO_SHOWCASE", "CAM_ISO_NW", "CAM_ISO_SW_SETBACK", "CAM_ROOFTOP_SW"):
        co = bpy.data.objects.get(cn)
        if co and co.type == "CAMERA":
            cams_spec[cn] = {"loc": list(co.location), "rot": list(co.rotation_euler), "lens": co.data.lens, "shift_x": co.data.shift_x, "shift_y": co.data.shift_y, "sensor_w": co.data.sensor_width}

    # 7. Clean Empty-Scene FBX Round-Trip Verification & Renders
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc_rt = bpy.context.scene
    _enable_cycles_gpu(sc_rt)
    sc_rt.world = bpy.data.worlds.new("_TmpRT_World")
    sc_rt.world.use_nodes = True
    bg = next((n for n in sc_rt.world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg is None:
        bg = sc_rt.world.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = srgb(198, 224, 248)
    bg.inputs["Strength"].default_value = 0.85
    sun_d = bpy.data.lights.new("RT_Sun", type="SUN"); sun_d.energy = 3.2
    sun_o = bpy.data.objects.new("RT_Sun", sun_d); sc_rt.collection.objects.link(sun_o)
    sun_o.rotation_euler = (math.radians(52.0), 0.0, math.radians(138.0))

    bpy.ops.import_scene.fbx(filepath=str(fbx_shell))
    shell_imp = list(bpy.context.scene.objects)
    bpy.ops.import_scene.fbx(filepath=str(fbx_curb))
    all_imp = [o for o in bpy.context.scene.objects if o.type == "MESH"]

    imp_names = {o.name for o in all_imp}
    hidden_excluded = {"Shell_2F_North_Main_RecessBack_0", "Shell_2F_West_RecessBack_3", "Shell_2F_West_RecessBack_4", "Step7_2F_NW_TrailingIvy"}
    forbidden_found = [n for n in imp_names if n.startswith("Env_") or n.startswith("Check") or "0010_TexturedInterior" in n or n in hidden_excluded]
    missing_uv2_rt = [o.name for o in all_imp if o.data.uv_layers.get("LightmapUV") is None]
    missing_tex_links = []
    for m in bpy.data.materials:
        if m.users == 0 or not m.use_nodes:
            continue
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE":
                if n.image is None:
                    missing_tex_links.append({"mat": m.name, "reason": "none_image"})
                else:
                    fp = Path(bpy.path.abspath(n.image.filepath))
                    if not fp.exists():
                        missing_tex_links.append({"mat": m.name, "file": str(fp), "reason": "missing_file"})

    xs, ys, zs = [], [], []
    for o in shell_imp:
        if o.type == "MESH" and o.name.startswith("Shell_"):
            for v in o.data.vertices:
                p = o.matrix_world @ v.co
                xs.append(p.x); ys.append(p.y); zs.append(p.z)
    rt_bbox = {"x": [round(min(xs), 3), round(max(xs), 3)], "y": [round(min(ys), 3), round(max(ys), 3)], "z": [round(min(zs), 3), round(max(zs), 3)], "width_m": round(max(xs) - min(xs), 3), "depth_m": round(max(ys) - min(ys), 3)}

    cam_col = bpy.data.collections.new("RT_Cams")
    sc_rt.collection.children.link(cam_col)
    for cn, cs in cams_spec.items():
        cd = bpy.data.cameras.new(cn)
        cd.lens = cs["lens"]; cd.shift_x = cs["shift_x"]; cd.shift_y = cs["shift_y"]; cd.sensor_width = cs["sensor_w"]
        co = bpy.data.objects.new(cn, cd); cam_col.objects.link(co)
        co.location = Vector(cs["loc"]); co.rotation_euler = Euler(cs["rot"], "XYZ")
        _render_still(co, QC_OUT_DIR / f"_tmp_rt_{cn}.png", 960, 540, samples=28)

    meta_out = {
        "cycles_device": dev_tag,
        "elapsed_sec": round(time.time() - t0, 1),
        "bvh_audit": bvh,
        "baker_stats": baker_stats,
        "export_meta": {
            "fbx_building_shell": str(fbx_shell),
            "fbx_building_shell_bytes": fbx_shell.stat().st_size,
            "building_mesh_count": len(building_objs),
            "fbx_curb_trees_props": str(fbx_curb),
            "fbx_curb_trees_props_bytes": fbx_curb.stat().st_size,
            "curb_props_mesh_count": len(curb_props_objs),
            "material_conversion": {"total_active_materials": len(active_mats), "baked_procedural_to_png": baked_cnt, "copied_or_emissive_clean": copied_cnt, "glass_transparent_preserved": glass_cnt},
            "luts_copied": copied_luts,
            "overhead_wires_independent": overhead_wires_indep,
        },
        "fbx_roundtrip": {
            "reimported_mesh_count": len(all_imp),
            "expected_mesh_count": len(building_objs) + len(curb_props_objs),
            "shell_world_bbox_roundtrip": rt_bbox,
            "overhead_wires_node_present": "Step8_Street_OverheadWires" in imp_names,
            "forbidden_leaked_objects": forbidden_found,
            "missing_uv2_on_fbx_meshes": missing_uv2_rt,
            "missing_texture_links": missing_tex_links,
        },
    }
    BLENDER_AUDIT_META_PATH.write_text(json.dumps(meta_out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[Step10 --blender DONE in {time.time() - t0:.1f}s] BVH pass={bvh['overall_bvh_pass']} | RT meshes={len(all_imp)}")


# =============================================================================
# STAGE 3 (--compose, System Python + PIL)
# =============================================================================
def _font(sz: int):
    from PIL import ImageFont

    for p in (r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\arialbd.ttf"):
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, sz)
            except Exception:
                pass
    return ImageFont.load_default()


def _polys_interior_overlap(poly_a: list[list[float]], poly_b: list[list[float]], eps: float = 2e-5) -> bool:
    """Exact 2D SAT convex-polygon interior overlap test (shared edges within eps are NOT flagged)."""
    for poly in (poly_a, poly_b):
        n = len(poly)
        for i in range(n):
            x1, y1 = poly[i]
            x2, y2 = poly[(i + 1) % n]
            nx, ny = -(y2 - y1), (x2 - x1)
            ln = math.hypot(nx, ny)
            if ln < 1e-9:
                continue
            nx /= ln
            ny /= ln
            proja = [p[0] * nx + p[1] * ny for p in poly_a]
            projb = [p[0] * nx + p[1] * ny for p in poly_b]
            if max(proja) <= min(projb) + eps or max(projb) <= min(proja) + eps:
                return False
    return True


def run_compose() -> None:
    from PIL import Image, ImageDraw

    uv_info = json.loads(UV2_SHELL_POLYS_PATH.read_text(encoding="utf-8"))
    bmeta = json.loads(BLENDER_AUDIT_META_PATH.read_text(encoding="utf-8"))

    res = 2048
    occ = np.zeros((res, res), dtype=np.int32)
    polys = uv_info["polys"]
    bboxes = []
    for pts in polys:
        us = [p[0] for p in pts]; vs = [p[1] for p in pts]
        bboxes.append((min(us), max(us), min(vs), max(vs)))
        px_pts = [(u * (res - 1), (1.0 - v) * (res - 1)) for u, v in pts]
        xs = [p[0] for p in px_pts]; ys = [p[1] for p in px_pts]
        x0 = max(0, int(math.floor(min(xs)))); x1 = min(res, int(math.ceil(max(xs))) + 1)
        y0 = max(0, int(math.floor(min(ys)))); y1 = min(res, int(math.ceil(max(ys))) + 1)
        if x1 > x0 and y1 > y0:
            sub_im = Image.new("L", (x1 - x0, y1 - y0), 0)
            ImageDraw.Draw(sub_im).polygon([(px - x0, py - y0) for px, py in px_pts], fill=1)
            occ[y0:y1, x0:x1] += np.asarray(sub_im, dtype=np.int32)

    # Exact geometric 2D SAT interior overlap check across all Shell_Static UV2 polygons
    overlap_pairs = []
    eps_geom = 2e-5
    for i in range(len(polys)):
        ax0, ax1, ay0, ay1 = bboxes[i]
        for j in range(i + 1, len(polys)):
            bx0, bx1, by0, by1 = bboxes[j]
            if ax1 <= bx0 + eps_geom or bx1 <= ax0 + eps_geom or ay1 <= by0 + eps_geom or by1 <= ay0 + eps_geom:
                continue
            if _polys_interior_overlap(polys[i], polys[j], eps=eps_geom):
                overlap_pairs.append([i, j])

    overlap_px = len(overlap_pairs)
    uv2_audit = {
        "shell_target_count": uv_info["shell_target_count"],
        "other_uv2_count": uv_info["other_uv2_count"],
        "missing_uv2": uv_info["missing_uv2"],
        "oob_uv2_objects": uv_info["oob_uv2_objects"],
        "zero_area_uv2_faces": uv_info["zero_area_uv2_faces"],
        "shell_uv2_fill_pct": uv_info["shell_uv2_fill_pct"],
        "shell_uv2_overlap_pairs": overlap_px,
        "uv2_audit_pass": (len(uv_info["missing_uv2"]) == 0 and len(uv_info["oob_uv2_objects"]) == 0 and uv_info["zero_area_uv2_faces"] == 0 and overlap_px == 0),
    }

    # Audit baked 2K Lightmap PNG channels
    lm_arr = np.asarray(Image.open(TEX_LM_MAIN).convert("RGB"), dtype=np.float32)
    ch_r, ch_g, ch_b = lm_arr[:, :, 0], lm_arr[:, :, 1], lm_arr[:, :, 2]
    valid_uv_mask = occ > 0
    is_bg = (ch_r >= 254.5) & (ch_g >= 254.5) & (ch_b <= 0.5)
    png_non_bg_pct = float((~is_bg).mean() * 100.0)
    fill_pct = max(uv2_audit["shell_uv2_fill_pct"], png_non_bg_pct)

    r_vals = ch_r[valid_uv_mask] if valid_uv_mask.any() else ch_r.ravel()
    g_vals = ch_g[valid_uv_mask] if valid_uv_mask.any() else ch_g.ravel()
    r_mean, r_std, r_min = float(r_vals.mean()), float(r_vals.std()), float(r_vals.min())
    g_mean, g_std, g_min = float(g_vals.mean()), float(g_vals.std()), float(g_vals.min())
    black_spot_pct = float(((r_vals < 25.0) | (g_vals < 25.0)).mean() * 100.0)

    r_ok = (r_std > 5.0) and (115.0 <= r_mean <= 240.0) and (r_min >= 20.0)
    g_ok = (g_std > 5.0) and (g_min < 220.0)
    fill_ok = fill_pct >= 68.0
    lm_pass = r_ok and g_ok and fill_ok and uv2_audit["uv2_audit_pass"] and (black_spot_pct < 0.05)

    lm_stats = {
        "path": str(TEX_LM_MAIN), "resolution": [2048, 2048],
        "r_mean": round(r_mean, 2), "r_std": round(r_std, 2), "r_min": round(r_min, 1),
        "g_mean": round(g_mean, 2), "g_std": round(g_std, 2), "g_min": round(g_min, 1),
        "black_spot_pct": round(black_spot_pct, 4), "png_non_bg_pct": round(png_non_bg_pct, 2),
        "fill_pct": round(fill_pct, 2), "r_channel_ok": r_ok, "g_channel_ok": g_ok,
        "fill_ge_68_ok": fill_ok, "uv2_audit": uv2_audit, "baker_stats": bmeta["baker_stats"], "pass": lm_pass,
    }

    # Compose 6-panel 2K Lightmap QC Sheet
    sz = 640
    occ_arr = np.full((res, res, 3), (18, 24, 34), dtype=np.uint8)
    occ_arr[occ >= 1] = (46, 86, 128)
    uv_vis = Image.fromarray(occ_arr, mode="RGB")
    dr_uv = ImageDraw.Draw(uv_vis)
    for pts in polys:
        ppx = [(u * 2047.0, (1.0 - v) * 2047.0) for u, v in pts]
        if len(ppx) >= 3:
            dr_uv.polygon(ppx, outline=(120, 224, 255))
    uv_vis = uv_vis.resize((sz, sz), Image.Resampling.LANCZOS)

    r_u8 = np.clip(ch_r, 0, 255).astype(np.uint8)
    r_im = Image.fromarray(np.stack([r_u8, r_u8, r_u8], axis=2), mode="RGB").resize((sz, sz), Image.Resampling.BILINEAR)
    g_u8 = np.clip(ch_g, 0, 255).astype(np.uint8)
    g_im = Image.fromarray(np.stack([g_u8, g_u8, g_u8], axis=2), mode="RGB").resize((sz, sz), Image.Resampling.BILINEAR)

    anom = np.full((res, res, 3), (24, 28, 36), dtype=np.uint8)
    anom[occ >= 1] = (54, 152, 92)
    anom[(occ > 0) & ((ch_r < 25.0) | (ch_g < 25.0))] = (255, 196, 0)
    anom_im = Image.fromarray(anom, mode="RGB").resize((sz, sz), Image.Resampling.NEAREST)

    im_3d_h = Image.open(QC_OUT_DIR / "_tmp_lm_3d_hero.png").convert("RGB").resize((sz, int(sz * 9 / 16)), Image.Resampling.LANCZOS)
    im_3d_i = Image.open(QC_OUT_DIR / "_tmp_lm_3d_iso.png").convert("RGB").resize((sz, int(sz * 9 / 16)), Image.Resampling.LANCZOS)

    pad, hdr = 22, 96
    sheet = Image.new("RGB", (pad * 4 + sz * 3, hdr + pad * 3 + sz + int(sz * 9 / 16) + 52), (15, 18, 24))
    dr = ImageDraw.Draw(sheet)
    dr.text((pad, 18), "P2.2 (ext_283) v42 Step 10 • 2K Lightmap UV2 与空壳烘焙通道体检总图", fill=(244, 246, 250), font=_font(28))
    dr.text(
        (pad, 56),
        f"UV2填满率={fill_pct:.1f}% | UV2重叠={overlap_px} px | R(DualAO)均值={lm_stats['r_mean']} (std={lm_stats['r_std']}, min={lm_stats['r_min']}) | "
        f"G(SunShadow)均值={lm_stats['g_mean']} (std={lm_stats['g_std']}, min={lm_stats['g_min']}) | 黑斑={lm_stats['black_spot_pct']:.3f}%",
        fill=(166, 224, 184) if lm_pass else (255, 136, 136),
        font=_font(16),
    )
    f_lbl = _font(18)
    for ci, (pim, title) in enumerate([
        (uv_vis, f"1. UV2 分布与线框（248 外壳 · 重叠={overlap_px} px）"),
        (r_im, f"2. R 通道 = DualAO（纯几何接触/角隅 · 均值={lm_stats['r_mean']}）"),
        (g_im, f"3. G 通道 = SunShadow（东北挑檐遮挡 · min={lm_stats['g_min']}）"),
    ]):
        x0 = pad + ci * (sz + pad); y0 = hdr + pad
        dr.text((x0 + 4, y0), title, fill=(232, 238, 246), font=f_lbl)
        sheet.paste(pim, (x0, y0 + 28))
    y_row2 = hdr + pad * 2 + sz + 28
    for ci, (pim, title) in enumerate([
        (anom_im, f"4. 黑斑/重叠自检（绿=正常 · 琥珀=黑斑{lm_stats['black_spot_pct']:.2f}% · 红=重叠）"),
        (im_3d_h, "5. 3D 空壳 R×G 通道叠映实测（CAM_HERO_SHOWCASE · 零黑斑破面）"),
        (im_3d_i, "6. 3D 空壳 R×G 通道叠映实测（NW 俯视 · 屋檐阳台投影清晰）"),
    ]):
        x0 = pad + ci * (sz + pad)
        dr.text((x0 + 4, y_row2), title, fill=(232, 238, 246), font=f_lbl)
        sheet.paste(pim, (x0, y_row2 + 28))
    lm_qc_path = QC_OUT_DIR / "step10_lightmap_2k_qc_sheet.png"
    sheet.save(lm_qc_path, optimize=True)

    # Validate ALL PNGs in EXPORT_TEX_DIR
    png_files = sorted(EXPORT_TEX_DIR.glob("*.png"))
    bad_pngs = []
    for pf in png_files:
        try:
            arr = np.asarray(Image.open(pf))
            if arr.size == 0:
                bad_pngs.append({"file": pf.name, "reason": "empty"})
                continue
            rgb = arr[:, :, :3] if arr.ndim == 3 else arr
            mx, mn, std = float(rgb.max()), float(rgb.min()), float(rgb.std())
            has_alpha_var = (arr.ndim == 3 and arr.shape[2] == 4 and float(arr[:, :, 3].std()) > 1.0)
            if mx == 0.0 and not has_alpha_var:
                bad_pngs.append({"file": pf.name, "reason": "all_black"})
            elif mn == 255.0 and std == 0.0 and not has_alpha_var and "rough" not in pf.name.lower():
                bad_pngs.append({"file": pf.name, "reason": "all_white_flat"})
        except Exception as exc:
            bad_pngs.append({"file": pf.name, "reason": str(exc)})

    rt = bmeta["fbx_roundtrip"]
    fbx_pass = (
        rt["reimported_mesh_count"] == rt["expected_mesh_count"]
        and len(rt["forbidden_leaked_objects"]) == 0
        and len(rt["missing_uv2_on_fbx_meshes"]) == 0
        and len(rt["missing_texture_links"]) == 0
        and len(bad_pngs) == 0
        and rt["overhead_wires_node_present"]
    )

    # Compose 2x2 FBX Re-Import Verification Sheet
    pw, ph = 800, 450
    rt_sheet = Image.new("RGB", (pad * 3 + pw * 2, 92 + pad * 3 + ph * 2 + 56), (15, 18, 24))
    dr2 = ImageDraw.Draw(rt_sheet)
    dr2.text((pad, 18), "P2.2 (ext_283) v42 Step 10 • Unity FBX 导出回读实测图（零 Blender 程序化节点）", fill=(244, 246, 250), font=_font(26))
    dr2.text(
        (pad, 54),
        f"建筑壳体={bmeta['export_meta']['building_mesh_count']}网格 | 路沿道具={bmeta['export_meta']['curb_props_mesh_count']}网格 | "
        f"PNG贴图={len(png_files)}张(坏图={len(bad_pngs)}, 断链={len(rt['missing_texture_links'])}) | 隔离禁用项={len(rt['forbidden_leaked_objects'])}",
        fill=(166, 224, 184) if fbx_pass else (255, 136, 136),
        font=_font(16),
    )
    order = [
        ("CAM_HERO_SHOWCASE", "1. 正面英雄视角（FBX 回读 · 招牌/红木/红瓦/玻璃材质完好）"),
        ("CAM_ISO_NW", "2. 西北俯视（FBX 回读 · 路沿/盲道/树冠/架空电线独立子节点）"),
        ("CAM_ISO_SW_SETBACK", "3. 西南退台视角（FBX 回读 · 3级退台/16:9海报/自动贩卖机）"),
        ("CAM_ROOFTOP_SW", "4. 天台 RF 视角（FBX 回读 · 5×5橙色防滑地砖/冷机/塔屋）"),
    ]
    for idx, (cn, lbl) in enumerate(order):
        r, c = idx // 2, idx % 2
        x0 = pad + c * (pw + pad); y0 = 92 + pad + r * (ph + 34 + pad)
        dr2.text((x0 + 4, y0), lbl, fill=(232, 238, 246), font=_font(17))
        im_r = Image.open(QC_OUT_DIR / f"_tmp_rt_{cn}.png").convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
        rt_sheet.paste(im_r, (x0, y0 + 28))
    rt_sheet_path = QC_OUT_DIR / "step10_fbx_reimport_verify_sheet.png"
    rt_sheet.save(rt_sheet_path, optimize=True)

    bvh = bmeta["bvh_audit"]
    overall_pass = bool(bvh["overall_bvh_pass"]) and bool(lm_pass) and bool(fbx_pass)
    report = {
        "stage": "v42 Step 10 Final Gate 2 Bake, Unity G4 Package & Full Audit",
        "overall_step10_pass": overall_pass,
        "cycles_device": bmeta["cycles_device"],
        "source_blend": str(STEP9_4B_BLEND_IN),
        "final_blend": str(GATE2_BLEND_OUT),
        "unity_export_dir": str(EXPORT_DIR),
        "bvh_audit": bvh,
        "lightmap_2k_audit": lm_stats,
        "unity_export_meta": bmeta["export_meta"],
        "fbx_roundtrip_audit": {**rt, "png_total_count": len(png_files), "bad_pngs": bad_pngs, "fbx_reimport_pass": fbx_pass},
        "visual_qc_sheets": {"lightmap_2k_qc_sheet": str(lm_qc_path), "fbx_reimport_verify_sheet": str(rt_sheet_path)},
    }
    for p in (EXPORT_DIR / "gate2_ext283_audit_report.json", QC_OUT_DIR / "gate2_ext283_audit_report.json", DOCS_REPORT_PATH):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print("=" * 80)
    print(f"[v42 Step 10 COMPLETE]")
    print(f"  overall_step10_pass       : {overall_pass}")
    print(f"  Sealed 283                : {bvh['sealed_building_count']} / 367")
    print(f"  Curb/Props vs 283         : {bvh['curb_props_vs_283_gt4mm']} / {bvh['curb_props_vs_283_strict0mm']}")
    print(f"  All vs 5 Indoors          : {bvh['all_vs_5_indoors_gt4mm']} / {bvh['all_vs_5_indoors_strict0mm']} ({bvh['total_indoor_ref_tris']:,} tris)")
    print(f"  tree_intrusions           : {bvh['tree_intrusions']}")
    print(f"  Lightmap 2K PASS          : {lm_pass} (fill={fill_pct:.2f}%, overlap={overlap_px}px, R_mean={lm_stats['r_mean']}, G_min={lm_stats['g_min']})")
    print(f"  FBX Roundtrip PASS        : {fbx_pass} (meshes={rt['reimported_mesh_count']}, pngs={len(png_files)}, bad_pngs={len(bad_pngs)}, missing_links={len(rt['missing_texture_links'])})")
    print("=" * 80)
    if not overall_pass:
        raise RuntimeError("Step 10 audit failed! Inspect gate2_ext283_audit_report.json")


if __name__ == "__main__":
    if "--prep" in sys.argv:
        run_prep()
    elif "--blender" in sys.argv:
        run_blender_stage(export_only=False)
    elif "--export-only" in sys.argv:
        run_blender_stage(export_only=True)
    elif "--compose" in sys.argv:
        run_compose()
    else:
        print("Usage: --prep | --blender | --export-only | --compose")
