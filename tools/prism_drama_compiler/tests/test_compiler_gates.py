"""End-to-end positive & adversarial gate tests for PrismDramaScript compiler (Step 2)."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

ROOT = Path(r"D:\283_World\tools")
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from prism_drama_compiler import DramaCatalog, compile_drama_script

OUT_DIR = Path(r"D:\283_World\tools\prism_drama_compiler\samples_out")


def build_standing_sample(catalog: DramaCatalog) -> tuple[dict, dict]:
    cam_key = "living_window_front" if "living_window_front" in catalog.cameras else "living_two_shot"
    props = [{"key": "Office_pdesk", "visibility": "hidden"}] if cam_key == "living_window_front" else []
    ground = float(catalog.scene["floor"]["bounds"]["max"][1])
    # Full-body rug-edge marks (Z=0.22..0.24): full head-to-shoe framing + huge clearance from Pdesk_wood & furniture;
    # compiler auto-applies 22° V-shaped open-up toward living_window_front so both idols show clean 3/4 faces.
    stage_anchors = {
        "stage_right": {
            "key": "stage_right",
            "feet": [-0.24, ground, 0.22],
            "facing": [0.999, 0.0, 0.013],
            "standRadiusM": 0.34,
            "waveEnvelopeRadiusM": 0.70,
            "allowsWaveEnvelope": True,
        },
        "stage_left": {
            "key": "stage_left",
            "feet": [1.26, ground, 0.24],
            "facing": [-0.999, 0.0, -0.013],
            "standRadiusM": 0.34,
            "waveEnvelopeRadiusM": 0.70,
            "allowsWaveEnvelope": True,
        },
    }
    script = {
        "version": "1.0",
        "catalog": catalog.joint_snapshot,
        "duration": 720,
        "seed": 283,
        "speechMode": "previewCadence",
        "scene": {
            "id": "dioramabackground_0001_0101",
            "time": "day",
            "light": "office_day",
            "camera": {"mode": "anchor", "key": cam_key},
            "props": props,
        },
        "cast": [
            {"id": "fuyuko", "character": "18", "costume": "718001", "anchor": "stage_right", "facing": "toward_stage_left"},
            {"id": "toru", "character": "20", "costume": "20032", "anchor": "stage_left", "facing": "toward_stage_right"},
        ],
        "tracks": [
            {
                "actor": "fuyuko",
                "move": [{"start": 0, "end": 720, "kind": "hold"}],
                "action": [{"start": 90, "end": 430, "key": "chara_initial_wavehands01"}],
                "lookAt": [{"start": 12, "end": 720, "target": {"kind": "actorEyes", "id": "toru"}, "follow": "eyesFirst"}],
                "expression": [
                    {"start": 0, "end": 160, "preset": "Preset_Reset_00"},
                    {"start": 160, "end": 300, "preset": "Preset_Smile_00"},
                    {"start": 300, "end": 720, "preset": "Preset_Reset_00"},
                ],
                "speech": [{"start": 185, "end": 295, "line": "fu_greet_01", "text": "刚到吗？今天的排练准备好了没？", "pace": "normal"}],
            },
            {
                "actor": "toru",
                "move": [{"start": 0, "end": 720, "kind": "hold"}],
                "action": [{"start": 320, "end": 395, "key": "00_Yes"}],
                "lookAt": [
                    {"start": 0, "end": 36, "target": {"kind": "scenePoint", "id": "room_center"}, "follow": "eyesFirst"},
                    {"start": 36, "end": 720, "target": {"kind": "actorEyes", "id": "fuyuko"}, "follow": "eyesFirst"},
                ],
                "expression": [
                    {"start": 0, "end": 435, "preset": "Preset_Reset_00"},
                    {"start": 435, "end": 555, "preset": "Preset_Smile_00"},
                    {"start": 555, "end": 720, "preset": "Preset_Reset_00"},
                ],
                "speech": [{"start": 345, "end": 510, "line": "to_reply_01", "text": "嗯，我也刚到。这就一起过去吧。", "pace": "normal"}],
            },
        ],
    }
    return script, stage_anchors


def build_walkin_sample(catalog: DramaCatalog) -> tuple[dict, dict]:
    cam_key = "living_window_front" if "living_window_front" in catalog.cameras else "living_two_shot"
    props = [{"key": "Office_pdesk", "visibility": "hidden"}] if cam_key == "living_window_front" else []
    ground = float(catalog.scene["floor"]["bounds"]["max"][1])
    # Diagonal hipsCurve walk (~0.84m, heading +72°) arrives naturally open ~20° toward camera!
    # Fuyuko at stage_left (1.26, 0.24) auto-opens 22° toward camera -> symmetric 3/4 full-body framing!
    walk_anchors = {
        "walk_entry_west": {
            "key": "walk_entry_west",
            "feet": [-0.86, ground, 0.02],
            "facing": [0.951, 0.0, 0.309],
            "standRadiusM": 0.34,
            "waveEnvelopeRadiusM": 0.70,
            "allowsWaveEnvelope": False,
        },
        "greet_stop": {
            "key": "greet_stop",
            "feet": [-0.06, ground, 0.28],
            "facing": [0.951, 0.0, 0.309],
            "standRadiusM": 0.34,
            "waveEnvelopeRadiusM": 0.70,
            "allowsWaveEnvelope": True,
        },
        "stage_left": {
            "key": "stage_left",
            "feet": [1.26, ground, 0.24],
            "facing": [-0.999, 0.0, 0.030],
            "standRadiusM": 0.34,
            "waveEnvelopeRadiusM": 0.70,
            "allowsWaveEnvelope": True,
        },
    }
    script = {
        "version": "1.0",
        "catalog": catalog.joint_snapshot,
        "duration": 780,
        "seed": 412,
        "speechMode": "previewCadence",
        "scene": {
            "id": "dioramabackground_0001_0101",
            "time": "day",
            "light": "office_day",
            "camera": {"mode": "anchor", "key": cam_key},
            "props": props,
        },
        "cast": [
            {"id": "toru", "character": "20", "costume": "20032", "anchor": "walk_entry_west", "facing": "toward_stage_left"},
            {"id": "fuyuko", "character": "18", "costume": "718001", "anchor": "stage_left", "facing": "toward_greet_stop"},
        ],
        "tracks": [
            {
                "actor": "toru",
                "move": [
                    {"start": 0, "end": 165, "kind": "walk", "to": "greet_stop"},
                    {"start": 165, "end": 780, "kind": "hold"},
                ],
                "action": [{"start": 385, "end": 465, "key": "00_Yes"}],
                "lookAt": [{"start": 24, "end": 780, "target": {"kind": "actorEyes", "id": "fuyuko"}, "follow": "eyesFirst"}],
                "expression": [
                    {"start": 0, "end": 495, "preset": "Preset_Reset_00"},
                    {"start": 495, "end": 620, "preset": "Preset_Smile_00"},
                    {"start": 620, "end": 780, "preset": "Preset_Reset_00"},
                ],
                "speech": [{"start": 410, "end": 580, "line": "to_walk_reply", "text": "早啊，冬优子。我刚买完饮料过来。", "pace": "normal"}],
            },
            {
                "actor": "fuyuko",
                "move": [{"start": 0, "end": 780, "kind": "hold"}],
                "action": [{"start": 95, "end": 405, "key": "chara_initial_wavehands01"}],
                "lookAt": [{"start": 0, "end": 780, "target": {"kind": "actorEyes", "id": "toru"}, "follow": "eyesFirst"}],
                "expression": [
                    {"start": 0, "end": 170, "preset": "Preset_Reset_00"},
                    {"start": 170, "end": 310, "preset": "Preset_Smile_00"},
                    {"start": 310, "end": 780, "preset": "Preset_Reset_00"},
                ],
                "speech": [{"start": 190, "end": 340, "line": "fu_walk_greet", "text": "透，这边这边！等你一会儿了。", "pace": "normal"}],
            },
        ],
    }
    return script, walk_anchors


def run_all() -> int:
    catalog = DramaCatalog()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    failures: list[str] = []

    print(f"Loaded catalog joint snapshot: {catalog.joint_snapshot}")
    print(f"Certified cameras: {sorted(catalog.cameras.keys())} | Obstacles: {len(catalog.obstacles)}")

    # --- Positive 1: Standing 2-idol dialogue ---
    s1, stage_anchors = build_standing_sample(catalog)
    (OUT_DIR / "sample_standing_script.json").write_text(json.dumps(s1, indent=2, ensure_ascii=False), encoding="utf-8")
    p1, r1 = compile_drama_script(s1, catalog, custom_anchors=stage_anchors)
    (OUT_DIR / "sample_standing_plan.json").write_text(json.dumps(p1, indent=2, ensure_ascii=False), encoding="utf-8")
    (OUT_DIR / "sample_standing_report.json").write_text(json.dumps(r1, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\n[POS 1] sample_standing ->", r1["status"], "| previewTag:", r1["previewTag"])
    print("  worstFrames:", json.dumps(r1["worstFrames"], ensure_ascii=False))
    print("  open-up yaws: fuyuko=", p1["actors"]["fuyuko"]["perFrame"]["yawDeg"][0], "toru=", p1["actors"]["toru"]["perFrame"]["yawDeg"][0])
    if r1["status"] != "PASS" or r1["gates"]["G12"]["status"] != "PENDING_STEP3_RUNTIME_REPLAY" or r1["gates"]["G14"]["status"] != "PENDING_STEP3_RUNTIME_REPLAY":
        failures.append(f"POS 1 failed: {r1['status']} issues={ {k:v['issues'] for k,v in r1['gates'].items() if v['issues']} }")

    # --- Positive 2: Walk-in + greeting dialogue ---
    s2, walk_anchors = build_walkin_sample(catalog)
    (OUT_DIR / "sample_walkin_script.json").write_text(json.dumps(s2, indent=2, ensure_ascii=False), encoding="utf-8")
    p2, r2 = compile_drama_script(s2, catalog, custom_anchors=walk_anchors)
    (OUT_DIR / "sample_walkin_plan.json").write_text(json.dumps(p2, indent=2, ensure_ascii=False), encoding="utf-8")
    (OUT_DIR / "sample_walkin_report.json").write_text(json.dumps(r2, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\n[POS 2] sample_walkin ->", r2["status"], "| previewTag:", r2["previewTag"])
    print("  worstFrames:", json.dumps(r2["worstFrames"], ensure_ascii=False))
    print("  open-up yaws (end): toru=", p2["actors"]["toru"]["perFrame"]["yawDeg"][-1], "fuyuko=", p2["actors"]["fuyuko"]["perFrame"]["yawDeg"][-1])
    walk_segs = [seg for seg in p2["actors"]["toru"]["bodySegments"] if seg.get("role") == "walk"]
    print("  toru walk segment:", walk_segs)
    if r2["status"] != "PASS" or not walk_segs or walk_segs[0]["rootMotionSource"] != "hipsCurve":
        failures.append(f"POS 2 failed: {r2['status']} issues={ {k:v['issues'] for k,v in r2['gates'].items() if v['issues']} }")

    # --- Negative Tests T1..T7 ---
    def expect_blocked(name: str, script_mod: dict, expected_gate: str, custom_anc: dict | None = None) -> None:
        _, rep = compile_drama_script(script_mod, catalog, custom_anchors=custom_anc)
        got_status = rep["status"]
        gate_status = rep["gates"][expected_gate]["status"]
        issues = rep["gates"][expected_gate]["issues"]
        ok = (got_status == "BLOCKED" and gate_status == "BLOCKED" and len(issues) > 0)
        mark = "OK" if ok else "FAIL"
        msg = issues[0]["message"] if issues else f"(all blocked gates: {[k for k,v in rep['gates'].items() if v['status']=='BLOCKED']})"
        print(f"[{mark}] {name} -> status={got_status}, {expected_gate}={gate_status} | {msg}")
        if not ok:
            failures.append(f"{name} did not block on {expected_gate}: status={got_status}")

    # T1: Preset_LittleSmile_25 excluded from default whitelist -> G10 BLOCKED
    t1 = copy.deepcopy(s1)
    t1["tracks"][0]["expression"] = [{"start": 0, "end": 720, "preset": "Preset_LittleSmile_25"}]
    expect_blocked("T1_LittleSmile25_Rejected", t1, "G10", custom_anc=stage_anchors)

    # T2: Too-short wavehands01 (186 frames < 280 min) -> G07 BLOCKED
    t2 = copy.deepcopy(s1)
    t2["tracks"][0]["action"] = [{"start": 90, "end": 276, "key": "chara_initial_wavehands01"}]
    expect_blocked("T2_Wavehands_TooShort_186f", t2, "G07", custom_anc=stage_anchors)

    # T3: Overlapping dialogue windows -> G11 BLOCKED
    t3 = copy.deepcopy(s1)
    t3["tracks"][1]["speech"][0]["start"] = 240
    t3["tracks"][1]["speech"][0]["end"] = 380
    expect_blocked("T3_Overlapping_Speech", t3, "G11", custom_anc=stage_anchors)

    # T4: audioAligned without alignment tracks -> G11 BLOCKED
    t4 = copy.deepcopy(s1)
    t4["speechMode"] = "audioAligned"
    expect_blocked("T4_AudioAligned_MissingTrack", t4, "G11", custom_anc=stage_anchors)

    # T5: Anchor colliding with sofa_wood / table_wood1 -> G03 BLOCKED
    t5 = copy.deepcopy(s1)
    ground = float(catalog.scene["floor"]["bounds"]["max"][1])
    bad_anc = dict(stage_anchors)
    bad_anc["bad_sofa_spot"] = {"key": "bad_sofa_spot", "feet": [0.10, ground, -1.50], "facing": [0.0, 0.0, 1.0]}
    t5["cast"][0]["anchor"] = "bad_sofa_spot"
    t5["cast"][0]["facing"] = "default"
    expect_blocked("T5_Sofa_Collision", t5, "G03", custom_anc=bad_anc)

    # T6: Simultaneous full-body walk + full-body wavehands01 -> G08 BLOCKED
    t6 = copy.deepcopy(s2)
    t6["tracks"][0]["action"] = [{"start": 40, "end": 360, "key": "chara_initial_wavehands01"}]
    expect_blocked("T6_Walk_Plus_Wave_Conflict", t6, "G08", custom_anc=walk_anchors)

    # T7: Gaze target > 38 deg without turn -> G09 BLOCKED
    t7 = copy.deepcopy(s1)
    t7["cast"][0]["facing"] = "south"  # facing -Z while Toru is at +X (~90 deg away!)
    expect_blocked("T7_Gaze_Exceeds_38deg", t7, "G09", custom_anc=stage_anchors)

    print("\n=== SUMMARY ===")
    if failures:
        print(f"FAILED ({len(failures)}):")
        for f in failures:
            print("  -", f)
        return 1
    print("ALL 2 POSITIVE SAMPLES + 7 ADVERSARIAL NEGATIVE GATES PASSED (9/9)!")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_all())
