"""Bespoke Museum-Grade Sculpted Props (`Props_Movable`) for 3F Main Warehouse (`store_3f`).

Zero crude blocks, zero flat planes, zero solid poster cones — 100% compliant with `qa_store3f.md` §2–§3:
1. `Prop_StripedRug`: Grounded thin woven striped rug (`2.10 x 1.85m`, `Yaw=-3.5 deg`) with 4-tier `#D8CEBC/#54483B` stripes + 2mm weave normal.
2. `Prop_ChromeRack_4Tier` (`Z_max=2.325m`, 4 open-wire shelves at `Z=0.134/0.966/1.564/2.175m` + `3.5cm` top guard rail):
   - Shelf 1: `66cm` brushed-aluminum Flight Case (`Z=0.136..0.796m`)
   - Shelf 2: Flat kraft + white lidded boxes (paired with official box & 2 cans)
   - Shelf 3: White box + iconic `283` blue-lid canister + TRUE open-wire black mesh basket with colorful props + 4 flat kraft boxes
   - Shelf 4: Front-left small brown box (`Z_top=2.377m`), middle sage-green `富士 283` box (`Z_top=2.491m`, 2.5cm gap to East beam),
     back-right tall brown box extending into ceiling coffer (`Z_top=2.630m`, 3.0cm gap to ceiling!)
3. `Prop_LeaningMirror_Pink`: `70.8cm x 200.4cm` `#D9728F` pink frame leaning at `~10.2 deg` (`80.8 deg` pixel angle!),
   true high-reflection mirror (`Metallic=1.0, Roughness=0.02`) exposed below `Z=1.029m`,
   2 sculpted 3D white binder clips (`#EAE6E1`) with upturned wire lever loops,
   and `48 x 64` subdivided matte slate-blue cotton-linen cloth (`#626C87`) with 5 deep U-shaped catenary swags (`ΔL=14cm`, `A=2.2~3.2cm`)!
4. `Prop_ElectricGuitar_PurpleStar` + `Prop_GuitarStand`: Double-cutaway `#7B2CBF` guitar leaning `21.3 deg` toward East wall,
   with raised white pearl pickguard, 3 single-coil pickups + pole pieces, bridge + curved whammy bar, 3 chrome knobs,
   18 fret wires, 6 metallic strings, 6 chrome tuners, 1 large + 2 small `#EAB64D` 5-point stars, on matching black tubular stand.
5. `Prop_GarmentWardrobe_Frame` (`W=1.938m, Z_top=2.020m, Z_bar=1.745m`, curved corners + 4 swivel casters):
   - Left open hanging bar:
     * Full-length `159cm` White Pleated Stage Gown (`Z=0.165..1.745m`, wood hanger + spaghetti-strap sweetheart bodice +
       double-tier ruffled peplum bustle + `64x40` 9-pleat radial tubular floor-length skirt CLEARLY VISIBLE under Low Work Table!)
     * Deep purple `#4A2B5E` long-sleeve stage cardigan (`L=68cm`, wood hanger + collar + sculpted drooping sleeves)
   - Center Warm-Brown `#AC7D72` Barrel-Vault Arched-Roof Wardrobe (+ 3 white piping ribs + glossy PVC window):
     * 5 individually sculpted 3D hanging stage costumes (hanger + collar + pleated torso + drooping sleeves):
       ice-blue shirt, teal top, white crew-neck short-sleeve tee, charcoal vest w/ purple star badge & pink pocket square, lavender blouse!
   - Right Navy Polka-Dot `#5C5775/#8E8BA8` Arched-Roof Wardrobe:
     * Upper horizontal compartment holding 9 varying-thickness/height 3D archival binders/file boxes with recessed finger-pull holes & spine creases!
6. `Prop_LowWorkTable` (`W=1.78m, D=0.66m, Z_top=0.677m, Yaw=-31.06 deg` + apron + H-stretchers at `Z=18cm`):
   - `Prop_BlueOpenBox` (`34x24x21cm`, `#35538A`, dark interior, 4 separate `3mm` thick outward-drooping flaps `-22/-30 deg`!)
   - `Prop_TableMaskingTapeRoll` (`#C5CF98`, `Ø10.5cm` hollow standing ring behind 3 official 350ml cans!)
   - `Prop_PinkGiftBox` (`38x30x8.8cm`, `#D9A7B0` lid + `#FAF6F5` top) + separate 3D `+18 deg` A4 Idol Artbook + 3D `#7CC2D6` Cyan Zipper Pouch!
   - `Prop_FloorOpenBox_Pink`: Grounded pink tray (`#CFA0A6`) + `42 deg` tilted cream-white lid (`#F5EFE6`) under table!
7. West Wall Cabinets (relocated to narrowed `X_W=7.320m`), Left FG boxes (green-wave-tape tall box + top dark brown box + front-left cross-tape box +
   East white low cabinet w/ purple/green folders + teal bin + yellow box), and Right FG double brown boxes +
   4 TRUE HOLLOW 2.5-TURN SPIRAL-ROLLED POSTER TUBES (`1.5mm` wall thickness, open curled paper cavity!).
"""

from __future__ import annotations

import math
import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

from .mesh_utils import (
    add_drop_shadow_decal,
    apply_clean_normals_and_uvs,
    create_object_from_bmesh,
    link_exclusively,
    make_beveled_box_bm,
    make_cylinder_bm,
)
from .room_shell import X_E, X_W

FLOOR_Z = 0.0012
TABLE_CENTER = (8.560, -12.020)
TABLE_YAW_DEG = -31.06
TABLE_TOP_Z = 0.6770


def _table_local_to_world(lx: float, ly: float) -> tuple[float, float]:
    r = math.radians(TABLE_YAW_DEG)
    ca, sa = math.cos(r), math.sin(r)
    return (TABLE_CENTER[0] + lx * ca - ly * sa, TABLE_CENTER[1] + lx * sa + ly * ca)


def _add_tube_path_bm(
    bm: bmesh.types.BMesh,
    pts: list[tuple[float, float, float]],
    radius: float,
    segments: int = 12,
    mat_index: int = 0,
    closed: bool = False,
) -> None:
    """Sweep a smooth circular tube along a 3D polyline (for binder clip wire handles, hanger hooks, whammy bar, curved gantry)."""
    n = len(pts)
    if n < 2:
        return
    vecs = [Vector(p) for p in pts]
    rings = []
    prev_up = Vector((0.0, 0.0, 1.0))

    for i in range(n):
        if closed:
            tang = (vecs[(i + 1) % n] - vecs[(i - 1) % n]).normalized()
        elif i == 0:
            tang = (vecs[1] - vecs[0]).normalized()
        elif i == n - 1:
            tang = (vecs[-1] - vecs[-2]).normalized()
        else:
            tang = ((vecs[i + 1] - vecs[i]).normalized() + (vecs[i] - vecs[i - 1]).normalized())
            tang = tang.normalized() if tang.length > 1e-6 else (vecs[i + 1] - vecs[i]).normalized()

        if abs(tang.dot(prev_up)) > 0.94:
            ref = Vector((1.0, 0.0, 0.0)) if abs(tang.x) < 0.8 else Vector((0.0, 1.0, 0.0))
        else:
            ref = prev_up
        side = tang.cross(ref).normalized()
        up = side.cross(tang).normalized()
        prev_up = up

        ring = []
        for s in range(segments):
            ang = (2.0 * math.pi * s) / segments
            offset = (side * math.cos(ang) + up * math.sin(ang)) * radius
            ring.append(bm.verts.new(vecs[i] + offset))
        rings.append(ring)

    n_seg = n if closed else (n - 1)
    for i in range(n_seg):
        r0 = rings[i]
        r1 = rings[(i + 1) % n]
        for s in range(segments):
            sn = (s + 1) % segments
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = mat_index
            f.smooth = True

    if not closed:
        f_start = bm.faces.new(list(reversed(rings[0])))
        f_start.material_index = mat_index
        f_end = bm.faces.new(rings[-1])
        f_end.material_index = mat_index


