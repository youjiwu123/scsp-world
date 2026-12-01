using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using UnityEngine;

namespace Prism283.Editor
{
    /// <summary>
    /// Bakes official PRISM .prefab.json cloth & collider metadata (MagicaCloth2 BoneCloth/BoneSpring,
    /// PRISM.SwayString, PRISM.SkirtConstraint, MagicaCapsuleCollider, SwayBoneCollider) onto
    /// PrismClothAndColliderDriver during character assembly.
    /// </summary>
    internal static class PrismClothPhysicsBakerEditor
    {
        public sealed class ModuleJsonRecord
        {
            public GameObject module;
            public string model;
            public JArray objects;
            public Dictionary<long, JToken> names;
        }

        static Dictionary<long, string> scriptMap;

        static Dictionary<long, string> GetScriptMap()
        {
            if (scriptMap != null) return scriptMap;
            string path = Path.Combine(PrismCharacterAssemblerEditor.ByPath, "remote_monoscript.bundle.json");
            var root = JObject.Parse(File.ReadAllText(path));
            scriptMap = new Dictionary<long, string>();
            foreach (var o in (JArray)root["objects"])
            {
                if ((string)o["type"] != "MonoScript") continue;
                var d = o["data"];
                string ns = (string)d["m_Namespace"] ?? "";
                string cls = (string)d["m_ClassName"] ?? "";
                scriptMap[(long)o["path_id"]] = string.IsNullOrEmpty(ns) ? cls : (ns + "." + cls);
            }
            return scriptMap;
        }

