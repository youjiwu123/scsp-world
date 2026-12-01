; ========================================================================
; ANNOTATED BY UNITY SHADER METADATA (0-error exact SHA-256 match!)
; Shader : Anim2D3D/Hair
; Pass   : [0] FORWARD  Tags={'LIGHTMODE': 'UniversalForward', 'QUEUE': 'Geometry', 'RenderType': 'Opaque'}
; Stage  : PS  BlobIndex=193  ParamBlobIndex=103
; Keywords (first match): ['ENABLE_EMISSIVE_COLOR', 'ENABLE_DEPTH_OFFSET_RIM_LIGHT', '_MAIN_LIGHT_SHADOWS', '_MAIN_LIGHT_SHADOWS_CASCADE', '_ADDITIONAL_LIGHTS', '_SPECULAR_ON', '_PRISM_RECEIVE_SELF_SHADOW', '_ALPHATEST_ON']
; CB Bindings : {0: '$Globals', 2: 'UnityPerMaterial', 1: 'UnityPerDraw'}
; Tex Bindings: {0: {'name': 'unity_SpecCube0', 'sampler': 1, 'dim': 8}, 1: {'name': '_CameraDepthTexture', 'sampler': 4294967295, 'dim': 4}, 2: {'name': '_PrismCharSelfShadowMapRT', 'sampler': 2, 'dim': 4}, 7: {'name': '_MainTex', 'sampler': 3, 'dim': 4}, 8: {'name': '_ShadeTex', 'sampler': 4, 'dim': 4}, 9: {'name': '_MaskTex', 'sampler': 5, 'dim': 4}, 10: {'name': '_NoiseTex', 'sampler': 6, 'dim': 4}, 11: {'name': '_AngelRingTex', 'sampler': 7, 'dim': 8}, 12: {'name': '_EmissionMap', 'sampler': 8, 'dim': 4}, 13: {'name': '_SpecularMap', 'sampler': 9, 'dim': 4}, 14: {'name': '_RimEffectTex', 'sampler': 10, 'dim': 4}}
; Buf Bindings: {3: '_AngelRingBuffer', 4: '_PersonalLightBuffer', 5: '_DitherStrengthBuffer', 6: '_WarpBoxInverseMatrices', 0: '(type=4)'}
; ========================================================================
; PRISM DXBC register-level disassembly
; archive: hair
; aliases: 0168_17252.dxbc, 0172_17252.dxbc, 0184_17252.dxbc, 0188_17252.dxbc, 0200_17252.dxbc, 0204_17252.dxbc, 0216_17252.dxbc, 0220_17252.dxbc
; SHA256: 53f910e74df8ef9bc9aef2cd3ae3d95de08c3a291bae9092d707bab32636abac
; stage: PS  Shader Model: 4.0
; container bytes: 17252  shader code bytes: 16968
; chunks: ISGN, OSGN, SHEX, SFI0
; input: SV_POSITION0 reg0 .xyzw sys=1; TEXCOORD0 reg1 .xy sys=0; TEXCOORD1 reg1 .zw sys=0; TEXCOORD2 reg2 .xyz sys=0; TEXCOORD3 reg3 .xyz sys=0
; output: SV_Target0 reg0 .xyzw sys=0
; instruction count: 540
; Note: DXBC register-level reconstruction; not original HLSL source.

