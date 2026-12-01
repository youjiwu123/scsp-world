using System;
using System.Collections.Generic;
using UnityEngine;

namespace Prism283
{
    [ExecuteAlways, DisallowMultipleComponent, DefaultExecutionOrder(1000)]
    public sealed class PrismExpressionAndMouthDriver : AngelRingUpdater
    {
        static readonly string[] Vowels = { "A","I","U","E","O" };
        const float Peak = 0.85f, SmoothTime = 0.04f, OpenThreshold = 0.05f;
        const float DefaultExprSmoothTime = 0.18f;
        const float MouthEmotionSpeakFloor = 0.35f;

        public Texture limitedMakeup;
        public GameObject regularHair, alternateHair;
        [SerializeField] bool useAlternateHair;

        [ContextMenu("Wear regular hair")] void RegularHair() => SetHairVariant(false);
        [ContextMenu("Wear alternate hair")] void AlternateHair() => SetHairVariant(true);
        public void SetHairVariant(bool alternate)
        {
            if (!regularHair || !alternateHair) return;
            useAlternateHair = alternate;
            regularHair.SetActive(!alternate);
            alternateHair.SetActive(alternate);
        }
        [SerializeField] bool wearLimitedMakeup;

        // Channel 5: LipSync A/I/U/E/O + LipWeight / dB modulation
        readonly float[] target = new float[5], speech = new float[5], velocity = new float[5];
        float lipWeight = 1.0f;
        float seriousWeight = 0.0f;

        // Channels 1-4: Decoupled expression channels (Eyebrow, EyeL, EyeR, EmotionMouth) + misc
        readonly Dictionary<string, float> eyebrowTarget = new Dictionary<string, float>(StringComparer.OrdinalIgnoreCase);
        readonly Dictionary<string, float> eyeLTarget = new Dictionary<string, float>(StringComparer.OrdinalIgnoreCase);
        readonly Dictionary<string, float> eyeRTarget = new Dictionary<string, float>(StringComparer.OrdinalIgnoreCase);
        readonly Dictionary<string, float> emotionMouthTarget = new Dictionary<string, float>(StringComparer.OrdinalIgnoreCase);
        readonly Dictionary<string, float> miscTarget = new Dictionary<string, float>(StringComparer.OrdinalIgnoreCase);

        // Smoothed runtime channel states (used when useSmoothExpressions == true)
        readonly Dictionary<string, float> currentExpr = new Dictionary<string, float>(StringComparer.OrdinalIgnoreCase);
        readonly Dictionary<string, float> exprVel = new Dictionary<string, float>(StringComparer.OrdinalIgnoreCase);
        bool useSmoothExpressions;
        float exprSmoothTime = DefaultExprSmoothTime;

        // Independent non-periodic 00_Blink state (20 frames @ 60fps = 0.333s)
        bool autoBlinkEnabled;
        uint blinkRngState = 283u;
        float blinkTimerSec;
        float nextBlinkIntervalSec = 2.8f;
        float blinkPlaySec = -1f;
        float autoBlinkWeight;
        readonly List<(int start, int end)> blinkSuppressRanges = new List<(int, int)>();

        readonly List<(SkinnedMeshRenderer part, int index, string channel)> bindings =
            new List<(SkinnedMeshRenderer, int, string)>();
        readonly List<Renderer> cavity = new List<Renderer>();
        readonly List<(Renderer part, int slot, Texture baseTexture)> faces = new List<(Renderer, int, Texture)>();
        readonly List<(Transform target, Transform source, float weight, bool fullSlerp)> twistBones =
            new List<(Transform, Transform, float, bool)>();
        readonly Dictionary<string, float> expression = new Dictionary<string, float>(StringComparer.OrdinalIgnoreCase);
        Renderer closedFace, openFace;
        float leftWink, rightWink;
        bool isClosedExpression = true, appliedMakeup;
        bool gateInitialized, wasOpen;

        public float LipWeight { get => lipWeight; set => lipWeight = Mathf.Clamp01(value); }
        public float SeriousWeight { get => seriousWeight; set => seriousWeight = Mathf.Clamp01(value); }
        public float CurrentAutoBlinkWeight => autoBlinkWeight;

