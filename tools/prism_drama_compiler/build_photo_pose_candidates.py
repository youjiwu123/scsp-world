"""Curate Phase 1 (48 poses) SCSP Photo Studio action menu + official AvatarMask manifest from local cache."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

INDEX_PATH = Path(r"D:\SCSPDownloader\SCSPDownloader\official-current-index.json")
CACHE_DIR = Path(r"D:\SCSPDownloader\SCSPDownloader\.scsp-cache")
OUT_PATH = Path(r"D:\283_World\docs\drama_catalog_v1\photo_poses_v1_candidates.json")

# 48 curated high-playability poses: 16 standing + 12 seated (sit*) + 20 upper-body gestures & ucs close-up
CURATED_POSES = [
    # --- 16 Standing / Characteristic Poses ---
    ("S01", "chara_initial_wait01_lp",      "stand", "柔和站姿01",      0.50),
    ("S02", "chara_initial_wait02_lp",      "stand", "元气站姿02",      0.50),
    ("S03", "chara_initial_wait03_lp",      "stand", "可爱站姿03",      0.50),
    ("S04", "chara_initial_wait04_lp",      "stand", "酷飒站姿04",      0.50),
    ("S05", "chara_initial_wait05_lp",      "stand", "优雅站姿05",      0.50),
    ("S06", "chara_initial_wait06_lp",      "stand", "时尚站姿06",      0.50),
    ("S07", "chara_initial_waitnatural_lp", "stand", "自然放松站姿",    0.50),
    ("S08", "chara_initial_clothcheckb_lpa", "stand", "展示穿搭姿势B",   0.50),
    ("S09", "chara_initial_clothcheckc_lp",  "stand", "展示穿搭姿势C",   0.50),
    ("S10", "chara_initial_stretchb_lp",     "stand", "舒展伸展姿势B",   0.50),
    ("S11", "chara_initial_stretchc_lp",     "stand", "优雅伸展姿势C",   0.50),
    ("S12", "chara_initial_wait01b_lp",      "stand", "温柔站姿01B",     0.50),
    ("S13", "chara_initial_stretcha_lp",    "stand", "伸懒腰站姿",      0.50),
    ("S14", "chara_initial_clothchecka_lpa","stand", "展示穿搭姿势",    0.50),
    ("S15", "motion18_happy_loop",          "stand", "冬优子开心站姿",  0.50),
    ("S16", "motion18_shy_loop",            "stand", "冬优子害羞站姿",  0.50),

    # --- 12 Seated Sofa / Chair / Car-Seat Poses ---
    ("C01", "chara_initial_sitwait01_lp",   "sit",   "端正坐姿01",      0.50),
    ("C02", "chara_initial_sitwait02_lp",   "sit",   "元气坐姿02",      0.50),
    ("C03", "chara_initial_sitwait03_lp",   "sit",   "可爱坐姿03",      0.50),
    ("C04", "chara_initial_sitwait04_lp",   "sit",   "随性沙发/副驾坐姿04", 0.50),
    ("C05", "chara_initial_sitwait05_lp",   "sit",   "优雅坐姿05",      0.50),
    ("C06", "chara_initial_sitwait06_lp",   "sit",   "时尚坐姿06",      0.50),
    ("C07", "chara_initial_sitwatch01_lp",  "sit",   "坐姿倾听观望01",  0.50),
    ("C08", "chara_initial_sitwatch04_lp",  "sit",   "坐姿侧靠观望04",  0.50),
    ("C09", "chara_initial_sitwavehands01_lp","sit", "坐姿挥手打招呼",  0.50),
    ("C10", "chara_initial_sitread01_lp",   "sit",   "坐姿翻阅/捧书",   0.50),
    ("C11", "chara_initial_sitsleepa01_lp", "sit",   "坐姿小憩打盹",    0.50),
    ("C12", "chara_initial_groundsit_wait_lp","sit", "地板/靠垫坐姿",   0.50),

    # --- 20 Upper-Body Independent Gestures & UCS Close-Up ---
    ("G01", "chara_initial_wavehands01_lp", "gesture_upper", "单手打招呼挥手",  0.50),
    ("G02", "chara_initial_wavehands03_lp", "gesture_upper", "元气俏皮挥手",    0.50),
    ("G03", "chara_initial_wavehands06_lp", "gesture_upper", "优雅轻挥手",      0.50),
    ("G04", "chara_initial_peacel1_02_lp",  "gesture_upper", "左手比耶",        0.50),
    ("G05", "chara_initial_peacer1_03_lp",  "gesture_upper", "右手俏皮比耶",    0.50),
    ("G06", "chara_initial_peacew1_02_lp",  "gesture_upper", "双手比耶01",      0.50),
    ("G07", "chara_initial_peacew2_03_lp",  "gesture_upper", "双手俏皮比耶02",  0.50),
    ("G08", "chara_initial_handframe_lp",   "gesture_upper", "双手比相机框",    0.50),
    ("G09", "chara_initial_naisyol_03_lp",  "gesture_upper", "左手嘘/悄悄话",   0.50),
    ("G10", "chara_initial_naisyor_03_lp",  "gesture_upper", "右手嘘/悄悄话",   0.50),
    ("G11", "chara_initial_temanekir_03_lp","gesture_upper", "招手过来",        0.50),
    ("G12", "chara_initial_riptoucha_lp",   "gesture_upper", "轻触嘴唇/托腮感", 0.50),
    ("G13", "chara_initial_clapa01_lp",     "gesture_upper", "开心鼓掌",        0.50),
    ("G14", "chara_initial_puthanda01_lp",  "gesture_upper", "手放胸前/捧手",   0.50),
    ("G15", "chara_initial_puthandb01_lp",  "gesture_upper", "双手轻合胸前",   0.50),
    ("G16", "chara_initial_suggestion01_03_r_lp","gesture_upper","灵机一动指尖",0.50),
    ("G17", "chara_initial_talkhand01_01_r_lp","gesture_upper","摊手交流手势",  0.50),
    ("G18", "motion20_happy_loop",          "gesture_upper", "透轻松开心姿态",  0.50),
    ("G19", "motion20_surprise_loop",       "gesture_upper", "透惊讶反应姿态",  0.50),
    ("G20", "009_wanddc_ucs1_02",           "ucs_closeup",   "冬优子UCS特写摆拍",0.62),
]

OFFICIAL_MASKS = [
    "4z6365i/upperbody.mask",
    "4z6365i/bothhands.mask",
    "4z6365i/lefthand.mask",
    "4z6365i/righthand.mask",
    "4z6365i/leftshoulder.mask",
    "4z6365i/rightshoulder.mask",
    "4z6365i/neck.mask",
    "4z6365i/all.mask",
]


def main() -> int:
    idx = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    by_basename: dict[str, list[dict]] = {}
    by_exact: dict[str, dict] = {}
    for e in idx["entries"]:
        name_l = e["name"].lower()
        by_exact[name_l] = e
        base = name_l.split("/")[-1]
        by_basename.setdefault(base, []).append(e)

    masks_out = {}
    for m in OFFICIAL_MASKS:
        ent = by_exact.get(m.lower())
        if not ent or not (CACHE_DIR / ent["file"]).exists():
            raise FileNotFoundError(f"Missing cached official mask: {m}")
        key = m.split("/")[-1].replace(".mask", "")
        masks_out[key] = {"name": ent["name"], "hash": ent["file"]}

    poses_out = []
    missing = []
    for code, clip_stem, category, cn_hint, sample_norm_t in CURATED_POSES:
        target_base = clip_stem.lower() + ".anim"
        cands = [e for e in by_basename.get(target_base, []) if (CACHE_DIR / e["file"]).exists()]
        if not cands:
            missing.append(clip_stem)
            continue
        # Prefer root-level name (no subfolder prefix) if available
        cands.sort(key=lambda e: (1 if "/" in e["name"] else 0, e["name"]))
        chosen = cands[0]
        poses_out.append({
            "code": code,
            "clip": clip_stem,
            "assetName": chosen["name"],
            "hash": chosen["file"],
            "category": category,
            "cnHint": cn_hint,
            "sampleNormalizedTime": sample_norm_t,
            "allowUpperBodyMaskOverlay": category in ("gesture_upper", "stand"),
        })

    if missing:
        raise RuntimeError(f"Missing cached clips: {missing}")

    # Index all official admot_dress_sitwait* skirt-fold tracks from local cache
    admot_re = re.compile(r"admot_dress_(sitwait\d+)_(\d+)_([a-z0-9_]+)\.anim$", re.IGNORECASE)
    admot_tracks = []
    admot_by_tag: dict[str, dict[str, dict]] = {}
    admot_by_dress_id: dict[str, dict[str, dict]] = {}
    for e in idx["entries"]:
        m = admot_re.search(e["name"])
        if not m or not (CACHE_DIR / e["file"]).exists():
            continue
        sit_type, dress_num_str, dress_tag = m.group(1).lower(), m.group(2), m.group(3).lower()
        dress_id_str = str(int(dress_num_str))
        rec = {
            "sitType": sit_type,
            "dressId": int(dress_num_str),
            "dressTag": dress_tag,
            "assetName": e["name"],
            "hash": e["file"],
        }
        admot_tracks.append(rec)
        admot_by_tag.setdefault(dress_tag, {})[sit_type] = rec
        admot_by_dress_id.setdefault(dress_id_str, {})[sit_type] = rec

    doc = {
        "schemaVersion": "1.1",
        "poseCount": len(poses_out),
        "categoryCounts": {
            cat: sum(1 for p in poses_out if p["category"] == cat)
            for cat in ("stand", "sit", "gesture_upper", "ucs_closeup")
        },
        "officialMasks": masks_out,
        "admotDressSitwaitCount": len(admot_tracks),
        "admotDressSitwaitByDressTag": admot_by_tag,
        "admotDressSitwaitByDressId": admot_by_dress_id,
        "poses": poses_out,
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {len(poses_out)} curated poses + {len(masks_out)} masks + {len(admot_tracks)} admot_dress_sitwait tracks -> {OUT_PATH}")
    print("Category breakdown:", doc["categoryCounts"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