00002: dcl_global_flags refactoringAllowed|enableRawStructuredBuffers
00003: dcl_constant_buffer cb0[318].xyzw                             ; cb0[318].xyzw=$Globals[318]
00007: dcl_constant_buffer cb1[32].xyzw                              ; cb1[32].xyzw=UnityPerDraw[32]
00011: dcl_constant_buffer cb2[12].xyzw                              ; cb2[12].xyzw=UnityPerMaterial[12]
00015: dcl_sampler s0
00018: dcl_sampler s1                                                ; s1=SAMPLER:unity_SpecCube0
00021: dcl_sampler s2                                                ; s2=SAMPLER:_PrismCharSelfShadowMapRT
00024: dcl_sampler s3                                                ; s3=SAMPLER:_MainTex
00027: dcl_sampler s4                                                ; s4=SAMPLER:_ShadeTex
00030: dcl_sampler s5                                                ; s5=SAMPLER:_MaskTex
00033: dcl_sampler s6                                                ; s6=SAMPLER:_NoiseTex
00036: dcl_sampler s7                                                ; s7=SAMPLER:_AngelRingTex
00039: dcl_sampler s8                                                ; s8=SAMPLER:_EmissionMap
00042: dcl_sampler s9                                                ; s9=SAMPLER:_SpecularMap
00045: dcl_sampler s10                                               ; s10=SAMPLER:_RimEffectTex
00048: dcl_resource t0, returnType=0x00005555                        ; t0=BUF:(type=4)
00052: dcl_resource t1, returnType=0x00005555                        ; t1=TEX:_CameraDepthTexture
00056: dcl_resource t2, returnType=0x00005555                        ; t2=TEX:_PrismCharSelfShadowMapRT
00060: dcl_resource_structured t3, stride=80                         ; t3=BUF:_AngelRingBuffer
00064: dcl_resource_structured t4, stride=16                         ; t4=BUF:_PersonalLightBuffer
00068: dcl_resource_structured t5, stride=4                          ; t5=BUF:_DitherStrengthBuffer
00072: dcl_resource_structured t6, stride=64                         ; t6=BUF:_WarpBoxInverseMatrices
00076: dcl_resource t7, returnType=0x00005555                        ; t7=TEX:_MainTex
00080: dcl_resource t8, returnType=0x00005555                        ; t8=TEX:_ShadeTex
00084: dcl_resource t9, returnType=0x00005555                        ; t9=TEX:_MaskTex
00088: dcl_resource t10, returnType=0x00005555                       ; t10=TEX:_NoiseTex
00092: dcl_resource t11, returnType=0x00005555                       ; t11=TEX:_AngelRingTex
00096: dcl_resource t12, returnType=0x00005555                       ; t12=TEX:_EmissionMap
00100: dcl_resource t13, returnType=0x00005555                       ; t13=TEX:_SpecularMap
00104: dcl_resource t14, returnType=0x00005555                       ; t14=TEX:_RimEffectTex
00108: dcl_input_ps_siv v0.xyzw, sysval=1(POSITION)
00112: dcl_input_ps v1.xy
00115: dcl_input_ps v1.zw
00118: dcl_input_ps v2.xyz
00121: dcl_input_ps v3.xyz
00124: dcl_output o0.xyzw
00127: dcl_temps 21
00129: dcl_indexable_temp x0[16], components=4
00133: ld_structured r0.x, cb2[11].x, imm32(0x00000000; f32=0), t5.xxxx ; cb2[11].x=_CharacterIndex, t5=BUF:_DitherStrengthBuffer
00143: mov x0[0].x, imm32(0x3d70f0f1; f32=0.05882353)
00149: mov x0[1].x, imm32(0x3f078788; f32=0.5294118)
00155: mov x0[2].x, imm32(0x3e34b4b5; f32=0.1764706)
00161: mov x0[3].x, imm32(0x3f25a5a6; f32=0.6470588)
00167: mov x0[4].x, imm32(0x3f43c3c4; f32=0.7647059)
00173: mov x0[5].x, imm32(0x3e969697; f32=0.2941177)
00179: mov x0[6].x, imm32(0x3f61e1e2; f32=0.8823529)
00185: mov x0[7].x, imm32(0x3ed2d2d3; f32=0.4117647)
00191: mov x0[8].x, imm32(0x3e70f0f1; f32=0.2352941)
00197: mov x0[9].x, imm32(0x3f34b4b5; f32=0.7058824)
00203: mov x0[10].x, imm32(0x3df0f0f1; f32=0.1176471)
00209: mov x0[11].x, imm32(0x3f169697; f32=0.5882353)
00215: mov x0[12].x, imm32(0x3f70f0f1; f32=0.9411765)
00221: mov x0[13].x, imm32(0x3ef0f0f1; f32=0.4705882)
00227: mov x0[14].x, imm32(0x3f52d2d3; f32=0.8235294)
00233: mov x0[15].x, imm32(0x3eb4b4b5; f32=0.3529412)
00239: ftou r0.yz, v0.xxyx
00244: ishl r0.y, r0.y, imm32(0x00000002; f32=2.802597e-45)
00251: and r0.yz, r0.yyzy, imm32x4(0x00000000,0x0000000c,0x00000003,0x00000000; f32=0,1.681558e-44,4.203895e-45,0)
00261: iadd r0.y, r0.z, r0.y
00268: mov r0.y, x0[(r0.y)].x
00275: add r0.x, r0[operand_ext=0x00000041].x, r0.y
00283: lt r0.x, r0.x, imm32(0x00000000; f32=0)
00290: discard r0.x
00293: mov r0.xyz, v2.xyzx
00298: mov r0.w, imm32(0x3f800000; f32=1)
00303: mov r1.x, imm32(0x00000000; f32=0)
00308: loop 
00309: ige r1.y, r1.x, cb0[313].x                                    ; cb0[313].x=_WarpCubeCount
00317: breakc r1.y
00320: ld_structured r2.xyz, r1.x, imm32(0x00000000; f32=0), t6.xyzx ; t6=BUF:_WarpBoxInverseMatrices
00329: ld_structured r3.xyz, r1.x, imm32(0x00000010; f32=2.242078e-44), t6.xyzx ; t6=BUF:_WarpBoxInverseMatrices
00338: ld_structured r4.xyz, r1.x, imm32(0x00000020; f32=4.484155e-44), t6.xyzx ; t6=BUF:_WarpBoxInverseMatrices
00347: ld_structured r5.xyw, r1.x, imm32(0x00000030; f32=6.726233e-44), t6.xyxz ; t6=BUF:_WarpBoxInverseMatrices
00356: mov r6.x, r2.x
00361: mov r6.y, r3.x
00366: mov r6.z, r4.x
00371: mov r6.w, r5.x
00376: dp4 r6.x, r6.xyzw, r0.xyzw
00383: mov r7.x, r2.y
00388: mov r7.y, r3.y
00393: mov r7.z, r4.y
00398: mov r7.w, r5.y
00403: dp4 r6.y, r7.xyzw, r0.xyzw
00410: mov r5.x, r2.z
00415: mov r5.y, r3.z
00420: mov r5.z, r4.z
00425: dp4 r6.z, r5.xyzw, r0.xyzw
00432: add r1.yzw, r6[operand_ext=0x00000081].xxyz, imm32x4(0x00000000,0xbf000000,0xbf000000,0xbf000000; f32=0,-0.5,-0.5,-0.5)
00443: max r1.y, r1.z, r1.y
00450: max r1.y, r1.w, r1.y
00457: lt r1.y, r1.y, imm32(0x00000000; f32=0)
00464: if r1.y
00467: discard imm32(0xffffffff; f32=nan)
00470: break 
00471: endif 
00472: iadd r1.x, r1.x, imm32(0x00000001; f32=1.401298e-45)
00479: endloop 
00480: sample_b r0.xyzw, v1.xyxx, t7.xyzw, s3, cb0[4].x              ; cb0[4].x=_GlobalMipBias, t7=TEX:_MainTex, s3=SAMPLER:_MainTex
00492: mul r1.xyzw, r0.wxyz, cb2[0].wxyz                             ; cb2[0].wxyz=_Color
00500: sample_b r2.xyzw, v1.xyxx, t8.xyzw, s4, cb0[4].x              ; cb0[4].x=_GlobalMipBias, t8=TEX:_ShadeTex, s4=SAMPLER:_ShadeTex
00512: mul r2.x, r2.x, imm32(0x3f000000; f32=0.5)
00519: sample_b r3.xyzw, v1.xyxx, t13.xyzw, s9, cb0[4].x             ; cb0[4].x=_GlobalMipBias, t13=TEX:_SpecularMap, s9=SAMPLER:_SpecularMap
00531: mul r2.yz, r3.zzyz, cb2[9].yyxy                               ; cb2[9].yyxy=_Metallic|_Roughness
00539: max r2.yz, r2.yyzy, imm32x4(0x00000000,0x38800000,0x38800000,0x00000000; f32=0,6.103516e-05,6.103516e-05,0)
00549: mad r0.xyzw, r0.wxyz, cb2[0].wxyz, imm32x4(0xbf000000,0xbd23d70a,0xbd23d70a,0xbd23d70a; f32=-0.5,-0.04,-0.04,-0.04) ; cb2[0].wxyz=_Color
00562: lt r0.x, r0.x, imm32(0x00000000; f32=0)
00569: discard r0.x
00572: eq r0.x, cb0[25].w, imm32(0x00000000; f32=0)                  ; cb0[25].w=unity_OrthoParams
00580: add r3.yzw, v2[operand_ext=0x00000041].xxyz, cb0[21].xxyz     ; cb0[21].xxyz=_WorldSpaceCameraPos
00589: dp3 r2.w, r3.yzwy, r3.yzwy
00596: rsq r2.w, r2.w
00601: mul r3.yzw, r2.wwww, r3.yyzw
00608: movc r4.x, r0.x, r3.y, cb0[66].z                              ; cb0[66].z=unity_MatrixV[0]
00618: movc r4.y, r0.x, r3.z, cb0[67].z                              ; cb0[67].z=unity_MatrixV[1]
00628: movc r4.z, r0.x, r3.w, cb0[68].z                              ; cb0[68].z=unity_MatrixV[2]
00638: div r3.yz, imm32x4(0x3f800000,0x3f800000,0x3f800000,0x3f800000; f32=1,1,1,1), cb0[3].xxyx ; cb0[3].xxyx=_ScaledScreenParams
00649: mul r5.xy, r3.yzyy, v0.xyxx
00656: mad r2.w, r5.y, cb0[27].x, cb0[27].y                          ; cb0[27].x=_ScaleBiasRt, cb0[27].y=_ScaleBiasRt
00667: add r5.z, r2[operand_ext=0x00000041].w, imm32(0x3f800000; f32=1)
00675: dp3 r2.w, v3.xyzx, v3.xyzx
00682: rsq r2.w, r2.w
00687: mul r6.xyz, r2.wwww, v3.xyzx
00694: dp3 r2.w, r6.xyzx, cb0[143].yzwy                              ; cb0[143].yzwy=_PrismSelfShadowLightDirection
00702: add r3.y, r2[operand_ext=0x00000041].w, imm32(0x3f8ccccd; f32=1.1)
00710: mul r7.xyz, r3.yyyy, r6.xyzx
00717: mul r7.xyz, r7.xyzx, cb0[143].xxxx                            ; cb0[143].xxxx=_PrismGlobalSelfShadowReceiverNormalBias
00725: mad r7.xyz, r7.xyzx, imm32x4(0x40000000,0x40000000,0x40000000,0x00000000; f32=2,2,2,0), v2.xyzx
00737: mul r3.yzw, r3.yyyy, cb0[143].yyzw                            ; cb0[143].yyzw=_PrismSelfShadowLightDirection
00745: mad r3.yzw, r3.yyzw, cb0[142].wwww, r7.xxyz                   ; cb0[142].wwww=_PrismGlobalSelfShadowReceiverDepthBias
00755: mul r7.xyz, r3.zzzz, cb0[137].xyzx                            ; cb0[137].xyzx=_PrismSelfShadowWorldToClip[1]
00763: mad r7.xyz, cb0[136].xyzx, r3.yyyy, r7.xyzx                   ; cb0[136].xyzx=_PrismSelfShadowWorldToClip[0]
00773: mad r3.yzw, cb0[138].xxyz, r3.wwww, r7.xxyz                   ; cb0[138].xxyz=_PrismSelfShadowWorldToClip[2]
00783: add r3.yzw, r3.yyzw, cb0[139].xxyz                            ; cb0[139].xxyz=_PrismSelfShadowWorldToClip[3]
00791: mad r7.xy, r3.yzyy, imm32x4(0x3f000000,0x3f000000,0x00000000,0x00000000; f32=0.5,0.5,0,0), imm32x4(0x3f000000,0x3f000000,0x00000000,0x00000000; f32=0.5,0.5,0,0)
00806: lt r3.y, imm32(0x00000000; f32=0), cb0[141].x                 ; cb0[141].x=_PrismSelfShadowSoftShadowParam
00814: if r3.y
00817: eq r3.y, cb0[141].x, imm32(0x3f800000; f32=1)                 ; cb0[141].x=_PrismSelfShadowSoftShadowParam
00825: if r3.y
00828: add r7.z, r7[operand_ext=0x00000041].y, imm32(0x3f800000; f32=1)
00836: mad r3.yz, cb0[140][operand_ext=0x00000041].xxxx, imm32x4(0x00000000,0x3f000000,0x3f000000,0x00000000; f32=0,0.5,0.5,0), r7.xxzx ; cb0[140].x=_PrismSelfShadowParam
00850: sample_c_lz r8.x, r3.yzyy, t2.xxxx, s2, r3.w                  ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
00861: mad r9.xyzw, cb0[140].xxxx, imm32x4(0xbf000000,0x3f000000,0x3f000000,0x3f000000; f32=-0.5,0.5,0.5,0.5), r7.xzxz ; cb0[140].xxxx=_PrismSelfShadowParam
00874: sample_c_lz r8.y, r9.xyxx, t2.xxxx, s2, r3.w                  ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
00885: sample_c_lz r8.z, r9.zwzz, t2.xxxx, s2, r3.w                  ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
00896: mad r3.yz, cb0[140].xxxx, imm32x4(0x00000000,0x3f000000,0xbf000000,0x00000000; f32=0,0.5,-0.5,0), r7.xxzx ; cb0[140].xxxx=_PrismSelfShadowParam
00909: sample_c_lz r8.w, r3.yzyy, t2.xxxx, s2, r3.w                  ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
00920: dp4 r3.y, r8.xyzw, imm32x4(0x3e800000,0x3e800000,0x3e800000,0x3e800000; f32=0.25,0.25,0.25,0.25)
00930: else 
00931: eq r3.z, cb0[141].x, imm32(0x40000000; f32=2)                 ; cb0[141].x=_PrismSelfShadowSoftShadowParam
00939: if r3.z
00942: add r7.w, r7[operand_ext=0x00000041].y, imm32(0x3f800000; f32=1)
00950: mad r5.yw, r7.xxxw, cb0[140].zzzw, imm32x4(0x00000000,0x3f000000,0x00000000,0x3f000000; f32=0,0.5,0,0.5) ; cb0[140].zzzw=_PrismSelfShadowParam
00963: round_ni r5.yw, r5.yyyw
00968: mad r7.zw, r7.xxxw, cb0[140].zzzw, r5[operand_ext=0x00000041].yyyw ; cb0[140].zzzw=_PrismSelfShadowParam
00979: add r8.xyzw, r7.zzww, imm32x4(0x3f000000,0x3f800000,0x3f000000,0x3f800000; f32=0.5,1,0.5,1)
00989: mul r9.xyzw, r8.xxzz, r8.xxzz
00996: mul r8.xz, r9.yywy, imm32x4(0x3da3d70a,0x00000000,0x3da3d70a,0x00000000; f32=0.08,0,0.08,0)
01006: mad r9.xy, r9.xzxx, imm32x4(0x3f000000,0x3f000000,0x00000000,0x00000000; f32=0.5,0.5,0,0), r7[operand_ext=0x00000041].zwzz
01019: add r9.zw, r7[operand_ext=0x00000041].zzzw, imm32x4(0x00000000,0x00000000,0x3f800000,0x3f800000; f32=0,0,1,1)
01030: min r10.xy, r7.zwzz, imm32x4(0x00000000,0x00000000,0x00000000,0x00000000; f32=0,0,0,0)
01040: mad r10.xy, r10[operand_ext=0x00000041].xyxx, r10.xyxx, r9.zwzz
01050: max r7.zw, r7.zzzw, imm32x4(0x00000000,0x00000000,0x00000000,0x00000000; f32=0,0,0,0)
01060: mad r7.zw, r7[operand_ext=0x00000041].zzzw, r7.zzzw, r8.yyyw
01070: add r10.xy, r10.xyxx, imm32x4(0x3f800000,0x3f800000,0x00000000,0x00000000; f32=1,1,0,0)
01080: add r7.zw, r7.zzzw, imm32x4(0x00000000,0x00000000,0x3f800000,0x3f800000; f32=0,0,1,1)
01090: mul r11.xy, r9.xyxx, imm32x4(0x3e23d70a,0x3e23d70a,0x00000000,0x00000000; f32=0.16,0.16,0,0)
01100: mul r9.xy, r9.zwzz, imm32x4(0x3e23d70a,0x3e23d70a,0x00000000,0x00000000; f32=0.16,0.16,0,0)
01110: mul r10.xy, r10.xyxx, imm32x4(0x3e23d70a,0x3e23d70a,0x00000000,0x00000000; f32=0.16,0.16,0,0)
01120: mul r12.xy, r7.zwzz, imm32x4(0x3e23d70a,0x3e23d70a,0x00000000,0x00000000; f32=0.16,0.16,0,0)
01130: mul r7.zw, r8.yyyw, imm32x4(0x00000000,0x00000000,0x3e23d70a,0x3e23d70a; f32=0,0,0.16,0.16)
01140: mov r11.z, r10.x
01145: mov r11.w, r7.z
01150: mov r9.z, r12.x
01155: mov r9.w, r8.x
01160: add r13.xyzw, r9.zwxz, r11.zwxz
01167: mov r10.z, r11.y
01172: mov r10.w, r7.w
01177: mov r12.z, r9.y
01182: mov r12.w, r8.z
01187: add r8.xyz, r10.zywz, r12.zywz
01194: div r9.xyz, r9.xzwx, r13.zwyz
01201: add r9.xyz, r9.xyzx, imm32x4(0xc0200000,0xbf000000,0x3fc00000,0x00000000; f32=-2.5,-0.5,1.5,0)
01211: div r10.xyz, r12.zywz, r8.xyzx
01218: add r10.xyz, r10.xyzx, imm32x4(0xc0200000,0xbf000000,0x3fc00000,0x00000000; f32=-2.5,-0.5,1.5,0)
01228: mul r9.xyz, r9.yxzy, cb0[140].xxxx                            ; cb0[140].xxxx=_PrismSelfShadowParam
01236: mul r10.xyz, r10.xyzx, cb0[140].yyyy                          ; cb0[140].yyyy=_PrismSelfShadowParam
01244: mov r9.w, r10.x
01249: mad r11.xyzw, r5.ywyw, cb0[140].xyxy, r9.ywxw                 ; cb0[140].xyxy=_PrismSelfShadowParam
01259: mad r7.zw, r5.yyyw, cb0[140].xxxy, r9.zzzw                    ; cb0[140].xxxy=_PrismSelfShadowParam
01269: mov r10.w, r9.y
01274: mov r9.yw, r10.yyyz
01279: mad r12.xyzw, r5.ywyw, cb0[140].xyxy, r9.xyzy                 ; cb0[140].xyxy=_PrismSelfShadowParam
01289: mad r10.xyzw, r5.ywyw, cb0[140].xyxy, r10.wywz                ; cb0[140].xyxy=_PrismSelfShadowParam
01299: mad r9.xyzw, r5.ywyw, cb0[140].xyxy, r9.xwzw                  ; cb0[140].xyxy=_PrismSelfShadowParam
01309: mul r14.xyzw, r8.xxxy, r13.zwyz
01316: mul r15.xyzw, r8.yyzz, r13.xyzw
01323: mul r3.z, r8.z, r13.y
01330: sample_c_lz r4.w, r11.xyxx, t2.xxxx, s2, r3.w                 ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
01341: sample_c_lz r5.y, r11.zwzz, t2.xxxx, s2, r3.w                 ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
01352: mul r5.y, r5.y, r14.y
01359: mad r4.w, r14.x, r4.w, r5.y
01368: sample_c_lz r5.y, r7.zwzz, t2.xxxx, s2, r3.w                  ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
01379: mad r4.w, r14.z, r5.y, r4.w
01388: sample_c_lz r5.y, r10.xyxx, t2.xxxx, s2, r3.w                 ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
01399: mad r4.w, r14.w, r5.y, r4.w
01408: sample_c_lz r5.y, r12.xyxx, t2.xxxx, s2, r3.w                 ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
01419: mad r4.w, r15.x, r5.y, r4.w
01428: sample_c_lz r5.y, r12.zwzz, t2.xxxx, s2, r3.w                 ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
01439: mad r4.w, r15.y, r5.y, r4.w
01448: sample_c_lz r5.y, r10.zwzz, t2.xxxx, s2, r3.w                 ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
01459: mad r4.w, r15.z, r5.y, r4.w
01468: sample_c_lz r5.y, r9.xyxx, t2.xxxx, s2, r3.w                  ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
01479: mad r4.w, r15.w, r5.y, r4.w
01488: sample_c_lz r5.y, r9.zwzz, t2.xxxx, s2, r3.w                  ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
01499: mad r3.y, r3.z, r5.y, r4.w
01508: else 
01509: mad r5.yw, r7.xxxy, imm32x4(0x00000000,0x3f800000,0x00000000,0xbf800000; f32=0,1,0,-1), imm32x4(0x00000000,0x00000000,0x00000000,0x3f800000; f32=0,0,0,1)
01524: mad r7.zw, r5.yyyw, cb0[140].zzzw, imm32x4(0x00000000,0x00000000,0x3f000000,0x3f000000; f32=0,0,0.5,0.5) ; cb0[140].zzzw=_PrismSelfShadowParam
01537: round_ni r7.zw, r7.zzzw
01542: mad r5.yw, r5.yyyw, cb0[140].zzzw, r7[operand_ext=0x00000041].zzzw ; cb0[140].zzzw=_PrismSelfShadowParam
01553: add r8.xyzw, r5.yyww, imm32x4(0x3f000000,0x3f800000,0x3f000000,0x3f800000; f32=0.5,1,0.5,1)
01563: mul r9.xyzw, r8.xxzz, r8.xxzz
01570: mul r10.yw, r9.yyyw, imm32x4(0x00000000,0x3d272eae,0x00000000,0x3d272eae; f32=0,0.040816,0,0.040816)
01580: mad r8.xz, r9.xxzx, imm32x4(0x3f000000,0x00000000,0x3f000000,0x00000000; f32=0.5,0,0.5,0), r5[operand_ext=0x00000041].yywy
01593: add r9.xy, r5[operand_ext=0x00000041].ywyy, imm32x4(0x3f800000,0x3f800000,0x00000000,0x00000000; f32=1,1,0,0)
01604: min r9.zw, r5.yyyw, imm32x4(0x00000000,0x00000000,0x00000000,0x00000000; f32=0,0,0,0)
01614: mad r9.xy, r9[operand_ext=0x00000041].zwzz, r9.zwzz, r9.xyxx
01624: max r9.zw, r5.yyyw, imm32x4(0x00000000,0x00000000,0x00000000,0x00000000; f32=0,0,0,0)
01634: mad r8.yw, r9[operand_ext=0x00000041].zzzw, r9.zzzw, r8.yyyw
01644: add r9.xy, r9.xyxx, imm32x4(0x40000000,0x40000000,0x00000000,0x00000000; f32=2,2,0,0)
01654: add r8.yw, r8.yyyw, imm32x4(0x00000000,0x40000000,0x00000000,0x40000000; f32=0,2,0,2)
01664: mul r11.z, r8.y, imm32(0x3da72eae; f32=0.081632)
01671: mul r12.xyz, r8.zxwz, imm32x4(0x3da72eae,0x3da72eae,0x3da72eae,0x00000000; f32=0.081632,0.081632,0.081632,0)
01681: mul r8.xy, r9.xyxx, imm32x4(0x3da72eae,0x3da72eae,0x00000000,0x00000000; f32=0.081632,0.081632,0,0)
01691: mov r11.x, r12.y
01696: mad r11.yw, r5.yyyy, imm32x4(0x00000000,0xbda72eae,0x00000000,0x3da72eae; f32=0,-0.081632,0,0.081632), imm32x4(0x00000000,0x3e272eae,0x00000000,0x3da72eae; f32=0,0.163264,0,0.081632)
01711: mad r9.xz, r5.yyyy, imm32x4(0xbda72eae,0x00000000,0x3da72eae,0x00000000; f32=-0.081632,0,0.081632,0), imm32x4(0x3da72eae,0x00000000,0x3e272eae,0x00000000; f32=0.081632,0,0.163264,0)
01726: mov r9.y, r8.x
01731: mov r9.w, r10.y
01736: add r11.xyzw, r9.xyzw, r11.xyzw
01743: mad r12.yw, r5.wwww, imm32x4(0x00000000,0xbda72eae,0x00000000,0x3da72eae; f32=0,-0.081632,0,0.081632), imm32x4(0x00000000,0x3e272eae,0x00000000,0x3da72eae; f32=0,0.163264,0,0.081632)
01758: mad r10.xz, r5.wwww, imm32x4(0xbda72eae,0x00000000,0x3da72eae,0x00000000; f32=-0.081632,0,0.081632,0), imm32x4(0x3da72eae,0x00000000,0x3e272eae,0x00000000; f32=0.081632,0,0.163264,0)
01773: mov r10.y, r8.y
01778: add r8.xyzw, r10.xyzw, r12.xyzw
01785: div r9.xyzw, r9.xyzw, r11.xyzw
01792: add r9.xyzw, r9.xyzw, imm32x4(0xc0600000,0xbfc00000,0x3f000000,0x40200000; f32=-3.5,-1.5,0.5,2.5)
01802: div r10.xyzw, r10.xyzw, r8.xyzw
01809: add r10.xyzw, r10.xyzw, imm32x4(0xc0600000,0xbfc00000,0x3f000000,0x40200000; f32=-3.5,-1.5,0.5,2.5)
01819: mul r9.xyzw, r9.wxyz, cb0[140].xxxx                           ; cb0[140].xxxx=_PrismSelfShadowParam
01827: mul r10.xyzw, r10.xwyz, cb0[140].yyyy                         ; cb0[140].yyyy=_PrismSelfShadowParam
01835: mov r12.xzw, r9.yyzw
01840: mov r12.y, r10.x
01845: mad r13.xyzw, r7.zwzw, cb0[140].xyxy, r12.xyzy                ; cb0[140].xyxy=_PrismSelfShadowParam
01855: mad r5.yw, r7.zzzw, cb0[140].xxxy, r12.wwwy                   ; cb0[140].xxxy=_PrismSelfShadowParam
01865: mov r9.y, r12.y
01870: mov r12.y, r10.z
01875: mad r14.xyzw, r7.zwzw, cb0[140].xyxy, r12.xyzy                ; cb0[140].xyxy=_PrismSelfShadowParam
01885: mad r15.xy, r7.zwzz, cb0[140].xyxx, r12.wyww                  ; cb0[140].xyxx=_PrismSelfShadowParam
01895: mov r9.z, r12.y
01900: mad r16.xyzw, r7.zwzw, cb0[140].xyxy, r9.xyxz                 ; cb0[140].xyxy=_PrismSelfShadowParam
01910: mov r12.y, r10.w
01915: mad r17.xyzw, r7.zwzw, cb0[140].xyxy, r12.xyzy                ; cb0[140].xyxy=_PrismSelfShadowParam
01925: mad r9.yz, r7.zzwz, cb0[140].xxyx, r12.wwyw                   ; cb0[140].xxyx=_PrismSelfShadowParam
01935: mov r9.w, r12.y
01940: mad r15.zw, r7.zzzw, cb0[140].xxxy, r9.xxxw                   ; cb0[140].xxxy=_PrismSelfShadowParam
01950: mov r10.xzw, r12.xxzw
01955: mad r12.xyzw, r7.zwzw, cb0[140].xyxy, r10.xyzy                ; cb0[140].xyxy=_PrismSelfShadowParam
01965: mad r10.zw, r7.zzzw, cb0[140].xxxy, r10.wwwy                  ; cb0[140].xxxy=_PrismSelfShadowParam
01975: mov r10.x, r9.x
01980: mad r7.zw, r7.zzzw, cb0[140].xxxy, r10.xxxy                   ; cb0[140].xxxy=_PrismSelfShadowParam
01990: mul r18.xyzw, r8.xxxx, r11.xyzw
01997: mul r19.xyzw, r8.yyyy, r11.xyzw
02004: mul r20.xyzw, r8.zzzz, r11.xyzw
02011: mul r8.xyzw, r8.wwww, r11.xyzw
02018: sample_c_lz r3.z, r13.xyxx, t2.xxxx, s2, r3.w                 ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02029: sample_c_lz r4.w, r13.zwzz, t2.xxxx, s2, r3.w                 ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02040: mul r4.w, r4.w, r18.y
02047: mad r3.z, r18.x, r3.z, r4.w
02056: sample_c_lz r4.w, r5.ywyy, t2.xxxx, s2, r3.w                  ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02067: mad r3.z, r18.z, r4.w, r3.z
02076: sample_c_lz r4.w, r16.xyxx, t2.xxxx, s2, r3.w                 ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02087: mad r3.z, r18.w, r4.w, r3.z
02096: sample_c_lz r4.w, r14.xyxx, t2.xxxx, s2, r3.w                 ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02107: mad r3.z, r19.x, r4.w, r3.z
02116: sample_c_lz r4.w, r14.zwzz, t2.xxxx, s2, r3.w                 ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02127: mad r3.z, r19.y, r4.w, r3.z
02136: sample_c_lz r4.w, r15.xyxx, t2.xxxx, s2, r3.w                 ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02147: mad r3.z, r19.z, r4.w, r3.z
02156: sample_c_lz r4.w, r16.zwzz, t2.xxxx, s2, r3.w                 ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02167: mad r3.z, r19.w, r4.w, r3.z
02176: sample_c_lz r4.w, r17.xyxx, t2.xxxx, s2, r3.w                 ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02187: mad r3.z, r20.x, r4.w, r3.z
02196: sample_c_lz r4.w, r17.zwzz, t2.xxxx, s2, r3.w                 ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02207: mad r3.z, r20.y, r4.w, r3.z
02216: sample_c_lz r4.w, r9.yzyy, t2.xxxx, s2, r3.w                  ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02227: mad r3.z, r20.z, r4.w, r3.z
02236: sample_c_lz r4.w, r15.zwzz, t2.xxxx, s2, r3.w                 ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02247: mad r3.z, r20.w, r4.w, r3.z
02256: sample_c_lz r4.w, r12.xyxx, t2.xxxx, s2, r3.w                 ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02267: mad r3.z, r8.x, r4.w, r3.z
02276: sample_c_lz r4.w, r12.zwzz, t2.xxxx, s2, r3.w                 ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02287: mad r3.z, r8.y, r4.w, r3.z
02296: sample_c_lz r4.w, r10.zwzz, t2.xxxx, s2, r3.w                 ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02307: mad r3.z, r8.z, r4.w, r3.z
02316: sample_c_lz r4.w, r7.zwzz, t2.xxxx, s2, r3.w                  ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02327: mad r3.y, r8.w, r4.w, r3.z
02336: endif 
02337: endif 
02338: mul r3.y, r3.y, imm32(0x3fb00000; f32=1.375)
02345: ne r3.z, imm32x4(0x00000000,0x00000000,0x00000000,0x00000000; f32=0,0,0,0), cb0[141].y ; cb0[141].y=_PrismSelfShadowSoftShadowParam
02356: add r4.w, cb0[141][operand_ext=0x00000041].z, imm32(0x3f000000; f32=0.5) ; cb0[141].x=_PrismSelfShadowSoftShadowParam
02365: add r5.y, cb0[141].z, imm32(0x3f000000; f32=0.5)              ; cb0[141].z=_PrismSelfShadowSoftShadowParam
02373: add r5.y, r4[operand_ext=0x00000041].w, r5.y
02381: add r4.w, r3.y, r4[operand_ext=0x00000041].w
02389: div r5.y, imm32x4(0x3f800000,0x3f800000,0x3f800000,0x3f800000; f32=1,1,1,1), r5.y
02399: mul r4.w, r4.w, r5.y
02406: mad r5.y, r4.w, imm32(0xc0000000; f32=-2), imm32(0x40400000; f32=3)
02415: mul r4.w, r4.w, r4.w
02422: mul r4.w, r4.w, r5.y
02429: movc r3.y, r3.z, r4.w, r3.y
02438: else 
02439: mad r5.yw, r7.xxxy, imm32x4(0x00000000,0x3f800000,0x00000000,0xbf800000; f32=0,1,0,-1), imm32x4(0x00000000,0x00000000,0x00000000,0x3f800000; f32=0,0,0,1)
02454: sample_c_lz r3.y, r5.ywyy, t2.xxxx, s2, r3.w                  ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02465: endif 
02466: mad r3.z, cb0[24].z, v0.z, cb0[24].w                          ; cb0[24].z=_ZBufferParams, cb0[24].w=_ZBufferParams
02477: div r3.z, imm32x4(0x3f800000,0x3f800000,0x3f800000,0x3f800000; f32=1,1,1,1), r3.z
02487: add r3.w, v0[operand_ext=0x00000041].z, imm32(0x3f800000; f32=1)
02495: add r4.w, cb0[22][operand_ext=0x00000041].y, cb0[22].z        ; cb0[22].x=_ProjectionParams, cb0[22].z=_ProjectionParams
02505: mad r3.w, r3.w, r4.w, cb0[22].y                               ; cb0[22].y=_ProjectionParams
02515: movc r0.x, r0.x, r3.z, r3.w
02524: add r3.z, cb0[142].x, imm32(0xbf800000; f32=-1)               ; cb0[142].x=_PrismSelfShadowRange
02532: add r0.x, r0[operand_ext=0x00000081].x, r3[operand_ext=0x00000041].z
02541: add r3.z, r3[operand_ext=0x00000041].y, imm32(0x3f800000; f32=1)
02549: mad r0.x, r0.x, r3.z, r3.y
02558: ne r3.y, imm32x4(0x00000000,0x00000000,0x00000000,0x00000000; f32=0,0,0,0), cb0[144].x ; cb0[144].x=_PrismSelfShadowUseNdotLFix
02569: dp3 r3.z, v3.xyzx, cb0[143].yzwy                              ; cb0[143].yzwy=_PrismSelfShadowLightDirection
02577: add r3.z, r3.z, imm32(0xbdcccccd; f32=-0.1)
02584: mul r3.z, r3.z, imm32(0x41200000; f32=10)
02591: mad r3.w, r3.z, imm32(0xc0000000; f32=-2), imm32(0x40400000; f32=3)
02600: mul r3.z, r3.z, r3.z
02607: mul r3.z, r3.z, r3.w
02614: movc r3.y, r3.y, r3.z, imm32(0x3f800000; f32=1)
02623: mul r0.x, r0.x, r3.y
02630: mad r1.yzw, r2.yyyy, r1[operand_ext=0x00000041].yyzw, r1.yyzw
02640: mad r0.yzw, r2.yyyy, r0.yyzw, imm32x4(0x00000000,0x3d23d70a,0x3d23d70a,0x3d23d70a; f32=0,0.04,0.04,0.04)
02652: mul r2.y, r2.z, r2.z
02659: mul r3.y, r2.y, r2.y
02666: dp3 r3.z, r6.xyzx, cb0[5].xyzx                                ; cb0[5].xyzx=_MainLightPosition
02674: ne r3.w, imm32x4(0x00000000,0x00000000,0x00000000,0x00000000; f32=0,0,0,0), cb2[10].w ; cb2[10].w=_ShadeOn
02685: mad r3.z, r3.z, r2.x, r2.x
02694: movc r2.x, r3.w, r3.z, r2.x
02703: mad r3.z, cb0[313][operand_ext=0x00000041].z, imm32(0x3f000000; f32=0.5), cb0[313].y ; cb0[313].x=_WarpCubeCount, cb0[313].y=_DiffuseBorder
02715: mad r3.w, cb0[313].z, imm32(0x3f000000; f32=0.5), cb0[313].y  ; cb0[313].z=_DiffuseBlur, cb0[313].y=_DiffuseBorder
02726: mad r2.x, r2.x, r0.x, r3[operand_ext=0x00000041].z
02736: add r3.z, r3[operand_ext=0x00000041].z, r3.w
02744: max r3.z, r3.z, imm32(0x3c23d70a; f32=0.01)
02751: div r2.x, r2.x, r3.z
02758: add r7.xyz, cb2[3][operand_ext=0x00000041].xyzx, cb2[4].xyzx  ; cb2[3].x=_DarkColor, cb2[4].xyzx=_BrightColor
02768: mad r7.xyz, r2.xxxx, r7.xyzx, cb2[3].xyzx                     ; cb2[3].xyzx=_DarkColor
02778: mad r2.x, cb2[5][operand_ext=0x00000041].w, imm32(0x3f000000; f32=0.5), imm32(0x3f800000; f32=1) ; cb2[5].x=UnityPerMaterial[5]
02789: mad r7.xyz, r7.xyzx, cb2[5].wwww, r2.xxxx                     ; cb2[5].wwww=_ShadeEffect
02799: mul r2.x, r3.x, r0.x
02806: add r8.xyz, r4.xyzx, cb0[143].yzwy                            ; cb0[143].yzwy=_PrismSelfShadowLightDirection
02814: dp3 r3.z, r8.xyzx, r8.xyzx
02821: max r3.z, r3.z, imm32(0x00800000; f32=1.175494e-38)
02828: rsq r3.z, r3.z
02833: mul r8.xyz, r3.zzzz, r8.xyzx
02840: mov r2.w, r2.w
02845: dp3 r3.z, r6.xyzx, r8.xyzx
02852: dp3 r3.w, cb0[143].yzwy, r8.xyzx                              ; cb0[143].yzwy=_PrismSelfShadowLightDirection
02860: mul r2.x, r2.w, r2.x
02867: mul r8.xyz, r2.xxxx, cb2[10].xyzx                             ; cb2[10].xyzx=_SpecularColor
02875: mul r2.x, r3.z, r3.z
02882: mad r2.w, r2.y, r2.y, imm32(0xbf800000; f32=-1)
02891: mad r2.x, r2.x, r2.w, imm32(0x3f800000; f32=1)
02900: mul r2.x, r2.x, r2.x
02907: mul r2.xy, r2.xyxx, imm32x4(0x40490fdb,0x3f000000,0x00000000,0x00000000; f32=3.141593,0.5,0,0)
02917: max r2.x, r2.x, imm32(0x33800000; f32=5.960464e-08)
02924: div r2.x, r3.y, r2.x
02931: add r9.xyz, r0[operand_ext=0x00000041].yzwy, imm32x4(0x3f800000,0x3f800000,0x3f800000,0x00000000; f32=1,1,1,0)
02942: add r2.w, r3[operand_ext=0x00000041].w, imm32(0x3f800000; f32=1)
02950: mul r3.y, r2.w, r2.w
02957: mul r3.y, r3.y, r3.y
02964: mul r2.w, r2.w, r3.y
02971: mad r10.xyz, r9.xyzx, r2.wwww, r0.yzwy
02980: mul r2.w, r2.y, r2.y
02987: mad r2.y, r2[operand_ext=0x00000041].y, r2.y, imm32(0x3f800000; f32=1)
02997: mul r3.y, r3.w, r3.w
03004: mad r2.y, r3.y, r2.y, r2.w
03013: div r2.y, imm32x4(0x3f800000,0x3f800000,0x3f800000,0x3f800000; f32=1,1,1,1), r2.y
03023: mul r3.yzw, r2.xxxx, r10.xxyz
03030: mul r2.xyw, r2.yyyy, r3.yzyw
03037: sqrt r2.xyw, r2.xyxw
03042: mul r2.xyw, r8.xyxz, r2.xyxw
03049: mad r2.xyw, r1.yzyw, r7.xyxz, r2.xyxw
03058: mov r6.w, imm32(0x3f800000; f32=1)
03063: dp4 r7.x, cb1[25].xyzw, r6.xyzw                               ; cb1[25].xyzw=unity_SHAr
03071: dp4 r7.y, cb1[26].xyzw, r6.xyzw                               ; cb1[26].xyzw=unity_SHAg
03079: dp4 r7.z, cb1[27].xyzw, r6.xyzw                               ; cb1[27].xyzw=unity_SHAb
03087: mul r8.xyzw, r6.yzzx, r6.xyzz
03094: dp4 r10.x, cb1[28].xyzw, r8.xyzw                              ; cb1[28].xyzw=unity_SHBr
03102: dp4 r10.y, cb1[29].xyzw, r8.xyzw                              ; cb1[29].xyzw=unity_SHBg
03110: dp4 r10.z, cb1[30].xyzw, r8.xyzw                              ; cb1[30].xyzw=unity_SHBb
03118: mul r3.y, r6.y, r6.y
03125: mad r3.y, r6.x, r6.x, r3[operand_ext=0x00000041].y
03135: mad r3.yzw, cb1[31].xxyz, r3.yyyy, r10.xxyz                   ; cb1[31].xxyz=unity_SHC
03145: add r3.yzw, r3.yyzw, r7.xxyz
03152: ge r7.xyz, imm32x4(0x3b4d2e1c,0x3b4d2e1c,0x3b4d2e1c,0x00000000; f32=0.0031308,0.0031308,0.0031308,0), r3.yzwy
03162: mul r8.xyz, r3.yzwy, imm32x4(0x414ec578,0x414ec578,0x414ec578,0x00000000; f32=12.92321,12.92321,12.92321,0)
03172: log r3.yzw, r3[operand_ext=0x00000081].yyzw
03178: mul r3.yzw, r3.yyzw, imm32x4(0x00000000,0x3ed55555,0x3ed55555,0x3ed55555; f32=0,0.4166667,0.4166667,0.4166667)
03188: exp r3.yzw, r3.yyzw
03193: mad r3.yzw, r3.yyzw, imm32x4(0x00000000,0x3f870a3d,0x3f870a3d,0x3f870a3d; f32=0,1.055,1.055,1.055), imm32x4(0x00000000,0xbd6147ae,0xbd6147ae,0xbd6147ae; f32=0,-0.055,-0.055,-0.055)
03208: movc r3.yzw, r7.xxyz, r8.xxyz, r3.yyzw
03217: dp3 r4.w, r4[operand_ext=0x00000041].xyzx, r6.xyzx
03225: add r4.w, r4.w, r4.w
03232: mad r7.xyz, r6.xyzx, r4[operand_ext=0x00000041].wwww, r4[operand_ext=0x00000041].xyzx
03243: mad r4.w, r2[operand_ext=0x00000041].z, imm32(0x3f333333; f32=0.7), imm32(0x3fd9999a; f32=1.7)
03253: mul r2.z, r2.z, r4.w
03260: mul r2.z, r2.z, imm32(0x40c00000; f32=6)
03267: sample_l r7.xyzw, r7.xyzx, t0.xyzw, s1, r2.z                  ; t0=BUF:(type=4), s1=SAMPLER:unity_SpecCube0
03278: add r2.z, r7.w, imm32(0xbf800000; f32=-1)
03285: mad r2.z, cb1[15].w, r2.z, imm32(0x3f800000; f32=1)           ; cb1[15].w=unity_SpecCube0_HDR
03295: max r2.z, r2.z, imm32(0x00000000; f32=0)
03302: log r2.z, r2.z
03307: mul r2.z, r2.z, cb1[15].y                                     ; cb1[15].y=unity_SpecCube0_HDR
03315: exp r2.z, r2.z
03320: mul r2.z, r2.z, cb1[15].x                                     ; cb1[15].x=unity_SpecCube0_HDR
03328: mul r7.xyz, r7.xyzx, r2.zzzz
03335: dp3 r2.z, r6.xyzx, r4.xyzx
03342: min r2.z, r2[operand_ext=0x00000081].z, imm32(0x3f800000; f32=1)
03350: add r2.z, r2[operand_ext=0x00000041].z, imm32(0x3f800000; f32=1)
03358: mul r4.w, r2.z, r2.z
03365: mul r4.w, r4.w, r4.w
03372: mul r2.z, r2.z, r4.w
03379: mad r0.yzw, r9.xxyz, r2.zzzz, r0.yyzw
03388: mul r0.yzw, r7.xxyz, r0.yyzw
03395: mad r0.yzw, r1.yyzw, r3.yyzw, r0.yyzw
03404: mad r0.yzw, r0.yyzw, r3.xxxx, r2.xxyw
03413: ld_structured r2.xyz, cb2[11].x, imm32(0x00000000; f32=0), t3.xyzx ; cb2[11].x=_CharacterIndex, t3=BUF:_AngelRingBuffer
03423: ld_structured r3.xyz, cb2[11].x, imm32(0x00000010; f32=2.242078e-44), t3.xyzx ; cb2[11].x=_CharacterIndex, t3=BUF:_AngelRingBuffer
03433: ld_structured r7.xyz, cb2[11].x, imm32(0x00000020; f32=4.484155e-44), t3.xyzx ; cb2[11].x=_CharacterIndex, t3=BUF:_AngelRingBuffer
03443: ld_structured r8.xyzw, cb2[11].x, imm32(0x00000040; f32=8.96831e-44), t3.xyzw ; cb2[11].x=_CharacterIndex, t3=BUF:_AngelRingBuffer
03453: add r1.yzw, r8[operand_ext=0x00000041].yyzw, v2.xxyz
03461: dp3 r2.w, r1.yzwy, r1.yzwy
03468: rsq r3.w, r2.w
03473: mul r8.yzw, r1.yyzw, r3.wwww
03480: dp3 r3.w, r4.xyzx, r8.yzwy
03487: max r3.w, r3.w, imm32(0x38800000; f32=6.103516e-05)
03494: sqrt r2.w, r2.w
03499: mul r2.w, r2.w, r3.w
03506: mad r1.yzw, r2[operand_ext=0x00000041].wwww, r4.xxyz, r1.yyzw
03516: dp3 r2.w, r1.yzwy, r1.yzwy
03523: mad r2.w, r8.x, r8.x, r2[operand_ext=0x00000041].w
03533: max r2.w, r2.w, imm32(0x00000000; f32=0)
03540: sqrt r2.w, r2.w
03545: mad r1.yzw, r2.wwww, r4.xxyz, r1.yyzw
03554: dp3 r2.w, r1.yzwy, r1.yzwy
03561: rsq r2.w, r2.w
03566: mul r1.yzw, r1.yyzw, r2.wwww
03573: mov r4.x, r2.x
03578: mov r4.y, r3.x
03583: mov r4.z, r7.x
03588: dp3 r2.x, r4.xyzx, r1.yzwy
03595: mov r4.x, r2.y
03600: mov r4.y, r3.y
03605: mov r4.z, r7.y
03610: dp3 r4.y, r4.xyzx, r1.yzwy
03617: mov r7.x, r2.z
03622: mov r7.y, r3.z
03627: dp3 r1.y, r7.xyzx, r1.yzwy
03634: sample_b r3.xyzw, v1.zwzz, t10.xyzw, s6, cb0[4].x             ; cb0[4].x=_GlobalMipBias, t10=TEX:_NoiseTex, s6=SAMPLER:_NoiseTex
03646: mad r1.z, r3.x, cb2[6].z, cb2[6].w                            ; cb2[6].z=_AngelRingNoiseScale, cb2[6].w=_AngelRingNoiseOffset
03657: mul r4.x, r1.z, r2.x
03664: mul r4.z, r1.z, r1.y
03671: sample_b r2.xyzw, r4.xyzx, t11.xyzw, s7, cb0[4].x             ; cb0[4].x=_GlobalMipBias, t11=TEX:_AngelRingTex, s7=SAMPLER:_AngelRingTex
03683: mul r1.yzw, r2.xxyz, cb2[2].xxyz                              ; cb2[2].xxyz=_AngelRingColor
03691: sample_b r2.xyzw, v1.zwzz, t9.xyzw, s5, cb0[4].x              ; cb0[4].x=_GlobalMipBias, t9=TEX:_MaskTex, s5=SAMPLER:_MaskTex
03703: mul r1.yzw, r1.yyzw, r2.wwww
03710: mad r0.yzw, r1.yyzw, r0.xxxx, r0.yyzw
03719: sample_b r2.xyzw, v1.xyxx, t14.xyzw, s10, cb0[4].x            ; cb0[4].x=_GlobalMipBias, t14=TEX:_RimEffectTex, s10=SAMPLER:_RimEffectTex
03731: add r1.y, r2[operand_ext=0x00000041].y, r2.x
03739: max r1.z, r2.x, imm32(0x3a000000; f32=0.0004882812)
03746: div r1.y, r1.y, r1.z
03753: mov r1.z, cb2[11].x                                           ; cb2[11].x=_CharacterIndex
03759: add r1.z, imm32(0xbf3851ec; f32=-0.72), cb0[145+(r1.z)].x
03769: mul r1.z, r1.z, imm32(0x40f62763; f32=7.692308)
03776: mad r1.w, r1.z, imm32(0xc0000000; f32=-2), imm32(0x40400000; f32=3)
03785: mul r1.z, r1.z, r1.z
03792: mad r1.z, r1.w, r1.z, imm32(0xbf800000; f32=-1)
03801: mad r1.y, r1.y, r1.z, imm32(0x3f800000; f32=1)
03810: mul r1.zw, r6.yyyy, cb0[67].xxxy                              ; cb0[67].xxxy=unity_MatrixV[1]
03818: mad r1.zw, cb0[66].xxxy, r6.xxxx, r1.zzzw                     ; cb0[66].xxxy=unity_MatrixV[0]
03828: mad r1.zw, cb0[68].xxxy, r6.zzzz, r1.zzzw                     ; cb0[68].xxxy=unity_MatrixV[2]
03838: dp3 r2.y, r6.xyzx, cb0[314].yzwy                              ; cb0[314].yzwy=_RimLightDirection
03846: max r2.y, r2.y, imm32(0x00000000; f32=0)
03853: mul r1.zw, r1.zzzw, cb0[317].xxxx                             ; cb0[317].xxxx=_RimWidth
03861: mad r1.zw, r1.zzzw, imm32x4(0x00000000,0x00000000,0x3a83126f,0x3a83126f; f32=0,0,0.001,0.001), r5.xxxz
03873: sample_b r3.xyzw, r1.zwzz, t1.xyzw, s0, cb0[4].x              ; cb0[4].x=_GlobalMipBias, t1=TEX:_CameraDepthTexture
03885: mad r1.z, cb0[24].z, r3.x, cb0[24].w                          ; cb0[24].z=_ZBufferParams, cb0[24].w=_ZBufferParams
03896: div r1.z, imm32x4(0x3f800000,0x3f800000,0x3f800000,0x3f800000; f32=1,1,1,1), r1.z
03906: add r1.z, r1.z, v0[operand_ext=0x00000041].w
03914: mul r1.w, cb0[317].y, imm32(0x3c23d70a; f32=0.01)             ; cb0[317].y=_RimSpread
03922: max r1.w, r1.w, imm32(0x3a000000; f32=0.0004882812)
03929: div r1.z, r1.z, r1.w
03936: mad r1.w, cb0[317][operand_ext=0x00000041].w, imm32(0x3f000000; f32=0.5), cb0[315].x ; cb0[317].x=_RimWidth, cb0[315].x=_RimFeather
03948: mad r2.z, cb0[317].w, imm32(0x3f000000; f32=0.5), cb0[315].x  ; cb0[317].w=_RimBlur, cb0[315].x=_RimFeather
03959: add r1.z, r1[operand_ext=0x00000041].w, r1.z
03967: add r1.w, r1[operand_ext=0x00000041].w, r2.z
03975: max r1.w, r1.w, imm32(0x3c23d70a; f32=0.01)
03982: div r1.z, r1.z, r1.w
03989: mad r1.w, r1.z, r2.y, r1[operand_ext=0x00000041].z
03999: mad r1.z, cb0[315].y, r1.w, r1.z                              ; cb0[315].y=_RimDiffuseRate
04009: mul r2.yzw, r1.zzzz, cb0[316].xxyz                            ; cb0[316].xxyz=_RimColor
04017: mul r2.xyz, r2.xxxx, r2.yzwy
04024: mul r1.yzw, r1.yyyy, r2.xxyz
04031: mad r0.xyz, r1.yzwy, r0.xxxx, r0.yzwy
04040: ld_structured r2.xyz, cb2[11].x, imm32(0x00000000; f32=0), t4.xyzx ; cb2[11].x=_CharacterIndex, t4=BUF:_PersonalLightBuffer
04050: add r1.yzw, r2.xxyz, imm32x4(0x00000000,0xbf000000,0xbf000000,0xbf000000; f32=0,-0.5,-0.5,-0.5)
04060: mad r1.yzw, r1.yyzw, imm32x4(0x00000000,0x40000000,0x40000000,0x40000000; f32=0,2,2,2), cb0[132].xxyz ; cb0[132].xxyz=_SaturateLightColorAmbientSky
04073: mad r2.xyz, r0.xyzx, r1.yzwy, r0[operand_ext=0x00000041].xyzx
04083: mad r0.xyz, cb2[6].yyyy, r2.xyzx, r0.xyzx                     ; cb2[6].yyyy=_LightInfluence
04093: sample_b r2.xyzw, v1.xyxx, t12.xyzw, s8, cb0[4].x             ; cb0[4].x=_GlobalMipBias, t12=TEX:_EmissionMap, s8=SAMPLER:_EmissionMap
04105: ne r0.w, imm32x4(0x00000000,0x00000000,0x00000000,0x00000000; f32=0,0,0,0), cb2[7].w ; cb2[7].w=_GlowInDarkness
04116: dp3 r1.y, r1.yzwy, imm32x4(0x3e59c6ed,0x3f371437,0x3d93d07d,0x00000000; f32=0.2126729,0.7151522,0.072175,0)
04126: add r1.y, r1.y, imm32(0xbf800000; f32=-1)
04133: mov r1.y, r1[operand_ext=0x00000041].y
04139: mad r1.z, r1.y, imm32(0xc0000000; f32=-2), imm32(0x40400000; f32=3)
04148: mul r1.y, r1.y, r1.y
04155: mul r1.y, r1.y, r1.z
04162: mul r1.y, r1.y, r2.w
04169: mad r2.yzw, r2.xxyz, cb2[7].xxyz, r0[operand_ext=0x00000041].xxyz ; cb2[7].xxyz=_EmissionColor
04180: mad r1.yzw, r1.yyyy, r2.yyzw, r0.xxyz
04189: mad r0.xyz, r2.xxxx, cb2[7].xyzx, r0.xyzx                     ; cb2[7].xyzx=_EmissionColor
04199: movc r0.xyz, r0.wwww, r1.yzwy, r0.xyzx
04208: dp3 r0.w, r0.xyzx, imm32x4(0x3e991687,0x3f1645a2,0x3de978d5,0x00000000; f32=0.299,0.587,0.114,0)
04218: add r1.yzw, r0[operand_ext=0x00000041].xxyz, r0.wwww
04226: mad o0.xyz, cb0[134].xxxx, r1.yzwy, r0.xyzx                   ; cb0[134].xxxx=_GlobalMonochrome
04236: mov o0.w, r1.x
04241: ret 
