"""M2 Offline Motion Catalog Aggregator & Unity Physics Merger.

Subcommands:
  --build-base   : Aggregate 01~05 full audit JSONs + official-current-index.json into
                   motion_catalog_m2_full.json (896 families + walk/turn oneshots + 123 sitwait admot +
                   8+3 AvatarMasks + 2,073 Chinese semantic summaries + Markov transitions) and emit
                   m2_unity_sample_manifest.json for Batch-1 Unity incremental sampling.
  --merge-unity  : Merge Unity's m2_unity_physics_samples.json back into motion_catalog_m2_full.json
                   and validate strictly against prism_motion_and_grip_catalog.schema.json.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

TOOLS_ROOT = Path(r"D:\283_World\tools")
if str(TOOLS_ROOT) not in sys.path:
    sys.path.insert(0, str(TOOLS_ROOT))

from prism_drama_compiler.schema_validator import load_schema, validate_json_schema

DOCS_DIR = Path(r"D:\283_World\docs")
CATALOG_DIR = DOCS_DIR / "drama_catalog_v1"
AUDIT_DIR = CATALOG_DIR / "motion_driver_full_audit"
SAMPLES_M1 = TOOLS_ROOT / "prism_drama_compiler" / "samples_m1"

INDEX_PATH = Path(r"D:\SCSPDownloader\SCSPDownloader\official-current-index.json")
CACHE_DIR = Path(r"D:\SCSPDownloader\SCSPDownloader\.scsp-cache")

OUT_CATALOG = CATALOG_DIR / "motion_catalog_m2_full.json"
OUT_MANIFEST = CATALOG_DIR / "m2_unity_sample_manifest.json"
UNITY_SAMPLES_PATH = CATALOG_DIR / "m2_unity_physics_samples.json"
SCHEMA_PATH = DOCS_DIR / "prism_motion_and_grip_catalog.schema.json"

SIG_MAP = {
    "in+lp+out": "in_lp_out",
    "in+lp": "in_lp",
    "lp": "lp_only",
    "lp+out": "lp_out",
    "in+out": "in_out",
    "in": "in_only",
    "out": "oneshot",
}


def _sanitize_id(raw: str) -> str:
    s = re.sub(r"[^A-Za-z0-9_.-]", "_", raw.strip())
    if not s or not re.match(r"^[A-Za-z0-9_]", s):
        s = "m_" + s
    return s[:96]


def _infer_posture(fid: str) -> str:
    fl = fid.lower()
    if any(k in fl for k in ("sitwait", "sitphone", "sitread", "siteat", "sitwatch", "sitwave", "sit_")):
        return "sit"
    if any(k in fl for k in ("walk", "runstop", "run_")):
        return "walk"
    if "turn" in fl:
        return "turn"
    if any(k in fl for k in ("drinkr", "drinkl", "drinkw", "takeb", "takec", "handsout", "rhandout", "rhandforward", "extendhand", "give_")):
        return "overlayOnly"
    return "stand"


def _infer_motion_type(fid: str) -> str:
    fl = fid.lower()
    m = re.search(r"(?:wait|sitwait|sitphonewait|sitwatch|phonewait|phone|jump|wavehands|talkhand\d+_|nod\d+_)(0[1-6])", fl)
    if m:
        return m.group(1)
    m2 = re.search(r"_0([1-6])(?:$|_)", fl)
    if m2:
        return "0" + m2.group(1)
    return "shared"


def _infer_exit_policy(completeness: str, fid: str) -> str:
    if completeness in ("in_lp_out", "lp_out", "in_out"):
        return "playClipOut"
    if completeness == "lp_only" and any(k in fid.lower() for k in ("wait", "sit")):
        return "holdUntilNextClip"
    if completeness in ("in_lp", "in_only", "lp_only"):
        return "fadeToPostureIdle_30f"
    return "fadeToPostureIdle_30f"


def _infer_allowed_layers(fid: str, posture: str, adv2_mask_clips: Dict[str, set]) -> List[str]:
    layers: List[str] = []
    if posture != "overlayOnly":
        layers.append("fullBody")
    fl = fid.lower()
    # Check official ADV v2 mask usage
    if any(fl in adv2_mask_clips.get("UpperBody", set()) for _ in [0]):
        layers.append("UpperBody")
    if fl in adv2_mask_clips.get("RightShoulder", set()) or "drinkr" in fl or "rhand" in fl or "handsout" in fl or "micr" in fl:
        layers.append("RightShoulder")
    if fl in adv2_mask_clips.get("LeftShoulder", set()) or "drinkl" in fl or "lhand" in fl or "handsout" in fl or "micl" in fl:
        layers.append("LeftShoulder")
    if fl in adv2_mask_clips.get("RightHand", set()) or "takeb" in fl or "takec" in fl:
        layers.append("RightFingersOnly")
    if fl in adv2_mask_clips.get("LeftHand", set()) or "takeb" in fl:
        layers.append("LeftFingersOnly")
    if fl in adv2_mask_clips.get("BothHands", set()):
        layers.append("BothFingersOnly")
    if not layers:
        layers = ["fullBody", "UpperBody"]
    return list(dict.fromkeys(layers))


def _infer_semantic_tags(fid: str, posture: str, top_presets: List[str]) -> List[str]:
    tags = [posture]
    fl = fid.lower()
    kw_map = {
        "sitwait": "sit_idle", "wait": "idle", "happy": "happy", "sad": "sad", "angry": "angry",
        "shy": "shy", "surprise": "surprise", "nod": "nod", "wave": "wave", "greet": "greet",
        "jump": "jump", "clap": "clap", "walk": "walk", "turn": "turn", "drink": "drink",
        "phone": "phone", "mic": "mic", "read": "read", "write": "write", "eat": "eat",
        "take": "take_prop", "give": "give_prop", "handsout": "reach_hand", "umbrella": "umbrella",
        "talk": "talk_gesture", "bow": "bow", "crossarms": "cross_arms", "akimbo": "akimbo",
    }
    for k, tag in kw_map.items():
        if k in fl:
            tags.append(tag)
    for pr in top_presets[:2]:
        pl = pr.lower()
        if "smile" in pl:
            tags.append("expr_smile")
        elif "sad" in pl:
            tags.append("expr_sad")
        elif "surprise" in pl:
            tags.append("expr_surprise")
        elif "angry" in pl:
            tags.append("expr_angry")
        elif "serious" in pl:
            tags.append("expr_serious")
    return list(dict.fromkeys(tags))


def load_index_anim_map() -> Dict[str, Dict[str, str]]:
    """Map lowercase clip stem (without .anim) -> {indexName, hash, cachedLocally}."""
    idx = json.loads(INDEX_PATH.read_text(encoding="utf-8"))["entries"]
    amap: Dict[str, Dict[str, Any]] = {}
    for e in idx:
        nm = e["name"]
        bn = nm.rsplit("/", 1)[-1]
        if not bn.lower().endswith(".anim"):
            continue
        stem = bn[:-5].lower()
        fh = e["file"]
        cached = (CACHE_DIR / fh).exists()
        # Prefer cached entry if duplicates exist
        if stem not in amap or (cached and not amap[stem]["cachedLocally"]):
            amap[stem] = {"indexName": nm, "basename": bn[:-5], "hash": fh, "cachedLocally": cached}
    return amap


def build_base() -> int:
    print("[M2] Loading 01~05 audit JSONs and official index...")
    j1 = json.loads((AUDIT_DIR / "01_asset_4bucket_catalog.json").read_text(encoding="utf-8"))
    j3 = json.loads((AUDIT_DIR / "03_motionsequence_transitions_and_types.json").read_text(encoding="utf-8"))
    j4 = json.loads((AUDIT_DIR / "04_admot_masks_and_hand_driver_audit.json").read_text(encoding="utf-8"))
    j5 = json.loads((AUDIT_DIR / "05_semantic_alignment_and_orphans.json").read_text(encoding="utf-8"))
    grip_ref = json.loads((SAMPLES_M1 / "golden_grip_catalog_v1.json").read_text(encoding="utf-8"))
    anim_map = load_index_anim_map()

    sem_src: Dict[str, Any] = j5["adv1_actions_semantic_catalog"]
    action_counts: Dict[str, int] = {k.lower(): int(v) for k, v in j3.get("all_body_action_counts", {}).items()}

    # Build ADV v2 mask -> set of family stems seen on that mask
    adv2_mask_clips: Dict[str, set] = {}
    for mname, mdata in j4.get("avatar_mask_usage_in_adv2_playables", {}).items():
        stems = set()
        for cname in mdata.get("top_50_clips_on_this_mask", {}).keys():
            stems.add(re.sub(r"_(in|lp|loop|out)$", "", cname.lower()))
        adv2_mask_clips[mname] = stems

    # 1. AvatarMasks: 8 official + 3 M0/M1 derived FingersOnly masks
    avatar_masks: List[Dict[str, Any]] = []
    for mname, md in j4["avatar_masks_full"].items():
        parts = md["enabled_humanoid_parts"]
        has_hand_ik = ("LeftHandIK" in parts) or ("RightHandIK" in parts)
        avatar_masks.append({
            "maskId": mname,
            "kind": "official",
            "indexName": md["index_name"],
            "fileHash": md["file_hash"],
            "cab": md["cab"],
            "enabledHumanoidParts": parts,
            "handIkEnabled": has_hand_ik,
            "recommendedForM1": mname not in ("RightHand", "LeftHand", "BothHands", "All"),
        })
    for mname, parts in (
        ("RightFingersOnly", ["RightFingers"]),
        ("LeftFingersOnly", ["LeftFingers"]),
        ("BothFingersOnly", ["LeftFingers", "RightFingers"]),
    ):
        avatar_masks.append({
            "maskId": mname,
            "kind": "derived_fingers_only",
            "enabledHumanoidParts": parts,
            "handIkEnabled": False,
            "recommendedForM1": True,
        })

    # 2. All 123 sitwait admot_dress_* mappings
    admot_sitwait: List[Dict[str, Any]] = []
    for rec in j4["admot_full_catalog"]:
        if rec["category"] not in ("sitwait_dress", "custom_sit_dress"):
            continue
        fh = rec["file_hash"]
        entry: Dict[str, Any] = {
            "clip": rec["basename"].replace(".anim", ""),
            "indexName": rec["name"],
            "fileHash": fh,
            "category": rec["category"],
            "cachedLocally": (CACHE_DIR / fh).exists(),
            "unityVerified": False,
        }
        if "motion_type" in rec:
            entry["motionType"] = rec["motion_type"]
        if "dress_id" in rec:
            entry["dressId"] = rec["dress_id"]
        if "dress_code" in rec:
            entry["dressCode"] = rec["dress_code"]
        admot_sitwait.append(entry)

    # 3. All 896 character body motion families (415 complete + 481 incomplete)
    raw_families = (
        list(j1["character_motion_families_complete_3piece"])
        + list(j1["character_motion_families_incomplete"])
    )
    motion_families: List[Dict[str, Any]] = []
    seen_fids = set()

    def build_clip_ref(cname: str, is_lp: bool) -> Dict[str, Any]:
        info = anim_map.get(cname.lower())
        fh = info["hash"] if info else "MISSING_IN_INDEX"
        cached = bool(info["cachedLocally"]) if info else False
        return {
            "clip": info["basename"] if info else cname,
            "hash": fh,
            "durationFrames": 0,  # 0 = pending Unity measurement (filled in M2 Unity batch!)
            "loop": is_lp,
            "cachedLocally": cached,
            "physicsSampled": False,
            "rootMotionSource": "seatedAnchor" if "sit" in cname.lower() else "inPlace",
        }

    for rf in raw_families:
        fid = _sanitize_id(rf["family_base"])
        if fid in seen_fids:
            continue
        seen_fids.add(fid)
        sig = rf["signature"]
        comp = SIG_MAP.get(sig, "oneshot")
        posture = _infer_posture(fid)
        mtype = _infer_motion_type(fid)
        exit_pol = _infer_exit_policy(comp, fid)
        allowed = _infer_allowed_layers(fid, posture, adv2_mask_clips)

        clips_obj: Dict[str, Any] = {}
        total_calls = 0
        top_chars_cnt: Counter = Counter()
        top_presets_cnt: Counter = Counter()
        zh_lines: List[str] = []

        for part_k, cname in rf["parts"].items():
            key_norm = part_k if part_k in ("in", "lp", "out") else "oneshot"
            clips_obj[key_norm] = build_clip_ref(cname, is_lp=(key_norm == "lp"))
            cl = cname.lower()
            total_calls += action_counts.get(cl, 0)
            sem = sem_src.get(cl)
            if sem:
                for tc in sem.get("top_characters", [])[:3]:
                    top_chars_cnt[tc["name"]] += tc["count"]
                for tp in sem.get("top_same_frame_presets", [])[:3]:
                    top_presets_cnt[tp["preset"]] += tp["count"]
                for zl in sem.get("top_3_typical_zh_lines", [])[:2]:
                    txt = zl.get("zh_text", "").strip()
                    if txt and txt not in zh_lines and len(zh_lines) < 3:
                        zh_lines.append(txt)

        top_chars = [k for k, _ in top_chars_cnt.most_common(4)]
        top_presets = [k for k, _ in top_presets_cnt.most_common(4)]
        sem_tags = _infer_semantic_tags(fid, posture, top_presets)

        entry: Dict[str, Any] = {
            "familyId": fid,
            "posture": posture,
            "motionType": mtype,
            "completeness": comp,
            "exitFallbackPolicy": exit_pol,
            "allowedLayers": allowed,
            "clips": clips_obj,
            "semanticTags": sem_tags,
            "defaultTransitionFrames": 12 if posture == "stand" else (14 if posture == "overlayOnly" else 20),
            "drivenIn": rf.get("driven_in", []),
            "missingParts": rf.get("missing_parts", []),
            "adv1TotalCalls": total_calls,
            "verificationStatus": "pending_m2_unity_sample",
        }
        if posture == "sit" and mtype in ("01", "02", "03", "04", "05", "06"):
            entry["requiresDressAdmotTag"] = f"sitwait{mtype}"
        if top_chars:
            entry["topCharacters"] = top_chars
        if top_presets:
            entry["topPresets"] = top_presets
        if zh_lines:
            entry["sampleZhLines"] = zh_lines
        motion_families.append(entry)

    # 3b. Add essential oneshot walk / turn / walkstop clips (not suffixed with _in/_lp/_out)
    oneshot_walk_turn_cands = []
    for stem, info in sorted(anim_map.items()):
        if not info["cachedLocally"]:
            continue
        if re.search(r"_(in|lp|loop|out)$", stem):
            continue
        if (stem.startswith(("chara_initial_walk", "chara_initial_turn", "motion91_walk", "motion91_run", "chara_initial_runstop"))
                and not any(bad in stem for bad in ("_cut_", "live", "mv"))):
            oneshot_walk_turn_cands.append((action_counts.get(stem, 0), stem, info))
    oneshot_walk_turn_cands.sort(key=lambda x: (-x[0], x[1]))

    added_oneshots = []
    for calls, stem, info in oneshot_walk_turn_cands[:30]:
        fid = _sanitize_id(stem)
        if fid in seen_fids:
            continue
        seen_fids.add(fid)
        posture = "turn" if "turn" in stem else "walk"
        mtype = _infer_motion_type(fid)
        entry = {
            "familyId": fid,
            "posture": posture,
            "motionType": mtype,
            "completeness": "oneshot",
            "exitFallbackPolicy": "fadeToPostureIdle_30f",
            "allowedLayers": ["fullBody"],
            "clips": {"oneshot": build_clip_ref(info["basename"], is_lp=False)},
            "semanticTags": _infer_semantic_tags(fid, posture, []),
            "defaultTransitionFrames": 12,
            "drivenIn": ["ADV1", "ADV2"],
            "missingParts": [],
            "adv1TotalCalls": calls,
            "verificationStatus": "pending_m2_unity_sample",
        }
        motion_families.append(entry)
        added_oneshots.append(fid)

    # 4. Markov transitions (Top 100 outgoing) & Semantic summaries (all 2,073 zh-aligned actions)
    markov_out: Dict[str, Any] = {}
    for k, v in j3.get("markov_top_100_outgoing", {}).items():
        markov_out[k] = {
            "totalOutgoing": int(v["total_outgoing"]),
            "topNext": [
                {"to": item["to"], "count": int(item["count"]), "prob": float(item["prob"])}
                for item in v.get("top_next", [])[:8]
            ],
        }

    sem_out: Dict[str, Any] = {}
    for aid, sv in sem_src.items():
        lines = [zl.get("zh_text", "").strip() for zl in sv.get("top_3_typical_zh_lines", []) if zl.get("zh_text", "").strip()]
        if not lines:
            continue
        sem_out[aid] = {
            "totalCalls": int(sv.get("total_calls", 0)),
            "scenarioCount": int(sv.get("scenario_count", 0)),
            "topCharacters": [c["name"] for c in sv.get("top_characters", [])[:3]],
            "topFaces": [f["face"] for f in sv.get("top_same_frame_faces", [])[:3]],
            "topPresets": [p["preset"] for p in sv.get("top_same_frame_presets", [])[:3]],
            "sampleZhLines": lines[:3],
        }

    # 5. Build Batch-1 Unity Sampling Manifest (strictly meeting all 4 user M2 Batch-1 targets!)
    #   Target 1: All 6 wait01~06 + All 6 sitwait01~06
    #   Target 2: Common walk / turn clips (all cached turn families + top walk/walkstop oneshots)
    #   Target 3: Top 100 high-frequency daily motion families (by adv1TotalCalls)
    #   Target 4: All 123 sitwait admot_dress_* clips
    fam_by_id = {f["familyId"]: f for f in motion_families}
    batch1_fids: List[str] = []

    def add_fam(fid: str):
        if fid in fam_by_id and fid not in batch1_fids:
            batch1_fids.append(fid)

    # Target 1: 6 stand waits + 6 sit waits + M0/M1 essential clips
    for i in range(1, 7):
        add_fam(f"chara_initial_wait0{i}")
        add_fam(f"chara_initial_sitwait0{i}")
    for must_fid in ("chara_initial_wavehands01", "chara_initial_drinkr_01", "chara_initial_takeb_far", "motion20_wait_a", "motion91_walkstop"):
        add_fam(must_fid)

    # Target 2: Common walk & turn families (including chara_initial_turn*!)
    walk_turn_fams = [
        f for f in motion_families
        if f["posture"] in ("walk", "turn")
        and any(c.get("cachedLocally") for c in f["clips"].values())
    ]
    walk_turn_fams.sort(key=lambda f: (-f.get("adv1TotalCalls", 0), f["familyId"]))
    for f in walk_turn_fams[:25]:
        add_fam(f["familyId"])

    # Target 3: Top 100 high-frequency daily motion families (by adv1TotalCalls, cached locally)
    ranked_daily = sorted(
        [f for f in motion_families if any(c.get("cachedLocally") for c in f["clips"].values())],
        key=lambda f: (-f.get("adv1TotalCalls", 0), f["familyId"]),
    )
    top100_added = 0
    for f in ranked_daily:
        if top100_added >= 100:
            break
        if f["familyId"] not in batch1_fids:
            batch1_fids.append(f["familyId"])
        top100_added += 1

    # Flatten unique cached clips to sample in Unity + record family seam pairs
    clips_to_sample: List[Dict[str, Any]] = []
    seen_clip_keys = set()
    family_seam_specs: List[Dict[str, Any]] = []
    missing_cache_clips: List[Dict[str, str]] = []

    for fid in batch1_fids:
        fam = fam_by_id[fid]
        parts_map = {}
        for pk, cref in fam["clips"].items():
            ck = cref["clip"].lower()
            parts_map[pk] = cref["clip"]
            if not cref.get("cachedLocally"):
                missing_cache_clips.append({"familyId": fid, "part": pk, "clip": cref["clip"], "hash": cref["hash"]})
                continue
            if ck not in seen_clip_keys:
                seen_clip_keys.add(ck)
                clips_to_sample.append({
                    "clip": cref["clip"],
                    "hash": cref["hash"],
                    "familyId": fid,
                    "part": pk,
                    "posture": fam["posture"],
                    "motionType": fam["motionType"],
                })
        family_seam_specs.append({
            "familyId": fid,
            "posture": fam["posture"],
            "motionType": fam["motionType"],
            "completeness": fam["completeness"],
            "parts": parts_map,
        })

    admot_to_verify = [
        {"clip": a["clip"], "hash": a["fileHash"], "category": a["category"], "motionType": a.get("motionType", ""), "cachedLocally": a["cachedLocally"]}
        for a in admot_sitwait
    ]

    catalog_doc = {
        "catalogVersion": "1.1",
        "generatedAt": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "referenceActor": grip_ref["referenceActor"],
        "summary": {
            "totalMotionFamilies": len(motion_families),
            "baseAudit896Families": len(raw_families),
            "addedWalkTurnOneshotFamilies": len(added_oneshots),
            "complete3PieceFamilies": sum(1 for f in motion_families if f["completeness"] == "in_lp_out"),
            "incompleteFamiliesWithExitFallback": sum(1 for f in motion_families if f["completeness"] not in ("in_lp_out", "oneshot")),
            "admotSitwaitTotal": len(admot_sitwait),
            "admotSitwaitCachedLocally": sum(1 for a in admot_sitwait if a["cachedLocally"]),
            "avatarMasksTotal": len(avatar_masks),
            "semanticZhAlignedActions": len(sem_out),
            "markovTransitionHubs": len(markov_out),
            "unityBatch1TargetFamilies": len(batch1_fids),
            "unityBatch1TargetClips": len(clips_to_sample),
            "unityBatch1SampledClips": 0,
        },
        "avatarMasks": avatar_masks,
        "admotSitwaitCatalog": admot_sitwait,
        "motionFamilies": motion_families,
        "gripPresets": grip_ref["gripPresets"],
        "markovTransitions": markov_out,
        "semanticActionSummaries": sem_out,
    }

    manifest_doc = {
        "manifestVersion": "1.0",
        "generatedAt": catalog_doc["generatedAt"],
        "referencePrefab": "Assets/_PRISM/Generated/Characters/m_dress_0021_18pl01_00_m_hair_18_001_00000.prefab",
        "referenceCharaId": 18,
        "checkpointInterval": 30,
        "counts": {
            "targetFamilies": len(batch1_fids),
            "targetCachedClips": len(clips_to_sample),
            "missingCacheClips": len(missing_cache_clips),
            "targetAdmotSitwait": len(admot_to_verify),
        },
        "clips": clips_to_sample,
        "familySeams": family_seam_specs,
        "admotSitwait": admot_to_verify,
        "missingCacheClips": missing_cache_clips,
    }

    OUT_CATALOG.write_text(json.dumps(catalog_doc, ensure_ascii=False, indent=2), encoding="utf-8")
    OUT_MANIFEST.write_text(json.dumps(manifest_doc, ensure_ascii=False, indent=2), encoding="utf-8")

    # Validate immediately against M1 Schema!
    schema = load_schema(SCHEMA_PATH)
    errs = validate_json_schema(catalog_doc, schema)
    print(f"[M2] Wrote base catalog -> {OUT_CATALOG} ({OUT_CATALOG.stat().st_size / 1024:.1f} KB)")
    print(f"[M2] Wrote Unity manifest -> {OUT_MANIFEST} (families={len(batch1_fids)}, cachedClips={len(clips_to_sample)}, admot={len(admot_to_verify)}, missingCache={len(missing_cache_clips)})")
    print(f"[M2] Walk/Turn oneshots added ({len(added_oneshots)}): {added_oneshots[:12]}")
    print(f"[M2] Schema validation errors: {len(errs)}")
    for e in errs[:10]:
        print("  SCHEMA ERR:", e)
    return 1 if errs else 0


def merge_unity() -> int:
    if not OUT_CATALOG.exists() or not UNITY_SAMPLES_PATH.exists():
        print("[M2 ERROR] Missing base catalog or Unity physics samples JSON!")
        return 1
    cat = json.loads(OUT_CATALOG.read_text(encoding="utf-8"))
    us = json.loads(UNITY_SAMPLES_PATH.read_text(encoding="utf-8"))

    clip_samples: Dict[str, Any] = {k.lower(): v for k, v in us.get("clips", {}).items()}
    fam_seams: Dict[str, Any] = us.get("familySeams", {})
    admot_res: Dict[str, Any] = {k.lower(): v for k, v in us.get("admotSitwait", {}).items()}

    sampled_clips_count = 0
    sampled_fams_count = 0
    for fam in cat["motionFamilies"]:
        fid = fam["familyId"]
        any_sampled = False
        all_cached_sampled = True
        for pk, cref in fam["clips"].items():
            ck = cref["clip"].lower()
            s = clip_samples.get(ck)
            if s and s.get("status") == "OK":
                cref["durationFrames"] = int(s["durationFrames60"])
                cref["lengthSec"] = round(float(s["lengthSec"]), 4)
                cref["loop"] = bool(s["isLooping"])
                cref["isHuman"] = bool(s["isHuman"])
                cref["sourceSampleRate"] = round(float(s["sourceSampleRate"]), 2)
                cref["physicsSampled"] = True
                rm_src = s["physicsMetrics"]["rootMotionSource"]
                if fam["posture"] == "sit" and rm_src == "inPlace":
                    rm_src = "seatedAnchor"
                cref["rootMotionSource"] = rm_src
                pm = dict(s["physicsMetrics"])
                pm["rootMotionSource"] = rm_src
                cref["physicsMetrics"] = pm
                sampled_clips_count += 1
                any_sampled = True
            elif cref.get("cachedLocally"):
                all_cached_sampled = False

        if fid in fam_seams and fam_seams[fid]:
            fam["seamMetrics"] = fam_seams[fid]
        if any_sampled:
            fam["verificationStatus"] = "m2_unity_sampled"
            sampled_fams_count += 1

    admot_ok = 0
    for a in cat.get("admotSitwaitCatalog", []):
        r = admot_res.get(a["clip"].lower())
        if r:
            a["unityVerified"] = bool(r.get("ok", False))
            if r.get("ok"):
                a["durationSec"] = round(float(r.get("durationSec", 0.0)), 4)
                a["skirtCurveCount"] = int(r.get("skirtCurveCount", 0))
                admot_ok += 1
            elif r.get("error"):
                a["verifyError"] = str(r["error"])

    cat["summary"]["unityBatch1SampledClips"] = sampled_clips_count
    cat["summary"]["unityBatch1SampledFamilies"] = sampled_fams_count
    cat["summary"]["admotSitwaitUnityVerified"] = admot_ok
    cat["summary"]["unityFailedClips"] = len([v for v in clip_samples.values() if v.get("status") != "OK"])

    OUT_CATALOG.write_text(json.dumps(cat, ensure_ascii=False, indent=2), encoding="utf-8")

    schema = load_schema(SCHEMA_PATH)
    errs = validate_json_schema(cat, schema)
    print(f"[M2 MERGE] Merged {sampled_clips_count} sampled clips across {sampled_fams_count} families + {admot_ok}/{len(cat['admotSitwaitCatalog'])} admot verified.")
    print(f"[M2 MERGE] Schema validation errors: {len(errs)}")
    for e in errs[:10]:
        print("  SCHEMA ERR:", e)
    return 1 if errs else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build-base", action="store_true")
    ap.add_argument("--merge-unity", action="store_true")
    args = ap.parse_args()
    if args.build_base:
        return build_base()
    if args.merge_unity:
        return merge_unity()
    ap.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
