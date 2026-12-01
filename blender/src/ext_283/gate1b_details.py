"""P2.2 (`ext_283`) Step 4 (Gate 1-B) Pure White-Model Architectural Details.

Authority:
  - D:/283_World/docs/step0/ext283_r6_dimension_reset_handover.md (§2, §5, §6)
  - D:/283_World/docs/step0/v40_refs/ext283_whitebox_v40.html

Scope of Step 4 (Gate 1-B) — STRICTLY PURE WHITE-MODEL GEOMETRY (ZERO textures/materials/trees):
  1. Terracotta roof system (0.95 m flat L-step perimeter rim + grey metal drip apron + 47.8 deg
     front sloped roof with 3D tile ribs & flush gable bargeboards, zero clash with 3F loft).
  2. East stairwell rooftop penthouse (2.15 m tall flush to 0551 east inner wall X=11.68 m,
     100% hidden from street eye height) + west stairwell roof cap + SE rooftop chiller plinth/units
     + rooftop perimeter handrail.
  3. 3F stepped-truncation red-wood balcony (2.20 m N / 1.15 m W, vertical endcap at Y=-6.670 m
     leaving Dance Studio west windows 100% unobstructed) with 11 real 3D beveled shiplap planks,
     metal coping, 3-tier horizontal metal railings + stanchions, corner bracket, & west planter box.
  4. 2F stepped-truncation red-wood balcony (0.78 m N continuous across 1F corridor to X=3.85 m +
     seamless dry-cleaner wood strip; 1.15 m W truncated at Mid Pier 2 Y=-9.456 m) with 12 real 3D
     beveled shiplap planks + 2F West Inverted-E Frame (Bays 1-2, 0.54 m outer walkway preserved) +
     4 front chrome sconces calibrated to 00319.jpg glow peaks over Pet Shop + 3 West E-frame pendants.
  5. Rainwater drainage system (loft-cheek upper downspout + 3F underside circular floor-drain flange
     at (-3.983, 3.920, 5.94) + lower downspout via 2F E corner & outside chamfer to 1F NW column +
     1F West horizontal branch).
  6. 3F Store South 65 cm narrow maintenance balcony + 1.10 m safety railing (outside 3.82 m door).
  7. 3F NW solid north wall AC outdoor unit (with fan shroud & brackets) + circular parabolic BS dish.
  8. 1F storefront awnings & fascia pure white-model volumes (Pet Shop beam, Dry Cleaner fascia/piers,
     West Kutsuya 2.8 m scalloped sloped awning + backing, Hon 5.5 m sloped awning + Books/DVD blade).

All parts maintain >= 3 mm clearance against Step 3 `Shell_Static`, all 5 indoor references, and
every sibling mesh object to achieve strict Dual BVH = 0 (>4 mm and 0 mm).
"""

from __future__ import annotations

import math
import bmesh
import bpy
from mathutils import Matrix, Vector

from .coords import C
from .mesh_utils import (
    add_box,
    add_box_bm,
    add_cyl_bm,
    add_prism_x,
    add_prism_z,
    create_mesh_object,
)

GAP = 0.003  # 3 mm non-overlapping architectural seam clearance


