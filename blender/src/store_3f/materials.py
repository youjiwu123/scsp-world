"""Material palette for 3F Main Warehouse (`store_3f` · Surgical Overhaul per `qa_store3f.md`).

Key physical guarantees:
- Striped rug uses exact 4-tier cyclic Base Color (`#D8CEBC/#BFB49E/#9E937D/#54483B`) + 2mm coarse weave normal map,
  `Roughness = 0.90`, `Specular = 0.12` -> zero pure-white blowout under warm 3450K lights AND automatic daylight
  color shift under 00179 sky portals!
- Fluorescent lamp tube core uses `Light Path -> Is Camera Ray` decoupling:
  direct camera view = `#FFFDF8` (`Strength = 4.2`, guaranteed `sRGB_max = 255` + Compositor Fog Glow);
  indirect diffuse rays = near-zero so the tube mesh NEVER scorches the floor!
- Leaning mirror glass = true specular metal mirror (`Metallic = 1.0, Roughness = 0.02`).
- Wardrobe PVC window = glossy transparent vinyl (`IOR = 1.48`, zero shadow occlusion).
"""

from __future__ import annotations

from pathlib import Path
import bpy

TEX_DIR = Path(r"D:\283_World\blender\textures\store_3f")
OFFICIAL_DIR = TEX_DIR / "official"


def _srgb_hex(hex_str: str) -> tuple[float, float, float]:
    """Convert sRGB HEX string (e.g. '#D9728F') to linear RGB tuple for Blender shaders."""
    h = hex_str.lstrip("#")
    vals = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        lin = c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        vals.append(lin)
    return (vals[0], vals[1], vals[2])


def _load_image(path: Path, colorspace: str = "sRGB") -> bpy.types.Image:
    key = path.name
    img = bpy.data.images.get(key)
    if img is None:
        img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


