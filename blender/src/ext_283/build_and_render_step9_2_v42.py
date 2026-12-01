"""v42 Step 9.2 Comprehensive Non-Structural Polish Builder, Dual BVH Auditor & Core Renderer (`ext_283`).

Strictly opens D:/283_World/blender/scenes/step9_1_v42_ext_283.blend (read-only!)
Saves to       D:/283_World/blender/scenes/step9_2_v42_ext_283.blend.
ZERO edits to the 367 sealed 283 building structure meshes!
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import bpy

SRC_ROOT = Path(__file__).resolve().parent.parent
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ext_283.build_and_audit_step7 import _aabb_hit, _make_cam, _world_bvh
from ext_283.build_and_audit_step7_v42 import _render_still
from ext_283.build_and_audit_step9_v42 import _enable_cycles_gpu
from ext_283.coords import WORLD_ROOT
from ext_283.step7_materials import srgb
from ext_283.step9_1_hero_front_v42 import import_textured_scsp_0010_interior
from ext_283.step9_2_fixes_v42 import (
    apply_lived_in_weathering_materials,
    fix_corridor_green_steps_and_dry_cleaner,
    fix_glass_grime_pet_pancakes_s06_and_283_sheer,
    rebuild_00018_exact_trees_shrubs_and_ivy,
    rebuild_authentic_pet_rack_and_lush_pots,
)
from ext_283.step9_lighting_v42 import _create_point_light, _set_sign_emission
from ext_283.build_and_render_step9_1_v42 import apply_step9_1_crisp_state

STEP9_1_BLEND_IN = WORLD_ROOT / "blender" / "scenes" / "step9_1_v42_ext_283.blend"
STEP9_2_BLEND_OUT = WORLD_ROOT / "blender" / "scenes" / "step9_2_v42_ext_283.blend"
OUT_DIR = WORLD_ROOT / "blender" / "renders" / "v42_video_archive" / "04_step9_v42" / "step9_2_full_fixes"


def _set_calm_twilight_sky(sc: bpy.types.Scene, state: str) -> None:
    """Fix #35: Replace electric-blue night sky & harsh dusk with calm, low-saturation anime sky tones!"""
    if not (sc.world and sc.world.use_nodes):
        return
    nt = sc.world.node_tree
    rmp = next((n for n in nt.nodes if n.type == "VALTORGB"), None)
    bgs = [n for n in nt.nodes if n.type == "BACKGROUND"]
    if rmp is None:
        return
    elems = rmp.color_ramp.elements
    if state in ("night_on", "night_off"):
        # Calm muted anime twilight grey-indigo-violet (#2c325e -> #1f254a -> #151938, ZERO electric blue!)
        if len(elems) >= 3:
            elems[0].color = srgb(58, 56, 98)
            elems[1].color = srgb(42, 46, 86)
            elems[2].color = srgb(24, 28, 60)
        for bg in bgs:
            if bg.inputs["Strength"].default_value > 0.7:
                bg.inputs["Strength"].default_value = 0.92
            else:
                bg.inputs["Strength"].default_value = 0.36
    elif state == "dusk":
        # Soft dreamy anime apricot-rose dusk sky (less garish neon orange!)
        if len(elems) >= 4:
            elems[0].color = srgb(248, 186, 134)
            elems[1].color = srgb(234, 152, 126)
            elems[2].color = srgb(174, 134, 162)
            elems[3].color = srgb(104, 98, 144)


