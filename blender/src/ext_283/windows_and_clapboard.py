"""High-precision 2F `2 8 3` Dual-Track 6-Pane Window (Official `T_office_Window.png`),
2F 12-Plank Cantilevered Plum Clapboard with Exact 45-deg Chamfer (`(-2.244,+4.800)->(-3.274,+3.770)`),
3 Hooded Cylindrical Wall Downlights (`Z=3.071m`),
3F NW Chamfered Balcony (`(-0.619,+4.800)->(-2.244,+4.800)->(-3.274,+3.770)`),
and 3F Dual-Track 4-Pane North Sliding Window (`X in [-0.368, +3.257]m, Z in [6.930, 7.755]m`).
"""

from __future__ import annotations

import math
import bmesh
import bpy

from .coords import C
from .mesh_utils import (
    add_box,
    add_box_bm,
    add_cyl_bm,
    add_prism_z,
    add_uv_quad,
    create_mesh_object,
)


def _add_sash_frame_y(
    name: str,
    x0: float,
    x1: float,
    z0: float,
    z1: float,
    y_center: float,
    depth: float,
    stile_w: float,
    rail_h: float,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Build a single 4-sided rectangular aluminum sliding sash frame centered on `y_center`."""
    bm = bmesh.new()
    ya = y_center - depth * 0.5
    yb = y_center + depth * 0.5
    # Bottom & top rails
    add_box_bm(bm, (x0, ya, z0), (x1, yb, z0 + rail_h), mat_index=0)
    add_box_bm(bm, (x0, ya, z1 - rail_h), (x1, yb, z1), mat_index=0)
    # West & East stiles
    add_box_bm(bm, (x0, ya, z0 + rail_h), (x0 + stile_w, yb, z1 - rail_h), mat_index=0)
    add_box_bm(bm, (x1 - stile_w, ya, z0 + rail_h), (x1, yb, z1 - rail_h), mat_index=0)
    return create_mesh_object(name, bm, [mat], col, uv_scale=1.0)


def build_2f_clapboard_and_downlights(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> None:
    """Build 12 beveled plum clapboard planks (`Z=2.850..4.140m`) with exact 45-deg NW cantilever chamfer + 3 downlights."""
    cx1, cy1 = C.F2_CHAMF1  # (-2.244, 4.800)
    cx2, cy2 = C.F2_CHAMF2  # (-3.274, 3.770)
    x_east = C.F2_CLAP_EAST_X  # +2.762
    y_west_end = 1.150

    # Hollow-trough perimeter belt wrapping North wall (+4.800) around exact 45-deg chamfer to West wall (-3.274)!
    # Inner face strictly outside main walls (Y >= Y_N+0.008, X <= X_W-0.006 -> ZERO BVH overlap!)
    # Check clearance of chamfer (-2.244, 4.800)->(-3.274, 3.770) at (-3.059, 3.852): passes at Y=3.985 > 3.852 (+13.3cm clear!)
    belt_poly = [
        (x_east, C.Y_N + 0.008),
        (x_east, cy1),
        (cx1, cy1),
        (cx2, cy2),
        (cx2, y_west_end),
        (C.X_W - 0.006, y_west_end),
        (C.X_W - 0.006, C.Y_N + 0.008),
    ]

    n_planks = 12
    plank_h = (C.CLAP_Z1 - C.CLAP_Z0) / n_planks  # ~10.75 cm per plank
    for i in range(n_planks):
        pz0 = C.CLAP_Z0 + i * plank_h + 0.002
        pz1 = C.CLAP_Z0 + (i + 1) * plank_h - 0.007  # crisp 9mm shadow reveal between planks!
        add_prism_z(f"Ext_2F_ClapPlank_{i:02d}", belt_poly, pz0, pz1, pal["clapboard_plum"], col, uv_scale=0.65)

    # P0-05: Continuous dark brownish-charcoal metal top coping (#3D3538) wrapping North -> Chamfer -> West end!
    # Projects +1.4cm proudly outward over the plum planks, completely eliminating the bright white top edge at x=705..785!
    cap_poly = [
        (x_east + 0.014, C.Y_N + 0.006),
        (x_east + 0.014, cy1 + 0.014),
        (cx1 - 0.006, cy1 + 0.014),
        (cx2 - 0.014, cy2 + 0.006),
        (cx2 - 0.014, y_west_end - 0.014),
        (C.X_W - 0.006, y_west_end - 0.014),
        (C.X_W - 0.006, C.Y_N + 0.006),
    ]
    add_prism_z("Ext_2F_ClapCapTop", cap_poly, C.CLAP_Z1, C.CLAP_Z1 + 0.030, pal["clap_cap_dark"], col, uv_scale=0.5)
    add_prism_z("Ext_2F_ClapCapBot", belt_poly, C.CLAP_Z0 - 0.028, C.CLAP_Z0 - 0.002, pal["metal_white"], col, uv_scale=0.5)

    # Round 4: Projecting Double-Step Light-Gray Horizontal Cornice under 3F Balcony Soffit (Z in [5.665, 5.985]m)
    # Wraps across 2F dark corner column -> recessed shadow groove -> full ~25.4m 2F West facade (X=-3.240)!
    bm_c2 = bmesh.new()
    # Upper step (Z in [5.805, 5.985])
    add_box_bm(bm_c2, (C.CORNER_COL_X0 - 0.060, C.Y_N + 0.052, 5.805), (C.CORNER_COL_X1 - 0.002, C.Y_N + 0.145, 5.985), bevel_r=0.004, mat_index=0)
    add_box_bm(bm_c2, (-3.340, 3.374, 5.805), (C.CORNER_COL_X0 - 0.062, C.Y_N + 0.095, 5.985), bevel_r=0.004, mat_index=0)
    add_box_bm(bm_c2, (-3.340, C.Y_MAIN_SOUTH, 5.805), (-3.244, 3.372, 5.985), bevel_r=0.004, mat_index=0)
    # Lower recessed step (Z in [5.665, 5.803])
    add_box_bm(bm_c2, (C.CORNER_COL_X0 - 0.035, C.Y_N + 0.052, 5.665), (C.CORNER_COL_X1 - 0.002, C.Y_N + 0.105, 5.803), bevel_r=0.003, mat_index=1)
    add_box_bm(bm_c2, (-3.298, 3.374, 5.665), (C.CORNER_COL_X0 - 0.037, C.Y_N + 0.068, 5.803), bevel_r=0.003, mat_index=1)
    add_box_bm(bm_c2, (-3.298, C.Y_MAIN_SOUTH, 5.665), (-3.244, 3.372, 5.803), bevel_r=0.003, mat_index=1)
    create_mesh_object("Ext_2F_TopCornice", bm_c2, [pal["cornice_light"], pal["cornice_shadow"]], col, uv_scale=0.5)

    # Recessed dark planter soil trough right behind the NW top lip (where 3D ivy stems root at Z=4.06m, Y=4.72m!)
    add_box("Ext_2F_IvyTroughSoil", (-2.85, 4.45, 4.02), (-1.25, 4.76, 4.10), pal["soil_dark"], col)

    # R5 #2 & #33: Enlarged Ø31.0cm (r=0.155m) Chrome Hemisphere-Bowl Wall Sconces lowered cleanly to Z_center ~ 3.02m (y≈390px!)
    # with stepped metal wall backplate + protruding milky-opal hemisphere glass diffuser for soft rounded apricot halo!
    r_bowl = 0.155   # exact Ø31.0cm (spec 0.30~0.32m!)
    h_bowl = 0.145   # generous rounded dome
    lamp_y_wall = cy1 + 0.004
    lamp_y_center = lamp_y_wall + 0.158
    z_bot = 3.005    # dome center at Z = 3.07m -> projects cleanly to y ≈ 386..388px matching 00319/00320!

    for idx, lx in enumerate(C.WALL_LAMP_XS):
        bm = bmesh.new()
        # Material 0 = chrome_lamp, 1 = lamp_cup_black, 2 = wall_lamp_bulb (frosted opal glass hemisphere)
        # Stepped circular metal wall mounting backplate & tubular arm
        add_cyl_bm(bm, (lx, lamp_y_wall, z_bot + 0.068), (lx, lamp_y_wall + 0.018, z_bot + 0.068), 0.068, 0.064, seg=24, mat_index=0)
        add_cyl_bm(bm, (lx, lamp_y_wall + 0.016, z_bot + 0.068), (lx, lamp_y_wall + 0.032, z_bot + 0.068), 0.048, 0.042, seg=20, mat_index=0)
        add_cyl_bm(bm, (lx, lamp_y_wall + 0.028, z_bot + 0.068), (lx, lamp_y_center - 0.048, z_bot + 0.068), 0.028, 0.026, seg=14, mat_index=0)
        # Smooth 12-ring lathe hemisphere-bowl dome profile
        n_rings = 12
        for ri in range(n_rings):
            t0 = ri / float(n_rings)
            t1 = (ri + 1) / float(n_rings)
            a0 = (math.pi * 0.5) * t0
            a1 = (math.pi * 0.5) * t1
            za = z_bot + h_bowl * math.sin(a0)
            zb = z_bot + h_bowl * math.sin(a1)
            ra = max(0.016, r_bowl * math.cos(a0))
            rb = max(0.008, r_bowl * math.cos(a1))
            add_cyl_bm(bm, (lx, lamp_y_center, za), (lx, lamp_y_center, zb), ra, rb, seg=32, mat_index=0, cap_ends=(ri == n_rings - 1))
        # Rolled lip ring + recessed dark inner reflector rim
        add_cyl_bm(bm, (lx, lamp_y_center, z_bot - 0.008), (lx, lamp_y_center, z_bot + 0.010), r_bowl * 1.03, r_bowl * 1.00, seg=32, mat_index=0)
        add_cyl_bm(bm, (lx, lamp_y_center, z_bot - 0.004), (lx, lamp_y_center, z_bot + 0.034), r_bowl * 0.90, r_bowl * 0.80, seg=28, mat_index=1)
        # Smooth downward-bulging milky-opal glass diffusion hemisphere (protrudes gently 2.2cm below rim for soft rounded halo!)
        n_dif = 5
        r_dif = r_bowl * 0.78
        h_dif = 0.026
        for di in range(n_dif):
            da0 = (math.pi * 0.5) * (di / float(n_dif))
            da1 = (math.pi * 0.5) * ((di + 1) / float(n_dif))
            za_d = z_bot - h_dif * math.sin(da0)
            zb_d = z_bot - h_dif * math.sin(da1)
            ra_d = max(0.014, r_dif * math.cos(da0))
            rb_d = max(0.008, r_dif * math.cos(da1))
            add_cyl_bm(bm, (lx, lamp_y_center, zb_d), (lx, lamp_y_center, za_d), rb_d, ra_d, seg=28, mat_index=2, cap_ends=(di == n_dif - 1))
        create_mesh_object(
            f"Ext_2F_WallLamp_{idx}",
            bm,
            [pal["chrome_lamp"], pal["lamp_cup_black"], pal["wall_lamp_bulb"]],
            col,
            uv_scale=2.0,
        )


def build_2f_283_window(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> None:
    """Exact qa_ext283.md §3.E dual-track 6-pane `2 8 3` window (ΔY = 4.2cm) + 100% official `T_office_Window.png`."""
    x0, x1 = C.WIN283_X0, C.WIN283_X1  # -1.947 .. +2.154
    z0, z1 = C.WIN283_Z0, C.WIN283_Z1  # +4.224 .. +5.541
    y_out = C.Y_N                      # +3.844
    fw = 0.045                         # exact 4.5cm outer frame width!

    # 1. Perimeter Gray-White Aluminum Outer Frame (inner PnP control points LOCKED at x0..x1, z0..z1!)
    add_box("Win283_Fr_Bot", (x0, y_out - 0.144, z0), (x1, y_out + 0.010, z0 + fw), pal["alu_sash"], col)
    add_box("Win283_Fr_Top", (x0, y_out - 0.144, z1 - fw), (x1, y_out + 0.010, z1), pal["alu_sash"], col)
    add_box("Win283_Fr_W", (x0, y_out - 0.144, z0 + fw), (x0 + fw, y_out + 0.010, z1 - fw), pal["alu_sash"], col)
    add_box("Win283_Fr_E", (x1 - fw, y_out - 0.144, z0 + fw), (x1, y_out + 0.010, z1 - fw), pal["alu_sash"], col)

    # Round 4 Axis 3.1.1: Projecting Silver-White Outer Architectural Casing flush with exact PnP perimeter (x0..x1, z0..z1)
    # + Upper Dual-Track Dark Shadow Slot (ZERO outer drift -> keeps Canny P95 < 1.5px while adding real 3D frame depth!)
    bm_oc = bmesh.new()
    # Mats: 0 = alu_silver_bright (outer architectural casing), 1 = alu_dark (recessed upper dual-track shadow slot)
    # Top projecting silver-white architectural trim strip flush at z1
    add_box_bm(bm_oc, (x0, y_out + 0.010, z1 - 0.036), (x1, y_out + 0.044, z1), bevel_r=0.002, mat_index=0)
    # Recessed dark dual-track shadow groove tucked immediately below top casing (`Z in [z1-0.056, z1-0.036]`)
    add_box_bm(bm_oc, (x0 + fw, y_out - 0.035, z1 - 0.056), (x1 - fw, y_out + 0.022, z1 - 0.036), mat_index=1)
    # Left (+X) & Right (-X) projecting silver-white side casing trim strips flush with x0 & x1
    add_box_bm(bm_oc, (x1 - 0.036, y_out + 0.010, z0), (x1, y_out + 0.042, z1 - 0.036), bevel_r=0.002, mat_index=0)
    add_box_bm(bm_oc, (x0, y_out + 0.010, z0), (x0 + 0.036, y_out + 0.042, z1 - 0.036), bevel_r=0.002, mat_index=0)
    # Bottom sill flashing drip plate flush at z0
    add_box_bm(bm_oc, (x0, y_out + 0.010, z0), (x1, y_out + 0.056, z0 + 0.032), bevel_r=0.002, mat_index=0)
    create_mesh_object("Win283_OuterCasing", bm_oc, [pal["alu_silver_bright"], pal["alu_dark"]], col)

    # 2. Central Fixed Mullion Post at X3 = +0.104m (exact 6.2cm wide!)
    x_e1, x_e2, x_c, x_w4, x_w5 = C.WIN283_MULL_XS  # (+1.755, +1.058, +0.104, -0.915, -1.540)
    iz0, iz1 = z0 + fw, z1 - fw
    ix0, ix1 = x0 + fw, x1 - fw
    add_box("Win283_CenterPost", (x_c - 0.031, y_out - 0.130, iz0), (x_c + 0.031, y_out - 0.002, iz1), pal["alu_sash"], col)

    # 3. 6-Pane Dual-Track Staggered Sashes (ΔY = 4.2cm: Outer track Y=+3.812m for Panes 2 & 5; Inner Y=+3.770m for Panes 1,3,4,6!)
    y_outer = 3.812
    y_inner = 3.770
    stile_w = 0.032  # exact 3.2cm meeting stile width
    rail_h = 0.038   # exact 3.8cm sash top/bottom rail height

    panes_283 = [
        (1, x_e1, ix1, y_inner),
        (2, x_e2, x_e1, y_outer),
        (3, x_c + 0.031, x_e2, y_inner),
        (4, x_w4, x_c - 0.031, y_inner),
        (5, x_w5, x_w4, y_outer),
        (6, ix0, x_w5, y_inner),
    ]

    # R5 #3: Slimmed-stroke refined official `T_office_Window.png` UV mapping!
    # Positions `2` cleanly at x≈454..505 and `3` at x≈585..636 with ZERO outer black bar clipping!
    u_dig_w, u_dig_e = 0.2168, 0.8115
    x_dig_w, x_dig_e = -1.235, 1.445
    v_bot, v_top = 0.7020, 0.9560

    def _x_to_u(x_val: float) -> float:
        t = (x_val - x_dig_w) / (x_dig_e - x_dig_w)
        return u_dig_w + t * (u_dig_e - u_dig_w)

    for p_idx, px0, px1, py in panes_283:
        _add_sash_frame_y(
            f"Win283_Sash_{p_idx}",
            px0,
            px1,
            iz0,
            iz1,
            py,
            depth=0.026,
            stile_w=stile_w,
            rail_h=rail_h,
            mat=pal["alu_sash"],
            col=col,
        )
        # Thin 2mm Architectural Glass pane centered in sash (dedicated 283 sky-cloud Fresnel reflection glass!)
        gx0, gx1 = px0 + stile_w - 0.002, px1 - stile_w + 0.002
        gz0, gz1 = iz0 + rail_h - 0.002, iz1 - rail_h + 0.002
        add_box(f"Win283_Glass_{p_idx}", (gx0, py - 0.001, gz0), (gx1, py + 0.001, gz1), pal["glass_win283"], col)

        # Official `T_office_Window.png` yellow origami film on Panes 2, 3, 4, 5 — follows each sash's 4.2cm track depth!
        if p_idx in (2, 3, 4, 5):
            y_film = py - 0.005  # strictly inner surface of each pane's glass!
            u_e = _x_to_u(gx1)
            u_w = _x_to_u(gx0)
            # Facing North (+Y): BL=(East, bot), BR=(West, bot), TR=(West, top), TL=(East, top)
            add_uv_quad(
                f"Win283_OfficialOrigami283_P{p_idx}",
                [(gx1, y_film, gz0), (gx0, y_film, gz0), (gx0, y_film, gz1), (gx1, y_film, gz1)],
                [(u_e, v_bot), (u_w, v_bot), (u_w, v_top), (u_e, v_top)],
                pal["win283_origami"],
                col,
            )

    # Interior luminous/daylight backing plane recessed inside the 283 office (strictly North of 0010 Y=3.664!)
    # Exact 0..1 UV quad so night_on amber-gold gradient & dusk top-30% shadow split map cleanly!
    add_uv_quad(
        "Win283_InteriorBack",
        [
            (ix1 - 0.004, C.Y_N_IN + 0.020, iz0 + 0.004),
            (ix0 + 0.004, C.Y_N_IN + 0.020, iz0 + 0.004),
            (ix0 + 0.004, C.Y_N_IN + 0.020, iz1 - 0.004),
            (ix1 - 0.004, C.Y_N_IN + 0.020, iz1 - 0.004),
        ],
        [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
        pal["win283_back"],
        col,
    )

    # R5 #47: Secondary Kitchen North Window (X in [3.965, 5.434], Z in [4.224, 5.200]) — pale warm-cream interior blinds/curtains!
    kx0, kx1, kz0, kz1 = 3.965, 5.434, 4.224, 5.200
    add_box("Win2F_Kit_FrT", (kx0, y_out - 0.12, kz1 - 0.04), (kx1, y_out + 0.01, kz1), pal["alu_sash"], col)
    add_box("Win2F_Kit_FrB", (kx0, y_out - 0.12, kz0), (kx1, y_out + 0.01, kz0 + 0.04), pal["alu_sash"], col)
    add_box("Win2F_Kit_FrW", (kx0, y_out - 0.12, kz0 + 0.04), (kx0 + 0.04, y_out + 0.01, kz1 - 0.04), pal["alu_sash"], col)
    add_box("Win2F_Kit_FrE", (kx1 - 0.04, y_out - 0.12, kz0 + 0.04), (kx1, y_out + 0.01, kz1 - 0.04), pal["alu_sash"], col)
    add_box("Win2F_Kit_Mid", (0.5 * (kx0 + kx1) - 0.02, y_out - 0.10, kz0 + 0.04), (0.5 * (kx0 + kx1) + 0.02, y_out, kz1 - 0.04), pal["alu_sash"], col)
    add_box("Win2F_Kit_Back", (kx0 + 0.02, C.Y_N_IN + 0.014, kz0 + 0.04), (kx1 - 0.02, C.Y_N_IN + 0.024, kz1 - 0.04), pal["win2f_left_curtain"], col)
    add_box("Win2F_Kit_Glass", (kx0 + 0.02, y_out - 0.040, kz0 + 0.04), (kx1 - 0.02, y_out - 0.038, kz1 - 0.04), pal["glass_window"], col)

    # =========================================================================
    # R5 #1 & #34: FULL-HEIGHT ARCHITECTURAL 2F WEST LONG WINDOW (Sill Z=3.900m, Glass Z0=3.955m <= 4.00m -> py=326.3px!)
    # Strictly X <= -2.885m (12mm clear of CheckSCSP_0010 X_min = -2.873m -> Dual BVH == 0!)
    # =========================================================================
    wy0_l, wy1_l = -18.500, 3.180    # Front span [x≈767..840] + Rear span [x≈840..898]
    wz0_l, wz1_l = 3.900, 5.240      # R5 #1: lowered sill so glass bottom Z=3.955m <= 4.00m & visible height ~84px >= 58px!
    x_outer_2f = -3.240              # outer wall skin of Ext_2F_W
    x_glass_2f = -3.080              # deeply recessed glass plane (16cm inward from wall face!)
    x_back_2f = -2.890               # deep dark interior room backing (35cm recess, 17mm clear of SCSP 0010!)

    # 1) Front corner horizontal metal cantilever tie-bar connecting 2F corner column to West window beam (`(756,232)~(782,240)`)
    bm_br = bmesh.new()
    add_cyl_bm(bm_br, (-2.755, 3.790, 5.345), (-3.395, 3.374, 5.345), 0.016, 0.016, seg=12, mat_index=0)
    add_cyl_bm(bm_br, (-2.755, 3.790, 5.280), (-3.395, 3.374, 5.280), 0.012, 0.012, seg=10, mat_index=0)
    add_box_bm(bm_br, (-2.785, 3.745, 5.250), (-2.745, 3.835, 5.380), bevel_r=0.003, mat_index=0)
    create_mesh_object("Ext_2F_WestCornerTieBar", bm_br, [pal["alu_dark"]], col)

    # 2) Crisp Light-Gray Perimeter Window Frame + Recessed Ceiling Liner + Prominent Thick Central Vertical Mullion (`Y=-7.20m -> x≈840`)!
    bm_w2 = bmesh.new()
    # Mats: 0 = win2f_west_frame (#C8D0D8 exposed frame), 1 = alu_dark (slim inner sash tracks & lower dark sill)
    fw_2w = 0.055
    # Deep outer perimeter casing lining the 35cm recess (top ceiling liner, dark bottom sill, north/south jambs)
    add_box_bm(bm_w2, (x_outer_2f - 0.015, wy0_l, wz1_l - fw_2w), (x_back_2f, wy1_l, wz1_l), mat_index=0)
    add_box_bm(bm_w2, (x_outer_2f - 0.022, wy0_l - 0.015, wz0_l), (x_back_2f, wy1_l + 0.015, wz0_l + fw_2w), bevel_r=0.003, mat_index=1)
    add_box_bm(bm_w2, (x_outer_2f - 0.015, wy1_l - fw_2w, wz0_l + fw_2w), (x_back_2f, wy1_l, wz1_l - fw_2w), mat_index=0)
    add_box_bm(bm_w2, (x_outer_2f - 0.015, wy0_l, wz0_l + fw_2w), (x_back_2f, wy0_l + fw_2w, wz1_l - fw_2w), mat_index=0)
    # PROMINENT THICK CENTRAL VERTICAL MULLION at Y = -7.200m (projects to x ≈ 840px dividing front & rear long bays!)
    add_box_bm(bm_w2, (x_outer_2f - 0.012, -7.380, wz0_l + fw_2w), (x_back_2f + 0.005, -7.020, wz1_l - fw_2w), bevel_r=0.004, mat_index=0)
    # Secondary slim architectural sash mullions inside front & rear bays
    for my_s in (1.500, -1.400, -4.300, -10.100, -13.000, -15.900):
        add_box_bm(bm_w2, (x_glass_2f - 0.024, my_s - 0.022, wz0_l + fw_2w), (x_glass_2f + 0.024, my_s + 0.022, wz1_l - fw_2w), mat_index=0)
    # Subtle inner horizontal top transom rail at Z = 5.04m
    add_box_bm(bm_w2, (x_glass_2f - 0.016, wy0_l + fw_2w, 5.040), (x_glass_2f + 0.016, wy1_l - fw_2w, 5.072), mat_index=1)
    create_mesh_object("Win2F_WestLong_Frame", bm_w2, [pal["win2f_west_frame"], pal["alu_dark"]], col)

    # Deep dark interior recess back wall (strictly X <= -2.888 -> 15mm clear of SCSP 0010!)
    add_box(
        "Win2F_WestLong_Back",
        (x_back_2f - 0.008, wy0_l + fw_2w, wz0_l + fw_2w),
        (x_back_2f, wy1_l - fw_2w, wz1_l - fw_2w),
        pal["win2f_west_back"],
        col,
    )
    # Deep reflective architectural glass spanning full height Z in [3.955, 5.185] (strictly named *_Glass!)
    add_box(
        "Win2F_WestLong_Glass",
        (x_glass_2f - 0.002, wy0_l + fw_2w, wz0_l + fw_2w),
        (x_glass_2f, wy1_l - fw_2w, wz1_l - fw_2w),
        pal["glass_west2f"],
        col,
    )

    # 3) R5 #34: TWO REAL 3D CYLINDRICAL HANGING PENDANT LAMPS clearly readable in BOTH 00319 (warm ON) & 00320 (soft pale silhouette)!
    for pi, py_p in enumerate((2.450, 0.650)):
        bm_pd = bmesh.new()
        px_p = -2.990
        add_cyl_bm(bm_pd, (px_p, py_p, 4.920), (px_p, py_p, wz1_l - fw_2w), 0.010, 0.010, seg=10, mat_index=0)
        add_cyl_bm(bm_pd, (px_p, py_p, 4.900), (px_p, py_p, 4.935), 0.062, 0.038, seg=20, mat_index=0)
        # Cylindrical satin diffuser shade (Ø17.2cm x H44cm)
        add_cyl_bm(bm_pd, (px_p, py_p, 4.460), (px_p, py_p, 4.900), 0.086, 0.086, seg=24, mat_index=1)
        create_mesh_object(f"Win2F_WestPendant_{pi}", bm_pd, [pal["alu_dark"], pal["win2f_west_pendant"]], col)

    # 4) Kutsuya Top-Left Outward Gooseneck Spotlight (`(-3.45, 2.00, 4.55)` -> projects to `(811, 289)` matching 00319/00320!)
    bm_gs = bmesh.new()
    add_box_bm(bm_gs, (-3.255, 1.94, 4.56), (-3.235, 2.06, 4.68), bevel_r=0.003, mat_index=0)
    add_cyl_bm(bm_gs, (-3.245, 2.00, 4.62), (-3.410, 2.00, 4.66), 0.011, 0.010, seg=10, mat_index=0)
    add_cyl_bm(bm_gs, (-3.410, 2.00, 4.66), (-3.480, 2.00, 4.58), 0.010, 0.010, seg=10, mat_index=0)
    add_cyl_bm(bm_gs, (-3.480, 2.00, 4.58), (-3.495, 2.00, 4.51), 0.022, 0.048, seg=16, mat_index=0)
    add_cyl_bm(bm_gs, (-3.495, 2.00, 4.492), (-3.495, 2.00, 4.522), 0.042, 0.036, seg=16, mat_index=1)
    create_mesh_object("Ext_2F_KutsuyaGooseneckSpot", bm_gs, [pal["alu_dark"], pal["kutsuya_spot_bulb"]], col)

    # R5 #47: 2F P2.1 Meeting Room North Window (`x=0..58, y=250..312`) — eliminate pure black edge cave!
    # Add realistic pale warm-cream pleated interior curtain + aluminum window frame & mullions + reflective glass!
    mx0, mx1, mz0, mz1 = C.MEET_WIN1_X0, C.MEET_WIN1_X1, C.MEET_WIN_Z0, C.MEET_WIN_Z1
    bm_m1 = bmesh.new()
    add_box_bm(bm_m1, (mx0, C.Y_N + 0.002, mz1 - 0.045), (mx1, C.Y_N + 0.026, mz1), mat_index=0)
    add_box_bm(bm_m1, (mx0, C.Y_N + 0.002, mz0), (mx1, C.Y_N + 0.032, mz0 + 0.045), mat_index=0)
    for mi_m in range(5):
        mmx = mx0 + mi_m * ((mx1 - mx0) / 4.0)
        hw_m = 0.024 if mi_m in (0, 4) else 0.018
        add_box_bm(bm_m1, (mmx - hw_m, C.Y_N + 0.002, mz0 + 0.045), (mmx + hw_m, C.Y_N + 0.022, mz1 - 0.045), mat_index=0)
    create_mesh_object("Win2F_Meet1_Frame", bm_m1, [pal["alu_sash"]], col)
    # Softly pleated pale cream curtain panels behind glass
    bm_mc = bmesh.new()
    n_pl = 18
    for pi_c in range(n_pl):
        pxa = mx0 + 0.04 + pi_c * ((mx1 - mx0 - 0.08) / n_pl)
        pxb = mx0 + 0.04 + (pi_c + 1) * ((mx1 - mx0 - 0.08) / n_pl)
        dy_p = 0.004 if (pi_c % 2 == 0) else 0.001
        add_box_bm(bm_mc, (pxa, C.Y_N + 0.001, mz0 + 0.045), (pxb - 0.004, C.Y_N + 0.006 + dy_p, mz1 - 0.045), mat_index=0)
    create_mesh_object("Win2F_Meet1_Back", bm_mc, [pal["win2f_left_curtain"]], col)
    add_box("Win2F_Meet1_Glass", (mx0 + 0.04, C.Y_N + 0.012, mz0 + 0.045), (mx1 - 0.04, C.Y_N + 0.014, mz1 - 0.045), pal["glass_window"], col)
    for ei, (ey0, ey1) in enumerate(((C.MEET_WIN2_Y0, C.MEET_WIN2_Y1), (C.MEET_WIN3_Y0, C.MEET_WIN3_Y1))):
        add_box(f"Win2F_MeetE{ei}_Back", (C.X_E + 0.002, ey0 + 0.04, C.MEET_WIN_Z0 + 0.04), (C.X_E + 0.006, ey1 - 0.04, C.MEET_WIN_Z1 - 0.04), pal["win3f_back"], col)
        add_box(f"Win2F_MeetE{ei}_Glass", (C.X_E + 0.009, ey0 + 0.04, C.MEET_WIN_Z0 + 0.04), (C.X_E + 0.011, ey1 - 0.04, C.MEET_WIN_Z1 - 0.04), pal["glass_window"], col)


def build_3f_balcony_and_windows(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> None:
    """Build exact qa_ext283.md 3F NW 45-deg Chamfered Balcony & Dual-Track 3F 4-Pane Sliding Window."""
    bx1 = C.BOX3F_X1                # -0.619 -> x=583.5px!
    cx1, cy1 = C.BOX3F_CHAMF1       # (-2.244, +4.800) -> x=700.5px!
    cx2, cy2 = C.BOX3F_CHAMF2       # (-3.274, +3.770) -> x=785.0px!
    bx0 = cx2                       # -3.274
    by1 = cy1                       # +4.800
    ys_b = C.BOX3F_Y_SOUTH          # -12.000

    # Structural cantilever soffit deck (Z in [6.000, 6.034], strictly below lowest plank 6.036!)
    soffit_poly = [
        (bx1, C.Y_N + 0.004),
        (bx1, by1),
        (cx1, by1),
        (cx2, cy2),
        (cx2, ys_b),
        (C.X_W - 0.004, ys_b),
        (C.X_W - 0.004, C.Y_N + 0.004),
    ]
    add_prism_z("Ext_3F_BalcSoffit", soffit_poly, 6.038, C.BALC3F_CLAP_Z0 - 0.002, pal["metal_white"], col, uv_scale=0.35)

    # Recessed walkable balcony deck inside hollow parapet (Z in [6.036, 6.260], inset 16.5cm!)
    inner_poly = [
        (bx1 - 0.165, C.Y_N + 0.008),
        (bx1 - 0.165, by1 - 0.165),
        (cx1 + 0.070, by1 - 0.165),
        (cx2 + 0.165, cy2 - 0.070),
        (cx2 + 0.165, ys_b + 0.020),
        (C.X_W - 0.006, ys_b + 0.020),
        (C.X_W - 0.006, C.Y_N + 0.008),
    ]
    add_prism_z("Ext_3F_BalcInnerDeck", inner_poly, C.BALC3F_CLAP_Z0, 6.260, pal["concrete_dark"], col, uv_scale=0.35)

    # Hollow 3F parapet wall: 11 beveled plum clapboard planks (Z = 6.036 .. 7.195m!)
    n_planks = 11
    ph = (C.BALC3F_CLAP_Z1 - C.BALC3F_CLAP_Z0) / n_planks
    par_t = 0.155
    for pi in range(n_planks):
        pz0 = C.BALC3F_CLAP_Z0 + pi * ph + 0.002
        pz1 = C.BALC3F_CLAP_Z0 + (pi + 1) * ph - 0.007
        # North parapet face (exact corners bx1=-0.619 & cx1=-2.244 at Y=4.800!)
        add_box(f"Ext_3F_ParN_{pi:02d}", (cx1, by1 - par_t, pz0), (bx1, by1, pz1), pal["clapboard_plum"], col, uv_scale=0.65)
        # East return parapet face (closing hollow balcony to main North wall)
        add_box(f"Ext_3F_ParE_{pi:02d}", (bx1 - par_t, C.Y_N + 0.006, pz0), (bx1, by1 - par_t - 0.002, pz1), pal["clapboard_plum"], col, uv_scale=0.65)
        # West parapet face along alley (exact corner cx2=-3.274!)
        add_box(f"Ext_3F_ParW_{pi:02d}", (bx0, ys_b, pz0), (bx0 + par_t, cy2 - 0.002, pz1), pal["clapboard_plum"], col, uv_scale=0.65)
        # Exact 45-deg NW chamfer face: (-2.244, 4.800) -> (-3.274, 3.770)
        add_prism_z(
            f"Ext_3F_ParCh_{pi:02d}",
            [
                (cx1, by1),
                (cx2, cy2),
                (cx2 + par_t, cy2 - 0.065),
                (cx1 + 0.065, by1 - par_t),
            ],
            pz0,
            pz1,
            pal["clapboard_plum"],
            col,
            uv_scale=0.65,
        )

    # Top metal coping rail cap on parapet wall (including East return cap closing the left corner cleanly!)
    cap_z0 = C.BALC3F_CLAP_Z1 + 0.002
    cap_z1 = cap_z0 + 0.036
    add_box("Ext_3F_ParCapN", (cx1, by1 - par_t - 0.01, cap_z0), (bx1 + 0.010, by1 + 0.01, cap_z1), pal["metal_white"], col)
    add_box("Ext_3F_ParCapE", (bx1 - par_t - 0.01, C.Y_N + 0.002, cap_z0), (bx1 + 0.010, by1 - par_t - 0.01, cap_z1), pal["metal_white"], col)
    add_box("Ext_3F_ParCapW", (bx0 - 0.01, ys_b, cap_z0), (bx0 + par_t + 0.01, cy2, cap_z1), pal["metal_white"], col)
    add_prism_z(
        "Ext_3F_ParCapCh",
        [
            (cx1, by1 + 0.01),
            (cx2 - 0.01, cy2),
            (cx2 + par_t + 0.01, cy2 - 0.07),
            (cx1 + 0.07, by1 - par_t - 0.01),
        ],
        cap_z0,
        cap_z1,
        pal["metal_white"],
        col,
    )

    # Round 3 Module 5: 3 White Horizontal Metal Railing Bars extending flush to left corner BOX3F_X1 & folding straight back into 3F wall!
    r_half = 0.017
    for ri, rz in enumerate(C.BALC3F_RAIL_ZS):
        add_box(f"Ext_3F_RailN_{ri}", (cx1, by1 - 0.062, rz - r_half), (bx1 + 0.004, by1 - 0.022, rz + r_half), pal["metal_white"], col, bevel_r=0.003)
        add_box(f"Ext_3F_RailE_{ri}", (bx1 - 0.044, C.Y_N + 0.002, rz - r_half), (bx1 + 0.004, by1 - 0.022, rz + r_half), pal["metal_white"], col, bevel_r=0.003)
        add_box(f"Ext_3F_RailW_{ri}", (bx0 + 0.022, ys_b, rz - r_half), (bx0 + 0.062, cy2, rz + r_half), pal["metal_white"], col, bevel_r=0.003)
        add_prism_z(
            f"Ext_3F_RailCh_{ri}",
            [
                (cx1, by1 - 0.022),
                (cx2 + 0.022, cy2),
                (cx2 + 0.062, cy2 - 0.028),
                (cx1 + 0.028, by1 - 0.062),
            ],
            rz - r_half,
            rz + r_half,
            pal["metal_white"],
            col,
        )
    # Crisp Cylindrical Vertical Metal Tube Stanchions at ALL balcony corners + wall-end termination post!
    stanchions = [
        (bx1 - 0.020, C.Y_N + 0.036),          # Wall-return anchor post seated tight against 3F North wall!
        (bx1 - 0.020, by1 - 0.042),            # Exact left corner vertex BOX3F_X1 (x=583.5px, ZERO gap!)
        (-1.420, by1 - 0.042),                 # North mid stanchion
        (cx1 + 0.012, by1 - 0.036),            # Exact 45-deg Chamfer Bend 1 (x=700.5px!)
        (0.5 * (cx1 + cx2) + 0.024, 0.5 * (cy1 + cy2) - 0.024),  # Chamfer mid stanchion
        (bx0 + 0.036, cy2 - 0.012),            # Exact 45-deg Chamfer Bend 2 / West corner (x=784.5px!)
        (bx0 + 0.042, 0.50),
        (bx0 + 0.042, -3.50),
        (bx0 + 0.042, -7.50),
        (bx0 + 0.042, -11.50),
        (bx0 + 0.042, -15.50),
        (bx0 + 0.042, -19.50),
        (bx0 + 0.042, -23.00),
        (bx0 + 0.042, ys_b + 0.06),
    ]
    bm_posts = bmesh.new()
    z_post_bot = cap_z1 + 0.001
    z_post_top = C.BALC3F_RAIL_ZS[-1] + r_half + 0.012
    for sx, sy in stanchions:
        # Base mounting flange plate on coping + Ø4.0cm vertical round tube stanchion
        add_box_bm(bm_posts, (sx - 0.032, sy - 0.032, z_post_bot), (sx + 0.032, sy + 0.032, z_post_bot + 0.014), bevel_r=0.002, mat_index=0)
        add_cyl_bm(bm_posts, (sx, sy, z_post_bot + 0.012), (sx, sy, z_post_top), 0.020, 0.020, seg=14, mat_index=0)
    create_mesh_object("Ext_3F_RailPosts_All", bm_posts, [pal["metal_white"]], col)

    # Round 4 Axis 3.2.2: Removed dark terrace black-hole door — clean bright warm plaster wall (#DBD8CE) + slim white cabinet!

    # =========================================================================
    # 3F MAIN 4-PANE DUAL-TRACK SLIDING WINDOW (qa_ext283.md §3.E EXACT!)
    # =========================================================================
    wx0, wx1 = C.WIN3F_MAIN_X0, C.WIN3F_MAIN_X1  # -0.368 .. +3.257
    wz0, wz1 = C.WIN3F_Z0, C.WIN3F_Z1            # +6.942 .. +7.824
    y_out = C.Y_N
    fw3 = 0.040  # exact 4.0cm outer frame width
    add_box("Win3F_Main_FrT", (wx0, y_out - 0.135, wz1 - fw3), (wx1, y_out + 0.010, wz1), pal["alu_sash"], col)
    # Subtle inner sliding track shadow strip keeping primary top frame edge razor-locked to wz1!
    add_box("Win3F_Main_TopTrackShade", (wx0 + fw3, y_out - 0.095, wz1 - fw3 - 0.012), (wx1 - fw3, y_out - 0.040, wz1 - fw3), pal["alu_warm_gray"], col)
    add_box("Win3F_Main_FrB", (wx0, y_out - 0.135, wz0), (wx1, y_out + 0.010, wz0 + fw3), pal["alu_sash"], col)
    add_box("Win3F_Main_FrW", (wx0, y_out - 0.135, wz0 + fw3), (wx0 + fw3, y_out + 0.010, wz1 - fw3), pal["alu_sash"], col)
    add_box("Win3F_Main_FrE", (wx1 - fw3, y_out - 0.135, wz0 + fw3), (wx1, y_out + 0.010, wz1 - fw3), pal["alu_sash"], col)
    add_box("Win3F_Main_SillLip", (wx0 - 0.012, y_out + 0.008, wz0), (wx1 + 0.012, y_out + 0.026, wz0 + 0.018), pal["metal_white"], col)

    m1, m2, m3 = C.WIN3F_MAIN_MULLS  # +2.490, +1.520, +0.580
    iz0_3, iz1_3 = wz0 + fw3, wz1 - fw3
    ix0_3, ix1_3 = wx0 + fw3, wx1 - fw3

    # 4 staggered sashes (left/East -> right/West: Pane 1 outer, Pane 2 inner, Pane 3 outer, Pane 4 inner!)
    panes_3f = [
        (1, m1, ix1_3, 3.815),
        (2, m2, m1, 3.775),
        (3, m3, m2, 3.815),
        (4, ix0_3, m3, 3.775),
    ]
    for p_idx, px0, px1, py in panes_3f:
        _add_sash_frame_y(
            f"Win3F_Main_Sash_{p_idx}",
            px0,
            px1,
            iz0_3,
            iz1_3,
            py,
            depth=0.024,
            stile_w=0.030,
            rail_h=0.030,
            mat=pal["alu_sash"],
            col=col,
        )
        add_box(
            f"Win3F_Main_Glass_{p_idx}",
            (px0 + 0.028, py - 0.001, iz0_3 + 0.028),
            (px1 - 0.028, py + 0.001, iz1_3 - 0.028),
            pal["glass_window"],
            col,
        )
    # R5 #16: 3F Main 4-Pane Interior Top Pelmet Headbox + Real 3D Half-Lowered Horizontal Venetian Blinds behind glass!
    add_box("Win3F_Main_InnerScreenRail", (C.WIN3F_MAIN_SCREEN_X - 0.010, 3.748, iz0_3), (C.WIN3F_MAIN_SCREEN_X + 0.010, 3.762, iz1_3), pal["alu_sash"], col)
    bm_bl3 = bmesh.new()
    # Continuous pale cream-white blind pelmet headbox tucked directly under top sash frame
    add_box_bm(bm_bl3, (ix0_3 + 0.005, 3.702, iz1_3 - 0.068), (ix1_3 - 0.005, 3.748, iz1_3 - 0.005), mat_index=0)
    # 4-pane staggered half-lowered horizontal Venetian blind slats (real 3D slatted depth catching subtle light!)
    pane_blind_drops = [
        (m1 + 0.02, ix1_3 - 0.02, 0.30),   # Pane 1 (East): upper 30% lowered
        (m2 + 0.02, m1 - 0.02, 0.34),      # Pane 2: upper 34% lowered
        (m3 + 0.02, m2 - 0.02, 0.32),      # Pane 3: upper 32% lowered
        (ix0_3 + 0.02, m3 - 0.02, 0.56),   # Pane 4 (West): half-lowered shading
    ]
    for bx_a, bx_b, drop_frac in pane_blind_drops:
        z_bot_bl = iz1_3 - 0.072 - (iz1_3 - iz0_3 - 0.08) * drop_frac
        z_cur = iz1_3 - 0.090
        while z_cur >= z_bot_bl:
            add_box_bm(bm_bl3, (bx_a, 3.712, z_cur - 0.005), (bx_b, 3.738, z_cur + 0.005), mat_index=0)
            z_cur -= 0.032
        # Weighted bottom rail bar + twin fine vertical lift cords
        add_box_bm(bm_bl3, (bx_a, 3.710, z_bot_bl - 0.014), (bx_b, 3.740, z_bot_bl + 0.002), mat_index=1)
        for cf in (0.24, 0.76):
            cx_c = bx_a + (bx_b - bx_a) * cf
            add_cyl_bm(bm_bl3, (cx_c, 3.725, z_bot_bl), (cx_c, 3.725, iz1_3 - 0.068), 0.0025, 0.0025, seg=6, mat_index=1)
    create_mesh_object("Win3F_Main_Blinds3D", bm_bl3, [pal["win2f_left_curtain"], pal["alu_sash"]], col)
    add_box("Win3F_Main_RightBlindShade", (ix0_3 + 0.005, 3.695, iz0_3 + 0.005), (m3 - 0.020, 3.704, iz0_3 + 0.320), pal["win3f_blind_shade"], col)
    add_box("Win3F_Main_Back", (ix0_3, C.Y_N_IN + 0.016, iz0_3), (ix1_3, C.Y_N_IN + 0.026, iz1_3), pal["win3f_back"], col)

    # Secondary 3F East windows (Dance East & President's Office)
    def _build_3f_side_win(prefix: str, sx0: float, sx1: float, n_panes: int) -> None:
        add_box(f"{prefix}_FrT", (sx0, y_out - 0.130, wz1 - fw3), (sx1, y_out + 0.010, wz1), pal["alu_sash"], col)
        add_box(f"{prefix}_FrB", (sx0, y_out - 0.130, wz0), (sx1, y_out + 0.010, wz0 + fw3), pal["alu_sash"], col)
        for pi in range(n_panes + 1):
            mx = sx0 + pi * ((sx1 - sx0) / n_panes)
            wh = 0.020 if pi in (0, n_panes) else 0.016
            add_box(f"{prefix}_M{pi}", (mx - wh, y_out - 0.110, wz0 + fw3), (mx + wh, y_out + 0.008, wz1 - fw3), pal["alu_sash"], col)
        add_box(f"{prefix}_Back", (sx0 + fw3, C.Y_N_IN + 0.016, wz0 + fw3), (sx1 - fw3, C.Y_N_IN + 0.026, wz1 - fw3), pal["win3f_back"], col)
        add_box(f"{prefix}_Glass", (sx0 + fw3, y_out - 0.040, wz0 + fw3), (sx1 - fw3, y_out - 0.038, wz1 - fw3), pal["glass_window"], col)

    _build_3f_side_win("Win3F_DanceE", C.WIN3F_DANCE_E_X0, C.WIN3F_DANCE_E_X1, 2)
    _build_3f_side_win("Win3F_Pres", C.WIN3F_PRES_X0, C.WIN3F_PRES_X1, 4)
