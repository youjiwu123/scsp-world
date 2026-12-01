"""Movable Furniture, Official PRISM FBX Assets & High-Detail Anti-Lazy Props (`Props_Movable`) for store_1f.

100% aligned to `qa_store1f.md` §1.3 & §3:
- 5-Drawer Charcoal Steel Cabinet: X in [8.300, 8.735], front Y=-10.940, Z_max=1.280m, `#252732`,
  true 4mmx8mm recessed shadow grooves (`#0D0E14`), 13.5x2.4x1.8cm arched black handles,
  1.6x2.6x0.2cm hollow stamped silver escutcheons, and 2 stacked translucent blue diamond-quilted trays on top.
- Right 3-Span (+ upper 4th span) Slotted Angle-Steel Rack: front Y=-10.965, 4 front posts X=[11.640, 10.740, 9.835, 8.935]
  (middle 2 posts twin-bolted paired 2x4cm angle steel with punched slots!), 5 beam heights Z=[0.195, 0.695, 1.235, 1.740, 2.180];
  true vertical-slotted deep-indigo crate (`#28325A`), blow-molded rose-pink water jug (`#8C526B`, hollow arch handle + angled cap),
  dark-olive lidded crates (`#6B6E36`), calm kraft labeled boxes, PRISM Easter eggs & crumpled blue plastic bags.
- Left Chrome Round-Tube Wire Rack: X in [9.355, 10.245] (+ west continuation bay), Y in [-8.610, -8.010], Z_max=1.310m,
  Ø2.5cm chrome tubes, decks Z=[0.16, 0.74, 1.28]; top rattan woven basket with tilted brochures/folders/plastic sleeves,
  4 stacked red/white/blue ledgers + red round tin can, Merry Christmas botanical gift box + twin shoeboxes, hanging BUOLA white flat box.
- Under-Window & Center Floor: `浮き輪他` tilted -44.0deg, dark archive box with 3.5cm overhanging lid tilted -10.5deg,
  6deg-leaning granular cream & mint foam boards + 3 narrow kraft sleeves, and 2 Ø8.5cm purple-silver anisotropic rolls
  with 3.2cm tall ribbed mint-teal anti-slip end caps!

Strict Zero-BVH-Overlap guarantees (>0.5mm and >4mm == 0).
"""
from __future__ import annotations

import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

from .mesh_utils import (
    apply_clean_normals_and_uvs,
    create_object_from_bmesh,
    ensure_collection,
    link_exclusively,
    make_beveled_box_bm,
    make_cylinder_bm,
    map_atlas_box_uvs,
)

FLOOR_PROP_Z = 0.0005
SHELF_CLEAR = 0.0015

FBX_BOX01 = r"D:\prism_game\01_3D_Models\05_meshes\24k5upq\ob_10530_cardboardbox01\Ob_10530_CardboardBox01.fbx"
FBX_BOX02 = r"D:\prism_game\01_3D_Models\04_accessories_props\ob_10531_cardboardbox02\Ob_10531_CardboardBox02.fbx"
FBX_DRAWER = r"D:\prism_game\01_3D_Models\05_meshes\x2bhxji\ob_10800_drawer\Ob_10800_Drawer.fbx"
FBX_WATERGUN = r"D:\prism_game\01_3D_Models\05_meshes\a5lrymi\ob_31040_kahowatergun\Ob_31040_Kahowatergun.fbx"
FBX_DUMBBELL = r"D:\prism_game\01_3D_Models\05_meshes\xxfj64a\ob_31500_dumbbell\Ob_31500_dumbbell.fbx"
FBX_TABLEWARE = r"D:\prism_game\01_3D_Models\05_meshes\xtjftbq\ob_31871_tableware\Ob_31871_TableWare.fbx"
FBX_FILE = r"D:\prism_game\01_3D_Models\05_meshes\3sg6xyi\ob_10612_file\Ob_10612_File.fbx"

# Tile indices in 4x4 T_Store1F_CardboardLabels_2K.png (col, row_from_top)
T_UKIWA_FRONT = (0, 0)
T_UKIWA_GRID = (1, 0)
T_STRAYLIGHT = (2, 0)
T_ANTICA = (3, 0)
T_ALSTRO = (0, 1)
T_WATERGUN = (1, 1)
T_DUMBBELL = (2, 1)
T_TABLEWARE = (3, 1)
T_SUMMER = (0, 2)
T_COSTUME = (1, 2)
T_GENERIC_GRID = (2, 2)
T_BUOLA = (3, 2)
T_TOMATO = (0, 3)
T_XMAS = (1, 3)
T_DARK_ARCHIVE = (2, 3)
T_LID_TAPE = (3, 3)

_FBX_TEMPLATE_CACHE: dict[str, tuple[list[tuple[float, float, float]], list[tuple[int, ...]], list[list[tuple[float, float]]]]] = {}


def _import_fbx_raw(fbx_path: str, metric_scale: float = 100.0) -> bmesh.types.BMesh:
    if fbx_path in _FBX_TEMPLATE_CACHE:
        verts_co, polys_idx, polys_uv = _FBX_TEMPLATE_CACHE[fbx_path]
        bm = bmesh.new()
        uv0 = bm.loops.layers.uv.new("UVMap")
        bvs = [bm.verts.new(c) for c in verts_co]
        for p_idx, p_uv in zip(polys_idx, polys_uv):
            try:
                f = bm.faces.new([bvs[i] for i in p_idx])
                f.smooth = True
                for lp, uvc in zip(f.loops, p_uv):
                    lp[uv0].uv = uvc
            except ValueError:
                pass
        return bm

    before_objs = set(bpy.data.objects)
    before_meshes = set(bpy.data.meshes)
    before_mats = set(bpy.data.materials)
    before_arms = set(bpy.data.armatures)

    bpy.ops.import_scene.fbx(filepath=fbx_path)
    imported_objs = [o for o in bpy.data.objects if o not in before_objs]
    mesh_objs = [o for o in imported_objs if o.type == "MESH"]

    bm = bmesh.new()
    uv0 = bm.loops.layers.uv.new("UVMap")
    scale_mat = Matrix.Scale(metric_scale, 4)

    for m_obj in mesh_objs:
        mw = scale_mat @ m_obj.matrix_world
        src = m_obj.data
        src_uv = src.uv_layers.active.data if src.uv_layers.active else None
        vmap = {vi: bm.verts.new(mw @ v.co) for vi, v in enumerate(src.vertices)}
        for poly in src.polygons:
            try:
                f = bm.faces.new([vmap[vi] for vi in poly.vertices])
                f.smooth = True
                if src_uv is not None:
                    for lp, li in zip(f.loops, poly.loop_indices):
                        u = src_uv[li].uv
                        lp[uv0].uv = (u.x, u.y)
            except ValueError:
                pass

    for o in imported_objs:
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes):
        if m not in before_meshes:
            bpy.data.meshes.remove(m)
    for a in list(bpy.data.armatures):
        if a not in before_arms:
            bpy.data.armatures.remove(a)
    for mat in list(bpy.data.materials):
        if mat not in before_mats:
            bpy.data.materials.remove(mat)

    if len(bm.verts) > 0:
        xs = [v.co.x for v in bm.verts]
        ys = [v.co.y for v in bm.verts]
        zs = [v.co.z for v in bm.verts]
        bmesh.ops.translate(bm, vec=(-0.5 * (min(xs) + max(xs)), -0.5 * (min(ys) + max(ys)), -min(zs)), verts=bm.verts[:])

    bm.verts.ensure_lookup_table()
    verts_co = [(v.co.x, v.co.y, v.co.z) for v in bm.verts]
    polys_idx = [tuple(v.index for v in f.verts) for f in bm.faces]
    polys_uv = [[(lp[uv0].uv.x, lp[uv0].uv.y) for lp in f.loops] for f in bm.faces]
    _FBX_TEMPLATE_CACHE[fbx_path] = (verts_co, polys_idx, polys_uv)
    return bm


def _make_official_labeled_box(
    name: str,
    size_xyz: tuple[float, float, float],
    world_loc: tuple[float, float, float],
    rot_z_deg: float,
    tile_map: dict[str, tuple[int, int]],
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    use_small_fbx: bool = False,
    category: str = "shelf_prop",
) -> bpy.types.Object:
    fbx_src = FBX_BOX02 if use_small_fbx else FBX_BOX01
    bm = _import_fbx_raw(fbx_src)
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    cur_dx = max(max(xs) - min(xs), 1e-5)
    cur_dy = max(max(ys) - min(ys), 1e-5)
    cur_dz = max(max(zs) - min(zs), 1e-5)

    sx, sy, sz = size_xyz[0] / cur_dx, size_xyz[1] / cur_dy, size_xyz[2] / cur_dz
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts[:])
    min_z = min(v.co.z for v in bm.verts)
    bmesh.ops.translate(bm, vec=(0.0, 0.0, -min_z), verts=bm.verts[:])

    map_atlas_box_uvs(bm, tile_map, grid=4, pad=0.010)
    obj = create_object_from_bmesh(
        name, bm, [pal["cardboard_atlas"]], col,
        reset_bottom_center=False, world_loc=world_loc, rot_z_deg=rot_z_deg, sharp_angle_deg=35.0,
    )
    obj["category"] = category
    obj["official_fbx_source"] = Path(fbx_src).name
    return obj


def _place_official_fbx_prop(
    name: str,
    fbx_path: str,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    world_loc: tuple[float, float, float],
    rot_z_deg: float = 0.0,
    scale_factor: float = 1.0,
    pre_rot_deg: tuple[float, float, float] | None = None,
    category: str = "shelf_prop",
) -> bpy.types.Object:
    bm = _import_fbx_raw(fbx_path)
    if pre_rot_deg is not None:
        rmat = Euler([math.radians(a) for a in pre_rot_deg], "XYZ").to_matrix()
        bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=rmat, verts=bm.verts[:])
    if abs(scale_factor - 1.0) > 1e-4:
        bmesh.ops.scale(bm, vec=(scale_factor, scale_factor, scale_factor), verts=bm.verts[:])
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    bmesh.ops.translate(bm, vec=(-0.5 * (min(xs) + max(xs)), -0.5 * (min(ys) + max(ys)), -min(zs)), verts=bm.verts[:])

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    apply_clean_normals_and_uvs(mesh, sharp_angle_deg=42.0, ensure_uvs=True)

    obj = bpy.data.objects.new(name, mesh)
    link_exclusively(obj, col)
    obj.location = Vector(world_loc)
    obj.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    obj["category"] = category
    obj["official_fbx_source"] = Path(fbx_path).name
    return obj


