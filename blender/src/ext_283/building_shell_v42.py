"""P2.2 (`ext_283`) v42 Gate 1 Structural Shell & True Openings.

Authority:
  - D:/283_World/docs/step0/ext283_r6_dimension_reset_handover.md (§5.9 v42 Final Spec)
  - D:/283_World/docs/step0/v40_refs/ext283_floorplans_v42.png

Key v42 Structural Features (strictly preserving 14.913 x 17.264 x 9.260 m master envelope
and 0.0 mm Dual BVH coexistence with all 5 sealed indoors: 0010, P2.1, 0551, store_1f, store_3f):
  1. Southwest 3-Tier Setback (aligned at SET_X = +2.047 m, x_local = 5.10 m):
     - 1F: 5.10 x 2.83 m open covered entry arcade (X[-3.053,+2.047], Y[-13.420,-10.590])
       with full 1F ceiling slab + standalone 50x50 cm SW corner pier + West-facing 1.50 m
       double glass main entrance at X = +2.047 (Y[-12.770,-11.270]) leading into 1F foyer.
     - 1F North Security Dark Corridor (X[2.907,3.807]) extended south to Y = -6.420 m
       opening via a 1.74 m pass-through (Y[-6.420,-4.680]) directly into 1F Stair Foyer!
     - 2F: 1.13 x 5.10 m SW setback (Y_S=-13.420 -> SET2_Y=-12.290, 57 cm clear of 0010),
       forming 2F SW Terrace (+3.20 m) with West 2F terrace door (Y[-11.07,-9.97]).
     - 3F: 2.83 x 5.10 m SW setback (Y_S=-13.420 -> SET3_Y=-10.590), exposing 1.70 x 5.10 m
       3F SW Terrace (+6.20 m) and L-shaped RF flat roof deck.
  2. Facade Opening Upgrades (v42):
     - North 2F tree-back window narrowed to 1.80 m (X[3.450, 5.250]).
     - West 1F 3-bay deep recessed full-height glass doors under Pet Shop / Kutsuya north.
     - West 2F twin 0010 curtain-aligned wide windows (2.35 m x 2) + SW twin 1.80 m windows
       + 2F West terrace door (1.10 m).
     - West 3F Dance Studio shifted north with symmetric equal twin 2.15 m windows + centered
       0.50 m dark-grey mullion column + 3F public west terrace door avoiding Mid Pier 1 +
       NW big room twin 1.65 m windows.
     - South 3F 6.1 m2 annex frosted high window (1.15 m) + 3-story corridor window column
       + 2F/3F 3.82 m SE balcony doors + 1F SE high WC window.
  3. North 3F Cantilevered Loft (+0.900 m) raised cleanly under v42 +30 cm red-tile hat.
"""

from __future__ import annotations

import bpy

from .coords import C
from .mesh_utils import (
    add_box,
    add_prism_x,
    add_punched_wall_x,
    add_punched_wall_y,
)

EPS = 0.002
RECESS_D = 0.100
BACKPLATE_T = 0.018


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
    ya, yb = min(y_in, y_out), max(y_in, y_out)
    objs = add_punched_wall_y(prefix, ya, yb, x0, x1, z0, z1, openings, mat_wall, col, uv_scale=0.25)
    if not add_backplates:
        return objs
    skip = skip_backplate_indices or set()
    ops = sorted(openings, key=lambda o: o[0])
    wall_t = yb - ya
    rd = min(recess_depth, max(0.010, wall_t - BACKPLATE_T - 0.004))
    for idx, (ox0, ox1, oz0, oz1) in enumerate(ops):
        if idx in skip:
            continue
        ox0c, ox1c = max(x0, ox0), min(x1, ox1)
        oz0c, oz1c = max(z0, oz0), min(z1, oz1)
        if ox1c - ox0c < 0.02 or oz1c - oz0c < 0.02:
            continue
        if facing_north:
            bp_y1 = yb - rd
            bp_y0 = bp_y1 - BACKPLATE_T
        else:
            bp_y0 = ya + rd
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
    xa, xb = min(x_in, x_out), max(x_in, x_out)
    objs = add_punched_wall_x(prefix, xa, xb, y0, y1, z0, z1, openings, mat_wall, col, uv_scale=0.25)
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
    ya, yb = min(y_deep, y_outer), max(y_deep, y_outer)
    if yb - ya < 0.004:
        return []
    return [
        add_box(f"{prefix}_JambBot", (ox0, ya, oz0), (ox1, yb, oz0 + jamb_t), mat, col),
        add_box(f"{prefix}_JambTop", (ox0, ya, oz1 - jamb_t), (ox1, yb, oz1), mat, col),
        add_box(f"{prefix}_JambW", (ox0, ya, oz0 + jamb_t + EPS), (ox0 + jamb_t, yb, oz1 - jamb_t - EPS), mat, col),
        add_box(f"{prefix}_JambE", (ox1 - jamb_t, ya, oz0 + jamb_t + EPS), (ox1, yb, oz1 - jamb_t - EPS), mat, col),
    ]