# =============================================================================
# GEOMETRY HELPERS (MITERED RIBBONS, BEVELED SHIPLAP PLANKS, SMOOTH PIPES)
# =============================================================================
def _left_norm_2d(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    dx = b[0] - a[0]
    dy = b[1] - a[1]
    length = math.hypot(dx, dy) or 1.0
    return (-dy / length, dx / length)


def _offset_open_polyline_left(
    path: list[tuple[float, float]],
    offset: float,
) -> list[tuple[float, float]]:
    """Offset an open 2D polyline strictly to its left (inward) with exact corner miters."""
    n = len(path)
    out: list[tuple[float, float]] = []
    for i in range(n):
        if i == 0:
            nx, ny = _left_norm_2d(path[0], path[1])
            out.append((path[0][0] + nx * offset, path[0][1] + ny * offset))
        elif i == n - 1:
            nx, ny = _left_norm_2d(path[n - 2], path[n - 1])
            out.append((path[n - 1][0] + nx * offset, path[n - 1][1] + ny * offset))
        else:
            n1 = _left_norm_2d(path[i - 1], path[i])
            n2 = _left_norm_2d(path[i], path[i + 1])
            bx, by = n1[0] + n2[0], n1[1] + n2[1]
            bl = math.hypot(bx, by) or 1.0
            bx, by = bx / bl, by / bl
            dot = max(0.30, bx * n1[0] + by * n1[1])
            d = offset / dot
            out.append((path[i][0] + bx * d, path[i][1] + by * d))
    return out


def _add_beveled_clapboard_course_bm(
    bm: bmesh.types.BMesh,
    outer_path: list[tuple[float, float]],
    thickness: float,
    z0: float,
    z1: float,
    bevel_top_in: float = 0.012,
    bevel_bot_in: float = 0.005,
    mat_index: int = 0,
) -> None:
    """Add one manifold, mitered 3D beveled shiplap/clapboard plank course along `outer_path`.

    Cross-section per segment (4-point profile along outer face -> inner vertical back):
      - Bottom drip chamfer: (off = bevel_bot_in, z = z0)
      - Lower proud nose:    (off = 0.0,          z = z0 + 0.010)
      - Upper beveled face:  (off = bevel_top_in, z = z1)
      - Inner top back:      (off = thickness,    z = z1)
      - Inner bottom back:   (off = thickness,    z = z0)
    """
    z_nose = z0 + min(0.010, 0.18 * (z1 - z0))
    p_bot_out = _offset_open_polyline_left(outer_path, bevel_bot_in)
    p_nose = outer_path
    p_top_out = _offset_open_polyline_left(outer_path, bevel_top_in)
    p_in = _offset_open_polyline_left(outer_path, thickness)

    n = len(outer_path)
    rings = []
    for i in range(n):
        v0 = bm.verts.new((p_bot_out[i][0], p_bot_out[i][1], z0))
        v1 = bm.verts.new((p_nose[i][0], p_nose[i][1], z_nose))
        v2 = bm.verts.new((p_top_out[i][0], p_top_out[i][1], z1))
        v3 = bm.verts.new((p_in[i][0], p_in[i][1], z1))
        v4 = bm.verts.new((p_in[i][0], p_in[i][1], z0))
        rings.append((v0, v1, v2, v3, v4))

    for i in range(n - 1):
        rA, rB = rings[i], rings[i + 1]
        for k in range(5):
            nk = (k + 1) % 5
            f = bm.faces.new((rA[k], rB[k], rB[nk], rA[nk]))
            f.material_index = mat_index
    # Start & end watertight pentagon caps
    f_start = bm.faces.new(list(reversed(rings[0])))
    f_end = bm.faces.new(list(rings[-1]))
    f_start.material_index = mat_index
    f_end.material_index = mat_index


def _add_rect_ribbon_bm(
    bm: bmesh.types.BMesh,
    outer_path: list[tuple[float, float]],
    thickness: float,
    z0: float,
    z1: float,
    outer_expand: float = 0.0,
    mat_index: int = 0,
) -> None:
    """Add a clean rectangular mitered ribbon along `outer_path` (e.g., metal coping or rail bar)."""
    p_out = _offset_open_polyline_left(outer_path, -outer_expand) if abs(outer_expand) > 1e-6 else outer_path
    p_in = _offset_open_polyline_left(outer_path, thickness)
    n = len(outer_path)
    rings = []
    for i in range(n):
        v0 = bm.verts.new((p_out[i][0], p_out[i][1], z0))
        v1 = bm.verts.new((p_out[i][0], p_out[i][1], z1))
        v2 = bm.verts.new((p_in[i][0], p_in[i][1], z1))
        v3 = bm.verts.new((p_in[i][0], p_in[i][1], z0))
        rings.append((v0, v1, v2, v3))
    for i in range(n - 1):
        rA, rB = rings[i], rings[i + 1]
        for k in range(4):
            nk = (k + 1) % 4
            f = bm.faces.new((rA[k], rB[k], rB[nk], rA[nk]))
            f.material_index = mat_index
    f0 = bm.faces.new(list(reversed(rings[0])))
    f1 = bm.faces.new(list(rings[-1]))
    f0.material_index = mat_index
    f1.material_index = mat_index


def _add_pipe_run_bm(
    bm: bmesh.types.BMesh,
    pts: list[tuple[float, float, float]],
    radius: float,
    seg: int = 16,
    mat_index: int = 0,
) -> None:
    """Build a continuous cylindrical pipe run with clean spherical elbow joints (zero gaps)."""
    for i in range(len(pts) - 1):
        p0, p1 = Vector(pts[i]), Vector(pts[i + 1])
        if (p1 - p0).length < 1e-4:
            continue
        add_cyl_bm(bm, pts[i], pts[i + 1], radius, radius, seg=seg, mat_index=mat_index, cap_ends=True)
    for i in range(1, len(pts) - 1):
        ret = bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(8, seg // 2), radius=radius * 1.04)
        verts = ret["verts"]
        bmesh.ops.translate(bm, vec=Vector(pts[i]), verts=verts)
        vset = set(verts)
        for f in bm.faces:
            if all(v in vset for v in f.verts):
                f.material_index = mat_index
                f.smooth = True


def _add_sloped_awning_bm(
    bm: bmesh.types.BMesh,
    x_back: float,
    x_front: float,
    y0: float,
    y1: float,
    z_back: float,
    z_front: float,
    thickness: float,
    valance_drop: float,
    scallop_count: int = 0,
    mat_index: int = 0,
) -> None:
    """Build a solid West-projecting sloped shop awning (x_front < x_back) with optional scalloped valance."""
    # Main sloped deck slab
    v_b0t = bm.verts.new((x_back, y0, z_back))
    v_b1t = bm.verts.new((x_back, y1, z_back))
    v_f1t = bm.verts.new((x_front, y1, z_front))
    v_f0t = bm.verts.new((x_front, y0, z_front))

    v_b0b = bm.verts.new((x_back, y0, z_back - thickness))
    v_b1b = bm.verts.new((x_back, y1, z_back - thickness))
    v_f1b = bm.verts.new((x_front, y1, z_front - thickness))
    v_f0b = bm.verts.new((x_front, y0, z_front - thickness))

    for quad in [
        (v_b0t, v_b1t, v_f1t, v_f0t),
        (v_b0b, v_f0b, v_f1b, v_b1b),
        (v_b0t, v_f0t, v_f0b, v_b0b),
        (v_b1t, v_b1b, v_f1b, v_f1t),
        (v_f0t, v_f1t, v_f1b, v_f0b),
        (v_b0t, v_b0b, v_b1b, v_b1t),
    ]:
        f = bm.faces.new(quad)
        f.material_index = mat_index

    # Side triangular end gussets (left/right vertical curtains closing awning cleanly)
    gusset_t = 0.022
    for sy_a, sy_b in [(y0, y0 + gusset_t), (y1 - gusset_t, y1)]:
        # Right triangle under sloped deck from z_front - thickness up to sloped underside
        pts_a = [
            bm.verts.new((x_back, sy_a, z_back - thickness)),
            bm.verts.new((x_front, sy_a, z_front - thickness)),
            bm.verts.new((x_back, sy_a, z_front - thickness)),
        ]
        pts_b = [
            bm.verts.new((x_back, sy_b, z_back - thickness)),
            bm.verts.new((x_front, sy_b, z_front - thickness)),
            bm.verts.new((x_back, sy_b, z_front - thickness)),
        ]
        bm.faces.new(list(reversed(pts_a))).material_index = mat_index
        bm.faces.new(pts_b).material_index = mat_index
        for k in range(3):
            nk = (k + 1) % 3
            bm.faces.new((pts_a[k], pts_b[k], pts_b[nk], pts_a[nk])).material_index = mat_index

    # Front hanging valance (either scalloped teeth for Kutsuya or crisp straight skirt for Hon)
    if valance_drop > 0.01:
        vx0 = x_front
        vx1 = x_front + 0.024
        vz_top = z_front - thickness - 0.002
        if scallop_count > 0:
            dy = (y1 - y0) / scallop_count
            for si in range(scallop_count):
                ya = y0 + si * dy + 0.004
                yb = y0 + (si + 1) * dy - 0.004
                ym = 0.5 * (ya + yb)
                # Trapezoidal scallop tooth hanging cleanly
                add_box_bm(bm, (vx0, ya, vz_top - valance_drop * 0.65), (vx1, yb, vz_top), mat_index=mat_index)
                add_box_bm(
                    bm,
                    (vx0, ym - dy * 0.30, vz_top - valance_drop),
                    (vx1, ym + dy * 0.30, vz_top - valance_drop * 0.65),
                    mat_index=mat_index,
                )
        else:
            add_box_bm(bm, (vx0, y0, vz_top - valance_drop), (vx1, y1, vz_top), mat_index=mat_index)


# =============================================================================
# 1. TERRACOTTA ROOF SYSTEM (FLAT L-STEP PERIMETER RIM + 47.8 DEG FRONT SLOPE)
# =============================================================================
def build_roof_system(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[str]:
    names: list[str] = []
    mat_tile = pal["clay_roof_tile"]
    mat_drip = pal["clay_trim"]

    e_ov = 0.200
    rim_w = 0.950
    z_rim0 = C.ROOF_RIM_Z0 + 0.002  # 9.302 m (42 mm clear above H_TOP=9.260)
    z_rim1 = C.ROOF_RIM_Z1          # 9.440 m
    z_drip0 = C.ROOF_DRIP_Z0        # 9.180 m
    z_drip1 = C.ROOF_RIM_Z0 - 0.002 # 9.298 m

    # 1A. Grey metal perimeter drip fascia skirt (strictly OUTSIDE Step 3 exterior walls -> 0 overlap!)
    # Outer skirt sits 3 mm outside wall face to +100 mm overhang (Z = 9.180..9.298).
    bm_drip = bmesh.new()
    # West edge (Y in [Y_S - 0.100, Y_N + 0.100], X in [X_W - 0.100, X_W - GAP])
    add_box_bm(bm_drip, (C.X_W - 0.100, C.Y_S - 0.100, z_drip0), (C.X_W - GAP, C.Y_N + 0.100, z_drip1))
    # South edge (X in [X_W, X_E], Y in [Y_S - 0.100, Y_S - GAP])
    add_box_bm(bm_drip, (C.X_W, C.Y_S - 0.100, z_drip0), (C.X_E, C.Y_S - GAP, z_drip1))
    # East edge (Y in [Y_S - 0.100, Y_ROOF_TOP], X in [X_E + GAP, X_E + 0.100])
    add_box_bm(bm_drip, (C.X_E + GAP, C.Y_S - 0.100, z_drip0), (C.X_E + 0.100, C.Y_ROOF_TOP, z_drip1))
    # NW corner north edge (X in [X_W, LOFT3F_X0 - 0.100], Y in [Y_N + GAP, Y_N + 0.100])
    add_box_bm(bm_drip, (C.X_W, C.Y_N + GAP, z_drip0), (C.LOFT3F_X0 - 0.100, C.Y_N + 0.100, z_drip1))
    # Loft west cheek edge (X in [LOFT3F_X0 - 0.100, LOFT3F_X0 - GAP], Y in [Y_N + GAP, Y_ROOF_TOP])
    add_box_bm(bm_drip, (C.LOFT3F_X0 - 0.100, C.Y_N + GAP, z_drip0), (C.LOFT3F_X0 - GAP, C.Y_ROOF_TOP, z_drip1))
    create_mesh_object("Gate1B_Roof_DripFascia", bm_drip, [mat_drip], col, uv_scale=0.35)
    names.append("Gate1B_Roof_DripFascia")

    # 1B. Continuous 0.95 m flat L-shaped terracotta perimeter rim (Z = 9.302..9.440)
    # Notched cleanly on the East penthouse span Y in [-7.940, -4.642] so inner face stays at X = 11.684
    # (+8 mm clear of penthouse East wall X=11.676 -> strict 0 mm BVH pass!).
    x_ow = C.X_W - e_ov          # -3.253
    x_oe = C.X_E + e_ov          # +12.060
    y_os = C.Y_S - e_ov          # -13.620
    y_onw = C.Y_N + e_ov         # +4.044
    x_olw = C.LOFT3F_X0 - e_ov   # -0.957
    y_ort = C.Y_ROOF_TOP         # +4.644

    x_iw = x_ow + rim_w          # -2.303
    x_ie = x_oe - rim_w          # +11.110
    y_is = y_os + rim_w          # -12.670
    y_inw = y_onw - rim_w        # +3.094
    x_ilw = x_olw + rim_w        # -0.007
    y_irt = y_ort - rim_w        # +3.694

    bm_rim = bmesh.new()
    # West full strip
    add_box_bm(bm_rim, (x_ow, y_os, z_rim0), (x_iw, y_onw, z_rim1))
    # South strip (between West inner & East inner)
    add_box_bm(bm_rim, (x_iw + 0.001, y_os, z_rim0), (x_oe, y_is, z_rim1))
    # East South strip (Y in [y_is, -7.940])
    add_box_bm(bm_rim, (x_ie, y_is + 0.001, z_rim0), (x_oe, -7.940, z_rim1))
    # East Penthouse bypass outer rim (Y in [-7.940, -4.642], X in [11.684, x_oe])
    add_box_bm(bm_rim, (11.684, -7.939, z_rim0), (x_oe, -4.642, z_rim1))
    # East North strip (Y in [-4.642, y_ort])
    add_box_bm(bm_rim, (x_ie, -4.641, z_rim0), (x_oe, y_ort, z_rim1))
    # NW north strip (between x_iw and x_olw)
    add_box_bm(bm_rim, (x_iw + 0.001, y_inw, z_rim0), (x_olw, y_onw, z_rim1))
    # Loft L-step corner block (X in [x_olw, x_ilw], Y in [y_inw, y_ort])
    add_box_bm(bm_rim, (x_olw + 0.001, y_inw, z_rim0), (x_ilw, y_ort, z_rim1))
    # Loft North flat L-step rim (X in [x_ilw, x_ie], Y in [y_irt, y_ort])
    add_box_bm(bm_rim, (x_ilw + 0.001, y_irt, z_rim0), (x_ie - 0.001, y_ort, z_rim1))

    # Crisp 3D tile ridge coping lip along outer perimeter crown (+1.8 cm relief)
    add_box_bm(bm_rim, (x_ow, y_os, z_rim1), (x_ow + 0.14, y_onw, z_rim1 + 0.022))
    add_box_bm(bm_rim, (x_ow + 0.141, y_os, z_rim1), (x_oe, y_os + 0.14, z_rim1 + 0.022))
    add_box_bm(bm_rim, (x_oe - 0.14, y_os + 0.141, z_rim1), (x_oe, y_ort, z_rim1 + 0.022))
    add_box_bm(bm_rim, (x_ow + 0.141, y_onw - 0.14, z_rim1), (x_olw, y_onw, z_rim1 + 0.022))
    add_box_bm(bm_rim, (x_olw + 0.001, y_onw - 0.14, z_rim1), (x_olw + 0.14, y_ort, z_rim1 + 0.022))
    add_box_bm(bm_rim, (x_olw + 0.141, y_ort - 0.14, z_rim1), (x_oe - 0.141, y_ort, z_rim1 + 0.022))

    create_mesh_object("Gate1B_Roof_FlatRim", bm_rim, [mat_tile], col, uv_scale=0.35)
    names.append("Gate1B_Roof_FlatRim")

    # 1C. Front Sloped Terracotta Roof (v41 gentle 36-deg slope: Y=4.463 -> 5.424, Z_top=9.440 -> 8.740, Z_bot=9.325 -> 8.625)
    # Verified >= 15 mm clear above Step 3 Shell_3F_LoftRoofSlope & Shell_3F_LoftNorth!
    y_s0 = C.Y_ROOF_TOP + GAP   # 4.463
    y_s1 = C.Y_EAVE_N           # 5.424
    z_st0, z_st1 = C.ROOF_RIM_Z1, C.Z_EAVE          # 9.440 -> 8.740
    z_sb0, z_sb1 = 9.325, C.Z_EAVE_SOFFIT + 0.005   # 9.325 -> 8.625 (+15 mm clear of loft!)
    slope_yz = [(y_s0, z_sb0), (y_s1, z_sb1), (y_s1, z_st1), (y_s0, z_st0)]

    # Main terracotta sloped slab + 3D standing tile ribs running down the slope
    bm_sl = bmesh.new()
    vw = [bm_sl.verts.new((C.LOFT3F_X0, py, pz)) for py, pz in slope_yz]
    ve = [bm_sl.verts.new((C.X_E, py, pz)) for py, pz in slope_yz]
    bm_sl.faces.new(list(reversed(vw)))
    bm_sl.faces.new(ve)
    for k in range(4):
        nk = (k + 1) % 4
        bm_sl.faces.new((vw[k], ve[k], ve[nk], vw[nk]))

    # 3D raised Japanese tile ribs spaced every ~0.34 m across the 12.62 m loft span
    dy_sl = y_s1 - y_s0
    dz_sl = z_st1 - z_st0
    l_sl = math.hypot(dy_sl, dz_sl)
    ny_up = -dz_sl / l_sl   # +Y component of upward surface normal
    nz_up = dy_sl / l_sl    # +Z component of upward surface normal
    rib_h = 0.022
    rib_w = 0.036
    n_ribs = 36
    for ri in range(n_ribs + 1):
        rx = C.LOFT3F_X0 + 0.05 + ri * ((C.X_E - C.LOFT3F_X0 - 0.10) / n_ribs)
        ryz = [
            (y_s0, z_st0),
            (y_s1, z_st1),
            (y_s1 + ny_up * rib_h, z_st1 + nz_up * rib_h),
            (y_s0 + ny_up * rib_h, z_st0 + nz_up * rib_h),
        ]
        rw = [bm_sl.verts.new((rx - rib_w * 0.5, py, pz)) for py, pz in ryz]
        re = [bm_sl.verts.new((rx + rib_w * 0.5, py, pz)) for py, pz in ryz]
        bm_sl.faces.new(list(reversed(rw)))
        bm_sl.faces.new(re)
        for k in range(4):
            nk = (k + 1) % 4
            bm_sl.faces.new((rw[k], re[k], re[nk], rw[nk]))

    # Horizontal stepped tile courses across the front slope (4 subtle horizontal overlap ridges)
    for ci in (1, 2, 3):
        t = ci / 4.0
        yc = y_s0 + t * dy_sl
        zc = z_st0 + t * dz_sl
        add_box_bm(
            bm_sl,
            (C.LOFT3F_X0 + 0.01, yc - 0.012, zc),
            (C.X_E - 0.01, yc + 0.014, zc + 0.018),
        )
    create_mesh_object("Gate1B_Roof_FrontSlope", bm_sl, [mat_tile], col, uv_scale=0.35)
    names.append("Gate1B_Roof_FrontSlope")

    # 1D. Flush Gable End Bargeboards (West & East 20 cm overhangs, 3 mm clear of sloped tiles)
    add_prism_x("Gate1B_Roof_GableBarge_W", C.LOFT3F_X0 - e_ov, C.LOFT3F_X0 - GAP, slope_yz, mat_drip, col, uv_scale=0.35)
    add_prism_x("Gate1B_Roof_GableBarge_E", C.X_E + GAP, C.X_E + e_ov, slope_yz, mat_drip, col, uv_scale=0.35)
    names.extend(["Gate1B_Roof_GableBarge_W", "Gate1B_Roof_GableBarge_E"])
    return names


# =============================================================================
# 2. EAST STAIRWELL PENTHOUSE + ROOFTOP DECK CAP + CHILLERS & SAFETY RAILING
# =============================================================================
def build_rooftop_penthouse(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[str]:
    names: list[str] = []
    mat_wall = pal["clay_wall"]
    mat_trim = pal["clay_trim"]
    mat_recess = pal["clay_recess"]
    mat_slab = pal["clay_slab"]
    mat_metal = pal["clay_metal"]

    # 2A. Seal flat roof deck over western stairwell shaft notch (X in [6.478, 7.796], Y in [-7.936, -4.646])
    # Z in [9.206, 9.260] -> +6 mm clear above Check0551_ShaftEnvelope (Z_max=9.200)!
    add_box(
        "Gate1B_Roof_StairWestCap",
        (6.478, -7.936, 9.206),
        (7.796, -4.646, C.H_TOP),
        mat_slab,
        col,
    )
    names.append("Gate1B_Roof_StairWestCap")

    # 2B. East Stairwell Penthouse (X in [7.800, 11.676], Y in [-7.900, -4.680], Z in [9.263, 11.410])
    # Flush with 0551 east inner wall (11.680), height 2.15 m, 100% hidden from street eye level!
    ph_x0, ph_x1 = 7.800, 11.676
    ph_y0, ph_y1 = -7.900, -4.680
    ph_z0, ph_z1 = C.H_TOP + GAP, C.H_TOP + 2.150  # 9.263..11.410

    bm_ph = bmesh.new()
    # Main volume with punched recessed West rooftop access door (Y in [-6.80, -5.80], Z in [9.263, 11.20])
    # Solid back/east/north/south + west piers & lintel around recessed steel door
    door_y0, door_y1, door_z1 = -6.800, -5.800, 11.200
    recess_d = 0.120
    # Main east core (X in [ph_x0 + recess_d, ph_x1])
    add_box_bm(bm_ph, (ph_x0 + recess_d, ph_y0, ph_z0), (ph_x1, ph_y1, ph_z1), mat_index=0)
    # West wall south pier, north pier, and top lintel framing the recessed roof door
    add_box_bm(bm_ph, (ph_x0, ph_y0, ph_z0), (ph_x0 + recess_d, door_y0, ph_z1), mat_index=0)
    add_box_bm(bm_ph, (ph_x0, door_y1, ph_z0), (ph_x0 + recess_d, ph_y1, ph_z1), mat_index=0)
    add_box_bm(bm_ph, (ph_x0, door_y0, door_z1), (ph_x0 + recess_d, door_y1, ph_z1), mat_index=0)
    # Recessed roof access steel door leaf (flush inside pocket)
    add_box_bm(bm_ph, (ph_x0 + recess_d - 0.030, door_y0 + 0.02, ph_z0 + 0.02), (ph_x0 + recess_d, door_y1 - 0.02, door_z1 - 0.02), mat_index=1)
    # Penthouse roof parapet coping cap
    add_box_bm(bm_ph, (ph_x0 - 0.04, ph_y0 - 0.04, ph_z1), (ph_x1 + 0.04, ph_y1 + 0.04, ph_z1 + 0.065), mat_index=2)
    create_mesh_object("Gate1B_RoofPH_Stairhouse", bm_ph, [mat_wall, mat_recess, mat_trim], col, uv_scale=0.35)
    names.append("Gate1B_RoofPH_Stairhouse")

    # 2C. SE Rooftop Mechanical Plinth & 3 Large HVAC Chiller Units (v40 spec)
    bm_m = bmesh.new()
    add_box_bm(bm_m, (8.400, -12.600, C.H_TOP + GAP), (11.100, -8.350, C.H_TOP + 0.360), mat_index=0)
    for i in range(3):
        yc = -9.050 - i * 1.400
        add_box_bm(bm_m, (8.750, yc - 0.520, C.H_TOP + 0.363), (10.950, yc + 0.520, C.H_TOP + 1.420), bevel_r=0.015, mat_index=1)
        # Top exhaust fan shroud ring on each chiller
        add_cyl_bm(bm_m, (9.850, yc, C.H_TOP + 1.420), (9.850, yc, C.H_TOP + 1.480), 0.36, 0.34, seg=18, mat_index=0)
    create_mesh_object("Gate1B_RoofMech_Chillers", bm_m, [mat_trim, mat_metal], col, uv_scale=0.5)
    names.append("Gate1B_RoofMech_Chillers")

    # 2D. Rooftop Perimeter Maintenance Safety Handrail (inset inside flat roof, routed cleanly around penthouse & chillers!)
    bm_rf = bmesh.new()
    rx0, rx1 = C.X_W + 1.050, C.X_E - 1.050   # -2.003 .. +10.810 (clear of 0.95 m rim!)
    rx_ch = 8.150                             # clears SE chiller plinth X_min=8.400 by 25 cm!
    ry0, ry1 = C.Y_S + 1.050, 2.100           # north rail set back to Y=2.10 so 100% hidden from street eye height!
    z_top = C.H_TOP + 1.050
    z_mid = C.H_TOP + 0.560
    # Continuous perimeter rail terminating cleanly at penthouse North wall and chiller plinth South-West corner
    rail_loop = [
        (rx1, -4.550),
        (rx1, ry1),
        (rx0, ry1),
        (rx0, ry0),
        (rx_ch, ry0),
        (rx_ch, -8.100),
    ]
    _add_pipe_run_bm(bm_rf, [(p[0], p[1], z_top) for p in rail_loop], 0.022, seg=10)
    _add_pipe_run_bm(bm_rf, [(p[0], p[1], z_mid) for p in rail_loop], 0.016, seg=10)
    # Posts along the loop
    post_pts = [
        (rx1, -4.550), (rx1, -1.00), (rx1, ry1),
        (6.80, ry1), (2.40, ry1), (rx0, ry1),
        (rx0, -1.00), (rx0, -5.00), (rx0, -9.00), (rx0, ry0),
        (2.40, ry0), (5.50, ry0), (rx_ch, ry0),
        (rx_ch, -10.20), (rx_ch, -8.100),
    ]
    for px, py in post_pts:
        add_cyl_bm(bm_rf, (px, py, C.H_TOP + GAP), (px, py, z_top), 0.018, 0.018, seg=10)
    create_mesh_object("Gate1B_Roof_SafetyRail", bm_rf, [mat_metal], col, uv_scale=1.0)
    names.append("Gate1B_Roof_SafetyRail")
    return names


# =============================================================================
# 3. 3F STEPPED-TRUNCATION RED-WOOD BALCONY + 3-TIER RAILING + PLANTER BOX
# =============================================================================
def build_3f_balcony_and_railings(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[str]:
    names: list[str] = []
    mat_wood = pal["clay_wood_clap"]
    mat_trim = pal["clay_trim"]
    mat_metal = pal["clay_metal"]
    mat_slab = pal["clay_slab"]

    bx1 = C.BOX3F_X1                # -0.619
    cx1, cy1 = C.BOX3F_CHAMF1       # (-2.350, 6.044)
    cx2, cy2 = C.BOX3F_CHAMF2       # (-4.203, 4.000)
    ys3 = C.Y_BAL3_S                # -6.670 (stops flush at Dance Studio North wall!)
    y_loft_n = C.Y0_3F + GAP        # 5.197 (+3 mm north of 3F loft north wall 5.194)
    x_loft_w = C.LOFT3F_X0 - GAP    # -0.760 (-3 mm west of 3F loft cheek -0.757)
    y_main_n = C.Y_N + GAP          # 3.847 (+3 mm north of NW solid wall 3.844)
    x_main_w = C.X_W - GAP          # -3.056 (-3 mm west of 3F west wall -3.053)

    # 3A. Cantilevered 3F Balcony Soffit Slab (Z = 5.940..6.058, notched strictly around 3F loft!)
    soffit_poly = [
        (bx1, y_loft_n),
        (bx1, cy1),
        (cx1, cy1),
        (cx2, cy2),
        (cx2, ys3),
        (x_main_w, ys3),
        (x_main_w, y_main_n),
        (x_loft_w, y_main_n),
        (x_loft_w, y_loft_n),
    ]
    add_prism_z("Gate1B_3F_BalcSoffit", soffit_poly, 5.940, 6.058, mat_trim, col, uv_scale=0.35)
    names.append("Gate1B_3F_BalcSoffit")

    # 3B. Walkable Inner 3F Terrace Deck (Z = 6.061..6.198, strictly inset 16.5 cm inside parapet!)
    par_t = 0.160
    outer_path_3f = [
        (bx1, y_loft_n),
        (bx1, cy1),
        (cx1, cy1),
        (cx2, cy2),
        (cx2, ys3),
        (x_main_w, ys3),
    ]
    in_deck = _offset_open_polyline_left(outer_path_3f, par_t + 0.012)
    # Close inner terrace floor polygon cleanly (in_deck[0][0]=-0.791 is already 3.4 cm west of loft cheek -0.757 -> straight edge!)
    deck_poly_3f = [
        (in_deck[0][0], y_main_n + 0.004),
        in_deck[1],
        in_deck[2],
        in_deck[3],
        in_deck[4],
        (x_main_w - 0.004, in_deck[5][1]),
        (x_main_w - 0.004, y_main_n + 0.004),
    ]
    add_prism_z("Gate1B_3F_BalcInnerDeck", deck_poly_3f, 6.061, 6.198, mat_slab, col, uv_scale=0.35)
    names.append("Gate1B_3F_BalcInnerDeck")

    # 3C. 11 Real 3D Beveled Shiplap/Clapboard Planks (Z = 6.061..7.200)
    bm_clap3 = bmesh.new()
    n_planks = 11
    z_c0, z_c1 = 6.061, C.BALC3F_CLAP_Z1  # 6.061..7.200
    ph = (z_c1 - z_c0) / n_planks
    for pi in range(n_planks):
        pz0 = z_c0 + pi * ph + 0.002
        pz1 = z_c0 + (pi + 1) * ph - 0.006  # crisp 8 mm shadow reveal between courses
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

    # 3D. Metal Parapet Coping Cap (Z = 7.202..7.236, proud +1.2 cm)
    bm_cap3 = bmesh.new()
    _add_rect_ribbon_bm(bm_cap3, outer_path_3f, par_t + 0.012, 7.202, 7.236, outer_expand=0.012, mat_index=0)
    create_mesh_object("Gate1B_3F_BalcCoping", bm_cap3, [mat_metal], col, uv_scale=0.5)
    names.append("Gate1B_3F_BalcCoping")

    # 3E. 2F Tapered Structural Corner Corbel supporting 3F NW Balcony Soffit
    corbel_yz = [
        (C.Y_N + GAP, 5.480),
        (4.350, 5.480),
        (4.820, 5.937),
        (C.Y_N + GAP, 5.937),
    ]
    add_prism_x("Gate1B_3F_CornerBracket", -2.960, -2.360, corbel_yz, mat_trim, col, uv_scale=0.35)
    names.append("Gate1B_3F_CornerBracket")

    # 3F. 3-Tier Horizontal Metal Railings (Z = 7.280, 7.450, 7.620) + Cylindrical Vertical Stanchions
    bm_rail3 = bmesh.new()
    rail_cl = _offset_open_polyline_left(outer_path_3f, 0.080)  # centerline of parapet
    # Pull terminal ends 1.2 cm off LoftNorth (Y=5.194) and West wall (X=-3.053) so zero pipe/post clips walls!
    rail_pipe_cl = list(rail_cl)
    rail_pipe_cl[0] = (rail_cl[0][0], C.Y0_3F + 0.015)
    rail_pipe_cl[-1] = (C.X_W - 0.015, rail_cl[-1][1])
    for rz in C.BALC3F_RAIL_ZS:
        r_bar = 0.022 if rz > 7.55 else 0.017
        _add_pipe_run_bm(bm_rail3, [(p[0], p[1], rz) for p in rail_pipe_cl], r_bar, seg=12)

    # Vertical stanchion posts (terminal posts inset 4.6 cm from walls so 3.2 cm baseplates never clip walls!)
    stanchions_3f = list(rail_cl[1:-1])
    stanchions_3f.append((rail_cl[0][0], C.Y0_3F + 0.048))
    stanchions_3f.append((C.X_W - 0.048, rail_cl[-1][1]))
    # Add North mid post, Chamfer mid post, and West intermediate posts
    stanchions_3f.append((0.5 * (rail_cl[1][0] + rail_cl[2][0]), rail_cl[1][1]))
    stanchions_3f.append((0.5 * (rail_cl[2][0] + rail_cl[3][0]), 0.5 * (rail_cl[2][1] + rail_cl[3][1])))
    for wy in (2.00, 0.00, -2.00, -4.00, -5.50):
        stanchions_3f.append((rail_cl[3][0], wy))

    z_pbot = 7.238
    z_ptop = C.BALC3F_RAIL_ZS[-1] + 0.022
    for sx, sy in stanchions_3f:
        add_box_bm(bm_rail3, (sx - 0.032, sy - 0.032, z_pbot), (sx + 0.032, sy + 0.032, z_pbot + 0.014))
        add_cyl_bm(bm_rail3, (sx, sy, z_pbot + 0.012), (sx, sy, z_ptop), 0.018, 0.018, seg=12)
    create_mesh_object("Gate1B_3F_Railings", bm_rail3, [mat_metal], col, uv_scale=1.0)
    names.append("Gate1B_3F_Railings")

    # 3G. 3F West Chamfer Timber Planter Box (pure white model, hollow trough, ZERO foliage!)
    # Shifted forward to align cleanly right south of new 3F West bend c3y2 = 4.344!
    bm_pl = bmesh.new()
    px0, px1 = C.X_BAL_W - 0.210, C.X_BAL_W - 0.016   # -4.413..-4.219 (clear of clapboard & coping!)
    py0, py1 = 3.450, 4.260
    pz0, pz1 = 7.080, 7.520
    wt = 0.028
    # Bottom & 4 wooden trough walls
    add_box_bm(bm_pl, (px0, py0, pz0), (px1, py1, pz0 + wt))
    add_box_bm(bm_pl, (px0, py0, pz0 + wt), (px0 + wt, py1, pz1))
    add_box_bm(bm_pl, (px1 - wt, py0, pz0 + wt), (px1, py1, pz1))
    add_box_bm(bm_pl, (px0 + wt, py0, pz0 + wt), (px1 - wt, py0 + wt, pz1))
    add_box_bm(bm_pl, (px0 + wt, py1 - wt, pz0 + wt), (px1 - wt, py1, pz1))
    # Two subtle L-hook brackets mounting cleanly under bottom to West parapet
    for by in (3.62, 4.10):
        add_box_bm(bm_pl, (px1, by - 0.025, 7.12), (C.X_BAL_W - 0.003, by + 0.025, 7.16))
    create_mesh_object("Gate1B_3F_PlanterBox", bm_pl, [mat_trim], col, uv_scale=0.5)
    names.append("Gate1B_3F_PlanterBox")
    return names


# =============================================================================
# 4. 2F RED-WOOD BALCONY + INVERTED-E FRAME + 4 CALIBRATED SCONCES + 3 PENDANTS
# =============================================================================
def build_2f_balcony_eframe_lamps(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[str]:
    names: list[str] = []
    mat_wood = pal["clay_wood_clap"]
    mat_trim = pal["clay_trim"]
    mat_metal = pal["clay_metal"]
    mat_slab = pal["clay_slab"]
    mat_dark = pal["clay_recess"]

    x_east2 = C.F2_BALC_EAST_X      # +3.850 (continuous across 1F corridor!)
    c2x1, c2y1 = C.F2_CHAMF1        # (-2.400, 4.624)
    c2x2, c2y2 = C.F2_CHAMF2        # (-4.203, 3.420)
    ys2 = C.Y_BAL2_S                # -9.456 (truncated flush at Mid Pier 2!)
    y_n_cl = C.Y_N + 0.004          # 3.848
    x_w_cl = C.X_W - 0.004          # -3.057
    x_e_cl = C.X_E_OUT - 0.012      # -3.515 (stops cleanly outside Mid Pier 2 & coping!)
    par_t = 0.160

    # 4A. 2F Balcony Outer Clapboard Parapet: 12 Real 3D Beveled Shiplap Planks (Z = 2.874..4.118)
    # Wraps full height continuously above bottom drip trim (2.853..2.872, clears 1F CorrPier_E Z<=2.850!)
    outer_path_2f = [
        (x_east2, y_n_cl),
        (x_east2, c2y1),
        (c2x1, c2y1),
        (c2x2, c2y2),
        (c2x2, ys2),
        (x_e_cl, ys2),
    ]
    bm_clap2 = bmesh.new()
    n_planks = 12
    z_c0, z_c1 = 2.874, C.CLAP_Z1  # 2.874..4.118 (above 2.853..2.872 drip trim!)
    ph = (z_c1 - z_c0) / n_planks
    for pi in range(n_planks):
        pz0 = z_c0 + pi * ph + 0.002
        pz1 = z_c0 + (pi + 1) * ph - 0.006  # crisp 8 mm shadow reveal
        _add_beveled_clapboard_course_bm(
            bm_clap2,
            outer_path_2f,
            thickness=par_t,
            z0=pz0,
            z1=pz1,
            bevel_top_in=0.012,
            bevel_bot_in=0.005,
            mat_index=0,
        )
    create_mesh_object("Gate1B_2F_BalcClapboard", bm_clap2, [mat_wood], col, uv_scale=0.65)
    names.append("Gate1B_2F_BalcClapboard")

    # 4B. 2F Balcony Inner Structural Soffit & Walkable Floor Slab (Z = 2.854..3.198)
    # Inset strictly 17.2 cm inside outer clapboard face -> ZERO overlap with planks, E-frame (Z>=3.204), or walls!
    in2 = _offset_open_polyline_left(outer_path_2f, par_t + 0.012)
    soffit_poly_2f = [
        (in2[0][0], y_n_cl + 0.004),
        in2[1],
        in2[2],
        in2[3],
        in2[4],
        (x_e_cl, in2[5][1]),
        (x_w_cl, in2[5][1]),
        (x_w_cl, y_n_cl + 0.004),
    ]
    add_prism_z("Gate1B_2F_BalcInnerSlab", soffit_poly_2f, 2.854, 3.198, mat_slab, col, uv_scale=0.35)
    names.append("Gate1B_2F_BalcInnerSlab")

    # 4C. 2F Balcony Top Metal Coping Cap (Z = 4.120..4.152) & Bottom Drip Trim (Z = 2.853..2.872 -> clears 1F CorrPier Z=2.850!)
    bm_cap2 = bmesh.new()
    _add_rect_ribbon_bm(bm_cap2, outer_path_2f, par_t + 0.012, 4.120, 4.152, outer_expand=0.014, mat_index=0)
    _add_rect_ribbon_bm(bm_cap2, outer_path_2f, par_t, 2.853, 2.872, outer_expand=0.004, mat_index=1)
    create_mesh_object("Gate1B_2F_BalcCoping", bm_cap2, [mat_trim, mat_metal], col, uv_scale=0.5)
    names.append("Gate1B_2F_BalcCoping")

    # 4D. v41 Extended Dry-Cleaner 1-2F Belt (X in [3.854, 11.860], Y in [3.858, 4.344 = Y_N + 0.50 m])
    # Built with 12 real 3D beveled shiplap courses + solid backing core + top coping & bottom drip trim!
    # Strictly +3 mm clear of Step 3 P21Skin (Y_max = 3.855), +3 mm above 1F CorrPier_E (Z<=2.850), & +4 mm east of 2F balcony!
    y_dc_front = C.Y_CLEAN_BELT      # 4.344 m
    y_dc_back = 3.858                # +3 mm clear of P21Skin
    dc_thick = y_dc_front - y_dc_back
    bm_dcw = bmesh.new()
    dc_path = [(C.X_E, y_dc_front), (x_east2 + 0.018, y_dc_front)]  # +4 mm clear of 2F BalcCoping (+14 mm expand)!
    for pi in range(n_planks):
        pz0 = z_c0 + pi * ph + 0.002
        pz1 = z_c0 + (pi + 1) * ph - 0.006
        _add_beveled_clapboard_course_bm(
            bm_dcw,
            dc_path,
            thickness=dc_thick,
            z0=pz0,
            z1=pz1,
            bevel_top_in=0.012,
            bevel_bot_in=0.005,
            mat_index=0,
        )
    # Matching top coping & bottom drip trim on Dry Cleaner extended belt (flush height with 2F balcony!)
    _add_rect_ribbon_bm(bm_dcw, dc_path, dc_thick, 4.120, 4.152, outer_expand=0.012, mat_index=1)
    _add_rect_ribbon_bm(bm_dcw, dc_path, dc_thick, 2.853, 2.872, outer_expand=0.004, mat_index=2)
    create_mesh_object("Gate1B_2F_DryCleanerWoodStrip", bm_dcw, [mat_wood, mat_trim, mat_metal], col, uv_scale=0.65)
    names.append("Gate1B_2F_DryCleanerWoodStrip")

    # 4E. 2F West Unified Inverted-E Structural Frame (Bays 1-2 only, stops flush at Mid Pier 2 Y=-9.756!)
    # Under v41 coplanar 45-deg chamfer (-3.053,4.994)->(-4.203,3.844), chamfer clears NW column by +70 cm -> full square NW column!
    bm_ef = bmesh.new()
    # Top continuous horizontal beam across Bays 1-2
    add_box_bm(bm_ef, (C.X_E_OUT, C.PIER_MID2_Y[0], 5.250), (x_w_cl, C.Y_N, 5.936))
    # NW Corner Column (full 60 cm square, zero clash with coplanar chamfer!)
    add_box_bm(bm_ef, (C.X_E_OUT, C.PIER_NW_Y[0], 3.204), (x_w_cl, C.PIER_NW_Y[1], 5.248))
    # Mid Pier 1 (50 cm, 0010 south wall / Kutsuya end)
    add_box_bm(bm_ef, (C.X_E_OUT, C.PIER_MID1_Y[0], 3.204), (x_w_cl, C.PIER_MID1_Y[1], 5.248))
    # Mid Pier 2 (50 cm, Hon end / Bay 3 transition)
    add_box_bm(bm_ef, (C.X_E_OUT, C.PIER_MID2_Y[0], 3.204), (x_w_cl, C.PIER_MID2_Y[1], 5.248))
    create_mesh_object("Gate1B_2F_WestInvertedEFrame", bm_ef, [mat_trim], col, uv_scale=0.35)
    names.append("Gate1B_2F_WestInvertedEFrame")

    # 4F. 2F Front 4 Hemispherical Wall Sconces (CALIBRATED to 00319.jpg glow peaks over Pet Shop!)
    # WALL_LAMP_XS = (2.080, 0.780, -0.520, -1.820), equal 1.30 m spacing, Z_bot=3.005..3.150!
    r_bowl = 0.145
    h_bowl = 0.145
    y_wall = c2y1 + 0.004  # 4.628 (+4 mm clear of clapboard)
    y_ctr = y_wall + 0.148
    z_bot = 3.005
    for idx, lx in enumerate(C.WALL_LAMP_XS):
        bm_s = bmesh.new()
        # Wall mounting backplate & arm
        add_cyl_bm(bm_s, (lx, y_wall, z_bot + 0.068), (lx, y_wall + 0.018, z_bot + 0.068), 0.064, 0.060, seg=20, mat_index=0)
        add_cyl_bm(bm_s, (lx, y_wall + 0.016, z_bot + 0.068), (lx, y_ctr - 0.040, z_bot + 0.068), 0.026, 0.024, seg=14, mat_index=0)
        # Smooth 10-ring hemisphere hood dome
        n_rings = 10
        for ri in range(n_rings):
            a0 = (math.pi * 0.5) * (ri / float(n_rings))
            a1 = (math.pi * 0.5) * ((ri + 1) / float(n_rings))
            za = z_bot + h_bowl * math.sin(a0)
            zb = z_bot + h_bowl * math.sin(a1)
            ra = max(0.014, r_bowl * math.cos(a0))
            rb = max(0.006, r_bowl * math.cos(a1))
            add_cyl_bm(bm_s, (lx, y_ctr, za), (lx, y_ctr, zb), ra, rb, seg=24, mat_index=0, cap_ends=(ri == n_rings - 1))
        # Rolled rim lip & lower opal bulb dome
        add_cyl_bm(bm_s, (lx, y_ctr, z_bot - 0.006), (lx, y_ctr, z_bot + 0.008), r_bowl * 1.03, r_bowl * 1.00, seg=24, mat_index=0)
        add_cyl_bm(bm_s, (lx, y_ctr, z_bot - 0.026), (lx, y_ctr, z_bot - 0.004), r_bowl * 0.45, r_bowl * 0.78, seg=20, mat_index=1)
        s_name = f"Gate1B_2F_WallSconce_{idx}"
        create_mesh_object(s_name, bm_s, [mat_metal, mat_dark], col, uv_scale=2.0)
        names.append(s_name)

    # 4G. 2F West E-Frame Pendant Lamps (Step 5: front 2 shifted +Y toward NW street mouth, Z=4.55..4.95 matching 00319!)
    x_pend = 0.5 * (C.X_E_OUT + x_w_cl)  # -3.280
    bm_pd = bmesh.new()
    for ly in C.WEST_LAMP_YS:
        add_cyl_bm(bm_pd, (x_pend, ly, 4.980), (x_pend, ly, 5.246), 0.012, 0.012, seg=10, mat_index=1)
        add_cyl_bm(bm_pd, (x_pend, ly, 4.950), (x_pend, ly, 4.985), 0.055, 0.032, seg=16, mat_index=1)
        add_cyl_bm(bm_pd, (x_pend, ly, 4.550), (x_pend, ly, 4.950), 0.088, 0.088, seg=20, mat_index=0)
    create_mesh_object("Gate1B_2F_WestPendantLamps", bm_pd, [mat_metal, mat_dark], col, uv_scale=1.5)
    names.append("Gate1B_2F_WestPendantLamps")
    return names


# =============================================================================
# 5. RAINWATER DRAINAGE SYSTEM + 3F UNDERSIDE CIRCULAR FLOOR-DRAIN FLANGE
# =============================================================================
def build_drainage_system(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[str]:
    names: list[str] = []
    mat_pipe = pal["clay_pipe"]

    # 5A. Upper Loft-Cheek Vertical Downspout (strictly clear of loft cheek X=-0.757, NW wall Y=3.844, & deck Z=6.198!)
    x_hug = C.LOFT3F_X0 - 0.068   # -0.825 (6.8 cm west of cheek, base collar r=5.6 cm -> +1.2 cm clear!)
    y_nw_hug = C.Y_N + 0.060      # +3.904 (+6.0 cm north of NW wall)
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
    # Terrace floor drain shoe collar seated cleanly on Z = 6.202 (+4 mm clear of deck 6.198)
    add_cyl_bm(bm_up, (x_hug, y_nw_hug + 0.240, 6.202), (x_hug, y_nw_hug + 0.240, 6.240), 0.056, 0.044, seg=16)
    create_mesh_object("Gate1B_Drain_UpperLoftCheek", bm_up, [mat_pipe], col, uv_scale=1.0)
    names.append("Gate1B_Drain_UpperLoftCheek")

    # 5B. 3F Underside Circular Floor-Drain Flange at exact v40 (-3.983, 3.920, Z=5.890..5.936)
    fx, fy = C.DRAIN_FLANGE_XY
    bm_fl = bmesh.new()
    add_cyl_bm(bm_fl, (fx, fy, 5.916), (fx, fy, C.DRAIN_FLANGE_Z - 0.004), 0.090, 0.095, seg=24)
    add_cyl_bm(bm_fl, (fx, fy, 5.884), (fx, fy, 5.918), 0.055, 0.065, seg=20)
    create_mesh_object("Gate1B_Drain_3FFlange", bm_fl, [mat_pipe], col, uv_scale=1.0)
    names.append("Gate1B_Drain_3FFlange")

    # 5C. Lower Main Downspout (3F flange -> under 3F soffit -> 2F E corner -> outside 2F chamfer -> 1F NW col -> ground + 1F West branch)
    # Compute exact point 8.5 cm outward normal from 2F chamfer (-2.400, 4.624) -> (-4.203, 3.420) at t=0.52!
    c2a, c2b = C.F2_CHAMF1, C.F2_CHAMF2
    t_ch = 0.52
    px_ch = c2a[0] + t_ch * (c2b[0] - c2a[0])   # -3.3376
    py_ch = c2a[1] + t_ch * (c2b[1] - c2a[1])   # +3.9979
    # Outward normal of chamfer segment (right-hand side of c2a->c2b):
    lnx, lny = _left_norm_2d(c2a, c2b)          # inward normal
    onx, ony = -lnx, -lny                       # outward normal (-0.555, +0.832)
    x_chamf_out = px_ch + onx * 0.112           # strictly clear of chamfer planks & +14 mm coping!
    y_chamf_out = py_ch + ony * 0.112

    x_2f_col = C.X_E_OUT - 0.060                # -3.563 (6 cm west of E-frame outer face -3.503)
    y_2f_col = C.Y_N + 0.060                    # +3.904 (6 cm north of Y_N)
    x_1f_hug = C.X_W - 0.058                    # -3.111 (5.8 cm west of 1F West wall -3.053)
    y_1f_hug = C.Y_N + 0.058                    # +3.902 (5.8 cm north of 1F North wall)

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
    # 1F West horizontal gutter branch heading south above Pet Shop west window (Z = 2.650)
    _add_pipe_run_bm(
        bm_dn,
        [
            (x_1f_hug, y_1f_hug, 2.650),
            (x_1f_hug, C.Y_KUTSU_END + 3.250, 2.650),
        ],
        radius=0.030,
        seg=12,
    )
    create_mesh_object("Gate1B_Drain_LowerDownspout", bm_dn, [mat_pipe], col, uv_scale=1.0)
    names.append("Gate1B_Drain_LowerDownspout")
    return names


# =============================================================================
# 6. 3F STORE SOUTH 65 CM MAINTENANCE BALCONY & 1.10 M SAFETY RAILING
# =============================================================================
def build_south_3f_balcony(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[str]:
    names: list[str] = []
    mat_trim = pal["clay_trim"]
    mat_metal = pal["clay_metal"]

    # Strictly 4 mm clear south of Step 3 Shell_3F_South_Store3FSkin (Y_min = -13.431)!
    y_att = C.Y_S - 0.015       # -13.435
    y_out = C.Y_S - 0.650       # -14.070 (65 cm projection from Y_S)
    x0, x1 = 7.350, 11.680

    add_box("Gate1B_South3F_BalcSlab", (x0, y_out, 6.040), (x1, y_att, 6.185), mat_trim, col)
    names.append("Gate1B_South3F_BalcSlab")

    bm_rs = bmesh.new()
    rx0, rx1 = x0 + 0.050, x1 - 0.050
    ry_out = y_out + 0.050
    ry_in = y_att - 0.032       # -13.467 (3.6 cm south of Store3FSkin -13.431 -> zero post/rail clip!)
    z_top = 7.285               # 1.10 m above 6.185 deck
    z_mid = 6.750
    z_bot = 6.265
    u_pts = [(rx0, ry_in), (rx0, ry_out), (rx1, ry_out), (rx1, ry_in)]
    _add_pipe_run_bm(bm_rs, [(p[0], p[1], z_top) for p in u_pts], 0.022, seg=12)
    _add_pipe_run_bm(bm_rs, [(p[0], p[1], z_mid) for p in u_pts], 0.015, seg=10)
    _add_pipe_run_bm(bm_rs, [(p[0], p[1], z_bot) for p in u_pts], 0.015, seg=10)
    # Corner & intermediate structural posts
    for px, py in [(rx0, ry_in), (rx0, ry_out), (8.45, ry_out), (9.50, ry_out), (10.55, ry_out), (rx1, ry_out), (rx1, ry_in)]:
        add_cyl_bm(bm_rs, (px, py, 6.188), (px, py, z_top), 0.018, 0.018, seg=10)
    # Clean vertical safety balusters along south face (spacing ~0.35 m)
    n_bal = 12
    for bi in range(1, n_bal):
        bx = rx0 + bi * ((rx1 - rx0) / n_bal)
        if any(abs(bx - px) < 0.10 for px in (8.45, 9.50, 10.55)):
            continue
        add_cyl_bm(bm_rs, (bx, ry_out, z_bot), (bx, ry_out, z_top), 0.009, 0.009, seg=8)
    create_mesh_object("Gate1B_South3F_BalcRailing", bm_rs, [mat_metal], col, uv_scale=1.0)
    names.append("Gate1B_South3F_BalcRailing")
    return names


# =============================================================================
# 7. 3F NW SOLID WALL AC OUTDOOR UNIT + CIRCULAR PARABOLIC BS SATELLITE DISH
# =============================================================================
def build_nw_ac_and_dish(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[str]:
    names: list[str] = []
    mat_metal = pal["clay_metal"]
    mat_trim = pal["clay_trim"]
    mat_dark = pal["clay_recess"]

    # 7A. White AC Outdoor Unit on 3F NW Solid North Wall (X in [-1.95, -1.05], Y in [3.848, 4.210], Z in [7.65, 8.45])
    bm_ac = bmesh.new()
    y0_ac = C.Y_N + 0.004  # 3.848 (+4 mm clear of NW solid wall)
    # Wall L-brackets
    for bx in (-1.82, -1.18):
        add_box_bm(bm_ac, (bx - 0.025, y0_ac, 7.520), (bx + 0.025, y0_ac + 0.040, 7.680), mat_index=1)
        add_box_bm(bm_ac, (bx - 0.025, y0_ac + 0.040, 7.610), (bx + 0.025, y0_ac + 0.340, 7.648), mat_index=1)
    # Main beveled chassis
    add_box_bm(bm_ac, (-1.950, y0_ac + 0.025, 7.650), (-1.050, y0_ac + 0.365, 8.450), bevel_r=0.012, mat_index=0)
    # Circular fan grille shroud on North (+Y) face
    fx_ac, fz_ac = -1.360, 8.050
    add_cyl_bm(bm_ac, (fx_ac, y0_ac + 0.362, fz_ac), (fx_ac, y0_ac + 0.382, fz_ac), 0.255, 0.245, seg=24, mat_index=2)
    add_cyl_bm(bm_ac, (fx_ac, y0_ac + 0.380, fz_ac), (fx_ac, y0_ac + 0.390, fz_ac), 0.265, 0.260, seg=24, mat_index=1)
    # Horizontal louver fins over fan & side panel seam
    for li in range(-3, 4):
        lz = fz_ac + li * 0.062
        hw = math.sqrt(max(0.01, 0.245 * 0.245 - (li * 0.062) ** 2))
        add_box_bm(bm_ac, (fx_ac - hw, y0_ac + 0.382, lz - 0.006), (fx_ac + hw, y0_ac + 0.394, lz + 0.006), mat_index=0)
    create_mesh_object("Gate1B_NW_ACUnit", bm_ac, [mat_metal, mat_trim, mat_dark], col, uv_scale=1.0)
    names.append("Gate1B_NW_ACUnit")

    # 7B. Circular Parabolic BS Satellite Dish beside AC unit (centered at (-2.380, 4.114, 8.100))
    bm_ds = bmesh.new()
    dx, dy, dz = -2.380, C.Y_N + 0.270, 8.100
    # Wall mounting flange + horizontal standoff + short vertical mast
    add_box_bm(bm_ds, (dx - 0.055, y0_ac, dz - 0.260), (dx + 0.055, y0_ac + 0.020, dz - 0.140), mat_index=1)
    add_cyl_bm(bm_ds, (dx, y0_ac + 0.018, dz - 0.200), (dx, dy - 0.055, dz - 0.200), 0.020, 0.020, seg=12, mat_index=1)
    add_cyl_bm(bm_ds, (dx, dy - 0.055, dz - 0.220), (dx, dy - 0.055, dz + 0.040), 0.022, 0.022, seg=12, mat_index=1)

    # Tilted parabolic saucer dish (radius 0.285 m, facing slightly West-North-Up like 00018.jpg!)
    dish_dir = Vector((-0.38, 0.82, 0.42)).normalized()
    up_ref = Vector((0.0, 0.0, 1.0))
    u_ax = dish_dir.cross(up_ref).normalized()
    v_ax = dish_dir.cross(u_ax).normalized()
    center = Vector((dx, dy, dz))

    r_dish = 0.285
    depth_dish = 0.068
    n_rad = 6
    n_ang = 24
    rings_f = []
    rings_b = []
    thick = 0.014
    for ri in range(1, n_rad + 1):
        frac = ri / float(n_rad)
        rr = r_dish * frac
        dd = depth_dish * (frac * frac)
        rf, rb = [], []
        for ai in range(n_ang):
            ang = 2.0 * math.pi * ai / n_ang
            pt_f = center + u_ax * (rr * math.cos(ang)) + v_ax * (rr * math.sin(ang)) + dish_dir * dd
            pt_b = pt_f - dish_dir * thick
            rf.append(bm_ds.verts.new(pt_f))
            rb.append(bm_ds.verts.new(pt_b))
        rings_f.append(rf)
        rings_b.append(rb)
    vc_f = bm_ds.verts.new(center)
    vc_b = bm_ds.verts.new(center - dish_dir * thick)
    for ai in range(n_ang):
        na = (ai + 1) % n_ang
        bm_ds.faces.new((vc_f, rings_f[0][ai], rings_f[0][na])).material_index = 0
        bm_ds.faces.new((vc_b, rings_b[0][na], rings_b[0][ai])).material_index = 0
    for ri in range(n_rad - 1):
        for ai in range(n_ang):
            na = (ai + 1) % n_ang
            bm_ds.faces.new((rings_f[ri][ai], rings_f[ri + 1][ai], rings_f[ri + 1][na], rings_f[ri][na])).material_index = 0
            bm_ds.faces.new((rings_b[ri][na], rings_b[ri + 1][na], rings_b[ri + 1][ai], rings_b[ri][ai])).material_index = 0
    # Outer rim lip
    for ai in range(n_ang):
        na = (ai + 1) % n_ang
        bm_ds.faces.new((rings_f[-1][ai], rings_b[-1][ai], rings_b[-1][na], rings_f[-1][na])).material_index = 0
    # LNB feed horn arm protruding forward
    p_lnb0 = center - v_ax * 0.14 + dish_dir * 0.01
    p_lnb1 = center + dish_dir * 0.29 - v_ax * 0.04
    add_cyl_bm(bm_ds, tuple(p_lnb0), tuple(p_lnb1), 0.010, 0.010, seg=8, mat_index=1)
    add_cyl_bm(bm_ds, tuple(p_lnb1 - dish_dir * 0.03), tuple(p_lnb1 + dish_dir * 0.03), 0.028, 0.022, seg=12, mat_index=1)

    create_mesh_object("Gate1B_NW_BSDish", bm_ds, [mat_metal, mat_trim], col, uv_scale=1.5)
    names.append("Gate1B_NW_BSDish")
    return names


# =============================================================================
# 8. 1F STOREFRONT AWNINGS & FASCIA PURE WHITE-MODEL VOLUMES
# =============================================================================
def build_1f_shop_awnings(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[str]:
    names: list[str] = []
    mat_awn = pal["clay_awning"]
    mat_trim = pal["clay_trim"]

    y_n_cl = C.Y_N + 0.004  # 3.848
    x_w_cl = C.X_W - 0.004  # -3.057

    # 8A. Pet Shop North Storefront Beam / Awning Header (X in [-2.620, 2.503], clears CorrPier_W X=2.507!)
    add_box(
        "Gate1B_1F_PetShopCanopy",
        (C.PET_CANOPY_X0, y_n_cl, C.PET_CANOPY_Z0),
        (C.CORR1F_W_PIER_X[0] - 0.004, C.PET_CANOPY_Y1, C.PET_CANOPY_Z1),
        mat_awn,
        col,
        bevel_r=0.006,
    )
    names.append("Gate1B_1F_PetShopCanopy")

    # 8B. Dry Cleaner Unified Fascia Housing + L/R Pillar Trim Volumes (strictly clear of v41 belt Y=4.344 & drip +0.004!)
    bm_dc = bmesh.new()
    add_box_bm(bm_dc, (C.CLEAN_FASCIA_X0, C.Y_CLEAN_BELT + 0.012, C.CLEAN_FASCIA_Z0), (C.CLEAN_FASCIA_X1, C.CLEAN_FASCIA_Y1, C.CLEAN_FASCIA_Z1), bevel_r=0.008, mat_index=0)
    # West & East vertical side frame pillars flanking Dry Cleaner showcase
    add_box_bm(bm_dc, (4.220, y_n_cl, 0.150), (4.456, 3.980, C.CLEAN_FASCIA_Z0 - 0.004), mat_index=1)
    add_box_bm(bm_dc, (11.044, y_n_cl, 0.150), (11.280, 3.980, C.CLEAN_FASCIA_Z0 - 0.004), mat_index=1)
    create_mesh_object("Gate1B_1F_DryCleanerFascia", bm_dc, [mat_awn, mat_trim], col, uv_scale=0.5)
    names.append("Gate1B_1F_DryCleanerFascia")

    # 8C. Step 5 Tucked-In West Side Kutsuya (靴屋) 2.8 m Scalloped Awning + Slim Flush Signboard
    # Awning tucked 100% UNDER 2F balcony soffit (X in [-4.200, -3.480], strictly inside X_BAL_W=-4.203!)
    # Signboard slimmed from 22 cm protruding box to 3.1 cm flush architectural fascia hugging 2F coping (-4.217)!
    bm_kt = bmesh.new()
    x_kt_in = C.X_BAL_W - 0.018    # -4.221 (-4 mm clear of 2F coping -4.217!)
    x_kt_out = C.X_BAL_W - 0.049   # -4.252 (slim 3.1 cm flush signboard, pulled back 75 cm from -5.003!)
    add_box_bm(bm_kt, (x_kt_out, C.Y_KUTSU_END, 2.750), (x_kt_in, C.Y_KUTSU_END + 3.200, 4.550), bevel_r=0.005, mat_index=1)
    # Sloped scalloped canopy tucked strictly inside X_BAL_W = -4.203 under 2F balcony soffit (Z <= 2.740 < 2.853)
    _add_sloped_awning_bm(
        bm_kt,
        x_back=-3.480,
        x_front=-4.200,
        y0=C.Y_KUTSU_END + 0.200,
        y1=C.Y_KUTSU_END + 3.000,
        z_back=2.740,
        z_front=2.340,
        thickness=0.042,
        valance_drop=0.105,
        scallop_count=10,
        mat_index=0,
    )
    # Clean under-balcony structural hanger struts tying Kutsuya awning back to 1F West wall (Z = 2.755..2.825)
    for sy in (C.Y_KUTSU_END + 0.350, C.Y_KUTSU_END + 2.850):
        add_box_bm(bm_kt, (-3.480, sy - 0.025, 2.755), (x_w_cl, sy + 0.025, 2.825), mat_index=1)
    create_mesh_object("Gate1B_1F_KutsuyaAwning", bm_kt, [mat_awn, mat_trim], col, uv_scale=0.5)
    names.append("Gate1B_1F_KutsuyaAwning")

    # 8D. Step 5/7 Tucked-In West Side Hon (本) Bookstore 5.5 m Sloped Awning + Slim Signboard + Tucked Books/DVD Blade
    # Step 7 §5.7 exact zero-stretch adjustments:
    #   - S09 Hon signboard extended down to Z=2.650..4.050 (H=1.400 m, 3.714:1); X=[-4.247,-4.212] clears 2F drip (-4.207) by 5 mm!
    #   - S10 Books/DVD blade narrowed to 0.400 m (X=[-4.180,-3.780], H=2.100 m, 0.1905:1); brackets extended to -3.507!
    bm_hn = bmesh.new()
    x_hn_in = C.X_BAL_W - 0.009    # -4.212 (-5 mm clear of 2F BalcCoping drip -4.207, strictly below top coping 4.120!)
    x_hn_out = C.X_BAL_W - 0.044   # -4.247 (slim 3.5 cm flush panel)
    # Slim signboard panel on 2F west balcony face (Y in [-9.106, -3.906], Z in [2.650, 4.050], 5.20 x 1.40 m)
    add_box_bm(bm_hn, (x_hn_out, C.Y_HON_END + 0.350, 2.650), (x_hn_in, C.Y_KUTSU_END - 0.350, 4.050), bevel_r=0.005, mat_index=1)
    # Blue sloped awning tucked strictly inside X_BAL_W = -4.203 under 2F balcony soffit
    _add_sloped_awning_bm(
        bm_hn,
        x_back=-3.480,
        x_front=-4.200,
        y0=C.Y_HON_END + 0.200,
        y1=C.Y_KUTSU_END - 0.200,
        z_back=2.760,
        z_front=2.420,
        thickness=0.042,
        valance_drop=0.085,
        scallop_count=0,
        mat_index=0,
    )
    # Under-balcony mounting struts tying Hon awning cleanly to 1F West wall
    for sy in (C.Y_HON_END + 0.450, -6.500, C.Y_KUTSU_END - 0.450):
        add_box_bm(bm_hn, (-3.480, sy - 0.025, 2.755), (x_w_cl, sy + 0.025, 2.825), mat_index=1)
    # Perpendicular Books/DVD vertical blade sign narrowed to 0.40 m (X in [-4.180, -3.780], Z in [1.600, 3.700])!
    add_box_bm(bm_hn, (-4.180, C.Y_HON_END - 0.220, 1.600), (-3.780, C.Y_HON_END - 0.140, 3.700), bevel_r=0.006, mat_index=1)
    # Two horizontal mounting brackets tying Books/DVD blade cleanly to 2F Mid Pier 2 (X=-3.503 -> -3.507)
    for bz in (3.300, 3.550):
        add_box_bm(bm_hn, (-3.780, C.Y_HON_END - 0.200, bz - 0.020), (C.X_E_OUT - 0.004, C.Y_HON_END - 0.160, bz + 0.020), mat_index=1)
    create_mesh_object("Gate1B_1F_HonBookstoreAwning", bm_hn, [mat_awn, mat_trim], col, uv_scale=0.5)
    names.append("Gate1B_1F_HonBookstoreAwning")
    return names


# =============================================================================
# MASTER GATE 1-B BUILDER ENTRYPOINT
# =============================================================================
def build_v40_gate1b_details(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> dict:
    """Build all Step 4 (Gate 1-B) pure white-model details cleanly on top of Gate 1-A shell."""
    summary = {
        "roof_system": build_roof_system(pal, col),
        "rooftop_penthouse": build_rooftop_penthouse(pal, col),
        "balcony_3f_and_railings": build_3f_balcony_and_railings(pal, col),
        "balcony_2f_eframe_lamps": build_2f_balcony_eframe_lamps(pal, col),
        "drainage_system": build_drainage_system(pal, col),
        "south_3f_balcony": build_south_3f_balcony(pal, col),
        "nw_ac_and_dish": build_nw_ac_and_dish(pal, col),
        "shop_awnings_1f": build_1f_shop_awnings(pal, col),
    }
    total = sum(len(v) for v in summary.values())
    return {
        "detail_object_count": total,
        "groups": summary,
    }
