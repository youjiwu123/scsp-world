import json
import math
import os
import sys
from collections import OrderedDict

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
SCSP_DL_DIR = os.environ.get("SCSP_DOWNLOADER_DIR", os.path.join(REPO_ROOT, "..", "SCSPDownloader"))
PRISM_GAME_DIR = os.environ.get("PRISM_GAME_DIR", os.path.join(REPO_ROOT, "..", "prism_game"))

IDX_PATH = os.environ.get("SCSP_INDEX_PATH", os.path.join(SCSP_DL_DIR, "official-current-index.json"))
CACHE_DIR = os.environ.get("SCSP_CACHE_DIR", os.path.join(SCSP_DL_DIR, ".scsp-cache"))
DMM_DIR = os.environ.get("SCSP_DMM_DIR", "")
BY_PATH = os.path.join(PRISM_GAME_DIR, "04_Assets_By_Path")
MASTER_DIR = os.path.join(PRISM_GAME_DIR, "05_Decoded_Extras", "06_masterdata_tables")
OUT_JSON = os.path.join(REPO_ROOT, "unity_283", "Assets", "_PRISM", "GamePack", "StreamingData", "g0_manifest.json")

G0_MODULES = [
    # Heads
    "m_head_18",
    "m_head_06",
    # Dresses (5: Fuyuko standard + benchmark, Sakuya vogr01 SwitchModel + standard, Mano SwayString dress)
    "m_dress_0021_18pl01_00",
    "m_dress_2163_18akzn_00",
    "m_dress_0791_vogr01_00",
    "m_dress_0133_06nbbr_00",
    "m_dress_0617_bowgil_00",
    # Hairs
    "m_hair_18_001_00000",
    "m_hair_18_003_00000",
    "m_hair_06_001_00000",
    "m_hair_06_003_00000",
    # Accessories (Contact lenses L/R heterochromia, Makeup, Eyepatch, Tinted Glasses, TeethJewelry)
    "m_acce_80234_01ftsr_l1_01",
    "m_acce_81007_nonedr_r1_06",
    "m_acce_81007_nonedr_l1_18",
    "m_acce_90055_06uvbk_00_06",
    "m_acce_90133_06nbbr_all_06",
    "m_acce_10055_06uvbk_00_06",
    "m_acce_11033_nonedr_00_01",
    "m_acce_11036_nonedr_00_20",
    "m_acce_71000_nonedr_00_06",
    "m_acce_71000_nonedr_00_18",
]

CAB_TO_SHADER = {
    "cab-b93429175466ee6ae523acc6a020df9c": "PRISM/CharacterOutline",
    "cab-5c815abc49f48d44e8dd532e3cee44e6": "PRISM/Hair",
    "cab-175e75dcb80f7c90f6d3a06c5b6d9d58": "PRISM/EyeBall",
    "cab-d5188c944c4dc926ffd7612229c87f07": "PRISM/FakeShadow",
    "cab-638ec824f9166b920c29ce14cf9826ba": "PRISM/HoleMouth",
    "cab-56139d9729cb3b1abe0767527f34e4c4": "PRISM/TextureAddScrollCustom",
    "cab-4f44a886355f774188874437befdc1b7": "PRISM/TextureAddScrollLightAdjust",
    "cab-bb97489ab1bc3f12740623dcb893e84f": "PRISM/UnlitTransparent",
    "cab-c6520ec03d3de12bad2f3eb903255259": "PRISM/CharacterUnlit",
    "cab-ab4ab8ce25dfaa682dbdbb672000cea0": "PRISM/CharacterUnlitBloom",
    "cab-341c028b912e26d446f7f371c12d2821": "PRISM/MaskedRigid",
    "cab-9a5ce73daa4af3a08539825437dbf3fc": "PRISM/NormalTextureMaskBlend",
    "cab-74eb907c3278b7753e2852be9c90e251": "PRISM/HairBloom",
    "cab-6e831491471c0cd59fd78f63bebd5366": "PRISM/PlaneDropShadow",
}

DEP_ALLOWED_EXTS = (".mat", ".png", ".tga", ".psd", ".dds", ".exr", ".asset", ".fbx", ".cubemap")


