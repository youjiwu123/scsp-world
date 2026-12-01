using System;
using System.Collections.Generic;
using UnityEngine;

namespace Prism283
{
    /// <summary>
    /// Zero-dependency lightweight runtime bone-chain cloth & capsule collider solver for PRISM characters.
    /// Consumes official serialized parameters from MagicaCloth2 (BoneCloth/BoneSpring), PRISM.SwayString,
    /// PRISM.SkirtConstraint, PRISM.ConeConstrain, and MagicaCapsuleCollider across body/head/hair/accessory modules.
    /// Supports both deterministic static-pose warmup (for offline 4K renders) and realtime LateUpdate Q-bounce simulation.
    /// </summary>
    [ExecuteAlways, DisallowMultipleComponent, DefaultExecutionOrder(1050)]
    public sealed class PrismClothAndColliderDriver : MonoBehaviour
    {
        public enum ClothSourceType
        {
            MagicaBoneCloth = 1,
            MagicaBoneSpring = 10,
            PrismSwayString = 20
        }

        [Serializable]
        public sealed class CapsuleColliderEntry
        {
            public string name;
            public string category;
            public Transform bone;
            public Vector3 localPosition;
            public Quaternion localRotation = Quaternion.identity;
            public Vector3 center;
            public float startRadius = 0.05f;
            public float endRadius = 0.05f;
            public float length = 0.2f;
            public int direction;         // 0=X, 1=Y, 2=Z
            public bool reverseDirection;
            public bool radiusSeparation;
            public bool alignedOnCenter;
        }

        [Serializable]
        public sealed class ChainNodeData
        {
            public Transform bone;
            public Vector3 restLocalPosition;
            public Quaternion restLocalRotation = Quaternion.identity;
            public float restLength;
            public Vector3 restLocalDir = Vector3.left; // Maya/PRISM bones default along -X
        }

        [Serializable]
        public sealed class BoneChainData
        {
            public string rootName;
            public List<ChainNodeData> nodes = new List<ChainNodeData>();
            public Vector3 hipRestDir = Vector3.forward; // radial direction from hip center in hip-local space
            public bool hasSkirtConstraint;
            public Vector3 leftCenterToRootDir;
            public Vector3 rightCenterToRootDir;
            public bool notReachLowLegBone;
        }

        [Serializable]
        public sealed class HorizontalLink
        {
            public int chainA;
            public int nodeA;
            public int chainB;
            public int nodeB;
            public float restDistance;
        }

        [Serializable]
        public sealed class ClothGroupEntry
        {
            public string groupName;
            public string buildId;
            public ClothSourceType sourceType = ClothSourceType.MagicaBoneCloth;
            public int connectionMode; // 0=Line, 1=Mesh, 2=SequentialLoopMesh, 3=SequentialNonLoopMesh
            public bool isSkirtGroup;
            public bool isHairGroup;
            public bool isSpringOnly;

            public float gravity = 5.0f;
            public Vector3 gravityDirection = Vector3.down;
            public float gravityFalloff = 0.5f;

            public float damping = 0.25f;
            public AnimationCurve dampingCurve = AnimationCurve.Linear(0f, 1f, 1f, 1f);

            public float radius = 0.03f;
            public AnimationCurve radiusCurve = AnimationCurve.Linear(0f, 1f, 1f, 1f);

            public bool useAngleRestoration = true;
            public float angleRestorationStiffness = 0.25f;
            public AnimationCurve angleRestorationCurve = AnimationCurve.Linear(0f, 1f, 1f, 0.5f);

            public bool useAngleLimit = true;
            public float angleLimit = 60f;
            public AnimationCurve angleLimitCurve = AnimationCurve.Linear(0f, 0.5f, 1f, 1f);

            public bool useSpring;
            public float springPower = 0.05f;
            public float springLimitDistance = 0.1f;

            public float localInertia = 0.8f;
            public float worldInertia = 0.2f;
            public float friction = 0.05f;
            public float blendWeight = 1.0f;

            public List<string> collideCategories = new List<string>();
            public bool collideFloor;

            // Optional SkirtConstraint metadata attached to this cloth group
            public bool hasSkirtConstraint;
            public float skirtConstraintWeight = 1.0f;
            public float borderMinAngle = 30f;
            public float borderMaxAngle = 90f;
            public bool constraintLowLegBone;
            public Transform hipBone;
            public Vector3 hipAxis = Vector3.left;
            public Transform leftUpLeg;
            public Vector3 leftUpLegAxis = Vector3.left;
            public Transform rightUpLeg;
            public Vector3 rightUpLegAxis = Vector3.left;
            public Transform leftLowLeg;
            public Vector3 leftLowLegAxis = Vector3.left;
            public Transform rightLowLeg;
            public Vector3 rightLowLegAxis = Vector3.left;

            public List<BoneChainData> chains = new List<BoneChainData>();
            public List<HorizontalLink> horizontalLinks = new List<HorizontalLink>();
        }

