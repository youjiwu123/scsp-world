"""M1 Dual-Layer Schema & Backward-Compatibility Verification Suite (pure offline, zero Unity)."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

ROOT = Path(r"D:\283_World\tools")
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from prism_drama_compiler.schema_validator import (
    load_schema,
    validate_json_schema,
    validate_timeline_m1_invariants,
)

DOCS = Path(r"D:\283_World\docs")
SAMPLES_V2 = Path(r"D:\283_World\tools\prism_drama_compiler\samples_out")
SAMPLES_M1 = Path(r"D:\283_World\tools\prism_drama_compiler\samples_m1")


def main() -> int:
    s_script = load_schema(DOCS / "prism_drama_script.schema.json")
    s_timeline = load_schema(DOCS / "prism_drama_timeline.schema.json")
    s_catalog = load_schema(DOCS / "prism_motion_and_grip_catalog.schema.json")

    failures: list[str] = []

    def check_pass(label: str, data: dict, schema: dict, check_invariants: bool = False):
        errs = validate_json_schema(data, schema)
        if check_invariants:
            errs.extend(validate_timeline_m1_invariants(data))
        if errs:
            failures.append(f"[EXPECTED PASS] {label}: {errs[:5]}")
            print(f"  FAIL {label}: {errs[:3]}")
        else:
            print(f"  PASS {label}")

    def check_reject(label: str, data: dict, schema: dict, check_invariants: bool = False):
        errs = validate_json_schema(data, schema)
        if check_invariants:
            errs.extend(validate_timeline_m1_invariants(data))
        if not errs:
            failures.append(f"[EXPECTED REJECT] {label}: unexpectedly passed!")
            print(f"  FAIL {label}: unexpectedly passed")
        else:
            print(f"  PASS (rejected as expected) {label} -> {errs[0]}")

    print("=== 1. Backward Compatibility (Existing v1.0 Scripts & v2.0 Timelines) ===")
    for fn in ("sample_standing_script.json", "sample_walkin_script.json"):
        check_pass(f"legacy_v1_0/{fn}", json.loads((SAMPLES_V2 / fn).read_text(encoding="utf-8")), s_script)
    for fn in ("sample_standing_timeline_v2.json", "sample_walkin_timeline_v2.json"):
        check_pass(f"legacy_v2_0/{fn}", json.loads((SAMPLES_V2 / fn).read_text(encoding="utf-8")), s_timeline, check_invariants=True)

    print("\n=== 2. New M1 Golden Samples (3 Intent v1.1 + 3 Compiled 7-Layer v2.1 + Grip Catalog) ===")
    for stem in ("golden_01_standing_chat", "golden_02_walkin_turn", "golden_03_sofa_mug_talk"):
        sc = json.loads((SAMPLES_M1 / f"{stem}_script.json").read_text(encoding="utf-8"))
        tl = json.loads((SAMPLES_M1 / f"{stem}_timeline_v2_1.json").read_text(encoding="utf-8"))
        check_pass(f"m1_intent/{stem}", sc, s_script)
        check_pass(f"m1_timeline/{stem}", tl, s_timeline, check_invariants=True)

    gcat = json.loads((SAMPLES_M1 / "golden_grip_catalog_v1.json").read_text(encoding="utf-8"))
    check_pass("m1_catalog/golden_grip_catalog_v1", gcat, s_catalog)

    m2_cat_path = DOCS / "drama_catalog_v1" / "motion_catalog_m2_full.json"
    if m2_cat_path.exists():
        m2_cat = json.loads(m2_cat_path.read_text(encoding="utf-8"))
        check_pass("m2_catalog/motion_catalog_m2_full", m2_cat, s_catalog)

    print("\n=== 3. Adversarial Negative Tests (Hard Redlines & Channel Ownership) ===")
    g3_tl = json.loads((SAMPLES_M1 / "golden_03_sofa_mug_talk_timeline_v2_1.json").read_text(encoding="utf-8"))

    # Neg 1: humanoidOffsetEvents illegally touching head (owned by LookAt!)
    neg1 = copy.deepcopy(g3_tl)
    neg1["actors"]["fuyuko"]["humanoidOffsetEvents"][1]["upperBodyOffsets"]["head"] = [5.0, 0.0, 0.0]
    check_reject("neg1_forbid_head_in_humanoidOffset", neg1, s_timeline, True)

    # Neg 2: overlayEvents trying to enable RightHandIK (allowHandIK=true)
    neg2 = copy.deepcopy(g3_tl)
    neg2["actors"]["fuyuko"]["overlayEvents"][3]["allowHandIK"] = True
    check_reject("neg2_forbid_handIK_on_overlay", neg2, s_timeline, True)

    # Neg 3: prop worldScaleLocked != [1,1,1] (SetParent scale leak!)
    neg3 = copy.deepcopy(g3_tl)
    neg3["propTimelineEvents"][1]["worldScaleLocked"] = [0.855, 0.855, 0.855]
    check_reject("neg3_forbid_prop_scale_leak", neg3, s_timeline, True)

    # Neg 4: Arm IK maxReachRatio > 0.96
    neg4 = copy.deepcopy(g3_tl)
    neg4["actors"]["fuyuko"]["armIkEvents"][0]["maxReachRatio"] = 1.05
    check_reject("neg4_forbid_arm_overstretch", neg4, s_timeline, True)

    # Neg 5: Eye bone rotation enabled
    neg5 = copy.deepcopy(g3_tl)
    neg5["actors"]["fuyuko"]["eyeLookAtDriver"]["boneRotationForbidden"] = False
    check_reject("neg5_forbid_eye_bone_rotation", neg5, s_timeline, True)

    # Neg 6: Tabletop prop without G7 enabled
    neg6 = copy.deepcopy(g3_tl)
    neg6["tabletopClearanceG7"]["enabled"] = False
    check_reject("neg6_require_G7_on_tabletop_prop", neg6, s_timeline, True)

    # Neg 7: Neck overlay overlapping lookAtEvents (channel collision)
    neg7 = copy.deepcopy(g3_tl)
    neg7["actors"]["fuyuko"]["overlayEvents"].append({
        "layerIndex": 3, "mask": "Neck", "allowHandIK": False,
        "startFrame": 100, "endFrame": 150, "clip": "chara_initial_wait06b_lp",
        "hash": "DUMMY", "loop": True, "fadeInFrames": 6, "fadeOutFrames": 6, "rate": 100
    })
    check_reject("neg7_forbid_neck_overlay_vs_lookAt_collision", neg7, s_timeline, True)

    # Neg 8: catalog optionalUpperBodyComp illegally touching head/hips/neck
    neg8 = copy.deepcopy(gcat)
    neg8["gripPresets"][2]["optionalUpperBodyComp"]["head"] = [3.0, 0.0, 0.0]
    check_reject("neg8_forbid_head_in_catalog_optionalUpperBodyComp", neg8, s_catalog, False)

    neg9 = copy.deepcopy(gcat)
    neg9["gripPresets"][2]["optionalUpperBodyComp"]["hips"] = [0.0, 5.0, 0.0]
    check_reject("neg9_forbid_hips_in_catalog_optionalUpperBodyComp", neg9, s_catalog, False)

    print(f"\n=== M1 SCHEMA SUITE RESULT: {len(failures)} failures ===")
    if failures:
        for f in failures:
            print("  ERROR:", f)
        return 1
    print("ALL M1 SCHEMA, BACKWARD-COMPATIBILITY & ADVERSARIAL REDLINE TESTS PASSED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
