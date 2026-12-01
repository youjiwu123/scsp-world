using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Playables;
using static Prism283.GamePack.PrismRuntimeCharacterAssembler;

namespace Prism283.GamePack
{
    public enum PrismMotionMode { Idle, Sit, Photo, Walk, Run, Turn }
    public enum PrismGazeMode { Neutral, Camera, Manual }

    [Serializable]
    public struct PrismEyeExpression
    {
        public float close;
        public float smile;

        public PrismEyeExpression(float close, float smile)
        {
            this.close = close;
            this.smile = smile;
        }
    }

    [Serializable]
    public sealed class PrismPoseAndFaceState
    {
        public PrismMotionMode motion = PrismMotionMode.Idle;
        public string photoPose;
        public string upperPhotoPose;
        public string upperMask;
        public float upperWeight = 1f;
        public float normalizedTime = 0.5f;
        public bool freeze;
        public int expression;
        public Dictionary<string, float> eyebrows;
        public PrismEyeExpression? leftEye;
        public PrismEyeExpression? rightEye;
        public Dictionary<string, float> emotionMouth;
        public bool? closedMouth;
        public float? serious;
        public float[] vowels;
        public PrismGazeMode gaze;
        public float yaw;
        public float pitch;

        internal PrismPoseAndFaceState Copy()
        {
            var copy = (PrismPoseAndFaceState)MemberwiseClone();
            copy.eyebrows = eyebrows == null ? null : new Dictionary<string, float>(eyebrows);
            copy.emotionMouth = emotionMouth == null ? null : new Dictionary<string, float>(emotionMouth);
            copy.vowels = (float[])vowels?.Clone();
            return copy;
        }
    }

    internal sealed class PrismBundleAsset<T> : IDisposable where T : UnityEngine.Object
    {
        readonly PrismBundleVault vault;
        internal string Key { get; }
        internal T Value { get; private set; }

        internal PrismBundleAsset(PrismBundleVault vault, string key, Func<AssetBundle, T> load = null)
        {
            this.vault = vault;
            Key = key;
            var bundle = vault.Acquire(key);
            try
            {
                if (load != null) Value = load(bundle);
                else
                {
                    var assets = bundle.LoadAllAssets<T>();
                    string stem = Path.GetFileNameWithoutExtension(key);
                    // The bundle can uniquely identify an asset with a different internal name.
                    Value = assets.FirstOrDefault(x => x.name.Equals(stem, StringComparison.OrdinalIgnoreCase))
                        ?? (assets.Length == 1 ? assets[0] : null);
                }
                if (!Value) throw new InvalidDataException($"Missing {typeof(T).Name} in {key}");
            }
            catch { vault.Release(key); throw; }
        }

        public void Dispose()
        {
            if (ReferenceEquals(Value, null)) return;
            Value = null;
            vault.Release(Key);
        }
    }

    [DefaultExecutionOrder(1025)]
    public sealed partial class PrismRuntimePoseAndFaceController : MonoBehaviour
    {
        static readonly int IrisUv = Shader.PropertyToID("_IrisUV");
        PrismCatalogStore catalog;
        PrismBundleVault vault;
        CatalogCharacterEntry character;
        PrismExpressionAndMouthDriver face;
        PrismPoseAndFaceState state = new PrismPoseAndFaceState();
        PrismClothAndColliderDriver cloth;
        Animator animator;
        Animator hipsAnimator;
        Transform head;
        string dressModule;
        PlayableGraph graph;
        PlayableGraph skirtGraph;
        AnimationLayerMixerPlayable layers;
        PrismMotionTrack baseTrack, upperTrack;
        PrismBundleAsset<AnimationClip> skirtClip;
        PrismBundleAsset<AvatarMask> mask;
        string requestedBase, requestedUpper;
        Action pendingPose;
        float upperWeight, upperStart, upperTarget, upperElapsed, upperDuration;
        bool skirtSampled;
        int pendingClothResetFrames;
        int pendingClothWarmupSteps = 48;
        int scheduledClothResetFrame = -1;
        (Transform bone, Quaternion rotation)[] eyes = Array.Empty<(Transform, Quaternion)>();
        (Transform bone, Vector3 position, Quaternion rotation)[] skirtPose =
            Array.Empty<(Transform, Vector3, Quaternion)>();
        readonly List<(Renderer renderer, int slot, Material original, Material clone, Vector4 uv)> eyeMaterials =
            new List<(Renderer, int, Material, Material, Vector4)>();

