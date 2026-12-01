"""Step 3 (Gate 1-A) Builder, Joint 5-Indoor Dual BVH Auditor & 4-Elevation Clay Renderer.

Runs inside Blender 4.5:
  blender --background --python D:/283_World/blender/src/ext_283/build_and_audit_step3_gate1a.py

Outputs:
  - D:/283_World/blender/scenes/gate1a_ext_283.blend
  - D:/283_World/blender/renders/gate2_ext_283/step3_gate1a/step3_gate1a_audit.json
  - D:/283_World/blender/renders/gate2_ext_283/step3_gate1a/step3_elev_{north,west,east,south}.png
  - D:/283_World/blender/renders/gate2_ext_283/step3_gate1a/step3_iso_{nw,se}.png
  - D:/283_World/blender/renders/gate2_ext_283/step3_gate1a/step3_xray_indoors.png
"""

from __future__ import annotations

import json
import math
import struct
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SRC_ROOT = Path(__file__).resolve().parent.parent
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ext_283.building_shell import build_v40_shell_gate1a
from ext_283.coords import (
    C,
    CAM_HERO_LENS,
    CAM_HERO_LOC,
    CAM_HERO_RES,
    CAM_HERO_ROT_DEG,
    CAM_HERO_SENSOR_W,
    CAM_HERO_SHIFT_X,
    CAM_HERO_SHIFT_Y,
    P21_MEET_BLEND,
    RENDER_DIR,
    SCSP_0010_DIR,
    SCSP_0551_DIR,
    WORLD_ROOT,
)
from ext_283.mesh_utils import add_box, ensure_collection, link_exclusively

GATE1A_BLEND_OUT = WORLD_ROOT / "blender" / "scenes" / "gate1a_ext_283.blend"
STEP3_OUT_DIR = RENDER_DIR / "step3_gate1a"
STORE1F_BLEND = WORLD_ROOT / "blender" / "scenes" / "gate2_store_1f.blend"
STORE3F_BLEND = WORLD_ROOT / "blender" / "scenes" / "gate2_store_3f.blend"

# Explicit non-structural single-room studio sky/backdrop cards excluded from sealed indoor BVH
EXCLUDED_BACKDROP_PREFIXES = (
    "Shell_SkyPlane_",
    "Shell_EastWindow_Backdrop",
)


