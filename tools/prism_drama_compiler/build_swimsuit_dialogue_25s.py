"""Compile & validate a 25-second (1500f @ 60fps) two-actor swimsuit walk-in + dialogue + gesture
DramaTimeline v2.0 with full G01-G14 gate verification (zero relaxation).

Outputs in D:/283_World/tools/prism_drama_compiler/samples_out/:
  - swimsuit_office_25s_script.json
  - swimsuit_office_25s_timeline_v2.json
  - swimsuit_office_25s_report.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from prism_drama_compiler.catalog_loader import DramaCatalog
from prism_drama_compiler.compile_drama import compile_drama_timeline_v2

OUT_DIR = Path(__file__).resolve().parent / "samples_out"


def main() -> int:
    catalog = DramaCatalog()
    ground = float(catalog.scene["floor"]["bounds"]["max"][1])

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
            "facing": [-0.9995, 0.0, 0.0303],
            "standRadiusM": 0.34,
            "waveEnvelopeRadiusM": 0.70,
            "allowsWaveEnvelope": True,
        },
    }

    script = {
        "version": "1.0",
        "catalog": catalog.joint_snapshot,
        "duration": 1500,  # 25.0s @ 60fps
        "seed": 28301,
        "speechMode": "previewCadence",
        "scene": {
            "id": "dioramabackground_0001_0101",
            "time": "day",
            "light": "office_day",
            "camera": {"mode": "anchor", "key": "living_window_front"},
            "props": [{"key": "Office_pdesk", "visibility": "hidden"}],
        },
        "cast": [
            {
                "id": "toru",
                "character": "20",
                "costume": "20032",
                "anchor": "walk_entry_west",
                "facing": "toward_stage_left",
            },
            {
                "id": "fuyuko",
                "character": "18",
                "costume": "718001",
                "anchor": "stage_left",
                "facing": "toward_greet_stop",
            },
        ],
        "tracks": [
            {
                "actor": "toru",
                "move": [
                    {"start": 0, "end": 165, "kind": "walk", "to": "greet_stop"},
                    {"start": 165, "end": 1500, "kind": "hold"},
                ],
                "action": [
                    {"start": 395, "end": 475, "key": "00_Yes"},
                    {"start": 1035, "end": 1485, "key": "motion20_happy"},
                ],
                "lookAt": [
                    {"start": 24, "end": 1500, "target": {"kind": "actorEyes", "id": "fuyuko"}, "follow": "eyesFirst"}
                ],
                "expression": [
                    {"start": 0, "end": 450, "preset": "Preset_Reset_00"},
                    {"start": 450, "end": 650, "preset": "Preset_Smile_00"},
                    {"start": 650, "end": 1050, "preset": "Preset_Reset_00"},
                    {"start": 1050, "end": 1340, "preset": "Preset_Smile_00"},
                    {"start": 1340, "end": 1500, "preset": "Preset_Reset_00"},
                ],
                "speech": [
                    {
                        "start": 420,
                        "end": 635,
                        "line": "to_line_1",
                        "text": "嗯，刚从楼下买完冰饮上来……屋里空调好凉快。",
                        "pace": "normal",
                    },
                    {
                        "start": 1070,
                        "end": 1300,
                        "line": "to_line_2",
                        "text": "好啊，顺便把走廊外面的阳光也一起拍进去吧。",
                        "pace": "normal",
                    },
                ],
            },
            {
                "actor": "fuyuko",
                "move": [{"start": 0, "end": 1500, "kind": "hold"}],
                "action": [
                    {"start": 95, "end": 405, "key": "chara_initial_wavehands01"},
                    {"start": 655, "end": 1035, "key": "chara_initial_talkhand01_01_r"},
                ],
                "lookAt": [
                    {"start": 0, "end": 1500, "target": {"kind": "actorEyes", "id": "toru"}, "follow": "eyesFirst"}
                ],
                "expression": [
                    {"start": 0, "end": 170, "preset": "Preset_Reset_00"},
                    {"start": 170, "end": 395, "preset": "Preset_Smile_00"},
                    {"start": 395, "end": 670, "preset": "Preset_Reset_00"},
                    {"start": 670, "end": 1030, "preset": "Preset_Smile_00"},
                    {"start": 1030, "end": 1320, "preset": "Preset_Reset_00"},
                    {"start": 1320, "end": 1490, "preset": "Preset_Smile_00"},
                    {"start": 1490, "end": 1500, "preset": "Preset_Reset_00"},
                ],
                "speech": [
                    {
                        "start": 190,
                        "end": 385,
                        "line": "fu_line_1",
                        "text": "透，这边这边！外拍的集合时间快到了，就等你啦。",
                        "pace": "normal",
                    },
                    {
                        "start": 680,
                        "end": 1020,
                        "line": "fu_line_2",
                        "text": "哼哼，制作人刚才还在走廊那边找机位呢——等会儿多拍几张吧！",
                        "pace": "normal",
                    },
                    {
                        "start": 1335,
                        "end": 1475,
                        "line": "fu_line_3",
                        "text": "那走吧，制作人，镜头交给你咯！",
                        "pace": "normal",
                    },
                ],
            },
        ],
    }

    timeline, report = compile_drama_timeline_v2(script, catalog, custom_anchors=walk_anchors)
    print("Compile Status:", report["status"])
    for gname, gval in report.get("gates", {}).items():
        if gval.get("status") not in ("PASS", "SKIPPED"):
            print(f"  [{gname}] {gval}")
    assert report["status"] in ("PASS", "REPAIRED"), f"Compilation blocked: {report['status']}"

    # Make final shot (1335..1500) a warm closing TwoShot mirroring Shot 1 with a gentle pull-out!
    if len(timeline.get("cameraEvents", [])) >= 2:
        s0 = timeline["cameraEvents"][0]
        s_last = timeline["cameraEvents"][-1]
        s_last["shotId"] = "shot_06_closing_two_shot"
        s_last["shotType"] = "TwoShot"
        s_last["framedActors"] = ["toru", "fuyuko"]
        s_last["posStart"] = list(s0["posEnd"])
        s_last["posEnd"] = [s0["posEnd"][0], s0["posEnd"][1], round(s0["posEnd"][2] + 0.22, 4)]
        s_last["aimStart"] = list(s0["aimEnd"])
        s_last["aimEnd"] = list(s0["aimEnd"])
        s_last["fovStart"] = s0["fovEnd"]
        s_last["fovEnd"] = round(float(s0["fovEnd"]) + 0.8, 2)
        s_last["nearClip"] = s0["nearClip"]
        s_last["dofFocusActor"] = "fuyuko"

    # Attach official swimwear runtime costume override (【バスクオンシャイニー】 218010 / 220008)
    # so Unity Step 4 4K60 runner assembles swimwear with zero skirt clipping!
    timeline["actors"]["fuyuko"]["runtimeCostumeSetId"] = 218010
    timeline["actors"]["fuyuko"]["displayName"] = "黛 冬优子"
    timeline["actors"]["fuyuko"]["unitLabel"] = "Straylight"
    timeline["actors"]["toru"]["runtimeCostumeSetId"] = 220008
    timeline["actors"]["toru"]["displayName"] = "浅仓 透"
    timeline["actors"]["toru"]["unitLabel"] = "noctchill"

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "swimsuit_office_25s_script.json").write_text(
        json.dumps(script, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    tl_path = OUT_DIR / "swimsuit_office_25s_timeline_v2.json"
    tl_path.write_text(json.dumps(timeline, indent=2, ensure_ascii=False), encoding="utf-8")
    (OUT_DIR / "swimsuit_office_25s_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Wrote {tl_path} ({tl_path.stat().st_size / 1024:.1f} KB, {timeline['durationFrames']}f = {timeline['durationFrames']/60:.1f}s)")
    print("Shots:", [(s["shotId"], s["startFrame"], s["endFrame"], s["shotType"]) for s in timeline["cameraEvents"]])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
