import json
import os
import re
import struct
from collections import defaultdict
from fontTools.ttLib import TTFont

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
PRISM_GAME_DIR = os.environ.get("PRISM_GAME_DIR", os.path.join(REPO_ROOT, "..", "prism_game"))
LOCALIZE_PATH = os.environ.get("PRISM_LOCALIZE_PATH", os.path.join(PRISM_GAME_DIR, "04_Assets_By_Path", "localizetext.bytes"))
MASTER_DIR = os.path.join(PRISM_GAME_DIR, "05_Decoded_Extras", "06_masterdata_tables")
CATALOG_UI_PATH = os.path.join(REPO_ROOT, "unity_283", "Assets", "_PRISM", "GamePack", "StreamingData", "CatalogV1", "catalog_ui.json")
FONT_PATH = os.environ.get("PRISM_FONT_PATH", os.path.join(REPO_ROOT, "unity_283", "Assets", "_PRISM", "GamePack", "Resources", "Fonts", "DengXian.ttf"))


def decode_localizetext(path):
    data = open(path, "rb").read()
    off = 4
    cats = {}
    while off < len(data):
        nl = struct.unpack_from("<I", data, off)[0]
        off += 4
        name = data[off : off + nl * 2].decode("utf-16le")
        off += nl * 2
        cnt = struct.unpack_from("<I", data, off)[0]
        off += 4
        d = {}
        for _ in range(cnt):
            eid = struct.unpack_from("<i", data, off)[0]
            off += 4
            sl = struct.unpack_from("<I", data, off)[0]
            off += 4
            d[eid] = data[off : off + sl * 2].decode("utf-16le")
            off += sl * 2
        cats[name] = d
    return cats


def sanitize_for_font(text, cmap):
    if not text:
        return ""
    s = (
        text.replace("\xa0", " ")
        .replace("\u3000", " ")
        .replace("・", "·")
        .replace("♡", "☆")
        .strip()
    )
    s = re.sub(r"\s+", " ", s)
    # Final safety guard against any unexpected missing glyph
    out = []
    for ch in s:
        if ord(ch) in cmap or ch in (" ", "\n", "\t"):
            out.append(ch)
        else:
            out.append("·")
    return "".join(out)


def make_short_name(full_name, jp_idol_names, kind):
    """Keep the exact official Japanese item name while stripping redundant idol name shown on subtitle."""
    if not full_name:
        return ""
    s = full_name.strip()

    # Pattern 1: 【CostumeName】IdolName(の髪型 / のイヤリング / ...)
    m = re.match(r"^【([^】]+)】(.*)$", s)
    if m:
        bracket = m.group(1).strip()
        tail = m.group(2).strip()
        # Strip idol full name prefix from tail
        for jn in jp_idol_names:
            if tail.startswith(jn):
                tail = tail[len(jn) :].strip()
                break
        if kind in ("costume", "set", "hair"):
            # For costumes/sets/hairs, 【...】 IS the exact official costume/variant name
            if tail in ("", "の髪型", "の衣装"):
                return bracket
            if tail.startswith("の"):
                tail = tail[1:].strip()
            return f"{bracket} {tail}" if tail and tail != "髪型" else bracket
        else:
            # For accessories: e.g. 【Ready to Voyage+】櫻木 真乃のゴーグル -> Ready to Voyage+ (ゴーグル)
            if tail.startswith("の"):
                tail = tail[1:].strip()
            if tail and tail not in ("イヤリング", "ピアス", "メイク", "カラーコンタクト", "カラーコンタクト(右)", "カラーコンタクト(左)"):
                return f"{bracket} {tail}"
            return bracket

    # Pattern 2: IdolNameの髪型 お団子02  -> お団子02
    for jn in jp_idol_names:
        if s.startswith(jn):
            rest = s[len(jn) :].strip()
            if rest.startswith("の髪型"):
                rest = rest[3:].strip()
            elif rest.startswith("の"):
                rest = rest[1:].strip()
            if rest:
                return rest
            break

    return s


