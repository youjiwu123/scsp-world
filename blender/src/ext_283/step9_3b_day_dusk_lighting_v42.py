"""v42 Step 9.3b Day & Dusk Physical Lighting Overhaul (`ext_283`).

Fixes the exact root causes of the "glowing/flat North facade" in Day (`00018`) & Dusk (`00351`):
  1. SUN DIRECTION WAS ON THE WRONG SIDE (`-X` West/Screen-Right instead of `+X` East/Screen-Left!):
     - Day (`00018`): `Sun_Env_Key` moved to East-Northeast `(52°, 0°, 124°)` (`sun_dir = (+0.65, +0.44, +0.62)`) ->
       casts crisp dappled shadows from Left Trees #1/#2 DOWN-RIGHT across Dry Cleaner, 2F Red-Wood & Pet Shop,
       and puts the ENTIRE WEST FACADE (`靴屋/本`) into deep cool blue-grey shadow!
     - Dusk (`00351`): `Sun_Env_Key` moved to low grazing East-Northeast `(66°, 0°, 114°)` (`sun_dir = (+0.84, +0.37, +0.41)`) ->
       blazing warm golden-orange sunset streaming through the left trees onto 3F white wall, `2 8 3` & dappled Pet Shop patches,
       while plunging West facade & balcony undersides into deep rich warm-purple-brown shadow!
  2. KILL `Sun_Env_Fill` (`energy = 0.0`) & LOWER WORLD DIFFUSE (`bg_lit`: Day 0.88->0.40, Dusk 0.50->0.22):
     - Eliminates flat shadow-washing light so bright sunlit walls vs deep shadows pop with true anime clarity!
  3. SHUT OFF FAKE NORTH-FACADE SELF-EMISSIONS IN DAY & DUSK:
     - Day: Turn OFF `Mat_S7_Pet_CeilingLight` (was 5.0-12.0!), `Mat_S7_Clean_LightTube`, `PetShop_Int`/`CleanShop_Int` lights,
       `Office2F_Real0010_*` indoor lights, `S02` fascia emit, `S14` corner lightbox emit (dark/off like 00018.jpg!),
       and pull `S01`/`S06`/`283 Sheer` emissions down to natural physical reflectance!
     - Dusk: Match Official `00351.jpg` (pure dramatic golden-hour sunset, NOT night-lights-on-at-50%!):
       4 wall sconces OFF, `S02` fascia OFF (catches sunset & tree shadows!), `S14` off/dim, Pet Shop ceiling light dimmed to 0.3,
       `Street_AlwaysOn` north lights OFF so only subtle warm alley hints remain.
  4. ZERO geometry edits (opens `step9_3_v42_ext_283.blend`, preserves Dual BVH = 0/0 & Night `00319/00320` 100%!).
"""

from __future__ import annotations

import math
import sys
import time
from pathlib import Path

SRC_ROOT = Path(__file__).resolve().parent.parent
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

WORLD_ROOT = Path(r"D:\283_World")
STEP9_3_BLEND_IN = WORLD_ROOT / "blender" / "scenes" / "step9_3_v42_ext_283.blend"
STEP9_3B_BLEND_OUT = WORLD_ROOT / "blender" / "scenes" / "step9_3b_v42_ext_283.blend"
OLD_DIR = WORLD_ROOT / "blender" / "renders" / "v42_video_archive" / "04_step9_v42" / "step9_3_pixel_match"
OUT_DIR = WORLD_ROOT / "blender" / "renders" / "v42_video_archive" / "04_step9_v42" / "step9_3b_physical_day_dusk"
REF_DIR = Path(r"D:\DeepSeek-Workspaces\default-workspace\projects\shinycolors\output\seiseki_283_world\references\enza_bg_all")


