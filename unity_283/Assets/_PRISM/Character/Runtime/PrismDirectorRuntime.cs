using System;
using System.Collections.Generic;
using Newtonsoft.Json.Linq;
using UnityEngine;

namespace Prism283
{
    /// <summary>
    /// Unified PRISM Drama & Interactive Runtime Director (P0 + P2 + P3 shared kernel).
    /// Consumes lightweight DramaTimeline v2.0 JSON (~10-30KB, zero perFrame) for Cutscene playback,
    /// and exposes live intent methods (SendLiveAction / SendLiveInterrupt / SendLiveExpression /
    /// SendLiveLookAt / SendLiveVowels) driving the EXACT same PrismDramaCharacterRig & 5-channel face core.
    /// </summary>
    public sealed class PrismDirectorRuntime
    {
        public sealed class HermiteKey
        {
            public float Time;
            public float Value;
            public float InSlope;
            public float OutSlope;
        }

        public sealed class BodyEventSpec
        {
            public int StartFrame;
            public int EndFrame;
            public string ClipName;
            public string Hash;
            public int ClipOffsetFrame;
            public bool Loop;
            public int TransitionFrames;
            public int Rate;
            public string RootMotionSource;
            public string Role;
            public string InterruptOutClipName;
            public string InterruptOutHash;
            public bool HasAnchorPose;
            public Vector3 AnchorWorldPos;
            public float AnchorWorldYawDeg;
            public Vector2 ClipEndLocalHipsXZ;
        }

        public sealed class FaceEventSpec
        {
            public int StartFrame;
            public int EndFrame;
            public string Channel;
            public string Preset;
            public float FadeInSec;
            public float FadeOutSec;
            public float SeriousWeight;
            public Dictionary<string, float> Weights = new Dictionary<string, float>(StringComparer.OrdinalIgnoreCase);
        }

        public sealed class FaceactEventSpec
        {
            public string ActionID;
            public int StartFrame;
            public int EndFrame;
            public int OfficialDuration;
            public List<HermiteKey> NeckVertical = new List<HermiteKey>();
            public List<HermiteKey> NeckHorizontal = new List<HermiteKey>();
            public List<HermiteKey> NeckRoll = new List<HermiteKey>();
            public List<HermiteKey> EyeClose = new List<HermiteKey>();
        }

        public sealed class SyllableSpec
        {
            public int F0;
            public int F1;
            public int PrimaryVowel;
            public int SecondaryVowel;
            public float Peak;
        }

        public sealed class LipEventSpec
        {
            public string Line;
            public int StartFrame;
            public int EndFrame;
            public string Mode; // "previewCadence" or "audioAligned"
            public int OffsetFrame;
            public float LipWeight = 1f;
            public List<SyllableSpec> Syllables = new List<SyllableSpec>();
            public List<float[]> AlignedFrames = new List<float[]>();
            public List<float> AlignedDb = new List<float>();
        }

        public sealed class LookAtEventSpec
        {
            public int StartFrame;
            public int EndFrame;
            public string TargetKind; // "actorEyes" or "scenePoint"
            public string TargetId;
            public string Follow; // "eyesFirst" or "keepFocus"
            public int EyeLeadFrames;
            public int NeckLerpFrames;
        }

        sealed class ActorRuntimeState
        {
            public string Id;
            public PrismDramaCharacterRig Rig;
            public Vector3 InitialPos;
            public float InitialYawDeg;
            public List<BodyEventSpec> BodyEvents = new List<BodyEventSpec>();
            public List<FaceEventSpec> FaceEvents = new List<FaceEventSpec>();
            public List<FaceactEventSpec> FaceactEvents = new List<FaceactEventSpec>();
            public List<LipEventSpec> LipEvents = new List<LipEventSpec>();
            public List<LookAtEventSpec> LookAtEvents = new List<LookAtEventSpec>();

            public int ActiveBodyIndex = -1;
            public int ActiveFaceIndex = -1;
            public int ActiveLookIndex = -1;
            public bool IsCurrentSegmentWalkOrTurn;
        }

        readonly Dictionary<string, ActorRuntimeState> actors = new Dictionary<string, ActorRuntimeState>(StringComparer.OrdinalIgnoreCase);
        readonly Dictionary<string, Vector3> scenePoints = new Dictionary<string, Vector3>(StringComparer.OrdinalIgnoreCase);
        readonly DramaCameraMicroMove cameraController = new DramaCameraMicroMove();

