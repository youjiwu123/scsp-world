"""BMesh, UV-atlas mapping, and Blender object utilities for 1F Sub-Warehouse (store_1f).

World conventions:
- +X = East (towards exterior window), +Y = North (towards stairwell soffit), +Z = Up.
- Local floor Z = 0.000m (maps to Main Building F1_FLOOR = 0.050m).
"""
from __future__ import annotations

import math
import bpy
import bmesh
from mathutils import Euler, Matrix, Vector


def ensure_collection(name: str, parent: bpy.types.Collection | None = None) -> bpy.types.Collection:
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
    target_parent = parent if parent is not None else bpy.context.scene.collection
    if col.name not in target_parent.children:
        target_parent.children.link(col)
    return col


def link_exclusively(obj: bpy.types.Object, col: bpy.types.Collection) -> None:
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def _box_project_bmesh_uv(bm: bmesh.types.BMesh, uv_layer, scale: float = 0.5) -> None:
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                loop[uv_layer].uv = (co.x * scale, co.y * scale)
            elif ax >= ay:
                loop[uv_layer].uv = (co.y * scale, co.z * scale)
            else:
                loop[uv_layer].uv = (co.x * scale, co.z * scale)


def apply_clean_normals_and_uvs(
    mesh: bpy.types.Mesh,
    sharp_angle_deg: float = 38.0,
    ensure_uvs: bool = True,
    uv_scale: float = 0.5,
) -> None:
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges[:])

    thresh = math.radians(sharp_angle_deg)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) == 2:
            e.smooth = e.calc_face_angle(0.0) <= thresh
        else:
            e.smooth = False

    if ensure_uvs:
        if len(bm.loops.layers.uv) == 0:
            bm.loops.layers.uv.new("UVMap")
        uv_layer = bm.loops.layers.uv[0]
        all_zero = True
        for f in bm.faces:
            for loop in f.loops:
                if abs(loop[uv_layer].uv.x) > 1e-6 or abs(loop[uv_layer].uv.y) > 1e-6:
                    all_zero = False
                    break
            if not all_zero:
                break
        if all_zero:
            _box_project_bmesh_uv(bm, uv_layer, scale=uv_scale)
        if len(bm.loops.layers.uv) < 2:
            uv1 = bm.loops.layers.uv.new("LightmapUV")
            _box_project_bmesh_uv(bm, uv1, scale=0.25)

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    if ensure_uvs and len(mesh.uv_layers) >= 1:
        mesh.uv_layers[0].name = "UVMap"
        mesh.uv_layers.active_index = 0
        mesh.uv_layers[0].active_render = True
        if len(mesh.uv_layers) >= 2:
            mesh.uv_layers[1].name = "LightmapUV"


def make_beveled_box_bm(
    bm: bmesh.types.BMesh,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
    bevel_width: float = 0.0025,
    bevel_segments: int = 2,
    mat_index: int = 0,
) -> list[bmesh.types.BMVert]:
    sx, sy, sz = x1 - x0, y1 - y0, z1 - z0
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=verts)
    bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=verts)

    vert_set = set(verts)
    box_edges = [e for e in bm.edges if e.verts[0] in vert_set and e.verts[1] in vert_set]
    box_faces = [f for f in bm.faces if all(v in vert_set for v in f.verts)]
    for f in box_faces:
        f.material_index = mat_index

    max_bw = 0.42 * min(sx, sy, sz)
    bw = min(bevel_width, max_bw)
    if bw > 1e-4 and bevel_segments >= 1:
        bev = bmesh.ops.bevel(
            bm,
            geom=box_edges,
            offset=bw,
            offset_type="OFFSET",
            segments=bevel_segments,
            profile=0.5,
            affect="EDGES",
        )
        for f in bev.get("faces", []):
            f.material_index = mat_index
        return [v for v in (vert_set | set(bev.get("verts", []))) if v.is_valid]
    return verts