        [Header("Master Controls")]
        public bool enableSimulation = true;
        [Range(0f, 1f)] public float masterBlend = 1.0f;
        public float floorY = 0f;
        public float teleportDistance = 0.45f;

        // Non-invasive M0/Drama hook: when true, isSkirtGroup chains are skipped so official admot_dress_sitwait* owns Skirt_* bones
        // while hair/ribbons/necktie chains continue simulating untouched.
        [NonSerialized] bool suppressSkirtGroups;
        public bool AreSkirtGroupsMuted => suppressSkirtGroups;
        public void SetSkirtGroupsMuted(bool muted) => suppressSkirtGroups = muted;

        [Header("Serialized PRISM Physics Data")]
        public List<CapsuleColliderEntry> colliders = new List<CapsuleColliderEntry>();
        public List<ClothGroupEntry> clothGroups = new List<ClothGroupEntry>();

        // Runtime simulation buffers (non-serialized)
        struct RuntimeCapsule
        {
            public Vector3 p0;
            public Vector3 p1;
            public float r0;
            public float r1;
            public string category;
            public bool isLegOrHip;
        }

        sealed class RuntimeParticle
        {
            public Vector3 pos;
            public Vector3 prevPos;
            public Vector3 restWorldPos;
            public Vector3 restWorldDir; // parent-to-self rest direction in world space
            public float worldLen;
            public float depthRatio;
            public float worldRadius;
            public Vector3 outwardHint;
        }

        sealed class RuntimeChain
        {
            public BoneChainData src;
            public RuntimeParticle[] particles;
            public Quaternion[] baseWorldRots;
        }

        sealed class RuntimeGroup
        {
            public ClothGroupEntry src;
            public RuntimeChain[] chains;
            public List<int> colliderIndices = new List<int>();
        }

        RuntimeCapsule[] runtimeCapsules;
        RuntimeGroup[] runtimeGroups;
        Vector3 lastRootPos;
        bool initialized;
        float timeAccumulator;

        const float FixedSimDt = 1f / 60f;

        void OnEnable()
        {
            initialized = false;
        }

        public void RebuildRuntimeState()
        {
            if (clothGroups == null || clothGroups.Count == 0)
            {
                initialized = false;
                return;
            }

            // Build category -> collider index map
            var byCat = new Dictionary<string, List<int>>(StringComparer.OrdinalIgnoreCase);
            int colCount = colliders != null ? colliders.Count : 0;
            runtimeCapsules = new RuntimeCapsule[colCount];
            for (int i = 0; i < colCount; i++)
            {
                var c = colliders[i];
                if (c == null || string.IsNullOrEmpty(c.category)) continue;
                if (!byCat.TryGetValue(c.category, out var list))
                {
                    list = new List<int>();
                    byCat[c.category] = list;
                }
                list.Add(i);
            }

            runtimeGroups = new RuntimeGroup[clothGroups.Count];
            for (int g = 0; g < clothGroups.Count; g++)
            {
                var srcGroup = clothGroups[g];
                var rg = new RuntimeGroup { src = srcGroup };

                var addedCols = new HashSet<int>();
                if (srcGroup.collideCategories != null)
                {
                    foreach (string cat in srcGroup.collideCategories)
                    {
                        if (string.IsNullOrEmpty(cat)) continue;
                        if (byCat.TryGetValue(cat, out var indices))
                        {
                            for (int k = 0; k < indices.Count; k++)
                                if (addedCols.Add(indices[k])) rg.colliderIndices.Add(indices[k]);
                        }
                    }
                }
                // Skirt groups should test LeftLeg & RightLeg if JSON categories were empty;
                // NEVER force-inject "Hip" (Hips_Collider R=0.137m is for long hair, not waist-rooted skirts!).
                if (srcGroup.isSkirtGroup && rg.colliderIndices.Count == 0)
                {
                    foreach (string req in new[] { "LeftLeg", "RightLeg" })
                    {
                        if (byCat.TryGetValue(req, out var indices))
                        {
                            for (int k = 0; k < indices.Count; k++)
                                if (addedCols.Add(indices[k])) rg.colliderIndices.Add(indices[k]);
                        }
                    }
                }

                int chainCount = srcGroup.chains != null ? srcGroup.chains.Count : 0;
                rg.chains = new RuntimeChain[chainCount];
                for (int c = 0; c < chainCount; c++)
                {
                    var srcChain = srcGroup.chains[c];
                    int nCount = srcChain.nodes != null ? srcChain.nodes.Count : 0;
                    var rc = new RuntimeChain
                    {
                        src = srcChain,
                        particles = new RuntimeParticle[nCount],
                        baseWorldRots = new Quaternion[nCount]
                    };
                    float denom = Mathf.Max(1, nCount - 1);
                    for (int i = 0; i < nCount; i++)
                    {
                        rc.particles[i] = new RuntimeParticle
                        {
                            depthRatio = i / denom
                        };
                    }
                    rg.chains[c] = rc;
                }

                runtimeGroups[g] = rg;
            }

            lastRootPos = transform.position;
            timeAccumulator = 0f;
            initialized = true;
            ResetParticlesToRest();
        }

