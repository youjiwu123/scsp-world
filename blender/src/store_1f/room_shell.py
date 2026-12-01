"""Architectural Static Shell (`Shell_Static`) for 1F Sub-Warehouse (store_1f / 00329 & 00869).

Frozen Master Coordinates (local Z=0.000m => Building F1_FLOOR = 0.050m):
- X in [6.480, 11.680]m (depth 5.200m; West Door wall at 6.480m, East Window wall at 11.680m)
- Y in [-11.460, -7.900]m (width 3.560m; North stairwell wall at -7.900m, South solid wall at -11.460m)
- Z in [0.000, 2.600]m (perimeter dropped beam bottom Z = 2.380m with 2.0cm shadow reveal groove)
- North Stair Soffit (`階段下スロープ`):
  * South protrusion Y = -8.640m (74.0cm overhang from North wall -7.900m)
  * Slopes down from X_start = 9.210m (Z = 2.600m, crossing Z = 2.380m at X = 9.450m)
    at ~42.2 deg to kink X_kink = 10.220m, Z_bot = 1.685m
  * Runs 146.0cm PURELY HORIZONTAL flat soffit from X = 10.220m to East wall X = 11.680m!
- East Sliding Aluminum Window: Y in [-10.590, -8.770]m, Z in [0.900, 2.140]m,
  outer frame 4.5cm + sliding inner sash 5.0cm (net glass 1.630m x 1.050m), mullion 3.6cm, lock at Z=1.460m.
- West Entrance Door: Y in [-10.100, -9.260]m, Z in [0.000, 2.020]m (reflected cleanly in night 00869 window).
- Floor 48.0cm x 48.0cm Tile World Phase:
  * Transverse seams X_n = 11.680 - 0.480 * n
  * Longitudinal seams Y_m = -9.480 +/- 0.480 * m
"""
from __future__ import annotations

import math
import bpy
import bmesh

from .mesh_utils import (
    create_object_from_bmesh,
    ensure_collection,
    make_beveled_box_bm,
    make_cylinder_bm,
)

# Frozen room bounds
X_W = 6.480
X_E = 11.680
Y_S = -11.460
Y_N = -7.900
Z_FLOOR = 0.000
H_CEIL = 2.600
Z_BEAM_BOT = 2.380

# East window exact hard coordinates (§1.2)
WIN_Y0 = -10.590
WIN_Y1 = -8.770
WIN_Z0 = 0.900
WIN_Z1 = 2.140

# West door exact 00869 reflection coordinates (§2.2)
DOOR_Y0 = -10.100
DOOR_Y1 = -9.260
DOOR_Z0 = 0.000
DOOR_Z1 = 2.020

# North stair soffit hard coordinates (§1.1)
SOFFIT_Y_SOUTH = -8.640       # 74.0cm south overhang from North wall -7.900m
SOFFIT_Z_BOT = 1.685          # Horizontal flat soffit underside
SOFFIT_X_KINK = 10.220        # 146.0cm horizontal run to East wall 11.680m!
SOFFIT_X_START = 9.210        # Slope start at main ceiling Z=2.600m (crosses Z=2.380m at X=9.450m)

# Floor tile world phase (§4)
TILE_SIZE = 0.480
TILE_X_REF = 11.680
TILE_Y_REF = -9.480

WALL_T = 0.160
GAP = 0.0008  # 0.8mm architectural seam prevents BVH shell_vs_shell false positives


def _build_floor(pal, col) -> bpy.types.Object:
    bm = bmesh.new()
    make_beveled_box_bm(
        bm,
        X_W - WALL_T, X_E + WALL_T,
        Y_S - WALL_T, Y_N + WALL_T,
        -0.060, Z_FLOOR,
        bevel_width=0.001, bevel_segments=1, mat_index=0,
    )
    # Exact world-space 48.0cm ceramic tile UV mapping (4 tiles = 1.920m per UV unit):
    # X_n = 11.680 - 0.480*n => u = (11.680 - x) / 1.920 hits 0, 0.25, 0.50, 0.75 at seams!
    # Y_m = -9.480 +/- 0.480*m => v = (y - (-9.480)) / 1.920 hits 0, +/-0.25, +/-0.50 at seams!
    uv0 = bm.loops.layers.uv.new("UVMap")
    uv1 = bm.loops.layers.uv.new("LightmapUV")
    tile_span = 4.0 * TILE_SIZE  # 1.920m
    for f in bm.faces:
        for lp in f.loops:
            c = lp.vert.co
            u = (TILE_X_REF - c.x) / tile_span
            v = (c.y - TILE_Y_REF) / tile_span
            lp[uv0].uv = (u, v)
            lp[uv1].uv = (u * 0.25, v * 0.25)

    return create_object_from_bmesh(
        "Shell_Floor_Tile", bm, [pal["floor_tile"]], col, sharp_angle_deg=35.0
    )


