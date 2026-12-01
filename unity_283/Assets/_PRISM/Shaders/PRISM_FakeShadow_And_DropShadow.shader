Shader "PRISM/FakeShadow"
{
    Properties
    {
        _Color ("Multipy Color", Color) = (0.925,0.7,0.74,1)
        _FakeShadowOffset ("FakeShadowOffset", Float) = 0.006
        _BlendSrcFactor ("Src Factor (RGB)", Float) = 0
        _BlendDstFactor ("Dst Factor (RGB)", Float) = 3
        _BlendAlphaSrcFactor ("Src Alpha Factor (A)", Float) = 1
        _BlendAlphaDstFactor ("Dst Alpha Factor (A)", Float) = 1
        _ZWrite ("ZWrite", Float) = 1
        _Cull ("Culling", Float) = 2
        _StencilRef ("Ref", Float) = 1
        _StencilReadMask ("StencilReadMask", Float) = 1
        _StencilWriteMask ("StencilWriteMask", Float) = 1
        _StencilComp ("Comp", Float) = 3
        _StencilPass ("StencilPass", Float) = 1
        _StencilFail ("Fail", Float) = 0
        _StencilZFail ("ZFail", Float) = 0
        _CharacterIndex ("Character Index", Float) = 0
        [HideInInspector] _AlphaClip ("AlphaClip", Float) = 0
        [HideInInspector] _AlphaToMask ("AlphaToMask", Float) = 0
        [HideInInspector] _Blend ("Blend", Float) = 0
        [HideInInspector] _BlendModePreserveSpecular ("BlendModePreserveSpecular", Float) = 1
        [HideInInspector] _BumpScale ("BumpScale", Float) = 1
        [HideInInspector] _ClearCoatMask ("ClearCoatMask", Float) = 0
        [HideInInspector] _ClearCoatSmoothness ("ClearCoatSmoothness", Float) = 0
        [HideInInspector] _Cutoff ("Cutoff", Float) = 0.5
        [HideInInspector] _DetailAlbedoMapScale ("DetailAlbedoMapScale", Float) = 1
        [HideInInspector] _DetailNormalMapScale ("DetailNormalMapScale", Float) = 1
        [HideInInspector] _DstBlend ("DstBlend", Float) = 0
        [HideInInspector] _DstBlendAlpha ("DstBlendAlpha", Float) = 0
        [HideInInspector] _EnvironmentReflections ("EnvironmentReflections", Float) = 1
        [HideInInspector] _GlossMapScale ("GlossMapScale", Float) = 0
        [HideInInspector] _Glossiness ("Glossiness", Float) = 0
        [HideInInspector] _GlossyReflections ("GlossyReflections", Float) = 0
        [HideInInspector] _Metallic ("Metallic", Float) = 0
        [HideInInspector] _OcclusionStrength ("OcclusionStrength", Float) = 1
        [HideInInspector] _Parallax ("Parallax", Float) = 0.005
        [HideInInspector] _QueueOffset ("QueueOffset", Float) = 0
        [HideInInspector] _ReceiveShadows ("ReceiveShadows", Float) = 1
        [HideInInspector] _Smoothness ("Smoothness", Float) = 0.5
        [HideInInspector] _SmoothnessTextureChannel ("SmoothnessTextureChannel", Float) = 0
        [HideInInspector] _SpecularHighlights ("SpecularHighlights", Float) = 1
        [HideInInspector] _SrcBlend ("SrcBlend", Float) = 1
        [HideInInspector] _SrcBlendAlpha ("SrcBlendAlpha", Float) = 1
        [HideInInspector] _Surface ("Surface", Float) = 0
        [HideInInspector] _WorkflowMode ("WorkflowMode", Float) = 1
        [HideInInspector] _BaseColor ("BaseColor", Color) = (1,1,1,1)
        [HideInInspector] _EmissionColor ("EmissionColor", Color) = (0,0,0,1)
        [HideInInspector] _SpecColor ("SpecColor", Color) = (0.2,0.2,0.2,1)
        _LightInfluence ("LightInfluence", Float) = 1
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Transparent" "Queue"="Transparent" }
        Pass
        {
            Name "FORWARD"
            Tags { "LightMode"="UniversalForward" }
            Cull [_Cull] ZWrite [_ZWrite] ZTest LEqual
            Blend [_BlendSrcFactor] [_BlendDstFactor], [_BlendAlphaSrcFactor] [_BlendAlphaDstFactor]
            Stencil
            {
                Ref [_StencilRef] ReadMask [_StencilReadMask] WriteMask [_StencilWriteMask]
                Comp [_StencilComp] Pass [_StencilPass] Fail [_StencilFail] ZFail [_StencilZFail]
            }
            HLSLPROGRAM
            #pragma target 4.5
            #pragma multi_compile_instancing
            #pragma vertex PrismVert
            #pragma fragment PrismFrag
            #define PRISM_FAKE 1
            #include "PrismCharacterCommon.hlsl"
            ENDHLSL
        }
    }
    Fallback Off
}