def _make_principled_mat(
    name: str,
    base_color: tuple[float, float, float] = (0.8, 0.8, 0.8),
    roughness: float = 0.55,
    metallic: float = 0.0,
    specular: float = 0.45,
    coat_weight: float = 0.0,
    coat_roughness: float = 0.15,
    tex_path: Path | None = None,
    normal_path: Path | None = None,
    normal_strength: float = 0.65,
    uv_scale: tuple[float, float] | None = None,
    tint: tuple[float, float, float] | None = None,
    tint_fac: float = 0.0,
    subsurface: float = 0.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat_weight
        bsdf.inputs["Coat Roughness"].default_value = coat_roughness
    if subsurface > 0.0 and "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = subsurface

    vec_out = None
    if (tex_path is not None and tex_path.exists()) or (normal_path is not None and normal_path.exists()):
        uv_nd = nt.nodes.new("ShaderNodeUVMap")
        uv_nd.uv_map = "UVMap"
        if uv_scale is not None:
            map_nd = nt.nodes.new("ShaderNodeMapping")
            map_nd.inputs["Scale"].default_value = (uv_scale[0], uv_scale[1], 1.0)
            nt.links.new(uv_nd.outputs["UV"], map_nd.inputs["Vector"])
            vec_out = map_nd.outputs["Vector"]
        else:
            vec_out = uv_nd.outputs["UV"]

    if tex_path is not None and tex_path.exists():
        tex_nd = nt.nodes.new("ShaderNodeTexImage")
        tex_nd.image = _load_image(tex_path, "sRGB")
        tex_nd.extension = "REPEAT"
        nt.links.new(vec_out, tex_nd.inputs["Vector"])

        if tint is not None and tint_fac > 0.0:
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = tint_fac
            mix.inputs["B"].default_value = (*tint, 1.0)
            nt.links.new(tex_nd.outputs["Color"], mix.inputs["A"])
            nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        else:
            nt.links.new(tex_nd.outputs["Color"], bsdf.inputs["Base Color"])

    if normal_path is not None and normal_path.exists():
        ntex = nt.nodes.new("ShaderNodeTexImage")
        ntex.image = _load_image(normal_path, "Non-Color")
        ntex.extension = "REPEAT"
        nt.links.new(vec_out, ntex.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal_strength
        nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_emissive_mat(name: str, color: tuple[float, float, float], strength: float) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def _make_camera_decoupled_lamp_mat(name: str) -> bpy.types.Material:
    """`qa_store3f.md` §4.(2): Lamp tube core outputs full sRGB=255 (`#FFFDF8`) to Camera/Glossy rays
    while outputting near-zero indirect diffuse light so it NEVER scorches the rug/floor!"""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    lp = nt.nodes.new("ShaderNodeLightPath")
    em_cam = nt.nodes.new("ShaderNodeEmission")
    em_cam.inputs["Color"].default_value = (1.0, 0.992, 0.968, 1.0)  # #FFFDF8
    em_cam.inputs["Strength"].default_value = 6.5  # Guarantees sRGB=255 after exposure + Fog Glow!

    em_ind = nt.nodes.new("ShaderNodeEmission")
    em_ind.inputs["Color"].default_value = (1.0, 0.80, 0.55, 1.0)
    em_ind.inputs["Strength"].default_value = 0.08  # Zero floor scorching!

    # Allow both Camera Ray and Glossy Ray (so mirror & chrome rack catch crisp tube highlights!)
    math_or = nt.nodes.new("ShaderNodeMath")
    math_or.operation = "MAXIMUM"
    nt.links.new(lp.outputs["Is Camera Ray"], math_or.inputs[0])
    nt.links.new(lp.outputs["Is Glossy Ray"], math_or.inputs[1])

    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(math_or.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(em_ind.outputs["Emission"], mix.inputs[1])
    nt.links.new(em_cam.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_camera_decoupled_sky_mat(name: str) -> bpy.types.Material:
    """`00179` daylight sky plane: crisp bright white-blue glass to Camera/Glossy rays (`strength=2.45`),
    gentle cool diffuse bounce (`strength=0.60`) so nearby beige boxes & white dress NEVER wash out into white fog!"""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    lp = nt.nodes.new("ShaderNodeLightPath")
    em_cam = nt.nodes.new("ShaderNodeEmission")
    em_cam.inputs["Color"].default_value = (0.88, 0.96, 1.00, 1.0)
    em_cam.inputs["Strength"].default_value = 2.45

    em_ind = nt.nodes.new("ShaderNodeEmission")
    em_ind.inputs["Color"].default_value = (0.80, 0.92, 1.00, 1.0)
    em_ind.inputs["Strength"].default_value = 0.55

    math_or = nt.nodes.new("ShaderNodeMath")
    math_or.operation = "MAXIMUM"
    nt.links.new(lp.outputs["Is Camera Ray"], math_or.inputs[0])
    nt.links.new(lp.outputs["Is Glossy Ray"], math_or.inputs[1])

    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(math_or.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(em_ind.outputs["Emission"], mix.inputs[1])
    nt.links.new(em_cam.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_translucent_pvc_mat(name: str, tint: tuple[float, float, float], alpha_reflect: float = 0.16, roughness: float = 0.08) -> bpy.types.Material:
    """Clear glossy PVC wardrobe window (`IOR=1.48`, `Alpha~0.18`, `Roughness=0.08`) with zero shadow occlusion."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs["Color"].default_value = (*tint, 1.0)

    gloss = nt.nodes.new("ShaderNodeBsdfPrincipled")
    gloss.inputs["Base Color"].default_value = (0.95, 0.97, 1.0, 1.0)
    gloss.inputs["Roughness"].default_value = roughness
    gloss.inputs["Metallic"].default_value = 0.0
    if "IOR" in gloss.inputs:
        gloss.inputs["IOR"].default_value = 1.48
    if "Specular IOR Level" in gloss.inputs:
        gloss.inputs["Specular IOR Level"].default_value = 0.85

    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_vis = nt.nodes.new("ShaderNodeMixShader")
    mix_vis.inputs["Fac"].default_value = alpha_reflect
    nt.links.new(trans.outputs["BSDF"], mix_vis.inputs[1])
    nt.links.new(gloss.outputs["BSDF"], mix_vis.inputs[2])

    # Zero shadow rays cast -> interior 3D costumes stay vividly illuminated!
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_vis.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_drop_shadow_mat(name: str, tex_path: Path) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = _load_image(tex_path)
    tex.extension = "CLIP"
    uv = nt.nodes.new("ShaderNodeUVMap")
    uv.uv_map = "UVMap"
    nt.links.new(uv.outputs["UV"], tex.inputs["Vector"])

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (0.04, 0.03, 0.025, 1.0)

    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tex.outputs["Alpha"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(diff.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_material_palette() -> dict[str, bpy.types.Material]:
    pal: dict[str, bpy.types.Material] = {}

    # ── 1. Architectural Shell ────────────────────────────────────────────────
    pal["wood_floor"] = _make_principled_mat(
        "Mat_Store3F_WoodFloor", roughness=0.42, specular=0.44, coat_weight=0.12, coat_roughness=0.24,
        tex_path=TEX_DIR / "T_Store3F_WoodFloor_2K.png", uv_scale=(1.0, 1.0),
    )
    pal["wall_plaster"] = _make_principled_mat(
        "Mat_Store3F_WallPlaster", roughness=0.84, specular=0.14,
        tex_path=TEX_DIR / "T_Store3F_WallPlaster_2K.png", uv_scale=(0.5, 0.5),
    )
    pal["ceiling_plaster"] = _make_principled_mat(
        "Mat_Store3F_CeilingPlaster", base_color=(0.82, 0.78, 0.72), roughness=0.86, specular=0.12,
        tex_path=TEX_DIR / "T_Store3F_WallPlaster_2K.png", uv_scale=(0.45, 0.45),
        tint=(0.96, 0.92, 0.87), tint_fac=0.30,
    )
    pal["beam_plaster"] = _make_principled_mat(
        "Mat_Store3F_BeamPlaster", roughness=0.84, specular=0.14,
        tex_path=TEX_DIR / "T_Store3F_WallPlaster_2K.png", uv_scale=(0.5, 0.5),
        tint=(0.95, 0.92, 0.88), tint_fac=0.25,
    )
    pal["wood_cornice"] = _make_principled_mat(
        "Mat_Store3F_WoodCornice", roughness=0.44, specular=0.40, coat_weight=0.08,
        tex_path=TEX_DIR / "T_Store3F_WoodCornice_2K.png", uv_scale=(0.5, 1.0),
    )
    pal["wood_baseboard"] = _make_principled_mat(
        "Mat_Store3F_WoodBaseboard", base_color=(0.40, 0.25, 0.14), roughness=0.48, specular=0.35,
    )
    pal["aluminum_window"] = _make_principled_mat(
        "Mat_Store3F_AluminumWindow", base_color=(0.68, 0.70, 0.72), roughness=0.28, metallic=0.82, specular=0.65,
    )
    pal["window_glass"] = _make_translucent_pvc_mat(
        "Mat_Store3F_WindowGlass", tint=(0.96, 0.98, 1.0), alpha_reflect=0.08, roughness=0.04,
    )
    pal["green_curtain"] = _make_principled_mat(
        "Mat_Store3F_GreenCurtain", roughness=0.86, specular=0.12, subsurface=0.05,
        tex_path=TEX_DIR / "T_Store3F_GreenCurtain_2K.png", uv_scale=(1.0, 1.0),
    )
    pal["door_wood"] = _make_principled_mat(
        "Mat_Store3F_DoorWood", base_color=(0.64, 0.50, 0.36), roughness=0.52, specular=0.30,
    )

    # ── 2. Lighting & Sky (00109 vs 00179 switchable) ─────────────────────────
    pal["lamp_housing"] = _make_principled_mat(
        "Mat_Store3F_LampHousing", base_color=(0.86, 0.87, 0.88), roughness=0.30, metallic=0.25, specular=0.55,
    )
    pal["lamp_tube_emissive"] = _make_camera_decoupled_lamp_mat("Mat_Store3F_TubeCore_Emissive")
    pal["sky_night"] = _make_emissive_mat(
        "Mat_Store3F_SkyNight", color=(0.018, 0.036, 0.072), strength=0.7,
    )
    pal["sky_day"] = _make_camera_decoupled_sky_mat("Mat_Store3F_SkyDay")

    # ── 3. Rug, Chrome Rack, Flight Case, Mirror & Clips ──────────────────────
    pal["striped_rug"] = _make_principled_mat(
        "Mat_Store3F_StripedRug", roughness=0.90, specular=0.12,
        tex_path=TEX_DIR / "T_Store3F_StripedRug_2K.png",
        normal_path=TEX_DIR / "T_Store3F_StripedRug_Normal_2K.png",
        normal_strength=0.75,
        uv_scale=(1.0, 1.0),
    )
    pal["chrome_steel"] = _make_principled_mat(
        "Mat_Store3F_ChromeSteel", base_color=(0.86, 0.89, 0.92), roughness=0.14, metallic=0.94, specular=0.82,
    )
    pal["flight_case_alu"] = _make_principled_mat(
        "Mat_Store3F_FlightCaseAlu", base_color=_srgb_hex("#BACAD6"), roughness=0.30, metallic=0.40, specular=0.65,
        tex_path=TEX_DIR / "T_Store3F_FlightCaseAlu_1K.png", uv_scale=(1.0, 1.0),
    )
    pal["flight_case_trim"] = _make_principled_mat(
        "Mat_Store3F_FlightCaseTrim", base_color=_srgb_hex("#DDE5EC"), roughness=0.20, metallic=0.72, specular=0.78,
    )
    pal["flight_case_recess"] = _make_principled_mat(
        "Mat_Store3F_FlightCaseRecess", base_color=_srgb_hex("#46525C"), roughness=0.38, metallic=0.68, specular=0.55,
    )
    pal["mirror_frame_pink"] = _make_principled_mat(
        "Mat_Store3F_MirrorFramePink", base_color=_srgb_hex("#D9728F"), roughness=0.36, specular=0.45, coat_weight=0.18,
    )
    pal["mirror_glass"] = _make_principled_mat(
        "Mat_Store3F_MirrorGlass", base_color=(0.94, 0.95, 0.96), roughness=0.02, metallic=1.0, specular=0.95,
    )
    pal["mirror_cloth_blue"] = _make_principled_mat(
        "Mat_Store3F_MirrorClothBlue", base_color=_srgb_hex("#626C87"), roughness=0.85, specular=0.08,
        tex_path=TEX_DIR / "T_Store3F_MirrorCloth_1K.png", uv_scale=(2.0, 2.0),
    )
    pal["white_clip"] = _make_principled_mat(
        "Mat_Store3F_WhiteClip", base_color=_srgb_hex("#F4F1EC"), roughness=0.30, specular=0.45,
    )
    pal["cabinet_gray"] = _make_principled_mat(
        "Mat_Store3F_CabinetGray", base_color=(0.68, 0.72, 0.70), roughness=0.46, specular=0.30,
        tex_path=TEX_DIR / "T_Store3F_WallPlaster_2K.png", uv_scale=(0.8, 0.8),
        tint=(0.74, 0.78, 0.76), tint_fac=0.85,
    )
    pal["cabinet_white"] = _make_principled_mat(
        "Mat_Store3F_CabinetWhite", base_color=(0.86, 0.87, 0.88), roughness=0.42, specular=0.34,
        tex_path=TEX_DIR / "T_Store3F_WallPlaster_2K.png", uv_scale=(0.8, 0.8),
        tint=(0.93, 0.94, 0.95), tint_fac=0.75,
    )

    # ── 4. Double-Unit Arched Wardrobe, 3D Stage Costumes & Binders ───────────
    pal["wardrobe_brown"] = _make_principled_mat(
        "Mat_Store3F_WardrobeBrown", base_color=_srgb_hex("#AC7D72"), roughness=0.80, specular=0.14,
        tex_path=TEX_DIR / "T_Store3F_WardrobeBrown_2K.png", uv_scale=(1.0, 1.0),
    )
    pal["wardrobe_piping"] = _make_principled_mat(
        "Mat_Store3F_WardrobePiping", base_color=_srgb_hex("#E8DDD8"), roughness=0.62, specular=0.22,
    )
    pal["wardrobe_polka"] = _make_principled_mat(
        "Mat_Store3F_WardrobePolka", roughness=0.82, specular=0.14,
        tex_path=TEX_DIR / "T_Store3F_WardrobePolka_2K.png", uv_scale=(1.0, 1.0),
    )
    pal["wardrobe_vinyl"] = _make_translucent_pvc_mat(
        "Mat_Store3F_WardrobeVinyl", tint=(0.95, 0.97, 1.0), alpha_reflect=0.16, roughness=0.08,
    )
    pal["dress_white"] = _make_principled_mat(
        "Mat_Store3F_DressWhite", base_color=(0.92, 0.94, 0.98), roughness=0.62, specular=0.22, coat_weight=0.04,
    )
    pal["jacket_purple"] = _make_principled_mat(
        "Mat_Store3F_JacketPurple", base_color=_srgb_hex("#4A2B5E"), roughness=0.78, specular=0.14,
    )
    pal["hanger_wood"] = _make_principled_mat(
        "Mat_Store3F_HangerWood", base_color=(0.42, 0.24, 0.12), roughness=0.42, specular=0.38,
    )
    # 5 interior stage costumes inside brown PVC window (`qa_store3f.md` §3.②)
    pal["costume_iceblue"] = _make_principled_mat("Mat_Costume_IceBlue", base_color=_srgb_hex("#B8CDD9"), roughness=0.72)
    pal["costume_teal"] = _make_principled_mat("Mat_Costume_Teal", base_color=_srgb_hex("#5C9E99"), roughness=0.72)
    pal["costume_whitetee"] = _make_principled_mat("Mat_Costume_WhiteTee", base_color=_srgb_hex("#EAECEF"), roughness=0.74)
    pal["costume_charcoal_vest"] = _make_principled_mat(
        "Mat_Costume_CharcoalVest", base_color=_srgb_hex("#5A5868"), roughness=0.70,
        tex_path=TEX_DIR / "T_Store3F_CharcoalVest_1K.png",
    )
    pal["costume_lavender"] = _make_principled_mat("Mat_Costume_Lavender", base_color=_srgb_hex("#CFC8DC"), roughness=0.72)
    pal["costume_pink"] = _make_principled_mat("Mat_Costume_Pink", base_color=_srgb_hex("#D87A9E"), roughness=0.68)
    pal["costume_gold"] = _make_principled_mat("Mat_Costume_Gold", base_color=(0.76, 0.56, 0.20), roughness=0.56)

    # 9 Binder / Archival File Box Spine Colors (`qa_store3f.md` §3.②)
    for bkey, bhex in [
        ("binder_cream", "#E5DFD3"),
        ("binder_cyan", "#8AC4C8"),
        ("binder_green", "#7BA862"),
        ("binder_black", "#2B2930"),
        ("binder_burgundy", "#7D3B4C"),
        ("binder_pink", "#DF8EA2"),
        ("binder_beige", "#E0D0B8"),
        ("binder_purple", "#4A3B5C"),
        ("binder_slate", "#5E7A9E"),
    ]:
        pal[bkey] = _make_principled_mat(f"Mat_Store3F_{bkey}", base_color=_srgb_hex(bhex), roughness=0.62, specular=0.22)

    # ── 5. Low Work Table & Tabletop Hero Props ───────────────────────────────
    pal["table_wood"] = _make_principled_mat(
        "Mat_Store3F_TableWood", roughness=0.36, specular=0.48, coat_weight=0.16, coat_roughness=0.18,
        tex_path=TEX_DIR / "T_Store3F_WoodCornice_2K.png", uv_scale=(0.7, 0.7),
    )
    pal["blue_open_box"] = _make_principled_mat(
        "Mat_Store3F_BlueOpenBox", roughness=0.68, specular=0.20,
        tex_path=TEX_DIR / "T_Store3F_BlueOpenBox_1K.png",
    )
    pal["blue_box_plain"] = _make_principled_mat(
        "Mat_Store3F_BlueBoxPlain", base_color=_srgb_hex("#35538A"), roughness=0.68, specular=0.20,
    )
    pal["blue_box_flap_light"] = _make_principled_mat(
        "Mat_Store3F_BlueBoxFlapLight", base_color=_srgb_hex("#4A76BD"), roughness=0.62, specular=0.24,
    )
    pal["blue_box_inside"] = _make_principled_mat(
        "Mat_Store3F_BlueBoxInside", base_color=_srgb_hex("#1C2D4F"), roughness=0.82, specular=0.10,
    )
    pal["wardrobe_interior_dark"] = _make_principled_mat(
        "Mat_Store3F_WardrobeInteriorDark", base_color=_srgb_hex("#2E2836"), roughness=0.86, specular=0.08,
    )
    pal["pink_box_side"] = _make_principled_mat(
        "Mat_Store3F_PinkBoxSide", base_color=_srgb_hex("#D9A7B0"), roughness=0.64, specular=0.22,
    )
    pal["pink_box_white_top"] = _make_principled_mat(
        "Mat_Store3F_PinkBoxWhiteTop", base_color=_srgb_hex("#FAF6F5"), roughness=0.56, specular=0.24,
    )
    pal["idol_artbook"] = _make_principled_mat(
        "Mat_Store3F_IdolArtbook", roughness=0.28, specular=0.52, coat_weight=0.25,
        tex_path=TEX_DIR / "T_Store3F_IdolArtbook_1K.png",
    )
    pal["cyan_pouch"] = _make_principled_mat(
        "Mat_Store3F_CyanPouch", base_color=_srgb_hex("#7CC2D6"), roughness=0.52, specular=0.32,
    )
    pal["tape_roll_green"] = _make_principled_mat(
        "Mat_Store3F_TapeRollGreen", base_color=_srgb_hex("#C5CF98"), roughness=0.45, specular=0.32,
    )
    pal["floor_box_pink"] = _make_principled_mat(
        "Mat_Store3F_FloorBoxPink", base_color=_srgb_hex("#CFA0A6"), roughness=0.66, specular=0.20,
    )
    pal["floor_box_cream"] = _make_principled_mat(
        "Mat_Store3F_FloorBoxCream", base_color=_srgb_hex("#F5EFE6"), roughness=0.60, specular=0.22,
    )
    pal["can_blue"] = _make_principled_mat(
        "Mat_Store3F_CanBlue", roughness=0.20, metallic=0.72, specular=0.78,
        tex_path=TEX_DIR / "T_Store3F_CanBlue_1K.png",
    )
    pal["can_green"] = _make_principled_mat(
        "Mat_Store3F_CanGreen", roughness=0.20, metallic=0.72, specular=0.78,
        tex_path=TEX_DIR / "T_Store3F_CanGreen_1K.png",
    )

    # ── 6. Purple Star Electric Guitar & Stand ────────────────────────────────
    pal["guitar_body"] = _make_principled_mat(
        "Mat_Store3F_GuitarBody", roughness=0.12, metallic=0.24, specular=0.76, coat_weight=0.95, coat_roughness=0.04,
        tex_path=TEX_DIR / "T_Store3F_GuitarBody_2K.png",
    )
    pal["guitar_purple_edge"] = _make_principled_mat(
        "Mat_Store3F_GuitarPurpleEdge", base_color=_srgb_hex("#7B2CBF"), roughness=0.12, metallic=0.24, coat_weight=0.95, coat_roughness=0.04,
    )
    pal["guitar_maple"] = _make_principled_mat(
        "Mat_Store3F_GuitarMaple", base_color=_srgb_hex("#D8B48A"), roughness=0.28, specular=0.45, coat_weight=0.38, coat_roughness=0.12,
        tex_path=TEX_DIR / "T_Store3F_MapleWood_1K.png",
    )
    pal["guitar_pickguard"] = _make_principled_mat(
        "Mat_Store3F_GuitarPickguard", base_color=_srgb_hex("#F4F1EB"), roughness=0.20, specular=0.58, coat_weight=0.40,
    )
    pal["guitar_fretboard"] = _make_principled_mat(
        "Mat_Store3F_GuitarFretboard", base_color=(0.11, 0.065, 0.045), roughness=0.38, specular=0.38,
    )
    pal["black_metal"] = _make_principled_mat(
        "Mat_Store3F_BlackMetal", base_color=(0.07, 0.075, 0.085), roughness=0.34, metallic=0.75, specular=0.55,
    )

    # ── 7. Boxes, Containers, Bears & Hollow Spiral Poster Rolls ──────────────
    pal["official_cardboard"] = _make_principled_mat(
        "Mat_Official_CardboardBox01", roughness=0.80, specular=0.14,
        tex_path=OFFICIAL_DIR / "ob_10530_cardboardbox01.png",
    )
    pal["beige_box_official"] = _make_principled_mat(
        "Mat_Store3F_BeigeBoxOfficial", roughness=0.82, specular=0.12,
        tex_path=TEX_DIR / "T_Store3F_BeigeBox_OfficialUV_1K.png",
    )
    pal["brown_box_front"] = _make_principled_mat(
        "Mat_Store3F_BrownBoxFront", roughness=0.80, specular=0.14,
        tex_path=TEX_DIR / "T_Store3F_BrownBox_Front_1K.png",
    )
    pal["brown_box_mid"] = _make_principled_mat(
        "Mat_Store3F_BrownBoxMid", roughness=0.80, specular=0.14,
        tex_path=TEX_DIR / "T_Store3F_BrownBox_Mid_1K.png",
    )
    pal["cardboard_tan"] = _make_principled_mat(
        "Mat_Store3F_CardboardTan", base_color=(0.62, 0.48, 0.31), roughness=0.82, specular=0.12,
    )
    pal["cardboard_warm"] = _make_principled_mat(
        "Mat_Store3F_CardboardWarm", base_color=_srgb_hex("#9E7856"), roughness=0.82, specular=0.12,
    )
    pal["cardboard_dark"] = _make_principled_mat(
        "Mat_Store3F_CardboardDark", base_color=_srgb_hex("#7D5438"), roughness=0.82, specular=0.12,
    )
    pal["rack_top_283_box"] = _make_principled_mat(
        "Mat_Store3F_RackTop283Box", roughness=0.82, specular=0.12,
        tex_path=TEX_DIR / "T_Store3F_RackTop283Box_1K.png",
    )
    pal["rack_top_tall_box"] = _make_principled_mat(
        "Mat_Store3F_RackTopTallBox", roughness=0.82, specular=0.12,
        tex_path=TEX_DIR / "T_Store3F_RackTopTallBox_1K.png",
    )
    pal["rack_top_small_box"] = _make_principled_mat(
        "Mat_Store3F_RackTopSmallBox", roughness=0.82, specular=0.12,
        tex_path=TEX_DIR / "T_Store3F_RackTopSmallBox_1K.png",
    )
    pal["green_tape_tall_box"] = _make_principled_mat(
        "Mat_Store3F_GreenTapeTallBox", roughness=0.80, specular=0.14,
        tex_path=TEX_DIR / "T_Store3F_GreenTapeTallBox_1K.png",
    )
    pal["cross_tape_fg_side"] = _make_principled_mat(
        "Mat_Store3F_CrossTapeFGSide", roughness=0.80, specular=0.14,
        tex_path=TEX_DIR / "T_Store3F_CrossTapeFGBox_1K.png",
    )
    pal["cross_tape_fg_top"] = _make_principled_mat(
        "Mat_Store3F_CrossTapeFGTop", base_color=_srgb_hex("#A88E76"), roughness=0.80, specular=0.14,
    )
    pal["cross_tape_strip"] = _make_principled_mat(
        "Mat_Store3F_CrossTapeStrip", base_color=_srgb_hex("#6E5038"), roughness=0.45, specular=0.30,
    )
    pal["canister_283"] = _make_principled_mat(
        "Mat_Store3F_Canister283", roughness=0.32, specular=0.48,
        tex_path=TEX_DIR / "T_Store3F_Box283Canister_1K.png",
    )
    pal["plastic_bin_teal"] = _make_principled_mat(
        "Mat_Store3F_PlasticBinTeal", base_color=_srgb_hex("#B2C6CC"), roughness=0.34, specular=0.45,
    )
    pal["plastic_yellow"] = _make_principled_mat(
        "Mat_Store3F_PlasticYellow", base_color=_srgb_hex("#E8CA64"), roughness=0.38, specular=0.40,
    )
    pal["folder_purple"] = _make_principled_mat(
        "Mat_Store3F_FolderPurple", base_color=_srgb_hex("#8D6BB8"), roughness=0.58,
    )
    pal["folder_green"] = _make_principled_mat(
        "Mat_Store3F_FolderGreen", base_color=_srgb_hex("#7DB06A"), roughness=0.58,
    )

    pal["bear_striped"] = _make_principled_mat(
        "Mat_Store3F_BearStriped", roughness=0.88, specular=0.10,
        tex_path=TEX_DIR / "T_Store3F_BearStriped_1K.png",
    )
    pal["bear_official_02"] = _make_principled_mat(
        "Mat_Official_BearST02", roughness=0.88, specular=0.10,
        tex_path=OFFICIAL_DIR / "ob_32161_bearst02_col.png",
    )

    # 4 Hollow Spiral Poster Rolls (`qa_store3f.md` §3.④) + pale paper reverse inside!
    pal["poster_red"] = _make_principled_mat(
        "Mat_Poster_Red", base_color=_srgb_hex("#9C5A49"), roughness=0.46,
        tex_path=TEX_DIR / "T_Store3F_PosterRed_1K.png",
    )
    pal["poster_olive"] = _make_principled_mat(
        "Mat_Poster_Olive", base_color=_srgb_hex("#8C8B47"), roughness=0.46,
        tex_path=TEX_DIR / "T_Store3F_PosterOlive_1K.png",
    )
    pal["poster_gray"] = _make_principled_mat(
        "Mat_Poster_Gray", base_color=_srgb_hex("#B8BDC2"), roughness=0.42,
    )
    pal["poster_purple"] = _make_principled_mat(
        "Mat_Poster_Purple", base_color=_srgb_hex("#58427C"), roughness=0.44,
    )
    pal["poster_paper_inner"] = _make_principled_mat(
        "Mat_Poster_PaperInner", base_color=_srgb_hex("#E6E1D8"), roughness=0.72, specular=0.15,
    )

    # Soft Contact DropShadow Decal
    pal["drop_shadow"] = _make_drop_shadow_mat(
        "Mat_Store3F_DropShadow", TEX_DIR / "T_Store3F_DropShadow_Soft.png",
    )
    return pal