        public override void RefreshParts()
        {
            SetHairVariant(useAlternateHair);
            base.RefreshParts();
            bindings.Clear(); faces.Clear(); cavity.Clear();
            closedFace = openFace = null;
            foreach (var part in parts)
            {
                string name = part.name.ToLowerInvariant();
                if (name == "face_close") closedFace = part;
                if (name == "face") openFace = part;
                if (part is SkinnedMeshRenderer skinned && skinned.sharedMesh)
                {
                    Mesh mesh = skinned.sharedMesh;
                    for (int i = 0; i < mesh.blendShapeCount; i++)
                    {
                        string full = mesh.GetBlendShapeName(i);
                        bindings.Add((skinned, i, full.Substring(full.LastIndexOf('.') + 1)));
                    }
                }
                var mats = part.sharedMaterials;
                for (int i = 0; i < mats.Length; i++)
                {
                    Material mat = mats[i];
                    if (!mat) continue;
                    string m = mat.name.ToLowerInvariant();
                    if ((m == "holemouth" || m == "m_mouth_inner" || m == "m_teeth_tongue") && !cavity.Contains(part))
                        cavity.Add(part);
                    if ((name == "face" || name == "face_close") && mat.HasProperty("_MainTex"))
                        faces.Add((part, i, mat.GetTexture("_MainTex")));
                }
            }
            gateInitialized = false;
            BindTwistBones();
            SetLimitedMakeup(wearLimitedMakeup);
            ApplyPose(0f);
        }

        void BindTwistBones()
        {
            twistBones.Clear();
            var byName = new Dictionary<string, Transform>(StringComparer.OrdinalIgnoreCase);
            foreach (var t in GetComponentsInChildren<Transform>(true))
                if (!byName.ContainsKey(t.name)) byName[t.name] = t;
            void Add(string rotName, string srcName, float weight, bool fullSlerp = false)
            {
                if (byName.TryGetValue(rotName, out var targetBone) && byName.TryGetValue(srcName, out var sourceBone))
                    twistBones.Add((targetBone, sourceBone, weight, fullSlerp));
            }
            // Exact official PRISM twist/roll helper weights from m_dress_*.prefab.json:
            Add("LeftForeArm_rot",  "LeftHand",   0.50f);
            Add("RightForeArm_rot", "RightHand",  0.50f);
            Add("LeftArm1_rot",     "LeftArm",   -1.00f);
            Add("RightArm1_rot",    "RightArm",  -1.00f);
            Add("LeftArm2_rot",     "LeftArm",   -0.70f);
            Add("RightArm2_rot",    "RightArm",  -0.70f);
            Add("LeftArm3_rot",     "LeftArm",   -0.35f);
            Add("RightArm3_rot",    "RightArm",  -0.35f);
            Add("LeftShoulder_rot", "LeftArm",    0.30f, fullSlerp: true);
            Add("RightShoulder_rot","RightArm",   0.30f, fullSlerp: true);
        }

        static float ExtractLocalXTwistDeg(Quaternion q)
        {
            float len = Mathf.Sqrt(q.x * q.x + q.w * q.w);
            if (len < 1e-6f) return 0f;
            float w = q.w / len, x = q.x / len;
            if (w < 0f) { w = -w; x = -x; }
            return 2f * Mathf.Atan2(x, w) * Mathf.Rad2Deg;
        }

        public void ApplyTwistBones()
        {
            if (twistBones.Count == 0) BindTwistBones();
            for (int i = 0; i < twistBones.Count; i++)
            {
                var tb = twistBones[i];
                if (!tb.target || !tb.source) continue;
                tb.target.localRotation = tb.fullSlerp
                    ? Quaternion.Slerp(Quaternion.identity, tb.source.localRotation, tb.weight)
                    : Quaternion.Euler(ExtractLocalXTwistDeg(tb.source.localRotation) * tb.weight, 0f, 0f);
            }
        }

        // --- Legacy-compatible LipSync / Wink / Expression entry points ---

        // One call per lip-sync sample. Send five zeros for silence.
        public void SetVowels(float a, float i, float u, float e, float o)
        {
            SetVowels(a, i, u, e, o, 1.0f);
        }