        public static PrismClothAndColliderDriver BakeClothDriver(
            GameObject characterRoot,
            GameObject bodyModule,
            GameObject headModule,
            List<ModuleJsonRecord> modules,
            float bodyShape)
        {
            var driver = characterRoot.GetComponent<PrismClothAndColliderDriver>();
            if (!driver) driver = characterRoot.AddComponent<PrismClothAndColliderDriver>();
            driver.colliders.Clear();
            driver.clothGroups.Clear();

            var scripts = GetScriptMap();

            // Key body skeleton bones for SkirtConstraint & SwayString mapping
            Transform hipBone = FindBone(bodyModule, "Hips");
            Transform leftUpLeg = FindBone(bodyModule, "LeftUpLeg");
            Transform rightUpLeg = FindBone(bodyModule, "RightUpLeg");
            Transform leftLowLeg = FindBone(bodyModule, "LeftLeg");
            Transform rightLowLeg = FindBone(bodyModule, "RightLeg");

            bool headHasMagicaHeadCollider = false;

            foreach (var rec in modules)
            {
                if (!rec.module || rec.objects == null) continue;
                bool isHairMod = rec.model.StartsWith("m_hair_", StringComparison.OrdinalIgnoreCase);
                bool isHeadMod = rec.model.StartsWith("m_head_", StringComparison.OrdinalIgnoreCase);
                bool isDressMod = rec.model.StartsWith("m_dress", StringComparison.OrdinalIgnoreCase);

                var helper = new PrefabResolver(rec.module, rec.objects, rec.names);

                // Index MonoBehaviours in this module by path_id and by script full name
                var mbById = new Dictionary<long, (string type, JObject data)>();
                foreach (var o in rec.objects)
                {
                    if ((string)o["type"] != "MonoBehaviour") continue;
                    var d = (JObject)o["data"];
                    long sid = (long)(d["m_Script"]?["m_PathID"] ?? 0);
                    if (!scripts.TryGetValue(sid, out var sname)) continue;
                    mbById[(long)o["path_id"]] = (sname, d);
                }

                // ------------------------------------------------------------
                // 1. Extract MagicaCapsuleCollider + BodyParamColliderController
                // ------------------------------------------------------------
                var colCtrlByColliderId = new Dictionary<long, JObject>();
                foreach (var kv in mbById)
                {
                    if (kv.Value.type == "PRISM.Module.CustomMagicaCloth.MagicaBodyParamCapsuleColliderController")
                    {
                        long cid = (long)(kv.Value.data["capsuleCollider"]?["m_PathID"] ?? 0);
                        if (cid != 0) colCtrlByColliderId[cid] = kv.Value.data;
                    }
                }

                foreach (var kv in mbById)
                {
                    if (kv.Value.type != "MagicaCloth2.MagicaCapsuleCollider") continue;
                    var d = kv.Value.data;
                    if (!IsEnabled(d)) continue;

                    long goId = (long)(d["m_GameObject"]?["m_PathID"] ?? 0);
                    if (!helper.ResolveColliderTransform(goId, out Transform anchorBone, out Vector3 locPos, out Quaternion locRot))
                        continue;

                    string goName = helper.GetGoName(goId);
                    string category = InferCategoryFromName(goName);
                    Vector3 center = ReadVec3(d["center"]);
                    Vector3 size = ReadVec3(d["size"]);
                    float startR = size.x;
                    float endR = size.y;
                    float len = size.z;
                    bool radSep = ((int?)d["radiusSeparation"] ?? 0) != 0;
                    bool alignCtr = ((int?)d["alignedOnCenter"] ?? 0) != 0;
                    int dir = (int?)d["direction"] ?? 0;
                    bool rev = ((int?)d["reverseDirection"] ?? 0) != 0;

                    if (colCtrlByColliderId.TryGetValue(kv.Key, out var ctrl))
                    {
                        string cat = (string)ctrl["category"];
                        if (!string.IsNullOrEmpty(cat)) category = cat;
                        float tParam = EvalBodyParamT(ctrl, bodyShape);
                        if (IsParamEnabled(ctrl["length"])) len = EvalFloatParam(ctrl["length"], tParam, len);
                        if (IsParamEnabled(ctrl["startRadius"])) startR = EvalFloatParam(ctrl["startRadius"], tParam, startR);
                        if (IsParamEnabled(ctrl["endRadius"])) endR = EvalFloatParam(ctrl["endRadius"], tParam, endR);
                        if (IsParamEnabled(ctrl["center"])) center = EvalVec3Param(ctrl["center"], tParam, center);
                    }

                    if (isHeadMod && string.Equals(category, "Head", StringComparison.OrdinalIgnoreCase))
                        headHasMagicaHeadCollider = true;

                    driver.colliders.Add(new PrismClothAndColliderDriver.CapsuleColliderEntry
                    {
                        name = goName,
                        category = category,
                        bone = anchorBone,
                        localPosition = locPos,
                        localRotation = locRot,
                        center = center,
                        startRadius = startR,
                        endRadius = radSep ? endR : startR,
                        length = len,
                        direction = dir,
                        reverseDirection = rev,
                        radiusSeparation = radSep,
                        alignedOnCenter = alignCtr
                    });
                }

                // Fallback Head SwayBoneCollider if head prefab had no MagicaCapsuleCollider for Head
                if (isHeadMod && !headHasMagicaHeadCollider)
                {
                    foreach (var kv in mbById)
                    {
                        if (kv.Value.type != "SwayBoneCollider") continue;
                        var d = kv.Value.data;
                        long goId = (long)(d["m_GameObject"]?["m_PathID"] ?? 0);
                        if (!helper.ResolveColliderTransform(goId, out Transform anchorBone, out Vector3 locPos, out Quaternion locRot))
                            continue;
                        Vector3 c0 = ReadVec3(d["C0"]);
                        Vector3 c1 = ReadVec3(d["C1"]);
                        float r0 = (float?)d["R0"] ?? 0.085f;
                        float r1 = (float?)d["R1"] ?? 0.085f;
                        Vector3 mid = (c0 + c1) * 0.5f;
                        float seg = Vector3.Distance(c0, c1);
                        Quaternion rot = seg > 1e-4f ? Quaternion.FromToRotation(Vector3.right, (c0 - c1).normalized) : Quaternion.identity;
                        driver.colliders.Add(new PrismClothAndColliderDriver.CapsuleColliderEntry
                        {
                            name = "Head_SwayCollider",
                            category = "Head",
                            bone = anchorBone,
                            localPosition = locPos + locRot * mid,
                            localRotation = locRot * rot,
                            center = Vector3.zero,
                            startRadius = r0,
                            endRadius = r1,
                            length = seg + r0 + r1,
                            direction = 0,
                            reverseDirection = false,
                            radiusSeparation = true,
                            alignedOnCenter = true
                        });
                    }
                }

                // ------------------------------------------------------------
                // 2. Extract MagicaCloth + MagicaClothController + SkirtConstraint
                // ------------------------------------------------------------
                var clothCtrlByMcId = new Dictionary<long, (long ctrlId, JObject data)>();
                var skirtConByCtrlId = new Dictionary<long, JObject>();
                foreach (var kv in mbById)
                {
                    if (kv.Value.type == "PRISM.Module.CustomMagicaCloth.MagicaClothController")
                    {
                        long mcId = (long)(kv.Value.data["magicaCloth"]?["m_PathID"] ?? 0);
                        if (mcId != 0) clothCtrlByMcId[mcId] = (kv.Key, kv.Value.data);
                    }
                    else if (kv.Value.type == "PRISM.Module.CustomMagicaCloth.SkirtConstraint.SkirtConstraint")
                    {
                        long ctrlId = (long)(kv.Value.data["clothController"]?["m_PathID"] ?? 0);
                        if (ctrlId != 0) skirtConByCtrlId[ctrlId] = kv.Value.data;
                    }
                }

                foreach (var kv in mbById)
                {
                    if (kv.Value.type != "MagicaCloth2.MagicaCloth") continue;
                    var d = kv.Value.data;
                    if (!IsEnabled(d)) continue;
                    var sd = d["serializeData"] as JObject;
                    if (sd == null) continue;

                    int clothType = (int?)sd["clothType"] ?? 1;
                    if (clothType != 1 && clothType != 10) continue; // Only BoneCloth(1) & BoneSpring(10)

                    long goId = (long)(d["m_GameObject"]?["m_PathID"] ?? 0);
                    string goName = helper.GetGoName(goId);
                    string buildId = (string)d["serializeData2"]?["preBuildData"]?["buildId"] ?? goName;

                    var rootBoneTokens = sd["rootBones"] as JArray;
                    if (rootBoneTokens == null || rootBoneTokens.Count == 0) continue;

                    var group = new PrismClothAndColliderDriver.ClothGroupEntry
                    {
                        groupName = rec.model + "/" + goName,
                        buildId = buildId,
                        sourceType = clothType == 10
                            ? PrismClothAndColliderDriver.ClothSourceType.MagicaBoneSpring
                            : PrismClothAndColliderDriver.ClothSourceType.MagicaBoneCloth,
                        connectionMode = (int?)sd["connectionMode"] ?? 0,
                        isHairGroup = isHairMod,
                        isSpringOnly = clothType == 10,
                        gravity = (float?)sd["gravity"] ?? 5f,
                        gravityDirection = ReadVec3(sd["gravityDirection"], Vector3.down),
                        gravityFalloff = (float?)sd["gravityFalloff"] ?? 0.5f,
                        blendWeight = (float?)sd["blendWeight"] ?? 1f,
                        damping = ReadCurveValue(sd["damping"], 0.25f, out var dampCurve),
                        dampingCurve = dampCurve,
                        radius = ReadCurveValue(sd["radius"], 0.03f, out var radCurve),
                        radiusCurve = radCurve,
                        useAngleRestoration = ((int?)sd["angleRestorationConstraint"]?["useAngleRestoration"] ?? 1) != 0,
                        angleRestorationStiffness = ReadCurveValue(sd["angleRestorationConstraint"]?["stiffness"], 0.2f, out var angRestCurve),
                        angleRestorationCurve = angRestCurve,
                        useAngleLimit = ((int?)sd["angleLimitConstraint"]?["useAngleLimit"] ?? 1) != 0,
                        angleLimit = ReadCurveValue(sd["angleLimitConstraint"]?["limitAngle"], 60f, out var angLimCurve),
                        angleLimitCurve = angLimCurve,
                        useSpring = ((int?)sd["springConstraint"]?["useSpring"] ?? 0) != 0,
                        springPower = (float?)sd["springConstraint"]?["springPower"] ?? 0.05f,
                        springLimitDistance = (float?)sd["springConstraint"]?["limitDistance"] ?? 0.1f,
                        localInertia = (float?)sd["inertiaConstraint"]?["localInertia"] ?? 0.8f,
                        worldInertia = (float?)sd["inertiaConstraint"]?["worldInertia"] ?? 0.2f,
                        friction = (float?)sd["colliderCollisionConstraint"]?["friction"] ?? 0.05f,
                    };

                    // Apply MagicaClothController collideCategories & body-param overrides
                    JObject skirtCon = null;
                    if (clothCtrlByMcId.TryGetValue(kv.Key, out var ctrlPair))
                    {
                        var ctrl = ctrlPair.data;
                        float tParam = EvalBodyParamT(ctrl, bodyShape);
                        if (IsParamEnabled(ctrl["springPower"])) group.springPower = EvalFloatParam(ctrl["springPower"], tParam, group.springPower);
                        if (IsParamEnabled(ctrl["limitDistance"])) group.springLimitDistance = EvalFloatParam(ctrl["limitDistance"], tParam, group.springLimitDistance);
                        if (IsParamEnabled(ctrl["inertia"])) group.localInertia = EvalFloatParam(ctrl["inertia"], tParam, group.localInertia);
                        if (IsParamEnabled(ctrl["radius"])) group.radius = EvalFloatParam(ctrl["radius"], tParam, group.radius);

                        if (ctrl["collideCategories"] is JArray cats)
                        {
                            foreach (var ct in cats)
                            {
                                string cstr = (string)ct;
                                if (string.IsNullOrEmpty(cstr)) continue;
                                if (cstr.Equals("Floor", StringComparison.OrdinalIgnoreCase) ||
                                    cstr.Equals("Plane", StringComparison.OrdinalIgnoreCase))
                                    group.collideFloor = true;
                                else if (!group.collideCategories.Contains(cstr))
                                    group.collideCategories.Add(cstr);
                            }
                        }

                        skirtConByCtrlId.TryGetValue(ctrlPair.ctrlId, out skirtCon);
                    }

                    // Strictly respect official MagicaClothController.collideCategories!
                    // Do NOT inject fallback "Head" onto HAIR_Front (official prefabs leave bangs empty so they rest naturally on the forehead).

                    // Detect skirt / lower-body coat group
                    string lowId = (goName + " " + buildId).ToLowerInvariant();
                    group.isSkirtGroup = isDressMod && !group.isSpringOnly &&
                        (skirtCon != null ||
                         lowId.Contains("skirt") || lowId.Contains("skart") ||
                         lowId.Contains("jamper") || lowId.Contains("coat") ||
                         (group.collideCategories.Contains("LeftLeg") && group.collideCategories.Contains("RightLeg") &&
                          !lowId.Contains("bow") && !lowId.Contains("bag") && !lowId.Contains("tail")));

                    // Populate SkirtConstraint data if present (or attach body hips/legs for any skirt group)
                    if (group.isSkirtGroup)
                    {
                        group.hipBone = hipBone;
                        group.leftUpLeg = leftUpLeg;
                        group.rightUpLeg = rightUpLeg;
                        group.leftLowLeg = leftLowLeg;
                        group.rightLowLeg = rightLowLeg;
                    }
                    var skirtRootLookup = new Dictionary<int, JObject>();
                    if (skirtCon != null && IsEnabled(skirtCon))
                    {
                        group.hasSkirtConstraint = true;
                        group.skirtConstraintWeight = (float?)skirtCon["weight"] ?? 1f;
                        group.borderMinAngle = (float?)skirtCon["borderMinAngle"] ?? 30f;
                        group.borderMaxAngle = (float?)skirtCon["borderMaxAngle"] ?? 90f;
                        group.constraintLowLegBone = ((int?)skirtCon["constraintLowLegBone"] ?? 0) != 0;
                        group.hipAxis = ReadVec3(skirtCon["hipData"]?["Axis"], Vector3.left);
                        group.leftUpLegAxis = ReadVec3(skirtCon["leftUpLegData"]?["Axis"], Vector3.left);
                        group.rightUpLegAxis = ReadVec3(skirtCon["rightUpLegData"]?["Axis"], Vector3.left);
                        group.leftLowLegAxis = ReadVec3(skirtCon["leftLowLegData"]?["Axis"], Vector3.left);
                        group.rightLowLegAxis = ReadVec3(skirtCon["rightLowLegData"]?["Axis"], Vector3.left);

                        if (skirtCon["rootBoneDataArray"] is JArray rda)
                        {
                            foreach (JObject entry in rda)
                            {
                                int idx = (int?)entry["RootBoneIndex"] ?? -1;
                                if (idx >= 0) skirtRootLookup[idx] = entry;
                            }
                        }
                    }

                    // Build bone chains from rootBones
                    for (int r = 0; r < rootBoneTokens.Count; r++)
                    {
                        long trId = (long)(rootBoneTokens[r]?["m_PathID"] ?? 0);
                        Transform rootTr = helper.ResolveTransform(trId);
                        if (!rootTr) continue;

                        var chainsForRoot = BuildChainsFromRoot(rootTr, hipBone, group.isSkirtGroup);
                        foreach (var ch in chainsForRoot)
                        {
                            if (skirtRootLookup.TryGetValue(r, out var sEntry))
                            {
                                ch.hasSkirtConstraint = true;
                                ch.leftCenterToRootDir = ReadVec3(sEntry["LeftCenterToRootDirection"]);
                                ch.rightCenterToRootDir = ReadVec3(sEntry["RightCenterToRootDirection"]);
                                ch.notReachLowLegBone = ((int?)sEntry["NotReachLowLegBone"] ?? 0) != 0;
                            }
                            group.chains.Add(ch);
                        }
                    }

                    if (group.chains.Count == 0) continue;

                    // Build horizontal links matching MagicaCloth2 connectionMode
                    BuildHorizontalLinks(group, group.connectionMode, maxDistThreshold: group.isSkirtGroup ? 0.28f : 0.18f);
                    driver.clothGroups.Add(group);
                }

                // ------------------------------------------------------------
                // 3. Extract PRISM.SwayString chains (used by ~1,175 dresses & ribbons!)
                // ------------------------------------------------------------
                var swaySkirtChains = new List<(PrismClothAndColliderDriver.BoneChainData chain, float subRate, HashSet<string> cats, bool floor)>();
                var swayCoatChains = new List<(PrismClothAndColliderDriver.BoneChainData chain, float subRate, HashSet<string> cats, bool floor)>();
                var swayOtherChains = new List<(PrismClothAndColliderDriver.BoneChainData chain, float subRate, HashSet<string> cats, bool floor)>();

                // Avoid double-driving a root bone that is already owned by a MagicaCloth group in this module
                var claimedRoots = new HashSet<Transform>();
                foreach (var g in driver.clothGroups)
                    foreach (var ch in g.chains)
                        if (ch.nodes.Count > 0 && ch.nodes[0].bone) claimedRoots.Add(ch.nodes[0].bone);

                foreach (var kv in mbById)
                {
                    if (kv.Value.type != "PRISM.SwayString") continue;
                    var d = kv.Value.data;
                    if (!IsEnabled(d)) continue;

                    long rootTrId = (long)(d["rootBone"]?["m_PathID"] ?? 0);
                    Transform rootTr = helper.ResolveTransform(rootTrId);
                    if (!rootTr || claimedRoots.Contains(rootTr)) continue;

                    string rLower = rootTr.name.ToLowerInvariant();
                    bool thighCol = ((int?)d["thighCollide"] ?? 0) != 0;
                    bool skirtCol = ((int?)d["skirtCollide"] ?? 0) != 0;
                    bool headCol = ((int?)d["headCollide"] ?? 0) != 0;
                    bool shoulderCol = ((int?)d["shoulderCollide"] ?? 0) != 0;
                    bool spineCol = ((int?)d["spineCollide"] ?? 0) != 0;
                    bool chestCol = ((int?)d["chestCollide"] ?? 0) != 0;
                    bool armCol = ((int?)d["armCollide"] ?? 0) != 0;
                    bool planeCol = ((int?)d["planeCollide"] ?? 0) != 0 || ((int?)d["xzPlaneCollide"] ?? 0) != 0;
                    float subRate = Mathf.Clamp01((float?)d["subRate"] ?? 0.25f);

                    var cats = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                    if (thighCol) { cats.Add("LeftLeg"); cats.Add("RightLeg"); }
                    if (skirtCol) cats.Add("Skirt");
                    if (headCol) cats.Add("Head");
                    if (shoulderCol) cats.Add("Shoulder");
                    if (spineCol) cats.Add("Spine");
                    if (chestCol) cats.Add("Chest");
                    if (armCol) { cats.Add("LeftArm"); cats.Add("RightArm"); cats.Add("LeftForeArm"); cats.Add("RightForeArm"); }

                    bool isSkirtBone = isDressMod && (rLower.Contains("skirt") || rLower.Contains("skart"));
                    bool isCoatBone = isDressMod && !isSkirtBone && (rLower.Contains("coat") || rLower.Contains("jamper") || rLower.Contains("cape"));

                    var built = BuildChainsFromRoot(rootTr, hipBone, isSkirtBone || isCoatBone);
                    foreach (var ch in built)
                    {
                        claimedRoots.Add(rootTr);
                        if (isSkirtBone) swaySkirtChains.Add((ch, subRate, cats, planeCol));
                        else if (isCoatBone) swayCoatChains.Add((ch, subRate, cats, planeCol));
                        else swayOtherChains.Add((ch, subRate, cats, planeCol));
                    }
                }

                AddSwayGroup(driver, rec.model + "/SwaySkirt", swaySkirtChains, isSkirt: true, isHair: isHairMod,
                    hipBone, leftUpLeg, rightUpLeg, leftLowLeg, rightLowLeg, linkLoop: true);
                AddSwayGroup(driver, rec.model + "/SwayCoat", swayCoatChains, isSkirt: true, isHair: isHairMod,
                    hipBone, leftUpLeg, rightUpLeg, leftLowLeg, rightLowLeg, linkLoop: false);
                AddSwayGroup(driver, rec.model + "/SwayRibbons", swayOtherChains, isSkirt: false, isHair: isHairMod,
                    hipBone, leftUpLeg, rightUpLeg, leftLowLeg, rightLowLeg, linkLoop: false);
            }

            return driver;
        }

