// Generated from PRISM_FakeShadow_And_DropShadow.shader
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