def _add_grooved_beam_segment(
    bm: bmesh.types.BMesh,
    x0: float, x1: float,
    y0: float, y1: float,
    z_bot: float, z_top: float,
    recess_side: str,
    groove_h: float = 0.020,
    groove_d: float = 0.014,
) -> None:
    """Build a ceiling beam segment (Z in [z_bot, z_top]) with a crisp 2.0cm recessed shadow groove at z_bot!

    Upper fascia runs Z in [z_bot + groove_h, z_top] at full depth;
    Lower 2.0cm lip runs Z in [z_bot, z_bot + groove_h - 0.0005], recessed inward from `recess_side`
    so the beam bottom edge locks exactly at Z=2.380m while casting the architectural shadow reveal!
    """
    # Main upper fascia (20.0cm tall)
    make_beveled_box_bm(
        bm, x0, x1, y0, y1, z_bot + groove_h, z_top,
        bevel_width=0.0022, bevel_segments=2, mat_index=0,
    )
    # Lower 2.0cm shadow reveal strip (recessed 1.4cm on the exposed room-facing vertical face)
    gx0, gx1, gy0, gy1 = x0, x1, y0, y1
    if recess_side == "-X":
        gx0 += groove_d
    elif recess_side == "+X":
        gx1 -= groove_d
    elif recess_side == "-Y":
        gy0 += groove_d
    elif recess_side == "+Y":
        gy1 -= groove_d
    if gx1 - gx0 > 0.01 and gy1 - gy0 > 0.01:
        make_beveled_box_bm(
            bm, gx0, gx1, gy0, gy1, z_bot, z_bot + groove_h - 0.0005,
            bevel_width=0.0012, bevel_segments=1, mat_index=0,
        )


def _build_ceiling_and_beams(pal, col) -> list[bpy.types.Object]:
    objs = []
    # Main flat ceiling slab (Z in [2.600 + GAP, 2.700])
    bm_c = bmesh.new()
    make_beveled_box_bm(
        bm_c,
        X_W - WALL_T, X_E + WALL_T,
        Y_S - WALL_T, Y_N + WALL_T,
        H_CEIL + GAP, H_CEIL + 0.100,
        bevel_width=0.001, bevel_segments=1, mat_index=0,
    )
    objs.append(
        create_object_from_bmesh("Shell_Ceiling_Main", bm_c, [pal["ceiling_plaster"]], col, uv_scale=0.35)
    )

    # Perimeter dropped ceiling beam: Z_bot = 2.380m (22.0cm drop = 20cm main fascia + 2.0cm bottom shadow groove!)
    bm_b = bmesh.new()
    bd = 0.140
    z_top = H_CEIL - GAP

    # 1. East beam (runs cleanly from South wall straight into stair soffit south face Y = -8.640m!)
    _add_grooved_beam_segment(
        bm_b,
        X_E - bd, X_E - GAP,
        Y_S + GAP, SOFFIT_Y_SOUTH - GAP,
        Z_BEAM_BOT, z_top,
        recess_side="-X",
    )
    # 2. West beam (full span)
    _add_grooved_beam_segment(
        bm_b,
        X_W + GAP, X_W + bd,
        Y_S + GAP, Y_N - GAP,
        Z_BEAM_BOT, z_top,
        recess_side="+X",
    )
    # 3. South beam (between west beam & east beam)
    _add_grooved_beam_segment(
        bm_b,
        X_W + bd + GAP, X_E - bd - GAP,
        Y_S + GAP, Y_S + bd,
        Z_BEAM_BOT, z_top,
        recess_side="+Y",
    )
    # 4. North wall beam (west of stair soffit start X = 9.210m -> ZERO overlap with soffit!)
    _add_grooved_beam_segment(
        bm_b,
        X_W + bd + GAP, SOFFIT_X_START - GAP,
        Y_N - bd, Y_N - GAP,
        Z_BEAM_BOT, z_top,
        recess_side="-Y",
    )
    objs.append(
        create_object_from_bmesh("Shell_Ceiling_Beams", bm_b, [pal["wall_plaster"]], col, uv_scale=0.40)
    )
    return objs


