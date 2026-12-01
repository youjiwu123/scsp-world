"""v42 Step 9.2 Comprehensive Non-Structural Fix Module (`ext_283`).

ZERO edits to the 367 sealed 283 building structure meshes!
Directly resolves ALL fixable items from the 35-item ruthless audit against 00018.jpg / 00319.jpg / 00351.jpg:
  - Trees & Shrubs: Exact 00018 frustum placement of BOTH Left Tree #1 (u~0.08) & Left Tree #2 (u~0.24),
    full lush roadside shrub bank (X[1.85..11.40], H~1.15m), lush Right framing tree (u~0.96), soft 2F ivy.
  - Corridor Green Steps: Authentic painted teal-green entrance steps right beside Pet Shop rack.
  - Dry Cleaner: Scaled-down realistic S05b (`20%off`), muted dark-amber S03 transom, softened S05a & interior shirts.
  - Pet Shop Rack & Pots: FIXED cat-bed L/R order (Plum SCREEN-LEFT, Mint SCREEN-RIGHT) with patterned plush fabric,
    6 authentic muted Japanese retail items (NO Lego primary colors), slim bronze frame, compact matte brown pots
    with HUGE lush 160-leaf & 340-mini-leaf 3D botanical foliage overlapping S07 poster corner.
  - Pet Shop Glass & S06/S07: Hide fake ceiling light pancakes from camera, stronger realistic dirty/streaky glass
    with crisp tree & invisible-street reflections, tighter `Dogs & Cats` spacing, cool-lavender dark contrast at night.
  - 283 Window & 0010 Interior: S01 tape moved INSIDE outer glass (catches real diagonal glass reflections!),
    soft sheer interior curtain plane behind S01 harmonizing 0010's dark left door vs bright right ceiling.
  - Weathering: Dusty weathered cedar clapboard with sun-bleached lower highlight, worn ochre tactile paving,
    weathered sidewalk pavers & sandstone bollards.
"""

from __future__ import annotations

import math
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Vector

from .mesh_utils import add_box_bm, add_cyl_bm, create_mesh_object
from .step7_materials import _load_img, _new_mat, make_gouache_mat, make_sign_mat, srgb
from .step8_streetscape_v42 import (
    LEAF_ATLAS_REGIONS,
    _add_crossed_foliage_cluster,
    _add_segmented_curb_x,
    _add_segmented_curb_y,
)
from .step9_1_hero_front_v42 import (
    _add_3d_sculpted_leaf,
    _add_uv_box_bm,
    _make_botanical_leaf_mat,
)
from .step9_curb_microfixes_v42 import _add_west_tree_pit_with_slotted_grate

TEX_S92 = Path(r"D:\283_World\blender\textures\ext_283\step9_2_polish")
GLASS_ROUGH_V2 = TEX_S92 / "T_Glass_Grime_Rough_v2.png"
GLASS_MASK_V2 = TEX_S92 / "T_Glass_Grime_Mask_v2.png"
CAT_PLUM_TEX = TEX_S92 / "T_CatIgloo_Plum.png"
CAT_MINT_TEX = TEX_S92 / "T_CatIgloo_Mint.png"
PET_ATLAS_V2 = TEX_S92 / "T_PetRack_Packaging_v2.png"


# =============================================================================
# 1. EXACT 00018 FRUSTUM-CALIBRATED LEFT TWO TREES, LUSH SHRUB BANK, RIGHT TREE & 2F IVY
# =============================================================================
def _build_airy_street_tree(
    name: str,
    base_xy: tuple[float, float],
    height: float,
    canopy_r: float,
    lean_xy: tuple[float, float],
    seed: int,
    mat_bark: bpy.types.Material,
    mat_sun: bpy.types.Material,
    mat_shad: bpy.types.Material,
    col: bpy.types.Collection,
    clamp_y_min: float | None = None,
    clamp_x_min: float | None = None,
    clamp_x_max: float | None = None,
    min_leaf_z: float = 2.55,
    slender: bool = False,
    right_frame_drape: bool = False,
) -> tuple[bpy.types.Object, bpy.types.Object]:
    rng = random.Random(seed)
    bx, by = base_xy
    lx, ly = lean_xy

    bm_tr = bmesh.new()
    z_fork = height * (0.26 if slender else 0.30)
    n_tseg = 8
    trunk_pts = []
    r_base = 0.145 if slender else 0.210
    r_mid = 0.105 if slender else 0.150
    for i in range(n_tseg + 1):
        t = i / float(n_tseg)
        sway_x = math.sin(t * math.pi * 1.05) * 0.11 + lx * (t ** 1.15)
        sway_y = math.cos(t * math.pi * 0.85) * 0.05 + ly * (t ** 1.15)
        pt = Vector((bx + sway_x, by + sway_y, -0.02 + z_fork * t))
        if clamp_y_min is not None:
            pt.y = max(pt.y, clamp_y_min + 0.18)
        trunk_pts.append(pt)

    add_cyl_bm(bm_tr, (bx, by, -0.02), tuple(trunk_pts[1]), r_base, r_mid, seg=10, mat_index=0)
    for i in range(1, n_tseg):
        r0 = r_mid * (1.0 - 0.35 * ((i - 1) / float(n_tseg - 1)))
        r1 = r_mid * (1.0 - 0.35 * (i / float(n_tseg - 1)))
        add_cyl_bm(bm_tr, tuple(trunk_pts[i]), tuple(trunk_pts[i + 1]), r0, r1, seg=9, mat_index=0)

    fork_top = trunk_pts[-1]
    anchors: list[tuple[Vector, float, bool]] = []
    n_br = 10 if slender else 9
    for bi in range(n_br):
        ang = (2.0 * math.pi * bi / n_br) + rng.uniform(-0.22, 0.22)
        rad = canopy_r * rng.uniform(0.58, 1.08)
        bz_end = height * rng.uniform(0.60, 0.99)
        p_mid = fork_top + Vector((math.cos(ang) * rad * 0.45, math.sin(ang) * rad * 0.45, (bz_end - fork_top.z) * 0.48))
        p_tip = fork_top + Vector((math.cos(ang) * rad, math.sin(ang) * rad, bz_end - fork_top.z))
        ang2 = ang + rng.uniform(-0.65, 0.65)
        p_sub = p_mid + Vector((math.cos(ang2) * rad * 0.52, math.sin(ang2) * rad * 0.52, rng.uniform(0.45, 1.35)))

        for pt in (p_mid, p_tip, p_sub):
            if clamp_y_min is not None:
                pt.y = max(pt.y, clamp_y_min + 0.32)
            if clamp_x_min is not None:
                pt.x = max(pt.x, clamp_x_min + 0.32)
            if clamp_x_max is not None:
                pt.x = min(pt.x, clamp_x_max - 0.32)

        br0 = 0.056 if slender else 0.078
        add_cyl_bm(bm_tr, tuple(fork_top), tuple(p_mid), br0, br0 * 0.56, seg=7, mat_index=0)
        add_cyl_bm(bm_tr, tuple(p_mid), tuple(p_tip), br0 * 0.56, 0.015, seg=6, mat_index=0)
        add_cyl_bm(bm_tr, tuple(p_mid), tuple(p_sub), br0 * 0.44, 0.012, seg=5, mat_index=0)
        is_sun = (p_tip.z > height * 0.70) or (p_tip.y > by)
        anchors.append((p_mid, 0.72, False))
        anchors.append((p_tip, 0.86, is_sun))
        anchors.append((p_sub, 0.74, True))

    trunk_obj = create_mesh_object(f"{name}_Trunk", bm_tr, [mat_bark], col, uv_scale=0.6)
    trunk_obj["category"] = "step8_tree_trunk"

    bm_lf = bmesh.new()
    uv0 = bm_lf.loops.layers.uv.new("UVMap")
    for tip, sc, is_sun in anchors:
        n_cl = 3 if not slender else 4
        for k_c in range(n_cl):
            c = tip + Vector((rng.uniform(-0.55, 0.55), rng.uniform(-0.46, 0.46), rng.uniform(-0.38, 0.48)))
            c.z = max(c.z, min_leaf_z + 0.25)
            if clamp_y_min is not None:
                c.y = max(c.y, clamp_y_min + 0.36)
            if clamp_x_min is not None:
                c.x = max(c.x, clamp_x_min + 0.36)
            if clamp_x_max is not None:
                c.x = min(c.x, clamp_x_max - 0.36)
            sz_f = 0.62 if k_c >= 2 else 0.86
            m_idx = 0 if (is_sun or c.z > height * 0.62 or rng.random() < 0.46) else 1
            _add_crossed_foliage_cluster(
                bm_lf, uv0, c,
                size_xy=0.86 * sc * sz_f, size_z=0.74 * sc * sz_f,
                uv_rect=LEAF_ATLAS_REGIONS[rng.randrange(len(LEAF_ATLAS_REGIONS))],
                rng=rng, mat_index=m_idx,
                clamp_y_min=clamp_y_min, clamp_x_min=clamp_x_min, clamp_x_max=clamp_x_max, clamp_z_min=min_leaf_z,
            )

    # Airy top crown
    for _ in range(14):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        rad = rng.uniform(0.15, canopy_r * 0.82)
        c = Vector((bx + lx + math.cos(ang) * rad, by + ly + math.sin(ang) * rad, rng.uniform(height * 0.66, height * 1.05)))
        if clamp_y_min is not None:
            c.y = max(c.y, clamp_y_min + 0.36)
        if clamp_x_min is not None:
            c.x = max(c.x, clamp_x_min + 0.36)
        if clamp_x_max is not None:
            c.x = min(c.x, clamp_x_max - 0.36)
        _add_crossed_foliage_cluster(
            bm_lf, uv0, c,
            size_xy=0.88, size_z=0.76,
            uv_rect=LEAF_ATLAS_REGIONS[rng.randrange(len(LEAF_ATLAS_REGIONS))],
            rng=rng, mat_index=0 if rng.random() < 0.65 else 1,
            clamp_y_min=clamp_y_min, clamp_x_min=clamp_x_min, clamp_x_max=clamp_x_max, clamp_z_min=min_leaf_z,
        )

    # Right-edge framing drape for WestAlley_R1 (matching 00018.jpg full right-edge tree canopy!)
    if right_frame_drape:
        for cx, cy, cz, sc, m_idx in [
            (-6.85, 5.40, 3.85, 0.88, 1), (-6.50, 5.20, 4.45, 0.92, 1), (-6.35, 5.55, 5.05, 0.96, 0),
            (-6.10, 5.30, 5.65, 0.94, 0), (-5.85, 5.45, 6.25, 0.96, 0), (-5.68, 5.25, 6.85, 0.92, 0),
            (-5.95, 5.60, 7.35, 0.98, 0), (-5.65, 5.35, 7.80, 0.90, 0), (-6.20, 5.20, 8.20, 1.02, 0),
            (-6.60, 4.90, 6.10, 0.92, 1), (-6.70, 5.05, 5.15, 0.90, 1), (-6.95, 4.80, 4.20, 0.86, 1),
            (-6.15, 4.85, 5.40, 0.86, 1), (-5.78, 5.00, 5.95, 0.84, 0),
        ]:
            cx_lim = -5.240 if cz >= 4.80 else -6.150
            _add_crossed_foliage_cluster(
                bm_lf, uv0, Vector((cx, cy, cz)),
                size_xy=sc, size_z=sc * 0.82,
                uv_rect=LEAF_ATLAS_REGIONS[rng.randrange(len(LEAF_ATLAS_REGIONS))],
                rng=rng, mat_index=m_idx,
                clamp_x_max=cx_lim, clamp_z_min=3.30,
            )

    canopy_obj = create_mesh_object(f"{name}_Canopy", bm_lf, [mat_sun, mat_shad], col, preserve_uv0=True)
    canopy_obj["category"] = "step8_tree_canopy"
    return trunk_obj, canopy_obj