// These complete ShaderLab assets are materialized beside this file by the editor importer.
/* PRISM_COMPANION
Shader "PRISM/PlaneDropShadow"
{
    Properties
    {
        [HideInInspector] _BlendDstFactor ("BlendDstFactor", Float) = 10
        [HideInInspector] _BlendSrcFactor ("BlendSrcFactor", Float) = 5
        [HideInInspector] _BumpScale ("BumpScale", Float) = 1
        [HideInInspector] _CharacterIndex ("CharacterIndex", Float) = 0
        [HideInInspector] _Cull ("Cull", Float) = 2
        [HideInInspector] _Cutoff ("Cutoff", Float) = 0.5
        [HideInInspector] _DetailNormalMapScale ("DetailNormalMapScale", Float) = 1
        [HideInInspector] _DstBlend ("DstBlend", Float) = 0
        [HideInInspector] _GlossMapScale ("GlossMapScale", Float) = 1
        [HideInInspector] _Glossiness ("Glossiness", Float) = 0.5
        [HideInInspector] _GlossyReflections ("GlossyReflections", Float) = 1
        [HideInInspector] _LightInfluence ("LightInfluence", Float) = 1
        [HideInInspector] _Metallic ("Metallic", Float) = 0
        [HideInInspector] _Mode ("Mode", Float) = 0
        [HideInInspector] _OcclusionStrength ("OcclusionStrength", Float) = 1
        [HideInInspector] _OutlineWidth ("OutlineWidth", Float) = 0.0005
        [HideInInspector] _Parallax ("Parallax", Float) = 0.02
        [HideInInspector] _RimInflate ("RimInflate", Float) = 1.2
        [HideInInspector] _ShadeEffect ("ShadeEffect", Float) = 0.2
        [HideInInspector] _SmoothnessTextureChannel ("SmoothnessTextureChannel", Float) = 0
        [HideInInspector] _SpecularHighlights ("SpecularHighlights", Float) = 1
        [HideInInspector] _SrcBlend ("SrcBlend", Float) = 1
        [HideInInspector] _StencilRef ("StencilRef", Float) = 0
        [HideInInspector] _UVSec ("UVSec", Float) = 0
        [HideInInspector] _UseAlphaClip ("UseAlphaClip", Float) = 0
        [HideInInspector] _ZBias ("ZBias", Float) = 0.02
        [HideInInspector] _ZTest ("ZTest", Float) = 8
        [HideInInspector] _ZWrite ("ZWrite", Float) = 0
        [HideInInspector] _Color ("Color", Color) = (0.04717,0.0465,0.0465,0.2549)
        [HideInInspector] _EmissionColor ("EmissionColor", Color) = (0,0,0,1)
        [HideInInspector] _OutlineColor ("OutlineColor", Color) = (0,0,0,1)
        [HideInInspector] _PersonalLight ("PersonalLight", Color) = (0.5,0.5,0.5,0.5)
        [HideInInspector] _RimColor ("RimColor", Color) = (1,1,1,1)
        [HideInInspector] _MainTex ("MainTex", 2D) = "white" {}
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry+10" }
        Pass
        {
            Name "FORWARD"
            Tags { "LightMode"="UniversalForward" }
            Cull [_Cull] ZWrite Off ZTest [_ZTest]
            Blend SrcAlpha OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma target 4.5
            #pragma multi_compile_instancing
            #pragma vertex PrismVert
            #pragma fragment PrismFrag
            #define PRISM_PLANE 1
            #include "PrismCharacterCommon.hlsl"
            ENDHLSL
        }
    }
    Fallback Off
}
PRISM_END */

