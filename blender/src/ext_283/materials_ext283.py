"""Materials palette & 4-state time-of-day controller (Day 00018 / Dusk 00351 / Night-ON 00319 / Night-OFF 00320).

Strictly implements qa_ext283.md §2–§4 & EXTERIOR_283_CORNER_SPEC.md:
- Architectural Glass (`Mix Shader(Fac = Fresnel(IOR=1.45)*0.35)` blending `Transparent(0.96,0.98,0.97)` &
  `Glossy(Roughness=0.015)` with shadow-ray bypass -> ZERO milky diffuse fog!).
- 4 x 3400K Warm-White Pet Shop Ceiling Disk Lights illuminating warm cream interior (`sRGB = (224,206,168)`).
- Deep coffee-brown lightbox frame (`sRGB = (68, 48, 40)`, `Roughness = 0.42`) & milky luminous panel (`Emission = 1.4` daytime).
- Desaturated matte Cleaning Shop promo strip (`Roughness = 0.65`, daytime `Emission = 0.0`) & warm-gray 4.5cm aluminum frame.
- Dual-layer sunlit yellow-green (`sRGB = (145, 176, 78)`) & deep emerald translucent SSS foliage materials.
- NO opaque material name contains 'glass'. Only real transparent glass materials use 'Glass' in their name.
- Official `T_office_Window.png` bound directly to `Mat_Ext_Win283_OrigamiTape` (zero PIL font imitation).
"""

from __future__ import annotations

import math
from pathlib import Path
import bpy
from mathutils import Vector

from .coords import C, TEX_CUSTOM_DIR, TEX_DIR, TEX_OFFICIAL_DIR


def _srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def srgb(r: int, g: int, b: int, a: float = 1.0) -> tuple[float, float, float, float]:
    """Convert exact 0..255 sRGB spec values to Blender scene-linear RGBA."""
    return (_srgb_to_linear(r / 255.0), _srgb_to_linear(g / 255.0), _srgb_to_linear(b / 255.0), a)


def _load_image(path: Path, colorspace: str = "sRGB") -> bpy.types.Image:
    key = path.name
    img = bpy.data.images.get(key)
    if img is None or Path(bpy.path.abspath(img.filepath)) != path:
        img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


