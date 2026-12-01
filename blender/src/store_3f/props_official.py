"""Official `D:\\prism_game` FBX Prop Importer for 3F Main Warehouse (`store_3f` · Surgical Overhaul per `qa_store3f.md`).

Imports authentic PRISM FBX meshes (preserving native UV0 and binding calibrated textures):
- `ob_10530_cardboardbox01`: Center foreground dark-band cardboard box, center mid-back box,
  and 3-stacked cardboard boxes near South curtain (aligned to narrowed `X in [7.320, 11.680]m`!).
- `ob_10531_cardboardbox02`: Chrome Rack Shelf 2 (`Z = 0.968m`) corrugated brown box.
- `ob_30761_cannedcoffee`:
  - 3 REAL 350ml cobalt-blue cans (`Ø6.6cm x H=12.2cm`, scaled `(1.662, 1.662, 1.470)`) on Low Work Table
    in exact `1+2` triangular cluster (`qa_store3f.md` §3.③, Red Line 5: `28~31 px` tall!)
  - 1 blue + 1 green 350ml can on Chrome Rack Shelf 2 front edge (`Z = 0.968m`)!
- `ob_32160_bearst01` & `ob_32161_bearst02`: Striped plush bear + companion plush bear atop relocated West White Cubby Shelf (`Z = 1.422m`).
- `ob_31990_cloth`: Folded official studio cloth tucked neatly inside relocated West White Cubby Shelf (`Z = 0.484m`).
"""

from __future__ import annotations

import math
import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

from .mesh_utils import apply_clean_normals_and_uvs, link_exclusively
from .room_shell import X_W

FLOOR_Z = 0.0012
TABLE_TOP_Z = 0.6785  # +1.5mm cleanly above 0.6770m Low Work Table top -> 0 BVH overlap!

FBX_PATHS = {
    "cardboard01": r"D:\prism_game\01_3D_Models\05_meshes\24k5upq\ob_10530_cardboardbox01\Ob_10530_CardboardBox01.fbx",
    "cardboard02": r"D:\prism_game\01_3D_Models\04_accessories_props\ob_10531_cardboardbox02\Ob_10531_CardboardBox02.fbx",
    "can_coffee": r"D:\prism_game\01_3D_Models\05_meshes\pf2m6wi\ob_30761_cannedcoffee\Ob_30761_Cannedcoffee.fbx",
    "bear01": r"D:\prism_game\01_3D_Models\05_meshes\3pmosby\ob_32160_bearst01\Ob_32160_BearST01.fbx",
    "bear02": r"D:\prism_game\01_3D_Models\05_meshes\l7rce4i\ob_32161_bearst02\Ob_32161_BearST02.fbx",
    "cloth": r"D:\prism_game\01_3D_Models\05_meshes\fsdchha\ob_31990_cloth\Ob_31990_Cloth.fbx",
}


