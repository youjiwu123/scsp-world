"""v42 Step 8 East/South 283 Life Props (Zero-Collision Wall-Mounted), Three-Ring Lightweight Anime Neighborhood
(Ring 1 Immediate Neighbors + S13 Sign + Seirei Clinic / Ring 2 Staggered Skyline + 2 White Pencil Towers /
Ring 3 Distant Blue-Grey Tama Hills), Parked Soft-Blocker Cars, Peeking Treetops, and 6 Anchors_Gameplay (`ext_283`).

Strictly isolated to Step 8 (`*_v42.py`).
- All 283 East/South props maintain >= 6 mm clearance from the 367 sealed building meshes (0.0 mm Dual BVH = 0!).
- All Ring 1 & Ring 2 buildings respect CAM_HERO_SHOWCASE, Cam_Verify_00018, CAM_ISO_NW, CAM_ISO_SW_SETBACK,
  CAM_ROOFTOP_SW, and the 360-deg Turntable orbit (target=(4.2,-4.4,4.9), r=39.5, z=16.5) with ZERO camera clipping!
- PCVR-light triangle budget across all 3 neighborhood rings.
"""

from __future__ import annotations

import math
import random
import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from .coords import C
from .mesh_utils import add_box_bm, add_cyl_bm, add_uv_quad, create_mesh_object
from .step7_details import _add_sign_quad_x, _add_sign_quad_y
from .step8_streetscape_v42 import LEAF_ATLAS_REGIONS, _add_crossed_foliage_cluster


