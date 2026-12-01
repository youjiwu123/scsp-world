Shader "PRISM/CharacterUnlitBloom"
{
    Properties
    {
        _MainTex ("Main Tex", 2D) = "white" {}
        _Color ("Main Color", Color) = (1,1,1,1)
        _ZBias ("ZBias", Float) = 0
        _LightInfluence ("LightInfluence", Float) = 1
        _EmissionColor ("Emission Color", Color) = (0,0,0,1)
        _EmissionMap ("Emission Mask", 2D) = "white" {}
        _GlowInDarkness ("GlowInDarkness", Float) = 0
        _BloomThreshold ("Bloom Threshold", Float) = 0.01
        _BloomIntensity ("Bloom Intensity", Float) = 1
        _ZWrite ("ZWrite", Float) = 1
        _Cull ("Culling", Float) = 2
        _StencilRef ("Ref", Float) = 0
        _StencilReadMask ("ReadMask", Float) = 255
        _StencilWriteMask ("WriteMask", Float) = 255
        _StencilComp ("Comp", Float) = 8
        _StencilPass ("Pass", Float) = 0
        _StencilFail ("Fail", Float) = 0
        _StencilZFail ("ZFail", Float) = 0
        _UseAlphaClip ("UseAlphaClip", Float) = 0
        _Cutoff ("Cutoff", Float) = 0.5
        _CharacterIndex ("Character Index", Float) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Pass
        {
            Name "FORWARD"
            Tags { "LightMode"="UniversalForward" }
            Cull [_Cull] ZWrite [_ZWrite] ZTest LEqual
            Blend SrcAlpha OneMinusSrcAlpha, One One
            Stencil
            {
                Ref [_StencilRef] ReadMask [_StencilReadMask] WriteMask [_StencilWriteMask]
                Comp [_StencilComp] Pass [_StencilPass] Fail [_StencilFail] ZFail [_StencilZFail]
            }
            HLSLPROGRAM
            #pragma target 4.5
            #pragma multi_compile_instancing
            #pragma vertex PrismVert
            #pragma fragment FragUnlitBloom
            #pragma multi_compile_fragment _ ENABLE_EMISSIVE_COLOR
            #include "PrismCharacterCommon.hlsl"
            float4 FragUnlitBloom(Varyings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                Dither(i.positionCS.xy);
                for (int box = 0; box < _WarpCubeCount; ++box)
                {
                    float3 p = abs(mul(_WarpBoxInverseMatrices[box], float4(i.world, 1)).xyz);
                    if (max(p.x, max(p.y, p.z)) < 0.5) discard;
                }
                float2 uv = TRANSFORM_TEX(i.uv, _MainTex);
                float4 c = SAMPLE_TEXTURE2D_BIAS(_MainTex, sampler_MainTex, uv, _GlobalMipBias.x) * _Color;
                AlphaCut(c.a);
                float3 pl = PersonalLight();
                c.rgb = lerp(c.rgb, c.rgb * pl, saturate(_LightInfluence));
                c.rgb = Finish(c.rgb, uv, pl);
                return c;
            }
            ENDHLSL
        }
        Pass
        {
            Name "LDRBloom"
            Tags { "LightMode"="LDRBloom" }
            Cull [_Cull] ZWrite Off ZTest LEqual
            Blend SrcAlpha OneMinusSrcAlpha, One One
            HLSLPROGRAM
            #pragma target 4.5
            #pragma multi_compile_instancing
            #pragma vertex PrismVert
            #pragma fragment FragLdrBloom
            #include "PrismCharacterCommon.hlsl"
            float4 FragLdrBloom(Varyings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                float2 uv = TRANSFORM_TEX(i.uv, _MainTex);
                float4 c = SAMPLE_TEXTURE2D_BIAS(_MainTex, sampler_MainTex, uv, _GlobalMipBias.x) * _Color;
                AlphaCut(c.a);
                float3 pl = PersonalLight();
                float3 col = lerp(c.rgb, c.rgb * pl, saturate(_LightInfluence));
                // Exact official p1_LDRBloom_PS_f84da7b059.asm: Rec.709 threshold clip, no _BloomIntensity multiply.
                float luma = dot(col, float3(0.2126, 0.7152, 0.0722));
                clip(luma - _BloomThreshold);
                return float4(col, c.a);
            }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode"="ShadowCaster" }
            Cull Back ZWrite [_ZWrite] ZTest LEqual ColorMask 0
            HLSLPROGRAM
            #pragma target 4.5
            #pragma multi_compile_instancing
            #pragma vertex PrismVert
            #pragma fragment PrismFrag
            #define PRISM_DEPTH 1
            #include "PrismCharacterCommon.hlsl"
            ENDHLSL
        }
    }
    Fallback Off
}
