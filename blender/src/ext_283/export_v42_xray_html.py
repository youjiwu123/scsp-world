"""Export real Blender `gate1_v42_ext_283.blend` (Shell + Details + 5 Real Indoors) into a
100% offline, single-file interactive WebGL Frosted-Acrylic 3D HTML viewer with:
  - Clean bmesh horizontal floor slicing (1F / 2F / 3F / RF) for tear-free vertical explode
  - Synchronized v42 2D vector SVG floorplan with live camera frustum & click-to-focus
  - 4-TOD atmosphere (day / dusk / night_on / night_off) + 24s Auto-Tour for OBS recording
  - Collapsible "更多玩法" drawer: 3 synced Producer routes, X/Y/Z 3-axis clipping,
    6 projected architectural hotspots, and 1.65m eye-level viewpoints
  - 3-state H-key clean recording (Full -> Mini-Floorplan PiP -> Pure 3D)

Runs inside Blender 4.5 (READ-ONLY on the .blend file):
  blender --background D:/283_World/blender/scenes/gate1_v42_ext_283.blend \
          --python D:/283_World/blender/src/ext_283/export_v42_xray_html.py

Outputs:
  - D:/283_World/blender/renders/v42_video_archive/01_gate1_v42/v42_xray_interactive.html
"""

from __future__ import annotations

import base64
import json
import struct
import sys
import zlib
from pathlib import Path

import bmesh
import bpy

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)
from render_v42_stylized_floorplans import FLOORPLAN_ENGINE_JS

ARCHIVE_DIR = Path(r"D:\283_World\blender\renders\v42_video_archive\01_gate1_v42")
OUT_HTML = ARCHIVE_DIR / "v42_xray_interactive.html"

# Exact v42 horizontal slicing planes:
#   Z = 3.195 m -> splits 1F / 2F cleanly below 2F slab (3.20)
#   Z = 6.010 m -> splits 2F / 3F cleanly between 2F ceiling (6.00) and 3F slab (6.20)
#   Z = 9.240 m -> splits 3F / RF cleanly just below roof deck (9.26)
FLOOR_Z_PLANES = (3.195, 6.010, 9.240)


def _pack_faces(faces: list[bmesh.types.BMFace]) -> tuple[bytes, int]:
    """Pack triangulated BMFace list into [pos_int16*3 (1mm), norm_int8*3] per vertex."""
    buf = bytearray()
    tri_count = 0
    for f in faces:
        if len(f.verts) != 3:
            continue
        n = f.normal
        nx = max(-127, min(127, int(round(n.x * 127.0))))
        ny = max(-127, min(127, int(round(n.y * 127.0))))
        nz = max(-127, min(127, int(round(n.z * 127.0))))
        for v in f.verts:
            px = max(-32767, min(32767, int(round(v.co.x * 1000.0))))
            py = max(-32767, min(32767, int(round(v.co.y * 1000.0))))
            pz = max(-32767, min(32767, int(round(v.co.z * 1000.0))))
            buf += struct.pack("<hhhbbb", px, py, pz, nx, ny, nz)
        tri_count += 1
    return bytes(buf), tri_count


def _build_group_bmesh(
    objs: list[bpy.types.Object],
    decimate_target_tris: int | None = None,
) -> bmesh.types.BMesh:
    """Merge objects into a triangulated world-space BMesh and optionally decimate BEFORE slicing."""
    deps = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    for o in objs:
        if o.type != "MESH":
            continue
        tmp = bmesh.new()
        tmp.from_mesh(o.data)
        tmp.transform(o.matrix_world)
        bmesh.ops.triangulate(tmp, faces=tmp.faces[:])
        tmp.verts.index_update()
        vmap = [bm.verts.new(v.co) for v in tmp.verts]
        for f in tmp.faces:
            try:
                bm.faces.new([vmap[v.index] for v in f.verts])
            except ValueError:
                pass
        tmp.free()

    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    raw_tris = len(bm.faces)

    if decimate_target_tris is not None and raw_tris > decimate_target_tris:
        ratio = max(0.04, min(0.95, float(decimate_target_tris) / float(raw_tris)))
        tmp_mesh = bpy.data.meshes.new("_tmp_dec")
        bm.to_mesh(tmp_mesh)
        bm.free()
        tmp_obj = bpy.data.objects.new("_tmp_dec_obj", tmp_mesh)
        bpy.context.scene.collection.objects.link(tmp_obj)
        mod = tmp_obj.modifiers.new("Dec", type="DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = ratio
        mod.use_collapse_triangulate = True
        bpy.context.view_layer.update()
        eval_obj = tmp_obj.evaluated_get(deps)
        eval_mesh = eval_obj.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(eval_mesh)
        eval_obj.to_mesh_clear()
        bpy.data.objects.remove(tmp_obj, do_unlink=True)
        bpy.data.meshes.remove(tmp_mesh)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])

    return bm


