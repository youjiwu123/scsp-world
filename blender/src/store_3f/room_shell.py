"""Architectural room shell (`Shell_Static`) for 3F Main Warehouse (`store_3f` · Surgical Overhaul per `qa_store3f.md`).

Authoritative Hard Parameters (`qa_store3f.md` §1 & Red Lines 1, 8):
- Narrowed West Wall: `X in [7.320, 11.680]m` (net width `4.360m`, West wall shifted East by `+84.0cm`)
- South/North span: `Y in [-13.240, -8.020]m` (net depth `5.220m`)
- Ceiling height: `Z in [0.000, 2.660]m` (local `Z=0` -> F3_FLOOR `6.200m`)
- Perimeter Ceiling Concrete Beams (strictly disjoint 2mm seams):
  - East Beam: `20.9 x 14.4 cm` (`X in [11.471, 11.678]`, `Z_bot = 2.516m`)
  - South Beam: `22.0 x 16.8 cm` (`Y in [-13.238, -13.020]`, `Z_bot = 2.492m`)
  - West Beam: `14.5 x 22.2 cm` (`X in [7.322, 7.465]`, `Z_bot = 2.438m`)
- South Wooden Curtain Cornice: `Y in [-13.236, -13.060]m`, `Z in [2.290, 2.460]m` (3.2cm reveal under South beam)
- East High Square Wood-Framed Window: outer wood frame `Y in [-11.002, -10.442]m`, `Z in [1.855, 2.396]m`
  (glass `Y in [-10.967, -10.477]m`, `Z in [1.895, 2.365]m`, recessed sill 8cm + 2.2cm sill ledge -> projects to `u=97.5px`, gap 27.7px!)
- South Double-Panel Sliding Aluminum Balcony Door (`00179` ground truth):
  center overlapping sliding stiles at `X = 9.365m` (`u = 795 +/- 1px`), bottom track `Z in [0.004, 0.044]m` (`v = 579px`)
- Dual-State Green Pleated Curtains (`Y_center = -13.195m`, `Y in [-13.225, -13.165]m` -> zero overlap with wall/rack/wardrobe!):
  - `Shell_Curtain_Closed` (`00109`): continuous seamless 24-pleat green curtain spanning full South width (ZERO gap!)
  - `Shell_Curtain_Open_East` & `Shell_Curtain_Open_West` (`00179`): gathered side curtains (`X in [10.440, 11.660]` & `[7.340, 7.820]`)
- Twin Dual-Tube Ceiling Fluorescent Fixtures aligned sub-pixel to `00109.jpg` (`Shell_CeilingLamp_East`, `Shell_CeilingLamp_West`).
"""

from __future__ import annotations

import math
import bpy
import bmesh

from .mesh_utils import (
    apply_clean_normals_and_uvs,
    create_object_from_bmesh,
    link_exclusively,
    make_beveled_box_bm,
    make_cylinder_bm,
)

# Frozen narrowed room bounds (`qa_store3f.md` §1)
X_W = 7.320
X_E = 11.680
Y_S = -13.240
Y_N = -8.020
H_CEIL = 2.660
WALL_T = 0.180

# Exact perimeter beam bottom heights & widths (`qa_store3f.md` §1)
EAST_BEAM_W = 0.209
EAST_BEAM_ZBOT = 2.516
SOUTH_BEAM_D = 0.220
SOUTH_BEAM_ZBOT = 2.492
WEST_BEAM_W = 0.145
WEST_BEAM_ZBOT = 2.438

# East high square wood-framed window (`qa_store3f.md` §2.②)
EWIN_Y0 = -11.002
EWIN_Y1 = -10.442
EWIN_Z0 = 1.855
EWIN_Z1 = 2.396
EWIN_FW = 0.035

# South sliding aluminum balcony window (`00179` ground truth, Red Line 8)
SWIN_X0 = 7.520
SWIN_X1 = 11.340
SWIN_Z0 = 0.002
SWIN_Z1 = 2.285
SWIN_MID_X = 9.365  # Projects dead-on u = 795.0 px in 1280x720!

# North doorway relocated cleanly inside narrowed [7.320, 11.680]
NDOOR_X0 = 7.750
NDOOR_X1 = 8.650
NDOOR_Z1 = 2.040

