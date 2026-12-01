"""Builds `Shell_Static` for 2F Meeting Room & Idol Stream Corner (Gate 2 Frozen Main-Building Coordinates).

Locked to `MEETING_STREAM_ROOM_SPEC.md` & `joint_2f_0010_meet_plan.png` (User Approved 2026-11-25):
- +X = East (exterior window wall), +Y = North (exterior window wall), +Z = Up (local Z=0.000m = F2_FLOOR 3.200m).
- Main Span:  X in [6.480, 11.680]m (5.200m) x Y in [-4.680, +3.664]m (8.344m) x Z in [0.000, 2.720]m.
  * North Meeting Zone: Y in [-1.586, +3.664]m (5.250m)
  * SE Stream Zone:     Y in [-4.680, -1.586]m (3.094m)
- SW Entry Alcove: X in [4.820, 6.480]m (1.660m) x Y in [-3.450, -0.910]m (2.540m).
  * North Pantry Wrap Wall: X in [6.360, 6.480]m, Y in [-0.910, +3.664]m (+13mm clear of 0010 Office_Kitchen_wood3 @ 6.347m!)
  * Alcove North Wall:      X in [4.760, 6.3594]m, Y in [-0.910, -0.790]m (+3mm clear of 0010 Office_Kitchen_wall @ -0.787m!)
  * Alcove South Wall:      X in [4.760, 6.3594]m, Y in [-3.570, -3.450]m (+103mm clear of 0010 wood9 @ -3.673m!)
  * SW Corner Inner Wall:   X in [6.360, 6.480]m, Y in [-4.6794, -3.450]m
  * Alcove West Wall:       X in [4.760, 4.820]m, Y in [-3.4494, -0.9106]m (+6.6mm clear of 0010 Corridor wall @ 4.7534m!)
    - Exact Door Opening:   Y in [-3.340, -2.486]m, Z in [0.000, 2.040]m (1:1 aligned with 0010 Office_Corridor_wood10!)
- NE Structural Square Column: X in [11.300, 11.680]m, Y in [3.284, 3.664]m (0.38m x 0.38m).
- Three Exterior Wood-Framed 28-Slat Stereo Venetian Blinds Windows (Z in [1.010, 2.410]m, H = 1.400m):
  * Window #1 (North Y = +3.664m): X in [7.150, 10.750]m (W = 3.60m) -> slats object `Blinds_Slats_Win1`
  * Window #2 (East  X = 11.680m): Y in [-1.250, +3.100]m (W = 4.35m) -> slats object `Blinds_Slats_Win2`
  * Window #3 (East  X = 11.680m): Y in [-4.220, -2.020]m (W = 2.20m) -> slats object `Blinds_Slats_Win3`
"""

from __future__ import annotations

import math
import bpy
import bmesh
from mathutils import Matrix, Vector

from .mesh_utils import (
    apply_clean_normals_and_uvs,
    create_object_from_bmesh,
    ensure_collection,
    link_exclusively,
    make_beveled_box_bm,
    make_cylinder_bm,
)

# Frozen Main-Building Shell Coordinates
WALL_T = 0.180        # Exterior N / E / S wall thickness
IWALL_T = 0.120       # Interior partition wall thickness (Kitchen wrap, Alcove N/S, SW corner)
ALCOVE_W_T = 0.060    # Alcove west wall thickness [4.760, 4.820]

X_MAIN_W = 6.480
X_EAST = 11.680
Y_SOUTH = -4.680
Y_NORTH = 3.664
ROOM_H = 2.720

# SW Entry Alcove
X_ALC_W = 4.820
X_ALC_OUT = 4.760     # +6.6mm clear of 0010 Corridor East wall (4.7534m) & wood10 (4.752m)
X_KIT_OUT = 6.360     # +13mm clear of 0010 Kitchen spice niche wood3 (6.347m)
Y_ALC_N = -0.910      # Wall occupies [-0.910, -0.790] -> +3mm clear of 0010 Office_Kitchen_wall (-0.787m)
Y_ALC_N_OUT = -0.790
Y_ALC_S = -3.450      # Wall occupies [-3.570, -3.450] -> +103mm clear of 0010 Office_Corridor_wood9 (-3.673m)
Y_ALC_S_OUT = -3.570

# NE Structural Column (0.38 x 0.38m)
NE_COL_X0, NE_COL_Y0 = 11.300, 3.284

# SW Corridor Entrance Door on Alcove West Wall (1:1 aligned with 0010 Office_Corridor_wood10!)
DOOR_RO_Y0, DOOR_RO_Y1 = -3.340, -2.486
DOOR_RO_H = 2.040
DOOR_JAMB_T = 0.024
DOOR_CLEAR_Y0 = DOOR_RO_Y0 + DOOR_JAMB_T
DOOR_CLEAR_Y1 = DOOR_RO_Y1 - DOOR_JAMB_T
DOOR_CLEAR_H = DOOR_RO_H - DOOR_JAMB_T

# Three Exterior Windows (pixel-solved from 00623.jpg & BV17 f_060/f_064: Z in [1.102, 2.380]m -> outer wood frame [1.054, 2.428]m!)
WIN_Z0, WIN_Z1 = 1.102, 2.380
WIN1_X0, WIN1_X1 = 7.150, 10.750   # W = 3.60m
WIN2_Y0, WIN2_Y1 = -1.254, 3.120   # W = 4.374m (outer right wood trim ends at Y=-1.302m, leaving 0.27m cream wall before partition!)
WIN3_Y0, WIN3_Y1 = -4.220, -2.080  # W = 2.14m (outer left wood trim at Y=-2.032m, vertically aligned with Gray Radiator!)


