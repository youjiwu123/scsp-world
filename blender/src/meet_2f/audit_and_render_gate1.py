"""Automated BVH zero-overlap + grounding audit & 5-view 1920x1080 Cycles renderer for Gate 1.

Outputs:
1. `D:\283_World\docs\gate1_meet_bvh_report.json`
2. `D:\283_World\blender\renders\gate1_meet\`:
   - `gate1_meet_floorplan.png` (orthographic ceiling-off plan + metric scale ruler + zone & anchor labels)
   - `gate1_meet_conf_00623_match.png` & `gate1_meet_conf_vs_00623.png`
   - `gate1_meet_stream_bv17_match.png` & `gate1_meet_stream_vs_bv17.png`
   - `gate1_meet_pan_wide.png`
   - `gate1_meet_hero_props_closeup.png`
"""

from __future__ import annotations
import json
import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SCENE_PATH = Path(r"D:\283_World\blender\scenes\gate1_meet_stream_2f.blend")
REPORT_JSON_PATH = Path(r"D:\283_World\docs\gate1_meet_bvh_report.json")
RENDER_DIR = Path(r"D:\283_World\blender\renders\gate1_meet")

REF_00623_JPG = Path(
    r"D:\DeepSeek-Workspaces\default-workspace\projects\shinycolors\output\seiseki_283_world\references\enza_bg_all\00623.jpg"
)
REF_BV17_F060 = Path(
    r"<USER_HOME>\.gemini\antigravity\brain\95a25776-cff8-4ecf-b662-59c69325e1f7\scratch\bv17_analysis\frames_mp4\f_060.png"
)
REF_BV17_TABLE_ZOOM = Path(
    r"<USER_HOME>\.gemini\antigravity\brain\95a25776-cff8-4ecf-b662-59c69325e1f7\scratch\bv17_analysis\table_tv_zoom.jpg"
)

TABLETOP_PROP_NAMES = {
    "Prop_TablePlant_01",
    "Prop_TablePlant_02",
    "Prop_Kagamimochi",
    "Prop_NotePC_Conf",
    "Prop_TabletPC_Conf",
    "Prop_TabletPC_Stream",
    "Prop_Binder_Conf",
    "Prop_File_Conf",
}
ATTACHED_SCREEN_NAMES = {"Screen_283_VideoPlayer"}


def _world_bvh_from_object(obj: bpy.types.Object, shrink_m: float = 0.0) -> tuple[BVHTree, Vector, Vector, int]:
    """Build a world-space BVHTree from `obj`, optionally shrunk inward by `shrink_m` for contact tolerance."""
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
        min_dim = min(dims.x, dims.y, dims.z)
        safe_shrink = min(shrink_m, 0.22 * min_dim)
        if safe_shrink > 1e-6:
            for v in bm.verts:
                v.co -= v.normal * safe_shrink

    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    tri_count = len(bm.faces)
    tree = BVHTree.FromBMesh(bm, epsilon=0.0)
    bm.free()
    return tree, bmin, bmax, tri_count


def _aabb_intersects(min_a: Vector, max_a: Vector, min_b: Vector, max_b: Vector, pad: float = 0.0) -> bool:
    return (
        min_a.x <= max_b.x + pad and max_a.x >= min_b.x - pad
        and min_a.y <= max_b.y + pad and max_a.y >= min_b.y - pad
        and min_a.z <= max_b.z + pad and max_a.z >= min_b.z - pad
    )


