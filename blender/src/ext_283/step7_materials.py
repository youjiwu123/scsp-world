"""Step 7 Anime Gouache Architectural Materials & Step 6 High-Res Sign Shaders (`ext_283`).

Design Principles:
  - Clean Japanese anime gouache aesthetic (二次元清爽水粉质感):
    subtle ±2~3% tonal/watercolor variation on stucco, terracotta tiles, and cedar clapboards.
    STRICTLY NO dirty dark realism, NO muddy grime, NO legacy PIL signs.
  - All 14 approved Step 6 sign textures loaded strictly from:
    D:/283_World/blender/textures/ext_283/step6_招牌/02_直接能用/
  - True architectural glass uses Fresnel Transparent+Glossy mix with shadow-ray bypass
    so storefront interiors read crisp and bright with ZERO milky fog.
"""

from __future__ import annotations

from pathlib import Path
import bpy

STEP6_SIGN_DIR = Path(r"D:\283_World\blender\textures\ext_283\step6_招牌\02_直接能用")

STEP6_SIGN_FILES = {
    "S01_283_alpha": STEP6_SIGN_DIR / "283窗贴_官方原版_外立面镜像_透明.png",
    "S02_clean_fascia": STEP6_SIGN_DIR / "S02_洗衣店主灯箱_成品_1B板面适配.png",
    "S03_clean_price": STEP6_SIGN_DIR / "S03_洗衣店价目黄条_成品_Step71无缝宽版.png",
    "S04_clean_pink": STEP6_SIGN_DIR / "S04_洗衣店粉色竖牌_成品.png",
    "S05a_clean_shirt": STEP6_SIGN_DIR / "S05a_洗衣店衬衫海报_成品.png",
    "S05b_clean_discount_alpha": STEP6_SIGN_DIR / "S05b_洗衣店折扣贴纸_成品_透明.png",
    "S06_pet_glass_alpha": STEP6_SIGN_DIR / "S06_宠物店玻璃字_成品_透明.png",
    "S07_pet_poster": STEP6_SIGN_DIR / "S07_小狗小猫海报_成品.png",
    "S08_kutsuya": STEP6_SIGN_DIR / "S08_靴屋_成品_1B板面适配.png",
    "S09_hon": STEP6_SIGN_DIR / "S09_本书店_成品_1B板面适配.png",
    "S10_books_dvd": STEP6_SIGN_DIR / "S10_BOOKS_DVD竖牌_成品_1B板面适配.png",
    "S11_hon_stand": STEP6_SIGN_DIR / "S11_本红色立式灯箱_成品.png",
    "S12_chalkboard": STEP6_SIGN_DIR / "S12_书店小黑板_成品.png",
    "S13_neighbor_shoes": STEP6_SIGN_DIR / "S13_邻楼鞋子招牌_成品.png",
    "S14_corner_lightbox": STEP6_SIGN_DIR / "S14_宠物店立式灯箱_成品.png",
}