def _import_fbx_to_bmesh(
    fbx_path: str,
    metric_scale: float = 100.0,
    scale_xyz: tuple[float, float, float] = (1.0, 1.0, 1.0),
    pre_rot_euler: tuple[float, float, float] | None = None,
    submesh_filter=None,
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

    s_mat = Matrix.Diagonal((metric_scale * scale_xyz[0], metric_scale * scale_xyz[1], metric_scale * scale_xyz[2], 1.0))
    r_mat = Euler(pre_rot_euler, "XYZ").to_matrix().to_4x4() if pre_rot_euler is not None else Matrix.Identity(4)

    for m_obj in mesh_objs:
        if submesh_filter is not None and not submesh_filter(m_obj.name):
            continue
        mw = r_mat @ s_mat @ m_obj.matrix_world
        src_mesh = m_obj.data
        src_uv = src_mesh.uv_layers.active.data if src_mesh.uv_layers.active else None

        vert_map: dict[int, bmesh.types.BMVert] = {}
        for vi, v in enumerate(src_mesh.vertices):
            vert_map[vi] = combined_bm.verts.new(mw @ v.co)

        for poly in src_mesh.polygons:
            p_verts = [vert_map[vi] for vi in poly.vertices]
            try:
                f = combined_bm.faces.new(p_verts)
            except ValueError:
                continue
            f.material_index = 0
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


def _place_bm(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    world_loc: tuple[float, float, float],
    rot_z_deg: float = 0.0,
    sharp_angle_deg: float = 42.0,
    category: str = "floor_prop",
) -> tuple[bpy.types.Object, tuple[float, float, float]]:
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    min_z = min(zs)
    dims = (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
    bmesh.ops.translate(bm, vec=(-cx, -cy, -min_z), verts=bm.verts[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    apply_clean_normals_and_uvs(mesh, sharp_angle_deg=sharp_angle_deg, ensure_uvs=True)

    obj = bpy.data.objects.new(name, mesh)
    link_exclusively(obj, col)
    obj.location = Vector(world_loc)
    obj.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    obj["prop_category"] = category
    return obj, dims


def build_all_official_props(
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    table_center: tuple[float, float] = (8.560, -12.020),
    table_yaw_deg: float = -31.06,
) -> dict[str, bpy.types.Object]:
    created: dict[str, bpy.types.Object] = {}

    # ── 1. Center Foreground Dark-Band Cardboard Box (Official `ob_10530_cardboardbox01` w/ corrugated seam/tape/handle!) ──
    bm_c1 = _import_fbx_to_bmesh(FBX_PATHS["cardboard01"], scale_xyz=(0.81, 0.77, 1.12))
    created["box_center_front"], _ = _place_bm(
        "Prop_Official_Cardboard_CenterFront", bm_c1, pal["brown_box_front"], col,
        world_loc=(10.200, -12.480, FLOOR_Z), rot_z_deg=2.5, category="floor_prop",
    )

    # ── 2. Center Mid-Back Cardboard Box (Official `ob_10530_cardboardbox01` w/ oval handle & shipping grid!) ──
    bm_c2 = _import_fbx_to_bmesh(FBX_PATHS["cardboard01"], scale_xyz=(0.78, 0.75, 1.04))
    created["box_center_mid"], _ = _place_bm(
        "Prop_Official_Cardboard_CenterMid", bm_c2, pal["brown_box_mid"], col,
        world_loc=(10.760, -12.780, FLOOR_Z), rot_z_deg=-4.5, category="floor_prop",
    )

    # ── 3. Three-Stacked Beige Corrugated Cardboard Boxes against South Curtain (H-tape, seams, stencils & natural stagger!) ──
    #    Strict 3mm vertical clearances + clean separation from South Curtain (`Y >= -13.13`), Wardrobe (`X >= 9.63`), & CenterFront!
    bm_s1 = _import_fbx_to_bmesh(FBX_PATHS["cardboard01"], scale_xyz=(0.74, 0.74, 1.04))
    obj_s1, d_s1 = _place_bm(
        "Prop_Official_Cardboard_SouthStack_01", bm_s1, pal["beige_box_official"], col,
        world_loc=(9.890, -12.925, FLOOR_Z), rot_z_deg=2.2, category="floor_prop",
    )
    created["box_south_01"] = obj_s1

    z2 = FLOOR_Z + d_s1[2] + 0.003
    bm_s2 = _import_fbx_to_bmesh(FBX_PATHS["cardboard01"], scale_xyz=(0.70, 0.72, 1.02))
    obj_s2, d_s2 = _place_bm(
        "Prop_Official_Cardboard_SouthStack_02", bm_s2, pal["beige_box_official"], col,
        world_loc=(9.898, -12.920, z2), rot_z_deg=-3.1, category="stacked_prop",
    )
    created["box_south_02"] = obj_s2

    z3 = z2 + d_s2[2] + 0.003
    bm_s3 = _import_fbx_to_bmesh(FBX_PATHS["cardboard01"], scale_xyz=(0.66, 0.68, 1.02))
    obj_s3, _ = _place_bm(
        "Prop_Official_Cardboard_SouthStack_03", bm_s3, pal["beige_box_official"], col,
        world_loc=(9.884, -12.915, z3), rot_z_deg=1.8, category="stacked_prop",
    )
    created["box_south_03"] = obj_s3

    # ── 4. Chrome Rack Shelf 2 (`Z = 0.968m`): Corrugated Brown Box (`ob_10531_cardboardbox02`) ──
    bm_rb1 = _import_fbx_to_bmesh(FBX_PATHS["cardboard02"], scale_xyz=(1.02, 1.14, 1.65))
    created["rack_box_s2"], _ = _place_bm(
        "Prop_Official_RackBox_Shelf2", bm_rb1, pal["cardboard_warm"], col,
        world_loc=(11.405, -12.420, 0.968), rot_z_deg=90.0, category="shelf_prop",
    )

    # ── 5. 3 REAL 350ml Cobalt-Blue Cans on Low Work Table (`qa_store3f.md` §3.③ & Red Line 5!) ──
    #    Native `ob_30761_cannedcoffee` dims_m_x100 = (0.0397, 0.0397, 0.0830)m.
    #    Scale `(1.662, 1.662, 1.470)` -> EXACT `Ø6.60cm x H=12.20cm` (`28~31 px` tall in 1280x720)!
    #    Exact `1+2` triangular staggered coordinates from `qa_store3f.md`:
    table_can_specs = [
        ("Prop_Official_CanBlue_Table01", (8.731, -11.956, TABLE_TOP_Z), 18.0),   # Solo back-left can
        ("Prop_Official_CanBlue_Table02", (8.542, -11.789, TABLE_TOP_Z), -25.0),  # Front-right cluster A
        ("Prop_Official_CanBlue_Table03", (8.479, -11.899, TABLE_TOP_Z), 42.0),   # Front-right cluster B
    ]
    for cname, wloc, yaw in table_can_specs:
        bm_can = _import_fbx_to_bmesh(FBX_PATHS["can_coffee"], scale_xyz=(1.662, 1.662, 1.505))
        created[cname], _ = _place_bm(
            cname, bm_can, pal["can_blue"], col,
            world_loc=wloc, rot_z_deg=yaw, category="tabletop_prop",
        )

    # Two 350ml cans on Chrome Rack Shelf 2 front edge (`Z = 0.968m`): 1 Blue + 1 Green (`00109.jpg`!)
    bm_rcb = _import_fbx_to_bmesh(FBX_PATHS["can_coffee"], scale_xyz=(1.55, 1.55, 1.40))
    created["rack_can_blue"], _ = _place_bm(
        "Prop_Official_CanBlue_Rack", bm_rcb, pal["can_blue"], col,
        world_loc=(11.205, -12.560, 0.968), rot_z_deg=15.0, category="shelf_prop",
    )
    bm_rcg = _import_fbx_to_bmesh(FBX_PATHS["can_coffee"], scale_xyz=(1.55, 1.55, 1.40))
    created["rack_can_green"], _ = _place_bm(
        "Prop_Official_CanGreen_Rack", bm_rcg, pal["can_green"], col,
        world_loc=(11.205, -12.642, 0.968), rot_z_deg=-20.0, category="shelf_prop",
    )

    # ── 6. Official Striped Bears (`ob_32160_bearst01` & `ob_32161_bearst02`) atop Raised West White Cubby Shelf (`Z = 1.488m`)! ──
    #    Raised West White Cubby Shelf sits at `X in [7.336, 7.570], Y in [-9.74, -9.16], Z_top = 1.4862m` -> aligns bear ears onto `00109.jpg`!
    bm_b1 = _import_fbx_to_bmesh(
        FBX_PATHS["bear01"],
        scale_xyz=(0.41, 0.41, 0.41),
        submesh_filter=lambda n: "cup" not in n.lower(),
    )
    created["bear_striped"], _ = _place_bm(
        "Prop_Official_Bear_Striped01", bm_b1, pal["bear_striped"], col,
        world_loc=(X_W + 0.125, -9.420, 1.488), rot_z_deg=22.0, sharp_angle_deg=55.0, category="shelf_prop",
    )

    bm_b2 = _import_fbx_to_bmesh(FBX_PATHS["bear02"], scale_xyz=(0.29, 0.29, 0.29))
    created["bear_companion"], _ = _place_bm(
        "Prop_Official_Bear_Companion02", bm_b2, pal["bear_official_02"], col,
        world_loc=(X_W + 0.165, -9.660, 1.488), rot_z_deg=52.0, sharp_angle_deg=55.0, category="shelf_prop",
    )

    # ── 7. Official Folded Cloth (`ob_31990_cloth`) inside West White Cubby Shelf lower tier (`Z = 0.512m`) ──
    bm_cl = _import_fbx_to_bmesh(FBX_PATHS["cloth"], scale_xyz=(0.64, 0.68, 2.2))
    created["official_cloth"], _ = _place_bm(
        "Prop_Official_Cloth_Cubby", bm_cl, pal["mirror_cloth_blue"], col,
        world_loc=(X_W + 0.140, -9.480, 0.512), rot_z_deg=90.0, sharp_angle_deg=55.0, category="shelf_prop",
    )

    return created
