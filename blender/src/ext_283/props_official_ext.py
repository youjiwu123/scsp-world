"""Official `D:\\prism_game` FBX Street Props Importer + 6 Mandatory `ANC_Street_*` Gameplay Anchors.

Mandatory official assets imported with native UV0 and original `.png` diffuse textures:
- `ob_10860_streetlight` (2x West Alley / Street Corner street lamps + glowing globe head; grass skirt stripped)
- `ob_10090_parkbench` (`Mesh_Bench_01` ONLY — 12.8m ground plane stripped! Placed at `(+5.35, +5.95, 0.00)` Yaw=180°)
- `ob_10010_parkfence` (Street-curb pedestrian guardrail along `Y = +7.12m`)
- `ob_10850_signboard` (West alley / street standing signboard near Bookshop)
- `ob_10500_flowerpot01`, `ob_10501_flowerpot02`, `ob_10502_asagaopot` (Pet Shop front planter cluster `PROP_03` + 283 Entrance!)
"""

from __future__ import annotations

import math
import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from .coords import GAMEPLAY_ANCHORS, OFFICIAL_FBX_PATHS
from .mesh_utils import (
    add_cyl_bm,
    apply_clean_normals_and_uvs,
    create_mesh_object,
    link_exclusively,
)


def _import_official_fbx_to_bmesh(
    fbx_path: str,
    metric_scale: float = 100.0,
    include_submesh_filter=None,
    exclude_submesh_filter=None,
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

    for m_obj in mesh_objs:
        lname = m_obj.name.lower()
        if include_submesh_filter is not None and not include_submesh_filter(lname):
            continue
        if exclude_submesh_filter is not None and exclude_submesh_filter(lname):
            continue

        mw = scale_mat @ m_obj.matrix_world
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


def _place_official_prop(
    name: str,
    bm: bmesh.types.BMesh,
    materials: list[bpy.types.Material],
    col: bpy.types.Collection,
    world_loc: tuple[float, float, float],
    rot_z_deg: float = 0.0,
    uniform_scale: float = 1.0,
) -> bpy.types.Object:
    if abs(uniform_scale - 1.0) > 1e-4:
        bmesh.ops.scale(bm, vec=(uniform_scale, uniform_scale, uniform_scale), verts=bm.verts[:])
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
    apply_clean_normals_and_uvs(mesh, sharp_angle_deg=40.0, preserve_uv0=True)

    obj = bpy.data.objects.new(name, mesh)
    link_exclusively(obj, col)
    obj.location = Vector(world_loc)
    obj.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    return obj


def build_official_street_props(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[str]:
    """Import and place all mandatory official PRISM street FBX props with original textures."""
    placed: list[str] = []

    # 1. `ob_10860_streetlight` x2 along West Alley (R5 #36: shift both lamps west to X=-8.38/-8.45 off Hero right edge + add top
    #    glare-cutoff hood cap; R5 #45: add octagonal cast-iron base flange collar & 4 anchor bolts grounded in pavers!)
    for idx, (lx, ly, yaw) in enumerate(((-8.38, 2.40, 90.0), (-8.45, -6.20, 90.0))):
        bm_sl = _import_official_fbx_to_bmesh(
            str(OFFICIAL_FBX_PATHS["streetlight"]),
            exclude_submesh_filter=lambda n: "grass" in n,
        )
        zs = [v.co.z for v in bm_sl.verts]
        z_min = min(zs)
        top_z = max(zs) - z_min
        cx = 0.5 * (min(v.co.x for v in bm_sl.verts) + max(v.co.x for v in bm_sl.verts))
        cy = 0.5 * (min(v.co.y for v in bm_sl.verts) + max(v.co.y for v in bm_sl.verts))
        # Soft opal diffuser globe + dark metal glare-cutoff hood cap on top (`mat_index=2`)
        add_cyl_bm(bm_sl, (cx, cy, z_min + top_z - 0.30), (cx, cy, z_min + top_z + 0.02), 0.14, 0.12, seg=18, mat_index=1)
        add_cyl_bm(bm_sl, (cx, cy, z_min + top_z + 0.01), (cx, cy, z_min + top_z + 0.07), 0.19, 0.11, seg=18, mat_index=2)
        # Octagonal cast-iron base plinth collar + 4 anchor bolts (`mat_index=2`)
        add_cyl_bm(bm_sl, (cx, cy, z_min - 0.004), (cx, cy, z_min + 0.045), 0.175, 0.165, seg=8, mat_index=2)
        add_cyl_bm(bm_sl, (cx, cy, z_min + 0.045), (cx, cy, z_min + 0.165), 0.150, 0.105, seg=8, mat_index=2)
        for bi in range(4):
            ba = math.radians(45.0 + bi * 90.0)
            bx_b, by_b = cx + math.cos(ba) * 0.135, cy + math.sin(ba) * 0.135
            add_cyl_bm(bm_sl, (bx_b, by_b, z_min + 0.042), (bx_b, by_b, z_min + 0.068), 0.016, 0.016, seg=6, mat_index=2)
        obj = _place_official_prop(
            f"Official_StreetLight_{idx:02d}",
            bm_sl,
            [pal["official_streetlight"], pal["streetlight_globe"], pal["downspout_dark"]],
            col,
            world_loc=(lx, ly, 0.000),
            rot_z_deg=yaw,
        )
        placed.append(obj.name)

    # 2. R5 #53: `ob_10090_parkbench` x2 (`Mesh_Bench_01` ONLY — 12.8m ground plane stripped!)
    #    - `Official_ParkBench_01` cleanly seated inside unobstructed paved bench alcove at (+5.35, +5.88, 0.001) Yaw=180°
    #      covering BOTH `ANC_Street_Bench01` (+5.00, +5.95) & `ANC_Street_Bench02` (+5.70, +5.95), clear of tactile & planters!
    #    - `Official_ParkBench_02` prominently visible along north avenue plaza at (+8.80, +9.25, 0.001) Yaw=0° for corner_wide!
    for b_name, b_loc, b_yaw in (
        ("Official_ParkBench_01", (5.35, 5.88, 0.001), 180.0),
        ("Official_ParkBench_02", (8.80, 9.25, 0.001), 0.0),
    ):
        bm_bn = _import_official_fbx_to_bmesh(
            str(OFFICIAL_FBX_PATHS["parkbench"]),
            include_submesh_filter=lambda n: "bench" in n,
        )
        obj = _place_official_prop(
            b_name,
            bm_bn,
            [pal["official_parkbench"]],
            col,
            world_loc=b_loc,
            rot_z_deg=b_yaw,
        )
        placed.append(obj.name)

    # 3. `ob_10010_parkfence` (Street-curb pedestrian guardrail along East sidewalk north of Planter_North_E `Y = +7.92m`!)
    bm_fn = _import_official_fbx_to_bmesh(str(OFFICIAL_FBX_PATHS["parkfence"]))
    obj = _place_official_prop(
        "Official_ParkFence_01",
        bm_fn,
        [pal["official_parkfence"]],
        col,
        world_loc=(10.50, 7.92, 0.002),
        rot_z_deg=0.0,
    )
    placed.append(obj.name)

    # 4. `ob_10850_signboard` (Relocated cleanly to East Street-Corner Lotto sidewalk so West Alley mouth stays unobstructed!)
    bm_sb = _import_official_fbx_to_bmesh(str(OFFICIAL_FBX_PATHS["signboard"]))
    obj = _place_official_prop(
        "Official_Signboard_Alley",
        bm_sb,
        [pal["official_signboard"]],
        col,
        world_loc=(9.15, 4.45, 0.002),
        rot_z_deg=180.0,
        uniform_scale=1.35,
    )
    placed.append(obj.name)

    # 5. `ob_10500_flowerpot01`, `ob_10501_flowerpot02`, `ob_10502_asagaopot`
    # Round 3: Relocate dark-foliage official flowerpots to East corner beside Lotto (bright 3D cedar barrel planters
    # now adorn Pet Shop front!) and tuck AsagaoPot neatly beside the 283 Entrance left pilaster out of the walkway!
    pot_specs = [
        ("Official_FlowerPot01_Pet", "flowerpot01", "official_flowerpot01", (8.75, 4.32, 0.002), 18.0, 1.25),
        ("Official_FlowerPot02_Pet", "flowerpot02", "official_flowerpot02", (9.22, 4.32, 0.002), -24.0, 1.20),
        ("Official_AsagaoPot_Entry283", "asagaopot", "official_asagaopot", (-3.26, -23.91, 0.002), -90.0, 1.10),
    ]
    for pname, key, mat_key, loc, yaw, sc in pot_specs:
        bm_p = _import_official_fbx_to_bmesh(str(OFFICIAL_FBX_PATHS[key]))
        obj = _place_official_prop(pname, bm_p, [pal[mat_key]], col, world_loc=loc, rot_z_deg=yaw, uniform_scale=sc)
        placed.append(obj.name)

    return placed


def build_gameplay_anchors(col: bpy.types.Collection) -> list[str]:
    """Create all 6 mandatory `ANC_Street_*` gameplay anchor groups (7 Empties incl. Bench01/02) per Erratum 2."""
    created = []
    for name, loc, yaw_deg in GAMEPLAY_ANCHORS:
        emp = bpy.data.objects.new(name, None)
        emp.empty_display_type = "ARROWS"
        emp.empty_display_size = 0.45
        emp.location = Vector(loc)
        emp.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
        link_exclusively(emp, col)
        created.append(name)
    return created
