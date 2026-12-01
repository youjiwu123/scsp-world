// Generated from PRISM_FakeShadow_And_DropShadow.shader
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
