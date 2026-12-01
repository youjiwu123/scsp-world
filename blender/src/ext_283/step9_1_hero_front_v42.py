"""v42 Step 9.1 Hero Front Overhaul:
  1. True Textured Official `0010` 283 Production Office Interior behind `2 8 3` & West 2F windows!
  2. Realistic Micro-Dust/Streak Architectural Glass + Pet Shop Iconic Lower-72% Frosted Privacy Film + Bright Metallic Frames!
  3. Glossy-Only Invisible Street Surroundings Reflection (clean sky, rich architectural window reflections!).
  4. Hero 5-Tier Pet Shop Outdoor Wire Rack (quilted twin cat igloos + packaged goods) & Sculpted 3D Ribbed Pots + Botanical Leaves!
  5. Option-2 Lowered & Slimmed West `靴屋` (S08) Signboard tucked cleanly below 2F West lanterns (Z[2.52, 4.18], 0% stretch!).
  6. Natural Graceful Multi-Tiered Zelkova Street Trees aligned to 00018.jpg (dappled shadows + Dual BVH = 0 + tree_intrusions = 0!).
"""

from __future__ import annotations

import json
import math
import random
import struct
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from .coords import C, SCSP_0010_DIR
from .mesh_utils import add_box_bm, add_cyl_bm, create_mesh_object, ensure_collection, link_exclusively
from .step7_materials import _load_img, _new_mat, make_emissive_mat, make_gouache_mat, make_sign_mat, srgb
from .step8_streetscape_v42 import LEAF_ATLAS_REGIONS, _add_crossed_foliage_cluster

TEX_HERO_DIR = Path(r"D:\283_World\blender\textures\ext_283\step9_1_hero")
GLASS_ROUGH_TEX = TEX_HERO_DIR / "T_Glass_Realism_Rough.png"
GLASS_BUMP_TEX = TEX_HERO_DIR / "T_Glass_Realism_Bump.png"
PET_ATLAS_TEX = TEX_HERO_DIR / "T_PetRack_Packaging_Atlas.png"
S08_LOW_TEX = TEX_HERO_DIR / "S08_v42_low_padded.png"


# =============================================================================
# 1. IMPORT FULL TEXTURED OFFICIAL `0010` 283 PRODUCTION OFFICE INTERIOR
# =============================================================================
def _make_0010_tex_mat(mat_info: dict, assets_dir: Path, is_light: bool = False) -> bpy.types.Material:
    mname = f"Mat_S91_0010_{mat_info.get('name', 'Default')}"
    if is_light:
        mname += "_Emit"
    existing = bpy.data.materials.get(mname)
    if existing is not None:
        return existing

    mat, nt = _new_mat(mname)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.68
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22

    tex_name = mat_info.get("tex")
    col = mat_info.get("color", [1.0, 1.0, 1.0, 1.0])
    tex_path = (assets_dir / tex_name) if tex_name else None

    if tex_path is not None and tex_path.exists():
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = _load_img(tex_path)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if is_light:
            bsdf.inputs["Emission Color"].default_value = srgb(255, 240, 198)
            bsdf.inputs["Emission Strength"].default_value = 8.0
    else:
        bsdf.inputs["Base Color"].default_value = (col[0], col[1], col[2], 1.0)
        if is_light:
            bsdf.inputs["Emission Color"].default_value = srgb(255, 240, 198)
            bsdf.inputs["Emission Strength"].default_value = 8.0

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def import_textured_scsp_0010_interior() -> tuple[bpy.types.Collection, list[str]]:
    """Import real textured official 0010 283 office meshes into render-only `Step9_1_Interior0010_Render`
    and hide the flat 10cm clay recess backplates behind 2F `2 8 3` and West 0010 curtain windows!
    """
    col_in = ensure_collection("Step9_1_Interior0010_Render")
    for o in list(col_in.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    man = json.loads((SCSP_0010_DIR / "manifest.json").read_text(encoding="utf-8"))
    raw = (SCSP_0010_DIR / "meshes.bin").read_bytes()
    assets_dir = SCSP_0010_DIR / "assets"
    ox, oy, oz = C.OX_0010, C.OY_0010, C.F2_FLOOR

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    mats: list[bpy.types.Material] = []
    mat_idx_map: dict[str, int] = {}
    emit_mat_names: list[str] = []

    kept = 0
    for it in man["meshes"]:
        n = it["name"]
        g = it.get("group", "")
        minfo = it.get("mat") or {}
        if g.startswith("sky_") or g in ("outdoor", "backdrop") or any(k in n for k in ("Sky_", "Wood_", "Moji_", "Cloud", "BG_")):
            continue
        if it["bboxMax"][1] > 2.80 or it["bboxMax"][0] > 5.50:
            continue
        # Skip 0010's own exterior glass panes so we look cleanly through our micro-grime exterior glass!
        if minfo.get("isGlass") or "glass" in n.lower():
            continue

        is_light = ("light" in n.lower()) or ("lamp" in n.lower())
        mat = _make_0010_tex_mat(minfo, assets_dir, is_light=is_light)
        if mat.name not in mat_idx_map:
            mat_idx_map[mat.name] = len(mats)
            mats.append(mat)
            if is_light:
                emit_mat_names.append(mat.name)
        m_i = mat_idx_map[mat.name]

        vc = it["vertCount"]
        bo = it["byteOffset"]
        pos = struct.unpack_from(f"<{vc * 3}f", raw, bo)
        uvs = struct.unpack_from(f"<{vc * 2}f", raw, bo + vc * 24)

        v_loc = [bm.verts.new((pos[i * 3] + ox, -pos[i * 3 + 2] + oy, pos[i * 3 + 1] + oz)) for i in range(vc)]
        for ti in range(0, len(v_loc) - 2, 3):
            try:
                f = bm.faces.new((v_loc[ti], v_loc[ti + 1], v_loc[ti + 2]))
                f.material_index = m_i
                f.smooth = False
                for k_loop, vi in enumerate((ti, ti + 1, ti + 2)):
                    f.loops[k_loop][uv_layer].uv = (uvs[vi * 2], uvs[vi * 2 + 1])
            except ValueError:
                pass
        kept += 1

    mesh = bpy.data.meshes.new("Step9_1_Official0010_TexturedInterior")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)

    obj = bpy.data.objects.new("Step9_1_Official0010_TexturedInterior", mesh)
    link_exclusively(obj, col_in)

    # Hide flat 10cm clay backplates ONLY behind 283 & West 0010 windows (never deleted -> 367 sealed shell intact!)
    for back_nm in (
        "Shell_2F_North_Main_RecessBack_0",
        "Shell_2F_West_RecessBack_3",
        "Shell_2F_West_RecessBack_4",
    ):
        bo_obj = bpy.data.objects.get(back_nm)
        if bo_obj is not None:
            bo_obj.hide_render = True
            bo_obj.hide_viewport = True

    print(f"[Step 9.1] Imported official textured 0010 interior ({kept} submeshes, {len(mats)} mats, {len(emit_mat_names)} ceiling light mats)")
    return col_in, emit_mat_names