        public Camera Camera { get; set; }
        public string MotionBundle => baseTrack?.Target?.Key;
        public string SkirtBundle => skirtClip?.Key;
        public int AnimatedSkirtBones { get; private set; }
        public int EyeBoneCount => eyes.Length;
        public IReadOnlyList<Material> IrisMaterials => eyeMaterials.Select(e => e.clone).ToArray();
        public float EyeBoneDriftDegrees => eyes.Select(e => Quaternion.Angle(e.bone.localRotation, e.rotation)).DefaultIfEmpty().Max();
        public PrismPoseAndFaceState State
        {
            get
            {
                var copy = state.Copy();
                if (baseTrack?.Target != null) copy.normalizedTime = baseTrack.Target.Normalized;
                return copy;
            }
        }

        internal void Initialize(PrismCatalogStore catalog, PrismBundleVault vault,
            CatalogCharacterEntry character, PrismExpressionAndMouthDriver face)
        {
            this.catalog = catalog;
            this.vault = vault;
            this.character = character;
            this.face = face;
            InitializeVivid();
        }

        public void SetMotion(PrismMotionMode mode, float normalizedTime = 0.5f, bool freeze = false)
        {
            var next = State;
            next.motion = mode;
            next.normalizedTime = normalizedTime;
            next.freeze = freeze;
            if (mode is PrismMotionMode.Idle or PrismMotionMode.Sit)
                EnsurePresetMatchesPosture(mode == PrismMotionMode.Sit);
            if (freeze || mode is not (PrismMotionMode.Idle or PrismMotionMode.Sit))
                HoldAutomaticMotion();
            else
            {
                automaticHeld = false;
                ScheduleAutomatic();
            }
            ApplyPoseState(next);
        }

        public void SetPhotoPose(string pose, float normalizedTime = 0.5f, string overlay = null,
            string avatarMask = null, float upperWeight = 1f)
        {
            var next = State;
            next.motion = PrismMotionMode.Photo;
            next.photoPose = pose;
            next.normalizedTime = normalizedTime;
            next.upperPhotoPose = overlay;
            next.upperMask = avatarMask;
            next.upperWeight = upperWeight;
            next.freeze = false;
            HoldAutomaticMotion();
            ApplyPoseState(next, playPhotoIntro: true);
        }

        public void SetExpression(int expression)
        {
            var next = State;
            next.expression = expression;
            next.eyebrows = null;
            next.leftEye = null;
            next.rightEye = null;
            next.emotionMouth = null;
            next.closedMouth = null;
            next.serious = null;
            next.vowels = null;
            ApplyFaceState(next, manual: true);
        }

        public void SetEyebrows(Dictionary<string, float> values) { var s = State; s.eyebrows = values; ApplyFaceState(s, true); }
        public void SetEye(bool left, float close, float smile)
        {
            var s = State;
            var value = new PrismEyeExpression(close, smile);
            if (left) s.leftEye = value; else s.rightEye = value;
            ApplyFaceState(s, true);
        }
        public void SetEmotionMouth(Dictionary<string, float> values, bool closed, float serious = 0f)
        {
            var s = State;
            s.emotionMouth = values;
            s.closedMouth = closed;
            s.serious = serious;
            ApplyFaceState(s, true);
        }
        public void SetVowels(float a, float i, float u, float e, float o)
        {
            var s = State;
            s.vowels = new[] { a, i, u, e, o };
            ApplyFaceState(s, true);
        }
        public void SetGaze(PrismGazeMode mode, float yaw = 0f, float pitch = 0f)
        {
            var s = State;
            s.gaze = mode;
            s.yaw = yaw;
            s.pitch = pitch;
            if (mode != PrismGazeMode.Camera) ResetGlance();
            ApplyFaceState(s, false);
        }

