"""Canon anime-textured 283 Production rooms built directly inside verified 0381 shell bounds:
  1. 2F NE Meeting Room (00623 / 00640 / 00641 / 00965 — replacing SCSP 0610 red-brick room)
  2. 1F SE Sub-Warehouse (00329 / 00869 — 下の倉庫 / あさひの秘密基地)
  3. 3F SE Main Warehouse (00109 / 00322 / 00902 — 上の倉庫)

Every material avoids the substring 'glass' so Three.js WebGL walkthrough treats all opaque
surfaces cleanly. Props leave doorways, spawns, and window center sightlines 100% unobstructed.
"""
import math
import os
import bpy
import bmesh
from mathutils import Vector
from .config import B, TEX
from .lightmap_baker import bake_room_ao
from .util import box, cylinder, sphere, quad, prism, tag, uv_world
from . import external_props
from .props_hero_283 import (
    bevel_box,
    add_contact_shadow,
    build_hero_meeting_chair,
    build_hero_e1_door_leaf,
    build_hero_areca_palm_00623,
    build_hero_closed_laptop_hq,
    build_hero_tablet_hq,
    build_hero_louver_cabinet_00623,
    build_hero_file_rack_00623,
    build_hero_cube_shelf_00623,
    build_hero_rolling_whiteboard_00623,
    build_hero_partition_foot,
    build_hero_ceil_dome_00560,
    build_hero_electric_guitar,
    build_hero_storage_tote,
    build_hero_jerrycan,
    build_hero_draped_garment,
    build_hero_teddy_bear,
    build_hero_zip_wardrobes,
    build_hero_leaning_mirror_assembly,
    build_hero_warehouse_table_props,
    build_hero_striped_cat_and_dino,
    build_hero_drawer_cabinet,
)


def _uv_box(name, p0, p1, mat, col, uv_scale=1.0):
    return box(name, p0, p1, mat, col, uv_scale)


def _cardboard_box(name, x0, y0, z0, dx, dy, dz, mat, col):
    """Box with whole-face UV mapping [0..1] so cardboard tape & shipping label align cleanly."""
    ob = box(name, (x0, y0, z0), (x0 + dx, y0 + dy, z0 + dz), mat, col, 1.0)
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    uvl = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            c = l.vert.co
            if ax == 2:
                # Top/bottom faces show clean kraft cardboard + packing tape band only (no repeated label text)
                u = (c.x - x0) / max(0.05, dx)
                v = 0.78 + 0.21 * ((c.y - y0) / max(0.05, dy))
            elif ax == 0:
                u_raw = (c.y - y0) / max(0.05, dy)
                u = (1.0 - u_raw) if n.x < 0 else u_raw
                v = (c.z - z0) / max(0.05, dz)
            else:
                u_raw = (c.x - x0) / max(0.05, dx)
                u = (1.0 - u_raw) if n.y > 0 else u_raw
                v = (c.z - z0) / max(0.05, dz)
            l[uvl].uv = (u, v)
    bm.to_mesh(me)
    bm.free()
    return ob


def _add_shelving_unit(prefix, x0, x1, y0, y1, z_bot, z_top, n_tiers, frame_mat, col, post_r=0.016, shelf_h=0.024):
    """Open 4-post steel/chrome shelving rack with inner shelf boards (zero post/shelf BVH overlap)."""
    post_w = post_r * 2.0
    xs = (x0, x1 - post_w)
    ys = (y0, y1 - post_w)
    for pi, px in enumerate(xs):
        for pj, py in enumerate(ys):
            box(f'{prefix}_Post_{pi}{pj}', (px, py, z_bot), (px + post_w, py + post_w, z_top), frame_mat, col)
    # Place shelves strictly between the 4 corner posts in X & Y
    sx0, sx1 = x0 + post_w + 0.002, x1 - post_w - 0.002
    sy0, sy1 = y0 + post_w + 0.002, y1 - post_w - 0.002
    zs = []
    usable_h = (z_top - z_bot) - 0.08
    for ti in range(n_tiers):
        sz0 = z_bot + 0.06 + ti * (usable_h / max(1, n_tiers - 1))
        box(f'{prefix}_Shelf_{ti}', (sx0, sy0, sz0), (sx1, sy1, sz0 + shelf_h), frame_mat, col)
        # Side & back rail spans between posts
        box(f'{prefix}_SideW_{ti}', (x0 + 0.004, sy0, sz0 + 0.004), (x0 + post_w - 0.004, sy1, sz0 + shelf_h - 0.004), frame_mat, col)
        box(f'{prefix}_SideE_{ti}', (x1 - post_w + 0.004, sy0, sz0 + 0.004), (x1 - 0.004, sy1, sz0 + shelf_h - 0.004), frame_mat, col)
        zs.append(sz0 + shelf_h)
    return zs


def _add_palm_tree(prefix, cx, cy, z0, trunk_mat, leaf_mat, pot_mat, col):
    """Potted multi-stem palm/dracaena matching the NW corner plant in 00623.jpg."""
    # Dark planter pot + soil disc
    cylinder(f'{prefix}_Pot', (cx, cy, z0), 0.16, 0.34, pot_mat, col, seg=14, r_top=0.20)
    cylinder(f'{prefix}_Soil', (cx, cy, z0 + 0.342), 0.18, 0.02, trunk_mat, col, seg=12)
    # 3 slim branching stems (non-overlapping bases)
    stems = [
        (cx - 0.04, cy + 0.02, 1.38),
        (cx + 0.05, cy - 0.03, 1.15),
        (cx + 0.01, cy + 0.06, 0.92),
    ]
    for si, (sx, sy, sh) in enumerate(stems):
        cylinder(f'{prefix}_Stem_{si}', (sx, sy, z0 + 0.365), 0.018, sh, trunk_mat, col, seg=8, r_top=0.011)
        crown_z = z0 + 0.37 + sh
        n_fronds = 7 if si == 0 else 5
        for fi in range(n_fronds):
            ang = fi * (2.0 * math.pi / n_fronds) + si * 0.45
            r_in = 0.04
            r_mid = 0.24
            r_out = 0.44
            ca, sa = math.cos(ang), math.sin(ang)
            nx, ny = -sa, ca
            p_base = (sx + r_in * ca, sy + r_in * sa, crown_z + 0.02)
            p_mL = (sx + r_mid * ca + 0.05 * nx, sy + r_mid * sa + 0.05 * ny, crown_z + 0.14)
            p_mR = (sx + r_mid * ca - 0.05 * nx, sy + r_mid * sa - 0.05 * ny, crown_z + 0.14)
            p_tip = (sx + r_out * ca, sy + r_out * sa, crown_z - 0.10)
            bm = bmesh.new()
            v0 = bm.verts.new(p_base)
            v1 = bm.verts.new(p_mL)
            v2 = bm.verts.new(p_tip)
            v3 = bm.verts.new(p_mR)
            bm.faces.new((v0, v1, v2, v3))
            me = bpy.data.meshes.new(f'{prefix}_Leaf_{si}_{fi}')
            bm.to_mesh(me)
            bm.free()
            me.materials.append(leaf_mat)
            ob = bpy.data.objects.new(me.name, me)
            col.objects.link(ob)
            uv_world(ob, 0.5)


def _add_swivel_chair(prefix, cx, cy, z0, face_dir_x, seat_mat, base_mat, col):
    """Office swivel chair with 5-star caster base, gas lift, padded seat, spine & arched backrest."""
    # Center hub + 5 spokes (radial, clean, zero overlap)
    cylinder(f'{prefix}_Hub', (cx, cy, z0 + 0.05), 0.045, 0.04, base_mat, col, seg=10)
    for k in range(5):
        a = k * (2.0 * math.pi / 5.0) + 0.2
        ca, sa = math.cos(a), math.sin(a)
        x_end, y_end = cx + 0.23 * ca, cy + 0.23 * sa
        cylinder(f'{prefix}_Wheel_{k}', (x_end, y_end, z0 + 0.002), 0.026, 0.046, base_mat, col, seg=8)
        # Flat spoke leg
        lx0, ly0 = cx + 0.046 * ca, cy + 0.046 * sa
        lx1, ly1 = cx + 0.202 * ca, cy + 0.202 * sa
        quad(
            f'{prefix}_Spoke_{k}',
            [(lx0, ly0, z0 + 0.07), (lx1, ly1, z0 + 0.05), (lx1, ly1, z0 + 0.075), (lx0, ly0, z0 + 0.088)],
            base_mat, col,
        )
    # Gas lift piston (stops 2mm below SeatArm z0+0.36)
    cylinder(f'{prefix}_Stem', (cx, cy, z0 + 0.092), 0.024, 0.266, base_mat, col, seg=10)
    # Upholstered seat cushion
    box(f'{prefix}_Seat', (cx - 0.22, cy - 0.22, z0 + 0.394), (cx + 0.22, cy + 0.22, z0 + 0.47), seat_mat, col)
    # Spine bar strictly above & clear behind seat cushion (-face_dir_x points away from table!)
    bx = cx - face_dir_x * 0.250
    box(f'{prefix}_Spine', (bx - 0.022, cy - 0.035, z0 + 0.43), (bx + 0.022, cy + 0.035, z0 + 0.72), base_mat, col)
    # Connective bracket under seat to spine
    bx_link0 = min(cx, bx - face_dir_x * 0.022)
    bx_link1 = max(cx, bx + face_dir_x * 0.022)
    box(f'{prefix}_SeatArm', (bx_link0, cy - 0.035, z0 + 0.36), (bx_link1, cy + 0.035, z0 + 0.392), base_mat, col)
    # Rounded backrest cushion strictly behind Spine
    rx0 = bx - face_dir_x * 0.056 if face_dir_x > 0 else bx + 0.024
    rx1 = bx - 0.024 if face_dir_x > 0 else bx - face_dir_x * 0.056
    box(f'{prefix}_Back', (min(rx0, rx1), cy - 0.21, z0 + 0.56), (max(rx0, rx1), cy + 0.21, z0 + 0.98), seat_mat, col)


