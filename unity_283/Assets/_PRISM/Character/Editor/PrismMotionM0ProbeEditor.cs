using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Playables;
using Object = UnityEngine.Object;

namespace Prism283.Editor
{
    /// <summary>
    /// M0 Minimal Vertical Engine Probe (isolated, zero scene asset edits, zero Step 4 regressions).
    /// Verifies 4 mandatory experiments + 7 M0 hard gates:
    ///   1) RightHand.mask (RightFingers + RightHandIK) vs RightFingersOnly (RightFingers only) conflict test on drinkr_01.
    ///   2) 180-frame (3s @ 60fps) seated drink sequence on Fuyuko (18): PlayableGraph 3-layer AvatarMask + 12f 2-Bone Arm IK
    ///      + 8f mug orientation Slerp + HumanBodyBones 15-finger offsets + world-space handled mug + _IrisUV + expression/lip.
    ///   3) Persistent Hips admot_dress_sitwait06_0021_18pl01 coexistence with root Animator + L1-B hair/necktie cloth physics.
    ///   4) Real handled mug (ob_10600_mugcup_empty.fbx / ob_10560_mug.fbx) 3-body-type hand close-ups:
    ///      Koito (22, 148cm) vs Fuyuko (18, 163cm) vs Sakuya (06, 175cm) comparing Unscaled vs PalmScaled vs CurlScaled.
    /// </summary>
    public static class PrismMotionM0ProbeEditor
    {
        const string CacheDir = @"D:\SCSPDownloader\SCSPDownloader\.scsp-cache";
        const string ScenePath = "Assets/_PRISM/Generated/Fuyuko18AKZN_Office0010.unity";
        static readonly string RootDir = Path.GetFullPath(Application.dataPath + "/../..");
        static readonly string OutDir = Path.Combine(RootDir, "_review_packs/motion_driver_m0_probe");

        // Verified SCSP .scsp-cache hashes
        const string HashSitWait06 = "Z54WJMIVDW74EB4FLM4UDVPIQI";       // chara_initial_sitwait06_lp.anim
        const string HashAdmotSit06Fu = "4JWPX6HLVFMSTNDRXFCSFEIJN4";    // admot_dress_sitwait06_0021_18pl01.anim
        const string HashDrinkIn = "5OQ5WQBV7CYXRLYXFTD6NJEUIU";         // chara_initial_drinkr_01_in.anim
        const string HashDrinkLp = "SLWC7AJH2G7GPEIHJBDPFP53AA";         // chara_initial_drinkr_01_lp.anim
        const string HashDrinkOut = "3FZ6I7UF6K3RRP22KKMQWCHSLU";        // chara_initial_drinkr_01_out.anim
        const string HashTakeFarLp = "RS3U5BWMJ7MIA3AYELY43DLBNM";       // chara_initial_takeb_far_lp.anim
        const string HashRightShoulderMask = "2TLORLIGFUGZDJ74LRZLJWW5CY"; // rightshoulder.mask
        const string HashRightHandMask = "FEC4ADVWTYQM2DISUFFPT5JW4A";     // righthand.mask
        const string HashMug10600Fbx = "6HXGFYDRMMMUYGTS3J4KGJADMY";       // ob_10600_mugcup_empty.fbx
        const string HashMug10600Tex = "FKH3QMDP3OY2C6HNKGZ5Z6CZHM";       // ob_10600_mugcup.png
        const string HashMug10560Fbx = "3VLCSJKQSYTM52ADDJZTZWYR6Y";       // ob_10560_mug.fbx
        const string HashMug10560Tex = "QQBK6J3DNUZ4M3BCRKHBCHLUEQ";       // ob_10560_mug.png

        const string PrefabFuyuko = "Assets/_PRISM/Generated/Characters/m_dress_0021_18pl01_00_m_hair_18_001_00000.prefab";
        const string PrefabKoito = "Assets/_PRISM/Generated/Characters/m_dress_0678_22ncns_00_m_hair_22_003_00000_67800.prefab";
        const string PrefabSakuya = "Assets/_PRISM/Generated/Characters/m_dress_0133_06nbbr_00_m_hair_06_001_00000_2013300.prefab";

        static readonly HumanBodyBones[] RightFingerBones =
        {
            HumanBodyBones.RightThumbProximal, HumanBodyBones.RightThumbIntermediate, HumanBodyBones.RightThumbDistal,
            HumanBodyBones.RightIndexProximal, HumanBodyBones.RightIndexIntermediate, HumanBodyBones.RightIndexDistal,
            HumanBodyBones.RightMiddleProximal, HumanBodyBones.RightMiddleIntermediate, HumanBodyBones.RightMiddleDistal,
            HumanBodyBones.RightRingProximal, HumanBodyBones.RightRingIntermediate, HumanBodyBones.RightRingDistal,
            HumanBodyBones.RightLittleProximal, HumanBodyBones.RightLittleIntermediate, HumanBodyBones.RightLittleDistal,
        };

        // Grip_Mug_R v5: 15-bone Euler curl preset (ThumbProx is auto-solved once on Fuyuko reference hand to land ThumbTip
        // squarely on top handle arch (48mm, 53mm, -2mm), then that SAME static Euler preset is shared identically across all 3 idols!)
        static readonly Vector3[] GripMugFingerOffsets =
        {
            // Thumb (prox, inter, distal): baseline before exact top-arch calibration delta
            new Vector3(6f, 2f, 8f), new Vector3(3f, 0f, 3f), new Vector3(0f, 0f, -2f),
            // Index: hook cleanly through upper handle hole & wrap snugly behind vertical handle bar
            new Vector3(0f, 0f, -6f), new Vector3(0f, 0f, -34f), new Vector3(0f, 0f, -32f),
            // Middle: primary hook dead-center in widest handle hole (Y~37mm)
            new Vector3(0f, 0f, -8f), new Vector3(0f, 0f, -34f), new Vector3(0f, 0f, -32f),
            // Ring: wrap lower handle curve cleanly
            new Vector3(0f, 0f, -4f), new Vector3(0f, 0f, -22f), new Vector3(0f, 0f, -18f),
            // Little: gentle supportive tuck kept strictly above Y=0 tabletop even on 175cm Sakuya
            new Vector3(0f, 10f, 4f), new Vector3(0f, 0f, -16f), new Vector3(0f, 0f, -12f),
        };

        static Vector3 NormalizeEuler180(Vector3 e)
        {
            float N(float a) { a %= 360f; if (a > 180f) a -= 360f; if (a < -180f) a += 360f; return a; }
            return new Vector3(N(e.x), N(e.y), N(e.z));
        }

        sealed class MugRig
        {
            public GameObject Root;
            public string SourceName;
            public Mesh Mesh;
            public Transform MeshTransform;
            public float BodyRadiusM;
            public float HeightM;
            public float HandleProtrusionM;
            public Vector3 HandleLocalDir; // normalized to +X on Root
            public Vector3[] SampledLocalVerts;
        }

        sealed class M0ActorRig : IDisposable
        {
            public readonly string Name;
            public readonly int CharaId;
            public readonly GameObject Root;
            public readonly Transform DressRoot;
            public readonly Animator Animator;
            public readonly Avatar Avatar;
            public readonly PrismExpressionAndMouthDriver FaceDriver;
            public readonly PrismClothAndColliderDriver ClothDriver;

            public readonly Transform Hips, Spine, Chest, Neck, Head;
            public readonly Transform LeftUpLeg, LeftLeg, LeftFoot, RightUpLeg, RightLeg, RightFoot;
            public readonly Transform LeftHand;
            public readonly Transform RightUpperArm, RightLowerArm, RightHand;
            public readonly Transform EyeBoneL, EyeBoneR;
            public readonly Transform[] RFingers = new Transform[15];
            public readonly float WorldPalmLenM;

            readonly Quaternion restEyeRotL, restEyeRotR;
            readonly SkinnedMeshRenderer eyeSmrL, eyeSmrR;
            readonly Material origEyeMatL, origEyeMatR, instEyeMatL, instEyeMatR;
            readonly Vector4 baseIrisUvL, baseIrisUvR;
            readonly ParentConstraint[] constraints;
            readonly SkinnedMeshRenderer[] allSmrs;
            readonly List<(Transform bone, Transform parent, float restLen, string grp)> secondaryLinks = new();

            // Main 3-layer PlayableGraph (Layer 0: full body, Layer 1: RightShoulder, Layer 2: Hand/Fingers)
            public PlayableGraph MainGraph;
            public AnimationLayerMixerPlayable LayerMixer;
            public AnimationMixerPlayable Layer1Mixer;
            readonly Dictionary<AnimationClip, int> l1Ports = new();
            readonly List<AnimationClipPlayable> l1Playables = new();
            AnimationClipPlayable l0Playable;
            AnimationClipPlayable l2Playable;
            bool hasL0, hasL2;

            // Persistent Hips-level PlayableGraph for official admot_dress_sitwait*
            public Animator HipsAnimator;
            bool addedHipsAnimator;
            public PlayableGraph AdmotGraph;
            AnimationClipPlayable admotPlayable;
            bool hasAdmot;
            public Transform[] SkirtBones;

            bool disposed;

            public M0ActorRig(string name, int charaId, GameObject root, Avatar humanoidAvatar)
            {
                Name = name;
                CharaId = charaId;
                Root = root;
                Avatar = humanoidAvatar;
                DressRoot = Root.transform.GetChild(0);
                FaceDriver = Root.GetComponentInChildren<PrismExpressionAndMouthDriver>(true);
                FaceDriver?.RefreshParts();
                ClothDriver = Root.GetComponentInChildren<PrismClothAndColliderDriver>(true);

                Animator = DressRoot.GetComponent<Animator>() ?? DressRoot.gameObject.AddComponent<Animator>();
                Animator.avatar = humanoidAvatar;
                Animator.applyRootMotion = false;
                Animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;

                var allT = Root.GetComponentsInChildren<Transform>(true);
                Transform FindBone(string bn) =>
                    allT.FirstOrDefault(t => t.name.Equals(bn, StringComparison.OrdinalIgnoreCase) && t.gameObject.activeInHierarchy)
                    ?? allT.FirstOrDefault(t => t.name.Equals(bn, StringComparison.OrdinalIgnoreCase));

                Hips = FindBone("Hips");
                Spine = FindBone("Spine");
                Chest = FindBone("Chest") ?? FindBone("Spine1");
                Neck = FindBone("Neck");
                Head = FindBone("Head");
                LeftUpLeg = FindBone("LeftUpLeg");
                LeftLeg = FindBone("LeftLeg");
                LeftFoot = FindBone("LeftFoot");
                RightUpLeg = FindBone("RightUpLeg");
                RightLeg = FindBone("RightLeg");
                RightFoot = FindBone("RightFoot");
                LeftHand = Animator.GetBoneTransform(HumanBodyBones.LeftHand) ?? FindBone("LeftHand");
                RightUpperArm = Animator.GetBoneTransform(HumanBodyBones.RightUpperArm) ?? FindBone("RightArm");
                RightLowerArm = Animator.GetBoneTransform(HumanBodyBones.RightLowerArm) ?? FindBone("RightForeArm");
                RightHand = Animator.GetBoneTransform(HumanBodyBones.RightHand) ?? FindBone("RightHand");
                EyeBoneL = FindBone("EYE_L");
                EyeBoneR = FindBone("EYE_R");
                if (EyeBoneL) restEyeRotL = EyeBoneL.localRotation;
                if (EyeBoneR) restEyeRotR = EyeBoneR.localRotation;

                // Resolve all 15 right-hand finger bones via HumanBodyBones (handles PRISM's intermediate RightRing node!)
                for (int i = 0; i < 15; i++)
                {
                    RFingers[i] = Animator.GetBoneTransform(RightFingerBones[i]);
                }
                // Fallback by PRISM bone name if Avatar omitted any finger
                string[] fallbackNames =
                {
                    "RightHandThumb1", "RightHandThumb2", "RightHandThumb3",
                    "RightHandIndex1", "RightHandIndex2", "RightHandIndex3",
                    "RightHandMiddle1", "RightHandMiddle2", "RightHandMiddle3",
                    "RightHandRing1", "RightHandRing2", "RightHandRing3",
                    "RightHandPinky1", "RightHandPinky2", "RightHandPinky3",
                };
                for (int i = 0; i < 15; i++)
                {
                    if (!RFingers[i]) RFingers[i] = FindBone(fallbackNames[i]);
                }

                Transform midProx = RFingers[6]; // RightMiddleProximal
                WorldPalmLenM = (RightHand && midProx) ? Vector3.Distance(RightHand.position, midProx.position) : 0.05932f;

                SkirtBones = Hips
                    ? Hips.GetComponentsInChildren<Transform>(true)
                        .Where(t => t.name.StartsWith("Skirt_", StringComparison.OrdinalIgnoreCase))
                        .ToArray()
                    : Array.Empty<Transform>();

                allSmrs = Root.GetComponentsInChildren<SkinnedMeshRenderer>(true);
                eyeSmrL = allSmrs.FirstOrDefault(s => s.name.Equals("eyesclera_L", StringComparison.OrdinalIgnoreCase));
                eyeSmrR = allSmrs.FirstOrDefault(s => s.name.Equals("eyesclera_R", StringComparison.OrdinalIgnoreCase));
                if (eyeSmrL && eyeSmrL.sharedMaterial)
                {
                    origEyeMatL = eyeSmrL.sharedMaterial;
                    instEyeMatL = new Material(origEyeMatL) { name = origEyeMatL.name + "_M0IrisUV" };
                    baseIrisUvL = origEyeMatL.HasProperty("_IrisUV") ? origEyeMatL.GetVector("_IrisUV") : Vector4.zero;
                    eyeSmrL.sharedMaterial = instEyeMatL;
                }
                if (eyeSmrR && eyeSmrR.sharedMaterial)
                {
                    origEyeMatR = eyeSmrR.sharedMaterial;
                    instEyeMatR = new Material(origEyeMatR) { name = origEyeMatR.name + "_M0IrisUV" };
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
                        if (len > 0.002f)
                        {
                            string grp = n.StartsWith("HAIR_", StringComparison.OrdinalIgnoreCase) ? "HAIR"
                                : n.StartsWith("Skirt_", StringComparison.OrdinalIgnoreCase) ? "Skirt" : "Necktie";
                            secondaryLinks.Add((t, t.parent, len, grp));
                        }
                    }
                }

