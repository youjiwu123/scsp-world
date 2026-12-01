"""v42 Step 9 Dual-Circuit Four-State Lighting System & 8x 1:1 Macro Inspection Cameras (`ext_283`).

Strict Dual Night Circuit Architecture (100% aligned with official 00319.jpg / 00320.jpg):
  1. `LightGroup_Office_2F` (Collection + Shaders):
     - Controls 2F `2 8 3` large north window (`Shell_2F_North_Main_RecessBack_0`),
       2F north tree-behind frosted window (`Step7_Win_2F_North_TreeFrosted` + `RecessBack_1`),
       and 2F west `0010` dual-curtain windows (`Shell_2F_West_RecessBack_3/4`).
     - ON in `night_on` (00319) & warm-low in `dusk` (00351); COMPLETELY OFF in `night_off` (00320)!
     - In `day` (00018), lifts `back_283_office` brightness ~12% for airy clarity without losing S01 legibility.

  2. `LightGroup_Street_AlwaysOn` (Collection + Shaders):
     - Controls 2F front 4 round chrome wall sconces, 2F west corridor 3 hanging lanterns,
       1F Pet Shop / Dry Cleaner / Kutsuya / Hon Bookstore fascia lightboxes & interior showcases,
       NW corner standing lightbox `S14`, `S11` standing lantern, `S10 BOOKS DVD` vertical blade,
       3F South `16:9` Story Billboard twin gooseneck spotlights, Japanese curved-arm street lamps,
       1F north corridor & SW covered arcade entry lights, and South 1F vending machine illumination.
     - ALWAYS ON in `dusk`, `night_on` (00319), and `night_off` (00320); bright lightbox faces tuned
       under AgX to hit measured sRGB >= 238 (zero grey dullness!).
"""

from __future__ import annotations

import math
import bpy
from mathutils import Vector

from .build_and_audit_step7 import _make_cam
from .mesh_utils import ensure_collection, link_exclusively
from .step7_materials import _new_mat, make_emissive_mat, srgb


def _aim_light_at(light_obj: bpy.types.Object, target: tuple[float, float, float]) -> None:
    direction = Vector(target) - light_obj.location
    light_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def _create_area_light(
    col: bpy.types.Collection,
    name: str,
    loc: tuple[float, float, float],
    target: tuple[float, float, float],
    size_x: float,
    size_y: float,
    color: tuple[float, float, float],
    energy: float,
    spread_deg: float = 125.0,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.shape = "RECTANGLE"
    ld.size = size_x
    ld.size_y = size_y
    ld.color = color
    ld.energy = energy
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld)
    link_exclusively(obj, col)
    obj.location = Vector(loc)
    _aim_light_at(obj, target)
    return obj


def _create_spot_light(
    col: bpy.types.Collection,
    name: str,
    loc: tuple[float, float, float],
    target: tuple[float, float, float],
    color: tuple[float, float, float],
    energy: float,
    spot_deg: float = 100.0,
    blend: float = 0.65,
    radius: float = 0.08,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="SPOT")
    ld.color = color
    ld.energy = energy
    ld.spot_size = math.radians(spot_deg)
    ld.spot_blend = blend
    ld.shadow_soft_size = radius
    obj = bpy.data.objects.new(name, ld)
    link_exclusively(obj, col)
    obj.location = Vector(loc)
    _aim_light_at(obj, target)
    return obj


def _create_point_light(
    col: bpy.types.Collection,
    name: str,
    loc: tuple[float, float, float],
    color: tuple[float, float, float],
    energy: float,
    radius: float = 0.12,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="POINT")
    ld.color = color
    ld.energy = energy
    ld.shadow_soft_size = radius
    obj = bpy.data.objects.new(name, ld)
    link_exclusively(obj, col)
    obj.location = Vector(loc)
    return obj


def _mix_rgba_io(mix_node: bpy.types.Node):
    """Return (factor_in, col_a_in, col_b_in, col_out) safely for Blender 4.x ShaderNodeMix(RGBA)."""
    rgba_ins = [s for s in mix_node.inputs if s.type == "RGBA"]
    rgba_outs = [s for s in mix_node.outputs if s.type == "RGBA"]
    return mix_node.inputs[0], rgba_ins[0], rgba_ins[1], rgba_outs[0]


def _set_sign_emission(
    mat_name: str,
    strength: float,
    tint_rgb: tuple[int, int, int] | None = None,
) -> None:
    """Safely wire and control Principled BSDF Emission on any Step 6/7/8 sign or gouache material."""
    mat = bpy.data.materials.get(mat_name)
    if mat is None or not mat.use_nodes:
        return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return

    # Find or create clean emission tint node fed by whatever feeds Base Color
    bc_inp = bsdf.inputs["Base Color"]
    em_col_inp = bsdf.inputs["Emission Color"]
    em_str_inp = bsdf.inputs["Emission Strength"]

    tint_node = nt.nodes.get("S9_EmitTint")
    if tint_node is None:
        tint_node = nt.nodes.new("ShaderNodeMix")
        tint_node.name = "S9_EmitTint"
        tint_node.data_type = "RGBA"
        tint_node.blend_type = "MULTIPLY"
        fac_in, col_a, col_b, col_out = _mix_rgba_io(tint_node)
        if bc_inp.is_linked:
            src_sock = bc_inp.links[0].from_socket
            nt.links.new(src_sock, col_a)
        else:
            col_a.default_value = tuple(bc_inp.default_value)
        nt.links.new(col_out, em_col_inp)
    else:
        fac_in, col_a, col_b, col_out = _mix_rgba_io(tint_node)

    if tint_rgb is not None:
        fac_in.default_value = 1.0
        col_b.default_value = srgb(*tint_rgb)
    else:
        fac_in.default_value = 0.0
        col_b.default_value = (1.0, 1.0, 1.0, 1.0)

    em_str_inp.default_value = strength


