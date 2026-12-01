"""P2.2 (`ext_283`) v40 Main Building Structural Shell & True Openings (Step 3 · Gate 1-A).

Authority:
  - D:/283_World/docs/step0/ext283_r6_dimension_reset_handover.md (§2 & §5 frozen Direction 2)
  - D:/283_World/docs/step0/v40_refs/ext283_whitebox_v40.html

Scope of Step 3 (Gate 1-A) — STRICTLY STRUCTURAL SHELL ONLY:
  - Main rigid structural envelope: 14.913 m (E-W) x 17.264 m (N-S) x 9.260 m (H), ZERO stretch.
  - 3F North cantilevered loft (+1.350 m to Y0_3F = +5.194 m, grey spandrel band Z = 5.94..6.38 m,
    sloped top closure strictly tucked under Step 4 terracotta roof soffit).
  - 1F thickened North corridor (40 cm + 90 cm + 40 cm = 1.70 m) with true 4.50 m deep recessed
    dark corridor cavity and two bluestone entry steps.
  - 1F SW 1.20 m recessed porch under Bay 3 (X_W = -3.053 -> -1.853 m, Y in [-13.420, -9.756] m)
    with standalone 50x50 cm SW corner pier and true 2.40 m deep 283 entrance vestibule cavity.
  - All 4 facades punched with v40 curated true openings recessed 10.0 cm inward (no flat decals).
  - Strict zero-overlap coexistence (Dual BVH = 0) with all 5 indoor references:
    0010 (official read-only), P2.1 (sealed 2F meeting room), 0551 (stairwell),
    store_1f (sealed 1F warehouse), store_3f (sealed 3F warehouse).
  - EXCLUDES Step 4+ items: terracotta roof tiles/eaves, red-wood balconies, 2F west inverted-E
    frame, 4 sconces, drainage pipes, AC/dish, awnings/signs, textures/materials, foliage.
"""

from __future__ import annotations

import bmesh
import bpy

from .coords import C
from .mesh_utils import (
    add_box,
    add_prism_x,
    add_punched_wall_x,
    add_punched_wall_y,
    create_mesh_object,
)


# Small architectural clearances (2-5 mm) to guarantee 0.0 mm self-overlap and 0 BVH vs sealed rooms.
EPS = 0.002
RECESS_D = 0.100       # Standard 10.0 cm true window opening reveal depth
BACKPLATE_T = 0.018    # 1.8 cm clay recess backplate placed at 10.0 cm reveal depth


def _add_recessed_wall_y(
    prefix: str,
    y_in: float,
    y_out: float,
    x0: float,
    x1: float,
    z0: float,
    z1: float,
    openings: list[tuple[float, float, float, float]],
    mat_wall: bpy.types.Material,
    mat_recess: bpy.types.Material,
    col: bpy.types.Collection,
    facing_north: bool = True,
    add_backplates: bool = True,
    recess_depth: float = RECESS_D,
    skip_backplate_indices: set[int] | None = None,
) -> list[bpy.types.Object]:
    """Punch a solid N/S wall around openings and optionally place 10 cm recessed clay backplates."""
    objs = add_punched_wall_y(
        prefix, y_in, y_out, x0, x1, z0, z1, openings, mat_wall, col, uv_scale=0.25
    )
    if not add_backplates:
        return objs

    skip = skip_backplate_indices or set()
    ops = sorted(openings, key=lambda o: o[0])
    wall_t = abs(y_out - y_in)
    rd = min(recess_depth, max(0.010, wall_t - BACKPLATE_T - 0.004))

    for idx, (ox0, ox1, oz0, oz1) in enumerate(ops):
        if idx in skip:
            continue
        ox0c, ox1c = max(x0, ox0), min(x1, ox1)
        oz0c, oz1c = max(z0, oz0), min(z1, oz1)
        if ox1c - ox0c < 0.02 or oz1c - oz0c < 0.02:
            continue
        if facing_north:
            bp_y1 = y_out - rd
            bp_y0 = bp_y1 - BACKPLATE_T
        else:
            bp_y0 = y_in + rd
            bp_y1 = bp_y0 + BACKPLATE_T
        objs.append(
            add_box(
                f"{prefix}_RecessBack_{idx}",
                (ox0c + EPS, bp_y0, oz0c + EPS),
                (ox1c - EPS, bp_y1, oz1c - EPS),
                mat_recess,
                col,
                uv_scale=0.5,
            )
        )
    return objs


def _add_recessed_wall_x(
    prefix: str,
    x_in: float,
    x_out: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
    openings: list[tuple[float, float, float, float]],
    mat_wall: bpy.types.Material,
    mat_recess: bpy.types.Material,
    col: bpy.types.Collection,
    facing_east: bool = True,
    add_backplates: bool = True,
    recess_depth: float = RECESS_D,
    skip_backplate_indices: set[int] | None = None,
) -> list[bpy.types.Object]:
    """Punch a solid E/W wall around openings and optionally place 10 cm recessed clay backplates."""
    xa, xb = min(x_in, x_out), max(x_in, x_out)
    objs = add_punched_wall_x(
        prefix, xa, xb, y0, y1, z0, z1, openings, mat_wall, col, uv_scale=0.25
    )
    if not add_backplates:
        return objs

    skip = skip_backplate_indices or set()
    ops = sorted(openings, key=lambda o: o[0])
    wall_t = xb - xa
    rd = min(recess_depth, max(0.010, wall_t - BACKPLATE_T - 0.004))

    for idx, (oy0, oy1, oz0, oz1) in enumerate(ops):
        if idx in skip:
            continue
        oy0c, oy1c = max(y0, oy0), min(y1, oy1)
        oz0c, oz1c = max(z0, oz0), min(z1, oz1)
        if oy1c - oy0c < 0.02 or oz1c - oz0c < 0.02:
            continue
        if facing_east:
            bp_x1 = xb - rd
            bp_x0 = bp_x1 - BACKPLATE_T
        else:
            bp_x0 = xa + rd
            bp_x1 = bp_x0 + BACKPLATE_T
        objs.append(
            add_box(
                f"{prefix}_RecessBack_{idx}",
                (bp_x0, oy0c + EPS, oz0c + EPS),
                (bp_x1, oy1c - EPS, oz1c - EPS),
                mat_recess,
                col,
                uv_scale=0.5,
            )
        )
    return objs