        /// <summary>
        /// Resets all cloth bones to their bind/rest local rotations relative to the current animated skeleton.
        /// Useful for Before/After comparisons or before running a clean static-pose warmup.
        /// </summary>
        public void RestoreBindPoseClothBones()
        {
            if (clothGroups == null) return;
            for (int g = 0; g < clothGroups.Count; g++)
            {
                var grp = clothGroups[g];
                if (grp == null || grp.chains == null) continue;
                if (suppressSkirtGroups && grp.isSkirtGroup) continue;
                for (int c = 0; c < grp.chains.Count; c++)
                {
                    var ch = grp.chains[c];
                    if (ch == null || ch.nodes == null) continue;
                    for (int i = 0; i < ch.nodes.Count; i++)
                    {
                        var node = ch.nodes[i];
                        if (!node.bone) continue;
                        node.bone.localRotation = node.restLocalRotation;
                    }
                }
            }
            if (!Application.isPlaying) FlushEditModeSkinnedMeshes();
        }

        /// <summary>
        /// Deterministically settles cloth, hair, ribbons, and skirt collision against the current pose.
        /// Designed for offline photo-mode / batch 4K capture as well as scene cuts.
        /// </summary>
        public void ResetToRestAndWarmup(int steps = 50, float dt = FixedSimDt)
        {
            if (!enableSimulation || masterBlend <= 1e-4f) return;
            RestoreBindPoseClothBones();
            if (!initialized || runtimeGroups == null || runtimeGroups.Length != clothGroups.Count)
                RebuildRuntimeState();
            if (!initialized) return;

            UpdateWorldCapsules();
            ResetParticlesToRest();

            for (int s = 0; s < steps; s++)
                StepSimulation(dt, isWarmup: true);

            ApplyParticlesToTransforms();
            if (!Application.isPlaying) FlushEditModeSkinnedMeshes();
        }

        /// <summary>
        /// Deterministic single-frame 60Hz cloth step for offline EditMode/batchmode drama capture.
        /// Respects SetSkirtGroupsMuted(true) so hair/ribbons simulate while admot_dress_sitwait* owns skirt bones.
        /// </summary>
        public void StepOfflineFrame(float dt = FixedSimDt)
        {
            if (!enableSimulation || masterBlend <= 1e-4f) return;
            if (clothGroups == null || clothGroups.Count == 0) return;
            if (!initialized || runtimeGroups == null || runtimeGroups.Length != clothGroups.Count)
                RebuildRuntimeState();
            if (!initialized) return;

            UpdateWorldCapsules();
            StepSimulation(Mathf.Clamp(dt, 1e-4f, 0.05f), isWarmup: false);
            ApplyParticlesToTransforms();
        }

        void FlushEditModeSkinnedMeshes()
        {
            foreach (var smr in GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                if (!smr || !smr.gameObject.activeInHierarchy) continue;
                smr.forceMatrixRecalculationPerRender = true;
                smr.enabled = false;
                smr.enabled = true;
            }
        }

        void LateUpdate()
        {
            if (!Application.isPlaying || !enableSimulation || masterBlend <= 1e-4f) return;
            if (clothGroups == null || clothGroups.Count == 0) return;

            if (!initialized || runtimeGroups == null || runtimeGroups.Length != clothGroups.Count)
                RebuildRuntimeState();
            if (!initialized) return;

            float dt = Time.deltaTime;
            if (dt <= 1e-6f) return;

            // Detect camera cut / character teleport
            if ((transform.position - lastRootPos).sqrMagnitude > teleportDistance * teleportDistance)
            {
                ResetToRestAndWarmup(20, FixedSimDt);
                lastRootPos = transform.position;
                return;
            }
            lastRootPos = transform.position;

            UpdateWorldCapsules();

            timeAccumulator += Mathf.Min(dt, 0.05f);
            int substeps = 0;
            while (timeAccumulator >= FixedSimDt && substeps < 3)
            {
                StepSimulation(FixedSimDt, isWarmup: false);
                timeAccumulator -= FixedSimDt;
                substeps++;
            }
            if (substeps == 0)
            {
                StepSimulation(Mathf.Min(dt, FixedSimDt), isWarmup: false);
                timeAccumulator = 0f;
            }

            ApplyParticlesToTransforms();
        }

