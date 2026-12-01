"""1F Storefronts (Pet Shop with thin 19.5cm canopy, asymmetric 3-bay fine frame, crystal-clear glass,
warm 3400K interior, serif decals, +35 deg deep coffee-brown arched lightbox; desaturated Cleaning Shop
with 4.5cm aluminum bezel; Corner Lotto), West Alley Shops (Kutsuya, Bookshop, 283 1F Entrance, ¥130 Vending),
and 5F Teal Curtain-Wall `Sneakers` Tower (with zero West-alley white box dead wall!).
"""

from __future__ import annotations

import math
import random
import bmesh
import bpy
from mathutils import Euler, Vector

from .coords import C
from .mesh_utils import (
    add_box,
    add_box_bm,
    add_cyl,
    add_cyl_bm,
    add_uv_quad,
    create_mesh_object,
)


def _add_sign_panel(
    name: str,
    face_dir: str,
    coord_const: float,
    u_range: tuple[float, float],
    v_range: tuple[float, float],
    thickness: float,
    front_mat: bpy.types.Material,
    frame_mat: bpy.types.Material,
    col: bpy.types.Collection,
    bezel_w: float = 0.0,
    bezel_proj: float = 0.012,
) -> None:
    """Build a solid rectangular lightbox/signboard + exact 0..1 UV front face (+ optional raised aluminum bezel)."""
    u0, u1 = min(u_range), max(u_range)
    v0, v1 = min(v_range), max(v_range)
    if face_dir == "+Y":
        add_box(f"{name}_Box", (u0, coord_const - thickness, v0), (u1, coord_const - 0.002, v1), frame_mat, col, bevel_r=0.006)
        iu0, iu1 = u0 + bezel_w, u1 - bezel_w
        iv0, iv1 = v0 + bezel_w, v1 - bezel_w
        add_uv_quad(
            f"{name}_Face",
            [(iu1, coord_const, iv0), (iu0, coord_const, iv0), (iu0, coord_const, iv1), (iu1, coord_const, iv1)],
            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
            front_mat,
            col,
        )
        if bezel_w > 0.002:
            bm_bz = bmesh.new()
            ya, yb = coord_const - 0.004, coord_const + bezel_proj
            add_box_bm(bm_bz, (u0, ya, v0), (u1, yb, iv0), bevel_r=0.003, mat_index=0)
            add_box_bm(bm_bz, (u0, ya, iv1), (u1, yb, v1), bevel_r=0.003, mat_index=0)
            add_box_bm(bm_bz, (u0, ya, iv0), (iu0, yb, iv1), bevel_r=0.003, mat_index=0)
            add_box_bm(bm_bz, (iu1, ya, iv0), (u1, yb, iv1), bevel_r=0.003, mat_index=0)
            create_mesh_object(f"{name}_Bezel", bm_bz, [frame_mat], col)
    elif face_dir == "-X":
        add_box(f"{name}_Box", (coord_const + 0.002, u0, v0), (coord_const + thickness, u1, v1), frame_mat, col, bevel_r=0.006)
        add_uv_quad(
            f"{name}_Face",
            [(coord_const, u1, v0), (coord_const, u0, v0), (coord_const, u0, v1), (coord_const, u1, v1)],
            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
            front_mat,
            col,
        )
    elif face_dir == "+X":
        add_box(f"{name}_Box", (coord_const - thickness, u0, v0), (coord_const - 0.002, u1, v1), frame_mat, col, bevel_r=0.006)
        add_uv_quad(
            f"{name}_Face",
            [(coord_const, u0, v0), (coord_const, u1, v0), (coord_const, u1, v1), (coord_const, u0, v1)],
            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
            front_mat,
            col,
        )


