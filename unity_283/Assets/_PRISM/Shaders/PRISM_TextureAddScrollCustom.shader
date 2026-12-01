Shader "PRISM/TextureAddScrollCustom"
{
    Properties
    {
        _MainTex ("Main Tex", 2D) = "white" {}
        _LightTex ("Light Tex", 2D) = "white" {}
        _Color ("Main Color", Color) = (1,1,1,1)
        _Intensity ("Intensity", Float) = 1
        _SpeedM ("Main Scroll X", Float) = 0
        _SpeedMY ("Main Scroll Y", Float) = 0
        _SpeedL ("Light Scroll X", Float) = 0
        _SpeedLY ("Light Scroll Y", Float) = 0
        _ZBias ("ZBias", Float) = 0
        _Cull ("Culling", Float) = 0
        _CharacterIndex ("Character Index", Float) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Transparent" "Queue"="Transparent" }
        Pass
        {
            Name "FORWARD"
            Tags { "LightMode"="UniversalForward" }
            Cull [_Cull] ZWrite Off ZTest LEqual
            Blend SrcAlpha One, SrcAlpha One
            HLSLPROGRAM
            #pragma target 4.5
            #pragma multi_compile_instancing
            #pragma vertex VertAddScrollC
            #pragma fragment FragAddScrollC
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
            float4 _MainTex_ST, _LightTex_ST, _Color;
            float _Intensity, _SpeedM, _SpeedMY, _SpeedL, _SpeedLY, _ZBias, _Cull, _CharacterIndex;
            CBUFFER_END
            float _CameraClipBias;
            TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
            TEXTURE2D(_LightTex); SAMPLER(sampler_LightTex);
            struct Attr { float4 pos : POSITION; float2 uv : TEXCOORD0; float2 uv2 : TEXCOORD1; float4 col : COLOR; };
            struct Vary { float4 posCS : SV_POSITION; float2 uv : TEXCOORD0; float2 uv2 : TEXCOORD1; float4 col : COLOR; };
            Vary VertAddScrollC(Attr v)
            {
                Vary o;
                o.posCS = TransformObjectToHClip(v.pos.xyz);
                // Exact official p0_Pass0_VS_17c5ea53ed.asm: apply (_ZBias + 0.01) clip-space bias.
                o.posCS.z -= (_ZBias + 0.01) * _CameraClipBias / max(abs(o.posCS.w), 1e-5);
                o.uv = TRANSFORM_TEX(v.uv, _MainTex) + _Time.y * float2(_SpeedM, _SpeedMY);
                o.uv2 = TRANSFORM_TEX(v.uv2, _LightTex) + _Time.y * float2(_SpeedL, _SpeedLY);
                o.col = v.col;
                return o;
            }
            float4 FragAddScrollC(Vary i) : SV_Target
            {
                float4 m = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv);
                float4 l = SAMPLE_TEXTURE2D(_LightTex, sampler_LightTex, i.uv2);
                // Exact official p0_Pass0_PS_5a71526d51.asm: no _Color multiply.
                float4 c = m * l * i.col;
                c.rgb *= _Intensity;
                return c;
            }
            ENDHLSL
        }
    }
    Fallback Off
}