        void UpdateWorldCapsules()
        {
            if (colliders == null || runtimeCapsules == null) return;
            for (int i = 0; i < colliders.Count; i++)
            {
                var c = colliders[i];
                if (c == null || !c.bone)
                {
                    runtimeCapsules[i].r0 = 0f;
                    runtimeCapsules[i].r1 = 0f;
                    continue;
                }

                // Reconstruct collider world transform from parent bone + local offset/rotation
                Matrix4x4 boneM = c.bone.localToWorldMatrix;
                Vector3 colWorldPos = boneM.MultiplyPoint3x4(c.localPosition);
                Quaternion colWorldRot = c.bone.rotation * c.localRotation;

                // Uniform scale approximation from bone lossyScale
                Vector3 ls = c.bone.lossyScale;
                float scale = (Mathf.Abs(ls.x) + Mathf.Abs(ls.y) + Mathf.Abs(ls.z)) / 3f;

                float r0 = c.startRadius * scale;
                float r1 = (c.radiusSeparation ? c.endRadius : c.startRadius) * scale;
                float totalLen = c.length * scale;
                float segLen = Mathf.Max(0f, totalLen - r0 - r1);

                Vector3 localAxis = c.direction == 1 ? Vector3.up : (c.direction == 2 ? Vector3.forward : Vector3.right);
                if (c.reverseDirection) localAxis = -localAxis;
                Vector3 worldAxis = colWorldRot * localAxis;
                Vector3 worldCenter = colWorldPos + colWorldRot * (c.center * scale);

                Vector3 p0, p1;
                if (c.alignedOnCenter)
                {
                    p0 = worldCenter - worldAxis * (segLen * 0.5f);
                    p1 = worldCenter + worldAxis * (segLen * 0.5f);
                }
                else
                {
                    // Empirically verified across all PRISM dress & head colliders:
                    // alignedOnCenter=false starts at center (R0) and extends along -worldAxis by segLen to R1.
                    p0 = worldCenter;
                    p1 = worldCenter - worldAxis * segLen;
                }

                bool isLegOrHip =
                    string.Equals(c.category, "LeftLeg", StringComparison.OrdinalIgnoreCase) ||
                    string.Equals(c.category, "RightLeg", StringComparison.OrdinalIgnoreCase) ||
                    string.Equals(c.category, "Hip", StringComparison.OrdinalIgnoreCase);

                runtimeCapsules[i] = new RuntimeCapsule
                {
                    p0 = p0,
                    p1 = p1,
                    r0 = r0,
                    r1 = r1,
                    category = c.category,
                    isLegOrHip = isLegOrHip
                };
            }
        }

