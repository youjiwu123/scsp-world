using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Playables;

namespace Prism283
{
    /// <summary>
    /// 4-Slot Mix-and-Match AI Photo Studio Rig (Stage 1 Core).
    /// Shares the exact same PRISM physiological invariants & Dialogue B cloth driver as Cutscene/Interactive:
    ///   Slot 1: Full/lower-body official mocap base clip (PlayableGraph Layer 0, ApplyFootIK=true)
    ///           + Seated root recline around Hips pivot (±12 deg) + analytical 2-bone Foot IK footrest alignment.
    ///   Slot 2: Upper-body official AvatarMask gesture overlay (PlayableGraph Layer 1, upperbody/bothhands.mask).
    ///   Slot 3: 5-channel decoupled PrismExpressionAndMouthDriver (Eyebrow / EyeL / EyeR / EmotionMouth / Vowels).
    ///   Slot 4: Live _IrisUV gaze (camera/partner, EYE_L/R bone rotation FORBIDDEN) + Neck(35%)/Head(65%) turn
    ///           + ±8 deg head tilt roll + optional gentle breathing or exact frame freeze + 0.5s Dialogue B cloth settle.
    /// </summary>
    public sealed class PrismPhotoStudioRig : IDisposable
    {
        public sealed class FourSlotPoseRequest
        {
            // Slot 1: Base Body
            public AnimationClip BaseClip;
            public float BaseNormalizedTime = 0.5f;
            public Vector3 WorldPos;
            public float WorldYawDeg;
            public float SeatedReclinePitchDeg; // clamped to [-12, +12], negative leans backrest backward
            public bool RecenterHipsXZ;         // cancel clip root/hips XZ excursion (useful for ucs/dance thumbnails)
            public bool AlignFeetToFootrest;
            public float FootrestWorldY;
            public float FootrestForwardBiasM = 0.08f; // diagonal front footrest offset when FootrestForwardFromHipsM < 0
            public float FootrestForwardFromHipsM = -1f; // >= 0: place ankle targets explicitly this far ahead of Hips along Root.forward

            // Slot 1C: Official Admot Skirt-Fold Track (admot_dress_sitwait*, bound relative to Hips)
            public AnimationClip DressSitOverlayClip;
            public float DressSitOverlayNormalizedTime = 0.5f;

            // Narrow-phase Leg / Shin to Solid Furniture Collision Check (world-space AABBs)
            public List<Bounds> FurnitureCollisionBoxes;
            public float LegCollisionRadiusM = 0.038f;
            public bool CheckHandCushionClearance;
            public float SeatCushionTopY;
            public float HandCushionMinClearanceM = 0.015f;

            // Slot 2: Upper-Body AvatarMask Overlay
            public AnimationClip UpperBodyClip;
            public AvatarMask UpperBodyMask;
            public float UpperNormalizedTime = 0.5f;
            public float UpperWeight = 1.0f;

            // Slot 3: 5-Channel Independent Facial Expression
            public Dictionary<string, float> EyebrowWeights;
            public float EyeLClose, EyeLSmile;
            public float EyeRClose, EyeRSmile;
            public Dictionary<string, float> EmotionMouthWeights;
            public float VowelA, VowelI, VowelU, VowelE, VowelO;
            public bool ClosedMouth = true;

            // Slot 4: Gaze, Neck Tilt, Breathing & Cloth Settle
            public bool EnableLookAt = true;
            public Vector3 LookTargetWorld;
            public float HeadTiltRollDeg; // clamped to [-8, +8]
            public float ExtraNeckYawDeg; // optional manual bias within ±26 deg total
            public float ExtraNeckPitchDeg;
            public bool EnableGentleBreathing;
            public float BreathingTimeSec;
            public int ClothSettleSteps = 30; // 30 steps @ 60Hz = 0.50s natural drape
        }

        public sealed class PoseAuditResult
        {
            public bool ClothDriverDetected;
            public int ClothGroupsCount;
            public int ClothSettleStepsApplied;
            public float PelvisHeightRelRootM;
            public float MaxArmReachXZ_M;
            public float LeftHandDistToHipsXZ_M;
            public float RightHandDistToHipsXZ_M;
            public float EyeBoneDriftDeg;
            public float AppliedNeckYawDeg;
            public float AppliedNeckPitchDeg;
            public float AppliedHeadRollDeg;
            public float AppliedEyeYawDeg;
            public float AppliedEyePitchDeg;
            public float LeftFootToTargetErrM;
            public float RightFootToTargetErrM;
            public float LowestFootY;
            public float MaxSecondaryBoneStretchPct;
            public bool DressSitOverlayApplied;
            public int DressSitChangedBones;
            public float MinSeatedLegClearanceM;
            public string LegCollisionDetails;
            public float MinSeatedHandClearanceM;
            public bool AllHardGatesPass;
        }