        Func<string, string, AnimationClip> clipResolver;
        int talkingADuration = 180;
        List<HermiteKey> talkingANeckV = new List<HermiteKey>();
        List<HermiteKey> talkingANeckH = new List<HermiteKey>();
        List<HermiteKey> talkingANeckR = new List<HermiteKey>();

        public int DurationFrames { get; private set; }
        public float GroundY { get; private set; }
        public DramaCameraMicroMove CameraController => cameraController;
        public int ClothResetCount { get; private set; }

        static Vector3 ToVec3(JToken t) => new Vector3((float)t[0], (float)t[1], (float)t[2]);

        static List<HermiteKey> ParseCurve(JToken arr)
        {
            var list = new List<HermiteKey>();
            if (arr is not JArray ja) return list;
            foreach (var item in ja)
            {
                if (item is JArray k && k.Count >= 4)
                {
                    list.Add(new HermiteKey
                    {
                        Time = (float)k[0],
                        Value = (float)k[1],
                        InSlope = (float)k[2],
                        OutSlope = (float)k[3],
                    });
                }
            }
            return list;
        }

        public static float EvalHermiteCurve(List<HermiteKey> keys, float t)
        {
            if (keys == null || keys.Count == 0) return 0f;
            if (t <= keys[0].Time) return keys[0].Value;
            if (t >= keys[keys.Count - 1].Time) return keys[keys.Count - 1].Value;
            for (int i = 0; i < keys.Count - 1; i++)
            {
                var k0 = keys[i];
                var k1 = keys[i + 1];
                if (t >= k0.Time && t <= k1.Time)
                {
                    float dt = k1.Time - k0.Time;
                    if (dt <= 1e-6f) return k1.Value;
                    float u = (t - k0.Time) / dt;
                    float u2 = u * u;
                    float u3 = u2 * u;
                    float h00 = 2f * u3 - 3f * u2 + 1f;
                    float h10 = u3 - 2f * u2 + u;
                    float h01 = -2f * u3 + 3f * u2;
                    float h11 = u3 - u2;
                    float m0 = k0.OutSlope * dt;
                    float m1 = k1.InSlope * dt;
                    return h00 * k0.Value + h10 * m0 + h01 * k1.Value + h11 * m1;
                }
            }
            return keys[keys.Count - 1].Value;
        }

