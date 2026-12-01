#ifndef PRISM_CHARACTER_COMMON_INCLUDED
#define PRISM_CHARACTER_COMMON_INCLUDED
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
#include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Shadow/ShadowSamplingTent.hlsl"

// Identical layout across all passes, including the auxiliary shader aliases.
CBUFFER_START(UnityPerMaterial)
float4 _MainTex_ST, _IrisTex_ST, _LightTex_ST, _Color, _DarkColor, _BrightColor, _EmissionColor;
float4 _OutlineColor, _OutlineColorAdd, _SpecularColor, _AngelRingColor, _IrisUV;
float4 _ReferencePoint, _PlanePoint, _PlaneNormal, _CameraDir, _RimColor;
float _CharacterIndex, _LightInfluence, _GlowInDarkness, _ZBias;
float _ShadeOn, _ShadeEffect, _Metallic, _Roughness;
float _OutlineWidth, _OutlineAdjust, _ClipInnerLine, _UseAlphaClip, _Cutoff, _Cull;
float _BlendSrcFactor, _UseNormalMap, _BumpScale;
float _BiasRate, _BiasMax, _AngelRingNoiseScale, _AngelRingNoiseOffset;
float _RaiseBaseLightInfluence, _HighlightLightInfluence, _Flip, _Speed, _Rows, _Columns;
float _FakeShadowOffset, _UseSpriteAnimation, _PrismBrow, _BrowOpacity, _StockingSheer;
float _TessFactor, _PhongShape;
float _PrismIsSkin, _PrismIsFace;
float _Intensity, _SpeedL, _SpeedLY, _SpeedM, _SpeedMY, _BloomThreshold, _BloomIntensity;
CBUFFER_END

TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
TEXTURE2D(_ShadeTex); SAMPLER(sampler_ShadeTex);
TEXTURE2D(_EmissionMap); SAMPLER(sampler_EmissionMap);
TEXTURE2D(_OutlineTex); SAMPLER(sampler_OutlineTex);
TEXTURE2D(_SpecularMap); SAMPLER(sampler_SpecularMap);
TEXTURE2D(_RimEffectTex); SAMPLER(sampler_RimEffectTex);
TEXTURE2D(_BaseTex); SAMPLER(sampler_BaseTex);
TEXTURE2D(_IrisTex); SAMPLER(sampler_IrisTex);
TEXTURE2D(_HighLightTex); SAMPLER(sampler_HighLightTex);
TEXTURE2D(_NoiseTex); SAMPLER(sampler_NoiseTex);
TEXTURE2D(_MaskTex); SAMPLER(sampler_MaskTex);
TEXTURE2D(_LightTex); SAMPLER(sampler_LightTex);
TEXTURE2D(_BumpMap); SAMPLER(sampler_BumpMap);
TEXTURECUBE(_AngelRingTex); SAMPLER(sampler_AngelRingTex);

// Slot data is shared by draws in both eyes. An unbound manager gives neutral lighting.
float4 _PersonalLightBuffer[28], _SaturateLightColorAmbientSky;
float4 _OutlineAdjustBuffer[28], _OutlineColorAddBuffer[28], _EyeParameterBuffer[28];
StructuredBuffer<float4x4> _WarpBoxInverseMatrices;
int _WarpCubeCount;
float _DitherStrengthBuffer[28], _ScaleZBuffer[28], _HighlightShakingBuffer[28];
struct PrismHead { float4 row0, row1, row2, reserved, radiusCenter; };
StructuredBuffer<PrismHead> _AngelRingBuffer;
float4 _PrismPlaneReference[28], _PrismPlanePoint[28], _PrismPlaneNormal[28], _PrismPlaneCameraDir[28];
float4 _PrismGlobalRimColor;
float _PrismGlobalsReady, _DiffuseBorder, _DiffuseBlur, _CameraClipBias, _GlobalMonochrome;
float _RimWidth, _RimSpread, _RimFeather, _RimBlur, _RimDiffuseRate, _RimPower, _RimIntensity, _RimBorder;
float _PrismRimEnabled, _PrismRimMinJump, _PrismRimSkinScale, _PrismRimAllowFallback;
float3 _RimLightDirection, _LightDirection, _LightPosition;
float4x4 _PrismSelfShadowWorldToClip;
TEXTURE2D_SHADOW(_PrismCharSelfShadowMapRT); SAMPLER_CMP(sampler_PrismCharSelfShadowMapRT);
float4 _PrismCharSelfShadowMapRT_TexelSize, _PrismSelfShadowParam, _PrismSelfShadowSoftShadowParam;
float3 _PrismSelfShadowLightDirection;
float _PrismSelfShadowRange, _PrismSelfShadowUseNdotLFix;
float _PrismGlobalSelfShadowReceiverDepthBias, _PrismGlobalSelfShadowReceiverNormalBias;
float _PrismTessGlobalEnable, _PrismTessMinDist, _PrismTessMaxDist;

// Official Parity Mode (1 = 100% DXBC-faithful; 0 = V2 cosmetic overrides).
float _PrismOfficialParity;
float _PrismEnableEyelidShadow, _PrismEnableNoseSoften, _PrismEnableClothPushback;
float _PrismEnableCloseOutlineDamp, _PrismEnableAngelRingBoost, _PrismEnableStockingSheer;
float _PrismHairFallbackNdotL, _PrismMatteIndirectSuppress;