        public readonly GameObject Root;
        public readonly Transform DressRoot;
        public readonly Animator Animator;
        public readonly PrismExpressionAndMouthDriver FaceDriver;
        public readonly PrismClothAndColliderDriver ClothDriver;

        public readonly Transform Hips, Spine, Chest, Neck, Head;
        public readonly Transform LeftUpLeg, LeftLeg, LeftFoot, RightUpLeg, RightLeg, RightFoot;
        public readonly Transform LeftHand, RightHand;
        public readonly Transform EyeBoneL, EyeBoneR;

        readonly Quaternion restEyeRotL, restEyeRotR;
        readonly SkinnedMeshRenderer eyeSmrL, eyeSmrR;
        readonly Material origEyeMatL, origEyeMatR, instEyeMatL, instEyeMatR;
        readonly Vector4 baseIrisUvL, baseIrisUvR;
        readonly ParentConstraint[] constraints;
        readonly SkinnedMeshRenderer[] allSmrs;
        readonly List<(Transform bone, Transform parent, float restLen)> secondaryLinks = new();

        PlayableGraph graph;
        AnimationLayerMixerPlayable layerMixer;
        AnimationClipPlayable basePlayable;
        AnimationClipPlayable upperPlayable;
        bool hasBasePlayable, hasUpperPlayable;
        bool disposed;

        const float YawDegToDu = 0.00625f;
        const float PitchDegToDv = 0.00643f;
        const float MaxEyeYawDeg = 12.0f;
        const float MaxEyePitchDeg = 7.0f;
        const float MaxAbsDu = 0.075f;
        const float MaxAbsDv = 0.045f;

        public PrismPhotoStudioRig(GameObject characterRoot, Avatar humanoidAvatar)
        {
            Root = characterRoot ? characterRoot : throw new ArgumentNullException(nameof(characterRoot));
            FaceDriver = Root.GetComponentInChildren<PrismExpressionAndMouthDriver>(true)
                ?? throw new InvalidOperationException("Missing PrismExpressionAndMouthDriver on " + Root.name);
            FaceDriver.RefreshParts();
            ClothDriver = Root.GetComponentInChildren<PrismClothAndColliderDriver>(true);

            DressRoot = Root.transform.GetChild(0);
            Animator = DressRoot.GetComponent<Animator>()
                ?? throw new InvalidOperationException("Missing Animator on dress root of " + Root.name);
            Animator.avatar = humanoidAvatar;
            Animator.applyRootMotion = false;
            Animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;

            var allT = Root.GetComponentsInChildren<Transform>(true);
            Transform FindBone(string name) =>
                allT.FirstOrDefault(t => t.name.Equals(name, StringComparison.OrdinalIgnoreCase) && t.gameObject.activeInHierarchy)
                ?? allT.FirstOrDefault(t => t.name.Equals(name, StringComparison.OrdinalIgnoreCase));

            Hips = FindBone("Hips") ?? throw new InvalidOperationException("Missing Hips");
            Spine = FindBone("Spine");
            Chest = FindBone("Chest") ?? FindBone("Spine1");
            Neck = FindBone("Neck") ?? throw new InvalidOperationException("Missing Neck");
            Head = FindBone("Head") ?? throw new InvalidOperationException("Missing Head");
            LeftUpLeg = FindBone("LeftUpLeg");
            LeftLeg = FindBone("LeftLeg");
            LeftFoot = FindBone("LeftFoot");
            RightUpLeg = FindBone("RightUpLeg");
            RightLeg = FindBone("RightLeg");
            RightFoot = FindBone("RightFoot");
            LeftHand = FindBone("LeftHand");
            RightHand = FindBone("RightHand");
            EyeBoneL = FindBone("EYE_L");
            EyeBoneR = FindBone("EYE_R");
            if (EyeBoneL) restEyeRotL = EyeBoneL.localRotation;
            if (EyeBoneR) restEyeRotR = EyeBoneR.localRotation;

            allSmrs = Root.GetComponentsInChildren<SkinnedMeshRenderer>(true);
            eyeSmrL = allSmrs.FirstOrDefault(s => s.name.Equals("eyesclera_L", StringComparison.OrdinalIgnoreCase));
            eyeSmrR = allSmrs.FirstOrDefault(s => s.name.Equals("eyesclera_R", StringComparison.OrdinalIgnoreCase));
            if (eyeSmrL && eyeSmrL.sharedMaterial)
            {
                origEyeMatL = eyeSmrL.sharedMaterial;
                instEyeMatL = new Material(origEyeMatL) { name = origEyeMatL.name + "_StudioIrisUV" };
                baseIrisUvL = origEyeMatL.HasProperty("_IrisUV") ? origEyeMatL.GetVector("_IrisUV") : Vector4.zero;
                eyeSmrL.sharedMaterial = instEyeMatL;
            }
            if (eyeSmrR && eyeSmrR.sharedMaterial)
            {
                origEyeMatR = eyeSmrR.sharedMaterial;
                instEyeMatR = new Material(origEyeMatR) { name = origEyeMatR.name + "_StudioIrisUV" };
                baseIrisUvR = origEyeMatR.HasProperty("_IrisUV") ? origEyeMatR.GetVector("_IrisUV") : Vector4.zero;
                eyeSmrR.sharedMaterial = instEyeMatR;
            }

            constraints = Root.GetComponentsInChildren<ParentConstraint>(true);
            foreach (var t in allT)
            {
                if (!t.gameObject.activeInHierarchy || !t.parent) continue;
                string n = t.name;
                if (n.StartsWith("HAIR_", StringComparison.OrdinalIgnoreCase) ||
                    n.StartsWith("Skirt_", StringComparison.OrdinalIgnoreCase) ||
                    n.StartsWith("Necktie_", StringComparison.OrdinalIgnoreCase))
                {
                    float len = Vector3.Distance(t.position, t.parent.position);
                    if (len > 0.002f) secondaryLinks.Add((t, t.parent, len));
                }
            }

            graph = PlayableGraph.Create("PrismPhotoStudio_" + Root.name);
            graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
            var output = AnimationPlayableOutput.Create(graph, "StudioOutput", Animator);
            layerMixer = AnimationLayerMixerPlayable.Create(graph, 2);
            output.SetSourcePlayable(layerMixer);
            graph.Play();
        }