        static void AddSwayGroup(
            PrismClothAndColliderDriver driver,
            string groupName,
            List<(PrismClothAndColliderDriver.BoneChainData chain, float subRate, HashSet<string> cats, bool floor)> items,
            bool isSkirt,
            bool isHair,
            Transform hipBone,
            Transform leftUpLeg,
            Transform rightUpLeg,
            Transform leftLowLeg,
            Transform rightLowLeg,
            bool linkLoop)
        {
            if (items.Count == 0) return;

            // Sort skirt/coat panels around Hips azimuth so horizontal ring links stitch exact neighbors
            if (isSkirt && hipBone && items.Count >= 2)
            {
                items.Sort((a, b) =>
                {
                    Vector3 pa = a.chain.nodes[0].bone.position - hipBone.position;
                    Vector3 pb = b.chain.nodes[0].bone.position - hipBone.position;
                    float angA = Mathf.Atan2(pa.x, pa.z);
                    float angB = Mathf.Atan2(pb.x, pb.z);
                    return angA.CompareTo(angB);
                });
            }

            float avgSub = items.Average(x => x.subRate);
            var allCats = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            bool anyFloor = false;
            foreach (var it in items)
            {
                foreach (var c in it.cats) allCats.Add(c);
                if (it.floor) anyFloor = true;
            }
            if (isSkirt)
            {
                allCats.Add("LeftLeg"); allCats.Add("RightLeg");
            }

            var grp = new PrismClothAndColliderDriver.ClothGroupEntry
            {
                groupName = groupName,
                buildId = isSkirt ? "sway_skirt" : "sway_ribbon",
                sourceType = PrismClothAndColliderDriver.ClothSourceType.PrismSwayString,
                connectionMode = isSkirt ? (linkLoop ? 2 : 3) : 0,
                isSkirtGroup = isSkirt,
                isHairGroup = isHair,
                isSpringOnly = false,
                gravity = isSkirt ? 5.2f : 5.8f,
                gravityDirection = Vector3.down,
                // Streamers/ribbons hang naturally with low gravityFalloff (matches Mano Ref-01!); skirts keep fuller silhouette
                gravityFalloff = isSkirt ? 0.45f : 0.22f,
                damping = isSkirt ? 0.16f : 0.20f,
                dampingCurve = AnimationCurve.Linear(0f, 0.7f, 1f, 1f),
                radius = isSkirt ? 0.012f : 0.015f,
                radiusCurve = AnimationCurve.Linear(0f, 0.8f, 1f, 1f),
                useAngleRestoration = true,
                angleRestorationStiffness = isSkirt
                    ? Mathf.Lerp(0.18f, 0.34f, avgSub)
                    : Mathf.Lerp(0.10f, 0.24f, avgSub),
                angleRestorationCurve = AnimationCurve.Linear(0f, 1f, 1f, 0.35f),
                useAngleLimit = true,
                angleLimit = isSkirt ? 72f : 80f,
                angleLimitCurve = AnimationCurve.Linear(0f, 0.55f, 1f, 1f),
                localInertia = 0.85f,
                worldInertia = 0.25f,
                friction = 0.05f,
                blendWeight = 1f,
                collideCategories = allCats.ToList(),
                collideFloor = anyFloor,
                hipBone = hipBone,
                leftUpLeg = leftUpLeg,
                rightUpLeg = rightUpLeg,
                leftLowLeg = leftLowLeg,
                rightLowLeg = rightLowLeg
            };

            foreach (var it in items) grp.chains.Add(it.chain);

            if (isSkirt && grp.chains.Count >= 2)
                BuildHorizontalLinks(grp, linkLoop ? 2 : 3, maxDistThreshold: 0.24f);

            driver.clothGroups.Add(grp);
        }