def _set_s06_night_contrast(state: str) -> None:
    """In official 00319/00320, `Dogs & Cats` appears as subtle dark cool-lavender-slate over warm lit glass!"""
    mat = bpy.data.materials.get("Mat_S7_Sign_S06_PetGlassText")
    if not (mat and mat.use_nodes):
        return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return
    # Add/reuse a clean state tint multiplier on Base Color for S06
    t_node = nt.nodes.get("S92_S06_ColorTint")
    if t_node is None and bsdf.inputs["Base Color"].is_linked:
        src = bsdf.inputs["Base Color"].links[0].from_socket
        t_node = nt.nodes.new("ShaderNodeMix")
        t_node.name = "S92_S06_ColorTint"
        t_node.data_type = "RGBA"
        t_node.blend_type = "MULTIPLY"
        r_ins = [s for s in t_node.inputs if s.type == "RGBA"]
        r_out = [s for s in t_node.outputs if s.type == "RGBA"][0]
        nt.links.new(src, r_ins[0])
        nt.links.new(r_out, bsdf.inputs["Base Color"])
    if t_node is not None:
        r_ins = [s for s in t_node.inputs if s.type == "RGBA"]
        if state in ("night_on", "night_off"):
            t_node.inputs[0].default_value = 1.0
            r_ins[1].default_value = srgb(98, 94, 134)  # Cool slate-lavender dark-on-light contrast like 00319.jpg!
            _set_sign_emission("Mat_S7_Sign_S06_PetGlassText", 0.0)
            _set_sign_emission("Mat_S92_Sign_S06_PetShopWhite", 1.25, tint_rgb=(255, 250, 242))
        elif state == "dusk":
            t_node.inputs[0].default_value = 0.0
            _set_sign_emission("Mat_S7_Sign_S06_PetGlassText", 0.95, tint_rgb=(255, 248, 236))
            _set_sign_emission("Mat_S92_Sign_S06_PetShopWhite", 1.05, tint_rgb=(255, 248, 236))
        else:
            t_node.inputs[0].default_value = 0.0
            _set_sign_emission("Mat_S7_Sign_S06_PetGlassText", 0.72, tint_rgb=(255, 255, 252))
            _set_sign_emission("Mat_S92_Sign_S06_PetShopWhite", 0.82, tint_rgb=(255, 255, 252))


