"""P2.2 (`ext_283`) v42 Gate 1 Pure White-Model Architectural Details.

Authority:
  - D:/283_World/docs/step0/ext283_r6_dimension_reset_handover.md (§5.9 v42 Final Spec)
  - D:/283_World/docs/step0/v40_refs/ext283_floorplans_v42.png

Key v42 White-Model Details (STRICTLY monochromatic neutral clay; ZERO textures/foliage):
  1. Raised +30 cm North Loft Terracotta Hat (Z_crown=9.740, Z_eave=9.040/8.920) matching 0384 trapezoid silhouette.
  2. Complete L-Shaped Rooftop RF matching 11 official rooftop photos:
     - L-shaped perimeter drip fascia + white dwarf parapet wall + grey-blue coping cap;
     - L-shaped gridded rooftop tile deck placeholder ("橙砖占位");
     - Slanted-brace perimeter safety railing with concrete plinth bases ("斜撑护栏");
     - East 0551 stairhouse penthouse (west steel door + north red fire-hose box + downspout + south maintenance ladder);
     - 3 large vertical HVAC chillers on concrete plinth south of penthouse (100% hidden from street);
     - 2 west-side rooftop AC outdoor units.
  3. 3F Full-Length Red-Wood Balcony running continuously south to Y = -12.290 m and turning East
     to connect seamlessly with 3F SW Terrace (+6.20 m) + 3F 16:9 story billboard frame on recessed south wall.
  4. 2F Micro-Stepped NW/West Red-Wood Balcony (tucked 15 cm inside 3F to X_BAL2_W = -4.053) +
     continuous full-length 2F West walkway wrapping SW corner into 2F SW Terrace with metal safety railing +
     2F Outer Inverted-E Frame (columns outside, window bays hollowed out) + 4 calibrated sconces + 3 pendants +
     2F & 3F SE 65 cm maintenance balconies.
  5. Drainage pipes adapted cleanly to v42 2F micro-step chamfer (0.0 mm BVH).
  6. 3F NW AC unit & parabolic BS dish.
  7. Updated 1F/2F signage & awning white-model boxes: chunky S02, tall thick S08 (Z=2.75..4.70 m),
     S09, and S10 pressed cleanly below 2F walkway slab underside (Z=1.15..3.05 m, 0.0 mm BVH).
"""

from __future__ import annotations

import math
import bmesh
import bpy
from mathutils import Vector

from .coords import C
from .gate1b_details import (
    _add_beveled_clapboard_course_bm,
    _add_pipe_run_bm,
    _add_rect_ribbon_bm,
    _add_sloped_awning_bm,
    _left_norm_2d,
    _offset_open_polyline_left,
)
from .mesh_utils import (
    add_box,
    add_box_bm,
    add_cyl_bm,
    add_prism_x,
    add_prism_z,
    create_mesh_object,
)

GAP = 0.003


