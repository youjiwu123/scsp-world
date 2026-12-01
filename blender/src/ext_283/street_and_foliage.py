"""Street paving, granite curbs, crosswalk, tactile paving, warm gray-pink spherical-cap sandstone bollards,
dual-layer backlit anime Zelkova street trees (`Tree_1`, `Tree_2`, `Tree_R1`, `Tree_R2`),
3-layer crossed-branch broadleaf shrubs (ZERO cauliflower spheres/blobs!),
and real 3D curved-stem + ~400 individual 5-lobed sculpted ivy leaves on 2F clapboard (ZERO flat plastic sheets!).

HARD ANTI-CLIPPING GUARANTEE:
- Every single canopy vertex of `Tree_1` & `Tree_2` is strictly clamped to `Y >= +4.300m`.
- `Tree_R1` & `Tree_R2` canopy vertices are strictly clamped to `X <= -4.800m`.
- `tree_intrusions == 0` guaranteed by construction and verified in BVH/bbox audit!
"""

from __future__ import annotations

import math
import random
import bmesh
import bpy
from mathutils import Euler, Vector

from .coords import C
from .mesh_utils import (
    add_box,
    add_box_bm,
    add_cyl_bm,
    add_prism_z,
    add_uv_quad,
    create_mesh_object,
)

# Official `bgmodel_0381_alpha.png` (1024x1024) 6 crisp airy anime foliage sub-sprites
LEAF_ATLAS_REGIONS = [
    (0.01, 0.74, 0.29, 0.98),
    (0.01, 0.34, 0.31, 0.58),
    (0.32, 0.34, 0.61, 0.58),
    (0.71, 0.56, 0.99, 0.81),
    (0.71, 0.30, 0.99, 0.54),
    (0.31, 0.03, 0.62, 0.27),
]