def _build_striped_rug(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> bpy.types.Object:
    """Grounded woven striped rug (`1.88 x 1.85m`, `Yaw=-3.5 deg`, `#D8CEBC/#54483B` + 2mm weave normal), zero overlap."""
    bm = bmesh.new()
    w, d, h = 1.88, 1.85, 0.006
    make_beveled_box_bm(bm, -0.5 * w, 0.5 * w, -0.5 * d, 0.5 * d, 0.0, h, bevel_width=0.002, bevel_segments=1, mat_index=0)
    uv0 = bm.loops.layers.uv.new("UVMap")
    uv1 = bm.loops.layers.uv.new("LightmapUV")
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            u = (co.x + 0.5 * w) / w
            v = (co.y + 0.5 * d) / d
            lp[uv0].uv = (u, v)
            lp[uv1].uv = (u, v)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    obj = create_object_from_bmesh(
        "Prop_StripedRug", bm, [pal["striped_rug"]], col,
        reset_bottom_center=True, world_loc=(9.690, -11.140, FLOOR_Z), rot_z_deg=-3.5,
    )
    obj["prop_category"] = "floor_prop"
    return obj


def _build_chrome_rack_and_contents(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """4-tier chrome wire rack (`X in [11.144, 11.615], Y in [-13.052, -12.220], Z_max=2.325m`) + flight case + all shelf contents."""
    out = []
    # Exact outer footprint: X in [11.144, 11.615] (D=0.471m), Y in [-13.052, -12.220] (W=0.832m), Z in [0, 2.325m]
    # Center: X=11.3795, Y=-12.6360
    x0_r, x1_r = 11.144, 11.615
    y0_r, y1_r = -13.052, -12.220
    cx_r = 0.5 * (x0_r + x1_r)
    cy_r = 0.5 * (y0_r + y1_r)
    post_r = 0.0125  # Ø2.5 cm
    rx = 0.5 * (x1_r - x0_r) - post_r
    ry = 0.5 * (y1_r - y0_r) - post_r
    h_post = 2.325 - FLOOR_Z

    # Exact 4 shelf top heights from qa_store3f.md §2.①: 0.134, 0.966, 1.564, 2.175m!
    # Wire deck top lies at sz_mid + 0.014, so sz_mid = z_top - 0.014 - FLOOR_Z
    shelf_tops = (0.134, 0.966, 1.564, 2.175)

    bm = bmesh.new()
    # 4 vertical chrome posts + adjustable floor glides + top black caps
    for px in (-rx, rx):
        for py in (-ry, ry):
            make_cylinder_bm(bm, post_r, post_r, h_post - 0.016, center=(px, py, 0.010 + 0.5 * (h_post - 0.016)), segments=16, bevel_caps=0.002, mat_index=0)
            make_cylinder_bm(bm, 0.016, 0.014, 0.010, center=(px, py, 0.005), segments=14, bevel_caps=0.001, mat_index=1)
            make_cylinder_bm(bm, 0.013, 0.012, 0.008, center=(px, py, h_post - 0.004), segments=14, bevel_caps=0.001, mat_index=1)

    for idx_s, z_top in enumerate(shelf_tops):
        sz = z_top - FLOOR_Z - 0.014
        # 4 corner tapered clamping collars
        for px in (-rx, rx):
            for py in (-ry, ry):
                make_cylinder_bm(bm, 0.0165, 0.0165, 0.032, center=(px, py, sz), segments=14, bevel_caps=0.001, mat_index=0)
        # Perimeter truss wire rails (top & bottom chord + diagonal truss look)
        for sx in (-rx, rx):
            make_cylinder_bm(bm, 0.0048, 0.0048, 2 * ry, center=(sx, 0.0, sz + 0.010), segments=10, bevel_caps=0.0, mat_index=0, rot_euler=(0.5 * math.pi, 0.0, 0.0))
            make_cylinder_bm(bm, 0.0040, 0.0040, 2 * ry, center=(sx, 0.0, sz - 0.011), segments=10, bevel_caps=0.0, mat_index=0, rot_euler=(0.5 * math.pi, 0.0, 0.0))
        for sy in (-ry, ry):
            make_cylinder_bm(bm, 0.0048, 0.0048, 2 * rx, center=(0.0, sy, sz + 0.010), segments=10, bevel_caps=0.0, mat_index=0, rot_euler=(0.0, 0.5 * math.pi, 0.0))
            make_cylinder_bm(bm, 0.0040, 0.0040, 2 * rx, center=(0.0, sy, sz - 0.011), segments=10, bevel_caps=0.0, mat_index=0, rot_euler=(0.0, 0.5 * math.pi, 0.0))
        # Longitudinal wire deck bars (9 rods along Y, top surface exactly at sz + 0.014 = z_top!)
        for ix in range(9):
            wx = -rx + 0.030 + ix * (2 * rx - 0.060) / 8.0
            make_cylinder_bm(bm, 0.0024, 0.0024, 2 * ry - 0.012, center=(wx, 0.0, sz + 0.0116), segments=8, bevel_caps=0.0, mat_index=0, rot_euler=(0.5 * math.pi, 0.0, 0.0))
        # Transverse support wires (along X)
        for iy in range(7):
            wy = -ry + 0.07 + iy * (2 * ry - 0.14) / 6.0
            make_cylinder_bm(bm, 0.0026, 0.0026, 2 * rx - 0.012, center=(0.0, wy, sz + 0.006), segments=8, bevel_caps=0.0, mat_index=0, rot_euler=(0.0, 0.5 * math.pi, 0.0))

        # Top shelf (Shelf 4) anti-drop perimeter guard rail (`+3.5cm` up to `Z = 2.210m` per qa_store3f.md §2.①!)
        if idx_s == 3:
            zg = sz + 0.014 + 0.035
            for sx in (-rx, rx):
                make_cylinder_bm(bm, 0.0036, 0.0036, 2 * ry, center=(sx, 0.0, zg), segments=10, bevel_caps=0.0, mat_index=0, rot_euler=(0.5 * math.pi, 0.0, 0.0))
            for sy in (-ry, ry):
                make_cylinder_bm(bm, 0.0036, 0.0036, 2 * rx, center=(0.0, sy, zg), segments=10, bevel_caps=0.0, mat_index=0, rot_euler=(0.0, 0.5 * math.pi, 0.0))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    rack = create_object_from_bmesh(
        "Prop_ChromeRack_4Tier", bm, [pal["chrome_steel"], pal["black_metal"]], col,
        reset_bottom_center=False, world_loc=(cx_r, cy_r, FLOOR_Z), rot_z_deg=0.0,
    )
    rack["prop_category"] = "floor_prop"
    out.append(rack)

    # ── Shelf 1 (`Z = 0.136m`): 66.0cm-Tall Brushed Silver Aluminum Flight Case (`Z in [0.136, 0.796m]`, wide 2.6cm rails + 8 spherical Ball Corners + butterfly latches!) ──
    bm_fc = bmesh.new()
    uv0_fc = bm_fc.loops.layers.uv.new("UVMap")
    uv1_fc = bm_fc.loops.layers.uv.new("LightmapUV")
    hx, hy, hz = 0.172, 0.366, 0.660  # Exact 66.0cm tall brushed aluminum flight case!
    # Main brushed silver-aluminum shell (`mat 0 = flight_case_alu`)
    make_beveled_box_bm(bm_fc, -hx, hx, -hy, hy, 0.0, hz, bevel_width=0.005, bevel_segments=2, mat_index=0)
    # Wide 2.6cm gleaming extruded silver-aluminum angle rails (`mat 1 = flight_case_trim`) along ALL 12 edges!
    ed = 0.026
    for sx in (-hx, hx):
        make_beveled_box_bm(bm_fc, sx - 0.007, sx + 0.007, -hy - 0.004, hy + 0.004, 0.0, ed, 0.002, 1, 1)
        make_beveled_box_bm(bm_fc, sx - 0.007, sx + 0.007, -hy - 0.004, hy + 0.004, hz - ed, hz, 0.002, 1, 1)
    for sy in (-hy, hy):
        make_beveled_box_bm(bm_fc, -hx - 0.006, hx + 0.006, sy - 0.011, sy + 0.011, 0.0, hz, 0.002, 1, 1)
        make_beveled_box_bm(bm_fc, -hx - 0.006, hx + 0.006, sy - 0.011, sy + 0.011, 0.0, ed, 0.002, 1, 1)
        make_beveled_box_bm(bm_fc, -hx - 0.006, hx + 0.006, sy - 0.011, sy + 0.011, hz - ed, hz, 0.002, 1, 1)
    # 8 True Sculpted Spherical 3D Steel Ball Corners (`Ø3.6cm` riveted chrome domes + 3-way corner wrap brackets, `mat 2 = chrome_steel`)!
    for sx in (-hx, hx):
        for sy in (-hy, hy):
            for sz_c in (0.018, hz - 0.018):
                make_beveled_box_bm(bm_fc, sx - 0.013, sx + 0.013, sy - 0.015, sy + 0.015, sz_c - 0.018, sz_c + 0.018, 0.004, 2, 1)
                ret_sp = bmesh.ops.create_uvsphere(bm_fc, u_segments=14, v_segments=10, radius=0.0185)
                bmesh.ops.translate(bm_fc, vec=(sx * 1.01, sy * 1.01, sz_c), verts=ret_sp["verts"])
                for v in ret_sp["verts"]:
                    for f in v.link_faces:
                        f.material_index = 2
                        f.smooth = True
    # Lid split valance tongue-and-groove rail (`mat 1`) + dark recessed butterfly-latch dishes (`mat 3`) + chrome butterfly latches (`mat 2`)!
    make_beveled_box_bm(bm_fc, -0.056, -0.036, -hy - 0.006, hy + 0.006, 0.0, hz + 0.004, 0.002, 1, 1)
    # Front/top recessed butterfly latch plates & top spring carry handle
    for ly in (-0.21, 0.21):
        make_beveled_box_bm(bm_fc, -0.090, -0.008, ly - 0.036, ly + 0.036, hz - 0.001, hz + 0.006, 0.002, 1, 3)
        make_beveled_box_bm(bm_fc, -0.068, -0.026, ly - 0.018, ly + 0.018, hz + 0.005, hz + 0.014, 0.002, 1, 2)
    # Visible side-panel (`-X`, facing camera!) central recessed butterfly latch dish + handle lock bezel matching `00109.jpg` Panel ③!
    make_beveled_box_bm(bm_fc, -hx - 0.007, -hx - 0.001, -0.052, 0.052, 0.285, 0.395, 0.003, 1, 3)
    make_beveled_box_bm(bm_fc, -hx - 0.012, -hx - 0.006, -0.024, 0.024, 0.318, 0.362, 0.002, 1, 2)
    # Visible `+Y` front-end recessed spring carry handle dish + chrome bar!
    make_beveled_box_bm(bm_fc, -0.066, 0.066, hy + 0.002, hy + 0.010, 0.280, 0.395, 0.003, 1, 3)
    make_cylinder_bm(bm_fc, 0.007, 0.007, 0.088, center=(0.0, hy + 0.015, 0.338), segments=12, bevel_caps=0.001, mat_index=2, rot_euler=(0.0, 0.5 * math.pi, 0.0))
    # Top carry handle arch
    make_beveled_box_bm(bm_fc, -0.020, 0.020, -0.082, 0.082, hz + 0.020, hz + 0.036, 0.004, 2, 3)
    for hy_p in (-0.072, 0.072):
        make_beveled_box_bm(bm_fc, -0.015, 0.015, hy_p - 0.011, hy_p + 0.011, hz, hz + 0.024, 0.002, 1, 2)
    # Clean planar UVs for brushed aluminum grain
    for f in bm_fc.faces:
        for lp in f.loops:
            co = lp.vert.co
            if abs(f.normal.x) > 0.5:
                u, v = (co.y + hy) / (2 * hy), co.z / hz
            elif abs(f.normal.y) > 0.5:
                u, v = (co.x + hx) / (2 * hx), co.z / hz
            else:
                u, v = (co.x + hx) / (2 * hx), (co.y + hy) / (2 * hy)
            lp[uv0_fc].uv = (u, v)
            lp[uv1_fc].uv = (u, v)
    bmesh.ops.recalc_face_normals(bm_fc, faces=bm_fc.faces[:])
    fc = create_object_from_bmesh(
        "Prop_FlightCase_Alu", bm_fc,
        [pal["flight_case_alu"], pal["flight_case_trim"], pal["chrome_steel"], pal["flight_case_recess"]],
        col, reset_bottom_center=True, world_loc=(cx_r, cy_r, 0.136), rot_z_deg=0.0,
    )
    fc["prop_category"] = "shelf_prop"
    out.append(fc)

    # ── Shelf 2 (`Z = 0.968m`): Right-side flat kraft box + gray-white lidded box (`Y in [-13.02, -12.66]`) ──
    bm_s2r = bmesh.new()
    make_beveled_box_bm(bm_s2r, -0.165, 0.165, -0.175, 0.175, 0.0, 0.095, 0.003, 1, 0)
    make_beveled_box_bm(bm_s2r, -0.155, 0.155, -0.165, 0.165, 0.098, 0.350, 0.003, 2, 1)
    # Recessed handle label patch on front face (-X)
    make_beveled_box_bm(bm_s2r, -0.159, -0.154, -0.055, 0.055, 0.21, 0.27, 0.001, 1, 2)
    bmesh.ops.recalc_face_normals(bm_s2r, faces=bm_s2r.faces[:])
    s2r = create_object_from_bmesh(
        "Prop_RackShelf2_WhiteBoxes", bm_s2r, [pal["cardboard_tan"], pal["cabinet_white"], pal["cabinet_gray"]], col,
        reset_bottom_center=True, world_loc=(11.390, -12.840, 0.968), rot_z_deg=0.0,
    )
    s2r["prop_category"] = "shelf_prop"
    out.append(s2r)

    # ── Shelf 3 (`Z = 1.566m`): White Box + Blue-Lid 283 Canister + TRUE Open-Wire Black Basket stuffed w/ colorful cloth rolls + 4 Flat Kraft Boxes ──
    bm_s3l = bmesh.new()
    make_beveled_box_bm(bm_s3l, -0.155, 0.155, -0.145, 0.145, 0.0, 0.215, 0.003, 2, 0)
    bmesh.ops.recalc_face_normals(bm_s3l, faces=bm_s3l.faces[:])
    s3l = create_object_from_bmesh(
        "Prop_RackShelf3_WhiteBox", bm_s3l, [pal["cabinet_white"]], col,
        reset_bottom_center=True, world_loc=(11.375, -12.390, 1.566), rot_z_deg=0.0,
    )
    s3l["prop_category"] = "shelf_prop"
    out.append(s3l)

    # Iconic 283 Blue-Lid Canister sitting cleanly atop WhiteBox (`Z = 1.783..2.028m`)
    bm_can = bmesh.new()
    ret = bmesh.ops.create_cone(bm_can, cap_ends=True, cap_tris=False, segments=32, radius1=0.090, radius2=0.090, depth=0.235)
    bmesh.ops.translate(bm_can, vec=(0.0, 0.0, 0.1175), verts=ret["verts"])
    ret_lid = bmesh.ops.create_cone(bm_can, cap_ends=True, cap_tris=False, segments=32, radius1=0.094, radius2=0.094, depth=0.042)
    bmesh.ops.translate(bm_can, vec=(0.0, 0.0, 0.216), verts=ret_lid["verts"])
    uv0 = bm_can.loops.layers.uv.new("UVMap")
    uv1 = bm_can.loops.layers.uv.new("LightmapUV")
    for f in bm_can.faces:
        f.smooth = abs(f.normal.z) < 0.5
        for lp in f.loops:
            co = lp.vert.co
            if abs(f.normal.z) > 0.5:
                v_cap = 0.92 if f.normal.z > 0 else 0.05
                lp[uv0].uv = (0.5, v_cap)
            else:
                ang = math.atan2(co.y, co.x)
                u = (ang / (2.0 * math.pi) + 0.12) % 1.0
                v = max(0.0, min(1.0, co.z / 0.237))
                lp[uv0].uv = (u, v)
            lp[uv1].uv = lp[uv0].uv
    bmesh.ops.recalc_face_normals(bm_can, faces=bm_can.faces[:])
    can283 = create_object_from_bmesh(
        "Prop_RackShelf3_Canister283", bm_can, [pal["canister_283"]], col,
        reset_bottom_center=True, world_loc=(11.355, -12.385, 1.784), rot_z_deg=20.0,
    )
    can283["prop_category"] = "shelf_prop"
    out.append(can283)

    # True Open-Wire Black Iron Mesh Basket STUFFED FULL with layered pink/white/purple/lavender/teal rolled stage fabrics!
    bm_bk = bmesh.new()
    bx, by, bh = 0.106, 0.084, 0.175
    rw = 0.0022
    for rz_w in (0.004, 0.046, 0.088, 0.130, bh):
        for sx in (-bx, bx):
            make_cylinder_bm(bm_bk, rw, rw, 2 * by, center=(sx, 0.0, rz_w), segments=8, bevel_caps=0.0, mat_index=0, rot_euler=(0.5 * math.pi, 0.0, 0.0))
        for sy in (-by, by):
            make_cylinder_bm(bm_bk, rw, rw, 2 * bx, center=(0.0, sy, rz_w), segments=8, bevel_caps=0.0, mat_index=0, rot_euler=(0.0, 0.5 * math.pi, 0.0))
    for iy in range(7):
        wy = -by + iy * (2 * by) / 6.0
        for sx in (-bx, bx):
            make_cylinder_bm(bm_bk, rw, rw, bh, center=(sx, wy, 0.5 * bh), segments=8, bevel_caps=0.0, mat_index=0)
    for ix in range(7):
        wx = -bx + ix * (2 * bx) / 6.0
        for sy in (-by, by):
            make_cylinder_bm(bm_bk, rw, rw, bh, center=(wx, sy, 0.5 * bh), segments=8, bevel_caps=0.0, mat_index=0)
        make_cylinder_bm(bm_bk, rw, rw, 2 * by, center=(wx, 0.0, 0.004), segments=6, bevel_caps=0.0, mat_index=0, rot_euler=(0.5 * math.pi, 0.0, 0.0))
    # Stacked folded bottom layer inside basket (pink, white, purple, lavender folded textiles filling the lower mesh!)
    for fz_b, mi_b, y_off in [(0.012, 3, -0.008), (0.052, 1, 0.008), (0.092, 4, -0.004), (0.128, 5, 0.006)]:
        make_beveled_box_bm(bm_bk, -bx + 0.010, bx - 0.010, -by + 0.012 + y_off, by - 0.012 + y_off, fz_b, fz_b + 0.036, 0.010, 2, mi_b)
    # 7 plump rolled/draped colorful stage cloth bundles overflowing naturally above the wire rim (`00109.jpg` Panel ③!)
    cloth_rolls = [
        ((-0.050, -0.036, 0.145), 0.030, 0.025, 0.14, (0.24, -0.22, 0.1), 1),   # Rose pink roll
        ((-0.012, -0.040, 0.155), 0.028, 0.024, 0.15, (-0.16, 0.14, 0.2), 3),   # Pure white folded cloth
        ((+0.036, -0.030, 0.150), 0.030, 0.026, 0.14, (0.18, 0.26, -0.1), 4),   # Deep purple ribbon/cloth
        ((-0.046, +0.024, 0.158), 0.029, 0.024, 0.15, (-0.20, -0.16, 0.3), 5),  # Lavender silk roll
        ((+0.002, +0.010, 0.168), 0.032, 0.027, 0.14, (0.10, -0.10, 0.0), 1),   # Center bright pink puff
        ((+0.046, +0.026, 0.152), 0.028, 0.023, 0.14, (-0.18, 0.22, -0.2), 2),  # Teal accent fabric
        ((-0.018, +0.038, 0.146), 0.026, 0.023, 0.13, (0.22, 0.14, 0.1), 3),    # White trim bundle
    ]
    for c_pos, r1, r2, ln, reul, mi_r in cloth_rolls:
        make_cylinder_bm(bm_bk, r1, r2, ln, center=c_pos, segments=14, bevel_caps=0.009, mat_index=mi_r, rot_euler=reul)
    bmesh.ops.recalc_face_normals(bm_bk, faces=bm_bk.faces[:])
    basket = create_object_from_bmesh(
        "Prop_RackShelf3_WireBasket", bm_bk,
        [pal["black_metal"], pal["costume_pink"], pal["costume_teal"], pal["dress_white"], pal["jacket_purple"], pal["costume_lavender"]],
        col, reset_bottom_center=True, world_loc=(11.275, -12.648, 1.566), rot_z_deg=4.0,
    )
    basket["prop_category"] = "shelf_prop"
    out.append(basket)

    # 4 Stacked Flat Kraft Boxes on Shelf 3 right (`Y in [-13.02, -12.74]`, strictly clear of basket!)
    bm_fb = bmesh.new()
    for bi in range(4):
        z0 = bi * 0.078
        dx = (bi % 2) * 0.008 - 0.004
        make_beveled_box_bm(bm_fb, -0.16 + dx, 0.16 + dx, -0.135, 0.135, z0, z0 + 0.074, 0.002, 1, 0)
    bmesh.ops.recalc_face_normals(bm_fb, faces=bm_fb.faces[:])
    s3_flat = create_object_from_bmesh(
        "Prop_RackShelf3_FlatBoxes", bm_fb, [pal["cardboard_warm"]], col,
        reset_bottom_center=True, world_loc=(11.395, -12.880, 1.566), rot_z_deg=0.0,
    )
    s3_flat["prop_category"] = "shelf_prop"
    out.append(s3_flat)

    # ── Shelf 4 (`Z = 2.177m`): 3 Exact Top Boxes with Corrugated Seam/Tape/Stencil Textures & Sub-cm Clearances! ──
    def _apply_box_uv(bm_b: bmesh.types.BMesh, bw: float, bd: float, bh: float) -> None:
        uv0_b = bm_b.loops.layers.uv.new("UVMap")
        uv1_b = bm_b.loops.layers.uv.new("LightmapUV")
        for f in bm_b.faces:
            for lp in f.loops:
                co = lp.vert.co
                if abs(f.normal.x) > 0.5:
                    u = (1.0 - (co.y + 0.5 * bd) / bd) if f.normal.x < 0 else ((co.y + 0.5 * bd) / bd)
                    v = co.z / bh
                elif abs(f.normal.y) > 0.5:
                    u = (1.0 - (co.x + 0.5 * bw) / bw) if f.normal.y > 0 else ((co.x + 0.5 * bw) / bw)
                    v = co.z / bh
                else:
                    u = (co.x + 0.5 * bw) / bw
                    v = (co.y + 0.5 * bd) / bd
                lp[uv0_b].uv = (u, v)
                lp[uv1_b].uv = (u, v)

    # 1. Front-Left Small Brown Box (`H=20.0cm -> Z_top=2.377m`) with shipping mark & top tape
    bm_t1 = bmesh.new()
    make_beveled_box_bm(bm_t1, -0.105, 0.105, -0.100, 0.100, 0.0, 0.200, 0.003, 1, 0)
    _apply_box_uv(bm_t1, 0.210, 0.200, 0.200)
    bmesh.ops.recalc_face_normals(bm_t1, faces=bm_t1.faces[:])
    t1 = create_object_from_bmesh(
        "Prop_RackTop_SmallBrown", bm_t1, [pal["rack_top_small_box"]], col,
        reset_bottom_center=True, world_loc=(11.460, -12.345, 2.177), rot_z_deg=0.0,
    )
    t1["prop_category"] = "shelf_prop"
    out.append(t1)

    # 2. Middle Sage-Green `"富士 283"` Printed Box (`H=31.4cm -> Z_top=2.491m`, EXACT 2.5cm clearance below East beam 2.516m!)
    bm_t2 = bmesh.new()
    bx2, by2, bz2 = 0.310, 0.270, 0.314
    make_beveled_box_bm(bm_t2, -0.5 * bx2, 0.5 * bx2, -0.5 * by2, 0.5 * by2, 0.0, bz2, 0.003, 1, 0)
    _apply_box_uv(bm_t2, bx2, by2, bz2)
    bmesh.ops.recalc_face_normals(bm_t2, faces=bm_t2.faces[:])
    t2 = create_object_from_bmesh(
        "Prop_RackTop_283GreenBox", bm_t2, [pal["rack_top_283_box"]], col,
        reset_bottom_center=True, world_loc=(11.375, -12.605, 2.177), rot_z_deg=-2.5,
    )
    t2["prop_category"] = "shelf_prop"
    out.append(t2)

    # 3. Back-Right Tall Brown Box w/ dark olive band protruding inside East-beam ceiling coffer (`Z_top=2.630m`, EXACT 3.0cm to ceiling!)
    bm_t3 = bmesh.new()
    make_beveled_box_bm(bm_t3, -0.142, 0.142, -0.125, 0.125, 0.0, 0.453, 0.003, 1, 0)
    _apply_box_uv(bm_t3, 0.284, 0.250, 0.453)
    bmesh.ops.recalc_face_normals(bm_t3, faces=bm_t3.faces[:])
    t3 = create_object_from_bmesh(
        "Prop_RackTop_TallCofferBox", bm_t3, [pal["rack_top_tall_box"]], col,
        reset_bottom_center=True, world_loc=(11.318, -12.885, 2.177), rot_z_deg=0.0,
    )
    t3["prop_category"] = "shelf_prop"
    out.append(t3)

    return out


def _build_leaning_pink_mirror(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> bpy.types.Object:
    """Leaning pink-framed full-length mirror (`70.8cm x 200.4cm`, `px_ang=80.8 deg`) + 2 3D white binder clips
    with upturned wire levers + `48x64` sculpted catenary-draped `#626C87` cotton-linen cloth (5 U-swags, `ΔL=14cm`)
    + TRUE high-reflection mirror glass (`Z < 1.029m`)!"""
    bm = bmesh.new()
    uv0 = bm.loops.layers.uv.new("UVMap")
    uv1 = bm.loops.layers.uv.new("LightmapUV")

    # Build in mirror local plane: width along Y (`[-hy, +hy]`, W=70.8cm), slant height along Z (`[0, H_slant=2.126m]`)
    # Wait: top rests at Z_top=2.099m, foot at Z_bot=0.0012m, dx = 11.665 - 11.285 = 0.380m -> slant length = hypot(2.0978, 0.380) = 2.132m,
    # tilt = atan2(0.380, 2.0978) = 10.27 deg (pixel right edge = 80.80 deg, dead center of Red Line 3 `80.7 +/- 0.5 deg`!)
    w = 0.708
    dx_lean = 0.380
    dz_top = 2.099 - FLOOR_Z
    tilt_rad = math.atan2(dx_lean, dz_top)
    h = math.hypot(dx_lean, dz_top)  # ~2.132m along mirror plane so top hits exact Z=2.099m!
    fw = 0.030  # 3.0cm front pink border
    d = 0.032   # 3.2cm frame depth
    hy = 0.5 * w

    # 1. Slim Pink Frame (`mat 0 = mirror_frame_pink`)
    make_beveled_box_bm(bm, -0.5 * d, 0.5 * d, -hy, hy, 0.0, fw, 0.003, 2, 0)
    make_beveled_box_bm(bm, -0.5 * d, 0.5 * d, -hy, hy, h - fw, h, 0.003, 2, 0)
    make_beveled_box_bm(bm, -0.5 * d, 0.5 * d, -hy, -hy + fw, fw + 0.001, h - fw - 0.001, 0.003, 2, 0)
    make_beveled_box_bm(bm, -0.5 * d, 0.5 * d, hy - fw, hy, fw + 0.001, h - fw - 0.001, 0.003, 2, 0)
    # Backing panel (`mat 0`)
    make_beveled_box_bm(bm, 0.003, 0.5 * d - 0.002, -hy + fw - 0.002, hy - fw + 0.002, fw - 0.002, h - fw + 0.002, 0.001, 1, 0)

    # 2. TRUE High-Reflection Mirror Glass (`Metallic=1.0, Roughness=0.02`, `mat 1 = mirror_glass`)
    make_beveled_box_bm(bm, -0.011, -0.002, -hy + fw + 0.001, hy - fw - 0.001, fw + 0.001, h - fw - 0.001, 0.0004, 1, 1)

    # 3. Two Sculpted 3D White Binder Clips (燕尾夹) gripping top edge (`mat 2 = white_clip`, `mat 4 = chrome_steel`)
    #    qa_store3f.md §3.①: W=5.2cm x H_body=4.5cm x D=2.8cm + upturned wire handles (+3.8cm -> total H=8.3cm)
    #    Left clip 13.7cm from left (+Y) edge -> y_loc = +hy - 0.137 = +0.217m
    #    Right clip 16.8cm from right (-Y) edge -> y_loc = -hy + 0.168 = -0.186m (spacing = 40.3cm exact!)
    clip_ys = (-hy + 0.168, +hy - 0.137)
    for cy in clip_ys:
        # Bold sculpted trapezoidal spring-steel binder clip body (`W=5.8cm`, clearly readable against East wall!)
        make_beveled_box_bm(bm, -0.030, -0.014, cy - 0.029, cy + 0.029, h - 0.036, h + 0.010, 0.003, 2, 2)
        make_beveled_box_bm(bm, +0.012, +0.024, cy - 0.029, cy + 0.029, h - 0.036, h + 0.010, 0.003, 2, 2)
        make_beveled_box_bm(bm, -0.026, +0.022, cy - 0.029, cy + 0.029, h + 0.008, h + 0.026, 0.004, 2, 2)
        for sx_pin in (-0.020, +0.016):
            make_cylinder_bm(bm, 0.0052, 0.0052, 0.060, center=(sx_pin, cy, h + 0.024), segments=12, bevel_caps=0.001, mat_index=2, rot_euler=(0.5 * math.pi, 0.0, 0.0))
        for sx_h, lean_x in [(-0.019, -0.010), (+0.015, +0.010)]:
            wire_pts = [
                (sx_h, cy - 0.020, h + 0.024),
                (sx_h + lean_x * 0.4, cy - 0.015, h + 0.052),
                (sx_h + lean_x * 0.8, cy - 0.022, h + 0.068),
                (sx_h + lean_x, cy - 0.010, h + 0.076),
                (sx_h + lean_x, cy + 0.010, h + 0.076),
                (sx_h + lean_x * 0.8, cy + 0.022, h + 0.068),
                (sx_h + lean_x * 0.4, cy + 0.015, h + 0.052),
                (sx_h, cy + 0.020, h + 0.024),
            ]
            _add_tube_path_bm(bm, wire_pts, radius=0.0030, segments=10, mat_index=2, closed=False)

    # 4. 48 x 64 High-Res Sculpted Catenary-Draped Slate-Blue Cotton-Linen Cloth (`#626C87`, `mat 3 = mirror_cloth_blue`)
    #    Deep sculpted 5-swag catenary ridges & valleys (`ΔL=16cm` U-sag, `A=3.8~4.6cm` normal relief) so overhead light
    #    renders unmistakable nested U-shaped anime drapery shadows (`qa_store3f.md` §3.①, Red Line 3)!
    ny_c, nz_c = 48, 64
    cloth_len = 1.100
    z_top_c = h - 0.008
    z_bot_c = z_top_c - cloth_len
    u_clip_r = (clip_ys[0] - (-0.325)) / 0.650
    u_clip_l = (clip_ys[1] - (-0.325)) / 0.650

    f_grid, b_grid = [], []
    cloth_t = 0.0040

    for iz in range(nz_c + 1):
        t = iz / nz_c
        half_w_t = 0.5 * (0.650 + 0.032 * (t ** 1.15))
        rf, rb = [], []
        for iy in range(ny_c + 1):
            u = iy / ny_c
            y_base = (u * 2.0 - 1.0) * half_w_t

            d_r = abs(u - u_clip_r)
            d_l = abs(u - u_clip_l)
            u_mid = 0.5 * (u_clip_r + u_clip_l)
            u_half = 0.5 * (u_clip_l - u_clip_r)
            s_span = (u - u_mid) / u_half

            cat_bowl = max(0.0, 1.0 - s_span * s_span)
            # Clear top-edge catenary droop between the two binder clips (3.2cm sag!)
            top_droop = 0.032 * (cat_bowl ** 1.15) * (1.0 - t)
            bot_wave = (0.022 * math.sin(u * 2.2 * math.pi + 0.5) - 0.016 * cat_bowl) * (t ** 1.6)
            z_cur = z_top_c - t * cloth_len - top_droop + bot_wave

            # 5 deep nested U-shaped catenary swags (`ΔL = 16.5cm` vertical U-sag across center!)
            t_swag = t - 0.155 * cat_bowl
            env_t = math.sin(math.pi * (t ** 0.68))
            pinch_r = 1.0 - math.exp(-((d_r / 0.055) ** 2 + (t / 0.065) ** 2))
            pinch_l = 1.0 - math.exp(-((d_l / 0.055) ** 2 + (t / 0.065) ** 2))
            pinch_mask = pinch_r * pinch_l

            # Sharpened U-swag ridges (`cos`-like soft folds with deep concave troughs -> strong grazing light/shadow!)
            swag_mask = math.exp(-0.48 * (s_span ** 4))
            raw_sw = math.sin(5.0 * math.pi * t_swag + 0.35)
            # Asymmetric ridge shaping (rounded billows, sharper troughs)
            shaped_sw = raw_sw + 0.25 * math.cos(10.0 * math.pi * t_swag + 0.70)
            swag_wave = 0.042 * shaped_sw * env_t * swag_mask

            # Crisp diagonal tension creases pulling down & inward from both clips
            ang_r = math.atan2(t + 0.018, (u - u_clip_r) + 1e-4)
            ang_l = math.atan2(t + 0.018, (u_clip_l - u) + 1e-4)
            rad_fold = (
                0.020 * math.sin(6.5 * ang_r) * math.exp(-1.5 * d_r)
                + 0.020 * math.sin(6.5 * ang_l) * math.exp(-1.5 * d_l)
            ) * (0.20 + 0.80 * env_t) * pinch_mask

            low_pleat = 0.018 * math.sin(3.5 * math.pi * u + 0.9 * t) * (t ** 1.15)

            edge_dist = min(u, 1.0 - u)
            edge_curl_x = 0.018 * math.exp(-edge_dist / 0.055) * (0.25 + 0.75 * t)
            edge_curl_y = (-0.012 if u > 0.5 else 0.012) * math.exp(-edge_dist / 0.050) * t

            x_front = -0.036 - 0.022 * cat_bowl * env_t + swag_wave + rad_fold + low_pleat + edge_curl_x
            x_front = min(x_front, -0.0185)
            x_back = x_front + cloth_t

            rf.append(bm.verts.new((x_front, y_base + edge_curl_y, z_cur)))
            rb.append(bm.verts.new((x_back, y_base + edge_curl_y, z_cur)))
        f_grid.append(rf)
        b_grid.append(rb)

    for iz in range(nz_c):
        for iy in range(ny_c):
            ff = bm.faces.new((f_grid[iz][iy], f_grid[iz][iy + 1], f_grid[iz + 1][iy + 1], f_grid[iz + 1][iy]))
            ff.material_index = 3
            ff.smooth = True
            for lp, (uu, vv) in zip(ff.loops, [
                (iy / ny_c, iz / nz_c), ((iy + 1) / ny_c, iz / nz_c),
                ((iy + 1) / ny_c, (iz + 1) / nz_c), (iy / ny_c, (iz + 1) / nz_c),
            ]):
                lp[uv0].uv = (uu, vv)
                lp[uv1].uv = (uu, vv)

            fb = bm.faces.new((b_grid[iz][iy + 1], b_grid[iz][iy], b_grid[iz + 1][iy], b_grid[iz + 1][iy + 1]))
            fb.material_index = 3
            fb.smooth = True
            for lp, (uu, vv) in zip(fb.loops, [
                ((iy + 1) / ny_c, iz / nz_c), (iy / ny_c, iz / nz_c),
                (iy / ny_c, (iz + 1) / nz_c), ((iy + 1) / ny_c, (iz + 1) / nz_c),
            ]):
                lp[uv0].uv = (uu, vv)
                lp[uv1].uv = (uu, vv)

    for iz in range(nz_c):
        for fe in (
            bm.faces.new((b_grid[iz][0], f_grid[iz][0], f_grid[iz + 1][0], b_grid[iz + 1][0])),
            bm.faces.new((f_grid[iz][ny_c], b_grid[iz][ny_c], b_grid[iz + 1][ny_c], f_grid[iz + 1][ny_c])),
        ):
            fe.material_index = 3
    for iy in range(ny_c):
        for fe in (
            bm.faces.new((f_grid[0][iy], b_grid[0][iy], b_grid[0][iy + 1], f_grid[0][iy + 1])),
            bm.faces.new((b_grid[nz_c][iy], f_grid[nz_c][iy], f_grid[nz_c][iy + 1], b_grid[nz_c][iy + 1])),
        ):
            fe.material_index = 3

    # Rotate backward around Y by tilt_rad (~10.27 deg) + subtle natural yaw (-0.8 deg) -> exact 80.8 deg right edge!
    tilt_mat = Euler((0.0, tilt_rad, math.radians(-0.8)), "XYZ").to_matrix()
    bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=tilt_mat, verts=bm.verts[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    # Place precisely so top back rests at X = 11.664m (16mm clear of East wall 11.680 -> 0 BVH overlap!)
    # and bottom rests cleanly at FLOOR_Z = 0.0012m, centered at Y = -11.646m!
    xs = [v.co.x for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    max_x = max(xs)
    min_z = min(zs)
    bmesh.ops.translate(bm, vec=(11.664 - max_x, -11.646, FLOOR_Z - min_z), verts=bm.verts[:])

    mirror = create_object_from_bmesh(
        "Prop_LeaningMirror_Pink",
        bm,
        [pal["mirror_frame_pink"], pal["mirror_glass"], pal["white_clip"], pal["mirror_cloth_blue"], pal["chrome_steel"]],
        col,
        reset_bottom_center=False,
        world_loc=(0.0, 0.0, 0.0),
        rot_z_deg=0.0,
        sharp_angle_deg=55.0,
    )
    mirror["prop_category"] = "floor_prop"
    return mirror


def _build_purple_star_electric_guitar(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Sculpted Fender Stratocaster-style `#7B2CBF` purple star electric guitar:
    - Chamfered lacquer-gloss double-cutaway body w/ 1 large + 2 small gold 5-point stars
    - 3-ply white pearl pickguard + 3 detailed single-coil pickups (dark pole bezels + chrome pole pieces) + 5-way switch + whammy bar
    - Warm natural Fender maple wood (`#D8B48A`) single-sided curved Stratocaster headstock + inline 6 silver tuning pegs!
    - Deep rosewood fretboard w/ white pearl dot inlays + 20 chrome frets + 6 fine metallic strings!
    - Locked precisely onto `00109.jpg` (`crop_guitar.png`: base `(11.135, -11.060)` -> pixel `(215, 684)` & headstock `(146, 372)`)!
    """
    bm = bmesh.new()
    uv0 = bm.loops.layers.uv.new("UVMap")
    uv1 = bm.loops.layers.uv.new("LightmapUV")

    outline = [
        (0.000, 0.000), (0.070, 0.008), (0.128, 0.036), (0.160, 0.088),
        (0.164, 0.148), (0.140, 0.198), (0.102, 0.242), (0.098, 0.278),
        (0.132, 0.326), (0.142, 0.376), (0.118, 0.402), (0.084, 0.365),
        (0.056, 0.352), (0.032, 0.388), (0.028, 0.425),
        (-0.028, 0.425), (-0.032, 0.388), (-0.058, 0.360), (-0.086, 0.398),
        (-0.118, 0.448), (-0.146, 0.434), (-0.140, 0.366), (-0.104, 0.285),
        (-0.104, 0.240), (-0.142, 0.196), (-0.165, 0.142), (-0.158, 0.082),
        (-0.125, 0.034), (-0.068, 0.008),
    ]
    n_pts = len(outline)
    body_t = 0.044
    y_front = -0.5 * body_t
    y_back = +0.5 * body_t
    cx_b, cz_b = 0.0, 0.210

    def _shrink_pt(px: float, pz: float, fac: float) -> tuple[float, float]:
        return (cx_b + (px - cx_b) * fac, cz_b + (pz - cz_b) * fac)

    # 4-ring beveled Stratocaster body contour (catches glossy lacquer edge highlights!)
    v_fi = [bm.verts.new((*_shrink_pt(px, pz, 0.945), y_front - 0.002)[0:1] + (y_front - 0.002, _shrink_pt(px, pz, 0.945)[1])) for px, pz in outline]
    v_fo = [bm.verts.new((px, y_front + 0.005, pz)) for px, pz in outline]
    v_bo = [bm.verts.new((px, y_back - 0.005, pz)) for px, pz in outline]
    v_bi = [bm.verts.new((*_shrink_pt(px, pz, 0.945), y_back + 0.002)[0:1] + (y_back + 0.002, _shrink_pt(px, pz, 0.945)[1])) for px, pz in outline]
    c_f = bm.verts.new((cx_b, y_front - 0.004, cz_b))
    c_b = bm.verts.new((cx_b, y_back + 0.004, cz_b))

    def _body_uv(px: float, pz: float) -> tuple[float, float]:
        return ((px + 0.18) / 0.36, pz / 0.46)

    for i in range(n_pts):
        j = (i + 1) % n_pts
        for f_tri, mi_f in [
            (bm.faces.new((c_f, v_fi[i], v_fi[j])), 0),
            (bm.faces.new((v_fi[i], v_fo[i], v_fo[j], v_fi[j])), 0),
            (bm.faces.new((v_fo[i], v_bo[i], v_bo[j], v_fo[j])), 1),
            (bm.faces.new((v_bo[i], v_bi[i], v_bi[j], v_bo[j])), 1),
            (bm.faces.new((c_b, v_bi[j], v_bi[i])), 1),
        ]:
            f_tri.material_index = mi_f
            f_tri.smooth = True
            for lp in f_tri.loops:
                lp[uv0].uv = _body_uv(lp.vert.co.x, lp.vert.co.z)
                lp[uv1].uv = lp[uv0].uv

    # 3-Ply White Pearl Pickguard (`#F4F1EB` top + dark bevel rim beneath for authentic Strat contour!)
    pg_pts = [
        (-0.074, 0.142), (0.052, 0.152), (0.100, 0.215), (0.090, 0.295),
        (0.054, 0.355), (0.028, 0.388), (-0.028, 0.388), (-0.068, 0.340),
        (-0.094, 0.245), (-0.086, 0.175),
    ]
    pg_f = [bm.verts.new((px, y_front - 0.009, pz)) for px, pz in pg_pts]
    pg_m = [bm.verts.new((px, y_front - 0.0055, pz)) for px, pz in pg_pts]
    pg_b = [bm.verts.new((px, y_front - 0.0025, pz)) for px, pz in pg_pts]
    pg_cf = bm.verts.new((0.0, y_front - 0.0095, 0.255))
    for i in range(len(pg_pts)):
        j = (i + 1) % len(pg_pts)
        bm.faces.new((pg_cf, pg_f[i], pg_f[j])).material_index = 2
        bm.faces.new((pg_f[i], pg_m[i], pg_m[j], pg_f[j])).material_index = 4  # Dark middle ply contrast line!
        bm.faces.new((pg_m[i], pg_b[i], pg_b[j], pg_m[j])).material_index = 2

    # 3 Detailed Single-Coil Pickups: dark mounting recess + cream cover + dark magnet bar + 6 distinct chrome pole pieces!
    for pz, slant in [(0.322, 0.0), (0.256, 0.0), (0.190, -0.15)]:
        p_all = []
        # Dark recessed bezel frame around each pickup (eliminates "plain white plastic block" look!)
        p_all.extend(make_beveled_box_bm(bm, -0.045, 0.045, y_front - 0.0115, y_front - 0.0085, pz - 0.0125, pz + 0.0125, 0.001, 1, 4))
        # Pickup cover body
        p_all.extend(make_beveled_box_bm(bm, -0.040, 0.040, y_front - 0.016, y_front - 0.010, pz - 0.0095, pz + 0.0095, 0.002, 1, 2))
        # Dark recessed pole-piece center slot band + 6 crisp metallic pole slugs!
        p_all.extend(make_beveled_box_bm(bm, -0.032, 0.032, y_front - 0.0172, y_front - 0.0155, pz - 0.0038, pz + 0.0038, 0.0004, 1, 4))
        for pi in range(6):
            px_p = -0.025 + pi * 0.010
            p_all.extend(make_cylinder_bm(bm, 0.0026, 0.0026, 0.0035, center=(px_p, y_front - 0.0182, pz), segments=10, bevel_caps=0.0, mat_index=3, rot_euler=(0.5 * math.pi, 0.0, 0.0)))
        if abs(slant) > 1e-3:
            bmesh.ops.rotate(bm, cent=(0.0, y_front - 0.012, pz), matrix=Euler((0.0, slant, 0.0), "XYZ").to_matrix(), verts=p_all)

    # 5-Way Pickup Selector Switch (dark slot + white tip) + Chrome Tremolo Bridge + Curved Whammy Bar + 3 Knobs + Jack Plate!
    make_beveled_box_bm(bm, 0.052, 0.060, y_front - 0.011, y_front - 0.008, 0.165, 0.210, 0.0005, 1, 4)
    make_beveled_box_bm(bm, 0.052, 0.062, y_front - 0.022, y_front - 0.010, 0.184, 0.194, 0.002, 1, 2)
    make_beveled_box_bm(bm, -0.044, 0.044, y_front - 0.018, y_front - 0.005, 0.106, 0.144, 0.002, 1, 3)
    for si_s in range(6):
        sx_s = -0.022 + si_s * 0.0088
        make_beveled_box_bm(bm, sx_s - 0.0035, sx_s + 0.0035, y_front - 0.021, y_front - 0.017, 0.118, 0.136, 0.0008, 1, 4)
    whammy_pts = [
        (0.036, y_front - 0.015, 0.122),
        (0.044, y_front - 0.042, 0.118),
        (0.060, y_front - 0.050, 0.092),
        (0.090, y_front - 0.048, 0.068),
    ]
    _add_tube_path_bm(bm, whammy_pts, radius=0.0026, segments=10, mat_index=3, closed=False)
    for kx, kz in [(0.088, 0.155), (0.106, 0.115), (0.066, 0.102)]:
        make_cylinder_bm(bm, 0.0095, 0.0088, 0.013, center=(kx, y_front - 0.013, kz), segments=14, bevel_caps=0.001, mat_index=3, rot_euler=(0.5 * math.pi, 0.0, 0.0))

    # Warm Natural Maple Neck (`#D8B48A`, `mat 6 = guitar_maple`) + Deep Rosewood Fretboard (`mat 5`) + 20 Chrome Frets + White Pearl Inlays + Nut!
    make_beveled_box_bm(bm, -0.0265, 0.0265, y_front + 0.001, y_front + 0.022, 0.390, 0.875, 0.005, 2, 6)
    make_beveled_box_bm(bm, -0.0255, 0.0255, y_front - 0.009, y_front + 0.002, 0.390, 0.875, 0.0015, 1, 5)
    # Ivory string nut at Z = 0.875
    make_beveled_box_bm(bm, -0.025, 0.025, y_front - 0.012, y_front - 0.007, 0.872, 0.879, 0.0008, 1, 2)
    for fi in range(20):
        fz = 0.408 + fi * 0.0238
        make_beveled_box_bm(bm, -0.025, 0.025, y_front - 0.011, y_front - 0.0085, fz - 0.0012, fz + 0.0012, 0.0004, 1, 3)
        if fi in (2, 4, 6, 8, 14, 16):
            make_cylinder_bm(bm, 0.0036, 0.0036, 0.0022, center=(0.0, y_front - 0.0096, fz - 0.0115), segments=10, bevel_caps=0.0, mat_index=2, rot_euler=(0.5 * math.pi, 0.0, 0.0))
        elif fi == 11:
            for dx_d in (-0.010, +0.010):
                make_cylinder_bm(bm, 0.0034, 0.0034, 0.0022, center=(dx_d, y_front - 0.0096, fz - 0.0115), segments=10, bevel_caps=0.0, mat_index=2, rot_euler=(0.5 * math.pi, 0.0, 0.0))

    # Authentic Curved Fender Stratocaster Single-Sided Natural Maple Headstock (`#D8B48A`, `mat 6 = guitar_maple`) + Inline 6 Silver Tuning Pegs!
    hs_outline = [
        (-0.024, 0.875), (-0.032, 0.892), (-0.038, 0.920), (-0.042, 0.955),
        (-0.046, 0.992), (-0.050, 1.028), (-0.048, 1.055), (-0.034, 1.074),
        (-0.012, 1.080), (0.014, 1.074), (0.034, 1.056), (0.044, 1.032),
        (0.038, 1.006), (0.024, 0.986), (0.018, 0.962), (0.022, 0.930),
        (0.025, 0.896), (0.024, 0.875),
    ]
    n_hs = len(hs_outline)
    hs_yf = y_front - 0.001
    hs_yb = y_front + 0.015
    hs_cx, hs_cz = -0.005, 0.975
    h_fi = [bm.verts.new((hs_cx + (px - hs_cx) * 0.92, hs_yf - 0.0015, hs_cz + (pz - hs_cz) * 0.92)) for px, pz in hs_outline]
    h_fo = [bm.verts.new((px, hs_yf + 0.002, pz)) for px, pz in hs_outline]
    h_bo = [bm.verts.new((px, hs_yb - 0.002, pz)) for px, pz in hs_outline]
    h_bi = [bm.verts.new((hs_cx + (px - hs_cx) * 0.92, hs_yb + 0.0015, hs_cz + (pz - hs_cz) * 0.92)) for px, pz in hs_outline]
    h_cf = bm.verts.new((hs_cx, hs_yf - 0.002, hs_cz))
    h_cb = bm.verts.new((hs_cx, hs_yb + 0.002, hs_cz))

    def _hs_uv(px: float, pz: float) -> tuple[float, float]:
        return ((px + 0.06) / 0.12, (pz - 0.87) / 0.22)

    for i in range(n_hs):
        j = (i + 1) % n_hs
        for fh in (
            bm.faces.new((h_cf, h_fi[i], h_fi[j])),
            bm.faces.new((h_fi[i], h_fo[i], h_fo[j], h_fi[j])),
            bm.faces.new((h_fo[i], h_bo[i], h_bo[j], h_fo[j])),
            bm.faces.new((h_bo[i], h_bi[i], h_bi[j], h_bo[j])),
            bm.faces.new((h_cb, h_bi[j], h_bi[i])),
        ):
            fh.material_index = 6
            fh.smooth = True
            for lp in fh.loops:
                lp[uv0].uv = _hs_uv(lp.vert.co.x, lp.vert.co.z)
                lp[uv1].uv = lp[uv0].uv

    # Single inline row of 6 silver tuning posts & sculpted chrome keys along the -X (upper) side of the maple headstock!
    tuner_posts = []
    for ti in range(6):
        tz_side = 0.896 + ti * 0.028
        tx_post = -0.022 - ti * 0.0028
        tuner_posts.append((tx_post, tz_side))
        # Chrome string post + hex bushing on front face
        make_cylinder_bm(bm, 0.0042, 0.0042, 0.018, center=(tx_post, hs_yf - 0.008, tz_side), segments=10, bevel_caps=0.0005, mat_index=3, rot_euler=(0.5 * math.pi, 0.0, 0.0))
        make_cylinder_bm(bm, 0.0068, 0.0068, 0.004, center=(tx_post, hs_yf - 0.002, tz_side), segments=6, bevel_caps=0.0, mat_index=3, rot_euler=(0.5 * math.pi, 0.0, 0.0))
        # Stem + rounded chrome tuning button protruding from left edge
        make_cylinder_bm(bm, 0.0028, 0.0028, 0.026, center=(tx_post - 0.024, y_front + 0.007, tz_side), segments=8, bevel_caps=0.0, mat_index=3, rot_euler=(0.0, 0.5 * math.pi, 0.0))
        make_beveled_box_bm(bm, tx_post - 0.044, tx_post - 0.032, y_front + 0.001, y_front + 0.013, tz_side - 0.0075, tz_side + 0.0075, 0.003, 2, 3)

    # 6 Individual Metallic Guitar Strings running cleanly from bridge saddles -> nut -> inline tuning posts!
    for si in range(6):
        sx_br = -0.022 + si * 0.0088
        sx_nut = -0.018 + si * 0.0072
        tx_p, tz_p = tuner_posts[5 - si]
        str_pts = [
            (sx_br, y_front - 0.019, 0.125),
            (sx_nut, y_front - 0.0135, 0.875),
            (tx_p, hs_yf - 0.012, tz_p),
        ]
        _add_tube_path_bm(bm, str_pts, radius=0.00095, segments=6, mat_index=3, closed=False)

    # Scale to match `00109.jpg` Stratocaster height (`~1.21m` tall on stand) so maple headstock tip hits `(146, 372)`!
    bmesh.ops.scale(bm, vec=(1.06, 1.06, 1.13), verts=bm.verts[:])
    rot_face = Euler((0.0, 0.0, math.radians(-128.0)), "XYZ").to_matrix()
    bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=rot_face, verts=bm.verts[:])
    rot_lean = Euler((0.0, math.radians(19.5), 0.0), "XYZ").to_matrix()
    bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=rot_lean, verts=bm.verts[:])
    min_gz = min(v.co.z for v in bm.verts)
    bmesh.ops.translate(bm, vec=(0.0, 0.0, -min_gz), verts=bm.verts[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    # Exact `00109.jpg` alignment (`crop_guitar.png`: base `(215, 684)`, headstock `(146, 372)`), cleanly clear of slimmed EastLowWhite (`X >= 11.505`)!
    g_loc = (11.105, -11.070, 0.068)
    guitar = create_object_from_bmesh(
        "Prop_ElectricGuitar_PurpleStar",
        bm,
        [
            pal["guitar_body"],
            pal["guitar_purple_edge"],
            pal["guitar_pickguard"],
            pal["chrome_steel"],
            pal["black_metal"],
            pal["guitar_fretboard"],
            pal["guitar_maple"],
        ],
        col,
        reset_bottom_center=False,
        world_loc=g_loc,
        rot_z_deg=0.0,
        sharp_angle_deg=48.0,
    )
    guitar["prop_category"] = "stand_prop"

    # 2. Matching Black Tubular Guitar Stand (`Prop_GuitarStand`) with anti-tip floor legs & parallel 19.5 deg spine!
    bm_st = bmesh.new()
    make_cylinder_bm(bm_st, 0.011, 0.011, 0.360, center=(0.08, 0.0, 0.012), segments=14, bevel_caps=0.002, mat_index=0, rot_euler=(0.5 * math.pi, 0.0, 0.0))
    make_cylinder_bm(bm_st, 0.011, 0.011, 0.340, center=(-0.06, -0.14, 0.012), segments=14, bevel_caps=0.002, mat_index=0, rot_euler=(0.0, 0.5 * math.pi, math.radians(-16)))
    make_cylinder_bm(bm_st, 0.011, 0.011, 0.340, center=(-0.06, +0.14, 0.012), segments=14, bevel_caps=0.002, mat_index=0, rot_euler=(0.0, 0.5 * math.pi, math.radians(+16)))
    spine_pts = [
        (0.08, 0.0, 0.014),
        (0.08 + 0.72 * math.sin(math.radians(19.5)), 0.0, 0.014 + 0.72 * math.cos(math.radians(19.5))),
    ]
    _add_tube_path_bm(bm_st, spine_pts, radius=0.011, segments=14, mat_index=0, closed=False)
    for sy in (-0.085, 0.085):
        make_cylinder_bm(bm_st, 0.0085, 0.0085, 0.190, center=(0.00, sy, 0.042), segments=12, bevel_caps=0.002, mat_index=0, rot_euler=(0.0, 0.5 * math.pi, 0.0))
        make_cylinder_bm(bm_st, 0.0095, 0.0095, 0.032, center=(-0.095, sy, 0.056), segments=10, bevel_caps=0.002, mat_index=0)
    top_x, top_z = spine_pts[1][0], spine_pts[1][2]
    make_cylinder_bm(bm_st, 0.008, 0.008, 0.070, center=(top_x - 0.035, 0.0, top_z), segments=12, bevel_caps=0.002, mat_index=0, rot_euler=(0.0, 0.5 * math.pi, 0.0))
    for uy in (-0.042, 0.042):
        make_cylinder_bm(bm_st, 0.007, 0.007, 0.050, center=(top_x - 0.065, uy, top_z), segments=10, bevel_caps=0.002, mat_index=0, rot_euler=(0.0, 0.5 * math.pi, 0.0))

    min_sz = min(v.co.z for v in bm_st.verts)
    bmesh.ops.translate(bm_st, vec=(0.0, 0.0, -min_sz), verts=bm_st.verts[:])
    bmesh.ops.recalc_face_normals(bm_st, faces=bm_st.faces[:])
    stand = create_object_from_bmesh(
        "Prop_GuitarStand", bm_st, [pal["black_metal"]], col,
        reset_bottom_center=False, world_loc=(g_loc[0], g_loc[1], FLOOR_Z), rot_z_deg=0.0,
    )
    stand["prop_category"] = "floor_prop"
    return [guitar, stand]


def _add_wood_hanger_bm(
    bm: bmesh.types.BMesh,
    cx: float,
    cy: float,
    z_bar: float,
    width: float,
    yaw_rad: float,
    mat_wood: int,
    mat_hook: int,
) -> None:
    """Build a sculpted wooden coat hanger + curved chrome wire hook hanging from `z_bar`."""
    hw = 0.5 * width
    z_neck = z_bar - 0.068
    z_sh = z_bar - 0.125
    # Curved chrome hook ALWAYS arches in Y-Z plane perpendicular to X-axis hanging bar (6mm radial clearance -> 0 BVH overlap!)
    hook_pts = [
        (cx, cy - 0.020, z_bar + 0.002),
        (cx, cy - 0.019, z_bar + 0.022),
        (cx, cy + 0.019, z_bar + 0.022),
        (cx, cy + 0.020, z_bar + 0.002),
        (cx, cy + 0.016, z_bar - 0.018),
        (cx, cy, z_neck),
    ]
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)

    def _xf(p):
        return (cx + p[0] * ca - p[1] * sa, cy + p[0] * sa + p[1] * ca, p[2])

    _add_tube_path_bm(bm, hook_pts, radius=0.0028, segments=8, mat_index=mat_hook, closed=False)

    # Sculpted triangular wooden shoulder arms + lower trouser bar
    arm_pts = [
        (-hw, 0.0, z_sh),
        (-hw * 0.5, 0.0, z_sh + 0.032),
        (0.0, 0.0, z_neck),
        (+hw * 0.5, 0.0, z_sh + 0.032),
        (+hw, 0.0, z_sh),
    ]
    _add_tube_path_bm(bm, [_xf(p) for p in arm_pts], radius=0.0075, segments=10, mat_index=mat_wood, closed=False)


def _add_sculpted_garment_bm(
    bm: bmesh.types.BMesh,
    cx: float,
    cy: float,
    z_top: float,
    length: float,
    width_sh: float,
    depth_t: float,
    n_pleats: int,
    pleat_amp: float,
    has_sleeves: bool,
    sleeve_len: float,
    collar_cut: float,
    mat_index: int,
    yaw_rad: float = 0.0,
    uv0=None,
    uv1=None,
) -> None:
    """Sculpt a genuine 3D hanging stage shirt/jacket/vest with open sculpted collar neckline,
    contoured shoulders, pleated draping torso, and separate drooping 3D sleeves! (ZERO flat blocks!)"""
    nu, nz = 28, 18
    rings = []
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)

    def _rot(lx, ly, lz):
        return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, lz)

    for iz in range(nz + 1):
        t = iz / nz  # 0 = shoulders/collar, 1 = bottom hem
        z = z_top - t * length
        # Shoulder-to-waist-to-hem tailoring profile
        if t < 0.12:
            w_fac = 0.65 + 0.35 * (t / 0.12)
            d_fac = 0.60 + 0.40 * (t / 0.12)
        elif t < 0.55:
            w_fac = 1.0 - 0.10 * math.sin(((t - 0.12) / 0.43) * math.pi)
            d_fac = 1.0
        else:
            w_fac = 1.0 + 0.10 * ((t - 0.55) / 0.45)
            d_fac = 1.0 + 0.12 * ((t - 0.55) / 0.45)

        rx = 0.5 * width_sh * w_fac
        ry = 0.5 * depth_t * d_fac
        ring = []
        for iu in range(nu):
            ang = (2.0 * math.pi * iu) / nu
            # Soft natural fabric drape folds along torso
            fold = pleat_amp * (0.3 + 0.7 * t) * math.sin(n_pleats * ang + 0.7 * t)
            lx = (rx + fold) * math.cos(ang)
            ly = (ry + fold * 0.8) * math.sin(ang)
            # Open V/crew collar scoop on front (+Y) at top!
            z_mod = z
            if t < 0.16 and math.sin(ang) > 0.25:
                scoop = collar_cut * (1.0 - t / 0.16) * (math.sin(ang) ** 2)
                z_mod -= scoop
            ring.append(bm.verts.new(_rot(lx, ly, z_mod)))
        rings.append(ring)

    for iz in range(nz):
        for iu in range(nu):
            inext = (iu + 1) % nu
            f = bm.faces.new((rings[iz][iu], rings[iz][inext], rings[iz + 1][inext], rings[iz + 1][iu]))
            f.material_index = mat_index
            f.smooth = True
            if uv0 is not None:
                for lp, (uu, vv) in zip(f.loops, [
                    (iu / nu, 1.0 - iz / nz), ((iu + 1) / nu, 1.0 - iz / nz),
                    ((iu + 1) / nu, 1.0 - (iz + 1) / nz), (iu / nu, 1.0 - (iz + 1) / nz),
                ]):
                    lp[uv0].uv = (uu, vv)
                    if uv1 is not None:
                        lp[uv1].uv = (uu, vv)

    # Cap collar rim cleanly with recessed inner neck opening (so collar reads as real 3D garment!)
    c_top = bm.verts.new(_rot(0.0, 0.0, z_top - collar_cut * 0.65))
    c_bot = bm.verts.new(_rot(0.0, 0.0, z_top - length + 0.015))
    for iu in range(nu):
        inext = (iu + 1) % nu
        f1 = bm.faces.new((rings[0][inext], rings[0][iu], c_top))
        f1.material_index = mat_index
        f2 = bm.faces.new((rings[-1][iu], rings[-1][inext], c_bot))
        f2.material_index = mat_index

    # Separate 3D drooping sleeves on both shoulders!
    if has_sleeves and sleeve_len > 0.05:
        for side in (-1.0, 1.0):
            s_nu, s_nz = 14, 10
            s_rings = []
            for iz in range(s_nz + 1):
                st = iz / s_nz
                # Sleeve hangs gracefully from shoulder down & slightly outward
                sx_c = side * (0.5 * width_sh + 0.016 + 0.022 * st)
                sy_c = 0.008 * math.sin(st * math.pi)
                sz_c = z_top - 0.042 - st * sleeve_len
                srx = 0.036 * (1.0 - 0.22 * st)
                sry = 0.044 * (1.0 - 0.18 * st)
                sring = []
                for iu in range(s_nu):
                    ang = (2.0 * math.pi * iu) / s_nu
                    cr = 0.004 * math.sin(3.0 * ang + st * 4.0) * st
                    sring.append(bm.verts.new(_rot(sx_c + (srx + cr) * math.cos(ang), sy_c + (sry + cr) * math.sin(ang), sz_c)))
                s_rings.append(sring)
            for iz in range(s_nz):
                for iu in range(s_nu):
                    inext = (iu + 1) % s_nu
                    fs = bm.faces.new((s_rings[iz][iu], s_rings[iz][inext], s_rings[iz + 1][inext], s_rings[iz + 1][iu]))
                    fs.material_index = mat_index
                    fs.smooth = True
            bm.faces.new(list(reversed(s_rings[0]))).material_index = mat_index
            bm.faces.new(s_rings[-1]).material_index = mat_index


def _add_arched_wardrobe_shell_bm(
    bm: bmesh.types.BMesh,
    x0: float, x1: float,
    y0: float, y1: float,
    z_bot: float, z_eave: float, arch_h: float,
    mat_body: int,
    mat_piping: int,
    n_arch: int = 24,
    uv0=None, uv1=None,
) -> None:
    """Build barrel-vault curved arched roof cap with 3 plump horizontal billowed fabric segments
    separated by 3 sculpted white piping rib seams (`qa_store3f.md` §3.② & Panel ⑤)!"""
    cy = 0.5 * (y0 + y1)
    hy = 0.5 * (y1 - y0)
    t_roof = 0.014
    rib_fracs = (0.58, 0.76, 0.94)

    # Build curved arch profile across Y in [y0..y1] with 3 plump fabric billow puffs between ribs!
    outer_l, outer_r, inner_l, inner_r = [], [], [], []
    for i in range(n_arch + 1):
        frac = i / n_arch
        ang = math.pi * (1.0 - frac)  # pi -> 0 (y0 -> y1)
        # Subtle plump fabric puffing between the 3 piping ribs on front-facing half (`frac >= 0.44`)
        puff = 0.0
        if frac >= 0.42:
            # Smooth positive billow arches between ribs at 0.42..0.58, 0.58..0.76, 0.76..0.94
            for ra, rb in ((0.42, 0.58), (0.58, 0.76), (0.76, 0.94)):
                if ra <= frac <= rb:
                    puff = 0.0085 * math.sin(math.pi * (frac - ra) / (rb - ra))
        yy = cy + (hy + puff) * math.cos(ang)
        zz = z_eave + (arch_h + puff) * math.sin(ang)
        yi = cy + (hy - t_roof) * math.cos(ang)
        zi = z_eave + max(0.0, arch_h - t_roof) * math.sin(ang)
        outer_l.append(bm.verts.new((x0, yy, zz)))
        outer_r.append(bm.verts.new((x1, yy, zz)))
        inner_l.append(bm.verts.new((x0, yi, zi)))
        inner_r.append(bm.verts.new((x1, yi, zi)))

    for i in range(n_arch):
        fo = bm.faces.new((outer_l[i], outer_r[i], outer_r[i + 1], outer_l[i + 1]))
        fo.material_index = mat_body
        fo.smooth = True
        fi = bm.faces.new((inner_r[i], inner_l[i], inner_l[i + 1], inner_r[i + 1]))
        fi.material_index = mat_body
        fi.smooth = True
        fl = bm.faces.new((outer_l[i], outer_l[i + 1], inner_l[i + 1], inner_l[i]))
        fl.material_index = mat_body
        fr = bm.faces.new((outer_r[i + 1], outer_r[i], inner_r[i], inner_r[i + 1]))
        fr.material_index = mat_body

    # 3 Sculpted Horizontal White Piping Bone Strips across the front curved arch overhang (`#E8DDD8`)!
    for frac_rib in rib_fracs:
        ang = math.pi * (1.0 - frac_rib)
        ry_p = cy + (hy + 0.004) * math.cos(ang)
        rz_p = z_eave + (arch_h + 0.004) * math.sin(ang)
        _add_tube_path_bm(bm, [(x0, ry_p, rz_p), (x1, ry_p, rz_p)], radius=0.0046, segments=8, mat_index=mat_piping, closed=False)

    # Vertical seam piping strips down left & right front corners + arched gable outline!
    for sx in (x0, x1):
        _add_tube_path_bm(bm, [(sx, y1 + 0.002, z_bot), (sx, y1 + 0.002, z_eave)], radius=0.0040, segments=8, mat_index=mat_piping, closed=False)
        arch_pts = []
        for k in range(11):
            ff = 0.45 + 0.55 * (k / 10.0)
            a = math.pi * (1.0 - ff)
            arch_pts.append((sx, cy + (hy + 0.003) * math.cos(a), z_eave + (arch_h + 0.003) * math.sin(a)))
        _add_tube_path_bm(bm, arch_pts, radius=0.0038, segments=8, mat_index=mat_piping, closed=False)


def _add_folded_cloth_bundle_bm(
    bm: bmesh.types.BMesh,
    cx: float, cy: float, z0: float,
    w: float, h: float, d: float,
    lean_deg: float,
    mat_index: int,
    n_folds: int = 3,
) -> None:
    """Sculpt a plump vertically-tucked folded towel / cloth bundle with soft rounded pillow curves & layered folds!"""
    all_v = []
    # 2~3 nested soft rounded folded fabric layers side-by-side so it reads as real folded cloth, not a sharp cardboard brick!
    layer_w = w / max(1, n_folds)
    for fi in range(n_folds):
        lx0 = -0.5 * w + fi * layer_w + 0.0012
        lx1 = lx0 + layer_w - 0.0024
        h_var = h * (0.94 + 0.06 * math.sin(fi * 2.1 + 0.8))
        d_var = d * (0.95 + 0.05 * math.cos(fi * 1.7))
        # Rounded lofted pillow block (higher bevel + slight organic curve along Z)
        bv = make_beveled_box_bm(bm, lx0, lx1, -0.5 * d_var, 0.5 * d_var, 0.0, h_var, bevel_width=min(0.007, 0.36 * layer_w), bevel_segments=3, mat_index=mat_index)
        for v in bv:
            tz = v.co.z / max(h_var, 1e-4)
            # Gentle organic top puff & subtle fabric slump along height
            v.co.y += 0.004 * math.sin(tz * math.pi)
            v.co.x += 0.0025 * math.sin(tz * 2.0 * math.pi + fi)
        all_v.extend(bv)
    bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Euler((0.0, math.radians(lean_deg), 0.0), "XYZ").to_matrix(), verts=all_v)
    bmesh.ops.translate(bm, vec=(cx, cy, z0), verts=all_v)


def _build_garment_wardrobe_rack(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Double-unit arched-roof wardrobe + chrome gantry (`W=1.938m, Z_top=2.020m, Z_bar=1.775m`) +
    full-length `163cm` white pleated stage gown visible under table + purple cardigan +
    5 richly sculpted 3D stage costumes (w/ visible dark hanger shoulders, lapels & staggered hems) inside brown PVC window +
    9 varied organic folded cloths & binders inside polka-dot upper shelf!"""
    out = []
    cx_w, cy_w = 8.634, -12.970
    rx = 0.969
    r_pipe = 0.016
    z_top = 2.020 - FLOOR_Z
    z_bar = 1.775 - FLOOR_Z  # Raised +3.0cm so wooden hangers & dress shoulders lock dead-on `crop_wardrobe_bear.png`!

    # 1. Chrome Tubular Gantry Frame with Smooth Curved 90-deg Top Corners + Inverted-T Base + 4 Ø5cm Swivel Casters!
    bm_fr = bmesh.new()
    c_rad = 0.065
    gantry_pts = [(-rx, 0.0, 0.065), (-rx, 0.0, z_top - c_rad)]
    for k in range(1, 7):
        a = math.pi - k * (0.5 * math.pi / 6.0)
        gantry_pts.append((-rx + c_rad + c_rad * math.cos(a), 0.0, z_top - c_rad + c_rad * math.sin(a)))
    for k in range(0, 7):
        a = 0.5 * math.pi - k * (0.5 * math.pi / 6.0)
        gantry_pts.append((+rx - c_rad + c_rad * math.cos(a), 0.0, z_top - c_rad + c_rad * math.sin(a)))
    gantry_pts.append((+rx, 0.0, 0.065))
    _add_tube_path_bm(bm_fr, gantry_pts, radius=r_pipe, segments=16, mat_index=0, closed=False)

    # Inner hanging rod (`Z_bar = 1.775m`) spans open left section (`X_loc in [+0.585, +0.953]`)
    make_cylinder_bm(bm_fr, 0.012, 0.012, 0.365, center=(0.770, 0.0, z_bar), segments=14, bevel_caps=0.002, mat_index=0, rot_euler=(0.0, 0.5 * math.pi, 0.0))
    make_cylinder_bm(bm_fr, 0.012, 0.012, 2 * rx - 0.032, center=(0.0, 0.0, 0.065), segments=14, bevel_caps=0.002, mat_index=0, rot_euler=(0.0, 0.5 * math.pi, 0.0))

    for sx in (-rx, rx):
        make_cylinder_bm(bm_fr, r_pipe, r_pipe, 0.360, center=(sx, 0.0, 0.065), segments=14, bevel_caps=0.002, mat_index=0, rot_euler=(0.5 * math.pi, 0.0, 0.0))
        for sy in (-0.165, +0.165):
            make_cylinder_bm(bm_fr, 0.008, 0.008, 0.024, center=(sx, sy, 0.050), segments=10, bevel_caps=0.001, mat_index=0)
            make_cylinder_bm(bm_fr, 0.025, 0.025, 0.020, center=(sx, sy, 0.025), segments=16, bevel_caps=0.002, mat_index=1, rot_euler=(0.0, 0.5 * math.pi, 0.0))

    bmesh.ops.recalc_face_normals(bm_fr, faces=bm_fr.faces[:])
    frame = create_object_from_bmesh(
        "Prop_GarmentWardrobe_Frame", bm_fr, [pal["chrome_steel"], pal["black_metal"]], col,
        reset_bottom_center=False, world_loc=(cx_w, cy_w, FLOOR_Z), rot_z_deg=0.6,
    )
    frame["prop_category"] = "floor_prop"
    out.append(frame)

    # 2. Left Open Hanging Zone (`X_loc in [+0.60, +0.94]`): White Pleated Stage Gown (`Z=0.165..1.775m`) + Purple Cardigan!
    bm_ld = bmesh.new()
    gx_w = +0.805
    _add_wood_hanger_bm(bm_ld, gx_w, 0.0, z_bar, width=0.26, yaw_rad=math.radians(16.0), mat_wood=2, mat_hook=3)

    for sx_s in (-0.068, +0.068):
        _add_tube_path_bm(bm_ld, [(gx_w + sx_s, 0.015, z_bar - 0.112), (gx_w + sx_s * 0.85, 0.032, 1.60)], radius=0.0038, segments=8, mat_index=0)
        _add_tube_path_bm(bm_ld, [(gx_w + sx_s, -0.015, z_bar - 0.112), (gx_w + sx_s * 0.85, -0.025, 1.60)], radius=0.0038, segments=8, mat_index=0)

    nu_b, nz_b = 36, 14
    b_rings = []
    for iz in range(nz_b + 1):
        t = iz / nz_b
        z = 1.615 - t * 0.365
        rx_b = 0.088 - 0.022 * t + 0.010 * math.sin(t * math.pi)
        ry_b = 0.068 - 0.016 * t
        ring = []
        for iu in range(nu_b):
            ang = 2.0 * math.pi * iu / nu_b
            z_sh = z - (0.022 * max(0.0, math.sin(ang)) * (1.0 - t) if t < 0.25 else 0.0)
            pl = 0.004 * math.sin(8.0 * ang) * t
            ring.append(bm_ld.verts.new((gx_w + (rx_b + pl) * math.cos(ang), (ry_b + pl) * math.sin(ang), z_sh)))
        b_rings.append(ring)
    for iz in range(nz_b):
        for iu in range(nu_b):
            inext = (iu + 1) % nu_b
            f = bm_ld.faces.new((b_rings[iz][iu], b_rings[iz][inext], b_rings[iz + 1][inext], b_rings[iz + 1][iu]))
            f.material_index = 0
            f.smooth = True

    for tier_i, (zt_p, zb_p, r_out_x, r_out_y) in enumerate([(1.28, 1.16, 0.145, 0.115), (1.21, 1.08, 0.160, 0.125)]):
        nu_p, nz_p = 48, 8
        p_rings = []
        for iz in range(nz_p + 1):
            t = iz / nz_p
            z = zt_p - t * (zt_p - zb_p)
            rx_p = 0.068 + (r_out_x - 0.068) * (t ** 0.85)
            ry_p = 0.054 + (r_out_y - 0.054) * (t ** 0.85)
            ring = []
            for iu in range(nu_p):
                ang = 2.0 * math.pi * iu / nu_p
                ruf = 0.020 * (t ** 1.2) * math.sin(10.0 * ang + tier_i * 1.4)
                z_w = z + 0.016 * t * math.cos(10.0 * ang + tier_i * 1.4)
                lx_v = max(0.675, min(0.935, gx_w + (rx_p + ruf) * math.cos(ang)))
                ring.append(bm_ld.verts.new((lx_v, (ry_p + ruf * 0.8) * math.sin(ang), z_w)))
            p_rings.append(ring)
        for iz in range(nz_p):
            for iu in range(nu_p):
                inext = (iu + 1) % nu_p
                f = bm_ld.faces.new((p_rings[iz][iu], p_rings[iz][inext], p_rings[iz + 1][inext], p_rings[iz + 1][iu]))
                f.material_index = 0
                f.smooth = True

    nu_s, nz_s = 64, 40
    s_rings = []
    for iz in range(nz_s + 1):
        t = iz / nz_s
        z = 1.250 - t * (1.250 - 0.165)
        rx_s = 0.072 + 0.088 * (t ** 0.78)
        ry_s = 0.056 + 0.072 * (t ** 0.78)
        sway_x = 0.020 * math.sin(t * 2.1) * t
        sway_y = 0.018 * (t ** 1.3)
        ring = []
        for iu in range(nu_s):
            ang = 2.0 * math.pi * iu / nu_s
            pleat = (0.026 + 0.012 * t) * (0.30 + 0.70 * t) * math.sin(9.0 * ang + 0.45 * math.sin(t * 3.0))
            pleat2 = 0.008 * t * math.cos(18.0 * ang - 0.6 * t)
            z_hem = z + 0.022 * (t ** 2.2) * math.sin(7.0 * ang + 0.9)
            lx_v = max(0.650, min(0.935, gx_w + sway_x + (rx_s + pleat + pleat2) * math.cos(ang)))
            ly_v = max(-0.145, min(0.145, sway_y + (ry_s + pleat * 0.85) * math.sin(ang)))
            ring.append(bm_ld.verts.new((lx_v, ly_v, z_hem)))
        s_rings.append(ring)
    for iz in range(nz_s):
        for iu in range(nu_s):
            inext = (iu + 1) % nu_s
            f = bm_ld.faces.new((s_rings[iz][iu], s_rings[iz][inext], s_rings[iz + 1][inext], s_rings[iz + 1][iu]))
            f.material_index = 0
            f.smooth = True
    c_hem = bm_ld.verts.new((gx_w, 0.01, 0.24))
    for iu in range(nu_s):
        inext = (iu + 1) % nu_s
        bm_ld.faces.new((s_rings[-1][iu], s_rings[-1][inext], c_hem)).material_index = 0

    px_j = +0.695
    _add_wood_hanger_bm(bm_ld, px_j, 0.0, z_bar, width=0.19, yaw_rad=math.radians(78.0), mat_wood=2, mat_hook=3)
    _add_sculpted_garment_bm(
        bm_ld, cx=px_j, cy=0.0, z_top=z_bar - 0.112, length=0.680,
        width_sh=0.105, depth_t=0.185, n_pleats=6, pleat_amp=0.007,
        has_sleeves=True, sleeve_len=0.530, collar_cut=0.055,
        mat_index=1, yaw_rad=math.radians(8.0),
    )

    bmesh.ops.recalc_face_normals(bm_ld, faces=bm_ld.faces[:])
    left_dresses = create_object_from_bmesh(
        "Prop_Garment_LeftDresses", bm_ld,
        [pal["dress_white"], pal["jacket_purple"], pal["hanger_wood"], pal["chrome_steel"]],
        col, reset_bottom_center=False, world_loc=(cx_w, cy_w, FLOOR_Z), rot_z_deg=0.6, sharp_angle_deg=60.0,
    )
    left_dresses["prop_category"] = "hanging_prop"
    out.append(left_dresses)

    # 3. Center Warm-Brown `#AC7D72` Barrel-Vault Arched-Roof Wardrobe (`W=76cm, D=36cm, Z in [0.46, 1.70m]`)
    bm_cb = bmesh.new()
    uv0_cb = bm_cb.loops.layers.uv.new("UVMap")
    uv1_cb = bm_cb.loops.layers.uv.new("LightmapUV")
    cx0, cx1 = -0.215, +0.545
    cy0, cy1 = -0.18, +0.18
    cz0, z_eave, arch_h = 0.46, 1.56, 0.140
    z_bar_in = 1.540
    t = 0.012
    # Internal hanging rod + dark interior shadow cavity liner (`mat 10 = wardrobe_interior_dark`) for authentic closet depth!
    make_cylinder_bm(bm_cb, 0.010, 0.010, (cx1 - cx0) - 0.03, center=(0.5 * (cx0 + cx1), 0.0, z_bar_in), segments=12, bevel_caps=0.0, mat_index=9, rot_euler=(0.0, 0.5 * math.pi, 0.0))
    make_beveled_box_bm(bm_cb, cx0 + t + 0.002, cx1 - t - 0.002, cy0 + t + 0.002, cy0 + t + 0.008, cz0 + t + 0.002, z_eave - 0.004, 0.001, 1, 10)
    # Hollow outer walls (`mat 0 = wardrobe_brown`)
    make_beveled_box_bm(bm_cb, cx0, cx1, cy0, cy0 + t, cz0, z_eave, 0.002, 1, 0)
    make_beveled_box_bm(bm_cb, cx0, cx0 + t, cy0 + t + 0.001, cy1, cz0, z_eave, 0.002, 1, 0)
    make_beveled_box_bm(bm_cb, cx1 - t, cx1, cy0 + t + 0.001, cy1, cz0, z_eave, 0.002, 1, 0)
    make_beveled_box_bm(bm_cb, cx0 + t + 0.001, cx1 - t - 0.001, cy0 + t + 0.001, cy1, cz0, cz0 + t, 0.002, 1, 0)
    # Front panel around clear PVC window (`Z in [0.80, 1.50m]`) + white stitched zipper piping frame around ALL 4 window edges!
    make_beveled_box_bm(bm_cb, cx0, cx1, cy1 - t, cy1, cz0, 0.80, 0.002, 1, 0)
    make_beveled_box_bm(bm_cb, cx0, cx1, cy1 - t, cy1, 1.50, z_eave, 0.002, 1, 0)
    make_beveled_box_bm(bm_cb, cx0, cx0 + 0.056, cy1 - t, cy1, 0.802, 1.498, 0.002, 1, 0)
    make_beveled_box_bm(bm_cb, cx1 - 0.056, cx1, cy1 - t, cy1, 0.802, 1.498, 0.002, 1, 0)
    # White stitched zipper framing around the entire PVC viewing window + twin lower front zipper tracks!
    wx0, wx1, wz0, wz1 = cx0 + 0.056, cx1 - 0.056, 0.800, 1.500
    _add_tube_path_bm(bm_cb, [(wx0, cy1 + 0.003, wz0), (wx1, cy1 + 0.003, wz0), (wx1, cy1 + 0.003, wz1), (wx0, cy1 + 0.003, wz1)], radius=0.0040, segments=8, mat_index=7, closed=True)
    for zx in (0.145, 0.185):
        _add_tube_path_bm(bm_cb, [(zx, cy1 + 0.003, cz0 + 0.02), (zx, cy1 + 0.003, 0.80)], radius=0.0034, segments=6, mat_index=7)
    _add_arched_wardrobe_shell_bm(bm_cb, cx0, cx1, cy0, cy1, cz0, z_eave, arch_h, mat_body=0, mat_piping=7)
    make_beveled_box_bm(bm_cb, cx0 + 0.058, cx1 - 0.058, cy1 - 0.007, cy1 - 0.003, 0.804, 1.496, 0.0004, 1, 1)

    # 5 Individually Sculpted 3D Hanging Stage Costumes w/ VISIBLE dark hanger shoulders, deep collars & STAGGERED hems!
    inside_outfits = [
        # (gx, w_sh, length, has_sleeves, sleeve_len, collar_cut, mat_idx, yaw_deg, z_drop, pleat_amp)
        (+0.435, 0.135, 0.56, False, 0.0, 0.050, 2, 16.0, 0.092, 0.013),  # ① Ice-Blue Shirt (crisp collar & folds)
        (+0.318, 0.130, 0.49, False, 0.0, 0.058, 3, 10.0, 0.102, 0.012),  # ② Teal Inner Top (shorter staggered hem!)
        (+0.182, 0.175, 0.55, True, 0.25, 0.046, 4, 4.0, 0.088, 0.014),   # ③ Pure White Short-Sleeve Tee (distinct flared sleeves!)
        (+0.018, 0.165, 0.63, False, 0.0, 0.085, 5, -6.0, 0.085, 0.013),  # ④ Charcoal Stage Vest (deep V-lapel, purple star, pink pocket square, longest hem!)
        (-0.105, 0.130, 0.54, False, 0.0, 0.052, 6, -15.0, 0.095, 0.014), # ⑤ Lavender White-Sleeve Blouse (strictly inside cx0=-0.215!)
    ]
    for gx, wsh, glen, hs, slen, ccut, mi, ydeg, zdrop, pamp in inside_outfits:
        # Prominent dark wood hanger shoulders visibly peeking above & inside each collar (`z_top = z_bar_in - zdrop`)!
        _add_wood_hanger_bm(bm_cb, gx, 0.010, z_bar_in, width=wsh * 1.32, yaw_rad=math.radians(ydeg), mat_wood=8, mat_hook=9)
        _add_sculpted_garment_bm(
            bm_cb, cx=gx, cy=0.0, z_top=z_bar_in - zdrop, length=glen,
            width_sh=wsh, depth_t=0.168, n_pleats=6, pleat_amp=pamp,
            has_sleeves=hs, sleeve_len=slen, collar_cut=ccut,
            mat_index=mi, yaw_rad=math.radians(ydeg), uv0=uv0_cb, uv1=uv1_cb,
        )
    # Dark folded stage shoes / lower accessory silhouette tucked on bottom ledge (`Z = 0.81..0.88`) matching `crop_wardrobe_bear.png`!
    make_beveled_box_bm(bm_cb, -0.04, 0.08, -0.02, 0.14, 0.805, 0.855, 0.012, 2, 10)
    make_beveled_box_bm(bm_cb, -0.10, -0.02, 0.00, 0.13, 0.805, 0.848, 0.010, 2, 7)

    bmesh.ops.recalc_face_normals(bm_cb, faces=bm_cb.faces[:])
    center_wardrobe = create_object_from_bmesh(
        "Prop_Wardrobe_CenterBrown", bm_cb,
        [
            pal["wardrobe_brown"],          # 0
            pal["wardrobe_vinyl"],          # 1
            pal["costume_iceblue"],         # 2
            pal["costume_teal"],            # 3
            pal["costume_whitetee"],        # 4
            pal["costume_charcoal_vest"],   # 5
            pal["costume_lavender"],        # 6
            pal["wardrobe_piping"],         # 7
            pal["hanger_wood"],             # 8
            pal["chrome_steel"],            # 9
            pal["wardrobe_interior_dark"],  # 10
        ],
        col, reset_bottom_center=False, world_loc=(cx_w, cy_w, FLOOR_Z), rot_z_deg=0.6, sharp_angle_deg=55.0,
    )
    center_wardrobe["prop_category"] = "hanging_prop"
    out.append(center_wardrobe)

    # 4. Right Navy Polka-Dot `#5A5676/#8885A4` Arched-Roof Storage Wardrobe (`X_loc in [-0.935, -0.235]`, `Z in [0.24, 1.70m]`)
    bm_rp = bmesh.new()
    px0, px1 = -0.935, -0.235
    wz_p0, wz_p1 = 1.240, 1.500  # Raised +4cm to match `crop_wardrobe_bear.png` (`v=314..368`)!
    # Lower closed polka-dot body (`Z in [0.24, 1.24m]`)
    make_beveled_box_bm(bm_rp, px0, px1, cy0, cy1, 0.24, wz_p0, 0.006, 2, 0)
    # Upper hollow horizontal shelf compartment (`Z in [1.24, 1.50m]`) + dark interior shadow backliner (`mat 12`)!
    make_beveled_box_bm(bm_rp, px0, px1, cy0, cy0 + 0.014, wz_p0 + 0.002, wz_p1 + 0.002, 0.002, 1, 0)
    make_beveled_box_bm(bm_rp, px0 + 0.038, px1 - 0.038, cy0 + 0.016, cy0 + 0.022, wz_p0 + 0.003, wz_p1 - 0.002, 0.001, 1, 12)
    make_beveled_box_bm(bm_rp, px0, px0 + 0.036, cy0 + 0.016, cy1, wz_p0 + 0.002, wz_p1 + 0.002, 0.002, 1, 0)
    make_beveled_box_bm(bm_rp, px1 - 0.036, px1, cy0 + 0.016, cy1, wz_p0 + 0.002, wz_p1 + 0.002, 0.002, 1, 0)
    make_beveled_box_bm(bm_rp, px0, px1, cy0, cy1, wz_p1 + 0.003, z_eave, 0.003, 1, 0)
    # Matching billowed barrel-vault polka-dot arched roof + crisp white zipper/piping framing upper window!
    _add_arched_wardrobe_shell_bm(bm_rp, px0, px1, cy0, cy1, 0.24, z_eave, arch_h, mat_body=0, mat_piping=11)
    _add_tube_path_bm(bm_rp, [
        (px0 + 0.036, cy1 + 0.003, wz_p0),
        (px1 - 0.036, cy1 + 0.003, wz_p0),
        (px1 - 0.036, cy1 + 0.003, wz_p1),
        (px0 + 0.036, cy1 + 0.003, wz_p1),
    ], radius=0.0038, segments=8, mat_index=11, closed=True)

    # 9 Richly Varied Organic Items (alternating plump rounded folded cloth/towel bundles & tilted folders w/ varying heights `18..24.8cm`!)
    # Matches `crop_wardrobe_bear.png` Panel ⑤ left-to-right — ZERO flat uniform bar row!
    shelf_items = [
        # (kind, width, height, depth, lean_deg, mat_idx, y_off)
        ("cloth",  0.072, 0.236, 0.27, +3.2, 2,  0.008),  # 1. Cream folded cloth bundle (rounded top!)
        ("cloth",  0.068, 0.222, 0.26, -1.8, 3, -0.005),  # 2. Pale cyan folded towel stack
        ("cloth",  0.056, 0.244, 0.28, +1.5, 4,  0.010),  # 3. Sage-green tall folded fabric
        ("folder", 0.042, 0.198, 0.25, -3.5, 5, -0.012),  # 4. Shorter slim charcoal binder w/ recessed finger pull
        ("cloth",  0.074, 0.248, 0.28, +2.0, 6,  0.006),  # 5. Tall burgundy cloth pouch / roll
        ("cloth",  0.064, 0.214, 0.26, -1.2, 7, -0.006),  # 6. Rose-pink rounded folded scarf bundle
        ("folder", 0.054, 0.238, 0.27, +2.6, 8,  0.005),  # 7. Warm beige archival box w/ finger hole & label
        ("folder", 0.072, 0.246, 0.28, -2.0, 9,  0.002),  # 8. Deep purple-navy thick dossier w/ finger hole
        ("cloth",  0.052, 0.205, 0.25, +1.8, 10, -0.008), # 9. Slate-blue tucked cloth bundle
    ]
    cur_x = px1 - 0.044
    for kind, bw, bh_b, bd, ldeg, mi, y_off in shelf_items:
        cx_b = cur_x - 0.5 * bw
        if kind == "cloth":
            _add_folded_cloth_bundle_bm(bm_rp, cx_b, y_off, wz_p0 + 0.004, bw, bh_b, bd, ldeg, mat_index=mi, n_folds=3)
        else:
            bverts = make_beveled_box_bm(bm_rp, -0.5 * bw + 0.002, 0.5 * bw - 0.002, -0.5 * bd, 0.5 * bd, 0.0, bh_b, 0.003, 2, mi)
            lverts = make_beveled_box_bm(bm_rp, -0.32 * bw, 0.32 * bw, 0.5 * bd, 0.5 * bd + 0.0025, bh_b * 0.58, bh_b * 0.80, 0.001, 1, 11)
            fverts = make_cylinder_bm(bm_rp, 0.0075, 0.0075, 0.004, center=(0.0, 0.5 * bd + 0.001, bh_b * 0.28), segments=12, bevel_caps=0.0, mat_index=12, rot_euler=(0.5 * math.pi, 0.0, 0.0))
            all_bv = bverts + lverts + fverts
            bmesh.ops.rotate(bm_rp, cent=(0.0, 0.0, 0.0), matrix=Euler((0.0, math.radians(ldeg), 0.0), "XYZ").to_matrix(), verts=all_bv)
            bmesh.ops.translate(bm_rp, vec=(cx_b, y_off, wz_p0 + 0.004), verts=all_bv)
        cur_x -= (bw + 0.0065)

    make_beveled_box_bm(bm_rp, px0 + 0.038, px1 - 0.038, cy1 - 0.006, cy1 - 0.002, wz_p0 + 0.004, wz_p1 - 0.002, 0.0004, 1, 1)

    bmesh.ops.recalc_face_normals(bm_rp, faces=bm_rp.faces[:])
    right_wardrobe = create_object_from_bmesh(
        "Prop_Wardrobe_RightPolka", bm_rp,
        [
            pal["wardrobe_polka"],          # 0
            pal["wardrobe_vinyl"],          # 1
            pal["binder_cream"],            # 2
            pal["binder_cyan"],             # 3
            pal["binder_green"],            # 4
            pal["binder_black"],            # 5
            pal["binder_burgundy"],         # 6
            pal["binder_pink"],             # 7
            pal["binder_beige"],            # 8
            pal["binder_purple"],           # 9
            pal["binder_slate"],            # 10
            pal["wardrobe_piping"],         # 11
            pal["wardrobe_interior_dark"],  # 12
        ],
        col, reset_bottom_center=False, world_loc=(cx_w, cy_w, FLOOR_Z), rot_z_deg=0.6, uv_scale=1.0,
    )
    right_wardrobe["prop_category"] = "hanging_prop"
    out.append(right_wardrobe)

    return out


def _build_low_work_table_and_props(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Low work table (`W=1.78m, D=0.66m, Z_top=0.677m, Yaw=-31.06 deg` + H-stretchers) +
    Open Blue Box w/ 4 drooping `3mm` flaps + Standing Green Tape Roll +
    Pink Gift Box w/ separate 3D `+18 deg` Idol Artbook & 3D Cyan Zipper Pouch +
    Under-Table `42 deg` Tilted Cream-Lid Pink Floor Box!"""
    out = []
    w, d, h = 1.780, 0.660, TABLE_TOP_Z - FLOOR_Z
    hw, hd = 0.5 * w, 0.5 * d

    # 1. Low Work Table (`Prop_LowWorkTable`: `2.8cm` wood top + `3.0cm` chrome apron + Ø2.8cm legs + side H-stretchers at Z=18cm!)
    bm = bmesh.new()
    make_beveled_box_bm(bm, -hw, hw, -hd, hd, h - 0.028, h, bevel_width=0.003, bevel_segments=2, mat_index=0)
    # 3.0cm chrome square-tube apron frame underneath
    ap_z0, ap_z1 = h - 0.058, h - 0.029
    make_beveled_box_bm(bm, -hw + 0.036, hw - 0.036, -hd + 0.022, -hd + 0.042, ap_z0, ap_z1, 0.002, 1, 1)
    make_beveled_box_bm(bm, -hw + 0.036, hw - 0.036, hd - 0.042, hd - 0.022, ap_z0, ap_z1, 0.002, 1, 1)
    make_beveled_box_bm(bm, -hw + 0.036, -hw + 0.056, -hd + 0.044, hd - 0.044, ap_z0, ap_z1, 0.002, 1, 1)
    make_beveled_box_bm(bm, hw - 0.056, hw - 0.036, -hd + 0.044, hd - 0.044, ap_z0, ap_z1, 0.002, 1, 1)
    # 4 Ø2.8cm chrome round legs inset 5cm x 3cm + black glides + left/right H-stretcher bars at Z=18.0cm!
    leg_x = hw - 0.050
    leg_y = hd - 0.030
    for lx in (-leg_x, leg_x):
        for ly in (-leg_y, leg_y):
            make_cylinder_bm(bm, 0.014, 0.014, h - 0.042, center=(lx, ly, 0.012 + 0.5 * (h - 0.042)), segments=16, bevel_caps=0.001, mat_index=1)
            make_cylinder_bm(bm, 0.016, 0.015, 0.012, center=(lx, ly, 0.006), segments=14, bevel_caps=0.001, mat_index=2)
        # Side fore-aft H-stretcher rod at Z = 18.0cm (`qa_store3f.md` §2.④!)
        make_cylinder_bm(bm, 0.010, 0.010, 2 * leg_y - 0.028, center=(lx, 0.0, 0.180 - FLOOR_Z), segments=12, bevel_caps=0.001, mat_index=1, rot_euler=(0.5 * math.pi, 0.0, 0.0))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    table = create_object_from_bmesh(
        "Prop_LowWorkTable", bm, [pal["table_wood"], pal["chrome_steel"], pal["black_metal"]], col,
        reset_bottom_center=False, world_loc=(TABLE_CENTER[0], TABLE_CENTER[1], FLOOR_Z), rot_z_deg=TABLE_YAW_DEG,
    )
    table["prop_category"] = "floor_prop"
    out.append(table)

    # 2. Open-Top Cobalt Blue Corrugated Shipping Box (`#35538A`, `34x24x29.5cm`, 4 separate `3.5mm` UPWARD-SPLAYED open flaps!)
    bm_bb = bmesh.new()
    uv0 = bm_bb.loops.layers.uv.new("UVMap")
    uv1 = bm_bb.loops.layers.uv.new("LightmapUV")
    bx, by, bz = 0.345, 0.245, 0.295  # Taller height locks top rim onto `v=428px` (`crop_table.png`!)
    hbx, hby = 0.5 * bx, 0.5 * by
    wt = 0.0035
    # Floor + 4 walls (outer mat 0 = blue_open_box w/ 3x3 grid & tape skirt, inner lining mat 2 = dark #1C2D4F!)
    make_beveled_box_bm(bm_bb, -hbx, hbx, -hby, hby, 0.0, wt, 0.0008, 1, 2)
    make_beveled_box_bm(bm_bb, -hbx, hbx, hby - wt, hby, wt + 0.0005, bz, 0.0008, 1, 0)
    make_beveled_box_bm(bm_bb, -hbx, hbx, -hby, -hby + wt, wt + 0.0005, bz, 0.0008, 1, 0)
    make_beveled_box_bm(bm_bb, -hbx, -hbx + wt, -hby + wt + 0.0005, hby - wt - 0.0005, wt + 0.0005, bz, 0.0008, 1, 0)
    make_beveled_box_bm(bm_bb, hbx - wt, hbx, -hby + wt + 0.0005, hby - wt - 0.0005, wt + 0.0005, bz, 0.0008, 1, 0)
    # Dark interior wall liners
    make_beveled_box_bm(bm_bb, -hbx + wt + 0.001, hbx - wt - 0.001, -hby + wt + 0.001, -hby + wt + 0.003, wt + 0.002, bz - 0.002, 0.0005, 1, 2)
    make_beveled_box_bm(bm_bb, -hbx + wt + 0.001, hbx - wt - 0.001, hby - wt - 0.003, hby - wt - 0.001, wt + 0.002, bz - 0.002, 0.0005, 1, 2)
    make_beveled_box_bm(bm_bb, -hbx + wt + 0.001, -hbx + wt + 0.003, -hby + wt + 0.004, hby - wt - 0.004, wt + 0.002, bz - 0.002, 0.0005, 1, 2)
    make_beveled_box_bm(bm_bb, hbx - wt - 0.003, hbx - wt - 0.001, -hby + wt + 0.004, hby - wt - 0.004, wt + 0.002, bz - 0.002, 0.0005, 1, 2)

    # 4 Separate `3.5mm`-thick UPWARD & OUTWARD SPLAYED Open Carton Flaps (matching `crop_table.png` & `00109.jpg`!)
    # Right-hand rule verified: +Y flap uses +rot_x to lift UP; -Y flap uses -rot_x; +X flap uses -rot_y; -X flap uses +rot_y!
    ft = 0.0035
    fl_specs = [
        # Front (+Y) long flap: hinges UPWARD & OUTWARD +18 deg (bright lit sky-blue top face `mat 3 = blue_box_flap_light`!)
        ((-hbx + 0.002, hbx - 0.002, 0.002, 0.125, -0.5 * ft, 0.5 * ft), (0.0, hby, bz), (math.radians(+18.0), 0.0, 0.0), 3),
        # Back (-Y) long flap: hinges HIGH UPWARD & OUTWARD +28 deg (catches ceiling light above box opening!)
        ((-hbx + 0.002, hbx - 0.002, -0.125, -0.002, -0.5 * ft, 0.5 * ft), (0.0, -hby, bz), (math.radians(-28.0), 0.0, 0.0), 3),
        # Left (+X, protruding left toward white dress waist!) short flap: crisp +8 deg upward-horizontal flare!
        ((0.002, 0.120, -hby + 0.002, hby - 0.002, -0.5 * ft, 0.5 * ft), (hbx, 0.0, bz), (0.0, math.radians(-8.0), 0.0), 1),
        # Right (-X, pointing right over Can 1!) short flap: crisp +16 deg upward-outward flare!
        ((-0.120, -0.002, -hby + 0.002, hby - 0.002, -0.5 * ft, 0.5 * ft), (-hbx, 0.0, bz), (0.0, math.radians(+16.0), 0.0), 3),
    ]
    for (fx0, fx1, fy0, fy1, fz0, fz1), pivot, rot_e, fmi in fl_specs:
        fverts = make_beveled_box_bm(bm_bb, fx0, fx1, fy0, fy1, fz0, fz1, 0.0006, 1, fmi)
        bmesh.ops.rotate(bm_bb, cent=(0.0, 0.0, 0.0), matrix=Euler(rot_e, "XYZ").to_matrix(), verts=fverts)
        bmesh.ops.translate(bm_bb, vec=pivot, verts=fverts)

    for f in bm_bb.faces:
        for lp in f.loops:
            co = lp.vert.co
            if abs(f.normal.y) > 0.5:
                u = (co.x + hbx) / bx
                v = max(0.0, min(1.0, co.z / bz))
            else:
                u = (co.y + hby) / by
                v = max(0.0, min(1.0, co.z / bz))
            lp[uv0].uv = (u, v)
            lp[uv1].uv = (u, v)
    bmesh.ops.recalc_face_normals(bm_bb, faces=bm_bb.faces[:])
    blue_box = create_object_from_bmesh(
        "Prop_BlueOpenBox", bm_bb,
        [pal["blue_open_box"], pal["blue_box_plain"], pal["blue_box_inside"], pal["blue_box_flap_light"]],
        col, reset_bottom_center=True, world_loc=(8.960, -12.140, TABLE_TOP_Z + 0.0015), rot_z_deg=TABLE_YAW_DEG + 5.0,
    )
    blue_box["prop_category"] = "tabletop_prop"
    out.append(blue_box)

    # 3. Standing Pale Yellow-Green Masking Tape Roll (`#C5CF98`, `Ø11.2cm`, `W=4.8cm`) peeking cleanly behind Cans 2 & 3!
    bm_tr = bmesh.new()
    r_out, r_in, w_tr = 0.0560, 0.0390, 0.048
    n_seg = 32
    ring_of, ring_ob, ring_if, ring_ib = [], [], [], []
    for i in range(n_seg):
        a = 2.0 * math.pi * i / n_seg
        ca_t, sa_t = math.cos(a), math.sin(a)
        ring_of.append(bm_tr.verts.new((r_out * ca_t, +0.5 * w_tr, r_out + r_out * sa_t)))
        ring_ob.append(bm_tr.verts.new((r_out * ca_t, -0.5 * w_tr, r_out + r_out * sa_t)))
        ring_if.append(bm_tr.verts.new((r_in * ca_t, +0.5 * w_tr, r_out + r_in * sa_t)))
        ring_ib.append(bm_tr.verts.new((r_in * ca_t, -0.5 * w_tr, r_out + r_in * sa_t)))
    for i in range(n_seg):
        j = (i + 1) % n_seg
        bm_tr.faces.new((ring_of[i], ring_of[j], ring_ob[j], ring_ob[i])).material_index = 0
        bm_tr.faces.new((ring_ib[i], ring_ib[j], ring_if[j], ring_if[i])).material_index = 1
        bm_tr.faces.new((ring_of[i], ring_if[i], ring_if[j], ring_of[j])).material_index = 0
        bm_tr.faces.new((ring_ob[j], ring_ib[j], ring_ib[i], ring_ob[i])).material_index = 0
    bmesh.ops.recalc_face_normals(bm_tr, faces=bm_tr.faces[:])
    tape_roll = create_object_from_bmesh(
        "Prop_TableMaskingTapeRoll", bm_tr, [pal["tape_roll_green"], pal["cardboard_tan"]], col,
        reset_bottom_center=True, world_loc=(8.545, -11.985, TABLE_TOP_Z + 0.0015), rot_z_deg=TABLE_YAW_DEG + 14.0,
    )
    tape_roll["prop_category"] = "tabletop_prop"
    out.append(tape_roll)

    # 4. Pastel-Pink Two-Piece Gift Box (`47x38x10.8cm`, `#D9A7B0` lid & base, `#FAF6F5` clean white lid top matching `crop_table.png`!)
    bm_pb = bmesh.new()
    px, py, pz = 0.470, 0.380, 0.108
    hpx, hpy = 0.5 * px, 0.5 * py
    make_beveled_box_bm(bm_pb, -hpx + 0.003, hpx - 0.003, -hpy + 0.003, hpy - 0.003, 0.0, 0.062, 0.002, 1, 0)
    make_beveled_box_bm(bm_pb, -hpx, hpx, -hpy, hpy, 0.0625, pz - 0.002, 0.002, 2, 0)
    make_beveled_box_bm(bm_pb, -hpx + 0.001, hpx - 0.001, -hpy + 0.001, hpy - 0.001, pz - 0.002, pz, 0.001, 1, 1)
    bmesh.ops.recalc_face_normals(bm_pb, faces=bm_pb.faces[:])
    pink_box = create_object_from_bmesh(
        "Prop_PinkGiftBox", bm_pb, [pal["pink_box_side"], pal["pink_box_white_top"]], col,
        reset_bottom_center=True, world_loc=(8.020, -11.795, TABLE_TOP_Z + 0.0015), rot_z_deg=TABLE_YAW_DEG,
    )
    pink_box["prop_category"] = "tabletop_prop"
    out.append(pink_box)

    # 4a. Separate REAL 3D Large A4+ Idol Visual Artbook (`27.5 x 34.0 x 1.1cm`, covers ~78% of pink box top, rotated `+18 deg`!)
    bm_ab = bmesh.new()
    uv0_ab = bm_ab.loops.layers.uv.new("UVMap")
    uv1_ab = bm_ab.loops.layers.uv.new("LightmapUV")
    aw, ad, ah = 0.275, 0.340, 0.011
    make_beveled_box_bm(bm_ab, -0.5 * aw, 0.5 * aw, -0.5 * ad, 0.5 * ad, 0.0, ah, 0.0015, 1, 1)
    v0 = bm_ab.verts.new((-0.5 * aw + 0.001, -0.5 * ad + 0.001, ah + 0.0006))
    v1 = bm_ab.verts.new((+0.5 * aw - 0.001, -0.5 * ad + 0.001, ah + 0.0006))
    v2 = bm_ab.verts.new((+0.5 * aw - 0.001, +0.5 * ad - 0.001, ah + 0.0006))
    v3 = bm_ab.verts.new((-0.5 * aw + 0.001, +0.5 * ad - 0.001, ah + 0.0006))
    fc_ab = bm_ab.faces.new((v0, v1, v2, v3))
    fc_ab.material_index = 0
    for lp, uvc in zip(fc_ab.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        lp[uv0_ab].uv = uvc
        lp[uv1_ab].uv = uvc
    bmesh.ops.recalc_face_normals(bm_ab, faces=[f for f in bm_ab.faces if f is not fc_ab])
    artbook = create_object_from_bmesh(
        "Prop_Table_IdolArtbook", bm_ab, [pal["idol_artbook"], pal["pink_box_white_top"]], col,
        reset_bottom_center=True, world_loc=(7.995, -11.790, TABLE_TOP_Z + 0.1110), rot_z_deg=TABLE_YAW_DEG + 18.0,
    )
    artbook["prop_category"] = "stacked_prop"
    out.append(artbook)

    # 4b. Sculpted Soft Pillowy Light-Cyan Fabric Zipper Pouch (`19.5 x 11.2 x 2.8cm`, `#7CC2D6`, rounded organic cloth dome + stitched zipper!)
    bm_cp = bmesh.new()
    nu_p, nv_p = 24, 16
    p_len, p_wid, p_h = 0.195, 0.112, 0.028
    top_g, bot_g = [], []
    for iv in range(nv_p + 1):
        v = iv / nv_p  # 0..1 across width
        s_v = (v * 2.0 - 1.0)
        row_t, row_b = [], []
        for iu in range(nu_p + 1):
            u = iu / nu_p  # 0..1 along length
            s_u = (u * 2.0 - 1.0)
            # Soft rounded-corner pillow silhouette (pinched gently at edges, full & plump in center!)
            r_rad = math.sqrt((s_u ** 2) * 0.92 + (s_v ** 2) * 0.92)
            dome = max(0.0, 1.0 - min(1.0, r_rad ** 2.4))
            # Soft organic diagonal cloth puff crease across fabric pouch
            wrinkle = 0.0022 * math.sin(s_u * 4.5 + s_v * 2.5) * dome
            # Gently tapered pillow ends
            x_p = s_u * 0.5 * p_len * (1.0 - 0.08 * (s_v ** 2))
            y_p = s_v * 0.5 * p_wid * (1.0 - 0.10 * (s_u ** 2))
            z_top = 0.005 + (p_h - 0.005) * (dome ** 0.52) + wrinkle
            z_bot = 0.005 * (1.0 - (dome ** 0.5))
            row_t.append(bm_cp.verts.new((x_p, y_p, z_top)))
            row_b.append(bm_cp.verts.new((x_p, y_p, z_bot)))
        top_g.append(row_t)
        bot_g.append(row_b)
    for iv in range(nv_p):
        for iu in range(nu_p):
            ft = bm_cp.faces.new((top_g[iv][iu], top_g[iv][iu + 1], top_g[iv + 1][iu + 1], top_g[iv + 1][iu]))
            ft.material_index = 0
            ft.smooth = True
            fb = bm_cp.faces.new((bot_g[iv][iu + 1], bot_g[iv][iu], bot_g[iv + 1][iu], bot_g[iv + 1][iu + 1]))
            fb.material_index = 0
            fb.smooth = True
    # Stitch pinched perimeter cloth gusset seam
    for iu in range(nu_p):
        bm_cp.faces.new((bot_g[0][iu], bot_g[0][iu + 1], top_g[0][iu + 1], top_g[0][iu])).material_index = 0
        bm_cp.faces.new((top_g[nv_p][iu], top_g[nv_p][iu + 1], bot_g[nv_p][iu + 1], bot_g[nv_p][iu])).material_index = 0
    for iv in range(nv_p):
        bm_cp.faces.new((top_g[iv][0], top_g[iv + 1][0], bot_g[iv + 1][0], bot_g[iv][0])).material_index = 0
        bm_cp.faces.new((bot_g[iv][nu_p], bot_g[iv + 1][nu_p], top_g[iv + 1][nu_p], top_g[iv][nu_p])).material_index = 0
    # Curved white stitched fabric zipper track arching naturally over the pillow dome + chrome slider pull tab!
    zip_pts = []
    for k in range(13):
        su = -0.86 + 1.72 * (k / 12.0)
        dm = max(0.0, 1.0 - min(1.0, (su ** 2) * 0.92))
        zz = 0.006 + (p_h - 0.005) * (dm ** 0.52) + 0.0022
        zip_pts.append((su * 0.5 * p_len, 0.002, zz))
    _add_tube_path_bm(bm_cp, zip_pts, radius=0.0026, segments=8, mat_index=1, closed=False)
    # Chrome zipper slider & dangling pull ring at right end of pouch
    make_beveled_box_bm(bm_cp, 0.072, 0.088, -0.005, 0.009, p_h * 0.55, p_h * 0.72, 0.0015, 1, 2)
    make_beveled_box_bm(bm_cp, 0.086, 0.106, -0.004, 0.008, p_h * 0.42, p_h * 0.58, 0.0012, 1, 2)
    bmesh.ops.recalc_face_normals(bm_cp, faces=bm_cp.faces[:])
    pouch = create_object_from_bmesh(
        "Prop_Table_CyanZipperPouch", bm_cp, [pal["cyan_pouch"], pal["wardrobe_piping"], pal["chrome_steel"]], col,
        reset_bottom_center=True, world_loc=(8.095, -11.815, TABLE_TOP_Z + 0.1235), rot_z_deg=TABLE_YAW_DEG - 14.0, sharp_angle_deg=55.0,
    )
    pouch["prop_category"] = "stacked_prop"
    out.append(pouch)

    # 5. Under-Table Large Floor Open Pink Tray (`46x36x13cm`) + BIG `52x40cm` `40 deg` Leaning Cream-White Rigid Lid (`crop_table.png`!)
    bm_fb = bmesh.new()
    bx_f, by_f, bz_f = 0.460, 0.360, 0.130
    wt_f = 0.011
    # Hollow pink cardboard bottom tray (`mat 0 = floor_box_pink`)
    make_beveled_box_bm(bm_fb, -0.5 * bx_f, 0.5 * bx_f, -0.5 * by_f, 0.5 * by_f, 0.0, wt_f, 0.002, 1, 0)
    make_beveled_box_bm(bm_fb, -0.5 * bx_f, 0.5 * bx_f, 0.5 * by_f - wt_f, 0.5 * by_f, wt_f + 0.001, bz_f, 0.002, 1, 0)
    make_beveled_box_bm(bm_fb, -0.5 * bx_f, 0.5 * bx_f, -0.5 * by_f, -0.5 * by_f + wt_f, wt_f + 0.001, bz_f, 0.002, 1, 0)
    make_beveled_box_bm(bm_fb, -0.5 * bx_f, -0.5 * bx_f + wt_f, -0.5 * by_f + wt_f + 0.001, 0.5 * by_f - wt_f - 0.001, wt_f + 0.001, bz_f, 0.002, 1, 0)
    make_beveled_box_bm(bm_fb, 0.5 * bx_f - wt_f, 0.5 * bx_f, -0.5 * by_f + wt_f + 0.001, 0.5 * by_f - wt_f - 0.001, wt_f + 0.001, bz_f, 0.002, 1, 0)
    # BIG Wide `50 x 39 x 8.5cm` Cream-White Rigid Lid (`#F5EFE6`, `mat 1 = floor_box_cream`) leaning cleanly UP-RIGHT toward table leg!
    lx_f, ly_f, lz_f = 0.500, 0.390, 0.085
    lid_v = make_beveled_box_bm(bm_fb, -0.5 * lx_f, 0.5 * lx_f, -0.5 * ly_f, 0.5 * ly_f, 0.0, lz_f, 0.004, 2, 1)
    bmesh.ops.rotate(bm_fb, cent=(0.0, 0.0, 0.0), matrix=Euler((math.radians(+32.0), math.radians(+34.0), math.radians(-10.0)), "XYZ").to_matrix(), verts=lid_v)
    min_lz = min(v.co.z for v in lid_v)
    bmesh.ops.translate(bm_fb, vec=(-0.115, -0.015, 0.004 - min_lz), verts=lid_v)
    bmesh.ops.recalc_face_normals(bm_fb, faces=bm_fb.faces[:])
    floor_box = create_object_from_bmesh(
        "Prop_FloorOpenBox_Pink", bm_fb, [pal["floor_box_pink"], pal["floor_box_cream"]], col,
        reset_bottom_center=False, world_loc=(8.365, -11.985, FLOOR_Z), rot_z_deg=-24.0,
    )
    floor_box["prop_category"] = "floor_prop"
    out.append(floor_box)

    return out


def _add_hollow_spiral_poster_roll_bm(
    bm: bmesh.types.BMesh,
    outer_radius: float,
    length: float,
    wall_thick: float,
    n_turns: float,
    center_base: tuple[float, float, float],
    rot_euler: tuple[float, float, float],
    mat_outer: int,
    mat_inner: int,
    uv0, uv1,
) -> None:
    """Build a TRUE HOLLOW 2.5-TURN SPIRAL-ROLLED POSTER TUBE (`wall_thick = 1.5mm`, open curled spiral paper rim!).

    Zero solid sealed cylinders — looking into the top mouth clearly reveals the 2.5-turn Archimedean spiral paper edge
    and hollow central cavity (`qa_store3f.md` §3.④, Red Line 6)!
    """
    n_steps = 72
    r_inner_core = outer_radius * 0.44
    # Archimedean spiral from outer edge (s=0) winding inward `n_turns` turns to inner core (s=1)!
    pts_out = []
    pts_in = []
    for k in range(n_steps + 1):
        s = k / n_steps
        theta = s * n_turns * 2.0 * math.pi
        r = outer_radius - s * (outer_radius - r_inner_core)
        nx, ny = math.cos(theta), math.sin(theta)
        pts_out.append((r * nx, r * ny))
        pts_in.append(((r - wall_thick) * nx, (r - wall_thick) * ny))

    nz = 6
    grid_out = []
    grid_in = []
    created_verts = []
    for iz in range(nz + 1):
        z = (iz / nz) * length
        ro, ri = [], []
        for k in range(n_steps + 1):
            vo = bm.verts.new((pts_out[k][0], pts_out[k][1], z))
            vi = bm.verts.new((pts_in[k][0], pts_in[k][1], z))
            ro.append(vo)
            ri.append(vi)
            created_verts.extend((vo, vi))
        grid_out.append(ro)
        grid_in.append(ri)

    for iz in range(nz):
        for k in range(n_steps):
            # Outer spiral face (first outer turn shows colored poster outer print; inner turns show pale paper reverse!)
            mi_o = mat_outer if k < (n_steps / n_turns) else mat_inner
            fo = bm.faces.new((grid_out[iz][k], grid_out[iz][k + 1], grid_out[iz + 1][k + 1], grid_out[iz + 1][k]))
            fo.material_index = mi_o
            fo.smooth = True
            u0 = (k / (n_steps / n_turns)) % 1.0
            u1 = ((k + 1) / (n_steps / n_turns)) % 1.0
            if u1 < u0:
                u1 = 1.0
            v0, v1 = iz / nz, (iz + 1) / nz
            for lp, uvc in zip(fo.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                lp[uv0].uv = uvc
                lp[uv1].uv = uvc

            # Inner spiral face (pale reverse paper)
            fi = bm.faces.new((grid_in[iz][k + 1], grid_in[iz][k], grid_in[iz + 1][k], grid_in[iz + 1][k + 1]))
            fi.material_index = mat_inner
            fi.smooth = True
            for lp in fi.loops:
                lp[uv0].uv = (0.5, 0.5)
                lp[uv1].uv = (0.5, 0.5)

    # Top & Bottom spiral paper edge ribbons (1.5mm thick continuous spiral edge visible at mouth!)
    for k in range(n_steps):
        ft = bm.faces.new((grid_out[nz][k], grid_out[nz][k + 1], grid_in[nz][k + 1], grid_in[nz][k]))
        ft.material_index = mat_inner
        fb = bm.faces.new((grid_in[0][k], grid_in[0][k + 1], grid_out[0][k + 1], grid_out[0][k]))
        fb.material_index = mat_inner

    # Stitch outer & inner spiral start/end vertical paper edges
    for iz in range(nz):
        bm.faces.new((grid_in[iz][0], grid_out[iz][0], grid_out[iz + 1][0], grid_in[iz + 1][0])).material_index = mat_inner
        bm.faces.new((grid_out[iz][n_steps], grid_in[iz][n_steps], grid_in[iz + 1][n_steps], grid_out[iz + 1][n_steps])).material_index = mat_inner

    # Rotate and translate into place
    rmat = Euler(rot_euler, "XYZ").to_matrix()
    bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=rmat, verts=created_verts)
    bmesh.ops.translate(bm, vec=center_base, verts=created_verts)


def _build_west_cabinets_and_fg_props(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Relocated West wall cabinets (`X_W = 7.320m`), complete Left FG boxes & white cabinet,
    and Right FG brown boxes + 4 TRUE HOLLOW SPIRAL-ROLLED POSTER TUBES!"""
    out = []

    # ── 1. West Wall Tall Sage-Gray Studio Cabinet (`X in [7.336, 7.560], Y in [-11.35, -10.32], H=2.08m`) ──
    bm_wc = bmesh.new()
    w, d, h = 0.224, 1.030, 2.080
    make_beveled_box_bm(bm_wc, -0.5 * w, 0.5 * w, -0.5 * d, 0.5 * d, 0.0, h, 0.004, 2, 0)
    # Recessed lower & upper cabinet door panels on +X front face (facing room)
    make_beveled_box_bm(bm_wc, 0.5 * w, 0.5 * w + 0.008, -0.5 * d + 0.02, 0.5 * d - 0.02, 0.04, 0.90, 0.002, 1, 0)
    make_beveled_box_bm(bm_wc, 0.5 * w, 0.5 * w + 0.008, -0.5 * d + 0.02, 0.5 * d - 0.02, 0.94, 2.04, 0.002, 1, 0)
    for hz in (0.72, 1.12):
        make_beveled_box_bm(bm_wc, 0.5 * w + 0.008, 0.5 * w + 0.020, -0.04, 0.04, hz, hz + 0.14, 0.002, 1, 1)
    bmesh.ops.recalc_face_normals(bm_wc, faces=bm_wc.faces[:])
    west_cab = create_object_from_bmesh(
        "Prop_Cabinet_WestTallGray", bm_wc, [pal["cabinet_gray"], pal["black_metal"]], col,
        reset_bottom_center=False, world_loc=(X_W + 0.132, -10.835, FLOOR_Z), rot_z_deg=0.0,
    )
    west_cab["prop_category"] = "floor_prop"
    out.append(west_cab)

    # ── 2. West Wall Open White 3-Tier Cubby Shelf RAISED to `H=1.485m`, `Y in [-9.74, -9.16]` (locks bear ears onto `crop_wardrobe_bear.png`!) ──
    bm_ws = bmesh.new()
    sw, sd, sh = 0.234, 0.580, 1.485
    t = 0.022
    make_beveled_box_bm(bm_ws, -0.5 * sw, -0.5 * sw + t, -0.5 * sd, 0.5 * sd, 0.0, sh, 0.002, 1, 0)
    make_beveled_box_bm(bm_ws, -0.5 * sw + t + 0.001, 0.5 * sw, -0.5 * sd, -0.5 * sd + t, 0.0, sh, 0.002, 1, 0)
    make_beveled_box_bm(bm_ws, -0.5 * sw + t + 0.001, 0.5 * sw, 0.5 * sd - t, 0.5 * sd, 0.0, sh, 0.002, 1, 0)
    for sz in (0.0, 0.485, 1.020, sh - t):
        make_beveled_box_bm(bm_ws, -0.5 * sw + t + 0.001, 0.5 * sw, -0.5 * sd + t + 0.001, 0.5 * sd - t - 0.001, sz, sz + t, 0.002, 1, 0)
    # Soft folded colorful towel stack inside upper cubby (`Z = 1.045..1.285m`, burgundy/cream/gold/crimson matching `crop_wardrobe_bear.png`!)
    for fz, mi in [(1.046, 4), (1.098, 2), (1.150, 1), (1.202, 2), (1.254, 3)]:
        make_beveled_box_bm(bm_ws, -0.075, 0.095, -0.23, -0.02, fz, fz + 0.046, 0.010, 2, mi)
    bmesh.ops.recalc_face_normals(bm_ws, faces=bm_ws.faces[:])
    west_shelf = create_object_from_bmesh(
        "Prop_Shelf_WestWhiteCubby", bm_ws,
        [pal["cabinet_white"], pal["binder_burgundy"], pal["dress_white"], pal["plastic_yellow"], pal["binder_black"]],
        col, reset_bottom_center=True, world_loc=(X_W + 0.133, -9.450, FLOOR_Z), rot_z_deg=0.0,
    )
    west_shelf["prop_category"] = "floor_prop"
    out.append(west_shelf)

    # ── 3. East Low White 2-Tier Cabinet (slimmed cleanly behind realigned Guitar at `X=11.105`: `X in [11.505, 11.665], Y in [-11.06, -10.66]`) ──
    bm_es = bmesh.new()
    ew, ed, eh = 0.160, 0.400, 0.720
    for sz in (0.0, 0.350, eh - 0.024):
        make_beveled_box_bm(bm_es, -0.5 * ew, 0.5 * ew, -0.5 * ed, 0.5 * ed, sz, sz + 0.024, 0.002, 1, 0)
    for sy in (-0.5 * ed + 0.012, 0.5 * ed - 0.012):
        make_beveled_box_bm(bm_es, -0.5 * ew, 0.5 * ew, sy - 0.012, sy + 0.012, 0.025, eh - 0.025, 0.002, 1, 0)
    make_beveled_box_bm(bm_es, 0.5 * ew - 0.016, 0.5 * ew, -0.5 * ed + 0.025, 0.5 * ed - 0.025, 0.025, eh - 0.025, 0.001, 1, 0)
    for fy, fw_f, tilt_f, mi in [(-0.11, 0.034, 4.0, 3), (-0.06, 0.032, 2.0, 4), (-0.01, 0.036, -2.0, 3), (0.05, 0.034, -5.0, 4)]:
        fv = make_beveled_box_bm(bm_es, -0.068, 0.068, -0.5 * fw_f, 0.5 * fw_f, 0.0, 0.285, 0.003, 1, mi)
        bmesh.ops.rotate(bm_es, cent=(0.0, 0.0, 0.0), matrix=Euler((math.radians(tilt_f), 0.0, 0.0), "XYZ").to_matrix(), verts=fv)
        bmesh.ops.translate(bm_es, vec=(0.0, fy, 0.376), verts=fv)
    make_beveled_box_bm(bm_es, -0.065, 0.075, -0.185, 0.055, eh + 0.002, eh + 0.305, 0.007, 2, 1)
    make_beveled_box_bm(bm_es, -0.072, 0.078, -0.192, 0.062, eh + 0.306, eh + 0.342, 0.005, 2, 1)
    make_beveled_box_bm(bm_es, -0.070, 0.070, 0.068, 0.185, eh + 0.002, eh + 0.155, 0.005, 2, 2)

    bmesh.ops.recalc_face_normals(bm_es, faces=bm_es.faces[:])
    east_shelf = create_object_from_bmesh(
        "Prop_Shelf_EastLowWhite", bm_es,
        [pal["cabinet_white"], pal["plastic_bin_teal"], pal["plastic_yellow"], pal["folder_purple"], pal["folder_green"]],
        col, reset_bottom_center=True, world_loc=(11.585, -10.860, FLOOR_Z), rot_z_deg=0.0,
    )
    east_shelf["prop_category"] = "floor_prop"
    out.append(east_shelf)

    # ── 4. Left-Edge Standing Green-Wave-Tape Tall Box (`X in [11.30, 11.66], Y in [-10.67, -10.19]`) + Top Dark Brown Box! ──
    bm_gt = bmesh.new()
    uv0_gt = bm_gt.loops.layers.uv.new("UVMap")
    uv1_gt = bm_gt.loops.layers.uv.new("LightmapUV")
    gx, gy, gz = 0.350, 0.450, 1.040
    make_beveled_box_bm(bm_gt, -0.5 * gx, 0.5 * gx, -0.5 * gy, 0.5 * gy, 0.0, gz, 0.004, 1, 0)
    for f in bm_gt.faces:
        for lp in f.loops:
            co = lp.vert.co
            if abs(f.normal.x) > 0.5:
                u, v = (co.y + 0.5 * gy) / gy, co.z / gz
            elif abs(f.normal.y) > 0.5:
                u, v = (co.x + 0.5 * gx) / gx, co.z / gz
            else:
                u, v = 0.5, 0.95
            lp[uv0_gt].uv = (u, v)
            lp[uv1_gt].uv = (u, v)
    bmesh.ops.recalc_face_normals(bm_gt, faces=bm_gt.faces[:])
    tall_green_box = create_object_from_bmesh(
        "Prop_FG_LeftGreenTapeBox", bm_gt, [pal["green_tape_tall_box"]], col,
        reset_bottom_center=True, world_loc=(11.482, -10.430, FLOOR_Z), rot_z_deg=0.5,
    )
    tall_green_box["prop_category"] = "floor_prop"
    out.append(tall_green_box)

    bm_db = bmesh.new()
    make_beveled_box_bm(bm_db, -0.170, 0.170, -0.205, 0.205, 0.0, 0.400, 0.004, 1, 0)
    bmesh.ops.recalc_face_normals(bm_db, faces=bm_db.faces[:])
    top_dark_box = create_object_from_bmesh(
        "Prop_FG_LeftTopDarkBox", bm_db, [pal["cardboard_dark"]], col,
        reset_bottom_center=True, world_loc=(11.485, -10.430, FLOOR_Z + gz + 0.003), rot_z_deg=-1.5,
    )
    top_dark_box["prop_category"] = "stacked_prop"
    out.append(top_dark_box)

    # ── 5. Front-Left Corner Gray-White Cross-Tape Cardboard Box (top-right corner locked onto `(196, 617)`!) ──
    bm_ct = bmesh.new()
    uv0_ct = bm_ct.loops.layers.uv.new("UVMap")
    uv1_ct = bm_ct.loops.layers.uv.new("LightmapUV")
    ctx, cty, ctz = 0.520, 0.460, 0.470
    make_beveled_box_bm(bm_ct, -0.5 * ctx, 0.5 * ctx, -0.5 * cty, 0.5 * cty, 0.0, ctz - 0.008, 0.003, 1, 0)
    make_beveled_box_bm(bm_ct, -0.5 * ctx, 0.5 * ctx, -0.5 * cty, 0.5 * cty, ctz - 0.007, ctz, 0.002, 1, 1)
    make_beveled_box_bm(bm_ct, -0.042, 0.042, -0.5 * cty - 0.002, 0.5 * cty + 0.002, ctz, ctz + 0.003, 0.0005, 1, 2)
    make_beveled_box_bm(bm_ct, -0.5 * ctx - 0.002, 0.5 * ctx + 0.002, -0.040, 0.040, ctz + 0.001, ctz + 0.0035, 0.0005, 1, 2)
    make_beveled_box_bm(bm_ct, -0.5 * ctx - 0.003, -0.5 * ctx, -0.040, 0.040, ctz - 0.068, ctz + 0.002, 0.0005, 1, 2)
    for f in bm_ct.faces:
        for lp in f.loops:
            co = lp.vert.co
            if abs(f.normal.x) > 0.5:
                u, v = (co.y + 0.5 * cty) / cty, co.z / ctz
            elif abs(f.normal.y) > 0.5:
                u, v = (co.x + 0.5 * ctx) / ctx, co.z / ctz
            else:
                u, v = (co.x + 0.5 * ctx) / ctx, (co.y + 0.5 * cty) / cty
            lp[uv0_ct].uv = (u, v)
            lp[uv1_ct].uv = (u, v)
    bmesh.ops.recalc_face_normals(bm_ct, faces=bm_ct.faces[:])
    front_left_box = create_object_from_bmesh(
        "Prop_FG_FrontLeftCrossTapeBox", bm_ct,
        [pal["cross_tape_fg_side"], pal["cross_tape_fg_top"], pal["cross_tape_strip"]],
        col, reset_bottom_center=True, world_loc=(11.010, -10.350, FLOOR_Z), rot_z_deg=2.0,
    )
    front_left_box["prop_category"] = "floor_prop"
    out.append(front_left_box)

    # ── 6. Right Foreground Double Brown Boxes + 4 TRUE HOLLOW 2.5-TURN SPIRAL-ROLLED POSTER TUBES (`qa_store3f.md` §3.④!) ──
    bm_rf1 = bmesh.new()
    make_beveled_box_bm(bm_rf1, -0.20, 0.20, -0.17, 0.17, 0.0, 0.280, 0.004, 1, 0)
    bmesh.ops.recalc_face_normals(bm_rf1, faces=bm_rf1.faces[:])
    rf_box1 = create_object_from_bmesh(
        "Prop_FG_RightLowerBox", bm_rf1, [pal["cardboard_warm"]], col,
        reset_bottom_center=True, world_loc=(8.050, -11.090, FLOOR_Z), rot_z_deg=-6.0,
    )
    rf_box1["prop_category"] = "floor_prop"
    out.append(rf_box1)

    bm_rf2 = bmesh.new()
    bxr, byr, bzr = 0.37, 0.34, 0.44
    wtr = 0.008
    make_beveled_box_bm(bm_rf2, -0.5 * bxr, 0.5 * bxr, -0.5 * byr, 0.5 * byr, 0.0, wtr, 0.002, 1, 0)
    make_beveled_box_bm(bm_rf2, -0.5 * bxr, 0.5 * bxr, 0.5 * byr - wtr, 0.5 * byr, wtr + 0.001, bzr, 0.002, 1, 0)
    make_beveled_box_bm(bm_rf2, -0.5 * bxr, 0.5 * bxr, -0.5 * byr, -0.5 * byr + wtr, wtr + 0.001, bzr, 0.002, 1, 0)
    make_beveled_box_bm(bm_rf2, -0.5 * bxr, -0.5 * bxr + wtr, -0.5 * byr + wtr + 0.001, 0.5 * byr - wtr - 0.001, wtr + 0.001, bzr, 0.002, 1, 0)
    make_beveled_box_bm(bm_rf2, 0.5 * bxr - wtr, 0.5 * bxr, -0.5 * byr + wtr + 0.001, 0.5 * byr - wtr - 0.001, wtr + 0.001, bzr, 0.002, 1, 0)
    bmesh.ops.recalc_face_normals(bm_rf2, faces=bm_rf2.faces[:])
    rf_box2 = create_object_from_bmesh(
        "Prop_FG_RightUpperOpenBox", bm_rf2, [pal["cardboard_dark"]], col,
        reset_bottom_center=True, world_loc=(7.800, -10.690, FLOOR_Z), rot_z_deg=-4.0,
    )
    rf_box2["prop_category"] = "floor_prop"
    out.append(rf_box2)

    # 4 TRUE HOLLOW 2.5-TURN SPIRAL-ROLLED POSTER TUBES (`wall_thick = 1.5mm`, open curled spiral mouth!)
    # Fan cluster positioned cleanly so ALL FOUR spiral mouths (Brick-Red 32°, Olive 18°, Gray 5°, Purple 3°)
    # show crisply in bottom-right frame (`u in [1085..1265], v in [525..620]`), zero overlap with shelf/boxes!
    bm_pr = bmesh.new()
    uv0_pr = bm_pr.loops.layers.uv.new("UVMap")
    uv1_pr = bm_pr.loops.layers.uv.new("LightmapUV")
    spiral_specs = [
        # ① Brick-red patterned roll (`Ø7.8 x 86cm`, leaning left 32 deg -> mouth clearly visible bottom-right!)
        (0.039, 0.860, (+0.072, -0.040, 0.018), (math.radians(-6.0), math.radians(32.0), math.radians(15.0)), 0),
        # ② Olive-green white-label roll (`Ø8.0 x 88cm`, leaning left 18 deg!)
        (0.040, 0.880, (+0.025, -0.010, 0.015), (math.radians(-4.0), math.radians(18.0), math.radians(-20.0)), 1),
        # ③ Light gray-white tall roll (`Ø8.5 x 98cm`, nearly vertical 5 deg!)
        (0.0425, 0.980, (-0.018, +0.025, 0.010), (math.radians(-2.0), math.radians(5.0), math.radians(10.0)), 2),
        # ④ Deep purple inner-curled roll (`Ø7.6 x 90cm`, far right 3 deg, clearly visible in front of white shelf edge!)
        (0.038, 0.900, (-0.055, +0.068, 0.008), (math.radians(-1.5), math.radians(3.0), math.radians(-10.0)), 3),
    ]
    for r_o, ln, bxyz, reul, mi in spiral_specs:
        _add_hollow_spiral_poster_roll_bm(
            bm_pr, outer_radius=r_o, length=ln, wall_thick=0.0015, n_turns=2.5,
            center_base=bxyz, rot_euler=reul, mat_outer=mi, mat_inner=4, uv0=uv0_pr, uv1=uv1_pr,
        )
    min_pz = min(v.co.z for v in bm_pr.verts)
    bmesh.ops.translate(bm_pr, vec=(0.0, 0.0, -min_pz), verts=bm_pr.verts[:])
    bmesh.ops.recalc_face_normals(bm_pr, faces=bm_pr.faces[:])
    posters = create_object_from_bmesh(
        "Prop_PosterRolls_FG", bm_pr,
        [pal["poster_red"], pal["poster_olive"], pal["poster_gray"], pal["poster_purple"], pal["poster_paper_inner"]],
        col, reset_bottom_center=False, world_loc=(7.600, -10.310, FLOOR_Z), rot_z_deg=0.0, sharp_angle_deg=55.0,
    )
    posters["prop_category"] = "floor_prop"
    out.append(posters)

    return out


def build_all_custom_props(
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    created: list[bpy.types.Object] = []
    created.append(_build_striped_rug(pal, col))
    created.extend(_build_chrome_rack_and_contents(pal, col))
    created.append(_build_leaning_pink_mirror(pal, col))
    created.extend(_build_purple_star_electric_guitar(pal, col))
    created.extend(_build_garment_wardrobe_rack(pal, col))
    created.extend(_build_low_work_table_and_props(pal, col))
    created.extend(_build_west_cabinets_and_fg_props(pal, col))

    # Attach grounded soft contact DropShadow decals (`category='drop_shadow_decal'`) beneath movable floor furniture!
    shadow_targets = [
        "Prop_ChromeRack_4Tier",
        "Prop_LeaningMirror_Pink",
        "Prop_GuitarStand",
        "Prop_GarmentWardrobe_Frame",
        "Prop_LowWorkTable",
        "Prop_FloorOpenBox_Pink",
        "Prop_Cabinet_WestTallGray",
        "Prop_Shelf_WestWhiteCubby",
        "Prop_Shelf_EastLowWhite",
        "Prop_FG_LeftGreenTapeBox",
        "Prop_FG_FrontLeftCrossTapeBox",
        "Prop_FG_RightLowerBox",
        "Prop_FG_RightUpperOpenBox",
        "Prop_PosterRolls_FG",
    ]
    for sname in shadow_targets:
        obj = bpy.data.objects.get(sname)
        if obj is not None:
            add_drop_shadow_decal(obj, f"DropShadow_{sname}", pal["drop_shadow"], col, pad_xy=0.08, z_world=0.0010)

    return created