        public void LoadTimelineV2(
            JObject timeline,
            Dictionary<string, PrismDramaCharacterRig> rigMap,
            Func<string, string, AnimationClip> resolveClip)
        {
            actors.Clear();
            scenePoints.Clear();
            clipResolver = resolveClip ?? throw new ArgumentNullException(nameof(resolveClip));
            ClothResetCount = 0;

            string pv = (string)timeline["planVersion"];
            if (pv != "2.0")
                throw new InvalidOperationException($"PrismDirectorRuntime expects DramaTimeline planVersion=2.0, got '{pv}'");

            DurationFrames = (int)timeline["durationFrames"];
            GroundY = (float?)timeline["scene"]?["groundY"] ?? 0f;

            if (timeline["scene"]?["scenePoints"] is JObject spObj)
            {
                foreach (var p in spObj.Properties())
                    scenePoints[p.Name] = ToVec3(p.Value);
            }

            if (timeline["sharedCurves"] is JObject sc)
            {
                talkingADuration = Math.Max(1, (int?)sc["00_TalkingA_duration"] ?? 180);
                talkingANeckV = ParseCurve(sc["00_TalkingA_neckVertical"]);
                talkingANeckH = ParseCurve(sc["00_TalkingA_neckHorizontal"]);
                talkingANeckR = ParseCurve(sc["00_TalkingA_neckRoll"]);
            }

            var shots = new List<DramaCameraMicroMove.ShotSpec>();
            if (timeline["cameraEvents"] is JArray camArr)
            {
                foreach (JObject c in camArr)
                {
                    shots.Add(new DramaCameraMicroMove.ShotSpec
                    {
                        ShotId = (string)c["shotId"],
                        StartFrame = (int)c["startFrame"],
                        EndFrame = (int)c["endFrame"],
                        ShotType = (string)c["shotType"],
                        PosStart = ToVec3(c["posStart"]),
                        PosEnd = ToVec3(c["posEnd"]),
                        AimStart = ToVec3(c["aimStart"]),
                        AimEnd = ToVec3(c["aimEnd"]),
                        FovStart = (float)c["fovStart"],
                        FovEnd = (float)c["fovEnd"],
                        NearClip = (float?)c["nearClip"] ?? 0.1f,
                        UseSmoothstep = !string.Equals((string)c["easing"], "linear", StringComparison.OrdinalIgnoreCase),
                        SwayReset = (bool?)c["swayReset"] ?? true,
                        DofEnabled = (bool?)c["dofEnabled"] ?? false,
                        DofFocusActor = (string)c["dofFocusActor"],
                    });
                }
            }
            cameraController.SetShots(shots);

            var actorsObj = (JObject)timeline["actors"];
            foreach (var prop in actorsObj.Properties())
            {
                string aid = prop.Name;
                var aJson = (JObject)prop.Value;
                bool boneForbidden = (bool?)aJson["eyeLookAtDriver"]?["boneRotationForbidden"] ?? false;
                if (!boneForbidden)
                    throw new InvalidOperationException($"Timeline actor '{aid}' missing eyeLookAtDriver.boneRotationForbidden=true");

                if (!rigMap.TryGetValue(aid, out var rig))
                    throw new KeyNotFoundException($"Missing PrismDramaCharacterRig for timeline actor '{aid}'");

                var cal = aJson["eyeLookAtDriver"]?["calibration"];
                if (cal != null)
                {
                    rig.YawDegToDu = (float?)cal["yawDegToDu"] ?? rig.YawDegToDu;
                    rig.PitchDegToDv = (float?)cal["pitchDegToDv"] ?? rig.PitchDegToDv;
                    rig.MaxEyeYawDeg = (float?)cal["maxYawDeg"] ?? rig.MaxEyeYawDeg;
                    rig.MaxEyePitchDeg = (float?)cal["maxPitchDeg"] ?? rig.MaxEyePitchDeg;
                    rig.MaxAbsDu = (float?)cal["maxAbsDu"] ?? rig.MaxAbsDu;
                    rig.MaxAbsDv = (float?)cal["maxAbsDv"] ?? rig.MaxAbsDv;
                }

                var st = new ActorRuntimeState
                {
                    Id = aid,
                    Rig = rig,
                    InitialPos = ToVec3(aJson["initialPose"]["pos"]),
                    InitialYawDeg = (float)aJson["initialPose"]["yawDeg"],
                };
                rig.DefaultApplyFootIK = true;
                rig.SetAnchorPose(st.InitialPos, st.InitialYawDeg);
                rig.FaceDriver.EnableSmoothExpressionChannels(true, 0.18f);

                // Parse blinkPolicy
                var bp = aJson["blinkPolicy"] as JObject;
                if (bp != null)
                {
                    bool en = (bool?)bp["enabled"] ?? true;
                    int bSeed = (int?)bp["seed"] ?? 283;
                    var suppress = new List<(int, int)>();
                    if (bp["suppressIntervals"] is JArray sArr)
                    {
                        foreach (var item in sArr)
                            if (item is JArray r && r.Count >= 2) suppress.Add(((int)r[0], (int)r[1]));
                    }
                    rig.FaceDriver.ConfigureAutoBlink(en, bSeed, suppress);
                }

                // Parse bodyEvents
                if (aJson["bodyEvents"] is JArray bArr)
                {
                    foreach (JObject b in bArr)
                    {
                        var spec = new BodyEventSpec
                        {
                            StartFrame = (int)b["startFrame"],
                            EndFrame = (int)b["endFrame"],
                            ClipName = (string)b["clip"],
                            Hash = (string)b["hash"],
                            ClipOffsetFrame = (int?)b["clipOffsetFrame"] ?? 0,
                            Loop = (bool?)b["loop"] ?? false,
                            TransitionFrames = (int?)b["transitionFrames"] ?? 10,
                            Rate = (int?)b["rate"] ?? 100,
                            RootMotionSource = (string)b["rootMotionSource"] ?? "inPlace",
                            Role = (string)b["role"] ?? "action",
                            InterruptOutClipName = (string)b["interruptOutClip"],
                            InterruptOutHash = (string)b["interruptOutHash"],
                        };
                        if (b["anchorWorldPos"] is JArray ap && b["clipEndLocalHipsXZ"] is JArray lh)
                        {
                            spec.HasAnchorPose = true;
                            spec.AnchorWorldPos = ToVec3(ap);
                            spec.AnchorWorldYawDeg = (float?)b["anchorWorldYawDeg"] ?? st.InitialYawDeg;
                            spec.ClipEndLocalHipsXZ = new Vector2((float)lh[0], (float)lh[1]);
                        }
                        st.BodyEvents.Add(spec);
                    }
                }

                // Parse faceEvents
                if (aJson["faceEvents"] is JArray fArr)
                {
                    foreach (JObject f in fArr)
                    {
                        var fe = new FaceEventSpec
                        {
                            StartFrame = (int)f["startFrame"],
                            EndFrame = (int)f["endFrame"],
                            Channel = (string)f["channel"] ?? "all",
                            Preset = (string)f["preset"] ?? "Preset_Reset_00",
                            FadeInSec = (float?)f["fadeInSec"] ?? 0.18f,
                            FadeOutSec = (float?)f["fadeOutSec"] ?? 0.18f,
                            SeriousWeight = (float?)f["seriousWeight"] ?? 0f,
                        };
                        if (f["weights"] is JObject wo)
                        {
                            foreach (var kv in wo.Properties())
                                fe.Weights[kv.Name] = (float)kv.Value;
                        }
                        st.FaceEvents.Add(fe);
                    }
                }

                // Parse faceactEvents
                if (aJson["faceactEvents"] is JArray faArr)
                {
                    foreach (JObject fa in faArr)
                    {
                        st.FaceactEvents.Add(new FaceactEventSpec
                        {
                            ActionID = (string)fa["actionID"],
                            StartFrame = (int)fa["startFrame"],
                            EndFrame = (int)fa["endFrame"],
                            OfficialDuration = (int?)fa["officialDuration"] ?? 60,
                            NeckVertical = ParseCurve(fa["neckVertical"]),
                            NeckHorizontal = ParseCurve(fa["neckHorizontal"]),
                            NeckRoll = ParseCurve(fa["neckRoll"]),
                            EyeClose = ParseCurve(fa["eyeClose"]),
                        });
                    }
                }

                // Parse lipEvents
                if (aJson["lipEvents"] is JArray lArr)
                {
                    foreach (JObject l in lArr)
                    {
                        var le = new LipEventSpec
                        {
                            Line = (string)l["line"],
                            StartFrame = (int)l["startFrame"],
                            EndFrame = (int)l["endFrame"],
                            Mode = (string)l["mode"] ?? "previewCadence",
                            OffsetFrame = (int?)l["offsetFrame"] ?? 0,
                            LipWeight = (float?)l["lipWeight"] ?? 1f,
                        };
                        if (l["syllables"] is JArray syArr)
                        {
                            foreach (JObject sy in syArr)
                            {
                                le.Syllables.Add(new SyllableSpec
                                {
                                    F0 = (int)sy["f0"],
                                    F1 = (int)sy["f1"],
                                    PrimaryVowel = (int)sy["v"],
                                    SecondaryVowel = (int)sy["sec"],
                                    Peak = (float)sy["peak"],
                                });
                            }
                        }
                        if (l["frames"] is JArray frArr)
                        {
                            foreach (JArray row in frArr)
                                le.AlignedFrames.Add(new[] { (float)row[0], (float)row[1], (float)row[2], (float)row[3], (float)row[4] });
                        }
                        if (l["db"] is JArray dbArr)
                        {
                            foreach (var v in dbArr) le.AlignedDb.Add((float)v);
                        }
                        st.LipEvents.Add(le);
                    }
                }

                // Parse lookAtEvents
                if (aJson["lookAtEvents"] is JArray lkArr)
                {
                    foreach (JObject lk in lkArr)
                    {
                        st.LookAtEvents.Add(new LookAtEventSpec
                        {
                            StartFrame = (int)lk["startFrame"],
                            EndFrame = (int)lk["endFrame"],
                            TargetKind = (string)lk["target"]["kind"],
                            TargetId = (string)lk["target"]["id"],
                            Follow = (string)lk["follow"] ?? "eyesFirst",
                            EyeLeadFrames = (int?)lk["eyeLeadFrames"] ?? 24,
                            NeckLerpFrames = (int?)lk["neckLerpFrames"] ?? 48,
                        });
                    }
                }

                actors[aid] = st;
            }
        }

