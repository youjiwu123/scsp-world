using System;
using System.Collections.Generic;
using UnityEngine;

namespace Prism283
{
    /// <summary>
    /// SCSP ADV v2 style telephoto camera controller (FOV 15-20 deg, Smoothstep micro-dolly,
    /// dynamic NearClipPlane foreground slicing, and cut-frame swayReset signaling).
    /// </summary>
    public sealed class DramaCameraMicroMove
    {
        public sealed class ShotSpec
        {
            public string ShotId;
            public int StartFrame;
            public int EndFrame;
            public string ShotType;
            public Vector3 PosStart;
            public Vector3 PosEnd;
            public Vector3 AimStart;
            public Vector3 AimEnd;
            public float FovStart;
            public float FovEnd;
            public float NearClip = 0.1f;
            public bool UseSmoothstep = true;
            public bool SwayReset = true;
            public bool DofEnabled;
            public string DofFocusActor;
        }

        readonly List<ShotSpec> shots = new List<ShotSpec>();
        int lastShotIndex = -1;

        public IReadOnlyList<ShotSpec> Shots => shots;
        public ShotSpec ActiveShot => (lastShotIndex >= 0 && lastShotIndex < shots.Count) ? shots[lastShotIndex] : null;

        public void SetShots(IEnumerable<ShotSpec> specs)
        {
            shots.Clear();
            if (specs != null) shots.AddRange(specs);
            lastShotIndex = -1;
        }

        public static float Smoothstep01(float u)
        {
            u = Mathf.Clamp01(u);
            return u * u * (3f - 2f * u);
        }

        /// <summary>
        /// Evaluate active camera shot at 60fps logical frame index and apply transform, FOV, and NearClipPlane.
        /// Returns true on the exact frame a camera cut occurs (so caller can trigger Dialogue B cloth swayReset).
        /// </summary>
        public bool ApplyAtFrame(Camera cam, int frame, out ShotSpec activeShot, out bool shouldTriggerSwayReset)
        {
            activeShot = null;
            shouldTriggerSwayReset = false;
            if (!cam || shots.Count == 0) return false;

            int idx = shots.Count - 1;
            for (int i = 0; i < shots.Count; i++)
            {
                if (frame >= shots[i].StartFrame && frame < shots[i].EndFrame)
                {
                    idx = i;
                    break;
                }
            }

            bool isCut = idx != lastShotIndex;
            lastShotIndex = idx;
            activeShot = shots[idx];
            shouldTriggerSwayReset = isCut && activeShot.SwayReset;

            float span = Mathf.Max(1f, activeShot.EndFrame - activeShot.StartFrame - 1);
            float u = Mathf.Clamp01((frame - activeShot.StartFrame) / span);
            float t = activeShot.UseSmoothstep ? Smoothstep01(u) : u;

            Vector3 pos = Vector3.Lerp(activeShot.PosStart, activeShot.PosEnd, t);
            Vector3 aim = Vector3.Lerp(activeShot.AimStart, activeShot.AimEnd, t);
            float fov = Mathf.Lerp(activeShot.FovStart, activeShot.FovEnd, t);

            cam.transform.position = pos;
            Vector3 dir = aim - pos;
            if (dir.sqrMagnitude > 1e-6f)
                cam.transform.rotation = Quaternion.LookRotation(dir.normalized, Vector3.up);
            cam.fieldOfView = Mathf.Clamp(fov, 5f, 65f);
            cam.nearClipPlane = Mathf.Max(0.05f, activeShot.NearClip);
            if (cam.farClipPlane < 100f) cam.farClipPlane = 150f;
            return isCut;
        }
    }
}