def read_vec3(d, default=(0.0, 0.0, 0.0)):
    if not isinstance(d, dict):
        return [float(default[0]), float(default[1]), float(default[2])]
    return [float(d.get("x", default[0])), float(d.get("y", default[1])), float(d.get("z", default[2]))]


def read_quat(d):
    if not isinstance(d, dict):
        return [0.0, 0.0, 0.0, 1.0]
    x, y, z, w = float(d.get("x", 0.0)), float(d.get("y", 0.0)), float(d.get("z", 0.0)), float(d.get("w", 1.0))
    mag = math.sqrt(x * x + y * y + z * z + w * w)
    if mag > 1e-6:
        return [x / mag, y / mag, z / mag, w / mag]
    return [0.0, 0.0, 0.0, 1.0]


def read_curve_val(tok, default_val):
    if not isinstance(tok, dict):
        return float(default_val), []
    val = float(tok.get("value", default_val))
    use_curve = int(tok.get("useCurve", 0)) != 0
    kfs = []
    if use_curve:
        mc = tok.get("curve", {}).get("m_Curve", [])
        for k in mc:
            kfs.append([
                float(k.get("time", 0.0)),
                float(k.get("value", 1.0)),
                float(k.get("inSlope", 0.0)),
                float(k.get("outSlope", 0.0)),
            ])
    return val, kfs


def read_float_param(p):
    if not isinstance(p, dict) or int(p.get("IsEnable", 0)) == 0:
        return None
    return [float(p.get("MinValue", 0.0)), float(p.get("MaxValue", 0.0))]


def read_vec3_param(p):
    if not isinstance(p, dict) or int(p.get("IsEnable", 0)) == 0:
        return None
    return [read_vec3(p.get("MinValue")), read_vec3(p.get("MaxValue"))]


def infer_category(go_name):
    if not go_name:
        return "Body"
    s = go_name.replace("_Collider", "").replace("Collider", "")
    sl = s.lower()
    if sl.startswith("leftupleg") or sl.startswith("leftleg"):
        return "LeftLeg"
    if sl.startswith("rightupleg") or sl.startswith("rightleg"):
        return "RightLeg"
    if sl.startswith("hips"):
        return "Hip"
    if sl.startswith("spine") or sl.startswith("neck"):
        return "Spine"
    if sl.startswith("chest"):
        return "Chest"
    if "shoulder" in sl:
        return "Shoulder"
    if sl.startswith("leftforearm") or sl.startswith("lefthand"):
        return "LeftForeArm"
    if sl.startswith("rightforearm") or sl.startswith("righthand"):
        return "RightForeArm"
    if sl.startswith("leftarm"):
        return "LeftArm"
    if sl.startswith("rightarm"):
        return "RightArm"
    if sl.startswith("head"):
        return "Head"
    return s