        void ApplyFaceState(PrismPoseAndFaceState value, bool manual)
        {
            Validate(value);
            state = value;
            ApplyFaceAndGaze();
        }

        public void Apply(PrismPoseAndFaceState value)
        {
            HoldAutomaticMotion();
            ApplyPoseState(value, explicitSample: true);
        }

        void ApplyPoseState(PrismPoseAndFaceState value, bool playPhotoIntro = false, bool explicitSample = false)
        {
            if (!animator) throw new InvalidOperationException("No actor skeleton is bound.");
            using var prepared = Prepare(value, dressModule);
            Bind(prepared, animator.gameObject, head.gameObject, animator.avatar, cloth, false, false,
                true, explicitSample, playPhotoIntro);
            ApplyFaceAndGaze();
        }

        void Validate(PrismPoseAndFaceState value)
        {
            if (!Enum.IsDefined(typeof(PrismMotionMode), value.motion) || !Enum.IsDefined(typeof(PrismGazeMode), value.gaze) ||
                !catalog.Motions.faceBehavioursByChara[character.id.ToString("00")].ContainsKey(value.expression.ToString()) ||
                (value.vowels != null && value.vowels.Length != 5))
                throw new ArgumentException("Invalid motion, expression, or gaze state.");
        }

        internal sealed class Prepared : IDisposable
        {
            internal PrismPoseAndFaceState state;
            internal string dress;
            internal PrismBundleAsset<AnimationClip> main;
            internal PrismBundleAsset<AnimationClip> upper;
            internal PrismBundleAsset<AnimationClip> skirt;
            internal PrismBundleAsset<AvatarMask> mask;
            public void Dispose()
            {
                main?.Dispose();
                upper?.Dispose();
                skirt?.Dispose();
                mask?.Dispose();
            }
        }

        internal Prepared Prepare(PrismPoseAndFaceState value, string dress)
        {
            var next = value?.Copy() ?? throw new ArgumentNullException(nameof(value));
            Validate(next);
            next.normalizedTime = Mathf.Clamp01(next.normalizedTime);
            next.upperWeight = Mathf.Clamp01(next.upperWeight);

            var motions = catalog.Motions.freeRoamClips;
            string type = character.motionType.ToString("00");
            string skirt = null;
            if (next.motion == PrismMotionMode.Sit)
            {
                string id = dress.Split('_').ElementAtOrDefault(2);
                if (id?.Length == 4 && catalog.Motions.admotSitwaitByDressId.TryGetValue(id, out var admot))
                    skirt = admot.bundle;
            }
            string main = next.motion switch
            {
                PrismMotionMode.Photo => ResolvePhoto(next.photoPose),
                PrismMotionMode.Sit => (skirt == null && !next.freeze ? ResolvePresetBaseIdleKey(true) : null) ?? motions.sitwaitByMotionType[type],
                PrismMotionMode.Walk => motions.walkByMotionType[type],
                PrismMotionMode.Run => motions.runByMotionType[type],
                PrismMotionMode.Turn => motions.turnByMotionType[type],
                _ => (!next.freeze ? ResolvePresetBaseIdleKey(false) : null) ?? motions.waitByMotionType[type]
            };
            string upper = next.motion == PrismMotionMode.Photo && !string.IsNullOrEmpty(next.upperPhotoPose)
                ? ResolvePhoto(next.upperPhotoPose) : null;
            string maskKey = upper != null ? catalog.Motions.officialMasks[next.upperMask ?? "upperbody"] : null;
            var prepared = new Prepared { state = next, dress = dress };
            try
            {
                prepared.main = new PrismBundleAsset<AnimationClip>(vault, main);
                if (upper != null) prepared.upper = new PrismBundleAsset<AnimationClip>(vault, upper);
                if (maskKey != null) prepared.mask = new PrismBundleAsset<AvatarMask>(vault, maskKey);
                if (skirt != null && skirt != skirtClip?.Key) prepared.skirt = new PrismBundleAsset<AnimationClip>(vault, skirt);
                return prepared;
            }
            catch { prepared.Dispose(); throw; }
        }