        public Vector3 GetLiveEyeMidpointWorld()
        {
            if (EyeBoneL && EyeBoneR) return (EyeBoneL.position + EyeBoneR.position) * 0.5f;
            if (Head) return Head.position + Head.up * 0.07f;
            return Root.transform.position + Vector3.up * 1.42f;
        }

        public PoseAuditResult ApplyFourSlotPose(FourSlotPoseRequest req)
        {
            if (req == null || !req.BaseClip) throw new ArgumentNullException(nameof(req));

            // Restore bind-pose cloth bones before evaluating new animation pose
            if (ClothDriver) ClothDriver.RestoreBindPoseClothBones();

            Root.transform.SetPositionAndRotation(req.WorldPos, Quaternion.Euler(0f, req.WorldYawDeg, 0f));
            DressRoot.localPosition = Vector3.zero;
            DressRoot.localRotation = Quaternion.identity;

            // --- Slot 1 (Layer 0) & Slot 2 (Layer 1 with AvatarMask) ---
            if (hasBasePlayable)
            {
                graph.Disconnect(layerMixer, 0);
                if (basePlayable.IsValid()) basePlayable.Destroy();
                hasBasePlayable = false;
            }
            if (hasUpperPlayable)
            {
                graph.Disconnect(layerMixer, 1);
                if (upperPlayable.IsValid()) upperPlayable.Destroy();
                hasUpperPlayable = false;
            }

            basePlayable = AnimationClipPlayable.Create(graph, req.BaseClip);
            basePlayable.SetApplyFootIK(true);
            double baseSec = Mathf.Clamp01(req.BaseNormalizedTime) * Math.Max(0.001, req.BaseClip.length);
            basePlayable.SetTime(baseSec);
            graph.Connect(basePlayable, 0, layerMixer, 0);
            layerMixer.SetInputWeight(0, 1.0f);
            layerMixer.SetLayerAdditive(0, false);
            hasBasePlayable = true;

            if (req.UpperBodyClip != null && req.UpperWeight > 1e-3f)
            {
                upperPlayable = AnimationClipPlayable.Create(graph, req.UpperBodyClip);
                upperPlayable.SetApplyFootIK(true);
                double upperSec = Mathf.Clamp01(req.UpperNormalizedTime) * Math.Max(0.001, req.UpperBodyClip.length);
                upperPlayable.SetTime(upperSec);
                graph.Connect(upperPlayable, 0, layerMixer, 1);
                layerMixer.SetInputWeight(1, Mathf.Clamp01(req.UpperWeight));
                layerMixer.SetLayerAdditive(1, false);
                if (req.UpperBodyMask != null)
                    layerMixer.SetLayerMaskFromAvatarMask(1, req.UpperBodyMask);
                hasUpperPlayable = true;
            }
            else
            {
                layerMixer.SetInputWeight(1, 0f);
            }

            graph.Evaluate(0f);

            if (req.RecenterHipsXZ)
            {
                Vector3 hipsDelta = Hips.position - req.WorldPos;
                Root.transform.position = new Vector3(req.WorldPos.x - hipsDelta.x, req.WorldPos.y, req.WorldPos.z - hipsDelta.z);
            }

            // --- Slot 1B: Seated Root Recline (±12 deg around Hips pivot) + Analytical 2-Bone Foot IK ---
            float recline = Mathf.Clamp(req.SeatedReclinePitchDeg, -12f, 12f);
            if (Mathf.Abs(recline) > 1e-3f)
            {
                // Rotate DressRoot around current world Hips position so butt stays pinned to sofa/car cushion!
                Vector3 hipPivotWorld = Hips.position;
                Vector3 rightAxis = Root.transform.right;
                DressRoot.RotateAround(hipPivotWorld, rightAxis, recline);
            }

            float leftFootErr = 0f, rightFootErr = 0f;
            if (req.AlignFeetToFootrest && LeftUpLeg && LeftLeg && LeftFoot && RightUpLeg && RightLeg && RightFoot)
            {
                // Keep natural lateral foot spread, place soles on FootrestWorldY ahead of Hips or Foot along Root.forward
                Vector3 fwd = Root.transform.forward;
                Vector3 right = Root.transform.right;
                Vector3 poleForward = fwd;
                const float soleBoneOffsetY = 0.085f; // ankle bone height above floor/footrest plane
                float targetAnkleY = req.FootrestWorldY + soleBoneOffsetY;

                Vector3 lTarget, rTarget;
                if (req.FootrestForwardFromHipsM >= 0f && Hips)
                {
                    Vector3 hpSeat = Hips.position;
                    float latL = Vector3.Dot(LeftFoot.position - hpSeat, right);
                    float latR = Vector3.Dot(RightFoot.position - hpSeat, right);
                    lTarget = hpSeat + fwd * req.FootrestForwardFromHipsM + right * latL;
                    rTarget = hpSeat + fwd * req.FootrestForwardFromHipsM + right * latR;
                }
                else
                {
                    lTarget = LeftFoot.position + fwd * req.FootrestForwardBiasM;
                    rTarget = RightFoot.position + fwd * req.FootrestForwardBiasM;
                }
                lTarget.y = targetAnkleY;
                SolveTwoBoneLegIK(LeftUpLeg, LeftLeg, LeftFoot, lTarget, poleForward);
                leftFootErr = Vector3.Distance(LeftFoot.position, lTarget);

                rTarget.y = targetAnkleY;
                SolveTwoBoneLegIK(RightUpLeg, RightLeg, RightFoot, rTarget, poleForward);
                rightFootErr = Vector3.Distance(RightFoot.position, rTarget);
            }

            // Optional subtle breathing micro-motion on Chest (when not frozen)
            if (req.EnableGentleBreathing && Chest)
            {
                float breathPitch = Mathf.Sin(req.BreathingTimeSec * 1.8f) * 0.9f;
                Chest.rotation = Quaternion.AngleAxis(breathPitch, Root.transform.right) * Chest.rotation;
            }

            // --- Slot 4: Live Gaze (_IrisUV only, zero EYE_L/R bone rotation) + Neck/Head Turn + ±8 deg Head Tilt ---
            float appliedNeckYaw = Mathf.Clamp(req.ExtraNeckYawDeg, -26f, 26f);
            float appliedNeckPitch = Mathf.Clamp(req.ExtraNeckPitchDeg, -9f, 9f);
            float appliedHeadRoll = Mathf.Clamp(req.HeadTiltRollDeg, -8f, 8f);
            float appliedEyeYaw = 0f, appliedEyePitch = 0f;

            if (req.EnableLookAt)
            {
                Vector3 eyePos = GetLiveEyeMidpointWorld();
                Vector3 toTgt = req.LookTargetWorld - eyePos;
                Vector3 localDir = Root.transform.InverseTransformDirection(toTgt);
                float distXZ = Mathf.Max(1e-4f, Mathf.Sqrt(localDir.x * localDir.x + localDir.z * localDir.z));
                float rawYaw = Mathf.Atan2(localDir.x, localDir.z) * Mathf.Rad2Deg;
                float rawPitch = -Mathf.Atan2(localDir.y, distXZ) * Mathf.Rad2Deg;

                appliedNeckYaw = Mathf.Clamp(rawYaw * 0.78f + req.ExtraNeckYawDeg, -26f, 26f);
                appliedNeckPitch = Mathf.Clamp(rawPitch * 0.75f + req.ExtraNeckPitchDeg, -9f, 9f);
                appliedEyeYaw = Mathf.Clamp(rawYaw - appliedNeckYaw, -MaxEyeYawDeg, MaxEyeYawDeg);
                appliedEyePitch = Mathf.Clamp(rawPitch - appliedNeckPitch, -MaxEyePitchDeg, MaxEyePitchDeg);
            }

            Vector3 rUp = Root.transform.up;
            Vector3 rRight = Root.transform.right;
            Vector3 rFwd = Root.transform.forward;

            if (Mathf.Abs(appliedNeckYaw) > 1e-3f || Mathf.Abs(appliedNeckPitch) > 1e-3f || Mathf.Abs(appliedHeadRoll) > 1e-3f)
            {
                Quaternion qNeck = Quaternion.AngleAxis(appliedNeckYaw * 0.35f, rUp)
                    * Quaternion.AngleAxis(appliedNeckPitch * 0.35f, rRight)
                    * Quaternion.AngleAxis(appliedHeadRoll * 0.30f, rFwd);
                Neck.rotation = qNeck * Neck.rotation;

                Quaternion qHead = Quaternion.AngleAxis(appliedNeckYaw * 0.65f, rUp)
                    * Quaternion.AngleAxis(appliedNeckPitch * 0.65f, rRight)
                    * Quaternion.AngleAxis(appliedHeadRoll * 0.70f, rFwd);
                Head.rotation = qHead * Head.rotation;
            }

            // Strictly enforce EYE_L/R bone rotation forbidden invariant!
            if (EyeBoneL) EyeBoneL.localRotation = restEyeRotL;
            if (EyeBoneR) EyeBoneR.localRotation = restEyeRotR;

            FaceDriver.ApplyTwistBones();
            SyncParentConstraints();

            // Write cloned _IrisUV (zero bone rotation!)
            float du = Mathf.Clamp(YawDegToDu * appliedEyeYaw, -MaxAbsDu, MaxAbsDu);
            float dv = Mathf.Clamp(PitchDegToDv * appliedEyePitch, -MaxAbsDv, MaxAbsDv);
            Vector4 uvL = new Vector4(baseIrisUvL.x + du, baseIrisUvL.y + dv, baseIrisUvL.z + du, baseIrisUvL.w + dv);
            Vector4 uvR = new Vector4(baseIrisUvR.x + du, baseIrisUvR.y + dv, baseIrisUvR.z + du, baseIrisUvR.w + dv);
            if (instEyeMatL && instEyeMatL.HasProperty("_IrisUV")) instEyeMatL.SetVector("_IrisUV", uvL);
            if (instEyeMatR && instEyeMatR.HasProperty("_IrisUV")) instEyeMatR.SetVector("_IrisUV", uvR);

            // --- Slot 3: 5-Channel Independent Facial Expression ---
            FaceDriver.ConfigureAutoBlink(false, 0);
            FaceDriver.SetEyebrowChannel(req.EyebrowWeights);
            FaceDriver.SetEyeChannel(isLeft: true, req.EyeLClose, req.EyeLSmile);
            FaceDriver.SetEyeChannel(isLeft: false, req.EyeRClose, req.EyeRSmile);
            FaceDriver.SetEmotionMouthChannel(req.EmotionMouthWeights, req.ClosedMouth, serious: 0f);
            // Snap 5-channel targets immediately for deterministic still-photo capture (disable 0.18s smooth ramp)
            FaceDriver.EnableSmoothExpressionChannels(false);
            FaceDriver.SetWink(0f, 0f);
            FaceDriver.SetVowels(req.VowelA, req.VowelI, req.VowelU, req.VowelE, req.VowelO, 1.0f);
            for (int k = 0; k < 12; k++) FaceDriver.StepDriver(1f / 30f, -1);

            // --- Slot 4B: 0.5s (30-step) Dialogue B Cloth Physics Settle ---
            int settleApplied = 0;
            bool suppressSkirtDuringClothWarmup = req.DressSitOverlayClip != null;
            if (ClothDriver && ClothDriver.enableSimulation && req.ClothSettleSteps > 0)
            {
                List<(int idx, float origW)> savedWeights = null;
                if (suppressSkirtDuringClothWarmup && ClothDriver.clothGroups != null)
                {
                    savedWeights = new List<(int, float)>();
                    for (int g = 0; g < ClothDriver.clothGroups.Count; g++)
                    {
                        var grp = ClothDriver.clothGroups[g];
                        if (grp != null && grp.isSkirtGroup)
                        {
                            savedWeights.Add((g, grp.blendWeight));
                            grp.blendWeight = 0f;
                        }
                    }
                }
                ClothDriver.floorY = req.AlignFeetToFootrest ? req.FootrestWorldY : req.WorldPos.y;
                ClothDriver.ResetToRestAndWarmup(req.ClothSettleSteps, 1f / 60f);
                settleApplied = req.ClothSettleSteps;
                if (savedWeights != null)
                {
                    foreach (var sw in savedWeights)
                        ClothDriver.clothGroups[sw.idx].blendWeight = sw.origW;
                }
            }

            // --- Slot 1C: Official Admot Skirt-Fold Overlay (after cloth warmup so RestoreBindPose doesn't erase it) ---
            bool dressSitApplied = false;
            int dressSitChanged = 0;
            if (req.DressSitOverlayClip != null && Hips)
            {
                var skirtBones = Hips.GetComponentsInChildren<Transform>(true)
                    .Where(t => t.name.StartsWith("Skirt_", StringComparison.OrdinalIgnoreCase))
                    .ToArray();
                var beforeRots = new Quaternion[skirtBones.Length];
                for (int i = 0; i < skirtBones.Length; i++) beforeRots[i] = skirtBones[i].localRotation;

                var hipsAnim = Hips.GetComponent<Animator>();
                bool addedTempAnim = false;
                if (!hipsAnim) { hipsAnim = Hips.gameObject.AddComponent<Animator>(); addedTempAnim = true; }
                bool prevRootAnim = Animator.enabled;
                Animator.enabled = false;
                var admGraph = PlayableGraph.Create("PrismAdmotSkirtOverlay");
                try
                {
                    admGraph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                    var admOut = AnimationPlayableOutput.Create(admGraph, "AdmotSkirtOut", hipsAnim);
                    var admPlayable = AnimationClipPlayable.Create(admGraph, req.DressSitOverlayClip);
                    double tAdm = Mathf.Clamp01(req.DressSitOverlayNormalizedTime) * Math.Max(0.001, req.DressSitOverlayClip.length);
                    admPlayable.SetTime(tAdm);
                    admOut.SetSourcePlayable(admPlayable);
                    admGraph.Evaluate(0f);
                    dressSitApplied = true;
                }
                finally
                {
                    if (admGraph.IsValid()) admGraph.Destroy();
                    if (addedTempAnim && hipsAnim) UnityEngine.Object.DestroyImmediate(hipsAnim);
                    Animator.enabled = prevRootAnim;
                }

                for (int i = 0; i < skirtBones.Length; i++)
                {
                    if (Quaternion.Angle(beforeRots[i], skirtBones[i].localRotation) > 0.25f)
                        dressSitChanged++;
                }
            }

            ForceReskinEditMode();

            // --- Live Self-Audit Telemetry ---
            float eyeDrift = 0f;
            if (EyeBoneL) eyeDrift = Mathf.Max(eyeDrift, Quaternion.Angle(EyeBoneL.localRotation, restEyeRotL));
            if (EyeBoneR) eyeDrift = Mathf.Max(eyeDrift, Quaternion.Angle(EyeBoneR.localRotation, restEyeRotR));

            float maxStretch = 0f;
            for (int i = 0; i < secondaryLinks.Count; i++)
            {
                var lk = secondaryLinks[i];
                float cur = Vector3.Distance(lk.bone.position, lk.parent.position);
                float pct = Mathf.Abs(cur - lk.restLen) / Mathf.Max(0.001f, lk.restLen) * 100f;
                if (pct > maxStretch) maxStretch = pct;
            }

            // Narrow-phase leg/shin-to-furniture collision check
            float minLegClearance = 999f;
            string legColDetail = "none";
            if (req.FurnitureCollisionBoxes != null && req.FurnitureCollisionBoxes.Count > 0)
            {
                minLegClearance = CheckLegFurnitureClearance(req.FurnitureCollisionBoxes, req.LegCollisionRadiusM, out legColDetail);
            }

            Vector3 hp = Hips.position;
            float lHandDist = LeftHand ? Vector2.Distance(new Vector2(LeftHand.position.x, LeftHand.position.z), new Vector2(hp.x, hp.z)) : 0f;
            float rHandDist = RightHand ? Vector2.Distance(new Vector2(RightHand.position.x, RightHand.position.z), new Vector2(hp.x, hp.z)) : 0f;
            float lowFootY = (LeftFoot && RightFoot) ? Mathf.Min(LeftFoot.position.y, RightFoot.position.y) : req.WorldPos.y;
            float minHandClearance = 999f;
            if (req.CheckHandCushionClearance && (LeftHand || RightHand))
            {
                float lowHandY = float.MaxValue;
                if (LeftHand) lowHandY = Mathf.Min(lowHandY, LeftHand.position.y);
                if (RightHand) lowHandY = Mathf.Min(lowHandY, RightHand.position.y);
                minHandClearance = lowHandY - req.SeatCushionTopY;
            }

            bool legColOk = req.FurnitureCollisionBoxes == null || req.FurnitureCollisionBoxes.Count == 0 || minLegClearance >= 0f;
            bool handColOk = !req.CheckHandCushionClearance || minHandClearance >= req.HandCushionMinClearanceM;
            bool pass = eyeDrift <= 0.01f && maxStretch <= 5.0f && legColOk && handColOk &&
                        (!req.AlignFeetToFootrest || (leftFootErr <= 0.035f && rightFootErr <= 0.035f));

            return new PoseAuditResult
            {
                ClothDriverDetected = ClothDriver != null,
                ClothGroupsCount = ClothDriver && ClothDriver.clothGroups != null ? ClothDriver.clothGroups.Count : 0,
                ClothSettleStepsApplied = settleApplied,
                PelvisHeightRelRootM = hp.y - req.WorldPos.y,
                MaxArmReachXZ_M = Mathf.Max(lHandDist, rHandDist),
                LeftHandDistToHipsXZ_M = lHandDist,
                RightHandDistToHipsXZ_M = rHandDist,
                EyeBoneDriftDeg = eyeDrift,
                AppliedNeckYawDeg = appliedNeckYaw,
                AppliedNeckPitchDeg = appliedNeckPitch,
                AppliedHeadRollDeg = appliedHeadRoll,
                AppliedEyeYawDeg = appliedEyeYaw,
                AppliedEyePitchDeg = appliedEyePitch,
                LeftFootToTargetErrM = leftFootErr,
                RightFootToTargetErrM = rightFootErr,
                LowestFootY = lowFootY,
                MaxSecondaryBoneStretchPct = maxStretch,
                DressSitOverlayApplied = dressSitApplied,
                DressSitChangedBones = dressSitChanged,
                MinSeatedLegClearanceM = minLegClearance,
                LegCollisionDetails = legColDetail,
                MinSeatedHandClearanceM = minHandClearance,
                AllHardGatesPass = pass,
            };
        }

