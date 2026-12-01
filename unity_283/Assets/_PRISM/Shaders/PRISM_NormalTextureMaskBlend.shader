Shader "PRISM/NormalTextureMaskBlend"
{
    Properties
    {
        _MainTex ("Main Tex", 2D) = "white" {}
        _Color ("Main Color", Color) = (1,1,1,1)
        _ZBias ("ZBias", Float) = 0
        _LightInfluence ("LightInfluence", Float) = 1
        _BlendSrcFactor ("Src Factor (RGB)", Float) = 5
        _BlendDstFactor ("Dst Factor (RGB)", Float) = 10
        _ZWrite ("ZWrite", Float) = 0
        _Cull ("Culling", Float) = 2
        _StencilRef ("Ref", Float) = 1
        _StencilReadMask ("ReadMask", Float) = 1
        _StencilWriteMask ("WriteMask", Float) = 0
        _CharacterIndex ("Character Index", Float) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Transparent" "Queue"="Transparent" }
        Pass
        {
            Name "FORWARD"
            Tags { "LightMode"="UniversalForward" }
            Cull [_Cull] ZWrite [_ZWrite] ZTest LEqual
            Blend [_BlendSrcFactor] [_BlendDstFactor], One One
            Stencil { Ref [_StencilRef] ReadMask [_StencilReadMask] WriteMask [_StencilWriteMask] Comp Equal Pass Keep }
            HLSLPROGRAM
            #pragma target 4.5
            #pragma multi_compile_instancing
            #pragma vertex PrismVert
            #pragma fragment FragMaskBlend
            #include "PrismCharacterCommon.hlsl"
            float4 FragMaskBlend(Varyings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                Dither(i.positionCS.xy);
                for (int box = 0; box < _WarpCubeCount; ++box)
                {
                    float3 p = abs(mul(_WarpBoxInverseMatrices[box], float4(i.world, 1)).xyz);
                    if (max(p.x, max(p.y, p.z)) < 0.5) discard;
                }
                float4 tex = SAMPLE_TEXTURE2D_BIAS(_MainTex, sampler_MainTex, TRANSFORM_TEX(i.uv, _MainTex), _GlobalMipBias.x);
                // Exact official batch1/normaltexturemaskblend PS:114-123 (4-channel lerp toward 1.0):
                if (abs(_BlendSrcFactor - 2.0) < 0.1)
                {
                    return (tex - 1.0) * _Color.a + 1.0;
                }
                float4 col = tex * _Color;
                col.rgb = lerp(col.rgb, col.rgb * PersonalLight(), saturate(_LightInfluence));
                return col;
            }
            ENDHLSL
        }
    }
    Fallback Off
}