def extract_module_metadata(model_name, by_name_index, scripts):
    prefab_key = model_name.lower() + ".prefab"
    if prefab_key not in by_name_index:
        raise RuntimeError(f"Prefab missing from official-current-index.json: {prefab_key}")

    idx_entry = by_name_index[prefab_key]
    raw_deps = idx_entry.get("dependencies", [])
    deps = []
    mat_deps = []
    for d in raw_deps:
        dl = d.lower()
        if dl.endswith(DEP_ALLOWED_EXTS):
            deps.append(dl)
            if dl.endswith(".mat"):
                mat_deps.append(dl)

    pj_path = os.path.join(BY_PATH, model_name + ".prefab.json")
    if not os.path.exists(pj_path):
        raise RuntimeError(f"Prefab JSON missing: {pj_path}")
    pj = json.load(open(pj_path, "r", encoding="utf-8"))
    objects = pj.get("objects", [])
    externals = pj.get("externals", {})

    objs_by_id = {int(o["path_id"]): o for o in objects}
    gos = {int(o["path_id"]): o["data"] for o in objects if o["type"] == "GameObject"}
    trs = {int(o["path_id"]): o["data"] for o in objects if o["type"] == "Transform"}
    go_to_tr = {}
    for tid, td in trs.items():
        gid = int(td.get("m_GameObject", {}).get("m_PathID", 0))
        if gid:
            go_to_tr[gid] = tid

    def tr_name(tid):
        td = trs.get(tid)
        if not td:
            return ""
        gid = int(td.get("m_GameObject", {}).get("m_PathID", 0))
        return gos.get(gid, {}).get("m_Name", "")

    def tr_parent_name(tid):
        td = trs.get(tid)
        if not td:
            return ""
        fid = int(td.get("m_Father", {}).get("m_PathID", 0))
        return tr_name(fid) if fid else ""

    def build_tr_chain_from_go(go_id):
        """Return list of {name, localPosition, localRotation} from go up to root."""
        chain = []
        tid = go_to_tr.get(go_id, 0)
        guard = 0
        while tid and guard < 32:
            guard += 1
            td = trs.get(tid)
            if not td:
                break
            gid = int(td.get("m_GameObject", {}).get("m_PathID", 0))
            chain.append({
                "name": gos.get(gid, {}).get("m_Name", ""),
                "localPos": read_vec3(td.get("m_LocalPosition")),
                "localRot": read_quat(td.get("m_LocalRotation")),
            })
            tid = int(td.get("m_Father", {}).get("m_PathID", 0))
        return chain

    mb_by_id = {}
    for o in objects:
        if o["type"] != "MonoBehaviour":
            continue
        d = o["data"]
        sid = int(d.get("m_Script", {}).get("m_PathID", 0))
        cls = scripts.get(sid, "")
        if cls:
            mb_by_id[int(o["path_id"])] = (cls, d)

    # 1. AngelRingController (hair)
    angel_ring = None
    for pid, (cls, d) in mb_by_id.items():
        if cls.endswith("AngelRingController"):
            base_pid = int(d.get("baseObject", {}).get("m_PathID", 0))
            base_name = ""
            if base_pid in gos:
                base_name = gos[base_pid].get("m_Name", "")
            elif base_pid in trs:
                base_name = tr_name(base_pid)
            angel_ring = {
                "offset": read_vec3(d.get("offset")),
                "tiltTopRate": float(d.get("tiltTopRate", 0.3)),
                "sphereRadius": float(d.get("sphereRadius", 0.12)),
                "baseObjectName": base_name or "hair_boneGp",
            }
            break

    # 2. SwitchModel (e.g. vogr01)
    switch_models = []
    for pid, (cls, d) in mb_by_id.items():
        if cls.endswith("SwitchModel"):
            units = []
            for u in d.get("switchUnitData", []):
                go_names = []
                for ptr in u.get("listMesh", []):
                    ro = objs_by_id.get(int(ptr.get("m_PathID", 0)))
                    if not ro:
                        continue
                    if ro["type"] == "GameObject":
                        go_names.append(ro["data"].get("m_Name", ""))
                    else:
                        gid = int(ro["data"].get("m_GameObject", {}).get("m_PathID", 0))
                        if gid in gos:
                            go_names.append(gos[gid].get("m_Name", ""))
                units.append(go_names)
            switch_models.append({
                "switchId": d.get("switchID", ""),
                "units": units,
            })

    # 3. Head Material Overrides (AccessoryMetaComponent.materialHolderMeshRenderers + MaterialHolderComponent.applyMaterialDataList)
    head_overrides = []
    seq = 0
    for pid, (cls, d) in mb_by_id.items():
        if cls.endswith("AccessoryMetaComponent"):
            for ptr in d.get("materialHolderMeshRenderers", []) or []:
                ro = objs_by_id.get(int(ptr.get("m_PathID", 0)))
                if not ro:
                    continue
                rd = ro["data"]
                gid = int(rd.get("m_GameObject", {}).get("m_PathID", 0))
                target_id = gos.get(gid, {}).get("m_Name", "")
                mats = []
                for mp in rd.get("m_Materials", []) or []:
                    mpath = externals.get(str(int(mp.get("m_FileID", 0))), "")
                    if mpath and mpath.lower().endswith(".mat"):
                        mats.append(mpath.lower())
                if target_id and mats:
                    head_overrides.append({
                        "targetId": target_id,
                        "applyOrder": 0,
                        "sequenceIndex": seq,
                        "matBundles": mats,
                    })
                    seq += 1
        elif cls.endswith("MaterialHolderComponent"):
            for item in d.get("applyMaterialDataList", []) or []:
                target_id = item.get("id", "")
                order = int(item.get("applyOrder", 0))
                mats = []
                for mp in item.get("materials", []) or []:
                    mpath = externals.get(str(int(mp.get("m_FileID", 0))), "")
                    if mpath and mpath.lower().endswith(".mat"):
                        mats.append(mpath.lower())
                if target_id and mats:
                    head_overrides.append({
                        "targetId": target_id,
                        "applyOrder": order,
                        "sequenceIndex": seq,
                        "matBundles": mats,
                    })
                    seq += 1

    # 4. Cloth & Colliders (MagicaCapsuleCollider, SwayBoneCollider, MagicaCloth, SkirtConstraint, SwayString)
    col_ctrl_by_cid = {}
    cloth_ctrl_by_mcid = {}
    skirt_con_by_ctrlid = {}
    for pid, (cls, d) in mb_by_id.items():
        if cls == "PRISM.Module.CustomMagicaCloth.MagicaBodyParamCapsuleColliderController":
            cid = int(d.get("capsuleCollider", {}).get("m_PathID", 0))
            if cid:
                col_ctrl_by_cid[cid] = d
        elif cls == "PRISM.Module.CustomMagicaCloth.MagicaClothController":
            mcid = int(d.get("magicaCloth", {}).get("m_PathID", 0))
            if mcid:
                cloth_ctrl_by_mcid[mcid] = (pid, d)
        elif cls == "PRISM.Module.CustomMagicaCloth.SkirtConstraint.SkirtConstraint":
            ctrlid = int(d.get("clothController", {}).get("m_PathID", 0))
            if ctrlid:
                skirt_con_by_ctrlid[ctrlid] = d

    capsule_colliders = []
    sway_colliders = []
    magica_groups = []
    sway_strings = []

    for pid, (cls, d) in mb_by_id.items():
        if cls == "MagicaCloth2.MagicaCapsuleCollider":
            if int(d.get("m_Enabled", 1)) == 0:
                continue
            gid = int(d.get("m_GameObject", {}).get("m_PathID", 0))
            gname = gos.get(gid, {}).get("m_Name", "")
            sz = read_vec3(d.get("size"))
            entry = {
                "name": gname,
                "category": infer_category(gname),
                "chain": build_tr_chain_from_go(gid),
                "center": read_vec3(d.get("center")),
                "startRadius": sz[0],
                "endRadius": sz[1],
                "length": sz[2],
                "direction": int(d.get("direction", 0)),
                "reverseDirection": int(d.get("reverseDirection", 0)) != 0,
                "radiusSeparation": int(d.get("radiusSeparation", 0)) != 0,
                "alignedOnCenter": int(d.get("alignedOnCenter", 0)) != 0,
                "bodyParamType": 0,
                "minBodyParamValue": 0.0,
                "maxBodyParamValue": 1.0,
            }
            ctrl = col_ctrl_by_cid.get(pid)
            if ctrl:
                if ctrl.get("category"):
                    entry["category"] = ctrl["category"]
                entry["bodyParamType"] = int(ctrl.get("bodyParamType", 0))
                entry["minBodyParamValue"] = float(ctrl.get("minBodyParamValue", 0.0))
                entry["maxBodyParamValue"] = float(ctrl.get("maxBodyParamValue", 1.0))
                lp = read_float_param(ctrl.get("length"))
                if lp:
                    entry["lengthParam"] = lp
                srp = read_float_param(ctrl.get("startRadius"))
                if srp:
                    entry["startRadiusParam"] = srp
                erp = read_float_param(ctrl.get("endRadius"))
                if erp:
                    entry["endRadiusParam"] = erp
                cp = read_vec3_param(ctrl.get("center"))
                if cp:
                    entry["centerParam"] = cp
            capsule_colliders.append(entry)

        elif cls == "SwayBoneCollider":
            gid = int(d.get("m_GameObject", {}).get("m_PathID", 0))
            sway_colliders.append({
                "chain": build_tr_chain_from_go(gid),
                "c0": read_vec3(d.get("C0")),
                "c1": read_vec3(d.get("C1")),
                "r0": float(d.get("R0", 0.085)),
                "r1": float(d.get("R1", 0.085)),
            })

        elif cls == "MagicaCloth2.MagicaCloth":
            if int(d.get("m_Enabled", 1)) == 0:
                continue
            sd = d.get("serializeData")
            if not isinstance(sd, dict):
                continue
            cloth_type = int(sd.get("clothType", 1))
            if cloth_type not in (1, 10):
                continue
            rb_tokens = sd.get("rootBones") or []
            if not rb_tokens:
                continue
            gid = int(d.get("m_GameObject", {}).get("m_PathID", 0))
            gname = gos.get(gid, {}).get("m_Name", "")
            build_id = (d.get("serializeData2") or {}).get("preBuildData", {}).get("buildId", gname) or gname

            root_bones = []
            for rbt in rb_tokens:
                tid = int(rbt.get("m_PathID", 0))
                root_bones.append({
                    "name": tr_name(tid),
                    "parentName": tr_parent_name(tid),
                })

            damp, damp_c = read_curve_val(sd.get("damping"), 0.25)
            rad, rad_c = read_curve_val(sd.get("radius"), 0.03)
            ang_rest = sd.get("angleRestorationConstraint") or {}
            stiff, stiff_c = read_curve_val(ang_rest.get("stiffness"), 0.2)
            ang_lim = sd.get("angleLimitConstraint") or {}
            lim_ang, lim_c = read_curve_val(ang_lim.get("limitAngle"), 60.0)
            spr = sd.get("springConstraint") or {}
            iner = sd.get("inertiaConstraint") or {}
            colc = sd.get("colliderCollisionConstraint") or {}

            grp = {
                "goName": gname,
                "buildId": build_id,
                "clothType": cloth_type,
                "connectionMode": int(sd.get("connectionMode", 0)),
                "gravity": float(sd.get("gravity", 5.0)),
                "gravityDirection": read_vec3(sd.get("gravityDirection"), (0.0, -1.0, 0.0)),
                "gravityFalloff": float(sd.get("gravityFalloff", 0.5)),
                "blendWeight": float(sd.get("blendWeight", 1.0)),
                "damping": damp,
                "dampingCurve": damp_c,
                "radius": rad,
                "radiusCurve": rad_c,
                "useAngleRestoration": int(ang_rest.get("useAngleRestoration", 1)) != 0,
                "angleRestorationStiffness": stiff,
                "angleRestorationCurve": stiff_c,
                "useAngleLimit": int(ang_lim.get("useAngleLimit", 1)) != 0,
                "angleLimit": lim_ang,
                "angleLimitCurve": lim_c,
                "useSpring": int(spr.get("useSpring", 0)) != 0,
                "springPower": float(spr.get("springPower", 0.05)),
                "springLimitDistance": float(spr.get("limitDistance", 0.1)),
                "localInertia": float(iner.get("localInertia", 0.8)),
                "worldInertia": float(iner.get("worldInertia", 0.2)),
                "friction": float(colc.get("friction", 0.05)),
                "collideCategories": [],
                "collideFloor": False,
                "bodyParamType": 0,
                "minBodyParamValue": 0.0,
                "maxBodyParamValue": 1.0,
                "rootBones": root_bones,
            }

            ctrl_pair = cloth_ctrl_by_mcid.get(pid)
            skirt_con = None
            if ctrl_pair:
                ctrl_id, ctrl = ctrl_pair
                grp["bodyParamType"] = int(ctrl.get("bodyParamType", 0))
                grp["minBodyParamValue"] = float(ctrl.get("minBodyParamValue", 0.0))
                grp["maxBodyParamValue"] = float(ctrl.get("maxBodyParamValue", 1.0))
                sp_p = read_float_param(ctrl.get("springPower"))
                if sp_p:
                    grp["springPowerParam"] = sp_p
                ld_p = read_float_param(ctrl.get("limitDistance"))
                if ld_p:
                    grp["limitDistanceParam"] = ld_p
                in_p = read_float_param(ctrl.get("inertia"))
                if in_p:
                    grp["inertiaParam"] = in_p
                rd_p = read_float_param(ctrl.get("radius"))
                if rd_p:
                    grp["radiusParam"] = rd_p
                for cstr in ctrl.get("collideCategories") or []:
                    if not cstr:
                        continue
                    if cstr.lower() in ("floor", "plane"):
                        grp["collideFloor"] = True
                    elif cstr not in grp["collideCategories"]:
                        grp["collideCategories"].append(cstr)
                skirt_con = skirt_con_by_ctrlid.get(ctrl_id)

            if skirt_con and int(skirt_con.get("m_Enabled", 1)) != 0:
                roots_meta = []
                for entry in skirt_con.get("rootBoneDataArray") or []:
                    roots_meta.append({
                        "rootBoneIndex": int(entry.get("RootBoneIndex", -1)),
                        "leftDir": read_vec3(entry.get("LeftCenterToRootDirection")),
                        "rightDir": read_vec3(entry.get("RightCenterToRootDirection")),
                        "notReachLowLeg": int(entry.get("NotReachLowLegBone", 0)) != 0,
                    })
                grp["skirtConstraint"] = {
                    "weight": float(skirt_con.get("weight", 1.0)),
                    "borderMinAngle": float(skirt_con.get("borderMinAngle", 30.0)),
                    "borderMaxAngle": float(skirt_con.get("borderMaxAngle", 90.0)),
                    "constraintLowLegBone": int(skirt_con.get("constraintLowLegBone", 0)) != 0,
                    "hipAxis": read_vec3((skirt_con.get("hipData") or {}).get("Axis"), (-1.0, 0.0, 0.0)),
                    "leftUpLegAxis": read_vec3((skirt_con.get("leftUpLegData") or {}).get("Axis"), (-1.0, 0.0, 0.0)),
                    "rightUpLegAxis": read_vec3((skirt_con.get("rightUpLegData") or {}).get("Axis"), (-1.0, 0.0, 0.0)),
                    "leftLowLegAxis": read_vec3((skirt_con.get("leftLowLegData") or {}).get("Axis"), (-1.0, 0.0, 0.0)),
                    "rightLowLegAxis": read_vec3((skirt_con.get("rightLowLegData") or {}).get("Axis"), (-1.0, 0.0, 0.0)),
                    "roots": roots_meta,
                }
            magica_groups.append(grp)

        elif cls == "PRISM.SwayString":
            if int(d.get("m_Enabled", 1)) == 0:
                continue
            rtid = int(d.get("rootBone", {}).get("m_PathID", 0))
            rname = tr_name(rtid)
            if not rname:
                continue
            cats = []
            if int(d.get("thighCollide", 0)) != 0:
                cats.extend(["LeftLeg", "RightLeg"])
            if int(d.get("skirtCollide", 0)) != 0:
                cats.append("Skirt")
            if int(d.get("headCollide", 0)) != 0:
                cats.append("Head")
            if int(d.get("shoulderCollide", 0)) != 0:
                cats.append("Shoulder")
            if int(d.get("spineCollide", 0)) != 0:
                cats.append("Spine")
            if int(d.get("chestCollide", 0)) != 0:
                cats.append("Chest")
            if int(d.get("armCollide", 0)) != 0:
                cats.extend(["LeftArm", "RightArm", "LeftForeArm", "RightForeArm"])
            plane_col = int(d.get("planeCollide", 0)) != 0 or int(d.get("xzPlaneCollide", 0)) != 0
            sway_strings.append({
                "rootName": rname,
                "parentName": tr_parent_name(rtid),
                "subRate": max(0.0, min(1.0, float(d.get("subRate", 0.25)))),
                "collideCategories": sorted(set(cats)),
                "collideFloor": plane_col,
            })

    return {
        "name": model_name,
        "prefabBundle": prefab_key,
        "deps": deps,
        "matDeps": mat_deps,
        "angelRing": angel_ring,
        "switchModels": switch_models,
        "headOverrides": head_overrides,
        "capsuleColliders": capsule_colliders,
        "swayColliders": sway_colliders,
        "magicaGroups": magica_groups,
        "swayStrings": sway_strings,
    }