def main():
    tt = TTFont(FONT_PATH)
    cmap = tt.getBestCmap()

    cats = decode_localizetext(LOCALIZE_PATH)
    c_names = cats["mlItem_ItemName024"]
    h_names = cats["mlItem_ItemName025"]
    a_names = cats["mlItem_ItemName026"]
    s_names = cats["mlCostumeSet_Name"]
    jp_chara_names = cats["mlCharacterText_Name"]

    # Sort longest first so prefix matching never stops short
    all_jp_idol_names = sorted(
        {sanitize_for_font(v, cmap) for v in jp_chara_names.values() if v},
        key=len,
        reverse=True,
    )

    cdiff = json.load(open(os.path.join(MASTER_DIR, "CostumeDifferents.json"), encoding="utf-8"))
    hdiff = json.load(open(os.path.join(MASTER_DIR, "HairstyleDifferents.json"), encoding="utf-8"))

    orig_costume_by_diff = {int(r["MstCostumeId"]): int(r["MstOriginalCostumeId"]) for r in cdiff}
    hair_diffs_by_orig = defaultdict(list)
    for r in hdiff:
        hair_diffs_by_orig[int(r["MstOriginalHairstyleId"])].append(int(r["MstHairstyleId"]))

    ui = json.load(open(CATALOG_UI_PATH, encoding="utf-8"))

    # 1. Enrich Costumes
    costume_by_id = {}
    for c in ui["costumes"]:
        cid = int(c["id"])
        raw = sanitize_for_font(c_names.get(cid, ""), cmap)
        c["name"] = raw or c.get("prefabCode", f"#{cid}")
        c["shortName"] = make_short_name(c["name"], all_jp_idol_names, "costume")
        c["originalCostumeId"] = orig_costume_by_diff.get(cid, 0)
        costume_by_id[cid] = c

    # 2. Enrich Hairstyles
    hair_by_id = {}
    for h in ui["hairstyles"]:
        hid = int(h["id"])
        raw = sanitize_for_font(h_names.get(hid, ""), cmap)
        h["name"] = raw or f"发型 #{h['hairId']:03d}"
        h["shortName"] = make_short_name(h["name"], all_jp_idol_names, "hair")
        hair_by_id[hid] = h

    # 3. Enrich Accessories
    for a in ui["accessories"]:
        aid = int(a["id"])
        raw = sanitize_for_font(a_names.get(aid, ""), cmap)
        a["name"] = raw or a.get("prefabCode", f"#{aid}")
        a["shortName"] = make_short_name(a["name"], all_jp_idol_names, "acce")

    # 4. Enrich existing CostumeSets (remove any previously synthesized sets first for idempotency)
    base_sets = [s for s in ui["costumeSets"] if not s.get("isVariantSet")]
    set_by_costume_id = {}
    existing_set_ids = set()
    for s in base_sets:
        sid = int(s["id"])
        cid = int(s["costumeId"])
        raw = sanitize_for_font(s_names.get(sid, "") or c_names.get(cid, ""), cmap)
        c_entry = costume_by_id.get(cid)
        s["name"] = raw or (c_entry["name"] if c_entry else f"Set #{sid}")
        s["shortName"] = make_short_name(s["name"], all_jp_idol_names, "set")
        s["isVariantSet"] = False
        set_by_costume_id[cid] = s
        existing_set_ids.add(sid)

    # Map charaId -> default basic hairstyle for standalone dresses like Canvas White
    chara_default_hair = {}
    for ch in ui["characters"]:
        ch_id = int(ch["id"])
        def_set_id = int(ch.get("defaultLiveCostumeSetId", 0))
        matched_set = next((s for s in base_sets if int(s["id"]) == def_set_id), None)
        if matched_set and int(matched_set["hairstyleId"]) in hair_by_id:
            chara_default_hair[ch_id] = int(matched_set["hairstyleId"])
        else:
            cand = next((h["id"] for h in ui["hairstyles"] if h["charaId"] == ch_id and h["headWearId"] == 0), None)
            if cand is not None:
                chara_default_hair[ch_id] = int(cand)

    # 5. Synthesize missing CostumeSets for ALL 133 costumes not in any set
    added_diff = 0
    added_standalone = 0
    for c in ui["costumes"]:
        cid = int(c["id"])
        if cid in set_by_costume_id or cid in existing_set_ids:
            continue

        orig_cid = orig_costume_by_diff.get(cid, 0)
        orig_set = set_by_costume_id.get(orig_cid) if orig_cid else None

        if orig_set:
            # Pick best matching hairstyle for variant costume
            hair_id = int(orig_set["hairstyleId"])
            if cid in hair_by_id:
                hair_id = cid
            elif any(tok in c["name"] for tok in ("フードオフ", "ヘルメットオフ", "帽子オフ")):
                # Prefer a hoodless / non-headwear variant hairstyle linked in HairstyleDifferents
                orig_h = hair_by_id.get(hair_id)
                diff_hids = [x for x in hair_diffs_by_orig.get(hair_id, []) if x in hair_by_id]
                # Prefer same hair without headwear, or costumeType==3 variant (e.g. 303009 -> 603051 loose twin braids)
                cand_hoodless = [
                    x for x in diff_hids
                    if hair_by_id[x]["headWearId"] == 0 and hair_by_id[x]["hairId"] != (orig_h["hairId"] if orig_h else -1)
                ]
                if not cand_hoodless:
                    cand_hoodless = [x for x in diff_hids if hair_by_id[x]["headWearId"] == 0]
                if cand_hoodless:
                    hair_id = cand_hoodless[0]

            new_set = {
                "id": cid,
                "costumeId": cid,
                "hairstyleId": hair_id,
                "accessoryIds": list(orig_set.get("accessoryIds", [])),
                "sortId": int(orig_set.get("sortId", 0)) + 1,
                "name": c["name"],
                "shortName": c["shortName"],
                "isVariantSet": True,
            }
            base_sets.append(new_set)
            set_by_costume_id[cid] = new_set
            existing_set_ids.add(cid)
            added_diff += 1
        else:
            hair_id = chara_default_hair.get(int(c["charaId"]))
            if hair_id is None:
                continue
            new_set = {
                "id": cid,
                "costumeId": cid,
                "hairstyleId": hair_id,
                "accessoryIds": [],
                "sortId": 10000 + cid,
                "name": c["name"],
                "shortName": c["shortName"],
                "isVariantSet": True,
            }
            base_sets.append(new_set)
            set_by_costume_id[cid] = new_set
            existing_set_ids.add(cid)
            added_standalone += 1

    base_sets.sort(key=lambda s: (int(s.get("sortId", 0)), int(s["id"])))
    ui["costumeSets"] = base_sets

    # Verify zero missing DengXian glyphs across all saved names
    bad_chars = set()
    for bucket in ("costumes", "hairstyles", "accessories", "costumeSets"):
        for item in ui[bucket]:
            for fld in ("name", "shortName"):
                for ch in item.get(fld, ""):
                    if ord(ch) not in cmap and ch not in (" ", "\n", "\t"):
                        bad_chars.add(ch)
    assert not bad_chars, f"Found unrendered chars: {bad_chars}"

    with open(CATALOG_UI_PATH, "w", encoding="utf-8") as f:
        json.dump(ui, f, ensure_ascii=False, separators=(",", ":"))

    print(
        f"PATCH_OK | costumes={len(ui['costumes'])} | hairstyles={len(ui['hairstyles'])} | "
        f"accessories={len(ui['accessories'])} | costumeSets={len(ui['costumeSets'])} "
        f"(+{added_diff} diff variants, +{added_standalone} standalone) | bad_glyphs=0"
    )
    # Print Meguru Planetarian Surpass verification
    print("\nMeguru 303009..303013 sets:")
    for s in ui["costumeSets"]:
        if s["id"] in (303009, 303011, 303013, 403009, 403011, 403013, 3007):
            h = hair_by_id.get(s["hairstyleId"])
            print(
                f"  set={s['id']} short={s['shortName']} | full={s['name']} | "
                f"hair={s['hairstyleId']}({h['shortName'] if h else '?'}) | variant={s['isVariantSet']}"
            )


if __name__ == "__main__":
    main()