def _add_potted_succulent(prefix, cx, cy, z0, pot_mat, leaf_mat, col, scale=1.0):
    box(f'{prefix}_Pot', (cx - 0.045 * scale, cy - 0.045 * scale, z0),
        (cx + 0.045 * scale, cy + 0.045 * scale, z0 + 0.075 * scale), pot_mat, col)
    for bi in range(4):
        a = bi * (math.pi / 2.0) + 0.35
        bx = cx + 0.018 * scale * math.cos(a)
        by = cy + 0.018 * scale * math.sin(a)
        cylinder(f'{prefix}_Sprout_{bi}', (bx, by, z0 + 0.077 * scale),
                 0.014 * scale, 0.08 * scale, leaf_mat, col, seg=6, r_top=0.003 * scale)


# =============================================================================
# 1. CANON 2F NE MEETING ROOM (00623 / 00640 / 00641 / 00965)
# =============================================================================
def _build_l_floor_00623(
    name,
    z_bot,
    z_top,
    mat,
    col,
    ax0=4.756,
    mx0=6.480,
    mx1=11.365,
    ay0=-3.450,
    ay1=-0.770,
    my0=-4.678,
    my1=3.412,
    uv_scale=0.72,
):
    """Build ONE seamless watertight L-shaped slab (alcove + main room) w/ continuous E-W plank UVs."""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    grid_rects = [
        (ax0, mx0, ay0, ay1),
        (mx0, mx1, my0, ay0),
        (mx0, mx1, ay0, ay1),
        (mx0, mx1, ay1, my1),
    ]
    top_v = {}
    bot_v = {}

    def _get_v(cache, x, y, z):
        key = (round(x, 4), round(y, 4))
        if key not in cache:
            cache[key] = bm.verts.new((x, y, z))
        return cache[key]

    for rx0, rx1, ry0, ry1 in grid_rects:
        t0 = _get_v(top_v, rx0, ry0, z_top)
        t1 = _get_v(top_v, rx1, ry0, z_top)
        t2 = _get_v(top_v, rx1, ry1, z_top)
        t3 = _get_v(top_v, rx0, ry1, z_top)
        ft = bm.faces.new((t0, t1, t2, t3))
        ft.smooth = False
        b0 = _get_v(bot_v, rx0, ry0, z_bot)
        b1 = _get_v(bot_v, rx1, ry0, z_bot)
        b2 = _get_v(bot_v, rx1, ry1, z_bot)
        b3 = _get_v(bot_v, rx0, ry1, z_bot)
        fb = bm.faces.new((b3, b2, b1, b0))
        fb.smooth = False

    # Outer boundary side walls CCW around the L-contour
    l_ring = [
        (ax0, ay0), (mx0, ay0), (mx0, my0), (mx1, my0),
        (mx1, my1), (mx0, my1), (mx0, ay1), (ax0, ay1),
    ]
    for i in range(len(l_ring)):
        ax, ay = l_ring[i]
        bx, by = l_ring[(i + 1) % len(l_ring)]
        bm.faces.new((
            _get_v(bot_v, ax, ay, z_bot),
            _get_v(bot_v, bx, by, z_bot),
            _get_v(top_v, bx, by, z_top),
            _get_v(top_v, ax, ay, z_top),
        ))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # Assign seamless E-W oak plank UVs across entire slab
    for f in bm.faces:
        for lp in f.loops:
            c = lp.vert.co
            lp[uvl].uv = (c.x * uv_scale, c.y * uv_scale)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


def _build_welded_alcove_west_liner(name, x0, x1, y_min, y_door0, y_door1, y_max, z_bot, z_door_top, z_top, mat, col, uv_scale=2.2):
    """Build ONE watertight welded U-shaped alcove west wall cleanly notched around E1 doorway (zero vertical seams!)."""
    bm = bmesh.new()
    ys = [y_min, y_door0, y_door1, y_max]
    zs = [z_bot, z_door_top, z_top]
    # Cells: (yi, zi) -> (0,0) South pier, (0,1) SW top, (1,1) Door header, (2,1) NW top, (2,0) North pier
    cells = {(0, 0), (0, 1), (1, 1), (2, 0), (2, 1)}
    vx0, vx1 = {}, {}

    def _gv(cache, y, z, x):
        k = (round(y, 4), round(z, 4))
        if k not in cache:
            cache[k] = bm.verts.new((x, y, z))
        return cache[k]

    for yi, zi in cells:
        y0, y1, z0, z1 = ys[yi], ys[yi + 1], zs[zi], zs[zi + 1]
        bm.faces.new((_gv(vx1, y0, z0, x1), _gv(vx1, y1, z0, x1), _gv(vx1, y1, z1, x1), _gv(vx1, y0, z1, x1)))
        bm.faces.new((_gv(vx0, y1, z0, x0), _gv(vx0, y0, z0, x0), _gv(vx0, y0, z1, x0), _gv(vx0, y1, z1, x0)))
        for dy, dz, pa, pb in (
            (0, -1, (y0, z0), (y1, z0)),
            (1,  0, (y1, z0), (y1, z1)),
            (0,  1, (y1, z1), (y0, z1)),
            (-1, 0, (y0, z1), (y0, z0)),
        ):
            if (yi + dy, zi + dz) not in cells:
                bm.faces.new((_gv(vx0, pa[0], pa[1], x0), _gv(vx0, pb[0], pb[1], x0),
                              _gv(vx1, pb[0], pb[1], x1), _gv(vx1, pa[0], pa[1], x1)))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uvl = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for lp in f.loops:
            p = lp.vert.co
            lp[uvl].uv = ((p.x * uv_scale, p.y * uv_scale) if ax == 2 else
                          ((p.y * uv_scale, p.z * uv_scale) if ax == 0 else (p.x * uv_scale, p.z * uv_scale)))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


def _build_3d_venetian_blinds_00623(name, x0, x1, y_c, z_bot, z_top, slat_mat, rim_mat, chrome_mat, col, cord_mat=None):
    """Build real 3D tilted 00623.jpg pearly-silver Venetian blinds w/ headrail, 44 dense slats, ladder cords & wand."""
    parts = [
        bevel_box(f'{name}_Headrail', (x0, y_c - 0.015, z_top - 0.044), (x1, y_c + 0.015, z_top), rim_mat, col, r=0.003),
        bevel_box(f'{name}_BotRail',  (x0, y_c - 0.013, z_bot), (x1, y_c + 0.013, z_bot + 0.020), rim_mat, col, r=0.003),
    ]
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    n_slats = 44
    zs0, zs1 = z_bot + 0.036, z_top - 0.060
    ang = math.radians(46.0)
    dy_h = 0.016 * math.cos(ang)
    dz_h = 0.016 * math.sin(ang)
    th = 0.0018
    for i in range(n_slats):
        cz = zs0 + i * ((zs1 - zs0) / (n_slats - 1))
        # Upper and lower faces of thin angled slat extruded X0..X1
        prof = [
            (y_c - dy_h, cz - dz_h - th * 0.5),
            (y_c + dy_h, cz + dz_h - th * 0.5),
            (y_c + dy_h, cz + dz_h + th * 0.5),
            (y_c - dy_h, cz - dz_h + th * 0.5),
        ]
        vw = [bm.verts.new((x0 + 0.002, py, pz)) for py, pz in prof]
        ve = [bm.verts.new((x1 - 0.002, py, pz)) for py, pz in prof]
        fs = [bm.faces.new(list(reversed(vw))), bm.faces.new(ve)]
        for k in range(4):
            kn = (k + 1) % 4
            fs.append(bm.faces.new((vw[k], ve[k], ve[kn], vw[kn])))
        for f_s in fs:
            for lp in f_s.loops:
                lp[uvl].uv = (lp.vert.co.x * 0.4, (lp.vert.co.z - zs0) * 0.8)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    parts.append(bpy.data.objects.new(f'{name}_Slats', bpy.data.meshes.new(f'{name}_Slats')))
    bm.to_mesh(parts[-1].data); bm.free()
    parts[-1].data.materials.append(slat_mat)
    col.objects.link(parts[-1])

    # 5 vertical braided ladder lift cords + brushed chrome tilt wand (strictly clear of slats & casing)
    c_mat = cord_mat if cord_mat is not None else rim_mat
    for ci, cx_c in enumerate((x0 + 0.55, x0 + 1.32, x0 + 1.90, x0 + 2.65, x0 + 3.42)):
        parts.append(cylinder(f'{name}_Cord_{ci}', (cx_c, y_c - 0.0145, z_bot + 0.021), 0.0014, z_top - z_bot - 0.067, c_mat, col, seg=6))
    parts.append(cylinder(f'{name}_Wand', (x0 + 0.14, y_c - 0.023, z_bot + 0.48), 0.0038, 0.90, chrome_mat, col, seg=8))
    return bpy.data.objects.get(f'{name}_Slats') or parts[0], parts