        string ResolvePhoto(string key)
        {
            if (key != null)
            {
                string poseGroup = int.TryParse(key, out int poseId) && poseId >= 100
                    ? "00" : character.motionType.ToString("00");
                if (catalog.Motions.officialPhotoPoses.TryGetValue(poseGroup, out var poses) &&
                    poses.TryGetValue(key, out var bundle)) return bundle;
                var clip = catalog.Motions.allMotpClips.FirstOrDefault(m => m.bundle == key || m.clipName == key);
                if (clip != null) return clip.bundle;
            }
            throw new KeyNotFoundException("Photo pose " + key);
        }

        internal void Bind(Prepared prepared, GameObject body, GameObject head, Avatar avatar,
            PrismClothAndColliderDriver cloth, bool bodyChanged, bool clothChanged = false,
            bool applyMotion = true, bool explicitSample = false, bool playPhotoIntro = false)
        {
            var next = prepared.state;
            bool wasSeated = state.motion == PrismMotionMode.Sit;
            bool seated = next.motion == PrismMotionMode.Sit;
            bool rebuild = bodyChanged || !graph.IsValid();
            bool seek = explicitSample && next.freeze;
            bool skirtActive = seated && (prepared.skirt != null ||
                (prepared.dress == dressModule && skirtClip != null));
            bool resample = rebuild || prepared.skirt != null || seek;

            if (rebuild)
            {
                DetachSkeleton();
                animator = body.GetComponent<Animator>();
                if (!animator) animator = body.AddComponent<Animator>();
                animator.enabled = true;
                animator.avatar = avatar;
                animator.applyRootMotion = false;
                animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;
                eyes = body.GetComponentsInChildren<Transform>(true).Concat(head.GetComponentsInChildren<Transform>(true))
                    .Where(t => t.name.Equals("EYE_L", StringComparison.OrdinalIgnoreCase) ||
                        t.name.Equals("EYE_R", StringComparison.OrdinalIgnoreCase))
                    .Select(t => (t, t.localRotation)).ToArray();
                graph = PlayableGraph.Create("PRISM Actor Motion");
                graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                layers = AnimationLayerMixerPlayable.Create(graph, 2);
                baseTrack = new PrismMotionTrack(graph);
                upperTrack = new PrismMotionTrack(graph);
                graph.Connect(baseTrack.Mixer, 0, layers, 0);
                graph.Connect(upperTrack.Mixer, 0, layers, 1);
                layers.SetInputWeight(0, 1f);
                layers.SetInputWeight(1, 0f);
                AnimationPlayableOutput.Create(graph, "Actor", animator).SetSourcePlayable(layers);
                graph.Play();
            }

            if (prepared.skirt != null || !skirtActive)
            {
                skirtClip?.Dispose();
                skirtClip = prepared.skirt;
                prepared.skirt = null;
            }
            if (resample || !skirtActive)
            {
                skirtSampled = false;
                AnimatedSkirtBones = 0;
                skirtPose = Array.Empty<(Transform, Vector3, Quaternion)>();
            }

            state = next;
            dressModule = prepared.dress;
            this.cloth = cloth;
            this.head = head.transform;
            cloth.SetSkirtGroupsMuted(skirtClip != null);
            if (rebuild || applyMotion)
            {
                var main = prepared.main.Key;
                requestedBase = main;
                requestedUpper = prepared.upper?.Key;
                string maskKey = prepared.mask?.Key;
                float weight = next.upperWeight;
                float sample = next.normalizedTime;
                bool freeze = next.freeze;
                string intro = playPhotoIntro && !freeze ? ResolvePhotoIntro(main) : null;
                bool placementChange = wasSeated != seated;
                bool instant = rebuild || seek || freeze || placementChange;
                void ApplyTracks()
                {
                    EndSequence(false);
                    float duration = instant ? 0f : 0.4f;
                    if (intro != null)
                        BeginPhoto(intro, main, duration);
                    else if (baseTrack.Target?.Key != main || instant || !IsLooping(main))
                        baseTrack.Play(LoadClip(main), IsLooping(main), sample, duration);
                    ApplyLegacyOverlay(requestedUpper, maskKey, weight, sample, duration);
                }
                if (!instant && (baseTrack.IsBlending || upperTrack.IsBlending))
                    pendingPose = ApplyTracks;
                else
                {
                    pendingPose = null;
                    ApplyTracks();
                }
            }
            if (eyeMaterials.Count == 0) AttachGaze(head);
            if (!state.freeze || rebuild || seek || wasSeated != seated || clothChanged)
                EvaluateMotion(0f);
            if (rebuild || wasSeated != seated || clothChanged)
                RequestClothWarmup(1, 48);
            SyncFreeze(forceClothResync: rebuild || clothChanged);
        }