        static List<PrismClothAndColliderDriver.BoneChainData> BuildChainsFromRoot(
            Transform root, Transform hipBone, bool isSkirt)
        {
            var results = new List<PrismClothAndColliderDriver.BoneChainData>();
            var path = new List<Transform>();

            void Walk(Transform current)
            {
                path.Add(current);
                var clothChildren = new List<Transform>();
                for (int i = 0; i < current.childCount; i++)
                {
                    var ch = current.GetChild(i);
                    string nl = ch.name.ToLowerInvariant();
                    if (nl.Contains("collider") || ch.GetComponent<Renderer>() != null) continue;
                    clothChildren.Add(ch);
                }

                if (clothChildren.Count == 0)
                {
                    if (path.Count >= 2)
                    {
                        var chain = new PrismClothAndColliderDriver.BoneChainData { rootName = root.name };
                        for (int k = 0; k < path.Count; k++)
                        {
                            Transform t = path[k];
                            chain.nodes.Add(new PrismClothAndColliderDriver.ChainNodeData
                            {
                                bone = t,
                                restLocalPosition = t.localPosition,
                                restLocalRotation = t.localRotation,
                                restLength = k > 0 ? t.localPosition.magnitude : 0f,
                                restLocalDir = (k > 0 && t.localPosition.sqrMagnitude > 1e-8f)
                                    ? t.localPosition.normalized
                                    : Vector3.left
                            });
                        }

                        if (isSkirt && hipBone)
                        {
                            Vector3 samplePos = path[Mathf.Min(1, path.Count - 1)].position;
                            Vector3 rad = samplePos - hipBone.position;
                            Vector3 localRad = hipBone.InverseTransformDirection(rad);
                            chain.hipRestDir = localRad.sqrMagnitude > 1e-6f ? localRad.normalized : Vector3.forward;
                        }
                        results.Add(chain);
                    }
                }
                else
                {
                    foreach (var ch in clothChildren) Walk(ch);
                }

                path.RemoveAt(path.Count - 1);
            }

            Walk(root);
            return results;
        }

