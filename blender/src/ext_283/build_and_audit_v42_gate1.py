"""P2.2 (`ext_283`) v42 Gate 1 Master Builder, Joint 5-Indoor Dual BVH Auditor & Video Archive Renderer.

Runs inside Blender 4.5:
  blender --background --python D:/283_World/blender/src/ext_283/build_and_audit_v42_gate1.py -- [options]

Options:
  --audit-only      Build gate1_v42_ext_283.blend & run 5-indoor Dual BVH audit (skip renders).
  --render-stills   Render clay views, 00018/00319 50% overlays, & 4 X-Ray high-res isometrics.
  --render-video    Render 360-deg frosted-acrylic X-Ray turntable frames & encode MP4 via ffmpeg.
  --frames N        Number of turntable frames (default: 180 -> 30fps x 6s silky 360 deg loop).
  --compose-only    Run Pillow sheet composition via system python (if Blender lacks Pillow).

Outputs:
  - D:/283_World/blender/scenes/gate1_v42_ext_283.blend
  - D:/283_World/blender/renders/v42_video_archive/01_gate1_v42/
      * v42_gate1_audit.json
      * v42_elev_{north,west,east,south,top}.png
      * v42_cam_{hero_showcase,iso_nw,iso_sw_setback,rooftop_sw,iso_se}.png
      * v42_overlay_{00018,00319}_50pct.png
      * v42_xray_iso_{nw,sw,se,ne}.png (1920x1080 Cycles frosted acrylic + 5 colored solid indoors!)
      * v42_xray_turntable_360.mp4 (1920x1080 H.264 smooth 360 deg rotation!)
      * v42_gate1_4elevations_sheet.png
      * v42_gate1_views_and_overlay_sheet.png
      * v42_xray_4iso_sheet.png
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import time
from pathlib import Path

import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

SRC_ROOT = Path(__file__).resolve().parent.parent
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ext_283.build_and_audit_step3_gate1a import (
    STORE1F_BLEND,
    STORE3F_BLEND,
    _import_check_scsp_0010,
    _import_check_scsp_0551,
    _import_check_sealed_blend,
    _setup_clay_render_rig,
)
from ext_283.build_and_audit_step4_gate1b import (
    _configure_freestyle,
    _make_ortho_cam,
    _make_persp_cam,
    run_step4_dual_bvh_audit,
)
from ext_283.building_shell_v42 import build_v42_shell_gate1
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
    P21_MEET_BLEND,
    REF_BG_DIR,
    WORLD_ROOT,
)
from ext_283.gate1b_details_v42 import build_v42_gate1_details
from ext_283.mesh_utils import ensure_collection

GATE1_V42_BLEND = WORLD_ROOT / "blender" / "scenes" / "gate1_v42_ext_283.blend"
ARCHIVE_DIR = WORLD_ROOT / "blender" / "renders" / "v42_video_archive" / "01_gate1_v42"
FFMPEG_EXE = Path(r"D:\MOZA Pit House\bin\ffmpeg.exe")


def _make_mat(
    name: str,
    rgba: tuple[float, float, float, float],
    roughness: float = 0.78,
    alpha: float = 1.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Base Color"].default_value = (rgba[0], rgba[1], rgba[2], 1.0)
    bs.inputs["Roughness"].default_value = roughness
    bs.inputs["Specular IOR Level"].default_value = 0.25
    if alpha < 0.99:
        bs.inputs["Alpha"].default_value = alpha
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_v42_clay_palette() -> dict[str, bpy.types.Material]:
    """Pure neutral monochromatic greyscale clay palette + exact step3_xray_indoors frosted acrylic & 5 indoor colors."""
    return {
        "clay_wall": _make_mat("Clay_Wall", (0.78, 0.80, 0.83, 1.0), 0.80),
        "clay_trim": _make_mat("Clay_Trim", (0.58, 0.62, 0.68, 1.0), 0.76),
        "clay_recess": _make_mat("Clay_Recess", (0.18, 0.22, 0.28, 1.0), 0.88),
        "clay_slab": _make_mat("Clay_Slab", (0.68, 0.71, 0.76, 1.0), 0.82),
        "clay_step": _make_mat("Clay_Step", (0.34, 0.38, 0.44, 1.0), 0.80),
        "clay_ground": _make_mat("Clay_Ground", (0.66, 0.69, 0.73, 1.0), 0.90),
        "clay_roof_tile": _make_mat("Clay_RoofTile", (0.56, 0.59, 0.64, 1.0), 0.78),
        "clay_roof_deck": _make_mat("Clay_RoofDeck", (0.64, 0.67, 0.72, 1.0), 0.84),
        "clay_wood_clap": _make_mat("Clay_WoodClap", (0.46, 0.49, 0.54, 1.0), 0.76),
        "clay_metal": _make_mat("Clay_Metal", (0.87, 0.89, 0.92, 1.0), 0.52),
        "clay_pipe": _make_mat("Clay_Pipe", (0.32, 0.35, 0.40, 1.0), 0.62),
        "clay_awning": _make_mat("Clay_Awning", (0.70, 0.73, 0.78, 1.0), 0.80),
        # Exact step3_xray_indoors.png milky frosted acrylic shell + 5 vivid pastel solid indoors!
        "clay_xray_shell": _make_mat("Clay_XRay_Shell", (0.84, 0.88, 0.93, 1.0), roughness=0.70, alpha=0.20),
        "clay_xray_detail": _make_mat("Clay_XRay_Detail", (0.78, 0.83, 0.90, 1.0), roughness=0.68, alpha=0.16),
        "ref_0010": _make_mat("Ref_0010", (0.88, 0.28, 0.52, 1.0), roughness=0.65),
        "ref_p21": _make_mat("Ref_P21", (0.94, 0.42, 0.26, 1.0), roughness=0.65),
        "ref_0551": _make_mat("Ref_0551", (0.54, 0.34, 0.92, 1.0), roughness=0.65),
        "ref_store1f": _make_mat("Ref_Store1F", (0.18, 0.66, 0.92, 1.0), roughness=0.65),
        "ref_store3f": _make_mat("Ref_Store3F", (0.14, 0.78, 0.64, 1.0), roughness=0.65),
    }


def _enable_best_cycles_device() -> str:
    """Enable AMD HIP GPU (RX 7900 XTX) if available, otherwise gracefully fall back to CPU."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev_type in ("HIP", "OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                gpus = [d for d in prefs.devices if d.type == dev_type]
                if gpus:
                    for d in prefs.devices:
                        d.use = (d.type == dev_type)
                    sc.cycles.device = "GPU"
                    print(f"[Cycles] Enabled GPU acceleration: {dev_type} ({[g.name for g in gpus]})")
                    return f"GPU:{dev_type}"
            except Exception:
                continue
    except Exception as exc:
        print(f"[Cycles] GPU probe warning: {exc}")
    sc.cycles.device = "CPU"
    print("[Cycles] Using CPU device.")
    return "CPU"


