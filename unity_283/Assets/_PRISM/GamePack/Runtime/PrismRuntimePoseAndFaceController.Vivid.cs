using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.Playables;

namespace Prism283.GamePack
{
    public sealed partial class PrismRuntimePoseAndFaceController
    {
        enum MotionPhase { In, Loop, Out, OneShot, Returning }

        sealed class MotionSequence : IDisposable
        {
            internal string FamilyId;
            internal PrismVividVariant Variant;
            internal PrismMotionTrack Track;
            internal MotionPhase Phase;
            internal readonly List<PrismBundleAsset<AnimationClip>> Leases = new List<PrismBundleAsset<AnimationClip>>();
            internal bool Automatic, Photo, Slow, Upper;
            internal float Hold;
            internal Action Completion;

            public void Dispose()
            {
                foreach (var lease in Leases) lease.Dispose();
                Leases.Clear();
            }
        }

        MotionSequence sequence;
        System.Random vividRandom;
        PrismVividPreset activePreset;
        int blinkSeed = 283;
        bool autoBlinkPreferred = true;
        bool autoBlinkYielded;
        bool automaticHeld;
        bool dressReactionFlip;
        float cooldown, glanceTimer, glanceAge, glanceDirection, glanceOffset;
        bool freezeApplied, freezeCaptured, simulateBeforeFreeze;

        public bool IsFrozen => state.freeze;
        public bool IsSeated => state.motion == PrismMotionMode.Sit;
        public bool VividEnabled { get; private set; }
        public string VividPresetId => activePreset?.id;
        public PrismVividPreset ActiveVividPreset => activePreset;
        public bool DressReactionEnabled { get; set; } = true;
        public string LastDressReactionFamily { get; private set; }
        public int DressReactionCount { get; private set; }
        public int ActiveCharacterSlot => face ? face.CharacterSlot : -1;
        public bool AutoBlinkYielded => autoBlinkYielded;
        public bool AutoBlinkRunning => face && face.enabled && !state.freeze && autoBlinkPreferred && !autoBlinkYielded;
        public float AutoBlinkWeight => face ? face.CurrentAutoBlinkWeight : 0f;
        public float MicroGlanceDegrees => glanceOffset;
        public bool IsInteracting => sequence != null && !sequence.Photo;
        public string ActiveInteractionFamilyId => sequence != null && !sequence.Photo ? sequence.FamilyId : null;
        public string ActiveInteractionPlayMode => sequence?.Variant?.playMode;
        public string InteractionPhase => sequence?.Phase.ToString();
        public string UpperMotionBundle => upperTrack?.Target?.Key;
        public float UpperLayerWeight => upperWeight;
        public float BaseBlendWeight => baseTrack?.IncomingWeight ?? 1f;
        public string ActiveSitGazeTarget { get; private set; }

        void InitializeVivid()
        {
            blinkSeed = 283 + character.id * 101;
            vividRandom = new System.Random(blinkSeed);
            autoBlinkPreferred = true;
            autoBlinkYielded = false;
            face.ConfigureAutoBlink(true, blinkSeed);
            activePreset = catalog.Vivid.GetDefaultPreset(IsSeated);
            ResetGlance();
        }

        void SyncAutoBlinkState()
        {
            if (!face) return;
            face.ConfigureAutoBlink(!state.freeze && autoBlinkPreferred && !autoBlinkYielded, blinkSeed);
        }

        void SyncAutoBlinkYield(bool manualEyesClosed)
        {
            if (!face) return;
            if (manualEyesClosed == autoBlinkYielded) return;
            autoBlinkYielded = manualEyesClosed;
            SyncAutoBlinkState();
        }

        public void SetAutoBlinkEnabled(bool enabled)
        {
            autoBlinkPreferred = enabled;
            SyncAutoBlinkState();
        }