        static void BuildHorizontalLinks(PrismClothAndColliderDriver.ClothGroupEntry group, int connectionMode, float maxDistThreshold)
        {
            int count = group.chains.Count;
            if (count < 2 || connectionMode == 0) return;

            void TryLink(int a, int b)
            {
                var chA = group.chains[a];
                var chB = group.chains[b];
                int maxDepth = Mathf.Min(chA.nodes.Count, chB.nodes.Count);
                for (int i = 1; i < maxDepth; i++)
                {
                    Vector3 pA = chA.nodes[i].bone.position;
                    Vector3 pB = chB.nodes[i].bone.position;
                    float dist = Vector3.Distance(pA, pB);
                    if (dist < 1e-4f || dist > maxDistThreshold) continue;
                    group.horizontalLinks.Add(new PrismClothAndColliderDriver.HorizontalLink
                    {
                        chainA = a,
                        nodeA = i,
                        chainB = b,
                        nodeB = i,
                        restDistance = dist
                    });
                }
            }

            if (connectionMode == 2) // SequentialLoopMesh
            {
                for (int c = 0; c < count; c++) TryLink(c, (c + 1) % count);
            }
            else if (connectionMode == 3) // SequentialNonLoopMesh
            {
                for (int c = 0; c < count - 1; c++) TryLink(c, c + 1);
            }
            else if (connectionMode == 1) // Mesh (nearest neighbors at root level)
            {
                for (int a = 0; a < count; a++)
                {
                    for (int b = a + 1; b < count; b++)
                    {
                        float rootDist = Vector3.Distance(group.chains[a].nodes[0].bone.position, group.chains[b].nodes[0].bone.position);
                        if (rootDist <= maxDistThreshold * 0.75f) TryLink(a, b);
                    }
                }
            }
        }

