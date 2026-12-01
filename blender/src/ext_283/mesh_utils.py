"""Clean BMesh geometry & object builders for P2.2 Exterior (`ext_283`)."""

from __future__ import annotations

import math
import bmesh
import bpy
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


def _box_project_uv(bm: bmesh.types.BMesh, uv_layer, scale: float = 0.5) -> None:
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            co = lp.vert.co
            if az >= ax and az >= ay:
                lp[uv_layer].uv = (co.x * scale, co.y * scale)
            elif ax >= ay:
                lp[uv_layer].uv = (co.y * scale, co.z * scale)
            else:
                lp[uv_layer].uv = (co.x * scale, co.z * scale)


def apply_clean_normals_and_uvs(
    mesh: bpy.types.Mesh,
    sharp_angle_deg: float = 38.0,
    uv_scale: float = 0.5,
    preserve_uv0: bool = False,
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

    if len(bm.loops.layers.uv) == 0:
        uv0 = bm.loops.layers.uv.new("UVMap")
        _box_project_uv(bm, uv0, scale=uv_scale)
    elif not preserve_uv0:
        uv0 = bm.loops.layers.uv[0]
        all_zero = True
        for f in bm.faces:
            for lp in f.loops:
                if abs(lp[uv0].uv.x) > 1e-6 or abs(lp[uv0].uv.y) > 1e-6:
                    all_zero = False
                    break
            if not all_zero:
                break
        if all_zero:
            _box_project_uv(bm, uv0, scale=uv_scale)

    if len(bm.loops.layers.uv) < 2:
        uv1 = bm.loops.layers.uv.new("LightmapUV")
        _box_project_uv(bm, uv1, scale=0.25)

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    if len(mesh.uv_layers) >= 1:
        mesh.uv_layers[0].name = "UVMap"
        mesh.uv_layers.active_index = 0
        mesh.uv_layers[0].active_render = True
        if len(mesh.uv_layers) >= 2:
            mesh.uv_layers[1].name = "LightmapUV"


def create_mesh_object(
    name: str,
    bm: bmesh.types.BMesh,
    materials: list[bpy.types.Material],
    col: bpy.types.Collection,
    uv_scale: float = 0.5,
    preserve_uv0: bool = False,
    sharp_angle_deg: float = 38.0,
    world_loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_z_deg: float = 0.0,
) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in materials:
        mesh.materials.append(m)
    apply_clean_normals_and_uvs(mesh, sharp_angle_deg=sharp_angle_deg, uv_scale=uv_scale, preserve_uv0=preserve_uv0)
    obj = bpy.data.objects.new(name, mesh)
    link_exclusively(obj, col)
    obj.location = Vector(world_loc)
    obj.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    return obj


def add_box_bm(
    bm: bmesh.types.BMesh,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    bevel_r: float = 0.0,
    bevel_seg: int = 2,
    mat_index: int = 0,
) -> list[bmesh.types.BMVert]:
    x0, y0, z0 = min(p0[0], p1[0]), min(p0[1], p1[1]), min(p0[2], p1[2])
    x1, y1, z1 = max(p0[0], p1[0]), max(p0[1], p1[1]), max(p0[2], p1[2])
    sx, sy, sz = max(1e-4, x1 - x0), max(1e-4, y1 - y0), max(1e-4, z1 - z0)
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=verts)
    bmesh.ops.translate(bm, vec=(0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)), verts=verts)
    vset = set(verts)
    faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
    for f in faces:
        f.material_index = mat_index
    bw = min(bevel_r, 0.35 * min(sx, sy, sz))
    if bw > 2e-4 and bevel_seg >= 1:
        edges = [e for e in bm.edges if e.verts[0] in vset and e.verts[1] in vset]
        bev = bmesh.ops.bevel(bm, geom=edges, offset=bw, segments=bevel_seg, affect="EDGES", clamp_overlap=True)
        for f in bev.get("faces", []):
            f.material_index = mat_index
        return [v for v in (vset | set(bev.get("verts", []))) if v.is_valid]
    return verts


