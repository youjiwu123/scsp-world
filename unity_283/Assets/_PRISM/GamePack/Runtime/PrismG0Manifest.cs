using System;
using System.Collections.Generic;
using System.IO;
using Newtonsoft.Json;
using UnityEngine;

namespace Prism283.GamePack
{
    public sealed class PrismG0Manifest
    {
        public string schemaVersion;
        public string cacheDir;
        public string dmmFallbackDir;
        public Dictionary<string, string> bundles = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        public Dictionary<string, MaterialMeta> materials = new Dictionary<string, MaterialMeta>(StringComparer.OrdinalIgnoreCase);
        public Dictionary<string, CharacterProfile> characters = new Dictionary<string, CharacterProfile>(StringComparer.OrdinalIgnoreCase);
        public Dictionary<string, ModuleMeta> modules = new Dictionary<string, ModuleMeta>(StringComparer.OrdinalIgnoreCase);

        public static PrismG0Manifest LoadFromFile(string path)
        {
            if (!File.Exists(path))
                throw new FileNotFoundException("G0 manifest not found: " + path);
            var m = JsonConvert.DeserializeObject<PrismG0Manifest>(File.ReadAllText(path));
            if (m == null) throw new InvalidDataException("Failed to deserialize manifest: " + path);
            // Normalize dictionary comparers to OrdinalIgnoreCase
            m.bundles = new Dictionary<string, string>(m.bundles ?? new Dictionary<string, string>(), StringComparer.OrdinalIgnoreCase);
            m.materials = new Dictionary<string, MaterialMeta>(m.materials ?? new Dictionary<string, MaterialMeta>(), StringComparer.OrdinalIgnoreCase);
            m.characters = new Dictionary<string, CharacterProfile>(m.characters ?? new Dictionary<string, CharacterProfile>(), StringComparer.OrdinalIgnoreCase);
            m.modules = new Dictionary<string, ModuleMeta>(m.modules ?? new Dictionary<string, ModuleMeta>(), StringComparer.OrdinalIgnoreCase);
            return m;
        }

        public CharacterProfile GetCharacter(int charaId)
        {
            if (characters.TryGetValue(charaId.ToString(), out var c)) return c;
            return new CharacterProfile { id = charaId };
        }

        public ModuleMeta GetModule(string moduleName)
        {
            if (string.IsNullOrEmpty(moduleName)) return null;
            modules.TryGetValue(moduleName, out var mod);
            return mod;
        }

        public MaterialMeta GetMaterial(string logicalPath)
        {
            if (string.IsNullOrEmpty(logicalPath)) return null;
            materials.TryGetValue(logicalPath, out var mm);
            return mm;
        }
    }

    public sealed class CharacterProfile
    {
        public int id;
        public float heightScale = 1f;
        public float shape = 0f;
        public float headShape = 1f;
        public string faceSkinBright = "#808080";
        public string faceSkinDark = "#6C4B48";
        public string bodySkinBright = "#808080";
        public string bodySkinDark = "#6B4A46";
    }

    public sealed class MaterialMeta
    {
        public string logical;
        public string name;
        public string shader;
        public int renderQueue = -1;
        public bool hasStencilReadMask;
        public float stencilRef;
        public bool specularOn;
        public string angelRingTex;
    }

    public sealed class ModuleMeta
    {
        public string name;
        public string prefabBundle;
        public List<string> deps = new List<string>();
        public List<string> matDeps = new List<string>();
        public AngelRingMeta angelRing;
        public List<SwitchModelMeta> switchModels = new List<SwitchModelMeta>();
        public List<HeadOverrideMeta> headOverrides = new List<HeadOverrideMeta>();
        public List<CapsuleColliderMeta> capsuleColliders = new List<CapsuleColliderMeta>();
        public List<SwayColliderMeta> swayColliders = new List<SwayColliderMeta>();
        public List<MagicaGroupMeta> magicaGroups = new List<MagicaGroupMeta>();
        public List<SwayStringMeta> swayStrings = new List<SwayStringMeta>();
    }

