using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Playables;

namespace Prism283
{
    /// <summary>
    /// Reusable 60Hz PRISM character execution core shared by BOTH:
    ///   1) Lightweight Event Timeline Cutscene playback (DramaTimeline v2.0)
    ///   2) Real-Time Interactive 283 World mode (live intent + InterruptToOut + dynamic LookAt)
    ///
    /// Enforces fixed per-frame evaluation order:
    ///   PlayableGraph Body Mixer (ApplyFootIK=true, 0.17s CrossFade) -> Root Anchor / hipsCurve alignment
    ///   -> Real-time eyesFirst Neck(35%)/Head(65%) IK + faceact additive curves
    ///   -> Twist bones + ParentConstraint sync -> Cloned Material _IrisUV + highlight micro-tremor (EYE_L/R bone rotation FORBIDDEN)
    ///   -> 5-channel PrismExpressionAndMouthDriver -> Dialogue B PrismClothAndColliderDriver hook -> Live G09/G12/G14 telemetry.
    /// </summary>
    public sealed class PrismDramaCharacterRig : IDisposable
    {
        static readonly MethodInfo DriverLateUpdate = typeof(PrismExpressionAndMouthDriver)
            .GetMethod("LateUpdate", BindingFlags.Instance | BindingFlags.NonPublic);

        public readonly GameObject Root;
        public readonly Transform DressRoot;
        public readonly Animator Animator;
        public readonly PrismExpressionAndMouthDriver FaceDriver;
        public readonly PrismClothAndColliderDriver ClothDriver;
        public readonly Transform Hips;
        public readonly Transform Neck;
        public readonly Transform Head;
        public readonly Transform LeftFoot;
        public readonly Transform RightFoot;
        public readonly Transform EyeBoneL;
        public readonly Transform EyeBoneR;

        public bool DefaultApplyFootIK = true;

        // IrisUV calibration (empirically verified: zero EYE_L/R bone rotation)
        public float YawDegToDu = 0.00625f;
        public float PitchDegToDv = 0.00643f;
        public float MaxEyeYawDeg = 12.0f;
        public float MaxEyePitchDeg = 7.0f;
        public float MaxAbsDu = 0.075f;
        public float MaxAbsDv = 0.045f;
        public bool EnableHighlightMicroTremor = true;

        readonly Quaternion restEyeRotL;
        readonly Quaternion restEyeRotR;
        readonly SkinnedMeshRenderer eyeSmrL;
        readonly SkinnedMeshRenderer eyeSmrR;
        readonly Material origEyeMatL;
        readonly Material origEyeMatR;
        readonly Material instEyeMatL;
        readonly Material instEyeMatR;
        readonly Vector4 baseIrisUvL;
        readonly Vector4 baseIrisUvR;

        readonly ParentConstraint[] constraints;
        readonly SkinnedMeshRenderer[] allSmrs;

        // Secondary chain telemetry (G12): rest lengths for HAIR_*, Skirt_*, Necktie_*
        readonly List<(Transform bone, Transform parent, float restLen, string group)> secondaryLinks = new();
        readonly List<(Transform bone, float radius)> bodyColliders = new();

        PlayableGraph graph;
        AnimationMixerPlayable mixer;
        AnimationLayerMixerPlayable layerMixer;
        AnimationClipPlayable layerBasePlayable;
        AnimationClipPlayable layerUpperPlayable;
        bool usingLayerMixer;
        readonly List<AnimationClipPlayable> activePlayables = new();
        readonly Dictionary<AnimationClip, int> clipToPort = new();
        bool disposed;

        // --- Stateful P0 Real-Time Body Mixer (Cutscene + Interactive shared core) ---
        int currentPort = -1;
        AnimationClip currentClip;
        bool currentLoop;
        double currentClipTimeSec;
        float currentRate = 1f;
        AnimationClip currentInterruptOutClip;
        AnimationClip pendingIdleAfterOut;

        int fadeFromPort = -1;
        AnimationClip fadeFromClip;
        bool fadeFromLoop;
        double fadeFromTimeSec;
        float fadeFromRate = 1f;
        float fadeElapsedSec;
        float fadeDurationSec;