def run_bvh_and_grounding_audit() -> dict:
    """Run pairwise world-space BVH collision & grounding audit and save `gate1_meet_bvh_report.json`."""
    bpy.context.view_layer.update()

    shell_col = bpy.data.collections["Shell_Static"]
    props_col = bpy.data.collections["Props_Movable"]
    anc_col = bpy.data.collections["Anchors_Gameplay"]

    shell_objs = sorted([o for o in shell_col.objects if o.type == "MESH"], key=lambda o: o.name)
    prop_objs = sorted([o for o in props_col.objects if o.type == "MESH"], key=lambda o: o.name)
    anc_objs = sorted([o for o in anc_col.objects if o.type == "EMPTY"], key=lambda o: o.name)

    all_mesh_objs = shell_objs + prop_objs

    raw_trees = {}
    tol_trees = {}
    bboxes = {}
    tris_map = {}

    # 0.5mm combined contact tolerance -> 0.25mm inward per mesh
    for o in all_mesh_objs:
        t_raw, bmin, bmax, n_tri = _world_bvh_from_object(o, shrink_m=0.0)
        t_tol, _, _, _ = _world_bvh_from_object(o, shrink_m=0.00025)
        raw_trees[o.name] = t_raw
        tol_trees[o.name] = t_tol
        bboxes[o.name] = (bmin, bmax)
        tris_map[o.name] = n_tri

    prop_vs_prop_illegal = []
    prop_vs_shell_illegal = []
    shell_vs_shell_illegal = []
    raw_contact_touches = []

    def _check_pair(a: bpy.types.Object, b: bpy.types.Object, category: str, target_list: list) -> None:
        min_a, max_a = bboxes[a.name]
        min_b, max_b = bboxes[b.name]
        if not _aabb_intersects(min_a, max_a, min_b, max_b, pad=0.001):
            return
        ov_raw = raw_trees[a.name].overlap(raw_trees[b.name])
        ov_tol = tol_trees[a.name].overlap(tol_trees[b.name])
        if ov_tol:
            target_list.append({
                "obj_a": a.name,
                "obj_b": b.name,
                "category": category,
                "overlap_tri_pairs_after_0_5mm_tol": len(ov_tol),
                "raw_tri_pairs": len(ov_raw),
            })
        elif ov_raw:
            raw_contact_touches.append({
                "obj_a": a.name,
                "obj_b": b.name,
                "category": category,
                "sub_0_5mm_touch_pairs": len(ov_raw),
            })

    # 1. Prop vs Prop
    for i in range(len(prop_objs)):
        for j in range(i + 1, len(prop_objs)):
            _check_pair(prop_objs[i], prop_objs[j], "prop_vs_prop", prop_vs_prop_illegal)

    # 2. Prop vs Shell (walls, baseboard, window frames/blinds, floor, ceiling)
    for p in prop_objs:
        for s in shell_objs:
            _check_pair(p, s, "prop_vs_shell", prop_vs_shell_illegal)

    # 3. Shell vs Shell
    for i in range(len(shell_objs)):
        for j in range(i + 1, len(shell_objs)):
            _check_pair(shell_objs[i], shell_objs[j], "shell_vs_shell", shell_vs_shell_illegal)

    # 4. Grounding Audit
    grounding_entries = []
    grounding_failures = []
    for p in prop_objs:
        bmin, bmax = bboxes[p.name]
        min_z = round(float(bmin.z), 6)
        max_z = round(float(bmax.z), 6)
        if p.name in ATTACHED_SCREEN_NAMES:
            cat = "attached_tv_screen"
            passed = 1.05 <= min_z <= 1.20
            expected_range = [1.05, 1.20]
        elif p.name in TABLETOP_PROP_NAMES:
            cat = "tabletop_prop"
            passed = 0.7200 <= min_z <= 0.7220
            expected_range = [0.7200, 0.7220]
        else:
            cat = "floor_prop"
            passed = 0.0000 <= min_z <= 0.0020
            expected_range = [0.0000, 0.0020]

        entry = {
            "name": p.name,
            "category": cat,
            "min_z_m": min_z,
            "max_z_m": max_z,
            "bbox_min_xyz": [round(float(c), 4) for c in bmin],
            "bbox_max_xyz": [round(float(c), 4) for c in bmax],
            "tris": tris_map[p.name],
            "expected_min_z_range_m": expected_range,
            "pass": passed,
        }
        grounding_entries.append(entry)
        if not passed:
            grounding_failures.append(entry)

    total_illegal = len(prop_vs_prop_illegal) + len(prop_vs_shell_illegal) + len(shell_vs_shell_illegal)

    report = {
        "scene": str(SCENE_PATH),
        "tolerance_mm": 0.5,
        "summary": {
            "shell_mesh_count": len(shell_objs),
            "movable_prop_mesh_count": len(prop_objs),
            "gameplay_anchor_count": len(anc_objs),
            "total_tris": sum(tris_map.values()),
            "prop_vs_prop_illegal_overlaps": len(prop_vs_prop_illegal),
            "prop_vs_shell_illegal_overlaps": len(prop_vs_shell_illegal),
            "shell_vs_shell_illegal_overlaps": len(shell_vs_shell_illegal),
            "cross_object_illegal_overlap_total": total_illegal,
            "sub_0_5mm_contact_touches": len(raw_contact_touches),
            "grounding_failures_count": len(grounding_failures),
            "all_checks_passed": (total_illegal == 0 and len(grounding_failures) == 0),
        },
        "illegal_overlaps": prop_vs_prop_illegal + prop_vs_shell_illegal + shell_vs_shell_illegal,
        "sub_0_5mm_contacts": raw_contact_touches,
        "grounding_audit": grounding_entries,
        "gameplay_anchors": [
            {
                "name": a.name,
                "location_xyz": [round(float(c), 4) for c in a.location],
                "yaw_deg": round(math.degrees(a.rotation_euler.z), 2),
            }
            for a in anc_objs
        ],
    }

    REPORT_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    with REPORT_JSON_PATH.open("w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(
        f"[BVH Audit] illegal_overlaps={total_illegal} "
        f"(prop-prop={len(prop_vs_prop_illegal)}, prop-shell={len(prop_vs_shell_illegal)}, shell-shell={len(shell_vs_shell_illegal)}), "
        f"grounding_failures={len(grounding_failures)}, total_tris={report['summary']['total_tris']}"
    )
    if total_illegal > 0:
        for item in report["illegal_overlaps"]:
            print("  [OVERLAP]", item)
    if grounding_failures:
        for gf in grounding_failures:
            print("  [GROUNDING FAIL]", gf)
    return report