        sealed class PrefabResolver
        {
            readonly GameObject module;
            readonly Dictionary<long, JToken> names;
            readonly Dictionary<long, JObject> transforms = new Dictionary<long, JObject>();
            readonly Dictionary<long, long> goToTransform = new Dictionary<long, long>();
            readonly ILookup<string, Transform> byName;

            public PrefabResolver(GameObject module, JArray objects, Dictionary<long, JToken> names)
            {
                this.module = module;
                this.names = names;
                foreach (var o in objects)
                {
                    if ((string)o["type"] != "Transform") continue;
                    long tid = (long)o["path_id"];
                    var d = (JObject)o["data"];
                    transforms[tid] = d;
                    long gid = (long)(d["m_GameObject"]?["m_PathID"] ?? 0);
                    if (gid != 0) goToTransform[gid] = tid;
                }
                byName = module.GetComponentsInChildren<Transform>(true)
                    .ToLookup(t => t.name, StringComparer.OrdinalIgnoreCase);
            }

            public string GetGoName(long goId)
            {
                return names.TryGetValue(goId, out var tok) ? ((string)tok["m_Name"] ?? "") : "";
            }

            public Transform ResolveTransform(long trId)
            {
                if (trId == 0 || !transforms.TryGetValue(trId, out var td)) return null;
                long goId = (long)(td["m_GameObject"]?["m_PathID"] ?? 0);
                string goName = GetGoName(goId);
                if (string.IsNullOrEmpty(goName)) return null;

                var candidates = byName[goName].ToArray();
                if (candidates.Length == 1) return candidates[0];
                if (candidates.Length == 0) return null;

                // Disambiguate using parent GameObject name
                long fatherTrId = (long)(td["m_Father"]?["m_PathID"] ?? 0);
                if (fatherTrId != 0 && transforms.TryGetValue(fatherTrId, out var ftd))
                {
                    string fatherName = GetGoName((long)(ftd["m_GameObject"]?["m_PathID"] ?? 0));
                    var matched = candidates.FirstOrDefault(c => c.parent && c.parent.name.Equals(fatherName, StringComparison.OrdinalIgnoreCase));
                    if (matched) return matched;
                }
                return candidates[0];
            }

