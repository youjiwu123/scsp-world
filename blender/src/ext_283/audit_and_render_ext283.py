"""P2.2 Dual BVH Audit + qa_ext283.md 13-Control-Point PnP & 3D Redline Audit + 4-State Cycles Renderer.

Runs inside Blender 4.5 (`blender --background --python audit_and_render_ext283.py`).
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SRC_ROOT = Path(__file__).resolve().parent.parent
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ext_283.coords import (
    C,
    CAM_HERO_LENS,
    CAM_HERO_LOC,
    CAM_HERO_RES,
    CAM_HERO_ROT_DEG,
    CAM_HERO_SENSOR_W,
    CAM_HERO_SHIFT_X,
    CAM_HERO_SHIFT_Y,
    CUSTOM_SIGN_NAMES,
    GAMEPLAY_ANCHORS,
    PNP_CONTROL_POINTS,
    RENDER_DIR,
    REPORT_JSON_PATH,
    SCENE_OUT_PATH,
    TEX_CUSTOM_DIR,
    TEX_OFFICIAL_DIR,
)
from ext_283.materials_ext283 import apply_time_of_day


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


def _world_bbox(obj: bpy.types.Object) -> tuple[Vector, Vector]:
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    return (
        Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))),
        Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts))),
    )


def _aabb_hit(a0: Vector, a1: Vector, b0: Vector, b1: Vector, pad: float = 0.002) -> bool:
    return (
        a0.x <= b1.x + pad and a1.x >= b0.x - pad
        and a0.y <= b1.y + pad and a1.y >= b0.y - pad
        and a0.z <= b1.z + pad and a1.z >= b0.z - pad
    )


def _project_pnp(cam_obj: bpy.types.Object, pt3d: tuple[float, float, float]) -> tuple[float, float]:
    """Analytical projection using live active Blender camera parameters (1136x640)."""
    W, H = CAM_HERO_RES
    loc = np.array(cam_obj.location, dtype=float)
    rx, ry, rz = cam_obj.rotation_euler.x, cam_obj.rotation_euler.y, cam_obj.rotation_euler.z
    lens = float(cam_obj.data.lens)
    sw = float(cam_obj.data.sensor_width)
    shx = float(cam_obj.data.shift_x)
    shy = float(cam_obj.data.shift_y)

    R_x = np.array([[1, 0, 0], [0, math.cos(rx), -math.sin(rx)], [0, math.sin(rx), math.cos(rx)]])
    R_y = np.array([[math.cos(ry), 0, math.sin(ry)], [0, 1, 0], [-math.sin(ry), 0, math.cos(ry)]])
    R_z = np.array([[math.cos(rz), -math.sin(rz), 0], [math.sin(rz), math.cos(rz), 0], [0, 0, 1]])
    R_c2w = R_z @ R_y @ R_x
    pc = (np.array(pt3d, dtype=float) - loc) @ R_c2w
    px = W * (0.5 + (pc[0] / -pc[2]) * (lens / sw) - shx)
    py = H * 0.5 - W * ((pc[1] / -pc[2]) * (lens / sw) - shy)
    return float(px), float(py)


def _project_dir(cam_obj: bpy.types.Object, direction: tuple[float, float, float]) -> tuple[float, float]:
    """Project infinite vanishing point along world direction vector."""
    W, H = CAM_HERO_RES
    rx, ry, rz = cam_obj.rotation_euler.x, cam_obj.rotation_euler.y, cam_obj.rotation_euler.z
    lens = float(cam_obj.data.lens)
    sw = float(cam_obj.data.sensor_width)
    shx = float(cam_obj.data.shift_x)
    shy = float(cam_obj.data.shift_y)

    R_x = np.array([[1, 0, 0], [0, math.cos(rx), -math.sin(rx)], [0, math.sin(rx), math.cos(rx)]])
    R_y = np.array([[math.cos(ry), 0, math.sin(ry)], [0, 1, 0], [-math.sin(ry), 0, math.cos(ry)]])
    R_z = np.array([[math.cos(rz), -math.sin(rz), 0], [math.sin(rz), math.cos(rz), 0], [0, 0, 1]])
    R_c2w = R_z @ R_y @ R_x
    pc = np.array(direction, dtype=float) @ R_c2w
    px = W * (0.5 + (pc[0] / -pc[2]) * (lens / sw) - shx)
    py = H * 0.5 - W * ((pc[1] / -pc[2]) * (lens / sw) - shy)
    return float(px), float(py)


def _run_3d_redlines_audit() -> dict:
    """Audit Redlines 1, 2, 3, 4(3D), 5, 6(3D), 8(3D) & Anti-Lazy geometry checks directly on live Blender scene."""
    sc = bpy.context.scene
    cam = bpy.data.objects["Cam_Ext_Hero_00018"]
    sc.camera = cam
    bpy.context.view_layer.update()

    # Redline 1: Camera hard parameter lock
    loc_err = max(abs(cam.location[i] - CAM_HERO_LOC[i]) for i in range(3))
    rot_deg = tuple(math.degrees(a) for a in cam.rotation_euler)
    rot_err = max(abs(rot_deg[i] - CAM_HERO_ROT_DEG[i]) for i in range(3))
    lens_err = abs(cam.data.lens - CAM_HERO_LENS)
    sw_ok = abs(cam.data.sensor_width - CAM_HERO_SENSOR_W) < 1e-4 and cam.data.sensor_fit == "AUTO"
    shx_err = abs(cam.data.shift_x - CAM_HERO_SHIFT_X)
    shy_err = abs(cam.data.shift_y - CAM_HERO_SHIFT_Y)
    rl1_pass = (loc_err <= 0.005) and (rot_err <= 0.02) and (lens_err <= 0.10) and sw_ok and (shx_err <= 0.001) and (shy_err <= 0.001)

    # Redline 2 & full 13-point PnP reprojection check
    pnp_rows = []
    max_err_all = 0.0
    max_err_283 = 0.0
    max_err_roof = 0.0
    for name, pt3d, obs2d in PNP_CONTROL_POINTS:
        px, py = _project_pnp(cam, pt3d)
        err = math.hypot(px - obs2d[0], py - obs2d[1])
        max_err_all = max(max_err_all, err)
        if name.startswith("283_"):
            max_err_283 = max(max_err_283, err)
        if name.startswith("Roof_"):
            max_err_roof = max(max_err_roof, err)
        pnp_rows.append({
            "name": name,
            "pred": [round(px, 2), round(py, 2)],
            "obs": [obs2d[0], obs2d[1]],
            "err_px": round(err, 2),
        })
    p283_tl = _project_pnp(cam, (C.WIN283_X1, C.Y_N, C.WIN283_Z1))
    p283_tr = _project_pnp(cam, (C.WIN283_X0, C.Y_N, C.WIN283_Z1))
    span_283_px = abs(p283_tr[0] - p283_tl[0])
    rl2_pass = (max_err_283 < 1.5) and (abs(span_283_px - 282.5) <= 1.0) and (max_err_all < 2.0)

    # Redline 3: Dual vanishing points
    vp_x = _project_dir(cam, (1.0, 0.0, 0.0))
    vp_y = _project_dir(cam, (0.0, -1.0, 0.0))
    rl3_pass = (
        (-7450.0 <= vp_x[0] <= -7180.0) and (477.5 <= vp_x[1] <= 480.5)
        and (1200.0 <= vp_y[0] <= 1220.0) and (477.5 <= vp_y[1] <= 480.5)
    )

    # Redline 4 (3D vertex confirmation on actual roof cornice mesh)
    cornice = bpy.data.objects.get("Ext_Roof_SteppedCornice")
    roof_verts_world = [cornice.matrix_world @ v.co for v in cornice.data.vertices] if cornice else []
    roof_targets = [C.ROOF_P1, C.ROOF_P2, C.ROOF_P3, C.ROOF_P4]
    roof_min_dists = []
    for t in roof_targets:
        tv = Vector(t)
        dmin = min((v - tv).length for v in roof_verts_world) if roof_verts_world else 99.0
        roof_min_dists.append(round(dmin, 4))
    rl4_3d_pass = (max_err_roof < 2.0) and all(d <= 0.035 for d in roof_min_dists)

    # Redline 5: 3F balcony 3 creases & 2F cream wall right margin
    par_n = bpy.data.objects.get("Ext_3F_ParN_00")
    par_ch = bpy.data.objects.get("Ext_3F_ParCh_00")
    b_e_x = _project_pnp(cam, (C.BOX3F_X1, C.BOX3F_Y1, C.BALC3F_CLAP_Z0))[0]
    b_c1_x = _project_pnp(cam, (C.BOX3F_CHAMF1[0], C.BOX3F_CHAMF1[1], C.BALC3F_CLAP_Z0))[0]
    b_c2_x = _project_pnp(cam, (C.BOX3F_CHAMF2[0], C.BOX3F_CHAMF2[1], C.BALC3F_CLAP_Z0))[0]
    cream_right_x = _project_pnp(cam, (C.WALL_2F_CREAM_W_X, C.Y_N, 4.90))[0]
    win283_right_x = _project_pnp(cam, (C.WIN283_X0, C.Y_N, 4.90))[0]
    cream_margin_px = cream_right_x - win283_right_x
    rl5_pass = (
        par_n is not None and par_ch is not None
        and abs(b_e_x - 583.5) <= 2.0
        and abs(b_c1_x - 700.5) <= 2.0
        and abs(b_c2_x - 785.0) <= 2.0
        and abs(cream_margin_px - 26.5) <= 3.0
    )

    # Redline 6 (3D geometry): 1F Pet Shop canopy height (19.5±1.5cm), mullion width (<=4cm, <=3px), zero outer transoms
    can_a = bpy.data.objects.get("Pet_FlatCanopy")
    can_b = bpy.data.objects.get("Pet_CanopyTopCap")
    can_z0 = _world_bbox(can_a)[0].z if can_a else 0.0
    can_z1 = _world_bbox(can_b)[1].z if can_b else 0.0
    can_h_m = can_z1 - can_z0
    can_py_top = _project_pnp(cam, (0.104, C.PET_CANOPY_Y1, can_z1))[1]
    can_py_bot = _project_pnp(cam, (0.104, C.PET_CANOPY_Y1, can_z0))[1]
    can_h_px = abs(can_py_bot - can_py_top)

    mull_widths_cm = []
    mull_widths_px = []
    for mname in ("Pet_Mull_MainE", "Pet_Mull_MainW", "Pet_Mull_SubW"):
        mo = bpy.data.objects.get(mname)
        if mo:
            b0, b1 = _world_bbox(mo)
            w_m = b1.x - b0.x
            mull_widths_cm.append(round(w_m * 100.0, 2))
            px0 = _project_pnp(cam, (b0.x, C.PET_FRAME_Y, 1.25))[0]
            px1 = _project_pnp(cam, (b1.x, C.PET_FRAME_Y, 1.25))[0]
            mull_widths_px.append(round(abs(px0 - px1), 2))
    tr_o = bpy.data.objects.get("Pet_Transom_CenterOnly")
    tr_ok = False
    if tr_o:
        tb0, tb1 = _world_bbox(tr_o)
        tr_ok = (tb0.x >= C.PET_MULL_MAIN_W - 0.002) and (tb1.x <= C.PET_MULL_MAIN_E + 0.002)
    rl6_3d_pass = (
        abs(can_h_m - 0.195) <= 0.015
        and abs(can_h_px - 13.5) <= 2.0
        and len(mull_widths_cm) == 3
        and max(mull_widths_cm) <= 4.0
        and max(mull_widths_px) <= 3.0
        and tr_ok
    )

    # Redline 8 (3D geometry): Lightbox rotation & top height
    lb = bpy.data.objects.get("Prop_PetShop_StandSign")
    lb_rot_deg = round(math.degrees(lb.rotation_euler.z), 2) if lb else 0.0
    lb_top_z = round(_world_bbox(lb)[1].z, 4) if lb else 9.9
    lb_top_py = round(_project_pnp(cam, (C.LIGHTBOX_CENTER[0], C.LIGHTBOX_CENTER[1], lb_top_z))[1], 2)
    rl8_3d_pass = (abs(lb_rot_deg - 35.0) <= 3.0) and (lb_top_z <= 1.27) and (lb_top_py >= 508.0)

    # Anti-lazy checks (no west white box, >= 320 3D ivy leaves)
    no_west_box = bpy.data.objects.get("Surr_AlleyWest_Bldg") is None
    ivy_obj = bpy.data.objects.get("Foliage_2F_Ivy3D")
    ivy_leaves = int(ivy_obj.get("ivy_leaf_count", 0)) if ivy_obj else 0

    # R5 Zero-Blindspot Hard 3D Gates (qa_ext283_r5.md Part 1.3)
    # 1. 2F West Window vertical span: bottom sill Z <= 4.00m, py >= 325px at Y=3.18, visible height >= 58px
    w2f_glass = bpy.data.objects.get("Win2F_WestLong_Glass")
    if w2f_glass is not None:
        wb0, wb1 = _world_bbox(w2f_glass)
        w2f_x = 0.5 * (wb0.x + wb1.x)
        w2f_z0, w2f_z1 = float(wb0.z), float(wb1.z)
        _, w2f_py_top = _project_pnp(cam, (w2f_x, 3.18, w2f_z1))
        _, w2f_py_bot = _project_pnp(cam, (w2f_x, 3.18, w2f_z0))
        w2f_h_px = w2f_py_bot - w2f_py_top
        r5_w2f_pass = (w2f_z0 <= 4.000 + 1e-4) and (w2f_py_bot >= 325.0) and (w2f_h_px >= 58.0)
    else:
        w2f_z0, w2f_z1, w2f_py_top, w2f_py_bot, w2f_h_px, r5_w2f_pass = 9.9, 9.9, 0.0, 0.0, 0.0, False

    # 2. Street Bollards top elevation: y_top <= 544px, x in [1010..1110]
    bollard_objs = sorted(
        [o for o in bpy.data.objects if o.type == "MESH" and (o.name.startswith("Prop_AlleyBollard_") or o.name.startswith("Street_Bollard_"))],
        key=lambda o: o.name,
    )
    bollard_rows = []
    r5_bollards_pass = len(bollard_objs) >= 2
    for bo in bollard_objs:
        bb0, bb1 = _world_bbox(bo)
        bcx, bcy = 0.5 * (bb0.x + bb1.x), 0.5 * (bb0.y + bb1.y)
        bpx, bpy_top = _project_pnp(cam, (bcx, bcy, float(bb1.z)))
        ok_b = (bpy_top <= 544.0) and (1010.0 <= bpx <= 1110.0)
        if not ok_b:
            r5_bollards_pass = False
        bollard_rows.append({"name": bo.name, "x_px": round(bpx, 2), "y_top_px": round(bpy_top, 2), "top_z_m": round(float(bb1.z), 4), "pass": ok_b})

    # 3. Cleaning Fascia sign top edge y <= 410px
    cl_box = bpy.data.objects.get("Clean_FasciaLightbox_Box")
    if cl_box is not None:
        cb0, cb1 = _world_bbox(cl_box)
        _, cl_y_top = _project_pnp(cam, (0.5 * (cb0.x + cb1.x), float(cb1.y), float(cb1.z)))
        r5_clean_top_pass = cl_y_top <= 410.0
    else:
        cl_y_top, r5_clean_top_pass = 999.0, False

    # 4. corner_wide 3D completeness: physical benches at ANC_Street_Bench01/02 + subdivided Surr_EastNeighbor_Bldg
    bench_objs = sorted(
        [o for o in bpy.data.objects if o.type == "MESH" and ("parkbench" in o.name.lower() or "street_bench" in o.name.lower())],
        key=lambda o: o.name,
    )
    bench_bboxes = [(o.name, _world_bbox(o)) for o in bench_objs]
    anc_bench_hits = {}
    for aname, ax, ay in (("ANC_Street_Bench01", 5.0, 5.95), ("ANC_Street_Bench02", 5.7, 5.95)):
        hit = False
        for _, (b0, b1) in bench_bboxes:
            if (b0.x - 0.15 <= ax <= b1.x + 0.15) and (b0.y - 0.25 <= ay <= b1.y + 0.25) and (b0.z <= 0.025):
                hit = True
                break
        anc_bench_hits[aname] = hit
    east_nbr_objs = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Surr_EastNeighbor")]
    east_nbr_polys = sum(len(o.data.polygons) for o in east_nbr_objs)
    east_nbr_mats = sorted({m.name for o in east_nbr_objs for m in o.data.materials if m is not None})
    east_nbr_has_glass = any("glass" in o.name.lower() for o in east_nbr_objs)
    r5_corner_3d_pass = (
        len(bench_objs) >= 2
        and all(anc_bench_hits.values())
        and east_nbr_polys >= 120
        and len(east_nbr_mats) >= 3
        and east_nbr_has_glass
    )

    return {
        "redline_1_camera": {
            "pass": rl1_pass,
            "loc_err_m": round(loc_err, 5),
            "rot_deg": [round(a, 3) for a in rot_deg],
            "lens_mm": round(cam.data.lens, 3),
            "shift_xy": [round(cam.data.shift_x, 4), round(cam.data.shift_y, 4)],
        },
        "redline_2_win283_pnp": {
            "pass": rl2_pass,
            "max_err_283_px": round(max_err_283, 2),
            "max_err_all13_px": round(max_err_all, 2),
            "span_283_px": round(span_283_px, 2),
            "control_points_13": pnp_rows,
        },
        "redline_3_vanishing_points": {
            "pass": rl3_pass,
            "vp_plus_x": [round(vp_x[0], 2), round(vp_x[1], 2)],
            "vp_minus_y": [round(vp_y[0], 2), round(vp_y[1], 2)],
        },
        "redline_4_roof_3d": {
            "pass": rl4_3d_pass,
            "max_err_roof_px": round(max_err_roof, 2),
            "mesh_vert_min_dists_m": roof_min_dists,
        },
        "redline_5_balcony_and_margin": {
            "pass": rl5_pass,
            "balc_crease_xs_px": [round(b_e_x, 2), round(b_c1_x, 2), round(b_c2_x, 2)],
            "cream_wall_right_margin_px": round(cream_margin_px, 2),
        },
        "redline_6_petshop_3d": {
            "pass": rl6_3d_pass,
            "canopy_h_cm": round(can_h_m * 100.0, 2),
            "canopy_h_px": round(can_h_px, 2),
            "mull_widths_cm": mull_widths_cm,
            "mull_widths_px": mull_widths_px,
            "center_only_transom_ok": tr_ok,
        },
        "redline_8_lightbox_3d": {
            "pass": rl8_3d_pass,
            "rot_z_deg": lb_rot_deg,
            "top_z_m": lb_top_z,
            "top_py_px": lb_top_py,
        },
        "anti_lazy_checks": {
            "west_white_box_deleted": no_west_box,
            "ivy_3d_leaf_count": ivy_leaves,
            "pass": no_west_box and ivy_leaves >= 320,
        },
        "r5_2f_west_win_span": {
            "pass": r5_w2f_pass,
            "glass_z0_m": round(w2f_z0, 4),
            "glass_z1_m": round(w2f_z1, 4),
            "py_top_at_y318": round(w2f_py_top, 2),
            "py_bot_at_y318": round(w2f_py_bot, 2),
            "vis_height_px": round(w2f_h_px, 2),
        },
        "r5_bollards_top": {
            "pass": r5_bollards_pass,
            "bollards": bollard_rows,
        },
        "r5_cleaning_sign_top": {
            "pass": r5_clean_top_pass,
            "top_y_px": round(cl_y_top, 2),
        },
        "r5_corner_wide_3d": {
            "pass": r5_corner_3d_pass,
            "bench_objects": [o.name for o in bench_objs],
            "anchor_bench_hits": anc_bench_hits,
            "east_neighbor_polys": east_nbr_polys,
            "east_neighbor_materials": east_nbr_mats,
            "east_neighbor_has_glass": east_nbr_has_glass,
        },
    }


def run_ext283_dual_audit() -> dict:
    """Execute full Gate 2 Dual BVH + Anti-Intrusion + Asset Hygiene + 3D Redlines Audit."""
    bpy.context.view_layer.update()

    shell_col = bpy.data.collections["Shell_Static"]
    street_col = bpy.data.collections["Street_And_Foliage"]
    anc_col = bpy.data.collections["Anchors_Gameplay"]
    official_col = bpy.data.collections["Props_Official"]

    shell_objs = sorted([o for o in shell_col.objects if o.type == "MESH"], key=lambda o: o.name)
    shell_trees_4mm: dict[str, tuple[BVHTree, Vector, Vector, int]] = {}
    for o in shell_objs:
        shell_trees_4mm[o.name] = _world_bvh(o, shrink_m=0.002)

    # 1. Shell vs Shell (>4mm)
    shell_vs_shell = []
    for i in range(len(shell_objs)):
        oa = shell_objs[i]
        ta, a0, a1, _ = shell_trees_4mm[oa.name]
        for j in range(i + 1, len(shell_objs)):
            ob = shell_objs[j]
            tb, b0, b1, _ = shell_trees_4mm[ob.name]
            if not _aabb_hit(a0, a1, b0, b1):
                continue
            ov = ta.overlap(tb)
            if ov:
                shell_vs_shell.append({"obj_a": oa.name, "obj_b": ob.name, "overlap_tri_pairs": len(ov)})

    # 2. Structural Shell vs Read-Only SCSP 0010 True Mesh (>4mm)
    chk10 = bpy.data.objects.get("CheckSCSP_0010")
    ext_vs_scsp0010 = []
    scsp0010_tris = 0
    if chk10 is not None:
        t10, min10, max10, scsp0010_tris = _world_bvh(chk10, shrink_m=0.0)
        for o in shell_objs:
            to, a0, a1, _ = shell_trees_4mm[o.name]
            if not _aabb_hit(a0, a1, min10, max10):
                continue
            ov = to.overlap(t10)
            if ov:
                ext_vs_scsp0010.append({"ext_obj": o.name, "ref_obj": "CheckSCSP_0010", "overlap_tri_pairs": len(ov)})

    # 3. Structural Shell vs Read-Only P2.1 Meet2F Shell_Static True Mesh (>4mm)
    chk21 = bpy.data.objects.get("CheckP21_Meet2F_Shell")
    ext_vs_p21 = []
    p21_tris = 0
    if chk21 is not None:
        t21, min21, max21, p21_tris = _world_bvh(chk21, shrink_m=0.0)
        for o in shell_objs:
            to, a0, a1, _ = shell_trees_4mm[o.name]
            if not _aabb_hit(a0, a1, min21, max21):
                continue
            ov = to.overlap(t21)
            if ov:
                ext_vs_p21.append({"ext_obj": o.name, "ref_obj": "CheckP21_Meet2F_Shell", "overlap_tri_pairs": len(ov)})

    # 4. Tree Intrusion Audit (Y >= 4.30m for Tree_1/2, X <= -4.80m for Tree_R1/R2, AND 0 BVH vs Shell!)
    tree_intrusions = []
    tree_bounds = {}
    for o in sorted(street_col.objects, key=lambda x: x.name):
        if o.type == "MESH" and o.name.startswith("Foliage_Tree_"):
            t_tr, bmin, bmax, n_tr = _world_bvh(o, shrink_m=0.0)
            tree_bounds[o.name] = {
                "min_xyz": [round(float(c), 4) for c in bmin],
                "max_xyz": [round(float(c), 4) for c in bmax],
                "tris": n_tr,
            }
            if ("Tree_1" in o.name or "Tree_2" in o.name) and bmin.y < C.TREE_SOUTH_LIMIT_Y - 1e-4:
                tree_intrusions.append({"tree_obj": o.name, "reason": f"min_y={bmin.y:.4f} < {C.TREE_SOUTH_LIMIT_Y}"})
            if ("Tree_R1" in o.name or "Tree_R2" in o.name or "Tree_3" in o.name) and bmax.x > -4.800 + 1e-4:
                tree_intrusions.append({"tree_obj": o.name, "reason": f"max_x={bmax.x:.4f} > -4.800"})
            for so in shell_objs:
                ts, s0, s1, _ = shell_trees_4mm[so.name]
                if _aabb_hit(bmin, bmax, s0, s1) and t_tr.overlap(ts):
                    tree_intrusions.append({"tree_obj": o.name, "reason": f"bvh_overlap_with_{so.name}"})

    # 5. Glass & Opaque Material Hygiene Audit
    opaque_glass_violations = []
    glass_objects = []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.name.startswith("Check"):
            continue
        is_glass_obj = "glass" in o.name.lower()
        if is_glass_obj:
            glass_objects.append(o.name)
        for mat in o.data.materials:
            if mat is None:
                continue
            if "glass" in mat.name.lower() and not is_glass_obj:
                opaque_glass_violations.append({"obj": o.name, "mat": mat.name})

    # 6. Mandatory Assets & 6 Gameplay Anchor Groups Audit
    anc_objs = sorted([o for o in anc_col.objects if o.type == "EMPTY"], key=lambda o: o.name)
    expected_anc_names = sorted([a[0] for a in GAMEPLAY_ANCHORS])
    actual_anc_names = [a.name for a in anc_objs]
    anchors_ok = (actual_anc_names == expected_anc_names)

    official_meshes = sorted([o.name for o in official_col.objects if o.type == "MESH"])
    t_win_ok = (TEX_OFFICIAL_DIR / "T_office_Window.png").exists()
    custom_signs_ok = all((TEX_CUSTOM_DIR / cn).exists() for cn in CUSTOM_SIGN_NAMES)

    # 7. 3D Redlines Audit (qa_ext283.md §5!)
    rl_3d = _run_3d_redlines_audit()
    all_3d_redlines_pass = all(v["pass"] for v in rl_3d.values())

    tex_info = json.loads(bpy.context.scene.get("ext283_tex_info", "{}"))
    total_tris = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("Check"))
    all_bvh_pass = (
        len(shell_vs_shell) == 0
        and len(ext_vs_scsp0010) == 0
        and len(ext_vs_p21) == 0
        and len(tree_intrusions) == 0
        and len(opaque_glass_violations) == 0
        and anchors_ok
        and t_win_ok
        and custom_signs_ok
        and len(official_meshes) >= 8
        and all_3d_redlines_pass
    )

    report = {
        "scene": str(SCENE_OUT_PATH),
        "coordinate_system": "qa_ext283.md PnP Locked (+X=East, +Y=North, +Z=Up, Cam=104.51mm shift=(+0.8077,+0.1400))",
        "tolerance_mm": 4.0,
        "summary": {
            "shell_mesh_count": len(shell_objs),
            "official_fbx_prop_count": len(official_meshes),
            "glass_separate_objects_count": len(glass_objects),
            "gameplay_anchor_empties_count": len(anc_objs),
            "total_ext283_polys": total_tris,
            "check_scsp_0010_tris": scsp0010_tris,
            "check_p21_meet2f_tris": p21_tris,
            "shell_vs_shell_overlaps_gt_4mm": len(shell_vs_shell),
            "ext_vs_scsp0010_overlaps_gt_4mm": len(ext_vs_scsp0010),
            "ext_vs_p21_meet2f_overlaps_gt_4mm": len(ext_vs_p21),
            "tree_intrusions": len(tree_intrusions),
            "opaque_material_glass_name_violations": len(opaque_glass_violations),
            "official_T_office_Window_reused": t_win_ok,
            "all_7_custom_signs_bound": custom_signs_ok,
            "all_6_anchor_groups_present": anchors_ok,
            "all_3d_redlines_passed": all_3d_redlines_pass,
            "all_geometry_checks_passed": all_bvh_pass,
        },
        "redlines_3d": rl_3d,
        "shell_vs_shell_overlaps": shell_vs_shell,
        "ext_vs_scsp0010_overlaps": ext_vs_scsp0010,
        "ext_vs_p21_meet2f_overlaps": ext_vs_p21,
        "tree_bounds": tree_bounds,
        "tree_intrusions_detail": tree_intrusions,
        "opaque_glass_violations": opaque_glass_violations,
        "official_fbx_props_placed": official_meshes,
        "micro_weathering_stats": tex_info.get("micro_weathering_stats", []),
        "gameplay_anchors": [
            {
                "name": a.name,
                "location_xyz": [round(float(c), 4) for c in a.location],
                "yaw_deg": round(math.degrees(a.rotation_euler.z), 2),
            }
            for a in anc_objs
        ],
    }

    REPORT_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    with REPORT_JSON_PATH.open("w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    with (RENDER_DIR / "gate2_ext283_audit_report.json").open("w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(
        f"[Ext283 Audit] shell-shell={len(shell_vs_shell)}, vs_0010={len(ext_vs_scsp0010)}, "
        f"vs_P21={len(ext_vs_p21)}, tree_intrusions={len(tree_intrusions)}, "
        f"glass_violations={len(opaque_glass_violations)}, 3d_redlines={all_3d_redlines_pass}, "
        f"PASS={all_bvh_pass}"
    )
    for k, v in rl_3d.items():
        print(f"  [3D {k}] pass={v['pass']} | { {kk: vv for kk, vv in v.items() if kk not in ('pass', 'control_points_13')} }")
    for tag, lst in (
        ("SHELL_OV", shell_vs_shell),
        ("0010_OV", ext_vs_scsp0010),
        ("P21_OV", ext_vs_p21),
        ("TREE_INTR", tree_intrusions),
        ("GLASS_VIOL", opaque_glass_violations),
    ):
        for item in lst[:15]:
            print(f"  [{tag}] {item}")
    return report


def configure_cycles(res_x: int = 1136, res_y: int = 640, samples: int = 72) -> None:
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"

    prefs = bpy.context.preferences.addons["cycles"].preferences
    dtypes = [d[0] for d in prefs.get_device_types(bpy.context)]
    if "HIP" in dtypes:
        prefs.compute_device_type = "HIP"
        prefs.get_devices()
        for dev in prefs.devices:
            dev.use = (dev.type == "HIP")
        sc.cycles.device = "GPU"
    elif "OPTIX" in dtypes or "CUDA" in dtypes:
        dtype = "OPTIX" if "OPTIX" in dtypes else "CUDA"
        prefs.compute_device_type = dtype
        prefs.get_devices()
        for dev in prefs.devices:
            dev.use = (dev.type == dtype)
        sc.cycles.device = "GPU"
    else:
        sc.cycles.device = "CPU"

    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.015
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 3
    sc.cycles.transparent_max_bounces = 20


def _compute_uv1_fill_pct(target_objs: list[bpy.types.Object]) -> float:
    """Compute exact UV1 ('LightmapUV') packed polygon area coverage percentage in [0,1]^2."""
    total_area = 0.0
    for ob in target_objs:
        me = ob.data
        uv_layer = me.uv_layers.get("LightmapUV")
        if uv_layer is None:
            continue
        uv_data = uv_layer.data
        for poly in me.polygons:
            if poly.loop_total < 3:
                continue
            pts = [uv_data[li].uv for li in poly.loop_indices]
            p0 = pts[0]
            for k in range(1, len(pts) - 1):
                a, b = pts[k] - p0, pts[k + 1] - p0
                total_area += 0.5 * abs(a.x * b.y - a.y * b.x)
    return min(100.0, total_area * 100.0)


def bake_empty_shell_lightmap_2k() -> dict:
    """Bake 2K pure architectural empty-shell UV1 lightmap (`T_Ext283_Shell_Lightmap_2K.png`) with props/foliage hidden.

    R5 Hard Gate (qa_ext283_r5.md Part 1.1):
    - Passes exterior Hero 00018 directional SUN `ExtSun_Hero00018` into `bake_room_ao(..., area_lights=...)`
      so the `G` channel bakes genuine architectural overhang/balcony/canopy solar shadow ratios (never dead-white 255).
    - Enforces hard channel & UV-fill assertions:
      * std(R) > 5.0 and mean(R) in [120, 235]
      * std(G) > 5.0 and min(G) < 220
      * fill_pct >= 68.0%
    """
    from ext_283.coords import TEX_DIR
    from w283.lightmap_baker import bake_room_ao

    shell_col = bpy.data.collections["Shell_Static"]
    target_objs = [o for o in shell_col.objects if o.type == "MESH" and len(o.data.polygons) > 0]
    hide_cols = ("Props_Official", "Street_And_Foliage")
    prev_hide = []
    for cname in hide_cols:
        col = bpy.data.collections.get(cname)
        if col:
            for o in col.objects:
                prev_hide.append((o, o.hide_render, o.hide_viewport))
                o.hide_render = True
                o.hide_viewport = True

    hero_sun_spec = [
        {
            "name": "ExtSun_Hero00018",
            "type": "SUN",
            "direction": (-0.62, -0.45, -0.64),
            "angle_deg": 12.0,
            "energy": 3.5,
            "color": (1.0, 1.0, 1.0),
        }
    ]

    lm_out = TEX_DIR / "T_Ext283_Shell_Lightmap_2K.png"
    try:
        stats = bake_room_ao(
            room_tag="Ext283_EmptyShell",
            ao_target_objs=target_objs,
            room_bounds=(-4.5, -30.5, -0.5, 13.0, 6.0, 10.0),
            out_png_path=str(lm_out),
            ao_map_url="textures/ext_283/T_Ext283_Shell_Lightmap_2K.png",
            ao_intensity=1.0,
            res=2048,
            ao_distance=1.40,
            ao_distance_near=0.22,
            samples=28,
            area_lights=hero_sun_spec,
            direct_samples=48,
        )
    finally:
        for o, hr, hv in prev_hide:
            o.hide_render = hr
            o.hide_viewport = hv

    # Verify baked 2K PNG channels & UV fill directly via raw image inspection
    uv1_fill_pct = _compute_uv1_fill_pct(target_objs)
    im_chk = bpy.data.images.load(str(lm_out), check_existing=False)
    im_chk.colorspace_settings.name = "Non-Color"
    w_lm, h_lm = im_chk.size[0], im_chk.size[1]
    px = np.empty(w_lm * h_lm * 4, dtype=np.float32)
    im_chk.pixels.foreach_get(px)
    bpy.data.images.remove(im_chk)
    rgb = np.clip(px.reshape((h_lm, w_lm, 4))[:, :, :3] * 255.0, 0.0, 255.0)
    ch_r = rgb[:, :, 0]
    ch_g = rgb[:, :, 1]
    ch_b = rgb[:, :, 2]
    is_bg = (ch_r >= 254.5) & (ch_g >= 254.5) & (ch_b <= 0.5)
    png_non_bg_pct = float((~is_bg).mean() * 100.0)
    fill_pct = max(uv1_fill_pct, png_non_bg_pct)

    r_mean, r_std, r_min = float(ch_r.mean()), float(ch_r.std()), float(ch_r.min())
    g_mean, g_std, g_min = float(ch_g.mean()), float(ch_g.std()), float(ch_g.min())

    r_ok = (r_std > 5.0) and (120.0 <= r_mean <= 235.0)
    g_ok = (g_std > 5.0) and (g_min < 220.0)
    fill_ok = fill_pct >= 68.0
    lm_pass = r_ok and g_ok and fill_ok

    gate_info = {
        "path": str(lm_out),
        "r_mean": round(r_mean, 2),
        "r_std": round(r_std, 2),
        "r_min": round(r_min, 1),
        "g_mean": round(g_mean, 2),
        "g_std": round(g_std, 2),
        "g_min": round(g_min, 1),
        "uv1_fill_pct": round(uv1_fill_pct, 2),
        "png_non_bg_pct": round(png_non_bg_pct, 2),
        "fill_pct": round(fill_pct, 2),
        "r_channel_ok": r_ok,
        "g_channel_ok": g_ok,
        "fill_ge_68_ok": fill_ok,
        "pass": lm_pass,
        "baker_stats": stats,
    }
    bpy.context.scene["ext283_lightmap_stats"] = json.dumps(gate_info)
    print(
        f"[Ext283 Lightmap Gate] R(mean={r_mean:.2f}, std={r_std:.2f}) | "
        f"G(mean={g_mean:.2f}, std={g_std:.2f}, min={g_min:.1f}) | "
        f"fill={fill_pct:.2f}% (uv1={uv1_fill_pct:.2f}%, non_bg={png_non_bg_pct:.2f}%) | PASS={lm_pass}"
    )

    # Persist into audit report JSON immediately so post_compose reads it
    if REPORT_JSON_PATH.exists():
        with REPORT_JSON_PATH.open("r", encoding="utf-8") as f:
            rep = json.load(f)
        rep["lightmap_2k_gate"] = gate_info
        rep.setdefault("summary", {})["lightmap_2k_gate_passed"] = lm_pass
        with REPORT_JSON_PATH.open("w", encoding="utf-8") as f:
            json.dump(rep, f, indent=2, ensure_ascii=False)
        with (RENDER_DIR / "gate2_ext283_audit_report.json").open("w", encoding="utf-8") as f:
            json.dump(rep, f, indent=2, ensure_ascii=False)

    assert lm_pass, f"R5 Lightmap 2K Hard Gate FAILED! {gate_info}"
    return gate_info


def render_4states_and_closeups(
    day_only: bool = False,
    fast_preview: bool = False,
    fast_all: bool = False,
    bake_only: bool = False,
    samples_final: int = 512,
) -> None:
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    sc = bpy.context.scene

    if bake_only:
        bake_empty_shell_lightmap_2k()
        sc.camera = bpy.data.objects["Cam_Ext_Hero_00018"]
        apply_time_of_day("day")
        bpy.ops.wm.save_as_mainfile(filepath=str(SCENE_OUT_PATH))
        return

    spp_hero = 64 if (fast_preview or fast_all) else samples_final
    spp_side = 64 if (fast_preview or fast_all) else samples_final
    configure_cycles(CAM_HERO_RES[0], CAM_HERO_RES[1], samples=spp_hero)
    sc.camera = bpy.data.objects["Cam_Ext_Hero_00018"]

    if day_only:
        states = [("day", "ext283_day_00018.png")]
    elif fast_preview:
        states = [
            ("day", "ext283_day_00018.png"),
            ("night_on", "ext283_night_on_00319.png"),
        ]
    else:
        states = [
            ("day", "ext283_day_00018.png"),
            ("dusk", "ext283_dusk_00351.png"),
            ("night_on", "ext283_night_on_00319.png"),
            ("night_off", "ext283_night_off_00320.png"),
        ]
    for state, fname in states:
        apply_time_of_day(state)
        sc.render.filepath = str(RENDER_DIR / fname)
        bpy.ops.render.render(write_still=True)

    if not day_only and not fast_preview:
        configure_cycles(1136, 640, samples=spp_side)
        sc.camera = bpy.data.objects["Cam_Ext_WestEntry"]
        for state, fname in (("day", "ext283_west_entry_day.png"), ("night_on", "ext283_west_entry_night.png")):
            apply_time_of_day(state)
            sc.render.filepath = str(RENDER_DIR / fname)
            bpy.ops.render.render(write_still=True)

        configure_cycles(1136, 640, samples=spp_side)
        sc.camera = bpy.data.objects["Cam_Ext_CornerWide"]
        apply_time_of_day("day")
        sc.render.filepath = str(RENDER_DIR / "ext283_corner_wide_day.png")
        bpy.ops.render.render(write_still=True)

        if not fast_all:
            bake_empty_shell_lightmap_2k()

    sc.camera = bpy.data.objects["Cam_Ext_Hero_00018"]
    apply_time_of_day("day")
    bpy.ops.wm.save_as_mainfile(filepath=str(SCENE_OUT_PATH))

    post_script = Path(__file__).resolve().parent / "post_compose_ext283.py"
    subprocess.run(["python", str(post_script)], check=True)


if __name__ == "__main__":
    from ext_283.build_ext283_gate2 import build_all

    day_only = "--day-only" in sys.argv
    fast_preview = "--fast-preview" in sys.argv
    fast_all = "--fast-all" in sys.argv
    bake_only = "--bake-only" in sys.argv
    build_all()
    report = run_ext283_dual_audit()
    if not report["summary"]["all_geometry_checks_passed"]:
        raise RuntimeError(f"P2.2 Geometry/BVH/3D-Redline Audit FAILED! Inspect {REPORT_JSON_PATH}")
    render_4states_and_closeups(day_only=day_only, fast_preview=fast_preview, fast_all=fast_all, bake_only=bake_only)