# =============================================================================
# 2. REALISTIC MICRO-DUST GLASS + PET SHOP LOWER-72% FROSTED FILM + BRIGHT ALUM FRAMES
# =============================================================================
def _build_realistic_arch_glass(
    name: str,
    trans_rgb: tuple[int, int, int],
    refl_rgb: tuple[int, int, int],
    base_refl: float = 0.22,
    fresnel_boost: float = 0.45,
    dust_rough_scale: float = 1.0,
    tile_scale: float = 0.72,
    grime_tint: tuple[int, int, int] = (212, 218, 224),
    grime_mix: float = 0.08,
) -> bpy.types.Material:
    """Realistic architectural glass with 2K micro-dust/rain-streak roughness, subtle grime sheen,
    crisp Fresnel reflections of street surroundings, and shadow-ray bypass for clean interior light!
    """
    mat, nt = _new_mat(name)
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (tile_scale, tile_scale, tile_scale)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    tex_r = nt.nodes.new("ShaderNodeTexImage")
    img_r = _load_img(GLASS_ROUGH_TEX)
    img_r.colorspace_settings.name = "Non-Color"
    tex_r.image = img_r
    tex_r.extension = "REPEAT"
    tex_r.projection = "BOX"
    tex_r.projection_blend = 0.15
    nt.links.new(mp.outputs["Vector"], tex_r.inputs["Vector"])

    tex_b = nt.nodes.new("ShaderNodeTexImage")
    img_b = _load_img(GLASS_BUMP_TEX)
    img_b.colorspace_settings.name = "Non-Color"
    tex_b.image = img_b
    tex_b.extension = "REPEAT"
    tex_b.projection = "BOX"
    tex_b.projection_blend = 0.15
    nt.links.new(mp.outputs["Vector"], tex_b.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.025
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(tex_b.outputs["Color"], bump.inputs["Height"])

    r_mul = nt.nodes.new("ShaderNodeMath")
    r_mul.operation = "MULTIPLY"
    r_mul.use_clamp = True
    r_mul.inputs[1].default_value = dust_rough_scale
    nt.links.new(tex_r.outputs["Color"], r_mul.inputs[0])

    # Clear transmission base
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs["Color"].default_value = srgb(*trans_rgb)

    # Subtle dusty surface film (gives authentic lived-in "现实微脏感" catching light & dust streaks!)
    dust_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    dust_bsdf.inputs["Base Color"].default_value = srgb(*grime_tint)
    dust_bsdf.inputs["Roughness"].default_value = 0.58
    if "Specular IOR Level" in dust_bsdf.inputs:
        dust_bsdf.inputs["Specular IOR Level"].default_value = 0.25
    nt.links.new(bump.outputs["Normal"], dust_bsdf.inputs["Normal"])

    dust_fac = nt.nodes.new("ShaderNodeMath")
    dust_fac.operation = "MULTIPLY"
    dust_fac.use_clamp = True
    dust_fac.inputs[1].default_value = grime_mix * 3.5
    nt.links.new(tex_r.outputs["Color"], dust_fac.inputs[0])

    mix_trans_dust = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(dust_fac.outputs["Value"], mix_trans_dust.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_trans_dust.inputs[1])
    nt.links.new(dust_bsdf.outputs["BSDF"], mix_trans_dust.inputs[2])

    # Crisp Glossy Fresnel reflection (with micro-dust roughness modulation!)
    gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
    gloss.inputs["Color"].default_value = srgb(*refl_rgb)
    nt.links.new(r_mul.outputs["Value"], gloss.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], gloss.inputs["Normal"])

    fres = nt.nodes.new("ShaderNodeFresnel")
    fres.inputs["IOR"].default_value = 1.52
    nt.links.new(bump.outputs["Normal"], fres.inputs["Normal"])

    f_mul = nt.nodes.new("ShaderNodeMath")
    f_mul.operation = "MULTIPLY"
    f_mul.inputs[1].default_value = fresnel_boost
    nt.links.new(fres.outputs["Fac"], f_mul.inputs[0])

    f_add = nt.nodes.new("ShaderNodeMath")
    f_add.operation = "ADD"
    f_add.use_clamp = True
    f_add.inputs[1].default_value = base_refl
    nt.links.new(f_mul.outputs["Value"], f_add.inputs[0])

    mix_glass = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(f_add.outputs["Value"], mix_glass.inputs["Fac"])
    nt.links.new(mix_trans_dust.outputs["Shader"], mix_glass.inputs[1])
    nt.links.new(gloss.outputs["BSDF"], mix_glass.inputs[2])

    # Shadow rays pass cleanly through glass -> crisp daylight & dappled tree shadows inside!
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_glass.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[2])

    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_petshop_split_frosted_glass() -> bpy.types.Material:
    """Iconic 00018.jpg / 00319.jpg Pet Shop Glass:
      - Above Z = 1.88 m: clear micro-dust reflective glass showing shadowed upper ceiling & crisp tree reflections!
      - Below Z = 1.88 m: semi-translucent warm frosted privacy film (`磨砂半透膜`) catching sharp dappled tree shadows
                          in Day/Dusk and diffusing warm glowing interior light cleanly at Night!
    """
    mat, nt = _new_mat("Mat_S91_PetGlass_SplitFrosted")
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_z = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep_z.inputs["Vector"])

    # Film mask: 1.0 below Z = 1.875 m (frosted privacy film), 0.0 above Z = 1.890 m (clear glass)
    film_mask = nt.nodes.new("ShaderNodeMapRange")
    film_mask.clamp = True
    film_mask.inputs["From Min"].default_value = 1.875
    film_mask.inputs["From Max"].default_value = 1.890
    film_mask.inputs["To Min"].default_value = 1.0
    film_mask.inputs["To Max"].default_value = 0.0
    nt.links.new(sep_z.outputs["Z"], film_mask.inputs["Value"])

    # 2K micro-dust & rain-streak map
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.75, 0.75, 0.75)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    tex_r = nt.nodes.new("ShaderNodeTexImage")
    img_r = _load_img(GLASS_ROUGH_TEX)
    img_r.colorspace_settings.name = "Non-Color"
    tex_r.image = img_r
    tex_r.extension = "REPEAT"
    tex_r.projection = "BOX"
    nt.links.new(mp.outputs["Vector"], tex_r.inputs["Vector"])

    # --- Upper Clear Reflective Glass (Z > 1.88 m) ---
    trans_up = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans_up.inputs["Color"].default_value = srgb(232, 240, 244)
    gloss_up = nt.nodes.new("ShaderNodeBsdfGlossy")
    gloss_up.inputs["Color"].default_value = srgb(218, 234, 246)
    nt.links.new(tex_r.outputs["Color"], gloss_up.inputs["Roughness"])

    fres = nt.nodes.new("ShaderNodeFresnel")
    fres.inputs["IOR"].default_value = 1.52
    f_add = nt.nodes.new("ShaderNodeMath")
    f_add.operation = "ADD"
    f_add.use_clamp = True
    f_add.inputs[1].default_value = 0.24
    nt.links.new(fres.outputs["Fac"], f_add.inputs[0])

    mix_upper = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(f_add.outputs["Value"], mix_upper.inputs["Fac"])
    nt.links.new(trans_up.outputs["BSDF"], mix_upper.inputs[1])
    nt.links.new(gloss_up.outputs["BSDF"], mix_upper.inputs[2])

    # --- Lower Semi-Translucent Frosted Privacy Film (Z <= 1.88 m) ---
    # Balanced for crystal clarity: 78% clear peek-through (so S07 poster & interior stay sharp!)
    # + 12% backlit translucency + 10% subtle frosted diffuse catching dappled tree shadows (ZERO opaque milk!)
    trans_lo = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans_lo.inputs["Color"].default_value = srgb(246, 244, 238)

    transl_lo = nt.nodes.new("ShaderNodeBsdfTranslucent")
    transl_lo.inputs["Color"].default_value = srgb(244, 238, 224)

    frost_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    frost_bsdf.inputs["Base Color"].default_value = srgb(228, 222, 210)
    frost_bsdf.inputs["Roughness"].default_value = 0.28
    if "Specular IOR Level" in frost_bsdf.inputs:
        frost_bsdf.inputs["Specular IOR Level"].default_value = 0.45
    if "Coat Weight" in frost_bsdf.inputs:
        frost_bsdf.inputs["Coat Weight"].default_value = 0.60
        frost_bsdf.inputs["Coat Roughness"].default_value = 0.06

    m_lt1 = nt.nodes.new("ShaderNodeMixShader")
    m_lt1.inputs["Fac"].default_value = 0.14
    nt.links.new(trans_lo.outputs["BSDF"], m_lt1.inputs[1])
    nt.links.new(transl_lo.outputs["BSDF"], m_lt1.inputs[2])

    m_lower = nt.nodes.new("ShaderNodeMixShader")
    m_lower.inputs["Fac"].default_value = 0.13
    nt.links.new(m_lt1.outputs["Shader"], m_lower.inputs[1])
    nt.links.new(frost_bsdf.outputs["BSDF"], m_lower.inputs[2])

    # Combine Upper Clear & Lower Frosted by World Z
    mix_split = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(film_mask.outputs["Result"], mix_split.inputs["Fac"])
    nt.links.new(mix_upper.outputs["Shader"], mix_split.inputs[1])
    nt.links.new(m_lower.outputs["Shader"], mix_split.inputs[2])

    # Shadow rays pass cleanly through so interior & poster still get crisp illumination
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_split.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(trans_up.outputs["BSDF"], mix_sh.inputs[2])

    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def upgrade_glass_frames_and_glossy_reflections(col_placeholder: bpy.types.Collection) -> None:
    """Upgrade all glass materials with 2K micro-dust realism, Pet Shop frosted film, brighter metallic
    silver aluminum window frames, and glossy-only invisible neighborhood reflections!
    """
    # 1. Realistic micro-dust glass shaders
    _build_realistic_arch_glass(
        "Mat_S7_Glass_283Clear",
        trans_rgb=(242, 248, 250), refl_rgb=(218, 236, 248),
        base_refl=0.14, fresnel_boost=0.46, dust_rough_scale=0.95, tile_scale=0.70, grime_mix=0.07,
    )
    _build_realistic_arch_glass(
        "Mat_S7_Glass_StoreClear",
        trans_rgb=(244, 248, 248), refl_rgb=(220, 236, 248),
        base_refl=0.18, fresnel_boost=0.44, dust_rough_scale=1.00, tile_scale=0.75, grime_mix=0.08,
    )
    _build_realistic_arch_glass(
        "Mat_S7_Glass_CleanBlueGrey",
        trans_rgb=(198, 214, 228), refl_rgb=(204, 224, 240),
        base_refl=0.24, fresnel_boost=0.48, dust_rough_scale=1.05, tile_scale=0.70, grime_mix=0.10,
    )

    # Assign split frosted glass to Pet Shop North Storefront (slot 1)
    mat_pet_split = _build_petshop_split_frosted_glass()
    pet_frame = bpy.data.objects.get("Step7_1F_PetShop_NorthFrame")
    if pet_frame is not None and len(pet_frame.data.materials) >= 2:
        pet_frame.data.materials[1] = mat_pet_split

    # Place exterior glass vinyl lettering S06 (`Dogs & Cats / pet shop`) cleanly on the FRONT face of the glass
    # (Y = 3.816 m, safely clear of mullions & doors, NEVER buried behind the frosted privacy film!)
    for s6_nm in ("Step7_Sign_S06_Dogs", "Step7_Sign_S06_AmpCats", "Step7_Sign_S06_PetShop"):
        o6 = bpy.data.objects.get(s6_nm)
        if o6 is not None:
            for v in o6.data.vertices:
                v.co.y = 3.816
            o6.data.update()

    # 2. Brighten & sharpen metallic aluminum window frames (aligns with bright crisp silver frames in 00018.jpg!)
    make_gouache_mat(
        "Mat_S7_Alum_Frame", (222, 228, 234), (242, 246, 250),
        rough=0.22, metallic=0.64, spec_ior=0.66, noise_scale=3.5, ao_soft=0.04, bump_strength=0.002,
    )
    make_gouache_mat(
        "Mat_S7_Alum_WaterSill", (204, 212, 220), (224, 232, 238),
        rough=0.26, metallic=0.58, spec_ior=0.62, noise_scale=3.0, ao_soft=0.04, bump_strength=0.002,
    )

    # 3. Make 2F trailing ivy sparkle slightly brighter in daylight
    mat_ivy = bpy.data.materials.get("Mat_S7_Ivy_LeafSun")
    if mat_ivy and mat_ivy.use_nodes:
        bsdf = next((n for n in mat_ivy.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            bsdf.inputs["Roughness"].default_value = 0.42

    # 4. Glossy-Only Invisible Street Surroundings Reflection!
    #    100% invisible to camera, diffuse, shadow & viewport -> ONLY visible inside window glass reflections!
    col_placeholder.hide_viewport = True
    col_placeholder.hide_render = False
    for po in col_placeholder.objects:
        po.hide_viewport = True
        po.hide_render = False
        po.visible_camera = False
        po.visible_diffuse = False
        po.visible_shadow = False
        po.visible_transmission = False
        po.visible_volume_scatter = False
        po.visible_glossy = True


# =============================================================================
# 3. HERO 5-TIER PET SHOP WIRE RACK + SCULPTED RIBBED POTS & 3D BOTANICAL LEAVES
# =============================================================================
def _add_uv_box_bm(
    bm: bmesh.types.BMesh,
    uv_layer,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    uv_rect: tuple[float, float, float, float],
    mat_index: int,
    bevel_r: float = 0.0,
) -> None:
    """Create a beveled box whose front (+Y) and side faces map cleanly into a chosen UV atlas quadrant!"""
    verts_before = set(bm.verts)
    faces_before = set(bm.faces)
    add_box_bm(bm, p0, p1, bevel_r=bevel_r, mat_index=mat_index)
    new_faces = [f for f in bm.faces if f not in faces_before]
    u0, v0, u1, v1 = uv_rect
    x0, y0, z0 = p0
    x1, y1, z1 = p1
    dx = max(x1 - x0, 1e-4)
    dz = max(z1 - z0, 1e-4)
    for f in new_faces:
        for lp in f.loops:
            co = lp.vert.co
            tx = max(0.0, min(1.0, (co.x - x0) / dx))
            tz = max(0.0, min(1.0, (co.z - z0) / dz))
            # Flip X on +Y front face so graphics read left-to-right from +Y camera!
            lp[uv_layer].uv = (u1 - tx * (u1 - u0), v0 + tz * (v1 - v0))


def _add_3d_sculpted_leaf(
    bm: bmesh.types.BMesh,
    origin: Vector,
    yaw: float,
    pitch: float,
    roll: float,
    length: float,
    width: float,
    arch: float,
    mat_index: int,
) -> None:
    """Sculpt a true 3D curved botanical pointed-oval leaf blade with central V-fold & organic droop!"""
    rot = Euler((pitch, roll, yaw), "XYZ").to_matrix()
    # Local +Y is leaf length axis, +X width, +Z arch/fold
    pts_local = [
        Vector((0.0, 0.0, 0.0)),                                  # 0: stem base
        Vector((-width * 0.44, length * 0.34, arch * 0.65)),      # 1: left lower
        Vector((0.0,           length * 0.38, arch * 0.42)),      # 2: midrib lower (slight V crease)
        Vector((width * 0.44,  length * 0.34, arch * 0.65)),      # 3: right lower
        Vector((-width * 0.36, length * 0.72, arch * 0.38)),      # 4: left upper
        Vector((0.0,           length * 0.75, arch * 0.22)),      # 5: midrib upper
        Vector((width * 0.36,  length * 0.72, arch * 0.38)),      # 6: right upper
        Vector((0.0,           length,       -arch * 0.35)),      # 7: drooping pointed tip
    ]
    vs = [bm.verts.new(origin + rot @ lp) for lp in pts_local]
    quads = [
        (vs[0], vs[1], vs[2]),
        (vs[0], vs[2], vs[3]),
        (vs[1], vs[4], vs[5], vs[2]),
        (vs[2], vs[5], vs[6], vs[3]),
        (vs[4], vs[7], vs[5]),
        (vs[5], vs[7], vs[6]),
    ]
    for q in quads:
        try:
            f = bm.faces.new(q)
            f.material_index = mat_index
            f.smooth = True
        except ValueError:
            pass


def _make_botanical_leaf_mat(name: str, col_a: tuple[int, int, int], col_b: tuple[int, int, int], transl: float = 0.28) -> bpy.types.Material:
    mat, nt = _new_mat(name)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.34
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.46
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.25
        bsdf.inputs["Coat Roughness"].default_value = 0.22

    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 9.0
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    rmp = nt.nodes.new("ShaderNodeValToRGB")
    rmp.color_ramp.elements[0].color = srgb(*col_a)
    rmp.color_ramp.elements[1].color = srgb(*col_b)
    nt.links.new(ns.outputs["Fac"], rmp.inputs["Fac"])
    nt.links.new(rmp.outputs["Color"], bsdf.inputs["Base Color"])

    tr = nt.nodes.new("ShaderNodeBsdfTranslucent")
    nt.links.new(rmp.outputs["Color"], tr.inputs["Color"])
    mx = nt.nodes.new("ShaderNodeMixShader")
    mx.inputs["Fac"].default_value = transl
    nt.links.new(bsdf.outputs["BSDF"], mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
    return mat


def rebuild_hero_pet_rack_pots_and_notices(col_street: bpy.types.Collection) -> None:
    """Replace blocky Pet Shop rack & flat pot foliage with close-up hero 00018.jpg craftsmanship!"""
    for nm in ("Step8_Street_PetShopRackAndPots", "Step8_Street_PetShopPlanterFoliage", "Step9_1_PetShop_ExtraNotices"):
        o = bpy.data.objects.get(nm)
        if o is not None:
            bpy.data.objects.remove(o, do_unlink=True)

    # Materials
    m_bronze = bpy.data.materials["Mat_S8v42_PetRackBronze"]
    m_cream = bpy.data.materials["Mat_S8v42_PetPackCream"]
    m_berry = make_gouache_mat("Mat_S91_CatIgloo_Plum", (166, 98, 128), (194, 122, 152), rough=0.84, noise_scale=18.0, ao_soft=0.07, bump_strength=0.024)
    m_sage = make_gouache_mat("Mat_S91_CatIgloo_Mint", (112, 174, 146), (140, 200, 172), rough=0.84, noise_scale=18.0, ao_soft=0.07, bump_strength=0.024)
    m_inside = bpy.data.materials["Mat_S8v42_PetDomeInside"]
    m_fleece = make_gouache_mat("Mat_S91_CatIgloo_Fleece", (242, 236, 224), (252, 248, 238), rough=0.92, noise_scale=24.0, ao_soft=0.04, bump_strength=0.02)
    m_pack_atlas = make_sign_mat("Mat_S91_PetRack_PackAtlas", PET_ATLAS_TEX, use_alpha=False, rough=0.46, emit_strength=0.0, coat=0.14)
    m_pot_clay = make_gouache_mat("Mat_S91_TerracottaRibbed", (186, 108, 68), (212, 130, 86), rough=0.72, noise_scale=12.0, aniso_xyz=(1.0, 1.0, 4.0), ao_soft=0.08, bump_strength=0.026)
    m_soil = bpy.data.materials["Mat_S8v42_PlanterSoil"]

    bm = bmesh.new()
    uv0 = bm.loops.layers.uv.new("UVMap")
    # 0=bronze, 1=cream, 2=berry, 3=sage, 4=inside, 5=fleece, 6=pack_atlas, 7=pot_clay, 8=soil

    # --- A. HERO 5-TIER SLIM WIRE PET SHOP DISPLAY RACK (X[1.46..2.30], Y[3.88..4.26], Z[0.00..1.58]) ---
    rx0, rx1 = 1.460, 2.300
    ry0, ry1 = 3.885, 4.260
    # Elevated corner steel tubes with little rubber foot pads
    for px in (rx0 + 0.012, rx1 - 0.012):
        for py in (ry0 + 0.012, ry1 - 0.012):
            add_cyl_bm(bm, (px, py, 0.000), (px, py, 0.024), 0.015, 0.013, seg=10, mat_index=0)
            add_cyl_bm(bm, (px, py, 0.024), (px, py, 1.380), 0.010, 0.010, seg=10, mat_index=0)
    # Side wire lattice grid (authentic open metal display rack!)
    for sz_r in (0.10, 0.28, 0.46, 0.64, 0.82, 1.00, 1.18, 1.36):
        add_cyl_bm(bm, (rx0 + 0.012, ry0 + 0.012, sz_r), (rx0 + 0.012, ry1 - 0.012, sz_r), 0.005, 0.005, seg=6, mat_index=0)
        add_cyl_bm(bm, (rx1 - 0.012, ry0 + 0.012, sz_r), (rx1 - 0.012, ry1 - 0.012, sz_r), 0.005, 0.005, seg=6, mat_index=0)
    for wy in (ry0 + 0.11, ry0 + 0.21, ry0 + 0.31):
        add_cyl_bm(bm, (rx0 + 0.012, wy, 0.10), (rx0 + 0.012, wy, 1.36), 0.004, 0.004, seg=6, mat_index=0)
        add_cyl_bm(bm, (rx1 - 0.012, wy, 0.10), (rx1 - 0.012, wy, 1.36), 0.004, 0.004, seg=6, mat_index=0)
    # Top arched side rails framing the cat beds
    add_cyl_bm(bm, (rx0 + 0.012, ry0 + 0.012, 1.38), (rx1 - 0.012, ry0 + 0.012, 1.38), 0.008, 0.008, seg=8, mat_index=0)

    # 5 Wire-Framed Shelves with slim front retainer rods
    shelf_zs = (0.090, 0.385, 0.665, 0.945, 1.225)
    for sz in shelf_zs:
        add_box_bm(bm, (rx0, ry0, sz), (rx1, ry1, sz + 0.015), bevel_r=0.003, mat_index=0)
        # Front thin lip wire bar
        add_cyl_bm(bm, (rx0 + 0.010, ry1 - 0.008, sz + 0.044), (rx1 - 0.010, ry1 - 0.008, sz + 0.044), 0.0045, 0.0045, seg=6, mat_index=0)

    # Tier 1 (Bottom, Z=0.105..0.365): 3 double-stacked pillowed yellow/navy/white bulk pet pad packs! (Quadrant BR: u[0.5..1.0], v[0.0..0.5])
    uv_br = (0.51, 0.01, 0.99, 0.49)
    for ci in range(3):
        bx0 = rx0 + 0.025 + ci * 0.268
        bx1 = bx0 + 0.246
        for stack_i in range(2):
            bz0 = 0.106 + stack_i * 0.120
            _add_uv_box_bm(bm, uv0, (bx0, ry0 + 0.03, bz0), (bx1, ry1 - 0.02, bz0 + 0.112), uv_br, mat_index=6, bevel_r=0.014)

    # Tier 2 (Z=0.400..0.640): 3 crisp cobalt royal-blue pet food boxes! (Quadrant BL: u[0.0..0.5], v[0.0..0.5])
    uv_bl = (0.01, 0.01, 0.49, 0.49)
    for ci in range(3):
        bx0 = rx0 + 0.030 + ci * 0.264
        bx1 = bx0 + 0.240
        _add_uv_box_bm(bm, uv0, (bx0, ry0 + 0.04, 0.401), (bx1, ry1 - 0.025, 0.625), uv_bl, mat_index=6, bevel_r=0.010)

    # Tier 3 (Z=0.680..0.920): 3 plump stand-up lavender/indigo & cream pet food pouches! (Quadrant TR: u[0.5..1.0], v[0.5..1.0])
    uv_tr = (0.51, 0.51, 0.99, 0.99)
    for ci in range(3):
        bx0 = rx0 + 0.032 + ci * 0.262
        bx1 = bx0 + 0.236
        _add_uv_box_bm(bm, uv0, (bx0, ry0 + 0.05, 0.681), (bx1, ry1 - 0.030, 0.910), uv_tr, mat_index=6, bevel_r=0.016)

    # Tier 4 (Z=0.960..1.200): 7 crisp colorful pet-care blister pouches/bottles! (Quadrant TL: u[0.0..0.5], v[0.5..1.0])
    uv_tl = (0.01, 0.51, 0.49, 0.99)
    for bi in range(7):
        bx0 = rx0 + 0.032 + bi * 0.112
        bx1 = bx0 + 0.096
        _add_uv_box_bm(bm, uv0, (bx0, ry0 + 0.09, 0.962), (bx1, ry1 - 0.035, 1.185), uv_tl, mat_index=6, bevel_r=0.008)

    # Tier 5 (Top, Z=1.240..1.585): Plush Quilted Twin Cat Igloo Beds (double-depth front + rear!)
    for row_dy, sc_row in [(0.02, 1.00), (-0.12, 0.92)]:
        for bx, m_dome in [(1.685, 2), (2.085, 3)]:
            by = 4.10 + row_dy
            bz = 1.242
            # Sculpted pillowy quilted dome using 10-lobe pleated rings!
            rings = [
                (0.000, 0.165), (0.035, 0.190), (0.095, 0.198), (0.160, 0.192),
                (0.220, 0.172), (0.275, 0.136), (0.318, 0.088), (0.345, 0.036),
            ]
            for k in range(len(rings) - 1):
                z_a, r_a = bz + rings[k][0] * sc_row, rings[k][1] * sc_row
                z_b, r_b = bz + rings[k + 1][0] * sc_row, rings[k + 1][1] * sc_row
                add_cyl_bm(bm, (bx, by, z_a), (bx, by, z_b), r_a, r_b, seg=22, mat_index=m_dome)
            # Plush vertical quilted pleats around dome crown
            for pi in range(9):
                ang = math.radians(-110 + pi * 27.5)
                px_p = bx + math.cos(ang) * 0.172 * sc_row
                py_p = by + math.sin(ang) * 0.172 * sc_row
                if py_p > by + 0.06 and abs(px_p - bx) < 0.08:
                    continue
                add_cyl_bm(bm, (px_p, py_p, bz + 0.03), (bx + math.cos(ang) * 0.07, by + math.sin(ang) * 0.07, bz + 0.31 * sc_row), 0.024 * sc_row, 0.015 * sc_row, seg=8, mat_index=m_dome)
            if row_dy >= 0.0:
                # Plush rolled cream/matching doorway arch + deep dark cat cave + cozy fleece inner pillow!
                add_cyl_bm(bm, (bx, by + 0.145, bz + 0.112), (bx, by + 0.196, bz + 0.112), 0.096, 0.090, seg=18, mat_index=5)
                add_cyl_bm(bm, (bx, by + 0.155, bz + 0.106), (bx, by + 0.200, bz + 0.106), 0.072, 0.068, seg=18, mat_index=4)
                # Cozy cream fleece cushion peeking inside cave floor
                add_box_bm(bm, (bx - 0.062, by + 0.145, bz + 0.038), (bx + 0.062, by + 0.204, bz + 0.076), bevel_r=0.014, mat_index=5)

    # --- B. HERO SCULPTED TERRACOTTA PLANTERS (matching Crop 2 of 00018.jpg!) ---
    # 1. Left Bulbous Ribbed Woven Terracotta Bowl (-1.26, 4.10)
    pot_x, pot_y = -1.260, 4.100
    bowl_rings = [
        (0.000, 0.115), (0.035, 0.155), (0.080, 0.192), (0.130, 0.212),
        (0.180, 0.215), (0.218, 0.206), (0.242, 0.214), (0.258, 0.204),
    ]
    for k in range(len(bowl_rings) - 1):
        add_cyl_bm(bm, (pot_x, pot_y, bowl_rings[k][0]), (pot_x, pot_y, bowl_rings[k + 1][0]), bowl_rings[k][1], bowl_rings[k + 1][1], seg=24, mat_index=7)
    # Subtle sculpted terracotta horizontal coils
    for rz, rr in [(0.075, 0.196), (0.128, 0.216), (0.178, 0.218), (0.236, 0.218)]:
        add_cyl_bm(bm, (pot_x, pot_y, rz - 0.008), (pot_x, pot_y, rz + 0.008), rr, rr, seg=24, mat_index=7)
    add_cyl_bm(bm, (pot_x, pot_y, 0.195), (pot_x, pot_y, 0.232), 0.188, 0.188, seg=20, mat_index=8)

    # 2. Right Low Sculpted Rectangular Terracotta Trough Planter (X[-2.08..-1.50], Y[3.93..4.24])
    add_box_bm(bm, (-2.06, 3.94, 0.000), (-1.51, 4.23, 0.165), bevel_r=0.012, mat_index=7)
    add_box_bm(bm, (-2.085, 3.92, 0.155), (-1.485, 4.25, 0.196), bevel_r=0.010, mat_index=7)
    add_box_bm(bm, (-2.03, 3.96, 0.162), (-1.54, 4.21, 0.192), mat_index=8)

    rack_obj = create_mesh_object(
        "Step8_Street_PetShopRackAndPots",
        bm,
        [m_bronze, m_cream, m_berry, m_sage, m_inside, m_fleece, m_pack_atlas, m_pot_clay, m_soil],
        col_street,
        preserve_uv0=True,
    )
    for f in rack_obj.data.polygons:
        f.use_smooth = True

    # --- C. TRUE 3D SCULPTED GLOSSY BOTANICAL LEAVES FOR BOTH PLANTERS (ZERO flat cards!) ---
    m_leaf_lime = _make_botanical_leaf_mat("Mat_S91_PotLeaf_BrightLime", (118, 184, 58), (156, 212, 74), transl=0.34)
    m_leaf_em = _make_botanical_leaf_mat("Mat_S91_PotLeaf_Emerald", (62, 134, 48), (94, 166, 64), transl=0.24)
    m_leaf_deep = _make_botanical_leaf_mat("Mat_S91_PotLeaf_Deep", (38, 90, 38), (58, 118, 48), transl=0.14)
    m_stem = make_gouache_mat("Mat_S91_PotStem", (68, 108, 42), (88, 132, 54), rough=0.72)

    bm_fl = bmesh.new()
    rng = random.Random(28391)
    # Left Round Bowl: Lush radiant 3-tier broadleaf houseplant (~82 individually sculpted 3D curved leaves!)
    for tier_z, n_lf, r_off, len_rng, wid_rng, pitch_rng, m_idx in [
        (0.24, 24, 0.08, (0.14, 0.21), (0.085, 0.125), (-0.10, 0.30), 2),  # lower spilling emerald-deep
        (0.31, 32, 0.06, (0.14, 0.22), (0.082, 0.122), ( 0.18, 0.62), 1),  # mid lush emerald
        (0.38, 28, 0.04, (0.12, 0.19), (0.072, 0.110), ( 0.45, 0.96), 0),  # upper bright lime sunlit crown!
    ]:
        for i in range(n_lf):
            yaw = (2.0 * math.pi * i / float(n_lf)) + rng.uniform(-0.22, 0.22)
            ox_l = pot_x + math.cos(yaw) * rng.uniform(0.01, r_off)
            oy_l = pot_y + math.sin(yaw) * rng.uniform(0.01, r_off)
            oz_l = tier_z + rng.uniform(-0.025, 0.035)
            # Slender stem stub
            add_cyl_bm(bm_fl, (pot_x + math.cos(yaw) * 0.02, pot_y + math.sin(yaw) * 0.02, 0.21), (ox_l, oy_l, oz_l), 0.005, 0.003, seg=5, mat_index=3)
            _add_3d_sculpted_leaf(
                bm_fl, Vector((ox_l, oy_l, oz_l)),
                yaw=yaw - math.pi * 0.5,
                pitch=rng.uniform(*pitch_rng),
                roll=rng.uniform(-0.28, 0.28),
                length=rng.uniform(*len_rng),
                width=rng.uniform(*wid_rng),
                arch=rng.uniform(0.022, 0.045),
                mat_index=m_idx,
            )

    # Right Rectangular Trough: Dense lush herb/boxwood cushion (~145 compact sculpted 3D leaves!)
    for _ in range(145):
        lx = rng.uniform(-2.04, -1.52)
        ly = rng.uniform(3.96, 4.21)
        # Dome mound height profile
        nx = (lx - (-1.78)) / 0.28
        ny = (ly - 4.085) / 0.15
        mound = max(0.0, 1.0 - 0.52 * (nx * nx + ny * ny))
        lz = 0.195 + mound * rng.uniform(0.04, 0.155)
        m_i = 0 if lz > 0.295 else (1 if lz > 0.24 else 2)
        _add_3d_sculpted_leaf(
            bm_fl, Vector((lx, ly, lz)),
            yaw=rng.uniform(0.0, 2.0 * math.pi),
            pitch=rng.uniform(0.10, 0.88),
            roll=rng.uniform(-0.35, 0.35),
            length=rng.uniform(0.055, 0.095),
            width=rng.uniform(0.036, 0.058),
            arch=rng.uniform(0.010, 0.022),
            mat_index=m_i,
        )

    create_mesh_object(
        "Step8_Street_PetShopPlanterFoliage",
        bm_fl,
        [m_leaf_lime, m_leaf_em, m_leaf_deep, m_stem],
        col_street,
        uv_scale=1.0,
    )

    # --- D. PET SHOP EXTRA AUTHENTIC GLASS NOTICES (matching 00018.jpg Crops 1 & 2!) ---
    m_notice_w = make_gouache_mat("Mat_S91_PetNotice_White", (236, 234, 226), (244, 242, 236), rough=0.68, ao_soft=0.02, bump_strength=0.0)
    m_notice_b = make_gouache_mat("Mat_S91_PetNotice_Line", (96, 102, 112), (112, 118, 128), rough=0.72, ao_soft=0.0, bump_strength=0.0)
    bm_nt = bmesh.new()
    # 1. Small white store-hours card above pet rack (Crop 1, X[1.64..2.06], Z[1.92..2.15])
    add_box_bm(bm_nt, (1.64, 3.712, 1.92), (2.06, 3.718, 2.15), mat_index=0)
    add_box_bm(bm_nt, (1.70, 3.718, 2.06), (2.00, 3.720, 2.085), mat_index=1)
    add_box_bm(bm_nt, (1.72, 3.718, 1.99), (1.98, 3.720, 2.012), mat_index=1)
    # 2. Clean vertical white poster/notice sheet inside right glass next to S07 (Crop 2, X[-0.86..-0.30], Z[0.64..1.54])
    add_box_bm(bm_nt, (-0.86, 3.575, 0.64), (-0.30, 3.583, 1.54), mat_index=0)
    create_mesh_object("Step9_1_PetShop_ExtraNotices", bm_nt, [m_notice_w, m_notice_b], col_street, uv_scale=1.0)


# =============================================================================
# 4. OPTION 2: LOWERED & SLIMMED WEST `靴屋` SIGNBOARD (Z[2.52, 4.18], 0% STRETCH!)
# =============================================================================
def apply_option2_lower_kutsuya_sign() -> dict:
    """Lower S08 Kutsuya signboard cleanly under 2F west lanterns (Z[2.52, 4.18], 3.00 x 1.66 m)
    matching 00018/00319 staircase harmony with S09 本 & S10 BOOKS DVD, with 0% glyph stretch & 0 collision!
    """
    z_bot_new = 2.520
    z_top_new = 4.180

    # 1. Update Step7_Sign_S08_Kutsuya vertical vertex bounds cleanly & assign exact 1.80:1 texture
    s08 = bpy.data.objects.get("Step7_Sign_S08_Kutsuya")
    if s08 is not None:
        zs = [v.co.z for v in s08.data.vertices]
        z_min_old, z_max_old = min(zs), max(zs)
        for v in s08.data.vertices:
            t = (v.co.z - z_min_old) / max(z_max_old - z_min_old, 1e-5)
            v.co.z = z_bot_new + t * (z_top_new - z_bot_new)
        s08.data.update()
        mat_s08 = make_sign_mat("Mat_S7_Sign_S08_Kutsuya", S08_LOW_TEX, use_alpha=False, rough=0.48, emit_strength=0.0)
        s08.data.materials.clear()
        s08.data.materials.append(mat_s08)

    # 2. Trim the upper signboard backing box inside Gate1B_1F_KutsuyaAwning (preserving awning below Z=2.52!)
    aw = bpy.data.objects.get("Gate1B_1F_KutsuyaAwning")
    if aw is not None:
        for v in aw.data.vertices:
            if v.co.z > 2.68:
                # Remap signboard backing verts from old [2.75..4.70] -> [2.52..4.185]
                t = max(0.0, min(1.0, (v.co.z - 2.75) / (4.70 - 2.75)))
                v.co.z = z_bot_new + t * (z_top_new + 0.005 - z_bot_new)
        aw.data.update()

    return {"S08_Kutsuya_new_z": [z_bot_new, z_top_new], "height_m": round(z_top_new - z_bot_new, 3), "texture": str(S08_LOW_TEX)}


# =============================================================================
# 5. GRACEFUL ORIGINAL-ALIGNED ZELKOVA STREET TREES (00018.jpg + DAPPLED SHADOWS!)
# =============================================================================
def _build_graceful_zelkova_v91(
    name: str,
    base_xy: tuple[float, float],
    height: float,
    canopy_r: float,
    lean_xy: tuple[float, float],
    seed: int,
    mat_bark: bpy.types.Material,
    mat_sun: bpy.types.Material,
    mat_shad: bpy.types.Material,
    col: bpy.types.Collection,
    clamp_y_min: float | None = None,
    clamp_x_min: float | None = None,
    clamp_x_max: float | None = None,
    min_leaf_z: float = 2.65,
    extra_high_east_reach: bool = False,
) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Build a taller, lighter, airy multi-tier anime Zelkova tree with delicate outer twig sprays
    that filter warm night light and cast crisp dappled shadows on the Pet Shop frosted glass!
    """
    rng = random.Random(seed)
    bx, by = base_xy
    lx, ly = lean_xy

    bm_tr = bmesh.new()
    z_fork = height * 0.30
    n_tseg = 8
    trunk_pts = []
    for i in range(n_tseg + 1):
        t = i / float(n_tseg)
        sway_x = math.sin(t * math.pi * 1.1) * 0.14 + lx * (t ** 1.15)
        sway_y = math.cos(t * math.pi * 0.85) * 0.06 + ly * (t ** 1.15)
        pt = Vector((bx + sway_x, by + sway_y, -0.02 + z_fork * t))
        if clamp_y_min is not None:
            pt.y = max(pt.y, clamp_y_min + 0.16)
        trunk_pts.append(pt)

    add_cyl_bm(bm_tr, (bx, by, -0.02), tuple(trunk_pts[1]), 0.215, 0.150, seg=12, mat_index=0)
    for i in range(1, n_tseg):
        r0 = 0.150 * (1.0 - 0.36 * ((i - 1) / float(n_tseg - 1)))
        r1 = 0.150 * (1.0 - 0.36 * (i / float(n_tseg - 1)))
        add_cyl_bm(bm_tr, tuple(trunk_pts[i]), tuple(trunk_pts[i + 1]), r0, r1, seg=10, mat_index=0)

    fork_top = trunk_pts[-1]
    leaf_anchors: list[tuple[Vector, float, bool]] = []
    n_br = 9
    for bi in range(n_br):
        ang = (2.0 * math.pi * bi / n_br) + rng.uniform(-0.20, 0.20)
        rad = canopy_r * rng.uniform(0.62, 1.05)
        bz_end = height * rng.uniform(0.68, 0.99)
        p_mid = fork_top + Vector((math.cos(ang) * rad * 0.46, math.sin(ang) * rad * 0.46, (bz_end - fork_top.z) * 0.50))
        p_tip = fork_top + Vector((math.cos(ang) * rad, math.sin(ang) * rad, bz_end - fork_top.z))
        ang2 = ang + rng.uniform(-0.62, 0.62)
        p_sub = p_mid + Vector((math.cos(ang2) * rad * 0.48, math.sin(ang2) * rad * 0.48, rng.uniform(0.55, 1.25)))

        for pt in (p_mid, p_tip, p_sub):
            if clamp_y_min is not None:
                pt.y = max(pt.y, clamp_y_min + 0.36)
            if clamp_x_min is not None:
                pt.x = max(pt.x, clamp_x_min + 0.36)
            if clamp_x_max is not None:
                pt.x = min(pt.x, clamp_x_max - 0.36)

        add_cyl_bm(bm_tr, tuple(fork_top), tuple(p_mid), 0.076, 0.044, seg=8, mat_index=0)
        add_cyl_bm(bm_tr, tuple(p_mid), tuple(p_tip), 0.044, 0.018, seg=6, mat_index=0)
        add_cyl_bm(bm_tr, tuple(p_mid), tuple(p_sub), 0.036, 0.014, seg=5, mat_index=0)
        is_sun = (p_tip.z > height * 0.72) or (p_tip.y > by)
        leaf_anchors.append((p_mid, 0.78, False))
        leaf_anchors.append((p_tip, 0.88, is_sun))
        leaf_anchors.append((p_sub, 0.76, True))

    if extra_high_east_reach:
        add_cyl_bm(bm_tr, (-7.45, 5.10, 5.20), (-6.30, 5.25, 6.25), 0.040, 0.020, seg=6, mat_index=0)
        add_cyl_bm(bm_tr, (-6.30, 5.25, 6.25), (-5.60, 5.45, 7.05), 0.020, 0.011, seg=5, mat_index=0)
        add_cyl_bm(bm_tr, (-7.30, 4.95, 5.85), (-6.10, 5.15, 7.20), 0.034, 0.016, seg=6, mat_index=0)

    trunk_obj = create_mesh_object(f"{name}_Trunk", bm_tr, [mat_bark], col, uv_scale=0.6)
    trunk_obj["category"] = "step8_tree_trunk"

    bm_lf = bmesh.new()
    uv0 = bm_lf.loops.layers.uv.new("UVMap")
    # Airy layered clusters: mix medium inner clusters + delicate smaller outer sprays (feathery anime silhouette!)
    for tip, sc, is_sun in leaf_anchors:
        for k_c in range(3):
            c = tip + Vector((rng.uniform(-0.56, 0.56), rng.uniform(-0.48, 0.48), rng.uniform(-0.36, 0.48)))
            c.z = max(c.z, min_leaf_z + 0.35)
            if clamp_y_min is not None:
                c.y = max(c.y, clamp_y_min + 0.40)
            if clamp_x_min is not None:
                c.x = max(c.x, clamp_x_min + 0.38)
            if clamp_x_max is not None:
                c.x = min(c.x, clamp_x_max - 0.38)
            sz_fac = 0.76 if k_c == 2 else 0.94
            m_idx = 0 if (is_sun or c.z > height * 0.64 or rng.random() < 0.48) else 1
            _add_crossed_foliage_cluster(
                bm_lf, uv0, c,
                size_xy=0.92 * sc * sz_fac, size_z=0.78 * sc * sz_fac,
                uv_rect=LEAF_ATLAS_REGIONS[rng.randrange(len(LEAF_ATLAS_REGIONS))],
                rng=rng, mat_index=m_idx,
                clamp_y_min=clamp_y_min, clamp_x_min=clamp_x_min, clamp_x_max=clamp_x_max, clamp_z_min=min_leaf_z,
            )

    # Graceful airy crown topper
    for _ in range(12):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        rad = rng.uniform(0.18, canopy_r * 0.78)
        c = Vector((bx + lx + math.cos(ang) * rad, by + ly + math.sin(ang) * rad, rng.uniform(height * 0.70, height * 1.04)))
        if clamp_y_min is not None:
            c.y = max(c.y, clamp_y_min + 0.40)
        if clamp_x_min is not None:
            c.x = max(c.x, clamp_x_min + 0.38)
        if clamp_x_max is not None:
            c.x = min(c.x, clamp_x_max - 0.38)
        _add_crossed_foliage_cluster(
            bm_lf, uv0, c,
            size_xy=0.98, size_z=0.82,
            uv_rect=LEAF_ATLAS_REGIONS[rng.randrange(len(LEAF_ATLAS_REGIONS))],
            rng=rng, mat_index=0,
            clamp_y_min=clamp_y_min, clamp_x_min=clamp_x_min, clamp_x_max=clamp_x_max, clamp_z_min=min_leaf_z,
        )

    if extra_high_east_reach:
        for cx, cy, cz, sc, m_idx in [
            (-6.12, 5.20, 5.85, 0.90, 1), (-5.78, 5.35, 6.20, 0.86, 0), (-5.64, 5.50, 6.70, 0.92, 0),
            (-5.90, 4.85, 6.55, 0.88, 1), (-5.60, 5.15, 7.10, 0.94, 0), (-5.88, 5.60, 7.45, 0.96, 0),
            (-5.58, 5.35, 7.70, 0.86, 0), (-6.08, 5.25, 8.05, 0.98, 0), (-5.78, 4.95, 7.95, 0.90, 1),
            (-5.68, 5.75, 6.35, 0.84, 0), (-5.82, 4.65, 5.60, 0.82, 1), (-5.60, 5.25, 5.55, 0.80, 0),
        ]:
            _add_crossed_foliage_cluster(
                bm_lf, uv0, Vector((cx, cy, cz)),
                size_xy=sc, size_z=sc * 0.82,
                uv_rect=LEAF_ATLAS_REGIONS[rng.randrange(len(LEAF_ATLAS_REGIONS))],
                rng=rng, mat_index=m_idx,
                clamp_x_max=-5.240, clamp_z_min=4.850,
            )

    canopy_obj = create_mesh_object(f"{name}_Canopy", bm_lf, [mat_sun, mat_shad], col, preserve_uv0=True)
    canopy_obj["category"] = "step8_tree_canopy"
    return trunk_obj, canopy_obj


def rebuild_hero_trees_aligned_00018(col_street: bpy.types.Collection) -> list[str]:
    """Rebuild left 2 main trees & right west-alley trees with natural 00018.jpg alignment & airy feathery crowns
    while keeping STRICT Y >= 5.08 m, X_min >= 2.22 m (Tree 02), X_max <= -5.24 m (West R1), tree_intrusions == 0!
    """
    mat_bark = bpy.data.materials["Mat_S8v42_TreeBark"]
    mat_sun = bpy.data.materials["Mat_S8v42_TreeLeaf_Sunlit"]
    mat_shad = bpy.data.materials["Mat_S8v42_TreeLeaf_Shadow"]

    for nm in (
        "Step8_Tree_NorthLeft_01_Trunk", "Step8_Tree_NorthLeft_01_Canopy",
        "Step8_Tree_NorthLeft_02_Trunk", "Step8_Tree_NorthLeft_02_Canopy",
        "Step8_Tree_WestAlley_R1_Trunk", "Step8_Tree_WestAlley_R1_Canopy",
    ):
        o = bpy.data.objects.get(nm)
        if o is not None:
            bpy.data.objects.remove(o, do_unlink=True)

    # Tree 01 (Far-left main Zelkova): shifted slightly closer to left frame edge & taller airy crown!
    # Strictly Y >= 5.52 m so high crown cleanly clears 3F roof north eave (Y_EAVE_N = 5.424 m)!
    t1_tr, t1_cn = _build_graceful_zelkova_v91(
        "Step8_Tree_NorthLeft_01",
        base_xy=(10.10, 6.42),
        height=9.85,
        canopy_r=2.45,
        lean_xy=(-0.18, 0.16),
        seed=28351,
        mat_bark=mat_bark, mat_sun=mat_sun, mat_shad=mat_shad, col=col_street,
        clamp_y_min=5.520,
        min_leaf_z=2.95,
    )
    # Tree 02 (Mid-left Zelkova right between Dry Cleaner & Pet Shop corridor — exact 00018/00319 composition!)
    t2_tr, t2_cn = _build_graceful_zelkova_v91(
        "Step8_Tree_NorthLeft_02",
        base_xy=(4.65, 6.32),
        height=8.95,
        canopy_r=2.30,
        lean_xy=(-0.22, 0.14),
        seed=28352,
        mat_bark=mat_bark, mat_sun=mat_sun, mat_shad=mat_shad, col=col_street,
        clamp_y_min=5.520,
        clamp_x_min=2.220,
        min_leaf_z=2.65,
    )
    # West Alley Front Tree R1 (top-right natural foliage frame in Z >= 4.85 m!)
    r1_tr, r1_cn = _build_graceful_zelkova_v91(
        "Step8_Tree_WestAlley_R1",
        base_xy=(-9.55, 4.90),
        height=8.90,
        canopy_r=2.05,
        lean_xy=(0.25, -0.08),
        seed=28353,
        mat_bark=mat_bark, mat_sun=mat_sun, mat_shad=mat_shad, col=col_street,
        clamp_x_max=-6.200,
        min_leaf_z=2.95,
        extra_high_east_reach=True,
    )
    return [t1_tr.name, t1_cn.name, t2_tr.name, t2_cn.name, r1_tr.name, r1_cn.name]