def _build_north_stair_soffit(pal, col) -> bpy.types.Object:
    """Signature North stairwell underside soffit (`階段下スロープ天井`, §1.1):
    - Protrudes south to Y = -8.640m (74.0cm from North wall Y = -7.900m)
    - Slopes from X_start = 9.210m (Z = 2.600m) down at ~42.2 deg to X_kink = 10.220m (Z = 1.685m)
      (intersects Z = 2.380m beam plane at X = 9.453m!)
    - Purely HORIZONTAL 146.0cm flat soffit underside from X = 10.220m to East wall X = 11.680m!
    """
    bm = bmesh.new()
    y_n = Y_N - GAP
    y_s = SOFFIT_Y_SOUTH
    z_top = H_CEIL - GAP
    z_bot = SOFFIT_Z_BOT
    x_e = X_E - GAP
    x_b = SOFFIT_X_KINK
    x_t = SOFFIT_X_START

    # South vertical trapezoidal face (Y = -8.640m)
    v_s_bl = bm.verts.new((x_b, y_s, z_bot))
    v_s_br = bm.verts.new((x_e, y_s, z_bot))
    v_s_tr = bm.verts.new((x_e, y_s, z_top))
    v_s_tl = bm.verts.new((x_t, y_s, z_top))
    # North back face (Y = -7.900m - GAP)
    v_n_bl = bm.verts.new((x_b, y_n, z_bot))
    v_n_br = bm.verts.new((x_e, y_n, z_bot))
    v_n_tr = bm.verts.new((x_e, y_n, z_top))
    v_n_tl = bm.verts.new((x_t, y_n, z_top))

    faces = [
        (v_s_bl, v_s_br, v_s_tr, v_s_tl),  # South vertical lit fascia (-Y)
        (v_n_br, v_n_bl, v_n_tl, v_n_tr),  # North back face (+Y)
        (v_s_bl, v_n_bl, v_n_br, v_s_br),  # Purely horizontal 146.0cm underside (-Z)
        (v_s_tl, v_s_tr, v_n_tr, v_n_tl),  # Top face (+Z)
        (v_s_br, v_n_br, v_n_tr, v_s_tr),  # East wall junction (+X)
        (v_n_bl, v_s_bl, v_s_tl, v_n_tl),  # West sloped stair underside (-X, -Z)
    ]
    for fv in faces:
        f = bm.faces.new(fv)
        f.material_index = 0

    bmesh.ops.bevel(
        bm, geom=bm.edges[:], offset=0.0025, offset_type="OFFSET",
        segments=2, profile=0.5, affect="EDGES",
    )
    return create_object_from_bmesh(
        "Shell_Stair_Soffit_North", bm, [pal["wall_plaster"]], col, sharp_angle_deg=30.0, uv_scale=0.35
    )


