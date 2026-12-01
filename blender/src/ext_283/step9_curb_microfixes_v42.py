"""v42 Step 9 Pre-Lighting Curb Micro-Fixes (strictly 3 targeted fixes, ZERO building/vending changes!).

Targeted Micro-Fixes requested at Step 8 sign-off:
1. West alley tree pits ((-9.55, 4.90) & (-9.55, -5.50)): upgrade to 3.6 cm light-grey granite rim
   + crisp slotted cast-iron tree grate over warm gravel (eliminating the dark square hole look).
2. SW corner utility pole (W_Alley_M & W_Alley_S): shift West/South by 1.8 m (-11.90, -14.20) & raise
   crossarms +1.3 m (H = 9.45 m) to clear the SW setback composition; split overhead cables into
   standalone `Step8_Street_OverheadWires` (1-click toggle) & `Step8_Street_StreetLamps` (dedicated lens mat).
3. West alley front tree (Step8_Tree_WestAlley_R1): ONLY in safe upper zone Z >= 4.85 m, gently reach
   East by +0.95 m (hard clamp X <= -5.24 m, still > 1.0 m clear of 283 west edge -4.203 m) for natural
   top-right foliage framing in 00018.jpg while keeping tree_intrusions = 0 & 0% sign occlusion.
"""

from __future__ import annotations

import math
import random
import bmesh
import bpy
from mathutils import Vector

from .mesh_utils import add_box_bm, add_cyl_bm, create_mesh_object
from .step7_materials import make_emissive_mat, make_gouache_mat
from .step8_streetscape_v42 import (
    LEAF_ATLAS_REGIONS,
    _add_catenary_cable_bm,
    _add_crossed_foliage_cluster,
    _add_segmented_curb_x,
    _add_segmented_curb_y,
)


def _add_west_tree_pit_with_slotted_grate(
    bm: bmesh.types.BMesh,
    px: float,
    py: float,
    mat_light_granite: int,
    mat_gravel: int,
    mat_iron: int,
) -> None:
    """Build a crisp 3.6 cm light-grey granite rim + flush-mounted slotted cast-iron tree grate."""
    outer_r = 0.68
    inner_r = 0.56
    z_bot = -0.002
    z_rim = 0.036  # 3.6 cm crisp low light-grey granite curb rim

    # 4 beveled light-grey granite rim stones
    _add_segmented_curb_x(bm, px - outer_r, px + outer_r, py - outer_r, py - inner_r, z_bot, z_rim, seg_len=0.68, joint=0.005, mat_index=mat_light_granite)
    _add_segmented_curb_x(bm, px - outer_r, px + outer_r, py + inner_r, py + outer_r, z_bot, z_rim, seg_len=0.68, joint=0.005, mat_index=mat_light_granite)
    _add_segmented_curb_y(bm, px - outer_r, px - inner_r, py - inner_r, py + inner_r, z_bot, z_rim, seg_len=0.56, joint=0.005, mat_index=mat_light_granite)
    _add_segmented_curb_y(bm, px + inner_r, px + outer_r, py - inner_r, py + inner_r, z_bot, z_rim, seg_len=0.56, joint=0.005, mat_index=mat_light_granite)

    # Recessed warm-grey gravel/earth bed beneath grate (avoids black hole look)
    add_box_bm(bm, (px - inner_r, py - inner_r, -0.002), (px + inner_r, py + inner_r, 0.014), mat_index=mat_gravel)

    # Flush-mounted slotted cast-iron tree grate (Z = 0.018 .. 0.032)
    z0, z1 = 0.018, 0.032
    g_out = 0.552
    g_ft = 0.034
    hole_r = 0.268  # cleanly clears trunk root flare (r = 0.225 m)

    # Outer square iron perimeter frame
    add_box_bm(bm, (px - g_out, py - g_out, z0), (px + g_out, py - g_out + g_ft, z1), bevel_r=0.002, mat_index=mat_iron)
    add_box_bm(bm, (px - g_out, py + g_out - g_ft, z0), (px + g_out, py + g_out, z1), bevel_r=0.002, mat_index=mat_iron)
    add_box_bm(bm, (px - g_out, py - g_out + g_ft, z0), (px - g_out + g_ft, py + g_out - g_ft, z1), bevel_r=0.002, mat_index=mat_iron)
    add_box_bm(bm, (px + g_out - g_ft, py - g_out + g_ft, z0), (px + g_out, py + g_out - g_ft, z1), bevel_r=0.002, mat_index=mat_iron)

    # Inner square collar frame around tree trunk
    c_out = hole_r + 0.032
    add_box_bm(bm, (px - c_out, py - c_out, z0), (px + c_out, py - hole_r, z1), bevel_r=0.002, mat_index=mat_iron)
    add_box_bm(bm, (px - c_out, py + hole_r, z0), (px + c_out, py + c_out, z1), bevel_r=0.002, mat_index=mat_iron)
    add_box_bm(bm, (px - c_out, py - hole_r, z0), (px - hole_r, py + hole_r, z1), bevel_r=0.002, mat_index=mat_iron)
    add_box_bm(bm, (px + hole_r, py - hole_r, z0), (px + c_out, py + hole_r, z1), bevel_r=0.002, mat_index=mat_iron)

    # 4 cardinal spine ribs connecting inner trunk collar to outer square frame
    add_box_bm(bm, (px - 0.018, py + c_out, z0), (px + 0.018, py + g_out - g_ft, z1), mat_index=mat_iron)
    add_box_bm(bm, (px - 0.018, py - g_out + g_ft, z0), (px + 0.018, py - c_out, z1), mat_index=mat_iron)
    add_box_bm(bm, (px + c_out, py - 0.018, z0), (px + g_out - g_ft, py + 0.018, z1), mat_index=mat_iron)
    add_box_bm(bm, (px - g_out + g_ft, py - 0.018, z0), (px - c_out, py + 0.018, z1), mat_index=mat_iron)

    # Dense crisp slotted grate bars across North/South bands (along X) and West/East flanks (along Y)
    bar_half = 0.011
    span_in = g_out - g_ft
    # North & South bands (|dy| from c_out to span_in)
    for sy in (-1.0, 1.0):
        for bi in range(4):
            y_bar = py + sy * (c_out + 0.042 + bi * 0.052)
            if abs(y_bar - py) < span_in - 0.014:
                add_box_bm(bm, (px - span_in, y_bar - bar_half, z0 + 0.001), (px + span_in, y_bar + bar_half, z1), bevel_r=0.0015, mat_index=mat_iron)
    # West & East bands (|dx| from c_out to span_in, between -c_out and +c_out)
    for sx in (-1.0, 1.0):
        for bi in range(4):
            x_bar = px + sx * (c_out + 0.042 + bi * 0.052)
            if abs(x_bar - px) < span_in - 0.014:
                add_box_bm(bm, (x_bar - bar_half, py - c_out, z0 + 0.001), (x_bar + bar_half, py + c_out, z1), bevel_r=0.0015, mat_index=mat_iron)
    # Subtle cross-ties in corners so bars read like a machined cast-iron tree grate
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            xc = px + sx * 0.415
            add_box_bm(bm, (xc - 0.010, py + sy * c_out, z0), (xc + 0.010, py + sy * span_in, z1 - 0.001), mat_index=mat_iron)