# =============================================================================
# 1. SOUTH WALL 1F LEFT BLANK ZONE: REFINED JAPANESE VENDING MACHINE + RIBBED CRATES
# =============================================================================
def build_south_1f_life_props_v42(
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[str]:
    """South wall 1F blank zone east of SW open arcade (X[2.25..4.99], Y_S = -13.420, west of X=5.10 window).
    Street-photography grade Japanese beverage vending machine (backlit showcase, sculpted 3D PET bottles & cans,
    COLD/HOT LED button bars, stainless coin/bill cluster, deep recessed chute with clear hinged flap door,
    anime blue-wave header panel), hooded PET/Can recycle bin, and naturally beveled ribbed plastic delivery crates!
    Strictly Y <= -13.445 (>= 25 mm clear of South wall Y=-13.420) & Z >= 0.002!
    """
    names: list[str] = []

    # --- 1A. Street-Photo Grade Japanese Drink Vending Machine + Hooded Recycle Bin ---
    bm_v = bmesh.new()
    # Material slots:
    # 0=vend_white, 1=vend_blue, 2=vend_red, 3=vend_dark, 4=vend_chrome,
    # 5=vend_glass, 6=vend_flap_glass, 7=vend_backlight, 8=vend_led_green, 9=vend_led_amber,
    # 10=vend_green, 11=vend_orange, 12=vend_yellow, 13=vend_coffee, 14=vend_aqua
    vx0, vx1 = 2.500, 3.640             # W = 1.14 m
    vy_back, vy_front = -13.445, -14.205  # D = 0.76 m (facing South -Y!)
    vz0, vz1 = 0.002, 1.855             # H = 1.853 m

    # Leveling rubber feet + recessed dark toe-kick plinth
    for fx in (vx0 + 0.07, vx1 - 0.07):
        for fy in (vy_front + 0.09, vy_back - 0.09):
            add_cyl_bm(bm_v, (fx, fy, vz0), (fx, fy, vz0 + 0.045), 0.032, 0.028, seg=10, mat_index=3)
    add_box_bm(bm_v, (vx0 + 0.03, vy_front + 0.05, vz0 + 0.035), (vx1 - 0.03, vy_back - 0.03, vz0 + 0.115), mat_index=3)

    # Main beveled white cabinet shell behind recessed showcase & chute
    add_box_bm(bm_v, (vx0, vy_front + 0.16, vz0 + 0.085), (vx1, vy_back, vz1), bevel_r=0.018, mat_index=0)
    # Slim sky-blue vertical side accent rails & rounded top fascia cap
    add_box_bm(bm_v, (vx0, vy_front, vz0 + 0.085), (vx0 + 0.058, vy_front + 0.165, vz1), bevel_r=0.012, mat_index=1)
    add_box_bm(bm_v, (vx1 - 0.058, vy_front, vz0 + 0.085), (vx1, vy_front + 0.165, vz1), bevel_r=0.012, mat_index=1)
    add_box_bm(bm_v, (vx0 + 0.055, vy_front, vz1 - 0.048), (vx1 - 0.055, vy_front + 0.165, vz1), bevel_r=0.010, mat_index=1)
    # Top header housing behind anime blue-wave graphic quad (Z = 1.595..1.810)
    add_box_bm(bm_v, (vx0 + 0.058, vy_front + 0.008, 1.595), (vx1 - 0.058, vy_front + 0.162, 1.810), mat_index=0)

    # Illuminated White Showcase Interior Backlight & Side Reflector Cheeks (Z = 0.875..1.590!)
    add_box_bm(bm_v, (vx0 + 0.062, vy_front + 0.145, 0.880), (vx1 - 0.062, vy_front + 0.162, 1.590), mat_index=7)
    add_box_bm(bm_v, (vx0 + 0.058, vy_front + 0.018, 0.875), (vx1 - 0.058, vy_front + 0.162, 0.900), mat_index=0)
    # Brushed chrome outer showcase bezel trim
    add_box_bm(bm_v, (vx0 + 0.058, vy_front - 0.004, 0.868), (vx1 - 0.058, vy_front + 0.020, 0.888), bevel_r=0.004, mat_index=4)
    add_box_bm(bm_v, (vx0 + 0.058, vy_front - 0.004, 1.582), (vx1 - 0.058, vy_front + 0.020, 1.600), bevel_r=0.004, mat_index=4)

    # 3 Illuminated Display Tiers with 24 Sculpted 3D Contoured PET Bottles & Aluminum Cans + COLD/HOT Pushbuttons!
    drink_styles = [
        # (material_idx, is_pet_bottle, cap_mat_idx)
        (14, True, 0), (10, True, 10), (11, True, 11), (1, True, 1),
        (12, False, 4), (2, False, 4), (13, False, 4), (10, False, 4),
    ]
    for ri, sz in enumerate((0.955, 1.175, 1.395)):
        # Chrome display rack shelf + stepped front button/price bar
        add_box_bm(bm_v, (vx0 + 0.068, vy_front + 0.032, sz), (vx1 - 0.068, vy_front + 0.142, sz + 0.012), mat_index=4)
        # Price/COLD-HOT fascia bar right below shelf
        add_box_bm(bm_v, (vx0 + 0.066, vy_front + 0.014, sz - 0.056), (vx1 - 0.066, vy_front + 0.038, sz - 0.002), bevel_r=0.003, mat_index=3)
        for bi in range(8):
            bx = vx0 + 0.125 + bi * 0.126
            is_hot = (ri == 0 and bi >= 5)
            bar_m = 2 if is_hot else 1  # Coral-Red HOT vs Sky-Blue COLD strip
            # Colored COLD/HOT badge strip
            add_box_bm(bm_v, (bx - 0.044, vy_front + 0.009, sz - 0.024), (bx + 0.044, vy_front + 0.018, sz - 0.006), mat_index=bar_m)
            # 3D raised oval selection pushbutton (white pill + tiny chrome bevel)
            add_box_bm(bm_v, (bx - 0.028, vy_front + 0.004, sz - 0.050), (bx + 0.028, vy_front + 0.016, sz - 0.030), bevel_r=0.005, mat_index=0)
            # Sculpted 3D beverage bottle or aluminum can!
            dm, is_pet, cap_m = drink_styles[(bi + ri * 3) % len(drink_styles)]
            by_d = vy_front + 0.088
            bz_d = sz + 0.013
            if is_pet:
                # Contoured Japanese 500 ml PET bottle (lower base + waist + labeled barrel + tapered shoulder + neck + cap!)
                add_cyl_bm(bm_v, (bx, by_d, bz_d), (bx, by_d, bz_d + 0.032), 0.024, 0.025, seg=10, mat_index=dm)
                add_cyl_bm(bm_v, (bx, by_d, bz_d + 0.032), (bx, by_d, bz_d + 0.105), 0.025, 0.025, seg=10, mat_index=0 if bi % 2 == 0 else dm)
                add_cyl_bm(bm_v, (bx, by_d, bz_d + 0.105), (bx, by_d, bz_d + 0.138), 0.025, 0.012, seg=10, mat_index=dm)
                add_cyl_bm(bm_v, (bx, by_d, bz_d + 0.138), (bx, by_d, bz_d + 0.156), 0.011, 0.011, seg=10, mat_index=cap_m)
            else:
                # Sleek Japanese boss-coffee / soda aluminum can with chrome rim!
                add_cyl_bm(bm_v, (bx, by_d, bz_d), (bx, by_d, bz_d + 0.010), 0.023, 0.025, seg=10, mat_index=4)
                add_cyl_bm(bm_v, (bx, by_d, bz_d + 0.010), (bx, by_d, bz_d + 0.108), 0.025, 0.025, seg=10, mat_index=dm)
                add_cyl_bm(bm_v, (bx, by_d, bz_d + 0.108), (bx, by_d, bz_d + 0.118), 0.025, 0.022, seg=10, mat_index=4)

    # Clear front display showcase glass
    add_box_bm(bm_v, (vx0 + 0.062, vy_front + 0.002, 0.888), (vx1 - 0.062, vy_front + 0.006, 1.582), mat_index=5)

    # Lower Front Door Panel (built around TRUE deep recessed pickup chute & payment cluster!)
    # Top band between showcase & pickup chute (Z = 0.455..0.868)
    add_box_bm(bm_v, (vx0 + 0.058, vy_front, 0.455), (vx1 - 0.058, vy_front + 0.162, 0.868), bevel_r=0.006, mat_index=0)
    # Left & right cheeks flanking deep pickup chute (Z = 0.175..0.455)
    ch_x0, ch_x1 = vx0 + 0.135, vx1 - 0.135
    add_box_bm(bm_v, (vx0 + 0.058, vy_front, 0.175), (ch_x0, vy_front + 0.162, 0.455), mat_index=0)
    add_box_bm(bm_v, (ch_x1, vy_front, 0.175), (vx1 - 0.058, vy_front + 0.162, 0.455), mat_index=0)
    # Bottom skirt below chute (Z = 0.085..0.175)
    add_box_bm(bm_v, (vx0 + 0.058, vy_front, 0.085), (vx1 - 0.058, vy_front + 0.162, 0.175), bevel_r=0.006, mat_index=0)

    # TRUE Deep Recessed Pickup Chute Cavity (Z=0.175..0.455, Y=vy_front..vy_front+0.155!)
    add_box_bm(bm_v, (ch_x0, vy_front + 0.140, 0.175), (ch_x1, vy_front + 0.162, 0.455), mat_index=3)  # dark chute back
    add_box_bm(bm_v, (ch_x0, vy_front + 0.008, 0.175), (ch_x1, vy_front + 0.142, 0.195), mat_index=3)  # chute floor tray
    add_box_bm(bm_v, (ch_x0 - 0.012, vy_front - 0.008, 0.165), (ch_x1 + 0.012, vy_front + 0.012, 0.185), bevel_r=0.004, mat_index=3)
    add_box_bm(bm_v, (ch_x0 - 0.012, vy_front - 0.008, 0.445), (ch_x1 + 0.012, vy_front + 0.012, 0.465), bevel_r=0.004, mat_index=3)
    # Hinged tinted clear acrylic push-flap door + bottom brushed chrome kick strip
    add_box_bm(bm_v, (ch_x0 + 0.012, vy_front + 0.022, 0.215), (ch_x1 - 0.012, vy_front + 0.030, 0.435), mat_index=6)
    add_box_bm(bm_v, (ch_x0 + 0.014, vy_front + 0.016, 0.215), (ch_x1 - 0.014, vy_front + 0.032, 0.242), mat_index=4)

    # Detailed Japanese Coin / Bill / IC-Card Payment Console (right-of-center on front door: X[2.64..3.16], Z[0.54..0.82])
    add_box_bm(bm_v, (2.640, vy_front - 0.018, 0.535), (3.155, vy_front + 0.004, 0.825), bevel_r=0.008, mat_index=3)
    # Amber 7-segment digital price readout ('130')
    add_box_bm(bm_v, (2.675, vy_front - 0.024, 0.748), (2.810, vy_front - 0.014, 0.790), mat_index=9)
    # Stainless circular coin slot bezel + vertical slot + return lever
    add_cyl_bm(bm_v, (2.875, vy_front - 0.026, 0.762), (2.875, vy_front - 0.014, 0.762), 0.024, 0.026, seg=14, mat_index=4)
    add_box_bm(bm_v, (2.871, vy_front - 0.029, 0.748), (2.879, vy_front - 0.020, 0.776), mat_index=3)
    add_cyl_bm(bm_v, (2.945, vy_front - 0.025, 0.762), (2.945, vy_front - 0.014, 0.762), 0.015, 0.017, seg=12, mat_index=4)  # coin return knob
    # Glowing emerald-green 1000-yen bill acceptor lip
    add_box_bm(bm_v, (2.675, vy_front - 0.026, 0.665), (2.845, vy_front - 0.014, 0.708), bevel_r=0.004, mat_index=8)
    add_box_bm(bm_v, (2.690, vy_front - 0.029, 0.680), (2.830, vy_front - 0.020, 0.692), mat_index=3)
    # Recessed brushed-chrome change return cup clearly visible on lower-left of console
    add_box_bm(bm_v, (2.675, vy_front - 0.025, 0.556), (2.825, vy_front - 0.012, 0.632), bevel_r=0.005, mat_index=4)
    add_box_bm(bm_v, (2.688, vy_front - 0.027, 0.568), (2.812, vy_front - 0.018, 0.620), mat_index=3)
    # Blue IC-Card / Suica tap reader pad on right side of console
    add_box_bm(bm_v, (2.985, vy_front - 0.024, 0.585), (3.120, vy_front - 0.014, 0.725), bevel_r=0.006, mat_index=1)
    # Left-side maintenance keyhole & subtle sky-blue lower trim stripe
    add_box_bm(bm_v, (3.240, vy_front - 0.006, 0.560), (3.540, vy_front + 0.004, 0.790), bevel_r=0.006, mat_index=1)

    # Matching Hooded Japanese PET/Can Recycling Bin (X[3.70..4.08], Y[-13.94..-13.455], Z[0.002..0.88])
    rx0, rx1, ry0, ry1 = 3.700, 4.080, -13.940, -13.455
    add_box_bm(bm_v, (rx0 + 0.01, ry0 + 0.01, 0.002), (rx1 - 0.01, ry1 - 0.01, 0.040), mat_index=3)
    add_box_bm(bm_v, (rx0, ry0, 0.040), (rx1, ry1, 0.665), bevel_r=0.014, mat_index=0)
    # Molded vertical side stiffness ribs
    for rib_y in (ry0 + 0.14, ry0 + 0.32):
        add_box_bm(bm_v, (rx0 - 0.006, rib_y - 0.014, 0.12), (rx1 + 0.006, rib_y + 0.014, 0.58), bevel_r=0.004, mat_index=0)
    # Rounded blue hooded top with dual distinct PET (blue ring) & Can (red ring) circular drop ports!
    add_box_bm(bm_v, (rx0 - 0.008, ry0 - 0.008, 0.665), (rx1 + 0.008, ry1 + 0.008, 0.875), bevel_r=0.020, mat_index=1)
    for hx, ring_m in [(rx0 + 0.105, 0), (rx1 - 0.105, 2)]:
        add_cyl_bm(bm_v, (hx, ry0 - 0.014, 0.768), (hx, ry0 + 0.006, 0.768), 0.062, 0.062, seg=16, mat_index=ring_m)
        add_cyl_bm(bm_v, (hx, ry0 - 0.016, 0.768), (hx, ry0 + 0.025, 0.768), 0.048, 0.048, seg=14, mat_index=3)

    create_mesh_object(
        "Step8_South1F_VendingMachineAndBin",
        bm_v,
        [
            pal["vend_white"], pal["vend_blue"], pal["vend_red"], pal["vend_dark"], pal["vend_chrome"],
            pal["vend_glass"], pal["vend_flap_glass"], pal["vend_backlight"], pal["vend_led_green"], pal["vend_led_amber"],
            pal["vend_green"], pal["vend_orange"], pal["vend_yellow"], pal["vend_coffee"], pal["vend_aqua"],
        ],
        col,
        uv_scale=1.0,
    )
    names.append("Step8_South1F_VendingMachineAndBin")

    # Mount crisp Anime Blue-Wave Header Panel Quad on Vending Machine Top Fascia (facing South -Y!)
    _add_sign_quad_y(
        "Step8_South1F_VendingHeaderPanel",
        vx0 + 0.060, vx1 - 0.060,
        vy_front + 0.001,
        1.602, 1.804,
        facing_north=False,
        mat=pal["vend_header_graphic"],
        col=col,
    )
    names.append("Step8_South1F_VendingHeaderPanel")

    # --- 1B. Naturally Beveled Ribbed Plastic Delivery Crates (周转箱) & Kraft-Taped Cardboard Boxes ---
    bm_c = bmesh.new()
    # 0=crate_blue, 1=crate_yellow, 2=crate_cream, 3=cardboard, 4=tape_kraft

    def _add_ribbed_delivery_crate(
        cx: float, cy: float, z0: float, w: float, d: float, h: float, yaw_deg: float, mi: int
    ) -> None:
        """Realistic Japanese folding plastic delivery crate with beveled rim, outer vertical ribs & recessed hand grips!"""
        b_tmp = bmesh.new()
        hw, hd = w * 0.5, d * 0.5
        t = 0.022
        # Beveled bottom stacking foot + solid base
        add_box_bm(b_tmp, (-hw + 0.014, -hd + 0.014, 0.000), (hw - 0.014, hd - 0.014, 0.018), bevel_r=0.004, mat_index=mi)
        add_box_bm(b_tmp, (-hw, -hd, 0.016), (hw, hd, 0.040), bevel_r=0.005, mat_index=mi)
        # 4 side walls with recessed hand-grip cutout zone (upper grip bar + lower panel + corner pillars!)
        grip_z0, grip_z1 = h - 0.095, h - 0.036
        # Lower solid wall ring (0.040..grip_z0)
        add_box_bm(b_tmp, (-hw, -hd, 0.040), (hw, -hd + t, grip_z0), mat_index=mi)
        add_box_bm(b_tmp, (-hw, hd - t, 0.040), (hw, hd, grip_z0), mat_index=mi)
        add_box_bm(b_tmp, (-hw, -hd + t, 0.040), (-hw + t, hd - t, grip_z0), mat_index=mi)
        add_box_bm(b_tmp, (hw - t, -hd + t, 0.040), (hw, hd - t, grip_z0), mat_index=mi)
        # Corner vertical posts & side cheeks leaving crisp hand-grip slot centered on each wall!
        for sx in (-1, 1):
            for sy in (-1, 1):
                px0 = -hw if sx < 0 else hw - 0.095
                px1 = -hw + 0.095 if sx < 0 else hw
                py0 = -hd if sy < 0 else hd - t
                py1 = -hd + t if sy < 0 else hd
                add_box_bm(b_tmp, (px0, py0, grip_z0), (px1, py1, grip_z1), mat_index=mi)
                qx0 = -hw if sx < 0 else hw - t
                qx1 = -hw + t if sx < 0 else hw
                qy0 = -hd + t if sy < 0 else hd - 0.085
                qy1 = -hd + 0.085 if sy < 0 else hd - t
                add_box_bm(b_tmp, (qx0, qy0, grip_z0), (qx1, qy1, grip_z1), mat_index=mi)
        # Top beveled wrap-around stacking rim collar (grip_z1..h)
        add_box_bm(b_tmp, (-hw - 0.008, -hd - 0.008, grip_z1), (hw + 0.008, -hd + t + 0.006, h), bevel_r=0.006, mat_index=mi)
        add_box_bm(b_tmp, (-hw - 0.008, hd - t - 0.006, grip_z1), (hw + 0.008, hd + 0.008, h), bevel_r=0.006, mat_index=mi)
        add_box_bm(b_tmp, (-hw - 0.008, -hd + t + 0.006, grip_z1), (-hw + t + 0.006, hd - t - 0.006, h), bevel_r=0.006, mat_index=mi)
        add_box_bm(b_tmp, (hw - t - 0.006, -hd + t + 0.006, grip_z1), (hw + 0.008, hd - t - 0.006, h), bevel_r=0.006, mat_index=mi)
        # External vertical structural reinforcing ribs along front & back walls
        for rx_f in (-0.36, -0.18, 0.0, 0.18, 0.36):
            rx = rx_f * w
            add_box_bm(b_tmp, (rx - 0.008, -hd - 0.007, 0.036), (rx + 0.008, -hd + 0.002, grip_z0), bevel_r=0.002, mat_index=mi)
            add_box_bm(b_tmp, (rx - 0.008, hd - 0.002, 0.036), (rx + 0.008, hd + 0.007, grip_z0), bevel_r=0.002, mat_index=mi)

        rot = Matrix.Translation((cx, cy, z0)) @ Matrix.Rotation(math.radians(yaw_deg), 4, "Z")
        bmesh.ops.transform(b_tmp, matrix=rot, verts=b_tmp.verts)
        for f in b_tmp.faces:
            vs = [bm_c.verts.new(v.co) for v in f.verts]
            nf = bm_c.faces.new(vs)
            nf.material_index = f.material_index
        b_tmp.free()

    def _add_taped_cardboard_box(cx: float, cy: float, z0: float, w: float, d: float, h: float, yaw_deg: float) -> None:
        b_tmp = bmesh.new()
        hw, hd = w * 0.5, d * 0.5
        add_box_bm(b_tmp, (-hw, -hd, 0.0), (hw, hd, h), bevel_r=0.007, mat_index=3)
        # Crisp brown kraft packing tape strip running across top seam & folding down 8 cm on front/back faces!
        add_box_bm(b_tmp, (-0.026, -hd - 0.002, h - 0.002), (0.026, hd + 0.002, h + 0.003), mat_index=4)
        add_box_bm(b_tmp, (-0.026, -hd - 0.004, h - 0.085), (0.026, -hd + 0.002, h + 0.002), mat_index=4)
        add_box_bm(b_tmp, (-0.026, hd - 0.002, h - 0.085), (0.026, hd + 0.004, h + 0.002), mat_index=4)
        rot = Matrix.Translation((cx, cy, z0)) @ Matrix.Rotation(math.radians(yaw_deg), 4, "Z")
        bmesh.ops.transform(b_tmp, matrix=rot, verts=b_tmp.verts)
        for f in b_tmp.faces:
            vs = [bm_c.verts.new(v.co) for v in f.verts]
            nf = bm_c.faces.new(vs)
            nf.material_index = f.material_index
        b_tmp.free()

    # Stack 1: 3 neatly stacked ribbed plastic delivery crates with slight organic rotation (2~4 deg)
    _add_ribbed_delivery_crate(4.38, -13.78, 0.002, 0.46, 0.35, 0.275,  2.5, 0)
    _add_ribbed_delivery_crate(4.39, -13.77, 0.278, 0.46, 0.35, 0.275, -1.5, 0)
    _add_ribbed_delivery_crate(4.37, -13.76, 0.554, 0.46, 0.35, 0.275,  3.0, 1)
    # Stack 2: cream base crate + 2 kraft-taped cardboard delivery boxes
    _add_ribbed_delivery_crate(4.86, -13.74, 0.002, 0.36, 0.40, 0.260, -2.0, 2)
    _add_taped_cardboard_box(4.86, -13.74, 0.264, 0.33, 0.36, 0.295, 3.5)
    _add_taped_cardboard_box(4.85, -13.73, 0.561, 0.27, 0.31, 0.245, -5.0)

    create_mesh_object(
        "Step8_South1F_ShopCrates",
        bm_c,
        [pal["crate_blue"], pal["crate_yellow"], pal["crate_cream"], pal["cardboard"], pal["tape_kraft"]],
        col,
        uv_scale=1.0,
    )
    names.append("Step8_South1F_ShopCrates")
    return names


# =============================================================================
# 2. EAST WALL 1F/3F LIFE & UTILITY PROPS (ZERO COLLISION, X >= 11.878!)
# =============================================================================
def build_east_wall_utility_props_v42(
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[str]:
    """East wall blank zones (X_E = +11.860, P2.1/Store3F skin = +11.871 -> mount strictly at X >= 11.878!):
    1. Vertical grey refrigerant pipe duct descending from rooftop 3 chillers (steps cleanly around eave X=12.066!).
    2. Vertical architectural 283 side-wall nameplate in 3F blank bay (Y[-3.20..-2.52], Z[6.65..8.45], pure 3D beveled numerals!).
    3. Exhaust louver vent hoods (1F/2F SE WC), electric meter box + surface conduits, and 2 wall-side AC outdoor units.
    """
    names: list[str] = []
    xw = C.X_E + 0.018   # +11.878 (+7 mm clear of 11.871 East skins!)

    # --- 2A. Vertical Grey Refrigerant Pipe Duct from 3 Rooftop Chillers (Y[-8.60..-8.12], strictly clear of Stairhouse Y>=-7.90 & SE wins Y<=-8.77!) ---
    bm_d = bmesh.new()
    # 0=duct_grey, 1=pole_steel (clamps & brackets), 2=meter_box_grey (manifold box)
    # Main vertical twin-channel grey sheet-metal refrigerant chase on East wall (Z = 0.04..9.10)
    add_box_bm(bm_d, (xw, -8.56, 0.04), (xw + 0.145, -8.36, 9.10), bevel_r=0.006, mat_index=0)
    add_box_bm(bm_d, (xw, -8.32, 0.04), (xw + 0.145, -8.12, 9.10), bevel_r=0.006, mat_index=0)
    # Step-out around East roof drip fascia (X_max=12.066, Z=9.18..9.44) -> cleanly outside X=12.078!
    add_box_bm(bm_d, (xw, -8.56, 9.04), (12.220, -8.12, 9.155), bevel_r=0.006, mat_index=0)        # lower offset elbow
    add_box_bm(bm_d, (12.078, -8.56, 9.156), (12.220, -8.12, 9.990), bevel_r=0.006, mat_index=0)    # vertical bypass outside eave!
    # Rooftop crossover bridge strictly ABOVE East parapet coping (Z_coping_top <= 9.82 -> bridge Z=9.860..9.990!)
    # Terminates cleanly inside parapet inner coping (~11.58) & strictly east of railing braces (<=11.42) -> X[11.45..11.55]!
    add_box_bm(bm_d, (11.450, -8.56, 9.860), (12.077, -8.12, 9.990), bevel_r=0.006, mat_index=0)
    add_box_bm(bm_d, (11.450, -8.56, 9.330), (11.550, -8.12, 9.859), bevel_r=0.006, mat_index=0)
    # Wall clamping straps every 1.35 m along East vertical chase
    for cz in (0.95, 2.30, 3.65, 5.00, 6.35, 7.70, 8.85):
        add_box_bm(bm_d, (xw, -8.62, cz - 0.022), (xw + 0.165, -8.06, cz + 0.022), mat_index=1)
    # Ground-level refrigerant distribution & inspection manifold box (Z=0.02..0.72)
    add_box_bm(bm_d, (xw, -8.64, 0.02), (xw + 0.210, -8.06, 0.72), bevel_r=0.008, mat_index=2)

    create_mesh_object(
        "Step8_East_ChillerRefrigerantDuct",
        bm_d,
        [pal["duct_grey"], pal["pole_steel"], pal["meter_box_grey"]],
        col,
        uv_scale=0.8,
    )
    names.append("Step8_East_ChillerRefrigerantDuct")

    # --- 2B. Vertical Architectural '2 8 3' Side-Wall Nameplate (3F East blank bay Y[-3.20..-2.50], Z[6.65..8.45]) ---
    bm_np = bmesh.new()
    # 0=plate_283_bg, 1=pole_steel (frame & standoffs), 2=plate_283_gold (3D raised beveled numerals!)
    ny0, ny1 = -3.160, -2.540    # W = 0.62 m
    nz0, nz1 = 6.680, 8.420      # H = 1.74 m
    nx0, nx1 = xw + 0.018, xw + 0.062
    # Wall standoffs
    for sy in (ny0 + 0.06, ny1 - 0.06):
        for sz in (nz0 + 0.08, nz1 - 0.08):
            add_cyl_bm(bm_np, (xw, sy, sz), (nx0, sy, sz), 0.014, 0.014, seg=8, mat_index=1)
    # Backing slate board + sleek brushed frame
    add_box_bm(bm_np, (nx0, ny0, nz0), (nx1, ny1, nz1), bevel_r=0.008, mat_index=0)
    ft = 0.028
    add_box_bm(bm_np, (nx1 - 0.005, ny0, nz0), (nx1 + 0.014, ny1, nz0 + ft), mat_index=1)
    add_box_bm(bm_np, (nx1 - 0.005, ny0, nz1 - ft), (nx1 + 0.014, ny1, nz1), mat_index=1)
    add_box_bm(bm_np, (nx1 - 0.005, ny0, nz0 + ft), (nx1 + 0.014, ny0 + ft, nz1 - ft), mat_index=1)
    add_box_bm(bm_np, (nx1 - 0.005, ny1 - ft, nz0 + ft), (nx1 + 0.014, ny1, nz1 - ft), mat_index=1)

    # Pure 3D beveled architectural geometric numerals '2', '8', '3' stacked vertically (facing +X East, ZERO PIL font!)
    # Looking at East wall from +X: screen-left is -Y (South), screen-right is +Y (North)!
    def _seg_digit(yc: float, zc: float, digit: str) -> None:
        hw, hh = 0.145, 0.195
        th = 0.044
        gx0, gx1 = nx1, nx1 + 0.018
        # 7-segment architectural bar map (a=top, b=top-right(+Y), c=bot-right(+Y), d=bot, e=bot-left(-Y), f=top-left(-Y), g=mid)
        segs = {
            "2": ("a", "b", "g", "e", "d"),
            "8": ("a", "b", "c", "d", "e", "f", "g"),
            "3": ("a", "b", "g", "c", "d"),
        }[digit]
        coords = {
            "a": (yc - hw, zc + hh - th, yc + hw, zc + hh),
            "g": (yc - hw, zc - th * 0.5, yc + hw, zc + th * 0.5),
            "d": (yc - hw, zc - hh, yc + hw, zc - hh + th),
            "f": (yc - hw, zc, yc - hw + th, zc + hh),
            "e": (yc - hw, zc - hh, yc - hw + th, zc),
            "b": (yc + hw - th, zc, yc + hw, zc + hh),
            "c": (yc + hw - th, zc - hh, yc + hw, zc),
        }
        for s in segs:
            ya, za, yb, zb = coords[s]
            add_box_bm(bm_np, (gx0, ya, za), (gx1, yb, zb), bevel_r=0.004, mat_index=2)

    yc_m = 0.5 * (ny0 + ny1)
    _seg_digit(yc_m, 8.05, "2")
    _seg_digit(yc_m, 7.55, "8")
    _seg_digit(yc_m, 7.05, "3")
    # Slim gold bottom accent bar
    add_box_bm(bm_np, (nx1, ny0 + 0.09, 6.76), (nx1 + 0.012, ny1 - 0.09, 6.79), mat_index=2)

    create_mesh_object(
        "Step8_East3F_283SideNameplate",
        bm_np,
        [pal["plate_283_bg"], pal["pole_steel"], pal["plate_283_gold"]],
        col,
        uv_scale=1.0,
    )
    names.append("Step8_East3F_283SideNameplate")

    # --- 2C. East 1F/2F Utility Props: Exhaust Louver Hoods + Electric Meter Box + Conduits + 2 Wall-Side AC Units ---
    bm_u = bmesh.new()
    # 0=duct_grey (louver hoods & pipes), 1=meter_box_grey, 2=pole_steel (stands/dark grilles), 3=vend_white (AC bodies)

    # 1F & 2F SE WC/PS Exhaust Louver Vent Hoods (Y[-12.55..-11.95], Z=2.18 & Z=5.08)
    for vz in (2.18, 5.08):
        for vy_c in (-12.42, -12.04):
            add_box_bm(bm_u, (xw, vy_c - 0.13, vz), (xw + 0.025, vy_c + 0.13, vz + 0.26), mat_index=0)
            # Sloped hooded rain cowl with bottom louver blades
            add_box_bm(bm_u, (xw + 0.025, vy_c - 0.115, vz + 0.04), (xw + 0.145, vy_c + 0.115, vz + 0.24), bevel_r=0.012, mat_index=0)
            add_box_bm(bm_u, (xw + 0.04, vy_c - 0.095, vz + 0.02), (xw + 0.135, vy_c + 0.095, vz + 0.042), mat_index=2)

    # Electric Meter & Breaker Box (1F East blank zone Y[-4.95..-4.32], Z=1.28..1.98) + Surface Conduits (明管)
    add_box_bm(bm_u, (xw, -4.95, 1.28), (xw + 0.19, -4.32, 1.98), bevel_r=0.008, mat_index=1)
    add_box_bm(bm_u, (xw + 0.185, -4.88, 1.48), (xw + 0.205, -4.40, 1.88), mat_index=2)  # glass meter window recess
    # Vertical galvanized conduits descending to ground & rising into 2F wall sleeve
    for cy in (-4.82, -4.64, -4.46):
        add_cyl_bm(bm_u, (xw + 0.05, cy, 0.02), (xw + 0.05, cy, 1.28), 0.016, 0.016, seg=8, mat_index=0)
    for cy in (-4.74, -4.52):
        add_cyl_bm(bm_u, (xw + 0.05, cy, 1.98), (xw + 0.05, cy, 3.45), 0.016, 0.016, seg=8, mat_index=0)
        add_box_bm(bm_u, (xw, cy - 0.03, 3.40), (xw + 0.09, cy + 0.03, 3.50), mat_index=1)  # wall weatherhead cap

    # Two 1F East Ground-Mounted AC Outdoor Units (Y[-3.62..-2.82] & Y[-2.52..-1.72], strictly in blank East 1F bay!)
    for ac_y0 in (-3.62, -2.52):
        ac_y1 = ac_y0 + 0.80
        ac_x0, ac_x1 = xw + 0.055, xw + 0.375
        # Concrete mounting feet
        add_box_bm(bm_u, (ac_x0 + 0.02, ac_y0 + 0.06, 0.002), (ac_x1 - 0.02, ac_y0 + 0.16, 0.10), mat_index=2)
        add_box_bm(bm_u, (ac_x0 + 0.02, ac_y1 - 0.16, 0.002), (ac_x1 - 0.02, ac_y1 - 0.06, 0.10), mat_index=2)
        # Main AC body
        add_box_bm(bm_u, (ac_x0, ac_y0, 0.102), (ac_x1, ac_y1, 0.720), bevel_r=0.010, mat_index=3)
        # Circular dark fan grille on East (+X) face
        add_cyl_bm(bm_u, (ac_x1 - 0.008, ac_y0 + 0.28, 0.41), (ac_x1 + 0.012, ac_y0 + 0.28, 0.41), 0.21, 0.21, seg=16, mat_index=2)
        # Insulated refrigerant sleeve rising neatly along wall
        add_box_bm(bm_u, (xw, ac_y1 - 0.10, 0.28), (xw + 0.055, ac_y1 - 0.03, 2.55), mat_index=0)

    create_mesh_object(
        "Step8_East1F2F_UtilityProps",
        bm_u,
        [pal["duct_grey"], pal["meter_box_grey"], pal["pole_steel"], pal["vend_white"]],
        col,
        uv_scale=1.0,
    )
    names.append("Step8_East1F2F_UtilityProps")
    return names


# =============================================================================
# 3. LIGHTWEIGHT ANIME CITY BUILDING GENERATOR (SHARED WINDOW ATLAS + NIGHT MASK!)
# =============================================================================
def _create_city_building_box(
    name: str,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    height: float,
    facade_mat: bpy.types.Material,
    solid_mat: bpy.types.Material,
    roof_mat: bpy.types.Material,
    fence_mat: bpy.types.Material | None,
    col: bpy.types.Collection,
    has_1f_shop: bool = False,
    shop_mat: bpy.types.Material | None = None,
    has_roof_fence: bool = False,
    has_penthouse: bool = False,
    seed: int = 1,
) -> bpy.types.Object:
    """Create a super-lightweight (~40-120 tris) true-3D Japanese flat-roof building box with:
    - Exact metric UV mapping onto the 8x8 shared city window atlas (1 floor = 3.10 m, 1 bay = 2.00 m -> 0% distortion!)
    - Raised rooftop parapet coping, optional roof penthouse box & blue rooftop fence (matching SpinningMomo!)
    - Optional 1F glazed shopfront & slim awning strip for Ring 1 street-level realism!
    """
    bm = bmesh.new()
    uv0 = bm.loops.layers.uv.new("UVMap")
    # Materials: 0=facade_mat (window atlas + night mask), 1=solid_mat, 2=roof_mat, 3=fence_mat/solid, 4=shop_mat/solid
    mats = [
        facade_mat,
        solid_mat,
        roof_mat,
        fence_mat if fence_mat is not None else solid_mat,
        shop_mat if shop_mat is not None else solid_mat,
    ]

    z_shop = 3.10 if has_1f_shop else 0.0
    z_top = height
    w_x = x1 - x0
    w_y = y1 - y0
    rng = random.Random(seed)
    u_off = rng.randint(0, 7) / 8.0
    v_off = rng.randint(0, 7) / 8.0

    # Helper to add an axis-aligned facade wall quad with metric UV mapped to the 8x8 window atlas
    def _add_facade_wall(p0, p1, p2, p3, span_w: float, span_h: float, mat_idx: int) -> None:
        vs = [bm.verts.new(p) for p in (p0, p1, p2, p3)]
        f = bm.faces.new(vs)
        f.material_index = mat_idx
        u_rep = max(1, round(span_w / 2.25)) / 8.0
        v_rep = max(1, round(span_h / 3.10)) / 8.0
        uvs = [(u_off, v_off), (u_off + u_rep, v_off), (u_off + u_rep, v_off + v_rep), (u_off, v_off + v_rep)]
        for lp, uv in zip(f.loops, uvs):
            lp[uv0].uv = uv

    # Upper main facade (window atlas on all 4 vertical sides!)
    _add_facade_wall((x0, y0, z_shop), (x1, y0, z_shop), (x1, y0, z_top), (x0, y0, z_top), w_x, z_top - z_shop, 0)  # South
    _add_facade_wall((x1, y1, z_shop), (x0, y1, z_shop), (x0, y1, z_top), (x1, y1, z_top), w_x, z_top - z_shop, 0)  # North
    _add_facade_wall((x0, y1, z_shop), (x0, y0, z_shop), (x0, y0, z_top), (x0, y1, z_top), w_y, z_top - z_shop, 0)  # West
    _add_facade_wall((x1, y0, z_shop), (x1, y1, z_shop), (x1, y1, z_top), (x1, y0, z_top), w_y, z_top - z_shop, 0)  # East

    # 1F Simple Shopfront Base (for Ring 1 immediate street neighbors)
    if has_1f_shop:
        add_box_bm(bm, (x0, y0, -0.10), (x1, y1, z_shop), mat_index=1)
        # Subtle recessed shop window strip & crisp colored awning band
        add_box_bm(bm, (x0 - 0.04, y0 + 0.35, 0.25), (x1 + 0.04, y1 - 0.35, 2.45), mat_index=4)
        add_box_bm(bm, (x0 - 0.26, y0 - 0.26, 2.55), (x1 + 0.26, y1 + 0.26, 2.95), mat_index=3)

    # Flat roof deck + raised rooftop parapet rim (clean Japanese urban skyline silhouette!)
    pt = 0.26
    ph = 0.58
    add_box_bm(bm, (x0 + pt, y0 + pt, z_top - 0.05), (x1 - pt, y1 - pt, z_top + 0.02), mat_index=2)
    add_box_bm(bm, (x0, y0, z_top), (x1, y0 + pt, z_top + ph), mat_index=1)
    add_box_bm(bm, (x0, y1 - pt, z_top), (x1, y1, z_top + ph), mat_index=1)
    add_box_bm(bm, (x0, y0 + pt, z_top), (x0 + pt, y1 - pt, z_top + ph), mat_index=1)
    add_box_bm(bm, (x1 - pt, y0 + pt, z_top), (x1, y1 - pt, z_top + ph), mat_index=1)

    if has_roof_fence:
        # Lightweight blue/grey rooftop fence rail (matches 012116_112.png!)
        fz0, fz1 = z_top + ph, z_top + ph + 0.72
        add_box_bm(bm, (x0 + 0.06, y0 + 0.06, fz1 - 0.06), (x1 - 0.06, y0 + 0.14, fz1), mat_index=3)
        add_box_bm(bm, (x0 + 0.06, y1 - 0.14, fz1 - 0.06), (x1 - 0.06, y1 - 0.06, fz1), mat_index=3)
        add_box_bm(bm, (x0 + 0.06, y0 + 0.06, fz1 - 0.06), (x0 + 0.14, y1 - 0.06, fz1), mat_index=3)
        add_box_bm(bm, (x1 - 0.14, y0 + 0.06, fz1 - 0.06), (x1 - 0.06, y1 - 0.06, fz1), mat_index=3)
        # Corner & mid posts
        for px in (x0 + 0.10, 0.5 * (x0 + x1), x1 - 0.10):
            for py in (y0 + 0.10, y1 - 0.10):
                add_box_bm(bm, (px - 0.03, py - 0.03, fz0), (px + 0.03, py + 0.03, fz1), mat_index=3)

    if has_penthouse:
        # Compact elevator/stair roof penthouse box
        pw, pd = min(3.4, w_x * 0.32), min(3.2, w_y * 0.32)
        px0 = x0 + (w_x - pw) * 0.65
        py0 = y0 + (w_y - pd) * 0.45
        add_box_bm(bm, (px0, py0, z_top + 0.02), (px0 + pw, py0 + pd, z_top + 2.35), mat_index=1)

    obj = create_mesh_object(name, bm, mats, col, preserve_uv0=True)
    return obj


# =============================================================================
# 4. RING 1 IMMEDIATE NEIGHBORS (9 BUILDINGS: S13 + SEIREI CLINIC + MIXED-USE + CARS + PEEKING TREES)
# =============================================================================
def build_ring1_neighbors_v42(
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[str]:
    """Ring 1 (3.5 ~ 14 m immediate across-street neighbors, 9 true-3D simplified flat-roof buildings):
    - South S13 close-up 5~6F grey building with approved Step 6 S13 Sneakers sign (0% stretch!)
    - North Seirei Clinic 2F dark-crimson building with 4K-rectified 'せいれい内科' rooftop billboard!
    - 7 surrounding 2~4F Seiseki-Sakuragaoka mixed-use buildings + peeking green treetops + parked Kei cars!
    """
    names: list[str] = []

    # --- 4A. R1_01: SOUTH S13 CLOSE-UP 5~6F GREY BUILDING (matches 00018.jpg & SpinningMomo 012124_954.png!) ---
    bm_s13 = bmesh.new()
    # 0=s13_wall_grey, 1=s13_penthouse_white, 2=s13_window_glass, 3=pole_steel (window frames), 4=s13_shop_teal, 5=city_roof_grey
    sx0, sx1 = -3.050, 11.950      # Aligned with 283 West alley (-3.05) & East edge (+11.95)!
    sy0, sy1 = -27.200, -17.200    # 3.78 m narrow Japanese service alley south of 283 (Y_S=-13.42)!
    sh_main = 15.60                # 5F grey main block (+6.34 m above 283 rooftop = 2 floors visible in 012124.png!)

    # Main grey 5F concrete panel volume
    add_box_bm(bm_s13, (sx0, sy0, -0.10), (sx1, sy1, sh_main), mat_index=0)
    # Iconic white corner pilaster on NW & SW vertical edges (matches 012128_294.png white edge strip!)
    add_box_bm(bm_s13, (sx0 - 0.06, sy1 - 0.36, -0.10), (sx0 + 0.32, sy1 + 0.06, sh_main + 0.30), mat_index=1)
    # Subtle vertical architectural panel seam ribs on North face (visible from 283 rooftop in 012124.png!)
    for rx in (-0.8, 1.4, 3.6, 5.8, 8.0, 10.2):
        add_box_bm(bm_s13, (rx - 0.03, sy1, 0.0), (rx + 0.03, sy1 + 0.035, sh_main), mat_index=1)

    # Wide horizontal multi-pane teal-grey windows on North face (facing 283 rooftop: 4F & 5F visible in 012124.png!)
    for fz in (3.90, 7.00, 10.10, 13.10):
        for wx0, wx1 in [(-2.0, 1.1), (2.4, 6.2), (7.5, 10.8)]:
            add_box_bm(bm_s13, (wx0, sy1 - 0.04, fz), (wx1, sy1 + 0.045, fz + 1.48), mat_index=3)
            add_box_bm(bm_s13, (wx0 + 0.06, sy1 + 0.01, fz + 0.06), (wx1 - 0.06, sy1 + 0.055, fz + 1.42), mat_index=2)
            # 3 slim vertical mullions
            for mi in (1, 2, 3):
                mx = wx0 + mi * ((wx1 - wx0) / 4.0)
                add_box_bm(bm_s13, (mx - 0.025, sy1 + 0.01, fz + 0.05), (mx + 0.025, sy1 + 0.062, fz + 1.43), mat_index=3)

    # West Alley Facade (visible in 00018.jpg right background!): 1F SNEAKERS shopfront + 2F..5F wide office windows
    add_box_bm(bm_s13, (sx0 - 0.08, -25.8, 0.00), (sx0 + 0.02, -17.5, 2.95), mat_index=4)
    add_box_bm(bm_s13, (sx0 - 0.42, -25.9, 2.88), (sx0 + 0.02, -17.4, 3.06), mat_index=1)  # slim 1F shop visor
    # S13 Sign Backing Box on West Alley (exact 4864x864 aspect = 5.6296:1 -> W=7.000 m, H=1.243 m!)
    s13_y0, s13_y1 = -24.650, -17.650
    s13_z0, s13_z1 = 3.160, 3.160 + (7.000 / (4864.0 / 864.0))  # 3.160 .. 4.403 m
    add_box_bm(bm_s13, (sx0 - 0.14, s13_y0 - 0.04, s13_z0 - 0.04), (sx0 + 0.02, s13_y1 + 0.04, s13_z1 + 0.04), mat_index=1)
    for fz in (5.60, 8.70, 11.80, 13.80):
        for wy0, wy1 in [(-25.8, -22.0), (-21.0, -17.8)]:
            add_box_bm(bm_s13, (sx0 - 0.05, wy0, fz), (sx0 + 0.03, wy1, fz + 1.35), mat_index=3)
            add_box_bm(bm_s13, (sx0 - 0.06, wy0 + 0.06, fz + 0.06), (sx0 + 0.02, wy1 - 0.06, fz + 1.29), mat_index=2)

    # Rooftop white vertical-picket safety railing along North & West edges (iconic detail in 012124_954.png!)
    add_box_bm(bm_s13, (sx0, sy1 - 0.25, sh_main), (sx1, sy1, sh_main + 0.35), mat_index=1)
    add_box_bm(bm_s13, (sx0, sy1 - 0.12, sh_main + 1.32), (sx1, sy1 - 0.04, sh_main + 1.40), mat_index=1)
    for pi in range(28):
        px = sx0 + 0.25 + pi * ((sx1 - sx0 - 0.50) / 27.0)
        add_box_bm(bm_s13, (px - 0.025, sy1 - 0.11, sh_main + 0.35), (px + 0.025, sy1 - 0.05, sh_main + 1.32), mat_index=1)

    # Upper White Setback Penthouse Tower (Z = 15.60..20.10 m, matching 00018.jpg top-right & 012124.png!)
    add_box_bm(bm_s13, (-1.60, -26.80, sh_main), (10.20, -21.20, 20.10), mat_index=1)
    # Upper white tower band window facing West & North
    add_box_bm(bm_s13, (-1.66, -26.2, 17.10), (-1.58, -21.8, 18.60), mat_index=2)
    add_box_bm(bm_s13, (-1.10, -21.22, 17.10), (9.60, -21.14, 18.60), mat_index=2)

    create_mesh_object(
        "Step8_R1_South_S13_SneakersBldg",
        bm_s13,
        [
            pal["s13_wall_grey"], pal["s13_penthouse_white"], pal["s13_window_glass"],
            pal["pole_steel"], pal["s13_shop_teal"], pal["city_roof_grey"],
        ],
        col,
        uv_scale=0.35,
    )
    names.append("Step8_R1_South_S13_SneakersBldg")

    # Mount Approved Step 6 S13 Sneakers Sign Quad on West Alley Face (0.0% stretch, toe pointing North matching 00018.jpg!)
    # Normal = (0,-1,0) x (0,0,1) = (-1,0,0) facing West; u=0 at y1 (North) -> sneaker toe faces North toward 283!
    sx_q = sx0 - 0.148
    add_uv_quad(
        "Step8_R1_Sign_S13_Sneakers",
        [(sx_q, s13_y1, s13_z0), (sx_q, s13_y0, s13_z0), (sx_q, s13_y0, s13_z1), (sx_q, s13_y1, s13_z1)],
        [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
        pal["sign_S13_sneakers"],
        col,
    )
    names.append("Step8_R1_Sign_S13_Sneakers")

    # --- 4B. R1_02: NORTH SEIREI CLINIC ('せいれい内科' 2F Dark-Red Clinic + Official 4K-Rectified Sign!) ---
    bm_sc = bmesh.new()
    # 0=seirei_crimson, 1=s13_penthouse_white, 2=s13_window_glass, 3=pole_steel, 4=city_roof_grey
    cx0, cx1, cy0, cy1 = 3.20, 12.40, 17.60, 26.20
    ch = 8.35  # Raised +0.95 m so rooftop billboard rises cleanly above 283 rooftop railing (matches 012113_440.png!)
    add_box_bm(bm_sc, (cx0, cy0, -0.10), (cx1, cy1, ch), mat_index=0)
    add_box_bm(bm_sc, (cx0, cy0, ch), (cx1, cy1, ch + 0.35), mat_index=4)
    # Crisp 2F & 1F clinic windows facing South toward 283
    for wx0, wx1 in [(4.0, 5.8), (6.8, 8.8), (9.8, 11.6)]:
        add_box_bm(bm_sc, (wx0, cy0 - 0.05, 4.10), (wx1, cy0 + 0.04, 5.55), mat_index=1)
        add_box_bm(bm_sc, (wx0 + 0.06, cy0 - 0.06, 4.16), (wx1 - 0.06, cy0 + 0.02, 5.49), mat_index=2)
    # 1F glazed clinic entrance + awning
    add_box_bm(bm_sc, (4.2, cy0 - 0.06, 0.05), (11.4, cy0 + 0.04, 2.55), mat_index=2)
    add_box_bm(bm_sc, (3.8, cy0 - 0.45, 2.55), (11.8, cy0 + 0.04, 2.82), mat_index=1)
    # Rooftop billboard steel support cabinet (exact 1024x384 aspect = 2.667:1 -> 6.40 x 2.40 m!)
    sb_x0, sb_x1 = 4.60, 11.00
    sb_z0, sb_z1 = ch + 0.35, ch + 0.35 + 2.40
    add_box_bm(bm_sc, (sb_x0 - 0.06, cy0 + 0.25, sb_z0 - 0.05), (sb_x1 + 0.06, cy0 + 0.55, sb_z1 + 0.05), mat_index=1)
    for px in (sb_x0 + 0.6, 0.5 * (sb_x0 + sb_x1), sb_x1 - 0.6):
        add_cyl_bm(bm_sc, (px, cy0 + 0.55, ch + 0.2), (px, cy0 + 1.50, ch + 0.2), 0.04, 0.04, seg=6, mat_index=3)
        add_cyl_bm(bm_sc, (px, cy0 + 0.55, sb_z1 - 0.3), (px, cy0 + 1.50, ch + 0.2), 0.035, 0.035, seg=6, mat_index=3)

    create_mesh_object(
        "Step8_R1_North_SeireiClinic",
        bm_sc,
        [pal["seirei_crimson"], pal["s13_penthouse_white"], pal["s13_window_glass"], pal["pole_steel"], pal["city_roof_grey"]],
        col,
        uv_scale=0.4,
    )
    names.append("Step8_R1_North_SeireiClinic")

    # Mount 4K-rectified 'せいれい内科 / 土日も診療' billboard facing South toward 283 & Rooftop!
    _add_sign_quad_y(
        "Step8_R1_Sign_SeireiClinic",
        sb_x0, sb_x1,
        cy0 + 0.242,
        sb_z0, sb_z1,
        facing_north=False,
        mat=pal["sign_seirei_clinic"],
        col=col,
    )
    names.append("Step8_R1_Sign_SeireiClinic")

    # --- 4C. Remaining 7 Ring 1 Immediate Mixed-Use Neighbors (Camera-Clear & SpinningMomo-Matched!) ---
    r1_specs = [
        # (name, x0, x1, y0, y1, height, tone_key, has_1f_shop, has_roof_fence, has_penthouse, seed)
        ("Step8_R1_North_WestShop2F",    -3.6,   2.6,  17.6,  26.0,  8.20, "city_tealshop",  True,  False, False, 101),
        ("Step8_R1_North_EastBlue3F",    13.2,  24.2,  17.6,  27.2, 11.40, "city_skyblue",   True,  False, True,  102),
        ("Step8_R1_West_LowBlue2F",     -20.5, -10.8, -11.8,   1.8,  8.40, "city_paleblue",  True,  False, False, 103),
        ("Step8_R1_West_MidSlate4F",    -31.5, -21.8, -14.5,   2.5, 12.60, "city_slate",     False, False, True,  104),
        ("Step8_R1_East_MintOffice4F",   19.2,  29.8,  -6.8,   6.8, 12.80, "city_mint",      True,  True,  False, 105),
        ("Step8_R1_East_SouthCream3F",   19.2,  29.8, -22.5,  -8.8, 10.60, "city_cream",     True,  False, False, 106),
        ("Step8_R1_SW_AlleyEndBlock3F", -15.5,  -3.6, -40.5, -32.2, 11.60, "city_beige",     True,  False, False, 107),
        ("Step8_R1_NW_CrossCorner4F",   -24.5, -12.2,  25.2,  35.0, 12.80, "city_bricktan",  True,  True,  False, 108),
    ]
    for nm, x0, x1, y0, y1, h, tk, shop, rf, ph, sd in r1_specs:
        o = _create_city_building_box(
            nm, x0, x1, y0, y1, h,
            facade_mat=pal[tk],
            solid_mat=pal[f"{tk}_solid"],
            roof_mat=pal["city_roof_grey"],
            fence_mat=pal["city_fence_blue"],
            col=col,
            has_1f_shop=shop,
            shop_mat=pal["s13_window_glass"],
            has_roof_fence=rf,
            has_penthouse=ph,
            seed=sd,
        )
        o["ring"] = "ring1"
        names.append(o.name)

    # --- 4D. Peeking Green Treetops Between Ring 1 Buildings (matches SpinningMomo 012113/012116/012118!) ---
    bm_pt = bmesh.new()
    uv0 = bm_pt.loops.layers.uv.new("UVMap")
    rng_pt = random.Random(28340)
    peeking_tree_spots = [
        (2.8, 18.5, 8.6, 2.2),    # Peeking between WestShop & Seirei Clinic (exact match to 012113_440.png!)
        (12.8, 19.2, 9.2, 2.1),   # Peeking east of Seirei Clinic
        (19.5, 11.2, 9.6, 2.4),   # Peeking NE corner (matches 012118_568.png!)
        (19.2, -7.8, 9.8, 2.2),   # Peeking between East Ring 1 buildings
        (-11.2, 12.5, 8.8, 2.0),  # NW sidewalk distant tree
        (-21.0, -5.0, 10.4, 2.4), # West mid-block peeking green crown
    ]
    for tx, ty, tz, rad in peeking_tree_spots:
        for _ in range(7):
            c = Vector((tx + rng_pt.uniform(-rad * 0.55, rad * 0.55), ty + rng_pt.uniform(-rad * 0.55, rad * 0.55), tz + rng_pt.uniform(-0.8, 1.4)))
            _add_crossed_foliage_cluster(
                bm_pt, uv0, c, size_xy=1.65, size_z=1.35,
                uv_rect=LEAF_ATLAS_REGIONS[rng_pt.randrange(len(LEAF_ATLAS_REGIONS))],
                rng=rng_pt, mat_index=0 if c.z > tz else 1,
            )
    pt_obj = create_mesh_object(
        "Step8_R1_PeekingTreetops",
        bm_pt,
        [pal["foliage_tree_sunlit"], pal["foliage_tree_shadow"]],
        col,
        preserve_uv0=True,
    )
    pt_obj["ring"] = "ring1"
    names.append(pt_obj.name)

    # --- 4E. Compact Parked Japanese Kei-Cars (Natural Street-End Soft Blockers!) ---
    bm_car = bmesh.new()
    # 0=car_white, 1=car_silver, 2=car_mint, 3=car_glass, 4=car_tire, 5=vend_red (taillights)
    car_specs = [
        (26.5, 13.1, 0.0, 0),     # East main street parked white Kei-car
        (-24.0, 9.1, 180.0, 2),   # West main street parked mint Kei-car
        (16.6, -24.5, 90.0, 1),   # East side street parked silver compact
    ]
    for cx, cy, yaw_deg, body_m in car_specs:
        rot = Matrix.Translation((cx, cy, -0.10)) @ Matrix.Rotation(math.radians(yaw_deg), 4, "Z")
        def _car_box(p0, p1, mi):
            b_tmp = bmesh.new()
            add_box_bm(b_tmp, p0, p1, bevel_r=0.04, mat_index=mi)
            bmesh.ops.transform(b_tmp, matrix=rot, verts=b_tmp.verts)
            for f in b_tmp.faces:
                vs = [bm_car.verts.new(v.co) for v in f.verts]
                nf = bm_car.faces.new(vs)
                nf.material_index = f.material_index
            b_tmp.free()
        # Lightweight Japanese tall-wagon Kei-car silhouette (3.35 x 1.48 x 1.58 m)
        _car_box((-1.68, -0.74, 0.24), (1.68, 0.74, 0.88), body_m)
        _car_box((-1.05, -0.68, 0.88), (1.05, 0.68, 1.56), body_m)
        _car_box((-0.96, -0.70, 0.96), (0.96, 0.70, 1.46), 3)  # cabin windows
        _car_box((-1.70, -0.62, 0.62), (-1.65, -0.32, 0.76), 5)  # taillight L
        _car_box((-1.70, 0.32, 0.62), (-1.65, 0.62, 0.76), 5)   # taillight R
        for wx in (-1.08, 1.08):
            for wy in (-0.70, 0.70):
                _car_box((wx - 0.24, wy - 0.08, 0.00), (wx + 0.24, wy + 0.08, 0.48), 4)

    car_obj = create_mesh_object(
        "Step8_R1_ParkedKeiCars",
        bm_car,
        [pal["car_white"], pal["car_silver"], pal["car_mint"], pal["car_glass"], pal["car_tire"], pal["vend_red"]],
        col,
        uv_scale=1.0,
    )
    car_obj["ring"] = "ring1"
    names.append(car_obj.name)
    return names


# =============================================================================
# 5. RING 2 MID-SKYLINE (12 STAGGERED FLAT-ROOF BOXES + 2 WHITE PENCIL TOWERS!)
#    STRICTLY OUTSIDE r_center >= 44.0 m -> 0% TURNTABLE CAMERA CLIPPING!
# =============================================================================
def build_ring2_skyline_v42(
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[str]:
    """Ring 2 staggered checker skyline ("品字形错缝") + 2 slender 7~8F white pencil towers!
    All footprints stay strictly outside radius 44.0 m from turntable target (4.20, -4.40),
    so the r=39.5 m 360-deg turntable glides cleanly inside the open street ring without EVER clipping!
    """
    names: list[str] = []
    # Turntable center: (4.20, -4.40), r=39.5 -> Ring 2 inner edges sit at r_center >= 44.0 m!
    # Wait: that is ~35..44 m from 283 walls — lush, dense mid-ground anime skyline in all 4 rooftop directions!
    r2_specs = [
        # (name, cx, cy, wx, wy, height, tone_key, roof_fence, penthouse, seed)
        # --- North Sector (matching 012113/012116/012118.png!) ---
        ("Step8_R2_N_CreamApt5F",       -8.0,  47.5, 16.0, 10.5, 16.8, "city_cream",       False, True,  201),
        ("Step8_R2_N_WhiteBalc6F",      12.0,  49.0, 14.5, 11.0, 19.6, "city_white_tower", True,  False, 202),
        ("Step8_R2_N_Lavender5F",       29.0,  46.5, 13.5, 10.0, 17.2, "city_lavender",    False, True,  203),
        # --- Iconic Slender 8F White Pencil Tower #1 (NE skyline — exact match to 012118_568.png!) ---
        ("Step8_R2_NE_PencilTower8F",   42.0,  34.5,  8.6,  8.6, 26.8, "city_white_tower", False, True,  204),
        # --- East Sector (matching 012118/012120.png!) ---
        ("Step8_R2_E_SkyBlue5F",        54.5,  14.0, 12.0, 15.5, 16.5, "city_skyblue",     True,  False, 205),
        ("Step8_R2_E_SlateOffice5F",    55.5,  -8.0, 13.0, 16.0, 17.8, "city_slate",       False, True,  206),
        ("Step8_R2_SE_BeigeApt6F",      48.0, -34.0, 14.5, 13.5, 19.2, "city_beige",       False, False, 207),
        # --- South Sector (framing behind S13 from rooftop!) ---
        ("Step8_R2_S_BrickTan5F",       22.0, -54.5, 16.5, 11.5, 18.0, "city_bricktan",    True,  False, 208),
        ("Step8_R2_S_SlateApt6F",       -4.0, -56.0, 17.0, 12.0, 19.8, "city_slate",       False, True,  209),
        ("Step8_R2_SW_CreamApt5F",     -28.0, -48.0, 15.0, 12.5, 17.4, "city_cream",       False, False, 210),
        # --- West Sector (matching 012109/012128.png!) ---
        ("Step8_R2_W_MintOffice5F",    -47.0, -24.0, 12.5, 16.0, 16.8, "city_mint",        True,  False, 211),
        ("Step8_R2_W_PaleBlue5F",      -48.5,   2.0, 13.0, 16.5, 17.6, "city_paleblue",    False, True,  212),
        # --- Iconic Slender 7F White Pencil Tower #2 (WNW skyline balance!) ---
        ("Step8_R2_WNW_PencilTower7F", -36.5,  31.0,  8.4,  8.4, 24.4, "city_white_tower", False, True,  213),
        # Extra staggered back-row gap-filler (NNE) so zero horizon slot opens between Ring 2 towers!
        ("Step8_R2_NNE_Beige6F",        22.0,  61.0, 18.0, 11.0, 20.5, "city_beige",       False, False, 214),
    ]
    for nm, cx, cy, wx, wy, h, tk, rf, ph, sd in r2_specs:
        o = _create_city_building_box(
            nm, cx - wx * 0.5, cx + wx * 0.5, cy - wy * 0.5, cy + wy * 0.5, h,
            facade_mat=pal[tk],
            solid_mat=pal[f"{tk}_solid"],
            roof_mat=pal["city_roof_grey"],
            fence_mat=pal["city_fence_blue"],
            col=col,
            has_1f_shop=False,
            has_roof_fence=rf,
            has_penthouse=ph,
            seed=sd,
        )
        o["ring"] = "ring2"
        names.append(o.name)
    return names


# =============================================================================
# 6. RING 3 FAR DISTANT BLUE-GREY TAMA HILLS SILHOUETTE RING (135~175 m, 0 VOID!)
# =============================================================================
def build_ring3_tama_hills_v42(
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[str]:
    """Build two concentric ultra-lightweight (~576 tris total) undulating blue-grey Tama Hills ridge rings
    at R = 135 m & R = 172 m centered on 283, guaranteeing ZERO void cliff in 360-deg rooftop & street views!
    """
    names: list[str] = []
    cx, cy = 4.20, -4.40

    def _build_hill_band(name: str, radius: float, h_base: float, h_amp: float, phase: float) -> bpy.types.Object:
        bm = bmesh.new()
        n_seg = 72
        bot_vs = []
        mid_vs = []
        top_vs = []
        for i in range(n_seg):
            ang = 2.0 * math.pi * (i / float(n_seg))
            # Organic multi-harmonic Tama Hills gentle rolling ridge (never jagged Alps!)
            ridge = (
                h_base
                + h_amp * (
                    0.48 * math.sin(ang * 2.0 + phase)
                    + 0.30 * math.cos(ang * 5.0 - phase * 0.7)
                    + 0.16 * math.sin(ang * 9.0 + phase * 1.3)
                    + 0.08 * math.cos(ang * 13.0)
                )
            )
            r_in = radius
            r_crest = radius + 12.0
            ca, sa = math.cos(ang), math.sin(ang)
            bot_vs.append(bm.verts.new((cx + ca * r_in, cy + sa * r_in, -0.50)))
            mid_vs.append(bm.verts.new((cx + ca * (r_in + 5.0), cy + sa * (r_in + 5.0), ridge * 0.52)))
            top_vs.append(bm.verts.new((cx + ca * r_crest, cy + sa * r_crest, ridge)))

        for i in range(n_seg):
            j = (i + 1) % n_seg
            # Faces oriented INWARD toward 283!
            f1 = bm.faces.new((bot_vs[i], bot_vs[j], mid_vs[j], mid_vs[i]))
            f2 = bm.faces.new((mid_vs[i], mid_vs[j], top_vs[j], top_vs[i]))
            f1.smooth = True
            f2.smooth = True
            f1.material_index = 0
            f2.material_index = 0

        obj = create_mesh_object(name, bm, [pal["tama_hills_far"]], col, uv_scale=0.01)
        obj["ring"] = "ring3"
        return obj

    h1 = _build_hill_band("Step8_R3_TamaHills_Inner", radius=138.0, h_base=18.5, h_amp=6.5, phase=0.6)
    h2 = _build_hill_band("Step8_R3_TamaHills_Outer", radius=172.0, h_base=27.5, h_amp=9.0, phase=2.2)
    names.extend([h1.name, h2.name])
    return names


# =============================================================================
# 7. SIX GAMEPLAY ANCHORS (`Anchors_Gameplay` COLLECTION)
# =============================================================================
V42_GAMEPLAY_ANCHORS = [
    # (name, (x, y, z), yaw_deg, description)
    ("ANC_Gameplay_1F_NorthGate",      ( 3.357,   4.180, 0.016),  180.0, "1F 北门禁 4级台阶入口锚点 (面南入廊)"),
    ("ANC_Gameplay_1F_SWMainDoor",     ( 1.150, -12.020, 0.052),  -90.0, "1F 西南避雨廊正门锚点 (面东对X=+2.047双开玻璃门)"),
    ("ANC_Gameplay_2F_WestCorridor",   (-3.680,  -1.500, 3.202),  180.0, "2F 西外廊通行锚点 (65~95cm贯通外廊)"),
    ("ANC_Gameplay_3F_SWTerrace",      (-0.500, -11.450, 6.202),    0.0, "3F 西南露台锚点 (面北赏16:9剧情海报框)"),
    ("ANC_Gameplay_RF_Rooftop",        ( 1.500,  -4.500, 9.315),   35.0, "天台 RF 实景橙砖漫游锚点"),
    ("ANC_Gameplay_Street_Spawn",      (-5.600,   5.800, 0.002), -135.0, "街口漫游起点锚点 (西北街口斜望283主楼)"),
]


def build_gameplay_anchors_v42(col: bpy.types.Collection) -> list[dict]:
    """Create the 6 official v42 gameplay entry / roam Empty anchors in `Anchors_Gameplay`."""
    meta = []
    for o in list(col.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for name, loc, yaw_deg, desc in V42_GAMEPLAY_ANCHORS:
        emp = bpy.data.objects.new(name, None)
        emp.empty_display_type = "SINGLE_ARROW"
        emp.empty_display_size = 0.85
        emp.location = Vector(loc)
        emp.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
        emp["anchor_desc"] = desc
        col.objects.link(emp)
        meta.append({"name": name, "loc": list(loc), "yaw_deg": yaw_deg, "desc": desc})
    return meta