def apply_step9_2_state(sc: bpy.types.Scene, state: str, emit_0010_mats: list[str]) -> None:
    apply_step9_1_crisp_state(sc, state, emit_0010_mats)
    _set_calm_twilight_sky(sc, state)
    _set_s06_night_contrast(state)

    # Use calm AgX - Base Contrast (prevents over-cooked harsh CG contrast & blown-out S02!)
    try:
        sc.view_settings.look = "AgX - Base Contrast"
    except Exception:
        pass

    # Synchronize the new 283 Sheer Interior Diffuser Curtain (harmonizes 0010 dark door vs bright right ceiling!)
    mat_sh = bpy.data.materials.get("Mat_S92_283_SheerCurtain")
    if mat_sh and mat_sh.use_nodes:
        bsdf_sh = mat_sh.node_tree.nodes.get("S92_Sheer_BSDF")
        op_sh = mat_sh.node_tree.nodes.get("S92_Sheer_Opacity")
        if bsdf_sh and op_sh:
            if state == "day":
                bsdf_sh.inputs["Base Color"].default_value = srgb(186, 210, 224)
                bsdf_sh.inputs["Emission Color"].default_value = srgb(176, 206, 222)
                bsdf_sh.inputs["Emission Strength"].default_value = 0.24
                op_sh.inputs["Fac"].default_value = 0.46
            elif state == "dusk":
                bsdf_sh.inputs["Base Color"].default_value = srgb(246, 212, 158)
                bsdf_sh.inputs["Emission Color"].default_value = srgb(255, 216, 138)
                bsdf_sh.inputs["Emission Strength"].default_value = 0.85
                op_sh.inputs["Fac"].default_value = 0.48
            elif state == "night_on":
                bsdf_sh.inputs["Base Color"].default_value = srgb(255, 232, 174)
                bsdf_sh.inputs["Emission Color"].default_value = srgb(255, 224, 146)
                bsdf_sh.inputs["Emission Strength"].default_value = 2.45
                op_sh.inputs["Fac"].default_value = 0.54
            else:
                bsdf_sh.inputs["Base Color"].default_value = srgb(76, 86, 124)
                bsdf_sh.inputs["Emission Color"].default_value = srgb(74, 84, 122)
                bsdf_sh.inputs["Emission Strength"].default_value = 0.12
                op_sh.inputs["Fac"].default_value = 0.44

    # Soften S05a / S05b / S03 / S02 / S14 emissions so zero signs look neon or blown out!
    if state == "day":
        _set_sign_emission("Mat_S7_Sign_S05a_CleanShirt", 0.22)
        _set_sign_emission("Mat_S7_Sign_S05b_CleanDiscount", 0.08)
        _set_sign_emission("Mat_S7_Sign_S03_CleanPrice", 0.0)
        _set_sign_emission("Mat_S7_Sign_S01_283", 0.65, tint_rgb=(252, 236, 118))
    elif state == "dusk":
        _set_sign_emission("Mat_S7_Sign_S05a_CleanShirt", 0.40)
        _set_sign_emission("Mat_S7_Sign_S05b_CleanDiscount", 0.25)
        _set_sign_emission("Mat_S7_Sign_S03_CleanPrice", 0.20)
        _set_sign_emission("Mat_S7_Sign_S01_283", 0.72, tint_rgb=(252, 228, 108))
    else:
        _set_sign_emission("Mat_S7_Sign_S05a_CleanShirt", 0.75)
        _set_sign_emission("Mat_S7_Sign_S05b_CleanDiscount", 0.55)
        _set_sign_emission("Mat_S7_Sign_S03_CleanPrice", 0.55, tint_rgb=(255, 238, 198))
        _set_sign_emission("Mat_S7_Sign_S02_CleanFascia", 3.10, tint_rgb=(232, 242, 255))
        _set_sign_emission("Mat_S7_Sign_S14_CornerLightbox", 3.25, tint_rgb=(255, 242, 218))
        if state == "night_on":
            _set_sign_emission("Mat_S7_Sign_S01_283", 0.92, tint_rgb=(248, 200, 74))
        else:
            _set_sign_emission("Mat_S7_Sign_S01_283", 0.26, tint_rgb=(236, 220, 134))

    # Gentle corridor mouth fill light so the iconic teal-green entrance steps read cleanly in Day & Night!
    st_light = bpy.data.objects.get("Street_CorrGreenSteps_Fill")
    if st_light is not None:
        st_light.data.energy = 26.0 if state == "day" else 34.0
        st_light.hide_render = False

    bpy.context.view_layer.update()


