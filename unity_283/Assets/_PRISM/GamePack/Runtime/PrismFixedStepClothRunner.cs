using System;
using System.Collections.Generic;
using UnityEngine;

namespace Prism283.GamePack
{
    /// <summary>
    /// Frame-rate independent fixed-timestep (60 Hz) runner + Slerp interpolator for PrismClothAndColliderDriver.
    /// Lives purely inside Assets/_PRISM/GamePack/Runtime (zero edits to sealed Conversation A/B scripts,
    /// zero UnityEditor dependency). Prevents hair/skirt stiffening or high-frequency jitter at 120 FPS / Unlimited.
    /// </summary>
    [DisallowMultipleComponent, DefaultExecutionOrder(1055)]
    public sealed class PrismFixedStepClothRunner : MonoBehaviour
    {
        public const float FixedStepHz = 60f;
        public const float FixedStepDt = 1f / FixedStepHz;
        public const int MaxSubstepsPerFrame = 3;

        struct TrackedBone
        {
            public Transform bone;
            public bool isSkirt;
            public Quaternion prevLocalRot;
            public Quaternion currLocalRot;
        }

        PrismClothAndColliderDriver driver;
        TrackedBone[] trackedBones = Array.Empty<TrackedBone>();
        Vector3 lastRootPos;
        float accumulator;
        bool hasSnapshots;

        // Telemetry for 60 FPS vs 120 FPS verification
        public int TotalPhysicsSteps { get; private set; }
        public int TotalRenderedFrames { get; private set; }
        public float TotalTrackedSeconds { get; private set; }
        public float LastMaxBoneDeltaDeg { get; private set; }
        public float EffectiveStepRateHz => TotalTrackedSeconds > 1e-4f ? TotalPhysicsSteps / TotalTrackedSeconds : 0f;

        public void BindDriver(PrismClothAndColliderDriver clothDriver)
        {
            driver = clothDriver;
            if (!driver) return;

            // Take ownership of PlayMode stepping so PrismClothAndColliderDriver.LateUpdate()
            // does not run variable-dt substeps at >60 FPS. Keep driver.enableSimulation untouched
            // so freeze/unfreeze and StepOfflineFrame remain 100% compatible.
            if (Application.isPlaying)
                driver.enabled = false;

            RebuildBoneCache();
            lastRootPos = transform.position;
            accumulator = 0f;
            hasSnapshots = false;
            ResetTelemetry();
        }

        public void RebuildBoneCache()
        {
            if (!driver || driver.clothGroups == null)
            {
                trackedBones = Array.Empty<TrackedBone>();
                return;
            }

            var seen = new HashSet<Transform>();
            var list = new List<TrackedBone>(128);
            for (int g = 0; g < driver.clothGroups.Count; g++)
            {
                var grp = driver.clothGroups[g];
                if (grp == null || grp.chains == null) continue;
                for (int c = 0; c < grp.chains.Count; c++)
                {
                    var ch = grp.chains[c];
                    if (ch == null || ch.nodes == null) continue;
                    // PrismClothAndColliderDriver.ApplyParticlesToTransforms() writes nodes[0 .. Count-2]
                    // (including root bone 0 of 2-bone front bangs like HAIR_Front!).
                    // Track every written bone so intermediate high-FPS frames never drop node 0 back to Animator rest pose.
                    for (int n = 0; n < ch.nodes.Count - 1; n++)
                    {
                        var bone = ch.nodes[n].bone;
                        if (!bone || !seen.Add(bone)) continue;
                        list.Add(new TrackedBone
                        {
                            bone = bone,
                            isSkirt = grp.isSkirtGroup,
                            prevLocalRot = bone.localRotation,
                            currLocalRot = bone.localRotation
                        });
                    }
                }
            }
            trackedBones = list.ToArray();
            hasSnapshots = false;
        }

        public void NotifyWarmupCompleted()
        {
            lastRootPos = transform.position;
            accumulator = 0f;
            CaptureBothFromCurrent();
        }