def extract_material_meta(mat_logical):
    jp = os.path.join(BY_PATH, mat_logical + ".json")
    if not os.path.exists(jp):
        return None
    j = json.load(open(jp, "r", encoding="utf-8"))
    sh_raw = str(j.get("shader") or "")
    cab = os.path.basename(sh_raw).lower()
    mat_name = j.get("name", "")
    shader_name = CAB_TO_SHADER.get(cab, "")
    if not shader_name:
        if "lit" in mat_name.lower() or "light" in mat_name.lower():
            shader_name = "Universal Render Pipeline/Lit"
    floats = j.get("floats") or {}
    textures = j.get("textures") or {}
    has_stencil_read_mask = "_StencilReadMask" in floats
    stencil_ref = float(floats.get("_StencilRef", 0.0))
    specular_on = float(floats.get("_SPECULAR", 0.0)) > 0.0
    rq = int(j.get("renderQueue", -1))
    angel_ring_ref = textures.get("_AngelRingTex")
    return {
        "logical": mat_logical,
        "name": mat_name,
        "shader": shader_name,
        "renderQueue": rq,
        "hasStencilReadMask": has_stencil_read_mask,
        "stencilRef": stencil_ref,
        "specularOn": specular_on,
        "angelRingTex": angel_ring_ref if isinstance(angel_ring_ref, str) else "",
    }