        /// <summary>
        /// Step Cutscene timeline by one 60Hz logical frame.
        /// Evaluates Body PlayableGraph (FootIK + CrossFade) -> Camera + swayReset -> Live eyesFirst LookAt -> 5-channel Face/Lip.
        /// </summary>
        public void StepTimelineFrame(int frame, Camera cam, bool forceReskin, out DramaCameraMicroMove.ShotSpec activeShot)
        {
            const float dt = 1f / 60f;
            float elapsedSec = frame * dt;

            // Phase 1: Update body clips & evaluate PlayableGraph for all actors first (so eye midpoints are up to date!)
            foreach (var st in actors.Values)
            {
                int bIdx = FindActiveIndex(st.BodyEvents, frame, e => e.StartFrame, e => e.EndFrame);
                if (bIdx >= 0 && bIdx != st.ActiveBodyIndex)
                {
                    st.ActiveBodyIndex = bIdx;
                    var ev = st.BodyEvents[bIdx];
                    var clip = clipResolver(ev.ClipName, ev.Hash);
                    AnimationClip outClip = !string.IsNullOrEmpty(ev.InterruptOutClipName)
                        ? clipResolver(ev.InterruptOutClipName, ev.InterruptOutHash)
                        : null;
                    st.IsCurrentSegmentWalkOrTurn = ev.Role == "walk" || ev.Role == "turn";
                    st.Rig.PlayBodyClip(
                        clip,
                        transitionSec: ev.TransitionFrames / 60f,
                        loop: ev.Loop,
                        startOffsetSec: ev.ClipOffsetFrame / 60.0,
                        speedRate: ev.Rate / 100f,
                        interruptOutClip: outClip);
                    if (ev.HasAnchorPose && ev.RootMotionSource == "hipsCurve")
                    {
                        st.Rig.AlignRootForHipsCurveSegment(ev.AnchorWorldPos, ev.AnchorWorldYawDeg, ev.ClipEndLocalHipsXZ);
                    }
                    else
                    {
                        st.Rig.SetAnchorPose(st.Rig.AnchorWorldPos, st.Rig.AnchorWorldYawDeg);
                    }
                }

                st.Rig.StepBodyGraph(frame == 0 ? 0f : dt);
            }

            // Phase 2: Update telephoto camera & trigger Dialogue B cloth swayReset on cuts
            activeShot = null;
            bool triggerReset = (frame == 0);
            if (cam)
            {
                cameraController.ApplyAtFrame(cam, frame, out activeShot, out bool cutReset);
                if (cutReset) triggerReset = true;
            }

            // Phase 3: Evaluate LookAt (live eye midpoints), faceacts, 5-channel facial expressions, lip-sync, and cloth swayReset
            foreach (var st in actors.Values)
            {
                // LookAt event dispatch
                int lkIdx = FindActiveIndex(st.LookAtEvents, frame, e => e.StartFrame, e => e.EndFrame);
                if (lkIdx >= 0)
                {
                    var lk = st.LookAtEvents[lkIdx];
                    Vector3 targetWorld = ResolveLookTargetWorld(lk.TargetKind, lk.TargetId);
                    if (lkIdx != st.ActiveLookIndex)
                    {
                        st.ActiveLookIndex = lkIdx;
                        st.Rig.SetLookTarget(
                            targetWorld,
                            eyesFirst: lk.Follow == "eyesFirst",
                            eyeLeadSec: lk.EyeLeadFrames / 60f,
                            neckLerpSec: lk.NeckLerpFrames / 60f,
                            resetLeadTimer: true);
                    }
                    else
                    {
                        st.Rig.UpdateLookTargetPosition(targetWorld);
                    }
                }
                else if (st.ActiveLookIndex != -1)
                {
                    st.ActiveLookIndex = -1;
                    st.Rig.ClearLookTarget();
                }

                // LipSync evaluation (supports previewCadence syllables + audioAligned offsetFrame=8 & dB)
                float vA = 0f, vI = 0f, vU = 0f, vE = 0f, vO = 0f, dbGain = 1f;
                bool speaking = EvalLipSyncAtFrame(st.LipEvents, frame, out vA, out vI, out vU, out vE, out vO, out dbGain, out float lipWeight);

                // Additive faceact neck curves + 00_TalkingA subtle head bob while speaking
                float addP = 0f, addY = 0f, addR = 0f, faEyeClose = 0f;
                bool hasFaceactNod = false;
                if (speaking && talkingANeckV.Count > 0)
                {
                    float tf = frame % talkingADuration;
                    addP += EvalHermiteCurve(talkingANeckV, tf) * 0.65f;
                    addY += EvalHermiteCurve(talkingANeckH, tf) * 0.65f;
                    addR += EvalHermiteCurve(talkingANeckR, tf) * 0.65f;
                }
                for (int i = 0; i < st.FaceactEvents.Count; i++)
                {
                    var fa = st.FaceactEvents[i];
                    if (frame >= fa.StartFrame && frame < fa.StartFrame + fa.OfficialDuration)
                    {
                        float lf = frame - fa.StartFrame;
                        addP += EvalHermiteCurve(fa.NeckVertical, lf);
                        addY += EvalHermiteCurve(fa.NeckHorizontal, lf);
                        addR += EvalHermiteCurve(fa.NeckRoll, lf);
                        if (fa.EyeClose.Count > 0)
                            faEyeClose = Mathf.Max(faEyeClose, Mathf.Clamp01(EvalHermiteCurve(fa.EyeClose, lf)));
                        hasFaceactNod = true;
                    }
                }

                st.Rig.StepLookAtAndNeck(dt, addP, addY, addR, elapsedSec, hasFaceactNod, forceReskin);

                // Expression 5-channel dispatch
                int fIdx = FindActiveIndex(st.FaceEvents, frame, e => e.StartFrame, e => e.EndFrame);
                if (fIdx >= 0 && fIdx != st.ActiveFaceIndex)
                {
                    st.ActiveFaceIndex = fIdx;
                    var fe = st.FaceEvents[fIdx];
                    st.Rig.FaceDriver.SetExpressionSmooth(fe.Weights, closedMouth: true, smoothTimeSec: fe.FadeInSec, serious: fe.SeriousWeight);
                }

                st.Rig.FaceDriver.LipWeight = lipWeight;
                st.Rig.FaceDriver.SetWink(faEyeClose, faEyeClose);
                st.Rig.FaceDriver.SetVowels(vA, vI, vU, vE, vO, dbGain);
                st.Rig.FaceDriver.StepDriver(dt, frame);

                // Trigger Dialogue B cloth settle (0.5s = 30 steps @ 60Hz) on initial frame and every camera cut with swayReset=true
                if (triggerReset)
                {
                    if (st.Rig.TriggerClothSwayReset(30))
                        ClothResetCount++;
                }
            }
        }