def rebuild_00018_exact_trees_shrubs_and_ivy(col_street: bpy.types.Collection) -> None:
    """Place BOTH Left Tree #1 (u~0.08) & Left Tree #2 (u~0.24), lush continuous ground shrubs (X[1.85..11.40]),
    Right framing tree ((-8.15, 5.25), u~0.98), and soft organic 2F NW trailing ivy!
    """
    mat_bark = bpy.data.materials["Mat_S8v42_TreeBark"]
    mat_sun = bpy.data.materials["Mat_S8v42_TreeLeaf_Sunlit"]
    mat_shad = bpy.data.materials["Mat_S8v42_TreeLeaf_Shadow"]
    mat_sh_top = bpy.data.materials["Mat_S8v42_ShrubLeaf_Top"]
    mat_sh_mid = bpy.data.materials["Mat_S8v42_ShrubLeaf_Mid"]
    mat_sh_bot = bpy.data.materials["Mat_S8v42_ShrubLeaf_Bot"]

    # 1. Extend roadside planter bed & upgrade West R1 tree pit to match new (-8.15, 5.25) trunk!
    old_bed = bpy.data.objects.get("Step8_Street_DryCleanerPlanterBed")
    if old_bed is not None:
        bpy.data.objects.remove(old_bed, do_unlink=True)
    bm_bed = bmesh.new()
    bx0, bx1, by0, by1 = 2.450, 11.650, 5.720, 7.180  # Stops cleanly before corridor mouth so teal-green steps show clearly!
    cw = 0.125
    _add_segmented_curb_x(bm_bed, bx0, bx1, by0, by0 + cw, -0.001, 0.145, seg_len=0.80, joint=0.006, mat_index=0)
    _add_segmented_curb_x(bm_bed, bx0, bx1, by1 - cw, by1, -0.001, 0.145, seg_len=0.80, joint=0.006, mat_index=0)
    _add_segmented_curb_y(bm_bed, bx0, bx0 + cw, by0 + cw, by1 - cw, -0.001, 0.145, seg_len=0.65, joint=0.006, mat_index=0)
    _add_segmented_curb_y(bm_bed, bx1 - cw, bx1, by0 + cw, by1 - cw, -0.001, 0.145, seg_len=0.65, joint=0.006, mat_index=0)
    add_box_bm(bm_bed, (bx0 + cw, by0 + cw, 0.000), (bx1 - cw, by1 - cw, 0.110), mat_index=1)
    for px, py in [(-8.15, 5.25), (-9.55, -5.50)]:
        _add_west_tree_pit_with_slotted_grate(bm_bed, px, py, mat_light_granite=2, mat_gravel=3, mat_iron=4)
    create_mesh_object(
        "Step8_Street_DryCleanerPlanterBed",
        bm_bed,
        [
            bpy.data.materials["Mat_S8v42_CurbGranite"],
            bpy.data.materials["Mat_S8v42_PlanterSoil"],
            bpy.data.materials["Mat_S9_LightGranite_TreeRim"],
            bpy.data.materials["Mat_S9_TreePitGravel"],
            bpy.data.materials["Mat_S9_TreeGrate_Iron"],
        ],
        col_street,
        uv_scale=0.8,
    )

    # 2. Rebuild BOTH Left Trees & Right Framing Tree at EXACT 00018.jpg Frustum Coordinates!
    for nm in (
        "Step8_Tree_NorthLeft_01_Trunk", "Step8_Tree_NorthLeft_01_Canopy",
        "Step8_Tree_NorthLeft_02_Trunk", "Step8_Tree_NorthLeft_02_Canopy",
        "Step8_Tree_WestAlley_R1_Trunk", "Step8_Tree_WestAlley_R1_Canopy",
        "Step8_Street_DryCleanerLowShrubs",
        "Step9_2_2F_OrganicIvy",
    ):
        o = bpy.data.objects.get(nm)
        if o is not None:
            bpy.data.objects.remove(o, do_unlink=True)

    # Left Tree #1: X = 5.05, Y = 6.32 -> u ~ 0.08 in 00018.jpg! Tall strong Zelkova framing far-left!
    _build_airy_street_tree(
        "Step8_Tree_NorthLeft_01",
        base_xy=(5.05, 6.32),
        height=9.40,
        canopy_r=2.35,
        lean_xy=(-0.14, 0.14),
        seed=29251,
        mat_bark=mat_bark, mat_sun=mat_sun, mat_shad=mat_shad, col=col_street,
        clamp_y_min=5.520,
        min_leaf_z=2.85,
        slender=False,
    )
    # Left Tree #2: X = 2.82, Y = 6.22 -> u ~ 0.22 in 00018.jpg! Clear of corridor mouth, filtering 2F left window!
    _build_airy_street_tree(
        "Step8_Tree_NorthLeft_02",
        base_xy=(2.82, 6.22),
        height=8.45,
        canopy_r=2.15,
        lean_xy=(-0.22, 0.12),
        seed=29252,
        mat_bark=mat_bark, mat_sun=mat_sun, mat_shad=mat_shad, col=col_street,
        clamp_y_min=5.520,
        clamp_x_min=0.750,  # safe outer street zone (Y >= 5.52 clears roof eave 5.424!), brushes gently near left edge of `2` just like 00018.jpg!
        min_leaf_z=2.45,
        slender=True,
    )
    # Right Tree R1: X = -8.15, Y = 5.25 -> u ~ 0.99 in 00018.jpg! Full lush right-edge foliage drape!
    _build_airy_street_tree(
        "Step8_Tree_WestAlley_R1",
        base_xy=(-8.15, 5.25),
        height=8.95,
        canopy_r=2.05,
        lean_xy=(0.18, -0.06),
        seed=29253,
        mat_bark=mat_bark, mat_sun=mat_sun, mat_shad=mat_shad, col=col_street,
        clamp_x_max=-6.150,
        min_leaf_z=3.20,
        slender=False,
        right_frame_drape=True,
    )

    # 3. ORGANIC TWO-CLUMP GROUND SHRUBS (stops cleanly at X=2.55 before corridor green steps, dips cleanly at X[3.55..4.40] so 20%off shows!)
    bm_sh = bmesh.new()
    uv0 = bm_sh.loops.layers.uv.new("UVMap")
    rng_s = random.Random(29255)
    xs_sh = [2.62 + i * 0.46 for i in range(19)]
    for sx in xs_sh:
        near_t1 = max(0.0, 1.0 - abs(sx - 5.05) / 1.15)
        near_t2 = max(0.0, 1.0 - abs(sx - 2.95) / 0.85)
        # Organic dip between the two trees (X[3.55..4.35]) so lower Dry Cleaner glass & 20%off read cleanly like 00018.jpg!
        mid_dip = 0.26 if (3.50 <= sx <= 4.35) else 0.0
        # Gentle taper at the corridor mouth (X < 2.80) so teal-green steps remain 100% unobstructed!
        edge_taper = 0.30 if sx < 2.78 else 0.0
        sh = max(0.32, 0.62 + 0.40 * max(near_t1, near_t2) - mid_dip - edge_taper + rng_s.uniform(-0.06, 0.08))
        sr = 0.50
        for z_frac, m_idx, cnt in [(0.22, 2, 5), (0.55, 1, 5), (0.88, 0, 5)]:
            for _ in range(cnt):
                pt = Vector((
                    sx + rng_s.uniform(-sr * 0.62, sr * 0.62),
                    6.40 + rng_s.uniform(-0.54, 0.50),
                    0.09 + sh * z_frac + rng_s.uniform(-0.06, 0.09),
                ))
                sz_c = rng_s.uniform(0.34, 0.50)
                _add_crossed_foliage_cluster(
                    bm_sh, uv0, pt,
                    size_xy=sz_c, size_z=sz_c * 0.76,
                    uv_rect=LEAF_ATLAS_REGIONS[rng_s.randrange(len(LEAF_ATLAS_REGIONS))],
                    rng=rng_s, mat_index=m_idx,
                    clamp_y_min=5.56, clamp_x_min=2.48, clamp_z_min=0.08,
                )
    sh_obj = create_mesh_object("Step8_Street_DryCleanerLowShrubs", bm_sh, [mat_sh_top, mat_sh_mid, mat_sh_bot], col_street, preserve_uv0=True)
    sh_obj["category"] = "step8_shrub"

    # 4. Soft Organic 2F NW Trailing Ivy (hide stiff old prongs; drape gently along right coping corner like 00018.jpg!)
    old_ivy = bpy.data.objects.get("Step7_2F_NW_TrailingIvy")
    if old_ivy is not None:
        old_ivy.hide_render = True
        old_ivy.hide_viewport = True

    m_iv_sun = _make_botanical_leaf_mat("Mat_S92_IvySoft_Sun", (102, 168, 66), (138, 198, 84), transl=0.32)
    m_iv_mid = _make_botanical_leaf_mat("Mat_S92_IvySoft_Mid", (58, 118, 52), (84, 146, 68), transl=0.20)
    m_iv_stem = make_gouache_mat("Mat_S92_IvyStem", (62, 84, 46), (78, 102, 58), rough=0.78)

    bm_iv = bmesh.new()
    rng_i = random.Random(29266)
    # Soft sunlit leafy ridge cleanly clearing 2F coping (Z_max=4.165, Y_max=5.018) & downspout (X~-3.08, Y~4.82) -> 0.0 mm clear!
    ivy_paths = [
        # Horizontal coping crest (cleanly above Z=4.225 & slightly proud of Y=5.06!)
        [Vector((-2.82, 5.07, 4.25)), Vector((-2.48, 5.08, 4.24)), Vector((-2.12, 5.09, 4.23)), Vector((-1.78, 5.10, 4.10)), Vector((-1.55, 5.11, 3.86))],
        [Vector((-2.72, 5.08, 4.28)), Vector((-2.30, 5.10, 4.25)), Vector((-1.95, 5.11, 4.14)), Vector((-1.68, 5.12, 3.92))],
        # Delicate downward trailing tendrils cleanly proud at Y >= 5.11 (clearing clapboard Y<=5.005!)
        [Vector((-1.92, 5.11, 4.22)), Vector((-1.82, 5.12, 4.00)), Vector((-1.72, 5.13, 3.76)), Vector((-1.62, 5.14, 3.56))],
        [Vector((-2.18, 5.11, 4.22)), Vector((-2.10, 5.12, 4.02)), Vector((-2.02, 5.13, 3.84))],
        # NW 45-deg chamfer crest foliage tucked slightly inward on top of coping clearing outer downspout!
        [Vector((-3.10, 4.56, 4.28)), Vector((-3.34, 4.32, 4.28)), Vector((-3.58, 4.08, 4.28)), Vector((-3.76, 3.90, 4.28))],
    ]
    for pi_idx, path in enumerate(ivy_paths):
        for k in range(len(path) - 1):
            p0, p1 = path[k], path[k + 1]
            add_cyl_bm(bm_iv, tuple(p0), tuple(p1), 0.007, 0.005, seg=5, mat_index=2)
            for s in range(7):
                t = s / 6.0
                pt = p0.lerp(p1, t) + Vector((rng_i.uniform(-0.04, 0.04), rng_i.uniform(0.01, 0.04), rng_i.uniform(0.0, 0.05)))
                if pi_idx < 4:
                    pt.y = max(pt.y, 5.105)
                    pt.x = max(pt.x, -2.86)
                else:
                    pt.z = max(pt.z, 4.255)
                _add_3d_sculpted_leaf(
                    bm_iv, pt,
                    yaw=rng_i.uniform(-0.85, 0.85),
                    pitch=rng_i.uniform(-0.35, 0.45) if pi_idx < 4 else rng_i.uniform(0.15, 0.65),
                    roll=rng_i.uniform(-0.25, 0.25),
                    length=rng_i.uniform(0.055, 0.095),
                    width=rng_i.uniform(0.042, 0.068),
                    arch=rng_i.uniform(0.010, 0.020),
                    mat_index=0 if (pt.z > 4.06 or rng_i.random() < 0.55) else 1,
                )
    create_mesh_object("Step9_2_2F_OrganicIvy", bm_iv, [m_iv_sun, m_iv_mid, m_iv_stem], col_street, uv_scale=1.0)


