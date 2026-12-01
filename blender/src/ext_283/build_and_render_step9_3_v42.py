"""v42 Step 9.3 Pixel-Matched Builder, Dual BVH Auditor & Core Renderer (`ext_283`).

Strictly opens D:/283_World/blender/scenes/step9_2_v42_ext_283.blend (read-only!)
Saves to       D:/283_World/blender/scenes/step9_3_v42_ext_283.blend.
ZERO edits to the 367 sealed 283 building structure meshes & 5 sealed interiors (415,025 tris).
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import bpy

SRC_ROOT = Path(__file__).resolve().parent.parent
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ext_283.build_and_audit_step7_v42 import _render_still
from ext_283.build_and_audit_step9_v42 import _enable_cycles_gpu
from ext_283.build_and_render_step9_2_v42 import apply_step9_2_state, run_step9_2_bvh_audit
from ext_283.coords import WORLD_ROOT
from ext_283.step7_materials import srgb
from ext_283.step9_3_pixel_accurate_v42 import apply_all_step9_3_pixel_fixes
from ext_283.step9_lighting_v42 import _set_sign_emission

STEP9_2_BLEND_IN = WORLD_ROOT / "blender" / "scenes" / "step9_2_v42_ext_283.blend"
STEP9_3_BLEND_OUT = WORLD_ROOT / "blender" / "scenes" / "step9_3_v42_ext_283.blend"
OUT_DIR = WORLD_ROOT / "blender" / "renders" / "v42_video_archive" / "04_step9_v42" / "step9_3_pixel_match"


def apply_step9_3_state(sc: bpy.types.Scene, state: str, emit_0010_mats: list[str]) -> None:
    apply_step9_2_state(sc, state, emit_0010_mats)

    # 1. Fix 2F West Pendant Opal BSDF Emission cleanly across Day / Dusk / Night (NO pitch-black day cylinders!)
    m_op = bpy.data.materials.get("Mat_S9_Pendant_Opal")
    if m_op and m_op.use_nodes:
        bsdf = m_op.node_tree.nodes.get("S93_Pendant_BSDF")
        if bsdf is not None:
            if state == "day":
                bsdf.inputs["Base Color"].default_value = srgb(246, 240, 228)
                bsdf.inputs["Emission Strength"].default_value = 0.08
            elif state == "dusk":
                bsdf.inputs["Emission Color"].default_value = srgb(255, 208, 134)
                bsdf.inputs["Emission Strength"].default_value = 6.5
            else:
                bsdf.inputs["Emission Color"].default_value = srgb(255, 198, 118)
                bsdf.inputs["Emission Strength"].default_value = 12.0

    # 2. Brighter Airy Sky-Blue-White Day `2 8 3` Window & Richer Golden Amber Night `2 8 3` (`05_283_window_wood.png`!)
    mat_sh = bpy.data.materials.get("Mat_S92_283_SheerCurtain")
    if mat_sh and mat_sh.use_nodes:
        bsdf_sh = mat_sh.node_tree.nodes.get("S92_Sheer_BSDF")
        op_sh = mat_sh.node_tree.nodes.get("S92_Sheer_Opacity")
        if bsdf_sh and op_sh:
            if state == "day":
                bsdf_sh.inputs["Base Color"].default_value = srgb(212, 232, 246)
                bsdf_sh.inputs["Emission Color"].default_value = srgb(198, 226, 244)
                bsdf_sh.inputs["Emission Strength"].default_value = 0.62
                op_sh.inputs["Fac"].default_value = 0.50
            elif state == "dusk":
                bsdf_sh.inputs["Base Color"].default_value = srgb(252, 218, 162)
                bsdf_sh.inputs["Emission Color"].default_value = srgb(255, 216, 136)
                bsdf_sh.inputs["Emission Strength"].default_value = 1.25
                op_sh.inputs["Fac"].default_value = 0.50
            elif state == "night_on":
                bsdf_sh.inputs["Base Color"].default_value = srgb(255, 232, 168)
                bsdf_sh.inputs["Emission Color"].default_value = srgb(255, 218, 128)
                bsdf_sh.inputs["Emission Strength"].default_value = 3.55
                op_sh.inputs["Fac"].default_value = 0.56
            else:
                bsdf_sh.inputs["Base Color"].default_value = srgb(76, 86, 126)
                bsdf_sh.inputs["Emission Color"].default_value = srgb(74, 84, 124)
                bsdf_sh.inputs["Emission Strength"].default_value = 0.14
                op_sh.inputs["Fac"].default_value = 0.44

    # 3. Sync Dry Cleaner Glass: Deep dark clear glass in Day, warm peach pleated glow at Night (`04_dry_cleaner_glass.png`!)
    m_cg = bpy.data.materials.get("Mat_S7_Glass_CleanBlueGrey")
    if m_cg and m_cg.use_nodes:
        nt = m_cg.node_tree
        c_bsdf = nt.nodes.get("S93_CleanCurtain_BSDF")
        c_op = nt.nodes.get("S93_CleanCurtain_Opacity")
        b_bsdf = nt.nodes.get("S93_CleanCyanBand_BSDF")
        if c_bsdf and c_op and b_bsdf:
            if state == "day":
                c_bsdf.inputs["Base Color"].default_value = srgb(44, 54, 68)
                c_bsdf.inputs["Emission Strength"].default_value = 0.0
                c_op.inputs["Fac"].default_value = 0.12
                b_bsdf.inputs["Emission Strength"].default_value = 0.22
            elif state == "dusk":
                c_bsdf.inputs["Base Color"].default_value = srgb(188, 148, 118)
                c_bsdf.inputs["Emission Color"].default_value = srgb(255, 214, 168)
                c_bsdf.inputs["Emission Strength"].default_value = 0.55
                c_op.inputs["Fac"].default_value = 0.34
                b_bsdf.inputs["Emission Strength"].default_value = 0.35
            else:
                c_bsdf.inputs["Base Color"].default_value = srgb(248, 224, 206)
                c_bsdf.inputs["Emission Color"].default_value = srgb(255, 224, 194)
                c_bsdf.inputs["Emission Strength"].default_value = 1.65
                c_op.inputs["Fac"].default_value = 0.54
                b_bsdf.inputs["Emission Strength"].default_value = 0.45

    # 4. Keep Corridor Interior Dark & Moody while the 3 Bright Turquoise Steps Pop (`03_corridor_steps.png`!)
    st_light = bpy.data.objects.get("Street_CorrGreenSteps_Fill")
    if st_light is not None:
        st_light.data.energy = 3.5 if state == "day" else 14.0
        st_light.hide_render = False

    # 5. Crisp S05b Banner & S07 Poster & Pet Hours Card Emissions
    if state == "day":
        _set_sign_emission("Mat_S7_Sign_S05b_CleanDiscount", 0.42)
        _set_sign_emission("Mat_S93_CleanLeftPoster", 0.22)
        _set_sign_emission("Mat_S7_Sign_S07_PetPoster", 0.26)
        _set_sign_emission("Mat_S93_PetHoursCard", 0.30)
        _set_sign_emission("Mat_S7_Sign_S01_283", 0.88, tint_rgb=(255, 240, 120))
    elif state == "dusk":
        _set_sign_emission("Mat_S7_Sign_S05b_CleanDiscount", 0.45)
        _set_sign_emission("Mat_S93_CleanLeftPoster", 0.35)
        _set_sign_emission("Mat_S7_Sign_S07_PetPoster", 0.38)
        _set_sign_emission("Mat_S93_PetHoursCard", 0.28)
        _set_sign_emission("Mat_S7_Sign_S01_283", 0.88, tint_rgb=(255, 232, 112))
    else:
        _set_sign_emission("Mat_S7_Sign_S05b_CleanDiscount", 1.10)
        _set_sign_emission("Mat_S93_CleanLeftPoster", 0.85)
        _set_sign_emission("Mat_S7_Sign_S07_PetPoster", 0.58)
        _set_sign_emission("Mat_S93_PetHoursCard", 0.52)
        if state == "night_on":
            _set_sign_emission("Mat_S7_Sign_S01_283", 1.15, tint_rgb=(255, 212, 86))
        else:
            _set_sign_emission("Mat_S7_Sign_S01_283", 0.30, tint_rgb=(238, 222, 136))

    bpy.context.view_layer.update()


def main() -> None:
    t0 = time.time()
    audit_only = "--audit-only" in sys.argv
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(STEP9_2_BLEND_IN))
    sc = bpy.context.scene
    dev = _enable_cycles_gpu(sc)

    col_shell = bpy.data.collections["Shell_Static"]
    col_details = bpy.data.collections["Gate1B_Details"]
    col_step7 = bpy.data.collections["Step7_BareBuilding"]
    col_ref = bpy.data.collections["Audit_Reference"]
    col_street = bpy.data.collections["Step8_Streetscape_Curb"]
    col_props = bpy.data.collections["Step8_EastSouth_LifeProps"]
    col_placeholder = bpy.data.collections["Env_Surroundings_Placeholder"]

    # Find existing SCSP 0010 emissive mats already imported in step9_2_v42_ext_283.blend
    emit_0010_mats = [m.name for m in bpy.data.materials if m.name.startswith("Mat_S91_0010_") and m.name.endswith("_Emit")]

    # Apply all Step 9.3 Pixel-Accurate Fixes (ZERO edits to 367 sealed building meshes!)
    apply_all_step9_3_pixel_fixes(col_street)

    # Strict Dual BVH = 0 Audit
    bvh_res = run_step9_2_bvh_audit(col_shell, col_details, col_step7, col_ref, col_street, col_props, col_placeholder)
    apply_step9_3_state(sc, "night_on", emit_0010_mats)

    bpy.ops.wm.save_as_mainfile(filepath=str(STEP9_3_BLEND_OUT))
    (OUT_DIR / "step9_3_bvh_audit.json").write_text(
        json.dumps({"stage": "v42 Step 9.3 Pixel-Matched 1:1 Front Polish", "cycles_device": dev, "bvh_audit": bvh_res}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print("=" * 78)
    print(f"[v42 Step 9.3] Saved: {STEP9_3_BLEND_OUT}")
    print(f"  Overall BVH PASS             : {bvh_res['overall_bvh_pass']}")
    print(f"  Sealed Building Intact       : {bvh_res['sealed_building_count']} / 367")
    print(f"  Curb/Props vs 283 (>4/0mm)   : {bvh_res['curb_props_vs_283_gt4mm']} / {bvh_res['curb_props_vs_283_strict0mm']}")
    if bvh_res["curb_props_vs_283_hits"]:
        print(f"  HITS                         : {bvh_res['curb_props_vs_283_hits'][:8]}")
    print(f"  All vs 5 Indoors (>4/0mm)    : {bvh_res['all_vs_5_indoors_gt4mm']} / {bvh_res['all_vs_5_indoors_strict0mm']} ({bvh_res['total_indoor_ref_tris']:,} tris)")
    print(f"  tree_intrusions              : {bvh_res['tree_intrusions']} ({bvh_res['tree_boundary_violations']})")
    print("=" * 78)
    if not bvh_res["overall_bvh_pass"]:
        raise RuntimeError("Step 9.3 Dual BVH audit FAILED!")
    if audit_only:
        return

    # Render all 4 states at Cam_Verify_00018 & CAM_HERO_SHOWCASE (1136x640 @ 64s & 1600x900 @ 56s)
    cam_v = bpy.data.objects["Cam_Verify_00018"]
    cam_h = bpy.data.objects["CAM_HERO_SHOWCASE"]

    for st_key, tag in [
        ("day",       "00018_day"),
        ("dusk",      "00351_dusk"),
        ("night_on",  "00319_night_on"),
        ("night_off", "00320_night_off"),
    ]:
        apply_step9_3_state(sc, st_key, emit_0010_mats)
        _render_still(cam_v, OUT_DIR / f"s93_verify_{tag}.png", 1136, 640, samples=64)
        _render_still(cam_h, OUT_DIR / f"s93_hero_{tag}.png", 1600, 900, samples=56)
        print(f"[Step 9.3 Render] Finished {st_key} ({time.time() - t0:.1f}s elapsed)")

    print(f"[Step 9.3] All 8 showcase renders finished in {time.time() - t0:.1f}s!")


if __name__ == "__main__":
    main()