def _build_standing_coffee_lightbox(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> None:
    """Build exact qa_ext283.md §3.D standing lightbox:
    - Center (-2.420, +4.250, 0), rot_z = +35.0 deg (luminous face facing NE +X_local, dark brown side facing NW +Y_local!)
    - Box: W=30.0cm (Y_local in [-0.15, +0.15]), T=18.0cm (X_local in [-0.09, +0.09]), H=109.0cm (Z in [0.160, 1.250])
    - Deep coffee-brown metal frame (3.2cm vertical borders + R=14.0cm rounded top inner arch corners!)
    - Twin 4x4cm short legs (Z in [0.055, 0.160]) + H-shaped 42x36x5.5cm windproof steel base!
    """
    bm = bmesh.new()
    # Material indices: 0 = lightbox_coffee_brown, 1 = petshop_stand_sign (milky luminous acrylic)

    # 1. H-shaped dark coffee-brown windproof base (42.0cm along Y_local, 36.0cm along X_local, Z in [0.002, 0.055])
    # R5 #21: Add 4 caster-wheel / leveling foot pads + metal corner reinforcement caps on box housing!
    add_box_bm(bm, (-0.180, -0.210, 0.022), (0.180, -0.130, 0.058), bevel_r=0.004, mat_index=0)
    add_box_bm(bm, (-0.180, 0.130, 0.022), (0.180, 0.210, 0.058), bevel_r=0.004, mat_index=0)
    add_box_bm(bm, (-0.055, -0.130, 0.022), (0.055, 0.130, 0.058), bevel_r=0.004, mat_index=0)
    for fx_c in (-0.145, 0.145):
        for fy_c in (-0.175, 0.175):
            add_cyl_bm(bm, (fx_c, fy_c, 0.001), (fx_c, fy_c, 0.024), 0.018, 0.015, seg=10, mat_index=0)
    # Subtle metallic corner trim brackets at top & bottom corners of lightbox frame
    for cz_k in (C.LIGHTBOX_Z0 + 0.002, C.LIGHTBOX_Z1 - 0.022):
        for cy_k in (-0.153, 0.133):
            add_box_bm(bm, (-0.094, cy_k, cz_k), (0.094, cy_k + 0.020, cz_k + 0.020), bevel_r=0.002, mat_index=0)

    # 2. Twin 4.0 x 4.0cm short vertical legs (Z in [0.055, 0.160])
    for ly in (-0.105, 0.105):
        add_box_bm(bm, (-0.020, ly - 0.020, 0.055), (0.020, ly + 0.020, 0.160), bevel_r=0.003, mat_index=0)

    # 3. Main Housing Outer Frame (`X in [-0.090, +0.090], Y in [-0.150, +0.150], Z in [0.160, 1.250]`)
    # Solid dark coffee-brown side walls (Y = +0.150 facing NW -> exact Redline 8 brown chroma zone!), top & bottom!
    bw = 0.032  # exact 3.2cm vertical frame border
    z0, z1 = C.LIGHTBOX_Z0, C.LIGHTBOX_Z1  # 0.160 .. 1.250
    # Left (-Y) & Right (+Y) solid side plates (full 18cm depth x 109cm height!)
    add_box_bm(bm, (-0.090, -0.150, z0), (0.090, -0.150 + bw, z1), bevel_r=0.004, mat_index=0)
    add_box_bm(bm, (-0.090, 0.150 - bw, z0), (0.090, 0.150, z1), bevel_r=0.004, mat_index=0)
    # Bottom & top solid bars connecting the sides
    add_box_bm(bm, (-0.090, -0.150 + bw, z0), (0.090, 0.150 - bw, z0 + 0.036), bevel_r=0.003, mat_index=0)
    add_box_bm(bm, (-0.090, -0.150 + bw, z1 - 0.036), (0.090, 0.150 - bw, z1), bevel_r=0.003, mat_index=0)

    # Sculpted curved top inner arch spandrels (`R = 14.0cm` subtle top arch curve on both +X & -X faces!)
    # Inner clear width = 0.300 - 2*0.032 = 0.236m (Y in [-0.118, +0.118]); arch curve drops ~2.8cm at corners
    n_arc = 10
    y_in = 0.150 - bw  # 0.118
    r_arch = 0.140     # exact R=14.0cm radius!
    z_top_in = z1 - 0.036  # 1.214
    z_center_arch = z_top_in - r_arch
    for side_x in (-0.088, 0.088):
        x_a = side_x - (0.008 if side_x > 0 else 0.0)
        x_b = side_x + (0.0 if side_x > 0 else 0.008)
        for i in range(n_arc):
            ya = -y_in + (2.0 * y_in) * (i / n_arc)
            yb = -y_in + (2.0 * y_in) * ((i + 1) / n_arc)
            za_arc = z_center_arch + math.sqrt(max(1e-6, r_arch * r_arch - ya * ya))
            zb_arc = z_center_arch + math.sqrt(max(1e-6, r_arch * r_arch - yb * yb))
            # Only fill spandrel drop above the circular arch up to z_top_in
            z_lo = min(za_arc, zb_arc)
            if z_top_in - z_lo > 0.002:
                add_box_bm(bm, (x_a, ya, z_lo), (x_b, yb, z_top_in), mat_index=0)

    # 4. Recessed Milky Acrylic Luminous Panel with exact 0..1 UV-mapped Paw-Print & 'Dogs & Cats' Graphics!
    # Built as a solid box + exact UV quads on both +X_local (NE facing hero cam) & -X_local (SW) faces!
    uv0 = bm.loops.layers.uv.new("UVMap")
    uv1 = bm.loops.layers.uv.new("LightmapUV")
    # Default box-projection UVs for frame faces before adding exact-UV luminous face panels
    for f in bm.faces:
        for lp in f.loops:
            lp[uv0].uv = (0.5, 0.5)
            lp[uv1].uv = (0.5, 0.5)

    p_z0, p_z1 = z0 + 0.036, z_top_in - 0.002
    p_y0, p_y1 = -y_in + 0.002, y_in - 0.002
    # Solid opaque inner core slightly recessed inside the glowing graphic panels
    add_box_bm(bm, (-0.078, p_y0, p_z0), (0.078, p_y1, p_z1), mat_index=0)
    for f in bm.faces:
        for lp in f.loops:
            if lp[uv0].uv.length == 0.0:
                lp[uv0].uv = (0.5, 0.5)
                lp[uv1].uv = (0.5, 0.5)
    # +X_local luminous face (facing NE toward hero camera!)
    v_px = [
        bm.verts.new((0.083, p_y0, p_z0)),
        bm.verts.new((0.083, p_y1, p_z0)),
        bm.verts.new((0.083, p_y1, p_z1)),
        bm.verts.new((0.083, p_y0, p_z1)),
    ]
    f_px = bm.faces.new(v_px)
    f_px.material_index = 1
    for lp, uvc in zip(f_px.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        lp[uv0].uv = uvc
        lp[uv1].uv = uvc
    # -X_local luminous face (facing SW)
    v_nx = [
        bm.verts.new((-0.083, p_y1, p_z0)),
        bm.verts.new((-0.083, p_y0, p_z0)),
        bm.verts.new((-0.083, p_y0, p_z1)),
        bm.verts.new((-0.083, p_y1, p_z1)),
    ]
    f_nx = bm.faces.new(v_nx)
    f_nx.material_index = 1
    for lp, uvc in zip(f_nx.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        lp[uv0].uv = uvc
        lp[uv1].uv = uvc

    create_mesh_object(
        "Prop_PetShop_StandSign",
        bm,
        [pal["lightbox_coffee_brown"], pal["petshop_stand_sign"]],
        col,
        preserve_uv0=True,
        world_loc=C.LIGHTBOX_CENTER,
        rot_z_deg=C.LIGHTBOX_ROT_Z_DEG,
    )


def _add_standup_pet_pouch_bm(
    bm: bmesh.types.BMesh,
    uv0,
    uv1,
    center_bot: tuple[float, float, float],
    width: float,
    depth: float,
    height: float,
    yaw_deg: float,
    lean_x_deg: float,
    lean_y_deg: float,
    quad_idx: int,
    mat_index: int,
) -> None:
    """Sculpt a realistic gusseted stand-up pet-food pouch (flared base, pillowed lower belly,
    tapered shoulder, flat crimped heat-seal top flap) UV-mapped onto quadrant `quad_idx` (0..3) of PetBagAtlas!
    """
    # Quadrant UV bounds (u0..u1, v0..v1)
    u0 = 0.015 if (quad_idx % 2 == 0) else 0.515
    u1 = 0.485 if (quad_idx % 2 == 0) else 0.985
    v0 = 0.515 if (quad_idx < 2) else 0.015
    v1 = 0.985 if (quad_idx < 2) else 0.485

    # 5 vertical rings from standing gusset base (0.0) -> bulged belly (0.24) -> mid (0.56) -> pinched neck (0.85) -> crimped seal (1.0)
    ring_specs = [
        (0.00, 0.92, 0.92),
        (0.24, 1.07, 1.24),
        (0.56, 1.03, 1.02),
        (0.85, 0.96, 0.32),
        (1.00, 0.99, 0.14),
    ]
    # 8 perimeter offsets around pouch cross-section (front face = +Y toward camera: indices 0..3 -> u from 0..1)
    # Local X: +X is East (screen-left), -X is West (screen-right), +Y is North (front facing camera)
    perim = [
        (+0.50, +0.28, 0.00),
        (+0.22, +0.50, 0.30),
        (-0.22, +0.50, 0.70),
        (-0.50, +0.28, 1.00),
        (-0.50, -0.28, 1.00),
        (-0.22, -0.50, 0.70),
        (+0.22, -0.50, 0.30),
        (+0.50, -0.28, 0.00),
    ]
    rot = Euler((math.radians(lean_x_deg), math.radians(lean_y_deg), math.radians(yaw_deg)), "XYZ").to_matrix()
    cb = Vector(center_bot)

    rings: list[list[bmesh.types.BMVert]] = []
    for zf, ws, ds in ring_specs:
        r_verts = []
        lz = zf * height
        for px, py, _ in perim:
            lp = Vector((px * width * ws, py * depth * ds, lz))
            wp = cb + rot @ lp
            r_verts.append(bm.verts.new(wp))
        rings.append(r_verts)

    # Connect rings with quad faces & exact front/back artwork UVs
    n_p = len(perim)
    for ri in range(len(ring_specs) - 1):
        za_v = v0 + ring_specs[ri][0] * (v1 - v0)
        zb_v = v0 + ring_specs[ri + 1][0] * (v1 - v0)
        r0, r1 = rings[ri], rings[ri + 1]
        for j in range(n_p):
            jn = (j + 1) % n_p
            f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            f.material_index = mat_index
            ua = u0 + perim[j][2] * (u1 - u0)
            ub = u0 + perim[jn][2] * (u1 - u0)
            for lp, uvc in zip(f.loops, [(ua, za_v), (ub, za_v), (ub, zb_v), (ua, zb_v)]):
                lp[uv0].uv = uvc
                lp[uv1].uv = uvc

    # Cap top crimp & gusset bottom
    ft = bm.faces.new(rings[-1])
    ft.material_index = mat_index
    for lp in ft.loops:
        lp[uv0].uv = (0.5 * (u0 + u1), v1 - 0.02)
        lp[uv1].uv = (0.5 * (u0 + u1), v1 - 0.02)
    fb = bm.faces.new(list(reversed(rings[0])))
    fb.material_index = mat_index
    for lp in fb.loops:
        lp[uv0].uv = (0.5 * (u0 + u1), v0 + 0.02)
        lp[uv1].uv = (0.5 * (u0 + u1), v0 + 0.02)


def _add_domed_pet_igloo_bm(
    bm: bmesh.types.BMesh,
    uv0,
    uv1,
    center_bot: tuple[float, float, float],
    rad_x: float,
    rad_y: float,
    height: float,
    mat_body: int,
    mat_cave: int,
) -> None:
    """Sculpt a plush hooded domed pet igloo bed with quilted dome & dark oval front cat-cave doorway."""
    cb = Vector(center_bot)
    n_seg = 16
    n_lat = 6
    rings = []
    for li in range(n_lat):
        phi = (math.pi * 0.48) * (li / (n_lat - 1))  # 0 at base -> nearly top pole
        r_fac = math.cos(phi) * (1.03 if li == 1 else 1.0)
        z_cur = math.sin(phi) * height
        ring = []
        for si in range(n_seg):
            ang = 2.0 * math.pi * (si / n_seg)
            # Slightly flatten front around +Y doorway
            px = math.cos(ang) * rad_x * r_fac
            py = math.sin(ang) * rad_y * r_fac
            ring.append(bm.verts.new(cb + Vector((px, py, z_cur))))
        rings.append(ring)
    apex = bm.verts.new(cb + Vector((0.0, 0.0, height * 1.02)))

    for li in range(n_lat - 1):
        v_a = li / float(n_lat)
        v_b = (li + 1) / float(n_lat)
        for si in range(n_seg):
            sn = (si + 1) % n_seg
            f = bm.faces.new((rings[li][si], rings[li][sn], rings[li + 1][sn], rings[li + 1][si]))
            # Front lower-center quads (+Y around si = n_seg//4) form the recessed dark cat-cave doorway!
            ang_mid = 2.0 * math.pi * ((si + 0.5) / n_seg)
            is_door = (li in (0, 1, 2)) and (abs(ang_mid - math.pi * 0.5) < 0.62)
            f.material_index = mat_cave if is_door else mat_body
            ua = si / float(n_seg)
            ub = (si + 1) / float(n_seg)
            for lp, uvc in zip(f.loops, [(ua, v_a), (ub, v_a), (ub, v_b), (ua, v_b)]):
                lp[uv0].uv = uvc
                lp[uv1].uv = uvc

    for si in range(n_seg):
        sn = (si + 1) % n_seg
        f = bm.faces.new((rings[-1][si], rings[-1][sn], apex))
        f.material_index = mat_body
        for lp in f.loops:
            lp[uv0].uv = (0.5, 0.95)
            lp[uv1].uv = (0.5, 0.95)
    fb = bm.faces.new(list(reversed(rings[0])))
    fb.material_index = mat_body
    for lp in fb.loops:
        lp[uv0].uv = (0.5, 0.05)
        lp[uv1].uv = (0.5, 0.05)


def _build_petshop_merch_rack_detailed(
    yn: float,
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> None:
    """Round 4: Narrowed steel Pet Shop display rack (X in [1.56, 2.38] -> x=402..454!) with darker muted realistic pouches."""
    rx0, rx1, ry0, ry1 = 1.56, 2.38, yn + 0.04, yn + 0.40
    shelf_zs = (0.14, 0.50, 0.86, 1.22, 1.56)

    # 1. Dark steel rack frame, shelves, side wire guards & casters (R5 #23: removed unreferenced top 'PET FOOD SALE!' pole & sign!)
    bm_fr = bmesh.new()
    for px in (rx0, rx1 - 0.024):
        for py in (ry0, ry1 - 0.024):
            add_box_bm(bm_fr, (px, py, 0.002), (px + 0.024, py + 0.024, 1.66), bevel_r=0.003, mat_index=0)
    for si, sz in enumerate(shelf_zs):
        add_box_bm(bm_fr, (rx0, ry0, sz), (rx1, ry1, sz + 0.022), bevel_r=0.003, mat_index=0)
        add_box_bm(bm_fr, (rx0 + 0.004, ry0 + 0.02, sz + 0.075), (rx0 + 0.016, ry1 - 0.02, sz + 0.085), mat_index=0)
        add_box_bm(bm_fr, (rx1 - 0.016, ry0 + 0.02, sz + 0.075), (rx1 - 0.004, ry1 - 0.02, sz + 0.085), mat_index=0)
    create_mesh_object("Prop_PetShop_MerchRack", bm_fr, [pal["alu_dark"]], col, uv_scale=1.5)

    # 2. R5 #23: Colorful miniature Japanese pet-treat hang-cards & toy micro-tags along front edge of ALL 5 shelves (zero blank white cards!)
    for si, sz in enumerate(shelf_zs):
        add_uv_quad(
            f"Prop_PetRack_PriceStrip_{si}",
            [(rx1 - 0.01, ry1 + 0.003, sz - 0.004), (rx0 + 0.01, ry1 + 0.003, sz - 0.004),
             (rx0 + 0.01, ry1 + 0.003, sz + 0.028), (rx1 - 0.01, ry1 + 0.003, sz + 0.028)],
            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
            pal["pet_price_strip"],
            col,
        )

    # 4. Sculpted gusseted stand-up pet-food pouches cleanly scaled to narrowed 82cm rack!
    rng = random.Random(28301)
    bm_pg = bmesh.new()
    uv0 = bm_pg.loops.layers.uv.new("UVMap")
    uv1 = bm_pg.loops.layers.uv.new("LightmapUV")

    tier_layouts = [
        (0.163, [(1.66, 0.150, 0.285, 0), (1.86, 0.145, 0.265, 2), (2.06, 0.150, 0.295, 0), (2.26, 0.145, 0.270, 3)]),
        (0.523, [(1.64, 0.125, 0.270, 2), (1.79, 0.135, 0.290, 0), (1.96, 0.125, 0.255, 3), (2.11, 0.135, 0.285, 2), (2.26, 0.125, 0.265, 1)]),
        (0.883, [(1.63, 0.115, 0.245, 0), (1.78, 0.120, 0.275, 2), (1.94, 0.115, 0.235, 3), (2.10, 0.120, 0.270, 0), (2.26, 0.115, 0.250, 2)]),
        (1.243, [(1.63, 0.110, 0.255, 0), (1.78, 0.110, 0.260, 0), (1.94, 0.115, 0.245, 3), (2.10, 0.110, 0.258, 0), (2.26, 0.112, 0.248, 3)]),
    ]
    for z_base, items in tier_layouts:
        for cx, bw, bh, q_idx in items:
            cy_f = ry1 - 0.100 + rng.uniform(-0.020, 0.018)
            _add_standup_pet_pouch_bm(
                bm_pg, uv0, uv1,
                (cx + rng.uniform(-0.006, 0.006), cy_f, z_base),
                width=bw, depth=rng.uniform(0.068, 0.088), height=bh,
                yaw_deg=rng.uniform(-8.0, 8.0), lean_x_deg=rng.uniform(-3.5, 2.0), lean_y_deg=rng.uniform(-4.0, 4.0),
                quad_idx=q_idx, mat_index=0,
            )
            _add_standup_pet_pouch_bm(
                bm_pg, uv0, uv1,
                (cx + rng.uniform(-0.010, 0.010), ry0 + 0.090 + rng.uniform(-0.012, 0.012), z_base),
                width=bw * 0.96, depth=0.072, height=bh * rng.uniform(0.95, 1.04),
                yaw_deg=rng.uniform(-5.0, 5.0), lean_x_deg=rng.uniform(-2.5, 2.0), lean_y_deg=rng.uniform(-3.0, 3.0),
                quad_idx=(q_idx + 1) % 4, mat_index=0,
            )

    # Top Shelf (Z = 1.583): 2 Muted Plush Hooded Domed Pet Igloo Beds
    _add_domed_pet_igloo_bm(bm_pg, uv0, uv1, (rx1 - 0.22, 0.5 * (ry0 + ry1) + 0.02, 1.583), 0.175, 0.150, 0.240, mat_body=1, mat_cave=3)
    _add_domed_pet_igloo_bm(bm_pg, uv0, uv1, (rx0 + 0.22, 0.5 * (ry0 + ry1) + 0.02, 1.583), 0.175, 0.150, 0.240, mat_body=2, mat_cave=3)

    create_mesh_object(
        "Prop_PetShop_MerchGoods",
        bm_pg,
        [pal["pet_bag_atlas"], pal["pet_igloo_pink"], pal["pet_igloo_blue"], pal["alu_dark"]],
        col,
        preserve_uv0=True,
    )


def build_1f_pet_shop(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> None:
    """1F Pet Shop ('Dogs & Cats pet shop') — Thin 19.5cm canopy, asymmetric 3-bay fine frame,
    crystal-clear Architectural Glass, warm 3400K interior, exact white serif decals & +35° coffee-brown lightbox.
    """
    x0, x1 = C.PET_X0, C.PET_X1  # -2.214 .. +2.506
    z0, z1 = C.PET_Z0, C.PET_Z1  # +0.025 .. +2.508
    yn = C.Y_N                   # +3.844

    # 1. Thin 19.5cm Silver-Gray Aluminum Canopy Box (`Z in [2.560, 2.755]m`, `X in [-2.487, +2.762]`, `Y in [3.844, 4.080]`)
    # Includes 2.5cm light-gray top flashing cap inside total 19.5cm height + 5.2cm recessed dark reveal slot [2.508, 2.560]!
    add_box(
        "Pet_FlatCanopy",
        (C.PET_CANOPY_X0, C.PET_CANOPY_Y0 + 0.002, C.PET_CANOPY_Z0),
        (C.PET_CANOPY_X1, C.PET_CANOPY_Y1, C.PET_CANOPY_Z1 - 0.025),
        pal["pet_canopy_blue"],
        col,
        bevel_r=0.005,
    )
    add_box(
        "Pet_CanopyTopCap",
        (C.PET_CANOPY_X0 - 0.008, C.PET_CANOPY_Y0 + 0.002, C.PET_CANOPY_Z1 - 0.025),
        (C.PET_CANOPY_X1 + 0.008, C.PET_CANOPY_Y1 + 0.008, C.PET_CANOPY_Z1),
        pal["metal_white"],
        col,
        bevel_r=0.003,
    )
    add_box(
        "Pet_CanopyDarkSlot",
        (C.PET_CANOPY_X0 + 0.04, C.PET_CANOPY_Y0 + 0.002, C.PET_SLOT_Z0),
        (C.PET_CANOPY_X1 - 0.04, C.PET_CANOPY_Y0 + 0.080, C.PET_CANOPY_Z0 - 0.001),
        pal["alu_dark"],
        col,
    )

    # 2. R5 #5: Seamless Ground-Embedded Stainless Threshold + Sliding Door Track + Warm Wood Lower Kick Skirt (ZERO bottom black air gap!)
    fy0, fy1 = C.PET_FRAME_Y - 0.0375, C.PET_FRAME_Y + 0.0375
    fw = C.PET_FRAME_W  # 4.2cm outer frame
    add_box("Pet_ThresholdKick", (x0, fy0 - 0.012, -0.016), (x1, yn + 0.012, 0.020), pal["wood_door"], col)
    add_box("Pet_Threshold", (x0, fy0, 0.018), (x1, yn + 0.008, z0 + 0.012), pal["metal_silver"], col)
    add_box("Pet_InnerWoodSkirt", (x0 + fw, fy0 - 0.036, 0.018), (x1 - fw, fy0 - 0.004, z0 + 0.085), pal["wood_door"], col)
    # Outer perimeter 4.2cm frame (strictly clear above Pet_Threshold!)
    add_box("Pet_FrameBot", (x0, fy0, z0 + 0.012), (x1, fy1, z0 + 0.012 + fw), pal["alu_sash"], col)
    add_box("Pet_FrameTop", (x0, fy0, z1 - fw), (x1, fy1, z1), pal["alu_sash"], col)
    add_box("Pet_FrameW", (x0, fy0, z0 + 0.012 + fw), (x0 + fw, fy1, z1 - fw), pal["alu_sash"], col)
    add_box("Pet_FrameE", (x1 - fw, fy0, z0 + 0.012 + fw), (x1, fy1, z1 - fw), pal["alu_sash"], col)

    # 2 Main Vertical Mullions (exact 3.6cm wide -> ±1.8cm at X=+1.280m and X=-0.437m, full height!)
    iz0, iz1 = z0 + 0.012 + fw, z1 - fw
    add_box("Pet_Mull_MainE", (C.PET_MULL_MAIN_E - 0.018, fy0, iz0), (C.PET_MULL_MAIN_E + 0.018, fy1, iz1), pal["alu_sash"], col)
    add_box("Pet_Mull_MainW", (C.PET_MULL_MAIN_W - 0.018, fy0, iz0), (C.PET_MULL_MAIN_W + 0.018, fy1, iz1), pal["alu_sash"], col)

    # Center Bay ONLY Transom (X in [-0.419, +1.262], Z in [+1.958, +2.020] = 6.2cm tall! ZERO transom in left/right bays!)
    add_box("Pet_Transom_CenterOnly", (C.PET_MULL_MAIN_W + 0.018, fy0, C.PET_TRANSOM_Z0), (C.PET_MULL_MAIN_E - 0.018, fy1, C.PET_TRANSOM_Z1), pal["alu_sash"], col)

    # Round 3 Module 7: Pet Shop Double Doors with 4.8cm Silver-White Perimeter Frames, 14cm Metal Kickplates & Ø2.6cm x L46cm Stainless Pull Handles!
    d_e_x0, d_e_x1 = C.PET_DOOR_SEAM_X + 0.003, C.PET_MULL_MAIN_E - 0.019
    d_w_x0, d_w_x1 = C.PET_MULL_MAIN_W + 0.019, C.PET_DOOR_SEAM_X - 0.003
    d_z0, d_z1 = iz0, C.PET_TRANSOM_Z0
    dfw = 0.048  # 4.8cm bright silver-white aluminum door perimeter frame
    bm_df = bmesh.new()
    for lx0, lx1 in ((d_e_x0, d_e_x1), (d_w_x0, d_w_x1)):
        # 14.0cm silver-white aluminum bottom kickplate (`Z in [d_z0, d_z0 + 0.140]`)
        add_box_bm(bm_df, (lx0, fy0 + 0.005, d_z0), (lx1, fy1 - 0.005, d_z0 + 0.140), bevel_r=0.002, mat_index=0)
        # Top rail (4.8cm)
        add_box_bm(bm_df, (lx0, fy0 + 0.005, d_z1 - dfw), (lx1, fy1 - 0.005, d_z1), bevel_r=0.002, mat_index=0)
        # Left & right vertical stiles (4.8cm outer, 3.2cm meeting stiles)
        add_box_bm(bm_df, (lx0, fy0 + 0.005, d_z0 + 0.140), (lx0 + 0.036, fy1 - 0.005, d_z1 - dfw), bevel_r=0.002, mat_index=0)
        add_box_bm(bm_df, (lx1 - 0.036, fy0 + 0.005, d_z0 + 0.140), (lx1, fy1 - 0.005, d_z1 - dfw), bevel_r=0.002, mat_index=0)
    create_mesh_object("Pet_DoubleDoor_AluFrames", bm_df, [pal["alu_silver_bright"]], col)

    # Round 4 Axis 3.3.2: Compact Curved Silver D-Shaped Door Pull Handles (L=28cm, Z in [0.92, 1.20], matches 00018.jpg!)
    for hi, hx in enumerate((0.495, 0.371)):
        bm_h = bmesh.new()
        add_cyl_bm(bm_h, (hx, fy1 + 0.036, 0.945), (hx, fy1 + 0.036, 1.175), 0.011, 0.011, seg=14, mat_index=0)
        # Smooth curved top & bottom return arcs into door stile
        add_cyl_bm(bm_h, (hx, fy1 + 0.036, 1.175), (hx, fy1 + 0.020, 1.198), 0.010, 0.010, seg=12, mat_index=0)
        add_cyl_bm(bm_h, (hx, fy1 + 0.020, 1.198), (hx, fy1 - 0.002, 1.200), 0.010, 0.010, seg=12, mat_index=0)
        add_cyl_bm(bm_h, (hx, fy1 + 0.036, 0.945), (hx, fy1 + 0.020, 0.922), 0.010, 0.010, seg=12, mat_index=0)
        add_cyl_bm(bm_h, (hx, fy1 + 0.020, 0.922), (hx, fy1 - 0.002, 0.920), 0.010, 0.010, seg=12, mat_index=0)
        for hz in (0.920, 1.200):
            add_cyl_bm(bm_h, (hx, fy1 - 0.004, hz), (hx, fy1 + 0.006, hz), 0.018, 0.016, seg=14, mat_index=0)
        create_mesh_object(f"Pet_DoorHandle_{hi}", bm_h, [pal["chrome_lamp"]], col)

    # Right Bay Secondary Vertical Mullion (2.8cm wide -> ±1.4cm at X=-1.368m, full height, NO horizontal transom!)
    add_box("Pet_Mull_SubW", (C.PET_MULL_SUB_W - 0.014, fy0, iz0), (C.PET_MULL_SUB_W + 0.014, fy1, iz1), pal["alu_sash"], col)

    # 3. Thin 2.0mm Architectural Glass (with subtle outdoor sky/tree reflection sheen!) + Outer Serif Vinyl Decals!
    ix0, ix1 = x0 + fw, x1 - fw  # -2.483 .. +2.464
    add_box("Pet_North_Glass", (ix0, 3.798, iz0), (ix1, 3.800, iz1), pal["glass_petshop"], col)
    add_uv_quad(
        "Pet_GlassVinylDecal",
        [(ix1, C.PET_DECAL_Y, iz0), (ix0, C.PET_DECAL_Y, iz0), (ix0, C.PET_DECAL_Y, iz1), (ix1, C.PET_DECAL_Y, iz1)],
        [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
        pal["petshop_decal"],
        col,
    )

    # 4. Warm Lit Pet Shop Interior (P0-04 & P0-01: open West corner into 3-bay side window, rich shelves & counter!)
    x1f_w = C.CORNER_COL_X0  # -2.760m
    add_box("Pet_InteriorBackWall", (x1f_w + 0.184, -0.45, 0.052), (x1 + 0.15, -0.32, 2.52), pal["petshop_interior"], col)
    add_box("Pet_InteriorSideE", (x1 + 0.04, -0.32, 0.052), (x1 + 0.15, C.Y_N_IN - 0.02, 2.52), pal["petshop_interior"], col)
    add_box("Pet_InteriorCeiling", (x1f_w + 0.184, -0.32, 2.44), (x1 + 0.15, C.Y_N_IN - 0.02, 2.54), pal["petshop_interior"], col)
    add_box("Pet_InteriorFloor", (x1f_w + 0.184, -0.32, 0.052), (x1 + 0.04, C.Y_N_IN - 0.02, 0.085), pal["petshop_floor"], col)

    # Round 3 Module 7: Rich Slatted Wood Reception Counter + Acrylic Display Stands + POS Screen + Treat Jars!
    bm_cnt = bmesh.new()
    add_box_bm(bm_cnt, (-0.75, 1.65, 0.086), (1.05, 2.14, 0.92), bevel_r=0.008, mat_index=0)
    # 18 vertical wooden slat trim panels across front face of counter for warm boutique texture!
    for si in range(18):
        sx = -0.72 + si * 0.098
        add_box_bm(bm_cnt, (sx, 2.138, 0.12), (sx + 0.068, 2.164, 0.90), bevel_r=0.003, mat_index=3)
    add_box_bm(bm_cnt, (-0.78, 1.62, 0.92), (1.08, 2.20, 0.97), bevel_r=0.006, mat_index=1)
    # POS cash register base + tilted screen monitor + keypad
    add_box_bm(bm_cnt, (0.35, 1.76, 0.97), (0.74, 2.04, 1.07), bevel_r=0.006, mat_index=2)
    add_box_bm(bm_cnt, (0.40, 1.84, 1.07), (0.68, 1.91, 1.32), bevel_r=0.005, mat_index=2)
    # Countertop acrylic promo sign holder + pet treat jars with lids
    add_box_bm(bm_cnt, (-0.64, 1.82, 0.97), (-0.42, 2.04, 1.24), bevel_r=0.004, mat_index=1)
    add_box_bm(bm_cnt, (-0.36, 1.78, 0.97), (-0.12, 2.08, 1.15), bevel_r=0.005, mat_index=1)
    for ti, tx in enumerate((-0.02, 0.11, 0.24)):
        add_cyl_bm(bm_cnt, (tx, 1.98, 0.97), (tx, 1.98, 1.18), 0.052, 0.050, seg=14, mat_index=1 if ti != 1 else 3)
        add_cyl_bm(bm_cnt, (tx, 1.98, 1.18), (tx, 1.98, 1.21), 0.054, 0.054, seg=14, mat_index=2)
    create_mesh_object(
        "Pet_InteriorCounter",
        bm_cnt,
        [pal["petshop_floor"], pal["pet_shelf_cream"], pal["alu_dark"], pal["wood_door"]],
        col,
        uv_scale=1.2,
    )

    # P0-04: Detailed 4-Tier Wood-Grain Back Wall Retail Shelves + Colorful Pet Supply Bags/Boxes
    bm_sh = bmesh.new()
    for sx in (-1.75, -0.55, 0.65, 1.85):
        add_box_bm(bm_sh, (sx - 0.025, 0.42, 0.086), (sx + 0.025, 0.92, 2.14), mat_index=0)
    for sz in (0.14, 0.58, 1.02, 1.46, 1.90):
        add_box_bm(bm_sh, (-1.76, 0.42, sz), (1.88, 0.92, sz + 0.032), bevel_r=0.004, mat_index=0)
    # Colorful stacked pet care boxes/bags across the 4 shelf tiers
    rng_sh = random.Random(4041)
    for sz in (0.175, 0.615, 1.055, 1.495):
        cx = -1.66
        while cx < 1.72:
            bw = rng_sh.uniform(0.14, 0.24)
            bh = rng_sh.uniform(0.22, 0.34)
            mi = rng_sh.choice((1, 2, 3))
            add_box_bm(bm_sh, (cx, 0.54, sz), (cx + bw, 0.84, sz + bh), bevel_r=0.006, mat_index=mi)
            cx += bw + rng_sh.uniform(0.03, 0.08)
    create_mesh_object(
        "Pet_InteriorBackShelves",
        bm_sh,
        [pal["wood_door"], pal["pet_shelf_cream"], pal["pet_shelf_blue"], pal["pet_shelf_pink"]],
        col,
        uv_scale=1.2,
    )

    # Round 4: Cool gray-white interior shelves tucked naturally behind shortened 3-bay Pet Shop West window (Y in [1.45, 3.45])!
    bm_wsh = bmesh.new()
    for sy in (1.50, 2.45, 3.40):
        add_box_bm(bm_wsh, (-2.34, sy - 0.022, 0.086), (-1.90, sy + 0.022, 2.08), mat_index=0)
    for sz in (0.28, 0.72, 1.16, 1.60, 2.00):
        add_box_bm(bm_wsh, (-2.34, 1.48, sz), (-1.90, 3.42, sz + 0.028), bevel_r=0.003, mat_index=0)
    rng_ws = random.Random(4011)
    for sz in (0.31, 0.75, 1.19, 1.63):
        cy = 1.58
        while cy < 3.28:
            bl = rng_ws.uniform(0.16, 0.26)
            bh = rng_ws.uniform(0.22, 0.34)
            mi = rng_ws.choice((1, 2, 3))
            add_box_bm(bm_wsh, (-2.28, cy, sz), (-1.98, cy + bl, sz + bh), bevel_r=0.005, mat_index=mi)
            cy += bl + rng_ws.uniform(0.03, 0.07)
    create_mesh_object(
        "Pet_InteriorWestShelves",
        bm_wsh,
        [pal["alu_sash"], pal["pet_shelf_cream"], pal["pet_shelf_blue"], pal["pet_shelf_pink"]],
        col,
        uv_scale=1.2,
    )

    # Round 3 Module 7: ZERO glaring white ceiling dots! Recessed downlight emitter discs & pendant bulbs have
    # visible_camera=False & visible_glossy=False (physical Area lights illuminate the interior cleanly without 8 white dots!)
    for li, lx in enumerate((1.85, 0.90, 0.00, -0.92, -1.78)):
        bm_dl = bmesh.new()
        add_cyl_bm(bm_dl, (lx, 2.65, 2.428), (lx, 2.65, 2.446), 0.068, 0.068, seg=18, mat_index=0)
        create_mesh_object(f"Pet_CeilDownlight_{li}", bm_dl, [pal["alu_dark"]], col)
        bm_em = bmesh.new()
        add_cyl_bm(bm_em, (lx, 2.65, 2.426), (lx, 2.65, 2.436), 0.048, 0.048, seg=14, mat_index=0)
        em_obj = create_mesh_object(f"Pet_CeilDownlightEmit_{li}", bm_em, [pal["petshop_ceil_lamp"]], col)
        em_obj.visible_camera = False
        em_obj.visible_glossy = False

    for pi, px_p in enumerate((0.85, -0.05)):
        bm_pd = bmesh.new()
        add_cyl_bm(bm_pd, (px_p, 1.88, 2.08), (px_p, 1.88, 2.44), 0.005, 0.005, seg=8, mat_index=0)
        add_cyl_bm(bm_pd, (px_p, 1.88, 1.95), (px_p, 1.88, 2.08), 0.105, 0.026, seg=20, mat_index=1)
        create_mesh_object(f"Pet_PendantLamp_{pi}", bm_pd, [pal["alu_dark"], pal["pet_shelf_cream"]], col)
        bm_pb = bmesh.new()
        add_cyl_bm(bm_pb, (px_p, 1.88, 1.945), (px_p, 1.88, 1.975), 0.034, 0.026, seg=12, mat_index=0)
        pb_obj = create_mesh_object(f"Pet_PendantBulbEmit_{pi}", bm_pb, [pal["petshop_ceil_lamp"]], col)
        pb_obj.visible_camera = False
        pb_obj.visible_glossy = False

    # Official Dogs & Cats poster inside right bay left pane (2.5cm white border + airy light sky-blue #7CC0E8!)
    add_uv_quad(
        "Pet_PosterDogsCats",
        [(-0.48, 3.74, 0.22), (-1.30, 3.74, 0.22), (-1.30, 3.74, 1.38), (-0.48, 3.74, 1.38)],
        [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
        pal["poster_dogs_cats"],
        col,
    )
    # Warm-lit Cream Promo Backboard inside 4th glass bay (strictly Z <= 1.34 -> plenty of clearance below 'shop'!)
    add_box("Pet_RightCreamBoard_Back", (-2.12, 3.65, 0.30), (-1.42, 3.68, 1.34), pal["metal_white"], col, bevel_r=0.003)
    add_uv_quad(
        "Pet_RightCreamBoard_Face",
        [(-1.425, 3.684, 0.305), (-2.115, 3.684, 0.305), (-2.115, 3.684, 1.335), (-1.425, 3.684, 1.335)],
        [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
        pal["pet_right_cream_board"],
        col,
    )
    # P0-08: Night-only closed-shop frosted soft-diffuser veil
    veil_obj = add_uv_quad(
        "Pet_NightDiffuserVeil",
        [(ix1 - 0.004, 3.610, iz0 + 0.004), (ix0 + 0.004, 3.610, iz0 + 0.004), (ix0 + 0.004, 3.610, iz1 - 0.004), (ix1 - 0.004, 3.610, iz1 - 0.004)],
        [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
        pal["pet_night_veil"],
        col,
    )
    veil_obj.hide_render = True
    veil_obj.hide_viewport = True

    # Shadow-only outdoor tree silhouette card at Y = +6.5m (Camera=OFF, Glossy=ON, Shadow=ON)
    sh_card = add_uv_quad(
        "Pet_ReflectionTreeShadowCard",
        [(1.80, 6.50, 0.10), (-0.80, 6.50, 0.10), (-0.80, 6.50, 2.30), (1.80, 6.50, 2.30)],
        [(0.01, 0.34), (0.61, 0.34), (0.61, 0.98), (0.01, 0.98)],
        pal["foliage_tree"],
        col,
    )
    sh_card.visible_camera = False
    sh_card.visible_diffuse = False
    sh_card.visible_glossy = True
    sh_card.visible_shadow = True

    # 5. PROP_02: Narrowed 4-tier exterior pet supply rack cleanly inside left bay (`X in [1.56, 2.38]`)
    _build_petshop_merch_rack_detailed(yn, pal, col)

    # R5 #24 & #30: Tuck terracotta pot cleanly into planter cluster tight against bay-4 wooden trough (never blocking walkway!)
    # Enrich dark bumpy potting soil mound + scattered leaf litter, and pull lush bay-4 foliage crown up to Z=0.62..0.72m (y≈550px)!
    bm_bp = bmesh.new()
    # Mats: 0=wood_door, 1=terracotta_pot, 2=soil_dark, 3=pet_barrel_leaf, 4=pet_plant_fresh, 5=flower_pink, 6=flower_yellow
    # Planter A: Tall Lush Terracotta Pot tucked tight beside bay-4 wooden trough at (-1.34, 4.10)
    pcx, pcy = -1.34, 4.10
    add_cyl_bm(bm_bp, (pcx, pcy, 0.002), (pcx, pcy, 0.215), 0.110, 0.156, seg=22, mat_index=1)
    add_cyl_bm(bm_bp, (pcx, pcy, 0.205), (pcx, pcy, 0.242), 0.164, 0.168, seg=22, mat_index=1)
    add_cyl_bm(bm_bp, (pcx, pcy, 0.212), (pcx, pcy, 0.252), 0.150, 0.128, seg=18, mat_index=2)
    rng_rp = random.Random(7001)
    for li in range(96):
        ang = (2.0 * math.pi * li / 96.0) + rng_rp.uniform(-0.22, 0.22)
        tier = li % 5
        h_tip = 0.29 + tier * 0.088 + rng_rp.uniform(0.0, 0.055)  # lush full crown reaching Z=0.68m (y≈550)!
        r_out = 0.04 + (4 - tier) * 0.056 + rng_rp.uniform(0.0, 0.04)
        p0 = Vector((pcx + math.cos(ang) * 0.03, pcy + math.sin(ang) * 0.03, 0.235))
        pt = Vector((pcx + math.cos(ang) * r_out, pcy + math.sin(ang) * r_out, h_tip))
        if li % 2 == 0:
            add_cyl_bm(bm_bp, tuple(p0), tuple(pt), 0.006, 0.0025, seg=5, mat_index=4, cap_ends=False)
        lw, ll = rng_rp.uniform(0.058, 0.082), rng_rp.uniform(0.098, 0.136)
        rot = Euler((math.radians(rng_rp.uniform(-48, 30)), math.radians(rng_rp.uniform(-26, 26)), ang - math.pi * 0.5), "XYZ").to_matrix()
        vb = bm_bp.verts.new(pt)
        vml = bm_bp.verts.new(pt + rot @ Vector((-lw * 0.5, ll * 0.45, 0.010)))
        vmc = bm_bp.verts.new(pt + rot @ Vector((0.0, ll * 0.50, -0.004)))
        vmr = bm_bp.verts.new(pt + rot @ Vector((lw * 0.5, ll * 0.45, 0.010)))
        vtp = bm_bp.verts.new(pt + rot @ Vector((0.0, ll, -0.008)))
        mi_lf = 3 if tier >= 2 else 4
        for tri in ((vb, vmc, vml), (vb, vmr, vmc), (vml, vmc, vtp), (vmc, vmr, vtp)):
            f = bm_bp.faces.new(tri)
            f.material_index = mi_lf
            f.smooth = True

    # Planter B: Slatted Wooden Flower Trough directly under 4th pane (`X in [-2.08, -1.52], Y in [4.02, 4.24]`) with rich raised soil mound & lush tall greenery!
    add_box_bm(bm_bp, (-2.08, 4.02, 0.002), (-1.52, 4.24, 0.205), bevel_r=0.006, mat_index=0)
    add_box_bm(bm_bp, (-2.09, 4.01, 0.184), (-1.51, 4.25, 0.214), bevel_r=0.004, mat_index=0)
    # Thick crowned granular dark potting soil bed + micro soil clods & fallen dry-leaf debris
    add_box_bm(bm_bp, (-2.06, 4.04, 0.192), (-1.54, 4.22, 0.228), bevel_r=0.010, mat_index=2)
    rng_bp = random.Random(7002)
    for _ in range(28):
        clx = rng_bp.uniform(-2.03, -1.57)
        cly = rng_bp.uniform(4.05, 4.21)
        clz = rng_bp.uniform(0.222, 0.244)
        add_box_bm(bm_bp, (clx - 0.014, cly - 0.012, clz - 0.008), (clx + 0.014, cly + 0.012, clz + 0.008), bevel_r=0.004, mat_index=2 if rng_bp.random() < 0.72 else 1)
    fx_c, fy_c, rad_x, rad_y, z0_f, h_f = -1.80, 4.13, 0.30, 0.18, 0.224, 0.44  # pulls foliage height cleanly up to Z≈0.64m (y≈550px)!
    for li in range(155):
        ang = rng_bp.uniform(0.0, 2.0 * math.pi)
        rr = math.sqrt(rng_bp.uniform(0.02, 1.0))
        lx_p = fx_c + math.cos(ang) * rad_x * rr
        ly_p = fy_c + math.sin(ang) * rad_y * rr
        lz_p = z0_f + (1.0 - 0.48 * rr) * h_f * rng_bp.uniform(0.32, 1.08)
        if li % 5 == 0:
            add_cyl_bm(bm_bp, (fx_c + (lx_p - fx_c) * 0.4, fy_c + (ly_p - fy_c) * 0.4, z0_f), (lx_p, ly_p, lz_p), 0.005, 0.002, seg=5, mat_index=4, cap_ends=False)
        rot = Euler((rng_bp.uniform(-0.85, 0.75), rng_bp.uniform(-0.65, 0.65), rng_bp.uniform(0, 6.28)), "XYZ").to_matrix()
        lw, ll = rng_bp.uniform(0.048, 0.072), rng_bp.uniform(0.078, 0.114)
        pt = Vector((lx_p, ly_p, lz_p))
        vb = bm_bp.verts.new(pt)
        vml = bm_bp.verts.new(pt + rot @ Vector((-lw * 0.5, ll * 0.45, 0.009)))
        vmc = bm_bp.verts.new(pt + rot @ Vector((0.0, ll * 0.5, -0.004)))
        vmr = bm_bp.verts.new(pt + rot @ Vector((lw * 0.5, ll * 0.45, 0.009)))
        vtp = bm_bp.verts.new(pt + rot @ Vector((0.0, ll, -0.007)))
        mi_l = 3 if (lz_p > z0_f + h_f * 0.48 or rng_bp.random() < 0.58) else 4
        for tri in ((vb, vmc, vml), (vb, vmr, vmc), (vml, vmc, vtp), (vmc, vmr, vtp)):
            f = bm_bp.faces.new(tri)
            f.material_index = mi_l
            f.smooth = True
    for fi in range(28):
        ang = rng_bp.uniform(0.0, 2.0 * math.pi)
        rr = math.sqrt(rng_bp.uniform(0.05, 0.90))
        fl_p = Vector((
            fx_c + math.cos(ang) * rad_x * rr,
            fy_c + math.sin(ang) * rad_y * rr,
            z0_f + (1.0 - 0.40 * rr) * h_f * rng_bp.uniform(0.72, 1.10),
        ))
        mi_fl = 5 if (fi % 3 != 0) else 6
        for pi_p in range(5):
            pa = 2.0 * math.pi * pi_p / 5.0
            c_p = fl_p + Vector((math.cos(pa) * 0.015, math.sin(pa) * 0.015, 0.005))
            add_cyl_bm(bm_bp, tuple(fl_p), tuple(c_p), 0.004, 0.011, seg=6, mat_index=mi_fl)
    create_mesh_object(
        "Prop_PetShop_BarrelPlanters",
        bm_bp,
        [pal["wood_door"], pal["terracotta_pot"], pal["soil_dark"], pal["pet_barrel_leaf"], pal["pet_plant_fresh"], pal["flower_pink"], pal["flower_yellow"]],
        col,
    )

    # Round 4 Axis 3.3.2: Narrowed slim 12cm welcoming threshold strip tight against door frame!
    add_box("Pet_WelcomeStep", (C.PET_X0, yn + 0.010, 0.002), (C.PET_X1, yn + 0.130, 0.024), pal["pet_welcome_step"], col, bevel_r=0.004, uv_scale=1.2)

    # 6. PROP_01: +35° Deep Coffee-Brown Arched Standing Lightbox (`qa_ext283.md` §3.D & Redline 8!)
    _build_standing_coffee_lightbox(pal, col)

    # Round 4 Axis 3.3.1: Shorter, stockier darkened teal plastic utility bin (H=42cm drum, top 51cm!)
    bm_tb = bmesh.new()
    bcx, bcy = 2.83, 4.06
    add_cyl_bm(bm_tb, (bcx, bcy, 0.002), (bcx, bcy, 0.410), 0.168, 0.195, seg=24, mat_index=0)
    add_cyl_bm(bm_tb, (bcx, bcy, 0.398), (bcx, bcy, 0.428), 0.202, 0.205, seg=24, mat_index=0)
    add_cyl_bm(bm_tb, (bcx, bcy, 0.426), (bcx, bcy, 0.460), 0.206, 0.186, seg=24, mat_index=0)
    add_cyl_bm(bm_tb, (bcx, bcy, 0.460), (bcx, bcy, 0.492), 0.186, 0.125, seg=24, mat_index=0)
    add_box_bm(bm_tb, (bcx - 0.058, bcy - 0.014, 0.492), (bcx + 0.058, bcy + 0.014, 0.522), bevel_r=0.005, mat_index=0)
    for sgn in (-1.0, 1.0):
        hx = bcx + sgn * 0.210
        add_box_bm(bm_tb, (hx - 0.022, bcy - 0.048, 0.340), (hx + 0.022, bcy + 0.048, 0.375), bevel_r=0.005, mat_index=0)
        add_box_bm(bm_tb, (bcx + sgn * 0.182, bcy - 0.044, 0.375), (hx + sgn * 0.015, bcy + 0.044, 0.395), bevel_r=0.004, mat_index=0)
    create_mesh_object("Prop_UtilityBox_Teal", bm_tb, [pal["utility_teal"]], col, uv_scale=1.5)
    add_box("Prop_MeterBox_Wall", (2.94, 3.85, 1.88), (3.12, 4.02, 2.38), pal["metal_silver"], col, bevel_r=0.006)

    # Round 4 Axis 1.2.1: 1F Pet Shop West Corner 3-Bay Side Window leaving North-end transition Y in [+1.35, +3.62]m!
    pw_y0, pw_y1 = C.PET_W_Y0, C.PET_W_Y1  # +1.350 .. +3.620
    pw_z0, pw_z1 = 0.160, 2.480
    add_box("Pet_West_CurbBase", (x1f_w - 0.010, pw_y0, -0.020), (x1f_w + 0.175, pw_y1, 0.130), pal["stucco_gray"], col)
    add_box("Pet_West_SlopedSill", (x1f_w - 0.045, pw_y0 - 0.01, 0.130), (x1f_w + 0.175, pw_y1 + 0.01, pw_z0 + 0.004), pal["pet_side_sill"], col, bevel_r=0.006)

    bm_pw = bmesh.new()
    fx0, fx1 = x1f_w - 0.008, x1f_w + 0.044
    add_box_bm(bm_pw, (fx0, pw_y0, pw_z1 - 0.040), (fx1, pw_y1, pw_z1), bevel_r=0.003, mat_index=0)
    add_box_bm(bm_pw, (fx0, pw_y0, pw_z0), (fx1, pw_y1, pw_z0 + 0.040), bevel_r=0.003, mat_index=0)
    add_box_bm(bm_pw, (fx0, pw_y0, pw_z0 + 0.040), (fx1, pw_y0 + 0.040, pw_z1 - 0.040), bevel_r=0.003, mat_index=0)
    add_box_bm(bm_pw, (fx0, pw_y1 - 0.040, pw_z0 + 0.040), (fx1, pw_y1, pw_z1 - 0.040), bevel_r=0.003, mat_index=0)
    bay_span = (pw_y1 - pw_y0 - 0.080) / 3.0
    m1_y = pw_y1 - 0.040 - bay_span
    m2_y = pw_y1 - 0.040 - 2.0 * bay_span
    for my in (m1_y, m2_y):
        add_box_bm(bm_pw, (fx0, my - 0.016, pw_z0 + 0.040), (fx1, my + 0.016, pw_z1 - 0.040), bevel_r=0.002, mat_index=0)
    create_mesh_object("Pet_West_AluFrame3Bay", bm_pw, [pal["pet_side_alu"]], col)

    add_box("Pet_West_Glass", (x1f_w + 0.018, pw_y0 + 0.040, pw_z0 + 0.040), (x1f_w + 0.020, pw_y1 - 0.040, pw_z1 - 0.040), pal["glass_petshop"], col)

    # Subtle softened interior notices inside North & center bays of shortened 3-bay side window
    add_uv_quad(
        "Pet_West_NoticeWhite",
        [
            (x1f_w + 0.032, 3.48, 1.24),
            (x1f_w + 0.032, 2.94, 1.24),
            (x1f_w + 0.032, 2.94, 1.84),
            (x1f_w + 0.032, 3.48, 1.84),
        ],
        [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
        pal["pet_side_notice_white"],
        col,
    )
    add_uv_quad(
        "Pet_West_NoticeYellow",
        [
            (x1f_w + 0.032, 2.74, 1.04),
            (x1f_w + 0.032, 2.20, 1.04),
            (x1f_w + 0.032, 2.20, 1.92),
            (x1f_w + 0.032, 2.74, 1.92),
        ],
        [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
        pal["pet_side_notice_yellow"],
        col,
    )


def build_1f_cleaning_and_lotto(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> None:
    """Round 4 Axis 3.3.1: Raised クリーニング fascia (+15px to Z=[2.750, 3.685] -> y=350..414!),
    backlit in BOTH 00319/00320 + right-edge white spot dot, brighter cream-gray price strip,
    13cm dusty-pink framing pillars, subdued storefront reflection + 20% hanging banner."""
    yn = C.Y_N
    # 1. Main white lightbox raised cleanly to Z in [2.750, 3.685] (y=350..414!)
    _add_sign_panel(
        "Clean_FasciaLightbox",
        "+Y",
        C.CLEAN_FASCIA_Y1,
        (C.CLEAN_X0, C.CLEAN_X1),
        (C.CLEAN_FASCIA_Z0, C.CLEAN_FASCIA_Z1),
        C.CLEAN_FASCIA_Y1 - yn,
        pal["sign_cleaning_fascia"],
        pal["alu_warm_gray"],
        col,
        bezel_w=0.045,
        bezel_proj=0.014,
    )
    # Upper-right small glowing cool-white spot accent light at right end of クリーニング (00319/00320 x≈332, y≈388!)
    bm_cs = bmesh.new()
    add_cyl_bm(bm_cs, (3.16, 4.18, 3.10), (3.16, 4.26, 3.10), 0.052, 0.048, seg=18, mat_index=0)
    add_cyl_bm(bm_cs, (3.16, 4.25, 3.10), (3.16, 4.275, 3.10), 0.040, 0.036, seg=16, mat_index=1)
    create_mesh_object("Clean_RightSpotAccent", bm_cs, [pal["alu_warm_gray"], pal["clean_spot_bulb"]], col)

    # 2. Brighter pale cream-gray 5-compartment price strip raised tightly under fascia (Z in [2.440, 2.730]!)
    _add_sign_panel(
        "Clean_PromoStrip",
        "+Y",
        C.CLEAN_PROMO_Y,
        (C.CLEAN_X0, 8.120),
        (C.CLEAN_PROMO_Z0, C.CLEAN_PROMO_Z1),
        0.065,
        pal["sign_cleaning_promo"],
        pal["alu_warm_gray"],
        col,
        bezel_w=0.012,
        bezel_proj=0.006,
    )
    # 3. Left vertical lotus-pink pillar sign raised to Z in [0.180, 2.730]
    _add_sign_panel(
        "Clean_VertPillarSign_E",
        "+Y",
        3.950,
        (8.140, 8.460),
        (C.CLEAN_VERT_Z0, C.CLEAN_VERT_Z1),
        0.106,
        pal["sign_cleaning_vert"],
        pal["alu_warm_gray"],
        col,
        bezel_w=0.016,
        bezel_proj=0.008,
    )

    # 4. 4-Bay Warm-Gray Aluminum Storefront + RESTORED 13.0cm Muted Dusty-Pink Framing Pillars!
    cx0, cx1 = C.CLEAN_X0, 8.120
    cz0, cz1 = C.CLEAN_WIN_Z0, C.CLEAN_WIN_Z1  # 0.050 .. 2.420!
    cfw = 0.045
    bm_cfr = bmesh.new()
    add_box_bm(bm_cfr, (cx0, yn - 0.11, cz1 - cfw), (cx1, yn + 0.008, cz1), mat_index=0)
    add_box_bm(bm_cfr, (cx0, yn - 0.11, cz0), (cx1, yn + 0.008, cz0 + cfw), mat_index=0)
    for bi in range(5):
        mx = cx0 + bi * ((cx1 - cx0) / 4.0)
        hw = 0.022 if bi in (0, 4) else 0.020
        add_box_bm(bm_cfr, (mx - hw, yn - 0.10, cz0 + cfw), (mx + hw, yn + 0.008, cz1 - cfw), mat_index=0)
    for dhx in (5.55, 5.71):
        add_cyl_bm(bm_cfr, (dhx, yn + 0.028, 0.88), (dhx, yn + 0.028, 1.18), 0.008, 0.008, seg=10, mat_index=1)
    # Round 4 Axis 3.3.1: 13.0cm wide muted dusty-pink architectural framing pillars left & right + 8cm top header trim!
    cp_w = 0.130
    add_box_bm(bm_cfr, (cx0 + cfw, yn - 0.046, cz1 - cfw - 0.080), (cx1 - cfw, yn + 0.012, cz1 - cfw), mat_index=2)
    add_box_bm(bm_cfr, (cx0 + cfw, yn - 0.046, cz0 + cfw), (cx0 + cfw + cp_w, yn + 0.014, cz1 - cfw - 0.080), mat_index=2)
    add_box_bm(bm_cfr, (cx1 - cfw - cp_w, yn - 0.046, cz0 + cfw), (cx1 - cfw, yn + 0.014, cz1 - cfw - 0.080), mat_index=2)
    create_mesh_object("Clean_StorefrontFrame", bm_cfr, [pal["clean_alu_frame"], pal["metal_silver"], pal["clean_coral_trim"]], col)
    add_box("Clean_Glass", (cx0 + cfw, yn - 0.052, cz0 + cfw), (cx1 - cfw, yn - 0.050, cz1 - cfw), pal["glass_cleaning"], col)

    # 5. Subdued Cleaning Shop Interior Room + R5 #46 Translucent Window Privacy Blinds & Full Counter Partition (ZERO see-through!)
    add_box("Clean_InteriorBack", (cx0 - 0.05, 1.55, 0.052), (cx1 + 0.15, 1.68, 2.66), pal["cleaning_interior"], col)
    add_box("Clean_InteriorSideW", (cx0 - 0.05, 1.55, 0.052), (cx0 + 0.04, C.Y_N_IN - 0.02, 2.66), pal["cleaning_interior"], col)
    add_box("Clean_InteriorSideE", (cx1 + 0.04, 1.55, 0.052), (cx1 + 0.15, C.Y_N_IN - 0.02, 2.66), pal["cleaning_interior"], col)
    add_box("Clean_InteriorCeil", (cx0 - 0.05, 1.55, 2.58), (cx1 + 0.15, C.Y_N_IN - 0.02, 2.68), pal["cleaning_interior"], col)
    add_box("Clean_InteriorFloor", (cx0 + 0.04, 1.55, 0.052), (cx1 + 0.04, C.Y_N_IN - 0.02, 0.082), pal["stucco_gray"], col)
    # R5 #46: Translucent semi-sheer vertical privacy blinds behind upper Cleaning window panes + solid lower counter wall!
    bm_cbl = bmesh.new()
    add_box_bm(bm_cbl, (cx0 + 0.08, 3.66, 2.30), (cx1 - 0.08, 3.72, 2.36), mat_index=0)
    n_vslats = 36
    for vsi in range(n_vslats):
        vsx = cx0 + 0.12 + vsi * ((cx1 - cx0 - 0.24) / n_vslats)
        # Upper valance blind strips & side bay vertical privacy curtains
        z_vbot = 1.88 if (4.40 < vsx < 6.80) else 0.78
        add_box_bm(bm_cbl, (vsx, 3.675, z_vbot), (vsx + 0.085, 3.692, 2.30), mat_index=1)
    create_mesh_object("Clean_WindowPrivacyBlinds", bm_cbl, [pal["alu_sash"], pal["clean_garment_cover"]], col)

    bm_cc = bmesh.new()
    add_box_bm(bm_cc, (3.28, 2.56, 0.084), (7.95, 3.04, 0.92), bevel_r=0.008, mat_index=0)
    add_box_bm(bm_cc, (3.25, 2.53, 0.92), (7.98, 3.08, 0.97), bevel_r=0.005, mat_index=1)
    add_box_bm(bm_cc, (5.20, 2.68, 0.97), (5.60, 2.94, 1.26), bevel_r=0.005, mat_index=2)
    add_box_bm(bm_cc, (6.20, 2.68, 0.97), (6.72, 2.98, 1.24), bevel_r=0.010, mat_index=3)
    add_box_bm(bm_cc, (3.45, 2.60, 0.084), (4.05, 3.08, 0.56), bevel_r=0.012, mat_index=3)
    create_mesh_object(
        "Clean_InteriorCounter",
        bm_cc,
        [pal["wood_door"], pal["metal_white"], pal["alu_dark"], pal["pet_shelf_blue"]],
        col,
        uv_scale=1.2,
    )

    # 3 Hanging Promo Banners raised cleanly to fit 2.42m window (`20%` banner subtly visible inside!)
    banner_specs = [
        ("Clean_Banner_Pink", 7.12, 7.62, 1.28, 2.12, 0.00, 1.0 / 3.0),
        ("Clean_Banner_Yellow20", 4.18, 4.72, 1.24, 2.10, 1.0 / 3.0, 2.0 / 3.0),
        ("Clean_Banner_Blue", 5.88, 6.38, 1.32, 2.14, 2.0 / 3.0, 1.00),
    ]
    for bname, bx0, bx1, bz0, bz1, u0, u1 in banner_specs:
        add_box(f"{bname}_Rod", (bx0 - 0.02, 3.54, bz1), (bx1 + 0.02, 3.56, bz1 + 0.022), pal["metal_silver"], col)
        add_uv_quad(
            bname,
            [(bx1, 3.55, bz0), (bx0, 3.55, bz0), (bx0, 3.55, bz1), (bx1, 3.55, bz1)],
            [(u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0)],
            pal["clean_banner_atlas"],
            col,
        )

    # Round 3 Module 8: REAL 3D Sculpted Tailored Hanging Suits, Shirts & Overcoats on Wire Hangers (ZERO PVC pipes/boxes!)
    bm_gr = bmesh.new()
    # Main stainless garment rail & ceiling drop supports (Y = 2.15m, Z = 1.76m, X in [3.45, 7.80])
    add_cyl_bm(bm_gr, (3.45, 2.15, 1.76), (7.80, 2.15, 1.76), 0.014, 0.014, seg=12, mat_index=0)
    for sx in (3.55, 5.62, 7.70):
        add_cyl_bm(bm_gr, (sx, 2.15, 1.76), (sx, 2.15, 2.38), 0.011, 0.011, seg=10, mat_index=0)

    def _add_sculpted_garment(
        gx: float,
        gy: float,
        z_hook: float,
        garment_len: float,
        shoulder_w: float,
        thick: float,
        yaw_deg: float,
        mat_cloth: int,
        has_cover: bool,
    ) -> None:
        rot = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ").to_matrix()
        origin = Vector((gx, gy, z_hook))
        # Curved wire hanger hook + sloped triangular hanger shoulders
        p_neck = origin + Vector((0.0, 0.0, -0.095))
        p_sh_l = origin + rot @ Vector((0.0, -shoulder_w * 0.48, -0.175))
        p_sh_r = origin + rot @ Vector((0.0, +shoulder_w * 0.48, -0.175))
        add_cyl_bm(bm_gr, tuple(origin), tuple(p_neck), 0.003, 0.003, seg=6, mat_index=0)
        add_cyl_bm(bm_gr, tuple(p_neck), tuple(p_sh_l), 0.003, 0.003, seg=6, mat_index=0)
        add_cyl_bm(bm_gr, tuple(p_neck), tuple(p_sh_r), 0.003, 0.003, seg=6, mat_index=0)

        # Build 5-tier sculpted draped cloth torso (collar -> sloped shoulders -> chest -> tapered waist -> pleated hem!)
        # Profile along local Y (width) & X (thickness with subtle organic vertical cloth ripples)
        tiers = [
            # (dz_from_neck, half_w_frac, half_t_frac, wave_amp)
            (-0.015, 0.16, 0.46, 0.000),  # crisp tailored collar neck
            (-0.085, 0.50, 0.96, 0.004),  # padded curved suit/coat shoulders
            (-0.260, 0.46, 1.00, 0.007),  # chest/sleeves drape
            (-0.56 * garment_len, 0.43, 0.90, 0.010),  # gently tapered waist
            (-garment_len, 0.49, 0.84, 0.014),         # flared draped hem with soft folds!
        ]
        n_perim = 12
        rings_c = []
        for dz, wf, tf, wamp in tiers:
            r_v = []
            for k in range(n_perim):
                ang = 2.0 * math.pi * (k / float(n_perim))
                ly = math.cos(ang) * shoulder_w * wf
                # Subtle organic draped fabric pleat modulation along hem/torso
                pleat = wamp * math.sin(ang * 3.0)
                lx = math.sin(ang) * (thick * 0.5 * tf) + pleat
                wp = p_neck + rot @ Vector((lx, ly, dz))
                r_v.append(bm_gr.verts.new(wp))
            rings_c.append(r_v)
        for ti in range(len(rings_c) - 1):
            r0, r1 = rings_c[ti], rings_c[ti + 1]
            for k in range(n_perim):
                kn = (k + 1) % n_perim
                f = bm_gr.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
                f.material_index = mat_cloth
                f.smooth = True
        ft = bm_gr.faces.new(rings_c[0])
        ft.material_index = mat_cloth
        fb = bm_gr.faces.new(list(reversed(rings_c[-1])))
        fb.material_index = mat_cloth

        if has_cover:
            # Delicate semi-translucent tapered dry-cleaning garment dust cover draped over shoulders
            cov_tiers = [
                (-0.005, 0.19, 0.54),
                (-0.085, 0.54, 1.12),
                (-garment_len - 0.05, 0.54, 1.06),
            ]
            rings_v = []
            for dz, wf, tf in cov_tiers:
                rv = []
                for k in range(8):
                    ang = 2.0 * math.pi * (k / 8.0)
                    wp = p_neck + rot @ Vector((math.sin(ang) * thick * 0.5 * tf, math.cos(ang) * shoulder_w * wf, dz))
                    rv.append(bm_gr.verts.new(wp))
                rings_v.append(rv)
            for ti in range(len(rings_v) - 1):
                r0, r1 = rings_v[ti], rings_v[ti + 1]
                for k in range(8):
                    kn = (k + 1) % 8
                    f = bm_gr.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
                    f.material_index = 5
                    f.smooth = True

    rng_cl = random.Random(28308)
    for gi in range(20):
        gx = 3.56 + gi * (4.12 / 19.0)
        gy = 2.15 + rng_cl.uniform(-0.03, 0.03)
        g_len = rng_cl.uniform(0.66, 0.98)
        sh_w = rng_cl.uniform(0.38, 0.46)
        thk = rng_cl.uniform(0.065, 0.095)
        yaw = rng_cl.uniform(18.0, 38.0) * (1.0 if gi % 3 != 0 else -1.0)
        mi_inner = rng_cl.choice((1, 2, 3, 4))
        _add_sculpted_garment(gx, gy, 1.76, g_len, sh_w, thk, yaw, mi_inner, has_cover=(gi % 2 == 0))

    create_mesh_object(
        "Clean_GarmentRailAndClothes",
        bm_gr,
        [
            pal["metal_silver"],
            pal["clean_garment_white"],
            pal["clean_garment_blue"],
            pal["clean_garment_pink"],
            pal["clean_garment_navy"],
            pal["clean_garment_cover"],
        ],
        col,
        uv_scale=1.5,
    )

    # Street-Corner Lotto / Scratch-off Kiosk (`ANC_Street_Lotto` at X=+10.40, Y=+5.35 facing South 180°)
    lx0, lx1, ly0, ly1 = 9.55, 11.25, yn + 0.02, yn + 0.92
    add_box("Lotto_CounterBase", (lx0, ly0, 0.002), (lx1, ly1, 0.95), pal["stucco_cream"], col, bevel_r=0.010)
    add_box("Lotto_CounterTop", (lx0 - 0.03, ly0, 0.95), (lx1 + 0.03, ly1 + 0.08, 1.02), pal["metal_white"], col, bevel_r=0.006)
    add_box("Lotto_SideW", (lx0, ly0, 1.02), (lx0 + 0.12, ly1, 2.02), pal["metal_white"], col)
    add_box("Lotto_SideE", (lx1 - 0.12, ly0, 1.02), (lx1, ly1, 2.02), pal["metal_white"], col)
    add_box("Lotto_Back", (lx0 + 0.12, ly0, 1.02), (lx1 - 0.12, ly0 + 0.12, 2.02), pal["cleaning_interior"], col)
    add_box("Lotto_Window_Glass", (lx0 + 0.12, ly1 - 0.048, 1.02), (lx1 - 0.12, ly1 - 0.046, 2.02), pal["glass_shop"], col)
    _add_sign_panel(
        "Lotto_FasciaSign",
        "+Y",
        ly1 + 0.04,
        (lx0 - 0.04, lx1 + 0.04),
        (2.02, 2.48),
        0.92,
        pal["sign_lotto"],
        pal["metal_white"],
        col,
    )


def _add_3d_drink_item_bm(
    bm: bmesh.types.BMesh,
    uv0,
    uv1,
    cx: float,
    cy: float,
    z_base: float,
    drink_kind: str,
    height: float,
    radius: float,
    atlas_col: int,
    atlas_row: int,
    mat_label: int,
    mat_metal: int,
    mat_cap: int,
) -> None:
    """R5 #29: Sculpt diverse authentic 3D Japanese vending drinks (`pet_round`, `pet_square`, `pet_waist`, `can_tall`, `can_std`, `can_stubby`)!"""
    n_seg = 8 if drink_kind == "pet_square" else 14
    u0 = atlas_col * 0.25 + 0.015
    u1 = (atlas_col + 1) * 0.25 - 0.015
    v1 = 1.0 - atlas_row / 3.0 - 0.02
    v0 = 1.0 - (atlas_row + 1) / 3.0 + 0.02

    def _ring_xy(r_val: float, k: int) -> tuple[float, float]:
        ang = 2.0 * math.pi * k / n_seg + (math.pi * 0.125 if drink_kind == "pet_square" else 0.0)
        rx = math.cos(ang)
        ry = math.sin(ang)
        if drink_kind == "pet_square":
            # Superellipse rounded-square green tea bottle cross-section
            sx = math.copysign(abs(rx) ** 0.65, rx)
            sy = math.copysign(abs(ry) ** 0.65, ry)
            return cx + r_val * sx, cy + r_val * sy
        return cx + r_val * rx, cy + r_val * ry

    def _add_lathe_band(r_lo: float, r_hi: float, z_lo: float, z_hi: float, mat_i: int, map_uv: bool):
        ring_a = [bm.verts.new((*_ring_xy(r_lo, k), z_lo)) for k in range(n_seg)]
        ring_b = [bm.verts.new((*_ring_xy(r_hi, k), z_hi)) for k in range(n_seg)]
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            f = bm.faces.new((ring_a[k], ring_a[kn], ring_b[kn], ring_b[k]))
            f.material_index = mat_i
            f.smooth = True
            if map_uv:
                ua = u0 + ((k / float(n_seg) + 0.5) % 1.0) * (u1 - u0)
                ub = u0 + (((k + 1) / float(n_seg) + 0.5) % 1.0) * (u1 - u0)
                if ub < ua:
                    ub = u1
                for lp, uvc in zip(f.loops, [(ua, v0), (ub, v0), (ub, v1), (ua, v1)]):
                    lp[uv0].uv = uvc
                    lp[uv1].uv = uvc
            else:
                for lp in f.loops:
                    lp[uv0].uv = (0.5 * (u0 + u1), 0.5 * (v0 + v1))
                    lp[uv1].uv = (0.5 * (u0 + u1), 0.5 * (v0 + v1))
        return ring_a, ring_b

    if drink_kind.startswith("pet"):
        waist_r = radius * 0.84 if drink_kind == "pet_waist" else radius
        _add_lathe_band(radius * 0.92, radius, z_base, z_base + height * 0.14, mat_cap, False)
        _add_lathe_band(radius, waist_r, z_base + height * 0.14, z_base + height * 0.44, mat_label, True)
        _add_lathe_band(waist_r, radius, z_base + height * 0.44, z_base + height * 0.66, mat_label, True)
        _add_lathe_band(radius, radius * 0.64, z_base + height * 0.66, z_base + height * 0.79, mat_cap, False)
        _add_lathe_band(radius * 0.64, radius * 0.40, z_base + height * 0.79, z_base + height * 0.88, mat_cap, False)
        _add_lathe_band(radius * 0.44, radius * 0.44, z_base + height * 0.88, z_base + height * 0.91, mat_metal, False)
        _, r_top = _add_lathe_band(radius * 0.42, radius * 0.40, z_base + height * 0.91, z_base + height, mat_cap, False)
        ft = bm.faces.new(r_top)
        ft.material_index = mat_cap
    elif drink_kind == "bottle_can":
        # Wide-mouth aluminum hot cocoa / coffee bottle-can with screw cap
        _add_lathe_band(radius * 0.90, radius, z_base, z_base + 0.008, mat_metal, False)
        _add_lathe_band(radius, radius, z_base + 0.008, z_base + height * 0.74, mat_label, True)
        _add_lathe_band(radius, radius * 0.60, z_base + height * 0.74, z_base + height * 0.88, mat_metal, False)
        _, r_top = _add_lathe_band(radius * 0.60, radius * 0.58, z_base + height * 0.88, z_base + height, mat_cap, False)
        ft = bm.faces.new(r_top)
        ft.material_index = mat_cap
    else:
        # Standard / tall / stubby aluminum beverage can
        _add_lathe_band(radius * 0.88, radius, z_base, z_base + 0.008, mat_metal, False)
        _add_lathe_band(radius, radius, z_base + 0.008, z_base + height - 0.012, mat_label, True)
        _, r_top = _add_lathe_band(radius, radius * 0.84, z_base + height - 0.012, z_base + height, mat_metal, False)
        ft = bm.faces.new(r_top)
        ft.material_index = mat_metal
    for lp in ft.loops:
        lp[uv0].uv = (0.5, 0.5)
        lp[uv1].uv = (0.5, 0.5)


def build_west_alley_shops_and_entry(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> None:
    """Round 4 Axis 1: Full-scale 26m West alley with wide Kutsuya (12.6m) & wide Hon (12.7m),
    thin sloped blue bookshop awning + independent 4cm expansion gap to 283 Entrance canopy,
    standing red-glowing '本' ground lightbox (SHOE REPAIR deleted!), closer low green chalkboard,
    slender pale brick-pink 'Books DVD', 3D indoor bookshop shelves (zero night blowout!),
    and shifted zero-gap 283 Side Entrance + 3D 21-drink Vending Machine!
    """
    xw = C.X_W               # -3.053m (Rear 283 Entrance & Vending)
    x1f_w = C.CORNER_COL_X0  # -2.760m (Front Pet Shop Side + Kutsuya + Bookshop flush plane!)

    # =========================================================================
    # 1. R5 #8, #9, #25: KUTSUYA SHOE SHOP — Compressed Wide Sign (Z=2.96..4.22m),
    #    Bright Mustard-Yellow + Cream Striped Awning, & Panoramic Clear Shoe Showcase (ZERO prison bars!)
    # =========================================================================
    k_y0, k_y1 = C.KUTSU_Y0, C.KUTSU_Y1  # -11.350 .. +1.250
    _add_sign_panel(
        "Alley_KutsuyaSign",
        "-X",
        -3.340,
        (k_y0, k_y1),
        (2.960, 4.220),  # R5 #8: sleeker compressed vertical height matching 00018.jpg & uncovering 2F West glass!
        0.130,
        pal["sign_kutsuya"],
        pal["kutsuya_frame_dark"],
        col,
    )
    bm_kb = bmesh.new()
    for by_b in (-10.80, -7.80, -4.80, -1.80, 0.85):
        for bz_b in (3.16, 4.02):
            add_box_bm(bm_kb, (-3.210, by_b - 0.022, bz_b - 0.022), (-2.960, by_b + 0.022, bz_b + 0.022), mat_index=0)
    create_mesh_object("Alley_KutsuyaSignBrackets", bm_kb, [pal["kutsuya_frame_dark"]], col)

    # Wide Mustard-Yellow & Cream-White Striped Awning (~92cm projection) + soft scalloped front valance!
    bm_aw = bmesh.new()
    uv0 = bm_aw.loops.layers.uv.new("UVMap")
    uv1 = bm_aw.loops.layers.uv.new("LightmapUV")
    x_wall = x1f_w - 0.006
    x_front = x1f_w - 0.920
    z_top = 2.660
    z_fr = 2.185
    z_val_bot = z_fr - 0.165
    ay0, ay1 = k_y0, k_y1

    n_seg = 60
    dy = (ay1 - ay0) / n_seg
    thick = 0.018
    for i in range(n_seg):
        ya = ay0 + i * dy
        yb = ya + dy
        u_a = (i / n_seg) * 4.50
        u_b = ((i + 1) / n_seg) * 4.50
        sag_a = 0.010 * abs(math.sin(math.pi * i / 4.0))
        sag_b = 0.010 * abs(math.sin(math.pi * (i + 1) / 4.0))
        v0 = bm_aw.verts.new((x_wall, ya, z_top))
        v1 = bm_aw.verts.new((x_wall, yb, z_top))
        v2 = bm_aw.verts.new((x_front, yb, z_fr - sag_b))
        v3 = bm_aw.verts.new((x_front, ya, z_fr - sag_a))
        ft = bm_aw.faces.new((v0, v1, v2, v3))
        for lp, uvc in zip(ft.loops, [(u_a, 1.0), (u_b, 1.0), (u_b, 0.22), (u_a, 0.22)]):
            lp[uv0].uv = uvc
            lp[uv1].uv = uvc
        u0 = bm_aw.verts.new((x_wall, ya, z_top - thick))
        u1 = bm_aw.verts.new((x_wall, yb, z_top - thick))
        u2 = bm_aw.verts.new((x_front, yb, z_fr - sag_b - thick))
        u3 = bm_aw.verts.new((x_front, ya, z_fr - sag_a - thick))
        fb = bm_aw.faces.new((u3, u2, u1, u0))
        for lp, uvc in zip(fb.loops, [(u_a, 0.22), (u_b, 0.22), (u_b, 1.0), (u_a, 1.0)]):
            lp[uv0].uv = uvc
            lp[uv1].uv = uvc
        sc_a = 0.032 * (0.5 - 0.5 * math.cos(2.0 * math.pi * (i / 3.0)))
        sc_b = 0.032 * (0.5 - 0.5 * math.cos(2.0 * math.pi * ((i + 1) / 3.0)))
        vb0 = bm_aw.verts.new((x_front, ya, z_val_bot + sc_a))
        vb1 = bm_aw.verts.new((x_front, yb, z_val_bot + sc_b))
        fv = bm_aw.faces.new((v3, v2, vb1, vb0))
        for lp, uvc in zip(fv.loops, [(u_a, 0.22), (u_b, 0.22), (u_b, 0.0), (u_a, 0.0)]):
            lp[uv0].uv = uvc
            lp[uv1].uv = uvc
    for ey in (ay0, ay1):
        es0 = bm_aw.verts.new((x_wall, ey, z_top))
        es1 = bm_aw.verts.new((x_front, ey, z_fr))
        es2 = bm_aw.verts.new((x_wall, ey, z_fr))
        fe = bm_aw.faces.new((es0, es1, es2) if ey == ay1 else (es2, es1, es0))
        for lp in fe.loops:
            lp[uv0].uv = (0.5, 0.5)
            lp[uv1].uv = (0.5, 0.5)
    create_mesh_object("Alley_KutsuyaAwning", bm_aw, [pal["kutsuya_awning"]], col, preserve_uv0=True)

    # Slim Fine Metal Awning Support Arms (`r=0.008m`, delicate architectural look!)
    bm_ab = bmesh.new()
    for by_br in (ay1 - 0.04, -2.00, -5.05, -8.10, ay0 + 0.04):
        add_box_bm(bm_ab, (x_wall - 0.020, by_br - 0.010, z_fr - 0.36), (x_wall, by_br + 0.010, z_top - 0.02), mat_index=0)
        add_cyl_bm(bm_ab, (x_wall - 0.012, by_br, z_fr - 0.02), (x_front + 0.04, by_br, z_fr - 0.02), 0.008, 0.008, seg=8, mat_index=0)
        add_cyl_bm(bm_ab, (x_wall - 0.012, by_br, z_fr - 0.34), (x_front + 0.14, by_br, z_fr - 0.02), 0.007, 0.007, seg=8, mat_index=0)
    create_mesh_object("Alley_KutsuyaAwningBrackets", bm_ab, [pal["alu_dark"]], col)

    # R5 #25: PANORAMIC CLEAR SHOE SHOWCASE (DELETED the 7 thick prison bars!)
    # Ultra-slim 2.2cm champagne-bronze narrow frame + only 2 hair-thin glass seams + warm stepped wood risers + real sculpted 3D shoes!
    kw_y0, kw_y1 = -11.100, 0.920
    add_box("Alley_Kutsuya_Interior", (-1.85, kw_y0 - 0.10, 0.052), (-1.72, kw_y1 + 0.10, 2.25), pal["kutsuya_interior"], col)
    add_box("Alley_Kutsuya_WallN", (-2.56, kw_y1 + 0.02, 0.052), (-1.85, kw_y1 + 0.12, 2.25), pal["kutsuya_interior"], col)
    add_box("Alley_Kutsuya_WallS", (-2.56, kw_y0 - 0.12, 0.052), (-1.85, kw_y0 - 0.02, 2.25), pal["kutsuya_interior"], col)
    add_box("Alley_Kutsuya_Sill", (x1f_w - 0.030, kw_y0, 0.002), (x1f_w + 0.16, kw_y1, 0.560), pal["wood_door"], col, bevel_r=0.005)
    bm_kf = bmesh.new()
    # Ultra-slim champagne-bronze perimeter bezel (2.4cm top/bottom, 2.2cm end stiles, only 2 ultra-thin 1.6cm glass joiners!)
    add_box_bm(bm_kf, (x1f_w - 0.008, kw_y0, 2.054), (x1f_w + 0.052, kw_y1, 2.080), bevel_r=0.002, mat_index=0)
    add_box_bm(bm_kf, (x1f_w - 0.008, kw_y0, 0.560), (x1f_w + 0.052, kw_y1, 0.586), bevel_r=0.002, mat_index=0)
    add_box_bm(bm_kf, (x1f_w - 0.008, kw_y0, 0.586), (x1f_w + 0.052, kw_y0 + 0.024, 2.054), bevel_r=0.002, mat_index=0)
    add_box_bm(bm_kf, (x1f_w - 0.008, kw_y1 - 0.024, 0.586), (x1f_w + 0.052, kw_y1, 2.054), bevel_r=0.002, mat_index=0)
    for my_slim in (-3.100, -7.100):
        add_box_bm(bm_kf, (x1f_w + 0.010, my_slim - 0.008, 0.586), (x1f_w + 0.048, my_slim + 0.008, 2.054), mat_index=0)
    create_mesh_object("Alley_Kutsuya_WoodFrame", bm_kf, [pal["kutsuya_champagne_trim"]], col)
    add_box("Alley_Kutsuya_Glass", (x1f_w + 0.028, kw_y0 + 0.024, 0.586), (x1f_w + 0.030, kw_y1 - 0.024, 2.054), pal["glass_shop"], col)

    # Warm-lit 3-Tier Stepped Wood Showcase Racks + Real Sculpted 3D Pairs of Shoes (Oxfords, Sneakers, Boots!)
    bm_shk = bmesh.new()
    # Mats: 0=wood_door (stepped shelves), 1=pet_shelf_cream (white soles & shoe display stands),
    #       2=lightbox_coffee_brown (leather dress shoes), 3=alu_dark (black loafers/boots),
    #       4=pet_shelf_blue (navy sneakers), 5=hon_red_frame (burgundy/red sneakers), 6=petshop_ceil_lamp (warm strip)
    for tier_i, tz in enumerate((0.64, 1.02, 1.40)):
        tx0 = -2.56 + tier_i * 0.14
        # Stepped wooden shelf slab + front brass lip + soft recessed warm display strip along underside
        add_box_bm(bm_shk, (tx0, kw_y0 + 0.10, tz), (tx0 + 0.34, kw_y1 - 0.10, tz + 0.028), bevel_r=0.003, mat_index=0)
        add_box_bm(bm_shk, (tx0 + 0.02, kw_y0 + 0.14, tz - 0.010), (tx0 + 0.04, kw_y1 - 0.14, tz), mat_index=6)
        sy_s = kw_y0 + 0.24
        si = 0
        while sy_s < kw_y1 - 0.38:
            shoe_mat = (2, 3, 4, 5, 2, 1)[(si + tier_i * 2) % 6]
            is_boot = ((si + tier_i) % 5 == 0)
            is_sneaker = ((si + tier_i) % 3 == 1)
            sole_m = 1 if is_sneaker else 3
            for pair_i, dy_p in enumerate((0.0, 0.125)):
                sy_c = sy_s + dy_p
                # Angled slightly so hero camera & corner_wide see both profile & toe cap!
                sx_heel = tx0 + 0.26
                sx_toe = tx0 + 0.04
                z_s0 = tz + 0.028
                # Sculpted sole + heel block
                add_box_bm(bm_shk, (sx_toe, sy_c, z_s0), (sx_heel, sy_c + 0.088, z_s0 + 0.022), bevel_r=0.006, mat_index=sole_m)
                if not is_sneaker:
                    add_box_bm(bm_shk, (sx_heel - 0.065, sy_c + 0.004, z_s0 - 0.001), (sx_heel, sy_c + 0.084, z_s0 + 0.036), bevel_r=0.003, mat_index=3)
                # Sculpted vamp/toe box (lower rounded front)
                add_box_bm(bm_shk, (sx_toe + 0.005, sy_c + 0.006, z_s0 + 0.020), (sx_toe + 0.125, sy_c + 0.082, z_s0 + 0.064), bevel_r=0.016, mat_index=shoe_mat)
                # Quarter / ankle collar (taller for boots!)
                h_col = 0.155 if is_boot else (0.095 if is_sneaker else 0.084)
                add_box_bm(bm_shk, (sx_toe + 0.105, sy_c + 0.006, z_s0 + 0.022), (sx_heel - 0.006, sy_c + 0.082, z_s0 + h_col), bevel_r=0.012, mat_index=shoe_mat)
                # Tongue / lace accent
                add_box_bm(bm_shk, (sx_toe + 0.085, sy_c + 0.022, z_s0 + 0.058), (sx_toe + 0.135, sy_c + 0.066, z_s0 + h_col + 0.010), bevel_r=0.006, mat_index=1 if is_sneaker else shoe_mat)
            sy_s += 0.44
            si += 1
    create_mesh_object(
        "Alley_Kutsuya_ShoeDisplays",
        bm_shk,
        [pal["wood_door"], pal["pet_shelf_cream"], pal["lightbox_coffee_brown"], pal["alu_dark"], pal["pet_shelf_blue"], pal["hon_red_frame"], pal["petshop_ceil_lamp"]],
        col,
        uv_scale=1.5,
    )

    # R5 #10: Slim Tall Double-Sided Ground '本' Standing Lightbox (W=31cm, D=16cm, bronze metal frame + warm ivory panel + vermilion '本')
    hl_cx, hl_cy = -3.120, -11.350
    hl_hw, hl_hd = 0.155, 0.080   # slimmed from 45x22cm -> sleek 31x16cm matching 00018.jpg x=865..884!
    bm_hl = bmesh.new()
    # Mats: 0 = kutsuya_frame_dark (antique dark bronze frame), 1 = alu_dark (feet)
    for dx_l in (-0.115, 0.115):
        add_box_bm(bm_hl, (hl_cx + dx_l - 0.018, hl_cy - 0.10, 0.002), (hl_cx + dx_l + 0.018, hl_cy + 0.10, 0.042), bevel_r=0.003, mat_index=1)
        add_cyl_bm(bm_hl, (hl_cx + dx_l, hl_cy, 0.042), (hl_cx + dx_l, hl_cy, 0.120), 0.014, 0.014, seg=10, mat_index=0)
    add_box_bm(bm_hl, (hl_cx - hl_hw, hl_cy - hl_hd, 0.120), (hl_cx + hl_hw, hl_cy + hl_hd, 1.060), bevel_r=0.006, mat_index=0)
    create_mesh_object("Prop_Alley_HonRedLightbox", bm_hl, [pal["kutsuya_frame_dark"], pal["alu_dark"]], col)
    add_uv_quad(
        "Prop_Alley_HonRedLightbox_FaceN",
        [
            (hl_cx + hl_hw - 0.014, hl_cy + hl_hd + 0.003, 0.145),
            (hl_cx - hl_hw + 0.014, hl_cy + hl_hd + 0.003, 0.145),
            (hl_cx - hl_hw + 0.014, hl_cy + hl_hd + 0.003, 1.035),
            (hl_cx + hl_hw - 0.014, hl_cy + hl_hd + 0.003, 1.035),
        ],
        [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
        pal["sign_hon_red_stand"],
        col,
    )
    add_uv_quad(
        "Prop_Alley_HonRedLightbox_FaceW",
        [
            (hl_cx - hl_hw - 0.003, hl_cy + hl_hd - 0.014, 0.145),
            (hl_cx - hl_hw - 0.003, hl_cy - hl_hd + 0.014, 0.145),
            (hl_cx - hl_hw - 0.003, hl_cy - hl_hd + 0.014, 1.035),
            (hl_cx - hl_hw - 0.003, hl_cy + hl_hd - 0.014, 1.035),
        ],
        [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
        pal["sign_hon_red_stand"],
        col,
    )

    # =========================================================================
    # 2. SOUTH NEIGHBOR BOOKSHOP ('本' 12.7m full-bleed x=885..936 + Thin Sloped Blue Awning + 3D Interior Shelves!)
    # =========================================================================
    bk_y0, bk_y1 = C.BOOK_Y0, C.BOOK_Y1  # -24.100 .. -11.400
    _add_sign_panel(
        "Alley_BookHonSign",
        "-X",
        -3.330,
        (bk_y0, bk_y1),
        (2.890, 4.440),
        0.140,
        pal["sign_book_hon"],
        pal["alu_dark"],
        col,
    )
    # Round 4 Axis 1.2.2 & 1.2.4: THIN SLOPED Blue-Teal Canopy (14cm slim sloped sheet + independent end-cap plates,
    # stops cleanly at Y=-24.100 leaving exact 4.0cm architectural expansion gap before Entry283 Canopy at Y=-24.140!)
    bm_ba = bmesh.new()
    # Cross-section sloping cleanly from wall (x1f_w-0.006, Z=2.64) down to front lip (x1f_w-0.86, Z=2.26), vertical lip 14cm!
    ba_xz = [
        (x1f_w - 0.006, 2.500),
        (x1f_w - 0.006, 2.640),
        (x1f_w - 0.860, 2.380),
        (x1f_w - 0.860, 2.240),
    ]
    vs_ba = [bm_ba.verts.new((px, bk_y0, pz)) for px, pz in ba_xz]
    vn_ba = [bm_ba.verts.new((px, bk_y1, pz)) for px, pz in ba_xz]
    bm_ba.faces.new(vs_ba)
    bm_ba.faces.new(list(reversed(vn_ba)))
    for i_b in range(4):
        j_b = (i_b + 1) % 4
        bm_ba.faces.new((vs_ba[i_b], vn_ba[i_b], vn_ba[j_b], vs_ba[j_b]))
    # Crisp 2cm dark end-cap edge trim on south end facing 4cm expansion joint!
    add_box_bm(bm_ba, (x1f_w - 0.865, bk_y0 - 0.004, 2.238), (x1f_w - 0.004, bk_y0 + 0.018, 2.644), mat_index=1)
    create_mesh_object("Alley_BookAwning", bm_ba, [pal["book_awning_blue"], pal["alu_dark"]], col, uv_scale=0.5)

    # Round 4 Axis 1.2.4 micro-defect #5: REAL 3D Bookshop Interior Room with Wooden Bookshelves + Book Silhouettes + Baffled Lamp!
    # Completely eliminates the flat blown-out yellow-white rectangle in ext283_west_entry_night.png!
    add_box("Alley_Book_Interior", (-1.15, bk_y0 + 0.05, 0.052), (-1.02, bk_y1 - 0.05, 2.48), pal["bookshop_interior"], col)
    add_box("Alley_Book_InteriorCeil", (-2.58, bk_y0 + 0.05, 2.38), (-1.15, bk_y1 - 0.05, 2.48), pal["bookshop_interior"], col)
    add_box("Alley_Book_InteriorFloor", (-2.58, bk_y0 + 0.05, 0.052), (-1.15, bk_y1 - 0.05, 0.090), pal["petshop_floor"], col)
    add_box("Alley_Book_InteriorWallS", (-2.58, bk_y0 + 0.04, 0.052), (-1.15, bk_y0 + 0.14, 2.42), pal["bookshop_interior"], col)
    bm_ish = bmesh.new()
    # Mats: 0=wood_door (bookshelves), 1=pet_shelf_blue, 2=pet_shelf_cream, 3=pet_shelf_pink, 4=alu_dark (lamp baffle)
    # Tall indoor back wooden bookcase along X in [-1.52, -1.16] + mid-room display gondola along X in [-2.12, -1.80]!
    for sx_c, sy_a, sy_b, z_top_s in ((-1.34, bk_y0 + 0.18, bk_y1 - 0.25, 2.20), (-1.96, bk_y0 + 0.45, bk_y0 + 4.80, 1.48)):
        add_box_bm(bm_ish, (sx_c - 0.16, sy_a, 0.090), (sx_c + 0.16, sy_a + 0.04, z_top_s), mat_index=0)
        add_box_bm(bm_ish, (sx_c - 0.16, sy_b - 0.04, 0.090), (sx_c + 0.16, sy_b, z_top_s), mat_index=0)
        # Vertical bay dividers every ~1.2m
        sy_d = sy_a + 1.20
        while sy_d < sy_b - 0.60:
            add_box_bm(bm_ish, (sx_c - 0.16, sy_d - 0.018, 0.090), (sx_c + 0.16, sy_d + 0.018, z_top_s), mat_index=0)
            sy_d += 1.20
        # Horizontal shelves + R5 #26 dense individual colorful lined-up book spines (NOT big blocky chunks!)
        rng_ib = random.Random(int(abs(sx_c) * 1000))
        sz_s = 0.20
        while sz_s < z_top_s - 0.18:
            add_box_bm(bm_ish, (sx_c - 0.16, sy_a, sz_s), (sx_c + 0.16, sy_b, sz_s + 0.028), mat_index=0)
            by_i = sy_a + 0.06
            while by_i < sy_b - 0.12:
                # Near west_entry (Y < -20.5) pack crisp individual thin book spines (2.2..4.4cm)!
                blk_w = rng_ib.uniform(0.024, 0.048) if by_i < -20.5 else rng_ib.uniform(0.10, 0.22)
                blk_h = rng_ib.uniform(0.17, 0.26)
                blk_d = rng_ib.uniform(0.00, 0.03)
                mi_b = rng_ib.choice((1, 2, 3, 4, 5, 6))
                add_box_bm(bm_ish, (sx_c - 0.14 + blk_d, by_i, sz_s + 0.028), (sx_c + 0.10, by_i + blk_w, sz_s + 0.028 + blk_h), mat_index=mi_b)
                by_i += blk_w + (0.004 if by_i < -20.5 else 0.015)
            sz_s += 0.34
    # Ceiling dark metallic linear light baffle strip near window top (eliminates ceiling wash blowout!)
    add_box_bm(bm_ish, (-2.38, bk_y0 + 0.25, 2.26), (-2.12, bk_y0 + 4.50, 2.38), mat_index=4)
    create_mesh_object(
        "Alley_Book_InteriorShelves",
        bm_ish,
        [pal["wood_door"], pal["pet_shelf_blue"], pal["pet_shelf_cream"], pal["pet_shelf_pink"], pal["alu_dark"], pal["hon_red_frame"], pal["utility_teal"]],
        col,
        uv_scale=1.2,
    )
    add_box("Alley_Book_Glass", (x1f_w + 0.038, -23.88, 0.060), (x1f_w + 0.040, -11.67, 2.080), pal["glass_shop"], col)

    # Full-Length 75° Tilted 4-Tier Wrought-Iron Outdoor Book/Magazine Racks spanning Y in [-23.92, -12.60]!
    # Visible BOTH in Cam_Ext_Hero_00018 (x=882..925) AND on left edge of Cam_Ext_WestEntry (Y=-23.92..-21.5)!
    bm_rack = bmesh.new()
    br_y0, br_y1 = -23.92, -12.80
    x_bot_front = x1f_w - 0.42
    x_bot_back = x1f_w - 0.08
    n_bays_r = 12
    for bi_r in range(n_bays_r + 1):
        sy_r = br_y0 + bi_r * ((br_y1 - br_y0) / n_bays_r)
        add_cyl_bm(bm_rack, (x_bot_front, sy_r, 0.004), (x_bot_front + 0.34, sy_r, 1.38), 0.010, 0.010, seg=8, mat_index=0)
        add_cyl_bm(bm_rack, (x_bot_back, sy_r, 0.004), (x_bot_back, sy_r, 1.38), 0.010, 0.010, seg=8, mat_index=0)
        add_cyl_bm(bm_rack, (x_bot_front, sy_r, 0.08), (x_bot_back, sy_r, 0.08), 0.009, 0.009, seg=8, mat_index=0)
        add_cyl_bm(bm_rack, (x_bot_front + 0.34, sy_r, 1.38), (x_bot_back, sy_r, 1.38), 0.009, 0.009, seg=8, mat_index=0)
    tier_zs_br = (0.16, 0.49, 0.82, 1.15)
    for ti, tz in enumerate(tier_zs_br):
        x_f = x_bot_front + (tz / 1.38) * 0.34
        add_box_bm(bm_rack, (x_f - 0.01, br_y0, tz), (x_f + 0.13, br_y1, tz + 0.014), bevel_r=0.002, mat_index=0)
        add_cyl_bm(bm_rack, (x_f - 0.014, br_y0, tz + 0.025), (x_f - 0.014, br_y1, tz + 0.025), 0.005, 0.005, seg=6, mat_index=0)
        add_cyl_bm(bm_rack, (x_f + 0.012, br_y0, tz + 0.105), (x_f + 0.012, br_y1, tz + 0.105), 0.004, 0.004, seg=6, mat_index=0)
        add_cyl_bm(bm_rack, (x_f + 0.125, br_y0, tz + 0.14), (x_f + 0.125, br_y1, tz + 0.14), 0.004, 0.004, seg=6, mat_index=0)
    create_mesh_object("Prop_Bookshop_OutdoorShelf", bm_rack, [pal["alu_dark"]], col)

    # Stock all 4 tiers across full outdoor bookshop shelf with thin individual colorful magazines & paperbacks!
    bm_bk = bmesh.new()
    uv0_b = bm_bk.loops.layers.uv.new("UVMap")
    uv1_b = bm_bk.loops.layers.uv.new("LightmapUV")
    rng_bk = random.Random(3011)
    tilt_rad = math.radians(-15.0)
    rot_tilt = Euler((0.0, tilt_rad, 0.0), "XYZ").to_matrix()
    for ti, tz in enumerate(tier_zs_br):
        x_f = x_bot_front + (tz / 1.38) * 0.34
        cy_b = br_y0 + 0.08
        b_idx = 0
        while cy_b < br_y1 - 0.22:
            b_thick = rng_bk.uniform(0.013, 0.018)
            b_w = rng_bk.uniform(0.175, 0.210)
            b_h = rng_bk.uniform(0.225, 0.275)
            # Double-stack near Cam_Ext_WestEntry (Y < -20.5) for ultra-rich closeup depth, single-stack further north!
            n_layers = 2 if cy_b < -20.5 else 1
            for layer_i in range(n_layers):
                ox = x_f + 0.015 + layer_i * (b_thick + 0.012)
                oy = cy_b + 0.5 * b_w + rng_bk.uniform(-0.005, 0.005)
                oz = tz + 0.016
                c_idx = (ti * 5 + b_idx + layer_i * 3) % 12
                ac, ar = c_idx % 4, c_idx // 4
                u0 = ac * 0.25 + 0.01
                u1 = (ac + 1) * 0.25 - 0.01
                v1 = 1.0 - ar / 3.0 - 0.01
                v0 = 1.0 - (ar + 1) / 3.0 + 0.01
                base_v = Vector((ox, oy, oz))
                pts_loc = [
                    (0.0, -0.5 * b_w, 0.0), (0.0, +0.5 * b_w, 0.0), (0.0, +0.5 * b_w, b_h), (0.0, -0.5 * b_w, b_h),
                    (b_thick, -0.5 * b_w, 0.0), (b_thick, +0.5 * b_w, 0.0), (b_thick, +0.5 * b_w, b_h), (b_thick, -0.5 * b_w, b_h),
                ]
                bv = [bm_bk.verts.new(base_v + rot_tilt @ Vector(p)) for p in pts_loc]
                f_cov = bm_bk.faces.new((bv[1], bv[0], bv[3], bv[2]))
                f_cov.material_index = 0
                for lp, uvc in zip(f_cov.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                    lp[uv0_b].uv = uvc
                    lp[uv1_b].uv = uvc
                f_sp = bm_bk.faces.new((bv[5], bv[1], bv[2], bv[6]))
                f_sp.material_index = 0
                for lp, uvc in zip(f_sp.loops, [(u0, v0), (u0 + 0.02, v0), (u0 + 0.02, v1), (u0, v1)]):
                    lp[uv0_b].uv = uvc
                    lp[uv1_b].uv = uvc
                for f_idx, mi in (((4, 5, 6, 7), 0), ((0, 4, 7, 3), 1), ((3, 2, 6, 7), 1), ((0, 1, 5, 4), 1)):
                    f_e = bm_bk.faces.new([bv[k] for k in f_idx])
                    f_e.material_index = mi
                    for lp in f_e.loops:
                        lp[uv0_b].uv = (u0 + 0.02, v0 + 0.02)
                        lp[uv1_b].uv = (u0 + 0.02, v0 + 0.02)
            cy_b += b_w + rng_bk.uniform(0.018, 0.036)
            b_idx += 1
    create_mesh_object(
        "Prop_Bookshop_Books3D",
        bm_bk,
        [pal["book_covers_atlas"], pal["metal_white"]],
        col,
        preserve_uv0=True,
    )

    # R5 #27 & #12: Relocated Books/DVD vertical blade sign onto Surr_Sneakers NW corner (Y=-29.55, 100% clear of west_entry!)
    # with thick beveled metal surround & proper bolted steel wall-flange brackets anchored solidly to Surr_Sneakers pier!
    _add_sign_panel(
        "Prop_BooksDVD_VertSign",
        "+Y",
        -29.550,
        (-3.920, -3.610),
        (1.620, 3.740),
        0.150,
        pal["sign_books_dvd"],
        pal["hon_red_frame"],
        col,
        bezel_w=0.018,
        bezel_proj=0.014,
    )
    bm_bb = bmesh.new()
    for bz in (1.92, 3.42):
        # Bolted wall mounting flange plate flush on Surr_Sneakers X=-3.55 + twin steel cantilever arms
        add_box_bm(bm_bb, (-3.562, -29.74, bz - 0.065), (-3.545, -29.52, bz + 0.065), bevel_r=0.003, mat_index=0)
        add_box_bm(bm_bb, (-3.615, -29.66, bz - 0.022), (-3.550, -29.59, bz + 0.022), bevel_r=0.003, mat_index=0)
    create_mesh_object("Prop_BooksDVD_Brackets", bm_bb, [pal["alu_dark"]], col)

    # R5 #11: Warm wood-framed chalkboard stand (`#4E7466` muted chalk surface + cream handwritten menu!)
    bm_cs = bmesh.new()
    cs_cx, cs_cy = -3.55, -19.20
    for dx_c in (-0.29, 0.29):
        add_cyl_bm(bm_cs, (cs_cx + dx_c, cs_cy + 0.14, 0.002), (cs_cx + dx_c, cs_cy + 0.01, 1.08), 0.018, 0.018, seg=8, mat_index=0)
        add_cyl_bm(bm_cs, (cs_cx + dx_c, cs_cy - 0.14, 0.002), (cs_cx + dx_c, cs_cy - 0.01, 1.08), 0.018, 0.018, seg=8, mat_index=0)
    add_box_bm(bm_cs, (cs_cx - 0.31, cs_cy - 0.02, 1.05), (cs_cx + 0.31, cs_cy + 0.02, 1.09), bevel_r=0.004, mat_index=0)
    add_box_bm(bm_cs, (cs_cx - 0.28, cs_cy - 0.02, 0.16), (cs_cx + 0.28, cs_cy + 0.03, 1.05), mat_index=0)
    create_mesh_object("Prop_Bookshop_DarkStand", bm_cs, [pal["wood_door"]], col)
    add_uv_quad(
        "Prop_Bookshop_DarkStand_Face",
        [
            (cs_cx + 0.27, cs_cy + 0.135, 0.17),
            (cs_cx - 0.27, cs_cy + 0.135, 0.17),
            (cs_cx - 0.27, cs_cy + 0.045, 1.04),
            (cs_cx + 0.27, cs_cy + 0.045, 1.04),
        ],
        [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
        pal["sign_book_chalk_stand"],
        col,
    )

    # =========================================================================
    # 3. R5 #28: 283 1F WEST ALLEY ENTRANCE WITH REAL 2.6m DEEP INTERIOR STAIRWELL FOYER!
    #    - Punched door opening into a real dark-recessed indoor foyer with 6 staircase treads,
    #      brushed-steel handrail, warm floor bounce light & aligned standard-height hydraulic door closer!
    # =========================================================================
    ey0, ey1 = C.ENTRY283_Y0, C.ENTRY283_Y1  # -26.350 .. -24.150
    dy0, dy1 = ey0 + 0.58, ey1 - 0.52        # -25.77 .. -24.67 (1.10m door!)
    # Punched alcove back wall framing the door (leaves real clear pass-through into interior stairwell foyer!)
    add_box("Entry283_BackWall_N", (-2.16, dy1 + 0.04, 0.050), (-1.92, ey1, 2.840), pal["stucco_cream"], col)
    add_box("Entry283_BackWall_S", (-2.16, ey0, 0.050), (-1.92, dy0 - 0.04, 2.840), pal["stucco_cream"], col)
    add_box("Entry283_BackWall_Top", (-2.16, dy0 - 0.04, 2.305), (-1.92, dy1 + 0.04, 2.840), pal["stucco_cream"], col)
    # R5 #28: Real 2.6m-deep indoor 283 stairwell foyer behind door glass (`X in [-2.12, +0.52]`)!
    bm_foy = bmesh.new()
    # Mats: 0=stucco_cream (inner stairwell walls/ceil), 1=curb_granite (foyer tiles & treads), 2=wood_door (stair nosing/rail), 3=entry_stainless (handrail), 4=entry_porch_acrylic (warm indoor sconce)
    add_box_bm(bm_foy, (-2.12, ey0 - 0.05, 0.030), (0.52, ey1 + 0.05, 0.068), mat_index=1)         # foyer tile floor
    add_box_bm(bm_foy, (0.44, ey0 - 0.05, 0.050), (0.56, ey1 + 0.05, 2.840), mat_index=0)          # deep back wall (+2.6m!)
    add_box_bm(bm_foy, (-2.12, ey1 - 0.04, 0.050), (0.52, ey1 + 0.08, 2.840), mat_index=0)         # north inner stairwell wall
    add_box_bm(bm_foy, (-2.12, ey0 - 0.08, 0.050), (0.52, ey0 + 0.04, 2.840), mat_index=0)         # south inner stairwell wall
    add_box_bm(bm_foy, (-2.12, ey0 - 0.05, 2.740), (0.52, ey1 + 0.05, 2.860), mat_index=0)         # foyer ceiling
    # 7 ascending concrete/wood staircase treads leading up to 283 Production 2F office (`X = -1.25 -> +0.44`)!
    for st_i in range(7):
        sx0 = -1.25 + st_i * 0.24
        sz_top = 0.24 + st_i * 0.19
        add_box_bm(bm_foy, (sx0, dy0 - 0.06, 0.068), (sx0 + 0.25, dy1 + 0.06, sz_top), mat_index=1)
        add_box_bm(bm_foy, (sx0 - 0.010, dy0 - 0.06, sz_top - 0.028), (sx0 + 0.245, dy1 + 0.06, sz_top + 0.008), bevel_r=0.003, mat_index=2)
    # Brushed-steel wall handrail ascending along interior stairwell north wall + glowing warm interior foyer wall lamp!
    add_cyl_bm(bm_foy, (-1.20, ey1 - 0.10, 0.96), (0.36, ey1 - 0.10, 2.18), 0.018, 0.018, seg=12, mat_index=3)
    for rx_p, rz_p in ((-1.05, 1.08), (-0.30, 1.66), (0.28, 2.11)):
        add_cyl_bm(bm_foy, (rx_p, ey1 - 0.10, rz_p), (rx_p, ey1 - 0.03, rz_p), 0.009, 0.009, seg=8, mat_index=3)
    # Warm low footlight & mid-stair indoor wall sconce casting gentle welcoming depth reflection through door glass!
    add_box_bm(bm_foy, (-1.65, ey0 + 0.04, 0.26), (-1.42, ey0 + 0.08, 0.42), bevel_r=0.004, mat_index=4)
    add_box_bm(bm_foy, (-0.15, ey1 - 0.10, 1.72), (0.08, ey1 - 0.04, 1.94), bevel_r=0.006, mat_index=4)
    create_mesh_object(
        "Entry283_InteriorFoyer",
        bm_foy,
        [pal["stucco_cream"], pal["curb_granite"], pal["wood_door"], pal["entry_stainless"], pal["entry_porch_acrylic"]],
        col,
        uv_scale=0.5,
    )

    add_box("Entry283_WallN", (xw, ey1 - 0.320, -0.050), (-2.14, ey1, 2.650), pal["stucco_cream"], col)
    add_box("Entry283_WallS", (xw, ey0, -0.050), (-2.14, ey0 + 0.300, 2.650), pal["stucco_cream"], col)
    add_box("Entry283_Ceil", (xw + 0.004, ey0, 2.580), (-1.92, ey1 - 0.002, 2.840), pal["stucco_cream"], col)
    # Deep blue-gray architectural canopy leaving exact 4.0cm expansion gap from Bookshop awning (ey1+0.01 = -24.140 vs -24.100!)
    add_box("Entry283_Canopy", (xw - 0.60, ey0 - 0.06, 2.580), (xw + 0.04, ey1 + 0.010, 2.750), pal["alu_dark"], col, bevel_r=0.008)
    add_box("Entry283_CanopyEndCapN", (xw - 0.610, ey1 - 0.006, 2.578), (xw + 0.02, ey1 + 0.014, 2.755), pal["alu_warm_gray"], col, bevel_r=0.002)
    add_box("Entry283_CanopyDripLip", (xw - 0.615, ey0 - 0.07, 2.725), (xw + 0.02, ey1 + 0.014, 2.762), pal["metal_silver"], col, bevel_r=0.003)
    # Welcoming granite entry step embedded solidly into sidewalk (Z_min = -0.04 -> ZERO floating gap!)
    add_box("Entry283_Step", (-3.36, ey0 + 0.02, -0.040), (-1.92, ey1 + 0.010, 0.052), pal["curb_granite"], col, bevel_r=0.005)

    # Ø22.0cm x H9.5cm Flattened Rounded Frosted-Acrylic Flush Ceiling Light + Silver-Gray Flange
    bm_cl = bmesh.new()
    cl_x, cl_y, cl_z_top = -2.58, ey1 - 1.08, 2.580
    add_cyl_bm(bm_cl, (cl_x, cl_y, cl_z_top - 0.018), (cl_x, cl_y, cl_z_top), 0.116, 0.118, seg=28, mat_index=0)
    r_ac = 0.110
    h_ac = 0.077
    z_base_ac = cl_z_top - 0.018
    for ri in range(7):
        a0 = (math.pi * 0.5) * (ri / 7.0)
        a1 = (math.pi * 0.5) * ((ri + 1) / 7.0)
        za = z_base_ac - h_ac * math.sin(a0)
        zb = z_base_ac - h_ac * math.sin(a1)
        ra = max(0.012, r_ac * (math.cos(a0) ** 0.72))
        rb = max(0.008, r_ac * (math.cos(a1) ** 0.72))
        add_cyl_bm(bm_cl, (cl_x, cl_y, zb), (cl_x, cl_y, za), rb, ra, seg=28, mat_index=1, cap_ends=(ri == 6))
    create_mesh_object("Entry283_PorchLamp", bm_cl, [pal["entry_lamp_flange"], pal["entry_porch_acrylic"]], col)

    # Full Realistic Entrance Door Assembly shifted cleanly with ey0/ey1!
    dx = -2.18
    dy0, dy1 = ey0 + 0.58, ey1 - 0.52  # -25.77 .. -24.67 (1.10m door!)
    dz0, dz1 = 0.052, 2.260
    bm_dr_all = bmesh.new()
    # Mats: 0 = entry_door_frame (#3B312E), 1 = wood_door, 2 = entry_stainless (#B8C0C6), 3 = chrome_lamp, 4 = alu_dark
    # 1) 12.0cm x H1.5cm Brushed Stainless Steel Threshold Strip (#B8C0C6)
    add_box_bm(bm_dr_all, (dx - 0.060, dy0 - 0.045, dz0), (dx + 0.060, dy1 + 0.045, dz0 + 0.015), bevel_r=0.003, mat_index=2)
    # 2) 4.5cm x 6.0cm Stepped Rabbeted Dark-Brown Aluminum Door Frame (#3B312E)
    add_box_bm(bm_dr_all, (dx - 0.032, dy0 - 0.045, dz1), (dx + 0.028, dy1 + 0.045, dz1 + 0.048), bevel_r=0.003, mat_index=0)
    add_box_bm(bm_dr_all, (dx - 0.032, dy1, dz0 + 0.015), (dx + 0.028, dy1 + 0.045, dz1), bevel_r=0.003, mat_index=0)
    add_box_bm(bm_dr_all, (dx - 0.032, dy0 - 0.045, dz0 + 0.015), (dx + 0.028, dy0, dz1), bevel_r=0.003, mat_index=0)
    # Recessed door stop rabbet bead inside outer frame
    add_box_bm(bm_dr_all, (dx + 0.010, dy0, dz1 - 0.016), (dx + 0.026, dy1, dz1), mat_index=0)
    add_box_bm(bm_dr_all, (dx + 0.010, dy1 - 0.016, dz0 + 0.015), (dx + 0.026, dy1, dz1 - 0.016), mat_index=0)
    add_box_bm(bm_dr_all, (dx + 0.010, dy0, dz0 + 0.015), (dx + 0.026, dy0 + 0.016, dz1 - 0.016), mat_index=0)
    # 3) Beveled Door Leaf (lower solid panel + upper glass glazing surround + kickplate band)
    add_box_bm(bm_dr_all, (dx - 0.022, dy0 + 0.004, dz0 + 0.018), (dx + 0.018, dy1 - 0.004, 0.940), bevel_r=0.004, mat_index=1)
    add_box_bm(bm_dr_all, (dx - 0.024, dy0 + 0.006, dz0 + 0.022), (dx - 0.020, dy1 - 0.006, 0.160), bevel_r=0.001, mat_index=2)  # bottom kickplate
    add_box_bm(bm_dr_all, (dx - 0.022, dy0 + 0.004, 2.110), (dx + 0.018, dy1 - 0.004, dz1 - 0.004), bevel_r=0.003, mat_index=1)
    add_box_bm(bm_dr_all, (dx - 0.022, dy1 - 0.125, 0.940), (dx + 0.018, dy1 - 0.004, 2.110), bevel_r=0.003, mat_index=1)
    add_box_bm(bm_dr_all, (dx - 0.022, dy0 + 0.004, 0.940), (dx + 0.018, dy0 + 0.125, 2.110), bevel_r=0.003, mat_index=1)
    # Crisp stepped glazing bead molding framing the door window
    add_box_bm(bm_dr_all, (dx - 0.025, dy0 + 0.120, 0.935), (dx + 0.020, dy1 - 0.120, 0.955), bevel_r=0.002, mat_index=0)
    add_box_bm(bm_dr_all, (dx - 0.025, dy0 + 0.120, 2.095), (dx + 0.020, dy1 - 0.120, 2.115), bevel_r=0.002, mat_index=0)
    add_box_bm(bm_dr_all, (dx - 0.025, dy0 + 0.120, 0.955), (dx + 0.020, dy0 + 0.138, 2.095), bevel_r=0.002, mat_index=0)
    add_box_bm(bm_dr_all, (dx - 0.025, dy1 - 0.138, 0.955), (dx + 0.020, dy1 - 0.120, 2.095), bevel_r=0.002, mat_index=0)
    # 4) R5 #28: Standard-Height Top-Rail Hydraulic Door Closer (`Z=2.175..2.230`) + Flush Header Shoe (`Z=2.262..2.295`)!
    add_box_bm(bm_dr_all, (dx - 0.068, dy0 + 0.075, 2.175), (dx - 0.022, dy0 + 0.295, 2.230), bevel_r=0.005, mat_index=2)
    add_box_bm(bm_dr_all, (dx - 0.056, dy0 + 0.325, 2.262), (dx - 0.024, dy0 + 0.415, 2.296), bevel_r=0.003, mat_index=2)
    p_spindle = (dx - 0.048, dy0 + 0.125, 2.236)
    p_elbow = (dx - 0.148, dy0 + 0.250, 2.256)
    p_shoe = (dx - 0.042, dy0 + 0.370, 2.278)
    add_cyl_bm(bm_dr_all, p_spindle, p_elbow, 0.007, 0.007, seg=8, mat_index=2)
    add_cyl_bm(bm_dr_all, p_elbow, p_shoe, 0.006, 0.006, seg=8, mat_index=2)
    add_cyl_bm(bm_dr_all, (p_elbow[0], p_elbow[1], p_elbow[2] - 0.010), (p_elbow[0], p_elbow[1], p_elbow[2] + 0.010), 0.011, 0.011, seg=10, mat_index=3)
    # 5) 3 Stainless Barrel Hinges along right/South hinge edge (`Y = dy0`)
    for hz_hg in (0.34, 1.15, 1.98):
        add_box_bm(bm_dr_all, (dx - 0.032, dy0 - 0.018, hz_hg - 0.045), (dx - 0.018, dy0 + 0.022, hz_hg + 0.045), bevel_r=0.002, mat_index=2)
        add_cyl_bm(bm_dr_all, (dx - 0.030, dy0, hz_hg - 0.052), (dx - 0.030, dy0, hz_hg + 0.052), 0.009, 0.009, seg=12, mat_index=3)
    # 6) Left/North Ø2.8cm x L42cm Brushed Stainless Tubular Pull Handle + Standoff Flanges & Hex Mounting Bolts (R5 #28)!
    hy_hdl = dy1 - 0.068
    hx_hdl = dx - 0.022 - 0.065
    add_cyl_bm(bm_dr_all, (hx_hdl, hy_hdl, 0.920), (hx_hdl, hy_hdl, 1.340), 0.014, 0.014, seg=18, mat_index=3)
    for hz_st in (0.965, 1.295):
        add_cyl_bm(bm_dr_all, (dx - 0.022, hy_hdl, hz_st), (hx_hdl, hy_hdl, hz_st), 0.010, 0.010, seg=12, mat_index=3)
        add_cyl_bm(bm_dr_all, (dx - 0.028, hy_hdl, hz_st), (dx - 0.020, hy_hdl, hz_st), 0.026, 0.026, seg=16, mat_index=2)
        for ang_b in (0.0, math.pi * 0.5, math.pi, math.pi * 1.5):
            by_b = hy_hdl + 0.018 * math.cos(ang_b)
            bz_b = hz_st + 0.018 * math.sin(ang_b)
            add_cyl_bm(bm_dr_all, (dx - 0.031, by_b, bz_b), (dx - 0.027, by_b, bz_b), 0.0032, 0.0032, seg=6, mat_index=3)
    # 7) Circular Stainless Lock Cylinder Escutcheon Plate (`Ø5.2cm`) + Dark Keyhole Slot below handle!
    lz_lk = 0.835
    add_cyl_bm(bm_dr_all, (dx - 0.030, hy_hdl, lz_lk), (dx - 0.020, hy_hdl, lz_lk), 0.026, 0.026, seg=18, mat_index=2)
    add_cyl_bm(bm_dr_all, (dx - 0.034, hy_hdl, lz_lk), (dx - 0.029, hy_hdl, lz_lk), 0.014, 0.014, seg=14, mat_index=3)
    add_box_bm(bm_dr_all, (dx - 0.036, hy_hdl - 0.0025, lz_lk - 0.009), (dx - 0.032, hy_hdl + 0.0025, lz_lk + 0.009), mat_index=4)

    create_mesh_object(
        "Entry283_DoorAssembly",
        bm_dr_all,
        [pal["entry_door_frame"], pal["wood_door"], pal["entry_stainless"], pal["chrome_lamp"], pal["alu_dark"]],
        col,
        uv_scale=1.5,
    )
    add_box("Entry283_Door_Glass", (dx - 0.003, dy0 + 0.138, 0.955), (dx - 0.001, dy1 - 0.138, 2.095), pal["glass_shop"], col)

    # 8) Narrowed `283 PRO` Acrylic Plaque (`26.0 x 11.0 x 0.8cm`) 100% centered inside left pilaster (`ey1-0.32 .. ey1`)!
    pil_cy = ey1 - 0.160  # dead center of 32cm left pilaster!
    pl_y0, pl_y1 = pil_cy - 0.130, pil_cy + 0.130  # exact 26.0cm width!
    pl_z0, pl_z1 = 1.560, 1.670                    # exact 11.0cm height!
    _add_sign_panel("Entry283_Plaque283", "-X", xw - 0.016, (pl_y0, pl_y1), (pl_z0, pl_z1), 0.008, pal["plaque_283"], pal["entry_stainless"], col)
    bm_pb = bmesh.new()
    for by_s in (pl_y0 + 0.016, pl_y1 - 0.016):
        for bz_s in (pl_z0 + 0.016, pl_z1 - 0.016):
            add_cyl_bm(bm_pb, (xw - 0.022, by_s, bz_s), (xw + 0.002, by_s, bz_s), 0.006, 0.006, seg=12, mat_index=0)
    create_mesh_object("Entry283_PlaqueBolts", bm_pb, [pal["chrome_lamp"]], col)

    # 9) 9.5cm x 13.0cm Dark-Gray Metallic Door Intercom (Camera Lens + Speaker Grille + Lit Call Button) between Plaque & Mailbox!
    bm_ic = bmesh.new()
    ic_y0, ic_y1 = pil_cy - 0.0475, pil_cy + 0.0475
    ic_z0, ic_z1 = 1.390, 1.520
    # Mats: 0=alu_dark (body), 1=lamp_cup_black (camera lens & grille), 2=chrome_lamp (trim), 3=intercom_led (lit button)
    add_box_bm(bm_ic, (xw - 0.028, ic_y0, ic_z0), (xw, ic_y1, ic_z1), bevel_r=0.004, mat_index=0)
    # Recessed camera hood & circular glossy dark lens at top
    add_cyl_bm(bm_ic, (xw - 0.032, pil_cy, 1.490), (xw - 0.026, pil_cy, 1.490), 0.014, 0.015, seg=16, mat_index=2)
    add_cyl_bm(bm_ic, (xw - 0.034, pil_cy, 1.490), (xw - 0.030, pil_cy, 1.490), 0.009, 0.009, seg=14, mat_index=1)
    # 5 horizontal dark speaker grille slots in middle
    for gi_s in range(5):
        gz = 1.438 + gi_s * 0.0075
        add_box_bm(bm_ic, (xw - 0.030, pil_cy - 0.028, gz), (xw - 0.026, pil_cy + 0.028, gz + 0.003), mat_index=1)
    # Glowing circular call button at bottom
    add_cyl_bm(bm_ic, (xw - 0.033, pil_cy, 1.412), (xw - 0.026, pil_cy, 1.412), 0.012, 0.013, seg=14, mat_index=2)
    add_cyl_bm(bm_ic, (xw - 0.035, pil_cy, 1.412), (xw - 0.031, pil_cy, 1.412), 0.0085, 0.0085, seg=14, mat_index=3)
    create_mesh_object("Entry283_Intercom", bm_ic, [pal["alu_dark"], pal["lamp_cup_black"], pal["chrome_lamp"], pal["intercom_led"]], col)

    # 10) Detailed 3D Mailbox (`24.0 x 30.0 x 12.0cm`) with Sloped Rain-Hood Lid, Recessed 20x2.8cm Mail Slot Flap & Rotary Lock!
    bm_mb = bmesh.new()
    mb_y0, mb_y1 = pil_cy - 0.120, pil_cy + 0.120  # 24.0cm wide
    mb_z0, mb_z1 = 1.040, 1.340                    # 30.0cm tall
    mb_x0 = xw - 0.120                             # 12.0cm deep
    # Mats: 0=entry_stainless, 1=alu_dark (recessed slot & seam), 2=chrome_lamp (flap & lock), 3=metal_white (name tag)
    add_box_bm(bm_mb, (mb_x0, mb_y0, mb_z0), (xw, mb_y1, mb_z1 - 0.015), bevel_r=0.006, mat_index=0)
    # Beveled overhanging rain-hood top lid sloping gently outward for water runoff
    add_box_bm(bm_mb, (mb_x0 - 0.016, mb_y0 - 0.008, mb_z1 - 0.022), (xw, mb_y1 + 0.008, mb_z1 + 0.006), bevel_r=0.005, mat_index=0)
    # Recessed 20cm x 2.8cm dark mail slot opening + overhanging metal rain-shield flap!
    add_box_bm(bm_mb, (mb_x0 - 0.004, pil_cy - 0.100, mb_z1 - 0.072), (mb_x0 + 0.010, pil_cy + 0.100, mb_z1 - 0.044), mat_index=1)
    add_box_bm(bm_mb, (mb_x0 - 0.014, pil_cy - 0.104, mb_z1 - 0.056), (mb_x0 + 0.002, pil_cy + 0.104, mb_z1 - 0.036), bevel_r=0.003, mat_index=2)
    # Subtle recessed front access door reveal line + right-side circular rotary dial/key lock + small white label window!
    add_box_bm(bm_mb, (mb_x0 - 0.002, mb_y0 + 0.014, mb_z0 + 0.014), (mb_x0 + 0.003, mb_y1 - 0.014, mb_z0 + 0.018), mat_index=1)
    add_box_bm(bm_mb, (mb_x0 - 0.003, pil_cy - 0.055, mb_z0 + 0.115), (mb_x0 + 0.002, pil_cy + 0.035, mb_z0 + 0.148), mat_index=3)
    # Rotary knob lock on right (South) side of front door
    add_cyl_bm(bm_mb, (mb_x0 - 0.014, mb_y0 + 0.038, mb_z0 + 0.130), (mb_x0 + 0.002, mb_y0 + 0.038, mb_z0 + 0.130), 0.014, 0.015, seg=14, mat_index=2)
    add_cyl_bm(bm_mb, (mb_x0 - 0.018, mb_y0 + 0.038, mb_z0 + 0.130), (mb_x0 - 0.012, mb_y0 + 0.038, mb_z0 + 0.130), 0.009, 0.009, seg=12, mat_index=1)
    create_mesh_object("Entry283_Mailbox", bm_mb, [pal["entry_stainless"], pal["alu_dark"], pal["chrome_lamp"], pal["metal_white"]], col)

    # =========================================================================
    # 4. ROUND 3 MODULE 1: COMPLETE 3D PHOTOREALISTIC ¥130 VENDING MACHINE!
    #    - ZERO black wall-pit cracks (3.5cm aluminum perimeter trim frame flush to Ext_1F_W_Rear!)
    #    - 4 leveling feet + louvered dark ventilation kickplate base
    #    - 16cm recessed illuminated showcase: hidden top cool-white LED bar, 3 metal shelves, cold/hot price strips,
    #      21 selection push-buttons, 21 REAL 3D DRINK CANS & PET BOTTLES (wrap labels!), clear IOR=1.50 showcase glass!
    #    - 3D control console (bill slot, coin bezel, return lever, glowing red '130' 7-seg LED, coin return pocket)
    #    - 14cm recessed pickup bin + 18° inward-tilted smoked acrylic push flap!
    # =========================================================================
    vy0, vy1 = C.VEND_Y0, C.VEND_Y1  # -10.85 .. -9.85 (width = 1.00m)
    vx_f = xw - 0.018                # flush with West wall -> NEVER protrudes into Cam_Ext_Hero_00018!
    # Clean watertight alcove interior enclosure behind machine
    add_box("VendingAlcove_Back", (-2.38, vy0 - 0.06, 0.052), (-2.28, vy1 + 0.06, 1.94), pal["stucco_gray"], col)
    add_box("VendingAlcove_SideN", (-2.87, vy1 + 0.04, 0.052), (-2.38, vy1 + 0.07, 1.94), pal["stucco_gray"], col)
    add_box("VendingAlcove_SideS", (-2.87, vy0 - 0.07, 0.052), (-2.38, vy0 - 0.04, 1.94), pal["stucco_gray"], col)
    add_box("VendingAlcove_Top", (-2.87, vy0 - 0.06, 1.91), (-2.38, vy1 + 0.06, 1.95), pal["stucco_gray"], col)

    bm_vm = bmesh.new()
    # Mats: 0=metal_white (cabinet), 1=entry_stainless (trim & shelves & coin bezel), 2=alu_dark (louver/bin/console),
    #       3=lamp_cup_black (deep slots/feet), 4=vending_led_bar (hidden top white LED tube), 5=chrome_lamp
    # 1) R5 #29: Deep Seamless Stainless Perimeter Surround Frame tightly embedded into Ext_1F_W_Rear & sidewalk (ZERO wall/base gap!)
    add_box_bm(bm_vm, (vx_f - 0.012, vy0 - 0.068, 1.874), (xw + 0.16, vy1 + 0.068, 1.956), bevel_r=0.004, mat_index=1)
    add_box_bm(bm_vm, (vx_f - 0.012, vy0 - 0.068, -0.025), (xw + 0.16, vy0 + 0.022, 1.878), bevel_r=0.004, mat_index=1)
    add_box_bm(bm_vm, (vx_f - 0.012, vy1 - 0.022, -0.025), (xw + 0.16, vy1 + 0.068, 1.878), bevel_r=0.004, mat_index=1)
    add_box_bm(bm_vm, (vx_f - 0.010, vy0 - 0.068, -0.025), (xw + 0.16, vy1 + 0.068, 0.062), bevel_r=0.003, mat_index=1)
    # Tight outer wall-flange seal overlapping Ext_1F_W_Rear face X=xw by 4cm on all sides -> 0.0mm wall crack!
    add_box_bm(bm_vm, (xw - 0.016, vy0 - 0.088, -0.025), (xw + 0.006, vy0 - 0.056, 1.976), bevel_r=0.002, mat_index=1)
    add_box_bm(bm_vm, (xw - 0.016, vy1 + 0.056, -0.025), (xw + 0.006, vy1 + 0.088, 1.976), bevel_r=0.002, mat_index=1)
    add_box_bm(bm_vm, (xw - 0.016, vy0 - 0.088, 1.946), (xw + 0.006, vy1 + 0.088, 1.976), bevel_r=0.002, mat_index=1)

    # 2) Bottom Leveling Base: 4 rubber/steel feet + recessed dark louvered ventilation kickplate grille (`Z in [0.052, 0.115]`)
    for fy_v in (vy0 + 0.08, vy1 - 0.08):
        for fx_v in (vx_f + 0.08, vx_f + 0.56):
            add_cyl_bm(bm_vm, (fx_v, fy_v, 0.052), (fx_v, fy_v, 0.115), 0.028, 0.024, seg=12, mat_index=3)
    add_box_bm(bm_vm, (vx_f + 0.030, vy0 + 0.03, 0.062), (vx_f + 0.62, vy1 - 0.03, 0.115), mat_index=2)
    for li_v in range(5):
        lz_v = 0.068 + li_v * 0.009
        add_box_bm(bm_vm, (vx_f + 0.022, vy0 + 0.08, lz_v), (vx_f + 0.034, vy1 - 0.08, lz_v + 0.004), mat_index=3)

    # 3) Main Enameled White Machine Cabinet Shell with TRUE 3D Recessed Showcase (Z in [1.02, 1.72]) & Pickup Bin (Z in [0.18, 0.54])!
    # Left/Right full-height white side cheeks & top/middle/bottom horizontal fascia rails
    add_box_bm(bm_vm, (vx_f, vy0, 0.115), (vx_f + 0.64, vy0 + 0.048, 1.885), bevel_r=0.005, mat_index=0)
    add_box_bm(bm_vm, (vx_f, vy1 - 0.048, 0.115), (vx_f + 0.64, vy1, 1.885), bevel_r=0.005, mat_index=0)
    add_box_bm(bm_vm, (vx_f, vy0 + 0.048, 1.720), (vx_f + 0.64, vy1 - 0.048, 1.885), bevel_r=0.004, mat_index=0)  # header mount
    add_box_bm(bm_vm, (vx_f, vy0 + 0.048, 0.545), (vx_f + 0.64, vy1 - 0.048, 1.020), bevel_r=0.004, mat_index=0)  # mid control panel face
    add_box_bm(bm_vm, (vx_f, vy0 + 0.048, 0.115), (vx_f + 0.64, vy1 - 0.048, 0.180), bevel_r=0.004, mat_index=0)  # lower chin rail
    # White Showcase Interior Back Wall (recessed 16.5cm deep to vx_f + 0.165!) + top/bottom white liner
    add_box_bm(bm_vm, (vx_f + 0.165, vy0 + 0.045, 1.015), (vx_f + 0.64, vy1 - 0.045, 1.725), mat_index=0)
    # Top hidden cool-white LED fluorescent showcase tube bar (lights up all 21 3D bottles & cans cleanly!)
    add_cyl_bm(bm_vm, (vx_f + 0.075, vy0 + 0.07, 1.702), (vx_f + 0.075, vy1 - 0.07, 1.702), 0.012, 0.012, seg=10, mat_index=4)
    # 3 Stepped Metallic Display Shelves + 21 Physical Oval White Selection Push-Buttons!
    shelf_zs_vm = (1.065, 1.285, 1.505)
    for si, sz_v in enumerate(shelf_zs_vm):
        add_box_bm(bm_vm, (vx_f + 0.032, vy0 + 0.050, sz_v - 0.014), (vx_f + 0.165, vy1 - 0.050, sz_v), bevel_r=0.002, mat_index=1)
        # 7 physical oval push-buttons directly below each bottle/can slot!
        for bi in range(7):
            by_btn = vy0 + 0.115 + bi * 0.128
            add_box_bm(bm_vm, (vx_f + 0.022, by_btn - 0.026, sz_v - 0.038), (vx_f + 0.036, by_btn + 0.026, sz_v - 0.018), bevel_r=0.004, mat_index=0)
            # Tiny glowing indicator dot on button
            add_box_bm(bm_vm, (vx_f + 0.019, by_btn - 0.012, sz_v - 0.026), (vx_f + 0.023, by_btn + 0.012, sz_v - 0.022), mat_index=4)

    # 4) Real 3D Control Console (`Z in [0.66, 0.96]`, brushed metallic panel + bill acceptor + coin slot + return lever + coin return pocket!)
    add_box_bm(bm_vm, (vx_f - 0.008, vy0 + 0.068, 0.660), (vx_f + 0.010, vy1 - 0.068, 0.965), bevel_r=0.004, mat_index=1)
    # Dark control cluster bezel on right (South side -> `Y in [-10.74, -10.30]`)
    add_box_bm(bm_vm, (vx_f - 0.014, vy0 + 0.095, 0.690), (vx_f - 0.004, vy0 + 0.460, 0.940), bevel_r=0.004, mat_index=2)
    # Bill validator protruding guide mouth + dark recessed paper bill slot
    add_box_bm(bm_vm, (vx_f - 0.022, vy0 + 0.300, 0.785), (vx_f - 0.010, vy0 + 0.435, 0.840), bevel_r=0.003, mat_index=3)
    add_box_bm(bm_vm, (vx_f - 0.024, vy0 + 0.315, 0.808), (vx_f - 0.018, vy0 + 0.420, 0.818), mat_index=4)
    # Raised silver metallic coin insertion bezel + vertical coin slot
    add_cyl_bm(bm_vm, (vx_f - 0.024, vy0 + 0.220, 0.820), (vx_f - 0.012, vy0 + 0.220, 0.820), 0.024, 0.026, seg=16, mat_index=5)
    add_box_bm(bm_vm, (vx_f - 0.026, vy0 + 0.217, 0.806), (vx_f - 0.022, vy0 + 0.223, 0.834), mat_index=3)
    # Angled silver coin return lever right beside coin bezel
    add_cyl_bm(bm_vm, (vx_f - 0.028, vy0 + 0.145, 0.820), (vx_f - 0.012, vy0 + 0.145, 0.820), 0.012, 0.012, seg=12, mat_index=5)
    add_box_bm(bm_vm, (vx_f - 0.032, vy0 + 0.128, 0.788), (vx_f - 0.022, vy0 + 0.162, 0.825), bevel_r=0.003, mat_index=5)
    # Recessed dark coin return cup pocket below coin slot
    add_box_bm(bm_vm, (vx_f - 0.012, vy0 + 0.125, 0.702), (vx_f + 0.035, vy0 + 0.255, 0.768), bevel_r=0.003, mat_index=3)

    # 5) Real 3D Deep Recessed Pickup Bin (`Z in [0.18, 0.545]`, recessed 14.0cm deep to vx_f + 0.14!)
    add_box_bm(bm_vm, (vx_f + 0.140, vy0 + 0.068, 0.180), (vx_f + 0.64, vy1 - 0.068, 0.545), mat_index=3)  # dark back
    add_box_bm(bm_vm, (vx_f, vy0 + 0.048, 0.180), (vx_f + 0.140, vy0 + 0.072, 0.545), mat_index=2)         # south side
    add_box_bm(bm_vm, (vx_f, vy1 - 0.072, 0.180), (vx_f + 0.140, vy1 - 0.048, 0.545), mat_index=2)         # north side
    add_box_bm(bm_vm, (vx_f, vy0 + 0.048, 0.180), (vx_f + 0.140, vy1 - 0.048, 0.202), mat_index=2)         # bin floor
    # Metallic chrome push-bar along bottom edge of tilted flap
    add_cyl_bm(bm_vm, (vx_f + 0.092, vy0 + 0.095, 0.245), (vx_f + 0.092, vy1 - 0.095, 0.245), 0.008, 0.008, seg=10, mat_index=5)

    create_mesh_object(
        "Prop_VendingMachine",
        bm_vm,
        [pal["metal_white"], pal["entry_stainless"], pal["alu_dark"], pal["lamp_cup_black"], pal["vending_led_bar"], pal["chrome_lamp"]],
        col,
        uv_scale=1.5,
    )

    # 6) Backlit Blue 'DRINKS' Header + Cold/Hot Shelf Price Strips + Glowing Red '130' 7-Segment LED Readout!
    add_uv_quad(
        "Prop_VendingHeader_Face",
        [(vx_f - 0.004, vy1 - 0.052, 1.735), (vx_f - 0.004, vy0 + 0.052, 1.735),
         (vx_f - 0.004, vy0 + 0.052, 1.872), (vx_f - 0.004, vy1 - 0.052, 1.872)],
        [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
        pal["vending_header"],
        col,
    )
    for si, (sz_v, mat_k) in enumerate((
        (1.505, "vending_price_cold"),
        (1.285, "vending_price_cold"),
        (1.065, "vending_price_hot"),
    )):
        add_uv_quad(
            f"Prop_VendingPriceStrip_{si}",
            [(vx_f + 0.028, vy1 - 0.054, sz_v - 0.015), (vx_f + 0.028, vy0 + 0.054, sz_v - 0.015),
             (vx_f + 0.028, vy0 + 0.054, sz_v + 0.002), (vx_f + 0.028, vy1 - 0.054, sz_v + 0.002)],
            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
            pal[mat_k],
            col,
        )
    add_uv_quad(
        "Prop_VendingLED130_Face",
        [(vx_f - 0.016, vy0 + 0.435, 0.855), (vx_f - 0.016, vy0 + 0.300, 0.855),
         (vx_f - 0.016, vy0 + 0.300, 0.922), (vx_f - 0.016, vy0 + 0.435, 0.922)],
        [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
        pal["vending_led_130"],
        col,
    )
    # R5 #29: Printed coin/bill legend & service keyhole graphic plate on left side of control console!
    add_uv_quad(
        "Prop_VendingConsoleDetail_Face",
        [(vx_f - 0.011, vy1 - 0.088, 0.680), (vx_f - 0.011, vy0 + 0.480, 0.680),
         (vx_f - 0.011, vy0 + 0.480, 0.945), (vx_f - 0.011, vy1 - 0.088, 0.945)],
        [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
        pal["vending_console_detail"],
        col,
    )

    # 7) R5 #29: 21 DIVERSE 3D DRINK CONTAINERS (Varied heights & silhouettes: square green-tea PET, waisted sports PET, tall/std/stubby cans, bottle-cans!)
    bm_drinks = bmesh.new()
    uv0_d = bm_drinks.loops.layers.uv.new("UVMap")
    uv1_d = bm_drinks.loops.layers.uv.new("LightmapUV")
    row_configs = [
        # Row 0 (Top PET variety): staggered heights 16.4..19.2cm & round/square/waist shapes!
        (1.505, 0, [
            ("pet_round",  0.184, 0.031, 0, 2),
            ("pet_square", 0.178, 0.032, 1, 4),
            ("pet_waist",  0.188, 0.032, 2, 5),
            ("pet_round",  0.192, 0.031, 3, 3),
            ("pet_waist",  0.182, 0.031, 0, 2),
            ("pet_square", 0.174, 0.032, 1, 4),
            ("pet_round",  0.166, 0.030, 2, 5),
        ]),
        # Row 1 (Mid Cold mix): slim tall cans, standard soda cans & mini-PET bottles!
        (1.285, 1, [
            ("can_tall",   0.146, 0.028, 0, 5),
            ("can_std",    0.126, 0.032, 1, 2),
            ("pet_round",  0.156, 0.029, 2, 3),
            ("can_tall",   0.144, 0.028, 3, 4),
            ("can_std",    0.128, 0.032, 1, 2),
            ("pet_waist",  0.152, 0.029, 0, 5),
            ("can_std",    0.124, 0.032, 3, 4),
        ]),
        # Row 2 (Bottom Hot mix): short 190ml boss-coffee cans & wide-mouth hot cocoa bottle-cans!
        (1.065, 2, [
            ("can_stubby", 0.102, 0.026, 0, 5),
            ("bottle_can", 0.132, 0.030, 1, 5),
            ("can_stubby", 0.104, 0.027, 2, 5),
            ("bottle_can", 0.128, 0.030, 3, 3),
            ("can_stubby", 0.100, 0.026, 0, 5),
            ("bottle_can", 0.130, 0.030, 3, 3),
            ("can_stubby", 0.105, 0.027, 1, 5),
        ]),
    ]
    for z_sh, a_row, items_row in row_configs:
        for bi, (dkind, h_d, r_d, a_col, c_mat) in enumerate(items_row):
            by_d = vy0 + 0.115 + bi * 0.128
            _add_3d_drink_item_bm(
                bm_drinks,
                uv0_d,
                uv1_d,
                cx=vx_f + 0.095,
                cy=by_d,
                z_base=z_sh + 0.001,
                drink_kind=dkind,
                height=h_d,
                radius=r_d,
                atlas_col=a_col,
                atlas_row=a_row,
                mat_label=0,
                mat_metal=1,
                mat_cap=c_mat,
            )
    create_mesh_object(
        "Prop_VendingDrinks3D",
        bm_drinks,
        [pal["vending_labels_atlas"], pal["chrome_lamp"], pal["vending_cap_blue"], pal["vending_cap_red"], pal["vending_cap_green"], pal["metal_white"]],
        col,
        preserve_uv0=True,
    )

    # 8) Outer Clear Showcase Front Glass (`Prop_Vending_Glass`) & 18° Inward-Tilted Smoked Acrylic Pickup Flap (`Prop_VendingFlap_Glass`)!
    add_box("Prop_Vending_Glass", (vx_f + 0.006, vy0 + 0.050, 1.022), (vx_f + 0.009, vy1 - 0.050, 1.718), pal["glass_shop"], col)
    # 18° inward-tilted semi-transparent dark smoked acrylic flap hanging from top of pickup bin (`Z = 0.535 -> 0.240`)!
    bm_fl = bmesh.new()
    flap_top_x = vx_f + 0.012
    flap_bot_x = flap_top_x + (0.535 - 0.240) * math.tan(math.radians(18.0))  # exact 18° inward tilt!
    ft_t = 0.008
    fv_pts = [
        (flap_top_x, vy0 + 0.074, 0.535), (flap_top_x, vy1 - 0.074, 0.535),
        (flap_bot_x, vy1 - 0.074, 0.240), (flap_bot_x, vy0 + 0.074, 0.240),
        (flap_top_x + ft_t, vy0 + 0.074, 0.535), (flap_top_x + ft_t, vy1 - 0.074, 0.535),
        (flap_bot_x + ft_t, vy1 - 0.074, 0.240), (flap_bot_x + ft_t, vy0 + 0.074, 0.240),
    ]
    fvs = [bm_fl.verts.new(p) for p in fv_pts]
    for fidx in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7)):
        bm_fl.faces.new([fvs[k] for k in fidx])
    create_mesh_object("Prop_VendingFlap_Glass", bm_fl, [pal["glass_smoked_flap"]], col)


def build_surrounding_buildings(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> None:
    """Round 4 Axes 1, 3.2 & 4:
    - DELETED Surr_SouthYardWall (zero vertical gray gap!).
    - FULL-VOLUME Upper-Right Bright White Horizontal-Ribbon Office Tower (`Surr_OfficeTower28`) filling exact
      `x in [786, 945], y in [0, 195]` right behind 3F roofline (with lush rooftop terrace greenery below!).
    - FULL-HEIGHT 5F `SNEAKERS` Teal High-Reflection Curtain-Wall Tower rising cleanly past `y=0` along `x in [948, 1020]`,
      with clean white window mullions, full unobstructed `SNEAKERS` sign, single compact warm-yellow night window
      at `(900..922, 146..172)` (ZERO cross-floor white bar!), cool cyan far-alley lightbox & compact far-alley shops!
    """
    # =========================================================================
    # 1. FULL-HEIGHT 5F `SNEAKERS` TEAL GLASS CURTAIN-WALL TOWER (`Y in [-52.0, -29.20]`)
    #    - Strictly starts SOUTH of 283 building's south wall (`Y_S = -29.00`) & 3D Vending Machine (`Y=-27.4..-26.4`)
    #      so Cam_Ext_WestEntry sees 100% of the glowing 3D Vending Machine unobstructed!
    # =========================================================================
    # R5 #55: Cleanly seal the 20cm junction between 283 South wall (Y=-29.00) & Surr_Sneakers (Y=-29.20)
    # and eliminate any protruding floating white corner bar visible in Cam_Ext_WestEntry right edge!
    add_box("Surr_Sneakers_JointSeal", (-3.050, -29.22, -0.050), (-0.800, -28.99, 4.20), pal["corner_col_dark"], col)
    # A. Lower Front & Main Body (0 .. 10.45m)
    add_box("Surr_Sneakers_LowBody", (-3.550, -52.00, -0.050), (0.950, -29.20, 10.450), pal["sneakers_facade"], col)
    # 1F Teal-Framed Ground Storefronts along West alley (`X = -3.55`)
    add_box("Surr_Sneakers_LowShop_Glass", (-3.562, -51.40, 0.12), (-3.556, -29.85, 2.65), pal["sneakers_teal_glass"], col)
    add_box("Surr_Sneakers_LowShop_Back", (-3.535, -51.40, 0.12), (-3.525, -29.85, 2.65), pal["kutsuya_interior"], col)
    add_box("Surr_Sneakers_LowCanopy", (-4.180, -51.80, 2.66), (-3.545, -29.80, 2.94), pal["sneakers_silver_band"], col, bevel_r=0.010)

    # B. Continuous Teal High-Reflection Curtain-Wall Tiers (2F through 4F up to Z=10.45m!) + Crisp White/Silver Floor Spandrels
    for fi, (fz0, fz1) in enumerate(((3.20, 5.75), (6.20, 8.85), (9.30, 10.35))):
        add_box(f"Surr_Sneakers_CurW_{fi}_Glass", (-3.568, -51.60, fz0), (-3.560, -29.60, fz1), pal["sneakers_teal_glass"], col)
        add_box(f"Surr_Sneakers_SpandrelW_{fi}", (-3.595, -52.02, fz1), (-3.542, -29.22, fz1 + 0.44), pal["sneakers_silver_band"], col)
        add_box(f"Surr_Sneakers_CurN_{fi}_Glass", (-3.40, -29.192, fz0), (0.80, -29.185, fz1), pal["sneakers_teal_glass"], col)
        add_box(f"Surr_Sneakers_SpandrelN_{fi}", (-3.56, -29.215, fz1), (0.95, -29.160, fz1 + 0.44), pal["sneakers_silver_band"], col)
    add_box("Surr_Sneakers_SpandrelBase", (-3.595, -52.02, 2.94), (-3.542, -29.22, 3.22), pal["sneakers_silver_band"], col)

    bm_sm = bmesh.new()
    for yi in range(18):
        my = -51.60 + yi * (21.60 / 17.0)  # stops cleanly at Y=-30.00 (ZERO floating bar at Y=-29.35 in west_entry!)
        add_box_bm(bm_sm, (-3.586, my - 0.042, 0.10), (-3.544, my + 0.042, 10.45), mat_index=0)
    for xi in range(6):
        mx = -3.35 + xi * 0.80
        add_box_bm(bm_sm, (mx - 0.042, -29.220, 3.10), (mx + 0.042, -29.165, 10.42), mat_index=0)
    create_mesh_object("Surr_Sneakers_MainMullions", bm_sm, [pal["sneakers_silver_band"]], col)

    # Full Unobstructed 2~3F `SNEAKERS` Horizontal Banner + R5 #12 3D Raised White Beveled Shoe-Logo Relief Frame!
    _add_sign_panel(
        "Surr_Sneakers_BannerSign",
        "-X",
        -3.615,
        (-47.50, -31.50),
        (2.98, 5.18),
        0.055,
        pal["sign_sneakers"],
        pal["sneakers_silver_band"],
        col,
    )
    bm_sr = bmesh.new()
    # Raised 3D beveled white architectural border frame around SNEAKERS wall relief sign
    add_box_bm(bm_sr, (-3.675, -47.56, 5.12), (-3.610, -31.44, 5.24), bevel_r=0.012, mat_index=0)
    add_box_bm(bm_sr, (-3.675, -47.56, 2.92), (-3.610, -31.44, 3.04), bevel_r=0.012, mat_index=0)
    add_box_bm(bm_sr, (-3.675, -47.56, 3.04), (-3.610, -47.42, 5.12), bevel_r=0.012, mat_index=0)
    add_box_bm(bm_sr, (-3.675, -31.58, 3.04), (-3.610, -31.44, 5.12), bevel_r=0.012, mat_index=0)
    create_mesh_object("Surr_Sneakers_ReliefFrame", bm_sr, [pal["metal_white"]], col)

    # Compact Single-Floor Warm Yellow Night Window at exact `00319.jpg` `(900..922, 146..172)`!
    add_box("Surr_Sneakers_LitWin", (-2.68, -29.178, 9.05), (-2.18, -29.168, 9.72), pal["neighbor_lit_win"], col)

    # R5 #13: Narrowed Half-Width (0.18m) Desaturated Pale Mint-Cyan (`#7CF2F8`) Far-Alley Lightbox (soft night glow, unlit glossy day!)
    bm_cy = bmesh.new()
    add_box_bm(bm_cy, (-4.38, -39.36, 2.95), (-4.20, -39.00, 4.85), bevel_r=0.012, mat_index=0)
    add_box_bm(bm_cy, (-4.20, -39.24, 3.32), (-3.58, -39.12, 3.40), mat_index=1)
    add_box_bm(bm_cy, (-4.20, -39.24, 4.42), (-3.58, -39.12, 4.50), mat_index=1)
    create_mesh_object("Surr_Alley_CyanLightbox", bm_cy, [pal["alley_cyan_lightbox"], pal["alu_dark"]], col)

    # =========================================================================
    # 2. R5 #15: MODERN TWO-FACET ANGLED GLASS CURTAIN-WALL OFFICE TOWER (`Surr_OfficeTower28`)!
    #    Eliminates dense prison-bar square window grids -> sleek wide lake-blue continuous glass ribbons
    #    alternating with ONLY 4 crisp sunlit light-gray-white horizontal aluminum spandrel bands!
    # =========================================================================
    ot_x0, ot_x1 = -2.850, 0.900
    ot_y0, ot_y1 = -48.000, -32.800
    ot_z0, ot_z1 = 10.454, 15.650
    bm_ot = bmesh.new()
    # Mats: 0=office28_sunlit (wide sleek sunlit white-gray horizontal spandrels), 1=office28_shaded (angled West glass/aluminum return), 2=alu_dark
    add_box_bm(bm_ot, (ot_x0, ot_y0, ot_z0), (ot_x1, ot_y1, ot_z1), mat_index=0)
    add_box_bm(bm_ot, (ot_x0 - 0.020, ot_y0 - 0.01, ot_z0), (ot_x0 + 0.010, ot_y1 + 0.01, ot_z1), mat_index=1)
    # 4 crisp continuous horizontal floor spandrel bands (0.62m tall) — NO dense square vertical prison mullions!
    for bz in (10.46, 11.74, 13.02, 14.30, 15.48):
        bh_s = 0.62 if bz < 15.0 else 0.22
        add_box_bm(bm_ot, (ot_x0 - 0.04, ot_y0 - 0.04, bz), (ot_x1 + 0.04, ot_y1 + 0.06, bz + bh_s), mat_index=0)
        add_box_bm(bm_ot, (ot_x0 - 0.045, ot_y0 - 0.04, bz), (ot_x0 - 0.01, ot_y1 + 0.06, bz + bh_s), mat_index=1)
    # Only two subtle corner pilaster fins framing the angled two-facet modern curtain wall
    add_box_bm(bm_ot, (ot_x0 - 0.05, ot_y1 - 0.06, ot_z0), (ot_x0 + 0.08, ot_y1 + 0.07, ot_z1), mat_index=0)
    add_box_bm(bm_ot, (ot_x1 - 0.08, ot_y1 - 0.06, ot_z0), (ot_x1 + 0.04, ot_y1 + 0.07, ot_z1), mat_index=0)
    create_mesh_object(
        "Surr_OfficeTower28_Body",
        bm_ot,
        [pal["office28_sunlit"], pal["office28_shaded"], pal["alu_dark"]],
        col,
    )
    # Wide unobstructed lake-blue reflective curtain-wall glass ribbon bands (`*_Glass`!)
    bm_og = bmesh.new()
    for gz0, gz1 in ((11.08, 11.73), (12.36, 13.01), (13.64, 14.29), (14.92, 15.47)):
        add_box_bm(bm_og, (ot_x0 + 0.06, ot_y1 + 0.012, gz0), (ot_x1 - 0.06, ot_y1 + 0.024, gz1), mat_index=0)
        add_box_bm(bm_og, (ot_x0 - 0.032, ot_y0 + 0.08, gz0), (ot_x0 - 0.022, ot_y1 - 0.08, gz1), mat_index=0)
    create_mesh_object("Surr_OfficeTower28_Glass", bm_og, [pal["sneakers_pent_glass"]], col)

    # Lush Rooftop Terrace Greenery on Sneakers Setback right below Office Tower (`x=825..915, y=85..135` in `00018.jpg`!)
    add_box("Surr_Sneakers_TerraceRail", (-2.90, -29.65, 10.454), (-0.25, -29.55, 10.82), pal["sneakers_silver_band"], col)
    bm_tg = bmesh.new()
    rng_tg = random.Random(9081)
    for cx, cy, r_xy, h_g in (
        (-0.55, -30.80, 0.78, 1.15),
        (-1.25, -31.20, 0.85, 1.25),
        (-1.95, -31.00, 0.82, 1.18),
        (-2.55, -30.60, 0.68, 0.98),
    ):
        for li in range(88):
            ang = rng_tg.uniform(0.0, 2.0 * math.pi)
            rr = r_xy * math.sqrt(rng_tg.uniform(0.04, 1.0))
            lz = 10.48 + rng_tg.uniform(0.06, h_g)
            p = Vector((cx + math.cos(ang) * rr, cy + math.sin(ang) * rr, lz))
            rot = Euler((rng_tg.uniform(-0.8, 0.8), rng_tg.uniform(-0.6, 0.6), rng_tg.uniform(0, 6.28)), "XYZ").to_matrix()
            lw, ll = rng_tg.uniform(0.14, 0.22), rng_tg.uniform(0.22, 0.34)
            pts = [p + rot @ Vector(v) for v in ((0, 0, 0), (-lw * 0.5, ll * 0.45, 0.02), (0, ll, -0.01), (lw * 0.5, ll * 0.45, 0.02))]
            f = bm_tg.faces.new([bm_tg.verts.new(v) for v in pts])
            f.material_index = 0 if lz > 11.15 else (1 if lz > 10.78 else 2)
    create_mesh_object("Surr_Sneakers_TerraceGreenery", bm_tg, [pal["shrub_leaf_top"], pal["shrub_leaf_mid"], pal["shrub_leaf_bot"]], col)

    # 3. Compact Far-Alley Commercial Storefronts Receding Down East Side (`Y in [-82.0, -52.3]`, strictly Z <= 6.2m!)
    add_box("Surr_FarAlley_ShopE1_Body", (-3.55, -65.00, 0.002), (2.40, -52.30, 6.20), pal["stucco_gray"], col)
    add_box("Surr_FarAlley_ShopE1_Cornice", (-3.68, -65.10, 5.88), (-3.50, -52.20, 6.24), pal["sneakers_silver_band"], col)
    add_box("Surr_FarAlley_ShopE1_Glass", (-3.57, -64.40, 0.15), (-3.555, -52.90, 2.45), pal["glass_shop"], col)
    add_box("Surr_FarAlley_ShopE1_Back", (-3.50, -64.40, 0.15), (-3.45, -52.90, 2.45), pal["far_alley_warm_shop"], col)
    add_box("Surr_FarAlley_ShopE1_Awning", (-4.38, -64.60, 2.38), (-3.55, -52.70, 2.70), pal["kutsuya_awning"], col, bevel_r=0.015)
    add_box("Surr_FarAlley_ShopE1_2FWin_Glass", (-3.57, -64.10, 3.55), (-3.555, -53.20, 4.95), pal["sneakers_teal_glass"], col)
    add_box("Surr_FarAlley_ShopE1_2FSill", (-3.65, -64.20, 3.44), (-3.55, -53.10, 3.56), pal["metal_white"], col)

    add_box("Surr_FarAlley_ShopE2_Body", (-3.55, -80.00, 0.002), (2.40, -65.30, 5.40), pal["neighbor_cream"], col)
    add_box("Surr_FarAlley_ShopE2_Glass", (-3.57, -79.20, 0.15), (-3.555, -65.90, 2.40), pal["glass_shop"], col)
    add_box("Surr_FarAlley_ShopE2_Back", (-3.50, -79.20, 0.15), (-3.45, -65.90, 2.40), pal["bookshop_interior"], col)
    add_box("Surr_FarAlley_ShopE2_Awning", (-4.28, -79.40, 2.35), (-3.55, -65.70, 2.66), pal["book_awning_blue"], col, bevel_r=0.015)
    add_box("Surr_FarAlley_ShopE2_2FWin_Glass", (-3.57, -78.80, 3.35), (-3.555, -66.30, 4.55), pal["sneakers_teal_glass"], col)

    bm_fa = bmesh.new()
    for ym in (-54.5, -57.5, -60.5, -63.5, -68.0, -72.0, -76.0):
        add_box_bm(bm_fa, (-3.61, ym - 0.05, 0.10), (-3.53, ym + 0.05, 5.10), mat_index=0)
    for y_ac, z_ac in ((-56.0, 2.86), (-70.0, 2.80)):
        add_box_bm(bm_fa, (-3.95, y_ac - 0.42, z_ac), (-3.55, y_ac + 0.42, z_ac + 0.62), bevel_r=0.01, mat_index=1)
        add_cyl_bm(bm_fa, (-3.96, y_ac - 0.12, z_ac + 0.31), (-3.94, y_ac - 0.12, z_ac + 0.31), 0.21, 0.21, seg=14, mat_index=0)
    add_box_bm(bm_fa, (-4.28, -54.20, 2.90), (-3.58, -54.02, 5.05), mat_index=2)
    add_box_bm(bm_fa, (-4.20, -67.20, 2.80), (-3.58, -67.02, 4.75), mat_index=3)
    create_mesh_object(
        "Surr_FarAlley_EastDetails",
        bm_fa,
        [pal["alu_dark"], pal["metal_white"], pal["utility_teal"], pal["far_alley_sign_warm"]],
        col,
    )

    # 4. Far Horizon Cross-Street Building Facade (`Y = -80.0`) + Receding Utility Pole & Streetlamps
    add_box("Surr_FarAlley_EndBody", (-11.50, -88.00, 0.002), (-3.55, -80.00, 5.50), pal["stucco_gray"], col)
    add_box("Surr_FarAlley_EndBelt", (-11.55, -80.04, 2.68), (-3.50, -79.92, 3.05), pal["sneakers_silver_band"], col)
    add_box("Surr_FarAlley_EndCornice", (-11.55, -80.04, 5.18), (-3.50, -79.90, 5.54), pal["sneakers_silver_band"], col)
    add_box("Surr_FarAlley_EndAwning", (-11.20, -80.00, 2.38), (-3.75, -79.25, 2.70), pal["clapboard_plum"], col, bevel_r=0.015)
    add_box("Surr_FarAlley_End1F_Glass", (-11.00, -79.97, 0.15), (-3.85, -79.95, 2.36), pal["glass_shop"], col)
    add_box("Surr_FarAlley_End1F_Back", (-11.00, -80.08, 0.15), (-3.85, -80.02, 2.36), pal["far_alley_warm_shop"], col)
    add_box("Surr_FarAlley_End2F_Glass", (-11.10, -79.97, 3.30), (-3.80, -79.95, 4.75), pal["sneakers_teal_glass"], col)
    # R5 #14 & #54: Grounded utility pole + cast-iron base plinths on streetlamps + realistic 6-8mm fine matte steel overhead wires!
    bm_em = bmesh.new()
    for xm in (-4.8, -6.2, -7.6, -9.0, -10.4):
        add_box_bm(bm_em, (xm - 0.06, -80.05, 0.12), (xm + 0.06, -79.92, 4.82), mat_index=0)
    # Utility pole with solid concrete footing collar (`#54`)
    add_cyl_bm(bm_em, (-4.45, -62.00, -0.02), (-4.45, -62.00, 0.24), 0.22, 0.18, seg=12, mat_index=1)
    add_cyl_bm(bm_em, (-4.45, -62.00, 0.24), (-4.45, -62.00, 7.15), 0.14, 0.10, seg=12, mat_index=1)
    add_box_bm(bm_em, (-5.45, -62.06, 6.45), (-3.65, -61.94, 6.55), mat_index=0)
    add_box_bm(bm_em, (-5.30, -62.06, 6.85), (-3.75, -61.94, 6.95), mat_index=0)
    for ly_p in (-34.0, -54.0):
        # Octagonal cast-iron base plinth collar grounded cleanly on sidewalk (`#45 & #54`)
        add_cyl_bm(bm_em, (-7.10, ly_p, -0.02), (-7.10, ly_p, 0.16), 0.16, 0.13, seg=8, mat_index=0)
        add_cyl_bm(bm_em, (-7.10, ly_p, 0.16), (-7.10, ly_p, 4.35), 0.065, 0.048, seg=10, mat_index=0)
        add_cyl_bm(bm_em, (-7.10, ly_p, 4.35), (-7.10, ly_p, 4.68), 0.15, 0.13, seg=12, mat_index=2)
    # R5 #14: Slim 7mm diameter (`r=0.0035m`) high overhead steel wires tucked near upper eaves & SNEAKERS (NO thick black clutter!)
    for wz in (6.15, 6.48):
        add_cyl_bm(bm_em, (-3.58, -32.0, wz), (-8.50, -8.0, wz + 0.55), 0.0038, 0.0038, seg=6, mat_index=3)
        add_cyl_bm(bm_em, (-4.45, -62.0, wz + 0.45), (-7.10, -34.0, wz + 0.25), 0.0035, 0.0035, seg=6, mat_index=3)
    create_mesh_object(
        "Surr_FarAlley_PolesAndWires",
        bm_em,
        [pal["alu_dark"], pal["concrete_dark"], pal["streetlight_globe"], pal["overhead_wire_steel"]],
        col,
    )

    # =========================================================================
    # 5. R5 #51 & #52: DETAILED MULTI-STORY EAST NEIGHBOR BUILDING + FULL DISTANT URBAN HORIZON CLOSURE!
    #    Strictly X >= 12.71m (100% outside Hero 00018 left frame, completely transforms corner_wide_day.png!)
    # =========================================================================
    en_x0, en_x1 = C.X_E + 0.85, 24.00  # 12.71 .. 24.00
    en_y0, en_y1 = -26.00, 3.84
    bm_en = bmesh.new()
    # Mats: 0=stucco_cream (main facade), 1=stucco_gray (floor belts, parapet & 1F stone base),
    #       2=alu_dark (window frames, shutters & canopy), 3=metal_white (sills, copings, balconies & AC units)
    # Main building core recessed slightly behind architectural articulation
    add_box_bm(bm_en, (en_x0, en_y0, 0.002), (en_x1, en_y1, 9.20), mat_index=0)
    # 1F stone-clad commercial base piers & projecting horizontal metal rain canopy (`Z=2.65..2.92`)
    add_box_bm(bm_en, (en_x0 - 0.02, en_y0, 0.002), (en_x1 + 0.02, en_y1 + 0.04, 2.72), mat_index=1)
    add_box_bm(bm_en, (en_x0 - 0.14, en_y1 - 0.10, 2.66), (en_x1 + 0.04, en_y1 + 0.62, 2.90), bevel_r=0.010, mat_index=2)
    add_box_bm(bm_en, (en_x0 - 0.52, -16.00, 2.66), (en_x0 + 0.04, en_y1 + 0.60, 2.90), bevel_r=0.010, mat_index=2)
    # 1F recessed dark roll-up shutter bays along North facade (`Y=3.84`) + West flank (`X=12.71`)
    for bi_e in range(3):
        bx_a = en_x0 + 0.65 + bi_e * 3.45
        bx_b = bx_a + 2.85
        add_box_bm(bm_en, (bx_a, en_y1 + 0.02, 0.06), (bx_b, en_y1 + 0.08, 2.48), mat_index=2)
        for sl_i in range(10):
            sz_sl = 0.22 + sl_i * 0.22
            add_box_bm(bm_en, (bx_a + 0.06, en_y1 + 0.07, sz_sl), (bx_b - 0.06, en_y1 + 0.10, sz_sl + 0.04), mat_index=1)
    # Horizontal floor slab belt courses (2F Z=3.05, 3F Z=6.05) + Rooftop Parapet Wall & Coping (`Z=9.15..9.62`) + Penthouse Stairhead
    for fz_b in (3.02, 6.02):
        add_box_bm(bm_en, (en_x0 - 0.06, en_y0 - 0.04, fz_b), (en_x1 + 0.06, en_y1 + 0.10, fz_b + 0.26), mat_index=1)
    add_box_bm(bm_en, (en_x0 - 0.04, en_y0 - 0.04, 9.18), (en_x1 + 0.04, en_y1 + 0.08, 9.56), mat_index=1)
    add_box_bm(bm_en, (en_x0 - 0.08, en_y0 - 0.08, 9.56), (en_x1 + 0.08, en_y1 + 0.12, 9.66), bevel_r=0.008, mat_index=3)
    add_box_bm(bm_en, (en_x0 + 2.8, -6.5, 9.20), (en_x0 + 7.4, -1.2, 11.10), mat_index=1)
    add_box_bm(bm_en, (en_x0 + 2.7, -6.6, 11.10), (en_x0 + 7.5, -1.1, 11.24), mat_index=3)

    # 2F & 3F Multi-Bay Architectural Windows (North + West walls): dark outer frames, mullions, projecting sills & balconies!
    bm_eng = bmesh.new()
    for fz0_w, fz1_w in ((3.85, 5.45), (6.75, 8.35)):
        # North facade 4 window bays (X in [13.2..23.5])
        for wi_n in range(4):
            wx_a = en_x0 + 0.60 + wi_n * 2.62
            wx_b = wx_a + 1.96
            # Dark aluminum outer frame + center mullion
            add_box_bm(bm_en, (wx_a, en_y1 - 0.02, fz0_w), (wx_b, en_y1 + 0.08, fz0_w + 0.08), mat_index=2)
            add_box_bm(bm_en, (wx_a, en_y1 - 0.02, fz1_w - 0.08), (wx_b, en_y1 + 0.08, fz1_w), mat_index=2)
            add_box_bm(bm_en, (wx_a, en_y1 - 0.02, fz0_w), (wx_a + 0.08, en_y1 + 0.08, fz1_w), mat_index=2)
            add_box_bm(bm_en, (wx_b - 0.08, en_y1 - 0.02, fz0_w), (wx_b, en_y1 + 0.08, fz1_w), mat_index=2)
            add_box_bm(bm_en, (0.5 * (wx_a + wx_b) - 0.04, en_y1, fz0_w), (0.5 * (wx_a + wx_b) + 0.04, en_y1 + 0.08, fz1_w), mat_index=2)
            # Projecting concrete sill & top lintel drip hood
            add_box_bm(bm_en, (wx_a - 0.08, en_y1, fz0_w - 0.12), (wx_b + 0.08, en_y1 + 0.22, fz0_w), bevel_r=0.006, mat_index=3)
            add_box_bm(bm_en, (wx_a - 0.06, en_y1, fz1_w), (wx_b + 0.06, en_y1 + 0.26, fz1_w + 0.10), bevel_r=0.006, mat_index=3)
            # Reflective window glass pane
            add_box_bm(bm_eng, (wx_a + 0.08, en_y1 + 0.025, fz0_w + 0.08), (wx_b - 0.08, en_y1 + 0.040, fz1_w - 0.08), mat_index=0)
        # West flank wall facing 283 (visible directly in corner_wide_day.png!): 3 crisp window bays + metal AC condensers!
        for wi_w in range(3):
            wy_a = 0.65 - wi_w * 4.40
            wy_b = wy_a + 2.25
            add_box_bm(bm_en, (en_x0 - 0.08, wy_a, fz0_w), (en_x0 + 0.02, wy_b, fz0_w + 0.08), mat_index=2)
            add_box_bm(bm_en, (en_x0 - 0.08, wy_a, fz1_w - 0.08), (en_x0 + 0.02, wy_b, fz1_w), mat_index=2)
            add_box_bm(bm_en, (en_x0 - 0.08, wy_a, fz0_w), (en_x0 + 0.02, wy_a + 0.08, fz1_w), mat_index=2)
            add_box_bm(bm_en, (en_x0 - 0.08, wy_b - 0.08, fz0_w), (en_x0 + 0.02, wy_b, fz1_w), mat_index=2)
            add_box_bm(bm_en, (en_x0 - 0.08, 0.5 * (wy_a + wy_b) - 0.04, fz0_w), (en_x0 + 0.02, 0.5 * (wy_a + wy_b) + 0.04, fz1_w), mat_index=2)
            add_box_bm(bm_en, (en_x0 - 0.22, wy_a - 0.08, fz0_w - 0.12), (en_x0, wy_b + 0.08, fz0_w), bevel_r=0.006, mat_index=3)
            add_box_bm(bm_en, (en_x0 - 0.24, wy_a - 0.06, fz1_w), (en_x0, wy_b + 0.06, fz1_w + 0.10), bevel_r=0.006, mat_index=3)
            add_box_bm(bm_eng, (en_x0 - 0.045, wy_a + 0.08, fz0_w + 0.08), (en_x0 - 0.030, wy_b - 0.08, fz1_w - 0.08), mat_index=0)
        # Compact cantilevered 2F/3F corner balcony on North face with white rail bars
        add_box_bm(bm_en, (en_x0 + 0.45, en_y1, fz0_w - 0.25), (en_x0 + 5.60, en_y1 + 0.85, fz0_w - 0.08), mat_index=1)
        for rz_b in (fz0_w + 0.22, fz0_w + 0.54, fz0_w + 0.86):
            add_box_bm(bm_en, (en_x0 + 0.48, en_y1 + 0.78, rz_b), (en_x0 + 5.56, en_y1 + 0.84, rz_b + 0.035), mat_index=3)
        for px_b in (en_x0 + 0.50, en_x0 + 2.20, en_x0 + 3.90, en_x0 + 5.52):
            add_box_bm(bm_en, (px_b - 0.02, en_y1 + 0.78, fz0_w - 0.08), (px_b + 0.02, en_y1 + 0.84, fz0_w + 0.90), mat_index=3)
    create_mesh_object(
        "Surr_EastNeighbor_Bldg",
        bm_en,
        [pal["stucco_cream"], pal["stucco_gray"], pal["alu_dark"], pal["metal_white"]],
        col,
        uv_scale=0.35,
    )
    create_mesh_object("Surr_EastNeighbor_Windows_Glass", bm_eng, [pal["sneakers_teal_glass"]], col)

    # R5 #52 & #54: Distant East Avenue Commercial/Apartment Row & Across-Street Urban Blocks (SEALS corner_wide horizon 100%!)
    bm_city = bmesh.new()
    bm_cg = bmesh.new()
    # Mats for bm_city: 0=neighbor_cream, 1=stucco_gray, 2=neighbor_warm_beige, 3=alu_dark, 4=metal_white
    east_blocks = [
        (24.90, 36.50, -22.0, 3.84, 10.6, 2),
        (37.40, 50.00, -22.0, 3.84, 8.8, 0),
        (51.00, 66.00, -22.0, 3.84, 12.2, 1),
        (67.20, 88.00, -24.0, 3.84, 9.6, 2),
        # Across the North main avenue (Y in [34.5..52.0], East of X=+14.0 -> completely outside Hero Cam cone, fills far-left horizon of corner_wide!)
        (16.00, 34.00, 34.50, 48.0, 11.4, 0),
        (35.20, 54.00, 34.50, 48.0, 9.8, 1),
        (55.20, 82.00, 34.50, 48.0, 13.0, 2),
        # Far-East avenue horizon termination block closing the street corridor visually at X=90..108
        (88.00, 106.0, -24.0, 48.0, 11.0, 1),
    ]
    for bx0, bx1, by0, by1, bh, mi_b in east_blocks:
        add_box_bm(bm_city, (bx0, by0, -0.05), (bx1, by1, bh), mat_index=mi_b)
        add_box_bm(bm_city, (bx0 - 0.06, by0 - 0.06, bh - 0.25), (bx1 + 0.06, by1 + 0.06, bh + 0.16), mat_index=4)
        # Floor spandrels, framed ribbon window mullions & 1F storefront bays facing main avenue
        y_face = by1 + 0.02 if by1 < 10.0 else by0 - 0.04
        n_fl = max(2, int(bh // 3.1))
        # 1F street storefront dark recessed base & canopy
        add_box_bm(bm_city, (bx0 + 0.45, y_face - 0.04, 0.02), (bx1 - 0.45, y_face + 0.03, 2.55), mat_index=3)
        add_box_bm(bm_city, (bx0 - 0.06, y_face - 0.04, 2.65), (bx1 + 0.06, y_face + 0.34 if by1 < 10.0 else y_face - 0.34, 2.86), mat_index=3)
        for fi_c in range(1, n_fl):
            fz_c = fi_c * 3.05
            wz_a, wz_b = fz_c + 0.55, min(bh - 0.45, fz_c + 2.15)
            add_box_bm(bm_city, (bx0 - 0.04, y_face - 0.03, fz_c), (bx1 + 0.04, y_face + 0.06, fz_c + 0.24), mat_index=3)
            add_box_bm(bm_city, (bx0 + 0.55, y_face - 0.02, wz_a - 0.07), (bx1 - 0.55, y_face + 0.05, wz_a), mat_index=3)
            add_box_bm(bm_city, (bx0 + 0.55, y_face - 0.02, wz_b), (bx1 - 0.55, y_face + 0.05, wz_b + 0.07), mat_index=3)
            add_box_bm(bm_cg, (bx0 + 0.65, y_face - 0.01, wz_a), (bx1 - 0.65, y_face + 0.02, wz_b), mat_index=0)
            # Crisp dark vertical window mullions every ~2.2m so avenue buildings read as real architecture
            n_m = max(3, int((bx1 - bx0 - 1.3) // 2.1))
            for mi_w in range(n_m + 1):
                mx_w = (bx0 + 0.65) + mi_w * ((bx1 - bx0 - 1.30) / float(n_m))
                add_box_bm(bm_city, (mx_w - 0.045, y_face - 0.02, wz_a), (mx_w + 0.045, y_face + 0.05, wz_b), mat_index=3)
        # West flank window band + vertical mullions on buildings facing corner_wide
        if bx0 > 24.0 and by1 < 10.0:
            for fi_c in range(1, n_fl):
                fz_c = fi_c * 3.05
                wz_a, wz_b = fz_c + 0.55, min(bh - 0.45, fz_c + 2.15)
                add_box_bm(bm_city, (bx0 - 0.04, by1 - 8.1, wz_a - 0.07), (bx0 + 0.02, by1 - 0.7, wz_a), mat_index=3)
                add_box_bm(bm_city, (bx0 - 0.04, by1 - 8.1, wz_b), (bx0 + 0.02, by1 - 0.7, wz_b + 0.07), mat_index=3)
                add_box_bm(bm_cg, (bx0 - 0.02, by1 - 8.0, wz_a), (bx0 + 0.01, by1 - 0.8, wz_b), mat_index=0)
                for my_i in range(5):
                    my_w = (by1 - 8.0) + my_i * 1.80
                    add_box_bm(bm_city, (bx0 - 0.04, my_w - 0.045, wz_a), (bx0 + 0.02, my_w + 0.045, wz_b), mat_index=3)
    # Distant East Avenue Streetlamps with grounded base plinths (`#54`)
    for lx_e in (18.5, 32.0, 46.0, 62.0):
        add_cyl_bm(bm_city, (lx_e, 15.65, -0.02), (lx_e, 15.65, 0.18), 0.18, 0.14, seg=8, mat_index=3)
        add_cyl_bm(bm_city, (lx_e, 15.65, 0.18), (lx_e, 15.65, 5.10), 0.065, 0.048, seg=10, mat_index=3)
        add_cyl_bm(bm_city, (lx_e, 15.65, 5.05), (lx_e, 16.45, 5.25), 0.040, 0.035, seg=8, mat_index=3)
        add_box_bm(bm_city, (lx_e - 0.12, 16.32, 5.18), (lx_e + 0.12, 16.72, 5.30), mat_index=4)
    create_mesh_object(
        "Surr_EastAvenue_CityBlocks",
        bm_city,
        [pal["neighbor_cream"], pal["stucco_gray"], pal["neighbor_warm_beige"], pal["alu_dark"], pal["metal_white"]],
        col,
        uv_scale=0.25,
    )
    create_mesh_object("Surr_EastAvenue_CityBlocks_Glass", bm_cg, [pal["sneakers_teal_glass"]], col)