def add_box(
    name: str,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel_r: float = 0.0,
    uv_scale: float = 0.5,
) -> bpy.types.Object:
    bm = bmesh.new()
    add_box_bm(bm, p0, p1, bevel_r=bevel_r, mat_index=0)
    return create_mesh_object(name, bm, [mat], col, uv_scale=uv_scale)


def add_prism_z(
    name: str,
    xy_pts: list[tuple[float, float]],
    z0: float,
    z1: float,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    uv_scale: float = 0.5,
) -> bpy.types.Object:
    bm = bmesh.new()
    vb = [bm.verts.new((px, py, z0)) for px, py in xy_pts]
    vt = [bm.verts.new((px, py, z1)) for px, py in xy_pts]
    bm.faces.new(list(reversed(vb)))
    bm.faces.new(vt)
    n = len(xy_pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vb[i], vb[j], vt[j], vt[i]))
    return create_mesh_object(name, bm, [mat], col, uv_scale=uv_scale)


def add_prism_x(
    name: str,
    x0: float,
    x1: float,
    yz_pts: list[tuple[float, float]],
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    uv_scale: float = 0.5,
) -> bpy.types.Object:
    bm = bmesh.new()
    vw = [bm.verts.new((x0, py, pz)) for py, pz in yz_pts]
    ve = [bm.verts.new((x1, py, pz)) for py, pz in yz_pts]
    bm.faces.new(list(reversed(vw)))
    bm.faces.new(ve)
    n = len(yz_pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vw[i], ve[i], ve[j], vw[j]))
    return create_mesh_object(name, bm, [mat], col, uv_scale=uv_scale)


def add_cyl_bm(
    bm: bmesh.types.BMesh,
    c0: tuple[float, float, float],
    c1: tuple[float, float, float],
    r0: float,
    r1: float,
    seg: int = 16,
    mat_index: int = 0,
    cap_ends: bool = True,
) -> None:
    p0, p1 = Vector(c0), Vector(c1)
    dv = p1 - p0
    if dv.length < 1e-5:
        return
    dn = dv.normalized()
    ref = Vector((0, 0, 1)) if abs(dn.z) < 0.92 else Vector((1, 0, 0))
    u = dn.cross(ref).normalized()
    v = dn.cross(u).normalized()
    rA = [bm.verts.new(p0 + u * (r0 * math.cos(2 * math.pi * i / seg)) + v * (r0 * math.sin(2 * math.pi * i / seg))) for i in range(seg)]
    rB = [bm.verts.new(p1 + u * (r1 * math.cos(2 * math.pi * i / seg)) + v * (r1 * math.sin(2 * math.pi * i / seg))) for i in range(seg)]
    if cap_ends:
        f0 = bm.faces.new(list(reversed(rA)))
        f1 = bm.faces.new(rB)
        f0.material_index = mat_index
        f1.material_index = mat_index
    for i in range(seg):
        j = (i + 1) % seg
        f = bm.faces.new((rA[i], rA[j], rB[j], rB[i]))
        f.material_index = mat_index
        f.smooth = True


def add_cyl(
    name: str,
    c0: tuple[float, float, float],
    c1: tuple[float, float, float],
    r0: float,
    r1: float,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    seg: int = 18,
) -> bpy.types.Object:
    bm = bmesh.new()
    add_cyl_bm(bm, c0, c1, r0, r1, seg=seg, mat_index=0)
    return create_mesh_object(name, bm, [mat], col, uv_scale=1.0)


