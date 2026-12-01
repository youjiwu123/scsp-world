using System;
using System.Collections.Generic;
using UnityEngine;

namespace Prism283.GamePack
{
    /// <summary>
    /// Pure runtime Humanoid Avatar builder for PRISM dress skeletons (zero UnityEditor API).
    /// </summary>
    public static class PrismRuntimeAvatarBuilder
    {
        static readonly Dictionary<string, string> PrismToHumanBone = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
        {
            {"Hips","Hips"}, {"Spine","Spine"}, {"Chest","Spine1"}, {"UpperChest","Spine2"},
            {"Neck","Neck"}, {"Head","Head"},
            {"LeftShoulder","LeftShoulder"}, {"LeftUpperArm","LeftArm"}, {"LeftLowerArm","LeftForeArm"}, {"LeftHand","LeftHand"},
            {"RightShoulder","RightShoulder"}, {"RightUpperArm","RightArm"}, {"RightLowerArm","RightForeArm"}, {"RightHand","RightHand"},
            {"LeftUpperLeg","LeftUpLeg"}, {"LeftLowerLeg","LeftLeg"}, {"LeftFoot","LeftFoot"}, {"LeftToes","LeftToe"},
            {"RightUpperLeg","RightUpLeg"}, {"RightLowerLeg","RightLeg"}, {"RightFoot","RightFoot"}, {"RightToes","RightToe"},
            {"Left Thumb Proximal","LeftHandThumb1"}, {"Left Thumb Intermediate","LeftHandThumb2"}, {"Left Thumb Distal","LeftHandThumb3"},
            {"Left Index Proximal","LeftHandIndex1"}, {"Left Index Intermediate","LeftHandIndex2"}, {"Left Index Distal","LeftHandIndex3"},
            {"Left Middle Proximal","LeftHandMiddle1"}, {"Left Middle Intermediate","LeftHandMiddle2"}, {"Left Middle Distal","LeftHandMiddle3"},
            {"Left Ring Proximal","LeftHandRing1"}, {"Left Ring Intermediate","LeftHandRing2"}, {"Left Ring Distal","LeftHandRing3"},
            {"Left Little Proximal","LeftHandPinky1"}, {"Left Little Intermediate","LeftHandPinky2"}, {"Left Little Distal","LeftHandPinky3"},
            {"Right Thumb Proximal","RightHandThumb1"}, {"Right Thumb Intermediate","RightHandThumb2"}, {"Right Thumb Distal","RightHandThumb3"},
            {"Right Index Proximal","RightHandIndex1"}, {"Right Index Intermediate","RightHandIndex2"}, {"Right Index Distal","RightHandIndex3"},
            {"Right Middle Proximal","RightHandMiddle1"}, {"Right Middle Intermediate","RightHandMiddle2"}, {"Right Middle Distal","RightHandMiddle3"},
            {"Right Ring Proximal","RightHandRing1"}, {"Right Ring Intermediate","RightHandRing2"}, {"Right Ring Distal","RightHandRing3"},
            {"Right Little Proximal","RightHandPinky1"}, {"Right Little Intermediate","RightHandPinky2"}, {"Right Little Distal","RightHandPinky3"},
        };

        public static Avatar BuildHumanoidAvatar(GameObject dressRoot)
        {
            if (!dressRoot) return null;
            var transforms = dressRoot.GetComponentsInChildren<Transform>(true);
            var byName = new Dictionary<string, Transform>(StringComparer.OrdinalIgnoreCase);
            foreach (var t in transforms)
                if (!byName.ContainsKey(t.name)) byName[t.name] = t;

            var humanBones = new List<HumanBone>();
            foreach (var kv in PrismToHumanBone)
            {
                if (byName.TryGetValue(kv.Value, out var t))
                {
                    humanBones.Add(new HumanBone
                    {
                        humanName = kv.Key,
                        boneName = t.name,
                        limit = new HumanLimit { useDefaultValues = true }
                    });
                }
            }

            var skeletonBones = new List<SkeletonBone>(transforms.Length);
            foreach (var t in transforms)
            {
                skeletonBones.Add(new SkeletonBone
                {
                    name = t.name,
                    position = t.localPosition,
                    rotation = t.localRotation,
                    scale = t.localScale
                });
            }

            var desc = new HumanDescription
            {
                human = humanBones.ToArray(),
                skeleton = skeletonBones.ToArray(),
                upperArmTwist = 0.5f,
                lowerArmTwist = 0.5f,
                upperLegTwist = 0.5f,
                lowerLegTwist = 0.5f,
                armStretch = 0.05f,
                legStretch = 0.05f,
                feetSpacing = 0f,
                hasTranslationDoF = false
            };
            return AvatarBuilder.BuildHumanAvatar(dressRoot, desc);
        }
    }
}
