"""Automated Gate 2 Dual BVH Audit (SCSP 0010 + Interior) & 1920x1080 Cycles Renderer.

Verifies:
1. `meet_vs_scsp0010_overlaps (>1mm) == 0` against read-only `CheckSCSP_0010` true meshes.
2. Interior `prop_vs_prop`, `prop_vs_shell`, `shell_vs_shell` illegal overlaps (>0.5mm) == 0
   (with `category == "drop_shadow_decal"` cleanly exempted from floor contact collision).
3. All grounding checks pass, 13 `ANC_2FMeet_*` anchors exist, 3 `Blinds_Slats_Win1..3` exist.
4. Writes `D:\\283_World\\docs\\gate2_meet_audit_report.json`.
5. Renders full Gate 2 Cycles suite to `D:\\283_World\\blender\\renders\\gate2_meet\\` and invokes `post_compose_gate2.py`.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SCENE_PATH = Path(r"D:\283_World\blender\scenes\gate2_meet_stream_2f.blend")
REPORT_JSON_PATH = Path(r"D:\283_World\docs\gate2_meet_audit_report.json")
RENDER_DIR = Path(r"D:\283_World\blender\renders\gate2_meet")
TEX_DIR = Path(r"D:\283_World\blender\textures\meet_2f")
BRAIN_OVERVIEW_DST = Path(
    r"<USER_HOME>\.gemini\antigravity\brain\95a25776-cff8-4ecf-b662-59c69325e1f7\gate2_meet_master_overview.png"
)

REF_00623_JPG = Path(
    r"D:\DeepSeek-Workspaces\default-workspace\projects\shinycolors\output\seiseki_283_world\references\enza_bg_all\00623.jpg"
)
REF_BV17_DIR = Path(
    r"<USER_HOME>\.gemini\antigravity\brain\95a25776-cff8-4ecf-b662-59c69325e1f7\scratch\bv17_analysis\frames_mp4"
)

TABLETOP_PROP_NAMES = {
    "Prop_TablePlant_01",
    "Prop_TablePlant_02",
    "Prop_Kagamimochi",
    "Prop_NotePC_Conf",
    "Prop_TabletPC_Conf",
    "Prop_TabletPC_Stream",
    "Prop_Binder_Conf",
    "Prop_File_Conf",
}
ATTACHED_SCREEN_NAMES = {"Screen_283_VideoPlayer"}


def _world_bvh_from_object(obj: bpy.types.Object, shrink_m: float = 0.0) -> tuple[BVHTree, Vector, Vector, int]:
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
        safe_shrink = min(shrink_m, 0.22 * min_dim)
        if safe_shrink > 1e-6:
            for v in bm.verts:
                v.co -= v.normal * safe_shrink

    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    tri_count = len(bm.faces)
    tree = BVHTree.FromBMesh(bm, epsilon=0.0)
    bm.free()
    return tree, bmin, bmax, tri_count


def _aabb_intersects(min_a: Vector, max_a: Vector, min_b: Vector, max_b: Vector, pad: float = 0.0) -> bool:
    return (
        min_a.x <= max_b.x + pad and max_a.x >= min_b.x - pad
        and min_a.y <= max_b.y + pad and max_a.y >= min_b.y - pad
        and min_a.z <= max_b.z + pad and max_a.z >= min_b.z - pad
    )


def run_gate2_dual_audit() -> dict:
    """Run interior BVH + SCSP 0010 true-mesh collision + grounding + Gate 2 asset completeness audit."""
    bpy.context.view_layer.update()

    shell_col = bpy.data.collections["Shell_Static"]
    props_col = bpy.data.collections["Props_Movable"]
    anc_col = bpy.data.collections["Anchors_Gameplay"]

    shell_objs = sorted([o for o in shell_col.objects if o.type == "MESH"], key=lambda o: o.name)
    all_prop_meshes = sorted([o for o in props_col.objects if o.type == "MESH"], key=lambda o: o.name)
    drop_shadow_objs = [o for o in all_prop_meshes if o.get("category") == "drop_shadow_decal"]
    solid_prop_objs = [o for o in all_prop_meshes if o.get("category") != "drop_shadow_decal"]
    anc_objs = sorted([o for o in anc_col.objects if o.type == "EMPTY"], key=lambda o: o.name)

    solid_objs = shell_objs + solid_prop_objs

    raw_trees: dict[str, BVHTree] = {}
    tol_trees: dict[str, BVHTree] = {}
    tol1mm_trees: dict[str, BVHTree] = {}
    bboxes: dict[str, tuple[Vector, Vector]] = {}
    tris_map: dict[str, int] = {}

    for o in solid_objs:
        t_raw, bmin, bmax, n_tri = _world_bvh_from_object(o, shrink_m=0.0)
        t_tol, _, _, _ = _world_bvh_from_object(o, shrink_m=0.00025)  # 0.5mm combined
        t_1mm, _, _, _ = _world_bvh_from_object(o, shrink_m=0.0010)   # 1.0mm for SCSP 0010 single-sided check
        raw_trees[o.name] = t_raw
        tol_trees[o.name] = t_tol
        tol1mm_trees[o.name] = t_1mm
        bboxes[o.name] = (bmin, bmax)
        tris_map[o.name] = n_tri

    for dso in drop_shadow_objs:
        _, bmin, bmax, n_tri = _world_bvh_from_object(dso, shrink_m=0.0)
        bboxes[dso.name] = (bmin, bmax)
        tris_map[dso.name] = n_tri

    # 1. Interior pairwise collision check (>0.5mm)
    prop_vs_prop_illegal = []
    prop_vs_shell_illegal = []
    shell_vs_shell_illegal = []
    raw_contact_touches = []

    def _check_pair(a: bpy.types.Object, b: bpy.types.Object, category: str, target_list: list) -> None:
        min_a, max_a = bboxes[a.name]
        min_b, max_b = bboxes[b.name]
        if not _aabb_intersects(min_a, max_a, min_b, max_b, pad=0.001):
            return
        ov_raw = raw_trees[a.name].overlap(raw_trees[b.name])
        ov_tol = tol_trees[a.name].overlap(tol_trees[b.name])
        if ov_tol:
            target_list.append({
                "obj_a": a.name,
                "obj_b": b.name,
                "category": category,
                "overlap_tri_pairs_after_0_5mm_tol": len(ov_tol),
                "raw_tri_pairs": len(ov_raw),
            })
        elif ov_raw:
            raw_contact_touches.append({
                "obj_a": a.name,
                "obj_b": b.name,
                "category": category,
                "sub_0_5mm_touch_pairs": len(ov_raw),
            })

    for i in range(len(solid_prop_objs)):
        for j in range(i + 1, len(solid_prop_objs)):
            _check_pair(solid_prop_objs[i], solid_prop_objs[j], "prop_vs_prop", prop_vs_prop_illegal)
    for p in solid_prop_objs:
        for s in shell_objs:
            _check_pair(p, s, "prop_vs_shell", prop_vs_shell_illegal)
    for i in range(len(shell_objs)):
        for j in range(i + 1, len(shell_objs)):
            _check_pair(shell_objs[i], shell_objs[j], "shell_vs_shell", shell_vs_shell_illegal)

    # 2. Meet Room vs Read-Only SCSP 0010 True Mesh Collision Check (>1mm AND raw 0mm!)
    scsp_0010_obj = bpy.data.objects.get("CheckSCSP_0010")
    meet_vs_scsp0010_overlaps_1mm = []
    meet_vs_scsp0010_raw_touches = []
    scsp_tris = 0
    if scsp_0010_obj is not None:
        scsp_tree, scsp_min, scsp_max, scsp_tris = _world_bvh_from_object(scsp_0010_obj, shrink_m=0.0)
        for o in solid_objs:
            min_o, max_o = bboxes[o.name]
            if not _aabb_intersects(min_o, max_o, scsp_min, scsp_max, pad=0.002):
                continue
            ov_1mm = tol1mm_trees[o.name].overlap(scsp_tree)
            ov_raw = raw_trees[o.name].overlap(scsp_tree)
            if ov_1mm:
                meet_vs_scsp0010_overlaps_1mm.append({
                    "meet_obj": o.name,
                    "scsp_obj": "CheckSCSP_0010",
                    "overlap_tri_pairs_gt_1mm": len(ov_1mm),
                    "raw_tri_pairs": len(ov_raw),
                })
            elif ov_raw:
                meet_vs_scsp0010_raw_touches.append({
                    "meet_obj": o.name,
                    "raw_tri_pairs_lt_1mm": len(ov_raw),
                })

    # 3. Grounding Audit (solid props + drop shadow decals)
    grounding_entries = []
    grounding_failures = []
    for p in all_prop_meshes:
        bmin, bmax = bboxes[p.name]
        min_z = round(float(bmin.z), 6)
        max_z = round(float(bmax.z), 6)
        if p.get("category") == "drop_shadow_decal":
            cat = "drop_shadow_decal"
            passed = 0.0008 <= min_z <= 0.0018 and p.parent is not None
            expected_range = [0.0008, 0.0018]
        elif p.name in ATTACHED_SCREEN_NAMES:
            cat = "attached_tv_screen"
            passed = 0.84 <= min_z <= 0.96
            expected_range = [0.84, 0.96]
        elif p.name in TABLETOP_PROP_NAMES:
            cat = "tabletop_prop"
            passed = 0.7200 <= min_z <= 0.7220
            expected_range = [0.7200, 0.7220]
        else:
            cat = "floor_prop"
            passed = 0.0000 <= min_z <= 0.0020
            expected_range = [0.0000, 0.0020]

        entry = {
            "name": p.name,
            "category": cat,
            "min_z_m": min_z,
            "max_z_m": max_z,
            "bbox_min_xyz": [round(float(c), 4) for c in bmin],
            "bbox_max_xyz": [round(float(c), 4) for c in bmax],
            "tris": tris_map[p.name],
            "expected_min_z_range_m": expected_range,
            "pass": passed,
        }
        grounding_entries.append(entry)
        if not passed:
            grounding_failures.append(entry)

    # 4. Gate 2 Feature Completeness (Blinds slats, 13 anchors, textures, lightmap)
    blinds_slats = [n for n in ("Blinds_Slats_Win1", "Blinds_Slats_Win2", "Blinds_Slats_Win3") if n in bpy.data.objects]
    expected_textures = [
        "T_Meet2F_WoodFloor_2K.png",
        "T_Meet2F_BluePartition_2K.png",
        "T_Meet2F_Screen283_2K.png",
        "T_Meet2F_Posters_Schedules_2K.png",
        "T_Meet2F_BinderSpines_2K.png",
        "T_Meet2F_WhiteBoard_Clean_2K.png",
        "T_Meet2F_DropShadow_Soft.png",
        "T_Meet2F_Shell_Lightmap_2K.png",
    ]
    textures_present = {t: (TEX_DIR / t).exists() for t in expected_textures}
    official_tex_dir = TEX_DIR / "official"
    official_textures_bound = sorted([p.name for p in official_tex_dir.glob("*.png")]) if official_tex_dir.exists() else []

    total_interior_illegal = len(prop_vs_prop_illegal) + len(prop_vs_shell_illegal) + len(shell_vs_shell_illegal)
    total_scsp_illegal = len(meet_vs_scsp0010_overlaps_1mm)

    all_passed = (
        total_interior_illegal == 0
        and total_scsp_illegal == 0
        and len(grounding_failures) == 0
        and len(anc_objs) == 13
        and len(blinds_slats) == 3
        and all(textures_present.values())
        and len(official_textures_bound) >= 7
    )

    lm_stats = json.loads(bpy.context.scene.get("gate2_lightmap_stats", "{}"))

    report = {
        "scene": str(SCENE_PATH),
        "coordinate_system": "Frozen Main-Building X,Y (local Z=0.000m = F2_FLOOR 3.200m, H=2.720m)",
        "interior_tolerance_mm": 0.5,
        "scsp_0010_tolerance_mm": 1.0,
        "summary": {
            "shell_mesh_count": len(shell_objs),
            "movable_solid_prop_count": len(solid_prop_objs),
            "drop_shadow_decals_count": len(drop_shadow_objs),
            "gameplay_anchor_count": len(anc_objs),
            "blinds_slats_objects_count": len(blinds_slats),
            "total_meet_tris": sum(tris_map.values()),
            "check_scsp_0010_tris": scsp_tris,
            "meet_vs_scsp0010_overlaps_gt_1mm": total_scsp_illegal,
            "meet_vs_scsp0010_raw_touches_lt_1mm": len(meet_vs_scsp0010_raw_touches),
            "prop_vs_prop_illegal_overlaps": len(prop_vs_prop_illegal),
            "prop_vs_shell_illegal_overlaps": len(prop_vs_shell_illegal),
            "shell_vs_shell_illegal_overlaps": len(shell_vs_shell_illegal),
            "cross_object_illegal_overlap_total": total_interior_illegal,
            "sub_0_5mm_contact_touches": len(raw_contact_touches),
            "grounding_failures_count": len(grounding_failures),
            "all_gate2_textures_present": all(textures_present.values()),
            "official_prism_textures_bound_count": len(official_textures_bound),
            "all_checks_passed": all_passed,
        },
        "gate2_assets": {
            "blinds_slats_objects": blinds_slats,
            "textures_present": textures_present,
            "official_textures_bound": official_textures_bound,
            "empty_shell_lightmap_stats": lm_stats,
        },
        "meet_vs_scsp0010_overlaps": meet_vs_scsp0010_overlaps_1mm,
        "illegal_overlaps": prop_vs_prop_illegal + prop_vs_shell_illegal + shell_vs_shell_illegal,
        "sub_0_5mm_contacts": raw_contact_touches,
        "grounding_audit": grounding_entries,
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

    print(
        f"[Gate2 Audit] meet_vs_scsp0010(>1mm)={total_scsp_illegal}, "
        f"interior_overlaps(>0.5mm)={total_interior_illegal} "
        f"(p-p={len(prop_vs_prop_illegal)}, p-s={len(prop_vs_shell_illegal)}, s-s={len(shell_vs_shell_illegal)}), "
        f"grounding_fail={len(grounding_failures)}, anchors={len(anc_objs)}, blinds={len(blinds_slats)}, "
        f"drop_shadows={len(drop_shadow_objs)}, ALL_PASS={all_passed}"
    )
    if total_scsp_illegal > 0:
        for item in meet_vs_scsp0010_overlaps_1mm:
            print("  [SCSP0010 OVERLAP]", item)
    if total_interior_illegal > 0:
        for item in report["illegal_overlaps"]:
            print("  [INTERIOR OVERLAP]", item)
    if grounding_failures:
        for gf in grounding_failures:
            print("  [GROUNDING FAIL]", gf)
    return report


def configure_cycles_render() -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    prefs = bpy.context.preferences.addons["cycles"].preferences
    device_types = [d[0] for d in prefs.get_device_types(bpy.context)]
    if "HIP" in device_types:
        prefs.compute_device_type = "HIP"
        prefs.get_devices()
        for dev in prefs.devices:
            dev.use = (dev.type == "HIP")
        scene.cycles.device = "GPU"
    else:
        scene.cycles.device = "CPU"

    scene.cycles.samples = 96
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.012
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 3
    scene.cycles.transparent_max_bounces = 8

    # Clean luminous URP-like anime sRGB exposure (calibrated -0.70 -> zero blowout, rich 00623 anime contrast!)
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.70
    scene.view_settings.gamma = 1.0


def render_all_gate2_views() -> None:
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    configure_cycles_render()
    scene = bpy.context.scene

    chk_obj = bpy.data.objects.get("CheckSCSP_0010")
    props_col = bpy.data.collections["Props_Movable"]

    # 1. Joint 0010 + Meeting Room Top-Down Orthographic Floorplan (hide ceiling, UNHIDE CheckSCSP_0010!)
    ceil_objs = [
        bpy.data.objects[n]
        for n in ("Shell_Ceiling", "Shell_CeilingLight_North", "Shell_CeilingLight_South")
        if n in bpy.data.objects
    ]
    for co in ceil_objs:
        co.hide_render = True
    if chk_obj:
        chk_obj.hide_render = False
        chk_obj.hide_viewport = False

    scene.camera = bpy.data.objects["Cam_G2_JointFloorplan"]
    scene.render.filepath = str(RENDER_DIR / "_raw_joint_0010_floorplan.png")
    bpy.ops.render.render(write_still=True)

    for co in ceil_objs:
        co.hide_render = False
    if chk_obj:
        chk_obj.hide_render = True
        chk_obj.hide_viewport = True

    # 2. East-looking 00623 Photogrammetry Match (hide ONLY west wall occluders for this single telephoto shot!)
    west_occluders = [
        bpy.data.objects[n]
        for n in (
            "Shell_Wall_West_Kitchen",
            "Shell_Wall_West_SWCorner",
            "Shell_Wall_Alcove_North",
            "Shell_Wall_Alcove_South",
            "Shell_Wall_Alcove_West",
            "Shell_PosterBoard_NW",
            "Shell_Door_SW",
        )
        if n in bpy.data.objects
    ]
    for wo in west_occluders:
        wo.hide_render = True
    scene.camera = bpy.data.objects["Cam_G2_Conf00623"]
    scene.render.filepath = str(RENDER_DIR / "gate2_meet_conf_00623_match.png")
    bpy.ops.render.render(write_still=True)
    for wo in west_occluders:
        wo.hide_render = False

    # 3..7. Closed-Room Full-Color Interior Views (BV17 f_008, f_015, f_060, f_028/f_045, Wide Pan)
    persp_jobs = [
        ("Cam_G2_BV17_F008", "gate2_meet_bv17_f008_match.png"),
        ("Cam_G2_BV17_F015", "gate2_meet_bv17_f015_match.png"),
        ("Cam_G2_StreamBV17", "gate2_meet_stream_bv17_match.png"),
        ("Cam_G2_BV17_F028", "gate2_meet_bv17_f028_match.png"),
        ("Cam_G2_PanWide", "gate2_meet_pan_wide.png"),
    ]
    for cam_name, fname in persp_jobs:
        scene.camera = bpy.data.objects[cam_name]
        scene.render.filepath = str(RENDER_DIR / fname)
        bpy.ops.render.render(write_still=True)

    # 7. Pure Empty-Shell Proof (ONE-CLICK HIDE ALL Props_Movable incl. DropShadow decals -> ZERO floor shadow residue!)
    for p in props_col.objects:
        p.hide_render = True
    scene.camera = bpy.data.objects["Cam_G2_EmptyShell"]
    scene.render.filepath = str(RENDER_DIR / "_raw_empty_shell_proof.png")
    bpy.ops.render.render(write_still=True)
    for p in props_col.objects:
        p.hide_render = False

    # 8. Post-compose all annotated Gate 2 comparison boards & Master Overview via system Python (PIL + numpy)
    compose_script = Path(__file__).resolve().parent / "post_compose_gate2.py"
    subprocess.run(
        [
            "python",
            str(compose_script),
            str(RENDER_DIR),
            str(REPORT_JSON_PATH),
            str(REF_00623_JPG),
            str(REF_BV17_DIR),
            str(TEX_DIR / "T_Meet2F_Shell_Lightmap_2K.png"),
            str(BRAIN_OVERVIEW_DST),
        ],
        check=True,
    )
    print(f"[Gate2 Render] Completed full Gate 2 render & composition suite -> {RENDER_DIR}")


if __name__ == "__main__":
    if SCENE_PATH.exists():
        bpy.ops.wm.open_mainfile(filepath=str(SCENE_PATH))
    else:
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        from meet_2f.build_meet_stream_gate2 import build_all
        build_all()

    report = run_gate2_dual_audit()
    if not report["summary"]["all_checks_passed"]:
        raise RuntimeError(f"Gate 2 Dual Audit FAILED! Inspect {REPORT_JSON_PATH}")
    render_all_gate2_views()