def add_uv_quad(
    name: str,
    corners_bl_br_tr_tl: list[tuple[float, float, float]],
    uvs_bl_br_tr_tl: list[tuple[float, float]],
    mat: bpy.types.Material,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Create a single exact-UV mapped planar quad (corners CCW facing viewer)."""
    bm = bmesh.new()
    uv0 = bm.loops.layers.uv.new("UVMap")
    uv1 = bm.loops.layers.uv.new("LightmapUV")
    verts = [bm.verts.new(pt) for pt in corners_bl_br_tr_tl]
    f = bm.faces.new(verts)
    f.smooth = False
    for lp, uvc in zip(f.loops, uvs_bl_br_tr_tl):
        lp[uv0].uv = uvc
        lp[uv1].uv = uvc
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    mesh.uv_layers[0].name = "UVMap"
    mesh.uv_layers.active_index = 0
    mesh.uv_layers[0].active_render = True
    mesh.uv_layers[1].name = "LightmapUV"
    obj = bpy.data.objects.new(name, mesh)
    link_exclusively(obj, col)
    return obj


def add_punched_wall_y(
    prefix: str,
    y0: float,
    y1: float,
    x0: float,
    x1: float,
    z0: float,
    z1: float,
    openings: list[tuple[float, float, float, float]],
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    uv_scale: float = 0.25,
) -> list[bpy.types.Object]:
    """Watertight North/South wall punched cleanly around rectangular openings (0 overlaps)."""
    objs = []
    ops = sorted(openings, key=lambda o: o[0])
    cx = x0
    for idx, (ox0, ox1, oz0, oz1) in enumerate(ops):
        ox0c = max(x0, min(x1, ox0))
        ox1c = max(x0, min(x1, ox1))
        oz0c = max(z0, min(z1, oz0))
        oz1c = max(z0, min(z1, oz1))
        if ox0c > cx + 1e-3:
            objs.append(add_box(f"{prefix}_Pier_{idx}", (cx, y0, z0), (ox0c, y1, z1), mat, col, uv_scale=uv_scale))
        if oz0c > z0 + 1e-3 and ox1c > ox0c + 1e-3:
            objs.append(add_box(f"{prefix}_Sill_{idx}", (ox0c, y0, z0), (ox1c, y1, oz0c), mat, col, uv_scale=uv_scale))
        if z1 > oz1c + 1e-3 and ox1c > ox0c + 1e-3:
            objs.append(add_box(f"{prefix}_Lint_{idx}", (ox0c, y0, oz1c), (ox1c, y1, z1), mat, col, uv_scale=uv_scale))
        cx = max(cx, ox1c)
    if x1 > cx + 1e-3:
        objs.append(add_box(f"{prefix}_PierEnd", (cx, y0, z0), (x1, y1, z1), mat, col, uv_scale=uv_scale))
    return objs


def add_punched_wall_x(
    prefix: str,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
    openings: list[tuple[float, float, float, float]],
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    uv_scale: float = 0.25,
) -> list[bpy.types.Object]:
    """Watertight East/West wall punched cleanly around rectangular openings (0 overlaps)."""
    objs = []
    ops = sorted(openings, key=lambda o: o[0])
    cy = y0
    for idx, (oy0, oy1, oz0, oz1) in enumerate(ops):
        oy0c = max(y0, min(y1, oy0))
        oy1c = max(y0, min(y1, oy1))
        oz0c = max(z0, min(z1, oz0))
        oz1c = max(z0, min(z1, oz1))
        if oy0c > cy + 1e-3:
            objs.append(add_box(f"{prefix}_Pier_{idx}", (x0, cy, z0), (x1, oy0c, z1), mat, col, uv_scale=uv_scale))
        if oz0c > z0 + 1e-3 and oy1c > oy0c + 1e-3:
            objs.append(add_box(f"{prefix}_Sill_{idx}", (x0, oy0c, z0), (x1, oy1c, oz0c), mat, col, uv_scale=uv_scale))
        if z1 > oz1c + 1e-3 and oy1c > oy0c + 1e-3:
            objs.append(add_box(f"{prefix}_Lint_{idx}", (x0, oy0c, oz1c), (x1, oy1c, z1), mat, col, uv_scale=uv_scale))
        cy = max(cy, oy1c)
    if y1 > cy + 1e-3:
        objs.append(add_box(f"{prefix}_PierEnd", (x0, cy, z0), (x1, y1, z1), mat, col, uv_scale=uv_scale))
    return objs