        void ComputeRestWorldTargets(RuntimeGroup rg)
        {
            var grp = rg.src;
            float charScale = Mathf.Max(0.01f, Mathf.Abs(transform.lossyScale.x));

            // Precompute SkirtConstraint leg swing deltas if applicable
            bool useSkirtLift = grp.isSkirtGroup && grp.hipBone && grp.leftUpLeg && grp.rightUpLeg;
            Vector3 hipPos = useSkirtLift ? grp.hipBone.position : Vector3.zero;
            Quaternion hipRot = useSkirtLift ? grp.hipBone.rotation : Quaternion.identity;
            Vector3 hipDownWorld = useSkirtLift ? (hipRot * grp.hipAxis).normalized : Vector3.down;

            Vector3 leftLegDir = useSkirtLift ? (grp.leftUpLeg.rotation * grp.leftUpLegAxis).normalized : Vector3.down;
            Vector3 rightLegDir = useSkirtLift ? (grp.rightUpLeg.rotation * grp.rightUpLegAxis).normalized : Vector3.down;
            float leftLegAng = useSkirtLift ? Vector3.Angle(hipDownWorld, leftLegDir) : 0f;
            float rightLegAng = useSkirtLift ? Vector3.Angle(hipDownWorld, rightLegDir) : 0f;
            Quaternion leftLegDelta = useSkirtLift ? Quaternion.FromToRotation(hipDownWorld, leftLegDir) : Quaternion.identity;
            Quaternion rightLegDelta = useSkirtLift ? Quaternion.FromToRotation(hipDownWorld, rightLegDir) : Quaternion.identity;

            // Outward swing direction in world space (horizontal projection of raised leg)
            Vector3 leftLegHoriz = useSkirtLift ? Vector3.ProjectOnPlane(leftLegDir - hipDownWorld, hipDownWorld) : Vector3.zero;
            Vector3 rightLegHoriz = useSkirtLift ? Vector3.ProjectOnPlane(rightLegDir - hipDownWorld, hipDownWorld) : Vector3.zero;
            if (leftLegHoriz.sqrMagnitude > 1e-6f) leftLegHoriz.Normalize();
            if (rightLegHoriz.sqrMagnitude > 1e-6f) rightLegHoriz.Normalize();

            float minAng = grp.hasSkirtConstraint ? Mathf.Max(8f, grp.borderMinAngle * 0.45f) : 12f;
            float maxAng = grp.hasSkirtConstraint ? Mathf.Max(minAng + 10f, grp.borderMaxAngle) : 85f;
            float skirtLiftWeight = grp.hasSkirtConstraint ? grp.skirtConstraintWeight : 0.85f;

            for (int c = 0; c < rg.chains.Length; c++)
            {
                var rc = rg.chains[c];
                var nodes = rc.src.nodes;
                int n = nodes.Count;
                if (n == 0 || !nodes[0].bone || !nodes[0].bone.parent || !nodes[0].bone.gameObject.activeInHierarchy) continue;

                Transform rootParent = nodes[0].bone.parent;
                Vector3 parentLossy = rootParent.lossyScale;
                float parentScale = (Mathf.Abs(parentLossy.x) + Mathf.Abs(parentLossy.y) + Mathf.Abs(parentLossy.z)) / 3f;

                Vector3 curPos = rootParent.TransformPoint(nodes[0].restLocalPosition);
                Quaternion curRot = rootParent.rotation * nodes[0].restLocalRotation;

                // Compute outward radial hint for anti-trap collision
                Vector3 chainOutward = Vector3.zero;
                if (grp.isSkirtGroup && grp.hipBone)
                {
                    chainOutward = hipRot * rc.src.hipRestDir;
                    chainOutward = Vector3.ProjectOnPlane(chainOutward, hipDownWorld);
                    if (chainOutward.sqrMagnitude > 1e-6f) chainOutward.Normalize();
                }

                // Compute smooth SkirtConstraint pre-rotation so raised thighs lift front/side skirt panels cleanly outward
                Quaternion skirtPreRot = Quaternion.identity;
                if (useSkirtLift && skirtLiftWeight > 1e-4f && chainOutward.sqrMagnitude > 1e-4f)
                {
                    float wL = 0f, wR = 0f;
                    if (leftLegAng > minAng && leftLegHoriz.sqrMagnitude > 1e-4f)
                    {
                        float dirAlign = Mathf.Clamp01(Vector3.Dot(chainOutward, leftLegHoriz) * 0.85f + 0.25f);
                        // Also favor panels on the left side of the hip
                        float sideAlign = Mathf.Clamp01(Vector3.Dot(curPos - hipPos, grp.leftUpLeg.position - hipPos) * 8f + 0.65f);
                        float angT = Mathf.Clamp01((leftLegAng - minAng) / Mathf.Max(1f, maxAng - minAng));
                        wL = angT * dirAlign * sideAlign * skirtLiftWeight;
                    }
                    if (rightLegAng > minAng && rightLegHoriz.sqrMagnitude > 1e-4f)
                    {
                        float dirAlign = Mathf.Clamp01(Vector3.Dot(chainOutward, rightLegHoriz) * 0.85f + 0.25f);
                        float sideAlign = Mathf.Clamp01(Vector3.Dot(curPos - hipPos, grp.rightUpLeg.position - hipPos) * 8f + 0.65f);
                        float angT = Mathf.Clamp01((rightLegAng - minAng) / Mathf.Max(1f, maxAng - minAng));
                        wR = angT * dirAlign * sideAlign * skirtLiftWeight;
                    }

                    if (wL >= wR && wL > 1e-4f)
                        skirtPreRot = Quaternion.Slerp(Quaternion.identity, leftLegDelta, Mathf.Clamp01(wL * 0.88f));
                    else if (wR > 1e-4f)
                        skirtPreRot = Quaternion.Slerp(Quaternion.identity, rightLegDelta, Mathf.Clamp01(wR * 0.88f));
                }

                curRot = skirtPreRot * curRot;
                rc.baseWorldRots[0] = curRot;

                var p0 = rc.particles[0];
                p0.restWorldPos = curPos;
                p0.restWorldDir = Vector3.zero;
                p0.worldLen = 0f;
                p0.worldRadius = grp.radius * SafeEval(grp.radiusCurve, 0f) * charScale;
                p0.outwardHint = chainOutward;

                for (int i = 1; i < n; i++)
                {
                    Vector3 worldOffset = curRot * (nodes[i].restLocalPosition * parentScale);
                    float segLen = worldOffset.magnitude;
                    Vector3 nextPos = curPos + worldOffset;
                    Quaternion nextRot = curRot * nodes[i].restLocalRotation;
                    rc.baseWorldRots[i] = nextRot;

                    var pi = rc.particles[i];
                    pi.restWorldPos = nextPos;
                    pi.worldLen = segLen;
                    pi.restWorldDir = segLen > 1e-6f ? (worldOffset / segLen) : (curRot * Vector3.left);
                    pi.worldRadius = grp.radius * SafeEval(grp.radiusCurve, pi.depthRatio) * charScale;
                    pi.outwardHint = chainOutward;

                    curPos = nextPos;
                    curRot = nextRot;
                }
            }
        }