struct Attributes
{
    float4 positionOS : POSITION;
    float3 normalOS : NORMAL;
    float4 tangentOS : TANGENT;
    float2 uv : TEXCOORD0;
    float2 uv2 : TEXCOORD1;
    UNITY_VERTEX_INPUT_INSTANCE_ID
};
struct Varyings
{
    float4 positionCS : SV_POSITION;
    float3 world : TEXCOORD0;
    float3 normal : TEXCOORD1;
    float2 uv : TEXCOORD2;
    float2 uv2 : TEXCOORD3;
    UNITY_VERTEX_INPUT_INSTANCE_ID
    UNITY_VERTEX_OUTPUT_STEREO
};
int PrismSlot() { return (int)clamp(_CharacterIndex, 0, 27); }
float3 PersonalLight()
{
    if (_PrismGlobalsReady == 0) return 1;
    return _SaturateLightColorAmbientSky.rgb + (_PersonalLightBuffer[PrismSlot()].rgb - 0.5) * 2;
}
void Dither(float2 pixel)
{
    // Exact official DXBC Bayer 4x4 indexing: ((uint)v0.x & 3) * 4 + ((uint)v0.y & 3)
    static const float bayer[16] = {1,9,3,11,13,5,15,7,4,12,2,10,16,8,14,6};
    uint2 xy = (uint2)pixel & 3u;
    clip(bayer[xy.x * 4 + xy.y] / 17.0 - _DitherStrengthBuffer[PrismSlot()]);
}
void AlphaCut(float alpha)
{
    if (_UseAlphaClip != 0)
    {
        float thresh = (_PrismOfficialParity > 0.5) ? 0.5 : _Cutoff;
        clip(alpha - thresh);
    }
}
float3 Monochrome(float3 c) { return lerp(c, dot(c, float3(0.299,0.587,0.114)), _GlobalMonochrome); }
float3 ApplyEmission(float3 c, float2 uv, float3 personal)
{
#if defined(ENABLE_EMISSIVE_COLOR) && !defined(PRISM_NO_EMISSION)
    float4 e = SAMPLE_TEXTURE2D_BIAS(_EmissionMap, sampler_EmissionMap, uv, _GlobalMipBias.x);
    if (_PrismOfficialParity > 0.5)
    {
        if (_GlowInDarkness != 0)
        {
            float dark = smoothstep(0, 1, saturate(1 - dot(personal, float3(0.2126729,0.7151522,0.072175))));
            c = lerp(c, e.rgb * _EmissionColor.rgb, e.a * dark);
        }
        else
        {
            c += e.r * _EmissionColor.rgb;
        }
        return c;
    }
    float3 emColor = _EmissionColor.rgb * (1.0 + saturate(_BloomIntensity) * 0.25);
    if (_GlowInDarkness != 0)
    {
        float dark = smoothstep(0, 1, saturate(1 - dot(personal, float3(0.2126729,0.7151522,0.072175))));
        c = lerp(c, e.rgb * emColor, e.a * dark);
    }
    else
    {
        float3 em = e.r * emColor;
        float peak = max(em.r, max(em.g, em.b));
        c += em / (1.0 + 0.35 * max(peak - 1.0, 0.0));
    }
    return c;
#else
    return c;
#endif
}
float3 Finish(float3 c, float2 uv, float3 personal)
{
    return Monochrome(ApplyEmission(c, uv, personal));
}
float HairPlaneBias(float3 world, float3 viewNormal, bool useZMask)
{
    int slot = PrismSlot();
    float3 referenceWS = _PrismPlaneReference[slot].xyz;
    float3 planeWS = _PrismPlanePoint[slot].xyz;
    float3 normal = _PrismPlaneNormal[slot].xyz;
    float3 camDir = _PrismPlaneCameraDir[slot].xyz;
    if (dot(camDir, camDir) < 1e-6) camDir = GetWorldSpaceNormalizeViewDir(referenceWS);
    float side = sign(dot(world - planeWS, normal)) * sign(dot(camDir, normal));
    float dist = max(dot(world - referenceWS, SafeNormalize(planeWS - referenceWS)), 0.0);
    // Exact hair_VS:61 uses abs(min(dist * _BiasRate, _BiasMax)) * side
    float planeBias = max(abs(min(dist * _BiasRate, _BiasMax)) * side, 0.0);
    if (!useZMask) return planeBias;
    float projectedZ = mul((float3x3)UNITY_MATRIX_P, viewNormal).z;
    return projectedZ > 0 ? planeBias : 0.0;
}
Varyings PrismFinalizeVertex(float3 worldPos, float3 normalWS, float3 smoothNormalWS, float2 uv, float2 uv2)
{
    Varyings o = (Varyings)0;
    o.world = worldPos;
    o.normal = normalWS;
    o.positionCS = TransformWorldToHClip(o.world);
    o.uv = uv;
    o.uv2 = uv2;
    float bias = _ZBias;
#if defined(PRISM_OUTLINE)
    int slot = PrismSlot();
    float3 viewN = TransformWorldToViewDir(smoothNormalWS, true);
    float4 outAdj = _OutlineAdjustBuffer[slot];
    float adjScale = (_PrismGlobalsReady > 0.5) ? outAdj.x : 1.0;
    float adjLod = (_PrismGlobalsReady > 0.5) ? outAdj.y : 0.0;
    float2 om = SAMPLE_TEXTURE2D_LOD(_OutlineTex, sampler_OutlineTex, uv, adjLod).rg;
    float t = smoothstep(0.72, 0.85, _ScaleZBuffer[slot]);
    float scale = 1.0 + (om.r - om.g) / max(om.r, 0.1) * (t - 1.0);
    #if defined(PRISM_HAIR)
        bias += HairPlaneBias(o.world, viewN, true);
        scale = 1.0; // Hair VS 00614..00646 uses the red channel at every distance.
    #endif
    // Exact official characteroutline_VS:52-56 & hair_VS:99-103 projection dp2 including viewN.z terms.
    float2 projN = float2(
        UNITY_MATRIX_P._m00 * viewN.x + UNITY_MATRIX_P._m02 * viewN.z,
        UNITY_MATRIX_P._m11 * viewN.y + UNITY_MATRIX_P._m12 * viewN.z
    );
    float closeOutlineScale = (_PrismEnableCloseOutlineDamp > 0.5)
        ? lerp(0.56, 1.0, smoothstep(0.75, 2.2, abs(o.positionCS.w))) : 1.0;
    o.positionCS.xy += projN * _OutlineWidth * om.r * adjScale * scale * closeOutlineScale;
    #if !defined(PRISM_HAIR)
        // Exact official characteroutline_205_VS_SM40.asm 00237..00259: ONLY min(viewN.z * 0.01, 0.0) + _ZBias.
        bias += min(viewN.z * 0.01, 0.0);
        if (_PrismEnableClothPushback > 0.5)
        {
            float isCloth = 1.0 - saturate(_PrismIsSkin + _PrismIsFace);
            float backFacing = saturate(-viewN.z);
            float clothPush = isCloth * (0.010 + 0.072 * pow(backFacing, 0.75));
            bias -= max(_Cull < 0.5 ? 0.015 : 0.0, clothPush);
        }
    #endif
#elif defined(PRISM_FAKE)
    if (_PrismOfficialParity > 0.5)
    {
        // Exact official fakeshadow_001_VS: offset ONLY clip-space XY, keeping ZW and worldPos untouched.
        float3 fakeDir = SafeNormalize(_MainLightPosition.xyz) * _FakeShadowOffset;
        o.positionCS.xy -= mul((float3x3)UNITY_MATRIX_VP, fakeDir).xy;
        bias = 0;
    }
    else
    {
        float3 fakeLightDir = SafeNormalize(_MainLightPosition.xyz);
        float3 fakeViewDir = GetWorldSpaceNormalizeViewDir(o.world);
        o.world -= fakeLightDir * (_FakeShadowOffset * 1.45);
        o.world += fakeViewDir * 0.0055;
        o.positionCS = TransformWorldToHClip(o.world);
        bias = 0;
    }
#elif defined(PRISM_EYE)
    o.uv.x = lerp(o.uv.x, 1 - o.uv.x, _Flip);
#elif defined(PRISM_SHADOW)
    float3 shadowDir = _LightDirection;
    #if defined(_CASTING_PUNCTUAL_LIGHT_SHADOW)
        shadowDir = SafeNormalize(_LightPosition - o.world);
    #endif
    o.positionCS = TransformWorldToHClip(ApplyShadowBias(o.world, o.normal, shadowDir));
    #if UNITY_REVERSED_Z
        o.positionCS.z = min(o.positionCS.z, o.positionCS.w * UNITY_NEAR_CLIP_VALUE);
    #else
        o.positionCS.z = max(o.positionCS.z, o.positionCS.w * UNITY_NEAR_CLIP_VALUE);
    #endif
    bias = 0;
#elif defined(PRISM_SELF_CASTER)
    o.positionCS = mul(_PrismSelfShadowWorldToClip, float4(o.world, 1));
    bias = 0;
#elif defined(PRISM_HAIR)
    // Official hair_001_VS (FORWARD) and hair_054_VS (DEPTH_ONLY) apply HairPlaneBias unconditionally.
    bias += HairPlaneBias(o.world, TransformWorldToViewDir(smoothNormalWS, true), false);
#endif
    o.positionCS.z -= bias * _CameraClipBias / max(abs(o.positionCS.w), 1e-5);
    return o;
}
Varyings PrismVert(Attributes v)
{
    UNITY_SETUP_INSTANCE_ID(v);
    float3 worldPos = TransformObjectToWorld(v.positionOS.xyz);
    float3 normalWS = TransformObjectToWorldNormal(v.normalOS);
    float3 rawTan = v.tangentOS.xyz;
    float tanLenSq = dot(rawTan, rawTan);
    float3 nOS = SafeNormalize(v.normalOS);
#if defined(PRISM_OUTLINE)
    // Exact official hair_050_VS_SM40.asm & characteroutline_205_VS_SM40.asm:
    // ISGN has no NORMAL0; outline extrusion unconditionally uses TANGENT0 (v2.xyz).
    float3 smoothOS = (_PrismOfficialParity > 0.5)
        ? ((tanLenSq > 1e-6) ? rawTan : nOS)
        : ((tanLenSq > 1e-6 && dot(rawTan * rsqrt(tanLenSq), nOS) > 0.25) ? rawTan : nOS);
#else
    float dotGuard = (_PrismTessGlobalEnable > 0.5 && _TessFactor > 1.001) ? 0.25 : ((_PrismOfficialParity > 0.5) ? -0.15 : 0.25);
    float3 smoothOS = (tanLenSq > 1e-6 && dot(rawTan * rsqrt(tanLenSq), nOS) > dotGuard) ? rawTan : nOS;
#endif
    float3 smoothNormalWS = SafeNormalize(TransformObjectToWorldNormal(smoothOS));
    Varyings o = PrismFinalizeVertex(worldPos, normalWS, smoothNormalWS, v.uv, v.uv2);
    UNITY_TRANSFER_INSTANCE_ID(v,o);
    UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
    return o;
}
#if defined(PRISM_TESS)
struct TessControlPoint
{
    float3 worldPos : INTERNALTESSPOS;
    float3 normalWS : TEXCOORD0;
    float3 smoothNormalWS : TEXCOORD1;
    float2 uv : TEXCOORD2;
    float2 uv2 : TEXCOORD3;
    UNITY_VERTEX_INPUT_INSTANCE_ID
};
struct TessFactors
{
    float edge[3] : SV_TessFactor;
    float inside : SV_InsideTessFactor;
};
TessControlPoint PrismTessVert(Attributes v)
{
    UNITY_SETUP_INSTANCE_ID(v);
    TessControlPoint o = (TessControlPoint)0;
    UNITY_TRANSFER_INSTANCE_ID(v, o);
    o.worldPos = TransformObjectToWorld(v.positionOS.xyz);
    o.normalWS = SafeNormalize(TransformObjectToWorldNormal(v.normalOS));
    float3 rawTan = v.tangentOS.xyz;
    float tanLenSq = dot(rawTan, rawTan);
    float3 nOS = SafeNormalize(v.normalOS);
#if defined(PRISM_OUTLINE)
    // Exact official hair_050_VS_SM40.asm & characteroutline_205_VS_SM40.asm:
    // outline extrusion unconditionally uses TANGENT0 (v2.xyz) when tessellation is OFF.
    // When Phong Tessellation is active, match FORWARD's 0.25 hemisphere guard so thin double-sided cloth
    // outlines deform in exact lockstep with the front mesh instead of curving inward.
    bool tessGuard = (_PrismTessGlobalEnable > 0.5 && _TessFactor > 1.001);
    float3 smoothOS = (!tessGuard && _PrismOfficialParity > 0.5)
        ? ((tanLenSq > 1e-6) ? rawTan : nOS)
        : ((tanLenSq > 1e-6 && dot(rawTan * rsqrt(tanLenSq), nOS) > 0.25) ? rawTan : nOS);
#else
    // Keep hemisphere tangent guard (0.25) whenever Phong Tessellation is active so thin slits stay stain-free.
    float dotGuard = (_PrismTessGlobalEnable > 0.5 && _TessFactor > 1.001) ? 0.25 : ((_PrismOfficialParity > 0.5) ? -0.15 : 0.25);
    float3 smoothOS = (tanLenSq > 1e-6 && dot(rawTan * rsqrt(tanLenSq), nOS) > dotGuard) ? rawTan : nOS;
#endif
    o.smoothNormalWS = SafeNormalize(TransformObjectToWorldNormal(smoothOS));
    o.uv = v.uv;
    o.uv2 = v.uv2;
    return o;
}
float PrismCalcEdgeTess(float3 pA, float3 pB, float targetTess)
{
    if (targetTess <= 1.001) return 1.0;
    float minD = _PrismTessMaxDist > 0.01 ? max(_PrismTessMinDist, 0.1) : 2.5;
    float maxD = _PrismTessMaxDist > 0.01 ? max(_PrismTessMaxDist, minD + 0.5) : 7.0;
    float dist = distance(0.5 * (pA + pB), _WorldSpaceCameraPos);
    float fade = 1.0 - saturate((dist - minD) / (maxD - minD));
    return lerp(1.0, targetTess, fade);
}
TessFactors PrismPatchConstant(InputPatch<TessControlPoint, 3> patch)
{
    UNITY_SETUP_INSTANCE_ID(patch[0]);
    TessFactors f;
    float targetTess = (_PrismTessGlobalEnable > 0.5 && _TessFactor > 1.001) ? clamp(_TessFactor, 1.0, 6.0) : 1.0;
    f.edge[0] = PrismCalcEdgeTess(patch[1].worldPos, patch[2].worldPos, targetTess);
    f.edge[1] = PrismCalcEdgeTess(patch[2].worldPos, patch[0].worldPos, targetTess);
    f.edge[2] = PrismCalcEdgeTess(patch[0].worldPos, patch[1].worldPos, targetTess);
    f.inside = (f.edge[0] + f.edge[1] + f.edge[2]) * (1.0 / 3.0);
    return f;
}
[domain("tri")]
[partitioning("fractional_odd")]
[outputtopology("triangle_cw")]
[patchconstantfunc("PrismPatchConstant")]
[outputcontrolpoints(3)]
TessControlPoint PrismHull(InputPatch<TessControlPoint, 3> patch, uint id : SV_OutputControlPointID)
{
    return patch[id];
}
[domain("tri")]
Varyings PrismDomain(TessFactors factors, OutputPatch<TessControlPoint, 3> patch, float3 bary : SV_DomainLocation)
{
    UNITY_SETUP_INSTANCE_ID(patch[0]);
    float3 p0 = patch[0].worldPos;
    float3 p1 = patch[1].worldPos;
    float3 p2 = patch[2].worldPos;
    float3 pLin = bary.x * p0 + bary.y * p1 + bary.z * p2;

    float phongAlpha = (_PrismTessGlobalEnable > 0.5 && _TessFactor > 1.001) ? saturate(_PhongShape) : 0.0;
    float3 worldPos = pLin;
    if (phongAlpha > 1e-4)
    {
        float3 n0 = patch[0].smoothNormalWS;
        float3 n1 = patch[1].smoothNormalWS;
        float3 n2 = patch[2].smoothNormalWS;
        float3 proj0 = pLin - dot(pLin - p0, n0) * n0;
        float3 proj1 = pLin - dot(pLin - p1, n1) * n1;
        float3 proj2 = pLin - dot(pLin - p2, n2) * n2;
        float3 pPhong = bary.x * proj0 + bary.y * proj1 + bary.z * proj2;
        worldPos = lerp(pLin, pPhong, phongAlpha);
    }

    float3 normalWS = SafeNormalize(bary.x * patch[0].normalWS + bary.y * patch[1].normalWS + bary.z * patch[2].normalWS);
    float3 smoothWS = SafeNormalize(bary.x * patch[0].smoothNormalWS + bary.y * patch[1].smoothNormalWS + bary.z * patch[2].smoothNormalWS);
    float2 uv = bary.x * patch[0].uv + bary.y * patch[1].uv + bary.z * patch[2].uv;
    float2 uv2 = bary.x * patch[0].uv2 + bary.y * patch[1].uv2 + bary.z * patch[2].uv2;

    Varyings o = PrismFinalizeVertex(worldPos, normalWS, smoothWS, uv, uv2);
    UNITY_TRANSFER_INSTANCE_ID(patch[0], o);
    UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
    return o;
}
#endif
float ShadowTap(float2 uv, float z)
{
    return SAMPLE_TEXTURE2D_SHADOW(_PrismCharSelfShadowMapRT, sampler_PrismCharSelfShadowMapRT, float3(uv,z));
}
float SelfShadow(float3 p, float3 n)
{
#if defined(_PRISM_RECEIVE_SELF_SHADOW)
    float nl = dot(n, _PrismSelfShadowLightDirection);
    // Exact official ASM L140: unsaturated (1.1 - nl) bias.
    float bias = 1.1 - nl;
    p += bias * (2 * n * _PrismGlobalSelfShadowReceiverNormalBias +
                 _PrismSelfShadowLightDirection * _PrismGlobalSelfShadowReceiverDepthBias);
    float4 h = mul(_PrismSelfShadowWorldToClip, float4(p, 1));
    float3 q = h.xyz / h.w;
    float2 uv = q.xy * 0.5 + 0.5;
    #if UNITY_UV_STARTS_AT_TOP
        uv.y = 1 - uv.y;
    #endif
    #if !UNITY_REVERSED_Z
        q.z = (q.z - UNITY_NEAR_CLIP_VALUE) / (1 - UNITY_NEAR_CLIP_VALUE);
    #endif
    if (any(uv < 0) || any(uv > 1) || q.z < 0 || q.z > 1) return 1;
    float s = 0;
    // Exact official characteroutline_004_PS_SM50.asm cb0[140] = _PrismSelfShadowParam (fallback to RT texelSize).
    float4 size = (_PrismSelfShadowParam.z > 1.0) ? _PrismSelfShadowParam : _PrismCharSelfShadowMapRT_TexelSize;
    if (_PrismSelfShadowSoftShadowParam.x < 1) s = ShadowTap(uv, q.z);
    else
    {
        if (_PrismSelfShadowSoftShadowParam.x < 2)
        {
            [unroll] for (int i=0; i<4; ++i)
                s += 0.25 * ShadowTap(uv + (float2(i & 1,i >> 1) - 0.5) * size.xy, q.z);
        }
        else if (_PrismSelfShadowSoftShadowParam.x < 3)
        {
            real weights[9]; real2 coords[9];
            SampleShadow_ComputeSamples_Tent_5x5(size, uv, weights, coords);
            [unroll] for (int i=0; i<9; ++i) s += weights[i] * ShadowTap(coords[i], q.z);
        }
        else
        {
            real weights[16]; real2 coords[16];
            SampleShadow_ComputeSamples_Tent_7x7(size, uv, weights, coords);
            [unroll] for (int i=0; i<16; ++i) s += weights[i] * ShadowTap(coords[i], q.z);
        }
        s = saturate(s * 1.375);
        float edge = max(_PrismSelfShadowSoftShadowParam.z, 1e-5);
        if (_PrismSelfShadowSoftShadowParam.y != 0) s = smoothstep(0.5 - edge, 0.5 + edge, s);
    }
    s = lerp(s, 1, saturate(abs(TransformWorldToView(p).z) - (_PrismSelfShadowRange - 1)));
    return s * lerp(1, smoothstep(0.1, 0.2, nl), _PrismSelfShadowUseNdotLFix);
#else
    #if defined(PRISM_HAIR)
        // Even when the dedicated self-shadow RT is disabled, retain official hair NdotL terminator
        // attenuation so Hair and AngelRing always preserve directional left-right light/dark shading.
        if (_PrismHairFallbackNdotL > 0.5 && _PrismSelfShadowUseNdotLFix > 0.5 && dot(_PrismSelfShadowLightDirection, _PrismSelfShadowLightDirection) > 0.01)
            return smoothstep(0.1, 0.2, dot(n, SafeNormalize(_PrismSelfShadowLightDirection)));
    #endif
    return 1;
#endif
}
float3 Toon(float3 albedo, float mask, float nl, float shadow)
{
    float shade = mask * (_ShadeOn == 0 ? 0.5 : nl * 0.5 + 0.5);
    float lo = _DiffuseBorder - 0.5 * _DiffuseBlur;
    float ramp = saturate((shade * shadow - lo) / max(_DiffuseBlur, 0.01));
    return albedo * (lerp(_DarkColor.rgb, _BrightColor.rgb, ramp) * _ShadeEffect + (1 - 0.5 * _ShadeEffect));
}
float PrismPow5(float x) { float x2 = x * x; return x2 * x2 * x; }
float3 Gloss(float3 albedo, float3 n, float3 v, float3 l, float3 map, float shadow)
{
    float metal = max(6.103516e-5, saturate(map.b * _Metallic));
    float rough = max(6.103516e-5, saturate(map.g * _Roughness));
    // Official characteroutline_PS:380 & hair_PS:385 use _PrismSelfShadowLightDirection for GGX.
    float3 lSpec = (_PrismGlobalsReady > 0.5 && dot(_PrismSelfShadowLightDirection, _PrismSelfShadowLightDirection) > 0.01)
        ? SafeNormalize(_PrismSelfShadowLightDirection) : l;
    float3 h = SafeNormalize(v + lSpec);
    float nh = saturate(dot(n, h)), lh = saturate(dot(lSpec, h));
    float a = rough * rough, a2 = a * a, denom = nh * nh * (a2 - 1) + 1;
    float D = a2 / max(PI * denom * denom, 5.960464e-8);
    float k = 0.5 * a;
    float vis = rcp(max(lh * lh * (1 - k * k) + k * k, 5.960464e-8));
    float3 f0 = lerp(0.04, albedo, metal);
    float3 F = lerp(f0, 1, PrismPow5(1 - lh));
    float3 direct = sqrt(max(vis * D * F, 0)) * _SpecularColor.rgb * shadow * saturate(dot(n, lSpec));
    // URP SampleSH already performs LinearToSRGB in a Gamma project.
    float3 irradiance = SampleSH(n);
    #ifndef UNITY_COLORSPACE_GAMMA
        irradiance = LinearToSRGB(irradiance);
    #endif
    float mip = rough * (1.7 - 0.7 * rough) * 6;
    float4 probe = SAMPLE_TEXTURECUBE_LOD(unity_SpecCube0, samplerunity_SpecCube0, reflect(-v, n), mip);
    float3 env = DecodeHDREnvironment(probe, unity_SpecCube0_HDR);
    float3 specEnv = env * lerp(f0, 1, PrismPow5(1 - saturate(abs(dot(n, v)))));
    if (_PrismOfficialParity > 0.5)
    {
        // Exact official characteroutline_PS:411-456 & hair_PS:416-461,
        // with optional matte-cloth indirect suppression when bright exterior sky probes are active
        // so white/pastel outfits (e.g. Ready to Voyage) preserve crisp Toon & SelfShadow folds.
        float suppress = saturate(_PrismMatteIndirectSuppress);
        float metalMask = smoothstep(0.05, 0.45, metal);
        float indirectScale = lerp(1.0 - suppress, 1.0, metalMask);
        float envScale = lerp(lerp(1.0, 0.35, suppress), 1.0, metalMask);
        float3 diffuseIndirect = irradiance * albedo * (1.0 - metal) * indirectScale;
        return map.r * (direct + diffuseIndirect + specEnv * envScale);
    }
    float3 metalAmbient = irradiance * albedo * (1 - metal) * metal;
    return map.r * (direct * 0.55 + metalAmbient + specEnv * lerp(0.08, 0.85, metal));
}
float3 AngelRing(Varyings i, float3 v, float3 n, float3 baseAlbedo, float shadow)
{
    PrismHead head = _AngelRingBuffer[PrismSlot()];
    float3 d = i.world - head.radiusCenter.yzw;
    float dLen = max(length(d), 1e-5);
    // Exact hair_PS DXBC lines 470-474: clamp dot(V, normalize(d)) >= 6.103516e-5 before projection.
    float proj = max(dot(v, d / dLen), 6.103516e-5) * dLen;
    float3 perp = d - proj * v;
    float radius = head.radiusCenter.x;
    float3 dir = SafeNormalize(perp + sqrt(max(radius * radius - dot(perp, perp), 0)) * v);
    float3 local = head.row0.xyz * dir.x + head.row1.xyz * dir.y + head.row2.xyz * dir.z;
    local.xz *= SAMPLE_TEXTURE2D_BIAS(_NoiseTex, sampler_NoiseTex, i.uv2, _GlobalMipBias.x).r * _AngelRingNoiseScale + _AngelRingNoiseOffset;
    float maskA = SAMPLE_TEXTURE2D_BIAS(_MaskTex, sampler_MaskTex, i.uv2, _GlobalMipBias.x).a;
    if (_PrismEnableAngelRingBoost < 0.5)
    {
        // Exact official hair_PS:498-502: sample_b(_AngelRingTex, local, _GlobalMipBias.x) * _AngelRingColor * maskA * shadow.
        float3 ringSample = SAMPLE_TEXTURECUBE_BIAS(_AngelRingTex, sampler_AngelRingTex, local, _GlobalMipBias.x).rgb;
        return ringSample * _AngelRingColor.rgb * maskA * shadow;
    }
    float3 ringSample = SAMPLE_TEXTURECUBE_LOD(_AngelRingTex, sampler_AngelRingTex, local, 0.75).rgb;
    float baseLuma = dot(baseAlbedo, float3(0.299, 0.587, 0.114));
    float darkBoost = lerp(1.90, 0.82, smoothstep(0.06, 0.72, baseLuma));
    float maxCh = max(baseAlbedo.r, max(baseAlbedo.g, baseAlbedo.b));
    float3 chromaNorm = (baseAlbedo + 0.14) / max(maxCh + 0.14, 0.01);
    float3 hairTint = lerp(float3(1.0, 1.0, 1.0), chromaNorm, 0.28);
    float crownSheen = smoothstep(0.42, 0.96, n.y) * lerp(0.11, 0.055, smoothstep(0.08, 0.72, baseLuma));
    return ringSample * _AngelRingColor.rgb * hairTint * darkBoost * maskA * shadow + baseAlbedo * crownSheen * shadow;
}
float3 EvalPrismRimBase(Varyings i, float3 n, float3 v)
{
    float3 rimCol = (_PrismGlobalsReady > 0.5) ? _PrismGlobalRimColor.rgb : _RimColor.rgb;
    if (max(rimCol.r, max(rimCol.g, rimCol.b)) <= 1e-5) return 0;
    if (_PrismOfficialParity < 0.5 && (_ShadeOn < 0.5 || _PrismRimEnabled <= 0.001)) return 0;

    // Exact official _RimEffectTex R/G distance blend (outputs 0 whenever mask.r == 0 even if mask.g > 0).
    float2 mask = SAMPLE_TEXTURE2D_BIAS(_RimEffectTex, sampler_RimEffectTex, i.uv, _GlobalMipBias.x).rg;
    float rimT = smoothstep(0.72, 0.85, _ScaleZBuffer[PrismSlot()]);
    float rimScale = 1.0 + (mask.r - mask.g) / max(mask.r, 0.0004882812) * (rimT - 1.0);
    float rimMask = mask.r * rimScale;
    if (rimMask <= 1e-5) return 0;

    float rim = 0;
#if defined(ENABLE_DEPTH_OFFSET_RIM_LIGHT)
    float2 selfUV = GetNormalizedScreenSpaceUV(i.positionCS.xy);
    float viewDist = -TransformWorldToView(i.world).z;
    if (_PrismOfficialParity > 0.5)
    {
        float3 viewN = TransformWorldToViewDir(n);
        float2 uv = selfUV + viewN.xy * _RimWidth * 0.001;
        float raw = SampleSceneDepth(saturate(uv));
        float depth = IsPerspectiveProjection() ? LinearEyeDepth(raw, _ZBufferParams) : LinearDepthToEyeDepth(raw);
        float diff = (depth - viewDist) / max(_RimSpread * 0.01, 0.0004882812);
        rim = saturate((diff - (_RimFeather - 0.5 * _RimBlur)) / max(_RimBlur, 0.01));
        rim = lerp(rim, rim * max(dot(n, _RimLightDirection), 0.0), _RimDiffuseRate);
        return rimCol * rim * rimMask;
    }
    else
    {
        float selfRaw = SampleSceneDepth(selfUV);
        float selfDepth = IsPerspectiveProjection() ? LinearEyeDepth(selfRaw, _ZBufferParams) : LinearDepthToEyeDepth(selfRaw);
        if (abs(selfDepth - viewDist) < 0.25)
        {
            float3 viewN = TransformWorldToViewDir(n);
            float2 uv = selfUV + viewN.xy * _RimWidth * 0.001;
            float raw = SampleSceneDepth(saturate(uv));
            float depth = IsPerspectiveProjection() ? LinearEyeDepth(raw, _ZBufferParams) : LinearDepthToEyeDepth(raw);
            float depthJump = depth - viewDist;
            float diff = depthJump / max(_RimSpread * 0.01, 0.0004882812);
            rim = saturate((diff - (_RimFeather - 0.5 * _RimBlur)) / max(_RimBlur, 0.01));
            if (_PrismRimMinJump > 0.001)
                rim *= smoothstep(_PrismRimMinJump, _PrismRimMinJump + 0.40, depthJump);
        }
        else if (_PrismRimAllowFallback > 0.5)
        {
            float nv = saturate(dot(n, v));
            rim = pow(1.0 - nv, 4.5) * 1.15;
        }
        float skinScale = lerp(1.0, _PrismRimSkinScale, saturate(_PrismIsSkin));
        rim = lerp(rim, rim * max(dot(n, _RimLightDirection), 0.0), _RimDiffuseRate);
        return rimCol * rim * 0.26 * skinScale * rimMask * _PrismRimEnabled;
    }
#elif defined(ENABLE_TOON_RIM_LIGHT)
    // Exact official characteroutline_002_PS_SM50.asm:3547-3651 (no _RimLightDirection modulation).
    float fresnel = pow(max(1.0 - abs(dot(n, v)), 1e-5), max(_RimPower, 1e-4)) * _RimIntensity;
    float lo = _RimBorder - 0.5 * _RimBlur;
    rim = saturate((fresnel - lo) / max(_RimBlur, 0.01));
    return rimCol * rim * rimMask;
#else
    // Exact official default (no Rim keyword) Fresnel Rim: uses _RimFeather + _RimLightDirection.
    float fresnel = pow(max(1.0 - abs(dot(n, v)), 1e-5), max(_RimPower, 1e-4)) * _RimIntensity;
    float lo = _RimFeather - 0.5 * _RimBlur;
    rim = saturate((fresnel - lo) / max(_RimBlur, 0.01));
    rim = lerp(rim, rim * max(dot(n, _RimLightDirection), 0.0), _RimDiffuseRate);
    return rimCol * rim * rimMask;
#endif
}
float4 PrismFrag(Varyings i) : SV_Target
{
    UNITY_SETUP_INSTANCE_ID(i);
    UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
    Dither(i.positionCS.xy);
    for (int box=0; box<_WarpCubeCount; ++box)
    {
        float3 p = abs(mul(_WarpBoxInverseMatrices[box], float4(i.world, 1)).xyz);
        if (max(p.x, max(p.y, p.z)) < 0.5) discard;
    }
#if defined(PRISM_HOLE)
    float4 holeSample = SAMPLE_TEXTURE2D_BIAS(_MaskTex, sampler_MaskTex, i.uv, _GlobalMipBias.x);
    if (_PrismOfficialParity > 0.5)
        clip(holeSample.a - 0.1);
    else
        clip(holeSample.r - _Cutoff);
    return 0;
#elif defined(PRISM_FAKE)
    return _Color; // FakeShadow PS 00382 writes the multiply color directly.
#elif defined(PRISM_OUTLINE)
    clip(_OutlineWidth > 0 ? 1 : -1);
    // Official m_eyebrow uses Anim2D3D/Character Unlit (no outline pass).
    if (_PrismOfficialParity > 0.5 && _PrismBrow > 0.5) discard;
    // Clip alpha-cutout openings (e.g., lattice puff sleeves / lace) so opaque backface outlines never plug cutout holes.
    if (_UseAlphaClip != 0)
    {
        float olAlpha = SAMPLE_TEXTURE2D_BIAS(_MainTex, sampler_MainTex, TRANSFORM_TEX(i.uv, _MainTex), _GlobalMipBias.x).a;
        AlphaCut(olAlpha);
    }
    // Exact official CharacterOutline_OUTLINE_PS & Hair_OUTLINE_PS: no Monochrome, no _LightInfluence.
    float3 olAdd = (_PrismGlobalsReady > 0.5) ? (_OutlineColorAdd.rgb + _OutlineColorAddBuffer[PrismSlot()].rgb) : _OutlineColorAdd.rgb;
    float3 ol = (_OutlineColor.rgb + olAdd) * PersonalLight();
    if (_PrismOfficialParity < 0.5)
    {
        float skinFaceMask = saturate(_PrismIsSkin + _PrismIsFace);
        ol = lerp(ol, ol * float3(1.06, 0.98, 0.92), skinFaceMask);
    }
    return float4(ol, 1);
#elif defined(PRISM_EYE)
    float2 u = (i.uv + _IrisUV.xy) * _IrisTex_ST.xy + _IrisTex_ST.zw;
    if (_UseSpriteAnimation != 0)
    {
        float2 grid = max(floor(float2(_Columns, _Rows)), 1);
        float frame = floor(_Time.y * _Speed);
        frame -= floor(frame / (grid.x * grid.y)) * grid.x * grid.y;
        u = (frac(u) + float2(fmod(frame, grid.x), grid.y - 1 - floor(frame / grid.x))) / grid;
    }
    float shake = sin(frac(sin(dot(_Time.ww, float2(12.9898, 78.233))) * 43758.55));
    float4 iris = SAMPLE_TEXTURE2D_BIAS(_IrisTex, sampler_IrisTex, u, _GlobalMipBias.x);
    float4 hl = SAMPLE_TEXTURE2D_BIAS(_HighLightTex, sampler_HighLightTex, i.uv + _IrisUV.zw + shake * _HighlightShakingBuffer[PrismSlot()], _GlobalMipBias.x);
    float3 p = PersonalLight();
    float4 eyeParam = _EyeParameterBuffer[PrismSlot()];
    float raiseBase = (_PrismGlobalsReady > 0.5 && eyeParam.w > 0.5) ? eyeParam.x : _RaiseBaseLightInfluence;
    float hlRaise   = (_PrismGlobalsReady > 0.5 && eyeParam.w > 0.5) ? eyeParam.y : _HighlightLightInfluence;
    float hlTarget  = (_PrismGlobalsReady > 0.5 && eyeParam.w > 0.5) ? eyeParam.z : 1.0;
    float3 c = lerp(SAMPLE_TEXTURE2D_BIAS(_BaseTex, sampler_BaseTex, i.uv, _GlobalMipBias.x).rgb * _Color.rgb, iris.rgb, iris.a);
    if (_PrismEnableEyelidShadow > 0.5)
    {
        float eyelidShadow = smoothstep(0.56, 0.94, i.uv.y);
        c *= lerp(float3(1.0, 1.0, 1.0), float3(0.75, 0.74, 0.84), eyelidShadow * 0.85);
    }
    c = lerp(c * lerp(p, 1.0, raiseBase), hl.rgb * lerp(p, hlTarget, hlRaise), hl.a);
    return float4(Finish(c, u, p), 1);
#else
    float2 uv = (_PrismOfficialParity > 0.5)
        ? TRANSFORM_TEX(i.uv, _MainTex)
        : (TRANSFORM_TEX(i.uv, _MainTex) + _Time.y * float2(_SpeedM, _SpeedMY));
    float4 rawTex = SAMPLE_TEXTURE2D_BIAS(_MainTex, sampler_MainTex, uv, _GlobalMipBias.x);
    float4 albedo = rawTex * _Color;
    #if defined(PRISM_DEPTH)
        if (_PrismBrow > 0.5) clip(albedo.a - 0.15);
        AlphaCut(_PrismOfficialParity > 0.5 ? rawTex.a : albedo.a);
        return 0;
    #elif defined(PRISM_SHADOW) || defined(PRISM_SELF_CASTER)
        if (_PrismBrow > 0.5) discard;
        AlphaCut(albedo.a);
        return 0;
    #elif defined(PRISM_PLANE)
        AlphaCut(albedo.a);
        return float4(Monochrome(albedo.rgb), albedo.a);
    #elif defined(PRISM_BROW)
        // Official SCSP has NO GreaterDepth pass; strictly disable in official parity mode.
        if (_PrismOfficialParity > 0.5) discard;
        AlphaCut(albedo.a);
        clip(_PrismBrow - 0.5);
        PrismHead head = _AngelRingBuffer[PrismSlot()];
        float3 browViewDir = GetWorldSpaceNormalizeViewDir(i.world);
        float facing = dot(head.reserved.xyz, browViewDir);
        float browFade = smoothstep(0.20, 0.55, facing) * (1.0 - smoothstep(0.56, 0.78, browViewDir.y));
        clip(browFade - 0.001);
        clip(albedo.a > 0 ? 1 : -1);
        float3 browCol = albedo.rgb * lerp(1, PersonalLight(), _LightInfluence);
        return float4(Monochrome(browCol), albedo.a * _BrowOpacity * browFade);
    #else
        if (_PrismOfficialParity > 0.5 && _PrismBrow > 0.5)
        {
            // Official m_eyebrow uses Anim2D3D/Character Unlit (rq=2000, _ZBias=0.02, ZWrite On, SrcAlpha OneMinusSrcAlpha).
            // With official _CameraClipBias = -(near*far)/(far-near), _ZBias=0.02 shifts eyebrow 2cm in front of bangs.
            // Clip transparent border pixels so ZWrite On never punches depth holes into bangs.
            clip(albedo.a - 0.15);
            float3 browPl = PersonalLight();
            float3 browCol = lerp(albedo.rgb, albedo.rgb * browPl, saturate(_LightInfluence));
            return float4(Monochrome(browCol), albedo.a);
        }
        AlphaCut(albedo.a);
        float3 n = SafeNormalize(i.normal), l = SafeNormalize(_MainLightPosition.xyz);
        float3 v = GetWorldSpaceNormalizeViewDir(i.world);
        if (_PrismIsFace > 0.5 && _PrismEnableNoseSoften > 0.5)
        {
            float minRGB = min(albedo.r, min(albedo.g, albedo.b));
            float maxRGB = max(albedo.r, max(albedo.g, albedo.b));
            float pureWhiteNoseMask = smoothstep(0.905, 0.960, minRGB) * (1.0 - smoothstep(0.025, 0.088, maxRGB - minRGB));
            float overheadSteep = smoothstep(0.18, 0.42, v.y);
            albedo.rgb = lerp(albedo.rgb, float3(1.0, 0.932, 0.885), pureWhiteNoseMask * overheadSteep * 0.96);
        }
        #if defined(PRISM_HAIR)
            // Official hair_PS:365 NEVER masks SelfShadow by _ShadeOn (real hair mats have _ShadeOn = 0)!
            float shadow = SelfShadow(i.world, n);
        #else
            // Official characteroutline_PS:359-360 DOES lerp SelfShadow by _ShadeOn (keeps _ShadeOn=0 faces clean).
            float shadow = lerp(1.0, SelfShadow(i.world, n), _ShadeOn);
        #endif
        float shadeMask = SAMPLE_TEXTURE2D_BIAS(_ShadeTex, sampler_ShadeTex, i.uv, _GlobalMipBias.x).r;
        float3 diffuseAlbedo = albedo.rgb;
        float3 gloss = 0;
        #if defined(_SPECULAR_ON)
            float3 map = SAMPLE_TEXTURE2D_BIAS(_SpecularMap, sampler_SpecularMap, i.uv, _GlobalMipBias.x).rgb;
            diffuseAlbedo *= 1.0 - max(6.103516e-5, saturate(map.b * _Metallic));
            gloss = Gloss(albedo.rgb, n, v, l, map, shadow);
            if (_PrismIsFace > 0.5 && _PrismEnableNoseSoften > 0.5)
                gloss *= lerp(1.0, 0.20, smoothstep(0.20, 0.54, v.y));
        #endif
        float3 c = Toon(diffuseAlbedo, shadeMask, dot(n, l), shadow) + gloss;
        if (_PrismOfficialParity < 0.5 && _Intensity > 0.001)
        {
            float2 lightUV = TRANSFORM_TEX(i.uv, _LightTex) + _Time.y * float2(_SpeedL, _SpeedLY);
            float3 stageSheen = SAMPLE_TEXTURE2D(_LightTex, sampler_LightTex, lightUV).rgb;
            float fresnel = pow(1.0 - saturate(dot(n, v)), 1.6);
            c += stageSheen * saturate(_Intensity * 0.16) * (0.35 + 0.65 * fresnel);
        }
        if (_StockingSheer > 0.5 && _PrismEnableStockingSheer > 0.5)
        {
            float baseLuma = dot(albedo.rgb, float3(0.299, 0.587, 0.114));
            float stockingMask = smoothstep(0.64, 0.44, baseLuma);
            float nv = saturate(dot(n, v));
            float sheenGain = lerp(0.68, 0.44, smoothstep(0.10, 0.48, baseLuma));
            float centerSheer = pow(nv, 1.45) * sheenGain * stockingMask;
            float edgeDarken = lerp(1.0, 0.72, pow(1.0 - nv, 2.0) * stockingMask);
            float3 skinBleed = float3(0.23, 0.15, 0.128) * (0.38 + baseLuma) * (0.65 + 0.35 * shadow);
            c = c * edgeDarken + skinBleed * centerSheer;
        }
        #if defined(PRISM_HAIR)
            c += AngelRing(i, v, n, albedo.rgb, shadow);
        #endif
        float3 savedRimShadow = EvalPrismRimBase(i, n, v) * shadow;
        c += savedRimShadow;

        float3 p = PersonalLight();
        c = lerp(c, c * p, saturate(_LightInfluence));
        c = ApplyEmission(c, i.uv, p);

        // Exact official characteroutline_PS:513-549: AdditionalLights runs AFTER PersonalLight & Emission,
        // modulates saved pre-PersonalLight rim*shadow, and clamps final RGB to [0, 8].
        // Official hair_PS has NO AdditionalLights loop and NO [0, 8] clamp.
        #if !defined(PRISM_HAIR)
            #if defined(_ADDITIONAL_LIGHTS)
                uint count = GetAdditionalLightsCount();
                for (uint j = 0; j < count; ++j)
                {
                    Light light = GetAdditionalLight(j, i.world);
                    c += savedRimShadow * light.color * light.distanceAttenuation * saturate(dot(n, light.direction));
                }
            #endif
            c = clamp(c, 0.0, 8.0);
        #endif
        return float4(Monochrome(c), albedo.a);
    #endif
#endif
}
#endif