        static bool IsLooping(string key)
        {
            string name = Path.GetFileNameWithoutExtension(key);
            return name.EndsWith("_lp", StringComparison.OrdinalIgnoreCase) ||
                name.EndsWith("_loop", StringComparison.OrdinalIgnoreCase);
        }

        string ResolvePhotoIntro(string main)
        {
            if (!IsLooping(main)) return null;
            string stem = Path.GetFileNameWithoutExtension(main);
            int suffix = stem.LastIndexOf('_');
            var entry = catalog.Motions.allMotpClips.FirstOrDefault(m => m.clipName == stem.Substring(0, suffix) + "_in");
            return entry?.bundle;
        }

        PrismBundleAsset<AnimationClip> LoadClip(string key) => new PrismBundleAsset<AnimationClip>(vault, key);

        public void RequestClothWarmup(int delayFrames = 1, int warmupSteps = 48)
        {
            pendingClothResetFrames = Mathf.Max(1, delayFrames);
            pendingClothWarmupSteps = Mathf.Clamp(warmupSteps, 12, 96);
            scheduledClothResetFrame = Time.frameCount;
        }

        void Update()
        {
            if (!graph.IsValid() || state.freeze) return;
            float dt = Mathf.Min(Time.deltaTime, 1f / 24f);
            EvaluateMotion(dt);
        }

        void LateUpdate()
        {
            if (pendingClothResetFrames > 0 && Time.frameCount > scheduledClothResetFrame)
            {
                pendingClothResetFrames--;
                var fixedRunner = cloth ? cloth.GetComponent<PrismFixedStepClothRunner>() : null;
                if (pendingClothResetFrames == 0 && cloth && (cloth.enabled || (fixedRunner && fixedRunner.enabled)))
                {
                    if (state.freeze && freezeCaptured) return;
                    bool enabled = cloth.enableSimulation;
                    cloth.enableSimulation = state.freeze ? simulateBeforeFreeze : enabled;
                    try { cloth.ResetToRestAndWarmup(pendingClothWarmupSteps); }
                    finally { cloth.enableSimulation = enabled; }
                    if (fixedRunner) fixedRunner.NotifyWarmupCompleted();
                    if (state.freeze) freezeCaptured = true;
                }
            }
            if (graph.IsValid()) ApplyGaze();
        }

        void EvaluateMotion(float dt)
        {
            baseTrack.Tick(dt);
            upperTrack.Tick(dt);
            TickUpperWeight(dt);
            if (dt > 0f)
            {
                if (pendingPose != null && !baseTrack.IsBlending && !upperTrack.IsBlending)
                {
                    var apply = pendingPose;
                    pendingPose = null;
                    apply();
                }
                else if (pendingPose == null)
                    TickSequence(dt);
                TickVivid(dt);
            }
            graph.Evaluate(0f);
            if (skirtClip != null)
            {
                if (!skirtSampled) SampleSkirt();
                foreach (var (bone, position, rotation) in skirtPose)
                    bone.SetLocalPositionAndRotation(position, rotation);
            }
            foreach (var (bone, rotation) in eyes) bone.localRotation = rotation;
            if (state.freeze && face) face.ApplyTwistBones();
        }

