"""v42 Step 9.4b Targeted UV & Material Polish (`ext_283`).

Strictly opens `step9_4_v42_ext_283.blend` (zero overwrite!) and saves `step9_4b_v42_ext_283.blend`.
ZERO edits to the 367 sealed building structure meshes & 5 sealed interiors (415,025 tris).

Implements the exact 4 L0 review items:
  1. `S03` Dry Cleaner transom strip: shift native 8.37:1 banner LEFT by ~6.5% (108px right slate-blue margin,
     593px left seamless butter-yellow margin) so `お渡し 6時` shows the full 「時」 cleanly with zero clipping!
  2. Pet Shop 4-tier rack packaging (`Mat_S93_PetRack_AtlasV3`): lower Value (-22%) + boost Saturation (1.18) &
     Contrast (+0.14) + matte paper roughness (0.76, Coat=0) so cute cat/dog artwork stays crisp in bright sunlight!
  3. Global Step 10 prep material polish:
     - Roof terracotta tiles (`Mat_S7_Roof_Terracotta`): tighten color ramp & soften AO/bump to eliminate harsh stripes;
     - `S02` Dry Cleaner fascia (`Mat_S7_Sign_S02_CleanFascia`): lower Value another ~10% (`0.86 -> 0.76`) & raise
       Roughness (`0.34 -> 0.58`) so light-blue `クリーニング` stays crisp under direct sun.
  4. Fast Daytime-only verification:
     - `step9_4b_1to1_sidebyside_day_sheet.png` (fixing right-side panel label to `"右：Step 9.4b 渲染 1:1 放大"`)
     - `step9_4b_hero_00018_day_final.png` (full building check for roof tiles & S02/S03)
     - Strict Dual BVH = 0/0 audit JSON.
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
STEP9_4_BLEND_IN = WORLD_ROOT / "blender" / "scenes" / "step9_4_v42_ext_283.blend"
STEP9_4B_BLEND_OUT = WORLD_ROOT / "blender" / "scenes" / "step9_4b_v42_ext_283.blend"
AI_TEX_DIR = WORLD_ROOT / "blender" / "textures" / "ext_283" / "step9_4_aistudio"
OUT_DIR = WORLD_ROOT / "blender" / "renders" / "v42_video_archive" / "04_step9_v42" / "step9_4b_polish"
REF_DIR = Path(r"D:\DeepSeek-Workspaces\default-workspace\projects\shinycolors\output\seiseki_283_world\references\enza_bg_all")

S03_SHIFTED_PATH = AI_TEX_DIR / "S03_aistudio_padded_14to1_shifted.png"


def _build_shifted_s03_texture() -> None:
    """Shift native 8.37:1 S03 banner LEFT by 112px (~6.7% of 1672px) using seamless right slate-blue safety pad
    so `お渡し 6時` clears the right pillar with generous breathing room and ZERO stretching!
    """
    import numpy as np
    from PIL import Image

    raw_p = AI_TEX_DIR / "S03_aistudio_extracted_raw.png"
    crop = Image.open(raw_p).convert("RGB")
    cw, ch = crop.size
    crop_np = np.asarray(crop, dtype=np.uint8)

    # Trim 8px off right worn edge so slate-blue extension is 100% seamless
    crop_np = crop_np[:, :-8, :]
    cw = crop_np.shape[1]

    target_w = int(round(ch * (6.572 / 0.456)))  # 1672 px exact 14.412:1
    pad_right = 112  # ~6.7% shift left -> clears right pillar completely!
    pad_left = max(0, target_w - cw - pad_right)

    # Seamless butter-yellow left fill (sampled from clean yellow gap around x = 0.19 * cw)
    gx = int(cw * 0.19)
    yel_col = np.median(crop_np[:, gx - 6 : gx + 6, :], axis=1, keepdims=True).astype(np.uint8)
    left_strip = np.repeat(yel_col, pad_left, axis=1)

    # Seamless muted slate-blue right fill (sampled from clean right margin of `お渡し 6時` block)
    slate_col = np.median(crop_np[:, -14:-2, :], axis=1, keepdims=True).astype(np.uint8)
    right_strip = np.repeat(slate_col, pad_right, axis=1)

    full_np = np.concatenate([left_strip, crop_np, right_strip], axis=1)
    full_im = Image.fromarray(full_np, mode="RGB")
    full_im.save(S03_SHIFTED_PATH)
    print(f"Saved shifted S03 14.41:1: {full_im.size} (pad_left={pad_left}, native={cw}, pad_right={pad_right})")


def _apply_step9_4b_material_fixes() -> None:
    import bpy
    from ext_283.step7_materials import _load_img, srgb

    # 1. Wire shifted S03 texture (`お渡し 6時` fully visible!)
    m_s03 = bpy.data.materials.get("Mat_S7_Sign_S03_CleanPrice")
    if m_s03 and m_s03.use_nodes:
        for n in m_s03.node_tree.nodes:
            if n.type == "TEX_IMAGE":
                n.image = _load_img(S03_SHIFTED_PATH)

    # 2. Pet Shop 4-Tier Rack Packaging: deepen brightness (-22%), boost saturation & contrast, matte paper finish!
    m_rk = bpy.data.materials.get("Mat_S93_PetRack_AtlasV3")
    if m_rk and m_rk.use_nodes:
        nt = m_rk.node_tree
        tex = next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None)
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if tex and bsdf:
            hsv = nt.nodes.get("S94b_RackHSV") or nt.nodes.new("ShaderNodeHueSaturation")
            hsv.name = "S94b_RackHSV"
            hsv.inputs["Hue"].default_value = 0.50
            hsv.inputs["Saturation"].default_value = 1.22
            hsv.inputs["Value"].default_value = 0.76

            bc = nt.nodes.get("S94b_RackBC") or nt.nodes.new("ShaderNodeBrightContrast")
            bc.name = "S94b_RackBC"
            bc.inputs["Bright"].default_value = -0.03
            bc.inputs["Contrast"].default_value = 0.14

            nt.links.new(tex.outputs["Color"], hsv.inputs["Color"])
            nt.links.new(hsv.outputs["Color"], bc.inputs["Color"])
            nt.links.new(bc.outputs["Color"], bsdf.inputs["Base Color"])

            bsdf.inputs["Roughness"].default_value = 0.78
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.16
            if "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 0.0

    # 3A. Roof Red Terracotta Tiles: soften harsh dark/light stripe contrast into smooth warm anime terracotta!
    m_roof = bpy.data.materials.get("Mat_S7_Roof_Terracotta")
    if m_roof and m_roof.use_nodes:
        nt = m_roof.node_tree
        for n in nt.nodes:
            if n.type == "VALTORGB":
                elems = n.color_ramp.elements
                if len(elems) >= 2:
                    # Tighten contrast between dark & light stops around soft warm anime terracotta #b8685c
                    elems[0].position = 0.25
                    elems[0].color = srgb(168, 92, 78)
                    elems[-1].position = 0.78
                    elems[-1].color = srgb(184, 108, 92)
            elif n.type == "BUMP":
                n.inputs["Strength"].default_value = 0.010
            elif n.type == "MIX" and n.data_type == "RGBA":
                # Soften AO crevice darkening so vertical tile joints don't form harsh dark zebra stripes
                n.inputs[0].default_value = 0.28
            elif n.type == "BSDF_PRINCIPLED":
                n.inputs["Roughness"].default_value = 0.82
                if "Specular IOR Level" in n.inputs:
                    n.inputs["Specular IOR Level"].default_value = 0.18

    # Also check if roof hat has any secondary roof tile material (print for log!)
    hat = bpy.data.objects.get("Gate1B_Roof_NorthRedTileHat")
    if hat is not None:
        print("Roof NorthRedTileHat mats:", [m.name for m in hat.data.materials if m])

    # 3B. `S02` Dry Cleaner White Fascia: lower albedo another ~10% & raise Roughness so `クリーニング` pops cleanly!
    m_s02 = bpy.data.materials.get("Mat_S7_Sign_S02_CleanFascia")
    if m_s02 and m_s02.use_nodes:
        nt = m_s02.node_tree
        hsv = nt.nodes.get("S94_S02_SunBalance")
        if hsv is not None:
            hsv.inputs["Saturation"].default_value = 1.15
            hsv.inputs["Value"].default_value = 0.75
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            bsdf.inputs["Roughness"].default_value = 0.62
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.18


def _compose_step9_4b_day_checks() -> None:
    from PIL import Image, ImageDraw
    from ext_283.compose_step9_3_v42 import _crop_fit, _font
    from ext_283.step9_3c_sunlit_highlights_v42 import _apply_sunlit_grade_v4

    ref_day = Image.open(REF_DIR / "00018.jpg").convert("RGB")
    ren_v_raw = Image.open(OUT_DIR / "s94b_verify_00018_day.png").convert("RGB")
    ren_h_raw = Image.open(OUT_DIR / "s94b_hero_00018_day.png").convert("RGB")

    ren_v = _apply_sunlit_grade_v4(ren_v_raw, "day")
    ren_h = _apply_sunlit_grade_v4(ren_h_raw, "day")
    ren_v.save(OUT_DIR / "s94b_verify_00018_day_final.png")
    ren_h.save(OUT_DIR / "step9_4b_hero_00018_day_final.png")
    print("Saved:", OUT_DIR / "step9_4b_hero_00018_day_final.png")

    # Build clean 1:1 Side-by-Side Day Sheet with FIXED `"右：Step 9.4b 渲染 1:1 放大"` labels!
    zones = [
        ("① 宠物店木架・压实四层包装明度与猫狗插画清晰度",   (0.30, 0.56, 0.43, 0.97), (0.31, 0.58, 0.44, 0.99)),
        ("② 宠物店大门・清晰S07海报・镀铬拉手・定向微脏玻璃",  (0.40, 0.54, 0.67, 0.96), (0.41, 0.52, 0.68, 0.96)),
        ("③ 入口门洞・三级亮青绿台阶与暗走廊",                 (0.25, 0.57, 0.39, 0.97), (0.24, 0.60, 0.39, 0.99)),
        ("④ 干洗店・S03左移完整露出「6時」・S02防过曝・20%off", (0.00, 0.40, 0.34, 0.95), (0.00, 0.39, 0.34, 0.95)),
        ("⑤ 283大窗・玻璃斜反光・浓密NW垂藤・红木挂板",        (0.30, 0.16, 0.72, 0.59), (0.30, 0.16, 0.72, 0.59)),
        ("⑥ 西角与西巷・2F磨砂吊灯・S14灯箱・靴屋/本",         (0.62, 0.34, 0.98, 0.96), (0.62, 0.34, 0.98, 0.96)),
    ]
    pw, ph = 520, 480
    cell_w = pw * 2 + 8
    cell_h = ph + 56
    pad, hdr = 22, 94
    W = pad * 3 + cell_w * 2
    H = hdr + pad * 4 + cell_h * 3
    cv = Image.new("RGB", (W, H), (17, 20, 27))
    dr = ImageDraw.Draw(cv)
    dr.text((pad, 18), "P2.2 (ext_283) v42 Step 9.4b • 白天 (00018) 6区 1:1 官方 vs 渲染定向微调验收", fill=(244, 246, 250), font=_font(28))
    dr.text((pad, 56), "S03左移完整露「6時」 | 货架4层压暗提对比 | 屋顶红瓦去生硬条纹 | S02降曝防白 | 零改367主楼 | Dual BVH=0", fill=(170, 186, 204), font=_font(16))

    f_lbl = _font(18)
    f_tag = _font(14)
    for idx, (lbl, b_ref, b_ren) in enumerate(zones):
        r, c = idx // 2, idx % 2
        x0 = pad + c * (cell_w + pad)
        y0 = hdr + pad + r * (cell_h + pad)
        dr.text((x0 + 4, y0 + 2), lbl, fill=(236, 240, 246), font=f_lbl)
        dr.text((x0 + 6, y0 + 28), "左：官方原画 1:1 放大", fill=(154, 214, 242), font=f_tag)
        dr.text((x0 + pw + 14, y0 + 28), "右：Step 9.4b 渲染 1:1 放大", fill=(176, 234, 178), font=f_tag)
        cv.paste(_crop_fit(ref_day, b_ref, pw, ph), (x0, y0 + 50))
        cv.paste(_crop_fit(ren_v, b_ren, pw, ph), (x0 + pw + 8, y0 + 50))
        dr.rectangle((x0 + pw, y0 + 50, x0 + pw + 7, y0 + 50 + ph), fill=(246, 210, 96))

    out_p = OUT_DIR / "step9_4b_1to1_sidebyside_day_sheet.png"
    cv.save(out_p, optimize=True)
    print("Saved:", out_p)


def main() -> None:
    if "--prep" in sys.argv:
        _build_shifted_s03_texture()
        return
    if "--compose" in sys.argv:
        _compose_step9_4b_day_checks()
        return

    import bpy
    from ext_283.build_and_audit_step7_v42 import _render_still
    from ext_283.build_and_audit_step9_v42 import _enable_cycles_gpu
    from ext_283.build_and_render_step9_2_v42 import run_step9_2_bvh_audit
    from ext_283.step9_3c_sunlit_highlights_v42 import apply_step9_3c_sunlit_state

    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(STEP9_4_BLEND_IN))
    sc = bpy.context.scene
    dev = _enable_cycles_gpu(sc)

    _apply_step9_4b_material_fixes()

    col_shell = bpy.data.collections["Shell_Static"]
    col_details = bpy.data.collections["Gate1B_Details"]
    col_step7 = bpy.data.collections["Step7_BareBuilding"]
    col_ref = bpy.data.collections["Audit_Reference"]
    col_street = bpy.data.collections["Step8_Streetscape_Curb"]
    col_props = bpy.data.collections["Step8_EastSouth_LifeProps"]
    col_placeholder = bpy.data.collections["Env_Surroundings_Placeholder"]
    emit_0010_mats = [m.name for m in bpy.data.materials if m.name.startswith("Mat_S91_0010_") and m.name.endswith("_Emit")]

    bvh = run_step9_2_bvh_audit(col_shell, col_details, col_step7, col_ref, col_street, col_props, col_placeholder)
    (OUT_DIR / "step9_4b_bvh_audit.json").write_text(
        json.dumps({"stage": "v42 Step 9.4b Targeted UV & Material Polish", "cycles_device": dev, "bvh_audit": bvh}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    apply_step9_3c_sunlit_state(sc, "day", emit_0010_mats)
    bpy.ops.wm.save_as_mainfile(filepath=str(STEP9_4B_BLEND_OUT))

    print("=" * 78)
    print(f"[v42 Step 9.4b] Saved: {STEP9_4B_BLEND_OUT}")
    print(f"  Overall BVH PASS             : {bvh['overall_bvh_pass']}")
    print(f"  Sealed Building Intact       : {bvh['sealed_building_count']} / 367")
    print(f"  Curb/Props vs 283 (>4/0mm)   : {bvh['curb_props_vs_283_gt4mm']} / {bvh['curb_props_vs_283_strict0mm']}")
    print(f"  All vs 5 Indoors (>4/0mm)    : {bvh['all_vs_5_indoors_gt4mm']} / {bvh['all_vs_5_indoors_strict0mm']} ({bvh['total_indoor_ref_tris']:,} tris)")
    print(f"  tree_intrusions              : {bvh['tree_intrusions']} ({bvh['tree_boundary_violations']})")
    print("=" * 78)
    if not bvh["overall_bvh_pass"]:
        raise RuntimeError("Step 9.4b Dual BVH audit FAILED!")

    cam_v = bpy.data.objects["Cam_Verify_00018"]
    cam_h = bpy.data.objects["CAM_HERO_SHOWCASE"]
    _render_still(cam_v, OUT_DIR / "s94b_verify_00018_day.png", 1136, 640, samples=64)
    _render_still(cam_h, OUT_DIR / "s94b_hero_00018_day.png", 1600, 900, samples=56)
    print(f"[Step 9.4b] Both Day verification renders finished in {time.time() - t0:.1f}s!")


if __name__ == "__main__":
    main()