def run_step9_2_bvh_audit(
    col_shell: bpy.types.Collection,
    col_details: bpy.types.Collection,
    col_step7: bpy.types.Collection,
    col_ref: bpy.types.Collection,
    col_street: bpy.types.Collection,
    col_props: bpy.types.Collection,
    col_placeholder: bpy.types.Collection,
) -> dict:
    """Strict Dual BVH = 0 audit (zero structural edits, zero tree/prop clashes vs 367 building & 415,025 indoor tris)."""
    bpy.context.view_layer.update()
    sealed_objs = sorted([o for col in (col_shell, col_details, col_step7) for o in col.objects if o.type == "MESH"], key=lambda o: o.name)
    ref_objs = sorted([o for o in col_ref.objects if o.type == "MESH"], key=lambda o: o.name)
    active_objs = sorted([o for col in (col_street, col_props) for o in col.objects if o.type == "MESH"], key=lambda o: o.name)
    tree_names = sorted(o.name for o in col_street.objects if o.name.startswith("Step8_Tree_"))

    sealed_4 = {o.name: _world_bvh(o, 0.002) for o in sealed_objs}
    sealed_0 = {o.name: _world_bvh(o, 0.0) for o in sealed_objs}
    act_4 = {o.name: _world_bvh(o, 0.002) for o in active_objs}
    act_0 = {o.name: _world_bvh(o, 0.0) for o in active_objs}

    hits_4, hits_0 = [], []
    tree_hits = 0
    for oa in active_objs:
        t4, a0, a1, _ = act_4[oa.name]
        t0 = act_0[oa.name][0]
        for os_o in sealed_objs:
            if os_o.name == "Step7_2F_NW_TrailingIvy" and os_o.hide_render:
                continue
            ts4, b0, b1, _ = sealed_4[os_o.name]
            if not _aabb_hit(a0, a1, b0, b1):
                continue
            ov4 = t4.overlap(ts4)
            if ov4:
                hits_4.append({"obj": oa.name, "sealed": os_o.name, "tris": len(ov4)})
            ov0 = t0.overlap(sealed_0[os_o.name][0])
            if ov0:
                hits_0.append({"obj": oa.name, "sealed": os_o.name, "tris": len(ov0)})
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

    # Physical tree safety checks (Y >= 5.50 clearing 3F roof eave 5.424; West R1 X <= -5.20 clearing west wall -4.203)
    tree_viol = []
    for tnm in tree_names:
        to = bpy.data.objects[tnm]
        pts = [to.matrix_world @ v.co for v in to.data.vertices]
        xs, ys = [p.x for p in pts], [p.y for p in pts]
        if "NorthLeft" in tnm and min(ys) < 5.500:
            tree_viol.append(f"{tnm}: min_y={min(ys):.4f} < 5.500")
        if "WestAlley" in tnm and max(xs) > -5.200:
            tree_viol.append(f"{tnm}: max_x={max(xs):.4f} > -5.200")

    ok = (
        len(sealed_objs) == 367
        and len(hits_4) == 0
        and len(hits_0) == 0
        and indoor_4 == 0
        and indoor_0 == 0
        and tree_hits == 0
        and len(tree_viol) == 0
    )
    return {
        "overall_bvh_pass": ok,
        "sealed_building_count": len(sealed_objs),
        "curb_props_vs_283_gt4mm": len(hits_4),
        "curb_props_vs_283_strict0mm": len(hits_0),
        "curb_props_vs_283_hits": hits_0[:15],
        "all_vs_5_indoors_gt4mm": indoor_4,
        "all_vs_5_indoors_strict0mm": indoor_0,
        "total_indoor_ref_tris": ref_tris,
        "tree_intrusions": tree_hits + len(tree_viol),
        "tree_boundary_violations": tree_viol,
    }