def make_cylinder_bm(
    bm: bmesh.types.BMesh,
    radius_bottom: float,
    radius_top: float,
    height: float,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    segments: int = 24,
    bevel_caps: float = 0.0015,
    mat_index: int = 0,
    rot_euler: tuple[float, float, float] | None = None,
) -> list[bmesh.types.BMVert]:
    ret = bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius_bottom,
        radius2=radius_top,
        depth=height,
    )
    verts = ret["verts"]
    vert_set = set(verts)
    for f in bm.faces:
        if all(v in vert_set for v in f.verts):
            f.material_index = mat_index

    if bevel_caps > 1e-4:
        cap_edges = [
            e for e in bm.edges
            if e.verts[0] in vert_set and e.verts[1] in vert_set
            and len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(45.0)
        ]
        bw = min(bevel_caps, 0.35 * min(height, radius_bottom, radius_top))
        if cap_edges and bw > 1e-4:
            bev = bmesh.ops.bevel(
                bm, geom=cap_edges, offset=bw, offset_type="OFFSET",
                segments=2, profile=0.5, affect="EDGES",
            )
            for f in bev.get("faces", []):
                f.material_index = mat_index
            verts = [v for v in (vert_set | set(bev.get("verts", []))) if v.is_valid]

    if rot_euler is not None:
        rmat = Euler(rot_euler, "XYZ").to_matrix()
        bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=rmat, verts=verts)
    bmesh.ops.translate(bm, vec=center, verts=verts)
    return verts


def create_object_from_bmesh(
    name: str,
    bm: bmesh.types.BMesh,
    materials: list[bpy.types.Material],
    col: bpy.types.Collection,
    reset_bottom_center: bool = False,
    world_loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_z_deg: float = 0.0,
    sharp_angle_deg: float = 38.0,
    uv_scale: float = 0.5,
) -> bpy.types.Object:
    if reset_bottom_center and len(bm.verts) > 0:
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

    for m in materials:
        mesh.materials.append(m)

    apply_clean_normals_and_uvs(mesh, sharp_angle_deg=sharp_angle_deg, ensure_uvs=True, uv_scale=uv_scale)

    obj = bpy.data.objects.new(name, mesh)
    link_exclusively(obj, col)
    obj.location = Vector(world_loc)
    obj.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    return obj


def map_atlas_box_uvs(
    bm: bmesh.types.BMesh,
    tile_map: dict[str, tuple[int, int]],
    grid: int = 4,
    pad: float = 0.008,
) -> None:
    """Assign upright, non-mirrored atlas tile UVs onto each cardinal face of a local-centered box BMesh.

    `tile_map` maps face normal key ('+X','-X','+Y','-Y','+Z','-Z') -> (col, row_from_top).
    Any omitted key falls back to (3, 3) clean kraft lid.
    When looking at a vertical face from outside the box:
      u runs left-to-right across the viewer's field of view;
      v runs bottom-to-top (+Z = top of tile).
    """
    uv0 = bm.loops.layers.uv.get("UVMap")
    if uv0 is None:
        uv0 = bm.loops.layers.uv.new("UVMap")

    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)
    z0, z1 = min(zs), max(zs)
    dx = max(x1 - x0, 1e-5)
    dy = max(y1 - y0, 1e-5)
    dz = max(z1 - z0, 1e-5)

    step = 1.0 / grid
    bm.normal_update()

    for f in bm.faces:
        n = f.normal
        # Pick dominant cardinal normal
        cand = [
            ("+X", n.x), ("-X", -n.x),
            ("+Y", n.y), ("-Y", -n.y),
            ("+Z", n.z), ("-Z", -n.z),
        ]
        key = max(cand, key=lambda kv: kv[1])[0]
        col, row = tile_map.get(key, (3, 3))
        u_min = col * step + pad * step
        u_max = (col + 1) * step - pad * step
        # row=0 is TOP of PNG -> Blender V in [0.75, 1.0]
        v_max = 1.0 - row * step - pad * step
        v_min = 1.0 - (row + 1) * step + pad * step

        for lp in f.loops:
            c = lp.vert.co
            if key == "-X":
                # Viewer looks toward +X: viewer-left is +Y, viewer-right is -Y
                lu = (y1 - c.y) / dy
                lv = (c.z - z0) / dz
            elif key == "+X":
                # Viewer looks toward -X: viewer-left is -Y, viewer-right is +Y
                lu = (c.y - y0) / dy
                lv = (c.z - z0) / dz
            elif key == "-Y":
                # Viewer looks toward +Y (north): viewer-left is -X, viewer-right is +X
                lu = (c.x - x0) / dx
                lv = (c.z - z0) / dz
            elif key == "+Y":
                # Viewer looks toward -Y (south): viewer-left is +X, viewer-right is -X
                lu = (x1 - c.x) / dx
                lv = (c.z - z0) / dz
            elif key == "+Z":
                lu = (c.x - x0) / dx
                lv = (c.y - y0) / dy
            else:
                lu = (c.x - x0) / dx
                lv = (y1 - c.y) / dy
            lu = max(0.0, min(1.0, lu))
            lv = max(0.0, min(1.0, lv))
            lp[uv0].uv = (u_min + lu * (u_max - u_min), v_min + lv * (v_max - v_min))
