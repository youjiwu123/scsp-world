"""v42 Step 7 Anime Gouache Architectural Materials, Rooftop RF Palette & Step 6 High-Res Sign Shaders (`ext_283`).

Isolated strictly from v41 (`step7_materials.py` untouched).
Design Principles:
  - Clean Japanese anime gouache aesthetic (±2~3% subtle brushstroke variation, ZERO dirty dark realism).
  - Terracotta roof calibrated to warm #b8685c (50–52% saturation).
  - S01 283 window backing (`back_283_office`) lifted +12~15% brightness over v41 for crisp clarity + legibility.
  - Complete game-matched L-shaped Rooftop RF materials (apricot-orange square anti-slip tile grid,
    blue-grey waterproof perimeter apron, white dwarf parapet + slate blue-grey coping, cool silver-grey
    slanted-brace safety rail + concrete plinths, pale mint-white 0551 penthouse + vermilion red fire box,
    3 pale-grey chillers on dark concrete plinth, 2 west sage-grey AC outdoor units).
  - ALL 14 approved Step 6 sign textures sourced 100% from:
    D:/283_World/blender/textures/ext_283/step6_招牌/02_直接能用/
    (with solid-color-only border padding in step7_v42_padded/ for v42 S02/S08/S10 boxes -> 0% glyph stretch).
"""

from __future__ import annotations

from pathlib import Path
import bpy

from .step7_materials import (
    _load_img,
    _new_mat,
    make_arch_glass,
    make_emissive_mat,
    make_gouache_mat,
    make_ivy_mat,
    make_sign_mat,
    make_upper_anime_glass,
    srgb,
)

STEP6_SIGN_DIR = Path(r"D:\283_World\blender\textures\ext_283\step6_招牌\02_直接能用")
V42_PADDED_DIR = Path(r"D:\283_World\blender\textures\ext_283\step7_v42_padded")

STEP6_V42_SIGN_FILES = {
    "S01_283_alpha": V42_PADDED_DIR / "S01_283_4K_v42_tape.png",
    "S02_clean_fascia": V42_PADDED_DIR / "S02_v42_padded.png",
    "S03_clean_price": STEP6_SIGN_DIR / "S03_洗衣店价目黄条_成品_Step71无缝宽版.png",
    "S04_clean_pink": STEP6_SIGN_DIR / "S04_洗衣店粉色竖牌_成品.png",
    "S05a_clean_shirt": STEP6_SIGN_DIR / "S05a_洗衣店衬衫海报_成品.png",
    "S05b_clean_discount_alpha": STEP6_SIGN_DIR / "S05b_洗衣店折扣贴纸_成品_透明.png",
    "S06_pet_glass_alpha": STEP6_SIGN_DIR / "S06_宠物店玻璃字_成品_透明.png",
    "S07_pet_poster": STEP6_SIGN_DIR / "S07_小狗小猫海报_成品.png",
    "S08_kutsuya": V42_PADDED_DIR / "S08_v42_padded.png",
    "S09_hon": STEP6_SIGN_DIR / "S09_本书店_成品_1B板面适配.png",
    "S10_books_dvd": V42_PADDED_DIR / "S10_v42_padded.png",
    "S11_hon_stand": STEP6_SIGN_DIR / "S11_本红色立式灯箱_成品.png",
    "S12_chalkboard": STEP6_SIGN_DIR / "S12_书店小黑板_成品.png",
    "S14_corner_lightbox": STEP6_SIGN_DIR / "S14_宠物店立式灯箱_成品.png",
}