def _make_principled_mat(
    name: str,
    base_rgba: tuple[float, float, float, float] = (0.8, 0.8, 0.8, 1.0),
    rough: float = 0.72,
    metallic: float = 0.0,
    coat: float = 0.0,
    tex_path: Path | None = None,
    use_alpha: bool = False,
    emit_rgba: tuple[float, float, float] | None = None,
    emit_strength: float = 0.0,
    emit_from_tex: bool = False,
    tint_rgb: tuple[float, float, float] | None = None,
    bump_path: Path | None = None,
    bump_strength: float = 0.14,
    bump_dist: float = 0.008,
    spec_ior: float | None = None,
    ao_patina: float = 0.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.name = "Principled BSDF"
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if spec_ior is not None and "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec_ior
    if "Coat Weight" in bsdf.inputs and coat > 0.0:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.10

    color_out = None
    if tex_path is not None and tex_path.exists():
        tex_node = nt.nodes.new("ShaderNodeTexImage")
        tex_node.name = "TexImage"
        tex_node.image = _load_image(tex_path)
        color_out = tex_node.outputs["Color"]

        if tint_rgb is not None:
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 1.0
            mix.inputs["B"].default_value = (tint_rgb[0], tint_rgb[1], tint_rgb[2], 1.0)
            nt.links.new(color_out, mix.inputs["A"])
            color_out = mix.outputs["Result"]

        if use_alpha:
            nt.links.new(tex_node.outputs["Alpha"], bsdf.inputs["Alpha"])
            if hasattr(mat, "blend_method"):
                mat.blend_method = "BLEND"

    # R5 #43: Subtle architectural AO crevice weathering patina (multiply AO into albedo)
    if ao_patina > 0.0:
        ao_node = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao_node.samples = 8
        ao_node.inputs["Distance"].default_value = 0.45
        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.inputs["Factor"].default_value = ao_patina
        if color_out is not None:
            nt.links.new(color_out, mix_ao.inputs["A"])
        else:
            mix_ao.inputs["A"].default_value = base_rgba
        nt.links.new(ao_node.outputs["AO"], mix_ao.inputs["B"])
        nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
    elif color_out is not None:
        nt.links.new(color_out, bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = base_rgba

    if bump_path is not None and bump_path.exists():
        btex = nt.nodes.new("ShaderNodeTexImage")
        btex.name = "BumpImage"
        btex.image = _load_image(bump_path, colorspace="Non-Color")
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = bump_dist
        nt.links.new(btex.outputs["Color"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if emit_from_tex and color_out is not None:
        nt.links.new(color_out, bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    elif emit_rgba is not None:
        bsdf.inputs["Emission Color"].default_value = (emit_rgba[0], emit_rgba[1], emit_rgba[2], 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_strength

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_pet_night_veil_mat(name: str) -> bpy.types.Material:
    """P0-08: Night-only frosted lavender-warm closed-shop diffuser veil behind Pet Shop North glass."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (0.94, 0.90, 0.96, 1.0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.name = "Principled BSDF"
    bsdf.inputs["Base Color"].default_value = srgb(168, 152, 178)
    bsdf.inputs["Roughness"].default_value = 0.85
    bsdf.inputs["Emission Color"].default_value = (0.82, 0.72, 0.86, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.06
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = 0.62  # smooth translucent twilight mist softening interior shelf grid!
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    return mat


def _make_garment_cover_mat(name: str) -> bpy.types.Material:
    """Semi-translucent frosted plastic dry-cleaning garment sleeve (P0-02, shadow-ray friendly)."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (0.94, 0.96, 0.98, 1.0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.94, 0.95, 0.97, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.24
    bsdf.inputs["Specular IOR Level"].default_value = 0.60
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = 0.36
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    return mat


def _make_win283_gradient_back_mat(name: str) -> bpy.types.Material:
    """R4: 2F 283 interior luminous backdrop with UV radial gradient ramp + Dusk-only top-30% horizontal ceiling-shadow split!"""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.name = "Principled BSDF"
    bsdf.inputs["Base Color"].default_value = srgb(220, 228, 236)
    bsdf.inputs["Roughness"].default_value = 0.90

    tc = nt.nodes.new("ShaderNodeTexCoord")
    # Center UV at (0.50, 0.42) with horizontal elongation (0.78, 1.45) to match 283 window aspect!
    v_sub = nt.nodes.new("ShaderNodeVectorMath")
    v_sub.operation = "SUBTRACT"
    v_sub.inputs[1].default_value = (0.50, 0.42, 0.0)
    nt.links.new(tc.outputs["UV"], v_sub.inputs[0])

    v_mul = nt.nodes.new("ShaderNodeVectorMath")
    v_mul.operation = "MULTIPLY"
    v_mul.inputs[1].default_value = (1.30, 1.95, 0.0)
    nt.links.new(v_sub.outputs["Vector"], v_mul.inputs[0])

    v_len = nt.nodes.new("ShaderNodeVectorMath")
    v_len.operation = "LENGTH"
    nt.links.new(v_mul.outputs["Vector"], v_len.inputs[0])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.name = "BackGradRamp"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.92, 0.96, 1.0, 1.0)
    e_mid = ramp.color_ramp.elements.new(0.50)
    e_mid.color = (0.88, 0.93, 0.98, 1.0)
    ramp.color_ramp.elements[-1].position = 0.95
    ramp.color_ramp.elements[-1].color = (0.82, 0.89, 0.96, 1.0)
    nt.links.new(v_len.outputs["Value"], ramp.inputs["Fac"])

    # R4 Axis 3.1.2: Dusk-only top-30% indoor ceiling shadow split (UV.y >= 0.65 darkened cleanly in 00351!)
    sep_uv = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep_uv.inputs["Vector"])
    mr_top = nt.nodes.new("ShaderNodeMapRange")
    mr_top.clamp = True
    mr_top.inputs["From Min"].default_value = 0.62
    mr_top.inputs["From Max"].default_value = 0.67
    mr_top.inputs["To Min"].default_value = 0.0
    mr_top.inputs["To Max"].default_value = 1.0
    nt.links.new(sep_uv.outputs["Y"], mr_top.inputs["Value"])

    dusk_mix = nt.nodes.new("ShaderNodeMath")
    dusk_mix.name = "DuskSplitMix"
    dusk_mix.operation = "MULTIPLY"
    dusk_mix.inputs[1].default_value = 0.0  # 1.0 in dusk, 0.0 elsewhere
    nt.links.new(mr_top.outputs["Result"], dusk_mix.inputs[0])

    mix_sh = nt.nodes.new("ShaderNodeMix")
    mix_sh.data_type = "RGBA"
    mix_sh.blend_type = "MULTIPLY"
    nt.links.new(dusk_mix.outputs["Value"], mix_sh.inputs["Factor"])
    nt.links.new(ramp.outputs["Color"], mix_sh.inputs["A"])
    mix_sh.inputs["B"].default_value = (0.42, 0.40, 0.48, 1.0)  # R5 #31: cool shaded upper ceiling shadow contrasting sunlit lower glass!

    nt.links.new(mix_sh.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(mix_sh.outputs["Result"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.72
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_petshop_sky_glass_mat(name: str) -> bpy.types.Material:
    """R4 Axis 3.3.2: Crystal-clear Pet Shop Architectural Glass with subtle diagonal daytime outdoor sky/tree
    reflection veil (0.0 at night!) preserving Redline 7 clarity (R-B >= 18) & serif decal contrast (ΔL* >= 22)!"""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_base = nt.nodes.new("ShaderNodeMixShader")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    fresnel = nt.nodes.new("ShaderNodeFresnel")
    lp = nt.nodes.new("ShaderNodeLightPath")
    math_mul = nt.nodes.new("ShaderNodeMath")
    math_shad = nt.nodes.new("ShaderNodeMix")
    math_shad.data_type = "FLOAT"

    transp.inputs["Color"].default_value = (0.96, 0.98, 0.97, 1.0)
    glossy.inputs["Color"].default_value = (0.96, 0.98, 1.0, 1.0)
    glossy.inputs["Roughness"].default_value = 0.015
    fresnel.inputs["IOR"].default_value = 1.45

    math_mul.operation = "MULTIPLY"
    math_mul.inputs[1].default_value = 0.35
    nt.links.new(fresnel.outputs["Fac"], math_mul.inputs[0])

    nt.links.new(lp.outputs["Is Shadow Ray"], math_shad.inputs["Factor"])
    nt.links.new(math_mul.outputs["Value"], math_shad.inputs["A"])
    math_shad.inputs["B"].default_value = 0.0

    nt.links.new(math_shad.outputs["Result"], mix_base.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_base.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_base.inputs[2])

    # Subtle diagonal sky-and-tree-shadow reflection sheen across upper glass panes
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, math.radians(32.0), 0.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = 0.55
    wave.inputs["Distortion"].default_value = 2.4
    wave.inputs["Detail"].default_value = 2.5
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])

    sky_ramp = nt.nodes.new("ShaderNodeValToRGB")
    sky_ramp.name = "PetSkyReflRamp"
    sky_ramp.color_ramp.elements[0].position = 0.20
    sky_ramp.color_ramp.elements[0].color = srgb(138, 174, 156)  # subtle foliage-tinted shadow reflection
    sky_ramp.color_ramp.elements[1].position = 0.78
    sky_ramp.color_ramp.elements[1].color = srgb(206, 226, 240)  # soft sky-blue highlight streak
    nt.links.new(wave.outputs["Fac"], sky_ramp.inputs["Fac"])

    sky_em = nt.nodes.new("ShaderNodeEmission")
    sky_em.inputs["Strength"].default_value = 0.72
    nt.links.new(sky_ramp.outputs["Color"], sky_em.inputs["Color"])

    sky_fac = nt.nodes.new("ShaderNodeMath")
    sky_fac.name = "SkyReflScale"
    sky_fac.operation = "MULTIPLY"
    sky_fac.inputs[1].default_value = 0.08  # subtle daylight reflection preserving R-B >= 18!
    nt.links.new(fresnel.outputs["Fac"], sky_fac.inputs[0])

    sky_shad = nt.nodes.new("ShaderNodeMix")
    sky_shad.data_type = "FLOAT"
    nt.links.new(lp.outputs["Is Shadow Ray"], sky_shad.inputs["Factor"])
    nt.links.new(sky_fac.outputs["Value"], sky_shad.inputs["A"])
    sky_shad.inputs["B"].default_value = 0.0

    mix_sky = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(sky_shad.outputs["Result"], mix_sky.inputs["Fac"])
    nt.links.new(mix_base.outputs["Shader"], mix_sky.inputs[1])
    nt.links.new(sky_em.outputs["Emission"], mix_sky.inputs[2])
    nt.links.new(mix_sky.outputs["Shader"], out.inputs["Surface"])

    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    return mat


def _make_win283_sky_glass_mat(name: str) -> bpy.types.Material:
    """Round 3 Module 6: Dedicated Architectural Glass for `Win283_Glass_*` with controllable diagonal 35°
    daytime blue-sky & sunlit cloud Fresnel reflection sheen (set to 0.0 at night!)."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_base = nt.nodes.new("ShaderNodeMixShader")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    fresnel = nt.nodes.new("ShaderNodeFresnel")
    lp = nt.nodes.new("ShaderNodeLightPath")
    math_mul = nt.nodes.new("ShaderNodeMath")
    math_shad = nt.nodes.new("ShaderNodeMix")
    math_shad.data_type = "FLOAT"

    transp.inputs["Color"].default_value = (0.94, 0.97, 0.99, 1.0)
    glossy.inputs["Color"].default_value = (0.92, 0.97, 1.0, 1.0)
    glossy.inputs["Roughness"].default_value = 0.018
    fresnel.inputs["IOR"].default_value = 1.48

    math_mul.operation = "MULTIPLY"
    math_mul.inputs[1].default_value = 0.36
    nt.links.new(fresnel.outputs["Fac"], math_mul.inputs[0])

    nt.links.new(lp.outputs["Is Shadow Ray"], math_shad.inputs["Factor"])
    nt.links.new(math_mul.outputs["Value"], math_shad.inputs["A"])
    math_shad.inputs["B"].default_value = 0.0

    nt.links.new(math_shad.outputs["Result"], mix_base.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_base.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_base.inputs[2])

    # Diagonal 35° blue-sky & sunlit cloud veil (rotated object coords -> clean 35° diagonal sky reflection streaks!)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, math.radians(35.0), 0.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = 0.62
    wave.inputs["Distortion"].default_value = 1.6
    wave.inputs["Detail"].default_value = 2.0
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])

    sky_ramp = nt.nodes.new("ShaderNodeValToRGB")
    sky_ramp.name = "SkyCloudRamp"
    sky_ramp.color_ramp.elements[0].position = 0.18
    sky_ramp.color_ramp.elements[0].color = srgb(138, 194, 240)  # clear daytime anime sky blue
    sky_ramp.color_ramp.elements[1].position = 0.76
    sky_ramp.color_ramp.elements[1].color = srgb(242, 248, 255)  # soft sunlit cloud streak
    nt.links.new(wave.outputs["Fac"], sky_ramp.inputs["Fac"])

    sky_em = nt.nodes.new("ShaderNodeEmission")
    sky_em.inputs["Strength"].default_value = 1.05
    nt.links.new(sky_ramp.outputs["Color"], sky_em.inputs["Color"])

    # Multiply Fresnel by controllable daytime SkyReflScale (0.28 in day, 0.0 in night_on/night_off!)
    sky_fac = nt.nodes.new("ShaderNodeMath")
    sky_fac.name = "SkyReflScale"
    sky_fac.operation = "MULTIPLY"
    sky_fac.inputs[1].default_value = 0.28
    nt.links.new(fresnel.outputs["Fac"], sky_fac.inputs[0])

    # Bypass sky reflection on shadow rays
    sky_shad = nt.nodes.new("ShaderNodeMix")
    sky_shad.data_type = "FLOAT"
    nt.links.new(lp.outputs["Is Shadow Ray"], sky_shad.inputs["Factor"])
    nt.links.new(sky_fac.outputs["Value"], sky_shad.inputs["A"])
    sky_shad.inputs["B"].default_value = 0.0

    mix_sky = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(sky_shad.outputs["Result"], mix_sky.inputs["Fac"])
    nt.links.new(mix_base.outputs["Shader"], mix_sky.inputs[1])
    nt.links.new(sky_em.outputs["Emission"], mix_sky.inputs[2])
    nt.links.new(mix_sky.outputs["Shader"], out.inputs["Surface"])

    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    return mat


def _make_arch_glass_mat(
    name: str,
    transp_rgb: tuple[float, float, float] = (0.96, 0.98, 0.97),
    glossy_rgb: tuple[float, float, float] = (1.0, 1.0, 1.0),
    fresnel_scale: float = 0.35,
    rough: float = 0.015,
) -> bpy.types.Material:
    """Exact qa_ext283.md §3.B Crystal-Clear Architectural Glass:
    `Mix Shader(Fac = Fresnel(IOR=1.45) * 0.35)` blending `Transparent BSDF` & `Glossy BSDF(Roughness=0.015)`,
    with `Is Shadow Ray` bypassing cleanly to pure `Transparent BSDF` -> ZERO white diffuse fog!
    """
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    fresnel = nt.nodes.new("ShaderNodeFresnel")
    lp = nt.nodes.new("ShaderNodeLightPath")
    math_mul = nt.nodes.new("ShaderNodeMath")
    math_shad = nt.nodes.new("ShaderNodeMix")
    math_shad.data_type = "FLOAT"

    transp.inputs["Color"].default_value = (transp_rgb[0], transp_rgb[1], transp_rgb[2], 1.0)
    glossy.inputs["Color"].default_value = (glossy_rgb[0], glossy_rgb[1], glossy_rgb[2], 1.0)
    glossy.inputs["Roughness"].default_value = rough
    fresnel.inputs["IOR"].default_value = 1.45

    math_mul.operation = "MULTIPLY"
    math_mul.inputs[1].default_value = fresnel_scale
    nt.links.new(fresnel.outputs["Fac"], math_mul.inputs[0])

    # Shadow rays pass cleanly through glass (factor = 0 -> pure Transparent)
    nt.links.new(lp.outputs["Is Shadow Ray"], math_shad.inputs["Factor"])
    nt.links.new(math_mul.outputs["Value"], math_shad.inputs["A"])
    math_shad.inputs["B"].default_value = 0.0

    nt.links.new(math_shad.outputs["Result"], mix_sh.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    return mat


def _make_translucent_leaf_mat(
    name: str,
    base_rgba: tuple[float, float, float, float],
    translucency: float = 0.34,
    rough: float = 0.56,
) -> bpy.types.Material:
    """Dual-sided translucent leaf shader for genuine 3D broadleaf shrubs & 5-lobed 3D ivy leaves."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.name = "Principled BSDF"
    bsdf.inputs["Base Color"].default_value = base_rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Specular IOR Level"].default_value = 0.24

    transl = nt.nodes.new("ShaderNodeBsdfTranslucent")
    transl.name = "Translucent BSDF"
    transl.inputs["Color"].default_value = (
        min(1.0, base_rgba[0] * 1.25),
        min(1.0, base_rgba[1] * 1.25),
        min(1.0, base_rgba[2] * 0.90),
        1.0,
    )

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.inputs["Fac"].default_value = translucency
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(transl.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_foliage_alpha_mat(
    name: str,
    tex_path: Path,
    tint_rgb: tuple[float, float, float] = (1.0, 1.0, 1.0),
    translucency: float = 0.32,
) -> bpy.types.Material:
    """Official SCSP alpha-clipped hand-painted anime foliage shader with sunlit backlit translucency."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = _load_image(tex_path)
    tex.extension = "CLIP"

    mix_tint = nt.nodes.new("ShaderNodeMix")
    mix_tint.name = "TintMix"
    mix_tint.data_type = "RGBA"
    mix_tint.blend_type = "MULTIPLY"
    mix_tint.inputs["Factor"].default_value = 1.0
    mix_tint.inputs["B"].default_value = (tint_rgb[0], tint_rgb[1], tint_rgb[2], 1.0)
    nt.links.new(tex.outputs["Color"], mix_tint.inputs["A"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.name = "Principled BSDF"
    bsdf.inputs["Roughness"].default_value = 0.64
    bsdf.inputs["Specular IOR Level"].default_value = 0.18
    nt.links.new(mix_tint.outputs["Result"], bsdf.inputs["Base Color"])
    # Controllable night sky-scatter emission floor (strictly 0.0 in day/dusk; eliminates pitch-black night ink blobs!)
    nt.links.new(mix_tint.outputs["Result"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.0

    transl = nt.nodes.new("ShaderNodeBsdfTranslucent")
    nt.links.new(mix_tint.outputs["Result"], transl.inputs["Color"])

    mix_leaf = nt.nodes.new("ShaderNodeMixShader")
    mix_leaf.name = "TranslMix"
    mix_leaf.inputs["Fac"].default_value = translucency
    nt.links.new(bsdf.outputs["BSDF"], mix_leaf.inputs[1])
    nt.links.new(transl.outputs["BSDF"], mix_leaf.inputs[2])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    alpha_clip = nt.nodes.new("ShaderNodeMath")
    alpha_clip.operation = "GREATER_THAN"
    alpha_clip.inputs[1].default_value = 0.35
    nt.links.new(tex.outputs["Alpha"], alpha_clip.inputs[0])

    mix_alpha = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha_clip.outputs["Value"], mix_alpha.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_alpha.inputs[1])
    nt.links.new(mix_leaf.outputs["Shader"], mix_alpha.inputs[2])
    nt.links.new(mix_alpha.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_material_palette() -> dict[str, bpy.types.Material]:
    """Build complete P2.2 material library calibrated to qa_ext283.md sRGB specs."""
    pal: dict[str, bpy.types.Material] = {}

    # Architectural surfaces (R5 #43 subtle AO crevice weathering patina)
    pal["stucco_cream"] = _make_principled_mat("Mat_Ext_StuccoCream", rough=0.78, tex_path=TEX_DIR / "T_Ext283_StuccoCream_1K.png", ao_patina=0.14)
    pal["stucco_gray"] = _make_principled_mat("Mat_Ext_StuccoGray", rough=0.76, tex_path=TEX_DIR / "T_Ext283_StuccoGray_1K.png", ao_patina=0.14)
    pal["corner_col_dark"] = _make_principled_mat("Mat_Ext_CornerColDark", base_rgba=srgb(84, 94, 106), rough=0.68)
    pal["neighbor_warm_beige"] = _make_principled_mat("Mat_Ext_NeighborWarmBeige", base_rgba=srgb(184, 175, 164), rough=0.76)
    pal["win2f_west_reveal"] = _make_principled_mat("Mat_Ext_Win2F_WestReveal", base_rgba=srgb(206, 200, 190), rough=0.70)
    pal["concrete_dark"] = _make_principled_mat("Mat_Ext_ConcreteDark", base_rgba=srgb(122, 128, 136), rough=0.80)
    pal["clapboard_plum"] = _make_principled_mat("Mat_Ext_ClapboardPlum", rough=0.58, coat=0.08, tex_path=TEX_DIR / "T_Ext283_ClapboardPlum_1K.png")

    # Mansard roof & cornice exact §2.A & §2.C specs + Round 3 pure antique dark bronze-brown hopper (#6E5849, NO stripes!)
    pal["roof_terracotta"] = _make_principled_mat("Mat_Ext_RoofTerracotta", rough=0.58, coat=0.06, tex_path=TEX_DIR / "T_Ext283_RoofTerracotta_1K.png")
    pal["roof_cap_white"] = _make_principled_mat("Mat_Ext_RoofCapWhite", base_rgba=srgb(242, 246, 248), rough=0.28, metallic=0.25)
    pal["roof_fascia_blue"] = _make_principled_mat("Mat_Ext_RoofFasciaBlue", base_rgba=srgb(102, 118, 126), rough=0.52, metallic=0.14)
    pal["rain_hopper_ochre"] = _make_principled_mat("Mat_Ext_RainHopperOchre", base_rgba=srgb(110, 88, 73), rough=0.45, metallic=0.25)

    # Metal & frame finishes (Round 3: high-gloss silver-chrome wall sconces, dark lamp cup, entry stainless/rabbet frame, coral trim!)
    pal["chrome_lamp"] = _make_principled_mat("Mat_Ext_ChromeLamp", base_rgba=srgb(220, 226, 232), rough=0.18, metallic=0.92)
    pal["lamp_cup_black"] = _make_principled_mat("Mat_Ext_LampCupBlack", base_rgba=srgb(26, 30, 36), rough=0.78)
    pal["entry_lamp_flange"] = _make_principled_mat("Mat_Ext_EntryLampFlange", base_rgba=srgb(154, 162, 168), rough=0.30, metallic=0.65)
    pal["entry_porch_acrylic"] = _make_principled_mat(
        "Mat_Ext_EntryPorchAcrylic",
        base_rgba=srgb(248, 244, 236),
        rough=0.22,
        emit_rgba=(1.0, 0.92, 0.78),
        emit_strength=0.25,
    )
    pal["entry_door_frame"] = _make_principled_mat("Mat_Ext_EntryDoorFrame", base_rgba=srgb(59, 49, 46), rough=0.38, metallic=0.38)
    pal["entry_stainless"] = _make_principled_mat("Mat_Ext_EntryStainless", base_rgba=srgb(184, 192, 198), rough=0.26, metallic=0.82)
    pal["intercom_led"] = _make_principled_mat(
        "Mat_Ext_IntercomLED",
        base_rgba=srgb(142, 238, 198),
        rough=0.25,
        emit_rgba=(0.45, 0.95, 0.72),
        emit_strength=1.20,
    )
    pal["clean_coral_trim"] = _make_principled_mat("Mat_Ext_CleanCoralTrim", base_rgba=srgb(198, 120, 136), rough=0.52)
    pal["pet_welcome_step"] = _make_principled_mat("Mat_Ext_PetWelcomeStep", base_rgba=srgb(201, 174, 150), rough=0.72)
    pal["terracotta_pot"] = _make_principled_mat("Mat_Ext_TerracottaPot", base_rgba=srgb(184, 102, 74), rough=0.76)
    pal["flower_pink"] = _make_principled_mat("Mat_Ext_FlowerPink", base_rgba=srgb(232, 111, 136), rough=0.46)
    pal["flower_yellow"] = _make_principled_mat("Mat_Ext_FlowerYellow", base_rgba=srgb(244, 212, 86), rough=0.46)
    pal["alu_sash"] = _make_principled_mat("Mat_Ext_AluSash", base_rgba=srgb(192, 198, 206), rough=0.34, metallic=0.32)
    pal["alu_silver_bright"] = _make_principled_mat("Mat_Ext_AluSilverBright", base_rgba=srgb(216, 222, 228), rough=0.26, metallic=0.55)
    pal["alu_warm_gray"] = _make_principled_mat("Mat_Ext_AluWarmGray", base_rgba=srgb(159, 164, 166), rough=0.38, metallic=0.28)
    pal["clean_alu_frame"] = _make_principled_mat("Mat_Ext_CleanAluFrame", base_rgba=srgb(155, 158, 159), rough=0.36, metallic=0.40)
    pal["alu_dark"] = _make_principled_mat("Mat_Ext_AluDark", base_rgba=srgb(74, 82, 92), rough=0.42, metallic=0.32)
    pal["clap_cap_dark"] = _make_principled_mat("Mat_Ext_ClapCapDark", base_rgba=srgb(61, 53, 56), rough=0.46, metallic=0.32)
    pal["cornice_light"] = _make_principled_mat("Mat_Ext_CorniceLight", base_rgba=srgb(200, 208, 214), rough=0.52, metallic=0.14)
    pal["cornice_shadow"] = _make_principled_mat("Mat_Ext_CorniceShadow", base_rgba=srgb(110, 118, 128), rough=0.62, metallic=0.10)
    pal["terrace3f_dark"] = _make_principled_mat("Mat_Ext_3FTerraceDark", base_rgba=srgb(38, 46, 58), rough=0.55)
    pal["terrace3f_wall"] = _make_principled_mat("Mat_Ext_Terrace3FWall", base_rgba=srgb(219, 216, 206), rough=0.76)
    pal["win3f_blind_shade"] = _make_principled_mat("Mat_Ext_Win3F_BlindShade", base_rgba=srgb(112, 126, 144), rough=0.72)
    pal["win2f_left_dark"] = _make_principled_mat(
        "Mat_Ext_Win2F_LeftDark",
        base_rgba=srgb(52, 58, 70),
        rough=0.80,
        emit_rgba=(0.40, 0.45, 0.56),
        emit_strength=0.0,
    )
    # R5 #47: Pale pleated cream interior curtains for 2F left meeting & kitchen windows (replaces black-hole fill!)
    pal["win2f_left_curtain"] = _make_principled_mat(
        "Mat_Ext_Win2F_LeftCurtain",
        base_rgba=srgb(218, 214, 200),
        rough=0.84,
        emit_rgba=(0.92, 0.90, 0.84),
        emit_strength=0.14,
    )
    pal["win2f_west_frame"] = _make_principled_mat("Mat_Ext_Win2F_WestFrame", base_rgba=srgb(200, 208, 216), rough=0.45, metallic=0.20)
    pal["win2f_west_pendant"] = _make_principled_mat(
        "Mat_Ext_Win2F_WestPendant",
        base_rgba=srgb(206, 212, 224),
        rough=0.32,
        emit_rgba=(1.0, 0.66, 0.28),
        emit_strength=0.0,
    )
    pal["kutsuya_spot_bulb"] = _make_principled_mat(
        "Mat_Ext_KutsuyaSpotBulb",
        base_rgba=srgb(248, 250, 255),
        rough=0.18,
        emit_rgba=(0.96, 0.98, 1.0),
        emit_strength=0.0,
    )
    pal["clean_spot_bulb"] = _make_principled_mat(
        "Mat_Ext_CleanSpotBulb",
        base_rgba=srgb(236, 252, 255),
        rough=0.18,
        emit_rgba=(0.82, 0.98, 1.0),
        emit_strength=0.0,
    )
    pal["hon_red_frame"] = _make_principled_mat("Mat_Ext_HonRedFrame", base_rgba=srgb(168, 50, 46), rough=0.42, metallic=0.22)
    pal["downspout_dark"] = _make_principled_mat("Mat_Ext_DownspoutDark", base_rgba=srgb(74, 77, 82), rough=0.42, metallic=0.45)
    pal["pet_side_alu"] = _make_principled_mat("Mat_Ext_PetSideAlu", base_rgba=srgb(191, 200, 204), rough=0.32, metallic=0.75)
    pal["pet_side_sill"] = _make_principled_mat("Mat_Ext_PetSideSill", base_rgba=srgb(198, 190, 181), rough=0.72)
    pal["kutsuya_frame_dark"] = _make_principled_mat("Mat_Ext_KutsuyaFrameDark", base_rgba=srgb(82, 59, 56), rough=0.48, metallic=0.24)
    # R5 #25: Ultra-slim champagne-bronze trim for open panoramic Kutsuya shoe display window (ZERO prison bars!)
    pal["kutsuya_champagne_trim"] = _make_principled_mat("Mat_Ext_KutsuyaChampagneTrim", base_rgba=srgb(182, 166, 138), rough=0.34, metallic=0.58)
    # R5 #14: Matte silver-gray steel overhead utility cables (#68707C, thin 7.6mm cables)
    pal["overhead_wire_steel"] = _make_principled_mat("Mat_Ext_OverheadWireSteel", base_rgba=srgb(104, 112, 124), rough=0.45, metallic=0.55)
    pal["metal_white"] = _make_principled_mat("Mat_Ext_MetalWhite", base_rgba=srgb(235, 238, 242), rough=0.36, metallic=0.15)
    pal["metal_silver"] = _make_principled_mat("Mat_Ext_MetalSilver", base_rgba=srgb(204, 210, 218), rough=0.28, metallic=0.55)
    pal["wood_door"] = _make_principled_mat("Mat_Ext_WoodDoor", base_rgba=srgb(138, 92, 66), rough=0.52, coat=0.12)
    pal["pet_canopy_blue"] = _make_principled_mat("Mat_Ext_PetCanopyBlue", base_rgba=srgb(164, 172, 184), rough=0.42, metallic=0.24)
    pal["book_awning_blue"] = _make_principled_mat("Mat_Ext_BookAwningBlue", base_rgba=srgb(44, 108, 142), rough=0.74)
    pal["kutsuya_awning"] = _make_principled_mat("Mat_Ext_KutsuyaAwning", rough=0.78, tex_path=TEX_DIR / "T_Ext283_KutsuyaAwning_1K.png")
    pal["utility_teal"] = _make_principled_mat("Mat_Ext_UtilityTeal", base_rgba=srgb(46, 107, 104), rough=0.42, coat=0.14)

    # Standing Lightbox deep coffee-brown housing (preserves Redline 8 brown chroma!)
    pal["lightbox_coffee_brown"] = _make_principled_mat(
        "Mat_Ext_LightboxCoffeeBrown",
        base_rgba=srgb(126, 56, 30),
        rough=0.46,
        metallic=0.0,
    )

    # 5F Sneakers Teal Curtain-Wall Tower (#63A6A8 glass + silver mullions) & -28° Rotated Upper Office Tower (#E4EAEF / #8A9FB0)!
    pal["sneakers_facade"] = _make_principled_mat("Mat_Ext_SneakersFacade", base_rgba=srgb(118, 134, 142), rough=0.56, metallic=0.15)
    pal["sneakers_spandrel"] = _make_principled_mat("Mat_Ext_SneakersSpandrel", base_rgba=srgb(132, 148, 158), rough=0.42, metallic=0.22)
    pal["sneakers_pent_band"] = _make_principled_mat("Mat_Ext_SneakersPentBand", base_rgba=srgb(154, 174, 190), rough=0.40, metallic=0.12)
    pal["sneakers_silver_band"] = _make_principled_mat("Mat_Ext_SneakersSilverBand", base_rgba=srgb(208, 218, 226), rough=0.32, metallic=0.26)
    pal["office28_sunlit"] = _make_principled_mat(
        "Mat_Ext_Office28Sunlit",
        base_rgba=srgb(246, 249, 252),
        rough=0.42,
        emit_rgba=(0.94, 0.97, 1.00),
        emit_strength=0.38,
    )
    pal["office28_shaded"] = _make_principled_mat("Mat_Ext_Office28Shaded", base_rgba=srgb(120, 148, 168), rough=0.54)
    # R5 #13: Pale mint-cyan #7CF2F8 slim vertical lightbox (strictly unlit in day/dusk, crisp glow at night)
    pal["alley_cyan_lightbox"] = _make_principled_mat(
        "Mat_Ext_AlleyCyanLightbox",
        base_rgba=srgb(124, 242, 248),
        rough=0.26,
        emit_rgba=(0.48, 0.95, 0.98),
        emit_strength=0.0,
    )
    # Curtain-wall glass panes (assigned ONLY to *_Glass objects!)
    pal["sneakers_teal_glass"] = _make_principled_mat("Mat_Ext_Glass_SneakersTeal", base_rgba=srgb(112, 186, 190), rough=0.05, metallic=0.22, coat=0.95)
    pal["sneakers_pent_glass"] = _make_principled_mat(
        "Mat_Ext_Glass_SneakersPent",
        base_rgba=srgb(162, 206, 232),
        rough=0.06,
        metallic=0.18,
        coat=0.92,
        emit_rgba=(0.62, 0.80, 0.94),
        emit_strength=0.12,
    )
    pal["neighbor_cream"] = _make_principled_mat("Mat_Ext_NeighborCream", base_rgba=srgb(198, 204, 212), rough=0.72)
    pal["far_alley_warm_shop"] = _make_principled_mat(
        "Mat_Ext_FarAlley_WarmShop",
        base_rgba=srgb(224, 188, 138),
        rough=0.80,
        emit_rgba=(1.0, 0.78, 0.48),
        emit_strength=0.35,
    )
    pal["far_alley_sign_warm"] = _make_principled_mat(
        "Mat_Ext_FarAlley_SignWarm",
        base_rgba=srgb(206, 152, 118),
        rough=0.45,
        emit_rgba=(1.0, 0.74, 0.48),
        emit_strength=0.10,
    )

    # Street, Sidewalk, Honed Sandstone Bollards, Planters, & Natural Furrowed Tree Barks (R5 #43 & #49 anti-glare!)
    pal["sidewalk"] = _make_principled_mat(
        "Mat_Ext_Sidewalk",
        rough=0.72,
        spec_ior=0.28,
        ao_patina=0.14,
        tex_path=TEX_DIR / "T_Ext283_SidewalkPaver_1K.png",
        bump_path=TEX_DIR / "T_Ext283_SidewalkPaverBump_1K.png",
        bump_strength=0.20,
        bump_dist=0.008,
    )
    pal["asphalt"] = _make_principled_mat("Mat_Ext_Asphalt", rough=0.88, tex_path=TEX_DIR / "T_Ext283_Asphalt_1K.png")
    pal["tactile_yellow"] = _make_principled_mat("Mat_Ext_TactileYellow", rough=0.70, tex_path=TEX_DIR / "T_Ext283_TactileYellow_1K.png")
    pal["crosswalk_white"] = _make_principled_mat("Mat_Ext_CrosswalkWhite", base_rgba=srgb(213, 216, 220), rough=0.82)
    pal["curb_granite"] = _make_principled_mat("Mat_Ext_CurbGranite", base_rgba=srgb(176, 178, 182), rough=0.74, spec_ior=0.26, ao_patina=0.14)
    pal["bollard_sandstone"] = _make_principled_mat(
        "Mat_Ext_BollardSandstone",
        rough=0.68,
        spec_ior=0.25,
        ao_patina=0.12,
        tex_path=TEX_DIR / "T_Ext283_SandstoneBollard_1K.png",
        bump_path=TEX_DIR / "T_Ext283_SandstoneBollardBump_1K.png",
        bump_strength=0.24,
        bump_dist=0.006,
    )
    pal["brick_planter"] = _make_principled_mat("Mat_Ext_BrickPlanter", rough=0.80, tex_path=TEX_DIR / "T_Ext283_BrickPlanter_1K.png")
    pal["soil_dark"] = _make_principled_mat("Mat_Ext_SoilDark", base_rgba=srgb(52, 40, 34), rough=0.95)
    pal["tree_bark"] = _make_principled_mat(
        "Mat_Ext_TreeBark",
        rough=0.90,
        tex_path=TEX_DIR / "T_Ext283_TreeBark_1K.png",
        bump_path=TEX_DIR / "T_Ext283_TreeBarkBump_1K.png",
        bump_strength=0.22,
        bump_dist=0.012,
    )
    pal["plane_bark"] = _make_principled_mat(
        "Mat_Ext_PlaneBark",
        rough=0.84,
        tex_path=TEX_DIR / "T_Ext283_PlaneBark_1K.png",
        bump_path=TEX_DIR / "T_Ext283_PlaneBarkBump_1K.png",
        bump_strength=0.24,
        bump_dist=0.012,
    )

    # Foliage: Airy Backlit Dual-Layer Trees (#40) + 3-Layer Broadleaf Shrubs + Pet Shop Plants + Vibrant 3D Ivy!
    pal["foliage_tree_sunlit"] = _make_foliage_alpha_mat(
        "Mat_Ext_FoliageTreeSunlit", TEX_OFFICIAL_DIR / "bgmodel_0381_alpha.png", tint_rgb=(1.28, 1.36, 0.72), translucency=0.54
    )
    pal["foliage_tree_shadow"] = _make_foliage_alpha_mat(
        "Mat_Ext_FoliageTreeShadow", TEX_OFFICIAL_DIR / "bgmodel_0381_alpha.png", tint_rgb=(0.86, 1.04, 0.76), translucency=0.42
    )
    pal["foliage_tree"] = pal["foliage_tree_shadow"]

    pal["shrub_leaf_top"] = _make_translucent_leaf_mat("Mat_Ext_ShrubLeafTop", srgb(158, 185, 62), translucency=0.42, rough=0.52)
    pal["shrub_leaf_mid"] = _make_translucent_leaf_mat("Mat_Ext_ShrubLeafMid", srgb(76, 128, 50), translucency=0.26, rough=0.58)
    pal["shrub_leaf_bot"] = _make_translucent_leaf_mat("Mat_Ext_ShrubLeafBot", srgb(34, 58, 28), translucency=0.10, rough=0.68)

    pal["pet_plant_fresh"] = _make_translucent_leaf_mat("Mat_Ext_PetPlantFresh", srgb(109, 179, 73), translucency=0.38, rough=0.42)
    pal["pet_barrel_leaf"] = _make_translucent_leaf_mat("Mat_Ext_PetBarrelLeaf", srgb(138, 201, 78), translucency=0.44, rough=0.44)

    pal["ivy_leaf_sun"] = _make_translucent_leaf_mat("Mat_Ext_IvyLeafSun", srgb(132, 189, 76), translucency=0.40, rough=0.44)
    pal["ivy_leaf_dark"] = _make_translucent_leaf_mat("Mat_Ext_IvyLeafDark", srgb(46, 89, 63), translucency=0.18, rough=0.54)

    # Dedicated Crystal-Clear Architectural Glass Materials (ONLY assigned to *_Glass* objects!)
    pal["glass_win283"] = _make_win283_sky_glass_mat("Mat_Ext_Glass_Win283")
    pal["glass_petshop"] = _make_petshop_sky_glass_mat("Mat_Ext_Glass_PetShop")
    pal["glass_cleaning"] = _make_arch_glass_mat("Mat_Ext_Glass_Cleaning", transp_rgb=(0.88, 0.92, 0.98), glossy_rgb=(0.90, 0.96, 1.0), fresnel_scale=0.45, rough=0.015)
    pal["glass_west2f"] = _make_arch_glass_mat("Mat_Ext_Glass_West2F", transp_rgb=(0.76, 0.80, 0.86), glossy_rgb=(0.90, 0.95, 1.0), fresnel_scale=0.42, rough=0.020)
    pal["glass_window"] = _make_arch_glass_mat("Mat_Ext_Glass_Window", transp_rgb=(0.94, 0.97, 0.98), glossy_rgb=(0.92, 0.97, 1.0), fresnel_scale=0.38, rough=0.015)
    pal["glass_shop"] = _make_arch_glass_mat("Mat_Ext_Glass_Shop", transp_rgb=(0.96, 0.98, 0.97), glossy_rgb=(1.0, 1.0, 1.0), fresnel_scale=0.35, rough=0.015)
    pal["glass_smoked_flap"] = _make_arch_glass_mat("Mat_Ext_Glass_SmokedFlap", transp_rgb=(0.28, 0.30, 0.35), glossy_rgb=(0.76, 0.80, 0.85), fresnel_scale=0.48, rough=0.08)

    # R5 #3: Official `T_office_Window.png` Origami Tape 2 8 3 (uses slimmed-stroke derivative T_Ext283_Win283Digits_R5.png
    # preserving 100% official paper creases + controllable TapeAlphaScale for translucent dusk sunlight #31!)
    mat_283 = bpy.data.materials.new("Mat_Ext_Win283_OrigamiTape")
    mat_283.use_nodes = True
    nt = mat_283.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc_283 = nt.nodes.new("ShaderNodeTexCoord")
    tex = nt.nodes.new("ShaderNodeTexImage")
    slim_283_path = TEX_DIR / "T_Ext283_Win283Digits_R5.png"
    tex.image = _load_image(slim_283_path if slim_283_path.exists() else (TEX_OFFICIAL_DIR / "T_office_Window.png"))
    tex.extension = "CLIP"
    nt.links.new(tc_283.outputs["UV"], tex.inputs["Vector"])

    # Preserve 100% of the official paper fold/tape luminance shading while calibrating exact canary-gold hue (#F4D654)!
    bw = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(tex.outputs["Color"], bw.inputs["Color"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.name = "TapeColorRamp"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.72, 0.52, 0.06, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (1.00, 0.84, 0.22, 1.0)
    nt.links.new(bw.outputs["Val"], ramp.inputs["Fac"])

    # Dusk-only top-30% ceiling shadow split matching Win283_InteriorBack (V in [0.702, 0.956] -> 65% height = 0.864!)
    sep_283 = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc_283.outputs["UV"], sep_283.inputs["Vector"])
    mr_283 = nt.nodes.new("ShaderNodeMapRange")
    mr_283.clamp = True
    mr_283.inputs["From Min"].default_value = 0.852
    mr_283.inputs["From Max"].default_value = 0.874
    mr_283.inputs["To Min"].default_value = 0.0
    mr_283.inputs["To Max"].default_value = 1.0
    nt.links.new(sep_283.outputs["Y"], mr_283.inputs["Value"])

    dusk_mix_283 = nt.nodes.new("ShaderNodeMath")
    dusk_mix_283.name = "DuskSplitMix"
    dusk_mix_283.operation = "MULTIPLY"
    dusk_mix_283.inputs[1].default_value = 0.0
    nt.links.new(mr_283.outputs["Result"], dusk_mix_283.inputs[0])

    mix_sh_283 = nt.nodes.new("ShaderNodeMix")
    mix_sh_283.data_type = "RGBA"
    mix_sh_283.blend_type = "MULTIPLY"
    nt.links.new(dusk_mix_283.outputs["Value"], mix_sh_283.inputs["Factor"])
    nt.links.new(ramp.outputs["Color"], mix_sh_283.inputs["A"])
    mix_sh_283.inputs["B"].default_value = (0.48, 0.46, 0.54, 1.0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.name = "Principled BSDF"
    bsdf.inputs["Roughness"].default_value = 0.48
    nt.links.new(mix_sh_283.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(mix_sh_283.outputs["Result"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.58

    alpha_sc = nt.nodes.new("ShaderNodeMath")
    alpha_sc.name = "TapeAlphaScale"
    alpha_sc.operation = "MULTIPLY"
    alpha_sc.use_clamp = True
    alpha_sc.inputs[1].default_value = 0.90
    nt.links.new(tex.outputs["Alpha"], alpha_sc.inputs[0])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix_a = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha_sc.outputs["Value"], mix_a.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_a.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_a.inputs[2])
    nt.links.new(mix_a.outputs["Shader"], out.inputs["Surface"])
    if hasattr(mat_283, "blend_method"):
        mat_283.blend_method = "BLEND"
    pal["win283_origami"] = mat_283

    # Pet Shop High-Contrast Frosted White Serif Vinyl Decals (`Dogs &`, `Cats`, `pet`, `shop`)
    pal["petshop_decal"] = _make_principled_mat(
        "Mat_Ext_PetShopDecal",
        rough=0.35,
        tex_path=TEX_DIR / "T_Ext283_PetShopGlassDecal.png",
        use_alpha=True,
        emit_from_tex=True,
        emit_strength=0.45,
    )

    # Controlled Emissive & Interior Circuits
    pal["win283_back"] = _make_win283_gradient_back_mat("Mat_Ext_Win283_InteriorBack")
    pal["win2f_west_back"] = _make_principled_mat(
        "Mat_Ext_Win2F_WestBack",
        base_rgba=srgb(37, 40, 59),  # #25283B crisp cool dark night-off slate!
        rough=0.55,
        emit_rgba=(1.0, 0.54, 0.16),
        emit_strength=0.0,
    )
    pal["win3f_back"] = _make_principled_mat(
        "Mat_Ext_Win3F_InteriorBack",
        base_rgba=srgb(172, 190, 206),
        rough=0.88,
        emit_rgba=(0.76, 0.84, 0.95),
        emit_strength=0.16,
    )
    pal["wall_lamp_bulb"] = _make_principled_mat(
        "Mat_Ext_WallLamp_Bulb",
        base_rgba=srgb(245, 240, 226),
        rough=0.18,
        emit_rgba=(1.0, 0.86, 0.56),
        emit_strength=0.0,
    )
    pal["petshop_interior"] = _make_principled_mat(
        "Mat_Ext_PetShop_Interior",
        base_rgba=srgb(206, 188, 148),
        rough=0.84,
        emit_rgba=(1.0, 0.84, 0.56),
        emit_strength=0.0,
    )
    pal["petshop_floor"] = _make_principled_mat(
        "Mat_Ext_PetShop_Floor",
        base_rgba=srgb(122, 104, 74),
        rough=0.72,
    )
    pal["petshop_ceil_lamp"] = _make_principled_mat(
        "Mat_Ext_PetShop_CeilLamp",
        base_rgba=srgb(255, 238, 206),
        rough=0.18,
        emit_rgba=(1.0, 0.80, 0.50),
        emit_strength=3.5,
    )
    # Round 3 Module 7: Printed Paw-Print & 'Dogs & Cats / pet shop' Milky Acrylic Standing Lightbox Panel!
    pal["petshop_stand_sign"] = _make_principled_mat(
        "Mat_Ext_PetShop_StandSign",
        rough=0.26,
        tex_path=TEX_DIR / "T_Ext283_PetStandLightbox.png",
        emit_from_tex=True,
        emit_strength=1.25,
    )
    pal["cleaning_interior"] = _make_principled_mat(
        "Mat_Ext_Cleaning_Interior",
        base_rgba=srgb(237, 232, 220),  # #EDE8DC warm off-white cleaning shop back wall
        rough=0.85,
        emit_rgba=(0.98, 0.96, 0.92),
        emit_strength=0.14,
    )
    pal["clean_banner_atlas"] = _make_principled_mat(
        "Mat_Ext_CleanBannerAtlas",
        rough=0.58,
        tex_path=TEX_DIR / "T_Ext283_CleaningBannerAtlas.png",
        emit_from_tex=True,
        emit_strength=0.08,
    )
    pal["clean_garment_white"] = _make_principled_mat("Mat_Ext_CleanGarmentWhite", base_rgba=srgb(240, 238, 234), rough=0.72)
    pal["clean_garment_blue"] = _make_principled_mat("Mat_Ext_CleanGarmentBlue", base_rgba=srgb(142, 178, 212), rough=0.72)
    pal["clean_garment_pink"] = _make_principled_mat("Mat_Ext_CleanGarmentPink", base_rgba=srgb(226, 168, 184), rough=0.72)
    pal["clean_garment_navy"] = _make_principled_mat("Mat_Ext_CleanGarmentNavy", base_rgba=srgb(68, 82, 112), rough=0.72)
    pal["clean_garment_cover"] = _make_garment_cover_mat("Mat_Ext_CleanGarmentCover")

    # P0-01 & P0-04 Pet Shop Side Notices & Warm Cream Backboard
    pal["pet_side_notice_white"] = _make_principled_mat(
        "Mat_Ext_PetSideNoticeWhite",
        rough=0.52,
        tex_path=TEX_DIR / "T_Ext283_PetSideNoticeWhite.png",
        emit_from_tex=True,
        emit_strength=0.14,
    )
    pal["pet_side_notice_yellow"] = _make_principled_mat(
        "Mat_Ext_PetSideNoticeYellow",
        rough=0.50,
        tex_path=TEX_DIR / "T_Ext283_PetSideNoticeYellow.png",
        emit_from_tex=True,
        emit_strength=0.16,
    )
    pal["pet_right_cream_board"] = _make_principled_mat(
        "Mat_Ext_PetRightCreamBoard",
        rough=0.46,
        tex_path=TEX_DIR / "T_Ext283_PetRightCreamBoard.png",
        emit_from_tex=True,
        emit_strength=0.26,
    )
    pal["pet_night_veil"] = _make_pet_night_veil_mat("Mat_Ext_PetNightVeil")
    pal["book_stand_frame"] = _make_principled_mat("Mat_Ext_BookStandFrame", base_rgba=srgb(42, 74, 58), rough=0.62)
    pal["sign_book_chalk_stand"] = _make_principled_mat(
        "Mat_Ext_Sign_BookChalkStand",
        rough=0.66,
        tex_path=TEX_DIR / "T_Ext283_BookChalkStand.png",
        emit_from_tex=True,
        emit_strength=0.04,
    )
    pal["kutsuya_interior"] = _make_principled_mat(
        "Mat_Ext_Kutsuya_Interior",
        base_rgba=srgb(226, 232, 238),
        rough=0.82,
        emit_rgba=(0.92, 0.97, 1.0),
        emit_strength=0.35,
    )
    pal["bookshop_interior"] = _make_principled_mat(
        "Mat_Ext_Bookshop_Interior",
        base_rgba=srgb(228, 208, 174),
        rough=0.85,
        emit_rgba=(1.0, 0.88, 0.68),
        emit_strength=0.30,
    )
    pal["streetlight_globe"] = _make_principled_mat(
        "Mat_Ext_StreetLight_Globe",
        base_rgba=srgb(250, 250, 245),
        rough=0.22,
        emit_rgba=(1.0, 0.96, 0.86),
        emit_strength=0.15,
    )
    pal["neighbor_lit_win"] = _make_principled_mat(
        "Mat_Ext_Neighbor_LitWin",
        base_rgba=srgb(88, 110, 126),
        rough=0.35,
        emit_rgba=(1.0, 0.82, 0.48),
        emit_strength=0.0,
    )

    # Custom & Round 3 Cleaned Shop Signs
    pal["poster_dogs_cats"] = _make_principled_mat(
        "Mat_Ext_Poster_DogsCats",
        rough=0.34,
        tex_path=TEX_DIR / "T_Ext283_PosterDogsCatsFramed.png",
        emit_from_tex=True,
        emit_strength=0.22,
    )
    # Round 3: Cleaned クリーニング Fascia (ZERO top/bottom orange lines! Emission=0 at night!)
    pal["sign_cleaning_fascia"] = _make_principled_mat(
        "Mat_Ext_Sign_CleaningFascia",
        rough=0.42,
        tex_path=TEX_DIR / "T_Ext283_CleaningFasciaClean.png",
        emit_from_tex=True,
        emit_strength=0.0,
    )
    pal["sign_cleaning_promo"] = _make_principled_mat(
        "Mat_Ext_Sign_CleaningPromo",
        rough=0.68,
        tex_path=TEX_DIR / "T_Ext283_CleaningPromoSoft.png",
        emit_from_tex=True,
        emit_strength=0.0,
    )
    pal["sign_cleaning_vert"] = _make_principled_mat(
        "Mat_Ext_Sign_CleaningVert",
        rough=0.58,
        tex_path=TEX_DIR / "T_Ext283_CleaningVertSign.png",
        emit_from_tex=True,
        emit_strength=0.0,
    )
    pal["sign_kutsuya"] = _make_principled_mat(
        "Mat_Ext_Sign_Kutsuya",
        rough=0.62,
        tex_path=TEX_DIR / "T_Ext283_KutsuyaWide.png",
        tint_rgb=(0.94, 0.92, 0.88),
    )
    pal["sign_hon_red_stand"] = _make_principled_mat(
        "Mat_Ext_Sign_HonRedStand",
        rough=0.30,
        tex_path=TEX_DIR / "T_Ext283_HonRedStand.png",
        emit_from_tex=True,
        emit_strength=0.12,
    )
    pal["sign_kutsuya_aframe"] = _make_principled_mat(
        "Mat_Ext_Sign_KutsuyaAFrame",
        rough=0.48,
        tex_path=TEX_DIR / "T_Ext283_KutsuyaAFrame.png",
        emit_from_tex=True,
        emit_strength=0.02,
    )
    pal["sign_book_hon"] = _make_principled_mat(
        "Mat_Ext_Sign_BookHon",
        rough=0.52,
        tex_path=TEX_DIR / "T_Ext283_BookHon_Teal.png",
        emit_from_tex=True,
        emit_strength=0.0,
    )
    pal["sign_book_stand"] = _make_principled_mat(
        "Mat_Ext_Sign_BookStand",
        rough=0.32,
        tex_path=TEX_CUSTOM_DIR / "sign_book_hon_custom.png",
        tint_rgb=(1.0, 0.85, 0.82),
        emit_from_tex=True,
        emit_strength=0.14,
    )
    pal["sign_books_dvd"] = _make_principled_mat(
        "Mat_Ext_Sign_BooksDVD",
        rough=0.38,
        tex_path=TEX_DIR / "T_Ext283_BooksVert_Brick.png",
        emit_from_tex=True,
        emit_strength=0.06,
    )
    pal["sign_sneakers"] = _make_principled_mat(
        "Mat_Ext_Sign_Sneakers",
        rough=0.36,
        tex_path=TEX_CUSTOM_DIR / "sign_sneakers_custom.png",
        emit_from_tex=True,
        emit_strength=0.08,
    )
    # Round 3 Module 1: 3D Vending Machine & Outdoor 3D Book Covers Atlas Materials
    pal["vending_front"] = _make_principled_mat(
        "Mat_Ext_VendingFront",
        rough=0.28,
        tex_path=TEX_DIR / "T_Ext283_VendingFront.png",
        emit_from_tex=True,
        emit_strength=0.30,
    )
    pal["vending_led_bar"] = _make_principled_mat(
        "Mat_Ext_VendingLEDBar",
        base_rgba=srgb(245, 250, 255),
        rough=0.15,
        emit_rgba=(0.94, 0.97, 1.0),
        emit_strength=3.2,
    )
    pal["vending_header"] = _make_principled_mat(
        "Mat_Ext_VendingHeader",
        rough=0.24,
        tex_path=TEX_DIR / "T_Ext283_VendingHeader.png",
        emit_from_tex=True,
        emit_strength=0.45,
    )
    pal["vending_price_cold"] = _make_principled_mat(
        "Mat_Ext_VendingPriceCold",
        rough=0.32,
        tex_path=TEX_DIR / "T_Ext283_VendingPriceCold.png",
        emit_from_tex=True,
        emit_strength=0.20,
    )
    pal["vending_price_hot"] = _make_principled_mat(
        "Mat_Ext_VendingPriceHot",
        rough=0.32,
        tex_path=TEX_DIR / "T_Ext283_VendingPriceHot.png",
        emit_from_tex=True,
        emit_strength=0.20,
    )
    pal["vending_led_130"] = _make_principled_mat(
        "Mat_Ext_VendingLED130",
        rough=0.18,
        tex_path=TEX_DIR / "T_Ext283_VendingLED130.png",
        emit_from_tex=True,
        emit_strength=1.60,
    )
    pal["vending_labels_atlas"] = _make_principled_mat(
        "Mat_Ext_VendingLabelsAtlas",
        rough=0.24,
        coat=0.35,
        tex_path=TEX_DIR / "T_Ext283_VendingLabels_1K.png",
        emit_from_tex=True,
        emit_strength=0.04,
    )
    # R5 #29: Printed coin-slot / bill-acceptor / service keyhole detail face for Vending Machine console
    pal["vending_console_detail"] = _make_principled_mat(
        "Mat_Ext_VendingConsoleDetail",
        rough=0.32,
        tex_path=TEX_DIR / "T_Ext283_VendingConsoleDetail.png",
        emit_from_tex=True,
        emit_strength=0.08,
    )
    pal["vending_cap_blue"] = _make_principled_mat("Mat_Ext_VendingCapBlue", base_rgba=srgb(42, 136, 218), rough=0.28)
    pal["vending_cap_red"] = _make_principled_mat("Mat_Ext_VendingCapRed", base_rgba=srgb(214, 46, 52), rough=0.28)
    pal["vending_cap_green"] = _make_principled_mat("Mat_Ext_VendingCapGreen", base_rgba=srgb(58, 162, 74), rough=0.28)
    pal["book_covers_atlas"] = _make_principled_mat(
        "Mat_Ext_BookCoversAtlas",
        rough=0.34,
        coat=0.16,
        tex_path=TEX_DIR / "T_Ext283_BookCoversAtlas_1K.png",
    )
    pal["plaque_283"] = _make_principled_mat(
        "Mat_Ext_Plaque283",
        rough=0.26,
        metallic=0.30,
        coat=0.35,
        tex_path=TEX_DIR / "T_Ext283_Plaque283.png",
    )
    pal["sign_lotto"] = _make_principled_mat(
        "Mat_Ext_Sign_Lotto",
        rough=0.30,
        tex_path=TEX_DIR / "T_Ext283_LottoSign.png",
        emit_from_tex=True,
        emit_strength=0.15,
    )

    # Official PRISM FBX Prop Materials
    pal["official_streetlight"] = _make_principled_mat("Mat_Official_StreetLight", rough=0.45, metallic=0.25, tex_path=TEX_OFFICIAL_DIR / "ob_10860_streetlight.png")
    pal["official_parkbench"] = _make_principled_mat("Mat_Official_ParkBench", rough=0.62, tex_path=TEX_OFFICIAL_DIR / "ob_10090_parkbench_01.png")
    pal["official_parkfence"] = _make_principled_mat("Mat_Official_ParkFence", rough=0.46, metallic=0.25, tex_path=TEX_OFFICIAL_DIR / "ob_10010_parkfence.png")
    pal["official_signboard"] = _make_principled_mat("Mat_Official_Signboard", rough=0.50, tex_path=TEX_OFFICIAL_DIR / "ob_10850_signboard.png")
    pal["official_flowerpot01"] = _make_principled_mat("Mat_Official_FlowerPot01", rough=0.68, tex_path=TEX_OFFICIAL_DIR / "ob_10500_flowerpot01.png", use_alpha=True)
    pal["official_flowerpot02"] = _make_principled_mat("Mat_Official_FlowerPot02", rough=0.68, tex_path=TEX_OFFICIAL_DIR / "ob_10501_flowerpot02.png", use_alpha=True)
    pal["official_asagaopot"] = _make_principled_mat("Mat_Official_AsagaoPot", rough=0.66, tex_path=TEX_OFFICIAL_DIR / "ob_10502_asagaopot.png", use_alpha=True)

    # Detailed Pet Shop Merch Rack Packaging, Price Strips, Header & Quilted Pet Igloos
    pal["pet_bag_atlas"] = _make_principled_mat("Mat_Ext_PetBagAtlas", rough=0.38, coat=0.14, tex_path=TEX_DIR / "T_Ext283_PetBagAtlas_1K.png")
    pal["pet_price_strip"] = _make_principled_mat("Mat_Ext_PetPriceStrip", rough=0.36, tex_path=TEX_DIR / "T_Ext283_PetShelfPriceStrip.png")
    pal["pet_rack_header"] = _make_principled_mat("Mat_Ext_PetRackHeader", rough=0.36, tex_path=TEX_DIR / "T_Ext283_PetRackHeader.png", emit_from_tex=True, emit_strength=0.04)
    pal["pet_igloo_pink"] = _make_principled_mat("Mat_Ext_PetIglooPink", rough=0.86, tex_path=TEX_DIR / "T_Ext283_PetIglooPink.png")
    pal["pet_igloo_blue"] = _make_principled_mat("Mat_Ext_PetIglooBlue", rough=0.86, tex_path=TEX_DIR / "T_Ext283_PetIglooBlue.png")
    # Merch shelf legacy aliases
    pal["pet_shelf_blue"] = _make_principled_mat("Mat_Ext_PetShelfBlue", base_rgba=srgb(98, 128, 198), rough=0.46)
    pal["pet_shelf_pink"] = _make_principled_mat("Mat_Ext_PetShelfPink", base_rgba=srgb(220, 158, 178), rough=0.46)
    pal["pet_shelf_cream"] = _make_principled_mat("Mat_Ext_PetShelfCream", base_rgba=srgb(236, 224, 196), rough=0.48)

    return pal


def _set_emission(mat_name: str, strength: float, color: tuple[float, float, float] | None = None) -> None:
    mat = bpy.data.materials.get(mat_name)
    if not mat or not mat.use_nodes:
        return
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is None:
        return
    bsdf.inputs["Emission Strength"].default_value = strength
    if color is not None and not bsdf.inputs["Emission Color"].is_linked:
        bsdf.inputs["Emission Color"].default_value = (color[0], color[1], color[2], 1.0)


def setup_scene_lighting_rig(col: bpy.types.Collection) -> None:
    """Create controllable Sun + 5 x 3100K Pet Shop Recessed Downlights + Cleaning Interior Light
    + 3 Wall Downlight Spots (+ Grazing Beams) + Night Tree Fill + Spill Lights."""
    # Main Sun
    sun_data = bpy.data.lights.new("Light_Sun_Main", "SUN")
    sun_data.energy = 3.8
    sun_data.angle = math.radians(1.6)
    sun_obj = bpy.data.objects.new("Light_Sun_Main", sun_data)
    col.objects.link(sun_obj)
    sun_obj.location = (8.0, 14.0, 18.0)
    sun_obj.rotation_euler = Vector((-0.62, -0.45, -0.64)).to_track_quat("-Z", "Y").to_euler()

    # 5 x 3100K Warm-White Pet Shop Recessed Ceiling Downlights (P0-04: aligned to 5 ceiling cans, clear of mullions!)
    for idx, lx in enumerate((1.85, 0.90, 0.00, -0.92, -1.78)):
        ld = bpy.data.lights.new(f"Light_PetCeil_{idx}", "AREA")
        ld.shape = "DISK"
        ld.size = 0.48
        ld.energy = 28.0
        ld.color = (1.0, 0.74, 0.42)  # 3100K warm halogen/LED
        lo = bpy.data.objects.new(f"Light_PetCeil_{idx}", ld)
        col.objects.link(lo)
        lo.location = (lx, 2.55, 2.38)
        lo.rotation_euler = (0.0, 0.0, 0.0)
        lo.visible_camera = False
        lo.visible_glossy = False

    # 2 Interior Fill Area Lights inside 1F Cleaning Shop (P0-02: reveals hanging garments, promo banners & counter!)
    for idx, lx in enumerate((4.65, 6.75)):
        ld = bpy.data.lights.new(f"Light_CleanInt_{idx}", "AREA")
        ld.shape = "RECTANGLE"
        ld.size = 1.65
        ld.size_y = 0.65
        ld.energy = 36.0
        ld.color = (0.98, 0.96, 0.92)
        lo = bpy.data.objects.new(f"Light_CleanInt_{idx}", ld)
        col.objects.link(lo)
        lo.location = (lx, 2.60, 2.32)
        lo.rotation_euler = (0.0, 0.0, 0.0)
        lo.visible_camera = False
        lo.visible_glossy = False

    # R5 #33: 3 Larger Ø31cm Dome Wall Downlights at Z=3.00m aimed gently toward plum clapboard (soft broad wash, ZERO Pet Shop spill!)
    for idx, lx in enumerate(C.WALL_LAMP_XS):
        sp_data = bpy.data.lights.new(f"Light_WallSpot_{idx}", "SPOT")
        sp_data.energy = 0.0
        sp_data.color = (1.0, 0.72, 0.38)
        sp_data.spot_size = math.radians(108.0)
        sp_data.spot_blend = 0.86
        sp_data.shadow_soft_size = 0.16
        sp_obj = bpy.data.objects.new(f"Light_WallSpot_{idx}", sp_data)
        col.objects.link(sp_obj)
        sp_obj.location = (lx, C.F2_BALC_N + 0.135, 3.000)
        sp_obj.rotation_euler = (Vector((0.0, -0.46, -0.89))).to_track_quat("-Z", "Y").to_euler()
        sp_obj.visible_camera = False
        sp_obj.visible_glossy = False

        gr_data = bpy.data.lights.new(f"Light_WallGraze_{idx}", "SPOT")
        gr_data.energy = 0.0
        gr_data.color = (1.0, 0.74, 0.40)
        gr_data.spot_size = math.radians(112.0)
        gr_data.spot_blend = 0.88
        gr_data.shadow_soft_size = 0.16
        gr_obj = bpy.data.objects.new(f"Light_WallGraze_{idx}", gr_data)
        col.objects.link(gr_obj)
        gr_obj.location = (lx, C.F2_BALC_N + 0.235, 3.010)
        gr_obj.rotation_euler = (Vector((0.0, -0.68, -0.73))).to_track_quat("-Z", "Y").to_euler()
        gr_obj.visible_camera = False
        gr_obj.visible_glossy = False

    # Round 4 Axis 2: 2 Dedicated Warm Amber Pendant-Glow Lights inside 2F West Long Recessed Window (`Y=2.45 & 0.65`)!
    # Bathe the recessed light-gray window frame in warm orange-amber in 00319; strictly OFF in 00018/00351/00320!
    for wi, wy_c in enumerate((2.450, 0.650)):
        wl = bpy.data.lights.new(f"Light_West2F_Win_{wi}", "AREA")
        wl.shape = "RECTANGLE"
        wl.size = 0.68
        wl.size_y = 0.46
        wl.energy = 0.0
        wl.color = (1.0, 0.56, 0.20)
        wlo = bpy.data.objects.new(f"Light_West2F_Win_{wi}", wl)
        col.objects.link(wlo)
        wlo.location = (-2.975, wy_c, 4.680)
        wlo.rotation_euler = Vector((-0.82, -0.38, -0.35)).to_track_quat("-Z", "Y").to_euler()
        wlo.visible_camera = False
        wlo.visible_glossy = False

    # Round 4 Axis 2.5: Kutsuya Top-Left Gooseneck Spotlight illuminating 靴屋 upper edge in BOTH 00319 & 00320!
    ks_data = bpy.data.lights.new("Light_Kutsuya_Gooseneck", "SPOT")
    ks_data.energy = 0.0
    ks_data.color = (0.96, 0.98, 1.00)
    ks_data.spot_size = math.radians(72.0)
    ks_data.spot_blend = 0.65
    ks_data.shadow_soft_size = 0.06
    ks_obj = bpy.data.objects.new("Light_Kutsuya_Gooseneck", ks_data)
    col.objects.link(ks_obj)
    ks_obj.location = (-3.495, 2.00, 4.46)
    ks_obj.rotation_euler = Vector((0.35, -0.45, -0.82)).to_track_quat("-Z", "Y").to_euler()
    ks_obj.visible_camera = False
    ks_obj.visible_glossy = False

    # Round 4 Axis 1.3: Dedicated Cool-White Showcase Area Light tucked beneath top LED bar inside relocated 3D Vending Machine!
    vl = bpy.data.lights.new("Light_Vending_Showcase", "AREA")
    vl.shape = "RECTANGLE"
    vl.size = 0.82
    vl.size_y = 0.08
    vl.energy = 6.0
    vl.color = (0.94, 0.97, 1.0)
    vlo = bpy.data.objects.new("Light_Vending_Showcase", vl)
    col.objects.link(vlo)
    vlo.location = (-2.995, -26.900, 1.690)
    vlo.rotation_euler = (0.0, 0.0, 0.0)
    vlo.visible_camera = False
    vlo.visible_glossy = False

    # R5 #32: Enlarged 2F 283 Office Window Outward Warm Spill Area Light (ON only in night_on -> bathes wall & ivy in warm amber!)
    a283 = bpy.data.lights.new("Light_283Win_Spill", "AREA")
    a283.shape = "RECTANGLE"
    a283.size = 4.20
    a283.size_y = 1.35
    a283.energy = 0.0
    a283.color = (1.0, 0.62, 0.22)
    a283_obj = bpy.data.objects.new("Light_283Win_Spill", a283)
    col.objects.link(a283_obj)
    a283_obj.location = (0.104, 4.100, 4.880)
    a283_obj.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    a283_obj.visible_camera = False
    a283_obj.visible_glossy = False

    # Soft Indigo-Violet Night Sky / Ambient Fill on Left Foreground Twin Trees
    ntf = bpy.data.lights.new("Light_NightTreeFill", "AREA")
    ntf.shape = "RECTANGLE"
    ntf.size = 6.50
    ntf.size_y = 4.50
    ntf.energy = 0.0
    ntf.color = (0.48, 0.52, 1.00)
    ntf_obj = bpy.data.objects.new("Light_NightTreeFill", ntf)
    col.objects.link(ntf_obj)
    ntf_obj.location = (5.00, 12.60, 4.80)
    ntf_obj.rotation_euler = (Vector((4.60, 6.20, 4.40)) - Vector((5.00, 12.60, 4.80))).to_track_quat("-Z", "Y").to_euler()
    ntf_obj.visible_camera = False
    ntf_obj.visible_glossy = False

    # Storefront & Streetlight Point Lights (R5 #36: StreetPole_N shifted to -8.35 matching relocated lamp!)
    shop_lights = [
        ("Light_PetShop_Spill", (0.10, 4.15, 1.85), (1.0, 0.86, 0.84)),
        ("Light_Clean_Spill", (5.60, 4.35, 1.95), (0.86, 0.90, 1.0)),
        ("Light_Kutsuya_Spill", (-3.55, -5.00, 1.95), (1.0, 0.88, 0.64)),
        ("Light_HonRedStand_Glow", (-3.14, -11.15, 0.65), (1.0, 0.42, 0.28)),
        ("Light_Entry283_Lamp", (-2.58, -25.23, 2.45), (1.0, 0.90, 0.72)),
        ("Light_StreetPole_N", (-8.35, 2.40, 4.05), (1.0, 0.90, 0.78)),
        ("Light_StreetPole_S", (-7.65, -12.00, 4.10), (1.0, 0.90, 0.78)),
        ("Light_AlleyMid_Pool", (-5.50, -28.00, 4.10), (0.96, 0.92, 0.82)),
        ("Light_AlleyFar_Pool", (-5.80, -48.00, 4.10), (0.72, 0.94, 1.00)),
    ]
    for lname, loc, col_rgb in shop_lights:
        ld = bpy.data.lights.new(lname, "POINT")
        ld.energy = 0.0
        ld.color = col_rgb
        ld.shadow_soft_size = 0.25
        lo = bpy.data.objects.new(lname, ld)
        col.objects.link(lo)
        lo.location = loc
        lo.visible_camera = False
        lo.visible_glossy = False


def _set_foliage_mood(state: str) -> None:
    """Calibrate foliage tint/translucency/night-scatter per time-of-day (P0-08.4 eliminates dead-black night trees!)."""
    tree_sun = bpy.data.materials.get("Mat_Ext_FoliageTreeSunlit")
    tree_shd = bpy.data.materials.get("Mat_Ext_FoliageTreeShadow")
    shrub_specs = {
        "day": (srgb(158, 185, 62), srgb(76, 128, 50), srgb(34, 58, 28), srgb(132, 174, 68), srgb(48, 92, 44)),
        "dusk": (srgb(228, 168, 54), srgb(122, 92, 44), srgb(58, 38, 36), srgb(186, 138, 56), srgb(78, 54, 42)),
        "night": (srgb(84, 98, 126), srgb(58, 70, 102), srgb(38, 42, 70), srgb(74, 88, 114), srgb(48, 54, 82)),
    }
    tree_tints = {
        "day": ((1.28, 1.36, 0.72, 1.0), (0.86, 1.04, 0.76, 1.0)),
        "dusk": ((1.48, 1.02, 0.42, 1.0), (1.02, 0.72, 0.48, 1.0)),
        "night": ((0.78, 0.80, 1.18, 1.0), (0.60, 0.62, 1.00, 1.0)),
    }
    key = "night" if state in ("night_on", "night_off") else state
    t_sun, t_shd = tree_tints[key]
    night_emit_sun = 0.048 if key == "night" else 0.0
    night_emit_shd = 0.038 if key == "night" else 0.0
    for mat, col4, em_s, tr_f in (
        (tree_sun, t_sun, night_emit_sun, 0.54 if key == "day" else 0.50),
        (tree_shd, t_shd, night_emit_shd, 0.42 if key == "day" else 0.40),
    ):
        if mat and mat.use_nodes:
            tm = mat.node_tree.nodes.get("TintMix")
            if tm:
                tm.inputs["B"].default_value = col4
            bsdf = mat.node_tree.nodes.get("Principled BSDF")
            if bsdf:
                bsdf.inputs["Emission Strength"].default_value = em_s
            trm = mat.node_tree.nodes.get("TranslMix")
            if trm:
                trm.inputs["Fac"].default_value = tr_f

    mnames = ("Mat_Ext_ShrubLeafTop", "Mat_Ext_ShrubLeafMid", "Mat_Ext_ShrubLeafBot", "Mat_Ext_IvyLeafSun", "Mat_Ext_IvyLeafDark")
    for mn, rgba in zip(mnames, shrub_specs[key]):
        mat = bpy.data.materials.get(mn)
        if mat and mat.use_nodes:
            bsdf = mat.node_tree.nodes.get("Principled BSDF")
            if bsdf:
                bsdf.inputs["Base Color"].default_value = rgba
            tr = mat.node_tree.nodes.get("Translucent BSDF")
            if tr:
                tr.inputs["Color"].default_value = (min(1.0, rgba[0] * 1.25), min(1.0, rgba[1] * 1.15), min(1.0, rgba[2] * 1.05), 1.0)


def _set_283_back_gradient(state: str) -> None:
    """R5 #31 & #34: Drive Mat_Ext_Win283_InteriorBack UV radial gradient + Dusk true sunlit cream-ivory vs cool ceiling shadow
    (NO fake orange lightbox glow!) + Night-OFF twilight slate reflection lift!"""
    mat = bpy.data.materials.get("Mat_Ext_Win283_InteriorBack")
    if not mat or not mat.use_nodes:
        return
    ramp = mat.node_tree.nodes.get("BackGradRamp")
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    dusk_mix = mat.node_tree.nodes.get("DuskSplitMix")
    if dusk_mix:
        dusk_mix.inputs[1].default_value = 1.0 if state == "dusk" else 0.0
    if not ramp or not bsdf:
        return
    els = ramp.color_ramp.elements
    if state == "day":
        els[0].color = (0.92, 0.96, 1.00, 1.0)
        els[1].color = (0.88, 0.93, 0.99, 1.0)
        els[-1].color = (0.84, 0.90, 0.97, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 0.86
    elif state == "dusk":
        # R5 #31: True sunlit cream-ivory interior bounce (low emission 0.48 -> real sunlight drives bright lower vs shaded upper!)
        els[0].color = (1.00, 0.97, 0.86, 1.0)
        els[1].color = (0.99, 0.94, 0.80, 1.0)
        els[-1].color = (0.96, 0.89, 0.72, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 0.48
    elif state == "night_on":
        els[0].color = srgb(255, 240, 194)
        els[1].color = srgb(232, 174, 88)
        els[-1].color = srgb(204, 136, 56)
        bsdf.inputs["Emission Strength"].default_value = 2.25
    else:  # night_off (00320): R5 #34 twilight slate-lavender interior bounce (lifts 283 mean_luma into [92..138]!)
        els[0].color = (0.36, 0.40, 0.62, 1.0)
        els[1].color = (0.32, 0.36, 0.58, 1.0)
        els[-1].color = (0.28, 0.32, 0.54, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 0.34


def _set_283_tape_mood(state: str) -> None:
    """R5 #3, #31 & #34: Slimmed canary tape; translucent pale lemon in dusk; radiant backlit gold in 00319; lifted warm ivory-slate in 00320."""
    mat = bpy.data.materials.get("Mat_Ext_Win283_OrigamiTape")
    if not mat or not mat.use_nodes:
        return
    ramp = mat.node_tree.nodes.get("TapeColorRamp")
    dusk_mix = mat.node_tree.nodes.get("DuskSplitMix")
    alpha_sc = mat.node_tree.nodes.get("TapeAlphaScale")
    if dusk_mix:
        dusk_mix.inputs[1].default_value = 1.0 if state == "dusk" else 0.0
    if alpha_sc:
        alpha_sc.inputs[1].default_value = {
            "day": 0.90,
            "dusk": 0.68,
            "night_on": 0.95,
            "night_off": 0.86,
        }.get(state, 0.90)
    if not ramp:
        return
    if state == "day":
        ramp.color_ramp.elements[0].color = srgb(218, 192, 82)
        ramp.color_ramp.elements[1].color = srgb(252, 240, 162)
    elif state == "dusk":
        # R5 #31: Pale translucent lemon-cream digits catching warm sunset light (NO heavy orange opacity!)
        ramp.color_ramp.elements[0].color = srgb(244, 228, 134)
        ramp.color_ramp.elements[1].color = srgb(255, 248, 192)
    elif state == "night_on":
        ramp.color_ramp.elements[0].color = srgb(202, 146, 68)
        ramp.color_ramp.elements[1].color = srgb(238, 196, 114)
    else:  # night_off (00320)
        ramp.color_ramp.elements[0].color = srgb(192, 180, 146)
        ramp.color_ramp.elements[1].color = srgb(228, 214, 170)


def _set_win283_sky_reflection(state: str) -> None:
    """R5 #31 & #34: Diagonal sky/cloud Fresnel reflection sheen on `Mat_Ext_Glass_Win283` (incl. 00320 twilight sky!) & Pet Shop."""
    mat = bpy.data.materials.get("Mat_Ext_Glass_Win283")
    if mat and mat.use_nodes:
        sc_n = mat.node_tree.nodes.get("SkyReflScale")
        ramp = mat.node_tree.nodes.get("SkyCloudRamp")
        if sc_n:
            sc_n.inputs[1].default_value = {
                "day": 0.15,
                "dusk": 0.16,
                "night_on": 0.0,
                "night_off": 0.24,  # R5 #34: soft twilight night-sky reflection sheen matching 00320.jpg!
            }.get(state, 0.0)
        if ramp:
            if state == "dusk":
                ramp.color_ramp.elements[0].color = srgb(246, 214, 158)
                ramp.color_ramp.elements[1].color = srgb(255, 242, 206)
            elif state == "night_off":
                ramp.color_ramp.elements[0].color = srgb(112, 132, 184)
                ramp.color_ramp.elements[1].color = srgb(182, 192, 232)
            else:
                ramp.color_ramp.elements[0].color = srgb(120, 188, 235)
                ramp.color_ramp.elements[1].color = srgb(220, 238, 255)

    pmat = bpy.data.materials.get("Mat_Ext_Glass_PetShop")
    if pmat and pmat.use_nodes:
        psc = pmat.node_tree.nodes.get("SkyReflScale")
        pramp = pmat.node_tree.nodes.get("PetSkyReflRamp")
        if psc:
            psc.inputs[1].default_value = 0.08 if state == "day" else (0.06 if state == "dusk" else 0.0)
        if pramp:
            if state == "dusk":
                pramp.color_ramp.elements[0].color = srgb(168, 134, 118)
                pramp.color_ramp.elements[1].color = srgb(248, 206, 158)
            else:
                pramp.color_ramp.elements[0].color = srgb(138, 174, 156)
                pramp.color_ramp.elements[1].color = srgb(206, 226, 240)


def _setup_compositor(state: str) -> None:
    """Round 3 Ch.3 Blender 4.5 Compositor using analytical C-infinity smooth Gaussian PNG masks (ZERO sharp oval edges!):
    - day (00018): subtle upper-left pale cyan-white morning air sun-veil STRICTLY on hero camera & x<0.46.
    - dusk (00351): dreamy apricot-gold upper-left sun halo (hero camera) + warm rose-peach twilight glow.
    - night_on (00319): radiant amber-gold Fog Glow halo + serene indigo-violet night grade.
    - night_off (00320): gentle Fog Glow + quiet indigo-violet late-night grade.
    """
    sc = bpy.context.scene
    sc.use_nodes = True
    nt = sc.node_tree
    nt.nodes.clear()

    is_hero_cam = (sc.camera is None) or (sc.camera.name == "Cam_Ext_Hero_00018")
    rl = nt.nodes.new("CompositorNodeRLayers")
    comp = nt.nodes.new("CompositorNodeComposite")

    if state == "day":
        mask_path = TEX_DIR / "T_Ext283_SunGlowMask_Day.png"
        if not is_hero_cam or not mask_path.exists():
            nt.links.new(rl.outputs["Image"], comp.inputs["Image"])
            return
        m_img = nt.nodes.new("CompositorNodeImage")
        m_img.image = _load_image(mask_path, colorspace="Non-Color")

        mul_f = nt.nodes.new("CompositorNodeMath")
        mul_f.operation = "MULTIPLY"
        mul_f.inputs[1].default_value = 0.26  # smooth dreamy pale cyan-white morning air veil!
        nt.links.new(m_img.outputs["Image"], mul_f.inputs[0])

        mix_air = nt.nodes.new("CompositorNodeMixRGB")
        mix_air.blend_type = "SCREEN"
        nt.links.new(mul_f.outputs["Value"], mix_air.inputs["Fac"])
        nt.links.new(rl.outputs["Image"], mix_air.inputs[1])
        mix_air.inputs[2].default_value = (0.84, 0.95, 1.00, 1.0)
        nt.links.new(mix_air.outputs["Image"], comp.inputs["Image"])
        return

    glare = nt.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"

    cb = nt.nodes.new("CompositorNodeColorBalance")
    cb.correction_method = "LIFT_GAMMA_GAIN"

    if state == "dusk":
        glare.inputs["Threshold"].default_value = 0.92
        glare.inputs["Strength"].default_value = 0.44
        glare.inputs["Size"].default_value = 0.80
        glare.inputs["Tint"].default_value = (1.0, 0.78, 0.46, 1.0)
        cb.lift = (1.02, 0.95, 1.01)
        cb.gamma = (1.08, 0.96, 0.90)
        cb.gain = (1.12, 0.96, 0.82)

        nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
        nt.links.new(glare.outputs["Image"], cb.inputs["Image"])

        mask_path_d = TEX_DIR / "T_Ext283_SunGlowMask_Dusk.png"
        if not is_hero_cam or not mask_path_d.exists():
            nt.links.new(cb.outputs["Image"], comp.inputs["Image"])
            return

        m_img_d = nt.nodes.new("CompositorNodeImage")
        m_img_d.image = _load_image(mask_path_d, colorspace="Non-Color")

        mul_d = nt.nodes.new("CompositorNodeMath")
        mul_d.operation = "MULTIPLY"
        mul_d.inputs[1].default_value = 0.54  # seamless airy apricot-gold dusk sunflare!
        nt.links.new(m_img_d.outputs["Image"], mul_d.inputs[0])

        mix_sun_d = nt.nodes.new("CompositorNodeMixRGB")
        mix_sun_d.blend_type = "SCREEN"
        nt.links.new(mul_d.outputs["Value"], mix_sun_d.inputs["Fac"])
        nt.links.new(cb.outputs["Image"], mix_sun_d.inputs[1])
        mix_sun_d.inputs[2].default_value = (1.00, 0.86, 0.58, 1.0)
        nt.links.new(mix_sun_d.outputs["Image"], comp.inputs["Image"])
        return
    elif state == "night_on":
        # R5 #32: Richer warm amber Fog Glow bloom around 283 window & wall downlights (matches 00319.jpg halo!)
        glare.inputs["Threshold"].default_value = 0.80
        glare.inputs["Strength"].default_value = 0.60
        glare.inputs["Size"].default_value = 0.88
        glare.inputs["Tint"].default_value = (1.0, 0.76, 0.42, 1.0)
        cb.lift = (0.98, 0.96, 1.07)
        cb.gamma = (0.98, 0.95, 1.05)
        cb.gain = (1.03, 0.97, 0.98)
    else:  # night_off
        glare.inputs["Threshold"].default_value = 1.22
        glare.inputs["Strength"].default_value = 0.24
        glare.inputs["Size"].default_value = 0.66
        glare.inputs["Tint"].default_value = (1.0, 0.88, 0.78, 1.0)
        cb.lift = (0.97, 0.95, 1.09)
        cb.gamma = (0.95, 0.94, 1.08)
        cb.gain = (1.00, 0.96, 1.04)

    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(glare.outputs["Image"], cb.inputs["Image"])
    nt.links.new(cb.outputs["Image"], comp.inputs["Image"])


def apply_time_of_day(state: str) -> None:
    """Round 5 strict 4-state lighting matrix controller (day 00018 / dusk 00351 / night_on 00319 / night_off 00320)."""
    sc = bpy.context.scene
    if sc.world is None:
        sc.world = bpy.data.worlds.new("Ext283_World")
    w = sc.world
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tex_coord.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    _set_foliage_mood(state)
    _set_283_back_gradient(state)
    _set_283_tape_mood(state)
    _set_win283_sky_reflection(state)
    _setup_compositor(state)

    # Toggle night-only closed-shop frosted diffuser veil behind Pet Shop glass
    veil_obj = bpy.data.objects.get("Pet_NightDiffuserVeil")
    if veil_obj is not None:
        is_night_veil = state in ("night_on", "night_off")
        veil_obj.hide_render = not is_night_veil
        veil_obj.hide_viewport = not is_night_veil

    # Toggle Sun-path dappled leaf Gobo cards (active in day & dusk ONLY!)
    is_sun_state = state in ("day", "dusk")
    for gname in ("Sun_TreeLeaf_GoboCard", "Sun_TreeLeaf_GoboCard_1"):
        gobo_obj = bpy.data.objects.get(gname)
        if gobo_obj is not None:
            gobo_obj.hide_render = not is_sun_state
            gobo_obj.hide_viewport = not is_sun_state

    sun = bpy.data.objects.get("Light_Sun_Main")
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.gamma = 1.0

    if state == "day":
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.48, 0.76, 1.0, 1.0)
        ramp.color_ramp.elements[1].position = 0.35
        ramp.color_ramp.elements[1].color = (0.20, 0.56, 0.96, 1.0)
        bg.inputs["Strength"].default_value = 1.05
        sc.view_settings.exposure = -0.52

        if sun:
            sun.data.energy = 4.2
            sun.data.color = (1.0, 0.96, 0.88)
            sun.data.angle = math.radians(2.2)  # R5 #37: natural soft daytime tree-shadow penumbra
            sun.rotation_euler = Vector((-0.62, -0.45, -0.64)).to_track_quat("-Z", "Y").to_euler()

        for idx in range(5):
            lo = bpy.data.objects.get(f"Light_PetCeil_{idx}")
            if lo:
                lo.data.energy = 28.0
                lo.data.color = (1.0, 0.74, 0.42)
        for idx in range(2):
            lo = bpy.data.objects.get(f"Light_CleanInt_{idx}")
            if lo:
                lo.data.energy = 18.0
                lo.data.color = (0.94, 0.96, 1.00)
        lv = bpy.data.objects.get("Light_Vending_Showcase")
        if lv:
            lv.data.energy = 8.0

        _set_emission("Mat_Ext_Office28Sunlit", 0.38, (0.94, 0.97, 1.00))
        _set_emission("Mat_Ext_Glass_SneakersPent", 0.14, (0.64, 0.82, 0.96))
        _set_emission("Mat_Ext_Win283_OrigamiTape", 0.58)
        _set_emission("Mat_Ext_Win2F_LeftDark", 0.0)
        _set_emission("Mat_Ext_Win2F_LeftCurtain", 0.14, (0.92, 0.90, 0.84))
        _set_emission("Mat_Ext_Win2F_WestBack", 0.0)
        _set_emission("Mat_Ext_Win2F_WestPendant", 0.0)
        _set_emission("Mat_Ext_KutsuyaSpotBulb", 0.0)
        _set_emission("Mat_Ext_CleanSpotBulb", 0.0)
        _set_emission("Mat_Ext_Win3F_InteriorBack", 0.68, (0.82, 0.91, 0.98))
        _set_emission("Mat_Ext_WallLamp_Bulb", 0.0)
        _set_emission("Mat_Ext_EntryPorchAcrylic", 0.25)
        _set_emission("Mat_Ext_PetShop_Interior", 0.0, (1.0, 0.82, 0.52))
        _set_emission("Mat_Ext_PetShop_CeilLamp", 1.80)
        _set_emission("Mat_Ext_PetShop_StandSign", 0.78)  # R5 #21/#36 crisp paw prints, zero daytime blowout!
        _set_emission("Mat_Ext_PetSideNoticeWhite", 0.22)
        _set_emission("Mat_Ext_PetSideNoticeYellow", 0.28)
        _set_emission("Mat_Ext_PetRightCreamBoard", 0.30)
        _set_emission("Mat_Ext_Cleaning_Interior", 0.06, (0.94, 0.96, 1.00))
        _set_emission("Mat_Ext_CleanBannerAtlas", 0.14)
        _set_emission("Mat_Ext_Kutsuya_Interior", 0.38, (1.0, 0.94, 0.82))
        _set_emission("Mat_Ext_Bookshop_Interior", 0.18)
        _set_emission("Mat_Ext_FarAlley_WarmShop", 0.30)
        _set_emission("Mat_Ext_FarAlley_SignWarm", 0.08)
        _set_emission("Mat_Ext_AlleyCyanLightbox", 0.0)  # R5 #13 unlit pale mint-cyan daytime face
        _set_emission("Mat_Ext_PetRackHeader", 0.04)
        _set_emission("Mat_Ext_Sign_CleaningFascia", 0.0)
        _set_emission("Mat_Ext_Sign_CleaningPromo", 0.0)
        _set_emission("Mat_Ext_Sign_CleaningVert", 0.0)
        _set_emission("Mat_Ext_Sign_KutsuyaAFrame", 0.02)
        _set_emission("Mat_Ext_Sign_BookHon", 0.0)
        _set_emission("Mat_Ext_Sign_HonRedStand", 0.08)
        _set_emission("Mat_Ext_Sign_BookStand", 0.06)
        _set_emission("Mat_Ext_Sign_BooksDVD", 0.06)
        _set_emission("Mat_Ext_Sign_Sneakers", 0.14)
        _set_emission("Mat_Ext_VendingFront", 0.30)
        _set_emission("Mat_Ext_VendingLEDBar", 3.2)
        _set_emission("Mat_Ext_VendingHeader", 0.45)
        _set_emission("Mat_Ext_VendingPriceCold", 0.20)
        _set_emission("Mat_Ext_VendingPriceHot", 0.20)
        _set_emission("Mat_Ext_VendingLED130", 1.60)
        _set_emission("Mat_Ext_VendingLabelsAtlas", 0.04)
        _set_emission("Mat_Ext_VendingConsoleDetail", 0.08)
        _set_emission("Mat_Ext_Sign_Lotto", 0.12)
        _set_emission("Mat_Ext_StreetLight_Globe", 0.10)
        _set_emission("Mat_Ext_Neighbor_LitWin", 0.0)
        _set_emission("Mat_Ext_Poster_DogsCats", 0.18)
        _set_emission("Mat_Ext_PetShopDecal", 0.95)

        for n in ("Light_WallSpot_0", "Light_WallSpot_1", "Light_WallSpot_2",
                  "Light_WallGraze_0", "Light_WallGraze_1", "Light_WallGraze_2",
                  "Light_West2F_Win_0", "Light_West2F_Win_1",
                  "Light_Kutsuya_Gooseneck", "Light_HonRedStand_Glow",
                  "Light_283Win_Spill", "Light_NightTreeFill",
                  "Light_PetShop_Spill", "Light_Clean_Spill", "Light_Kutsuya_Spill",
                  "Light_Entry283_Lamp", "Light_StreetPole_N", "Light_StreetPole_S",
                  "Light_AlleyMid_Pool", "Light_AlleyFar_Pool"):
            lo = bpy.data.objects.get(n)
            if lo:
                lo.data.energy = 0.0

    elif state == "dusk":
        # R5 #31 & #37 Dusk (00351): Natural oblique sunset + soft 2.4° penumbra + true sunlit 283 glass (NO fake orange glow!)
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (1.00, 0.76, 0.44, 1.0)
        e_mid = ramp.color_ramp.elements.new(0.24)
        e_mid.color = (0.94, 0.56, 0.40, 1.0)
        ramp.color_ramp.elements[-1].position = 0.60
        ramp.color_ramp.elements[-1].color = (0.48, 0.36, 0.46, 1.0)

        v_dot = nt.nodes.new("ShaderNodeVectorMath")
        v_dot.operation = "DOT_PRODUCT"
        nt.links.new(tex_coord.outputs["Generated"], v_dot.inputs[0])
        v_dot.inputs[1].default_value = (0.260, -0.958, 0.118)

        m_clamp = nt.nodes.new("ShaderNodeMath")
        m_clamp.operation = "MAXIMUM"
        m_clamp.inputs[1].default_value = 0.0
        nt.links.new(v_dot.outputs["Value"], m_clamp.inputs[0])

        m_pow = nt.nodes.new("ShaderNodeMath")
        m_pow.operation = "POWER"
        m_pow.inputs[1].default_value = 16.0
        nt.links.new(m_clamp.outputs["Value"], m_pow.inputs[0])

        m_mul = nt.nodes.new("ShaderNodeMath")
        m_mul.operation = "MULTIPLY"
        m_mul.inputs[1].default_value = 3.2
        nt.links.new(m_pow.outputs["Value"], m_mul.inputs[0])

        mix_sun = nt.nodes.new("ShaderNodeMix")
        mix_sun.data_type = "RGBA"
        mix_sun.blend_type = "ADD"
        nt.links.new(m_mul.outputs["Value"], mix_sun.inputs["Factor"])
        rgba_in = [s for s in mix_sun.inputs if s.type == "RGBA"]
        rgba_out = [s for s in mix_sun.outputs if s.type == "RGBA"][0]
        nt.links.new(ramp.outputs["Color"], rgba_in[0])
        rgba_in[1].default_value = (1.00, 0.78, 0.44, 1.0)
        nt.links.new(rgba_out, bg.inputs["Color"])

        bg.inputs["Strength"].default_value = 0.78
        sc.view_settings.exposure = -0.44

        if sun:
            sun.data.energy = 8.4
            sun.data.color = (1.0, 0.62, 0.32)
            sun.data.angle = math.radians(2.4)  # R5 #37: softer natural dappled leaf shadow edges (was 0.85°)
            sun.rotation_euler = Vector((-0.82, -0.46, -0.26)).to_track_quat("-Z", "Y").to_euler()

        for idx in range(5):
            lo = bpy.data.objects.get(f"Light_PetCeil_{idx}")
            if lo:
                lo.data.energy = 15.0
                lo.data.color = (1.0, 0.76, 0.48)
        for idx in range(2):
            lo = bpy.data.objects.get(f"Light_CleanInt_{idx}")
            if lo:
                lo.data.energy = 12.0
                lo.data.color = (1.0, 0.88, 0.74)
        lv = bpy.data.objects.get("Light_Vending_Showcase")
        if lv:
            lv.data.energy = 12.0

        _set_emission("Mat_Ext_Office28Sunlit", 0.16, (1.00, 0.78, 0.56))
        _set_emission("Mat_Ext_Glass_SneakersPent", 0.06, (0.95, 0.68, 0.50))
        _set_emission("Mat_Ext_Win283_OrigamiTape", 0.82)  # R5 #31 sunlit translucent pale lemon digits!
        _set_emission("Mat_Ext_Win2F_LeftDark", 0.0)
        _set_emission("Mat_Ext_Win2F_LeftCurtain", 0.08, (0.96, 0.84, 0.68))
        _set_emission("Mat_Ext_Win2F_WestBack", 0.0)
        _set_emission("Mat_Ext_Win2F_WestPendant", 0.0)
        _set_emission("Mat_Ext_KutsuyaSpotBulb", 0.0)
        _set_emission("Mat_Ext_CleanSpotBulb", 0.0)
        _set_emission("Mat_Ext_Win3F_InteriorBack", 0.42, (0.94, 0.78, 0.62))
        _set_emission("Mat_Ext_WallLamp_Bulb", 0.0)
        _set_emission("Mat_Ext_EntryPorchAcrylic", 0.35)
        _set_emission("Mat_Ext_PetShop_Interior", 0.14, (1.0, 0.78, 0.50))
        _set_emission("Mat_Ext_PetShop_CeilLamp", 1.8)
        _set_emission("Mat_Ext_PetShop_StandSign", 0.85)  # R5 #21/#36 crisp paw prints in dusk
        _set_emission("Mat_Ext_PetSideNoticeWhite", 0.16)
        _set_emission("Mat_Ext_PetSideNoticeYellow", 0.18)
        _set_emission("Mat_Ext_PetRightCreamBoard", 0.24)
        _set_emission("Mat_Ext_Cleaning_Interior", 0.12, (1.0, 0.88, 0.74))
        _set_emission("Mat_Ext_CleanBannerAtlas", 0.14)
        _set_emission("Mat_Ext_Kutsuya_Interior", 0.85, (1.0, 0.78, 0.46))
        _set_emission("Mat_Ext_Bookshop_Interior", 0.45, (1.0, 0.74, 0.42))
        _set_emission("Mat_Ext_FarAlley_WarmShop", 0.95, (1.0, 0.72, 0.38))
        _set_emission("Mat_Ext_FarAlley_SignWarm", 0.25)
        _set_emission("Mat_Ext_AlleyCyanLightbox", 0.0)
        _set_emission("Mat_Ext_PetRackHeader", 0.08)
        _set_emission("Mat_Ext_Sign_CleaningFascia", 0.0)
        _set_emission("Mat_Ext_Sign_CleaningPromo", 0.0)
        _set_emission("Mat_Ext_Sign_CleaningVert", 0.0)
        _set_emission("Mat_Ext_Sign_KutsuyaAFrame", 0.05)
        _set_emission("Mat_Ext_Sign_BookHon", 0.0)
        _set_emission("Mat_Ext_Sign_HonRedStand", 0.42)
        _set_emission("Mat_Ext_Sign_BookStand", 0.45)
        _set_emission("Mat_Ext_Sign_BooksDVD", 0.20)
        _set_emission("Mat_Ext_Sign_Sneakers", 0.12)
        _set_emission("Mat_Ext_VendingFront", 0.70)
        _set_emission("Mat_Ext_VendingLEDBar", 6.0)
        _set_emission("Mat_Ext_VendingHeader", 0.95)
        _set_emission("Mat_Ext_VendingPriceCold", 0.45)
        _set_emission("Mat_Ext_VendingPriceHot", 0.45)
        _set_emission("Mat_Ext_VendingLED130", 2.4)
        _set_emission("Mat_Ext_VendingLabelsAtlas", 0.16)
        _set_emission("Mat_Ext_VendingConsoleDetail", 0.18)
        _set_emission("Mat_Ext_Sign_Lotto", 0.25)
        _set_emission("Mat_Ext_StreetLight_Globe", 0.30)
        _set_emission("Mat_Ext_Neighbor_LitWin", 0.15)
        _set_emission("Mat_Ext_Poster_DogsCats", 0.22)
        _set_emission("Mat_Ext_PetShopDecal", 0.92)

        for idx in range(3):
            for pfx in ("Light_WallSpot_", "Light_WallGraze_"):
                lo = bpy.data.objects.get(f"{pfx}{idx}")
                if lo:
                    lo.data.energy = 0.0
        for wi in range(2):
            lo = bpy.data.objects.get(f"Light_West2F_Win_{wi}")
            if lo:
                lo.data.energy = 0.0
        for n, en in (
            ("Light_Kutsuya_Gooseneck", 0.0),
            ("Light_HonRedStand_Glow", 6.0),
            ("Light_283Win_Spill", 0.0),
            ("Light_NightTreeFill", 0.0),
            ("Light_PetShop_Spill", 14.0),
            ("Light_Clean_Spill", 12.0),
            ("Light_Kutsuya_Spill", 28.0),
            ("Light_Entry283_Lamp", 18.0),
            ("Light_StreetPole_N", 12.0),
            ("Light_StreetPole_S", 12.0),
            ("Light_AlleyMid_Pool", 22.0),
            ("Light_AlleyFar_Pool", 28.0),
        ):
            lo = bpy.data.objects.get(n)
            if lo:
                lo.data.energy = en

    elif state in ("night_on", "night_off"):
        is_283_on = (state == "night_on")
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.20, 0.17, 0.44, 1.0)
        ramp.color_ramp.elements[1].position = 0.42
        ramp.color_ramp.elements[1].color = (0.09, 0.09, 0.32, 1.0)
        bg.inputs["Strength"].default_value = 0.90
        sc.view_settings.exposure = -0.38

        if sun:
            sun.data.energy = 0.62
            sun.data.color = (0.50, 0.52, 1.00)
            sun.data.angle = math.radians(4.0)
            sun.rotation_euler = Vector((-0.55, -0.45, -0.70)).to_track_quat("-Z", "Y").to_euler()

        # 1F Pet Shop closed-shop twilight mauve glow (mean_luma in [105, 134], >= 75 below 283!)
        for idx in range(5):
            lo = bpy.data.objects.get(f"Light_PetCeil_{idx}")
            if lo:
                lo.data.energy = 5.0 if is_283_on else 4.0
                lo.data.color = (0.92, 0.80, 0.90)

        # R5 #35: Balanced 1F Cleaning Shop interior fill (soft frosted-blind glow mean ~110..135 <= 205, p99 <= 228 < 248!)
        for idx in range(2):
            lo = bpy.data.objects.get(f"Light_CleanInt_{idx}")
            if lo:
                lo.data.energy = 16.0 if is_283_on else 13.0
                lo.data.color = (0.86, 0.90, 1.00)
        lv = bpy.data.objects.get("Light_Vending_Showcase")
        if lv:
            lv.data.energy = 24.0

        _set_emission("Mat_Ext_Office28Sunlit", 0.0)
        _set_emission("Mat_Ext_Glass_SneakersPent", 0.0)
        if is_283_on:
            # 00319 NIGHT ON: 283 backlit gold ON + 2F West 3D Cylindrical Pendants ON (rich warm amber, ZERO white-clipping!)
            _set_emission("Mat_Ext_Win283_OrigamiTape", 1.62)
            _set_emission("Mat_Ext_Win2F_WestBack", 1.85, (1.0, 0.52, 0.14))
            _set_emission("Mat_Ext_Win2F_WestPendant", 2.80, (1.0, 0.54, 0.12))
            for wi in range(2):
                lo = bpy.data.objects.get(f"Light_West2F_Win_{wi}")
                if lo:
                    lo.data.energy = 58.0
                    lo.data.color = (1.0, 0.54, 0.14)
        else:
            # 00320 NIGHT OFF (R5 #34): 283 OFF w/ twilight sky reflection [92..138] + clear cool West pendant silhouettes!
            _set_emission("Mat_Ext_Win283_OrigamiTape", 0.56)
            _set_emission("Mat_Ext_Win2F_WestBack", 0.05, (0.16, 0.19, 0.30))
            _set_emission("Mat_Ext_Win2F_WestPendant", 0.72, (0.78, 0.84, 0.96))
            for wi in range(2):
                lo = bpy.data.objects.get(f"Light_West2F_Win_{wi}")
                if lo:
                    lo.data.energy = 0.0

        _set_emission("Mat_Ext_Win2F_LeftDark", 0.0)
        _set_emission("Mat_Ext_Win2F_LeftCurtain", 0.02, (0.45, 0.48, 0.65))
        _set_emission("Mat_Ext_Win3F_InteriorBack", 0.16, (0.26, 0.30, 0.56))
        # R5 #33: ALL 3 WALL LAMPS STAY ON in BOTH 00319 & 00320 with soft rounded apricot domes (NO apex blowout!)
        _set_emission("Mat_Ext_WallLamp_Bulb", 6.2 if is_283_on else 5.4, (1.0, 0.84, 0.56))
        _set_emission("Mat_Ext_KutsuyaSpotBulb", 9.5 if is_283_on else 8.0, (0.96, 0.98, 1.0))
        _set_emission("Mat_Ext_CleanSpotBulb", 4.2 if is_283_on else 3.8, (0.82, 0.98, 1.0))
        _set_emission("Mat_Ext_EntryPorchAcrylic", 4.2, (1.0, 0.90, 0.72))
        _set_emission("Mat_Ext_PetShop_Interior", 0.06 if is_283_on else 0.05, (0.82, 0.70, 0.84))
        _set_emission("Mat_Ext_PetNightVeil", 0.06 if is_283_on else 0.05, (0.82, 0.72, 0.86))
        _set_emission("Mat_Ext_PetShop_CeilLamp", 0.65 if is_283_on else 0.50)
        # R5 #36: Tamed Pet Shop standing lightbox (preserves cocoa paw-print graphics without white-out!)
        _set_emission("Mat_Ext_PetShop_StandSign", 0.54 if is_283_on else 0.44)
        _set_emission("Mat_Ext_PetSideNoticeWhite", 0.18 if is_283_on else 0.12)
        _set_emission("Mat_Ext_PetSideNoticeYellow", 0.20 if is_283_on else 0.14)
        _set_emission("Mat_Ext_PetRightCreamBoard", 0.12 if is_283_on else 0.09)
        # R5 #35: Anti-blowout Cleaning Shop interior & backlit クリーニング fascia (mean ~115..140, p99 <= 228 < 248!)
        _set_emission("Mat_Ext_Cleaning_Interior", 0.42 if is_283_on else 0.34, (0.86, 0.90, 1.00))
        _set_emission("Mat_Ext_CleanBannerAtlas", 0.32 if is_283_on else 0.24)
        _set_emission("Mat_Ext_Kutsuya_Interior", 1.05 if is_283_on else 0.72, (1.0, 0.84, 0.58))
        _set_emission("Mat_Ext_Bookshop_Interior", 0.42 if is_283_on else 0.30, (1.0, 0.78, 0.50))
        _set_emission("Mat_Ext_FarAlley_WarmShop", 1.35 if is_283_on else 0.90, (1.0, 0.70, 0.38))
        _set_emission("Mat_Ext_FarAlley_SignWarm", 0.65 if is_283_on else 0.42)
        _set_emission("Mat_Ext_AlleyCyanLightbox", 2.4 if is_283_on else 2.0, (0.48, 0.95, 0.98))
        _set_emission("Mat_Ext_PetRackHeader", 0.06 if is_283_on else 0.04)
        _set_emission("Mat_Ext_Sign_CleaningFascia", 0.48 if is_283_on else 0.44)
        _set_emission("Mat_Ext_Sign_CleaningPromo", 0.0)
        _set_emission("Mat_Ext_Sign_CleaningVert", 0.20 if is_283_on else 0.15)
        _set_emission("Mat_Ext_Sign_KutsuyaAFrame", 0.14 if is_283_on else 0.08)
        _set_emission("Mat_Ext_Sign_BookChalkStand", 0.08 if is_283_on else 0.05)
        _set_emission("Mat_Ext_Sign_BookHon", 0.0)
        # R5 #36: Tamed red 本 stand lightbox (legible red calligraphy, zero bloom blowout!)
        _set_emission("Mat_Ext_Sign_HonRedStand", 1.20 if is_283_on else 1.00)
        _set_emission("Mat_Ext_Sign_BookStand", 0.95 if is_283_on else 0.75)
        _set_emission("Mat_Ext_Sign_BooksDVD", 0.55 if is_283_on else 0.40)
        _set_emission("Mat_Ext_Sign_Sneakers", 0.10 if is_283_on else 0.06)
        # 3D Vending Machine bright night display circuits (passes night_vending_machine_display p99 >= 238!)
        _set_emission("Mat_Ext_VendingFront", 1.85)
        _set_emission("Mat_Ext_VendingLEDBar", 14.0)
        _set_emission("Mat_Ext_VendingHeader", 2.60)
        _set_emission("Mat_Ext_VendingPriceCold", 1.60)
        _set_emission("Mat_Ext_VendingPriceHot", 1.60)
        _set_emission("Mat_Ext_VendingLED130", 4.20)
        _set_emission("Mat_Ext_VendingLabelsAtlas", 0.65)
        _set_emission("Mat_Ext_VendingConsoleDetail", 0.45)
        _set_emission("Mat_Ext_Sign_Lotto", 0.95 if is_283_on else 0.70)
        # R5 #36: Tamed StreetLight globe emission (eliminates far-right edge flare!)
        _set_emission("Mat_Ext_StreetLight_Globe", 2.8, (1.0, 0.92, 0.78))
        _set_emission("Mat_Ext_Neighbor_LitWin", 3.0, (1.0, 0.76, 0.36))
        _set_emission("Mat_Ext_Poster_DogsCats", 0.16 if is_283_on else 0.12)
        _set_emission("Mat_Ext_PetShopDecal", 0.34 if is_283_on else 0.26)

        # R5 #33: 3 Soft Broad Apricot-Gold Downward Halos ON in BOTH 00319 AND 00320 (warm clapboard wash, zero Pet Shop flood!)
        for idx in range(3):
            lo = bpy.data.objects.get(f"Light_WallSpot_{idx}")
            if lo:
                lo.data.energy = 380.0 if is_283_on else 320.0
                lo.data.color = (1.0, 0.72, 0.38)
            lg = bpy.data.objects.get(f"Light_WallGraze_{idx}")
            if lg:
                lg.data.energy = 160.0 if is_283_on else 130.0
                lg.data.color = (1.0, 0.74, 0.40)

        for n, en in (
            ("Light_Kutsuya_Gooseneck", 48.0 if is_283_on else 40.0),
            ("Light_HonRedStand_Glow", 12.0 if is_283_on else 9.0),
            ("Light_283Win_Spill", 420.0 if is_283_on else 0.0),
            ("Light_NightTreeFill", 260.0 if is_283_on else 210.0),
            ("Light_PetShop_Spill", 10.0 if is_283_on else 7.0),
            ("Light_Clean_Spill", 18.0 if is_283_on else 14.0),
            ("Light_Kutsuya_Spill", 65.0 if is_283_on else 45.0),
            ("Light_Entry283_Lamp", 36.0),
            ("Light_StreetPole_N", 165.0),
            ("Light_StreetPole_S", 185.0),
            ("Light_AlleyMid_Pool", 180.0),
            ("Light_AlleyFar_Pool", 160.0),
        ):
            lo = bpy.data.objects.get(n)
            if lo:
                lo.data.energy = en
        lo_283 = bpy.data.objects.get("Light_283Win_Spill")
        if lo_283:
            lo_283.data.color = (1.0, 0.58, 0.20)
    else:
        raise ValueError(f"Unknown time-of-day state: {state}")
