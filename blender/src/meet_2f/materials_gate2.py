"""Gate 2.5 Anime Hand-Painted 2K/4K Materials + Official PRISM Prop Materials + Lightmap Hook.

All custom textures reside in `D:\\283_World\\blender\\textures\\meet_2f\\`.
All 8 official PRISM prop diffuse textures are loaded from `D:\\283_World\\blender\\textures\\meet_2f\\official\\`
(read-only copies from `D:\\prism_game\\01_3D_Models\\05_meshes\\`).
"""

from __future__ import annotations

from pathlib import Path
import bpy

TEX_DIR = Path(r"D:\283_World\blender\textures\meet_2f")
OFFICIAL_TEX_DIR = TEX_DIR / "official"


def _load_image(path: Path, colorspace: str = "sRGB") -> bpy.types.Image:
    abs_str = str(path.resolve())
    for img in bpy.data.images:
        if img.filepath and Path(bpy.path.abspath(img.filepath)).resolve() == path.resolve():
            img.colorspace_settings.name = colorspace
            img.reload()
            return img
    img = bpy.data.images.load(abs_str, check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


def _new_principled_mat(name: str) -> tuple[bpy.types.Material, bpy.types.NodeTree, bpy.types.Node]:
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (560, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (200, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf


def make_solid_mat(
    name: str,
    color: tuple[float, float, float],
    roughness: float = 0.55,
    metallic: float = 0.0,
    coat: float = 0.0,
    coat_roughness: float = 0.18,
    specular: float = 0.5,
    sheen: float = 0.0,
    subsurface: float = 0.0,
    emission: tuple[float, float, float] | None = None,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    mat, _nt, bsdf = _new_principled_mat(name)
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = coat_roughness
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = sheen
    if "Subsurface Weight" in bsdf.inputs and subsurface > 0.0:
        bsdf.inputs["Subsurface Weight"].default_value = subsurface
    if emission is not None and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def make_textured_mat(
    name: str,
    tex_path: Path,
    roughness: float = 0.55,
    metallic: float = 0.0,
    coat: float = 0.0,
    coat_roughness: float = 0.18,
    sheen: float = 0.0,
    use_alpha: bool = False,
    emission_strength: float = 0.0,
    uv_name: str = "UVMap",
    interpolation: str = "Linear",
) -> bpy.types.Material:
    mat, nt, bsdf = _new_principled_mat(name)
    uv_node = nt.nodes.new("ShaderNodeUVMap")
    uv_node.uv_map = uv_name
    uv_node.location = (-460, 0)

    tex_node = nt.nodes.new("ShaderNodeTexImage")
    tex_node.name = "BaseTex"
    tex_node.image = _load_image(tex_path, "sRGB")
    tex_node.interpolation = interpolation
    tex_node.location = (-200, 0)

    nt.links.new(uv_node.outputs["UV"], tex_node.inputs["Vector"])
    nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])

    if use_alpha:
        nt.links.new(tex_node.outputs["Alpha"], bsdf.inputs["Alpha"])
        mat.use_backface_culling = False

    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = coat_roughness
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = sheen
    if emission_strength > 0.0:
        nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def _make_radial_disc_light_mat(name: str) -> bpy.types.Material:
    """Frameless convex milky-white acrylic disc lamp shader: bright soft white center feathering smoothly at rim."""
    mat, nt, bsdf = _new_principled_mat(name)
    uv = nt.nodes.new("ShaderNodeUVMap")
    uv.uv_map = "UVMap"
    uv.location = (-680, 0)

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-480, 0)
    nt.links.new(uv.outputs["UV"], sep.inputs["Vector"])

    # UV.x stores normalized radial fraction [0=center .. 1=feathered outer rim]
    cr_col = nt.nodes.new("ShaderNodeValToRGB")
    cr_col.location = (-220, 140)
    cr_col.color_ramp.interpolation = "EASE"
    cr_col.color_ramp.elements[0].position = 0.0
    cr_col.color_ramp.elements[0].color = (1.0, 0.995, 0.985, 1.0)
    e_mid = cr_col.color_ramp.elements.new(0.76)
    e_mid.color = (0.955, 0.962, 0.988, 1.0)
    cr_col.color_ramp.elements[-1].position = 1.0
    cr_col.color_ramp.elements[-1].color = (0.835, 0.855, 0.905, 1.0)
    nt.links.new(sep.outputs["X"], cr_col.inputs["Fac"])

    # Smooth radial emission falloff (center bright warm-white -> feathered soft rim!)
    cr_str = nt.nodes.new("ShaderNodeValToRGB")
    cr_str.location = (-220, -120)
    cr_str.color_ramp.interpolation = "EASE"
    cr_str.color_ramp.elements[0].position = 0.0
    cr_str.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    e_sm = cr_str.color_ramp.elements.new(0.74)
    e_sm.color = (0.72, 0.72, 0.72, 1.0)
    cr_str.color_ramp.elements[-1].position = 1.0
    cr_str.color_ramp.elements[-1].color = (0.28, 0.28, 0.28, 1.0)
    nt.links.new(sep.outputs["X"], cr_str.inputs["Fac"])

    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 2.05
    mul.location = (20, -140)
    nt.links.new(cr_str.outputs["Color"], mul.inputs[0])

    nt.links.new(cr_col.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(cr_col.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(mul.outputs["Value"], bsdf.inputs["Emission Strength"])
    bsdf.inputs["Roughness"].default_value = 0.24
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.18
    return mat


def _make_chair_navy_gradient_mat(name: str) -> bpy.types.Material:
    """Anime vertical & shoulder-curvature royal-navy upholstery shader (bright cobalt top shoulder -> deep indigo base)."""
    mat, nt, bsdf = _new_principled_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-740, 120)
    sep_obj = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_obj.location = (-540, 120)
    nt.links.new(tc.outputs["Object"], sep_obj.inputs["Vector"])

    # Normalize local Z in [0.35 .. 0.92] -> [0 .. 1]
    map_z = nt.nodes.new("ShaderNodeMapRange")
    map_z.location = (-360, 140)
    map_z.inputs["From Min"].default_value = 0.36
    map_z.inputs["From Max"].default_value = 0.91
    map_z.clamp = True
    nt.links.new(sep_obj.outputs["Z"], map_z.inputs["Value"])

    # World Normal Z for top-shoulder soft skylight highlight
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-740, -120)
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-540, -120)
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    map_n = nt.nodes.new("ShaderNodeMapRange")
    map_n.location = (-360, -120)
    map_n.inputs["From Min"].default_value = -0.35
    map_n.inputs["From Max"].default_value = 0.95
    map_n.clamp = True
    nt.links.new(sep_n.outputs["Z"], map_n.inputs["Value"])

    # Blend 62% height gradient + 38% upward curvature normal
    mix_f = nt.nodes.new("ShaderNodeMix")
    mix_f.data_type = "FLOAT"
    mix_f.inputs["Factor"].default_value = 0.38
    mix_f.location = (-160, 40)
    nt.links.new(map_z.outputs["Result"], mix_f.inputs["A"])
    nt.links.new(map_n.outputs["Result"], mix_f.inputs["B"])

    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.location = (-10, 80)
    cr.color_ramp.interpolation = "EASE"
    cr.color_ramp.elements[0].position = 0.08
    cr.color_ramp.elements[0].color = (0.015, 0.030, 0.122, 1.0)   # deep velvety indigo-navy
    e_mid = cr.color_ramp.elements.new(0.58)
    e_mid.color = (0.034, 0.064, 0.215, 1.0)                       # rich royal navy
    cr.color_ramp.elements[-1].position = 0.96
    cr.color_ramp.elements[-1].color = (0.084, 0.138, 0.365, 1.0)  # anime shoulder cobalt sheen
    nt.links.new(mix_f.outputs["Result"], cr.inputs["Fac"])

    nt.links.new(cr.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.56
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.32
    return mat


def _make_vertex_color_foliage_mat(
    name: str,
    fallback_color: tuple[float, float, float] = (0.20, 0.48, 0.11),
    roughness: float = 0.38,
    subsurface: float = 0.26,
    coat: float = 0.10,
) -> bpy.types.Material:
    """Vertex-colored botanical foliage shader (deep emerald base -> sunlit translucent yellow-green tips!)."""
    mat, nt, bsdf = _new_principled_mat(name)
    vcol = nt.nodes.new("ShaderNodeVertexColor")
    vcol.layer_name = "Col"
    vcol.location = (-220, 80)
    nt.links.new(vcol.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = subsurface
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.015
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = 0.24
    return mat


def build_gate2_palette() -> dict[str, bpy.types.Material]:
    """Construct full Gate 2.5 anime-calibrated high-detail material library."""
    pal: dict[str, bpy.types.Material] = {}

    # 1. Room Shell Static Materials (bright luminous airy anime daylight calibrated to 00623 & f_015!)
    pal["floor"] = make_textured_mat(
        "Mat_G2_WoodFloor",
        TEX_DIR / "T_Meet2F_WoodFloor_2K.png",
        roughness=0.34,
        coat=0.18,
        coat_roughness=0.22,
        interpolation="Cubic",
    )
    pal["wall"] = make_solid_mat("Mat_G2_WallCream", (0.810, 0.770, 0.652), roughness=0.78)
    pal["ceiling"] = make_solid_mat("Mat_G2_Ceiling", (0.865, 0.848, 0.802), roughness=0.84)
    pal["wood_trim"] = make_solid_mat("Mat_G2_BaseboardOak", (0.295, 0.172, 0.088), roughness=0.44)
    pal["wood_oak_light"] = make_solid_mat("Mat_G2_OakLight", (0.585, 0.392, 0.212), roughness=0.42)
    pal["door_panel"] = make_solid_mat("Mat_G2_DoorPanel", (0.345, 0.200, 0.105), roughness=0.46)

    # Crisp luminous silver-white Venetian blinds + cords + translucent tilt wand + bright clear sky backplate!
    pal["blinds_silver"] = make_solid_mat(
        "Mat_G2_BlindsSilver", (0.545, 0.588, 0.642), roughness=0.32, metallic=0.22, specular=0.55
    )
    pal["cord_white"] = make_solid_mat("Mat_G2_CordWhite", (0.62, 0.66, 0.71), roughness=0.48)
    pal["wand_clear"] = make_solid_mat("Mat_G2_TiltWand", (0.84, 0.88, 0.92), roughness=0.16, coat=0.45)
    pal["sky_backplate"] = make_solid_mat(
        "Mat_G2_SkyBackplate",
        (0.90, 0.96, 1.0),
        roughness=1.0,
        emission=(0.88, 0.95, 1.0),
        emission_strength=1.95,
    )
    pal["light_diffuser"] = _make_radial_disc_light_mat("Mat_G2_LightDiffuser")

    # Clear window glass pane (ultra-light transparency so exterior sky & sun light pour cleanly!)
    win_pane, _ntw, bsdf_w = _new_principled_mat("Mat_G2_WinPaneTransp")
    bsdf_w.inputs["Base Color"].default_value = (0.94, 0.98, 1.0, 1.0)
    bsdf_w.inputs["Roughness"].default_value = 0.04
    bsdf_w.inputs["Alpha"].default_value = 0.05
    win_pane.use_backface_culling = False
    pal["win_pane"] = win_pane

    # 2. Custom Hand-Painted 2K Textured Furniture & Art Materials
    # Semi-matte frosted sky-blue PVC/polycarbonate plastic partition board (smooth diffused plastic sheen, zero cloth fuzz!)
    pal["partition_blue"] = make_textured_mat(
        "Mat_G2_PartitionSkyBlue",
        TEX_DIR / "T_Meet2F_BluePartition_2K.png",
        roughness=0.38,
        coat=0.10,
        coat_roughness=0.32,
        sheen=0.0,
    )
    pal["posters_atlas"] = make_textured_mat(
        "Mat_G2_PostersSchedules",
        TEX_DIR / "T_Meet2F_Posters_Schedules_2K.png",
        roughness=0.52,
    )
    pal["art_vibrant"] = make_textured_mat(
        "Mat_G2_ArtVibrant",
        TEX_DIR / "T_Meet2F_Posters_Schedules_2K.png",
        roughness=0.44,
        emission_strength=0.07,
    )
    pal["poster_glossy"] = make_textured_mat(
        "Mat_G2_PosterGlossy",
        TEX_DIR / "T_Meet2F_Posters_Schedules_2K.png",
        roughness=0.24,
        coat=0.28,
        coat_roughness=0.14,
    )
    pal["binder_spines"] = make_textured_mat(
        "Mat_G2_BinderSpines",
        TEX_DIR / "T_Meet2F_BinderSpines_2K.png",
        roughness=0.44,
    )

    # Screen_283: TRUE SELF-LUMINOUS ACTIVE BACKLIT LCD DISPLAY (outputs glowing sRGB ~244 pure white under -0.70 exposure,
    # keeping grey sweeping orbit arcs at sRGB ~183 and 283 emblem razor-sharp charcoal — NEVER shadowed or greyed out!)
    scr_mat = bpy.data.materials.get("Mat_G2_Screen283") or bpy.data.materials.new("Mat_G2_Screen283")
    scr_mat.use_nodes = True
    nt_s = scr_mat.node_tree
    nt_s.nodes.clear()
    out_s = nt_s.nodes.new("ShaderNodeOutputMaterial")
    out_s.location = (560, 0)
    uv_s = nt_s.nodes.new("ShaderNodeUVMap")
    uv_s.uv_map = "UVMap"
    uv_s.location = (-560, 0)
    tex_s = nt_s.nodes.new("ShaderNodeTexImage")
    tex_s.image = _load_image(TEX_DIR / "T_Meet2F_Screen283_2K.png", "sRGB")
    tex_s.location = (-320, 0)
    nt_s.links.new(uv_s.outputs["UV"], tex_s.inputs["Vector"])
    em_s = nt_s.nodes.new("ShaderNodeEmission")
    em_s.inputs["Strength"].default_value = 1.56
    em_s.location = (120, 60)
    nt_s.links.new(tex_s.outputs["Color"], em_s.inputs["Color"])
    nt_s.links.new(em_s.outputs["Emission"], out_s.inputs["Surface"])
    pal["screen_283"] = scr_mat

    # Soft movable furniture DropShadow contact decal (zero specular!)
    ds_mat = make_textured_mat(
        "Mat_G2_DropShadow",
        TEX_DIR / "T_Meet2F_DropShadow_Soft.png",
        roughness=1.0,
        use_alpha=True,
    )
    ds_bsdf = next(n for n in ds_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    if "Specular IOR Level" in ds_bsdf.inputs:
        ds_bsdf.inputs["Specular IOR Level"].default_value = 0.0
    pal["drop_shadow"] = ds_mat

    # 3. Custom Movable Furniture Solid & Gradient Materials
    # Conference tabletop with soft clearcoat reflection (mirrors sky blinds & table mini-plants!)
    pal["white_top"] = make_solid_mat(
        "Mat_G2_WhiteTop", (0.92, 0.93, 0.95), roughness=0.22, specular=0.58, coat=0.38, coat_roughness=0.16
    )
    pal["table_edge_grey"] = make_solid_mat("Mat_G2_TableEdgeGrey", (0.60, 0.63, 0.68), roughness=0.38)
    pal["grommet_bronze"] = make_solid_mat(
        "Mat_G2_GrommetBronze", (0.26, 0.20, 0.16), roughness=0.28, metallic=0.45, coat=0.14
    )
    pal["seam_groove"] = make_solid_mat("Mat_G2_SeamGroove", (0.28, 0.31, 0.36), roughness=0.52)
    pal["ceramic_white"] = make_solid_mat(
        "Mat_G2_CeramicWhite", (0.98, 0.99, 1.0), roughness=0.38, coat=0.22,
        emission=(0.96, 0.98, 1.0), emission_strength=0.16,
    )
    pal["metal_grey"] = make_solid_mat("Mat_G2_MetalGrey", (0.45, 0.47, 0.51), roughness=0.36, metallic=0.26)
    pal["metal_silver"] = make_solid_mat("Mat_G2_MetalSilver", (0.72, 0.75, 0.79), roughness=0.24, metallic=0.48)
    pal["chrome_magnet"] = make_solid_mat("Mat_G2_ChromeMagnet", (0.86, 0.88, 0.92), roughness=0.14, metallic=0.88)
    pal["dark_metal"] = make_solid_mat("Mat_G2_DarkMetal", (0.052, 0.056, 0.066), roughness=0.36, metallic=0.28)
    pal["paper_shadow"] = make_solid_mat("Mat_G2_PaperShadow", (0.24, 0.34, 0.46), roughness=0.92, specular=0.05)

    # White louvered cabinet soft blue-grey interior backing + crisp cool-white slats
    pal["cabinet_white"] = make_solid_mat("Mat_G2_CabinetWhite", (0.91, 0.93, 0.95), roughness=0.32, coat=0.12)
    pal["cabinet_louver_back"] = make_solid_mat("Mat_G2_CabinetLouverBack", (0.42, 0.49, 0.57), roughness=0.68)

    # Slanted file boxes & staggered paper sheets
    pal["kraft_box"] = make_solid_mat("Mat_G2_KraftBox", (0.44, 0.33, 0.23), roughness=0.72)
    pal["paper_white"] = make_solid_mat("Mat_G2_PaperWhite", (0.94, 0.94, 0.93), roughness=0.62)
    pal["paper_cream"] = make_solid_mat("Mat_G2_PaperCream", (0.90, 0.88, 0.81), roughness=0.66)
    pal["paper_iceblue"] = make_solid_mat("Mat_G2_PaperIceBlue", (0.76, 0.85, 0.93), roughness=0.58)
    pal["archive_box_grey"] = make_solid_mat("Mat_G2_ArchiveBoxGrey", (0.64, 0.67, 0.71), roughness=0.52)

    # Commercial Fan-Coil Unit under Window #3 (f_045 match!)
    pal["louver_top_silver"] = make_solid_mat(
        "Mat_G2_LouverTopSilver", (0.76, 0.78, 0.82), roughness=0.24, metallic=0.40, coat=0.16
    )
    pal["louver_body_grey"] = make_solid_mat(
        "Mat_G2_LouverBodyGrey", (0.56, 0.59, 0.64), roughness=0.34, metallic=0.30
    )
    pal["louver_plenum_dark"] = make_solid_mat("Mat_G2_LouverPlenumDark", (0.022, 0.026, 0.032), roughness=0.82)
    pal["louver_blade_white"] = make_solid_mat(
        "Mat_G2_LouverBladeWhite", (0.89, 0.91, 0.94), roughness=0.22, metallic=0.32, coat=0.14
    )

    # Swivel Chairs (anime royal-cobalt shoulder highlight -> deep indigo lumbar gradient!)
    pal["chair_navy"] = _make_chair_navy_gradient_mat("Mat_G2_ChairNavy")

    # Botanical Foliage Materials (vertex-colored emerald->yellow-green sunlit leaves!)
    pal["palm_foliage"] = _make_vertex_color_foliage_mat("Mat_G2_PalmFoliage", roughness=0.36, subsurface=0.28, coat=0.10)
    pal["foliage_green"] = _make_vertex_color_foliage_mat("Mat_G2_FoliageGreen", roughness=0.38, subsurface=0.22, coat=0.12)
    pal["stem_green"] = make_solid_mat("Mat_G2_StemGreen", (0.34, 0.52, 0.16), roughness=0.48)
    pal["soil_dark"] = make_solid_mat("Mat_G2_SoilDark", (0.14, 0.10, 0.07), roughness=0.88)
    pal["lcd_dark"] = make_solid_mat("Mat_G2_LcdDark", (0.05, 0.06, 0.08), roughness=0.22)
    pal["binder_blue"] = make_solid_mat("Mat_G2_BinderBlue", (0.48, 0.64, 0.82), roughness=0.46)

    # 4. Official D:\prism_game Original Diffuse Textured Materials (all 8 official props!)
    pal["official_tvstand"] = make_textured_mat(
        "Mat_G2_Official_TvStand",
        OFFICIAL_TEX_DIR / "ob_10310_tvstand.png",
        roughness=0.38,
        metallic=0.22,
    )
    # Default rolling whiteboard = CLEAN matte dry-erase white preserving official aluminum frame/tray/stand!
    pal["official_whiteboard"] = make_textured_mat(
        "Mat_G2_Official_WhiteBoard",
        TEX_DIR / "T_Meet2F_WhiteBoard_Clean_2K.png",
        roughness=0.26,
        coat=0.18,
    )
    # Preserve original W.I.N.G. graffiti material for in-game switching!
    wb_graf = make_textured_mat(
        "Mat_WhiteBoard_WingGraffiti",
        OFFICIAL_TEX_DIR / "ob_10351_whiteboardanime.png",
        roughness=0.24,
        coat=0.22,
    )
    wb_graf.use_fake_user = True
    pal["whiteboard_wing_graffiti"] = wb_graf

    pal["official_handycam"] = make_textured_mat(
        "Mat_G2_Official_Handycam",
        OFFICIAL_TEX_DIR / "ob_10300_handycam.png",
        roughness=0.32,
        metallic=0.28,
        coat=0.20,
    )
    pal["official_kagamimochi"] = make_textured_mat(
        "Mat_G2_Official_Kagamimochi",
        OFFICIAL_TEX_DIR / "ob_31730_kagamimochi.png",
        roughness=0.44,
        use_alpha=True,
    )
    pal["official_notepc"] = make_textured_mat(
        "Mat_G2_Official_NotePC",
        OFFICIAL_TEX_DIR / "ob_10550_notepc.png",
        roughness=0.30,
        metallic=0.30,
    )
    pal["official_tabletpc"] = make_textured_mat(
        "Mat_G2_Official_TabletPC",
        OFFICIAL_TEX_DIR / "ob_10370_tabletpc.png",
        roughness=0.30,
    )
    pal["official_file"] = make_textured_mat(
        "Mat_G2_Official_File",
        OFFICIAL_TEX_DIR / "ob_10612_file.png",
        roughness=0.50,
    )
    pal["official_binder"] = make_textured_mat(
        "Mat_G2_Official_Binder",
        OFFICIAL_TEX_DIR / "ob_30660_binder.png",
        roughness=0.46,
    )

    # Semi-transparent check overlay material for CheckSCSP_0010 joint floorplan proof
    chk_mat, _ntc, bsdf_c = _new_principled_mat("Mat_G2_CheckSCSP0010")
    bsdf_c.inputs["Base Color"].default_value = (0.30, 0.56, 0.85, 1.0)
    bsdf_c.inputs["Roughness"].default_value = 0.65
    bsdf_c.inputs["Alpha"].default_value = 0.42
    chk_mat.use_backface_culling = False
    pal["check_0010"] = chk_mat

    return pal


def attach_baked_lightmap_to_shell(
    pal: dict[str, bpy.types.Material],
    lightmap_path: Path,
    radiosity_strength: float = 0.24,
) -> None:
    """Wire baked empty-shell `T_Meet2F_Shell_Lightmap_2K.png` (UV1 `LightmapUV`) into static shell materials."""
    lm_img = _load_image(lightmap_path, "sRGB")
    for key in ("floor", "wall", "ceiling"):
        mat = pal[key]
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")

        for n in list(nt.nodes):
            if n.name.startswith("LM_"):
                nt.nodes.remove(n)

        uv1 = nt.nodes.new("ShaderNodeUVMap")
        uv1.name = "LM_UV1"
        uv1.uv_map = "LightmapUV"
        uv1.location = (-520, -280)

        lm_tex = nt.nodes.new("ShaderNodeTexImage")
        lm_tex.name = "LM_BakedTex"
        lm_tex.image = lm_img
        lm_tex.location = (-260, -280)
        nt.links.new(uv1.outputs["UV"], lm_tex.inputs["Vector"])

        mix_rad = nt.nodes.new("ShaderNodeMix")
        mix_rad.name = "LM_RadiosityMul"
        mix_rad.data_type = "RGBA"
        mix_rad.blend_type = "MULTIPLY"
        mix_rad.inputs["Factor"].default_value = 1.0
        mix_rad.location = (0, -240)

        if bsdf.inputs["Base Color"].is_linked:
            src_sock = bsdf.inputs["Base Color"].links[0].from_socket
            nt.links.new(src_sock, mix_rad.inputs["A"])
        else:
            mix_rad.inputs["A"].default_value = tuple(bsdf.inputs["Base Color"].default_value)
        nt.links.new(lm_tex.outputs["Color"], mix_rad.inputs["B"])

        nt.links.new(mix_rad.outputs["Result"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = radiosity_strength
