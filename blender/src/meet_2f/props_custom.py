"""High-precision Gate 2.5 custom movable furniture & botanical models for 2F Meeting & Stream Room.

Locked to Frozen Main-Building Coordinates (`MEETING_STREAM_ROOM_SPEC.md` & `joint_2f_0010_meet_plan.png`):
- Main Span: X in [6.480, 11.680]m, Y in [-4.680, +3.664]m, Z in [0.000, 2.720]m.
- `Prop_ConfTable`: 3.50m x 2.00m x 0.720m with 6-panel seams, dual-layer white/grey edge trim,
  flush brushed bronze-grey power grommet box (`Z=0.7204m`), and front center vertical pedestal seam!
- `Prop_SwivelChair_01..09`: 4 North + 4 South + 1 SE Stream chair with anime royal-navy vertical/shoulder gradient
  & refined lever + curved 5-star twin-caster details.
- `Prop_BluePartition_4Panel`: 3.18m x 2.32m 4-panel ±9% watercolor sky-blue partition with 4 staggered Japanese
  schedule sheets (each with soft paper drop shadow + 4 bright 3D chrome magnets) + luminous 00623 watercolor art.
- `Prop_ArecaPalm_NE`: Slender upright bamboo-frond Areca Palm (`H ~ 2.08m`, 1.4~1.9cm narrow leaflets,
  vertex-colored emerald->sunlit chartreuse gradient, airy backlit silhouette, zero column/wall/chair collision).
- `Prop_LowCabinet_White`: 12-slat 35°-tilted crisp white louvered cabinet over soft blue-grey backing + two TRUE HOLLOW
  3.5mm-walled slanted magazine file boxes (kraft khaki & off-white) packed with 32 staggered paper sheets.
- `Prop_OakBookcase_2x2`: 3-tier x 2-col light-oak bookcase filled with 33 individual UV-mapped Japanese King Jim
  finger-hole ring binders + 6 horizontally stacked bottom grey archival boxes + top paper stack & lush trailing pothos!
- `Prop_GrayLouverUnit_SE`: Commercial window fan-coil unit with brushed silver top cover, slim side pillars,
  deep dark air plenum, and 4 sharp bright-silver-white tilted deflector louvers (`f_045` match!).
- `Prop_StreamDesk`: Compact `1.18m x 0.58m x 0.720m` white stream desk `(10.08, -3.22)` @ 22°.
"""

from __future__ import annotations

import math
import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

from .mesh_utils import (
    apply_clean_normals_and_uvs,
    create_object_from_bmesh,
    link_exclusively,
    make_beveled_box_bm,
    make_cylinder_bm,
)

FLOOR_Z = 0.0005
TABLE_TOP_Z = 0.7200
TABLE_PROP_Z = 0.7208

# Shared SE Stream Desk reference transform (100% ORTHOGONAL to room walls per BV17 f_060/f_062/f_064!)
STREAM_DESK_CENTER = (10.020, -2.920)
STREAM_DESK_YAW_DEG = 0.0


def _ensure_vcol_layer(bm: bmesh.types.BMesh, name: str = "Col"):
    layer = bm.loops.layers.color.get(name)
    if layer is None:
        layer = bm.loops.layers.color.new(name)
    return layer


def _set_face_vcol(face: bmesh.types.BMFace, col_layer, rgba: tuple[float, float, float, float]) -> None:
    for lp in face.loops:
        lp[col_layer] = rgba


def _make_slanted_box_bm(
    bm: bmesh.types.BMesh,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
    tilt_x_rad: float = 0.0,
    tilt_y_rad: float = 0.0,
    tilt_z_rad: float = 0.0,
    bevel_width: float = 0.0015,
    bevel_segments: int = 1,
    mat_index: int = 0,
) -> list[bmesh.types.BMVert]:
    """Create a beveled box centered at its bbox center and rotated by Euler (tilt_x, tilt_y, tilt_z)."""
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    verts = make_beveled_box_bm(bm, x0, x1, y0, y1, z0, z1, bevel_width=bevel_width, bevel_segments=bevel_segments, mat_index=mat_index)
    if abs(tilt_x_rad) > 1e-6 or abs(tilt_y_rad) > 1e-6 or abs(tilt_z_rad) > 1e-6:
        rmat = Euler((tilt_x_rad, tilt_y_rad, tilt_z_rad), "XYZ").to_matrix()
        bmesh.ops.rotate(bm, cent=(cx, cy, cz), matrix=rmat, verts=verts)
    return verts


def _superellipse_ring(
    bm: bmesh.types.BMesh,
    cx: float,
    cy: float,
    cz: float,
    rx: float,
    ry: float,
    rz: float,
    axis: str,
    n_pts: int = 28,
    exp_u: float = 2.4,
    exp_v: float = 2.2,
    dish_y_by_x: float = 0.0,
    tilt_x_rad: float = 0.0,
) -> list[bmesh.types.BMVert]:
    verts = []
    ct, st = math.cos(tilt_x_rad), math.sin(tilt_x_rad)
    for k in range(n_pts):
        ang = 2.0 * math.pi * k / n_pts
        ca, sa = math.cos(ang), math.sin(ang)
        su = math.copysign(abs(ca) ** (2.0 / exp_u), ca)
        sv = math.copysign(abs(sa) ** (2.0 / exp_v), sa)
        if axis == "Z":
            x = cx + rx * su
            y_local = ry * sv + dish_y_by_x * (su * su)
            y = cy + y_local * ct
            z = cz + y_local * st
        else:
            x = cx + rx * su
            y = cy
            z = cz + rz * sv - 0.006 * (su * su)
        verts.append(bm.verts.new((x, y, z)))
    return verts


def _loft_closed_rings(
    bm: bmesh.types.BMesh,
    rings: list[list[bmesh.types.BMVert]],
    mat_index: int = 0,
    cap_start: tuple[float, float, float] | None = None,
    cap_end: tuple[float, float, float] | None = None,
) -> None:
    n_pts = len(rings[0])
    for s in range(len(rings) - 1):
        r0, r1 = rings[s], rings[s + 1]
        for k in range(n_pts):
            kn = (k + 1) % n_pts
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            f.material_index = mat_index
    if cap_start is not None:
        v0 = bm.verts.new(cap_start)
        for k in range(n_pts):
            kn = (k + 1) % n_pts
            bm.faces.new((v0, rings[0][kn], rings[0][k])).material_index = mat_index
    if cap_end is not None:
        v1 = bm.verts.new(cap_end)
        for k in range(n_pts):
            kn = (k + 1) % n_pts
            bm.faces.new((v1, rings[-1][k], rings[-1][kn])).material_index = mat_index