def _set_emissive_node(mat_name: str, rgb: tuple[int, int, int], strength: float) -> None:
    mat = bpy.data.materials.get(mat_name)
    if mat is None or not mat.use_nodes:
        return
    nt = mat.node_tree
    em = next((n for n in nt.nodes if n.type == "EMISSION"), None)
    if em is not None:
        em.inputs["Color"].default_value = srgb(*rgb)
        em.inputs["Strength"].default_value = strength
        return
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        bsdf.inputs["Emission Color"].default_value = srgb(*rgb)
        bsdf.inputs["Emission Strength"].default_value = strength


def _build_283_office_backing_shader() -> bpy.types.Material:
    """Upgrade Mat_S7_Back_283Office with subtle vertical architectural depth gradient for warm 00319 layers."""
    mat, nt = _new_mat("Mat_S7_Back_283Office")
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.name = "S9_283Back_BSDF"
    bsdf.inputs["Roughness"].default_value = 0.85
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.12

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Gentle bottom-to-top warm interior gradient (warm desk glow lower, airy ceiling light upper)
    grad = nt.nodes.new("ShaderNodeValToRGB")
    grad.name = "S9_283Back_Grad"
    grad.color_ramp.elements[0].position = 0.08
    grad.color_ramp.elements[0].color = srgb(108, 158, 178)
    grad.color_ramp.elements[1].position = 0.88
    grad.color_ramp.elements[1].color = srgb(126, 178, 198)
    nt.links.new(sep.outputs["Z"], grad.inputs["Fac"])

    nt.links.new(grad.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(grad.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.42

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_dedicated_step9_materials() -> None:
    """Create & bind dedicated Step 9 controllable materials without modifying any 283 geometry."""
    # 1. Upgrade 283 Office backing shader
    _build_283_office_backing_shader()

    # 2. Dedicated 2F North Tree-Behind Frosted Office Glass (isolated from 1F/3F storage frosted glass!)
    mat_tree_win, nt_tw = _new_mat("Mat_S9_Glass_2FTreeOffice")
    out_tw = nt_tw.nodes.new("ShaderNodeOutputMaterial")
    bsdf_tw = nt_tw.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_tw.name = "S9_TreeWin_BSDF"
    bsdf_tw.inputs["Base Color"].default_value = srgb(210, 220, 228)
    bsdf_tw.inputs["Roughness"].default_value = 0.34
    if "Coat Weight" in bsdf_tw.inputs:
        bsdf_tw.inputs["Coat Weight"].default_value = 0.32
        bsdf_tw.inputs["Coat Roughness"].default_value = 0.16
    bsdf_tw.inputs["Emission Color"].default_value = srgb(255, 226, 146)
    bsdf_tw.inputs["Emission Strength"].default_value = 0.0
    nt_tw.links.new(bsdf_tw.outputs["BSDF"], out_tw.inputs["Surface"])

    win_tree = bpy.data.objects.get("Step7_Win_2F_North_TreeFrosted")
    if win_tree is not None and len(win_tree.data.materials) >= 3:
        win_tree.data.materials[2] = mat_tree_win
    back_tree = bpy.data.objects.get("Shell_2F_North_Main_RecessBack_1")
    if back_tree is not None and len(back_tree.data.materials) >= 1:
        back_tree.data.materials[0] = mat_tree_win

    # 3. Dedicated Opal Emitter Materials for Street_AlwaysOn fixtures (split from shared Mat_S7_Sconce_Opal)
    mat_pendant_opal = make_emissive_mat("Mat_S9_Pendant_Opal", (255, 222, 152), strength=0.0)
    pend = bpy.data.objects.get("Gate1B_2F_WestPendantLamps")
    if pend is not None and len(pend.data.materials) >= 1:
        pend.data.materials[0] = mat_pendant_opal

    mat_bb_opal = make_emissive_mat("Mat_S9_BillboardSpot_Opal", (255, 246, 228), strength=0.0)
    bb_frame = bpy.data.objects.get("Gate1B_3F_SouthBillboardFrame")
    if bb_frame is not None and len(bb_frame.data.materials) >= 3:
        bb_frame.data.materials[2] = mat_bb_opal

    # Make Mat_S7_Sconce_Opal controllable via Principled Emission
    mat_sconce = bpy.data.materials.get("Mat_S7_Sconce_Opal")
    if mat_sconce is not None:
        _set_sign_emission("Mat_S7_Sconce_Opal", 0.0)


def setup_step9_dual_circuit_lights(sc: bpy.types.Scene) -> dict[str, list[str]]:
    """Build clean dual-circuit Blender Light Collections:
      - Step9_Env_Sky
      - LightGroup_Office_2F
      - LightGroup_Street_AlwaysOn
    """
    _build_dedicated_step9_materials()

    # Clear legacy Step7_DayLights so there are ZERO stray ungrouped lights
    old_day = bpy.data.collections.get("Step7_DayLights")
    if old_day is not None:
        for o in list(old_day.objects):
            bpy.data.objects.remove(o, do_unlink=True)

    col_env = ensure_collection("Step9_Env_Sky")
    col_off = ensure_collection("LightGroup_Office_2F")
    col_str = ensure_collection("LightGroup_Street_AlwaysOn")
    for c in (col_env, col_off, col_str):
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)

    # --- 1. Environment Sky Lights (Sun/Moon Key + Sky Fill) ---
    sun_d = bpy.data.lights.new("Sun_Env_Key", type="SUN")
    sun_d.energy = 3.9
    sun_d.color = (1.0, 0.985, 0.945)
    sun_d.angle = math.radians(2.0)
    sun_obj = bpy.data.objects.new("Sun_Env_Key", sun_d)
    link_exclusively(sun_obj, col_env)
    sun_obj.rotation_euler = (math.radians(48.0), math.radians(14.0), math.radians(-142.0))

    fill_d = bpy.data.lights.new("Sun_Env_Fill", type="SUN")
    fill_d.energy = 0.85
    fill_d.color = (0.86, 0.93, 1.0)
    fill_d.angle = math.radians(28.0)
    fill_obj = bpy.data.objects.new("Sun_Env_Fill", fill_d)
    link_exclusively(fill_obj, col_env)
    fill_obj.rotation_euler = (math.radians(58.0), math.radians(-14.0), math.radians(48.0))

    # --- 2. LightGroup_Office_2F (00319 ON / 00320 COMPLETELY OFF!) ---
    _create_area_light(
        col_off, "Office2F_Spill_283_North",
        loc=(0.10, 3.96, 4.88), target=(0.10, 7.20, 3.95),
        size_x=3.80, size_y=1.15, color=(1.0, 0.85, 0.56), energy=115.0, spread_deg=135.0,
    )
    _create_area_light(
        col_off, "Office2F_Spill_TreeWin_North",
        loc=(4.35, 3.96, 4.90), target=(4.35, 7.40, 4.50),
        size_x=1.55, size_y=1.05, color=(1.0, 0.83, 0.52), energy=80.0, spread_deg=130.0,
    )
    _create_area_light(
        col_off, "Office2F_Spill_West0010_N",
        loc=(-3.16, 1.55, 4.75), target=(-5.20, 1.55, 4.20),
        size_x=1.80, size_y=0.90, color=(1.0, 0.84, 0.54), energy=42.0, spread_deg=125.0,
    )
    _create_area_light(
        col_off, "Office2F_Spill_West0010_S",
        loc=(-3.16, -1.70, 4.75), target=(-5.20, -1.70, 4.20),
        size_x=1.80, size_y=0.90, color=(1.0, 0.84, 0.54), energy=42.0, spread_deg=125.0,
    )

    # --- 3. LightGroup_Street_AlwaysOn (Dusk / 00319 / 00320 ALWAYS ON!) ---
    # 3A. 2F Front 4 Round Chrome Wall Sconces (exact X calibrated to 00319.jpg light pools!)
    sconce_xs = (1.760, 0.505, -0.750, -2.005)
    for i, sx in enumerate(sconce_xs):
        # Downward pool onto canopy & sidewalk
        _create_spot_light(
            col_str, f"Street_WallSconce_Spot_{i}",
            loc=(sx, 5.18, 2.94), target=(sx, 5.42, 0.00),
            color=(1.0, 0.89, 0.70), energy=65.0, spot_deg=118.0, blend=0.78, radius=0.08,
        )
        # Soft semicircular warm halo hugging red-wood clapboard right behind/above each sconce
        _create_point_light(
            col_str, f"Street_WallSconce_Halo_{i}",
            loc=(sx, 5.36, 3.10), color=(1.0, 0.89, 0.70), energy=22.0, radius=0.11,
        )

    # 3B. 2F West Corridor 3 Hanging Lanterns
    for i, py in enumerate((2.850, 1.850, -6.500)):
        _create_point_light(
            col_str, f"Street_WestPendant_{i}",
            loc=(-3.36, py, 4.72), color=(1.0, 0.80, 0.46), energy=34.0, radius=0.11,
        )

    # 3C. 1F Pet Shop Interior Showcase Lights (illuminates North glass + West 3-bay glass doors!)
    # Balanced so ceiling strip hits sRGB >= 240 while white "Dogs & Cats / pet shop" glass text stays crisp!
    for i, px in enumerate((-1.55, 0.00, 1.55)):
        _create_area_light(
            col_str, f"Street_PetShop_Int_{i}",
            loc=(px, 2.75, 2.58), target=(px, 3.60, 0.35),
            size_x=1.20, size_y=0.90, color=(1.0, 0.90, 0.72), energy=112.0, spread_deg=130.0,
        )
    _create_area_light(
        col_str, "Street_PetShop_WestCorner",
        loc=(-2.25, 1.35, 2.56), target=(-3.05, 1.35, 0.50),
        size_x=2.20, size_y=0.80, color=(1.0, 0.90, 0.72), energy=115.0, spread_deg=130.0,
    )
    # Gentle warm exterior sidewalk wash right outside Pet Shop glass
    _create_area_light(
        col_str, "Street_PetShop_SidewalkSpill",
        loc=(0.00, 4.02, 1.75), target=(0.00, 5.60, 0.00),
        size_x=4.40, size_y=1.10, color=(1.0, 0.90, 0.74), energy=48.0, spread_deg=140.0,
    )

    # 3D. 1F Dry Cleaner Interior & Fascia Glow
    for i, cx in enumerate((6.10, 9.40)):
        _create_area_light(
            col_str, f"Street_CleanShop_Int_{i}",
            loc=(cx, 2.95, 2.58), target=(cx, 3.65, 0.45),
            size_x=2.20, size_y=0.85, color=(0.97, 0.97, 1.0), energy=195.0, spread_deg=135.0,
        )
        _create_area_light(
            col_str, f"Street_CleanFascia_Spill_{i}",
            loc=(cx, 4.78, 3.35), target=(cx, 6.80, 1.80),
            size_x=2.80, size_y=0.75, color=(0.90, 0.95, 1.0), energy=42.0, spread_deg=135.0,
        )

    # 3E. 1F West Shops (Kutsuya Shoe Shop & Hon Bookstore) Interiors + Gentle Fascia Wash
    _create_area_light(
        col_str, "Street_Kutsuya_Int",
        loc=(-2.50, -1.95, 2.38), target=(-3.10, -1.95, 0.45),
        size_x=1.80, size_y=0.65, color=(1.0, 0.90, 0.70), energy=145.0, spread_deg=135.0,
    )
    for i, hy in enumerate((-5.20, -7.80)):
        _create_area_light(
            col_str, f"Street_HonShop_Int_{i}",
            loc=(-2.45, hy, 2.56), target=(-3.15, hy, 0.45),
            size_x=1.85, size_y=0.70, color=(1.0, 0.91, 0.72), energy=165.0, spread_deg=135.0,
        )
    # Soft warm downward graze under Kutsuya/Hon signs along West alley
    _create_spot_light(
        col_str, "Street_WestShops_AlleyWash",
        loc=(-4.65, -2.00, 4.95), target=(-4.20, -2.00, 2.20),
        color=(1.0, 0.92, 0.78), energy=45.0, spot_deg=110.0, blend=0.80, radius=0.25,
    )
    _create_spot_light(
        col_str, "Street_HonFascia_Wash",
        loc=(-4.65, -6.50, 4.45), target=(-4.18, -6.50, 2.20),
        color=(0.96, 0.96, 0.90), energy=48.0, spot_deg=115.0, blend=0.80, radius=0.25,
    )

    # 3F. Standing & Blade Lightbox Local Spill Lights (S14, S11, S10)
    _create_point_light(col_str, "Street_S14_LightboxSpill", (-2.48, 4.42, 0.72), (1.0, 0.90, 0.72), 20.0, radius=0.14)
    _create_point_light(col_str, "Street_S11_HonStandSpill", (-3.55, -4.25, 0.52), (1.0, 0.84, 0.64), 16.0, radius=0.12)
    _create_point_light(col_str, "Street_S10_BooksDVDSpill", (-3.92, -9.63, 2.10), (1.0, 0.72, 0.72), 22.0, radius=0.16)

    # 3G. 3F South 16:9 Story Billboard Twin Gooseneck Spotlights
    _create_spot_light(
        col_str, "Street_Billboard3F_Spot_W",
        loc=(-1.25, -11.16, 9.08), target=(-1.12, -10.65, 8.05),
        color=(1.0, 0.96, 0.88), energy=105.0, spot_deg=82.0, blend=0.68, radius=0.06,
    )
    _create_spot_light(
        col_str, "Street_Billboard3F_Spot_E",
        loc=(+0.25, -11.16, 9.08), target=(+0.12, -10.65, 8.05),
        color=(1.0, 0.96, 0.88), energy=105.0, spot_deg=82.0, blend=0.68, radius=0.06,
    )

    # 3H. Japanese Curved-Arm LED Street Lamps (NE Corner & East Mid) + East 283 Plate Accent & West Alley Lamp
    _create_spot_light(
        col_str, "Street_StreetLamp_NE",
        loc=(12.25, 8.52, 6.66), target=(12.25, 8.20, 0.00),
        color=(1.0, 0.94, 0.84), energy=460.0, spot_deg=118.0, blend=0.65, radius=0.18,
    )
    _create_spot_light(
        col_str, "Street_StreetLamp_East",
        loc=(14.62, -13.20, 6.66), target=(13.60, -13.20, 0.00),
        color=(1.0, 0.94, 0.84), energy=460.0, spot_deg=118.0, blend=0.65, radius=0.18,
    )
    # Focused architectural accent light aimed dead-center on East 3F vertical `283` gold nameplate (Y=-2.85, Z=6.68..8.42)!
    _create_spot_light(
        col_str, "Street_East283Plate_Accent",
        loc=(12.60, -2.85, 8.75), target=(11.94, -2.85, 7.45),
        color=(1.0, 0.93, 0.78), energy=38.0, spot_deg=68.0, blend=0.72, radius=0.06,
    )
    _create_spot_light(
        col_str, "Street_WestAlley_LampSpill",
        loc=(-9.60, -6.50, 7.40), target=(-6.20, -6.50, 0.00),
        color=(0.74, 0.78, 1.0), energy=145.0, spot_deg=122.0, blend=0.75, radius=0.25,
    )

    # 3I. South 1F Vending Machine Spill + 1F Corridor & SW Covered Arcade Entry Lights
    _create_area_light(
        col_str, "Street_Vending_South1F_Spill",
        loc=(3.07, -14.28, 1.25), target=(3.07, -16.00, 0.20),
        size_x=0.95, size_y=0.90, color=(0.90, 0.96, 1.0), energy=52.0, spread_deg=135.0,
    )
    _create_point_light(col_str, "Street_CorridorDepth", (3.35, 2.55, 2.38), (1.0, 0.95, 0.86), 55.0, radius=0.22)
    _create_point_light(col_str, "Street_SWArcadeEntry", (0.20, -12.00, 2.55), (1.0, 0.93, 0.80), 85.0, radius=0.25)
    _create_point_light(col_str, "Street_SWInnerFoyer", (3.05, -12.00, 2.40), (1.0, 0.92, 0.78), 65.0, radius=0.22)

    # Save base night energies as custom props so state switching is 100% deterministic & idempotent!
    for o in list(col_off.objects) + list(col_str.objects):
        if o.type == "LIGHT":
            o["base_night_energy"] = float(o.data.energy)

    return {
        "Step9_Env_Sky": sorted(o.name for o in col_env.objects),
        "LightGroup_Office_2F": sorted(o.name for o in col_off.objects),
        "LightGroup_Street_AlwaysOn": sorted(o.name for o in col_str.objects),
    }


def _configure_world_sky(sc: bpy.types.Scene, state: str) -> None:
    if sc.world is None:
        sc.world = bpy.data.worlds.new("World_Step9_v42")
    sc.world.use_nodes = True
    nt = sc.world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_lit = nt.nodes.new("ShaderNodeBackground")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    if state == "day":
        bg_cam.inputs["Strength"].default_value = 1.18
        bg_lit.inputs["Strength"].default_value = 0.88
        ramp.color_ramp.elements[0].position = 0.02
        ramp.color_ramp.elements[0].color = srgb(222, 240, 254)
        e1 = ramp.color_ramp.elements.new(0.28)
        e1.color = srgb(150, 206, 252)
        ramp.color_ramp.elements[2].position = 0.72
        ramp.color_ramp.elements[2].color = srgb(108, 178, 246)
    elif state == "dusk":
        bg_cam.inputs["Strength"].default_value = 1.06
        bg_lit.inputs["Strength"].default_value = 0.50
        ramp.color_ramp.elements[0].position = 0.00
        ramp.color_ramp.elements[0].color = srgb(255, 178, 102)
        e1 = ramp.color_ramp.elements.new(0.18)
        e1.color = srgb(246, 136, 98)
        e2 = ramp.color_ramp.elements.new(0.42)
        e2.color = srgb(186, 120, 154)
        ramp.color_ramp.elements[3].position = 0.78
        ramp.color_ramp.elements[3].color = srgb(98, 86, 148)
    else:
        # Deep anime indigo-violet night sky matching 00319.jpg / 00320.jpg (NEVER pitch black!)
        bg_cam.inputs["Strength"].default_value = 1.02
        bg_lit.inputs["Strength"].default_value = 0.44
        ramp.color_ramp.elements[0].position = 0.00
        ramp.color_ramp.elements[0].color = srgb(50, 52, 118)
        e1 = ramp.color_ramp.elements.new(0.22)
        e1.color = srgb(32, 36, 98)
        ramp.color_ramp.elements[2].position = 0.68
        ramp.color_ramp.elements[2].color = srgb(16, 20, 66)

    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg_cam.inputs["Color"])
    nt.links.new(ramp.outputs["Color"], bg_lit.inputs["Color"])

    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_w = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix_w.inputs["Fac"])
    nt.links.new(bg_lit.outputs["Background"], mix_w.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_w.inputs[2])
    nt.links.new(mix_w.outputs["Shader"], out.inputs["Surface"])