        public void SetVowels(float a, float i, float u, float e, float o, float envelopeGain)
        {
            float g = Mathf.Clamp(envelopeGain, 0f, 1.25f) * lipWeight;
            target[0] = Mathf.Clamp01(a * g);
            target[1] = Mathf.Clamp01(i * g);
            target[2] = Mathf.Clamp01(u * g);
            target[3] = Mathf.Clamp01(e * g);
            target[4] = Mathf.Clamp01(o * g);
            float sum = 0f;
            foreach (float value in target) sum += value;
            float scale = Mathf.Min(1f, Peak / Mathf.Max(sum, Peak));
            for (int j = 0; j < target.Length; j++) target[j] *= scale;
        }

        public void SetWink(float left, float right)
        {
            leftWink = Mathf.Clamp01(left);
            rightWink = Mathf.Clamp01(right);
        }

        // Accept native faceact channel names (with or without the FBX group prefix).
        // Preserves exact legacy instant-apply semantics unless EnableSmoothExpressionChannels(true) is called.
        public void SetExpression(IReadOnlyDictionary<string, float> weights, bool closedMouth)
        {
            expression.Clear();
            eyebrowTarget.Clear();
            eyeLTarget.Clear();
            eyeRTarget.Clear();
            emotionMouthTarget.Clear();
            miscTarget.Clear();
            isClosedExpression = closedMouth;
            if (weights == null) return;
            foreach (var pair in weights)
            {
                string name = pair.Key.Substring(pair.Key.LastIndexOf('.') + 1);
                float val = Mathf.Clamp01(pair.Value);
                expression[name] = val;
                RouteToDecoupledChannel(name, val);
            }
        }

        // --- New P2 5-Channel Decoupled Facial API ---

        public void EnableSmoothExpressionChannels(bool enabled, float smoothTimeSec = DefaultExprSmoothTime)
        {
            useSmoothExpressions = enabled;
            exprSmoothTime = Mathf.Clamp(smoothTimeSec, 0.04f, 0.45f);
            if (!enabled)
            {
                currentExpr.Clear();
                exprVel.Clear();
            }
        }

        public void SetExpressionSmooth(IReadOnlyDictionary<string, float> weights, bool closedMouth = false, float smoothTimeSec = DefaultExprSmoothTime, float serious = 0f)
        {
            EnableSmoothExpressionChannels(true, smoothTimeSec);
            seriousWeight = Mathf.Clamp01(serious);
            SetExpression(weights, closedMouth);
        }

        public void SetEyebrowChannel(IReadOnlyDictionary<string, float> weights)
        {
            useSmoothExpressions = true;
            eyebrowTarget.Clear();
            if (weights == null) return;
            foreach (var kv in weights)
            {
                string n = kv.Key.Substring(kv.Key.LastIndexOf('.') + 1);
                eyebrowTarget[n] = Mathf.Clamp01(kv.Value);
            }
            RebuildMergedExpressionTargets();
        }

        public void SetEyeChannel(bool isLeft, float closeWeight, float smileWeight)
        {
            useSmoothExpressions = true;
            var dst = isLeft ? eyeLTarget : eyeRTarget;
            dst.Clear();
            dst[isLeft ? "eye_L_close" : "eye_R_close"] = Mathf.Clamp01(closeWeight);
            dst[isLeft ? "eye_L_smile" : "eye_R_smile"] = Mathf.Clamp01(smileWeight);
            RebuildMergedExpressionTargets();
        }

        public void SetEmotionMouthChannel(IReadOnlyDictionary<string, float> weights, bool closedMouth = false, float serious = 0f)
        {
            useSmoothExpressions = true;
            isClosedExpression = closedMouth;
            seriousWeight = Mathf.Clamp01(serious);
            emotionMouthTarget.Clear();
            if (weights != null)
            {
                foreach (var kv in weights)
                {
                    string n = kv.Key.Substring(kv.Key.LastIndexOf('.') + 1);
                    emotionMouthTarget[n] = Mathf.Clamp01(kv.Value);
                }
            }
            RebuildMergedExpressionTargets();
        }

        public void ConfigureAutoBlink(bool enabled, int seed, IReadOnlyList<(int start, int end)> suppressRanges = null)
        {
            autoBlinkEnabled = enabled;
            blinkRngState = (uint)(seed == 0 ? 283 : Math.Abs(seed));
            blinkTimerSec = 0f;
            blinkPlaySec = -1f;
            autoBlinkWeight = 0f;
            nextBlinkIntervalSec = 0.9f + NextRand01() * 1.4f;
            blinkSuppressRanges.Clear();
            if (suppressRanges != null) blinkSuppressRanges.AddRange(suppressRanges);
        }