# Twin ceiling lamps (sub-pixel aligned to 00109.jpg!)
LAMP_EAST_CX = 10.070
LAMP_EAST_Y0 = -11.720
LAMP_EAST_Y1 = -10.860
LAMP_WEST_CX = 8.450
LAMP_WEST_Y0 = -11.580
LAMP_WEST_Y1 = -10.580


def _make_uv_box_obj(
    name: str,
    x0: float, x1: float, y0: float, y1: float, z0: float, z1: float,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.002,
    uv_scale: float = 0.5,
) -> bpy.types.Object:
    bm = bmesh.new()
    make_beveled_box_bm(bm, x0, x1, y0, y1, z0, z1, bevel_width=bevel, bevel_segments=1, mat_index=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return create_object_from_bmesh(name, bm, [mat], col, uv_scale=uv_scale)


def _build_pleated_curtain_mesh(
    name: str,
    x0: float,
    x1: float,
    y_center: float,
    z0: float,
    z1: float,
    n_pleats: int,
    amp_y: float,
    thickness: float,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Build smooth continuous wavy pleated fabric curtain with true thickness & clean UVs."""
    bm = bmesh.new()
    uv0 = bm.loops.layers.uv.new("UVMap")
    uv1 = bm.loops.layers.uv.new("LightmapUV")

    nx = max(32, n_pleats * 10)
    nz = 16
    front_grid = []
    back_grid = []

    for iz in range(nz + 1):
        vz = iz / nz
        z = z0 + (z1 - z0) * vz
        flare = 1.0 + 0.12 * (1.0 - vz)
        row_f = []
        row_b = []
        for ix in range(nx + 1):
            ux = ix / nx
            x = x0 + (x1 - x0) * ux
            phase = ux * n_pleats * 2.0 * math.pi
            # Organic drapery pleats (primary wave + gentle secondary harmonic)
            dy = (amp_y * flare) * (0.80 * math.sin(phase) + 0.20 * math.sin(2.0 * phase + 0.45))
            yf = y_center + dy + 0.5 * thickness
            yb = y_center + dy - 0.5 * thickness
            row_f.append(bm.verts.new((x, yf, z)))
            row_b.append(bm.verts.new((x, yb, z)))
        front_grid.append(row_f)
        back_grid.append(row_b)

    for iz in range(nz):
        for ix in range(nx):
            ff = bm.faces.new((
                front_grid[iz][ix + 1],
                front_grid[iz][ix],
                front_grid[iz + 1][ix],
                front_grid[iz + 1][ix + 1],
            ))
            ff.smooth = True
            for lp, (u, v) in zip(ff.loops, [
                ((ix + 1) / nx * 3.0, iz / nz),
                (ix / nx * 3.0, iz / nz),
                (ix / nx * 3.0, (iz + 1) / nz),
                ((ix + 1) / nx * 3.0, (iz + 1) / nz),
            ]):
                lp[uv0].uv = (u, v)
                lp[uv1].uv = (u * 0.3, v * 0.9)

            fb = bm.faces.new((
                back_grid[iz][ix],
                back_grid[iz][ix + 1],
                back_grid[iz + 1][ix + 1],
                back_grid[iz + 1][ix],
            ))
            fb.smooth = True
            for lp, (u, v) in zip(fb.loops, [
                (ix / nx * 3.0, iz / nz),
                ((ix + 1) / nx * 3.0, iz / nz),
                ((ix + 1) / nx * 3.0, (iz + 1) / nz),
                (ix / nx * 3.0, (iz + 1) / nz),
            ]):
                lp[uv0].uv = (u, v)
                lp[uv1].uv = (u * 0.3, v * 0.9)

    for iz in range(nz):
        bm.faces.new((back_grid[iz][0], front_grid[iz][0], front_grid[iz + 1][0], back_grid[iz + 1][0]))
        bm.faces.new((front_grid[iz][nx], back_grid[iz][nx], back_grid[iz + 1][nx], front_grid[iz + 1][nx]))
    for ix in range(nx):
        bm.faces.new((back_grid[0][ix], back_grid[0][ix + 1], front_grid[0][ix + 1], front_grid[0][ix]))
        bm.faces.new((front_grid[nz][ix], front_grid[nz][ix + 1], back_grid[nz][ix + 1], back_grid[nz][ix]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    apply_clean_normals_and_uvs(mesh, sharp_angle_deg=65.0, ensure_uvs=True)
    obj = bpy.data.objects.new(name, mesh)
    link_exclusively(obj, col)
    return obj


def _build_dual_tube_ceiling_lamp(
    name: str,
    cx: float,
    y0: float,
    y1: float,
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Build Japanese studio twin-tube ceiling fluorescent fixture (width 20cm, dual tubes spacing 8cm)."""
    bm = bmesh.new()
    length = y1 - y0
    cy = 0.5 * (y0 + y1)
    hl = 0.5 * length
    z_top = H_CEIL - 0.002
    z_body = H_CEIL - 0.032

    # White steel inverted-Fuji reflector body (`mat 0 = lamp_housing`)
    make_beveled_box_bm(bm, -0.095, 0.095, -hl, hl, z_body, z_top, bevel_width=0.004, bevel_segments=2, mat_index=0)
    # 4 white end-cap lamp sockets (dual tube spacing = 8.0 cm -> sx = +/- 0.040m!)
    for sx in (-0.040, 0.040):
        for sy in (-hl + 0.014, hl - 0.014):
            make_beveled_box_bm(
                bm, sx - 0.014, sx + 0.014, sy - 0.011, sy + 0.011,
                H_CEIL - 0.072, z_body, bevel_width=0.002, bevel_segments=1, mat_index=0,
            )
    # 2 camera-ray-decoupled glowing fluorescent glass tubes (`R=15mm`, `mat 1 = lamp_tube_emissive`)
    tube_len = length - 0.052
    for sx in (-0.040, 0.040):
        make_cylinder_bm(
            bm, 0.015, 0.015, tube_len,
            center=(sx, 0.0, H_CEIL - 0.054),
            segments=20, bevel_caps=0.002, mat_index=1,
            rot_euler=(0.5 * math.pi, 0.0, 0.0),
        )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return create_object_from_bmesh(
        name, bm, [pal["lamp_housing"], pal["lamp_tube_emissive"]], col,
        world_loc=(cx, cy, 0.0), sharp_angle_deg=45.0,
    )


def build_room_shell(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> dict[str, bpy.types.Object]:
    objs: dict[str, bpy.types.Object] = {}
    gap = 0.002  # 2mm disjoint architectural joints -> guaranteed 0 BVH overlap!

    # 1. Wood Floor Slab (`Z in [-0.140, 0.000]`), planks running East-West (along X) matching 00109.jpg!
    bm_fl = bmesh.new()
    make_beveled_box_bm(bm_fl, X_W, X_E, Y_S, Y_N, -0.140, 0.000, bevel_width=0.001, bevel_segments=1, mat_index=0)
    bmesh.ops.recalc_face_normals(bm_fl, faces=bm_fl.faces[:])
    uv0 = bm_fl.loops.layers.uv.new("UVMap")
    uv1 = bm_fl.loops.layers.uv.new("LightmapUV")
    for f in bm_fl.faces:
        for lp in f.loops:
            co = lp.vert.co
            lp[uv0].uv = (co.x * 0.50, co.y * 0.50)
            lp[uv1].uv = ((co.x - X_W) / (X_E - X_W), (co.y - Y_S) / (Y_N - Y_S))
    objs["floor"] = create_object_from_bmesh("Shell_Floor", bm_fl, [pal["wood_floor"]], col, sharp_angle_deg=35.0)

    # 2. Ceiling Slab (`Z in [H_CEIL, H_CEIL + 0.140]`)
    objs["ceiling"] = _make_uv_box_obj(
        "Shell_Ceiling", X_W, X_E, Y_S, Y_N, H_CEIL, H_CEIL + 0.140,
        pal["ceiling_plaster"], col, bevel=0.001, uv_scale=0.35,
    )

    # 3. East Exterior Wall (`X in [X_E, X_E + WALL_T]`) with punched high square window opening
    bm_e = bmesh.new()
    make_beveled_box_bm(bm_e, X_E, X_E + WALL_T, Y_S + gap, EWIN_Y0, gap, H_CEIL - gap, 0.002, 1, 0)
    make_beveled_box_bm(bm_e, X_E, X_E + WALL_T, EWIN_Y1, Y_N - gap, gap, H_CEIL - gap, 0.002, 1, 0)
    make_beveled_box_bm(bm_e, X_E, X_E + WALL_T, EWIN_Y0 + gap, EWIN_Y1 - gap, gap, EWIN_Z0, 0.002, 1, 0)
    make_beveled_box_bm(bm_e, X_E, X_E + WALL_T, EWIN_Y0 + gap, EWIN_Y1 - gap, EWIN_Z1, H_CEIL - gap, 0.002, 1, 0)
    bmesh.ops.recalc_face_normals(bm_e, faces=bm_e.faces[:])
    objs["wall_east"] = create_object_from_bmesh("Shell_Wall_East", bm_e, [pal["wall_plaster"]], col, uv_scale=0.45)

    # East High Square Window Wood Frame (inner jamb recessed 8.0cm + proud 3.5cm wood casing + 2.2cm bottom sill ledge!)
    # Strictly disjoint from East wall piers by 2mm -> 0 BVH overlap!
    bm_ew = bmesh.new()
    fw = EWIN_FW
    # Front proud trim frame (`X in [X_E - 0.016, X_E - 0.002]`, full outer outline `EWIN_Y0..EWIN_Y1, EWIN_Z0..EWIN_Z1`)
    make_beveled_box_bm(bm_ew, X_E - 0.016, X_E - 0.002, EWIN_Y0, EWIN_Y1, EWIN_Z0, EWIN_Z0 + fw, 0.002, 2, 0)
    make_beveled_box_bm(bm_ew, X_E - 0.016, X_E - 0.002, EWIN_Y0, EWIN_Y1, EWIN_Z1 - fw, EWIN_Z1, 0.002, 2, 0)
    make_beveled_box_bm(bm_ew, X_E - 0.016, X_E - 0.002, EWIN_Y0, EWIN_Y0 + fw, EWIN_Z0 + fw + 0.001, EWIN_Z1 - fw - 0.001, 0.002, 2, 0)
    make_beveled_box_bm(bm_ew, X_E - 0.016, X_E - 0.002, EWIN_Y1 - fw, EWIN_Y1, EWIN_Z0 + fw + 0.001, EWIN_Z1 - fw - 0.001, 0.002, 2, 0)
    # Protruding bottom wooden sill ledge (`2.2cm` thick, proud into room by `2.6cm`)
    make_beveled_box_bm(bm_ew, X_E - 0.026, X_E - 0.017, EWIN_Y0 - 0.008, EWIN_Y1 + 0.008, EWIN_Z0, EWIN_Z0 + 0.022, 0.002, 2, 0)
    # Recessed 8.0cm deep interior jamb lining (`X in [X_E + 0.002, X_E + 0.082]`, tucked 2mm inside opening!)
    make_beveled_box_bm(bm_ew, X_E + 0.002, X_E + 0.082, EWIN_Y0 + 0.002, EWIN_Y1 - 0.002, EWIN_Z0 + 0.002, EWIN_Z0 + fw, 0.002, 1, 0)
    make_beveled_box_bm(bm_ew, X_E + 0.002, X_E + 0.082, EWIN_Y0 + 0.002, EWIN_Y1 - 0.002, EWIN_Z1 - fw, EWIN_Z1 - 0.002, 0.002, 1, 0)
    make_beveled_box_bm(bm_ew, X_E + 0.002, X_E + 0.082, EWIN_Y0 + 0.002, EWIN_Y0 + fw, EWIN_Z0 + fw + 0.001, EWIN_Z1 - fw - 0.001, 0.002, 1, 0)
    make_beveled_box_bm(bm_ew, X_E + 0.002, X_E + 0.082, EWIN_Y1 - fw, EWIN_Y1 - 0.002, EWIN_Z0 + fw + 0.001, EWIN_Z1 - fw - 0.001, 0.002, 1, 0)
    bmesh.ops.recalc_face_normals(bm_ew, faces=bm_ew.faces[:])
    objs["east_win_frame"] = create_object_from_bmesh("Shell_EastWindow_Frame", bm_ew, [pal["wood_cornice"]], col)

    objs["east_win_glass"] = _make_uv_box_obj(
        "Shell_EastWindow_Glass", X_E + 0.084, X_E + 0.090,
        EWIN_Y0 + fw + 0.002, EWIN_Y1 - fw - 0.002, EWIN_Z0 + fw + 0.002, EWIN_Z1 - fw - 0.002,
        pal["window_glass"], col, bevel=0.0005,
    )
    objs["east_sky_night"] = _make_uv_box_obj(
        "Shell_SkyPlane_East_Night", X_E + WALL_T + 0.08, X_E + WALL_T + 0.10,
        EWIN_Y0 - 0.35, EWIN_Y1 + 0.35, EWIN_Z0 - 0.25, EWIN_Z1 + 0.25,
        pal["sky_night"], col, bevel=0.001,
    )
    objs["east_sky_day"] = _make_uv_box_obj(
        "Shell_SkyPlane_East_Day", X_E + WALL_T + 0.14, X_E + WALL_T + 0.16,
        EWIN_Y0 - 0.35, EWIN_Y1 + 0.35, EWIN_Z0 - 0.25, EWIN_Z1 + 0.25,
        pal["sky_day"], col, bevel=0.001,
    )
    objs["east_sky_day"].hide_render = True
    objs["east_sky_day"].hide_viewport = True

    # 4. West Interior Partition Wall (`X in [X_W - WALL_T, X_W]`, narrowed to X_W = 7.320m!)
    objs["wall_west"] = _make_uv_box_obj(
        "Shell_Wall_West", X_W - WALL_T, X_W, Y_S + gap, Y_N - gap, gap, H_CEIL - gap,
        pal["wall_plaster"], col, bevel=0.002, uv_scale=0.45,
    )

    # 5. South Balcony Wall (`Y in [Y_S - WALL_T, Y_S]`) with double-panel sliding glass door opening (`00179`)
    bm_s = bmesh.new()
    make_beveled_box_bm(bm_s, SWIN_X1, X_E - gap, Y_S - WALL_T, Y_S, gap, H_CEIL - gap, 0.002, 1, 0)
    make_beveled_box_bm(bm_s, X_W + gap, SWIN_X0, Y_S - WALL_T, Y_S, gap, H_CEIL - gap, 0.002, 1, 0)
    make_beveled_box_bm(bm_s, SWIN_X0 + gap, SWIN_X1 - gap, Y_S - WALL_T, Y_S, SWIN_Z1, H_CEIL - gap, 0.002, 1, 0)
    bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces[:])
    objs["wall_south"] = create_object_from_bmesh("Shell_Wall_South", bm_s, [pal["wall_plaster"]], col, uv_scale=0.45)

    # South Double-Panel Sliding Aluminum Balcony Door (`00179` ground truth: mullion u=795±3px, bottom rail v=579±3px!)
    bm_sw = bmesh.new()
    sf = 0.042
    mid_x = SWIN_MID_X
    # Outer aluminum track frame (`Y in [Y_S - 0.130, Y_S - 0.012]`)
    make_beveled_box_bm(bm_sw, SWIN_X0 + 0.003, SWIN_X1 - 0.003, Y_S - 0.130, Y_S - 0.012, 0.003, 0.042, 0.002, 1, 0)  # Bottom track!
    make_beveled_box_bm(bm_sw, SWIN_X0 + 0.003, SWIN_X1 - 0.003, Y_S - 0.130, Y_S - 0.012, SWIN_Z1 - sf, SWIN_Z1 - 0.003, 0.002, 1, 0)
    make_beveled_box_bm(bm_sw, SWIN_X0 + 0.003, SWIN_X0 + sf, Y_S - 0.130, Y_S - 0.012, 0.044, SWIN_Z1 - sf - 0.002, 0.002, 1, 0)
    make_beveled_box_bm(bm_sw, SWIN_X1 - sf, SWIN_X1 - 0.003, Y_S - 0.130, Y_S - 0.012, 0.044, SWIN_Z1 - sf - 0.002, 0.002, 1, 0)
    # Inner sliding sash bottom/top horizontal rails (`Z in [0.044, 0.076]` & `[2.208, 2.240]`)
    make_beveled_box_bm(bm_sw, SWIN_X0 + sf + 0.002, mid_x - 0.032, Y_S - 0.105, Y_S - 0.075, 0.044, 0.076, 0.002, 1, 0)
    make_beveled_box_bm(bm_sw, mid_x + 0.032, SWIN_X1 - sf - 0.002, Y_S - 0.068, Y_S - 0.038, 0.044, 0.076, 0.002, 1, 0)
    make_beveled_box_bm(bm_sw, SWIN_X0 + sf + 0.002, mid_x - 0.032, Y_S - 0.105, Y_S - 0.075, 2.206, 2.240, 0.002, 1, 0)
    make_beveled_box_bm(bm_sw, mid_x + 0.032, SWIN_X1 - sf - 0.002, Y_S - 0.068, Y_S - 0.038, 2.206, 2.240, 0.002, 1, 0)
    # Center overlapping sliding sash stiles (`X = 9.365 +/- 0.030m` -> dead-on `u = 795px`!)
    make_beveled_box_bm(bm_sw, mid_x - 0.030, mid_x + 0.030, Y_S - 0.105, Y_S - 0.038, 0.044, SWIN_Z1 - sf - 0.002, 0.002, 1, 0)
    bmesh.ops.recalc_face_normals(bm_sw, faces=bm_sw.faces[:])
    objs["south_win_frame"] = create_object_from_bmesh("Shell_SouthBalcony_Frame", bm_sw, [pal["aluminum_window"]], col)

    bm_sg = bmesh.new()
    make_beveled_box_bm(bm_sg, SWIN_X0 + sf + 0.004, mid_x - 0.034, Y_S - 0.092, Y_S - 0.086, 0.078, 2.204, 0.0005, 1, 0)
    make_beveled_box_bm(bm_sg, mid_x + 0.034, SWIN_X1 - sf - 0.004, Y_S - 0.056, Y_S - 0.050, 0.078, 2.204, 0.0005, 1, 0)
    bmesh.ops.recalc_face_normals(bm_sg, faces=bm_sg.faces[:])
    objs["south_win_glass"] = create_object_from_bmesh("Shell_SouthBalcony_Glass", bm_sg, [pal["window_glass"]], col)
    objs["south_sky_day"] = _make_uv_box_obj(
        "Shell_SkyPlane_South_Day", X_W - 0.5, X_E + 0.5, Y_S - WALL_T - 0.65, Y_S - WALL_T - 0.62,
        -0.2, H_CEIL + 0.4, pal["sky_day"], col, bevel=0.001,
    )

    # 6. North Entry Wall (`Y in [Y_N, Y_N + WALL_T]`) with warehouse door to 3F stair corridor
    bm_n = bmesh.new()
    make_beveled_box_bm(bm_n, X_W + gap, NDOOR_X0, Y_N, Y_N + WALL_T, gap, H_CEIL - gap, 0.002, 1, 0)
    make_beveled_box_bm(bm_n, NDOOR_X1, X_E - gap, Y_N, Y_N + WALL_T, gap, H_CEIL - gap, 0.002, 1, 0)
    make_beveled_box_bm(bm_n, NDOOR_X0 + gap, NDOOR_X1 - gap, Y_N, Y_N + WALL_T, NDOOR_Z1, H_CEIL - gap, 0.002, 1, 0)
    bmesh.ops.recalc_face_normals(bm_n, faces=bm_n.faces[:])
    objs["wall_north"] = create_object_from_bmesh("Shell_Wall_North", bm_n, [pal["wall_plaster"]], col, uv_scale=0.45)

    objs["north_door"] = _make_uv_box_obj(
        "Shell_Door_North", NDOOR_X0 + 0.02, NDOOR_X1 - 0.02, Y_N + 0.05, Y_N + 0.10, 0.004, NDOOR_Z1 - 0.01,
        pal["door_wood"], col, bevel=0.004,
    )

    # 7. Exact Perimeter Ceiling Structural Concrete Beams (`qa_store3f.md` §1.(2) — strictly disjoint 2mm joints!)
    bm_b = bmesh.new()
    # South beam: depth 22.0cm, drop 16.8cm -> Z_bot = 2.492m
    make_beveled_box_bm(bm_b, X_W + gap, X_E - gap, Y_S + gap, Y_S + SOUTH_BEAM_D, SOUTH_BEAM_ZBOT, H_CEIL - gap, 0.002, 1, 0)
    # East beam: width 20.9cm, drop 14.4cm -> Z_bot = 2.516m
    make_beveled_box_bm(bm_b, X_E - EAST_BEAM_W, X_E - gap, Y_S + SOUTH_BEAM_D + gap, Y_N - gap, EAST_BEAM_ZBOT, H_CEIL - gap, 0.002, 1, 0)
    # West beam: width 14.5cm, drop 22.2cm -> Z_bot = 2.438m
    make_beveled_box_bm(bm_b, X_W + gap, X_W + WEST_BEAM_W, Y_S + SOUTH_BEAM_D + gap, Y_N - gap, WEST_BEAM_ZBOT, H_CEIL - gap, 0.002, 1, 0)
    bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces[:])
    objs["beams"] = create_object_from_bmesh("Shell_CeilingBeams", bm_b, [pal["beam_plaster"]], col, uv_scale=0.45)

    # 8. South Wooden Curtain Cornice Box (`qa_store3f.md` §1.(2): Y in [-13.24, -13.06], Z in [2.29, 2.46]m)
    #    Stops 3mm clear of West beam (Z_bot=2.438 < 2.460) and runs full span under East beam (Z_bot=2.516 > 2.460)!
    bm_c = bmesh.new()
    c_x0 = X_W + WEST_BEAM_W + 0.003
    c_x1 = X_E - 0.003
    make_beveled_box_bm(bm_c, c_x0, c_x1, -13.088, -13.060, 2.290, 2.460, 0.003, 2, 0)  # Front fascia board
    make_beveled_box_bm(bm_c, c_x0, c_x1, Y_S + 0.004, -13.090, 2.436, 2.460, 0.002, 1, 0)  # Top cap board
    make_beveled_box_bm(bm_c, c_x0, c_x1, -13.106, -13.090, 2.290, 2.306, 0.002, 1, 0)  # Subtle underside lip
    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces[:])
    objs["curtain_cornice"] = create_object_from_bmesh("Shell_CurtainCornice", bm_c, [pal["wood_cornice"]], col, uv_scale=0.5)

    # 9. Wood Floor Baseboards along East & West walls (`Z in [0.002, 0.072]`)
    bm_bb = bmesh.new()
    make_beveled_box_bm(bm_bb, X_E - 0.012, X_E - gap, Y_S + 0.16, Y_N - gap, gap, 0.072, 0.002, 1, 0)
    make_beveled_box_bm(bm_bb, X_W + gap, X_W + 0.012, Y_S + 0.16, Y_N - gap, gap, 0.072, 0.002, 1, 0)
    bmesh.ops.recalc_face_normals(bm_bb, faces=bm_bb.faces[:])
    objs["baseboards"] = create_object_from_bmesh("Shell_Baseboards", bm_bb, [pal["wood_baseboard"]], col)

    # 10. Dual-State Green Pleated Curtains (`Y_center = -13.195`, `Y in [-13.225, -13.165]` -> zero overlap with wall/rack/wardrobe!)
    #     State A (`00109`): Continuous seamless 24-pleat green curtain (ZERO center gap!)
    objs["curtain_closed"] = _build_pleated_curtain_mesh(
        "Shell_Curtain_Closed",
        x0=X_W + 0.020, x1=X_E - 0.020,
        y_center=-13.195, z0=0.028, z1=2.286,
        n_pleats=24, amp_y=0.024, thickness=0.004,
        mat=pal["green_curtain"], col=col,
    )
    #     State B (`00179`): Gathered open curtains at left & right edges (`48cm` West gathered + East gathered behind rack to X=10.44!)
    objs["curtain_open_east"] = _build_pleated_curtain_mesh(
        "Shell_Curtain_Open_East",
        x0=10.440, x1=X_E - 0.020,
        y_center=-13.195, z0=0.028, z1=2.286,
        n_pleats=9, amp_y=0.025, thickness=0.004,
        mat=pal["green_curtain"], col=col,
    )
    objs["curtain_open_west"] = _build_pleated_curtain_mesh(
        "Shell_Curtain_Open_West",
        x0=X_W + 0.020, x1=X_W + 0.500,  # 48.0 cm exact gathered West curtain!
        y_center=-13.195, z0=0.028, z1=2.286,
        n_pleats=6, amp_y=0.025, thickness=0.004,
        mat=pal["green_curtain"], col=col,
    )
    for k in ("curtain_open_east", "curtain_open_west"):
        objs[k].hide_render = True
        objs[k].hide_viewport = True

    # 11. Twin Dual-Tube Ceiling Fluorescent Fixtures (sub-pixel aligned to 00109.jpg!)
    objs["lamp_east"] = _build_dual_tube_ceiling_lamp(
        "Shell_CeilingLamp_East", cx=LAMP_EAST_CX, y0=LAMP_EAST_Y0, y1=LAMP_EAST_Y1, pal=pal, col=col,
    )
    objs["lamp_west"] = _build_dual_tube_ceiling_lamp(
        "Shell_CeilingLamp_West", cx=LAMP_WEST_CX, y0=LAMP_WEST_Y0, y1=LAMP_WEST_Y1, pal=pal, col=col,
    )

    return objs