# =============================================================================
# 2. CORRIDOR GREEN STEPS, DRY CLEANER PROPORTIONS, & MUTED INTERIOR
# =============================================================================
def fix_corridor_green_steps_and_dry_cleaner() -> None:
    """Fix #7 (Teal-Green Entrance Steps!), #9 (Muted S03), #10 (Calm laundry interior), #11 (Scaled-down S05b)."""
    # 1. Iconic Teal-Green Painted Entrance Steps right beside Pet Shop rack!
    m_green_step = make_gouache_mat(
        "Mat_S92_CorridorSteps_TealGreen", (56, 148, 134), (78, 174, 158),
        rough=0.62, spec_ior=0.28, noise_scale=5.5, ao_soft=0.05, bump_strength=0.014,
    )
    for o in bpy.data.objects:
        if o.type == "MESH" and ("CorrStep" in o.name or "CorrFloor" in o.name):
            o.data.materials.clear()
            o.data.materials.append(m_green_step)

    # 2. Scale down garishly oversized `S05b` (`20%off 100円`) to ~0.58x & tuck lower-right like 00018.jpg!
    s5b = bpy.data.objects.get("Step7_Sign_S05b_CleanDiscount")
    if s5b is not None:
        xs = [v.co.x for v in s5b.data.vertices]
        zs = [v.co.z for v in s5b.data.vertices]
        x0, x1 = min(xs), max(xs)
        z0, z1 = min(zs), max(zs)
        # Target compact subtle position in the open right pane between Tree #1 (X=5.05) and Tree #2 (X=2.82):
        # X[3.70..4.22], Z[0.78..1.38] (0.52 x 0.60 m -> clearly visible peeking right above the shrub dip!)
        nx0, nx1, nz0, nz1 = 3.70, 4.22, 0.78, 1.38
        for v in s5b.data.vertices:
            tx = (v.co.x - x0) / max(x1 - x0, 1e-5)
            tz = (v.co.z - z0) / max(z1 - z0, 1e-5)
            v.co.x = nx0 + tx * (nx1 - nx0)
            v.co.z = nz0 + tz * (nz1 - nz0)
        s5b.data.update()

    # 3. Soften S03 yellow transom & S05a/S05b decals so they look like realistic translucent shop glass graphics!
    for m_nm, sat_v, val_v in [
        ("Mat_S7_Sign_S03_CleanPrice",    0.76, 0.72),
        ("Mat_S7_Sign_S05a_CleanShirt",   0.78, 0.84),
        ("Mat_S7_Sign_S05b_CleanDiscount",0.72, 0.78),
        ("Mat_S7_Sign_S07_PetPoster",     1.08, 1.12),  # Freshen powder-blue Puppy/Kitten poster!
    ]:
        mat = bpy.data.materials.get(m_nm)
        if mat and mat.use_nodes:
            nt = mat.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf and bsdf.inputs["Base Color"].is_linked:
                hsv = nt.nodes.get("S92_ToneTweak")
                if hsv is None:
                    src = bsdf.inputs["Base Color"].links[0].from_socket
                    hsv = nt.nodes.new("ShaderNodeHueSaturation")
                    hsv.name = "S92_ToneTweak"
                    nt.links.new(src, hsv.inputs["Color"])
                    nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])
                    tint = nt.nodes.get("S9_EmitTint")
                    if tint is not None:
                        rgba_ins = [s for s in tint.inputs if s.type == "RGBA"]
                        nt.links.new(hsv.outputs["Color"], rgba_ins[0])
                hsv.inputs["Saturation"].default_value = sat_v
                hsv.inputs["Value"].default_value = val_v

    # 4. Mute loud rainbow laundry stripes inside Dry Cleaner to calm Japanese pastel shirts!
    make_gouache_mat("Mat_S7_Prop_Pink", (196, 174, 180), (208, 188, 194), rough=0.80, ao_soft=0.04, bump_strength=0.0)
    make_gouache_mat("Mat_S7_Prop_Blue", (152, 174, 198), (168, 188, 210), rough=0.78, ao_soft=0.04, bump_strength=0.0)
    make_gouache_mat("Mat_S7_Prop_Cream", (214, 212, 206), (226, 224, 218), rough=0.80, ao_soft=0.04, bump_strength=0.0)