        public bool ConfigureVivid(bool enabled, string presetId = null)
        {
            bool seated = IsSeated;
            PrismVividPreset chosen = null;
            bool accepted = true;

            if (!string.IsNullOrEmpty(presetId))
            {
                var requested = catalog.Vivid.FindPreset(presetId);
                if (requested != null && requested.IsSeatedPosture == seated)
                    chosen = requested;
                else
                    accepted = false;
            }

            if (chosen == null)
            {
                if (activePreset != null && activePreset.IsSeatedPosture == seated)
                    chosen = activePreset;
                else
                    chosen = catalog.Vivid.GetDefaultPreset(seated);
            }

            bool presetChanged = activePreset?.id != chosen?.id;
            activePreset = chosen;
            VividEnabled = enabled;
            automaticHeld = false;
            ScheduleAutomatic();

            if (!enabled)
            {
                ResetGlance();
                if (sequence?.Automatic == true) StopInteraction();
            }
            else if (presetChanged && !state.freeze && sequence == null && baseTrack != null &&
                     state.motion == PrismMotionMode.Idle)
            {
                TransitionBaseToHub(0.45f);
            }

            return accepted;
        }

        void EnsurePresetMatchesPosture(bool seated)
        {
            if (activePreset == null || activePreset.IsSeatedPosture != seated)
                activePreset = catalog.Vivid.GetDefaultPreset(seated);
        }

        void TransitionBaseToHub(float duration)
        {
            if (baseTrack == null || state.freeze || state.motion is not (PrismMotionMode.Idle or PrismMotionMode.Sit))
                return;
            string hub = HubKey();
            if (string.IsNullOrEmpty(hub) || baseTrack.Target?.Key == hub) return;
            if (vault.ResolveBundlePath(hub, out _) == null) return;

            void ApplyHub()
            {
                if (sequence != null || state.freeze) return;
                requestedBase = hub;
                baseTrack.Play(LoadClip(hub), true, 0f, duration);
            }

            if (baseTrack.IsBlending) pendingPose = ApplyHub;
            else ApplyHub();
        }

        public void SetFrozen(bool frozen)
        {
            if (state.freeze == frozen) return;
            state.freeze = frozen;
            if (frozen) HoldAutomaticMotion();
            else if (state.motion is PrismMotionMode.Idle or PrismMotionMode.Sit)
            {
                automaticHeld = false;
                ScheduleAutomatic();
            }
            SyncFreeze();
        }

        void SyncFreeze(bool forceClothResync = false)
        {
            if (state.freeze == freezeApplied)
            {
                if (forceClothResync && state.freeze)
                {
                    if (cloth)
                    {
                        simulateBeforeFreeze = cloth.enableSimulation || simulateBeforeFreeze;
                        cloth.enableSimulation = false;
                    }
                    freezeCaptured = false;
                }
                return;
            }
            freezeApplied = state.freeze;
            if (freezeApplied)
            {
                simulateBeforeFreeze = cloth && cloth.enableSimulation;
                if (cloth) cloth.enableSimulation = false;
                // Keep face (AngelRingUpdater) enabled so Angel Ring, PRISM self-shadow,
                // Bokeh auto-focus, outline scaling, and HairZBias remain active while frozen.
                SyncAutoBlinkState();
                freezeCaptured = pendingClothResetFrames == 0;
            }
            else
            {
                if (cloth) cloth.enableSimulation = simulateBeforeFreeze;
                SyncAutoBlinkState();
                freezeCaptured = false;
            }
        }

        public bool TryPlayInteraction(string familyId, float? holdSeconds = null, bool continuous = false)
        {
            HoldAutomaticMotion();
            return TryStartFamily(catalog.Vivid.Find(familyId), false, holdSeconds, continuous);
        }

        public void StopInteraction()
        {
            if (!IsInteracting) return;
            if (baseTrack.IsBlending || upperTrack.IsBlending)
            {
                pendingPose = StopInteraction;
                return;
            }
            if (sequence.Phase == MotionPhase.Returning) return;
            if (!sequence.Automatic && sequence.Phase == MotionPhase.Loop && !string.IsNullOrEmpty(sequence.Variant.exit))
                StartExit(sequence);
            else
                ReturnToHub(sequence, 0.55f);
        }