def _add_opening_jamb_collar_x(
    prefix: str,
    x_deep: float,
    x_outer: float,
    oy0: float,
    oy1: float,
    oz0: float,
    oz1: float,
    jamb_t: float,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """Add 4-sided reveal return liner inside a sealed room's exterior wall recess (zero clash with room frame)."""
    xa, xb = min(x_deep, x_outer), max(x_deep, x_outer)
    if xb - xa < 0.004:
        return []
    return [
        add_box(f"{prefix}_JambBot", (xa, oy0, oz0), (xb, oy1, oz0 + jamb_t), mat, col),
        add_box(f"{prefix}_JambTop", (xa, oy0, oz1 - jamb_t), (xb, oy1, oz1), mat, col),
        add_box(f"{prefix}_JambS", (xa, oy0, oz0 + jamb_t + EPS), (xb, oy0 + jamb_t, oz1 - jamb_t - EPS), mat, col),
        add_box(f"{prefix}_JambN", (xa, oy1 - jamb_t, oz0 + jamb_t + EPS), (xb, oy1, oz1 - jamb_t - EPS), mat, col),
    ]


def _add_opening_jamb_collar_y(
    prefix: str,
    y_deep: float,
    y_outer: float,
    ox0: float,
    ox1: float,
    oz0: float,
    oz1: float,
    jamb_t: float,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """Add 4-sided reveal return liner inside a sealed room's N/S exterior wall recess."""
    ya, yb = min(y_deep, y_outer), max(y_deep, y_outer)
    if yb - ya < 0.004:
        return []
    return [
        add_box(f"{prefix}_JambBot", (ox0, ya, oz0), (ox1, yb, oz0 + jamb_t), mat, col),
        add_box(f"{prefix}_JambTop", (ox0, ya, oz1 - jamb_t), (ox1, yb, oz1), mat, col),
        add_box(f"{prefix}_JambW", (ox0, ya, oz0 + jamb_t + EPS), (ox0 + jamb_t, yb, oz1 - jamb_t - EPS), mat, col),
        add_box(f"{prefix}_JambE", (ox1 - jamb_t, ya, oz0 + jamb_t + EPS), (ox1, yb, oz1 - jamb_t - EPS), mat, col),
    ]


def build_v40_shell_gate1a(
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> dict:
    """Build v40 Step 3 (Gate 1-A) structural shell + true 10 cm openings with Dual BVH = 0."""
    mat_wall = pal["clay_wall"]
    mat_trim = pal["clay_trim"]
    mat_recess = pal["clay_recess"]
    mat_slab = pal["clay_slab"]
    mat_step = pal["clay_step"]

    # =========================================================================
    # 0. STRICT NON-OVERLAPPING COORDINATE PARTITIONS
    # =========================================================================
    # Outer envelope (frozen v40):
    #   X in [-3.053, +11.860] (14.913 m)
    #   Y in [-13.420, +3.844] (17.264 m), 3F loft to Y0_3F = +5.194 (+1.350 m)
    #   Z in [0.000, +9.260]   (9.260 m)
    #
    # 0010 true inner faces (measured): X_min=-2.8725, Y_max=+3.6645, Y_min=-13.2391, Z[3.0154, 5.9179]
    # Keep >= 4.5 mm clearance from 0010 inner faces while preserving exact outer faces!
    x_w_in_2f = -2.877     # 4.5 mm clear of 0010 X_min=-2.8725 (wall thickness 17.6 cm)
    y_n_in_2f = 3.669      # 4.5 mm clear of 0010 Y_max=+3.6645 (wall thickness 17.5 cm)
    y_s_in_2f = -13.245    # 5.9 mm clear of 0010 Y_min=-13.2391 (wall thickness 17.5 cm)

    # Sealed room outer-wall zones (exact measured Shell_Static bounds):
    #   P2.1:     X[4.760, 11.860]  Y[-4.860, +3.844]  Z[3.050, 6.070]
    #   store_1f: X[6.320, 11.840]  Y[-11.620, -7.740] Z[-0.010, 2.750]
    #   store_3f: X[7.140, 11.860]  Y[-13.420, -7.840] Z[6.060, 9.000]
    #             (East wall Y[-13.238,-8.022] Z[6.202,8.858]; South wall X[7.322,11.678] Z[6.202,8.858])
    #   0551:     X[6.480, 11.676]  Y[-7.900, -4.680]  Z[0.050, 9.200] (shaft clear inside X_E_IN=11.680)

    # =========================================================================
    # 1. NORTH FACADE (Y_N = +3.844 m, full width X in [-3.053, +11.860])
    # =========================================================================
    # 1A. 1F North Wall (Z in [0.000, 2.850]):
    #   Pet Shop opening X[-2.525, 2.506] Z[0.050, 2.650]
    #   Corridor clear opening X[2.907, 3.807] Z[0.050, 2.600] (flanked by 40+40 cm piers!)
    #   Dry Cleaner unified opening X[4.460, 11.040] Z[0.050, 2.650] (East corner pier 55 cm)
    _add_recessed_wall_y(
        "Shell_1F_North",
        C.Y_N_IN,
        C.Y_N,
        C.X_W,
        C.X_E,
        0.000,
        C.LINTEL_1F,
        openings=[
            (C.PET_X0, C.PET_X1, C.PET_Z0, C.PET_Z1),
            (C.CORR1F_CLEAR_X[0], C.CORR1F_CLEAR_X[1], C.F1_FLOOR, 2.600),
            (C.CLEAN_X0, C.CLEAN_X1, C.CLEAN_WIN_Z0, C.CLEAN_WIN_Z1),
        ],
        mat_wall=mat_wall,
        mat_recess=mat_recess,
        col=col,
        facing_north=True,
        add_backplates=True,
        recess_depth=RECESS_D,
        skip_backplate_indices={1},  # Corridor index 1 is TRUE 4.50 m deep walk-in dark corridor!
    )

    # 1F Thickened Corridor Flanking Piers (+4 cm subtle architectural relief matching v40 40+90+40 cm)
    add_box(
        "Shell_1F_CorrPier_W",
        (C.CORR1F_W_PIER_X[0], C.Y_N + EPS, 0.000),
        (C.CORR1F_W_PIER_X[1], C.Y_N + 0.045, C.LINTEL_1F),
        mat_trim,
        col,
    )
    add_box(
        "Shell_1F_CorrPier_E",
        (C.CORR1F_E_PIER_X[0], C.Y_N + EPS, 0.000),
        (C.CORR1F_E_PIER_X[1], C.Y_N + 0.045, C.LINTEL_1F),
        mat_trim,
        col,
    )

    # 1F True Deep Recessed Dark Corridor (X[2.907, 3.807], Y[-0.656, 3.662], depth 4.50 m from facade!)
    corr_y_back = C.Y_N - 4.500  # -0.656 m
    corr_w_t = 0.140
    # West & East corridor inner walls (strictly clear of North wall Y_N_IN and 2F slab Z=2.850)
    add_box(
        "Shell_1F_CorrWall_W",
        (C.CORR1F_CLEAR_X[0] - corr_w_t, corr_y_back, C.F1_FLOOR + EPS),
        (C.CORR1F_CLEAR_X[0] - EPS, C.Y_N_IN - EPS, 2.740),
        mat_recess,
        col,
    )
    add_box(
        "Shell_1F_CorrWall_E",
        (C.CORR1F_CLEAR_X[1] + EPS, corr_y_back, C.F1_FLOOR + EPS),
        (C.CORR1F_CLEAR_X[1] + corr_w_t, C.Y_N_IN - EPS, 2.740),
        mat_recess,
        col,
    )
    # Corridor ceiling soffit & rear security door bulkhead wall
    add_box(
        "Shell_1F_CorrCeil",
        (C.CORR1F_CLEAR_X[0], corr_y_back, 2.602),
        (C.CORR1F_CLEAR_X[1], C.Y_N_IN - EPS, 2.740),
        mat_recess,
        col,
    )
    add_box(
        "Shell_1F_CorrBackBulkhead",
        (C.CORR1F_CLEAR_X[0] - corr_w_t, corr_y_back - 0.120, C.F1_FLOOR + EPS),
        (C.CORR1F_CLEAR_X[1] + corr_w_t, corr_y_back - EPS, 2.740),
        mat_recess,
        col,
    )
    # Bluestone Entry Steps inside 1F Corridor (2 crisp architectural steps climbing into corridor)
    add_box(
        "Shell_1F_CorrStep_1",
        (C.CORR1F_CLEAR_X[0] + EPS, C.Y_N_IN - 0.360, C.F1_FLOOR + EPS),
        (C.CORR1F_CLEAR_X[1] - EPS, C.Y_N - EPS, C.F1_FLOOR + 0.085),
        mat_step,
        col,
    )
    add_box(
        "Shell_1F_CorrStep_2",
        (C.CORR1F_CLEAR_X[0] + EPS, corr_y_back + EPS, C.F1_FLOOR + EPS),
        (C.CORR1F_CLEAR_X[1] - EPS, C.Y_N_IN - 0.364, C.F1_FLOOR + 0.170),
        mat_step,
        col,
    )

    # 1B. 2F North Wall (Z in [2.852, 5.938]):
    #   West/Center solid 17.5 cm wall (X in [-3.053, 6.356], strictly clear of P2.1 X_min=6.360 & 0010 Y_max=3.6645)
    #   Openings: 283 window X[-1.947, 2.154] Z[4.224, 5.541] + Tree-back frosted window X[3.550, 5.950] Z[4.250, 5.550]
    _add_recessed_wall_y(
        "Shell_2F_North_Main",
        y_n_in_2f,
        C.Y_N,
        C.X_W,
        6.356,
        C.LINTEL_1F + EPS,
        C.SOFFIT_3F - EPS,
        openings=[
            (C.WIN283_X0, C.WIN283_X1, C.WIN283_Z0, C.WIN283_Z1),
            (C.WIN2F_TREE_X0, C.WIN2F_TREE_X1, C.WIN2F_TREE_Z0, C.WIN2F_TREE_Z1),
        ],
        mat_wall=mat_wall,
        mat_recess=mat_recess,
        col=col,
        facing_north=True,
        add_backplates=True,
        recess_depth=RECESS_D,
    )
    #   East P2.1 zone (X in [6.360, 11.860]):
    #     Below P2.1 floor (Z in [2.852, 3.046]): full 18 cm spandrel beam
    add_box(
        "Shell_2F_North_P21UnderSpandrel",
        (6.360, y_n_in_2f, C.LINTEL_1F + EPS),
        (C.X_E, C.Y_N, C.P21_Z0 - 0.004),
        mat_wall,
        col,
    )
    #     P2.1 wall span (Z in [3.050, 6.070]): 8 mm exterior stucco skin (+3 mm clear of P2.1 Y_max=3.844)
    #     Punched cleanly for P2.1 North window X[7.150, 10.750] Z[4.302, 5.580] (0 clash with P2.1 frame!)
    _add_recessed_wall_y(
        "Shell_2F_North_P21Skin",
        C.Y_N + 0.003,
        C.Y_N + 0.011,
        6.360,
        C.X_E,
        C.P21_Z0,
        C.P21_Z1,
        openings=[(C.MEET_WIN1_X0, C.MEET_WIN1_X1, C.MEET_WIN_Z0, C.MEET_WIN_Z1)],
        mat_wall=mat_wall,
        mat_recess=mat_recess,
        col=col,
        facing_north=False,
        add_backplates=False,
    )
    #     Clay recess backplate tucked strictly inside P2.1 Win1 glass pocket (6 mm clear of glass Y=3.822 & frame!)
    add_box(
        "Shell_2F_North_P21Win_RecessBack",
        (7.190, 3.828, 4.340),
        (10.710, 3.836, 5.540),
        mat_recess,
        col,
    )

    # 1C. 3F North Wall:
    #   NW corner solid wall (X in [-3.053, -0.757], flush at Y_N = +3.844, Z in [5.942, 9.260]): SOLID (no window!)
    add_box(
        "Shell_3F_North_NWSolid",
        (C.X_W, C.Y_N_IN, C.SOFFIT_3F + EPS),
        (C.LOFT3F_X0 - EPS, C.Y_N, C.H_TOP),
        mat_wall,
        col,
    )
    #   3F Cantilevered Loft Bottom Grey Spandrel Slab (X in [-0.757, 11.860], Y in [3.844, 5.194], Z in [5.940, 6.380])
    #   Split cleanly around P2.1 ceiling (Z<=6.070, Y<=3.855):
    #     - West of P2.1 (X[-0.757, 6.356]): full Y[3.844, 5.194], Z[5.942, 6.380]
    add_box(
        "Shell_3F_LoftSpandrel_W",
        (C.LOFT3F_X0, C.Y_N + EPS, C.SOFFIT_3F + EPS),
        (6.356, C.Y0_3F, C.BELT_3F_Z1),
        mat_trim,
        col,
    )
    #     - Over P2.1 lower band (X[6.360, 11.860], Z[5.942, 6.072]): starts at Y=3.857 (+3mm clear of P2.1 skin)
    add_box(
        "Shell_3F_LoftSpandrel_E_Low",
        (6.360, C.Y_N + 0.015, C.SOFFIT_3F + EPS),
        (C.X_E, C.Y0_3F, C.P21_Z1 + EPS),
        mat_trim,
        col,
    )
    #     - Over P2.1 upper band (X[6.360, 11.860], Z[6.076, 6.380]): spans Y[3.664, 5.194] to seal East corner seam!
    add_box(
        "Shell_3F_LoftSpandrel_E_High",
        (6.360, C.Y_N_IN, C.P21_Z1 + 0.006),
        (C.X_E, C.Y0_3F, C.BELT_3F_Z1),
        mat_trim,
        col,
    )
    #   3F Cantilevered Loft North Wall (Y in [4.564, 4.744], X in [-0.757, 11.860], Z in [6.382, 9.095])
    #   Openings: 3F NW Unified Strip 6.30 m (X[-0.450, 5.850]) + 3F President's Office 3.60 m (X[7.100, 10.700])
    #   Height Z in [7.000, 8.317] matches 283 window exact height (1.317 m)!
    z_loft_n_top = 9.020  # Strictly below Shell_3F_LoftRoofSlope underside (9.024) & Step 4 36-deg roof soffit (9.120)
    _add_recessed_wall_y(
        "Shell_3F_LoftNorth",
        C.Y0_3F - C.WALL,
        C.Y0_3F,
        C.LOFT3F_X0,
        C.X_E,
        C.BELT_3F_Z1 + EPS,
        z_loft_n_top,
        openings=[
            (C.WIN3F_MAIN_X0, C.WIN3F_MAIN_X1, C.WIN3F_Z0, C.WIN3F_Z1),
            (C.WIN3F_PRES_X0, C.WIN3F_PRES_X1, C.WIN3F_Z0, C.WIN3F_Z1),
        ],
        mat_wall=mat_wall,
        mat_recess=mat_recess,
        col=col,
        facing_north=True,
        add_backplates=True,
        recess_depth=RECESS_D,
    )
    #   3F Loft Structural Top Closure Slab (v41 gentle 36-deg roof: minimal cut into loft!):
    #     Flat section:  Y in [3.664, 4.460], Z in [9.082, 9.260] (seals seamlessly to main flat roof deck!)
    #     Sloped section: underside >= 9.024 (> z_loft_n_top 9.020 -> ZERO overlap!), top (4.462, 9.260) -> (4.744, 9.105)
    add_box(
        "Shell_3F_LoftRoofFlat",
        (C.LOFT3F_X0, C.Y_N_IN, C.H_TOP - 0.178),
        (C.X_E, C.Y_ROOF_TOP, C.H_TOP),
        mat_slab,
        col,
    )
    add_prism_x(
        "Shell_3F_LoftRoofSlope",
        C.LOFT3F_X0,
        C.X_E,
        [
            (C.Y_ROOF_TOP + EPS, C.H_TOP - 0.178),
            (C.Y0_3F - C.WALL, 9.024),
            (C.Y0_3F, 9.024),
            (C.Y0_3F, 9.105),
            (C.Y_ROOF_TOP + EPS, C.H_TOP),
        ],
        mat_slab,
        col,
        uv_scale=0.25,
    )
    #   3F Loft West & East Cheek Walls:
    loft_cheek_w_yz = [
        (C.Y_N + EPS, C.BELT_3F_Z1 + EPS),
        (C.Y0_3F - C.WALL - EPS, C.BELT_3F_Z1 + EPS),
        (C.Y0_3F - C.WALL - EPS, 9.012),
        (C.Y_ROOF_TOP, 9.074),
        (C.Y_N + EPS, 9.074),
    ]
    loft_cheek_e_yz = [
        (C.Y_N_IN, C.BELT_3F_Z1 + EPS),
        (C.Y0_3F - C.WALL - EPS, C.BELT_3F_Z1 + EPS),
        (C.Y0_3F - C.WALL - EPS, 9.012),
        (C.Y_ROOF_TOP, 9.074),
        (C.Y_N_IN, 9.074),
    ]
    add_prism_x("Shell_3F_LoftCheek_W", C.LOFT3F_X0, C.LOFT3F_X0 + C.WALL, loft_cheek_w_yz, mat_wall, col, uv_scale=0.25)
    add_prism_x("Shell_3F_LoftCheek_E", C.X_E_IN, C.X_E, loft_cheek_e_yz, mat_wall, col, uv_scale=0.25)
    #   West-side closing pier between LoftSpandrel_W and NW corner at Y in [3.664, 3.844] (X[-0.757, 6.356] is open interior above 2F)
    #   Small East corner transition block below spandrel (Z in [6.074, 6.380] already covered by LoftSpandrel_E_High!)

    # =========================================================================
    # 2. WEST FACADE (X_W = -3.053 m, Y in [-13.238, +3.662] between N/S walls)
    # =========================================================================
    # 2A. 1F West Wall — Bays 1 & 2 (Y in [-9.756, +3.662], at X_W = -3.053..X_W_IN = -2.873):
    #   Pet Shop west return window: Y[-0.306, 3.494] Z[0.050, 2.650]
    #   Kutsuya compact Showa kiosk: Y[-3.256, -0.656] Z[0.900, 2.350]
    #   Hon bookstore showcase:      Y[-9.206, -3.806] Z[0.050, 2.500]
    y_porch_n = C.PIER_MID2_Y[0]  # -9.756 m (exact v40 1F SW recess start!)
    _add_recessed_wall_x(
        "Shell_1F_West_Bays12",
        C.X_W,
        C.X_W_IN,
        y_porch_n,
        C.Y_N_IN - EPS,
        0.000,
        C.LINTEL_1F,
        openings=[
            (C.Y_HON_END + 0.250, C.Y_KUTSU_END - 0.250, 0.050, 2.500),       # Hon: [-9.206, -3.806]
            (C.Y_KUTSU_END + 0.300, C.Y_KUTSU_END + 2.900, 0.900, 2.350),     # Kutsu: [-3.256, -0.656]
            (C.Y_KUTSU_END + 3.250, C.Y_N - 0.350, 0.050, 2.650),             # Pet west: [-0.306, +3.494]
        ],
        mat_wall=mat_wall,
        mat_recess=mat_recess,
        col=col,
        facing_east=False,
        add_backplates=True,
        recess_depth=RECESS_D,
    )

    # 2B. 1F SW 1.20 m Recessed 283 Entrance Porch (Bay 3: Y in [-13.420, -9.756], X_W -> -1.853 m!)
    #   North return wall of recess (Y in [-9.756, -9.576], X in [-2.871, -1.853])
    add_box(
        "Shell_1F_SWPorch_ReturnN",
        (C.X_W_IN + EPS, y_porch_n, 0.000),
        (C.ENTRY283_RECESS_X, y_porch_n + C.WALL, C.LINTEL_1F),
        mat_wall,
        col,
    )
    #   Standalone SW structural corner pier supporting 2F Bay 3 (50x50 cm: X[-3.053, -2.553] Y[-13.420, -12.920])
    add_box(
        "Shell_1F_SWCornerPier",
        (C.X_W, C.Y_S, 0.000),
        (C.X_W + 0.500, C.PIER_SW_Y[1], C.LINTEL_1F),
        mat_trim,
        col,
    )
    #   Recessed West Entrance Wall at X = -1.853..-1.673 (Y in [-13.238, -9.758], Z in [0.000, 2.850])
    #   True punched 283 SW Entrance Doorway: Y[-12.750, -11.250] Z[0.050, 2.350] (NO backplate -> true 2.40 m vestibule!)
    _add_recessed_wall_x(
        "Shell_1F_SWPorch_RecessWall",
        C.ENTRY283_RECESS_X,
        C.ENTRY283_RECESS_X + C.WALL,
        C.Y_S_IN + EPS,
        y_porch_n - EPS,
        0.000,
        C.LINTEL_1F,
        openings=[
            (C.ENTRY283_DOOR_Y[0], C.ENTRY283_DOOR_Y[1], C.F1_FLOOR, 2.350),
        ],
        mat_wall=mat_wall,
        mat_recess=mat_recess,
        col=col,
        facing_east=False,
        add_backplates=False,
    )
    #   True 2.40 m Deep Recessed 283 Entrance Vestibule Cavity behind doorway (X in [-1.671, +0.729])
    vest_x0 = C.ENTRY283_RECESS_X + C.WALL + EPS  # -1.671 m
    vest_x1 = vest_x0 + 2.400                     # +0.729 m
    add_box("Shell_1F_SWVest_WallS", (vest_x0, C.ENTRY283_DOOR_Y[0] - 0.140, C.F1_FLOOR + EPS), (vest_x1, C.ENTRY283_DOOR_Y[0] - EPS, 2.650), mat_recess, col)
    add_box("Shell_1F_SWVest_WallN", (vest_x0, C.ENTRY283_DOOR_Y[1] + EPS, C.F1_FLOOR + EPS), (vest_x1, C.ENTRY283_DOOR_Y[1] + 0.140, 2.650), mat_recess, col)
    add_box("Shell_1F_SWVest_Ceil", (vest_x0, C.ENTRY283_DOOR_Y[0], 2.352), (vest_x1, C.ENTRY283_DOOR_Y[1], 2.650), mat_recess, col)
    add_box("Shell_1F_SWVest_Back", (vest_x1 + EPS, C.ENTRY283_DOOR_Y[0] - 0.140, C.F1_FLOOR + EPS), (vest_x1 + 0.120, C.ENTRY283_DOOR_Y[1] + 0.140, 2.650), mat_recess, col)
    #   SW Porch Outdoor Paving Plinth (Z = 0.000..0.050, clear of SW corner pier)
    add_box("Shell_1F_SWPorch_DeckN", (C.X_W, C.PIER_SW_Y[1] + EPS, -0.040), (C.ENTRY283_RECESS_X - EPS, y_porch_n - EPS, C.F1_FLOOR), mat_step, col)
    add_box("Shell_1F_SWPorch_DeckS", (C.X_W + 0.502, C.Y_S, -0.040), (C.ENTRY283_RECESS_X - EPS, C.PIER_SW_Y[1] - EPS, C.F1_FLOOR), mat_step, col)

    # 2C. 2F West Wall (X in [-3.053, -2.877], Y in [-13.243, +3.667], Z in [2.852, 5.938]):
    #   Strictly >= 4.5 mm West of 0010 X_min=-2.8725!
    #   Step 7.1 v4: 5 vertically aligned windows across Bays 1, 2, & 3!
    _add_recessed_wall_x(
        "Shell_2F_West",
        C.X_W,
        x_w_in_2f,
        y_s_in_2f + EPS,
        y_n_in_2f - EPS,
        C.LINTEL_1F + EPS,
        C.SOFFIT_3F - EPS,
        openings=[
            (C.WEST_2F_BAY3_Y[0], C.WEST_2F_BAY3_Y[1], C.WEST_2F_WIN_Z[0], C.WEST_2F_WIN_Z[1]),
            (C.WEST_2F_BAY2_S_Y[0], C.WEST_2F_BAY2_S_Y[1], C.WEST_2F_WIN_Z[0], C.WEST_2F_WIN_Z[1]),
            (C.WEST_2F_BAY2_N_Y[0], C.WEST_2F_BAY2_N_Y[1], C.WEST_2F_WIN_Z[0], C.WEST_2F_WIN_Z[1]),
            (C.WEST_2F_BAY1_S_Y[0], C.WEST_2F_BAY1_S_Y[1], C.WEST_2F_WIN_Z[0], C.WEST_2F_WIN_Z[1]),
            (C.WEST_2F_BAY1_N_Y[0], C.WEST_2F_BAY1_N_Y[1], C.WEST_2F_WIN_Z[0], C.WEST_2F_WIN_Z[1]),
        ],
        mat_wall=mat_wall,
        mat_recess=mat_recess,
        col=col,
        facing_east=False,
        add_backplates=True,
        recess_depth=RECESS_D,
    )

    # 2D. 3F West Wall (X in [-3.053, -2.873], Y in [-13.238, +3.662], Z in [5.942, 9.260]):
    #   Step 7.1 v4: Dance Studio twin windows + Terrace Door + 2 NW Big-Room windows aligned above 2F Bay 1!
    _add_recessed_wall_x(
        "Shell_3F_West",
        C.X_W,
        C.X_W_IN,
        C.Y_S_IN + EPS,
        C.Y_N_IN - EPS,
        C.SOFFIT_3F + EPS,
        C.H_TOP,
        openings=[
            (C.DANCE_W_WIN1_Y[0], C.DANCE_W_WIN1_Y[1], C.DANCE_W_WIN_Z[0], C.DANCE_W_WIN_Z[1]),
            (C.DANCE_W_WIN2_Y[0], C.DANCE_W_WIN2_Y[1], C.DANCE_W_WIN_Z[0], C.DANCE_W_WIN_Z[1]),
            (C.WEST_3F_TERRACE_DOOR_Y[0], C.WEST_3F_TERRACE_DOOR_Y[1], C.WEST_3F_TERRACE_DOOR_Z[0], C.WEST_3F_TERRACE_DOOR_Z[1]),
            (C.WEST_3F_NW2_Y[0], C.WEST_3F_NW2_Y[1], C.DANCE_W_WIN_Z[0], C.DANCE_W_WIN_Z[1]),
            (C.WEST_3F_NW1_Y[0], C.WEST_3F_NW1_Y[1], C.DANCE_W_WIN_Z[0], C.DANCE_W_WIN_Z[1]),
        ],
        mat_wall=mat_wall,
        mat_recess=mat_recess,
        col=col,
        facing_east=False,
        add_backplates=True,
        recess_depth=RECESS_D,
    )

    # =========================================================================
    # 3. EAST FACADE (X_E = +11.860 m — v40 Curated 8 Windows!)
    #    Clean Y-zones respecting sealed P2.1, 0551 stairwell, store_1f, store_3f:
    #      Zone E1 (North / P2.1 + 3F Pres):  Y in [-4.860, +3.662]
    #      Zone E2 (0551 Stairwell full-H):   Y in [-7.738, -4.862]  (1.5F & 2.5F half-landing windows!)
    #      Zone E3 (store_1f / 2F SE / 3F):   Y in [-13.238, -7.740] (split cleanly at Y=-11.620 & Y=-8.020)
    # =========================================================================
    # --- Zone E1: Y in [-4.860, +3.662] ---
    # 1F solid grounded base below P2.1 floor (Z in [0.000, 3.046])
    add_box("Shell_1F_East_North", (C.X_E_IN, -4.860, 0.000), (C.X_E, C.Y_N_IN - EPS, C.P21_Z0 - 0.004), mat_wall, col)
    # 2F P2.1 zone (Z in [3.050, 6.070]): 8 mm exterior skin (+3 mm clear of P2.1 X_max=11.860) punched for P2.1 East twin windows!
    # Extended to Y = C.Y_N + 0.011 so the NE exterior corner meets Shell_2F_North_P21Skin seamlessly with zero vertical gap!
    _add_recessed_wall_x(
        "Shell_2F_East_P21Skin",
        C.X_E + 0.003,
        C.X_E + 0.011,
        -4.860,
        C.Y_N + 0.011,
        C.P21_Z0,
        C.P21_Z1,
        openings=[
            (C.MEET_WIN3_Y0, C.MEET_WIN3_Y1, C.MEET_WIN_Z0, C.MEET_WIN_Z1),
            (C.MEET_WIN2_Y0, C.MEET_WIN2_Y1, C.MEET_WIN_Z0, C.MEET_WIN_Z1),
        ],
        mat_wall=mat_wall,
        mat_recess=mat_recess,
        col=col,
        facing_east=True,
        add_backplates=False,
    )
    # Clay recess backplates tucked cleanly in P2.1 Win2/Win3 glass pockets (6 mm clear of glass X=11.838 & frame!)
    add_box("Shell_2F_East_P21Win2_RecessBack", (11.844, -1.218, 4.340), (11.852, 3.084, 5.540), mat_recess, col)
    add_box("Shell_2F_East_P21Win3_RecessBack", (11.844, -4.184, 4.340), (11.852, -2.116, 5.540), mat_recess, col)
    # 3F President's Office East wall (Z in [6.074, 9.260]): full 18 cm wall + 3.00 m single blinds window (recessed 10 cm!)
    _add_recessed_wall_x(
        "Shell_3F_East_Pres",
        C.X_E_IN,
        C.X_E,
        -4.860,
        C.Y_N_IN - EPS,
        C.P21_Z1 + 0.004,
        C.H_TOP,
        openings=[(C.PRES_E_WIN_Y0, C.PRES_E_WIN_Y1, C.WIN3F_Z0, C.WIN3F_Z1)],
        mat_wall=mat_wall,
        mat_recess=mat_recess,
        col=col,
        facing_east=True,
        add_backplates=True,
        recess_depth=RECESS_D,
    )

    # --- Zone E2: 0551 Stairwell Full-Height Strip (Y in [-7.738, -4.862], Z in [0.000, 9.260]) ---
    # Split vertically into Lower (Z[0.000, 4.150] with 1.5F window Z[2.15, 3.15]) & Upper (Z[4.152, 9.260] with 2.5F window Z[5.15, 6.15])
    # so neither half-landing window is ever bisected by floor seams!
    _add_recessed_wall_x(
        "Shell_East_Stair15F",
        C.X_E_IN,
        C.X_E,
        -7.738,
        -4.862,
        0.000,
        4.150,
        openings=[(C.STAIR_WIN_Y0, C.STAIR_WIN_Y1, C.STAIR_WIN_15F_Z0, C.STAIR_WIN_15F_Z1)],
        mat_wall=mat_wall,
        mat_recess=mat_recess,
        col=col,
        facing_east=True,
        add_backplates=True,
        recess_depth=RECESS_D,
    )
    _add_recessed_wall_x(
        "Shell_East_Stair25F",
        C.X_E_IN,
        C.X_E,
        -7.738,
        -4.862,
        4.152,
        C.H_TOP,
        openings=[(C.STAIR_WIN_Y0, C.STAIR_WIN_Y1, C.STAIR_WIN_25F_Z0, C.STAIR_WIN_25F_Z1)],
        mat_wall=mat_wall,
        mat_recess=mat_recess,
        col=col,
        facing_east=True,
        add_backplates=True,
        recess_depth=RECESS_D,
    )

    # --- Zone E3: South East Strip (Y in [-13.238, -7.740]) ---
    # 1F store_1f segment (Y in [-11.620, -7.740], Z in [0.000, 2.750]):
    #   store_1f Shell_Wall_East ends at X=11.840 -> 16 mm flush skin at X[11.844, 11.860] (ZERO bulge beyond 11.860!)
    #   + 6.5 cm reveal jamb collar & recessed backplate strictly inside window pocket (6 mm clear of frame X=11.785 & wall)!
    _add_recessed_wall_x(
        "Shell_1F_East_Store1FSkin",
        11.844,
        C.X_E,
        -11.620,
        -7.740,
        0.000,
        2.750,
        openings=[(C.STORE1F_E_WIN_Y0, C.STORE1F_E_WIN_Y1, C.STORE1F_E_WIN_Z0, C.STORE1F_E_WIN_Z1)],
        mat_wall=mat_wall,
        mat_recess=mat_recess,
        col=col,
        facing_east=True,
        add_backplates=False,
    )
    _add_opening_jamb_collar_x(
        "Shell_1F_East_Store1FWin",
        11.792,
        11.842,
        C.STORE1F_E_WIN_Y0 + 0.005,
        C.STORE1F_E_WIN_Y1 - 0.005,
        C.STORE1F_E_WIN_Z0 + 0.005,
        C.STORE1F_E_WIN_Z1 - 0.005,
        0.020,
        mat_recess,
        col,
    )
    add_box(
        "Shell_1F_East_Store1FWin_RecessBack",
        (11.792, C.STORE1F_E_WIN_Y0 + 0.028, C.STORE1F_E_WIN_Z0 + 0.028),
        (11.802, C.STORE1F_E_WIN_Y1 - 0.028, C.STORE1F_E_WIN_Z1 - 0.028),
        mat_recess,
        col,
    )
    # 1F SE WC solid wall south of store_1f (Y in [-13.238, -11.622], Z in [0.000, 2.750])
    add_box("Shell_1F_East_SEWC", (C.X_E_IN, C.Y_S_IN + EPS, 0.000), (C.X_E, -11.622, 2.750), mat_wall, col)

    # 2F SE East Wall (Y in [-13.238, -7.740], Z in [2.754, 6.196]): full 17.8 cm wall (+2 mm clear of store_3f floor X=11.680!)
    _add_recessed_wall_x(
        "Shell_2F_East_SE",
        C.X_E_IN + EPS,
        C.X_E,
        C.Y_S_IN + EPS,
        -7.740,
        2.754,
        C.F3_FLOOR - 0.004,
        openings=[(C.SE2F_WIN_Y0, C.SE2F_WIN_Y1, C.SE2F_WIN_Z0, C.SE2F_WIN_Z1)],
        mat_wall=mat_wall,
        mat_recess=mat_recess,
        col=col,
        facing_east=True,
        add_backplates=True,
        recess_depth=RECESS_D,
    )

    # 3F store_3f East segment:
    #   Small solid transition strip north of store_3f wall (Y in [-8.020, -7.740], Z in [6.200, 9.260])
    add_box("Shell_3F_East_Store3FNorthPier", (C.X_E_IN, -8.020, C.F3_FLOOR), (C.X_E, -7.740, C.H_TOP), mat_wall, col)
    #   store_3f wall band (Y in [-13.238, -8.022], Z in [6.200, 8.860]): 8 mm exterior skin (+3 mm clear of store_3f X_max=11.860)
    #   Punched for 3F Store East high square window Y[-11.002, -10.442] Z[8.055, 8.596] + 8.5 cm reveal pocket!
    _add_recessed_wall_x(
        "Shell_3F_East_Store3FSkin",
        C.X_E + 0.003,
        C.X_E + 0.011,
        C.Y_S_IN + EPS,
        -8.022,
        C.F3_FLOOR,
        C.F3_CEIL,
        openings=[(C.STORE3F_E_WIN_Y0, C.STORE3F_E_WIN_Y1, C.STORE3F_E_WIN_Z0, C.STORE3F_E_WIN_Z1)],
        mat_wall=mat_wall,
        mat_recess=mat_recess,
        col=col,
        facing_east=True,
        add_backplates=False,
    )
    _add_opening_jamb_collar_x(
        "Shell_3F_East_Store3FWin",
        11.774,
        C.X_E,
        C.STORE3F_E_WIN_Y0 + 0.006,
        C.STORE3F_E_WIN_Y1 - 0.006,
        C.STORE3F_E_WIN_Z0 + 0.006,
        C.STORE3F_E_WIN_Z1 - 0.006,
        0.018,
        mat_recess,
        col,
    )
    add_box(
        "Shell_3F_East_Store3FWin_RecessBack",
        (11.774, C.STORE3F_E_WIN_Y0 + 0.028, C.STORE3F_E_WIN_Z0 + 0.028),
        (11.784, C.STORE3F_E_WIN_Y1 - 0.028, C.STORE3F_E_WIN_Z1 - 0.028),
        mat_recess,
        col,
    )
    #   3F East parapet band above store_3f ceiling (Y in [-13.238, -8.022], Z in [8.864, 9.260]): 2 mm clear of store_3f ceil X=11.680
    add_box("Shell_3F_East_Store3FTop", (C.X_E_IN + EPS, C.Y_S_IN + EPS, C.F3_CEIL + 0.004), (C.X_E, -8.022, C.H_TOP), mat_wall, col)

    # =========================================================================
    # 4. SOUTH FACADE (Y_S = -13.420 m — v40 Curated 4 Openings!)
    # =========================================================================
    # 4A. 1F South Wall (Step 7.1 v4: SW left half solid for Step 8 vending/crates; East half punched for 1F Corr & SE standard windows!)
    _add_recessed_wall_y(
        "Shell_1F_South",
        C.Y_S,
        C.Y_S_IN,
        C.ENTRY283_RECESS_X,
        C.X_E,
        0.000,
        C.LINTEL_1F,
        openings=[
            (C.SOUTH_1F_CORR_X0, C.SOUTH_1F_CORR_X1, C.SOUTH_1F_WIN_Z0, C.SOUTH_1F_WIN_Z1),
            (C.SOUTH_1F_SE_X0, C.SOUTH_1F_SE_X1, C.SOUTH_1F_WIN_Z0, C.SOUTH_1F_WIN_Z1),
        ],
        mat_wall=mat_wall,
        mat_recess=mat_recess,
        col=col,
        facing_north=False,
        add_backplates=True,
        recess_depth=RECESS_D,
    )

    # 4B. 2F South Wall (Step 7.1 v4: SW wide + 0010 end + Corridor window + 3.82 m floor-to-ceiling balcony sliding door!)
    _add_recessed_wall_y(
        "Shell_2F_South",
        C.Y_S,
        y_s_in_2f,
        C.X_W,
        C.X_E,
        C.LINTEL_1F + EPS,
        C.SOFFIT_3F - EPS,
        openings=[
            (C.SW2F_S_WIN_X0, C.SW2F_S_WIN_X1, C.SW2F_S_WIN_Z0, C.SW2F_S_WIN_Z1),
            (C.CORR0010_S_WIN_X0, C.CORR0010_S_WIN_X1, C.CORR0010_S_WIN_Z0, C.CORR0010_S_WIN_Z1),
            (C.SOUTH_2F_CORR_X0, C.SOUTH_2F_CORR_X1, C.SOUTH_2F_CORR_Z0, C.SOUTH_2F_CORR_Z1),
            (C.SOUTH_2F_BALC_DOOR_X0, C.SOUTH_2F_BALC_DOOR_X1, C.SOUTH_2F_BALC_DOOR_Z0, C.SOUTH_2F_BALC_DOOR_Z1),
        ],
        mat_wall=mat_wall,
        mat_recess=mat_recess,
        col=col,
        facing_north=False,
        add_backplates=True,
        recess_depth=RECESS_D,
    )

    # 4C. 3F South Wall:
    #   West + Center segment (X in [-3.053, 7.318], Z in [5.942, 9.260]):
    #     Solid behind Dance Studio mirror wall + 3F N-S Public Corridor South window X[5.100, 6.500] Z[7.200, 8.300]
    _add_recessed_wall_y(
        "Shell_3F_South_Main",
        C.Y_S,
        C.Y_S_IN,
        C.X_W,
        7.318,
        C.SOFFIT_3F + EPS,
        C.H_TOP,
        openings=[(C.CORR3F_S_WIN_X0, C.CORR3F_S_WIN_X1, C.CORR3F_S_WIN_Z0, C.CORR3F_S_WIN_Z1)],
        mat_wall=mat_wall,
        mat_recess=mat_recess,
        col=col,
        facing_north=False,
        add_backplates=True,
        recess_depth=RECESS_D,
    )
    #   East store_3f South segment (X in [7.320, 11.678]):
    #     Below store_3f wall (Z in [5.942, 6.198]): 2 mm clear of store_3f floor Y=-13.240
    add_box("Shell_3F_South_Store3FBot", (7.320, C.Y_S, C.SOFFIT_3F + EPS), (C.X_E_IN - EPS, C.Y_S_IN - EPS, C.F3_FLOOR - EPS), mat_wall, col)
    #     Above store_3f ceiling (Z in [8.864, 9.260]): 2 mm clear of store_3f ceil Y=-13.240
    add_box("Shell_3F_South_Store3FTop", (7.320, C.Y_S, C.F3_CEIL + 0.004), (C.X_E_IN - EPS, C.Y_S_IN - EPS, C.H_TOP), mat_wall, col)
    #     store_3f wall span (Z in [6.200, 8.860]): 8 mm exterior skin (-3 mm clear of store_3f Y_min=-13.420)
    #     Punched cleanly for 3.82 m South balcony sliding door X[7.520, 11.340] Z[6.202, 8.485] + 4.0 cm reveal pocket!
    _add_recessed_wall_y(
        "Shell_3F_South_Store3FSkin",
        C.Y_S - 0.011,
        C.Y_S - 0.003,
        7.320,
        C.X_E_IN - EPS,
        C.F3_FLOOR,
        C.F3_CEIL,
        openings=[(C.STORE3F_S_DOOR_X0, C.STORE3F_S_DOOR_X1, C.STORE3F_S_DOOR_Z0, C.STORE3F_S_DOOR_Z1)],
        mat_wall=mat_wall,
        mat_recess=mat_recess,
        col=col,
        facing_north=False,
        add_backplates=False,
    )
    _add_opening_jamb_collar_y(
        "Shell_3F_South_Store3FDoor",
        C.Y_S,
        -13.376,
        C.STORE3F_S_DOOR_X0 + 0.006,
        C.STORE3F_S_DOOR_X1 - 0.006,
        C.STORE3F_S_DOOR_Z0 + 0.006,
        C.STORE3F_S_DOOR_Z1 - 0.006,
        0.020,
        mat_recess,
        col,
    )
    add_box(
        "Shell_3F_South_Store3FDoor_RecessBack",
        (C.STORE3F_S_DOOR_X0 + 0.030, -13.386, C.STORE3F_S_DOOR_Z0 + 0.030),
        (C.STORE3F_S_DOOR_X1 - 0.030, -13.376, C.STORE3F_S_DOOR_Z1 - 0.030),
        mat_recess,
        col,
    )
    #   SE corner full-height structural pier for 3F (X in [11.680, 11.860], Y in [-13.420, -13.240], Z in [5.942, 9.260])
    #   (Clear of store_3f South wall X<=11.678 and East wall Y>=-13.238!)
    add_box("Shell_3F_SECornerPier", (C.X_E_IN, C.Y_S, C.SOFFIT_3F + EPS), (C.X_E, C.Y_S_IN, C.H_TOP), mat_wall, col)

    # =========================================================================
    # 5. STRUCTURAL FLOOR & ROOF SLABS (Strictly notched around all 5 indoor volumes!)
    # =========================================================================
    # Exact 0551 exclusion zone covering BOTH CheckSCSP_0551_Mesh (X[5.253,11.676] Y[-7.932,-4.650])
    # and Check0551_ShaftEnvelope (X[6.480,11.676] Y[-7.900,-4.680]):
    s551_x0 = 5.245
    s551_y0 = -7.940
    s551_y1 = -4.642

    # 5A. 1F Ground Slab (Z in [-0.080, +0.050], notched around store_1f X[6.32,11.84] Y[-11.62,-7.74] and SW porch)
    add_box("Shell_Slab_1F_North", (C.X_W_IN + EPS, -7.736, -0.080), (C.X_E_IN - EPS, C.Y_N_IN - EPS, C.F1_FLOOR), mat_slab, col)
    #     WestMid starts strictly North of SWPorch_ReturnN (y_porch_n + C.WALL = -9.576) -> ZERO overlap!
    add_box("Shell_Slab_1F_WestMid", (C.X_W_IN + EPS, y_porch_n + C.WALL + EPS, -0.080), (6.316, -7.740, C.F1_FLOOR), mat_slab, col)
    add_box("Shell_Slab_1F_SWInner", (C.ENTRY283_RECESS_X + C.WALL + EPS, C.Y_S_IN + EPS, -0.080), (6.316, y_porch_n + C.WALL - EPS, C.F1_FLOOR), mat_slab, col)
    add_box("Shell_Slab_1F_SEWC", (6.320, C.Y_S_IN + EPS, -0.080), (C.X_E_IN - EPS, -11.624, C.F1_FLOOR), mat_slab, col)

    # 5B. 2F Structural Slab (sunken-genkan safe: Z <= 3.008 m, strictly below 0010 3.0154 m & P2.1 3.050 m!)
    #     Notched cleanly around 0551 stairwell + 2F landing threshold (X>=5.245, Y in [-7.940, -4.642]) & above store_1f (Z>=2.758)!
    add_box("Shell_Slab_2F_WestFull", (C.X_W_IN + EPS, C.Y_S_IN + EPS, C.LINTEL_1F + EPS), (s551_x0, C.Y_N_IN - EPS, 3.008), mat_slab, col)
    add_box("Shell_Slab_2F_MidNorth", (s551_x0 + EPS, s551_y1, C.LINTEL_1F + EPS), (6.316, C.Y_N_IN - EPS, 3.008), mat_slab, col)
    add_box("Shell_Slab_2F_MidSouth", (s551_x0 + EPS, C.Y_S_IN + EPS, C.LINTEL_1F + EPS), (6.316, s551_y0, 3.008), mat_slab, col)
    #     East North under P2.1 (X[6.320, 11.676], Y[-4.642, 3.662], Z[2.852, 3.042] -> 8 mm below P2.1 Shell_Floor 3.050)
    add_box("Shell_Slab_2F_EastUnderP21", (6.320, s551_y1, C.LINTEL_1F + EPS), (C.X_E_IN - EPS, C.Y_N_IN - EPS, 3.042), mat_slab, col)
    #     East South above store_1f & SE WC (X[6.320, 11.676], Y[-13.238, -7.940], Z[2.758, 3.008])
    add_box("Shell_Slab_2F_EastSouth", (6.320, C.Y_S_IN + EPS, 2.758), (C.X_E_IN - EPS, s551_y0, 3.008), mat_slab, col)

    # 5C. 3F Structural Slab (Z in [5.942, 6.198], strictly above 0010 5.9179 m, notched for P2.1 / 0551 / store_3f!)
    #     West of P2.1 alcove (X[-2.871, 4.756], full Y)
    add_box("Shell_Slab_3F_West", (C.X_W_IN + EPS, C.Y_S_IN + EPS, C.SOFFIT_3F + EPS), (4.756, C.Y_N_IN - EPS, C.F3_FLOOR - EPS), mat_slab, col)
    #     Over P2.1 North & Alcove (strictly North of 0551 s551_y1=-4.642, Z[6.078, 6.198] -> 8 mm above P2.1 ceil 6.070)
    add_box("Shell_Slab_3F_OverP21", (4.760, s551_y1, C.P21_Z1 + 0.008), (C.X_E_IN - EPS, C.Y_N_IN - EPS, C.F3_FLOOR - EPS), mat_slab, col)
    #     Narrow bridge strip west of 0551 (X[4.760, 5.245], Y[-13.238, -4.864], Z[5.942, 6.198])
    add_box("Shell_Slab_3F_MidWest", (4.760, C.Y_S_IN + EPS, C.SOFFIT_3F + EPS), (s551_x0, -4.864, C.F3_FLOOR - EPS), mat_slab, col)
    #     South of 0551 & west of store_3f (X[5.248, 7.136], Y[-13.238, -7.940], Z[5.942, 6.198])
    add_box("Shell_Slab_3F_CorrBeforeStore3F", (s551_x0 + EPS, C.Y_S_IN + EPS, C.SOFFIT_3F + EPS), (7.136, s551_y0, C.F3_FLOOR - EPS), mat_slab, col)
    #     Under store_3f floor (X[7.140, 11.676], Y[-13.238, -7.940], Z[5.942, 6.054] -> 6 mm clear below store_3f floor 6.060)
    add_box("Shell_Slab_3F_UnderStore3F", (7.140, C.Y_S_IN + EPS, C.SOFFIT_3F + EPS), (C.X_E_IN - EPS, s551_y0, 6.054), mat_slab, col)

    # 5D. Flat Roof Structural Deck (H_TOP = 9.260 m, Z in [9.010, 9.260] -> 10 mm clear above store_3f ceil 9.000,
    #     notched cleanly around 0551 stairwell shaft X[6.476, 11.680] Y[-7.940, -4.642] for future Step 4 penthouse!)
    add_box("Shell_RoofDeck_West", (C.X_W_IN + EPS, C.Y_S_IN + EPS, 9.010), (6.474, C.Y_N_IN - EPS, C.H_TOP), mat_slab, col)
    add_box("Shell_RoofDeck_ENorth", (6.478, s551_y1, 9.010), (C.X_E_IN - EPS, C.Y_N_IN - EPS, C.H_TOP), mat_slab, col)
    add_box("Shell_RoofDeck_ESouth", (6.478, C.Y_S_IN + EPS, 9.010), (C.X_E_IN - EPS, s551_y0, C.H_TOP), mat_slab, col)

    # Return summary metadata
    mesh_objs = [o for o in col.objects if o.type == "MESH"]
    return {
        "shell_object_count": len(mesh_objs),
        "envelope_m": {
            "width_x": round(C.X_E - C.X_W, 3),
            "depth_y_main": round(C.Y_N - C.Y_S, 3),
            "depth_y_with_3f_loft": round(C.Y0_3F - C.Y_S, 3),
            "height_z": round(C.H_TOP, 3),
        },
        "openings_count": {
            "north": 7,   # 3F x2 + 2F x3 + 1F x2 storefronts (+ 1F recessed dark corridor = 8 apertures total)
            "north_including_1f_corridor": 8,
            "west": 14,   # Step 7.1 v4: 3F x5 + 2F x5 + 1F x3 storefronts + 1F SW 283 entrance door
            "east": 8,    # v40 curated 8 windows (3F Pres untouched!)
            "south": 8,   # Step 7.1 v4: 3F x2 + 2F x4 + 1F x2
        },
    }


def rebuild_step71_v4_wall_openings(
    mat_wall: bpy.types.Material,
    mat_recess: bpy.types.Material,
    col: bpy.types.Collection,
) -> None:
    """In-place upgrade of ONLY the 4 Step 7.1 modified wall groups on top of sealed gate1_ext_283.blend."""
    x_w_in_2f = -2.877
    y_n_in_2f = 3.669
    y_s_in_2f = -13.245

    prefixes = ("Shell_2F_West_", "Shell_3F_West_", "Shell_2F_South_", "Shell_1F_South")
    for obj in list(col.objects):
        if obj.name.startswith(prefixes):
            bpy.data.objects.remove(obj, do_unlink=True)

    _add_recessed_wall_x(
        "Shell_2F_West", C.X_W, x_w_in_2f, y_s_in_2f + EPS, y_n_in_2f - EPS,
        C.LINTEL_1F + EPS, C.SOFFIT_3F - EPS,
        openings=[
            (C.WEST_2F_BAY3_Y[0], C.WEST_2F_BAY3_Y[1], C.WEST_2F_WIN_Z[0], C.WEST_2F_WIN_Z[1]),
            (C.WEST_2F_BAY2_S_Y[0], C.WEST_2F_BAY2_S_Y[1], C.WEST_2F_WIN_Z[0], C.WEST_2F_WIN_Z[1]),
            (C.WEST_2F_BAY2_N_Y[0], C.WEST_2F_BAY2_N_Y[1], C.WEST_2F_WIN_Z[0], C.WEST_2F_WIN_Z[1]),
            (C.WEST_2F_BAY1_S_Y[0], C.WEST_2F_BAY1_S_Y[1], C.WEST_2F_WIN_Z[0], C.WEST_2F_WIN_Z[1]),
            (C.WEST_2F_BAY1_N_Y[0], C.WEST_2F_BAY1_N_Y[1], C.WEST_2F_WIN_Z[0], C.WEST_2F_WIN_Z[1]),
        ],
        mat_wall=mat_wall, mat_recess=mat_recess, col=col,
        facing_east=False, add_backplates=True, recess_depth=RECESS_D,
    )
    _add_recessed_wall_x(
        "Shell_3F_West", C.X_W, C.X_W_IN, C.Y_S_IN + EPS, C.Y_N_IN - EPS,
        C.SOFFIT_3F + EPS, C.H_TOP,
        openings=[
            (C.DANCE_W_WIN1_Y[0], C.DANCE_W_WIN1_Y[1], C.DANCE_W_WIN_Z[0], C.DANCE_W_WIN_Z[1]),
            (C.DANCE_W_WIN2_Y[0], C.DANCE_W_WIN2_Y[1], C.DANCE_W_WIN_Z[0], C.DANCE_W_WIN_Z[1]),
            (C.WEST_3F_TERRACE_DOOR_Y[0], C.WEST_3F_TERRACE_DOOR_Y[1], C.WEST_3F_TERRACE_DOOR_Z[0], C.WEST_3F_TERRACE_DOOR_Z[1]),
            (C.WEST_3F_NW2_Y[0], C.WEST_3F_NW2_Y[1], C.DANCE_W_WIN_Z[0], C.DANCE_W_WIN_Z[1]),
            (C.WEST_3F_NW1_Y[0], C.WEST_3F_NW1_Y[1], C.DANCE_W_WIN_Z[0], C.DANCE_W_WIN_Z[1]),
        ],
        mat_wall=mat_wall, mat_recess=mat_recess, col=col,
        facing_east=False, add_backplates=True, recess_depth=RECESS_D,
    )
    _add_recessed_wall_y(
        "Shell_1F_South", C.Y_S, C.Y_S_IN, C.ENTRY283_RECESS_X, C.X_E, 0.000, C.LINTEL_1F,
        openings=[
            (C.SOUTH_1F_CORR_X0, C.SOUTH_1F_CORR_X1, C.SOUTH_1F_WIN_Z0, C.SOUTH_1F_WIN_Z1),
            (C.SOUTH_1F_SE_X0, C.SOUTH_1F_SE_X1, C.SOUTH_1F_WIN_Z0, C.SOUTH_1F_WIN_Z1),
        ],
        mat_wall=mat_wall, mat_recess=mat_recess, col=col,
        facing_north=False, add_backplates=True, recess_depth=RECESS_D,
    )
    _add_recessed_wall_y(
        "Shell_2F_South", C.Y_S, y_s_in_2f, C.X_W, C.X_E, C.LINTEL_1F + EPS, C.SOFFIT_3F - EPS,
        openings=[
            (C.SW2F_S_WIN_X0, C.SW2F_S_WIN_X1, C.SW2F_S_WIN_Z0, C.SW2F_S_WIN_Z1),
            (C.CORR0010_S_WIN_X0, C.CORR0010_S_WIN_X1, C.CORR0010_S_WIN_Z0, C.CORR0010_S_WIN_Z1),
            (C.SOUTH_2F_CORR_X0, C.SOUTH_2F_CORR_X1, C.SOUTH_2F_CORR_Z0, C.SOUTH_2F_CORR_Z1),
            (C.SOUTH_2F_BALC_DOOR_X0, C.SOUTH_2F_BALC_DOOR_X1, C.SOUTH_2F_BALC_DOOR_Z0, C.SOUTH_2F_BALC_DOOR_Z1),
        ],
        mat_wall=mat_wall, mat_recess=mat_recess, col=col,
        facing_north=False, add_backplates=True, recess_depth=RECESS_D,
    )
