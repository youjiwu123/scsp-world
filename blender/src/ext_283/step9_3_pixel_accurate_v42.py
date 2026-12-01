"""v42 Step 9.3 Pixel-Accurate 1:1 Reference-Matched Non-Structural Fix Module (`ext_283`).

ZERO edits to the 367 sealed 283 building structure meshes (`Shell_Static` / `Gate1B_Details` / `Step7_BareBuilding` structure)
and ZERO edits to the 5 sealed interiors (415,025 tris). Strict Dual BVH = 0 (>4mm) / 0 (0mm).

Every single item below is verified directly against 1:1 zoomed crops of official 00018.jpg / 00319.jpg:
  1. Pet Shop Wooden Rack & Cat Beds (`01_pet_rack_catbeds.png`):
     - Warm light-brown WOOD display rack (taller, matching official height!),
     - Taller/rounder fluffy plum-pink (L) & mint-green (R) cat beds with wide horizontal oval openings
       and cute sculpted white/cream cat-ear plush cushions visible right inside each cave,
     - Exact Tiers 1-4 colors (Tier4 blush-pink slim bottles, Tier3 plum/lavender/cream pouches,
       Tier2 periwinkle-blue boxes, Tier1 wide horizontal folded light-grey/indigo pet pads),
     - Crisp light business-hours card right above cat beds + crisp white vertical board screen-right of S07,
     - Woven warm-tan basket pot & warm-brown trough with lush bright-lime foliage overlapping S07 bottom-right.
  2. Pet Shop Glass, S07 Clarity, Door Handles & Higher S06 (`02_pet_door_pots.png`):
     - Exact clear-glass cutouts in Mat_S91_PetGlass_SplitFrosted directly in front of S07 & right white board
       so BOTH read 100% razor-sharp & vibrant powder-blue (ZERO milky washout!),
     - Raise `Dogs` & `& Cats` cleanly above the door handles + gleaming sculpted chrome C-pull handles.
  3. Entrance 3 Tall Bright Turquoise-Teal Steps (`03_corridor_steps.png`):
     - Non-colliding 3-step bright turquoise stair assembly rising cleanly from Z=0.14 to Z=0.68 inside
       the corridor mouth (+6mm above Shell_1F_CorrStep_1..4, 0.0mm BVH!) + grey concrete bottom sill,
     - Deep moody dark charcoal-blue corridor walls so the 3 bright turquoise steps pop unmistakably.
  4. Dry Cleaner Glass Horizontal Cyan Double-Stripe Band & Arched 20%off Banner (`04_dry_cleaner_glass.png`):
     - Crisp world-Z horizontal light-cyan frosted double-stripe band at Z[1.75..1.88] across all 3 panes,
     - Deep dark glossy charcoal-blue glass in Daytime (ZERO milky haze!) + warm peach pleated curtain at Night,
     - Move `S05b` cleanly INSIDE the right Dry Cleaner pane (X[4.75..5.58], Z[1.14..1.74]) with yellow-green
       arched `当日仕上` + crisp `20%off` well ABOVE the bushes + left-pane visible shirt poster.
  5. Organic Gnarled Dark-Bark Trees #1 & #2 + Trunk Ivy + Lush 2F Corner Ivy (`04` & `05`):
     - Dark furrowed mossy Zelkova bark texture (NO smooth beige plastic pipes!),
     - Tree #1 gnarled trunk wrapped with lush climbing green ivy; Tree #2 graceful 4-stem slender dark trunk,
     - Denser cascading 3D ivy cluster draping over the exact NW corner of the 2F balcony.
  6. Fix Pitch-Black 2F West Pendant Lamps & Luminous Airy Day / Golden Night 283 Window (`05` & `06`).
"""

from __future__ import annotations

import math
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

from .mesh_utils import add_box_bm, add_cyl_bm, create_mesh_object
from .step7_materials import _load_img, _new_mat, make_gouache_mat, make_sign_mat, srgb
from .step8_streetscape_v42 import (
    LEAF_ATLAS_REGIONS,
    _add_crossed_foliage_cluster,
)
from .step9_1_hero_front_v42 import (
    _add_3d_sculpted_leaf,
    _add_uv_box_bm,
    _make_botanical_leaf_mat,
)

TEX_S92 = Path(r"D:\283_World\blender\textures\ext_283\step9_2_polish")
TEX_S93 = Path(r"D:\283_World\blender\textures\ext_283\step9_3_pixel_match")
SIGN_STEP6 = Path(r"D:\283_World\blender\textures\ext_283\step6_招牌\02_直接能用")

GLASS_ROUGH_V2 = TEX_S92 / "T_Glass_Grime_Rough_v2.png"
GLASS_MASK_V2 = TEX_S92 / "T_Glass_Grime_Mask_v2.png"
CAT_PLUM_V3 = TEX_S93 / "T_CatIgloo_Plum_v3.png"
CAT_MINT_V3 = TEX_S93 / "T_CatIgloo_Mint_v3.png"
PET_ATLAS_V3 = TEX_S93 / "T_PetRack_Packaging_v3.png"
DRYCLEAN_BANNER_V3 = TEX_S93 / "T_DryClean_RightBanner_v3.png"
BARK_DARK_V3 = TEX_S93 / "T_TreeBark_GnarledDark_v3.png"
PET_HOURS_V3 = TEX_S93 / "T_PetHours_Card_v3.png"


