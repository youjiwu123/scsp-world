"""v42 Step 7 Bare-Building Architectural Details, True 3D Staggered Windows, 1F Storefronts,
Rooftop RF Polish & Zero-Stretch Step 6 Signs (`ext_283`).

Isolated strictly from v41 (`step7_details.py` untouched).
ZERO street trees, ZERO shrubs, ZERO utility poles, ZERO bollards, ZERO neighbor buildings!
"""

from __future__ import annotations

import math
import random
import bmesh
import bpy
from mathutils import Matrix, Vector

from .coords import C
from .gate1b_details import _add_pipe_run_bm, _add_sloped_awning_bm, _left_norm_2d
from .mesh_utils import (
    add_box,
    add_box_bm,
    add_cyl_bm,
    add_uv_quad,
    create_mesh_object,
)
from .step7_details import (
    _add_ivy_leaf_bm,
    _add_sign_quad_x,
    _add_sign_quad_y,
    _build_staggered_sliding_window,
)

GAP = 0.003


def _remove_obj(name: str) -> None:
    o = bpy.data.objects.get(name)
    if o is not None:
        bpy.data.objects.remove(o, do_unlink=True)


# =============================================================================
# 1. GATE 1 TWO MINOR FIXES + GAME-MATCHED ROOFTOP RF & SHOP AWNINGS (0 MM BVH)
# =============================================================================
def rebuild_v42_gate1_upgrades(
    pal: dict[str, bpy.types.Material],
    col_details: bpy.types.Collection,
    col_step7: bpy.types.Collection,
) -> list[str]:
    """Digest Gate 1 two minor flaws & upgrade Rooftop RF + shop awnings to v42 Step 7 spec."""
    names: list[str] = []

    # -------------------------------------------------------------------------
    # 1A. FIX #1: 3F Recessed South Wall 16:9 Story Billboard raised cleanly ABOVE
    #     3F SW Terrace red-wood parapet (Z=7.20m) & coping (Z=7.236m), below drip fascia (9.180m)!
    #     Inner 16:9 canvas: 3.128 x 1.760 m (exact 16:9!), Z = 7.325..9.085 m!
    # -------------------------------------------------------------------------
    _remove_obj("Gate1B_3F_SouthBillboardFrame")
    bx0, bx1 = -2.132, 1.126       # Centered at X=-0.503 on 5.10 m SW recess wall (W=3.258 m)
    bz0, bz1 = 7.260, 9.150        # Strictly above Z=7.236 coping & below Z=9.180 drip fascia!
    by_back = C.SET3_Y - 0.005     # -10.595 (-5 mm clear of Shell_3F_South_SWRecess!)
    by_front = C.SET3_Y - 0.085    # -10.675 (8.0 cm slim architectural billboard cabinet)
    ft = 0.065

    bm_bb = bmesh.new()
    # 0=stand_steel (frame & twin gooseneck floodlights), 1=alum_frame (backing), 2=sconce_opal (lamp lens)
    add_box_bm(bm_bb, (bx0, by_front, bz0), (bx1, by_back, bz0 + ft), bevel_r=0.006, mat_index=0)
    add_box_bm(bm_bb, (bx0, by_front, bz1 - ft), (bx1, by_back, bz1), bevel_r=0.006, mat_index=0)
    add_box_bm(bm_bb, (bx0, by_front, bz0 + ft + 0.001), (bx0 + ft, by_back, bz1 - ft - 0.001), bevel_r=0.006, mat_index=0)
    add_box_bm(bm_bb, (bx1 - ft, by_front, bz0 + ft + 0.001), (bx1, by_back, bz1 - ft - 0.001), bevel_r=0.006, mat_index=0)
    add_box_bm(bm_bb, (bx0 + ft, by_front + 0.028, bz0 + ft), (bx1 - ft, by_back, bz1 - ft), mat_index=1)
    # Twin top gooseneck spot lamps strictly clearing drip fascia (Y_min=-10.690, Z_min=9.180)!
    for lx in (bx0 + 0.85, bx1 - 0.85):
        _add_pipe_run_bm(
            bm_bb,
            [(lx, by_front, bz1 - 0.025), (lx, by_front - 0.14, bz1 - 0.015), (lx, by_front - 0.36, bz1 + 0.06)],
            0.013, seg=10, mat_index=0,
        )
        add_box_bm(bm_bb, (lx - 0.10, by_front - 0.44, bz1 + 0.015), (lx + 0.10, by_front - 0.32, bz1 + 0.095), bevel_r=0.007, mat_index=0)
        add_box_bm(bm_bb, (lx - 0.08, by_front - 0.42, bz1 + 0.008), (lx + 0.08, by_front - 0.34, bz1 + 0.018), mat_index=2)
    create_mesh_object(
        "Gate1B_3F_SouthBillboardFrame", bm_bb,
        [pal["stand_steel"], pal["alum_frame"], pal["sconce_opal"]], col_details, uv_scale=0.5,
    )
    # Dedicated UV 0..1 swappable 16:9 story canvas (3.128 x 1.760 m = 1.7773:1!)
    _add_sign_quad_y(
        "Ext283_South3F_StoryBillboard_Canvas",
        bx0 + ft + 0.004, bx1 - ft - 0.004,
        by_front + 0.020,
        bz0 + ft + 0.004, bz1 - ft - 0.004,
        facing_north=False, mat=pal["billboard_canvas"], col=col_step7,
    )
    names.append("Ext283_South3F_StoryBillboard_Canvas")

    # -------------------------------------------------------------------------
    # 1B. FIX #2: Game-Matched Rooftop RF (012109 / 012118 / 012120 / 012124.png)
    #     - Railing does NOT cross in front of the 3 chillers!
    #     - Dense vertical pickets + concrete post plinths + OUTWARD slanted braces onto grey apron!
    #     - West 2 square AC outdoor units tucked snugly against West white dwarf parapet (outside railing)!
    #     - Raised L-shaped orange anti-slip tile court inside railing + cool blue-grey waterproof perimeter apron!
    #     - Detailed 3 vertical chillers (3 stacked west intake louvers) + 0551 penthouse visor & curb!
    # -------------------------------------------------------------------------
    for nm in (
        "Gate1B_Roof_LTileDeck",
        "Gate1B_Roof_SlantedBraceRail",
        "Gate1B_RoofMech_West2ACUnits",
        "Gate1B_RoofMech_3Chillers",
        "Gate1B_RoofPH_Stairhouse",
        "Gate1B_RoofPH_FireBoxAndPipe",
        "Gate1B_RoofPH_SouthLadder",
    ):
        _remove_obj(nm)

    # Railing centerline coordinates (orange tile court boundary)
    rx_w = -1.960             # Leaves 0.853 m West apron for the 2 AC units snug against white parapet (-2.813)!
    rx_ne = 8.850             # North railing terminates cleanly at penthouse North wall right east of red fire box (012120.png)!
    rx_e = 10.950             # 0.67 m inside East parapet & +0.30 m East of chiller plinth (10.650)!
    rx_set = C.SET_X + 0.860  # +2.907
    ry_n = 2.380              # Set back 1.464 m from Y_N -> 100% hidden from CAM_HERO_SHOWCASE!
    ry_s = C.Y_S + 0.860      # -12.560
    ry_set = C.SET3_Y + 0.860 # -9.730

    # (i) L-Shaped Waterproof Concrete Apron (mat 0) + Raised Orange Anti-Slip Tile Court (mat 1)
    bm_deck = bmesh.new()
    z_d0, z_d1, z_t1 = C.H_TOP + GAP, C.H_TOP + 0.048, C.H_TOP + 0.062  # 9.263..9.308..9.322
    apron_zones = [
        (C.X_W + 0.246, C.SET_X + 0.246, C.SET3_Y + 0.246, C.Y_N - 0.246),
        (C.SET_X + 0.250, 7.792, C.Y_S + 0.246, C.Y_N - 0.246),
        (7.796, C.X_E - 0.246, -4.670, C.Y_N - 0.246),
        (7.796, C.X_E - 0.246, C.Y_S + 0.246, -7.906),
    ]
    for x0, x1, y0, y1 in apron_zones:
        add_box_bm(bm_deck, (x0, y0, z_d0), (x1, y1, z_d1), mat_index=0)

    # Raised L-shaped orange tile court strictly inside railing perimeter (North wing stops cleanly at rx_ne=8.85!)
    tile_court_zones = [
        (rx_w - 0.06, rx_set - 0.002, ry_set - 0.06, ry_n + 0.06),      # West-North wing
        (rx_set, 7.094, ry_s - 0.06, ry_n + 0.06),                      # Center full strip (West of chiller plinth X=7.100!)
        (7.096, 7.792, -8.264, ry_n + 0.06),                            # Directly West of penthouse door & North of chillers
        (7.796, rx_ne + 0.06, -4.540, ry_n + 0.06),                     # North of penthouse up to rx_ne railing termination
        (7.096, rx_e + 0.06, ry_s - 0.06, -11.076),                     # South of 3 chillers up to East rail
    ]
    for x0, x1, y0, y1 in tile_court_zones:
        add_box_bm(bm_deck, (x0, y0, z_d1), (x1, y1, z_t1), mat_index=1)

    create_mesh_object(
        "Gate1B_Roof_LTileDeck", bm_deck,
        [pal["rooftop_apron_grey"], pal["rooftop_orange_tile"]], col_details, uv_scale=0.5,
    )

    # (ii) East 0551 Stairwell Penthouse (matching 012120_997.png: pale mint-white, dark door + visor, dark base curb!)
    ph_x0, ph_x1 = 7.800, 11.676
    ph_y0, ph_y1 = -7.900, -4.680
    ph_z0, ph_z1 = C.H_TOP + GAP, C.H_TOP + 2.150  # 9.263..11.410
    door_y0, door_y1, door_z1 = -6.800, -5.800, 11.200
    recess_d = 0.120

    bm_ph = bmesh.new()
    # 0=rooftop_ph_wall, 1=corr_door_steel, 2=rooftop_coping_bluegrey, 3=rooftop_chiller_plinth (base curb)
    add_box_bm(bm_ph, (ph_x0 + recess_d, ph_y0, ph_z0), (ph_x1, ph_y1, ph_z1), mat_index=0)
    add_box_bm(bm_ph, (ph_x0, ph_y0, ph_z0), (ph_x0 + recess_d, door_y0, ph_z1), mat_index=0)
    add_box_bm(bm_ph, (ph_x0, door_y1, ph_z0), (ph_x0 + recess_d, ph_y1, ph_z1), mat_index=0)
    add_box_bm(bm_ph, (ph_x0, door_y0, door_z1), (ph_x0 + recess_d, door_y1, ph_z1), mat_index=0)
    # Recessed steel rooftop access door + handle + door rain visor
    add_box_bm(bm_ph, (ph_x0 + recess_d - 0.032, door_y0 + 0.02, ph_z0 + 0.02), (ph_x0 + recess_d, door_y1 - 0.02, door_z1 - 0.02), mat_index=1)
    add_box_bm(bm_ph, (ph_x0 + recess_d - 0.068, door_y0 + 0.11, 10.22), (ph_x0 + recess_d - 0.032, door_y0 + 0.24, 10.26), mat_index=2)
    add_box_bm(bm_ph, (ph_x0 - 0.140, door_y0 - 0.08, door_z1 + 0.02), (ph_x0 - 0.002, door_y1 + 0.08, door_z1 + 0.085), mat_index=2)
    # Base concrete skirt around West/North/South bottom edge (strictly clearing fire box & ladder!)
    add_box_bm(bm_ph, (ph_x0 - 0.060, ph_y0 - 0.050, 9.325), (ph_x0 - 0.003, door_y0 - 0.01, 9.420), mat_index=3)
    add_box_bm(bm_ph, (ph_x0 - 0.060, door_y1 + 0.01, 9.325), (ph_x0 - 0.003, ph_y1 + 0.050, 9.420), mat_index=3)
    # Roof coping cap
    add_box_bm(bm_ph, (ph_x0 - 0.04, ph_y0 - 0.04, ph_z1), (ph_x1 + 0.002, ph_y1 + 0.04, ph_z1 + 0.065), mat_index=2)
    create_mesh_object(
        "Gate1B_RoofPH_Stairhouse", bm_ph,
        [pal["rooftop_ph_wall"], pal["corr_door_steel"], pal["rooftop_coping_bluegrey"], pal["rooftop_chiller_plinth"]],
        col_details, uv_scale=0.35,
    )

    # (ii-b) Red Fire-Hose Box + Grey Vertical Downspout EAST of Fire Box (matching 012120_997.png!)
    bm_fb = bmesh.new()
    # 0=rooftop_firebox_red, 1=pipe_grey
    add_box_bm(bm_fb, (7.960, ph_y1 + 0.006, 9.680), (8.660, ph_y1 + 0.246, 10.720), bevel_r=0.008, mat_index=0)
    add_box_bm(bm_fb, (8.020, ph_y1 + 0.246, 9.740), (8.600, ph_y1 + 0.264, 10.660), mat_index=0)
    # Grey downspout on North wall EAST of red fire box & north railing termination (X=9.420, lands on grey apron!)
    n_faces_before = len(bm_fb.faces)
    _add_pipe_run_bm(
        bm_fb,
        [
            (9.420, ph_y1 + 0.045, 11.395),
            (9.420, ph_y1 + 0.105, 11.275),
            (9.420, ph_y1 + 0.105, 9.450),
            (9.420, ph_y1 + 0.170, 9.365),
        ],
        0.036, seg=12, mat_index=1,
    )
    for f in bm_fb.faces[n_faces_before:]:
        f.material_index = 1
    create_mesh_object(
        "Gate1B_RoofPH_FireBoxAndPipe", bm_fb,
        [pal["rooftop_firebox_red"], pal["pipe_grey"]], col_details, uv_scale=1.0,
    )

    # (ii-c) Maintenance Ladder moved to Penthouse WEST Wall South of Steel Door (100% clear of 3 chillers, matching 012124_954.png!)
    bm_lad = bmesh.new()
    ly0, ly1 = -7.620, -7.180
    lx_rail = ph_x0 - 0.140   # 7.660 (80 mm clear west of base curb 7.740 & 100 mm clear of coping 7.760!)
    for ly in (ly0, ly1):
        _add_pipe_run_bm(
            bm_lad,
            [
                (lx_rail, ly, 9.338),
                (lx_rail, ly, 11.720),
                (ph_x0 + 0.180, ly, 11.720),
                (ph_x0 + 0.180, ly, 11.482),
            ],
            0.018, seg=10, mat_index=0,
        )
        for bz in (9.75, 10.55, 11.25):
            add_box_bm(bm_lad, (lx_rail, ly - 0.014, bz - 0.014), (ph_x0 - 0.004, ly + 0.014, bz + 0.014), mat_index=0)
    for ri in range(7):
        rz = 9.58 + ri * 0.295
        add_cyl_bm(bm_lad, (lx_rail, ly0, rz), (lx_rail, ly1, rz), 0.012, 0.012, seg=8, mat_index=0)
    create_mesh_object("Gate1B_RoofPH_SouthLadder", bm_lad, [pal["stand_steel"]], col_details, uv_scale=1.0)

    # (iii) 3 Large Vertical Chillers South of Penthouse (matching 012124_954.png: 3 stacked louvers on West face!)
    bm_ch = bmesh.new()
    # 0=rooftop_chiller_plinth, 1=rooftop_chiller_body, 2=ac_grille_dark
    add_box_bm(bm_ch, (7.100, -11.070, 9.311), (10.650, -8.270, 9.520), mat_index=0)
    for i in range(3):
        cx0 = 7.280 + i * 1.120
        cx1 = 8.200 + i * 1.120
        cxm = 0.5 * (cx0 + cx1)
        # Main vertical pale-grey chiller cabinet (Z=9.523..11.100 -> 100% hidden from street!)
        add_box_bm(bm_ch, (cx0, -10.800, 9.523), (cx1, -8.550, 11.100), bevel_r=0.014, mat_index=1)
        # 3 stacked horizontal louvered intake panels on West face (facing the rooftop court, exact 012124 look!)
        for li in range(3):
            lz0 = 9.720 + li * 0.410
            lz1 = lz0 + 0.340
            add_box_bm(bm_ch, (cx0 - 0.012, -10.60, lz0), (cx0, -8.75, lz1), mat_index=2)
            # Horizontal louver slats inside panel
            for si in range(5):
                sz = lz0 + 0.04 + si * 0.062
                add_box_bm(bm_ch, (cx0 - 0.020, -10.56, sz), (cx0 - 0.012, -8.79, sz + 0.014), mat_index=1)
        # South-face large intake grille panel
        add_box_bm(bm_ch, (cx0 + 0.08, -10.812, 9.72), (cx1 - 0.08, -10.800, 10.90), mat_index=2)
        # Dual top exhaust fan shrouds
        for fy in (-10.22, -9.13):
            add_cyl_bm(bm_ch, (cxm, fy, 11.100), (cxm, fy, 11.185), 0.34, 0.32, seg=18, mat_index=0)
            add_cyl_bm(bm_ch, (cxm, fy, 11.160), (cxm, fy, 11.190), 0.26, 0.26, seg=16, mat_index=2)
    create_mesh_object(
        "Gate1B_RoofMech_3Chillers", bm_ch,
        [pal["rooftop_chiller_plinth"], pal["rooftop_chiller_body"], pal["ac_grille_dark"]], col_details, uv_scale=0.5,
    )

    # (iv) West 2 Square AC Outdoor Units tucked snugly against West white dwarf parapet (OUTSIDE safety rail!)
    #      West parapet inner face = -2.813 (coping lip -2.791); railing = -1.960.
    #      Units at X[-2.740, -2.180] -> +5.1 cm clear of coping, -22 cm clear of railing!
    bm_wac = bmesh.new()
    # 0=rooftop_plinth_concrete, 1=rooftop_ac_body, 2=ac_grille_dark
    west_ac_ys = ((-8.950, -7.850), (-1.250, -0.150))
    for wy0, wy1 in west_ac_ys:
        wym = 0.5 * (wy0 + wy1)
        # Twin concrete sleeper pads on grey apron (Z=9.311..9.383)
        add_box_bm(bm_wac, (-2.740, wy0 + 0.08, 9.311), (-2.180, wy0 + 0.24, 9.383), mat_index=0)
        add_box_bm(bm_wac, (-2.740, wy1 - 0.24, 9.311), (-2.180, wy1 - 0.08, 9.383), mat_index=0)
        # Square AC outdoor chassis (Z=9.385..10.325)
        add_box_bm(bm_wac, (-2.735, wy0, 9.385), (-2.185, wy1, 10.325), bevel_r=0.012, mat_index=1)
        # Prominent East-facing circular dark fan grille + radial guard ring (visible right behind railing like 012109.png!)
        add_cyl_bm(bm_wac, (-2.185, wym, 9.860), (-2.165, wym, 9.860), 0.34, 0.33, seg=24, mat_index=2)
        add_cyl_bm(bm_wac, (-2.165, wym, 9.860), (-2.156, wym, 9.860), 0.12, 0.11, seg=16, mat_index=1)
        # Protective horizontal grille slats across circular fan
        for gi in (-2, -1, 0, 1, 2):
            gz = 9.860 + gi * 0.11
            half_chord = math.sqrt(max(0.01, 0.32 * 0.32 - (gi * 0.11) ** 2))
            add_box_bm(bm_wac, (-2.163, wym - half_chord, gz - 0.008), (-2.155, wym + half_chord, gz + 0.008), mat_index=1)
    create_mesh_object(
        "Gate1B_RoofMech_West2ACUnits", bm_wac,
        [pal["rooftop_plinth_concrete"], pal["rooftop_ac_body"], pal["ac_grille_dark"]], col_details, uv_scale=0.6,
    )

    # (v) L-Shaped Perimeter Safety Railing with Dense Vertical Pickets + Concrete Plinths + OUTWARD Slanted Braces!
    #     Terminates cleanly at penthouse North wall (near red fire box) & East side behind chillers ->
    #     ZERO railing crossing in front of the 3 chillers!
    bm_rf = bmesh.new()
    # 0=rooftop_rail_grey, 1=rooftop_plinth_concrete
    z_base_tile = 9.325
    z_base_apron = 9.311
    z_top = 10.420
    z_bot = 9.480

    rail_loop = [
        (rx_ne, -4.520),     # Terminates cleanly against penthouse North wall right east of red fire box (012120.png)!
        (rx_ne, ry_n),       # Straight North run bounding walkable north orange-tile court
        (rx_w, ry_n),
        (rx_w, ry_set),
        (rx_set, ry_set),
        (rx_set, ry_s),
        (rx_e, ry_s),
        (rx_e, -8.100),      # Turns along East edge behind chillers -> West face of chillers 100% OPEN!
    ]
    _add_pipe_run_bm(bm_rf, [(p[0], p[1], z_top) for p in rail_loop], 0.022, seg=10, mat_index=0)
    _add_pipe_run_bm(bm_rf, [(p[0], p[1], z_bot) for p in rail_loop], 0.016, seg=10, mat_index=0)

    def _near_west_ac(px: float, py: float) -> bool:
        if abs(px - rx_w) > 0.15:
            return False
        for wy0, wy1 in west_ac_ys:
            if (wy0 - 0.25) <= py <= (wy1 + 0.25):
                return True
        return False

    for i in range(len(rail_loop) - 1):
        ax, ay = rail_loop[i]
        bx, by = rail_loop[i + 1]
        seg_l = math.hypot(bx - ax, by - ay)
        if seg_l < 0.05:
            continue
        # Left normal of rail_loop points INWARD toward court, so OUTWARD toward parapet is (-inx, -iny)!
        inx, iny = _left_norm_2d((ax, ay), (bx, by))
        outx, outy = -inx, -iny
        # Outward slanted braces on all open perimeter segments (skip tight last east segment behind chillers)
        allow_brace = i in (0, 1, 2, 3, 4, 5)

        n_div = max(1, int(round(seg_l / 1.95)))
        post_ts: list[float] = []
        for k in range(n_div + (1 if i == len(rail_loop) - 2 else 0)):
            t = k / float(n_div)
            post_ts.append(t)
            px = ax + t * (bx - ax)
            py = ay + t * (by - ay)
            # Main post + square concrete plinth block
            add_box_bm(bm_rf, (px - 0.095, py - 0.095, z_base_tile), (px + 0.095, py + 0.095, z_base_tile + 0.125), mat_index=1)
            add_cyl_bm(bm_rf, (px, py, z_base_tile + 0.12), (px, py, z_top), 0.019, 0.019, seg=10, mat_index=0)
            # Outward slanted diagonal brace (斜撑) toward parapet wall onto small concrete anchor block on grey apron!
            if allow_brace and (0 < k < n_div) and (not _near_west_ac(px, py)):
                ox = px + outx * 0.42
                oy = py + outy * 0.42
                # Verify anchor stays strictly inside parapet inner faces!
                if (C.X_W + 0.34 <= ox <= C.X_E - 0.34) and (C.Y_S + 0.34 <= oy <= C.Y_N - 0.34):
                    add_box_bm(bm_rf, (ox - 0.075, oy - 0.075, z_base_apron), (ox + 0.075, oy + 0.075, z_base_apron + 0.105), mat_index=1)
                    add_cyl_bm(bm_rf, (px, py, 10.16), (ox, oy, z_base_apron + 0.095), 0.014, 0.014, seg=8, mat_index=0)

        # Dense vertical pickets (~0.21 m pitch matching real game rooftop screenshots!)
        n_pickets = max(2, int(round(seg_l / 0.21)))
        for pi in range(1, n_pickets):
            pt = pi / float(n_pickets)
            if any(abs(pt - post_t) * seg_l < 0.085 for post_t in post_ts):
                continue
            px = ax + pt * (bx - ax)
            py = ay + pt * (by - ay)
            add_cyl_bm(bm_rf, (px, py, z_bot), (px, py, z_top), 0.010, 0.010, seg=8, mat_index=0)

    create_mesh_object(
        "Gate1B_Roof_SlantedBraceRail", bm_rf,
        [pal["rooftop_rail_grey"], pal["rooftop_plinth_concrete"]], col_details, uv_scale=1.0,
    )

    # -------------------------------------------------------------------------
    # 1C. Upgrade 3 Shop Awnings / Fascia Boxes in v42 Coordinates with Step 7 Mats
    #     (Smooth 12-wave Showa scalloped Kutsuya awning + chunky S02 + tall S08 + S09 + S10 under 2F slab!)
    # -------------------------------------------------------------------------
    y_n_cl = C.Y_N + 0.004
    x_w_cl = C.X_W - 0.004
    for old_nm in ("Gate1B_1F_DryCleanerFascia", "Gate1B_1F_KutsuyaAwning", "Gate1B_1F_HonBookstoreAwning"):
        _remove_obj(old_nm)

    # 1. Dry Cleaner Chunky Fascia (v42: Y=4.356..4.644, Z=2.750..3.980!)
    bm_dc = bmesh.new()
    add_box_bm(
        bm_dc,
        (C.CLEAN_FASCIA_X0, C.Y_CLEAN_BELT + 0.012, C.CLEAN_FASCIA_Z0),
        (C.CLEAN_FASCIA_X1, C.CLEAN_FASCIA_Y1, C.CLEAN_FASCIA_Z1),
        bevel_r=0.008, mat_index=0,
    )
    add_box_bm(bm_dc, (4.220, y_n_cl, 0.150), (4.456, 3.980, C.CLEAN_FASCIA_Z0 - 0.004), mat_index=1)
    add_box_bm(bm_dc, (11.044, y_n_cl, 0.150), (11.280, 3.980, C.CLEAN_FASCIA_Z0 - 0.004), mat_index=1)
    create_mesh_object(
        "Gate1B_1F_DryCleanerFascia", bm_dc,
        [pal["clean_housing_white"], pal["clean_pink_frame"]], col_details, uv_scale=0.5,
    )

    # 2. Kutsuya Awning (v42: tall thick S08 box Z=2.75..4.70 m + smooth 12-wave Showa ochre scalloped awning!)
    bm_kt = bmesh.new()
    x_kt_in = C.X_BAL2_W - 0.019    # -4.142 (-5 mm clear of 2F coping -4.137!)
    x_kt_out = C.X_BAL2_W - 0.111   # -4.234 (9.2 cm chunky box matching 0384!)
    add_box_bm(bm_kt, (x_kt_out, C.Y_KUTSU_END + 0.100, 2.750), (x_kt_in, C.Y_KUTSU_END + 3.100, 4.700), bevel_r=0.008, mat_index=1)
    y0_k, y1_k = C.Y_KUTSU_END + 0.200, C.Y_KUTSU_END + 3.000
    x_front_awn = C.X_BAL2_W + 0.003  # -4.120
    _add_sloped_awning_bm(
        bm_kt, x_back=-3.480, x_front=x_front_awn, y0=y0_k, y1=y1_k,
        z_back=2.740, z_front=2.360, thickness=0.042, valance_drop=0.0, scallop_count=0, mat_index=0,
    )
    # Smooth 12-wave Showa curved scalloped valance hanging cleanly from Z=2.316 down to Z=2.196!
    n_waves = 12
    wy_step = (y1_k - y0_k) / n_waves
    z_vtop = 2.316
    drop_base, drop_wave = 0.055, 0.066
    vx0, vx1 = x_front_awn, x_front_awn + 0.024
    for wi in range(n_waves):
        wa = y0_k + wi * wy_step
        wb = y0_k + (wi + 1) * wy_step
        n_sub = 6
        pts_o, pts_i = [], []
        pts_o.append(bm_kt.verts.new((vx0, wa, z_vtop)))
        pts_o.append(bm_kt.verts.new((vx0, wb, z_vtop)))
        pts_i.append(bm_kt.verts.new((vx1, wa, z_vtop)))
        pts_i.append(bm_kt.verts.new((vx1, wb, z_vtop)))
        for si in range(n_sub + 1):
            frac = 1.0 - (si / float(n_sub))
            yy = wa + frac * (wb - wa)
            zz = z_vtop - drop_base - drop_wave * math.sin(frac * math.pi)
            pts_o.append(bm_kt.verts.new((vx0, yy, zz)))
            pts_i.append(bm_kt.verts.new((vx1, yy, zz)))
        bm_kt.faces.new(pts_o).material_index = 0
        bm_kt.faces.new(list(reversed(pts_i))).material_index = 0
        nv = len(pts_o)
        for k in range(nv):
            nk = (k + 1) % nv
            bm_kt.faces.new((pts_o[k], pts_i[k], pts_i[nk], pts_o[nk])).material_index = 0
    for sy in (C.Y_KUTSU_END + 0.350, C.Y_KUTSU_END + 2.850):
        add_box_bm(bm_kt, (-3.480, sy - 0.025, 2.755), (x_w_cl, sy + 0.025, 2.825), mat_index=2)
    create_mesh_object(
        "Gate1B_1F_KutsuyaAwning", bm_kt,
        [pal["kutsu_awning"], pal["dark_bronze"], pal["stand_steel"]], col_details, uv_scale=0.5,
    )

    # 3. Hon Bookstore Awning (v42: S09 at X[-4.179, -4.142] Z[2.65, 4.05] + S10 at X[-4.10, -3.70] Z[1.15, 3.05]!)
    bm_hn = bmesh.new()
    x_hn_in = C.X_BAL2_W - 0.019    # -4.142
    x_hn_out = C.X_BAL2_W - 0.056   # -4.179
    add_box_bm(bm_hn, (x_hn_out, C.Y_HON_END + 0.350, 2.650), (x_hn_in, C.Y_KUTSU_END - 0.350, 4.050), bevel_r=0.005, mat_index=1)
    _add_sloped_awning_bm(
        bm_hn, x_back=-3.480, x_front=x_front_awn,
        y0=C.Y_HON_END + 0.200, y1=C.Y_KUTSU_END - 0.200,
        z_back=2.760, z_front=2.420, thickness=0.042, valance_drop=0.085, scallop_count=0, mat_index=0,
    )
    for sy in (C.Y_HON_END + 0.450, -6.500, C.Y_KUTSU_END - 0.450):
        add_box_bm(bm_hn, (-3.480, sy - 0.025, 2.755), (x_w_cl, sy + 0.025, 2.825), mat_index=3)
    # S10 BOOKS/DVD vertical blade sign (0.40 x 1.90 m, Z=1.150..3.050 -> 10 mm clear below 2F walkway slab 3.060!)
    add_box_bm(bm_hn, (-4.100, C.Y_HON_END - 0.220, 1.150), (-3.700, C.Y_HON_END - 0.140, 3.050), bevel_r=0.006, mat_index=2)
    for hx in (-4.020, -3.780):
        add_box_bm(bm_hn, (hx - 0.015, C.Y_HON_END - 0.195, 3.050), (hx + 0.015, C.Y_HON_END - 0.165, 3.057), mat_index=3)
    for bz in (1.550, 2.650):
        add_box_bm(bm_hn, (-3.700, C.Y_HON_END - 0.195, bz - 0.018), (x_w_cl, C.Y_HON_END - 0.165, bz + 0.018), mat_index=3)
    create_mesh_object(
        "Gate1B_1F_HonBookstoreAwning", bm_hn,
        [pal["hon_awning_blue"], pal["hon_sign_green"], pal["blade_coral"], pal["stand_steel"]], col_details, uv_scale=0.5,
    )
    return names


