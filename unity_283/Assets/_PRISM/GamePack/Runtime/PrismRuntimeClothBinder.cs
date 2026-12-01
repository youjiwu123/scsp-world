using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace Prism283.GamePack
{
    /// <summary>
    /// Pure runtime cloth & collider feeder (zero UnityEditor dependency).
    /// Converts offline-extracted JSON physics metadata into PrismClothAndColliderDriver entries
    /// with 1:1 parameter parity with Dialogue B's PrismClothPhysicsBakerEditor.
    /// </summary>
    public static class PrismRuntimeClothBinder
    {
        public sealed class ModuleBindingInput
        {
            public GameObject module;
            public ModuleMeta meta;
        }

        public static PrismClothAndColliderDriver Bind(
            GameObject characterRoot,
            GameObject bodyModule,
            GameObject headModule,
            List<ModuleBindingInput> modules,
            float bodyShape)
        {
            var driver = characterRoot.GetComponent<PrismClothAndColliderDriver>();
            if (!driver) driver = characterRoot.AddComponent<PrismClothAndColliderDriver>();
            driver.colliders.Clear();
            driver.clothGroups.Clear();

            Transform hipBone = FindBone(bodyModule, "Hips");
            Transform leftUpLeg = FindBone(bodyModule, "LeftUpLeg");
            Transform rightUpLeg = FindBone(bodyModule, "RightUpLeg");
            Transform leftLowLeg = FindBone(bodyModule, "LeftLeg");
            Transform rightLowLeg = FindBone(bodyModule, "RightLeg");

            bool headHasMagicaHeadCollider = false;

            foreach (var rec in modules)
            {
                if (!rec.module || rec.meta == null) continue;
                string model = rec.meta.name ?? rec.module.name;
                bool isHairMod = model.StartsWith("m_hair_", StringComparison.OrdinalIgnoreCase);
                bool isHeadMod = model.StartsWith("m_head_", StringComparison.OrdinalIgnoreCase);
                bool isDressMod = model.StartsWith("m_dress", StringComparison.OrdinalIgnoreCase);

                var byName = rec.module.GetComponentsInChildren<Transform>(true)
                    .ToLookup(t => t.name, StringComparer.OrdinalIgnoreCase);

                // 1. Capsule Colliders
                if (rec.meta.capsuleColliders != null)
                {
                    foreach (var cc in rec.meta.capsuleColliders)
                    {
                        if (!ResolveColliderChain(rec.module.transform, byName, cc.chain,
                                out Transform anchorBone, out Vector3 locPos, out Quaternion locRot))
                            continue;

                        float tParam = EvalBodyParamT(cc.bodyParamType, cc.minBodyParamValue, cc.maxBodyParamValue, bodyShape);
                        float len = cc.lengthParam != null && cc.lengthParam.Length == 2
                            ? Mathf.Lerp(cc.lengthParam[0], cc.lengthParam[1], tParam) : cc.length;
                        float startR = cc.startRadiusParam != null && cc.startRadiusParam.Length == 2
                            ? Mathf.Lerp(cc.startRadiusParam[0], cc.startRadiusParam[1], tParam) : cc.startRadius;
                        float endR = cc.endRadiusParam != null && cc.endRadiusParam.Length == 2
                            ? Mathf.Lerp(cc.endRadiusParam[0], cc.endRadiusParam[1], tParam) : cc.endRadius;
                        Vector3 center = cc.centerParam != null && cc.centerParam.Length == 2
                            ? Vector3.Lerp(ToVec3(cc.centerParam[0]), ToVec3(cc.centerParam[1]), tParam)
                            : ToVec3(cc.center);

                        if (isHeadMod && string.Equals(cc.category, "Head", StringComparison.OrdinalIgnoreCase))
                            headHasMagicaHeadCollider = true;

                        driver.colliders.Add(new PrismClothAndColliderDriver.CapsuleColliderEntry
                        {
                            name = cc.name,
                            category = cc.category,
                            bone = anchorBone,
                            localPosition = locPos,
                            localRotation = locRot,
                            center = center,
                            startRadius = startR,
                            endRadius = cc.radiusSeparation ? endR : startR,
                            length = len,
                            direction = cc.direction,
                            reverseDirection = cc.reverseDirection,
                            radiusSeparation = cc.radiusSeparation,
                            alignedOnCenter = cc.alignedOnCenter
                        });
                    }
                }

                // Fallback Head SwayBoneCollider
                if (isHeadMod && !headHasMagicaHeadCollider && rec.meta.swayColliders != null)
                {
                    foreach (var sc in rec.meta.swayColliders)
                    {
                        if (!ResolveColliderChain(rec.module.transform, byName, sc.chain,
                                out Transform anchorBone, out Vector3 locPos, out Quaternion locRot))
                            continue;
                        Vector3 c0 = ToVec3(sc.c0);
                        Vector3 c1 = ToVec3(sc.c1);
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
                            startRadius = sc.r0,
                            endRadius = sc.r1,
                            length = seg + sc.r0 + sc.r1,
                            direction = 0,
                            reverseDirection = false,
                            radiusSeparation = true,
                            alignedOnCenter = true
                        });
                    }
                }

                // 2. MagicaCloth groups
                if (rec.meta.magicaGroups != null)
                {
                    foreach (var mg in rec.meta.magicaGroups)
                    {
                        if (mg.rootBones == null || mg.rootBones.Count == 0) continue;
                        float tParam = EvalBodyParamT(mg.bodyParamType, mg.minBodyParamValue, mg.maxBodyParamValue, bodyShape);

                        var group = new PrismClothAndColliderDriver.ClothGroupEntry
                        {
                            groupName = model + "/" + mg.goName,
                            buildId = mg.buildId,
                            sourceType = mg.clothType == 10
                                ? PrismClothAndColliderDriver.ClothSourceType.MagicaBoneSpring
                                : PrismClothAndColliderDriver.ClothSourceType.MagicaBoneCloth,
                            connectionMode = mg.connectionMode,
                            isHairGroup = isHairMod,
                            isSpringOnly = mg.clothType == 10,
                            gravity = mg.gravity,
                            gravityDirection = ToVec3(mg.gravityDirection, Vector3.down),
                            gravityFalloff = mg.gravityFalloff,
                            blendWeight = mg.blendWeight,
                            damping = mg.damping,
                            dampingCurve = ToCurve(mg.dampingCurve),
                            radius = mg.radiusParam != null && mg.radiusParam.Length == 2
                                ? Mathf.Lerp(mg.radiusParam[0], mg.radiusParam[1], tParam) : mg.radius,
                            radiusCurve = ToCurve(mg.radiusCurve),
                            useAngleRestoration = mg.useAngleRestoration,
                            angleRestorationStiffness = mg.angleRestorationStiffness,
                            angleRestorationCurve = ToCurve(mg.angleRestorationCurve),
                            useAngleLimit = mg.useAngleLimit,
                            angleLimit = mg.angleLimit,
                            angleLimitCurve = ToCurve(mg.angleLimitCurve),
                            useSpring = mg.useSpring,
                            springPower = mg.springPowerParam != null && mg.springPowerParam.Length == 2
                                ? Mathf.Lerp(mg.springPowerParam[0], mg.springPowerParam[1], tParam) : mg.springPower,
                            springLimitDistance = mg.limitDistanceParam != null && mg.limitDistanceParam.Length == 2
                                ? Mathf.Lerp(mg.limitDistanceParam[0], mg.limitDistanceParam[1], tParam) : mg.springLimitDistance,
                            localInertia = mg.inertiaParam != null && mg.inertiaParam.Length == 2
                                ? Mathf.Lerp(mg.inertiaParam[0], mg.inertiaParam[1], tParam) : mg.localInertia,
                            worldInertia = mg.worldInertia,
                            friction = mg.friction,
                            collideCategories = new List<string>(mg.collideCategories ?? new List<string>()),
                            collideFloor = mg.collideFloor
                        };

                        string lowId = ((mg.goName ?? "") + " " + (mg.buildId ?? "")).ToLowerInvariant();
                        group.isSkirtGroup = isDressMod && !group.isSpringOnly &&
                            (mg.skirtConstraint != null ||
                             lowId.Contains("skirt") || lowId.Contains("skart") ||
                             lowId.Contains("jamper") || lowId.Contains("coat") ||
                             (group.collideCategories.Contains("LeftLeg") && group.collideCategories.Contains("RightLeg") &&
                              !lowId.Contains("bow") && !lowId.Contains("bag") && !lowId.Contains("tail")));

                        if (group.isSkirtGroup)
                        {
                            group.hipBone = hipBone;
                            group.leftUpLeg = leftUpLeg;
                            group.rightUpLeg = rightUpLeg;
                            group.leftLowLeg = leftLowLeg;
                            group.rightLowLeg = rightLowLeg;
                        }

                        var skirtRootLookup = new Dictionary<int, SkirtRootMeta>();
                        if (mg.skirtConstraint != null)
                        {
                            var sc = mg.skirtConstraint;
                            group.hasSkirtConstraint = true;
                            group.skirtConstraintWeight = sc.weight;
                            group.borderMinAngle = sc.borderMinAngle;
                            group.borderMaxAngle = sc.borderMaxAngle;
                            group.constraintLowLegBone = sc.constraintLowLegBone;
                            group.hipAxis = ToVec3(sc.hipAxis, Vector3.left);
                            group.leftUpLegAxis = ToVec3(sc.leftUpLegAxis, Vector3.left);
                            group.rightUpLegAxis = ToVec3(sc.rightUpLegAxis, Vector3.left);
                            group.leftLowLegAxis = ToVec3(sc.leftLowLegAxis, Vector3.left);
                            group.rightLowLegAxis = ToVec3(sc.rightLowLegAxis, Vector3.left);
                            if (sc.roots != null)
                            {
                                foreach (var rEntry in sc.roots)
                                    if (rEntry.rootBoneIndex >= 0) skirtRootLookup[rEntry.rootBoneIndex] = rEntry;
                            }
                        }

                        for (int r = 0; r < mg.rootBones.Count; r++)
                        {
                            var rb = mg.rootBones[r];
                            Transform rootTr = ResolveBone(byName, rb.name, rb.parentName);
                            if (!rootTr) continue;
                            var chains = BuildChainsFromRoot(rootTr, hipBone, group.isSkirtGroup);
                            foreach (var ch in chains)
                            {
                                if (skirtRootLookup.TryGetValue(r, out var sEntry))
                                {
                                    ch.hasSkirtConstraint = true;
                                    ch.leftCenterToRootDir = ToVec3(sEntry.leftDir);
                                    ch.rightCenterToRootDir = ToVec3(sEntry.rightDir);
                                    ch.notReachLowLegBone = sEntry.notReachLowLeg;
                                }
                                group.chains.Add(ch);
                            }
                        }

                        if (group.chains.Count == 0) continue;
                        BuildHorizontalLinks(group, group.connectionMode, group.isSkirtGroup ? 0.28f : 0.18f);
                        driver.clothGroups.Add(group);
                    }
                }

                // 3. PRISM.SwayString chains
                if (rec.meta.swayStrings != null && rec.meta.swayStrings.Count > 0)
                {
                    var claimedRoots = new HashSet<Transform>();
                    foreach (var g in driver.clothGroups)
                        foreach (var ch in g.chains)
                            if (ch.nodes.Count > 0 && ch.nodes[0].bone) claimedRoots.Add(ch.nodes[0].bone);

                    var swaySkirt = new List<(PrismClothAndColliderDriver.BoneChainData chain, float subRate, HashSet<string> cats, bool floor)>();
                    var swayCoat = new List<(PrismClothAndColliderDriver.BoneChainData chain, float subRate, HashSet<string> cats, bool floor)>();
                    var swayOther = new List<(PrismClothAndColliderDriver.BoneChainData chain, float subRate, HashSet<string> cats, bool floor)>();

                    foreach (var sw in rec.meta.swayStrings)
                    {
                        Transform rootTr = ResolveBone(byName, sw.rootName, sw.parentName);
                        if (!rootTr || claimedRoots.Contains(rootTr)) continue;

                        string rLower = rootTr.name.ToLowerInvariant();
                        bool isSkirtBone = isDressMod && (rLower.Contains("skirt") || rLower.Contains("skart"));
                        bool isCoatBone = isDressMod && !isSkirtBone && (rLower.Contains("coat") || rLower.Contains("jamper") || rLower.Contains("cape"));
                        var cats = new HashSet<string>(sw.collideCategories ?? new List<string>(), StringComparer.OrdinalIgnoreCase);

                        var built = BuildChainsFromRoot(rootTr, hipBone, isSkirtBone || isCoatBone);
                        foreach (var ch in built)
                        {
                            claimedRoots.Add(rootTr);
                            if (isSkirtBone) swaySkirt.Add((ch, sw.subRate, cats, sw.collideFloor));
                            else if (isCoatBone) swayCoat.Add((ch, sw.subRate, cats, sw.collideFloor));
                            else swayOther.Add((ch, sw.subRate, cats, sw.collideFloor));
                        }
                    }

                    AddSwayGroup(driver, model + "/SwaySkirt", swaySkirt, true, isHairMod, hipBone, leftUpLeg, rightUpLeg, leftLowLeg, rightLowLeg, true);
                    AddSwayGroup(driver, model + "/SwayCoat", swayCoat, true, isHairMod, hipBone, leftUpLeg, rightUpLeg, leftLowLeg, rightLowLeg, false);
                    AddSwayGroup(driver, model + "/SwayRibbons", swayOther, false, isHairMod, hipBone, leftUpLeg, rightUpLeg, leftLowLeg, rightLowLeg, false);
                }
            }

            driver.RebuildRuntimeState();
            var fixedRunner = characterRoot.GetComponent<PrismFixedStepClothRunner>();
            if (!fixedRunner) fixedRunner = characterRoot.AddComponent<PrismFixedStepClothRunner>();
            fixedRunner.BindDriver(driver);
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

            if (isSkirt && hipBone && items.Count >= 2)
            {
                items.Sort((a, b) =>
                {
                    Vector3 pa = a.chain.nodes[0].bone.position - hipBone.position;
                    Vector3 pb = b.chain.nodes[0].bone.position - hipBone.position;
                    return Mathf.Atan2(pa.x, pa.z).CompareTo(Mathf.Atan2(pb.x, pb.z));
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
                allCats.Add("LeftLeg");
                allCats.Add("RightLeg");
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
                gravityFalloff = isSkirt ? 0.45f : 0.22f,
                damping = isSkirt ? 0.16f : 0.20f,
                dampingCurve = AnimationCurve.Linear(0f, 0.7f, 1f, 1f),
                radius = isSkirt ? 0.012f : 0.015f,
                radiusCurve = AnimationCurve.Linear(0f, 0.8f, 1f, 1f),
                useAngleRestoration = true,
                angleRestorationStiffness = isSkirt ? Mathf.Lerp(0.18f, 0.34f, avgSub) : Mathf.Lerp(0.10f, 0.24f, avgSub),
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
                BuildHorizontalLinks(grp, linkLoop ? 2 : 3, 0.24f);
            driver.clothGroups.Add(grp);
        }

        static List<PrismClothAndColliderDriver.BoneChainData> BuildChainsFromRoot(Transform root, Transform hipBone, bool isSkirt)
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
                                restLocalDir = (k > 0 && t.localPosition.sqrMagnitude > 1e-8f) ? t.localPosition.normalized : Vector3.left
                            });
                        }
                        if (isSkirt && hipBone)
                        {
                            Vector3 samplePos = path[Mathf.Min(1, path.Count - 1)].position;
                            Vector3 localRad = hipBone.InverseTransformDirection(samplePos - hipBone.position);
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
                    float dist = Vector3.Distance(chA.nodes[i].bone.position, chB.nodes[i].bone.position);
                    if (dist < 1e-4f || dist > maxDistThreshold) continue;
                    group.horizontalLinks.Add(new PrismClothAndColliderDriver.HorizontalLink
                    {
                        chainA = a, nodeA = i, chainB = b, nodeB = i, restDistance = dist
                    });
                }
            }

            if (connectionMode == 2)
                for (int c = 0; c < count; c++) TryLink(c, (c + 1) % count);
            else if (connectionMode == 3)
                for (int c = 0; c < count - 1; c++) TryLink(c, c + 1);
            else if (connectionMode == 1)
            {
                for (int a = 0; a < count; a++)
                    for (int b = a + 1; b < count; b++)
                        if (Vector3.Distance(group.chains[a].nodes[0].bone.position, group.chains[b].nodes[0].bone.position) <= maxDistThreshold * 0.75f)
                            TryLink(a, b);
            }
        }

        static bool ResolveColliderChain(
            Transform moduleRoot,
            ILookup<string, Transform> byName,
            List<TransformChainNodeMeta> chain,
            out Transform anchorBone,
            out Vector3 localPos,
            out Quaternion localRot)
        {
            anchorBone = null;
            localPos = Vector3.zero;
            localRot = Quaternion.identity;
            if (chain == null || chain.Count == 0) return false;

            for (int i = 0; i < chain.Count; i++)
            {
                var node = chain[i];
                string parentName = (i + 1 < chain.Count) ? chain[i + 1].name : null;
                Transform existing = ResolveBone(byName, node.name, parentName);
                if (existing)
                {
                    anchorBone = existing;
                    return true;
                }
                Vector3 lp = ToVec3(node.localPos);
                Quaternion lr = ToQuat(node.localRot);
                localPos = lp + lr * localPos;
                localRot = lr * localRot;
            }
            anchorBone = moduleRoot;
            return true;
        }

        static Transform ResolveBone(ILookup<string, Transform> byName, string name, string parentName)
        {
            if (string.IsNullOrEmpty(name)) return null;
            var candidates = byName[name].ToArray();
            if (candidates.Length == 0) return null;
            if (candidates.Length == 1) return candidates[0];
            if (!string.IsNullOrEmpty(parentName))
            {
                var matched = candidates.FirstOrDefault(c => c.parent && c.parent.name.Equals(parentName, StringComparison.OrdinalIgnoreCase));
                if (matched) return matched;
            }
            return candidates[0];
        }

        static Transform FindBone(GameObject root, string name)
        {
            if (!root) return null;
            return root.GetComponentsInChildren<Transform>(true)
                .FirstOrDefault(t => t.name.Equals(name, StringComparison.OrdinalIgnoreCase));
        }

        static float EvalBodyParamT(int bodyParamType, float minV, float maxV, float bodyShape)
        {
            if (bodyParamType == 0 || Mathf.Abs(maxV - minV) < 1e-5f) return 0f;
            return Mathf.Clamp01((bodyShape - minV) / (maxV - minV));
        }

        static Vector3 ToVec3(float[] a, Vector3 fallback = default)
        {
            if (a == null || a.Length < 3) return fallback;
            return new Vector3(a[0], a[1], a[2]);
        }

        static Quaternion ToQuat(float[] a)
        {
            if (a == null || a.Length < 4) return Quaternion.identity;
            var q = new Quaternion(a[0], a[1], a[2], a[3]);
            float mag = Mathf.Sqrt(q.x * q.x + q.y * q.y + q.z * q.z + q.w * q.w);
            return mag > 1e-6f ? new Quaternion(q.x / mag, q.y / mag, q.z / mag, q.w / mag) : Quaternion.identity;
        }

        static AnimationCurve ToCurve(List<float[]> kfs)
        {
            if (kfs == null || kfs.Count == 0) return AnimationCurve.Linear(0f, 1f, 1f, 1f);
            var arr = new Keyframe[kfs.Count];
            for (int i = 0; i < kfs.Count; i++)
            {
                var k = kfs[i];
                arr[i] = new Keyframe(k[0], k[1], k.Length > 2 ? k[2] : 0f, k.Length > 3 ? k[3] : 0f);
            }
            return new AnimationCurve(arr);
        }
    }
}