        float CheckLegFurnitureClearance(List<Bounds> boxes, float radiusM, out string detail)
        {
            float worst = 999f;
            string worstName = "none";
            void EvalSegment(string segName, Transform a, Transform b, float tStart)
            {
                if (!a || !b) return;
                for (int s = 0; s <= 6; s++)
                {
                    float t = Mathf.Lerp(tStart, 1f, s / 6f);
                    Vector3 p = Vector3.Lerp(a.position, b.position, t);
                    for (int bi = 0; bi < boxes.Count; bi++)
                    {
                        Bounds bx = boxes[bi];
                        float surfaceDist;
                        if (bx.Contains(p))
                        {
                            float dx = Mathf.Min(p.x - bx.min.x, bx.max.x - p.x);
                            float dy = Mathf.Min(p.y - bx.min.y, bx.max.y - p.y);
                            float dz = Mathf.Min(p.z - bx.min.z, bx.max.z - p.z);
                            surfaceDist = -Mathf.Min(dx, Mathf.Min(dy, dz));
                        }
                        else
                        {
                            surfaceDist = Vector3.Distance(p, bx.ClosestPoint(p));
                        }
                        float clear = surfaceDist - radiusM;
                        if (clear < worst)
                        {
                            worst = clear;
                            worstName = $"{segName}@{t:F2}_box{bi}({p.x:F2},{p.y:F2},{p.z:F2})";
                        }
                    }
                }
            }
            // Check knee area (0.45..1.0 of thigh) and full shin/ankle (0.0..1.0 of LowerLeg->Foot)
            EvalSegment("L_Knee", LeftUpLeg, LeftLeg, 0.45f);
            EvalSegment("R_Knee", RightUpLeg, RightLeg, 0.45f);
            EvalSegment("L_Shin", LeftLeg, LeftFoot, 0f);
            EvalSegment("R_Shin", RightLeg, RightFoot, 0f);
            detail = worstName;
            return worst;
        }