        void SampleSkirt()
        {
            var hips = animator.GetBoneTransform(HumanBodyBones.Hips);
            var transforms = hips.GetComponentsInChildren<Transform>(true);
            var before = transforms.Select(t => (t, t.localPosition, t.localRotation, t.localScale)).ToArray();
            if (!hipsAnimator)
            {
                hipsAnimator = hips.GetComponent<Animator>();
                if (!hipsAnimator) hipsAnimator = hips.gameObject.AddComponent<Animator>();
            }
            bool wasEnabled = animator.enabled;
            animator.enabled = false;
            hipsAnimator.enabled = true;
            skirtGraph = PlayableGraph.Create("PRISM Hips Skirt Overlay");
            try
            {
                skirtGraph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                var clip = AnimationClipPlayable.Create(skirtGraph, skirtClip.Value);
                clip.SetTime(state.normalizedTime * skirtClip.Value.length);
                AnimationPlayableOutput.Create(skirtGraph, "Skirt", hipsAnimator).SetSourcePlayable(clip);
                skirtGraph.Evaluate(0f);
                skirtPose = before.Where(t => t.t.name.StartsWith("Skirt_", StringComparison.OrdinalIgnoreCase))
                    .Select(t => (t.t, t.t.localPosition, t.t.localRotation)).ToArray();
                AnimatedSkirtBones = before.Count(t => t.t.name.StartsWith("Skirt_", StringComparison.OrdinalIgnoreCase) &&
                    (Quaternion.Angle(t.localRotation, t.t.localRotation) > 0.1f ||
                    Vector3.Distance(t.localPosition, t.t.localPosition) > 0.0001f));
            }
            finally
            {
                foreach (var (bone, position, rotation, scale) in before)
                {
                    bone.SetLocalPositionAndRotation(position, rotation);
                    bone.localScale = scale;
                }
                skirtGraph.Destroy();
                hipsAnimator.enabled = false;
                animator.enabled = wasEnabled;
                skirtSampled = true;
            }
        }

        internal void DetachSkeleton()
        {
            EndSequence(false);
            pendingPose = null;
            baseTrack?.Dispose();
            upperTrack?.Dispose();
            baseTrack = upperTrack = null;
            mask?.Dispose();
            mask = null;
            upperWeight = upperStart = upperTarget = upperElapsed = upperDuration = 0f;
            if (graph.IsValid()) graph.Destroy();
            if (skirtGraph.IsValid()) skirtGraph.Destroy();
            animator = null;
            hipsAnimator = null;
            eyes = Array.Empty<(Transform, Quaternion)>();
        }

        void AttachGaze(GameObject headModule)
        {
            foreach (var renderer in headModule.GetComponentsInChildren<Renderer>(true))
            {
                if (!renderer.name.Equals("eyesclera_L", StringComparison.OrdinalIgnoreCase) &&
                    !renderer.name.Equals("eyesclera_R", StringComparison.OrdinalIgnoreCase)) continue;
                var materials = renderer.sharedMaterials;
                for (int i = 0; i < materials.Length; i++)
                {
                    var original = materials[i];
                    if (!original || !original.HasProperty(IrisUv)) continue;
                    var clone = new Material(original) { name = original.name + "_GamePackGaze" };
                    eyeMaterials.Add((renderer, i, original, clone, original.GetVector(IrisUv)));
                    materials[i] = clone;
                }
                renderer.sharedMaterials = materials;
            }
        }

        internal void DetachGaze()
        {
            foreach (var eye in eyeMaterials)
            {
                if (eye.renderer)
                {
                    var materials = eye.renderer.sharedMaterials;
                    if (eye.slot < materials.Length && materials[eye.slot] == eye.clone)
                    {
                        materials[eye.slot] = eye.original;
                        eye.renderer.sharedMaterials = materials;
                    }
                }
                DestroyRuntimeObject(eye.clone);
            }
            eyeMaterials.Clear();
        }

