using System;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Playables;

namespace Prism283.GamePack
{
    /// <summary>Two sampled clips with independent clocks. A third request waits until a slot is free.</summary>
    internal sealed class PrismMotionTrack : IDisposable
    {
        internal sealed class Slot
        {
            internal readonly PrismBundleAsset<AnimationClip> asset;
            internal readonly AnimationClipPlayable playable;
            internal readonly bool loop, fixedSample;
            internal double elapsed;

            internal string Key => asset.Key;
            internal double Length => Math.Max(0.001, asset.Value.length);
            internal double SampleTime => loop && !fixedSample ? elapsed % Length : Math.Clamp(elapsed, 0, Length);
            internal float Normalized => (float)(SampleTime / Length);

            internal Slot(PlayableGraph graph, PrismBundleAsset<AnimationClip> asset, bool loop, float normalized, bool fixedSample)
            {
                this.asset = asset;
                this.loop = loop;
                this.fixedSample = fixedSample;
                playable = AnimationClipPlayable.Create(graph, asset.Value);
                playable.SetApplyFootIK(false);
                playable.SetApplyPlayableIK(false);
                playable.SetSpeed(0);
                Seek(normalized);
            }

            internal void Seek(float normalized)
            {
                elapsed = Mathf.Clamp01(normalized) * Length;
                Sample(0f);
            }

            internal void Sample(float delta)
            {
                if (!fixedSample)
                    elapsed = loop ? elapsed + delta : Math.Min(elapsed + delta, Length);
                // Stay just inside the source clip so a looping asset cannot wrap
                // its last frame when this track is holding a one-shot or photo pose.
                double lastSampleTime = Math.Max(0, asset.Value.length - 0.00001);
                playable.SetTime(Math.Min(SampleTime, lastSampleTime));
            }
        }

        readonly PlayableGraph graph;
        readonly Slot[] slots = new Slot[2];
        int current, incoming = -1;
        float blendTime, blendDuration;
        internal AnimationMixerPlayable Mixer { get; }
        internal bool IsBlending => incoming >= 0;
        internal Slot Target => slots[IsBlending ? incoming : current];
        internal Slot Outgoing => IsBlending ? slots[current] : null;
        internal float IncomingWeight => IsBlending ? Mathf.SmoothStep(0, 1, blendTime / blendDuration) : 1f;

        internal PrismMotionTrack(PlayableGraph graph)
        {
            this.graph = graph;
            Mixer = AnimationMixerPlayable.Create(graph, 2);
        }

        internal void Play(PrismBundleAsset<AnimationClip> asset, bool loop, float normalized, float duration, bool fixedSample = false)
        {
            if (duration <= 0f)
            {
                Clear();
                Connect(current, asset, loop, normalized, fixedSample, 1f);
                return;
            }

            if (IsBlending) throw new InvalidOperationException("Motion track is already blending.");
            if (Target == null)
            {
                Connect(current, asset, loop, normalized, fixedSample, 1f);
                return;
            }

            int slot = 1 - current;
            Connect(slot, asset, loop, normalized, fixedSample, 0f);
            incoming = slot;
            blendTime = 0f;
            blendDuration = duration;
        }

        void Connect(int index, PrismBundleAsset<AnimationClip> asset, bool loop, float normalized, bool fixedSample, float weight)
        {
            var slot = new Slot(graph, asset, loop, normalized, fixedSample);
            graph.Connect(slot.playable, 0, Mixer, index);
            Mixer.SetInputWeight(index, weight);
            slots[index] = slot;
        }

        internal void Tick(float dt)
        {
            slots[0]?.Sample(dt);
            slots[1]?.Sample(dt);
            if (!IsBlending) return;
            blendTime += dt;
            float w = IncomingWeight;
            Mixer.SetInputWeight(current, 1f - w);
            Mixer.SetInputWeight(incoming, w);
            if (blendTime >= blendDuration)
            {
                Drop(current);
                current = incoming;
                incoming = -1;
            }
        }

        void Drop(int index)
        {
            var slot = slots[index];
            if (slot == null) return;
            Mixer.SetInputWeight(index, 0f);
            graph.Disconnect(Mixer, index);
            graph.DestroyPlayable(slot.playable);
            slots[index] = null;
            slot.asset.Dispose();
        }

        internal void Clear()
        {
            Drop(0);
            Drop(1);
            current = 0;
            incoming = -1;
        }

        public void Dispose() => Clear();
    }
}