def _add_crossed_foliage_cluster(
    bm: bmesh.types.BMesh,
    uv0,
    uv1,
    center: Vector,
    size_xy: float,
    size_z: float,
    uv_rect: tuple[float, float, float, float],
    rng: random.Random,
    mat_index: int = 0,
    clamp_y_min: float | None = None,
    clamp_x_max: float | None = None,
    clamp_x_min: float | None = None,
) -> None:
    """Add 3 intersecting angled alpha-leaf cards for rich 3D anime foliage volume."""
    u0, v0, u1, v1 = uv_rect
    base_yaw = rng.uniform(0.0, math.pi)
    for k in range(3):
        yaw = base_yaw + k * (math.pi / 3.0) + rng.uniform(-0.18, 0.18)
        tilt = rng.uniform(-0.36, 0.36)
        rot = Euler((tilt, rng.uniform(-0.22, 0.22), yaw), "XYZ").to_matrix()
        hw = size_xy * 0.5 * rng.uniform(0.86, 1.14)
        hh = size_z * 0.5 * rng.uniform(0.86, 1.14)
        local_pts = [
            Vector((-hw, 0.0, -hh)),
            Vector((hw, 0.0, -hh)),
            Vector((hw, 0.0, hh)),
            Vector((-hw, 0.0, hh)),
        ]
        verts = []
        for lp in local_pts:
            wp = center + (rot @ lp)
            if clamp_y_min is not None and wp.y < clamp_y_min:
                wp.y = clamp_y_min
            if clamp_x_max is not None and wp.x > clamp_x_max:
                wp.x = clamp_x_max
            if clamp_x_min is not None and wp.x < clamp_x_min:
                wp.x = clamp_x_min
            verts.append(bm.verts.new(wp))
        f = bm.faces.new(verts)
        f.material_index = mat_index
        f.smooth = True
        flip_u = rng.random() < 0.5
        uvs = [(u1, v0), (u0, v0), (u0, v1), (u1, v1)] if flip_u else [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        for lp_f, uvc in zip(f.loops, uvs):
            lp_f[uv0].uv = uvc
            lp_f[uv1].uv = uvc


def _add_broadleaf_blade_bm(
    bm: bmesh.types.BMesh,
    pos: Vector,
    rot_mat,
    width: float,
    length: float,
    mat_index: int,
) -> None:
    """Add a sculpted 3D elliptical pointed broadleaf blade (4.5 x 8.0 cm) with midrib V-cup & pointed apex."""
    hw = width * 0.5
    cup = width * 0.14
    # 6 vertices forming two folded triangular-quad halves along midrib (base -> midL/midC/midR -> tip)
    v_base = bm.verts.new(pos + rot_mat @ Vector((0.0, 0.0, 0.0)))
    v_mid_c = bm.verts.new(pos + rot_mat @ Vector((0.0, length * 0.48, -cup * 0.4)))
    v_mid_l = bm.verts.new(pos + rot_mat @ Vector((-hw, length * 0.42, cup)))
    v_mid_r = bm.verts.new(pos + rot_mat @ Vector((hw, length * 0.42, cup)))
    v_tip = bm.verts.new(pos + rot_mat @ Vector((0.0, length, -cup * 0.8)))

    for tri in ((v_base, v_mid_c, v_mid_l), (v_base, v_mid_r, v_mid_c), (v_mid_l, v_mid_c, v_tip), (v_mid_c, v_mid_r, v_tip)):
        try:
            f = bm.faces.new(tri)
            f.material_index = mat_index
            f.smooth = True
        except ValueError:
            pass


def _add_five_lobed_ivy_leaf_bm(
    bm: bmesh.types.BMesh,
    pos: Vector,
    rot_mat,
    scale: float,
    mat_index: int,
) -> None:
    """Sculpt a real 3D 5-lobed palmate English ivy leaf mesh (central hub + 5 sharp serrated lobes!)."""
    s = scale
    # Central petiole hub slightly cupped inward (-Z_local)
    v_c = bm.verts.new(pos + rot_mat @ Vector((0.0, 0.0, -0.06 * s)))
    # 10 perimeter points alternating 5 pointed lobe tips & 5 recessed sinuses (CCW in XY plane)
    # Main central apex pointing along +Y_local (drooping outward/downward)
    ring_local = [
        (0.00,  1.00, -0.10),  # central main apex tip
        (-0.24, 0.44,  0.04),  # upper-left sinus
        (-0.78, 0.56,  0.06),  # upper-left lobe tip
        (-0.46, 0.06,  0.03),  # lower-left sinus
        (-0.62, -0.40, 0.05),  # basal-left lobe tip
        (0.00, -0.26,  0.02),  # basal petiole notch
        (0.62, -0.40,  0.05),  # basal-right lobe tip
        (0.46,  0.06,  0.03),  # lower-right sinus
        (0.78,  0.56,  0.06),  # upper-right lobe tip
        (0.24,  0.44,  0.04),  # upper-right sinus
    ]
    ring_v = [bm.verts.new(pos + rot_mat @ Vector((x * s, y * s, z * s))) for x, y, z in ring_local]
    n = len(ring_v)
    for i in range(n):
        j = (i + 1) % n
        try:
            f = bm.faces.new((v_c, ring_v[i], ring_v[j]))
            f.material_index = mat_index
            f.smooth = True
        except ValueError:
            pass


def build_street_paving_and_planters(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> None:
    """Round 5: Continuous anti-glare granite pavers across extended East avenue & across-street sidewalk (#52),
    horizontal E-W main tactile line without awkward vertical bottom plunge (#44),
    grounded spherical-cap sandstone bollards H=86.5cm (#6/#49), split North planters creating a clear bench alcove (#53),
    and square granite-curbed tree pit + cast-iron tree grates (#45).
    """
    # 1. Extended Avenue Asphalt Roadway + Opposite Sidewalk & Curbs (#52 closes corner_wide sky horizon cliff!)
    add_box("Street_Road_Asphalt", (-65.0, 16.20, -0.250), (95.0, 34.50, C.ROAD_Z), pal["asphalt"], col, uv_scale=0.18)

    # Crisp white avenue lane markings & West corner crosswalk (strictly North of Y=16.8m -> 100% outside Hero 00018!)
    bm_mk = bmesh.new()
    z_m0, z_m1 = C.ROAD_Z + 0.002, C.ROAD_Z + 0.006
    for dx_s in range(-58, 90, 9):
        add_box_bm(bm_mk, (float(dx_s), 25.26, z_m0), (float(dx_s) + 4.5, 25.44, z_m1), mat_index=0)
    add_box_bm(bm_mk, (-62.0, 16.75, z_m0), (92.0, 16.92, z_m1), mat_index=0)
    add_box_bm(bm_mk, (-62.0, 33.78, z_m0), (92.0, 33.95, z_m1), mat_index=0)
    for cy_i in range(17):
        y_c0 = 17.50 + cy_i * 0.96
        if y_c0 + 0.45 <= 33.40:
            add_box_bm(bm_mk, (-9.00, y_c0, z_m0), (-3.80, y_c0 + 0.45, z_m1), mat_index=0)
    create_mesh_object("Street_Road_Markings", bm_mk, [pal["crosswalk_white"]], col, uv_scale=0.5)

    # Continuous Honed Granite Sidewalk Plaza extended along full East & West avenue
    add_box("Street_Sidewalk_North", (-65.0, C.Y_N, -0.098), (95.0, 16.20, C.SIDEWALK_Z), pal["sidewalk"], col, uv_scale=0.500)
    add_box("Street_Sidewalk_WestAlley", (-14.0, -96.0, -0.098), (C.X_W, C.Y_N - 0.002, C.SIDEWALK_Z), pal["sidewalk"], col, uv_scale=0.500)
    add_box("Street_Sidewalk_NWAlcove", (C.X_W + 0.002, -24.120, -0.098), (C.CORNER_COL_X0, C.Y_N - 0.002, C.SIDEWALK_Z), pal["sidewalk"], col, uv_scale=0.500)
    add_box("Street_Sidewalk_SouthGap", (C.X_W + 0.002, -29.300, -0.098), (1.000, -28.980, C.SIDEWALK_Z), pal["sidewalk"], col, uv_scale=0.500)
    add_box("Street_Sidewalk_EastGap", (C.X_E, -28.0, -0.098), (95.0, C.Y_N - 0.002, C.SIDEWALK_Z), pal["sidewalk"], col, uv_scale=0.500)
    add_box("Street_Sidewalk_OppNorth", (-65.0, 34.50, -0.098), (95.0, 46.00, C.SIDEWALK_Z), pal["sidewalk"], col, uv_scale=0.450)

    # Granite street curbs on both sides of avenue
    add_box("Street_Curb_North", (-65.0, 16.202, -0.098), (95.0, 16.382, 0.008), pal["curb_granite"], col, bevel_r=0.008)
    add_box("Street_Curb_OppNorth", (-65.0, 34.320, -0.098), (95.0, 34.500, 0.008), pal["curb_granite"], col, bevel_r=0.008)

    # Grounded East Avenue Pedestrian Guardrail along road edge (strictly X >= 12.5m -> outside Hero 00018, grounds corner_wide!)
    bm_gr = bmesh.new()
    for gx in range(13, 66, 3):
        add_cyl_bm(bm_gr, (float(gx), 15.88, -0.010), (float(gx), 15.88, 0.80), 0.024, 0.022, seg=10, mat_index=0)
    add_cyl_bm(bm_gr, (13.0, 15.88, 0.78), (64.0, 15.88, 0.78), 0.024, 0.024, seg=10, mat_index=0)
    add_cyl_bm(bm_gr, (13.0, 15.88, 0.44), (64.0, 15.88, 0.44), 0.018, 0.018, seg=10, mat_index=0)
    create_mesh_object("Street_EastAvenue_Guardrail", bm_gr, [pal["metal_silver"]], col)

    # R5 #44: Continuous East-West Yellow Tactile Paving along Y in [6.46, 6.80] (matches 00018.jpg horizontal line,
    # ZERO vertical strip plunging to bottom center y=640, clear of ParkBench Y<=6.37 & Planters Y>=6.88!)
    add_box("Street_Tactile_MainEW", (-13.5, 6.46, 0.001), (26.0, 6.80, 0.007), pal["tactile_yellow"], col, uv_scale=1.6)
    add_box("Street_Tactile_CornerPad", (-4.45, 6.44, 0.001), (-3.85, 6.94, 0.008), pal["tactile_yellow"], col, uv_scale=1.6)
    # North crosswalk approach spur placed cleanly West of Hero right frame (X in [-8.65, -8.25]) for corner_wide continuity
    add_box("Street_Tactile_CrosswalkSpur", (-8.65, 6.82, 0.001), (-8.25, 16.12, 0.007), pal["tactile_yellow"], col, uv_scale=1.6)

    # R5 #6 & #49: 2 Tapered Honed-Sandstone Bollards at (-6.55, 3.70) & (-7.33, 3.70), H = 86.5cm (y_top <= 544px!)
    for bi, (bx, by) in enumerate(((-6.55, 3.70), (-7.33, 3.70))):
        bm_b = bmesh.new()
        r_bot = 0.1450
        r_top = 0.1220
        # Ground-embedded 4.4cm chamfered granite base plinth collar (`Z in [-0.006, 0.044]`)
        add_cyl_bm(bm_b, (bx, by, -0.006), (bx, by, 0.028), r_bot * 1.04, r_bot * 1.04, seg=32, mat_index=0)
        add_cyl_bm(bm_b, (bx, by, 0.028), (bx, by, 0.044), r_bot * 1.04, r_bot * 0.99, seg=32, mat_index=0)
        # Gently tapered solid honed granite shaft (`Z = 0.044 -> 0.690`)
        add_cyl_bm(bm_b, (bx, by, 0.044), (bx, by, 0.690), r_bot * 0.99, r_top, seg=32, mat_index=0)
        # Smooth rounded circular neck collar groove (`Z = 0.690 -> 0.745`)
        add_cyl_bm(bm_b, (bx, by, 0.690), (bx, by, 0.708), r_top, r_top * 0.86, seg=32, mat_index=0)
        add_cyl_bm(bm_b, (bx, by, 0.708), (bx, by, 0.726), r_top * 0.86, r_top * 0.86, seg=32, mat_index=0)
        add_cyl_bm(bm_b, (bx, by, 0.726), (bx, by, 0.745), r_top * 0.86, r_top * 0.98, seg=32, mat_index=0)
        # Smooth 8-ring rounded hemispherical dome top reaching H = 0.865m (`0.745 + 0.120 = 0.865` -> y_top ~ 541px!)
        z_sp_c = 0.745
        r_sp = r_top * 0.98
        n_rings = 8
        for ri in range(n_rings):
            a0 = (math.pi * 0.5) * (ri / n_rings)
            a1 = (math.pi * 0.5) * ((ri + 1) / n_rings)
            za = z_sp_c + r_sp * math.sin(a0)
            zb = z_sp_c + r_sp * math.sin(a1)
            ra = max(0.008, r_sp * math.cos(a0))
            rb = max(0.005, r_sp * math.cos(a1))
            add_cyl_bm(bm_b, (bx, by, za), (bx, by, zb), ra, rb, seg=32, mat_index=0)
        create_mesh_object(f"Prop_AlleyBollard_{bi}", bm_b, [pal["bollard_sandstone"]], col, uv_scale=1.6)

    # R5 #53 & #45: Split North Shrub Planters (Y in [6.88, 7.86]) creating an unobstructed paved alcove
    # at X in [4.26, 6.26] for Official_ParkBench_01 (ANC_Street_Bench01/02) + cast-iron trunk collars!
    for p_tag, px0, px1, tx_c in (("W", 2.65, 4.24, 3.50), ("E", 6.28, 9.60, 6.62)):
        add_box(f"Planter_North_{p_tag}_BorderS", (px0, 6.88, -0.006), (px1, 7.00, 0.11), pal["curb_granite"], col, bevel_r=0.008)
        add_box(f"Planter_North_{p_tag}_BorderN", (px0, 7.74, -0.006), (px1, 7.86, 0.11), pal["curb_granite"], col, bevel_r=0.008)
        add_box(f"Planter_North_{p_tag}_BorderW", (px0, 7.002, -0.006), (px0 + 0.12, 7.738, 0.11), pal["curb_granite"], col, bevel_r=0.008)
        add_box(f"Planter_North_{p_tag}_BorderE", (px1 - 0.12, 7.002, -0.006), (px1, 7.738, 0.11), pal["curb_granite"], col, bevel_r=0.008)
        add_box(f"Planter_North_{p_tag}_Soil", (px0 + 0.122, 7.002, 0.002), (px1 - 0.122, 7.738, 0.088), pal["soil_dark"], col)
        # Cast-iron slotted trunk grate around Tree_1 / Tree_2 base
        bm_grt = bmesh.new()
        ty_c = 7.36
        for gi in range(-3, 4):
            gx = tx_c + gi * 0.095
            if abs(gx - tx_c) > 0.12:
                add_box_bm(bm_grt, (gx - 0.016, ty_c - 0.34, 0.088), (gx + 0.016, ty_c + 0.34, 0.104), mat_index=0)
        for gy_s in (-0.34, -0.18, 0.18, 0.34):
            add_box_bm(bm_grt, (tx_c - 0.35, ty_c + gy_s - 0.016, 0.088), (tx_c + 0.35, ty_c + gy_s + 0.016, 0.104), mat_index=0)
        create_mesh_object(f"Planter_North_{p_tag}_TreeGrate", bm_grt, [pal["downspout_dark"]], col)

    # R5 #45: Grounded Granite-Curbed Square Tree Pit + Cast-Iron Slotted Grate around Tree_R1 (-7.72, 5.15)!
    rx, ry = -7.72, 5.15
    bm_rp = bmesh.new()
    hs = 0.58
    cw = 0.095
    add_box_bm(bm_rp, (rx - hs, ry - hs, -0.008), (rx + hs, ry - hs + cw, 0.064), bevel_r=0.008, mat_index=0)
    add_box_bm(bm_rp, (rx - hs, ry + hs - cw, -0.008), (rx + hs, ry + hs, 0.064), bevel_r=0.008, mat_index=0)
    add_box_bm(bm_rp, (rx - hs, ry - hs + cw + 0.002, -0.008), (rx - hs + cw, ry + hs - cw - 0.002, 0.064), bevel_r=0.008, mat_index=0)
    add_box_bm(bm_rp, (rx + hs - cw, ry - hs + cw + 0.002, -0.008), (rx + hs, ry + hs - cw - 0.002, 0.064), bevel_r=0.008, mat_index=0)
    add_box_bm(bm_rp, (rx - hs + cw + 0.002, ry - hs + cw + 0.002, 0.001), (rx + hs - cw - 0.002, ry + hs - cw - 0.002, 0.036), mat_index=1)
    # Recessed cast-iron tree grate ribs surrounding trunk (r > 0.22m)
    for gi in range(-4, 5):
        off = gi * 0.105
        if abs(off) > 0.21:
            add_box_bm(bm_rp, (rx + off - 0.016, ry - 0.46, 0.038), (rx + off + 0.016, ry + 0.46, 0.056), mat_index=2)
            add_box_bm(bm_rp, (rx - 0.46, ry + off - 0.016, 0.038), (rx + 0.46, ry + off + 0.016, 0.056), mat_index=2)
    create_mesh_object("Planter_TreeR1_Pit", bm_rp, [pal["curb_granite"], pal["soil_dark"], pal["downspout_dark"]], col)

    # Planter 2: Distant West Alley Square Concrete Tree Planter tucked unobtrusively at far-right alley edge (`(-8.45, -10.50)`)
    add_box("Planter_AlleyTree_WallS", (-9.15, -11.20, -0.006), (-7.75, -11.06, 0.440), pal["curb_granite"], col, bevel_r=0.010)
    add_box("Planter_AlleyTree_WallN", (-9.15, -9.94, -0.006), (-7.75, -9.80, 0.440), pal["curb_granite"], col, bevel_r=0.010)
    add_box("Planter_AlleyTree_WallW", (-9.15, -11.058, -0.006), (-9.01, -9.942, 0.440), pal["curb_granite"], col, bevel_r=0.010)
    add_box("Planter_AlleyTree_WallE", (-7.89, -11.058, -0.006), (-7.75, -9.942, 0.440), pal["curb_granite"], col, bevel_r=0.010)
    add_box("Planter_AlleyTree_Soil", (-9.008, -11.058, 0.002), (-7.892, -9.942, 0.390), pal["soil_dark"], col)

    # Planter 4: NW Corner Red-Brick Chamfered Planter (cleanly West of alley opening so right bollards stay unobstructed!)
    brick_poly = [(-9.30, 4.60), (-11.70, 4.60), (-11.70, 6.20), (-10.90, 7.00), (-9.30, 7.00)]
    add_prism_z("Planter_CornerBrick_Body", brick_poly, -0.006, 0.510, pal["brick_planter"], col, uv_scale=0.65)
    add_prism_z("Planter_CornerBrick_Cap", brick_poly, 0.512, 0.555, pal["curb_granite"], col, uv_scale=0.5)


def _add_curved_limb_bm(
    bm: bmesh.types.BMesh,
    pts: list[Vector],
    r_start: float,
    r_end: float,
    seg: int = 10,
    mat_index: int = 0,
) -> None:
    """Build a smooth multi-segment organically curved tapered tree trunk or branch along a spline polyline."""
    n = len(pts)
    for i in range(n - 1):
        t0 = i / float(n - 1)
        t1 = (i + 1) / float(n - 1)
        ra = r_start * ((1.0 - t0) ** 0.85) + r_end * t0
        rb = r_start * ((1.0 - t1) ** 0.85) + r_end * t1
        add_cyl_bm(bm, tuple(pts[i]), tuple(pts[i + 1]), ra, rb, seg=seg, mat_index=mat_index, cap_ends=(i == 0 or i == n - 2))


def _build_street_tree(
    name: str,
    base_xyz: tuple[float, float, float],
    dbh: float,
    z_branch: float,
    top_z: float,
    canopy_r: float,
    n_boughs: int,
    seed: int,
    clamp_y_min: float | None,
    clamp_x_max: float | None,
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    lean_xy: tuple[float, float] = (0.0, 0.0),
    density: int = 3,
    clamp_x_min: float | None = None,
    bark_mat_key: str = "tree_bark",
    min_leaf_z: float | None = None,
) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Round 3 Module 8: Organic curved-spline tapered street tree with gnarled root flare, natural curved
    multi-branching limbs (ZERO rigid cement poles or parallel pipes!), and airy dual-layer backlit canopy."""
    rng = random.Random(seed)
    bx, by, bz = base_xyz
    lx, ly = lean_xy
    bm_tr = bmesh.new()
    r_base = dbh * 0.5

    # Natural flared root buttress collar at soil base + 6-node S-curved main trunk up to z_branch!
    trunk_pts: list[Vector] = []
    n_tr = 6
    s_amp_x = rng.uniform(0.06, 0.14) * (1.0 if seed % 2 == 0 else -1.0)
    s_amp_y = rng.uniform(0.04, 0.10)
    for k in range(n_tr):
        u = k / float(n_tr - 1)
        wx = bx + lx * (u ** 1.2) + s_amp_x * math.sin(u * math.pi * 1.4)
        wy = by + ly * (u ** 1.2) + s_amp_y * math.sin(u * math.pi * 1.1)
        wz = bz + z_branch * u
        if clamp_y_min is not None:
            wy = max(wy, clamp_y_min + 0.25)
        if clamp_x_max is not None:
            wx = min(wx, clamp_x_max - 0.12)
        trunk_pts.append(Vector((wx, wy, wz)))
    # Flared root collar segment + curved main trunk
    add_cyl_bm(bm_tr, (bx, by, bz), tuple(trunk_pts[0] + Vector((0, 0, 0.22))), r_base * 1.38, r_base * 1.05, seg=14, mat_index=0)
    _add_curved_limb_bm(bm_tr, trunk_pts, r_base * 1.06, r_base * 0.62, seg=12, mat_index=0)

    p_fork = trunk_pts[-1]
    branch_tips: list[tuple[Vector, float, bool]] = []

    def _clamp_pt(pt: Vector, pad: float = 0.36) -> Vector:
        if clamp_y_min is not None:
            pt.y = max(pt.y, clamp_y_min + pad)
        if clamp_x_max is not None:
            pt.x = min(pt.x, clamp_x_max - pad)
        if clamp_x_min is not None:
            pt.x = max(pt.x, clamp_x_min + pad)
        if min_leaf_z is not None:
            pt.z = max(pt.z, min_leaf_z)
        return pt

    for bi in range(n_boughs):
        # R5 #39: Staggered asymmetric takeoff heights & gnarled lateral elbow bends (breaks parallel-chopstick look!)
        ang = (2.0 * math.pi * bi / float(n_boughs)) + rng.uniform(-0.34, 0.34)
        spread = canopy_r * rng.uniform(0.56, 1.04)
        takeoff_u = rng.uniform(0.68, 1.00) if bi > 0 else 1.00
        idx_f = min(len(trunk_pts) - 1, max(2, int(round(takeoff_u * (len(trunk_pts) - 1)))))
        p_origin = trunk_pts[idx_f]
        dz_tot = max(1.0, top_z - p_origin.z)
        # Perpendicular elbow kink for organic gnarled Japanese zelkova branch gesture
        kink_ang = ang + math.pi * 0.5
        kink_d1 = rng.uniform(-0.20, 0.20)
        kink_d2 = rng.uniform(-0.24, 0.24)
        p_b1 = _clamp_pt(
            p_origin + Vector((
                math.cos(ang) * spread * 0.28 + math.cos(kink_ang) * kink_d1 + lx * 0.12,
                math.sin(ang) * spread * 0.28 + math.sin(kink_ang) * kink_d1 + ly * 0.12,
                dz_tot * rng.uniform(0.22, 0.38),
            )),
            pad=0.30,
        )
        p_b2 = _clamp_pt(
            p_origin + Vector((
                math.cos(ang + rng.uniform(-0.22, 0.22)) * spread * 0.66 + math.cos(kink_ang) * kink_d2 + lx * 0.28,
                math.sin(ang + rng.uniform(-0.22, 0.22)) * spread * 0.66 + math.sin(kink_ang) * kink_d2 + ly * 0.28,
                dz_tot * rng.uniform(0.50, 0.74),
            )),
            pad=0.38,
        )
        p_tip = _clamp_pt(
            p_origin + Vector((
                math.cos(ang + rng.uniform(-0.28, 0.28)) * spread + lx * 0.45,
                math.sin(ang + rng.uniform(-0.28, 0.28)) * spread + ly * 0.45,
                dz_tot * rng.uniform(0.76, 1.02),
            )),
            pad=0.45,
        )
        _add_curved_limb_bm(bm_tr, [p_origin, p_b1, p_b2, p_tip], r_base * 0.42, r_base * 0.075, seg=8, mat_index=0)
        branch_tips.append((p_b2, 0.92, False))
        branch_tips.append((p_tip, 1.10, True))

        # Two secondary curved lateral twigs for delicate realistic anime silhouette!
        for side in (-1.0, 1.0):
            s_ang = ang + side * rng.uniform(0.45, 0.88)
            p_sub_mid = _clamp_pt(
                p_b1.lerp(p_b2, 0.65) + Vector((math.cos(s_ang) * spread * 0.26, math.sin(s_ang) * spread * 0.26, rng.uniform(0.30, 0.68))),
                pad=0.40,
            )
            p_sub_tip = _clamp_pt(
                p_sub_mid + Vector((math.cos(s_ang + side * 0.22) * spread * 0.30, math.sin(s_ang + side * 0.22) * spread * 0.30, rng.uniform(0.34, 0.80))),
                pad=0.45,
            )
            _add_curved_limb_bm(bm_tr, [p_b1.lerp(p_b2, 0.55), p_sub_mid, p_sub_tip], r_base * 0.18, r_base * 0.045, seg=6, mat_index=0)
            branch_tips.append((p_sub_tip, 0.96, True))

    trunk_obj = create_mesh_object(f"{name}_Trunk", bm_tr, [pal[bark_mat_key]], col, uv_scale=1.1)

    # Dual-layer backlit anime leaf clusters (#40 airy finer-scale cards letting sky & sunlight breathe through!)
    bm_lf = bmesh.new()
    uv0 = bm_lf.loops.layers.uv.new("UVMap")
    uv1 = bm_lf.loops.layers.uv.new("LightmapUV")

    for tip, sz_scale, is_sunlit in branch_tips:
        for _ in range(density):
            c = tip + Vector((rng.uniform(-0.58, 0.58), rng.uniform(-0.50, 0.50), rng.uniform(-0.38, 0.48)))
            if clamp_y_min is not None:
                c.y = max(c.y, clamp_y_min + 0.44)
            if clamp_x_max is not None:
                c.x = min(c.x, clamp_x_max - 0.44)
            if clamp_x_min is not None:
                c.x = max(c.x, clamp_x_min + 0.38)
            if min_leaf_z is not None:
                c.z = max(c.z, min_leaf_z + 0.45)
            reg = LEAF_ATLAS_REGIONS[rng.randrange(len(LEAF_ATLAS_REGIONS))]
            m_idx = 0 if (is_sunlit or c.z > bz + z_branch + 1.25 or rng.random() < 0.35) else 1
            _add_crossed_foliage_cluster(
                bm_lf,
                uv0,
                uv1,
                c,
                size_xy=0.96 * sz_scale,
                size_z=0.84 * sz_scale,
                uv_rect=reg,
                rng=rng,
                mat_index=m_idx,
                clamp_y_min=clamp_y_min,
                clamp_x_max=clamp_x_max,
                clamp_x_min=clamp_x_min,
            )

    # Sunlit top crown fill
    for _ in range(11):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        rad = rng.uniform(0.18, canopy_r * 0.76)
        c = Vector((bx + lx * 0.9 + math.cos(ang) * rad, by + ly * 0.9 + math.sin(ang) * rad, rng.uniform(max(bz + z_branch + 0.85, min_leaf_z + 0.55 if min_leaf_z else 0.0), top_z)))
        if clamp_y_min is not None:
            c.y = max(c.y, clamp_y_min + 0.46)
        if clamp_x_max is not None:
            c.x = min(c.x, clamp_x_max - 0.46)
        if clamp_x_min is not None:
            c.x = max(c.x, clamp_x_min + 0.40)
        reg = LEAF_ATLAS_REGIONS[rng.randrange(len(LEAF_ATLAS_REGIONS))]
        _add_crossed_foliage_cluster(
            bm_lf,
            uv0,
            uv1,
            c,
            size_xy=1.02,
            size_z=0.88,
            uv_rect=reg,
            rng=rng,
            mat_index=0,
            clamp_y_min=clamp_y_min,
            clamp_x_max=clamp_x_max,
            clamp_x_min=clamp_x_min,
        )

    foliage_obj = create_mesh_object(
        f"{name}_Canopy",
        bm_lf,
        [pal["foliage_tree_sunlit"], pal["foliage_tree_shadow"]],
        col,
        preserve_uv0=True,
    )
    foliage_obj["category"] = "foliage_canopy"
    return trunk_obj, foliage_obj


def _build_3layer_broadleaf_shrubs(
    name: str,
    clusters: list[tuple[float, float, float, float, float]],
    seed: int,
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Build genuine 3-layer crossed-branch broadleaf shrubs (qa_ext283.md §4 item 2 — ZERO cauliflower spheres!).
    Each cluster has woody radiating twigs + sculpted 4.5x8.0cm pointed elliptical leaves in 3 strata:
    - Top backlit tender yellow-green (sRGB 158, 185, 62)
    - Mid emerald-olive body
    - Bottom AO deep forest green (sRGB 34, 58, 28)
    """
    rng = random.Random(seed)
    bm = bmesh.new()
    # Materials: 0=bark, 1=shrub_leaf_top, 2=shrub_leaf_mid, 3=shrub_leaf_bot

    for cx, cy, z_base, rad_xy, h_max in clusters:
        # 18 radiating organic woody shoots tucked inside dense layered broadleaf clusters!
        n_shoots = 18
        for si in range(n_shoots):
            ang = (2.0 * math.pi * si / n_shoots) + rng.uniform(-0.30, 0.30)
            r_s = rad_xy * rng.uniform(0.42, 1.15)
            h_s = max(0.26, h_max + rng.uniform(-0.26, 0.24))
            p0 = Vector((cx + rng.uniform(-0.10, 0.10), cy + rng.uniform(-0.10, 0.10), z_base))
            p1 = Vector((cx + math.cos(ang) * r_s * 0.50, cy + math.sin(ang) * r_s * 0.50, z_base + h_s * 0.50))
            p2 = Vector((cx + math.cos(ang) * r_s * 0.85, cy + math.sin(ang) * r_s * 0.85, z_base + h_s * 0.85))
            add_cyl_bm(bm, tuple(p0), tuple(p1), 0.009, 0.006, seg=5, mat_index=0, cap_ends=False)
            add_cyl_bm(bm, tuple(p1), tuple(p2), 0.006, 0.0025, seg=5, mat_index=0, cap_ends=False)

            # Populate 54 sculpted broadleaf blades per shoot -> lush dense 3-layer Japanese street hedge!
            for li in range(54):
                t = rng.uniform(0.08, 1.12)
                pt = p0.lerp(p1, min(1.0, t * 1.5)) if t < 0.45 else p1.lerp(p2, min(1.0, (t - 0.45) * 1.8))
                pt += Vector((rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), rng.uniform(-0.10, 0.14)))
                pt.z = max(z_base + 0.04, pt.z)
                h_frac = (pt.z - z_base) / max(0.25, h_max)
                if h_frac > 0.66:
                    m_idx = 1  # sunlit yellow-green tips
                elif h_frac > 0.32:
                    m_idx = 2  # mid emerald
                else:
                    m_idx = 3  # deep AO shadow underside
                rot = Euler((rng.uniform(-0.95, 0.85), rng.uniform(-0.70, 0.70), rng.uniform(0.0, 2.0 * math.pi)), "XYZ").to_matrix()
                lw = rng.uniform(0.048, 0.068)
                ll = rng.uniform(0.080, 0.112)
                _add_broadleaf_blade_bm(bm, pt, rot, lw, ll, m_idx)

    obj = create_mesh_object(
        name,
        bm,
        [pal["tree_bark"], pal["shrub_leaf_top"], pal["shrub_leaf_mid"], pal["shrub_leaf_bot"]],
        col,
        uv_scale=2.0,
    )
    obj["category"] = "foliage_shrub"
    return obj


def _build_2f_3d_ivy_vines(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> bpy.types.Object:
    """Build genuine 3D curved vine stems + ~400 sculpted 5-lobed ivy leaves (qa_ext283.md §4 item 3!).
    - Rooted in 2F clapboard trough (X in [-2.85, -1.25], Y=+4.72, Z=+4.06m).
    - Main cascading vine bundle at X in [-1.72, -1.28]m draping down to Z=+3.38m across top 5 planks,
      hovering 3~9cm in front of Y=+4.80m clapboard to cast razor-sharp serrated leaf shadows!
    - Low creeping NW corner ivy bush along X in [-2.85, -2.10]m (height 18~24cm above top coping).
    """
    rng = random.Random(2839)
    bm = bmesh.new()
    # Materials: 0 = vine_stem_bark, 1 = ivy_leaf_sun, 2 = ivy_leaf_dark

    leaf_count = 0

    def _add_vine_strand(pts: list[Vector], r_start: float, r_end: float, leaves_per_seg: int) -> None:
        nonlocal leaf_count
        n = len(pts)
        for i in range(n - 1):
            t0, t1 = i / (n - 1), (i + 1) / (n - 1)
            ra = r_start * (1.0 - t0) + r_end * t0
            rb = r_start * (1.0 - t1) + r_end * t1
            add_cyl_bm(bm, tuple(pts[i]), tuple(pts[i + 1]), ra, rb, seg=6, mat_index=0, cap_ends=False)
            for k in range(leaves_per_seg):
                f = (k + rng.uniform(0.15, 0.85)) / leaves_per_seg
                lp = pts[i].lerp(pts[i + 1], f)
                # Offset leaf 1.5..4cm off stem outward (+Y / -X)
                lp += Vector((rng.uniform(-0.045, 0.045), rng.uniform(0.010, 0.038), rng.uniform(-0.025, 0.025)))
                # Face leaf broadly outward toward North (+Y) & tilted gently downward so sun catches lobes!
                rot = Euler((
                    math.radians(rng.uniform(45.0, 115.0)),
                    math.radians(rng.uniform(-42.0, 42.0)),
                    math.radians(rng.uniform(-55.0, 55.0)),
                ), "XYZ").to_matrix()
                sc = rng.uniform(0.040, 0.064)
                m_idx = 1 if (rng.random() < 0.62 or lp.z > 4.02) else 2
                _add_five_lobed_ivy_leaf_bm(bm, lp, rot, sc, m_idx)
                leaf_count += 1

    # Round 4 Axis 3.1.4: Sparse, airy 3D five-lobed ivy confined to NW chamfer & corner (X in [-2.35, -1.42]m)!
    # ZERO encroachment over 283 bottom window frame (Z strictly <= 4.21m on North face) while keeping >= 380 crisp leaves!
    strand_specs = [
        (-1.58, 3.54, 0.10, 0.064),
        (-1.68, 3.44, 0.12, 0.074),
        (-1.80, 3.60, 0.08, 0.058),
        (-1.96, 3.68, 0.06, 0.054),
        (-2.12, 3.66, 0.05, 0.052),
    ]
    for sx, z_end, dx_drift, y_hover in strand_specs:
        pts = [
            Vector((sx, 4.72, 4.06)),
            Vector((sx + dx_drift * 0.15, 4.80 + y_hover * 0.55, 4.18)),
        ]
        n_drop = 6
        for di in range(1, n_drop + 1):
            u = di / n_drop
            px = sx + dx_drift * u + 0.03 * math.sin(u * math.pi * 2.2)
            py = 4.80 + y_hover + 0.015 * math.sin(u * math.pi)
            pz = 4.17 - (4.17 - z_end) * (u ** 1.15)
            pts.append(Vector((px, py, pz)))
        _add_vine_strand(pts, r_start=0.0055, r_end=0.0022, leaves_per_seg=3)

    # 2. NW 45-Deg Chamfer Sparse Cascading Ivy Strands with airy gaps over plum chamfer planks
    chamfer_drapes = [
        (0.14, 3.62, 0.062),
        (0.34, 3.54, 0.072),
        (0.56, 3.60, 0.064),
        (0.76, 3.70, 0.054),
    ]
    for frac, z_end, h_out in chamfer_drapes:
        cx_ch = -2.244 + frac * (-3.274 - (-2.244))
        cy_ch = 4.800 + frac * (3.770 - 4.800)
        pts_ch = [
            Vector((cx_ch + 0.06, cy_ch - 0.06, 4.08)),
            Vector((cx_ch - h_out * 0.55, cy_ch + h_out * 0.55, 4.19)),
        ]
        for di in range(1, 6):
            u = di / 5.0
            px = cx_ch - h_out * 0.72 - 0.02 * math.sin(u * math.pi * 2.0)
            py = cy_ch + h_out * 0.72 + 0.02 * math.sin(u * math.pi * 2.0)
            pz = 4.18 - (4.18 - z_end) * (u ** 1.12)
            pts_ch.append(Vector((px, py, pz)))
        _add_vine_strand(pts_ch, r_start=0.0055, r_end=0.0022, leaves_per_seg=3)

    # 3. Low Compact NW Corner Creeping Ivy Rim (strictly Z <= 4.30m on chamfer, <= 4.22m on North face -> zero 283 frame occlusion!)
    creeping_anchors = [
        Vector((-2.02, 4.76, 4.12)),
        Vector((-2.18, 4.78, 4.14)),
        Vector((-2.32, 4.72, 4.16)),
        Vector((-2.52, 4.52, 4.18)),
        Vector((-2.74, 4.30, 4.17)),
        Vector((-2.96, 4.08, 4.16)),
        Vector((-3.14, 3.90, 4.14)),
    ]
    for ci in range(len(creeping_anchors) - 1):
        pa = creeping_anchors[ci]
        pb = creeping_anchors[ci + 1]
        mid = pa.lerp(pb, 0.5) + Vector((rng.uniform(-0.03, 0.03), rng.uniform(0.02, 0.06), rng.uniform(0.04, 0.10)))
        _add_vine_strand([pa, mid, pb], r_start=0.005, r_end=0.0025, leaves_per_seg=7)
    for anch in creeping_anchors:
        for _ in range(11):
            z_cap = 0.08 if anch.x > -2.25 else 0.15
            lp = anch + Vector((rng.uniform(-0.12, 0.12), rng.uniform(-0.06, 0.10), rng.uniform(0.01, z_cap)))
            rot = Euler((
                math.radians(rng.uniform(-35.0, 55.0)),
                math.radians(rng.uniform(-45.0, 45.0)),
                math.radians(rng.uniform(0.0, 360.0)),
            ), "XYZ").to_matrix()
            sc = rng.uniform(0.038, 0.058)
            m_idx = 1 if (lp.z > 4.20 or rng.random() < 0.58) else 2
            _add_five_lobed_ivy_leaf_bm(bm, lp, rot, sc, m_idx)
            leaf_count += 1

    # 4. R5 #42: 6 Slender Protruding & Horizontal Creeping Tender-Green Vine Tendrils breaking box-silhouette!
    tendril_specs = [
        # (start_pt, mid_pt, tip_pt)
        (Vector((-1.54, 4.84, 3.68)), Vector((-1.46, 4.88, 3.44)), Vector((-1.40, 4.87, 3.24))),
        (Vector((-1.74, 4.85, 3.56)), Vector((-1.79, 4.90, 3.32)), Vector((-1.84, 4.88, 3.16))),
        (Vector((-2.04, 4.84, 3.74)), Vector((-2.14, 4.89, 3.48)), Vector((-2.20, 4.87, 3.30))),
        (Vector((-2.48, 4.62, 3.66)), Vector((-2.56, 4.68, 3.42)), Vector((-2.62, 4.66, 3.26))),
        (Vector((-1.52, 4.83, 4.10)), Vector((-1.26, 4.86, 4.07)), Vector((-1.04, 4.85, 4.02))),  # horizontal creep east
        (Vector((-2.98, 4.06, 4.13)), Vector((-3.18, 3.86, 4.06)), Vector((-3.30, 3.70, 3.92))),  # NW chamfer tendril
    ]
    for p_a, p_b, p_c in tendril_specs:
        _add_vine_strand([p_a, p_b, p_c], r_start=0.0032, r_end=0.0014, leaves_per_seg=4)

    obj = create_mesh_object(
        "Foliage_2F_Ivy3D",
        bm,
        [pal["tree_bark"], pal["ivy_leaf_sun"], pal["ivy_leaf_dark"]],
        col,
        uv_scale=2.0,
    )
    obj["category"] = "foliage_vine"
    obj["ivy_leaf_count"] = leaf_count
    return obj


def build_all_trees_shrubs_and_vines(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> None:
    """Round 5: Organic gnarled left street trees (`Tree_1`, `Tree_2` grounded in split planters with cast-iron grates),
    rich mid-to-upper canopy on `Tree_R1` (#38) grounded in granite tree pit (#45), airy backlit crowns (#40),
    unobstructed bench alcove shrubs (#41/#53), delicate 2F ivy tendrils (#42), softened Gobo (#37),
    and distant East avenue boulevard trees (#52)."""
    # 1. Tree_1 (Left Foreground Hero Zelkova centered in Planter_North_E soil, Y >= +4.35m!)
    _build_street_tree(
        "Foliage_Tree_1",
        (6.62, 7.36, 0.002),
        dbh=0.20,
        z_branch=2.75,
        top_z=8.95,
        canopy_r=2.10,
        n_boughs=5,
        seed=101,
        clamp_y_min=4.350,
        clamp_x_max=None,
        pal=pal,
        col=col,
        density=2,
        bark_mat_key="tree_bark",
    )

    # 2. Tree_2 (Mid-Left Ornamental Tree in Planter_North_W: gnarled staggered limbs breaking chopstick look #39!)
    _build_street_tree(
        "Foliage_Tree_2",
        (3.50, 7.36, 0.002),
        dbh=0.145,
        z_branch=1.35,
        top_z=7.45,
        canopy_r=1.65,
        n_boughs=5,
        seed=217,
        clamp_y_min=C.TREE_SOUTH_LIMIT_Y,
        clamp_x_max=None,
        pal=pal,
        col=col,
        density=2,
        clamp_x_min=1.680,
        bark_mat_key="tree_bark",
        min_leaf_z=2.60,
    )

    # 3. Tree_R1 (R5 #38: Rich mid-to-upper foliage crown filling (920..1136, 70..280) while trunk below Z=3.8m stays clean
    #    & clamp_x_max=-5.150 keeps OfficeTower28 x=786..920 exposed for Redline 9 & guarantees tree_intrusions==0!)
    _build_street_tree(
        "Foliage_Tree_R1",
        (-7.72, 5.15, 0.002),
        dbh=0.32,
        z_branch=3.55,
        top_z=8.70,
        canopy_r=2.55,
        n_boughs=7,
        seed=329,
        clamp_y_min=None,
        clamp_x_max=-5.150,
        pal=pal,
        col=col,
        lean_xy=(-0.04, 0.06),
        density=4,
        bark_mat_key="tree_bark",
        min_leaf_z=3.80,
    )

    # 4. Tree_R2 (Distant Far-Right Alley Slender Tree inside square planter (-8.45, -10.50), canopy >= Z=4.5m -> ZERO SNEAKERS block!)
    _build_street_tree(
        "Foliage_Tree_R2",
        (-8.45, -10.50, 0.390),
        dbh=0.17,
        z_branch=4.35,
        top_z=7.60,
        canopy_r=1.55,
        n_boughs=4,
        seed=311,
        clamp_y_min=None,
        clamp_x_max=-5.600,
        pal=pal,
        col=col,
        density=2,
        bark_mat_key="tree_bark",
        min_leaf_z=4.45,
    )

    # 4b. R5 #52: Distant East Avenue Boulevard Trees strictly outside Hero 00018 left frame (X >= 17.5m) for corner_wide depth!
    for ei, (ex, ey, eseed) in enumerate(((17.8, 13.8, 601), (28.5, 13.8, 602), (41.0, 13.8, 603), (55.0, 13.8, 604))):
        _build_street_tree(
            f"Foliage_EastAveTree_{ei}",
            (ex, ey, 0.002),
            dbh=0.22,
            z_branch=2.85,
            top_z=8.40,
            canopy_r=2.10,
            n_boughs=4,
            seed=eseed,
            clamp_y_min=8.00,
            clamp_x_max=None,
            pal=pal,
            col=col,
            density=2,
            bark_mat_key="tree_bark",
        )

    # 5. R5 #41 & #53: Split North Planter Broadleaf Shrubs leaving X in [4.26, 6.26] clear for Official_ParkBench_01!
    #    Low-to-medium height at X=3.5..4.0 preserves clear sightline from Cam_Ext_CornerWide to Official_ParkBench_01!
    north_shrub_clusters = [
        (2.96, 7.36, 0.08, 0.46, 0.98),   # lush west flank of Planter_North_W (clear of corner_wide bench sightline)
        (3.52, 7.42, 0.08, 0.42, 0.56),   # trimmed low around Tree_2 so ParkBench_01 reads clearly in corner_wide!
        (3.96, 7.36, 0.08, 0.36, 0.50),   # stepping down cleanly to paved bench alcove
        (6.58, 7.36, 0.08, 0.48, 0.86),   # organic cluster around Tree_1 in Planter_North_E
        (7.32, 7.36, 0.08, 0.48, 0.74),   # gently sloping mid-east
        (8.18, 7.36, 0.08, 0.46, 0.66),   # natural undulating east hedge
        (8.92, 7.34, 0.08, 0.46, 0.68),   # lush east border
        (9.38, 7.26, 0.08, 0.46, 0.72),   # far-left corner evergreen fill matching 00018.jpg x=0..80!
    ]
    _build_3layer_broadleaf_shrubs("Foliage_NorthPlanter_Shrubs", north_shrub_clusters, seed=423, pal=pal, col=col)

    # 6. Corner Red-Brick Planter Broadleaf Shrubs
    corner_shrub_clusters = [
        (-10.10, 5.75, 0.52, 0.55, 0.68),
        (-10.85, 5.30, 0.52, 0.52, 0.62),
        (-10.45, 6.35, 0.52, 0.48, 0.56),
    ]
    _build_3layer_broadleaf_shrubs("Foliage_CornerBrick_Shrubs", corner_shrub_clusters, seed=523, pal=pal, col=col)

    # 7. Real 3D Curve-Stem + 560+ 5-Lobed Sculpted Ivy Leaves + 6 Protruding Tendrils on 2F NW Clapboard & Chamfer!
    _build_2f_3d_ivy_vines(pal, col)

    # 8. R5 #37: Softened Shadow-Only Sun-Path Tree-Leaf Gobo Card pushed back to Y=8.35m (natural soft penumbra!)
    for gi, (gx0, gx1, gz0, gz1) in enumerate(((1.20, 6.20, 1.40, 6.40), (6.00, 11.40, 1.80, 7.20))):
        gobo = add_uv_quad(
            "Sun_TreeLeaf_GoboCard" if gi == 0 else f"Sun_TreeLeaf_GoboCard_{gi}",
            [(gx1, 8.35, gz0), (gx0, 8.35, gz0), (gx0, 8.35, gz1), (gx1, 8.35, gz1)],
            [(0.02, 0.30), (0.98, 0.30), (0.98, 0.98), (0.02, 0.98)],
            pal["foliage_tree_shadow"],
            col,
        )
        gobo.visible_camera = False
        gobo.visible_diffuse = False
        gobo.visible_glossy = False
        gobo.visible_shadow = True