def _build_l_slab(
    name: str,
    z0: float,
    z1: float,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    uv_tile_m: float = 2.0,
) -> bpy.types.Object:
    """Build strictly convex-decomposed watertight L-notched floor/ceiling slab (0 concave triangulation bridging!)."""
    # Decompose the L-shape into 4 strictly convex quads sharing vertices along X = X_KIT_OUT & Y = Y_ALC_S_OUT / Y_ALC_N_OUT:
    #   Main South Strip: [X_KIT_OUT, X_E] x [Y_S, Y_ALC_S_OUT]
    #   Main Mid Strip:   [X_KIT_OUT, X_E] x [Y_ALC_S_OUT, Y_ALC_N_OUT]
    #   Main North Strip: [X_KIT_OUT, X_E] x [Y_ALC_N_OUT, Y_N]
    #   SW Alcove Strip:  [X_ALC_OUT, X_KIT_OUT] x [Y_ALC_S_OUT, Y_ALC_N_OUT]
    x0, x1, x2 = X_ALC_OUT, X_KIT_OUT, X_EAST + WALL_T
    y0, y1, y2, y3 = Y_SOUTH - WALL_T, Y_ALC_S_OUT, Y_ALC_N_OUT, Y_NORTH + WALL_T

    bm = bmesh.new()
    vcache: dict[tuple[float, float, float], bmesh.types.BMVert] = {}

    def _v(px: float, py: float, pz: float) -> bmesh.types.BMVert:
        key = (round(px, 6), round(py, 6), round(pz, 6))
        if key not in vcache:
            vcache[key] = bm.verts.new((px, py, pz))
        return vcache[key]

    quads = [
        (x1, x2, y0, y1),  # Main South
        (x1, x2, y1, y2),  # Main Mid
        (x1, x2, y2, y3),  # Main North
        (x0, x1, y1, y2),  # SW Alcove
    ]
    for qx0, qx1, qy0, qy1 in quads:
        # Top face (+Z)
        bm.faces.new((_v(qx0, qy0, z1), _v(qx1, qy0, z1), _v(qx1, qy1, z1), _v(qx0, qy1, z1)))
        # Bottom face (-Z)
        bm.faces.new((_v(qx0, qy1, z0), _v(qx1, qy1, z0), _v(qx1, qy0, z0), _v(qx0, qy0, z0)))

    # Outer perimeter vertical walls (strictly following the 8-vertex CCW boundary, subdivided at shared joints!)
    perim_ccw = [
        (x1, y0), (x2, y0), (x2, y1), (x2, y2), (x2, y3), (x1, y3),
        (x1, y2), (x0, y2), (x0, y1), (x1, y1),
    ]
    n_p = len(perim_ccw)
    for i in range(n_p):
        ax, ay = perim_ccw[i]
        bx, by = perim_ccw[(i + 1) % n_p]
        bm.faces.new((_v(ax, ay, z0), _v(bx, by, z0), _v(bx, by, z1), _v(ax, ay, z1)))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    # Assign exact metric world-space UV0 (U = X / uv_tile_m, V = Y / uv_tile_m -> wood planks run strictly along Y!)
    uv0 = bm.loops.layers.uv.new("UVMap")
    uv1 = bm.loops.layers.uv.new("LightmapUV")
    for f in bm.faces:
        nrm = f.normal
        ax, ay, az = abs(nrm.x), abs(nrm.y), abs(nrm.z)
        for lp in f.loops:
            co = lp.vert.co
            if az >= ax and az >= ay:
                lp[uv0].uv = (co.x / uv_tile_m, co.y / uv_tile_m)
            elif ax >= ay:
                lp[uv0].uv = (co.y / uv_tile_m, co.z / uv_tile_m)
            else:
                lp[uv0].uv = (co.x / uv_tile_m, co.z / uv_tile_m)
            lp[uv1].uv = lp[uv0].uv

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    apply_clean_normals_and_uvs(mesh, sharp_angle_deg=35.0, ensure_uvs=True)

    obj = bpy.data.objects.new(name, mesh)
    link_exclusively(obj, col)
    return obj