        /// <summary>
        /// Exact analytical 2-bone Leg IK (UpperLeg -> LowerLeg -> Foot) preserving exact bone lengths
        /// and forward knee pole direction. Works identically in EditMode 4K capture and PlayMode realtime.
        /// </summary>
        static void SolveTwoBoneLegIK(Transform upper, Transform lower, Transform foot, Vector3 targetPos, Vector3 poleForwardDir)
        {
            Vector3 a = upper.position;
            Vector3 b = lower.position;
            Vector3 c = foot.position;

            float len1 = Vector3.Distance(a, b);
            float len2 = Vector3.Distance(b, c);
            if (len1 < 0.05f || len2 < 0.05f) return;

            Vector3 at = targetPos - a;
            float dist = at.magnitude;
            float maxReach = (len1 + len2) * 0.995f;
            float minReach = Mathf.Abs(len1 - len2) + 0.02f;
            float clampedDist = Mathf.Clamp(dist, minReach, maxReach);
            Vector3 dirAT = dist > 1e-5f ? (at / dist) : Vector3.down;

            // Law of cosines for upper-leg bend angle
            float cosAngleA = Mathf.Clamp((len1 * len1 + clampedDist * clampedDist - len2 * len2) / (2f * len1 * clampedDist), -1f, 1f);
            float sinAngleA = Mathf.Sqrt(Mathf.Max(0f, 1f - cosAngleA * cosAngleA));

            // Knee bend plane perpendicular to AT, pointing toward poleForwardDir
            Vector3 bendDir = Vector3.ProjectOnPlane(poleForwardDir, dirAT);
            if (bendDir.sqrMagnitude < 1e-5f) bendDir = Vector3.ProjectOnPlane(b - a, dirAT);
            bendDir.Normalize();

            Vector3 desiredB = a + dirAT * (len1 * cosAngleA) + bendDir * (len1 * sinAngleA);
            Vector3 desiredC = a + dirAT * clampedDist;

            // Rotate upper leg so (b - a) aligns with (desiredB - a)
            Quaternion rotUpper = Quaternion.FromToRotation((b - a).normalized, (desiredB - a).normalized);
            upper.rotation = rotUpper * upper.rotation;

            // Re-read lower & foot positions after upper rotation, then rotate lower leg to hit desiredC
            Vector3 b2 = lower.position;
            Vector3 c2 = foot.position;
            Quaternion rotLower = Quaternion.FromToRotation((c2 - b2).normalized, (desiredC - b2).normalized);
            lower.rotation = rotLower * lower.rotation;
        }