def _build_pebble_swivel_chair_mesh(pal: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """Build master squircle-trapezoid deep-navy swivel chair mesh (faces -Y locally, bottom Z = 0.0000m)."""
    bm = bmesh.new()
    n_ring = 32

    n_ang = 64
    # Calibrated to 00623.jpg low-back conference swivel chairs: top rises ~12.5cm above 0.720m tabletop!
    z_b0, z_b1 = 0.455, 0.840
    z_mid = 0.5 * (z_b0 + z_b1)
    half_hb = 0.5 * (z_b1 - z_b0)
    p_exp = 4.6

    def _back_surface_pt(r_frac: float, y_norm: float, theta: float) -> tuple[float, float, float]:
        ca, sa = math.cos(theta), math.sin(theta)
        u_b = math.copysign(abs(ca) ** (2.0 / p_exp), ca)
        v_b = math.copysign(abs(sa) ** (2.0 / p_exp), sa)
        u = r_frac * u_b
        v = r_frac * v_b
        hw = 0.221 - 0.023 * v
        x = hw * u
        top_arch = 0.009 * max(0.0, v) * (1.0 - 0.75 * (u * u))
        z_raw = z_mid + half_hb * v + top_arch
        t_vert = max(0.0, min(1.0, (z_raw - z_b0) / (z_b1 - z_b0)))
        lumbar_push = -0.015 * math.sin(math.pi * min(1.0, t_vert / 0.56))
        recline_shift = 0.074 * (t_vert ** 1.15)
        cradle = -0.016 * (u * u)
        y = 0.186 + lumbar_push + recline_shift + cradle + 0.029 * y_norm
        return (x, y, z_raw)

    shell_stations = [
        (0.18, -1.00), (0.48, -0.98), (0.74, -0.93), (0.87, -0.80),
        (0.95, -0.56), (0.99, -0.24), (1.00, 0.00), (0.99, 0.24),
        (0.95, 0.56), (0.87, 0.80), (0.74, 0.93), (0.48, 0.98), (0.18, 1.00),
    ]
    back_rings = [
        [bm.verts.new(_back_surface_pt(r_f, y_n, 2.0 * math.pi * k / n_ang)) for k in range(n_ang)]
        for r_f, y_n in shell_stations
    ]
    _loft_closed_rings(
        bm, back_rings, mat_index=0,
        cap_start=_back_surface_pt(0.0, -1.00, 0.0),
        cap_end=_back_surface_pt(0.0, 1.00, 0.0),
    )

    n_seat_slices = 13
    seat_rings = []
    y_s0, y_s1 = -0.225, 0.215
    for s in range(n_seat_slices):
        t = 0.025 + 0.95 * (s / (n_seat_slices - 1))
        y = y_s0 + (y_s1 - y_s0) * t
        plan_env = math.sin(math.pi * t) ** 0.34
        taper = 1.0 - 0.06 * (1.0 - t)
        rx = 0.234 * plan_env * taper
        rz = 0.036 * (math.sin(math.pi * t) ** 0.38)
        waterfall = -0.012 * ((1.0 - t) ** 2.6) if t < 0.35 else 0.0
        seat_rings.append(
            _superellipse_ring(bm, 0.0, y, 0.412 + waterfall, max(0.03, rx), 0.0, max(0.008, rz), axis="Y", n_pts=n_ring, exp_u=2.6, exp_v=2.2)
        )
    _loft_closed_rings(bm, seat_rings, mat_index=0, cap_start=(0.0, y_s0 - 0.004, 0.398), cap_end=(0.0, y_s1 + 0.004, 0.410))

    # Under-seat mechanism housing + pronounced right-side height adjustment lever & paddle!
    make_beveled_box_bm(bm, -0.155, 0.155, -0.115, 0.125, 0.354, 0.384, bevel_width=0.008, bevel_segments=2, mat_index=1)
    make_beveled_box_bm(bm, -0.068, 0.068, -0.062, 0.082, 0.330, 0.358, bevel_width=0.005, bevel_segments=2, mat_index=1)
    # Tension knob under front center
    make_cylinder_bm(bm, 0.022, 0.018, 0.036, center=(0.0, -0.075, 0.324), segments=18, bevel_caps=0.003, mat_index=1)
    # Right-side height lever stem + ergonomic paddle handle (clearly visible in 00623 row 4!)
    make_cylinder_bm(bm, 0.0055, 0.0055, 0.165, center=(0.135, -0.025, 0.344), segments=12, bevel_caps=0.001, mat_index=1, rot_euler=(0, math.pi / 2, -0.18))
    make_beveled_box_bm(bm, 0.195, 0.252, -0.064, -0.016, 0.336, 0.350, bevel_width=0.0035, bevel_segments=2, mat_index=1)

    spine_pts = [
        (0.0, 0.065, 0.346, 0.030, 0.013),
        (0.0, 0.145, 0.352, 0.031, 0.014),
        (0.0, 0.205, 0.376, 0.030, 0.014),
        (0.0, 0.226, 0.418, 0.029, 0.013),
        (0.0, 0.224, 0.470, 0.028, 0.012),
        (0.0, 0.214, 0.530, 0.032, 0.011),
        (0.0, 0.218, 0.585, 0.048, 0.010),
    ]
    spine_rings = [
        _superellipse_ring(bm, sx, sy, sz, srx, sry, 0.0, axis="Z", n_pts=20, exp_u=2.4, exp_v=2.2, tilt_x_rad=math.radians(80.0 if i < 2 else (45.0 if i == 2 else 6.0)))
        for i, (sx, sy, sz, srx, sry) in enumerate(spine_pts)
    ]
    _loft_closed_rings(bm, spine_rings, mat_index=1, cap_start=(0.0, 0.055, 0.346), cap_end=(0.0, 0.220, 0.595))
    make_beveled_box_bm(bm, -0.068, 0.068, 0.206, 0.228, 0.510, 0.625, bevel_width=0.012, bevel_segments=3, mat_index=1)

    make_cylinder_bm(bm, 0.026, 0.025, 0.155, center=(0.0, 0.0, 0.165), segments=24, bevel_caps=0.002, mat_index=1)
    make_cylinder_bm(bm, 0.016, 0.016, 0.115, center=(0.0, 0.0, 0.285), segments=24, bevel_caps=0.001, mat_index=2)
    make_cylinder_bm(bm, 0.045, 0.039, 0.058, center=(0.0, 0.0, 0.090), segments=30, bevel_caps=0.003, mat_index=1)

    # Graceful arched 5-star base legs + hooded twin-wheel casters
    wheel_r = 0.0250
    for leg_i in range(5):
        az = 2.0 * math.pi * leg_i / 5.0 + math.radians(18.0)
        ca, sa = math.cos(az), math.sin(az)
        rmat = Matrix.Rotation(az, 4, "Z")
        leg_stations = [
            (0.032, 0.094, 0.022, 0.018),
            (0.095, 0.092, 0.020, 0.017),
            (0.165, 0.082, 0.017, 0.015),
            (0.232, 0.068, 0.015, 0.013),
            (0.276, 0.056, 0.014, 0.012),
        ]
        leg_rings = []
        for rad_x, lz, hw_y, hh_z in leg_stations:
            pts = [(rad_x, -hw_y, lz - hh_z), (rad_x, hw_y, lz - hh_z), (rad_x, hw_y * 0.78, lz + hh_z), (rad_x, -hw_y * 0.78, lz + hh_z)]
            leg_rings.append([bm.verts.new(rmat @ Vector(p)) for p in pts])
        _loft_closed_rings(bm, leg_rings, mat_index=1, cap_start=tuple(rmat @ Vector((0.028, 0.0, 0.094))), cap_end=tuple(rmat @ Vector((0.284, 0.0, 0.055))))

        tip_x, tip_y = 0.272 * ca, 0.272 * sa
        make_cylinder_bm(bm, 0.015, 0.016, 0.024, center=(tip_x, tip_y, 0.054), segments=16, bevel_caps=0.002, mat_index=1)
        make_cylinder_bm(bm, 0.0270, 0.0270, 0.032, center=(tip_x, tip_y, wheel_r + 0.007), segments=20, bevel_caps=0.003, mat_index=1, rot_euler=(math.pi / 2, 0.0, az + 0.25))
        perp_x, perp_y = -math.sin(az + 0.25), math.cos(az + 0.25)
        for side in (-0.0135, 0.0135):
            make_cylinder_bm(bm, wheel_r, wheel_r, 0.0095, center=(tip_x + perp_x * side, tip_y + perp_y * side, wheel_r), segments=24, bevel_caps=0.0015, mat_index=1, rot_euler=(math.pi / 2, 0.0, az + 0.25))

    zs = [v.co.z for v in bm.verts]
    bmesh.ops.translate(bm, vec=(0.0, 0.0, -min(zs)), verts=bm.verts[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    mesh = bpy.data.meshes.new("Mesh_PebbleSwivelChair_Master")
    bm.to_mesh(mesh)
    bm.free()
    for m in (pal["chair_navy"], pal["dark_metal"], pal["metal_silver"]):
        mesh.materials.append(m)
    apply_clean_normals_and_uvs(mesh, sharp_angle_deg=42.0, ensure_uvs=True)
    return mesh


def build_swivel_chairs(
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> tuple[list[bpy.types.Object], dict[str, tuple[float, float, float]]]:
    """Instantiate 4 North + 4 South chairs around `3.50 x 2.00m` Conference Table + 1 SE Stream Chair."""
    master_mesh = _build_pebble_swivel_chair_mesh(pal)

    chair_specs = [
        ("Prop_SwivelChair_01", "ANC_2FMeet_ChairN0", (7.680, 2.020, FLOOR_Z), -1.5),
        ("Prop_SwivelChair_02", "ANC_2FMeet_ChairN1", (8.560, 2.015, FLOOR_Z), 1.2),
        ("Prop_SwivelChair_03", "ANC_2FMeet_ChairN2", (9.440, 2.022, FLOOR_Z), -1.0),
        ("Prop_SwivelChair_04", "ANC_2FMeet_ChairN3", (10.320, 2.016, FLOOR_Z), 1.8),
        ("Prop_SwivelChair_05", "ANC_2FMeet_ChairS0", (7.680, -0.260, FLOOR_Z), 181.2),
        ("Prop_SwivelChair_06", "ANC_2FMeet_ChairS1", (8.560, -0.255, FLOOR_Z), 178.8),
        ("Prop_SwivelChair_07", "ANC_2FMeet_ChairS2", (9.440, -0.262, FLOOR_Z), 181.5),
        ("Prop_SwivelChair_08", "ANC_2FMeet_ChairS3", (10.320, -0.256, FLOOR_Z), 178.5),
        ("Prop_SwivelChair_09", "ANC_2FMeet_StreamChair", (10.650, -2.530, FLOOR_Z), -90.0),
    ]

    objs = []
    anchor_map: dict[str, tuple[float, float, float]] = {}
    for name, anc_name, loc, yaw_deg in chair_specs:
        obj = bpy.data.objects.new(name, master_mesh.copy())
        link_exclusively(obj, col)
        obj.location = Vector(loc)
        obj.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
        objs.append(obj)
        anchor_map[anc_name] = (loc[0], loc[1], yaw_deg)
    return objs, anchor_map


def build_conference_table(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> bpy.types.Object:
    """Build `3.50m x 2.00m x 0.720m` twin-row wide white modular conference island table (`Prop_ConfTable`).

    Gate 2.5 refinements (matching `00623.jpg` row 4 left):
    - 6 modular glossy white top panels (center Y=0 seam + 2 transverse X seams at ±0.583m)
    - Dual-layer edge profile: upper thick glossy white top (`28mm`) + lower slim recessed light-grey trim band (`14mm`)
    - Flush brushed bronze-grey power/cable grommet lid on North-mid panel (`X in [8.50, 8.88], Y in [1.46, 1.62], Z=0.7204m`)
    - Recessed grey pedestal split strictly along `Y = 0` so the West front face displays the iconic vertical center seam!
    """
    bm = bmesh.new()
    total_h = TABLE_TOP_Z - FLOOR_Z  # 0.7195m -> world top strictly Z = 0.7200m
    top_up_t = 0.028
    top_lo_t = 0.014
    z_mid = total_h - top_up_t
    z_top0 = z_mid - top_lo_t
    half_x = 1.750  # 3.50m
    half_y = 1.000  # 2.00m
    seam_half = 0.0014

    # 1. Six modular glossy white upper panels (mat 0 = white_top)
    x_spans = [(-half_x, -0.583 - seam_half), (-0.583 + seam_half, 0.583 - seam_half), (0.583 + seam_half, half_x)]
    y_spans = [(-half_y, -seam_half), (seam_half, half_y)]
    for sx0, sx1 in x_spans:
        for sy0, sy1 in y_spans:
            make_beveled_box_bm(bm, sx0, sx1, sy0, sy1, z_mid, total_h, bevel_width=0.0032, bevel_segments=3, mat_index=0)

    # 2. Lower recessed slim light-grey edge band around all 4 sides (dual-layer edge trim! mat 4 = table_edge_grey)
    make_beveled_box_bm(
        bm, -half_x + 0.0018, half_x - 0.0018, -half_y + 0.0018, half_y - 0.0018,
        z_top0, z_mid - 0.0003, bevel_width=0.0020, bevel_segments=2, mat_index=4
    )

    # 3. Crisp dark-grey hairline groove fillers along Y=0 and X=±0.583 seams (mat 3 = seam_groove)
    make_beveled_box_bm(bm, -half_x + 0.015, half_x - 0.015, -0.010, 0.010, z_mid + 0.001, total_h - 0.0032, bevel_width=0.0008, mat_index=3)
    for tx in (-0.583, 0.583):
        make_beveled_box_bm(bm, tx - 0.010, tx + 0.010, -half_y + 0.015, half_y - 0.015, z_mid + 0.001, total_h - 0.0032, bevel_width=0.0008, mat_index=3)

    # 4. Flush rectangular brushed bronze-grey power cable grommet box lid on North-mid panel (`00623.jpg` row 4 left!)
    # Local x in [-0.52, -0.10], y in [0.40, 0.60] -> World X in [8.48, 8.90], Y in [1.44, 1.64], top Z = 0.7204m!
    gx0, gx1 = -0.520, -0.100
    gy0, gy1 = 0.400, 0.600
    gz_top = total_h + 0.0004  # world Z = 0.7204m (strictly clear of all tabletop props!)
    # Outer metallic perimeter trim
    make_beveled_box_bm(bm, gx0, gx1, gy0, gy1, total_h - 0.0018, gz_top - 0.0001, bevel_width=0.0005, bevel_segments=1, mat_index=3)
    # Twin flip-lid leaves with crisp 3mm center cable-brush seam
    make_beveled_box_bm(bm, gx0 + 0.012, gx1 - 0.012, gy0 + 0.010, 0.5 * (gy0 + gy1) - 0.0020, total_h - 0.0012, gz_top, bevel_width=0.0005, bevel_segments=1, mat_index=5)
    make_beveled_box_bm(bm, gx0 + 0.012, gx1 - 0.012, 0.5 * (gy0 + gy1) + 0.0020, gy1 - 0.010, total_h - 0.0012, gz_top, bevel_width=0.0005, bevel_segments=1, mat_index=5)

    # 5. Recessed structural under-frame apron (mat 2 = dark_metal)
    make_beveled_box_bm(bm, -1.46, 1.46, -0.68, 0.68, z_top0 - 0.040, z_top0 - 0.0005, bevel_width=0.003, bevel_segments=2, mat_index=2)

    # 6. Recessed grey pedestal split strictly along Y = 0 so the West front face (`x=-1.400`) has the crisp vertical center seam!
    ped_z0 = 0.008
    ped_z1 = z_top0 - 0.0405
    ped_gap = 0.0038
    make_beveled_box_bm(bm, -1.400, 1.400, -0.620, -ped_gap, ped_z0, ped_z1, bevel_width=0.0038, bevel_segments=2, mat_index=1)
    make_beveled_box_bm(bm, -1.400, 1.400, ped_gap, 0.620, ped_z0, ped_z1, bevel_width=0.0038, bevel_segments=2, mat_index=1)
    # Recessed dark vertical seam channel right between North & South pedestal panels
    make_beveled_box_bm(bm, -1.394, 1.394, -ped_gap - 0.002, ped_gap + 0.002, ped_z0 + 0.002, ped_z1 - 0.002, bevel_width=0.001, bevel_segments=1, mat_index=3)

    for gx in (-1.30, -0.12, 0.12, 1.30):
        for gy in (-0.54, 0.54):
            make_cylinder_bm(bm, 0.018, 0.018, ped_z0, center=(gx, gy, 0.5 * ped_z0), segments=16, bevel_caps=0.001, mat_index=2)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return create_object_from_bmesh(
        "Prop_ConfTable",
        bm,
        [pal["white_top"], pal["metal_grey"], pal["dark_metal"], pal["seam_groove"], pal["table_edge_grey"], pal["grommet_bronze"]],
        col,
        reset_bottom_center=True,
        world_loc=(9.000, 0.880, FLOOR_Z),
    )


def _add_sculpted_wide_leaf(
    bm: bmesh.types.BMesh,
    base_xyz: tuple[float, float, float],
    az_rad: float,
    elev_rad: float,
    length: float,
    max_w: float,
    droop: float,
    mat_index: int,
    col_layer=None,
    col_base: tuple[float, float, float] = (0.11, 0.36, 0.06),
    col_tip: tuple[float, float, float] = (0.36, 0.64, 0.13),
    heart_shaped: bool = False,
) -> None:
    n_seg = 6
    thick = 0.0015
    rmat = Matrix.Rotation(az_rad, 4, "Z") @ Matrix.Rotation(-elev_rad, 4, "Y")
    base = Vector(base_xyz)
    top_rows, bot_rows = [], []
    t_vals = []
    for i in range(n_seg + 1):
        t = i / n_seg
        t_vals.append(t)
        if heart_shaped:
            # Plump heart-shaped pothos/ivy profile (widest near base t~0.32, tapering smoothly to crisp point!)
            w = max_w * (math.sin(math.pi * (t ** 0.58)) ** 0.72) + 0.0012 * (1.0 - t)
        else:
            w = max_w * (math.sin(math.pi * (t ** 0.75)) ** 0.82) + 0.0012 * (1.0 - t)
        x = length * t
        z_arch = -droop * (t * t)
        v_fold = 0.0032 * math.sin(math.pi * t)
        pts_local = [Vector((x, -w, z_arch + v_fold)), Vector((x, 0.0, z_arch)), Vector((x, w, z_arch + v_fold))]
        top_rows.append([bm.verts.new(base + rmat @ (p + Vector((0, 0, 0.5 * thick)))) for p in pts_local])
        bot_rows.append([bm.verts.new(base + rmat @ (p - Vector((0, 0, 0.5 * thick)))) for p in pts_local])

    for i in range(n_seg):
        tm = 0.5 * (t_vals[i] + t_vals[i + 1])
        rgba = (
            col_base[0] * (1.0 - tm) + col_tip[0] * tm,
            col_base[1] * (1.0 - tm) + col_tip[1] * tm,
            col_base[2] * (1.0 - tm) + col_tip[2] * tm,
            1.0,
        )
        faces_i = []
        for c in range(2):
            faces_i.append(bm.faces.new((top_rows[i][c], top_rows[i + 1][c], top_rows[i + 1][c + 1], top_rows[i][c + 1])))
            faces_i.append(bm.faces.new((bot_rows[i][c], bot_rows[i][c + 1], bot_rows[i + 1][c + 1], bot_rows[i + 1][c])))
        faces_i.append(bm.faces.new((bot_rows[i][0], bot_rows[i + 1][0], top_rows[i + 1][0], top_rows[i][0])))
        faces_i.append(bm.faces.new((top_rows[i][2], top_rows[i + 1][2], bot_rows[i + 1][2], bot_rows[i][2])))
        for f in faces_i:
            f.material_index = mat_index
            if col_layer is not None:
                _set_face_vcol(f, col_layer, rgba)


def build_tabletop_planters(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Build 2 vibrant glossy white ceramic mini planters along conference table center seam (`00623.jpg` row 4 left!)."""
    objs = []
    specs = [
        ("Prop_TablePlant_01", (8.460, 0.880, TABLE_PROP_Z), 0),
        ("Prop_TablePlant_02", (9.560, 0.880, TABLE_PROP_Z), 1),
    ]
    for name, loc, variant in specs:
        bm = bmesh.new()
        col_layer = _ensure_vcol_layer(bm, "Col")
        pot_h = 0.114
        r_bot = 0.048 if variant == 1 else 0.052
        r_top = 0.058
        segs = 32
        prof = [
            (0.0, 0.0), (r_bot - 0.003, 0.0), (r_bot, 0.003), (r_top, pot_h - 0.004),
            (r_top - 0.0025, pot_h), (r_top - 0.006, pot_h), (r_top - 0.008, pot_h - 0.004), (r_top - 0.009, pot_h - 0.016),
        ]
        rings = [
            [bm.verts.new((r * math.cos(2.0 * math.pi * k / segs), r * math.sin(2.0 * math.pi * k / segs), z)) for r, z in prof]
            for k in range(segs)
        ]
        for k in range(segs):
            kn = (k + 1) % segs
            for p in range(1, len(prof) - 1):
                f = bm.faces.new((rings[k][p], rings[kn][p], rings[kn][p + 1], rings[k][p + 1]))
                f.material_index = 0
        v_bot = bm.verts.new((0.0, 0.0, 0.0))
        v_soil = bm.verts.new((0.0, 0.0, pot_h - 0.014))
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((v_bot, rings[kn][1], rings[k][1])).material_index = 0
            bm.faces.new((v_soil, rings[k][-1], rings[kn][-1])).material_index = 1

        if variant == 0:
            # Lush, crisp multi-tiered bright-emerald leafy rosette bursting over pot rim!
            for tier, (n_l, elev, l_len, lw, droop, z_start, c_base, c_tip) in enumerate([
                (9, 22.0, 0.106, 0.028, 0.032, pot_h - 0.008, (0.09, 0.34, 0.05), (0.28, 0.56, 0.11)),
                (8, 44.0, 0.095, 0.025, 0.018, pot_h + 0.003, (0.12, 0.39, 0.06), (0.36, 0.65, 0.13)),
                (6, 66.0, 0.076, 0.020, 0.009, pot_h + 0.012, (0.16, 0.44, 0.08), (0.44, 0.72, 0.16)),
            ]):
                for li in range(n_l):
                    az = 2.0 * math.pi * li / n_l + tier * 0.42
                    _add_sculpted_wide_leaf(
                        bm, (0.008 * math.cos(az), 0.008 * math.sin(az), z_start),
                        az, math.radians(elev), l_len, lw, droop, mat_index=2,
                        col_layer=col_layer, col_base=c_base, col_tip=c_tip, heart_shaped=True,
                    )
        else:
            # Crisp vibrant spiky upright dracaena/sansevieria sword crown!
            for li in range(16):
                az = 2.0 * math.pi * li / 16.0 + (0.18 if li % 2 else 0.0)
                elev = 54.0 + 24.0 * ((li % 4) / 3.0)
                l_len = 0.118 + 0.038 * ((li + 1) % 3)
                _add_sculpted_wide_leaf(
                    bm, (0.012 * math.cos(az), 0.012 * math.sin(az), pot_h - 0.010),
                    az, math.radians(elev), l_len, 0.0155, 0.010, mat_index=2,
                    col_layer=col_layer, col_base=(0.10, 0.35, 0.06), col_tip=(0.40, 0.68, 0.14),
                )

        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        objs.append(
            create_object_from_bmesh(name, bm, [pal["ceramic_white"], pal["soil_dark"], pal["foliage_green"]], col, reset_bottom_center=True, world_loc=loc, sharp_angle_deg=45.0)
        )
    return objs


def build_blue_partition_4panel(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> bpy.types.Object:
    """Build `3.42m x 2.675m` near-ceiling 4-panel semi-matte sky-blue PVC plastic partition (`X in [8.240, 11.660]m, Y = -1.586m`).

    Photogrammetrically locked to `00623.jpg` & `BV17` (`f_017..f_028`, `f_060`):
    - Exact height `total_h = 2.675m` (`y_top = 68px` vs `y_ceiling = 61px` on East wall -> 4.5cm below 2.720m ceiling;
      completely blocks Window #2 behind the mobile whiteboard in `f_028` & `f_060`!).
    - Exact 4x0.85m module span `total_w = 3.420m` (`X in [8.240, 11.660]m`), matching `00623.jpg` right-edge West post!
    - All 4 staggered Japanese schedule sheets + 16 silver magnets + West Panel 0 framed art at exact pixel-solved Z heights!
    """
    bm = bmesh.new()
    uv0 = bm.loops.layers.uv.new("UVMap")
    uv1 = bm.loops.layers.uv.new("LightmapUV")

    n_panels = 4
    total_w = 3.420
    half_w = 0.5 * total_w
    post_w = 0.026
    post_d = 0.034
    total_h = 2.675
    foot_h = 0.009
    panel_pitch = (total_w - post_w) / n_panels

    # 1. Posts & T-feet (mat 1 = metal_silver, mat 2 = dark_metal)
    # East-most wall post (`i == n_panels`) uses a compact 40mm wall base so Oak Bookcase sits flush against the partition!
    for i in range(n_panels + 1):
        px = -half_w + 0.5 * post_w + i * panel_pitch
        flen = 0.040 if i == n_panels else 0.300
        make_beveled_box_bm(bm, px - 0.018, px + 0.018, -0.5 * flen, 0.5 * flen, 0.0025, 0.0025 + foot_h, bevel_width=0.002, mat_index=1)
        if flen > 0.080:
            for gy in (-0.5 * flen + 0.022, 0.5 * flen - 0.022):
                make_cylinder_bm(bm, 0.013, 0.013, 0.0025, center=(px, gy, 0.00125), segments=14, bevel_caps=0.0005, mat_index=2)
        else:
            make_cylinder_bm(bm, 0.012, 0.012, 0.0025, center=(px, 0.0, 0.00125), segments=14, bevel_caps=0.0005, mat_index=2)
        make_beveled_box_bm(bm, px - 0.5 * post_w, px + 0.5 * post_w, -0.5 * post_d, 0.5 * post_d, 0.0025 + foot_h, total_h, bevel_width=0.003, mat_index=1)

    # 2. Four seamless semi-matte sky-blue PVC plastic panels (mat 0 = partition_blue) with clean per-panel UVs
    bot_rail_z0, bot_rail_z1 = 0.036, 0.054
    top_rail_z0, top_rail_z1 = total_h - 0.020, total_h - 0.002
    pz0 = bot_rail_z1 + 0.0003
    pz1 = top_rail_z0 - 0.0003

    for i in range(n_panels):
        px0 = -half_w + post_w + i * panel_pitch + 0.0003
        px1 = -half_w + (i + 1) * panel_pitch - 0.0003
        make_beveled_box_bm(bm, px0, px1, -0.015, 0.015, bot_rail_z0, bot_rail_z1, bevel_width=0.0018, mat_index=1)
        make_beveled_box_bm(bm, px0, px1, -0.015, 0.015, top_rail_z0, top_rail_z1, bevel_width=0.0018, mat_index=1)
        p_verts = make_beveled_box_bm(bm, px0, px1, -0.0135, 0.0135, pz0, pz1, bevel_width=0.004, bevel_segments=2, mat_index=0)
        p_vset = set(p_verts)
        # Subtle UV flip/offset per panel so adjacent panels never look identically stamped!
        u_flip = (i % 2 == 1)
        v_flip = (i >= 2)
        for f in bm.faces:
            if f.material_index == 0 and all(v in p_vset for v in f.verts):
                for lp in f.loops:
                    co = lp.vert.co
                    u = max(0.0, min(1.0, (co.x - px0) / max(1e-5, px1 - px0)))
                    v = max(0.0, min(1.0, (co.z - pz0) / max(1e-5, pz1 - pz0)))
                    lp[uv0].uv = (1.0 - u if u_flip else u, 1.0 - v if v_flip else v)
                    lp[uv1].uv = lp[uv0].uv

    pinned_faces: set[bmesh.types.BMFace] = set()

    def _add_north_uv_quad(
        qx0: float, qx1: float, qy: float, qz0: float, qz1: float,
        u0: float, u1: float, v0: float, v1: float, mat_idx: int,
    ) -> None:
        bv0 = bm.verts.new((qx1, qy, qz0))
        bv1 = bm.verts.new((qx0, qy, qz0))
        bv2 = bm.verts.new((qx0, qy, qz1))
        bv3 = bm.verts.new((qx1, qy, qz1))
        fq = bm.faces.new((bv0, bv1, bv2, bv3))
        fq.material_index = mat_idx
        fq.smooth = False
        for lp, uvc in zip(fq.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
            lp[uv0].uv = uvc
            lp[uv1].uv = uvc
        pinned_faces.add(fq)

    # 3. North Facade (+Y): ALL 4 Staggered Japanese Schedule Sheets at exact 00623.jpg pixel-solved Z heights!
    y_n = 0.0140
    sched_uv_slots = [
        (16.0 / 2048.0, 244.0 / 2048.0, 1056.0 / 2048.0, 2016.0 / 2048.0),   # Sheet 0: Weekly Timetable
        (260.0 / 2048.0, 488.0 / 2048.0, 1056.0 / 2048.0, 2016.0 / 2048.0),  # Sheet 1: 283 Office Notice
        (504.0 / 2048.0, 732.0 / 2048.0, 1056.0 / 2048.0, 2016.0 / 2048.0),  # Sheet 2: Lesson Roster
        (748.0 / 2048.0, 976.0 / 2048.0, 1056.0 / 2048.0, 2016.0 / 2048.0),  # Sheet 3: Upper Unit Memo
    ]
    # (panel_idx, z0, z1, width, x_offset, uv_slot) -> exact 1px photogrammetric solve from 00623.jpg!
    schedule_placements = [
        (3, 1.25, 1.94, 0.29, 0.00, 0),     # East-most panel: 1 tall sheet
        (2, 0.99, 1.86, 0.35, 0.02, 1),     # 2nd panel: 1 large central timetable
        (1, 1.56, 2.05, 0.28, -0.075, 3),   # 3rd panel UPPER-WEST sheet
        (1, 0.87, 1.47, 0.29, +0.075, 2),   # 3rd panel LOWER-EAST sheet
    ]
    for p_idx, sz0, sz1, sw, x_off, s_slot in schedule_placements:
        pcx = -half_w + 0.5 * post_w + (p_idx + 0.5) * panel_pitch + x_off
        sx0, sx1 = pcx - 0.5 * sw, pcx + 0.5 * sw
        # Soft paper drop-shadow rim offset slightly down & West behind the paper (mat 5 = paper_shadow)
        make_beveled_box_bm(bm, sx0 - 0.005, sx1 - 0.002, y_n, y_n + 0.0007, sz0 - 0.006, sz1 - 0.002, bevel_width=0.0002, bevel_segments=1, mat_index=5)
        # Crisp white paper sheet thickness (mat 6 = paper_white)
        make_beveled_box_bm(bm, sx0, sx1, y_n + 0.0008, y_n + 0.0026, sz0, sz1, bevel_width=0.0004, bevel_segments=1, mat_index=6)
        # High-res UV-mapped Japanese schedule front quad (mat 3 = posters_atlas)
        su0, su1, sv0, sv1 = sched_uv_slots[s_slot]
        _add_north_uv_quad(sx0 + 0.001, sx1 - 0.001, y_n + 0.0030, sz0 + 0.001, sz1 - 0.001, su0, su1, sv0, sv1, mat_idx=3)
        # 4 bright 3D cylindrical silver magnetic pins (`r=4.2mm`, mat 4 = chrome_magnet)
        for mx in (sx0 + 0.015, sx1 - 0.015):
            for mz in (sz0 + 0.015, sz1 - 0.015):
                make_cylinder_bm(
                    bm, 0.0044, 0.0042, 0.0034,
                    center=(mx, y_n + 0.0046, mz), segments=16, bevel_caps=0.0008,
                    mat_index=4, rot_euler=(math.pi / 2, 0, 0),
                )

    # 4. Silver-Framed Vibrant 00623 Abstract Watercolor Geometric Art on Panel 0 (`Z in [0.85, 1.77]m`!)
    art_cx = -half_w + 0.5 * post_w + 0.5 * panel_pitch
    aw, ah = 0.48, 0.92
    ax0, ax1 = art_cx - 0.5 * aw, art_cx + 0.5 * aw
    az0, az1 = 0.85, 0.85 + ah
    ft = 0.015
    make_beveled_box_bm(bm, ax0, ax0 + ft, y_n, y_n + 0.013, az0, az1, bevel_width=0.0018, mat_index=1)
    make_beveled_box_bm(bm, ax1 - ft, ax1, y_n, y_n + 0.013, az0, az1, bevel_width=0.0018, mat_index=1)
    make_beveled_box_bm(bm, ax0 + ft + 0.0002, ax1 - ft - 0.0002, y_n, y_n + 0.013, az0, az0 + ft, bevel_width=0.0018, mat_index=1)
    make_beveled_box_bm(bm, ax0 + ft + 0.0002, ax1 - ft - 0.0002, y_n, y_n + 0.013, az1 - ft, az1, bevel_width=0.0018, mat_index=1)
    ix0, ix1, iz0, iz1 = ax0 + ft, ax1 - ft, az0 + ft, az1 - ft
    make_beveled_box_bm(bm, ix0, ix1, y_n, y_n + 0.006, iz0, iz1, bevel_width=0.0006, mat_index=1)
    # Atlas Region B mapped onto luminous `art_vibrant` (mat 7)
    _add_north_uv_quad(
        ix0 + 0.001, ix1 - 0.001, y_n + 0.0068, iz0 + 0.001, iz1 - 0.001,
        1056.0 / 2048.0, 2016.0 / 2048.0, 1056.0 / 2048.0, 2016.0 / 2048.0,
        mat_idx=7,
    )

    for f in bm.faces:
        if f.material_index in (0, 3, 7) or f in pinned_faces:
            continue
        for lp in f.loops:
            co = lp.vert.co
            lp[uv0].uv = (co.x * 0.5, co.z * 0.5)
            lp[uv1].uv = lp[uv0].uv

    bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f not in pinned_faces])
    return create_object_from_bmesh(
        "Prop_BluePartition_4Panel",
        bm,
        [
            pal["partition_blue"], pal["metal_silver"], pal["dark_metal"], pal["posters_atlas"],
            pal["chrome_magnet"], pal["paper_shadow"], pal["paper_white"], pal["art_vibrant"],
        ],
        col,
        reset_bottom_center=True,
        world_loc=(9.950, -1.586, FLOOR_Z),
    )


def build_areca_palm_ne(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> bpy.types.Object:
    """Build tall airy slender bamboo-frond Areca Palm (`Prop_ArecaPalm_NE`, H ~ 2.08m) matching `00623.jpg` row 2 left!

    Key botanical fidelity:
    - 26 thin upright-to-fanning bamboo-like canes across 5 graceful height tiers (`1.06m..2.08m`)
    - 18~22 pairs of ultra-slender lance-shaped bamboo leaflets per cane (width 1.4~1.9cm, length 22~30cm!)
    - Vertex-colored deep emerald base -> translucent sunny chartreuse-yellow-green tip gradient
    - Exact room-boundary / NE-column / Chair #04 clearance clamping -> airy 0.44m fan spread with ZERO BVH collision!
    """
    bm = bmesh.new()
    col_layer = _ensure_vcol_layer(bm, "Col")
    palm_wx, palm_wy = 11.060, 2.940

    pot_h = 0.370
    segs = 36
    prof = [
        (0.0, 0.0), (0.118, 0.0), (0.125, 0.006), (0.148, 0.140), (0.156, 0.265),
        (0.150, 0.345), (0.146, pot_h - 0.004), (0.140, pot_h), (0.132, pot_h),
        (0.128, pot_h - 0.005), (0.126, pot_h - 0.032),
    ]
    rings = [
        [bm.verts.new((r * math.cos(2.0 * math.pi * k / segs), r * math.sin(2.0 * math.pi * k / segs), z)) for r, z in prof]
        for k in range(segs)
    ]
    for k in range(segs):
        kn = (k + 1) % segs
        for p in range(1, len(prof) - 1):
            bm.faces.new((rings[k][p], rings[kn][p], rings[kn][p + 1], rings[k][p + 1])).material_index = 0
    v_bot = bm.verts.new((0.0, 0.0, 0.0))
    v_soil = bm.verts.new((0.0, 0.0, pot_h - 0.028))
    for k in range(segs):
        kn = (k + 1) % segs
        bm.faces.new((v_bot, rings[kn][1], rings[k][1])).material_index = 0
        bm.faces.new((v_soil, rings[k][-1], rings[kn][-1])).material_index = 1

    def _clamp_palm_pt(pt: Vector) -> None:
        """Keep every leaflet tip strictly clear of East/North walls, NE column [11.30, 3.284], and Chair #04!"""
        wx = palm_wx + pt.x
        wy = palm_wy + pt.y
        # 1. Room East & North window trim walls (32mm margin)
        if wx > 11.635:
            wx = 11.635
        if wy > 3.620:
            wy = 3.620
        # 2. NE Structural Square Column [11.300, 11.680] x [3.284, 3.664] (26mm margin -> 11.274, 3.258)
        if wx > 11.274 and wy > 3.258:
            dx_c = wx - 11.274
            dy_c = wy - 3.258
            if dx_c < dy_c:
                wx = 11.274
            else:
                wy = 3.258
        # 3. Chair #04 exclusion box [10.031, 10.605] x [1.982, 2.539] (32mm margin -> X < 10.638 and Y < 2.572)
        if wx < 10.638 and wy < 2.572:
            if (10.638 - wx) < (2.572 - wy):
                wx = 10.638
            else:
                wy = 2.572
        # 4. Also keep clear of ConfTable NE corner [7.25, 10.75] x [0.04, 2.04]
        if wy < 2.52:
            wy = 2.52
        pt.x = wx - palm_wx
        pt.y = wy - palm_wy

    # 5 upright-fanning slender bamboo-palm frond tiers (26 canes total, reaching 2.08m high!)
    # (count, base_r, az_off, h_peak, r_reach, droop_tip, n_leaflets, lf_len, lf_half_w)
    frond_tiers = [
        (6, 0.042, 0.12, 1.06, 0.28, 0.08, 16, 0.225, 0.0076),
        (6, 0.036, 0.58, 1.38, 0.31, 0.09, 18, 0.255, 0.0080),
        (6, 0.028, 0.28, 1.66, 0.30, 0.08, 20, 0.280, 0.0082),
        (5, 0.020, 0.78, 1.90, 0.26, 0.06, 20, 0.270, 0.0078),
        (3, 0.012, 0.40, 2.08, 0.18, 0.04, 18, 0.245, 0.0074),
    ]
    for tier_idx, (count, base_r, az_off, h_peak, r_reach, droop_tip, n_leaflets, lf_len, lf_hw) in enumerate(frond_tiers):
        for fi in range(count):
            az = 2.0 * math.pi * fi / count + az_off + 0.08 * math.sin(fi * 2.1 + tier_idx)
            ca, sa = math.cos(az), math.sin(az)
            perp = Vector((-sa, ca, 0.0))
            rad_dir = Vector((ca, sa, 0.0))

            n_spine = 14
            spine_pts = []
            for s in range(n_spine + 1):
                u = s / n_spine
                # Graceful upright curve fanning out softly near upper half!
                r_cur = base_r + (r_reach - base_r) * (u ** 1.42)
                z_rise = (pot_h - 0.025) + (h_peak - (pot_h - 0.025)) * math.sin(0.5 * math.pi * (u ** 0.78))
                z_cur = z_rise - droop_tip * (max(0.0, u - 0.58) / 0.42) ** 2.2
                p = rad_dir * r_cur + Vector((0.0, 0.0, z_cur))
                _clamp_palm_pt(p)
                spine_pts.append(p)

            spine_tans = [
                (spine_pts[1] - spine_pts[0]).normalized() if s == 0 else (
                    (spine_pts[-1] - spine_pts[-2]).normalized() if s == n_spine else (spine_pts[s + 1] - spine_pts[s - 1]).normalized()
                )
                for s in range(n_spine + 1)
            ]
            # Ultra-slender bamboo-like cane stalk (`rad 0.0048 -> 0.0010`)
            cane_rings = []
            for s, (sp, tan) in enumerate(zip(spine_pts, spine_tans)):
                u = s / n_spine
                rad_cane = 0.0048 * (1.0 - 0.78 * u) + 0.0010
                up_n = perp.cross(tan).normalized()
                cane_rings.append([bm.verts.new(sp + (perp * math.cos(2.0 * math.pi * k / 5.0) + up_n * math.sin(2.0 * math.pi * k / 5.0)) * rad_cane) for k in range(5)])
            _loft_closed_rings(bm, cane_rings, mat_index=2, cap_end=tuple(spine_pts[-1] + spine_tans[-1] * 0.006))

            # Crisp V-folded razor-slender bamboo-palm leaflets radiating upward & outward!
            for li in range(n_leaflets):
                u = 0.24 + 0.74 * (li / max(1, n_leaflets - 1))
                f_idx = min(n_spine - 1, int(u * n_spine))
                frac = u * n_spine - f_idx
                sp = spine_pts[f_idx].lerp(spine_pts[f_idx + 1], frac)
                tan = spine_tans[f_idx].lerp(spine_tans[f_idx + 1], frac).normalized()
                up_n = perp.cross(tan).normalized()
                env = math.sin(math.pi * ((li + 0.5) / (n_leaflets + 0.6))) ** 0.52
                cur_len = lf_len * (0.45 + 0.55 * env)
                cur_w = lf_hw * (0.58 + 0.42 * env)

                # Rich deep emerald at lower/inner base -> luminous translucent chartreuse-yellow-green at upper/outer tips!
                h_fac = min(1.0, max(0.0, (sp.z - 0.55) / 1.45))
                c_root = (0.09 + 0.05 * h_fac, 0.31 + 0.08 * h_fac, 0.04 + 0.02 * h_fac, 1.0)
                c_mid = (0.19 + 0.09 * h_fac, 0.48 + 0.10 * h_fac, 0.07 + 0.03 * h_fac, 1.0)
                c_tip = (0.40 + 0.12 * h_fac, 0.66 + 0.10 * h_fac, 0.12 + 0.04 * h_fac, 1.0)

                for side in (-1.0, 1.0):
                    # Crisp upward-swept bamboo-leaf spray angle (less droop, more lively upward splay!)
                    dir_leaf = (tan * 0.72 + perp * (side * 0.64) + up_n * 0.32).normalized()
                    side_w_dir = (tan * (-side * 0.50) + perp * 0.48 + up_n * 0.38).normalized()
                    p0 = sp.copy()
                    p1 = sp + dir_leaf * (0.42 * cur_len) + Vector((0, 0, 0.014))
                    p2 = sp + dir_leaf * (0.78 * cur_len) + Vector((0, 0, 0.006))
                    p3 = sp + dir_leaf * cur_len - Vector((0, 0, 0.014))
                    for pt in (p1, p2, p3):
                        _clamp_palm_pt(pt)
                    v0 = bm.verts.new(p0)
                    v1a, v1b = bm.verts.new(p1 - side_w_dir * cur_w), bm.verts.new(p1 + side_w_dir * cur_w)
                    v2a, v2b = bm.verts.new(p2 - side_w_dir * (0.52 * cur_w)), bm.verts.new(p2 + side_w_dir * (0.52 * cur_w))
                    v3 = bm.verts.new(p3)
                    f0 = bm.faces.new((v0, v1b, v1a))
                    f1 = bm.faces.new((v1a, v1b, v2b, v2a))
                    f2 = bm.faces.new((v2a, v2b, v3))
                    for f, rgba in ((f0, c_root), (f1, c_mid), (f2, c_tip)):
                        f.material_index = 3
                        _set_face_vcol(f, col_layer, rgba)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    zs = [v.co.z for v in bm.verts]
    bmesh.ops.translate(bm, vec=(0.0, 0.0, -min(zs)), verts=bm.verts[:])

    mesh = bpy.data.meshes.new("Prop_ArecaPalm_NE")
    bm.to_mesh(mesh)
    bm.free()
    for m in (pal["ceramic_white"], pal["soil_dark"], pal["stem_green"], pal["palm_foliage"]):
        mesh.materials.append(m)
    apply_clean_normals_and_uvs(mesh, sharp_angle_deg=48.0, ensure_uvs=True)

    obj = bpy.data.objects.new("Prop_ArecaPalm_NE", mesh)
    link_exclusively(obj, col)
    obj.location = Vector((palm_wx, palm_wy, FLOOR_Z))
    return obj


def _add_hollow_slanted_file_box(
    bm: bmesh.types.BMesh,
    x0: float,
    x1: float,
    y_front: float,
    y_back: float,
    z_base: float,
    h_front: float,
    h_back: float,
    wall_t: float,
    box_mat_idx: int,
    paper_mat_indices: list[int],
    seed_offset: int,
) -> None:
    """Build a TRUE HOLLOW 3.5mm-walled front-low-to-back-high slanted file magazine holder stuffed with 16 staggered papers!"""
    # 1. Bottom plate
    make_beveled_box_bm(bm, x0, x1, y_front, y_back, z_base, z_base + wall_t, bevel_width=0.0005, bevel_segments=1, mat_index=box_mat_idx)
    # 2. Low front lip (`y_front .. y_front + wall_t`, height `h_front`)
    make_beveled_box_bm(bm, x0, x1, y_front, y_front + wall_t, z_base + wall_t, z_base + h_front, bevel_width=0.0006, bevel_segments=1, mat_index=box_mat_idx)
    # 3. Tall back wall (`y_back - wall_t .. y_back`, height `h_back`)
    make_beveled_box_bm(bm, x0, x1, y_back - wall_t, y_back, z_base + wall_t, z_base + h_back, bevel_width=0.0006, bevel_segments=1, mat_index=box_mat_idx)

    # 4. Left & right slanted trapezoid side walls (true closed manifold 3.5mm-thick walls!)
    for sx0, sx1 in ((x0, x0 + wall_t), (x1 - wall_t, x1)):
        # Profile in (y, z): front-low -> front-mid -> back-high -> back-bot -> front-bot
        y_kink = y_front + 0.34 * (y_back - y_front)
        z_kink = z_base + h_front + 0.012
        prof = [
            (y_front, z_base + wall_t),
            (y_back, z_base + wall_t),
            (y_back, z_base + h_back),
            (y_kink, z_kink),
            (y_front, z_base + h_front),
        ]
        v_left = [bm.verts.new((sx0, py, pz)) for py, pz in prof]
        v_right = [bm.verts.new((sx1, py, pz)) for py, pz in prof]
        f_l = bm.faces.new(list(reversed(v_left)))
        f_r = bm.faces.new(v_right)
        f_l.material_index = box_mat_idx
        f_r.material_index = box_mat_idx
        n_p = len(prof)
        for k in range(n_p):
            kn = (k + 1) % n_p
            f_e = bm.faces.new((v_left[k], v_left[kn], v_right[kn], v_right[k]))
            f_e.material_index = box_mat_idx

    # 5. Pack 16 individual thin staggered vertical documents/folders protruding richly out of the hollow box!
    inner_x0 = x0 + wall_t + 0.004
    inner_x1 = x1 - wall_t - 0.004
    inner_w = inner_x1 - inner_x0
    n_sheets = 16
    for si in range(n_sheets):
        frac = (si + 0.5) / n_sheets
        xc = inner_x0 + inner_w * frac
        # Deterministic organic height, thickness, depth & slight lean variation
        h_var = 0.222 + 0.062 * ((math.sin(si * 2.7 + seed_offset) * 0.5 + 0.5))
        th = 0.0024 + 0.0018 * ((si + seed_offset) % 3 == 0)
        y_s0 = y_front + wall_t + 0.006 + 0.022 * ((si * 3 + seed_offset) % 4) / 3.0
        y_s1 = y_back - wall_t - 0.006 - 0.012 * ((si * 5 + seed_offset) % 3) / 2.0
        lean_y = math.radians(-2.2 + 4.4 * ((si % 5) / 4.0))
        p_mat = paper_mat_indices[(si * 3 + seed_offset) % len(paper_mat_indices)]
        _make_slanted_box_bm(
            bm,
            xc - 0.5 * th, xc + 0.5 * th,
            y_s0, y_s1,
            z_base + wall_t + 0.002, z_base + wall_t + h_var,
            tilt_y_rad=lean_y,
            bevel_width=0.0004, bevel_segments=1, mat_index=p_mat,
        )


def build_east_storage_cabinets(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Build 12-slat White Louvered Low Cabinet (+ 2 hollow slanted file boxes) & 3-tier Oak Bookcase (+ King Jim binders & trailing pothos)."""
    objs = []

    # =========================================================================
    # 1. Prop_LowCabinet_White (`X in [11.300, 11.655]m, Y in [-0.748, -0.228]m`, cw=0.520m, ch=0.840m — 21.4cm below Win2 sill!)
    # =========================================================================
    bm_c = bmesh.new()
    cw, cd, ch = 0.520, 0.355, 0.840
    hw, hd = 0.5 * cw, 0.5 * cd
    ft = 0.018  # refined slim white outer frame!

    # Outer white cabinet carcass (mat 0 = cabinet_white)
    make_beveled_box_bm(bm_c, -hw, -hw + ft, -hd, hd, 0.006, ch - 0.020, bevel_width=0.0022, mat_index=0)
    make_beveled_box_bm(bm_c, hw - ft, hw, -hd, hd, 0.006, ch - 0.020, bevel_width=0.0022, mat_index=0)
    make_beveled_box_bm(bm_c, -hw + ft + 0.0002, hw - ft - 0.0002, -hd, hd, 0.006, 0.044, bevel_width=0.0020, mat_index=0)
    # Clean overhanging top counter plate (`z in [ch-0.020, ch]`)
    make_beveled_box_bm(bm_c, -hw - 0.004, hw + 0.004, -hd - 0.004, hd, ch - 0.020, ch, bevel_width=0.0025, bevel_segments=2, mat_index=0)
    # Soft anime blue-grey interior backing right behind the louvers (NO black zebra pits! mat 1 = cabinet_louver_back)
    make_beveled_box_bm(bm_c, -hw + ft + 0.0002, hw - ft - 0.0002, -hd + 0.034, hd, 0.0442, ch - 0.0202, bevel_width=0.0015, mat_index=1)

    # Inner recessed door frame trim
    df_t = 0.013
    make_beveled_box_bm(bm_c, -hw + ft + 0.003, -hw + ft + 0.003 + df_t, -hd + 0.004, -hd + 0.032, 0.048, ch - 0.024, bevel_width=0.0015, mat_index=0)
    make_beveled_box_bm(bm_c, hw - ft - 0.003 - df_t, hw - ft - 0.003, -hd + 0.004, -hd + 0.032, 0.048, ch - 0.024, bevel_width=0.0015, mat_index=0)
    make_beveled_box_bm(bm_c, -hw + ft + 0.003 + df_t, hw - ft - 0.003 - df_t, -hd + 0.004, -hd + 0.032, ch - 0.040, ch - 0.024, bevel_width=0.0015, mat_index=0)
    make_beveled_box_bm(bm_c, -hw + ft + 0.003 + df_t, hw - ft - 0.003 - df_t, -hd + 0.004, -hd + 0.032, 0.048, 0.064, bevel_width=0.0015, mat_index=0)

    # 12 fine 35°-tilted crisp cool-white 3D louver slats (exact match to 00623.jpg row 3 left!)
    n_louvers = 12
    z_l0, z_l1 = 0.088, ch - 0.060
    lx0 = -hw + ft + 0.004 + df_t
    lx1 = hw - ft - 0.004 - df_t
    for si in range(n_louvers):
        sz = z_l0 + (z_l1 - z_l0) * (si / (n_louvers - 1))
        _make_slanted_box_bm(
            bm_c, lx0, lx1, -hd + 0.007, -hd + 0.031, sz - 0.0055, sz + 0.0055,
            tilt_x_rad=math.radians(35.0), bevel_width=0.0012, bevel_segments=1, mat_index=0,
        )

    for gx in (-hw + 0.04, hw - 0.04):
        for gy in (-hd + 0.04, hd - 0.04):
            make_cylinder_bm(bm_c, 0.014, 0.014, 0.006, center=(gx, gy, 0.003), segments=12, bevel_caps=0.0005, mat_index=1)

    # TWO TRUE HOLLOW 3.5mm-WALLED SLANTED FILE BOXES ON TOP (left kraft khaki, right off-white)
    # Sitting at Z=0.840m against the 21.4cm cream wall band, with white folders rising across Win2 sill (1.054m)!
    _add_hollow_slanted_file_box(
        bm_c, x0=-0.230, x1=-0.068, y_front=-hd + 0.030, y_back=hd - 0.036,
        z_base=ch + 0.0006, h_front=0.132, h_back=0.248, wall_t=0.0036,
        box_mat_idx=2, paper_mat_indices=[3, 4, 5, 3, 4], seed_offset=1,
    )
    _add_hollow_slanted_file_box(
        bm_c, x0=-0.056, x1=0.106, y_front=-hd + 0.030, y_back=hd - 0.036,
        z_base=ch + 0.0006, h_front=0.132, h_back=0.248, wall_t=0.0036,
        box_mat_idx=0, paper_mat_indices=[3, 5, 3, 4, 6], seed_offset=7,
    )

    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces[:])
    objs.append(
        create_object_from_bmesh(
            "Prop_LowCabinet_White",
            bm_c,
            [
                pal["cabinet_white"], pal["cabinet_louver_back"], pal["kraft_box"],
                pal["paper_white"], pal["paper_cream"], pal["paper_iceblue"], pal["binder_blue"],
            ],
            col,
            reset_bottom_center=True,
            world_loc=(11.478, -0.488, FLOOR_Z),
            rot_z_deg=-90.0,
        )
    )

    # =========================================================================
    # 2. Prop_OakBookcase_2x2 -> 3-Tier x 2-Col Oak Bookcase FLUSH against Blue Partition!
    # (`X in [11.305, 11.655]m, Y in [-1.560, -0.820]m`, bw=0.740m, bh=0.910m -> 14.4cm below Win2 sill!)
    # =========================================================================
    bm_b = bmesh.new()
    uv0_b = bm_b.loops.layers.uv.new("UVMap")
    uv1_b = bm_b.loops.layers.uv.new("LightmapUV")
    col_b = _ensure_vcol_layer(bm_b, "Col")

    bw, bd, bh = 0.740, 0.350, 0.910
    hbw, hbd = 0.5 * bw, 0.5 * bd
    bt = 0.019

    # Outer oak carcass + 2 horizontal shelves (= 3 tiers!) + vertical center divider (mat 0 = wood_oak_light)
    make_beveled_box_bm(bm_b, -hbw, -hbw + bt, -hbd, hbd, 0.006, bh, bevel_width=0.0022, mat_index=0)
    make_beveled_box_bm(bm_b, hbw - bt, hbw, -hbd, hbd, 0.006, bh, bevel_width=0.0022, mat_index=0)
    make_beveled_box_bm(bm_b, -hbw + bt + 0.0002, hbw - bt - 0.0002, -hbd, hbd, 0.006, 0.032, bevel_width=0.0020, mat_index=0)
    make_beveled_box_bm(bm_b, -hbw + bt + 0.0002, hbw - bt - 0.0002, -hbd, hbd, bh - bt, bh, bevel_width=0.0022, mat_index=0)
    make_beveled_box_bm(bm_b, -hbw + bt + 0.0002, hbw - bt - 0.0002, hbd - 0.012, hbd, 0.0322, bh - bt - 0.0002, bevel_width=0.001, mat_index=0)

    sh1_z, sh2_z = 0.304, 0.598
    st_h = 0.018
    for sz in (sh1_z, sh2_z):
        make_beveled_box_bm(bm_b, -hbw + bt + 0.0002, hbw - bt - 0.0002, -hbd + 0.003, hbd - 0.0122, sz, sz + st_h, bevel_width=0.0018, mat_index=0)
    for vz0, vz1 in ((0.0322, sh1_z - 0.0002), (sh1_z + st_h + 0.0002, sh2_z - 0.0002), (sh2_z + st_h + 0.0002, bh - bt - 0.0002)):
        make_beveled_box_bm(bm_b, -0.5 * st_h, 0.5 * st_h, -hbd + 0.003, hbd - 0.0122, vz0, vz1, bevel_width=0.0018, mat_index=0)

    for gx in (-hbw + 0.04, hbw - 0.04):
        for gy in (-hbd + 0.04, hbd - 0.04):
            make_cylinder_bm(bm_b, 0.014, 0.014, 0.006, center=(gx, gy, 0.003), segments=12, bevel_caps=0.0005, mat_index=6)

    # Helper: create an individual Japanese King Jim ring binder with crisp spine UV mapped to `T_Meet2F_BinderSpines_2K.png`!
    binder_faces: set[bmesh.types.BMFace] = set()

    def _add_king_jim_binder(
        bx0: float, bx1: float, by0: float, by1: float, bz0: float, bz1: float,
        spine_slot: int, lean_deg: float = 0.0,
    ) -> None:
        verts = _make_slanted_box_bm(
            bm_b, bx0, bx1, by0, by1, bz0, bz1,
            tilt_y_rad=math.radians(lean_deg),
            bevel_width=0.0018, bevel_segments=1, mat_index=1,
        )
        vset = set(verts)
        u_s0 = (spine_slot % 8) / 8.0 + 0.003
        u_s1 = ((spine_slot % 8) + 1) / 8.0 - 0.003
        for f in bm_b.faces:
            if f.material_index == 1 and all(v in vset for v in f.verts):
                n = f.normal
                binder_faces.add(f)
                if n.y < -0.55:
                    for lp in f.loops:
                        co = lp.vert.co
                        tx = max(0.0, min(1.0, (co.x - bx0) / max(1e-5, bx1 - bx0)))
                        tz = max(0.0, min(1.0, (co.z - bz0) / max(1e-5, bz1 - bz0)))
                        lp[uv0_b].uv = (u_s0 + (u_s1 - u_s0) * tx, 0.255 + 0.740 * tz)
                        lp[uv1_b].uv = lp[uv0_b].uv
                else:
                    for lp in f.loops:
                        co = lp.vert.co
                        tu = max(0.02, min(0.98, (co.y - by0) / max(1e-5, by1 - by0)))
                        tv = 0.015 + 0.220 * max(0.0, min(1.0, (co.z - bz0) / max(1e-5, bz1 - bz0)))
                        lp[uv0_b].uv = (tu, tv)
                        lp[uv1_b].uv = lp[uv0_b].uv

    bay_l_x0, bay_l_x1 = -hbw + bt + 0.007, -0.5 * st_h - 0.007
    bay_r_x0, bay_r_x1 = 0.5 * st_h + 0.007, hbw - bt - 0.007

    binder_bays = [
        (sh2_z + st_h + 0.0006, bay_l_x0, bay_l_x1, 8, 0.254, 0),
        (sh2_z + st_h + 0.0006, bay_r_x0, bay_r_x1, 8, 0.254, 3),
        (sh1_z + st_h + 0.0006, bay_l_x0, bay_l_x1, 7, 0.256, 5),
        (sh1_z + st_h + 0.0006, bay_r_x0, bay_r_x1, 6, 0.258, 1),
    ]
    for zb, bx_min, bx_max, n_cnt, b_h, seed in binder_bays:
        avail = bx_max - bx_min
        pitch = avail / n_cnt
        for fi in range(n_cnt):
            gap = 0.0026
            fx0 = bx_min + fi * pitch + 0.5 * gap
            fx1 = bx_min + (fi + 1) * pitch - 0.5 * gap
            y_push = -hbd + 0.016 + 0.008 * ((fi * 5 + seed) % 3)
            bh_cur = b_h - 0.005 * ((fi + seed) % 3)
            lean = 0.0 if fi in (0, n_cnt - 1) else (-0.8 + 1.6 * ((fi * 3 + seed) % 4) / 3.0)
            _add_king_jim_binder(fx0, fx1, y_push, hbd - 0.022, zb, zb + bh_cur, spine_slot=(fi + seed), lean_deg=lean)

    # Bottom Tier (`z = 0.0326`): 3 horizontally stacked flat light-grey archival boxes per bay
    for bay_x0, bay_x1 in ((bay_l_x0, bay_l_x1), (bay_r_x0, bay_r_x1)):
        for stack_i in range(3):
            sz0 = 0.0332 + stack_i * 0.084
            sz1 = sz0 + 0.078
            make_beveled_box_bm(bm_b, bay_x0 + 0.004, bay_x1 - 0.004, -hbd + 0.018, hbd - 0.020, sz0, sz1, bevel_width=0.0022, mat_index=4)
            cx_b = 0.5 * (bay_x0 + bay_x1)
            make_beveled_box_bm(bm_b, cx_b - 0.034, cx_b + 0.034, -hbd + 0.0165, -hbd + 0.020, sz0 + 0.030, sz0 + 0.046, bevel_width=0.0010, mat_index=6)

    # Top of Bookcase Left Half: Crisp neatly stacked white A4 paper ream + slim pale-blue top folder (`Z=0.910..0.966m`, 8.8cm below Win2 sill!)
    for pi in range(3):
        pz0 = bh + 0.0005 + pi * 0.015
        make_beveled_box_bm(bm_b, -0.320, -0.020, -0.115, 0.105, pz0, pz0 + 0.0135, bevel_width=0.0012, mat_index=5)
    make_beveled_box_bm(bm_b, -0.312, -0.025, -0.110, 0.100, bh + 0.046, bh + 0.056, bevel_width=0.0015, mat_index=2)

    # Top of Bookcase Right Half (`px_p = +0.195` -> World Y = -1.385m, against SOLID CREAM WALL right of Win2!):
    # BRIGHT UNCOVERED WHITE CERAMIC POT (`H = 0.126m`) + LIVELY ROUNDED UPWARD-SPREADING POTHOS CROWN (pot body 100% visible!)
    px_p, py_p = 0.195, -0.020
    pot_h_p = 0.126
    segs_p = 30
    prof_p = [
        (0.0, bh + 0.0005), (0.048, bh + 0.0005), (0.052, bh + 0.004), (0.060, bh + pot_h_p - 0.004),
        (0.058, bh + pot_h_p), (0.053, bh + pot_h_p), (0.050, bh + pot_h_p - 0.014),
    ]
    prings = [
        [bm_b.verts.new((px_p + r * math.cos(2.0 * math.pi * k / segs_p), py_p + r * math.sin(2.0 * math.pi * k / segs_p), z)) for r, z in prof_p]
        for k in range(segs_p)
    ]
    for k in range(segs_p):
        kn = (k + 1) % segs_p
        for p in range(1, len(prof_p) - 1):
            bm_b.faces.new((prings[k][p], prings[kn][p], prings[kn][p + 1], prings[k][p + 1])).material_index = 3
    vb_p = bm_b.verts.new((px_p, py_p, bh + 0.0005))
    vs_p = bm_b.verts.new((px_p, py_p, bh + pot_h_p - 0.012))
    for k in range(segs_p):
        kn = (k + 1) % segs_p
        bm_b.faces.new((vb_p, prings[kn][1], prings[k][1])).material_index = 3
        bm_b.faces.new((vs_p, prings[k][-1], prings[kn][-1])).material_index = 6

    # Rounded lively green pothos crown fanning UPWARD & OUTWARD above rim so the white ceramic cylinder stays 100% visible (exact 00623 match!)
    pothos_tiers = [
        # (count, elev_deg, length, max_w, droop, z_off, rad_off, c_base, c_tip)
        (14, 8.0, 0.148, 0.038, 0.036, pot_h_p + 0.004, 0.038, (0.12, 0.38, 0.06), (0.32, 0.62, 0.13)),
        (14, 32.0, 0.168, 0.040, 0.026, pot_h_p + 0.018, 0.026, (0.16, 0.44, 0.08), (0.40, 0.69, 0.15)),
        (12, 56.0, 0.164, 0.036, 0.016, pot_h_p + 0.036, 0.015, (0.20, 0.50, 0.10), (0.48, 0.76, 0.17)),
        (8, 76.0, 0.146, 0.030, 0.008, pot_h_p + 0.050, 0.006, (0.24, 0.55, 0.12), (0.54, 0.80, 0.19)),
    ]
    pre_leaf_verts = set(bm_b.verts)
    for ti, (cnt, elev, llen, lw, droop, zoff, roff, cb, ct_col) in enumerate(pothos_tiers):
        for li in range(cnt):
            az = 2.0 * math.pi * li / cnt + ti * 0.48 + 0.10 * math.sin(li * 1.9)
            _add_sculpted_wide_leaf(
                bm_b,
                (px_p + roff * math.cos(az), py_p + roff * math.sin(az), bh + zoff),
                az, math.radians(elev), llen, lw, droop,
                mat_index=7, col_layer=col_b, col_base=cb, col_tip=ct_col, heart_shaped=True,
            )
    for v in bm_b.verts:
        if v not in pre_leaf_verts:
            if v.co.y > hbd - 0.022:
                v.co.y = hbd - 0.022
            if v.co.y < -hbd + 0.002:
                v.co.y = -hbd + 0.002
            if v.co.x > hbw - 0.012:
                v.co.x = hbw - 0.012
            if v.co.x < -hbw + 0.012:
                v.co.x = -hbw + 0.012

    for f in bm_b.faces:
        if f in binder_faces:
            continue
        for lp in f.loops:
            co = lp.vert.co
            lp[uv0_b].uv = (co.x * 0.5, co.z * 0.5)
            lp[uv1_b].uv = lp[uv0_b].uv

    bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces[:])
    objs.append(
        create_object_from_bmesh(
            "Prop_OakBookcase_2x2",
            bm_b,
            [
                pal["wood_oak_light"], pal["binder_spines"], pal["binder_blue"], pal["ceramic_white"],
                pal["archive_box_grey"], pal["paper_white"], pal["dark_metal"], pal["foliage_green"],
            ],
            col,
            reset_bottom_center=True,
            world_loc=(11.480, -1.190, FLOOR_Z),
            rot_z_deg=-90.0,
        )
    )
    return objs


def build_gray_louver_unit_se(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> bpy.types.Object:
    """Build commercial window fan-coil unit under East Window #3 (`Y in [-2.65, -2.05]m, H = 0.850m`, 20.4cm below Win3 sill!)."""
    bm = bmesh.new()
    uw, ud, uh = 0.600, 0.395, 0.850
    hw, hd = 0.5 * uw, 0.5 * ud
    wt = 0.032

    # Base plinth & feet (mat 2 = louver_plenum_dark)
    make_beveled_box_bm(bm, -hw + 0.015, hw - 0.015, -hd + 0.015, hd - 0.015, 0.005, 0.036, bevel_width=0.002, mat_index=2)
    for gx in (-hw + 0.05, hw - 0.05):
        for gy in (-hd + 0.05, hd - 0.05):
            make_cylinder_bm(bm, 0.016, 0.016, 0.005, center=(gx, gy, 0.0025), segments=14, bevel_caps=0.0005, mat_index=2)

    # Slim left & right side framing pillars + side walls (mat 1 = louver_body_grey)
    make_beveled_box_bm(bm, -hw, -hw + wt, -hd, hd, 0.036, uh - 0.024, bevel_width=0.0028, bevel_segments=2, mat_index=1)
    make_beveled_box_bm(bm, hw - wt, hw, -hd, hd, 0.036, uh - 0.024, bevel_width=0.0028, bevel_segments=2, mat_index=1)
    # Brushed light silver-grey top cover plate catching clean metallic sheen (mat 0 = louver_top_silver)
    make_beveled_box_bm(bm, -hw - 0.002, hw + 0.002, -hd - 0.002, hd, uh - 0.024, uh, bevel_width=0.0032, bevel_segments=2, mat_index=0)
    # Deep dark recessed air-duct plenum cavity backing (mat 2 = louver_plenum_dark)
    make_beveled_box_bm(bm, -hw + wt + 0.0002, hw - wt - 0.0002, -hd + 0.038, hd, 0.036, uh - 0.0242, bevel_width=0.0015, mat_index=2)
    # Lower front smooth metallic skirt panel (`z in [0.038, 0.554]`, mat 1 = louver_body_grey)
    make_beveled_box_bm(bm, -hw + wt + 0.0015, hw - wt - 0.0015, -hd + 0.002, -hd + 0.034, 0.038, 0.554, bevel_width=0.0028, bevel_segments=2, mat_index=1)
    # Subtle dark top reveal strip right above the 4 blades
    make_beveled_box_bm(bm, -hw + wt + 0.0015, hw - wt - 0.0015, -hd + 0.006, -hd + 0.036, 0.806, uh - 0.0245, bevel_width=0.001, mat_index=1)

    # 4 CRISP BRIGHT SILVER-WHITE TILTED DEFLECTOR LOUVER BLADES over deep dark air plenum (`f_045` exact match!)
    n_blades = 4
    z_b0, z_b1 = 0.590, 0.778
    for li in range(n_blades):
        lz = z_b0 + (z_b1 - z_b0) * (li / (n_blades - 1))
        _make_slanted_box_bm(
            bm,
            -hw + wt + 0.003, hw - wt - 0.003,
            -hd + 0.005, -hd + 0.033,
            lz - 0.0075, lz + 0.0075,
            tilt_x_rad=math.radians(22.0),
            bevel_width=0.0016, bevel_segments=2, mat_index=3,
        )

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return create_object_from_bmesh(
        "Prop_GrayLouverUnit_SE",
        bm,
        [pal["louver_top_silver"], pal["louver_body_grey"], pal["louver_plenum_dark"], pal["louver_blade_white"]],
        col,
        reset_bottom_center=True,
        world_loc=(11.462, -2.350, FLOOR_Z),
        rot_z_deg=-90.0,
    )


def build_stream_desk(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> bpy.types.Object:
    """Build compact `1.18m x 0.58m x 0.720m` white stream desk (`Prop_StreamDesk`) in SE corner."""
    bm = bmesh.new()
    total_h = TABLE_TOP_Z - FLOOR_Z
    hx, hy = 0.290, 0.590
    top_t = 0.028

    make_beveled_box_bm(bm, -hx, hx, -hy, hy, total_h - top_t, total_h, bevel_width=0.0035, bevel_segments=3, mat_index=0)
    make_beveled_box_bm(bm, -hx + 0.040, hx - 0.040, -hy + 0.040, hy - 0.040, total_h - top_t - 0.034, total_h - top_t - 0.0004, bevel_width=0.0025, mat_index=1)
    make_beveled_box_bm(bm, -hx + 0.050, -hx + 0.068, -hy + 0.075, hy - 0.075, 0.430, total_h - top_t - 0.0345, bevel_width=0.0025, mat_index=0)

    leg_w = 0.036
    for sx in (-hx + 0.050, hx - 0.050):
        for sy in (-hy + 0.050, hy - 0.050):
            make_beveled_box_bm(bm, sx - 0.5 * leg_w, sx + 0.5 * leg_w, sy - 0.5 * leg_w, sy + 0.5 * leg_w, 0.006, total_h - top_t - 0.0004, bevel_width=0.003, mat_index=1)
            make_cylinder_bm(bm, 0.016, 0.016, 0.006, center=(sx, sy, 0.003), segments=16, bevel_caps=0.001, mat_index=2)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return create_object_from_bmesh(
        "Prop_StreamDesk",
        bm,
        [pal["white_top"], pal["metal_grey"], pal["dark_metal"]],
        col,
        reset_bottom_center=True,
        world_loc=(STREAM_DESK_CENTER[0], STREAM_DESK_CENTER[1], FLOOR_Z),
        rot_z_deg=STREAM_DESK_YAW_DEG,
    )


def build_all_custom_props(
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> dict[str, tuple[float, float, float]]:
    _chairs, anchor_map = build_swivel_chairs(pal, col)
    build_conference_table(pal, col)
    build_tabletop_planters(pal, col)
    build_blue_partition_4panel(pal, col)
    build_areca_palm_ne(pal, col)
    build_east_storage_cabinets(pal, col)
    build_gray_louver_unit_se(pal, col)
    build_stream_desk(pal, col)
    return anchor_map
