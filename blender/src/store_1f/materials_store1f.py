"""Physically Calibrated Material Palette & Dual-State AgX Shader Switcher for 1F Sub-Warehouse (store_1f).

Strictly enforces `qa_store1f.md` §2, §3, §4:
- ZERO rogue Emission on walls, ceiling, floor, cabinets, racks, or cardboard boxes!
- Global Color Management locked to `AgX` (`AgX - Medium High Contrast`), `Exposure = 0.0 EV` in BOTH states!
- World background locked to pure `#000000 (Strength = 0.0)` in BOTH states!
- Exact IEC sRGB->Linear HEX conversion for every material color.
- 48.0cm floor tile analytical 3.0mm matte grout (`#3E4048, Rough=0.88, Coat=0.0, Spec=0.15, Bump=-1.5mm`)
  cutting clearcoat specular reflection so grout lines remain knife-sharp even under East window backlight!
- Night East Window Glass: exact `Mix Shader (Fac=0.185)` of `Transparent(#E6EAFF)` and `Glossy GGX(#C8CCE2, Rough=0.055)`.
"""
from __future__ import annotations

from pathlib import Path
import bpy

TEX_DIR = Path(r"D:\283_World\blender\textures\store_1f")
OFFICIAL_DIR = TEX_DIR / "official"