        void RouteToDecoupledChannel(string name, float val)
        {
            if (name.StartsWith("eyebrow_", StringComparison.OrdinalIgnoreCase)) eyebrowTarget[name] = val;
            else if (name.StartsWith("eye_L_", StringComparison.OrdinalIgnoreCase)) eyeLTarget[name] = val;
            else if (name.StartsWith("eye_R_", StringComparison.OrdinalIgnoreCase)) eyeRTarget[name] = val;
            else if (name.StartsWith("mouth_", StringComparison.OrdinalIgnoreCase) || name == "SA" || name == "SI" || name == "SE" || Array.IndexOf(Vowels, name) >= 0)
                emotionMouthTarget[name] = val;
            else miscTarget[name] = val;
        }

        void RebuildMergedExpressionTargets()
        {
            expression.Clear();
            foreach (var kv in eyebrowTarget) expression[kv.Key] = kv.Value;
            foreach (var kv in eyeLTarget) expression[kv.Key] = kv.Value;
            foreach (var kv in eyeRTarget) expression[kv.Key] = kv.Value;
            foreach (var kv in emotionMouthTarget) expression[kv.Key] = kv.Value;
            foreach (var kv in miscTarget) expression[kv.Key] = kv.Value;
        }

        float NextRand01()
        {
            // Deterministic xorshift32
            uint x = blinkRngState;
            if (x == 0) x = 2463534242u;
            x ^= x << 13;
            x ^= x >> 17;
            x ^= x << 5;
            blinkRngState = x;
            return (x & 0x00FFFFFFu) / 16777215f;
        }

        static float EvalOfficialBlinkCurve(float localSec)
        {
            // Official 00_Blink 20-frame (0.333s) asymmetric blink: fast close (~0.083s), brief peak, soft open (~0.217s)
            const float dur = 20f / 60f;
            if (localSec <= 0f || localSec >= dur) return 0f;
            float f = localSec * 60f;
            if (f < 5f)
            {
                float u = f / 5f;
                return u * u * (3f - 2f * u);
            }
            if (f < 7f) return 1f;
            float u2 = (f - 7f) / 13f;
            return 1f - (u2 * u2 * (3f - 2f * u2));
        }

        void StepAutoBlink(float dt, int frameIndex)
        {
            if (!autoBlinkEnabled || dt <= 0f)
            {
                autoBlinkWeight = 0f;
                return;
            }

            bool suppressed = false;
            if (frameIndex >= 0)
            {
                for (int i = 0; i < blinkSuppressRanges.Count; i++)
                {
                    if (frameIndex >= blinkSuppressRanges[i].start && frameIndex < blinkSuppressRanges[i].end)
                    {
                        suppressed = true;
                        break;
                    }
                }
            }
            if (!suppressed)
            {
                float smileL = CurrentPose("eye_L_smile");
                float smileR = CurrentPose("eye_R_smile");
                if (smileL > 0.25f || smileR > 0.25f || leftWink > 0.05f || rightWink > 0.05f)
                    suppressed = true;
            }

            if (blinkPlaySec >= 0f)
            {
                blinkPlaySec += dt;
                if (suppressed || blinkPlaySec >= (20f / 60f))
                {
                    blinkPlaySec = -1f;
                    autoBlinkWeight = 0f;
                }
                else
                {
                    autoBlinkWeight = EvalOfficialBlinkCurve(blinkPlaySec);
                }
                return;
            }

            autoBlinkWeight = 0f;
            blinkTimerSec += dt;
            if (blinkTimerSec >= nextBlinkIntervalSec)
            {
                blinkTimerSec = 0f;
                nextBlinkIntervalSec = 2.75f + NextRand01() * 1.25f;
                if (!suppressed)
                {
                    blinkPlaySec = 0f;
                    autoBlinkWeight = EvalOfficialBlinkCurve(0f);
                }
            }
        }