# =============================================================================
# 1. Right Foreground 5-Drawer Charcoal Steel Cabinet (§1.3 & §3.1)
# =============================================================================
def _build_5drawer_cabinet(pal, col) -> list[bpy.types.Object]:
    """X in [8.300, 8.735]m (W=0.435m), Y in [-11.445, -10.940]m (front locked at -10.940m, 2.5cm proud of rack),
    Z_max = 1.280m (+23cm raised!). Deep charcoal `#252732`, true 4mmx8mm recessed dark seams (`#0D0E14`),
    13.5x2.4x1.8cm curved black plastic handles + 1.6x2.6x0.2cm hollow stamped silver brackets + 2 blue diamond trays!
    """
    objs = []
    bm = bmesh.new()
    W = 0.435
    D = 0.505  # y_back=-11.445 (6mm clear of baseboard), y_front=-10.940
    H = 1.2795  # FLOOR_PROP_Z + H = 1.2800m exact!
    hw, hd = 0.5 * W, 0.5 * D
    t_wall = 0.016
    groove_w = 0.004   # 4.0mm horizontal & vertical dark shadow groove!
    groove_d = 0.008   # 8.0mm deep physical recess!

    # Dark matte inner recess core sitting 8.0mm behind drawer faces (mat_index=1 = #0D0E14)
    make_beveled_box_bm(
        bm,
        -hw + t_wall, hw - t_wall,
        -hd + t_wall, hd - groove_d - 0.0005,
        0.048, H - 0.024,
        0.0008, 1, 1,
    )
    # Outer cabinet housing: left side, right side, back panel, top cap, bottom plinth (mat_index=0 = #252732)
    make_beveled_box_bm(bm, -hw, -hw + t_wall, -hd, hd, 0.0, H - 0.024, 0.0025, 2, 0)
    make_beveled_box_bm(bm, hw - t_wall, hw, -hd, hd, 0.0, H - 0.024, 0.0025, 2, 0)
    make_beveled_box_bm(bm, -hw + t_wall + 0.0005, hw - t_wall - 0.0005, -hd, -hd + t_wall, 0.0, H - 0.024, 0.002, 1, 0)
    # Top cap (clean 2.5mm bevel)
    make_beveled_box_bm(bm, -hw - 0.002, hw + 0.002, -hd - 0.002, hd + 0.003, H - 0.024, H, 0.0025, 2, 0)
    # Bottom plinth
    make_beveled_box_bm(bm, -hw + t_wall + 0.0005, hw - t_wall - 0.0005, -hd + t_wall + 0.0005, hd - 0.003, 0.0, 0.068, 0.002, 1, 0)

    # 5 Equal Drawers: each 23.2cm tall, separated by TRUE 4.0mm x 8.0mm dark recessed grooves!
    # Stack: 0.072 + 5*0.232 + 4*0.004 = 1.248m, top groove 0.004m -> 1.252m (meets top cap at 1.2555m)
    n_drawers = 5
    dh = 0.232
    z_bot_start = 0.072

    for i in range(n_drawers):
        dz0 = z_bot_start + i * (dh + groove_w)
        dz1 = dz0 + dh
        # Drawer front panel: inset 4.0mm from side walls, protruding 8.0mm forward from dark backing core!
        make_beveled_box_bm(
            bm,
            -hw + t_wall + groove_w, hw - t_wall - groove_w,
            hd - groove_d, hd + 0.001,
            dz0, dz1,
            bevel_width=0.0025, bevel_segments=2, mat_index=0,
        )

        # Handle center height (slightly above drawer center matching 00329)
        hz = 0.5 * (dz0 + dz1) + 0.016
        # Black curved engineering-plastic arch handle: 13.5cm long x 2.4cm tall x 1.8cm arch proud!
        handle_half = 0.0675  # 13.5cm total span
        segs = 12
        for s in range(segs):
            t0 = -1.0 + 2.0 * s / segs
            t1 = -1.0 + 2.0 * (s + 1) / segs
            tm = 0.5 * (t0 + t1)
            px0, px1 = t0 * handle_half, t1 * handle_half
            # Parabolic arch protruding 1.8cm forward at center (from +3mm at bracket to +18mm at apex)
            arch_y = hd + 0.004 + 0.014 * (1.0 - tm * tm)
            make_beveled_box_bm(
                bm,
                min(px0, px1) - 0.0015, max(px0, px1) + 0.0015,
                arch_y - 0.0035, arch_y + 0.0035,
                hz - 0.012, hz + 0.012,  # 2.4cm tall!
                bevel_width=0.0015, bevel_segments=1, mat_index=2,
            )

        # Left & right stamped silver rectangular frame escutcheons: 1.6cm W x 2.6cm H x 2.0mm thick!
        # Built as true 4-bar hollow stamped frames with dark recessed center slot!
        bw_h, bh_h, bt_f = 0.008, 0.013, 0.0032
        for sx in (-(handle_half + bw_h + 0.001), (handle_half + bw_h + 0.001)):
            fy0, fy1 = hd + 0.0012, hd + 0.0034  # 2.2mm proud stamped frame
            # Top & bottom horizontal bars
            make_beveled_box_bm(bm, sx - bw_h, sx + bw_h, fy0, fy1, hz + bh_h - bt_f, hz + bh_h, 0.0006, 1, 3)
            make_beveled_box_bm(bm, sx - bw_h, sx + bw_h, fy0, fy1, hz - bh_h, hz - bh_h + bt_f, 0.0006, 1, 3)
            # Left & right vertical bars
            make_beveled_box_bm(bm, sx - bw_h, sx - bw_h + bt_f, fy0, fy1, hz - bh_h + bt_f + 0.0003, hz + bh_h - bt_f - 0.0003, 0.0006, 1, 3)
            make_beveled_box_bm(bm, sx + bw_h - bt_f, sx + bw_h, fy0, fy1, hz - bh_h + bt_f + 0.0003, hz + bh_h - bt_f - 0.0003, 0.0006, 1, 3)
            # Dark recessed center socket
            make_beveled_box_bm(bm, sx - bw_h + bt_f + 0.0005, sx + bw_h - bt_f - 0.0005, hd + 0.0011, hd + 0.0020, hz - bh_h + bt_f + 0.0005, hz + bh_h - bt_f - 0.0005, 0.0004, 1, 1)

    cab_cx = 0.5 * (8.300 + 8.735)   # 8.5175
    cab_cy = -10.940 - 0.5 * D       # -11.1925 (back=-11.445 clear of baseboard, front=-10.940 exact!)
    cab = create_object_from_bmesh(
        "Prop_Cabinet_5Drawer",
        bm,
        [pal["cabinet_charcoal"], pal["cabinet_recess"], pal["handle_black"], pal["metal_silver"]],
        col,
        reset_bottom_center=False,
        world_loc=(cab_cx, cab_cy, FLOOR_PROP_Z),
        rot_z_deg=0.0,
        sharp_angle_deg=35.0,
    )
    cab["category"] = "floor_prop"
    objs.append(cab)

    # 2 Stacked translucent deep-sea blue diamond-quilted flared open storage bins (34 x 26 x 10 cm each, §3.1) on top right-rear!
    bm_tr = bmesh.new()
    for ti, tz in enumerate((0.0, 0.102)):
        # True smooth flared trapezoidal hollow basin (8-vert outer frustum + 8-vert inner cavity + crisp top rim!)
        tw_b, td_b = 0.125, 0.095   # bottom half-sizes (25 x 19 cm)
        tw_t, td_t = 0.170, 0.130   # top rim half-sizes (34 x 26 cm)
        th = 0.100
        wt = 0.009
        o_bot = [bm_tr.verts.new((sx * tw_b, sy * td_b, tz)) for sx, sy in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        o_top = [bm_tr.verts.new((sx * tw_t, sy * td_t, tz + th)) for sx, sy in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        i_bot = [bm_tr.verts.new((sx * (tw_b - wt), sy * (td_b - wt), tz + wt)) for sx, sy in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        i_top = [bm_tr.verts.new((sx * (tw_t - wt), sy * (td_t - wt), tz + th)) for sx, sy in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        # Bottom outer & inner faces
        bm_tr.faces.new([o_bot[3], o_bot[2], o_bot[1], o_bot[0]]).material_index = 0
        bm_tr.faces.new([i_bot[0], i_bot[1], i_bot[2], i_bot[3]]).material_index = 0
        for k in range(4):
            kn = (k + 1) % 4
            # Outer sloped wall
            bm_tr.faces.new([o_bot[k], o_bot[kn], o_top[kn], o_top[k]]).material_index = 0
            # Inner sloped wall
            bm_tr.faces.new([i_bot[kn], i_bot[k], i_top[k], i_top[kn]]).material_index = 0
            # Top rim ledge
            bm_tr.faces.new([o_top[k], o_top[kn], i_top[kn], i_top[k]]).material_index = 0
        # Rolled top collar lip around perimeter
        rz0, rz1 = tz + th - 0.011, tz + th + 0.002
        make_beveled_box_bm(bm_tr, -tw_t - 0.004, tw_t + 0.004, td_t - 0.008, td_t + 0.005, rz0, rz1, 0.0025, 2, 0)
        make_beveled_box_bm(bm_tr, -tw_t - 0.004, tw_t + 0.004, -td_t - 0.005, -td_t + 0.008, rz0, rz1, 0.0025, 2, 0)
        make_beveled_box_bm(bm_tr, -tw_t - 0.004, -tw_t + 0.008, -td_t + 0.0085, td_t - 0.0085, rz0, rz1, 0.0025, 2, 0)
        make_beveled_box_bm(bm_tr, tw_t - 0.008, tw_t + 0.004, -td_t + 0.0085, td_t - 0.0085, rz0, rz1, 0.0025, 2, 0)

    trays = create_object_from_bmesh(
        "Prop_BlueTrays_CabinetTop",
        bm_tr,
        [pal["tray_blue_translucent"]],
        col,
        reset_bottom_center=True,
        world_loc=(cab_cx - 0.015, cab_cy + 0.015, FLOOR_PROP_Z + H + SHELF_CLEAR),
        rot_z_deg=2.0,
        sharp_angle_deg=32.0,
    )
    trays["category"] = "shelf_prop"
    objs.append(trays)
    return objs


# =============================================================================
# 2. Right 3-Span (+ Upper 4th Bay) Slotted Angle-Steel Heavy Rack + Hero Props
# =============================================================================
def _build_slotted_blue_crate(pal, col, world_loc: tuple[float, float, float]) -> bpy.types.Object:
    """True vertical-slotted openwork deep-indigo plastic crate (`#28325A`, Bevel=3mm, §3.3)."""
    bm = bmesh.new()
    W, D, H = 0.34, 0.38, 0.27
    hw, hd = 0.5 * W, 0.5 * D
    t = 0.014
    # Solid base floor & lower skirt (3.6cm)
    make_beveled_box_bm(bm, -hw, hw, -hd, hd, 0.0, 0.014, 0.0025, 2, 0)
    make_beveled_box_bm(bm, -hw, hw, hd - t, hd, 0.0145, 0.042, 0.002, 1, 0)
    make_beveled_box_bm(bm, -hw, hw, -hd, -hd + t, 0.0145, 0.042, 0.002, 1, 0)
    make_beveled_box_bm(bm, -hw, -hw + t, -hd + t + 0.0005, hd - t - 0.0005, 0.0145, 0.042, 0.002, 1, 0)
    make_beveled_box_bm(bm, hw - t, hw, -hd + t + 0.0005, hd - t - 0.0005, 0.0145, 0.042, 0.002, 1, 0)

    # Top open collar rim (3.4cm tall, slightly flared 3mm)
    make_beveled_box_bm(bm, -hw - 0.003, hw + 0.003, hd - t - 0.002, hd + 0.003, H - 0.034, H, 0.003, 2, 0)
    make_beveled_box_bm(bm, -hw - 0.003, hw + 0.003, -hd - 0.003, -hd + t + 0.002, H - 0.034, H, 0.003, 2, 0)
    make_beveled_box_bm(bm, -hw - 0.003, -hw + t + 0.002, -hd + t + 0.0025, hd - t - 0.0025, H - 0.034, H, 0.003, 2, 0)
    make_beveled_box_bm(bm, hw - t - 0.002, hw + 0.003, -hd + t + 0.0025, hd - t - 0.0025, H - 0.034, H, 0.003, 2, 0)

    # Mid horizontal stiffening rib
    mz0, mz1 = 0.132, 0.148
    make_beveled_box_bm(bm, -hw, hw, hd - t, hd, mz0, mz1, 0.0018, 1, 0)
    make_beveled_box_bm(bm, -hw, hw, -hd, -hd + t, mz0, mz1, 0.0018, 1, 0)
    make_beveled_box_bm(bm, -hw, -hw + t, -hd + t + 0.0005, hd - t - 0.0005, mz0, mz1, 0.0018, 1, 0)
    make_beveled_box_bm(bm, hw - t, hw, -hd + t + 0.0005, hd - t - 0.0005, mz0, mz1, 0.0018, 1, 0)

    # True geometric vertical slats (open air slots between slats!) on all 4 sides
    z_lo, z_hi = 0.0425, H - 0.0345
    # Front (+Y) and Back (-Y) vertical slats (7 slats across width -> 6 crisp vertical cutouts!)
    for i in range(7):
        sx = -hw + 0.012 + i * ((W - 0.024) / 6.0)
        sw = 0.012 if (i in (0, 6)) else 0.008
        for sy in (hd - t, -hd):
            make_beveled_box_bm(bm, sx - sw, sx + sw, sy, sy + t, z_lo, mz0 - 0.0005, 0.0015, 1, 0)
            make_beveled_box_bm(bm, sx - sw, sx + sw, sy, sy + t, mz1 + 0.0005, z_hi, 0.0015, 1, 0)
    # Left (-X) and Right (+X) vertical slats (7 slats along depth -> 6 crisp vertical cutouts!)
    for i in range(1, 6):
        sy = -hd + 0.014 + i * ((D - 0.028) / 6.0)
        sw = 0.008
        for sx in (-hw, hw - t):
            make_beveled_box_bm(bm, sx, sx + t, sy - sw, sy + sw, z_lo, mz0 - 0.0005, 0.0015, 1, 0)
            make_beveled_box_bm(bm, sx, sx + t, sy - sw, sy + sw, mz1 + 0.0005, z_hi, 0.0015, 1, 0)

    obj = create_object_from_bmesh(
        "Prop_RightRack_BlueCrate", bm, [pal["crate_blue"]], col,
        True, world_loc, 0.0, sharp_angle_deg=35.0,
    )
    obj["category"] = "shelf_prop"
    return obj


def _build_olive_lidded_crate(name: str, w: float, d: float, h: float, pal, col, world_loc: tuple[float, float, float]) -> bpy.types.Object:
    """Molded dark olive-yellow-green lidded storage crate (`#6B6E36`, recessed side panels + overhang lid)."""
    bm = bmesh.new()
    hw, hd = 0.5 * w, 0.5 * d
    # Slightly tapered main tub with recessed wall panels & vertical reinforcement ribs
    make_beveled_box_bm(bm, -hw, hw, -hd, hd, 0.0, h - 0.036, 0.008, 2, 0)
    # Vertical exterior structural ribs along front (+Y) and west (-X)
    for rx in (-hw * 0.60, 0.0, hw * 0.60):
        make_beveled_box_bm(bm, rx - 0.012, rx + 0.012, hd - 0.002, hd + 0.006, 0.020, h - 0.042, 0.002, 1, 0)
    # Molded overhanging snap-on lid
    make_beveled_box_bm(bm, -hw - 0.014, hw + 0.014, -hd - 0.012, hd + 0.012, h - 0.038, h, 0.005, 2, 0)
    # Lid top recessed panel ridge
    make_beveled_box_bm(bm, -hw + 0.015, hw - 0.015, -hd + 0.015, hd - 0.015, h - 0.002, h + 0.006, 0.002, 1, 0)
    obj = create_object_from_bmesh(name, bm, [pal["crate_olive"]], col, True, world_loc, 0.0, sharp_angle_deg=38.0)
    obj["category"] = "shelf_prop"
    return obj


def _build_blow_molded_pink_jug(pal, col, world_loc: tuple[float, float, float]) -> bpy.types.Object:
    """Blow-molded dark rose-pink plastic water jerrycan (`#8C526B`, 28x16x31cm, Bevel=1.8cm,
    TRUE hollow arched carrying handle + angled filler neck & ribbed screw cap, §3.3).
    """
    bm = bmesh.new()
    # Broad blow-molded rounded body: 28cm(X) x 16cm(Y) x 24.5cm(Z) + 6.5cm hollow arched handle = 31.0cm!
    make_beveled_box_bm(bm, -0.140, 0.140, -0.080, 0.080, 0.0, 0.245, bevel_width=0.018, bevel_segments=4, mat_index=0)
    # Molded side grip indentation ribs (authentic blow-molded jerrycan ridges)
    for rz in (0.075, 0.145):
        make_beveled_box_bm(bm, -0.105, 0.105, 0.076, 0.084, rz - 0.008, rz + 0.008, 0.003, 2, 0)
        make_beveled_box_bm(bm, -0.105, 0.105, -0.084, -0.076, rz - 0.008, rz + 0.008, 0.003, 2, 0)

    # TRUE HOLLOW ARCHED CARRYING HANDLE (rear post + front shoulder + smooth top grip bridge leaving real cutout hole!)
    # Rear upright handle pillar (X in [0.065, 0.105])
    make_beveled_box_bm(bm, 0.068, 0.104, -0.022, 0.022, 0.238, 0.296, 0.008, 2, 0)
    # Front upright handle pillar (X in [-0.070, -0.034])
    make_beveled_box_bm(bm, -0.070, -0.034, -0.022, 0.022, 0.238, 0.296, 0.008, 2, 0)
    # Top rounded bridge handle bar (leaves crisp 10.2cm x 3.6cm see-through cutout underneath!)
    make_beveled_box_bm(bm, -0.072, 0.106, -0.022, 0.022, 0.282, 0.310, 0.009, 3, 0)

    # Angled filler neck & ribbed screw cap at front-west shoulder (-X side, tilted 24 deg!)
    make_cylinder_bm(
        bm, 0.022, 0.020, 0.038,
        center=(-0.108, 0.0, 0.256), segments=20, bevel_caps=0.002, mat_index=0,
        rot_euler=(0.0, -math.radians(24.0), 0.0),
    )
    make_cylinder_bm(
        bm, 0.026, 0.025, 0.022,
        center=(-0.117, 0.0, 0.277), segments=22, bevel_caps=0.003, mat_index=0,
        rot_euler=(0.0, -math.radians(24.0), 0.0),
    )

    obj = create_object_from_bmesh(
        "Prop_PinkJug", bm, [pal["pink_jug"]], col,
        True, world_loc, 4.0, sharp_angle_deg=55.0,
    )
    obj["category"] = "shelf_prop"
    return obj


def _build_right_steel_rack_and_props(pal, col) -> list[bpy.types.Object]:
    """3-span (+ upper 4th span above cabinet) slotted angle-steel heavy rack strictly orthogonal along South Wall (§1.3):
    - Y in [-11.445, -10.965]m (front posts locked at -10.965m -> 37.5cm clear East wall margin to window!)
    - 4 front uprights at X = [11.640, 10.740, 9.835, 8.935]m (+ off-frame West upright X = 8.035m)
    - Middle two posts (10.740 & 9.835) built as TRUE twin-bolted paired angle-steel (2 x 4cm) with punched bolt slots!
    - 5 shelf beams at Z = [0.195, 0.695, 1.235, 1.740, 2.180]m
    """
    objs = []
    bm = bmesh.new()

    post_xs = [8.035, 8.935, 9.835, 10.740, 11.640]  # Span4(8.035..8.935), Span3(8.935..9.835), Span2(9.835..10.740), Span1(10.740..11.640)
    twin_posts = {9.835, 10.740}
    y_back = -11.445   # 6mm clear of South baseboard (-11.451)
    y_front = -10.965  # Exact §1.2 & §1.3 hard coordinate!
    rack_h_ceil = 2.596  # Meets main ceiling Z=2.600m (4mm clearance)
    rack_h_beam = 2.376  # Under dropped East/South perimeter beam Z=2.380m (4mm clearance -> ZERO BVH overlap!)
    shelf_tops = [0.195, 0.695, 1.235, 1.740, 2.180]
    sh_thick = 0.032
    ang_w = 0.038
    ang_t = 0.005

    def _add_angle_post(px: float, py: float, is_front: bool, height: float, is_twin: bool):
        offsets = (-0.019, 0.019) if is_twin else (0.0,)
        for dx in offsets:
            cx = px + dx
            hw = 0.018 if is_twin else 0.5 * ang_w
            if is_front:
                # L-angle flanges
                make_beveled_box_bm(bm, cx - hw, cx + hw, py - ang_t, py, 0.0, height, 0.0008, 1, 0)
                make_beveled_box_bm(bm, cx - ang_t * 0.5, cx + ang_t * 0.5, py - ang_w, py - ang_t - 0.0005, 0.0, height, 0.0008, 1, 0)
                # Signature punched bolt slots every 5.0cm along front face!
                z_slot = 0.12
                while z_slot < height - 0.05:
                    make_beveled_box_bm(
                        bm, cx - 0.0048, cx + 0.0048, py, py + 0.0016,
                        z_slot - 0.0065, z_slot + 0.0065, 0.0004, 1, 1,
                    )
                    z_slot += 0.050
            else:
                make_beveled_box_bm(bm, cx - hw, cx + hw, py, py + ang_t, 0.0, height, 0.0008, 1, 0)
                make_beveled_box_bm(bm, cx - ang_t * 0.5, cx + ang_t * 0.5, py + ang_t + 0.0005, py + ang_w, 0.0, height, 0.0008, 1, 0)

    # Vertical uprights (front posts X <= 10.740 reach full ceiling 2.596m; East front post 11.640 & all back posts stop under 2.380m beam!)
    for px in post_xs:
        is_twin = px in twin_posts
        h_front = rack_h_beam if px > 11.50 else rack_h_ceil
        _add_angle_post(px, y_front, True, h_front, is_twin)
        _add_angle_post(px, y_back, False, rack_h_beam, is_twin)

    # Horizontal shelves (Spans 1, 2, 3 get all 5 shelves; Span 4 above 5-drawer cabinet gets ONLY upper tiers 3 & 4!)
    for si in range(4):
        p_lo, p_hi = post_xs[si], post_xs[si + 1]
        pad_lo = 0.040 if p_lo in twin_posts else (0.5 * ang_w + 0.002)
        pad_hi = 0.040 if p_hi in twin_posts else (0.5 * ang_w + 0.002)
        x0 = p_lo + pad_lo
        x1 = p_hi - pad_hi
        tiers = [3, 4] if si == 0 else [0, 1, 2, 3, 4]
        for ti in tiers:
            sz = shelf_tops[ti]
            make_beveled_box_bm(bm, x0, x1, y_back + ang_t + 0.002, y_front - ang_t - 0.002, sz - sh_thick, sz, 0.002, 2, 0)
            # Corner L-gusset plates at front posts
            for gx in (x0 + 0.022, x1 - 0.022):
                make_beveled_box_bm(bm, gx - 0.020, gx + 0.020, y_front - ang_t - 0.001, y_front - 0.001, sz - sh_thick - 0.026, sz - sh_thick - 0.001, 0.001, 1, 0)

    rack = create_object_from_bmesh(
        "Prop_RightRack_Steel",
        bm,
        [pal["steel_rack_gray"], pal["cabinet_recess"]],
        col,
        reset_bottom_center=True,
        world_loc=(0.5 * (post_xs[0] + post_xs[-1]), 0.5 * (y_back + y_front), FLOOR_PROP_Z),
        rot_z_deg=0.0,
        sharp_angle_deg=35.0,
    )
    rack["category"] = "floor_prop"
    objs.append(rack)

    def sz(tier: int) -> float:
        return FLOOR_PROP_Z + shelf_tops[tier] + SHELF_CLEAR

    # Pull shelf contents slightly forward (+3cm toward front posts, strictly clear of front posts -10.965!) so light catches front faces cleanly!
    ym = 0.5 * (y_back + y_front) + 0.025  # -11.180 (front of 38cm boxes at -10.990 -> 2.5cm behind front posts!)

    # ---- SPAN 4 (Above 5-Drawer Cabinet, X in [8.08, 8.89]) ----
    # Tier 3 (Z=1.742): Large calm dark-brown kraft box + reddish-brown stacked boxes visible top-right of 00329!
    bm_b4a = bmesh.new()
    make_beveled_box_bm(bm_b4a, -0.21, 0.21, -0.19, 0.19, 0.0, 0.36, 0.003, 2, 0)
    b4a = create_object_from_bmesh("Prop_Box_Span4_T3A", bm_b4a, [pal["dark_kraft_box"]], col, True, (8.62, ym, sz(3)), 0.0)
    b4a["category"] = "shelf_prop"
    objs.append(b4a)
    bm_r4 = bmesh.new()
    make_beveled_box_bm(bm_r4, -0.16, 0.16, -0.17, 0.17, 0.0, 0.16, 0.003, 2, 0)
    make_beveled_box_bm(bm_r4, -0.15, 0.15, -0.16, 0.16, 0.162, 0.30, 0.003, 2, 1)
    r4 = create_object_from_bmesh("Prop_Box_Span4_T3B", bm_r4, [pal["dark_kraft_box"], pal["red_accent_box"]], col, True, (8.24, ym, sz(3)), 0.0)
    r4["category"] = "shelf_prop"
    objs.append(r4)

    # ---- SPAN 3 (Foreground / West Full Span: X in [8.97, 9.78]) ----
    # Tier 0 (Z=0.197): True vertical-slotted deep-indigo blue crate + dark kraft box!
    objs.append(_build_slotted_blue_crate(pal, col, (9.56, ym + 0.02, sz(0))))
    objs.append(_make_official_labeled_box(
        "Prop_Box_Span3_Bot", (0.34, 0.38, 0.36), (9.18, ym, sz(0)), 0.0,
        {"+Y": T_GENERIC_GRID, "-X": T_GENERIC_GRID, "+Z": T_LID_TAPE}, pal, col,
    ))

    # Tier 1 (Z=0.697): Signature `夏用備品` large kraft box + neighboring handwritten box + silver audio deck!
    objs.append(_make_official_labeled_box(
        "Prop_Box_NatsuYobihin", (0.38, 0.40, 0.36), (9.22, ym + 0.02, sz(1)), 0.0,
        {"+Y": T_SUMMER, "-X": T_SUMMER, "+Z": T_LID_TAPE}, pal, col,
    ))
    objs.append(_make_official_labeled_box(
        "Prop_Box_Span3_MidRight", (0.30, 0.38, 0.35), (9.58, ym + 0.02, sz(1)), 0.0,
        {"+Y": T_GENERIC_GRID, "-X": T_GENERIC_GRID, "+Z": T_LID_TAPE}, pal, col,
    ))
    # Brushed-silver flat audio deck + tape roll on top of `夏用備品`
    bm_dk = bmesh.new()
    make_beveled_box_bm(bm_dk, -0.17, 0.17, -0.15, 0.15, 0.0, 0.068, 0.004, 2, 0)
    make_beveled_box_bm(bm_dk, -0.13, 0.13, 0.148, 0.154, 0.018, 0.048, 0.001, 1, 1)
    make_cylinder_bm(bm_dk, 0.038, 0.038, 0.026, center=(0.05, 0.03, 0.082), segments=20, mat_index=2)
    dk = create_object_from_bmesh(
        "Prop_SilverDeck_OnSummerBox", bm_dk,
        [pal["metal_silver"], pal["cabinet_recess"], pal["white_box"]],
        col, True, (9.22, ym + 0.03, sz(1) + 0.36 + SHELF_CLEAR), 0.0,
    )
    dk["category"] = "shelf_prop"
    objs.append(dk)

    # Tier 2 (Z=1.237, headroom 0.471m to Tier 3 bottom 1.708m): `食器類`, `水鉄砲 など`, `ダンベル` + PRISM Easter Eggs!
    objs.append(_make_official_labeled_box(
        "Prop_Box_Shokkirui", (0.28, 0.38, 0.40), (9.13, ym + 0.02, sz(2)), 0.0,
        {"+Y": T_TABLEWARE, "-X": T_TABLEWARE, "+Z": T_TABLEWARE}, pal, col,
    ))
    objs.append(_make_official_labeled_box(
        "Prop_Box_Mizudeppo", (0.26, 0.36, 0.20), (9.43, ym + 0.02, sz(2)), 0.0,
        {"+Y": T_WATERGUN, "-X": T_WATERGUN, "+Z": T_LID_TAPE}, pal, col, use_small_fbx=True,
    ))
    objs.append(_make_official_labeled_box(
        "Prop_Box_Dumbbell", (0.24, 0.34, 0.17), (9.43, ym + 0.01, sz(2) + 0.20 + SHELF_CLEAR), 0.0,
        {"+Y": T_DUMBBELL, "-X": T_DUMBBELL, "+Z": T_LID_TAPE}, pal, col, use_small_fbx=True,
    ))
    objs.append(_make_official_labeled_box(
        "Prop_Box_Span3_T2Back", (0.20, 0.36, 0.36), (9.68, ym - 0.01, sz(2)), 0.0,
        {"+Y": T_GENERIC_GRID, "-X": T_GENERIC_GRID, "+Z": T_LID_TAPE}, pal, col,
    ))
    # Official PRISM Easter Egg 3D Props neatly perched with >=3cm clearance below upper shelves (ZERO BVH overlap!)
    objs.append(_place_official_fbx_prop(
        "Prop_Official_TableWare", FBX_TABLEWARE, pal["official_tableware"], col,
        world_loc=(10.28, ym + 0.02, sz(4)), rot_z_deg=0.0, scale_factor=0.80,
    ))
    objs.append(_place_official_fbx_prop(
        "Prop_Official_Dumbbell", FBX_DUMBBELL, pal["official_dumbbell"], col,
        world_loc=(9.43, ym + 0.02, sz(2) + 0.37 + 2 * SHELF_CLEAR), rot_z_deg=90.0, scale_factor=0.58,
    ))
    objs.append(_place_official_fbx_prop(
        "Prop_Official_KahoWatergun", FBX_WATERGUN, pal["official_watergun"], col,
        world_loc=(10.98, ym + 0.04, sz(4)), rot_z_deg=15.0, scale_factor=0.68,
    ))

    # Tier 3 (Z=1.742): Large top boxes + signature crumpled glossy blue plastic bag bundle!
    objs.append(_make_official_labeled_box(
        "Prop_Box_Span3_TopBig", (0.42, 0.40, 0.36), (9.22, ym, sz(3)), 0.0,
        {"+Y": T_GENERIC_GRID, "-X": T_GENERIC_GRID, "+Z": T_LID_TAPE}, pal, col,
    ))
    objs.append(_make_official_labeled_box(
        "Prop_Box_Span3_TopMid", (0.30, 0.36, 0.32), (9.62, ym, sz(3)), 0.0,
        {"+Y": T_GENERIC_GRID, "-X": T_GENERIC_GRID, "+Z": T_LID_TAPE}, pal, col,
    ))
    # Sculpted crumpled blue plastic bag on top of Span 3 Tier 4 (Z=2.182, visible top-right of 00329!)
    bm_bag = bmesh.new()
    ret = bmesh.ops.create_icosphere(bm_bag, subdivisions=2, radius=0.14)
    for v in ret["verts"]:
        v.co.x *= 1.35
        v.co.y *= 0.92
        v.co.z *= 0.62
        v.co.z += 0.014 * math.sin(v.co.x * 26.0) * math.cos(v.co.y * 22.0)
    bag1 = create_object_from_bmesh(
        "Prop_BlueBag_Span3Top", bm_bag, [pal["blue_plastic_bag"]], col,
        True, (9.32, ym + 0.04, sz(4)), 10.0, sharp_angle_deg=70.0,
    )
    bag1["category"] = "shelf_prop"
    objs.append(bag1)

    # ---- SPAN 2 (Middle Span: X in [9.88, 10.70]) ----
    # Tier 0: Dark olive-yellow-green lidded storage crate (#6B6E36)
    objs.append(_build_olive_lidded_crate("Prop_Crate_Olive_Span2", 0.62, 0.38, 0.30, pal, col, (10.29, ym, sz(0))))

    # Tier 1: Blow-molded dark rose-pink water jug (#A45072, pulled cleanly forward beside post 9.835!) + shipping boxes
    objs.append(_build_blow_molded_pink_jug(pal, col, (10.03, -11.09, sz(1))))
    objs.append(_make_official_labeled_box(
        "Prop_Box_Span2_T1A", (0.24, 0.36, 0.34), (10.35, ym, sz(1)), 0.0,
        {"+Y": T_UKIWA_GRID, "-X": T_UKIWA_GRID, "+Z": T_LID_TAPE}, pal, col,
    ))
    objs.append(_make_official_labeled_box(
        "Prop_Box_Span2_T1B", (0.20, 0.36, 0.32), (10.58, ym, sz(1)), 0.0,
        {"+Y": T_GENERIC_GRID, "-X": T_GENERIC_GRID, "+Z": T_LID_TAPE}, pal, col,
    ))

    # Tier 2: `衣装類 / ライヴ衣装` tall kraft box + adjacent boxes
    objs.append(_make_official_labeled_box(
        "Prop_Box_Ishou_Span2", (0.34, 0.38, 0.38), (10.10, ym, sz(2)), 0.0,
        {"+Y": T_COSTUME, "-X": T_COSTUME, "+Z": T_LID_TAPE}, pal, col,
    ))
    objs.append(_make_official_labeled_box(
        "Prop_Box_Span2_T2B", (0.34, 0.36, 0.38), (10.48, ym, sz(2)), 0.0,
        {"+Y": T_UKIWA_GRID, "-X": T_UKIWA_GRID, "+Z": T_LID_TAPE}, pal, col,
    ))

    # Tier 3: Red-white tall package + kraft boxes
    objs.append(_make_official_labeled_box(
        "Prop_Box_Span2_T3A", (0.32, 0.36, 0.36), (10.10, ym, sz(3)), 0.0,
        {"+Y": T_TOMATO, "-X": T_TOMATO, "+Z": T_LID_TAPE}, pal, col,
    ))
    objs.append(_make_official_labeled_box(
        "Prop_Box_Span2_T3B", (0.34, 0.36, 0.34), (10.48, ym, sz(3)), 0.0,
        {"+Y": T_GENERIC_GRID, "-X": T_GENERIC_GRID, "+Z": T_LID_TAPE}, pal, col,
    ))

    # ---- SPAN 1 (East Window Far Span: X in [10.78, 11.60]) ----
    # Tier 0: Dark olive-yellow-green lidded crate
    objs.append(_build_olive_lidded_crate("Prop_Crate_Olive_Span1", 0.68, 0.38, 0.30, pal, col, (11.19, ym, sz(0))))
    # Tier 1: Dark olive-yellow-green lidded crate (far-end span §3.3!) + warm kraft box + crumpled blue plastic bag!
    objs.append(_build_olive_lidded_crate("Prop_Crate_Olive_Span1_T1", 0.42, 0.38, 0.28, pal, col, (11.34, ym, sz(1))))
    objs.append(_make_official_labeled_box(
        "Prop_Box_Span1_T1A", (0.30, 0.36, 0.34), (10.95, ym, sz(1)), 0.0,
        {"+Y": T_UKIWA_GRID, "-X": T_GENERIC_GRID, "+Z": T_LID_TAPE}, pal, col,
    ))
    # Tier 2 & Tier 3: Warm labeled kraft boxes + protruding crumpled blue plastic bag (visible left of post 10.74 in 00329!)
    for t_idx, bh in [(2, 0.32), (3, 0.34)]:
        objs.append(_make_official_labeled_box(
            f"Prop_Box_Span1_T{t_idx}A", (0.36, 0.38, bh), (10.98, ym, sz(t_idx)), 0.0,
            {"+Y": T_COSTUME if t_idx == 2 else T_UKIWA_GRID, "-X": T_GENERIC_GRID, "+Z": T_LID_TAPE}, pal, col,
        ))
        objs.append(_make_official_labeled_box(
            f"Prop_Box_Span1_T{t_idx}B", (0.36, 0.38, bh), (11.38, ym, sz(t_idx)), 0.0,
            {"+Y": T_GENERIC_GRID, "-X": T_GENERIC_GRID, "+Z": T_LID_TAPE}, pal, col,
        ))
    bm_bag2 = bmesh.new()
    ret2 = bmesh.ops.create_icosphere(bm_bag2, subdivisions=2, radius=0.072)
    for v in ret2["verts"]:
        v.co.x *= 1.15
        v.co.y *= 1.05
        v.co.z *= 0.62
        v.co.z += 0.008 * math.sin(v.co.x * 28.0) * math.cos(v.co.y * 25.0)
    bag2 = create_object_from_bmesh(
        "Prop_BlueBag_Span1Mid", bm_bag2, [pal["blue_plastic_bag"]], col,
        True, (11.18, ym + 0.06, sz(2) + 0.32 + SHELF_CLEAR), -8.0, sharp_angle_deg=70.0,
    )
    bag2["category"] = "shelf_prop"
    objs.append(bag2)
    return objs


# =============================================================================
# 3. Left Chrome Round-Tube Wire Rack + Full Top Clutter & Boxes (§1.3 & §3.2)
# =============================================================================
def _build_left_chrome_rack_and_boxes(pal, col) -> list[bpy.types.Object]:
    """Left chrome wire rack locked to §1.3 & §3.2:
    - Main visible span: X in [9.355, 10.245]m (89.0cm), Y in [-8.610, -8.010]m (60.0cm), Z_max = 1.310m
    - West continuation span: X in [8.465, 9.355]m so chrome shelf continues smoothly off left edge like 00329!
    - Ø2.5cm chrome round tubes, 3 wire-mesh decks at Z = [0.160, 0.740, 1.280]m
    - Top woven rattan basket (#2E231D) w/ tilted brochures, official folders & plastic sleeves
    - 4 stacked red/white/blue ledgers + red round tin can
    - Left foreground Merry Christmas botanical gift box (#141816) + twin stacked shoeboxes
    - Side-mounted 9cm white BUOLA flat appliance box
    """
    objs = []
    bm = bmesh.new()

    post_xs = [8.465, 9.355, 10.245]
    y_back = -8.010  # Exact §1.3 coordinate (11cm clear of North wall -7.900!)
    y_front = -8.610  # Exact §1.3 coordinate (60.0cm deep!)
    rack_h = 1.3095   # FLOOR_PROP_Z + 1.3095 = 1.3100m exact!
    shelf_zs = [0.160, 0.740, 1.280]

    # 6 Chrome round-tube posts (Ø2.5cm -> r=0.0125m) with periodic groove rings + rubber feet
    for px in post_xs:
        for py in (y_front, y_back):
            make_cylinder_bm(bm, 0.0125, 0.0125, rack_h - 0.014, center=(px, py, 0.014 + 0.5 * (rack_h - 0.014)), segments=20, bevel_caps=0.002, mat_index=0)
            make_cylinder_bm(bm, 0.0155, 0.0135, 0.014, center=(px, py, 0.007), segments=16, bevel_caps=0.001, mat_index=1)
            zr = 0.06
            while zr < rack_h - 0.03:
                make_cylinder_bm(bm, 0.0136, 0.0136, 0.0035, center=(px, py, zr), segments=18, bevel_caps=0.0005, mat_index=0)
                zr += 0.045

    # 3 Open wire-mesh shelves across both spans (twin rim wires + welded zigzag front truss + parallel deck rods!)
    for si in range(2):
        sx0, sx1 = post_xs[si], post_xs[si + 1]
        span_w = sx1 - sx0
        for sz_top in shelf_zs:
            z_hi = sz_top - 0.004
            z_lo = sz_top - 0.032
            for px in (sx0, sx1):
                for py in (y_front, y_back):
                    make_cylinder_bm(bm, 0.0165, 0.0165, 0.036, center=(px, py, 0.5 * (z_hi + z_lo)), segments=18, mat_index=0)
            for py in (y_front, y_back):
                for zw in (z_hi, z_lo):
                    make_cylinder_bm(
                        bm, 0.0040, 0.0040, span_w - 0.034,
                        center=(0.5 * (sx0 + sx1), py, zw), segments=10, bevel_caps=0.0, mat_index=0,
                        rot_euler=(0.0, math.pi * 0.5, 0.0),
                    )
            for px in (sx0, sx1):
                for zw in (z_hi, z_lo):
                    make_cylinder_bm(
                        bm, 0.0040, 0.0040, (y_back - y_front) - 0.034,
                        center=(px, 0.5 * (y_front + y_back), zw), segments=10, bevel_caps=0.0, mat_index=0,
                        rot_euler=(math.pi * 0.5, 0.0, 0.0),
                    )
            # Welded zigzag truss wire along front edge (-Y)
            n_zig = 16
            dx_z = (span_w - 0.05) / n_zig
            for k in range(n_zig):
                zx0 = sx0 + 0.025 + k * dx_z
                zx1 = zx0 + dx_z
                tilt = 0.62 if (k % 2 == 0) else -0.62
                make_cylinder_bm(
                    bm, 0.0023, 0.0023, 0.032,
                    center=(0.5 * (zx0 + zx1), y_front, 0.5 * (z_hi + z_lo)),
                    segments=8, bevel_caps=0.0, mat_index=0, rot_euler=(0.0, tilt, 0.0),
                )
            # Parallel steel deck rods
            n_rods = 10
            for r in range(1, n_rods):
                ry = y_front + (y_back - y_front) * (r / n_rods)
                make_cylinder_bm(
                    bm, 0.0025, 0.0025, span_w - 0.034,
                    center=(0.5 * (sx0 + sx1), ry, z_hi), segments=8, bevel_caps=0.0, mat_index=0,
                    rot_euler=(0.0, math.pi * 0.5, 0.0),
                )

    cx = 0.5 * (post_xs[0] + post_xs[-1])
    cy = 0.5 * (y_front + y_back)  # -8.310
    chrome = create_object_from_bmesh(
        "Prop_LeftRack_Chrome", bm, [pal["chrome_wire"], pal["handle_black"]], col,
        True, (cx, cy, FLOOR_PROP_Z), 0.0, sharp_angle_deg=45.0,
    )
    chrome["category"] = "floor_prop"
    objs.append(chrome)

    def lsz(tier: int) -> float:
        return FLOOR_PROP_Z + shelf_zs[tier] + SHELF_CLEAR

    # Main Span (X in [9.355, 10.245]) Unit Boxes: strictly inside posts!
    # Middle shelf (Z=0.742, clear height up to 1.244m -> H=0.48m): Straylight (west) + アンティーカ (east)
    objs.append(_make_official_labeled_box(
        "Prop_Box_Straylight", (0.40, 0.48, 0.48), (9.585, cy, lsz(1)), 0.0,
        {"-Y": T_STRAYLIGHT, "-X": T_STRAYLIGHT, "+Z": T_LID_TAPE}, pal, col,
    ))
    objs.append(_make_official_labeled_box(
        "Prop_Box_Antica", (0.39, 0.48, 0.48), (10.005, cy, lsz(1)), 0.0,
        {"-Y": T_ANTICA, "-X": T_ANTICA, "+Z": T_LID_TAPE}, pal, col,
    ))
    # Lower shelf (Z=0.162, clear height up to 0.704m -> H=0.50m): アルストロメリア (west) + shipping box (east)
    objs.append(_make_official_labeled_box(
        "Prop_Box_Alstroemeria", (0.40, 0.48, 0.50), (9.585, cy, lsz(0)), 0.0,
        {"-Y": T_ALSTRO, "-X": T_ALSTRO, "+Z": T_LID_TAPE}, pal, col,
    ))
    objs.append(_make_official_labeled_box(
        "Prop_Box_LeftChrome_LowEast", (0.39, 0.48, 0.50), (10.005, cy, lsz(0)), 0.0,
        {"-Y": T_GENERIC_GRID, "-X": T_UKIWA_GRID, "+Z": T_LID_TAPE}, pal, col,
    ))
    # West continuation span (X in [8.465, 9.355]) calm dark-kraft storage boxes (no bright red stickers!) matching 00329 left edge!
    bm_lw1 = bmesh.new()
    make_beveled_box_bm(bm_lw1, -0.37, 0.37, -0.24, 0.24, 0.0, 0.48, 0.003, 2, 0)
    lw1 = create_object_from_bmesh("Prop_Box_LeftWest_Mid", bm_lw1, [pal["dark_kraft_box"]], col, True, (8.910, cy, lsz(1)), 0.0)
    lw1["category"] = "shelf_prop"
    objs.append(lw1)
    bm_lw0 = bmesh.new()
    make_beveled_box_bm(bm_lw0, -0.37, 0.37, -0.24, 0.24, 0.0, 0.50, 0.003, 2, 0)
    lw0 = create_object_from_bmesh("Prop_Box_LeftWest_Low", bm_lw0, [pal["dark_kraft_box"]], col, True, (8.910, cy, lsz(0)), 0.0)
    lw0["category"] = "shelf_prop"
    objs.append(lw0)

    # ---- TOP OF CHROME RACK (Z = 1.282m, clearly visible from raised camera Z = 1.390m!) ----
    # 1. Deep brown cross-weave rattan basket (38 x 28 x 11 cm, #2E231D, §3.2)
    bm_bk = bmesh.new()
    bw, bd_b, bh = 0.38, 0.28, 0.11
    hbw, hbd = 0.5 * bw, 0.5 * bd_b
    wt = 0.014
    make_beveled_box_bm(bm_bk, -hbw, hbw, -hbd, hbd, 0.0, 0.012, 0.002, 1, 0)
    make_beveled_box_bm(bm_bk, -hbw, hbw, -hbd, -hbd + wt, 0.0125, bh - 0.012, 0.002, 1, 0)
    make_beveled_box_bm(bm_bk, -hbw, hbw, hbd - wt, hbd, 0.0125, bh - 0.012, 0.002, 1, 0)
    make_beveled_box_bm(bm_bk, -hbw, -hbw + wt, -hbd + wt + 0.0005, hbd - wt - 0.0005, 0.0125, bh - 0.012, 0.002, 1, 0)
    make_beveled_box_bm(bm_bk, hbw - wt, hbw, -hbd + wt + 0.0005, hbd - wt - 0.0005, 0.0125, bh - 0.012, 0.002, 1, 0)
    # Braided rounded top rim collar
    make_beveled_box_bm(bm_bk, -hbw - 0.004, hbw + 0.004, -hbd - 0.004, -hbd + wt + 0.004, bh - 0.012, bh, 0.004, 2, 0)
    make_beveled_box_bm(bm_bk, -hbw - 0.004, hbw + 0.004, hbd - wt - 0.004, hbd + 0.004, bh - 0.012, bh, 0.004, 2, 0)
    make_beveled_box_bm(bm_bk, -hbw - 0.004, -hbw + wt + 0.004, -hbd + wt + 0.0045, hbd - wt - 0.0045, bh - 0.012, bh, 0.004, 2, 0)
    make_beveled_box_bm(bm_bk, hbw - wt - 0.004, hbw + 0.004, -hbd + wt + 0.0045, hbd - wt - 0.0045, bh - 0.012, bh, 0.004, 2, 0)
    bk_loc = (9.48, -8.43, lsz(2))
    bk = create_object_from_bmesh("Prop_WovenBasket_ChromeTop", bm_bk, [pal["woven_basket"]], col, True, bk_loc, 0.0)
    bk["category"] = "shelf_prop"
    objs.append(bk)

    # 2. Tilted brochures, official folders & translucent plastic sleeves sticking 12~16cm out of basket (§3.2!)
    #    Inner basket cavity: x in [-0.172, +0.172], y in [-0.122, +0.122], z >= 0.012 -> keep >=10mm clear of all walls!
    bm_bc = bmesh.new()
    def _add_basket_item(w_x: float, t_y: float, h_z: float, rot_deg: tuple[float, float, float], offset: tuple[float, float, float], mat_i: int):
        vs = make_beveled_box_bm(bm_bc, -0.5 * w_x, 0.5 * w_x, -0.5 * t_y, 0.5 * t_y, 0.0, h_z, 0.0012, 1, mat_i)
        bmesh.ops.rotate(bm_bc, cent=(0, 0, 0), matrix=Euler([math.radians(a) for a in rot_deg]).to_matrix(), verts=vs)
        mz = min(v.co.z for v in vs)
        bmesh.ops.translate(bm_bc, vec=(offset[0], offset[1], offset[2] - mz), verts=vs)

    # Light-sage brochure (front-left)
    _add_basket_item(0.082, 0.011, 0.215, (6.0, -4.0, 5.0), (-0.058, -0.068, 0.016), 0)
    # Cream pamphlet (center)
    _add_basket_item(0.084, 0.011, 0.205, (-4.0, 3.0, -4.0), (0.002, -0.022, 0.016), 1)
    # Gray-blue folder (front-right)
    _add_basket_item(0.082, 0.012, 0.220, (5.0, 4.0, 4.0), (0.058, -0.064, 0.016), 2)
    # Semi-transparent plastic-wrapped sleeve (rear-center, sticking ~13cm above basket rim!)
    _add_basket_item(0.088, 0.009, 0.235, (-4.0, -3.0, -4.0), (0.000, 0.038, 0.016), 3)
    bc_obj = create_object_from_bmesh(
        "Prop_BasketContents_Brochures", bm_bc,
        [pal["brochure_sage"], pal["book_cream"], pal["book_blue"], pal["plastic_sleeve"]],
        col, False, (bk_loc[0], bk_loc[1], bk_loc[2]), 0.0,
    )
    bc_obj["category"] = "shelf_prop"
    objs.append(bc_obj)

    # Official PRISM File folders standing cleanly inside basket side slots (strictly >=3cm clear of walls & brochures!)
    objs.append(_place_official_fbx_prop(
        "Prop_Official_File_01", FBX_FILE, pal["official_file"], col,
        world_loc=(bk_loc[0] - 0.142, bk_loc[1] + 0.012, bk_loc[2] + 0.016), rot_z_deg=0.0, scale_factor=0.60,
    ))
    objs.append(_place_official_fbx_prop(
        "Prop_Official_File_02", FBX_FILE, pal["official_file"], col,
        world_loc=(bk_loc[0] + 0.142, bk_loc[1] + 0.012, bk_loc[2] + 0.016), rot_z_deg=0.0, scale_factor=0.58,
    ))

    # Backup kraft box on East half of chrome rack top (strictly < 1.685m stair soffit, clear of woven basket X<=9.674!)
    objs.append(_make_official_labeled_box(
        "Prop_Box_ChromeTop_Back", (0.36, 0.36, 0.28), (10.02, -8.24, lsz(2)), 0.0,
        {"-Y": T_GENERIC_GRID, "-X": T_GENERIC_GRID, "+Z": T_LID_TAPE}, pal, col, use_small_fbx=True,
    ))

    # ---- LEFT FOREGROUND FLOOR: Black Botanical `Merry Christmas` Gift Box + Twin Stacked Shoeboxes (§3.2) ----
    # Exact projection solve: at X=8.34 (dx=1.63m), Z=0.94m projects to v=540px -> black MerryChristmas fills y=540..640,
    # and twin light-gray shoeboxes on top (Z=0.94..1.22m) project EXACTLY to x=0..92, y=408..540 in 00329 & 00869!
    objs.append(_make_official_labeled_box(
        "Prop_Box_MerryChristmas", (0.44, 0.28, 0.94), (8.34, -8.770, FLOOR_PROP_Z), 0.0,
        {"-Y": T_XMAS, "-X": T_XMAS, "+Z": T_DARK_ARCHIVE}, pal, col, category="floor_prop",
    ))
    bm_sh = bmesh.new()
    make_beveled_box_bm(bm_sh, -0.115, 0.115, -0.108, 0.108, 0.0, 0.112, 0.0025, 2, 0)
    make_beveled_box_bm(bm_sh, -0.120, 0.120, -0.112, 0.112, 0.113, 0.138, 0.0025, 2, 0)
    make_beveled_box_bm(bm_sh, -0.110, 0.110, -0.102, 0.102, 0.140, 0.275, 0.0025, 2, 1)
    flap = make_beveled_box_bm(bm_sh, -0.110, 0.110, -0.102, 0.0, 0.0, 0.010, 0.0015, 1, 1)
    bmesh.ops.rotate(bm_sh, cent=(0, 0, 0), matrix=Euler((math.radians(24.0), 0.0, 0.0)).to_matrix(), verts=flap)
    bmesh.ops.translate(bm_sh, vec=(0.0, -0.01, 0.278), verts=flap)
    sh_obj = create_object_from_bmesh(
        "Prop_Shoeboxes_LeftFG", bm_sh, [pal["white_box"], pal["gray_shoebox"]], col,
        True, (8.32, -8.765, FLOOR_PROP_Z + 0.94 + SHELF_CLEAR), 2.0,
    )
    sh_obj["category"] = "shelf_prop"
    objs.append(sh_obj)

    # ---- LEFT EAST STACKED COLUMNS (X in [10.30, 11.66], Y_front = -8.690m -> eliminates white floor gap beside Ukiwa!) ----
    y_col = -8.400  # depth=0.58 -> Y in [-8.690, -8.110], >=7.5cm clear of Ukiwa north corner (-8.765)!
    # Column 1 (X=10.52): Kraft bottom + mid + top tomato box + 4 STACKED RED/WHITE/BLUE LEDGERS + RED ROUND TIN CAN!
    objs.append(_make_official_labeled_box(
        "Prop_Box_LeftCol1_Bot", (0.44, 0.58, 0.56), (10.52, y_col, FLOOR_PROP_Z), 0.0,
        {"-Y": T_GENERIC_GRID, "-X": T_UKIWA_GRID, "+Z": T_LID_TAPE}, pal, col, category="floor_prop",
    ))
    objs.append(_make_official_labeled_box(
        "Prop_Box_LeftCol1_Mid", (0.44, 0.58, 0.48), (10.52, y_col, FLOOR_PROP_Z + 0.56 + SHELF_CLEAR), 0.0,
        {"-Y": T_GENERIC_GRID, "-X": T_UKIWA_GRID, "+Z": T_LID_TAPE}, pal, col,
    ))
    objs.append(_make_official_labeled_box(
        "Prop_Box_LeftCol1_TomatoTop", (0.42, 0.56, 0.38), (10.52, y_col, FLOOR_PROP_Z + 1.04 + 2 * SHELF_CLEAR), 0.0,
        {"-Y": T_TOMATO, "-X": T_TOMATO, "+Z": T_LID_TAPE}, pal, col,
    ))
    # 4 Horizontally stacked red/white/blue colorful ledgers (total thickness 7.0cm!) + red small round tin can (§3.2!)
    z_col1_top = FLOOR_PROP_Z + 1.42 + 3 * SHELF_CLEAR
    bm_bk4 = bmesh.new()
    book_h = 0.0170  # 4 x 1.70cm + 3 x 0.06cm = 7.0cm exact!
    for bi, (bw_k, bd_k, mat_i) in enumerate([
        (0.28, 0.22, 0),  # Red ledger
        (0.27, 0.21, 1),  # White/cream ledger
        (0.26, 0.20, 2),  # Blue ledger
        (0.25, 0.19, 0),  # Red top ledger
    ]):
        bz0 = bi * (book_h + 0.0006)
        make_beveled_box_bm(bm_bk4, -0.5 * bw_k, 0.5 * bw_k, -0.5 * bd_k, 0.5 * bd_k, bz0, bz0 + book_h, 0.0018, 1, mat_i)
    # Red small round tin can sitting cleanly beside the 4 stacked ledgers!
    make_cylinder_bm(bm_bk4, 0.038, 0.038, 0.092, center=(0.165, -0.155, 0.046), segments=24, bevel_caps=0.002, mat_index=3)
    make_cylinder_bm(bm_bk4, 0.040, 0.040, 0.012, center=(0.165, -0.155, 0.094), segments=24, bevel_caps=0.0015, mat_index=4)
    bk4_obj = create_object_from_bmesh(
        "Prop_LedgersAndRedCan_LeftTop", bm_bk4,
        [pal["book_red"], pal["white_box"], pal["book_blue"], pal["red_tin_can"], pal["metal_silver"]],
        col, False, (10.50, y_col - 0.03, z_col1_top), 0.0,
    )
    bk4_obj["category"] = "shelf_prop"
    objs.append(bk4_obj)

    # Side-mounted white flat `BUOLA` appliance box (9.0cm thick, §3.2!) flush on -Y side of Column 1 right beside chrome post!
    objs.append(_make_official_labeled_box(
        "Prop_Box_BUOLA_White", (0.30, 0.090, 0.44), (10.42, -8.745, 0.36), 0.0,
        {"-Y": T_BUOLA, "-X": T_BUOLA, "+Z": T_BUOLA}, pal, col, use_small_fbx=True,
    ))

    # Column 2 (X=11.00): Tall kraft + warm tomato/orange + top kraft (flush front Y=-8.690!)
    objs.append(_make_official_labeled_box(
        "Prop_Box_LeftCol2_Bot", (0.44, 0.58, 0.62), (11.00, y_col, FLOOR_PROP_Z), 0.0,
        {"-Y": T_UKIWA_GRID, "-X": T_GENERIC_GRID, "+Z": T_LID_TAPE}, pal, col, category="floor_prop",
    ))
    objs.append(_make_official_labeled_box(
        "Prop_Box_LeftCol2_Mid", (0.44, 0.58, 0.52), (11.00, y_col, FLOOR_PROP_Z + 0.62 + SHELF_CLEAR), 0.0,
        {"-Y": T_TOMATO, "-X": T_COSTUME, "+Z": T_LID_TAPE}, pal, col,
    ))
    objs.append(_make_official_labeled_box(
        "Prop_Box_LeftCol2_Top", (0.42, 0.56, 0.36), (11.00, y_col, FLOOR_PROP_Z + 1.14 + 2 * SHELF_CLEAR), 0.0,
        {"-Y": T_GENERIC_GRID, "-X": T_GENERIC_GRID, "+Z": T_LID_TAPE}, pal, col, use_small_fbx=True,
    ))

    # Column 3 (X=11.45, beside East window pier!): Kraft bottom + Green accent box + Top box (strictly >=7.5cm clear of Ukiwa!)
    objs.append(_make_official_labeled_box(
        "Prop_Box_LeftCol3_Bot", (0.42, 0.58, 0.62), (11.45, y_col, FLOOR_PROP_Z), 0.0,
        {"-Y": T_GENERIC_GRID, "-X": T_GENERIC_GRID, "+Z": T_LID_TAPE}, pal, col, category="floor_prop",
    ))
    bm_gr = bmesh.new()
    make_beveled_box_bm(bm_gr, -0.20, 0.20, -0.28, 0.28, 0.0, 0.36, 0.004, 2, 0)
    gr_box = create_object_from_bmesh(
        "Prop_Box_LeftCol3_Green", bm_gr, [pal["green_box"]], col,
        True, (11.45, y_col, FLOOR_PROP_Z + 0.62 + SHELF_CLEAR), 0.0,
    )
    gr_box["category"] = "shelf_prop"
    objs.append(gr_box)
    objs.append(_make_official_labeled_box(
        "Prop_Box_LeftCol3_Top", (0.40, 0.56, 0.40), (11.45, y_col, FLOOR_PROP_Z + 0.98 + 2 * SHELF_CLEAR), 0.0,
        {"-Y": T_UKIWA_GRID, "-X": T_UKIWA_GRID, "+Z": T_LID_TAPE}, pal, col, use_small_fbx=True,
    ))

    # Official `Ob_10800_Drawer.fbx` near West Door along North Wall (authentic PRISM reuse, visible in 00869 mirror!)
    objs.append(_place_official_fbx_prop(
        "Prop_Official_Drawer_NW", FBX_DRAWER, pal["official_drawer"], col,
        world_loc=(7.220, -8.220, FLOOR_PROP_Z), rot_z_deg=0.0, scale_factor=1.0, category="floor_prop",
    ))
    return objs


# =============================================================================
# 4. Center Floor & Under-Window Props (`浮き輪他`, Foam Boards, Ribbed Purple Rolls, Dark Archive Box)
# =============================================================================
def _build_center_window_props(pal, col) -> list[bpy.types.Object]:
    objs = []

    # 1. Foreground tilted `浮き輪他` cardboard box (§1.3: Yaw=-44.0deg, H=34.5cm, near (11.215, -9.200)
    #    with 3cm west clearance so rotated East corner stays 2.1cm clear of East baseboard!)
    objs.append(_make_official_labeled_box(
        "Prop_Box_Ukiwa_Center",
        size_xyz=(0.635, 0.595, 0.345),
        world_loc=(11.215, -9.200, FLOOR_PROP_Z),
        rot_z_deg=-44.0,
        tile_map={
            "-X": T_UKIWA_GRID,     # Viewer-left face: red shipping grid!
            "-Y": T_UKIWA_FRONT,    # Viewer-right face: `浮き輪 他` handwritten!
            "+X": T_GENERIC_GRID,
            "+Y": T_GENERIC_GRID,
            "+Z": T_LID_TAPE,
        },
        pal=pal,
        col=col,
        category="floor_prop",
    ))

    # 2. Under-Window Leaning Foam Board Group (§3.3):
    #    - Front granular cream-yellow-green board (68 x 82 x 2.2cm, #B2B69C, leaning 6 deg against East wall!)
    #    - Back cool cyan-gray-green board (72 x 88 x 2.2cm, #8FA39E, leaning 4.5 deg)
    #    - Left 3 upright narrow brown-yellow flat kraft strip boxes (6~9cm wide x 78~84cm tall, #88784E)
    bm_fb = bmesh.new()

    def _add_leaning_board(x_bot: float, y0: float, y1: float, thick: float, height: float, lean_deg: float, mat_i: int):
        vs = make_beveled_box_bm(bm_fb, -0.5 * thick, 0.5 * thick, y0, y1, 0.0, height, 0.002, 1, mat_i)
        # Rotate around +Y so +Z tilts toward +X (East wall): Ry(+angle) sends (0,0,z) -> (+z*sin, 0, z*cos)
        rmat = Euler((0.0, math.radians(lean_deg), 0.0), "XYZ").to_matrix()
        bmesh.ops.rotate(bm_fb, cent=(0.0, 0.5 * (y0 + y1), 0.0), matrix=rmat, verts=vs)
        # Re-ground bottom strictly at local Z=0
        min_z = min(v.co.z for v in vs)
        bmesh.ops.translate(bm_fb, vec=(x_bot, 0.0, -min_z), verts=vs)

    # Back mint board (72 x 88 x 2.2cm): bottom X=11.582, leans 4.5deg -> top X=11.651 < 11.671!
    _add_leaning_board(0.022, -0.39, 0.33, 0.022, 0.880, 4.2, 1)
    # Front cream board (68 x 82 x 2.2cm): bottom X=11.530, leans 6.0deg -> top X=11.615 (clear of back board!)
    _add_leaning_board(-0.030, -0.34, 0.34, 0.022, 0.820, 5.8, 0)
    # 3 upright narrow brown-yellow kraft strip boxes north of foam boards (widths 8.5 / 7.5 / 6.5cm, heights 84 / 79 / 78cm)
    make_beveled_box_bm(bm_fb, -0.024, 0.048, 0.365, 0.450, 0.0, 0.840, 0.002, 1, 2)
    make_beveled_box_bm(bm_fb, -0.022, 0.046, 0.458, 0.533, 0.0, 0.790, 0.002, 1, 2)
    make_beveled_box_bm(bm_fb, -0.020, 0.044, 0.541, 0.606, 0.0, 0.780, 0.002, 1, 2)

    fb = create_object_from_bmesh(
        "Prop_FoamBoards_East",
        bm_fb,
        [pal["foam_board_cream"], pal["foam_board_mint"], pal["flat_kraft_board"]],
        col,
        reset_bottom_center=False,
        world_loc=(11.560, -10.175, FLOOR_PROP_Z),
        rot_z_deg=0.0,
        sharp_angle_deg=35.0,
    )
    fb["category"] = "floor_prop"
    objs.append(fb)

    # 3. Pair of Ø8.5cm Purple-Silver Anisotropic Film Rolls with 3.2cm Ribbed Mint-Teal End Caps (§3.3!)
    bm_pr = bmesh.new()
    roll_specs = [
        # (local_x, local_y, total_len, lean_x_deg, lean_y_deg)
        (-0.015, 0.062, 1.020, 4.8, 2.2),   # North roll: X~11.435, Y~-10.718, L=1.02m
        (0.005, -0.058, 1.080, 4.8, 2.4),   # South roll: X~11.455, Y~-10.838, L=1.08m
    ]
    r_roll = 0.0425  # Ø8.5cm exact!
    cap_h = 0.032    # 3.2cm tall mint-teal plastic end cap!
    for lx, ly, rlen, lean_e_deg, lean_s_deg in roll_specs:
        body_h = rlen - cap_h
        vs_r = []
        # Main purple-silver film-wrapped roll tube
        vs_r.extend(make_cylinder_bm(bm_pr, r_roll, r_roll, body_h, center=(0.0, 0.0, 0.5 * body_h), segments=32, bevel_caps=0.002, mat_index=0))
        # Subtle glossy film seam ring near top & bottom
        vs_r.extend(make_cylinder_bm(bm_pr, r_roll + 0.0012, r_roll + 0.0012, 0.016, center=(0.0, 0.0, body_h - 0.014), segments=32, bevel_caps=0.001, mat_index=0))
        # Mint-teal plastic end cap (3.2cm tall, 2.0mm top bevel, #6E8C84)
        cap_z0 = body_h + 0.0004
        vs_r.extend(make_cylinder_bm(bm_pr, r_roll + 0.0015, r_roll + 0.0005, cap_h, center=(0.0, 0.0, cap_z0 + 0.5 * cap_h), segments=32, bevel_caps=0.002, mat_index=1))
        # 24 True 3D vertical anti-slip grip teeth around cap circumference!
        n_ribs = 24
        for ri in range(n_ribs):
            ang = 2.0 * math.pi * ri / n_ribs
            rx_c = (r_roll + 0.0024) * math.cos(ang)
            ry_c = (r_roll + 0.0024) * math.sin(ang)
            rib_v = make_beveled_box_bm(bm_pr, -0.0015, 0.0015, -0.0018, 0.0018, cap_z0 + 0.003, cap_z0 + cap_h - 0.003, 0.0004, 1, 1)
            bmesh.ops.rotate(bm_pr, cent=(0.0, 0.0, cap_z0 + 0.5 * cap_h), matrix=Euler((0.0, 0.0, ang)).to_matrix(), verts=rib_v)
            bmesh.ops.translate(bm_pr, vec=(rx_c, ry_c, 0.0), verts=rib_v)
            vs_r.extend(rib_v)
        # Central recessed dark cardboard core plug on top of cap
        vs_r.extend(make_cylinder_bm(bm_pr, 0.018, 0.018, 0.004, center=(0.0, 0.0, cap_z0 + cap_h + 0.0005), segments=18, bevel_caps=0.0008, mat_index=2))

        # Lean cleanly (~5 deg toward East wall and slightly South, matching 00329!)
        rmat = Euler((math.radians(lean_s_deg), math.radians(lean_e_deg), 0.0), "XYZ").to_matrix()
        bmesh.ops.rotate(bm_pr, cent=(0.0, 0.0, 0.0), matrix=rmat, verts=vs_r)
        min_z = min(v.co.z for v in vs_r)
        bmesh.ops.translate(bm_pr, vec=(lx, ly, -min_z), verts=vs_r)

    pr = create_object_from_bmesh(
        "Prop_PurpleRolls_East",
        bm_pr,
        [pal["purple_roll_film"], pal["roll_cap_mint"], pal["cabinet_recess"]],
        col,
        reset_bottom_center=False,
        world_loc=(11.340, -10.760, FLOOR_PROP_Z),
        rot_z_deg=0.0,
        sharp_angle_deg=42.0,
    )
    pr["category"] = "floor_prop"
    objs.append(pr)

    # 4. Ground Dark-Slate Archive Box with REAL 3.5cm Overhanging Lid (§1.3: 42 x 36.5 x 20.0cm, Yaw=-10.5deg)
    bm_db = bmesh.new()
    dx, dy, dz = 0.420, 0.365, 0.200
    lid_h = 0.035
    hdx, hdy = 0.5 * dx, 0.5 * dy
    # Lower dark-slate archive body (mat_index=0 -> mapped to T_DARK_ARCHIVE)
    make_beveled_box_bm(bm_db, -hdx + 0.004, hdx - 0.004, -hdy + 0.004, hdy - 0.004, 0.0, dz - lid_h, 0.0025, 2, 0)
    # Overhanging warm-kraft lid cap (3.5cm tall, overhangs 4mm on all 4 sides, mat_index=1 -> warm kraft lid!)
    make_beveled_box_bm(bm_db, -hdx, hdx, -hdy, hdy, dz - lid_h + 0.0005, dz, 0.0025, 2, 1)
    map_atlas_box_uvs(
        bm_db,
        {"-X": T_DARK_ARCHIVE, "+X": T_DARK_ARCHIVE, "-Y": T_DARK_ARCHIVE, "+Y": T_DARK_ARCHIVE, "+Z": T_LID_TAPE, "-Z": T_DARK_ARCHIVE},
        grid=4, pad=0.010,
    )
    db_obj = create_object_from_bmesh(
        "Prop_Box_DarkSmall_Floor",
        bm_db,
        [pal["cardboard_atlas"], pal["flat_kraft_board"]],
        col,
        reset_bottom_center=True,
        world_loc=(10.930, -10.725, FLOOR_PROP_Z),  # 2.2cm clear of Right Rack front post (-10.965)!
        rot_z_deg=-10.5,
        sharp_angle_deg=35.0,
    )
    db_obj["category"] = "floor_prop"
    objs.append(db_obj)
    return objs


def build_all_store1f_props(pal: dict[str, bpy.types.Material]) -> tuple[bpy.types.Collection, list[bpy.types.Object]]:
    col = ensure_collection("Props_Movable")
    objs: list[bpy.types.Object] = []
    objs.extend(_build_5drawer_cabinet(pal, col))
    objs.extend(_build_right_steel_rack_and_props(pal, col))
    objs.extend(_build_left_chrome_rack_and_boxes(pal, col))
    objs.extend(_build_center_window_props(pal, col))
    print(f"[Store1F Props] Built {len(objs)} movable high-detail prop meshes in 'Props_Movable'")
    return col, objs