def apply_step9_3b_physical_state(sc, state: str, emit_0010_mats: list[str]) -> None:
    """Apply Step 9.3 base state, then override Day & Dusk with true physical East-Northeast sun & ZERO fake North glow!"""
    import bpy
    from ext_283.build_and_render_step9_3_v42 import apply_step9_3_state
    from ext_283.step7_materials import srgb
    from ext_283.step9_lighting_v42 import _set_emissive_node, _set_sign_emission
    apply_step9_3_state(sc, state, emit_0010_mats)

    if state in ("night_on", "night_off"):
        # Keep Night 00319 & 00320 dual circuits 100% intact!
        return

    sun_key = bpy.data.objects["Sun_Env_Key"]
    sun_fill = bpy.data.objects["Sun_Env_Fill"]
    col_off = bpy.data.collections["LightGroup_Office_2F"]
    col_str = bpy.data.collections["LightGroup_Street_AlwaysOn"]

    # Always KILL the shadow-destroying second sun fill lamp in Day & Dusk!
    sun_fill.data.energy = 0.0
    sun_fill.hide_render = True

    if state == "day":
        # 1. TRUE EAST-NORTHEAST SUN (Screen-Left upper diagonal: casts crisp tree shadows right across Dry Cleaner & Pet Shop,
        #    and puts the ENTIRE West alley facade into cool deep shadow just like 00018.jpg!)
        sun_key.data.energy = 5.6
        sun_key.data.color = (1.0, 0.975, 0.915)
        sun_key.data.angle = math.radians(1.1)
        sun_key.rotation_euler = (math.radians(52.0), math.radians(0.0), math.radians(124.0))

        # 2. World Sky: Keep camera sky crisp bright blue, cut diffuse ambient light (bg_lit) by >50% so shadows are cool & deep!
        if sc.world and sc.world.use_nodes:
            bgs = [n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND"]
            rmp = next((n for n in sc.world.node_tree.nodes if n.type == "VALTORGB"), None)
            if rmp and len(rmp.color_ramp.elements) >= 3:
                rmp.color_ramp.elements[0].color = srgb(186, 224, 248)
                rmp.color_ramp.elements[1].color = srgb(112, 182, 242)
                rmp.color_ramp.elements[2].color = srgb(76, 152, 232)
            for bg in bgs:
                # Identify bg_cam vs bg_lit via MixShader connection
                is_cam = any(lk.to_socket.name == "Shader_001" or (lk.to_node.type == "MIX_SHADER" and lk.to_socket == lk.to_node.inputs[2]) for lk in bg.outputs[0].links)
                bg.inputs["Strength"].default_value = 1.18 if is_cam else 0.42

        # 3. SHUT OFF ALL NORTH-FACADE INDOOR LIGHTS & FAKE SIGN EMISSIONS IN DAYTIME!
        col_off.hide_render = True
        for lo in col_off.objects:
            if lo.type == "LIGHT":
                lo.data.energy = 0.0
                lo.hide_render = True
        for lo in col_str.objects:
            if lo.type == "LIGHT":
                # Keep ONLY tiny recessed shadow fill deep inside SW arcade/foyer; ALL shop & front lights OFF!
                if lo.name in ("Street_SWArcadeEntry", "Street_SWInnerFoyer"):
                    lo.data.energy = float(lo.get("base_night_energy", 50.0)) * 0.15
                    lo.hide_render = False
                else:
                    lo.data.energy = 0.0
                    lo.hide_render = True

        for em_nm in emit_0010_mats:
            _set_sign_emission(em_nm, 0.0)

        # Turn OFF interior ceiling lights (no glowing storefront lightboxes in broad daylight!)
        _set_emissive_node("Mat_S7_Pet_CeilingLight", (255, 240, 208), 0.0)
        _set_emissive_node("Mat_S7_Clean_LightTube", (232, 244, 255), 0.0)
        _set_emissive_node("Mat_S7_Hon_CeilingLight", (255, 236, 196), 0.0)
        _set_sign_emission("Mat_S7_Pet_IntWall", 0.0)
        _set_sign_emission("Mat_S7_Clean_IntWall", 0.0)
        _set_sign_emission("Mat_S7_Hon_IntWall", 0.0)

        # Turn OFF all daytime signboard self-emissions so they catch real sun & crisp tree shadows!
        _set_sign_emission("Mat_S7_Sign_S02_CleanFascia", 0.0)
        _set_sign_emission("Mat_S7_Sign_S03_CleanPrice", 0.0)
        _set_sign_emission("Mat_S7_Sign_S04_CleanPink", 0.0)
        _set_sign_emission("Mat_S7_Sign_S05a_CleanShirt", 0.0)
        _set_sign_emission("Mat_S7_Sign_S05b_CleanDiscount", 0.08)
        _set_sign_emission("Mat_S93_CleanLeftPoster", 0.0)
        _set_sign_emission("Mat_S7_Sign_S06_PetGlassText", 0.08)
        _set_sign_emission("Mat_S92_Sign_S06_PetShopWhite", 0.10)
        _set_sign_emission("Mat_S7_Sign_S07_PetPoster", 0.04)
        _set_sign_emission("Mat_S93_PetHoursCard", 0.04)
        _set_sign_emission("Mat_S7_Sign_S08_Kutsuya", 0.0)
        _set_sign_emission("Mat_S7_Sign_S09_Hon", 0.0)
        _set_sign_emission("Mat_S7_Sign_S10_BooksDVD", 0.0)
        _set_sign_emission("Mat_S7_Sign_S11_HonStand", 0.0)
        _set_sign_emission("Mat_S7_Sign_S14_CornerLightbox", 0.0)  # OFF/dark in daytime like 00018.jpg!
        _set_sign_emission("Mat_S7_Sign_S01_283", 0.22, tint_rgb=(255, 240, 128))

        # 283 Sheer Curtain: natural airy daylight sky-bounce (NO lamp glow!)
        mat_sh = bpy.data.materials.get("Mat_S92_283_SheerCurtain")
        if mat_sh and mat_sh.use_nodes:
            bsdf_sh = mat_sh.node_tree.nodes.get("S92_Sheer_BSDF")
            op_sh = mat_sh.node_tree.nodes.get("S92_Sheer_Opacity")
            if bsdf_sh and op_sh:
                bsdf_sh.inputs["Base Color"].default_value = srgb(198, 224, 242)
                bsdf_sh.inputs["Emission Color"].default_value = srgb(186, 218, 240)
                bsdf_sh.inputs["Emission Strength"].default_value = 0.12
                op_sh.inputs["Fac"].default_value = 0.36

        # Dry Cleaner cyan band: crisp matte paint catching sun, minimal emission
        m_cg = bpy.data.materials.get("Mat_S7_Glass_CleanBlueGrey")
        if m_cg and m_cg.use_nodes:
            b_bsdf = m_cg.node_tree.nodes.get("S93_CleanCyanBand_BSDF")
            if b_bsdf:
                b_bsdf.inputs["Emission Strength"].default_value = 0.06

    elif state == "dusk":
        # 1. TRUE LOW GRAZING GOLDEN SUNSET FROM EAST-NORTHEAST (Screen-Left through Left Trees #1/#2!):
        #    Blazing golden-orange light on 3F white wall & `2 8 3` + long dramatic tree shadows across Pet Shop & Red-Wood,
        #    while West alley (`靴屋/本`) and balcony undersides plunge into deep rich warm-purple-brown shadow (00351.jpg!)
        sun_key.data.energy = 7.4
        sun_key.data.color = (1.0, 0.50, 0.16)
        sun_key.data.angle = math.radians(1.5)
        sun_key.rotation_euler = (math.radians(66.0), math.radians(0.0), math.radians(114.0))

        # 2. World Sky: Warm apricot-rose sunset horizon, deep moody violet-amber shadow ambient (`bg_lit = 0.22`!)
        if sc.world and sc.world.use_nodes:
            bgs = [n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND"]
            rmp = next((n for n in sc.world.node_tree.nodes if n.type == "VALTORGB"), None)
            if rmp and len(rmp.color_ramp.elements) >= 4:
                rmp.color_ramp.elements[0].color = srgb(255, 178, 102)
                rmp.color_ramp.elements[1].color = srgb(236, 134, 96)
                rmp.color_ramp.elements[2].color = srgb(154, 96, 128)
                rmp.color_ramp.elements[3].color = srgb(76, 62, 108)
            for bg in bgs:
                is_cam = any(lk.to_socket.name == "Shader_001" or (lk.to_node.type == "MIX_SHADER" and lk.to_socket == lk.to_node.inputs[2]) for lk in bg.outputs[0].links)
                bg.inputs["Strength"].default_value = 1.08 if is_cam else 0.22

        # 3. MATCH OFFICIAL `00351.jpg`: PURE GOLDEN-HOUR SUNSET (NO glaring night wall sconces or white lightboxes!)
        col_off.hide_render = False
        for lo in col_off.objects:
            if lo.type == "LIGHT":
                if "Real0010" in lo.name:
                    lo.data.energy = float(lo.get("base_night_energy", 200.0)) * 0.10
                    lo.data.color = (1.0, 0.72, 0.36)
                    lo.hide_render = False
                else:
                    lo.data.energy = 0.0
                    lo.hide_render = True
        for em_nm in emit_0010_mats:
            _set_sign_emission(em_nm, 0.4, tint_rgb=(255, 206, 122))

        for lo in col_str.objects:
            if lo.type == "LIGHT":
                # Keep all North sconces & Pet/Clean storefront floodlights OFF in golden hour (like 00351.jpg!);
                # keep only tiny warm alley hint deep in west shops
                if "Kutsuya_Int" in lo.name or "HonShop_Int" in lo.name:
                    lo.data.energy = float(lo.get("base_night_energy", 50.0)) * 0.14
                    lo.hide_render = False
                else:
                    lo.data.energy = 0.0
                    lo.hide_render = True

        # Fixtures & storefronts OFF/subtle in golden hour (catches real golden sunset & tree shadows instead of glowing!)
        _set_sign_emission("Mat_S7_Sconce_Opal", 0.0)
        _set_emissive_node("Mat_S9_Pendant_Opal", (245, 210, 165), 0.15)
        _set_emissive_node("Mat_S9_BillboardSpot_Opal", (245, 224, 198), 0.0)
        _set_emissive_node("Mat_S9_StreetLamp_Lens", (245, 232, 206), 0.15)

        _set_emissive_node("Mat_S7_Pet_CeilingLight", (255, 216, 152), 0.35)
        _set_emissive_node("Mat_S7_Clean_LightTube", (255, 224, 186), 0.20)
        _set_emissive_node("Mat_S7_Hon_CeilingLight", (255, 212, 146), 1.50)
        _set_sign_emission("Mat_S7_Pet_IntWall", 0.0)
        _set_sign_emission("Mat_S7_Clean_IntWall", 0.0)
        _set_sign_emission("Mat_S7_Hon_IntWall", 0.08, tint_rgb=(255, 206, 146))

        _set_sign_emission("Mat_S7_Sign_S02_CleanFascia", 0.0)      # OFF! Catches rich golden sunset & dark tree shadows!
        _set_sign_emission("Mat_S7_Sign_S03_CleanPrice", 0.0)
        _set_sign_emission("Mat_S7_Sign_S04_CleanPink", 0.0)
        _set_sign_emission("Mat_S7_Sign_S05a_CleanShirt", 0.0)
        _set_sign_emission("Mat_S7_Sign_S05b_CleanDiscount", 0.08)
        _set_sign_emission("Mat_S93_CleanLeftPoster", 0.0)
        _set_sign_emission("Mat_S7_Sign_S06_PetGlassText", 0.10, tint_rgb=(255, 236, 204))
        _set_sign_emission("Mat_S92_Sign_S06_PetShopWhite", 0.12, tint_rgb=(255, 236, 204))
        _set_sign_emission("Mat_S7_Sign_S07_PetPoster", 0.04)
        _set_sign_emission("Mat_S93_PetHoursCard", 0.04)
        _set_sign_emission("Mat_S7_Sign_S08_Kutsuya", 0.0)
        _set_sign_emission("Mat_S7_Sign_S09_Hon", 0.0)
        _set_sign_emission("Mat_S7_Sign_S10_BooksDVD", 0.12)
        _set_sign_emission("Mat_S7_Sign_S11_HonStand", 0.25)
        _set_sign_emission("Mat_S7_Sign_S14_CornerLightbox", 0.05)  # OFF/muted in dusk like 00351.jpg!
        _set_sign_emission("Mat_S7_Sign_S01_283", 0.36, tint_rgb=(255, 224, 96))

        # 283 Sheer Curtain & Dry Cleaner Glass: sunset sunlit reflection (NOT glowing flat curtain!)
        mat_sh = bpy.data.materials.get("Mat_S92_283_SheerCurtain")
        if mat_sh and mat_sh.use_nodes:
            bsdf_sh = mat_sh.node_tree.nodes.get("S92_Sheer_BSDF")
            op_sh = mat_sh.node_tree.nodes.get("S92_Sheer_Opacity")
            if bsdf_sh and op_sh:
                bsdf_sh.inputs["Base Color"].default_value = srgb(255, 208, 138)
                bsdf_sh.inputs["Emission Color"].default_value = srgb(255, 198, 108)
                bsdf_sh.inputs["Emission Strength"].default_value = 0.38
                op_sh.inputs["Fac"].default_value = 0.42

        m_cg = bpy.data.materials.get("Mat_S7_Glass_CleanBlueGrey")
        if m_cg and m_cg.use_nodes:
            c_bsdf = m_cg.node_tree.nodes.get("S93_CleanCurtain_BSDF")
            c_op = m_cg.node_tree.nodes.get("S93_CleanCurtain_Opacity")
            b_bsdf = m_cg.node_tree.nodes.get("S93_CleanCyanBand_BSDF")
            if c_bsdf and c_op and b_bsdf:
                c_bsdf.inputs["Base Color"].default_value = srgb(68, 48, 52)
                c_bsdf.inputs["Emission Strength"].default_value = 0.0
                c_op.inputs["Fac"].default_value = 0.14
                b_bsdf.inputs["Emission Strength"].default_value = 0.05

        m_op = bpy.data.materials.get("Mat_S9_Pendant_Opal")
        if m_op and m_op.use_nodes:
            bsdf = m_op.node_tree.nodes.get("S93_Pendant_BSDF")
            if bsdf:
                bsdf.inputs["Emission Strength"].default_value = 0.18

    bpy.context.view_layer.update()


def _font(sz: int):
    from PIL import ImageFont
    for p in [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\arialbd.ttf"]:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, sz)
            except Exception:
                pass
    return ImageFont.load_default()


def _make_before_after_sheet() -> None:
    from PIL import Image, ImageDraw
    from ext_283.compose_step9_2_v42 import apply_v3_grade
    ref_day = Image.open(REF_DIR / "00018.jpg").convert("RGB")
    ref_dsk = Image.open(REF_DIR / "00351.jpg").convert("RGB")
    old_day = Image.open(OLD_DIR / "s93_verify_00018_day_natural.png").convert("RGB")
    old_dsk = Image.open(OLD_DIR / "s93_verify_00351_dusk_natural.png").convert("RGB")
    new_day_raw = Image.open(OUT_DIR / "s93b_verify_00018_day.png").convert("RGB")
    new_dsk_raw = Image.open(OUT_DIR / "s93b_verify_00351_dusk.png").convert("RGB")
    new_day_grd = apply_v3_grade(new_day_raw, "day")
    new_dsk_grd = apply_v3_grade(new_dsk_raw, "dusk")
    new_day_grd.save(OUT_DIR / "s93b_verify_00018_day_natural.png")
    new_dsk_grd.save(OUT_DIR / "s93b_verify_00351_dusk_natural.png")

    h_day_grd = apply_v3_grade(Image.open(OUT_DIR / "s93b_hero_00018_day.png").convert("RGB"), "day")
    h_dsk_grd = apply_v3_grade(Image.open(OUT_DIR / "s93b_hero_00351_dusk.png").convert("RGB"), "dusk")
    h_day_grd.save(OUT_DIR / "s93b_hero_00018_day_natural.png")
    h_dsk_grd.save(OUT_DIR / "s93b_hero_00351_dusk_natural.png")

    # Sheet 1: BEFORE (Step 9.3) vs AFTER Physical Sun (Raw + Natural v3) vs OFFICIAL (00018 & 00351)
    cells = [
        ("白天 • 修改前 (旧太阳在右侧+北面自发光)", old_day),
        ("白天 • 修改后物理直出 (太阳改左上+关北面假自发光)", new_day_raw),
        ("白天 • 修改后自然调色 v3 (西巷入暗影+左树影投正面)", new_day_grd),
        ("白天 • 官方原画基准 (00018.jpg)", ref_day),
        ("黄昏 • 修改前 (旧太阳在右侧+门头灯箱全亮)", old_dsk),
        ("黄昏 • 修改后物理直出 (低斜夕阳穿左树+深紫褐影)", new_dsk_raw),
        ("黄昏 • 修改后自然调色 v3 (强光比+无北面发亮感)", new_dsk_grd),
        ("黄昏 • 官方原画基准 (00351.jpg)", ref_dsk),
    ]
    cols, cw, ch = 4, 680, 383
    pad, hdr, lbl_h = 16, 86, 36
    W = pad * (cols + 1) + cw * cols
    H = hdr + pad * 3 + (ch + lbl_h) * 2
    cv = Image.new("RGB", (W, H), (17, 20, 27))
    dr = ImageDraw.Draw(cv)
    dr.text((pad, 14), "P2.2 (ext_283) v42 Step 9.3b • 白天 & 黄昏物理光照重校（修前 vs 修后 vs 官方原画）", fill=(244, 246, 250), font=_font(26))
    dr.text((pad, 50), "核心根因修复：太阳从西侧(-X)纠偏回东北左上(+X) | 彻底关闭北面假自发光与阴影冲平补光 | 西巷沉入深影 + 左双树斑驳树影投向宠物店", fill=(170, 188, 208), font=_font(15))
    f_l = _font(15)
    for i, (lbl, im) in enumerate(cells):
        r, c = i // cols, i % cols
        x0 = pad + c * (cw + pad)
        y0 = hdr + pad + r * (ch + lbl_h + pad)
        dr.text((x0 + 4, y0 + 6), lbl, fill=(236, 240, 246), font=f_l)
        cv.paste(im.resize((cw, ch), Image.Resampling.LANCZOS), (x0, y0 + lbl_h))
    p1 = OUT_DIR / "step9_3b_day_dusk_lighting_compare_sheet.png"
    cv.save(p1, optimize=True)
    print("Saved:", p1)

    # Sheet 2: Hero Showcase Day & Dusk (Full Building)
    cells2 = [
        ("① 全楼白天 (00018) • 左上高斜阳 + 西巷深影 + 零假自发光", h_day_grd),
        ("② 全楼黄昏 (00351) • 低斜金光穿树冠 + 深紫褐暗部强光比", h_dsk_grd),
    ]
    cw2, ch2 = 1280, 720
    W2 = pad * 3 + cw2 * 2
    H2 = hdr + pad * 2 + ch2 + lbl_h
    cv2 = Image.new("RGB", (W2, H2), (17, 20, 27))
    dr2 = ImageDraw.Draw(cv2)
    dr2.text((pad, 14), "P2.2 (ext_283) v42 Step 9.3b • CAM_HERO_SHOWCASE 全楼白昼 & 黄昏物理光照版", fill=(244, 246, 250), font=_font(26))
    dr2.text((pad, 50), "零改几何 (Dual BVH=0) | 夜景 00319/00320 双电路保持原状未动", fill=(170, 188, 208), font=_font(15))
    for i, (lbl, im) in enumerate(cells2):
        x0 = pad + i * (cw2 + pad)
        y0 = hdr + pad
        dr2.text((x0 + 4, y0 + 6), lbl, fill=(236, 240, 246), font=_font(17))
        cv2.paste(im.resize((cw2, ch2), Image.Resampling.LANCZOS), (x0, y0 + lbl_h))
    p2 = OUT_DIR / "step9_3b_hero_day_dusk_sheet.png"
    cv2.save(p2, optimize=True)
    print("Saved:", p2)


def main() -> None:
    if "--compose" in sys.argv:
        _make_before_after_sheet()
        return

    import bpy
    from ext_283.build_and_audit_step7_v42 import _render_still
    from ext_283.build_and_audit_step9_v42 import _enable_cycles_gpu

    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(STEP9_3_BLEND_IN))
    sc = bpy.context.scene
    _enable_cycles_gpu(sc)

    emit_0010_mats = [m.name for m in bpy.data.materials if m.name.startswith("Mat_S91_0010_") and m.name.endswith("_Emit")]
    cam_v = bpy.data.objects["Cam_Verify_00018"]
    cam_h = bpy.data.objects["CAM_HERO_SHOWCASE"]

    for st, tag in [("day", "00018_day"), ("dusk", "00351_dusk")]:
        apply_step9_3b_physical_state(sc, st, emit_0010_mats)
        _render_still(cam_v, OUT_DIR / f"s93b_verify_{tag}.png", 1136, 640, samples=64)
        _render_still(cam_h, OUT_DIR / f"s93b_hero_{tag}.png", 1600, 900, samples=56)
        print(f"[Step 9.3b] Rendered {st} ({time.time() - t0:.1f}s elapsed)")

    apply_step9_3b_physical_state(sc, "day", emit_0010_mats)
    bpy.ops.wm.save_as_mainfile(filepath=str(STEP9_3B_BLEND_OUT))
    print(f"[Step 9.3b] Saved {STEP9_3B_BLEND_OUT} in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