def build_2f_meeting_00623(mats, fc):
    """Build 1:1 Canon 283 Meeting Room (00623) inside X[4.756/6.48, 11.42], Y[-4.68, 3.48], Z[4.78, 7.66]."""
    X1, Y1 = B.X1, B.Y1
    W = B.WALL
    Z0 = B.F2_FLOOR       # 4.776m
    Z_CEIL = 7.658        # 2mm clear beneath O2F_Ceil_NE (Z[7.66, 7.70])
    SX1 = B.SW_Y1         # -4.800m
    Y_WIN = Y1 - W        # 3.485m interior North face

    # --- 1) Single Watertight Seamless L-Shaped Floor & Bright Ivory Ceiling Liner ---
    _build_l_floor_00623('O2F_Meet_Floor', Z0 - 0.04, Z0, mats['meet_wood_floor'], fc)
    _build_l_floor_00623(
        'O2F_Meet_Ceil', 7.6584, 7.6596, mats['meet_ceil_white'], fc,
        ax0=4.820, mx0=6.482, mx1=11.361, ay0=-3.436, ay1=-0.784, my0=-4.646, my1=3.406, uv_scale=0.55,
    )

    # --- 2) Uniform Warm-Cream Plaster Liners (incl. E1 Alcove West face covering 0010_04!) & Continuous Oak Baseboard ---
    box('O2F_Meet_LinerE',      (X1 - W - 0.060, SX1 + 0.155, Z0 + 0.002), (X1 - W - 0.032, Y_WIN - 0.077, Z_CEIL), mats['meet_wall_cream'], fc, 2.2)
    box('O2F_Meet_LinerS',      (6.482, SX1 + 0.122, Z0 + 0.002), (X1 - W - 0.062, SX1 + 0.152, Z_CEIL), mats['meet_wall_cream'], fc, 2.2)
    box('O2F_Meet_LinerN_W',    (6.482, Y_WIN - 0.075, Z0 + 0.002), (B.WIN2FE_X0 - 0.002, Y_WIN - 0.064, Z_CEIL), mats['meet_wall_cream'], fc, 2.0)
    box('O2F_Meet_LinerN_E',    (B.WIN2FE_X1 + 0.002, Y_WIN - 0.075, Z0 + 0.002), (X1 - W - 0.062, Y_WIN - 0.064, Z_CEIL), mats['meet_wall_cream'], fc, 2.0)
    box('O2F_Meet_LinerN_Sill', (B.WIN2FE_X0, Y_WIN - 0.075, Z0 + 0.002), (B.WIN2FE_X1, Y_WIN - 0.064, B.WIN2FE_Z0 - 0.002), mats['meet_wall_cream'], fc, 2.0)
    box('O2F_Meet_LinerN_Hdr',  (B.WIN2FE_X0, Y_WIN - 0.075, B.WIN2FE_Z1 + 0.002), (B.WIN2FE_X1, Y_WIN - 0.064, Z_CEIL), mats['meet_wall_cream'], fc, 2.0)
    box('O2F_Meet_LinerNW_Gap', (6.482, Y_WIN - 0.095, Z0 + 0.002), (B.WIN2FE_X0 - 0.002, Y_WIN - 0.077, Z_CEIL), mats['meet_wall_cream'], fc, 2.0)
    # Welded single U-frame alcove West liner (X[4.772, 4.818] clear of 0010_04 & E1_Casing, ZERO doorway header seams!)
    _build_welded_alcove_west_liner(
        'O2F_Meet_LinerAlcW', 4.772, 4.818, -3.438, -3.221, -2.369, -0.782, Z0 + 0.002, 6.838, Z_CEIL,
        mats['meet_wall_cream'], fc, uv_scale=2.2,
    )
    # NW Corner Pillar (clear South of WinOak Y_WIN-0.097)
    box('O2F_Meet_PillarNW', (6.482, 3.220, Z0 + 0.002), (6.678, Y_WIN - 0.097, Z_CEIL), mats['meet_wall_cream'], fc, 1.8)

    # Continuous warm-oak baseboard skirting around every wall & flush mitered outer corners (zero gaps, zero BVH overlaps)
    box('O2F_Meet_BaseE',       (X1 - W - 0.074, SX1 + 0.155, Z0 + 0.002), (X1 - W - 0.061, Y_WIN - 0.077, Z0 + 0.085), mats['meet_wood_oak'], fc, 1.0)
    box('O2F_Meet_BaseS',       (6.482, SX1 + 0.153, Z0 + 0.002), (X1 - W - 0.075, SX1 + 0.166, Z0 + 0.085), mats['meet_wood_oak'], fc, 1.0)
    box('O2F_Meet_BaseN',       (6.680, Y_WIN - 0.090, Z0 + 0.002), (X1 - W - 0.075, Y_WIN - 0.077, Z0 + 0.085), mats['meet_wood_oak'], fc, 1.0)
    box('O2F_Meet_BasePillarE', (6.680, 3.220, Z0 + 0.002), (6.693, Y_WIN - 0.092, Z0 + 0.085), mats['meet_wood_oak'], fc, 1.0)
    box('O2F_Meet_BasePillarS', (6.482, 3.205, Z0 + 0.002), (6.693, 3.218, Z0 + 0.085), mats['meet_wood_oak'], fc, 1.0)
    box('O2F_Meet_BaseW_N',     (6.482, -0.780, Z0 + 0.002), (6.495, 3.203, Z0 + 0.085), mats['meet_wood_oak'], fc, 1.0)
    box('O2F_Meet_BaseW_S',     (6.482, SX1 + 0.167, Z0 + 0.002), (6.495, -3.440, Z0 + 0.085), mats['meet_wood_oak'], fc, 1.0)
    box('O2F_Meet_BaseAlcN',    (4.820, -0.794, Z0 + 0.002), (6.495, -0.781, Z0 + 0.085), mats['meet_wood_oak'], fc, 1.0)
    box('O2F_Meet_BaseAlcS',    (4.820, -3.439, Z0 + 0.002), (6.495, -3.426, Z0 + 0.085), mats['meet_wood_oak'], fc, 1.0)
    box('O2F_Meet_BaseAlcW_S',  (4.820, -3.424, Z0 + 0.002), (4.833, -3.277, Z0 + 0.085), mats['meet_wood_oak'], fc, 1.0)
    box('O2F_Meet_BaseAlcW_N',  (4.820, -2.313, Z0 + 0.002), (4.833, -0.796, Z0 + 0.085), mats['meet_wood_oak'], fc, 1.0)

    # Clean swung-open E1 Solid-Wood + Vision-Slit Door Leaf (single casing, zero dragged dark frame!)
    build_hero_e1_door_leaf(
        'O2F_Meet_E1_Door', (4.800, -2.418), 0.772, Z0 + 0.008, Z0 + 2.032, +85.0,
        mats['wood_desk'], mats['chrome'], mats['glass_clear'], fc,
    )

    # --- 3) Signature Smooth Flush Round Ceiling Dome Lamps (00560.jpg / 00623.jpg) ---
    build_hero_ceil_dome_00560('O2F_Meet_CeilDome_Main', 8.80, 0.70, 7.656, 0.46, mats['trim_silver'], mats['lamp_warm'], fc)
    build_hero_ceil_dome_00560('O2F_Meet_CeilDome_S',    8.60, -2.55, 7.656, 0.34, mats['trim_silver'], mats['lamp_warm'], fc)

    # --- 4) North Window Beveled Oak Frame & Full-Height 3D Tilted Grey Venetian Blinds (00623.jpg) ---
    bevel_box('O2F_Meet_WinOak_W', (B.WIN2FE_X0 + 0.002, Y_WIN - 0.095, B.WIN2FE_Z0), (B.WIN2FE_X0 + 0.052, Y_WIN - 0.077, B.WIN2FE_Z1), mats['meet_wood_oak'], fc, r=0.004)
    bevel_box('O2F_Meet_WinOak_E', (B.WIN2FE_X1 - 0.052, Y_WIN - 0.095, B.WIN2FE_Z0), (B.WIN2FE_X1 - 0.002, Y_WIN - 0.077, B.WIN2FE_Z1), mats['meet_wood_oak'], fc, r=0.004)
    bevel_box('O2F_Meet_WinOak_B', (B.WIN2FE_X0 + 0.002, Y_WIN - 0.095, B.WIN2FE_Z0 - 0.052), (B.WIN2FE_X1 - 0.002, Y_WIN - 0.077, B.WIN2FE_Z0 - 0.002), mats['meet_wood_oak'], fc, r=0.004)
    bevel_box('O2F_Meet_WinOak_T', (B.WIN2FE_X0 + 0.002, Y_WIN - 0.095, B.WIN2FE_Z1 + 0.002), (B.WIN2FE_X1 - 0.002, Y_WIN - 0.077, B.WIN2FE_Z1 + 0.052), mats['meet_wood_oak'], fc, r=0.004)
    _build_3d_venetian_blinds_00623(
        'O2F_Meet_Blinds3D', B.WIN2FE_X0 + 0.056, B.WIN2FE_X1 - 0.056, Y_WIN - 0.045,
        B.WIN2FE_Z0 + 0.044, B.WIN2FE_Z1 - 0.004, mats['trim_white'], mats['trim_silver'], mats['chrome'], fc,
        cord_mat=mats['frame_dark'],
    )

    # --- 5) NW Corner Lush Feathery Areca Palm + Flush West Cork Noticeboard ---
    build_hero_areca_palm_00623(
        'O2F_Meet_CornerPlant', 7.08, 2.86, Z0 + 0.004,
        mats['concrete_dark'], mats['soil'], mats['meet_leaf_green'], mats['meet_leaf_green'],
        fc, shadow_mat=None,
    )
    bevel_box('O2F_Meet_NoticeFrTop', (6.482, 0.35, 6.80),  (6.516, 1.85, 6.86), mats['meet_wood_oak'], fc, r=0.005)
    bevel_box('O2F_Meet_NoticeFrBot', (6.482, 0.35, 5.88),  (6.516, 1.85, 5.94), mats['meet_wood_oak'], fc, r=0.005)
    bevel_box('O2F_Meet_NoticeFrS',   (6.482, 0.35, 5.942), (6.516, 0.41, 6.798), mats['meet_wood_oak'], fc, r=0.005)
    bevel_box('O2F_Meet_NoticeFrN',   (6.482, 1.79, 5.942), (6.516, 1.85, 6.798), mats['meet_wood_oak'], fc, r=0.005)
    bevel_box('O2F_Meet_NoticeTray',  (6.514, 0.37, 5.875), (6.548, 1.83, 5.896), mats['trim_silver'], fc, r=0.003)
    quad(
        'O2F_Meet_NoticeCork',
        [(6.512, 0.41, 5.94), (6.512, 1.79, 5.94), (6.512, 1.79, 6.80), (6.512, 0.41, 6.80)],
        mats['meet_corkboard'], fc, uv=((0, 0), (1, 0), (1, 1), (0, 1)),
    )
    for pi_p, (py_p, pz_p) in enumerate(((0.68, 6.66), (1.00, 6.64), (1.32, 6.66), (1.62, 6.62))):
        sphere(f'O2F_Meet_NoticePin_{pi_p}', (6.518, py_p, pz_p), 0.008, mats['chrome'], fc, seg=8, ring=6, scale=(0.5, 1.0, 1.0))

    # --- 6) Back-Right Louvered Cabinet, Slim-Sheet File Racks, 2x2 Honey-Oak Cube Shelf, Sandwiched Binders & White Plant ---
    build_hero_louver_cabinet_00623(
        'O2F_Meet_CabLouver', 9.18, 9.74, 2.98, 3.39, Z0 + 0.004,
        mats['meet_louver_body'], mats['frame_dark'], mats['concrete_dark'], mats['chrome'],
        fc, shadow_mat=None,
    )
    build_hero_file_rack_00623(
        'O2F_Meet_FileRacks', 9.21, 3.01, Z0 + 0.788,
        mats['meet_kraft_clean'], mats['meet_binder_white'],
        [mats['trim_white'], mats['meet_paper_edges'], mats['sofa_cream'], mats['plaster_grey']],
        mats['meet_schedule'], fc,
    )

    build_hero_cube_shelf_00623(
        'O2F_Meet_CubeShelf', 9.78, 10.64, 2.96, 3.392, Z0 + 0.004, Z0 + 0.880,
        mats['meet_wood_oak'], mats['meet_binder_spine'], mats['meet_binder_plain'],
        mats['meet_paper_edges'], mats['trim_silver'], mats['meet_binder_white'],
        mats['meet_box_blue_strip'], mats['frame_dark'], fc, shadow_mat=None,
    )
    external_props.import_gltf_prop(
        'O2F_Meet_CabPlant', 'hq_props/ph_potted_plant_02/potted_plant_02_1k.gltf',
        loc=(10.44, 3.17, Z0 + 0.882), rot_deg=(0.0, 0.0, 145.0),
        target_height=0.31, max_tris=5200, emit_strength=0.0, roughness_floor=0.52,
        pot_mat_override=mats['meet_ceramic_white'], collection=fc,
    )

    # --- 7) 4-Panel Blue Fabric Partition Wall + Schedules + Abstract Poster + Commercial Rolling Whiteboard ---
    px_c = 10.78
    py_start = -2.10
    panel_w = 1.18
    for pi in range(4):
        py0 = py_start + pi * panel_w
        py1 = py0 + panel_w - 0.04
        build_hero_partition_foot(
            f'O2F_Meet_PartFoot_{pi}', px_c, py0, Z0 + 0.002,
            mats['trim_silver'], mats['frame_dark'], fc, shadow_mat=None,
        )
        bevel_box(f'O2F_Meet_PartPost_{pi}', (px_c - 0.022, py0 - 0.04, Z0 + 0.036), (px_c + 0.022, py0, 7.20), mats['trim_silver'], fc, r=0.003)
        bevel_box(f'O2F_Meet_PartPanel_{pi}', (px_c - 0.018, py0 + 0.002, Z0 + 0.036), (px_c + 0.018, py1 - 0.002, 7.16), mats['meet_part_blue'], fc, r=0.002, uv_scale=1.2)
        bevel_box(f'O2F_Meet_PartCapT_{pi}', (px_c - 0.022, py0 + 0.002, 7.162), (px_c + 0.022, py1 - 0.002, 7.20), mats['trim_silver'], fc, r=0.003)
    py_end = py_start + 4 * panel_w
    build_hero_partition_foot(
        'O2F_Meet_PartFoot_4', px_c, py_end, Z0 + 0.002,
        mats['trim_silver'], mats['frame_dark'], fc, shadow_mat=None,
    )
    bevel_box('O2F_Meet_PartPost_4', (px_c - 0.022, py_end - 0.04, Z0 + 0.036), (px_c + 0.022, py_end, 7.20), mats['trim_silver'], fc, r=0.003)

    # Panel 4 framed abstract poster
    bevel_box('O2F_Meet_Poster_FrameTop', (px_c - 0.026, -1.56, 6.602), (px_c - 0.020, -1.02, 6.624), mats['trim_silver'], fc, r=0.002)
    bevel_box('O2F_Meet_Poster_FrameBot', (px_c - 0.026, -1.56, 5.680), (px_c - 0.020, -1.02, 5.702), mats['trim_silver'], fc, r=0.002)
    bevel_box('O2F_Meet_Poster_FrameS',   (px_c - 0.026, -1.56, 5.704), (px_c - 0.020, -1.542, 6.600), mats['trim_silver'], fc, r=0.002)
    bevel_box('O2F_Meet_Poster_FrameN',   (px_c - 0.026, -1.038, 5.704), (px_c - 0.020, -1.02, 6.600), mats['trim_silver'], fc, r=0.002)
    quad(
        'O2F_Meet_Poster_Abstract',
        [(px_c - 0.021, -1.039, 5.703), (px_c - 0.021, -1.541, 5.703),
         (px_c - 0.021, -1.541, 6.601), (px_c - 0.021, -1.039, 6.601)],
        mats['meet_poster'], fc,
    )
    # 4 pinned schedule & notice sheets matching 00623.jpg Panels 1, 2, 3
    for si, (sy0, sy1, sz0, sz1, smat) in enumerate((
        (1.74, 2.16, 6.02, 6.64, mats['meet_schedule']),
        (0.54, 0.96, 5.84, 6.56, mats['meet_schedule_b']),
        (-0.46, -0.08, 6.22, 6.74, mats['meet_schedule_b']),
        (-0.82, -0.44, 5.64, 6.18, mats['meet_schedule']),
    )):
        quad(
            f'O2F_Meet_Schedule_{si}',
            [(px_c - 0.021, sy1, sz0), (px_c - 0.021, sy0, sz0),
             (px_c - 0.021, sy0, sz1), (px_c - 0.021, sy1, sz1)],
            smat, fc,
        )
        for ty in (sy0 + 0.03, sy1 - 0.03):
            bevel_box(f'O2F_Meet_SchedPin_{si}_{ty:.2f}', (px_c - 0.025, ty - 0.006, sz1 - 0.026), (px_c - 0.022, ty + 0.006, sz1 - 0.014), mats['chrome'], fc, r=0.001)

    build_hero_rolling_whiteboard_00623(
        'O2F_Meet_Whiteboard', 11.08, -2.58, -1.48, Z0 + 0.002,
        mats['trim_silver'], mats['frame_dark'], mats['meet_wb_face'],
        [mats['meet_chair_navy'], mats['cleaning_pink'], mats['frame_dark']],
        fc, shadow_mat=None,
    )

    # --- 8) Center 2x4 Modular Conference Table, Pedestal Seam + Exact 4 Tabletop Props + 8 Chairs ---
    bevel_box('O2F_Meet_TableFootW', (8.30, -0.22, Z0 + 0.004), (8.798, 1.62, Z0 + 0.034), mats['frame_dark'], fc, r=0.004)
    bevel_box('O2F_Meet_TableFootE', (8.802, -0.22, Z0 + 0.004), (9.30, 1.62, Z0 + 0.034), mats['frame_dark'], fc, r=0.004)
    bevel_box('O2F_Meet_TablePedW',  (8.26, -0.28, Z0 + 0.036), (8.798, 1.68, Z0 + 0.720), mats['meet_table_base'], fc, r=0.010)
    bevel_box('O2F_Meet_TablePedE',  (8.802, -0.28, Z0 + 0.036), (9.34, 1.68, Z0 + 0.720), mats['meet_table_base'], fc, r=0.010)
    # Join pedestals cleanly into O2F_Meet_TablePed while keeping dark feet separate
    table_ped_ob = bpy.data.objects.get('O2F_Meet_TablePedW')
    pw_e = bpy.data.objects.get('O2F_Meet_TablePedE')
    if table_ped_ob and pw_e:
        with bpy.context.temp_override(active_object=table_ped_ob, selected_editable_objects=[table_ped_ob, pw_e], object=table_ped_ob):
            bpy.ops.object.join()
        table_ped_ob.name = 'O2F_Meet_TablePed'
        table_ped_ob.data.name = 'O2F_Meet_TablePed'

    # 8 beveled white modular tabletop panels (2 columns x 4 rows matching 00623.jpg hairline module seams!)
    row_spans = ((-0.580, 0.058), (0.062, 0.698), (0.702, 1.338), (1.342, 1.980))
    for ri_t, (qy0, qy1) in enumerate(row_spans):
        for ctag, qx0, qx1 in (('W', 7.920, 8.798), ('E', 8.802, 9.680)):
            bevel_box(f'O2F_Meet_TableTop_{ri_t}_{ctag}', (qx0, qy0, Z0 + 0.722), (qx1, qy1, Z0 + 0.762), mats['meet_table_white'], fc, r=0.005)

    # Exact 4 00623.jpg tabletop items: 2 white-pot center plants, closed silver laptop right, bronze tablet left
    external_props.import_gltf_prop(
        'O2F_Meet_TablePlantS', 'hq_props/ph_potted_plant_02/potted_plant_02_1k.gltf',
        loc=(8.80, 0.08, Z0 + 0.764), rot_deg=(0.0, 0.0, 25.0),
        target_height=0.20, max_tris=5200, emit_strength=0.0, roughness_floor=0.52,
        pot_mat_override=mats['meet_ceramic_white'], collection=fc,
    )
    external_props.import_gltf_prop(
        'O2F_Meet_TablePlantN', 'hq_props/ph_potted_plant_04/potted_plant_04_1k.gltf',
        loc=(8.80, 1.24, Z0 + 0.764), rot_deg=(0.0, 0.0, -35.0),
        target_height=0.21, max_tris=2200, emit_strength=0.0, roughness_floor=0.52,
        pot_mat_override=mats['meet_ceramic_white'], collection=fc,
    )
    build_hero_closed_laptop_hq(
        'O2F_Meet_Laptop', 9.34, 0.16, Z0 + 0.763, 0.0,
        mats['trim_silver'], mats['frame_dark'], mats['chrome'], fc, shadow_mat=None,
    )
    build_hero_tablet_hq(
        'O2F_Meet_Tablet', 8.24, 0.72, Z0 + 0.763, 0.0,
        mats['meet_tablet_bronze'], mats['concrete_dark'], mats['chrome'], fc, shadow_mat=None,
    )

    for ci, cy in enumerate((-0.24, 0.38, 1.00, 1.62)):
        build_hero_meeting_chair(
            f'O2F_Meet_ChairW_{ci}', 7.58, cy, Z0 + 0.004, +1.0,
            mats['meet_chair_navy'], mats['frame_dark'], fc, shadow_mat=None, shell_mat=mats['frame_dark'],
        )
        build_hero_meeting_chair(
            f'O2F_Meet_ChairE_{ci}', 10.02, cy, Z0 + 0.004, -1.0,
            mats['meet_chair_navy'], mats['frame_dark'], fc, shadow_mat=None, shell_mat=mats['frame_dark'],
        )

    # --- 9) Pure Short-Range Geometric AO Bake (UV1) + Real-Time PBR Tagging (No GI Blotches) ---
    bpy.context.view_layer.update()
    ao_include_exact = {
        'O2F_Meet_Floor', 'O2F_Meet_Ceil',
        'O2F_Meet_LinerE', 'O2F_Meet_LinerS',
        'O2F_Meet_LinerN_W', 'O2F_Meet_LinerN_E',
        'O2F_Meet_LinerN_Sill', 'O2F_Meet_LinerN_Hdr',
        'O2F_Meet_LinerNW_Gap', 'O2F_Meet_LinerAlcW',
        'O2F_Meet_PillarNW', 'O2F_KitWall_L', 'O2F_E2_Wall_L',
        'O2F_Meet_TablePed',
    }
    all_meet_objs = [
        o for o in bpy.data.objects
        if o.type == 'MESH' and len(o.data.polygons) > 0 and (
            o.name.startswith('O2F_Meet_')
            or o.name.startswith('O2F_E1_')
            or o.name in ('O2F_KitWall_L', 'O2F_E2_Wall_L')
        )
    ]
    ao_target_objs = []
    for ob in all_meet_objs:
        ob['rt_room_id'] = 'meet_00623'
        ob.data['rt_room_id'] = 'meet_00623'
        if ob.name == 'O2F_Meet_Ceil':
            ob['indoor_ceil_lift'] = 1.55
            ob.data['indoor_ceil_lift'] = 1.55
        no_sh = (
            ob.name in ('O2F_Meet_Ceil', 'O2F_Meet_CeilDome_Main', 'O2F_Meet_CeilDome_S',
                        'O2F_Meet_Poster_Abstract', 'O2F_Meet_NoticeCork',
                        'O2F_Meet_Blinds3D_Slats', 'O2F_Meet_CornerPlant',
                        'O2F_Meet_TablePlantS', 'O2F_Meet_TablePlantN', 'O2F_Meet_CabPlant')
            or ob.name.startswith('O2F_Meet_Schedule_')
        )
        if no_sh:
            ob['no_cast_shadow'] = True
            ob.data['no_cast_shadow'] = True
        if ob.name in ao_include_exact or ob.name.startswith('O2F_Meet_PartPanel_') or ob.name.startswith('O2F_Meet_TableTop_'):
            ao_target_objs.append(ob)

    # Clean, airy, office-style soft overhead shadow on horizontal floor/tabletop ONLY
    # (vertical walls & TablePed never enter occ/unocc grazing division -> 100% zero noise!)
    meet_area_lights = [
        {
            'name': 'OverheadSoftSun',
            'type': 'SUN',
            'direction': (0.04, -0.12, -1.0),
            'angle_deg': 16.0,
            'energy': 3.5,
        },
    ]
    meet_shadow_exclude = (
        'O2F_Meet_Floor', 'O2F_Meet_Ceil', 'O2F_KitWall_L', 'O2F_E2_Wall_L', 'O2F_Meet_PillarNW',
        'O2F_Meet_Liner', 'O2F_Meet_CeilDome_', 'O2F_Meet_Blinds3D_', 'O2F_Meet_WinOak_',
        'O2F_Meet_NoticeCork', 'O2F_Meet_Base', 'O2F_Meet_Poster_', 'O2F_Meet_Schedule_',
        'O2F_Meet_SchedPin_', 'O2F_Meet_CornerPlant', 'O2F_Meet_TablePlant', 'O2F_Meet_CabPlant',
        'B283_', 'O2F_Ceil_', 'SCSPInt_',
    )
    meet_window_portal = [
        {
            'name': 'NorthWindowPortal',
            'type': 'AREA',
            'shape': 'RECTANGLE',
            'loc': (8.64, 3.28, 6.42),
            'target': (8.64, -0.30, 5.20),
            'size': 3.55,
            'size_y': 1.48,
            'energy': 140.0,
            'spread_deg': 130.0,
        },
    ]
    meet_win_shadow_exclude = meet_shadow_exclude
    direct_receive_objs = [
        ob for ob in ao_target_objs
        if ob.name == 'O2F_Meet_Floor' or ob.name.startswith('O2F_Meet_TableTop_')
    ]
    ceil_halo_objs = [ob for ob in ao_target_objs if ob.name == 'O2F_Meet_Ceil']
    bake_room_ao(
        room_tag='meet_00623',
        ao_target_objs=ao_target_objs,
        room_bounds=(4.0, -5.2, 4.6, 12.0, 4.8, 7.8),
        out_png_path=os.path.join(TEX, 'ao_meet_00623.png'),
        ao_map_url='/assets/textures/ao_meet_00623.png',
        ao_intensity=1.0,
        res=2048,
        ao_distance=0.95,
        ao_distance_near=0.14,
        samples=32,
        area_lights=meet_area_lights,
        direct_samples=128,
        direct_shadow_exclude=meet_shadow_exclude,
        direct_receive_objs=direct_receive_objs,
        direct_shadow_casters=all_meet_objs,
        window_portal_lights=meet_window_portal,
        window_samples=64,
        window_shadow_exclude=meet_win_shadow_exclude,
        window_shadow_casters=all_meet_objs,
        ceil_halo_objs=ceil_halo_objs,
        ceil_halo_lamps=[(8.80, 0.70, 7.656, 2.35, 1.0), (8.60, -2.55, 7.656, 1.75, 0.85)],
        ao_floor=0.34,
        dir_floor=0.44,
    )

    # Clean 2048 Hero Props UV1 atlas (pure noise-free dual-scale AO + window portal, zero grazing lamp division!)
    prop_ao_exact = {
        'O2F_Meet_CubeShelf_Body', 'O2F_Meet_CubeTopBox',
        'O2F_Meet_CabLouver_Body', 'O2F_Meet_Whiteboard', 'O2F_Meet_E1_Door',
        'O2F_Meet_NoticeFrTop', 'O2F_Meet_NoticeFrBot', 'O2F_Meet_NoticeFrS',
        'O2F_Meet_NoticeFrN', 'O2F_Meet_NoticeTray',
        'O2F_Meet_Laptop', 'O2F_Meet_Tablet',
    }
    prop_ao_objs = [
        ob for ob in all_meet_objs
        if ob.name in prop_ao_exact
        or ob.name.startswith('O2F_Meet_ChairW_')
        or ob.name.startswith('O2F_Meet_ChairE_')
    ]
    bake_room_ao(
        room_tag='meet_00623_props',
        ao_target_objs=prop_ao_objs,
        room_bounds=(4.0, -5.2, 4.6, 12.0, 4.8, 7.8),
        out_png_path=os.path.join(TEX, 'ao_meet_00623_props.png'),
        ao_map_url='/assets/textures/ao_meet_00623_props.png',
        ao_intensity=1.0,
        res=2048,
        ao_distance=0.55,
        ao_distance_near=0.12,
        samples=24,
        area_lights=None,
        window_portal_lights=meet_window_portal,
        window_samples=48,
        window_shadow_exclude=meet_win_shadow_exclude,
        window_shadow_casters=all_meet_objs,
        ao_floor=0.36,
        dir_floor=0.46,
    )
    for ob in prop_ao_objs:
        ob['rt_room_id'] = 'meet_00623'
        ob.data['rt_room_id'] = 'meet_00623'