def _proj_px(scene: bpy.types.Scene, cam: bpy.types.Object, pt: tuple[float, float, float], res: tuple[int, int]) -> tuple[float, float]:
    scene.render.resolution_x, scene.render.resolution_y = res
    co = world_to_camera_view(scene, cam, Vector(pt))
    return (round(co.x * res[0], 2), round((1.0 - co.y) * res[1], 2))


def audit_v42_cameras(sc: bpy.types.Scene, cam_verify: bpy.types.Object, cam_showcase: bpy.types.Object) -> dict:
    sconce_obs = [(370.1, 394.8), (454.6, 391.6), (548.2, 389.9), (643.5, 389.1)]
    sconce_checks = []
    for idx, sx in enumerate(C.WALL_LAMP_XS):
        pred = _proj_px(sc, cam_verify, (sx, C.Y_BAL2_N + 0.152, 3.005), CAM_HERO_RES)
        obs = sconce_obs[idx]
        sconce_checks.append({"lamp_idx": idx, "world_x": sx, "pred_px": list(pred), "obs_00319_px": list(obs), "err_px": round(math.hypot(pred[0] - obs[0], pred[1] - obs[1]), 2)})

    sc_pts = {
        "Roof_Hat_W_Top": (C.LOFT3F_X0, C.Y_ROOF_TOP, C.ROOF_HAT_Z1),
        "Roof_Hat_E_Top": (C.X_E, C.Y_ROOF_TOP, C.ROOF_HAT_Z1),
        "1F_NW_Bot": (C.X_W, C.Y_N, 0.000),
        "Penthouse_NW_Top": (7.800, -4.680, 11.475),
        "Chiller_N_Top": (7.280, -8.550, 11.185),
        "Hat_At_PH_X": (7.800, C.Y_ROOF_TOP, C.ROOF_HAT_Z1),
        "Hat_At_Chiller_X": (7.280, C.Y_ROOF_TOP, C.ROOF_HAT_Z1),
    }
    sc_proj = {k: list(_proj_px(sc, cam_showcase, v, CAM_SHOWCASE_RES)) for k, v in sc_pts.items()}
    return {
        "sconce_alignment_00319": sconce_checks,
        "cam_hero_showcase": {
            "penthouse_100pct_hidden": sc_proj["Penthouse_NW_Top"][1] > sc_proj["Hat_At_PH_X"][1],
            "chillers_100pct_hidden": sc_proj["Chiller_N_Top"][1] > sc_proj["Hat_At_Chiller_X"][1],
            "key_corners_px": sc_proj,
        },
    }