        void ResetParticlesToRest()
        {
            if (runtimeGroups == null) return;
            for (int g = 0; g < runtimeGroups.Length; g++)
            {
                var rg = runtimeGroups[g];
                ComputeRestWorldTargets(rg);
                for (int c = 0; c < rg.chains.Length; c++)
                {
                    var rc = rg.chains[c];
                    for (int i = 0; i < rc.particles.Length; i++)
                    {
                        var p = rc.particles[i];
                        p.pos = p.restWorldPos;
                        p.prevPos = p.restWorldPos;
                    }
                }
            }
        }

        void StepSimulation(float dt, bool isWarmup)
        {
            float dt2 = dt * dt;
            float charScale = Mathf.Max(0.01f, Mathf.Abs(transform.lossyScale.x));

            for (int g = 0; g < runtimeGroups.Length; g++)
            {
                var rg = runtimeGroups[g];
                var grp = rg.src;
                if (grp.blendWeight <= 1e-4f) continue;
                if (suppressSkirtGroups && grp.isSkirtGroup) continue;

                ComputeRestWorldTargets(rg);

                // Effective gravity scaled by official gravityFalloff (gravityFalloff=1.0 means zero static droop,
                // crucial for HAIR_Front bangs so they never sink into forehead skin when tilting head up!)
                Vector3 gravVec = grp.gravityDirection.sqrMagnitude > 1e-5f
                    ? grp.gravityDirection.normalized * (grp.gravity * charScale)
                    : Vector3.zero;
                float gravScale = Mathf.Clamp01(1f - grp.gravityFalloff);
                if (grp.isSpringOnly) gravScale = 0f;
                Vector3 effGrav = gravVec * gravScale;

                // 1. Predict particle positions (Verlet integration + gravity + spring/angle restoration)
                for (int c = 0; c < rg.chains.Length; c++)
                {
                    var rc = rg.chains[c];
                    int n = rc.particles.Length;
                    if (n < 2) continue;

                    // Pin root particle 0
                    rc.particles[0].pos = rc.particles[0].restWorldPos;
                    rc.particles[0].prevPos = rc.particles[0].restWorldPos;

                    for (int i = 1; i < n; i++)
                    {
                        var p = rc.particles[i];
                        float damp = Mathf.Clamp01(grp.damping * SafeEval(grp.dampingCurve, p.depthRatio));
                        // During static warmup, use slightly higher damping for clean non-oscillating convergence
                        if (isWarmup) damp = Mathf.Max(damp, 0.24f);
                        float velKeep = Mathf.Clamp01(1f - damp);
                        // Blend inertia for animated motion
                        if (!isWarmup) velKeep *= Mathf.Clamp(grp.localInertia, 0.25f, 1.0f);

                        Vector3 vel = (p.pos - p.prevPos) * velKeep;
                        // Clamp extreme per-step velocity to keep solver unconditionally stable
                        float maxStep = 0.08f * charScale;
                        if (vel.sqrMagnitude > maxStep * maxStep) vel = vel.normalized * maxStep;

                        p.prevPos = p.pos;
                        p.pos += vel + effGrav * dt2;

                        // Spring / Angle restoration toward rest silhouette
                        if (grp.isSpringOnly)
                        {
                            float sp = Mathf.Clamp(grp.springPower * 1.8f, 0.08f, 0.65f);
                            p.pos = Vector3.Lerp(p.pos, p.restWorldPos, sp);
                            float lim = Mathf.Max(0.004f, grp.springLimitDistance) * charScale;
                            Vector3 dRest = p.pos - p.restWorldPos;
                            if (dRest.sqrMagnitude > lim * lim)
                                p.pos = p.restWorldPos + dRest.normalized * lim;
                        }
                        else if (grp.useAngleRestoration)
                        {
                            float stiff = Mathf.Clamp01(grp.angleRestorationStiffness * SafeEval(grp.angleRestorationCurve, p.depthRatio));
                            // Convert MagicaCloth2 stiffness (typically 0.1~0.4) to stable per-substep PBD blend
                            float pull = Mathf.Clamp(stiff * 0.42f, 0.015f, 0.55f);
                            var parentP = rc.particles[i - 1];
                            Vector3 targetPos = parentP.pos + p.restWorldDir * p.worldLen;
                            p.pos = Vector3.Lerp(p.pos, targetPos, pull);
                        }
                    }
                }

                // 2. PBD Constraint Iterations (distance + horizontal skirt mesh + angle limit + capsule/floor collision)
                int iterations = grp.isSkirtGroup ? 4 : 3;
                for (int iter = 0; iter < iterations; iter++)
                {
                    // 2a. Horizontal structural constraints between neighboring skirt chains (keeps skirt ring cohesive)
                    if (grp.horizontalLinks != null && grp.horizontalLinks.Count > 0)
                    {
                        float hStiff = grp.isSkirtGroup ? 0.35f : 0.22f;
                        for (int l = 0; l < grp.horizontalLinks.Count; l++)
                        {
                            var link = grp.horizontalLinks[l];
                            if (link.chainA >= rg.chains.Length || link.chainB >= rg.chains.Length) continue;
                            var chA = rg.chains[link.chainA];
                            var chB = rg.chains[link.chainB];
                            if (link.nodeA >= chA.particles.Length || link.nodeB >= chB.particles.Length) continue;

                            var pA = chA.particles[link.nodeA];
                            var pB = chB.particles[link.nodeB];
                            Vector3 delta = pB.pos - pA.pos;
                            float dist = delta.magnitude;
                            float restD = link.restDistance * charScale;
                            if (dist < 1e-6f || restD < 1e-6f) continue;

                            // Allow slight natural pleat compression/expansion (0.90..1.16) before strongly pulling neighbors
                            float minD = restD * 0.90f;
                            float maxD = restD * 1.16f;
                            float targetD = dist < minD ? minD : (dist > maxD ? maxD : dist);
                            if (Mathf.Abs(dist - targetD) > 1e-5f)
                            {
                                Vector3 corr = (delta / dist) * ((dist - targetD) * 0.5f * hStiff);
                                pA.pos += corr;
                                pB.pos -= corr;
                            }
                        }
                    }

                    // 2b. Vertical bone length + angle limit + capsule & floor collision
                    for (int c = 0; c < rg.chains.Length; c++)
                    {
                        var rc = rg.chains[c];
                        int n = rc.particles.Length;
                        if (n < 2) continue;

                        rc.particles[0].pos = rc.particles[0].restWorldPos;

                        for (int i = 1; i < n; i++)
                        {
                            var parentP = rc.particles[i - 1];
                            var p = rc.particles[i];
                            float segLen = p.worldLen;
                            if (segLen <= 1e-6f) continue;

                            // Enforce exact bone length
                            Vector3 dir = p.pos - parentP.pos;
                            float d = dir.magnitude;
                            dir = d > 1e-6f ? (dir / d) : p.restWorldDir;
                            p.pos = parentP.pos + dir * segLen;

                            // Soft angle limit BEFORE collision (so hard thigh collision can still open skirt if needed)
                            if (grp.useAngleLimit && iter == 0)
                            {
                                float maxDeg = grp.angleLimit * SafeEval(grp.angleLimitCurve, p.depthRatio);
                                // Allow skirt panels extra outward headroom when lifting leg
                                if (grp.isSkirtGroup) maxDeg = Mathf.Max(maxDeg, 72f);
                                float curDeg = Vector3.Angle(p.restWorldDir, dir);
                                if (curDeg > maxDeg && maxDeg < 179f)
                                {
                                    Vector3 clampedDir = Vector3.Slerp(p.restWorldDir, dir, maxDeg / curDeg).normalized;
                                    p.pos = parentP.pos + clampedDir * segLen;
                                }
                            }

                            // Capsule collider resolution (endpoint + mid-segment check to eliminate thigh poke-through)
                            if (rg.colliderIndices.Count > 0)
                            {
                                ResolveCapsulesForSegment(rg, parentP, p, grp.isSkirtGroup, grp.friction);
                                // Re-enforce bone length after collision push
                                Vector3 dir2 = p.pos - parentP.pos;
                                float d2 = dir2.magnitude;
                                if (d2 > 1e-6f) p.pos = parentP.pos + (dir2 / d2) * segLen;
                            }

                            // Floor collision
                            if (grp.collideFloor)
                            {
                                float minY = floorY + p.worldRadius;
                                if (p.pos.y < minY)
                                {
                                    p.pos.y = minY;
                                    Vector3 dirF = p.pos - parentP.pos;
                                    float dF = dirF.magnitude;
                                    if (dF > 1e-6f) p.pos = parentP.pos + (dirF / dF) * segLen;
                                }
                            }
                        }
                    }
                }
            }
        }