def _extract_group_slices(
    objs: list[bpy.types.Object],
    decimate_target_tris: int | None = None,
    fixed_floor: int | None = None,
    z_planes: tuple[float, float, float] = FLOOR_Z_PLANES,
) -> list[tuple[int, bytes, int]]:
    """Extract mesh as either a single fixed-floor slice or cleanly bisected 1F/2F/3F/RF slices."""
    bm = _build_group_bmesh(objs, decimate_target_tris=decimate_target_tris)

    if fixed_floor is not None:
        bm.normal_update()
        raw, tris = _pack_faces(list(bm.faces))
        bm.free()
        return [(fixed_floor, raw, tris)] if tris > 0 else []

    # Clean horizontal bisection at each floor boundary so vertical walls never tear on explode!
    for z_cut in z_planes:
        geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
        if not geom:
            break
        bmesh.ops.bisect_plane(
            bm,
            geom=geom,
            dist=1e-4,
            plane_co=(0.0, 0.0, z_cut),
            plane_no=(0.0, 0.0, 1.0),
            use_snap_center=False,
            clear_inner=False,
            clear_outer=False,
        )
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.normal_update()

    buckets: dict[int, list[bmesh.types.BMFace]] = {0: [], 1: [], 2: [], 3: []}
    z0, z1, z2 = z_planes
    for f in bm.faces:
        if len(f.verts) != 3:
            continue
        cz = (f.verts[0].co.z + f.verts[1].co.z + f.verts[2].co.z) / 3.0
        if cz < z0:
            fl = 0
        elif cz < z1:
            fl = 1
        elif cz < z2:
            fl = 2
        else:
            fl = 3
        buckets[fl].append(f)

    out: list[tuple[int, bytes, int]] = []
    for fl in (0, 1, 2, 3):
        if buckets[fl]:
            raw, tris = _pack_faces(buckets[fl])
            if tris > 0:
                out.append((fl, raw, tris))
    bm.free()
    return out


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>283 事务所大楼 v42 · 真实 Blender 网格透明磨砂盒子（分层展开 + 同步平面图）</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { width: 100%; height: 100%; overflow: hidden; font-family: -apple-system, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif; background: #cfd6df; color: #1e293b; user-select: none; }
  #gl { display: block; width: 100%; height: 100%; cursor: grab; }
  #gl.dragging { cursor: grabbing; }

  /* Top Control Bar */
  .bar { position: fixed; top: 10px; left: 10px; right: 10px; display: flex; flex-wrap: wrap; align-items: center; gap: 6px; padding: 7px 11px; background: rgba(255,255,255,0.92); backdrop-filter: blur(12px); border: 1px solid rgba(15,23,42,0.12); border-radius: 11px; box-shadow: 0 4px 18px rgba(15,23,42,0.09); font-size: 12px; z-index: 20; transition: opacity 0.22s; }
  .grp { display: flex; align-items: center; gap: 4px; padding-right: 8px; border-right: 1px solid rgba(15,23,42,0.11); }
  .grp:last-child { border-right: none; padding-right: 0; }
  .lbl { color: #64748b; font-weight: 600; font-size: 11.5px; margin-right: 1px; }
  button.btn { border: 1px solid #cbd5e1; background: #fff; color: #334155; padding: 4px 8px; border-radius: 6px; cursor: pointer; font-size: 11.5px; transition: all 0.12s; white-space: nowrap; }
  button.btn:hover { border-color: #2563eb; color: #1d4ed8; }
  button.btn.on { background: #2563eb; color: #fff; border-color: #2563eb; font-weight: 600; }
  button.btn.frost-on { background: #7c3aed; color: #fff; border-color: #7c3aed; font-weight: 600; }
  button.btn.teal-on { background: #0f766e; color: #fff; border-color: #0f766e; font-weight: 600; }
  button.btn.amber-on { background: #d97706; color: #fff; border-color: #d97706; font-weight: 600; }
  input[type=range] { accent-color: #7c3aed; cursor: pointer; vertical-align: middle; }
  .sl-mini { width: 72px; }
  .val-tag { font-family: ui-monospace, Consolas, monospace; font-size: 11px; color: #475569; min-width: 32px; text-align: right; }

  /* Collapsible More Features Drawer */
  .drawer { position: fixed; top: 58px; left: 10px; width: 326px; max-height: calc(100vh - 80px); overflow-y: auto; padding: 12px 14px; background: rgba(255,255,255,0.95); backdrop-filter: blur(12px); border: 1px solid rgba(15,23,42,0.13); border-radius: 11px; box-shadow: 0 10px 28px rgba(15,23,42,0.14); font-size: 12px; z-index: 25; display: none; }
  .drawer.open { display: block; }
  .sec { padding-bottom: 9px; margin-bottom: 9px; border-bottom: 1px solid rgba(15,23,42,0.09); }
  .sec:last-child { border-bottom: none; margin-bottom: 0; padding-bottom: 0; }
  .sec-hd { font-weight: 700; color: #0f172a; font-size: 12px; margin-bottom: 6px; display: flex; justify-content: space-between; align-items: center; }
  .btn-grid { display: flex; flex-wrap: wrap; gap: 4px; }
  .clip-row { display: grid; grid-template-columns: 54px 1fr 44px; align-items: center; gap: 6px; margin: 4px 0; font-size: 11.5px; }
  .chk { display: flex; align-items: center; gap: 5px; cursor: pointer; padding: 2px 4px; border-radius: 5px; font-size: 11.2px; }
  .chk:hover { background: rgba(37,99,235,0.08); }
  .chk input { accent-color: #7c3aed; cursor: pointer; }
  .sw { display: inline-block; width: 10px; height: 10px; border-radius: 2.5px; border: 1px solid rgba(15,23,42,0.22); flex-shrink: 0; }

  /* Right Synchronized 2D Floorplan + Layer Dock (with 3 architectural themes) */
  .plan-dock { position: fixed; top: 58px; right: 10px; bottom: 10px; width: 326px; display: flex; flex-direction: column; background: rgba(250,246,238,0.96); backdrop-filter: blur(12px); border: 1px solid rgba(120,103,88,0.22); border-radius: 11px; box-shadow: 0 8px 24px rgba(15,23,42,0.12); z-index: 18; overflow: hidden; transition: opacity 0.22s, transform 0.22s, background 0.2s; }
  .plan-dock.hidden { opacity: 0; pointer-events: none; transform: translateX(24px); }
  .plan-dock.dock-blueprint { background: rgba(11,25,44,0.95); border-color: rgba(56,189,248,0.30); color: #e0f2fe; }
  .plan-dock.dock-editorial { background: rgba(255,255,255,0.96); border-color: rgba(24,24,27,0.16); color: #18181b; }
  .plan-hd { padding: 7px 10px 5px; border-bottom: 1px solid rgba(128,128,128,0.16); display: flex; justify-content: space-between; align-items: center; gap: 6px; }
  .plan-hd b { font-size: 11.8px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .plan-mode-tag { font-size: 10.5px; padding: 2px 7px; border-radius: 99px; background: rgba(128,128,128,0.14); font-weight: 600; flex-shrink: 0; }
  .plan-tabs { display: flex; gap: 3px; padding: 5px 10px 4px; background: rgba(128,128,128,0.06); border-bottom: 1px solid rgba(128,128,128,0.12); }
  .plan-tabs button { flex: 1; padding: 3px 0; font-size: 11.5px; }
  .plan-dock.dock-blueprint button.btn { background: rgba(30,58,95,0.65); border-color: rgba(56,189,248,0.32); color: #bae6fd; }
  .plan-dock.dock-blueprint button.btn.on { background: #0284c7; border-color: #38bdf8; color: #fff; }
  .plan-svg-wrap { flex: 1; min-height: 200px; padding: 5px 7px; display: flex; align-items: center; justify-content: center; position: relative; }
  .plan-svg-wrap svg { width: 100%; height: 100%; max-height: 100%; display: block; }
  .plan-room { cursor: pointer; transition: opacity 0.14s, stroke-width 0.14s; }
  .plan-room:hover { opacity: 0.90; }
  .plan-room.active polygon { stroke: #1d4ed8 !important; stroke-width: 0.32 !important; filter: drop-shadow(0 0 2px rgba(37,99,235,0.5)); }
  .plan-foot { padding: 6px 10px; border-top: 1px solid rgba(128,128,128,0.15); background: rgba(128,128,128,0.05); font-size: 11px; opacity: 0.88; line-height: 1.45; }
  .layer-box { padding: 6px 10px 8px; border-top: 1px solid rgba(128,128,128,0.15); background: rgba(128,128,128,0.04); max-height: 170px; overflow-y: auto; }
  .layer-hd { font-size: 11px; font-weight: 700; margin-bottom: 3px; display: flex; justify-content: space-between; }

  /* Bottom-left Info & Hotspot Card */
  .info-box { position: fixed; left: 10px; bottom: 10px; max-width: 390px; padding: 9px 12px; background: rgba(255,255,255,0.92); backdrop-filter: blur(10px); border: 1px solid rgba(15,23,42,0.12); border-radius: 10px; box-shadow: 0 4px 16px rgba(15,23,42,0.08); font-size: 11.5px; color: #334155; line-height: 1.5; z-index: 15; transition: opacity 0.22s; }
  .info-box b { color: #0f172a; }
  .tour-banner { position: fixed; bottom: 12px; left: 50%; transform: translateX(-50%); background: rgba(15,23,42,0.84); color: #fff; padding: 6px 16px; border-radius: 20px; font-size: 12px; font-weight: 600; z-index: 30; display: none; pointer-events: none; backdrop-filter: blur(6px); }

  /* 3D Projected Hotspot Pins */
  #pins { position: fixed; inset: 0; pointer-events: none; z-index: 12; overflow: hidden; }
  .pin { position: absolute; width: 22px; height: 22px; margin: -11px 0 0 -11px; border-radius: 50%; background: rgba(124,58,237,0.92); color: #fff; border: 2px solid #fff; font-size: 11px; font-weight: 700; display: flex; align-items: center; justify-content: center; cursor: pointer; pointer-events: auto; box-shadow: 0 2px 8px rgba(15,23,42,0.35); transition: transform 0.14s, background 0.14s; }
  .pin:hover, .pin.active { transform: scale(1.22); background: #dc2626; z-index: 14; }
  .pin-card { position: fixed; left: 10px; bottom: 92px; width: 330px; padding: 10px 12px; background: rgba(15,23,42,0.92); color: #f1f5f9; border-radius: 10px; font-size: 12px; line-height: 1.55; z-index: 22; display: none; box-shadow: 0 8px 24px rgba(15,23,42,0.28); }
  .pin-card .pc-hd { display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px; font-weight: 700; color: #c4b5fd; }
  .pin-card .pc-x { cursor: pointer; color: #94a3b8; font-size: 14px; padding: 0 4px; }
  .pin-card .pc-x:hover { color: #fff; }

  /* Clean Recording Modes (H key cycles: normal -> clean-pip -> clean-pure) */
  body.clean-pip .bar, body.clean-pip .drawer, body.clean-pip .info-box, body.clean-pip #pins, body.clean-pip .pin-card, body.clean-pip .poster-modal { opacity: 0 !important; pointer-events: none !important; }
  body.clean-pip .plan-dock { top: auto; bottom: 12px; right: 12px; width: 248px; height: 295px; opacity: 0.90; }
  body.clean-pip .plan-dock .plan-foot, body.clean-pip .plan-dock .plan-tabs, body.clean-pip .plan-dock .layer-box, body.clean-pip .plan-dock .plan-mode-tag, body.clean-pip .detail-fine { display: none; }
  body.clean-pure .bar, body.clean-pure .drawer, body.clean-pure .info-box, body.clean-pure .plan-dock, body.clean-pure #pins, body.clean-pure .pin-card, body.clean-pure .poster-modal { opacity: 0 !important; pointer-events: none !important; }

  /* Floating Restore Bar (visible ONLY in clean modes, unobtrusive until hovered) */
  .restore-bar { position: fixed; top: 12px; left: 12px; display: none; align-items: center; gap: 6px; padding: 5px 9px; background: rgba(15,23,42,0.72); color: #f8fafc; border-radius: 99px; font-size: 11.5px; z-index: 50; backdrop-filter: blur(6px); opacity: 0.36; transition: opacity 0.18s; }
  .restore-bar:hover { opacity: 1.0; }
  body.clean-pip .restore-bar, body.clean-pure .restore-bar { display: flex; }
  .restore-bar button { border: 1px solid rgba(255,255,255,0.28); background: rgba(255,255,255,0.14); color: #fff; padding: 3px 9px; border-radius: 99px; cursor: pointer; font-size: 11.5px; }
  .restore-bar button:hover { background: #7c3aed; border-color: #a78bfa; }
  body.clean-pure #btnToPure { display: none; }

  /* Fullscreen 4-in-1 Architectural Poster Modal */
  .poster-modal { position: fixed; inset: 0; background: rgba(15,23,42,0.68); backdrop-filter: blur(8px); z-index: 60; display: none; align-items: center; justify-content: center; padding: 20px; }
  .poster-modal.open { display: flex; }
  .pm-box { width: min(1480px, 96vw); max-height: 92vh; border-radius: 14px; overflow: hidden; display: flex; flex-direction: column; box-shadow: 0 20px 60px rgba(0,0,0,0.42); border: 1px solid rgba(128,128,128,0.28); background: #fff; color: #18181b; }
  .pm-box.dock-anime { background: #f2eadb; color: #2b231e; }
  .pm-box.dock-blueprint { background: #071220; color: #f0f9ff; border-color: rgba(56,189,248,0.35); }
  .pm-hd { padding: 12px 18px; display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid rgba(128,128,128,0.2); gap: 10px; flex-wrap: wrap; }
  .pm-hd b { font-size: 16px; }
  .pm-hd .pm-ctrl { display: flex; align-items: center; gap: 6px; }
  .pm-box.dock-blueprint button.btn { background: rgba(30,58,95,0.65); border-color: rgba(56,189,248,0.35); color: #bae6fd; }
  .pm-box.dock-blueprint button.btn.on { background: #0284c7; border-color: #38bdf8; color: #fff; }
  .pm-grid { flex: 1; padding: 14px 16px 16px; display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; overflow: auto; }
  .pm-card { border-radius: 10px; border: 1px solid rgba(128,128,128,0.22); overflow: hidden; display: flex; flex-direction: column; cursor: pointer; transition: transform 0.14s, border-color 0.14s; background: rgba(255,255,255,0.65); }
  .pm-box.dock-anime .pm-card { background: #faf6ee; }
  .pm-box.dock-blueprint .pm-card { background: #0b192c; border-color: rgba(56,189,248,0.28); }
  .pm-card:hover { transform: translateY(-2px); border-color: #2563eb; }
  .pm-card-hd { padding: 7px 10px; font-size: 12.5px; font-weight: 700; display: flex; justify-content: space-between; border-bottom: 1px solid rgba(128,128,128,0.14); }
  .pm-card-svg { flex: 1; padding: 6px; }
  .pm-card-svg svg { width: 100%; height: auto; display: block; }

  #loading { position: fixed; inset: 0; display: flex; align-items: center; justify-content: center; background: #dfe5ec; color: #334155; font-size: 15px; font-weight: 600; z-index: 99; }
</style>
</head>
<body>
<div id="loading">正在解压真实 Blender v42 分层网格（__TOTAL_TRIS__ 三角面）...</div>
<canvas id="gl"></canvas>
<div id="pins"></div>
<div id="pinCard" class="pin-card"><div class="pc-hd"><span id="pcTitle"></span><span class="pc-x" id="pcClose">×</span></div><div id="pcBody"></div></div>
<div id="tourBanner" class="tour-banner"></div>
<div class="restore-bar" id="restoreBar">
  <button id="btnToPure">切全净</button>
  <button id="btnRestoreUI">恢复界面 (H)</button>
</div>

<div class="bar">
  <div class="grp">
    <span class="lbl">外壳</span>
    <button class="btn frost-on" data-mode="frost">磨砂盒</button>
    <button class="btn" data-mode="clay">纯白模</button>
    <button class="btn" data-mode="rooms">仅5室内</button>
    <input type="range" class="sl-mini" id="rngAlpha" min="6" max="55" value="22" title="磨砂壳透明度">
    <span class="val-tag" id="lblAlpha">22%</span>
  </div>
  <div class="grp">
    <span class="lbl">分层展开</span>
    <button class="btn" id="btnExplode">展开</button>
    <input type="range" class="sl-mini" id="rngExplode" min="0" max="50" value="0">
    <span class="val-tag" id="lblExplode">0.0m</span>
  </div>
  <div class="grp">
    <button class="btn on" data-floor="all">全</button>
    <button class="btn" data-floor="0">1F</button>
    <button class="btn" data-floor="1">2F</button>
    <button class="btn" data-floor="2">3F</button>
    <button class="btn" data-floor="3">天台</button>
  </div>
  <div class="grp">
    <span class="lbl">氛围</span>
    <button class="btn on" data-tod="day">昼</button>
    <button class="btn" data-tod="dusk">昏</button>
    <button class="btn" data-tod="night_on">夜亮</button>
    <button class="btn" data-tod="night_off">夜灭</button>
  </div>
  <div class="grp">
    <button class="btn on" id="btnPlan">同步平面图</button>
    <button class="btn" id="btnTour">一键演示</button>
    <button class="btn" id="btnSpin">旋转:关</button>
    <button class="btn" id="btnClean">纯净(H)</button>
    <button class="btn" id="btnMore">更多玩法 ▾</button>
  </div>
</div>

<!-- Collapsible More Features Drawer -->
<div class="drawer" id="moreDrawer">
  <div class="sec">
    <div class="sec-hd"><span>视角 & 人眼 1.65m 打卡机位</span></div>
    <div class="btn-grid">
      <button class="btn on" data-view="nw">西北45°</button>
      <button class="btn" data-view="sw">西南退台</button>
      <button class="btn" data-view="se">东南45°</button>
      <button class="btn" data-view="ne">东北45°</button>
      <button class="btn" data-view="hero">街面英雄</button>
      <button class="btn" data-view="roof">天台实景</button>
      <button class="btn" data-view="top">顶视</button>
    </div>
    <div class="btn-grid" style="margin-top:5px;">
      <button class="btn" data-view="eye_street">人眼:街口00018</button>
      <button class="btn" data-view="eye_2f">人眼:2F西南露台</button>
      <button class="btn" data-view="eye_3f">人眼:3F红木阳台</button>
      <button class="btn" data-view="eye_roof">人眼:天台实拍角</button>
    </div>
  </div>

  <div class="sec">
    <div class="sec-hd"><span>制作人一日动线（3D + 2D 同步光点）</span></div>
    <div class="btn-grid">
      <button class="btn on" data-route="off">关闭</button>
      <button class="btn" data-route="commute">① 进社上班 1F→2F</button>
      <button class="btn" data-route="meeting">② 2F 去会议室</button>
      <button class="btn" data-route="dance_roof">③ 练舞→阳台→天台</button>
    </div>
  </div>

  <div class="sec">
    <div class="sec-hd"><span>三轴实时建筑剖切</span><button class="btn" id="btnClipReset" style="padding:2px 7px;font-size:11px;">重置</button></div>
    <div class="clip-row"><span>X 东西</span><input type="range" id="clipX" min="0" max="100" value="100"><span class="val-tag" id="vClipX">100%</span></div>
    <div class="clip-row"><span>Y 南北</span><input type="range" id="clipY" min="0" max="100" value="100"><span class="val-tag" id="vClipY">100%</span></div>
    <div class="clip-row"><span>Z 高程</span><input type="range" id="clipZ" min="0" max="100" value="100"><span class="val-tag" id="vClipZ">100%</span></div>
  </div>

  <div class="sec">
    <div class="sec-hd"><span>考据标注</span></div>
    <label class="chk"><input type="checkbox" id="optPins">显示 6 个建筑考据气泡点（点击飞镜详解）</label>
  </div>
</div>

<!-- Right Synchronized 2D Floorplan + Real Mesh Layers Dock -->
<div class="plan-dock dock-editorial" id="planDock">
  <div class="plan-hd">
    <b id="planTitle">平面图 · 2F 283 主办公层</b>
    <span class="plan-mode-tag" id="planModeTag">昼 · 期刊</span>
  </div>
  <div class="plan-tabs">
    <button class="btn" data-ptab="0">1F</button>
    <button class="btn on" data-ptab="1">2F</button>
    <button class="btn" data-ptab="2">3F</button>
    <button class="btn" data-ptab="3">天台</button>
    <button class="btn" id="btnPoster" style="flex:1.45;font-weight:600;">四层总览</button>
  </div>
  <div class="plan-svg-wrap" id="planSvgWrap"></div>
  <div class="plan-foot" id="planFoot">
    <b>实时同步</b>：蓝色视锥随 3D 镜头转动；点击平面图房间高亮并飞镜观察。
  </div>
  <div class="layer-box" id="layerBox">
    <div class="layer-hd"><span>真实 Blender 网格图层</span><span style="color:#64748b;font-weight:400;">__TOTAL_TRIS__ 面</span></div>
  </div>
</div>

<div class="info-box" id="infoBox">
  <b>283 事务所大楼 v42 · Blender 真实网格透明盒子</b>（离线单文件 · 零依赖）<br>
  外包络 <b>14.913 × 17.264 × 9.260 m</b> · 5 室内 Dual BVH = <b>0</b> · 已按楼层无撕裂切分<br>
  <span style="color:#64748b;font-size:11px;">左键旋转 · 右键/Shift平移 · 滚轮缩放 · 空格启停 · <b>H 键切纯净录屏（画中画/全净）</b></span>
</div>

<!-- Fullscreen 4-in-1 Architectural Poster Modal -->
<div class="poster-modal" id="posterModal">
  <div class="pm-box dock-editorial" id="pmBox">
    <div class="pm-hd">
      <div><b>283 事务所大楼 v42 · 全四层建筑平面图总览</b> <span style="font-size:12px;opacity:0.7;margin-left:8px;">随 昼/昏/夜 光线自动配色 · 点击任意楼层跳转 3D</span></div>
      <div class="pm-ctrl">
        <span class="plan-mode-tag" id="pmModeTag">昼 · 建筑期刊风</span>
        <button class="btn" id="btnPosterClose" style="margin-left:6px;">关闭 (ESC)</button>
      </div>
    </div>
    <div class="pm-grid" id="pmGrid"></div>
  </div>
</div>

<script>
const PACKED = __DATA_JSON__;
(async () => {
  const XW = -3.053, XE = 11.860, Y0 = 3.844, YS = -13.420, Y0_3F = 4.744;
  const SET_X = 2.047, SET2_Y = -12.290, SET3_Y = -10.590;
  const X_BAL_W = -4.203, Y_BAL3_N = 5.694;

  const canvas = document.getElementById('gl');
  const gl = canvas.getContext('webgl', { antialias: true, alpha: false, preserveDrawingBuffer: true });
  if (!gl) { document.getElementById('loading').textContent = '浏览器未启用 WebGL'; return; }

  async function inflateB64(b64) {
    const bin = atob(b64);
    const arr = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
    const ds = new DecompressionStream('deflate');
    const stream = new Blob([arr]).stream().pipeThrough(ds);
    return new Uint8Array(await new Response(stream).arrayBuffer());
  }
  function hexRgb(h) { const s = h.replace('#',''); return [parseInt(s.slice(0,2),16)/255, parseInt(s.slice(2,4),16)/255, parseInt(s.slice(4,6),16)/255]; }

  // Build group checkboxes & inflate all floor slices
  const SLICES = [];
  const VIS = {};
  const layerBox = document.getElementById('layerBox');

  for (const g of PACKED.groups) {
    VIS[g.id] = true;
    const lbl = document.createElement('label');
    lbl.className = 'chk';
    lbl.innerHTML = `<input type="checkbox" checked data-gid="${g.id}"><span class="sw" style="background:${g.color}"></span><span style="flex:1;">${g.label}</span><span style="color:#94a3b8;font-size:10.5px;">${(g.tris/1000).toFixed(1)}k</span>`;
    lbl.querySelector('input').addEventListener('change', e => { VIS[g.id] = e.target.checked; draw(); });
    layerBox.appendChild(lbl);
  }

  for (const sl of PACKED.slices) {
    const raw = await inflateB64(sl.b64);
    const dv = new DataView(raw.buffer, raw.byteOffset, raw.byteLength);
    const vCount = sl.tris * 3;
    const pos = new Float32Array(vCount * 3);
    const nrm = new Float32Array(vCount * 3);
    let off = 0;
    for (let i = 0; i < vCount; i++) {
      pos[i*3]   = dv.getInt16(off, true) * 0.001;
      pos[i*3+1] = dv.getInt16(off+2, true) * 0.001;
      pos[i*3+2] = dv.getInt16(off+4, true) * 0.001;
      nrm[i*3]   = dv.getInt8(off+6) / 127.0;
      nrm[i*3+1] = dv.getInt8(off+7) / 127.0;
      nrm[i*3+2] = dv.getInt8(off+8) / 127.0;
      off += 9;
    }
    const pBuf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, pBuf); gl.bufferData(gl.ARRAY_BUFFER, pos, gl.STATIC_DRAW);
    const nBuf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, nBuf); gl.bufferData(gl.ARRAY_BUFFER, nrm, gl.STATIC_DRAW);
    SLICES.push({
      gid: sl.gid, floor: sl.floor, kind: sl.kind,
      rgb: hexRgb(sl.color), clay: hexRgb(sl.clay), baseAlpha: sl.alpha,
      vCount, pBuf, nBuf
    });
  }
  document.getElementById('loading').style.display = 'none';

  // Studio floor disc + route line + beacon octahedron
  const gndV = new Float32Array([-36,-42,-0.08, 44,-42,-0.08, 44,34,-0.08, -36,-42,-0.08, 44,34,-0.08, -36,34,-0.08]);
  const gndN = new Float32Array([0,0,1, 0,0,1, 0,0,1, 0,0,1, 0,0,1, 0,0,1]);
  const gndPB = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, gndPB); gl.bufferData(gl.ARRAY_BUFFER, gndV, gl.STATIC_DRAW);
  const gndNB = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, gndNB); gl.bufferData(gl.ARRAY_BUFFER, gndN, gl.STATIC_DRAW);
  const routeLineBuf = gl.createBuffer();
  const beaconPB = gl.createBuffer(), beaconNB = gl.createBuffer();

  const vSub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]], vAdd=(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]];
  const vMul=(a,s)=>[a[0]*s,a[1]*s,a[2]*s], vCross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
  const vNorm=a=>{const l=Math.hypot(a[0],a[1],a[2])||1;return[a[0]/l,a[1]/l,a[2]/l];};
  {
    const oV = [[0,0,1],[1,0,0],[0,1,0],[-1,0,0],[0,-1,0],[0,0,-1]];
    const oF = [[0,1,2],[0,2,3],[0,3,4],[0,4,1],[5,2,1],[5,3,2],[5,4,3],[5,1,4]];
    const bp = [], bn = [];
    for (const [i,j,k] of oF) {
      const a=oV[i], b=oV[j], c=oV[k], n=vNorm(vCross(vSub(b,a), vSub(c,a)));
      for (const v of [a,b,c]) { bp.push(v[0],v[1],v[2]); bn.push(n[0],n[1],n[2]); }
    }
    gl.bindBuffer(gl.ARRAY_BUFFER, beaconPB); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(bp), gl.STATIC_DRAW);
    gl.bindBuffer(gl.ARRAY_BUFFER, beaconNB); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(bn), gl.STATIC_DRAW);
  }

  function mkSh(t, s) {
    const sh = gl.createShader(t); gl.shaderSource(sh, s); gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(sh));
    return sh;
  }
  function mkProg(vs, fs) {
    const p = gl.createProgram();
    gl.attachShader(p, mkSh(gl.VERTEX_SHADER, vs));
    gl.attachShader(p, mkSh(gl.FRAGMENT_SHADER, fs));
    gl.linkProgram(p);
    return p;
  }

  const prog = mkProg(`
    attribute vec3 aPos; attribute vec3 aNorm;
    uniform mat4 uMVP; uniform float uZOff;
    varying vec3 vN; varying vec3 vW; varying vec3 vOrigW;
    void main() {
      vN = aNorm;
      vOrigW = aPos;
      vW = vec3(aPos.x, aPos.y, aPos.z + uZOff);
      gl_Position = uMVP * vec4(vW, 1.0);
    }
  `, `
    precision mediump float;
    varying vec3 vN; varying vec3 vW; varying vec3 vOrigW;
    uniform vec3 uCol; uniform float uAlpha; uniform vec3 uEye;
    uniform float uFrost; uniform float uGround;
    uniform vec3 uSunDir; uniform vec3 uSunCol; uniform vec3 uAmbLo; uniform vec3 uAmbHi;
    uniform vec3 uGndLo; uniform vec3 uGndHi;
    uniform float uEmit; uniform float uHighlight;
    uniform vec3 uClipMax; uniform float uUseClip;
    void main() {
      if (uUseClip > 0.5 && (vOrigW.x > uClipMax.x || vOrigW.y > uClipMax.y || vOrigW.z > uClipMax.z)) discard;
      if (uGround > 0.5) {
        float d = length((vW.xy - vec2(4.2, -4.4)) / vec2(12.5, 13.5));
        float sh = smoothstep(0.55, 1.45, d);
        gl_FragColor = vec4(mix(uGndLo, uGndHi, sh), 1.0);
        return;
      }
      vec3 n = normalize(vN);
      vec3 V = normalize(uEye - vW);
      if (dot(n, V) < 0.0) n = -n;
      vec3 s1 = normalize(uSunDir);
      vec3 s2 = normalize(vec3(-uSunDir.x, -uSunDir.y * 0.7, 0.55));
      float d1 = max(dot(n, s1), 0.0);
      float d2 = max(dot(n, s2), 0.0);
      float sky = 0.5 + 0.5 * n.z;
      float fres = pow(1.0 - max(dot(n, V), 0.0), 2.2);
      vec3 amb = mix(uAmbLo, uAmbHi, sky);
      vec3 lit;
      if (uFrost > 0.5) {
        lit = uCol * (amb * 0.88 + uSunCol * d1 * 0.30 + vec3(0.14) * d2) + mix(vec3(0.24,0.28,0.34), uAmbHi, 0.45) * fres;
        if (uHighlight > 0.5) lit = mix(lit, vec3(1.0, 0.98, 0.80), 0.32);
        float a = clamp(uAlpha + fres * 0.28, 0.05, 0.74);
        gl_FragColor = vec4(lit, a);
      } else {
        lit = uCol * (amb * 0.70 + uSunCol * d1 * 0.46 + vec3(0.85, 0.90, 1.0) * d2 * 0.18);
        if (uEmit > 0.01) lit = mix(lit, vec3(1.0, 0.90, 0.65), uEmit);
        if (uHighlight > 0.5) lit = mix(lit, vec3(1.0, 1.0, 0.85), 0.32);
        gl_FragColor = vec4(lit, 1.0);
      }
    }
  `);

  const progLine = mkProg(`
    attribute vec3 aPos; uniform mat4 uMVP;
    void main() { gl_Position = uMVP * vec4(aPos, 1.0); }
  `, `
    precision mediump float; uniform vec4 uColor;
    void main() { gl_FragColor = uColor; }
  `);

  const aPos = gl.getAttribLocation(prog, 'aPos'), aNorm = gl.getAttribLocation(prog, 'aNorm');
  const uMVP = gl.getUniformLocation(prog, 'uMVP'), uZOff = gl.getUniformLocation(prog, 'uZOff');
  const uCol = gl.getUniformLocation(prog, 'uCol'), uAlpha = gl.getUniformLocation(prog, 'uAlpha');
  const uEye = gl.getUniformLocation(prog, 'uEye'), uFrost = gl.getUniformLocation(prog, 'uFrost'), uGround = gl.getUniformLocation(prog, 'uGround');
  const uSunDir = gl.getUniformLocation(prog, 'uSunDir'), uSunCol = gl.getUniformLocation(prog, 'uSunCol');
  const uAmbLo = gl.getUniformLocation(prog, 'uAmbLo'), uAmbHi = gl.getUniformLocation(prog, 'uAmbHi');
  const uGndLo = gl.getUniformLocation(prog, 'uGndLo'), uGndHi = gl.getUniformLocation(prog, 'uGndHi');
  const uEmit = gl.getUniformLocation(prog, 'uEmit'), uHighlight = gl.getUniformLocation(prog, 'uHighlight');
  const uClipMax = gl.getUniformLocation(prog, 'uClipMax'), uUseClip = gl.getUniformLocation(prog, 'uUseClip');

  const m4Mul=(a,b)=>{const o=new Float32Array(16);for(let c=0;c<4;c++)for(let r=0;r<4;r++)o[c*4+r]=a[r]*b[c*4]+a[4+r]*b[c*4+1]+a[8+r]*b[c*4+2]+a[12+r]*b[c*4+3];return o;};
  const m4Persp=(fov,asp,n,f)=>{const k=1/Math.tan(fov/2),nf=1/(n-f);return new Float32Array([k/asp,0,0,0, 0,k,0,0, 0,0,(f+n)*nf,-1, 0,0,2*f*n*nf,0]);};
  const m4Look=(e,t,u)=>{const z=vNorm(vSub(e,t)),x=vNorm(vCross(u,z)),y=vCross(z,x);return new Float32Array([x[0],y[0],z[0],0, x[1],y[1],z[1],0, x[2],y[2],z[2],0, -(x[0]*e[0]+x[1]*e[1]+x[2]*e[2]), -(y[0]*e[0]+y[1]*e[1]+y[2]*e[2]), -(z[0]*e[0]+z[1]*e[1]+z[2]*e[2]), 1]);};
  function proj3D(pt, mvp, cw, ch) {
    const x=pt[0], y=pt[1], z=pt[2];
    const cx = mvp[0]*x + mvp[4]*y + mvp[8]*z + mvp[12];
    const cy = mvp[1]*x + mvp[5]*y + mvp[9]*z + mvp[13];
    const cw4 = mvp[3]*x + mvp[7]*y + mvp[11]*z + mvp[15];
    if (cw4 <= 0.1) return null;
    return [(cx/cw4*0.5 + 0.5)*cw, (0.5 - cy/cw4*0.5)*ch];
  }

  const TODS = {
    day:       { bg:[0.81,0.84,0.88], gndLo:[0.81,0.84,0.88], gndHi:[0.92,0.94,0.97], sun:[-0.55,0.62,0.72], sunCol:[1.00,0.98,0.95], ambLo:[0.66,0.70,0.76], ambHi:[0.92,0.94,0.97], eOff:0.00 },
    dusk:      { bg:[0.78,0.58,0.52], gndLo:[0.62,0.50,0.48], gndHi:[0.78,0.64,0.58], sun:[-0.85,0.28,0.34], sunCol:[1.00,0.74,0.48], ambLo:[0.48,0.36,0.44], ambHi:[0.88,0.66,0.58], eOff:0.24 },
    night_on:  { bg:[0.09,0.13,0.22], gndLo:[0.10,0.13,0.20], gndHi:[0.15,0.19,0.28], sun:[-0.35,0.50,0.80], sunCol:[0.38,0.48,0.72], ambLo:[0.18,0.22,0.33], ambHi:[0.30,0.36,0.50], eOff:0.55 },
    night_off: { bg:[0.06,0.09,0.16], gndLo:[0.08,0.10,0.16], gndHi:[0.12,0.15,0.22], sun:[-0.35,0.50,0.80], sunCol:[0.30,0.38,0.58], ambLo:[0.14,0.17,0.26], ambHi:[0.24,0.29,0.42], eOff:0.00 }
  };

  const ROUTES = {
    commute: {
      name: '① 进社上班：1F北暗廊 → 0551楼梯 → 2F玄关 → 0010大办公室',
      pts: [
        [3.35, 4.30, 0.90, 0], [3.35, -6.20, 0.90, 0], [5.40, -6.20, 0.90, 0],
        [7.20, -6.20, 1.10, 0], [10.60, -5.40, 2.20, 0], [10.60, -7.10, 3.20, 1],
        [7.20, -7.10, 3.90, 1], [5.60, -6.00, 3.90, 1], [3.68, -4.50, 4.10, 1],
        [3.68, 0.60, 4.10, 1], [0.20, 0.60, 4.10, 1]
      ]
    },
    meeting: {
      name: '② 2F开会：0010大办公室 → 南走廊 → 西南拐角门厅 → P2.1会议室',
      pts: [
        [-0.40, 1.20, 4.10, 1], [3.68, 1.20, 4.10, 1], [3.68, -2.90, 4.10, 1],
        [5.60, -2.60, 4.10, 1], [8.80, -2.20, 4.10, 1], [9.20, 1.20, 4.10, 1]
      ]
    },
    dance_roof: {
      name: '③ 排练与上天台：0551 → 3F练舞室 → 西露台门/红木阳台 → 西南露台 → RF天台',
      pts: [
        [7.00, -6.30, 7.10, 2], [5.40, -4.20, 7.10, 2], [2.40, -4.20, 7.10, 2],
        [1.00, -7.00, 7.10, 2], [2.40, -3.00, 7.10, 2], [-3.65, -2.55, 7.10, 2],
        [-3.65, -11.40, 7.10, 2], [-0.40, -11.40, 7.10, 2],
        [-3.65, -2.55, 7.10, 2], [5.50, -3.00, 7.10, 2], [7.20, -6.30, 7.20, 2],
        [10.40, -5.60, 8.60, 2], [6.20, -6.30, 10.10, 3], [0.50, -8.50, 10.10, 3]
      ]
    }
  };

  const HOTSPOTS = [
    { id: 1, pos: [0.1, 3.9, 4.9], fl: 1, title: '① 0010 真实室内大办公室', body: '直接从 Blender v42 导出的官方只读 3D 室内网格（粉红图层），北窗 283 与西墙双窗帘和外壳窗洞 1:1 严丝合缝。', cam: { yaw: 1.92, pitch: 0.14, dist: 21, t: [0.5, 2.0, 4.6] } },
    { id: 2, pos: [-0.8, -11.5, 6.6], fl: 2, title: '② 西南三级阶梯退台 + 双露台', body: '1F 敞开避雨廊 + 2F 退 1.13m 露台 + 3F 退 2.83m 露台，3F 红木阳台全长贯通直连西南露台。', cam: { yaw: -2.42, pitch: 0.34, dist: 25, t: [-0.4, -10.5, 5.2] } },
    { id: 3, pos: [-3.1, -7.2, 7.7], fl: 2, title: '③ 3F 练舞室对称双 4 格西窗', body: '3F 练舞室北移至 Y=-10.37 保留完整 7.20×6.30m 尺寸与整面南镜墙，西墙居中梁柱两侧布置等大 2.15m 窗洞。', cam: { yaw: -2.85, pitch: 0.22, dist: 24, t: [0.6, -7.2, 7.4] } },
    { id: 4, pos: [9.0, -6.2, 4.6], fl: 1, title: '④ 0551 真实双跑楼梯井', body: '紫色真实楼梯网格已按 1F/2F/3F/天台塔屋精确水平切分，分层展开时每段楼梯随对应楼层同步上升。', cam: { yaw: -0.68, pitch: 0.32, dist: 27, t: [8.4, -6.4, 4.8] } },
    { id: 5, pos: [4.2, -5.0, 10.2], fl: 3, title: '⑤ L 形橙砖天台 & 3 台立式冷机', body: '含真实 Blender 屋顶细件：女儿墙、斜撑安全护栏、西侧空调外机与塔屋南侧 3 台立式空调主机。', cam: { yaw: -2.18, pitch: 0.48, dist: 21, t: [4.0, -6.0, 9.8] } },
    { id: 6, pos: [9.2, -10.6, 7.6], fl: 2, title: '⑥ 5 套真实封板室内 0 穿模', body: '0010(粉) / P2.1会议室(橙) / 0551楼梯(紫) / 1F仓库(蓝) / 3F仓库(青) 全部经 Dual BVH 验证严格 0 碰撞。', cam: { yaw: -0.78, pitch: 0.36, dist: 28, t: [8.2, -9.2, 5.0] } }
  ];

  const STATE = {
    mode: 'frost', alphaScale: 0.22, floor: 'all', tod: 'day',
    spin: false, explode: 0.0, targetExplode: 0.0, planOpen: true, planFloor: 1,
    planTheme: 'editorial',
    activeRoom: null, route: 'off', routeT: 0, pins: false, tour: false, tourT: 0,
    cleanState: 0, clip: [100, 100, 100]
  };
  const CAM = { yaw: 2.36, pitch: 0.38, dist: 38.0, fov: 36*Math.PI/180, t: [4.2, -4.4, 4.8] };
  let FLY = null;
  function flyTo(dst) { FLY = { yaw: dst.yaw, pitch: dst.pitch, dist: dst.dist, fov: (dst.fov || 36*Math.PI/180), t: dst.t.slice() }; }

  const VIEWS = {
    nw:         { yaw:  2.36, pitch: 0.38, dist: 38.0, t: [4.2, -4.4, 4.8] },
    sw:         { yaw: -2.36, pitch: 0.38, dist: 36.0, t: [3.6, -5.2, 4.7] },
    se:         { yaw: -0.78, pitch: 0.38, dist: 38.0, t: [4.2, -4.4, 4.8] },
    ne:         { yaw:  0.78, pitch: 0.38, dist: 38.0, t: [4.2, -4.4, 4.8] },
    hero:       { yaw:  1.96, pitch: -0.06, dist: 23.0, t: [3.4, 1.2, 4.6] },
    roof:       { yaw: -2.15, pitch: 0.56, dist: 21.0, t: [4.6, -5.0, 9.6] },
    top:        { yaw:  Math.PI/2, pitch: 1.52, dist: 44.0, t: [4.2, -4.4, 4.0] },
    eye_street: { yaw:  2.02, pitch: -0.10, dist: 16.5, fov: 44*Math.PI/180, t: [1.5, 2.2, 4.2] },
    eye_2f:     { yaw: -2.35, pitch: 0.06,  dist: 9.5,  fov: 48*Math.PI/180, t: [0.2, -11.5, 4.8] },
    eye_3f:     { yaw:  2.85, pitch: 0.04,  dist: 8.5,  fov: 50*Math.PI/180, t: [-3.5, -3.5, 7.6] },
    eye_roof:   { yaw:  1.32, pitch: 0.08,  dist: 11.0, fov: 50*Math.PI/180, t: [1.8, -10.8, 10.6] }
  };
  function camEye() { const cp = Math.cos(CAM.pitch); return [CAM.t[0]+CAM.dist*cp*Math.cos(CAM.yaw), CAM.t[1]+CAM.dist*cp*Math.sin(CAM.yaw), CAM.t[2]+CAM.dist*Math.sin(CAM.pitch)]; }

__FLOORPLAN_ENGINE_JS__

  function renderFloorplanSVG() {
    const fl = STATE.planFloor;
    const dock = document.getElementById('planDock');
    dock.classList.remove('dock-anime', 'dock-blueprint', 'dock-editorial');
    dock.classList.add('dock-' + STATE.planTheme);
    document.getElementById('planTitle').textContent = '平面图 · ' + FP_FL_NAMES[fl];
    const modeLabel = STATE.planTheme === 'editorial' ? '昼 · 期刊' : (STATE.planTheme === 'anime' ? '昏 · 设定集' : '夜 · 蓝图');
    const tagEl = document.getElementById('planModeTag'); if (tagEl) tagEl.textContent = modeLabel;
    document.querySelectorAll('[data-ptab]').forEach(b => b.classList.toggle('on', parseInt(b.dataset.ptab,10) === fl));

    const rooms = FP_ROOMS[fl];
    const svg = buildFloorplanSVG(fl, STATE.planTheme, {
      uid: 'live',
      activeRoom: STATE.activeRoom,
      routePts: STATE.route !== 'off' ? ROUTES[STATE.route].pts : null,
      withCam: true
    });

    const wrap = document.getElementById('planSvgWrap');
    wrap.innerHTML = svg;
    wrap.querySelectorAll('.plan-room').forEach(el => {
      el.addEventListener('click', () => {
        const rid = el.dataset.rid;
        const found = rooms.find(x => x.id === rid);
        STATE.activeRoom = (STATE.activeRoom === rid) ? null : rid;
        STATE.spin = false; updateSpinBtn();
        if (found && found.cam && STATE.activeRoom) {
          const zOff = fl * STATE.explode;
          flyTo({ yaw: found.cam.yaw, pitch: found.cam.pitch, dist: found.cam.dist, t: [found.cam.t[0], found.cam.t[1], found.cam.t[2] + zOff] });
          document.getElementById('planFoot').innerHTML = `<b>已聚焦：${found.nm}</b>（再次点击取消高亮）`;
        } else {
          document.getElementById('planFoot').innerHTML = `<b>实时同步</b>：蓝色视锥随 3D 镜头转动；点击平面图房间高亮并飞镜观察。`;
        }
        renderFloorplanSVG();
        draw();
      });
    });
    updatePlanCameraMarker();
  }

  function updatePlanCameraMarker() {
    const dot = document.getElementById('svgCamDot');
    if (!dot) return;
    const eye = camEye();
    const ex = Math.max(-5.3, Math.min(13.1, eye[0])), ey = Math.max(-14.7, Math.min(6.9, eye[1]));
    const tx = CAM.t[0], ty = CAM.t[1];
    const ang = Math.atan2(ty - eye[1], tx - eye[0]);
    const coneLen = 3.4, halfFov = 0.42;
    const p0 = `${fpX(ex)},${fpY(ey)}`;
    const p1 = `${fpX(ex + Math.cos(ang - halfFov)*coneLen)},${fpY(ey + Math.sin(ang - halfFov)*coneLen)}`;
    const p2 = `${fpX(ex + Math.cos(ang + halfFov)*coneLen)},${fpY(ey + Math.sin(ang + halfFov)*coneLen)}`;
    dot.setAttribute('cx', fpX(ex)); dot.setAttribute('cy', fpY(ey));
    const cone = document.getElementById('svgCamCone'); if (cone) cone.setAttribute('points', `${p0} ${p1} ${p2}`);
    const ray = document.getElementById('svgCamRay'); if (ray) { ray.setAttribute('x1', fpX(ex)); ray.setAttribute('y1', fpY(ey)); ray.setAttribute('x2', fpX(tx)); ray.setAttribute('y2', fpY(ty)); }
  }

  function sampleRoute(routeKey, tNorm) {
    const pts = ROUTES[routeKey].pts;
    let total = 0; const lens = [];
    for (let i=0;i<pts.length-1;i++) {
      const a=pts[i], b=pts[i+1];
      const d = Math.hypot(b[0]-a[0], b[1]-a[1], (b[2]+b[3]*STATE.explode)-(a[2]+a[3]*STATE.explode));
      lens.push(d); total += d;
    }
    let dist = (tNorm % 1) * total;
    for (let i=0;i<lens.length;i++) {
      if (dist <= lens[i] || i === lens.length-1) {
        const f = lens[i] > 1e-4 ? dist / lens[i] : 0;
        const a=pts[i], b=pts[i+1];
        const za = a[2] + a[3]*STATE.explode, zb = b[2] + b[3]*STATE.explode;
        return { x: a[0]+(b[0]-a[0])*f, y: a[1]+(b[1]-a[1])*f, z: za+(zb-za)*f, fl: f < 0.5 ? a[3] : b[3] };
      }
      dist -= lens[i];
    }
    return { x: pts[0][0], y: pts[0][1], z: pts[0][2], fl: pts[0][3] };
  }

  // Hotspot DOM pins
  const pinsWrap = document.getElementById('pins');
  const pinEls = HOTSPOTS.map(h => {
    const el = document.createElement('div');
    el.className = 'pin'; el.textContent = h.id;
    el.addEventListener('click', () => {
      STATE.spin = false; updateSpinBtn();
      pinEls.forEach(x => x.classList.remove('active'));
      el.classList.add('active');
      const zOff = h.fl * STATE.explode;
      flyTo({ yaw: h.cam.yaw, pitch: h.cam.pitch, dist: h.cam.dist, t: [h.cam.t[0], h.cam.t[1], h.cam.t[2] + zOff] });
      STATE.planFloor = h.fl; renderFloorplanSVG();
      document.getElementById('pcTitle').textContent = h.title;
      document.getElementById('pcBody').textContent = h.body;
      document.getElementById('pinCard').style.display = 'block';
    });
    pinsWrap.appendChild(el);
    return el;
  });
  document.getElementById('pcClose').addEventListener('click', () => {
    document.getElementById('pinCard').style.display = 'none';
    pinEls.forEach(x => x.classList.remove('active'));
  });

  function sliceVisible(sl) {
    if (!VIS[sl.gid]) return false;
    if (STATE.floor !== 'all' && sl.floor !== parseInt(STATE.floor, 10)) return false;
    return true;
  }

  function draw() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = Math.max(1, Math.floor(canvas.clientWidth * dpr)), h = Math.max(1, Math.floor(canvas.clientHeight * dpr));
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    gl.viewport(0, 0, w, h);

    const tod = TODS[STATE.tod];
    gl.clearColor(tod.bg[0], tod.bg[1], tod.bg[2], 1.0);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL);

    const eye = camEye();
    const mvp = m4Mul(m4Persp(CAM.fov, w/h, 0.2, 260), m4Look(eye, CAM.t, [0,0,1]));
    const useClip = (STATE.clip[0] < 100 || STATE.clip[1] < 100 || STATE.clip[2] < 100) ? 1.0 : 0.0;
    const clipX = X_BAL_W + (XE - X_BAL_W + 0.5) * (STATE.clip[0] / 100);
    const clipY = (YS - 0.8) + (Y_BAL3_N - YS + 1.2) * (STATE.clip[1] / 100);
    const clipZ = -0.1 + 12.6 * (STATE.clip[2] / 100);

    gl.useProgram(prog);
    gl.uniformMatrix4fv(uMVP, false, mvp);
    gl.uniform3f(uEye, eye[0], eye[1], eye[2]);
    gl.uniform3fv(uSunDir, tod.sun); gl.uniform3fv(uSunCol, tod.sunCol);
    gl.uniform3fv(uAmbLo, tod.ambLo); gl.uniform3fv(uAmbHi, tod.ambHi);
    gl.uniform3fv(uGndLo, tod.gndLo); gl.uniform3fv(uGndHi, tod.gndHi);
    gl.uniform3f(uClipMax, clipX, clipY, clipZ);
    gl.enableVertexAttribArray(aPos); gl.enableVertexAttribArray(aNorm);

    // 1. Studio Ground
    gl.disable(gl.BLEND); gl.depthMask(true);
    gl.uniform1f(uZOff, 0.0); gl.uniform1f(uUseClip, 0.0); gl.uniform1f(uEmit, 0.0); gl.uniform1f(uHighlight, 0.0);
    gl.uniform1f(uGround, 1.0); gl.uniform1f(uFrost, 0.0);
    gl.bindBuffer(gl.ARRAY_BUFFER, gndPB); gl.vertexAttribPointer(aPos, 3, gl.FLOAT, false, 0, 0);
    gl.bindBuffer(gl.ARRAY_BUFFER, gndNB); gl.vertexAttribPointer(aNorm, 3, gl.FLOAT, false, 0, 0);
    gl.drawArrays(gl.TRIANGLES, 0, 6);
    gl.uniform1f(uGround, 0.0);
    gl.uniform1f(uUseClip, useClip);

    // 2. Opaque meshes (5 real colored indoors OR solid clay exterior)
    for (const sl of SLICES) {
      if (!sliceVisible(sl)) continue;
      if (sl.kind === 'room' && STATE.mode === 'clay') continue;
      if (sl.kind === 'ext' && STATE.mode !== 'clay') continue;
      const zOff = sl.floor * STATE.explode;
      const c = (STATE.mode === 'clay') ? sl.clay : sl.rgb;
      const em = (sl.gid === 'r_0010' || sl.gid === 'r_p21') ? tod.eOff : 0.0;
      const hi = (STATE.activeRoom && sl.gid === STATE.activeRoom) ? 1.0 : 0.0;
      gl.uniform1f(uZOff, zOff);
      gl.uniform3f(uCol, c[0], c[1], c[2]);
      gl.uniform1f(uAlpha, 1.0); gl.uniform1f(uFrost, 0.0);
      gl.uniform1f(uEmit, em); gl.uniform1f(uHighlight, hi);
      gl.bindBuffer(gl.ARRAY_BUFFER, sl.pBuf); gl.vertexAttribPointer(aPos, 3, gl.FLOAT, false, 0, 0);
      gl.bindBuffer(gl.ARRAY_BUFFER, sl.nBuf); gl.vertexAttribPointer(aNorm, 3, gl.FLOAT, false, 0, 0);
      gl.drawArrays(gl.TRIANGLES, 0, sl.vCount);
    }

    // 3. Translucent frosted-acrylic exterior shell (sorted by floor & two-pass CULL_FACE)
    if (STATE.mode === 'frost') {
      const extSlices = SLICES.filter(sl => sl.kind === 'ext' && sliceVisible(sl));
      extSlices.sort((A, B) => (CAM.pitch >= 0 ? 1 : -1) * (A.floor - B.floor));
      gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
      gl.depthMask(false); gl.enable(gl.CULL_FACE);
      gl.uniform1f(uEmit, 0.0); gl.uniform1f(uHighlight, 0.0);
      for (const faceMode of [gl.FRONT, gl.BACK]) {
        gl.cullFace(faceMode);
        for (const sl of extSlices) {
          const zOff = sl.floor * STATE.explode;
          const a = (sl.gid === 'details') ? STATE.alphaScale * 0.85 : STATE.alphaScale;
          gl.uniform1f(uZOff, zOff);
          gl.uniform3f(uCol, sl.rgb[0], sl.rgb[1], sl.rgb[2]);
          gl.uniform1f(uAlpha, a); gl.uniform1f(uFrost, 1.0);
          gl.bindBuffer(gl.ARRAY_BUFFER, sl.pBuf); gl.vertexAttribPointer(aPos, 3, gl.FLOAT, false, 0, 0);
          gl.bindBuffer(gl.ARRAY_BUFFER, sl.nBuf); gl.vertexAttribPointer(aNorm, 3, gl.FLOAT, false, 0, 0);
          gl.drawArrays(gl.TRIANGLES, 0, sl.vCount);
        }
      }
      gl.disable(gl.CULL_FACE); gl.depthMask(true); gl.disable(gl.BLEND);
    }

    // 4. Animated 3D Producer Route + Glowing Beacon
    if (STATE.route !== 'off') {
      const rpts = ROUTES[STATE.route].pts;
      const lineArr = new Float32Array(rpts.length * 3);
      for (let i=0;i<rpts.length;i++) {
        lineArr[i*3] = rpts[i][0]; lineArr[i*3+1] = rpts[i][1]; lineArr[i*3+2] = rpts[i][2] + rpts[i][3]*STATE.explode;
      }
      gl.useProgram(progLine);
      gl.uniformMatrix4fv(gl.getUniformLocation(progLine, 'uMVP'), false, mvp);
      gl.bindBuffer(gl.ARRAY_BUFFER, routeLineBuf); gl.bufferData(gl.ARRAY_BUFFER, lineArr, gl.DYNAMIC_DRAW);
      const lPos = gl.getAttribLocation(progLine, 'aPos'); gl.enableVertexAttribArray(lPos);
      gl.vertexAttribPointer(lPos, 3, gl.FLOAT, false, 0, 0);
      gl.disable(gl.DEPTH_TEST);
      gl.uniform4f(gl.getUniformLocation(progLine, 'uColor'), 0.98, 0.45, 0.08, 0.95);
      gl.drawArrays(gl.LINE_STRIP, 0, rpts.length);

      const bk = sampleRoute(STATE.route, STATE.routeT);
      const s = 0.44;
      const mModel = new Float32Array([s,0,0,0, 0,s,0,0, 0,0,s,0, bk.x,bk.y,bk.z,1]);
      gl.useProgram(prog);
      gl.uniformMatrix4fv(uMVP, false, m4Mul(mvp, mModel));
      gl.uniform1f(uZOff, 0.0); gl.uniform1f(uUseClip, 0.0); gl.uniform1f(uGround, 0.0); gl.uniform1f(uFrost, 0.0);
      gl.uniform3f(uCol, 1.0, 0.45, 0.08); gl.uniform1f(uAlpha, 1.0); gl.uniform1f(uEmit, 0.72); gl.uniform1f(uHighlight, 0.0);
      gl.bindBuffer(gl.ARRAY_BUFFER, beaconPB); gl.vertexAttribPointer(aPos, 3, gl.FLOAT, false, 0, 0);
      gl.bindBuffer(gl.ARRAY_BUFFER, beaconNB); gl.vertexAttribPointer(aNorm, 3, gl.FLOAT, false, 0, 0);
      gl.drawArrays(gl.TRIANGLES, 0, 24);
      gl.enable(gl.DEPTH_TEST);

      if (bk.fl !== STATE.planFloor) { STATE.planFloor = bk.fl; renderFloorplanSVG(); }
      const sb = document.getElementById('svgBeacon');
      if (sb) { sb.setAttribute('cx', fpX(bk.x)); sb.setAttribute('cy', fpY(bk.y)); }
    }

    // 5. Update 2D Camera Marker & 3D Projected Pins
    updatePlanCameraMarker();
    if (STATE.pins) {
      const cw = canvas.clientWidth, ch = canvas.clientHeight;
      for (let i=0;i<HOTSPOTS.length;i++) {
        const h = HOTSPOTS[i], el = pinEls[i];
        const sc = proj3D([h.pos[0], h.pos[1], h.pos[2] + h.fl*STATE.explode], mvp, cw, ch);
        if (!sc || sc[0] < 10 || sc[0] > cw-10 || sc[1] < 50 || sc[1] > ch-10) { el.style.display = 'none'; }
        else { el.style.display = 'flex'; el.style.left = sc[0]+'px'; el.style.top = sc[1]+'px'; }
      }
    } else {
      for (const el of pinEls) el.style.display = 'none';
    }
  }

  // ==================== Auto-Tour Director & Animation Loop ====================
  let drag = null, lastT = performance.now();
  function setModeUI(m) {
    STATE.mode = m;
    document.querySelectorAll('[data-mode]').forEach(x => { x.classList.remove('on','frost-on'); if (x.dataset.mode === m) x.classList.add(m==='frost'?'frost-on':'on'); });
  }
  function renderPosterModal() {
    const box = document.getElementById('pmBox');
    box.classList.remove('dock-anime', 'dock-blueprint', 'dock-editorial');
    box.classList.add('dock-' + STATE.planTheme);
    const pmTag = document.getElementById('pmModeTag');
    if (pmTag) pmTag.textContent = STATE.planTheme === 'editorial' ? '昼 · 建筑期刊风' : (STATE.planTheme === 'anime' ? '昏 · 日系设定集风' : '夜 · 建筑蓝图风');
    const grid = document.getElementById('pmGrid');
    grid.innerHTML = '';
    for (let fl = 0; fl < 4; fl++) {
      const card = document.createElement('div');
      card.className = 'pm-card';
      card.innerHTML = `<div class="pm-card-hd"><span>${FP_FL_NAMES[fl]}</span><span style="opacity:0.6;font-size:10.5px;">${FP_FL_TAGS[fl]}</span></div><div class="pm-card-svg">${buildFloorplanSVG(fl, STATE.planTheme, { uid: 'pm' + fl })}</div>`;
      card.addEventListener('click', () => {
        STATE.planFloor = fl;
        STATE.floor = String(fl);
        document.querySelectorAll('[data-floor]').forEach(x => x.classList.toggle('on', x.dataset.floor === String(fl)));
        renderFloorplanSVG();
        document.getElementById('posterModal').classList.remove('open');
        draw();
      });
      grid.appendChild(card);
    }
  }

  function setTodUI(t) {
    const changed = STATE.tod !== t;
    STATE.tod = t;
    document.querySelectorAll('[data-tod]').forEach(x => x.classList.toggle('on', x.dataset.tod === t));
    if (changed) {
      const autoTh = (t === 'dusk') ? 'anime' : ((t === 'night_on' || t === 'night_off') ? 'blueprint' : 'editorial');
      if (STATE.planTheme !== autoTh) {
        STATE.planTheme = autoTh;
        renderFloorplanSVG();
        if (document.getElementById('posterModal').classList.contains('open')) renderPosterModal();
      }
    }
  }
  function updateExplodeUI() {
    document.getElementById('rngExplode').value = Math.round(STATE.targetExplode * 10);
    document.getElementById('lblExplode').textContent = STATE.explode.toFixed(1) + 'm';
    const b = document.getElementById('btnExplode');
    const exp = STATE.targetExplode > 0.1;
    b.textContent = exp ? '合拢' : '展开';
    b.classList.toggle('amber-on', exp);
  }
  function updateSpinBtn() {
    const b = document.getElementById('btnSpin');
    b.textContent = STATE.spin ? '旋转:开' : '旋转:关';
    b.classList.toggle('teal-on', STATE.spin);
  }

  function stepAutoTour(dt) {
    STATE.tourT += dt;
    const t = STATE.tourT % 24.0;
    const banner = document.getElementById('tourBanner');
    banner.style.display = 'block';
    if (t < 4.5) {
      banner.textContent = '自动演示 (1/5)：Blender v42 真实网格纯白模外观';
      setModeUI('clay'); setTodUI('day'); STATE.targetExplode = 0.0;
      CAM.yaw = 2.15 + t * 0.44; CAM.pitch = 0.34; CAM.dist = 37; CAM.t = [4.2, -4.4, 4.8];
    } else if (t < 9.5) {
      banner.textContent = '自动演示 (2/5)：磨砂亚克力透视 5 套真实封板室内（0 穿模）';
      setModeUI('frost'); setTodUI('day'); STATE.targetExplode = 0.0;
      CAM.yaw = 4.13 + (t-4.5)*0.44; CAM.pitch = 0.38; CAM.dist = 36; CAM.t = [4.2, -4.4, 4.8];
    } else if (t < 15.5) {
      banner.textContent = '自动演示 (3/5)：1F / 2F / 3F / 天台 真实网格无撕裂分层展开';
      setModeUI('frost'); setTodUI('day'); STATE.targetExplode = 3.2;
      CAM.yaw = 6.33 + (t-9.5)*0.36; CAM.pitch = 0.34; CAM.dist = 46; CAM.t = [4.2, -4.4, 9.4];
      const pf = Math.min(3, Math.floor((t-9.5)/1.45));
      if (STATE.planFloor !== pf) { STATE.planFloor = pf; renderFloorplanSVG(); }
    } else if (t < 20.0) {
      banner.textContent = '自动演示 (4/5)：合拢切换黄昏 / 夜晚 · 透明盒内 283 办公层暖光';
      setModeUI('frost'); STATE.targetExplode = 0.0;
      setTodUI(t < 17.6 ? 'dusk' : 'night_on');
      CAM.yaw = 2.05 + (t-15.5)*0.14; CAM.pitch = 0.22; CAM.dist = 30; CAM.t = [3.6, -2.8, 4.6];
    } else {
      banner.textContent = '自动演示 (5/5)：L 形天台与西南三级退台收尾';
      setModeUI('frost'); setTodUI('dusk'); STATE.targetExplode = 0.0;
      CAM.yaw = -2.30 + (t-20)*0.22; CAM.pitch = 0.48; CAM.dist = 24; CAM.t = [4.0, -6.0, 8.6];
      if (STATE.planFloor !== 3) { STATE.planFloor = 3; renderFloorplanSVG(); }
    }
    updateExplodeUI();
  }

  function tick(now) {
    const dt = Math.min(0.05, (now - lastT)/1000); lastT = now;
    let dirty = false;
    if (Math.abs(STATE.explode - STATE.targetExplode) > 0.005) {
      STATE.explode += (STATE.targetExplode - STATE.explode) * Math.min(1, dt * 8.5);
      document.getElementById('lblExplode').textContent = STATE.explode.toFixed(1) + 'm';
      dirty = true;
    }
    if (STATE.tour) { stepAutoTour(dt); dirty = true; }
    else if (FLY) {
      const k = Math.min(1, dt * 7.0);
      let dy = FLY.yaw - CAM.yaw; while (dy > Math.PI) dy -= Math.PI*2; while (dy < -Math.PI) dy += Math.PI*2;
      CAM.yaw += dy * k; CAM.pitch += (FLY.pitch - CAM.pitch) * k; CAM.dist += (FLY.dist - CAM.dist) * k; CAM.fov += (FLY.fov - CAM.fov) * k;
      for (let i=0;i<3;i++) CAM.t[i] += (FLY.t[i] - CAM.t[i]) * k;
      if (Math.abs(dy)<0.005 && Math.abs(FLY.dist-CAM.dist)<0.05) FLY = null;
      dirty = true;
    } else if (STATE.spin && !drag) { CAM.yaw -= dt * 0.32; dirty = true; }
    if (STATE.route !== 'off') { STATE.routeT = (STATE.routeT + dt * 0.085) % 1.0; dirty = true; }
    if (dirty) draw();
    requestAnimationFrame(tick);
  }

  function stopTour() { if (STATE.tour) { STATE.tour = false; document.getElementById('btnTour').classList.remove('amber-on'); document.getElementById('tourBanner').style.display = 'none'; } }
  canvas.addEventListener('contextmenu', e => e.preventDefault());
  canvas.addEventListener('mousedown', e => { stopTour(); FLY = null; drag = { x: e.clientX, y: e.clientY, pan: e.button===2||e.shiftKey }; canvas.classList.add('dragging'); });
  window.addEventListener('mouseup', () => { drag = null; canvas.classList.remove('dragging'); });
  window.addEventListener('mousemove', e => {
    if (!drag) return;
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.x = e.clientX; drag.y = e.clientY;
    if (drag.pan) {
      const f = vNorm(vSub(CAM.t, camEye())), r = vNorm(vCross(f, [0,0,1])), u = vCross(r, f), k = CAM.dist*0.0014;
      CAM.t = vAdd(CAM.t, vAdd(vMul(r, -dx*k), vMul(u, dy*k)));
    } else {
      CAM.yaw -= dx * 0.007;
      CAM.pitch = Math.max(-0.35, Math.min(1.54, CAM.pitch + dy * 0.007));
    }
    draw();
  });
  canvas.addEventListener('wheel', e => { e.preventDefault(); stopTour(); FLY = null; CAM.dist = Math.max(5, Math.min(120, CAM.dist * Math.exp(e.deltaY*0.001))); draw(); }, { passive: false });

  document.querySelectorAll('[data-mode]').forEach(b => b.addEventListener('click', () => { stopTour(); setModeUI(b.dataset.mode); draw(); }));
  document.querySelectorAll('[data-tod]').forEach(b => b.addEventListener('click', () => { stopTour(); setTodUI(b.dataset.tod); draw(); }));
  document.querySelectorAll('[data-floor]').forEach(b => b.addEventListener('click', () => {
    stopTour(); STATE.floor = b.dataset.floor;
    document.querySelectorAll('[data-floor]').forEach(x => x.classList.toggle('on', x === b));
    if (STATE.floor !== 'all') { STATE.planFloor = parseInt(STATE.floor, 10); renderFloorplanSVG(); }
    draw();
  }));
  document.querySelectorAll('[data-ptab]').forEach(b => b.addEventListener('click', () => { STATE.planFloor = parseInt(b.dataset.ptab, 10); renderFloorplanSVG(); }));
  document.getElementById('btnPoster').addEventListener('click', () => { renderPosterModal(); document.getElementById('posterModal').classList.add('open'); });
  document.getElementById('btnPosterClose').addEventListener('click', () => document.getElementById('posterModal').classList.remove('open'));
  document.getElementById('posterModal').addEventListener('click', e => { if (e.target.id === 'posterModal') e.target.classList.remove('open'); });
  document.querySelectorAll('[data-view]').forEach(b => b.addEventListener('click', () => {
    stopTour(); document.querySelectorAll('[data-view]').forEach(x => x.classList.toggle('on', x === b));
    flyTo(VIEWS[b.dataset.view]); draw();
  }));
  document.getElementById('rngAlpha').addEventListener('input', e => {
    STATE.alphaScale = parseInt(e.target.value, 10) / 100.0;
    document.getElementById('lblAlpha').textContent = e.target.value + '%';
    draw();
  });
  document.getElementById('btnExplode').addEventListener('click', () => {
    stopTour(); STATE.targetExplode = STATE.targetExplode > 0.1 ? 0.0 : 3.2;
    if (STATE.targetExplode > 0.1 && CAM.dist < 42) flyTo({ yaw: CAM.yaw, pitch: 0.34, dist: 46, t: [4.2, -4.4, 9.4] });
    else if (STATE.targetExplode === 0.0) flyTo({ yaw: CAM.yaw, pitch: CAM.pitch, dist: 38, t: [4.2, -4.4, 4.8] });
    updateExplodeUI();
  });
  document.getElementById('rngExplode').addEventListener('input', e => {
    stopTour(); STATE.targetExplode = parseInt(e.target.value, 10) / 10.0; updateExplodeUI();
  });
  document.getElementById('btnPlan').addEventListener('click', () => {
    STATE.planOpen = !STATE.planOpen;
    document.getElementById('btnPlan').classList.toggle('on', STATE.planOpen);
    document.getElementById('planDock').classList.toggle('hidden', !STATE.planOpen);
  });
  document.getElementById('btnTour').addEventListener('click', () => {
    STATE.tour = !STATE.tour; STATE.tourT = 0;
    document.getElementById('btnTour').classList.toggle('amber-on', STATE.tour);
    if (!STATE.tour) document.getElementById('tourBanner').style.display = 'none';
  });
  document.getElementById('btnSpin').addEventListener('click', () => { stopTour(); STATE.spin = !STATE.spin; updateSpinBtn(); });
  document.getElementById('btnMore').addEventListener('click', () => {
    const d = document.getElementById('moreDrawer'); d.classList.toggle('open');
    document.getElementById('btnMore').classList.toggle('on', d.classList.contains('open'));
  });
  document.querySelectorAll('[data-route]').forEach(b => b.addEventListener('click', () => {
    stopTour(); STATE.route = b.dataset.route; STATE.routeT = 0;
    document.querySelectorAll('[data-route]').forEach(x => x.classList.toggle('on', x === b));
    if (STATE.route !== 'off') { setModeUI('frost'); document.getElementById('planFoot').innerHTML = `<b>动线演示</b>：${ROUTES[STATE.route].name}`; }
    renderFloorplanSVG(); draw();
  }));
  for (const [id, idx, lid] of [['clipX',0,'vClipX'],['clipY',1,'vClipY'],['clipZ',2,'vClipZ']]) {
    document.getElementById(id).addEventListener('input', e => { STATE.clip[idx] = parseInt(e.target.value,10); document.getElementById(lid).textContent = STATE.clip[idx]+'%'; draw(); });
  }
  document.getElementById('btnClipReset').addEventListener('click', () => {
    STATE.clip = [100,100,100];
    for (const [id, lid] of [['clipX','vClipX'],['clipY','vClipY'],['clipZ','vClipZ']]) { document.getElementById(id).value = 100; document.getElementById(lid).textContent = '100%'; }
    draw();
  });
  document.getElementById('optPins').addEventListener('change', e => {
    STATE.pins = e.target.checked;
    if (!STATE.pins) document.getElementById('pinCard').style.display = 'none';
    draw();
  });

  function setCleanState(st) {
    STATE.cleanState = st % 3;
    document.body.classList.remove('clean-pip', 'clean-pure');
    const b = document.getElementById('tourBanner');
    if (STATE.cleanState === 1) { document.body.classList.add('clean-pip'); b.textContent = '纯净画中画模式 · 左上角按钮或按 H 可恢复'; b.style.display='block'; setTimeout(()=>{ if(!STATE.tour) b.style.display='none'; }, 2200); }
    else if (STATE.cleanState === 2) { document.body.classList.add('clean-pure'); b.textContent = '全净录屏模式 · 左上角按钮或按 H 可恢复'; b.style.display='block'; setTimeout(()=>{ if(!STATE.tour) b.style.display='none'; }, 2000); }
    else { if (!STATE.tour) b.style.display='none'; }
  }
  function cycleClean() { setCleanState(STATE.cleanState + 1); }
  document.getElementById('btnClean').addEventListener('click', cycleClean);
  document.getElementById('btnToPure').addEventListener('click', () => setCleanState(2));
  document.getElementById('btnRestoreUI').addEventListener('click', () => setCleanState(0));
  window.addEventListener('keydown', e => {
    if (e.key === 'Escape') { document.getElementById('posterModal').classList.remove('open'); return; }
    if (e.key==='h'||e.key==='H') cycleClean();
    if (e.code==='Space') { e.preventDefault(); if (STATE.tour) stopTour(); else { STATE.spin=!STATE.spin; updateSpinBtn(); } }
  });
  window.addEventListener('resize', draw);

  renderFloorplanSVG(); draw(); requestAnimationFrame(tick);
})();
</script>
</body>
</html>
"""


def main() -> None:
    col_shell = bpy.data.collections["Shell_Static"]
    col_details = bpy.data.collections["Gate1B_Details"]
    col_ref = bpy.data.collections["Audit_Reference"]

    # (gid, label, kind, color, clay, alpha, objs, decimate_budget, fixed_floor)
    # fixed_floor=None => cleanly bisected into 1F/2F/3F/RF at FLOOR_Z_PLANES
    groups_spec = [
        ("shell",   "v42 主体结构壳",        "ext",  "#dde5ef", "#d8e0ea", 0.22, list(col_shell.objects),   None,  None),
        ("details", "阳台 / 屋顶天台 / 细件", "ext",  "#cdd7e4", "#bec8d6", 0.19, list(col_details.objects), 22000, None),
        ("r_0010",  "0010 大办公室 / 走廊",   "room", "#e84c88", "#e84c88", 1.00, [col_ref.objects["CheckSCSP_0010"]],      12000, 1),
        ("r_p21",   "P2.1 2F 会议室",         "room", "#f26c42", "#f26c42", 1.00, [col_ref.objects["CheckP21_Meet2F"]],     14000, 1),
        ("r_0551",  "0551 双跑楼梯井",        "room", "#8c57eb", "#8c57eb", 1.00, [col_ref.objects["CheckSCSP_0551_Mesh"]], None,  None),
        ("r_s1f",   "1F 仓库 (store_1f)",     "room", "#2da8eb", "#2da8eb", 1.00, [col_ref.objects["CheckStore_1F"]],       10000, 0),
        ("r_s3f",   "3F 仓库 (store_3f)",     "room", "#24c7a3", "#24c7a3", 1.00, [col_ref.objects["CheckStore_3F"]],       10000, 2),
    ]

    packed_groups = []
    packed_slices = []
    total_tris = 0

    for gid, label, kind, col_hex, clay_hex, alpha, objs, budget, fixed_floor in groups_spec:
        slices = _extract_group_slices(
            objs,
            decimate_target_tris=budget,
            fixed_floor=fixed_floor,
            z_planes=FLOOR_Z_PLANES,
        )
        g_tris = 0
        g_comp_bytes = 0
        fl_summary = []
        for fl, raw_bytes, tris in slices:
            comp = zlib.compress(raw_bytes, level=9)
            b64 = base64.b64encode(comp).decode("ascii")
            g_tris += tris
            g_comp_bytes += len(comp)
            fl_summary.append(f"F{fl}:{tris}")
            packed_slices.append({
                "gid": gid,
                "floor": fl,
                "kind": kind,
                "color": col_hex,
                "clay": clay_hex,
                "alpha": alpha,
                "tris": tris,
                "b64": b64,
            })
        total_tris += g_tris
        packed_groups.append({
            "id": gid,
            "label": label,
            "kind": kind,
            "color": col_hex,
            "clay": clay_hex,
            "alpha": alpha,
            "tris": g_tris,
        })
        print(
            f"  [Export] {gid:10s}: {g_tris:6d} tris ({', '.join(fl_summary)}) "
            f"| zlib={g_comp_bytes/1024:6.1f} KB"
        )

    data_json = json.dumps(
        {"groups": packed_groups, "slices": packed_slices},
        ensure_ascii=False,
        separators=(",", ":"),
    )
    html = (
        HTML_TEMPLATE
        .replace("__TOTAL_TRIS__", f"{total_tris:,}")
        .replace("__DATA_JSON__", data_json)
        .replace("__FLOORPLAN_ENGINE_JS__", FLOORPLAN_ENGINE_JS)
    )
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"[Export] Wrote {OUT_HTML} ({OUT_HTML.stat().st_size / 1024 / 1024:.2f} MB, {total_tris:,} tris)")


if __name__ == "__main__":
    main()