# =============================================================================
# 2. CANON 1F SE SUB-WAREHOUSE (00329 / 00869 — 下の倉庫 / あさひの秘密基地)
# =============================================================================
def build_1f_sub_warehouse_00329(mats, sc):
    """Build 1:1 Canon 00329 Asahi Secret Base inside O1F_WhSub X[6.10, 11.38], Y[-12.72, -8.21], Z[0.084, 3.74]."""
    Z0 = 0.0845
    Z_CEIL = 3.740
    # Ceiling cove soffit matching 00329.jpg upper perimeter drop
    box('O1F_WhSub_CoveS', (6.105, -12.725, 3.48), (10.30, -12.50, Z_CEIL - 0.002), mats['wh_wall_cool'], sc, 1.5)
    box('O1F_WhSub_CoveW', (6.105, -12.495, 3.48), (6.32, -8.215, Z_CEIL - 0.002), mats['wh_wall_cool'], sc, 1.5)

    # --- EAST WALL (+X, viewer's left looking South, strictly beneath Z=2.40 stair slope!) ---
    # 3-tier chrome wire shelf Y[-10.80, -8.50]
    ezs = _add_shelving_unit('O1F_WhSub_EastRack', 10.42, 11.28, -10.80, -8.50, Z0, 1.62, 3, mats['wh_steel_rack'], sc, post_r=0.015)
    # Tier 0 (floor/low shelf) varied cartons
    _cardboard_box('O1F_WhSub_ER_B0', 10.48, -10.72, ezs[0] + 0.002, 0.72, 0.62, 0.44, mats['wh_cardboard_dark'], sc)
    _cardboard_box('O1F_WhSub_ER_B1', 10.48, -10.02, ezs[0] + 0.002, 0.72, 0.64, 0.44, mats['wh_cardboard_props'], sc)
    _cardboard_box('O1F_WhSub_ER_B2', 10.48, -9.30,  ezs[0] + 0.002, 0.70, 0.70, 0.44, mats['wh_cardboard_plain'], sc)
    # Tier 1 boxes + white MUJI-style slim case on front edge
    _cardboard_box('O1F_WhSub_ER_M0', 10.48, -10.72, ezs[1] + 0.002, 0.70, 0.56, 0.42, mats['wh_cardboard_plain'], sc)
    _cardboard_box('O1F_WhSub_ER_M1', 10.48, -10.08, ezs[1] + 0.002, 0.68, 0.58, 0.42, mats['wh_cardboard_props'], sc)
    box('O1F_WhSub_ER_WhiteFile', (10.38, -9.42, ezs[1] + 0.002), (10.56, -8.68, ezs[1] + 0.42), mats['trim_white'], sc)
    # Top of East rack (ezs[2]): open woven rattan basket w/ folders & small cartons
    _cardboard_box('O1F_WhSub_ER_T0', 10.50, -10.65, ezs[2] + 0.002, 0.55, 0.48, 0.28, mats['wh_cardboard_dark'], sc)
    bk_z = ezs[2] + 0.002
    box('O1F_WhSub_ER_BasketBot', (10.48, -9.85, bk_z), (10.95, -9.25, bk_z + 0.015), mats['rattan_woven'], sc)
    box('O1F_WhSub_ER_BasketW',   (10.48, -9.85, bk_z + 0.017), (10.50, -9.25, bk_z + 0.20), mats['rattan_woven'], sc)
    box('O1F_WhSub_ER_BasketE',   (10.93, -9.85, bk_z + 0.017), (10.95, -9.25, bk_z + 0.20), mats['rattan_woven'], sc)
    box('O1F_WhSub_ER_BasketS',   (10.502, -9.85, bk_z + 0.017), (10.928, -9.83, bk_z + 0.20), mats['rattan_woven'], sc)
    box('O1F_WhSub_ER_BasketN',   (10.502, -9.27, bk_z + 0.017), (10.928, -9.25, bk_z + 0.20), mats['rattan_woven'], sc)
    box('O1F_WhSub_ER_BasketDoc0', (10.54, -9.76, bk_z + 0.017), (10.68, -9.36, bk_z + 0.25), mats['wh_blue_box'], sc)
    box('O1F_WhSub_ER_BasketDoc1', (10.71, -9.72, bk_z + 0.017), (10.86, -9.34, bk_z + 0.23), mats['trim_white'], sc)
    _cardboard_box('O1F_WhSub_ER_T1', 10.50, -9.10, ezs[2] + 0.002, 0.62, 0.50, 0.34, mats['wh_cardboard_plain'], sc)

    # Tall stacked cardboard columns South-East Y[-12.48, -10.94] (max Z=2.26 < 2.40 stair bulkhead!)
    for ci, (cy, dz_col) in enumerate(((-12.45, 2.08), (-11.72, 2.18))):
        z_cur = Z0
        for bi in range(4):
            bh = 0.48 + (bi % 2) * 0.04
            bmat = [mats['wh_cardboard_plain'], mats['wh_cardboard_props'], mats['wh_cardboard_dark'], mats['wh_cardboard_pale']][(ci + bi) % 4]
            _cardboard_box(f'O1F_WhSub_SEStack_{ci}_{bi}', 10.52, cy, z_cur, 0.72, 0.64, bh, bmat, sc)
            z_cur += bh + 0.003

    # --- South Wall Floating Box & Tubes (clear below Win_1F_WhSubS) ---
    # 1) Iconic sunlit '浮き輪他' moving box on left (strictly below Z=1.10!)
    _cardboard_box('O1F_WhSub_FloorBoxBig', 9.08, -12.35, Z0 + 0.003, 0.82, 0.66, 0.44, mats['wh_cardboard_ukwa'], sc)
    add_contact_shadow('O1F_WhSub_FloorBoxBig_AO', 9.49, -12.02, Z0 - 0.001, 0.48, 0.40, mats['contact_shadow_ao'], sc)
    # 2) Two cream foamcore/backdrop boards & tall flat poster cartons below windowsill Z=1.15
    box('O1F_WhSub_FoamBoard_0', (8.06, -12.69, Z0), (8.94, -12.64, 1.08), mats['wh_foam_cream'], sc)
    box('O1F_WhSub_FoamBoard_1', (8.16, -12.62, Z0), (8.86, -12.57, 0.96), mats['plaster_cream'], sc)
    _cardboard_box('O1F_WhSub_SlimCarton_0', 7.72, -12.66, Z0, 0.24, 0.14, 0.98, mats['wh_cardboard_plain'], sc)
    _cardboard_box('O1F_WhSub_SlimCarton_1', 7.52, -12.66, Z0, 0.17, 0.14, 0.84, mats['wh_cardboard'], sc)
    # 3) Two tall metallic violet-grey rolled backdrop tubes w/ silver end caps (West of window edge X=8.00)
    cylinder('O1F_WhSub_Tube_0',    (7.16, -12.54, Z0), 0.068, 1.56, mats['wh_tube_violet'], sc, seg=14)
    cylinder('O1F_WhSub_TubeCap_0', (7.16, -12.54, Z0 + 1.562), 0.072, 0.035, mats['trim_silver'], sc, seg=14)
    cylinder('O1F_WhSub_Tube_1',    (7.33, -12.48, Z0), 0.068, 1.48, mats['wh_tube_violet'], sc, seg=14)
    cylinder('O1F_WhSub_TubeCap_1', (7.33, -12.48, Z0 + 1.482), 0.072, 0.035, mats['trim_silver'], sc, seg=14)
    # 4) Sculpted lidded floor archive tote beside rack
    build_hero_storage_tote(
        'O1F_WhSub_SmallBlackTote', 7.44, -12.27, Z0 + 0.003, 0.47, 0.44, 0.40,
        mats['wh_cabinet_charcoal'], mats['wh_cardboard_pale'], mats['trim_silver'], sc,
    )
    add_contact_shadow('O1F_WhSub_SmallTote_AO', 7.675, -12.05, Z0 - 0.001, 0.30, 0.28, mats['contact_shadow_ao'], sc)

    # --- WEST WALL (-X, viewer's right, cleanly split South & North of doorway Y[-10.90, -9.80]) ---
    # 2-bay 5-tier industrial steel shelving South of doorway: Y[-12.62, -11.00]
    wzs = _add_shelving_unit('O1F_WhSub_WestRack', 6.14, 6.80, -12.62, -11.00, Z0, 2.95, 5, mats['wh_steel_rack'], sc, post_r=0.016)
    # Populate the 5 tiers with sculpted crates, jerrycan, stereo deck, & varied cardboard cartons
    for ti, zt in enumerate(wzs[:4]):
        c_a = [mats['wh_cardboard_props'], mats['wh_cardboard_plain'], mats['wh_cardboard'], mats['wh_cardboard_dark']][ti]
        _cardboard_box(f'O1F_WhSub_WR_A_{ti}', 6.22, -12.54, zt + 0.002, 0.50, 0.68, 0.48, c_a, sc)
        if ti == 0:
            build_hero_storage_tote(
                'O1F_WhSub_OliveCrate', 6.22, -11.78, zt + 0.002, 0.50, 0.66, 0.30,
                mats['wh_olive_crate'], mats['wh_olive_crate'], mats['trim_silver'], sc,
            )
        elif ti == 1:
            build_hero_jerrycan(
                'O1F_WhSub_PinkCan', 6.24, -11.72, zt + 0.002, 0.44, 0.38, 0.42,
                mats['wh_pink_accent'], mats['trim_white'], sc,
            )
            box('O1F_WhSub_StereoDeck', (6.26, -11.30, zt + 0.002), (6.68, -11.06, zt + 0.14), mats['wh_cabinet_charcoal'], sc)
            box('O1F_WhSub_StereoFace', (6.681, -11.27, zt + 0.025), (6.690, -11.09, zt + 0.115), mats['trim_silver'], sc)
            cylinder('O1F_WhSub_TapeRoll', (6.48, -11.18, zt + 0.142), 0.052, 0.045, mats['wh_foam_cream'], sc, seg=12)
        elif ti == 2:
            _cardboard_box('O1F_WhSub_WR_B2', 6.22, -11.78, zt + 0.002, 0.50, 0.68, 0.44, mats['wh_cardboard_props'], sc)
        elif ti == 3:
            _cardboard_box('O1F_WhSub_WR_B3', 6.22, -11.78, zt + 0.002, 0.48, 0.66, 0.38, mats['wh_cardboard_plain'], sc)
    # Sculpted lidded blue storage tote on top tier (tier 4)
    _cardboard_box('O1F_WhSub_WR_Top', 6.22, -12.50, wzs[4] + 0.002, 0.50, 0.64, 0.36, mats['wh_cardboard_dark'], sc)
    build_hero_storage_tote(
        'O1F_WhSub_BlueBundle', 6.24, -11.75, wzs[4] + 0.002, 0.44, 0.57, 0.34,
        mats['wh_blue_box'], mats['trim_white'], mats['trim_silver'], sc,
    )

    # North of doorway (Y[-9.65, -8.24]): dark charcoal 5-drawer flat-file cabinet w/ loop pulls & stacked blue lattice baskets
    build_hero_drawer_cabinet(mats, sc, Z0)

    # Extra north steel rack Y[-8.82, -8.24]
    nzs = _add_shelving_unit('O1F_WhSub_NorthWestRack', 6.14, 6.80, -8.82, -8.24, Z0, 2.95, 5, mats['wh_steel_rack'], sc, post_r=0.016)
    for ti, zt in enumerate(nzs[:4]):
        nm = [mats['wh_cardboard_plain'], mats['wh_cardboard_props'], mats['wh_cardboard_pale'], mats['wh_cardboard_dark']][ti]
        _cardboard_box(f'O1F_WhSub_NWR_Box_{ti}', 6.20, -8.76, zt + 0.002, 0.52, 0.46, 0.42, nm, sc)


