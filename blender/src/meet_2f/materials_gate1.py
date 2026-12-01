"""Gate 1 Soft Architectural Clay + Subtle Pastel Hue/Value Differentiation Palette.

Designed specifically for Cycles soft studio + skylight rendering so 2~5mm bevel speculars,
material boundaries, and spatial hierarchy read with crystal clarity without PIL fake textures.
"""

from __future__ import annotations
import bpy


def _get_or_new_mat(name: str) -> tuple[bpy.types.Material, bpy.types.NodeTree, bpy.types.Node]:
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (420, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (100, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf


def make_clay_mat(
    name: str,
    color: tuple[float, float, float],
    roughness: float = 0.55,
    metallic: float = 0.0,
    coat: float = 0.0,
    sheen: float = 0.0,
    emission: tuple[float, float, float] | None = None,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    mat, _nt, bsdf = _get_or_new_mat(name)
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = sheen
    if emission is not None and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def build_gate1_palette() -> dict[str, bpy.types.Material]:
    pal: dict[str, bpy.types.Material] = {}

    # 1. Room Shell
    pal["wall"] = make_clay_mat("Mat_G1_Wall", (0.76, 0.72, 0.64), roughness=0.78)
    pal["ceiling"] = make_clay_mat("Mat_G1_Ceiling", (0.85, 0.84, 0.82), roughness=0.82)
    pal["wood_trim"] = make_clay_mat("Mat_G1_WoodTrim", (0.46, 0.33, 0.21), roughness=0.46)
    pal["wood_oak_light"] = make_clay_mat("Mat_G1_OakLight", (0.58, 0.44, 0.30), roughness=0.48)
    pal["door_panel"] = make_clay_mat("Mat_G1_DoorPanel", (0.66, 0.55, 0.42), roughness=0.48)
    pal["blinds_silver"] = make_clay_mat(
        "Mat_G1_BlindsSilver", (0.56, 0.60, 0.65), roughness=0.34, metallic=0.32
    )
    pal["cord_white"] = make_clay_mat("Mat_G1_CordWhite", (0.38, 0.41, 0.45), roughness=0.58)
    pal["light_diffuser"] = make_clay_mat(
        "Mat_G1_LightDiffuser",
        (0.94, 0.93, 0.90),
        roughness=0.38,
        emission=(1.0, 0.97, 0.92),
        emission_strength=1.15,
    )

    # Procedural clean anime N-S wood plank floor (planks run along Y -> hit North wall at 90°, parallel 0° to East wall)
    floor_mat, nt, bsdf = _get_or_new_mat("Mat_G1_Floor")
    bsdf.inputs["Roughness"].default_value = 0.48
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-680, 0)
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.location = (-360, 0)
    # Brick X = along Y (plank length 1.35m), Brick Y = along X (plank width 0.125m)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-520, 0)
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    comb.location = (-440, -140)
    nt.links.new(tex_coord.outputs["Object"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Y"], comb.inputs["X"])
    nt.links.new(sep.outputs["X"], comb.inputs["Y"])
    nt.links.new(comb.outputs["Vector"], brick.inputs["Vector"])
    brick.offset = 0.5
    brick.squash = 1.0
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Mortar Size"].default_value = 0.004
    brick.inputs["Mortar Smooth"].default_value = 0.25
    brick.inputs["Bias"].default_value = 0.0
    brick.inputs["Brick Width"].default_value = 1.45
    brick.inputs["Row Height"].default_value = 0.125
    brick.inputs["Color1"].default_value = (0.66, 0.56, 0.44, 1.0)
    brick.inputs["Color2"].default_value = (0.61, 0.51, 0.39, 1.0)
    brick.inputs["Mortar"].default_value = (0.48, 0.39, 0.29, 1.0)
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    pal["floor"] = floor_mat

    # Transparent pane (strictly named without 'glass' in any opaque material)
    win_pane, nt_w, bsdf_w = _get_or_new_mat("Mat_G1_WinPaneTransp")
    bsdf_w.inputs["Base Color"].default_value = (0.90, 0.95, 1.0, 1.0)
    bsdf_w.inputs["Roughness"].default_value = 0.04
    bsdf_w.inputs["Alpha"].default_value = 0.10
    win_pane.use_backface_culling = False
    pal["win_pane"] = win_pane

    # 2. Custom & Official Movable Furniture
    pal["white_top"] = make_clay_mat("Mat_G1_WhiteTop", (0.86, 0.87, 0.89), roughness=0.28, coat=0.22)
    pal["seam_groove"] = make_clay_mat("Mat_G1_SeamGroove", (0.28, 0.31, 0.35), roughness=0.50)
    pal["ceramic_white"] = make_clay_mat("Mat_G1_CeramicWhite", (0.90, 0.91, 0.93), roughness=0.14, coat=0.48)
    pal["metal_grey"] = make_clay_mat("Mat_G1_MetalGrey", (0.36, 0.38, 0.42), roughness=0.38, metallic=0.30)
    pal["metal_silver"] = make_clay_mat("Mat_G1_MetalSilver", (0.60, 0.64, 0.68), roughness=0.30, metallic=0.48)
    pal["dark_metal"] = make_clay_mat("Mat_G1_DarkMetal", (0.042, 0.046, 0.054), roughness=0.36, metallic=0.32)
    # Rich deep navy blue-grey matching table_tv_zoom.jpg & 00623.jpg (~#2B395B in sRGB -> Linear ~(0.036, 0.058, 0.145))
    pal["chair_navy"] = make_clay_mat("Mat_G1_ChairNavy", (0.036, 0.058, 0.145), roughness=0.62, sheen=0.28)
    pal["partition_blue"] = make_clay_mat("Mat_G1_PartitionSkyBlue", (0.26, 0.42, 0.59), roughness=0.74, sheen=0.20)
    pal["foliage_green"] = make_clay_mat("Mat_G1_FoliageGreen", (0.24, 0.45, 0.22), roughness=0.48)
    pal["stem_green"] = make_clay_mat("Mat_G1_StemGreen", (0.34, 0.48, 0.25), roughness=0.54)
    pal["soil_dark"] = make_clay_mat("Mat_G1_SoilDark", (0.12, 0.09, 0.07), roughness=0.88)

    # Procedural ruled schedule paper / whiteboard surface
    paper_mat, nt_p, bsdf_p = _get_or_new_mat("Mat_G1_PaperCream")
    bsdf_p.inputs["Roughness"].default_value = 0.68
    tc_p = nt_p.nodes.new("ShaderNodeTexCoord")
    tc_p.location = (-560, 0)
    wave_p = nt_p.nodes.new("ShaderNodeTexWave")
    wave_p.location = (-340, 0)
    wave_p.wave_type = "BANDS"
    wave_p.bands_direction = "Y"
    wave_p.inputs["Scale"].default_value = 18.0
    ramp_p = nt_p.nodes.new("ShaderNodeValToRGB")
    ramp_p.location = (-140, 0)
    ramp_p.color_ramp.elements[0].position = 0.85
    ramp_p.color_ramp.elements[0].color = (0.93, 0.93, 0.91, 1.0)
    ramp_p.color_ramp.elements[1].position = 0.95
    ramp_p.color_ramp.elements[1].color = (0.76, 0.78, 0.81, 1.0)
    nt_p.links.new(tc_p.outputs["UV"], wave_p.inputs["Vector"])
    nt_p.links.new(wave_p.outputs["Fac"], ramp_p.inputs["Fac"])
    nt_p.links.new(ramp_p.outputs["Color"], bsdf_p.inputs["Base Color"])
    pal["paper_cream"] = paper_mat

    pal["whiteboard_face"] = make_clay_mat("Mat_G1_WhiteboardFace", (0.94, 0.95, 0.96), roughness=0.18, coat=0.35)

    # Screen_283_VideoPlayer luminous matte white screen + deep charcoal 283 concentric emblem rings (matching f_060.png!)
    scr_mat, nt_s, bsdf_s = _get_or_new_mat("Mat_G1_ScreenCharcoal")
    bsdf_s.inputs["Roughness"].default_value = 0.36
    if "Coat Weight" in bsdf_s.inputs:
        bsdf_s.inputs["Coat Weight"].default_value = 0.12
    tc_s = nt_s.nodes.new("ShaderNodeTexCoord")
    tc_s.location = (-820, 0)
    sub_s = nt_s.nodes.new("ShaderNodeVectorMath")
    sub_s.operation = "SUBTRACT"
    sub_s.inputs[1].default_value = (0.5, 0.53, 0.0)
    sub_s.location = (-620, 0)
    mul_s = nt_s.nodes.new("ShaderNodeVectorMath")
    mul_s.operation = "MULTIPLY"
    mul_s.inputs[1].default_value = (1.535, 1.0, 0.0)
    mul_s.location = (-430, 0)
    len_s = nt_s.nodes.new("ShaderNodeVectorMath")
    len_s.operation = "LENGTH"
    len_s.location = (-250, 0)
    ramp_s = nt_s.nodes.new("ShaderNodeValToRGB")
    ramp_s.location = (-60, 120)
    ramp_s.color_ramp.interpolation = "CONSTANT"
    # Clean matte bright white screen field + deep charcoal 283 concentric circle badge & subtle grey outer arc ring!
    elts = ramp_s.color_ramp.elements
    elts[0].position = 0.0
    elts[0].color = (0.88, 0.89, 0.91, 1.0)      # clean white inner center
    elts[1].position = 0.095
    elts[1].color = (0.045, 0.050, 0.060, 1.0)   # central charcoal 283 glyph motif band
    e_mid = elts.new(0.185)
    e_mid.color = (0.88, 0.89, 0.91, 1.0)        # inner white gap
    e2 = elts.new(0.245)
    e2.color = (0.040, 0.045, 0.055, 1.0)        # crisp bold dark charcoal main 283 ring
    e3 = elts.new(0.272)
    e3.color = (0.88, 0.89, 0.91, 1.0)           # white gap
    e4 = elts.new(0.286)
    e4.color = (0.14, 0.16, 0.19, 1.0)           # crisp secondary fine ring
    e5 = elts.new(0.296)
    e5.color = (0.88, 0.89, 0.91, 1.0)           # white field
    e6 = elts.new(0.395)
    e6.color = (0.52, 0.55, 0.59, 1.0)           # outer light-grey broadcast decorative ring (f_060.png!)
    e7 = elts.new(0.418)
    e7.color = (0.88, 0.89, 0.91, 1.0)           # bright matte white screen background
    nt_s.links.new(tc_s.outputs["UV"], sub_s.inputs[0])
    nt_s.links.new(sub_s.outputs["Vector"], mul_s.inputs[0])
    nt_s.links.new(mul_s.outputs["Vector"], len_s.inputs[0])
    nt_s.links.new(len_s.outputs["Value"], ramp_s.inputs["Fac"])
    nt_s.links.new(ramp_s.outputs["Color"], bsdf_s.inputs["Base Color"])
    # Gentle self-illumination (0.18) so screen reads like an active matte white broadcast display without clipping
    nt_s.links.new(ramp_s.outputs["Color"], bsdf_s.inputs["Emission Color"])
    bsdf_s.inputs["Emission Strength"].default_value = 0.18
    pal["screen_charcoal"] = scr_mat
    pal["lcd_dark"] = make_clay_mat("Mat_G1_LcdDark", (0.05, 0.06, 0.07), roughness=0.22)

    # Subtle pastel accents for 00623 abstract frame, NW poster, files, and Kagamimochi
    pal["art_yellow"] = make_clay_mat("Mat_G1_ArtYellow", (0.84, 0.76, 0.34), roughness=0.62)
    pal["art_cyan"] = make_clay_mat("Mat_G1_ArtCyan", (0.36, 0.66, 0.70), roughness=0.62)
    pal["art_navy"] = make_clay_mat("Mat_G1_ArtNavy", (0.06, 0.11, 0.26), roughness=0.62)
    pal["poster_pastel"] = make_clay_mat("Mat_G1_PosterPastel", (0.72, 0.62, 0.76), roughness=0.58)
    pal["mochi_white"] = make_clay_mat("Mat_G1_MochiWhite", (0.91, 0.89, 0.84), roughness=0.52)
    pal["mikan_orange"] = make_clay_mat("Mat_G1_MikanOrange", (0.84, 0.34, 0.06), roughness=0.42)
    pal["coral_accent"] = make_clay_mat("Mat_G1_CoralAccent", (0.72, 0.22, 0.20), roughness=0.55)
    pal["binder_blue"] = make_clay_mat("Mat_G1_BinderBlue", (0.24, 0.35, 0.52), roughness=0.52)

    return pal