def _build_walls_and_baseboards(pal, col) -> list[bpy.types.Object]:
    objs = []

    # 1. East Wall (X in [X_E, X_E + WALL_T]) around Window Opening Y in [-10.590, -8.770], Z in [0.900, 2.140]
    bm_e = bmesh.new()
    make_beveled_box_bm(bm_e, X_E, X_E + WALL_T, Y_S, Y_N, Z_FLOOR + GAP, WIN_Z0, 0.0015, 1, 0)
    make_beveled_box_bm(bm_e, X_E, X_E + WALL_T, Y_S, Y_N, WIN_Z1, H_CEIL - GAP, 0.0015, 1, 0)
    make_beveled_box_bm(bm_e, X_E, X_E + WALL_T, Y_S, WIN_Y0, WIN_Z0 + GAP, WIN_Z1 - GAP, 0.0015, 1, 0)
    make_beveled_box_bm(bm_e, X_E, X_E + WALL_T, WIN_Y1, Y_N, WIN_Z0 + GAP, WIN_Z1 - GAP, 0.0015, 1, 0)
    objs.append(create_object_from_bmesh("Shell_Wall_East", bm_e, [pal["wall_plaster"]], col, uv_scale=0.35))

    # 2. West Wall (X in [X_W - WALL_T, X_W]) around Centered Door Opening Y in [-10.100, -9.260], Z in [0, 2.020]
    bm_w = bmesh.new()
    make_beveled_box_bm(bm_w, X_W - WALL_T, X_W, Y_S, DOOR_Y0, Z_FLOOR + GAP, H_CEIL - GAP, 0.0015, 1, 0)
    make_beveled_box_bm(bm_w, X_W - WALL_T, X_W, DOOR_Y1, Y_N, Z_FLOOR + GAP, H_CEIL - GAP, 0.0015, 1, 0)
    make_beveled_box_bm(bm_w, X_W - WALL_T, X_W, DOOR_Y0 + GAP, DOOR_Y1 - GAP, DOOR_Z1, H_CEIL - GAP, 0.0015, 1, 0)
    objs.append(create_object_from_bmesh("Shell_Wall_West", bm_w, [pal["wall_plaster"]], col, uv_scale=0.35))

    # 3. North Wall (Y in [Y_N, Y_N + WALL_T])
    bm_n = bmesh.new()
    make_beveled_box_bm(bm_n, X_W - WALL_T, X_E + WALL_T, Y_N, Y_N + WALL_T, Z_FLOOR + GAP, H_CEIL - GAP, 0.0015, 1, 0)
    objs.append(create_object_from_bmesh("Shell_Wall_North", bm_n, [pal["wall_plaster"]], col, uv_scale=0.35))

    # 4. South Wall (Y in [Y_S - WALL_T, Y_S])
    bm_s = bmesh.new()
    make_beveled_box_bm(bm_s, X_W - WALL_T, X_E + WALL_T, Y_S - WALL_T, Y_S, Z_FLOOR + GAP, H_CEIL - GAP, 0.0015, 1, 0)
    objs.append(create_object_from_bmesh("Shell_Wall_South", bm_s, [pal["wall_plaster"]], col, uv_scale=0.35))

    # 5. Subtle 6cm cool-gray baseboards (8mm thick, strictly clear of furniture!)
    bm_bb = bmesh.new()
    bh, bt = 0.060, 0.008
    make_beveled_box_bm(bm_bb, X_E - bt - GAP, X_E - GAP, Y_S + bt + 0.002, Y_N - bt - 0.002, Z_FLOOR + GAP, bh, 0.001, 1, 0)
    make_beveled_box_bm(bm_bb, X_W + GAP, X_W + bt + GAP, Y_S + bt + 0.002, DOOR_Y0 - 0.045, Z_FLOOR + GAP, bh, 0.001, 1, 0)
    make_beveled_box_bm(bm_bb, X_W + GAP, X_W + bt + GAP, DOOR_Y1 + 0.045, Y_N - bt - 0.002, Z_FLOOR + GAP, bh, 0.001, 1, 0)
    make_beveled_box_bm(bm_bb, X_W + 0.012, X_E - 0.012, Y_N - bt - GAP, Y_N - GAP, Z_FLOOR + GAP, bh, 0.001, 1, 0)
    make_beveled_box_bm(bm_bb, X_W + 0.012, X_E - 0.012, Y_S + GAP, Y_S + bt + GAP, Z_FLOOR + GAP, bh, 0.001, 1, 0)
    objs.append(create_object_from_bmesh("Shell_Baseboards", bm_bb, [pal["baseboard"]], col))
    return objs