        public bool PlayDressReaction(string explicitFamilyId = null)
        {
            if (!DressReactionEnabled || state.freeze || state.motion != PrismMotionMode.Idle) return false;
            PrismVividFamily family = null;
            if (!string.IsNullOrEmpty(explicitFamilyId))
            {
                family = catalog.Vivid.Find(explicitFamilyId);
            }
            else
            {
                string primary = dressReactionFlip ? "dress_b" : "dress_a";
                string fallback = dressReactionFlip ? "dress_a" : "dress_b";
                dressReactionFlip = !dressReactionFlip;
                family = catalog.Vivid.Find(primary);
                if (family?.ForType(character.motionType) == null)
                    family = catalog.Vivid.Find(fallback);
            }

            if (family == null) return false;
            // Dress reactions do not permanently hold automatic vivid motion.
            bool started = TryStartFamily(family, automatic: false, holdSeconds: null, continuous: false);
            if (started)
            {
                LastDressReactionFamily = family.id;
                DressReactionCount++;
            }
            return started;
        }

        internal bool TryStandUp(Action completion, bool alternate = false)
        {
            if (state.freeze || state.motion != PrismMotionMode.Sit) return false;
            var family = catalog.Vivid.Find(alternate ? "standup_b" : "standup_a");
            if (family?.ForType(character.motionType) == null) family = catalog.Vivid.Find("standup_a");
            HoldAutomaticMotion();
            return TryStartFamily(family, false, null, false, completion, standingUp: true);
        }

        internal void SelectAnchorMotion(bool seated)
        {
            EnsurePresetMatchesPosture(seated);
            var next = State;
            next.motion = seated ? PrismMotionMode.Sit : PrismMotionMode.Idle;
            next.freeze = false;
            next.normalizedTime = 0.5f;
            ApplyPoseState(next);
            automaticHeld = false;
            ScheduleAutomatic();
        }

        bool TryStartFamily(PrismVividFamily family, bool automatic, float? holdSeconds, bool continuous,
            Action completion = null, bool standingUp = false)
        {
            if (state.freeze || baseTrack == null || family == null) return false;
            bool seated = state.motion == PrismMotionMode.Sit;
            bool overlay = seated && !standingUp;
            if (overlay && !family.allowSeatedOverlay) return false;
            if (!seated && !standingUp && family.IsSeatedPosture) return false;
            if (!standingUp && string.Equals(family.category, "transition", StringComparison.OrdinalIgnoreCase)) return false;

            var variant = family.ForType(character.motionType);
            if (variant == null || !variant.IsPlayable || variant.Bundles().Any(k => vault.ResolveBundlePath(k, out _) == null))
                return false;

            string maskKey = null;
            if (overlay && !catalog.Motions.officialMasks.TryGetValue(family.mask ?? "upperbody", out maskKey))
                return false;

            void Start()
            {
                if (state.freeze || baseTrack == null) return;
                if (overlay && upperWeight > 0f && mask?.Key != maskKey)
                {
                    FadeUpper(0f, 0.35f);
                    pendingPose = Start;
                    return;
                }

                var track = overlay ? upperTrack : baseTrack;
                float defaultHold = variant.playMode == "pure_loop"
                    ? Mathf.Max(1.6f, family.holdSeconds)
                    : Mathf.Max(0.25f, family.holdSeconds);
                var next = new MotionSequence
                {
                    FamilyId = family.id,
                    Variant = variant,
                    Automatic = automatic,
                    Upper = overlay,
                    Track = track,
                    Slow = family.slowBlend,
                    Completion = completion,
                    Hold = continuous ? float.PositiveInfinity : Mathf.Max(0.2f, holdSeconds ?? defaultHold)
                };
                try
                {
                    foreach (string k in variant.Bundles().Distinct()) next.Leases.Add(LoadClip(k));
                    if (overlay) SetMask(maskKey);
                }
                catch (Exception ex) when (ex is IOException || ex is InvalidOperationException)
                {
                    next.Dispose();
                    Debug.LogWarning("Vivid motion skipped: " + ex.Message);
                    return;
                }
                EndSequence(false);
                sequence = next;
                if (standingUp)
                {
                    EnsurePresetMatchesPosture(false);
                    state.motion = PrismMotionMode.Idle;
                    requestedBase = HubKey();
                    skirtClip?.Dispose();
                    skirtClip = null;
                    AnimatedSkirtBones = 0;
                    cloth.SetSkirtGroupsMuted(false);
                    RequestClothWarmup();
                }
                else if (!overlay)
                {
                    state.motion = PrismMotionMode.Idle;
                    requestedBase = HubKey();
                }
                if (!overlay) FadeUpper(0f, 0.35f);

                float fade = next.Slow ? 0.55f : 0.35f;
                switch (variant.playMode)
                {
                    case "in_lp_out":
                    case "in_lp_blendout":
                        PlayPhase(next, MotionPhase.In, variant.entry, false, fade);
                        break;
                    case "oneshot_blendout":
                        PlayPhase(next, MotionPhase.OneShot, variant.oneshot, false, fade);
                        break;
                    default:
                        PlayPhase(next, MotionPhase.Loop, variant.lp, true, fade);
                        break;
                }
                if (overlay) FadeUpper(1f, fade);
            }

            if (baseTrack.IsBlending || upperTrack.IsBlending || pendingPose != null)
                pendingPose = Start;
            else
                Start();
            return true;
        }