# =============================================================================
# 3. CANON 3F SE MAIN WAREHOUSE (00109 / 00322 / 00902 — 上の倉庫)
# =============================================================================
def _add_pleated_curtain(name, x0, x1, y_mid, z0, z1, mat, col, pleats=11, amp=0.024):
    """Build a closed manifold sinusoidal-pleated fabric curtain panel with smooth shading & UV0."""
    nx = pleats * 4
    nz = 6
    half_t = 0.008
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    front = []
    back = []
    for iz in range(nz + 1):
        v = iz / nz
        z = z0 + v * (z1 - z0)
        # Gentle bottom flare + straight gathered top heading
        amp_z = amp * (1.28 - 0.38 * v)
        frow = []
        brow = []
        for ix in range(nx + 1):
            u = ix / nx
            x = x0 + u * (x1 - x0)
            wave = math.sin(u * pleats * 2.0 * math.pi) * amp_z
            frow.append(bm.verts.new((x, y_mid + wave + half_t, z)))
            brow.append(bm.verts.new((x, y_mid + wave - half_t, z)))
        front.append(frow)
        back.append(brow)

    def _add_quad(vs, uvs, smooth=True):
        f = bm.faces.new(vs)
        f.smooth = smooth
        for lp, uvc in zip(f.loops, uvs):
            lp[uvl].uv = uvc

    for iz in range(nz):
        v0, v1 = iz / nz, (iz + 1) / nz
        for ix in range(nx):
            u0, u1 = (ix / nx) * 1.5, ((ix + 1) / nx) * 1.5
            _add_quad(
                (front[iz][ix], front[iz][ix + 1], front[iz + 1][ix + 1], front[iz + 1][ix]),
                ((u0, v0), (u1, v0), (u1, v1), (u0, v1)),
                True,
            )
            _add_quad(
                (back[iz][ix + 1], back[iz][ix], back[iz + 1][ix], back[iz + 1][ix + 1]),
                ((u1, v0), (u0, v0), (u0, v1), (u1, v1)),
                True,
            )
        _add_quad(
            (back[iz][0], front[iz][0], front[iz + 1][0], back[iz + 1][0]),
            ((0.0, v0), (0.04, v0), (0.04, v1), (0.0, v1)),
            False,
        )
        _add_quad(
            (front[iz][nx], back[iz][nx], back[iz + 1][nx], front[iz + 1][nx]),
            ((1.46, v0), (1.50, v0), (1.50, v1), (1.46, v1)),
            False,
        )
    for ix in range(nx):
        u0, u1 = (ix / nx) * 1.5, ((ix + 1) / nx) * 1.5
        _add_quad(
            (back[0][ix], back[0][ix + 1], front[0][ix + 1], front[0][ix]),
            ((u0, 0.0), (u1, 0.0), (u1, 0.02), (u0, 0.02)),
            False,
        )
        _add_quad(
            (front[nz][ix], front[nz][ix + 1], back[nz][ix + 1], back[nz][ix]),
            ((u0, 0.98), (u1, 0.98), (u1, 1.0), (u0, 1.0)),
            False,
        )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