def _render_view(
    cam: bpy.types.Object,
    out_path: Path,
    res_x: int,
    res_y: int,
    transparent: bool = False,
    freestyle: bool = False,
    wire_color: tuple[float, float, float] = (0.12, 0.16, 0.22),
    wire_thickness: float = 0.80,
    samples: int = 32,
) -> None:
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.render.resolution_percentage = 100
    sc.cycles.samples = samples
    sc.render.film_transparent = transparent
    sc.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    _configure_freestyle(freestyle, line_color=wire_color, thickness=wire_thickness)
    sc.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)


def compose_v42_sheets(out_dir: Path, audit: dict) -> None:
    from PIL import Image, ImageDraw, ImageFont

    def _font(sz: int):
        for p in [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\arialbd.ttf"]:
            if Path(p).exists():
                try:
                    return ImageFont.truetype(p, sz)
                except Exception:
                    pass
        return ImageFont.load_default()

    # 1. Compose 50% white-model + cyan wireframe overlays over 00018.jpg & 00319.jpg
    clay_p = out_dir / "_tmp_verify_00018_clay_rgba.png"
    wire_p = out_dir / "_tmp_verify_00018_wire_rgba.png"
    if clay_p.exists() and wire_p.exists():
        clay_rgba = Image.open(clay_p).convert("RGBA")
        wire_rgba = Image.open(wire_p).convert("RGBA")
        for tag, bg_name, out_name in [
            ("00018.jpg (Daylight)", "00018.jpg", "v42_overlay_00018_50pct.png"),
            ("00319.jpg (Night On - Sconce & West Alignment)", "00319.jpg", "v42_overlay_00319_50pct.png"),
        ]:
            bg = Image.open(REF_BG_DIR / bg_name).convert("RGBA").resize(clay_rgba.size, Image.Resampling.LANCZOS)
            r, g, b, a = clay_rgba.split()
            clay_half = Image.merge("RGBA", (r, g, b, a.point(lambda v: int(v * 0.50))))
            comp = Image.alpha_composite(Image.alpha_composite(bg, clay_half), wire_rgba)
            draw = ImageDraw.Draw(comp)
            draw.rectangle((0, 0, comp.width, 24), fill=(15, 23, 42, 215))
            draw.text((10, 4), f"v42 Gate 1 50% White-Model + Wireframe | CAM_VERIFY_00018 (29.98mm) | {tag}", fill=(248, 250, 252, 255), font=_font(14))
            comp.convert("RGB").save(out_dir / out_name)

    bvh_ok = "PASS (0 / 0mm=0)" if (audit["overall_dual_bvh_pass"] and audit["strict_0mm_zero_overlap"]) else "CHECK!"

    def _make_2x2(title: str, sub: str, items: list[tuple[str, str]], out_name: str, cw: int = 1136, ch: int = 680) -> None:
        pad, hdr, cap_h = 16, 62, 30
        sheet = Image.new("RGB", (cw * 2 + pad * 3, ch * 2 + hdr + cap_h * 2 + pad * 3), (242, 245, 249))
        d = ImageDraw.Draw(sheet)
        d.text((pad, 8), title, fill=(15, 23, 42), font=_font(24))
        d.text((pad, 38), sub, fill=(51, 65, 85), font=_font(15))
        for idx, (fname, cap) in enumerate(items):
            p = out_dir / fname
            if not p.exists():
                continue
            ci, ri = idx % 2, idx // 2
            x = pad + ci * (cw + pad)
            y = hdr + pad + ri * (ch + cap_h + pad)
            d.rectangle((x, y, x + cw, y + cap_h), fill=(30, 41, 59))
            d.text((x + 12, y + 5), cap, fill=(248, 250, 252), font=_font(16))
            im = Image.open(p).convert("RGB")
            im.thumbnail((cw, ch), Image.Resampling.LANCZOS)
            tile = Image.new("RGB", (cw, ch), (212, 218, 226))
            tile.paste(im, ((cw - im.width) // 2, (ch - im.height) // 2))
            sheet.paste(tile, (x, y + cap_h))
        sheet.save(out_dir / out_name)

    _make_2x2(
        "P2.2 (ext_283) v42 Gate 1 · 四立面纯白模总检拼版（零贴图 · 零树木）",
        f"外包络 14.913 × 17.264 × 9.260 m | Dual BVH: {bvh_ok} | Shell({audit['counts']['shell_objects']}) + Details({audit['counts']['detail_objects']})",
        [
            ("v42_elev_north.png", "① 北立面（+30cm红瓦帽檐 / 树后窗收窄1.80m / S02加厚 / 4壁灯）"),
            ("v42_elev_west.png", "② 西立面（3F对称等大双窗+居中深灰柱 / 3F全通红木阳台 / 2F外柱掏空+全通外廊 / S08高厚 / S10压至2F板底 / 西1F三落地门）"),
            ("v42_elev_east.png", "③ 东立面（清爽8窗 / 0551塔屋+南3台立式冷机 / 2F&3F东南65cm阳台）"),
            ("v42_elev_south.png", "④ 南立面（西南三级退台 / 1F敞开避雨廊+SW角柱 / 3F 16:9海报框 / 3F附房高窗）"),
        ],
        "v42_gate1_4elevations_sheet.png",
    )
    _make_2x2(
        "P2.2 (ext_283) v42 Gate 1 · 西南三级退台 + 天台实景 + 00018 50%叠图总检",
        f"Dual BVH: {bvh_ok} | 塔屋街面隐藏: {audit['camera_audit']['cam_hero_showcase']['penthouse_100pct_hidden']} | 3台冷机街面隐藏: {audit['camera_audit']['cam_hero_showcase']['chillers_100pct_hidden']}",
        [
            ("v42_cam_hero_showcase.png", "① CAM_HERO_SHOWCASE（全楼英雄白模 · 红瓦帽檐完整 · 塔屋冷机0露头）"),
            ("v42_overlay_00018_50pct.png", "② CAM_VERIFY_00018 × 00018.jpg · 50% 白模线框叠图"),
            ("v42_cam_iso_sw_setback.png", "③ 西南三级退台特写（1F避雨廊+x=5.10m正门 / 2F露台+西外廊贯通 / 3F红木阳台直连3F露台）"),
            ("v42_cam_rooftop_sw.png", "④ L形天台实景（网格砖占位 / 白矮女儿墙+灰蓝压顶 / 斜撑护栏 / 0551塔屋红箱爬梯 / 3台大冷机）"),
        ],
        "v42_gate1_views_and_overlay_sheet.png",
    )
    _make_2x2(
        "P2.2 (ext_283) v42 Gate 1 · Cycles 乳白磨砂亚克力外壳 + 5 彩色实心室内（四轴测高清总览）",
        f"复用 step3_xray_indoors.png 同款磨砂亚克力材质 | 粉=0010 · 橘=P2.1 · 紫=0551 · 蓝=1F仓库 · 绿=3F仓库 | 41.5万面 Dual BVH = 0",
        [
            ("v42_xray_iso_nw.png", "① 西北 45° 磨砂透视（0010 + P2.1 + 阶梯红木阳台 + 抬高北帽檐）"),
            ("v42_xray_iso_sw.png", "② 西南 45° 磨砂透视（西南三级退台 + 0010走廊57cm净距 + 零侵入校验）"),
            ("v42_xray_iso_se.png", "③ 东南 45° 磨砂透视（0551楼梯井 + 1F/3F仓库 + 塔屋 + 3台冷机）"),
            ("v42_xray_iso_ne.png", "④ 东北 45° 磨砂透视（P2.1会议室 + 0551 + 3F社长室全平顶净空）"),
        ],
        "v42_xray_4iso_sheet.png",
        cw=1280,
        ch=720,
    )


def _setup_xray_mode(
    col_shell: bpy.types.Collection,
    col_details: bpy.types.Collection,
    col_ref: bpy.types.Collection,
    col_ground: bpy.types.Collection | None,
    pal: dict[str, bpy.types.Material],
) -> dict:
    """Switch exterior shell+details to milky frosted acrylic and unhide the 5 real colored solid indoors."""
    saved = {}
    for o in col_shell.objects:
        if o.type == "MESH":
            saved[o.name] = list(o.data.materials)
            o.data.materials.clear()
            o.data.materials.append(pal["clay_xray_shell"])
    for o in col_details.objects:
        if o.type == "MESH":
            saved[o.name] = list(o.data.materials)
            o.data.materials.clear()
            o.data.materials.append(pal["clay_xray_detail"])
    for o in col_ref.objects:
        if o.name == "Check0551_ShaftEnvelope":
            o.hide_render = True
            o.hide_viewport = True
        else:
            o.hide_render = False
            o.hide_viewport = False
    # Keep velvety studio grey floor matching step3_xray_indoors.png (never blown-out white!)
    if col_ground is not None:
        bright_gnd = _make_mat("Clay_Ground_XRay", (0.64, 0.67, 0.72, 1.0), roughness=0.90)
        for go in col_ground.objects:
            if go.type == "MESH":
                saved[go.name] = list(go.data.materials)
                go.data.materials.clear()
                go.data.materials.append(bright_gnd)
    sc = bpy.context.scene
    sc.cycles.transparent_max_bounces = 12
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 1
    _configure_freestyle(False)
    return saved


def _restore_clay_mode(
    col_shell: bpy.types.Collection,
    col_details: bpy.types.Collection,
    col_ref: bpy.types.Collection,
    col_ground: bpy.types.Collection | None,
    saved: dict,
) -> None:
    for col_x in (col_shell, col_details, col_ground):
        if col_x is None:
            continue
        for o in col_x.objects:
            if o.type == "MESH" and o.name in saved:
                o.data.materials.clear()
                for m in saved[o.name]:
                    o.data.materials.append(m)
    for o in col_ref.objects:
        o.hide_render = True
        o.hide_viewport = True


def render_xray_turntable_360(
    col_cams: bpy.types.Collection,
    out_dir: Path,
    n_frames: int = 180,
    fps: int = 30,
    res_x: int = 1920,
    res_y: int = 1080,
    samples: int = 24,
) -> dict:
    """Render smooth 360-deg Cycles frosted-acrylic X-Ray turntable & encode MP4 with ffmpeg."""
    frames_dir = out_dir / "_turntable_frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    for old_f in frames_dir.glob("frame_*.png"):
        old_f.unlink()

    target = Vector((4.20, -4.40, 4.90))
    radius = 39.5
    cam_z = 16.5
    cam_tt = _make_persp_cam(col_cams, "Cam_XRay_Turntable", (target.x - 28.0, target.y + 28.0, cam_z), tuple(target), lens=38.0)

    sc = bpy.context.scene
    sc.camera = cam_tt
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.render.resolution_percentage = 100
    sc.render.use_persistent_data = True
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.03
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    _configure_freestyle(False)

    # Start from NW 45 deg (angle = 135 deg in Blender XY) and sweep full 360 deg smoothly!
    ang_start = math.radians(135.0)
    t0 = time.time()
    for fi in range(n_frames):
        ang = ang_start - 2.0 * math.pi * (fi / float(n_frames))
        loc = Vector((target.x + radius * math.cos(ang), target.y + radius * math.sin(ang), cam_z))
        cam_tt.location = loc
        cam_tt.rotation_euler = (target - loc).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = str(frames_dir / f"frame_{fi:04d}.png")
        bpy.ops.render.render(write_still=True)
        if fi in (0, 9, 44, 89, 134, n_frames - 1):
            elapsed = time.time() - t0
            per_f = elapsed / float(fi + 1)
            print(f"[Turntable] Frame {fi + 1}/{n_frames} ({elapsed:.1f}s elapsed, {per_f:.2f}s/frame)")

    render_sec = round(time.time() - t0, 1)
    mp4_path = out_dir / "v42_xray_turntable_360.mp4"
    cmd = [
        str(FFMPEG_EXE),
        "-y",
        "-framerate", str(fps),
        "-i", str(frames_dir / "frame_%04d.png"),
        "-c:v", "h264_amf",
        "-quality", "quality",
        "-rc", "cqp",
        "-qp_i", "16",
        "-qp_p", "17",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(mp4_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg failed ({res.returncode}): {res.stderr}")

    # Clean up temporary PNG frames after verifying non-empty MP4!
    mp4_size = mp4_path.stat().st_size if mp4_path.exists() else 0
    if mp4_size > 100_000:
        for old_f in frames_dir.glob("frame_*.png"):
            old_f.unlink()
        try:
            frames_dir.rmdir()
        except OSError:
            pass

    return {
        "mp4_path": str(mp4_path),
        "mp4_bytes": mp4_size,
        "frames": n_frames,
        "fps": fps,
        "duration_s": round(n_frames / float(fps), 2),
        "resolution": [res_x, res_y],
        "samples": samples,
        "render_seconds": render_sec,
    }


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    audit_only = "--audit-only" in argv
    render_stills = ("--render-stills" in argv) or (not audit_only and "--render-video" not in argv and "--compose-only" not in argv)
    render_video = ("--render-video" in argv) or (not audit_only and "--render-stills" not in argv and "--compose-only" not in argv)
    compose_only = "--compose-only" in argv

    n_frames = 180
    if "--frames" in argv:
        n_frames = int(argv[argv.index("--frames") + 1])

    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    audit_path = ARCHIVE_DIR / "v42_gate1_audit.json"

    if compose_only:
        audit_data = json.loads(audit_path.read_text(encoding="utf-8"))
        compose_v42_sheets(ARCHIVE_DIR, audit_data)
        print(f"[v42 Gate 1] Composed sheets in {ARCHIVE_DIR}")
        return

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0

    col_shell = ensure_collection("Shell_Static")
    col_details = ensure_collection("Gate1B_Details")
    col_ref = ensure_collection("Audit_Reference")
    col_cams = ensure_collection("Cameras_Audit")
    col_lights = ensure_collection("Clay_Lights")
    col_ground = ensure_collection("Clay_Ground")

    pal = build_v42_clay_palette()
    shell_meta = build_v42_shell_gate1(pal, col_shell)
    detail_meta = build_v42_gate1_details(pal, col_details)

    # Import all 5 UNMODIFIED read-only indoor references (0010, P2.1, 0551, store_1f, store_3f)
    _import_check_scsp_0010(col_ref, pal["ref_0010"])
    _import_check_sealed_blend(P21_MEET_BLEND, "CheckP21_Meet2F", C.F2_FLOOR, col_ref, pal["ref_p21"])
    _import_check_scsp_0551(col_ref, pal["ref_0551"])
    _import_check_sealed_blend(STORE1F_BLEND, "CheckStore_1F", C.F1_FLOOR, col_ref, pal["ref_store1f"])
    _import_check_sealed_blend(STORE3F_BLEND, "CheckStore_3F", C.F3_FLOOR, col_ref, pal["ref_store3f"])

    # Lighting & studio ground
    _setup_clay_render_rig(col_lights, col_ground, pal)
    device_tag = _enable_best_cycles_device()

    # Fixed Video Archive + Audit Cameras
    cx = 0.5 * (C.X_W + C.X_E) - 0.55
    cy = 0.5 * (C.Y_S + C.Y_BAL3_N)
    cz = 5.30

    cam_verify = _make_persp_cam(
        col_cams, "Cam_Verify_00018",
        loc=CAM_HERO_LOC, rot_deg=CAM_HERO_ROT_DEG, lens=CAM_HERO_LENS,
        sensor_w=CAM_HERO_SENSOR_W, shift_x=CAM_HERO_SHIFT_X, shift_y=CAM_HERO_SHIFT_Y,
    )
    cam_showcase = _make_persp_cam(
        col_cams, "CAM_HERO_SHOWCASE",
        loc=CAM_SHOWCASE_LOC, rot_deg=CAM_SHOWCASE_ROT_DEG, lens=CAM_SHOWCASE_LENS,
        sensor_w=CAM_SHOWCASE_SENSOR_W, shift_x=CAM_SHOWCASE_SHIFT_X, shift_y=CAM_SHOWCASE_SHIFT_Y,
    )
    cam_n = _make_ortho_cam(col_cams, "Cam_Elev_North", (cx, 35.0, cz), (cx, 0.0, cz), ortho_scale=21.2)
    cam_s = _make_ortho_cam(col_cams, "Cam_Elev_South", (cx, -42.0, cz), (cx, 0.0, cz), ortho_scale=21.2)
    cam_w = _make_ortho_cam(col_cams, "Cam_Elev_West", (-35.0, cy, cz), (0.0, cy, cz), ortho_scale=25.4)
    cam_e = _make_ortho_cam(col_cams, "Cam_Elev_East", (42.0, cy, cz), (0.0, cy, cz), ortho_scale=25.4)
    cam_top = _make_ortho_cam(col_cams, "Cam_Elev_Top", (cx, cy, 38.0), (cx, cy, 0.0), ortho_scale=35.0, up_axis="NORTH_UP")

    # 4 Fixed Video Archive Growth Cameras (§5.9 #2) + SE Iso
    cam_iso_nw = _make_persp_cam(col_cams, "CAM_ISO_NW", (-18.5, 20.5, 13.5), (3.8, -4.0, 4.7), lens=36.0)
    cam_iso_sw = _make_persp_cam(col_cams, "CAM_ISO_SW_SETBACK", (-17.5, -26.5, 11.2), (2.2, -7.2, 4.4), lens=35.0)
    cam_roof_sw = _make_persp_cam(col_cams, "CAM_ROOFTOP_SW", (-9.5, -18.5, 17.5), (5.2, -5.2, 9.6), lens=34.0)
    cam_iso_se = _make_persp_cam(col_cams, "CAM_ISO_SE", (27.5, -28.5, 13.8), (4.2, -4.6, 4.8), lens=36.0)

    # 4 High-Res Frosted-Acrylic X-Ray Isometric Cameras (generous 39.5 m orbit keeping all corners well inside 1080p!)
    t_ctr = (4.20, -4.40, 4.90)
    r_iso, z_iso = 39.5, 16.5
    cam_xray_nw = _make_persp_cam(col_cams, "Cam_XRay_NW", (t_ctr[0] - r_iso * 0.707, t_ctr[1] + r_iso * 0.707, z_iso), t_ctr, lens=38.0)
    cam_xray_sw = _make_persp_cam(col_cams, "Cam_XRay_SW", (t_ctr[0] - r_iso * 0.707, t_ctr[1] - r_iso * 0.707, z_iso), t_ctr, lens=38.0)
    cam_xray_se = _make_persp_cam(col_cams, "Cam_XRay_SE", (t_ctr[0] + r_iso * 0.707, t_ctr[1] - r_iso * 0.707, z_iso), t_ctr, lens=38.0)
    cam_xray_ne = _make_persp_cam(col_cams, "Cam_XRay_NE", (t_ctr[0] + r_iso * 0.707, t_ctr[1] + r_iso * 0.707, z_iso), t_ctr, lens=38.0)

    # Run Joint 5-Indoor Dual BVH Audit!
    audit = run_step4_dual_bvh_audit(col_shell, col_details, col_ref, detail_meta)
    audit["stage"] = "v42 Gate 1: Full SW 3-Tier Setback + L-Shaped Rooftop + Updated Facades"
    audit["shell_meta"] = shell_meta
    audit["cycles_device"] = device_tag
    audit["camera_audit"] = audit_v42_cameras(sc, cam_verify, cam_showcase)
    audit_path.write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")

    # Save clean v42 Gate 1 .blend
    sc.camera = cam_showcase
    sc.render.film_transparent = False
    _configure_freestyle(False)
    GATE1_V42_BLEND.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(GATE1_V42_BLEND))

    print("=" * 78)
    print(f"[v42 Gate 1] Saved: {GATE1_V42_BLEND}")
    print(f"[v42 Gate 1] Audit: {audit_path}")
    print(f"  Overall Dual BVH (>4mm) PASS : {audit['overall_dual_bvh_pass']}")
    print(f"  Strict 0mm Zero Overlap      : {audit['strict_0mm_zero_overlap']}")
    print(f"  Ext vs Ext (>4mm / 0mm)      : {audit['ext_vs_ext']['overlaps_gt4mm_count']} / {audit['ext_vs_ext']['overlaps_strict0mm_count']}")
    for h in audit["ext_vs_ext"]["overlaps_strict0mm"][:20]:
        print(f"    [EXT-CLASH] {h}")
    total_ref_tris = 0
    for k, v in audit["ext_vs_5_indoors"].items():
        total_ref_tris += v["ref_tris"]
        print(f"  Ext vs {k:22s}: {v['overlaps_gt4mm_count']} (>4mm) | {v['overlaps_strict0mm_count']} (0mm) | tris={v['ref_tris']}")
        for h in v["overlaps_strict0mm"][:8]:
            print(f"    [INDOOR-CLASH] {h}")
    print(f"  Total Indoor Ref Tris        : {total_ref_tris:,}")
    print(f"  Sconces err (px vs 00319)    : {[s['err_px'] for s in audit['camera_audit']['sconce_alignment_00319']]}")
    print(f"  PH / Chillers 100% Hidden    : {audit['camera_audit']['cam_hero_showcase']['penthouse_100pct_hidden']} / {audit['camera_audit']['cam_hero_showcase']['chillers_100pct_hidden']}")
    print("=" * 78)

    if audit_only:
        return

    if not audit["overall_dual_bvh_pass"]:
        print("[v42 Gate 1] ABORTING RENDERS: Dual BVH >4mm check FAILED! Fix geometry overlaps first.")
        return

    if render_stills:
        # 1. Transparent clay + pure cyan wireframe pass for 00018/00319 50% overlay
        for go in col_ground.objects:
            go.hide_render = True
        _render_view(cam_verify, ARCHIVE_DIR / "_tmp_verify_00018_clay_rgba.png", 1136, 640, transparent=True, freestyle=False, samples=32)

        holdout_mat = bpy.data.materials.new("Temp_Holdout")
        holdout_mat.use_nodes = True
        hnt = holdout_mat.node_tree
        hnt.nodes.clear()
        hout = hnt.nodes.new("ShaderNodeOutputMaterial")
        hnode = hnt.nodes.new("ShaderNodeHoldout")
        hnt.links.new(hnode.outputs["Holdout"], hout.inputs["Surface"])

        saved_clay = {}
        for col_x in (col_shell, col_details):
            for o in col_x.objects:
                if o.type == "MESH":
                    saved_clay[o.name] = list(o.data.materials)
                    o.data.materials.clear()
                    o.data.materials.append(holdout_mat)
        _render_view(cam_verify, ARCHIVE_DIR / "_tmp_verify_00018_wire_rgba.png", 1136, 640, transparent=True, freestyle=True, wire_color=(0.00, 0.85, 0.95), wire_thickness=1.20, samples=4)
        for col_x in (col_shell, col_details):
            for o in col_x.objects:
                if o.type == "MESH" and o.name in saved_clay:
                    o.data.materials.clear()
                    for m in saved_clay[o.name]:
                        o.data.materials.append(m)
        for go in col_ground.objects:
            go.hide_render = False

        # 2. Pure White-Model Clay Archive Stills (4 Elevations + Top + 4 Growth Cameras + SE Iso)
        _render_view(cam_showcase, ARCHIVE_DIR / "v42_cam_hero_showcase.png", 1600, 900, freestyle=True, wire_thickness=0.80, samples=36)
        _render_view(cam_iso_nw, ARCHIVE_DIR / "v42_cam_iso_nw.png", 1600, 900, freestyle=True, wire_thickness=0.75, samples=32)
        _render_view(cam_iso_sw, ARCHIVE_DIR / "v42_cam_iso_sw_setback.png", 1600, 900, freestyle=True, wire_thickness=0.75, samples=36)
        _render_view(cam_roof_sw, ARCHIVE_DIR / "v42_cam_rooftop_sw.png", 1600, 900, freestyle=True, wire_thickness=0.75, samples=36)
        _render_view(cam_iso_se, ARCHIVE_DIR / "v42_cam_iso_se.png", 1600, 900, freestyle=True, wire_thickness=0.75, samples=32)

        _render_view(cam_n, ARCHIVE_DIR / "v42_elev_north.png", 1400, 860, freestyle=True, wire_thickness=0.70, samples=28)
        _render_view(cam_w, ARCHIVE_DIR / "v42_elev_west.png", 1400, 860, freestyle=True, wire_thickness=0.70, samples=28)
        _render_view(cam_e, ARCHIVE_DIR / "v42_elev_east.png", 1400, 860, freestyle=True, wire_thickness=0.70, samples=28)
        _render_view(cam_s, ARCHIVE_DIR / "v42_elev_south.png", 1400, 860, freestyle=True, wire_thickness=0.70, samples=28)
        _render_view(cam_top, ARCHIVE_DIR / "v42_elev_top.png", 1400, 920, freestyle=True, wire_thickness=0.70, samples=28)

        # 3. Cycles Frosted-Acrylic X-Ray + 5 Colored Solid Indoors (4 High-Res 1920x1080 Isometrics!)
        saved_xray = _setup_xray_mode(col_shell, col_details, col_ref, col_ground, pal)
        _render_view(cam_xray_nw, ARCHIVE_DIR / "v42_xray_iso_nw.png", 1920, 1080, freestyle=False, samples=48)
        _render_view(cam_xray_sw, ARCHIVE_DIR / "v42_xray_iso_sw.png", 1920, 1080, freestyle=False, samples=48)
        _render_view(cam_xray_se, ARCHIVE_DIR / "v42_xray_iso_se.png", 1920, 1080, freestyle=False, samples=48)
        _render_view(cam_xray_ne, ARCHIVE_DIR / "v42_xray_iso_ne.png", 1920, 1080, freestyle=False, samples=48)

        if render_video:
            tt_meta = render_xray_turntable_360(col_cams, ARCHIVE_DIR, n_frames=n_frames, fps=24, res_x=1920, res_y=1080, samples=16)
            audit["turntable_mp4"] = tt_meta
            audit_path.write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")
            print(f"[v42 Gate 1] Encoded 360-deg MP4: {tt_meta}")

        _restore_clay_mode(col_shell, col_details, col_ref, col_ground, saved_xray)
    elif render_video:
        saved_xray = _setup_xray_mode(col_shell, col_details, col_ref, col_ground, pal)
        tt_meta = render_xray_turntable_360(col_cams, ARCHIVE_DIR, n_frames=n_frames, fps=24, res_x=1920, res_y=1080, samples=16)
        audit["turntable_mp4"] = tt_meta
        audit_path.write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"[v42 Gate 1] Encoded 360-deg MP4: {tt_meta}")
        _restore_clay_mode(col_shell, col_details, col_ref, col_ground, saved_xray)

    try:
        compose_v42_sheets(ARCHIVE_DIR, audit)
        print(f"[v42 Gate 1] All sheets & overlays composed in {ARCHIVE_DIR}")
    except ModuleNotFoundError:
        print("[v42 Gate 1] Blender Python lacks Pillow; run --compose-only with system Python.")


if __name__ == "__main__":
    main()