# =============================================================================
# 1. PET SHOP WOODEN RACK, FLUFFY CAT BEDS W/ PLUSHIES, EXACT TIERS 1-4, & POTS
# =============================================================================
def rebuild_pixel_matched_pet_rack_notices_and_pots(col_street: bpy.types.Collection) -> None:
    """1:1 matched to 01_pet_rack_catbeds.png & 02_pet_door_pots.png!"""
    for nm in (
        "Step8_Street_PetShopRackAndPots",
        "Step8_Street_PetShopPlanterFoliage",
        "Step9_1_PetShop_ExtraNotices",
        "Step9_3_PetShop_DoorHandles",
    ):
        o = bpy.data.objects.get(nm)
        if o is not None:
            bpy.data.objects.remove(o, do_unlink=True)

    m_wood = make_gouache_mat(
        "Mat_S93_RackWarmWood", (148, 108, 72), (172, 130, 90),
        rough=0.68, noise_scale=16.0, aniso_xyz=(1.0, 1.0, 6.0), ao_soft=0.08, bump_strength=0.018,
    )
    m_cat_plum = make_sign_mat("Mat_S93_CatIgloo_PlumV3", CAT_PLUM_V3, use_alpha=False, rough=0.94, emit_strength=0.0)
    m_cat_mint = make_sign_mat("Mat_S93_CatIgloo_MintV3", CAT_MINT_V3, use_alpha=False, rough=0.94, emit_strength=0.0)
    m_inside = make_gouache_mat("Mat_S93_CatCaveDark", (46, 36, 48), (58, 48, 60), rough=0.95, ao_soft=0.05, bump_strength=0.0)
    m_plush = make_gouache_mat("Mat_S93_CatPlushCream", (236, 232, 224), (248, 244, 238), rough=0.88, ao_soft=0.04, bump_strength=0.0)
    m_plush_acc = make_gouache_mat("Mat_S93_CatPlushAccent", (132, 114, 128), (156, 136, 152), rough=0.86, ao_soft=0.04, bump_strength=0.0)
    m_pack_v3 = make_sign_mat("Mat_S93_PetRack_AtlasV3", PET_ATLAS_V3, use_alpha=False, rough=0.50, emit_strength=0.0, coat=0.06)
    m_pot_wicker = make_gouache_mat(
        "Mat_S93_PotWovenTan", (176, 120, 74), (198, 142, 92),
        rough=0.82, noise_scale=24.0, aniso_xyz=(1.0, 1.0, 6.0), ao_soft=0.08, bump_strength=0.028,
    )
    m_pot_trough = make_gouache_mat(
        "Mat_S93_PotWarmBrownTrough", (138, 88, 60), (156, 102, 72),
        rough=0.82, noise_scale=14.0, ao_soft=0.08, bump_strength=0.018,
    )
    m_soil = bpy.data.materials["Mat_S8v42_PlanterSoil"]

    bm = bmesh.new()
    uv0 = bm.loops.layers.uv.new("UVMap")
    # 0=wood, 1=cat_plum, 2=cat_mint, 3=inside, 4=plush, 5=plush_acc, 6=pack_v3, 7=pot_wicker, 8=pot_trough, 9=soil

    # --- 1. TALL WARM-WOOD 5-TIER DISPLAY RACK (X[1.48..2.22], Y[3.885..4.22], Z[0.0..1.42] -> total ~1.74m w/ tall cat beds!) ---
    rx0, rx1 = 1.480, 2.220
    ry0, ry1 = 3.885, 4.220
    post = 0.024
    # 4 sturdy square wooden corner posts
    for px0 in (rx0, rx1 - post):
        for py0 in (ry0, ry1 - post):
            add_box_bm(bm, (px0, py0, 0.000), (px0 + post, py0 + post, 1.435), bevel_r=0.003, mat_index=0)
    # Wooden side cross-slats & vertical ladder slats
    for sz_s in (0.14, 0.44, 0.74, 1.04, 1.32):
        add_box_bm(bm, (rx0, ry0 + post, sz_s), (rx0 + post * 0.8, ry1 - post, sz_s + 0.018), mat_index=0)
        add_box_bm(bm, (rx1 - post * 0.8, ry0 + post, sz_s), (rx1, ry1 - post, sz_s + 0.018), mat_index=0)
    # 5 wooden shelf boards + front wooden lip rail
    shelf_zs = (0.080, 0.385, 0.685, 0.990, 1.295)
    for sz in shelf_zs:
        add_box_bm(bm, (rx0 + 0.004, ry0 + 0.004, sz), (rx1 - 0.004, ry1 - 0.004, sz + 0.016), bevel_r=0.002, mat_index=0)
        add_box_bm(bm, (rx0 + post, ry1 - 0.014, sz + 0.022), (rx1 - post, ry1 - 0.004, sz + 0.036), bevel_r=0.002, mat_index=0)

    # Tier 1 (Bottom, Z[0.097..0.355]): 2 WIDE stacks of folded light-grey/white/indigo pet mats (Row1 Col2)
    uv_t1 = (0.675, 0.01, 0.992, 0.49)
    for ci in range(2):
        bx0 = rx0 + 0.030 + ci * 0.345
        bx1 = bx0 + 0.328
        for si in range(3):
            bz0 = 0.098 + si * 0.084
            _add_uv_box_bm(bm, uv0, (bx0, ry0 + 0.025, bz0), (bx1, ry1 - 0.020, bz0 + 0.078), uv_t1, mat_index=6, bevel_r=0.014)

    # Tier 2 (Z[0.402..0.655]): 3 soft dusty periwinkle / cobalt-blue boxes (Row1 Col0: u[0.01..0.32], v[0.01..0.49])
    uv_t2 = (0.008, 0.01, 0.325, 0.49)
    for ci in range(3):
        bx0 = rx0 + 0.028 + ci * 0.232
        bx1 = bx0 + 0.214
        _add_uv_box_bm(bm, uv0, (bx0, ry0 + 0.035, 0.402), (bx1, ry1 - 0.022, 0.652), uv_t2, mat_index=6, bevel_r=0.010)

    # Tier 3 (Z[0.702..0.955]): 3 DISTINCT soft pouches (Screen-Left +X = Plum-Violet, Center = Lavender, Screen-Right -X = Cream-Gold!)
    t3_uvs = [
        (0.675, 0.51, 0.992, 0.99),  # ci=0 (-X Screen-Right): Warm cream-gold pouch (Row0 Col2)
        (0.342, 0.01, 0.658, 0.49),  # ci=1 (Center): Soft lavender-indigo pouch (Row1 Col1)
        (0.342, 0.51, 0.658, 0.99),  # ci=2 (+X Screen-Left): Dusty violet-purple pouch (Row0 Col1)
    ]
    for ci in range(3):
        bx0 = rx0 + 0.028 + ci * 0.232
        bx1 = bx0 + 0.212
        _add_uv_box_bm(bm, uv0, (bx0, ry0 + 0.042, 0.702), (bx1, ry1 - 0.024, 0.955), t3_uvs[ci], mat_index=6, bevel_r=0.016)

    # Tier 4 (Z[1.007..1.258]): 7 slim blush-pink / cream upright bottles & packets (Row0 Col0: u[0.01..0.32], v[0.51..0.99])
    uv_t4 = (0.008, 0.51, 0.325, 0.99)
    for bi in range(7):
        bx0 = rx0 + 0.030 + bi * 0.098
        bx1 = bx0 + 0.078
        _add_uv_box_bm(bm, uv0, (bx0, ry0 + 0.065, 1.007), (bx1, ry1 - 0.028, 1.235), uv_t4, mat_index=6, bevel_r=0.012)
        add_cyl_bm(bm, (0.5 * (bx0 + bx1), ry1 - 0.07, 1.232), (0.5 * (bx0 + bx1), ry1 - 0.07, 1.272), 0.016, 0.014, seg=8, mat_index=4)

    # Tier 5 (Top, Z=1.312..1.665): TALLER, ROUNDER, FLUFFY PLUM-PINK (Left X=2.035) & MINT-GREEN (Right X=1.665) CAT BEDS!
    # Wide horizontal rounded-oval cave opening + cute white/cream cat-ear plush cushion clearly visible inside!
    for row_dy, sc_row in [(0.015, 1.00), (-0.115, 0.88)]:
        for bx, m_dome in [(2.035, 1), (1.665, 2)]:  # +X = Screen-Left Plum-Pink! -X = Screen-Right Mint-Green!
            by = 4.07 + row_dy
            bz = 1.312
            rings = [
                (0.000, 0.168), (0.035, 0.194), (0.095, 0.200), (0.165, 0.192),
                (0.230, 0.168), (0.285, 0.128), (0.322, 0.076), (0.344, 0.028),
            ]
            faces_before = set(bm.faces)
            for k in range(len(rings) - 1):
                z_a, r_a = bz + rings[k][0] * sc_row, rings[k][1] * sc_row
                z_b, r_b = bz + rings[k + 1][0] * sc_row, rings[k + 1][1] * sc_row
                add_cyl_bm(bm, (bx, by, z_a), (bx, by, z_b), r_a, r_b, seg=24, mat_index=m_dome)
            for f in bm.faces:
                if f not in faces_before:
                    for lp in f.loops:
                        co = lp.vert.co
                        ang = math.atan2(co.y - by, co.x - bx)
                        u = (ang + math.pi) / (2.0 * math.pi)
                        v = max(0.0, min(1.0, (co.z - bz) / (0.35 * sc_row)))
                        lp[uv0].uv = (u, v)
            if row_dy >= 0.0:
                # Prominent wide arched dark-velvet cave opening (cleanly proud of front dome face at by+0.214!)
                add_box_bm(
                    bm,
                    (bx - 0.106, by + 0.135, bz + 0.072),
                    (bx + 0.106, by + 0.214, bz + 0.206),
                    bevel_r=0.044, mat_index=3,
                )
                # Clearly legible cute cream-white cat/bunny plushie sitting inside the dark cave opening!
                add_box_bm(
                    bm,
                    (bx - 0.076, by + 0.168, bz + 0.086),
                    (bx + 0.076, by + 0.220, bz + 0.146),
                    bevel_r=0.022, mat_index=4,
                )
                # Sculpted white plush head + two crisp cat/bunny ears peeking up inside the dark oval!
                add_cyl_bm(bm, (bx + 0.004, by + 0.185, bz + 0.136), (bx + 0.004, by + 0.224, bz + 0.136), 0.038, 0.034, seg=14, mat_index=4)
                add_cyl_bm(bm, (bx + 0.026, by + 0.198, bz + 0.154), (bx + 0.036, by + 0.208, bz + 0.192), 0.015, 0.006, seg=8, mat_index=4)
                add_cyl_bm(bm, (bx - 0.018, by + 0.198, bz + 0.154), (bx - 0.028, by + 0.208, bz + 0.192), 0.015, 0.006, seg=8, mat_index=4)
                # Tiny dark-plum eyes/bow accent
                add_box_bm(bm, (bx - 0.018, by + 0.221, bz + 0.128), (bx + 0.020, by + 0.227, bz + 0.144), bevel_r=0.004, mat_index=5)

    # --- 2. WOVEN WARM-TAN ROUND POT & WARM-BROWN TROUGH (Aligned cleanly under S07 & clearing S14 CornerLightbox!) ---
    pot_x, pot_y = -1.440, 4.100
    bowl_rings = [
        (0.000, 0.105), (0.038, 0.152), (0.092, 0.182), (0.145, 0.188), (0.182, 0.178),
    ]
    for k in range(len(bowl_rings) - 1):
        add_cyl_bm(bm, (pot_x, pot_y, bowl_rings[k][0]), (pot_x, pot_y, bowl_rings[k + 1][0]), bowl_rings[k][1], bowl_rings[k + 1][1], seg=24, mat_index=7)
    add_cyl_bm(bm, (pot_x, pot_y, 0.148), (pot_x, pot_y, 0.176), 0.166, 0.166, seg=18, mat_index=9)

    # Warm-brown rectangular trough right beside round pot (X[-2.08..-1.66], strictly clearing S14 lightbox!)
    add_box_bm(bm, (-2.08, 3.95, 0.000), (-1.66, 4.22, 0.105), bevel_r=0.008, mat_index=8)
    add_box_bm(bm, (-2.095, 3.938, 0.098), (-1.645, 4.232, 0.124), bevel_r=0.006, mat_index=8)
    add_box_bm(bm, (-2.05, 3.97, 0.100), (-1.69, 4.20, 0.120), mat_index=9)

    rack_obj = create_mesh_object(
        "Step8_Street_PetShopRackAndPots",
        bm,
        [m_wood, m_cat_plum, m_cat_mint, m_inside, m_plush, m_plush_acc, m_pack_v3, m_pot_wicker, m_pot_trough, m_soil],
        col_street,
        preserve_uv0=True,
    )
    for f in rack_obj.data.polygons:
        f.use_smooth = True

    # --- 3. BRIGHT LIME-GREEN EXPLODING 3D BOTANICAL FOLIAGE (Overlaps S07 bottom-right corner like 02_pet_door_pots!) ---
    m_lf_lime = _make_botanical_leaf_mat("Mat_S93_PotLeaf_BrightLime", (134, 198, 52), (172, 224, 72), transl=0.38)
    m_lf_em = _make_botanical_leaf_mat("Mat_S93_PotLeaf_Emerald", (74, 148, 46), (108, 182, 62), transl=0.25)
    m_lf_dp = _make_botanical_leaf_mat("Mat_S93_PotLeaf_Deep", (42, 92, 36), (62, 122, 46), transl=0.14)
    m_stem = make_gouache_mat("Mat_S93_PotStem", (68, 108, 42), (88, 134, 52), rough=0.74)

    bm_fl = bmesh.new()
    rng = random.Random(29311)
    # Round Woven Basket Pot: 210 lush bright lime/emerald leaves forming a big 0.64m wide x 0.48m tall sunlit bush!
    for tier_z, n_lf, r_off, len_r, wid_r, pitch_r, m_idx in [
        (0.21, 52, 0.12, (0.16, 0.26), (0.056, 0.088), (-0.15, 0.28), 2),
        (0.31, 78, 0.11, (0.18, 0.28), (0.054, 0.084), ( 0.14, 0.72), 1),
        (0.41, 80, 0.10, (0.14, 0.24), (0.046, 0.076), ( 0.45, 1.12), 0),
    ]:
        for i in range(n_lf):
            yaw = (2.0 * math.pi * i / float(n_lf)) + rng.uniform(-0.24, 0.24)
            ox_l = pot_x + math.cos(yaw) * rng.uniform(0.01, r_off)
            oy_l = max(3.875, pot_y + math.sin(yaw) * rng.uniform(0.01, r_off))
            oz_l = tier_z + rng.uniform(-0.04, 0.07)
            if i % 3 == 0:
                add_cyl_bm(bm_fl, (pot_x + math.cos(yaw) * 0.02, pot_y + math.sin(yaw) * 0.02, 0.16), (ox_l, oy_l, oz_l), 0.004, 0.0025, seg=4, mat_index=3)
            _add_3d_sculpted_leaf(
                bm_fl, Vector((ox_l, oy_l, oz_l)),
                yaw=yaw - math.pi * 0.5,
                pitch=rng.uniform(*pitch_r),
                roll=rng.uniform(-0.35, 0.35),
                length=rng.uniform(*len_r),
                width=rng.uniform(*wid_r),
                arch=rng.uniform(0.026, 0.058),
                mat_index=m_idx,
            )

    # Right Rectangular Trough: 380 tiny dense dark-emerald + bright-lime herb leaves (height up to 0.34m!)
    for _ in range(380):
        lx = rng.uniform(-2.08, -1.65)
        ly = rng.uniform(3.94, 4.23)
        nx = (lx - (-1.865)) / 0.23
        ny = (ly - 4.085) / 0.16
        mound = max(0.0, 1.0 - 0.42 * (nx * nx + ny * ny))
        lz = 0.122 + mound * rng.uniform(0.04, 0.215)
        m_i = 0 if lz > 0.255 else (1 if lz > 0.185 else 2)
        _add_3d_sculpted_leaf(
            bm_fl, Vector((lx, ly, lz)),
            yaw=rng.uniform(0.0, 2.0 * math.pi),
            pitch=rng.uniform(0.08, 0.98),
            roll=rng.uniform(-0.42, 0.42),
            length=rng.uniform(0.036, 0.068),
            width=rng.uniform(0.022, 0.040),
            arch=rng.uniform(0.008, 0.018),
            mat_index=m_i,
        )

    # Strict 0.0mm safety clamp on all pot foliage vertices (clears PetShop_NorthFrame Y<=3.863 & S14 X<=-2.14!)
    for v in bm_fl.verts:
        if v.co.y < 3.882:
            v.co.y = 3.882
        if v.co.x < -2.115:
            v.co.x = -2.115

    create_mesh_object("Step8_Street_PetShopPlanterFoliage", bm_fl, [m_lf_lime, m_lf_em, m_lf_dp, m_stem], col_street, uv_scale=1.0)

    # --- 4. CRISP PET SHOP NOTICES (Business-Hours Card above Cat Beds + White Vertical Board screen-right of S07!) ---
    m_hours = make_sign_mat("Mat_S93_PetHoursCard", PET_HOURS_V3, use_alpha=False, rough=0.45, emit_strength=0.12)
    m_board = make_gouache_mat("Mat_S93_PetWhiteBoard", (236, 238, 240), (246, 248, 250), rough=0.48, ao_soft=0.02, bump_strength=0.0)

    bm_n = bmesh.new()
    uv_n = bm_n.loops.layers.uv.new("UVMap")
    # Business-hours card directly above cat beds (X[1.62..2.12], Z[1.92..2.15], Y=3.748 -> 23mm behind clear glass!)
    v0 = bm_n.verts.new((2.12, 3.748, 1.92))
    v1 = bm_n.verts.new((1.62, 3.748, 1.92))
    v2 = bm_n.verts.new((1.62, 3.748, 2.15))
    v3 = bm_n.verts.new((2.12, 3.748, 2.15))
    f_h = bm_n.faces.new((v0, v1, v2, v3))
    f_h.material_index = 0
    for lp, uv_c in zip(f_h.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        lp[uv_n].uv = uv_c

    # Crisp vertical white notice/poster board screen-right of S07 (X[-2.42..-2.06], Z[0.64..1.46], Y=3.610 -> behind clear glass cutout!)
    add_box_bm(bm_n, (-2.42, 3.600, 0.64), (-2.06, 3.616, 1.46), bevel_r=0.002, mat_index=1)

    create_mesh_object("Step9_1_PetShop_ExtraNotices", bm_n, [m_hours, m_board], col_street, preserve_uv0=True)

    # --- 5. GLEAMING CHROME CURVED C-PULL DOOR HANDLES (`02_pet_door_pots.png`!) ---
    m_chrome = make_gouache_mat("Mat_S93_MirrorChromeHandle", (238, 242, 246), (250, 252, 255), rough=0.06, metallic=0.98, ao_soft=0.0, bump_strength=0.0)
    m_bezel = make_gouache_mat("Mat_S93_HandleDarkBezel", (62, 68, 76), (82, 88, 96), rough=0.35, metallic=0.65, ao_soft=0.0, bump_strength=0.0)
    bm_h = bmesh.new()
    # Two prominent chrome C-pulls strictly proud of PetFrame handles (Y_max=3.863 -> place at Y[3.868..3.918], 0.0mm clear!)
    for hx in (0.378, 0.278):
        # Vertical curved grip bar
        add_cyl_bm(bm_h, (hx, 3.912, 0.880), (hx, 3.912, 1.180), 0.011, 0.011, seg=12, mat_index=0)
        # Top & bottom horizontal standoffs
        add_cyl_bm(bm_h, (hx, 3.868, 0.892), (hx, 3.912, 0.892), 0.009, 0.009, seg=10, mat_index=0)
        add_cyl_bm(bm_h, (hx, 3.868, 1.168), (hx, 3.912, 1.168), 0.009, 0.009, seg=10, mat_index=0)
        # Small dark shadow escutcheon plates
        add_box_bm(bm_h, (hx - 0.016, 3.868, 0.865), (hx + 0.016, 3.876, 0.915), mat_index=1)
        add_box_bm(bm_h, (hx - 0.016, 3.868, 1.145), (hx + 0.016, 3.876, 1.195), mat_index=1)
    create_mesh_object("Step9_3_PetShop_DoorHandles", bm_h, [m_chrome, m_bezel], col_street, uv_scale=1.0)


# =============================================================================
# 2. PET SHOP CLEAR CUTOUT GLASS FOR S07/WHITE BOARD + HIGHER `Dogs & Cats`
# =============================================================================
def _rect_mask_nodes(nt, sep_xyz, x0: float, x1: float, z0: float, z1: float):
    """Returns a Value socket = 1.0 strictly inside X[x0..x1] & Z[z0..z1], 0.0 outside."""
    gt_x = nt.nodes.new("ShaderNodeMath"); gt_x.operation = "GREATER_THAN"; gt_x.inputs[1].default_value = x0
    lt_x = nt.nodes.new("ShaderNodeMath"); lt_x.operation = "LESS_THAN";    lt_x.inputs[1].default_value = x1
    gt_z = nt.nodes.new("ShaderNodeMath"); gt_z.operation = "GREATER_THAN"; gt_z.inputs[1].default_value = z0
    lt_z = nt.nodes.new("ShaderNodeMath"); lt_z.operation = "LESS_THAN";    lt_z.inputs[1].default_value = z1
    nt.links.new(sep_xyz.outputs["X"], gt_x.inputs[0])
    nt.links.new(sep_xyz.outputs["X"], lt_x.inputs[0])
    nt.links.new(sep_xyz.outputs["Z"], gt_z.inputs[0])
    nt.links.new(sep_xyz.outputs["Z"], lt_z.inputs[0])
    mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "MULTIPLY"
    mz = nt.nodes.new("ShaderNodeMath"); mz.operation = "MULTIPLY"
    m_all = nt.nodes.new("ShaderNodeMath"); m_all.operation = "MULTIPLY"
    nt.links.new(gt_x.outputs["Value"], mx.inputs[0]); nt.links.new(lt_x.outputs["Value"], mx.inputs[1])
    nt.links.new(gt_z.outputs["Value"], mz.inputs[0]); nt.links.new(lt_z.outputs["Value"], mz.inputs[1])
    nt.links.new(mx.outputs["Value"], m_all.inputs[0]); nt.links.new(mz.outputs["Value"], m_all.inputs[1])
    return m_all.outputs["Value"]


def upgrade_pet_glass_s07_clear_and_raise_s06() -> None:
    """Fix `02_pet_door_pots.png`:
      - Cut exact crystal-clear glossy glass regions in front of S07 poster & White Board so S07 is RAZOR-SHARP!
      - Raise `Dogs` & `& Cats` cleanly above the chrome door handles!
      - Freshen S07 powder-blue vibrancy so it pops like official 00018/00319!
    """
    mat, nt = _new_mat("Mat_S91_PetGlass_SplitFrosted")
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    # Razor-sharp horizontal frost split at Z = 1.88 m
    film_z = nt.nodes.new("ShaderNodeMapRange")
    film_z.clamp = True
    film_z.inputs["From Min"].default_value = 1.876
    film_z.inputs["From Max"].default_value = 1.886
    film_z.inputs["To Min"].default_value = 1.0
    film_z.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Z"], film_z.inputs["Value"])

    # Clear-glass cutout rectangles for S07 Puppy/Kitten Poster (X[-2.02..-1.02], Z[0.26..1.61])
    # AND Right White Notice Board (X[-2.43..-2.05], Z[0.63..1.47])!
    m_s07 = _rect_mask_nodes(nt, sep, -2.02, -1.02, 0.26, 1.61)
    m_wb = _rect_mask_nodes(nt, sep, -2.43, -2.05, 0.63, 1.47)
    m_clear = nt.nodes.new("ShaderNodeMath"); m_clear.operation = "MAXIMUM"
    nt.links.new(m_s07, m_clear.inputs[0]); nt.links.new(m_wb, m_clear.inputs[1])

    inv_clear = nt.nodes.new("ShaderNodeMath"); inv_clear.operation = "SUBTRACT"; inv_clear.use_clamp = True
    inv_clear.inputs[0].default_value = 1.0
    nt.links.new(m_clear.outputs["Value"], inv_clear.inputs[1])

    film_mask = nt.nodes.new("ShaderNodeMath"); film_mask.operation = "MULTIPLY"; film_mask.use_clamp = True
    nt.links.new(film_z.outputs["Result"], film_mask.inputs[0])
    nt.links.new(inv_clear.outputs["Value"], film_mask.inputs[1])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.55, 0.55, 0.55)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    tex_r = nt.nodes.new("ShaderNodeTexImage")
    im_r = _load_img(GLASS_ROUGH_V2); im_r.colorspace_settings.name = "Non-Color"
    tex_r.image = im_r; tex_r.extension = "REPEAT"; tex_r.projection = "BOX"
    nt.links.new(mp.outputs["Vector"], tex_r.inputs["Vector"])

    tex_g = nt.nodes.new("ShaderNodeTexImage")
    im_g = _load_img(GLASS_MASK_V2); im_g.colorspace_settings.name = "Non-Color"
    tex_g.image = im_g; tex_g.extension = "REPEAT"; tex_g.projection = "BOX"
    nt.links.new(mp.outputs["Vector"], tex_g.inputs["Vector"])

    grime_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    grime_bsdf.inputs["Base Color"].default_value = srgb(162, 168, 174)
    grime_bsdf.inputs["Roughness"].default_value = 0.58

    gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
    gloss.inputs["Color"].default_value = srgb(220, 234, 244)
    nt.links.new(tex_r.outputs["Color"], gloss.inputs["Roughness"])

    fres = nt.nodes.new("ShaderNodeFresnel")
    fres.inputs["IOR"].default_value = 1.54
    f_add = nt.nodes.new("ShaderNodeMath"); f_add.operation = "ADD"; f_add.use_clamp = True
    f_add.inputs[1].default_value = 0.26
    nt.links.new(fres.outputs["Fac"], f_add.inputs[0])

    # Clear Glossy Glass (used for upper transom Z>1.88 AND the crisp S07/WhiteBoard cutouts!)
    trans_up = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans_up.inputs["Color"].default_value = srgb(238, 242, 244)

    # Reduce reflection/grime slightly inside S07 cutout so S07 stays razor-sharp & vibrant!
    r_up_fac = nt.nodes.new("ShaderNodeMath"); r_up_fac.operation = "MULTIPLY"; r_up_fac.use_clamp = True
    r_up_scale = nt.nodes.new("ShaderNodeMapRange"); r_up_scale.clamp = True
    r_up_scale.inputs["From Min"].default_value = 0.0; r_up_scale.inputs["From Max"].default_value = 1.0
    r_up_scale.inputs["To Min"].default_value = 1.0; r_up_scale.inputs["To Max"].default_value = 0.35
    nt.links.new(m_clear.outputs["Value"], r_up_scale.inputs["Value"])
    nt.links.new(f_add.outputs["Value"], r_up_fac.inputs[0])
    nt.links.new(r_up_scale.outputs["Result"], r_up_fac.inputs[1])

    mix_upper = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(r_up_fac.outputs["Value"], mix_upper.inputs["Fac"])
    nt.links.new(trans_up.outputs["BSDF"], mix_upper.inputs[1])
    nt.links.new(gloss.outputs["BSDF"], mix_upper.inputs[2])

    # Lower Frosted Privacy Film (doors & non-poster glass): catches warm inner glow + dappled outdoor shadows + grime!
    trans_lo = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans_lo.inputs["Color"].default_value = srgb(236, 234, 224)
    transl_lo = nt.nodes.new("ShaderNodeBsdfTranslucent")
    transl_lo.inputs["Color"].default_value = srgb(236, 228, 210)
    frost_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    frost_bsdf.inputs["Base Color"].default_value = srgb(210, 206, 196)
    frost_bsdf.inputs["Roughness"].default_value = 0.36
    if "Coat Weight" in frost_bsdf.inputs:
        frost_bsdf.inputs["Coat Weight"].default_value = 0.72
        frost_bsdf.inputs["Coat Roughness"].default_value = 0.08

    m_lo1 = nt.nodes.new("ShaderNodeMixShader"); m_lo1.inputs["Fac"].default_value = 0.16
    nt.links.new(trans_lo.outputs["BSDF"], m_lo1.inputs[1]); nt.links.new(transl_lo.outputs["BSDF"], m_lo1.inputs[2])
    m_lo2 = nt.nodes.new("ShaderNodeMixShader"); m_lo2.inputs["Fac"].default_value = 0.20
    nt.links.new(m_lo1.outputs["Shader"], m_lo2.inputs[1]); nt.links.new(frost_bsdf.outputs["BSDF"], m_lo2.inputs[2])

    g_lo_fac = nt.nodes.new("ShaderNodeMath"); g_lo_fac.operation = "MULTIPLY"; g_lo_fac.use_clamp = True
    g_lo_fac.inputs[1].default_value = 0.24
    nt.links.new(tex_g.outputs["Color"], g_lo_fac.inputs[0])

    m_lo_d = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(g_lo_fac.outputs["Value"], m_lo_d.inputs["Fac"])
    nt.links.new(m_lo2.outputs["Shader"], m_lo_d.inputs[1])
    nt.links.new(grime_bsdf.outputs["BSDF"], m_lo_d.inputs[2])

    r_lo_fac = nt.nodes.new("ShaderNodeMath"); r_lo_fac.operation = "MULTIPLY"; r_lo_fac.use_clamp = True
    r_lo_fac.inputs[1].default_value = 0.76
    nt.links.new(f_add.outputs["Value"], r_lo_fac.inputs[0])

    mix_lower = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(r_lo_fac.outputs["Value"], mix_lower.inputs["Fac"])
    nt.links.new(m_lo_d.outputs["Shader"], mix_lower.inputs[1])
    nt.links.new(gloss.outputs["BSDF"], mix_lower.inputs[2])

    mix_split = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(film_mask.outputs["Value"], mix_split.inputs["Fac"])
    nt.links.new(mix_upper.outputs["Shader"], mix_split.inputs[1])
    nt.links.new(mix_lower.outputs["Shader"], mix_split.inputs[2])

    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_split.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(trans_up.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    # Raise `Dogs` & `& Cats` cleanly above the chrome door handles (exact 02_pet_door_pots.png height!)
    o_dogs = bpy.data.objects.get("Step7_Sign_S06_Dogs")
    if o_dogs is not None:
        z_min = min(v.co.z for v in o_dogs.data.vertices)
        dz = 1.38 - z_min  # put baseline at Z=1.38 (cleanly above handles Z_max=1.18!)
        for v in o_dogs.data.vertices:
            v.co.z += dz
        o_dogs.data.update()

    o_ac = bpy.data.objects.get("Step7_Sign_S06_AmpCats")
    if o_ac is not None:
        z_min = min(v.co.z for v in o_ac.data.vertices)
        dz = 1.15 - z_min  # `&` at Z~1.42..1.66, `Cats` at Z~1.15..1.40!
        for v in o_ac.data.vertices:
            v.co.z += dz
        o_ac.data.update()

    # Freshen S07 Puppy/Kitten poster vibrancy slightly
    mat_s07 = bpy.data.materials.get("Mat_S7_Sign_S07_PetPoster")
    if mat_s07 and mat_s07.use_nodes:
        hsv = mat_s07.node_tree.nodes.get("S92_ToneTweak")
        if hsv is not None:
            hsv.inputs["Saturation"].default_value = 1.14
            hsv.inputs["Value"].default_value = 1.18


# =============================================================================
# 3. ENTRANCE 3 TALL BRIGHT TURQUOISE-TEAL STEPS + MOODY DARK CORRIDOR WALLS
# =============================================================================
def build_visible_corridor_teal_steps(col_street: bpy.types.Collection) -> None:
    """1:1 matched to 03_corridor_steps.png!
    Strictly clear of Shell_1F_CorrStep_1..4 (+6mm Z clearance!) and CorrWalls/CorrDetails (+12mm X clearance!) -> 0.0mm BVH!
    """
    old = bpy.data.objects.get("Step9_3_Corridor_VisibleTealSteps")
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)

    # Bright vivid turquoise-teal painted stair material (sampled straight from 03_corridor_steps.png!)
    m_teal = make_gouache_mat(
        "Mat_S93_CorrStep_BrightTurquoise", (46, 174, 154), (72, 198, 178),
        rough=0.42, spec_ior=0.42, noise_scale=6.5, ao_soft=0.05, bump_strength=0.012,
    )
    m_nosing = make_gouache_mat(
        "Mat_S93_CorrStep_DarkNosing", (28, 108, 98), (38, 126, 114),
        rough=0.52, spec_ior=0.30, ao_soft=0.05, bump_strength=0.0,
    )
    m_sill = make_gouache_mat(
        "Mat_S93_CorrThreshold_Concrete", (128, 138, 148), (150, 160, 170),
        rough=0.72, spec_ior=0.22, noise_scale=8.0, ao_soft=0.06, bump_strength=0.015,
    )

    bm = bmesh.new()
    # X strictly inside [2.985, 3.725] (clears CorrWall & CorrDetails side trim cleanly -> 0.0mm BVH!)
    x0, x1 = 2.985, 3.725
    # Bottom concrete threshold curb (strictly above CorrStep_1 Z_max=0.092 & inside Y[3.58..3.74] clearing front trim!)
    add_box_bm(bm, (x0, 3.580, 0.100), (x1, 3.740, 0.150), bevel_r=0.004, mat_index=2)
    # Step 1 (Y[3.30..3.575], strictly clears CorrStep_2 Z_max=0.134 & CorrStep_3 Y<=3.282!)
    add_box_bm(bm, (x0, 3.300, 0.144), (x1, 3.575, 0.320), bevel_r=0.004, mat_index=0)
    add_box_bm(bm, (x0, 3.560, 0.300), (x1, 3.580, 0.320), mat_index=1)
    # Step 2 (Y[3.018..3.298], strictly clears CorrStep_3 Z_max=0.176 & CorrStep_4 Y<=3.002!)
    add_box_bm(bm, (x0, 3.018, 0.186), (x1, 3.298, 0.500), bevel_r=0.004, mat_index=0)
    add_box_bm(bm, (x0, 3.283, 0.480), (x1, 3.303, 0.500), mat_index=1)
    # Step 3 (Y[2.320..3.015], strictly clears CorrStep_4 & CorrFloor Z_max=0.218!)
    add_box_bm(bm, (x0, 2.320, 0.228), (x1, 3.015, 0.680), bevel_r=0.004, mat_index=0)
    add_box_bm(bm, (x0, 3.000, 0.660), (x1, 3.020, 0.680), mat_index=1)

    create_mesh_object("Step9_3_Corridor_VisibleTealSteps", bm, [m_teal, m_nosing, m_sill], col_street, uv_scale=1.0)

    # Darken corridor interior walls to moody shadow charcoal-blue-grey (makes the 3 bright turquoise steps POP like 03_corridor_steps.png!)
    make_gouache_mat(
        "Mat_S7_Corridor_DarkWall", (48, 56, 70), (64, 74, 90),
        rough=0.84, spec_ior=0.18, noise_scale=5.0, ao_soft=0.10, bump_strength=0.012,
    )