def _add_draped_garment(name, cx, cy, z_bot, z_top, width, depth, mat, hanger_mat, col, hem_flare=1.24, pleats=6):
    """Build a sculpted hanging costume/coat with contoured torso folds, flared hem & wire hanger below bar."""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    n_seg = 16
    # (height_frac, width_scale, depth_scale, pleat_amp)
    stations = [
        (0.00, hem_flare, 0.50, 0.16),
        (0.26, 0.96,      0.44, 0.11),
        (0.54, 0.78,      0.34, 0.07),
        (0.78, 0.92,      0.36, 0.05),
        (1.00, 0.84,      0.14, 0.00),
    ]
    rings = []
    for hf, ws, ds, pa in stations:
        z_base = z_bot + hf * (z_top - z_bot)
        ring = []
        for s in range(n_seg):
            a = s * (2.0 * math.pi / n_seg)
            ca, sa = math.cos(a), math.sin(a)
            rip = 1.0 + pa * math.cos(pleats * a)
            rx = (0.5 * width * ws) * ca
            ry = (0.5 * depth * ds * rip) * sa
            # Slight downward shoulder slope on top yoke
            dz_shoulder = (-0.045 * (ca * ca)) if hf > 0.95 else 0.0
            ring.append(bm.verts.new((cx + rx, cy + ry, z_base + dz_shoulder)))
        rings.append((hf, ring))

    for ri in range(len(rings) - 1):
        v0, r0 = rings[ri]
        v1, r1 = rings[ri + 1]
        for s in range(n_seg):
            ns = (s + 1) % n_seg
            f = bm.faces.new((r0[s], r0[ns], r1[ns], r1[s]))
            f.smooth = True
            u0, u1 = s / n_seg, (s + 1) / n_seg
            for lp, uvc in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                lp[uvl].uv = uvc

    f_bot = bm.faces.new(list(reversed(rings[0][1])))
    f_bot.smooth = False
    for lp in f_bot.loops:
        lp[uvl].uv = (0.5, 0.0)
    f_top = bm.faces.new(rings[-1][1])
    f_top.smooth = False
    for lp in f_top.loops:
        lp[uvl].uv = (0.5, 1.0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)

    # Matching wire hanger hook cleanly clear above garment top & 4mm below RackBarTop (Z=9.93)
    hw = min(0.18, width * 0.38)
    box(f'{name}_HangerL', (cx - hw, cy - 0.008, z_top + 0.004), (cx - 0.014, cy + 0.008, z_top + 0.020), hanger_mat, col)
    box(f'{name}_HangerR', (cx + 0.014, cy - 0.008, z_top + 0.004), (cx + hw, cy + 0.008, z_top + 0.020), hanger_mat, col)
    box(f'{name}_HangerHook', (cx - 0.010, cy - 0.008, z_top + 0.004), (cx + 0.010, cy + 0.008, 9.926), hanger_mat, col)
    return ob


