"""Executable G01-G14 static validation engine & worst-frame diagnostics."""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

from .catalog_loader import DramaCatalog


def _point_to_aabb_xz_dist(px: float, pz: float, bmin: List[float], bmax: List[float]) -> float:
    dx = max(bmin[0] - px, 0.0, px - bmax[0])
    dz = max(bmin[2] - pz, 0.0, pz - bmax[2])
    return math.hypot(dx, dz)


def _ray_intersects_aabb(
    orig: List[float],
    target: List[float],
    bmin: List[float],
    bmax: List[float],
    t_margin: float = 0.04,
    t_min_start: float = 0.02,
) -> bool:
    """Slab ray-AABB test on segment orig -> target (ignoring geometry closer than t_min_start / nearClip)."""
    d = [target[i] - orig[i] for i in range(3)]
    tmin, tmax = max(0.001, t_min_start), 1.0 - t_margin
    if tmin > tmax:
        return False
    for i in range(3):
        if abs(d[i]) < 1e-8:
            if orig[i] < bmin[i] or orig[i] > bmax[i]:
                return False
        else:
            inv = 1.0 / d[i]
            t0 = (bmin[i] - orig[i]) * inv
            t1 = (bmax[i] - orig[i]) * inv
            if t0 > t1:
                t0, t1 = t1, t0
            tmin = max(tmin, t0)
            tmax = min(tmax, t1)
            if tmin > tmax:
                return False
    return True


def _project_viewport(
    cam_pos: List[float],
    cam_aim: List[float],
    fov_y_deg: float,
    aspect: float,
    pt: List[float],
) -> Tuple[float, float, float]:
    """Project world point into camera normalized viewport (u, v, depthZ)."""
    fwd = [cam_aim[i] - cam_pos[i] for i in range(3)]
    flen = math.sqrt(sum(c * c for c in fwd)) or 1.0
    fwd = [c / flen for c in fwd]
    up_w = [0.0, 1.0, 0.0]
    # Unity left-handed: right = cross(up, fwd)
    right = [
        up_w[1] * fwd[2] - up_w[2] * fwd[1],
        up_w[2] * fwd[0] - up_w[0] * fwd[2],
        up_w[0] * fwd[1] - up_w[1] * fwd[0],
    ]
    rlen = math.sqrt(sum(c * c for c in right)) or 1.0
    right = [c / rlen for c in right]
    up = [
        fwd[1] * right[2] - fwd[2] * right[1],
        fwd[2] * right[0] - fwd[0] * right[2],
        fwd[0] * right[1] - fwd[1] * right[0],
    ]
    rel = [pt[i] - cam_pos[i] for i in range(3)]
    z = sum(rel[i] * fwd[i] for i in range(3))
    if z <= 1e-4:
        return -1.0, -1.0, z
    x = sum(rel[i] * right[i] for i in range(3))
    y = sum(rel[i] * up[i] for i in range(3))
    tan_half_y = math.tan(math.radians(fov_y_deg * 0.5))
    tan_half_x = tan_half_y * aspect
    u = 0.5 + 0.5 * (x / (z * tan_half_x))
    v = 0.5 + 0.5 * (y / (z * tan_half_y))
    return u, v, z


def _smoothstep_eval(u: float) -> float:
    u = 0.0 if u < 0.0 else (1.0 if u > 1.0 else u)
    return u * u * (3.0 - 2.0 * u)