        void ResolveCapsulesForSegment(RuntimeGroup rg, RuntimeParticle parentP, RuntimeParticle p, bool isSkirt, float friction)
        {
            float pRad = p.worldRadius;
            // Small fabric-thickness safety margin (5mm for Magica skirts, 3mm for SwaySkirt, 1.5mm for hair/ribbons)
            float extraMargin = isSkirt
                ? (rg.src.sourceType == ClothSourceType.PrismSwayString ? 0.003f : 0.0055f)
                : 0.0015f;

            for (int k = 0; k < rg.colliderIndices.Count; k++)
            {
                var cap = runtimeCapsules[rg.colliderIndices[k]];
                if (cap.r0 <= 1e-5f && cap.r1 <= 1e-5f) continue;

                // 1. Test particle endpoint P
                PushPointOutOfCapsule(ref p.pos, pRad + extraMargin, cap, isSkirt && cap.isLegOrHip, p.outwardHint, out bool hit1);
                if (hit1 && friction > 0f)
                    p.prevPos = Vector3.Lerp(p.prevPos, p.pos, Mathf.Clamp01(friction * 0.5f));

                // 2. Test segment midpoint (catches thigh/knee penetrating between two skirt/hair joints)
                if (isSkirt && cap.isLegOrHip)
                {
                    Vector3 mid = (parentP.pos + p.pos) * 0.5f;
                    Vector3 pushedMid = mid;
                    PushPointOutOfCapsule(ref pushedMid, pRad + extraMargin * 0.8f, cap, true, p.outwardHint, out bool hitMid);
                    if (hitMid)
                    {
                        // Lever-arm push on child particle so segment clears the capsule cleanly
                        p.pos += (pushedMid - mid) * 1.45f;
                    }
                }
            }
        }