        void SyncParentConstraints()
        {
            for (int i = 0; i < constraints.Length; i++)
            {
                var pc = constraints[i];
                if (!pc || pc.sourceCount == 0) continue;
                var src = pc.GetSource(0).sourceTransform;
                if (!src) continue;
                pc.transform.position = src.TransformPoint(pc.GetTranslationOffset(0));
                pc.transform.rotation = src.rotation * Quaternion.Euler(pc.GetRotationOffset(0));
            }
        }

        void ForceReskinEditMode()
        {
            for (int i = 0; i < allSmrs.Length; i++)
            {
                var smr = allSmrs[i];
                if (!smr || !smr.gameObject.activeInHierarchy) continue;
                smr.updateWhenOffscreen = true;
                smr.quality = SkinQuality.Bone4;
                smr.enabled = false;
                smr.enabled = true;
            }
        }

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            if (eyeSmrL && origEyeMatL) eyeSmrL.sharedMaterial = origEyeMatL;
            if (eyeSmrR && origEyeMatR) eyeSmrR.sharedMaterial = origEyeMatR;
            if (instEyeMatL) UnityEngine.Object.DestroyImmediate(instEyeMatL);
            if (instEyeMatR) UnityEngine.Object.DestroyImmediate(instEyeMatR);
            if (graph.IsValid()) graph.Destroy();
        }
    }
}