def apply_step9_curb_microfixes(col_street: bpy.types.Collection) -> dict:
    """Apply the 3 requested Step 8 curb micro-fixes inside `Step8_Streetscape_Curb`."""
    summary: dict = {}

    # Shared Step 8 materials already in the blend
    mat_curb_granite = bpy.data.materials["Mat_S8v42_CurbGranite"]
    mat_soil_bed = bpy.data.materials["Mat_S8v42_PlanterSoil"]
    mat_pole_concrete = bpy.data.materials["Mat_S8v42_UtilityPoleConcrete"]
    mat_pole_steel = bpy.data.materials["Mat_S8v42_UtilityPoleSteel"]
    mat_insulator = bpy.data.materials["Mat_S8v42_InsulatorWhite"]
    mat_cable_black = bpy.data.materials["Mat_S8v42_OverheadCableBlack"]
    mat_lamp_grey = bpy.data.materials["Mat_S8v42_StreetLampGrey"]

    # Dedicated refined materials for micro-fix #1 and #2
    mat_light_granite = make_gouache_mat(
        "Mat_S9_LightGranite_TreeRim", (210, 214, 220), (226, 230, 236),
        rough=0.72, spec_ior=0.26, noise_scale=10.0, ao_soft=0.04, bump_strength=0.012,
    )
    mat_tree_gravel = make_gouache_mat(
        "Mat_S9_TreePitGravel", (134, 132, 128), (152, 148, 142),
        rough=0.90, spec_ior=0.12, noise_scale=22.0, ao_soft=0.05, bump_strength=0.028,
    )
    mat_tree_grate = make_gouache_mat(
        "Mat_S9_TreeGrate_Iron", (124, 132, 142), (148, 156, 166),
        rough=0.38, metallic=0.60, spec_ior=0.56, noise_scale=9.0, ao_soft=0.04, bump_strength=0.010,
    )
    mat_street_lamp_lens = make_emissive_mat("Mat_S9_StreetLamp_Lens", (255, 244, 220), strength=1.2)

    # -------------------------------------------------------------------------
    # FIX 1: Upgrade West Alley Tree Pits (3.6 cm light granite rim + slotted cast-iron grate)
    #        while keeping North Dry Cleaner planter bed 100% identical!
    # -------------------------------------------------------------------------
    old_bed = bpy.data.objects.get("Step8_Street_DryCleanerPlanterBed")
    if old_bed is not None:
        bpy.data.objects.remove(old_bed, do_unlink=True)

    bm_bed = bmesh.new()
    # 0=curb_granite, 1=soil_bed, 2=light_granite_rim, 3=tree_gravel, 4=tree_grate_iron
    bx0, bx1, by0, by1 = 4.480, 11.650, 5.720, 7.180
    cw = 0.125
    _add_segmented_curb_x(bm_bed, bx0, bx1, by0, by0 + cw, -0.001, 0.150, seg_len=0.80, joint=0.006, mat_index=0)
    _add_segmented_curb_x(bm_bed, bx0, bx1, by1 - cw, by1, -0.001, 0.150, seg_len=0.80, joint=0.006, mat_index=0)
    _add_segmented_curb_y(bm_bed, bx0, bx0 + cw, by0 + cw, by1 - cw, -0.001, 0.150, seg_len=0.65, joint=0.006, mat_index=0)
    _add_segmented_curb_y(bm_bed, bx1 - cw, bx1, by0 + cw, by1 - cw, -0.001, 0.150, seg_len=0.65, joint=0.006, mat_index=0)
    add_box_bm(bm_bed, (bx0 + cw, by0 + cw, 0.000), (bx1 - cw, by1 - cw, 0.112), mat_index=1)

    for px, py in [(-9.55, 4.90), (-9.55, -5.50)]:
        _add_west_tree_pit_with_slotted_grate(
            bm_bed, px, py, mat_light_granite=2, mat_gravel=3, mat_iron=4
        )

    create_mesh_object(
        "Step8_Street_DryCleanerPlanterBed",
        bm_bed,
        [mat_curb_granite, mat_soil_bed, mat_light_granite, mat_tree_gravel, mat_tree_grate],
        col_street,
        uv_scale=0.8,
    )
    summary["fix1_west_tree_pits"] = "3.6cm light-grey granite rim + flush slotted cast-iron tree grate at (-9.55, 4.90) & (-9.55, -5.50)"

    # -------------------------------------------------------------------------
    # FIX 2: Shift SW Utility Pole (-1.8m W, -1.8m S), Lift Crossarms (+1.3m),
    #        and split Overhead Wires & Street Lamps into independent objects!
    # -------------------------------------------------------------------------
    for nm_old in ("Step8_Street_UtilityPolesAndWires", "Step8_Street_UtilityPoles", "Step8_Street_OverheadWires", "Step8_Street_StreetLamps"):
        obj_old = bpy.data.objects.get(nm_old)
        if obj_old is not None:
            bpy.data.objects.remove(obj_old, do_unlink=True)

    poles = [
        ("NE_Main",     13.15,   6.95, 10.60,   0.0, True),
        ("W_Alley_N",  -10.10,   6.70,  9.20,  90.0, False),  # lifted +1.05m so alley span stays high
        ("W_Alley_M",  -11.90, -14.20,  9.45,  90.0, True),   # shifted W 1.80m, S 1.80m, lifted +1.30m!
        ("W_Alley_S",  -11.90, -25.60,  9.45,  90.0, False),  # aligned cleanly with W_Alley_M
        ("N_Opp_W",      1.80,  15.35, 10.60,   0.0, True),
        ("N_Opp_E",     16.80,  15.35, 10.60,   0.0, False),
        ("E_St_S",      18.65,  -9.50, 10.50,  90.0, True),
    ]
    pole_map: dict[str, tuple[float, float, float, float]] = {}

    bm_poles = bmesh.new()
    # 0=pole_concrete, 1=pole_steel, 2=insulator_white
    for p_id, px, py, ph, rot_deg, has_tx in poles:
        pole_map[p_id] = (px, py, ph, rot_deg)
        add_cyl_bm(bm_poles, (px, py, -0.02), (px, py, 0.14), 0.245, 0.215, seg=14, mat_index=0)
        add_cyl_bm(bm_poles, (px, py, 0.14), (px, py, 0.34), 0.195, 0.175, seg=14, mat_index=1)
        add_cyl_bm(bm_poles, (px, py, 0.34), (px, py, ph), 0.165, 0.095, seg=12, mat_index=0)
        rad = math.radians(rot_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        for az in (ph - 0.55, ph - 1.35):
            p_a = Vector((px - ca * 0.92, py - sa * 0.92, az))
            p_b = Vector((px + ca * 0.92, py + sa * 0.92, az))
            add_cyl_bm(bm_poles, tuple(p_a), tuple(p_b), 0.028, 0.028, seg=6, mat_index=1)
            add_cyl_bm(bm_poles, (px, py, az - 0.42), (px - ca * 0.52, py - sa * 0.52, az), 0.014, 0.014, seg=6, mat_index=1)
            add_cyl_bm(bm_poles, (px, py, az - 0.42), (px + ca * 0.52, py + sa * 0.52, az), 0.014, 0.014, seg=6, mat_index=1)
            for off in (-0.75, 0.0, 0.75):
                ix, iy = px + ca * off, py + sa * off
                add_cyl_bm(bm_poles, (ix, iy, az + 0.02), (ix, iy, az + 0.14), 0.032, 0.024, seg=8, mat_index=2)
        if has_tx:
            tx = px + sa * 0.34
            ty = py - ca * 0.34
            add_cyl_bm(bm_poles, (tx, ty, ph - 2.65), (tx, ty, ph - 1.90), 0.21, 0.21, seg=12, mat_index=1)
            add_cyl_bm(bm_poles, (px, py, ph - 2.30), (tx, ty, ph - 2.30), 0.024, 0.024, seg=6, mat_index=1)

    create_mesh_object(
        "Step8_Street_UtilityPoles",
        bm_poles,
        [mat_pole_concrete, mat_pole_steel, mat_insulator],
        col_street,
        uv_scale=0.5,
    )

    # Independent Overhead Wires Object (1-click toggle!)
    bm_wires = bmesh.new()
    wire_runs = [
        ("W_Alley_N", "W_Alley_M", 0.26),
        ("W_Alley_M", "W_Alley_S", 0.26),
        ("N_Opp_W", "N_Opp_E", 0.36),
        ("W_Alley_N", "N_Opp_W", 0.28),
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
                _add_catenary_cable_bm(bm_wires, p0, p1, sag=sag, radius=0.010, n_seg=10, mat_index=0)

    create_mesh_object(
        "Step8_Street_OverheadWires",
        bm_wires,
        [mat_cable_black],
        col_street,
        uv_scale=0.5,
    )

    # Independent Japanese Curved-Arm Street Lamps Object (with dedicated Mat_S9_StreetLamp_Lens!)
    bm_lamps = bmesh.new()
    # 0=pole_concrete, 1=pole_steel, 2=lamp_pole_grey, 3=street_lamp_lens
    for lx, ly, arm_dx, arm_dy in [(12.25, 6.95, 0.0, 1.35), (13.15, -13.20, 1.25, 0.0)]:
        add_box_bm(bm_lamps, (lx - 0.19, ly - 0.19, -0.002), (lx + 0.19, ly + 0.19, 0.075), bevel_r=0.010, mat_index=0)
        add_cyl_bm(bm_lamps, (lx, ly, 0.075), (lx, ly, 0.42), 0.115, 0.095, seg=8, mat_index=1)
        add_cyl_bm(bm_lamps, (lx, ly, 0.42), (lx, ly, 6.15), 0.072, 0.048, seg=8, mat_index=2)
        p_arm = [
            Vector((lx, ly, 6.15)),
            Vector((lx + arm_dx * 0.25, ly + arm_dy * 0.25, 6.52)),
            Vector((lx + arm_dx * 0.65, ly + arm_dy * 0.65, 6.72)),
            Vector((lx + arm_dx, ly + arm_dy, 6.78)),
        ]
        for k in range(len(p_arm) - 1):
            add_cyl_bm(bm_lamps, tuple(p_arm[k]), tuple(p_arm[k + 1]), 0.040, 0.032, seg=8, mat_index=2)
        hx, hy, hz = p_arm[-1].x, p_arm[-1].y, p_arm[-1].z
        if abs(arm_dy) > abs(arm_dx):
            add_box_bm(bm_lamps, (hx - 0.13, hy - 0.06, hz - 0.04), (hx + 0.13, hy + 0.46, hz + 0.05), bevel_r=0.018, mat_index=2)
            add_box_bm(bm_lamps, (hx - 0.09, hy + 0.04, hz - 0.052), (hx + 0.09, hy + 0.38, hz - 0.038), mat_index=3)
        else:
            add_box_bm(bm_lamps, (hx - 0.06, hy - 0.13, hz - 0.04), (hx + 0.46, hy + 0.13, hz + 0.05), bevel_r=0.018, mat_index=2)
            add_box_bm(bm_lamps, (hx + 0.04, hy - 0.09, hz - 0.052), (hx + 0.38, hy + 0.09, hz - 0.038), mat_index=3)

    create_mesh_object(
        "Step8_Street_StreetLamps",
        bm_lamps,
        [mat_pole_concrete, mat_pole_steel, mat_lamp_grey, mat_street_lamp_lens],
        col_street,
        uv_scale=0.5,
    )
    summary["fix2_sw_pole_and_wires"] = (
        "W_Alley_M shifted to (-11.90, -14.20, H=9.45m), W_Alley_S to (-11.90, -25.60, H=9.45m), "
        "overhead cables isolated as `Step8_Street_OverheadWires`, street lamps as `Step8_Street_StreetLamps`"
    )

    # -------------------------------------------------------------------------
    # FIX 3: West Alley Front Tree (Step8_Tree_WestAlley_R1) safe upper-air reach
    #        ONLY in Z >= 4.85 m, reaching East +0.95 m (hard clamp X <= -5.25 m!)
    # -------------------------------------------------------------------------
    tr_obj = bpy.data.objects["Step8_Tree_WestAlley_R1_Trunk"]
    cn_obj = bpy.data.objects["Step8_Tree_WestAlley_R1_Canopy"]

    bm_tr = bmesh.new()
    bm_tr.from_mesh(tr_obj.data)
    # Two slender upper-east boughs originating safely from the upper canopy crown (Z >= 5.10 m)
    add_cyl_bm(bm_tr, (-7.45, 5.10, 5.20), (-6.35, 5.25, 6.25), 0.042, 0.022, seg=6, mat_index=0)
    add_cyl_bm(bm_tr, (-6.35, 5.25, 6.25), (-5.65, 5.45, 6.95), 0.022, 0.012, seg=5, mat_index=0)
    add_cyl_bm(bm_tr, (-7.30, 4.95, 5.85), (-6.15, 5.15, 7.10), 0.036, 0.018, seg=6, mat_index=0)
    add_cyl_bm(bm_tr, (-6.15, 5.15, 7.10), (-5.62, 5.30, 7.75), 0.018, 0.010, seg=5, mat_index=0)
    bm_tr.to_mesh(tr_obj.data)
    bm_tr.free()
    tr_obj.data.update()

    bm_cn = bmesh.new()
    bm_cn.from_mesh(cn_obj.data)
    uv0 = bm_cn.loops.layers.uv.active or bm_cn.loops.layers.uv.new("UVMap")
    rng = random.Random(28399)
    # 13 airy anime foliage clusters ONLY in Z >= 4.85 m, X <= -5.24 m (framing 00018 top-right cleanly!)
    upper_east_clusters = [
        (-6.15, 5.20, 5.85, 0.96, 1),
        (-5.82, 5.35, 6.15, 0.92, 0),
        (-5.68, 5.50, 6.65, 0.96, 0),
        (-5.95, 4.85, 6.50, 0.94, 1),
        (-5.65, 5.15, 7.05, 0.98, 0),
        (-5.90, 5.60, 7.35, 1.02, 0),
        (-5.62, 5.35, 7.60, 0.92, 0),
        (-6.10, 5.25, 7.90, 1.04, 0),
        (-5.80, 4.95, 7.85, 0.94, 1),
        (-6.25, 5.70, 6.80, 0.96, 1),
        (-5.72, 5.75, 6.30, 0.88, 0),
        (-5.85, 4.65, 5.65, 0.86, 1),
        (-5.65, 5.25, 5.55, 0.84, 0),
    ]
    for cx, cy, cz, sc, m_idx in upper_east_clusters:
        _add_crossed_foliage_cluster(
            bm_cn,
            uv0,
            Vector((cx, cy, cz)),
            size_xy=sc,
            size_z=sc * 0.84,
            uv_rect=LEAF_ATLAS_REGIONS[rng.randrange(len(LEAF_ATLAS_REGIONS))],
            rng=rng,
            mat_index=m_idx,
            clamp_x_max=-5.240,
            clamp_z_min=4.850,
        )
    bm_cn.to_mesh(cn_obj.data)
    bm_cn.free()
    cn_obj.data.update()

    pts = [cn_obj.matrix_world @ v.co for v in cn_obj.data.vertices]
    summary["fix3_west_front_tree_reach"] = {
        "max_x": round(max(p.x for p in pts), 4),
        "min_z_added_zone": 4.850,
        "clearance_to_283_west_edge": round(-4.203 - max(p.x for p in pts), 4),
    }

    return summary