# =============================================================================
# 1. RAISED +30 CM NORTH RED-TILE HAT + L-SHAPED PARAPET & COPING
# =============================================================================
def build_roof_system_v42(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[str]:
    names: list[str] = []
    mat_tile = pal["clay_roof_tile"]
    mat_drip = pal["clay_trim"]
    mat_parapet = pal["clay_wall"]
    mat_coping = pal["clay_step"]

    e_ov = 0.200
    z_drip0 = C.ROOF_DRIP_Z0          # 9.180
    z_drip1 = C.ROOF_RIM_Z0 - 0.002   # 9.298

    # 1A. L-Shaped Perimeter Drip Fascia Skirt (strictly >= 3 mm outside exterior walls!)
    bm_drip = bmesh.new()
    # West edge along 3F main body (Y[SET3_Y - 0.100, Y_N + 0.100])
    add_box_bm(bm_drip, (C.X_W - 0.100, C.SET3_Y - 0.100, z_drip0), (C.X_W - GAP, C.Y_N + 0.100, z_drip1))
    # SW setback recessed south edge (X[X_W, SET_X - 0.100], Y[SET3_Y - 0.100, SET3_Y - GAP])
    add_box_bm(bm_drip, (C.X_W, C.SET3_Y - 0.100, z_drip0), (C.SET_X - 0.100, C.SET3_Y - GAP, z_drip1))
    # SW setback east return edge (X[SET_X - 0.100, SET_X - GAP], Y[Y_S - 0.100, SET3_Y - GAP])
    add_box_bm(bm_drip, (C.SET_X - 0.100, C.Y_S - 0.100, z_drip0), (C.SET_X - GAP, C.SET3_Y - GAP, z_drip1))
    # Main south edge (X[SET_X, X_E], Y[Y_S - 0.100, Y_S - GAP])
    add_box_bm(bm_drip, (C.SET_X, C.Y_S - 0.100, z_drip0), (C.X_E, C.Y_S - GAP, z_drip1))
    # East edge (Y[Y_S - 0.100, Y_ROOF_TOP], X[X_E + GAP, X_E + 0.100])
    add_box_bm(bm_drip, (C.X_E + GAP, C.Y_S - 0.100, z_drip0), (C.X_E + 0.100, C.Y_ROOF_TOP, z_drip1))
    # NW corner north edge (X[X_W, LOFT3F_X0 - 0.100], Y[Y_N + GAP, Y_N + 0.100])
    add_box_bm(bm_drip, (C.X_W, C.Y_N + GAP, z_drip0), (C.LOFT3F_X0 - 0.100, C.Y_N + 0.100, z_drip1))
    # Loft west cheek edge (X[LOFT3F_X0 - 0.100, LOFT3F_X0 - GAP], Y[Y_N + GAP, Y_ROOF_TOP])
    add_box_bm(bm_drip, (C.LOFT3F_X0 - 0.100, C.Y_N + GAP, z_drip0), (C.LOFT3F_X0 - GAP, C.Y_ROOF_TOP, z_drip1))
    create_mesh_object("Gate1B_Roof_DripFascia", bm_drip, [mat_drip], col, uv_scale=0.35)
    names.append("Gate1B_Roof_DripFascia")

    # 1B. L-Shaped White Dwarf Parapet Wall (Z = 9.263..9.720) + Grey-Blue Coping Cap (Z = 9.722..9.780)
    #     Notched cleanly on East penthouse span Y[-7.905, -4.675] so inner X stays >= 11.684 (+8 mm clear of 0551 penthouse!)
    pt = 0.240
    z_p0, z_p1 = C.H_TOP + GAP, C.H_TOP + 0.460       # 9.263..9.720
    z_c0, z_c1 = z_p1 + 0.002, z_p1 + 0.062           # 9.722..9.782

    bm_par = bmesh.new()
    # West parapet (X[X_W, X_W + pt], Y[SET3_Y, Y_N])
    add_box_bm(bm_par, (C.X_W, C.SET3_Y, z_p0), (C.X_W + pt, C.Y_N, z_p1), mat_index=0)
    # SW setback south parapet (X[X_W + pt, SET_X], Y[SET3_Y, SET3_Y + pt])
    add_box_bm(bm_par, (C.X_W + pt + 0.001, C.SET3_Y, z_p0), (C.SET_X, C.SET3_Y + pt, z_p1), mat_index=0)
    # SW setback east-return parapet (X[SET_X, SET_X + pt], Y[Y_S, SET3_Y + pt])
    add_box_bm(bm_par, (C.SET_X + 0.001, C.Y_S, z_p0), (C.SET_X + pt, C.SET3_Y + pt, z_p1), mat_index=0)
    # Main south parapet (X[SET_X + pt, X_E], Y[Y_S, Y_S + pt])
    add_box_bm(bm_par, (C.SET_X + pt + 0.001, C.Y_S, z_p0), (C.X_E, C.Y_S + pt, z_p1), mat_index=0)
    # East south parapet (Y[Y_S + pt, -7.906], X[X_E - pt, X_E])
    add_box_bm(bm_par, (C.X_E - pt, C.Y_S + pt + 0.001, z_p0), (C.X_E, -7.906, z_p1), mat_index=0)
    # East penthouse bypass slim parapet (Y[-7.905, -4.675], X[11.684, X_E]) -> +8 mm clear of penthouse 11.676!
    add_box_bm(bm_par, (11.684, -7.905, z_p0), (C.X_E, -4.675, z_p1), mat_index=0)
    # East north parapet (Y[-4.674, Y_N - 0.002], X[X_E - pt, X_E]) -> clears NorthRedTileHat & GableBarge_E (Y >= Y_N+0.003)!
    add_box_bm(bm_par, (C.X_E - pt, -4.674, z_p0), (C.X_E, C.Y_N - 0.002, z_p1), mat_index=0)
    # North dwarf parapet behind raised loft hat + NW corner (X[X_W + pt, X_E - pt], Y[Y_N - pt, Y_N - 0.002])
    add_box_bm(bm_par, (C.X_W + pt + 0.001, C.Y_N - pt, z_p0), (C.X_E - pt - 0.001, C.Y_N - 0.002, z_p1), mat_index=0)

    # Proud grey-blue metal coping cap (+2 cm lip each side) along L-shaped parapet
    lip = 0.022
    add_box_bm(bm_par, (C.X_W - lip, C.SET3_Y - lip, z_c0), (C.X_W + pt + lip, C.Y_N + lip, z_c1), mat_index=1)
    add_box_bm(bm_par, (C.X_W + pt + lip + 0.001, C.SET3_Y - lip, z_c0), (C.SET_X - lip, C.SET3_Y + pt + lip, z_c1), mat_index=1)
    add_box_bm(bm_par, (C.SET_X - lip + 0.001, C.Y_S - lip, z_c0), (C.SET_X + pt + lip, C.SET3_Y + pt + lip, z_c1), mat_index=1)
    add_box_bm(bm_par, (C.SET_X + pt + lip + 0.001, C.Y_S - lip, z_c0), (C.X_E + lip, C.Y_S + pt + lip, z_c1), mat_index=1)
    add_box_bm(bm_par, (C.X_E - pt - lip, C.Y_S + pt + lip + 0.001, z_c0), (C.X_E + lip, -7.906, z_c1), mat_index=1)
    add_box_bm(bm_par, (11.682, -7.905, z_c0), (C.X_E + lip, -4.675, z_c1), mat_index=1)
    add_box_bm(bm_par, (C.X_E - pt - lip, -4.674, z_c0), (C.X_E + lip, C.Y_N - 0.002, z_c1), mat_index=1)
    # North coping on NW corner only (east of LOFT3F_X0 meets the raised red-tile hat!)
    add_box_bm(bm_par, (C.X_W + pt + lip + 0.001, C.Y_N - pt - lip, z_c0), (C.LOFT3F_X0 - e_ov - 0.004, C.Y_N + lip, z_c1), mat_index=1)
    # South-facing coping strip behind the raised red-tile hat (X[LOFT3F_X0 - e_ov, X_E - pt - lip], Y[Y_N - pt - lip, Y_N - 0.002])
    add_box_bm(bm_par, (C.LOFT3F_X0 - e_ov, C.Y_N - pt - lip, z_c0), (C.X_E - pt - lip - 0.001, C.Y_N - 0.002, z_c1), mat_index=1)

    create_mesh_object("Gate1B_Roof_DwarfParapet", bm_par, [mat_parapet, mat_coping], col, uv_scale=0.35)
    names.append("Gate1B_Roof_DwarfParapet")

    # 1C. Raised +30 cm North Loft Terracotta Hat (matching BgModel_0384 West trapezoid silhouette!)
    #     Flat crown: X[LOFT3F_X0, X_E], Y[Y_N + GAP, Y_ROOF_TOP], Z[9.602, 9.740] (+7 mm clear above LoftAtticPlug!)
    #     Front 36 deg slope: Y[4.463 -> 5.424], Z_top[9.740 -> 9.040], Z_bot[9.615 -> 8.925]
    y_s0 = C.Y_ROOF_TOP + GAP     # 4.463
    y_s1 = C.Y_EAVE_N             # 5.424
    z_st0, z_st1 = C.ROOF_HAT_Z1, C.Z_EAVE_V42             # 9.740 -> 9.040 (+30 cm raised!)
    z_sb0, z_sb1 = 9.615, C.Z_EAVE_SOFFIT_V42 + 0.005      # 9.615 -> 8.925 (+18 mm clear above LoftAtticPlug!)
    slope_yz = [(y_s0, z_sb0), (y_s1, z_sb1), (y_s1, z_st1), (y_s0, z_st0)]

    bm_hat = bmesh.new()
    # Flat crown cap over LoftAtticPlug (Y[Y_N + GAP, Y_ROOF_TOP], Z[9.602, 9.740]) + slight ridge lip
    add_box_bm(bm_hat, (C.LOFT3F_X0, C.Y_N + GAP, 9.602), (C.X_E, C.Y_ROOF_TOP, z_st0))
    add_box_bm(bm_hat, (C.LOFT3F_X0, C.Y_N + GAP, z_st0), (C.X_E, C.Y_N + 0.140, z_st0 + 0.024))
    # Main sloped front terracotta slab
    vw = [bm_hat.verts.new((C.LOFT3F_X0, py, pz)) for py, pz in slope_yz]
    ve = [bm_hat.verts.new((C.X_E, py, pz)) for py, pz in slope_yz]
    bm_hat.faces.new(list(reversed(vw)))
    bm_hat.faces.new(ve)
    for k in range(4):
        nk = (k + 1) % 4
        bm_hat.faces.new((vw[k], ve[k], ve[nk], vw[nk]))

    # 36 raised Japanese standing tile ribs + 4 stepped tile courses across front slope
    dy_sl = y_s1 - y_s0
    dz_sl = z_st1 - z_st0
    l_sl = math.hypot(dy_sl, dz_sl)
    ny_up = -dz_sl / l_sl
    nz_up = dy_sl / l_sl
    rib_h, rib_w, n_ribs = 0.022, 0.036, 36
    for ri in range(n_ribs + 1):
        rx = C.LOFT3F_X0 + 0.05 + ri * ((C.X_E - C.LOFT3F_X0 - 0.10) / n_ribs)
        ryz = [
            (y_s0, z_st0),
            (y_s1, z_st1),
            (y_s1 + ny_up * rib_h, z_st1 + nz_up * rib_h),
            (y_s0 + ny_up * rib_h, z_st0 + nz_up * rib_h),
        ]
        rw = [bm_hat.verts.new((rx - rib_w * 0.5, py, pz)) for py, pz in ryz]
        re = [bm_hat.verts.new((rx + rib_w * 0.5, py, pz)) for py, pz in ryz]
        bm_hat.faces.new(list(reversed(rw)))
        bm_hat.faces.new(re)
        for k in range(4):
            nk = (k + 1) % 4
            bm_hat.faces.new((rw[k], re[k], re[nk], rw[nk]))
    for ci in (1, 2, 3):
        t = ci / 4.0
        yc = y_s0 + t * dy_sl
        zc = z_st0 + t * dz_sl
        add_box_bm(bm_hat, (C.LOFT3F_X0 + 0.01, yc - 0.012, zc), (C.X_E - 0.01, yc + 0.014, zc + 0.018))

    create_mesh_object("Gate1B_Roof_NorthRedTileHat", bm_hat, [mat_tile], col, uv_scale=0.35)
    names.append("Gate1B_Roof_NorthRedTileHat")

    # 1D. Trapezoid Gable End Bargeboards (West & East 20 cm overhangs matching 0384 trapezoid silhouette!)
    trapezoid_yz = [
        (C.Y_N + GAP, 9.302),
        (C.Y0_3F, 9.302),
        (y_s1, z_sb1),
        (y_s1, z_st1),
        (C.Y_ROOF_TOP, z_st0),
        (C.Y_N + GAP, z_st0),
    ]
    add_prism_x("Gate1B_Roof_GableBarge_W", C.LOFT3F_X0 - e_ov, C.LOFT3F_X0 - GAP, trapezoid_yz, mat_drip, col, uv_scale=0.35)
    add_prism_x("Gate1B_Roof_GableBarge_E", C.X_E + GAP, C.X_E + e_ov, trapezoid_yz, mat_drip, col, uv_scale=0.35)
    names.extend(["Gate1B_Roof_GableBarge_W", "Gate1B_Roof_GableBarge_E"])
    return names


# =============================================================================
# 2. COMPLETE L-SHAPED ROOFTOP RF (TILE DECK + SLANTED-BRACE RAIL + 0551 PENTHOUSE + 3 CHILLERS + 2 AC)
# =============================================================================
def build_rooftop_rf_v42(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[str]:
    names: list[str] = []
    mat_wall = pal["clay_wall"]
    mat_trim = pal["clay_trim"]
    mat_recess = pal["clay_recess"]
    mat_slab = pal["clay_slab"]
    mat_metal = pal["clay_metal"]
    mat_tile_deck = pal["clay_roof_deck"]
    mat_step = pal["clay_step"]

    # 2A. Seal flat roof deck over western stairwell shaft notch (X[6.478, 7.796], Y[-7.936, -4.646], Z[9.206, 9.260])
    add_box("Gate1B_Roof_StairWestCap", (6.478, -7.936, 9.206), (7.796, -4.646, C.H_TOP), mat_slab, col)
    names.append("Gate1B_Roof_StairWestCap")

    # 2B. L-Shaped Gridded Rooftop Tile Deck Placeholder ("橙砖占位", Z = 9.263..9.322)
    #     Base waterproof bed (9.263..9.308) + crisp 1.10 m square raised anti-slip tile plates (9.308..9.322)
    #     strictly inside L-shaped dwarf parapet & clear of 0551 penthouse (X>=7.796, Y[-7.904,-4.676])!
    bm_deck = bmesh.new()
    z_d0, z_d1, z_t1 = C.H_TOP + GAP, C.H_TOP + 0.048, C.H_TOP + 0.062  # 9.263..9.308..9.322
    # 4 clean non-overlapping L-shaped base deck rectangles
    deck_zones = [
        (C.X_W + 0.246, C.SET_X + 0.246, C.SET3_Y + 0.246, C.Y_N - 0.246),  # West-North wing
        (C.SET_X + 0.250, 7.792, C.Y_S + 0.246, C.Y_N - 0.246),             # Center-South full strip
        (7.796, C.X_E - 0.246, -4.670, C.Y_N - 0.246),                      # East North of penthouse
        (7.796, C.X_E - 0.246, C.Y_S + 0.246, -7.906),                      # East South of penthouse
    ]
    for x0, x1, y0, y1 in deck_zones:
        add_box_bm(bm_deck, (x0, y0, z_d0), (x1, y1, z_d1), mat_index=0)

    # Crisp square anti-slip tile grid plates (1.00 m pitch, 1.8 cm grout gap -> reads unmistakably as tile court!)
    tile_pitch = 1.00
    grout = 0.018
    for x0, x1, y0, y1 in deck_zones:
        gx = math.floor(x0 / tile_pitch) * tile_pitch
        while gx < x1:
            tx0 = max(x0 + 0.01, gx + grout * 0.5)
            tx1 = min(x1 - 0.01, gx + tile_pitch - grout * 0.5)
            if tx1 - tx0 > 0.12:
                gy = math.floor(y0 / tile_pitch) * tile_pitch
                while gy < y1:
                    ty0 = max(y0 + 0.01, gy + grout * 0.5)
                    ty1 = min(y1 - 0.01, gy + tile_pitch - grout * 0.5)
                    if ty1 - ty0 > 0.12:
                        add_box_bm(bm_deck, (tx0, ty0, z_d1), (tx1, ty1, z_t1), mat_index=1)
                    gy += tile_pitch
            gx += tile_pitch

    create_mesh_object("Gate1B_Roof_LTileDeck", bm_deck, [mat_slab, mat_tile_deck], col, uv_scale=0.5)
    names.append("Gate1B_Roof_LTileDeck")

    # 2C. East 0551 Stairwell Penthouse (X[7.800, 11.676], Y[-7.900, -4.680], Z[9.263, 11.410])
    #     Includes West recessed steel door + North red fire-hose box + downspout + South maintenance ladder!
    ph_x0, ph_x1 = 7.800, 11.676
    ph_y0, ph_y1 = -7.900, -4.680
    ph_z0, ph_z1 = C.H_TOP + GAP, C.H_TOP + 2.150  # 9.263..11.410

    bm_ph = bmesh.new()
    door_y0, door_y1, door_z1 = -6.800, -5.800, 11.200
    recess_d = 0.120
    add_box_bm(bm_ph, (ph_x0 + recess_d, ph_y0, ph_z0), (ph_x1, ph_y1, ph_z1), mat_index=0)
    add_box_bm(bm_ph, (ph_x0, ph_y0, ph_z0), (ph_x0 + recess_d, door_y0, ph_z1), mat_index=0)
    add_box_bm(bm_ph, (ph_x0, door_y1, ph_z0), (ph_x0 + recess_d, ph_y1, ph_z1), mat_index=0)
    add_box_bm(bm_ph, (ph_x0, door_y0, door_z1), (ph_x0 + recess_d, door_y1, ph_z1), mat_index=0)
    # Recessed steel rooftop access door + handle bar + small vision glass slot
    add_box_bm(bm_ph, (ph_x0 + recess_d - 0.032, door_y0 + 0.02, ph_z0 + 0.02), (ph_x0 + recess_d, door_y1 - 0.02, door_z1 - 0.02), mat_index=1)
    add_box_bm(bm_ph, (ph_x0 + recess_d - 0.068, door_y0 + 0.11, 10.22), (ph_x0 + recess_d - 0.032, door_y0 + 0.24, 10.26), mat_index=2)
    # Penthouse roof parapet coping cap
    add_box_bm(bm_ph, (ph_x0 - 0.04, ph_y0 - 0.04, ph_z1), (ph_x1 + 0.002, ph_y1 + 0.04, ph_z1 + 0.065), mat_index=2)
    create_mesh_object("Gate1B_RoofPH_Stairhouse", bm_ph, [mat_wall, mat_recess, mat_trim], col, uv_scale=0.35)
    names.append("Gate1B_RoofPH_Stairhouse")

    # 2C-1. North Corner Fire-Hose Box ("红箱") + Vertical Downspout on Penthouse
    bm_fb = bmesh.new()
    # Wall-mounted fire-hose cabinet on North face of penthouse (Y[-4.674, -4.434], X[7.96, 8.66], Z[9.68, 10.72])
    add_box_bm(bm_fb, (7.960, ph_y1 + 0.006, 9.680), (8.660, ph_y1 + 0.246, 10.720), bevel_r=0.008, mat_index=0)
    add_box_bm(bm_fb, (8.020, ph_y1 + 0.246, 9.740), (8.600, ph_y1 + 0.264, 10.660), mat_index=1)
    # Vertical roof downspout at NW corner of penthouse (strictly clear of penthouse roof coping cap!)
    _add_pipe_run_bm(bm_fb, [(7.700, ph_y1 + 0.080, 11.390), (7.700, ph_y1 + 0.080, 9.330)], 0.032, seg=12, mat_index=1)
    create_mesh_object("Gate1B_RoofPH_FireBoxAndPipe", bm_fb, [mat_step, mat_metal], col, uv_scale=1.0)
    names.append("Gate1B_RoofPH_FireBoxAndPipe")

    # 2C-2. South Wall Maintenance Ladder ("爬梯") on Penthouse (strictly north of 3 chillers Y_max=-8.270!)
    bm_lad = bmesh.new()
    lx0, lx1 = 9.200, 9.640
    ly_rail = ph_y0 - 0.140   # -8.040 (23 cm north of chiller plinth -8.270!)
    for lx in (lx0, lx1):
        _add_pipe_run_bm(
            bm_lad,
            [
                (lx, ly_rail, 9.330),
                (lx, ly_rail, 11.720),
                (lx, ph_y0 + 0.180, 11.720),
                (lx, ph_y0 + 0.180, 11.480),
            ],
            0.018,
            seg=10,
            mat_index=0,
        )
        # Wall standoff brackets
        for bz in (9.75, 10.55, 11.25):
            add_box_bm(bm_lad, (lx - 0.014, ly_rail, bz - 0.014), (lx + 0.014, ph_y0 - 0.004, bz + 0.014), mat_index=0)
    # 7 horizontal rungs
    for ri in range(7):
        rz = 9.58 + ri * 0.295
        add_cyl_bm(bm_lad, (lx0, ly_rail, rz), (lx1, ly_rail, rz), 0.012, 0.012, seg=8, mat_index=0)
    create_mesh_object("Gate1B_RoofPH_SouthLadder", bm_lad, [mat_metal], col, uv_scale=1.0)
    names.append("Gate1B_RoofPH_SouthLadder")

    # 2D. 3 Large Vertical Gray HVAC Chillers South of 0551 Penthouse (from 012124.png! X[7.10, 10.65], Y[-11.07, -8.27])
    bm_ch = bmesh.new()
    # Concrete plinth seated +3 mm above tile plates (9.325..9.520)
    add_box_bm(bm_ch, (7.100, -11.070, 9.325), (10.650, -8.270, 9.520), mat_index=0)
    for i in range(3):
        cx0 = 7.280 + i * 1.120
        cx1 = 8.200 + i * 1.120
        cxm = 0.5 * (cx0 + cx1)
        # Tall vertical chiller cabinet (Z = 9.523..11.100 -> 1.58 m tall, 100% hidden from street!)
        add_box_bm(bm_ch, (cx0, -10.800, 9.523), (cx1, -8.550, 11.100), bevel_r=0.014, mat_index=1)
        # Dual top circular exhaust fan shrouds per chiller
        for fy in (-10.22, -9.13):
            add_cyl_bm(bm_ch, (cxm, fy, 11.100), (cxm, fy, 11.185), 0.34, 0.32, seg=18, mat_index=0)
            add_cyl_bm(bm_ch, (cxm, fy, 11.160), (cxm, fy, 11.190), 0.26, 0.26, seg=16, mat_index=2)
        # Side intake louver recess frame on West & East faces
        add_box_bm(bm_ch, (cx0 - 0.012, -10.55, 9.75), (cx0, -8.80, 10.82), mat_index=2)
    create_mesh_object("Gate1B_RoofMech_3Chillers", bm_ch, [mat_trim, mat_metal, mat_recess], col, uv_scale=0.5)
    names.append("Gate1B_RoofMech_3Chillers")

    # 2E. 2 West-Side Single Rooftop AC Outdoor Units (inside West safety rail, Z = 9.325..10.450)
    bm_wac = bmesh.new()
    for wy0, wy1 in ((-9.270, -7.820), (-1.220, 0.230)):
        wym = 0.5 * (wy0 + wy1)
        # Concrete sleeper pads
        add_box_bm(bm_wac, (-1.520, wy0 + 0.12, 9.325), (-0.680, wy0 + 0.30, 9.440), mat_index=0)
        add_box_bm(bm_wac, (-1.520, wy1 - 0.30, 9.325), (-0.680, wy1 - 0.12, 9.440), mat_index=0)
        # Main outdoor unit chassis
        add_box_bm(bm_wac, (-1.500, wy0, 9.442), (-0.700, wy1, 10.450), bevel_r=0.012, mat_index=1)
        # East-facing fan grille shroud
        add_cyl_bm(bm_wac, (-0.700, wym, 9.960), (-0.676, wym, 9.960), 0.28, 0.27, seg=18, mat_index=2)
    create_mesh_object("Gate1B_RoofMech_West2ACUnits", bm_wac, [mat_trim, mat_metal, mat_recess], col, uv_scale=0.6)
    names.append("Gate1B_RoofMech_West2ACUnits")

    # 2F. L-Shaped Slanted-Brace Rooftop Safety Railing with Concrete Plinth Bases ("斜撑护栏")
    #     Follows L-shaped rooftop inset 0.62 m inside dwarf parapet, terminating cleanly at penthouse & chillers!
    bm_rf = bmesh.new()
    rx_w = C.X_W + 0.860      # -2.193
    rx_e = C.X_E - 0.860      # +11.000
    rx_set = C.SET_X + 0.860  # +2.907
    rx_ch = 6.760             # 34 cm west of 3-chiller plinth (7.100)
    ry_n = 2.400              # Set back 1.44 m from Y_N so NW rooftop rail stays 100% hidden from CAM_HERO_SHOWCASE!
    ry_s = C.Y_S + 0.860      # -12.560
    ry_set = C.SET3_Y + 0.860 # -9.730

    z_base = 9.325
    z_top = 10.440
    z_mid = 9.920
    z_bot = 9.520

    rail_loop = [
        (rx_e, -4.520),
        (rx_e, ry_n),
        (rx_w, ry_n),
        (rx_w, ry_set),
        (rx_set, ry_set),
        (rx_set, ry_s),
        (rx_ch, ry_s),
        (rx_ch, -8.120),
    ]
    _add_pipe_run_bm(bm_rf, [(p[0], p[1], z_top) for p in rail_loop], 0.022, seg=10, mat_index=0)
    _add_pipe_run_bm(bm_rf, [(p[0], p[1], z_mid) for p in rail_loop], 0.016, seg=10, mat_index=0)
    _add_pipe_run_bm(bm_rf, [(p[0], p[1], z_bot) for p in rail_loop], 0.015, seg=10, mat_index=0)

    # Generate posts with concrete anchor blocks + inward diagonal braces ("斜撑") every ~2.1 m along each segment
    for i in range(len(rail_loop) - 1):
        ax, ay = rail_loop[i]
        bx, by = rail_loop[i + 1]
        seg_l = math.hypot(bx - ax, by - ay)
        # Inward normal (right-hand normal of CCW? Let's verify: (rx_e, -4.52)->(rx_e, ry_n) goes +Y, inward is -X = left normal!)
        inx, iny = _left_norm_2d((ax, ay), (bx, by))
        n_div = max(1, int(round(seg_l / 2.15)))
        for k in range(n_div + (1 if i == len(rail_loop) - 2 else 0)):
            t = k / float(n_div)
            px = ax + t * (bx - ax)
            py = ay + t * (by - ay)
            # Outer post + concrete base block
            add_box_bm(bm_rf, (px - 0.10, py - 0.10, z_base), (px + 0.10, py + 0.10, z_base + 0.13), mat_index=1)
            add_cyl_bm(bm_rf, (px, py, z_base + 0.12), (px, py, z_top), 0.018, 0.018, seg=10, mat_index=0)
            # Inward slanted brace strut + inner concrete anchor block (skip inner concave corner k==0 on turn)
            if 0 < k < n_div:
                ix = px + inx * 0.40
                iy = py + iny * 0.40
                add_box_bm(bm_rf, (ix - 0.08, iy - 0.08, z_base), (ix + 0.08, iy + 0.08, z_base + 0.11), mat_index=1)
                add_cyl_bm(bm_rf, (px, py, 10.12), (ix, iy, z_base + 0.10), 0.013, 0.013, seg=8, mat_index=0)

    create_mesh_object("Gate1B_Roof_SlantedBraceRail", bm_rf, [mat_metal, mat_trim], col, uv_scale=1.0)
    names.append("Gate1B_Roof_SlantedBraceRail")
    return names


# =============================================================================
# 3. 3F FULL-LENGTH RED-WOOD BALCONY CONNECTING 3F SW TERRACE + 16:9 BILLBOARD
# =============================================================================
def build_3f_balcony_v42(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[str]:
    names: list[str] = []
    mat_wood = pal["clay_wood_clap"]
    mat_trim = pal["clay_trim"]
    mat_metal = pal["clay_metal"]
    mat_slab = pal["clay_slab"]
    mat_dark = pal["clay_recess"]

    bx1 = C.BOX3F_X1                # -0.619
    cx1, cy1 = C.BOX3F_CHAMF1       # (-2.853, 5.694)
    cx2, cy2 = C.BOX3F_CHAMF2       # (-4.203, 4.344)
    ys3 = C.Y_BAL3_S                # -12.290 (SET2_Y: full-length west balcony connecting 3F SW Terrace!)
    xe3 = C.SET_X - GAP             # +2.044 (3 mm clear of 3F SetbackReturnE wall at X=+2.047!)
    y_loft_n = C.Y0_3F + GAP        # 4.747
    x_loft_w = C.LOFT3F_X0 - GAP    # -0.760
    y_main_n = C.Y_N + GAP          # 3.847
    x_main_w = C.X_W - GAP          # -3.056
    par_t = 0.160

    # Continuous outer polyline wrapping North -> NW 45-deg -> Full West -> SW Corner -> South edge of 3F SW Terrace!
    outer_path_3f = [
        (bx1, y_loft_n),
        (bx1, cy1),
        (cx1, cy1),
        (cx2, cy2),
        (cx2, ys3),
        (xe3, ys3),
    ]

    # 3A. Cantilevered 3F Balcony Soffit Slab (Z = 5.940..6.058, wrapping cleanly into south terrace parapet edge!)
    #     South strip along Y[-12.290, -12.119] clears Shell_Slab_3F_SWTerrace (Y_min=-12.116) by 3 mm!
    soffit_poly = [
        (bx1, y_loft_n),
        (bx1, cy1),
        (cx1, cy1),
        (cx2, cy2),
        (cx2, ys3),
        (xe3, ys3),
        (xe3, ys3 + 0.170),
        (x_main_w, ys3 + 0.170),
        (x_main_w, y_main_n),
        (x_loft_w, y_main_n),
        (x_loft_w, y_loft_n),
    ]
    add_prism_z("Gate1B_3F_BalcSoffit", soffit_poly, 5.940, 6.058, mat_trim, col, uv_scale=0.35)
    names.append("Gate1B_3F_BalcSoffit")

    # 3B. Walkable Inner 3F West Balcony Deck (Z = 6.061..6.198, meets Shell_Slab_3F_SWTerrace cleanly at X=-3.058!)
    in_deck = _offset_open_polyline_left(outer_path_3f, par_t + 0.012)
    deck_poly_3f = [
        (in_deck[0][0], y_main_n + 0.004),
        in_deck[1],
        in_deck[2],
        in_deck[3],
        in_deck[4],
        (x_main_w - 0.004, in_deck[4][1]),
        (x_main_w - 0.004, y_main_n + 0.004),
    ]
    add_prism_z("Gate1B_3F_BalcInnerDeck", deck_poly_3f, 6.061, 6.198, mat_slab, col, uv_scale=0.35)
    names.append("Gate1B_3F_BalcInnerDeck")

    # 3C. 11 Real 3D Beveled Shiplap/Clapboard Planks (Z = 6.061..7.200)
    bm_clap3 = bmesh.new()
    n_planks = 11
    z_c0, z_c1 = 6.061, C.BALC3F_CLAP_Z1
    ph = (z_c1 - z_c0) / n_planks
    for pi in range(n_planks):
        pz0 = z_c0 + pi * ph + 0.002
        pz1 = z_c0 + (pi + 1) * ph - 0.006
        _add_beveled_clapboard_course_bm(
            bm_clap3,
            outer_path_3f,
            thickness=par_t,
            z0=pz0,
            z1=pz1,
            bevel_top_in=0.012,
            bevel_bot_in=0.005,
            mat_index=0,
        )
    create_mesh_object("Gate1B_3F_BalcClapboard", bm_clap3, [mat_wood], col, uv_scale=0.65)
    names.append("Gate1B_3F_BalcClapboard")

    # 3D. Metal Parapet Coping Cap (Z = 7.202..7.236)
    bm_cap3 = bmesh.new()
    _add_rect_ribbon_bm(bm_cap3, outer_path_3f, par_t + 0.012, 7.202, 7.236, outer_expand=0.012, mat_index=0)
    create_mesh_object("Gate1B_3F_BalcCoping", bm_cap3, [mat_metal], col, uv_scale=0.5)
    names.append("Gate1B_3F_BalcCoping")

    # 3E. 2F Tapered Structural Corner Corbel supporting 3F NW Balcony Soffit
    corbel_yz = [(C.Y_N + GAP, 5.480), (4.350, 5.480), (4.820, 5.937), (C.Y_N + GAP, 5.937)]
    add_prism_x("Gate1B_3F_CornerBracket", -2.960, -2.360, corbel_yz, mat_trim, col, uv_scale=0.35)
    names.append("Gate1B_3F_CornerBracket")

    # 3F. 3-Tier Horizontal Metal Railings (Z = 7.280, 7.450, 7.620) + Stanchions all the way to 3F SW Terrace!
    bm_rail3 = bmesh.new()
    rail_cl = _offset_open_polyline_left(outer_path_3f, 0.080)
    rail_pipe_cl = list(rail_cl)
    rail_pipe_cl[0] = (rail_cl[0][0], C.Y0_3F + 0.015)
    rail_pipe_cl[-1] = (C.SET_X - 0.018, rail_cl[-1][1])
    for rz in C.BALC3F_RAIL_ZS:
        r_bar = 0.022 if rz > 7.55 else 0.017
        _add_pipe_run_bm(bm_rail3, [(p[0], p[1], rz) for p in rail_pipe_cl], r_bar, seg=12)

    stanchions_3f = list(rail_cl[1:-1])
    stanchions_3f.append((rail_cl[0][0], C.Y0_3F + 0.048))
    stanchions_3f.append((C.SET_X - 0.048, rail_cl[-1][1]))
    stanchions_3f.append((0.5 * (rail_cl[1][0] + rail_cl[2][0]), rail_cl[1][1]))
    stanchions_3f.append((0.5 * (rail_cl[2][0] + rail_cl[3][0]), 0.5 * (rail_cl[2][1] + rail_cl[3][1])))
    for wy in (2.20, 0.00, -2.20, -4.40, -6.60, -8.80, -10.80):
        stanchions_3f.append((rail_cl[3][0], wy))
    for sx in (-2.60, -1.00, 0.60):
        stanchions_3f.append((sx, rail_cl[4][1]))

    z_pbot, z_ptop = 7.238, C.BALC3F_RAIL_ZS[-1] + 0.022
    for sx, sy in stanchions_3f:
        add_box_bm(bm_rail3, (sx - 0.032, sy - 0.032, z_pbot), (sx + 0.032, sy + 0.032, z_pbot + 0.014))
        add_cyl_bm(bm_rail3, (sx, sy, z_pbot + 0.012), (sx, sy, z_ptop), 0.018, 0.018, seg=12)
    create_mesh_object("Gate1B_3F_Railings", bm_rail3, [mat_metal], col, uv_scale=1.0)
    names.append("Gate1B_3F_Railings")

    # 3G. 3F West Chamfer Timber Planter Box (pure white model, hollow trough, ZERO foliage)
    bm_pl = bmesh.new()
    px0, px1 = C.X_BAL_W - 0.210, C.X_BAL_W - 0.016
    py0, py1 = 3.450, 4.260
    pz0, pz1 = 7.080, 7.520
    wt = 0.028
    add_box_bm(bm_pl, (px0, py0, pz0), (px1, py1, pz0 + wt))
    add_box_bm(bm_pl, (px0, py0, pz0 + wt), (px0 + wt, py1, pz1))
    add_box_bm(bm_pl, (px1 - wt, py0, pz0 + wt), (px1, py1, pz1))
    add_box_bm(bm_pl, (px0 + wt, py0, pz0 + wt), (px1 - wt, py0 + wt, pz1))
    add_box_bm(bm_pl, (px0 + wt, py1 - wt, pz0 + wt), (px1 - wt, py1, pz1))
    for by in (3.62, 4.10):
        add_box_bm(bm_pl, (px1, by - 0.025, 7.12), (C.X_BAL_W - 0.003, by + 0.025, 7.16))
    create_mesh_object("Gate1B_3F_PlanterBox", bm_pl, [mat_trim], col, uv_scale=0.5)
    names.append("Gate1B_3F_PlanterBox")

    # 3H. 3F Recessed South Wall 16:9 Story Billboard Placeholder Frame (4.55 x 2.56 m on Y = SET3_Y = -10.590!)
    bm_bb = bmesh.new()
    bx0, bx1 = C.X_W + 0.300, C.X_W + 4.850    # -2.753 .. +1.797 (4.55 m)
    bz0, bz1 = 6.550, 9.110                    # 2.56 m (exact 16:9!)
    by_back = C.SET3_Y - 0.005                 # -10.595 (-5 mm clear of Shell_3F_South_SWRecess!)
    by_front = C.SET3_Y - 0.115                # -10.705
    ft = 0.085
    # Backing canvas plate & 4-sided perimeter aluminum frame
    add_box_bm(bm_bb, (bx0 + ft, by_back - 0.045, bz0 + ft), (bx1 - ft, by_back, bz1 - ft), mat_index=0)
    add_box_bm(bm_bb, (bx0, by_front, bz0), (bx1, by_back, bz0 + ft), mat_index=1)
    add_box_bm(bm_bb, (bx0, by_front, bz1 - ft), (bx1, by_back, bz1), mat_index=1)
    add_box_bm(bm_bb, (bx0, by_front, bz0 + ft), (bx0 + ft, by_back, bz1 - ft), mat_index=1)
    add_box_bm(bm_bb, (bx1 - ft, by_front, bz0 + ft), (bx1, by_back, bz1 - ft), mat_index=1)
    # Twin top floodlight gooseneck arms
    for lx in (bx0 + 1.35, bx1 - 1.35):
        _add_pipe_run_bm(bm_bb, [(lx, by_back - 0.04, bz1 - 0.02), (lx, by_front - 0.36, bz1 + 0.10)], 0.015, seg=8, mat_index=2)
        add_box_bm(bm_bb, (lx - 0.09, by_front - 0.44, bz1 + 0.04), (lx + 0.09, by_front - 0.32, bz1 + 0.12), mat_index=2)
    create_mesh_object("Gate1B_3F_SouthBillboardFrame", bm_bb, [mat_dark, mat_metal, mat_trim], col, uv_scale=0.5)
    names.append("Gate1B_3F_SouthBillboardFrame")
    return names


# =============================================================================
# 4. 2F MICRO-STEPPED BALCONY + CONTINUOUS FULL WEST WALKWAY + E-FRAME + LAMPS
# =============================================================================
def build_2f_balcony_eframe_v42(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[str]:
    names: list[str] = []
    mat_wood = pal["clay_wood_clap"]
    mat_trim = pal["clay_trim"]
    mat_metal = pal["clay_metal"]
    mat_slab = pal["clay_slab"]
    mat_dark = pal["clay_recess"]

    x_east2 = C.F2_BALC_EAST_X      # +3.850
    c2x1, c2y1 = C.F2_CHAMF1        # (-3.053, 4.994)
    c2x2, c2y2 = C.F2_CHAMF2        # (-4.123, 3.924) — 8 cm micro-step inside 3F (-4.203)!
    ys2 = C.Y_BAL2_S                # -9.456
    y_n_cl = C.Y_N + 0.004
    x_w_cl = C.X_W - 0.004          # -3.057
    par_t = 0.120                   # Slim 12 cm parapet + 30 cm E-frame -> 65.0 cm clear pass-through past piers!

    # 4A. 2F Red-Wood Clapboard Parapet (OPEN SOUTH END at Y=-9.456 — NO transverse blocking endcap!)
    outer_path_2f = [
        (x_east2, y_n_cl),
        (x_east2, c2y1),
        (c2x1, c2y1),
        (c2x2, c2y2),
        (c2x2, ys2),
    ]
    bm_clap2 = bmesh.new()
    n_planks = 12
    z_c0, z_c1 = 2.874, C.CLAP_Z1
    ph = (z_c1 - z_c0) / n_planks
    for pi in range(n_planks):
        pz0 = z_c0 + pi * ph + 0.002
        pz1 = z_c0 + (pi + 1) * ph - 0.006
        _add_beveled_clapboard_course_bm(
            bm_clap2, outer_path_2f, thickness=par_t, z0=pz0, z1=pz1,
            bevel_top_in=0.012, bevel_bot_in=0.005, mat_index=0,
        )
    create_mesh_object("Gate1B_2F_BalcClapboard", bm_clap2, [mat_wood], col, uv_scale=0.65)
    names.append("Gate1B_2F_BalcClapboard")

    # 4B. 2F Balcony Inner Structural Soffit & Walkable Floor Slab (flush open connection to Bay 3 walkway at Y=ys2!)
    in2 = _offset_open_polyline_left(outer_path_2f, par_t + 0.012)
    soffit_poly_2f = [
        (in2[0][0], y_n_cl + 0.004),
        in2[1],
        in2[2],
        in2[3],
        (in2[4][0], ys2),
        (x_w_cl, ys2),
        (x_w_cl, y_n_cl + 0.004),
    ]
    add_prism_z("Gate1B_2F_BalcInnerSlab", soffit_poly_2f, 2.854, 3.198, mat_slab, col, uv_scale=0.35)
    names.append("Gate1B_2F_BalcInnerSlab")

    # 4C. 2F Balcony Top Metal Coping & Bottom Drip Trim
    bm_cap2 = bmesh.new()
    _add_rect_ribbon_bm(bm_cap2, outer_path_2f, par_t + 0.012, 4.120, 4.152, outer_expand=0.014, mat_index=0)
    _add_rect_ribbon_bm(bm_cap2, outer_path_2f, par_t, 2.853, 2.872, outer_expand=0.004, mat_index=1)
    create_mesh_object("Gate1B_2F_BalcCoping", bm_cap2, [mat_trim, mat_metal], col, uv_scale=0.5)
    names.append("Gate1B_2F_BalcCoping")

    # 4C-2. v42.1 CONTINUOUS 2F WEST WALKWAY (BAY 3) + SW CORNER WRAPPING DIRECTLY INTO 2F SW TERRACE (100% PASS-THROUGH!)
    #       Starts cleanly at Y = ys2 - 0.004 (-9.460), flush with BalcInnerSlab (ys2=-9.456), Z = 3.060..3.198!
    bm_w2 = bmesh.new()
    add_box_bm(bm_w2, (C.X_BAL2_W, C.Y_S, 3.060), (x_w_cl, ys2 - 0.004, 3.198))
    create_mesh_object("Gate1B_2F_WestBay3Walkway", bm_w2, [mat_slab], col, uv_scale=0.35)
    names.append("Gate1B_2F_WestBay3Walkway")

    # 4C-3. 2F Bay 3 West Walkway + 2F SW Terrace Continuous Metal Safety Railing (aligned to parapet centerline!)
    bm_r2 = bmesh.new()
    rx_2w = C.X_BAL2_W + 0.060    # -4.063 (centered cleanly on the 12 cm red-wood parapet centerline!)
    ry_2s = C.Y_S + 0.070         # -13.350
    rx_2e = C.SET_X - 0.065       # +1.982 (6.5 cm clear of 2F SetbackReturnE wall X=+2.047!)
    r2_pts = [
        (rx_2w, ys2 - 0.042),
        (rx_2w, ry_2s),
        (rx_2e, ry_2s),
        (rx_2e, C.SET2_Y - 0.035),
    ]
    z2_top, z2_mid, z2_bot = 4.280, 3.760, 3.300
    _add_pipe_run_bm(bm_r2, [(p[0], p[1], z2_top) for p in r2_pts], 0.022, seg=12)
    _add_pipe_run_bm(bm_r2, [(p[0], p[1], z2_mid) for p in r2_pts], 0.015, seg=10)
    _add_pipe_run_bm(bm_r2, [(p[0], p[1], z2_bot) for p in r2_pts], 0.015, seg=10)
    # Posts along West Bay 3 & South 2F SW Terrace
    p2_list = [
        (rx_2w, ys2 - 0.042), (rx_2w, -10.80), (rx_2w, -12.10), (rx_2w, ry_2s),
        (-2.50, ry_2s), (-1.00, ry_2s), (0.50, ry_2s), (rx_2e, ry_2s), (rx_2e, C.SET2_Y - 0.035),
    ]
    for px, py in p2_list:
        add_cyl_bm(bm_r2, (px, py, 3.202), (px, py, z2_top), 0.018, 0.018, seg=10)
    # Fine vertical balusters along West Bay 3 & South Terrace
    for bi in range(1, 10):
        by = (ys2 - 0.042) + bi * ((ry_2s - (ys2 - 0.042)) / 10.0)
        if all(abs(by - py) > 0.12 for _, py in p2_list[:4]):
            add_cyl_bm(bm_r2, (rx_2w, by, z2_bot), (rx_2w, by, z2_top), 0.009, 0.009, seg=8)
    for bi in range(1, 16):
        bx = rx_2w + bi * ((rx_2e - rx_2w) / 16.0)
        if all(abs(bx - px) > 0.12 for px, _ in p2_list[3:8]):
            add_cyl_bm(bm_r2, (bx, ry_2s, z2_bot), (bx, ry_2s, z2_top), 0.009, 0.009, seg=8)
    create_mesh_object("Gate1B_2F_SWTerraceRailing", bm_r2, [mat_metal], col, uv_scale=1.0)
    names.append("Gate1B_2F_SWTerraceRailing")

    # 4D. Extended Dry-Cleaner 1-2F Red-Wood Belt (X[3.868, 11.860], Y[3.858, 4.344])
    y_dc_front = C.Y_CLEAN_BELT
    y_dc_back = 3.858
    dc_thick = y_dc_front - y_dc_back
    bm_dcw = bmesh.new()
    dc_path = [(C.X_E, y_dc_front), (x_east2 + 0.018, y_dc_front)]
    for pi in range(n_planks):
        pz0 = z_c0 + pi * ph + 0.002
        pz1 = z_c0 + (pi + 1) * ph - 0.006
        _add_beveled_clapboard_course_bm(
            bm_dcw, dc_path, thickness=dc_thick, z0=pz0, z1=pz1,
            bevel_top_in=0.012, bevel_bot_in=0.005, mat_index=0,
        )
    _add_rect_ribbon_bm(bm_dcw, dc_path, dc_thick, 4.120, 4.152, outer_expand=0.012, mat_index=1)
    _add_rect_ribbon_bm(bm_dcw, dc_path, dc_thick, 2.853, 2.872, outer_expand=0.004, mat_index=2)
    create_mesh_object("Gate1B_2F_DryCleanerWoodStrip", bm_dcw, [mat_wood, mat_trim, mat_metal], col, uv_scale=0.65)
    names.append("Gate1B_2F_DryCleanerWoodStrip")

    # 4E. 2F West Outer Inverted-E Structural Frame (Columns strictly OUTSIDE X[-3.503, -3.057], window bays hollowed out!)
    #     Top beam raised to Z=5.380..5.936 & extended to SET2_Y (-12.290) so 2F twin 2.35 m windows & terrace door are 100% clear!
    bm_ef = bmesh.new()
    add_box_bm(bm_ef, (C.X_E_OUT, C.SET2_Y, C.E_FRAME_BEAM_Z0), (x_w_cl, C.Y_N, 5.936))
    add_box_bm(bm_ef, (C.X_E_OUT, C.PIER_NW_Y[0], 3.204), (x_w_cl, C.PIER_NW_Y[1], C.E_FRAME_BEAM_Z0 - 0.002))
    add_box_bm(bm_ef, (C.X_E_OUT, C.PIER_MID1_Y[0], 3.204), (x_w_cl, C.PIER_MID1_Y[1], C.E_FRAME_BEAM_Z0 - 0.002))
    add_box_bm(bm_ef, (C.X_E_OUT, C.PIER_MID2_Y[0], 3.204), (x_w_cl, C.PIER_MID2_Y[1], C.E_FRAME_BEAM_Z0 - 0.002))
    create_mesh_object("Gate1B_2F_WestInvertedEFrame", bm_ef, [mat_trim], col, uv_scale=0.35)
    names.append("Gate1B_2F_WestInvertedEFrame")

    # 4F. 2F Front 4 Calibrated Hemispherical Wall Sconces (exact 00319.jpg glow peaks!)
    r_bowl, h_bowl = 0.145, 0.145
    y_wall = c2y1 + 0.004
    y_ctr = y_wall + 0.148
    z_bot = 3.005
    for idx, lx in enumerate(C.WALL_LAMP_XS):
        bm_s = bmesh.new()
        add_cyl_bm(bm_s, (lx, y_wall, z_bot + 0.068), (lx, y_wall + 0.018, z_bot + 0.068), 0.064, 0.060, seg=20, mat_index=0)
        add_cyl_bm(bm_s, (lx, y_wall + 0.016, z_bot + 0.068), (lx, y_ctr - 0.040, z_bot + 0.068), 0.026, 0.024, seg=14, mat_index=0)
        n_rings = 10
        for ri in range(n_rings):
            a0 = (math.pi * 0.5) * (ri / float(n_rings))
            a1 = (math.pi * 0.5) * ((ri + 1) / float(n_rings))
            za, zb = z_bot + h_bowl * math.sin(a0), z_bot + h_bowl * math.sin(a1)
            ra, rb = max(0.014, r_bowl * math.cos(a0)), max(0.006, r_bowl * math.cos(a1))
            add_cyl_bm(bm_s, (lx, y_ctr, za), (lx, y_ctr, zb), ra, rb, seg=24, mat_index=0, cap_ends=(ri == n_rings - 1))
        add_cyl_bm(bm_s, (lx, y_ctr, z_bot - 0.006), (lx, y_ctr, z_bot + 0.008), r_bowl * 1.03, r_bowl * 1.00, seg=24, mat_index=0)
        add_cyl_bm(bm_s, (lx, y_ctr, z_bot - 0.026), (lx, y_ctr, z_bot - 0.004), r_bowl * 0.45, r_bowl * 0.78, seg=20, mat_index=1)
        s_name = f"Gate1B_2F_WallSconce_{idx}"
        create_mesh_object(s_name, bm_s, [mat_metal, mat_dark], col, uv_scale=2.0)
        names.append(s_name)

    # 4G. 2F West E-Frame Pendant Lamps (suspended cleanly from E_FRAME_BEAM_Z0 = 5.380!)
    x_pend = 0.5 * (C.X_E_OUT + x_w_cl)
    bm_pd = bmesh.new()
    for ly in C.WEST_LAMP_YS:
        add_cyl_bm(bm_pd, (x_pend, ly, 4.980), (x_pend, ly, C.E_FRAME_BEAM_Z0 - 0.004), 0.012, 0.012, seg=10, mat_index=1)
        add_cyl_bm(bm_pd, (x_pend, ly, 4.950), (x_pend, ly, 4.985), 0.055, 0.032, seg=16, mat_index=1)
        add_cyl_bm(bm_pd, (x_pend, ly, 4.550), (x_pend, ly, 4.950), 0.088, 0.088, seg=20, mat_index=0)
    create_mesh_object("Gate1B_2F_WestPendantLamps", bm_pd, [mat_metal, mat_dark], col, uv_scale=1.5)
    names.append("Gate1B_2F_WestPendantLamps")
    return names


# =============================================================================
# 5. DRAINAGE SYSTEM (ADAPTED TO v42 2F MICRO-STEP CHAMFER, 0.0 MM BVH)
# =============================================================================
def build_drainage_v42(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[str]:
    names: list[str] = []
    mat_pipe = pal["clay_pipe"]

    # Upper loft-cheek vertical downspout
    x_hug = C.LOFT3F_X0 - 0.068
    y_nw_hug = C.Y_N + 0.060
    bm_up = bmesh.new()
    _add_pipe_run_bm(
        bm_up,
        [
            (x_hug, y_nw_hug, 9.100),
            (x_hug, y_nw_hug, 8.660),
            (x_hug, y_nw_hug + 0.240, 8.420),
            (x_hug, y_nw_hug + 0.240, 6.235),
        ],
        radius=0.032,
        seg=14,
    )
    add_cyl_bm(bm_up, (x_hug, y_nw_hug + 0.240, 6.202), (x_hug, y_nw_hug + 0.240, 6.240), 0.056, 0.044, seg=16)
    create_mesh_object("Gate1B_Drain_UpperLoftCheek", bm_up, [mat_pipe], col, uv_scale=1.0)
    names.append("Gate1B_Drain_UpperLoftCheek")

    # 3F underside circular floor-drain flange
    fx, fy = C.DRAIN_FLANGE_XY
    bm_fl = bmesh.new()
    add_cyl_bm(bm_fl, (fx, fy, 5.916), (fx, fy, C.DRAIN_FLANGE_Z - 0.004), 0.090, 0.095, seg=24)
    add_cyl_bm(bm_fl, (fx, fy, 5.884), (fx, fy, 5.918), 0.055, 0.065, seg=20)
    create_mesh_object("Gate1B_Drain_3FFlange", bm_fl, [mat_pipe], col, uv_scale=1.0)
    names.append("Gate1B_Drain_3FFlange")

    # Lower main downspout hugging 2F NW column -> outside v42 2F micro-step chamfer -> 1F NW column -> ground
    c2a, c2b = C.F2_CHAMF1, C.F2_CHAMF2
    t_ch = 0.50
    px_ch = c2a[0] + t_ch * (c2b[0] - c2a[0])
    py_ch = c2a[1] + t_ch * (c2b[1] - c2a[1])
    lnx, lny = _left_norm_2d(c2a, c2b)
    onx, ony = -lnx, -lny
    x_chamf_out = px_ch + onx * 0.115
    y_chamf_out = py_ch + ony * 0.115

    x_2f_col = C.X_E_OUT - 0.060
    y_2f_col = C.Y_N + 0.060
    x_1f_hug = C.X_W - 0.058
    y_1f_hug = C.Y_N + 0.058

    bm_dn = bmesh.new()
    _add_pipe_run_bm(
        bm_dn,
        [
            (fx, fy, 5.880),
            (fx, fy, 5.740),
            (x_2f_col, y_2f_col, 5.740),
            (x_2f_col, y_2f_col, 4.240),
            (x_chamf_out, y_chamf_out, 4.215),
            (x_chamf_out, y_chamf_out, 2.790),
            (x_1f_hug, y_1f_hug, 2.720),
            (x_1f_hug, y_1f_hug, 0.005),
        ],
        radius=0.036,
        seg=14,
    )
    _add_pipe_run_bm(bm_dn, [(x_1f_hug, y_1f_hug, 2.685), (x_1f_hug, -0.450, 2.685)], radius=0.028, seg=12)
    create_mesh_object("Gate1B_Drain_LowerDownspout", bm_dn, [mat_pipe], col, uv_scale=1.0)
    names.append("Gate1B_Drain_LowerDownspout")
    return names


# =============================================================================
# 6. SOUTH 2F & 3F SE 65 CM MAINTENANCE BALCONIES & SAFETY RAILINGS
# =============================================================================
def build_south_se_balconies_v42(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[str]:
    names: list[str] = []
    mat_trim = pal["clay_trim"]
    mat_metal = pal["clay_metal"]

    for tag, z_slab0, z_slab1, y_att in [
        ("South2F", 3.040, 3.185, C.Y_S - 0.005),
        ("South3F", 6.040, 6.185, C.Y_S - 0.015),  # 3F clears Store3FSkin (Y_min=-13.431)!
    ]:
        y_out = C.Y_S - 0.650
        x0, x1 = 7.350, 11.680
        slab_name = f"Gate1B_{tag}_BalcSlab"
        add_box(slab_name, (x0, y_out, z_slab0), (x1, y_att, z_slab1), mat_trim, col)
        names.append(slab_name)

        bm_rs = bmesh.new()
        rx0, rx1 = x0 + 0.050, x1 - 0.050
        ry_out = y_out + 0.050
        ry_in = y_att - 0.032
        z_top = z_slab1 + 1.100
        z_mid = z_slab1 + 0.565
        z_bot = z_slab1 + 0.080
        u_pts = [(rx0, ry_in), (rx0, ry_out), (rx1, ry_out), (rx1, ry_in)]
        _add_pipe_run_bm(bm_rs, [(p[0], p[1], z_top) for p in u_pts], 0.022, seg=12)
        _add_pipe_run_bm(bm_rs, [(p[0], p[1], z_mid) for p in u_pts], 0.015, seg=10)
        _add_pipe_run_bm(bm_rs, [(p[0], p[1], z_bot) for p in u_pts], 0.015, seg=10)
        for px, py in [(rx0, ry_in), (rx0, ry_out), (8.45, ry_out), (9.50, ry_out), (10.55, ry_out), (rx1, ry_out), (rx1, ry_in)]:
            add_cyl_bm(bm_rs, (px, py, z_slab1 + 0.003), (px, py, z_top), 0.018, 0.018, seg=10)
        n_bal = 12
        for bi in range(1, n_bal):
            bx = rx0 + bi * ((rx1 - rx0) / n_bal)
            if any(abs(bx - px) < 0.10 for px in (8.45, 9.50, 10.55)):
                continue
            add_cyl_bm(bm_rs, (bx, ry_out, z_bot), (bx, ry_out, z_top), 0.009, 0.009, seg=8)
        rail_name = f"Gate1B_{tag}_BalcRailing"
        create_mesh_object(rail_name, bm_rs, [mat_metal], col, uv_scale=1.0)
        names.append(rail_name)
    return names


# =============================================================================
# 7. v42 STOREFRONT AWNINGS & SIGNAGE BOXES (S02 / S08 TALL 4.70M / S09 / S10 UNDER 2F SLAB)
# =============================================================================
def build_1f_shop_awnings_v42(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[str]:
    names: list[str] = []
    mat_awn = pal["clay_awning"]
    mat_trim = pal["clay_trim"]

    y_n_cl = C.Y_N + 0.004
    x_w_cl = C.X_W - 0.004

    # 7A. Pet Shop North Storefront Beam / Canopy Header
    add_box(
        "Gate1B_1F_PetShopCanopy",
        (C.PET_CANOPY_X0, y_n_cl, C.PET_CANOPY_Z0),
        (C.CORR1F_W_PIER_X[0] - 0.004, C.PET_CANOPY_Y1, C.PET_CANOPY_Z1),
        mat_awn,
        col,
        bevel_r=0.006,
    )
    names.append("Gate1B_1F_PetShopCanopy")

    # 7B. S02 Dry Cleaner Chunky Lightbox Housing + Flanking Pillars (v42: Y=4.356..4.644, Z=2.750..3.980!)
    bm_dc = bmesh.new()
    add_box_bm(
        bm_dc,
        (C.CLEAN_FASCIA_X0, C.Y_CLEAN_BELT + 0.012, C.CLEAN_FASCIA_Z0),
        (C.CLEAN_FASCIA_X1, C.CLEAN_FASCIA_Y1, C.CLEAN_FASCIA_Z1),
        bevel_r=0.008,
        mat_index=0,
    )
    add_box_bm(bm_dc, (4.220, y_n_cl, 0.150), (4.456, 3.980, C.CLEAN_FASCIA_Z0 - 0.004), mat_index=1)
    add_box_bm(bm_dc, (11.044, y_n_cl, 0.150), (11.280, 3.980, C.CLEAN_FASCIA_Z0 - 0.004), mat_index=1)
    create_mesh_object("Gate1B_1F_DryCleanerFascia", bm_dc, [mat_awn, mat_trim], col, uv_scale=0.5)
    names.append("Gate1B_1F_DryCleanerFascia")

    # 7C. S08 West Side Kutsuya (靴屋) Tall & Thick Signboard (Z=2.75..4.70 m matching 0384!) + Scalloped Awning
    #     Mounted cleanly 5 mm outside v42 2F balcony coping (-4.067) -> X[-4.164, -4.072], still tucked inside 3F (-4.203)!
    bm_kt = bmesh.new()
    x_kt_in = C.X_BAL2_W - 0.019    # -4.072 (-5 mm clear of 2F coping -4.067!)
    x_kt_out = C.X_BAL2_W - 0.111   # -4.164 (chunky 9.2 cm thick box matching 0384!)
    add_box_bm(bm_kt, (x_kt_out, C.Y_KUTSU_END + 0.100, 2.750), (x_kt_in, C.Y_KUTSU_END + 3.100, 4.700), bevel_r=0.008, mat_index=1)
    # Scalloped sloped canopy tucked strictly under 2F balcony soffit (X[-4.050, -3.480], Z <= 2.740)
    _add_sloped_awning_bm(
        bm_kt,
        x_back=-3.480,
        x_front=C.X_BAL2_W + 0.003,
        y0=C.Y_KUTSU_END + 0.200,
        y1=C.Y_KUTSU_END + 3.000,
        z_back=2.740,
        z_front=2.360,
        thickness=0.042,
        valance_drop=0.105,
        scallop_count=10,
        mat_index=0,
    )
    for sy in (C.Y_KUTSU_END + 0.350, C.Y_KUTSU_END + 2.850):
        add_box_bm(bm_kt, (-3.480, sy - 0.025, 2.755), (x_w_cl, sy + 0.025, 2.825), mat_index=1)
    create_mesh_object("Gate1B_1F_KutsuyaAwning", bm_kt, [mat_awn, mat_trim], col, uv_scale=0.5)
    names.append("Gate1B_1F_KutsuyaAwning")

    # 7D. S09 Hon (本) Bookstore + S10 BOOKS/DVD Blade Pressed Cleanly Below 2F Walkway Slab (Z=1.150..3.050 m!)
    bm_hn = bmesh.new()
    x_hn_in = C.X_BAL2_W - 0.019    # -4.072 (-5 mm clear of 2F coping!)
    x_hn_out = C.X_BAL2_W - 0.056   # -4.109 (3.7 cm clean panel)
    add_box_bm(bm_hn, (x_hn_out, C.Y_HON_END + 0.350, 2.650), (x_hn_in, C.Y_KUTSU_END - 0.350, 4.050), bevel_r=0.005, mat_index=1)
    # Blue sloped awning tucked under 2F balcony soffit
    _add_sloped_awning_bm(
        bm_hn,
        x_back=-3.480,
        x_front=C.X_BAL2_W + 0.003,
        y0=C.Y_HON_END + 0.200,
        y1=C.Y_KUTSU_END - 0.200,
        z_back=2.760,
        z_front=2.420,
        thickness=0.042,
        valance_drop=0.085,
        scallop_count=0,
        mat_index=0,
    )
    for sy in (C.Y_HON_END + 0.450, -6.500, C.Y_KUTSU_END - 0.450):
        add_box_bm(bm_hn, (-3.480, sy - 0.025, 2.755), (x_w_cl, sy + 0.025, 2.825), mat_index=1)

    # v42.1 S10 BOOKS/DVD vertical blade sign (0.40 m wide, X[-4.100, -3.700], Z[1.150, 3.050] -> 10 mm clear below 2F walkway slab 3.060!)
    add_box_bm(bm_hn, (-4.100, C.Y_HON_END - 0.220, 1.150), (-3.700, C.Y_HON_END - 0.140, 3.050), bevel_r=0.006, mat_index=1)
    # Clean mounting brackets: top hangers to 2F walkway underside (3.057) + side struts back to 1F West wall (-3.057)
    for hx in (-4.020, -3.780):
        add_box_bm(bm_hn, (hx - 0.015, C.Y_HON_END - 0.195, 3.050), (hx + 0.015, C.Y_HON_END - 0.165, 3.057), mat_index=1)
    for bz in (1.550, 2.650):
        add_box_bm(bm_hn, (-3.700, C.Y_HON_END - 0.195, bz - 0.018), (x_w_cl, C.Y_HON_END - 0.165, bz + 0.018), mat_index=1)
    create_mesh_object("Gate1B_1F_HonBookstoreAwning", bm_hn, [mat_awn, mat_trim], col, uv_scale=0.5)
    names.append("Gate1B_1F_HonBookstoreAwning")
    return names


# =============================================================================
# MASTER v42 GATE 1 DETAILS ENTRYPOINT
# =============================================================================
def build_v42_gate1_details(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> dict:
    """Build all v42 Gate 1 white-model details cleanly on top of v42 Shell_Static."""
    from .gate1b_details import build_nw_ac_and_dish

    summary = {
        "roof_system_v42": build_roof_system_v42(pal, col),
        "rooftop_rf_v42": build_rooftop_rf_v42(pal, col),
        "balcony_3f_v42": build_3f_balcony_v42(pal, col),
        "balcony_2f_eframe_v42": build_2f_balcony_eframe_v42(pal, col),
        "drainage_v42": build_drainage_v42(pal, col),
        "south_se_balconies_v42": build_south_se_balconies_v42(pal, col),
        "nw_ac_and_dish": build_nw_ac_and_dish(pal, col),
        "shop_awnings_v42": build_1f_shop_awnings_v42(pal, col),
    }
    total = sum(len(v) for v in summary.values())
    return {
        "version": "v42",
        "detail_object_count": total,
        "groups": summary,
    }