    public sealed class AngelRingMeta
    {
        public float[] offset;
        public float tiltTopRate = 0.3f;
        public float sphereRadius = 0.12f;
        public string baseObjectName = "hair_boneGp";
    }

    public sealed class SwitchModelMeta
    {
        public string switchId;
        public List<List<string>> units = new List<List<string>>();
    }

    public sealed class HeadOverrideMeta
    {
        public string targetId;
        public int applyOrder;
        public int sequenceIndex;
        public List<string> matBundles = new List<string>();
    }

    public sealed class TransformChainNodeMeta
    {
        public string name;
        public float[] localPos;
        public float[] localRot;
    }

    public sealed class CapsuleColliderMeta
    {
        public string name;
        public string category;
        public List<TransformChainNodeMeta> chain = new List<TransformChainNodeMeta>();
        public float[] center;
        public float startRadius = 0.05f;
        public float endRadius = 0.05f;
        public float length = 0.2f;
        public int direction;
        public bool reverseDirection;
        public bool radiusSeparation;
        public bool alignedOnCenter;
        public int bodyParamType;
        public float minBodyParamValue;
        public float maxBodyParamValue = 1f;
        public float[] lengthParam;
        public float[] startRadiusParam;
        public float[] endRadiusParam;
        public float[][] centerParam;
    }

    public sealed class SwayColliderMeta
    {
        public List<TransformChainNodeMeta> chain = new List<TransformChainNodeMeta>();
        public float[] c0;
        public float[] c1;
        public float r0 = 0.085f;
        public float r1 = 0.085f;
    }

    public sealed class BoneRefMeta
    {
        public string name;
        public string parentName;
    }

    public sealed class SkirtRootMeta
    {
        public int rootBoneIndex;
        public float[] leftDir;
        public float[] rightDir;
        public bool notReachLowLeg;
    }

    public sealed class SkirtConstraintMeta
    {
        public float weight = 1f;
        public float borderMinAngle = 30f;
        public float borderMaxAngle = 90f;
        public bool constraintLowLegBone;
        public float[] hipAxis;
        public float[] leftUpLegAxis;
        public float[] rightUpLegAxis;
        public float[] leftLowLegAxis;
        public float[] rightLowLegAxis;
        public List<SkirtRootMeta> roots = new List<SkirtRootMeta>();
    }

    public sealed class MagicaGroupMeta
    {
        public string goName;
        public string buildId;
        public int clothType = 1;
        public int connectionMode;
        public float gravity = 5f;
        public float[] gravityDirection;
        public float gravityFalloff = 0.5f;
        public float blendWeight = 1f;
        public float damping = 0.25f;
        public List<float[]> dampingCurve;
        public float radius = 0.03f;
        public List<float[]> radiusCurve;
        public bool useAngleRestoration = true;
        public float angleRestorationStiffness = 0.2f;
        public List<float[]> angleRestorationCurve;
        public bool useAngleLimit = true;
        public float angleLimit = 60f;
        public List<float[]> angleLimitCurve;
        public bool useSpring;
        public float springPower = 0.05f;
        public float springLimitDistance = 0.1f;
        public float localInertia = 0.8f;
        public float worldInertia = 0.2f;
        public float friction = 0.05f;
        public List<string> collideCategories = new List<string>();
        public bool collideFloor;
        public int bodyParamType;
        public float minBodyParamValue;
        public float maxBodyParamValue = 1f;
        public float[] springPowerParam;
        public float[] limitDistanceParam;
        public float[] inertiaParam;
        public float[] radiusParam;
        public List<BoneRefMeta> rootBones = new List<BoneRefMeta>();
        public SkirtConstraintMeta skirtConstraint;
    }

    public sealed class SwayStringMeta
    {
        public string rootName;
        public string parentName;
        public float subRate = 0.25f;
        public List<string> collideCategories = new List<string>();
        public bool collideFloor;
    }
}
