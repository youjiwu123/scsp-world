"""Imports official `D:\\prism_game` (`05_meshes`) FBX props with authentic original diffuse textures (Gate 2.5).

All 8 official PRISM props preserve their native FBX UV0 and bind their original `.png` diffuse textures
(copied read-only to `D:\\283_World\\blender\\textures\\meet_2f\\official\\`):
- `Prop_TvStand_283` (`Ob_10310_TvStand.fbx`, upper pole + screen lowered `-0.36m` to match `f_060`!) +
  `Screen_283_VideoPlayer` (`T_Meet2F_Screen283_2K.png`, `Z in [0.74, 1.59]m`) in SE corner `(11.115, -3.990)` @ -24°.
- `Prop_WhiteBoard_Anime` (`Ob_10351_WhiteBoardAnime.fbx`, default clean matte dry-erase white `T_Meet2F_WhiteBoard_Clean_2K.png`,
  with original W.I.N.G. graffiti preserved as slot 1 `Mat_WhiteBoard_WingGraffiti` for in-game switching!).
- `Prop_Tripod_DVCam` (`Ob_10300_Handycam.fbx` + official `ob_10300_handycam.png` tripod/pan-head/DV camcorder!).
- `Prop_Kagamimochi` (`Ob_31730_Kagamimochi.fbx` with alpha pine needles!) + `Prop_TabletPC_Stream` (`Ob_10370_TabletPC.fbx`) on Stream Desk.
- `Prop_NotePC_Conf` (sleek closed brushed-silver aluminum laptop matching `00623.jpg` row 4 left!),
  `Prop_TabletPC_Conf` (sleek flat 9mm digital tablet), `Prop_Binder_Conf`, `Prop_File_Conf` on Conference Island Table.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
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
from .props_custom import FLOOR_Z, STREAM_DESK_CENTER, STREAM_DESK_YAW_DEG, TABLE_PROP_Z

MEASURED_JSON = Path(r"D:\283_World\docs\official_props_measured.json")
HANDYCAM_FBX = r"D:\prism_game\01_3D_Models\05_meshes\jdmpvvq\ob_10300_handycam\Ob_10300_Handycam.fbx"
TV_DROP_Z = 0.215  # Exact -0.215m drop aligning TV screen Z to [0.884, 1.733]m (just above 0.85m radiator, below 1.05m Win3 sill!)


def _load_measured_lookup() -> dict[str, dict]:
    with MEASURED_JSON.open("r", encoding="utf-8") as f:
        data = json.load(f)
    return {entry["prop_id"]: entry for entry in data["props"]}


def _desk_local_to_world(lx: float, ly: float) -> tuple[float, float]:
    rad = math.radians(STREAM_DESK_YAW_DEG)
    ca, sa = math.cos(rad), math.sin(rad)
    wx = STREAM_DESK_CENTER[0] + lx * ca - ly * sa
    wy = STREAM_DESK_CENTER[1] + lx * sa + ly * ca
    return (wx, wy)


def _import_official_fbx_to_bmesh(
    fbx_path: str,
    metric_scale: float = 100.0,
    pre_rot_euler: tuple[float, float, float] | None = None,
    submesh_mat_mapper=None,
) -> bmesh.types.BMesh:
    before_objs = set(bpy.data.objects)
    before_meshes = set(bpy.data.meshes)
    before_mats = set(bpy.data.materials)
    before_arms = set(bpy.data.armatures)

    bpy.ops.import_scene.fbx(filepath=fbx_path)
    imported_objs = [o for o in bpy.data.objects if o not in before_objs]
    mesh_objs = [o for o in imported_objs if o.type == "MESH"]

    combined_bm = bmesh.new()
    uv_combined = combined_bm.loops.layers.uv.new("UVMap")

    scale_mat = Matrix.Scale(metric_scale, 4)
    rot_mat = Euler(pre_rot_euler, "XYZ").to_matrix().to_4x4() if pre_rot_euler is not None else Matrix.Identity(4)

    for sub_idx, m_obj in enumerate(mesh_objs):
        mw = rot_mat @ scale_mat @ m_obj.matrix_world
        src_mesh = m_obj.data
        src_uv = src_mesh.uv_layers.active.data if src_mesh.uv_layers.active else None

        vert_map: dict[int, bmesh.types.BMVert] = {}
        for vi, v in enumerate(src_mesh.vertices):
            vert_map[vi] = combined_bm.verts.new(mw @ v.co)

        target_mat_idx = submesh_mat_mapper(m_obj.name, sub_idx) if submesh_mat_mapper else 0

        for poly in src_mesh.polygons:
            p_verts = [vert_map[vi] for vi in poly.vertices]
            try:
                f = combined_bm.faces.new(p_verts)
            except ValueError:
                continue
            f.material_index = target_mat_idx
            f.smooth = True
            if src_uv is not None:
                for loop_dst, li_src in zip(f.loops, poly.loop_indices):
                    uv = src_uv[li_src].uv
                    loop_dst[uv_combined].uv = (uv.x, uv.y)

    for o in imported_objs:
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes):
        if m not in before_meshes:
            bpy.data.meshes.remove(m)
    for arm in list(bpy.data.armatures):
        if arm not in before_arms:
            bpy.data.armatures.remove(arm)
    for mat in list(bpy.data.materials):
        if mat not in before_mats:
            bpy.data.materials.remove(mat)

    return combined_bm


def _finalize_official_prop(
    name: str,
    bm: bmesh.types.BMesh,
    materials: list[bpy.types.Material],
    col: bpy.types.Collection,
    world_loc: tuple[float, float, float],
    rot_z_deg: float = 0.0,
) -> tuple[bpy.types.Object, tuple[float, float, float]]:
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    min_z = min(zs)
    bmesh.ops.translate(bm, vec=(-cx, -cy, -min_z), verts=bm.verts[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for mat in materials:
        mesh.materials.append(mat)
    apply_clean_normals_and_uvs(mesh, sharp_angle_deg=40.0, ensure_uvs=True)

    obj = bpy.data.objects.new(name, mesh)
    link_exclusively(obj, col)
    obj.location = Vector(world_loc)
    obj.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    return obj, (cx, cy, min_z)


def _create_screen_283_videoplayer(
    tv_obj: bpy.types.Object,
    shift_xyz: tuple[float, float, float],
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    drop_z: float = TV_DROP_Z,
) -> bpy.types.Object:
    """Create lowered front-facing TV display quad mapped to `T_Meet2F_Screen283_2K.png` (`Z in [0.74, 1.59]m`)."""
    cx, cy, min_z = shift_xyz
    x_scr = (-0.0386 - cx) - 0.0018
    y_right = (-0.6666 - cy) + 0.0050
    y_left = (0.6523 - cy) - 0.0050
    z_bot = (1.0946 - min_z) + 0.0050 - drop_z
    z_top = (1.9532 - min_z) - 0.0050 - drop_z

    bm = bmesh.new()
    uv0 = bm.loops.layers.uv.new("UVMap")
    uv1 = bm.loops.layers.uv.new("LightmapUV")

    v0 = bm.verts.new((x_scr, y_left, z_bot))
    v1 = bm.verts.new((x_scr, y_right, z_bot))
    v2 = bm.verts.new((x_scr, y_right, z_top))
    v3 = bm.verts.new((x_scr, y_left, z_top))
    f = bm.faces.new((v0, v1, v2, v3))
    f.smooth = False

    for loop, uvc in zip(f.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv0].uv = uvc
        loop[uv1].uv = uvc

    mesh = bpy.data.meshes.new("Screen_283_VideoPlayer")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(pal["screen_283"])
    mesh.uv_layers[0].name = "UVMap"
    mesh.uv_layers.active_index = 0
    mesh.uv_layers[0].active_render = True
    mesh.uv_layers[1].name = "LightmapUV"

    scr_obj = bpy.data.objects.new("Screen_283_VideoPlayer", mesh)
    link_exclusively(scr_obj, col)
    scr_obj.parent = tv_obj
    scr_obj.matrix_parent_inverse = Matrix.Identity(4)
    scr_obj.location = (0.0, 0.0, 0.0)
    scr_obj.rotation_euler = (0.0, 0.0, 0.0)
    return scr_obj


def _build_sleek_closed_silver_laptop(
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    world_loc: tuple[float, float, float],
    rot_z_deg: float,
) -> bpy.types.Object:
    """Build ultra-thin brushed-silver closed aluminum laptop (`Prop_NotePC_Conf`) matching `00623.jpg` row 4 left!"""
    bm = bmesh.new()
    w, d = 0.318, 0.218
    hw, hd = 0.5 * w, 0.5 * d
    # 4 tiny dark rubber feet (`Z in [0.0, 0.0018]`)
    for fx in (-hw + 0.024, hw - 0.024):
        for fy in (-hd + 0.024, hd - 0.024):
            make_cylinder_bm(bm, 0.0065, 0.0065, 0.0018, center=(fx, fy, 0.0009), segments=12, bevel_caps=0.0003, mat_index=1)
    # Lower aluminum base deck (`Z in [0.0018, 0.0095]`, mat 0 = metal_silver)
    make_beveled_box_bm(bm, -hw, hw, -hd, hd, 0.0018, 0.0095, bevel_width=0.0022, bevel_segments=2, mat_index=0)
    # Crisp dark hairline display gasket seam & rear hinge bar (`Z in [0.0092, 0.0108]`, mat 1 = dark_metal)
    make_beveled_box_bm(bm, -hw + 0.003, hw - 0.003, -hd + 0.003, hd - 0.003, 0.0092, 0.0108, bevel_width=0.0004, bevel_segments=1, mat_index=1)
    make_beveled_box_bm(bm, -hw + 0.032, hw - 0.032, hd - 0.010, hd - 0.001, 0.0060, 0.0125, bevel_width=0.0010, bevel_segments=1, mat_index=1)
    # Ultra-slim brushed silver top lid (`Z in [0.0105, 0.0155]`, mat 0 = metal_silver)
    make_beveled_box_bm(bm, -hw, hw, -hd, hd, 0.0105, 0.0155, bevel_width=0.0018, bevel_segments=2, mat_index=0)
    # Subtle glossy emblem disc on lid center (mat 2 = official_notepc)
    make_cylinder_bm(bm, 0.012, 0.012, 0.0006, center=(0.0, 0.0, 0.0157), segments=20, bevel_caps=0.0001, mat_index=2)
    # Tiny front thumb-open notch indent on -Y edge
    make_beveled_box_bm(bm, -0.024, 0.024, -hd - 0.0004, -hd + 0.003, 0.0085, 0.0112, bevel_width=0.0004, bevel_segments=1, mat_index=1)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return create_object_from_bmesh(
        "Prop_NotePC_Conf",
        bm,
        [pal["metal_silver"], pal["dark_metal"], pal["official_notepc"]],
        col,
        reset_bottom_center=True,
        world_loc=world_loc,
        rot_z_deg=rot_z_deg,
    )


def _build_flat_digital_tablet(
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    world_loc: tuple[float, float, float],
    rot_z_deg: float,
) -> bpy.types.Object:
    """Build sleek 8.5mm-thin flat pen-tablet/folio (`Prop_TabletPC_Conf`) lying cleanly flat on Conference Table."""
    bm = bmesh.new()
    uv0 = bm.loops.layers.uv.new("UVMap")
    uv1 = bm.loops.layers.uv.new("LightmapUV")
    hw, hd = 0.132, 0.095
    # Aluminum tablet body (`Z in [0.0, 0.0082]`, mat 0 = dark_metal)
    make_beveled_box_bm(bm, -hw, hw, -hd, hd, 0.0, 0.0082, bevel_width=0.0018, bevel_segments=2, mat_index=0)
    # Flush glossy glass display surface on top (`Z = 0.0084`, mat 1 = official_tabletpc)
    v0 = bm.verts.new((-hw + 0.010, -hd + 0.010, 0.0084))
    v1 = bm.verts.new((hw - 0.010, -hd + 0.010, 0.0084))
    v2 = bm.verts.new((hw - 0.010, hd - 0.010, 0.0084))
    v3 = bm.verts.new((-hw + 0.010, hd - 0.010, 0.0084))
    fs = bm.faces.new((v0, v1, v2, v3))
    fs.material_index = 1
    fs.smooth = False
    for lp, uvc in zip(fs.loops, [(0.05, 0.05), (0.95, 0.05), (0.95, 0.95), (0.05, 0.95)]):
        lp[uv0].uv = uvc
        lp[uv1].uv = uvc
    for f in bm.faces:
        if f is fs:
            continue
        for lp in f.loops:
            lp[uv0].uv = (lp.vert.co.x * 2.0, lp.vert.co.y * 2.0)
            lp[uv1].uv = lp[uv0].uv

    bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f is not fs])
    return create_object_from_bmesh(
        "Prop_TabletPC_Conf",
        bm,
        [pal["dark_metal"], pal["official_tabletpc"]],
        col,
        reset_bottom_center=True,
        world_loc=world_loc,
        rot_z_deg=rot_z_deg,
    )


def build_all_official_props(
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> dict[str, tuple[float, float, float]]:
    lookup = _load_measured_lookup()
    extra_anchors: dict[str, tuple[float, float, float]] = {}

    # 1. Ob_10310_TvStand.fbx (`ob_10310_tvstand.png`) — 100% ORTHOGONAL (`rot_z = 0.0°`, facing straight -X West!)
    tv_bm = _import_official_fbx_to_bmesh(lookup["ob_10310_tvstand"]["fbx_path"])
    for v in tv_bm.verts:
        if v.co.z > 0.25:
            v.co.z -= TV_DROP_Z
    tv_obj, tv_shift = _finalize_official_prop(
        "Prop_TvStand_283",
        tv_bm,
        [pal["official_tvstand"]],
        col,
        world_loc=(11.202, -3.520, FLOOR_Z),
        rot_z_deg=0.0,
    )
    _create_screen_283_videoplayer(tv_obj, tv_shift, pal, col, drop_z=TV_DROP_Z)

    # 2. Ob_10351_WhiteBoardAnime.fbx -> 100% ORTHOGONAL (`rot_z = 0.0°`) parallel to Blue Partition!
    wb_bm = _import_official_fbx_to_bmesh(lookup["ob_10351_whiteboardanime"]["fbx_path"])
    _finalize_official_prop(
        "Prop_WhiteBoard_Anime",
        wb_bm,
        [pal["official_whiteboard"], pal["whiteboard_wing_graffiti"]],
        col,
        world_loc=(9.960, -1.990, FLOOR_Z),
        rot_z_deg=0.0,
    )
    extra_anchors["ANC_2FMeet_Whiteboard"] = (9.960, -2.420, 90.0)

    # 3. Official `Ob_10300_Handycam.fbx` (1900-poly official tripod + silver/dark pan head + handheld DV camcorder!)
    hc_bm = _import_official_fbx_to_bmesh(HANDYCAM_FBX)
    cam_loc = (9.180, -2.560, FLOOR_Z)
    aim_dx = 10.660 - cam_loc[0]
    aim_dy = -2.760 - cam_loc[1]
    aim_yaw_deg = math.degrees(math.atan2(aim_dy, aim_dx))
    _finalize_official_prop(
        "Prop_Tripod_DVCam",
        hc_bm,
        [pal["official_handycam"]],
        col,
        world_loc=cam_loc,
        rot_z_deg=aim_yaw_deg,
    )
    extra_anchors["ANC_2FMeet_StreamCam"] = (cam_loc[0], cam_loc[1], aim_yaw_deg)

    # 4. Ob_31730_Kagamimochi.fbx — 100% ORTHOGONAL (`rot_z = -90.0°`, facing straight -X West!) on South half of Stream Desk
    km_bm = _import_official_fbx_to_bmesh(lookup["ob_31730_kagamimochi"]["fbx_path"])
    km_wx, km_wy = _desk_local_to_world(-0.010, -0.280)
    _finalize_official_prop(
        "Prop_Kagamimochi",
        km_bm,
        [pal["official_kagamimochi"]],
        col,
        world_loc=(km_wx, km_wy, TABLE_PROP_Z),
        rot_z_deg=-90.0,
    )

    # 5. Ob_10370_TabletPC.fbx — 100% ORTHOGONAL (`rot_z = +90.0°`, facing straight +X East toward Stream Chair!)
    tab_s_bm = _import_official_fbx_to_bmesh(lookup["ob_10370_tabletpc"]["fbx_path"])
    ts_wx, ts_wy = _desk_local_to_world(0.020, 0.300)
    _finalize_official_prop(
        "Prop_TabletPC_Stream",
        tab_s_bm,
        [pal["official_tabletpc"]],
        col,
        world_loc=(ts_wx, ts_wy, TABLE_PROP_Z),
        rot_z_deg=90.0,
    )

    # 6. Conference Island Table (`X in [7.250, 10.750], Y in [-0.120, +1.880]`):
    #    - Sleek closed brushed-silver aluminum laptop on South-front (`00623.jpg` row 4 left!)
    _build_sleek_closed_silver_laptop(pal, col, world_loc=(8.280, 0.340, TABLE_PROP_Z), rot_z_deg=-1.5)

    #    - Sleek 8.5mm-thin flat digital tablet on North-far (strictly clear of flush grommet box at X in [8.48, 8.90]!)
    _build_flat_digital_tablet(pal, col, world_loc=(9.580, 1.400, TABLE_PROP_Z), rot_z_deg=2.0)

    #    - Official slim binder (`6.8mm` thick) & document folder neatly positioned on East end of table
    b1_bm = _import_official_fbx_to_bmesh(lookup["ob_30660_binder"]["fbx_path"])
    _finalize_official_prop(
        "Prop_Binder_Conf",
        b1_bm,
        [pal["official_binder"]],
        col,
        world_loc=(10.040, 1.400, TABLE_PROP_Z),
        rot_z_deg=178.0,
    )

    fl_bm = _import_official_fbx_to_bmesh(
        lookup["ob_10612_file"]["fbx_path"],
        pre_rot_euler=(0.0, 0.5 * math.pi, 0.0),
    )
    zs_fl = [v.co.z for v in fl_bm.verts]
    fl_z0 = min(zs_fl)
    for v in fl_bm.verts:
        v.co.z = fl_z0 + (v.co.z - fl_z0) * 0.22
    _finalize_official_prop(
        "Prop_File_Conf",
        fl_bm,
        [pal["official_file"]],
        col,
        world_loc=(10.240, 0.360, TABLE_PROP_Z),
        rot_z_deg=3.0,
    )

    return extra_anchors
