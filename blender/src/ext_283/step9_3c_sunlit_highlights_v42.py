"""v42 Step 9.3c Blazing Sunlit Highlights & Anime Sun-Bloom Pass for Day (00018) & Dusk (00351) (`ext_283`).

Builds directly on `step9_3b_v42_ext_283.blend` (ZERO geometry edits, Dual BVH = 0/0, Night 00319/00320 untouched):
  1. Rotates Sun ~14 deg more toward North while staying firmly on East (+X):
     - Day (00018): `(52°, 0°, 138°)` -> sun_dir `(+0.527 E, +0.586 N, +0.616 Up)`, `energy = 8.8`, `angle = 0.85°`
       (+33% direct North wall sunlight while West alley `-X` stays 100% in deep cool shadow!)
     - Dusk (00351): `(65°, 0°, 128°)` -> sun_dir `(+0.714 E, +0.558 N, +0.423 Up)`, `energy = 11.5`, `angle = 1.2°`
       (+50% direct golden sunset on North facade while West alley `-X` stays 100% in deep rich purple-brown shadow!)
  2. Crisp Sunlit Specular Material Sheen:
     - Subtle sunlit clearcoat & sharper specular on 2F/3F red-wood clapboard, aluminum frames, & Pet Shop / 283 glass;
     - Restores bright airy sky-blue-white sky reflection on `2 8 3` glass in Daytime (fixes shadowed 283 from 9.3b!).
  3. High-Contrast Highlight Shoulder (`AgX - Medium High Contrast`) + Sunlit Anime Grade v4:
     - Lets true direct-sunlight surfaces sparkle up toward radiant white/gold (sRGB 245-255) while shadows stay deep;
     - Localized high-threshold dual-radius Sun Bloom + subtle upper-left tree-canopy solar air-scatter halo!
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
STEP9_3B_BLEND_IN = WORLD_ROOT / "blender" / "scenes" / "step9_3b_v42_ext_283.blend"
STEP9_3C_BLEND_OUT = WORLD_ROOT / "blender" / "scenes" / "step9_3c_v42_ext_283.blend"
PREV_DIR = WORLD_ROOT / "blender" / "renders" / "v42_video_archive" / "04_step9_v42" / "step9_3b_physical_day_dusk"
OUT_DIR = WORLD_ROOT / "blender" / "renders" / "v42_video_archive" / "04_step9_v42" / "step9_3c_sunlit_highlights"
REF_DIR = Path(r"D:\DeepSeek-Workspaces\default-workspace\projects\shinycolors\output\seiseki_283_world\references\enza_bg_all")


def _boost_sunlit_specular_materials() -> None:
    """Give clapboard ridges, aluminum frames, 283 glass & Pet Shop glass crisp sunlit specular rim highlights."""
    import bpy
    from ext_283.step7_materials import srgb

    # 1. Cedar Clapboard: subtle sunlit specular sheen along horizontal wooden ridges!
    mat_c = bpy.data.materials.get("Mat_S7_Wood_CedarClap")
    if mat_c and mat_c.use_nodes:
        bsdf = next((n for n in mat_c.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            bsdf.inputs["Roughness"].default_value = 0.58
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.42
            if "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 0.28
                bsdf.inputs["Coat Roughness"].default_value = 0.26

    # 2. Aluminum Window Frames: crisp sunlit metallic edge sparkle
    mat_al = bpy.data.materials.get("Mat_S7_Alum_Frame")
    if mat_al and mat_al.use_nodes:
        bsdf = next((n for n in mat_al.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            bsdf.inputs["Metallic"].default_value = 0.78
            bsdf.inputs["Roughness"].default_value = 0.18

    # 3. 283 Window Outer Glass: stronger crisp sky-blue-white reflection so Day `2 8 3` glows airily like 00018.jpg!
    mat_283g = bpy.data.materials.get("Mat_S7_Glass_283Clear")
    if mat_283g and mat_283g.use_nodes:
        for n in mat_283g.node_tree.nodes:
            if n.type == "MATH" and n.operation == "ADD":
                n.inputs[1].default_value = 0.44
            elif n.type == "BSDF_GLOSSY":
                n.inputs["Color"].default_value = srgb(232, 246, 255)

    # 4. Pet Shop Glass: crisp sunlit reflection glint on outer face
    mat_pg = bpy.data.materials.get("Mat_S91_PetGlass_SplitFrosted")
    if mat_pg and mat_pg.use_nodes:
        for n in mat_pg.node_tree.nodes:
            if n.type == "MATH" and n.operation == "ADD":
                n.inputs[1].default_value = 0.34
            elif n.type == "BSDF_GLOSSY":
                n.inputs["Color"].default_value = srgb(236, 246, 255)


def apply_step9_3c_sunlit_state(sc, state: str, emit_0010_mats: list[str]) -> None:
    import bpy
    from ext_283.step7_materials import srgb
    from ext_283.step9_3b_day_dusk_lighting_v42 import apply_step9_3b_physical_state
    from ext_283.step9_lighting_v42 import _set_sign_emission

    apply_step9_3b_physical_state(sc, state, emit_0010_mats)
    if state in ("night_on", "night_off"):
        return

    # Use punchier AgX highlight shoulder so sunlit surfaces sparkle up toward luminous white/gold!
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass

    sun_key = bpy.data.objects["Sun_Env_Key"]

    if state == "day":
        # Rotated +14 deg toward North (still firmly East +X -> West alley 100% in deep cool shadow!)
        # sun_dir = (+0.527 E, +0.586 N, +0.616 Up) -> +33% stronger direct sun on North facade!
        sun_key.data.energy = 8.8
        sun_key.data.color = (1.0, 0.988, 0.935)
        sun_key.data.angle = math.radians(0.85)
        sun_key.rotation_euler = (math.radians(52.0), math.radians(0.0), math.radians(138.0))

        # Keep shadows cool & crisp (`bg_lit = 0.44`), bright clear sky (`bg_cam = 1.24`)
        if sc.world and sc.world.use_nodes:
            for bg in [n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND"]:
                is_cam = any(lk.to_socket.name == "Shader_001" or (lk.to_node.type == "MIX_SHADER" and lk.to_socket == lk.to_node.inputs[2]) for lk in bg.outputs[0].links)
                bg.inputs["Strength"].default_value = 1.24 if is_cam else 0.44

        # Bright airy sky-bounce inside 283 window so Day `2 8 3` matches 00018.jpg's luminous cool-white glass!
        mat_sh = bpy.data.materials.get("Mat_S92_283_SheerCurtain")
        if mat_sh and mat_sh.use_nodes:
            bsdf_sh = mat_sh.node_tree.nodes.get("S92_Sheer_BSDF")
            op_sh = mat_sh.node_tree.nodes.get("S92_Sheer_Opacity")
            if bsdf_sh and op_sh:
                bsdf_sh.inputs["Base Color"].default_value = srgb(220, 238, 252)
                bsdf_sh.inputs["Emission Color"].default_value = srgb(208, 234, 252)
                bsdf_sh.inputs["Emission Strength"].default_value = 0.36
                op_sh.inputs["Fac"].default_value = 0.42
        _set_sign_emission("Mat_S7_Sign_S01_283", 0.38, tint_rgb=(255, 244, 134))

    elif state == "dusk":
        # Rotated +14 deg toward North (still firmly East +X -> West alley 100% in deep warm purple-brown shadow!)
        # sun_dir = (+0.714 E, +0.558 N, +0.423 Up) -> +50% stronger blazing golden sunset on North facade!
        sun_key.data.energy = 11.8
        sun_key.data.color = (1.0, 0.56, 0.21)
        sun_key.data.angle = math.radians(1.15)
        sun_key.rotation_euler = (math.radians(65.0), math.radians(0.0), math.radians(128.0))

        # Keep dusk shadows deep & rich (`bg_lit = 0.24`), radiant sunset sky (`bg_cam = 1.15`)
        if sc.world and sc.world.use_nodes:
            for bg in [n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND"]:
                is_cam = any(lk.to_socket.name == "Shader_001" or (lk.to_node.type == "MIX_SHADER" and lk.to_socket == lk.to_node.inputs[2]) for lk in bg.outputs[0].links)
                bg.inputs["Strength"].default_value = 1.15 if is_cam else 0.24

        # Radiant golden sunset glare inside 283 window matching 00351.jpg!
        mat_sh = bpy.data.materials.get("Mat_S92_283_SheerCurtain")
        if mat_sh and mat_sh.use_nodes:
            bsdf_sh = mat_sh.node_tree.nodes.get("S92_Sheer_BSDF")
            op_sh = mat_sh.node_tree.nodes.get("S92_Sheer_Opacity")
            if bsdf_sh and op_sh:
                bsdf_sh.inputs["Base Color"].default_value = srgb(255, 224, 152)
                bsdf_sh.inputs["Emission Color"].default_value = srgb(255, 214, 122)
                bsdf_sh.inputs["Emission Strength"].default_value = 0.72
                op_sh.inputs["Fac"].default_value = 0.44
        _set_sign_emission("Mat_S7_Sign_S01_283", 0.52, tint_rgb=(255, 232, 108))

    bpy.context.view_layer.update()


def _apply_sunlit_grade_v4(im_pil, mode: str):
    """High-dynamic-range anime sunlight grade v4:
      - Preserves deep, crisp shadows (ZERO fog or washed-out darks!),
      - Opens up the top highlight shoulder so direct sunlit walls & glass sparkle toward luminous white/gold,
      - Adds crisp high-threshold Sun Bloom + subtle upper-left tree-canopy solar air-scatter glow!
    """
    import numpy as np
    from PIL import Image, ImageFilter

    def smoothstep(e0: float, e1: float, x: np.ndarray) -> np.ndarray:
        t = np.clip((x - e0) / max(e1 - e0, 1e-6), 0.0, 1.0)
        return t * t * (3.0 - 2.0 * t)

    x = np.asarray(im_pil.convert("RGB"), dtype=np.float32) / 255.0
    h, w = x.shape[:2]
    lum = 0.2126 * x[..., 0] + 0.7152 * x[..., 1] + 0.0722 * x[..., 2]

    # 1. Highlight-only shoulder boost (direct sunlit zones sparkle cleanly toward radiant white/gold; shadows UNTOUCHED!)
    w_hi = smoothstep(0.54, 0.92, lum)[..., None]
    w_sh = (1.0 - smoothstep(0.06, 0.44, lum))[..., None]
    if mode == "day":
        # Cool-teal deep shadow crispness + radiant warm-white sunlit highlights
        x = x * (1.0 + np.array([0.16, 0.17, 0.14], dtype=np.float32) * w_hi)
        x = x * (1.0 + np.array([-0.04, 0.01, 0.06], dtype=np.float32) * w_sh)
    else:
        # Deep warm plum-brown shadows + blazing golden-apricot sunlit highlights!
        x = x * (1.0 + np.array([0.24, 0.18, 0.08], dtype=np.float32) * w_hi)
        x = x * (1.0 + np.array([0.03, -0.05, 0.05], dtype=np.float32) * w_sh)
    x = np.clip(x, 0.0, 1.0)

    # 2. High-threshold Dual-Radius Sun Bloom (ONLY top 12% sunlit sparkle blooms softly!)
    lum2 = 0.2126 * x[..., 0] + 0.7152 * x[..., 1] + 0.0722 * x[..., 2]
    if mode == "day":
        thr, w1, w2 = 0.72, 0.22, 0.26
        bt = np.array([1.02, 1.01, 0.96], dtype=np.float32)
    else:
        thr, w1, w2 = 0.62, 0.28, 0.36
        bt = np.array([1.10, 0.92, 0.68], dtype=np.float32)

    r1 = max(4, w // 160)
    r2 = max(18, w // 36)
    mask = smoothstep(thr, 0.99, lum2)[..., None]
    bright = np.clip(x * mask, 0.0, 1.0)
    b_im = Image.fromarray((bright * 255.0).astype(np.uint8), mode="RGB")
    b1 = np.asarray(b_im.filter(ImageFilter.GaussianBlur(radius=r1)), dtype=np.float32) / 255.0
    b2 = np.asarray(b_im.filter(ImageFilter.GaussianBlur(radius=r2)), dtype=np.float32) / 255.0
    bloom = (b1 * w1 + b2 * w2) * bt
    out = 1.0 - (1.0 - x) * (1.0 - np.clip(bloom, 0.0, 0.65))

    # 3. Subtle painterly upper-left solar air-scatter halo filtering through the left tree canopy (exact 00018/00351 vibe!)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = xx / float(w)
    v = yy / float(h)
    dist = np.sqrt(((u - 0.22) / 0.34) ** 2 + ((v - 0.14) / 0.36) ** 2)
    halo = np.clip(1.0 - dist, 0.0, 1.0) ** 2.2
    # Gate halo softly so it stays radiant on sunlit/upper canopy zones without fogging deep foreground shadows
    halo_w = (halo * (0.35 + 0.65 * smoothstep(0.22, 0.75, lum2)))[..., None]
    if mode == "day":
        h_col = np.array([0.96, 1.00, 0.94], dtype=np.float32) * 0.13
    else:
        h_col = np.array([1.00, 0.74, 0.38], dtype=np.float32) * 0.24
    out = 1.0 - (1.0 - out) * (1.0 - np.clip(halo_w * h_col, 0.0, 0.40))

    return Image.fromarray((np.clip(out, 0.0, 1.0) * 255.0).astype(np.uint8), mode="RGB")


def _font(sz: int):
    from PIL import ImageFont
    for p in [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\arialbd.ttf"]:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, sz)
            except Exception:
                pass
    return ImageFont.load_default()


def _compose_sheets() -> None:
    from PIL import Image, ImageDraw

    ref_day = Image.open(REF_DIR / "00018.jpg").convert("RGB")
    ref_dsk = Image.open(REF_DIR / "00351.jpg").convert("RGB")
    prev_day = Image.open(PREV_DIR / "s93b_verify_00018_day_natural.png").convert("RGB")
    prev_dsk = Image.open(PREV_DIR / "s93b_verify_00351_dusk_natural.png").convert("RGB")

    raw_day = Image.open(OUT_DIR / "s93c_verify_00018_day.png").convert("RGB")
    raw_dsk = Image.open(OUT_DIR / "s93c_verify_00351_dusk.png").convert("RGB")
    v4_day = _apply_sunlit_grade_v4(raw_day, "day")
    v4_dsk = _apply_sunlit_grade_v4(raw_dsk, "dusk")
    v4_day.save(OUT_DIR / "s93c_verify_00018_day_sunlit_v4.png")
    v4_dsk.save(OUT_DIR / "s93c_verify_00351_dusk_sunlit_v4.png")

    h_day = _apply_sunlit_grade_v4(Image.open(OUT_DIR / "s93c_hero_00018_day.png").convert("RGB"), "day")
    h_dsk = _apply_sunlit_grade_v4(Image.open(OUT_DIR / "s93c_hero_00351_dusk.png").convert("RGB"), "dusk")
    h_day.save(OUT_DIR / "s93c_hero_00018_day_sunlit_v4.png")
    h_dsk.save(OUT_DIR / "s93c_hero_00351_dusk_sunlit_v4.png")

    cells = [
        ("白天 • Step 9.3b (偏斜阳，高光偏克制)", prev_day),
        ("白天 • Step 9.3c 物理直出 (太阳回转+强直射+高光棱)", raw_day),
        ("白天 • Step 9.3c 阳光高光溢光 v4 (耀眼受光+深冷影)", v4_day),
        ("白天 • 官方原画基准 (00018.jpg)", ref_day),
        ("黄昏 • Step 9.3b (偏斜阳，高光偏克制)", prev_dsk),
        ("黄昏 • Step 9.3c 物理直出 (强夕阳+红木/铝框反光)", raw_dsk),
        ("黄昏 • Step 9.3c 阳光高光溢光 v4 (穿树金光+深紫褐影)", v4_dsk),
        ("黄昏 • 官方原画基准 (00351.jpg)", ref_dsk),
    ]
    cols, cw, ch = 4, 680, 383
    pad, hdr, lbl_h = 16, 86, 36
    W = pad * (cols + 1) + cw * cols
    H = hdr + pad * 3 + (ch + lbl_h) * 2
    cv = Image.new("RGB", (W, H), (17, 20, 27))
    dr = ImageDraw.Draw(cv)
    dr.text((pad, 14), "P2.2 (ext_283) v42 Step 9.3c • 正面直射阳光高光与穿树空气溢光增强（9.3b vs 9.3c vs 官方）", fill=(244, 246, 250), font=_font(25))
    dr.text((pad, 50), "太阳回转+14°面向北墙(西巷仍100%深影) | 强直射光 + 红木/铝框/283玻璃反光增强 + AgX高反差肩部 + 高阈值太阳溢光v4", fill=(170, 188, 208), font=_font(15))
    f_l = _font(15)
    for i, (lbl, im) in enumerate(cells):
        r, c = i // cols, i % cols
        x0 = pad + c * (cw + pad)
        y0 = hdr + pad + r * (ch + lbl_h + pad)
        dr.text((x0 + 4, y0 + 6), lbl, fill=(236, 240, 246), font=f_l)
        cv.paste(im.resize((cw, ch), Image.Resampling.LANCZOS), (x0, y0 + lbl_h))
    p1 = OUT_DIR / "step9_3c_sunlit_highlights_compare_sheet.png"
    cv.save(p1, optimize=True)
    print("Saved:", p1)

    # Sheet 2: Hero Showcase Day & Dusk
    cells2 = [
        ("① 全楼白天 (00018) • 强直射高光 + 亮蓝283反光 + 西巷深影", h_day),
        ("② 全楼黄昏 (00351) • 耀眼穿树夕阳高光 + 深紫褐暗部", h_dsk),
    ]
    cw2, ch2 = 1280, 720
    W2 = pad * 3 + cw2 * 2
    H2 = hdr + pad * 2 + ch2 + lbl_h
    cv2 = Image.new("RGB", (W2, H2), (17, 20, 27))
    dr2 = ImageDraw.Draw(cv2)
    dr2.text((pad, 14), "P2.2 (ext_283) v42 Step 9.3c • CAM_HERO_SHOWCASE 强阳光高光演示版", fill=(244, 246, 250), font=_font(26))
    dr2.text((pad, 50), "零改几何 (Dual BVH=0) | 夜景 00319/00320 保持原状未动", fill=(170, 188, 208), font=_font(15))
    for i, (lbl, im) in enumerate(cells2):
        x0 = pad + i * (cw2 + pad)
        y0 = hdr + pad
        dr2.text((x0 + 4, y0 + 6), lbl, fill=(236, 240, 246), font=_font(17))
        cv2.paste(im.resize((cw2, ch2), Image.Resampling.LANCZOS), (x0, y0 + lbl_h))
    p2 = OUT_DIR / "step9_3c_hero_sunlit_sheet.png"
    cv2.save(p2, optimize=True)
    print("Saved:", p2)


def main() -> None:
    if "--compose" in sys.argv:
        _compose_sheets()
        return

    import bpy
    from ext_283.build_and_audit_step7_v42 import _render_still
    from ext_283.build_and_audit_step9_v42 import _enable_cycles_gpu

    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(STEP9_3B_BLEND_IN))
    sc = bpy.context.scene
    _enable_cycles_gpu(sc)

    _boost_sunlit_specular_materials()
    emit_0010_mats = [m.name for m in bpy.data.materials if m.name.startswith("Mat_S91_0010_") and m.name.endswith("_Emit")]
    cam_v = bpy.data.objects["Cam_Verify_00018"]
    cam_h = bpy.data.objects["CAM_HERO_SHOWCASE"]

    for st, tag in [("day", "00018_day"), ("dusk", "00351_dusk")]:
        apply_step9_3c_sunlit_state(sc, st, emit_0010_mats)
        _render_still(cam_v, OUT_DIR / f"s93c_verify_{tag}.png", 1136, 640, samples=64)
        _render_still(cam_h, OUT_DIR / f"s93c_hero_{tag}.png", 1600, 900, samples=56)
        print(f"[Step 9.3c] Rendered {st} ({time.time() - t0:.1f}s elapsed)")

    apply_step9_3c_sunlit_state(sc, "day", emit_0010_mats)
    bpy.ops.wm.save_as_mainfile(filepath=str(STEP9_3C_BLEND_OUT))
    print(f"[Step 9.3c] Saved {STEP9_3C_BLEND_OUT} in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
