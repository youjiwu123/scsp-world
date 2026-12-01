Shader "PRISM/CharacterUnlit"
{
    Properties
    {
        _MainTex ("Main Tex", 2D) = "white" {}
        _Color ("Main Color", Color) = (1,1,1,1)
        _ZBias ("ZBias", Float) = 0
        _LightInfluence ("LightInfluence", Float) = 1
        _BlendSrcFactor ("Src Factor (RGB)", Float) = 1
        _BlendDstFactor ("Dst Factor (RGB)", Float) = 0
        _BlendAlphaSrcFactor ("Src Alpha Factor (A)", Float) = 1
        _BlendAlphaDstFactor ("Dst Alpha Factor (A)", Float) = 1
        _ZWrite ("ZWrite", Float) = 1
        _Cull ("Culling", Float) = 2
        _UseAlphaClip ("UseAlphaClip", Float) = 0
        _Cutoff ("Cutoff", Float) = 0.5
        _CharacterIndex ("Character Index", Float) = 0
        _PrismBrow ("PrismBrow", Float) = 0
        _BrowOpacity ("BrowOpacity", Float) = 0.4
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Pass
        {
            Name "FORWARD"
            Tags { "LightMode"="UniversalForward" }
            Cull [_Cull] ZWrite [_ZWrite] ZTest LEqual
            Blend [_BlendSrcFactor] [_BlendDstFactor], [_BlendAlphaSrcFactor] [_BlendAlphaDstFactor]
            HLSLPROGRAM
            #pragma target 4.5
            #pragma multi_compile_instancing
            #pragma vertex PrismVert
            #pragma fragment FragUnlit
            #include "PrismCharacterCommon.hlsl"
            float4 FragUnlit(Varyings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                Dither(i.positionCS.xy);
                for (int box = 0; box < _WarpCubeCount; ++box)
                {
                    float3 p = abs(mul(_WarpBoxInverseMatrices[box], float4(i.world, 1)).xyz);
                    if (max(p.x, max(p.y, p.z)) < 0.5) discard;
                }
                float4 c = SAMPLE_TEXTURE2D_BIAS(_MainTex, sampler_MainTex, TRANSFORM_TEX(i.uv, _MainTex), _GlobalMipBias.x) * _Color;
                AlphaCut(c.a);
                float3 pl = PersonalLight();
                c.rgb = lerp(c.rgb, c.rgb * pl, saturate(_LightInfluence));
                return float4(Monochrome(c.rgb), c.a);
            }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            Cull [_Cull] ZWrite [_ZWrite] ColorMask RGBA
            HLSLPROGRAM
            #pragma target 4.5
            #pragma multi_compile_instancing
            #pragma vertex PrismVert
            #pragma fragment PrismFrag
            #define PRISM_DEPTH 1
            #include "PrismCharacterCommon.hlsl"
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode"="ShadowCaster" }
            Cull Back ZWrite On ZTest LEqual ColorMask 0
            HLSLPROGRAM
            #pragma target 4.5
            #pragma multi_compile_instancing
            #pragma vertex PrismVert
            #pragma fragment PrismFrag
            #pragma multi_compile _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            #define PRISM_SHADOW 1
            #include "PrismCharacterCommon.hlsl"
            ENDHLSL
        }
        Pass
        {
            Name "PrismSelfShadowCaster"
            Tags { "LightMode"="PrismSelfShadowCaster" }
            Cull Back ZWrite On ColorMask 0
            HLSLPROGRAM
            #pragma target 4.5
            #pragma multi_compile_instancing
            #pragma vertex PrismVert
            #pragma fragment PrismFrag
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