        void BeginPhoto(string intro, string loop, float fade)
        {
            var next = new MotionSequence
            {
                FamilyId = "photo_intro",
                Track = baseTrack,
                Photo = true,
                Hold = float.PositiveInfinity,
                Variant = new PrismVividVariant { entry = intro, lp = loop, playMode = "in_lp_blendout" }
            };
            try
            {
                next.Leases.Add(LoadClip(intro));
                next.Leases.Add(LoadClip(loop));
                PlayPhase(next, MotionPhase.In, intro, false, fade);
                sequence = next;
            }
            catch
            {
                next.Dispose();
                throw;
            }
        }

        void PlayPhase(MotionSequence motion, MotionPhase phase, string key, bool loop, float duration)
        {
            var asset = LoadClip(key);
            // Keep very short clips visible before blending into the next phase.
            float blend = loop ? duration : Mathf.Min(duration, Mathf.Max(0.04f, asset.Value.length * 0.65f));
            if (duration == 0f) blend = 0f;
            motion.Track.Play(asset, loop, 0f, blend);
            motion.Phase = phase;
        }

        void TickSequence(float dt)
        {
            var motion = sequence;
            if (motion == null || motion.Track.IsBlending) return;
            var clip = motion.Track.Target;
            if (clip == null)
            {
                EndSequence(true);
                return;
            }
            switch (motion.Phase)
            {
                case MotionPhase.In:
                {
                    float lead = Mathf.Min(0.12f, (float)clip.Length * 0.25f);
                    if (clip.elapsed >= Math.Max(0.0, clip.Length - lead))
                    {
                        PlayPhase(motion, MotionPhase.Loop, motion.Variant.lp, true, Mathf.Max(0.08f, lead));
                        if (motion.Photo) EndSequence(false);
                    }
                    break;
                }
                case MotionPhase.Loop when !motion.Photo && clip.elapsed >= motion.Hold:
                    if (motion.Variant.playMode == "in_lp_out" && !string.IsNullOrEmpty(motion.Variant.exit))
                        StartExit(motion);
                    else
                        ReturnToHub(motion, motion.Slow ? 0.65f : 0.55f);
                    break;
                case MotionPhase.OneShot:
                {
                    if (!string.IsNullOrEmpty(motion.Variant.exit))
                    {
                        float lead = Mathf.Min(0.12f, (float)clip.Length * 0.2f);
                        if (clip.elapsed >= Math.Max(0.0, clip.Length - lead))
                            StartExit(motion);
                    }
                    else
                    {
                        float blendOut = Mathf.Min(0.35f, Mathf.Max(0.12f, (float)clip.Length * 0.35f));
                        if (clip.elapsed >= Math.Max(0.0, clip.Length - blendOut))
                            ReturnToHub(motion, blendOut);
                    }
                    break;
                }
                case MotionPhase.Out:
                {
                    float blendOut = Mathf.Min(motion.Slow ? 0.45f : 0.32f, Mathf.Max(0.12f, (float)clip.Length * 0.35f));
                    if (clip.elapsed >= Math.Max(0.0, clip.Length - blendOut))
                        ReturnToHub(motion, blendOut);
                    break;
                }
                case MotionPhase.Returning when !motion.Upper || upperWeight <= 0f:
                    EndSequence(true);
                    break;
            }
        }

