#!/usr/bin/env python3
"""
Read-only / opt-in distributable AssetCache exporter for 283 World v0.1.

By default this script runs in STRICT READ-ONLY (--dry-run) mode:
  - Reads CatalogV1/bundles_map.json
  - Resolves each referenced file hash against .scsp-cache / DMM fallback
  - Reports exact file counts, total size, and missing files WITHOUT copying a single byte.

To actually copy files into a portable AssetCache/ directory for sharing with friends,
explicitly pass --copy --dest "<path_to_build>/AssetCache".

Usage examples:
  # Dry-run audit of all bundles referenced by bundles_map.json (read-only, 0 bytes copied)
  python export_distributable_cache.py

  # Dry-run audit of only character #18 (Fuyuko) default wardrobe + shared motions
  python export_distributable_cache.py --chara-ids 18

  # Opt-in copy into build's AssetCache/ directory
  python export_distributable_cache.py --copy --dest "<path_to_build>/AssetCache"
"""

import argparse
import json
import os
import shutil
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[5]
DEFAULT_CATALOG_DIR = Path(os.environ.get("PRISM_CATALOG_DIR", REPO_ROOT / "unity_283" / "Assets" / "_PRISM" / "GamePack" / "StreamingData" / "CatalogV1"))
DEFAULT_CACHE_DIR = Path(os.environ.get("SCSP_CACHE_DIR", REPO_ROOT / "AssetCache"))
DEFAULT_DMM_DIR = Path(os.environ.get("SCSP_DMM_DIR", ""))


def resolve_source_file(file_hash: str, cache_dir: Path, dmm_dir: Path):
    if not file_hash:
        return None
    flat = cache_dir / file_hash
    if flat.is_file():
        return flat
    if len(file_hash) >= 2:
        sharded = cache_dir / file_hash[:2] / file_hash
        if sharded.is_file():
            return sharded
        dmm = dmm_dir / file_hash[:2] / file_hash
        if dmm.is_file():
            return dmm
    return None


def collect_minimal_keys_for_charas(catalog_dir: Path, chara_ids: set):
    """Collect bundle keys required for selected characters' default outfits + all shared motions."""
    ui = json.loads((catalog_dir / "catalog_ui.json").read_text(encoding="utf-8"))
    motions = json.loads((catalog_dir / "catalog_motions.json").read_text(encoding="utf-8"))
    shard_index = json.loads((catalog_dir / "module_shard_index.json").read_text(encoding="utf-8"))

    keys = set()
    needed_modules = set()

    # All motion bundles (lightweight, needed for poses/idle/sit/vivid)
    for m in motions.get("allMotpClips", []):
        if m.get("bundle"):
            keys.add(m["bundle"])
    for v in motions.get("officialMasks", {}).values():
        if v:
            keys.add(v)
    for v in motions.get("admotSitwaitByDressId", {}).values():
        if isinstance(v, dict) and v.get("bundle"):
            keys.add(v["bundle"])
    fr = motions.get("freeRoamClips", {})
    for bucket in fr.values():
        if isinstance(bucket, dict):
            for v in bucket.values():
                if v:
                    keys.add(v)
    vivid_path = catalog_dir / "catalog_vivid_motions.json"
    if vivid_path.is_file():
        vivid = json.loads(vivid_path.read_text(encoding="utf-8"))
        for fam in vivid.get("families", []):
            for var in fam.get("variants", []):
                for field in ("inBundle", "loopBundle", "outBundle", "bundle", "upperMask"):
                    if var.get(field):
                        keys.add(var[field])

    costume_by_id = {c["id"]: c for c in ui.get("costumes", [])}
    hair_by_id = {h["id"]: h for h in ui.get("hairstyles", [])}
    set_by_id = {s["id"]: s for s in ui.get("costumeSets", [])}

    for ch in ui.get("characters", []):
        if ch.get("iconBundle"):
            keys.add(ch["iconBundle"])
        if ch["id"] not in chara_ids:
            continue
        if ch.get("headModule"):
            needed_modules.add(ch["headModule"])
        for set_key in ("defaultCasualCostumeSetId", "defaultLiveCostumeSetId"):
            sid = ch.get(set_key)
            s = set_by_id.get(sid)
            if not s:
                continue
            c = costume_by_id.get(s.get("costumeId"))
            if c:
                if c.get("dressModule"):
                    needed_modules.add(c["dressModule"])
                if c.get("iconBundle"):
                    keys.add(c["iconBundle"])
            h = hair_by_id.get(s.get("hairstyleId"))
            if h:
                if h.get("hairModule"):
                    needed_modules.add(h["hairModule"])
                for ha in h.get("hairAcceModules", []):
                    needed_modules.add(ha)
                if h.get("iconBundle"):
                    keys.add(h["iconBundle"])

    # Resolve module bundles from shards
    shards_to_load = {}
    for mod in needed_modules:
        rel = shard_index.get(mod)
        if rel:
            shards_to_load.setdefault(rel, []).append(mod)
    for rel, mods in shards_to_load.items():
        shard = json.loads((catalog_dir / rel).read_text(encoding="utf-8"))
        for mod in mods:
            meta = shard.get(mod)
            if not meta:
                continue
            for b in meta.get("bundles", []):
                keys.add(b)
            for b in meta.get("depBundles", []):
                keys.add(b)
            if meta.get("prefabBundle"):
                keys.add(meta["prefabBundle"])
    return keys