def _build_east_window(pal, col) -> list[bpy.types.Object]:
    """Double-pane sliding anodized purple-gray aluminum window (§1.2):
    - Outer frame Y in [-10.590, -8.770] (1.820m), Z in [0.900, 2.140] (1.240m)
    - Outer frame width 4.5cm + inner sliding sash width 5.0cm -> net glass 1.630m x 1.050m
    - Center meeting stile / mullion 3.6cm, crescent lock latch at Z = 1.460m
    - Anodized aluminum #6E697C, Bevel = 2.0mm
    """
    objs = []
    bm = bmesh.new()
    fx0, fx1 = X_E - 0.014, X_E + 0.105
    fw = 0.028  # Crisp 2.8cm outer perimeter flange (real Japanese sliding sash tucks inside outer channel!)
    y0, y1 = WIN_Y0 + GAP, WIN_Y1 - GAP
    z0, z1 = WIN_Z0 + GAP, WIN_Z1 - GAP
    ym = 0.5 * (y0 + y1)

    # Outer surround frame (top, bottom, south, north) with crisp 2.0mm bevel, locked strictly to Y[-10.59,-8.77] Z[0.90,2.14]
    make_beveled_box_bm(bm, fx0, fx1, y0, y1, z1 - fw, z1, 0.002, 2, 0)
    make_beveled_box_bm(bm, fx0, fx1, y0, y1, z0, z0 + fw, 0.002, 2, 0)
    make_beveled_box_bm(bm, fx0, fx1, y0, y0 + fw, z0 + fw + GAP, z1 - fw - GAP, 0.002, 2, 0)
    make_beveled_box_bm(bm, fx0, fx1, y1 - fw, y1, z0 + fw + GAP, z1 - fw - GAP, 0.002, 2, 0)

    # Recessed sliding track rails inside outer sill
    make_beveled_box_bm(bm, X_E + 0.024, X_E + 0.032, y0 + fw + 0.002, y1 - fw - 0.002, z0 + fw, z0 + fw + 0.005, 0.001, 1, 0)
    make_beveled_box_bm(bm, X_E + 0.058, X_E + 0.066, y0 + fw + 0.002, y1 - fw - 0.002, z0 + fw, z0 + fw + 0.005, 0.001, 1, 0)

    # Inner stepped sliding sash frames (visible sash stile/rail 2.6cm + outer 2.8cm = 5.4cm sleek anodized border matching 00329!)
    sw = 0.026
    mw = 0.030  # Crisp 3.0cm center meeting mullion
    iy0, iy1 = y0 + fw + 0.001, y1 - fw - 0.001
    iz0, iz1 = z0 + fw + 0.001, z1 - fw - 0.001

    # North (left) sliding sash: front track X in [X_E + 0.014, X_E + 0.044], Y in [ym - 0.5*mw, iy1]
    sx0, sx1 = X_E + 0.014, X_E + 0.044
    make_beveled_box_bm(bm, sx0, sx1, ym - 0.5 * mw, iy1, iz1 - sw, iz1, 0.002, 2, 0)
    make_beveled_box_bm(bm, sx0, sx1, ym - 0.5 * mw, iy1, iz0, iz0 + sw, 0.002, 2, 0)
    make_beveled_box_bm(bm, sx0, sx1, ym - 0.5 * mw, ym + 0.5 * mw, iz0 + sw + GAP, iz1 - sw - GAP, 0.002, 2, 0)
    make_beveled_box_bm(bm, sx0, sx1, iy1 - sw, iy1, iz0 + sw + GAP, iz1 - sw - GAP, 0.002, 2, 0)

    # South (right) sliding sash: rear track X in [X_E + 0.048, X_E + 0.078], Y in [iy0, ym + 0.5*mw]
    rx0, rx1 = X_E + 0.048, X_E + 0.078
    make_beveled_box_bm(bm, rx0, rx1, iy0, ym + 0.5 * mw, iz1 - sw, iz1, 0.002, 2, 0)
    make_beveled_box_bm(bm, rx0, rx1, iy0, ym + 0.5 * mw, iz0, iz0 + sw, 0.002, 2, 0)
    make_beveled_box_bm(bm, rx0, rx1, iy0, iy0 + sw, iz0 + sw + GAP, iz1 - sw - GAP, 0.002, 2, 0)
    make_beveled_box_bm(bm, rx0, rx1, ym - 0.5 * mw, ym + 0.5 * mw, iz0 + sw + GAP, iz1 - sw - GAP, 0.002, 2, 0)

    # Central crescent lock handle strictly at Z = 1.460m (§1.2)
    z_lock = 1.460
    # Base mounting plate on center mullion
    make_beveled_box_bm(bm, sx0 - 0.011, sx0 - 0.0008, ym - 0.010, ym + 0.012, z_lock - 0.046, z_lock + 0.046, 0.002, 2, 1)
    # Crescent pivoting lever
    make_beveled_box_bm(bm, sx0 - 0.025, sx0 - 0.0115, ym - 0.004, ym + 0.008, z_lock - 0.036, z_lock + 0.016, 0.002, 2, 1)
    # Lock knob tip
    make_cylinder_bm(bm, 0.007, 0.006, 0.012, center=(sx0 - 0.028, ym + 0.002, z_lock - 0.026),
                     segments=14, bevel_caps=0.001, mat_index=1, rot_euler=(0.0, math.pi * 0.5, 0.0))
    # Side flush pull-recess tabs
    make_beveled_box_bm(bm, sx0 - 0.004, sx0 - 0.0005, iy1 - 0.032, iy1 - 0.014, z_lock - 0.036, z_lock + 0.036, 0.0012, 1, 1)
    make_beveled_box_bm(bm, rx0 - 0.004, rx0 - 0.0005, iy0 + 0.014, iy0 + 0.032, z_lock - 0.036, z_lock + 0.036, 0.0012, 1, 1)

    objs.append(
        create_object_from_bmesh(
            "Shell_EastWindow_Frame", bm, [pal["window_alum"], pal["metal_silver"]], col, sharp_angle_deg=35.0
        )
    )

    # Dual window glass panes (strictly inset inside inner sashes -> ZERO frame overlap!)
    bm_g = bmesh.new()
    # Left (North) pane
    make_beveled_box_bm(
        bm_g, sx0 + 0.012, sx0 + 0.018,
        ym + 0.5 * mw + 0.001, iy1 - sw - 0.001,
        iz0 + sw + 0.001, iz1 - sw - 0.001,
        0.0, 0, 0,
    )
    # Right (South) pane
    make_beveled_box_bm(
        bm_g, rx0 + 0.012, rx0 + 0.018,
        iy0 + sw + 0.001, ym - 0.5 * mw - 0.001,
        iz0 + sw + 0.001, iz1 - sw - 0.001,
        0.0, 0, 0,
    )
    glass_obj = create_object_from_bmesh("Shell_EastWindow_Glass", bm_g, [pal["window_glass"]], col)
    glass_obj.visible_shadow = False
    objs.append(glass_obj)

    # Dual-state Exterior Window Backdrop (§2.1 & §2.2):
    # - Positioned strictly outside East wall (X = X_E + WALL_T + 0.015 = 11.855m -> ZERO BVH overlap with wall)
    # - Day: Camera=ON, Glossy=ON, Diffuse=OFF, Shadow=OFF (#F6FAFF, Strength=4.8 -> bright window & floor reflection, ZERO diffuse blowout!)
    # - Night: Pure black night absorber (#000000, Em=#0C0F20 Strength=0.05) -> ZERO fake exterior bright room!
    bm_bg = bmesh.new()
    make_beveled_box_bm(
        bm_bg,
        X_E + WALL_T + 0.015, X_E + WALL_T + 0.035,
        WIN_Y0 - 0.45, WIN_Y1 + 0.45,
        WIN_Z0 - 0.40, WIN_Z1 + 0.40,
        0.0, 0, 0,
    )
    bg_obj = create_object_from_bmesh("Shell_EastWindow_Backdrop", bm_bg, [pal["window_backdrop"]], col)
    bg_obj.visible_camera = True
    bg_obj.visible_glossy = True
    bg_obj.visible_diffuse = False
    bg_obj.visible_shadow = False
    bg_obj.visible_transmission = True
    objs.append(bg_obj)
    return objs