        // Anchor pose for inPlace / hipsCurve playback
        public Vector3 AnchorWorldPos { get; private set; }
        public float AnchorWorldYawDeg { get; private set; }

        // --- Stateful Real-Time eyesFirst LookAt Solver ---
        bool hasLookTarget;
        Vector3 lookTargetWorld;
        bool lookEyesFirst = true;
        float lookAgeSec;
        float lookEyeLeadSec = 0.40f;   // 24 frames @ 60fps
        float lookNeckLerpSec = 0.80f;  // 48 frames @ 60fps
        float curNeckYawDeg;
        float curNeckPitchDeg;
        float curEyeYawDeg;
        float curEyePitchDeg;

        public float CurrentNeckYawDeg => curNeckYawDeg;
        public float CurrentNeckPitchDeg => curNeckPitchDeg;
        public float CurrentEyeYawDeg => curEyeYawDeg;
        public float CurrentEyePitchDeg => curEyePitchDeg;
        public bool IsPlayingInterruptOut { get; private set; }

        public PrismDramaCharacterRig(GameObject characterRoot, Avatar humanoidAvatar)
        {
            Root = characterRoot ? characterRoot : throw new ArgumentNullException(nameof(characterRoot));
            FaceDriver = Root.GetComponentInChildren<PrismExpressionAndMouthDriver>(true)
                ?? throw new InvalidOperationException("Missing PrismExpressionAndMouthDriver on " + Root.name);
            FaceDriver.RefreshParts();

            // Read-only discovery of Dialogue B's cloth/collider driver (never modifies its config)
            ClothDriver = Root.GetComponentInChildren<PrismClothAndColliderDriver>(true);

            DressRoot = Root.transform.GetChild(0);
            Animator = DressRoot.GetComponent<Animator>()
                ?? throw new InvalidOperationException("Missing Animator on dress root of " + Root.name);
            Animator.avatar = humanoidAvatar;
            Animator.applyRootMotion = false;
            Animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;

            var allTransforms = Root.GetComponentsInChildren<Transform>(true);
            Transform FindBone(string name) =>
                allTransforms.FirstOrDefault(t => t.name.Equals(name, StringComparison.OrdinalIgnoreCase) && t.gameObject.activeInHierarchy)
                ?? allTransforms.FirstOrDefault(t => t.name.Equals(name, StringComparison.OrdinalIgnoreCase));

            Hips = FindBone("Hips") ?? throw new InvalidOperationException("Missing Hips");
            Neck = FindBone("Neck") ?? throw new InvalidOperationException("Missing Neck");
            Head = FindBone("Head") ?? throw new InvalidOperationException("Missing Head");
            LeftFoot = FindBone("LeftFoot") ?? throw new InvalidOperationException("Missing LeftFoot");
            RightFoot = FindBone("RightFoot") ?? throw new InvalidOperationException("Missing RightFoot");
            EyeBoneL = FindBone("EYE_L");
            EyeBoneR = FindBone("EYE_R");
            if (EyeBoneL) restEyeRotL = EyeBoneL.localRotation;
            if (EyeBoneR) restEyeRotR = EyeBoneR.localRotation;

            // Clone eye Material instances so URP SRP Batcher respects per-frame _IrisUV without modifying disk assets.
            allSmrs = Root.GetComponentsInChildren<SkinnedMeshRenderer>(true);
            eyeSmrL = allSmrs.FirstOrDefault(s => s.name.Equals("eyesclera_L", StringComparison.OrdinalIgnoreCase));
            eyeSmrR = allSmrs.FirstOrDefault(s => s.name.Equals("eyesclera_R", StringComparison.OrdinalIgnoreCase));
            if (eyeSmrL && eyeSmrL.sharedMaterial)
            {
                origEyeMatL = eyeSmrL.sharedMaterial;
                instEyeMatL = new Material(origEyeMatL) { name = origEyeMatL.name + "_RuntimeIrisUV" };
                baseIrisUvL = origEyeMatL.HasProperty("_IrisUV") ? origEyeMatL.GetVector("_IrisUV") : Vector4.zero;
                eyeSmrL.sharedMaterial = instEyeMatL;
            }
            if (eyeSmrR && eyeSmrR.sharedMaterial)
            {
                origEyeMatR = eyeSmrR.sharedMaterial;
                instEyeMatR = new Material(origEyeMatR) { name = origEyeMatR.name + "_RuntimeIrisUV" };
                baseIrisUvR = origEyeMatR.HasProperty("_IrisUV") ? origEyeMatR.GetVector("_IrisUV") : Vector4.zero;
                eyeSmrR.sharedMaterial = instEyeMatR;
            }

            constraints = Root.GetComponentsInChildren<ParentConstraint>(true);

            // Cache secondary chain bone links & body proxy colliders for live G12 verification
            foreach (var t in allTransforms)
            {
                if (!t.gameObject.activeInHierarchy || !t.parent) continue;
                string n = t.name;
                if (n.StartsWith("HAIR_", StringComparison.OrdinalIgnoreCase) ||
                    n.StartsWith("Skirt_", StringComparison.OrdinalIgnoreCase) ||
                    n.StartsWith("Necktie_", StringComparison.OrdinalIgnoreCase))
                {
                    float len = Vector3.Distance(t.position, t.parent.position);
                    if (len > 0.002f)
                    {
                        string grp = n.StartsWith("HAIR_", StringComparison.OrdinalIgnoreCase) ? "HAIR"
                            : n.StartsWith("Skirt_", StringComparison.OrdinalIgnoreCase) ? "Skirt" : "Necktie";
                        secondaryLinks.Add((t, t.parent, len, grp));
                    }
                }
                else if (n.IndexOf("Collider", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    bodyColliders.Add((t, 0.06f));
                }
            }

            graph = PlayableGraph.Create("PrismDramaCore_" + Root.name);
            graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
            var output = AnimationPlayableOutput.Create(graph, "BodyOutput", Animator);
            mixer = AnimationMixerPlayable.Create(graph, 0);
            output.SetSourcePlayable(mixer);
            graph.Play();
        }

        public int RegisterClip(AnimationClip clip) => RegisterClip(clip, null);

        public int RegisterClip(AnimationClip clip, bool? applyFootIK)
        {
            if (clipToPort.TryGetValue(clip, out int existing))
            {
                if (applyFootIK.HasValue) activePlayables[existing].SetApplyFootIK(applyFootIK.Value);
                return existing;
            }
            int port = mixer.GetInputCount();
            mixer.SetInputCount(port + 1);
            var p = AnimationClipPlayable.Create(graph, clip);
            p.SetApplyFootIK(applyFootIK ?? DefaultApplyFootIK);
            graph.Connect(p, 0, mixer, port);
            mixer.SetInputWeight(port, 0f);
            activePlayables.Add(p);
            clipToPort[clip] = port;
            return port;
        }

        public void SetAnchorPose(Vector3 worldFeetPos, float worldYawDeg)
        {
            AnchorWorldPos = worldFeetPos;
            AnchorWorldYawDeg = worldYawDeg;
            Root.transform.SetPositionAndRotation(worldFeetPos, Quaternion.Euler(0f, worldYawDeg, 0f));
        }

        /// <summary>
        /// Stateful P0 body clip launcher shared by Cutscene event timeline & Interactive mode.
        /// Smoothly crossfades from the active clip over transitionSec (default 0.167s = 10 frames @ 60fps).
        /// </summary>
        public void PlayBodyClip(
            AnimationClip clip,
            float transitionSec = 10f / 60f,
            bool loop = false,
            double startOffsetSec = 0.0,
            float speedRate = 1f,
            AnimationClip interruptOutClip = null)
        {
            if (!clip) return;
            int nextPort = RegisterClip(clip, DefaultApplyFootIK);

            if (currentPort >= 0 && currentPort != nextPort && transitionSec > 1e-4f)
            {
                fadeFromPort = currentPort;
                fadeFromClip = currentClip;
                fadeFromLoop = currentLoop;
                fadeFromTimeSec = currentClipTimeSec;
                fadeFromRate = currentRate;
                fadeDurationSec = transitionSec;
                fadeElapsedSec = 0f;
            }
            else
            {
                fadeFromPort = -1;
                fadeFromClip = null;
                fadeDurationSec = 0f;
                fadeElapsedSec = 0f;
            }

            currentPort = nextPort;
            currentClip = clip;
            currentLoop = loop;
            currentClipTimeSec = Math.Max(0.0, startOffsetSec);
            currentRate = Mathf.Clamp(speedRate, 0.25f, 3.0f);
            currentInterruptOutClip = interruptOutClip;
            IsPlayingInterruptOut = false;
        }

        /// <summary>
        /// Interactive-mode interrupt: cleanly crossfade an in-progress gesture/loop into its certified out clip,
        /// then automatically return to fallbackIdleClip when the out segment completes.
        /// </summary>
        public bool InterruptToOut(AnimationClip fallbackIdleClip, float transitionSec = 10f / 60f)
        {
            AnimationClip targetOut = currentInterruptOutClip ? currentInterruptOutClip : fallbackIdleClip;
            if (!targetOut) return false;
            bool isOut = currentInterruptOutClip != null;
            PlayBodyClip(targetOut, transitionSec, loop: !isOut, startOffsetSec: 0.0, speedRate: 1f, interruptOutClip: null);
            IsPlayingInterruptOut = isOut;
            pendingIdleAfterOut = isOut ? fallbackIdleClip : null;
            return true;
        }

        static double ClampOrWrapClipTime(AnimationClip clip, double t, bool loop)
        {
            if (!clip || clip.length <= 0.001f) return 0.0;
            if (loop)
            {
                double m = t % clip.length;
                return m < 0.0 ? m + clip.length : m;
            }
            return Math.Min(clip.length, Math.Max(0.0, t));
        }

        /// <summary>
        /// Advance stateful PlayableGraph body mixer by dt seconds (0 on initial frame) with Smoothstep CrossFade & FootIK.
        /// </summary>
        public void StepBodyGraph(float dt)
        {
            if (currentPort < 0 || !currentClip) return;

            DressRoot.localPosition = Vector3.zero;
            DressRoot.localRotation = Quaternion.identity;

            currentClipTimeSec += dt * currentRate;
            if (IsPlayingInterruptOut && pendingIdleAfterOut && currentClipTimeSec >= currentClip.length - 0.02)
            {
                var idle = pendingIdleAfterOut;
                pendingIdleAfterOut = null;
                PlayBodyClip(idle, 10f / 60f, loop: true);
            }

            double evalCur = ClampOrWrapClipTime(currentClip, currentClipTimeSec, currentLoop);
            float alpha = 1f;
            if (fadeFromPort >= 0 && fadeFromClip && fadeDurationSec > 1e-4f)
            {
                fadeFromTimeSec += dt * fadeFromRate;
                fadeElapsedSec += dt;
                float u = Mathf.Clamp01(fadeElapsedSec / fadeDurationSec);
                alpha = u * u * (3f - 2f * u);
                if (u >= 0.999f)
                {
                    fadeFromPort = -1;
                    fadeFromClip = null;
                    alpha = 1f;
                }
            }

            for (int i = 0; i < activePlayables.Count; i++)
            {
                if (i == currentPort)
                {
                    activePlayables[i].SetTime(evalCur);
                    mixer.SetInputWeight(i, alpha);
                }
                else if (i == fadeFromPort && fadeFromClip)
                {
                    activePlayables[i].SetTime(ClampOrWrapClipTime(fadeFromClip, fadeFromTimeSec, fadeFromLoop));
                    mixer.SetInputWeight(i, 1f - alpha);
                }
                else
                {
                    mixer.SetInputWeight(i, 0f);
                }
            }
            graph.Evaluate(0f);
        }

        /// <summary>
        /// Position character root for a hipsCurve walk/turn segment so the clip ends exactly on anchorWorldPos.
        /// </summary>
        public void AlignRootForHipsCurveSegment(Vector3 anchorEndWorldPos, float anchorYawDeg, Vector2 clipEndLocalHipsXZ)
        {
            Quaternion q = Quaternion.Euler(0f, anchorYawDeg, 0f);
            Vector3 endOffsetWorld = q * new Vector3(clipEndLocalHipsXZ.x, 0f, clipEndLocalHipsXZ.y);
            Vector3 rootPos = new Vector3(anchorEndWorldPos.x - endOffsetWorld.x, anchorEndWorldPos.y, anchorEndWorldPos.z - endOffsetWorld.z);
            Root.transform.SetPositionAndRotation(rootPos, q);
            AnchorWorldPos = new Vector3(Hips.position.x, anchorEndWorldPos.y, Hips.position.z);
            AnchorWorldYawDeg = anchorYawDeg;
        }

        // --- Real-Time eyesFirst LookAt Solver (Zero EYE_L/R Bone Rotation) ---

        public Vector3 GetLiveEyeMidpointWorld()
        {
            if (EyeBoneL && EyeBoneR) return (EyeBoneL.position + EyeBoneR.position) * 0.5f;
            if (Head) return Head.position + Head.up * 0.07f;
            return Root.transform.position + Vector3.up * 1.45f;
        }

        public void SetLookTarget(Vector3 worldPos, bool eyesFirst = true, float eyeLeadSec = 0.40f, float neckLerpSec = 0.80f, bool resetLeadTimer = false)
        {
            bool changed = !hasLookTarget || Vector3.SqrMagnitude(worldPos - lookTargetWorld) > 0.04f;
            hasLookTarget = true;
            lookTargetWorld = worldPos;
            lookEyesFirst = eyesFirst;
            lookEyeLeadSec = Mathf.Clamp(eyeLeadSec, 0.25f, 0.50f);
            lookNeckLerpSec = Mathf.Clamp(neckLerpSec, 0.25f, 2.0f);
            if (resetLeadTimer || (changed && eyesFirst))
                lookAgeSec = 0f;
        }

        public void UpdateLookTargetPosition(Vector3 worldPos)
        {
            lookTargetWorld = worldPos;
        }

        public void ClearLookTarget()
        {
            hasLookTarget = false;
        }

        /// <summary>
        /// Real-time eyesFirst LookAt + Neck(35%)/Head(65%) + additive faceact curves + _IrisUV + highlight shimmer.
        /// Enforces EYE_L/R bone rotation = rest pose on every frame.
        /// </summary>
        public void StepLookAtAndNeck(
            float dt,
            float addNeckPitchDeg,
            float addNeckYawDeg,
            float addNeckRollDeg,
            float elapsedTimeSec,
            bool hasFaceactNod,
            bool forceReskin)
        {
            float stepScale = dt > 0f ? Mathf.Clamp(dt * 60f, 0.1f, 3.0f) : 1f;
            if (hasLookTarget)
            {
                lookAgeSec += dt;
                Vector3 eyePos = GetLiveEyeMidpointWorld();
                Vector3 toTarget = lookTargetWorld - eyePos;
                Vector3 localDir = Root.transform.InverseTransformDirection(toTarget);
                float distXZ = Mathf.Max(1e-4f, Mathf.Sqrt(localDir.x * localDir.x + localDir.z * localDir.z));
                float rawYaw = Mathf.Atan2(localDir.x, localDir.z) * Mathf.Rad2Deg;
                float rawPitch = -Mathf.Atan2(localDir.y, distXZ) * Mathf.Rad2Deg;

                float neckAlpha = 1f;
                if (lookEyesFirst)
                {
                    float u = lookNeckLerpSec > 1e-4f ? Mathf.Clamp01((lookAgeSec - lookEyeLeadSec) / lookNeckLerpSec) : 1f;
                    neckAlpha = u * u * (3f - 2f * u);
                }

                float desiredNeckY = Mathf.Clamp(rawYaw, -26f, 26f) * neckAlpha;
                float desiredNeckP = Mathf.Clamp(rawPitch, -9f, 9f) * neckAlpha;
                float neckGain = 1f - Mathf.Pow(1f - 0.14f, stepScale);
                curNeckYawDeg += (desiredNeckY - curNeckYawDeg) * neckGain;
                curNeckPitchDeg += (desiredNeckP - curNeckPitchDeg) * neckGain;

                float eyeResY = Mathf.Clamp(rawYaw - curNeckYawDeg, -MaxEyeYawDeg, MaxEyeYawDeg);
                float eyeResP = Mathf.Clamp(rawPitch - curNeckPitchDeg, -MaxEyePitchDeg, MaxEyePitchDeg);
                float eyeGain = 1f - Mathf.Pow(1f - 0.35f, stepScale);
                curEyeYawDeg += (eyeResY - curEyeYawDeg) * eyeGain;
                curEyePitchDeg += (eyeResP - curEyePitchDeg) * eyeGain;
            }
            else
            {
                float decayN = Mathf.Pow(0.90f, stepScale);
                float decayE = Mathf.Pow(0.85f, stepScale);
                curNeckYawDeg *= decayN;
                curNeckPitchDeg *= decayN;
                curEyeYawDeg *= decayE;
                curEyePitchDeg *= decayE;
            }

            float combYaw = Mathf.Clamp(curNeckYawDeg + addNeckYawDeg, -26f, 26f);
            float minPitch = hasFaceactNod ? -18f : -9f;
            float combPitch = Mathf.Clamp(curNeckPitchDeg + addNeckPitchDeg, minPitch, 9f);
            float combRoll = Mathf.Clamp(addNeckRollDeg, -10f, 10f);

            ApplyNeckHeadAndSync(combYaw, combPitch, combRoll, forceReskin);

            // Compute _IrisUV (xy = iris shift, zw = highlight shift + subtle organic shimmer)
            float du = Mathf.Clamp(YawDegToDu * curEyeYawDeg, -MaxAbsDu, MaxAbsDu);
            float dv = Mathf.Clamp(PitchDegToDv * curEyePitchDeg, -MaxAbsDv, MaxAbsDv);
            float hlDu = 0f, hlDv = 0f;
            if (EnableHighlightMicroTremor)
            {
                // Multi-frequency subtle highlight shimmer (~0.0014 UV) inspired by official HighlightShakeClip
                hlDu = (Mathf.Sin(elapsedTimeSec * 4.7f) * 0.6f + Mathf.Sin(elapsedTimeSec * 11.3f) * 0.4f) * 0.0014f;
                hlDv = (Mathf.Cos(elapsedTimeSec * 5.9f) * 0.6f + Mathf.Sin(elapsedTimeSec * 9.1f) * 0.4f) * 0.0012f;
            }
            Vector4 uvL = new Vector4(baseIrisUvL.x + du, baseIrisUvL.y + dv, baseIrisUvL.z + du + hlDu, baseIrisUvL.w + dv + hlDv);
            Vector4 uvR = new Vector4(baseIrisUvR.x + du, baseIrisUvR.y + dv, baseIrisUvR.z + du + hlDu, baseIrisUvR.w + dv + hlDv);
            SetIrisUV(uvL, uvR);
        }

        /// <summary>
        /// Safely invoke Dialogue B's public ResetToRestAndWarmup on camera cuts / scene start (swayReset).
        /// </summary>
        public bool TriggerClothSwayReset(int warmupSteps = 12)
        {
            if (!ClothDriver || !ClothDriver.enableSimulation) return false;
            ClothDriver.ResetToRestAndWarmup(Mathf.Clamp(warmupSteps, 6, 50));
            return true;
        }

        // --- Legacy Step 3 Compatibility Methods (Preserved 100%) ---

        /// <summary>
        /// Evaluate 1 or 2 body clips (with optional crossfade blend) cleanly at exact clip times.
        /// </summary>
        public void EvaluateBody(AnimationClip primaryClip, double primaryTimeSec,
            AnimationClip blendFromClip = null, double blendFromTimeSec = 0.0, float blendAlpha = 1f)
        {
            DressRoot.localPosition = Vector3.zero;
            DressRoot.localRotation = Quaternion.identity;

            int pIdx = RegisterClip(primaryClip);
            int fIdx = (blendFromClip != null && blendAlpha < 0.999f) ? RegisterClip(blendFromClip) : -1;

            for (int i = 0; i < activePlayables.Count; i++)
            {
                if (i == pIdx)
                {
                    activePlayables[i].SetTime(primaryTimeSec);
                    mixer.SetInputWeight(i, fIdx >= 0 ? Mathf.Clamp01(blendAlpha) : 1f);
                }
                else if (i == fIdx)
                {
                    activePlayables[i].SetTime(blendFromTimeSec);
                    mixer.SetInputWeight(i, Mathf.Clamp01(1f - blendAlpha));
                }
                else
                {
                    mixer.SetInputWeight(i, 0f);
                }
            }
            graph.Evaluate(0f);
        }

        /// <summary>
        /// Switch this rig's PlayableGraph to a 2-layer AnimationLayerMixerPlayable
        /// (Layer 0 = full-body seated/base clip, Layer 1 = upper-body gesture clip with official AvatarMask).
        /// </summary>
        public void ConfigureTwoLayerMixer(AnimationClip baseClip, AnimationClip upperClip, AvatarMask upperMask)
        {
            if (graph.IsValid()) graph.Destroy();
            graph = PlayableGraph.Create("PrismDramaLayered_" + Root.name);
            graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
            var output = AnimationPlayableOutput.Create(graph, "LayeredBodyOutput", Animator);
            layerMixer = AnimationLayerMixerPlayable.Create(graph, 2);
            layerBasePlayable = AnimationClipPlayable.Create(graph, baseClip);
            layerBasePlayable.SetApplyFootIK(false);
            layerUpperPlayable = AnimationClipPlayable.Create(graph, upperClip);
            layerUpperPlayable.SetApplyFootIK(false);

            graph.Connect(layerBasePlayable, 0, layerMixer, 0);
            graph.Connect(layerUpperPlayable, 0, layerMixer, 1);
            layerMixer.SetInputWeight(0, 1f);
            layerMixer.SetInputWeight(1, 1f);
            layerMixer.SetLayerAdditive(1, false);
            if (upperMask != null) layerMixer.SetLayerMaskFromAvatarMask(1, upperMask);

            output.SetSourcePlayable(layerMixer);
            graph.Play();
            usingLayerMixer = true;
        }

        public void EvaluateTwoLayer(double baseTimeSec, double upperTimeSec, float upperWeight = 1f)
        {
            if (!usingLayerMixer) throw new InvalidOperationException("Call ConfigureTwoLayerMixer first.");
            DressRoot.localPosition = Vector3.zero;
            DressRoot.localRotation = Quaternion.identity;
            layerBasePlayable.SetTime(baseTimeSec);
            layerUpperPlayable.SetTime(upperTimeSec);
            layerMixer.SetInputWeight(0, 1f);
            layerMixer.SetInputWeight(1, Mathf.Clamp01(upperWeight));
            graph.Evaluate(0f);
        }

        /// <summary>
        /// Align root XZ and yaw so the evaluated Hips XZ lands on targetWorldXZ without visual foot slip.
        /// </summary>
        public void AlignRootToTargetHipsXZ(Vector3 targetFeetWorld, float targetYawDeg)
        {
            Root.transform.SetPositionAndRotation(targetFeetWorld, Quaternion.Euler(0f, targetYawDeg, 0f));
            Vector3 hipsDelta = Hips.position - targetFeetWorld;
            Root.transform.position = new Vector3(targetFeetWorld.x - hipsDelta.x, targetFeetWorld.y, targetFeetWorld.z - hipsDelta.z);
        }

        /// <summary>
        /// Apply additive Neck(35%) + Head(65%) gaze rotation on top of evaluated body clip,
        /// then sync twist bones and head ParentConstraints.
        /// </summary>
        public void ApplyNeckHeadAndSync(float neckYawDeg, float neckPitchDeg, float neckRollDeg, bool forceReskin)
        {
            Vector3 upAxis = Root.transform.up;
            Vector3 rightAxis = Root.transform.right;
            Vector3 fwdAxis = Root.transform.forward;

            if (Mathf.Abs(neckYawDeg) > 1e-3f || Mathf.Abs(neckPitchDeg) > 1e-3f || Mathf.Abs(neckRollDeg) > 1e-3f)
            {
                Quaternion qNeck = Quaternion.AngleAxis(neckYawDeg * 0.35f, upAxis)
                    * Quaternion.AngleAxis(neckPitchDeg * 0.35f, rightAxis)
                    * Quaternion.AngleAxis(neckRollDeg * 0.35f, fwdAxis);
                Neck.rotation = qNeck * Neck.rotation;

                Quaternion qHead = Quaternion.AngleAxis(neckYawDeg * 0.65f, upAxis)
                    * Quaternion.AngleAxis(neckPitchDeg * 0.65f, rightAxis)
                    * Quaternion.AngleAxis(neckRollDeg * 0.65f, fwdAxis);
                Head.rotation = qHead * Head.rotation;
            }

            // Enforce EYE_L/R bone rotation forbidden invariant
            if (EyeBoneL) EyeBoneL.localRotation = restEyeRotL;
            if (EyeBoneR) EyeBoneR.localRotation = restEyeRotR;

            FaceDriver.ApplyTwistBones();
            for (int i = 0; i < constraints.Length; i++)
            {
                var pc = constraints[i];
                if (!pc || pc.sourceCount == 0) continue;
                var src = pc.GetSource(0).sourceTransform;
                if (!src) continue;
                pc.transform.position = src.TransformPoint(pc.GetTranslationOffset(0));
                pc.transform.rotation = src.rotation * Quaternion.Euler(pc.GetRotationOffset(0));
            }

            if (forceReskin)
            {
                for (int i = 0; i < allSmrs.Length; i++)
                {
                    var smr = allSmrs[i];
                    if (!smr || !smr.gameObject.activeInHierarchy) continue;
                    smr.quality = SkinQuality.Bone4;
                    smr.enabled = false;
                    smr.enabled = true;
                }
            }
        }

        /// <summary>
        /// Drive PRISM/EyeBall _IrisUV on cloned eye Material instances (zero bone rotation).
        /// </summary>
        public void SetIrisUV(Vector4 uvL, Vector4 uvR)
        {
            if (instEyeMatL && instEyeMatL.HasProperty("_IrisUV")) instEyeMatL.SetVector("_IrisUV", uvL);
            if (instEyeMatR && instEyeMatR.HasProperty("_IrisUV")) instEyeMatR.SetVector("_IrisUV", uvR);
        }

        public void ResetIrisUV() => SetIrisUV(baseIrisUvL, baseIrisUvR);

        public void ApplyFaceState(IReadOnlyDictionary<string, float> expressionWeights, bool closedMouth,
            float eyeClose, float vA, float vI, float vU, float vE, float vO, int pumpSteps = 2)
        {
            FaceDriver.SetExpression(expressionWeights, closedMouth);
            FaceDriver.SetWink(eyeClose, eyeClose);
            FaceDriver.SetVowels(vA, vI, vU, vE, vO);
            for (int i = 0; i < pumpSteps; i++) DriverLateUpdate?.Invoke(FaceDriver, null);
        }

        public (float maxStretchPct, int linkCount, float maxEyeBoneDriftDeg) MeasureG12Live()
        {
            float maxStretch = 0f;
            for (int i = 0; i < secondaryLinks.Count; i++)
            {
                var link = secondaryLinks[i];
                float cur = Vector3.Distance(link.bone.position, link.parent.position);
                float pct = Mathf.Abs(cur - link.restLen) / Mathf.Max(0.001f, link.restLen) * 100f;
                if (pct > maxStretch) maxStretch = pct;
            }
            float eyeDrift = 0f;
            if (EyeBoneL) eyeDrift = Mathf.Max(eyeDrift, Quaternion.Angle(EyeBoneL.localRotation, restEyeRotL));
            if (EyeBoneR) eyeDrift = Mathf.Max(eyeDrift, Quaternion.Angle(EyeBoneR.localRotation, restEyeRotR));
            return (maxStretch, secondaryLinks.Count, eyeDrift);
        }

        public (Vector3 leftFootPos, Vector3 rightFootPos) MeasureFeetLive()
        {
            return (LeftFoot.position, RightFoot.position);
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
