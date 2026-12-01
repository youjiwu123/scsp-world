"""Verification tests for DramaTimeline v2.0 lightweight event compiler (P0 + P2 + P3)."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

ROOT = Path(r"D:\283_World\tools")
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from prism_drama_compiler import DramaCatalog, compile_drama_timeline_v2
from prism_drama_compiler.tests.test_compiler_gates import build_standing_sample, build_walkin_sample

OUT_DIR = Path(r"D:\283_World\tools\prism_drama_compiler\samples_out")


def run_v2_tests() -> int:
    catalog = DramaCatalog()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    failures: list[str] = []

    for name, builder in (("sample_standing", build_standing_sample), ("sample_walkin", build_walkin_sample)):
        script, custom_anchors = builder(catalog)
        tl, rep = compile_drama_timeline_v2(script, catalog, custom_anchors=custom_anchors)
        out_tl = OUT_DIR / f"{name}_timeline_v2.json"
        out_rep = OUT_DIR / f"{name}_timeline_v2_report.json"
        out_tl.write_text(json.dumps(tl, indent=2, ensure_ascii=False), encoding="utf-8")
        out_rep.write_text(json.dumps(rep, indent=2, ensure_ascii=False), encoding="utf-8")

        size_kb = out_tl.stat().st_size / 1024.0
        has_per_frame = any("perFrame" in a for a in tl.get("actors", {}).values())
        shots = tl.get("cameraEvents", [])
        fovs = [s["fovStart"] for s in shots]
        print(f"\n[V2 {name}] status={rep['status']} | size={size_kb:.1f} KB | shots={len(shots)} | fovs={fovs} | G13={rep['gates']['G13']['status']}")
        for s in shots:
            print(f"   - {s['shotId']}: [{s['startFrame']},{s['endFrame']}) {s['shotType']} FOV {s['fovStart']}->{s['fovEnd']} nearClip={s['nearClip']} swayReset={s['swayReset']}")

        if rep["status"] != "PASS":
            failures.append(f"{name}: status={rep['status']} issues={ {k: v['issues'] for k, v in rep['gates'].items() if v['issues']} }")
        if has_per_frame:
            failures.append(f"{name}: perFrame still present in v2 timeline!")
        if size_kb > 35.0:
            failures.append(f"{name}: timeline too large ({size_kb:.1f} KB > 35 KB)")
        if not shots or any(not (10.0 <= s["fovStart"] <= 22.0) for s in shots):
            failures.append(f"{name}: cameraEvents failed SCSP telephoto FOV bounds: {fovs}")

    # Spot-check adversarial negative gate preservation under v2
    s1, stage_anchors = build_standing_sample(catalog)
    t1 = copy.deepcopy(s1)
    t1["tracks"][0]["expression"] = [{"start": 0, "end": 720, "preset": "Preset_LittleSmile_25"}]
    _, r1 = compile_drama_timeline_v2(t1, catalog, custom_anchors=stage_anchors)
    if r1["status"] != "BLOCKED" or r1["gates"]["G10"]["status"] != "BLOCKED":
        failures.append("V2_T1_LittleSmile25 did not block on G10")
    else:
        print("\n[OK] V2_T1_LittleSmile25_Rejected -> G10 BLOCKED")

    t2 = copy.deepcopy(s1)
    t2["speechMode"] = "audioAligned"
    _, r2 = compile_drama_timeline_v2(t2, catalog, custom_anchors=stage_anchors)
    if r2["status"] != "BLOCKED" or r2["gates"]["G11"]["status"] != "BLOCKED":
        failures.append("V2_T2_AudioAligned_MissingTrack did not block on G11")
    else:
        print("[OK] V2_T2_AudioAligned_MissingTrack -> G11 BLOCKED")

    print("\n=== V2 SUMMARY ===")
    if failures:
        print(f"FAILED ({len(failures)}):")
        for f in failures:
            print("  -", f)
        return 1
    print("ALL DRAMA TIMELINE V2 LIGHTWEIGHT COMPILER & TELEPHOTO G13 TESTS PASSED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_v2_tests())
