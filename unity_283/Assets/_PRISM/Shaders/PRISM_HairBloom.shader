Shader "PRISM/HairBloom"
{
    Properties
    {
        _MainTex ("Main Tex", 2D) = "white" {}
        _RimTex ("Rim Color Tex", 2D) = "black" {}
        _RimEffectTex ("Rim Effect Tex", 2D) = "white" {}
        _Color ("Main Color", Color) = (1,1,1,1)
        _ZBias ("ZBias", Float) = 0
        _BiasMax ("ZBias Max", Float) = 0.05
        _BiasRate ("ZBias Rate", Float) = 1
        _LightInfluence ("LightInfluence", Float) = 1
        _NoiseTex ("Noise Tex", 2D) = "gray" {}
        _AngelRingTex ("Angel Ring Tex", Cube) = "gray" {}
        _AngelRingColor ("Angel Ring Color", Color) = (1,1,1,1)
        _AngelRingNoiseScale ("Angel Ring Noise Scale", Float) = 0.2
        _AngelRingNoiseOffset ("Angel Ring Noise Offset", Float) = 0.9
        _MaskTex ("Mask Tex", 2D) = "white" {}
        _OutlineColor ("Outline Color", Color) = (0,0,0,1)
        _OutlineWidth ("Outline width", Float) = 0.0005
        _OutlineTex ("Outline Tex", 2D) = "white" {}
        _ShadeTex ("Shade Tex", 2D) = "white" {}
        _DarkColor ("Dark Color (Diffuse)", Color) = (0.5,0.5,0.5,1)
        _BrightColor ("Bright Color (Diffuse)", Color) = (0.5,0.5,0.5,1)
        _ShadeOn ("ShadeOn", Float) = 0
        _ShadeEffect ("Shade Effect", Float) = 0.2
        _EmissionColor ("Emission Color", Color) = (0,0,0,1)
        _EmissionMap ("Emission Mask", 2D) = "white" {}
        _GlowInDarkness ("GlowInDarkness", Float) = 0
        _BloomThreshold ("Bloom Threshold", Float) = 0.01
        _BloomIntensity ("Bloom Intensity", Float) = 1
        [Toggle(_SPECULAR_ON)] _SPECULAR ("Enable Specular", Float) = 0
        _SpecularColor ("Specular Color", Color) = (1,1,1,1)
        _SpecularMap ("Specular Mask", 2D) = "white" {}
        _Roughness ("Roughness", Float) = 1
        _Metallic ("Metallic", Float) = 0.5
        _BlendSrcFactor ("Src Factor (RGB)", Float) = 1
        _BlendDstFactor ("Dst Factor (RGB)", Float) = 0
        _BlendAlphaSrcFactor ("Src Alpha Factor (A)", Float) = 1
        _BlendAlphaDstFactor ("Dst Alpha Factor (A)", Float) = 1
        _ZWrite ("ZWrite", Float) = 1
        _Cull ("Culling", Float) = 2
        _StencilRef ("Ref", Float) = 0
        _StencilReadMask ("ReadMask", Float) = 255
        _StencilWriteMask ("WriteMask", Float) = 255
        _StencilComp ("Comp", Float) = 8
        _StencilPass ("Pass", Float) = 2
        _StencilFail ("Fail", Float) = 0
        _StencilZFail ("ZFail", Float) = 0
        _UseAlphaClip ("UseAlphaClip", Float) = 0
        _Cutoff ("Cutoff", Float) = 0.5
        _CharacterIndex ("Character Index", Float) = 0
        _ZTest ("ZTest", Float) = 4
        _TessFactor ("Phong Tess Factor", Range(1, 6)) = 1
        _PhongShape ("Phong Shape", Range(0, 1)) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry+1" }
        UsePass "PRISM/Hair/FORWARD"
        UsePass "PRISM/Hair/FORWARD_OUTLINE"
        UsePass "PRISM/Hair/ShadowCaster"
        UsePass "PRISM/Hair/DepthOnly"
        UsePass "PRISM/Hair/PrismSelfShadowCaster"
        UsePass "PRISM/Hair/PrismVisibleHair"
        Pass
        {
            Name "LDRBloom"
            Tags { "LightMode"="LDRBloom" }
            Cull Back ZWrite [_ZWrite] ZTest LEqual
            Blend [_BlendSrcFactor] [_BlendDstFactor], [_BlendAlphaSrcFactor] [_BlendAlphaDstFactor]
            HLSLPROGRAM
            #pragma target 4.6
            #pragma multi_compile_instancing
            #pragma vertex PrismTessVert
            #pragma hull PrismHull
            #pragma domain PrismDomain
            #pragma fragment PrismFrag
            #pragma shader_feature_local_fragment _ _SPECULAR_ON
            #pragma multi_compile_fragment _ _PRISM_RECEIVE_SELF_SHADOW
            #pragma multi_compile_fragment _ ENABLE_DEPTH_OFFSET_RIM_LIGHT ENABLE_TOON_RIM_LIGHT
            #define PRISM_TESS 1
            #define PRISM_HAIR 1
            #define PRISM_NO_EMISSION 1
            #include "PrismCharacterCommon.hlsl"
            ENDHLSL
        }
    }
    Fallback Off
}
