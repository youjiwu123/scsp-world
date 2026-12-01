"""v42 Step 9.1 Hero Front Polish Builder, Dual BVH Auditor & Showcase Renderer (`ext_283`).

Opens D:/283_World/blender/scenes/step9_v42_ext_283.blend (read-only!)
Saves D:/283_World/blender/scenes/step9_1_v42_ext_283.blend.
Renders core showcase stills (4-state 00018, 4-state HERO, 2x Day/Night 1:1 Hero Front Close-Ups).
Does NOT re-render 360 video until user approves the new visual quality!
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

SRC_ROOT = Path(__file__).resolve().parent.parent
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ext_283.build_and_audit_step7 import _aabb_hit, _make_cam, _world_bvh
from ext_283.build_and_audit_step7_v42 import _render_still
from ext_283.build_and_audit_step9_v42 import _enable_cycles_gpu
from ext_283.coords import WORLD_ROOT
from ext_283.step9_1_hero_front_v42 import (
    apply_option2_lower_kutsuya_sign,
    import_textured_scsp_0010_interior,
    rebuild_hero_pet_rack_pots_and_notices,
    rebuild_hero_trees_aligned_00018,
    upgrade_glass_frames_and_glossy_reflections,
)
from ext_283.step9_lighting_v42 import (
    _create_area_light,
    _set_sign_emission,
    apply_step9_lighting_state,
)

STEP9_BLEND_IN = WORLD_ROOT / "blender" / "scenes" / "step9_v42_ext_283.blend"
STEP9_1_BLEND_OUT = WORLD_ROOT / "blender" / "scenes" / "step9_1_v42_ext_283.blend"
OUT_DIR = WORLD_ROOT / "blender" / "renders" / "v42_video_archive" / "04_step9_v42" / "step9_1_hero_polish"


def _add_real_0010_interior_lights(col_off: bpy.types.Collection) -> list[str]:
    """Add real Cycles fluorescent ceiling lights INSIDE the official textured 0010 office room
    so `2 8 3` and west 2F windows show true illuminated architectural depth in 00319 (and real dark room in 00320)!
    """
    added = []
    for nm in (
        "Office2F_Real0010_Ceil_NW",
        "Office2F_Real0010_Ceil_NE",
        "Office2F_Real0010_Ceil_Mid",
        "Office2F_Real0010_BounceUp",
        "Office2F_Real0010_WallFill",
    ):
        o = bpy.data.objects.get(nm)
        if o is not None:
            bpy.data.objects.remove(o, do_unlink=True)

    # 3 real fluorescent ceiling downlights inside 0010 (Z=5.65 m, inside ceiling ~5.90 m!)
    specs = [
        ("Office2F_Real0010_Ceil_NW",  (-1.10,  2.10, 5.64), (-1.10,  2.10, 3.20), 2.1, 0.9, (1.0, 0.90, 0.70), 420.0),
        ("Office2F_Real0010_Ceil_NE",  ( 1.25,  2.10, 5.64), ( 1.25,  2.10, 3.20), 2.1, 0.9, (1.0, 0.90, 0.70), 420.0),
        ("Office2F_Real0010_Ceil_Mid", ( 0.05, -0.60, 5.64), ( 0.05, -0.60, 3.20), 3.4, 1.4, (1.0, 0.88, 0.66), 360.0),
        # Soft upward bounce so the real 0010 white ceiling & fluorescent housing glow visibly from street eye level!
        ("Office2F_Real0010_BounceUp", ( 0.05,  2.35, 4.55), ( 0.05,  2.20, 5.90), 3.6, 1.2, (1.0, 0.91, 0.72), 260.0),
        # Gentle interior fill aimed slightly toward rear office wall/desks so room depth reads clearly from outside!
        ("Office2F_Real0010_WallFill", ( 0.05,  3.20, 5.10), ( 0.05, -2.50, 4.20), 3.6, 1.0, (1.0, 0.89, 0.68), 320.0),
    ]
    for nm, loc, tgt, sx, sy, col, en in specs:
        lo = _create_area_light(col_off, nm, loc, tgt, sx, sy, col, en, spread_deg=145.0)
        lo["base_night_energy"] = en
        added.append(nm)
    return added


def apply_step9_1_crisp_state(sc: bpy.types.Scene, state: str, emit_0010_mats: list[str]) -> None:
    """Apply Step 9 base state + Step 9.1 crisp clarity, dappled tree-shadow sun angle, & real 0010 office lights!"""
    apply_step9_lighting_state(sc, state)

    # Keep Blender Compositor glare OFF in Step 9.1 raw renders -> zero haze, razor-sharp crispness!
    sc.use_nodes = False

    # Slightly punchier AgX look for crisp anime clarity (zero muddy grey veil!)
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass

    sun_key = bpy.data.objects["Sun_Env_Key"]
    sun_fill = bpy.data.objects["Sun_Env_Fill"]

    if state == "day":
        # Crisp sunlight angled from front-left (east-north-east) casting dappled tree shadows onto Pet Shop frosted glass!
        sun_key.data.energy = 4.4
        sun_key.data.color = (1.0, 0.985, 0.94)
        sun_key.data.angle = math.radians(1.4)
        sun_key.rotation_euler = (math.radians(52.0), math.radians(10.0), math.radians(-130.0))
        sun_fill.data.energy = 0.62
        sun_fill.data.color = (0.80, 0.91, 1.0)
        # Keep real 0010 interior subtly cool-daylit inside so ALL three `2 8 3` letters pop crisply against true room depth!
        for nm, fac in [
            ("Office2F_Real0010_Ceil_NW", 0.16),
            ("Office2F_Real0010_Ceil_NE", 0.16),
            ("Office2F_Real0010_BounceUp", 0.08),
            ("Office2F_Real0010_WallFill", 0.24),
        ]:
            lo = bpy.data.objects.get(nm)
            if lo is not None:
                lo.data.energy = float(lo.get("base_night_energy", 200.0)) * fac
                lo.data.color = (0.76, 0.90, 1.0)
                lo.hide_render = False
                lo.hide_viewport = False
        bpy.data.collections["LightGroup_Office_2F"].hide_render = False
        bpy.data.collections["LightGroup_Office_2F"].hide_viewport = False
        for nm in ("Office2F_Spill_283_North", "Office2F_Spill_TreeWin_North", "Office2F_Spill_West0010_N", "Office2F_Spill_West0010_S"):
            lo = bpy.data.objects.get(nm)
            if lo is not None:
                lo.data.energy = 0.0
                lo.hide_render = True
        for em_nm in emit_0010_mats:
            _set_sign_emission(em_nm, 0.9, tint_rgb=(210, 232, 248))
        _set_sign_emission("Mat_S7_Sign_S01_283", 0.85, tint_rgb=(255, 236, 96))

    elif state == "dusk":
        # Rich low golden sunset from front-left casting long dappled tree shadows across Pet Shop frosted film & clapboard!
        sun_key.data.energy = 5.2
        sun_key.data.color = (1.0, 0.50, 0.20)
        sun_key.data.angle = math.radians(1.8)
        sun_key.rotation_euler = (math.radians(73.0), math.radians(6.0), math.radians(-124.0))
        sun_fill.data.energy = 0.42
        sun_fill.data.color = (0.78, 0.52, 0.74)
        for nm, fac in [
            ("Office2F_Real0010_Ceil_NW", 0.34),
            ("Office2F_Real0010_Ceil_NE", 0.34),
            ("Office2F_Real0010_Ceil_Mid", 0.38),
            ("Office2F_Real0010_BounceUp", 0.20),
            ("Office2F_Real0010_WallFill", 0.40),
        ]:
            lo = bpy.data.objects.get(nm)
            if lo is not None:
                lo.data.energy = float(lo.get("base_night_energy", 200.0)) * fac
                lo.data.color = (1.0, 0.82, 0.50)
                lo.hide_render = False
        for em_nm in emit_0010_mats:
            _set_sign_emission(em_nm, 3.8, tint_rgb=(255, 218, 134))
        _set_sign_emission("Mat_S7_Sign_S01_283", 0.92, tint_rgb=(255, 224, 86))

    elif state == "night_on":
        if sc.world and sc.world.use_nodes:
            for n in sc.world.node_tree.nodes:
                if n.type == "BACKGROUND" and n.inputs["Strength"].default_value < 0.8:
                    n.inputs["Strength"].default_value = 0.34
        sun_key.data.energy = 0.38
        sun_key.data.color = (0.44, 0.48, 1.0)
        sun_fill.data.energy = 0.16
        sun_fill.data.color = (0.42, 0.44, 0.96)
        # Warm honey-gold illumination inside real 0010 room (ZERO ceiling whiteout so `2 8 3` stays razor-sharp!)
        for nm, fac in [
            ("Office2F_Real0010_Ceil_NW", 0.65),
            ("Office2F_Real0010_Ceil_NE", 0.65),
            ("Office2F_Real0010_Ceil_Mid", 0.75),
            ("Office2F_Real0010_BounceUp", 0.38),
            ("Office2F_Real0010_WallFill", 0.72),
        ]:
            lo = bpy.data.objects.get(nm)
            if lo is not None:
                lo.data.energy = float(lo.get("base_night_energy", 300.0)) * fac
                lo.data.color = (1.0, 0.82, 0.48)
                lo.hide_render = False
                lo.hide_viewport = False
        for em_nm in emit_0010_mats:
            _set_sign_emission(em_nm, 9.0, tint_rgb=(255, 226, 152))
        _set_sign_emission("Mat_S7_Sign_S01_283", 0.85, tint_rgb=(244, 180, 42))

    else:
        if sc.world and sc.world.use_nodes:
            for n in sc.world.node_tree.nodes:
                if n.type == "BACKGROUND" and n.inputs["Strength"].default_value < 0.8:
                    n.inputs["Strength"].default_value = 0.34
        sun_key.data.energy = 0.38
        sun_key.data.color = (0.44, 0.48, 1.0)
        sun_fill.data.energy = 0.16
        sun_fill.data.color = (0.42, 0.44, 0.96)
        bpy.data.collections["LightGroup_Office_2F"].hide_render = False
        for lo in bpy.data.collections["LightGroup_Office_2F"].objects:
            if lo.type == "LIGHT":
                if lo.name == "Office2F_Real0010_WallFill":
                    lo.data.energy = 26.0
                    lo.data.color = (0.58, 0.64, 1.0)
                    lo.hide_render = False
                else:
                    lo.data.energy = 0.0
                    lo.hide_render = True
        for em_nm in emit_0010_mats:
            _set_sign_emission(em_nm, 0.0)
        _set_sign_emission("Mat_S7_Sign_S01_283", 0.32, tint_rgb=(242, 224, 134))

    # Crisp balanced Pet Shop & S02 glow under Medium High Contrast (zero whiteout on Dogs&Cats, S07 poster, or クリーニング!)
    if state in ("night_on", "night_off"):
        for i in range(3):
            lo = bpy.data.objects.get(f"Street_PetShop_Int_{i}")
            if lo is not None:
                lo.data.energy = 115.0
        _set_sign_emission("Mat_S7_Pet_IntWall", 0.28, tint_rgb=(228, 192, 152))
        _set_sign_emission("Mat_S7_Sign_S06_PetGlassText", 2.20, tint_rgb=(255, 252, 246))
        _set_sign_emission("Mat_S7_Sign_S07_PetPoster", 0.55)
        _set_sign_emission("Mat_S7_Sign_S02_CleanFascia", 2.75, tint_rgb=(232, 244, 255))
        _set_sign_emission("Mat_S7_Sign_S08_Kutsuya", 0.55, tint_rgb=(255, 242, 224))
    elif state == "dusk":
        for i in range(3):
            lo = bpy.data.objects.get(f"Street_PetShop_Int_{i}")
            if lo is not None:
                lo.data.energy = 85.0
        _set_sign_emission("Mat_S7_Pet_IntWall", 0.25, tint_rgb=(244, 214, 174))
        _set_sign_emission("Mat_S7_Sign_S06_PetGlassText", 1.15, tint_rgb=(255, 252, 246))
        _set_sign_emission("Mat_S7_Sign_S08_Kutsuya", 0.18)
    else:
        _set_sign_emission("Mat_S7_Sign_S06_PetGlassText", 0.85, tint_rgb=(255, 255, 252))
        _set_sign_emission("Mat_S7_Sign_S08_Kutsuya", 0.0)

    bpy.context.view_layer.update()


def run_step9_1_bvh_audit(
    col_shell: bpy.types.Collection,
    col_details: bpy.types.Collection,
    col_step7: bpy.types.Collection,
    col_ref: bpy.types.Collection,
    col_street: bpy.types.Collection,
    col_props: bpy.types.Collection,
    col_placeholder: bpy.types.Collection,
) -> dict:
    """Strict Dual BVH = 0 re-audit after Hero Rack/Pots, Lowered S08, and Rebuilt Trees."""
    bpy.context.view_layer.update()
    sealed_objs = sorted([o for col in (col_shell, col_details, col_step7) for o in col.objects if o.type == "MESH"], key=lambda o: o.name)
    ref_objs = sorted([o for o in col_ref.objects if o.type == "MESH"], key=lambda o: o.name)
    active_objs = sorted([o for col in (col_street, col_props) for o in col.objects if o.type == "MESH"], key=lambda o: o.name)
    tree_names = sorted(o.name for o in col_street.objects if o.name.startswith("Step8_Tree_"))

    sealed_4 = {o.name: _world_bvh(o, 0.002) for o in sealed_objs}
    sealed_0 = {o.name: _world_bvh(o, 0.0) for o in sealed_objs}
    act_4 = {o.name: _world_bvh(o, 0.002) for o in active_objs}
    act_0 = {o.name: _world_bvh(o, 0.0) for o in active_objs}

    s8_vs_283_4, s8_vs_283_0 = [], []
    tree_hits = 0
    for oa in active_objs:
        t4, a0, a1, _ = act_4[oa.name]
        t0 = act_0[oa.name][0]
        for os_o in sealed_objs:
            ts4, b0, b1, _ = sealed_4[os_o.name]
            if not _aabb_hit(a0, a1, b0, b1):
                continue
            ov4 = t4.overlap(ts4)
            if ov4:
                s8_vs_283_4.append({"obj": oa.name, "sealed": os_o.name, "tris": len(ov4)})
            ov0 = t0.overlap(sealed_0[os_o.name][0])
            if ov0:
                s8_vs_283_0.append({"obj": oa.name, "sealed": os_o.name, "tris": len(ov0)})
                if oa.name in tree_names:
                    tree_hits += 1

    indoor_4, indoor_0, ref_tris = 0, 0, 0
    for robj in ref_objs:
        tr, r0, r1, rtris = _world_bvh(robj, 0.0)
        ref_tris += rtris
        for o in sealed_objs + active_objs:
            t4, a0, a1, _ = sealed_4[o.name] if o.name in sealed_4 else act_4[o.name]
            if not _aabb_hit(a0, a1, r0, r1):
                continue
            if t4.overlap(tr):
                indoor_4 += 1
            t0 = sealed_0[o.name][0] if o.name in sealed_0 else act_0[o.name][0]
            if t0.overlap(tr):
                indoor_0 += 1
                if o.name in tree_names:
                    tree_hits += 1

    # Check lowered S08 vs other sealed building parts (0mm!)
    s08_hits = []
    for check_nm in ("Step7_Sign_S08_Kutsuya", "Gate1B_1F_KutsuyaAwning"):
        oc = bpy.data.objects.get(check_nm)
        if oc and oc.name in sealed_0:
            tc, c0, c1, _ = sealed_0[oc.name]
            for os_o in sealed_objs:
                if os_o.name in ("Step7_Sign_S08_Kutsuya", "Gate1B_1F_KutsuyaAwning"):
                    continue
                ts, b0, b1, _ = sealed_0[os_o.name]
                if _aabb_hit(c0, c1, b0, b1) and tc.overlap(ts):
                    s08_hits.append({"a": oc.name, "b": os_o.name})

    tree_viol = []
    for tnm in tree_names:
        to = bpy.data.objects[tnm]
        pts = [to.matrix_world @ v.co for v in to.data.vertices]
        xs, ys = [p.x for p in pts], [p.y for p in pts]
        if "NorthLeft" in tnm and min(ys) < 5.050 - 1e-4:
            tree_viol.append(f"{tnm}: min_y={min(ys):.4f}")
        if "NorthLeft_02" in tnm and min(xs) < 2.200:
            tree_viol.append(f"{tnm}: min_x={min(xs):.4f}")
        if "WestAlley" in tnm and max(xs) > -5.200:
            tree_viol.append(f"{tnm}: max_x={max(xs):.4f}")

    placeholder_camera_invisible = all((not po.visible_camera) and (not po.visible_shadow) and po.hide_viewport for po in col_placeholder.objects)

    ok = (
        len(sealed_objs) == 367
        and len(s8_vs_283_4) == 0
        and len(s8_vs_283_0) == 0
        and indoor_4 == 0
        and indoor_0 == 0
        and len(s08_hits) == 0
        and tree_hits == 0
        and len(tree_viol) == 0
        and placeholder_camera_invisible
    )
    return {
        "overall_bvh_pass": ok,
        "sealed_building_count": len(sealed_objs),
        "curb_props_vs_283_gt4mm": len(s8_vs_283_4),
        "curb_props_vs_283_strict0mm": len(s8_vs_283_0),
        "curb_props_vs_283_hits": s8_vs_283_0[:15],
        "all_vs_5_indoors_gt4mm": indoor_4,
        "all_vs_5_indoors_strict0mm": indoor_0,
        "total_indoor_ref_tris": ref_tris,
        "s08_lowered_hits": s08_hits,
        "tree_intrusions": tree_hits + len(tree_viol),
        "tree_boundary_violations": tree_viol,
        "placeholder_camera_invisible_glossy_only": placeholder_camera_invisible,
    }


def main() -> None:
    audit_only = "--audit-only" in sys.argv
    bpy.ops.wm.open_mainfile(filepath=str(STEP9_BLEND_IN))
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
    col_off = bpy.data.collections["LightGroup_Office_2F"]

    # 1. Real Textured Official 0010 Interior behind 283 & West 2F Windows + Real Interior Ceiling Lights
    _, emit_0010_mats = import_textured_scsp_0010_interior()
    _add_real_0010_interior_lights(col_off)

    # 2. Micro-Dust Realistic Glass + Pet Shop Lower-72% Frosted Film + Bright Metallic Aluminum Frames + Glossy-Only Street Reflections
    upgrade_glass_frames_and_glossy_reflections(col_placeholder)

    # 3. Hero 5-Tier Pet Shop Outdoor Rack + Sculpted Ribbed Terracotta Pots + True 3D Botanical Leaves + Notices
    rebuild_hero_pet_rack_pots_and_notices(col_street)

    # 4. Option 2: Lowered & Slimmed West `靴屋` Signboard (Z[2.52, 4.18], 0% stretch)
    s08_meta = apply_option2_lower_kutsuya_sign()

    # 5. Natural Graceful Zelkova Street Trees aligned to 00018.jpg (dappled shadows + Dual BVH = 0)
    rebuild_hero_trees_aligned_00018(col_street)

    # 6. Dedicated Hero Front Close-Up Cameras
    cam_cu_pet = _make_cam(col_cams, "Cam_S91_CU_PetRackPotsGlass", (-0.15, 7.85, 1.32), (0.08, 3.85, 1.05), lens=32.0)
    cam_cu_283 = _make_cam(col_cams, "Cam_S91_CU_283RealInterior",  (-1.80, 9.60, 4.25), (0.15, 3.60, 4.45), lens=36.0)
    cam_cu_pet.data.clip_end = 500.0
    cam_cu_283.data.clip_end = 500.0

    # 7. Strict Dual BVH = 0 Re-Verification!
    bvh = run_step9_1_bvh_audit(col_shell, col_details, col_step7, col_ref, col_street, col_props, col_placeholder)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    audit_payload = {
        "stage": "v42 Step 9.1 Hero Front Polish (Real 0010 Interior, Micro-Dust & Split Frosted Glass, Hero 5-Tier Pet Rack & 3D Botanical Pots, Lowered S08, Aligned Airy Trees)",
        "cycles_device": device_tag,
        "s08_option2": s08_meta,
        "bvh_audit": bvh,
    }
    (OUT_DIR / "step9_1_bvh_audit.json").write_text(json.dumps(audit_payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # Save step9_1_v42_ext_283.blend (defaulting in night_on state)
    apply_step9_1_crisp_state(sc, "night_on", emit_0010_mats)
    sc.camera = bpy.data.objects["CAM_HERO_SHOWCASE"]
    bpy.ops.wm.save_as_mainfile(filepath=str(STEP9_1_BLEND_OUT))

    print("=" * 78)
    print(f"[v42 Step 9.1] Saved: {STEP9_1_BLEND_OUT}")
    print(f"  Overall BVH PASS             : {bvh['overall_bvh_pass']}")
    print(f"  Sealed Building Intact       : {bvh['sealed_building_count']} / 367")
    print(f"  Curb/Props vs 283 (>4/0mm)   : {bvh['curb_props_vs_283_gt4mm']} / {bvh['curb_props_vs_283_strict0mm']}")
    if bvh["curb_props_vs_283_hits"]:
        print(f"    HITS: {bvh['curb_props_vs_283_hits']}")
    print(f"  All vs 5 Indoors (>4/0mm)    : {bvh['all_vs_5_indoors_gt4mm']} / {bvh['all_vs_5_indoors_strict0mm']} ({bvh['total_indoor_ref_tris']:,} tris)")
    print(f"  Lowered S08 Collisions       : {bvh['s08_lowered_hits']}")
    print(f"  tree_intrusions              : {bvh['tree_intrusions']} ({bvh['tree_boundary_violations']})")
    print(f"  Glossy-Only Placeholder OK   : {bvh['placeholder_camera_invisible_glossy_only']}")
    print("=" * 78)

    if audit_only or not bvh["overall_bvh_pass"]:
        if not bvh["overall_bvh_pass"]:
            print("[v42 Step 9.1] ABORTING RENDERS: BVH audit failed!")
        return

    t0 = time.time()
    cam_v = bpy.data.objects["Cam_Verify_00018"]
    cam_h = bpy.data.objects["CAM_HERO_SHOWCASE"]

    for st, tag in [("day", "00018_day"), ("dusk", "00351_dusk"), ("night_on", "00319_night_on"), ("night_off", "00320_night_off")]:
        apply_step9_1_crisp_state(sc, st, emit_0010_mats)
        _render_still(cam_v, OUT_DIR / f"s91_verify_{tag}.png", 1136, 640, samples=64)
        _render_still(cam_h, OUT_DIR / f"s91_hero_{tag}.png",   1600, 900, samples=56)
        if st in ("day", "night_on"):
            _render_still(cam_cu_pet, OUT_DIR / f"s91_cu_pet_rack_pots_{tag}.png", 1400, 1000, samples=64)
            _render_still(cam_cu_283, OUT_DIR / f"s91_cu_283_real0010_{tag}.png",  1400, 1000, samples=64)
        print(f"[Step 9.1 Render] Finished {st} ({time.time() - t0:.1f}s elapsed)")

    # Restore night_on state
    apply_step9_1_crisp_state(sc, "night_on", emit_0010_mats)
    print(f"[Step 9.1] All 12 core showcase renders finished in {time.time() - t0:.1f}s!")


if __name__ == "__main__":
    main()
