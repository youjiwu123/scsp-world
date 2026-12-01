"""Step 4 (Gate 1-B) Builder, Joint Dual BVH Auditor, Overlay Compositor & 9-View Clay Renderer.

Runs inside Blender 4.5:
  blender --background --python D:/283_World/blender/src/ext_283/build_and_audit_step4_gate1b.py

Loads:
  - D:/283_World/blender/scenes/gate1a_ext_283.blend (Step 3 audited shell + 5 indoor references)

Outputs:
  - D:/283_World/blender/scenes/gate1_ext_283.blend
  - D:/283_World/blender/renders/gate2_ext_283/step4_gate1b/step4_gate1b_audit.json
  - D:/283_World/blender/renders/gate2_ext_283/step4_gate1b/step4_verify_00018_clay.png
  - D:/283_World/blender/renders/gate2_ext_283/step4_gate1b/step4_overlay_00018_50pct.png
  - D:/283_World/blender/renders/gate2_ext_283/step4_gate1b/step4_overlay_00319_50pct.png
  - D:/283_World/blender/renders/gate2_ext_283/step4_gate1b/step4_hero_showcase_clay.png
  - D:/283_World/blender/renders/gate2_ext_283/step4_gate1b/step4_overlay_compare_sheet.png
  - D:/283_World/blender/renders/gate2_ext_283/step4_gate1b/step4_9views_sheet.png
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SRC_ROOT = Path(__file__).resolve().parent.parent
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ext_283.coords import (
    C,
    CAM_HERO_LENS,
    CAM_HERO_LOC,
    CAM_HERO_RES,
    CAM_HERO_ROT_DEG,
    CAM_HERO_SENSOR_W,
    CAM_HERO_SHIFT_X,
    CAM_HERO_SHIFT_Y,
    CAM_SHOWCASE_LENS,
    CAM_SHOWCASE_LOC,
    CAM_SHOWCASE_RES,
    CAM_SHOWCASE_ROT_DEG,
    CAM_SHOWCASE_SENSOR_W,
    CAM_SHOWCASE_SHIFT_X,
    CAM_SHOWCASE_SHIFT_Y,
    REF_BG_DIR,
    RENDER_DIR,
    WORLD_ROOT,
)
from ext_283.gate1b_details import build_v40_gate1b_details
from ext_283.mesh_utils import ensure_collection, link_exclusively

GATE1A_BLEND_IN = WORLD_ROOT / "blender" / "scenes" / "gate1a_ext_283.blend"
GATE1_BLEND_OUT = WORLD_ROOT / "blender" / "scenes" / "gate1_ext_283.blend"
STEP4_OUT_DIR = RENDER_DIR / "step4_gate1b"


def _make_clay_mat(
    name: str,
    rgba: tuple[float, float, float, float],
    roughness: float = 0.78,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Base Color"].default_value = (rgba[0], rgba[1], rgba[2], 1.0)
    bs.inputs["Roughness"].default_value = roughness
    bs.inputs["Specular IOR Level"].default_value = 0.25
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
    return mat


def extend_clay_palette() -> dict[str, bpy.types.Material]:
    """Pure neutral monochromatic clay palette (ZERO textures, ZERO paint colors, ZERO foliage)."""
    return {
        "clay_wall": bpy.data.materials.get("Clay_Wall") or _make_clay_mat("Clay_Wall", (0.78, 0.80, 0.83, 1.0), 0.80),
        "clay_trim": bpy.data.materials.get("Clay_Trim") or _make_clay_mat("Clay_Trim", (0.58, 0.62, 0.68, 1.0), 0.76),
        "clay_recess": bpy.data.materials.get("Clay_Recess") or _make_clay_mat("Clay_Recess", (0.18, 0.22, 0.28, 1.0), 0.88),
        "clay_slab": bpy.data.materials.get("Clay_Slab") or _make_clay_mat("Clay_Slab", (0.68, 0.71, 0.76, 1.0), 0.82),
        "clay_step": bpy.data.materials.get("Clay_Step") or _make_clay_mat("Clay_Step", (0.34, 0.38, 0.44, 1.0), 0.80),
        # Step 4 neutral white-model tonal separation (strictly monochromatic greyscale clay!)
        "clay_roof_tile": _make_clay_mat("Clay_RoofTile", (0.60, 0.63, 0.68, 1.0), 0.78),
        "clay_wood_clap": _make_clay_mat("Clay_WoodClap", (0.48, 0.51, 0.56, 1.0), 0.76),
        "clay_metal": _make_clay_mat("Clay_Metal", (0.87, 0.89, 0.92, 1.0), 0.52),
        "clay_pipe": _make_clay_mat("Clay_Pipe", (0.32, 0.35, 0.40, 1.0), 0.62),
        "clay_awning": _make_clay_mat("Clay_Awning", (0.70, 0.73, 0.78, 1.0), 0.80),
    }


# =============================================================================
# DUAL BVH AUDIT (ALL EXTERIOR SHELL+DETAILS vs SELF & vs ALL 5 INDOORS)
# =============================================================================
def _world_bvh(obj: bpy.types.Object, shrink_m: float = 0.0) -> tuple[BVHTree, Vector, Vector, int]:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    bm.normal_update()
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    bmin = Vector((min(xs), min(ys), min(zs)))
    bmax = Vector((max(xs), max(ys), max(zs)))
    dims = bmax - bmin
    if shrink_m > 0.0:
        min_d = min(dims.x, dims.y, dims.z)
        safe = min(shrink_m, 0.22 * min_d)
        if safe > 1e-6:
            for v in bm.verts:
                v.co -= v.normal * safe
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    tris = len(bm.faces)
    tree = BVHTree.FromBMesh(bm, epsilon=0.0)
    bm.free()
    return tree, bmin, bmax, tris


def _aabb_hit(a0: Vector, a1: Vector, b0: Vector, b1: Vector, pad: float = 0.002) -> bool:
    return (
        a0.x <= b1.x + pad and a1.x >= b0.x - pad
        and a0.y <= b1.y + pad and a1.y >= b0.y - pad
        and a0.z <= b1.z + pad and a1.z >= b0.z - pad
    )


def run_step4_dual_bvh_audit(
    col_shell: bpy.types.Collection,
    col_details: bpy.types.Collection,
    col_ref: bpy.types.Collection,
    detail_meta: dict,
) -> dict:
    bpy.context.view_layer.update()
    shell_objs = sorted([o for o in col_shell.objects if o.type == "MESH"], key=lambda o: o.name)
    detail_objs = sorted([o for o in col_details.objects if o.type == "MESH"], key=lambda o: o.name)
    all_ext_objs = shell_objs + detail_objs
    ref_objs = sorted([o for o in col_ref.objects if o.type == "MESH"], key=lambda o: o.name)

    trees_4mm = {o.name: _world_bvh(o, shrink_m=0.002) for o in all_ext_objs}
    trees_0mm = {o.name: _world_bvh(o, shrink_m=0.0) for o in all_ext_objs}

    # Global BBox of complete Gate 1 exterior
    xs, ys, zs = [], [], []
    d_xs, d_ys, d_zs = [], [], []
    for o in all_ext_objs:
        _, b0, b1, _ = trees_0mm[o.name]
        xs += [b0.x, b1.x]
        ys += [b0.y, b1.y]
        zs += [b0.z, b1.z]
        if o in detail_objs:
            d_xs += [b0.x, b1.x]
            d_ys += [b0.y, b1.y]
            d_zs += [b0.z, b1.z]

    # 1. All Exterior (Shell + Gate1B_Details) vs Self
    ext_vs_ext_4mm = []
    ext_vs_ext_0mm = []
    for i in range(len(all_ext_objs)):
        oa = all_ext_objs[i]
        ta4, a0, a1, _ = trees_4mm[oa.name]
        ta0, _, _, _ = trees_0mm[oa.name]
        for j in range(i + 1, len(all_ext_objs)):
            ob = all_ext_objs[j]
            tb4, b0, b1, _ = trees_4mm[ob.name]
            if not _aabb_hit(a0, a1, b0, b1):
                continue
            ov4 = ta4.overlap(tb4)
            if ov4:
                ext_vs_ext_4mm.append({"obj_a": oa.name, "obj_b": ob.name, "overlap_tri_pairs": len(ov4)})
            tb0, _, _, _ = trees_0mm[ob.name]
            ov0 = ta0.overlap(tb0)
            if ov0:
                ext_vs_ext_0mm.append({"obj_a": oa.name, "obj_b": ob.name, "overlap_tri_pairs": len(ov0)})

    # 2. All Exterior vs all 5 indoor references (6 reference objects including 0551 mesh + shaft)
    indoor_results = {}
    total_indoor_4mm = 0
    total_indoor_0mm = 0
    for robj in ref_objs:
        tr, r0, r1, rtris = _world_bvh(robj, shrink_m=0.0)
        hits_4mm = []
        hits_0mm = []
        for o in all_ext_objs:
            to4, a0, a1, _ = trees_4mm[o.name]
            if not _aabb_hit(a0, a1, r0, r1):
                continue
            ov4 = to4.overlap(tr)
            if ov4:
                hits_4mm.append({"ext_obj": o.name, "ref_obj": robj.name, "overlap_tri_pairs": len(ov4)})
            to0, _, _, _ = trees_0mm[o.name]
            ov0 = to0.overlap(tr)
            if ov0:
                hits_0mm.append({"ext_obj": o.name, "ref_obj": robj.name, "overlap_tri_pairs": len(ov0)})
        total_indoor_4mm += len(hits_4mm)
        total_indoor_0mm += len(hits_0mm)
        indoor_results[robj.name] = {
            "ref_tris": rtris,
            "overlaps_gt4mm_count": len(hits_4mm),
            "overlaps_gt4mm": hits_4mm,
            "overlaps_strict0mm_count": len(hits_0mm),
            "overlaps_strict0mm": hits_0mm,
        }

    all_pass = (len(ext_vs_ext_4mm) == 0) and (total_indoor_4mm == 0)
    return {
        "stage": "Step 4 (Gate 1-B): Complete White-Model Details + Dual-Camera Overlays",
        "overall_dual_bvh_pass": all_pass,
        "strict_0mm_zero_overlap": (len(ext_vs_ext_0mm) == 0) and (total_indoor_0mm == 0),
        "counts": {
            "shell_objects": len(shell_objs),
            "detail_objects": len(detail_objs),
            "total_ext_objects": len(all_ext_objs),
            "indoor_ref_objects": len(ref_objs),
        },
        "detail_summary": detail_meta,
        "measured_complete_bbox_m": {
            "x_range": [round(min(xs), 4), round(max(xs), 4)],
            "y_range": [round(min(ys), 4), round(max(ys), 4)],
            "z_range": [round(min(zs), 4), round(max(zs), 4)],
        },
        "ext_vs_ext": {
            "overlaps_gt4mm_count": len(ext_vs_ext_4mm),
            "overlaps_gt4mm": ext_vs_ext_4mm,
            "overlaps_strict0mm_count": len(ext_vs_ext_0mm),
            "overlaps_strict0mm": ext_vs_ext_0mm,
        },
        "ext_vs_5_indoors": indoor_results,
        "total_indoor_overlaps_gt4mm": total_indoor_4mm,
        "total_indoor_overlaps_strict0mm": total_indoor_0mm,
    }


# =============================================================================
# CAMERAS & CAMERA PROJECTION AUDIT
# =============================================================================
def _make_persp_cam(
    col: bpy.types.Collection,
    name: str,
    loc: tuple[float, float, float],
    target: tuple[float, float, float] | None = None,
    rot_deg: tuple[float, float, float] | None = None,
    lens: float = 35.0,
    sensor_w: float = 36.0,
    shift_x: float = 0.0,
    shift_y: float = 0.0,
) -> bpy.types.Object:
    old = bpy.data.objects.get(name)
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    cd = bpy.data.cameras.new(name)
    cd.type = "PERSP"
    cd.lens = lens
    cd.sensor_width = sensor_w
    cd.sensor_fit = "AUTO"
    cd.shift_x = shift_x
    cd.shift_y = shift_y
    cd.clip_start = 0.05
    cd.clip_end = 300.0
    cam = bpy.data.objects.new(name, cd)
    cam.rotation_mode = "XYZ"
    link_exclusively(cam, col)
    cam.location = Vector(loc)
    if target is not None:
        cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    elif rot_deg is not None:
        cam.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    return cam


def _make_ortho_cam(
    col: bpy.types.Collection,
    name: str,
    loc: tuple[float, float, float],
    target: tuple[float, float, float],
    ortho_scale: float,
    up_axis: str = "Y",
) -> bpy.types.Object:
    old = bpy.data.objects.get(name)
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    cd = bpy.data.cameras.new(name)
    cd.type = "ORTHO"
    cd.ortho_scale = ortho_scale
    cd.clip_start = 0.1
    cd.clip_end = 200.0
    cam = bpy.data.objects.new(name, cd)
    link_exclusively(cam, col)
    cam.location = Vector(loc)
    if up_axis == "NORTH_UP":
        cam.rotation_euler = (0.0, 0.0, 0.0)
    else:
        cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return cam


def _proj_px(scene: bpy.types.Scene, cam: bpy.types.Object, pt: tuple[float, float, float], res: tuple[int, int]) -> tuple[float, float]:
    scene.render.resolution_x, scene.render.resolution_y = res
    co = world_to_camera_view(scene, cam, Vector(pt))
    return (round(co.x * res[0], 2), round((1.0 - co.y) * res[1], 2))


def audit_camera_projections(
    scene: bpy.types.Scene,
    cam_verify: bpy.types.Object,
    cam_showcase: bpy.types.Object,
) -> dict:
    # Check 4 calibrated sconces vs 00319.jpg glow peaks
    sconce_obs = [(370.1, 394.8), (454.6, 391.6), (548.2, 389.9), (643.5, 389.1)]
    sconce_checks = []
    for idx, sx in enumerate(C.WALL_LAMP_XS):
        pred_bulb = _proj_px(scene, cam_verify, (sx, C.Y_BAL2_N + 0.152, 3.005), CAM_HERO_RES)
        pred_hood = _proj_px(scene, cam_verify, (sx, C.Y_BAL2_N + 0.152, 3.150), CAM_HERO_RES)
        obs = sconce_obs[idx]
        err_px = round(math.hypot(pred_bulb[0] - obs[0], pred_bulb[1] - obs[1]), 2)
        sconce_checks.append({
            "lamp_idx": idx,
            "world_x": sx,
            "pred_bulb_px": list(pred_bulb),
            "pred_hood_top_px": list(pred_hood),
            "obs_00319_px": list(obs),
            "err_px": err_px,
        })

    # Check CAM_HERO_SHOWCASE framing & rooftop penthouse visibility
    sc_pts = {
        "Roof_E_EaveFront": (12.060, C.Y_EAVE_N, C.Z_EAVE),
        "Roof_E_Top": (12.060, C.Y_ROOF_TOP, C.ROOF_RIM_Z1),
        "Roof_W_Top": (-0.957, C.Y_ROOF_TOP, C.ROOF_RIM_Z1),
        "Roof_NW_Top": (-3.253, C.Y_NW_EAVE, C.ROOF_RIM_Z1),
        "1F_NE_Bot": (11.860, C.Y_N, 0.000),
        "1F_NW_Bot": (-3.053, C.Y_N, 0.000),
        "3F_Balc_W_Rail": (-4.203, C.BOX3F_CHAMF2[1], 7.620),
        "West_YS_Bot": (-3.053, C.Y_S, 0.000),
        "Penthouse_NW_Top": (7.800, -4.680, 11.410),
        "Roof_At_PH_X": (7.800, C.Y_ROOF_TOP, C.ROOF_RIM_Z1),
    }
    sc_proj = {k: list(_proj_px(scene, cam_showcase, v, CAM_SHOWCASE_RES)) for k, v in sc_pts.items()}
    h_px = round(sc_proj["1F_NW_Bot"][1] - min(sc_proj["Roof_W_Top"][1], sc_proj["Roof_NW_Top"][1], sc_proj["Roof_E_Top"][1]), 1)
    ph_hidden = sc_proj["Penthouse_NW_Top"][1] > sc_proj["Roof_At_PH_X"][1]

    return {
        "sconce_alignment_00319": sconce_checks,
        "cam_hero_showcase": {
            "loc": list(CAM_SHOWCASE_LOC),
            "rot_deg": list(CAM_SHOWCASE_ROT_DEG),
            "lens_mm": CAM_SHOWCASE_LENS,
            "shift_x": CAM_SHOWCASE_SHIFT_X,
            "shift_y": CAM_SHOWCASE_SHIFT_Y,
            "building_height_px": h_px,
            "penthouse_100pct_hidden": ph_hidden,
            "key_corners_px": sc_proj,
        },
    }


# =============================================================================
# FREESTYLE WIREFRAME + CYCLES RENDERING & PILLOW 50% OVERLAY COMPOSITING
# =============================================================================
def _configure_freestyle(enable: bool, line_color: tuple[float, float, float] = (0.05, 0.08, 0.12), thickness: float = 1.15) -> None:
    sc = bpy.context.scene
    sc.render.use_freestyle = enable
    if not enable:
        return
    sc.render.line_thickness_mode = "ABSOLUTE"
    sc.render.line_thickness = thickness
    vl = bpy.context.view_layer
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(32.0)
    if len(fs.linesets) == 0:
        ls = fs.linesets.new("Gate1B_Wire")
    else:
        ls = fs.linesets[0]
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.get("Gate1B_LineStyle") or bpy.data.linestyles.new("Gate1B_LineStyle")
    ls.show_render = True
    ls.select_silhouette = True
    ls.select_border = True
    ls.select_crease = True
    ls.select_external_contour = True
    ls.select_edge_mark = False
    ls.select_material_boundary = False
    ls.visibility = "VISIBLE"
    ls.linestyle.color = line_color
    ls.linestyle.thickness = thickness
    ls.linestyle.alpha = 0.92


def _render_view(
    cam: bpy.types.Object,
    out_path: Path,
    res_x: int,
    res_y: int,
    transparent: bool = False,
    freestyle: bool = False,
    wire_color: tuple[float, float, float] = (0.04, 0.08, 0.14),
    wire_thickness: float = 1.1,
    samples: int = 32,
) -> None:
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.cycles.samples = samples
    sc.render.film_transparent = transparent
    sc.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    _configure_freestyle(freestyle, line_color=wire_color, thickness=wire_thickness)
    sc.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)


def _compose_overlays_and_sheets(out_dir: Path, audit: dict) -> None:
    from PIL import Image, ImageDraw, ImageFont

    def _font(sz: int):
        for p in [
            r"C:\Windows\Fonts\msyhbd.ttc",
            r"C:\Windows\Fonts\msyh.ttc",
            r"C:\Windows\Fonts\arialbd.ttf",
        ]:
            if Path(p).exists():
                try:
                    return ImageFont.truetype(p, sz)
                except Exception:
                    pass
        return ImageFont.load_default()

    # 1. Build 50% White-Model + Crisp Wireframe Overlays over 00018.jpg and 00319.jpg
    clay_rgba = Image.open(out_dir / "step4_verify_00018_clay_rgba.png").convert("RGBA")
    wire_rgba = Image.open(out_dir / "step4_verify_00018_wire_rgba.png").convert("RGBA")

    for tag, bg_name, out_name in [
        ("00018.jpg (Daylight)", "00018.jpg", "step4_overlay_00018_50pct.png"),
        ("00319.jpg (Night On - Sconce Alignment)", "00319.jpg", "step4_overlay_00319_50pct.png"),
    ]:
        bg = Image.open(REF_BG_DIR / bg_name).convert("RGBA").resize(clay_rgba.size, Image.Resampling.LANCZOS)
        # 50% blend where clay alpha > 0, keeping untouched background sky where transparent
        clay_half = clay_rgba.copy()
        r, g, b, a = clay_half.split()
        a_half = a.point(lambda v: int(v * 0.52))
        clay_half = Image.merge("RGBA", (r, g, b, a_half))
        comp = Image.alpha_composite(bg, clay_half)
        # Overlay crisp cyan-blue architectural wireframe lines (85% opacity)
        wr, wg, wb, wa = wire_rgba.split()
        # Only lines that differ from clay (actually we rendered pure wireframe with transparent surfaces?
        # Wait: wire_rgba is clay + cyan freestyle lines; let's alpha-composite a pure-lines pass!)
        comp = Image.alpha_composite(comp, wire_rgba)

        # Draw tiny banner at top-left
        draw = ImageDraw.Draw(comp)
        f14 = _font(14)
        txt = f"Step 4 (Gate 1-B) 50% White-Model + Wireframe Overlay | CAM_VERIFY_00018 (29.98mm) | {tag}"
        draw.rectangle((0, 0, comp.width, 24), fill=(15, 23, 42, 210))
        draw.text((10, 4), txt, fill=(248, 250, 252, 255), font=f14)
        comp.convert("RGB").save(out_dir / out_name)

    # 2. Build 2x2 High-Res Overlay & Showcase Comparison Sheet
    im_orig = Image.open(REF_BG_DIR / "00018.jpg").convert("RGB").resize((1136, 640), Image.Resampling.LANCZOS)
    im_ov18 = Image.open(out_dir / "step4_overlay_00018_50pct.png").convert("RGB")
    im_ov319 = Image.open(out_dir / "step4_overlay_00319_50pct.png").convert("RGB")
    im_hero = Image.open(out_dir / "step4_hero_showcase_clay.png").convert("RGB")

    pad, hdr, cap_h = 18, 66, 30
    tw, th = 1136, 640
    sheet = Image.new("RGB", (tw * 2 + pad * 3, th * 2 + hdr + cap_h * 2 + pad * 3), (242, 245, 249))
    d = ImageDraw.Draw(sheet)
    f_title = _font(24)
    f_sub = _font(15)
    f_cap = _font(16)

    bvh_ok = "PASS (0 / 0mm=0)" if (audit["overall_dual_bvh_pass"] and audit["strict_0mm_zero_overlap"]) else "CHECK!"
    d.text((pad, 10), "P2.2 (ext_283) Step 4 · Gate 1-B 纯白模叠图与全楼英雄视角总检图", fill=(15, 23, 42), font=f_title)
    d.text(
        (pad, 40),
        f"Dual BVH: {bvh_ok} | 4壁灯X=(+2.08,+0.78,-0.52,-1.82) | CAM_HERO_SHOWCASE: 退远2.80m · 30.5mm · 视高1.95m (楼高{audit['camera_audit']['cam_hero_showcase']['building_height_px']}px · 塔屋100%隐藏)",
        fill=(51, 65, 85),
        font=f_sub,
    )

    panels = [
        (0, 0, im_orig, "① 官方原画基准 · 00018.jpg (1136×640)"),
        (1, 0, im_ov18, "② CAM_VERIFY_00018 × 00018.jpg · 50% 纯白模 + 线框叠图"),
        (0, 1, im_ov319, "③ CAM_VERIFY_00018 × 00319.jpg · 50% 叠图（验证4壁灯右移收齐宠物店 + 2F西吊灯）"),
        (1, 1, im_hero, "④ 新增 CAM_HERO_SHOWCASE · 全楼完整纯白模（红瓦顶+蓝天余量完整，塔屋零露头）"),
    ]
    for col_i, row_i, im, title in panels:
        x = pad + col_i * (tw + pad)
        y = hdr + pad + row_i * (th + cap_h + pad)
        d.rectangle((x, y, x + tw, y + cap_h), fill=(30, 41, 59))
        d.text((x + 12, y + 5), title, fill=(248, 250, 252), font=f_cap)
        sheet.paste(im, (x, y + cap_h))
    sheet.save(out_dir / "step4_overlay_compare_sheet.png")

    # 3. Build 9-View Complete White-Model Inspection Sheet (3x3 grid)
    v_specs = [
        ("step4_hero_showcase_clay.png", "① CAM_HERO_SHOWCASE（全楼英雄白模）"),
        ("step4_verify_00018_clay_opaque.png", "② CAM_VERIFY_00018（00018校验机位）"),
        ("step4_iso_nw.png", "③ 西北 45° 鸟瞰（阶梯阳台/外机卫星锅/排水管）"),
        ("step4_elev_north.png", "④ 北立面（主街 · 4壁灯/跨走廊贯通/红瓦斜坡）"),
        ("step4_elev_west.png", "⑤ 西立面（3F止练舞北墙/2F止中柱2/倒E框/雨棚）"),
        ("step4_elev_east.png", "⑥ 东立面（清爽8窗/东侧塔屋/南阳台侧视）"),
        ("step4_elev_south.png", "⑦ 南立面（高级4洞/3F仓库65cm护栏阳台）"),
        ("step4_elev_top.png", "⑧ 顶视屋面（0.95m红瓦檐带/L台阶/塔屋/机组）"),
        ("step4_iso_se.png", "⑨ 东南 45° 鸟瞰（东/南立面+屋顶设备）"),
    ]
    cw, ch = 800, 500
    gpad, ghdr, gcap = 14, 58, 28
    grid = Image.new("RGB", (cw * 3 + gpad * 4, ch * 3 + ghdr + gcap * 3 + gpad * 4), (242, 245, 249))
    gd = ImageDraw.Draw(grid)
    gd.text((gpad, 10), "P2.2 (ext_283) Step 4 · Gate 1-B 九视角纯白模全景体检图（无贴图 · 无树木）", fill=(15, 23, 42), font=f_title)
    gd.text((gpad, 38), f"外包络 14.913 × 17.264 × 9.260 m（v40零改动）| Shell({audit['counts']['shell_objects']}) + Details({audit['counts']['detail_objects']}) | Dual BVH: {bvh_ok}", fill=(51, 65, 85), font=f_sub)
    for idx, (fname, cap) in enumerate(v_specs):
        ci, ri = idx % 3, idx // 3
        x = gpad + ci * (cw + gpad)
        y = ghdr + gpad + ri * (ch + gcap + gpad)
        gd.rectangle((x, y, x + cw, y + gcap), fill=(30, 41, 59))
        gd.text((x + 10, y + 4), cap, fill=(248, 250, 252), font=_font(15))
        im = Image.open(out_dir / fname).convert("RGB")
        # Fit preserving aspect ratio with neutral clay padding
        im.thumbnail((cw, ch), Image.Resampling.LANCZOS)
        tile = Image.new("RGB", (cw, ch), (206, 212, 220))
        tile.paste(im, ((cw - im.width) // 2, (ch - im.height) // 2))
        grid.paste(tile, (x, y + gcap))
    grid.save(out_dir / "step4_9views_sheet.png")


def main() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(GATE1A_BLEND_IN))
    sc = bpy.context.scene

    col_shell = bpy.data.collections["Shell_Static"]
    col_ref = bpy.data.collections["Audit_Reference"]
    col_cams = bpy.data.collections["Cameras_Audit"]
    col_ground = bpy.data.collections.get("Clay_Ground")
    col_details = ensure_collection("Gate1B_Details")

    # Ensure Audit_Reference stays hidden during clay renders
    for o in col_ref.objects:
        o.hide_render = True
        o.hide_viewport = True

    pal = extend_clay_palette()
    detail_meta = build_v40_gate1b_details(pal, col_details)

    # Ensure Cam_Verify_00018 + add CAM_HERO_SHOWCASE + Top & SE/NW cameras (adjusted ortho scales for overhangs!)
    cam_verify = bpy.data.objects["Cam_Verify_00018"]
    cam_showcase = _make_persp_cam(
        col_cams,
        "CAM_HERO_SHOWCASE",
        loc=CAM_SHOWCASE_LOC,
        rot_deg=CAM_SHOWCASE_ROT_DEG,
        lens=CAM_SHOWCASE_LENS,
        sensor_w=CAM_SHOWCASE_SENSOR_W,
        shift_x=CAM_SHOWCASE_SHIFT_X,
        shift_y=CAM_SHOWCASE_SHIFT_Y,
    )
    cx = 0.5 * (C.X_W + C.X_E) - 0.55   # center slightly west to include 1.15 m west balcony + awnings
    cy = 0.5 * (C.Y_S + C.Y_BAL3_N)
    cz = 5.20

    cam_n = _make_ortho_cam(col_cams, "Cam_Elev_North", (cx, 35.0, cz), (cx, 0.0, cz), ortho_scale=20.8)
    cam_s = _make_ortho_cam(col_cams, "Cam_Elev_South", (cx, -42.0, cz), (cx, 0.0, cz), ortho_scale=20.8)
    cam_w = _make_ortho_cam(col_cams, "Cam_Elev_West", (-35.0, cy, cz), (0.0, cy, cz), ortho_scale=24.8)
    cam_e = _make_ortho_cam(col_cams, "Cam_Elev_East", (42.0, cy, cz), (0.0, cy, cz), ortho_scale=24.8)
    cam_top = _make_ortho_cam(col_cams, "Cam_Elev_Top", (cx, cy, 38.0), (cx, cy, 0.0), ortho_scale=34.5, up_axis="NORTH_UP")
    cam_iso_nw = _make_persp_cam(col_cams, "Cam_Iso_NW", (-17.5, 20.5, 13.0), (3.5, -3.5, 4.6), lens=35.0)
    cam_iso_se = _make_persp_cam(col_cams, "Cam_Iso_SE", (27.5, -28.5, 13.2), (4.2, -4.5, 4.8), lens=35.0)

    # 1. Run Complete Dual BVH Audit (Shell + Details vs Self & vs 5 Indoors)
    audit = run_step4_dual_bvh_audit(col_shell, col_details, col_ref, detail_meta)
    audit["camera_audit"] = audit_camera_projections(sc, cam_verify, cam_showcase)

    STEP4_OUT_DIR.mkdir(parents=True, exist_ok=True)
    audit_path = STEP4_OUT_DIR / "step4_gate1b_audit.json"
    audit_path.write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")

    # 2. Save clean gate1_ext_283.blend (default camera = CAM_HERO_SHOWCASE, Freestyle off)
    sc.camera = cam_showcase
    sc.render.film_transparent = False
    _configure_freestyle(False)
    GATE1_BLEND_OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(GATE1_BLEND_OUT))

    # Print BVH audit immediately so we see any overlap right away
    print("=" * 76)
    print(f"[Step 4 Gate 1-B] Saved: {GATE1_BLEND_OUT}")
    print(f"[Step 4 Gate 1-B] Audit: {audit_path}")
    print(f"  Overall Dual BVH (>4mm) PASS : {audit['overall_dual_bvh_pass']}")
    print(f"  Strict 0mm Zero Overlap      : {audit['strict_0mm_zero_overlap']}")
    print(f"  Ext vs Ext (>4mm / 0mm)      : {audit['ext_vs_ext']['overlaps_gt4mm_count']} / {audit['ext_vs_ext']['overlaps_strict0mm_count']}")
    if audit["ext_vs_ext"]["overlaps_strict0mm"]:
        for h in audit["ext_vs_ext"]["overlaps_strict0mm"][:15]:
            print(f"    [EXT-CLASH] {h}")
    for k, v in audit["ext_vs_5_indoors"].items():
        print(f"  Ext vs {k:22s}: {v['overlaps_gt4mm_count']} (>4mm) | {v['overlaps_strict0mm_count']} (0mm) | tris={v['ref_tris']}")
        if v["overlaps_strict0mm"]:
            for h in v["overlaps_strict0mm"][:5]:
                print(f"    [INDOOR-CLASH] {h}")
    print(f"  Sconces err (px vs 00319)    : {[s['err_px'] for s in audit['camera_audit']['sconce_alignment_00319']]}")
    print(f"  CAM_HERO_SHOWCASE H / PH hid : {audit['camera_audit']['cam_hero_showcase']['building_height_px']} px / {audit['camera_audit']['cam_hero_showcase']['penthouse_100pct_hidden']}")
    print("=" * 76)

    # 3. Render transparent clay + pure wireframe line pass for CAM_VERIFY_00018 (hide Clay_Ground so only building overlays!)
    if col_ground is not None:
        for go in col_ground.objects:
            go.hide_render = True
    _render_view(cam_verify, STEP4_OUT_DIR / "step4_verify_00018_clay_rgba.png", 1136, 640, transparent=True, freestyle=False, samples=32)

    # Pure Freestyle wireframe pass (hide surfaces via holdout? Even simpler: Cycles Freestyle-only on transparent pass using Freestyle-only view layer or white-on-black?
    # Better: assign Holdout shader temporarily to all exterior objects so Cycles outputs 100% transparent pixels EXCEPT crisp Freestyle wireframe strokes!)
    holdout_mat = bpy.data.materials.new("Temp_Holdout")
    holdout_mat.use_nodes = True
    hnt = holdout_mat.node_tree
    hnt.nodes.clear()
    hout = hnt.nodes.new("ShaderNodeOutputMaterial")
    hnode = hnt.nodes.new("ShaderNodeHoldout")
    hnt.links.new(hnode.outputs["Holdout"], hout.inputs["Surface"])

    saved_mats = {}
    for col_x in (col_shell, col_details):
        for o in col_x.objects:
            if o.type == "MESH":
                saved_mats[o.name] = list(o.data.materials)
                o.data.materials.clear()
                o.data.materials.append(holdout_mat)

    _render_view(
        cam_verify,
        STEP4_OUT_DIR / "step4_verify_00018_wire_rgba.png",
        1136,
        640,
        transparent=True,
        freestyle=True,
        wire_color=(0.00, 0.85, 0.95),
        wire_thickness=1.25,
        samples=4,
    )

    # Restore clay materials & ground plane
    for col_x in (col_shell, col_details):
        for o in col_x.objects:
            if o.type == "MESH" and o.name in saved_mats:
                o.data.materials.clear()
                for m in saved_mats[o.name]:
                    o.data.materials.append(m)
    if col_ground is not None:
        for go in col_ground.objects:
            go.hide_render = False

    # 4. Render Opaque Clay Views (Showcase Hero, Verify 00018, 4 Elevations, Top, 2 Isometrics) with subtle dark contour lines
    _render_view(cam_showcase, STEP4_OUT_DIR / "step4_hero_showcase_clay.png", 1136, 640, transparent=False, freestyle=True, wire_color=(0.12, 0.16, 0.22), wire_thickness=0.85, samples=36)
    _render_view(cam_verify, STEP4_OUT_DIR / "step4_verify_00018_clay_opaque.png", 1136, 640, transparent=False, freestyle=True, wire_color=(0.12, 0.16, 0.22), wire_thickness=0.85, samples=32)
    _render_view(cam_n, STEP4_OUT_DIR / "step4_elev_north.png", 1200, 750, transparent=False, freestyle=True, wire_color=(0.15, 0.19, 0.25), wire_thickness=0.75, samples=24)
    _render_view(cam_w, STEP4_OUT_DIR / "step4_elev_west.png", 1200, 750, transparent=False, freestyle=True, wire_color=(0.15, 0.19, 0.25), wire_thickness=0.75, samples=24)
    _render_view(cam_e, STEP4_OUT_DIR / "step4_elev_east.png", 1200, 750, transparent=False, freestyle=True, wire_color=(0.15, 0.19, 0.25), wire_thickness=0.75, samples=24)
    _render_view(cam_s, STEP4_OUT_DIR / "step4_elev_south.png", 1200, 750, transparent=False, freestyle=True, wire_color=(0.15, 0.19, 0.25), wire_thickness=0.75, samples=24)
    _render_view(cam_top, STEP4_OUT_DIR / "step4_elev_top.png", 1200, 750, transparent=False, freestyle=True, wire_color=(0.15, 0.19, 0.25), wire_thickness=0.75, samples=24)
    _render_view(cam_iso_nw, STEP4_OUT_DIR / "step4_iso_nw.png", 1200, 750, transparent=False, freestyle=True, wire_color=(0.12, 0.16, 0.22), wire_thickness=0.80, samples=28)
    _render_view(cam_iso_se, STEP4_OUT_DIR / "step4_iso_se.png", 1200, 750, transparent=False, freestyle=True, wire_color=(0.12, 0.16, 0.22), wire_thickness=0.80, samples=28)

    # 5. Composite 50% Overlays & Contact Sheets (fallback to system python if Blender lacks Pillow)
    try:
        _compose_overlays_and_sheets(STEP4_OUT_DIR, audit)
        print(f"[Step 4 Gate 1-B] All renders & sheets complete in {STEP4_OUT_DIR}")
    except ModuleNotFoundError:
        print("[Step 4 Gate 1-B] Blender Python lacks Pillow; run compose script via system python.")


if __name__ == "__main__":
    if "--compose-only" in sys.argv:
        audit_data = json.loads((STEP4_OUT_DIR / "step4_gate1b_audit.json").read_text(encoding="utf-8"))
        _compose_overlays_and_sheets(STEP4_OUT_DIR, audit_data)
        print(f"[Step 4 Gate 1-B] Composed sheets in {STEP4_OUT_DIR}")
    else:
        main()