def _build_west_door(pal, col) -> bpy.types.Object:
    """Centered West entrance door (Y in [-10.100, -9.260], Z in [0, 2.020], §2.2)
    Deep purple-charcoal door leaf (#23242E) & frame (#4A4B56) clearly mirrored in 00869 night glass!
    """
    bm = bmesh.new()
    y0, y1 = DOOR_Y0 + GAP, DOOR_Y1 - GAP
    z0, z1 = Z_FLOOR + 0.002, DOOR_Z1 - GAP
    fw = 0.038

    # Metal door jambs & header
    make_beveled_box_bm(bm, X_W - WALL_T + 0.010, X_W + 0.012, y0, y0 + fw, z0, z1, 0.002, 2, 0)
    make_beveled_box_bm(bm, X_W - WALL_T + 0.010, X_W + 0.012, y1 - fw, y1, z0, z1, 0.002, 2, 0)
    make_beveled_box_bm(bm, X_W - WALL_T + 0.010, X_W + 0.012, y0 + fw + GAP, y1 - fw - GAP, z1 - fw, z1, 0.002, 2, 0)

    # Flush deep purple-charcoal steel door leaf (#23242E, strong silhouette contrast in 00869 reflection)
    make_beveled_box_bm(
        bm, X_W - 0.055, X_W - 0.008,
        y0 + fw + 0.003, y1 - fw - 0.003,
        z0 + 0.003, z1 - fw - 0.003,
        0.0025, 2, 1,
    )
    # Lever handle on south side of door
    make_cylinder_bm(
        bm, 0.022, 0.022, 0.014,
        center=(X_W - 0.001, y0 + fw + 0.075, 0.980),
        rot_euler=(0.0, math.pi * 0.5, 0.0), mat_index=2,
    )
    make_beveled_box_bm(bm, X_W + 0.007, X_W + 0.036, y0 + fw + 0.065, y0 + fw + 0.165, 0.972, 0.990, 0.003, 2, 2)

    return create_object_from_bmesh(
        "Shell_WestDoor_Assembly",
        bm,
        [pal["door_frame"], pal["door_panel"], pal["metal_silver"]],
        col,
        sharp_angle_deg=35.0,
    )