# =============================================================================
# 3. REFINED PET SHOP RACK (FIXED L/R CAT BEDS + REALISTIC MUTED GOODS) & HUGE LUSH 3D POTS
# =============================================================================
def rebuild_authentic_pet_rack_and_lush_pots(col_street: bpy.types.Collection) -> None:
    """Fix #18-#25:
      - Cat beds FIXED: Plum-Mauve at SCREEN-LEFT (X=2.04), Mint-Sage at SCREEN-RIGHT (X=1.68), patterned plush!
      - 6 distinct muted Japanese retail items (ZERO cartoon red/yellow Lego blocks!).
      - Slimmer dark-brown wire rack tight to glass.
      - Compact muted brown round pot + HUGE exploding 160-leaf 3D foliage overlapping S07 poster corner!
      - Ultra-low dark terracotta trough + dense 340 tiny delicate 3D herb leaves!
    """
    for nm in ("Step8_Street_PetShopRackAndPots", "Step8_Street_PetShopPlanterFoliage"):
        o = bpy.data.objects.get(nm)
        if o is not None:
            bpy.data.objects.remove(o, do_unlink=True)

    m_bronze = make_gouache_mat("Mat_S92_RackSlimBronze", (48, 38, 36), (62, 50, 46), rough=0.46, metallic=0.44, ao_soft=0.04, bump_strength=0.0)
    m_cat_plum = make_sign_mat("Mat_S92_CatIgloo_PlumPat", CAT_PLUM_TEX, use_alpha=False, rough=0.90, emit_strength=0.0)
    m_cat_mint = make_sign_mat("Mat_S92_CatIgloo_MintPat", CAT_MINT_TEX, use_alpha=False, rough=0.90, emit_strength=0.0)
    m_inside = bpy.data.materials["Mat_S8v42_PetDomeInside"]
    m_fleece = make_gouache_mat("Mat_S92_CatInnerTag", (226, 220, 208), (238, 232, 220), rough=0.92, ao_soft=0.04, bump_strength=0.0)
    m_pack_v2 = make_sign_mat("Mat_S92_PetRack_AtlasV2", PET_ATLAS_V2, use_alpha=False, rough=0.52, emit_strength=0.0, coat=0.08)
    m_pot_round = make_gouache_mat("Mat_S92_PotWovenWarmBrown", (158, 108, 72), (176, 126, 88), rough=0.80, noise_scale=18.0, aniso_xyz=(1.0, 1.0, 5.0), ao_soft=0.08, bump_strength=0.022)
    m_pot_trough = make_gouache_mat("Mat_S92_PotDarkClayTrough", (126, 78, 56), (144, 92, 68), rough=0.82, noise_scale=12.0, ao_soft=0.08, bump_strength=0.018)
    m_soil = bpy.data.materials["Mat_S8v42_PlanterSoil"]

    bm = bmesh.new()
    uv0 = bm.loops.layers.uv.new("UVMap")
    # 0=bronze, 1=cat_plum, 2=cat_mint, 3=inside, 4=fleece, 5=pack_v2, 6=pot_round, 7=pot_trough, 8=soil

    # Slimmer, sleeker dark-brown 5-tier wire display rack tight against glass (X[1.50..2.22], Y[3.88..4.21])
    rx0, rx1 = 1.500, 2.220
    ry0, ry1 = 3.885, 4.210
    for px in (rx0 + 0.008, rx1 - 0.008):
        for py in (ry0 + 0.008, ry1 - 0.008):
            add_cyl_bm(bm, (px, py, 0.000), (px, py, 1.380), 0.007, 0.007, seg=8, mat_index=0)
    for sz_r in (0.10, 0.32, 0.54, 0.76, 0.98, 1.20, 1.36):
        add_cyl_bm(bm, (rx0 + 0.008, ry0 + 0.008, sz_r), (rx0 + 0.008, ry1 - 0.008, sz_r), 0.004, 0.004, seg=6, mat_index=0)
        add_cyl_bm(bm, (rx1 - 0.008, ry0 + 0.008, sz_r), (rx1 - 0.008, ry1 - 0.008, sz_r), 0.004, 0.004, seg=6, mat_index=0)
    for wy in (ry0 + 0.10, ry0 + 0.20):
        add_cyl_bm(bm, (rx0 + 0.008, wy, 0.10), (rx0 + 0.008, wy, 1.36), 0.0035, 0.0035, seg=6, mat_index=0)
        add_cyl_bm(bm, (rx1 - 0.008, wy, 0.10), (rx1 - 0.008, wy, 1.36), 0.0035, 0.0035, seg=6, mat_index=0)

    shelf_zs = (0.090, 0.375, 0.655, 0.935, 1.215)
    for sz in shelf_zs:
        add_box_bm(bm, (rx0, ry0, sz), (rx1, ry1, sz + 0.010), bevel_r=0.002, mat_index=0)
        add_cyl_bm(bm, (rx0 + 0.008, ry1 - 0.006, sz + 0.036), (rx1 - 0.008, ry1 - 0.006, sz + 0.036), 0.0035, 0.0035, seg=6, mat_index=0)

    # Tier 1 (Bottom): 3 muted grey-white/slate stacked bulk pad bags (Row1 Col2: u[0.67..0.99], v[0.01..0.49])
    uv_t1 = (0.675, 0.01, 0.992, 0.49)
    for ci in range(3):
        bx0 = rx0 + 0.018 + ci * 0.232
        bx1 = bx0 + 0.214
        for si in range(2):
            bz0 = 0.101 + si * 0.118
            _add_uv_box_bm(bm, uv0, (bx0, ry0 + 0.025, bz0), (bx1, ry1 - 0.018, bz0 + 0.110), uv_t1, mat_index=5, bevel_r=0.014)

    # Tier 2: 3 muted Japanese navy-white boxes (Row1 Col1: u[0.34..0.66], v[0.01..0.49])
    uv_t2 = (0.342, 0.01, 0.658, 0.49)
    for ci in range(3):
        bx0 = rx0 + 0.022 + ci * 0.228
        bx1 = bx0 + 0.208
        _add_uv_box_bm(bm, uv0, (bx0, ry0 + 0.035, 0.386), (bx1, ry1 - 0.022, 0.618), uv_t2, mat_index=5, bevel_r=0.010)

    # Tier 3: 3 DISTINCT soft pet-food pouches (Screen-left=Plum-Indigo, Center=Slate-Lavender, Screen-right=Oatmeal-Tan!)
    # Note: +X is Screen-Left! So ci=2 (+X) gets Bag A, ci=1 gets Bag B, ci=0 (-X) gets Bag C!
    t3_uvs = [
        (0.675, 0.51, 0.992, 0.99),  # Screen-right (-X): Oatmeal-tan
        (0.342, 0.51, 0.658, 0.99),  # Center: Dusty slate-lavender
        (0.008, 0.51, 0.325, 0.99),  # Screen-left (+X): Deep plum-indigo
    ]
    for ci in range(3):
        bx0 = rx0 + 0.024 + ci * 0.226
        bx1 = bx0 + 0.202
        _add_uv_box_bm(bm, uv0, (bx0, ry0 + 0.045, 0.666), (bx1, ry1 - 0.026, 0.898), t3_uvs[ci], mat_index=5, bevel_r=0.016)

    # Tier 4: 7 slender white/pastel hanging bottles/sachets (Row1 Col0: u[0.01..0.32], v[0.01..0.49])
    uv_t4 = (0.008, 0.01, 0.325, 0.49)
    for bi in range(7):
        bx0 = rx0 + 0.026 + bi * 0.096
        bx1 = bx0 + 0.074
        _add_uv_box_bm(bm, uv0, (bx0, ry0 + 0.08, 0.946), (bx1, ry1 - 0.032, 1.155), uv_t4, mat_index=5, bevel_r=0.012)
        # Slender bottle cap/hang-tab top
        add_cyl_bm(bm, (0.5 * (bx0 + bx1), ry1 - 0.07, 1.152), (0.5 * (bx0 + bx1), ry1 - 0.07, 1.192), 0.016, 0.013, seg=8, mat_index=4)

    # Tier 5 (Top): FIXED L/R ORDER! Plum-Mauve at X=2.04 (SCREEN-LEFT!), Mint-Sage at X=1.68 (SCREEN-RIGHT!)
    # Softer, wider, slightly squashed plush pet-bed silhouette + patterned plush fabric UVs!
    for row_dy, sc_row in [(0.02, 1.00), (-0.11, 0.90)]:
        for bx, m_dome in [(2.040, 1), (1.680, 2)]:  # +X (2.04) = Screen-Left Plum! -X (1.68) = Screen-Right Mint!
            by = 4.07 + row_dy
            bz = 1.226
            rings = [
                (0.000, 0.165), (0.032, 0.194), (0.090, 0.200), (0.148, 0.190),
                (0.200, 0.164), (0.244, 0.122), (0.278, 0.068), (0.296, 0.024),
            ]
            faces_before = set(bm.faces)
            for k in range(len(rings) - 1):
                z_a, r_a = bz + rings[k][0] * sc_row, rings[k][1] * sc_row
                z_b, r_b = bz + rings[k + 1][0] * sc_row, rings[k + 1][1] * sc_row
                add_cyl_bm(bm, (bx, by, z_a), (bx, by, z_b), r_a, r_b, seg=24, mat_index=m_dome)
            # Cylindrical UV mapping so the delicate lace/motif pattern wraps cleanly around the plush cat bed!
            for f in bm.faces:
                if f not in faces_before:
                    for lp in f.loops:
                        co = lp.vert.co
                        ang = math.atan2(co.y - by, co.x - bx)
                        u = (ang + math.pi) / (2.0 * math.pi)
                        v = max(0.0, min(1.0, (co.z - bz) / (0.30 * sc_row)))
                        lp[uv0].uv = (u, v)
            if row_dy >= 0.0:
                # Wider arched dark cat-cave opening + light fleece cushion/tag inside!
                add_cyl_bm(bm, (bx, by + 0.135, bz + 0.098), (bx, by + 0.198, bz + 0.098), 0.095, 0.092, seg=18, mat_index=3)
                add_box_bm(bm, (bx - 0.072, by + 0.145, bz + 0.030), (bx + 0.072, by + 0.202, bz + 0.074), bevel_r=0.015, mat_index=4)

    # --- COMPACT MUTED BROWN POTS (matching Crop 2 proportions: pot is small, plants are HUGE & lush!) ---
    pot_x, pot_y = -1.280, 4.090
    # Compact warm-brown woven/matte low round bowl (H=0.160 m, r_max=0.162 m, NO orange spring ribs!)
    bowl_rings = [
        (0.000, 0.092), (0.032, 0.132), (0.078, 0.158), (0.125, 0.162), (0.158, 0.154),
    ]
    for k in range(len(bowl_rings) - 1):
        add_cyl_bm(bm, (pot_x, pot_y, bowl_rings[k][0]), (pot_x, pot_y, bowl_rings[k + 1][0]), bowl_rings[k][1], bowl_rings[k + 1][1], seg=22, mat_index=6)
    add_cyl_bm(bm, (pot_x, pot_y, 0.125), (pot_x, pot_y, 0.152), 0.144, 0.144, seg=18, mat_index=8)

    # Ultra-low dark muted terracotta-brown trough (H=0.105 m!)
    add_box_bm(bm, (-2.04, 3.95, 0.000), (-1.49, 4.21, 0.092), bevel_r=0.008, mat_index=7)
    add_box_bm(bm, (-2.055, 3.938, 0.086), (-1.475, 4.222, 0.108), bevel_r=0.006, mat_index=7)
    add_box_bm(bm, (-2.01, 3.97, 0.088), (-1.52, 4.19, 0.105), mat_index=8)

    rack_obj = create_mesh_object(
        "Step8_Street_PetShopRackAndPots",
        bm,
        [m_bronze, m_cat_plum, m_cat_mint, m_inside, m_fleece, m_pack_v2, m_pot_round, m_pot_trough, m_soil],
        col_street,
        preserve_uv0=True,
    )
    for f in rack_obj.data.polygons:
        f.use_smooth = True

    # --- HUGE LUSH EXPLODING 3D BOTANICAL FOLIAGE (2.5x pot size, overlapping S07 poster corner like 00018.jpg!) ---
    m_lf_lime = _make_botanical_leaf_mat("Mat_S92_PotLeaf_Lime", (118, 182, 54), (154, 210, 72), transl=0.35)
    m_lf_em = _make_botanical_leaf_mat("Mat_S92_PotLeaf_Emer", (64, 134, 48), (94, 166, 62), transl=0.24)
    m_lf_dp = _make_botanical_leaf_mat("Mat_S92_PotLeaf_Deep", (38, 86, 36), (56, 114, 46), transl=0.14)
    m_stem = make_gouache_mat("Mat_S92_PotStem", (64, 102, 40), (84, 126, 52), rough=0.74)

    bm_fl = bmesh.new()
    rng = random.Random(29291)
    # Left Round Bowl: 165 slender airy curved leaves forming a big 0.56m wide x 0.44m tall radiant bush!
    for tier_z, n_lf, r_off, len_r, wid_r, pitch_r, m_idx in [
        (0.18, 42, 0.10, (0.14, 0.24), (0.052, 0.082), (-0.18, 0.25), 2),
        (0.26, 62, 0.09, (0.16, 0.26), (0.048, 0.078), ( 0.12, 0.68), 1),
        (0.34, 62, 0.08, (0.13, 0.22), (0.042, 0.068), ( 0.42, 1.08), 0),
    ]:
        for i in range(n_lf):
            yaw = (2.0 * math.pi * i / float(n_lf)) + rng.uniform(-0.24, 0.24)
            ox_l = pot_x + math.cos(yaw) * rng.uniform(0.01, r_off)
            oy_l = pot_y + math.sin(yaw) * rng.uniform(0.01, r_off)
            oz_l = tier_z + rng.uniform(-0.04, 0.06)
            if i % 3 == 0:
                add_cyl_bm(bm_fl, (pot_x + math.cos(yaw) * 0.02, pot_y + math.sin(yaw) * 0.02, 0.14), (ox_l, oy_l, oz_l), 0.004, 0.0025, seg=4, mat_index=3)
            _add_3d_sculpted_leaf(
                bm_fl, Vector((ox_l, oy_l, oz_l)),
                yaw=yaw - math.pi * 0.5,
                pitch=rng.uniform(*pitch_r),
                roll=rng.uniform(-0.35, 0.35),
                length=rng.uniform(*len_r),
                width=rng.uniform(*wid_r),
                arch=rng.uniform(0.025, 0.055),
                mat_index=m_idx,
            )

    # Right Low Trough: 340 tiny delicate 3-5 cm leaves packed into a dense finely textured lush herb cushion!
    for _ in range(340):
        lx = rng.uniform(-2.05, -1.48)
        ly = rng.uniform(3.94, 4.22)
        nx = (lx - (-1.765)) / 0.30
        ny = (ly - 4.08) / 0.16
        mound = max(0.0, 1.0 - 0.45 * (nx * nx + ny * ny))
        lz = 0.105 + mound * rng.uniform(0.03, 0.175)
        m_i = 0 if lz > 0.215 else (1 if lz > 0.155 else 2)
        _add_3d_sculpted_leaf(
            bm_fl, Vector((lx, ly, lz)),
            yaw=rng.uniform(0.0, 2.0 * math.pi),
            pitch=rng.uniform(0.05, 0.95),
            roll=rng.uniform(-0.42, 0.42),
            length=rng.uniform(0.032, 0.060),
            width=rng.uniform(0.020, 0.036),
            arch=rng.uniform(0.006, 0.015),
            mat_index=m_i,
        )

    create_mesh_object("Step8_Street_PetShopPlanterFoliage", bm_fl, [m_lf_lime, m_lf_em, m_lf_dp, m_stem], col_street, uv_scale=1.0)