def build_v42_shell_gate1(
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> dict:
    """Build v42 Gate 1 structural shell with SW 3-tier setback & Dual BVH = 0 vs all 5 indoors."""
    mat_wall = pal["clay_wall"]
    mat_trim = pal["clay_trim"]
    mat_recess = pal["clay_recess"]
    mat_slab = pal["clay_slab"]
    mat_step = pal["clay_step"]

    # 0010 inner-face clearances (0010 measured: X_min=-2.8725, Y_max=+3.6645, Y_min=-13.2391)
    x_w_in_2f = -2.877
    y_n_in_2f = 3.669
    y_s_in_2f = -13.245

    # 0551 stairwell shaft + 2F landing exclusion zone
    s551_x0 = 5.245
    s551_y0 = -7.940
    s551_y1 = -4.642

    # =========================================================================
    # 1. NORTH FACADE (Y_N = +3.844 m)
    # =========================================================================
    # 1A. 1F North Wall (Pet Shop + 1.70 m Corridor + Dry Cleaner)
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
        skip_backplate_indices={1},
    )

    # 1F Corridor flanking piers (+4.5 cm architectural relief)
    add_box("Shell_1F_CorrPier_W", (C.CORR1F_W_PIER_X[0], C.Y_N + EPS, 0.000), (C.CORR1F_W_PIER_X[1], C.Y_N + 0.045, C.LINTEL_1F), mat_trim, col)
    add_box("Shell_1F_CorrPier_E", (C.CORR1F_E_PIER_X[0], C.Y_N + EPS, 0.000), (C.CORR1F_E_PIER_X[1], C.Y_N + 0.045, C.LINTEL_1F), mat_trim, col)

    # v42: 1F North Security Dark Corridor extended south to Y = -6.420 m, opening via 1.74 m pass-through
    # (Y[-6.420, -4.680]) directly into 1F Stair Foyer (X >= 4.207)! Dry cleaner has 0 cut-corner!
    corr_y_back = C.CORR1F_V42_BACK_Y  # -6.420 m
    corr_x_in_w = C.CORR1F_CLEAR_X[0]  # +2.907 m
    corr_x_in_e = C.CORR1F_CLEAR_X[1]  # +3.807 m
    corr_w_t = 0.140
    # Continuous West wall of dark corridor (Y[-6.420, +3.662])
    add_box("Shell_1F_CorrWall_W", (corr_x_in_w - corr_w_t, corr_y_back, C.F1_FLOOR + EPS), (corr_x_in_w - EPS, C.Y_N_IN - EPS, 2.846), mat_recess, col)
    # East wall of dark corridor STOPS at Y = -4.680 (flush with 0551 North wall) -> leaves exact 1.74 m opening Y[-6.420, -4.680]!
    add_box("Shell_1F_CorrWall_E", (corr_x_in_e + EPS, -4.680, C.F1_FLOOR + EPS), (corr_x_in_e + corr_w_t, C.Y_N_IN - EPS, 2.846), mat_recess, col)
    # Corridor South closing wall at Y = -6.560..-6.422 (X[2.767, 4.207])
    add_box("Shell_1F_CorrWall_S", (corr_x_in_w - corr_w_t, corr_y_back - corr_w_t, C.F1_FLOOR + EPS), (C.CORR1F_E_PIER_X[1], corr_y_back - EPS, 2.846), mat_recess, col)
    # Corridor ceiling soffit & 4 crisp entry bluestone steps
    add_box("Shell_1F_CorrCeil", (corr_x_in_w, corr_y_back, 2.602), (corr_x_in_e, C.Y_N_IN - EPS, 2.846), mat_recess, col)
    for si in range(4):
        sy1 = C.Y_N - EPS - si * 0.280
        sy0 = sy1 - 0.276
        sz1 = C.F1_FLOOR + (si + 1) * 0.042
        add_box(f"Shell_1F_CorrStep_{si + 1}", (corr_x_in_w + EPS, sy0, C.F1_FLOOR + EPS), (corr_x_in_e - EPS, sy1, sz1), mat_step, col)
    # Raised inner corridor floor landing from step 4 south to stair foyer threshold
    add_box("Shell_1F_CorrFloor", (corr_x_in_w + EPS, corr_y_back + EPS, C.F1_FLOOR + EPS), (corr_x_in_e - EPS, C.Y_N - 4 * 0.280 - EPS, C.F1_FLOOR + 0.168), mat_step, col)
    # 1F Stair Foyer West boundary wall (X = 4.067..4.207) south of the 1.74 m opening down to 1F SW Inner Foyer passage (Y[-8.80, -6.56])
    add_box("Shell_1F_StairFoyer_WallW", (C.CORR1F_E_PIER_X[1] - corr_w_t, -8.800, C.F1_FLOOR + EPS), (C.CORR1F_E_PIER_X[1], corr_y_back - corr_w_t - EPS, 2.846), mat_recess, col)
    # 1F Stair Foyer North wall (Y = -4.636..-4.496, X[3.949, 6.474], +14 mm clear of CheckSCSP_0551_Mesh Y_max=-4.650!)
    add_box("Shell_1F_StairFoyer_WallN", (corr_x_in_e + corr_w_t + EPS, -4.636, C.F1_FLOOR + EPS), (6.474, -4.496, 2.846), mat_recess, col)

    # 1B. 2F North Wall (v42: tree-back window narrowed to 1.80 m X[3.450, 5.250]!)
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
    add_box("Shell_2F_North_P21UnderSpandrel", (6.360, y_n_in_2f, C.LINTEL_1F + EPS), (C.X_E, C.Y_N, C.P21_Z0 - 0.004), mat_wall, col)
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
    add_box("Shell_2F_North_P21Win_RecessBack", (7.190, 3.828, 4.340), (10.710, 3.836, 5.540), mat_recess, col)

    # 1C. 3F North Wall & Cantilevered Loft (v42: +30 cm raised terracotta hat gives full flat 9.26 m loft roof!)
    add_box("Shell_3F_North_NWSolid", (C.X_W, C.Y_N_IN, C.SOFFIT_3F + EPS), (C.LOFT3F_X0 - EPS, C.Y_N, C.H_TOP), mat_wall, col)
    add_box("Shell_3F_LoftSpandrel_W", (C.LOFT3F_X0, C.Y_N + EPS, C.SOFFIT_3F + EPS), (6.356, C.Y0_3F, C.BELT_3F_Z1), mat_trim, col)
    add_box("Shell_3F_LoftSpandrel_E_Low", (6.360, C.Y_N + 0.015, C.SOFFIT_3F + EPS), (C.X_E, C.Y0_3F, C.P21_Z1 + EPS), mat_trim, col)
    add_box("Shell_3F_LoftSpandrel_E_High", (6.360, C.Y_N_IN, C.P21_Z1 + 0.006), (C.X_E, C.Y0_3F, C.BELT_3F_Z1), mat_trim, col)

    # Under v42 +30 cm raised north hat (soffit at Y=4.744 is Z=9.420!), LoftNorth runs cleanly up to Z = 9.260!
    z_loft_n_top = 9.260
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
    # 3F Loft Roof Slab (flat full headroom up to Y_ROOF_TOP + raised trapezoid attic plug tucked under v42 +30cm roof hat!)
    add_box("Shell_3F_LoftRoofFlat", (C.LOFT3F_X0, C.Y_N_IN, 9.082), (C.X_E, C.Y0_3F - C.WALL - EPS, C.H_TOP), mat_slab, col)
    # Raised attic bulkhead prism sitting cleanly on top of LoftRoofFlat (Z=9.264..9.560, strictly below v42 roof hat underside!)
    add_prism_x(
        "Shell_3F_LoftAtticPlug",
        C.LOFT3F_X0,
        C.X_E,
        [
            (C.Y_N + EPS, C.H_TOP + 0.004),
            (C.Y0_3F, C.H_TOP + 0.004),
            (C.Y0_3F, 9.395),
            (C.Y_ROOF_TOP, 9.595),
            (C.Y_N + EPS, 9.595),
        ],
        mat_wall,
        col,
        uv_scale=0.25,
    )
    # 3F Loft West & East Cheek Walls (full vertical up to 9.080, flush with LoftRoofFlat underside)
    add_box("Shell_3F_LoftCheek_W", (C.LOFT3F_X0, C.Y_N + EPS, C.BELT_3F_Z1 + EPS), (C.LOFT3F_X0 + C.WALL, C.Y0_3F - C.WALL - EPS, 9.080), mat_wall, col)
    add_box("Shell_3F_LoftCheek_E", (C.X_E_IN, C.Y_N_IN, C.BELT_3F_Z1 + EPS), (C.X_E, C.Y0_3F - C.WALL - EPS, 9.080), mat_wall, col)

    # =========================================================================
    # 2. WEST FACADE & SW 3-TIER SETBACK WALLS
    # =========================================================================
    # 2A. 1F West Wall (Y in [SET3_Y = -10.590, Y_N_IN - EPS = +3.662])
    #     Includes v42 3-bay deep recessed full-height doors + Kutsuya window + Hon showcase + solid bookstore backroom!
    _add_recessed_wall_x(
        "Shell_1F_West_Main",
        C.X_W,
        C.X_W_IN,
        C.SET3_Y,
        C.Y_N_IN - EPS,
        0.000,
        C.LINTEL_1F,
        openings=[
            (C.Y_HON_END + 0.250, C.Y_KUTSU_END - 0.250, 0.050, 2.500),       # Hon: [-9.206, -3.806]
            (C.Y_KUTSU_END + 0.300, C.Y_KUTSU_END + 2.900, 0.900, 2.350),     # Kutsu: [-3.256, -0.656]
            (C.WEST_1F_3DOORS_YS[0][0], C.WEST_1F_3DOORS_YS[0][1], 0.050, 2.650),  # 3-bay deep door #1
            (C.WEST_1F_3DOORS_YS[1][0], C.WEST_1F_3DOORS_YS[1][1], 0.050, 2.650),  # 3-bay deep door #2
            (C.WEST_1F_3DOORS_YS[2][0], C.WEST_1F_3DOORS_YS[2][1], 0.050, 2.650),  # 3-bay deep door #3
        ],
        mat_wall=mat_wall,
        mat_recess=mat_recess,
        col=col,
        facing_east=False,
        add_backplates=True,
        recess_depth=0.145,  # Extra-deep 14.5 cm recess so 0384 3-bay doors read crisp!
    )

    # 2B. 1F SW Open Covered Entry Arcade (5.10 x 2.83 m: X[-3.053, +2.047], Y[-13.420, -10.590])
    #     - North enclosing wall (south wall of bookstore backroom): Y[-10.590, -10.410], X[-2.871, +2.045]
    add_box("Shell_1F_SWArcade_WallN", (C.X_W_IN + EPS, C.SET3_Y, 0.000), (C.SET_X - EPS, C.SET3_Y + C.WALL, C.LINTEL_1F), mat_wall, col)
    #     - Standalone 50x50 cm SW corner structural column supporting 1F full ceiling & 2F SW terrace!
    add_box("Shell_1F_SWCornerPier", (C.X_W, C.Y_S, 0.000), (C.X_W + 0.500, C.PIER_SW_Y[1], C.LINTEL_1F), mat_trim, col)
    #     - East wall of arcade at X = SET_X (+2.047..+2.227), punched for 1.50 m West-facing double glass main door!
    _add_recessed_wall_x(
        "Shell_1F_SWArcade_EastWall",
        C.SET_X,
        C.SET_X + C.WALL,
        C.Y_S_IN + EPS,
        C.SET3_Y + C.WALL,
        0.000,
        C.LINTEL_1F,
        openings=[
            (C.ENTRY283_V42_DOOR_Y[0], C.ENTRY283_V42_DOOR_Y[1], C.F1_FLOOR, 2.350),
        ],
        mat_wall=mat_wall,
        mat_recess=mat_recess,
        col=col,
        facing_east=False,
        add_backplates=False,  # True walk-in 1F inner foyer cavity!
    )
    #     - Subtle architectural double-door frame mullions recessed inside the 1.50 m entrance opening
    dx0, dx1 = C.SET_X + 0.065, C.SET_X + 0.125
    dy0, dy1 = C.ENTRY283_V42_DOOR_Y[0], C.ENTRY283_V42_DOOR_Y[1]
    dym = 0.5 * (dy0 + dy1)
    add_box("Shell_1F_SWMainDoor_FrameTop", (dx0, dy0 + EPS, 2.280), (dx1, dy1 - EPS, 2.348), mat_trim, col)
    add_box("Shell_1F_SWMainDoor_FrameS", (dx0, dy0 + EPS, C.F1_FLOOR + EPS), (dx1, dy0 + 0.055, 2.278), mat_trim, col)
    add_box("Shell_1F_SWMainDoor_FrameN", (dx0, dy1 - 0.055, C.F1_FLOOR + EPS), (dx1, dy1 - EPS, 2.278), mat_trim, col)
    add_box("Shell_1F_SWMainDoor_CenterMull", (dx0, dym - 0.024, C.F1_FLOOR + EPS), (dx1, dym + 0.024, 2.278), mat_trim, col)
    #     - 1F Inner Foyer interior enclosure (connecting SW main door eastward to 1F Stair Foyer, strictly clear of store_1f!)
    add_box("Shell_1F_InnerFoyer_WallN", (C.SET_X + C.WALL + EPS, C.SET3_Y, C.F1_FLOOR + EPS), (4.205, C.SET3_Y + 0.140, 2.846), mat_recess, col)
    add_box("Shell_1F_InnerFoyer_Ceil", (C.SET_X + C.WALL + EPS, C.Y_S_IN + EPS, 2.650), (4.205, C.SET3_Y - EPS, 2.846), mat_recess, col)
    #     - 1F SW Covered Entry Arcade Paving Plinth (Z[-0.040, +0.050], notched cleanly around SW corner column!)
    add_box("Shell_1F_SWArcade_DeckN", (C.X_W, C.PIER_SW_Y[1] + EPS, -0.040), (C.SET_X - EPS, C.SET3_Y - EPS, C.F1_FLOOR), mat_step, col)
    add_box("Shell_1F_SWArcade_DeckS", (C.X_W + 0.502, C.Y_S, -0.040), (C.SET_X - EPS, C.PIER_SW_Y[1] - EPS, C.F1_FLOOR), mat_step, col)
    #     - 1F Full Ceiling Slab over SW Covered Entry Arcade (Z[2.852, 3.198] under 2F SW Terrace + fascia band under 2F SW room!)
    #       (a) Under 2F SW Terrace Y[-13.420, -12.290], X[-3.053, +2.045]: full thick slab Z[2.852, 3.198] (top = 2F Terrace FL +3.20 m!)
    add_box("Shell_1F_SWArcade_CeilTerrace", (C.X_W, C.Y_S, C.LINTEL_1F + EPS), (C.SET_X - EPS, C.SET2_Y - EPS, C.F2_FLOOR - EPS), mat_slab, col)
    #       (b) Under 2F SW Room overhang Y[-12.290, -10.590], X[-3.053, +2.045]: structural ceiling slab Z[2.852, 3.008] (seals cleanly to 2F wall!)
    add_box("Shell_1F_SWArcade_CeilInner", (C.X_W, C.SET2_Y, C.LINTEL_1F + EPS), (C.SET_X - EPS, C.SET3_Y - EPS, 3.008), mat_slab, col)

    # 2C. 2F West Wall (Y in [SET2_Y = -12.290, y_n_in_2f - EPS = +3.667], X in [-3.053, -2.877])
    #     Starts at Z = 3.010 over SW arcade (Y < -10.590) and Z = 2.852 over 1F West wall (Y >= -10.590) -> ZERO slab overlap!
    #     To keep cleanly non-overlapping, split at Y = SET3_Y (-10.590) with the 2F terrace door south of -10.590?
    #     Wait: 2F terrace door is Y[-11.070, -9.970] which crosses -10.590! So simply start Shell_2F_West at Z = 3.012 across full Y,
    #     and add a clean 15.8 cm spandrel band Z[2.852, 3.008] at X[-3.053, -2.877] for Y[-10.590, +3.667]! Zero overlap anywhere!
    add_box("Shell_2F_West_BaseSpandrel", (C.X_W, C.SET3_Y, C.LINTEL_1F + EPS), (x_w_in_2f, y_n_in_2f - EPS, 3.008), mat_wall, col)
    _add_recessed_wall_x(
        "Shell_2F_West",
        C.X_W,
        x_w_in_2f,
        C.SET2_Y,
        y_n_in_2f - EPS,
        3.012,
        C.SOFFIT_3F - EPS,
        openings=[
            (C.WEST_2F_TERRACE_DOOR_Y[0], C.WEST_2F_TERRACE_DOOR_Y[1], C.WEST_2F_TERRACE_DOOR_Z[0], C.WEST_2F_TERRACE_DOOR_Z[1]),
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

    # 2D. 3F West Wall (Y in [SET3_Y = -10.590, Y_N_IN - EPS = +3.662], X in [-3.053, -2.873], Z in [5.942, 9.260])
    #     v42: Dance Studio shifted north with symmetric equal twin 2.15 m windows + centered 0.50 m dark-grey mullion column!
    _add_recessed_wall_x(
        "Shell_3F_West",
        C.X_W,
        C.X_W_IN,
        C.SET3_Y,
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
    # Centered 0.50 m dark-grey mullion column between Dance Studio twin 2.15 m windows (+2.5 cm crisp architectural relief!)
    add_box(
        "Shell_3F_West_DanceCenterCol",
        (C.X_W - 0.028, C.DANCE_W_CENTER_COL_Y[0], C.DANCE_W_WIN_Z[0] - 0.040),
        (C.X_W - EPS, C.DANCE_W_CENTER_COL_Y[1], C.DANCE_W_WIN_Z[1] + 0.040),
        mat_step,
        col,
    )

    # =========================================================================
    # 3. EAST FACADE (X_E = +11.860 m — 100% UNCHANGED, 0 CLASH WITH P2.1 / 0551 / store_1f / store_3f!)
    # =========================================================================
    add_box("Shell_1F_East_North", (C.X_E_IN, -4.860, 0.000), (C.X_E, C.Y_N_IN - EPS, C.P21_Z0 - 0.004), mat_wall, col)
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
    add_box("Shell_2F_East_P21Win2_RecessBack", (11.844, -1.218, 4.340), (11.852, 3.084, 5.540), mat_recess, col)
    add_box("Shell_2F_East_P21Win3_RecessBack", (11.844, -4.184, 4.340), (11.852, -2.116, 5.540), mat_recess, col)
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
    add_box("Shell_1F_East_SEWC", (C.X_E_IN, C.Y_S_IN + EPS, 0.000), (C.X_E, -11.622, 2.750), mat_wall, col)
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
    add_box("Shell_3F_East_Store3FNorthPier", (C.X_E_IN, -8.020, C.F3_FLOOR), (C.X_E, -7.740, C.H_TOP), mat_wall, col)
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
    add_box("Shell_3F_East_Store3FTop", (C.X_E_IN + EPS, C.Y_S_IN + EPS, C.F3_CEIL + 0.004), (C.X_E, -8.022, C.H_TOP), mat_wall, col)

    # =========================================================================
    # 4. SOUTH FACADE (v42 L-STEPPED SW SETBACKS ACROSS 1F / 2F / 3F!)
    # =========================================================================
    # 4A. 1F South Wall (starts at SET_X = +2.047 to X_E = +11.860; west side is open 1F covered arcade!)
    _add_recessed_wall_y(
        "Shell_1F_South",
        C.Y_S,
        C.Y_S_IN,
        C.SET_X,
        C.X_E,
        0.000,
        C.LINTEL_1F,
        openings=[
            (C.SOUTH_1F_CORR_X0, C.SOUTH_1F_CORR_X1, C.SOUTH_1F_WIN_Z0, C.SOUTH_1F_WIN_Z1),
            (C.SOUTH_1F_SE_X0, C.SOUTH_1F_SE_X1, C.SOUTH_1F_SE_WIN_Z0, C.SOUTH_1F_SE_WIN_Z1),
        ],
        mat_wall=mat_wall,
        mat_recess=mat_recess,
        col=col,
        facing_north=False,
        add_backplates=True,
        recess_depth=RECESS_D,
    )

    # 4B. 2F South Wall (L-stepped at SET_X = +2.047 & SET2_Y = -12.290!)
    #     (1) Recessed SW segment behind 2F SW Terrace: Y[-12.290, -12.110], X[-2.875, +2.045], Z[3.012, 5.938]
    _add_recessed_wall_y(
        "Shell_2F_South_SWRecess",
        C.SET2_Y,
        C.SET2_Y + C.WALL,
        x_w_in_2f + EPS,
        C.SET_X - EPS,
        3.012,
        C.SOFFIT_3F - EPS,
        openings=[
            (C.SW2F_S_WIN_X0, C.SW2F_S_WIN_X1, C.SW2F_S_WIN_Z0, C.SW2F_S_WIN_Z1),
        ],
        mat_wall=mat_wall,
        mat_recess=mat_recess,
        col=col,
        facing_north=False,
        add_backplates=True,
        recess_depth=RECESS_D,
    )
    #     (2) Setback East Return Wall (facing West onto 2F SW Terrace): X[+2.047, +2.227], Y[-13.243, -12.110], Z[3.012, 5.938]
    add_box("Shell_2F_South_SetbackReturnE", (C.SET_X, y_s_in_2f + EPS, 3.012), (C.SET_X + C.WALL, C.SET2_Y + C.WALL, C.SOFFIT_3F - EPS), mat_wall, col)
    #     (3) Main East-South segment: Y[-13.420, -13.245], X[+2.047, +11.860], Z[2.852, 5.938]
    _add_recessed_wall_y(
        "Shell_2F_South_Main",
        C.Y_S,
        y_s_in_2f,
        C.SET_X,
        C.X_E,
        C.LINTEL_1F + EPS,
        C.SOFFIT_3F - EPS,
        openings=[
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

    # 4C. 3F South Wall (L-stepped at SET_X = +2.047 & SET3_Y = -10.590!)
    #     (1) Recessed SW segment (Dance Studio solid south mirror wall -> carries 16:9 story billboard outside!)
    add_box("Shell_3F_South_SWRecess", (C.X_W_IN + EPS, C.SET3_Y, C.SOFFIT_3F + EPS), (C.SET_X - EPS, C.SET3_Y + C.WALL, C.H_TOP), mat_wall, col)
    #     (2) Setback East Return Wall (west wall of 3F 6.1 m2 annex, solid): X[+2.047, +2.227], Y[-13.238, -10.410], Z[5.942, 9.260]
    add_box("Shell_3F_South_SetbackReturnE", (C.SET_X, C.Y_S_IN + EPS, C.SOFFIT_3F + EPS), (C.SET_X + C.WALL, C.SET3_Y + C.WALL, C.H_TOP), mat_wall, col)
    #     (3) Center-South segment (X[+2.047, +7.318], Y[-13.420, -13.240], Z[5.942, 9.260]):
    #         Punched for 3F 6.1 m2 Annex frosted high window (1.15 m) + 3F N-S Public Corridor window (1.40 m)!
    _add_recessed_wall_y(
        "Shell_3F_South_Main",
        C.Y_S,
        C.Y_S_IN,
        C.SET_X,
        7.318,
        C.SOFFIT_3F + EPS,
        C.H_TOP,
        openings=[
            (C.ANNEX3F_S_WIN_X0, C.ANNEX3F_S_WIN_X1, C.ANNEX3F_S_WIN_Z0, C.ANNEX3F_S_WIN_Z1),
            (C.CORR3F_S_WIN_X0, C.CORR3F_S_WIN_X1, C.CORR3F_S_WIN_Z0, C.CORR3F_S_WIN_Z1),
        ],
        mat_wall=mat_wall,
        mat_recess=mat_recess,
        col=col,
        facing_north=False,
        add_backplates=True,
        recess_depth=RECESS_D,
    )
    #     (4) East store_3f South segment (100% unchanged -> Dual BVH = 0 vs store_3f!)
    add_box("Shell_3F_South_Store3FBot", (7.320, C.Y_S, C.SOFFIT_3F + EPS), (C.X_E_IN - EPS, C.Y_S_IN - EPS, C.F3_FLOOR - EPS), mat_wall, col)
    add_box("Shell_3F_South_Store3FTop", (7.320, C.Y_S, C.F3_CEIL + 0.004), (C.X_E_IN - EPS, C.Y_S_IN - EPS, C.H_TOP), mat_wall, col)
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
    add_box("Shell_3F_SECornerPier", (C.X_E_IN, C.Y_S, C.SOFFIT_3F + EPS), (C.X_E, C.Y_S_IN, C.H_TOP), mat_wall, col)

    # =========================================================================
    # 5. STRUCTURAL FLOOR & L-SHAPED ROOF SLABS (Notched around 5 sealed rooms & SW setbacks!)
    # =========================================================================
    # 5A. 1F Ground Slab (Z[-0.080, +0.050], notched around store_1f & SW open arcade!)
    add_box("Shell_Slab_1F_North", (C.X_W_IN + EPS, -7.736, -0.080), (C.X_E_IN - EPS, C.Y_N_IN - EPS, C.F1_FLOOR), mat_slab, col)
    add_box("Shell_Slab_1F_WestMid", (C.X_W_IN + EPS, C.SET3_Y + C.WALL + EPS, -0.080), (6.316, -7.740, C.F1_FLOOR), mat_slab, col)
    add_box("Shell_Slab_1F_MidSouth", (C.SET_X + C.WALL + EPS, C.Y_S_IN + EPS, -0.080), (6.316, C.SET3_Y + C.WALL - EPS, C.F1_FLOOR), mat_slab, col)
    add_box("Shell_Slab_1F_SEWC", (6.320, C.Y_S_IN + EPS, -0.080), (C.X_E_IN - EPS, -11.624, C.F1_FLOOR), mat_slab, col)

    # 5B. 2F Structural Slab (Z <= 3.008 m, notched around 0551 & SW arcade ceiling already covering X[-3.053,+2.045] Y[-13.420,-10.590]!)
    add_box("Shell_Slab_2F_WestNorth", (C.X_W_IN + EPS, C.SET3_Y, C.LINTEL_1F + EPS), (s551_x0, C.Y_N_IN - EPS, 3.008), mat_slab, col)
    add_box("Shell_Slab_2F_CenterSouth", (C.SET_X, C.Y_S_IN + EPS, C.LINTEL_1F + EPS), (s551_x0, C.SET3_Y - EPS, 3.008), mat_slab, col)
    add_box("Shell_Slab_2F_MidNorth", (s551_x0 + EPS, s551_y1, C.LINTEL_1F + EPS), (6.316, C.Y_N_IN - EPS, 3.008), mat_slab, col)
    add_box("Shell_Slab_2F_MidSouth", (s551_x0 + EPS, C.Y_S_IN + EPS, C.LINTEL_1F + EPS), (6.316, s551_y0, 3.008), mat_slab, col)
    add_box("Shell_Slab_2F_EastUnderP21", (6.320, s551_y1, C.LINTEL_1F + EPS), (C.X_E_IN - EPS, C.Y_N_IN - EPS, 3.042), mat_slab, col)
    add_box("Shell_Slab_2F_EastSouth", (6.320, C.Y_S_IN + EPS, 2.758), (C.X_E_IN - EPS, s551_y0, 3.008), mat_slab, col)

    # 5C. 3F Structural Slab (Z[5.942, 6.198])
    #     - Under 3F SW Terrace (X[-3.053, +2.044], Y[-12.116, -10.592]): retracted 17.4 cm north of SET2_Y=-12.290 so
    #       the 3F continuous red-wood parapet (16 cm thick) & soffit wrap cleanly along Y=-12.290 with ZERO clash!
    add_box("Shell_Slab_3F_SWTerrace", (C.X_W, C.SET2_Y + 0.174, C.SOFFIT_3F + EPS), (C.SET_X - EPS, C.SET3_Y - EPS, C.F3_FLOOR - EPS), mat_slab, col)
    #     - West main indoor slab (X[-2.871, +2.044], Y[-10.408, +3.662])
    add_box("Shell_Slab_3F_WestMain", (C.X_W_IN + EPS, C.SET3_Y + C.WALL + EPS, C.SOFFIT_3F + EPS), (C.SET_X - EPS, C.Y_N_IN - EPS, C.F3_FLOOR - EPS), mat_slab, col)
    #     - Strip X[+2.047, +2.227] north of SetbackReturnE (Y[-10.408, +3.662])
    add_box("Shell_Slab_3F_MidStrip", (C.SET_X, C.SET3_Y + C.WALL + EPS, C.SOFFIT_3F + EPS), (C.SET_X + C.WALL, C.Y_N_IN - EPS, C.F3_FLOOR - EPS), mat_slab, col)
    #     - Center full-depth slab (X[+2.229, 4.756], Y[-13.238, +3.662])
    add_box("Shell_Slab_3F_Center", (C.SET_X + C.WALL + EPS, C.Y_S_IN + EPS, C.SOFFIT_3F + EPS), (4.756, C.Y_N_IN - EPS, C.F3_FLOOR - EPS), mat_slab, col)
    add_box("Shell_Slab_3F_OverP21", (4.760, s551_y1, C.P21_Z1 + 0.008), (C.X_E_IN - EPS, C.Y_N_IN - EPS, C.F3_FLOOR - EPS), mat_slab, col)
    add_box("Shell_Slab_3F_MidWest", (4.760, C.Y_S_IN + EPS, C.SOFFIT_3F + EPS), (s551_x0, -4.864, C.F3_FLOOR - EPS), mat_slab, col)
    add_box("Shell_Slab_3F_CorrBeforeStore3F", (s551_x0 + EPS, C.Y_S_IN + EPS, C.SOFFIT_3F + EPS), (7.136, s551_y0, C.F3_FLOOR - EPS), mat_slab, col)
    add_box("Shell_Slab_3F_UnderStore3F", (7.140, C.Y_S_IN + EPS, C.SOFFIT_3F + EPS), (C.X_E_IN - EPS, s551_y0, 6.054), mat_slab, col)

    # 5D. L-Shaped Flat Roof Structural Deck (H_TOP = 9.260 m, Z[9.010, 9.260], notched for 3F SW setback & 0551 shaft!)
    add_box("Shell_RoofDeck_West", (C.X_W_IN + EPS, C.SET3_Y + C.WALL + EPS, 9.010), (C.SET_X + C.WALL, C.Y_N_IN - EPS, C.H_TOP), mat_slab, col)
    add_box("Shell_RoofDeck_Mid", (C.SET_X + C.WALL + EPS, C.Y_S_IN + EPS, 9.010), (6.474, C.Y_N_IN - EPS, C.H_TOP), mat_slab, col)
    add_box("Shell_RoofDeck_ENorth", (6.478, s551_y1, 9.010), (C.X_E_IN - EPS, C.Y_N_IN - EPS, C.H_TOP), mat_slab, col)
    add_box("Shell_RoofDeck_ESouth", (6.478, C.Y_S_IN + EPS, 9.010), (C.X_E_IN - EPS, s551_y0, C.H_TOP), mat_slab, col)

    mesh_objs = [o for o in col.objects if o.type == "MESH"]
    return {
        "shell_object_count": len(mesh_objs),
        "version": "v42",
        "envelope_m": {
            "width_x": round(C.X_E - C.X_W, 3),
            "depth_y_main": round(C.Y_N - C.Y_S, 3),
            "depth_y_with_3f_loft": round(C.Y0_3F - C.Y_S, 3),
            "height_z": round(C.H_TOP, 3),
        },
        "sw_setbacks_m": {
            "set_x_world": C.SET_X,
            "f1_open_arcade": "5.10 x 2.83 m (Y[-13.420,-10.590]) + SW 50x50cm pier + x=5.10m west double door",
            "f2_sw_terrace": "5.10 x 1.13 m (Y[-13.420,-12.290])",
            "f3_sw_terrace": "5.10 x 1.70 m (Y[-12.290,-10.590], cutout 5.10 x 2.83 m)",
        },
    }
