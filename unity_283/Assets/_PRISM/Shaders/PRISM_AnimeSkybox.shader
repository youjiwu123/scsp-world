Shader "PRISM/AnimeSkybox"
{
    Properties
    {
        [Header(Mode)]
        [Toggle] _UsePanoramaTex ("Use External Panorama Texture (CC0 2:1)", Float) = 0
        [NoScaleOffset] _PanoramaTex ("External Panorama Texture (2:1)", 2D) = "black" {}
        _PanoramaRotation ("Panorama Rotation (Deg)", Range(0, 360)) = 0
        _PanoramaExposure ("Panorama Exposure", Range(0.1, 3.0)) = 1.0
        _PanoramaTint ("Panorama Tint", Color) = (1, 1, 1, 1)

        [Header(Sky Gradient)]
        _ZenithColor ("Zenith Color", Color) = (0.16, 0.56, 0.96, 1)
        _MidSkyColor ("Mid Sky Color", Color) = (0.42, 0.78, 0.99, 1)
        _HorizonColor ("Horizon Color", Color) = (0.86, 0.96, 1.00, 1)
        _GroundColor ("Ground Haze Color", Color) = (0.72, 0.84, 0.94, 1)
        _HorizonSharpness ("Horizon Sharpness", Range(0.5, 8.0)) = 2.6

        [Header(Sun and Moon)]
        _CelestialDir ("Celestial Direction (XYZ)", Vector) = (-0.32, 0.48, -0.82, 0)
        _CelestialColor ("Sun/Moon Disc Color", Color) = (1.0, 0.98, 0.92, 1)
        _CelestialGlowColor ("Sun/Moon Halo Color", Color) = (1.0, 0.95, 0.85, 1)
        _CelestialSize ("Disc Angular Radius", Range(0.005, 0.12)) = 0.032
        _CelestialGlowPower ("Halo Falloff Power", Range(2.0, 64.0)) = 10.0
        _CelestialGlowIntensity ("Halo Intensity", Range(0.0, 2.0)) = 0.45
        _IsMoon ("Moon Mode (0=Sun, 1=Moon)", Range(0, 1)) = 0

        [Header(Anime Clouds)]
        _CloudLightColor ("Cloud Lit Color", Color) = (1.0, 1.0, 1.0, 1)
        _CloudShadowColor ("Cloud Shadow Color", Color) = (0.68, 0.82, 0.95, 1)
        _CloudCoverage ("Cloud Coverage", Range(0.0, 1.0)) = 0.48
        _CloudOpacity ("Cloud Opacity", Range(0.0, 1.0)) = 0.92
        _CloudSoftness ("Cloud Edge Softness", Range(0.02, 0.45)) = 0.14
        _CloudScale ("Cloud Scale", Range(0.3, 4.0)) = 1.25
        _CloudSeed ("Cloud Offset (XY)", Vector) = (0.18, 0.42, 0, 0)

        [Header(Night Stars)]
        _StarIntensity ("Starfield Intensity", Range(0.0, 2.0)) = 0.0
        _StarDensity ("Star Density", Range(30.0, 220.0)) = 115.0
    }

    SubShader
    {
        Tags { "Queue"="Background" "RenderType"="Background" "PreviewType"="Skybox" "RenderPipeline"="UniversalPipeline" }
        Cull Off
        ZWrite Off

        Pass
        {
            Name "PRISM_ANIME_SKYBOX"
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex SkyVert
            #pragma fragment SkyFrag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            CBUFFER_START(UnityPerMaterial)
            float _UsePanoramaTex, _PanoramaRotation, _PanoramaExposure;
            float4 _PanoramaTint;
            float4 _ZenithColor, _MidSkyColor, _HorizonColor, _GroundColor;
            float _HorizonSharpness;
            float4 _CelestialDir, _CelestialColor, _CelestialGlowColor;
            float _CelestialSize, _CelestialGlowPower, _CelestialGlowIntensity, _IsMoon;
            float4 _CloudLightColor, _CloudShadowColor, _CloudSeed;
            float _CloudCoverage, _CloudOpacity, _CloudSoftness, _CloudScale;
            float _StarIntensity, _StarDensity;
            CBUFFER_END

            TEXTURE2D(_PanoramaTex);
            SAMPLER(sampler_PanoramaTex);

            struct Attributes
            {
                float4 positionOS : POSITION;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 viewDirWS : TEXCOORD0;
            };

            Varyings SkyVert(Attributes v)
            {
                Varyings o;
                o.positionCS = TransformObjectToHClip(v.positionOS.xyz);
                o.viewDirWS = v.positionOS.xyz;
                return o;
            }

            float Hash21(float2 p)
            {
                p = frac(p * float2(234.34, 435.345));
                p += dot(p, p + 34.23);
                return frac(p.x * p.y);
            }

            float3 Hash33(float3 p3)
            {
                p3 = frac(p3 * float3(0.1031, 0.1030, 0.0973));
                p3 += dot(p3, p3.yxz + 33.33);
                return frac((p3.xxy + p3.yxx) * p3.zyx);
            }

            float ValueNoise2D(float2 p)
            {
                float2 i = floor(p);
                float2 f = frac(p);
                float2 u = f * f * (3.0 - 2.0 * f);
                float a = Hash21(i + float2(0.0, 0.0));
                float b = Hash21(i + float2(1.0, 0.0));
                float c = Hash21(i + float2(0.0, 1.0));
                float d = Hash21(i + float2(1.0, 1.0));
                return lerp(lerp(a, b, u.x), lerp(c, d, u.x), u.y);
            }

            float CloudFbm(float2 p)
            {
                float v = 0.0;
                float amp = 0.52;
                float2x2 rot = float2x2(0.80, -0.60, 0.60, 0.80);
                [unroll]
                for (int i = 0; i < 5; i++)
                {
                    v += amp * ValueNoise2D(p);
                    p = mul(rot, p) * 2.04 + float2(13.7, 7.3);
                    amp *= 0.48;
                }
                return v;
            }

            float3 EvaluateStarLayer(float3 dir, float density)
            {
                float3 p = dir * density;
                float3 id = floor(p);
                float3 f = frac(p) - 0.5;
                float3 rnd = Hash33(id);
                // Keep sparse, crisp pinpoint anime stars clearly readable through indoor windows
                if (rnd.x < 0.880) return 0.0;
                float3 offset = (rnd - 0.5) * 0.64;
                float dist = length(f - offset);
                float radius = lerp(0.085, 0.185, frac(rnd.y * 19.37));
                float star = smoothstep(radius, radius * 0.16, dist);
                float core = smoothstep(radius * 0.60, 0.0, dist) * 0.75;
                float brightness = lerp(0.75, 1.85, frac(rnd.z * 41.73));
                // Subtle star tint: cool blue-white to pale warm cream
                float3 starCol = lerp(float3(0.78, 0.90, 1.0), float3(1.0, 0.96, 0.86), rnd.y);
                return starCol * ((star + core) * brightness);
            }

            float4 SkyFrag(Varyings i) : SV_Target
            {
                float3 dir = normalize(i.viewDirWS);

                // Mode 1: Drop-in external 2:1 equirectangular panorama (e.g. CC0 4K anime skyboxes)
                if (_UsePanoramaTex > 0.5)
                {
                    float rad = radians(_PanoramaRotation);
                    float s = sin(rad), c = cos(rad);
                    float3 rdir = float3(dir.x * c - dir.z * s, dir.y, dir.x * s + dir.z * c);
                    float u = frac(atan2(rdir.x, rdir.z) / (2.0 * PI) + 0.5);
                    float v = asin(clamp(rdir.y, -1.0, 1.0)) / PI + 0.5;
                    float3 pano = SAMPLE_TEXTURE2D(_PanoramaTex, sampler_PanoramaTex, float2(u, v)).rgb;
                    return float4(pano * _PanoramaTint.rgb * _PanoramaExposure, 1.0);
                }

                // Mode 2: PRISM-harmonized procedural anime sky (Gamma-calibrated)
                float h = dir.y;
                float upMask = saturate(h);

                // Smooth 3-band anime vertical gradient calibrated for both indoor window sightlines (0..10 deg) and open outdoor sky
                float horizonBlend = pow(1.0 - upMask, _HorizonSharpness);
                float zenithBlend = smoothstep(0.03, 0.36, upMask);
                float3 sky = lerp(_MidSkyColor.rgb, _ZenithColor.rgb, zenithBlend);
                sky = lerp(sky, _HorizonColor.rgb, horizonBlend);

                // Soft atmospheric haze below horizon
                if (h < 0.0)
                {
                    float downBlend = smoothstep(0.0, -0.35, h);
                    sky = lerp(_HorizonColor.rgb, _GroundColor.rgb, downBlend);
                }

                float3 celDir = normalize(_CelestialDir.xyz);
                float celDot = dot(dir, celDir);
                float celAngle = acos(clamp(celDot, -1.0, 1.0));

                // Wide atmospheric sun/moon glow around celestial body & horizon band
                float glow = pow(saturate(celDot), _CelestialGlowPower) * _CelestialGlowIntensity;
                float wideGlow = pow(saturate(celDot), max(_CelestialGlowPower * 0.28, 1.5)) * (_CelestialGlowIntensity * 0.42);
                sky += _CelestialGlowColor.rgb * (glow + wideGlow) * smoothstep(-0.12, 0.08, h);

                // Night starfield (behind clouds, visible down to low window angles, attenuated near moon glow)
                float3 stars = 0.0;
                if (_StarIntensity > 0.001 && h > -0.02)
                {
                    float starHorizonFade = smoothstep(-0.01, 0.06, h);
                    float moonSuppress = 1.0 - smoothstep(_CelestialSize * 1.15, _CelestialSize * 2.8, celAngle) * 0.75;
                    stars = EvaluateStarLayer(dir, _StarDensity) + EvaluateStarLayer(dir, _StarDensity * 1.65) * 0.65;
                    stars *= _StarIntensity * starHorizonFade * moonSuppress;
                    sky += stars;
                }

                // Sun or Moon disc (crisp anime silhouette with soft edge anti-aliasing)
                float discEdge = max(_CelestialSize * 0.09, 0.0015);
                float disc = 1.0 - smoothstep(_CelestialSize - discEdge, _CelestialSize + discEdge, celAngle);
                if (disc > 0.001)
                {
                    float3 discCol = _CelestialColor.rgb;
                    if (_IsMoon > 0.5)
                    {
                        // Subtle painted lunar maria craters on full moon disc
                        float3 rightAxis = normalize(cross(float3(0, 1, 0), celDir));
                        float3 upAxis = normalize(cross(celDir, rightAxis));
                        float2 moonUV = float2(dot(dir - celDir, rightAxis), dot(dir - celDir, upAxis)) / max(_CelestialSize, 1e-4);
                        float maria = CloudFbm(moonUV * 2.2 + float2(3.1, 1.7));
                        discCol *= lerp(0.84, 1.04, smoothstep(0.32, 0.72, maria));
                    }
                    sky = lerp(sky, discCol, disc * smoothstep(-0.04, 0.01, h));
                }

                // Stylized anime layered clouds (visible cleanly across both low window angles and high open sky)
                if (_CloudOpacity > 0.001 && h > -0.04)
                {
                    float projH = max(h, -0.02) + 0.19;
                    float2 cloudUV = dir.xz / projH * _CloudScale + _CloudSeed.xy;
                    float baseShape = CloudFbm(cloudUV);
                    float detail = CloudFbm(cloudUV * 2.45 + float2(4.2, -2.9));
                    float density = baseShape * 0.70 + detail * 0.30;

                    // Offset sample toward sun/moon for classic anime cel-lit cloud rim & shadow underside
                    float2 sunShift = celDir.xz * 0.08;
                    float litSample = CloudFbm(cloudUV + sunShift);
                    float cloudLight = saturate((density - litSample) * 2.8 + 0.58);

                    float threshold = 1.0 - _CloudCoverage;
                    float cloudMask = smoothstep(threshold - _CloudSoftness, threshold + _CloudSoftness, density);
                    float bandFade = smoothstep(-0.03, 0.035, h) * (1.0 - smoothstep(0.68, 0.96, h) * 0.35);
                    cloudMask *= bandFade * _CloudOpacity;

                    float3 cloudCol = lerp(_CloudShadowColor.rgb, _CloudLightColor.rgb, smoothstep(0.22, 0.84, cloudLight));
                    // Silver/gold lining when clouds pass near the sun or moon
                    float silverLining = pow(saturate(celDot), 6.0) * (1.0 - cloudMask * 0.45) * 0.48;
                    cloudCol += _CelestialGlowColor.rgb * silverLining;

                    // Clouds gently veil stars and sky behind them
                    sky = lerp(sky, cloudCol, saturate(cloudMask));
                }

                return float4(saturate(sky), 1.0);
            }
            ENDHLSL
        }
    }
    Fallback Off
}
