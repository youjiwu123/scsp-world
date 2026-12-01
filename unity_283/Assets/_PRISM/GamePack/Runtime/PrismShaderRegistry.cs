using System;
using System.Collections.Generic;
using UnityEngine;

namespace Prism283.GamePack
{
    /// <summary>
    /// Runtime shader, ShaderVariantCollection, and shared character texture registry.
    /// Placed under Assets/_PRISM/GamePack/Resources/ so Standalone .exe builds never strip
    /// PRISM/* shaders or required keyword variants.
    /// </summary>
    public sealed class PrismShaderRegistry : ScriptableObject
    {
        public ShaderVariantCollection variantCollection;
        public List<Shader> shaders = new List<Shader>();
        public Texture2D planeDropShadowTexture;
        public Cubemap hairRingA;
        public Cubemap hairRingB;
        public Cubemap hairRingC;
        public Cubemap hairRingD;
        public Cubemap hairRingE;

        Dictionary<string, Shader> shaderLookup;
        bool warmedUp;

        public static PrismShaderRegistry LoadDefault()
        {
            return Resources.Load<PrismShaderRegistry>("PrismShaderRegistry");
        }

        public void WarmUpIfNeeded()
        {
            BuildLookup();
            if (warmedUp) return;
            warmedUp = true;
            if (variantCollection != null && !variantCollection.isWarmedUp)
                variantCollection.WarmUp();
        }

        void BuildLookup()
        {
            if (shaderLookup != null) return;
            shaderLookup = new Dictionary<string, Shader>(StringComparer.OrdinalIgnoreCase);
            if (shaders != null)
            {
                for (int i = 0; i < shaders.Count; i++)
                {
                    var s = shaders[i];
                    if (s != null && !string.IsNullOrEmpty(s.name))
                        shaderLookup[s.name] = s;
                }
            }
        }

        public Shader ResolveShader(string shaderName)
        {
            if (string.IsNullOrEmpty(shaderName)) return null;
            BuildLookup();
            if (shaderLookup.TryGetValue(shaderName, out var s) && s != null)
                return s;
            s = Shader.Find(shaderName);
            if (s != null) shaderLookup[shaderName] = s;
            return s;
        }

        public Cubemap ResolveHairRing(string hint)
        {
            string h = (hint ?? "").ToLowerInvariant();
            if (h.Contains("hair_ring_a") && hairRingA) return hairRingA;
            if (h.Contains("hair_ring_c") && hairRingC) return hairRingC;
            if (h.Contains("hair_ring_d") && hairRingD) return hairRingD;
            if (h.Contains("hair_ring_e") && hairRingE) return hairRingE;
            return hairRingB ? hairRingB : (hairRingA ? hairRingA : null);
        }
    }
}