def configure_cycles_gpu() -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    # Enable AMD Radeon RX 7900 XTX HIP GPU if available
    prefs = bpy.context.preferences.addons["cycles"].preferences
    device_types = [d[0] for d in prefs.get_device_types(bpy.context)]
    if "HIP" in device_types:
        prefs.compute_device_type = "HIP"
        prefs.get_devices()
        for dev in prefs.devices:
            dev.use = (dev.type == "HIP")
        scene.cycles.device = "GPU"
    else:
        scene.cycles.device = "CPU"

    scene.cycles.samples = 96
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.012
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 3
    scene.cycles.transparent_max_bounces = 6

    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.30


def _annotate_floorplan_png(raw_png: Path, out_png: Path) -> None:
    """Overlay crisp metric scale ticks (0..8m) + zone badges + ANC_2FMeet_* callouts onto top-down orthographic render."""
    from PIL import Image, ImageDraw, ImageFont

    img = Image.open(raw_png).convert("RGBA")
    W, H = img.size  # 1920 x 1080
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    try:
        font_title = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", 24)
        font_lbl = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", 16)
        font_anc = ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", 13)
        font_tick = ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", 14)
    except Exception:
        font_title = font_lbl = font_anc = font_tick = ImageFont.load_default()

    # Cam_G1_Floorplan is at (4.0, 4.0, 9.5) looking straight down (-Z), +X right, +Y up, ortho_scale = 16.8m across W=1920
    ortho_w = 16.8
    ortho_h = ortho_w * (H / W)  # 9.45m

    def world_to_px(wx: float, wy: float) -> tuple[int, int]:
        px = int(round((wx - (4.0 - 0.5 * ortho_w)) / ortho_w * W))
        py = int(round(((4.0 + 0.5 * ortho_h) - wy) / ortho_h * H))
        return px, py

    # Header bar
    draw.rounded_rectangle([(24, 18), (645, 76)], radius=8, fill=(24, 30, 42, 220))
    draw.text((38, 26), "2F 大会议室 & 直播角 · Gate 1 正交平面图 (8.00m × 8.00m)", fill=(245, 248, 255, 255), font=font_title)
    draw.text((38, 54), "+X = East (东)  |  +Y = North (北)  |  BVH Overlaps >0.5mm: 0  |  All Props Grounded", fill=(175, 205, 245, 255), font=font_anc)

    # X-axis metric ruler below South wall (wy = -0.42m)
    x0_px, y_rul = world_to_px(0.0, -0.42)
    x8_px, _ = world_to_px(8.0, -0.42)
    draw.line([(x0_px, y_rul), (x8_px, y_rul)], fill=(35, 48, 72, 235), width=3)
    for m_i in range(9):
        tx, _ = world_to_px(float(m_i), -0.42)
        draw.line([(tx, y_rul - 8), (tx, y_rul + 8)], fill=(35, 48, 72, 235), width=2)
        draw.text((tx - 14, y_rul + 10), f"{m_i}.0m", fill=(25, 35, 55, 255), font=font_tick)

    # Y-axis metric ruler left of West wall (wx = -0.48m)
    x_yrul, y0_px = world_to_px(-0.48, 0.0)
    _, y8_px = world_to_px(-0.48, 8.0)
    draw.line([(x_yrul, y0_px), (x_yrul, y8_px)], fill=(35, 48, 72, 235), width=3)
    for m_i in range(9):
        _, ty = world_to_px(-0.48, float(m_i))
        draw.line([(x_yrul - 8, ty), (x_yrul + 8, ty)], fill=(35, 48, 72, 235), width=2)
        draw.text((x_yrul - 48, ty - 8), f"{m_i}.0m", fill=(25, 35, 55, 255), font=font_tick)

    # Zone labels
    zones = [
        (0.72, 7.10, "西北L凸块", (65, 72, 85, 205)),
        (3.85, 7.35, "北会议区 (3.20×1.15m长桌 + 8转椅)", (32, 68, 118, 210)),
        (2.10, 3.30, "西侧 4.44m 贯通走廊", (52, 92, 78, 205)),
        (6.20, 4.58, "4扇无缝天蓝屏风 + 南面白板", (42, 98, 145, 215)),
        (6.35, 0.65, "东南直播角 (直播桌/镜饼/DV/283电视)", (118, 58, 42, 215)),
    ]
    for zx, zy, ztxt, zcol in zones:
        px, py = world_to_px(zx, zy)
        bbox = draw.textbbox((0, 0), ztxt, font=font_lbl)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.rounded_rectangle([(px - tw // 2 - 8, py - th // 2 - 4), (px + tw // 2 + 8, py + th // 2 + 6)], radius=5, fill=zcol)
        draw.text((px - tw // 2, py - th // 2), ztxt, fill=(255, 255, 255, 255), font=font_lbl)

    # Gameplay Anchor markers (`ANC_2FMeet_*`)
    anc_col = bpy.data.collections["Anchors_Gameplay"]
    for a in anc_col.objects:
        ax, ay = a.location.x, a.location.y
        px, py = world_to_px(ax, ay)
        short = a.name.replace("ANC_2FMeet_", "")
        draw.ellipse([(px - 5, py - 5), (px + 5, py + 5)], fill=(235, 68, 52, 255), outline=(255, 255, 255, 255), width=2)
        draw.rounded_rectangle([(px + 7, py - 9), (px + 9 + len(short) * 7, py + 8)], radius=3, fill=(22, 28, 38, 205))
        draw.text((px + 10, py - 8), short, fill=(255, 228, 165, 255), font=font_anc)

    out_img = Image.alpha_composite(img, overlay).convert("RGB")
    out_img.save(out_png, quality=95)


def _build_side_by_side_comparison(
    render_png: Path,
    ref_img_path: Path,
    out_png: Path,
    title_left: str,
    title_right: str,
) -> None:
    """Create clean 1920x1080 side-by-side comparison board (Left = Official Reference, Right = Gate 1 Cycles Render)."""
    from PIL import Image, ImageDraw, ImageFont

    canvas = Image.new("RGB", (1920, 1080), (20, 24, 32))
    draw = ImageDraw.Draw(canvas)
    try:
        font_hdr = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", 22)
        font_sub = ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", 15)
    except Exception:
        font_hdr = font_sub = ImageFont.load_default()

    ref_im = Image.open(ref_img_path).convert("RGB")
    ren_im = Image.open(render_png).convert("RGB")

    # Fit each image into 936 x 526 (16:9) panel centered vertically, plus zoomed detail crop strip underneath!
    panel_w, panel_h = 936, 526
    ref_fit = ref_im.resize((panel_w, panel_h), Image.Resampling.LANCZOS)
    ren_fit = ren_im.resize((panel_w, panel_h), Image.Resampling.LANCZOS)

    y_top = 86
    canvas.paste(ref_fit, (16, y_top))
    canvas.paste(ren_fit, (968, y_top))

    draw.text((20, 24), title_left, fill=(245, 248, 255), font=font_hdr)
    draw.text((972, 24), title_right, fill=(165, 225, 255), font=font_hdr)
    draw.text((20, 56), f"Source: {ref_img_path.name}", fill=(160, 172, 192), font=font_sub)
    draw.text((972, 56), f"Render: {render_png.name} (Cycles HIP Denoised | BVH Illegal Overlaps = 0)", fill=(160, 198, 175), font=font_sub)

    # Bottom detail comparison row (380px tall): left-half crop & right-half crop at 1:1 native detail!
    y_bot = 656
    crop_h_src = int(ren_im.height * 0.42)
    crop_w_src = int(crop_h_src * (panel_w / 390.0))

    def _center_crop(im: Image.Image, fx: float, fy: float) -> Image.Image:
        cw = int(im.width * 0.56)
        ch = int(cw * (390.0 / panel_w))
        x0 = max(0, min(im.width - cw, int(im.width * fx - cw // 2)))
        y0 = max(0, min(im.height - ch, int(im.height * fy - ch // 2)))
        return im.crop((x0, y0, x0 + cw, y0 + ch)).resize((panel_w, 390), Image.Resampling.LANCZOS)

    canvas.paste(_center_crop(ref_im, 0.52, 0.56), (16, y_bot))
    canvas.paste(_center_crop(ren_im, 0.52, 0.56), (968, y_bot))
    draw.text((20, 626), "1.8x 局部构图与家具细节放大对照 (Reference Detail)", fill=(210, 218, 232), font=font_sub)
    draw.text((972, 626), "1.8x 白模倒角 / 弧面转椅 / 窗户比例放大对照 (Gate 1 Detail)", fill=(210, 232, 218), font=font_sub)

    canvas.save(out_png, quality=95)


def render_all_gate1_views() -> None:
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    configure_cycles_gpu()
    scene = bpy.context.scene

    # 1. Orthographic Floorplan (hide ceiling + ceiling disc lights from camera so interior is unobscured)
    ceil_objs = [
        bpy.data.objects["Shell_Ceiling"],
        bpy.data.objects["Shell_CeilingLight_North"],
        bpy.data.objects["Shell_CeilingLight_South"],
    ]
    for co in ceil_objs:
        co.hide_render = True

    raw_fp = RENDER_DIR / "_raw_floorplan.png"
    scene.camera = bpy.data.objects["Cam_G1_Floorplan"]
    scene.render.filepath = str(raw_fp)
    bpy.ops.render.render(write_still=True)

    for co in ceil_objs:
        co.hide_render = False

    # 2. East-looking 00623 Photogrammetry Match (Cam_G1_Conf00623 at X = -1.85m outside West wall):
    #    Temporarily hide West wall & NW block occluders ONLY for this single frame, then restore immediately!
    west_occluders = [
        bpy.data.objects[n]
        for n in ("Shell_Wall_West", "Shell_Block_NW", "Shell_PosterBoard_NW", "Shell_Door_SW")
        if n in bpy.data.objects
    ]
    for wo in west_occluders:
        wo.hide_render = True
    scene.camera = bpy.data.objects["Cam_G1_Conf00623"]
    scene.render.filepath = str(RENDER_DIR / "gate1_meet_conf_00623_match.png")
    bpy.ops.render.render(write_still=True)
    for wo in west_occluders:
        wo.hide_render = False

    # 3..6. Remaining Interior Perspective Views (with full 100% closed room shell & ceiling active!)
    persp_jobs = [
        ("Cam_G1_ConfNorthBV17", "gate1_meet_conf_bv17_north.png"),
        ("Cam_G1_StreamBV17", "gate1_meet_stream_bv17_match.png"),
        ("Cam_G1_PanWide", "gate1_meet_pan_wide.png"),
        ("Cam_G1_HeroCloseup", "gate1_meet_hero_props_closeup.png"),
    ]
    for cam_name, fname in persp_jobs:
        scene.camera = bpy.data.objects[cam_name]
        scene.render.filepath = str(RENDER_DIR / fname)
        bpy.ops.render.render(write_still=True)

    # Run Pillow annotation & side-by-side comparison composition via host Python (with Pillow)
    import os
    import subprocess
    host_py_candidates = [
        os.path.expandvars(r"%LOCALAPPDATA%\PRISM\tools\unitypy\Scripts\python.exe"),
        "python",
    ]
    host_py = next((p for p in host_py_candidates if os.path.exists(p) or p == "python"), "python")
    compose_script = Path(__file__).resolve().parent / "post_compose_renders.py"
    subprocess.run(
        [
            host_py,
            str(compose_script),
            str(RENDER_DIR),
            str(REPORT_JSON_PATH),
            str(REF_00623_JPG),
            str(REF_BV17_F060),
            str(REF_BV17_TABLE_ZOOM),
        ],
        check=True,
    )
    print(f"[Gate1 Render] All 5 views + 2 comparison sheets rendered to {RENDER_DIR}")


if __name__ == "__main__":
    if SCENE_PATH.exists():
        bpy.ops.wm.open_mainfile(filepath=str(SCENE_PATH))
    else:
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        from meet_2f.build_meet_stream_gate1 import build_all
        build_all()

    report = run_bvh_and_grounding_audit()
    if not report["summary"]["all_checks_passed"]:
        raise RuntimeError(f"BVH or Grounding Audit FAILED! Details in {REPORT_JSON_PATH}")
    render_all_gate1_views()