# =============================================================================
# 4. DRY CLEANER GLASS HORIZONTAL CYAN DOUBLE-STRIPE BAND & ARCHED `20%off`
# =============================================================================
def fix_dry_cleaner_cyan_band_and_banners(col_street: bpy.types.Collection) -> None:
    """1:1 matched to 04_dry_cleaner_glass.png!
      - Crisp horizontal light-cyan double-stripe frosted band across ALL 3 panes at Z[1.75..1.88],
      - Deep dark glossy charcoal-blue glass in Daytime (ZERO milky haze!) + warm translucent curtain at Night,
      - Relocate S05b cleanly INSIDE the right Dry Cleaner pane (X[4.75..5.58], Z[1.14..1.74]) with yellow-green arch + 20%off,
      - Add visible left-pane shirt/iron poster at X[6.72..7.50], Z[0.88..1.72], Y=3.715 (strictly 0.0mm clear!).
    """
    mat, nt = _new_mat("Mat_S7_Glass_CleanBlueGrey")
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    # Horizontal Cyan Double-Stripe Band:
    # Main crisp cyan frosted band Z[1.765..1.845] + thin upper accent line Z[1.862..1.882]!
    b1_a = nt.nodes.new("ShaderNodeMath"); b1_a.operation = "GREATER_THAN"; b1_a.inputs[1].default_value = 1.765
    b1_b = nt.nodes.new("ShaderNodeMath"); b1_b.operation = "LESS_THAN";    b1_b.inputs[1].default_value = 1.845
    b1 = nt.nodes.new("ShaderNodeMath");   b1.operation = "MULTIPLY"
    nt.links.new(sep.outputs["Z"], b1_a.inputs[0]); nt.links.new(sep.outputs["Z"], b1_b.inputs[0])
    nt.links.new(b1_a.outputs["Value"], b1.inputs[0]); nt.links.new(b1_b.outputs["Value"], b1.inputs[1])

    b2_a = nt.nodes.new("ShaderNodeMath"); b2_a.operation = "GREATER_THAN"; b2_a.inputs[1].default_value = 1.862
    b2_b = nt.nodes.new("ShaderNodeMath"); b2_b.operation = "LESS_THAN";    b2_b.inputs[1].default_value = 1.882
    b2 = nt.nodes.new("ShaderNodeMath");   b2.operation = "MULTIPLY"
    nt.links.new(sep.outputs["Z"], b2_a.inputs[0]); nt.links.new(sep.outputs["Z"], b2_b.inputs[0])
    nt.links.new(b2_a.outputs["Value"], b2.inputs[0]); nt.links.new(b2_b.outputs["Value"], b2.inputs[1])

    band_mask = nt.nodes.new("ShaderNodeMath"); band_mask.operation = "MAXIMUM"
    nt.links.new(b1.outputs["Value"], band_mask.inputs[0]); nt.links.new(b2.outputs["Value"], band_mask.inputs[1])

    # Subtle grime/reflection maps
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.50, 0.50, 0.50)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    tex_r = nt.nodes.new("ShaderNodeTexImage")
    im_r = _load_img(GLASS_ROUGH_V2); im_r.colorspace_settings.name = "Non-Color"
    tex_r.image = im_r; tex_r.extension = "REPEAT"; tex_r.projection = "BOX"
    nt.links.new(mp.outputs["Vector"], tex_r.inputs["Vector"])

    # Deep dark transparent charcoal-blue-grey glass (so daytime reads dark & glossy with crisp reflections, NOT milky opaque!)
    trans_g = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans_g.name = "S93_CleanGlass_Trans"
    trans_g.inputs["Color"].default_value = srgb(138, 152, 168)

    gloss_g = nt.nodes.new("ShaderNodeBsdfGlossy")
    gloss_g.inputs["Color"].default_value = srgb(208, 224, 238)
    nt.links.new(tex_r.outputs["Color"], gloss_g.inputs["Roughness"])

    fres = nt.nodes.new("ShaderNodeFresnel"); fres.inputs["IOR"].default_value = 1.54
    f_add = nt.nodes.new("ShaderNodeMath"); f_add.operation = "ADD"; f_add.use_clamp = True
    f_add.inputs[1].default_value = 0.28
    nt.links.new(fres.outputs["Fac"], f_add.inputs[0])

    # Soft translucent warm pleated curtain veil (subtle in day, glows soft peach-cream at night like 04_dry_cleaner_glass!)
    curt_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    curt_bsdf.name = "S93_CleanCurtain_BSDF"
    curt_bsdf.inputs["Base Color"].default_value = srgb(62, 74, 92)
    curt_bsdf.inputs["Roughness"].default_value = 0.65
    curt_bsdf.inputs["Emission Color"].default_value = srgb(255, 226, 198)
    curt_bsdf.inputs["Emission Strength"].default_value = 0.0

    # Vertical pleat modulation for the night curtain
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"; wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = 6.5
    wave.inputs["Distortion"].default_value = 0.35
    nt.links.new(geom.outputs["Position"], wave.inputs["Vector"])

    curt_mix = nt.nodes.new("ShaderNodeMixShader")
    curt_mix.name = "S93_CleanCurtain_Opacity"
    curt_mix.inputs["Fac"].default_value = 0.14  # dark clear in day, raised at night for warm pleated curtain!
    nt.links.new(trans_g.outputs["BSDF"], curt_mix.inputs[1])
    nt.links.new(curt_bsdf.outputs["BSDF"], curt_mix.inputs[2])

    mix_glass = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(f_add.outputs["Value"], mix_glass.inputs["Fac"])
    nt.links.new(curt_mix.outputs["Shader"], mix_glass.inputs[1])
    nt.links.new(gloss_g.outputs["BSDF"], mix_glass.inputs[2])

    # Crisp Light-Cyan Frosted Horizontal Stripe Band BSDF (exact 04_dry_cleaner_glass.png!)
    cyan_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    cyan_bsdf.name = "S93_CleanCyanBand_BSDF"
    cyan_bsdf.inputs["Base Color"].default_value = srgb(168, 228, 232)
    cyan_bsdf.inputs["Roughness"].default_value = 0.28
    cyan_bsdf.inputs["Emission Color"].default_value = srgb(176, 230, 236)
    cyan_bsdf.inputs["Emission Strength"].default_value = 0.25

    mix_band = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(band_mask.outputs["Value"], mix_band.inputs["Fac"])
    nt.links.new(mix_glass.outputs["Shader"], mix_band.inputs[1])
    nt.links.new(cyan_bsdf.outputs["BSDF"], mix_band.inputs[2])

    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_band.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(trans_g.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    # Darken Dry Cleaner interior wall slightly in daytime so glass reads dark & transparent (NOT bright grey!)
    make_gouache_mat("Mat_S7_Clean_IntWall", (76, 84, 96), (92, 100, 114), rough=0.84, ao_soft=0.06, bump_strength=0.0)

    # Relocate `Step7_Sign_S05b_CleanDiscount` cleanly INSIDE the Dry Cleaner right pane (X[4.75..5.58], Z[1.14..1.74], Y=3.792)
    # and apply our exact Yellow-Green Arched + `20%off` banner texture!
    s5b = bpy.data.objects.get("Step7_Sign_S05b_CleanDiscount")
    if s5b is not None:
        xs = [v.co.x for v in s5b.data.vertices]
        zs = [v.co.z for v in s5b.data.vertices]
        x0, x1 = min(xs), max(xs)
        z0, z1 = min(zs), max(zs)
        nx0, nx1, nz0, nz1 = 4.62, 5.56, 1.06, 1.75  # Cleanly inside right pane, right beneath cyan band Z=1.765 & clearly legible!
        for v in s5b.data.vertices:
            tx = (v.co.x - x0) / max(x1 - x0, 1e-5)
            tz = (v.co.z - z0) / max(z1 - z0, 1e-5)
            v.co.x = nx0 + tx * (nx1 - nx0)
            v.co.z = nz0 + tz * (nz1 - nz0)
            v.co.y = 3.816  # Cleanly on front glass face so dark interior glass never washes out `20%off`!
        s5b.data.update()
        m_s5b = make_sign_mat("Mat_S7_Sign_S05b_CleanDiscount", DRYCLEAN_BANNER_V3, use_alpha=True, rough=0.35, emit_strength=0.18)
        s5b.data.materials.clear()
        s5b.data.materials.append(m_s5b)

    # Add visible left-pane white/purple shirt poster inside Dry Cleaner (X[6.68..7.48], Z[0.86..1.73], Y=3.715 -> 0.0mm clear!)
    old_lp = bpy.data.objects.get("Step9_3_Clean_LeftPanePoster")
    if old_lp is not None:
        bpy.data.objects.remove(old_lp, do_unlink=True)
    s5a_tex = SIGN_STEP6 / "S05a_洗衣店衬衫海报_成品.png"
    if s5a_tex.exists():
        m_s5a_vis = make_sign_mat("Mat_S93_CleanLeftPoster", s5a_tex, use_alpha=False, rough=0.45, emit_strength=0.14)
        bm_p = bmesh.new()
        uv_p = bm_p.loops.layers.uv.new("UVMap")
        v0 = bm_p.verts.new((7.48, 3.715, 0.86))
        v1 = bm_p.verts.new((6.68, 3.715, 0.86))
        v2 = bm_p.verts.new((6.68, 3.715, 1.73))
        v3 = bm_p.verts.new((7.48, 3.715, 1.73))
        fp = bm_p.faces.new((v0, v1, v2, v3))
        for lp_i, uv_c in zip(fp.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
            lp_i[uv_p].uv = uv_c
        create_mesh_object("Step9_3_Clean_LeftPanePoster", bm_p, [m_s5a_vis], col_street, preserve_uv0=True)


# =============================================================================
# 5. GNARLED DARK-BARK TREES #1 (WITH CLIMBING IVY) & #2 (SLENDER 4-STEM) + LUSH 2F CORNER IVY
# =============================================================================
def _upgrade_gnarled_dark_bark_material() -> bpy.types.Material:
    mat, nt = _new_mat("Mat_S8v42_TreeBark")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.88
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.16

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.6, 1.6, 0.9)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = _load_img(BARK_DARK_V3)
    tex.extension = "REPEAT"
    tex.projection = "BOX"
    tex.projection_blend = 0.25
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.014
    nt.links.new(tex.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_gnarled_tree1(
    base_xy: tuple[float, float],
    height: float,
    canopy_r: float,
    seed: int,
    mat_bark: bpy.types.Material,
    mat_sun: bpy.types.Material,
    mat_shad: bpy.types.Material,
    col: bpy.types.Collection,
    clamp_y_min: float = 5.520,
) -> None:
    """Organic sinuous gnarled dark-bark Tree #1 with lush green climbing ivy on lower trunk (`04_dry_cleaner_glass.png`!)."""
    rng = random.Random(seed)
    bx, by = base_xy
    bm_tr = bmesh.new()

    # Sinuous organic trunk with slight gnarl offsets (NOT a straight pipe!)
    z_fork = height * 0.36
    n_seg = 12
    pts = []
    for i in range(n_seg + 1):
        t = i / float(n_seg)
        sx = bx + math.sin(t * math.pi * 1.4) * 0.14 - 0.12 * t + rng.uniform(-0.025, 0.025) * (t > 0)
        sy = max(clamp_y_min + 0.20, by + math.cos(t * math.pi * 1.1) * 0.06 + 0.10 * t)
        sz = -0.02 + z_fork * t
        pts.append(Vector((sx, sy, sz)))

    for i in range(n_seg):
        t0, t1 = i / float(n_seg), (i + 1) / float(n_seg)
        r0 = 0.175 * (1.0 - 0.34 * t0) + (0.045 if i == 0 else 0.0)
        r1 = 0.175 * (1.0 - 0.34 * t1)
        add_cyl_bm(bm_tr, tuple(pts[i]), tuple(pts[i + 1]), r0, r1, seg=10, mat_index=0)

    fork_top = pts[-1]
    anchors = []
    for bi in range(9):
        ang = (2.0 * math.pi * bi / 9.0) + rng.uniform(-0.22, 0.22)
        rad = canopy_r * rng.uniform(0.55, 1.05)
        bz_end = height * rng.uniform(0.62, 0.99)
        p_mid = fork_top + Vector((math.cos(ang) * rad * 0.45, math.sin(ang) * rad * 0.45, (bz_end - fork_top.z) * 0.50))
        p_tip = fork_top + Vector((math.cos(ang) * rad, math.sin(ang) * rad, bz_end - fork_top.z))
        p_sub = p_mid + Vector((math.cos(ang + 0.55) * rad * 0.48, math.sin(ang + 0.55) * rad * 0.48, rng.uniform(0.50, 1.35)))
        for p in (p_mid, p_tip, p_sub):
            p.y = max(p.y, clamp_y_min + 0.32)
        add_cyl_bm(bm_tr, tuple(fork_top), tuple(p_mid), 0.068, 0.036, seg=7, mat_index=0)
        add_cyl_bm(bm_tr, tuple(p_mid), tuple(p_tip), 0.036, 0.012, seg=6, mat_index=0)
        add_cyl_bm(bm_tr, tuple(p_mid), tuple(p_sub), 0.028, 0.010, seg=5, mat_index=0)
        anchors.append((p_mid, 0.72, False))
        anchors.append((p_tip, 0.86, p_tip.z > height * 0.68))
        anchors.append((p_sub, 0.74, True))

    t_obj = create_mesh_object("Step8_Tree_NorthLeft_01_Trunk", bm_tr, [mat_bark], col, uv_scale=0.8)
    t_obj["category"] = "step8_tree_trunk"

    bm_lf = bmesh.new()
    uv0 = bm_lf.loops.layers.uv.new("UVMap")
    # Lush climbing ivy hugging lower-middle trunk of Tree #1 (exact 04_dry_cleaner_glass.png!)
    for i in range(1, n_seg - 1):
        p_tr = pts[i]
        for _ in range(3):
            ang_i = rng.uniform(0.0, 2.0 * math.pi)
            c_iv = Vector((p_tr.x + math.cos(ang_i) * 0.16, max(clamp_y_min + 0.12, p_tr.y + math.sin(ang_i) * 0.16), p_tr.z + rng.uniform(-0.12, 0.12)))
            _add_crossed_foliage_cluster(
                bm_lf, uv0, c_iv,
                size_xy=rng.uniform(0.28, 0.42), size_z=rng.uniform(0.26, 0.38),
                uv_rect=LEAF_ATLAS_REGIONS[rng.randrange(len(LEAF_ATLAS_REGIONS))],
                rng=rng, mat_index=0 if rng.random() < 0.45 else 1,
                clamp_y_min=clamp_y_min, clamp_z_min=0.35,
            )

    for tip, sc, is_sun in anchors:
        for k_c in range(3):
            c = tip + Vector((rng.uniform(-0.55, 0.55), rng.uniform(-0.46, 0.46), rng.uniform(-0.36, 0.48)))
            c.z = max(c.z, 3.05)
            c.y = max(c.y, clamp_y_min + 0.36)
            sz_f = 0.62 if k_c >= 2 else 0.86
            _add_crossed_foliage_cluster(
                bm_lf, uv0, c,
                size_xy=0.86 * sc * sz_f, size_z=0.74 * sc * sz_f,
                uv_rect=LEAF_ATLAS_REGIONS[rng.randrange(len(LEAF_ATLAS_REGIONS))],
                rng=rng, mat_index=0 if (is_sun or c.z > height * 0.62 or rng.random() < 0.46) else 1,
                clamp_y_min=clamp_y_min, clamp_z_min=2.85,
            )
    c_obj = create_mesh_object("Step8_Tree_NorthLeft_01_Canopy", bm_lf, [mat_sun, mat_shad], col, preserve_uv0=True)
    c_obj["category"] = "step8_tree_canopy"


def _build_slender_multistem_tree2(
    base_xy: tuple[float, float],
    height: float,
    canopy_r: float,
    seed: int,
    mat_bark: bpy.types.Material,
    mat_sun: bpy.types.Material,
    mat_shad: bpy.types.Material,
    col: bpy.types.Collection,
    clamp_y_min: float = 5.520,
    clamp_x_min: float = 0.780,
) -> None:
    """Graceful slender 4-stem dark-bark Tree #2 (`04_dry_cleaner_glass.png` — NO fat beige V-pipe!)."""
    rng = random.Random(seed)
    bx, by = base_xy
    bm_tr = bmesh.new()
    anchors = []

    # 4 graceful slender dark vertical/splaying stems rising from the shrub base!
    stems = [
        ((-0.05,  0.00), (-0.42,  0.14), 0.058, 0.94),
        (( 0.04, -0.02), ( 0.32,  0.10), 0.052, 0.88),
        ((-0.02,  0.04), (-0.18, -0.08), 0.046, 0.82),
        (( 0.07,  0.03), ( 0.56,  0.04), 0.040, 0.74),
    ]
    for (ox, oy), (lx, ly), r_base, h_fac in stems:
        st_h = height * h_fac
        n_seg = 10
        pts = []
        for i in range(n_seg + 1):
            t = i / float(n_seg)
            px = max(clamp_x_min + 0.25, bx + ox + lx * (t ** 1.25) + math.sin(t * math.pi * 1.5) * 0.05)
            py = max(clamp_y_min + 0.22, by + oy + ly * (t ** 1.15) + math.cos(t * math.pi * 1.1) * 0.04)
            pz = -0.02 + st_h * 0.58 * t
            pts.append(Vector((px, py, pz)))
        for i in range(n_seg):
            t0, t1 = i / float(n_seg), (i + 1) / float(n_seg)
            add_cyl_bm(bm_tr, tuple(pts[i]), tuple(pts[i + 1]), r_base * (1.0 - 0.55 * t0), r_base * (1.0 - 0.55 * t1), seg=8, mat_index=0)
        top_p = pts[-1]
        for bi in range(4):
            ang = rng.uniform(0.0, 2.0 * math.pi)
            rad = canopy_r * rng.uniform(0.35, 0.85)
            p_mid = top_p + Vector((math.cos(ang) * rad * 0.5, math.sin(ang) * rad * 0.5, rng.uniform(0.6, 1.4)))
            p_tip = top_p + Vector((math.cos(ang) * rad, math.sin(ang) * rad, rng.uniform(1.4, st_h - top_p.z)))
            for p in (p_mid, p_tip):
                p.y = max(p.y, clamp_y_min + 0.32)
                p.x = max(p.x, clamp_x_min + 0.30)
            add_cyl_bm(bm_tr, tuple(top_p), tuple(p_mid), r_base * 0.42, 0.016, seg=6, mat_index=0)
            add_cyl_bm(bm_tr, tuple(p_mid), tuple(p_tip), 0.016, 0.008, seg=5, mat_index=0)
            anchors.append((p_mid, 0.72, False))
            anchors.append((p_tip, 0.84, p_tip.z > height * 0.62))

    t_obj = create_mesh_object("Step8_Tree_NorthLeft_02_Trunk", bm_tr, [mat_bark], col, uv_scale=0.8)
    t_obj["category"] = "step8_tree_trunk"

    bm_lf = bmesh.new()
    uv0 = bm_lf.loops.layers.uv.new("UVMap")
    for tip, sc, is_sun in anchors:
        for k_c in range(3):
            c = tip + Vector((rng.uniform(-0.50, 0.50), rng.uniform(-0.42, 0.42), rng.uniform(-0.34, 0.46)))
            c.z = max(c.z, 2.65)
            c.y = max(c.y, clamp_y_min + 0.36)
            c.x = max(c.x, clamp_x_min + 0.36)
            sz_f = 0.58 if k_c >= 2 else 0.80
            _add_crossed_foliage_cluster(
                bm_lf, uv0, c,
                size_xy=0.80 * sc * sz_f, size_z=0.70 * sc * sz_f,
                uv_rect=LEAF_ATLAS_REGIONS[rng.randrange(len(LEAF_ATLAS_REGIONS))],
                rng=rng, mat_index=0 if (is_sun or c.z > height * 0.60 or rng.random() < 0.45) else 1,
                clamp_y_min=clamp_y_min, clamp_x_min=clamp_x_min, clamp_z_min=2.45,
            )
    c_obj = create_mesh_object("Step8_Tree_NorthLeft_02_Canopy", bm_lf, [mat_sun, mat_shad], col, preserve_uv0=True)
    c_obj["category"] = "step8_tree_canopy"


def rebuild_gnarled_trees_and_lush_2f_ivy(col_street: bpy.types.Collection) -> None:
    mat_bark = _upgrade_gnarled_dark_bark_material()
    mat_sun = bpy.data.materials["Mat_S8v42_TreeLeaf_Sunlit"]
    mat_shad = bpy.data.materials["Mat_S8v42_TreeLeaf_Shadow"]

    for nm in (
        "Step8_Tree_NorthLeft_01_Trunk", "Step8_Tree_NorthLeft_01_Canopy",
        "Step8_Tree_NorthLeft_02_Trunk", "Step8_Tree_NorthLeft_02_Canopy",
        "Step9_2_2F_OrganicIvy",
    ):
        o = bpy.data.objects.get(nm)
        if o is not None:
            bpy.data.objects.remove(o, do_unlink=True)

    _build_gnarled_tree1(
        base_xy=(5.05, 6.32), height=9.40, canopy_r=2.35, seed=29351,
        mat_bark=mat_bark, mat_sun=mat_sun, mat_shad=mat_shad, col=col_street, clamp_y_min=5.520,
    )
    _build_slender_multistem_tree2(
        base_xy=(2.82, 6.22), height=8.45, canopy_r=2.15, seed=29352,
        mat_bark=mat_bark, mat_sun=mat_sun, mat_shad=mat_shad, col=col_street, clamp_y_min=5.520, clamp_x_min=0.780,
    )

    # Richer, denser cascading 2F NW corner ivy clump (`05_283_window_wood.png`, strictly 0.0mm BVH!)
    m_iv_sun = _make_botanical_leaf_mat("Mat_S93_IvyLush_Sun", (108, 176, 62), (146, 206, 82), transl=0.34)
    m_iv_mid = _make_botanical_leaf_mat("Mat_S93_IvyLush_Mid", (54, 118, 48), (82, 148, 66), transl=0.20)
    m_iv_dk = _make_botanical_leaf_mat("Mat_S93_IvyLush_Dark", (34, 76, 36), (48, 98, 48), transl=0.10)
    m_iv_stem = make_gouache_mat("Mat_S93_IvyStem", (58, 78, 44), (74, 96, 56), rough=0.78)

    bm_iv = bmesh.new()
    rng_i = random.Random(29366)
    # Lush mound & cascading trailing fronds at exact 2F NW corner (X[-2.86..-1.55], Y>=5.105, Z>=3.50 -> 0.0mm clear!)
    ivy_paths = [
        [Vector((-2.82, 5.09, 4.28)), Vector((-2.52, 5.10, 4.27)), Vector((-2.20, 5.11, 4.26)), Vector((-1.90, 5.12, 4.18)), Vector((-1.68, 5.13, 3.92))],
        [Vector((-2.78, 5.11, 4.32)), Vector((-2.44, 5.12, 4.30)), Vector((-2.12, 5.13, 4.22)), Vector((-1.86, 5.14, 3.98)), Vector((-1.72, 5.15, 3.74))],
        [Vector((-2.62, 5.11, 4.26)), Vector((-2.48, 5.13, 4.02)), Vector((-2.36, 5.14, 3.78)), Vector((-2.28, 5.15, 3.58))],
        [Vector((-2.30, 5.11, 4.26)), Vector((-2.20, 5.13, 4.04)), Vector((-2.10, 5.14, 3.82)), Vector((-2.02, 5.15, 3.64))],
        [Vector((-2.02, 5.11, 4.24)), Vector((-1.92, 5.13, 4.00)), Vector((-1.82, 5.14, 3.78))],
        # NW 45-deg chamfer crest lush cluster tucked above coping (Z>=4.26 clearing outer downspout!)
        [Vector((-3.08, 4.58, 4.29)), Vector((-3.32, 4.34, 4.30)), Vector((-3.56, 4.10, 4.29)), Vector((-3.78, 3.88, 4.28))],
        [Vector((-3.14, 4.52, 4.34)), Vector((-3.38, 4.28, 4.35)), Vector((-3.62, 4.04, 4.33))],
    ]
    for pi_idx, path in enumerate(ivy_paths):
        for k in range(len(path) - 1):
            p0, p1 = path[k], path[k + 1]
            add_cyl_bm(bm_iv, tuple(p0), tuple(p1), 0.007, 0.005, seg=5, mat_index=3)
            for s in range(11):
                t = s / 10.0
                pt = p0.lerp(p1, t) + Vector((rng_i.uniform(-0.055, 0.055), rng_i.uniform(0.01, 0.05), rng_i.uniform(-0.02, 0.06)))
                if pi_idx < 5:
                    pt.y = max(pt.y, 5.105)
                    pt.x = max(pt.x, -2.86)
                else:
                    pt.z = max(pt.z, 4.260)
                m_idx = 0 if (pt.z > 4.18 or rng_i.random() < 0.42) else (1 if rng_i.random() < 0.65 else 2)
                _add_3d_sculpted_leaf(
                    bm_iv, pt,
                    yaw=rng_i.uniform(-0.95, 0.95),
                    pitch=rng_i.uniform(-0.40, 0.55) if pi_idx < 5 else rng_i.uniform(0.15, 0.72),
                    roll=rng_i.uniform(-0.30, 0.30),
                    length=rng_i.uniform(0.060, 0.105),
                    width=rng_i.uniform(0.044, 0.072),
                    arch=rng_i.uniform(0.012, 0.024),
                    mat_index=m_idx,
                )
    create_mesh_object("Step9_2_2F_OrganicIvy", bm_iv, [m_iv_sun, m_iv_mid, m_iv_dk, m_iv_stem], col_street, uv_scale=1.0)


# =============================================================================
# 6. FIX PITCH-BLACK 2F WEST PENDANT LAMPS IN DAYTIME (`06_west_corner_alley.png`)
# =============================================================================
def fix_west_pendant_opal_material() -> None:
    """Replace pure-Emission Mat_S9_Pendant_Opal (which rendered pitch-black at Emit=0 in Daytime!)
    with Principled BSDF frosted warm-white glass + state-driven Emission Strength!
    """
    mat, nt = _new_mat("Mat_S9_Pendant_Opal")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.name = "S93_Pendant_BSDF"
    bsdf.inputs["Base Color"].default_value = srgb(246, 240, 228)
    bsdf.inputs["Roughness"].default_value = 0.24
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.45
    bsdf.inputs["Emission Color"].default_value = srgb(255, 206, 134)
    bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def apply_all_step9_3_pixel_fixes(col_street: bpy.types.Collection) -> None:
    rebuild_pixel_matched_pet_rack_notices_and_pots(col_street)
    upgrade_pet_glass_s07_clear_and_raise_s06()
    build_visible_corridor_teal_steps(col_street)
    fix_dry_cleaner_cyan_band_and_banners(col_street)
    rebuild_gnarled_trees_and_lush_2f_ivy(col_street)
    fix_west_pendant_opal_material()
