"""v42 Step 8 Materials: 2K Anime Stone Paver PBR Maps, Cast-Iron Storm Drains, Grounded Street Props,
Refined Anime Vending Machine & Ribbed Crates, Official Foliage, and Isolated Placeholder City Shaders (`ext_283`).

Strictly isolated to Step 8 (`*_v42.py`). NEVER modifies Step 7 / Gate 1 / v41 files.
"""

from __future__ import annotations

from pathlib import Path
import bpy

from .step7_materials import _load_img, _new_mat, make_arch_glass, make_emissive_mat, make_gouache_mat, make_sign_mat, srgb

STEP6_SIGN_DIR = Path(r"D:\283_World\blender\textures\ext_283\step6_招牌\02_直接能用")
STEP8_TEX_DIR = Path(r"D:\283_World\blender\textures\ext_283\step8_v42_city")
OFFICIAL_FOLIAGE_TEX = Path(r"D:\283_World\blender\textures\ext_283\official\bgmodel_0381_alpha.png")
S13_SIGN_TEX = STEP6_SIGN_DIR / "S13_邻楼鞋子招牌_成品.png"
CITY_DAY_ATLAS = STEP8_TEX_DIR / "city_window_atlas_day.png"
CITY_NIGHT_MASK = STEP8_TEX_DIR / "city_window_atlas_night_mask.png"
SEIREI_SIGN_TEX = STEP8_TEX_DIR / "seirei_clinic_sign_official.png"
VENDING_HEADER_TEX = STEP8_TEX_DIR / "vending_header_anime_v42.png"

NORTH_PAVER_ALB = STEP8_TEX_DIR / "sidewalk_north_pavers_albedo.png"
NORTH_PAVER_BMP = STEP8_TEX_DIR / "sidewalk_north_pavers_bump.png"
NORTH_PAVER_RGH = STEP8_TEX_DIR / "sidewalk_north_pavers_rough.png"
ALLEY_PAVER_ALB = STEP8_TEX_DIR / "alley_west_pavers_albedo.png"
ALLEY_PAVER_BMP = STEP8_TEX_DIR / "alley_west_pavers_bump.png"
ALLEY_PAVER_RGH = STEP8_TEX_DIR / "alley_west_pavers_rough.png"


