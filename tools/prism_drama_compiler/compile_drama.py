"""PrismDramaScript -> CompiledDramaPlan deterministic 60fps compiler."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from prism_drama_compiler.catalog_loader import (
        DEFAULT_CATALOG_DIR,
        DEFAULT_SCHEMA_PATH,
        DramaCatalog,
        eval_unity_curve,
        sha256_json,
    )
    from prism_drama_compiler.validator import run_static_gates
else:
    from .catalog_loader import DEFAULT_CATALOG_DIR, DEFAULT_SCHEMA_PATH, DramaCatalog, eval_unity_curve, sha256_json
    from .validator import run_static_gates

COMPILER_VERSION = "prism-drama-compiler-1.0.0"
POLICY_VERSION = "prism-policy-v1.0-irisuv"
ID_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]{0,95}$")
FACEACT_ALIASES = {
    "reaction_nod": "00_Yes",
    "reaction_nod_double": "00_YesYes",
    "reaction_shake": "00_DenialShort",
}


def _clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge1 <= edge0:
        return 1.0 if x >= edge1 else 0.0
    t = _clamp((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _wrap_deg(deg: float) -> float:
    return ((deg + 180.0) % 360.0) - 180.0


def _lerp_angle_deg(a: float, b: float, t: float) -> float:
    return a + _wrap_deg(b - a) * _clamp(t, 0.0, 1.0)


def _rotate_xz(x: float, z: float, yaw_deg: float) -> Tuple[float, float]:
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    # Unity Y-up left-handed: +yaw rotates +Z toward +X => x' = x*cos + z*sin, z' = -x*sin + z*cos
    return x * c + z * s, -x * s + z * c


def normalize_script(raw_script: Dict[str, Any]) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """Validate structural schema (Draft 2020-12 rules) and populate explicit defaults."""
    errors: List[Dict[str, Any]] = []

    def err(path: str, msg: str) -> None:
        errors.append({"gate": "G01", "path": path, "message": msg})

    if not isinstance(raw_script, dict):
        return {}, [{"gate": "G01", "path": "$", "message": "Root script must be a JSON object"}]

    script = copy.deepcopy(raw_script)
    allowed_top = {"version", "catalog", "duration", "seed", "speechMode", "scene", "cast", "tracks"}
    for k in script:
        if k not in allowed_top:
            err(f"$.{k}", f"Unknown top-level property '{k}'")
    for req in ("version", "catalog", "duration", "scene", "cast", "tracks"):
        if req not in script:
            err(f"$.{req}", f"Missing required property '{req}'")

    if script.get("version") != "1.0":
        err("$.version", f"version must be '1.0', got {script.get('version')!r}")
    if not isinstance(script.get("catalog"), str) or not ID_RE.match(script["catalog"]):
        err("$.catalog", "Invalid catalog identifier")
    dur = script.get("duration")
    if not isinstance(dur, int) or isinstance(dur, bool) or dur < 1:
        err("$.duration", "duration must be a positive integer (60Hz frames)")
        dur = 1

    seed = script.setdefault("seed", 0)
    if not isinstance(seed, int) or isinstance(seed, bool) or not (0 <= seed <= 2147483647):
        err("$.seed", "seed must be an integer in [0, 2147483647]")

    speech_mode = script.setdefault("speechMode", "audioAligned")
    if speech_mode not in ("audioAligned", "previewCadence"):
        err("$.speechMode", f"Invalid speechMode '{speech_mode}'")

    # Scene
    scene = script.get("scene")
    if not isinstance(scene, dict):
        err("$.scene", "scene must be an object")
    else:
        for k in scene:
            if k not in {"id", "time", "light", "camera", "props"}:
                err(f"$.scene.{k}", f"Unknown scene property '{k}'")
        for req in ("id", "time", "light", "camera"):
            if req not in scene:
                err(f"$.scene.{req}", f"Missing scene.{req}")
        if scene.get("time") not in ("morning", "day", "dusk", "night"):
            err("$.scene.time", f"Invalid scene.time {scene.get('time')!r}")
        cam = scene.get("camera")
        if not isinstance(cam, dict) or cam.get("mode") not in ("anchor", "rail") or not isinstance(cam.get("key"), str):
            err("$.scene.camera", "scene.camera requires mode in {anchor, rail} and string key")
        props = scene.setdefault("props", [])
        if not isinstance(props, list):
            err("$.scene.props", "scene.props must be an array")
        else:
            for i, p in enumerate(props):
                if not isinstance(p, dict) or set(p.keys()) != {"key", "visibility"} or p.get("visibility") not in ("visible", "hidden"):
                    err(f"$.scene.props[{i}]", "Each prop needs exact keys {key, visibility in {visible,hidden}}")

    # Cast
    cast = script.get("cast")
    if not isinstance(cast, list) or len(cast) < 1:
        err("$.cast", "cast must be a non-empty array")
    else:
        for i, a in enumerate(cast):
            if not isinstance(a, dict):
                err(f"$.cast[{i}]", "Actor entry must be an object")
                continue
            if set(a.keys()) != {"id", "character", "costume", "anchor", "facing"}:
                err(f"$.cast[{i}]", "Actor must have exact keys {id, character, costume, anchor, facing}")
            for fld in ("id", "character", "costume", "anchor", "facing"):
                if not isinstance(a.get(fld), str) or not ID_RE.match(a[fld]):
                    err(f"$.cast[{i}].{fld}", f"Invalid identifier for {fld}")

    # Tracks
    tracks = script.get("tracks")
    if not isinstance(tracks, list) or len(tracks) < 1:
        err("$.tracks", "tracks must be a non-empty array")
    else:
        for ti, tr in enumerate(tracks):
            if not isinstance(tr, dict):
                err(f"$.tracks[{ti}]", "Track must be an object")
                continue
            for k in tr:
                if k not in {"actor", "move", "action", "lookAt", "expression", "speech"}:
                    err(f"$.tracks[{ti}].{k}", f"Unknown track property '{k}'")
            if not isinstance(tr.get("actor"), str) or not ID_RE.match(tr["actor"]):
                err(f"$.tracks[{ti}].actor", "Missing or invalid track.actor")
            for sub in ("move", "action", "lookAt", "expression", "speech"):
                arr = tr.setdefault(sub, [])
                if not isinstance(arr, list):
                    err(f"$.tracks[{ti}].{sub}", f"{sub} must be an array")
                    continue
                for ei, ev in enumerate(arr):
                    ep = f"$.tracks[{ti}].{sub}[{ei}]"
                    if not isinstance(ev, dict):
                        err(ep, "Event must be an object")
                        continue
                    s, e = ev.get("start"), ev.get("end")
                    if not (isinstance(s, int) and not isinstance(s, bool) and isinstance(e, int) and not isinstance(e, bool)):
                        err(ep, "start and end must be integers")
                    elif not (0 <= s < e <= dur):
                        err(ep, f"Window [{s},{e}) violates 0 <= start < end <= {dur}")
                    if sub == "move":
                        kind = ev.get("kind")
                        if kind == "walk":
                            if "to" not in ev or not set(ev.keys()).issubset({"start", "end", "kind", "to", "facing"}):
                                err(ep, "walk requires 'to' and optional 'facing' only")
                        elif kind == "turn":
                            if "facing" not in ev or set(ev.keys()) != {"start", "end", "kind", "facing"}:
                                err(ep, "turn requires exact keys {start,end,kind,facing}")
                        elif kind == "hold":
                            if set(ev.keys()) != {"start", "end", "kind"}:
                                err(ep, "hold forbids 'to' and 'facing'")
                        else:
                            err(ep, f"Invalid move.kind {kind!r}")
                    elif sub == "action":
                        if set(ev.keys()) != {"start", "end", "key"}:
                            err(ep, "action requires exact keys {start,end,key}")
                    elif sub == "lookAt":
                        ev.setdefault("follow", "eyesFirst")
                        if not set(ev.keys()).issubset({"start", "end", "target", "follow"}):
                            err(ep, "Unknown property in lookAt")
                        tgt = ev.get("target")
                        if not isinstance(tgt, dict) or set(tgt.keys()) != {"kind", "id"} or tgt.get("kind") not in ("actorEyes", "scenePoint"):
                            err(ep + ".target", "lookAt.target requires kind in {actorEyes,scenePoint} and id")
                        if ev.get("follow") not in ("eyesFirst", "keepFocus"):
                            err(ep + ".follow", "follow must be eyesFirst or keepFocus")
                    elif sub == "expression":
                        if set(ev.keys()) != {"start", "end", "preset"}:
                            err(ep, "expression requires exact keys {start,end,preset}")
                    elif sub == "speech":
                        ev.setdefault("pace", "normal")
                        if not set(ev.keys()).issubset({"start", "end", "line", "text", "pace"}):
                            err(ep, "Unknown property in speech")
                        txt = ev.get("text")
                        if not isinstance(txt, str) or not txt.strip():
                            err(ep + ".text", "speech.text must be non-empty non-whitespace")
                        if ev.get("pace") not in ("slow", "normal", "brisk"):
                            err(ep + ".pace", "speech.pace must be slow/normal/brisk")
                # Deterministic sort by start frame
                arr.sort(key=lambda x: (x.get("start", 0), x.get("end", 0)))

    return script, errors


def _generate_preview_vowels(text: str, length_frames: int, pace: str, seed: int) -> List[List[float]]:
    """Generate deterministic non-periodic syllable + punctuation pause A/I/U/E/O envelope."""
    if length_frames <= 0:
        return []
    pace_mult = {"slow": 1.25, "normal": 1.0, "brisk": 0.78}[pace]
    # Build character-level syllable & pause weights
    tokens: List[Tuple[str, float]] = []
    pause_chars = set("。、，！？,.!?…—〜\n ")
    vowel_cycle = ["A", "I", "U", "E", "O"]
    for idx, ch in enumerate(text):
        if ch in pause_chars:
            tokens.append(("PAUSE", 0.95 * pace_mult))
        else:
            h = (ord(ch) + idx * 17 + seed) % 5
            tokens.append((vowel_cycle[h], 0.55 * pace_mult))
    total_w = sum(w for _, w in tokens) or 1.0
    # Leave clean 2-frame zero lead-in and 3-frame zero tail so end frame is guaranteed closed
    active_len = max(1, length_frames - 5)
    out: List[List[float]] = [[0.0, 0.0, 0.0, 0.0, 0.0] for _ in range(length_frames)]
    cur_t = 2.0
    for tok, w in tokens:
        seg_len = (w / total_w) * active_len
        f0 = int(round(cur_t))
        f1 = min(length_frames - 2, max(f0 + 1, int(round(cur_t + seg_len))))
        cur_t += seg_len
        if tok == "PAUSE":
            continue
        v_idx = vowel_cycle.index(tok)
        sec_idx = (v_idx + 2) % 5
        span = max(1, f1 - f0)
        for f in range(f0, f1):
            u = (f - f0 + 0.5) / span
            # Smooth bell curve per syllable (non-periodic across varying syllable durations & pauses)
            env = math.sin(u * math.pi) ** 1.25
            peak = 0.62 if v_idx in (0, 4) else 0.48
            out[f][v_idx] = round(peak * env, 4)
            out[f][sec_idx] = round(0.14 * env, 4)
    out[0] = [0.0, 0.0, 0.0, 0.0, 0.0]
    out[-1] = [0.0, 0.0, 0.0, 0.0, 0.0]
    return out


def _select_walk_clip(catalog: DramaCatalog, character: str, dist_m: float, window_frames: int) -> Tuple[Optional[str], int, float]:
    """Select an official hipsCurve walk clip whose real tail segment matches target distance cleanly."""
    # Prefer motion91_walkstop for ~1.5m walks, else chara_initial_walk_frontstop01 (4.0m) tail slice
    candidates = ["motion91_walkstop", "chara_initial_walk_frontstop01"]
    best_clip = None
    best_offset = 0
    best_err = 1e9
    for cname in candidates:
        rm = catalog.get_clip_rig(cname, character)
        if not rm or rm["rootMotion"]["source"] != "hipsCurve":
            continue
        trace = catalog.get_trace(cname, character)
        end_x, end_z = trace[-1][1], trace[-1][2]
        n = len(trace) - 1  # frames 0..n
        if window_frames > n:
            # Allow starting from frame 0 if clip is slightly shorter than window (remaining frames wait)
            pass
        # Search starting frame f_start such that remaining distance == dist_m and remaining frames <= window_frames
        for f_start in range(0, n):
            rem_frames = n - f_start
            if rem_frames > window_frames:
                continue
            dx = end_x - trace[f_start][1]
            dz = end_z - trace[f_start][2]
            seg_dist = math.hypot(dx, dz)
            err = abs(seg_dist - dist_m) + 0.002 * abs(rem_frames - window_frames)
            if err < best_err:
                best_err = err
                best_clip = cname
                best_offset = f_start
    return best_clip, best_offset, best_err


def compile_drama_script(
    raw_script: Dict[str, Any],
    catalog: DramaCatalog,
    audio_alignments: Optional[Dict[str, Dict[str, Any]]] = None,
    allow_expression_overrides: Optional[set[str]] = None,
    custom_anchors: Optional[Dict[str, Dict[str, Any]]] = None,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Compile a PrismDramaScript into CompiledDramaPlan + full G01-G14 gate_report."""
    script, schema_errors = normalize_script(raw_script)
    script_digest = sha256_json(script)
    allow_overrides = set(allow_expression_overrides or set())
    anchors_map = dict(catalog.anchors)
    if custom_anchors:
        anchors_map.update(custom_anchors)

    if schema_errors:
        report = {
            "status": "BLOCKED",
            "previewTag": "PREVIEW_UNALIGNED" if script.get("speechMode") == "previewCadence" else None,
            "compilerVersion": COMPILER_VERSION,
            "policyVersion": POLICY_VERSION,
            "jointCatalogSnapshot": catalog.joint_snapshot,
            "scriptDigest": script_digest,
            "gates": {f"G{i:02d}": {"status": "SKIPPED", "issues": []} for i in range(1, 15)},
            "autoRepairs": [],
            "worstFrames": {},
        }
        report["gates"]["G01"] = {"status": "BLOCKED", "issues": schema_errors}
        return {}, report

    duration: int = script["duration"]
    seed: int = script["seed"]
    speech_mode: str = script["speechMode"]
    ground_y = float(catalog.scene["floor"]["bounds"]["max"][1])
    cast_by_id: Dict[str, Dict[str, Any]] = {a["id"]: a for a in script["cast"]}
    tracks_by_actor: Dict[str, Dict[str, Any]] = {t["actor"]: t for t in script["tracks"]}

    compile_issues: List[Dict[str, Any]] = []
    auto_repairs: List[Dict[str, Any]] = []

    # Initial actor positions map for resolving "toward_<actor>" facings
    init_pos_xz: Dict[str, Tuple[float, float]] = {}
    for a in script["cast"]:
        anc = anchors_map.get(a["anchor"])
        if anc:
            init_pos_xz[a["id"]] = (float(anc["feet"][0]), float(anc["feet"][2]))

    # Compile per-actor body/move/action segments & 60fps sampled poses first
    compiled_actors: Dict[str, Dict[str, Any]] = {}
    for actor_def in script["cast"]:
        aid = actor_def["id"]
        ch = actor_def["character"]
        costume = actor_def["costume"]
        rig = catalog.get_rig(ch, costume)
        anc = anchors_map.get(actor_def["anchor"])
        if not rig:
            compile_issues.append({"gate": "G01", "actor": aid, "message": f"Uncertified rig character={ch}, costume={costume}"})
            continue
        if not anc:
            compile_issues.append({"gate": "G01", "actor": aid, "message": f"Unknown initial anchor '{actor_def['anchor']}'"})
            continue

        cur_x, cur_y, cur_z = float(anc["feet"][0]), float(anc["feet"][1]), float(anc["feet"][2])
        # Resolve facing using anchors_map (temporarily inject custom anchors if present)
        saved_anchors = catalog.anchors
        catalog.anchors = anchors_map
        init_yaw = catalog.resolve_facing_yaw_deg(actor_def["anchor"], actor_def["facing"], init_pos_xz)
        catalog.anchors = saved_anchors
        if init_yaw is None:
            compile_issues.append({"gate": "G01", "actor": aid, "message": f"Invalid initial facing '{actor_def['facing']}'"})
            init_yaw = 0.0
        else:
            # Stage open-up (V-shaped 3/4 cheat to camera): avoid ±90° pure profile on mutual dialogue marks
            cam_cfg = catalog.cameras.get(script["scene"]["camera"]["key"])
            if cam_cfg and actor_def["facing"].startswith("toward_") and actor_def["facing"] != "toward_camera":
                cpos = cam_cfg["position"]
                cam_yaw = math.degrees(math.atan2(cpos[0] - cur_x, cpos[2] - cur_z))
                delta_cam = _wrap_deg(cam_yaw - init_yaw)
                if 65.0 <= abs(delta_cam) <= 120.0:
                    # Compensate motion20_wait_a_lp natural leftward pelvis stance when Toru stands on stage-left (+X)
                    base_open = 33.0 if (ch == "20" and delta_cam > 0) else 22.0
                    open_deg = base_open if delta_cam >= 0 else -base_open
                    init_yaw = _wrap_deg(init_yaw + open_deg)

        tr = tracks_by_actor.get(aid) or {"move": [], "action": [], "lookAt": [], "expression": [], "speech": []}
        default_wait = "motion20_wait_a_lp" if ch == "20" else "chara_initial_wait06_lp"
        wait_trace = catalog.get_trace(default_wait, ch)
        eye_height_m = float(rig["eyes"][0]["positionM"][1]) if rig.get("eyes") else 1.42

        # Per-frame channel ownership & kinematic arrays
        ownership: List[Dict[str, List[str]]] = [
            {"root": [], "body": [], "neck": [], "eye": [], "eyelids": [], "brows": [], "mouth": []}
            for _ in range(duration)
        ]
        frames_x = [cur_x] * duration
        frames_z = [cur_z] * duration
        frames_yaw = [init_yaw] * duration
        frames_pelvis_reach = [float(wait_trace[0][8])] * duration
        frames_sole_l = [float(wait_trace[0][9])] * duration
        frames_sole_r = [float(wait_trace[0][10])] * duration
        frames_foot_drift = [0.0] * duration

        body_segments: List[Dict[str, Any]] = []
        faceact_segments: List[Dict[str, Any]] = []

        # --- Layer 1A: Move track (walk / turn / hold) ---
        pos_x, pos_z, yaw_deg = cur_x, cur_z, init_yaw
        cur_anchor_key = actor_def["anchor"]
        move_cursor = 0
        for mv in tr["move"]:
            ms, me, kind = mv["start"], mv["end"], mv["kind"]
            # Fill gap before mv with planted hold
            for f in range(move_cursor, ms):
                frames_x[f], frames_z[f], frames_yaw[f] = pos_x, pos_z, yaw_deg
            if kind == "hold":
                for f in range(ms, me):
                    frames_x[f], frames_z[f], frames_yaw[f] = pos_x, pos_z, yaw_deg
                    ownership[f]["root"].append(f"move:hold[{ms},{me})")
            elif kind == "walk":
                dst_anc = anchors_map.get(mv["to"])
                if not dst_anc:
                    compile_issues.append({"gate": "G01", "actor": aid, "frame": ms, "message": f"Unknown walk target anchor '{mv['to']}'"})
                    continue
                tx, tz = float(dst_anc["feet"][0]), float(dst_anc["feet"][2])
                dx_w, dz_w = tx - pos_x, tz - pos_z
                dist_m = math.hypot(dx_w, dz_w)
                if dist_m < 0.05:
                    compile_issues.append({"gate": "G05", "actor": aid, "frame": ms, "message": f"Walk distance {dist_m:.3f}m too short; use hold/turn instead"})
                    continue
                walk_heading = math.degrees(math.atan2(dx_w, dz_w))
                w_clip, f_start, dist_err = _select_walk_clip(catalog, ch, dist_m, me - ms)
                if not w_clip or dist_err > 0.18:
                    compile_issues.append({
                        "gate": "G05", "actor": aid, "frame": ms,
                        "message": f"No certified hipsCurve walk clip matches distance={dist_m:.3f}m within window={me - ms}f (best err={dist_err:.3f}m)"
                    })
                    # Still fill straight-line diagnostic trajectory so G03 can report any collision
                    for f in range(ms, me):
                        u = (f - ms) / max(1, me - ms - 1)
                        frames_x[f] = pos_x + dx_w * u
                        frames_z[f] = pos_z + dz_w * u
                        frames_yaw[f] = walk_heading
                        ownership[f]["root"].append(f"move:walk[{ms},{me})")
                        ownership[f]["body"].append(f"move:walk[{ms},{me})")
                    pos_x, pos_z, yaw_deg = tx, tz, walk_heading
                    cur_anchor_key = mv["to"]
                    move_cursor = me
                    continue

                trace = catalog.get_trace(w_clip, ch)
                end_row = trace[-1]
                n_clip = len(trace) - 1
                rem_frames = n_clip - f_start
                # Anchor clip end exactly at destination (tx, tz) so walk finishes on certified mark
                body_segments.append({
                    "clip": w_clip,
                    "hash": catalog.clips[w_clip]["hash"],
                    "startFrame": ms,
                    "endFrame": ms + rem_frames,
                    "clipOffsetFrame": f_start,
                    "loop": False,
                    "fadeInFrames": 0 if ms == 0 else 10,
                    "transitionFrames": 0 if ms == 0 else 10,
                    "rate": 100,
                    "rootMotionSource": "hipsCurve",
                    "anchorWorldPos": [tx, ground_y, tz],
                    "anchorWorldYawDeg": round(walk_heading, 4),
                    "clipEndLocalHipsXZ": [round(float(end_row[1]), 5), round(float(end_row[2]), 5)],
                    "clipStartLocalYawDeg": round(float(trace[f_start][3]), 4),
                    "role": "walk",
                })
                for f in range(ms, me):
                    k = min(n_clip, f_start + (f - ms))
                    row = trace[k]
                    # Local offset relative to clip end
                    loc_x = row[1] - end_row[1]
                    loc_z = row[2] - end_row[2]
                    wx_off, wz_off = _rotate_xz(loc_x, loc_z, walk_heading)
                    frames_x[f] = tx + wx_off
                    frames_z[f] = tz + wz_off
                    frames_yaw[f] = _wrap_deg(walk_heading + (row[3] - trace[f_start][3]))
                    frames_pelvis_reach[f] = float(row[8])
                    frames_sole_l[f] = float(row[9])
                    frames_sole_r[f] = float(row[10])
                    ownership[f]["root"].append(f"move:walk:{w_clip}[{ms},{me})")
                    ownership[f]["body"].append(f"move:walk:{w_clip}[{ms},{me})")
                # Check if user explicitly requested a different arrival facing beyond tolerance
                if "facing" in mv:
                    catalog.anchors = anchors_map
                    req_yaw = catalog.resolve_facing_yaw_deg(mv["to"], mv["facing"], init_pos_xz)
                    catalog.anchors = saved_anchors
                    if req_yaw is not None and abs(_wrap_deg(req_yaw - frames_yaw[me - 1])) > 18.0:
                        compile_issues.append({
                            "gate": "G05", "actor": aid, "frame": me - 1,
                            "message": f"Arrival facing '{mv['facing']}' ({req_yaw:.1f} deg) differs from walk clip exit ({frames_yaw[me - 1]:.1f} deg); insert explicit official turn instead of root Slerp"
                        })
                pos_x, pos_z, yaw_deg = frames_x[me - 1], frames_z[me - 1], frames_yaw[me - 1]
                cur_anchor_key = mv["to"]
            elif kind == "turn":
                catalog.anchors = anchors_map
                req_yaw = catalog.resolve_facing_yaw_deg(cur_anchor_key, mv["facing"], init_pos_xz)
                catalog.anchors = saved_anchors
                if req_yaw is None:
                    compile_issues.append({"gate": "G01", "actor": aid, "frame": ms, "message": f"Invalid turn facing '{mv['facing']}'"})
                    continue
                delta_yaw = _wrap_deg(req_yaw - yaw_deg)
                turn_key = "motion91_turnr45" if delta_yaw > 0 else "motion91_turnl45"
                turn_clip = turn_key + "_in"
                t_info = catalog.clips.get(turn_clip)
                t_dur = int(t_info["durationFrames60"]) if t_info else 160
                if (me - ms) < t_dur:
                    compile_issues.append({
                        "gate": "G07", "actor": aid, "frame": ms,
                        "message": f"Turn window {me - ms}f < official {turn_clip} duration {t_dur}f"
                    })
                trace = catalog.get_trace(turn_clip, ch)
                body_segments.append({
                    "clip": turn_clip,
                    "hash": catalog.clips[turn_clip]["hash"],
                    "startFrame": ms,
                    "endFrame": min(me, ms + t_dur),
                    "clipOffsetFrame": 0,
                    "loop": False,
                    "fadeInFrames": 12,
                    "rootMotionSource": "hipsCurve",
                    "anchorWorldPos": [pos_x, ground_y, pos_z],
                    "anchorWorldYawDeg": round(yaw_deg, 4),
                    "role": "turn",
                })
                for f in range(ms, me):
                    k = min(len(trace) - 1, f - ms)
                    row = trace[k]
                    wx_off, wz_off = _rotate_xz(row[1] - trace[0][1], row[2] - trace[0][2], yaw_deg)
                    frames_x[f] = pos_x + wx_off
                    frames_z[f] = pos_z + wz_off
                    frames_yaw[f] = _wrap_deg(yaw_deg + row[3])
                    frames_pelvis_reach[f] = float(row[8])
                    frames_sole_l[f] = float(row[9])
                    frames_sole_r[f] = float(row[10])
                    ownership[f]["root"].append(f"move:turn:{turn_clip}[{ms},{me})")
                    ownership[f]["body"].append(f"move:turn:{turn_clip}[{ms},{me})")
                pos_x, pos_z, yaw_deg = frames_x[me - 1], frames_z[me - 1], frames_yaw[me - 1]
            move_cursor = me
        for f in range(move_cursor, duration):
            frames_x[f], frames_z[f], frames_yaw[f] = pos_x, pos_z, yaw_deg

        # --- Layer 1B: Action track (homologous in->lp->out->wait OR faceact) ---
        for act_ev in tr["action"]:
            s, e, akey = act_ev["start"], act_ev["end"], act_ev["key"]
            win = e - s
            fa_id = FACEACT_ALIASES.get(akey, akey)
            if fa_id in catalog.faceacts:
                fa = catalog.faceacts[fa_id]
                fa_dur = int(fa["duration"])
                if win < fa_dur:
                    compile_issues.append({
                        "gate": "G07", "actor": aid, "frame": s,
                        "message": f"faceact '{akey}' ({fa_id}) window {win}f < official duration {fa_dur}f"
                    })
                faceact_segments.append({
                    "actionID": fa_id,
                    "sourceKey": akey,
                    "startFrame": s,
                    "endFrame": e,
                    "officialDuration": fa_dur,
                })
                has_eye_close = bool((fa.get("eyeClose") or {}).get("m_Curve"))
                for f in range(s, min(e, s + fa_dur)):
                    ownership[f]["neck"].append(f"faceact:{fa_id}")
                    if has_eye_close:
                        ec = eval_unity_curve(fa.get("eyeClose"), float(f - s))
                        if ec > 0.02:
                            ownership[f]["eyelids"].append(f"faceact:{fa_id}")
                continue

            pack = catalog.get_action(akey, ch)
            if not pack:
                compile_issues.append({"gate": "G01", "actor": aid, "frame": s, "message": f"Unknown action key '{akey}' for character {ch}"})
                continue
            segs = pack.get("segments", [])
            if len(segs) == 3:
                c_in, c_lp, c_out = segs
                if not pack.get("endpointCompatible", False):
                    compile_issues.append({"gate": "G06", "actor": aid, "frame": s, "message": f"Action pack '{akey}' failed Step 1 endpoint compatibility"})
                d_in = int(catalog.clips[c_in]["durationFrames60"])
                d_lp = int(catalog.clips[c_lp]["durationFrames60"])
                d_out = int(catalog.clips[c_out]["durationFrames60"])
                min_cycle = d_in + d_lp + d_out
                if win < min_cycle:
                    compile_issues.append({
                        "gate": "G07", "actor": aid, "frame": s,
                        "message": f"Action '{akey}' window {win}f < minimum legal in({d_in})+lp({d_lp})+out({d_out}) = {min_cycle}f"
                    })
                else:
                    loops = max(1, (win - d_in - d_out) // d_lp)
                    lp_end = s + d_in + loops * d_lp
                    out_end = lp_end + d_out
                    body_segments.extend([
                        {"clip": c_in, "hash": catalog.clips[c_in]["hash"], "startFrame": s, "endFrame": s + d_in, "clipOffsetFrame": 0, "loop": False, "fadeInFrames": 10, "transitionFrames": 10, "rate": 100, "rootMotionSource": catalog.get_clip_rig(c_in, ch)["rootMotion"]["source"], "role": "action_in", "interruptOutClip": c_out, "interruptOutHash": catalog.clips[c_out]["hash"]},
                        {"clip": c_lp, "hash": catalog.clips[c_lp]["hash"], "startFrame": s + d_in, "endFrame": lp_end, "clipOffsetFrame": 0, "loop": True, "fadeInFrames": 10, "transitionFrames": 10, "rate": 100, "rootMotionSource": catalog.get_clip_rig(c_lp, ch)["rootMotion"]["source"], "role": "action_lp", "interruptOutClip": c_out, "interruptOutHash": catalog.clips[c_out]["hash"]},
                        {"clip": c_out, "hash": catalog.clips[c_out]["hash"], "startFrame": lp_end, "endFrame": out_end, "clipOffsetFrame": 0, "loop": False, "fadeInFrames": 10, "transitionFrames": 10, "rate": 100, "rootMotionSource": catalog.get_clip_rig(c_out, ch)["rootMotion"]["source"], "role": "action_out"},
                    ])
                    tr_in = catalog.get_trace(c_in, ch)
                    tr_lp = catalog.get_trace(c_lp, ch)
                    tr_out = catalog.get_trace(c_out, ch)
                    for f in range(s, min(duration, out_end)):
                        ownership[f]["body"].append(f"action:{akey}[{s},{e})")
                        if f < s + d_in:
                            row = tr_in[min(len(tr_in) - 1, f - s)]
                        elif f < lp_end:
                            row = tr_lp[(f - (s + d_in)) % max(1, len(tr_lp) - 1)]
                        else:
                            row = tr_out[min(len(tr_out) - 1, f - lp_end)]
                        frames_pelvis_reach[f] = max(frames_pelvis_reach[f], float(row[8]))
                        frames_sole_l[f] = float(row[9])
                        frames_sole_r[f] = float(row[10])
                    if out_end < e:
                        # Fill remaining tail of action window with matched wait
                        wait_c = pack.get("wait") or default_wait
                        body_segments.append({"clip": wait_c, "hash": catalog.clips[wait_c]["hash"], "startFrame": out_end, "endFrame": e, "clipOffsetFrame": 0, "loop": True, "fadeInFrames": 10, "rootMotionSource": "inPlace", "role": "action_wait_tail"})
                        for f in range(out_end, e):
                            ownership[f]["body"].append(f"action:{akey}:wait[{out_end},{e})")
            else:
                # Single idle or oneShot clip
                c0 = segs[0]
                rm0 = catalog.get_clip_rig(c0, ch)
                d0 = int(catalog.clips[c0]["durationFrames60"])
                is_lp = bool(catalog.clips[c0]["isLooping"])
                if not is_lp and win < d0:
                    compile_issues.append({"gate": "G07", "actor": aid, "frame": s, "message": f"One-shot clip '{c0}' window {win}f < duration {d0}f"})
                body_segments.append({"clip": c0, "hash": catalog.clips[c0]["hash"], "startFrame": s, "endFrame": e, "clipOffsetFrame": 0, "loop": is_lp, "fadeInFrames": 12, "rootMotionSource": rm0["rootMotion"]["source"], "role": pack.get("kind", "oneShot")})
                tr0 = catalog.get_trace(c0, ch)
                for f in range(s, e):
                    ownership[f]["body"].append(f"action:{akey}[{s},{e})")
                    row = tr0[(f - s) % max(1, len(tr0) - 1)] if is_lp else tr0[min(len(tr0) - 1, f - s)]
                    frames_pelvis_reach[f] = max(frames_pelvis_reach[f], float(row[8]))

        # Fill unoccupied body spans with homologous wait idle
        body_segments.sort(key=lambda seg: (seg["startFrame"], seg["endFrame"]))
        filled_body: List[Dict[str, Any]] = []
        cursor = 0
        for seg in body_segments:
            if seg["startFrame"] > cursor:
                filled_body.append({
                    "clip": default_wait,
                    "hash": catalog.clips[default_wait]["hash"],
                    "startFrame": cursor,
                    "endFrame": seg["startFrame"],
                    "clipOffsetFrame": 0,
                    "loop": True,
                    "fadeInFrames": 0 if cursor == 0 else 12,
                    "rootMotionSource": "inPlace",
                    "role": "idle_fill",
                })
            filled_body.append(seg)
            cursor = max(cursor, seg["endFrame"])
        if cursor < duration:
            filled_body.append({
                "clip": default_wait,
                "hash": catalog.clips[default_wait]["hash"],
                "startFrame": cursor,
                "endFrame": duration,
                "clipOffsetFrame": 0,
                "loop": True,
                "fadeInFrames": 0 if cursor == 0 else 12,
                "rootMotionSource": "inPlace",
                "role": "idle_fill",
            })

        compiled_actors[aid] = {
            "id": aid,
            "character": ch,
            "costume": costume,
            "prefab": rig["prefab"],
            "eyeHeightM": round(eye_height_m, 4),
            "initialPose": {
                "pos": [round(cur_x, 4), round(ground_y, 5), round(cur_z, 4)],
                "yawDeg": round(init_yaw, 3),
            },
            "eyeLookAtDriver": rig["eyeLookAtDriver"],
            "bodySegments": filled_body,
            "faceactSegments": faceact_segments,
            "framesX": frames_x,
            "framesZ": frames_z,
            "framesYaw": frames_yaw,
            "framesPelvisReach": frames_pelvis_reach,
            "framesSoleL": frames_sole_l,
            "framesSoleR": frames_sole_r,
            "framesFootDrift": frames_foot_drift,
            "ownership": ownership,
            "secondaryPhysics": {
                "stepHz": 60,
                "nodeCount": len(rig.get("secondaryNodes", [])),
                "colliderCount": len(rig.get("colliders", [])),
                "colliders": [c["path"] for c in rig.get("colliders", [])],
                "missingColliderRadius": True,
                "note": "Native collider transform nodes present; explicit radii require Step 3 Unity runtime verification.",
            },
        }

    # --- Layer 2, 3, 4, 5: LookAt (eyesFirst + _IrisUV), Expression, Blink, Speech ---
    for actor_def in script["cast"]:
        aid = actor_def["id"]
        if aid not in compiled_actors:
            continue
        act = compiled_actors[aid]
        tr = tracks_by_actor.get(aid) or {"lookAt": [], "expression": [], "speech": []}
        rig_eye = act["eyeLookAtDriver"]
        cal = rig_eye["calibration"]
        base_uv_l = rig_eye["renderers"][0]["baseIrisUV"]
        base_uv_r = rig_eye["renderers"][1]["baseIrisUV"]

        # Resolve per-frame speech vowels & TalkingA additive micro-sway
        mouth_vowels: List[List[float]] = [[0.0, 0.0, 0.0, 0.0, 0.0] for _ in range(duration)]
        speaking_mask = [False] * duration
        speech_compiled: List[Dict[str, Any]] = []
        for sp in tr["speech"]:
            s, e = sp["start"], sp["end"]
            line_id = sp["line"]
            if speech_mode == "audioAligned":
                aligned = (audio_alignments or {}).get(line_id)
                if not aligned or not aligned.get("vowels") or len(aligned["vowels"]) != (e - s):
                    compile_issues.append({
                        "gate": "G11", "actor": aid, "frame": s,
                        "message": f"speechMode=audioAligned requires verified audio alignment track for line '{line_id}' (len={e - s})"
                    })
                    continue
                seg_vowels = aligned["vowels"]
            else:
                seg_vowels = _generate_preview_vowels(sp["text"], e - s, sp["pace"], seed + sum(ord(c) for c in aid))
            for f in range(s, e):
                mouth_vowels[f] = seg_vowels[f - s]
                speaking_mask[f] = True
                act["ownership"][f]["mouth"].append(f"speech:{line_id}")
            speech_compiled.append({
                "line": line_id,
                "startFrame": s,
                "endFrame": e,
                "text": sp["text"],
                "pace": sp["pace"],
                "aligned": speech_mode == "audioAligned",
            })

        # Resolve per-frame expressions (discrete certified presets + smooth 10-frame transitions)
        expr_segments: List[Dict[str, Any]] = []
        smile_curve = [0.0] * duration
        expr_weights_per_frame: List[Dict[str, float]] = [{} for _ in range(duration)]
        for ex in tr["expression"]:
            s, e, preset_id = ex["start"], ex["end"], ex["preset"]
            if preset_id not in catalog.presets:
                compile_issues.append({"gate": "G01", "actor": aid, "frame": s, "message": f"Unknown expression preset '{preset_id}'"})
                continue
            if preset_id not in catalog.default_expression_whitelist and preset_id not in allow_overrides:
                compile_issues.append({
                    "gate": "G10", "actor": aid, "frame": s,
                    "message": f"Expression preset '{preset_id}' is excluded from v1 default whitelist (Step 1 eye audit); only {sorted(catalog.default_expression_whitelist)} are allowed by default"
                })
                continue
            term = catalog.presets[preset_id].get("terminalDriverWeights", {})
            expr_segments.append({"preset": preset_id, "startFrame": s, "endFrame": e, "terminalWeights": term})
            ramp = min(10, max(1, (e - s) // 4))
            for f in range(s, e):
                g_in = _smoothstep(s, s + ramp, f)
                g_out = 1.0 - _smoothstep(e - ramp, e, f) if e < duration else 1.0
                gain = g_in * g_out
                for ch_name, val in term.items():
                    expr_weights_per_frame[f][ch_name] = round(val * gain, 4)
                    if ch_name in ("eye_L_smile", "eye_R_smile"):
                        smile_curve[f] = max(smile_curve[f], val * gain)
                        act["ownership"][f]["eyelids"].append(f"expr:{preset_id}")
                    elif ch_name.startswith("eyebrow_"):
                        act["ownership"][f]["brows"].append(f"expr:{preset_id}")

        # Auto-blinks from official 00_Blink (20f) with independent actor phase & deduplication
        blink_fa = catalog.faceacts["00_Blink"]
        blink_dur = int(blink_fa["duration"])
        blink_frames: List[int] = []
        actor_hash = int(hashlib.sha256(f"{seed}:{aid}".encode("utf-8")).hexdigest()[:8], 16)
        next_b = 45 + (actor_hash % 95)
        while next_b + blink_dur < duration - 10:
            # Deduplicate if faceact (e.g. 00_Yes) or Preset_Smile_00 already owns eyelids in window
            busy = any(
                smile_curve[f] > 0.1 or any(w.startswith("faceact:") for w in act["ownership"][f]["eyelids"])
                for f in range(next_b, next_b + blink_dur)
            )
            if not busy:
                blink_frames.append(next_b)
                for f in range(next_b, next_b + blink_dur):
                    act["ownership"][f]["eyelids"].append(f"autoBlink@{next_b}")
            next_b += 165 + ((actor_hash + next_b * 13) % 75)

        eye_close_curve = [0.0] * duration
        for bf in blink_frames:
            for f in range(bf, min(duration, bf + blink_dur)):
                eye_close_curve[f] = max(eye_close_curve[f], round(_clamp(eval_unity_curve(blink_fa["eyeClose"], float(f - bf)), 0.0, 1.0), 4))
        for fa_seg in act["faceactSegments"]:
            fa = catalog.faceacts[fa_seg["actionID"]]
            if (fa.get("eyeClose") or {}).get("m_Curve"):
                for f in range(fa_seg["startFrame"], min(duration, fa_seg["startFrame"] + fa_seg["officialDuration"])):
                    eye_close_curve[f] = max(eye_close_curve[f], round(_clamp(eval_unity_curve(fa["eyeClose"], float(f - fa_seg["startFrame"])), 0.0, 1.0), 4))

        # LookAt (eyesFirst lead 24f + Neck 35%/Head 65% + _IrisUV)
        talking_a = catalog.faceacts.get("00_TalkingA")
        neck_yaw_arr = [0.0] * duration
        neck_pitch_arr = [0.0] * duration
        neck_roll_arr = [0.0] * duration
        eye_yaw_arr = [0.0] * duration
        eye_pitch_arr = [0.0] * duration
        iris_uv_l_arr: List[List[float]] = []
        iris_uv_r_arr: List[List[float]] = []
        raw_gaze_yaw_arr = [0.0] * duration
        raw_gaze_pitch_arr = [0.0] * duration
        look_events_compiled: List[Dict[str, Any]] = []

        # Map each frame to active lookAt event
        active_look: List[Optional[Dict[str, Any]]] = [None] * duration
        for le in tr["lookAt"]:
            s, e = le["start"], le["end"]
            tgt = le["target"]
            if tgt["kind"] == "actorEyes" and tgt["id"] not in compiled_actors:
                compile_issues.append({"gate": "G01", "actor": aid, "frame": s, "message": f"Unknown lookAt actorEyes '{tgt['id']}'"})
                continue
            if tgt["kind"] == "actorEyes" and tgt["id"] == aid:
                compile_issues.append({"gate": "G01", "actor": aid, "frame": s, "message": "Actor cannot lookAt its own eyes"})
                continue
            if tgt["kind"] == "scenePoint" and tgt["id"] not in catalog.scene_points:
                compile_issues.append({"gate": "G01", "actor": aid, "frame": s, "message": f"Unknown lookAt scenePoint '{tgt['id']}'"})
                continue
            lead = 24 if le["follow"] == "eyesFirst" else 0
            look_events_compiled.append({
                "startFrame": s,
                "endFrame": e,
                "target": tgt,
                "follow": le["follow"],
                "eyeLeadFrames": lead,
                "neckStartFrame": min(e, s + lead),
                "neckLerpFrames": 48,
            })
            for f in range(s, e):
                active_look[f] = look_events_compiled[-1]

        cur_neck_y, cur_neck_p = 0.0, 0.0
        cur_eye_y, cur_eye_p = 0.0, 0.0
        for f in range(duration):
            le = active_look[f]
            if le:
                tgt = le["target"]
                if tgt["kind"] == "actorEyes":
                    other = compiled_actors[tgt["id"]]
                    tx, ty, tz = other["framesX"][f], other["eyeHeightM"], other["framesZ"][f]
                else:
                    tx, ty, tz = catalog.scene_points[tgt["id"]]
                dx = tx - act["framesX"][f]
                dy = ty - act["eyeHeightM"]
                dz = tz - act["framesZ"][f]
                dist_xz = max(1e-4, math.hypot(dx, dz))
                world_yaw = math.degrees(math.atan2(dx, dz))
                raw_y = _wrap_deg(world_yaw - act["framesYaw"][f])
                raw_p = -math.degrees(math.atan2(dy, dist_xz))  # +pitch = looking down, -pitch = looking up
                raw_gaze_yaw_arr[f] = raw_y
                raw_gaze_pitch_arr[f] = raw_p

                # Neck follows after eyeLeadFrames with 48-frame ease
                neck_alpha = _smoothstep(le["neckStartFrame"], le["neckStartFrame"] + le["neckLerpFrames"], f)
                desired_neck_y = _clamp(raw_y, -26.0, 26.0) * neck_alpha
                desired_neck_p = _clamp(raw_p, -9.0, 9.0) * neck_alpha
                cur_neck_y += (desired_neck_y - cur_neck_y) * 0.14
                cur_neck_p += (desired_neck_p - cur_neck_p) * 0.14

                # Eyes capture immediately (fast 0.30 smoothing) for residual after neck
                eye_res_y = _clamp(raw_y - cur_neck_y, -12.0, 12.0)
                eye_res_p = _clamp(raw_p - cur_neck_p, -7.0, 7.0)
                cur_eye_y += (eye_res_y - cur_eye_y) * 0.35
                cur_eye_p += (eye_res_p - cur_eye_p) * 0.35
                act["ownership"][f]["eye"].append(f"lookAt:{tgt['kind']}:{tgt['id']}")
            else:
                cur_neck_y *= 0.90
                cur_neck_p *= 0.90
                cur_eye_y *= 0.85
                cur_eye_p *= 0.85

            # Additive faceact neck micro-motion (00_Yes / 00_TalkingA)
            add_p, add_y, add_r = 0.0, 0.0, 0.0
            if speaking_mask[f] and talking_a:
                tf = float(f % int(talking_a["duration"]))
                add_p += eval_unity_curve(talking_a.get("neckVertical"), tf) * 0.65
                add_y += eval_unity_curve(talking_a.get("neckHorizontal"), tf) * 0.65
                add_r += eval_unity_curve(talking_a.get("neckRoll"), tf) * 0.65
            for fa_seg in act["faceactSegments"]:
                if fa_seg["startFrame"] <= f < fa_seg["startFrame"] + fa_seg["officialDuration"]:
                    fa = catalog.faceacts[fa_seg["actionID"]]
                    lf = float(f - fa_seg["startFrame"])
                    add_p += eval_unity_curve(fa.get("neckVertical"), lf)
                    add_y += eval_unity_curve(fa.get("neckHorizontal"), lf)
                    add_r += eval_unity_curve(fa.get("neckRoll"), lf)

            # Clamp combined Neck+Head strictly inside physiological limits (±26 / ±9 deg for IK; allow faceact nod up to -18 deg tracked separately)
            comb_y = _clamp(cur_neck_y + add_y, -26.0, 26.0)
            comb_p = _clamp(cur_neck_p + add_p, -18.0, 9.0) if any(
                seg["startFrame"] <= f < seg["startFrame"] + seg["officialDuration"] for seg in act["faceactSegments"]
            ) else _clamp(cur_neck_p + add_p, -9.0, 9.0)

            neck_yaw_arr[f] = round(comb_y, 3)
            neck_pitch_arr[f] = round(comb_p, 3)
            neck_roll_arr[f] = round(_clamp(add_r, -10.0, 10.0), 3)
            eye_yaw_arr[f] = round(cur_eye_y, 3)
            eye_pitch_arr[f] = round(cur_eye_p, 3)

            du = _clamp(cal["yawDegToDu"] * cur_eye_y, -cal["maxAbsDu"], cal["maxAbsDu"])
            dv = _clamp(cal["pitchDegToDv"] * cur_eye_p, -cal["maxAbsDv"], cal["maxAbsDv"])
            iris_uv_l_arr.append([round(base_uv_l[0] + du, 5), round(base_uv_l[1] + dv, 5), round(base_uv_l[2] + du, 5), round(base_uv_l[3] + dv, 5)])
            iris_uv_r_arr.append([round(base_uv_r[0] + du, 5), round(base_uv_r[1] + dv, 5), round(base_uv_r[2] + du, 5), round(base_uv_r[3] + dv, 5)])

        act["lookEvents"] = look_events_compiled
        act["expressionSegments"] = expr_segments
        act["speechSegments"] = speech_compiled
        act["autoBlinkStartFrames"] = blink_frames
        act["perFrame"] = {
            "x": [round(v, 4) for v in act["framesX"]],
            "z": [round(v, 4) for v in act["framesZ"]],
            "yawDeg": [round(v, 3) for v in act["framesYaw"]],
            "neckYawDeg": neck_yaw_arr,
            "neckPitchDeg": neck_pitch_arr,
            "neckRollDeg": neck_roll_arr,
            "eyeYawDeg": eye_yaw_arr,
            "eyePitchDeg": eye_pitch_arr,
            "rawGazeYawDeg": [round(v, 3) for v in raw_gaze_yaw_arr],
            "rawGazePitchDeg": [round(v, 3) for v in raw_gaze_pitch_arr],
            "irisUvL": iris_uv_l_arr,
            "irisUvR": iris_uv_r_arr,
            "eyeClose": eye_close_curve,
            "eyeSmile": [round(v, 4) for v in smile_curve],
            "mouthVowels": mouth_vowels,
        }

    compiled_plan = {
        "planVersion": "1.0",
        "compilerVersion": COMPILER_VERSION,
        "policyVersion": POLICY_VERSION,
        "jointCatalogSnapshot": catalog.joint_snapshot,
        "catalogDigests": {
            "scene": catalog.scene["snapshot"],
            "actions": catalog.actions_doc["snapshot"],
            "faceAndRig": catalog.face_rig["snapshot"],
        },
        "scriptDigest": script_digest,
        "seed": seed,
        "fps": 60,
        "durationFrames": duration,
        "speechMode": speech_mode,
        "previewTag": "PREVIEW_UNALIGNED" if speech_mode == "previewCadence" else None,
        "scene": script["scene"],
        "actors": {
            aid: {k: v for k, v in act.items() if not k.startswith("frames") and k != "ownership"}
            for aid, act in compiled_actors.items()
        },
    }

    report = run_static_gates(
        script=script,
        catalog=catalog,
        compiled_actors=compiled_actors,
        compile_issues=compile_issues,
        auto_repairs=auto_repairs,
        anchors_map=anchors_map,
    )
    report["compilerVersion"] = COMPILER_VERSION
    report["policyVersion"] = POLICY_VERSION
    report["jointCatalogSnapshot"] = catalog.joint_snapshot
    report["scriptDigest"] = script_digest
    report["previewTag"] = compiled_plan["previewTag"]
    compiled_plan["gateStatus"] = report["status"]
    return compiled_plan, report


def _generate_preview_syllables(text: str, start_frame: int, length_frames: int, pace: str, seed: int) -> List[Dict[str, Any]]:
    """Generate compact syllable descriptors for DramaTimeline v2 (zero per-frame bloat)."""
    if length_frames <= 0:
        return []
    pace_mult = {"slow": 1.25, "normal": 1.0, "brisk": 0.78}[pace]
    pause_chars = set("。、，！？,.!?…—〜\n ")
    tokens: List[Tuple[int, float]] = []  # -1 = pause, 0..4 = A/I/U/E/O
    for idx, ch in enumerate(text):
        if ch in pause_chars:
            tokens.append((-1, 0.95 * pace_mult))
        else:
            tokens.append(((ord(ch) + idx * 17 + seed) % 5, 0.55 * pace_mult))
    total_w = sum(w for _, w in tokens) or 1.0
    active_len = max(1, length_frames - 5)
    cur_t = 2.0
    syllables: List[Dict[str, Any]] = []
    for v_idx, w in tokens:
        seg_len = (w / total_w) * active_len
        f0 = int(round(cur_t))
        f1 = min(length_frames - 2, max(f0 + 1, int(round(cur_t + seg_len))))
        cur_t += seg_len
        if v_idx < 0:
            continue
        peak = 0.62 if v_idx in (0, 4) else 0.48
        syllables.append({
            "f0": start_frame + f0,
            "f1": start_frame + f1,
            "v": v_idx,
            "sec": (v_idx + 2) % 5,
            "peak": peak,
        })
    return syllables


def _compact_curve(curve_obj: Optional[Dict[str, Any]]) -> List[List[float]]:
    """Serialize Unity AnimationCurve keys as compact [time, value, inSlope, outSlope] tuples."""
    if not curve_obj:
        return []
    keys = curve_obj.get("m_Curve") or []
    return [
        [
            round(float(k.get("time", 0.0)), 3),
            round(float(k.get("value", 0.0)), 4),
            round(float(k.get("inSlope", 0.0)), 4),
            round(float(k.get("outSlope", 0.0)), 4),
        ]
        for k in keys
    ]


def _plan_telephoto_camera_events(
    duration: int,
    ground_y: float,
    compiled_actors: Dict[str, Dict[str, Any]],
    catalog: DramaCatalog,
) -> List[Dict[str, Any]]:
    """Auto-plan SCSP ADV v2 style telephoto multi-shot camera sequence (FOV 15-20 deg + Smoothstep + NearClip)."""
    actor_ids = list(compiled_actors.keys())
    if not actor_ids:
        return []

    def make_two_shot(shot_id: str, s0: int, s1: int, fov0: float, fov1: float, sway_reset: bool) -> Dict[str, Any]:
        mid_f = min(duration - 1, (s0 + s1) // 2)
        xs = [compiled_actors[a]["framesX"][mid_f] for a in actor_ids]
        zs = [compiled_actors[a]["framesZ"][mid_f] for a in actor_ids]
        mid_x = sum(xs) / len(xs)
        mid_z = sum(zs) / len(zs)
        max_actor_z = max(zs)
        span_x = max(xs) - min(xs)
        aspect = 16.0 / 9.0
        half_w = span_x * 0.5 + 0.72
        d_w = half_w / (math.tan(math.radians(fov0 * 0.5)) * aspect)
        d = max(5.32, d_w)
        cam_z0 = mid_z + d
        cam_z1 = cam_z0 - 0.14
        # Compute NearClipPlane to cleanly slice foreground furniture/south wall (e.g. Office_pdesk Z>=1.51)
        fg_min_z = None
        for obs in catalog.obstacles:
            if obs["min"][2] > max_actor_z + 0.55 and obs["min"][2] < cam_z0 and obs["max"][1] > ground_y + 0.35:
                if obs["max"][0] >= min(xs) - 1.2 and obs["min"][0] <= max(xs) + 1.2:
                    if fg_min_z is None or obs["min"][2] < fg_min_z:
                        fg_min_z = obs["min"][2]
        near_clip = round(max(0.30, cam_z0 - (fg_min_z - 0.12)), 3) if fg_min_z is not None else 0.30
        # Ensure at least 0.65m safety margin in front of actors even at end of dolly-in
        near_clip = min(near_clip, round(max(0.30, cam_z1 - max_actor_z - 0.65), 3))
        return {
            "shotId": shot_id,
            "startFrame": s0,
            "endFrame": s1,
            "shotType": "TwoShot",
            "framedActors": actor_ids,
            "posStart": [round(mid_x, 4), round(ground_y + 1.24, 4), round(cam_z0, 4)],
            "posEnd": [round(mid_x, 4), round(ground_y + 1.23, 4), round(cam_z1, 4)],
            "aimStart": [round(mid_x, 4), round(ground_y + 0.95, 4), round(mid_z, 4)],
            "aimEnd": [round(mid_x, 4), round(ground_y + 0.97, 4), round(mid_z, 4)],
            "fovStart": fov0,
            "fovEnd": fov1,
            "nearClip": near_clip,
            "easing": "smoothstep",
            "swayReset": sway_reset,
            "dofEnabled": True,
            "dofFocusActor": actor_ids[0],
        }

    def make_bustup_shot(shot_id: str, aid: str, s0: int, s1: int, sway_reset: bool) -> Dict[str, Any]:
        mid_f = min(duration - 1, (s0 + s1) // 2)
        act = compiled_actors[aid]
        sx, sz = act["framesX"][mid_f], act["framesZ"][mid_f]
        syaw = act["framesYaw"][mid_f]
        ey = act["eyeHeightM"]
        # 3/4 flattering anime portrait angle (~38-42 deg off speaker's gaze line so both eyes are clearly visible
        # and side furniture like TV never cuts across chest): +44 deg if facing +X, -52 deg if facing -X
        az_deg = 44.0 if syaw >= 0.0 else -52.0
        az = math.radians(az_deg)
        dx, dz = math.sin(az), math.cos(az)
        d0, d1 = 2.38, 2.29
        pos0 = [round(sx + dx * d0, 4), round(ey - 0.06, 4), round(sz + dz * d0, 4)]
        pos1 = [round(sx + dx * d1, 4), round(ey - 0.07, 4), round(sz + dz * d1, 4)]
        aim0 = [round(sx, 4), round(ey - 0.13, 4), round(sz, 4)]
        aim1 = [round(sx, 4), round(ey - 0.12, 4), round(sz, 4)]

        # Compute dynamic NearClipPlane to clear foreground desk/partition if camera ray grazes it
        from .validator import _ray_intersects_aabb
        fwd = [aim0[k] - pos0[k] for k in range(3)]
        flen = math.sqrt(sum(c * c for c in fwd)) or 1.0
        fwd = [c / flen for c in fwd]
        near_clip = 0.45
        check_targets = [[sx, ey, sz], [sx, ey - 0.30, sz]]
        for obs in catalog.obstacles:
            for tgt_pt in check_targets:
                if _ray_intersects_aabb(pos0, tgt_pt, obs["min"], obs["max"], t_min_start=0.01):
                    d_ray = [tgt_pt[k] - pos0[k] for k in range(3)]
                    tmax = 1.0
                    for k in range(3):
                        if abs(d_ray[k]) > 1e-8:
                            t0 = (obs["min"][k] - pos0[k]) / d_ray[k]
                            t1 = (obs["max"][k] - pos0[k]) / d_ray[k]
                            tmax = min(tmax, max(t0, t1))
                    exit_pt = [pos0[k] + d_ray[k] * tmax for k in range(3)]
                    exit_z = sum((exit_pt[k] - pos0[k]) * fwd[k] for k in range(3))
                    if exit_z < d1 - 0.65:
                        near_clip = max(near_clip, exit_z + 0.10)
        near_clip = round(min(near_clip, d1 - 0.65), 3)

        return {
            "shotId": shot_id,
            "startFrame": s0,
            "endFrame": s1,
            "shotType": "BustUp",
            "framedActors": [aid],
            "posStart": pos0,
            "posEnd": pos1,
            "aimStart": aim0,
            "aimEnd": aim1,
            "fovStart": 16.2,
            "fovEnd": 15.4,
            "nearClip": near_clip,
            "easing": "smoothstep",
            "swayReset": sway_reset,
            "dofEnabled": True,
            "dofFocusActor": aid,
        }

    # Collect sorted speech beats across cast
    speeches: List[Tuple[int, int, str]] = []
    for aid, act in compiled_actors.items():
        for sp in act.get("speechSegments", []):
            speeches.append((sp["startFrame"], sp["endFrame"], aid))
    speeches.sort()

    if not speeches or len(actor_ids) == 1:
        return [make_two_shot("shot_01_establish", 0, duration, 21.6, 20.6, sway_reset=True)]

    shots: List[Dict[str, Any]] = []
    cursor = 0
    idx = 1
    for sp_i, (s0, s1, aid) in enumerate(speeches):
        cut_in = max(cursor, s0 - 20)
        next_s0 = speeches[sp_i + 1][0] - 20 if sp_i + 1 < len(speeches) else duration
        cut_out = min(duration, max(s1 + 35, min(next_s0, s1 + 50)))
        if cut_in - cursor >= 55:
            shots.append(make_two_shot(f"shot_{idx:02d}_two_shot", cursor, cut_in, 21.6, 20.8, sway_reset=True))
            idx += 1
            cursor = cut_in
        else:
            cut_in = cursor
        if cut_out > cut_in:
            shots.append(make_bustup_shot(f"shot_{idx:02d}_{aid}_bustup", aid, cut_in, cut_out, sway_reset=True))
            idx += 1
            cursor = cut_out

    if duration - cursor >= 45:
        shots.append(make_two_shot(f"shot_{idx:02d}_closing_two_shot", cursor, duration, 21.4, 20.6, sway_reset=True))
    elif shots:
        shots[-1]["endFrame"] = duration

    return shots


def compile_drama_timeline_v2(
    raw_script: Dict[str, Any],
    catalog: DramaCatalog,
    audio_alignments: Optional[Dict[str, Dict[str, Any]]] = None,
    allow_expression_overrides: Optional[set[str]] = None,
    custom_anchors: Optional[Dict[str, Dict[str, Any]]] = None,
    camera_events_override: Optional[List[Dict[str, Any]]] = None,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Compile PrismDramaScript into lightweight DramaTimeline v2.0 (~10-30KB, zero perFrame) + G01-G14 gate report."""
    # Run the full v1 in-memory kinematic compilation & gate check first
    plan_v1, report = compile_drama_script(
        raw_script,
        catalog,
        audio_alignments=audio_alignments,
        allow_expression_overrides=allow_expression_overrides,
        custom_anchors=custom_anchors,
    )
    if not plan_v1:
        return {}, report

    script, _ = normalize_script(raw_script)
    duration = int(plan_v1["durationFrames"])
    seed = int(plan_v1["seed"])
    ground_y = float(catalog.scene["floor"]["bounds"]["max"][1])
    speech_mode = plan_v1["speechMode"]

    # Reconstruct lightweight actor kinematics view for telephoto camera planning + G13 re-verification
    actors_mem: Dict[str, Dict[str, Any]] = {}
    for aid, act in plan_v1["actors"].items():
        pf = act["perFrame"]
        actors_mem[aid] = {
            "id": aid,
            "eyeHeightM": act["eyeHeightM"],
            "framesX": pf["x"],
            "framesZ": pf["z"],
            "framesYaw": pf["yawDeg"],
            "speechSegments": act["speechSegments"],
        }

    camera_events = camera_events_override if camera_events_override is not None else _plan_telephoto_camera_events(
        duration=duration,
        ground_y=ground_y,
        compiled_actors=actors_mem,
        catalog=catalog,
    )

    # Re-verify G13 against the new telephoto multi-shot cameraEvents (with Office_pdesk kept visible!)
    v2_scene = copy.deepcopy(plan_v1["scene"])
    v2_scene["groundY"] = round(ground_y, 6)
    v2_scene["props"] = [{"key": "Office_pdesk", "visibility": "visible"}]
    v2_scene["scenePoints"] = {k: [round(float(x), 4) for x in v] for k, v in catalog.scene_points.items()}

    # Validate G13 on telephoto cameraEvents directly
    from .validator import _project_viewport, _ray_intersects_aabb, _smoothstep_eval
    g13_issues: List[Dict[str, Any]] = []
    occluded = 0
    casp = 16.0 / 9.0
    check_frames = sorted(set(list(range(0, duration, 6)) + [duration - 1]))
    for f in check_frames:
        shot = next((s for s in camera_events if s["startFrame"] <= f < s["endFrame"]), camera_events[-1])
        span = max(1, shot["endFrame"] - shot["startFrame"] - 1)
        u_t = _smoothstep_eval((f - shot["startFrame"]) / span) if shot.get("easing", "smoothstep") == "smoothstep" else (f - shot["startFrame"]) / span
        cpos = [shot["posStart"][k] + (shot["posEnd"][k] - shot["posStart"][k]) * u_t for k in range(3)]
        caim = [shot["aimStart"][k] + (shot["aimEnd"][k] - shot["aimStart"][k]) * u_t for k in range(3)]
        cfov = float(shot["fovStart"]) + (float(shot["fovEnd"]) - float(shot["fovStart"])) * u_t
        near_clip = float(shot.get("nearClip", 0.05))
        focus_ids = shot.get("framedActors") or list(actors_mem.keys())
        for aid in focus_ids:
            act_m = actors_mem[aid]
            px, pz, ey = act_m["framesX"][f], act_m["framesZ"][f], act_m["eyeHeightM"]
            pts = [[px, ey, pz], [px - 0.08, ey, pz], [px + 0.08, ey, pz], [px, ey - 0.30, pz]]
            if shot.get("shotType") != "BustUp":
                pts.append([px, ey - 0.45, pz])
            for pt in pts:
                u, v, z = _project_viewport(cpos, caim, cfov, casp, pt)
                if not (z > near_clip + 0.05 and 0.02 <= u <= 0.98 and 0.02 <= v <= 0.98):
                    if len(g13_issues) < 5:
                        g13_issues.append({"actor": aid, "frame": f, "message": f"Actor out of telephoto shot '{shot['shotId']}' (u={u:.2f}, v={v:.2f}, z={z:.2f}, nearClip={near_clip:.2f})"})
                    break
                t_near = max(0.02, near_clip / max(1e-4, z))
                hit_obs = next((o["short"] for o in catalog.obstacles if _ray_intersects_aabb(cpos, pt, o["min"], o["max"], t_min_start=t_near)), None)
                if hit_obs:
                    occluded += 1
                    if len(g13_issues) < 5:
                        g13_issues.append({"actor": aid, "frame": f, "message": f"Shot '{shot['shotId']}' occluded by '{hit_obs}' beyond nearClip={near_clip:.2f}m"})
                    break

    report = copy.deepcopy(report)
    report["gates"]["G13"] = {"status": "BLOCKED" if g13_issues else "PASS", "issues": g13_issues}
    report["worstFrames"]["cameraOccludedSamples"] = occluded
    report["gates"]["G12"]["status"] = "PENDING_STEP4_RUNTIME_REPLAY"
    report["gates"]["G14"]["status"] = "PENDING_STEP4_RUNTIME_REPLAY"
    report["runtimeGatesPending"] = ["G12", "G14"]
    any_blocked = any(g["status"] == "BLOCKED" for g in report["gates"].values())
    report["status"] = "BLOCKED" if any_blocked else ("REPAIRED" if report.get("autoRepairs") else "PASS")
    report["staticGatesComplete"] = not any_blocked

    # Build compact v2 actor event timelines (ZERO perFrame arrays!)
    v2_actors: Dict[str, Any] = {}
    for aid, act in plan_v1["actors"].items():
        # Compact bodyEvents
        body_events = []
        for seg in act["bodySegments"]:
            ev = {
                "startFrame": seg["startFrame"],
                "endFrame": seg["endFrame"],
                "clip": seg["clip"],
                "hash": seg["hash"],
                "clipOffsetFrame": seg.get("clipOffsetFrame", 0),
                "loop": bool(seg.get("loop", False)),
                "transitionFrames": int(seg.get("transitionFrames", seg.get("fadeInFrames", 10))),
                "rate": int(seg.get("rate", 100)),
                "rootMotionSource": seg.get("rootMotionSource", "inPlace"),
                "role": seg.get("role", "action"),
            }
            if "interruptOutClip" in seg:
                ev["interruptOutClip"] = seg["interruptOutClip"]
                ev["interruptOutHash"] = seg["interruptOutHash"]
            if "anchorWorldPos" in seg:
                ev["anchorWorldPos"] = seg["anchorWorldPos"]
                ev["anchorWorldYawDeg"] = seg["anchorWorldYawDeg"]
            if "clipEndLocalHipsXZ" in seg:
                ev["clipEndLocalHipsXZ"] = seg["clipEndLocalHipsXZ"]
                ev["clipStartLocalYawDeg"] = seg["clipStartLocalYawDeg"]
            body_events.append(ev)

        # Compact faceEvents (5-channel compatible)
        face_events = []
        suppress_intervals: List[List[int]] = []
        for es in act["expressionSegments"]:
            tw = es.get("terminalWeights", {})
            face_events.append({
                "startFrame": es["startFrame"],
                "endFrame": es["endFrame"],
                "channel": "all",
                "preset": es["preset"],
                "fadeInSec": 0.18,
                "fadeOutSec": 0.18,
                "seriousWeight": 0.0,
                "weights": tw,
            })
            if tw.get("eye_L_smile", 0.0) > 0.1 or tw.get("eye_R_smile", 0.0) > 0.1:
                suppress_intervals.append([es["startFrame"], es["endFrame"]])

        # Compact faceactEvents with embedded official Hermite curve keys
        faceact_events = []
        for fs in act["faceactSegments"]:
            fa = catalog.faceacts.get(fs["actionID"], {})
            ec_keys = _compact_curve(fa.get("eyeClose"))
            if ec_keys:
                suppress_intervals.append([fs["startFrame"], min(duration, fs["startFrame"] + fs["officialDuration"])])
            faceact_events.append({
                "actionID": fs["actionID"],
                "startFrame": fs["startFrame"],
                "endFrame": fs["endFrame"],
                "officialDuration": fs["officialDuration"],
                "neckVertical": _compact_curve(fa.get("neckVertical")),
                "neckHorizontal": _compact_curve(fa.get("neckHorizontal")),
                "neckRoll": _compact_curve(fa.get("neckRoll")),
                "eyeClose": ec_keys,
            })

        # Compact lipEvents (syllable descriptors in previewCadence; offsetFrame=8 + frames in audioAligned)
        lip_events = []
        actor_seed = seed + sum(ord(c) for c in aid)
        for sp in act["speechSegments"]:
            s0, s1 = sp["startFrame"], sp["endFrame"]
            if speech_mode == "audioAligned" and audio_alignments and sp["line"] in audio_alignments:
                al = audio_alignments[sp["line"]]
                lip_events.append({
                    "line": sp["line"],
                    "startFrame": s0,
                    "endFrame": s1,
                    "text": sp["text"],
                    "mode": "audioAligned",
                    "offsetFrame": int(al.get("offsetFrame", 8)),
                    "lipWeight": float(al.get("lipWeight", 1.0)),
                    "audioPath": al.get("audioPath", ""),
                    "frames": al["vowels"],
                    "db": al.get("db", []),
                })
            else:
                lip_events.append({
                    "line": sp["line"],
                    "startFrame": s0,
                    "endFrame": s1,
                    "text": sp["text"],
                    "pace": sp["pace"],
                    "mode": "previewCadence",
                    "offsetFrame": 0,
                    "lipWeight": 1.0,
                    "syllables": _generate_preview_syllables(sp["text"], s0, s1 - s0, sp["pace"], actor_seed),
                })

        # Compact eyeLookAtDriver metadata (no redundant uvRange noise)
        eye_drv = act["eyeLookAtDriver"]
        v2_actors[aid] = {
            "id": aid,
            "character": act["character"],
            "costume": act["costume"],
            "prefab": act["prefab"],
            "eyeHeightM": act["eyeHeightM"],
            "initialPose": act["initialPose"],
            "eyeLookAtDriver": {
                "mode": eye_drv["mode"],
                "boneRotationForbidden": eye_drv["boneRotationForbidden"],
                "calibration": eye_drv["calibration"],
            },
            "bodyEvents": body_events,
            "upperBodyEvents": [],
            "faceEvents": face_events,
            "faceactEvents": faceact_events,
            "lipEvents": lip_events,
            "lookAtEvents": act["lookEvents"],
            "blinkPolicy": {
                "enabled": True,
                "seed": actor_seed,
                "minIntervalFrames": 165,
                "maxIntervalFrames": 240,
                "suppressIntervals": suppress_intervals,
            },
        }

    # Include compact 00_TalkingA neck micro-motion curve once at timeline level
    talking_a = catalog.faceacts.get("00_TalkingA", {})
    timeline_v2 = {
        "planVersion": "2.0",
        "compilerVersion": "prism-drama-compiler-2.0.0",
        "policyVersion": "prism-policy-v2.0-playablegraph",
        "jointCatalogSnapshot": plan_v1["jointCatalogSnapshot"],
        "catalogDigests": plan_v1["catalogDigests"],
        "scriptDigest": plan_v1["scriptDigest"],
        "seed": seed,
        "fps": 60,
        "durationFrames": duration,
        "speechMode": speech_mode,
        "previewTag": plan_v1["previewTag"],
        "gateStatus": report["status"],
        "scene": v2_scene,
        "cameraEvents": camera_events,
        "sharedCurves": {
            "00_Blink_eyeClose": _compact_curve(catalog.faceacts.get("00_Blink", {}).get("eyeClose")),
            "00_TalkingA_duration": int(talking_a.get("duration", 180)),
            "00_TalkingA_neckVertical": _compact_curve(talking_a.get("neckVertical")),
            "00_TalkingA_neckHorizontal": _compact_curve(talking_a.get("neckHorizontal")),
            "00_TalkingA_neckRoll": _compact_curve(talking_a.get("neckRoll")),
        },
        "actors": v2_actors,
    }
    return timeline_v2, report


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile PrismDramaScript JSON into DramaTimeline v2 (or legacy v1) + G01-G14 gate_report.")
    parser.add_argument("script_path", type=Path, help="Path to PrismDramaScript JSON file")
    parser.add_argument("--catalog-dir", type=Path, default=DEFAULT_CATALOG_DIR)
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA_PATH)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--format", choices=("v2", "v1"), default="v2", help="Output lightweight v2 event timeline (default) or legacy v1 perFrame plan")
    args = parser.parse_args()

    catalog = DramaCatalog(args.catalog_dir, args.schema)
    raw = json.loads(args.script_path.read_text(encoding="utf-8"))
    if args.format == "v2":
        plan, report = compile_drama_timeline_v2(raw, catalog)
        suffix = "_timeline_v2.json"
    else:
        plan, report = compile_drama_script(raw, catalog)
        suffix = "_plan.json"

    args.out_dir.mkdir(parents=True, exist_ok=True)
    stem = args.script_path.stem
    out_file = args.out_dir / f"{stem}{suffix}"
    out_file.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")
    (args.out_dir / f"{stem}_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Format: {args.format} ({out_file.stat().st_size / 1024:.1f} KB) | Status: {report['status']} | Preview: {report.get('previewTag')} | Worst: {json.dumps(report.get('worstFrames', {}), ensure_ascii=False)}")
    return 0 if report["status"] in ("PASS", "REPAIRED") else 2


if __name__ == "__main__":
    raise SystemExit(main())