        public bool IsActorWalkingOrTurning(string actorId)
        {
            return actors.TryGetValue(actorId, out var st) && st.IsCurrentSegmentWalkOrTurn;
        }

        // --- Live Interactive Mode API (100% shared kernel with Cutscene) ---

        public void RegisterInteractiveActor(string actorId, PrismDramaCharacterRig rig, int blinkSeed = 283)
        {
            rig.DefaultApplyFootIK = true;
            rig.FaceDriver.EnableSmoothExpressionChannels(true, 0.18f);
            rig.FaceDriver.ConfigureAutoBlink(true, blinkSeed);
            actors[actorId] = new ActorRuntimeState
            {
                Id = actorId,
                Rig = rig,
                InitialPos = rig.Root.transform.position,
                InitialYawDeg = rig.Root.transform.eulerAngles.y,
            };
        }

        public void SendLiveAction(string actorId, AnimationClip clip, AnimationClip interruptOutClip = null, bool loop = false, float transitionSec = 10f / 60f)
        {
            if (actors.TryGetValue(actorId, out var st))
                st.Rig.PlayBodyClip(clip, transitionSec, loop, 0.0, 1f, interruptOutClip);
        }

        public bool SendLiveInterrupt(string actorId, AnimationClip fallbackIdleClip, float transitionSec = 10f / 60f)
        {
            return actors.TryGetValue(actorId, out var st) && st.Rig.InterruptToOut(fallbackIdleClip, transitionSec);
        }

