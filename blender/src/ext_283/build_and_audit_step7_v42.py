"""v42 Step 7 Bare-Building Builder, Joint 5-Indoor Dual BVH Auditor & Video Archive Renderer (`ext_283`).

Runs inside Blender 4.5:
  blender --background --python D:/283_World/blender/src/ext_283/build_and_audit_step7_v42.py -- [options]

Options:
  --audit-only      Build step7_v42_ext_283.blend & run 5-indoor Dual BVH audit (skip renders).
  --render-stills   Render growth cameras, CAM_VERIFY_00018, 4 ortho elevations, & 4 close-ups.
  --render-video    Render 1080p 24fps 120-frame 360-deg bare-building turntable MP4 matching 01_gate1_v42 orbit!

Strictly loads D:/283_World/blender/scenes/gate1_v42_ext_283.blend (read-only!)
and saves to   D:/283_World/blender/scenes/step7_v42_ext_283.blend (NEVER overwrites gate1 or v41!).
ZERO street trees, ZERO shrubs, ZERO utility poles, ZERO bollards, ZERO neighbor buildings!
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import time
from pathlib import Path

import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SRC_ROOT = Path(__file__).resolve().parent.parent
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ext_283.build_and_audit_step7 import _aabb_hit, _make_cam, _world_bvh
from ext_283.coords import C, CAM_SHOWCASE_RES, WORLD_ROOT
from ext_283.mesh_utils import ensure_collection, link_exclusively
from ext_283.step7_details_v42 import build_step7_details_v42
from ext_283.step7_materials_v42 import build_step7_v42_palette, srgb

GATE1_V42_BLEND_IN = WORLD_ROOT / "blender" / "scenes" / "gate1_v42_ext_283.blend"
STEP7_V42_BLEND_OUT = WORLD_ROOT / "blender" / "scenes" / "step7_v42_ext_283.blend"
ARCHIVE_OUT_DIR = WORLD_ROOT / "blender" / "renders" / "v42_video_archive" / "02_step7_v42"
FFMPEG_EXE = Path(r"D:\MOZA Pit House\bin\ffmpeg.exe")

# Storefront clay backplates replaced by TRUE shallow-depth 1F shops & 3-bay West glass doors in v42 Step 7!
REPLACED_V42_BACKPLATES = {
    "Shell_1F_North_RecessBack_0",     # Pet Shop North
    "Shell_1F_North_RecessBack_2",     # Dry Cleaner North
    "Shell_1F_West_Main_RecessBack_0", # Hon Bookstore West
    "Shell_1F_West_Main_RecessBack_1", # Kutsuya West
    "Shell_1F_West_Main_RecessBack_2", # West 1F 3-bay deep glass door #1
    "Shell_1F_West_Main_RecessBack_3", # West 1F 3-bay deep glass door #2
    "Shell_1F_West_Main_RecessBack_4", # West 1F 3-bay deep glass door #3
}


def apply_v42_bare_building_materials(
    pal: dict[str, bpy.types.Material],
    col_shell: bpy.types.Collection,
    col_details: bpy.types.Collection,
    col_ground: bpy.types.Collection | None,
) -> None:
    def _set_mats(obj: bpy.types.Object, mats: list[bpy.types.Material]) -> None:
        obj.data.materials.clear()
        for m in mats:
            obj.data.materials.append(m)

    # 1. Remove clay storefront backplates replaced by true shallow-depth interiors
    for name in list(REPLACED_V42_BACKPLATES):
        o = bpy.data.objects.get(name)
        if o is not None:
            bpy.data.objects.remove(o, do_unlink=True)

    # 2. Shell_Static material mapping
    for obj in col_shell.objects:
        if obj.type != "MESH":
            continue
        nm = obj.name
        if nm == "Shell_3F_West_DanceCenterCol":
            _set_mats(obj, [pal["dance_mull_dark"]])
        elif "CorrStep" in nm or "CorrFloor" in nm or "SWArcade_Deck" in nm:
            _set_mats(obj, [pal["bluestone_step"]])
        elif "CorrWall" in nm or "CorrCeil" in nm or "StairFoyer" in nm or "InnerFoyer" in nm:
            _set_mats(obj, [pal["corr_dark_wall"]])
        elif "CorrPier" in nm or "LoftSpandrel" in nm or "SWCornerPier" in nm:
            _set_mats(obj, [pal["spandrel_grey"]])
        elif "SWTerrace" in nm or "SWArcade_CeilTerrace" in nm:
            _set_mats(obj, [pal["terrace_deck"]])
        elif "RoofDeck" in nm or "LoftRoof" in nm or "Slab_" in nm or "SWArcade_CeilInner" in nm:
            _set_mats(obj, [pal["roof_deck"]])
        elif "RecessBack" in nm:
            if "2F_North_Main_RecessBack_0" in nm:
                _set_mats(obj, [pal["back_283_office"]])
            elif "2F_West_RecessBack_3" in nm or "2F_West_RecessBack_4" in nm:
                # v42 sorted West 2F openings: 3=BAY1_S (-2.88..-0.52), 4=BAY1_N (+0.37..+2.72) -> 0010 curtains!
                _set_mats(obj, [pal["back_curtain_cream"]])
            else:
                _set_mats(obj, [pal["back_blinds_warm"]])
        elif "_Jamb" in nm:
            _set_mats(obj, [pal["alum_frame"]])
        else:
            _set_mats(obj, [pal["stucco_cream"]])

    # 3. Gate1B_Details material mapping (skip objects freshly rebuilt with Step 7 mats in rebuild_v42_gate1_upgrades!)
    rebuilt_skip = {
        "Gate1B_3F_SouthBillboardFrame",
        "Gate1B_Roof_LTileDeck",
        "Gate1B_RoofPH_Stairhouse",
        "Gate1B_RoofPH_FireBoxAndPipe",
        "Gate1B_RoofPH_SouthLadder",
        "Gate1B_RoofMech_3Chillers",
        "Gate1B_RoofMech_West2ACUnits",
        "Gate1B_Roof_SlantedBraceRail",
        "Gate1B_1F_DryCleanerFascia",
        "Gate1B_1F_KutsuyaAwning",
        "Gate1B_1F_HonBookstoreAwning",
    }
    for obj in col_details.objects:
        if obj.type != "MESH" or obj.name in rebuilt_skip:
            continue
        nm = obj.name
        if nm == "Gate1B_Roof_NorthRedTileHat":
            _set_mats(obj, [pal["roof_terracotta"]])
        elif nm in ("Gate1B_Roof_DripFascia", "Gate1B_Roof_GableBarge_W", "Gate1B_Roof_GableBarge_E"):
            _set_mats(obj, [pal["roof_trim_grey"]])
        elif nm == "Gate1B_Roof_DwarfParapet":
            _set_mats(obj, [pal["rooftop_parapet_white"], pal["rooftop_coping_bluegrey"]])
        elif nm == "Gate1B_Roof_StairWestCap":
            _set_mats(obj, [pal["rooftop_apron_grey"]])
        elif nm == "Gate1B_RoofPH_FireBoxAndPipe":
            _set_mats(obj, [pal["rooftop_firebox_red"], pal["pipe_grey"]])
        elif nm == "Gate1B_RoofPH_SouthLadder":
            _set_mats(obj, [pal["stand_steel"]])
        elif nm in ("Gate1B_3F_Railings", "Gate1B_2F_SWTerraceRailing", "Gate1B_South2F_BalcRailing", "Gate1B_South3F_BalcRailing"):
            _set_mats(obj, [pal["metal_light"]])
        elif nm in ("Gate1B_3F_BalcClapboard", "Gate1B_2F_BalcClapboard"):
            _set_mats(obj, [pal["wood_cedar"]])
        elif nm == "Gate1B_2F_DryCleanerWoodStrip":
            _set_mats(obj, [pal["wood_cedar"], pal["roof_trim_grey"], pal["metal_light"]])
        elif nm == "Gate1B_2F_BalcCoping":
            _set_mats(obj, [pal["roof_trim_grey"], pal["metal_light"]])
        elif nm == "Gate1B_3F_BalcCoping":
            _set_mats(obj, [pal["metal_light"]])
        elif nm in ("Gate1B_3F_BalcInnerDeck", "Gate1B_2F_BalcInnerSlab", "Gate1B_2F_WestBay3Walkway"):
            _set_mats(obj, [pal["terrace_deck"]])
        elif nm in ("Gate1B_3F_BalcSoffit", "Gate1B_3F_CornerBracket", "Gate1B_2F_WestInvertedEFrame", "Gate1B_South2F_BalcSlab", "Gate1B_South3F_BalcSlab"):
            _set_mats(obj, [pal["spandrel_grey"]])
        elif nm == "Gate1B_3F_PlanterBox":
            _set_mats(obj, [pal["wood_planter"]])
        elif nm.startswith("Gate1B_2F_WallSconce"):
            _set_mats(obj, [pal["chrome_sconce"], pal["sconce_opal"]])
        elif nm == "Gate1B_2F_WestPendantLamps":
            _set_mats(obj, [pal["sconce_opal"], pal["dark_bronze"]])
        elif nm.startswith("Gate1B_Drain"):
            _set_mats(obj, [pal["pipe_grey"]])
        elif nm == "Gate1B_NW_ACUnit":
            _set_mats(obj, [pal["metal_light"], pal["roof_trim_grey"], pal["ac_grille_dark"]])
        elif nm == "Gate1B_NW_BSDish":
            _set_mats(obj, [pal["metal_light"], pal["roof_trim_grey"]])
        elif nm == "Gate1B_1F_PetShopCanopy":
            _set_mats(obj, [pal["pet_canopy"]])

    # 4. Clean neutral bare-building studio base plane (ZERO trees / ZERO street props!)
    if col_ground is not None:
        for go in col_ground.objects:
            if go.type == "MESH":
                _set_mats(go, [pal["ground_clean"]])
                go.location.z = 0.082


def setup_v42_anime_daylight(sc: bpy.types.Scene) -> str:
    """Configure crisp 00018.jpg anime daylight sky + GPU Cycles (HIP/OPTIX/CUDA)."""
    old_lc = bpy.data.collections.get("Clay_Lights")
    if old_lc is not None:
        for o in list(old_lc.objects):
            bpy.data.objects.remove(o, do_unlink=True)
    col_l = ensure_collection("Step7_DayLights")
    for o in list(col_l.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    sun_d = bpy.data.lights.new("Sun_AnimeDay", type="SUN")
    sun_d.energy = 3.8
    sun_d.color = (1.0, 0.985, 0.945)
    sun_d.angle = math.radians(2.2)
    sun = bpy.data.objects.new("Sun_AnimeDay", sun_d)
    link_exclusively(sun, col_l)
    sun.rotation_euler = (math.radians(48.0), math.radians(14.0), math.radians(-142.0))

    fill_d = bpy.data.lights.new("Sun_SkyBounce", type="SUN")
    fill_d.energy = 0.82
    fill_d.color = (0.86, 0.93, 1.0)
    fill_d.angle = math.radians(28.0)
    fill = bpy.data.objects.new("Sun_SkyBounce", fill_d)
    link_exclusively(fill, col_l)
    fill.rotation_euler = (math.radians(58.0), math.radians(-14.0), math.radians(48.0))

    # Subtle interior fill lights for 1F north dark corridor & 1F SW covered arcade entry foyer
    for l_nm, l_loc, l_en, l_col in [
        ("Light_S7_CorridorDepth", (3.35, 2.55, 2.38), 32.0, (0.94, 0.96, 1.0)),
        ("Light_S7_SWArcadeEntry", (0.20, -12.00, 2.55), 38.0, (1.0, 0.96, 0.88)),
        ("Light_S7_SWInnerFoyer", (3.05, -12.00, 2.40), 30.0, (1.0, 0.95, 0.86)),
    ]:
        ld = bpy.data.lights.new(l_nm, type="POINT")
        ld.energy = l_en
        ld.color = l_col
        ld.shadow_soft_size = 0.25
        lo = bpy.data.objects.new(l_nm, ld)
        link_exclusively(lo, col_l)
        lo.location = Vector(l_loc)

    if sc.world is None:
        sc.world = bpy.data.worlds.new("World_Step7_v42_Day")
    sc.world.use_nodes = True
    nt = sc.world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Strength"].default_value = 1.15
    bg_lit = nt.nodes.new("ShaderNodeBackground")
    bg_lit.inputs["Strength"].default_value = 0.85

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.02
    ramp.color_ramp.elements[0].color = srgb(220, 238, 252)
    e_mid = ramp.color_ramp.elements.new(0.28)
    e_mid.color = srgb(152, 206, 250)
    ramp.color_ramp.elements[2].position = 0.72
    ramp.color_ramp.elements[2].color = srgb(112, 182, 246)
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg_cam.inputs["Color"])
    nt.links.new(ramp.outputs["Color"], bg_lit.inputs["Color"])

    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_w = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix_w.inputs["Fac"])
    nt.links.new(bg_lit.outputs["Background"], mix_w.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_w.inputs[2])
    nt.links.new(mix_w.outputs["Shader"], out.inputs["Surface"])

    # Enable best GPU Cycles device (HIP for AMD RX 7900 XTX)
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
    sc.cycles.adaptive_threshold = 0.025
    sc.cycles.max_bounces = 8
    sc.cycles.transparent_max_bounces = 12
    sc.cycles.glossy_bounces = 4
    sc.cycles.diffuse_bounces = 4

    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Base Contrast"
    except Exception:
        sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.40
    sc.view_settings.gamma = 1.0
    sc.render.use_freestyle = False
    return device_tag


def run_v42_step7_audit(
    sc: bpy.types.Scene,
    col_shell: bpy.types.Collection,
    col_details: bpy.types.Collection,
    col_step7: bpy.types.Collection,
    col_ref: bpy.types.Collection,
    step7_meta: dict,
    device_tag: str,
) -> dict:
    bpy.context.view_layer.update()
    shell_objs = sorted([o for o in col_shell.objects if o.type == "MESH"], key=lambda o: o.name)
    detail_objs = sorted([o for o in col_details.objects if o.type == "MESH"], key=lambda o: o.name)
    step7_objs = sorted([o for o in col_step7.objects if o.type == "MESH"], key=lambda o: o.name)
    all_ext_objs = shell_objs + detail_objs + step7_objs
    ref_objs = sorted([o for o in col_ref.objects if o.type == "MESH"], key=lambda o: o.name)

    trees_4mm = {o.name: _world_bvh(o, shrink_m=0.002) for o in all_ext_objs}
    trees_0mm = {o.name: _world_bvh(o, shrink_m=0.0) for o in all_ext_objs}

    ext_vs_ext_4mm = []
    ext_vs_ext_0mm_non_shell = []
    for i in range(len(all_ext_objs)):
        oa = all_ext_objs[i]
        ta4, a0, a1, _ = trees_4mm[oa.name]
        ta0, _, _, _ = trees_0mm[oa.name]
        for j in range(i + 1, len(all_ext_objs)):
            ob = all_ext_objs[j]
            tb4, b0, b1, _ = trees_4mm[ob.name]
            if not _aabb_hit(a0, a1, b0, b1):
                continue
            ov4 = ta4.overlap(tb4)
            if ov4:
                ext_vs_ext_4mm.append({"obj_a": oa.name, "obj_b": ob.name, "overlap_tri_pairs": len(ov4)})
            if not (oa.name.startswith("Shell_") and ob.name.startswith("Shell_")):
                tb0, _, _, _ = trees_0mm[ob.name]
                ov0 = ta0.overlap(tb0)
                if ov0:
                    ext_vs_ext_0mm_non_shell.append({"obj_a": oa.name, "obj_b": ob.name, "overlap_tri_pairs": len(ov0)})

    indoor_results = {}
    total_indoor_4mm = 0
    total_indoor_0mm = 0
    total_ref_tris = 0
    for robj in ref_objs:
        tr, r0, r1, rtris = _world_bvh(robj, shrink_m=0.0)
        total_ref_tris += rtris
        hits_4mm, hits_0mm = [], []
        for o in all_ext_objs:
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
        indoor_results[robj.name] = {
            "ref_tris": rtris,
            "overlaps_gt4mm_count": len(hits_4mm),
            "overlaps_gt4mm": hits_4mm,
            "overlaps_strict0mm_count": len(hits_0mm),
            "overlaps_strict0mm": hits_0mm,
        }

    # Check street-level visibility of rooftop penthouse / chillers / west ACs / NW railing from CAM_HERO_SHOWCASE
    cam_showcase = bpy.data.objects["CAM_HERO_SHOWCASE"]
    sc.render.resolution_x, sc.render.resolution_y = CAM_SHOWCASE_RES

    def _px(pt: tuple[float, float, float]) -> list[float]:
        co = world_to_camera_view(sc, cam_showcase, Vector(pt))
        return [round(co.x * CAM_SHOWCASE_RES[0], 2), round((1.0 - co.y) * CAM_SHOWCASE_RES[1], 2)]

    rooftop_vis = {
        "penthouse_nw_top_px": _px((7.800, -4.680, 11.475)),
        "hat_at_ph_x_px": _px((7.800, C.Y_ROOF_TOP, C.ROOF_HAT_Z1)),
        "chiller_n_top_px": _px((7.280, -8.550, 11.185)),
        "hat_at_chiller_x_px": _px((7.280, C.Y_ROOF_TOP, C.ROOF_HAT_Z1)),
        "west_ac_n_top_px": _px((-2.735, -0.150, 10.325)),
        "nw_parapet_at_ac_px": _px((-2.735, C.Y_N, 9.782)),
        "nw_rail_corner_top_px": _px((-1.960, 2.380, 10.420)),
        "nw_parapet_at_rail_px": _px((-1.960, C.Y_N, 9.782)),
    }
    rooftop_vis["penthouse_100pct_hidden"] = rooftop_vis["penthouse_nw_top_px"][1] > rooftop_vis["hat_at_ph_x_px"][1]
    rooftop_vis["chillers_100pct_hidden"] = rooftop_vis["chiller_n_top_px"][1] > rooftop_vis["hat_at_chiller_x_px"][1]
    rooftop_vis["west_ac_100pct_hidden"] = rooftop_vis["west_ac_n_top_px"][1] > rooftop_vis["nw_parapet_at_ac_px"][1]
    rooftop_vis["nw_rail_100pct_hidden"] = rooftop_vis["nw_rail_corner_top_px"][1] > rooftop_vis["nw_parapet_at_rail_px"][1]

    def _bbox(nm: str) -> dict:
        o = bpy.data.objects[nm]
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        xs, ys, zs = [p.x for p in pts], [p.y for p in pts], [p.z for p in pts]
        return {"x": [round(min(xs), 4), round(max(xs), 4)], "y": [round(min(ys), 4), round(max(ys), 4)], "z": [round(min(zs), 4), round(max(zs), 4)]}

    key_boxes = {
        "Billboard_Frame": _bbox("Gate1B_3F_SouthBillboardFrame"),
        "Billboard_Canvas": _bbox("Ext283_South3F_StoryBillboard_Canvas"),
        "S02_CleanFascia": _bbox("Step7_Sign_S02_CleanFascia"),
        "S08_Kutsuya": _bbox("Step7_Sign_S08_Kutsuya"),
        "S09_Hon": _bbox("Step7_Sign_S09_HonBookstore"),
        "S10_BooksDVD_N": _bbox("Step7_Sign_S10_BooksDVD_N"),
        "West_2ACUnits": _bbox("Gate1B_RoofMech_West2ACUnits"),
    }

    all_pass = (len(ext_vs_ext_4mm) == 0) and (total_indoor_4mm == 0) and (total_indoor_0mm == 0)
    return {
        "stage": "v42 Step 7: Bare Building Materials + 3D Windows + 1F Storefronts + Rooftop RF + 14 Signs (ZERO Trees/Street Props)",
        "cycles_device": device_tag,
        "overall_dual_bvh_pass": all_pass,
        "strict_0mm_non_shell_zero_overlap": (len(ext_vs_ext_0mm_non_shell) == 0) and (total_indoor_0mm == 0),
        "counts": {
            "shell_objects": len(shell_objs),
            "gate1b_detail_objects": len(detail_objs),
            "step7_detail_objects": len(step7_objs),
            "total_ext_objects": len(all_ext_objs),
            "indoor_ref_objects": len(ref_objs),
            "total_indoor_ref_tris": total_ref_tris,
        },
        "key_bboxes": key_boxes,
        "rooftop_street_visibility": rooftop_vis,
        "step7_summary": step7_meta,
        "ext_vs_ext": {
            "overlaps_gt4mm_count": len(ext_vs_ext_4mm),
            "overlaps_gt4mm": ext_vs_ext_4mm,
            "overlaps_strict0mm_non_shell_count": len(ext_vs_ext_0mm_non_shell),
            "overlaps_strict0mm_non_shell": ext_vs_ext_0mm_non_shell,
        },
        "ext_vs_5_indoors": indoor_results,
        "total_indoor_overlaps_gt4mm": total_indoor_4mm,
        "total_indoor_overlaps_strict0mm": total_indoor_0mm,
        "sign_manifest": {
            "mounted_ids": ["S01", "S02", "S03", "S04", "S05a", "S05b", "S06", "S07", "S08", "S09", "S10", "S11", "S12", "S14"],
            "deferred_to_step8": ["S13 (邻楼鞋子招牌 — belongs to adjacent SNEAKERS neighbor building in Step 8)"],
        },
    }


def _render_still(cam: bpy.types.Object, out_path: Path, rx: int, ry: int, samples: int = 56) -> None:
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.resolution_x = rx
    sc.render.resolution_y = ry
    sc.render.resolution_percentage = 100
    sc.cycles.samples = samples
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)


def render_v42_step7_turntable_360(
    col_cams: bpy.types.Collection,
    out_dir: Path,
    n_frames: int = 120,
    fps: int = 24,
    res_x: int = 1920,
    res_y: int = 1080,
    samples: int = 24,
) -> dict:
    """Render 1080p 24fps 360-deg bare-building turntable with IDENTICAL orbit to 01_gate1_v42/v42_xray_turntable_360.mp4!"""
    frames_dir = out_dir / "_turntable_frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    for old_f in frames_dir.glob("frame_*.png"):
        old_f.unlink()

    # Exact orbit locked to build_and_audit_v42_gate1.py:
    target = Vector((4.20, -4.40, 4.90))
    radius = 39.5
    cam_z = 16.5
    cam_tt = _make_cam(col_cams, "Cam_Step7_Turntable", (target.x - 28.0, target.y + 28.0, cam_z), tuple(target), lens=38.0)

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
            print(f"[Step7 Turntable] Frame {fi + 1}/{n_frames} ({elapsed:.1f}s elapsed, {elapsed / (fi + 1):.2f}s/f)")

    render_sec = round(time.time() - t0, 1)
    mp4_path = out_dir / "v42_step7_turntable_360.mp4"
    cmd = [
        str(FFMPEG_EXE),
        "-y",
        "-framerate", str(fps),
        "-i", str(frames_dir / "frame_%04d.png"),
        "-c:v", "h264_amf",
        "-quality", "quality",
        "-rc", "cqp",
        "-qp_i", "16",
        "-qp_p", "17",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(mp4_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        # Graceful fallback to libx264 if AMF unavailable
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
        "orbit_matched_to": "01_gate1_v42/v42_xray_turntable_360.mp4 (target=(4.2,-4.4,4.9), r=39.5, z=16.5, lens=38, 120f@24fps)",
    }


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    audit_only = "--audit-only" in argv
    render_stills = ("--render-stills" in argv) or (not audit_only and "--render-video" not in argv)
    render_video = ("--render-video" in argv) or (not audit_only and "--render-stills" not in argv)

    bpy.ops.wm.open_mainfile(filepath=str(GATE1_V42_BLEND_IN))
    sc = bpy.context.scene

    col_shell = bpy.data.collections["Shell_Static"]
    col_details = bpy.data.collections["Gate1B_Details"]
    col_ref = bpy.data.collections["Audit_Reference"]
    col_cams = bpy.data.collections["Cameras_Audit"]
    col_ground = bpy.data.collections.get("Clay_Ground")
    col_step7 = ensure_collection("Step7_BareBuilding")

    # Keep 5 sealed indoor reference meshes strictly hidden from renders
    for o in col_ref.objects:
        o.hide_render = True
        o.hide_viewport = True

    pal = build_step7_v42_palette()
    step7_meta = build_step7_details_v42(pal, col_step7, col_details)
    apply_v42_bare_building_materials(pal, col_shell, col_details, col_ground)
    device_tag = setup_v42_anime_daylight(sc)

    # Create 4 dedicated v42 Step 7 close-up cameras
    cam_cu_pet_clean = _make_cam(col_cams, "Cam_S7v42_CU_PetClean", (3.60, 14.50, 1.95), (3.60, 3.85, 1.90), lens=26.0)
    cam_cu_west = _make_cam(col_cams, "Cam_S7v42_CU_WestShops", (-12.20, 3.40, 2.35), (-3.50, -3.80, 2.35), lens=30.0)
    cam_cu_sw_bb = _make_cam(col_cams, "Cam_S7v42_CU_SWSetbackBillboard", (-12.50, -22.20, 6.20), (-0.40, -10.80, 4.70), lens=32.0)
    cam_cu_roof = _make_cam(col_cams, "Cam_S7v42_CU_RooftopRF", (-6.80, -14.20, 15.60), (4.60, -5.80, 9.90), lens=32.0)

    # Run Strict Joint Dual BVH Audit
    ARCHIVE_OUT_DIR.mkdir(parents=True, exist_ok=True)
    audit = run_v42_step7_audit(sc, col_shell, col_details, col_step7, col_ref, step7_meta, device_tag)
    audit_path = ARCHIVE_OUT_DIR / "v42_step7_audit.json"
    audit_path.write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")

    # Save step7_v42_ext_283.blend (NEVER touching gate1_v42_ext_283.blend or v41 files!)
    sc.camera = bpy.data.objects["CAM_HERO_SHOWCASE"]
    STEP7_V42_BLEND_OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(STEP7_V42_BLEND_OUT))

    print("=" * 78)
    print(f"[v42 Step 7] Saved: {STEP7_V42_BLEND_OUT}")
    print(f"[v42 Step 7] Audit: {audit_path}")
    print(f"  Overall Dual BVH PASS        : {audit['overall_dual_bvh_pass']}")
    print(f"  Strict 0mm Non-Shell Clean   : {audit['strict_0mm_non_shell_zero_overlap']}")
    print(f"  Ext vs Ext (>4mm / 0mm nonSh): {audit['ext_vs_ext']['overlaps_gt4mm_count']} / {audit['ext_vs_ext']['overlaps_strict0mm_non_shell_count']}")
    for h in audit["ext_vs_ext"]["overlaps_strict0mm_non_shell"][:25]:
        print(f"    [EXT-CLASH] {h}")
    for k, v in audit["ext_vs_5_indoors"].items():
        print(f"  Ext vs {k:22s}: {v['overlaps_gt4mm_count']} (>4mm) | {v['overlaps_strict0mm_count']} (0mm) | tris={v['ref_tris']}")
        for h in v["overlaps_strict0mm"][:10]:
            print(f"    [INDOOR-CLASH] {h}")
    rv = audit["rooftop_street_visibility"]
    print(f"  Street Hidden (PH/Ch/AC/Rail): {rv['penthouse_100pct_hidden']} / {rv['chillers_100pct_hidden']} / {rv['west_ac_100pct_hidden']} / {rv['nw_rail_100pct_hidden']}")
    print("=" * 78)

    if audit_only:
        return
    if not audit["overall_dual_bvh_pass"]:
        print("[v42 Step 7] ABORTING RENDERS: Dual BVH check FAILED! Fix overlaps first.")
        return

    if render_stills:
        # 1. 4 Growth Cameras (IDENTICAL to 01_gate1_v42!) + CAM_VERIFY_00018 daylight
        _render_still(bpy.data.objects["CAM_HERO_SHOWCASE"], ARCHIVE_OUT_DIR / "v42_step7_cam_hero_showcase.png", 1600, 900, samples=56)
        _render_still(bpy.data.objects["CAM_ISO_NW"], ARCHIVE_OUT_DIR / "v42_step7_cam_iso_nw.png", 1600, 900, samples=48)
        _render_still(bpy.data.objects["CAM_ISO_SW_SETBACK"], ARCHIVE_OUT_DIR / "v42_step7_cam_iso_sw_setback.png", 1600, 900, samples=56)
        _render_still(bpy.data.objects["CAM_ROOFTOP_SW"], ARCHIVE_OUT_DIR / "v42_step7_cam_rooftop_sw.png", 1600, 900, samples=56)
        _render_still(bpy.data.objects["Cam_Verify_00018"], ARCHIVE_OUT_DIR / "v42_step7_verify_00018_day.png", 1136, 640, samples=64)

        # 2. 4 Orthogonal Elevations
        _render_still(bpy.data.objects["Cam_Elev_North"], ARCHIVE_OUT_DIR / "v42_step7_elev_north.png", 1400, 860, samples=40)
        _render_still(bpy.data.objects["Cam_Elev_West"], ARCHIVE_OUT_DIR / "v42_step7_elev_west.png", 1400, 860, samples=40)
        _render_still(bpy.data.objects["Cam_Elev_East"], ARCHIVE_OUT_DIR / "v42_step7_elev_east.png", 1400, 860, samples=40)
        _render_still(bpy.data.objects["Cam_Elev_South"], ARCHIVE_OUT_DIR / "v42_step7_elev_south.png", 1400, 860, samples=40)

        # 3. 4 Dedicated Key Close-Ups
        _render_still(cam_cu_pet_clean, ARCHIVE_OUT_DIR / "v42_step7_cu_pet_clean.png", 1400, 860, samples=56)
        _render_still(cam_cu_west, ARCHIVE_OUT_DIR / "v42_step7_cu_west_shops.png", 1400, 860, samples=56)
        _render_still(cam_cu_sw_bb, ARCHIVE_OUT_DIR / "v42_step7_cu_sw_setback_billboard.png", 1400, 860, samples=56)
        _render_still(cam_cu_roof, ARCHIVE_OUT_DIR / "v42_step7_cu_rooftop_rf.png", 1400, 860, samples=56)
        print(f"[v42 Step 7] All 13 stills rendered in {ARCHIVE_OUT_DIR}")

    if render_video:
        tt_meta = render_v42_step7_turntable_360(col_cams, ARCHIVE_OUT_DIR, n_frames=120, fps=24, res_x=1920, res_y=1080, samples=16)
        audit["turntable_mp4"] = tt_meta
        audit_path.write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"[v42 Step 7] Encoded 360-deg MP4: {tt_meta}")


if __name__ == "__main__":
    main()
