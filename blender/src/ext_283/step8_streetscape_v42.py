"""v42 Step 8 Precision Street-Photography Perimeter Curb, 2K Stone Pavers, 00018.jpg-Calibrated Yellow Tactile Paving,
Segmented Granite Curbs, Cast-Iron Storm Drain Grates, Sandstone Bollards, Tree Pits & Grates,
Refined Pet Shop Outdoor Rack + Twin Domes + Planters, Left Two Main Trees (Y >= 5.52 m, tree_intrusions == 0!),
Dry Cleaner Continuous Low Shrubs (NO BENCH!), and Grounded Utility Poles + Street Lamps (`ext_283`).

Strictly isolated to Step 8 (`*_v42.py`). ZERO collision with the 367 sealed 283 building meshes & 5 sealed interiors!
"""

from __future__ import annotations

import math
import random
import bmesh
import bpy
from mathutils import Euler, Vector

from .coords import C
from .mesh_utils import add_box_bm, add_cyl_bm, create_mesh_object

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
    center: Vector,
    size_xy: float,
    size_z: float,
    uv_rect: tuple[float, float, float, float],
    rng: random.Random,
    mat_index: int = 0,
    clamp_y_min: float | None = None,
    clamp_x_max: float | None = None,
    clamp_x_min: float | None = None,
    clamp_z_min: float | None = None,
) -> None:
    """Add 3 intersecting angled anime alpha-leaf cards with HARD geometric boundary clamps."""
    u0, v0, u1, v1 = uv_rect
    base_yaw = rng.uniform(0.0, math.pi)
    for k in range(3):
        yaw = base_yaw + k * (math.pi / 3.0) + rng.uniform(-0.16, 0.16)
        tilt = rng.uniform(-0.34, 0.34)
        rot = Euler((tilt, rng.uniform(-0.20, 0.20), yaw), "XYZ").to_matrix()
        hw = size_xy * 0.5 * rng.uniform(0.86, 1.12)
        hh = size_z * 0.5 * rng.uniform(0.86, 1.12)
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
            if clamp_z_min is not None and wp.z < clamp_z_min:
                wp.z = clamp_z_min
            verts.append(bm.verts.new(wp))
        f = bm.faces.new(verts)
        f.material_index = mat_index
        f.smooth = True
        flip_u = rng.random() < 0.5
        uvs = [(u1, v0), (u0, v0), (u0, v1), (u1, v1)] if flip_u else [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        for lp_f, uvc in zip(f.loops, uvs):
            lp_f[uv0].uv = uvc


def _add_catenary_cable_bm(
    bm: bmesh.types.BMesh,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    sag: float = 0.28,
    radius: float = 0.010,
    n_seg: int = 12,
    mat_index: int = 0,
) -> None:
    v0, v1 = Vector(p0), Vector(p1)
    pts = []
    for i in range(n_seg + 1):
        t = i / float(n_seg)
        p = v0.lerp(v1, t)
        p.z -= 4.0 * sag * t * (1.0 - t)
        pts.append(p)
    for i in range(n_seg):
        add_cyl_bm(bm, tuple(pts[i]), tuple(pts[i + 1]), radius, radius, seg=5, mat_index=mat_index, cap_ends=False)


def _add_segmented_curb_x(
    bm: bmesh.types.BMesh,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
    seg_len: float = 0.90,
    joint: float = 0.008,
    mat_index: int = 2,
) -> None:
    """Build real segmented beveled granite curbstone blocks along X with crisp expansion joints."""
    n = max(1, int(round((x1 - x0) / seg_len)))
    step = (x1 - x0) / float(n)
    for i in range(n):
        ax = x0 + i * step + joint * 0.5
        bx = x0 + (i + 1) * step - joint * 0.5
        if bx > ax + 0.02:
            add_box_bm(bm, (ax, y0, z0), (bx, y1, z1), bevel_r=0.010, mat_index=mat_index)


def _add_segmented_curb_y(
    bm: bmesh.types.BMesh,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
    seg_len: float = 0.90,
    joint: float = 0.008,
    mat_index: int = 2,
) -> None:
    """Build real segmented beveled granite curbstone blocks along Y with crisp expansion joints."""
    n = max(1, int(round((y1 - y0) / seg_len)))
    step = (y1 - y0) / float(n)
    for i in range(n):
        ay = y0 + i * step + joint * 0.5
        by = y0 + (i + 1) * step - joint * 0.5
        if by > ay + 0.02:
            add_box_bm(bm, (x0, ay, z0), (x1, by, z1), bevel_r=0.010, mat_index=mat_index)


def _add_storm_drain_grate(
    bm: bmesh.types.BMesh,
    cx: float,
    cy: float,
    z_top: float,
    along_x: bool = True,
    mat_iron: int = 0,
    mat_sump: int = 1,
) -> None:
    """Add a realistic 3D Japanese roadside cast-iron slotted storm drain grate (0.92 x 0.36 m)."""
    L, W = 0.92, 0.36
    hl, hw = L * 0.5, W * 0.5
    ft = 0.028
    if along_x:
        # Dark recessed sump cavity beneath grate
        add_box_bm(bm, (cx - hl + ft, cy - hw + ft, z_top - 0.050), (cx + hl - ft, cy + hw - ft, z_top - 0.014), mat_index=mat_sump)
        # Outer perimeter cast-iron frame
        add_box_bm(bm, (cx - hl, cy - hw, z_top - 0.018), (cx + hl, cy - hw + ft, z_top + 0.003), bevel_r=0.003, mat_index=mat_iron)
        add_box_bm(bm, (cx - hl, cy + hw - ft, z_top - 0.018), (cx + hl, cy + hw, z_top + 0.003), bevel_r=0.003, mat_index=mat_iron)
        add_box_bm(bm, (cx - hl, cy - hw + ft, z_top - 0.018), (cx - hl + ft, cy + hw - ft, z_top + 0.003), bevel_r=0.003, mat_index=mat_iron)
        add_box_bm(bm, (cx + hl - ft, cy - hw + ft, z_top - 0.018), (cx + hl, cy + hw - ft, z_top + 0.003), bevel_r=0.003, mat_index=mat_iron)
        # Central spine + 15 crisp transverse slotted iron bars
        add_box_bm(bm, (cx - hl + ft, cy - 0.014, z_top - 0.014), (cx + hl - ft, cy + 0.014, z_top + 0.001), mat_index=mat_iron)
        n_bars = 15
        for bi in range(n_bars):
            bx = (cx - hl + ft + 0.03) + bi * ((L - 2 * ft - 0.06) / float(n_bars - 1))
            add_box_bm(bm, (bx - 0.011, cy - hw + ft, z_top - 0.013), (bx + 0.011, cy + hw - ft, z_top + 0.002), mat_index=mat_iron)
    else:
        add_box_bm(bm, (cx - hw + ft, cy - hl + ft, z_top - 0.050), (cx + hw - ft, cy + hl - ft, z_top - 0.014), mat_index=mat_sump)
        add_box_bm(bm, (cx - hw, cy - hl, z_top - 0.018), (cx - hw + ft, cy + hl, z_top + 0.003), bevel_r=0.003, mat_index=mat_iron)
        add_box_bm(bm, (cx + hw - ft, cy - hl, z_top - 0.018), (cx + hw, cy + hl, z_top + 0.003), bevel_r=0.003, mat_index=mat_iron)
        add_box_bm(bm, (cx - hw + ft, cy - hl, z_top - 0.018), (cx + hw - ft, cy - hl + ft, z_top + 0.003), bevel_r=0.003, mat_index=mat_iron)
        add_box_bm(bm, (cx - hw + ft, cy + hl - ft, z_top - 0.018), (cx + hw - ft, cy + hl, z_top + 0.003), bevel_r=0.003, mat_index=mat_iron)
        add_box_bm(bm, (cx - 0.014, cy - hl + ft, z_top - 0.014), (cx + 0.014, cy + hl - ft, z_top + 0.001), mat_index=mat_iron)
        n_bars = 15
        for bi in range(n_bars):
            by = (cy - hl + ft + 0.03) + bi * ((L - 2 * ft - 0.06) / float(n_bars - 1))
            add_box_bm(bm, (cx - hw + ft, by - 0.011, z_top - 0.013), (cx + hw - ft, by + 0.011, z_top + 0.002), mat_index=mat_iron)


# =============================================================================
# 1. ROADWAYS, GUTTERS, STORM DRAINS, 2K STONE SIDEWALKS, 00018 TACTILE & BOLLARDS
# =============================================================================
def build_roads_sidewalks_and_curbs_v42(
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[str]:
    """Build 283 perimeter street-photography ground, gutters, storm drains, segmented curbs,
    2K stone pavers, 00018.jpg-calibrated yellow tactile paving, and warm sandstone bollards.
    NEVER merged with Env_Surroundings_Placeholder! Strictly 0.0 mm clear of 367 sealed 283 meshes!
    """
    names: list[str] = []

    # 1A. Clean Urban Asphalt Roadway, Concrete Roadside Gutters & Crisp Japanese White Markings (Z_top = -0.100)
    bm_road = bmesh.new()
    # 0=asphalt_road, 1=road_marking_white, 2=gutter_concrete, 3=far_ground_plane
    add_box_bm(bm_road, (-60.0, -64.0, -0.220), (68.0, 62.0, -0.100), mat_index=0)
    add_box_bm(bm_road, (-190.0, -190.0, -0.350), (190.0, 190.0, -0.160), mat_index=3)

    # Concrete roadside L-gutter bands right along North & East curbstones (Z=-0.097)
    add_box_bm(bm_road, (-3.60, 7.55, -0.105), (13.72, 7.98, -0.096), mat_index=2)    # North gutter
    add_box_bm(bm_road, (13.72, -26.0, -0.105), (14.15, 7.55, -0.096), mat_index=2)   # East gutter

    # Crisp Japanese white solid shoulder lines (15 cm wide) along North main street (Y = 8.05 & 14.35)
    add_box_bm(bm_road, (-44.0, 8.04, -0.099), (-5.80, 8.19, -0.095), mat_index=1)
    add_box_bm(bm_road, (-1.80, 8.04, -0.099), (48.0, 8.19, -0.095), mat_index=1)
    add_box_bm(bm_road, (-44.0, 14.28, -0.099), (-5.80, 14.43, -0.095), mat_index=1)
    add_box_bm(bm_road, (-1.80, 14.28, -0.099), (48.0, 14.43, -0.095), mat_index=1)
    # Dashed center line on North main street (skipping NW crosswalk zone X[-6.5..-1.5])
    for seg_x in list(range(-40, -10, 6)) + list(range(2, 46, 6)):
        add_box_bm(bm_road, (float(seg_x), 11.14, -0.099), (float(seg_x + 3.0), 11.29, -0.095), mat_index=1)
    # White stop bar (45 cm wide) approaching NW crosswalk from East!
    add_box_bm(bm_road, (-1.05, 8.22, -0.099), (-0.60, 11.08, -0.095), mat_index=1)
    # Authentic Japanese Zebra Crosswalk aligned directly with NW Corner Tactile Bend (X[-5.10..-2.20], Y[8.30..14.15])!
    for zi in range(7):
        zy = 8.38 + zi * 0.88
        add_box_bm(bm_road, (-5.10, zy, -0.099), (-2.25, zy + 0.44, -0.095), mat_index=1)
    # East side street crisp white shoulder edge lines (X = 14.20 & 17.85)
    add_box_bm(bm_road, (14.20, -34.0, -0.099), (14.34, 7.40, -0.095), mat_index=1)
    add_box_bm(bm_road, (17.74, -34.0, -0.099), (17.88, 7.40, -0.095), mat_index=1)

    create_mesh_object(
        "Step8_Street_AsphaltAndMarkings",
        bm_road,
        [pal["asphalt_road"], pal["road_marking_white"], pal["gutter_concrete"], pal["far_ground_plane"]],
        col,
        uv_scale=0.15,
    )
    names.append("Step8_Street_AsphaltAndMarkings")

    # 1B. Cast-Iron Roadside Storm Drain Grates (路边雨水篦子 — 5 detailed grates inset into concrete gutters!)
    bm_dr = bmesh.new()
    for gx in (-1.20, 3.55, 10.60):
        _add_storm_drain_grate(bm_dr, gx, 7.76, -0.095, along_x=True, mat_iron=0, mat_sump=1)
    for gy in (-2.20, -10.80):
        _add_storm_drain_grate(bm_dr, 13.93, gy, -0.095, along_x=False, mat_iron=0, mat_sump=1)
    # Subtle West alley drainage grate tucked cleanly near South back alley junction
    _add_storm_drain_grate(bm_dr, -6.20, -13.60, -0.002, along_x=True, mat_iron=0, mat_sump=1)
    create_mesh_object(
        "Step8_Street_StormDrainGrates",
        bm_dr,
        [pal["drain_cast_iron"], pal["drain_sump_dark"]],
        col,
        uv_scale=1.0,
    )
    names.append("Step8_Street_StormDrainGrates")

    # 1C. 2K Stone-Tiled Sidewalks, West Shopping Alley & Segmented Granite Curbs (0.0 mm clear of 367 sealed meshes!)
    bm_sw = bmesh.new()
    # 0=sidewalk_paver (2K square stone slabs), 1=alley_tile (2K running-bond cool stone), 2=curb_granite
    fx0, fx1 = C.X_W - 0.006, C.X_E + 0.006    # -3.059 .. +11.866
    fy0, fy1 = C.Y_S - 0.006, C.Y_N + 0.006    # -13.426 .. +3.850

    # North 283 main sidewalk (2K square light-grey stone slabs): X[-3.059..+13.54], Y[+3.850..+7.348]
    add_box_bm(bm_sw, (fx0, fy1, -0.098), (13.540, 7.348, -0.002), mat_index=0)
    # Segmented beveled granite curbstones along North sidewalk edge (Y=7.350..7.550, 0.90 m blocks!)
    _add_segmented_curb_x(bm_sw, -2.10, 13.72, 7.350, 7.550, -0.098, +0.006, seg_len=0.90, mat_index=2)
    # Lowered wheelchair/crosswalk drop-curb apron right at NW corner crosswalk (X[-5.15..-2.10], Y=7.35..7.55)
    _add_segmented_curb_x(bm_sw, -5.15, -2.10, 7.350, 7.550, -0.098, -0.025, seg_len=0.76, mat_index=2)
    _add_segmented_curb_x(bm_sw, -9.40, -5.15, 7.350, 7.550, -0.098, +0.006, seg_len=0.85, mat_index=2)

    # 1F North 4-step natural granite threshold landing (flush outside bluestone steps, clearing CorrPier_W/E Y<=3.889!)
    add_box_bm(bm_sw, (2.900, 3.894, -0.001), (3.814, 4.340, +0.015), bevel_r=0.005, mat_index=2)

    # West shopping alley 2K running-bond cool stone pavers: X[-9.40..-3.061], Y[-26.0..+7.348]
    add_box_bm(bm_sw, (-9.400, -26.000, -0.098), (fx0 - 0.002, 7.348, -0.002), mat_index=1)
    # Subtle stone border band separating North square slabs & West alley pavers along X = -3.06
    _add_segmented_curb_y(bm_sw, -3.22, -3.062, 3.852, 7.340, -0.015, +0.001, seg_len=0.70, mat_index=2)

    # East 283 sidewalk (2K square slabs): X[+11.868..+13.540], Y[-26.0..+3.848]
    add_box_bm(bm_sw, (fx1 + 0.002, -26.000, -0.098), (13.540, fy1 - 0.002, -0.002), mat_index=0)
    # Segmented beveled granite curbstones along East sidewalk (X=13.545..13.720)
    _add_segmented_curb_y(bm_sw, 13.545, 13.720, -26.00, 7.34, -0.098, +0.006, seg_len=0.90, mat_index=2)

    # South back alley paved stone apron (2K running-bond): X[-3.059..+11.866], Y[-26.0..-13.428]
    add_box_bm(bm_sw, (fx0, -26.000, -0.098), (fx1, fy0 - 0.002, -0.002), mat_index=1)

    # Clean Opposite Sidewalk Edges (strictly standalone street curbing, ZERO neighbor boxes merged!)
    add_box_bm(bm_sw, (-42.0, 14.80, -0.098), (46.0, 18.20, -0.002), mat_index=0)
    _add_segmented_curb_x(bm_sw, -42.0, 46.0, 14.60, 14.798, -0.098, +0.006, seg_len=1.20, mat_index=2)
    add_box_bm(bm_sw, (-22.0, -26.0, -0.098), (-9.404, 7.348, -0.002), mat_index=0)
    _add_segmented_curb_x(bm_sw, -22.0, -9.404, 7.350, 7.550, -0.098, +0.006, seg_len=1.00, mat_index=2)
    add_box_bm(bm_sw, (18.20, -26.0, -0.098), (28.0, 7.348, -0.002), mat_index=0)
    _add_segmented_curb_y(bm_sw, 18.02, 18.198, -26.0, 7.35, -0.098, +0.006, seg_len=1.00, mat_index=2)

    create_mesh_object(
        "Step8_Street_SidewalksAndCurbs",
        bm_sw,
        [pal["sidewalk_paver"], pal["alley_tile"], pal["curb_granite"]],
        col,
        uv_scale=0.35,
    )
    names.append("Step8_Street_SidewalksAndCurbs")

    # 1D. 00018.jpg-CALIBRATED Yellow Tactile Paving (黄色盲道 — 贴近宠物店前侧 + 西北角立式灯箱外自然拐弯接斑马线!)
    bm_tac = bmesh.new()

    def _add_tactile_rib_block_x(x0: float, x1: float, yc: float, w: float = 0.32) -> None:
        """Segmented 32x32 cm yellow directional tactile tiles running along X (4 raised longitudinal ribs)."""
        n = max(1, int(round((x1 - x0) / 0.32)))
        step = (x1 - x0) / float(n)
        for i in range(n):
            ax = x0 + i * step + 0.003
            bx = x0 + (i + 1) * step - 0.003
            add_box_bm(bm_tac, (ax, yc - w * 0.5, -0.001), (bx, yc + w * 0.5, +0.006), bevel_r=0.002, mat_index=0)
            for r_off in (-0.105, -0.035, +0.035, +0.105):
                add_box_bm(bm_tac, (ax + 0.015, yc + r_off - 0.014, 0.006), (bx - 0.015, yc + r_off + 0.014, 0.012), mat_index=0)

    def _add_tactile_rib_block_y(xc: float, y0: float, y1: float, w: float = 0.32) -> None:
        """Segmented 32x32 cm yellow directional tactile tiles running along Y (4 raised longitudinal ribs)."""
        n = max(1, int(round((y1 - y0) / 0.32)))
        step = (y1 - y0) / float(n)
        for i in range(n):
            ay = y0 + i * step + 0.003
            by = y0 + (i + 1) * step - 0.003
            add_box_bm(bm_tac, (xc - w * 0.5, ay, -0.001), (xc + w * 0.5, by, +0.006), bevel_r=0.002, mat_index=0)
            for r_off in (-0.105, -0.035, +0.035, +0.105):
                add_box_bm(bm_tac, (xc + r_off - 0.014, ay + 0.015, 0.006), (xc + r_off + 0.014, by - 0.015, 0.012), mat_index=0)

    def _add_tactile_dot_pad(xc: float, yc: float, sz: float = 0.34) -> None:
        """Authentic 5x5 raised blister warning tactile pad at corner turns & crosswalk mouths."""
        hs = sz * 0.5
        add_box_bm(bm_tac, (xc - hs, yc - hs, -0.001), (xc + hs, yc + hs, +0.006), bevel_r=0.002, mat_index=0)
        for ix in range(5):
            for iy in range(5):
                dx = (xc - hs + 0.042) + ix * ((sz - 0.084) / 4.0)
                dy = (yc - hs + 0.042) + iy * ((sz - 0.084) / 4.0)
                add_cyl_bm(bm_tac, (dx, dy, 0.006), (dx, dy, 0.013), 0.014, 0.010, seg=8, mat_index=0)

    # Exact 00018.jpg geometry:
    # - Runs right in front of Pet Shop & S14 standing lightbox (Y_center = 4.70 m, Y[4.54..4.86], 16 cm north of S14 base!)
    # - NW Corner T-junction warning dot-pad right outside NW vertical downspout & S14 lightbox (X = -3.48, Y = 4.70)!
    _add_tactile_rib_block_x(-3.30, 12.60, yc=4.70)     # East past Pet Shop, 4-step Corridor, Dry Cleaner shrubs!
    _add_tactile_dot_pad(-3.48, 4.70, sz=0.35)          # Iconic NW corner warning dot pad!
    _add_tactile_rib_block_x(-9.20, -3.66, yc=4.70)     # West branch cleanly crossing West alley mouth (matches 00018.jpg!)
    _add_tactile_rib_block_y(-3.48, 4.88, 6.96)         # North branch turning 90 deg cleanly toward NW zebra crosswalk!
    _add_tactile_dot_pad(-3.48, 7.14, sz=0.35)          # Crosswalk curb-edge warning dot pad!
    # East corner warning pad turning gently along East sidewalk edge
    _add_tactile_dot_pad(12.78, 4.70, sz=0.35)

    create_mesh_object("Step8_Street_YellowTactilePaving", bm_tac, [pal["tactile_yellow"]], col, uv_scale=1.0)
    names.append("Step8_Street_YellowTactilePaving")

    # 1E. Warm Pale-Sandstone Spherical-Cap Bollards (车挡石柱 — calibrated to 00018.jpg right foreground!)
    bm_bol = bmesh.new()
    # Positions tuned to 00018.jpg right foreground across West alley mouth (south of tactile Y=4.54) + East corner
    bollard_coords = [
        (-5.65, 3.55),   # Iconic NW alley bollard #1 (00018.jpg bottom right foreground!)
        (-7.05, 3.55),   # Iconic NW alley bollard #2 (00018.jpg bottom right foreground!)
        (-8.45, 3.55),   # Alley bollard #3
        (12.88, 6.75),   # NE street corner bollard
        (12.88, 3.65),   # East sidewalk guard bollard
    ]
    for bx, by in bollard_coords:
        # Chamfered plinth ring + tapered sandstone cylinder + recessed collar + smooth multi-ring spherical cap (H = 0.85 m)
        add_cyl_bm(bm_bol, (bx, by, -0.002), (bx, by, 0.045), 0.148, 0.136, seg=18, mat_index=0)
        add_cyl_bm(bm_bol, (bx, by, 0.045), (bx, by, 0.665), 0.132, 0.122, seg=18, mat_index=0)
        add_cyl_bm(bm_bol, (bx, by, 0.665), (bx, by, 0.695), 0.114, 0.114, seg=18, mat_index=1)
        add_cyl_bm(bm_bol, (bx, by, 0.695), (bx, by, 0.765), 0.122, 0.112, seg=18, mat_index=0)
        add_cyl_bm(bm_bol, (bx, by, 0.765), (bx, by, 0.818), 0.112, 0.084, seg=18, mat_index=0)
        add_cyl_bm(bm_bol, (bx, by, 0.818), (bx, by, 0.852), 0.084, 0.028, seg=18, mat_index=0)
    create_mesh_object(
        "Step8_Street_SandstoneBollards", bm_bol, [pal["bollard_stone"], pal["curb_granite"]], col, uv_scale=1.0
    )
    names.append("Step8_Street_SandstoneBollards")

    return names


# =============================================================================
# 2. REFINED PET SHOP OUTDOOR RACK + TWIN IGLOO DOMES + TERRACOTTA PLANTERS (00018.jpg)
# =============================================================================
def build_pet_shop_outdoor_props_v42(
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[str]:
    """Refined 00018.jpg Pet Shop sidewalk props:
    - Slim dark-bronze 4-tier wire display rack with twin rounded igloo pet beds (dusty plum-berry & mint-sage
      with recessed dark cat-cave openings!), upright shampoo bottles, navy pet pouches & folded blankets!
    - Two sculpted terracotta planters under S07 poster next to S14 corner lightbox!
    """
    names: list[str] = []
    bm = bmesh.new()
    # 0=pet_rack_bronze, 1=pet_pack_cream, 2=pet_pack_navy, 3=pet_dome_berry, 4=pet_dome_sage,
    # 5=pet_dome_inside, 6=pet_pack_peach, 7=pet_pack_grey, 8=terracotta_pot, 9=soil_bed

    rx0, rx1 = 1.480, 2.260
    ry0, ry1 = 3.890, 4.250
    # Slim tubular bronze posts + top arched rail + side wire cross-bars
    for px in (rx0 + 0.012, rx1 - 0.012):
        for py in (ry0 + 0.012, ry1 - 0.012):
            add_cyl_bm(bm, (px, py, 0.000), (px, py, 1.320), 0.010, 0.010, seg=8, mat_index=0)
    # Side wire lattice rails
    for sz_r in (0.30, 0.65, 1.00, 1.30):
        add_cyl_bm(bm, (rx0 + 0.012, ry0 + 0.012, sz_r), (rx0 + 0.012, ry1 - 0.012, sz_r), 0.006, 0.006, seg=6, mat_index=0)
        add_cyl_bm(bm, (rx1 - 0.012, ry0 + 0.012, sz_r), (rx1 - 0.012, ry1 - 0.012, sz_r), 0.006, 0.006, seg=6, mat_index=0)

    # 4 wire-framed shelves with slim front lip guard bars
    shelf_zs = (0.14, 0.48, 0.82, 1.15)
    for sz in shelf_zs:
        add_box_bm(bm, (rx0, ry0, sz), (rx1, ry1, sz + 0.018), bevel_r=0.003, mat_index=0)
        add_cyl_bm(bm, (rx0 + 0.012, ry1 - 0.010, sz + 0.055), (rx1 - 0.012, ry1 - 0.010, sz + 0.055), 0.006, 0.006, seg=6, mat_index=0)

    # Tier 1 (bottom, Z=0.16..0.42): neat folded pastel-grey & cream pet blankets/mats
    for ci, bx in enumerate((1.54, 1.88)):
        for fi in range(3):
            fz = 0.160 + fi * 0.072
            add_box_bm(bm, (bx, ry0 + 0.04, fz), (bx + 0.30, ry1 - 0.03, fz + 0.062), bevel_r=0.010, mat_index=7 if (fi + ci) % 2 == 0 else 1)

    # Tier 2 (Z=0.50..0.76): upright navy-blue & peach pet food pouches
    for bi in range(6):
        bx = rx0 + 0.042 + bi * 0.118
        add_box_bm(bm, (bx, ry0 + 0.06, 0.500), (bx + 0.096, ry1 - 0.04, 0.745), bevel_r=0.008, mat_index=2 if bi < 4 else 6)

    # Tier 3 (Z=0.84..1.08): row of 7 upright cream pet-care shampoo bottles with pastel caps!
    for bi in range(7):
        bx = rx0 + 0.075 + bi * 0.104
        by = 0.5 * (ry0 + ry1) + 0.02
        add_cyl_bm(bm, (bx, by, 0.840), (bx, by, 1.020), 0.030, 0.028, seg=10, mat_index=1)
        add_cyl_bm(bm, (bx, by, 1.020), (bx, by, 1.060), 0.016, 0.015, seg=8, mat_index=3 if bi % 2 == 0 else 4)

    # Top Tier (Z=1.17..1.50): Iconic Twin Domed Igloo Pet Beds ("双球摆件" — berry left, sage right, recessed dark caves!)
    for bx, m_dome in [(1.68, 3), (2.06, 4)]:
        by = 4.07
        bz = 1.170
        rings = [
            (0.000, 0.158), (0.045, 0.176), (0.115, 0.180), (0.185, 0.168),
            (0.245, 0.140), (0.295, 0.098), (0.326, 0.045),
        ]
        for k in range(len(rings) - 1):
            add_cyl_bm(bm, (bx, by, bz + rings[k][0]), (bx, by, bz + rings[k + 1][0]), rings[k][1], rings[k + 1][1], seg=18, mat_index=m_dome)
        # Cute front arched opening trim & dark recessed cat-cave mouth (+Y)
        add_cyl_bm(bm, (bx, by + 0.140, bz + 0.100), (bx, by + 0.180, bz + 0.100), 0.078, 0.074, seg=14, mat_index=1)
        add_cyl_bm(bm, (bx, by + 0.152, bz + 0.095), (bx, by + 0.184, bz + 0.095), 0.058, 0.056, seg=14, mat_index=5)

    # Two Sculpted Terracotta Planters Under Puppy/Kitten Poster (00018.jpg next to S14 lightbox!)
    add_cyl_bm(bm, (-1.26, 4.08, 0.000), (-1.26, 4.08, 0.230), 0.130, 0.175, seg=16, mat_index=8)
    add_cyl_bm(bm, (-1.26, 4.08, 0.220), (-1.26, 4.08, 0.268), 0.188, 0.185, seg=16, mat_index=8)
    add_cyl_bm(bm, (-1.26, 4.08, 0.225), (-1.26, 4.08, 0.258), 0.158, 0.158, seg=14, mat_index=9)

    add_box_bm(bm, (-2.04, 3.94, 0.000), (-1.52, 4.22, 0.195), bevel_r=0.010, mat_index=8)
    add_box_bm(bm, (-2.06, 3.92, 0.185), (-1.50, 4.24, 0.222), bevel_r=0.008, mat_index=8)
    add_box_bm(bm, (-2.00, 3.97, 0.190), (-1.56, 4.19, 0.218), mat_index=9)

    create_mesh_object(
        "Step8_Street_PetShopRackAndPots",
        bm,
        [
            pal["pet_rack_bronze"], pal["pet_pack_cream"], pal["pet_pack_navy"], pal["pet_dome_berry"],
            pal["pet_dome_sage"], pal["pet_dome_inside"], pal["pet_pack_peach"], pal["pet_pack_grey"],
            pal["terracotta_pot"], pal["soil_bed"],
        ],
        col,
        uv_scale=1.0,
    )
    names.append("Step8_Street_PetShopRackAndPots")

    # Lush foliage tufts for the 2 pet shop terracotta planters
    bm_pf = bmesh.new()
    uv0 = bm_pf.loops.layers.uv.new("UVMap")
    rng = random.Random(28311)
    for cx, cy, z0, n_cl, sz in [(-1.26, 4.08, 0.40, 8, 0.36), (-1.88, 4.08, 0.34, 6, 0.28), (-1.66, 4.08, 0.34, 6, 0.28)]:
        for _ in range(n_cl):
            pt = Vector((cx + rng.uniform(-0.10, 0.10), cy + rng.uniform(-0.08, 0.08), z0 + rng.uniform(-0.06, 0.12)))
            _add_crossed_foliage_cluster(
                bm_pf, uv0, pt, size_xy=sz, size_z=sz * 0.82,
                uv_rect=LEAF_ATLAS_REGIONS[rng.randrange(len(LEAF_ATLAS_REGIONS))],
                rng=rng, mat_index=0 if pt.z > z0 + 0.02 else 1,
                clamp_y_min=3.90, clamp_z_min=0.22,
            )
    create_mesh_object(
        "Step8_Street_PetShopPlanterFoliage",
        bm_pf,
        [pal["shrub_leaf_top"], pal["shrub_leaf_mid"]],
        col,
        preserve_uv0=True,
    )
    names.append("Step8_Street_PetShopPlanterFoliage")
    return names


# =============================================================================
# 3. REFINED TREE PITS (SEGMENTED GRANITE + CAST-IRON TREE GRATES), TREES & SHRUBS
# =============================================================================
def _build_zelkova_tree_v42(
    name: str,
    base_xy: tuple[float, float],
    height: float,
    canopy_r: float,
    lean_xy: tuple[float, float],
    seed: int,
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    clamp_y_min: float | None = None,
    clamp_x_min: float | None = None,
    clamp_x_max: float | None = None,
    min_leaf_z: float = 2.65,
) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Build a crisp lightweight anime Zelkova street tree with root flare, secondary twigs & backlit leaf clusters."""
    rng = random.Random(seed)
    bx, by = base_xy
    lx, ly = lean_xy

    bm_tr = bmesh.new()
    z_fork = height * 0.34
    n_tseg = 7
    trunk_pts = []
    for i in range(n_tseg + 1):
        t = i / float(n_tseg)
        sway_x = math.sin(t * math.pi * 1.15) * 0.13 + lx * (t ** 1.2)
        sway_y = math.cos(t * math.pi * 0.85) * 0.05 + ly * (t ** 1.2)
        pt = Vector((bx + sway_x, by + sway_y, -0.02 + z_fork * t))
        if clamp_y_min is not None:
            pt.y = max(pt.y, clamp_y_min + 0.18)
        trunk_pts.append(pt)

    # Organic basal root flare at soil line
    add_cyl_bm(bm_tr, (bx, by, -0.02), tuple(trunk_pts[1]), 0.225, 0.162, seg=10, mat_index=0)
    for i in range(1, n_tseg):
        r0 = 0.162 * (1.0 - 0.35 * ((i - 1) / float(n_tseg - 1)))
        r1 = 0.162 * (1.0 - 0.35 * (i / float(n_tseg - 1)))
        add_cyl_bm(bm_tr, tuple(trunk_pts[i]), tuple(trunk_pts[i + 1]), r0, r1, seg=9, mat_index=0)

    fork_top = trunk_pts[-1]
    branch_tips: list[tuple[Vector, float, bool]] = []
    n_br = 7
    for bi in range(n_br):
        ang = (2.0 * math.pi * bi / n_br) + rng.uniform(-0.22, 0.22)
        rad = canopy_r * rng.uniform(0.60, 0.95)
        bz_end = height * rng.uniform(0.72, 0.96)
        p_mid = fork_top + Vector((math.cos(ang) * rad * 0.48, math.sin(ang) * rad * 0.48, (bz_end - fork_top.z) * 0.52))
        p_tip = fork_top + Vector((math.cos(ang) * rad, math.sin(ang) * rad, bz_end - fork_top.z))
        # Secondary fork twig for crisp close-up silhouette!
        ang2 = ang + rng.uniform(-0.55, 0.55)
        p_sub = p_mid + Vector((math.cos(ang2) * rad * 0.42, math.sin(ang2) * rad * 0.42, rng.uniform(0.45, 0.95)))

        for pt in (p_mid, p_tip, p_sub):
            if clamp_y_min is not None:
                pt.y = max(pt.y, clamp_y_min + 0.42)
            if clamp_x_min is not None:
                pt.x = max(pt.x, clamp_x_min + 0.42)
            if clamp_x_max is not None:
                pt.x = min(pt.x, clamp_x_max - 0.42)

        add_cyl_bm(bm_tr, tuple(fork_top), tuple(p_mid), 0.086, 0.054, seg=7, mat_index=0)
        add_cyl_bm(bm_tr, tuple(p_mid), tuple(p_tip), 0.054, 0.022, seg=6, mat_index=0)
        add_cyl_bm(bm_tr, tuple(p_mid), tuple(p_sub), 0.042, 0.016, seg=5, mat_index=0)
        is_sun = (p_tip.z > height * 0.78) or (p_tip.y > by)
        branch_tips.append((p_mid, 0.92, False))
        branch_tips.append((p_tip, 1.02, is_sun))
        branch_tips.append((p_sub, 0.88, True))

    trunk_obj = create_mesh_object(f"{name}_Trunk", bm_tr, [pal["tree_bark"]], col, uv_scale=0.6)
    trunk_obj["category"] = "step8_tree_trunk"

    bm_lf = bmesh.new()
    uv0 = bm_lf.loops.layers.uv.new("UVMap")
    for tip, sc, is_sun in branch_tips:
        for _ in range(3):
            c = tip + Vector((rng.uniform(-0.52, 0.52), rng.uniform(-0.46, 0.46), rng.uniform(-0.34, 0.42)))
            c.z = max(c.z, min_leaf_z + 0.45)
            if clamp_y_min is not None:
                c.y = max(c.y, clamp_y_min + 0.48)
            if clamp_x_min is not None:
                c.x = max(c.x, clamp_x_min + 0.46)
            if clamp_x_max is not None:
                c.x = min(c.x, clamp_x_max - 0.46)
            m_idx = 0 if (is_sun or c.z > height * 0.68 or rng.random() < 0.45) else 1
            _add_crossed_foliage_cluster(
                bm_lf, uv0, c,
                size_xy=1.02 * sc, size_z=0.88 * sc,
                uv_rect=LEAF_ATLAS_REGIONS[rng.randrange(len(LEAF_ATLAS_REGIONS))],
                rng=rng, mat_index=m_idx,
                clamp_y_min=clamp_y_min, clamp_x_min=clamp_x_min, clamp_x_max=clamp_x_max, clamp_z_min=min_leaf_z,
            )

    for _ in range(10):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        rad = rng.uniform(0.15, canopy_r * 0.72)
        c = Vector((bx + lx + math.cos(ang) * rad, by + ly + math.sin(ang) * rad, rng.uniform(height * 0.68, height * 1.02)))
        if clamp_y_min is not None:
            c.y = max(c.y, clamp_y_min + 0.48)
        if clamp_x_min is not None:
            c.x = max(c.x, clamp_x_min + 0.46)
        if clamp_x_max is not None:
            c.x = min(c.x, clamp_x_max - 0.46)
        _add_crossed_foliage_cluster(
            bm_lf, uv0, c,
            size_xy=1.10, size_z=0.94,
            uv_rect=LEAF_ATLAS_REGIONS[rng.randrange(len(LEAF_ATLAS_REGIONS))],
            rng=rng, mat_index=0,
            clamp_y_min=clamp_y_min, clamp_x_min=clamp_x_min, clamp_x_max=clamp_x_max, clamp_z_min=min_leaf_z,
        )

    canopy_obj = create_mesh_object(
        f"{name}_Canopy",
        bm_lf,
        [pal["foliage_tree_sunlit"], pal["foliage_tree_shadow"]],
        col,
        preserve_uv0=True,
    )
    canopy_obj["category"] = "step8_tree_canopy"
    return trunk_obj, canopy_obj


def build_street_trees_and_shrubs_v42(
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> tuple[list[str], list[str]]:
    """Build segmented granite planter curbs, cast-iron tree grates, left 2 main trees (Y >= 5.52 m),
    right alley framing trees, and continuous low green shrubs in front of Dry Cleaner (NO BENCH!).
    """
    all_names: list[str] = []
    tree_names: list[str] = []

    # --- 3A. Segmented Granite Planter Bed Curbing & Cast-Iron Tree Root Grates (X[4.48..11.65], Y[5.72..7.18]) ---
    bm_bed = bmesh.new()
    # 0=curb_granite, 1=soil_bed, 2=drain_cast_iron
    bx0, bx1, by0, by1 = 4.480, 11.650, 5.720, 7.180
    cw = 0.125
    _add_segmented_curb_x(bm_bed, bx0, bx1, by0, by0 + cw, -0.001, 0.150, seg_len=0.80, joint=0.006, mat_index=0)
    _add_segmented_curb_x(bm_bed, bx0, bx1, by1 - cw, by1, -0.001, 0.150, seg_len=0.80, joint=0.006, mat_index=0)
    _add_segmented_curb_y(bm_bed, bx0, bx0 + cw, by0 + cw, by1 - cw, -0.001, 0.150, seg_len=0.65, joint=0.006, mat_index=0)
    _add_segmented_curb_y(bm_bed, bx1 - cw, bx1, by0 + cw, by1 - cw, -0.001, 0.150, seg_len=0.65, joint=0.006, mat_index=0)
    add_box_bm(bm_bed, (bx0 + cw, by0 + cw, 0.000), (bx1 - cw, by1 - cw, 0.112), mat_index=1)

    # Segmented granite tree pits + cast-iron slotted grates for West alley framing trees
    for px, py in [(-9.55, 4.90), (-9.55, -5.50)]:
        _add_segmented_curb_x(bm_bed, px - 0.68, px + 0.68, py - 0.68, py - 0.56, -0.001, 0.110, seg_len=0.68, joint=0.006, mat_index=0)
        _add_segmented_curb_x(bm_bed, px - 0.68, px + 0.68, py + 0.56, py + 0.68, -0.001, 0.110, seg_len=0.68, joint=0.006, mat_index=0)
        _add_segmented_curb_y(bm_bed, px - 0.68, px - 0.56, py - 0.56, py + 0.56, -0.001, 0.110, seg_len=0.56, joint=0.006, mat_index=0)
        _add_segmented_curb_y(bm_bed, px + 0.56, px + 0.68, py - 0.56, py + 0.56, -0.001, 0.110, seg_len=0.56, joint=0.006, mat_index=0)
        add_box_bm(bm_bed, (px - 0.56, py - 0.56, 0.000), (px + 0.56, py + 0.56, 0.088), mat_index=1)
        # Cast-iron slatted tree root grate surrounding trunk
        for side_s in (-1, 1):
            for bi in range(4):
                off = 0.24 + bi * 0.08
                add_box_bm(bm_bed, (px - 0.52, py + side_s * off - 0.018, 0.090), (px + 0.52, py + side_s * off + 0.018, 0.106), mat_index=2)

    create_mesh_object(
        "Step8_Street_DryCleanerPlanterBed",
        bm_bed,
        [pal["curb_granite"], pal["soil_bed"], pal["drain_cast_iron"]],
        col,
        uv_scale=0.8,
    )
    all_names.append("Step8_Street_DryCleanerPlanterBed")

    # --- 3B. Left Two Main Street Trees (STRICT Y >= 5.52 m, X_min >= 2.28 m on Tree_2 -> 283 & クリーニング clear!) ---
    t1_tr, t1_cn = _build_zelkova_tree_v42(
        "Step8_Tree_NorthLeft_01",
        base_xy=(10.25, 6.45),
        height=8.85,
        canopy_r=2.10,
        lean_xy=(-0.12, 0.18),
        seed=28301,
        pal=pal,
        col=col,
        clamp_y_min=5.520,
        min_leaf_z=3.00,
    )
    t2_tr, t2_cn = _build_zelkova_tree_v42(
        "Step8_Tree_NorthLeft_02",
        base_xy=(4.95, 6.45),
        height=7.80,
        canopy_r=1.80,
        lean_xy=(-0.14, 0.14),
        seed=28302,
        pal=pal,
        col=col,
        clamp_y_min=5.520,
        clamp_x_min=2.280,
        min_leaf_z=2.75,
    )
    tree_names.extend([t1_tr.name, t1_cn.name, t2_tr.name, t2_cn.name])
    all_names.extend([t1_tr.name, t1_cn.name, t2_tr.name, t2_cn.name])

    # --- 3C. Right-side West Alley Framing Trees (STRICT X <= -6.20 m) ---
    tr1_tr, tr1_cn = _build_zelkova_tree_v42(
        "Step8_Tree_WestAlley_R1",
        base_xy=(-9.55, 4.90),
        height=8.60,
        canopy_r=2.00,
        lean_xy=(0.25, -0.10),
        seed=28303,
        pal=pal,
        col=col,
        clamp_x_max=-6.200,
        min_leaf_z=2.95,
    )
    tr2_tr, tr2_cn = _build_zelkova_tree_v42(
        "Step8_Tree_WestAlley_R2",
        base_xy=(-9.55, -5.50),
        height=7.90,
        canopy_r=1.75,
        lean_xy=(0.20, 0.05),
        seed=28304,
        pal=pal,
        col=col,
        clamp_x_max=-6.200,
        min_leaf_z=2.85,
    )
    tree_names.extend([tr1_tr.name, tr1_cn.name, tr2_tr.name, tr2_cn.name])
    all_names.extend([tr1_tr.name, tr1_cn.name, tr2_tr.name, tr2_cn.name])

    # --- 3D. Continuous Low Green Broadleaf Shrubs in Front of Dry Cleaner (NO BENCH!) ---
    bm_sh = bmesh.new()
    uv0 = bm_sh.loops.layers.uv.new("UVMap")
    rng_s = random.Random(28305)
    shrub_centers = [
        (4.88, 6.45, 0.72, 0.60),
        (5.52, 6.45, 0.78, 0.62),
        (6.18, 6.45, 0.66, 0.58),
        (6.85, 6.45, 0.56, 0.56),
        (7.52, 6.45, 0.58, 0.56),
        (8.18, 6.45, 0.66, 0.58),
        (8.85, 6.45, 0.74, 0.62),
        (9.55, 6.45, 0.80, 0.64),
        (10.25, 6.45, 0.84, 0.64),
        (10.92, 6.45, 0.72, 0.58),
        (11.34, 6.45, 0.54, 0.50),
    ]
    for sx, sy, sh, sr in shrub_centers:
        for z_frac, m_idx, cnt in [(0.26, 2, 4), (0.56, 1, 5), (0.86, 0, 5)]:
            for _ in range(cnt):
                pt = Vector((
                    sx + rng_s.uniform(-sr * 0.64, sr * 0.64),
                    sy + rng_s.uniform(-0.46, 0.46),
                    0.12 + sh * z_frac + rng_s.uniform(-0.08, 0.10),
                ))
                sz_c = rng_s.uniform(0.36, 0.52)
                _add_crossed_foliage_cluster(
                    bm_sh, uv0, pt,
                    size_xy=sz_c, size_z=sz_c * 0.76,
                    uv_rect=LEAF_ATLAS_REGIONS[rng_s.randrange(len(LEAF_ATLAS_REGIONS))],
                    rng=rng_s, mat_index=m_idx,
                    clamp_y_min=5.68, clamp_z_min=0.10,
                )

    sh_obj = create_mesh_object(
        "Step8_Street_DryCleanerLowShrubs",
        bm_sh,
        [pal["shrub_leaf_top"], pal["shrub_leaf_mid"], pal["shrub_leaf_bot"]],
        col,
        preserve_uv0=True,
    )
    sh_obj["category"] = "step8_shrub"
    all_names.append(sh_obj.name)
    return all_names, tree_names


# =============================================================================
# 4. GROUNDED UTILITY POLES, OVERHEAD BLACK POWER LINES & JAPANESE STREET LAMPS
# =============================================================================
def build_utility_poles_and_wires_v42(
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[str]:
    """Build grounded Japanese concrete utility poles (with bolted concrete/iron base collars!),
    catenary overhead black cables, and 2 sleek Japanese curved-arm LED street lamps!
    """
    bm_pole = bmesh.new()
    # 0=pole_concrete, 1=pole_steel, 2=insulator_white, 3=cable_black, 4=lamp_pole_grey, 5=vend_backlight

    poles = [
        ("NE_Main",     13.15,   6.95, 10.60,   0.0, True),
        ("W_Alley_N",  -10.10,   6.70,  8.15,  90.0, False),
        ("W_Alley_M",  -10.10, -12.40,  8.15,  90.0, True),
        ("W_Alley_S",  -10.10, -24.00,  8.15,  90.0, False),
        ("N_Opp_W",      1.80,  15.35, 10.60,   0.0, True),
        ("N_Opp_E",     16.80,  15.35, 10.60,   0.0, False),
        ("E_St_S",      18.65,  -9.50, 10.50,  90.0, True),
    ]
    pole_map: dict[str, tuple[float, float, float, float]] = {}

    for p_id, px, py, ph, rot_deg, has_tx in poles:
        pole_map[p_id] = (px, py, ph, rot_deg)
        # Grounded chamfered concrete & iron base collar skirt!
        add_cyl_bm(bm_pole, (px, py, -0.02), (px, py, 0.14), 0.245, 0.215, seg=14, mat_index=0)
        add_cyl_bm(bm_pole, (px, py, 0.14), (px, py, 0.34), 0.195, 0.175, seg=14, mat_index=1)
        # Tapered concrete shaft
        add_cyl_bm(bm_pole, (px, py, 0.34), (px, py, ph), 0.165, 0.095, seg=12, mat_index=0)
        rad = math.radians(rot_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        for az in (ph - 0.55, ph - 1.35):
            p_a = Vector((px - ca * 0.92, py - sa * 0.92, az))
            p_b = Vector((px + ca * 0.92, py + sa * 0.92, az))
            add_cyl_bm(bm_pole, tuple(p_a), tuple(p_b), 0.028, 0.028, seg=6, mat_index=1)
            add_cyl_bm(bm_pole, (px, py, az - 0.42), (px - ca * 0.52, py - sa * 0.52, az), 0.014, 0.014, seg=6, mat_index=1)
            add_cyl_bm(bm_pole, (px, py, az - 0.42), (px + ca * 0.52, py + sa * 0.52, az), 0.014, 0.014, seg=6, mat_index=1)
            for off in (-0.75, 0.0, 0.75):
                ix, iy = px + ca * off, py + sa * off
                add_cyl_bm(bm_pole, (ix, iy, az + 0.02), (ix, iy, az + 0.14), 0.032, 0.024, seg=8, mat_index=2)
        if has_tx:
            tx = px + sa * 0.34
            ty = py - ca * 0.34
            add_cyl_bm(bm_pole, (tx, ty, ph - 2.65), (tx, ty, ph - 1.90), 0.21, 0.21, seg=12, mat_index=1)
            add_cyl_bm(bm_pole, (px, py, ph - 2.30), (tx, ty, ph - 2.30), 0.024, 0.024, seg=6, mat_index=1)

    wire_runs = [
        ("W_Alley_N", "W_Alley_M", 0.30),
        ("W_Alley_M", "W_Alley_S", 0.28),
        ("N_Opp_W", "N_Opp_E", 0.36),
        ("W_Alley_N", "N_Opp_W", 0.30),
        ("NE_Main", "N_Opp_E", 0.24),
        ("NE_Main", "E_St_S", 0.34),
        ("N_Opp_E", "E_St_S", 0.38),
    ]
    for id_a, id_b, sag in wire_runs:
        ax, ay, ah, arot = pole_map[id_a]
        bx, by, bh, brot = pole_map[id_b]
        ca_a, sa_a = math.cos(math.radians(arot)), math.sin(math.radians(arot))
        ca_b, sa_b = math.cos(math.radians(brot)), math.sin(math.radians(brot))
        for dz, offs in [(-0.42, (-0.70, 0.0, 0.70)), (-1.22, (-0.50, 0.50))]:
            for o in offs:
                p0 = (ax + ca_a * o, ay + sa_a * o, ah + dz)
                p1 = (bx + ca_b * o, by + sa_b * o, bh + dz)
                _add_catenary_cable_bm(bm_pole, p0, p1, sag=sag, radius=0.010, n_seg=10, mat_index=3)

    # --- 2 Grounded Japanese Street Lamps (路灯) with Stepped Cast-Iron Base Collars & Curved Arms ---
    # 1. NE Street Corner Lamp (12.25, 6.95, arm pointing North over main road)
    # 2. East Sidewalk Mid Lamp (13.15, -13.20, arm pointing East over East side street)
    for lx, ly, arm_dx, arm_dy in [(12.25, 6.95, 0.0, 1.35), (13.15, -13.20, 1.25, 0.0)]:
        # Grounded square concrete pad + stepped octagonal cast-iron base skirt + tapered steel pole (H=6.40 m)
        add_box_bm(bm_pole, (lx - 0.19, ly - 0.19, -0.002), (lx + 0.19, ly + 0.19, 0.075), bevel_r=0.010, mat_index=0)
        add_cyl_bm(bm_pole, (lx, ly, 0.075), (lx, ly, 0.42), 0.115, 0.095, seg=8, mat_index=1)
        add_cyl_bm(bm_pole, (lx, ly, 0.42), (lx, ly, 6.15), 0.072, 0.048, seg=8, mat_index=4)
        # Smooth curved outreach arm
        p_arm = [
            Vector((lx, ly, 6.15)),
            Vector((lx + arm_dx * 0.25, ly + arm_dy * 0.25, 6.52)),
            Vector((lx + arm_dx * 0.65, ly + arm_dy * 0.65, 6.72)),
            Vector((lx + arm_dx, ly + arm_dy, 6.78)),
        ]
        for k in range(len(p_arm) - 1):
            add_cyl_bm(bm_pole, tuple(p_arm[k]), tuple(p_arm[k + 1]), 0.040, 0.032, seg=8, mat_index=4)
        # Sleek LED cobra-head lamp housing + underside diffuser lens
        hx, hy, hz = p_arm[-1].x, p_arm[-1].y, p_arm[-1].z
        if abs(arm_dy) > abs(arm_dx):
            add_box_bm(bm_pole, (hx - 0.13, hy - 0.06, hz - 0.04), (hx + 0.13, hy + 0.46, hz + 0.05), bevel_r=0.018, mat_index=4)
            add_box_bm(bm_pole, (hx - 0.09, hy + 0.04, hz - 0.052), (hx + 0.09, hy + 0.38, hz - 0.038), mat_index=5)
        else:
            add_box_bm(bm_pole, (hx - 0.06, hy - 0.13, hz - 0.04), (hx + 0.46, hy + 0.13, hz + 0.05), bevel_r=0.018, mat_index=4)
            add_box_bm(bm_pole, (hx + 0.04, hy - 0.09, hz - 0.052), (hx + 0.38, hy + 0.09, hz - 0.038), mat_index=5)

    create_mesh_object(
        "Step8_Street_UtilityPolesAndWires",
        bm_pole,
        [
            pal["pole_concrete"], pal["pole_steel"], pal["insulator_white"],
            pal["cable_black"], pal["lamp_pole_grey"], pal["vend_backlight"],
        ],
        col,
        uv_scale=0.5,
    )
    return ["Step8_Street_UtilityPolesAndWires"]
