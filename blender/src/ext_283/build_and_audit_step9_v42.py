"""v42 Step 9 Builder, Dual BVH Re-Auditor, Four-State & 8x 1:1 Macro Renderer, and Night 360 Turntable (`ext_283`).

Runs inside Blender 4.5:
  blender --background --python D:/283_World/blender/src/ext_283/build_and_audit_step9_v42.py -- [options]

Options:
  --audit-only      Apply 3 curb micro-fixes, re-run Dual BVH=0 audit, set up dual circuits & save step9_v42_ext_283.blend.
  --render-stills   Render 4-state CAM_VERIFY_00018, 4-state CAM_HERO_SHOWCASE, and Rooftop Dusk / SW Terrace Night mood shots.
  --render-macros   Render all 8x 1:1 macro autopsy views (including M1 Day vs Night-ON comparison).
  --render-video    Render 1080p 24fps 120-frame Night (00319) 360-deg turntable MP4 (exact Gate1/Step7/Step8 orbit!).
  (If no render flag & not --audit-only: runs stills + macros + video.)

HARD GUARDRAILS:
- Strictly opens D:/283_World/blender/scenes/step8_v42_ext_283.blend (read-only!)
  and saves to   D:/283_World/blender/scenes/step9_v42_ext_283.blend.
- 367 sealed 283 building meshes & 5 sealed interiors (415,025 tris) = ZERO changes, Dual BVH = 0, tree_intrusions = 0!
- `Env_Surroundings_Placeholder` stays hidden & isolated; South vending machine untouched!
- ZERO Step 10 2K lightmap baking!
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

from ext_283.build_and_audit_step7 import _make_cam
from ext_283.build_and_audit_step7_v42 import _render_still
from ext_283.build_and_audit_step8_v42 import FFMPEG_EXE, run_v42_step8_audit
from ext_283.coords import WORLD_ROOT
from ext_283.step9_curb_microfixes_v42 import apply_step9_curb_microfixes
from ext_283.step9_lighting_v42 import (
    apply_step9_lighting_state,
    build_step9_macro_cameras,
    setup_step9_dual_circuit_lights,
)

STEP8_V42_BLEND_IN = WORLD_ROOT / "blender" / "scenes" / "step8_v42_ext_283.blend"
STEP9_V42_BLEND_OUT = WORLD_ROOT / "blender" / "scenes" / "step9_v42_ext_283.blend"
ARCHIVE_OUT_DIR = WORLD_ROOT / "blender" / "renders" / "v42_video_archive" / "04_step9_v42"


def _enable_cycles_gpu(sc: bpy.types.Scene) -> str:
    sc.render.engine = "CYCLES"
    device_tag = "CPU"
    sc.cycles.device = "CPU"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dt in ("HIP", "OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = dt
                prefs.get_devices()
                gpus = [d for d in prefs.devices if d.type == dt]
                if gpus:
                    for d in prefs.devices:
                        d.use = (d.type == dt)
                    sc.cycles.device = "GPU"
                    device_tag = f"GPU:{dt}({gpus[0].name})"
                    print(f"[Cycles] Enabled {device_tag}")
                    break
            except Exception:
                continue
    except Exception as exc:
        print(f"[Cycles] GPU probe warning: {exc}")

    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.020
    sc.cycles.max_bounces = 8
    sc.cycles.transparent_max_bounces = 12
    sc.cycles.glossy_bounces = 4
    sc.cycles.diffuse_bounces = 4
    sc.cycles.sample_clamp_indirect = 8.0

    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Base Contrast"
    except Exception:
        sc.view_settings.look = "None"
    return device_tag


def render_v42_step9_night_turntable_360(
    sc: bpy.types.Scene,
    col_cams: bpy.types.Collection,
    out_dir: Path,
    n_frames: int = 120,
    fps: int = 24,
    res_x: int = 1920,
    res_y: int = 1080,
    samples: int = 20,
) -> dict:
    """Render 1080p 24fps 120-frame Night (00319) 360-deg turntable on the EXACT Gate1/Step7/Step8 orbit!"""
    apply_step9_lighting_state(sc, "night_on")

    frames_dir = out_dir / "_turntable_night_frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    for old_f in frames_dir.glob("frame_*.png"):
        old_f.unlink()

    target = Vector((4.20, -4.40, 4.90))
    radius = 39.5
    cam_z = 16.5
    cam_tt = _make_cam(col_cams, "Cam_Step9_NightTurntable", (target.x - 28.0, target.y + 28.0, cam_z), tuple(target), lens=38.0)
    cam_tt.data.clip_end = 500.0

    sc.camera = cam_tt
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.render.resolution_percentage = 100
    sc.render.use_persistent_data = True
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.025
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
            print(f"[Step9 Night Turntable] Frame {fi + 1}/{n_frames} ({elapsed:.1f}s elapsed, {elapsed / (fi + 1):.2f}s/f)")

    render_sec = round(time.time() - t0, 1)
    mp4_path = out_dir / "v42_step9_night_turntable_360.mp4"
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
        "lighting_state": "night_on (00319)",
        "orbit_matched_to": "01_gate1_v42 & 02_step7_v42 & 03_step8_v42 (target=(4.2,-4.4,4.9), r=39.5, z=16.5, lens=38, 120f@24fps)",
    }


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    audit_only = "--audit-only" in argv
    any_explicit = any(f in argv for f in ("--render-stills", "--render-macros", "--render-video"))
    render_stills = ("--render-stills" in argv) or (not audit_only and not any_explicit)
    render_macros = ("--render-macros" in argv) or (not audit_only and not any_explicit)
    render_video = ("--render-video" in argv) or (not audit_only and not any_explicit)

    bpy.ops.wm.open_mainfile(filepath=str(STEP8_V42_BLEND_IN))
    sc = bpy.context.scene
    device_tag = _enable_cycles_gpu(sc)

    col_shell = bpy.data.collections["Shell_Static"]
    col_details = bpy.data.collections["Gate1B_Details"]
    col_step7 = bpy.data.collections["Step7_BareBuilding"]
    col_ref = bpy.data.collections["Audit_Reference"]
    col_cams = bpy.data.collections["Cameras_Audit"]
    col_street = bpy.data.collections["Step8_Streetscape_Curb"]
    col_props = bpy.data.collections["Step8_EastSouth_LifeProps"]
    col_placeholder = bpy.data.collections["Env_Surroundings_Placeholder"]

    # Ensure Audit_Reference & Env_Surroundings_Placeholder remain strictly hidden
    for o in col_ref.objects:
        o.hide_render = True
        o.hide_viewport = True
    col_placeholder.hide_viewport = True
    col_placeholder.hide_render = True
    for po in col_placeholder.objects:
        po.hide_viewport = True
        po.hide_render = True

    # 1. Apply the 3 targeted Step 8 curb micro-fixes (tree pits, SW pole+wires split, West front tree Z>=4.85m reach)
    microfix_meta = apply_step9_curb_microfixes(col_street)

    # 2. Re-run FULL Dual BVH = 0 & tree_intrusions = 0 audit!
    tree_names = sorted(o.name for o in col_street.objects if o.name.startswith("Step8_Tree_"))
    bvh_audit = run_v42_step8_audit(
        col_shell, col_details, col_step7, col_ref,
        col_street, col_props, col_placeholder,
        tree_names, [], {}, device_tag,
    )

    # 3. Build Dual-Circuit 4-State Lighting System + 8x 1:1 Macro Cameras
    light_groups = setup_step9_dual_circuit_lights(sc)
    macro_cams = build_step9_macro_cameras(col_cams)

    # Save step9_v42_ext_283.blend in iconic `night_on` (00319) state so both circuits are visible & inspectable!
    apply_step9_lighting_state(sc, "night_on")
    sc.camera = bpy.data.objects["CAM_HERO_SHOWCASE"]
    STEP9_V42_BLEND_OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(STEP9_V42_BLEND_OUT))

    ARCHIVE_OUT_DIR.mkdir(parents=True, exist_ok=True)
    geom_audit_path = ARCHIVE_OUT_DIR / "v42_step9_geometry_bvh_audit.json"
    geom_payload = {
        "stage": "v42 Step 9: Dual-Circuit Four-State Lighting & 8x 1:1 Macro Autopsy",
        "blend_source": str(STEP8_V42_BLEND_IN),
        "blend_output": str(STEP9_V42_BLEND_OUT),
        "cycles_device": device_tag,
        "microfixes_applied": microfix_meta,
        "light_groups": light_groups,
        "bvh_reverification": {
            "overall_geometry_pass": bvh_audit["overall_step8_pass"],
            "sealed_main_building_intact": bvh_audit["sealed_main_building_intact"],
            "sealed_main_building_count": bvh_audit["sealed_main_building_count"],
            "placeholder_isolated_and_hidden": bvh_audit["placeholder_isolated_and_hidden"],
            "tree_intrusions": bvh_audit["tree_intrusions"],
            "tree_boundary_violations": bvh_audit["tree_boundary_violations"],
            "tree_bounds": bvh_audit["tree_bounds"],
            "step8_vs_sealed_283_gt4mm": bvh_audit["step8_vs_sealed_283"]["overlaps_gt4mm_count"],
            "step8_vs_sealed_283_strict0mm": bvh_audit["step8_vs_sealed_283"]["overlaps_strict0mm_count"],
            "step8_vs_sealed_283_hits": bvh_audit["step8_vs_sealed_283"]["overlaps_strict0mm"],
            "all_vs_5_indoors_gt4mm": bvh_audit["total_indoor_overlaps_gt4mm"],
            "all_vs_5_indoors_strict0mm": bvh_audit["total_indoor_overlaps_strict0mm"],
            "total_indoor_ref_tris": bvh_audit["total_indoor_ref_tris"],
            "triangle_budget": bvh_audit["triangle_budget"],
        },
    }
    geom_audit_path.write_text(json.dumps(geom_payload, indent=2, ensure_ascii=False), encoding="utf-8")

    print("=" * 78)
    print(f"[v42 Step 9] Saved: {STEP9_V42_BLEND_OUT}")
    print(f"[v42 Step 9] Geometry Audit: {geom_audit_path}")
    print(f"  Overall Geometry & BVH PASS  : {bvh_audit['overall_step8_pass']}")
    print(f"  Sealed 283 Meshes Intact     : {bvh_audit['sealed_main_building_intact']} ({bvh_audit['sealed_main_building_count']})")
    print(f"  Placeholder Isolated/Hidden  : {bvh_audit['placeholder_isolated_and_hidden']}")
    print(f"  tree_intrusions              : {bvh_audit['tree_intrusions']} (violations={bvh_audit['tree_boundary_violations']})")
    print(f"  Curb vs Sealed 283 (>4/0mm)  : {bvh_audit['step8_vs_sealed_283']['overlaps_gt4mm_count']} / {bvh_audit['step8_vs_sealed_283']['overlaps_strict0mm_count']}")
    print(f"  All vs 5 Indoors (>4/0mm)    : {bvh_audit['total_indoor_overlaps_gt4mm']} / {bvh_audit['total_indoor_overlaps_strict0mm']} ({bvh_audit['total_indoor_ref_tris']:,} tris)")
    print(f"  LightGroup_Office_2F lights  : {len(light_groups['LightGroup_Office_2F'])}")
    print(f"  LightGroup_Street_AlwaysOn   : {len(light_groups['LightGroup_Street_AlwaysOn'])}")
    print("=" * 78)

    if audit_only:
        return
    if not bvh_audit["overall_step8_pass"]:
        print("[v42 Step 9] ABORTING RENDERS: Dual BVH / tree / placeholder audit FAILED!")
        return

    cam_verify = bpy.data.objects["Cam_Verify_00018"]
    cam_hero = bpy.data.objects["CAM_HERO_SHOWCASE"]
    cam_sw_iso = bpy.data.objects["CAM_ISO_SW_SETBACK"]
    cam_roof_sw = bpy.data.objects["CAM_ROOFTOP_SW"]

    if render_stills:
        t0 = time.time()
        state_tags = [
            ("day", "00018_day"),
            ("dusk", "00351_dusk"),
            ("night_on", "00319_night_on"),
            ("night_off", "00320_night_off"),
        ]
        for st, tag in state_tags:
            apply_step9_lighting_state(sc, st)
            s_v = 64 if st != "day" else 56
            s_h = 64 if st != "day" else 52
            _render_still(cam_verify, ARCHIVE_OUT_DIR / f"v42_step9_verify_{tag}.png", 1136, 640, samples=s_v)
            _render_still(cam_hero,   ARCHIVE_OUT_DIR / f"v42_step9_hero_{tag}.png",   1600, 900, samples=s_h)
            print(f"[Step9 Stills] Finished state={st} ({time.time() - t0:.1f}s elapsed)")

        # Extra mood shots: Rooftop Dusk + SW Terrace Dusk & Night-ON
        apply_step9_lighting_state(sc, "dusk")
        _render_still(cam_roof_sw, ARCHIVE_OUT_DIR / "v42_step9_mood_rooftop_dusk.png", 1600, 900, samples=56)
        _render_still(cam_sw_iso,  ARCHIVE_OUT_DIR / "v42_step9_mood_sw_terrace_dusk.png", 1600, 900, samples=56)

        apply_step9_lighting_state(sc, "night_on")
        _render_still(cam_sw_iso,  ARCHIVE_OUT_DIR / "v42_step9_mood_sw_terrace_night.png", 1600, 900, samples=64)
        print(f"[Step9 Stills] All 11 four-state & mood stills finished in {time.time() - t0:.1f}s")

    if render_macros:
        t1 = time.time()
        # Macro 1 Day
        apply_step9_lighting_state(sc, "day")
        _render_still(macro_cams["M1_283AndSconces"], ARCHIVE_OUT_DIR / "v42_step9_macro1_283_sconces_day.png", 1200, 900, samples=56)

        # Macro 7 Rooftop Dusk
        apply_step9_lighting_state(sc, "dusk")
        _render_still(macro_cams["M7_RooftopDusk"], ARCHIVE_OUT_DIR / "v42_step9_macro7_rooftop_dusk.png", 1200, 900, samples=60)

        # Macros 1-Night, 2, 3, 4, 5, 6, 8 in Night-ON (00319)
        apply_step9_lighting_state(sc, "night_on")
        night_macro_jobs = [
            ("M1_283AndSconces",       "v42_step9_macro1_283_sconces_night.png"),
            ("M2_CleanLightboxShrubs", "v42_step9_macro2_clean_lightbox_shrubs.png"),
            ("M3_PetShopRackTactile",  "v42_step9_macro3_petshop_rack_tactile.png"),
            ("M4_WestShopsNight",      "v42_step9_macro4_west_shops_night.png"),
            ("M5_BalconyCornerVines",  "v42_step9_macro5_balcony_corner_vines.png"),
            ("M6_SWSetbackBillboard",  "v42_step9_macro6_sw_setback_billboard.png"),
            ("M8_EastPlateDuctLamp",   "v42_step9_macro8_east_plate_duct_lamp.png"),
        ]
        for cam_key, fname in night_macro_jobs:
            _render_still(macro_cams[cam_key], ARCHIVE_OUT_DIR / fname, 1200, 900, samples=64)
        # Also render South Vending Machine night close-up for full lightbox sRGB verification!
        cam_vend = bpy.data.objects.get("Cam_S8v42_CU_SouthVending")
        if cam_vend is not None:
            _render_still(cam_vend, ARCHIVE_OUT_DIR / "v42_step9_cu_south_vending_night.png", 1200, 900, samples=64)
        print(f"[Step9 Macros] All 10 1:1 macro stills finished in {time.time() - t1:.1f}s")

    if render_video:
        tt_meta = render_v42_step9_night_turntable_360(
            sc, col_cams, ARCHIVE_OUT_DIR, n_frames=120, fps=24, res_x=1920, res_y=1080, samples=20
        )
        geom_payload["turntable_night_mp4"] = tt_meta
        geom_audit_path.write_text(json.dumps(geom_payload, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"[Step9 Video] Encoded Night 360 MP4: {tt_meta}")

    # Restore saved blend default state (`night_on`) so blend file stays consistent if reopened
    apply_step9_lighting_state(sc, "night_on")


if __name__ == "__main__":
    main()
