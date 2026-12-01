Shader "PRISM/Hair"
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
        _OutlineSettingGroup ("OutlineSetting", Float) = 0
        _OutlineColor ("Outline Color", Color) = (0,0,0,1)
        _OutlineWidth ("Outline width", Float) = 0.0005
        _OutlineTex ("Outline Tex", 2D) = "white" {}
        _DiffuseSettingGroup ("DiffuseSetting", Float) = 0
        _ShadeTex ("Shade Tex", 2D) = "white" {}
        _DarkColor ("Dark Color (Diffuse)", Color) = (0.5,0.5,0.5,1)
        _BrightColor ("Bright Color (Diffuse)", Color) = (0.5,0.5,0.5,1)
        _ShadeOn ("ShadeOn", Float) = 1
        _ShadeEffect ("Shade Effect", Float) = 0.2
        _EmissionSettingGroup ("EmissionSetting", Float) = 0
        _EmissionColor ("Emission Color", Color) = (0,0,0,1)
        _EmissionMap ("Emission Mask", 2D) = "white" {}
        _GlowInDarkness ("GlowInDarkness", Float) = 0
        _SpecularSettingGroup ("SpecularSetting", Float) = 0
        [Toggle(_SPECULAR_ON)] _SPECULAR ("Enable Specular", Float) = 0
        _SpecularColor ("Specular Color", Color) = (1,1,1,1)
        _SpecularMap ("Specular Mask", 2D) = "white" {}
        _Roughness ("Roughness", Float) = 1
        _Metallic ("Metallic", Float) = 0.5
        _RenderSettingGroup ("RenderSetting", Float) = 0
        _BlendSrcFactor ("Src Factor (RGB)", Float) = 1
        _BlendDstFactor ("Dst Factor (RGB)", Float) = 0
        _BlendAlphaSrcFactor ("Src Alpha Factor (A)", Float) = 1
        _BlendAlphaDstFactor ("Dst Alpha Factor (A)", Float) = 1
        _ZWrite ("ZWrite", Float) = 1
        _Cull ("Culling", Float) = 2
        _StencilSettingGroup ("StencilSetting", Float) = 0
        _StencilRef ("Ref", Float) = 0
        _StencilReadMask ("ReadMask", Float) = 255
        _StencilWriteMask ("WriteMask", Float) = 255
        _StencilComp ("Comp", Float) = 8
        _StencilPass ("Pass", Float) = 2
        _StencilFail ("Fail", Float) = 0
        _StencilZFail ("ZFail", Float) = 0
        _UseAlphaClip ("UseAlphaClip", Float) = 0
        _CharacterIndex ("Character Index", Float) = 0
        [HideInInspector] _BumpScale ("BumpScale", Float) = 1
        _Cutoff ("Cutoff", Float) = 0.5
        [HideInInspector] _DetailNormalMapScale ("DetailNormalMapScale", Float) = 1
        [HideInInspector] _DropShadowEffect ("DropShadowEffect", Float) = 0
        [HideInInspector] _DstBlend ("DstBlend", Float) = 0
        [HideInInspector] _GlossMapScale ("GlossMapScale", Float) = 1
        [HideInInspector] _Glossiness ("Glossiness", Float) = 0
        [HideInInspector] _GlossyReflections ("GlossyReflections", Float) = 1
        [HideInInspector] _LightWeightMode ("LightWeightMode", Float) = 0
        [HideInInspector] _Mode ("Mode", Float) = 0
        [HideInInspector] _OcclusionStrength ("OcclusionStrength", Float) = 1
        _OutlineAdjust ("OutlineAdjust", Float) = 1
        [HideInInspector] _Parallax ("Parallax", Float) = 0.02
        [HideInInspector] _Radius ("Radius", Float) = 0.14
        [HideInInspector] _RimInflate ("RimInflate", Float) = 0
        [HideInInspector] _ScaleZ ("ScaleZ", Float) = 0
        [HideInInspector] _SmoothnessTextureChannel ("SmoothnessTextureChannel", Float) = 0
        [HideInInspector] _SpecularHighlights ("SpecularHighlights", Float) = 1
        [HideInInspector] _SrcBlend ("SrcBlend", Float) = 1
        [HideInInspector] _UVSec ("UVSec", Float) = 0
        [HideInInspector] _ZBiasMax ("ZBiasMax", Float) = 0.05
        [HideInInspector] _ZBiasRate ("ZBiasRate", Float) = 1
        [HideInInspector] _CameraDir ("CameraDir", Color) = (0,0,0,0)
        [HideInInspector] _CenterPos ("CenterPos", Color) = (0,1.4443,-0.01836,0)
        [HideInInspector] _DropShadowOffset ("DropShadowOffset", Color) = (0,0,0,0)
        [HideInInspector] _OutlineColorAdd ("OutlineColorAdd", Color) = (0,0,0,1)
        [HideInInspector] _PersonalLight ("PersonalLight", Color) = (1,1,1,1)
        [HideInInspector] _PlaneNormal ("PlaneNormal", Color) = (0,0.11326,0.99356,0)
        [HideInInspector] _PlanePoint ("PlanePoint", Color) = (0.054,1.23676,-0.73674,0)
        [HideInInspector] _ReferencePoint ("ReferencePoint", Color) = (0.054,1.31918,-0.73557,0)
        [HideInInspector] _RimColor ("RimColor", Color) = (1,1,1,1)
        [HideInInspector] _ShadeLight ("ShadeLight", Color) = (0,0,0,0)
        _ClipInnerLine ("ClipInnerLine", Float) = 1
        _OutlineStencilComp ("OutlineStencilComp", Float) = 8
        _OutlineStencilReadMask ("OutlineStencilReadMask", Float) = 255
        _OutlineStencilRef ("OutlineStencilRef", Float) = 1
        _PrismBrow ("PrismBrow", Float) = 0
        _BrowOpacity ("BrowOpacity", Float) = 0.4
        _ZTest ("ZTest", Float) = 4
        _TessFactor ("Phong Tess Factor", Range(1, 6)) = 1
        _PhongShape ("Phong Shape", Range(0, 1)) = 0
        [HideInInspector] _BloomThreshold ("Bloom Threshold", Float) = 0.01
        [HideInInspector] _BloomIntensity ("Bloom Intensity", Float) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry+1" }
        Pass
        {
            Name "FORWARD"
            Tags { "LightMode"="UniversalForward" }
            Cull [_Cull] ZWrite [_ZWrite] ZTest [_ZTest]
            Blend [_BlendSrcFactor] [_BlendDstFactor], [_BlendAlphaSrcFactor] [_BlendAlphaDstFactor]
            Stencil
            {
                Ref [_StencilRef] ReadMask [_StencilReadMask] WriteMask [_StencilWriteMask]
                Comp [_StencilComp] Pass [_StencilPass] Fail [_StencilFail] ZFail [_StencilZFail]
            }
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
            #pragma multi_compile_fragment _ ENABLE_EMISSIVE_COLOR
            #define PRISM_TESS 1
            #define PRISM_HAIR 1
            #include "PrismCharacterCommon.hlsl"
            ENDHLSL
        }
        Pass
        {
            Name "FORWARD_OUTLINE"
            Tags { "LightMode"="LB_Outline02" }
            Cull Front ZWrite [_ZWrite] ZTest Less
            HLSLPROGRAM
            #pragma target 4.6
            #pragma multi_compile_instancing
            #pragma vertex PrismTessVert
            #pragma hull PrismHull
            #pragma domain PrismDomain
            #pragma fragment PrismFrag
            #define PRISM_TESS 1
            #define PRISM_HAIR 1
            #define PRISM_OUTLINE 1
            #include "PrismCharacterCommon.hlsl"
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode"="ShadowCaster" }
            Cull Back ZWrite On ZTest LEqual ColorMask 0
            HLSLPROGRAM
            #pragma target 4.6
            #pragma multi_compile_instancing
            #pragma vertex PrismTessVert
            #pragma hull PrismHull
            #pragma domain PrismDomain
            #pragma fragment PrismFrag
            #pragma multi_compile _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            #define PRISM_TESS 1
            #define PRISM_SHADOW 1
            #include "PrismCharacterCommon.hlsl"
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            Cull Back ZWrite On ColorMask RGBA
            HLSLPROGRAM
            #pragma target 4.6
            #pragma multi_compile_instancing
            #pragma vertex PrismTessVert
            #pragma hull PrismHull
            #pragma domain PrismDomain
            #pragma fragment PrismFrag
            #define PRISM_TESS 1
            #define PRISM_HAIR 1
            #define PRISM_DEPTH 1
            #include "PrismCharacterCommon.hlsl"
            ENDHLSL
        }
        Pass
        {
            Name "PrismSelfShadowCaster"
            Tags { "LightMode"="PrismSelfShadowCaster" }
            Cull Back ZWrite On ColorMask RGBA
            HLSLPROGRAM
            #pragma target 4.6
            #pragma multi_compile_instancing
            #pragma vertex PrismTessVert
            #pragma hull PrismHull
            #pragma domain PrismDomain
            #pragma fragment PrismFrag
            #define PRISM_TESS 1
            #define PRISM_SELF_CASTER 1
            #include "PrismCharacterCommon.hlsl"
            ENDHLSL
        }
        // Mark only hair fragments still visible in the final opaque depth buffer.
        Pass
        {
            Name "PrismVisibleHair"
            Tags { "LightMode"="PrismVisibleHair" }
            Cull [_Cull] ZTest Equal ZWrite Off ColorMask 0
            Stencil { Ref 64 WriteMask 64 Comp Always Pass Replace }
            HLSLPROGRAM
            #pragma target 4.6
            #pragma multi_compile_instancing
            #pragma vertex PrismTessVert
            #pragma hull PrismHull
            #pragma domain PrismDomain
            #pragma fragment PrismFrag
            #define PRISM_TESS 1
            #define PRISM_HAIR 1
            #define PRISM_DEPTH 1
            #include "PrismCharacterCommon.hlsl"
            ENDHLSL
        }
    }
    Fallback Off
}