def _configure_compositor_glare(sc: bpy.types.Scene, state: str) -> None:
    """Restrained anime Fog Glow ONLY in Dusk & Night states (zero washout on text, OFF in Day)."""
    if state == "day":
        sc.use_nodes = False
        return
    sc.use_nodes = True
    nt = sc.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    gl = nt.nodes.new("CompositorNodeGlare")
    gl.glare_type = "FOG_GLOW"
    gl.quality = "HIGH"
    if state == "dusk":
        gl.threshold = 1.95
        gl.mix = -0.88
        gl.size = 7
    else:
        gl.threshold = 1.65
        gl.mix = -0.82
        gl.size = 7
    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(rl.outputs["Image"], gl.inputs["Image"])
    nt.links.new(gl.outputs["Image"], comp.inputs["Image"])


def _update_upper_glass_for_state(state: str) -> None:
    """Keep 3F & unlit upper windows sky-matched across Day / Dusk / Night."""
    mat_sky = bpy.data.materials.get("Mat_S7_Glass_UpperSky")
    if mat_sky and mat_sky.use_nodes:
        mix_c = next((n for n in mat_sky.node_tree.nodes if n.type == "MIX"), None)
        if mix_c:
            _, col_a, col_b, _ = _mix_rgba_io(mix_c)
            if state == "day":
                col_a.default_value = srgb(172, 206, 224)
                col_b.default_value = srgb(224, 242, 252)
            elif state == "dusk":
                col_a.default_value = srgb(184, 146, 138)
                col_b.default_value = srgb(244, 202, 168)
            else:
                col_a.default_value = srgb(44, 54, 98)
                col_b.default_value = srgb(76, 88, 144)

    mat_fr = bpy.data.materials.get("Mat_S7_Glass_Frosted")
    if mat_fr and mat_fr.use_nodes:
        bsdf = next((n for n in mat_fr.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            if state == "day":
                bsdf.inputs["Base Color"].default_value = srgb(210, 220, 228)
            elif state == "dusk":
                bsdf.inputs["Base Color"].default_value = srgb(216, 184, 164)
            else:
                bsdf.inputs["Base Color"].default_value = srgb(56, 66, 108)


def apply_step9_lighting_state(sc: bpy.types.Scene, state: str) -> None:
    """Switch the entire 283 World scene deterministically between 'day', 'dusk', 'night_on', 'night_off'."""
    assert state in ("day", "dusk", "night_on", "night_off"), f"Invalid Step 9 state: {state}"

    _configure_world_sky(sc, state)
    _configure_compositor_glare(sc, state)
    _update_upper_glass_for_state(state)

    # 1. Environment Sun / Moon
    sun_key = bpy.data.objects["Sun_Env_Key"]
    sun_fill = bpy.data.objects["Sun_Env_Fill"]
    if state == "day":
        sun_key.data.energy = 3.9
        sun_key.data.color = (1.0, 0.985, 0.945)
        sun_key.data.angle = math.radians(2.0)
        sun_key.rotation_euler = (math.radians(48.0), math.radians(14.0), math.radians(-142.0))
        sun_fill.data.energy = 0.85
        sun_fill.data.color = (0.86, 0.93, 1.0)
        sun_fill.rotation_euler = (math.radians(58.0), math.radians(-14.0), math.radians(48.0))
    elif state == "dusk":
        sun_key.data.energy = 4.25
        sun_key.data.color = (1.0, 0.52, 0.22)
        sun_key.data.angle = math.radians(2.8)
        sun_key.rotation_euler = (math.radians(74.0), math.radians(8.0), math.radians(-126.0))
        sun_fill.data.energy = 0.55
        sun_fill.data.color = (0.86, 0.62, 0.80)
        sun_fill.rotation_euler = (math.radians(54.0), math.radians(-16.0), math.radians(52.0))
    else:
        # Night moonlight (cool indigo-violet anime key + soft purple-blue fill matching 00319/00320!)
        sun_key.data.energy = 0.42
        sun_key.data.color = (0.48, 0.54, 1.0)
        sun_key.data.angle = math.radians(8.0)
        sun_key.rotation_euler = (math.radians(46.0), math.radians(12.0), math.radians(-148.0))
        sun_fill.data.energy = 0.22
        sun_fill.data.color = (0.46, 0.50, 0.96)
        sun_fill.rotation_euler = (math.radians(62.0), math.radians(-15.0), math.radians(45.0))

    # 2. LightGroup_Office_2F Collection (ON in night_on, low-warm in dusk, 100% OFF in day & night_off!)
    col_off = bpy.data.collections["LightGroup_Office_2F"]
    off_scale = {"day": 0.0, "dusk": 0.32, "night_on": 1.00, "night_off": 0.0}[state]
    col_off.hide_render = (off_scale <= 0.0)
    col_off.hide_viewport = (off_scale <= 0.0)
    for lo in col_off.objects:
        if lo.type == "LIGHT":
            lo.data.energy = float(lo.get("base_night_energy", 50.0)) * off_scale
            lo.hide_render = (off_scale <= 0.0)
            lo.hide_viewport = (off_scale <= 0.0)

    # 2F Office Window Emissive Shaders
    mat_283 = bpy.data.materials["Mat_S7_Back_283Office"]
    grad_283 = mat_283.node_tree.nodes["S9_283Back_Grad"]
    bsdf_283 = mat_283.node_tree.nodes["S9_283Back_BSDF"]

    mat_tw = bpy.data.materials["Mat_S9_Glass_2FTreeOffice"]
    bsdf_tw = mat_tw.node_tree.nodes["S9_TreeWin_BSDF"]

    if state == "day":
        # Lifted ~12% over Step 7/8 (102,148,168@0.35 -> 114..132,166..184,186..204@0.44) for airy 00018 clarity!
        grad_283.color_ramp.elements[0].color = srgb(112, 162, 184)
        grad_283.color_ramp.elements[1].color = srgb(136, 186, 206)
        bsdf_283.inputs["Emission Strength"].default_value = 0.44
        _set_sign_emission("Mat_S7_Sign_S01_283", 0.64)
        bsdf_tw.inputs["Base Color"].default_value = srgb(210, 220, 228)
        bsdf_tw.inputs["Emission Strength"].default_value = 0.0
        _set_sign_emission("Mat_S7_Back_CurtainCream", 0.0)
    elif state == "dusk":
        grad_283.color_ramp.elements[0].color = srgb(248, 198, 124)
        grad_283.color_ramp.elements[1].color = srgb(255, 224, 162)
        bsdf_283.inputs["Emission Strength"].default_value = 0.98
        _set_sign_emission("Mat_S7_Sign_S01_283", 0.72, tint_rgb=(255, 232, 110))
        bsdf_tw.inputs["Base Color"].default_value = srgb(240, 194, 146)
        bsdf_tw.inputs["Emission Color"].default_value = srgb(255, 206, 128)
        bsdf_tw.inputs["Emission Strength"].default_value = 1.15
        _set_sign_emission("Mat_S7_Back_CurtainCream", 1.10, tint_rgb=(255, 214, 140))
    elif state == "night_on":
        # Rich warm golden-amber 00319.jpg 283 office glow with crisp warm-amber tape readability!
        grad_283.color_ramp.elements[0].color = srgb(255, 200, 96)
        grad_283.color_ramp.elements[1].color = srgb(255, 236, 174)
        bsdf_283.inputs["Emission Strength"].default_value = 3.45
        _set_sign_emission("Mat_S7_Sign_S01_283", 0.92, tint_rgb=(234, 168, 46))
        bsdf_tw.inputs["Base Color"].default_value = srgb(255, 222, 142)
        bsdf_tw.inputs["Emission Color"].default_value = srgb(255, 218, 130)
        bsdf_tw.inputs["Emission Strength"].default_value = 3.60
        _set_sign_emission("Mat_S7_Back_CurtainCream", 3.30, tint_rgb=(255, 214, 132))
    else:
        # night_off (00320.jpg): LightGroup_Office_2F 100% OFF! Soft cool indigo night-glass reflection (NOT pitch-black!)
        grad_283.color_ramp.elements[0].color = srgb(68, 82, 124)
        grad_283.color_ramp.elements[1].color = srgb(98, 114, 160)
        bsdf_283.inputs["Emission Strength"].default_value = 0.14
        # Crisp unlit yellow tape catching night ambient/wall-lamp bounce (matches 00320.jpg!)
        _set_sign_emission("Mat_S7_Sign_S01_283", 0.24, tint_rgb=(236, 218, 136))
        bsdf_tw.inputs["Base Color"].default_value = srgb(68, 80, 122)
        bsdf_tw.inputs["Emission Color"].default_value = srgb(66, 78, 122)
        bsdf_tw.inputs["Emission Strength"].default_value = 0.08
        _set_sign_emission("Mat_S7_Back_CurtainCream", 0.0)

    # 3. LightGroup_Street_AlwaysOn Collection (IDENTICAL ON in night_on & night_off, warm-mid in dusk!)
    col_str = bpy.data.collections["LightGroup_Street_AlwaysOn"]
    col_str.hide_render = False
    col_str.hide_viewport = False
    for lo in col_str.objects:
        if lo.type != "LIGHT":
            continue
        base_e = float(lo.get("base_night_energy", 50.0))
        nm = lo.name
        if state == "day":
            # Keep only subtle interior/foyer fill in daytime; exterior sconces/lamps/billboard spots OFF
            if nm in ("Street_CorridorDepth", "Street_SWArcadeEntry", "Street_SWInnerFoyer"):
                lo.data.energy = base_e * 0.45
                lo.hide_render = False
            elif "PetShop_Int" in nm or "CleanShop_Int" in nm or "Kutsuya_Int" in nm or "HonShop_Int" in nm:
                lo.data.energy = base_e * 0.22
                lo.hide_render = False
            else:
                lo.data.energy = 0.0
                lo.hide_render = True
        elif state == "dusk":
            lo.data.energy = base_e * 0.48
            lo.hide_render = False
        else:
            # night_on & night_off: 100% identical Street_AlwaysOn!
            lo.data.energy = base_e
            lo.hide_render = False
        lo.hide_viewport = lo.hide_render

    # 3B. Street_AlwaysOn Emissive Fixtures, Lightboxes & Shop Interiors
    if state == "day":
        _set_sign_emission("Mat_S7_Sconce_Opal", 0.0)
        _set_emissive_node("Mat_S9_Pendant_Opal", (245, 238, 224), 0.0)
        _set_emissive_node("Mat_S9_BillboardSpot_Opal", (245, 242, 236), 0.0)
        _set_emissive_node("Mat_S9_StreetLamp_Lens", (248, 248, 248), 0.25)

        _set_emissive_node("Mat_S7_Pet_CeilingLight", (255, 240, 208), 5.0)
        _set_emissive_node("Mat_S7_Clean_LightTube", (232, 244, 255), 3.6)
        _set_emissive_node("Mat_S7_Hon_CeilingLight", (255, 236, 196), 3.2)
        _set_sign_emission("Mat_S7_Pet_IntWall", 0.0)
        _set_sign_emission("Mat_S7_Clean_IntWall", 0.0)
        _set_sign_emission("Mat_S7_Hon_IntWall", 0.0)

        _set_sign_emission("Mat_S7_Sign_S02_CleanFascia", 0.28)
        _set_sign_emission("Mat_S7_Sign_S03_CleanPrice", 0.0)
        _set_sign_emission("Mat_S7_Sign_S04_CleanPink", 0.08)
        _set_sign_emission("Mat_S7_Sign_S05a_CleanShirt", 0.92)
        _set_sign_emission("Mat_S7_Sign_S05b_CleanDiscount", 0.32)
        _set_sign_emission("Mat_S7_Sign_S06_PetGlassText", 0.48)
        _set_sign_emission("Mat_S7_Sign_S07_PetPoster", 0.0)
        _set_sign_emission("Mat_S7_Sign_S08_Kutsuya", 0.0)
        _set_sign_emission("Mat_S7_Sign_S09_Hon", 0.04)
        _set_sign_emission("Mat_S7_Sign_S10_BooksDVD", 0.14)
        _set_sign_emission("Mat_S7_Sign_S11_HonStand", 0.22)
        _set_sign_emission("Mat_S7_Sign_S14_CornerLightbox", 0.24)

        _set_emissive_node("Mat_S8v42_VendingBacklight", (246, 250, 255), 1.55)
        _set_emissive_node("Mat_S8v42_VendingLEDGreen", (96, 236, 146), 1.40)
        _set_emissive_node("Mat_S8v42_VendingLEDAmber", (255, 194, 78), 1.50)
        _set_sign_emission("Mat_S8v42_VendingHeaderGraphic", 0.22)
        _set_sign_emission("Mat_S8v42_East283PlateGold", 0.0)

    elif state == "dusk":
        _set_sign_emission("Mat_S7_Sconce_Opal", 6.0, tint_rgb=(255, 232, 182))
        _set_emissive_node("Mat_S9_Pendant_Opal", (255, 214, 134), 5.0)
        _set_emissive_node("Mat_S9_BillboardSpot_Opal", (255, 244, 218), 5.0)
        _set_emissive_node("Mat_S9_StreetLamp_Lens", (255, 240, 206), 6.0)

        _set_emissive_node("Mat_S7_Pet_CeilingLight", (255, 236, 192), 10.0)
        _set_emissive_node("Mat_S7_Clean_LightTube", (244, 244, 255), 8.5)
        _set_emissive_node("Mat_S7_Hon_CeilingLight", (255, 228, 172), 9.5)
        _set_sign_emission("Mat_S7_Pet_IntWall", 0.45, tint_rgb=(255, 234, 194))
        _set_sign_emission("Mat_S7_Clean_IntWall", 0.35, tint_rgb=(244, 244, 255))
        _set_sign_emission("Mat_S7_Hon_IntWall", 0.45, tint_rgb=(255, 226, 174))

        _set_sign_emission("Mat_S7_Sign_S02_CleanFascia", 2.00)
        _set_sign_emission("Mat_S7_Sign_S03_CleanPrice", 0.35)
        _set_sign_emission("Mat_S7_Sign_S04_CleanPink", 1.10)
        _set_sign_emission("Mat_S7_Sign_S05a_CleanShirt", 1.10)
        _set_sign_emission("Mat_S7_Sign_S05b_CleanDiscount", 0.80)
        _set_sign_emission("Mat_S7_Sign_S06_PetGlassText", 0.65)
        _set_sign_emission("Mat_S7_Sign_S07_PetPoster", 0.25)
        _set_sign_emission("Mat_S7_Sign_S08_Kutsuya", 0.18)
        _set_sign_emission("Mat_S7_Sign_S09_Hon", 0.22)
        _set_sign_emission("Mat_S7_Sign_S10_BooksDVD", 1.80)
        _set_sign_emission("Mat_S7_Sign_S11_HonStand", 2.20)
        _set_sign_emission("Mat_S7_Sign_S14_CornerLightbox", 2.40)

        _set_emissive_node("Mat_S8v42_VendingBacklight", (246, 250, 255), 3.00)
        _set_emissive_node("Mat_S8v42_VendingLEDGreen", (96, 236, 146), 2.40)
        _set_emissive_node("Mat_S8v42_VendingLEDAmber", (255, 194, 78), 2.60)
        _set_sign_emission("Mat_S8v42_VendingHeaderGraphic", 1.50)
        _set_sign_emission("Mat_S8v42_East283PlateGold", 0.15)

    else:
        # Night (BOTH night_on 00319 AND night_off 00320):
        # Precision-calibrated under AgX: bright lightbox faces hit sRGB >= 238 while colored text & glass decals stay crisp!
        _set_sign_emission("Mat_S7_Sconce_Opal", 16.0, tint_rgb=(255, 244, 212))
        _set_emissive_node("Mat_S9_Pendant_Opal", (255, 212, 134), 12.0)
        _set_emissive_node("Mat_S9_BillboardSpot_Opal", (255, 246, 224), 12.0)
        _set_emissive_node("Mat_S9_StreetLamp_Lens", (255, 244, 218), 16.0)

        _set_emissive_node("Mat_S7_Pet_CeilingLight", (255, 240, 206), 24.0)
        _set_emissive_node("Mat_S7_Clean_LightTube", (242, 248, 255), 20.0)
        _set_emissive_node("Mat_S7_Hon_CeilingLight", (255, 234, 184), 20.0)
        # Warm backlit shop interior bounce (replicates luminous 00319/00320 storefronts WITHOUT washing out white glass decals!)
        _set_sign_emission("Mat_S7_Pet_IntWall", 0.36, tint_rgb=(232, 198, 158))
        _set_sign_emission("Mat_S7_Clean_IntWall", 0.72, tint_rgb=(232, 240, 255))
        _set_sign_emission("Mat_S7_Hon_IntWall", 0.85, tint_rgb=(255, 226, 174))

        _set_sign_emission("Mat_S7_Sign_S02_CleanFascia", 3.55, tint_rgb=(238, 246, 255))
        _set_sign_emission("Mat_S7_Sign_S03_CleanPrice", 0.95, tint_rgb=(255, 246, 220))
        _set_sign_emission("Mat_S7_Sign_S04_CleanPink", 2.85, tint_rgb=(255, 236, 244))
        _set_sign_emission("Mat_S7_Sign_S05a_CleanShirt", 1.55)
        _set_sign_emission("Mat_S7_Sign_S05b_CleanDiscount", 1.30)
        _set_sign_emission("Mat_S7_Sign_S06_PetGlassText", 2.40, tint_rgb=(255, 252, 244))
        _set_sign_emission("Mat_S7_Sign_S07_PetPoster", 0.48)
        _set_sign_emission("Mat_S7_Sign_S08_Kutsuya", 0.58, tint_rgb=(255, 240, 220))
        _set_sign_emission("Mat_S7_Sign_S09_Hon", 0.82)
        _set_sign_emission("Mat_S7_Sign_S10_BooksDVD", 3.80, tint_rgb=(255, 228, 230))
        _set_sign_emission("Mat_S7_Sign_S11_HonStand", 5.60, tint_rgb=(255, 242, 222))
        _set_sign_emission("Mat_S7_Sign_S14_CornerLightbox", 4.10, tint_rgb=(255, 244, 222))

        _set_emissive_node("Mat_S8v42_VendingBacklight", (246, 250, 255), 4.60)
        _set_emissive_node("Mat_S8v42_VendingLEDGreen", (96, 236, 146), 4.20)
        _set_emissive_node("Mat_S8v42_VendingLEDAmber", (255, 194, 78), 4.40)
        _set_sign_emission("Mat_S8v42_VendingHeaderGraphic", 3.40)
        _set_sign_emission("Mat_S8v42_East283PlateGold", 0.45, tint_rgb=(255, 236, 154))

    sc["step9_lighting_state"] = state
    bpy.context.view_layer.update()


def build_step9_macro_cameras(col_cams: bpy.types.Collection) -> dict[str, bpy.types.Object]:
    """Create all 8 dedicated 1:1 macro autopsy cameras in `Cameras_Audit`."""
    specs = {
        "M1_283AndSconces":       ((-1.55,  10.80,  4.05), ( 0.05,   4.10,  4.25), 35.0),
        "M2_CleanLightboxShrubs": (( 7.55,  11.60,  1.95), ( 7.65,   4.50,  2.15), 29.0),
        "M3_PetShopRackTactile":  ((-1.15,   9.40,  1.45), ( 0.00,   4.00,  1.25), 31.0),
        "M4_WestShopsNight":      ((-7.65,   4.10,  2.10), (-4.70,  -5.20,  1.85), 25.0),
        "M5_BalconyCornerVines":  ((-7.40,   9.00,  5.10), (-2.80,   4.40,  5.45), 37.0),
        "M6_SWSetbackBillboard":  ((-7.50, -19.20,  5.85), (-0.55, -10.90,  5.70), 27.0),
        "M7_RooftopDusk":         ((-4.80, -13.60, 14.20), ( 4.80,  -4.80,  9.80), 30.0),
        "M8_EastPlateDuctLamp":   ((17.40, -12.60,  4.25), (12.10,  -5.60,  4.50), 24.0),
    }
    cams: dict[str, bpy.types.Object] = {}
    for key, (loc, tgt, lens) in specs.items():
        cam = _make_cam(col_cams, f"Cam_S9_{key}", loc, tgt, lens=lens)
        cam.data.clip_end = 500.0
        cams[key] = cam
    return cams