        public void SendLiveExpression(string actorId, IReadOnlyDictionary<string, float> weights, float seriousWeight = 0f, float smoothTimeSec = 0.18f)
        {
            if (actors.TryGetValue(actorId, out var st))
                st.Rig.FaceDriver.SetExpressionSmooth(weights, closedMouth: true, smoothTimeSec: smoothTimeSec, serious: seriousWeight);
        }

        public void SendLiveLookAt(string actorId, Vector3 worldTarget, bool eyesFirst = true)
        {
            if (actors.TryGetValue(actorId, out var st))
                st.Rig.SetLookTarget(worldTarget, eyesFirst, 0.40f, 0.80f, resetLeadTimer: false);
        }

        public void SendLiveVowels(string actorId, float a, float i, float u, float e, float o, float dbGain = 1f)
        {
            if (actors.TryGetValue(actorId, out var st))
                st.Rig.FaceDriver.SetVowels(a, i, u, e, o, dbGain);
        }

        public void StepInteractive(float dt, float elapsedSec)
        {
            foreach (var st in actors.Values)
                st.Rig.StepBodyGraph(dt);
            foreach (var st in actors.Values)
            {
                st.Rig.StepLookAtAndNeck(dt, 0f, 0f, 0f, elapsedSec, hasFaceactNod: false, forceReskin: false);
                st.Rig.FaceDriver.StepDriver(dt, -1);
            }
        }