# =============================================================================
# 4. REALISTIC DIRTY GLASS, NO FAKE CEILING PANCAKES, S06 SPACING, & 283 INNER TAPE + SHEER CURTAIN
# =============================================================================
def _build_dirty_reflective_pet_glass() -> bpy.types.Material:
    """Upgraded Pet Shop Glass with visible realistic micro-dust/rain-streak grime, crisp glossy tree
    & street reflections, AND balanced lower-72% translucent frosted privacy film!
    """
    mat, nt = _new_mat("Mat_S91_PetGlass_SplitFrosted")
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_z = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep_z.inputs["Vector"])

    film_mask = nt.nodes.new("ShaderNodeMapRange")
    film_mask.clamp = True
    film_mask.inputs["From Min"].default_value = 1.875
    film_mask.inputs["From Max"].default_value = 1.890
    film_mask.inputs["To Min"].default_value = 1.0
    film_mask.inputs["To Max"].default_value = 0.0
    nt.links.new(sep_z.outputs["Z"], film_mask.inputs["Value"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.55, 0.55, 0.55)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    tex_r = nt.nodes.new("ShaderNodeTexImage")
    im_r = _load_img(GLASS_ROUGH_V2)
    im_r.colorspace_settings.name = "Non-Color"
    tex_r.image = im_r
    tex_r.extension = "REPEAT"
    tex_r.projection = "BOX"
    nt.links.new(mp.outputs["Vector"], tex_r.inputs["Vector"])

    tex_g = nt.nodes.new("ShaderNodeTexImage")
    im_g = _load_img(GLASS_MASK_V2)
    im_g.colorspace_settings.name = "Non-Color"
    tex_g.image = im_g
    tex_g.extension = "REPEAT"
    tex_g.projection = "BOX"
    nt.links.new(mp.outputs["Vector"], tex_g.inputs["Vector"])

    # Dusty grime surface layer (breaks sterile plastic look!)
    grime_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    grime_bsdf.inputs["Base Color"].default_value = srgb(168, 174, 180)
    grime_bsdf.inputs["Roughness"].default_value = 0.62

    # Crisp Glossy Fresnel reflection (strong enough to reflect outdoor trees & invisible street buildings!)
    gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
    gloss.inputs["Color"].default_value = srgb(218, 232, 242)
    nt.links.new(tex_r.outputs["Color"], gloss.inputs["Roughness"])

    fres = nt.nodes.new("ShaderNodeFresnel")
    fres.inputs["IOR"].default_value = 1.54
    f_add = nt.nodes.new("ShaderNodeMath")
    f_add.operation = "ADD"
    f_add.use_clamp = True
    f_add.inputs[1].default_value = 0.34
    nt.links.new(fres.outputs["Fac"], f_add.inputs[0])

    # Upper Clear Dusty Reflective Glass (Z > 1.88 m)
    trans_up = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans_up.inputs["Color"].default_value = srgb(224, 232, 236)

    g_up_fac = nt.nodes.new("ShaderNodeMath")
    g_up_fac.operation = "MULTIPLY"
    g_up_fac.use_clamp = True
    g_up_fac.inputs[1].default_value = 0.28
    nt.links.new(tex_g.outputs["Color"], g_up_fac.inputs[0])

    m_up_d = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(g_up_fac.outputs["Value"], m_up_d.inputs["Fac"])
    nt.links.new(trans_up.outputs["BSDF"], m_up_d.inputs[1])
    nt.links.new(grime_bsdf.outputs["BSDF"], m_up_d.inputs[2])

    mix_upper = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(f_add.outputs["Value"], mix_upper.inputs["Fac"])
    nt.links.new(m_up_d.outputs["Shader"], mix_upper.inputs[1])
    nt.links.new(gloss.outputs["BSDF"], mix_upper.inputs[2])

    # Lower Dirty Semi-Frosted Privacy Film (Z <= 1.88 m): catches dappled shadows + visible grime + tree reflection!
    trans_lo = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans_lo.inputs["Color"].default_value = srgb(238, 236, 228)
    transl_lo = nt.nodes.new("ShaderNodeBsdfTranslucent")
    transl_lo.inputs["Color"].default_value = srgb(236, 230, 214)

    frost_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    frost_bsdf.inputs["Base Color"].default_value = srgb(212, 208, 198)
    frost_bsdf.inputs["Roughness"].default_value = 0.38
    if "Coat Weight" in frost_bsdf.inputs:
        frost_bsdf.inputs["Coat Weight"].default_value = 0.70
        frost_bsdf.inputs["Coat Roughness"].default_value = 0.08

    m_lo1 = nt.nodes.new("ShaderNodeMixShader")
    m_lo1.inputs["Fac"].default_value = 0.16
    nt.links.new(trans_lo.outputs["BSDF"], m_lo1.inputs[1])
    nt.links.new(transl_lo.outputs["BSDF"], m_lo1.inputs[2])

    m_lo2 = nt.nodes.new("ShaderNodeMixShader")
    m_lo2.inputs["Fac"].default_value = 0.18
    nt.links.new(m_lo1.outputs["Shader"], m_lo2.inputs[1])
    nt.links.new(frost_bsdf.outputs["BSDF"], m_lo2.inputs[2])

    # Blend visible grime + glossy tree reflection onto the lower frosted glass too!
    g_lo_fac = nt.nodes.new("ShaderNodeMath")
    g_lo_fac.operation = "MULTIPLY"
    g_lo_fac.use_clamp = True
    g_lo_fac.inputs[1].default_value = 0.18
    nt.links.new(tex_g.outputs["Color"], g_lo_fac.inputs[0])

    m_lo_d = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(g_lo_fac.outputs["Value"], m_lo_d.inputs["Fac"])
    nt.links.new(m_lo2.outputs["Shader"], m_lo_d.inputs[1])
    nt.links.new(grime_bsdf.outputs["BSDF"], m_lo_d.inputs[2])

    r_lo_fac = nt.nodes.new("ShaderNodeMath")
    r_lo_fac.operation = "MULTIPLY"
    r_lo_fac.use_clamp = True
    r_lo_fac.inputs[1].default_value = 0.72
    nt.links.new(f_add.outputs["Value"], r_lo_fac.inputs[0])

    mix_lower = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(r_lo_fac.outputs["Value"], mix_lower.inputs["Fac"])
    nt.links.new(m_lo_d.outputs["Shader"], mix_lower.inputs[1])
    nt.links.new(gloss.outputs["BSDF"], mix_lower.inputs[2])

    mix_split = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(film_mask.outputs["Result"], mix_split.inputs["Fac"])
    nt.links.new(mix_upper.outputs["Shader"], mix_split.inputs[1])
    nt.links.new(mix_lower.outputs["Shader"], mix_split.inputs[2])

    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_split.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(trans_up.outputs["BSDF"], mix_sh.inputs[2])

    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def fix_glass_grime_pet_pancakes_s06_and_283_sheer(col_street: bpy.types.Collection) -> None:
    """Fix #14, #15, #17, #28, #29:
      - Upgrade Pet Shop & 283 glass with visibly realistic grime + tree/street reflections.
      - Hide ugly floating white ceiling light pancakes inside Pet Shop from camera rays!
      - Tighten `Dogs` & `AmpCats` spacing, sleeken `pet shop`.
      - Move `S01` 283 tape INSIDE outer glass (Y=3.748) & add soft sheer diffuser curtain (Y=3.695) harmonizing 0010!
    """
    _build_dirty_reflective_pet_glass()

    # Strengthen micro-dust grime on 283 & Dry Cleaner glass too!
    for gnm, base_r, gr_amt in [
        ("Mat_S7_Glass_283Clear", 0.22, 0.16),
        ("Mat_S7_Glass_CleanBlueGrey", 0.28, 0.20),
    ]:
        mat = bpy.data.materials.get(gnm)
        if mat and mat.use_nodes:
            for n in mat.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image and "Rough" in n.image.name:
                    im_r = _load_img(GLASS_ROUGH_V2)
                    im_r.colorspace_settings.name = "Non-Color"
                    n.image = im_r
                elif n.type == "MATH" and n.operation == "ADD":
                    n.inputs[1].default_value = base_r

    # Hide fake white ceiling light disks inside Pet Shop from Camera Rays (keeps lighting, zero CGI pancakes!)
    mat_disk = bpy.data.materials.get("Mat_S7_Pet_CeilingLight")
    if mat_disk and mat_disk.use_nodes:
        nt = mat_disk.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = srgb(255, 240, 206)
        em.inputs["Strength"].default_value = 12.0
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        lp = nt.nodes.new("ShaderNodeLightPath")
        mx = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs["Fac"])
        nt.links.new(em.outputs["Emission"], mx.inputs[1])
        nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
        nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])

    # Tighten `Dogs` closer to `& Cats` (eliminate awkward center gap) & sleeken `pet shop` slightly
    o_dogs = bpy.data.objects.get("Step7_Sign_S06_Dogs")
    if o_dogs is not None:
        for v in o_dogs.data.vertices:
            v.co.x -= 0.16  # slide toward center seam (closer to `& Cats`)
        o_dogs.data.update()
    o_ps = bpy.data.objects.get("Step7_Sign_S06_PetShop")
    if o_ps is not None:
        xs = [v.co.x for v in o_ps.data.vertices]
        zs = [v.co.z for v in o_ps.data.vertices]
        cx, cz = 0.5 * (min(xs) + max(xs)), 0.5 * (min(zs) + max(zs))
        for v in o_ps.data.vertices:
            v.co.x = cx + (v.co.x - cx) * 0.88
            v.co.z = cz + (v.co.z - cz) * 0.88
        o_ps.data.update()
        # Split `pet shop` onto its own white material so night `Dogs & Cats` turns dark slate while `pet shop` stays WHITE (matching 00319.jpg!)
        base_m = bpy.data.materials.get("Mat_S7_Sign_S06_PetGlassText")
        if base_m is not None:
            ps_m = bpy.data.materials.get("Mat_S92_Sign_S06_PetShopWhite")
            if ps_m is None:
                ps_m = base_m.copy()
                ps_m.name = "Mat_S92_Sign_S06_PetShopWhite"
            o_ps.data.materials.clear()
            o_ps.data.materials.append(ps_m)

    # Move `S01` 283 yellow tape INSIDE the outer 283 glass (Y = 3.748 m, behind glass at Y = 3.78..3.83 m!)
    # so real sky/tree diagonal reflections sweep naturally OVER the yellow tape just like 00018.jpg!
    o_283 = bpy.data.objects.get("Step7_Sign_S01_283Tape")
    if o_283 is not None:
        for v in o_283.data.vertices:
            v.co.y = 3.748
        o_283.data.update()

    # Add soft sheer translucent interior curtain veil (Y = 3.695 m, strictly clear of 0010 Y<=3.664 & glass Y>=3.755!)
    # Harmonizes 0010's dark left doorframe vs bright right ceiling while keeping true 3D room depth softly visible!
    old_sh = bpy.data.objects.get("Step9_2_283_SheerDiffuser")
    if old_sh is not None:
        bpy.data.objects.remove(old_sh, do_unlink=True)
    mat_sh, nt_sh = _new_mat("Mat_S92_283_SheerCurtain")
    out_sh = nt_sh.nodes.new("ShaderNodeOutputMaterial")
    tr_sh = nt_sh.nodes.new("ShaderNodeBsdfTransparent")
    tr_sh.inputs["Color"].default_value = srgb(244, 248, 250)
    bsdf_sh = nt_sh.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_sh.name = "S92_Sheer_BSDF"
    bsdf_sh.inputs["Base Color"].default_value = srgb(186, 206, 220)
    bsdf_sh.inputs["Roughness"].default_value = 0.78
    bsdf_sh.inputs["Emission Color"].default_value = srgb(255, 222, 148)
    bsdf_sh.inputs["Emission Strength"].default_value = 0.0
    mx_sh = nt_sh.nodes.new("ShaderNodeMixShader")
    mx_sh.name = "S92_Sheer_Opacity"
    mx_sh.inputs["Fac"].default_value = 0.44  # 56% see-through to real 0010 + 44% soft harmonizing sheer curtain!
    nt_sh.links.new(tr_sh.outputs["BSDF"], mx_sh.inputs[1])
    nt_sh.links.new(bsdf_sh.outputs["BSDF"], mx_sh.inputs[2])
    lp_sh = nt_sh.nodes.new("ShaderNodeLightPath")
    mx_shad = nt_sh.nodes.new("ShaderNodeMixShader")
    nt_sh.links.new(lp_sh.outputs["Is Shadow Ray"], mx_shad.inputs["Fac"])
    nt_sh.links.new(mx_sh.outputs["Shader"], mx_shad.inputs[1])
    nt_sh.links.new(tr_sh.outputs["BSDF"], mx_shad.inputs[2])
    nt_sh.links.new(mx_shad.outputs["Shader"], out_sh.inputs["Surface"])

    bm_c = bmesh.new()
    # Strictly inside 283 window opening X[-1.92, 2.12], Z[4.24, 5.51], Y=3.695 (31mm clear of 0010 & 53mm clear of S01!)
    v0 = bm_c.verts.new((-1.92, 3.695, 4.24))
    v1 = bm_c.verts.new(( 2.12, 3.695, 4.24))
    v2 = bm_c.verts.new(( 2.12, 3.695, 5.51))
    v3 = bm_c.verts.new((-1.92, 3.695, 5.51))
    bm_c.faces.new((v0, v1, v2, v3))
    create_mesh_object("Step9_2_283_SheerDiffuser", bm_c, [mat_sh], col_street, uv_scale=1.0)