def main() -> None:
    audit_only = "--audit-only" in sys.argv
    bpy.ops.wm.open_mainfile(filepath=str(STEP9_1_BLEND_IN))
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
    col_str = bpy.data.collections["LightGroup_Street_AlwaysOn"]

    # Retrieve 0010 ceiling light mat names already in scene
    emit_0010_mats = [m.name for m in bpy.data.materials if m.name.startswith("Mat_S91_0010_") and m.name.endswith("_Emit")]

    # Add gentle corridor mouth fill light so iconic teal-green steps are clearly legible!
    old_st_l = bpy.data.objects.get("Street_CorrGreenSteps_Fill")
    if old_st_l is not None:
        bpy.data.objects.remove(old_st_l, do_unlink=True)
    lo_st = _create_point_light(col_str, "Street_CorrGreenSteps_Fill", (3.35, 3.60, 1.55), (0.86, 1.0, 0.96), 28.0, radius=0.22)
    lo_st["base_night_energy"] = 34.0

    # Run all 5 Step 9.2 non-structural fix blocks!
    rebuild_00018_exact_trees_shrubs_and_ivy(col_street)
    fix_corridor_green_steps_and_dry_cleaner()
    rebuild_authentic_pet_rack_and_lush_pots(col_street)
    fix_glass_grime_pet_pancakes_s06_and_283_sheer(col_street)
    apply_lived_in_weathering_materials()

    # Dedicated close-up cameras (including Dry Cleaner + Green Steps + Pet Rack + 283!)
    cam_cu_pet = bpy.data.objects["Cam_S91_CU_PetRackPotsGlass"]
    cam_cu_283 = bpy.data.objects["Cam_S91_CU_283RealInterior"]
    cam_cu_clean = _make_cam(col_cams, "Cam_S92_CU_CleanStepsRack", (5.20, 10.60, 1.45), (5.00, 3.90, 1.35), lens=28.0)
    cam_cu_clean.data.clip_end = 500.0

    # Strict Dual BVH = 0 Audit!
    bvh = run_step9_2_bvh_audit(col_shell, col_details, col_step7, col_ref, col_street, col_props, col_placeholder)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "step9_2_bvh_audit.json").write_text(
        json.dumps({"stage": "v42 Step 9.2 Full Non-Structural Polish", "cycles_device": device_tag, "bvh_audit": bvh}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    apply_step9_2_state(sc, "night_on", emit_0010_mats)
    sc.camera = bpy.data.objects["CAM_HERO_SHOWCASE"]
    bpy.ops.wm.save_as_mainfile(filepath=str(STEP9_2_BLEND_OUT))

    print("=" * 78)
    print(f"[v42 Step 9.2] Saved: {STEP9_2_BLEND_OUT}")
    print(f"  Overall BVH PASS             : {bvh['overall_bvh_pass']}")
    print(f"  Sealed Building Intact       : {bvh['sealed_building_count']} / 367")
    print(f"  Curb/Props vs 283 (>4/0mm)   : {bvh['curb_props_vs_283_gt4mm']} / {bvh['curb_props_vs_283_strict0mm']}")
    if bvh["curb_props_vs_283_hits"]:
        print(f"    HITS: {bvh['curb_props_vs_283_hits']}")
    print(f"  All vs 5 Indoors (>4/0mm)    : {bvh['all_vs_5_indoors_gt4mm']} / {bvh['all_vs_5_indoors_strict0mm']} ({bvh['total_indoor_ref_tris']:,} tris)")
    print(f"  tree_intrusions              : {bvh['tree_intrusions']} ({bvh['tree_boundary_violations']})")
    print("=" * 78)

    if audit_only or not bvh["overall_bvh_pass"]:
        if not bvh["overall_bvh_pass"]:
            print("[v42 Step 9.2] ABORTING RENDERS: BVH failed!")
        return

    t0 = time.time()
    cam_v = bpy.data.objects["Cam_Verify_00018"]
    cam_h = bpy.data.objects["CAM_HERO_SHOWCASE"]

    for st, tag in [("day", "00018_day"), ("dusk", "00351_dusk"), ("night_on", "00319_night_on"), ("night_off", "00320_night_off")]:
        apply_step9_2_state(sc, st, emit_0010_mats)
        _render_still(cam_v, OUT_DIR / f"s92_verify_{tag}.png", 1136, 640, samples=64)
        _render_still(cam_h, OUT_DIR / f"s92_hero_{tag}.png",   1600, 900, samples=56)
        if st in ("day", "night_on"):
            _render_still(cam_cu_pet,   OUT_DIR / f"s92_cu_pet_rack_pots_{tag}.png", 1400, 1000, samples=64)
            _render_still(cam_cu_283,   OUT_DIR / f"s92_cu_283_sheer0010_{tag}.png", 1400, 1000, samples=64)
        if st == "day":
            _render_still(cam_cu_clean, OUT_DIR / f"s92_cu_clean_steps_{tag}.png",   1400, 1000, samples=64)
        print(f"[Step 9.2 Render] Finished {st} ({time.time() - t0:.1f}s elapsed)")

    apply_step9_2_state(sc, "night_on", emit_0010_mats)
    print(f"[Step 9.2] All 13 showcase renders finished in {time.time() - t0:.1f}s!")


if __name__ == "__main__":
    main()
