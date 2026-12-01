"""Shared high-precision BMesh & object utilities for 2F Meeting & Stream Room (Gate 1).

Conventions:
- World coordinates: +X = East, +Y = North, +Z = Up.
- Every custom hard-surface mesh carries 2~5mm bevels and angle-weighted smooth normals.
- Every movable prop has its local origin strictly at its bottom-center (0, 0, 0) in local space,
  and is placed at world Z = 0.0005m (floor) or Z = 0.7208m (tabletop) for clean grounding & 0 BVH overlap.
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


def apply_clean_normals_and_uvs(
    mesh: bpy.types.Mesh,
    sharp_angle_deg: float = 38.0,
    ensure_uvs: bool = True,
) -> None:
    """Apply smooth shading with sharp-edge split threshold + UVMap (UV0) & LightmapUV (UV1) in Blender 4.5."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    # Remove degenerate zero-area geometry if any
    bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges[:])

    thresh = math.radians(sharp_angle_deg)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) == 2:
            ang = e.calc_face_angle(0.0)
            e.smooth = ang <= thresh
        else:
            e.smooth = False

    # Ensure UV0 (UVMap) and UV1 (LightmapUV) via clean cubic box projection if missing
    if ensure_uvs:
        uv0 = bm.loops.layers.uv.get("UVMap")
        if uv0 is None:
            if len(bm.loops.layers.uv) > 0:
                first_uv = bm.loops.layers.uv[0]
                # Rename after writing to mesh
            else:
                uv0 = bm.loops.layers.uv.new("UVMap")
        # Populate newly created UV0 with clean metric box projection if all zeros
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
            _box_project_bmesh_uv(bm, uv_layer, scale=0.5)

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


def make_beveled_box_bm(
    bm: bmesh.types.BMesh,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
    bevel_width: float = 0.003,
    bevel_segments: int = 2,
    mat_index: int = 0,
) -> list[bmesh.types.BMVert]:
    """Append a cleanly beveled rectangular prism [x0..x1, y0..y1, z0..z1] into `bm`."""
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
    segments: int = 28,
    bevel_caps: float = 0.002,
    mat_index: int = 0,
    rot_euler: tuple[float, float, float] | None = None,
) -> list[bmesh.types.BMVert]:
    """Append a frustum/cylinder with optional beveled end caps into `bm`."""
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
    faces = [f for f in bm.faces if all(v in vert_set for v in f.verts)]
    for f in faces:
        f.material_index = mat_index

    if bevel_caps > 1e-4:
        cap_edges = []
        for e in bm.edges:
            if e.verts[0] in vert_set and e.verts[1] in vert_set and len(e.link_faces) == 2:
                if e.calc_face_angle(0.0) > math.radians(45.0):
                    cap_edges.append(e)
        bw = min(bevel_caps, 0.35 * min(height, radius_bottom, radius_top))
        if cap_edges and bw > 1e-4:
            bev = bmesh.ops.bevel(
                bm,
                geom=cap_edges,
                offset=bw,
                offset_type="OFFSET",
                segments=2,
                profile=0.5,
                affect="EDGES",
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
) -> bpy.types.Object:
    """Convert `bm` into a finished Blender Mesh Object with materials, clean normals, UVs, and pivot."""
    if reset_bottom_center and len(bm.verts) > 0:
        xs = [v.co.x for v in bm.verts]
        ys = [v.co.y for v in bm.verts]
        zs = [v.co.z for v in bm.verts]
        cx = 0.5 * (min(xs) + max(xs))
        cy = 0.5 * (min(ys) + max(ys))
        min_z = min(zs)
        bmesh.ops.translate(bm, vec=(-cx, -cy, -min_z), verts=bm.verts[:])

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    for m in materials:
        mesh.materials.append(m)

    apply_clean_normals_and_uvs(mesh, sharp_angle_deg=sharp_angle_deg, ensure_uvs=True)

    obj = bpy.data.objects.new(name, mesh)
    link_exclusively(obj, col)
    obj.location = Vector(world_loc)
    obj.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    return obj