def run_static_gates(
    script: Dict[str, Any],
    catalog: DramaCatalog,
    compiled_actors: Dict[str, Dict[str, Any]],
    compile_issues: List[Dict[str, Any]],
    auto_repairs: List[Dict[str, Any]],
    anchors_map: Dict[str, Dict[str, Any]],
    camera_events: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Execute G01-G14 static checks on compiled 60fps tracks and produce worst-frame metrics."""
    gates: Dict[str, Dict[str, Any]] = {
        f"G{i:02d}": {"status": "PASS", "issues": []} for i in range(1, 15)
    }

    def fail(gid: str, msg: str, actor: Optional[str] = None, frame: Optional[int] = None, extra: Optional[Dict[str, Any]] = None) -> None:
        item: Dict[str, Any] = {"message": msg}
        if actor is not None:
            item["actor"] = actor
        if frame is not None:
            item["frame"] = frame
        if extra:
            item.update(extra)
        gates[gid]["issues"].append(item)
        gates[gid]["status"] = "BLOCKED"

    # Ingest compile-time issues into their respective gates
    for ci in compile_issues:
        gid = ci.get("gate", "G01")
        if gid not in gates:
            gid = "G01"
        fail(gid, ci["message"], actor=ci.get("actor"), frame=ci.get("frame"))

    duration = script["duration"]
    scene = script["scene"]

    # --- G01: References, uniqueness, lighting, camera, props ---
    if scene["id"] != catalog.scene["id"]:
        fail("G01", f"Scene id '{scene['id']}' does not match catalog '{catalog.scene['id']}'")
    valid_lights = catalog.lighting_presets.get(scene["time"], [])
    if scene["light"] not in valid_lights:
        fail("G01", f"Lighting preset '{scene['light']}' is not certified for time='{scene['time']}' (allowed: {valid_lights})")
    cam_key = scene["camera"]["key"]
    cam_def = catalog.cameras.get(cam_key)
    if not cam_def:
        fail("G01", f"Unknown scene camera '{cam_key}' (certified: {sorted(catalog.cameras.keys())})")
    seen_props: set[str] = set()
    hidden_props: set[str] = set()
    for p in scene.get("props", []):
        pk = p["key"]
        if pk in seen_props:
            fail("G01", f"Duplicate prop key '{pk}'")
        seen_props.add(pk)
        if pk not in catalog.toggleable_props:
            fail("G01", f"Prop '{pk}' is not a certified toggleable group (allowed: {sorted(catalog.toggleable_props)})")
        if p["visibility"] == "hidden":
            hidden_props.add(pk)
    if cam_def:
        for req_hidden in cam_def.get("propsHidden", []):
            hidden_props.add(req_hidden)

    cast_ids = [a["id"] for a in script["cast"]]
    if len(set(cast_ids)) != len(cast_ids):
        fail("G01", "Duplicate actor id in cast")
    track_ids = [t["actor"] for t in script["tracks"]]
    if len(set(track_ids)) != len(track_ids):
        fail("G01", "Duplicate actor track in tracks")
    if set(cast_ids) != set(track_ids):
        fail("G01", f"cast IDs {sorted(cast_ids)} do not match track actor IDs {sorted(track_ids)}")

    # --- G02 (Floor & sole height) + G03 (3D furniture & swept path) ---
    fl_min = catalog.scene["floor"]["bounds"]["min"]
    fl_max = catalog.scene["floor"]["bounds"]["max"]
    ground_y = float(fl_max[1])
    stand_r = 0.34
    min_obs_clearance = float("inf")
    worst_obs_info: Dict[str, Any] = {}
    min_floor_margin = float("inf")
    worst_floor_info: Dict[str, Any] = {}

    for aid, act in compiled_actors.items():
        fx, fz = act["framesX"], act["framesZ"]
        reaches = act["framesPelvisReach"]
        soles_l, soles_r = act["framesSoleL"], act["framesSoleR"]
        for f in range(duration):
            px, pz = fx[f], fz[f]
            # G02: floor margin eroded by stand_r
            margin = min(px - fl_min[0], fl_max[0] - px, pz - fl_min[2], fl_max[2] - pz) - stand_r
            if margin < min_floor_margin:
                min_floor_margin = margin
                worst_floor_info = {"actor": aid, "frame": f, "marginM": round(margin, 4)}
            if margin < -0.02:
                if len(gates["G02"]["issues"]) < 5:
                    fail("G02", f"Position ({px:.2f},{pz:.2f}) leaves floor boundary by {-margin:.3f}m", actor=aid, frame=f)

            low_sole = min(soles_l[f], soles_r[f])
            if abs(low_sole - ground_y) > 0.085:
                if len(gates["G02"]["issues"]) < 5:
                    fail("G02", f"Lowest sole Y={low_sole:.3f} deviates from ground={ground_y:.3f}", actor=aid, frame=f)

            # G03: check every active solid obstacle (including visually hidden Office_pdesk!)
            arm_r = max(stand_r, reaches[f] + 0.06)
            for obs in catalog.obstacles:
                # Use arm radius for waist/chest height obstacles (0.60..1.65m), stand_r for low floor obstacles
                eff_r = arm_r if (obs["max"][1] >= ground_y + 0.60 and obs["min"][1] <= ground_y + 1.65) else stand_r
                dist = _point_to_aabb_xz_dist(px, pz, obs["min"], obs["max"]) - eff_r
                if dist < min_obs_clearance:
                    min_obs_clearance = dist
                    worst_obs_info = {
                        "actor": aid, "frame": f, "clearanceM": round(dist, 4),
                        "obstacle": obs["short"], "effectiveRadiusM": round(eff_r, 3),
                    }
                if dist < 0.0:
                    if len(gates["G03"]["issues"]) < 5:
                        fail("G03", f"Collision with '{obs['short']}' (clearance={dist:.3f}m, r={eff_r:.2f}m)", actor=aid, frame=f)

    # --- G04: Dynamic pair clearance ---
    min_pair_clearance = float("inf")
    worst_pair_info: Dict[str, Any] = {}
    eps_pair = 0.10
    actor_ids = list(compiled_actors.keys())
    for i in range(len(actor_ids)):
        for j in range(i + 1, len(actor_ids)):
            a_id, b_id = actor_ids[i], actor_ids[j]
            a_act, b_act = compiled_actors[a_id], compiled_actors[b_id]
            for f in range(duration):
                d = math.hypot(a_act["framesX"][f] - b_act["framesX"][f], a_act["framesZ"][f] - b_act["framesZ"][f])
                req = max(0.32, a_act["framesPelvisReach"][f] + 0.05) + max(0.32, b_act["framesPelvisReach"][f] + 0.05) + eps_pair
                clr = d - req
                if clr < min_pair_clearance:
                    min_pair_clearance = clr
                    worst_pair_info = {"pair": [a_id, b_id], "frame": f, "centerDistM": round(d, 4), "requiredM": round(req, 4), "clearanceM": round(clr, 4)}
                if clr < 0.0:
                    if len(gates["G04"]["issues"]) < 5:
                        fail("G04", f"Pair ({a_id},{b_id}) center dist={d:.3f}m < dynamic required {req:.3f}m", actor=a_id, frame=f)

    # --- G05: Root motion source & foot drift ---
    max_foot_drift = -1.0
    worst_drift_info: Dict[str, Any] = {}
    for aid, act in compiled_actors.items():
        for seg in act["bodySegments"]:
            if seg.get("role") in ("walk", "turn") and seg.get("rootMotionSource") == "inPlace":
                fail("G05", f"Segment '{seg['clip']}' used for {seg['role']} has rootMotionSource=inPlace", actor=aid, frame=seg["startFrame"])
        for f in range(1, duration):
            # If actor is strictly planted (no walk/turn writer), root XZ drift must be ~0
            root_writers = act["ownership"][f]["root"]
            if not any("walk" in w or "turn" in w for w in root_writers):
                drift = math.hypot(act["framesX"][f] - act["framesX"][f - 1], act["framesZ"][f] - act["framesZ"][f - 1])
                if drift > max_foot_drift:
                    max_foot_drift = drift
                    worst_drift_info = {"actor": aid, "frame": f, "driftM": round(drift, 5)}
                if drift > 0.02:
                    if len(gates["G05"]["issues"]) < 5:
                        fail("G05", f"Planted foot/root drift {drift:.4f}m > 0.02m", actor=aid, frame=f)

    # --- G08: Channel ownership conflicts ---
    conflict_count = 0
    for aid, act in compiled_actors.items():
        for f in range(duration):
            own = act["ownership"][f]
            body_w = set(own["body"])
            if len(body_w) > 1:
                conflict_count += 1
                if len(gates["G08"]["issues"]) < 5:
                    fail("G08", f"Simultaneous body channel writers: {sorted(body_w)}", actor=aid, frame=f)
            eye_lids_w = [w for w in own["eyelids"] if w.startswith("autoBlink") or w.startswith("faceact:")]
            if any(w.startswith("autoBlink") for w in eye_lids_w) and any(w.startswith("faceact:") for w in eye_lids_w):
                conflict_count += 1
                if len(gates["G10"]["issues"]) < 5:
                    fail("G10", f"Duplicate eyelid blink writers: {eye_lids_w}", actor=aid, frame=f)
            if len(set(own["mouth"])) > 1:
                conflict_count += 1
                if len(gates["G08"]["issues"]) < 5:
                    fail("G08", f"Simultaneous mouth channel writers: {sorted(set(own['mouth']))}", actor=aid, frame=f)

    # --- G09 & G10: Eye/Neck physiological limits, _IrisUV bounds, eyesFirst, discrete eye presets ---
    max_eye_yaw, max_eye_pitch = 0.0, 0.0
    max_neck_yaw, max_neck_pitch = 0.0, 0.0
    max_du, max_dv = 0.0, 0.0
    worst_gaze_info: Dict[str, Any] = {}
    for aid, act in compiled_actors.items():
        pf = act["perFrame"]
        rig_eye = act["eyeLookAtDriver"]
        cal = rig_eye["calibration"]
        if rig_eye.get("mode") != "materialIrisUV" or not rig_eye.get("boneRotationForbidden"):
            fail("G09", "Rig eyeLookAtDriver must enforce materialIrisUV with boneRotationForbidden=true", actor=aid)
        base_l = rig_eye["renderers"][0]["baseIrisUV"]

        # Check steady-state lookAt targets do not exceed combined Neck(26) + Eye(12) = 38 deg yaw or 16 deg pitch
        for le in act["lookEvents"]:
            if le["follow"] == "eyesFirst" and not (15 <= le["eyeLeadFrames"] <= 30):
                fail("G10", f"eyesFirst lead {le['eyeLeadFrames']}f outside [15,30]", actor=aid, frame=le["startFrame"])
            check_start = min(le["endFrame"] - 1, le["neckStartFrame"] + le["neckLerpFrames"])
            for f in range(check_start, le["endFrame"]):
                ry = abs(pf["rawGazeYawDeg"][f])
                rp = abs(pf["rawGazePitchDeg"][f])
                if ry > 38.0:
                    if len(gates["G09"]["issues"]) < 5:
                        fail("G09", f"Target yaw {pf['rawGazeYawDeg'][f]:.1f} deg exceeds combined Neck+Eye limit +/-38 deg without official turn", actor=aid, frame=f)
                if rp > 16.0:
                    if len(gates["G09"]["issues"]) < 5:
                        fail("G09", f"Target pitch {pf['rawGazePitchDeg'][f]:.1f} deg exceeds combined Neck+Eye limit +/-16 deg", actor=aid, frame=f)

        for f in range(duration):
            ey, ep = abs(pf["eyeYawDeg"][f]), abs(pf["eyePitchDeg"][f])
            ny, np = abs(pf["neckYawDeg"][f]), abs(pf["neckPitchDeg"][f])
            du = abs(pf["irisUvL"][f][0] - base_l[0])
            dv = abs(pf["irisUvL"][f][1] - base_l[1])
            if ey > max_eye_yaw:
                max_eye_yaw = ey
                worst_gaze_info["maxEyeYaw"] = {"actor": aid, "frame": f, "deg": round(pf["eyeYawDeg"][f], 2), "du": round(du, 5)}
            if ep > max_eye_pitch:
                max_eye_pitch = ep
                worst_gaze_info["maxEyePitch"] = {"actor": aid, "frame": f, "deg": round(pf["eyePitchDeg"][f], 2), "dv": round(dv, 5)}
            if ny > max_neck_yaw:
                max_neck_yaw = ny
                worst_gaze_info["maxNeckYaw"] = {"actor": aid, "frame": f, "deg": round(pf["neckYawDeg"][f], 2)}
            if np > max_neck_pitch:
                max_neck_pitch = np
                worst_gaze_info["maxNeckPitch"] = {"actor": aid, "frame": f, "deg": round(pf["neckPitchDeg"][f], 2)}
            max_du = max(max_du, du)
            max_dv = max(max_dv, dv)
            if ey > 12.01 or ep > 7.01 or du > cal["maxAbsDu"] + 1e-4 or dv > cal["maxAbsDv"] + 1e-4:
                if len(gates["G09"]["issues"]) < 5:
                    fail("G09", f"Eye limit exceeded: yaw={ey:.2f} pitch={ep:.2f} du={du:.4f} dv={dv:.4f}", actor=aid, frame=f)

        # G10: Ensure no lingering 0.2..0.5 mid-squint eyeSmile (> 12 consecutive frames)
        mid_run = 0
        for f in range(duration):
            es = pf["eyeSmile"][f]
            if 0.18 <= es <= 0.65:
                mid_run += 1
                if mid_run > 12:
                    fail("G10", f"Lingering half-squint eyeSmile={es:.2f} for >12 consecutive frames", actor=aid, frame=f)
                    break
            else:
                mid_run = 0

    # --- G11: Speech mutual exclusion, listener closed mouth, tail zero ---
    all_speech: List[Tuple[int, int, str, str]] = []
    for aid, act in compiled_actors.items():
        pf = act["perFrame"]
        speaking_frames: set[int] = set()
        for sp in act["speechSegments"]:
            all_speech.append((sp["startFrame"], sp["endFrame"], aid, sp["line"]))
            for f in range(sp["startFrame"], sp["endFrame"]):
                speaking_frames.add(f)
            if sum(pf["mouthVowels"][sp["endFrame"] - 1]) > 1e-4:
                fail("G11", f"Speech '{sp['line']}' end frame mouth vowels did not return to 0", actor=aid, frame=sp["endFrame"] - 1)
        for f in range(duration):
            if f not in speaking_frames and sum(pf["mouthVowels"][f]) > 1e-4:
                fail("G11", "Non-speaking listener has non-zero mouth vowels", actor=aid, frame=f)
                break
    all_speech.sort()
    for idx in range(len(all_speech) - 1):
        s0, e0, a0, l0 = all_speech[idx]
        s1, e1, a1, l1 = all_speech[idx + 1]
        if a0 != a1 and s1 < e0:
            fail("G11", f"Overlapping dialogue windows: {a0}:{l0}[{s0},{e0}) overlaps {a1}:{l1}[{s1},{e1})", actor=a1, frame=s1)

    # --- G12: Secondary physics (honestly pending Step 3 Unity runtime replay) ---
    gates["G12"] = {
        "status": "PENDING_STEP3_RUNTIME_REPLAY",
        "issues": [],
        "note": "Offline compiler bound native HAIR_*/Skirt_*/Necktie_* chains and Collider transforms; live 60Hz SDF penetration & bone-length checks require Step 3 Unity runtime replay.",
    }

    # --- G13: Camera framing & multi-ray occlusion (supports v2 multi-shot telephoto + nearClip) ---
    occluded_frames = 0
    active_cam_obs = [o for o in catalog.obstacles if o.get("propGroup") not in hidden_props]
    sample_step = 6  # check every 0.1s (and always start/end)
    check_frames = sorted(set(list(range(0, duration, sample_step)) + [duration - 1]))
    if camera_events:
        casp = 16.0 / 9.0
        for f in check_frames:
            shot = next((s for s in camera_events if s["startFrame"] <= f < s["endFrame"]), camera_events[-1])
            span = max(1, shot["endFrame"] - shot["startFrame"] - 1)
            u_t = _smoothstep_eval((f - shot["startFrame"]) / span) if shot.get("easing", "smoothstep") == "smoothstep" else (f - shot["startFrame"]) / span
            cpos = [shot["posStart"][k] + (shot["posEnd"][k] - shot["posStart"][k]) * u_t for k in range(3)]
            caim = [shot["aimStart"][k] + (shot["aimEnd"][k] - shot["aimStart"][k]) * u_t for k in range(3)]
            cfov = float(shot["fovStart"]) + (float(shot["fovEnd"]) - float(shot["fovStart"])) * u_t
            near_clip = float(shot.get("nearClip", 0.05))
            focus_ids = shot.get("framedActors") or list(compiled_actors.keys())
            for aid in focus_ids:
                if aid not in compiled_actors:
                    continue
                act = compiled_actors[aid]
                px, pz = act["framesX"][f], act["framesZ"][f]
                ey = act["eyeHeightM"]
                face_pts = [
                    [px, ey, pz],
                    [px - 0.08, ey, pz],
                    [px + 0.08, ey, pz],
                ]
                if shot.get("shotType") != "BustUp":
                    face_pts.append([px, ey - 0.45, pz])
                for pt in face_pts:
                    u, v, z = _project_viewport(cpos, caim, cfov, casp, pt)
                    if not (z > near_clip + 0.05 and 0.02 <= u <= 0.98 and 0.02 <= v <= 0.98):
                        if len(gates["G13"]["issues"]) < 5:
                            fail("G13", f"Actor out of shot '{shot.get('shotId')}' frame (u={u:.2f}, v={v:.2f}, z={z:.2f}, nearClip={near_clip:.2f})", actor=aid, frame=f)
                        break
                    t_near = max(0.02, near_clip / max(1e-4, z))
                    hit_obs = next((o["short"] for o in active_cam_obs if _ray_intersects_aabb(cpos, pt, o["min"], o["max"], t_min_start=t_near)), None)
                    if hit_obs:
                        occluded_frames += 1
                        if len(gates["G13"]["issues"]) < 5:
                            fail("G13", f"Shot '{shot.get('shotId')}' ray to actor occluded by '{hit_obs}' beyond nearClip={near_clip:.2f}m", actor=aid, frame=f)
                        break
    elif cam_def:
        cpos = cam_def["position"]
        caim = cam_def["aim"]
        cfov = float(cam_def["fovY"])
        casp = float(cam_def["aspect"])
        for f in check_frames:
            for aid, act in compiled_actors.items():
                px, pz = act["framesX"][f], act["framesZ"][f]
                ey = act["eyeHeightM"]
                face_pts = [
                    [px, ey, pz],
                    [px - 0.08, ey, pz],
                    [px + 0.08, ey, pz],
                    [px, ey - 0.45, pz],
                ]
                for pt in face_pts:
                    u, v, z = _project_viewport(cpos, caim, cfov, casp, pt)
                    if not (z > 0.1 and 0.02 <= u <= 0.98 and 0.02 <= v <= 0.98):
                        if len(gates["G13"]["issues"]) < 5:
                            fail("G13", f"Actor out of camera '{cam_key}' frame (u={u:.2f}, v={v:.2f}, z={z:.2f})", actor=aid, frame=f)
                        break
                    hit_obs = next((o["short"] for o in active_cam_obs if _ray_intersects_aabb(cpos, pt, o["min"], o["max"])), None)
                    if hit_obs:
                        occluded_frames += 1
                        if len(gates["G13"]["issues"]) < 5:
                            fail("G13", f"Camera '{cam_key}' ray to actor occluded by '{hit_obs}'", actor=aid, frame=f)
                        break

    # --- G14: Runtime replay signoff (honestly pending Step 3) ---
    gates["G14"] = {
        "status": "PENDING_STEP3_RUNTIME_REPLAY",
        "issues": [],
        "note": "Final rendered replay signoff is issued only after Step 3 Unity playback verifies live physics, sole drift, and rendered frames.",
    }

    any_blocked = any(g["status"] == "BLOCKED" for g in gates.values())
    if any_blocked:
        overall = "BLOCKED"
    elif auto_repairs:
        overall = "REPAIRED"
    else:
        overall = "PASS"

    return {
        "status": overall,
        "staticGatesComplete": not any_blocked,
        "runtimeGatesPending": ["G12", "G14"],
        "gates": gates,
        "autoRepairs": auto_repairs,
        "worstFrames": {
            "minFloorMargin": worst_floor_info,
            "minObstacleClearance": worst_obs_info,
            "minPairClearance": worst_pair_info,
            "maxFootDrift": worst_drift_info,
            "gazeExtrema": worst_gaze_info,
            "maxAbsIrisUvDelta": {"du": round(max_du, 5), "dv": round(max_dv, 5)},
            "channelConflicts": conflict_count,
            "cameraOccludedSamples": occluded_frames,
        },
    }