def _make_clay_mat(
    name: str,
    rgba: tuple[float, float, float, float],
    roughness: float = 0.78,
    alpha: float = 1.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Base Color"].default_value = (rgba[0], rgba[1], rgba[2], 1.0)
    bs.inputs["Roughness"].default_value = roughness
    bs.inputs["Specular IOR Level"].default_value = 0.25
    if alpha < 0.99:
        bs.inputs["Alpha"].default_value = alpha
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_clay_palette() -> dict[str, bpy.types.Material]:
    """Pure neutral clay materials for Gate 1-A structural verification (zero textures/finishes)."""
    return {
        "clay_wall": _make_clay_mat("Clay_Wall", (0.78, 0.80, 0.83, 1.0), roughness=0.80),
        "clay_trim": _make_clay_mat("Clay_Trim", (0.58, 0.62, 0.68, 1.0), roughness=0.76),
        "clay_recess": _make_clay_mat("Clay_Recess", (0.18, 0.22, 0.28, 1.0), roughness=0.88),
        "clay_slab": _make_clay_mat("Clay_Slab", (0.68, 0.71, 0.76, 1.0), roughness=0.82),
        "clay_step": _make_clay_mat("Clay_Step", (0.34, 0.38, 0.44, 1.0), roughness=0.80),
        "clay_ground": _make_clay_mat("Clay_Ground", (0.62, 0.65, 0.69, 1.0), roughness=0.90),
        "clay_xray_shell": _make_clay_mat("Clay_XRay_Shell", (0.82, 0.86, 0.92, 1.0), roughness=0.70, alpha=0.22),
        "ref_0010": _make_clay_mat("Ref_0010", (0.88, 0.28, 0.52, 1.0), roughness=0.65),
        "ref_p21": _make_clay_mat("Ref_P21", (0.94, 0.42, 0.26, 1.0), roughness=0.65),
        "ref_0551": _make_clay_mat("Ref_0551", (0.54, 0.34, 0.92, 1.0), roughness=0.65),
        "ref_store1f": _make_clay_mat("Ref_Store1F", (0.18, 0.66, 0.92, 1.0), roughness=0.65),
        "ref_store3f": _make_clay_mat("Ref_Store3F", (0.14, 0.78, 0.64, 1.0), roughness=0.65),
    }


# =============================================================================
# 1. IMPORT ALL 5 READ-ONLY INDOOR REFERENCE MESHES (0010/P2.1/0551/store_1f/store_3f)
# =============================================================================
def _import_check_scsp_0010(col: bpy.types.Collection, mat: bpy.types.Material) -> tuple[bpy.types.Object, dict]:
    man = json.loads((SCSP_0010_DIR / "manifest.json").read_text(encoding="utf-8"))
    raw = (SCSP_0010_DIR / "meshes.bin").read_bytes()
    ox, oy, oz = C.OX_0010, C.OY_0010, C.F2_FLOOR

    bm = bmesh.new()
    kept_parts = 0
    for it in man["meshes"]:
        n = it["name"]
        g = it.get("group", "")
        if g.startswith("sky_") or g in ("outdoor", "backdrop") or any(k in n for k in ("Sky_", "Wood_", "Moji_", "Cloud", "BG_")):
            continue
        if it["bboxMax"][1] > 2.80 or it["bboxMax"][0] > 5.50:
            continue
        vc = it["vertCount"]
        bo = it["byteOffset"]
        pos = struct.unpack_from(f"<{vc * 3}f", raw, bo)
        v_loc = [bm.verts.new((pos[i * 3] + ox, -pos[i * 3 + 2] + oy, pos[i * 3 + 1] + oz)) for i in range(vc)]
        for ti in range(0, len(v_loc) - 2, 3):
            try:
                bm.faces.new((v_loc[ti], v_loc[ti + 1], v_loc[ti + 2]))
            except ValueError:
                pass
        kept_parts += 1

    mesh = bpy.data.meshes.new("CheckSCSP_0010")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("CheckSCSP_0010", mesh)
    link_exclusively(obj, col)
    obj.hide_render = True
    obj.hide_viewport = True
    return obj, {"source": str(SCSP_0010_DIR), "kept_submeshes": kept_parts}


def _import_check_scsp_0551(col: bpy.types.Collection, mat: bpy.types.Material) -> tuple[bpy.types.Object, bpy.types.Object, dict]:
    """Import true 1:1 SCSP 0551 stairwell shaft meshes (-90 deg Z rotation flush to East wall X_E_IN=11.680)
    PLUS full 1F-RF stairwell shaft hard envelope X[6.480, 11.676] Y[-7.900, -4.680] Z[0.050, 9.200]."""
    man = json.loads((SCSP_0551_DIR / "manifest.json").read_text(encoding="utf-8"))
    raw = (SCSP_0551_DIR / "meshes.bin").read_bytes()

    # Exact clockwise -90 deg Z alignment placing 0551 east outer window rim (raw_Y=3.675) at X=11.676 (4mm clear of X_E_IN=11.680),
    # centering width raw_X[-1.820, +1.462] inside Y[-7.900, -4.680], and aligning 1.5F/2.5F half-landing windows Z[2.15, 3.15] & [5.15, 6.15].
    ox = 8.001
    oy = -6.470
    oz = 3.415

    bm = bmesh.new()
    kept_parts = 0
    skipped_ext_corridor = 0
    for it in man["meshes"]:
        n = it["name"]
        # BgModel_0551_03 is 0551's standalone fake external 2F corridor shell (superseded by official 0010 corridor & sunken genkan)
        if n.startswith("BgModel_0551_03"):
            skipped_ext_corridor += 1
            continue
        vc = it["vertCount"]
        bo = it["byteOffset"]
        pos = struct.unpack_from(f"<{vc * 3}f", raw, bo)
        v_loc = []
        for i in range(vc):
            rx = pos[i * 3]
            ry = -pos[i * 3 + 2]
            rz = pos[i * 3 + 1]
            # -90 deg Z rotation: wx = raw_y + ox, wy = -raw_x + oy, wz = raw_z + oz
            v_loc.append(bm.verts.new((ry + ox, -rx + oy, rz + oz)))
        for ti in range(0, len(v_loc) - 2, 3):
            try:
                bm.faces.new((v_loc[ti], v_loc[ti + 1], v_loc[ti + 2]))
            except ValueError:
                pass
        kept_parts += 1

    mesh = bpy.data.meshes.new("CheckSCSP_0551_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj_mesh = bpy.data.objects.new("CheckSCSP_0551_Mesh", mesh)
    link_exclusively(obj_mesh, col)
    obj_mesh.hide_render = True
    obj_mesh.hide_viewport = True

    # Full 1F-RF stairwell shaft envelope (strictly preserves vertical continuity through 1F, 2F, 3F, RF)
    obj_env = add_box(
        "Check0551_ShaftEnvelope",
        (C.STAIR0551_X0, C.STAIR0551_Y0, C.F1_FLOOR),
        (C.STAIR0551_X1 - 0.004, C.STAIR0551_Y1, 9.200),
        mat,
        col,
    )
    obj_env.hide_render = True
    obj_env.hide_viewport = True
    return obj_mesh, obj_env, {
        "source": str(SCSP_0551_DIR),
        "kept_submeshes": kept_parts,
        "skipped_external_corridor_0551_03": skipped_ext_corridor,
        "transform": {"rot_z_deg": -90.0, "offset_xyz": [ox, oy, oz]},
    }


def _import_check_sealed_blend(
    blend_path: Path,
    out_name: str,
    z_shift: float,
    col: bpy.types.Collection,
    mat: bpy.types.Material,
    col_names: tuple[str, ...] = ("Shell_Static", "Props_Movable"),
) -> tuple[bpy.types.Object, dict]:
    """Import all structural + movable meshes from a sealed indoor .blend (excluding outdoor sky/backdrop cards)."""
    with bpy.data.libraries.load(str(blend_path), link=False) as (df, dt):
        dt.collections = [c for c in col_names if c in df.collections]

    loaded_cols = [c for c in dt.collections if c is not None]
    for lc in loaded_cols:
        bpy.context.scene.collection.children.link(lc)
    bpy.context.view_layer.update()

    bm = bmesh.new()
    included_objs = []
    excluded_objs = []
    for lc in loaded_cols:
        for src in list(lc.objects):
            if src.type != "MESH":
                continue
            if any(src.name.startswith(pref) for pref in EXCLUDED_BACKDROP_PREFIXES):
                excluded_objs.append(src.name)
                continue
            tmp = bmesh.new()
            tmp.from_mesh(src.data)
            tmp.transform(src.matrix_world)
            tmp.verts.index_update()
            for v in tmp.verts:
                v.co.z += z_shift
            vmap = [bm.verts.new(v.co) for v in tmp.verts]
            for f in tmp.faces:
                try:
                    bm.faces.new([vmap[v.index] for v in f.verts])
                except ValueError:
                    pass
            tmp.free()
            included_objs.append(src.name)

    for lc in loaded_cols:
        bpy.context.scene.collection.children.unlink(lc)
        for to in list(lc.objects):
            md = to.data if to.type == "MESH" else None
            bpy.data.objects.remove(to, do_unlink=True)
            if md is not None and md.users == 0:
                bpy.data.meshes.remove(md)
        bpy.data.collections.remove(lc)

    mesh = bpy.data.meshes.new(out_name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(out_name, mesh)
    link_exclusively(obj, col)
    obj.hide_render = True
    obj.hide_viewport = True
    return obj, {
        "source": str(blend_path),
        "z_shift": z_shift,
        "included_mesh_count": len(included_objs),
        "excluded_backdrop_cards": excluded_objs,
    }


# =============================================================================
# 2. DUAL BVH AUDIT (SHELL vs SHELL + SHELL vs ALL 5 INDOORS)
# =============================================================================
def _world_bvh(obj: bpy.types.Object, shrink_m: float = 0.0) -> tuple[BVHTree, Vector, Vector, int]:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    bm.normal_update()
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    bmin = Vector((min(xs), min(ys), min(zs)))
    bmax = Vector((max(xs), max(ys), max(zs)))
    dims = bmax - bmin
    if shrink_m > 0.0:
        min_d = min(dims.x, dims.y, dims.z)
        safe = min(shrink_m, 0.22 * min_d)
        if safe > 1e-6:
            for v in bm.verts:
                v.co -= v.normal * safe
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    tris = len(bm.faces)
    tree = BVHTree.FromBMesh(bm, epsilon=0.0)
    bm.free()
    return tree, bmin, bmax, tris


def _aabb_hit(a0: Vector, a1: Vector, b0: Vector, b1: Vector, pad: float = 0.002) -> bool:
    return (
        a0.x <= b1.x + pad and a1.x >= b0.x - pad
        and a0.y <= b1.y + pad and a1.y >= b0.y - pad
        and a0.z <= b1.z + pad and a1.z >= b0.z - pad
    )


def run_step3_dual_bvh_audit(
    shell_col: bpy.types.Collection,
    ref_objs: dict[str, bpy.types.Object],
    ref_meta: dict,
    shell_meta: dict,
) -> dict:
    bpy.context.view_layer.update()
    shell_objs = sorted([o for o in shell_col.objects if o.type == "MESH"], key=lambda o: o.name)

    # Precompute both 4 mm tolerance trees (shrink 2 mm per side) AND strict 0 mm zero-shrink trees!
    trees_4mm = {o.name: _world_bvh(o, shrink_m=0.002) for o in shell_objs}
    trees_0mm = {o.name: _world_bvh(o, shrink_m=0.0) for o in shell_objs}

    # Shell global AABB (separating main envelope vs sealed-room 8 mm exterior skins)
    main_xs, main_ys, main_zs = [], [], []
    all_xs, all_ys, all_zs = [], [], []
    skin_objs = []
    for o in shell_objs:
        _, b0, b1, _ = trees_0mm[o.name]
        all_xs += [b0.x, b1.x]
        all_ys += [b0.y, b1.y]
        all_zs += [b0.z, b1.z]
        if "Skin" in o.name:
            skin_objs.append(o.name)
        elif "Loft" not in o.name and "CorrPier" not in o.name:
            main_xs += [b0.x, b1.x]
            main_ys += [b0.y, b1.y]
            main_zs += [b0.z, b1.z]

    # 1. Shell vs Shell
    svs_4mm = []
    svs_0mm = []
    for i in range(len(shell_objs)):
        oa = shell_objs[i]
        ta4, a0, a1, _ = trees_4mm[oa.name]
        ta0, _, _, _ = trees_0mm[oa.name]
        for j in range(i + 1, len(shell_objs)):
            ob = shell_objs[j]
            tb4, b0, b1, _ = trees_4mm[ob.name]
            if not _aabb_hit(a0, a1, b0, b1):
                continue
            ov4 = ta4.overlap(tb4)
            if ov4:
                svs_4mm.append({"obj_a": oa.name, "obj_b": ob.name, "overlap_tri_pairs": len(ov4)})
            tb0, _, _, _ = trees_0mm[ob.name]
            ov0 = ta0.overlap(tb0)
            if ov0:
                svs_0mm.append({"obj_a": oa.name, "obj_b": ob.name, "overlap_tri_pairs": len(ov0)})

    # 2. Shell vs each of the 5 indoor references (0010, P2.1, 0551 mesh + shaft, store_1f, store_3f)
    indoor_results = {}
    total_indoor_4mm = 0
    total_indoor_0mm = 0
    for key, robj in ref_objs.items():
        tr, r0, r1, rtris = _world_bvh(robj, shrink_m=0.0)
        hits_4mm = []
        hits_0mm = []
        for o in shell_objs:
            to4, a0, a1, _ = trees_4mm[o.name]
            if not _aabb_hit(a0, a1, r0, r1):
                continue
            ov4 = to4.overlap(tr)
            if ov4:
                hits_4mm.append({"ext_obj": o.name, "ref_obj": robj.name, "overlap_tri_pairs": len(ov4)})
            to0, _, _, _ = trees_0mm[o.name]
            ov0 = to0.overlap(tr)
            if ov0:
                hits_0mm.append({"ext_obj": o.name, "ref_obj": robj.name, "overlap_tri_pairs": len(ov0)})
        total_indoor_4mm += len(hits_4mm)
        total_indoor_0mm += len(hits_0mm)
        indoor_results[key] = {
            "ref_object": robj.name,
            "ref_tris": rtris,
            "ref_bbox_min": [round(r0.x, 4), round(r0.y, 4), round(r0.z, 4)],
            "ref_bbox_max": [round(r1.x, 4), round(r1.y, 4), round(r1.z, 4)],
            "overlaps_gt4mm_count": len(hits_4mm),
            "overlaps_gt4mm": hits_4mm,
            "overlaps_strict0mm_count": len(hits_0mm),
            "overlaps_strict0mm": hits_0mm,
            "meta": ref_meta.get(key, {}),
        }

    # 3. Verify true recess backplates exist & measure exact recess depth from outer wall
    recess_objs = [o for o in shell_objs if "_RecessBack" in o.name]
    recess_depths_cm = []
    sealed_recess_depths_cm = []
    for ro in recess_objs:
        _, b0, b1, _ = trees_0mm[ro.name]
        if "North" in ro.name or "LoftNorth" in ro.name:
            y_ref = C.Y0_3F if "LoftNorth" in ro.name else C.Y_N
            d_cm = round((y_ref - b1.y) * 100.0, 2)
        elif "South" in ro.name:
            d_cm = round((b0.y - C.Y_S) * 100.0, 2)
        elif "West" in ro.name:
            d_cm = round((b0.x - C.X_W) * 100.0, 2)
        elif "East" in ro.name:
            d_cm = round((C.X_E - b1.x) * 100.0, 2)
        else:
            d_cm = -1.0
        entry = {"obj": ro.name, "recess_cm": d_cm}
        if any(tag in ro.name for tag in ("P21Win", "Store1FWin", "Store3FWin", "Store3FDoor")):
            sealed_recess_depths_cm.append(entry)
        else:
            recess_depths_cm.append(entry)

    all_pass = (len(svs_4mm) == 0) and (total_indoor_4mm == 0)
    return {
        "stage": "Step 3 (Gate 1-A): Main Structural Shell + v40 True Openings",
        "overall_dual_bvh_pass": all_pass,
        "strict_0mm_zero_overlap": (len(svs_0mm) == 0) and (total_indoor_0mm == 0),
        "shell_summary": shell_meta,
        "measured_main_shell_bbox_m": {
            "x_range": [round(min(main_xs), 4), round(max(main_xs), 4)],
            "y_range": [round(min(main_ys), 4), round(max(main_ys), 4)],
            "z_range": [round(min(main_zs), 4), round(max(main_zs), 4)],
            "width_x": round(max(main_xs) - min(main_xs), 4),
            "depth_y": round(max(main_ys) - min(main_ys), 4),
            "height_z_above_0": round(max(main_zs), 4),
        },
        "measured_all_shell_bbox_m": {
            "x_range": [round(min(all_xs), 4), round(max(all_xs), 4)],
            "y_range": [round(min(all_ys), 4), round(max(all_ys), 4)],
            "z_range": [round(min(all_zs), 4), round(max(all_zs), 4)],
        },
        "sealed_room_exterior_skin_objects": skin_objs,
        "shell_vs_shell": {
            "overlaps_gt4mm_count": len(svs_4mm),
            "overlaps_gt4mm": svs_4mm,
            "overlaps_strict0mm_count": len(svs_0mm),
            "overlaps_strict0mm": svs_0mm,
        },
        "shell_vs_5_indoors": indoor_results,
        "total_indoor_overlaps_gt4mm": total_indoor_4mm,
        "total_indoor_overlaps_strict0mm": total_indoor_0mm,
        "recess_depth_verification": {
            "standard_10cm_backplate_count": len(recess_depths_cm),
            "standard_min_cm": min(r["recess_cm"] for r in recess_depths_cm) if recess_depths_cm else 0.0,
            "standard_max_cm": max(r["recess_cm"] for r in recess_depths_cm) if recess_depths_cm else 0.0,
            "sealed_room_pocket_backplate_count": len(sealed_recess_depths_cm),
            "sealed_room_entries": sealed_recess_depths_cm,
            "standard_entries": recess_depths_cm,
        },
    }


# =============================================================================
# 3. CLAY STUDIO LIGHTING & ORTHOGRAPHIC / ISOMETRIC / X-RAY RENDERING
# =============================================================================
def _setup_clay_render_rig(col_lights: bpy.types.Collection, col_ground: bpy.types.Collection, pal: dict) -> None:
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 32
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 1
    sc.cycles.transparent_max_bounces = 8
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.0

    # Clean neutral light-grey sky world
    world = bpy.data.worlds.new("ClayWorld")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.76, 0.80, 0.86, 1.0)
    bg.inputs["Strength"].default_value = 0.72
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Dual soft directional studio suns so all 4 elevations & 10 cm reveals cast crisp readable shadows
    for name, rot_deg, energy, color in [
        ("ClaySun_NW", (48.0, 12.0, -135.0), 2.4, (1.00, 0.98, 0.95)),
        ("ClaySun_SE", (52.0, -10.0, 42.0), 1.45, (0.90, 0.94, 1.00)),
    ]:
        ld = bpy.data.lights.new(name, type="SUN")
        ld.energy = energy
        ld.color = color
        ld.angle = math.radians(3.5)
        lo = bpy.data.objects.new(name, ld)
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        link_exclusively(lo, col_lights)

    # Neutral ground plane strictly below building base Z = -0.085 (zero BVH clash)
    add_box("Clay_GroundPlane", (-30.0, -35.0, -0.140), (35.0, 30.0, -0.085), pal["clay_ground"], col_ground)


def _make_ortho_cam(
    col: bpy.types.Collection,
    name: str,
    loc: tuple[float, float, float],
    target: tuple[float, float, float],
    ortho_scale: float,
) -> bpy.types.Object:
    cd = bpy.data.cameras.new(name)
    cd.type = "ORTHO"
    cd.ortho_scale = ortho_scale
    cd.clip_start = 0.1
    cd.clip_end = 200.0
    cam = bpy.data.objects.new(name, cd)
    link_exclusively(cam, col)
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return cam


def _make_persp_cam(
    col: bpy.types.Collection,
    name: str,
    loc: tuple[float, float, float],
    target: tuple[float, float, float] | None = None,
    rot_deg: tuple[float, float, float] | None = None,
    lens: float = 35.0,
    shift_x: float = 0.0,
    shift_y: float = 0.0,
) -> bpy.types.Object:
    cd = bpy.data.cameras.new(name)
    cd.type = "PERSP"
    cd.lens = lens
    cd.sensor_width = CAM_HERO_SENSOR_W
    cd.sensor_fit = "AUTO"
    cd.shift_x = shift_x
    cd.shift_y = shift_y
    cd.clip_start = 0.05
    cd.clip_end = 300.0
    cam = bpy.data.objects.new(name, cd)
    cam.rotation_mode = "XYZ"
    link_exclusively(cam, col)
    cam.location = Vector(loc)
    if target is not None:
        cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    elif rot_deg is not None:
        cam.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    return cam


def _render_cam(cam: bpy.types.Object, out_path: Path, res_x: int, res_y: int) -> None:
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0

    col_shell = ensure_collection("Shell_Static")
    col_ref = ensure_collection("Audit_Reference")
    col_cams = ensure_collection("Cameras_Audit")
    col_lights = ensure_collection("Clay_Lights")
    col_ground = ensure_collection("Clay_Ground")

    pal = build_clay_palette()
    shell_meta = build_v40_shell_gate1a(pal, col_shell)

    # Import all 5 indoor references for Joint Dual BVH Audit
    chk0010, meta0010 = _import_check_scsp_0010(col_ref, pal["ref_0010"])
    chkP21, metaP21 = _import_check_sealed_blend(P21_MEET_BLEND, "CheckP21_Meet2F", C.F2_FLOOR, col_ref, pal["ref_p21"])
    chk0551_mesh, chk0551_env, meta0551 = _import_check_scsp_0551(col_ref, pal["ref_0551"])
    chkStore1F, metaStore1F = _import_check_sealed_blend(STORE1F_BLEND, "CheckStore_1F", C.F1_FLOOR, col_ref, pal["ref_store1f"])
    chkStore3F, metaStore3F = _import_check_sealed_blend(STORE3F_BLEND, "CheckStore_3F", C.F3_FLOOR, col_ref, pal["ref_store3f"])

    ref_objs = {
        "0010_official": chk0010,
        "P21_meet2f": chkP21,
        "0551_stairwell_mesh": chk0551_mesh,
        "0551_shaft_envelope": chk0551_env,
        "store_1f": chkStore1F,
        "store_3f": chkStore3F,
    }
    ref_meta = {
        "0010_official": meta0010,
        "P21_meet2f": metaP21,
        "0551_stairwell_mesh": meta0551,
        "0551_shaft_envelope": {"bounds_m": "X[6.480,11.676] Y[-7.900,-4.680] Z[0.050,9.200]"},
        "store_1f": metaStore1F,
        "store_3f": metaStore3F,
    }

    audit = run_step3_dual_bvh_audit(col_shell, ref_objs, ref_meta, shell_meta)

    STEP3_OUT_DIR.mkdir(parents=True, exist_ok=True)
    audit_path = STEP3_OUT_DIR / "step3_gate1a_audit.json"
    audit_path.write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")

    # Setup lighting & cameras (including frozen Step 2 CAM_VERIFY_00018 + 4 ortho elevations + 2 iso)
    _setup_clay_render_rig(col_lights, col_ground, pal)
    cx = 0.5 * (C.X_W + C.X_E)       # +4.4035
    cy = 0.5 * (C.Y_S + C.Y0_3F)     # -4.113
    cz = 4.650

    cam_verify = _make_persp_cam(
        col_cams,
        "Cam_Verify_00018",
        loc=CAM_HERO_LOC,
        rot_deg=CAM_HERO_ROT_DEG,
        lens=CAM_HERO_LENS,
        shift_x=CAM_HERO_SHIFT_X,
        shift_y=CAM_HERO_SHIFT_Y,
    )
    cam_n = _make_ortho_cam(col_cams, "Cam_Elev_North", (cx, 32.0, cz), (cx, 0.0, cz), ortho_scale=18.2)
    cam_s = _make_ortho_cam(col_cams, "Cam_Elev_South", (cx, -40.0, cz), (cx, 0.0, cz), ortho_scale=18.2)
    cam_w = _make_ortho_cam(col_cams, "Cam_Elev_West", (-32.0, cy, cz), (0.0, cy, cz), ortho_scale=22.4)
    cam_e = _make_ortho_cam(col_cams, "Cam_Elev_East", (40.0, cy, cz), (0.0, cy, cz), ortho_scale=22.4)
    cam_iso_nw = _make_persp_cam(col_cams, "Cam_Iso_NW", (-16.5, 19.5, 11.8), (3.8, -3.5, 4.2), lens=36.0)
    cam_iso_se = _make_persp_cam(col_cams, "Cam_Iso_SE", (26.5, -27.5, 12.2), (4.2, -4.5, 4.4), lens=36.0)

    sc.camera = cam_verify
    GATE1A_BLEND_OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(GATE1A_BLEND_OUT))

    # Render 4 elevations + 2 isometrics (pure clay shell, Audit_Reference hidden!)
    _render_cam(cam_n, STEP3_OUT_DIR / "step3_elev_north.png", 1200, 800)
    _render_cam(cam_w, STEP3_OUT_DIR / "step3_elev_west.png", 1200, 800)
    _render_cam(cam_e, STEP3_OUT_DIR / "step3_elev_east.png", 1200, 800)
    _render_cam(cam_s, STEP3_OUT_DIR / "step3_elev_south.png", 1200, 800)
    _render_cam(cam_iso_nw, STEP3_OUT_DIR / "step3_iso_nw.png", 1200, 800)
    _render_cam(cam_iso_se, STEP3_OUT_DIR / "step3_iso_se.png", 1200, 800)

    # Render X-Ray Joint 5-Indoor Fit Check (semi-transparent shell + colored 5 indoor reference meshes!)
    saved_mats = {}
    for o in col_shell.objects:
        if o.type == "MESH":
            saved_mats[o.name] = list(o.data.materials)
            o.data.materials.clear()
            o.data.materials.append(pal["clay_xray_shell"])
    for key, robj in ref_objs.items():
        if key == "0551_shaft_envelope":
            continue  # show true 3D 0551 stairwell mesh, not solid box
        robj.hide_render = False
    _render_cam(cam_iso_nw, STEP3_OUT_DIR / "step3_xray_indoors.png", 1200, 800)

    # Print concise audit summary to stdout
    print("=" * 72)
    print(f"[Step 3 Gate 1-A] Saved: {GATE1A_BLEND_OUT}")
    print(f"[Step 3 Gate 1-A] Audit: {audit_path}")
    print(f"  Overall Dual BVH (>4mm) PASS : {audit['overall_dual_bvh_pass']}")
    print(f"  Strict 0mm Zero Overlap      : {audit['strict_0mm_zero_overlap']}")
    print(f"  Shell vs Shell (>4mm / 0mm)  : {audit['shell_vs_shell']['overlaps_gt4mm_count']} / {audit['shell_vs_shell']['overlaps_strict0mm_count']}")
    for k, v in audit["shell_vs_5_indoors"].items():
        print(f"  Shell vs {k:20s}: {v['overlaps_gt4mm_count']} (>4mm) | {v['overlaps_strict0mm_count']} (0mm) | tris={v['ref_tris']}")
    print(f"  Main BBox (m)                : {audit['measured_main_shell_bbox_m']}")
    rv = audit["recess_depth_verification"]
    print(f"  Recess Backplates (10cm std) : {rv['standard_10cm_backplate_count']} (min={rv['standard_min_cm']} cm, max={rv['standard_max_cm']} cm) + {rv['sealed_room_pocket_backplate_count']} sealed-room pockets")
    print("=" * 72)


if __name__ == "__main__":
    main()