def build_3f_main_warehouse_00109(mats, sc):
    """Build 1:1 Canon 00109 Upper Warehouse inside O3F_Wh X[3.60, 11.38], Y[-12.72, -8.21], Z[7.98, 10.76]."""
    Z0 = B.F3_FLOOR + 0.001   # 7.981m

    # --- Center Warm Cream/Beige Woven Striped Area Rug (named O3F_Wh_Floor_Rug for Walkable safety) ---
    box('O3F_Wh_Floor_Rug', (6.80, -11.55, Z0), (10.30, -9.15, Z0 + 0.014), mats['wh_rug_striped'], sc, 0.45)

    # --- South Wall Oak Curtain Pelmet & Sculpted Pleated Forest-Green Curtains (00109.jpg Background) ---
    # Split cleanly around window center X=7.60 (curtains X[5.50, 7.12] and X[8.08, 9.68]) so Win_3F_WhS ray is 100% clear!
    box('O3F_Wh_CurtainPelmet', (5.48, -12.71, 10.33), (9.70, -12.51, 10.48), mats['meet_wood_oak'], sc, 1.0)
    for tag_c, cx0, cx1 in (('W', 5.50, 7.12), ('E', 8.08, 9.68)):
        _add_pleated_curtain(f'O3F_Wh_Curtain_{tag_c}', cx0, cx1, -12.60, Z0 + 0.02, 10.326, mats['wh_curtain_green'], sc)

    # --- EAST WALL (+X, viewer's left facing South, X[9.88, 11.36]) ---
    # 1) Tall 4-tier chrome wire shelf in SE corner: X[9.90, 11.28], Y[-12.56, -11.80], z_top=9.90 (19cm clear below ceiling!)
    ezs = _add_shelving_unit('O3F_Wh_EastRack', 9.90, 11.28, -12.56, -11.80, Z0, 9.90, 4, mats['chrome'], sc, post_r=0.015)
    # Tier 0: Silver aluminum flight case
    box('O3F_Wh_FlightCase', (10.02, -12.48, ezs[0] + 0.002), (11.12, -11.88, ezs[0] + 0.54), mats['trim_silver'], sc)
    box('O3F_Wh_FlightTrim', (10.02, -11.878, ezs[0] + 0.34), (11.12, -11.868, ezs[0] + 0.365), mats['frame_dark'], sc)
    # Tier 1: Brown carton + sculpted lidded storage tote + 2 small soda cans sitting on top
    _cardboard_box('O3F_Wh_ER_T1_BoxA', 10.48, -12.48, ezs[1] + 0.002, 0.64, 0.54, 0.42, mats['wh_cardboard_dark'], sc)
    build_hero_storage_tote(
        'O3F_Wh_ER_T1_GreyTote', 9.98, -12.44, ezs[1] + 0.002, 0.44, 0.54, 0.36,
        mats['plaster_grey'], mats['trim_white'], mats['trim_silver'], sc,
    )
    cylinder('O3F_Wh_ER_Can0', (10.12, -12.05, ezs[1] + 0.364), 0.035, 0.11, mats['wh_blue_box'], sc, seg=10)
    cylinder('O3F_Wh_ER_Can1', (10.24, -12.05, ezs[1] + 0.364), 0.035, 0.11, mats['wh_curtain_green'], sc, seg=10)
    # Tier 2 (Eye-level hero props from 00322.jpg): 283 PRODUCTION canister + grey box + stack of 4 flat brown boxes!
    cylinder('O3F_Wh_Canister283', (10.82, -12.16, ezs[2] + 0.182), 0.13, 0.30, mats['wh_canister_283'], sc, seg=18)
    cylinder('O3F_Wh_CanisterCap', (10.82, -12.16, ezs[2] + 0.484), 0.132, 0.045, mats['wh_blue_box'], sc, seg=18)
    box('O3F_Wh_ER_T2_WhiteBox', (10.52, -12.42, ezs[2] + 0.002), (11.12, -11.90, ezs[2] + 0.18), mats['plaster_grey'], sc)
    for fi in range(4):
        fz = ezs[2] + 0.002 + fi * 0.088
        _cardboard_box(f'O3F_Wh_FlatBox_{fi}', 9.98, -12.44, fz, 0.48, 0.46, 0.082, mats['wh_cardboard'], sc)
    # Top Tier (Tier 3): Stacked cardboard boxes
    _cardboard_box('O3F_Wh_ER_TopA', 10.42, -12.46, ezs[3] + 0.002, 0.68, 0.54, 0.38, mats['wh_cardboard_plain'], sc)
    _cardboard_box('O3F_Wh_ER_TopB', 10.52, -12.40, ezs[3] + 0.385, 0.42, 0.40, 0.24, mats['wh_cardboard_props'], sc)

    # 2) 7-deg Wall-leaning pink full mirror w/ tilted planar reflection, catenary draped navy cloth & wooden clothespins
    build_hero_leaning_mirror_assembly(mats, sc, Z0)

    # 3) East Low Shelf + Sculpted Pastel Tote + Star-Stickered Purple Electric Guitar on A-frame stand
    bevel_box('O3F_Wh_EastLowCab', (10.76, -10.35, Z0 + 0.003), (11.34, -9.35, Z0 + 0.88), mats['trim_white'], sc, r=0.008)
    add_contact_shadow('O3F_Wh_EastLowCab_AO', 11.05, -9.85, Z0 - 0.001, 0.34, 0.56, mats['contact_shadow_ao'], sc)
    build_hero_storage_tote(
        'O3F_Wh_PastelTote', 10.80, -10.30, Z0 + 0.882, 0.48, 0.55, 0.24,
        mats['sofa_cream'], mats['sofa_cream'], mats['trim_silver'], sc,
    )
    _cardboard_box('O3F_Wh_GuitarBoxLow', 10.62, -9.32, Z0 + 0.003, 0.66, 0.56, 0.52, mats['wh_cardboard_props'], sc)
    add_contact_shadow('O3F_Wh_GuitarBoxLow_AO', 10.95, -9.04, Z0 - 0.001, 0.38, 0.34, mats['contact_shadow_ao'], sc)
    build_hero_electric_guitar(
        'O3F_Wh_HeroGuitar', 10.52, -9.98, Z0 + 0.003,
        mats['wh_guitar_purple'], mats['meet_wood_oak'], mats['guitar_fretboard'], mats['guitar_pickguard'],
        mats['chrome'], mats['frame_dark'], sc, shadow_mat=mats['contact_shadow_ao'], star_mat=mats['star_gold'],
    )

    # High East wall wood-framed dark inspection window/panel
    bevel_box('O3F_Wh_EastHighFr', (11.33, -9.50, 9.55), (11.375, -8.65, 10.20), mats['meet_wood_oak'], sc, r=0.006)
    box('O3F_Wh_EastHighIn', (11.318, -9.43, 9.61), (11.329, -8.72, 10.14), mats['frame_dark'], sc)

    # --- CENTER-SOUTH PROPS: Rolling Costume Rack, Oak Table & Cardboard Stacks ---
    # Box stacks on South-East side (X[8.15, 9.55], cleanly clear East of window center X=7.60; floor boxes sit atop rug Z0+0.018!)
    _cardboard_box('O3F_Wh_SEBox_0', 8.15, -12.35, Z0 + 0.003, 0.72, 0.62, 0.52, mats['wh_cardboard_plain'], sc)
    add_contact_shadow('O3F_Wh_SEBox_AO', 8.51, -12.04, Z0 - 0.001, 0.44, 0.38, mats['contact_shadow_ao'], sc)
    _cardboard_box('O3F_Wh_SEBox_1', 8.18, -12.32, Z0 + 0.526, 0.66, 0.56, 0.48, mats['wh_cardboard_pale'], sc)
    _cardboard_box('O3F_Wh_SEBox_2', 8.20, -12.30, Z0 + 1.009, 0.60, 0.52, 0.50, mats['wh_cardboard_dark'], sc)
    _cardboard_box('O3F_Wh_SEBox_FloorA', 8.62, -11.55, Z0 + 0.018, 0.58, 0.52, 0.46, mats['wh_cardboard_props'], sc)
    add_contact_shadow('O3F_Wh_SEBox_FloorA_AO', 8.91, -11.29, Z0 + 0.014, 0.34, 0.30, mats['contact_shadow_ao'], sc)
    _cardboard_box('O3F_Wh_SEBox_FloorB', 9.22, -11.48, Z0 + 0.018, 0.54, 0.48, 0.42, mats['wh_cardboard_dark'], sc)
    add_contact_shadow('O3F_Wh_SEBox_FloorB_AO', 9.49, -11.24, Z0 + 0.014, 0.32, 0.28, mats['contact_shadow_ao'], sc)

    # Double-wide chrome rolling costume garment rack: X[5.35, 7.42], Y[-12.26, -11.78] (clear West of X=7.60 center ray!)
    rx0, rx1, ry_c = 5.35, 7.42, -12.02
    box('O3F_Wh_RackFootW', (rx0 - 0.02, ry_c - 0.24, Z0 + 0.003), (rx0 + 0.04, ry_c + 0.24, Z0 + 0.05), mats['chrome'], sc)
    add_contact_shadow('O3F_Wh_RackFootW_AO', rx0 + 0.01, ry_c, Z0 - 0.001, 0.12, 0.30, mats['contact_shadow_ao'], sc)
    box('O3F_Wh_RackFootE', (rx1 - 0.04, ry_c - 0.24, Z0 + 0.003), (rx1 + 0.02, ry_c + 0.24, Z0 + 0.05), mats['chrome'], sc)
    add_contact_shadow('O3F_Wh_RackFootE_AO', rx1 - 0.01, ry_c, Z0 - 0.001, 0.12, 0.30, mats['contact_shadow_ao'], sc)
    cylinder('O3F_Wh_RackPostW', (rx0 + 0.01, ry_c, Z0 + 0.052), 0.02, 1.876, mats['chrome'], sc, seg=10)
    cylinder('O3F_Wh_RackPostE', (rx1 - 0.01, ry_c, Z0 + 0.052), 0.02, 1.876, mats['chrome'], sc, seg=10)
    box('O3F_Wh_RackBarTop', (rx0 + 0.032, ry_c - 0.02, 9.93), (rx1 - 0.032, ry_c + 0.02, 9.96), mats['chrome'], sc)
    # Sculpted contoured hanging garments + open-window brown zippered wardrobe + polka-dot book organizer
    build_hero_draped_garment('O3F_Wh_DressWhite',   7.18, ry_c, 8.32, 9.844, 0.34, 0.30, mats['wh_dress_white'], mats['trim_silver'], sc, style='dress')
    build_hero_draped_garment('O3F_Wh_PurpleJacket', 6.84, ry_c, 8.95, 9.844, 0.24, 0.28, mats['wh_guitar_purple'], mats['trim_silver'], sc, style='jacket')
    build_hero_zip_wardrobes(mats, sc, ry_c=ry_c)

    # Oak beveled folding worktable in front of rack (East legs li==1 sit cleanly atop rug top Z0+0.016!)
    tx0, tx1, ty0, ty1, tz_top = 5.55, 7.45, -11.50, -10.76, Z0 + 0.74
    bevel_box('O3F_Wh_TableTop', (tx0, ty0, tz_top - 0.035), (tx1, ty1, tz_top), mats['meet_wood_oak'], sc, r=0.006, uv_scale=0.85)
    for li, lx in enumerate((tx0 + 0.05, tx1 - 0.08)):
        leg_z0 = Z0 + 0.016 if li == 1 else Z0 + 0.003
        for lj, ly in enumerate((ty0 + 0.05, ty1 - 0.08)):
            box(f'O3F_Wh_TableLeg_{li}{lj}', (lx, ly, leg_z0), (lx + 0.03, ly + 0.03, tz_top - 0.036), mats['trim_silver'], sc)
    # 00109 Canon open-flap blue box + 3 metallic soda cans + pink shoebox w/ cartoon magazine + tilted under-table box
    build_hero_warehouse_table_props(mats, sc, Z0, tz_top)

    # --- WEST WALL (-X, viewer's right foreground, cleanly South of North doorway Y=-8.17!) ---
    # Open white multi-shelf tall locker (replaces solid grey slab w/ stocked shelf recesses!)
    wtx0, wtx1, wty0, wty1, wtz1 = 3.64, 4.28, -12.45, -11.48, 10.36
    box('O3F_Wh_WestTallBack',  (wtx0, wty0, Z0), (wtx0 + 0.03, wty1, wtz1), mats['trim_white'], sc)
    box('O3F_Wh_WestTallSideS', (wtx0 + 0.032, wty0, Z0), (wtx1, wty0 + 0.03, wtz1), mats['trim_white'], sc)
    box('O3F_Wh_WestTallSideN', (wtx0 + 0.032, wty1 - 0.03, Z0), (wtx1, wty1, wtz1), mats['trim_white'], sc)
    for ti, sz in enumerate((Z0, 8.75, 9.55, wtz1 - 0.035)):
        box(f'O3F_Wh_WestTallSh_{ti}', (wtx0 + 0.032, wty0 + 0.032, sz), (wtx1, wty1 - 0.032, sz + 0.032), mats['trim_white'], sc)
    _cardboard_box('O3F_Wh_WestTallBox0', 3.72, -12.38, Z0 + 0.034, 0.48, 0.78, 0.48, mats['wh_cardboard_plain'], sc)
    _cardboard_box('O3F_Wh_WestTallBox1', 3.72, -12.36, 8.784, 0.46, 0.74, 0.42, mats['wh_cardboard_props'], sc)
    _cardboard_box('O3F_Wh_WestTallBox2', 3.72, -12.36, 9.584, 0.46, 0.72, 0.44, mats['wh_cardboard_dark'], sc)
    # Open 2-tier white low shelf (bottom, mid, top, back, sides -> visible layered folded garments inside!)
    box('O3F_Wh_WestLowBot',   (3.64, -11.35, Z0), (4.24, -10.18, Z0 + 0.04), mats['trim_white'], sc)
    box('O3F_Wh_WestLowMid',   (3.67, -11.31, Z0 + 0.52), (4.24, -10.22, Z0 + 0.56), mats['trim_white'], sc)
    box('O3F_Wh_WestLowTop',   (3.64, -11.35, 9.01), (4.24, -10.18, 9.05), mats['trim_white'], sc)
    box('O3F_Wh_WestLowBack',  (3.64, -11.31, Z0 + 0.042), (3.67, -10.22, 9.008), mats['trim_white'], sc)
    box('O3F_Wh_WestLowSideS', (3.64, -11.35, Z0 + 0.042), (4.24, -11.312, 9.008), mats['trim_white'], sc)
    box('O3F_Wh_WestLowSideN', (3.64, -10.218, Z0 + 0.042), (4.24, -10.18, 9.008), mats['trim_white'], sc)
    for fi, (fy0, fy1, z_b, dz_f, fm) in enumerate((
        (-11.22, -10.76, Z0 + 0.044, 0.14, mats['yellow_shop']),
        (-11.20, -10.78, Z0 + 0.188, 0.14, mats['wh_dress_white']),
        (-10.70, -10.30, Z0 + 0.044, 0.16, mats['wh_blue_box']),
        (-11.20, -10.76, Z0 + 0.564, 0.15, mats['wh_pink_box']),
        (-10.70, -10.32, Z0 + 0.564, 0.16, mats['wh_dress_white']),
        (-10.68, -10.34, Z0 + 0.728, 0.13, mats['wh_cloth_navy']),
    )):
        bevel_box(f'O3F_Wh_WestFold_{fi}', (3.70, fy0, z_b), (4.18, fy1, z_b + dz_f), fm, sc, r=0.014)
    # 00109 Canon striped blue-cream patchwork sitting cat + miniature green dinosaur atop West shelf
    build_hero_striped_cat_and_dino(mats, sc, z_shelf=9.054)
    # 4 rolled backdrop tubes leaning in NW corner of West wall (clear of North doorway!)
    for ti, (tx, ty, tmat, th) in enumerate((
        (3.84, -9.96, mats['wh_olive_crate'], 0.88),
        (3.98, -9.86, mats['wh_cardboard_dark'], 0.96),
        (3.84, -9.72, mats['wh_tube_violet'], 0.82),
        (4.02, -9.60, mats['wh_guitar_purple'], 0.78),
    )):
        cylinder(f'O3F_Wh_RollTube_{ti}', (tx, ty, Z0), 0.052, th, tmat, sc, seg=12)