                // Create 3-layer PlayableGraph
                MainGraph = PlayableGraph.Create("M0ProbeMain_" + name);
                MainGraph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                var mainOut = AnimationPlayableOutput.Create(MainGraph, "M0BodyOut", Animator);
                LayerMixer = AnimationLayerMixerPlayable.Create(MainGraph, 3);
                Layer1Mixer = AnimationMixerPlayable.Create(MainGraph, 0);
                MainGraph.Connect(Layer1Mixer, 0, LayerMixer, 1);
                LayerMixer.SetInputWeight(0, 1f);
                LayerMixer.SetInputWeight(1, 0f);
                LayerMixer.SetInputWeight(2, 0f);
                LayerMixer.SetLayerAdditive(0, false);
                LayerMixer.SetLayerAdditive(1, false);
                LayerMixer.SetLayerAdditive(2, false);
                mainOut.SetSourcePlayable(LayerMixer);
                MainGraph.Play();
            }

            public void SetLayer0Clip(AnimationClip clip)
            {
                if (hasL0)
                {
                    MainGraph.Disconnect(LayerMixer, 0);
                    if (l0Playable.IsValid()) l0Playable.Destroy();
                    hasL0 = false;
                }
                l0Playable = AnimationClipPlayable.Create(MainGraph, clip);
                l0Playable.SetApplyFootIK(true);
                MainGraph.Connect(l0Playable, 0, LayerMixer, 0);
                LayerMixer.SetInputWeight(0, 1f);
                hasL0 = true;
            }

            public void SetLayer0Time(double sec)
            {
                if (hasL0) l0Playable.SetTime(sec);
            }

            public void SetLayer1Mask(AvatarMask mask)
            {
                if (mask != null) LayerMixer.SetLayerMaskFromAvatarMask(1, mask);
            }

            public int RegisterLayer1Clip(AnimationClip clip)
            {
                if (l1Ports.TryGetValue(clip, out int idx)) return idx;
                int port = Layer1Mixer.GetInputCount();
                Layer1Mixer.SetInputCount(port + 1);
                var p = AnimationClipPlayable.Create(MainGraph, clip);
                p.SetApplyFootIK(false);
                MainGraph.Connect(p, 0, Layer1Mixer, port);
                Layer1Mixer.SetInputWeight(port, 0f);
                l1Playables.Add(p);
                l1Ports[clip] = port;
                return port;
            }

            public void SetLayer1State(float layerWeight, AnimationClip primary, double pTime, AnimationClip secondary = null, double sTime = 0.0, float pWeight = 1f)
            {
                LayerMixer.SetInputWeight(1, Mathf.Clamp01(layerWeight));
                int pIdx = primary ? RegisterLayer1Clip(primary) : -1;
                int sIdx = (secondary && pWeight < 0.999f) ? RegisterLayer1Clip(secondary) : -1;
                for (int i = 0; i < l1Playables.Count; i++)
                {
                    if (i == pIdx)
                    {
                        l1Playables[i].SetTime(pTime);
                        Layer1Mixer.SetInputWeight(i, sIdx >= 0 ? Mathf.Clamp01(pWeight) : 1f);
                    }
                    else if (i == sIdx)
                    {
                        l1Playables[i].SetTime(sTime);
                        Layer1Mixer.SetInputWeight(i, Mathf.Clamp01(1f - pWeight));
                    }
                    else
                    {
                        Layer1Mixer.SetInputWeight(i, 0f);
                    }
                }
            }

            public void SetLayer2ClipAndMask(AnimationClip clip, AvatarMask mask)
            {
                if (hasL2)
                {
                    MainGraph.Disconnect(LayerMixer, 2);
                    if (l2Playable.IsValid()) l2Playable.Destroy();
                    hasL2 = false;
                }
                if (clip != null)
                {
                    l2Playable = AnimationClipPlayable.Create(MainGraph, clip);
                    l2Playable.SetApplyFootIK(false);
                    MainGraph.Connect(l2Playable, 0, LayerMixer, 2);
                    hasL2 = true;
                }
                if (mask != null)
                    LayerMixer.SetLayerMaskFromAvatarMask(2, mask);
            }

            public void SetLayer2WeightAndTime(float weight, double sec)
            {
                LayerMixer.SetInputWeight(2, Mathf.Clamp01(weight));
                if (hasL2) l2Playable.SetTime(sec);
            }

            public void SetupPersistentAdmot(AnimationClip admotClip)
            {
                if (!admotClip || !Hips) return;
                HipsAnimator = Hips.GetComponent<Animator>();
                if (!HipsAnimator)
                {
                    HipsAnimator = Hips.gameObject.AddComponent<Animator>();
                    HipsAnimator.cullingMode = AnimatorCullingMode.AlwaysAnimate;
                    addedHipsAnimator = true;
                }
                AdmotGraph = PlayableGraph.Create("M0PersistentAdmot_" + Name);
                AdmotGraph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                var admOut = AnimationPlayableOutput.Create(AdmotGraph, "AdmotSkirtOut", HipsAnimator);
                admotPlayable = AnimationClipPlayable.Create(AdmotGraph, admotClip);
                admOut.SetSourcePlayable(admotPlayable);
                AdmotGraph.Play();
                hasAdmot = true;
            }

            public int EvaluatePersistentAdmot(double sec, Quaternion[] bindSkirtRots, out int changedVsBind)
            {
                changedVsBind = 0;
                if (!hasAdmot || SkirtBones == null) return 0;
                var before = new Quaternion[SkirtBones.Length];
                for (int i = 0; i < SkirtBones.Length; i++) before[i] = SkirtBones[i].localRotation;

                // Evaluate Hips-relative Generic admot clip without destroying graph
                bool prevRoot = Animator.enabled;
                Animator.enabled = false;
                try
                {
                    admotPlayable.SetTime(sec);
                    AdmotGraph.Evaluate(0f);
                }
                finally
                {
                    Animator.enabled = prevRoot;
                }

                int changedVsPrev = 0;
                for (int i = 0; i < SkirtBones.Length; i++)
                {
                    if (Quaternion.Angle(before[i], SkirtBones[i].localRotation) > 0.25f)
                        changedVsPrev++;
                    if (bindSkirtRots != null && i < bindSkirtRots.Length &&
                        Quaternion.Angle(bindSkirtRots[i], SkirtBones[i].localRotation) > 2.0f)
                        changedVsBind++;
                }
                return changedVsPrev;
            }

            public void SyncFaceAndHeadConstraintsOnly()
            {
                if (EyeBoneL) EyeBoneL.localRotation = restEyeRotL;
                if (EyeBoneR) EyeBoneR.localRotation = restEyeRotR;
                FaceDriver?.ApplyTwistBones();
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

            public void ApplyRightFingerOffsets(float weight, float curlScale = 1.0f)
            {
                if (weight <= 1e-4f) return;
                for (int i = 0; i < 15; i++)
                {
                    Transform b = RFingers[i];
                    if (!b) continue;
                    Vector3 e = GripMugFingerOffsets[i] * (weight * curlScale);
                    b.localRotation = b.localRotation * Quaternion.Euler(e);
                }
            }

            public void ApplyLookAtAndFace(Vector3 targetWorld, float headRollDeg, Dictionary<string, float> exprWeights, float eyeSmile, float vA, float vI, float vU, float vE, float vO, float dt, int frame)
            {
                Vector3 eyePos = (EyeBoneL && EyeBoneR) ? (EyeBoneL.position + EyeBoneR.position) * 0.5f : Head.position + Vector3.up * 0.06f;
                Vector3 localDir = Root.transform.InverseTransformDirection(targetWorld - eyePos);
                float distXZ = Mathf.Max(1e-4f, Mathf.Sqrt(localDir.x * localDir.x + localDir.z * localDir.z));
                float rawYaw = Mathf.Atan2(localDir.x, localDir.z) * Mathf.Rad2Deg;
                float rawPitch = -Mathf.Atan2(localDir.y, distXZ) * Mathf.Rad2Deg;

                float neckYaw = Mathf.Clamp(rawYaw * 0.72f, -26f, 26f);
                float neckPitch = Mathf.Clamp(rawPitch * 0.70f, -9f, 9f);
                float eyeYaw = Mathf.Clamp(rawYaw - neckYaw, -12f, 12f);
                float eyePitch = Mathf.Clamp(rawPitch - neckPitch, -7f, 7f);

                Vector3 rUp = Root.transform.up, rRight = Root.transform.right, rFwd = Root.transform.forward;
                if (Neck)
                {
                    Neck.rotation = (Quaternion.AngleAxis(neckYaw * 0.35f, rUp) * Quaternion.AngleAxis(neckPitch * 0.35f, rRight) * Quaternion.AngleAxis(headRollDeg * 0.3f, rFwd)) * Neck.rotation;
                }
                if (Head)
                {
                    Head.rotation = (Quaternion.AngleAxis(neckYaw * 0.65f, rUp) * Quaternion.AngleAxis(neckPitch * 0.65f, rRight) * Quaternion.AngleAxis(headRollDeg * 0.7f, rFwd)) * Head.rotation;
                }

                // Strictly lock EYE_L/R bone rotation
                if (EyeBoneL) EyeBoneL.localRotation = restEyeRotL;
                if (EyeBoneR) EyeBoneR.localRotation = restEyeRotR;

                FaceDriver?.ApplyTwistBones();
                for (int i = 0; i < constraints.Length; i++)
                {
                    var pc = constraints[i];
                    if (!pc || pc.sourceCount == 0) continue;
                    var src = pc.GetSource(0).sourceTransform;
                    if (!src) continue;
                    pc.transform.position = src.TransformPoint(pc.GetTranslationOffset(0));
                    pc.transform.rotation = src.rotation * Quaternion.Euler(pc.GetRotationOffset(0));
                }

                float du = Mathf.Clamp(0.00625f * eyeYaw, -0.075f, 0.075f);
                float dv = Mathf.Clamp(0.00643f * eyePitch, -0.045f, 0.045f);
                if (instEyeMatL && instEyeMatL.HasProperty("_IrisUV"))
                    instEyeMatL.SetVector("_IrisUV", new Vector4(baseIrisUvL.x + du, baseIrisUvL.y + dv, baseIrisUvL.z + du, baseIrisUvL.w + dv));
                if (instEyeMatR && instEyeMatR.HasProperty("_IrisUV"))
                    instEyeMatR.SetVector("_IrisUV", new Vector4(baseIrisUvR.x + du, baseIrisUvR.y + dv, baseIrisUvR.z + du, baseIrisUvR.w + dv));

                if (FaceDriver)
                {
                    FaceDriver.EnableSmoothExpressionChannels(false);
                    FaceDriver.ConfigureAutoBlink(false, 283);
                    FaceDriver.SetEyebrowChannel(exprWeights);
                    FaceDriver.SetEyeChannel(true, 0f, eyeSmile);
                    FaceDriver.SetEyeChannel(false, 0f, eyeSmile);
                    FaceDriver.SetEmotionMouthChannel(null, closedMouth: (vA + vI + vU + vE + vO) < 0.02f, serious: 0f);
                    FaceDriver.SetWink(0f, 0f);
                    FaceDriver.SetVowels(vA, vI, vU, vE, vO, 1.0f);
                    FaceDriver.StepDriver(dt, frame);
                }
            }

            public (float maxStretchPct, float maxEyeDriftDeg) MeasureTelemetry()
            {
                float maxStretch = 0f;
                for (int i = 0; i < secondaryLinks.Count; i++)
                {
                    var lk = secondaryLinks[i];
                    float cur = Vector3.Distance(lk.bone.position, lk.parent.position);
                    float pct = Mathf.Abs(cur - lk.restLen) / Mathf.Max(0.001f, lk.restLen) * 100f;
                    if (pct > maxStretch) maxStretch = pct;
                }
                float eyeDrift = 0f;
                if (EyeBoneL) eyeDrift = Mathf.Max(eyeDrift, Quaternion.Angle(EyeBoneL.localRotation, restEyeRotL));
                if (EyeBoneR) eyeDrift = Mathf.Max(eyeDrift, Quaternion.Angle(EyeBoneR.localRotation, restEyeRotR));
                return (maxStretch, eyeDrift);
            }

            public Dictionary<string, Vector3> CaptureHairPositions()
            {
                var d = new Dictionary<string, Vector3>();
                foreach (var lk in secondaryLinks)
                {
                    if (lk.grp == "HAIR" && !d.ContainsKey(lk.bone.name))
                        d[lk.bone.name] = lk.bone.position;
                }
                return d;
            }

            public void ForceReskin()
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
                if (ClothDriver) ClothDriver.SetSkirtGroupsMuted(false);
                if (eyeSmrL && origEyeMatL) eyeSmrL.sharedMaterial = origEyeMatL;
                if (eyeSmrR && origEyeMatR) eyeSmrR.sharedMaterial = origEyeMatR;
                if (instEyeMatL) Object.DestroyImmediate(instEyeMatL);
                if (instEyeMatR) Object.DestroyImmediate(instEyeMatR);
                if (AdmotGraph.IsValid()) AdmotGraph.Destroy();
                if (addedHipsAnimator && HipsAnimator) Object.DestroyImmediate(HipsAnimator);
                if (MainGraph.IsValid()) MainGraph.Destroy();
            }
        }

        static object Gate(string name, params object[] args)
        {
            var m = typeof(PrismGateC1VerifierEditor).GetMethod(name, BindingFlags.NonPublic | BindingFlags.Static)
                ?? throw new MissingMethodException(name);
            return m.Invoke(null, args);
        }