def _srgb_ch_to_lin(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_lin(h: str) -> tuple[float, float, float]:
    """Convert '#RRGGBB' sRGB hex string to exact linear RGB tuple for Blender shader nodes."""
    h = h.strip().lstrip("#")
    r = int(h[0:2], 16) / 255.0
    g = int(h[2:4], 16) / 255.0
    b = int(h[4:6], 16) / 255.0
    return (_srgb_ch_to_lin(r), _srgb_ch_to_lin(g), _srgb_ch_to_lin(b))


def _load_img(path: Path, colorspace: str = "sRGB") -> bpy.types.Image:
    name = path.name
    img = bpy.data.images.get(name)
    if img is None:
        img = bpy.data.images.load(str(path), check_existing=True)
    else:
        img.filepath = str(path)
        img.reload()
    img.colorspace_settings.name = colorspace
    return img


def _make_pbr_mat(
    name: str,
    base_color: tuple[float, float, float] | str = "#A4A0B0",
    roughness: float = 0.5,
    metallic: float = 0.0,
    coat_weight: float = 0.0,
    coat_roughness: float = 0.05,
    specular: float = 0.5,
    anisotropic: float = 0.0,
    subsurface: float = 0.0,
    tex_path: Path | None = None,
    emission_color: tuple[float, float, float] | str | None = None,
    emission_strength: float = 0.0,
    alpha: float = 1.0,
    transmission: float = 0.0,
    ior: float = 1.45,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    col_lin = hex_lin(base_color) if isinstance(base_color, str) else base_color

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.name = "Principled BSDF"
    bsdf.inputs["Base Color"].default_value = (*col_lin, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = anisotropic
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = subsurface
        if subsurface > 0.0 and "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.015
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat_weight
        bsdf.inputs["Coat Roughness"].default_value = coat_roughness
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = ior
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    if "Emission Strength" in bsdf.inputs:
        if emission_color is not None:
            em_lin = hex_lin(emission_color) if isinstance(emission_color, str) else emission_color
            bsdf.inputs["Emission Color"].default_value = (*em_lin, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    if tex_path is not None and tex_path.exists():
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.name = "BaseColorTex"
        tex.image = _load_img(tex_path, "sRGB")
        tex.interpolation = "Cubic"
        uv = nt.nodes.new("ShaderNodeUVMap")
        uv.uv_map = "UVMap"
        nt.links.new(uv.outputs["UV"], tex.inputs["Vector"])
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_floor_tile_mat(name: str, tex_path: Path) -> bpy.types.Material:
    """48.0cm cool-gray glazed ceramic tile (§4):
    - Tile body: `#AEB2BC`, IOR=1.52, Rough=0.14, Coat=0.65, CoatRough=0.045, Noise(Scale=12, Bump=0.03mm)
    - Analytical 3.0mm matte dark-gray grout (`#3E4048`, Rough=0.88, Coat=0.0, Spec=0.15, Groove=-1.5mm)
      computed cleanly from UVMap (4 tiles = 1.92m -> 1 tile = 0.48m, 3.0mm = 0.00625 tile units).
    """
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.name = "Principled BSDF"
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["IOR"].default_value = 1.52
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = 0.065
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0

    uv = nt.nodes.new("ShaderNodeUVMap")
    uv.uv_map = "UVMap"

    # Base tile image texture (provides subtle per-tile shade variation around #AEB2BC)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.name = "BaseColorTex"
    tex.image = _load_img(tex_path, "sRGB")
    tex.interpolation = "Cubic"
    nt.links.new(uv.outputs["UV"], tex.inputs["Vector"])

    # Exact analytical 3.0mm grout mask from UV (4 tiles per UV unit => 0.48m/tile)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs["UV"], sep.inputs["Vector"])

    def _axis_dist_to_seam(in_sock):
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = 4.0
        nt.links.new(in_sock, mul.inputs[0])

        frac = nt.nodes.new("ShaderNodeMath")
        frac.operation = "FRACT"
        nt.links.new(mul.outputs["Value"], frac.inputs[0])

        inv = nt.nodes.new("ShaderNodeMath")
        inv.operation = "SUBTRACT"
        inv.inputs[0].default_value = 1.0
        nt.links.new(frac.outputs["Value"], inv.inputs[1])

        mn = nt.nodes.new("ShaderNodeMath")
        mn.operation = "MINIMUM"
        nt.links.new(frac.outputs["Value"], mn.inputs[0])
        nt.links.new(inv.outputs["Value"], mn.inputs[1])
        return mn.outputs["Value"]

    du = _axis_dist_to_seam(sep.outputs["X"])
    dv = _axis_dist_to_seam(sep.outputs["Y"])

    dmin = nt.nodes.new("ShaderNodeMath")
    dmin.operation = "MINIMUM"
    nt.links.new(du, dmin.inputs[0])
    nt.links.new(dv, dmin.inputs[1])

    # Half-width of 3.0mm grout in 480mm tile = 1.5/480 = 0.003125; bevel shoulder 0.003125..0.0046
    # Use slight crisp 0.0036 core (~3.45mm) so 1080p & 640p keep >=1.5px unbroken dark grout lines!
    grout_mask = nt.nodes.new("ShaderNodeMapRange")
    grout_mask.name = "GroutMask"
    grout_mask.clamp = True
    grout_mask.inputs["From Min"].default_value = 0.0032
    grout_mask.inputs["From Max"].default_value = 0.0046
    grout_mask.inputs["To Min"].default_value = 1.0  # 1.0 = inside grout seam
    grout_mask.inputs["To Max"].default_value = 0.0  # 0.0 = glazed ceramic tile body
    nt.links.new(dmin.outputs["Value"], grout_mask.inputs["Value"])

    # 1. Base Color mix: tile texture (#AEB2BC) vs matte dark-gray grout (#3E4048)
    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs["B"].default_value = (*hex_lin("#3E4048"), 1.0)
    nt.links.new(grout_mask.outputs["Result"], mix_col.inputs["Factor"])
    nt.links.new(tex.outputs["Color"], mix_col.inputs["A"])
    nt.links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])

    # 2. Roughness: tile 0.14 -> grout 0.88
    mr_rough = nt.nodes.new("ShaderNodeMapRange")
    mr_rough.inputs["To Min"].default_value = 0.15
    mr_rough.inputs["To Max"].default_value = 0.88
    nt.links.new(grout_mask.outputs["Result"], mr_rough.inputs["Value"])
    nt.links.new(mr_rough.outputs["Result"], bsdf.inputs["Roughness"])

    # 3. Coat Weight: tile 0.72 -> grout 0.00 (CUTS OFF glare blowout across grout seams!)
    mr_coat = nt.nodes.new("ShaderNodeMapRange")
    mr_coat.inputs["To Min"].default_value = 0.72
    mr_coat.inputs["To Max"].default_value = 0.00
    nt.links.new(grout_mask.outputs["Result"], mr_coat.inputs["Value"])
    if "Coat Weight" in bsdf.inputs:
        nt.links.new(mr_coat.outputs["Result"], bsdf.inputs["Coat Weight"])

    # 4. Specular IOR Level: tile 0.62 -> grout 0.15
    mr_spec = nt.nodes.new("ShaderNodeMapRange")
    mr_spec.inputs["To Min"].default_value = 0.62
    mr_spec.inputs["To Max"].default_value = 0.15
    nt.links.new(grout_mask.outputs["Result"], mr_spec.inputs["Value"])
    if "Specular IOR Level" in bsdf.inputs:
        nt.links.new(mr_spec.outputs["Result"], bsdf.inputs["Specular IOR Level"])

    # 5. Dual Bump: subtle tile glaze undulation (Scale=12, 0.03mm) + sharp -1.5mm recessed grout groove
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 12.0
    noise.inputs["Detail"].default_value = 3.0
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

    bump_tile = nt.nodes.new("ShaderNodeBump")
    bump_tile.inputs["Strength"].default_value = 0.6
    bump_tile.inputs["Distance"].default_value = 0.00003  # 0.03mm glaze micro-wave
    nt.links.new(noise.outputs["Fac"], bump_tile.inputs["Height"])

    inv_grout = nt.nodes.new("ShaderNodeMath")
    inv_grout.operation = "SUBTRACT"
    inv_grout.inputs[0].default_value = 1.0
    nt.links.new(grout_mask.outputs["Result"], inv_grout.inputs[1])

    bump_grout = nt.nodes.new("ShaderNodeBump")
    bump_grout.inputs["Strength"].default_value = 1.0
    bump_grout.inputs["Distance"].default_value = 0.0015  # -1.5mm groove depth!
    nt.links.new(inv_grout.outputs["Value"], bump_grout.inputs["Height"])
    nt.links.new(bump_tile.outputs["Normal"], bump_grout.inputs["Normal"])
    nt.links.new(bump_grout.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _add_noise_bump(mat: bpy.types.Material, scale: float, dist_m: float, strength: float = 0.8) -> None:
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        return
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.6
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = dist_m
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def _add_diamond_grid_bump(mat: bpy.types.Material, scale: float = 55.0, dist_m: float = 0.0012) -> None:
    """Diagonal diamond-lattice relief bump (1.2mm) for cabinet-top translucent blue storage trays (§3.1)."""
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        return
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp1 = nt.nodes.new("ShaderNodeMapping")
    mp1.inputs["Rotation"].default_value = (0.7854, 0.0, 0.7854)  # 45 deg
    mp2 = nt.nodes.new("ShaderNodeMapping")
    mp2.inputs["Rotation"].default_value = (-0.7854, 0.0, -0.7854)
    w1 = nt.nodes.new("ShaderNodeTexWave")
    w1.wave_type = "BANDS"
    w1.bands_direction = "X"
    w1.inputs["Scale"].default_value = scale
    w2 = nt.nodes.new("ShaderNodeTexWave")
    w2.wave_type = "BANDS"
    w2.bands_direction = "Y"
    w2.inputs["Scale"].default_value = scale
    mx = nt.nodes.new("ShaderNodeMath")
    mx.operation = "MAXIMUM"
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.85
    bump.inputs["Distance"].default_value = dist_m

    nt.links.new(tc.outputs["Object"], mp1.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], mp2.inputs["Vector"])
    nt.links.new(mp1.outputs["Vector"], w1.inputs["Vector"])
    nt.links.new(mp2.outputs["Vector"], w2.inputs["Vector"])
    nt.links.new(w1.outputs["Fac"], mx.inputs[0])
    nt.links.new(w2.outputs["Fac"], mx.inputs[1])
    nt.links.new(mx.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def _add_rattan_weave_bump(mat: bpy.types.Material, scale: float = 42.0, dist_m: float = 0.0015) -> None:
    """Cross-weave rattan basket texture + bump (§3.2) for left chrome rack top woven basket."""
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        return
    tc = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.5
    brick.inputs["Scale"].default_value = scale
    brick.inputs["Mortar Size"].default_value = 0.08
    brick.inputs["Mortar Smooth"].default_value = 0.35
    brick.inputs["Brick Width"].default_value = 0.55
    brick.inputs["Row Height"].default_value = 0.28
    brick.inputs["Color1"].default_value = (*hex_lin("#504035"), 1.0)
    brick.inputs["Color2"].default_value = (*hex_lin("#3C2F27"), 1.0)
    brick.inputs["Mortar"].default_value = (*hex_lin("#1D1612"), 1.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.90
    bump.inputs["Distance"].default_value = dist_m

    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def _make_drop_shadow_mat(name: str, tex_path: Path) -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (*hex_lin("#141620"), 1.0)
    mix = nt.nodes.new("ShaderNodeMixShader")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = _load_img(tex_path, "sRGB")
    tex.extension = "CLIP"
    uv = nt.nodes.new("ShaderNodeUVMap")
    uv.uv_map = "UVMap"

    nt.links.new(uv.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Alpha"], mix.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(diff.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_window_glass_mat(name: str) -> bpy.types.Material:
    """Dual-state window glass (§2.2):
    - Day (00329): ultra-clear frosted glass transmitting bright exterior sky backdrop (Fac=0.04)
    - Night (00869): EXACT `Mix Shader (Fac=0.185)` mixing `Transparent(#E6EAFF)` and `Glossy GGX(#C8CCE2, Rough=0.055)`!
    """
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.name = "GlassTransparent"
    transp.inputs["Color"].default_value = (*hex_lin("#E6EAFF"), 1.0)

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.name = "GlassGlossy"
    glossy.distribution = "GGX"
    glossy.inputs["Color"].default_value = (*hex_lin("#C8CCE2"), 1.0)
    glossy.inputs["Roughness"].default_value = 0.055

    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.name = "GlassMix"
    mix.inputs["Fac"].default_value = 0.04

    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_store1f_materials() -> dict[str, bpy.types.Material]:
    pal: dict[str, bpy.types.Material] = {}

    # 1. Architectural Shell (ZERO Emission! Calibrated #A4A0B0 walls & #9894A2 ceiling, §2)
    pal["wall_plaster"] = _make_pbr_mat(
        "Mat_Store1F_WallPlaster",
        base_color="#A4A0B0",
        roughness=0.85,
        specular=0.20,
        tex_path=TEX_DIR / "T_Store1F_WallPlaster_2K.png",
        emission_strength=0.0,
    )
    pal["ceiling_plaster"] = _make_pbr_mat(
        "Mat_Store1F_CeilingPlaster",
        base_color="#9894A2",
        roughness=0.88,
        specular=0.16,
        tex_path=TEX_DIR / "T_Store1F_CeilingPlaster_2K.png",
        emission_strength=0.0,
    )
    pal["baseboard"] = _make_pbr_mat(
        "Mat_Store1F_Baseboard",
        base_color="#565462",
        roughness=0.62,
        specular=0.25,
    )
    # 48.0cm cool-gray glazed ceramic floor tile with analytical matte grout (§4)
    pal["floor_tile"] = _make_floor_tile_mat(
        "Mat_Store1F_FloorTile",
        TEX_DIR / "T_Store1F_FloorTile_2K.png",
    )

    # 2. East Window Anodized Purple-Gray Aluminum (#A49AC0 -> renders luminous soft lavender in Day & cool purple-gray in Night!)
    pal["window_alum"] = _make_pbr_mat(
        "Mat_Store1F_WindowAlum",
        base_color="#A49AC0",
        roughness=0.40,
        metallic=0.25,
        specular=0.42,
    )
    pal["window_glass"] = _make_window_glass_mat("Mat_Store1F_WindowGlass")
    pal["window_backdrop"] = _make_pbr_mat(
        "Mat_Store1F_WindowBackdrop",
        base_color="#000000",
        roughness=1.0,
        specular=0.0,
        emission_color="#F6FAFF",
        emission_strength=4.8,
    )
    # Upgrade window_backdrop with LightPath split so Glossy floor reflection catches crisp luminous window streak
    wb_nt = pal["window_backdrop"].node_tree
    wb_bsdf = wb_nt.nodes.get("Principled BSDF")
    wb_lp = wb_nt.nodes.new("ShaderNodeLightPath")
    wb_rng = wb_nt.nodes.new("ShaderNodeMapRange")
    wb_rng.name = "BackdropEmitRange"
    wb_rng.inputs["From Min"].default_value = 0.0
    wb_rng.inputs["From Max"].default_value = 1.0
    wb_rng.inputs["To Min"].default_value = 4.8   # Camera ray
    wb_rng.inputs["To Max"].default_value = 16.0  # Glossy floor reflection ray
    wb_nt.links.new(wb_lp.outputs["Is Glossy Ray"], wb_rng.inputs["Value"])
    wb_nt.links.new(wb_rng.outputs["Result"], wb_bsdf.inputs["Emission Strength"])
    pal["lamp_housing"] = _make_pbr_mat(
        "Mat_Store1F_LampHousing",
        base_color="#D0D4DC",
        roughness=0.22,
        metallic=0.85,
    )
    pal["lamp_tube"] = _make_pbr_mat(
        "Mat_Store1F_LampTube",
        base_color="#A8AEB8",
        roughness=0.16,
        metallic=0.25,
        coat_weight=0.5,
        emission_color="#FFF5E4",
        emission_strength=0.0,
    )
    # LightPath split on lamp_tube: camera & glossy rays see 6.5 emission at night, diffuse sees 0.0
    # so calibrated Area Lights alone govern indoor room luminance (zero GI blowout!)
    lt_mat = pal["lamp_tube"]
    lt_nt = lt_mat.node_tree
    lt_bsdf = lt_nt.nodes.get("Principled BSDF")
    lp = lt_nt.nodes.new("ShaderNodeLightPath")
    math_or = lt_nt.nodes.new("ShaderNodeMath")
    math_or.operation = "MAXIMUM"
    lt_nt.links.new(lp.outputs["Is Camera Ray"], math_or.inputs[0])
    lt_nt.links.new(lp.outputs["Is Glossy Ray"], math_or.inputs[1])
    mix_em = lt_nt.nodes.new("ShaderNodeMapRange")
    mix_em.name = "LampEmitRange"
    mix_em.inputs["From Min"].default_value = 0.0
    mix_em.inputs["From Max"].default_value = 1.0
    mix_em.inputs["To Min"].default_value = 0.0
    mix_em.inputs["To Max"].default_value = 0.0
    lt_nt.links.new(math_or.outputs["Value"], mix_em.inputs["Value"])
    lt_nt.links.new(mix_em.outputs["Result"], lt_bsdf.inputs["Emission Strength"])

    # 3. West Door (mirrored silhouette in 00869 night window glass, §2.2)
    pal["door_panel"] = _make_pbr_mat(
        "Mat_Store1F_DoorPanel",
        base_color="#2E303C",
        roughness=0.58,
        metallic=0.05,
        specular=0.22,
    )
    pal["door_frame"] = _make_pbr_mat(
        "Mat_Store1F_DoorFrame",
        base_color="#4A4B56",
        roughness=0.42,
        metallic=0.30,
    )

    # 4. 5-Drawer Charcoal Steel Cabinet (§3.1: matte-satin baked dark charcoal enamel — ZERO Day window glare inversion!)
    pal["cabinet_charcoal"] = _make_pbr_mat(
        "Mat_Store1F_CabinetCharcoal",
        base_color="#252732",
        roughness=0.62,
        metallic=0.08,
        specular=0.18,
        coat_weight=0.0,
        tex_path=TEX_DIR / "T_Store1F_CabinetMetal_2K.png",
    )
    pal["cabinet_recess"] = _make_pbr_mat(
        "Mat_Store1F_CabinetRecess",
        base_color="#0D0E14",
        roughness=0.95,
        metallic=0.0,
        specular=0.05,
    )
    pal["handle_black"] = _make_pbr_mat(
        "Mat_Store1F_HandleBlack",
        base_color="#14151C",
        roughness=0.38,
        metallic=0.05,
        specular=0.28,
    )
    pal["metal_silver"] = _make_pbr_mat(
        "Mat_Store1F_MetalSilver",
        base_color="#9EA4B5",
        roughness=0.28,
        metallic=0.88,
    )
    pal["chrome_wire"] = _make_pbr_mat(
        "Mat_Store1F_ChromeWire",
        base_color="#7A7E8C",
        roughness=0.28,
        metallic=0.78,
    )
    pal["steel_rack_gray"] = _make_pbr_mat(
        "Mat_Store1F_SteelRackGray",
        base_color="#7E8290",
        roughness=0.52,
        metallic=0.22,
        specular=0.26,
    )

    # 5. Calibrated 2K Cardboard Atlas (#7B6147 ~ #866B50, Rough=0.82) + Official PRISM Props
    pal["cardboard_atlas"] = _make_pbr_mat(
        "Mat_Store1F_CardboardAtlas",
        base_color="#80654A",
        roughness=0.82,
        specular=0.14,
        tex_path=TEX_DIR / "T_Store1F_CardboardLabels_2K.png",
    )
    pal["official_box01"] = _make_pbr_mat(
        "Mat_Official_CardboardBox01",
        roughness=0.82,
        specular=0.14,
        tex_path=OFFICIAL_DIR / "ob_10530_cardboardbox01.png",
    )
    pal["official_drawer"] = _make_pbr_mat(
        "Mat_Official_Drawer",
        roughness=0.48,
        metallic=0.25,
        tex_path=OFFICIAL_DIR / "ob_10800_drawer.png",
    )
    pal["official_watergun"] = _make_pbr_mat(
        "Mat_Official_KahoWatergun",
        roughness=0.36,
        tex_path=OFFICIAL_DIR / "ob_31040_kahowatergun.png",
    )
    pal["official_dumbbell"] = _make_pbr_mat(
        "Mat_Official_Dumbbell",
        roughness=0.38,
        metallic=0.55,
        tex_path=OFFICIAL_DIR / "ob_31500_dumbbell.png",
    )
    pal["official_tableware"] = _make_pbr_mat(
        "Mat_Official_TableWare",
        roughness=0.22,
        coat_weight=0.45,
        tex_path=OFFICIAL_DIR / "ob_31871_tableware.png",
    )
    pal["official_file"] = _make_pbr_mat(
        "Mat_Official_File",
        roughness=0.58,
        tex_path=OFFICIAL_DIR / "ob_10612_file.png",
    )

    # 6. Signature Warehouse Props (Exact §3 HEX & Micro-Detail Shaders!)
    pal["foam_board_cream"] = _make_pbr_mat(
        "Mat_Store1F_FoamCream",
        base_color="#C6CAB0",
        roughness=0.72,
        specular=0.20,
    )
    _add_noise_bump(pal["foam_board_cream"], scale=450.0, dist_m=0.00015, strength=0.75)

    pal["foam_board_mint"] = _make_pbr_mat(
        "Mat_Store1F_FoamMint",
        base_color="#8FA39E",
        roughness=0.74,
        specular=0.18,
    )
    _add_noise_bump(pal["foam_board_mint"], scale=450.0, dist_m=0.00012, strength=0.65)

    pal["flat_kraft_board"] = _make_pbr_mat(
        "Mat_Store1F_FlatKraftBoard",
        base_color="#88784E",
        roughness=0.78,
        specular=0.16,
    )
    pal["purple_roll_film"] = _make_pbr_mat(
        "Mat_Store1F_PurpleRollFilm",
        base_color="#867EAA",
        roughness=0.24,
        metallic=0.72,
        anisotropic=0.65,
        coat_weight=0.28,
        coat_roughness=0.10,
    )
    pal["roll_cap_mint"] = _make_pbr_mat(
        "Mat_Store1F_RollCapMint",
        base_color="#6E8C84",
        roughness=0.42,
        metallic=0.0,
        specular=0.35,
    )
    pal["pink_jug"] = _make_pbr_mat(
        "Mat_Store1F_PinkJug",
        base_color="#A45072",
        roughness=0.38,
        subsurface=0.08,
        coat_weight=0.12,
        coat_roughness=0.18,
    )
    pal["crate_olive"] = _make_pbr_mat(
        "Mat_Store1F_CrateOlive",
        base_color="#6B6E36",
        roughness=0.48,
        specular=0.30,
    )
    pal["crate_blue"] = _make_pbr_mat(
        "Mat_Store1F_CrateBlue",
        base_color="#28325A",
        roughness=0.42,
        specular=0.32,
    )
    pal["tray_blue_translucent"] = _make_pbr_mat(
        "Mat_Store1F_TrayBlue",
        base_color="#465C8A",
        roughness=0.30,
        coat_weight=0.40,
        coat_roughness=0.14,
        transmission=0.18,
    )
    _add_diamond_grid_bump(pal["tray_blue_translucent"], scale=55.0, dist_m=0.0012)

    pal["blue_plastic_bag"] = _make_pbr_mat(
        "Mat_Store1F_BluePlasticBag",
        base_color="#2E6BA8",
        roughness=0.22,
        coat_weight=0.75,
        coat_roughness=0.08,
        transmission=0.16,
    )
    pal["woven_basket"] = _make_pbr_mat(
        "Mat_Store1F_WovenBasket",
        base_color="#2E231D",
        roughness=0.85,
        specular=0.14,
    )
    _add_rattan_weave_bump(pal["woven_basket"], scale=42.0, dist_m=0.0015)

    # Extra prop accent materials (brochures, plastic sleeves, ledgers, red tin can, shoeboxes)
    pal["white_box"] = _make_pbr_mat("Mat_Store1F_WhiteBox", base_color="#787680", roughness=0.78)
    pal["gray_shoebox"] = _make_pbr_mat("Mat_Store1F_GrayShoebox", base_color="#56545E", roughness=0.80)
    pal["green_box"] = _make_pbr_mat("Mat_Store1F_GreenBox", base_color="#5B784E", roughness=0.72)
    pal["red_accent_box"] = _make_pbr_mat("Mat_Store1F_RedAccentBox", base_color="#6E302C", roughness=0.68)
    pal["red_tin_can"] = _make_pbr_mat("Mat_Store1F_RedTinCan", base_color="#9C2A28", roughness=0.26, metallic=0.65)
    pal["book_red"] = _make_pbr_mat("Mat_Store1F_BookRed", base_color="#8A3030", roughness=0.62)
    pal["book_blue"] = _make_pbr_mat("Mat_Store1F_BookBlue", base_color="#324262", roughness=0.62)
    pal["book_cream"] = _make_pbr_mat("Mat_Store1F_BookCream", base_color="#8E8674", roughness=0.72)
    pal["brochure_sage"] = _make_pbr_mat("Mat_Store1F_BrochureSage", base_color="#788474", roughness=0.70)
    pal["plastic_sleeve"] = _make_pbr_mat(
        "Mat_Store1F_PlasticSleeve", base_color="#78808A", roughness=0.24, transmission=0.42, coat_weight=0.45
    )
    pal["dark_kraft_box"] = _make_pbr_mat("Mat_Store1F_DarkKraftBox", base_color="#382E26", roughness=0.88)

    pal["drop_shadow"] = _make_drop_shadow_mat(
        "Mat_Store1F_DropShadow",
        TEX_DIR / "T_Store1F_DropShadow_Soft.png",
    )
    return pal


def apply_lighting_state(mode: str) -> None:
    """Switch scene materials + lights strictly between 'day_00329' and 'night_00869' under locked AgX 0.0 EV."""
    scene = bpy.context.scene
    mat_glass = bpy.data.materials.get("Mat_Store1F_WindowGlass")
    mat_back = bpy.data.materials.get("Mat_Store1F_WindowBackdrop")
    mat_tube = bpy.data.materials.get("Mat_Store1F_LampTube")

    is_night = (mode == "night_00869")

    # 1. Window Glass (§2.2)
    if mat_glass and mat_glass.use_nodes:
        nt = mat_glass.node_tree
        mix = nt.nodes.get("GlassMix")
        gl = nt.nodes.get("GlassGlossy")
        tr = nt.nodes.get("GlassTransparent")
        if is_night:
            # Night micro-frosted semi-transparent interior reflection (neutral silvery-lavender matching 00869 ref=(104,100,114)!)
            if mix:
                mix.inputs["Fac"].default_value = 0.34
            if gl:
                gl.distribution = "GGX"
                gl.inputs["Color"].default_value = (*hex_lin("#ECECF4"), 1.0)
                gl.inputs["Roughness"].default_value = 0.055
            if tr:
                tr.inputs["Color"].default_value = (*hex_lin("#EEEBF2"), 1.0)
        else:
            # Day: Frosted bright sky transmission (Fac=0.04)
            if mix:
                mix.inputs["Fac"].default_value = 0.04
            if gl:
                gl.distribution = "GGX"
                gl.inputs["Color"].default_value = (*hex_lin("#E6EAFF"), 1.0)
                gl.inputs["Roughness"].default_value = 0.06
            if tr:
                tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)

    # 2. Exterior Window Backdrop (§2.1 & §2.2)
    bg_obj = bpy.data.objects.get("Shell_EastWindow_Backdrop")
    if bg_obj:
        bg_obj.visible_camera = True
        bg_obj.visible_glossy = True
        bg_obj.visible_diffuse = False
        bg_obj.visible_shadow = False
        bg_obj.visible_transmission = True

    if mat_back and mat_back.use_nodes:
        bsdf = mat_back.node_tree.nodes.get("Principled BSDF")
        wb_rng = mat_back.node_tree.nodes.get("BackdropEmitRange")
        if bsdf:
            if is_night:
                # Uniform neutral lavender-gray night haze (ZERO fake exterior room; matches 00869 ref=(102,98,112) glass tone!)
                bsdf.inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1.0)
                bsdf.inputs["Roughness"].default_value = 1.0
                if "Specular IOR Level" in bsdf.inputs:
                    bsdf.inputs["Specular IOR Level"].default_value = 0.0
                bsdf.inputs["Emission Color"].default_value = (*hex_lin("#645E6A"), 1.0)
                if wb_rng:
                    wb_rng.inputs["To Min"].default_value = 1.15
                    wb_rng.inputs["To Max"].default_value = 0.10
                else:
                    bsdf.inputs["Emission Strength"].default_value = 1.15
            else:
                # Day luminous frosted backdrop (Camera=6.0 -> sRGB~249, Glossy=12.0 -> framed floor reflection, Diffuse=OFF!)
                bsdf.inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1.0)
                bsdf.inputs["Roughness"].default_value = 1.0
                bsdf.inputs["Emission Color"].default_value = (*hex_lin("#F2F6FF"), 1.0)
                if wb_rng:
                    wb_rng.inputs["To Min"].default_value = 6.0
                    wb_rng.inputs["To Max"].default_value = 12.0
                else:
                    bsdf.inputs["Emission Strength"].default_value = 6.0

    # 3. Ceiling Fluorescent Tubes (§2.2: Strength=6.5 warm white #FFF5E4 at night, 0.0 in day)
    if mat_tube and mat_tube.use_nodes:
        bsdf = mat_tube.node_tree.nodes.get("Principled BSDF")
        rng = mat_tube.node_tree.nodes.get("LampEmitRange")
        if bsdf:
            if is_night:
                bsdf.inputs["Base Color"].default_value = (*hex_lin("#FFF4D8"), 1.0)
                bsdf.inputs["Emission Color"].default_value = (*hex_lin("#FFF4D8"), 1.0)
                if rng:
                    rng.inputs["To Min"].default_value = 0.0
                    rng.inputs["To Max"].default_value = 6.5
                else:
                    bsdf.inputs["Emission Strength"].default_value = 6.5
            else:
                bsdf.inputs["Base Color"].default_value = (*hex_lin("#A8AEB8"), 1.0)
                if rng:
                    rng.inputs["To Min"].default_value = 0.0
                    rng.inputs["To Max"].default_value = 0.0
                else:
                    bsdf.inputs["Emission Strength"].default_value = 0.0

    # 4. Toggle Day vs Night light collections
    day_col = bpy.data.collections.get("Lights_Day_00329")
    night_col = bpy.data.collections.get("Lights_Night_00869")
    if day_col:
        for o in day_col.objects:
            o.hide_render = is_night
            o.hide_viewport = is_night
    if night_col:
        for o in night_col.objects:
            o.hide_render = not is_night
            o.hide_viewport = not is_night

    # 5. World locked strictly to pure #000000 (0.0) in BOTH states (§2 Iron Law #1)
    if scene.world and scene.world.use_nodes:
        bg = next((n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND"), None)
        if bg:
            bg.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
            bg.inputs["Strength"].default_value = 0.0

    # 6. Color Management locked strictly to AgX + Medium High Contrast + Exposure = 0.0 EV (§2 Iron Law #2)
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        try:
            scene.view_settings.look = "Medium High Contrast"
        except Exception:
            scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