        public void ResetTelemetry()
        {
            TotalPhysicsSteps = 0;
            TotalRenderedFrames = 0;
            TotalTrackedSeconds = 0f;
            LastMaxBoneDeltaDeg = 0f;
        }

        void CaptureBothFromCurrent()
        {
            for (int i = 0; i < trackedBones.Length; i++)
            {
                var b = trackedBones[i].bone;
                if (!b) continue;
                Quaternion q = b.localRotation;
                trackedBones[i].prevLocalRot = q;
                trackedBones[i].currLocalRot = q;
            }
            hasSnapshots = trackedBones.Length > 0;
        }

        void LateUpdate()
        {
            if (!Application.isPlaying) return;
            if (!driver) driver = GetComponent<PrismClothAndColliderDriver>();
            if (!driver) return;

            if (driver.enabled) driver.enabled = false;
            if (!driver.enableSimulation || driver.masterBlend <= 1e-4f) return;
            if (driver.clothGroups == null || driver.clothGroups.Count == 0) return;

            float dt = Time.deltaTime;
            if (dt <= 1e-6f) return;

            if (trackedBones.Length == 0) RebuildBoneCache();

            // Handle teleport / cut cleanly
            float tpDist = driver.teleportDistance;
            if ((transform.position - lastRootPos).sqrMagnitude > tpDist * tpDist)
            {
                driver.ResetToRestAndWarmup(20, FixedStepDt);
                NotifyWarmupCompleted();
                return;
            }
            lastRootPos = transform.position;

            if (!hasSnapshots)
            {
                driver.StepOfflineFrame(FixedStepDt);
                CaptureBothFromCurrent();
                TotalPhysicsSteps++;
                TotalRenderedFrames++;
                TotalTrackedSeconds += Mathf.Min(dt, 0.05f);
                return;
            }

            float clampedDt = Mathf.Min(dt, 0.05f);
            accumulator += clampedDt;
            TotalRenderedFrames++;
            TotalTrackedSeconds += clampedDt;

            bool muteSkirt = driver.AreSkirtGroupsMuted;
            int steps = 0;
            float maxDelta = 0f;

            while (accumulator >= FixedStepDt && steps < MaxSubstepsPerFrame)
            {
                // Restore latest physics state before stepping so Animator overwrites do not corrupt Verlet continuity
                for (int i = 0; i < trackedBones.Length; i++)
                {
                    if (muteSkirt && trackedBones[i].isSkirt) continue;
                    trackedBones[i].prevLocalRot = trackedBones[i].currLocalRot;
                }

                driver.StepOfflineFrame(FixedStepDt);

                for (int i = 0; i < trackedBones.Length; i++)
                {
                    if (muteSkirt && trackedBones[i].isSkirt) continue;
                    var b = trackedBones[i].bone;
                    if (!b) continue;
                    Quaternion nextRot = b.localRotation;
                    float deg = Quaternion.Angle(trackedBones[i].prevLocalRot, nextRot);
                    if (deg > maxDelta) maxDelta = deg;
                    trackedBones[i].currLocalRot = nextRot;
                }

                accumulator -= FixedStepDt;
                steps++;
                TotalPhysicsSteps++;
            }

            // Cap leftover accumulator to avoid spiral of death after hitches
            if (accumulator > FixedStepDt)
                accumulator = accumulator % FixedStepDt;

            // Smooth Slerp interpolation between the last two 60Hz cloth states
            float alpha = Mathf.Clamp01(accumulator / FixedStepDt);
            for (int i = 0; i < trackedBones.Length; i++)
            {
                if (muteSkirt && trackedBones[i].isSkirt) continue;
                var b = trackedBones[i].bone;
                if (!b) continue;
                b.localRotation = Quaternion.Slerp(trackedBones[i].prevLocalRot, trackedBones[i].currLocalRot, alpha);
            }

            if (steps > 0)
                LastMaxBoneDeltaDeg = maxDelta;
        }
    }
}