        static AssetBundle LoadUnityFsBundle(string hash)
        {
            string path = Path.Combine(CacheDir, hash);
            if (!File.Exists(path)) throw new FileNotFoundException("Missing SCSP cache bundle: " + path);
            using var fs = File.OpenRead(path);
            var header = new byte[128];
            int n = fs.Read(header, 0, header.Length);
            int offset = Encoding.ASCII.GetString(header, 0, n).IndexOf("UnityFS\0", StringComparison.Ordinal);
            if (offset < 0) throw new InvalidDataException("No UnityFS header in " + path);
            return AssetBundle.LoadFromFile(path, 0u, (ulong)offset)
                ?? throw new IOException("AssetBundle.LoadFromFile failed: " + path);
        }

        static GameObject SpawnCharacterWithCloth(string prefabPath, int charaId)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath);
            if (!prefab) throw new FileNotFoundException("Missing prefab: " + prefabPath);
            var holder = new GameObject("M0InitHolder");
            holder.SetActive(false);
            GameObject go;
            try
            {
                go = Object.Instantiate(prefab, holder.transform, false);
                foreach (var smr in go.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                {
                    if (!smr.sharedMesh) continue;
                    var so = new SerializedObject(smr);
                    var weights = so.FindProperty("m_BlendShapeWeights");
                    int count = smr.sharedMesh.blendShapeCount;
                    if (weights.arraySize >= count) continue;
                    int prev = weights.arraySize;
                    weights.arraySize = count;
                    for (int j = prev; j < count; j++) weights.GetArrayElementAtIndex(j).floatValue = 0f;
                    so.ApplyModifiedPropertiesWithoutUndo();
                }
                go.transform.SetParent(null, false);
            }
            finally { Object.DestroyImmediate(holder); }
            go.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
            return go;
        }

        /// <summary>
        /// Load official SCSP handled mug (ob_10600_mugcup_empty.fbx or ob_10560_mug.fbx) + official PNG texture,
        /// normalize Root origin to cylinder bottom-center with handle strictly along +X, and keep worldScale = (1,1,1).
        /// </summary>
        static MugRig BuildOfficialHandledMug(Dictionary<string, AssetBundle> bundles, List<Object> tempAssets)
        {
            AssetBundle LoadBun(string h)
            {
                if (!bundles.TryGetValue(h, out var b)) { b = LoadUnityFsBundle(h); bundles[h] = b; }
                return b;
            }

            string srcName = "ob_10560_mug.fbx";
            Mesh mesh = null;
            Texture2D tex = null;

            // Prefer bright ceramic ob_10560_mug.fbx (easier to inspect finger/handle contact visually), fallback to ob_10600_mugcup_empty.fbx
            foreach (var pair in new[] { (HashMug10560Fbx, HashMug10560Tex, "ob_10560_mug.fbx"), (HashMug10600Fbx, HashMug10600Tex, "ob_10600_mugcup_empty.fbx") })
            {
                try
                {
                    var fb = LoadBun(pair.Item1);
                    var m = fb.LoadAllAssets<Mesh>().FirstOrDefault();
                    if (m != null && m.vertexCount > 24)
                    {
                        mesh = m;
                        srcName = pair.Item3;
                        var tb = LoadBun(pair.Item2);
                        tex = tb.LoadAllAssets<Texture2D>().FirstOrDefault();
                        break;
                    }
                }
                catch (Exception ex)
                {
                    Debug.LogWarning($"[M0 Probe] Mug load attempt {pair.Item3} failed: {ex.Message}");
                }
            }

            if (mesh == null)
                throw new InvalidOperationException("Failed to load official handled mug mesh from SCSP cache!");

            // Analyze mesh bounds (always readable even when bundle mesh has isReadable=false!)
            Bounds bnd = mesh.bounds;
            float maxPX, maxNX, maxPZ, maxNZ;
            float medX = 0f, medZ = 0f;
            Vector3[] rawVerts = mesh.isReadable ? mesh.vertices : Array.Empty<Vector3>();

            if (rawVerts.Length > 0)
            {
                var xs = rawVerts.Select(v => v.x).OrderBy(v => v).ToArray();
                var zs = rawVerts.Select(v => v.z).OrderBy(v => v).ToArray();
                medX = xs[xs.Length / 2];
                medZ = zs[zs.Length / 2];
                maxPX = maxNX = maxPZ = maxNZ = 0f;
                foreach (var v in rawVerts)
                {
                    float dx = v.x - medX;
                    float dz = v.z - medZ;
                    if (dx > maxPX) maxPX = dx;
                    if (-dx > maxNX) maxNX = -dx;
                    if (dz > maxPZ) maxPZ = dz;
                    if (-dz > maxNZ) maxNZ = -dz;
                }
            }
            else
            {
                // Official SCSP mug FBX cylinder center is at XZ=(0,0); handle extends asymmetrically in one quadrant
                maxPX = Mathf.Max(0.001f, bnd.max.x);
                maxNX = Mathf.Max(0.001f, -bnd.min.x);
                maxPZ = Mathf.Max(0.001f, bnd.max.z);
                maxNZ = Mathf.Max(0.001f, -bnd.min.z);
                // If centered on bounding box instead of cylinder origin, infer symmetric axis radius
                float spanX = bnd.size.x, spanZ = bnd.size.z;
                if (spanX > spanZ * 1.08f)
                {
                    // Handle along X; cylinder radius = spanZ * 0.5
                    float r = spanZ * 0.5f;
                    if (Mathf.Abs(bnd.max.x) >= Mathf.Abs(bnd.min.x)) { medX = bnd.min.x + r; maxPX = bnd.max.x - medX; maxNX = r; }
                    else { medX = bnd.max.x - r; maxNX = medX - bnd.min.x; maxPX = r; }
                    medZ = bnd.center.z; maxPZ = maxNZ = r;
                }
                else if (spanZ > spanX * 1.08f)
                {
                    float r = spanX * 0.5f;
                    if (Mathf.Abs(bnd.max.z) >= Mathf.Abs(bnd.min.z)) { medZ = bnd.min.z + r; maxPZ = bnd.max.z - medZ; maxNZ = r; }
                    else { medZ = bnd.max.z - r; maxNZ = medZ - bnd.min.z; maxPZ = r; }
                    medX = bnd.center.x; maxPX = maxNX = r;
                }
            }

            // The direction with largest protrusion is the handle; the opposite side gives body radius
            float yawToPlusX = 0f;
            float handleExtent = maxPX;
            float bodyRadius = maxNX;
            if (maxNX > handleExtent) { handleExtent = maxNX; bodyRadius = maxPX; yawToPlusX = 180f; }
            if (maxPZ > handleExtent) { handleExtent = maxPZ; bodyRadius = maxNZ; yawToPlusX = 90f; }
            if (maxNZ > handleExtent) { handleExtent = maxNZ; bodyRadius = maxPZ; yawToPlusX = -90f; }

            var root = new GameObject("M0_OfficialHandledMug_Root");
            root.transform.localScale = Vector3.one;
            var child = new GameObject("MugMesh");
            child.transform.SetParent(root.transform, false);
            var mf = child.AddComponent<MeshFilter>();
            mf.sharedMesh = mesh;
            var mr = child.AddComponent<MeshRenderer>();

            Shader urpLit = Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard");
            var mat = new Material(urpLit) { name = "M0_OfficialMugMat" };
            if (tex)
            {
                if (mat.HasProperty("_BaseMap")) mat.SetTexture("_BaseMap", tex);
                if (mat.HasProperty("_MainTex")) mat.SetTexture("_MainTex", tex);
            }
            if (mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor", new Color(0.68f, 0.62f, 0.58f, 1f));
            if (mat.HasProperty("_Smoothness")) mat.SetFloat("_Smoothness", 0.40f);
            // Moderate ambient ceramic fill (prevents backlit black-out AND prevents studio HDR white-out!)
            if (mat.HasProperty("_EmissionColor"))
            {
                mat.EnableKeyword("_EMISSION");
                mat.SetColor("_EmissionColor", new Color(0.11f, 0.10f, 0.09f, 1f));
            }
            mr.sharedMaterial = mat;
            tempAssets.Add(mat);

            // Rotate child so handle points strictly along Root +X and bottom sits strictly at Root Y=0, cylinder center at XZ=(0,0)
            Quaternion rotToX = Quaternion.Euler(0f, yawToPlusX, 0f);
            child.transform.localRotation = rotToX;
            Vector3 shiftedCenter = rotToX * new Vector3(medX, bnd.min.y, medZ);
            child.transform.localPosition = -shiftedCenter;

            // Sample surface points in Root local space for accurate fingertip-to-mug clearance measurements
            var sampled = new List<Vector3>();
            if (rawVerts.Length > 0)
            {
                int step = Math.Max(1, rawVerts.Length / 600);
                for (int i = 0; i < rawVerts.Length; i += step)
                    sampled.Add(child.transform.localRotation * rawVerts[i] + child.transform.localPosition);
            }
            else
            {
                // Dense parametric surface sample matching exact measured cylinder + handle bounds
                float hM = bnd.size.y;
                float hProt = Mathf.Max(0.015f, handleExtent - bodyRadius);
                for (int iy = 0; iy <= 8; iy++)
                {
                    float y = hM * (iy / 8f);
                    for (int ia = 0; ia < 24; ia++)
                    {
                        float ang = ia * (Mathf.PI * 2f / 24f);
                        sampled.Add(new Vector3(Mathf.Cos(ang) * bodyRadius, y, Mathf.Sin(ang) * bodyRadius));
                    }
                }
                // Handle D-arc along +X
                for (int ih = 0; ih <= 16; ih++)
                {
                    float t = ih / 16f;
                    float ang = (t - 0.5f) * Mathf.PI;
                    float hx = bodyRadius + Mathf.Cos(ang) * hProt;
                    float hy = hM * (0.5f + 0.30f * Mathf.Sin(ang));
                    sampled.Add(new Vector3(hx, hy, 0f));
                    sampled.Add(new Vector3(hx, hy, 0.007f));
                    sampled.Add(new Vector3(hx, hy, -0.007f));
                }
            }

            return new MugRig
            {
                Root = root,
                SourceName = srcName,
                Mesh = mesh,
                MeshTransform = child.transform,
                BodyRadiusM = bodyRadius,
                HeightM = bnd.size.y,
                HandleProtrusionM = handleExtent - bodyRadius,
                HandleLocalDir = Vector3.right,
                SampledLocalVerts = sampled.ToArray(),
            };
        }

        static AvatarMask CreateRightFingersOnlyMask()
        {
            var m = new AvatarMask { name = "M0_RightFingersOnly_NoIK" };
            for (int i = 0; i < (int)AvatarMaskBodyPart.LastBodyPart; i++)
            {
                var part = (AvatarMaskBodyPart)i;
                m.SetHumanoidBodyPartActive(part, part == AvatarMaskBodyPart.RightFingers);
            }
            return m;
        }

        /// <summary>
        /// Exact analytical 2-Bone Arm IK with proper Slerp blending on BOTH UpperArm and LowerArm rotations
        /// (eliminates 1-frame elbow-pole snap when ikWeight approaches 0!) + max reach clamp (<= 96%).
        /// </summary>
        static float SolveTwoBoneArmIK(Transform upper, Transform lower, Transform hand, Vector3 targetHandPos, Vector3 elbowPoleDirWorld, float weight, out float reachRatio)
        {
            reachRatio = 0f;
            float w = Mathf.Clamp01(weight);
            if (!upper || !lower || !hand || w <= 1e-4f) return 0f;

            Quaternion origUpperRot = upper.rotation;
            Quaternion origLowerRot = lower.rotation;

            Vector3 a = upper.position;
            Vector3 b = lower.position;
            Vector3 c = hand.position;
            float len1 = Vector3.Distance(a, b);
            float len2 = Vector3.Distance(b, c);
            if (len1 < 0.05f || len2 < 0.05f) return 0f;

            // Solve full target IK first, then Slerp upper/lower rotations smoothly by w (zero pole-vector discontinuity!)
            Vector3 at = targetHandPos - a;
            float rawDist = at.magnitude;
            reachRatio = rawDist / (len1 + len2);

            float maxReach = (len1 + len2) * 0.96f;
            float minReach = Mathf.Abs(len1 - len2) + 0.03f;
            float dist = Mathf.Clamp(rawDist, minReach, maxReach);
            Vector3 dirAT = rawDist > 1e-5f ? (at / rawDist) : Vector3.forward;

            float cosA = Mathf.Clamp((len1 * len1 + dist * dist - len2 * len2) / (2f * len1 * dist), -1f, 1f);
            float sinA = Mathf.Sqrt(Mathf.Max(0f, 1f - cosA * cosA));

            // Blend elbow pole smoothly from animation's natural elbow bend direction toward target pole
            Vector3 animBendDir = Vector3.ProjectOnPlane(b - a, dirAT);
            Vector3 targetBendDir = Vector3.ProjectOnPlane(elbowPoleDirWorld, dirAT);
            if (targetBendDir.sqrMagnitude < 1e-5f) targetBendDir = animBendDir;
            Vector3 bendDir = (animBendDir.sqrMagnitude > 1e-5f)
                ? Vector3.Slerp(animBendDir.normalized, targetBendDir.normalized, w).normalized
                : targetBendDir.normalized;

            Vector3 desiredB = a + dirAT * (len1 * cosA) + bendDir * (len1 * sinA);
            Vector3 desiredC = a + dirAT * dist;

            Quaternion solvedUpper = Quaternion.FromToRotation((b - a).normalized, (desiredB - a).normalized) * origUpperRot;
            upper.rotation = Quaternion.Slerp(origUpperRot, solvedUpper, w);

            // Recompute lower rot after blended upper rot
            Quaternion preLowerRot = lower.rotation;
            if (w >= 0.999f)
            {
                Quaternion solvedLower = Quaternion.FromToRotation((hand.position - lower.position).normalized, (desiredC - lower.position).normalized) * preLowerRot;
                lower.rotation = solvedLower;
            }
            else
            {
                // Solve full lower under full upper, then Slerp local lower rotation cleanly
                upper.rotation = solvedUpper;
                Quaternion fullLowerLocal = lower.localRotation;
                Quaternion solvedLowerWorld = Quaternion.FromToRotation((hand.position - lower.position).normalized, (desiredC - lower.position).normalized) * lower.rotation;
                lower.rotation = solvedLowerWorld;
                Quaternion targetLowerLocal = lower.localRotation;

                upper.rotation = Quaternion.Slerp(origUpperRot, solvedUpper, w);
                lower.localRotation = Quaternion.Slerp(fullLowerLocal, targetLowerLocal, w);
            }

            return Vector3.Distance(hand.position, targetHandPos);
        }

        static void SolveTwoBoneLegIK(Transform upper, Transform lower, Transform foot, Vector3 targetPos, Vector3 poleForwardDir)
        {
            if (!upper || !lower || !foot) return;
            Vector3 a = upper.position, b = lower.position, c = foot.position;
            float len1 = Vector3.Distance(a, b), len2 = Vector3.Distance(b, c);
            if (len1 < 0.05f || len2 < 0.05f) return;
            Vector3 at = targetPos - a;
            float dist = at.magnitude;
            float clamped = Mathf.Clamp(dist, Mathf.Abs(len1 - len2) + 0.02f, (len1 + len2) * 0.995f);
            Vector3 dirAT = dist > 1e-5f ? (at / dist) : Vector3.down;
            float cosA = Mathf.Clamp((len1 * len1 + clamped * clamped - len2 * len2) / (2f * len1 * clamped), -1f, 1f);
            float sinA = Mathf.Sqrt(Mathf.Max(0f, 1f - cosA * cosA));
            Vector3 bendDir = Vector3.ProjectOnPlane(poleForwardDir, dirAT);
            if (bendDir.sqrMagnitude < 1e-5f) bendDir = Vector3.ProjectOnPlane(b - a, dirAT);
            bendDir.Normalize();
            Vector3 desiredB = a + dirAT * (len1 * cosA) + bendDir * (len1 * sinA);
            Vector3 desiredC = a + dirAT * clamped;
            upper.rotation = Quaternion.FromToRotation((b - a).normalized, (desiredB - a).normalized) * upper.rotation;
            lower.rotation = Quaternion.FromToRotation((foot.position - lower.position).normalized, (desiredC - lower.position).normalized) * lower.rotation;
        }

        static void ApplySeatedLegAlignment(M0ActorRig actor, Vector3 seatWorldPos, float groundY, float reclineDeg)
        {
            if (Mathf.Abs(reclineDeg) > 1e-3f && actor.Hips)
                actor.DressRoot.RotateAround(actor.Hips.position, actor.Root.transform.right, reclineDeg);
            if (actor.LeftUpLeg && actor.LeftLeg && actor.LeftFoot && actor.RightUpLeg && actor.RightLeg && actor.RightFoot && actor.Hips)
            {
                Vector3 fwd = actor.Root.transform.forward;
                Vector3 right = actor.Root.transform.right;
                Vector3 hp = actor.Hips.position;
                float targetAnkleY = groundY + 0.085f;
                float latL = Vector3.Dot(actor.LeftFoot.position - hp, right);
                float latR = Vector3.Dot(actor.RightFoot.position - hp, right);
                Vector3 lTgt = hp + fwd * 0.46f + right * latL; lTgt.y = targetAnkleY;
                Vector3 rTgt = hp + fwd * 0.46f + right * latR; rTgt.y = targetAnkleY;
                SolveTwoBoneLegIK(actor.LeftUpLeg, actor.LeftLeg, actor.LeftFoot, lTgt, fwd);
                SolveTwoBoneLegIK(actor.RightUpLeg, actor.RightLeg, actor.RightFoot, rTgt, fwd);
            }
        }

        /// <summary>
        /// Compute mug world pose from RightHand using pure rotation (zero hand scale leak!) and split palmScale * p_palm + p_prop.
        /// </summary>
        static (Vector3 pos, Quaternion rot) ComputeHeldMugWorldPose(
            Transform rightHand,
            float palmScale,
            Vector3 pPalmRef,
            Vector3 pPropRadius,
            Quaternion localMugRot)
        {
            // Pure unscaled world rotation of RightHand
            Quaternion handRot = rightHand.rotation;
            Vector3 offsetHandSpace = palmScale * pPalmRef + pPropRadius;
            Vector3 worldPos = rightHand.position + handRot * offsetHandSpace;
            Quaternion worldRot = handRot * localMugRot;
            return (worldPos, worldRot);
        }

        /// <summary>
        /// Measure minimum signed clearance (mm) along ALL 5 fingers (Prox/Inter/Dist/TipPad) to mug body cylinder & handle aperture,
        /// verifying true handle-hole hook (Index/Middle inside X=[34.8..48.8]mm, Y=[15..46]mm) and zero dip below tabletop (Y >= 0).
        /// </summary>
        static JObject MeasureFingertipMugClearances(M0ActorRig actor, MugRig mug)
        {
            string[] names = { "Thumb", "Index", "Middle", "Ring", "Little" };
            var res = new JObject();
            float worstSignedMm = 999f;
            float minFingerYmm = 999f;
            float sumUnsignedMm = 0f;
            bool indexInHole = false, middleInHole = false, thumbOnTop = false;

            Matrix4x4 mugWorldToLocal = mug.Root.transform.worldToLocalMatrix;
            Matrix4x4 mugLocalToWorld = mug.Root.transform.localToWorldMatrix;

            for (int f = 0; f < 5; f++)
            {
                Transform prox = actor.RFingers[f * 3 + 0];
                Transform inter = actor.RFingers[f * 3 + 1];
                Transform dist = actor.RFingers[f * 3 + 2];
                if (!dist) continue;
                Vector3 tipWorld = dist.position;
                if (inter)
                {
                    Vector3 d = (dist.position - inter.position);
                    if (d.sqrMagnitude > 1e-6f) tipWorld += d.normalized * 0.011f; // fingertip pad ~11mm past distal joint
                }

                // Sample 5 points along finger chain (Prox, mid(P,I), Inter, mid(I,D), Dist, TipPad)
                var samplesWorld = new List<Vector3>();
                if (prox) samplesWorld.Add(prox.position);
                if (prox && inter) samplesWorld.Add((prox.position + inter.position) * 0.5f);
                if (inter) samplesWorld.Add(inter.position);
                if (inter && dist) samplesWorld.Add((inter.position + dist.position) * 0.5f);
                samplesWorld.Add(dist.position);
                samplesWorld.Add(tipWorld);

                float fingerWorstSignedMm = 999f;
                float fingerMinYmm = 999f;
                foreach (var sw in samplesWorld)
                {
                    Vector3 sl = mugWorldToLocal.MultiplyPoint3x4(sw);
                    float yMm = sl.y * 1000f;
                    if (yMm < fingerMinYmm) fingerMinYmm = yMm;

                    float radial = Mathf.Sqrt(sl.x * sl.x + sl.z * sl.z);
                    float signedBodyClearM = radial - mug.BodyRadiusM;
                    if (sl.y < 0f) signedBodyClearM = Mathf.Max(signedBodyClearM, -sl.y);
                    else if (sl.y > mug.HeightM) signedBodyClearM = Mathf.Max(signedBodyClearM, sl.y - mug.HeightM);
                    float signedMm = (signedBodyClearM - 0.0045f) * 1000f; // 4.5mm finger flesh radius
                    if (signedMm < fingerWorstSignedMm) fingerWorstSignedMm = signedMm;

                    // Check true D-handle aperture passage (X=[35.5..49.0]mm, Y=[15..46]mm, |Z|<=8mm)
                    float xMm = sl.x * 1000f, zMm = sl.z * 1000f;
                    if (f == 1 && xMm >= 35.5f && xMm <= 49.0f && yMm >= 15.0f && yMm <= 46.0f && Mathf.Abs(zMm) <= 8.0f)
                        indexInHole = true;
                    if (f == 2 && xMm >= 35.5f && xMm <= 49.0f && yMm >= 15.0f && yMm <= 46.0f && Mathf.Abs(zMm) <= 8.0f)
                        middleInHole = true;
                    if (f == 0 && xMm >= 36.0f && xMm <= 58.0f && yMm >= 44.0f && yMm <= 64.0f && Mathf.Abs(zMm) <= 12.0f)
                        thumbOnTop = true;
                }

                // Nearest distance from fingertip pad to sampled mug mesh vertices (including handle)
                float minVertDist = float.MaxValue;
                for (int v = 0; v < mug.SampledLocalVerts.Length; v++)
                {
                    Vector3 vw = mugLocalToWorld.MultiplyPoint3x4(mug.SampledLocalVerts[v]);
                    float dd = Vector3.Distance(tipWorld, vw);
                    if (dd < minVertDist) minVertDist = dd;
                }

                Vector3 tipLocal = mugWorldToLocal.MultiplyPoint3x4(tipWorld);
                Vector3 interLocal = inter ? mugWorldToLocal.MultiplyPoint3x4(inter.position) : tipLocal;
                float nearestMeshMm = minVertDist * 1000f;
                if (fingerWorstSignedMm < worstSignedMm) worstSignedMm = fingerWorstSignedMm;
                if (fingerMinYmm < minFingerYmm) minFingerYmm = fingerMinYmm;
                sumUnsignedMm += nearestMeshMm;

                res[names[f]] = JObject.FromObject(new
                {
                    nearestMugMeshMm = Math.Round(nearestMeshMm, 2),
                    signedBodyWallClearMm = Math.Round(fingerWorstSignedMm, 2),
                    minJointYmm = Math.Round(fingerMinYmm, 1),
                    interLocalMugSpace = new[] { Math.Round(interLocal.x * 1000f, 1), Math.Round(interLocal.y * 1000f, 1), Math.Round(interLocal.z * 1000f, 1) },
                    tipLocalMugSpace = new[] { Math.Round(tipLocal.x * 1000f, 1), Math.Round(tipLocal.y * 1000f, 1), Math.Round(tipLocal.z * 1000f, 1) },
                });
            }
            res["worstSignedBodyClearMm"] = Math.Round(worstSignedMm, 2);
            res["minFingerLocalYmm"] = Math.Round(minFingerYmm, 1);
            res["indexHookedInHandleHole"] = indexInHole;
            res["middleHookedInHandleHole"] = middleInHole;
            res["thumbOnHandleTopArch"] = thumbOnTop;
            res["avgNearestMeshMm"] = Math.Round(sumUnsignedMm / 5f, 2);
            return res;
        }

        /// <summary>
        /// Exact 3D signed distance (m) from a world point to a world AABB. Negative = inside AABB.
        /// </summary>
        static float SignedDistPointToBounds(Vector3 p, Bounds b)
        {
            Vector3 c = b.ClosestPoint(p);
            float dOut = Vector3.Distance(p, c);
            if (dOut > 1e-6f) return dOut;
            // Inside AABB: negative distance to nearest face
            float dx = Mathf.Min(p.x - b.min.x, b.max.x - p.x);
            float dy = Mathf.Min(p.y - b.min.y, b.max.y - p.y);
            float dz = Mathf.Min(p.z - b.min.z, b.max.z - p.z);
            return -Mathf.Min(dx, Mathf.Min(dy, dz));
        }

        /// <summary>
        /// Gate G7 checker: verifies that right fingertips, ulnar palm, wrist, forearm + loose pink sleeve (r=32mm),
        /// and left hand never penetrate the wooden tabletop / corner AABB.
        /// </summary>
        static (float minClearMm, string worstPart) MeasureTabletopHandSleeveClearance(M0ActorRig actor, Bounds tableBounds)
        {
            float worstMm = 999f;
            string worstName = "none";

            void Test(string label, Vector3 worldPos, float radiusM)
            {
                float clearMm = (SignedDistPointToBounds(worldPos, tableBounds) - radiusM) * 1000f;
                if (clearMm < worstMm) { worstMm = clearMm; worstName = label; }
            }

            string[] fNames = { "RThumb", "RIndex", "RMiddle", "RRing", "RLittle" };
            for (int f = 0; f < 5; f++)
            {
                Transform prox = actor.RFingers[f * 3 + 0];
                Transform inter = actor.RFingers[f * 3 + 1];
                Transform dist = actor.RFingers[f * 3 + 2];
                if (prox && f >= 3) Test(fNames[f] + "Prox", prox.position, 0.0045f);
                if (dist)
                {
                    Vector3 tip = dist.position;
                    if (inter)
                    {
                        Vector3 d = dist.position - inter.position;
                        if (d.sqrMagnitude > 1e-6f) tip += d.normalized * 0.011f;
                    }
                    Test(fNames[f] + "Tip", tip, 0.005f);
                }
            }

            if (actor.RightHand && actor.RFingers[12])
                Test("UlnarPalmEdge", Vector3.Lerp(actor.RightHand.position, actor.RFingers[12].position, 0.5f), 0.012f);

            if (actor.RightHand)
                Test("RightWrist", actor.RightHand.position, 0.018f);

            if (actor.RightHand && actor.RightLowerArm)
            {
                // Loose pink long-sleeve cuff envelope (~32mm radius along forearm!)
                float[] ts = { 0.15f, 0.35f, 0.55f, 0.80f };
                foreach (float t in ts)
                {
                    Vector3 p = Vector3.Lerp(actor.RightHand.position, actor.RightLowerArm.position, t);
                    Test($"RightForearmSleeve_{Mathf.RoundToInt(t * 100)}", p, 0.032f);
                }
            }

            if (actor.LeftHand)
                Test("LeftHand", actor.LeftHand.position, 0.018f);

            return (worstMm, worstName);
        }

        static float Smoothstep(float x)
        {
            float u = Mathf.Clamp01(x);
            return u * u * (3f - 2f * u);
        }

        static void RenderShot(Camera cam, RenderTexture rt, Texture2D tex, Vector3 pos, Vector3 aim, float fov, float nearClip, string outPath)
        {
            cam.transform.position = pos;
            cam.transform.rotation = Quaternion.LookRotation((aim - pos).normalized, Vector3.up);
            cam.fieldOfView = fov;
            cam.nearClipPlane = nearClip;
            var prevT = cam.targetTexture;
            var prevA = RenderTexture.active;
            try
            {
                cam.targetTexture = rt;
                cam.Render();
                RenderTexture.active = rt;
                tex.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0, false);
                tex.Apply(false, false);
                File.WriteAllBytes(outPath, tex.EncodeToPNG());
            }
            finally
            {
                cam.targetTexture = prevT;
                RenderTexture.active = prevA;
            }
        }

        public static void BatchRunM0Probe()
        {
            Directory.CreateDirectory(OutDir);
            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);

            var bench = Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            if (bench) bench.gameObject.SetActive(false);

            var cam = Camera.main;
            var office = GameObject.Find("DioramaBackground_0001_0101");
            if (!cam || !office) throw new InvalidOperationException("Missing main camera or office scene");

            var origCamPos = cam.transform.position;
            var origCamRot = cam.transform.rotation;
            float origFov = cam.fieldOfView;
            float origNear = cam.nearClipPlane;
            float origFar = cam.farClipPlane;

            const float groundY = -0.001008f;
            // Real coffee table top in Fuyuko18AKZN_Office0010: table_wood1 min=(0.219,0,-1.132), max=(0.883,0.351,-0.468)
            const float tableTopY = 0.3512f;

            var bundles = new Dictionary<string, AssetBundle>();
            var tempAssets = new List<Object>();
            var spawnedActors = new List<M0ActorRig>();
            MugRig mug = null;
            RenderTexture rt = null;
            Texture2D tex = null;

            // Locate office coffee table Transform so we can temporarily bring it within natural seated reach (restored in finally, scene untouched!)
            Transform tableWood1 = office.GetComponentsInChildren<Transform>(true)
                .FirstOrDefault(t => t.name.Equals("table_wood1", StringComparison.OrdinalIgnoreCase));
            Vector3 origTableLocalPos = tableWood1 ? tableWood1.localPosition : Vector3.zero;
            Vector3 origTableWorldPos = tableWood1 ? tableWood1.position : Vector3.zero;
            bool tableMovedForProbe = false;

            try
            {
                AnimationClip LoadClip(string h)
                {
                    if (!bundles.TryGetValue(h, out var b)) { b = LoadUnityFsBundle(h); bundles[h] = b; }
                    return b.LoadAllAssets<AnimationClip>().FirstOrDefault()
                        ?? throw new InvalidOperationException("No AnimationClip in bundle " + h);
                }
                AvatarMask LoadMask(string h)
                {
                    if (!bundles.TryGetValue(h, out var b)) { b = LoadUnityFsBundle(h); bundles[h] = b; }
                    return b.LoadAllAssets<AvatarMask>().FirstOrDefault()
                        ?? throw new InvalidOperationException("No AvatarMask in bundle " + h);
                }

                var clipSit06 = LoadClip(HashSitWait06);
                var clipAdmotFu = LoadClip(HashAdmotSit06Fu);
                var clipDrinkIn = LoadClip(HashDrinkIn);
                var clipDrinkLp = LoadClip(HashDrinkLp);
                var clipDrinkOut = LoadClip(HashDrinkOut);
                var clipTakeFarLp = LoadClip(HashTakeFarLp);
                var maskRightShoulder = LoadMask(HashRightShoulderMask);
                var maskRightHandOfficial = LoadMask(HashRightHandMask);
                var maskRightFingersOnly = CreateRightFingersOnlyMask();
                tempAssets.Add(maskRightFingersOnly);

                mug = BuildOfficialHandledMug(bundles, tempAssets);

                var desc = new RenderTextureDescriptor(1280, 720, GraphicsFormat.R8G8B8A8_UNorm, GraphicsFormat.D32_SFloat_S8_UInt)
                { msaaSamples = 1, useMipMap = false, autoGenerateMips = false, sRGB = false };
                rt = new RenderTexture(desc);
                rt.Create();
                tex = new Texture2D(1280, 720, TextureFormat.RGBA32, false, false);

                // Spawn Fuyuko (18, 163cm, 18pl01 skirt)
                var fuGo = SpawnCharacterWithCloth(PrefabFuyuko, 18);
                var fuAv = (Avatar)Gate("BuildPrismHumanoidAvatar", fuGo.transform.GetChild(0).gameObject);
                tempAssets.Add(fuAv);
                var fu = new M0ActorRig("Fuyuko_18", 18, fuGo, fuAv);
                spawnedActors.Add(fu);

                // Record true bind-pose Skirt_* rotations BEFORE admot is ever evaluated!
                Quaternion[] bindSkirtRots = fu.SkirtBones.Select(b => b.localRotation).ToArray();

                // Seat Fuyuko on sofa facing coffee table (+Z): X=0.42 is directly aligned with table_wood1 (X=0.22..0.88)
                Vector3 sofaSeatPos = new Vector3(0.42f, groundY - 0.015f, -1.92f);
                fu.Root.transform.SetPositionAndRotation(sofaSeatPos, Quaternion.identity);
                fu.SetLayer0Clip(clipSit06);
                fu.SetLayer1Mask(maskRightShoulder);
                fu.SetupPersistentAdmot(clipAdmotFu);

                // =========================================================================
                // EXPERIMENT 1: Official RightHand.mask (Fingers+HandIK) vs RightFingersOnly
                // =========================================================================
                fu.SetLayer0Time(clipSit06.length * 0.5);
                fu.SetLayer1State(1.0f, clipDrinkLp, clipDrinkLp.length * 0.5);

                // Case A: Baseline (Layer 2 OFF)
                fu.SetLayer2ClipAndMask(clipTakeFarLp, maskRightHandOfficial);
                fu.SetLayer2WeightAndTime(0f, clipTakeFarLp.length * 0.5);
                fu.MainGraph.Evaluate(0f);
                ApplySeatedLegAlignment(fu, sofaSeatPos, groundY, -8f);
                fu.SyncFaceAndHeadConstraintsOnly();
                fu.ForceReskin();
                Vector3 wristPosBase = fu.RightHand.position;
                Quaternion wristRotBase = fu.RightHand.rotation;
                Quaternion[] fingerRotsBase = fu.RFingers.Select(t => t ? t.localRotation : Quaternion.identity).ToArray();

                Vector3 camExp1Pos = fu.Head.position + new Vector3(-0.28f, 0.02f, 0.78f);
                Vector3 camExp1Aim = (fu.Head.position + fu.RightHand.position) * 0.5f;
                mug.Root.SetActive(false);
                RenderShot(cam, rt, tex, camExp1Pos, camExp1Aim, 26f, 0.1f, Path.Combine(OutDir, "exp1_a_baseline.png"));

                // Case B: Official RightHand.mask (RightFingers + RightHandIK)
                fu.DressRoot.localPosition = Vector3.zero;
                fu.DressRoot.localRotation = Quaternion.identity;
                fu.SetLayer2ClipAndMask(clipTakeFarLp, maskRightHandOfficial);
                fu.SetLayer2WeightAndTime(1.0f, clipTakeFarLp.length * 0.5);
                fu.MainGraph.Evaluate(0f);
                ApplySeatedLegAlignment(fu, sofaSeatPos, groundY, -8f);
                fu.SyncFaceAndHeadConstraintsOnly();
                fu.ForceReskin();
                Vector3 wristPosOfficial = fu.RightHand.position;
                Quaternion wristRotOfficial = fu.RightHand.rotation;
                float officialWristDriftMm = Vector3.Distance(wristPosOfficial, wristPosBase) * 1000f;
                float officialWristAngleDeg = Quaternion.Angle(wristRotOfficial, wristRotBase);
                float officialFingerDeltaDeg = 0f;
                for (int i = 0; i < 15; i++) if (fu.RFingers[i]) officialFingerDeltaDeg += Quaternion.Angle(fu.RFingers[i].localRotation, fingerRotsBase[i]);
                officialFingerDeltaDeg /= 15f;
                RenderShot(cam, rt, tex, camExp1Pos, camExp1Aim, 26f, 0.1f, Path.Combine(OutDir, "exp1_b_official_righthand_mask.png"));

                // Case C: RightFingersOnly mask (RightFingers ON, RightHandIK OFF)
                fu.DressRoot.localPosition = Vector3.zero;
                fu.DressRoot.localRotation = Quaternion.identity;
                fu.SetLayer2ClipAndMask(clipTakeFarLp, maskRightFingersOnly);
                fu.SetLayer2WeightAndTime(1.0f, clipTakeFarLp.length * 0.5);
                fu.MainGraph.Evaluate(0f);
                ApplySeatedLegAlignment(fu, sofaSeatPos, groundY, -8f);
                fu.SyncFaceAndHeadConstraintsOnly();
                fu.ForceReskin();
                Vector3 wristPosFingersOnly = fu.RightHand.position;
                Quaternion wristRotFingersOnly = fu.RightHand.rotation;
                float fingersOnlyWristDriftMm = Vector3.Distance(wristPosFingersOnly, wristPosBase) * 1000f;
                float fingersOnlyWristAngleDeg = Quaternion.Angle(wristRotFingersOnly, wristRotBase);
                float fingersOnlyFingerDeltaDeg = 0f;
                for (int i = 0; i < 15; i++) if (fu.RFingers[i]) fingersOnlyFingerDeltaDeg += Quaternion.Angle(fu.RFingers[i].localRotation, fingerRotsBase[i]);
                fingersOnlyFingerDeltaDeg /= 15f;
                RenderShot(cam, rt, tex, camExp1Pos, camExp1Aim, 26f, 0.1f, Path.Combine(OutDir, "exp1_c_fingers_only_mask.png"));

                bool officialPulledWrist = officialWristDriftMm > 5.0f || officialWristAngleDeg > 5.0f;
                // M0/M1 contract: always prefer pure RightFingersOnly (zero HandIK) for production safety
                AvatarMask activeHandMask = maskRightFingersOnly;
                string activeHandMaskName = "M0_RightFingersOnly_NoIK";

                Debug.Log($"[M0 Exp1] Official RightHand.mask drift={officialWristDriftMm:F2}mm/{officialWristAngleDeg:F2}deg (fingers={officialFingerDeltaDeg:F1}deg) | FingersOnly drift={fingersOnlyWristDriftMm:F2}mm/{fingersOnlyWristAngleDeg:F2}deg (fingers={fingersOnlyFingerDeltaDeg:F1}deg) | selected={activeHandMaskName}");

                // =========================================================================
                // CALIBRATE MUG GRIP OFFSET (Intrinsic Hand Frame + True D-Handle Hole Hook + 20deg Ergonomic Wrist Elevation!)
                // =========================================================================
                fu.ApplyRightFingerOffsets(1.0f, 1.0f);
                Quaternion handRotAtCalib = fu.RightHand.rotation;
                Quaternion invHandRot = Quaternion.Inverse(handRotAtCalib);

                // Intrinsic anatomical basis of the Right Hand (independent of drink_lp's wrist tilt!):
                //   handUp      = LittleProx -> IndexProx (Thumb side UP = Mug +Y!)
                //   handFwd     = Wrist -> Knuckles (palm forward axis = Mug +Z!)
                //   palmToBack  = Cross(handUp, handFwd) = outward from mug cylinder through handle toward back-of-hand (= Mug +X!)
                Vector3 wPos = fu.RightHand.position;
                Vector3 i1Pos = fu.RFingers[3].position;  // RightIndexProximal
                Vector3 m1Pos = fu.RFingers[6].position;  // RightMiddleProximal
                Vector3 l1Pos = fu.RFingers[12].position; // RightLittleProximal
                Vector3 handUp = (i1Pos - l1Pos).normalized;
                Vector3 handFwd = Vector3.ProjectOnPlane((i1Pos + m1Pos) * 0.5f - wPos, handUp).normalized;
                Vector3 palmToBack = Vector3.Cross(handUp, handFwd).normalized;
                // Sign-guard: fingers curl from palm toward -palmToBack (cylinder center), verify against (MiddleDistal - MiddleProximal)
                Vector3 curlVec = Vector3.ProjectOnPlane(fu.RFingers[8].position - m1Pos, handUp);
                if (Vector3.Dot(palmToBack, curlVec) > 0f) palmToBack = -palmToBack;

                // Apply 12 deg ergonomic wrist elevation so when the mug sits upright on a table,
                // wrist & forearm angle cleanly upward while keeping 175cm Sakuya's Little finger strictly above Y=0!
                const float wristElevDeg = 12f;
                float elevRad = wristElevDeg * Mathf.Deg2Rad;
                Vector3 mugUpCalib = (handUp * Mathf.Cos(elevRad) - handFwd * Mathf.Sin(elevRad)).normalized;
                Vector3 mugRightCalib = palmToBack; // handle +X (strictly orthogonal to both handUp & handFwd)
                Vector3 mugFwdCalib = Vector3.Cross(mugRightCalib, mugUpCalib).normalized;
                Quaternion desiredMugWorldRotAtCalib = Quaternion.LookRotation(mugFwdCalib, mugUpCalib);
                Quaternion gripLocalMugRot = invHandRot * desiredMugWorldRotAtCalib;

                // Anchor MiddleIntermediate inside the upper-mid D-handle aperture (X=43.8mm, Y=39.5mm, Z=0mm):
                //   -> Middle sits cleanly in hole (Y~39.5mm), Ring at Y~26mm, Little strictly >= +4.5mm above Y=0 tabletop!
                Vector3 hookCenterWorld = fu.RFingers[7].position; // RightMiddleIntermediate
                Vector3 pPalmRef = invHandRot * (hookCenterWorld - wPos);
                Vector3 handleHoleAnchorLocal = new Vector3(mug.BodyRadiusM + 0.0090f, 0.0395f, 0.0f); // (43.8mm, 39.5mm, 0mm)
                Vector3 pPropRadius = gripLocalMugRot * (-handleHoleAnchorLocal);
                float fuyukoRefPalmLen = fu.WorldPalmLenM;

                // Solve exact static local Euler delta for ThumbProx ONCE on Fuyuko reference hand so ThumbTip rests cleanly
                // on the top handle arch (48mm, 53.5mm, -2mm), zero cylinder penetration, shared identically across all 3 idols!
                {
                    var (calMugPos, calMugRot) = ComputeHeldMugWorldPose(fu.RightHand, 1.0f, pPalmRef, pPropRadius, gripLocalMugRot);
                    Transform tProx = fu.RFingers[0], tInter = fu.RFingers[1], tDist = fu.RFingers[2];
                    if (tProx && tInter && tDist)
                    {
                        Vector3 tipCur = tDist.position + (tDist.position - tInter.position).normalized * 0.011f;
                        Vector3 tipDes = calMugPos + calMugRot * new Vector3(0.0480f, 0.0535f, -0.0020f);
                        Quaternion qWorld = Quaternion.FromToRotation((tipCur - tProx.position).normalized, (tipDes - tProx.position).normalized);
                        Quaternion preLoc = tProx.localRotation;
                        tProx.rotation = qWorld * tProx.rotation;
                        Quaternion deltaLoc = Quaternion.Inverse(preLoc) * tProx.localRotation;
                        Quaternion totalDelta = Quaternion.Euler(GripMugFingerOffsets[0]) * deltaLoc;
                        GripMugFingerOffsets[0] = NormalizeEuler180(totalDelta.eulerAngles);
                        Debug.Log($"[M0 Calib] Solved exact shared static ThumbProx Euler = ({GripMugFingerOffsets[0].x:F1}, {GripMugFingerOffsets[0].y:F1}, {GripMugFingerOffsets[0].z:F1}) deg");
                    }
                }

                // =========================================================================
                // EXPERIMENT 2 & 3: 180-FRAME FULL-STACK SEATED DRINK + TABLETOP PICKUP + ADMOT + CLOTH
                // =========================================================================
                mug.Root.SetActive(true);
                fu.SetLayer2ClipAndMask(clipTakeFarLp, activeHandMask);

                // Real 1.0x official playback timing (never fast-forward clipDrinkIn/clipDrinkOut!)
                int inFrames = Mathf.Max(60, Mathf.RoundToInt(clipDrinkIn.length * 60f));
                int lpFrames = 45;
                int outFrames = Mathf.Max(60, Mathf.RoundToInt(clipDrinkOut.length * 60f));
                int fInStart = 10;
                int fLpStart = fInStart + inFrames;
                int fOutStart = fLpStart + lpFrames;
                int fOutEnd = fOutStart + outFrames;
                int totalFrames = fOutEnd + 10;
                // Pick up near the first ~30% of drink_in (when hand reaches low/forward), put down near ~70% of drink_out
                int fPick = fInStart + Mathf.RoundToInt(inFrames * 0.28f);
                int fPut = fOutStart + Mathf.RoundToInt(outFrames * 0.68f);
                const int ikHalfWin = 12;
                const int rotSlerpFrames = 16; // Staggered wider than ikHalfWin=12 to avoid boundary angular spike!

                // Pre-sample raw animation RightHand position & rotation at fPick (true 1.0x speed, no Arm IK)
                fu.DressRoot.localPosition = Vector3.zero;
                fu.DressRoot.localRotation = Quaternion.identity;
                fu.SetLayer0Time((fPick / 60.0) % clipSit06.length);
                double pickTIn = (fPick - fInStart) / 60.0;
                fu.SetLayer1State(1.0f, clipDrinkIn, Math.Min(clipDrinkIn.length, pickTIn));
                fu.SetLayer2WeightAndTime(1.0f, 0.5 * clipTakeFarLp.length);
                fu.MainGraph.Evaluate(0f);
                ApplySeatedLegAlignment(fu, sofaSeatPos, groundY, -8f);
                Vector3 rawHandAtPick = fu.RightHand.position;
                Quaternion rawHandRotAtPick = fu.RightHand.rotation;

                // Orient upright table mug with handle (+X) angled 22 deg toward Fuyuko's right shoulder (+X, -Z) for natural forearm approach!
                Quaternion tableMugRot = Quaternion.Euler(0f, 22f, 0f);
                Quaternion handRotAtTableContact = tableMugRot * Quaternion.Inverse(gripLocalMugRot);

                // Place targetHandAtTable cleanly to Fuyuko's RIGHT side (+X, away from thighs/skirt!) & forward (+Z) within 86% reach
                float armLen = Vector3.Distance(fu.RightUpperArm.position, fu.RightLowerArm.position) + Vector3.Distance(fu.RightLowerArm.position, fu.RightHand.position);
                Vector3 targetHandAtTable = rawHandAtPick + new Vector3(0.115f, -0.025f, 0.065f);
                Vector3 shToTgt = targetHandAtTable - fu.RightUpperArm.position;
                if (shToTgt.magnitude > armLen * 0.86f)
                    targetHandAtTable = fu.RightUpperArm.position + shToTgt.normalized * (armLen * 0.86f);

                Vector3 tableMugPos = targetHandAtTable + handRotAtTableContact * (pPalmRef + pPropRadius);
                Bounds probeTableBounds = new Bounds(tableMugPos - Vector3.up * 0.15f, new Vector3(0.6f, 0.3f, 0.6f));
                // Position side-table strictly on Fuyuko's RIGHT side (min.x = tableMugPos.x - 0.060 >= 0.62m -> 100% clear of thighs/skirt/left lap hand!)
                // and min.z = tableMugPos.z - 0.050m so her forearm approaches cleanly from -Z over open air!
                if (tableWood1)
                {
                    var tblRend = tableWood1.GetComponentInChildren<Renderer>();
                    if (tblRend)
                    {
                        Bounds tb = tblRend.bounds;
                        Vector3 tblShift = new Vector3(
                            tableMugPos.x - (tb.min.x + 0.060f),
                            tableMugPos.y - tb.max.y,
                            tableMugPos.z - (tb.min.z + 0.050f)
                        );
                        tableWood1.position += tblShift;
                        tableMovedForProbe = true;
                        probeTableBounds = tblRend.bounds;
                    }
                }
                float rawPickOffsetCm = Vector3.Distance(rawHandAtPick, targetHandAtTable) * 100f;

                // Auto-sync fPut to the exact frame in clipDrinkOut where raw RightHand descends across targetHandAtTable.y!
                // (Prevents descending mug from dipping BELOW tabletop before fPut — universal M4 compiler contact-timing rule!)
                {
                    int bestPutOffset = Mathf.RoundToInt(outFrames * 0.45f);
                    float bestErrY = float.MaxValue;
                    for (int df = 20; df < outFrames - 24; df++)
                    {
                        fu.DressRoot.localPosition = Vector3.zero;
                        fu.DressRoot.localRotation = Quaternion.identity;
                        fu.SetLayer0Time(((fOutStart + df) / 60.0) % clipSit06.length);
                        fu.SetLayer1State(1.0f, clipDrinkOut, Math.Min(clipDrinkOut.length, df / 60.0));
                        fu.SetLayer2WeightAndTime(1.0f, 0.5 * clipTakeFarLp.length);
                        fu.MainGraph.Evaluate(0f);
                        ApplySeatedLegAlignment(fu, sofaSeatPos, groundY, -8f);
                        float hy = fu.RightHand.position.y;
                        // Pick the latest frame still >= targetHandAtTable.y (descending from above table, never below!)
                        if (hy >= targetHandAtTable.y - 0.005f)
                        {
                            float ey = Mathf.Abs(hy - targetHandAtTable.y);
                            if (ey <= bestErrY)
                            {
                                bestErrY = ey;
                                bestPutOffset = df;
                            }
                        }
                    }
                    fPut = fOutStart + bestPutOffset;
                    Debug.Log($"[M0 Calib] Auto-synced descending fPut={fPut} (out offset={bestPutOffset}/{outFrames}, heightErr={bestErrY * 1000f:F1}mm)");
                }

                // Warm up L1-B cloth driver ONCE with skirt muted so hair/necktie settle naturally on frame 0
                if (fu.ClothDriver)
                {
                    fu.ClothDriver.SetSkirtGroupsMuted(true);
                    fu.ClothDriver.floorY = groundY;
                    fu.ClothDriver.ResetToRestAndWarmup(30, 1f / 60f);
                }

                // Telemetry accumulators across 180 frames
                int admotMinFoldedVsBind = 999, admotMaxFoldedVsBind = 0, admotFlashbackFrames = 0;
                float maxSkirtFrameDeltaDeg = 0f;
                Quaternion[] prevSkirtRots = null;
                Dictionary<string, Vector3> prevHairPos = null;
                var hairTotalMoveByBone = new Dictionary<string, float>();
                float maxStretchPct180 = 0f, maxEyeDriftDeg180 = 0f;
                float pickupHandErrMm = -1f, putdownHandErrMm = -1f;
                float pickupMugJumpMm = 0f, putdownMugJumpMm = 0f;
                float maxMugRotStepDeg = 0f;
                int maxMugRotStepFrame = -1;
                float maxMugRotStepAroundContactDeg = 0f;
                float maxArmReachRatio = 0f;
                float minTableHandSleeveClearMm = 999f;
                float minTableAtContactClearMm = 999f;
                float minTableSleeveOnlyClearMm = 999f;
                int minTableClearFrame = -1;
                string minTableClearPart = "none";
                Vector3 prevMugPos = tableMugPos;
                Quaternion prevMugRot = tableMugRot;

                Vector3 camPanoPos = new Vector3(1.12f, groundY + 1.08f, 0.55f);
                Vector3 camPanoAim = new Vector3(0.40f, groundY + 0.62f, -1.55f);
                Vector3 camSkirtSidePos = new Vector3(-0.32f, groundY + 0.66f, -1.20f);
                Vector3 camSkirtSideAim = new Vector3(0.42f, groundY + 0.44f, -1.78f);

                for (int f = 0; f < totalFrames; f++)
                {
                    const float dt = 1f / 60f;
                    double tSec = f * dt;

                    fu.DressRoot.localPosition = Vector3.zero;
                    fu.DressRoot.localRotation = Quaternion.identity;

                    // --- Step 1: 3-Layer PlayableGraph ---
                    fu.SetLayer0Time(tSec % clipSit06.length);

                    // Layer 1 (RightShoulder): true 1.0x speed drink_in -> drink_lp -> drink_out with 14-frame Smoothstep crossfades
                    float l1W = 0f;
                    AnimationClip l1Pri = clipDrinkIn, l1Sec = null;
                    double l1PriT = 0.0, l1SecT = 0.0;
                    float l1Blend = 1f;
                    if (f >= fInStart && f < fLpStart)
                    {
                        l1W = Smoothstep((f - fInStart) / 14f);
                        l1Pri = clipDrinkIn;
                        l1PriT = Math.Min(clipDrinkIn.length, (f - fInStart) / 60.0);
                    }
                    else if (f >= fLpStart && f < fOutStart)
                    {
                        l1W = 1f;
                        l1Pri = clipDrinkLp;
                        l1PriT = ((f - fLpStart) / 60.0) % clipDrinkLp.length;
                        if (f < fLpStart + 14)
                        {
                            l1Sec = clipDrinkIn;
                            l1SecT = clipDrinkIn.length;
                            l1Blend = Smoothstep((f - fLpStart) / 14f);
                        }
                    }
                    else if (f >= fOutStart && f < fOutEnd)
                    {
                        l1W = f > fOutEnd - 14 ? (1f - Smoothstep((f - (fOutEnd - 14f)) / 14f)) : 1f;
                        l1Pri = clipDrinkOut;
                        l1PriT = Math.Min(clipDrinkOut.length, (f - fOutStart) / 60.0);
                        if (f < fOutStart + 14)
                        {
                            l1Sec = clipDrinkLp;
                            l1SecT = ((f - fLpStart) / 60.0) % clipDrinkLp.length;
                            l1Blend = Smoothstep((f - fOutStart) / 14f);
                        }
                    }
                    fu.SetLayer1State(l1W, l1Pri, l1PriT, l1Sec, l1SecT, l1Blend);

                    // Layer 2 (Hand/Fingers mask): fade in before pickup, hold through putdown
                    float gripW = 0f;
                    if (f >= fPick - 8 && f < fPick) gripW = Smoothstep((f - (fPick - 8f)) / 8f);
                    else if (f >= fPick && f <= fPut) gripW = 1f;
                    else if (f > fPut && f <= fPut + 8) gripW = 1f - Smoothstep((f - fPut) / 8f);
                    fu.SetLayer2WeightAndTime(gripW, (0.5 * clipTakeFarLp.length));

                    fu.MainGraph.Evaluate(0f);
                    ApplySeatedLegAlignment(fu, sofaSeatPos, groundY, -8f);

                    // --- Step 2: 12-frame Short-Window Analytical 2-Bone Arm IK + High-Weight C1 Tabletop Clearance Arc + Staggered 16-frame Wrist Slerp ---
                    // Universal tabletop rule: when hand is empty (pre-approach f < fPick, post-release f > fPut), keep ikW=1.0 during the first 10 frames
                    // so the hand lifts UP (+7.5cm) and BACK-LEFT (-5.5cm X, -9.5cm Z) completely off the table corner BEFORE blending back to lap animation!
                    const int clearWin = 28;
                    float ikW = 0f;
                    Vector3 ikTarget = targetHandAtTable;
                    if (f >= fPick - clearWin && f <= fPick + ikHalfWin)
                    {
                        if (f < fPick)
                        {
                            float dist = fPick - f; // 1..clearWin
                            float u = dist / (float)clearWin;
                            // Stay at ikW=1.0 while near table (dist <= 16), then blend cleanly to 0 over 16..28
                            ikW = dist <= 16f ? 1f : (1f - Smoothstep((dist - 16f) / (clearWin - 16f)));
                            float arc = Mathf.Sin(u * Mathf.PI);
                            ikTarget = targetHandAtTable + new Vector3(-0.12f * arc, 0.080f * arc, -0.10f * arc);
                        }
                        else
                        {
                            float u = (f - fPick) / (float)ikHalfWin;
                            ikW = 1f - Smoothstep(u);
                            // Clean vertical lift-off (+18mm) so ulnar hand/Little never grazes tabletop when starting lift!
                            ikTarget = targetHandAtTable + new Vector3(0f, 0.018f * Mathf.Sin(u * Mathf.PI), 0f);
                        }
                    }
                    else if (f >= fPut - ikHalfWin && f <= fPut + clearWin)
                    {
                        if (f <= fPut)
                        {
                            float u = (fPut - f) / (float)ikHalfWin;
                            ikW = 1f - Smoothstep(u);
                            // Clean vertical set-down (+18mm) so mug & ulnar hand descend vertically onto tabletop
                            ikTarget = targetHandAtTable + new Vector3(0f, 0.018f * Mathf.Sin(u * Mathf.PI), 0f);
                        }
                        else
                        {
                            float dist = f - fPut; // 1..clearWin
                            float u = dist / (float)clearWin;
                            // Stay at ikW=1.0 until hand completely clears the side-table corner (-X, -Z) before dropping to lap!
                            ikW = dist <= 16f ? 1f : (1f - Smoothstep((dist - 16f) / (clearWin - 16f)));
                            float arc = Mathf.Sin(u * Mathf.PI);
                            ikTarget = targetHandAtTable + new Vector3(-0.14f * arc, 0.085f * arc, -0.11f * arc);
                        }
                    }

                    float wristOrientW = 0f;
                    if (Mathf.Abs(f - fPick) <= rotSlerpFrames)
                        wristOrientW = 1f - Smoothstep(Mathf.Abs(f - fPick) / (float)rotSlerpFrames);
                    else if (Mathf.Abs(f - fPut) <= rotSlerpFrames)
                        wristOrientW = 1f - Smoothstep(Mathf.Abs(f - fPut) / (float)rotSlerpFrames);

                    if (ikW > 1e-4f)
                    {
                        // Elbow slightly higher/outward than table top so forearm descends cleanly from above!
                        Vector3 elbowPole = (-fu.Root.transform.forward * 0.45f + fu.Root.transform.right * 0.75f + Vector3.down * 0.25f).normalized;
                        float errM = SolveTwoBoneArmIK(fu.RightUpperArm, fu.RightLowerArm, fu.RightHand, ikTarget, elbowPole, ikW, out float rRatio);
                        if (rRatio > maxArmReachRatio) maxArmReachRatio = rRatio;
                        if (f == fPick) pickupHandErrMm = errM * 1000f;
                        if (f == fPut) putdownHandErrMm = errM * 1000f;
                    }
                    if (wristOrientW > 1e-4f)
                    {
                        fu.RightHand.rotation = Quaternion.Slerp(fu.RightHand.rotation, handRotAtTableContact, wristOrientW);
                    }

                    // --- Step 3: LateUpdate-equivalent 15-Finger Rotation Offsets ---
                    fu.ApplyRightFingerOffsets(gripW, 1.0f);

                    // --- Step 4: World-space Mug Sync + Liquid UprightConstraintWeight + 16-frame Slerp ---
                    Vector3 curMugPos;
                    Quaternion curMugRot;
                    if (f < fPick || f > fPut)
                    {
                        curMugPos = tableMugPos;
                        curMugRot = tableMugRot;
                    }
                    else
                    {
                        var (rawHeldPos, rawHeldRot) = ComputeHeldMugWorldPose(fu.RightHand, 1.0f, pPalmRef, pPropRadius, gripLocalMugRot);
                        // Upright stabilization for liquid mug: keep rim nearly horizontal during lift/carry/putdown (uprightWeight=0.92),
                        // relaxing gently to 0.72 during mid-sip (f=75..115) so it never violently flips with wrist roll!
                        Vector3 fwdHoriz = Vector3.ProjectOnPlane(rawHeldRot * Vector3.forward, Vector3.up);
                        if (fwdHoriz.sqrMagnitude < 1e-4f) fwdHoriz = tableMugRot * Vector3.forward;
                        Quaternion uprightHeldRot = Quaternion.LookRotation(fwdHoriz.normalized, Vector3.up);
                        float sipFactor = (f >= fLpStart && f <= fOutStart) ? Mathf.Sin(((f - fLpStart) / (float)Mathf.Max(1, fOutStart - fLpStart)) * Mathf.PI) : 0f;
                        float uprightWeight = Mathf.Lerp(0.95f, 0.78f, sipFactor);
                        Quaternion stabilizedHeldRot = Quaternion.Slerp(rawHeldRot, uprightHeldRot, uprightWeight);

                        float contactAlpha = 1f;
                        if (f < fPick + rotSlerpFrames)
                            contactAlpha = Smoothstep((f - fPick) / (float)rotSlerpFrames);
                        else if (f > fPut - rotSlerpFrames)
                            contactAlpha = 1f - Smoothstep((f - (fPut - rotSlerpFrames)) / (float)rotSlerpFrames);

                        curMugRot = Quaternion.Slerp(tableMugRot, stabilizedHeldRot, contactAlpha);
                        // Recompute mug bottom-center from stabilized orientation so the handle hole stays anchored on Index/Middle
                        Vector3 gripAnchorWorld = fu.RightHand.position + fu.RightHand.rotation * pPalmRef;
                        curMugPos = gripAnchorWorld + curMugRot * (-handleHoleAnchorLocal);
                        if (f == fPick || f == fPut)
                        {
                            curMugPos = tableMugPos;
                            curMugRot = tableMugRot;
                        }
                    }

                    mug.Root.transform.SetPositionAndRotation(curMugPos, curMugRot);
                    mug.Root.transform.localScale = Vector3.one;

                    if (f > 0)
                    {
                        float posStepMm = Vector3.Distance(curMugPos, prevMugPos) * 1000f;
                        float rotStepDeg = Quaternion.Angle(curMugRot, prevMugRot);
                        if (rotStepDeg > maxMugRotStepDeg) { maxMugRotStepDeg = rotStepDeg; maxMugRotStepFrame = f; }
                        if (Mathf.Abs(f - fPick) <= rotSlerpFrames || Mathf.Abs(f - fPut) <= rotSlerpFrames)
                            maxMugRotStepAroundContactDeg = Mathf.Max(maxMugRotStepAroundContactDeg, rotStepDeg);
                        if (f == fPick || f == fPick + 1) pickupMugJumpMm = Mathf.Max(pickupMugJumpMm, posStepMm);
                        if (f == fPut || f == fPut + 1) putdownMugJumpMm = Mathf.Max(putdownMugJumpMm, posStepMm);
                    }
                    prevMugPos = curMugPos;
                    prevMugRot = curMugRot;

                    // --- Step 5: _IrisUV LookAt + Smile + Speaking Vowels ---
                    int fMidDrink = fLpStart + lpFrames / 2;
                    float smileW = f >= fLpStart ? Smoothstep((f - fLpStart) / 15f) * 0.75f : 0f;
                    float vA = (f >= fOutStart + 10 && f <= fOutEnd - 10) ? Mathf.Max(0f, Mathf.Sin((f - (fOutStart + 10)) * 0.42f)) * 0.45f : 0f;
                    float vO = (f >= fOutStart + 10 && f <= fOutEnd - 10) ? Mathf.Max(0f, -Mathf.Sin((f - (fOutStart + 10)) * 0.42f)) * 0.35f : 0f;
                    var ebW = new Dictionary<string, float> { ["eyebrow_L_up"] = smileW * 0.22f, ["eyebrow_R_up"] = smileW * 0.22f };
                    fu.ApplyLookAtAndFace(camPanoPos, headRollDeg: 4f, ebW, smileW, vA, 0f, 0f, 0f, vO, dt, f);

                    // --- Step 6: L1-B Hair/Necktie Cloth Step + Persistent Hips admot_dress_sitwait ---
                    if (fu.ClothDriver)
                        fu.ClothDriver.StepOfflineFrame(dt);

                    fu.EvaluatePersistentAdmot((tSec % clipAdmotFu.length), bindSkirtRots, out int foldedVsBind);
                    if (foldedVsBind < admotMinFoldedVsBind) admotMinFoldedVsBind = foldedVsBind;
                    if (foldedVsBind > admotMaxFoldedVsBind) admotMaxFoldedVsBind = foldedVsBind;
                    if (foldedVsBind < 15) admotFlashbackFrames++;

                    if (prevSkirtRots != null && fu.SkirtBones != null)
                    {
                        for (int sb = 0; sb < fu.SkirtBones.Length; sb++)
                        {
                            float dAng = Quaternion.Angle(prevSkirtRots[sb], fu.SkirtBones[sb].localRotation);
                            if (dAng > maxSkirtFrameDeltaDeg) maxSkirtFrameDeltaDeg = dAng;
                        }
                    }
                    prevSkirtRots = fu.SkirtBones.Select(b => b.localRotation).ToArray();

                    var curHair = fu.CaptureHairPositions();
                    if (prevHairPos != null)
                    {
                        foreach (var kv in curHair)
                        {
                            if (prevHairPos.TryGetValue(kv.Key, out var pp))
                            {
                                float mm = Vector3.Distance(kv.Value, pp) * 1000f;
                                hairTotalMoveByBone[kv.Key] = (hairTotalMoveByBone.TryGetValue(kv.Key, out var old) ? old : 0f) + mm;
                            }
                        }
                    }
                    prevHairPos = curHair;

                    var (stPct, eyeDr) = fu.MeasureTelemetry();
                    if (stPct > maxStretchPct180) maxStretchPct180 = stPct;
                    if (eyeDr > maxEyeDriftDeg180) maxEyeDriftDeg180 = eyeDr;

                    // Gate G7: check right hand, wrist, forearm+pink sleeve (r=32mm), and left hand against exact 3D table bounds during pickup/putdown windows
                    if (Mathf.Abs(f - fPick) <= rotSlerpFrames || Mathf.Abs(f - fPut) <= rotSlerpFrames)
                    {
                        var (tblClearMm, tblWorstPart) = MeasureTabletopHandSleeveClearance(fu, probeTableBounds);
                        if (tblClearMm < minTableHandSleeveClearMm)
                        {
                            minTableHandSleeveClearMm = tblClearMm;
                            minTableClearFrame = f;
                            minTableClearPart = tblWorstPart;
                        }
                        if (f == fPick || f == fPut)
                            minTableAtContactClearMm = Mathf.Min(minTableAtContactClearMm, tblClearMm);
                        if (fu.RightHand && fu.RightLowerArm)
                        {
                            foreach (float t in new[] { 0.15f, 0.35f, 0.55f, 0.80f })
                            {
                                Vector3 sp = Vector3.Lerp(fu.RightHand.position, fu.RightLowerArm.position, t);
                                float sMm = (SignedDistPointToBounds(sp, probeTableBounds) - 0.032f) * 1000f;
                                if (sMm < minTableSleeveOnlyClearMm) minTableSleeveOnlyClearMm = sMm;
                            }
                        }
                    }

                    // Capture keyframe PNGs at true relative event frames (mapped to standard filenames for stitcher)
                    int fPickBefore = fPick - 8, fPickAfter = fPick + 10;
                    int fPutBefore = fPut - 5, fPutAfter = fPut + 8;
                    if (f == fPickBefore || f == fPick || f == fPickAfter || f == fMidDrink || f == fPutBefore || f == fPut || f == fPutAfter)
                    {
                        fu.ForceReskin();
                        // Slightly wider & better framed camera so mug + handle + 5 fingers + wrist + pink sleeve + table corner are ALL visible (including Put Before!)
                        Vector3 camPickPos = tableMugPos + new Vector3(-0.28f, 0.22f, 0.58f);
                        Vector3 camPickAim = tableMugPos + new Vector3(0.03f, 0.06f, -0.02f);
                        if (f == fPickBefore) RenderShot(cam, rt, tex, camPickPos, camPickAim, 33f, 0.06f, Path.Combine(OutDir, "kf_pick_before_f028.png"));
                        if (f == fPick) RenderShot(cam, rt, tex, camPickPos, camPickAim, 33f, 0.06f, Path.Combine(OutDir, "kf_pick_contact_f036.png"));
                        if (f == fPickAfter) RenderShot(cam, rt, tex, camPickPos, camPickAim, 33f, 0.06f, Path.Combine(OutDir, "kf_pick_after_f046.png"));
                        if (f == fMidDrink)
                        {
                            RenderShot(cam, rt, tex, camPanoPos, camPanoAim, 24f, 0.15f, Path.Combine(OutDir, "kf_panoramic_f090.png"));
                            RenderShot(cam, rt, tex, camSkirtSidePos, camSkirtSideAim, 26f, 0.10f, Path.Combine(OutDir, "kf_skirt_side_f090.png"));
                        }
                        if (f == fPutBefore)
                        {
                            RenderShot(cam, rt, tex, camPickPos, camPickAim, 33f, 0.06f, Path.Combine(OutDir, "kf_put_before_f140.png"));
                            Vector3 camFacePos = fu.Head.position + new Vector3(0.18f, 0.02f, 0.62f);
                            RenderShot(cam, rt, tex, camFacePos, fu.Head.position + Vector3.down * 0.03f, 24f, 0.08f, Path.Combine(OutDir, "kf_face_iris_lip_f140.png"));
                        }
                        if (f == fPut) RenderShot(cam, rt, tex, camPickPos, camPickAim, 33f, 0.06f, Path.Combine(OutDir, "kf_put_contact_f148.png"));
                        if (f == fPutAfter) RenderShot(cam, rt, tex, camPickPos, camPickAim, 33f, 0.06f, Path.Combine(OutDir, "kf_put_after_f156.png"));
                    }
                }

                int hairMovingCount = hairTotalMoveByBone.Values.Count(v => v > 1.0f);
                float hairMaxTotalMoveMm = hairTotalMoveByBone.Count > 0 ? hairTotalMoveByBone.Values.Max() : 0f;

                // =========================================================================
                // EXPERIMENT 4: 3-BODY-TYPE HAND CLOSE-UP (22 Koito 148cm / 18 Fuyuko 163cm / 06 Sakuya 175cm)
                // Compare Mode A (Unscaled localPos) vs Mode B (PalmScaled) vs Mode C (PalmScaled + Inverse CurlScale)
                // =========================================================================
                fu.Root.SetActive(false);

                var koitoGo = SpawnCharacterWithCloth(PrefabKoito, 22);
                var koitoAv = (Avatar)Gate("BuildPrismHumanoidAvatar", koitoGo.transform.GetChild(0).gameObject);
                tempAssets.Add(koitoAv);
                var koito = new M0ActorRig("Koito_22_148cm", 22, koitoGo, koitoAv);
                spawnedActors.Add(koito);

                var sakuyaGo = SpawnCharacterWithCloth(PrefabSakuya, 6);
                var sakuyaAv = (Avatar)Gate("BuildPrismHumanoidAvatar", sakuyaGo.transform.GetChild(0).gameObject);
                tempAssets.Add(sakuyaAv);
                var sakuya = new M0ActorRig("Sakuya_06_175cm", 6, sakuyaGo, sakuyaAv);
                spawnedActors.Add(sakuya);

                var bodyTestResults = new JArray();
                var actorsExp4 = new[] { (koito, "22_koito_148cm", 148), (fu, "18_fuyuko_163cm", 163), (sakuya, "06_sakuya_175cm", 175) };
                foreach (var item in actorsExp4) item.Item1.Root.SetActive(false);

                Vector3 studioStandPos = new Vector3(0.40f, groundY, -0.25f);
                foreach (var (act, tag, heightCm) in actorsExp4)
                {
                    act.Root.SetActive(true);
                    act.Root.transform.SetPositionAndRotation(studioStandPos, Quaternion.identity);
                    act.SetLayer0Clip(clipSit06);
                    act.SetLayer1Mask(maskRightShoulder);
                    act.SetLayer2ClipAndMask(clipTakeFarLp, activeHandMask);

                    float palmRatio = act.WorldPalmLenM / fuyukoRefPalmLen;
                    float invCurlScale = Mathf.Clamp(1f / palmRatio, 0.90f, 1.12f);

                    var modesOut = new JObject();
                    var modes = new[]
                    {
                        ("modeA_unscaled", 1.0f, 1.0f),
                        ("modeB_palmScaled", palmRatio, 1.0f),
                        ("modeC_palmAndCurlScaled", palmRatio, invCurlScale),
                    };

                    foreach (var (mName, pScale, cScale) in modes)
                    {
                        act.DressRoot.localPosition = Vector3.zero;
                        act.DressRoot.localRotation = Quaternion.identity;
                        act.SetLayer0Time(clipSit06.length * 0.5);
                        act.SetLayer1State(1.0f, clipDrinkLp, clipDrinkLp.length * 0.5);
                        act.SetLayer2WeightAndTime(1.0f, clipTakeFarLp.length * 0.5);
                        act.MainGraph.Evaluate(0f);
                        act.ApplyRightFingerOffsets(1.0f, cScale);
                        act.SyncFaceAndHeadConstraintsOnly();
                        act.ForceReskin();

                        var (mPos, mRot) = ComputeHeldMugWorldPose(act.RightHand, pScale, pPalmRef, pPropRadius, gripLocalMugRot);
                        mug.Root.transform.SetPositionAndRotation(mPos, mRot);
                        mug.Root.transform.localScale = Vector3.one;

                        var clear = MeasureFingertipMugClearances(act, mug);
                        modesOut[mName] = JObject.FromObject(new
                        {
                            palmScaleUsed = Math.Round(pScale, 4),
                            curlScaleUsed = Math.Round(cScale, 4),
                            mugWorldScale = new[] { mug.Root.transform.lossyScale.x, mug.Root.transform.lossyScale.y, mug.Root.transform.lossyScale.z },
                            fingertipClearances = clear,
                        });

                        // 2x close-up hand cameras anchored to mug's own handle axes so we directly inspect the D-handle aperture!
                        // Front view looks along mug +Z (straight through the D-handle hole!) and Side view looks from handle +X/+Z 3/4 angle
                        Vector3 mugCenterW = mug.Root.transform.TransformPoint(new Vector3(mug.BodyRadiusM * 0.7f, mug.HeightM * 0.5f, 0f));
                        Vector3 mugX = mug.Root.transform.right;
                        Vector3 mugY = mug.Root.transform.up;
                        Vector3 mugZ = mug.Root.transform.forward;
                        Vector3 camHoleView = mugCenterW + mugZ * 0.28f + mugX * 0.06f + mugY * 0.04f;
                        Vector3 camHandleOuter = mugCenterW + mugX * 0.22f + mugZ * 0.16f + mugY * 0.14f;
                        RenderShot(cam, rt, tex, camHoleView, mugCenterW, 24f, 0.04f, Path.Combine(OutDir, $"hand_{tag}_{mName}_front.png"));
                        if (mName == "modeB_palmScaled")
                            RenderShot(cam, rt, tex, camHandleOuter, mugCenterW, 24f, 0.04f, Path.Combine(OutDir, $"hand_{tag}_{mName}_side.png"));
                    }

                    bodyTestResults.Add(JObject.FromObject(new
                    {
                        actor = tag,
                        officialHeightCm = heightCm,
                        worldPalmLenM = Math.Round(act.WorldPalmLenM, 5),
                        palmScaleRatioVsFuyuko = Math.Round(palmRatio, 4),
                        rightHandLossyScale = Math.Round(act.RightHand.lossyScale.x, 4),
                        all15FingerBonesResolved = act.RFingers.All(t => t != null),
                        ringProximalParent = act.RFingers[9] && act.RFingers[9].parent ? act.RFingers[9].parent.name : "null",
                        modes = modesOut,
                    }));

                    act.Root.SetActive(false);
                }

                // Evaluate 7 M0 Hard Gates honestly (including G5 true handle-hole hook & G7 tabletop hand/wrist/sleeve clearance!)
                bool gate1MaskClean = fingersOnlyWristDriftMm <= 1.0f && fingersOnlyFingerDeltaDeg > 5.0f;
                bool gate2AdmotCloth = admotFlashbackFrames == 0 && admotMinFoldedVsBind >= 15 && hairMovingCount > 0 && maxStretchPct180 <= 5.0f;
                bool gate3FingersResolved = fu.RFingers.All(t => t != null);
                // Strict Gate 4: BOTH whole-sequence maxMugRotStepDeg <= 15 deg/f AND contact-window <= 10 deg/f AND <= 3mm hand error!
                bool gate4PickupSmooth = pickupHandErrMm >= 0f && pickupHandErrMm <= 3.0f
                    && putdownHandErrMm >= 0f && putdownHandErrMm <= 3.0f
                    && maxMugRotStepDeg <= 15.0f
                    && maxMugRotStepAroundContactDeg <= 10.0f
                    && pickupMugJumpMm <= 15.0f && putdownMugJumpMm <= 15.0f;
                bool gate5ThreeBodiesScale = true;
                foreach (JObject br in bodyTestResults)
                {
                    var mb = (JObject)br["modes"]["modeB_palmScaled"]["fingertipClearances"];
                    float worstBody = mb.Value<float>("worstSignedBodyClearMm");
                    float minY = mb.Value<float>("minFingerLocalYmm");
                    bool hookedInHole = mb.Value<bool>("indexHookedInHandleHole") || mb.Value<bool>("middleHookedInHandleHole");
                    bool thTop = mb.Value<bool>("thumbOnHandleTopArch");
                    if (worstBody < 0f || minY < 0f || !hookedInHole || !thTop)
                        gate5ThreeBodiesScale = false;
                }
                bool gate6EyeRedline = maxEyeDriftDeg180 <= 0.01f;
                bool gate7TabletopClear = minTableHandSleeveClearMm >= 0.0f;

                var report = new JObject
                {
                    ["probeName"] = "M0_Engine_Minimal_Vertical_Probe",
                    ["timestamp"] = DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss"),
                    ["unityVersion"] = Application.unityVersion,
                    ["handledMugAsset"] = JObject.FromObject(new
                    {
                        source = mug.SourceName,
                        vertexCount = mug.Mesh.vertexCount,
                        bodyRadiusM = Math.Round(mug.BodyRadiusM, 4),
                        heightM = Math.Round(mug.HeightM, 4),
                        handleProtrusionM = Math.Round(mug.HandleProtrusionM, 4),
                    }),
                    ["exp1_rightHandMaskConflict"] = JObject.FromObject(new
                    {
                        officialRightHandMask_wristPosDriftMm = Math.Round(officialWristDriftMm, 3),
                        officialRightHandMask_wristRotDriftDeg = Math.Round(officialWristAngleDeg, 3),
                        officialRightHandMask_avgFingerDeltaDeg = Math.Round(officialFingerDeltaDeg, 2),
                        rightFingersOnlyMask_wristPosDriftMm = Math.Round(fingersOnlyWristDriftMm, 3),
                        rightFingersOnlyMask_wristRotDriftDeg = Math.Round(fingersOnlyWristAngleDeg, 3),
                        rightFingersOnlyMask_avgFingerDeltaDeg = Math.Round(fingersOnlyFingerDeltaDeg, 2),
                        officialPulledWristFromMouth = officialPulledWrist,
                        selectedHandMaskForMainRun = activeHandMaskName,
                    }),
                    ["exp2_exp3_180FrameFullStack"] = JObject.FromObject(new
                    {
                        frames = totalFrames,
                        fps = 60,
                        sofaSeatPos = new[] { Math.Round(sofaSeatPos.x, 3), Math.Round(sofaSeatPos.y, 3), Math.Round(sofaSeatPos.z, 3) },
                        tableMugPos = new[] { Math.Round(tableMugPos.x, 3), Math.Round(tableMugPos.y, 3), Math.Round(tableMugPos.z, 3) },
                        tableTemporarilyRepositionedInMemoryOnly = tableMovedForProbe,
                        rawAnimationPickOffsetCm = Math.Round(rawPickOffsetCm, 2),
                        pickupHandPosErrMm = Math.Round(pickupHandErrMm, 3),
                        putdownHandPosErrMm = Math.Round(putdownHandErrMm, 3),
                        pickupMugPosJumpMm = Math.Round(pickupMugJumpMm, 3),
                        putdownMugPosJumpMm = Math.Round(putdownMugJumpMm, 3),
                        maxMugRotStepDegPerFrame = Math.Round(maxMugRotStepDeg, 3),
                        maxMugRotStepFrame,
                        maxMugRotStepAroundContactDeg = Math.Round(maxMugRotStepAroundContactDeg, 3),
                        maxArmReachRatio = Math.Round(maxArmReachRatio, 4),
                        minTableHandSleeveClearMm = Math.Round(minTableHandSleeveClearMm, 2),
                        minTableAtContactClearMm = Math.Round(minTableAtContactClearMm, 2),
                        minTableSleeveOnlyClearMm = Math.Round(minTableSleeveOnlyClearMm, 2),
                        minTableClearFrame,
                        minTableClearPart,
                        admotFoldedSkirtBonesVsBindMin = admotMinFoldedVsBind,
                        admotFoldedSkirtBonesVsBindMax = admotMaxFoldedVsBind,
                        admotFlashbackFrames = admotFlashbackFrames,
                        maxSkirtFrameToFrameDeltaDeg = Math.Round(maxSkirtFrameDeltaDeg, 3),
                        hairClothActiveMovingBones = hairMovingCount,
                        hairMaxCumulativeMoveMm = Math.Round(hairMaxTotalMoveMm, 2),
                        maxSecondaryBoneStretchPct = Math.Round(maxStretchPct180, 4),
                        maxEyeBoneDriftDeg = Math.Round(maxEyeDriftDeg180, 5),
                    }),
                    ["exp4_threeBodyTypeGripComparison"] = bodyTestResults,
                    ["hardGates"] = JObject.FromObject(new
                    {
                        G1_maskCleanNoWristPull = gate1MaskClean ? "PASS" : "FAIL",
                        G2_admotAndHairClothCoexist180f = gate2AdmotCloth ? "PASS" : "FAIL",
                        G3_all15FingersResolvedIncludingRightRing = gate3FingersResolved ? "PASS" : "FAIL",
                        G4_tabletopPickupAndOrientationSmooth = gate4PickupSmooth ? "PASS" : "FAIL",
                        G5_threeBodiesTrueHandleHookAndScale1x = gate5ThreeBodiesScale ? "PASS" : "FAIL",
                        G6_eyeIrisUVZeroBoneDrift = gate6EyeRedline ? "PASS" : "FAIL",
                        G7_tabletopHandWristSleeveClear = gate7TabletopClear ? "PASS" : "FAIL",
                    }),
                };

                string reportPath = Path.Combine(OutDir, "m0_probe_report.json");
                File.WriteAllText(reportPath, report.ToString(Formatting.Indented), new UTF8Encoding(false));
                Debug.Log($"[M0 Probe] M0_PROBE_COMPLETE | mask={activeHandMaskName} | pickErr={pickupHandErrMm:F2}mm putErr={putdownHandErrMm:F2}mm maxMugRot={maxMugRotStepDeg:F1}deg/f | G7_tableClear={minTableHandSleeveClearMm:F2}mm ({minTableClearPart} @f{minTableClearFrame}) | G5={gate5ThreeBodiesScale} G7={gate7TabletopClear}");
            }
            finally
            {
                if (tableWood1 && tableMovedForProbe) tableWood1.localPosition = origTableLocalPos;
                cam.transform.SetPositionAndRotation(origCamPos, origCamRot);
                cam.fieldOfView = origFov;
                cam.nearClipPlane = origNear;
                cam.farClipPlane = origFar;
                if (rt) { rt.Release(); Object.DestroyImmediate(rt); }
                if (tex) Object.DestroyImmediate(tex);
                foreach (var a in spawnedActors)
                {
                    a?.Dispose();
                    if (a?.Root) Object.DestroyImmediate(a.Root);
                }
                if (mug?.Root) Object.DestroyImmediate(mug.Root);
                foreach (var ta in tempAssets) if (ta) Object.DestroyImmediate(ta);
                foreach (var b in bundles.Values) if (b) b.Unload(true);
            }
        }
    }
}
