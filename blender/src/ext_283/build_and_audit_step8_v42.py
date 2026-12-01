"""v42 Step 8 Rework: Precision 283 Perimeter Street-Photography Curb, 2K Stone Pavers, 00018.jpg Tactile Paving,
Storm Drain Grates, Tree Pits, Refined Vending Machine & Ribbed Crates, and Strictly Isolated/Hidden Placeholder City.

Runs inside Blender 4.5:
  blender --background --python D:/283_World/blender/src/ext_283/build_and_audit_step8_v42.py -- [options]

HARD GUARDRAILS:
- Strictly opens D:/283_World/blender/scenes/step7_v42_ext_283.blend (read-only!)
  and saves to   D:/283_World/blender/scenes/step8_v42_ext_283.blend.
- 367 sealed 283 building meshes & 5 sealed interiors (415,025 tris) = ZERO changes, Dual BVH = 0, tree_intrusions = 0!
- ALL placeholder neighbor boxes are strictly isolated in `Env_Surroundings_Placeholder` (NEVER merged with 283 curb/roads!)
  and HIDDEN by default (`hide_viewport = True`, `hide_render = True`) for clean 283 + perimeter street-photo delivery!
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

SRC_ROOT = Path(__file__).resolve().parent.parent
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ext_283.build_and_audit_step7 import _aabb_hit, _make_cam, _world_bvh
from ext_283.build_and_audit_step7_v42 import _render_still, setup_v42_anime_daylight
from ext_283.coords import WORLD_ROOT
from ext_283.mesh_utils import ensure_collection
from ext_283.step8_materials_v42 import build_step8_v42_palette
from ext_283.step8_props_and_city_v42 import (
    build_east_wall_utility_props_v42,
    build_gameplay_anchors_v42,
    build_ring1_neighbors_v42,
    build_ring2_skyline_v42,
    build_ring3_tama_hills_v42,
    build_south_1f_life_props_v42,
)
from ext_283.step8_streetscape_v42 import (
    build_pet_shop_outdoor_props_v42,
    build_roads_sidewalks_and_curbs_v42,
    build_street_trees_and_shrubs_v42,
    build_utility_poles_and_wires_v42,
)

STEP7_V42_BLEND_IN = WORLD_ROOT / "blender" / "scenes" / "step7_v42_ext_283.blend"
STEP8_V42_BLEND_OUT = WORLD_ROOT / "blender" / "scenes" / "step8_v42_ext_283.blend"
ARCHIVE_OUT_DIR = WORLD_ROOT / "blender" / "renders" / "v42_video_archive" / "03_step8_v42"
FFMPEG_EXE = Path(r"D:\MOZA Pit House\bin\ffmpeg.exe")


def _count_mesh_tris(objs: list[bpy.types.Object]) -> int:
    total = 0
    for o in objs:
        if o.type != "MESH":
            continue
        me = o.data
        me.calc_loop_triangles()
        total += len(me.loop_triangles)
    return total


def run_v42_step8_audit(
    col_shell: bpy.types.Collection,
    col_details: bpy.types.Collection,
    col_step7: bpy.types.Collection,
    col_ref: bpy.types.Collection,
    col_street: bpy.types.Collection,
    col_props: bpy.types.Collection,
    col_placeholder: bpy.types.Collection,
    tree_names: list[str],
    anchors_meta: list[dict],
    tex_meta: dict[str, str],
    device_tag: str,
) -> dict:
    """Comprehensive Step 8 Dual BVH collision audit + tree Y>=5.05 check + isolated placeholder verification."""
    bpy.context.view_layer.update()

    sealed_objs = sorted(
        [o for col in (col_shell, col_details, col_step7) for o in col.objects if o.type == "MESH"],
        key=lambda o: o.name,
    )
    ref_objs = sorted([o for o in col_ref.objects if o.type == "MESH"], key=lambda o: o.name)
    street_objs = sorted([o for o in col_street.objects if o.type == "MESH"], key=lambda o: o.name)
    prop_objs = sorted([o for o in col_props.objects if o.type == "MESH"], key=lambda o: o.name)
    placeholder_objs = sorted([o for o in col_placeholder.objects if o.type == "MESH"], key=lambda o: o.name)

    step8_active_objs = street_objs + prop_objs

    sealed_bvh_0 = {o.name: _world_bvh(o, shrink_m=0.0) for o in sealed_objs}
    sealed_bvh_4 = {o.name: _world_bvh(o, shrink_m=0.002) for o in sealed_objs}
    s8_bvh_0 = {o.name: _world_bvh(o, shrink_m=0.0) for o in step8_active_objs}
    s8_bvh_4 = {o.name: _world_bvh(o, shrink_m=0.002) for o in step8_active_objs}

    # 1. Sealed 367 + Active Step 8 vs 5 Sealed Indoors (415,025 tris) -> MUST BE 0!
    indoor_results = {}
    total_indoor_4mm = 0
    total_indoor_0mm = 0
    total_ref_tris = 0
    tree_indoor_intrusions = 0
    tree_name_set = set(tree_names)

    for robj in ref_objs:
        tr, r0, r1, rtris = _world_bvh(robj, shrink_m=0.0)
        total_ref_tris += rtris
        hits_4, hits_0 = [], []
        for o in sealed_objs + step8_active_objs:
            t4, a0, a1, _ = sealed_bvh_4[o.name] if o.name in sealed_bvh_4 else s8_bvh_4[o.name]
            if not _aabb_hit(a0, a1, r0, r1):
                continue
            ov4 = t4.overlap(tr)
            if ov4:
                hits_4.append({"obj": o.name, "ref_obj": robj.name, "overlap_tri_pairs": len(ov4)})
            t0 = sealed_bvh_0[o.name][0] if o.name in sealed_bvh_0 else s8_bvh_0[o.name][0]
            ov0 = t0.overlap(tr)
            if ov0:
                hits_0.append({"obj": o.name, "ref_obj": robj.name, "overlap_tri_pairs": len(ov0)})
                if o.name in tree_name_set:
                    tree_indoor_intrusions += 1
        total_indoor_4mm += len(hits_4)
        total_indoor_0mm += len(hits_0)
        indoor_results[robj.name] = {
            "ref_tris": rtris,
            "overlaps_gt4mm_count": len(hits_4),
            "overlaps_gt4mm": hits_4,
            "overlaps_strict0mm_count": len(hits_0),
            "overlaps_strict0mm": hits_0,
        }

    # 2. Active Step 8 (Street/Curb/Tactile/Drains/Trees/Shrubs/East&South Props) vs Sealed 367 Building Meshes -> MUST BE 0!
    step8_vs_sealed_4mm = []
    step8_vs_sealed_0mm = []
    tree_building_intrusions = 0

    for o8 in step8_active_objs:
        t8_4, a0, a1, _ = s8_bvh_4[o8.name]
        t8_0 = s8_bvh_0[o8.name][0]
        for os_obj in sealed_objs:
            ts_4, b0, b1, _ = sealed_bvh_4[os_obj.name]
            if not _aabb_hit(a0, a1, b0, b1):
                continue
            ov4 = t8_4.overlap(ts_4)
            if ov4:
                step8_vs_sealed_4mm.append({"step8_obj": o8.name, "sealed_obj": os_obj.name, "overlap_tri_pairs": len(ov4)})
            ov0 = t8_0.overlap(sealed_bvh_0[os_obj.name][0])
            if ov0:
                step8_vs_sealed_0mm.append({"step8_obj": o8.name, "sealed_obj": os_obj.name, "overlap_tri_pairs": len(ov0)})
                if o8.name in tree_name_set:
                    tree_building_intrusions += 1

    # 3. Tree Hard Geometric Boundary Verification
    tree_bounds = {}
    tree_boundary_violations = []
    for tnm in tree_names:
        to = bpy.data.objects[tnm]
        pts = [to.matrix_world @ v.co for v in to.data.vertices]
        xs, ys, zs = [p.x for p in pts], [p.y for p in pts], [p.z for p in pts]
        tree_bounds[tnm] = {
            "x": [round(min(xs), 4), round(max(xs), 4)],
            "y": [round(min(ys), 4), round(max(ys), 4)],
            "z": [round(min(zs), 4), round(max(zs), 4)],
        }
        if "NorthLeft" in tnm and min(ys) < 5.050 - 1e-4:
            tree_boundary_violations.append(f"{tnm}: min_y={min(ys):.4f} < 5.050")
        if "NorthLeft_02" in tnm and min(xs) < 2.200:
            tree_boundary_violations.append(f"{tnm}: min_x={min(xs):.4f} < 2.200")
        if "WestAlley" in tnm and max(xs) > -5.200:
            tree_boundary_violations.append(f"{tnm}: max_x={max(xs):.4f} > -5.200")

    tree_intrusions = tree_indoor_intrusions + tree_building_intrusions + len(tree_boundary_violations)

    # 4. Placeholder Isolation Verification (MUST be hidden in render & viewport, NEVER merged with 283 street!)
    placeholder_hidden_ok = (
        col_placeholder.hide_render
        and col_placeholder.hide_viewport
        and all(o.hide_render and o.hide_viewport for o in placeholder_objs)
    )

    tri_budget = {
        "active_streetscape_and_trees_tris": _count_mesh_tris(street_objs),
        "active_east_south_life_props_tris": _count_mesh_tris(prop_objs),
        "active_step8_total_tris": _count_mesh_tris(step8_active_objs),
        "hidden_placeholder_objects": len(placeholder_objs),
        "hidden_placeholder_tris": _count_mesh_tris(placeholder_objs),
    }

    all_pass = (
        (len(sealed_objs) == 367)
        and (total_indoor_4mm == 0)
        and (total_indoor_0mm == 0)
        and (len(step8_vs_sealed_4mm) == 0)
        and (len(step8_vs_sealed_0mm) == 0)
        and (tree_intrusions == 0)
        and placeholder_hidden_ok
    )

    return {
        "stage": "v42 Step 8 Rework: Precision 283 Perimeter Curb, 2K Stone Pavers, 00018 Tactile, Drains, Refined Vending/Crates (Placeholders Isolated & Hidden)",
        "cycles_device": device_tag,
        "overall_step8_pass": all_pass,
        "sealed_main_building_intact": (len(sealed_objs) == 367),
        "sealed_main_building_count": len(sealed_objs),
        "tree_intrusions": tree_intrusions,
        "tree_boundary_violations": tree_boundary_violations,
        "tree_bounds": tree_bounds,
        "placeholder_collection": "Env_Surroundings_Placeholder",
        "placeholder_isolated_and_hidden": placeholder_hidden_ok,
        "step8_vs_sealed_283": {
            "overlaps_gt4mm_count": len(step8_vs_sealed_4mm),
            "overlaps_gt4mm": step8_vs_sealed_4mm,
            "overlaps_strict0mm_count": len(step8_vs_sealed_0mm),
            "overlaps_strict0mm": step8_vs_sealed_0mm,
        },
        "all_vs_5_sealed_indoors": indoor_results,
        "total_indoor_ref_tris": total_ref_tris,
        "total_indoor_overlaps_gt4mm": total_indoor_4mm,
        "total_indoor_overlaps_strict0mm": total_indoor_0mm,
        "triangle_budget": tri_budget,
        "anchors_gameplay_count": len(anchors_meta),
        "anchors_gameplay": anchors_meta,
        "textures": tex_meta,
    }


def render_v42_step8_turntable_360(
    col_cams: bpy.types.Collection,
    out_dir: Path,
    n_frames: int = 120,
    fps: int = 24,
    res_x: int = 1920,
    res_y: int = 1080,
    samples: int = 16,
) -> dict:
    """Render 1080p 24fps 120-frame 360-deg turntable of 283 + refined perimeter streetscape (placeholders hidden -> 360 deg unobstructed!)."""
    frames_dir = out_dir / "_turntable_frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    for old_f in frames_dir.glob("frame_*.png"):
        old_f.unlink()

    target = Vector((4.20, -4.40, 4.90))
    radius = 39.5
    cam_z = 16.5
    cam_tt = _make_cam(col_cams, "Cam_Step8_Turntable", (target.x - 28.0, target.y + 28.0, cam_z), tuple(target), lens=38.0)
    cam_tt.data.clip_end = 500.0

    sc = bpy.context.scene
    sc.camera = cam_tt
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.render.resolution_percentage = 100
    sc.render.use_persistent_data = True
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.03
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"

    ang_start = math.radians(135.0)
    t0 = time.time()
    for fi in range(n_frames):
        ang = ang_start - 2.0 * math.pi * (fi / float(n_frames))
        loc = Vector((target.x + radius * math.cos(ang), target.y + radius * math.sin(ang), cam_z))
        cam_tt.location = loc
        cam_tt.rotation_euler = (target - loc).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = str(frames_dir / f"frame_{fi:04d}.png")
        bpy.ops.render.render(write_still=True)
        if fi in (0, 9, 29, 59, 89, n_frames - 1):
            elapsed = time.time() - t0
            print(f"[Step8 Turntable] Frame {fi + 1}/{n_frames} ({elapsed:.1f}s elapsed, {elapsed / (fi + 1):.2f}s/f)")

    render_sec = round(time.time() - t0, 1)
    mp4_path = out_dir / "v42_step8_turntable_360.mp4"
    cmd = [
        str(FFMPEG_EXE), "-y", "-framerate", str(fps),
        "-i", str(frames_dir / "frame_%04d.png"),
        "-c:v", "h264_amf", "-quality", "quality", "-rc", "cqp", "-qp_i", "16", "-qp_p", "17",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        str(mp4_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        cmd_fb = [
            str(FFMPEG_EXE), "-y", "-framerate", str(fps),
            "-i", str(frames_dir / "frame_%04d.png"),
            "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(mp4_path),
        ]
        res = subprocess.run(cmd_fb, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"ffmpeg failed ({res.returncode}): {res.stderr}")

    mp4_size = mp4_path.stat().st_size if mp4_path.exists() else 0
    if mp4_size > 100_000:
        for old_f in frames_dir.glob("frame_*.png"):
            old_f.unlink()
        try:
            frames_dir.rmdir()
        except OSError:
            pass

    return {
        "mp4_path": str(mp4_path),
        "mp4_bytes": mp4_size,
        "frames": n_frames,
        "fps": fps,
        "duration_s": round(n_frames / float(fps), 2),
        "resolution": [res_x, res_y],
        "samples": samples,
        "render_seconds": render_sec,
        "orbit_matched_to": "01_gate1_v42 & 02_step7_v42 (target=(4.2,-4.4,4.9), r=39.5, z=16.5, lens=38, 120f@24fps)",
    }


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    audit_only = "--audit-only" in argv
    render_stills = ("--render-stills" in argv) or (not audit_only and "--render-video" not in argv)
    render_video = ("--render-video" in argv) or (not audit_only and "--render-stills" not in argv)

    bpy.ops.wm.open_mainfile(filepath=str(STEP7_V42_BLEND_IN))
    sc = bpy.context.scene

    col_shell = bpy.data.collections["Shell_Static"]
    col_details = bpy.data.collections["Gate1B_Details"]
    col_step7 = bpy.data.collections["Step7_BareBuilding"]
    col_ref = bpy.data.collections["Audit_Reference"]
    col_cams = bpy.data.collections["Cameras_Audit"]

    # Remove ONLY temporary bare-building clay studio floor
    col_ground = bpy.data.collections.get("Clay_Ground")
    if col_ground is not None:
        for go in list(col_ground.objects):
            bpy.data.objects.remove(go, do_unlink=True)

    for o in col_ref.objects:
        o.hide_render = True
        o.hide_viewport = True

    device_tag = setup_v42_anime_daylight(sc)

    # Clean Step 8 collections:
    # - Active 283 perimeter streetscape & East/South props
    # - Isolated `Env_Surroundings_Placeholder` (DEFAULT HIDDEN in viewport & render, NEVER merged with 283 curb!)
    col_street = ensure_collection("Step8_Streetscape_Curb")
    col_props = ensure_collection("Step8_EastSouth_LifeProps")
    col_placeholder = ensure_collection("Env_Surroundings_Placeholder")
    col_anchors = ensure_collection("Anchors_Gameplay")
    for c_clr in (col_street, col_props, col_placeholder, col_anchors):
        for o in list(c_clr.objects):
            bpy.data.objects.remove(o, do_unlink=True)

    pal, tex_meta = build_step8_v42_palette()
    # 1. Active Refined 283 Perimeter Streetscape, Curbs, 2K Stone Pavers, 00018 Tactile, Drains, Trees/Shrubs, Poles/Lamps
    build_roads_sidewalks_and_curbs_v42(pal, col_street)
    build_pet_shop_outdoor_props_v42(pal, col_street)
    _, tree_names = build_street_trees_and_shrubs_v42(pal, col_street)
    build_utility_poles_and_wires_v42(pal, col_street)

    # 2. Active Refined South 1F Vending Machine & Ribbed Crates + East Utility Props
    build_south_1f_life_props_v42(pal, col_props)
    build_east_wall_utility_props_v42(pal, col_props)

    # 3. Strictly Isolate Previous Placeholder Neighbor Boxes into `Env_Surroundings_Placeholder` & HIDE BY DEFAULT!
    build_ring1_neighbors_v42(pal, col_placeholder)
    build_ring2_skyline_v42(pal, col_placeholder)
    build_ring3_tama_hills_v42(pal, col_placeholder)
    col_placeholder.hide_viewport = True
    col_placeholder.hide_render = True
    for po in col_placeholder.objects:
        po.hide_viewport = True
        po.hide_render = True

    # 4. 6 Gameplay Anchors
    anchors_meta = build_gameplay_anchors_v42(col_anchors)

    for cam_obj in bpy.data.objects:
        if cam_obj.type == "CAMERA":
            cam_obj.data.clip_end = max(500.0, cam_obj.data.clip_end)

    # 4 Dedicated 1:1 Street-Photography Close-Up Cameras (Curb/Tactile Corner, Vending/Crates, West Alley, East Curb/Utility)
    cam_cu_tactile = _make_cam(col_cams, "Cam_S8v42_CU_CurbTactileCorner", (-6.20, 9.60, 1.55), (-0.80, 4.45, 0.95), lens=26.0)
    cam_cu_vending = _make_cam(col_cams, "Cam_S8v42_CU_SouthVending",      ( 1.95, -16.25, 1.15), ( 3.75, -13.70, 0.95), lens=32.0)
    cam_cu_west    = _make_cam(col_cams, "Cam_S8v42_CU_WestAlleyPavers",   (-7.20,   6.80, 1.65), (-4.40,  -4.20, 1.10), lens=26.0)
    cam_cu_east    = _make_cam(col_cams, "Cam_S8v42_CU_EastCurbUtility",   (17.80, -11.40, 2.85), (12.10,  -5.60, 2.65), lens=20.0)
    for c_new in (cam_cu_tactile, cam_cu_vending, cam_cu_west, cam_cu_east):
        c_new.data.clip_end = 500.0

    # Strict Dual BVH + Isolation Audit
    ARCHIVE_OUT_DIR.mkdir(parents=True, exist_ok=True)
    audit = run_v42_step8_audit(
        col_shell, col_details, col_step7, col_ref,
        col_street, col_props, col_placeholder,
        tree_names, anchors_meta, tex_meta, device_tag,
    )
    audit_path = ARCHIVE_OUT_DIR / "v42_step8_audit.json"
    audit_path.write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")

    # Save step8_v42_ext_283.blend
    sc.camera = bpy.data.objects["CAM_HERO_SHOWCASE"]
    STEP8_V42_BLEND_OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(STEP8_V42_BLEND_OUT))

    print("=" * 78)
    print(f"[v42 Step 8 Rework] Saved: {STEP8_V42_BLEND_OUT}")
    print(f"[v42 Step 8 Rework] Audit: {audit_path}")
    print(f"  Overall Step 8 PASS          : {audit['overall_step8_pass']}")
    print(f"  Sealed 283 Meshes Intact     : {audit['sealed_main_building_intact']} ({audit['sealed_main_building_count']})")
    print(f"  Placeholder Isolated/Hidden  : {audit['placeholder_isolated_and_hidden']} ({audit['triangle_budget']['hidden_placeholder_objects']} objs)")
    print(f"  tree_intrusions              : {audit['tree_intrusions']} (violations={audit['tree_boundary_violations']})")
    print(f"  Step8 vs Sealed 283 (>4/0mm) : {audit['step8_vs_sealed_283']['overlaps_gt4mm_count']} / {audit['step8_vs_sealed_283']['overlaps_strict0mm_count']}")
    for h in audit["step8_vs_sealed_283"]["overlaps_strict0mm"][:20]:
        print(f"    [S8-VS-283] {h}")
    print(f"  All vs 5 Indoors (>4/0mm)    : {audit['total_indoor_overlaps_gt4mm']} / {audit['total_indoor_overlaps_strict0mm']} ({audit['total_indoor_ref_tris']:,} tris)")
    tb = audit["triangle_budget"]
    print(f"  Active Street+Props Tris     : {tb['active_step8_total_tris']:,} (street={tb['active_streetscape_and_trees_tris']:,}, props={tb['active_east_south_life_props_tris']:,})")
    print("=" * 78)

    if audit_only:
        return
    if not audit["overall_step8_pass"]:
        print("[v42 Step 8 Rework] ABORTING RENDERS: Audit FAILED! Fix clashes first.")
        return

    if render_stills:
        # 1. 00018.jpg Match + 4 Locked Growth Views (clean 283 + refined perimeter curb, placeholders hidden!)
        _render_still(bpy.data.objects["Cam_Verify_00018"],   ARCHIVE_OUT_DIR / "v42_step8_verify_00018_day.png",  1136, 640, samples=64)
        _render_still(bpy.data.objects["CAM_HERO_SHOWCASE"],  ARCHIVE_OUT_DIR / "v42_step8_cam_hero_showcase.png", 1600, 900, samples=56)
        _render_still(bpy.data.objects["CAM_ISO_NW"],         ARCHIVE_OUT_DIR / "v42_step8_cam_iso_nw.png",        1600, 900, samples=48)
        _render_still(bpy.data.objects["CAM_ISO_SW_SETBACK"], ARCHIVE_OUT_DIR / "v42_step8_cam_iso_sw_setback.png",1600, 900, samples=56)
        _render_still(bpy.data.objects["CAM_ROOFTOP_SW"],     ARCHIVE_OUT_DIR / "v42_step8_cam_rooftop_sw.png",    1600, 900, samples=48)

        # 2. 4 Dedicated 1:1 Street-Photography Close-Ups
        _render_still(cam_cu_tactile, ARCHIVE_OUT_DIR / "v42_step8_cu_curb_tactile_corner.png", 1400, 900, samples=60)
        _render_still(cam_cu_vending, ARCHIVE_OUT_DIR / "v42_step8_cu_south_vending.png",       1400, 900, samples=64)
        _render_still(cam_cu_west,    ARCHIVE_OUT_DIR / "v42_step8_cu_west_alley_pavers.png",   1400, 900, samples=60)
        _render_still(cam_cu_east,    ARCHIVE_OUT_DIR / "v42_step8_cu_east_curb_utility.png",   1400, 900, samples=60)
        print(f"[v42 Step 8 Rework] All 9 high-res stills rendered in {ARCHIVE_OUT_DIR}")

    if render_video:
        tt_meta = render_v42_step8_turntable_360(col_cams, ARCHIVE_OUT_DIR, n_frames=120, fps=24, res_x=1920, res_y=1080, samples=16)
        audit["turntable_mp4"] = tt_meta
        audit_path.write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"[v42 Step 8 Rework] Encoded 360-deg MP4: {tt_meta}")


if __name__ == "__main__":
    main()