def _build_wall_with_opening_x(
    name: str,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
    op_x0: float,
    op_x1: float,
    op_z0: float,
    op_z1: float,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    bm = bmesh.new()
    if op_x0 > x0 + 1e-4:
        make_beveled_box_bm(bm, x0, op_x0, y0, y1, z0, z1, bevel_width=0.0015, bevel_segments=1)
    if x1 > op_x1 + 1e-4:
        make_beveled_box_bm(bm, op_x1, x1, y0, y1, z0, z1, bevel_width=0.0015, bevel_segments=1)
    if op_z0 > z0 + 1e-4:
        make_beveled_box_bm(bm, op_x0 + 0.0002, op_x1 - 0.0002, y0, y1, z0, op_z0, bevel_width=0.0015, bevel_segments=1)
    if z1 > op_z1 + 1e-4:
        make_beveled_box_bm(bm, op_x0 + 0.0002, op_x1 - 0.0002, y0, y1, op_z1, z1, bevel_width=0.0015, bevel_segments=1)
    return create_object_from_bmesh(name, bm, [mat], col, reset_bottom_center=False)


def _build_wall_with_multi_openings_y(
    name: str,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
    openings: list[tuple[float, float, float, float]],
    mat: bpy.types.Material,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    bm = bmesh.new()
    ops_sorted = sorted(openings, key=lambda t: t[0])
    cur_y = y0
    for op_y0, op_y1, op_z0, op_z1 in ops_sorted:
        if op_y0 > cur_y + 1e-4:
            make_beveled_box_bm(bm, x0, x1, cur_y, op_y0, z0, z1, bevel_width=0.0015, bevel_segments=1)
        if op_z0 > z0 + 1e-4:
            make_beveled_box_bm(bm, x0, x1, op_y0 + 0.0002, op_y1 - 0.0002, z0, op_z0, bevel_width=0.0015, bevel_segments=1)
        if z1 > op_z1 + 1e-4:
            make_beveled_box_bm(bm, x0, x1, op_y0 + 0.0002, op_y1 - 0.0002, op_z1, z1, bevel_width=0.0015, bevel_segments=1)
        cur_y = op_y1 + 0.0002
    if y1 > cur_y + 1e-4:
        make_beveled_box_bm(bm, x0, x1, cur_y, y1, z0, z1, bevel_width=0.0015, bevel_segments=1)
    return create_object_from_bmesh(name, bm, [mat], col, reset_bottom_center=False)


def _build_continuous_mitered_baseboard(
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Build continuous 45° mitered wood baseboard wrapping the entire L-shaped interior perimeter & NE column."""
    w_off = 0.0008
    z_bot = 0.0006
    h = 0.0800
    t = 0.0120
    bev = 0.0025
    casing_pad = 0.046  # stops cleanly before SW door interior casing

    # Clockwise interior perimeter so right-hand normal (d.y, -d.x) points strictly INTO the room!
    pts_2d = [
        Vector((X_ALC_W + w_off, DOOR_RO_Y1 + casing_pad)),   # 0: Start just North of SW door casing
        Vector((X_ALC_W + w_off, Y_ALC_N - w_off)),           # 1: Alcove NW inside corner
        Vector((X_MAIN_W + w_off, Y_ALC_N - w_off)),          # 2: Pantry SE convex corner (f_008!)
        Vector((X_MAIN_W + w_off, Y_NORTH - w_off)),          # 3: Main NW inside corner
        Vector((NE_COL_X0 - w_off, Y_NORTH - w_off)),         # 4: NE column west inside corner
        Vector((NE_COL_X0 - w_off, NE_COL_Y0 - w_off)),       # 5: NE column SW convex corner
        Vector((X_EAST - w_off, NE_COL_Y0 - w_off)),          # 6: East wall north inside corner
        Vector((X_EAST - w_off, Y_SOUTH + w_off)),            # 7: SE inside corner
        Vector((X_MAIN_W + w_off, Y_SOUTH + w_off)),          # 8: Main SW inside corner
        Vector((X_MAIN_W + w_off, Y_ALC_S + w_off)),          # 9: Alcove SE convex corner
        Vector((X_ALC_W + w_off, Y_ALC_S + w_off)),           # 10: Alcove SW inside corner
        Vector((X_ALC_W + w_off, DOOR_RO_Y0 - casing_pad)),   # 11: End just South of SW door casing
    ]

    prof = [
        (0.0, z_bot),
        (t, z_bot),
        (t, z_bot + h - bev),
        (t - bev, z_bot + h),
        (0.0, z_bot + h),
    ]

    n_pts = len(pts_2d)
    seg_in_normals = []
    for i in range(n_pts - 1):
        d = (pts_2d[i + 1] - pts_2d[i]).normalized()
        seg_in_normals.append(Vector((d.y, -d.x)))

    miter_vecs: list[Vector] = []
    for i in range(n_pts):
        if i == 0:
            miter_vecs.append(seg_in_normals[0])
        elif i == n_pts - 1:
            miter_vecs.append(seg_in_normals[-1])
        else:
            n0 = seg_in_normals[i - 1]
            n1 = seg_in_normals[i]
            bis = n0 + n1
            if bis.length < 1e-5:
                miter_vecs.append(n1)
            else:
                bis_dir = bis.normalized()
                miter_vecs.append(bis_dir * (1.0 / bis_dir.dot(n1)))

    bm = bmesh.new()
    rings = []
    for i, p in enumerate(pts_2d):
        mv = miter_vecs[i]
        rings.append([bm.verts.new(((p + mv * off).x, (p + mv * off).y, zv)) for off, zv in prof])

    n_prof = len(prof)
    for i in range(n_pts - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(n_prof):
            kn = (k + 1) % n_prof
            bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))

    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return create_object_from_bmesh("Shell_Baseboard", bm, [pal["wood_trim"]], col, reset_bottom_center=False)


def _build_sw_door(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> bpy.types.Object:
    """Build SW entry door frame, casing, leaf & interior lever strictly within X >= 4.762m (0 touch with 0010 wood10!)."""
    bm = bmesh.new()
    x_j0 = X_ALC_OUT + 0.0020  # 4.762m -> +10mm clear of 0010 wood10 (4.752m) & Corridor wall (4.7534m)!
    x_j1 = X_ALC_W + 0.0010    # 4.821m
    jy0, jy1 = DOOR_RO_Y0 + 0.0008, DOOR_RO_Y1 - 0.0008
    jz1 = DOOR_RO_H - 0.0008

    # Recessed wooden jambs & header inside alcove west wall thickness
    make_beveled_box_bm(bm, x_j0, x_j1, jy0, DOOR_CLEAR_Y0, 0.0006, jz1, bevel_width=0.002, mat_index=0)
    make_beveled_box_bm(bm, x_j0, x_j1, DOOR_CLEAR_Y1, jy1, 0.0006, jz1, bevel_width=0.002, mat_index=0)
    make_beveled_box_bm(
        bm, x_j0, x_j1, DOOR_CLEAR_Y0 + 0.0002, DOOR_CLEAR_Y1 - 0.0002, DOOR_CLEAR_H, jz1, bevel_width=0.002, mat_index=0
    )

    # Interior proud wood casing on East face (X in [4.8208, 4.832])
    trim_w = 0.042
    xt0, xt1 = X_ALC_W + 0.0008, X_ALC_W + 0.0120
    make_beveled_box_bm(bm, xt0, xt1, DOOR_RO_Y0 - trim_w, DOOR_RO_Y0, 0.0006, DOOR_RO_H + trim_w, bevel_width=0.002, mat_index=0)
    make_beveled_box_bm(bm, xt0, xt1, DOOR_RO_Y1, DOOR_RO_Y1 + trim_w, 0.0006, DOOR_RO_H + trim_w, bevel_width=0.002, mat_index=0)
    make_beveled_box_bm(
        bm, xt0, xt1, DOOR_RO_Y0 + 0.0002, DOOR_RO_Y1 - 0.0002, DOOR_RO_H, DOOR_RO_H + trim_w, bevel_width=0.002, mat_index=0
    )

    # Solid wooden door leaf strictly inside X in [4.772, 4.808]m (closed flush with 0010 wood10 alignment!)
    xl0, xl1 = 4.772, 4.808
    make_beveled_box_bm(
        bm, xl0, xl1, DOOR_CLEAR_Y0 + 0.003, DOOR_CLEAR_Y1 - 0.003, 0.004, DOOR_CLEAR_H - 0.003,
        bevel_width=0.003, bevel_segments=2, mat_index=1
    )
    # Subtle horizontal brushed aluminum trim inlays on interior face
    for strip_z in (0.50, 1.00, 1.50):
        make_beveled_box_bm(
            bm, xl1 + 0.0002, xl1 + 0.0030, DOOR_CLEAR_Y0 + 0.06, DOOR_CLEAR_Y1 - 0.06, strip_z, strip_z + 0.008,
            bevel_width=0.001, mat_index=2
        )

    # Interior lever handle strictly on +X side (X in [4.808, 4.856]m -> ZERO intrusion into X < 4.758m!)
    hy, hz = DOOR_CLEAR_Y1 - 0.110, 0.990
    make_cylinder_bm(bm, 0.025, 0.025, 0.010, center=(xl1 + 0.005, hy, hz), segments=24, bevel_caps=0.0015, mat_index=2, rot_euler=(0, math.pi / 2, 0))
    make_cylinder_bm(bm, 0.0085, 0.0085, 0.036, center=(xl1 + 0.024, hy, hz), segments=18, bevel_caps=0.001, mat_index=2, rot_euler=(0, math.pi / 2, 0))
    make_beveled_box_bm(bm, xl1 + 0.036, xl1 + 0.049, hy - 0.118, hy + 0.012, hz - 0.009, hz + 0.009, bevel_width=0.003, bevel_segments=2, mat_index=2)

    return create_object_from_bmesh(
        "Shell_Door_SW",
        bm,
        [pal["wood_trim"], pal["door_panel"], pal["metal_silver"]],
        col,
        reset_bottom_center=False,
    )


def _build_pantry_poster_board(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> bpy.types.Object:
    """Frameless thin glossy idol promotional poster taped flush on Pantry East wall (`X = 6.480m`, `BV17 f_015.png`!)."""
    bm = bmesh.new()
    x_back = X_MAIN_W + 0.0008
    x_front = x_back + 0.0015  # 1.5mm sleek frameless glossy paper poster!
    y0, y1 = 0.680, 1.320
    z0, z1 = 1.140, 1.980

    # Thin paper sheet solid backing (mat_index = 0 -> paper_white edge)
    make_beveled_box_bm(bm, x_back, x_front - 0.0002, y0, y1, z0, z1, bevel_width=0.0003, bevel_segments=1, mat_index=0)

    # Dedicated UV-mapped front glossy poster graphic quad facing +X (mat_index = 1 -> `poster_glossy` Region C!)
    uv0 = bm.loops.layers.uv.new("UVMap")
    uv1 = bm.loops.layers.uv.new("LightmapUV")
    xp = x_front
    v0 = bm.verts.new((xp, y0 + 0.0005, z0 + 0.0005))
    v1 = bm.verts.new((xp, y1 - 0.0005, z0 + 0.0005))
    v2 = bm.verts.new((xp, y1 - 0.0005, z1 - 0.0005))
    v3 = bm.verts.new((xp, y0 + 0.0005, z1 - 0.0005))
    f_art = bm.faces.new((v0, v1, v2, v3))
    f_art.material_index = 1
    f_art.smooth = False
    u0, u1 = 32.0 / 2048.0, 992.0 / 2048.0
    v_bot, v_top = 32.0 / 2048.0, 992.0 / 2048.0
    for lp, uvc in zip(f_art.loops, [(u0, v_bot), (u1, v_bot), (u1, v_top), (u0, v_top)]):
        lp[uv0].uv = uvc
        lp[uv1].uv = uvc

    for f in bm.faces:
        if f is f_art:
            continue
        for lp in f.loops:
            co = lp.vert.co
            lp[uv0].uv = (co.y * 0.5, co.z * 0.5)
            lp[uv1].uv = lp[uv0].uv

    bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f is not f_art])
    return create_object_from_bmesh(
        "Shell_PosterBoard_NW",
        bm,
        [pal["paper_white"], pal["poster_glossy"]],
        col,
        reset_bottom_center=False,
    )


def _build_ceiling_disc_light(
    name: str,
    cx: float,
    cy: float,
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Build frameless 0.92m gently-convex semi-translucent milky-white acrylic ceiling disc lamp (00623.jpg!)."""
    bm = bmesh.new()
    uv0 = bm.loops.layers.uv.new("UVMap")
    uv1 = bm.loops.layers.uv.new("LightmapUV")

    z_top = ROOM_H - 0.0008
    segs = 72
    r_disc = 0.500  # Diameter = 1.00m frameless soft white disc clearly visible at top of 00623!
    dome_steps = 10
    dome_drop = 0.046

    # Convex smooth milky-white acrylic lens tapering to a whisper-thin feathered edge flush against ceiling
    dome_rings: list[list[bmesh.types.BMVert]] = []
    ring_t_vals: list[float] = []
    for s in range(1, dome_steps + 1):
        t = s / dome_steps
        ring_t_vals.append(t)
        r = r_disc * t
        # Smooth ellipsoid-cosine convex drop (zero harsh rim step!)
        z = z_top - dome_drop * (math.cos(0.5 * math.pi * t) ** 0.72) - (0.003 * (1.0 - t))
        if s == dome_steps:
            z = z_top - 0.0025
        dome_rings.append([
            bm.verts.new((cx + r * math.cos(2.0 * math.pi * k / segs), cy + r * math.sin(2.0 * math.pi * k / segs), z))
            for k in range(segs)
        ])

    # Top closing ring flush with ceiling so mesh is watertight
    top_ring = [
        bm.verts.new((cx + r_disc * math.cos(2.0 * math.pi * k / segs), cy + r_disc * math.sin(2.0 * math.pi * k / segs), z_top))
        for k in range(segs)
    ]

    v_center = bm.verts.new((cx, cy, z_top - dome_drop - 0.003))
    v_top_c = bm.verts.new((cx, cy, z_top))

    def _set_uv(face: bmesh.types.BMFace, ts: list[float]) -> None:
        for lp, tv in zip(face.loops, ts):
            lp[uv0].uv = (tv, 0.5)
            lp[uv1].uv = (tv, 0.5)

    for k in range(segs):
        kn = (k + 1) % segs
        f = bm.faces.new((v_center, dome_rings[0][kn], dome_rings[0][k]))
        f.material_index = 0
        _set_uv(f, [0.0, ring_t_vals[0], ring_t_vals[0]])
        # Top back cap
        ft = bm.faces.new((v_top_c, top_ring[k], top_ring[kn]))
        ft.material_index = 0
        _set_uv(ft, [1.0, 1.0, 1.0])

    for s in range(dome_steps - 1):
        t0, t1 = ring_t_vals[s], ring_t_vals[s + 1]
        for k in range(segs):
            kn = (k + 1) % segs
            f = bm.faces.new((dome_rings[s][k], dome_rings[s][kn], dome_rings[s + 1][kn], dome_rings[s + 1][k]))
            f.material_index = 0
            _set_uv(f, [t0, t0, t1, t1])

    # Feather rim transition from outer lens ring to ceiling plane
    for k in range(segs):
        kn = (k + 1) % segs
        f = bm.faces.new((dome_rings[-1][k], dome_rings[-1][kn], top_ring[kn], top_ring[k]))
        f.material_index = 0
        _set_uv(f, [1.0, 1.0, 1.0, 1.0])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return create_object_from_bmesh(
        name, bm, [pal["light_diffuser"]], col, reset_bottom_center=False, sharp_angle_deg=65.0
    )


def _build_window_assembly(
    win_idx: int,
    span_0: float,
    span_1: float,
    z_0: float,
    z_1: float,
    wall_inner_coord: float,
    axis: str,
    n_slats: int,
    n_cords: int,
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    split_fracs: tuple[float, ...] = (),
) -> None:
    """Build wood window frame + glass + multi-bay blinds hardware (split seam, ladder rungs, left tilt wand & lift cords)
    + SEPARATE child `Blinds_Slats_Win{win_idx}` (gameplay-ready!)."""
    frame_name = f"Shell_Win{win_idx}_Frame"
    glass_name = f"Shell_Win{win_idx}_Glass"
    hw_name = f"Shell_Win{win_idx}_Blinds_Hardware"
    slats_name = f"Blinds_Slats_Win{win_idx}"

    bm_f = bmesh.new()
    rs0, rs1 = span_0 + 0.0008, span_1 - 0.0008
    rz0, rz1 = z_0 + 0.0008, z_1 - 0.0008
    ft = 0.024
    is0, is1 = rs0 + ft, rs1 - ft
    iz0, iz1 = rz0 + ft, rz1 - ft
    tw = 0.032

    d_in0 = wall_inner_coord + 0.0008
    d_in1 = wall_inner_coord + WALL_T - 0.0010
    d_trim0 = wall_inner_coord - 0.0130
    d_trim1 = wall_inner_coord - 0.0008

    if axis == "X":
        make_beveled_box_bm(bm_f, rs0, is0, d_in0, d_in1, rz0, rz1, bevel_width=0.002)
        make_beveled_box_bm(bm_f, is1, rs1, d_in0, d_in1, rz0, rz1, bevel_width=0.002)
        make_beveled_box_bm(bm_f, is0 + 0.0002, is1 - 0.0002, d_in0, d_in1, rz0, iz0, bevel_width=0.002)
        make_beveled_box_bm(bm_f, is0 + 0.0002, is1 - 0.0002, d_in0, d_in1, iz1, rz1, bevel_width=0.002)
        make_beveled_box_bm(bm_f, is0 - tw, is0, d_trim0, d_trim1, iz0 - tw, iz1 + tw, bevel_width=0.0022)
        make_beveled_box_bm(bm_f, is1, is1 + tw, d_trim0, d_trim1, iz0 - tw, iz1 + tw, bevel_width=0.0022)
        make_beveled_box_bm(bm_f, is0 + 0.0002, is1 - 0.0002, d_trim0, d_trim1, iz0 - tw, iz0, bevel_width=0.0022)
        make_beveled_box_bm(bm_f, is0 + 0.0002, is1 - 0.0002, d_trim0, d_trim1, iz1, iz1 + tw, bevel_width=0.0022)
    else:
        make_beveled_box_bm(bm_f, d_in0, d_in1, rs0, is0, rz0, rz1, bevel_width=0.002)
        make_beveled_box_bm(bm_f, d_in0, d_in1, is1, rs1, rz0, rz1, bevel_width=0.002)
        make_beveled_box_bm(bm_f, d_in0, d_in1, is0 + 0.0002, is1 - 0.0002, rz0, iz0, bevel_width=0.002)
        make_beveled_box_bm(bm_f, d_in0, d_in1, is0 + 0.0002, is1 - 0.0002, iz1, rz1, bevel_width=0.002)
        make_beveled_box_bm(bm_f, d_trim0, d_trim1, is0 - tw, is0, iz0 - tw, iz1 + tw, bevel_width=0.0022)
        make_beveled_box_bm(bm_f, d_trim0, d_trim1, is1, is1 + tw, iz0 - tw, iz1 + tw, bevel_width=0.0022)
        make_beveled_box_bm(bm_f, d_trim0, d_trim1, is0 + 0.0002, is1 - 0.0002, iz0 - tw, iz0, bevel_width=0.0022)
        make_beveled_box_bm(bm_f, d_trim0, d_trim1, is0 + 0.0002, is1 - 0.0002, iz1, iz1 + tw, bevel_width=0.0022)

    frame_obj = create_object_from_bmesh(frame_name, bm_f, [pal["wood_oak_light"]], col, reset_bottom_center=False)

    bm_g = bmesh.new()
    gd0, gd1 = wall_inner_coord + 0.152, wall_inner_coord + 0.158
    if axis == "X":
        make_beveled_box_bm(bm_g, is0 + 0.002, is1 - 0.002, gd0, gd1, iz0 + 0.002, iz1 - 0.002, bevel_width=0.0003)
    else:
        make_beveled_box_bm(bm_g, gd0, gd1, is0 + 0.002, is1 - 0.002, iz0 + 0.002, iz1 - 0.002, bevel_width=0.0003)
    create_object_from_bmesh(glass_name, bm_g, [pal["win_pane"]], col, reset_bottom_center=False)

    # Multi-bay split ranges (e.g. Win2 4.35m -> 2 side-by-side bays with 6mm real split gap matching 00623!)
    span_min, span_max = is0 + 0.004, is1 - 0.004
    z_min, z_max = iz0 + 0.004, iz1 - 0.004
    depth_center = wall_inner_coord + 0.068
    head_h, bot_h, hw = 0.036, 0.018, 0.022
    # Balanced 42° slat tilt: crisp silver-grey horizontal slats with bright sky-white light peeking through every slit!
    tilt = math.radians(42.0)
    ct, st = math.cos(tilt), math.sin(tilt)
    half_w = 0.5 * 0.045
    thick = 0.0017

    bay_edges = [0.0, *split_fracs, 1.0]
    span_len = span_max - span_min
    bay_gap = 0.0065  # crisp 6.5mm vertical split seam between adjacent blind bays!
    bays: list[tuple[float, float]] = []
    for bi in range(len(bay_edges) - 1):
        b0 = span_min + bay_edges[bi] * span_len + (0.5 * bay_gap if bi > 0 else 0.0)
        b1 = span_min + bay_edges[bi + 1] * span_len - (0.5 * bay_gap if bi < len(bay_edges) - 2 else 0.0)
        bays.append((b0, b1))

    slat_z0 = z_min + bot_h + 0.024
    slat_z1 = z_max - head_h - 0.022
    slat_zs = [slat_z0 + (slat_z1 - slat_z0) * (i / max(1, n_slats - 1)) for i in range(n_slats)]

    # Hardware BMesh (mat 0 = blinds_silver, mat 1 = cord_white, mat 2 = wand_clear)
    bm_hw = bmesh.new()
    cord_h = (z_max - head_h - 0.002) - (z_min + bot_h + 0.002)
    cord_zc = 0.5 * ((z_max - head_h) + (z_min + bot_h))
    # Max slat depth sweep = half_w*ct + 0.0026*st ≈ 0.0200m -> cord_d_off = 0.0258m (+5.8mm clear -> 0 overlap!)
    cord_d_off = half_w * ct + 0.0072

    cords_per_bay = max(2, n_cords // len(bays))
    for bi, (b0, b1) in enumerate(bays):
        # Independent split headrail & bottom rail per bay!
        if axis == "X":
            make_beveled_box_bm(bm_hw, b0, b1, depth_center - hw, depth_center + hw, z_max - head_h, z_max, bevel_width=0.0022, mat_index=0)
            make_beveled_box_bm(bm_hw, b0, b1, depth_center - 0.014, depth_center + 0.014, z_min, z_min + bot_h, bevel_width=0.0022, mat_index=0)
        else:
            make_beveled_box_bm(bm_hw, depth_center - hw, depth_center + hw, b0, b1, z_max - head_h, z_max, bevel_width=0.0022, mat_index=0)
            make_beveled_box_bm(bm_hw, depth_center - 0.014, depth_center + 0.014, b0, b1, z_min, z_min + bot_h, bevel_width=0.0022, mat_index=0)

        # Crisp ladder cords (front & back vertical strings + micro horizontal cross-rungs strictly between slats!)
        blen = b1 - b0
        for ci in range(cords_per_bay):
            frac = 0.09 + 0.82 * (ci / max(1, cords_per_bay - 1))
            s_pos = b0 + blen * frac
            for side in (-1.0, 1.0):
                c_xyz = (s_pos, depth_center + side * cord_d_off, cord_zc) if axis == "X" else (depth_center + side * cord_d_off, s_pos, cord_zc)
                make_cylinder_bm(bm_hw, 0.0015, 0.0015, cord_h, center=c_xyz, segments=8, bevel_caps=0.0, mat_index=1)
            # Horizontal ladder cross-rungs at midpoints between every 2nd slat (clears slats vertically by >10mm!)
            rung_len = 2.0 * cord_d_off - 0.004
            for si in range(0, len(slat_zs) - 1, 2):
                rz_mid = 0.5 * (slat_zs[si] + slat_zs[si + 1])
                if axis == "X":
                    make_cylinder_bm(bm_hw, 0.00085, 0.00085, rung_len, center=(s_pos, depth_center, rz_mid), segments=6, bevel_caps=0.0, mat_index=1, rot_euler=(math.pi / 2, 0.0, 0.0))
                else:
                    make_cylinder_bm(bm_hw, 0.00085, 0.00085, rung_len, center=(depth_center, s_pos, rz_mid), segments=6, bevel_caps=0.0, mat_index=1, rot_euler=(0.0, math.pi / 2, 0.0))

    # Left-inner-side translucent Tilt Wand + Dual Parallel Lift Cords with bell tassels (00623.jpg row 6 left!)
    # For East windows (axis=="Y"), viewer looks +X so Left = +Y (span_max - 0.075); for North window (axis=="X"), Left = -X (span_min + 0.075)!
    wand_s = (span_max - 0.075) if axis == "Y" else (span_min + 0.075)
    cord_s_dir = -1.0 if axis == "Y" else 1.0
    wand_h = 0.88
    wand_zc = (z_max - head_h) - 0.5 * wand_h - 0.012
    wand_d = depth_center - (cord_d_off + 0.014)  # strictly inside recess & 12mm clear of front cords!
    wand_xyz = (wand_s, wand_d, wand_zc) if axis == "X" else (wand_d, wand_s, wand_zc)
    make_cylinder_bm(bm_hw, 0.0038, 0.0038, wand_h, center=wand_xyz, segments=14, bevel_caps=0.001, mat_index=2)
    # Bottom translucent grip cap on tilt wand
    grip_z = (z_max - head_h) - wand_h - 0.022
    grip_xyz = (wand_s, wand_d, grip_z) if axis == "X" else (wand_d, wand_s, grip_z)
    make_cylinder_bm(bm_hw, 0.0052, 0.0044, 0.022, center=grip_xyz, segments=14, bevel_caps=0.001, mat_index=2)

    # Dual parallel lift cords + twin white bell tassels right beside tilt wand
    for li, (l_off, l_len) in enumerate([(0.022, 0.72), (0.032, 0.78)]):
        ls = wand_s + cord_s_dir * l_off
        lzc = (z_max - head_h) - 0.5 * l_len - 0.010
        l_xyz = (ls, wand_d + 0.002, lzc) if axis == "X" else (wand_d + 0.002, ls, lzc)
        make_cylinder_bm(bm_hw, 0.0015, 0.0015, l_len, center=l_xyz, segments=8, bevel_caps=0.0, mat_index=1)
        # Cute small white conical bell tassel at cord end
        tz = (z_max - head_h) - l_len - 0.020
        t_xyz = (ls, wand_d + 0.002, tz) if axis == "X" else (wand_d + 0.002, ls, tz)
        make_cylinder_bm(bm_hw, 0.0055, 0.0028, 0.018, center=t_xyz, segments=12, bevel_caps=0.001, mat_index=1)

    bmesh.ops.recalc_face_normals(bm_hw, faces=bm_hw.faces[:])
    create_object_from_bmesh(
        hw_name, bm_hw, [pal["blinds_silver"], pal["cord_white"], pal["wand_clear"]], col, reset_bottom_center=False, sharp_angle_deg=42.0
    )

    # Independent Multi-Bay 28-Slat Child Object (`Blinds_Slats_Win1..3`) for gameplay open/close animation!
    bm_sl = bmesh.new()
    u_pts = [-half_w, -0.5 * half_w, 0.0, 0.5 * half_w, half_w]
    crown_pts = [0.0, 0.0014, 0.0018, 0.0014, 0.0]

    for b0, b1 in bays:
        for zc in slat_zs:
            prof_2d = [(u, cr + 0.5 * thick) for u, cr in zip(u_pts, crown_pts)] + [
                (u, cr - 0.5 * thick) for u, cr in reversed(list(zip(u_pts, crown_pts)))
            ]
            ring0, ring1 = [], []
            for u, v in prof_2d:
                d_off = u * ct - v * st
                z_off = u * st + v * ct
                if axis == "X":
                    ring0.append(bm_sl.verts.new((b0 + 0.0015, depth_center + d_off, zc + z_off)))
                    ring1.append(bm_sl.verts.new((b1 - 0.0015, depth_center + d_off, zc + z_off)))
                else:
                    ring0.append(bm_sl.verts.new((depth_center + d_off, b0 + 0.0015, zc + z_off)))
                    ring1.append(bm_sl.verts.new((depth_center + d_off, b1 - 0.0015, zc + z_off)))
            np_len = len(prof_2d)
            for p in range(np_len):
                pn = (p + 1) % np_len
                f = bm_sl.faces.new((ring0[p], ring0[pn], ring1[pn], ring1[p]))
                f.material_index = 0
            bm_sl.faces.new(list(reversed(ring0))).material_index = 0
            bm_sl.faces.new(ring1).material_index = 0

    bmesh.ops.recalc_face_normals(bm_sl, faces=bm_sl.faces[:])
    xs = [v.co.x for v in bm_sl.verts]
    ys = [v.co.y for v in bm_sl.verts]
    zs = [v.co.z for v in bm_sl.verts]
    scx, scy, scz = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), 0.5 * (min(zs) + max(zs))
    bmesh.ops.translate(bm_sl, vec=(-scx, -scy, -scz), verts=bm_sl.verts[:])

    slats_obj = create_object_from_bmesh(
        slats_name, bm_sl, [pal["blinds_silver"]], col,
        reset_bottom_center=False, world_loc=(scx, scy, scz), sharp_angle_deg=42.0,
    )
    slats_obj.parent = frame_obj
    slats_obj.matrix_parent_inverse = Matrix.Identity(4)
    slats_obj["gameplay_role"] = "blinds_slats"


def build_shell_static(pal: dict[str, bpy.types.Material]) -> bpy.types.Collection:
    """Build complete `Shell_Static` in frozen main-building coordinates (0mm overlap with SCSP 0010!)."""
    col = ensure_collection("Shell_Static")

    # 1. L-notched Floor (top Z=0.000m) & Ceiling (bottom Z=2.720m) strictly clearing 0010 Kitchen & Corridor!
    _build_l_slab("Shell_Floor", -0.150, 0.0000, pal["floor"], col, uv_tile_m=2.0)
    _build_l_slab("Shell_Ceiling", ROOM_H, ROOM_H + 0.150, pal["ceiling"], col, uv_tile_m=2.0)

    # 2. Exterior & Interior L-Perimeter Walls (Z in [0.0006, 2.7194]m)
    z0_w, z1_w = 0.0006, ROOM_H - 0.0006

    # North Exterior Wall with Window #1 (X in [7.150, 10.750], W = 3.60m)
    _build_wall_with_opening_x(
        "Shell_Wall_North",
        X_KIT_OUT, X_EAST + WALL_T, Y_NORTH, Y_NORTH + WALL_T, z0_w, z1_w,
        WIN1_X0, WIN1_X1, WIN_Z0, WIN_Z1,
        pal["wall"], col,
    )

    # South Wall (flush with 0551 Stairwell North face Y = -4.680m)
    bm_sw = bmesh.new()
    make_beveled_box_bm(bm_sw, X_KIT_OUT, X_EAST + WALL_T, Y_SOUTH - WALL_T, Y_SOUTH, z0_w, z1_w, bevel_width=0.0015, bevel_segments=1)
    create_object_from_bmesh("Shell_Wall_South", bm_sw, [pal["wall"]], col, reset_bottom_center=False)

    # East Exterior Wall with Window #3 (SE Stream 2.20m) & Window #2 (Main Conference 4.35m)
    _build_wall_with_multi_openings_y(
        "Shell_Wall_East",
        X_EAST, X_EAST + WALL_T, Y_SOUTH + 0.0006, Y_NORTH - 0.0006, z0_w, z1_w,
        [
            (WIN3_Y0, WIN3_Y1, WIN_Z0, WIN_Z1),
            (WIN2_Y0, WIN2_Y1, WIN_Z0, WIN_Z1),
        ],
        pal["wall"], col,
    )

    # North Pantry Wrap Wall (`X in [6.360, 6.480], Y in [-0.910, 3.6634]`, +13mm clear of 0010 wood3 @ 6.347m!)
    bm_wk = bmesh.new()
    make_beveled_box_bm(bm_wk, X_KIT_OUT, X_MAIN_W, Y_ALC_N, Y_NORTH - 0.0006, z0_w, z1_w, bevel_width=0.002, bevel_segments=2)
    create_object_from_bmesh("Shell_Wall_West_Kitchen", bm_wk, [pal["wall"]], col, reset_bottom_center=False)

    # SW Corner Inner Wall (`X in [6.360, 6.480], Y in [-4.6794, -3.450]`, clears 0010 wood9 by >1.59m!)
    bm_wsw = bmesh.new()
    make_beveled_box_bm(bm_wsw, X_KIT_OUT, X_MAIN_W, Y_SOUTH + 0.0006, Y_ALC_S, z0_w, z1_w, bevel_width=0.002, bevel_segments=2)
    create_object_from_bmesh("Shell_Wall_West_SWCorner", bm_wsw, [pal["wall"]], col, reset_bottom_center=False)

    # SW Alcove North Wall (`X in [4.760, 6.3594], Y in [-0.910, -0.790]`, clears 0010 Office_Kitchen_wall @ -0.787m!)
    bm_an = bmesh.new()
    make_beveled_box_bm(bm_an, X_ALC_OUT, X_KIT_OUT - 0.0006, Y_ALC_N, Y_ALC_N_OUT, z0_w, z1_w, bevel_width=0.0015, bevel_segments=1)
    create_object_from_bmesh("Shell_Wall_Alcove_North", bm_an, [pal["wall"]], col, reset_bottom_center=False)

    # SW Alcove South Wall (`X in [4.760, 6.3594], Y in [-3.570, -3.450]`, clears 0010 wood9 @ -3.673m!)
    bm_as = bmesh.new()
    make_beveled_box_bm(bm_as, X_ALC_OUT, X_KIT_OUT - 0.0006, Y_ALC_S_OUT, Y_ALC_S, z0_w, z1_w, bevel_width=0.0015, bevel_segments=1)
    create_object_from_bmesh("Shell_Wall_Alcove_South", bm_as, [pal["wall"]], col, reset_bottom_center=False)

    # SW Alcove West Wall (`X in [4.760, 4.820], Y in [-3.4494, -0.9106]`) with exact 0010 wood10 door cutout!
    _build_wall_with_multi_openings_y(
        "Shell_Wall_Alcove_West",
        X_ALC_OUT, X_ALC_W, Y_ALC_S + 0.0006, Y_ALC_N - 0.0006, z0_w, z1_w,
        [(DOOR_RO_Y0, DOOR_RO_Y1, z0_w - 0.001, DOOR_RO_H)],
        pal["wall"], col,
    )

    # 3. NE Structural Square Column (0.38 x 0.38m: X in [11.300, 11.6794], Y in [3.284, 3.6634])
    bm_ne = bmesh.new()
    make_beveled_box_bm(bm_ne, NE_COL_X0, X_EAST - 0.0006, NE_COL_Y0, Y_NORTH - 0.0006, z0_w, z1_w, bevel_width=0.0025, bevel_segments=2)
    create_object_from_bmesh("Shell_Column_NE", bm_ne, [pal["wall"]], col, reset_bottom_center=False)

    # 4. Pantry East Wall Poster (`f_015.png`) + SW Entry Door + L-Perimeter Mitered Baseboard + 2 Ceiling Disc Lights
    _build_pantry_poster_board(pal, col)
    _build_sw_door(pal, col)
    _build_continuous_mitered_baseboard(pal, col)
    _build_ceiling_disc_light("Shell_CeilingLight_North", 9.920, 0.710, pal, col)
    _build_ceiling_disc_light("Shell_CeilingLight_South", 9.350, -3.050, pal, col)

    # 5. Three Exterior Multi-Bay Venetian Blinds Windows with Separate Gameplay `Blinds_Slats_Win1..3`!
    _build_window_assembly(1, WIN1_X0, WIN1_X1, WIN_Z0, WIN_Z1, Y_NORTH, "X", n_slats=28, n_cords=6, pal=pal, col=col, split_fracs=(0.50,))
    _build_window_assembly(2, WIN2_Y0, WIN2_Y1, WIN_Z0, WIN_Z1, X_EAST, "Y", n_slats=28, n_cords=6, pal=pal, col=col, split_fracs=(0.46,))
    _build_window_assembly(3, WIN3_Y0, WIN3_Y1, WIN_Z0, WIN_Z1, X_EAST, "Y", n_slats=28, n_cords=4, pal=pal, col=col, split_fracs=())

    return col