# =============================================================================
# 2. ALL 4 FACADES v42 TRUE 3D STAGGERED SLIDING WINDOWS, DOORS, SILLS & S01
# =============================================================================
def build_all_windows_and_s01_v42(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[str]:
    names: list[str] = []

    # --- NORTH FACADE ---
    w283 = C.WIN283_X1 - C.WIN283_X0
    mull_fracs_283 = sorted([(C.WIN283_X1 - mx) / w283 for mx in C.WIN283_MULL_XS])
    _build_staggered_sliding_window(
        "Step7_Win_2F_North_283", "N", C.Y_N, C.WIN283_X0, C.WIN283_X1, C.WIN283_Z0, C.WIN283_Z1,
        n_panes=6, pal=pal, col=col, glass_key="glass_upper_283", custom_mull_fracs=mull_fracs_283,
    )
    xc_283 = 0.5 * (C.WIN283_X0 + C.WIN283_X1)
    zc_283 = 0.5 * (C.WIN283_Z0 + C.WIN283_Z1)
    s01_w = 3.980
    s01_h = s01_w / (1024.0 / 309.0)  # 1.2010 m (0% stretch!)
    _add_sign_quad_y(
        "Step7_Sign_S01_283Tape",
        xc_283 - s01_w * 0.5, xc_283 + s01_w * 0.5,
        C.Y_N - 0.088,
        zc_283 - s01_h * 0.5, zc_283 + s01_h * 0.5,
        facing_north=True, mat=pal["sign_S01_283"], col=col,
    )
    # 2F North Tree-Back Frosted Window (v42 narrowed to 1.80 m!)
    _build_staggered_sliding_window(
        "Step7_Win_2F_North_TreeFrosted", "N", C.Y_N, C.WIN2F_TREE_X0, C.WIN2F_TREE_X1, C.WIN2F_TREE_Z0, C.WIN2F_TREE_Z1,
        n_panes=2, pal=pal, col=col, glass_key="glass_frosted",
    )
    # 2F North P2.1 Meeting Room Window (slim sealed mode)
    _build_staggered_sliding_window(
        "Step7_Win_2F_North_P21", "N", C.Y_N + 0.011, C.MEET_WIN1_X0, C.MEET_WIN1_X1, C.MEET_WIN_Z0, C.MEET_WIN_Z1,
        n_panes=3, pal=pal, col=col, glass_key="glass_upper_sky",
        recess_d=0.010, slim_sealed_mode=True, sill_d_start=-0.004,
    )
    # 3F North Main 6.30 m + President's 3.60 m
    _build_staggered_sliding_window(
        "Step7_Win_3F_North_Main", "N", C.Y0_3F, C.WIN3F_MAIN_X0, C.WIN3F_MAIN_X1, C.WIN3F_Z0, C.WIN3F_Z1,
        n_panes=4, pal=pal, col=col, glass_key="glass_upper_sky",
    )
    _build_staggered_sliding_window(
        "Step7_Win_3F_North_Pres", "N", C.Y0_3F, C.WIN3F_PRES_X0, C.WIN3F_PRES_X1, C.WIN3F_Z0, C.WIN3F_Z1,
        n_panes=3, pal=pal, col=col, glass_key="glass_upper_sky",
    )
    names.extend([
        "Step7_Win_2F_North_283", "Step7_Sign_S01_283Tape", "Step7_Win_2F_North_TreeFrosted",
        "Step7_Win_2F_North_P21", "Step7_Win_3F_North_Main", "Step7_Win_3F_North_Pres",
    ])

    # --- WEST FACADE (v42: 0010 curtain-aligned twin 2.35m + 2F Terrace Door + symmetric equal 4-pane Dance twin windows + 3F Terrace Door!) ---
    for tag, yr, z_rng, npanes, gkey, is_d in [
        ("Step7_Win_2F_West_Bay1N", C.WEST_2F_BAY1_N_Y, C.WEST_2F_WIN_Z, 2, "glass_upper_283", False),
        ("Step7_Win_2F_West_Bay1S", C.WEST_2F_BAY1_S_Y, C.WEST_2F_WIN_Z, 2, "glass_upper_283", False),
        ("Step7_Win_2F_West_Bay2N", C.WEST_2F_BAY2_N_Y, C.WEST_2F_WIN_Z, 2, "glass_upper_sky", False),
        ("Step7_Win_2F_West_Bay2S", C.WEST_2F_BAY2_S_Y, C.WEST_2F_WIN_Z, 2, "glass_upper_sky", False),
        ("Step7_Door_2F_West_Terrace", C.WEST_2F_TERRACE_DOOR_Y, C.WEST_2F_TERRACE_DOOR_Z, 2, "glass_upper_sky", True),
        ("Step7_Win_3F_West_NW1", C.WEST_3F_NW1_Y, C.DANCE_W_WIN_Z, 2, "glass_upper_sky", False),
        ("Step7_Win_3F_West_NW2", C.WEST_3F_NW2_Y, C.DANCE_W_WIN_Z, 2, "glass_upper_sky", False),
        ("Step7_Door_3F_West_Terrace", C.WEST_3F_TERRACE_DOOR_Y, C.WEST_3F_TERRACE_DOOR_Z, 2, "glass_upper_sky", True),
        ("Step7_Win_3F_West_Dance2", C.DANCE_W_WIN2_Y, C.DANCE_W_WIN_Z, 4, "glass_upper_sky", False),  # Equal 4-pane North Dance!
        ("Step7_Win_3F_West_Dance1", C.DANCE_W_WIN1_Y, C.DANCE_W_WIN_Z, 4, "glass_upper_sky", False),  # Equal 4-pane South Dance!
    ]:
        _build_staggered_sliding_window(
            tag, "W", C.X_W, yr[0], yr[1], z_rng[0], z_rng[1],
            n_panes=npanes, pal=pal, col=col, glass_key=gkey, is_door=is_d, add_sill=(not is_d),
        )
        names.append(tag)

    # --- EAST FACADE (Curated 8 Windows, Dual BVH = 0 vs P2.1 / 0551 / store_1f / store_3f!) ---
    _build_staggered_sliding_window(
        "Step7_Win_3F_East_Pres", "E", C.X_E, C.PRES_E_WIN_Y0, C.PRES_E_WIN_Y1, C.WIN3F_Z0, C.WIN3F_Z1,
        n_panes=3, pal=pal, col=col, glass_key="glass_upper_sky",
    )
    _build_staggered_sliding_window(
        "Step7_Win_2F_East_P21Main", "E", C.X_E + 0.011, C.MEET_WIN2_Y0, C.MEET_WIN2_Y1, C.MEET_WIN_Z0, C.MEET_WIN_Z1,
        n_panes=4, pal=pal, col=col, glass_key="glass_upper_sky", recess_d=0.010, slim_sealed_mode=True,
    )
    _build_staggered_sliding_window(
        "Step7_Win_2F_East_P21Sub", "E", C.X_E + 0.011, C.MEET_WIN3_Y0, C.MEET_WIN3_Y1, C.MEET_WIN_Z0, C.MEET_WIN_Z1,
        n_panes=2, pal=pal, col=col, glass_key="glass_upper_sky", recess_d=0.010, slim_sealed_mode=True,
    )
    _build_staggered_sliding_window(
        "Step7_Win_East_Stair15F", "E", C.X_E, C.STAIR_WIN_Y0, C.STAIR_WIN_Y1, C.STAIR_WIN_15F_Z0, C.STAIR_WIN_15F_Z1,
        n_panes=2, pal=pal, col=col, glass_key="glass_frosted",
    )
    _build_staggered_sliding_window(
        "Step7_Win_East_Stair25F", "E", C.X_E, C.STAIR_WIN_Y0, C.STAIR_WIN_Y1, C.STAIR_WIN_25F_Z0, C.STAIR_WIN_25F_Z1,
        n_panes=2, pal=pal, col=col, glass_key="glass_frosted",
    )
    _build_staggered_sliding_window(
        "Step7_Win_2F_East_SE", "E", C.X_E, C.SE2F_WIN_Y0, C.SE2F_WIN_Y1, C.SE2F_WIN_Z0, C.SE2F_WIN_Z1,
        n_panes=2, pal=pal, col=col, glass_key="glass_upper_sky",
    )
    _build_staggered_sliding_window(
        "Step7_Win_1F_East_Store1F", "E", C.X_E, C.STORE1F_E_WIN_Y0 + 0.022, C.STORE1F_E_WIN_Y1 - 0.022,
        C.STORE1F_E_WIN_Z0 + 0.022, C.STORE1F_E_WIN_Z1 - 0.022,
        n_panes=2, pal=pal, col=col, glass_key="glass_frosted", recess_d=0.052, slim_sealed_mode=True,
    )
    _build_staggered_sliding_window(
        "Step7_Win_3F_East_Store3F", "E", C.X_E + 0.011, C.STORE3F_E_WIN_Y0 + 0.022, C.STORE3F_E_WIN_Y1 - 0.022,
        C.STORE3F_E_WIN_Z0 + 0.022, C.STORE3F_E_WIN_Z1 - 0.022,
        n_panes=2, pal=pal, col=col, glass_key="glass_frosted", recess_d=0.055, slim_sealed_mode=True,
    )
    names.extend([
        "Step7_Win_3F_East_Pres", "Step7_Win_2F_East_P21Main", "Step7_Win_2F_East_P21Sub",
        "Step7_Win_East_Stair15F", "Step7_Win_East_Stair25F", "Step7_Win_2F_East_SE",
        "Step7_Win_1F_East_Store1F", "Step7_Win_3F_East_Store3F",
    ])

    # --- SOUTH FACADE (v42: recessed 2F SW window at SET2_Y + 3F Annex frosted high win + 3-story corr + 2F/3F SE balcony doors + 1F SE high WC win!) ---
    _build_staggered_sliding_window(
        "Step7_Win_1F_South_Corr", "S", C.Y_S, C.SOUTH_1F_CORR_X0, C.SOUTH_1F_CORR_X1, C.SOUTH_1F_WIN_Z0, C.SOUTH_1F_WIN_Z1,
        n_panes=2, pal=pal, col=col, glass_key="glass_upper_sky",
    )
    _build_staggered_sliding_window(
        "Step7_Win_1F_South_SE", "S", C.Y_S, C.SOUTH_1F_SE_X0, C.SOUTH_1F_SE_X1, C.SOUTH_1F_SE_WIN_Z0, C.SOUTH_1F_SE_WIN_Z1,
        n_panes=4, pal=pal, col=col, glass_key="glass_frosted",
    )
    _build_staggered_sliding_window(
        "Step7_Win_2F_South_SW", "S", C.SET2_Y, C.SW2F_S_WIN_X0, C.SW2F_S_WIN_X1, C.SW2F_S_WIN_Z0, C.SW2F_S_WIN_Z1,
        n_panes=2, pal=pal, col=col, glass_key="glass_upper_sky",
    )
    _build_staggered_sliding_window(
        "Step7_Win_2F_South_0010Corr", "S", C.Y_S, C.CORR0010_S_WIN_X0, C.CORR0010_S_WIN_X1,
        C.CORR0010_S_WIN_Z0, C.CORR0010_S_WIN_Z1,
        n_panes=2, pal=pal, col=col, glass_key="glass_frosted",
    )
    _build_staggered_sliding_window(
        "Step7_Win_2F_South_Corr", "S", C.Y_S, C.SOUTH_2F_CORR_X0, C.SOUTH_2F_CORR_X1, C.SOUTH_2F_CORR_Z0, C.SOUTH_2F_CORR_Z1,
        n_panes=2, pal=pal, col=col, glass_key="glass_upper_sky",
    )
    _build_staggered_sliding_window(
        "Step7_Door_2F_South_Balc", "S", C.Y_S,
        C.SOUTH_2F_BALC_DOOR_X0, C.SOUTH_2F_BALC_DOOR_X1, C.SOUTH_2F_BALC_DOOR_Z0, C.SOUTH_2F_BALC_DOOR_Z1,
        n_panes=4, pal=pal, col=col, glass_key="glass_upper_sky", is_door=True, add_sill=False,
    )
    _build_staggered_sliding_window(
        "Step7_Win_3F_South_Annex", "S", C.Y_S, C.ANNEX3F_S_WIN_X0, C.ANNEX3F_S_WIN_X1,
        C.ANNEX3F_S_WIN_Z0, C.ANNEX3F_S_WIN_Z1,
        n_panes=2, pal=pal, col=col, glass_key="glass_frosted",
    )
    _build_staggered_sliding_window(
        "Step7_Win_3F_South_Corr", "S", C.Y_S, C.CORR3F_S_WIN_X0, C.CORR3F_S_WIN_X1,
        C.CORR3F_S_WIN_Z0, C.CORR3F_S_WIN_Z1,
        n_panes=2, pal=pal, col=col, glass_key="glass_upper_sky",
    )
    _build_staggered_sliding_window(
        "Step7_Door_3F_South_Store3F", "S", C.Y_S - 0.011,
        C.STORE3F_S_DOOR_X0 + 0.030, C.STORE3F_S_DOOR_X1 - 0.030,
        C.STORE3F_S_DOOR_Z0 + 0.030, C.STORE3F_S_DOOR_Z1 - 0.030,
        n_panes=4, pal=pal, col=col, glass_key="glass_upper_sky",
        recess_d=0.038, is_door=True, add_sill=False, slim_sealed_mode=True,
    )
    names.extend([
        "Step7_Win_1F_South_Corr", "Step7_Win_1F_South_SE", "Step7_Win_2F_South_SW",
        "Step7_Win_2F_South_0010Corr", "Step7_Win_2F_South_Corr", "Step7_Door_2F_South_Balc",
        "Step7_Win_3F_South_Annex", "Step7_Win_3F_South_Corr", "Step7_Door_3F_South_Store3F",
    ])
    return names


# =============================================================================
# 3. 1F PET SHOP (NORTH + v42 WEST 3-BAY DEEP GLASS DOORS + S06/S07/S14)
# =============================================================================
def build_1f_pet_shop_v42(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[str]:
    names: list[str] = []

    # --- 3A. Pet Shop North Anodized Storefront Frame & Double Glass Doors ---
    x0, x1 = C.PET_X0 + 0.004, C.PET_X1 - 0.004
    z0, z1 = C.PET_Z0 + 0.004, C.PET_Z1 - 0.004
    yf0, yf1 = C.Y_N - 0.115, C.Y_N - 0.025
    ft = 0.045
    xm_e = +1.280
    xm_w = -0.620
    xm_c = 0.5 * (xm_e + xm_w)
    z_tr = 2.180

    bm = bmesh.new()
    add_box_bm(bm, (x0, yf0, z0), (x1, yf1, z0 + ft), mat_index=0)
    add_box_bm(bm, (x0, yf0, z1 - ft), (x1, yf1, z1), mat_index=0)
    add_box_bm(bm, (x0, yf0, z0 + ft + 0.001), (x0 + ft, yf1, z1 - ft - 0.001), mat_index=0)
    add_box_bm(bm, (x1 - ft, yf0, z0 + ft + 0.001), (x1, yf1, z1 - ft - 0.001), mat_index=0)
    for mx in (xm_e, xm_w):
        add_box_bm(bm, (mx - 0.024, yf0, z0 + ft + 0.001), (mx + 0.024, yf1, z1 - ft - 0.001), mat_index=0)
    add_box_bm(bm, (x0 + ft + 0.001, yf0 + 0.004, z_tr - 0.022), (xm_w - 0.025, yf1 - 0.004, z_tr + 0.022), mat_index=0)
    add_box_bm(bm, (xm_w + 0.025, yf0 + 0.004, z_tr - 0.022), (xm_e - 0.025, yf1 - 0.004, z_tr + 0.022), mat_index=0)
    add_box_bm(bm, (xm_e + 0.025, yf0 + 0.004, z_tr - 0.022), (x1 - ft - 0.001, yf1 - 0.004, z_tr + 0.022), mat_index=0)
    for da, db in [(xm_w + 0.028, xm_c - 0.005), (xm_c + 0.005, xm_e - 0.028)]:
        add_box_bm(bm, (da, yf0 + 0.012, z0 + ft + 0.004), (db, yf1 - 0.012, z0 + ft + 0.075), mat_index=0)
        add_box_bm(bm, (da, yf0 + 0.012, z_tr - 0.068), (db, yf1 - 0.012, z_tr - 0.025), mat_index=0)
        add_box_bm(bm, (da, yf0 + 0.012, z0 + ft + 0.076), (da + 0.032, yf1 - 0.012, z_tr - 0.069), mat_index=0)
        add_box_bm(bm, (db - 0.032, yf0 + 0.012, z0 + ft + 0.076), (db, yf1 - 0.012, z_tr - 0.069), mat_index=0)
    for hx in (xm_c - 0.085, xm_c + 0.085):
        add_cyl_bm(bm, (hx, yf1 + 0.032, 0.88), (hx, yf1 + 0.032, 1.24), 0.012, 0.012, seg=12, mat_index=2)
        for hz in (0.91, 1.21):
            add_cyl_bm(bm, (hx, yf1 - 0.010, hz), (hx, yf1 + 0.032, hz), 0.009, 0.009, seg=10, mat_index=2)
    yg = 0.5 * (yf0 + yf1)
    add_box_bm(bm, (x0 + ft + 0.002, yg - 0.003, z0 + ft + 0.002), (x1 - ft - 0.002, yg + 0.003, z1 - ft - 0.002), mat_index=1)
    create_mesh_object("Step7_1F_PetShop_NorthFrame", bm, [pal["alum_frame"], pal["glass_store_clear"], pal["chrome_sconce"], pal["dark_bronze"]], col, uv_scale=1.0)
    names.append("Step7_1F_PetShop_NorthFrame")

    # S06 3-piece zero-stretch split avoiding door frames & chrome pulls
    s_px = 0.00156
    w_img, h_img = 2912.0, 1440.0
    for s_nm, px0, px1, py0, py1, wxc, wz_top in [
        ("Step7_Sign_S06_Dogs", 772, 1236, 512, 708, 0.810, 1.455),
        ("Step7_Sign_S06_AmpCats", 1268, 1738, 522, 858, -0.155, 1.440),
        ("Step7_Sign_S06_PetShop", 1908, 2872, 265, 555, -1.560, 2.115),
    ]:
        qw = (px1 - px0) * s_px
        qh = (py1 - py0) * s_px
        uv_r = (px0 / w_img, 1.0 - (py1 / h_img), px1 / w_img, 1.0 - (py0 / h_img))
        _add_sign_quad_y(
            s_nm, wxc - qw * 0.5, wxc + qw * 0.5,
            yf0 - 0.005, wz_top - qh, wz_top,
            facing_north=True, mat=pal["sign_S06_pet_glass"], col=col, uv_rect=uv_r,
        )
        names.append(s_nm)

    # S07 Puppy & Kitten Poster (retaining official bottom lettering!)
    s07_w = 0.980
    s07_h = s07_w / (1792.0 / 2400.0)
    s07_xc, s07_z0 = -1.520, 0.280
    add_box("Step7_1F_PetShop_PosterBoard", (s07_xc - s07_w * 0.5 - 0.015, 3.550, s07_z0 - 0.015), (s07_xc + s07_w * 0.5 + 0.015, 3.575, s07_z0 + s07_h + 0.015), pal["prop_cream"], col)
    _add_sign_quad_y(
        "Step7_Sign_S07_PetPoster",
        s07_xc - s07_w * 0.5, s07_xc + s07_w * 0.5,
        3.578, s07_z0, s07_z0 + s07_h,
        facing_north=True, mat=pal["sign_S07_pet_poster"], col=col,
    )
    names.extend(["Step7_1F_PetShop_PosterBoard", "Step7_Sign_S07_PetPoster"])

    # --- 3B. v42 WEST 1F 3-BAY DEEP RECESSED FULL-HEIGHT GLASS DOORS (0384 aligned!) ---
    #     Openings: WEST_1F_3DOORS_YS = ((-0.420, 0.700), (0.880, 2.000), (2.180, 3.300)), Z[0.050, 2.650]
    #     Recessed cleanly at X = [-3.005, -2.915] (4.8 cm inside outer face -3.053 -> crisp deep shadow reveal!)
    bm_3d = bmesh.new()
    # 0=alum_frame, 1=glass_store_clear, 2=chrome_sconce
    wx0, wx1 = C.X_W + 0.048, C.X_W + 0.135
    wxg = 0.5 * (wx0 + wx1)
    ft_d = 0.042
    for dy_raw0, dy_raw1 in C.WEST_1F_3DOORS_YS:
        dy0, dy1 = dy_raw0 + 0.004, dy_raw1 - 0.004
        # Outer anodized frame
        add_box_bm(bm_3d, (wx0, dy0, z0), (wx1, dy1, z0 + ft_d), mat_index=0)
        add_box_bm(bm_3d, (wx0, dy0, z1 - ft_d), (wx1, dy1, z1), mat_index=0)
        add_box_bm(bm_3d, (wx0, dy0, z0 + ft_d + 0.001), (wx1, dy0 + ft_d, z1 - ft_d - 0.001), mat_index=0)
        add_box_bm(bm_3d, (wx0, dy1 - ft_d, z0 + ft_d + 0.001), (wx1, dy1, z1 - ft_d - 0.001), mat_index=0)
        # Transom bar at Z=2.18 & lower door leaf stile + kickplate
        add_box_bm(bm_3d, (wx0 + 0.004, dy0 + ft_d + 0.001, z_tr - 0.020), (wx1 - 0.004, dy1 - ft_d - 0.001, z_tr + 0.020), mat_index=0)
        add_box_bm(bm_3d, (wx0 + 0.010, dy0 + ft_d + 0.004, z0 + ft_d + 0.004), (wx1 - 0.010, dy1 - ft_d - 0.004, z0 + ft_d + 0.110), mat_index=0)
        # Slim vertical chrome pull bar on each door leaf
        hy = dy0 + 0.140
        add_cyl_bm(bm_3d, (wx0 - 0.024, hy, 0.90), (wx0 - 0.024, hy, 1.22), 0.010, 0.010, seg=10, mat_index=2)
        for hz in (0.93, 1.19):
            add_cyl_bm(bm_3d, (wx0 - 0.024, hy, hz), (wx0 + 0.006, hy, hz), 0.008, 0.008, seg=8, mat_index=2)
        # Clear architectural glass
        add_box_bm(bm_3d, (wxg - 0.003, dy0 + ft_d + 0.002, z0 + ft_d + 0.112), (wxg + 0.003, dy1 - ft_d - 0.002, z1 - ft_d - 0.002), mat_index=1)
    create_mesh_object("Step7_1F_West_3BayDeepDoors", bm_3d, [pal["alum_frame"], pal["glass_store_clear"], pal["chrome_sconce"]], col, uv_scale=1.0)
    names.append("Step7_1F_West_3BayDeepDoors")

    # --- 3C. Pet Shop Shallow Warm Interior (south wall at Y=-0.52..-0.44 strictly clear of West Door #1 Y>=-0.42!) ---
    bm_pi = bmesh.new()
    add_box_bm(bm_pi, (-2.850, -0.500, 0.056), (2.700, 3.645, 0.070), mat_index=1)
    add_box_bm(bm_pi, (-2.850, -0.520, 0.072), (2.700, -0.440, 2.735), mat_index=0)   # South wall (clear of Door #1!)
    add_box_bm(bm_pi, (2.620, -0.438, 0.072), (2.700, 3.645, 2.735), mat_index=0)    # East wall
    add_box_bm(bm_pi, (-1.100, 1.350, 0.072), (2.618, 1.430, 2.735), mat_index=0)    # Shallow mid display wall
    add_box_bm(bm_pi, (-2.850, -0.500, 2.670), (2.700, 3.645, 2.738), mat_index=0)   # Ceiling soffit
    for lx in (-1.65, -0.35, 0.95, 2.05):
        add_cyl_bm(bm_pi, (lx, 2.55, 2.658), (lx, 2.55, 2.669), 0.16, 0.16, seg=18, mat_index=2)
    for ly in (0.15, 1.55):
        add_cyl_bm(bm_pi, (-2.05, ly, 2.658), (-2.05, ly, 2.669), 0.16, 0.16, seg=18, mat_index=2)
    # 4-tier pet-supply display rack
    rx0, rx1, ry0, ry1 = 1.420, 2.360, 2.980, 3.480
    for px in (rx0, rx1 - 0.025):
        for py in (ry0, ry1 - 0.025):
            add_box_bm(bm_pi, (px, py, 0.072), (px + 0.025, py + 0.025, 1.780), mat_index=3)
    shelf_zs = (0.16, 0.56, 0.96, 1.36, 1.74)
    for sz in shelf_zs:
        add_box_bm(bm_pi, (rx0, ry0, sz), (rx1, ry1, sz + 0.024), mat_index=3)
    add_cyl_bm(bm_pi, (1.66, 3.24, 1.766), (1.66, 3.24, 2.02), 0.18, 0.13, seg=14, mat_index=4)
    add_cyl_bm(bm_pi, (2.12, 3.24, 1.766), (2.12, 3.24, 2.02), 0.18, 0.13, seg=14, mat_index=5)
    item_mats = [8, 6, 7, 4, 5]
    for s_idx, sz in enumerate(shelf_zs[1:4]):
        for bi in range(6):
            bx = rx0 + 0.05 + bi * 0.145
            add_box_bm(bm_pi, (bx, 3.06, sz + 0.026), (bx + 0.115, 3.42, sz + 0.29), mat_index=item_mats[(bi + s_idx * 2) % len(item_mats)])
    add_box_bm(bm_pi, (-2.25, 1.48, 0.072), (-1.15, 2.05, 0.92), mat_index=7)
    add_box_bm(bm_pi, (-2.27, 1.46, 0.922), (-1.13, 2.07, 0.965), mat_index=8)
    create_mesh_object(
        "Step7_1F_PetShop_Interior", bm_pi,
        [pal["pet_int_wall"], pal["pet_int_floor"], pal["pet_light_disk"], pal["stand_steel"],
         pal["prop_pink"], pal["prop_mint"], pal["prop_blue"], pal["prop_yellow"], pal["prop_cream"]],
        col, uv_scale=0.5,
    )
    names.append("Step7_1F_PetShop_Interior")

    # --- 3D. S14 Corner Standing Lightbox (0% stretch!) ---
    lb_w, lb_d = 0.420, 0.125
    s14_w = 0.376
    s14_h = s14_w / (1269.0 / 3224.0)
    bm_lb = bmesh.new()
    add_box_bm(bm_lb, (-0.23, -0.10, 0.002), (0.23, 0.10, 0.055), bevel_r=0.005, mat_index=0)
    add_box_bm(bm_lb, (-0.17, -0.04, 0.055), (-0.13, 0.04, 0.165), mat_index=0)
    add_box_bm(bm_lb, (0.13, -0.04, 0.055), (0.17, 0.04, 0.165), mat_index=0)
    add_box_bm(bm_lb, (-lb_w * 0.5, -lb_d * 0.5, 0.165), (lb_w * 0.5, lb_d * 0.5, 1.205), bevel_r=0.008, mat_index=0)
    obj_lb = create_mesh_object(
        "Step7_1F_CornerLightbox_Frame", bm_lb, [pal["dark_bronze"]], col,
        uv_scale=1.0, world_loc=(-2.460, 4.240, 0.000), rot_z_deg=28.0,
    )
    rot_m = Matrix.Translation((-2.460, 4.240, 0.000)) @ Matrix.Rotation(math.radians(28.0), 4, "Z")
    z_p0, z_p1 = 0.207, 0.207 + s14_h
    for side_tag, ly, flip in [("Front", lb_d * 0.5 + 0.003, True), ("Back", -lb_d * 0.5 - 0.003, False)]:
        loc_c = (
            [(s14_w * 0.5, ly, z_p0), (-s14_w * 0.5, ly, z_p0), (-s14_w * 0.5, ly, z_p1), (s14_w * 0.5, ly, z_p1)]
            if flip else
            [(-s14_w * 0.5, ly, z_p0), (s14_w * 0.5, ly, z_p0), (s14_w * 0.5, ly, z_p1), (-s14_w * 0.5, ly, z_p1)]
        )
        add_uv_quad(
            f"Step7_Sign_S14_Lightbox_{side_tag}",
            [tuple(rot_m @ Vector(p)) for p in loc_c],
            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
            pal["sign_S14_lightbox"], col,
        )
        names.append(f"Step7_Sign_S14_Lightbox_{side_tag}")
    names.append(obj_lb.name)
    return names


# =============================================================================
# 4. 1F NORTH SECURITY DARK CORRIDOR (4 BLUESTONE STEPS + SIDELIGHT GLASS SECURITY DOOR)
# =============================================================================
def build_1f_corridor_details_v42(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[str]:
    bm = bmesh.new()
    # 0=alum_frame, 1=glass_store_clear, 2=chrome_sconce, 3=pet_light_disk, 4=stand_steel (intercom)
    cx0, cx1 = C.CORR1F_CLEAR_X[0] + 0.006, C.CORR1F_CLEAR_X[1] - 0.006  # 2.913..3.801

    # Crisp aluminum anti-slip step nosings on ALL 4 v42 bluestone steps!
    for si in range(4):
        sy1 = C.Y_N - 0.002 - si * 0.280
        sz1 = C.F1_FLOOR + (si + 1) * 0.042
        add_box_bm(bm, (cx0, sy1 - 0.024, sz1 + 0.001), (cx1, sy1, sz1 + 0.008), mat_index=0)

    # Full-height anodized aluminum security glass door WITH fixed sidelight leaf (带边扇门禁玻璃门) at Y = 1.85 m!
    yd0, yd1 = 1.820, 1.890
    zd0, zd1 = C.F1_FLOOR + 0.172, 2.596  # Seated +4 mm above raised inner corridor floor (0.218) & below ceiling (2.602)!
    ft = 0.040
    x_mul = 3.540  # West main swing leaf [2.913..3.540] (62.7 cm) + East fixed sidelight [3.540..3.801] (26.1 cm)
    # Outer perimeter frame + vertical mullion separating swing leaf & fixed sidelight
    add_box_bm(bm, (cx0, yd0, zd0), (cx1, yd1, zd0 + ft), mat_index=0)
    add_box_bm(bm, (cx0, yd0, zd1 - ft), (cx1, yd1, zd1), mat_index=0)
    add_box_bm(bm, (cx0, yd0, zd0 + ft + 0.001), (cx0 + ft, yd1, zd1 - ft - 0.001), mat_index=0)
    add_box_bm(bm, (cx1 - ft, yd0, zd0 + ft + 0.001), (cx1, yd1, zd1 - ft - 0.001), mat_index=0)
    add_box_bm(bm, (x_mul - 0.020, yd0, zd0 + ft + 0.001), (x_mul + 0.020, yd1, zd1 - ft - 0.001), mat_index=0)
    # Transom rail at Z=2.16 & bottom kickplate
    add_box_bm(bm, (cx0 + ft + 0.001, yd0 + 0.006, 2.140), (x_mul - 0.021, yd1 - 0.006, 2.180), mat_index=0)
    add_box_bm(bm, (x_mul + 0.021, yd0 + 0.006, 2.140), (cx1 - ft - 0.001, yd1 - 0.006, 2.180), mat_index=0)
    add_box_bm(bm, (cx0 + ft + 0.001, yd0 + 0.008, zd0 + ft + 0.001), (x_mul - 0.021, yd1 - 0.008, zd0 + 0.240), mat_index=0)
    # Clear glazing inside door leaf & fixed sidelight
    ym = 0.5 * (yd0 + yd1)
    add_box_bm(bm, (cx0 + ft + 0.002, ym - 0.003, zd0 + 0.242), (x_mul - 0.022, ym + 0.003, zd1 - ft - 0.002), mat_index=1)
    add_box_bm(bm, (x_mul + 0.022, ym - 0.003, zd0 + ft + 0.002), (cx1 - ft - 0.002, ym + 0.003, zd1 - ft - 0.002), mat_index=1)
    # Chrome vertical pull handle + small intercom/keycard reader on fixed sidelight mullion
    add_cyl_bm(bm, (x_mul - 0.085, yd1 + 0.028, 1.02), (x_mul - 0.085, yd1 + 0.028, 1.34), 0.011, 0.011, seg=10, mat_index=2)
    add_box_bm(bm, (x_mul + 0.055, yd1 + 0.003, 1.24), (x_mul + 0.165, yd1 + 0.032, 1.42), mat_index=4)

    # Twin recessed ceiling bulkhead lamps along extended dark corridor
    for ly in (2.55, -2.10):
        add_box_bm(bm, (3.24, ly - 0.14, 2.572), (3.48, ly + 0.14, 2.598), mat_index=3)

    create_mesh_object(
        "Step7_1F_Corridor_Details", bm,
        [pal["alum_frame"], pal["glass_store_clear"], pal["chrome_sconce"], pal["pet_light_disk"], pal["stand_steel"]],
        col, uv_scale=1.0,
    )
    return ["Step7_1F_Corridor_Details"]


# =============================================================================
# 5. 1F DRY CLEANER (v42 CHUNKY S02 + SEAMLESS S03 + S04 + S05a/S05b + BLUE-GREY GLASS)
# =============================================================================
def build_1f_dry_cleaner_v42(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[str]:
    names: list[str] = []

    # S02 Main Fascia Sign (v42 chunky box: Y_front=4.644, Z=2.750..3.980 -> 6.920 x 1.190 m, 0% stretch!)
    s02_w, s02_h = 6.920, 1.190
    s02_xc = 0.5 * (C.CLEAN_FASCIA_X0 + C.CLEAN_FASCIA_X1)
    s02_zc = 0.5 * (C.CLEAN_FASCIA_Z0 + C.CLEAN_FASCIA_Z1)
    _add_sign_quad_y(
        "Step7_Sign_S02_CleanFascia",
        s02_xc - s02_w * 0.5, s02_xc + s02_w * 0.5,
        C.CLEAN_FASCIA_Y1 + 0.004,
        s02_zc - s02_h * 0.5, s02_zc + s02_h * 0.5,
        facing_north=True, mat=pal["sign_S02_clean"], col=col,
    )
    names.append("Step7_Sign_S02_CleanFascia")

    # S04 Pink Vertical Sign
    s04_w = 0.400
    s04_h = s04_w / (700.0 / 3789.0)
    s04_xc, s04_z0 = 11.160, 0.460
    add_box("Step7_1F_Clean_S04Box", (s04_xc - s04_w * 0.5 - 0.015, 3.984, s04_z0 - 0.015), (s04_xc + s04_w * 0.5 + 0.015, 4.045, s04_z0 + s04_h + 0.015), pal["clean_pink_frame"], col, bevel_r=0.005)
    _add_sign_quad_y(
        "Step7_Sign_S04_CleanPinkVert",
        s04_xc - s04_w * 0.5, s04_xc + s04_w * 0.5,
        4.048, s04_z0, s04_z0 + s04_h,
        facing_north=True, mat=pal["sign_S04_pink"], col=col,
    )
    names.extend(["Step7_1F_Clean_S04Box", "Step7_Sign_S04_CleanPinkVert"])

    # S03 Seamless Full-Width Yellow Price Transom Strip
    cx0, cx1 = C.CLEAN_X0 + 0.004, C.CLEAN_X1 - 0.004
    z_bar0, z_bar1 = 2.190, 2.646
    add_box("Step7_1F_Clean_YellowTransom", (cx0, C.Y_N - 0.045, z_bar0), (cx1, C.Y_N - 0.008, z_bar1), pal["clean_yellow_bar"], col)
    _add_sign_quad_y(
        "Step7_Sign_S03_CleanPriceStrip",
        cx0, cx1, C.Y_N - 0.004, z_bar0, z_bar1,
        facing_north=True, mat=pal["sign_S03_price"], col=col,
    )
    names.extend(["Step7_1F_Clean_YellowTransom", "Step7_Sign_S03_CleanPriceStrip"])

    # 4-Bay Cool Blue-Grey Sliding Glass Doors (ZERO fake blinds!)
    z0, z1 = C.CLEAN_WIN_Z0 + 0.004, z_bar0 - 0.004
    yf0, yf1 = C.Y_N - 0.110, C.Y_N - 0.025
    ft = 0.042
    bm = bmesh.new()
    add_box_bm(bm, (cx0, yf0, z0), (cx1, yf1, z0 + ft), mat_index=0)
    add_box_bm(bm, (cx0, yf0, z1 - ft), (cx1, yf1, z1), mat_index=0)
    add_box_bm(bm, (cx0, yf0, z0 + ft + 0.001), (cx0 + ft, yf1, z1 - ft - 0.001), mat_index=0)
    add_box_bm(bm, (cx1 - ft, yf0, z0 + ft + 0.001), (cx1, yf1, z1 - ft - 0.001), mat_index=0)
    bay_w = (cx1 - cx0) / 4.0
    for bi in (1, 2, 3):
        mx = cx0 + bi * bay_w
        add_box_bm(bm, (mx - 0.022, yf0, z0 + ft + 0.001), (mx + 0.022, yf1, z1 - ft - 0.001), mat_index=0)
    add_box_bm(bm, (cx0 + ft + 0.001, yf0 + 0.006, z0 + ft + 0.001), (cx1 - ft - 0.001, yf1 - 0.006, z0 + 0.160), mat_index=0)
    xm_mid = cx0 + 2.0 * bay_w
    for hx in (xm_mid - 0.09, xm_mid + 0.09):
        add_cyl_bm(bm, (hx, yf1 + 0.024, 0.90), (hx, yf1 + 0.024, 1.18), 0.010, 0.010, seg=10, mat_index=2)
    yg = 0.5 * (yf0 + yf1)
    add_box_bm(bm, (cx0 + ft + 0.002, yg - 0.003, z0 + 0.162), (cx1 - ft - 0.002, yg + 0.003, z1 - ft - 0.002), mat_index=1)
    create_mesh_object("Step7_1F_Clean_GlassDoors", bm, [pal["alum_frame"], pal["glass_clean_bluegrey"], pal["chrome_sconce"]], col, uv_scale=1.0)
    names.append("Step7_1F_Clean_GlassDoors")

    # S05a & S05b
    s05a_w = 0.960
    s05a_h = s05a_w / (1079.0 / 1178.0)
    s05a_xc = cx0 + 3.5 * bay_w
    _add_sign_quad_y("Step7_Sign_S05a_CleanShirtPoster", s05a_xc - s05a_w * 0.5, s05a_xc + s05a_w * 0.5, yg - 0.010, 0.720, 0.720 + s05a_h, facing_north=True, mat=pal["sign_S05a_shirt"], col=col)
    s05b_w = 0.940
    s05b_h = s05b_w / (1050.0 / 1175.0)
    s05b_xc = cx0 + 0.5 * bay_w
    _add_sign_quad_y("Step7_Sign_S05b_CleanDiscount", s05b_xc - s05b_w * 0.5, s05b_xc + s05b_w * 0.5, yg + 0.008, 0.760, 0.760 + s05b_h, facing_north=True, mat=pal["sign_S05b_discount"], col=col)
    names.extend(["Step7_Sign_S05a_CleanShirtPoster", "Step7_Sign_S05b_CleanDiscount"])

    # Shallow cool interior
    bm_ci = bmesh.new()
    add_box_bm(bm_ci, (4.300, 2.100, 0.056), (11.450, 3.645, 0.070), mat_index=0)
    add_box_bm(bm_ci, (4.300, 2.100, 0.072), (11.450, 2.180, 2.735), mat_index=0)
    add_box_bm(bm_ci, (4.300, 2.182, 0.072), (4.380, 3.645, 2.735), mat_index=0)
    add_box_bm(bm_ci, (11.370, 2.182, 0.072), (11.450, 3.645, 2.735), mat_index=0)
    add_box_bm(bm_ci, (4.300, 2.100, 2.660), (11.450, 3.645, 2.738), mat_index=0)
    add_box_bm(bm_ci, (5.20, 2.55, 0.072), (10.30, 3.00, 0.94), mat_index=3)
    add_cyl_bm(bm_ci, (5.20, 2.34, 1.98), (10.30, 2.34, 1.98), 0.016, 0.016, seg=10, mat_index=2)
    for gi in range(16):
        gx = 5.40 + gi * 0.30
        add_box_bm(bm_ci, (gx, 2.24, 1.12), (gx + 0.14, 2.44, 1.94), mat_index=[3, 4, 5, 3][gi % 4])
    for lx in (5.80, 7.75, 9.70):
        add_box_bm(bm_ci, (lx - 0.55, 2.95, 2.635), (lx + 0.55, 3.05, 2.658), mat_index=1)
    create_mesh_object(
        "Step7_1F_Clean_Interior", bm_ci,
        [pal["clean_int_wall"], pal["clean_light_tube"], pal["alum_frame"], pal["prop_cream"], pal["prop_blue"], pal["prop_pink"]],
        col, uv_scale=0.5,
    )
    names.append("Step7_1F_Clean_Interior")
    return names


# =============================================================================
# 6. WEST 1F KUTSUYA (S08 TALL 1.95M) + HON BOOKSTORE (S09/S10/S11/S12) + 1F SW MAIN DOOR (X=+2.047)
# =============================================================================
def build_1f_west_shops_and_sw_door_v42(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[str]:
    names: list[str] = []

    # --- 6A. S08 Kutsuya Signboard (v42: 3.000 x 1.950 m, Z=2.750..4.700, 0% stretch!) ---
    _add_sign_quad_x(
        "Step7_Sign_S08_Kutsuya",
        C.X_BAL2_W - 0.115,  # -4.238 (-4 mm clear west of box X_out=-4.234!)
        C.Y_KUTSU_END + 0.100, C.Y_KUTSU_END + 3.100,
        2.750, 4.700,
        facing_west=True, mat=pal["sign_S08_kutsuya"], col=col,
    )
    names.append("Step7_Sign_S08_Kutsuya")

    # Kutsuya Showcase & Shallow Shoe Display
    ky0, ky1 = C.Y_KUTSU_END + 0.304, C.Y_KUTSU_END + 2.896
    kx0, kx1 = C.X_W + 0.020, C.X_W + 0.110
    ft = 0.040
    bm_k = bmesh.new()
    add_box_bm(bm_k, (C.X_W - 0.022, ky0 - 0.08, 0.060), (C.X_W - 0.004, ky1 + 0.08, 0.892), mat_index=0)
    add_box_bm(bm_k, (kx0, ky0, 0.904), (kx1, ky1, 0.904 + ft), mat_index=0)
    add_box_bm(bm_k, (kx0, ky0, 2.346 - ft), (kx1, ky1, 2.346), mat_index=0)
    add_box_bm(bm_k, (kx0, ky0, 0.904 + ft + 0.001), (kx1, ky0 + ft, 2.346 - ft - 0.001), mat_index=0)
    add_box_bm(bm_k, (kx0, ky1 - ft, 0.904 + ft + 0.001), (kx1, ky1, 2.346 - ft - 0.001), mat_index=0)
    add_box_bm(bm_k, (kx0, -1.960 - 0.018, 0.904 + ft + 0.001), (kx1, -1.960 + 0.018, 2.346 - ft - 0.001), mat_index=2)
    kxg = 0.5 * (kx0 + kx1)
    add_box_bm(bm_k, (kxg - 0.003, ky0 + ft + 0.002, 0.904 + ft + 0.002), (kxg + 0.003, ky1 - ft - 0.002, 2.346 - ft - 0.002), mat_index=1)
    # Shallow warm shoe kiosk interior
    add_box_bm(bm_k, (-2.845, -3.320, 0.860), (-1.920, -0.580, 0.910), mat_index=0)
    add_box_bm(bm_k, (-2.000, -3.320, 0.912), (-1.920, -0.580, 2.500), mat_index=3)
    add_box_bm(bm_k, (-2.845, -3.320, 0.912), (-2.002, -3.260, 2.500), mat_index=3)
    add_box_bm(bm_k, (-2.845, -0.640, 0.912), (-2.002, -0.580, 2.500), mat_index=3)
    add_box_bm(bm_k, (-2.845, -3.320, 2.450), (-1.920, -0.580, 2.510), mat_index=3)
    add_box_bm(bm_k, (-2.55, -2.55, 2.425), (-2.35, -1.35, 2.448), mat_index=7)
    for si, sz in enumerate((1.16, 1.56)):
        add_box_bm(bm_k, (-2.75, -3.12, sz), (-2.12, -0.78, sz + 0.025), mat_index=0)
        for bi in range(6):
            sy = -2.98 + bi * 0.39
            sm = [4, 5, 6, 4, 5, 4][(bi + si) % 6]
            add_box_bm(bm_k, (-2.68, sy, sz + 0.027), (-2.42, sy + 0.11, sz + 0.11), mat_index=sm)
            add_box_bm(bm_k, (-2.68, sy + 0.13, sz + 0.027), (-2.42, sy + 0.24, sz + 0.11), mat_index=sm)
    create_mesh_object(
        "Step7_1F_Kutsuya_Showcase", bm_k,
        [pal["kutsu_wood_trim"], pal["glass_store_clear"], pal["alum_frame"], pal["pet_int_wall"],
         pal["prop_leather"], pal["prop_cream"], pal["prop_red"], pal["hon_light_warm"]],
        col, uv_scale=0.8,
    )
    names.append("Step7_1F_Kutsuya_Showcase")

    # --- 6B. S09 Hon Bookstore Signboard (v42: 5.200 x 1.400 m, X=-4.183, 0% stretch!) ---
    _add_sign_quad_x(
        "Step7_Sign_S09_HonBookstore",
        C.X_BAL2_W - 0.060,  # -4.183 (-4 mm clear west of box X_out=-4.179!)
        C.Y_HON_END + 0.350, C.Y_KUTSU_END - 0.350,
        2.650, 4.050,
        facing_west=True, mat=pal["sign_S09_hon"], col=col,
    )
    names.append("Step7_Sign_S09_HonBookstore")

    # --- 6C. S10 BOOKS/DVD Blade Sign (v42: 0.400 x 1.900 m, Z=1.150..3.050, double-sided, 0% stretch!) ---
    _add_sign_quad_y(
        "Step7_Sign_S10_BooksDVD_N",
        -4.100, -3.700, C.Y_HON_END - 0.136,
        1.150, 3.050, facing_north=True, mat=pal["sign_S10_books_dvd"], col=col,
    )
    _add_sign_quad_y(
        "Step7_Sign_S10_BooksDVD_S",
        -4.100, -3.700, C.Y_HON_END - 0.224,
        1.150, 3.050, facing_north=False, mat=pal["sign_S10_books_dvd"], col=col,
    )
    names.extend(["Step7_Sign_S10_BooksDVD_N", "Step7_Sign_S10_BooksDVD_S"])

    # --- 6D. Hon Bookstore Glazed Storefront + Shallow Bookshelves ---
    hy0, hy1 = C.Y_HON_END + 0.254, C.Y_KUTSU_END - 0.254
    hz0, hz1 = 0.054, 2.496
    hx0, hx1 = C.X_W + 0.020, C.X_W + 0.110
    bm_h = bmesh.new()
    add_box_bm(bm_h, (hx0, hy0, hz0), (hx1, hy1, hz0 + ft), mat_index=0)
    add_box_bm(bm_h, (hx0, hy0, hz1 - ft), (hx1, hy1, hz1), mat_index=0)
    add_box_bm(bm_h, (hx0, hy0, hz0 + ft + 0.001), (hx1, hy0 + ft, hz1 - ft - 0.001), mat_index=0)
    add_box_bm(bm_h, (hx0, hy1 - ft, hz0 + ft + 0.001), (hx1, hy1, hz1 - ft - 0.001), mat_index=0)
    h_bw = (hy1 - hy0) / 4.0
    for bi in (1, 2, 3):
        my = hy0 + bi * h_bw
        add_box_bm(bm_h, (hx0, my - 0.022, hz0 + ft + 0.001), (hx1, my + 0.022, hz1 - ft - 0.001), mat_index=0)
    add_box_bm(bm_h, (hx0 + 0.004, hy0 + ft + 0.002, 2.060), (hx1 - 0.004, hy1 - ft - 0.002, 2.100), mat_index=0)
    hxg = 0.5 * (hx0 + hx1)
    add_box_bm(bm_h, (hxg - 0.003, hy0 + ft + 0.002, hz0 + ft + 0.002), (hxg + 0.003, hy1 - ft - 0.002, hz1 - ft - 0.002), mat_index=1)
    # Shallow bookstore interior
    add_box_bm(bm_h, (-2.845, -9.300, 0.056), (-1.650, -3.720, 0.070), mat_index=3)
    add_box_bm(bm_h, (-1.730, -9.300, 0.072), (-1.650, -3.720, 2.730), mat_index=2)
    add_box_bm(bm_h, (-2.845, -9.300, 0.072), (-1.732, -9.230, 2.730), mat_index=2)
    add_box_bm(bm_h, (-2.845, -3.790, 0.072), (-1.732, -3.720, 2.730), mat_index=2)
    add_box_bm(bm_h, (-2.845, -9.300, 2.660), (-1.650, -3.720, 2.732), mat_index=2)
    for ly in (-8.00, -6.50, -5.00):
        add_box_bm(bm_h, (-2.35, ly - 0.45, 2.635), (-2.22, ly + 0.45, 2.658), mat_index=4)
    add_box_bm(bm_h, (-2.12, -9.12, 0.072), (-1.74, -3.88, 0.14), mat_index=3)
    for sy_div in (-9.12, -7.81, -6.50, -5.19, -3.91):
        add_box_bm(bm_h, (-2.12, sy_div, 0.142), (-1.74, sy_div + 0.032, 2.15), mat_index=3)
    book_mats = [5, 6, 7, 8, 9, 10]
    rng = random.Random(2837)
    for si, sz in enumerate((0.14, 0.54, 0.94, 1.34, 1.74, 2.12)):
        add_box_bm(bm_h, (-2.12, -9.08, sz), (-1.74, -3.92, sz + 0.025), mat_index=3)
        if si < 5:
            y_cur = -9.04
            while y_cur < -4.02:
                bw = rng.uniform(0.08, 0.17)
                bh = rng.uniform(0.24, 0.33)
                add_box_bm(bm_h, (-2.08, y_cur, sz + 0.027), (-1.80, min(-3.96, y_cur + bw - 0.008), sz + 0.027 + bh), mat_index=book_mats[rng.randrange(len(book_mats))])
                y_cur += bw
    add_box_bm(bm_h, (-2.76, -8.80, 0.072), (-2.42, -4.20, 0.88), mat_index=3)
    for mi in range(14):
        my = -8.68 + mi * 0.31
        add_box_bm(bm_h, (-2.74, my, 0.884), (-2.50, my + 0.22, 1.16), mat_index=book_mats[mi % len(book_mats)])
    create_mesh_object(
        "Step7_1F_Hon_ShowcaseAndBooks", bm_h,
        [pal["alum_frame"], pal["glass_store_clear"], pal["hon_int_wall"], pal["hon_shelf_wood"], pal["hon_light_warm"],
         pal["prop_blue"], pal["prop_red"], pal["prop_yellow"], pal["prop_mint"], pal["prop_cream"], pal["prop_pink"]],
        col, uv_scale=0.6,
    )
    names.append("Step7_1F_Hon_ShowcaseAndBooks")

    # --- 6E. S11 Standing Red '本' Lightbox (0% stretch!) ---
    s11_w = 0.440
    s11_h = s11_w / (1696.0 / 2528.0)
    bm_s11 = bmesh.new()
    add_box_bm(bm_s11, (-0.25, -0.14, 0.002), (0.25, 0.14, 0.060), bevel_r=0.004, mat_index=0)
    add_box_bm(bm_s11, (-0.24, -0.075, 0.060), (0.24, 0.075, 0.140 + s11_h + 0.040), bevel_r=0.006, mat_index=0)
    rot_s11 = Matrix.Translation((-3.480, -4.250, 0.000)) @ Matrix.Rotation(math.radians(-10.0), 4, "Z")
    create_mesh_object("Step7_1F_Hon_S11Stand", bm_s11, [pal["stand_steel"]], col, world_loc=(-3.480, -4.250, 0.000), rot_z_deg=-10.0)
    for stag, ly, flip in [("Front", 0.078, True), ("Back", -0.078, False)]:
        z_a, z_b = 0.140, 0.140 + s11_h
        lc = [(s11_w * 0.5, ly, z_a), (-s11_w * 0.5, ly, z_a), (-s11_w * 0.5, ly, z_b), (s11_w * 0.5, ly, z_b)] if flip else \
             [(-s11_w * 0.5, ly, z_a), (s11_w * 0.5, ly, z_a), (s11_w * 0.5, ly, z_b), (-s11_w * 0.5, ly, z_b)]
        add_uv_quad(f"Step7_Sign_S11_HonStand_{stag}", [tuple(rot_s11 @ Vector(p)) for p in lc], [(0, 0), (1, 0), (1, 1), (0, 1)], pal["sign_S11_hon_stand"], col)
        names.append(f"Step7_Sign_S11_HonStand_{stag}")
    names.append("Step7_1F_Hon_S11Stand")

    # --- 6F. S12 Bookstore Chalkboard A-Frame (0% stretch!) ---
    s12_w = 0.460
    s12_h = s12_w / (1536.0 / 2752.0)
    bm_s12 = bmesh.new()
    add_box_bm(bm_s12, (-0.26, -0.025, 0.002), (-0.22, 0.025, 0.990), mat_index=0)
    add_box_bm(bm_s12, (0.22, -0.025, 0.002), (0.26, 0.025, 0.990), mat_index=0)
    add_box_bm(bm_s12, (-0.22, -0.022, 0.110), (0.22, 0.022, 0.145), mat_index=0)
    add_box_bm(bm_s12, (-0.22, -0.022, 0.955), (0.22, 0.022, 0.990), mat_index=0)
    add_box_bm(bm_s12, (-0.23, -0.014, 0.140), (0.23, 0.014, 0.960), mat_index=0)
    add_box_bm(bm_s12, (-0.25, -0.260, 0.002), (-0.22, -0.220, 0.045), mat_index=0)
    add_box_bm(bm_s12, (0.22, -0.260, 0.002), (0.25, -0.220, 0.045), mat_index=0)
    add_cyl_bm(bm_s12, (-0.235, -0.240, 0.025), (-0.235, -0.022, 0.950), 0.014, 0.014, seg=8, mat_index=0)
    add_cyl_bm(bm_s12, (0.235, -0.240, 0.025), (0.235, -0.022, 0.950), 0.014, 0.014, seg=8, mat_index=0)
    rot_s12 = Matrix.Translation((-3.620, -8.450, 0.000)) @ Matrix.Rotation(math.radians(-16.0), 4, "Z")
    create_mesh_object("Step7_1F_Hon_S12ChalkFrame", bm_s12, [pal["chalk_wood"]], col, world_loc=(-3.620, -8.450, 0.000), rot_z_deg=-16.0)
    z12_a = 0.138
    lc12 = [(s12_w * 0.5, 0.028, z12_a), (-s12_w * 0.5, 0.028, z12_a), (-s12_w * 0.5, 0.028, z12_a + s12_h), (s12_w * 0.5, 0.028, z12_a + s12_h)]
    add_uv_quad("Step7_Sign_S12_Chalkboard", [tuple(rot_s12 @ Vector(p)) for p in lc12], [(0, 0), (1, 0), (1, 1), (0, 1)], pal["sign_S12_chalk"], col)
    names.extend(["Step7_1F_Hon_S12ChalkFrame", "Step7_Sign_S12_Chalkboard"])

    # --- 6G. v42 1F SW OPEN COVERED ARCADE — WEST-FACING DOUBLE GLASS MAIN DOOR (X = SET_X = +2.047!) ---
    #     Cleanly replaces the 4 placeholder clay frame boxes in Shell_Static!
    for old_m in (
        "Shell_1F_SWMainDoor_FrameTop",
        "Shell_1F_SWMainDoor_FrameS",
        "Shell_1F_SWMainDoor_FrameN",
        "Shell_1F_SWMainDoor_CenterMull",
    ):
        _remove_obj(old_m)

    dy0, dy1 = C.ENTRY283_V42_DOOR_Y[0] + 0.004, C.ENTRY283_V42_DOOR_Y[1] - 0.004  # -12.766 .. -11.274
    dz0, dz1 = C.F1_FLOOR + 0.004, 2.346
    dx0, dx1 = C.SET_X + 0.035, C.SET_X + 0.130   # +2.082 .. +2.177 (recessed cleanly inside 18 cm east arcade wall!)
    dym = 0.5 * (dy0 + dy1)
    bm_sw = bmesh.new()
    # 0=alum_frame, 1=glass_store_clear, 2=chrome_sconce, 3=pet_light_disk, 4=pet_int_wall
    add_box_bm(bm_sw, (dx0, dy0, dz0), (dx1, dy1, dz0 + 0.042), mat_index=0)
    add_box_bm(bm_sw, (dx0, dy0, dz1 - 0.048), (dx1, dy1, dz1), mat_index=0)
    add_box_bm(bm_sw, (dx0, dy0, dz0 + 0.043), (dx1, dy0 + 0.048, dz1 - 0.049), mat_index=0)
    add_box_bm(bm_sw, (dx0, dy1 - 0.048, dz0 + 0.043), (dx1, dy1, dz1 - 0.049), mat_index=0)
    # Transom bar at Z=2.04 + twin leaf meeting stiles + kickplates
    add_box_bm(bm_sw, (dx0 + 0.006, dy0 + 0.049, 2.020), (dx1 - 0.006, dy1 - 0.049, 2.060), mat_index=0)
    for la, lb in [(dy0 + 0.052, dym - 0.005), (dym + 0.005, dy1 - 0.052)]:
        add_box_bm(bm_sw, (dx0 + 0.012, la, dz0 + 0.046), (dx1 - 0.012, lb, 0.280), mat_index=0)
        add_box_bm(bm_sw, (dx0 + 0.012, la, 0.281), (dx1 - 0.012, la + 0.036, 2.018), mat_index=0)
        add_box_bm(bm_sw, (dx0 + 0.012, lb - 0.036, 0.281), (dx1 - 0.012, lb, 2.018), mat_index=0)
    # Clear architectural glazing
    dxg = 0.5 * (dx0 + dx1)
    add_box_bm(bm_sw, (dxg - 0.003, dy0 + 0.050, 0.282), (dxg + 0.003, dy1 - 0.050, dz1 - 0.050), mat_index=1)
    # Brushed chrome D-pull handles facing West onto the covered entry arcade
    for hy in (dym - 0.088, dym + 0.088):
        add_cyl_bm(bm_sw, (dx0 - 0.028, hy, 0.90), (dx0 - 0.028, hy, 1.24), 0.011, 0.011, seg=12, mat_index=2)
        for hz in (0.93, 1.21):
            add_cyl_bm(bm_sw, (dx0 - 0.028, hy, hz), (dx0 + 0.010, hy, hz), 0.008, 0.008, seg=10, mat_index=2)
    # Warm foyer ceiling lamp inside 1F inner foyer (X[2.23, 4.20], Y[-13.23, -10.60], Z<2.65) + arcade soffit downlights!
    add_box_bm(bm_sw, (2.85, dym - 0.18, 2.620), (3.25, dym + 0.18, 2.646), mat_index=3)
    for ay in (-12.50, -11.35):
        add_cyl_bm(bm_sw, (-0.50, ay, 2.838), (-0.50, ay, 2.848), 0.13, 0.13, seg=16, mat_index=3)
    create_mesh_object(
        "Step7_1F_SW283_MainDoubleDoor", bm_sw,
        [pal["alum_frame"], pal["glass_store_clear"], pal["chrome_sconce"], pal["pet_light_disk"], pal["pet_int_wall"]],
        col, uv_scale=1.0,
    )
    names.append("Step7_1F_SW283_MainDoubleDoor")
    return names


# =============================================================================
# 7. 2F NW CHAMFER TRAILING GREEN IVY CASCADE (ADAPTED TO v42.1 X_BAL2_W = -4.123)
# =============================================================================
def build_2f_nw_trailing_ivy_v42(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[str]:
    names: list[str] = []
    rng = random.Random(28379)
    bm = bmesh.new()

    def add_vine_strand(p_top: Vector, out_dir: Vector, drop_len: float, side_dir: Vector, drift: float = 0.0) -> None:
        pts: list[Vector] = []
        n_seg = max(5, int(drop_len / 0.085))
        p_cur = p_top.copy()
        pts.append(p_cur.copy())
        p_arch = p_top + out_dir * rng.uniform(0.038, 0.068) + side_dir * (drift * 0.15) + Vector((0.0, 0.0, rng.uniform(0.015, 0.045)))
        pts.append(p_arch.copy())
        p_cur = p_arch
        phase = rng.uniform(0.0, math.pi * 2.0)
        for si in range(1, n_seg + 1):
            frac = si / float(n_seg)
            sway = math.sin(frac * math.pi * 1.8 + phase) * 0.055 + drift * (0.85 / n_seg)
            step = Vector((0.0, 0.0, -drop_len / n_seg)) + side_dir * sway + out_dir * rng.uniform(0.002, 0.014)
            p_cur = p_cur + step
            pts.append(p_cur.copy())
        for i in range(len(pts) - 1):
            frac = i / float(len(pts))
            r0 = max(0.003, 0.008 * (1.0 - 0.55 * frac))
            r1 = max(0.0025, 0.008 * (1.0 - 0.55 * ((i + 1) / len(pts))))
            add_cyl_bm(bm, tuple(pts[i]), tuple(pts[i + 1]), r0, r1, seg=5, mat_index=0)
            seg_dir = (pts[i + 1] - pts[i]).normalized()
            n_leaves = 4 if frac < 0.45 else 3
            for li in range(n_leaves):
                t = (li + rng.uniform(0.15, 0.85)) / float(n_leaves)
                pos = pts[i].lerp(pts[i + 1], t)
                side_sgn = -1.0 if ((i + li) % 2 == 0) else 1.0
                l_fwd = (
                    seg_dir * rng.uniform(0.30, 0.75)
                    + side_dir * (side_sgn * rng.uniform(0.45, 0.95))
                    + out_dir * rng.uniform(0.25, 0.75)
                    + Vector((0.0, 0.0, rng.uniform(-0.25, 0.25)))
                ).normalized()
                l_norm = (out_dir * 0.72 + Vector((0.0, 0.0, 0.68))).normalized()
                sz = rng.uniform(0.068, 0.118) * (1.0 - 0.38 * frac)
                mat_id = 1 if (frac < 0.35 or rng.random() < 0.58) else 2
                _add_ivy_leaf_bm(bm, pos + out_dir * rng.uniform(0.006, 0.022), l_fwd, l_norm, sz, sz * 0.82, mat_id)

    def add_crest_cluster(center: Vector, out_dir: Vector, side_dir: Vector, count: int = 24, spread: float = 0.22, h_max: float = 0.20) -> None:
        for _ in range(count):
            pos = (
                center
                + side_dir * rng.gauss(0.0, spread * 0.52)
                + out_dir * rng.uniform(-0.040, 0.052)
                + Vector((0.0, 0.0, rng.uniform(0.032, max(0.06, h_max))))
            )
            l_fwd = (
                side_dir * rng.uniform(-0.95, 0.95)
                + out_dir * rng.uniform(0.15, 0.95)
                + Vector((0.0, 0.0, rng.uniform(-0.05, 0.65)))
            ).normalized()
            l_norm = (Vector((0.0, 0.0, 0.85)) + out_dir * 0.50).normalized()
            sz = rng.uniform(0.070, 0.125)
            mat_id = 1 if (pos.z > 4.25 or rng.random() < 0.55) else 2
            _add_ivy_leaf_bm(bm, pos, l_fwd, l_norm, sz, sz * 0.84, mat_id)

    # 1. North-West Cascade along Y=4.994
    out_n, side_n = Vector((0.0, 1.0, 0.0)), Vector((1.0, 0.0, 0.0))
    for cx, cnt, hm in [
        (-2.98, 28, 0.22), (-2.72, 26, 0.20), (-2.42, 32, 0.24),
        (-2.12, 30, 0.22), (-1.85, 22, 0.17), (-1.62, 14, 0.13),
    ]:
        add_crest_cluster(Vector((cx, C.Y_BAL2_N - 0.034, 4.174)), out_n, side_n, count=cnt, spread=0.20, h_max=hm)
    for sx, drop, drift in [
        (-2.92, 0.26, -0.06), (-2.62, 0.42, +0.16), (-2.48, 0.64, +0.24),
        (-2.35, 0.56, +0.18), (-2.18, 0.72, +0.28), (-2.02, 0.48, +0.12), (-1.82, 0.34, +0.20),
    ]:
        add_vine_strand(Vector((sx, C.Y_BAL2_N + 0.032, 4.180)), out_n, drop, side_n, drift=drift)

    # 2. v42.1 45-deg NW Chamfer Bushy Crest (skipping downspout corridor t in [0.40, 0.64]!)
    c2a = Vector((C.F2_CHAMF1[0], C.F2_CHAMF1[1], 4.174))
    c2b = Vector((C.F2_CHAMF2[0], C.F2_CHAMF2[1], 4.174))
    side_ch = (c2b - c2a).normalized()
    out_ch = Vector((-0.7071, 0.7071, 0.0))
    for t, cnt in [(0.08, 22), (0.22, 24), (0.34, 20), (0.70, 20), (0.84, 24), (0.94, 20)]:
        p = c2a.lerp(c2b, t) - out_ch * 0.032
        add_crest_cluster(p, out_ch, side_ch, count=cnt, spread=0.13, h_max=0.20)
    for t, drop, drift in [(0.14, 0.38, 0.10), (0.28, 0.28, -0.08), (0.72, 0.42, 0.14), (0.86, 0.30, -0.06)]:
        p = c2a.lerp(c2b, t) + out_ch * 0.034 + Vector((0.0, 0.0, 0.008))
        add_vine_strand(p, out_ch, drop, side_ch, drift=drift)

    # 3. West NW Top Crest aligned cleanly to v42.1 X_BAL2_W = -4.123!
    out_w, side_w = Vector((-1.0, 0.0, 0.0)), Vector((0.0, -1.0, 0.0))
    for cy in (3.76, 3.52, 3.30):
        add_crest_cluster(Vector((C.X_BAL2_W + 0.036, cy, 4.174)), out_w, side_w, count=18, spread=0.14, h_max=0.18)
    for sy, drop, drift in [(3.70, 0.32, 0.08), (3.44, 0.24, -0.06)]:
        add_vine_strand(Vector((C.X_BAL2_W - 0.034, sy, 4.180)), out_w, drop, side_w, drift=drift)

    create_mesh_object("Step7_2F_NW_TrailingIvy", bm, [pal["ivy_stem"], pal["ivy_leaf_sun"], pal["ivy_leaf_deep"]], col, uv_scale=1.0)
    names.append("Step7_2F_NW_TrailingIvy")

    # 4. 3F West Planter Soil + Potted Herbs (strictly inside hollow trough!)
    bm_p3 = bmesh.new()
    add_box_bm(bm_p3, (-4.380, 3.484, 7.116), (-4.252, 4.226, 7.420), mat_index=0)
    for cy in (3.62, 3.85, 4.08):
        for _ in range(14):
            pos = Vector((rng.uniform(-4.34, -4.29), cy + rng.uniform(-0.08, 0.08), rng.uniform(7.532, 7.62)))
            lf = Vector((rng.uniform(-0.45, 0.35), rng.uniform(-0.55, 0.55), rng.uniform(0.65, 1.0))).normalized()
            ln = Vector((-0.5, 0.0, 0.85)).normalized()
            sz = rng.uniform(0.050, 0.082)
            _add_ivy_leaf_bm(bm_p3, pos, lf, ln, sz, sz * 0.78, 1 if rng.random() < 0.6 else 2)
    create_mesh_object("Step7_3F_PlanterFoliage", bm_p3, [pal["planter_soil"], pal["ivy_leaf_sun"], pal["ivy_leaf_deep"]], col, uv_scale=1.0)
    names.append("Step7_3F_PlanterFoliage")
    return names


# =============================================================================
# 8. EAST 3F STORE3F HIGH WINDOW SECURITY BAR GRILLE (面格子) + SLOPED RAIN HOOD (小雨披)
# =============================================================================
def build_east_3f_grille_v42(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[str]:
    gy0, gy1 = C.STORE3F_E_WIN_Y0 - 0.035, C.STORE3F_E_WIN_Y1 + 0.035
    gz0, gz1 = C.STORE3F_E_WIN_Z0 + 0.012, C.STORE3F_E_WIN_Z1 + 0.015
    gx_wall = C.X_E + 0.016   # 11.876 (+5 mm clear of Store3FSkin 11.871!)
    gx_bar0, gx_bar1 = 11.930, 11.954

    bm_gr = bmesh.new()
    add_box_bm(bm_gr, (gx_bar0, gy0, gz0), (gx_bar1, gy1, gz0 + 0.022), mat_index=0)
    add_box_bm(bm_gr, (gx_bar0, gy0, gz1 - 0.022), (gx_bar1, gy1, gz1), mat_index=0)
    for bi in range(5):
        by = (gy0 + 0.045) + bi * ((gy1 - gy0 - 0.090) / 4.0)
        add_box_bm(bm_gr, (gx_bar0 + 0.004, by - 0.008, gz0 + 0.023), (gx_bar1 - 0.004, by + 0.008, gz1 - 0.023), mat_index=0)
    for sy in (gy0 + 0.012, gy1 - 0.012):
        for sz in (gz0 + 0.011, gz1 - 0.011):
            add_box_bm(bm_gr, (gx_wall, sy - 0.010, sz - 0.010), (gx_bar0 - 0.001, sy + 0.010, sz + 0.010), mat_index=0)
    hy0, hy1 = gy0 - 0.045, gy1 + 0.045
    vx_in, vx_out = gx_wall, gx_wall + 0.190
    va = [bm_gr.verts.new((vx_in, hy0, 8.675)), bm_gr.verts.new((vx_out, hy0, 8.625)),
          bm_gr.verts.new((vx_out, hy0, 8.655)), bm_gr.verts.new((vx_in, hy0, 8.705))]
    vb = [bm_gr.verts.new((vx_in, hy1, 8.675)), bm_gr.verts.new((vx_out, hy1, 8.625)),
          bm_gr.verts.new((vx_out, hy1, 8.655)), bm_gr.verts.new((vx_in, hy1, 8.705))]
    bm_gr.faces.new(list(reversed(va))).material_index = 1
    bm_gr.faces.new(vb).material_index = 1
    for k in range(4):
        nk = (k + 1) % 4
        bm_gr.faces.new((va[k], vb[k], vb[nk], va[nk])).material_index = 1
    create_mesh_object("Step7_East3F_Store3F_GrilleAndHood", bm_gr, [pal["alum_frame"], pal["alum_sill"]], col, uv_scale=1.0)
    return ["Step7_East3F_Store3F_GrilleAndHood"]


# =============================================================================
# MASTER v42 STEP 7 DETAIL BUILDER
# =============================================================================
def build_step7_details_v42(
    pal: dict[str, bpy.types.Material],
    col_step7: bpy.types.Collection,
    col_details: bpy.types.Collection,
) -> dict:
    summary = {
        "gate1_upgrades_v42": rebuild_v42_gate1_upgrades(pal, col_details, col_step7),
        "windows_and_s01_v42": build_all_windows_and_s01_v42(pal, col_step7),
        "pet_shop_1f_v42": build_1f_pet_shop_v42(pal, col_step7),
        "corridor_1f_v42": build_1f_corridor_details_v42(pal, col_step7),
        "dry_cleaner_1f_v42": build_1f_dry_cleaner_v42(pal, col_step7),
        "west_shops_sw_door_v42": build_1f_west_shops_and_sw_door_v42(pal, col_step7),
        "nw_ivy_2f_v42": build_2f_nw_trailing_ivy_v42(pal, col_step7),
        "east_3f_grille_v42": build_east_3f_grille_v42(pal, col_step7),
    }
    return {
        "version": "v42_step7",
        "step7_object_count": sum(len(v) for v in summary.values()),
        "groups": summary,
    }