            public bool ResolveColliderTransform(long goId, out Transform anchorBone, out Vector3 localPos, out Quaternion localRot)
            {
                anchorBone = null;
                localPos = Vector3.zero;
                localRot = Quaternion.identity;
                if (!goToTransform.TryGetValue(goId, out long curTid)) return false;

                int guard = 0;
                while (curTid != 0 && guard++ < 32)
                {
                    Transform existing = ResolveTransform(curTid);
                    if (existing)
                    {
                        anchorBone = existing;
                        return true;
                    }
                    if (!transforms.TryGetValue(curTid, out var td)) break;
                    Vector3 lp = ReadVec3(td["m_LocalPosition"]);
                    Quaternion lr = ReadQuat(td["m_LocalRotation"]);
                    localPos = lp + lr * localPos;
                    localRot = lr * localRot;
                    curTid = (long)(td["m_Father"]?["m_PathID"] ?? 0);
                }

                anchorBone = module.transform;
                return true;
            }
        }

        static Transform FindBone(GameObject root, string name)
        {
            if (!root) return null;
            return root.GetComponentsInChildren<Transform>(true)
                .FirstOrDefault(t => t.name.Equals(name, StringComparison.OrdinalIgnoreCase));
        }

        static bool IsEnabled(JObject d) => ((int?)d["m_Enabled"] ?? 1) != 0;
        static bool IsParamEnabled(JToken p) => p != null && ((int?)p["IsEnable"] ?? 0) != 0;