        static void PushPointOutOfCapsule(
            ref Vector3 pt,
            float particleRadius,
            in RuntimeCapsule cap,
            bool useOutwardBias,
            Vector3 outwardHint,
            out bool collided)
        {
            Vector3 ab = cap.p1 - cap.p0;
            float abLenSq = ab.sqrMagnitude;
            float t = abLenSq > 1e-8f ? Mathf.Clamp01(Vector3.Dot(pt - cap.p0, ab) / abLenSq) : 0f;
            Vector3 closest = cap.p0 + ab * t;
            float capR = Mathf.Lerp(cap.r0, cap.r1, t);
            float minDist = capR + particleRadius;

            Vector3 diff = pt - closest;
            float distSq = diff.sqrMagnitude;
            if (distSq >= minDist * minDist)
            {
                collided = false;
                return;
            }

            collided = true;
            Vector3 normal;
            float dist = Mathf.Sqrt(distSq);
            if (dist > 1e-5f)
            {
                normal = diff / dist;
            }
            else
            {
                normal = outwardHint.sqrMagnitude > 1e-4f ? outwardHint.normalized : Vector3.forward;
            }

            // Anti-trap guard for skirts: if a skirt panel starts deep inside or on the back side of a raised thigh,
            // steer the push normal outward so the skirt drapes OVER the thigh instead of snapping inside between legs.
            if (useOutwardBias && outwardHint.sqrMagnitude > 1e-4f)
            {
                Vector3 hintPerp = abLenSq > 1e-8f
                    ? Vector3.ProjectOnPlane(outwardHint, ab / Mathf.Sqrt(abLenSq))
                    : outwardHint;
                if (hintPerp.sqrMagnitude > 1e-4f)
                {
                    hintPerp.Normalize();
                    float align = Vector3.Dot(normal, hintPerp);
                    if (align < 0.15f)
                    {
                        float blend = Mathf.Clamp01((0.15f - align) * 0.9f);
                        normal = Vector3.Slerp(normal, hintPerp, blend).normalized;
                    }
                }
            }

            pt = closest + normal * minDist;
        }

        void ApplyParticlesToTransforms()
        {
            if (runtimeGroups == null) return;
            for (int g = 0; g < runtimeGroups.Length; g++)
            {
                var rg = runtimeGroups[g];
                if (suppressSkirtGroups && rg.src.isSkirtGroup) continue;
                float w = Mathf.Clamp01(rg.src.blendWeight * masterBlend);
                if (w <= 1e-4f) continue;

                for (int c = 0; c < rg.chains.Length; c++)
                {
                    var rc = rg.chains[c];
                    var nodes = rc.src.nodes;
                    int n = nodes.Count;
                    if (n < 2 || !nodes[0].bone || !nodes[0].bone.gameObject.activeInHierarchy) continue;

                    for (int i = 0; i < n - 1; i++)
                    {
                        Transform bone = nodes[i].bone;
                        Transform childBone = nodes[i + 1].bone;
                        if (!bone || !childBone) continue;

                        // Start from rest world rotation of this bone (respecting already-rotated parent!)
                        Quaternion parentWorldRot = bone.parent ? bone.parent.rotation : Quaternion.identity;
                        Quaternion restRot = parentWorldRot * nodes[i].restLocalRotation;

                        // Direction to child in rest pose vs solved particle direction
                        Vector3 restDir = (restRot * nodes[i + 1].restLocalPosition).normalized;
                        Vector3 solvedDir = (rc.particles[i + 1].pos - rc.particles[i].pos);
                        if (solvedDir.sqrMagnitude < 1e-8f || restDir.sqrMagnitude < 1e-8f) continue;
                        solvedDir.Normalize();

                        Quaternion swing = Quaternion.FromToRotation(restDir, solvedDir);
                        Quaternion targetRot = swing * restRot;
                        bone.rotation = w >= 0.999f ? targetRot : Quaternion.Slerp(restRot, targetRot, w);
                    }
                }
            }
        }

        static float SafeEval(AnimationCurve curve, float t)
        {
            if (curve == null || curve.length == 0) return 1f;
            return Mathf.Clamp(curve.Evaluate(t), 0f, 4f);
        }
    }
}