        /// <summary>
        /// Deterministic per-frame evaluation for BOTH EditMode offline capture and PlayMode interactive runtime.
        /// </summary>
        public void StepDriver(float dt, int frameIndex = -1)
        {
            ApplyTwistBones();
            if (wearLimitedMakeup != appliedMakeup) SetLimitedMakeup(wearLimitedMakeup);
            StepAutoBlink(dt, frameIndex);
            ApplyPose(dt);
        }

        public void SetLimitedMakeup(bool enabled)
        {
            wearLimitedMakeup = appliedMakeup = enabled;
            foreach (var face in faces)
            {
                face.part.GetPropertyBlock(block, face.slot);
                Texture texture = enabled && limitedMakeup ? limitedMakeup : face.baseTexture;
                if (texture) block.SetTexture("_MainTex", texture);
                face.part.SetPropertyBlock(block, face.slot);
            }
        }

        protected override void LateUpdate()
        {
            ApplyTwistBones();
            base.LateUpdate();
            if (wearLimitedMakeup != appliedMakeup) SetLimitedMakeup(wearLimitedMakeup);
            float dt = Application.isPlaying ? Time.deltaTime : SmoothTime;
            if (Application.isPlaying) StepAutoBlink(dt, -1);
            ApplyPose(dt);
        }

        float CurrentPose(string channel)
        {
            if (!useSmoothExpressions)
                return expression.TryGetValue(channel, out var v) ? v : 0f;
            return currentExpr.TryGetValue(channel, out var cur) ? cur : 0f;
        }

        void UpdateSmoothedExpressions(float dt)
        {
            if (!useSmoothExpressions) return;
            // Ensure all target keys exist in currentExpr
            foreach (var kv in expression)
            {
                if (!currentExpr.ContainsKey(kv.Key)) currentExpr[kv.Key] = 0f;
            }
            if (currentExpr.Count == 0) return;

            var keys = new List<string>(currentExpr.Keys);
            for (int i = 0; i < keys.Count; i++)
            {
                string k = keys[i];
                float tgt = expression.TryGetValue(k, out var tv) ? tv : 0f;
                float cur = currentExpr[k];
                exprVel.TryGetValue(k, out float vel);
                if (dt > 0f)
                {
                    cur = Mathf.SmoothDamp(cur, tgt, ref vel, exprSmoothTime, Mathf.Infinity, dt);
                    if (tgt == 0f && cur < 0.0005f) { cur = 0f; vel = 0f; }
                }
                else
                {
                    cur = tgt;
                    vel = 0f;
                }
                currentExpr[k] = cur;
                exprVel[k] = vel;
            }
        }