def make_rooftop_orange_tile_mat(name: str = "Mat_S7v42_Rooftop_OrangeTile") -> bpy.types.Material:
    """Game-matched anime rooftop orange square anti-slip tiles (mottled apricot-orange + crisp pale grout)."""
    mat, nt = _new_mat(name)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.78
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.18

    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Watercolor mottling across tiles (matches sunlit apricot-peach & warm terracotta in 012109/012124.png)
    noise_m = nt.nodes.new("ShaderNodeTexNoise")
    noise_m.inputs["Scale"].default_value = 1.65
    noise_m.inputs["Detail"].default_value = 4.5
    noise_m.inputs["Roughness"].default_value = 0.58
    nt.links.new(tc.outputs["Object"], noise_m.inputs["Vector"])

    ramp_a = nt.nodes.new("ShaderNodeValToRGB")
    ramp_a.color_ramp.elements[0].position = 0.28
    ramp_a.color_ramp.elements[0].color = srgb(206, 134, 78)
    ramp_a.color_ramp.elements[1].position = 0.74
    ramp_a.color_ramp.elements[1].color = srgb(236, 180, 126)
    nt.links.new(noise_m.outputs["Fac"], ramp_a.inputs["Fac"])

    ramp_b = nt.nodes.new("ShaderNodeValToRGB")
    ramp_b.color_ramp.elements[0].position = 0.25
    ramp_b.color_ramp.elements[0].color = srgb(220, 152, 96)
    ramp_b.color_ramp.elements[1].position = 0.75
    ramp_b.color_ramp.elements[1].color = srgb(245, 200, 152)
    nt.links.new(noise_m.outputs["Fac"], ramp_b.inputs["Fac"])

    # Square 0.45 m anti-slip grid using Brick node with offset=0 & equal brick width/height
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.squash = 1.0
    brick.inputs["Scale"].default_value = 2.22  # ~0.45 m crisp square tiles
    brick.inputs["Brick Width"].default_value = 1.0
    brick.inputs["Row Height"].default_value = 1.0
    brick.inputs["Mortar Size"].default_value = 0.022
    brick.inputs["Mortar Smooth"].default_value = 0.15
    brick.inputs["Bias"].default_value = 0.0
    brick.inputs["Mortar"].default_value = srgb(234, 206, 178)
    nt.links.new(mp.outputs["Vector"], brick.inputs["Vector"])
    nt.links.new(ramp_a.outputs["Color"], brick.inputs["Color1"])
    nt.links.new(ramp_b.outputs["Color"], brick.inputs["Color2"])

    # Soft anime AO so railing plinths & chiller plinth ground cleanly without muddy black
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.35
    ao_ramp = nt.nodes.new("ShaderNodeMapRange")
    ao_ramp.inputs["To Min"].default_value = 0.86
    ao_ramp.inputs["To Max"].default_value = 1.0
    nt.links.new(ao.outputs["AO"], ao_ramp.inputs["Value"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 1.0
    nt.links.new(brick.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ao_ramp.outputs["Result"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    # Crisp subtle tile-joint relief bump
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(brick.outputs["Fac"], inv.inputs[1])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.030
    bump.inputs["Distance"].default_value = 0.005
    nt.links.new(inv.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_step7_v42_palette() -> dict[str, bpy.types.Material]:
    """Build complete v42 Step 7 anime gouache bare-building + rooftop RF + Step 6 sign palette."""
    pal: dict[str, bpy.types.Material] = {}

    # --- Core Architectural Surfaces (±2~3% clean anime gouache) ---
    pal["stucco_cream"] = make_gouache_mat(
        "Mat_S7_Stucco_Cream", (243, 238, 229), (251, 247, 240),
        rough=0.86, spec_ior=0.14, noise_scale=5.2, ao_soft=0.04, bump_strength=0.010, bump_scale=28.0,
    )
    pal["spandrel_grey"] = make_gouache_mat(
        "Mat_S7_Concrete_Spandrel", (164, 171, 178), (176, 182, 188),
        rough=0.84, spec_ior=0.16, noise_scale=4.5, ao_soft=0.05, bump_strength=0.012, bump_scale=24.0,
    )
    pal["dance_mull_dark"] = make_gouache_mat(
        "Mat_S7_DanceCenterCol_DarkGrey", (70, 78, 88), (82, 90, 100),
        rough=0.52, metallic=0.22, spec_ior=0.35, noise_scale=3.5, ao_soft=0.04, bump_strength=0.006,
    )
    # Warm terracotta roof calibrated to #b8685c (sat ~50-52%)
    pal["roof_terracotta"] = make_gouache_mat(
        "Mat_S7_Roof_Terracotta", (142, 62, 50), (164, 76, 62),
        rough=0.86, spec_ior=0.10, noise_scale=3.2, aniso_xyz=(1.4, 0.9, 1.0),
        ao_soft=0.06, bump_strength=0.020, bump_scale=20.0,
    )
    pal["roof_trim_grey"] = make_gouache_mat(
        "Mat_S7_Roof_TrimGrey", (174, 182, 190), (186, 194, 202),
        rough=0.46, metallic=0.16, spec_ior=0.38, noise_scale=3.0, ao_soft=0.03, bump_strength=0.004,
    )
    pal["roof_deck"] = make_gouache_mat(
        "Mat_S7_Roof_FlatDeck", (186, 190, 195), (198, 202, 206),
        rough=0.86, spec_ior=0.14, noise_scale=3.5, ao_soft=0.04, bump_strength=0.010,
    )
    pal["terrace_deck"] = make_gouache_mat(
        "Mat_S7_Terrace_DeckConcrete", (194, 198, 202), (206, 210, 214),
        rough=0.84, spec_ior=0.16, noise_scale=3.8, ao_soft=0.04, bump_strength=0.010,
    )

    # --- L-Shaped Rooftop RF Game-Matched Anime Materials ---
    pal["rooftop_orange_tile"] = make_rooftop_orange_tile_mat()
    pal["rooftop_apron_grey"] = make_gouache_mat(
        "Mat_S7v42_Rooftop_ApronGrey", (152, 170, 184), (168, 186, 198),
        rough=0.82, spec_ior=0.16, noise_scale=2.8, ao_soft=0.05, bump_strength=0.010,
    )
    pal["rooftop_parapet_white"] = make_gouache_mat(
        "Mat_S7v42_Rooftop_ParapetWhite", (234, 238, 232), (244, 246, 240),
        rough=0.84, spec_ior=0.14, noise_scale=4.2, ao_soft=0.04, bump_strength=0.008,
    )
    pal["rooftop_coping_bluegrey"] = make_gouache_mat(
        "Mat_S7v42_Rooftop_CopingBlueGrey", (102, 124, 136), (116, 138, 150),
        rough=0.44, metallic=0.22, spec_ior=0.40, noise_scale=3.0, ao_soft=0.03, bump_strength=0.004,
    )
    pal["rooftop_rail_grey"] = make_gouache_mat(
        "Mat_S7v42_Rooftop_RailGrey", (164, 176, 186), (180, 190, 198),
        rough=0.40, metallic=0.36, spec_ior=0.48, noise_scale=3.0, ao_soft=0.03, bump_strength=0.003,
    )
    pal["rooftop_plinth_concrete"] = make_gouache_mat(
        "Mat_S7v42_Rooftop_PlinthConcrete", (192, 200, 206), (206, 214, 218),
        rough=0.82, spec_ior=0.16, noise_scale=5.0, ao_soft=0.05, bump_strength=0.010,
    )
    pal["rooftop_ph_wall"] = make_gouache_mat(
        "Mat_S7v42_Rooftop_PenthouseWall", (212, 226, 220), (224, 236, 230),
        rough=0.84, spec_ior=0.14, noise_scale=4.0, ao_soft=0.04, bump_strength=0.008,
    )
    pal["rooftop_firebox_red"] = make_gouache_mat(
        "Mat_S7v42_Rooftop_FireBoxRed", (208, 54, 44), (224, 68, 56),
        rough=0.38, metallic=0.10, spec_ior=0.42, noise_scale=3.0, ao_soft=0.04, bump_strength=0.003,
    )
    pal["rooftop_chiller_plinth"] = make_gouache_mat(
        "Mat_S7v42_Rooftop_ChillerPlinth", (112, 120, 128), (126, 134, 142),
        rough=0.84, spec_ior=0.16, noise_scale=4.0, ao_soft=0.05, bump_strength=0.012,
    )
    pal["rooftop_chiller_body"] = make_gouache_mat(
        "Mat_S7v42_Rooftop_ChillerBody", (206, 210, 206), (218, 222, 218),
        rough=0.48, metallic=0.14, spec_ior=0.38, noise_scale=3.2, ao_soft=0.04, bump_strength=0.005,
    )
    pal["rooftop_ac_body"] = make_gouache_mat(
        "Mat_S7v42_Rooftop_ACBody", (184, 196, 194), (198, 208, 206),
        rough=0.50, metallic=0.16, spec_ior=0.36, noise_scale=3.2, ao_soft=0.04, bump_strength=0.005,
    )

    # --- Red-Wood Clapboard, Metals, & Pipes ---
    pal["wood_cedar"] = make_gouache_mat(
        "Mat_S7_Wood_CedarClap", (142, 92, 94), (160, 108, 110),
        rough=0.74, spec_ior=0.22, noise_scale=3.0, aniso_xyz=(0.55, 0.55, 4.5),
        ao_soft=0.06, ao_dist=0.22, bump_strength=0.020, bump_scale=28.0,
    )
    pal["wood_planter"] = make_gouache_mat(
        "Mat_S7_Wood_Planter", (152, 104, 78), (170, 120, 92),
        rough=0.78, noise_scale=3.0, aniso_xyz=(1.0, 0.6, 3.0), ao_soft=0.06, bump_strength=0.02,
    )
    pal["metal_light"] = make_gouache_mat(
        "Mat_S7_Metal_LightGrey", (210, 217, 224), (224, 230, 236),
        rough=0.38, metallic=0.28, spec_ior=0.50, noise_scale=2.5, ao_soft=0.04, bump_strength=0.004,
    )
    pal["chrome_sconce"] = make_gouache_mat(
        "Mat_S7_Chrome_Sconce", (214, 222, 230), (232, 238, 244),
        rough=0.20, metallic=0.82, spec_ior=0.65, noise_scale=3.0, ao_soft=0.02, bump_strength=0.0,
    )
    pal["sconce_opal"] = make_gouache_mat(
        "Mat_S7_Sconce_Opal", (245, 240, 228), (252, 248, 238),
        rough=0.28, spec_ior=0.40, ao_soft=0.0, bump_strength=0.0,
    )
    pal["pipe_grey"] = make_gouache_mat(
        "Mat_S7_Pipe_Grey", (86, 95, 106), (100, 109, 120),
        rough=0.44, metallic=0.14, spec_ior=0.38, noise_scale=2.5, ao_soft=0.05, bump_strength=0.005,
    )
    pal["alum_frame"] = make_gouache_mat(
        "Mat_S7_Alum_Frame", (192, 199, 206), (206, 212, 218),
        rough=0.30, metallic=0.56, spec_ior=0.58, noise_scale=3.5, ao_soft=0.03, bump_strength=0.003,
    )
    pal["alum_sill"] = make_gouache_mat(
        "Mat_S7_Alum_WaterSill", (174, 182, 190), (190, 198, 206),
        rough=0.34, metallic=0.52, spec_ior=0.55, noise_scale=3.0, ao_soft=0.04, bump_strength=0.003,
    )
    pal["dark_bronze"] = make_gouache_mat(
        "Mat_S7_DarkBronze_Frame", (70, 54, 46), (82, 64, 54),
        rough=0.40, metallic=0.32, spec_ior=0.45, noise_scale=3.0, ao_soft=0.04, bump_strength=0.004,
    )
    pal["ac_grille_dark"] = make_gouache_mat(
        "Mat_S7_AC_Dark", (52, 58, 66), (66, 72, 80),
        rough=0.68, metallic=0.10, ao_soft=0.05, bump_strength=0.006,
    )

    # --- 1F Corridor Bluestone Steps & Shadowed Interior ---
    pal["bluestone_step"] = make_gouache_mat(
        "Mat_S7_Bluestone_Step", (112, 122, 134), (128, 138, 150),
        rough=0.72, spec_ior=0.25, noise_scale=4.5, ao_soft=0.06, bump_strength=0.018, bump_scale=32.0,
    )
    pal["corr_dark_wall"] = make_gouache_mat(
        "Mat_S7_Corridor_DarkWall", (104, 112, 124), (118, 126, 138),
        rough=0.88, spec_ior=0.12, noise_scale=3.0, ao_soft=0.06, bump_strength=0.010,
    )
    pal["corr_door_steel"] = make_gouache_mat(
        "Mat_S7_Corridor_Door", (84, 94, 104), (96, 106, 116),
        rough=0.46, metallic=0.34, ao_soft=0.05, bump_strength=0.004,
    )

    # --- Storefront Specific Paints & Canopies ---
    pal["pet_canopy"] = make_gouache_mat(
        "Mat_S7_Pet_CanopyHeader", (176, 182, 188), (192, 198, 204),
        rough=0.44, metallic=0.22, ao_soft=0.04, bump_strength=0.005,
    )
    pal["clean_pink_frame"] = make_gouache_mat(
        "Mat_S7_Clean_PinkFrame", (184, 122, 138), (198, 136, 152),
        rough=0.58, spec_ior=0.24, noise_scale=2.2, ao_soft=0.05, bump_strength=0.006,
    )
    pal["clean_housing_white"] = make_gouache_mat(
        "Mat_S7_Clean_FasciaWhite", (234, 232, 226), (244, 242, 236),
        rough=0.42, spec_ior=0.30, ao_soft=0.04, bump_strength=0.004,
    )
    pal["clean_yellow_bar"] = make_gouache_mat(
        "Mat_S7_Clean_YellowBar", (238, 202, 62), (246, 212, 74),
        rough=0.52, spec_ior=0.22, noise_scale=2.5, ao_soft=0.03, bump_strength=0.004,
    )
    pal["kutsu_awning"] = make_gouache_mat(
        "Mat_S7_Kutsuya_AwningOchre", (192, 158, 72), (210, 176, 86),
        rough=0.84, spec_ior=0.14, noise_scale=3.2, aniso_xyz=(1.0, 4.0, 1.0),
        ao_soft=0.06, bump_strength=0.016, bump_scale=36.0,
    )
    pal["kutsu_wood_trim"] = make_gouache_mat(
        "Mat_S7_Kutsuya_WoodTrim", (162, 126, 78), (178, 142, 92),
        rough=0.72, aniso_xyz=(1.0, 0.5, 3.0), ao_soft=0.06, bump_strength=0.015,
    )
    pal["hon_awning_blue"] = make_gouache_mat(
        "Mat_S7_Hon_AwningBlue", (26, 102, 138), (36, 118, 156),
        rough=0.80, spec_ior=0.16, noise_scale=3.0, aniso_xyz=(1.0, 3.5, 1.0),
        ao_soft=0.06, bump_strength=0.014, bump_scale=34.0,
    )
    pal["hon_sign_green"] = make_gouache_mat(
        "Mat_S7_Hon_SignGreen", (24, 92, 58), (32, 104, 68),
        rough=0.50, ao_soft=0.04, bump_strength=0.004,
    )
    pal["blade_coral"] = make_gouache_mat(
        "Mat_S7_Blade_CoralFrame", (161, 77, 75), (174, 88, 86),
        rough=0.45, ao_soft=0.04, bump_strength=0.004,
    )
    pal["chalk_wood"] = make_gouache_mat(
        "Mat_S7_Chalk_WoodFrame", (118, 86, 62), (134, 100, 74),
        rough=0.76, ao_soft=0.05, bump_strength=0.012,
    )
    pal["stand_steel"] = make_gouache_mat(
        "Mat_S7_Stand_DarkSteel", (62, 66, 74), (76, 80, 88),
        rough=0.42, metallic=0.48, ao_soft=0.04, bump_strength=0.004,
    )

    # --- Glazing (Zero-Fog Architectural Glass + Upper Anime Sky Glass) ---
    pal["glass_store_clear"] = make_arch_glass(
        "Mat_S7_Glass_StoreClear", trans_rgb=(246, 250, 250), refl_rgb=(220, 238, 248), refl_fac=0.20, rough=0.018
    )
    pal["glass_clean_bluegrey"] = make_arch_glass(
        "Mat_S7_Glass_CleanBlueGrey", trans_rgb=(192, 208, 224), refl_rgb=(190, 212, 232), refl_fac=0.26, rough=0.028
    )
    pal["glass_upper_283"] = make_arch_glass(
        "Mat_S7_Glass_283Clear", trans_rgb=(248, 252, 252), refl_rgb=(208, 232, 246), refl_fac=0.07, rough=0.020
    )
    pal["glass_upper_sky"] = make_upper_anime_glass(
        "Mat_S7_Glass_UpperSky", base_rgb=(172, 206, 224), sky_rgb=(224, 242, 252), rough=0.05, frosted=False
    )
    pal["glass_frosted"] = make_upper_anime_glass(
        "Mat_S7_Glass_Frosted", base_rgb=(210, 220, 228), sky_rgb=(228, 236, 242), rough=0.34, frosted=True
    )

    # --- Interior Window Backings & Shallow-Depth Shop Interiors ---
    # v42 Step 7: Lifted +12~15% brightness over v41 (88,128,146 @0.30 -> 102,148,168 @0.35) for airy daylight clarity + high S01 legibility!
    pal["back_283_office"] = make_emissive_mat("Mat_S7_Back_283Office", (102, 148, 168), strength=0.35)
    pal["billboard_canvas"] = make_gouache_mat(
        "Mat_S7_South3F_StoryBillboard_Canvas", (216, 232, 246), (234, 244, 252),
        rough=0.62, spec_ior=0.18, noise_scale=1.5, ao_soft=0.02, bump_strength=0.0,
    )
    pal["back_blinds_warm"] = make_gouache_mat(
        "Mat_S7_Back_BlindsWarm", (196, 204, 210), (214, 220, 224),
        rough=0.85, spec_ior=0.10, noise_scale=12.0, aniso_xyz=(0.2, 0.2, 8.0), ao_soft=0.04, bump_strength=0.02,
    )
    pal["back_curtain_cream"] = make_gouache_mat(
        "Mat_S7_Back_CurtainCream", (214, 210, 198), (228, 224, 214),
        rough=0.92, spec_ior=0.06, noise_scale=4.0, aniso_xyz=(5.0, 5.0, 0.3), ao_soft=0.04, bump_strength=0.015,
    )
    pal["pet_int_wall"] = make_gouache_mat(
        "Mat_S7_Pet_IntWall", (228, 218, 192), (240, 232, 208),
        rough=0.88, spec_ior=0.10, noise_scale=2.0, ao_soft=0.04, bump_strength=0.005,
    )
    pal["pet_int_floor"] = make_gouache_mat(
        "Mat_S7_Pet_IntFloor", (208, 198, 178), (222, 212, 194),
        rough=0.72, spec_ior=0.18, noise_scale=3.0, ao_soft=0.04, bump_strength=0.008,
    )
    pal["pet_light_disk"] = make_emissive_mat("Mat_S7_Pet_CeilingLight", (255, 240, 208), strength=5.0)
    pal["clean_int_wall"] = make_gouache_mat(
        "Mat_S7_Clean_IntWall", (184, 200, 216), (202, 216, 230),
        rough=0.88, spec_ior=0.10, ao_soft=0.04, bump_strength=0.004,
    )
    pal["clean_light_tube"] = make_emissive_mat("Mat_S7_Clean_LightTube", (232, 244, 255), strength=3.6)
    pal["hon_int_wall"] = make_gouache_mat(
        "Mat_S7_Hon_IntWall", (228, 218, 196), (240, 232, 212),
        rough=0.88, ao_soft=0.05, bump_strength=0.005,
    )
    pal["hon_shelf_wood"] = make_gouache_mat(
        "Mat_S7_Hon_ShelfWood", (174, 134, 88), (192, 152, 104),
        rough=0.72, ao_soft=0.05, bump_strength=0.010,
    )
    pal["hon_light_warm"] = make_emissive_mat("Mat_S7_Hon_CeilingLight", (255, 236, 196), strength=3.2)

    # Pastel Anime Goods/Books/Shoes Colors for Shallow-Depth Shop Interiors
    pal["prop_pink"] = make_gouache_mat("Mat_S7_Prop_Pink", (218, 146, 166), (232, 164, 182), rough=0.76, ao_soft=0.04, bump_strength=0.0)
    pal["prop_mint"] = make_gouache_mat("Mat_S7_Prop_Mint", (136, 192, 174), (154, 208, 192), rough=0.76, ao_soft=0.04, bump_strength=0.0)
    pal["prop_blue"] = make_gouache_mat("Mat_S7_Prop_Blue", (112, 158, 204), (132, 176, 218), rough=0.72, ao_soft=0.04, bump_strength=0.0)
    pal["prop_yellow"] = make_gouache_mat("Mat_S7_Prop_Yellow", (234, 204, 114), (244, 218, 134), rough=0.72, ao_soft=0.04, bump_strength=0.0)
    pal["prop_cream"] = make_gouache_mat("Mat_S7_Prop_Cream", (236, 230, 218), (246, 242, 234), rough=0.74, ao_soft=0.04, bump_strength=0.0)
    pal["prop_red"] = make_gouache_mat("Mat_S7_Prop_Red", (206, 98, 96), (220, 114, 112), rough=0.72, ao_soft=0.04, bump_strength=0.0)
    pal["prop_leather"] = make_gouache_mat("Mat_S7_Prop_Leather", (116, 78, 56), (136, 94, 68), rough=0.52, ao_soft=0.04, bump_strength=0.0)

    # --- 2F NW Trailing Ivy Vines (ONLY building-attached vines, ZERO street trees/shrubs!) ---
    pal["ivy_stem"] = make_gouache_mat(
        "Mat_S7_Ivy_Stem", (78, 94, 58), (94, 110, 70),
        rough=0.78, ao_soft=0.05, bump_strength=0.01,
    )
    pal["ivy_leaf_sun"] = make_ivy_mat("Mat_S7_Ivy_LeafSun", (102, 148, 76), (134, 176, 94))
    pal["ivy_leaf_deep"] = make_ivy_mat("Mat_S7_Ivy_LeafDeep", (56, 98, 58), (82, 126, 74))
    pal["planter_soil"] = make_gouache_mat(
        "Mat_S7_Planter_Soil", (88, 72, 60), (104, 86, 72),
        rough=0.94, noise_scale=8.0, ao_soft=0.06, bump_strength=0.04,
    )

    # --- Clean Neutral Bare-Building Ground Base (NO street props / NO trees!) ---
    pal["ground_clean"] = make_gouache_mat(
        "Mat_S7_Ground_CleanBase", (208, 206, 202), (218, 216, 212),
        rough=0.90, spec_ior=0.10, noise_scale=0.6, ao_soft=0.04, bump_strength=0.006,
    )

    # --- ALL 14 Step 6 Approved High-Res Sign Materials (0% stretch!) ---
    pal["sign_S01_283"] = make_sign_mat(
        "Mat_S7_Sign_S01_283", STEP6_V42_SIGN_FILES["S01_283_alpha"], use_alpha=True,
        rough=0.34, emit_strength=0.68, sat_boost=1.06, val_boost=1.02,
    )
    pal["sign_S02_clean"] = make_sign_mat(
        "Mat_S7_Sign_S02_CleanFascia", STEP6_V42_SIGN_FILES["S02_clean_fascia"], use_alpha=False, rough=0.34, emit_strength=0.24, coat=0.15
    )
    pal["sign_S03_price"] = make_sign_mat(
        "Mat_S7_Sign_S03_CleanPrice", STEP6_V42_SIGN_FILES["S03_clean_price"], use_alpha=False, rough=0.52, emit_strength=0.0
    )
    pal["sign_S04_pink"] = make_sign_mat(
        "Mat_S7_Sign_S04_CleanPink", STEP6_V42_SIGN_FILES["S04_clean_pink"], use_alpha=False, rough=0.40, emit_strength=0.08
    )
    pal["sign_S05a_shirt"] = make_sign_mat(
        "Mat_S7_Sign_S05a_CleanShirt", STEP6_V42_SIGN_FILES["S05a_clean_shirt"], use_alpha=False, rough=0.44, emit_strength=0.92
    )
    pal["sign_S05b_discount"] = make_sign_mat(
        "Mat_S7_Sign_S05b_CleanDiscount", STEP6_V42_SIGN_FILES["S05b_clean_discount_alpha"], use_alpha=True, rough=0.38, emit_strength=0.32
    )
    pal["sign_S06_pet_glass"] = make_sign_mat(
        "Mat_S7_Sign_S06_PetGlassText", STEP6_V42_SIGN_FILES["S06_pet_glass_alpha"], use_alpha=True, rough=0.28, emit_strength=0.48
    )
    pal["sign_S07_pet_poster"] = make_sign_mat(
        "Mat_S7_Sign_S07_PetPoster", STEP6_V42_SIGN_FILES["S07_pet_poster"], use_alpha=False, rough=0.48, emit_strength=0.0
    )
    pal["sign_S08_kutsuya"] = make_sign_mat(
        "Mat_S7_Sign_S08_Kutsuya", STEP6_V42_SIGN_FILES["S08_kutsuya"], use_alpha=False, rough=0.52, emit_strength=0.0
    )
    pal["sign_S09_hon"] = make_sign_mat(
        "Mat_S7_Sign_S09_Hon", STEP6_V42_SIGN_FILES["S09_hon"], use_alpha=False, rough=0.46, emit_strength=0.04
    )
    pal["sign_S10_books_dvd"] = make_sign_mat(
        "Mat_S7_Sign_S10_BooksDVD", STEP6_V42_SIGN_FILES["S10_books_dvd"], use_alpha=False, rough=0.38, emit_strength=0.14
    )
    pal["sign_S11_hon_stand"] = make_sign_mat(
        "Mat_S7_Sign_S11_HonStand", STEP6_V42_SIGN_FILES["S11_hon_stand"], use_alpha=False, rough=0.36, emit_strength=0.22
    )
    pal["sign_S12_chalk"] = make_sign_mat(
        "Mat_S7_Sign_S12_Chalkboard", STEP6_V42_SIGN_FILES["S12_chalkboard"], use_alpha=False, rough=0.78, emit_strength=0.0
    )
    pal["sign_S14_lightbox"] = make_sign_mat(
        "Mat_S7_Sign_S14_CornerLightbox", STEP6_V42_SIGN_FILES["S14_corner_lightbox"], use_alpha=False, rough=0.30, emit_strength=0.24, coat=0.15
    )

    return pal
