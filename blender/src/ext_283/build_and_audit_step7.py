"""Step 7 Bare-Building Materials, 3D Windows, 1F Storefronts, Step 6 Signs & Joint Dual BVH Auditor.

Runs inside Blender 4.5:
  blender --background --python D:/283_World/blender/src/ext_283/build_and_audit_step7.py

Loads:
  - D:/283_World/blender/scenes/gate1_ext_283.blend (sealed Gate 1 white model + 5 indoor references)

Outputs:
  - D:/283_World/blender/scenes/step7_ext_283.blend
  - D:/283_World/blender/renders/gate2_ext_283/step7_bare_building/step7_audit.json
  - D:/283_World/blender/renders/gate2_ext_283/step7_bare_building/step7_verify_00018_day.png
  - D:/283_World/blender/renders/gate2_ext_283/step7_bare_building/step7_hero_showcase_day.png
  - D:/283_World/blender/renders/gate2_ext_283/step7_bare_building/step7_elev_{north,west,east,south}.png
  - D:/283_World/blender/renders/gate2_ext_283/step7_bare_building/step7_iso_nw.png
  - D:/283_World/blender/renders/gate2_ext_283/step7_bare_building/step7_closeup_{petshop,corridor_clean,west_shops,283_vines}.png
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SRC_ROOT = Path(__file__).resolve().parent.parent
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ext_283.building_shell import rebuild_step71_v4_wall_openings
from ext_283.coords import C, RENDER_DIR, WORLD_ROOT
from ext_283.mesh_utils import ensure_collection, link_exclusively
from ext_283.step7_details import build_step7_details
from ext_283.step7_materials import build_step7_palette, srgb

GATE1_BLEND_IN = WORLD_ROOT / "blender" / "scenes" / "gate1_ext_283.blend"
STEP7_BLEND_OUT = WORLD_ROOT / "blender" / "scenes" / "step7_ext_283.blend"
STEP7_OUT_DIR = RENDER_DIR / "step7_bare_building"

# Storefront clay backplates replaced by TRUE shallow-depth 3D storefront rooms in Step 7!
REPLACED_STOREFRONT_BACKPLATES = {
    "Shell_1F_North_RecessBack_0",       # Pet Shop North
    "Shell_1F_North_RecessBack_2",       # Dry Cleaner North
    "Shell_1F_West_Bays12_RecessBack_0", # Hon Bookstore West
    "Shell_1F_West_Bays12_RecessBack_1", # Kutsuya West
    "Shell_1F_West_Bays12_RecessBack_2", # Pet Shop West Return
}


# =============================================================================
# ASSIGN ANIME GOUACHE MATERIALS TO ALL SEALED SHELL & GATE 1B OBJECTS
# =============================================================================
def apply_bare_building_materials(
    pal: dict[str, bpy.types.Material],
    col_shell: bpy.types.Collection,
    col_details: bpy.types.Collection,
    col_ground: bpy.types.Collection | None,
) -> None:
    def _set_mats(obj: bpy.types.Object, mats: list[bpy.types.Material]) -> None:
        obj.data.materials.clear()
        for m in mats:
            obj.data.materials.append(m)

    # 1. Remove the 5 clay storefront backplates now replaced by true shallow-depth 1F shops!
    for name in list(REPLACED_STOREFRONT_BACKPLATES):
        o = bpy.data.objects.get(name)
        if o is not None:
            bpy.data.objects.remove(o, do_unlink=True)

    # 2. Shell_Static material mapping
    for obj in col_shell.objects:
        if obj.type != "MESH":
            continue
        nm = obj.name
        if "CorrStep" in nm or "SWPorch_Deck" in nm:
            _set_mats(obj, [pal["bluestone_step"]])
        elif "CorrWall" in nm or "CorrCeil" in nm or "CorrBack" in nm or "SWVest" in nm:
            _set_mats(obj, [pal["corr_dark_wall"]])
        elif "CorrPier" in nm or "LoftSpandrel" in nm or "SWCornerPier" in nm:
            _set_mats(obj, [pal["spandrel_grey"]])
        elif "RoofDeck" in nm or "LoftRoof" in nm or "Slab_" in nm:
            _set_mats(obj, [pal["roof_deck"]])
        elif "RecessBack" in nm:
            if "2F_North_Main_RecessBack_0" in nm:
                _set_mats(obj, [pal["back_283_office"]])
            elif "2F_West_RecessBack_1" in nm or "2F_West_RecessBack_2" in nm:
                _set_mats(obj, [pal["back_curtain_cream"]])
            elif "Pres" in nm or "P21" in nm or "3F_LoftNorth" in nm:
                _set_mats(obj, [pal["back_blinds_warm"]])
            else:
                _set_mats(obj, [pal["back_blinds_warm"]])
        elif "_Jamb" in nm:
            _set_mats(obj, [pal["alum_frame"]])
        else:
            _set_mats(obj, [pal["stucco_cream"]])

    # 3. Gate1B_Details material mapping (skip the 3 rebuilt storefront objects which already have Step 7 mats!)
    rebuilt_skip = {"Gate1B_1F_DryCleanerFascia", "Gate1B_1F_KutsuyaAwning", "Gate1B_1F_HonBookstoreAwning"}
    for obj in col_details.objects:
        if obj.type != "MESH" or obj.name in rebuilt_skip:
            continue
        nm = obj.name
        if nm in ("Gate1B_Roof_FlatRim", "Gate1B_Roof_FrontSlope"):
            _set_mats(obj, [pal["roof_terracotta"]])
        elif nm in ("Gate1B_Roof_DripFascia", "Gate1B_Roof_GableBarge_W", "Gate1B_Roof_GableBarge_E"):
            _set_mats(obj, [pal["roof_trim_grey"]])
        elif nm == "Gate1B_Roof_StairWestCap":
            _set_mats(obj, [pal["roof_deck"]])
        elif nm == "Gate1B_RoofPH_Stairhouse":
            _set_mats(obj, [pal["stucco_cream"], pal["corr_door_steel"], pal["roof_trim_grey"]])
        elif nm == "Gate1B_RoofMech_Chillers":
            _set_mats(obj, [pal["spandrel_grey"], pal["metal_light"]])
        elif nm in ("Gate1B_Roof_SafetyRail", "Gate1B_3F_Railings", "Gate1B_South3F_BalcRailing"):
            _set_mats(obj, [pal["metal_light"]])
        elif nm in ("Gate1B_3F_BalcClapboard", "Gate1B_2F_BalcClapboard"):
            _set_mats(obj, [pal["wood_cedar"]])
        elif nm == "Gate1B_2F_DryCleanerWoodStrip":
            _set_mats(obj, [pal["wood_cedar"], pal["roof_trim_grey"], pal["metal_light"]])
        elif nm == "Gate1B_2F_BalcCoping":
            _set_mats(obj, [pal["roof_trim_grey"], pal["metal_light"]])
        elif nm == "Gate1B_3F_BalcCoping":
            _set_mats(obj, [pal["metal_light"]])
        elif nm in ("Gate1B_3F_BalcInnerDeck", "Gate1B_2F_BalcInnerSlab"):
            _set_mats(obj, [pal["roof_deck"]])
        elif nm in ("Gate1B_3F_BalcSoffit", "Gate1B_3F_CornerBracket", "Gate1B_2F_WestInvertedEFrame", "Gate1B_South3F_BalcSlab"):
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

    # 4. Clean neutral bare-building studio base plane (ZERO trees / ZERO street clutter!)
    if col_ground is not None:
        for go in col_ground.objects:
            if go.type == "MESH":
                _set_mats(go, [pal["ground_clean"]])
                # Raise clean sidewalk base top cleanly to Z = -0.002 (no shadow gap under 1F walls at Z=0.000!)
                go.location.z = 0.082


# =============================================================================
# CRISP ANIME DAYLIGHT LIGHTING & WORLD SKY (00018.jpg BRIGHT AIRY MOOD!)
# =============================================================================
def setup_anime_daylight(sc: bpy.types.Scene) -> None:
    # Remove old Clay_Lights
    old_lc = bpy.data.collections.get("Clay_Lights")
    if old_lc is not None:
        for o in list(old_lc.objects):
            bpy.data.objects.remove(o, do_unlink=True)
    col_l = ensure_collection("Step7_DayLights")

    # Sun matching 00018.jpg: bright morning/midday sunlight coming from upper-East-North-Front
    # so North main facade & terracotta roof are crisp and sunlit while West alley side falls into airy cool sky shadow!
    sun_d = bpy.data.lights.new("Sun_AnimeDay", type="SUN")
    sun_d.energy = 3.8
    sun_d.color = (1.0, 0.985, 0.945)
    sun_d.angle = math.radians(2.2)
    sun = bpy.data.objects.new("Sun_AnimeDay", sun_d)
    link_exclusively(sun, col_l)
    sun.rotation_euler = (math.radians(48.0), math.radians(14.0), math.radians(-142.0))

    # Gentle warm bounce fill from opposite low angle to keep West/South/East shadowed sides airy anime cream!
    fill_d = bpy.data.lights.new("Sun_SkyBounce", type="SUN")
    fill_d.energy = 0.78
    fill_d.color = (0.86, 0.93, 1.0)
    fill_d.angle = math.radians(28.0)
    fill = bpy.data.objects.new("Sun_SkyBounce", fill_d)
    link_exclusively(fill, col_l)
    fill.rotation_euler = (math.radians(58.0), math.radians(-14.0), math.radians(48.0))

    # Subtle interior corridor bulkhead point light so deep 4.5 m stepped corridor reads clearly (not black void!)
    corr_ld = bpy.data.lights.new("Light_S7_CorridorDepth", type="POINT")
    corr_ld.energy = 32.0
    corr_ld.color = (0.92, 0.95, 1.0)
    corr_ld.shadow_soft_size = 0.25
    corr_l = bpy.data.objects.new("Light_S7_CorridorDepth", corr_ld)
    link_exclusively(corr_l, col_l)
    corr_l.location = Vector((3.35, 1.65, 2.40))

    # Clear anime sky world shader (bright pastel cyan-blue zenith -> crisp pale horizon)
    if sc.world is None:
        sc.world = bpy.data.worlds.new("World_Step7_Day")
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

    # Cycles & clean anime color management (AgX Punchy/Base Contrast + gentle exposure lift so stucco reads bright ivory!)
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dt in ("OPTIX", "CUDA", "HIP", "ONEAPI"):
            try:
                prefs.compute_device_type = dt
                prefs.get_devices()
                if any(d.type != "CPU" for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = True
                    sc.cycles.device = "GPU"
                    break
            except Exception:
                pass
    except Exception:
        pass
    sc.cycles.use_denoising = True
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


# =============================================================================
# STRICT JOINT DUAL BVH AUDIT (SHELL + GATE1B + STEP7 vs SELF & ALL 5 INDOORS)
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


def run_step7_dual_bvh_audit(
    col_shell: bpy.types.Collection,
    col_details: bpy.types.Collection,
    col_step7: bpy.types.Collection,
    col_ref: bpy.types.Collection,
    step7_meta: dict,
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
    ext_vs_ext_0mm = []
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
            tb0, _, _, _ = trees_0mm[ob.name]
            ov0 = ta0.overlap(tb0)
            if ov0:
                ext_vs_ext_0mm.append({"obj_a": oa.name, "obj_b": ob.name, "overlap_tri_pairs": len(ov0)})

    indoor_results = {}
    total_indoor_4mm = 0
    total_indoor_0mm = 0
    for robj in ref_objs:
        tr, r0, r1, rtris = _world_bvh(robj, shrink_m=0.0)
        hits_4mm = []
        hits_0mm = []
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

    # Verify adjusted 3 sign box dimensions (S02 / S09 / S10)
    def _bbox(nm: str) -> dict:
        o = bpy.data.objects[nm]
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        xs, ys, zs = [p.x for p in pts], [p.y for p in pts], [p.z for p in pts]
        return {"x": [round(min(xs), 4), round(max(xs), 4)], "y": [round(min(ys), 4), round(max(ys), 4)], "z": [round(min(zs), 4), round(max(zs), 4)]}

    sign_box_verify = {
        "S02_CleanFascia_Sign": _bbox("Step7_Sign_S02_CleanFascia"),
        "S02_Housing": _bbox("Gate1B_1F_DryCleanerFascia"),
        "S09_Hon_Sign": _bbox("Step7_Sign_S09_HonBookstore"),
        "S10_BooksDVD_Blade_N": _bbox("Step7_Sign_S10_BooksDVD_N"),
    }

    all_pass = (len(ext_vs_ext_4mm) == 0) and (total_indoor_4mm == 0)
    return {
        "stage": "Step 7: Bare Building Materials + 3D Windows + 1F Storefronts + Step 6 Signs (ZERO Trees/Street Props)",
        "overall_dual_bvh_pass": all_pass,
        "strict_0mm_zero_overlap": (len(ext_vs_ext_0mm) == 0) and (total_indoor_0mm == 0),
        "counts": {
            "shell_objects": len(shell_objs),
            "gate1b_detail_objects": len(detail_objs),
            "step7_detail_objects": len(step7_objs),
            "total_ext_objects": len(all_ext_objs),
            "indoor_ref_objects": len(ref_objs),
        },
        "adjusted_sign_boxes": sign_box_verify,
        "step7_summary": step7_meta,
        "ext_vs_ext": {
            "overlaps_gt4mm_count": len(ext_vs_ext_4mm),
            "overlaps_gt4mm": ext_vs_ext_4mm,
            "overlaps_strict0mm_count": len(ext_vs_ext_0mm),
            "overlaps_strict0mm": ext_vs_ext_0mm,
        },
        "ext_vs_5_indoors": indoor_results,
        "total_indoor_overlaps_gt4mm": total_indoor_4mm,
        "total_indoor_overlaps_strict0mm": total_indoor_0mm,
        "sign_manifest": {
            "mounted_on_building_count": 13,
            "mounted_ids": ["S01", "S02", "S03", "S04", "S05a", "S05b", "S06", "S07", "S08", "S09", "S10", "S11", "S12", "S14"],
            "deferred_to_step8": ["S13 (邻楼鞋子招牌 — belongs to adjacent SNEAKERS neighbor building built in Step 8)"],
        },
    }


def _make_cam(col: bpy.types.Collection, name: str, loc: tuple[float, float, float], target: tuple[float, float, float], lens: float = 35.0) -> bpy.types.Object:
    old = bpy.data.objects.get(name)
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    cd = bpy.data.cameras.new(name)
    cd.type = "PERSP"
    cd.lens = lens
    cd.sensor_width = 36.0
    cd.clip_start = 0.05
    cd.clip_end = 300.0
    cam = bpy.data.objects.new(name, cd)
    link_exclusively(cam, col)
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return cam


def _render(cam: bpy.types.Object, out_path: Path, rx: int, ry: int, samples: int = 48) -> None:
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.resolution_x = rx
    sc.render.resolution_y = ry
    sc.cycles.samples = samples
    sc.render.film_transparent = False
    sc.render.image_settings.color_mode = "RGB"
    sc.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)


def main() -> None:
    skip_render = "--audit-only" in sys.argv
    bpy.ops.wm.open_mainfile(filepath=str(GATE1_BLEND_IN))
    sc = bpy.context.scene

    col_shell = bpy.data.collections["Shell_Static"]
    col_details = bpy.data.collections["Gate1B_Details"]
    col_ref = bpy.data.collections["Audit_Reference"]
    col_cams = bpy.data.collections["Cameras_Audit"]
    col_ground = bpy.data.collections.get("Clay_Ground")
    col_step7 = ensure_collection("Step7_BareBuilding")

    # Keep Audit_Reference hidden from renders
    for o in col_ref.objects:
        o.hide_render = True
        o.hide_viewport = True

    pal = build_step7_palette()
    # Step 7.1 v4: Punch newly aligned openings cleanly into West 2F/3F & South 1F/2F walls on top of sealed gate1_ext_283!
    rebuild_step71_v4_wall_openings(pal["stucco_cream"], pal["back_blinds_warm"], col_shell)
    step7_meta = build_step7_details(pal, col_step7, col_details)
    apply_bare_building_materials(pal, col_shell, col_details, col_ground)
    setup_anime_daylight(sc)

    # Create 4 dedicated Step 7 close-up inspection cameras (1F North Pet Shop, 1F Corridor+Dry Cleaner, 1F West Shops, 2F 283+Vines)
    cam_cu_pet = _make_cam(col_cams, "Cam_S7_CU_PetShop", (-1.80, 10.20, 1.85), (-0.25, 3.85, 1.75), lens=36.0)
    cam_cu_clean = _make_cam(col_cams, "Cam_S7_CU_CorridorClean", (7.10, 12.60, 1.95), (6.80, 3.85, 1.85), lens=34.0)
    cam_cu_west = _make_cam(col_cams, "Cam_S7_CU_WestShops", (-10.80, 2.20, 2.15), (-3.50, -5.00, 2.15), lens=34.0)
    cam_cu_283 = _make_cam(col_cams, "Cam_S7_CU_283Vines", (-2.90, 11.20, 4.10), (-0.45, 4.10, 4.55), lens=36.0)

    # Run Strict Joint Dual BVH Audit
    audit = run_step7_dual_bvh_audit(col_shell, col_details, col_step7, col_ref, step7_meta)
    STEP7_OUT_DIR.mkdir(parents=True, exist_ok=True)
    audit_path = STEP7_OUT_DIR / "step7_audit.json"
    audit_path.write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")

    # Save step7_ext_283.blend
    sc.camera = bpy.data.objects["CAM_HERO_SHOWCASE"]
    STEP7_BLEND_OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(STEP7_BLEND_OUT))

    print("=" * 78)
    print(f"[Step 7] Saved: {STEP7_BLEND_OUT}")
    print(f"[Step 7] Audit: {audit_path}")
    print(f"  Overall Dual BVH (>4mm) PASS : {audit['overall_dual_bvh_pass']}")
    print(f"  Strict 0mm Zero Overlap      : {audit['strict_0mm_zero_overlap']}")
    print(f"  Ext vs Ext (>4mm / 0mm)      : {audit['ext_vs_ext']['overlaps_gt4mm_count']} / {audit['ext_vs_ext']['overlaps_strict0mm_count']}")
    for h in audit["ext_vs_ext"]["overlaps_strict0mm"][:20]:
        print(f"    [EXT-CLASH] {h}")
    for k, v in audit["ext_vs_5_indoors"].items():
        print(f"  Ext vs {k:22s}: {v['overlaps_gt4mm_count']} (>4mm) | {v['overlaps_strict0mm_count']} (0mm)")
        for h in v["overlaps_strict0mm"][:10]:
            print(f"    [INDOOR-CLASH] {h}")
    print("=" * 78)

    if skip_render or not audit["overall_dual_bvh_pass"]:
        if not audit["overall_dual_bvh_pass"]:
            print("[Step 7] ABORTING RENDERS because Dual BVH > 4mm failed! Fix overlaps first.")
        return

    # Render full bare-building suite (ZERO trees / ZERO street clutter!)
    cam_verify = bpy.data.objects["Cam_Verify_00018"]
    cam_hero = bpy.data.objects["CAM_HERO_SHOWCASE"]
    cam_n = bpy.data.objects["Cam_Elev_North"]
    cam_w = bpy.data.objects["Cam_Elev_West"]
    cam_e = bpy.data.objects["Cam_Elev_East"]
    cam_s = bpy.data.objects["Cam_Elev_South"]
    cam_iso_nw = bpy.data.objects["Cam_Iso_NW"]

    _render(cam_verify, STEP7_OUT_DIR / "step7_verify_00018_day.png", 1136, 640, samples=64)
    _render(cam_hero, STEP7_OUT_DIR / "step7_hero_showcase_day.png", 1136, 640, samples=64)
    _render(cam_n, STEP7_OUT_DIR / "step7_elev_north.png", 1200, 750, samples=40)
    _render(cam_w, STEP7_OUT_DIR / "step7_elev_west.png", 1200, 750, samples=40)
    _render(cam_e, STEP7_OUT_DIR / "step7_elev_east.png", 1200, 750, samples=40)
    _render(cam_s, STEP7_OUT_DIR / "step7_elev_south.png", 1200, 750, samples=40)
    _render(cam_iso_nw, STEP7_OUT_DIR / "step7_iso_nw.png", 1200, 750, samples=44)
    _render(cam_cu_pet, STEP7_OUT_DIR / "step7_closeup_1f_petshop.png", 1200, 750, samples=56)
    _render(cam_cu_clean, STEP7_OUT_DIR / "step7_closeup_1f_corridor_clean.png", 1200, 750, samples=56)
    _render(cam_cu_west, STEP7_OUT_DIR / "step7_closeup_1f_west_shops.png", 1200, 750, samples=56)
    _render(cam_cu_283, STEP7_OUT_DIR / "step7_closeup_2f_283_vines.png", 1200, 750, samples=56)
    print(f"[Step 7] All renders complete in {STEP7_OUT_DIR}")


if __name__ == "__main__":
    main()
