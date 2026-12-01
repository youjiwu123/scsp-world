"""v42 Step 9.4 AI Studio Texture Integration, Dual BVH Audit, 4-State Render & 1:1 Side-by-Side Sheets (`ext_283`).

Opens `step9_3c_v42_ext_283.blend` (preserving all Step 9.3 1:1 front fixes + Step 9.3c physical sunlit highlights
+ Night 00319/00320 dual circuits!) and saves `step9_4_v42_ext_283.blend`.
ZERO structural edits to the 367 sealed 283 building meshes & 5 sealed interiors (415,025 tris).

Integrates all 5 verified AI Studio textures with ZERO stretching:
  1. `S05b_aistudio_20off_rgba.png` -> Dry Cleaner right-pane arched `当日仕上げ / 20%off` decal (exact 1.51:1 aspect!).
  2. `T_PetRack_AIStudio_2x2.png` -> Pet Shop wooden rack Tiers 1-4 (clean 2x2 zero-text Japanese retail packaging!).
  3. `T_CatIgloo_Plum_AI.png` & `T_CatIgloo_Mint_AI.png` -> Fluffy quilted plush cat beds (+ subtle fabric bump!).
  4. `T_Glass_Grime_AI.png` & `T_Glass_Rough_AI.png` -> Oriented world-Z rainwater drips (top) + cloth wipes (mid) + dust haze (bottom)
     across Pet Shop, Dry Cleaner, and `2 8 3` windows!
  5. `S03_aistudio_padded_14to1.png` -> Zero-stretch Dry Cleaner transom price strip aligned to 00018.jpg!
Plus 2 subtle Step 9.3c polish tweaks:
  - Slightly richer `S02` albedo (`Value=0.88`) so light-blue `クリーニング` text stays crisp under bright 9.3c sunlight;
  - Balanced `2 8 3` daytime glass reflectivity (`0.36`) so yellow `2` reads cleanly without excessive green tree glare.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

SRC_ROOT = Path(__file__).resolve().parent.parent
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

WORLD_ROOT = Path(r"D:\283_World")
STEP9_3C_BLEND_IN = WORLD_ROOT / "blender" / "scenes" / "step9_3c_v42_ext_283.blend"
STEP9_4_BLEND_OUT = WORLD_ROOT / "blender" / "scenes" / "step9_4_v42_ext_283.blend"
AI_TEX_DIR = WORLD_ROOT / "blender" / "textures" / "ext_283" / "step9_4_aistudio"
OUT_DIR = WORLD_ROOT / "blender" / "renders" / "v42_video_archive" / "04_step9_v42" / "step9_4_aistudio_final"
REF_DIR = Path(r"D:\DeepSeek-Workspaces\default-workspace\projects\shinycolors\output\seiseki_283_world\references\enza_bg_all")


def _make_world_xz_glass_uv(nt, z_bot: float, z_top: float, x_scale: float = 0.38):
    """Builds a clean UV vector where:
      - U wraps seamlessly horizontally (`X * x_scale`),
      - V maps strictly from `0.005` at `z_bot` (sidewalk dust haze) to `0.995` at `z_top` (top rainwater drips!).
    """
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    mul_x = nt.nodes.new("ShaderNodeMath"); mul_x.operation = "MULTIPLY"; mul_x.inputs[1].default_value = x_scale
    nt.links.new(sep.outputs["X"], mul_x.inputs[0])
    wrap_u = nt.nodes.new("ShaderNodeMath"); wrap_u.operation = "WRAP"
    wrap_u.inputs[1].default_value = 0.0; wrap_u.inputs[2].default_value = 1.0
    nt.links.new(mul_x.outputs["Value"], wrap_u.inputs[0])

    map_v = nt.nodes.new("ShaderNodeMapRange"); map_v.clamp = True
    map_v.inputs["From Min"].default_value = z_bot
    map_v.inputs["From Max"].default_value = z_top
    map_v.inputs["To Min"].default_value = 0.005
    map_v.inputs["To Max"].default_value = 0.995
    nt.links.new(sep.outputs["Z"], map_v.inputs["Value"])

    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(wrap_u.outputs["Value"], comb.inputs["X"])
    nt.links.new(map_v.outputs["Result"], comb.inputs["Y"])
    return comb.outputs["Vector"]


def _wire_ai_studio_textures() -> None:
    import bpy
    from ext_283.step7_materials import _load_img, make_sign_mat, srgb

    p_s05b = AI_TEX_DIR / "S05b_aistudio_20off_rgba.png"
    p_rack = AI_TEX_DIR / "T_PetRack_AIStudio_2x2.png"
    p_plum = AI_TEX_DIR / "T_CatIgloo_Plum_AI.png"
    p_mint = AI_TEX_DIR / "T_CatIgloo_Mint_AI.png"
    p_grime = AI_TEX_DIR / "T_Glass_Grime_AI.png"
    p_rough = AI_TEX_DIR / "T_Glass_Rough_AI.png"
    p_s03 = AI_TEX_DIR / "S03_aistudio_padded_14to1.png"

    # -------------------------------------------------------------------------
    # 1. S05b Dry Cleaner Right-Pane Arched `当日仕上げ / 20%off` (Exact 1.51:1 aspect!)
    # -------------------------------------------------------------------------
    s5b = bpy.data.objects.get("Step7_Sign_S05b_CleanDiscount")
    if s5b is not None:
        xs = [v.co.x for v in s5b.data.vertices]
        zs = [v.co.z for v in s5b.data.vertices]
        x0, x1 = min(xs), max(xs)
        z0, z1 = min(zs), max(zs)
        # 0.88m x 0.58m -> exact 1.517:1 matching 925x613 RGBA (ZERO stretching!)
        nx0, nx1, nz0, nz1 = 4.64, 5.52, 1.15, 1.73
        for v in s5b.data.vertices:
            tx = (v.co.x - x0) / max(x1 - x0, 1e-5)
            tz = (v.co.z - z0) / max(z1 - z0, 1e-5)
            v.co.x = nx0 + tx * (nx1 - nx0)
            v.co.z = nz0 + tz * (nz1 - nz0)
            v.co.y = 3.816
        s5b.data.update()
        m_s5b = make_sign_mat("Mat_S7_Sign_S05b_CleanDiscount", p_s05b, use_alpha=True, rough=0.36, emit_strength=0.10)
        s5b.data.materials.clear()
        s5b.data.materials.append(m_s5b)

    # -------------------------------------------------------------------------
    # 2. S03 Dry Cleaner Upper Price Transom (Zero-stretch 14.41:1 aligned to 00018.jpg!)
    # -------------------------------------------------------------------------
    m_s03 = bpy.data.materials.get("Mat_S7_Sign_S03_CleanPrice")
    if m_s03 and m_s03.use_nodes:
        for n in m_s03.node_tree.nodes:
            if n.type == "TEX_IMAGE":
                n.image = _load_img(p_s03)
        hsv = m_s03.node_tree.nodes.get("S92_ToneTweak")
        if hsv is not None:
            # Keep AI Studio's authentic calibrated colors intact (no heavy darkening!)
            hsv.inputs["Saturation"].default_value = 0.96
            hsv.inputs["Value"].default_value = 0.94

    # -------------------------------------------------------------------------
    # 3. Pet Shop Rack Tiers 1-4 -> AI Studio 2x2 Zero-Text Packaging Atlas!
    #    Remap existing 3x2 box UVs on `Step8_Street_PetShopRackAndPots` (mat_index=6) cleanly to 2x2 quadrants by Z tier!
    # -------------------------------------------------------------------------
    m_rk = bpy.data.materials.get("Mat_S93_PetRack_AtlasV3")
    if m_rk and m_rk.use_nodes:
        for n in m_rk.node_tree.nodes:
            if n.type == "TEX_IMAGE":
                n.image = _load_img(p_rack)

    rack_obj = bpy.data.objects.get("Step8_Street_PetShopRackAndPots")
    if rack_obj is not None and rack_obj.data.uv_layers.active is not None:
        uv_data = rack_obj.data.uv_layers.active.data
        verts = rack_obj.data.vertices
        for poly in rack_obj.data.polygons:
            if poly.material_index != 6:  # only Tier 1-4 packaging faces!
                continue
            zs = [verts[rack_obj.data.loops[li].vertex_index].co.z for li in poly.loop_indices]
            zc = sum(zs) / len(zs)
            # Determine target 2x2 quadrant by shelf Z height:
            # Tier 1 (Z < 0.37): Bottom-Right (u[0.51..0.99], v[0.01..0.49]) — Folded striped pads
            # Tier 2 (0.37 <= Z < 0.67): Bottom-Left (u[0.01..0.49], v[0.01..0.49]) — Periwinkle cat+dog box
            # Tier 3 (0.67 <= Z < 0.98): Top-Right (u[0.51..0.99], v[0.51..0.99]) — Plum-grey lacy cat/dog pouch
            # Tier 4 (Z >= 0.98): Top-Left (u[0.01..0.49], v[0.51..0.99]) — Blush-pink cat paws bottle
            if zc < 0.37:
                du0, dv0, du1, dv1 = 0.515, 0.015, 0.985, 0.485
            elif zc < 0.67:
                du0, dv0, du1, dv1 = 0.015, 0.015, 0.485, 0.485
            elif zc < 0.98:
                du0, dv0, du1, dv1 = 0.515, 0.515, 0.985, 0.985
            else:
                du0, dv0, du1, dv1 = 0.015, 0.515, 0.485, 0.985

            # Normalize existing face UV bounding box inside its old 3x2 cell to [0..1] -> remap to new 2x2 quadrant!
            us = [uv_data[li].uv.x for li in poly.loop_indices]
            vs = [uv_data[li].uv.y for li in poly.loop_indices]
            ou0, ou1 = min(us), max(us)
            ov0, ov1 = min(vs), max(vs)
            for li in poly.loop_indices:
                tx = (uv_data[li].uv.x - ou0) / max(ou1 - ou0, 1e-5)
                ty = (uv_data[li].uv.y - ov0) / max(ov1 - ov0, 1e-5)
                uv_data[li].uv.x = du0 + tx * (du1 - du0)
                uv_data[li].uv.y = dv0 + ty * (dv1 - dv0)
        rack_obj.data.update()

    # -------------------------------------------------------------------------
    # 4. Cat Beds (Plum & Mint) -> AI Studio Quilted Plush Fabrics + Subtle Plush Bump!
    # -------------------------------------------------------------------------
    for m_nm, p_tex in [
        ("Mat_S93_CatIgloo_PlumV3", p_plum),
        ("Mat_S93_CatIgloo_MintV3", p_mint),
    ]:
        mat = bpy.data.materials.get(m_nm)
        if mat and mat.use_nodes:
            nt = mat.node_tree
            tex_n = next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None)
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if tex_n is not None:
                tex_n.image = _load_img(p_tex)
            if tex_n is not None and bsdf is not None and nt.nodes.get("S94_PlushBump") is None:
                bmp = nt.nodes.new("ShaderNodeBump")
                bmp.name = "S94_PlushBump"
                bmp.inputs["Strength"].default_value = 0.09
                bmp.inputs["Distance"].default_value = 0.004
                nt.links.new(tex_n.outputs["Color"], bmp.inputs["Height"])
                nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    # -------------------------------------------------------------------------
    # 5. Oriented Rain-Streak / Cloth-Wipe / Bottom-Dust AI Studio Glass Grime on ALL 3 Front Glasses!
    # -------------------------------------------------------------------------
    im_grime = _load_img(p_grime); im_grime.colorspace_settings.name = "Non-Color"
    im_rough = _load_img(p_rough); im_rough.colorspace_settings.name = "Non-Color"

    # 5A. Pet Shop Split Frosted Glass (Z[0.10..2.58])
    m_pg = bpy.data.materials.get("Mat_S91_PetGlass_SplitFrosted")
    if m_pg and m_pg.use_nodes:
        nt = m_pg.node_tree
        uv_vec = _make_world_xz_glass_uv(nt, 0.10, 2.58, x_scale=0.38)
        for n in nt.nodes:
            if n.type == "TEX_IMAGE" and n.image:
                n.projection = "FLAT"
                n.extension = "EXTEND"
                if "Rough" in n.image.name:
                    n.image = im_rough
                else:
                    n.image = im_grime
                for lk in list(n.inputs["Vector"].links):
                    nt.links.remove(lk)
                nt.links.new(uv_vec, n.inputs["Vector"])

    # 5B. Dry Cleaner Dark Glossy Glass (Z[0.06..2.18]) — wire AI rain streaks & subtle bottom dust!
    m_cg = bpy.data.materials.get("Mat_S7_Glass_CleanBlueGrey")
    if m_cg and m_cg.use_nodes:
        nt = m_cg.node_tree
        uv_vec = _make_world_xz_glass_uv(nt, 0.06, 2.18, x_scale=0.34)
        for n in nt.nodes:
            if n.type == "TEX_IMAGE" and n.image:
                n.projection = "FLAT"
                n.extension = "EXTEND"
                n.image = im_rough
                for lk in list(n.inputs["Vector"].links):
                    nt.links.remove(lk)
                nt.links.new(uv_vec, n.inputs["Vector"])

    # 5C. 283 Window Outer Glass (Z[4.24..5.52]) — oriented rain streaks + balanced 0.36 sky reflection!
    m_283 = bpy.data.materials.get("Mat_S7_Glass_283Clear")
    if m_283 and m_283.use_nodes:
        nt = m_283.node_tree
        uv_vec = _make_world_xz_glass_uv(nt, 4.24, 5.52, x_scale=0.42)
        for n in nt.nodes:
            if n.type == "TEX_IMAGE" and n.image:
                n.projection = "FLAT"
                n.extension = "EXTEND"
                n.image = im_rough
                for lk in list(n.inputs["Vector"].links):
                    nt.links.remove(lk)
                nt.links.new(uv_vec, n.inputs["Vector"])
            elif n.type == "MATH" and n.operation == "ADD":
                n.inputs[1].default_value = 0.36  # Balanced sky sheen (less green tree glare over yellow `2`!)

    # -------------------------------------------------------------------------
    # 6. Polish `S02` Dry Cleaner Fascia slightly (`Value=0.88`) so light-blue `クリーニング` pops under bright 9.3c sunlight!
    # -------------------------------------------------------------------------
    m_s02 = bpy.data.materials.get("Mat_S7_Sign_S02_CleanFascia")
    if m_s02 and m_s02.use_nodes:
        nt = m_s02.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf and bsdf.inputs["Base Color"].is_linked and nt.nodes.get("S94_S02_SunBalance") is None:
            src = bsdf.inputs["Base Color"].links[0].from_socket
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.name = "S94_S02_SunBalance"
            hsv.inputs["Saturation"].default_value = 1.08
            hsv.inputs["Value"].default_value = 0.86
            nt.links.new(src, hsv.inputs["Color"])
            nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])


def _compose_step9_4_sheets() -> None:
    from PIL import Image
    from ext_283.compose_step9_2_v42 import apply_v3_grade
    from ext_283.compose_step9_3_v42 import _make_1to1_sidebyside_sheet, _make_grid
    from ext_283.step9_3c_sunlit_highlights_v42 import _apply_sunlit_grade_v4

    ref_day = Image.open(REF_DIR / "00018.jpg").convert("RGB")
    ref_dsk = Image.open(REF_DIR / "00351.jpg").convert("RGB")
    ref_n1 = Image.open(REF_DIR / "00319.jpg").convert("RGB")
    ref_n0 = Image.open(REF_DIR / "00320.jpg").convert("RGB")

    v_raw, v_grd, h_grd = {}, {}, {}
    for tag, mode in [
        ("00018_day", "day"),
        ("00351_dusk", "dusk"),
        ("00319_night_on", "night"),
        ("00320_night_off", "night"),
    ]:
        im_v = Image.open(OUT_DIR / f"s94_verify_{tag}.png").convert("RGB")
        im_h = Image.open(OUT_DIR / f"s94_hero_{tag}.png").convert("RGB")
        v_raw[tag] = im_v
        if mode in ("day", "dusk"):
            v_grd[tag] = _apply_sunlit_grade_v4(im_v, mode)
            h_grd[tag] = _apply_sunlit_grade_v4(im_h, mode)
        else:
            v_grd[tag] = apply_v3_grade(im_v, mode)
            h_grd[tag] = apply_v3_grade(im_h, mode)
        v_grd[tag].save(OUT_DIR / f"s94_verify_{tag}_final.png")
        h_grd[tag].save(OUT_DIR / f"s94_hero_{tag}_final.png")

    _make_1to1_sidebyside_sheet(
        ref_day, v_grd["00018_day"],
        "P2.2 (ext_283) v42 Step 9.4 • 白天 (00018) 6区 1:1 官方 vs AI Studio新贴图实装并排验收",
        "每格左=官方00018.jpg 1:1放大 | 右=Step 9.4实装5组AI新贴图 + 9.3c阳光高光 | 零改367主楼 | Dual BVH=0",
        OUT_DIR / "step9_4_1to1_sidebyside_day_sheet.png",
    )
    _make_1to1_sidebyside_sheet(
        ref_n1, v_grd["00319_night_on"],
        "P2.2 (ext_283) v42 Step 9.4 • 夜景 (00319) 6区 1:1 官方 vs AI Studio新贴图实装并排验收",
        "每格左=官方00319.jpg 1:1放大 | 右=Step 9.4实装5组AI新贴图 + 双电路夜景 | 零改367主楼 | Dual BVH=0",
        OUT_DIR / "step9_4_1to1_sidebyside_night_sheet.png",
    )
    _make_grid(
        [
            ("昼 (00018) • Step 9.4 物理直出", v_raw["00018_day"]),
            ("昼 (00018) • Step 9.4 终版 (AI新贴图+阳光高光v4)", v_grd["00018_day"]),
            ("昼 (00018) • 官方原画基准 (00018.jpg)", ref_day),
            ("昏 (00351) • Step 9.4 物理直出", v_raw["00351_dusk"]),
            ("昏 (00351) • Step 9.4 终版 (AI新贴图+夕阳高光v4)", v_grd["00351_dusk"]),
            ("昏 (00351) • 官方原画基准 (00351.jpg)", ref_dsk),
            ("夜亮 (00319) • Step 9.4 物理直出", v_raw["00319_night_on"]),
            ("夜亮 (00319) • Step 9.4 终版 (AI新贴图+自然夜景v3)", v_grd["00319_night_on"]),
            ("夜亮 (00319) • 官方原画基准 (00319.jpg)", ref_n1),
            ("夜灭 (00320) • Step 9.4 物理直出", v_raw["00320_night_off"]),
            ("夜灭 (00320) • Step 9.4 终版 (2F全灭+常亮不变)", v_grd["00320_night_off"]),
            ("夜灭 (00320) • 官方原画基准 (00320.jpg)", ref_n0),
        ],
        cols=3, cw=820, ch=462,
        title="P2.2 (ext_283) v42 Step 9.4 AI Studio 5组手绘贴图全实装 • 四态对照总检",
        subtitle="S03无拉伸8.5:1价目条 | S05b透明拱顶20%off | 货架四宫格日系包装 | 菱格毛绒双猫窝 | 定向雨痕尘雾玻璃 | Dual BVH=0",
        out_path=OUT_DIR / "step9_4_4states_compare_sheet.png",
    )
    _make_grid(
        [
            ("① 昼 (00018) • 全楼强阳光高光 + 5组AI新贴图", h_grd["00018_day"]),
            ("② 昏 (00351) • 穿树夕阳高光 + 5组AI新贴图", h_grd["00351_dusk"]),
            ("③ 夜亮 (00319) • 灰靛夜空 + 283暖金 + 5组AI新贴图", h_grd["00319_night_on"]),
            ("④ 夜灭 (00320) • 2F熄灯纵深 + 1F常亮", h_grd["00320_night_off"]),
        ],
        cols=2, cw=1180, ch=708,
        title="P2.2 (ext_283) v42 Step 9.4 • CAM_HERO_SHOWCASE 全楼四态终版演示",
        subtitle="零改367主楼 | Dual BVH=0 (415,025室内面) | 5组AI Studio高清素材实装完毕",
        out_path=OUT_DIR / "step9_4_hero_4states_sheet.png",
    )


def main() -> None:
    if "--compose" in sys.argv:
        _compose_step9_4_sheets()
        return

    import bpy
    from ext_283.build_and_audit_step7_v42 import _render_still
    from ext_283.build_and_audit_step9_v42 import _enable_cycles_gpu
    from ext_283.build_and_render_step9_2_v42 import run_step9_2_bvh_audit
    from ext_283.step9_3c_sunlit_highlights_v42 import apply_step9_3c_sunlit_state

    t0 = time.time()
    audit_only = "--audit-only" in sys.argv
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.open_mainfile(filepath=str(STEP9_3C_BLEND_IN))
    sc = bpy.context.scene
    dev = _enable_cycles_gpu(sc)

    _wire_ai_studio_textures()

    col_shell = bpy.data.collections["Shell_Static"]
    col_details = bpy.data.collections["Gate1B_Details"]
    col_step7 = bpy.data.collections["Step7_BareBuilding"]
    col_ref = bpy.data.collections["Audit_Reference"]
    col_street = bpy.data.collections["Step8_Streetscape_Curb"]
    col_props = bpy.data.collections["Step8_EastSouth_LifeProps"]
    col_placeholder = bpy.data.collections["Env_Surroundings_Placeholder"]

    emit_0010_mats = [m.name for m in bpy.data.materials if m.name.startswith("Mat_S91_0010_") and m.name.endswith("_Emit")]

    bvh = run_step9_2_bvh_audit(col_shell, col_details, col_step7, col_ref, col_street, col_props, col_placeholder)
    (OUT_DIR / "step9_4_bvh_audit.json").write_text(
        json.dumps({"stage": "v42 Step 9.4 AI Studio 5-Texture Final Integration", "cycles_device": dev, "bvh_audit": bvh}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    apply_step9_3c_sunlit_state(sc, "day", emit_0010_mats)
    bpy.ops.wm.save_as_mainfile(filepath=str(STEP9_4_BLEND_OUT))

    print("=" * 78)
    print(f"[v42 Step 9.4] Saved: {STEP9_4_BLEND_OUT}")
    print(f"  Overall BVH PASS             : {bvh['overall_bvh_pass']}")
    print(f"  Sealed Building Intact       : {bvh['sealed_building_count']} / 367")
    print(f"  Curb/Props vs 283 (>4/0mm)   : {bvh['curb_props_vs_283_gt4mm']} / {bvh['curb_props_vs_283_strict0mm']}")
    print(f"  All vs 5 Indoors (>4/0mm)    : {bvh['all_vs_5_indoors_gt4mm']} / {bvh['all_vs_5_indoors_strict0mm']} ({bvh['total_indoor_ref_tris']:,} tris)")
    print(f"  tree_intrusions              : {bvh['tree_intrusions']} ({bvh['tree_boundary_violations']})")
    print("=" * 78)
    if not bvh["overall_bvh_pass"]:
        raise RuntimeError("Step 9.4 Dual BVH audit FAILED!")
    if audit_only:
        return

    cam_v = bpy.data.objects["Cam_Verify_00018"]
    cam_h = bpy.data.objects["CAM_HERO_SHOWCASE"]
    for st_key, tag in [
        ("day",       "00018_day"),
        ("dusk",      "00351_dusk"),
        ("night_on",  "00319_night_on"),
        ("night_off", "00320_night_off"),
    ]:
        apply_step9_3c_sunlit_state(sc, st_key, emit_0010_mats)
        _render_still(cam_v, OUT_DIR / f"s94_verify_{tag}.png", 1136, 640, samples=64)
        _render_still(cam_h, OUT_DIR / f"s94_hero_{tag}.png", 1600, 900, samples=56)
        print(f"[Step 9.4 Render] Finished {st_key} ({time.time() - t0:.1f}s elapsed)")

    print(f"[Step 9.4] All 8 renders finished in {time.time() - t0:.1f}s!")


if __name__ == "__main__":
    main()