        void ApplyPose(float dt)
        {
            UpdateSmoothedExpressions(dt);

            float totalSpeech = 0f;
            for (int i = 0; i < speech.Length; i++)
            {
                if (dt > 0f) speech[i] = Mathf.SmoothDamp(speech[i], target[i], ref velocity[i], SmoothTime, Mathf.Infinity, dt);
                if (target[i] == 0f && speech[i] < 0.0001f) speech[i] = velocity[i] = 0f;
                totalSpeech += speech[i];
            }

            // Decoupled lip/emotion mixing:
            // - Vowel articulation uses full speech energy.
            // - Emotion mouth (smile/serious/shy/anger) retains natural tone (>= MouthEmotionSpeakFloor) while speaking
            //   instead of flattening to zero on every syllable.
            float speechRatio = Mathf.Clamp01(totalSpeech / Peak);
            float expressionGain = 1f - speechRatio;
            float mouthEmotionGain = useSmoothExpressions
                ? Mathf.Lerp(1f, MouthEmotionSpeakFloor, speechRatio)
                : expressionGain;

            float totalOpening = 0f;
            for (int i = 0; i < Vowels.Length; i++)
            {
                float pose = CurrentPose(Vowels[i]);
                totalOpening += speech[i] + (isClosedExpression ? 0f : pose * expressionGain);
            }
            if (!isClosedExpression)
            {
                totalOpening += expressionGain * (CurrentPose("SA") + CurrentPose("SI") + CurrentPose("SE"));
            }

            // Prevent additive over-closure when both eye_close (or wink / autoBlink) and eye_smile are active simultaneously.
            float lClose = Mathf.Max(CurrentPose("eye_L_close"), Mathf.Max(leftWink, autoBlinkWeight));
            float lSmile = CurrentPose("eye_L_smile");
            if (lClose + lSmile > 1f) { float inv = 1f / (lClose + lSmile); lClose *= inv; lSmile *= inv; }
            float rClose = Mathf.Max(CurrentPose("eye_R_close"), Mathf.Max(rightWink, autoBlinkWeight));
            float rSmile = CurrentPose("eye_R_smile");
            if (rClose + rSmile > 1f) { float inv = 1f / (rClose + rSmile); rClose *= inv; rSmile *= inv; }

            // Normalize mutually competing eyebrow, mouth-emotion, and open-mouth sibilant groups so combined weights never tear geometry.
            float lBrowSum = CurrentPose("eyebrow_L_serious") + CurrentPose("eyebrow_L_sad") + CurrentPose("eyebrow_L_unique") + CurrentPose("eyebrow_L_up") + CurrentPose("eyebrow_L_down");
            float lBrowScale = lBrowSum > 1f ? 1f / lBrowSum : 1f;
            float rBrowSum = CurrentPose("eyebrow_R_serious") + CurrentPose("eyebrow_R_sad") + CurrentPose("eyebrow_R_unique") + CurrentPose("eyebrow_R_up") + CurrentPose("eyebrow_R_down");
            float rBrowScale = rBrowSum > 1f ? 1f / rBrowSum : 1f;

            float effSerious = Mathf.Max(CurrentPose("mouth_serious"), seriousWeight);
            float mouthEmoSum = effSerious + CurrentPose("mouth_shy") + CurrentPose("mouth_surp") + CurrentPose("mouth_anger");
            float mouthEmoScale = mouthEmoSum > 1f ? 1f / mouthEmoSum : 1f;
            float sibScale = totalOpening > Peak ? Peak / totalOpening : 1f;

            HashSet<SkinnedMeshRenderer> dirtyRenderers = !Application.isPlaying ? new HashSet<SkinnedMeshRenderer>() : null;
            foreach (var binding in bindings)
            {
                string channel = binding.channel;
                float weight = CurrentPose(channel);
                int vowel = Array.IndexOf(Vowels, channel);
                if (vowel >= 0) weight = Mathf.Min(Peak, (speech[vowel] + (isClosedExpression ? 0f : weight * expressionGain)) * sibScale);
                else if (channel.Equals("mouth_open", StringComparison.OrdinalIgnoreCase)) weight = 0f;
                else if (channel == "SA" || channel == "SI" || channel == "SE") weight = isClosedExpression ? 0f : weight * expressionGain * sibScale;
                else if (channel.Equals("mouth_serious", StringComparison.OrdinalIgnoreCase)) weight = effSerious * mouthEmotionGain * mouthEmoScale;
                else if (channel.StartsWith("mouth_", StringComparison.OrdinalIgnoreCase)) weight *= mouthEmotionGain * mouthEmoScale;
                else if (channel.StartsWith("eyebrow_L_", StringComparison.OrdinalIgnoreCase)) weight *= lBrowScale;
                else if (channel.StartsWith("eyebrow_R_", StringComparison.OrdinalIgnoreCase)) weight *= rBrowScale;
                else if (channel == "eye_L_close") weight = lClose;
                else if (channel == "eye_L_smile") weight = lSmile;
                else if (channel == "eye_R_close") weight = rClose;
                else if (channel == "eye_R_smile") weight = rSmile;

                if (binding.part)
                {
                    float w = 100f * Mathf.Clamp01(weight);
                    if (dirtyRenderers != null && Mathf.Abs(binding.part.GetBlendShapeWeight(binding.index) - w) > 1e-3f)
                        dirtyRenderers.Add(binding.part);
                    binding.part.SetBlendShapeWeight(binding.index, w);
                }
            }

            bool open = totalOpening > OpenThreshold;
            if (!gateInitialized || wasOpen != open)
            {
                wasOpen = open; gateInitialized = true;
                foreach (var part in cavity) if (part) part.enabled = open;
            }
            if (dirtyRenderers != null)
            {
                // Unity 6 Edit/BatchMode does not automatically re-skin BlendShape changes before Camera.Render().
                foreach (var smr in dirtyRenderers)
                {
                    if (!smr || !smr.enabled || !smr.gameObject.activeInHierarchy) continue;
                    smr.enabled = false;
                    smr.enabled = true;
                }
            }
        }
    }
}