def _make_paver_pbr_mat(
    name: str,
    albedo_path: Path,
    bump_path: Path,
    rough_path: Path,
    tile_meters: float = 3.40,
    bump_strength: float = 0.22,
) -> bpy.types.Material:
    """World-space metric-mapped 2K anime stone paver shader (crisp tile joints + subtle block tone shift)."""
    mat, nt = _new_mat(name)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.24

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    inv_sc = 1.0 / tile_meters
    mp.inputs["Scale"].default_value = (inv_sc, inv_sc, inv_sc)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    tex_alb = nt.nodes.new("ShaderNodeTexImage")
    tex_alb.image = _load_img(albedo_path)
    tex_alb.extension = "REPEAT"
    tex_alb.projection = "BOX"
    tex_alb.projection_blend = 0.08
    nt.links.new(mp.outputs["Vector"], tex_alb.inputs["Vector"])

    # Gentle soft anime AO so curbs, bollards, planters & walls ground naturally
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.35
    ao_mr = nt.nodes.new("ShaderNodeMapRange")
    ao_mr.inputs["To Min"].default_value = 0.86
    ao_mr.inputs["To Max"].default_value = 1.00
    nt.links.new(ao.outputs["AO"], ao_mr.inputs["Value"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 1.0
    nt.links.new(tex_alb.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ao_mr.outputs["Result"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    tex_rgh = nt.nodes.new("ShaderNodeTexImage")
    img_r = _load_img(rough_path)
    img_r.colorspace_settings.name = "Non-Color"
    tex_rgh.image = img_r
    tex_rgh.extension = "REPEAT"
    tex_rgh.projection = "BOX"
    tex_rgh.projection_blend = 0.08
    nt.links.new(mp.outputs["Vector"], tex_rgh.inputs["Vector"])
    nt.links.new(tex_rgh.outputs["Color"], bsdf.inputs["Roughness"])

    tex_bmp = nt.nodes.new("ShaderNodeTexImage")
    img_b = _load_img(bump_path)
    img_b.colorspace_settings.name = "Non-Color"
    tex_bmp.image = img_b
    tex_bmp.extension = "REPEAT"
    tex_bmp.projection = "BOX"
    tex_bmp.projection_blend = 0.08
    nt.links.new(mp.outputs["Vector"], tex_bmp.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.008
    nt.links.new(tex_bmp.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_anime_foliage_card_mat(
    name: str,
    tint_rgb: tuple[int, int, int],
    val_boost: float = 1.0,
    sat_boost: float = 1.05,
    translucency: float = 0.22,
) -> bpy.types.Material:
    """Crisp backlit anime foliage card shader driven by official bgmodel_0381_alpha.png."""
    mat, nt = _new_mat(name)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.72
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.14

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = _load_img(OFFICIAL_FOLIAGE_TEX)
    tex.extension = "CLIP"

    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = sat_boost
    hsv.inputs["Value"].default_value = val_boost
    nt.links.new(tex.outputs["Color"], hsv.inputs["Color"])

    mix_tint = nt.nodes.new("ShaderNodeMix")
    mix_tint.data_type = "RGBA"
    mix_tint.blend_type = "MULTIPLY"
    mix_tint.inputs["Factor"].default_value = 0.36
    mix_tint.inputs["B"].default_value = srgb(*tint_rgb)
    nt.links.new(hsv.outputs["Color"], mix_tint.inputs["A"])
    nt.links.new(mix_tint.outputs["Result"], bsdf.inputs["Base Color"])

    transl = nt.nodes.new("ShaderNodeBsdfTranslucent")
    nt.links.new(mix_tint.outputs["Result"], transl.inputs["Color"])

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.inputs["Fac"].default_value = translucency
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(transl.outputs["BSDF"], mix_sh.inputs[2])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    ramp_a = nt.nodes.new("ShaderNodeMapRange")
    ramp_a.clamp = True
    ramp_a.inputs["From Min"].default_value = 0.32
    ramp_a.inputs["From Max"].default_value = 0.52
    nt.links.new(tex.outputs["Alpha"], ramp_a.inputs["Value"])

    mix_alpha = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(ramp_a.outputs["Result"], mix_alpha.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_alpha.inputs[1])
    nt.links.new(mix_sh.outputs["Shader"], mix_alpha.inputs[2])

    nt.links.new(mix_alpha.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_city_window_facade_mat(
    name: str,
    wall_rgb: tuple[int, int, int],
    day_atlas: Path,
    night_mask: Path,
) -> bpy.types.Material:
    """Placeholder city material kept strictly for isolated Env_Surroundings_Placeholder (default hidden)."""
    mat, nt = _new_mat(name)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.68

    uv = nt.nodes.new("ShaderNodeTexCoord")
    tex_day = nt.nodes.new("ShaderNodeTexImage")
    tex_day.image = _load_img(day_atlas)
    tex_day.extension = "REPEAT"
    nt.links.new(uv.outputs["UV"], tex_day.inputs["Vector"])

    tex_mask = nt.nodes.new("ShaderNodeTexImage")
    img_m = _load_img(night_mask)
    img_m.colorspace_settings.name = "Non-Color"
    tex_mask.image = img_m
    tex_mask.extension = "REPEAT"
    nt.links.new(uv.outputs["UV"], tex_mask.inputs["Vector"])

    rgb2bw = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(tex_day.outputs["Color"], rgb2bw.inputs["Color"])
    wall_fac = nt.nodes.new("ShaderNodeMapRange")
    wall_fac.clamp = True
    wall_fac.inputs["From Min"].default_value = 0.42
    wall_fac.inputs["From Max"].default_value = 0.58
    nt.links.new(rgb2bw.outputs["Val"], wall_fac.inputs["Value"])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.blend_type = "MIX"
    nt.links.new(wall_fac.outputs["Result"], mix_col.inputs["Factor"])
    nt.links.new(tex_day.outputs["Color"], mix_col.inputs["A"])
    mix_col.inputs["B"].default_value = srgb(*wall_rgb)
    nt.links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])

    val_night = nt.nodes.new("ShaderNodeValue")
    val_night.name = "NightWindow_Emission_Strength"
    val_night.outputs[0].default_value = 0.0
    mul_em = nt.nodes.new("ShaderNodeMath")
    mul_em.operation = "MULTIPLY"
    nt.links.new(tex_mask.outputs["Color"], mul_em.inputs[0])
    nt.links.new(val_night.outputs["Value"], mul_em.inputs[1])
    bsdf.inputs["Emission Color"].default_value = srgb(255, 224, 152)
    nt.links.new(mul_em.outputs["Value"], bsdf.inputs["Emission Strength"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_tama_hills_mat(name: str = "Mat_S8v42_TamaHills_Far") -> bpy.types.Material:
    mat, nt = _new_mat(name)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.96
    bsdf.inputs["Base Color"].default_value = srgb(104, 146, 178)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_step8_v42_palette() -> tuple[dict[str, bpy.types.Material], dict[str, str]]:
    """Build complete Step 8 v42 refined streetscape, 2K stone pavers, storm drains, refined vending/crates & isolated placeholder mats."""
    for req in (NORTH_PAVER_ALB, ALLEY_PAVER_ALB, VENDING_HEADER_TEX, OFFICIAL_FOLIAGE_TEX, S13_SIGN_TEX):
        if not req.exists():
            raise FileNotFoundError(f"Missing Step 8 texture: {req} (run step8_gen_textures_v42.py first!)")

    pal: dict[str, bpy.types.Material] = {}

    # --- High-Res 2K Anime Stone Pavers (North Square Slabs & West Running-Bond Alley Tiles) ---
    pal["sidewalk_paver"] = _make_paver_pbr_mat(
        "Mat_S8v42_SidewalkPaver_2K", NORTH_PAVER_ALB, NORTH_PAVER_BMP, NORTH_PAVER_RGH, tile_meters=3.40, bump_strength=0.26,
    )
    pal["alley_tile"] = _make_paver_pbr_mat(
        "Mat_S8v42_WestAlleyTile_2K", ALLEY_PAVER_ALB, ALLEY_PAVER_BMP, ALLEY_PAVER_RGH, tile_meters=3.20, bump_strength=0.28,
    )

    # --- Asphalt Road, Gutter, Granite Curb, Storm Drain Cast-Iron, Tactile, Bollards, Poles & Lamps ---
    pal["asphalt_road"] = make_gouache_mat(
        "Mat_S8v42_AsphaltRoad", (92, 98, 108), (108, 114, 124),
        rough=0.88, spec_ior=0.14, noise_scale=7.5, ao_soft=0.06, bump_strength=0.022, bump_scale=42.0,
    )
    pal["road_marking_white"] = make_gouache_mat(
        "Mat_S8v42_RoadMarkingWhite", (236, 238, 240), (246, 248, 248),
        rough=0.78, spec_ior=0.16, noise_scale=4.0, ao_soft=0.03, bump_strength=0.008,
    )
    pal["gutter_concrete"] = make_gouache_mat(
        "Mat_S8v42_GutterConcrete", (174, 178, 182), (190, 194, 198),
        rough=0.84, spec_ior=0.16, noise_scale=6.0, ao_soft=0.07, bump_strength=0.016,
    )
    pal["drain_cast_iron"] = make_gouache_mat(
        "Mat_S8v42_DrainCastIron", (56, 62, 68), (74, 80, 86),
        rough=0.52, metallic=0.62, spec_ior=0.50, noise_scale=8.0, ao_soft=0.08, bump_strength=0.018,
    )
    pal["drain_sump_dark"] = make_gouache_mat(
        "Mat_S8v42_DrainSumpDark", (24, 28, 32), (34, 38, 44),
        rough=0.92, ao_soft=0.0, bump_strength=0.0,
    )
    pal["curb_granite"] = make_gouache_mat(
        "Mat_S8v42_CurbGranite", (166, 170, 175), (184, 188, 194),
        rough=0.78, spec_ior=0.22, noise_scale=9.0, ao_soft=0.07, bump_strength=0.018,
    )
    pal["tactile_yellow"] = make_gouache_mat(
        "Mat_S8v42_TactileYellow", (234, 192, 54), (244, 206, 72),
        rough=0.64, spec_ior=0.24, noise_scale=5.0, ao_soft=0.05, bump_strength=0.016,
    )
    pal["bollard_stone"] = make_gouache_mat(
        "Mat_S8v42_BollardSandstone", (206, 194, 188), (222, 210, 204),
        rough=0.76, spec_ior=0.20, noise_scale=6.0, ao_soft=0.06, bump_strength=0.014,
    )
    pal["soil_bed"] = make_gouache_mat(
        "Mat_S8v42_PlanterSoil", (76, 62, 50), (94, 78, 64),
        rough=0.95, spec_ior=0.08, noise_scale=12.0, ao_soft=0.08, bump_strength=0.04,
    )
    pal["terracotta_pot"] = make_gouache_mat(
        "Mat_S8v42_TerracottaPot", (184, 110, 72), (206, 128, 88),
        rough=0.74, spec_ior=0.22, noise_scale=5.0, ao_soft=0.06, bump_strength=0.014,
    )
    pal["pole_concrete"] = make_gouache_mat(
        "Mat_S8v42_UtilityPoleConcrete", (164, 168, 172), (180, 184, 188),
        rough=0.86, spec_ior=0.14, noise_scale=6.0, ao_soft=0.05, bump_strength=0.016,
    )
    pal["pole_steel"] = make_gouache_mat(
        "Mat_S8v42_UtilityPoleSteel", (82, 90, 98), (100, 108, 116),
        rough=0.42, metallic=0.52, spec_ior=0.48, noise_scale=4.0, ao_soft=0.04, bump_strength=0.004,
    )
    pal["lamp_pole_grey"] = make_gouache_mat(
        "Mat_S8v42_StreetLampGrey", (112, 120, 128), (128, 136, 144),
        rough=0.38, metallic=0.44, spec_ior=0.50, ao_soft=0.05, bump_strength=0.003,
    )
    pal["insulator_white"] = make_gouache_mat(
        "Mat_S8v42_InsulatorWhite", (236, 240, 244), (246, 248, 250),
        rough=0.24, spec_ior=0.50, ao_soft=0.02, bump_strength=0.0,
    )
    pal["cable_black"] = make_gouache_mat(
        "Mat_S8v42_OverheadCableBlack", (34, 38, 44), (48, 52, 58),
        rough=0.62, spec_ior=0.24, ao_soft=0.0, bump_strength=0.0,
    )
    pal["far_ground_plane"] = make_gouache_mat(
        "Mat_S8v42_FarGround", (196, 198, 202), (208, 210, 214),
        rough=0.92, spec_ior=0.10, noise_scale=0.3, ao_soft=0.0, bump_strength=0.0,
    )

    # --- Anime Street Trees & Broadleaf Shrubs (Official bgmodel_0381_alpha.png) ---
    pal["tree_bark"] = make_gouache_mat(
        "Mat_S8v42_TreeBark", (94, 78, 66), (114, 96, 82),
        rough=0.88, spec_ior=0.12, noise_scale=7.0, aniso_xyz=(1.0, 1.0, 0.25), ao_soft=0.08, bump_strength=0.025,
    )
    pal["foliage_tree_sunlit"] = _make_anime_foliage_card_mat(
        "Mat_S8v42_TreeLeaf_Sunlit", (232, 246, 176), val_boost=1.08, sat_boost=1.10, translucency=0.28,
    )
    pal["foliage_tree_shadow"] = _make_anime_foliage_card_mat(
        "Mat_S8v42_TreeLeaf_Shadow", (166, 212, 184), val_boost=0.84, sat_boost=1.02, translucency=0.14,
    )
    pal["shrub_leaf_top"] = _make_anime_foliage_card_mat(
        "Mat_S8v42_ShrubLeaf_Top", (238, 250, 168), val_boost=1.10, sat_boost=1.12, translucency=0.24,
    )
    pal["shrub_leaf_mid"] = _make_anime_foliage_card_mat(
        "Mat_S8v42_ShrubLeaf_Mid", (174, 218, 166), val_boost=0.88, sat_boost=1.04, translucency=0.14,
    )
    pal["shrub_leaf_bot"] = _make_anime_foliage_card_mat(
        "Mat_S8v42_ShrubLeaf_Bot", (118, 164, 128), val_boost=0.64, sat_boost=0.96, translucency=0.06,
    )

    # --- Pet Shop Outdoor Rack Pastel Palette (matching 00018.jpg!) ---
    pal["pet_rack_bronze"] = make_gouache_mat(
        "Mat_S8v42_PetRackBronze", (68, 56, 52), (82, 68, 64),
        rough=0.44, metallic=0.38, spec_ior=0.44, ao_soft=0.05, bump_strength=0.004,
    )
    pal["pet_dome_berry"] = make_gouache_mat("Mat_S8v42_PetDomeBerry", (174, 108, 130), (196, 126, 148), rough=0.74, ao_soft=0.05, bump_strength=0.010)
    pal["pet_dome_sage"] = make_gouache_mat("Mat_S8v42_PetDomeSage", (114, 168, 140), (136, 188, 158), rough=0.74, ao_soft=0.05, bump_strength=0.010)
    pal["pet_dome_inside"] = make_gouache_mat("Mat_S8v42_PetDomeInside", (46, 42, 48), (60, 56, 62), rough=0.88, ao_soft=0.04, bump_strength=0.0)
    pal["pet_pack_navy"] = make_gouache_mat("Mat_S8v42_PetPackNavy", (78, 108, 152), (96, 128, 172), rough=0.66, ao_soft=0.04, bump_strength=0.0)
    pal["pet_pack_cream"] = make_gouache_mat("Mat_S8v42_PetPackCream", (234, 228, 214), (246, 240, 228), rough=0.62, ao_soft=0.04, bump_strength=0.0)
    pal["pet_pack_peach"] = make_gouache_mat("Mat_S8v42_PetPackPeach", (214, 166, 128), (228, 182, 144), rough=0.68, ao_soft=0.04, bump_strength=0.0)
    pal["pet_pack_grey"] = make_gouache_mat("Mat_S8v42_PetPackGrey", (166, 172, 180), (184, 190, 198), rough=0.76, ao_soft=0.04, bump_strength=0.0)

    # --- Refined South 1F Japanese Drink Vending Machine & Beveled Ribbed Crates ---
    pal["vend_white"] = make_gouache_mat(
        "Mat_S8v42_VendingWhite", (238, 242, 246), (248, 250, 252),
        rough=0.30, metallic=0.08, spec_ior=0.48, ao_soft=0.04, bump_strength=0.002,
    )
    pal["vend_blue"] = make_gouache_mat(
        "Mat_S8v42_VendingBlue", (44, 132, 206), (64, 152, 222),
        rough=0.32, spec_ior=0.45, ao_soft=0.04, bump_strength=0.002,
    )
    pal["vend_red"] = make_gouache_mat(
        "Mat_S8v42_VendingRed", (216, 68, 62), (234, 86, 78),
        rough=0.34, spec_ior=0.44, ao_soft=0.04, bump_strength=0.002,
    )
    pal["vend_dark"] = make_gouache_mat(
        "Mat_S8v42_VendingDarkTrim", (44, 50, 58), (58, 64, 74),
        rough=0.42, metallic=0.34, ao_soft=0.05, bump_strength=0.003,
    )
    pal["vend_chrome"] = make_gouache_mat(
        "Mat_S8v42_VendingChrome", (206, 214, 222), (226, 232, 238),
        rough=0.22, metallic=0.80, spec_ior=0.62, ao_soft=0.02, bump_strength=0.0,
    )
    pal["vend_glass"] = make_arch_glass(
        "Mat_S8v42_VendingGlass", trans_rgb=(244, 250, 254), refl_rgb=(210, 232, 248), refl_fac=0.14, rough=0.015,
    )
    pal["vend_flap_glass"] = make_arch_glass(
        "Mat_S8v42_VendingFlapTint", trans_rgb=(176, 186, 198), refl_rgb=(204, 220, 234), refl_fac=0.24, rough=0.05,
    )
    pal["vend_backlight"] = make_emissive_mat("Mat_S8v42_VendingBacklight", (246, 250, 255), strength=1.55)
    pal["vend_led_green"] = make_emissive_mat("Mat_S8v42_VendingLEDGreen", (96, 236, 146), strength=1.40)
    pal["vend_led_amber"] = make_emissive_mat("Mat_S8v42_VendingLEDAmber", (255, 194, 78), strength=1.50)
    pal["vend_header_graphic"] = make_sign_mat(
        "Mat_S8v42_VendingHeaderGraphic", VENDING_HEADER_TEX, use_alpha=False, rough=0.28, emit_strength=0.22, coat=0.20,
    )
    pal["vend_green"] = make_gouache_mat("Mat_S8v42_CanGreen", (64, 170, 96), (86, 190, 114), rough=0.28, metallic=0.26, ao_soft=0.02, bump_strength=0.0)
    pal["vend_orange"] = make_gouache_mat("Mat_S8v42_CanOrange", (238, 152, 48), (248, 174, 72), rough=0.28, metallic=0.22, ao_soft=0.02, bump_strength=0.0)
    pal["vend_yellow"] = make_gouache_mat("Mat_S8v42_CanYellow", (242, 212, 66), (250, 226, 92), rough=0.28, metallic=0.22, ao_soft=0.02, bump_strength=0.0)
    pal["vend_coffee"] = make_gouache_mat("Mat_S8v42_CanCoffee", (134, 88, 56), (156, 108, 72), rough=0.30, metallic=0.32, ao_soft=0.02, bump_strength=0.0)
    pal["vend_aqua"] = make_gouache_mat("Mat_S8v42_BottleAqua", (118, 196, 232), (144, 214, 244), rough=0.20, metallic=0.08, ao_soft=0.02, bump_strength=0.0)

    pal["crate_blue"] = make_gouache_mat("Mat_S8v42_CrateBlue", (62, 126, 188), (80, 144, 206), rough=0.52, spec_ior=0.32, ao_soft=0.07, bump_strength=0.006)
    pal["crate_yellow"] = make_gouache_mat("Mat_S8v42_CrateYellow", (224, 188, 76), (238, 204, 94), rough=0.54, spec_ior=0.30, ao_soft=0.07, bump_strength=0.006)
    pal["crate_cream"] = make_gouache_mat("Mat_S8v42_CrateCream", (216, 198, 162), (230, 214, 180), rough=0.70, ao_soft=0.06, bump_strength=0.008)
    pal["cardboard"] = make_gouache_mat("Mat_S8v42_Cardboard", (186, 150, 108), (204, 168, 124), rough=0.86, ao_soft=0.07, bump_strength=0.012)
    pal["tape_kraft"] = make_gouache_mat("Mat_S8v42_KraftTape", (158, 124, 82), (174, 140, 96), rough=0.46, spec_ior=0.34, ao_soft=0.03, bump_strength=0.003)

    # --- East Wall Utility Props ---
    pal["duct_grey"] = make_gouache_mat(
        "Mat_S8v42_RefrigerantDuctGrey", (166, 174, 182), (182, 190, 198),
        rough=0.46, metallic=0.26, spec_ior=0.42, ao_soft=0.05, bump_strength=0.005,
    )
    pal["meter_box_grey"] = make_gouache_mat(
        "Mat_S8v42_MeterBoxGrey", (196, 200, 196), (210, 214, 210),
        rough=0.48, metallic=0.18, spec_ior=0.38, ao_soft=0.05, bump_strength=0.004,
    )
    pal["plate_283_bg"] = make_gouache_mat(
        "Mat_S8v42_East283PlateBg", (62, 74, 88), (74, 88, 102),
        rough=0.38, metallic=0.34, spec_ior=0.46, ao_soft=0.04, bump_strength=0.003,
    )
    pal["plate_283_gold"] = make_gouache_mat(
        "Mat_S8v42_East283PlateGold", (236, 212, 118), (248, 226, 140),
        rough=0.28, metallic=0.58, spec_ior=0.55, ao_soft=0.02, bump_strength=0.0,
    )

    # --- Isolated Placeholder Neighbor Materials (stored only in hidden Env_Surroundings_Placeholder!) ---
    pal["sign_S13_sneakers"] = make_sign_mat("Mat_S8v42_Sign_S13_Sneakers", S13_SIGN_TEX, use_alpha=False, rough=0.44, emit_strength=0.06)
    pal["sign_seirei_clinic"] = make_sign_mat("Mat_S8v42_Sign_SeireiClinic", SEIREI_SIGN_TEX, use_alpha=False, rough=0.40, emit_strength=0.22)
    pal["s13_wall_grey"] = make_gouache_mat("Mat_S8v42_S13_WallGrey", (154, 160, 168), (168, 174, 182), rough=0.80)
    pal["s13_penthouse_white"] = make_gouache_mat("Mat_S8v42_S13_PenthouseWhite", (228, 232, 236), (240, 244, 248), rough=0.76)
    pal["s13_window_glass"] = make_gouache_mat("Mat_S8v42_S13_WindowGlass", (92, 134, 144), (124, 164, 174), rough=0.16)
    pal["s13_shop_teal"] = make_gouache_mat("Mat_S8v42_S13_ShopTeal", (124, 184, 180), (144, 202, 198), rough=0.58)
    pal["seirei_crimson"] = make_gouache_mat("Mat_S8v42_Seirei_Crimson", (128, 56, 66), (146, 68, 78), rough=0.78)
    pal["city_roof_grey"] = make_gouache_mat("Mat_S8v42_CityRoofGrey", (162, 168, 174), (178, 184, 190), rough=0.86)
    pal["city_fence_blue"] = make_gouache_mat("Mat_S8v42_CityFenceBlue", (88, 134, 166), (104, 150, 182), rough=0.46)
    pal["car_white"] = make_gouache_mat("Mat_S8v42_CarWhite", (232, 236, 240), (244, 246, 250), rough=0.26)
    pal["car_silver"] = make_gouache_mat("Mat_S8v42_CarSilver", (176, 184, 194), (194, 202, 212), rough=0.24)
    pal["car_mint"] = make_gouache_mat("Mat_S8v42_CarMint", (152, 196, 188), (170, 212, 204), rough=0.28)
    pal["car_glass"] = make_gouache_mat("Mat_S8v42_CarGlass", (62, 82, 96), (80, 102, 118), rough=0.12)
    pal["car_tire"] = make_gouache_mat("Mat_S8v42_CarTire", (38, 40, 44), (50, 52, 56), rough=0.84)
    pal["tama_hills_far"] = _make_tama_hills_mat()

    city_wall_tones = {
        "city_cream": (236, 228, 204),
        "city_mint": (182, 208, 188),
        "city_skyblue": (138, 182, 208),
        "city_beige": (208, 196, 174),
        "city_slate": (146, 152, 160),
        "city_bricktan": (188, 148, 126),
        "city_lavender": (206, 198, 214),
        "city_paleblue": (166, 196, 212),
        "city_white_tower": (234, 238, 242),
        "city_tealshop": (82, 140, 128),
    }
    for key, rgb in city_wall_tones.items():
        pal[key] = _make_city_window_facade_mat(f"Mat_S8v42_{key}", rgb, CITY_DAY_ATLAS, CITY_NIGHT_MASK)
        pal[f"{key}_solid"] = make_gouache_mat(f"Mat_S8v42_{key}_Solid", rgb, rgb, rough=0.84)

    tex_meta = {
        "sidewalk_north_pavers": str(NORTH_PAVER_ALB),
        "alley_west_pavers": str(ALLEY_PAVER_ALB),
        "vending_header_graphic": str(VENDING_HEADER_TEX),
        "official_foliage_atlas": str(OFFICIAL_FOLIAGE_TEX),
    }
    return pal, tex_meta
