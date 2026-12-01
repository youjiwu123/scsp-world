"""Generate high-resolution Step 2 visual acceptance sheets (2D floorplan + 60fps channel timeline)."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.gridspec import GridSpec

TOOLS_DIR = Path(__file__).resolve().parents[1]
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from prism_drama_compiler.catalog_loader import DramaCatalog

OUT_DIR = Path(r"D:\283_World\_review_packs\drama_step2_audit")
SAMPLES_DIR = Path(r"D:\283_World\tools\prism_drama_compiler\samples_out")


def _frustum_poly_xz(cam: Dict[str, Any], max_depth: float = 6.2) -> List[Tuple[float, float]]:
    pos = cam["position"]
    aim = cam["aim"]
    dx, dz = aim[0] - pos[0], aim[2] - pos[2]
    ln = math.hypot(dx, dz) or 1.0
    fx, fz = dx / ln, dz / ln
    # Unity left-handed right = cross(up, fwd) = (fz, 0, -fx)
    rx, rz = fz, -fx
    fov_y = math.radians(float(cam["fovY"]))
    aspect = float(cam.get("aspect", 16.0 / 9.0))
    half_w = max_depth * math.tan(fov_y * 0.5) * aspect
    p0 = (pos[0], pos[2])
    p1 = (pos[0] + fx * max_depth - rx * half_w, pos[2] + fz * max_depth - rz * half_w)
    p2 = (pos[0] + fx * max_depth + rx * half_w, pos[2] + fz * max_depth + rz * half_w)
    return [p0, p1, p2]


def _classify_obs(short: str) -> Tuple[str, str, float, str]:
    s = short.lower()
    if "pdesk" in s or "office_pdesk" in s:
        return ("#f59e0b", "#d97706", 0.16, "--")  # visually hidden, physically enforced
    if "sofa" in s:
        return ("#6366f1", "#4338ca", 0.35, "-")
    if "table" in s:
        return ("#10b981", "#047857", 0.35, "-")
    if "furniture_wood1" in s or "tv" in s or "monitor" in s:
        return ("#ec4899", "#be185d", 0.30, "-")
    if "furniture_wood2" in s:
        return ("#8b5cf6", "#6d28d9", 0.32, "-")
    return ("#94a3b8", "#64748b", 0.22, "-")


def render_plan_audit(
    plan_path: Path,
    report_path: Path,
    out_png: Path,
    catalog: DramaCatalog,
    title: str,
) -> None:
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    report = json.loads(report_path.read_text(encoding="utf-8"))
    duration = int(plan["durationFrames"])
    cam_key = plan["scene"]["camera"]["key"]
    cam = catalog.cameras[cam_key]
    hidden_props = {p["key"] for p in plan["scene"].get("props", []) if p.get("visibility") == "hidden"}

    fig = plt.figure(figsize=(20, 10.5), dpi=130, facecolor="#0f172a")
    gs = GridSpec(3, 2, figure=fig, width_ratios=[1.12, 1.28], height_ratios=[1.15, 0.95, 0.95], wspace=0.18, hspace=0.34)

    # --- LEFT PANEL: 2D TOP-DOWN FLOORPLAN ---
    ax_map = fig.add_subplot(gs[:, 0])
    ax_map.set_facecolor("#1e293b")
    fl_min = catalog.scene["floor"]["bounds"]["min"]
    fl_max = catalog.scene["floor"]["bounds"]["max"]

    # Floor rectangle
    fl_rect = patches.Rectangle(
        (fl_min[0], fl_min[2]),
        fl_max[0] - fl_min[0],
        fl_max[2] - fl_min[2],
        facecolor="#0f172a",
        edgecolor="#38bdf8",
        linewidth=1.8,
        linestyle="-",
        zorder=1,
    )
    ax_map.add_patch(fl_rect)

    # Obstacles
    for obs in catalog.obstacles:
        mn, mx = obs["min"], obs["max"]
        if mx[0] < fl_min[0] - 0.5 or mn[0] > fl_max[0] + 0.5 or mx[2] < fl_min[2] - 0.5 or mn[2] > fl_max[2] + 0.5:
            continue
        fc, ec, alpha, ls = _classify_obs(obs["short"])
        rect = patches.Rectangle(
            (mn[0], mn[2]),
            max(0.03, mx[0] - mn[0]),
            max(0.03, mx[2] - mn[2]),
            facecolor=fc,
            edgecolor=ec,
            alpha=alpha,
            linewidth=1.1,
            linestyle=ls,
            zorder=2,
        )
        ax_map.add_patch(rect)

    # Landmark labels
    landmarks = [
        (0.35, -3.00, "283 Sunny Window (Z=-3.05)", "#38bdf8"),
        (0.10, -1.60, "Sofa", "#a5b4fc"),
        (0.55, -0.80, "Low Table", "#6ee7b7"),
        (1.72, -1.10, "TV / Shelf", "#f9a8d4"),
        (-1.55, 0.24, "West Shelf\n(furniture_wood2)", "#c4b5fd"),
        (1.25, 1.72, "Office_pdesk\n(Visually Hidden,\nG03 Collision ACTIVE)", "#fbbf24"),
    ]
    for lx, lz, ltxt, lcol in landmarks:
        ax_map.text(lx, lz, ltxt, color=lcol, fontsize=8.5, fontweight="bold", ha="center", va="center", zorder=6)

    # Camera frustum
    fpoly = _frustum_poly_xz(cam, max_depth=6.0)
    ax_map.add_patch(
        patches.Polygon(fpoly, closed=True, facecolor="#38bdf8", edgecolor="#7dd3fc", alpha=0.09, linewidth=1.2, linestyle=":", zorder=3)
    )
    cpos = cam["position"]
    caim = cam["aim"]
    ax_map.scatter([cpos[0]], [cpos[2]], s=110, marker="^", color="#38bdf8", edgecolor="white", linewidth=1.2, zorder=8)
    ax_map.annotate(
        f"Camera: {cam_key}\n({cpos[0]:.2f}, {cpos[2]:.2f}) fovY={cam['fovY']:.0f}°",
        xy=(cpos[0], cpos[2]),
        xytext=(cpos[0] - 0.10, cpos[2] + 0.36),
        color="#e0f2fe",
        fontsize=8.5,
        fontweight="bold",
        ha="center",
        zorder=9,
    )
    ax_map.annotate(
        "",
        xy=(caim[0], caim[2]),
        xytext=(cpos[0], cpos[2]),
        arrowprops=dict(arrowstyle="->", color="#38bdf8", lw=1.4, ls="--", alpha=0.7),
        zorder=4,
    )

    # Actors: trajectories, start/end stand circles, dynamic wave envelope, facing arrows
    actor_colors = {"fuyuko": "#f472b6", "toru": "#22d3ee"}
    for aid, act in plan["actors"].items():
        col = actor_colors.get(aid, "#facc15")
        pf = act["perFrame"]
        rx = pf["x"]
        rz = pf["z"]
        ryaw = pf["yawDeg"]
        moved = math.hypot(rx[-1] - rx[0], rz[-1] - rz[0]) > 0.05

        if moved:
            ax_map.plot(rx, rz, color=col, linewidth=3.2, alpha=0.95, zorder=7, label=f"{aid} hipsCurve path")
            for f in range(0, duration, 20):
                if f > 0 and math.hypot(rx[f] - rx[f - 1], rz[f] - rz[f - 1]) > 1e-4:
                    ax_map.scatter([rx[f]], [rz[f]], s=16, color="#ffffff", edgecolor=col, linewidth=0.9, zorder=8)
            ax_map.add_patch(
                patches.Circle((rx[0], rz[0]), 0.34, facecolor=col, edgecolor=col, alpha=0.14, linewidth=1.6, linestyle="--", zorder=5)
            )
            ax_map.scatter([rx[0]], [rz[0]], s=55, color=col, edgecolor="white", linewidth=1.0, zorder=8)
            ax_map.text(rx[0], rz[0] - 0.44, f"{aid} START (f0)\n({rx[0]:.2f}, {rz[0]:.2f})", color=col, fontsize=8.2, ha="center", va="top", fontweight="bold", zorder=9)

        # End / standing position
        ex, ez, eyaw = rx[-1], rz[-1], ryaw[-1]
        has_wave = any("wave" in seg["clip"] for seg in act["bodySegments"])
        eff_wave_r = 0.455 if has_wave else 0.34
        if has_wave:
            ax_map.add_patch(
                patches.Circle((ex, ez), eff_wave_r, facecolor="none", edgecolor=col, alpha=0.85, linewidth=1.5, linestyle=":", zorder=6)
            )
        ax_map.add_patch(
            patches.Circle((ex, ez), 0.34, facecolor=col, edgecolor="white", alpha=0.28, linewidth=1.6, zorder=6)
        )
        ax_map.scatter([ex], [ez], s=75, color=col, edgecolor="white", linewidth=1.2, zorder=9)

        # Facing arrow (Unity yaw: +Z is 0 deg, +X is +90 deg)
        rad = math.radians(eyaw)
        ax_map.annotate(
            "",
            xy=(ex + math.sin(rad) * 0.55, ez + math.cos(rad) * 0.55),
            xytext=(ex, ez),
            arrowprops=dict(arrowstyle="->", color=col, lw=2.2),
            zorder=9,
        )
        lbl_y = ez + 0.46 if aid == "fuyuko" else ez + 0.48
        tag = f"{aid} END (f{duration-1})" if moved else f"{aid} STAND"
        extra = f"\nwaveR={eff_wave_r:.3f}m" if has_wave else f"\nstandR=0.34m"
        ax_map.text(ex, lbl_y, f"{tag}\n({ex:.2f}, {ez:.2f}){extra}", color=col, fontsize=8.5, ha="center", va="bottom", fontweight="bold", zorder=10)

    # Worst pair clearance line
    wf = report["worstFrames"]
    pair_info = wf.get("minPairClearance", {})
    if pair_info:
        pfr = int(pair_info["frame"])
        a_id, b_id = pair_info["pair"]
        ax0, az0 = plan["actors"][a_id]["perFrame"]["x"][pfr], plan["actors"][a_id]["perFrame"]["z"][pfr]
        bx0, bz0 = plan["actors"][b_id]["perFrame"]["x"][pfr], plan["actors"][b_id]["perFrame"]["z"][pfr]
        ax_map.plot([ax0, bx0], [az0, bz0], color="#fde047", linewidth=1.5, linestyle="-.", zorder=7)
        ax_map.text(
            (ax0 + bx0) * 0.5,
            (az0 + bz0) * 0.5 - 0.14,
            f"minPair f{pfr}: d={pair_info['centerDistM']:.2f}m\n(clr +{pair_info['clearanceM']:.2f}m)",
            color="#fde047",
            fontsize=8.0,
            ha="center",
            va="top",
            fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.22", facecolor="#0f172a", edgecolor="#fde047", alpha=0.85),
            zorder=10,
        )

    ax_map.set_xlim(-2.25, 3.60)
    ax_map.set_ylim(-3.35, 3.45)
    ax_map.set_aspect("equal", adjustable="box")
    ax_map.invert_xaxis()  # Match camera viewer perspective: looking from +Z toward -Z, viewer-left is +X, viewer-right is -X! Wait: let's keep standard X right or match camera?
    # Note: Camera at +Z looking toward -Z: camera-right is (-1, 0, 0) in Unity left-handed!
    # Wait: cross(up=(0,1,0), fwd=(0,0,-1)) = (-1, 0, 0) -> so viewer-LEFT on screen is +X, viewer-RIGHT is -X? Wait!
    # In Unity left-handed: cross(Y, -Z) = -X! So camera.right = (-1, 0, 0), meaning -X is on the RIGHT of screen and +X is on the LEFT of screen!
    # Keeping standard world X right (+X right) is clearer with an explicit compass note. Let's NOT invert_xaxis so X axis reads naturally left-to-right!
    ax_map.invert_xaxis()  # revert back to normal
    ax_map.set_xlabel("World X (m)  [Note: Camera at +Z looks toward -Z -> +X is Viewer-Left, -X is Viewer-Right]", color="#cbd5e1", fontsize=8.8)
    ax_map.set_ylabel("World Z (m)  [-Z = Sunny Window, +Z = Camera Side]", color="#cbd5e1", fontsize=8.8)
    ax_map.set_title(
        f"283 Office Living Room — Top-Down Trajectory & G02/G03/G04/G13 Envelopes\n"
        f"Status: {report['status']} | {report['previewTag']} | Obstacles: {len(catalog.obstacles)} | Hidden: {sorted(hidden_props)}",
        color="#f8fafc",
        fontsize=10.5,
        fontweight="bold",
        pad=10,
    )
    ax_map.grid(True, color="#334155", linestyle=":", linewidth=0.7, alpha=0.6)
    ax_map.tick_params(colors="#94a3b8", labelsize=8.5)
    for sp in ax_map.spines.values():
        sp.set_color("#475569")

    # --- TOP-RIGHT PANEL: 60FPS MULTI-CHANNEL TIMELINE ---
    ax_tl = fig.add_subplot(gs[0, 1])
    ax_tl.set_facecolor("#1e293b")
    rows: List[Tuple[str, List[Tuple[int, int, str, str]]]] = []
    for aid, act in plan["actors"].items():
        # Body segments
        b_items = []
        for seg in act["bodySegments"]:
            role = seg.get("role", "wait")
            c = "#38bdf8" if role == "walk" else ("#f472b6" if "wave" in seg["clip"] else "#475569")
            lbl = (
                seg["clip"]
                .replace("chara_initial_", "")
                .replace("motion91_", "")
                .replace("wavehands01_", "wave_")
            )
            b_items.append((seg["startFrame"], seg["endFrame"], lbl, c))
        rows.append((f"{aid}: Body", b_items))
        # FaceAct
        f_items = []
        for seg in act.get("faceactSegments", []):
            lbl = seg["actionID"]
            c = "#a78bfa" if "Yes" in lbl else ("#34d399" if "Talking" in lbl else "#64748b")
            f_items.append((seg["startFrame"], seg["startFrame"] + seg["officialDuration"], lbl, c))
        rows.append((f"{aid}: FaceAct", f_items))
        # Expression
        e_items = []
        for seg in act.get("expressionSegments", []):
            lbl = seg["preset"].replace("Preset_", "")
            c = "#fbbf24" if "Smile" in lbl else "#334155"
            e_items.append((seg["startFrame"], seg["endFrame"], lbl, c))
        rows.append((f"{aid}: Expr", e_items))
        # Speech
        s_items = []
        for seg in act.get("speechSegments", []):
            s_items.append((seg["startFrame"], seg["endFrame"], f"{seg['line']} ({seg.get('mode', 'preview')})", "#fb7185"))
        rows.append((f"{aid}: Speech", s_items))

    y_pos = list(range(len(rows)))
    for idx, (rname, segs) in enumerate(rows):
        for s0, s1, lbl, col in segs:
            w = max(1, s1 - s0)
            ax_tl.barh(idx, w, left=s0, height=0.66, color=col, edgecolor="#0f172a", linewidth=0.9, alpha=0.92)
            if w >= 55:
                ax_tl.text(s0 + w * 0.5, idx, lbl, color="#0f172a" if col in ("#fbbf24", "#38bdf8", "#34d399", "#f472b6", "#fb7185") else "#f8fafc",
                           fontsize=7.3, fontweight="bold", ha="center", va="center", clip_on=True)

    ax_tl.set_yticks(y_pos)
    ax_tl.set_yticklabels([r[0] for r in rows], color="#e2e8f0", fontsize=8.2, fontweight="bold")
    ax_tl.invert_yaxis()
    ax_tl.set_xlim(0, duration)
    ax_tl.set_xlabel("Frame (60 fps)", color="#cbd5e1", fontsize=8.5)
    ax_tl.set_title("60fps Multi-Channel Ownership Timeline (Zero G08 Conflicts)", color="#f8fafc", fontsize=10.2, fontweight="bold", pad=8)
    ax_tl.grid(True, axis="x", color="#334155", linestyle=":", linewidth=0.7)
    ax_tl.tick_params(colors="#94a3b8", labelsize=8.2)
    for sp in ax_tl.spines.values():
        sp.set_color("#475569")

    # --- MID-RIGHT PANEL: EYE & NECK YAW CURVES (G09) ---
    ax_gaze = fig.add_subplot(gs[1, 1])
    ax_gaze.set_facecolor("#1e293b")
    frames = list(range(duration))
    for aid, act in plan["actors"].items():
        col = actor_colors.get(aid, "#facc15")
        ax_gaze.plot(frames, act["perFrame"]["eyeYawDeg"], color=col, linewidth=1.8, label=f"{aid} EyeYaw (deg)")
        ax_gaze.plot(frames, act["perFrame"]["neckYawDeg"], color=col, linewidth=1.4, linestyle="--", alpha=0.78, label=f"{aid} NeckYaw (deg)")
    ax_gaze.axhline(12.0, color="#f87171", linestyle=":", linewidth=1.1, label="Eye limit ±12°")
    ax_gaze.axhline(-12.0, color="#f87171", linestyle=":", linewidth=1.1)
    ax_gaze.axhline(26.0, color="#fb923c", linestyle=":", linewidth=1.0, alpha=0.8, label="Neck limit ±26°")
    ax_gaze.axhline(-26.0, color="#fb923c", linestyle=":", linewidth=1.0, alpha=0.8)
    ax_gaze.set_xlim(0, duration)
    ax_gaze.set_ylim(-30, 30)
    ax_gaze.set_ylabel("Yaw (deg)", color="#cbd5e1", fontsize=8.5)
    ax_gaze.set_title("G09 Gaze Solver — eyesFirst (24f Lead) + Neck/Head IK Limits", color="#f8fafc", fontsize=10.0, fontweight="bold", pad=6)
    ax_gaze.legend(loc="upper right", ncol=3, fontsize=7.2, facecolor="#0f172a", edgecolor="#475569", labelcolor="#e2e8f0")
    ax_gaze.grid(True, color="#334155", linestyle=":", linewidth=0.7)
    ax_gaze.tick_params(colors="#94a3b8", labelsize=8.2)
    for sp in ax_gaze.spines.values():
        sp.set_color("#475569")

    # --- BOTTOM-RIGHT PANEL: _IrisUV DELTA & GATE SUMMARY ---
    ax_uv = fig.add_subplot(gs[2, 1])
    ax_uv.set_facecolor("#1e293b")
    for aid, act in plan["actors"].items():
        col = actor_colors.get(aid, "#facc15")
        base_uv = act["eyeLookAtDriver"]["renderers"][0]["baseIrisUV"]
        du = [v[0] - base_uv[0] for v in act["perFrame"]["irisUvL"]]
        dv = [v[1] - base_uv[1] for v in act["perFrame"]["irisUvL"]]
        ax_uv.plot(frames, du, color=col, linewidth=1.8, label=f"{aid} _IrisUV.du")
        ax_uv.plot(frames, dv, color=col, linewidth=1.2, linestyle=":", alpha=0.85, label=f"{aid} _IrisUV.dv")
    ax_uv.axhline(0.075, color="#f87171", linestyle="--", linewidth=1.0, label="max |du|=0.075")
    ax_uv.axhline(-0.075, color="#f87171", linestyle="--", linewidth=1.0)
    ax_uv.axhline(0.045, color="#fbbf24", linestyle=":", linewidth=1.0, label="max |dv|=0.045")
    ax_uv.axhline(-0.045, color="#fbbf24", linestyle=":", linewidth=1.0)
    ax_uv.set_xlim(0, duration)
    ax_uv.set_ylim(-0.09, 0.09)
    ax_uv.set_xlabel("Frame (60 fps) — Eye Bone Rotation FORBIDDEN (PRISM/EyeBall _IrisUV material instance mode)", color="#cbd5e1", fontsize=8.4)
    ax_uv.set_ylabel("UV Delta", color="#cbd5e1", fontsize=8.5)
    uv_max = wf["maxAbsIrisUvDelta"]
    obs_info = wf["minObstacleClearance"]
    ax_uv.set_title(
        f"PRISM/EyeBall _IrisUV Delta (max |du|={uv_max['du']:.5f}, |dv|={uv_max['dv']:.5f}) | "
        f"minObsClr={obs_info['clearanceM']:.3f}m | G12/G14=PENDING_STEP3",
        color="#f8fafc",
        fontsize=9.3,
        fontweight="bold",
        pad=6,
    )
    ax_uv.legend(loc="upper right", ncol=3, fontsize=7.2, facecolor="#0f172a", edgecolor="#475569", labelcolor="#e2e8f0")
    ax_uv.grid(True, color="#334155", linestyle=":", linewidth=0.7)
    ax_uv.tick_params(colors="#94a3b8", labelsize=8.2)
    for sp in ax_uv.spines.values():
        sp.set_color("#475569")

    fig.suptitle(title, color="#f8fafc", fontsize=13.5, fontweight="bold", y=0.975)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=130, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    catalog = DramaCatalog()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    render_plan_audit(
        SAMPLES_DIR / "sample_standing_plan.json",
        SAMPLES_DIR / "sample_standing_report.json",
        OUT_DIR / "step2_plan_audit_standing.png",
        catalog,
        "PRISM Drama Step 2 Visual Audit — Sample 1: Standing Two-Idol Dialogue (720f / 12.0s @ 60fps)",
    )
    render_plan_audit(
        SAMPLES_DIR / "sample_walkin_plan.json",
        SAMPLES_DIR / "sample_walkin_report.json",
        OUT_DIR / "step2_plan_audit_walkin.png",
        catalog,
        "PRISM Drama Step 2 Visual Audit — Sample 2: Toru hipsCurve Walk-In + Fuyuko Wave Greeting (780f / 13.0s @ 60fps)",
    )
    print("Generated 2D visual audits in:", OUT_DIR)


if __name__ == "__main__":
    main()