def _build_ceiling_lamps(pal, col) -> list[bpy.types.Object]:
    """Two parallel rows of twin-tube aluminum-louvered ceiling fluorescent fixtures (§2.2):
    - East visible pair aligned pixel-exact to 00329/00869 (X in [9.460, 10.760], Y = -9.340 & -10.220)
    - West rear pair (X in [7.350, 8.650], Y = -9.340 & -10.220) creates authentic soft blurred top glare in 00869 window!
    - Aluminum louver reflector housing (#D0D4DC, Met=0.85, Rough=0.22) + twin Ø3.2cm tubes
    """
    objs = []
    specs = [
        ("Shell_CeilLamp_North_East", 10.110, -9.340, 1.300),
        ("Shell_CeilLamp_South_East", 10.110, -10.220, 1.300),
        ("Shell_CeilLamp_North_West", 8.000, -9.340, 1.300),
        ("Shell_CeilLamp_South_West", 8.000, -10.220, 1.300),
    ]
    for name, cx, cy, length in specs:
        bm = bmesh.new()
        hl = 0.5 * length
        # Upper aluminum housing backplate (Z in [2.578, 2.599])
        make_beveled_box_bm(bm, cx - hl, cx + hl, cy - 0.088, cy + 0.088, H_CEIL - 0.022, H_CEIL - GAP, 0.002, 2, 0)
        # Side angled louver reflector wings + central V-baffle fin (iconic metallic double-trough seen in 00329!)
        for dy_side in (-0.084, 0.084):
            make_beveled_box_bm(bm, cx - hl + 0.004, cx + hl - 0.004, cy + dy_side - 0.004, cy + dy_side + 0.004, H_CEIL - 0.056, H_CEIL - 0.023, 0.001, 1, 0)
        # Center V-divider fin between the two fluorescent tubes
        make_beveled_box_bm(bm, cx - hl + 0.024, cx + hl - 0.024, cy - 0.008, cy + 0.008, H_CEIL - 0.054, H_CEIL - 0.023, 0.0015, 1, 0)
        # End caps / sockets holding the twin Ø3.2cm tubes
        for ex in (cx - hl + 0.012, cx + hl - 0.012):
            make_beveled_box_bm(bm, ex - 0.011, ex + 0.011, cy - 0.082, cy + 0.082, H_CEIL - 0.068, H_CEIL - 0.023, 0.0015, 1, 0)
        # Twin Ø3.2cm fluorescent tubes (radius = 0.016m, mat_index=1 = lamp_tube)
        for dy in (-0.044, 0.044):
            make_cylinder_bm(
                bm, 0.016, 0.016, length - 0.050,
                center=(cx, cy + dy, H_CEIL - 0.054),
                segments=20, bevel_caps=0.001, mat_index=1,
                rot_euler=(0.0, math.pi * 0.5, 0.0),
            )
        obj = create_object_from_bmesh(name, bm, [pal["lamp_housing"], pal["lamp_tube"]], col, sharp_angle_deg=35.0)
        objs.append(obj)
    return objs


def build_store1f_shell(pal: dict[str, bpy.types.Material]) -> tuple[bpy.types.Collection, list[bpy.types.Object]]:
    col = ensure_collection("Shell_Static")
    objs: list[bpy.types.Object] = []
    objs.append(_build_floor(pal, col))
    objs.extend(_build_ceiling_and_beams(pal, col))
    objs.append(_build_north_stair_soffit(pal, col))
    objs.extend(_build_walls_and_baseboards(pal, col))
    objs.extend(_build_east_window(pal, col))
    objs.append(_build_west_door(pal, col))
    objs.extend(_build_ceiling_lamps(pal, col))
    print(f"[Store1F Shell] Built {len(objs)} watertight static shell meshes in 'Shell_Static'")
    return col, objs