def _s2l(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def srgb(r: int, g: int, b: int, a: float = 1.0) -> tuple[float, float, float, float]:
    return (_s2l(r / 255.0), _s2l(g / 255.0), _s2l(b / 255.0), a)


def _new_mat(name: str) -> tuple[bpy.types.Material, bpy.types.NodeTree]:
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    return mat, nt


def _load_img(path: Path) -> bpy.types.Image:
    if not path.exists():
        raise FileNotFoundError(f"Missing required Step 6 sign texture: {path}")
    img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = "sRGB"
    return img


def make_gouache_mat(
    name: str,
    col_a: tuple[int, int, int],
    col_b: tuple[int, int, int],
    rough: float = 0.82,
    metallic: float = 0.0,
    spec_ior: float = 0.22,
    noise_scale: float = 1.8,
    noise_detail: float = 4.0,
    aniso_xyz: tuple[float, float, float] = (1.0, 1.0, 1.0),
    ao_soft: float = 0.06,
    ao_dist: float = 0.35,
    bump_strength: float = 0.015,
    bump_scale: float = 18.0,
    coat: float = 0.0,
) -> bpy.types.Material:
    """Anime gouache shader with subtle ±2~3% organic brushstroke modulation & clean soft AO."""
    mat, nt = _new_mat(name)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec_ior
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.14

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = aniso_xyz
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = noise_detail
    noise.inputs["Roughness"].default_value = 0.55
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])

    # Gentle S-curve ramp around 0.32..0.68 so color stays clean & cohesive
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[0].color = srgb(*col_a)
    ramp.color_ramp.elements[1].position = 0.70
    ramp.color_ramp.elements[1].color = srgb(*col_b)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])

    color_out = ramp.outputs["Color"]

    if ao_soft > 0.0:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = ao_dist
        # Soften AO so crevices never turn muddy black (remap 0..1 -> 0.84..1.0)
        ao_ramp = nt.nodes.new("ShaderNodeMapRange")
        ao_ramp.inputs["To Min"].default_value = max(0.75, 1.0 - ao_soft * 2.2)
        ao_ramp.inputs["To Max"].default_value = 1.0
        nt.links.new(ao.outputs["AO"], ao_ramp.inputs["Value"])

        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.inputs["Factor"].default_value = 1.0
        nt.links.new(color_out, mix_ao.inputs["A"])
        nt.links.new(ao_ramp.outputs["Result"], mix_ao.inputs["B"])
        color_out = mix_ao.outputs["Result"]

    nt.links.new(color_out, bsdf.inputs["Base Color"])

    if bump_strength > 1e-4:
        bnoise = nt.nodes.new("ShaderNodeTexNoise")
        bnoise.inputs["Scale"].default_value = bump_scale
        bnoise.inputs["Detail"].default_value = 5.0
        nt.links.new(mp.outputs["Vector"], bnoise.inputs["Vector"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.004
        nt.links.new(bnoise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_arch_glass(
    name: str,
    trans_rgb: tuple[int, int, int] = (242, 248, 249),
    refl_rgb: tuple[int, int, int] = (212, 232, 244),
    refl_fac: float = 0.28,
    rough: float = 0.025,
) -> bpy.types.Material:
    """Zero-fog architectural glass with shadow-ray bypass for clear interior visibility."""
    mat, nt = _new_mat(name)
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    lp = nt.nodes.new("ShaderNodeLightPath")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs["Color"].default_value = srgb(*trans_rgb)

    gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
    gloss.inputs["Color"].default_value = srgb(*refl_rgb)
    gloss.inputs["Roughness"].default_value = rough

    fres = nt.nodes.new("ShaderNodeFresnel")
    fres.inputs["IOR"].default_value = 1.48

    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = refl_fac
    nt.links.new(fres.outputs["Fac"], mul.inputs[0])

    # Add a subtle base reflection so even straight-on glass catches crisp sky sheen
    add_r = nt.nodes.new("ShaderNodeMath")
    add_r.operation = "ADD"
    add_r.use_clamp = True
    add_r.inputs[1].default_value = refl_fac * 0.35
    nt.links.new(mul.outputs["Value"], add_r.inputs[0])

    mix_glass = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(add_r.outputs["Value"], mix_glass.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_glass.inputs[1])
    nt.links.new(gloss.outputs["BSDF"], mix_glass.inputs[2])

    # Shadow rays pass straight through glass -> crisp daylight inside storefronts!
    mix_shad = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_shad.inputs["Fac"])
    nt.links.new(mix_glass.outputs["Shader"], mix_shad.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix_shad.inputs[2])

    nt.links.new(mix_shad.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_upper_anime_glass(
    name: str,
    base_rgb: tuple[int, int, int] = (176, 206, 222),
    sky_rgb: tuple[int, int, int] = (224, 240, 248),
    rough: float = 0.06,
    frosted: bool = False,
) -> bpy.types.Material:
    """Clean anime sky-tinted reflective glazing for 2F/3F upper windows."""
    mat, nt = _new_mat(name)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    if frosted:
        bsdf.inputs["Base Color"].default_value = srgb(*base_rgb)
        bsdf.inputs["Roughness"].default_value = 0.36
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.45
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.35
            bsdf.inputs["Coat Roughness"].default_value = 0.18
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return mat

    # Vertical sky-to-interior subtle gradient + crisp glossy reflection
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.28
    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    mix_c.inputs["A"].default_value = srgb(*base_rgb)
    mix_c.inputs["B"].default_value = srgb(*sky_rgb)
    nt.links.new(lw.outputs["Facing"], mix_c.inputs["Factor"])
    nt.links.new(mix_c.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = 0.12
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.72
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.70
        bsdf.inputs["Coat Roughness"].default_value = 0.03
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_sign_mat(
    name: str,
    tex_path: Path,
    use_alpha: bool = False,
    rough: float = 0.45,
    emit_strength: float = 0.0,
    coat: float = 0.0,
    sat_boost: float = 1.0,
    val_boost: float = 1.0,
) -> bpy.types.Material:
    """Exact UV image shader for Step 6 signboards & transparent glass decals (ZERO stretching)."""
    mat, nt = _new_mat(name)
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    img = _load_img(tex_path)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "CLIP" if use_alpha else "EXTEND"

    color_out = tex.outputs["Color"]
    if abs(sat_boost - 1.0) > 1e-3 or abs(val_boost - 1.0) > 1e-3:
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Hue"].default_value = 0.5
        hsv.inputs["Saturation"].default_value = sat_boost
        hsv.inputs["Value"].default_value = val_boost
        nt.links.new(color_out, hsv.inputs["Color"])
        color_out = hsv.outputs["Color"]

    if use_alpha:
        # Clean alpha-cut/blend decal using Transparent + Principled mix (zero dark fringe, shadow-ray transparent!)
        lp = nt.nodes.new("ShaderNodeLightPath")
        trans = nt.nodes.new("ShaderNodeBsdfTransparent")
        trans.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)

        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = rough
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.20
        nt.links.new(color_out, bsdf.inputs["Base Color"])
        if emit_strength > 0.0 and "Emission Color" in bsdf.inputs:
            nt.links.new(color_out, bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = emit_strength

        mix_a = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(tex.outputs["Alpha"], mix_a.inputs["Fac"])
        nt.links.new(trans.outputs["BSDF"], mix_a.inputs[1])
        nt.links.new(bsdf.outputs["BSDF"], mix_a.inputs[2])

        # Do not cast ugly flat decal shadows onto interior behind glass
        mix_sh = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
        nt.links.new(mix_a.outputs["Shader"], mix_sh.inputs[1])
        nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[2])

        nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
        return mat

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.25
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.12
    nt.links.new(color_out, bsdf.inputs["Base Color"])
    if emit_strength > 0.0 and "Emission Color" in bsdf.inputs:
        nt.links.new(color_out, bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_emissive_mat(
    name: str,
    rgb: tuple[int, int, int],
    strength: float = 2.0,
) -> bpy.types.Material:
    mat, nt = _new_mat(name)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = srgb(*rgb)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_ivy_mat(
    name: str,
    col_a: tuple[int, int, int],
    col_b: tuple[int, int, int],
) -> bpy.types.Material:
    """Fresh sunlit anime ivy foliage shader with subtle warm translucency."""
    mat, nt = _new_mat(name)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.56
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.30
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.22
        bsdf.inputs["Subsurface Scale"].default_value = 0.015

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 6.5
    noise.inputs["Detail"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = srgb(*col_a)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = srgb(*col_b)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_step7_palette() -> dict[str, bpy.types.Material]:
    """Build complete Step 7 bare-building anime gouache palette + Step 6 sign materials."""
    pal: dict[str, bpy.types.Material] = {}

    # --- Core Architectural Surfaces (subtle ±2~3% fine anime gouache plaster, ZERO blotches/grime!) ---
    pal["stucco_cream"] = make_gouache_mat(
        "Mat_S7_Stucco_Cream", (243, 238, 229), (251, 247, 240),
        rough=0.86, spec_ior=0.14, noise_scale=5.2, ao_soft=0.04, bump_strength=0.010, bump_scale=28.0,
    )
    pal["spandrel_grey"] = make_gouache_mat(
        "Mat_S7_Concrete_Spandrel", (164, 171, 178), (176, 182, 188),
        rough=0.84, spec_ior=0.16, noise_scale=4.5, ao_soft=0.05, bump_strength=0.012, bump_scale=24.0,
    )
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
        "Mat_S7_Roof_FlatDeck", (184, 188, 192), (196, 200, 204),
        rough=0.88, spec_ior=0.14, noise_scale=3.5, ao_soft=0.04, bump_strength=0.010,
    )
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
        "Mat_S7_AC_Dark", (56, 62, 70), (68, 74, 82),
        rough=0.68, metallic=0.10, ao_soft=0.05, bump_strength=0.006,
    )

    # --- 1F Corridor Bluestone Steps & Shadowed Interior ---
    pal["bluestone_step"] = make_gouache_mat(
        "Mat_S7_Bluestone_Step", (112, 122, 134), (128, 138, 150),
        rough=0.72, spec_ior=0.25, noise_scale=4.5, ao_soft=0.06, bump_strength=0.018, bump_scale=32.0,
    )
    pal["corr_dark_wall"] = make_gouache_mat(
        "Mat_S7_Corridor_DarkWall", (102, 110, 122), (116, 124, 136),
        rough=0.88, spec_ior=0.12, noise_scale=3.0, ao_soft=0.06, bump_strength=0.010,
    )
    pal["corr_door_steel"] = make_gouache_mat(
        "Mat_S7_Corridor_Door", (84, 92, 102), (96, 104, 114),
        rough=0.48, metallic=0.35, ao_soft=0.05, bump_strength=0.004,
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
        "Mat_S7_Blade_CoralFrame", (214, 132, 136), (224, 144, 148),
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
    # Step 7.1 P0 #1 fix: crisp cool medium-slate cyan backing behind 283 window so sunny yellow '2 8 3' pops unmistakably!
    pal["back_283_office"] = make_emissive_mat("Mat_S7_Back_283Office", (88, 128, 146), strength=0.30)
    pal["billboard_canvas"] = make_gouache_mat(
        "Mat_S7_South3F_StoryBillboard_Canvas", (214, 230, 244), (232, 242, 250),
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

    # --- ALL Step 6 Approved High-Res Sign Materials (strictly from step6_招牌/02_直接能用/) ---
    pal["sign_S01_283"] = make_sign_mat(
        "Mat_S7_Sign_S01_283", STEP6_SIGN_FILES["S01_283_alpha"], use_alpha=True,
        rough=0.28, emit_strength=1.15, sat_boost=1.65, val_boost=1.22,
    )
    pal["sign_S02_clean"] = make_sign_mat(
        "Mat_S7_Sign_S02_CleanFascia", STEP6_SIGN_FILES["S02_clean_fascia"], use_alpha=False, rough=0.34, emit_strength=0.24, coat=0.15
    )
    pal["sign_S03_price"] = make_sign_mat(
        "Mat_S7_Sign_S03_CleanPrice", STEP6_SIGN_FILES["S03_clean_price"], use_alpha=False, rough=0.52, emit_strength=0.0
    )
    pal["sign_S04_pink"] = make_sign_mat(
        "Mat_S7_Sign_S04_CleanPink", STEP6_SIGN_FILES["S04_clean_pink"], use_alpha=False, rough=0.40, emit_strength=0.08
    )
    pal["sign_S05a_shirt"] = make_sign_mat(
        "Mat_S7_Sign_S05a_CleanShirt", STEP6_SIGN_FILES["S05a_clean_shirt"], use_alpha=False, rough=0.44, emit_strength=0.92
    )
    pal["sign_S05b_discount"] = make_sign_mat(
        "Mat_S7_Sign_S05b_CleanDiscount", STEP6_SIGN_FILES["S05b_clean_discount_alpha"], use_alpha=True, rough=0.38, emit_strength=0.32
    )
    pal["sign_S06_pet_glass"] = make_sign_mat(
        "Mat_S7_Sign_S06_PetGlassText", STEP6_SIGN_FILES["S06_pet_glass_alpha"], use_alpha=True, rough=0.28, emit_strength=0.48
    )
    pal["sign_S07_pet_poster"] = make_sign_mat(
        "Mat_S7_Sign_S07_PetPoster", STEP6_SIGN_FILES["S07_pet_poster"], use_alpha=False, rough=0.48, emit_strength=0.0
    )
    pal["sign_S08_kutsuya"] = make_sign_mat(
        "Mat_S7_Sign_S08_Kutsuya", STEP6_SIGN_FILES["S08_kutsuya"], use_alpha=False, rough=0.52, emit_strength=0.0
    )
    pal["sign_S09_hon"] = make_sign_mat(
        "Mat_S7_Sign_S09_Hon", STEP6_SIGN_FILES["S09_hon"], use_alpha=False, rough=0.46, emit_strength=0.04
    )
    pal["sign_S10_books_dvd"] = make_sign_mat(
        "Mat_S7_Sign_S10_BooksDVD", STEP6_SIGN_FILES["S10_books_dvd"], use_alpha=False, rough=0.38, emit_strength=0.14
    )
    pal["sign_S11_hon_stand"] = make_sign_mat(
        "Mat_S7_Sign_S11_HonStand", STEP6_SIGN_FILES["S11_hon_stand"], use_alpha=False, rough=0.36, emit_strength=0.22
    )
    pal["sign_S12_chalk"] = make_sign_mat(
        "Mat_S7_Sign_S12_Chalkboard", STEP6_SIGN_FILES["S12_chalkboard"], use_alpha=False, rough=0.78, emit_strength=0.0
    )
    pal["sign_S14_lightbox"] = make_sign_mat(
        "Mat_S7_Sign_S14_CornerLightbox", STEP6_SIGN_FILES["S14_corner_lightbox"], use_alpha=False, rough=0.30, emit_strength=0.24, coat=0.15
    )

    return pal
