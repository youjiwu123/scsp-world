Shader "PRISM/MaskedRigid"
{
    Properties
    {
        _MainTex ("Main Tex", 2D) = "white" {}
        _Color ("Main Color", Color) = (1,1,1,1)
        _BlendSrcFactor ("Src Factor (RGB)", Float) = 5
        _BlendDstFactor ("Dst Factor (RGB)", Float) = 10
        _ZWrite ("ZWrite", Float) = 1
        _ZTest ("ZTest", Float) = 8
        _Cull ("Culling", Float) = 2
        _StencilRef ("Ref, ReadMask, WriteMask", Float) = 32
        _CharacterIndex ("Character Index", Float) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry+11" }
        Pass
        {
            Name "FORWARD"
            Tags { "LightMode"="UniversalForward" }
            Cull Back ZWrite [_ZWrite] ZTest [_ZTest]
            Blend [_BlendSrcFactor] [_BlendDstFactor], [_BlendSrcFactor] [_BlendDstFactor]
            Stencil { Ref [_StencilRef] ReadMask [_StencilRef] WriteMask [_StencilRef] Comp Equal Pass Keep }
            HLSLPROGRAM
            #pragma target 4.5
            #pragma multi_compile_instancing
            #pragma vertex PrismVert
            #pragma fragment FragMaskedRigid
            #include "PrismCharacterCommon.hlsl"
            float4 FragMaskedRigid(Varyings i) : SV_Target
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
                return float4(c.rgb * PersonalLight(), c.a);
            }
            ENDHLSL
        }
    }
    Fallback Off
}