        void StartExit(MotionSequence motion) => PlayPhase(motion, MotionPhase.Out, motion.Variant.exit, false, 0.12f);

        void ReturnToHub(MotionSequence motion, float duration)
        {
            motion.Phase = MotionPhase.Returning;
            if (motion.Upper)
            {
                FadeUpper(0f, duration);
            }
            else
            {
                string key = HubKey();
                requestedBase = key;
                baseTrack.Play(LoadClip(key), true, 0f, duration);
            }
        }

        string ResolvePresetBaseIdleKey(bool seated)
        {
            if (!VividEnabled || activePreset == null || activePreset.IsSeatedPosture != seated)
                return null;
            if (string.IsNullOrWhiteSpace(activePreset.baseIdleLoop))
                return null;
            // When seated with a dress-specific admot skirt fold, preserve character sitwait matching admot.
            if (seated && skirtClip != null)
                return null;
            var fam = catalog.Vivid.Find(activePreset.baseIdleLoop);
            var variant = fam?.ForType(character.motionType);
            if (variant == null || string.IsNullOrEmpty(variant.lp)) return null;
            return vault.ResolveBundlePath(variant.lp, out _) != null ? variant.lp : null;
        }

        string HubKey()
        {
            bool seated = state.motion == PrismMotionMode.Sit;
            string presetIdle = ResolvePresetBaseIdleKey(seated);
            if (!string.IsNullOrEmpty(presetIdle)) return presetIdle;
            string type = character.motionType.ToString("00");
            return seated
                ? catalog.Motions.freeRoamClips.sitwaitByMotionType[type]
                : catalog.Motions.freeRoamClips.waitByMotionType[type];
        }

        void EndSequence(bool complete)
        {
            var previous = sequence;
            if (previous == null) return;
            sequence = null;
            previous.Dispose();
            if (complete)
            {
                ScheduleAutomatic();
                previous.Completion?.Invoke();
            }
        }

        void SetMask(string key)
        {
            if (mask?.Key == key) return;
            var next = new PrismBundleAsset<AvatarMask>(vault, key);
            layers.SetLayerMaskFromAvatarMask(1, next.Value);
            layers.SetLayerAdditive(1, false);
            mask?.Dispose();
            mask = next;
        }

        void ApplyLegacyOverlay(string key, string maskKey, float weight, float normalized, float duration)
        {
            if (key == null)
            {
                FadeUpper(0f, duration);
                return;
            }
            if (upperWeight > 0f && mask?.Key != maskKey && duration > 0f)
            {
                FadeUpper(0f, duration);
                pendingPose = () => ApplyLegacyOverlay(key, maskKey, weight, normalized, duration);
                return;
            }
            SetMask(maskKey);
            if (upperTrack.Target?.Key != key || duration == 0f)
                upperTrack.Play(LoadClip(key), false, normalized, duration, fixedSample: true);
            FadeUpper(weight, duration);
        }

        void FadeUpper(float weight, float duration)
        {
            upperStart = upperWeight;
            upperTarget = weight;
            upperElapsed = 0f;
            upperDuration = duration;
            TickUpperWeight(0f);
        }

        void TickUpperWeight(float dt)
        {
            upperElapsed += dt;
            upperWeight = upperDuration <= 0f ? upperTarget :
                Mathf.SmoothStep(upperStart, upperTarget, Mathf.Clamp01(upperElapsed / upperDuration));
            layers.SetInputWeight(1, upperWeight);
            if (upperWeight <= 0f && upperTarget <= 0f)
            {
                upperTrack.Clear();
                mask?.Dispose();
                mask = null;
            }
        }