def main():
    parser = argparse.ArgumentParser(description="Inspect or export referenced SCSP bundles for 283 World AssetCache/.")
    parser.add_argument("--catalog-dir", type=Path, default=DEFAULT_CATALOG_DIR)
    parser.add_argument("--cache-dir", type=Path, default=DEFAULT_CACHE_DIR)
    parser.add_argument("--dmm-dir", type=Path, default=DEFAULT_DMM_DIR)
    parser.add_argument("--chara-ids", type=str, default="", help="Optional comma-separated character IDs for minimal pack (e.g. '18,1,2'). Empty = full catalog.")
    parser.add_argument("--copy", action="store_true", help="Actually copy files to --dest. Without this flag, script is strictly read-only.")
    parser.add_argument("--dest", type=Path, default=None, help="Destination AssetCache directory (required when --copy is set).")
    parser.add_argument("--list-out", type=Path, default=None, help="Optional JSON manifest output listing resolved files.")
    args = parser.parse_args()

    bundles_map_path = args.catalog_dir / "bundles_map.json"
    if not bundles_map_path.is_file():
        print(f"ERROR: bundles_map.json not found at {bundles_map_path}", file=sys.stderr)
        return 1

    bundles_map = json.loads(bundles_map_path.read_text(encoding="utf-8"))
    if args.chara_ids.strip():
        chara_ids = {int(x.strip()) for x in args.chara_ids.split(",") if x.strip()}
        selected_keys = collect_minimal_keys_for_charas(args.catalog_dir, chara_ids)
        filtered = {k: v for k, v in bundles_map.items() if k in selected_keys}
        mode_desc = f"minimal(chara_ids={sorted(chara_ids)})"
    else:
        filtered = bundles_map
        mode_desc = "full_catalog"

    unique_hashes = sorted({h for h in filtered.values() if h})
    resolved = []
    missing = []
    total_bytes = 0
    for h in unique_hashes:
        src = resolve_source_file(h, args.cache_dir, args.dmm_dir)
        if src is None:
            missing.append(h)
        else:
            sz = src.stat().st_size
            total_bytes += sz
            resolved.append((h, src, sz))

    print(f"[283World AssetCache Audit] mode={mode_desc}")
    print(f"  Logical keys referenced : {len(filtered):,}")
    print(f"  Unique file hashes      : {len(unique_hashes):,}")
    print(f"  Resolved on disk        : {len(resolved):,} ({total_bytes / (1024**3):.3f} GB)")
    print(f"  Missing on disk         : {len(missing):,}")

    if args.list_out:
        args.list_out.parent.mkdir(parents=True, exist_ok=True)
        args.list_out.write_text(json.dumps({
            "mode": mode_desc,
            "logical_keys": len(filtered),
            "unique_hashes": len(unique_hashes),
            "resolved_count": len(resolved),
            "total_bytes": total_bytes,
            "total_gb": round(total_bytes / (1024**3), 4),
            "missing_count": len(missing),
            "missing_sample": missing[:20],
        }, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"  Manifest written to     : {args.list_out}")

    if not args.copy:
        print("  Action                  : DRY-RUN (0 bytes copied; pass --copy --dest <dir> to export)")
        return 0

    if not args.dest:
        print("ERROR: --dest is required when --copy is specified.", file=sys.stderr)
        return 2

    args.dest.mkdir(parents=True, exist_ok=True)
    copied = 0
    skipped = 0
    for h, src, sz in resolved:
        dst = args.dest / h
        if dst.is_file() and dst.stat().st_size == sz:
            skipped += 1
            continue
        shutil.copy2(src, dst)
        copied += 1
    print(f"  Copied to {args.dest}: copied={copied:,}, skipped_existing={skipped:,}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
