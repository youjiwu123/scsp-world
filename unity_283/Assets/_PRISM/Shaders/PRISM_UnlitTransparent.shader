Shader "PRISM/UnlitTransparent"
{
    Properties
    {
        _MainTex ("Main Tex", 2D) = "white" {}
        _Color ("Main Color", Color) = (1,1,1,1)
        _SpeedMainX ("Speed Main X", Float) = 0
        _SpeedMainY ("Speed Main Y", Float) = 0
        _LightInfluence ("LightInfluence", Float) = 1
        _Cull ("Culling", Float) = 2
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Transparent" "Queue"="Transparent" }
        Pass
        {
            Name "FORWARD"
            Tags { "LightMode"="UniversalForward" }
            Cull [_Cull] ZWrite Off ZTest LEqual
            Blend SrcAlpha OneMinusSrcAlpha, One One
            HLSLPROGRAM
            #pragma target 4.5
            #pragma multi_compile_instancing
            #pragma vertex VertUT
            #pragma fragment FragUT
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
            float4 _MainTex_ST, _Color;
            float _SpeedMainX, _SpeedMainY, _LightInfluence, _Cull;
            CBUFFER_END
            TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
            float4 _SaturateLightColorAmbientSky;
            float _PrismGlobalsReady, _GlobalMonochrome;
            struct Attr { float4 pos : POSITION; float2 uv : TEXCOORD0; };
            struct Vary { float4 posCS : SV_POSITION; float2 uv : TEXCOORD0; };
            Vary VertUT(Attr v)
            {
                Vary o;
                o.posCS = TransformObjectToHClip(v.pos.xyz);
                o.uv = TRANSFORM_TEX(v.uv, _MainTex) + _Time.y * float2(_SpeedMainX, _SpeedMainY);
                return o;
            }
            float4 FragUT(Vary i) : SV_Target
            {
                float4 c = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv);
                float3 sky = (_PrismGlobalsReady > 0.5) ? _SaturateLightColorAmbientSky.rgb : float3(1,1,1);
                c.rgb = lerp(c.rgb, c.rgb * sky, saturate(_LightInfluence));
                c.rgb = lerp(c.rgb, dot(c.rgb, float3(0.299, 0.587, 0.114)), _GlobalMonochrome);
                return c;
            }
            ENDHLSL
        }
    }
    Fallback Off
}