        internal void ApplyFaceAndGaze()
        {
            var preset = catalog.Motions.faceBehavioursByChara[character.id.ToString("00")][state.expression.ToString()];
            float Read(string key) => preset.TryGetValue(key, out float value) ? value : 0f;
            var brows = new Dictionary<string, float>();
            if (Read("enableEyeBlow") > 0f)
                foreach (string side in new[] { "L", "R" })
                    foreach (string shape in new[] { "Serious", "Sad", "Unique", "Up", "Down" })
                        brows["eyebrow_" + side + "_" + shape.ToLowerInvariant()] = Read("eyeBlow" + shape + side);

            var left = state.leftEye ?? (Read("enableEye") > 0f
                ? new PrismEyeExpression(Read("eyeCloseL"), Read("eyeSmileL")) : default);
            var right = state.rightEye ?? (Read("enableEye") > 0f
                ? new PrismEyeExpression(Read("eyeCloseR"), Read("eyeSmileR")) : default);
            var emotion = new Dictionary<string, float>();
            bool mouthOn = Read("enableMouth") > 0f;
            if (mouthOn)
            {
                foreach (var key in new[] { "Shy", "Surp", "Anger" }) emotion["mouth_" + key.ToLowerInvariant()] = Read("mouth" + key);
                foreach (var key in new[] { "SI", "SE" }) emotion[key] = Read("mouth" + key);
            }
            var vowels = state.vowels ?? (mouthOn
                ? new[] { Read("mouthA"), Read("mouthI"), Read("mouthU"), Read("mouthE"), Read("mouthO") }
                : new float[5]);
            face.SetExpression(null, false);
            face.SetEyebrowChannel(state.eyebrows ?? brows);
            face.SetEyeChannel(true, left.close, left.smile);
            face.SetEyeChannel(false, right.close, right.smile);
            face.SetEmotionMouthChannel(state.emotionMouth ?? emotion, state.closedMouth ?? false,
                state.serious ?? (mouthOn ? Read("mouthSerious") : 0f));
            face.SetVowels(vowels[0], vowels[1], vowels[2], vowels[3], vowels[4]);
            bool manualEyesClosed = left.close > 0.25f || right.close > 0.25f ||
                left.smile > 0.25f || right.smile > 0.25f;
            SyncAutoBlinkYield(manualEyesClosed);
            if (state.freeze) face.StepDriver(0f);
            ApplyGaze();
        }

        void ApplyGaze()
        {
            float yaw = 0f, pitch = 0f;
            float effGlance = state.freeze ? 0f : glanceOffset;
            bool hasSitRule = TryResolveSitGazeAngles(out float sitYaw, out float sitPitch);
            if (state.gaze == PrismGazeMode.Manual) { yaw = state.yaw; pitch = state.pitch; }
            else if (state.gaze == PrismGazeMode.Neutral && hasSitRule)
            {
                yaw = sitYaw + (VividEnabled ? effGlance * 0.5f : 0f);
                pitch = sitPitch;
            }
            if (state.gaze == PrismGazeMode.Camera)
            {
                var camera = Camera ? Camera : UnityEngine.Camera.main;
                if (camera && face.head)
                {
                    Vector3 center = eyes.Length > 0
                        ? eyes.Aggregate(Vector3.zero, (sum, e) => sum + e.bone.position) / eyes.Length
                        : face.head.position;
                    var forward = face.head.TransformDirection(face.headLocalForward);
                    var frame = Quaternion.LookRotation(forward, transform.up);
                    Vector3 dir = Quaternion.Inverse(frame) * (camera.transform.position - center);
                    yaw = Mathf.Atan2(dir.x, dir.z) * Mathf.Rad2Deg;
                    pitch = -Mathf.Atan2(dir.y, new Vector2(dir.x, dir.z).magnitude) * Mathf.Rad2Deg;
                }
            }
            if (VividEnabled && state.gaze == PrismGazeMode.Camera)
                yaw = Mathf.Clamp(yaw, -12f, 12f) + effGlance;
            float u = Mathf.Clamp(yaw * 0.00625f, -0.075f, 0.075f);
            float v = Mathf.Clamp(pitch * 0.00643f, -0.045f, 0.045f);
            foreach (var eye in eyeMaterials) eye.clone.SetVector(IrisUv, eye.uv + new Vector4(u, v, u, v));
        }

        internal void Release()
        {
            DetachSkeleton();
            DetachGaze();
            skirtClip?.Dispose();
            skirtClip = null;
        }

        void OnDestroy() => Release();
    }
}