        static float EvalBodyParamT(JObject ctrl, float bodyShape)
        {
            int pType = (int?)ctrl["bodyParamType"] ?? 0;
            if (pType == 0) return 0f;
            float minV = (float?)ctrl["minBodyParamValue"] ?? 0f;
            float maxV = (float?)ctrl["maxBodyParamValue"] ?? 1f;
            if (Mathf.Abs(maxV - minV) < 1e-5f) return 0f;
            return Mathf.Clamp01((bodyShape - minV) / (maxV - minV));
        }

        static float EvalFloatParam(JToken p, float t, float fallback)
        {
            if (p == null) return fallback;
            return Mathf.Lerp((float?)p["MinValue"] ?? fallback, (float?)p["MaxValue"] ?? fallback, t);
        }

        static Vector3 EvalVec3Param(JToken p, float t, Vector3 fallback)
        {
            if (p == null) return fallback;
            return Vector3.Lerp(ReadVec3(p["MinValue"], fallback), ReadVec3(p["MaxValue"], fallback), t);
        }

        static Vector3 ReadVec3(JToken tok, Vector3 fallback = default)
        {
            if (tok == null || tok.Type != JTokenType.Object) return fallback;
            return new Vector3((float?)tok["x"] ?? fallback.x, (float?)tok["y"] ?? fallback.y, (float?)tok["z"] ?? fallback.z);
        }

        static Quaternion ReadQuat(JToken tok)
        {
            if (tok == null || tok.Type != JTokenType.Object) return Quaternion.identity;
            var q = new Quaternion((float?)tok["x"] ?? 0f, (float?)tok["y"] ?? 0f, (float?)tok["z"] ?? 0f, (float?)tok["w"] ?? 1f);
            float mag = Mathf.Sqrt(q.x * q.x + q.y * q.y + q.z * q.z + q.w * q.w);
            return mag > 1e-6f ? new Quaternion(q.x / mag, q.y / mag, q.z / mag, q.w / mag) : Quaternion.identity;
        }

        static float ReadCurveValue(JToken tok, float fallback, out AnimationCurve curve)
        {
            curve = AnimationCurve.Linear(0f, 1f, 1f, 1f);
            if (tok == null || tok.Type != JTokenType.Object) return fallback;
            float val = (float?)tok["value"] ?? fallback;
            bool useCurve = ((int?)tok["useCurve"] ?? 0) != 0;
            if (useCurve && tok["curve"]?["m_Curve"] is JArray keys && keys.Count > 0)
            {
                var kfs = new Keyframe[keys.Count];
                for (int i = 0; i < keys.Count; i++)
                {
                    var k = keys[i];
                    kfs[i] = new Keyframe(
                        (float?)k["time"] ?? 0f,
                        (float?)k["value"] ?? 1f,
                        (float?)k["inSlope"] ?? 0f,
                        (float?)k["outSlope"] ?? 0f);
                }
                curve = new AnimationCurve(kfs);
            }
            return val;
        }

        static string InferCategoryFromName(string goName)
        {
            if (string.IsNullOrEmpty(goName)) return "Body";
            string s = goName.Replace("_Collider", "").Replace("Collider", "");
            if (s.StartsWith("LeftUpLeg", StringComparison.OrdinalIgnoreCase) || s.StartsWith("LeftLeg", StringComparison.OrdinalIgnoreCase)) return "LeftLeg";
            if (s.StartsWith("RightUpLeg", StringComparison.OrdinalIgnoreCase) || s.StartsWith("RightLeg", StringComparison.OrdinalIgnoreCase)) return "RightLeg";
            if (s.StartsWith("Hips", StringComparison.OrdinalIgnoreCase)) return "Hip";
            if (s.StartsWith("Spine", StringComparison.OrdinalIgnoreCase) || s.StartsWith("Neck", StringComparison.OrdinalIgnoreCase)) return "Spine";
            if (s.StartsWith("Chest", StringComparison.OrdinalIgnoreCase)) return "Chest";
            if (s.Contains("Shoulder")) return "Shoulder";
            if (s.StartsWith("LeftForeArm", StringComparison.OrdinalIgnoreCase) || s.StartsWith("LeftHand", StringComparison.OrdinalIgnoreCase)) return "LeftForeArm";
            if (s.StartsWith("RightForeArm", StringComparison.OrdinalIgnoreCase) || s.StartsWith("RightHand", StringComparison.OrdinalIgnoreCase)) return "RightForeArm";
            if (s.StartsWith("LeftArm", StringComparison.OrdinalIgnoreCase)) return "LeftArm";
            if (s.StartsWith("RightArm", StringComparison.OrdinalIgnoreCase)) return "RightArm";
            if (s.StartsWith("Head", StringComparison.OrdinalIgnoreCase)) return "Head";
            return s;
        }
    }
}