        Vector3 ResolveLookTargetWorld(string kind, string id)
        {
            if (string.Equals(kind, "actorEyes", StringComparison.OrdinalIgnoreCase) && actors.TryGetValue(id, out var other))
                return other.Rig.GetLiveEyeMidpointWorld();
            if (scenePoints.TryGetValue(id, out var sp))
                return sp;
            return Vector3.up * 1.3f;
        }

        static bool EvalLipSyncAtFrame(
            List<LipEventSpec> lips,
            int frame,
            out float a, out float i, out float u, out float e, out float o,
            out float dbGain,
            out float lipWeight)
        {
            a = i = u = e = o = 0f;
            dbGain = 1f;
            lipWeight = 1f;
            if (lips == null) return false;

            for (int k = 0; k < lips.Count; k++)
            {
                var le = lips[k];
                // Support audioAligned offsetFrame (e.g. +8 frames = 133ms pre-open like official LipSyncTable)
                int effectiveStart = le.StartFrame - le.OffsetFrame;
                if (frame < effectiveStart || frame >= le.EndFrame) continue;

                lipWeight = le.LipWeight;
                if (string.Equals(le.Mode, "audioAligned", StringComparison.OrdinalIgnoreCase) && le.AlignedFrames.Count > 0)
                {
                    int idx = Mathf.Clamp(frame - effectiveStart, 0, le.AlignedFrames.Count - 1);
                    var row = le.AlignedFrames[idx];
                    a = row[0]; i = row[1]; u = row[2]; e = row[3]; o = row[4];
                    if (le.AlignedDb != null && idx < le.AlignedDb.Count)
                    {
                        // Map dB (-48..-6 dB) to smooth 0..1 envelope gain
                        dbGain = Mathf.InverseLerp(-48f, -8f, le.AlignedDb[idx]);
                    }
                    return (a + i + u + e + o) > 0.005f;
                }

                // Compact previewCadence syllable synthesis
                float[] v = new float[5];
                for (int s = 0; s < le.Syllables.Count; s++)
                {
                    var sy = le.Syllables[s];
                    if (frame >= sy.F0 && frame < sy.F1)
                    {
                        float span = Mathf.Max(1f, sy.F1 - sy.F0);
                        float frac = (frame - sy.F0 + 0.5f) / span;
                        float env = Mathf.Pow(Mathf.Sin(frac * Mathf.PI), 1.25f);
                        if (sy.PrimaryVowel >= 0 && sy.PrimaryVowel < 5) v[sy.PrimaryVowel] = sy.Peak * env;
                        if (sy.SecondaryVowel >= 0 && sy.SecondaryVowel < 5) v[sy.SecondaryVowel] = Mathf.Max(v[sy.SecondaryVowel], 0.14f * env);
                        break;
                    }
                }
                a = v[0]; i = v[1]; u = v[2]; e = v[3]; o = v[4];
                return true;
            }
            return false;
        }

        static int FindActiveIndex<T>(List<T> items, int frame, Func<T, int> startFn, Func<T, int> endFn)
        {
            if (items == null) return -1;
            for (int i = 0; i < items.Count; i++)
            {
                if (frame >= startFn(items[i]) && frame < endFn(items[i]))
                    return i;
            }
            return -1;
        }
    }
}