def main():
    print("Loading official-current-index.json ...")
    idx_data = json.load(open(IDX_PATH, "r", encoding="utf-8"))
    by_name = {e["name"].lower(): e for e in idx_data["entries"]}

    ms = json.load(open(os.path.join(BY_PATH, "remote_monoscript.bundle.json"), "r", encoding="utf-8"))
    scripts = {
        int(o["path_id"]): (o["data"].get("m_Namespace", "") + "." + o["data"].get("m_ClassName", "")).lstrip(".")
        for o in ms["objects"]
        if o["type"] == "MonoScript"
    }

    char_rows = json.load(open(os.path.join(MASTER_DIR, "CharacterInfos.json"), "r", encoding="utf-8"))
    characters = {}
    for r in char_rows:
        cid = int(r["Id"])
        if 1 <= cid <= 28:
            characters[str(cid)] = {
                "id": cid,
                "heightScale": float(r.get("HeightScale", 1.0)),
                "shape": float(r.get("Shape", 0.0)),
                "headShape": float(r.get("HeadShape", 1.0)),
                "faceSkinBright": r.get("FaceSkinBrightCode", "#808080"),
                "faceSkinDark": r.get("FaceSkinDarkCode", "#6C4B48"),
                "bodySkinBright": r.get("BodySkinBrightCode", "#808080"),
                "bodySkinDark": r.get("BodySkinDarkCode", "#6B4A46"),
            }

    modules = OrderedDict()
    needed_bundles = set()
    needed_mats = set()

    for m in G0_MODULES:
        meta = extract_module_metadata(m, by_name, scripts)
        modules[m] = meta
        needed_bundles.add(meta["prefabBundle"])
        for d in meta["deps"]:
            needed_bundles.add(d)
        for md in meta["matDeps"]:
            needed_mats.add(md)
        for ov in meta["headOverrides"]:
            for mb in ov["matBundles"]:
                needed_mats.add(mb)
                needed_bundles.add(mb)

    bundles = OrderedDict()
    missing_files = []
    for bname in sorted(needed_bundles):
        e = by_name.get(bname)
        if not e:
            print("WARN: bundle not in index:", bname)
            continue
        fhash = e["file"]
        p_cache = os.path.join(CACHE_DIR, fhash)
        p_dmm = os.path.join(DMM_DIR, fhash[:2], fhash)
        if not os.path.exists(p_cache) and not os.path.exists(p_dmm):
            missing_files.append((bname, fhash))
        bundles[bname] = fhash

    materials = OrderedDict()
    materials_by_name = OrderedDict()
    for md in sorted(needed_mats):
        mm = extract_material_meta(md)
        if mm:
            materials[md] = mm
            mn_low = mm["name"].lower()
            if mn_low and mn_low not in materials_by_name:
                materials_by_name[mn_low] = mm

    out_obj = {
        "schemaVersion": "g0-1.0",
        "cacheDir": CACHE_DIR,
        "dmmFallbackDir": DMM_DIR,
        "bundles": bundles,
        "materials": materials,
        "characters": characters,
        "modules": modules,
    }

    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(out_obj, f, ensure_ascii=False, indent=2)

    print(f"Wrote {OUT_JSON}")
    print(f"  modules={len(modules)}, bundles={len(bundles)}, materials={len(materials)}, characters={len(characters)}, missing_files={len(missing_files)}")
    if missing_files:
        print("  MISSING FILES:", missing_files[:10])


if __name__ == "__main__":
    main()
