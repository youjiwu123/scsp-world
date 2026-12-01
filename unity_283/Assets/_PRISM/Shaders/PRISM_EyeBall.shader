Shader "PRISM/EyeBall"
{
    Properties
    {
        _HighLightTex ("HighLight on Iris", 2D) = "white" {}
        _BaseTex ("Base White Sclera", 2D) = "white" {}
        _IrisTex ("Iris of Eye", 2D) = "white" {}
        _Color ("Main Color", Color) = (1,1,1,1)
        _ZBias ("ZBias", Float) = 0.05
        _RaiseBaseLightInfluence ("RaiseColor", Float) = 0.15
        _HighlightLightInfluence ("HighlightLightInfluence", Float) = 0.5
        _UseSpriteAnimation ("Sprite Animation", Float) = 0
        _Columns ("Columns", Float) = 1
        _Rows ("Rows", Float) = 1
        _Speed ("Speed", Float) = 10
        _UseParallaxMap ("Parallax Map", Float) = 0
        _ParallaxMap ("ParallaxMap", 2D) = "white" {}
        _ParallaxHeightScale ("ParallaxScale", Float) = 0.12
        _NumLayers ("Number of Layers", Float) = 8
        _ParallaxScaleLeft ("Parallax Scale Left", Float) = 1
        _ParallaxScaleRight ("Parallax Scale Right", Float) = 1
        _ParallaxScaleUp ("Parallax Scale Up", Float) = -0.5
        _ParallaxScaleDown ("Parallax Scale Down", Float) = 1
        _EmissionSettingGroup ("EmissionSetting", Float) = 0
        _EmissionColor ("Emission Color", Color) = (0,0,0,1)
        _EmissionMap ("Emission Mask", 2D) = "white" {}
        _GlowInDarkness ("GlowInDarkness", Float) = 0
        _RenderSettingGroup ("RenderSetting", Float) = 0
        _BlendSrcFactor ("Src Factor (RGB)", Float) = 5
        _BlendDstFactor ("Dst Factor (RGB)", Float) = 10
        _ZWrite ("ZWrite", Float) = 1
        _Cull ("Culling", Float) = 2
        _StencilSettingGroup ("StencilSetting", Float) = 0
        _StencilRef ("Ref, ReadMask, WriteMask", Float) = 16
        _IrisUV ("Iris UV", Vector) = (0,0,0,0)
        _Flip ("Flip", Float) = 0
        _CharacterIndex ("Character Index", Float) = 0
        [HideInInspector] _BumpScale ("BumpScale", Float) = 1
        [HideInInspector] _Cutoff ("Cutoff", Float) = 0.5
        [HideInInspector] _DetailNormalMapScale ("DetailNormalMapScale", Float) = 1
        [HideInInspector] _DstBlend ("DstBlend", Float) = 0
        [HideInInspector] _GlossMapScale ("GlossMapScale", Float) = 1
        [HideInInspector] _Glossiness ("Glossiness", Float) = 0
        [HideInInspector] _GlossyReflections ("GlossyReflections", Float) = 1
        [HideInInspector] _Metallic ("Metallic", Float) = 0
        [HideInInspector] _Mode ("Mode", Float) = 0
        [HideInInspector] _OcclusionStrength ("OcclusionStrength", Float) = 1
        [HideInInspector] _OutlineWidth ("OutlineWidth", Float) = 0.0005
        [HideInInspector] _Parallax ("Parallax", Float) = 0.02
        [HideInInspector] _ShadeEffect ("ShadeEffect", Float) = 0.2
        [HideInInspector] _SmoothnessTextureChannel ("SmoothnessTextureChannel", Float) = 0
        [HideInInspector] _SpecularHighlights ("SpecularHighlights", Float) = 1
        [HideInInspector] _SrcBlend ("SrcBlend", Float) = 1
        [HideInInspector] _UVSec ("UVSec", Float) = 0
        [HideInInspector] _OutlineColor ("OutlineColor", Color) = (0,0,0,1)
        [HideInInspector] _PersonalLight ("PersonalLight", Color) = (0.5,0.5,0.5,0.5)
        _ZTest ("ZTest", Float) = 4
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry+11" }
        Pass
        {
            Name "FORWARD"
            Tags { "LightMode"="UniversalForward" }
            Cull [_Cull] ZWrite [_ZWrite] ZTest [_ZTest]
            Blend [_BlendSrcFactor] [_BlendDstFactor], [_BlendSrcFactor] [_BlendDstFactor]
            Stencil { Ref [_StencilRef] ReadMask [_StencilRef] WriteMask [_StencilRef] Comp Equal Pass Keep }
            HLSLPROGRAM
            #pragma target 4.5
            #pragma multi_compile_instancing
            #pragma vertex PrismVert
            #pragma fragment PrismFrag
            #pragma multi_compile_fragment _ ENABLE_EMISSIVE_COLOR
            #define PRISM_EYE 1
            #include "PrismCharacterCommon.hlsl"
            ENDHLSL
        }
    }
    Fallback Off
}