/* PRISM_COMPANION
Shader "PRISM/HoleMouth"
{
    Properties
    {
        [HideInInspector] _BlendAlphaDstFactor ("BlendAlphaDstFactor", Float) = 1
        [HideInInspector] _BlendAlphaSrcFactor ("BlendAlphaSrcFactor", Float) = 1
        [HideInInspector] _BlendDstFactor ("BlendDstFactor", Float) = 1
        [HideInInspector] _BlendSrcFactor ("BlendSrcFactor", Float) = 0
        [HideInInspector] _BumpScale ("BumpScale", Float) = 1
        [HideInInspector] _Cutoff ("Cutoff", Float) = 0.5
        [HideInInspector] _DetailNormalMapScale ("DetailNormalMapScale", Float) = 1
        [HideInInspector] _DstBlend ("DstBlend", Float) = 0
        [HideInInspector] _EdgeThickness ("EdgeThickness", Float) = 1
        [HideInInspector] _GlossMapScale ("GlossMapScale", Float) = 1
        [HideInInspector] _Glossiness ("Glossiness", Float) = 0.5
        [HideInInspector] _GlossyReflections ("GlossyReflections", Float) = 1
        [HideInInspector] _Metallic ("Metallic", Float) = 0
        [HideInInspector] _Mode ("Mode", Float) = 0
        [HideInInspector] _OcclusionStrength ("OcclusionStrength", Float) = 1
        [HideInInspector] _Parallax ("Parallax", Float) = 0.02
        [HideInInspector] _SmoothnessTextureChannel ("SmoothnessTextureChannel", Float) = 0
        [HideInInspector] _SpecularHighlights ("SpecularHighlights", Float) = 1
        [HideInInspector] _SpecularPower ("SpecularPower", Float) = 20
        [HideInInspector] _SrcBlend ("SrcBlend", Float) = 1
        [HideInInspector] _StencilComp ("StencilComp", Float) = 8
        [HideInInspector] _StencilFail ("StencilFail", Float) = 0
        [HideInInspector] _StencilPass ("StencilPass", Float) = 2
        [HideInInspector] _StencilReadMask ("StencilReadMask", Float) = 255
        [HideInInspector] _StencilRef ("StencilRef", Float) = 32
        [HideInInspector] _StencilSettingGroup ("StencilSettingGroup", Float) = 0
        [HideInInspector] _StencilWriteMask ("StencilWriteMask", Float) = 255
        [HideInInspector] _StencilZFail ("StencilZFail", Float) = 0
        [HideInInspector] _UVSec ("UVSec", Float) = 0
        [HideInInspector] _ZBias ("ZBias", Float) = 0.01
        [HideInInspector] _ZWrite ("ZWrite", Float) = 0
        [HideInInspector] _Color ("Color", Color) = (1,1,1,1)
        [HideInInspector] _EmissionColor ("EmissionColor", Color) = (0,0,0,1)
        [HideInInspector] _ShadowColor ("ShadowColor", Color) = (0.8,0.8,1,1)
        [HideInInspector] _MaskTex ("MaskTex", 2D) = "white" {}
        _CharacterIndex ("CharacterIndex", Float) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry+10" }
        Pass
        {
            Name "FORWARD"
            Tags { "LightMode"="UniversalForward" }
            Cull Back ColorMask 0 ZWrite Off ZTest LEqual
            Stencil
            {
                Ref [_StencilRef] ReadMask [_StencilReadMask] WriteMask [_StencilWriteMask]
                Comp [_StencilComp] Pass [_StencilPass] Fail [_StencilFail] ZFail [_StencilZFail]
            }
            HLSLPROGRAM
            #pragma target 4.5
            #pragma multi_compile_instancing
            #pragma vertex PrismVert
            #pragma fragment PrismFrag
            #define PRISM_HOLE 1
            #include "PrismCharacterCommon.hlsl"
            ENDHLSL
        }
    }
    Fallback Off
}
PRISM_END */
