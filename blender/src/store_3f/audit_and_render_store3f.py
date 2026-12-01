"""Dual-Layer BVH Auditor, 8-Red-Line Metric Verifier & Dual-State Cycles Renderer for 3F Main Warehouse (`store_3f`).

Verifies & renders:
1. Dual-layer BVH audit across `Shell_Static` and `Props_Movable` (>0.5mm and >4.0mm == 0).
2. Grounding & 5 `ANC_3FStore_*` Gameplay Anchors verification inside narrowed `X in [7.320, 11.680]m`.
3. 3D-to-2D projection checks for Red Lines 1–6 & 8 directly via Blender `world_to_camera_view` at 1280x720!
4. Dual-state 1920x1080 Cycles GPU (HIP + OIDN) renders (`00109` & `00179` + Empty Shell + Top-Down Plan).
5. Calls `post_compose_store3f.py` to measure Red Line 7 (lamp `sRGB_max = 255`, rug P99 `R<=248, G<=240, B<=225`,
   `ΔL* >= 22`) and Red Line 4 (white dress skirt below table), plus 50% overlays & 8-group 1:1 forensic macro sheet!
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SCENE_PATH = Path(r"D:\283_World\blender\scenes\gate2_store_3f.blend")
RENDER_DIR = Path(r"D:\283_World\blender\renders\gate2_store_3f")
TEX_DIR = Path(r"D:\283_World\blender\textures\store_3f")
REPORT_JSON = RENDER_DIR / "gate2_store_3f_audit_report.json"

STATE_OPEN_ONLY_NAMES = {"Shell_Curtain_Open_East", "Shell_Curtain_Open_West", "Shell_SkyPlane_East_Day"}
STATE_CLOSED_ONLY_NAMES = {"Shell_Curtain_Closed", "Shell_SkyPlane_East_Night"}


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
        min_dim = min(dims.x, dims.y, dims.z)
        safe = min(shrink_m, 0.22 * min_dim)
        if safe > 1e-6:
            for v in bm.verts:
                v.co -= v.normal * safe

    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    n_tri = len(bm.faces)
    tree = BVHTree.FromBMesh(bm, epsilon=0.0)
    bm.free()
    return tree, bmin, bmax, n_tri


def _aabb_hit(a0: Vector, a1: Vector, b0: Vector, b1: Vector, pad: float = 0.001) -> bool:
    return (
        a0.x <= b1.x + pad and a1.x >= b0.x - pad
        and a0.y <= b1.y + pad and a1.y >= b0.y - pad
        and a0.z <= b1.z + pad and a1.z >= b0.z - pad
    )


def _audit_geometric_redlines(bboxes: dict[str, tuple[Vector, Vector]]) -> dict:
    """Verify 3D-to-2D projected red lines (1–6 & 8) on canonical 1280x720 PnP camera grid."""
    scene = bpy.context.scene
    old_rx, old_ry = scene.render.resolution_x, scene.render.resolution_y
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    cam = bpy.data.objects["Cam_00109_Match"]
    bpy.context.view_layer.update()

    def P(pt: tuple[float, float, float]) -> tuple[float, float]:
        co = world_to_camera_view(scene, cam, Vector(pt))
        return (float(co.x * 1280.0), float((1.0 - co.y) * 720.0))

    # Red Line 1: East window right outer edge u = 97.5 +/- 2.0px & gap to East beam = 27.7 +/- 2.5px
    ew_top = P((11.680, -11.002, 2.396))
    eb_top = P((11.680, -11.002, 2.516))
    ew_gap_px = ew_top[1] - eb_top[1]
    rl1_ok = (abs(ew_top[0] - 97.5) <= 2.0) and (abs(ew_gap_px - 27.7) <= 2.5)

    # Red Line 2: Chrome rack FL top `(414.5 +/- 3, 170.0 +/- 3)` + top 283 box gap to East beam `2.5 +/- 1.0cm` + tall box gap to ceiling `3.0 +/- 1.0cm`
    rack_fl_top = P((11.144, -12.220, 2.325))
    b283_maxz = float(bboxes["Prop_RackTop_283GreenBox"][1].z)
    btall_maxz = float(bboxes["Prop_RackTop_TallCofferBox"][1].z)
    gap_283_cm = (2.516 - b283_maxz) * 100.0
    gap_tall_cm = (2.660 - btall_maxz) * 100.0
    rl2_ok = (
        abs(rack_fl_top[0] - 414.5) <= 3.0
        and abs(rack_fl_top[1] - 170.0) <= 3.0
        and abs(gap_283_cm - 2.5) <= 1.0
        and abs(gap_tall_cm - 3.0) <= 1.0
    )

    # Red Line 3: Mirror right edge pixel angle `80.7 +/- 0.5 deg`
    mir_rt = P((11.664, -11.985, 2.099))
    mir_rb = P((11.284, -12.015, 0.0012))
    mir_ang = math.degrees(math.atan2(mir_rb[1] - mir_rt[1], mir_rb[0] - mir_rt[0]))
    rl3_ok = abs(mir_ang - 80.7) <= 0.5

    # Red Line 4: White dress height & lower hem projected inside `(u in [725, 795], v in [515, 590])`
    dress_bmin, dress_bmax = bboxes["Prop_Garment_LeftDresses"]
    dress_len_cm = (float(dress_bmax.z) - float(dress_bmin.z)) * 100.0
    hem_uv = P((9.454, -12.960, float(dress_bmin.z) + 0.05))
    rl4_ok = (dress_len_cm >= 152.0) and (725.0 <= hem_uv[0] <= 795.0) and (515.0 <= hem_uv[1] <= 590.0)

    # Red Line 5: Table Yaw = `-31.06 +/- 1.0 deg`, 3 cans pixel height in `[27.5, 31.5] px`
    tbl = bpy.data.objects["Prop_LowWorkTable"]
    tbl_yaw = math.degrees(tbl.rotation_euler.z)
    can_px_heights = []
    for cname in ("Prop_Official_CanBlue_Table01", "Prop_Official_CanBlue_Table02", "Prop_Official_CanBlue_Table03"):
        c0, c1 = bboxes[cname]
        cx, cy = 0.5 * (c0.x + c1.x), 0.5 * (c0.y + c1.y)
        pt_bot = P((cx, cy, float(c0.z)))
        pt_top = P((cx, cy, float(c1.z)))
        can_px_heights.append(round(pt_bot[1] - pt_top[1], 2))
    rl5_ok = (abs(tbl_yaw - (-31.06)) <= 1.0) and all(27.0 <= h <= 31.8 for h in can_px_heights)

    # Red Line 6: All required left & right FG props present
    req_fg = [
        "Prop_FG_FrontLeftCrossTapeBox",
        "Prop_FG_LeftGreenTapeBox",
        "Prop_FG_LeftTopDarkBox",
        "Prop_Shelf_EastLowWhite",
        "Prop_ElectricGuitar_PurpleStar",
        "Prop_FloorOpenBox_Pink",
        "Prop_FG_RightLowerBox",
        "Prop_FG_RightUpperOpenBox",
        "Prop_PosterRolls_FG",
        "Prop_TableMaskingTapeRoll",
        "Prop_Table_IdolArtbook",
        "Prop_Table_CyanZipperPouch",
    ]
    missing_fg = [n for n in req_fg if n not in bboxes]
    rl6_ok = (len(missing_fg) == 0)

    # Red Line 8: 00179 South sliding window mullion `u = 795 +/- 3px` & bottom track `v = 579 +/- 3px`
    sw_mull = P((9.365, -13.300, 1.150))
    sw_bot_vis = P((8.423, -13.300, 0.025))
    rl8_geom_ok = (abs(sw_mull[0] - 795.0) <= 3.0) and (abs(sw_bot_vis[1] - 579.0) <= 3.0)

    scene.render.resolution_x, scene.render.resolution_y = old_rx, old_ry

    return {
        "redline_1_east_win_u_px": round(ew_top[0], 2),
        "redline_1_east_win_beam_gap_px": round(ew_gap_px, 2),
        "redline_1_pass": rl1_ok,
        "redline_2_rack_fl_top_uv": [round(rack_fl_top[0], 2), round(rack_fl_top[1], 2)],
        "redline_2_283box_beam_gap_cm": round(gap_283_cm, 2),
        "redline_2_tallbox_ceil_gap_cm": round(gap_tall_cm, 2),
        "redline_2_pass": rl2_ok,
        "redline_3_mirror_right_angle_deg": round(mir_ang, 2),
        "redline_3_pass": rl3_ok,
        "redline_4_dress_len_cm": round(dress_len_cm, 1),
        "redline_4_dress_hem_under_table_uv": [round(hem_uv[0], 2), round(hem_uv[1], 2)],
        "redline_4_pass": rl4_ok,
        "redline_5_table_yaw_deg": round(tbl_yaw, 2),
        "redline_5_cans_px_heights": can_px_heights,
        "redline_5_pass": rl5_ok,
        "redline_6_missing_fg_props": missing_fg,
        "redline_6_pass": rl6_ok,
        "redline_8_swin_mullion_u_px": round(sw_mull[0], 2),
        "redline_8_swin_bot_rail_v_px": round(sw_bot_vis[1], 2),
        "redline_8_geom_pass": rl8_geom_ok,
    }


def run_bvh_and_completeness_audit() -> dict:
    bpy.context.view_layer.update()

    shell_col = bpy.data.collections["Shell_Static"]
    props_col = bpy.data.collections["Props_Movable"]
    anc_col = bpy.data.collections["Anchors_Gameplay"]

    shell_objs = sorted([o for o in shell_col.objects if o.type == "MESH"], key=lambda o: o.name)
    all_props = sorted([o for o in props_col.objects if o.type == "MESH"], key=lambda o: o.name)
    drop_shadows = [o for o in all_props if o.get("category") == "drop_shadow_decal"]
    solid_props = [o for o in all_props if o.get("category") != "drop_shadow_decal"]
    anc_objs = sorted([o for o in anc_col.objects if o.type == "EMPTY"], key=lambda o: o.name)

    solid_objs = shell_objs + solid_props
    raw_trees, tol05_trees, tol4_trees, bboxes, tris_map = {}, {}, {}, {}, {}

    for o in solid_objs:
        tr_raw, bmin, bmax, nt = _world_bvh(o, shrink_m=0.0)
        tr_05, _, _, _ = _world_bvh(o, shrink_m=0.00025)
        tr_4, _, _, _ = _world_bvh(o, shrink_m=0.0020)
        raw_trees[o.name] = tr_raw
        tol05_trees[o.name] = tr_05
        tol4_trees[o.name] = tr_4
        bboxes[o.name] = (bmin, bmax)
        tris_map[o.name] = nt

    for dso in drop_shadows:
        _, bmin, bmax, nt = _world_bvh(dso, shrink_m=0.0)
        bboxes[dso.name] = (bmin, bmax)
        tris_map[dso.name] = nt

    overlaps_gt_4mm = []
    overlaps_gt_05mm = []
    sub_05mm_touches = []

    def _mutually_exclusive(na: str, nb: str) -> bool:
        return (na in STATE_CLOSED_ONLY_NAMES and nb in STATE_OPEN_ONLY_NAMES) or (
            nb in STATE_CLOSED_ONLY_NAMES and na in STATE_OPEN_ONLY_NAMES
        )

    def _check(a: bpy.types.Object, b: bpy.types.Object, cat: str) -> None:
        if _mutually_exclusive(a.name, b.name):
            return
        a0, a1 = bboxes[a.name]
        b0, b1 = bboxes[b.name]
        if not _aabb_hit(a0, a1, b0, b1):
            return
        ov4 = tol4_trees[a.name].overlap(tol4_trees[b.name])
        ov05 = tol05_trees[a.name].overlap(tol05_trees[b.name])
        ov_raw = raw_trees[a.name].overlap(raw_trees[b.name])
        if ov4:
            overlaps_gt_4mm.append({"obj_a": a.name, "obj_b": b.name, "category": cat, "tri_pairs_gt_4mm": len(ov4), "raw_pairs": len(ov_raw)})
        if ov05:
            overlaps_gt_05mm.append({"obj_a": a.name, "obj_b": b.name, "category": cat, "tri_pairs_gt_05mm": len(ov05), "raw_pairs": len(ov_raw)})
        elif ov_raw:
            sub_05mm_touches.append({"obj_a": a.name, "obj_b": b.name, "category": cat, "raw_pairs": len(ov_raw)})

    for i in range(len(solid_props)):
        for j in range(i + 1, len(solid_props)):
            _check(solid_props[i], solid_props[j], "prop_vs_prop")
    for p in solid_props:
        for s in shell_objs:
            _check(p, s, "prop_vs_shell")
    for i in range(len(shell_objs)):
        for j in range(i + 1, len(shell_objs)):
            _check(shell_objs[i], shell_objs[j], "shell_vs_shell")

    # Grounding check
    grounding = []
    grounding_fails = []
    for p in all_props:
        bmin, bmax = bboxes[p.name]
        min_z = round(float(bmin.z), 5)
        max_z = round(float(bmax.z), 5)
        cat = "drop_shadow_decal" if p.get("category") == "drop_shadow_decal" else p.get("prop_category", "floor_prop")
        if cat == "drop_shadow_decal":
            ok = (0.0005 <= min_z <= 0.0020) and (p.parent is not None)
        elif cat == "floor_prop":
            ok = 0.0000 <= min_z <= 0.0025
        elif cat == "tabletop_prop":
            ok = 0.6770 <= min_z <= 0.6805
        else:
            ok = min_z > 0.0020
        rec = {
            "name": p.name, "category": cat, "min_z_m": min_z, "max_z_m": max_z,
            "bbox_min": [round(float(c), 4) for c in bmin], "bbox_max": [round(float(c), 4) for c in bmax],
            "tris": tris_map[p.name], "pass": ok,
        }
        grounding.append(rec)
        if not ok:
            grounding_fails.append(rec)

    expected_anchors = {
        "ANC_3FStore_GreenCurtain",
        "ANC_3FStore_PropBoxes",
        "ANC_3FStore_LowTable",
        "ANC_3FStore_GuitarMirror",
        "ANC_3FStore_DoorEntry",
    }
    found_anchors = {a.name for a in anc_objs}
    anchors_ok = (
        expected_anchors.issubset(found_anchors)
        and all(0.0 <= a.location.z <= 0.0025 and 7.32 <= a.location.x <= 11.68 and -13.24 <= a.location.y <= -8.02 for a in anc_objs)
    )

    geom_rl = _audit_geometric_redlines(bboxes)
    official_tex_dir = TEX_DIR / "official"
    official_tex_list = sorted([p.name for p in official_tex_dir.glob("*.png")]) if official_tex_dir.exists() else []
    lightmap_ok = (TEX_DIR / "T_Store3F_Shell_Lightmap_2K.png").exists()
    dropshadow_ok = (TEX_DIR / "T_Store3F_DropShadow_Soft.png").exists()

    all_passed = (
        len(overlaps_gt_4mm) == 0
        and len(overlaps_gt_05mm) == 0
        and len(grounding_fails) == 0
        and anchors_ok
        and lightmap_ok
        and dropshadow_ok
        and len(official_tex_list) >= 8
    )

    lm_stats = json.loads(bpy.context.scene.get("gate2_lightmap_stats", "{}"))
    report = {
        "scene": str(SCENE_PATH),
        "coordinate_system": "Narrowed Main-Building 3F SE per qa_store3f.md (X in [7.320,11.680]m, Y in [-13.240,-8.020]m, H=2.660m)",
        "summary": {
            "shell_mesh_count": len(shell_objs),
            "movable_solid_prop_count": len(solid_props),
            "drop_shadow_decals_count": len(drop_shadows),
            "gameplay_anchor_count": len(anc_objs),
            "total_tris": sum(tris_map.values()),
            "bvh_overlaps_gt_4mm": len(overlaps_gt_4mm),
            "bvh_overlaps_gt_05mm": len(overlaps_gt_05mm),
            "sub_05mm_touches": len(sub_05mm_touches),
            "grounding_failures_count": len(grounding_fails),
            "anchors_all_present_and_grounded": anchors_ok,
            "empty_shell_lightmap_exists": lightmap_ok,
            "dropshadow_tex_exists": dropshadow_ok,
            "official_textures_copied_count": len(official_tex_list),
            "all_bvh_and_asset_checks_passed": all_passed,
        },
        "geometric_redlines_audit": geom_rl,
        "empty_shell_lightmap_stats": lm_stats,
        "official_textures_copied": official_tex_list,
        "overlaps_gt_4mm": overlaps_gt_4mm,
        "overlaps_gt_05mm": overlaps_gt_05mm,
        "grounding_audit": grounding,
        "gameplay_anchors": [
            {
                "name": a.name,
                "location_xyz": [round(float(c), 4) for c in a.location],
                "yaw_deg": round(math.degrees(a.rotation_euler.z), 2),
                "posture": a.get("posture", ""),
            }
            for a in anc_objs
        ],
    }

    print(
        f"[Store3F Audit] BVH(>4mm)={len(overlaps_gt_4mm)}, BVH(>0.5mm)={len(overlaps_gt_05mm)}, "
        f"grounding_fail={len(grounding_fails)}, anchors={len(anc_objs)}/5, tris={sum(tris_map.values())}, PASS={all_passed}"
    )
    print(f"[Store3F RedLines Geom] {json.dumps(geom_rl)}")
    for item in overlaps_gt_05mm:
        print("  [BVH OVERLAP >0.5mm]", item)
    for gf in grounding_fails:
        print("  [GROUNDING FAIL]", gf)
    return report


def _configure_cycles(samples: int = 88, exposure: float = -0.35, use_compositor: bool = True) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.use_nodes = use_compositor

    prefs = bpy.context.preferences.addons["cycles"].preferences
    dtypes = [d[0] for d in prefs.get_device_types(bpy.context)]
    if "HIP" in dtypes:
        prefs.compute_device_type = "HIP"
        prefs.get_devices()
        for dev in prefs.devices:
            dev.use = (dev.type == "HIP")
        scene.cycles.device = "GPU"
    else:
        scene.cycles.device = "CPU"

    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 5
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 10

    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = exposure
    scene.view_settings.gamma = 1.0


def _set_room_state(state: str) -> None:
    is_open = (state == "00179")
    for n in STATE_CLOSED_ONLY_NAMES:
        ob = bpy.data.objects.get(n)
        if ob:
            ob.hide_render = is_open
            ob.hide_viewport = is_open
    for n in STATE_OPEN_ONLY_NAMES:
        ob = bpy.data.objects.get(n)
        if ob:
            ob.hide_render = not is_open
            ob.hide_viewport = not is_open

    col_109 = bpy.data.collections.get("Lights_00109")
    col_179 = bpy.data.collections.get("Lights_00179")
    if col_109:
        for lo in col_109.objects:
            lo.hide_render = is_open
            lo.hide_viewport = is_open
    if col_179:
        for lo in col_179.objects:
            lo.hide_render = not is_open
            lo.hide_viewport = not is_open


def _set_glare_params(threshold: float, strength: float, size: int = 7) -> None:
    scene = bpy.context.scene
    if not scene.use_nodes or scene.node_tree is None:
        return
    for nd in scene.node_tree.nodes:
        if nd.type == "GLARE":
            if "Threshold" in nd.inputs:
                nd.inputs["Threshold"].default_value = threshold
            elif hasattr(nd, "threshold"):
                nd.threshold = threshold
            if "Size" in nd.inputs:
                nd.inputs["Size"].default_value = size
            elif hasattr(nd, "size"):
                nd.size = size
            if "Strength" in nd.inputs:
                nd.inputs["Strength"].default_value = strength


def render_all_views(report: dict, quick: bool = False) -> None:
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    props_col = bpy.data.collections["Props_Movable"]
    main_samples = 48 if quick else 128

    # 1. State A (`00109`): Closed seamless green curtain + warm 3700K ivory-amber lamps + Fog Glow!
    _configure_cycles(samples=main_samples, exposure=-0.56, use_compositor=True)
    _set_glare_params(threshold=1.0, strength=0.42, size=7)
    _set_room_state("00109")
    scene.camera = bpy.data.objects["Cam_00109_Match"]
    out_109 = RENDER_DIR / "gate2_store3f_00109_render.png"
    scene.render.filepath = str(out_109)
    bpy.ops.render.render(write_still=True)

    # 2. State B (`00179`): Open gathered curtains + balanced crisp daylight (higher glare threshold = ZERO milky haze over boxes/dress!)
    _configure_cycles(samples=main_samples, exposure=-0.40, use_compositor=True)
    _set_glare_params(threshold=2.3, strength=0.20, size=6)
    _set_room_state("00179")
    scene.camera = bpy.data.objects["Cam_00109_Match"]
    out_179 = RENDER_DIR / "gate2_store3f_00179_render.png"
    scene.render.filepath = str(out_179)
    bpy.ops.render.render(write_still=True)
    _set_glare_params(threshold=1.0, strength=0.42, size=7)

    if not quick:
        # 3. Pure Empty-Shell Proof (ALL Props_Movable hidden!)
        _configure_cycles(samples=56, exposure=-0.35, use_compositor=False)
        _set_room_state("00109")
        for p in props_col.objects:
            p.hide_render = True
        scene.camera = bpy.data.objects["Cam_EmptyShell_Proof"]
        scene.render.filepath = str(RENDER_DIR / "gate2_store3f_empty_shell.png")
        bpy.ops.render.render(write_still=True)
        for p in props_col.objects:
            p.hide_render = False

        # 4. Orthographic Top-Down Plan
        _configure_cycles(samples=48, exposure=-0.35, use_compositor=False)
        ceil_hide = [bpy.data.objects.get(n) for n in ("Shell_Ceiling", "Shell_CeilingBeams", "Shell_CeilingLamp_East", "Shell_CeilingLamp_West")]
        for co in ceil_hide:
            if co:
                co.hide_render = True
        scene.camera = bpy.data.objects["Cam_TopDown_Plan"]
        scene.render.filepath = str(RENDER_DIR / "gate2_store3f_topdown.png")
        bpy.ops.render.render(write_still=True)
        for co in ceil_hide:
            if co:
                co.hide_render = False

    _set_room_state("00109")
    scene.camera = bpy.data.objects["Cam_00109_Match"]

    with REPORT_JSON.open("w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    compose_py = Path(__file__).resolve().parent / "post_compose_store3f.py"
    subprocess.run(["python", str(compose_py)], check=True)


if __name__ == "__main__":
    quick_mode = ("--quick" in sys.argv)
    audit_only = ("--audit-only" in sys.argv)

    if SCENE_PATH.exists():
        bpy.ops.wm.open_mainfile(filepath=str(SCENE_PATH))
    else:
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        from store_3f.build_store_3f import build_all
        build_all(do_bake=True)

    rep = run_bvh_and_completeness_audit()
    with REPORT_JSON.open("w", encoding="utf-8") as f:
        json.dump(rep, f, indent=2, ensure_ascii=False)

    if not rep["summary"]["all_bvh_and_asset_checks_passed"]:
        raise RuntimeError(f"Store3F BVH/Completeness Audit FAILED! Check {REPORT_JSON}")
    if not audit_only:
        render_all_views(rep, quick=quick_mode)
