Shader "PRISM/CharacterOutline"
{
    Properties
    {
        _MainTex ("Main Tex", 2D) = "white" {}
        _RimTex ("Rim Color Tex", 2D) = "black" {}
        _RimEffectTex ("Rim Effect Tex", 2D) = "white" {}
        _Color ("Main Color", Color) = (1,1,1,1)
        _ZBias ("ZBias", Float) = 0
        _LightInfluence ("LightInfluence", Float) = 1
        _OutlineSettingGroups ("OutlineSetting", Float) = 1
        _OutlineColor ("Outline Color", Color) = (0,0,0,1)
        _OutlineWidth ("Outline width", Float) = 0.0005
        _OutlineTex ("Outline Tex", 2D) = "white" {}
        _OutlineStencilRef ("OutlineStencilRef", Float) = 1
        _OutlineStencilReadMask ("OutlineStencilReadMask", Float) = 255
        _OutlineStencilComp ("OutlineStencilComp", Float) = 8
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
        _UseNormalMap ("Normal Map", Float) = 0
        _BumpMap ("Normal Map ", 2D) = "bump" {}
        _BumpScale ("  Bump Scale", Float) = 1
        _RenderSettingGroup ("RenderSetting", Float) = 0
        _BlendSrcFactor ("Src Factor (RGB)", Float) = 1
        _BlendDstFactor ("Dst Factor (RGB)", Float) = 0
        _BlendAlphaSrcFactor ("Src Alpha Factor (A)", Float) = 1
        _BlendAlphaDstFactor ("Dst Alpha Factor (A)", Float) = 0
        _ZWrite ("ZWrite", Float) = 1
        _Cull ("Culling", Float) = 2
        _StencilSettingGroup ("StencilSetting", Float) = 0
        _StencilRef ("Ref", Float) = 1
        _StencilReadMask ("ReadMask", Float) = 255
        _StencilWriteMask ("WriteMask", Float) = 255
        _StencilComp ("Comp", Float) = 8
        _StencilPass ("Pass", Float) = 2
        _StencilFail ("Fail", Float) = 0
        _StencilZFail ("ZFail", Float) = 0
        _UseAlphaClip ("UseAlphaClip", Float) = 0
        _CharacterIndex ("Character Index", Float) = 0
        _Cutoff ("Cutoff", Float) = 0.5
        [HideInInspector] _DetailNormalMapScale ("DetailNormalMapScale", Float) = 1
        [HideInInspector] _DropShadowEffect ("DropShadowEffect", Float) = 1
        [HideInInspector] _DstBlend ("DstBlend", Float) = 0
        [HideInInspector] _GlossMapScale ("GlossMapScale", Float) = 1
        [HideInInspector] _Glossiness ("Glossiness", Float) = 0
        [HideInInspector] _GlossyReflections ("GlossyReflections", Float) = 1
        [HideInInspector] _LightWeightMode ("LightWeightMode", Float) = 0
        [HideInInspector] _Mode ("Mode", Float) = 0
        [HideInInspector] _OcclusionStrength ("OcclusionStrength", Float) = 1
        _OutlineAdjust ("OutlineAdjust", Float) = 1
        [HideInInspector] _OutlineSettingGroup ("OutlineSettingGroup", Float) = 0
        [HideInInspector] _Parallax ("Parallax", Float) = 0.02
        [HideInInspector] _RimInflate ("RimInflate", Float) = 0
        [HideInInspector] _SDFOn ("SDFOn", Float) = 0
        [HideInInspector] _ScaleZ ("ScaleZ", Float) = 0
        [HideInInspector] _ShadeZOffset ("ShadeZOffset", Float) = 0.03
        [HideInInspector] _ShadowEdgeSmoothness ("ShadowEdgeSmoothness", Float) = 0.05
        [HideInInspector] _SmoothnessTextureChannel ("SmoothnessTextureChannel", Float) = 0
        [HideInInspector] _SpecularHighlights ("SpecularHighlights", Float) = 1
        [HideInInspector] _SrcBlend ("SrcBlend", Float) = 1
        [HideInInspector] _UVSec ("UVSec", Float) = 0
        [HideInInspector] _DropShadowOffset ("DropShadowOffset", Color) = (0,0,0,0)
        [HideInInspector] _OutlineColorAdd ("OutlineColorAdd", Color) = (0,0,0,0)
        [HideInInspector] _PersonalLight ("PersonalLight", Color) = (0.50196,0.50196,0.50196,0.50196)
        [HideInInspector] _RimColor ("RimColor", Color) = (1,1,1,1)
        [HideInInspector] _Shade2DOffset ("Shade2DOffset", Color) = (0.025,0.05,0,0)
        [HideInInspector] _ShadeLight ("ShadeLight", Color) = (0,0,0,0)
        _ZTest ("ZTest", Float) = 4
        _ClipInnerLine ("ClipInnerLine", Float) = 1
        _PrismBrow ("PrismBrow", Float) = 0
        _BrowOpacity ("BrowOpacity", Float) = 0.4
        [HideInInspector] _StockingSheer ("StockingSheer", Float) = 0
        _TessFactor ("Phong Tess Factor", Range(1, 6)) = 1
        _PhongShape ("Phong Shape", Range(0, 1)) = 0
        [HideInInspector] _PrismIsSkin ("PrismIsSkin", Float) = 0
        [HideInInspector] _PrismIsFace ("PrismIsFace", Float) = 0
        _LightTex ("Stage Light Tex", 2D) = "black" {}
        _Intensity ("Stage Light Intensity", Float) = 0
        _SpeedL ("Light Scroll X", Float) = 0
        _SpeedLY ("Light Scroll Y", Float) = 0
        _SpeedM ("Main Scroll X", Float) = 0
        _SpeedMY ("Main Scroll Y", Float) = 0
        _BloomThreshold ("Bloom Threshold", Float) = 0.01
        _BloomIntensity ("Bloom Intensity", Float) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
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
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #define PRISM_TESS 1
            #include "PrismCharacterCommon.hlsl"
            ENDHLSL
        }
        Pass
        {
            Name "FORWARD_OUTLINE"
            Tags { "LightMode"="LB_Outline02" }
            Cull Front ZWrite [_ZWrite] ZTest Less
            Stencil { Ref [_OutlineStencilRef] ReadMask [_OutlineStencilReadMask] Comp [_OutlineStencilComp] Pass Keep }
            HLSLPROGRAM
            #pragma target 4.6
            #pragma multi_compile_instancing
            #pragma vertex PrismTessVert
            #pragma hull PrismHull
            #pragma domain PrismDomain
            #pragma fragment PrismFrag
            #define PRISM_TESS 1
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
            Cull Back ZWrite [_ZWrite] ColorMask RGBA
            HLSLPROGRAM
            #pragma target 4.6
            #pragma multi_compile_instancing
            #pragma vertex PrismTessVert
            #pragma hull PrismHull
            #pragma domain PrismDomain
            #pragma fragment PrismFrag
            #define PRISM_TESS 1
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
        Pass
        {
            Name "GreaterDepth"
            Tags { "LightMode"="GreaterDepth" }
            Stencil { Ref 64 ReadMask 64 Comp Equal Pass Keep }
            Cull Back ZWrite Off ZTest Greater
            Blend SrcAlpha OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma target 4.5
            #pragma multi_compile_instancing
            #pragma vertex PrismVert
            #pragma fragment PrismFrag
            #define PRISM_BROW 1
            #include "PrismCharacterCommon.hlsl"
            ENDHLSL
        }
    }
    Fallback Off
}