        void HoldAutomaticMotion() => automaticHeld = true;

        float RandomBetween(float min, float max) => min + (float)vividRandom.NextDouble() * (max - min);

        void ScheduleAutomatic()
        {
            float min = Mathf.Max(1f, activePreset?.minCooldown ?? 10f);
            cooldown = RandomBetween(min, Mathf.Max(min, activePreset?.maxCooldown ?? 20f));
        }

        void TickVivid(float dt)
        {
            if (!VividEnabled) return;
            if (state.gaze == PrismGazeMode.Camera || (state.motion == PrismMotionMode.Sit && state.gaze == PrismGazeMode.Neutral))
                TickGlance(dt);
            if (automaticHeld || sequence != null || pendingPose != null ||
                baseTrack.IsBlending || state.motion is not (PrismMotionMode.Idle or PrismMotionMode.Sit)) return;

            bool seated = state.motion == PrismMotionMode.Sit;
            EnsurePresetMatchesPosture(seated);
            if (activePreset == null || activePreset.IsSeatedPosture != seated) return;

            cooldown -= dt;
            if (cooldown > 0f) return;
            ScheduleAutomatic();

            var choices = (activePreset.actions ?? Array.Empty<PrismVividAction>())
                .Where(a => a != null && a.weight > 0f && !float.IsInfinity(a.weight))
                .Where(a => seated ? !a.IsFullBodyLayer || string.IsNullOrEmpty(a.layer) : !a.IsUpperBodyLayer)
                .Select(a => (family: catalog.Vivid.Find(a.family), a.weight))
                .Where(x => x.family != null &&
                    x.family.ForType(character.motionType) != null &&
                    (seated ? x.family.allowSeatedOverlay : !x.family.IsSeatedPosture))
                .ToArray();
            if (choices.Length == 0) return;

            float draw = RandomBetween(0f, choices.Sum(x => x.weight));
            foreach (var choice in choices)
            {
                draw -= choice.weight;
                if (draw > 0f) continue;
                TryStartFamily(choice.family, true, null, false);
                break;
            }
        }

        bool TryResolveSitGazeAngles(out float yaw, out float pitch)
        {
            yaw = 0f;
            pitch = 0f;
            ActiveSitGazeTarget = null;
            if (state.motion != PrismMotionMode.Sit || catalog?.SitGazeRules == null) return false;
            string clipKey = baseTrack?.Target?.Key ?? requestedBase;
            string target = catalog.SitGazeRules.ResolveInitialTarget(clipKey);
            if (string.IsNullOrEmpty(target)) return false;
            ActiveSitGazeTarget = target;
            if (target.StartsWith("Right", StringComparison.OrdinalIgnoreCase)) yaw = 8.5f;
            else if (target.StartsWith("Left", StringComparison.OrdinalIgnoreCase)) yaw = -8.5f;
            if (target.EndsWith("Top", StringComparison.OrdinalIgnoreCase)) pitch = -4f;
            else if (target.EndsWith("Bottom", StringComparison.OrdinalIgnoreCase)) pitch = 4f;
            return true;
        }

        void ResetGlance()
        {
            glanceAge = -1f;
            glanceOffset = 0f;
            glanceTimer = RandomBetween(5f, 11f);
        }

        void TickGlance(float dt)
        {
            if (glanceAge < 0f)
            {
                glanceTimer -= dt;
                if (glanceTimer > 0f) return;
                glanceAge = 0f;
                glanceDirection = RandomBetween(6f, 10f) * (vividRandom.Next(2) == 0 ? -1 : 1);
            }
            glanceAge += dt;
            if (glanceAge < 0.22f) glanceOffset = Mathf.SmoothStep(0f, glanceDirection, glanceAge / 0.22f);
            else if (glanceAge < 0.42f) glanceOffset = glanceDirection;
            else if (glanceAge < 0.8f) glanceOffset = Mathf.SmoothStep(glanceDirection, 0f, (glanceAge - 0.42f) / 0.38f);
            else ResetGlance();
        }
    }
}