# =============================================================================
# 5. WEATHERED CEDAR CLAPBOARD, WORN TACTILE PAVING, & LIVED-IN SIDEWALK PAVERS
# =============================================================================
def apply_lived_in_weathering_materials() -> None:
    """Fix #32 (weathered dusty rose-brown cedar with bleached lower highlight) & #34 (worn tactile & pavers)."""
    # 1. Weathered Dusty Rose-Brown Cedar Clapboard with horizontal plank variation & bleached sun-worn patina!
    mat_c, nt = _new_mat("Mat_S7_Wood_CedarClap")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.76
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.24

    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_z = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep_z.inputs["Vector"])

    # Horizontal plank-band noise (weathered cedar tone shifts across planks!)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.45, 0.45, 7.5)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 2.6
    ns.inputs["Detail"].default_value = 6.0
    ns.inputs["Roughness"].default_value = 0.62
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])

    rmp = nt.nodes.new("ShaderNodeValToRGB")
    rmp.color_ramp.elements[0].position = 0.26
    rmp.color_ramp.elements[0].color = srgb(112, 74, 80)   # weathered dusty plum-brown
    e_m = rmp.color_ramp.elements.new(0.56)
    e_m.color = srgb(138, 94, 98)                         # dusty rose-cedar
    rmp.color_ramp.elements[2].position = 0.84
    rmp.color_ramp.elements[2].color = srgb(168, 134, 134)# sun-bleached pale weathered wood streak!
    nt.links.new(ns.outputs["Fac"], rmp.inputs["Fac"])

    # Subtle sun-bleached lower-lip patina along Z=2.90..3.18 (matches 00018.jpg bright weathered bottom planks above Pet Shop!)
    lip_mr = nt.nodes.new("ShaderNodeMapRange")
    lip_mr.clamp = True
    lip_mr.inputs["From Min"].default_value = 2.92
    lip_mr.inputs["From Max"].default_value = 3.24
    lip_mr.inputs["To Min"].default_value = 0.26
    lip_mr.inputs["To Max"].default_value = 0.0
    nt.links.new(sep_z.outputs["Z"], lip_mr.inputs["Value"])

    # Only apply on 2F lower band (mask out 3F Z > 4.2)
    is_2f = nt.nodes.new("ShaderNodeMath")
    is_2f.operation = "LESS_THAN"
    is_2f.inputs[1].default_value = 4.2
    nt.links.new(sep_z.outputs["Z"], is_2f.inputs[0])
    lip_fac = nt.nodes.new("ShaderNodeMath")
    lip_fac.operation = "MULTIPLY"
    nt.links.new(lip_mr.outputs["Result"], lip_fac.inputs[0])
    nt.links.new(is_2f.outputs["Value"], lip_fac.inputs[1])

    mix_bleach = nt.nodes.new("ShaderNodeMix")
    mix_bleach.data_type = "RGBA"
    rgba_ins = [s for s in mix_bleach.inputs if s.type == "RGBA"]
    rgba_out = [s for s in mix_bleach.outputs if s.type == "RGBA"][0]
    nt.links.new(lip_fac.outputs["Value"], mix_bleach.inputs[0])
    nt.links.new(rmp.outputs["Color"], rgba_ins[0])
    rgba_ins[1].default_value = srgb(206, 184, 182)
    nt.links.new(rgba_out, bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.028
    bump.inputs["Distance"].default_value = 0.005
    nt.links.new(ns.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # 2. Sun-worn muted Japanese ochre tactile paving (NO garish neon construction yellow!)
    make_gouache_mat(
        "Mat_S8v42_TactileYellow", (188, 158, 72), (208, 178, 88),
        rough=0.72, spec_ior=0.20, noise_scale=7.5, ao_soft=0.07, bump_strength=0.020,
    )
    # 3. Slightly weathered warm-grey sandstone bollards (less stark white plastic!)
    make_gouache_mat(
        "Mat_S8v42_BollardSandstone", (178, 168, 166), (198, 188, 186),
        rough=0.82, spec_ior=0.18, noise_scale=9.0, ao_soft=0.08, bump_strength=0.022,
    )
    # 4. Subtle lived-in grime mottling on 2K Sidewalk & West Alley Pavers (adds subtle dark/warm blotches!)
    for pnm in ("Mat_S8v42_SidewalkPaver_2K", "Mat_S8v42_WestAlleyTile_2K"):
        mp_mat = bpy.data.materials.get(pnm)
        if mp_mat and mp_mat.use_nodes:
            nt_p = mp_mat.node_tree
            bsdf_p = next((n for n in nt_p.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf_p and bsdf_p.inputs["Base Color"].is_linked and nt_p.nodes.get("S92_PaverGrime") is None:
                src = bsdf_p.inputs["Base Color"].links[0].from_socket
                tc_p = nt_p.nodes.new("ShaderNodeTexCoord")
                ns_p = nt_p.nodes.new("ShaderNodeTexNoise")
                ns_p.inputs["Scale"].default_value = 0.45
                ns_p.inputs["Detail"].default_value = 5.0
                nt_p.links.new(tc_p.outputs["Object"], ns_p.inputs["Vector"])
                rmp_p = nt_p.nodes.new("ShaderNodeValToRGB")
                rmp_p.color_ramp.elements[0].position = 0.25
                rmp_p.color_ramp.elements[0].color = srgb(188, 186, 192)
                rmp_p.color_ramp.elements[1].position = 0.78
                rmp_p.color_ramp.elements[1].color = srgb(246, 244, 240)
                nt_p.links.new(ns_p.outputs["Fac"], rmp_p.inputs["Fac"])
                mx_p = nt_p.nodes.new("ShaderNodeMix")
                mx_p.name = "S92_PaverGrime"
                mx_p.data_type = "RGBA"
                mx_p.blend_type = "MULTIPLY"
                mx_p.inputs[0].default_value = 0.65
                r_ins = [s for s in mx_p.inputs if s.type == "RGBA"]
                r_out = [s for s in mx_p.outputs if s.type == "RGBA"][0]
                nt_p.links.new(src, r_ins[0])
                nt_p.links.new(rmp_p.outputs["Color"], r_ins[1])
                nt_p.links.new(r_out, bsdf_p.inputs["Base Color"])
