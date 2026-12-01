; ========================================================================
; ANNOTATED BY UNITY SHADER METADATA (0-error exact SHA-256 match!)
; Shader : Anim2D3D/CharacterOutline
; Pass   : [0] FORWARD  Tags={'LIGHTMODE': 'UniversalForward', 'QUEUE': 'Geometry', 'RenderType': 'Opaque'}
; Stage  : PS  BlobIndex=147  ParamBlobIndex=50
; Keywords (first match): ['_SPECULAR_ON', '_MAIN_LIGHT_SHADOWS_CASCADE', '_ADDITIONAL_LIGHTS', 'ENABLE_EMISSIVE_COLOR', 'ENABLE_DEPTH_OFFSET_RIM_LIGHT', '_ALPHATEST_ON', '_WRITE_RENDERING_LAYERS', '_PRISM_RECEIVE_SELF_SHADOW']
; CB Bindings : {0: '$Globals', 3: 'UnityPerMaterial', 1: 'AdditionalLights', 2: 'UnityPerDraw'}
; Tex Bindings: {0: {'name': 'unity_SpecCube0', 'sampler': 1, 'dim': 8}, 1: {'name': '_CameraDepthTexture', 'sampler': 4294967295, 'dim': 4}, 2: {'name': '_PrismCharSelfShadowMapRT', 'sampler': 2, 'dim': 4}, 6: {'name': '_MainTex', 'sampler': 3, 'dim': 4}, 7: {'name': '_ShadeTex', 'sampler': 4, 'dim': 4}, 8: {'name': '_EmissionMap', 'sampler': 5, 'dim': 4}, 9: {'name': '_SpecularMap', 'sampler': 6, 'dim': 4}, 10: {'name': '_RimEffectTex', 'sampler': 7, 'dim': 4}}
; Buf Bindings: {3: '_PersonalLightBuffer', 4: '_DitherStrengthBuffer', 5: '_WarpBoxInverseMatrices', 0: '(type=4)'}
; ========================================================================
; PRISM DXBC register-level disassembly
; archive: characteroutline
; aliases: 0050_17528.dxbc, 0074_17528.dxbc
; SHA256: bda32f4c4e3b701b784e730de6761f1e4efbab249d8cb86128fb8881906a92a9
; stage: PS  Shader Model: 5.0
; container bytes: 17528  shader code bytes: 17264
; chunks: ISGN, OSGN, SHEX
; input: SV_POSITION0 reg0 .xyzw sys=1; TEXCOORD0 reg1 .xy sys=0; TEXCOORD1 reg2 .xyz sys=0; TEXCOORD2 reg3 .xyz sys=0
; output: SV_Target0 reg0 .xyzw sys=0; SV_Target1 reg1 .xyzw sys=0
; instruction count: 536
; Note: DXBC register-level reconstruction; not original HLSL source.

00002: dcl_global_flags refactoringAllowed
00003: customdata class=3 (DCL_IMMEDIATE_CONSTANT_BUFFER), len=18, values=1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1
00021: dcl_constant_buffer cb0[318].xyzw                             ; cb0[318].xyzw=$Globals[318]
00025: dcl_constant_buffer cb1[1024].xyzw                            ; cb1[1024].xyzw=AdditionalLights[1024]
00029: dcl_constant_buffer cb2[32].xyzw                              ; cb2[32].xyzw=UnityPerDraw[32]
00033: dcl_constant_buffer cb3[12].xyzw                              ; cb3[12].xyzw=UnityPerMaterial[12]
00037: dcl_sampler s0
00040: dcl_sampler s1                                                ; s1=SAMPLER:unity_SpecCube0
00043: dcl_sampler s2                                                ; s2=SAMPLER:_PrismCharSelfShadowMapRT
00046: dcl_sampler s3                                                ; s3=SAMPLER:_MainTex
00049: dcl_sampler s4                                                ; s4=SAMPLER:_ShadeTex
00052: dcl_sampler s5                                                ; s5=SAMPLER:_EmissionMap
00055: dcl_sampler s6                                                ; s6=SAMPLER:_SpecularMap
00058: dcl_sampler s7                                                ; s7=SAMPLER:_RimEffectTex
00061: dcl_resource t0, returnType=0x00005555                        ; t0=BUF:(type=4)
00065: dcl_resource t1, returnType=0x00005555                        ; t1=TEX:_CameraDepthTexture
00069: dcl_resource t2, returnType=0x00005555                        ; t2=TEX:_PrismCharSelfShadowMapRT
00073: dcl_resource_structured t3, stride=16                         ; t3=BUF:_PersonalLightBuffer
00077: dcl_resource_structured t4, stride=4                          ; t4=BUF:_DitherStrengthBuffer
00081: dcl_resource_structured t5, stride=64                         ; t5=BUF:_WarpBoxInverseMatrices
00085: dcl_resource t6, returnType=0x00005555                        ; t6=TEX:_MainTex
00089: dcl_resource t7, returnType=0x00005555                        ; t7=TEX:_ShadeTex
00093: dcl_resource t8, returnType=0x00005555                        ; t8=TEX:_EmissionMap
00097: dcl_resource t9, returnType=0x00005555                        ; t9=TEX:_SpecularMap
00101: dcl_resource t10, returnType=0x00005555                       ; t10=TEX:_RimEffectTex
00105: dcl_input_ps_siv v0.xyzw, sysval=1(POSITION)
00109: dcl_input_ps v1.xy
00112: dcl_input_ps v2.xyz
00115: dcl_input_ps v3.xyz
00118: dcl_output o0.xyzw
00121: dcl_output o1.xyzw
00124: dcl_temps 21
00126: dcl_indexable_temp x0[16], components=4
00130: ld_structured r0.x, cb3[11].x, imm32(0x00000000; f32=0), t4.xxxx [opcode_ext=0x80002302,0x00199983] ; cb3[11].x=_CharacterIndex, t4=BUF:_DitherStrengthBuffer
00142: mov x0[0].x, imm32(0x3d70f0f1; f32=0.05882353)
00148: mov x0[1].x, imm32(0x3f078788; f32=0.5294118)
00154: mov x0[2].x, imm32(0x3e34b4b5; f32=0.1764706)
00160: mov x0[3].x, imm32(0x3f25a5a6; f32=0.6470588)
00166: mov x0[4].x, imm32(0x3f43c3c4; f32=0.7647059)
00172: mov x0[5].x, imm32(0x3e969697; f32=0.2941177)
00178: mov x0[6].x, imm32(0x3f61e1e2; f32=0.8823529)
00184: mov x0[7].x, imm32(0x3ed2d2d3; f32=0.4117647)
00190: mov x0[8].x, imm32(0x3e70f0f1; f32=0.2352941)
00196: mov x0[9].x, imm32(0x3f34b4b5; f32=0.7058824)
00202: mov x0[10].x, imm32(0x3df0f0f1; f32=0.1176471)
00208: mov x0[11].x, imm32(0x3f169697; f32=0.5882353)
00214: mov x0[12].x, imm32(0x3f70f0f1; f32=0.9411765)
00220: mov x0[13].x, imm32(0x3ef0f0f1; f32=0.4705882)
00226: mov x0[14].x, imm32(0x3f52d2d3; f32=0.8235294)
00232: mov x0[15].x, imm32(0x3eb4b4b5; f32=0.3529412)
00238: ftou r0.yz, v0.xxyx
00243: bfi r0.y, imm32(0x00000002; f32=2.802597e-45), imm32(0x00000002; f32=2.802597e-45), r0.y, imm32(0x00000000; f32=0)
00254: bfi r0.y, imm32(0x00000002; f32=2.802597e-45), imm32(0x00000000; f32=0), r0.z, r0.y
00265: mov r0.y, x0[(r0.y)].x
00272: add r0.x, r0[operand_ext=0x00000041].x, r0.y
00280: lt r0.x, r0.x, imm32(0x00000000; f32=0)
00287: discard r0.x
00290: mov r0.xyz, v3.xyzx
00295: mov r0.w, imm32(0x3f800000; f32=1)
00300: mov r1.x, imm32(0x00000000; f32=0)
00305: loop 
00306: ige r1.y, r1.x, cb0[313].x                                    ; cb0[313].x=_WarpCubeCount
00314: breakc r1.y
00317: ld_structured r1.yzw, r1.x, imm32(0x00000000; f32=0), t5.xxyz [opcode_ext=0x80020302,0x00199983] ; t5=BUF:_WarpBoxInverseMatrices
00328: ld_structured r2.xyz, r1.x, imm32(0x00000010; f32=2.242078e-44), t5.xyzx [opcode_ext=0x80020302,0x00199983] ; t5=BUF:_WarpBoxInverseMatrices
00339: ld_structured r3.xyz, r1.x, imm32(0x00000020; f32=4.484155e-44), t5.xyzx [opcode_ext=0x80020302,0x00199983] ; t5=BUF:_WarpBoxInverseMatrices
00350: ld_structured r4.xyw, r1.x, imm32(0x00000030; f32=6.726233e-44), t5.xyxz [opcode_ext=0x80020302,0x00199983] ; t5=BUF:_WarpBoxInverseMatrices
00361: mov r5.x, r1.y
00366: mov r5.y, r2.x
00371: mov r5.z, r3.x
00376: mov r5.w, r4.x
00381: dp4 r5.x, r5.xyzw, r0.xyzw
00388: mov r6.x, r1.z
00393: mov r6.y, r2.y
00398: mov r6.z, r3.y
00403: mov r6.w, r4.y
00408: dp4 r5.y, r6.xyzw, r0.xyzw
00415: mov r4.x, r1.w
00420: mov r4.y, r2.z
00425: mov r4.z, r3.z
00430: dp4 r5.z, r4.xyzw, r0.xyzw
00437: add r1.yzw, r5[operand_ext=0x00000081].xxyz, imm32x4(0x00000000,0xbf000000,0xbf000000,0xbf000000; f32=0,-0.5,-0.5,-0.5)
00448: max r1.y, r1.z, r1.y
00455: max r1.y, r1.w, r1.y
00462: lt r1.y, r1.y, imm32(0x00000000; f32=0)
00469: if r1.y
00472: discard imm32(0xffffffff; f32=nan)
00475: break 
00476: endif 
00477: iadd r1.x, r1.x, imm32(0x00000001; f32=1.401298e-45)
00484: endloop 
00485: sample_b r0.xyzw, v1.xyxx, t6.xyzw, s3, cb0[4].x [opcode_ext=0x800000c2,0x00155543] ; cb0[4].x=_GlobalMipBias, t6=TEX:_MainTex, s3=SAMPLER:_MainTex
00499: mul r1.xyzw, r0.wxyz, cb3[2].wxyz                             ; cb3[2].wxyz=_Color
00507: sample_b r2.x, v1.xyxx, t7.xyzw, s4, cb0[4].x [opcode_ext=0x800000c2,0x00155543] ; cb0[4].x=_GlobalMipBias, t7=TEX:_ShadeTex, s4=SAMPLER:_ShadeTex
00521: mul r2.x, r2.x, imm32(0x3f000000; f32=0.5)
00528: sample_b r2.yzw, v1.xyxx, t9.wxyz, s6, cb0[4].x [opcode_ext=0x800000c2,0x00155543] ; cb0[4].x=_GlobalMipBias, t9=TEX:_SpecularMap, s6=SAMPLER:_SpecularMap
00542: mul r2.zw, r2.wwwz, cb3[9].yyyx                               ; cb3[9].yyyx=_Metallic|_Roughness
00550: max r2.zw, r2.zzzw, imm32x4(0x00000000,0x00000000,0x38800000,0x38800000; f32=0,0,6.103516e-05,6.103516e-05)
00560: mad r0.xyzw, r0.wxyz, cb3[2].wxyz, imm32x4(0xbf000000,0xbd23d70a,0xbd23d70a,0xbd23d70a; f32=-0.5,-0.04,-0.04,-0.04) ; cb3[2].wxyz=_Color
00573: lt r0.x, r0.x, imm32(0x00000000; f32=0)
00580: discard r0.x
00583: eq r0.x, cb0[25].w, imm32(0x00000000; f32=0)                  ; cb0[25].w=unity_OrthoParams
00591: add r3.xyz, v3[operand_ext=0x00000041].xyzx, cb0[21].xyzx     ; cb0[21].xyzx=_WorldSpaceCameraPos
00600: dp3 r3.w, r3.xyzx, r3.xyzx
00607: rsq r3.w, r3.w
00612: mul r3.xyz, r3.wwww, r3.xyzx
00619: movc r4.x, r0.x, r3.x, cb0[66].z                              ; cb0[66].z=unity_MatrixV[0]
00629: movc r4.y, r0.x, r3.y, cb0[67].z                              ; cb0[67].z=unity_MatrixV[1]
00639: movc r4.z, r0.x, r3.z, cb0[68].z                              ; cb0[68].z=unity_MatrixV[2]
00649: rcp r3.xy, cb0[3].xyxx                                        ; cb0[3].xyxx=_ScaledScreenParams
00655: mul r3.xy, r3.xyxx, v0.xyxx
00662: mad r3.y, r3.y, cb0[27].x, cb0[27].y                          ; cb0[27].x=_ScaleBiasRt, cb0[27].y=_ScaleBiasRt
00673: add r3.z, r3[operand_ext=0x00000041].y, imm32(0x3f800000; f32=1)
00681: dp3 r3.y, v2.xyzx, v2.xyzx
00688: rsq r3.y, r3.y
00693: mul r5.xyz, r3.yyyy, v2.xyzx
00700: dp3 r3.y, r5.xyzx, cb0[143].yzwy                              ; cb0[143].yzwy=_PrismSelfShadowLightDirection
00708: add r3.w, r3[operand_ext=0x00000041].y, imm32(0x3f8ccccd; f32=1.1)
00716: mul r6.xyz, r3.wwww, r5.xyzx
00723: mul r6.xyz, r6.xyzx, cb0[143].xxxx                            ; cb0[143].xxxx=_PrismGlobalSelfShadowReceiverNormalBias
00731: mad r6.xyz, r6.xyzx, imm32x4(0x40000000,0x40000000,0x40000000,0x00000000; f32=2,2,2,0), v3.xyzx
00743: mul r7.xyz, r3.wwww, cb0[143].yzwy                            ; cb0[143].yzwy=_PrismSelfShadowLightDirection
00751: mad r6.xyz, r7.xyzx, cb0[142].wwww, r6.xyzx                   ; cb0[142].wwww=_PrismGlobalSelfShadowReceiverDepthBias
00761: mul r7.xyz, r6.yyyy, cb0[137].xyzx                            ; cb0[137].xyzx=_PrismSelfShadowWorldToClip[1]
00769: mad r6.xyw, cb0[136].xyxz, r6.xxxx, r7.xyxz                   ; cb0[136].xyxz=_PrismSelfShadowWorldToClip[0]
00779: mad r6.xyz, cb0[138].xyzx, r6.zzzz, r6.xywx                   ; cb0[138].xyzx=_PrismSelfShadowWorldToClip[2]
00789: add r6.xyz, r6.xyzx, cb0[139].xyzx                            ; cb0[139].xyzx=_PrismSelfShadowWorldToClip[3]
00797: mad r7.xy, r6.xyxx, imm32x4(0x3f000000,0x3f000000,0x00000000,0x00000000; f32=0.5,0.5,0,0), imm32x4(0x3f000000,0x3f000000,0x00000000,0x00000000; f32=0.5,0.5,0,0)
00812: lt r3.w, imm32(0x00000000; f32=0), cb0[141].x                 ; cb0[141].x=_PrismSelfShadowSoftShadowParam
00820: if r3.w
00823: eq r3.w, cb0[141].x, imm32(0x3f800000; f32=1)                 ; cb0[141].x=_PrismSelfShadowSoftShadowParam
00831: if r3.w
00834: add r7.z, r7[operand_ext=0x00000041].y, imm32(0x3f800000; f32=1)
00842: mad r6.xy, cb0[140][operand_ext=0x00000041].xxxx, imm32x4(0x3f000000,0x3f000000,0x00000000,0x00000000; f32=0.5,0.5,0,0), r7.xzxx ; cb0[140].x=_PrismSelfShadowParam
00856: sample_c_lz r8.x, r6.xyxx, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
00869: mad r9.xyzw, cb0[140].xxxx, imm32x4(0xbf000000,0x3f000000,0x3f000000,0x3f000000; f32=-0.5,0.5,0.5,0.5), r7.xzxz ; cb0[140].xxxx=_PrismSelfShadowParam
00882: sample_c_lz r8.y, r9.xyxx, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
00895: sample_c_lz r8.z, r9.zwzz, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
00908: mad r6.xy, cb0[140].xxxx, imm32x4(0x3f000000,0xbf000000,0x00000000,0x00000000; f32=0.5,-0.5,0,0), r7.xzxx ; cb0[140].xxxx=_PrismSelfShadowParam
00921: sample_c_lz r8.w, r6.xyxx, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
00934: dp4 r3.w, r8.xyzw, imm32x4(0x3e800000,0x3e800000,0x3e800000,0x3e800000; f32=0.25,0.25,0.25,0.25)
00944: else 
00945: eq r4.w, cb0[141].x, imm32(0x40000000; f32=2)                 ; cb0[141].x=_PrismSelfShadowSoftShadowParam
00953: if r4.w
00956: add r7.w, r7[operand_ext=0x00000041].y, imm32(0x3f800000; f32=1)
00964: mad r6.xy, r7.xwxx, cb0[140].zwzz, imm32x4(0x3f000000,0x3f000000,0x00000000,0x00000000; f32=0.5,0.5,0,0) ; cb0[140].zwzz=_PrismSelfShadowParam
00977: round_ni r6.xy, r6.xyxx
00982: mad r7.zw, r7.xxxw, cb0[140].zzzw, r6[operand_ext=0x00000041].xxxy ; cb0[140].zzzw=_PrismSelfShadowParam
00993: add r8.xyzw, r7.zzww, imm32x4(0x3f000000,0x3f800000,0x3f000000,0x3f800000; f32=0.5,1,0.5,1)
01003: mul r9.xyzw, r8.xxzz, r8.xxzz
01010: mul r8.xz, r9.yywy, imm32x4(0x3da3d70a,0x00000000,0x3da3d70a,0x00000000; f32=0.08,0,0.08,0)
01020: mad r9.xy, r9.xzxx, imm32x4(0x3f000000,0x3f000000,0x00000000,0x00000000; f32=0.5,0.5,0,0), r7[operand_ext=0x00000041].zwzz
01033: add r9.zw, r7[operand_ext=0x00000041].zzzw, imm32x4(0x00000000,0x00000000,0x3f800000,0x3f800000; f32=0,0,1,1)
01044: min r10.xy, r7.zwzz, imm32x4(0x00000000,0x00000000,0x00000000,0x00000000; f32=0,0,0,0)
01054: mad r10.xy, r10[operand_ext=0x00000041].xyxx, r10.xyxx, r9.zwzz
01064: max r7.zw, r7.zzzw, imm32x4(0x00000000,0x00000000,0x00000000,0x00000000; f32=0,0,0,0)
01074: mad r7.zw, r7[operand_ext=0x00000041].zzzw, r7.zzzw, r8.yyyw
01084: add r10.xy, r10.xyxx, imm32x4(0x3f800000,0x3f800000,0x00000000,0x00000000; f32=1,1,0,0)
01094: add r7.zw, r7.zzzw, imm32x4(0x00000000,0x00000000,0x3f800000,0x3f800000; f32=0,0,1,1)
01104: mul r11.xy, r9.xyxx, imm32x4(0x3e23d70a,0x3e23d70a,0x00000000,0x00000000; f32=0.16,0.16,0,0)
01114: mul r9.xy, r9.zwzz, imm32x4(0x3e23d70a,0x3e23d70a,0x00000000,0x00000000; f32=0.16,0.16,0,0)
01124: mul r10.xy, r10.xyxx, imm32x4(0x3e23d70a,0x3e23d70a,0x00000000,0x00000000; f32=0.16,0.16,0,0)
01134: mul r12.xy, r7.zwzz, imm32x4(0x3e23d70a,0x3e23d70a,0x00000000,0x00000000; f32=0.16,0.16,0,0)
01144: mul r7.zw, r8.yyyw, imm32x4(0x00000000,0x00000000,0x3e23d70a,0x3e23d70a; f32=0,0,0.16,0.16)
01154: mov r11.z, r10.x
01159: mov r11.w, r7.z
01164: mov r9.z, r12.x
01169: mov r9.w, r8.x
01174: add r13.xyzw, r9.zwxz, r11.zwxz
01181: mov r10.z, r11.y
01186: mov r10.w, r7.w
01191: mov r12.z, r9.y
01196: mov r12.w, r8.z
01201: add r8.xyz, r10.zywz, r12.zywz
01208: div r9.xyz, r9.xzwx, r13.zwyz
01215: add r9.xyz, r9.xyzx, imm32x4(0xc0200000,0xbf000000,0x3fc00000,0x00000000; f32=-2.5,-0.5,1.5,0)
01225: div r10.xyz, r12.zywz, r8.xyzx
01232: add r10.xyz, r10.xyzx, imm32x4(0xc0200000,0xbf000000,0x3fc00000,0x00000000; f32=-2.5,-0.5,1.5,0)
01242: mul r9.xyz, r9.yxzy, cb0[140].xxxx                            ; cb0[140].xxxx=_PrismSelfShadowParam
01250: mul r10.xyz, r10.xyzx, cb0[140].yyyy                          ; cb0[140].yyyy=_PrismSelfShadowParam
01258: mov r9.w, r10.x
01263: mad r11.xyzw, r6.xyxy, cb0[140].xyxy, r9.ywxw                 ; cb0[140].xyxy=_PrismSelfShadowParam
01273: mad r7.zw, r6.xxxy, cb0[140].xxxy, r9.zzzw                    ; cb0[140].xxxy=_PrismSelfShadowParam
01283: mov r10.w, r9.y
01288: mov r9.yw, r10.yyyz
01293: mad r12.xyzw, r6.xyxy, cb0[140].xyxy, r9.xyzy                 ; cb0[140].xyxy=_PrismSelfShadowParam
01303: mad r10.xyzw, r6.xyxy, cb0[140].xyxy, r10.wywz                ; cb0[140].xyxy=_PrismSelfShadowParam
01313: mad r9.xyzw, r6.xyxy, cb0[140].xyxy, r9.xwzw                  ; cb0[140].xyxy=_PrismSelfShadowParam
01323: mul r14.xyzw, r8.xxxy, r13.zwyz
01330: mul r15.xyzw, r8.yyzz, r13.xyzw
01337: mul r4.w, r8.z, r13.y
01344: sample_c_lz r6.x, r11.xyxx, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
01357: sample_c_lz r6.y, r11.zwzz, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
01370: mul r6.y, r6.y, r14.y
01377: mad r6.x, r14.x, r6.x, r6.y
01386: sample_c_lz r6.y, r7.zwzz, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
01399: mad r6.x, r14.z, r6.y, r6.x
01408: sample_c_lz r6.y, r10.xyxx, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
01421: mad r6.x, r14.w, r6.y, r6.x
01430: sample_c_lz r6.y, r12.xyxx, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
01443: mad r6.x, r15.x, r6.y, r6.x
01452: sample_c_lz r6.y, r12.zwzz, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
01465: mad r6.x, r15.y, r6.y, r6.x
01474: sample_c_lz r6.y, r10.zwzz, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
01487: mad r6.x, r15.z, r6.y, r6.x
01496: sample_c_lz r6.y, r9.xyxx, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
01509: mad r6.x, r15.w, r6.y, r6.x
01518: sample_c_lz r6.y, r9.zwzz, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
01531: mad r3.w, r4.w, r6.y, r6.x
01540: else 
01541: mad r6.xy, r7.xyxx, imm32x4(0x3f800000,0xbf800000,0x00000000,0x00000000; f32=1,-1,0,0), imm32x4(0x00000000,0x3f800000,0x00000000,0x00000000; f32=0,1,0,0)
01556: mad r7.zw, r6.xxxy, cb0[140].zzzw, imm32x4(0x00000000,0x00000000,0x3f000000,0x3f000000; f32=0,0,0.5,0.5) ; cb0[140].zzzw=_PrismSelfShadowParam
01569: round_ni r7.zw, r7.zzzw
01574: mad r6.xy, r6.xyxx, cb0[140].zwzz, r7[operand_ext=0x00000041].zwzz ; cb0[140].zwzz=_PrismSelfShadowParam
01585: add r8.xyzw, r6.xxyy, imm32x4(0x3f000000,0x3f800000,0x3f000000,0x3f800000; f32=0.5,1,0.5,1)
01595: mul r9.xyzw, r8.xxzz, r8.xxzz
01602: mul r10.yw, r9.yyyw, imm32x4(0x00000000,0x3d272eae,0x00000000,0x3d272eae; f32=0,0.040816,0,0.040816)
01612: mad r8.xz, r9.xxzx, imm32x4(0x3f000000,0x00000000,0x3f000000,0x00000000; f32=0.5,0,0.5,0), r6[operand_ext=0x00000041].xxyx
01625: add r9.xy, r6[operand_ext=0x00000041].xyxx, imm32x4(0x3f800000,0x3f800000,0x00000000,0x00000000; f32=1,1,0,0)
01636: min r9.zw, r6.xxxy, imm32x4(0x00000000,0x00000000,0x00000000,0x00000000; f32=0,0,0,0)
01646: mad r9.xy, r9[operand_ext=0x00000041].zwzz, r9.zwzz, r9.xyxx
01656: max r9.zw, r6.xxxy, imm32x4(0x00000000,0x00000000,0x00000000,0x00000000; f32=0,0,0,0)
01666: mad r8.yw, r9[operand_ext=0x00000041].zzzw, r9.zzzw, r8.yyyw
01676: add r9.xy, r9.xyxx, imm32x4(0x40000000,0x40000000,0x00000000,0x00000000; f32=2,2,0,0)
01686: add r8.yw, r8.yyyw, imm32x4(0x00000000,0x40000000,0x00000000,0x40000000; f32=0,2,0,2)
01696: mul r11.z, r8.y, imm32(0x3da72eae; f32=0.081632)
01703: mul r12.xyz, r8.zxwz, imm32x4(0x3da72eae,0x3da72eae,0x3da72eae,0x00000000; f32=0.081632,0.081632,0.081632,0)
01713: mul r8.xy, r9.xyxx, imm32x4(0x3da72eae,0x3da72eae,0x00000000,0x00000000; f32=0.081632,0.081632,0,0)
01723: mov r11.x, r12.y
01728: mad r11.yw, r6.xxxx, imm32x4(0x00000000,0xbda72eae,0x00000000,0x3da72eae; f32=0,-0.081632,0,0.081632), imm32x4(0x00000000,0x3e272eae,0x00000000,0x3da72eae; f32=0,0.163264,0,0.081632)
01743: mad r9.xz, r6.xxxx, imm32x4(0xbda72eae,0x00000000,0x3da72eae,0x00000000; f32=-0.081632,0,0.081632,0), imm32x4(0x3da72eae,0x00000000,0x3e272eae,0x00000000; f32=0.081632,0,0.163264,0)
01758: mov r9.y, r8.x
01763: mov r9.w, r10.y
01768: add r11.xyzw, r9.xyzw, r11.xyzw
01775: mad r12.yw, r6.yyyy, imm32x4(0x00000000,0xbda72eae,0x00000000,0x3da72eae; f32=0,-0.081632,0,0.081632), imm32x4(0x00000000,0x3e272eae,0x00000000,0x3da72eae; f32=0,0.163264,0,0.081632)
01790: mad r10.xz, r6.yyyy, imm32x4(0xbda72eae,0x00000000,0x3da72eae,0x00000000; f32=-0.081632,0,0.081632,0), imm32x4(0x3da72eae,0x00000000,0x3e272eae,0x00000000; f32=0.081632,0,0.163264,0)
01805: mov r10.y, r8.y
01810: add r8.xyzw, r10.xyzw, r12.xyzw
01817: div r9.xyzw, r9.xyzw, r11.xyzw
01824: add r9.xyzw, r9.xyzw, imm32x4(0xc0600000,0xbfc00000,0x3f000000,0x40200000; f32=-3.5,-1.5,0.5,2.5)
01834: div r10.xyzw, r10.xyzw, r8.xyzw
01841: add r10.xyzw, r10.xyzw, imm32x4(0xc0600000,0xbfc00000,0x3f000000,0x40200000; f32=-3.5,-1.5,0.5,2.5)
01851: mul r9.xyzw, r9.wxyz, cb0[140].xxxx                           ; cb0[140].xxxx=_PrismSelfShadowParam
01859: mul r10.xyzw, r10.xwyz, cb0[140].yyyy                         ; cb0[140].yyyy=_PrismSelfShadowParam
01867: mov r12.xzw, r9.yyzw
01872: mov r12.y, r10.x
01877: mad r13.xyzw, r7.zwzw, cb0[140].xyxy, r12.xyzy                ; cb0[140].xyxy=_PrismSelfShadowParam
01887: mad r6.xy, r7.zwzz, cb0[140].xyxx, r12.wyww                   ; cb0[140].xyxx=_PrismSelfShadowParam
01897: mov r9.y, r12.y
01902: mov r12.y, r10.z
01907: mad r14.xyzw, r7.zwzw, cb0[140].xyxy, r12.xyzy                ; cb0[140].xyxy=_PrismSelfShadowParam
01917: mad r15.xy, r7.zwzz, cb0[140].xyxx, r12.wyww                  ; cb0[140].xyxx=_PrismSelfShadowParam
01927: mov r9.z, r12.y
01932: mad r16.xyzw, r7.zwzw, cb0[140].xyxy, r9.xyxz                 ; cb0[140].xyxy=_PrismSelfShadowParam
01942: mov r12.y, r10.w
01947: mad r17.xyzw, r7.zwzw, cb0[140].xyxy, r12.xyzy                ; cb0[140].xyxy=_PrismSelfShadowParam
01957: mad r9.yz, r7.zzwz, cb0[140].xxyx, r12.wwyw                   ; cb0[140].xxyx=_PrismSelfShadowParam
01967: mov r9.w, r12.y
01972: mad r15.zw, r7.zzzw, cb0[140].xxxy, r9.xxxw                   ; cb0[140].xxxy=_PrismSelfShadowParam
01982: mov r10.xzw, r12.xxzw
01987: mad r12.xyzw, r7.zwzw, cb0[140].xyxy, r10.xyzy                ; cb0[140].xyxy=_PrismSelfShadowParam
01997: mad r10.zw, r7.zzzw, cb0[140].xxxy, r10.wwwy                  ; cb0[140].xxxy=_PrismSelfShadowParam
02007: mov r10.x, r9.x
02012: mad r7.zw, r7.zzzw, cb0[140].xxxy, r10.xxxy                   ; cb0[140].xxxy=_PrismSelfShadowParam
02022: mul r18.xyzw, r8.xxxx, r11.xyzw
02029: mul r19.xyzw, r8.yyyy, r11.xyzw
02036: mul r20.xyzw, r8.zzzz, r11.xyzw
02043: mul r8.xyzw, r8.wwww, r11.xyzw
02050: sample_c_lz r4.w, r13.xyxx, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02063: sample_c_lz r6.w, r13.zwzz, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02076: mul r6.w, r6.w, r18.y
02083: mad r4.w, r18.x, r4.w, r6.w
02092: sample_c_lz r6.x, r6.xyxx, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02105: mad r4.w, r18.z, r6.x, r4.w
02114: sample_c_lz r6.x, r16.xyxx, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02127: mad r4.w, r18.w, r6.x, r4.w
02136: sample_c_lz r6.x, r14.xyxx, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02149: mad r4.w, r19.x, r6.x, r4.w
02158: sample_c_lz r6.x, r14.zwzz, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02171: mad r4.w, r19.y, r6.x, r4.w
02180: sample_c_lz r6.x, r15.xyxx, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02193: mad r4.w, r19.z, r6.x, r4.w
02202: sample_c_lz r6.x, r16.zwzz, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02215: mad r4.w, r19.w, r6.x, r4.w
02224: sample_c_lz r6.x, r17.xyxx, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02237: mad r4.w, r20.x, r6.x, r4.w
02246: sample_c_lz r6.x, r17.zwzz, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02259: mad r4.w, r20.y, r6.x, r4.w
02268: sample_c_lz r6.x, r9.yzyy, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02281: mad r4.w, r20.z, r6.x, r4.w
02290: sample_c_lz r6.x, r15.zwzz, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02303: mad r4.w, r20.w, r6.x, r4.w
02312: sample_c_lz r6.x, r12.xyxx, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02325: mad r4.w, r8.x, r6.x, r4.w
02334: sample_c_lz r6.x, r12.zwzz, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02347: mad r4.w, r8.y, r6.x, r4.w
02356: sample_c_lz r6.x, r10.zwzz, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02369: mad r4.w, r8.z, r6.x, r4.w
02378: sample_c_lz r6.x, r7.zwzz, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02391: mad r3.w, r8.w, r6.x, r4.w
02400: endif 
02401: endif 
02402: mul r3.w, r3.w, imm32(0x3fb00000; f32=1.375)
02409: ne r4.w, imm32x4(0x00000000,0x00000000,0x00000000,0x00000000; f32=0,0,0,0), cb0[141].y ; cb0[141].y=_PrismSelfShadowSoftShadowParam
02420: add r6.x, cb0[141][operand_ext=0x00000041].z, imm32(0x3f000000; f32=0.5) ; cb0[141].x=_PrismSelfShadowSoftShadowParam
02429: add r6.y, cb0[141].z, imm32(0x3f000000; f32=0.5)              ; cb0[141].z=_PrismSelfShadowSoftShadowParam
02437: add r6.y, r6[operand_ext=0x00000041].x, r6.y
02445: add r6.x, r3.w, r6[operand_ext=0x00000041].x
02453: div r6.y, imm32x4(0x3f800000,0x3f800000,0x3f800000,0x3f800000; f32=1,1,1,1), r6.y
02463: mul r6.x, r6.y, r6.x
02470: mad r6.y, r6.x, imm32(0xc0000000; f32=-2), imm32(0x40400000; f32=3)
02479: mul r6.x, r6.x, r6.x
02486: mul r6.x, r6.x, r6.y
02493: movc r3.w, r4.w, r6.x, r3.w
02502: else 
02503: mad r6.xy, r7.xyxx, imm32x4(0x3f800000,0xbf800000,0x00000000,0x00000000; f32=1,-1,0,0), imm32x4(0x00000000,0x3f800000,0x00000000,0x00000000; f32=0,1,0,0)
02518: sample_c_lz r3.w, r6.xyxx, t2.xxxx, s2, r6.z [opcode_ext=0x800000c2,0x00155543] ; t2=TEX:_PrismCharSelfShadowMapRT, s2=SAMPLER:_PrismCharSelfShadowMapRT
02531: endif 
02532: mad r4.w, cb0[24].z, v0.z, cb0[24].w                          ; cb0[24].z=_ZBufferParams, cb0[24].w=_ZBufferParams
02543: div r4.w, imm32x4(0x3f800000,0x3f800000,0x3f800000,0x3f800000; f32=1,1,1,1), r4.w
02553: add r6.x, v0[operand_ext=0x00000041].z, imm32(0x3f800000; f32=1)
02561: add r6.y, cb0[22][operand_ext=0x00000041].y, cb0[22].z        ; cb0[22].x=_ProjectionParams, cb0[22].z=_ProjectionParams
02571: mad r6.x, r6.x, r6.y, cb0[22].y                               ; cb0[22].y=_ProjectionParams
02581: movc r0.x, r0.x, r4.w, r6.x
02590: add r4.w, cb0[142].x, imm32(0xbf800000; f32=-1)               ; cb0[142].x=_PrismSelfShadowRange
02598: add r0.x, r0[operand_ext=0x00000081].x, r4[operand_ext=0x00000041].w
02607: add r4.w, r3[operand_ext=0x00000041].w, imm32(0x3f800000; f32=1)
02615: mad r0.x, r0.x, r4.w, r3.w
02624: ne r3.w, imm32x4(0x00000000,0x00000000,0x00000000,0x00000000; f32=0,0,0,0), cb0[144].x ; cb0[144].x=_PrismSelfShadowUseNdotLFix
02635: dp3 r4.w, v2.xyzx, cb0[143].yzwy                              ; cb0[143].yzwy=_PrismSelfShadowLightDirection
02643: add r4.w, r4.w, imm32(0xbdcccccd; f32=-0.1)
02650: mul r4.w, r4.w, imm32(0x41200000; f32=10)
02657: mad r6.x, r4.w, imm32(0xc0000000; f32=-2), imm32(0x40400000; f32=3)
02666: mul r4.w, r4.w, r4.w
02673: mul r4.w, r4.w, r6.x
02680: movc r3.w, r3.w, r4.w, imm32(0x3f800000; f32=1)
02689: mad r0.x, r0.x, r3.w, imm32(0xbf800000; f32=-1)
02698: mad r0.x, cb3[10].w, r0.x, imm32(0x3f800000; f32=1)           ; cb3[10].w=_ShadeOn
02708: mad r1.yzw, r2.zzzz, r1[operand_ext=0x00000041].yyzw, r1.yyzw
02718: mad r0.yzw, r2.zzzz, r0.yyzw, imm32x4(0x00000000,0x3d23d70a,0x3d23d70a,0x3d23d70a; f32=0,0.04,0.04,0.04)
02730: mul r2.z, r2.w, r2.w
02737: mul r3.w, r2.z, r2.z
02744: dp3 r4.w, r5.xyzx, cb0[5].xyzx                                ; cb0[5].xyzx=_MainLightPosition
02752: ne r6.x, imm32x4(0x00000000,0x00000000,0x00000000,0x00000000; f32=0,0,0,0), cb3[10].w ; cb3[10].w=_ShadeOn
02763: mad r4.w, r4.w, r2.x, r2.x
02772: movc r2.x, r6.x, r4.w, r2.x
02781: mad r4.w, cb0[313][operand_ext=0x00000041].z, imm32(0x3f000000; f32=0.5), cb0[313].y ; cb0[313].x=_WarpCubeCount, cb0[313].y=_DiffuseBorder
02793: mad r6.x, cb0[313].z, imm32(0x3f000000; f32=0.5), cb0[313].y  ; cb0[313].z=_DiffuseBlur, cb0[313].y=_DiffuseBorder
02804: mad r2.x, r2.x, r0.x, r4[operand_ext=0x00000041].w
02814: add r4.w, r4[operand_ext=0x00000041].w, r6.x
02822: max r4.w, r4.w, imm32(0x3c23d70a; f32=0.01)
02829: div r2.x, r2.x, r4.w
02836: add r6.xyz, cb3[4][operand_ext=0x00000041].xyzx, cb3[5].xyzx  ; cb3[4].x=_DarkColor, cb3[5].xyzx=_BrightColor
02846: mad r6.xyz, r2.xxxx, r6.xyzx, cb3[4].xyzx                     ; cb3[4].xyzx=_DarkColor
02856: mad r2.x, cb3[6][operand_ext=0x00000041].y, imm32(0x3f000000; f32=0.5), imm32(0x3f800000; f32=1) ; cb3[6].x=UnityPerMaterial[6]
02867: mad r6.xyz, r6.xyzx, cb3[6].yyyy, r2.xxxx                     ; cb3[6].yyyy=_ShadeEffect
02877: mul r2.x, r2.y, r0.x
02884: add r7.xyz, r4.xyzx, cb0[143].yzwy                            ; cb0[143].yzwy=_PrismSelfShadowLightDirection
02892: dp3 r4.w, r7.xyzx, r7.xyzx
02899: max r4.w, r4.w, imm32(0x00800000; f32=1.175494e-38)
02906: rsq r4.w, r4.w
02911: mul r7.xyz, r4.wwww, r7.xyzx
02918: mov r3.y, r3.y
02923: dp3 r4.w, r5.xyzx, r7.xyzx
02930: dp3 r6.w, cb0[143].yzwy, r7.xyzx                              ; cb0[143].yzwy=_PrismSelfShadowLightDirection
02938: mul r2.x, r2.x, r3.y
02945: mul r7.xyz, r2.xxxx, cb3[10].xyzx                             ; cb3[10].xyzx=_SpecularColor
02953: mul r2.x, r4.w, r4.w
02960: mad r3.y, r2.z, r2.z, imm32(0xbf800000; f32=-1)
02969: mad r2.x, r2.x, r3.y, imm32(0x3f800000; f32=1)
02978: mul r2.x, r2.x, r2.x
02985: mul r2.xz, r2.xxzx, imm32x4(0x40490fdb,0x00000000,0x3f000000,0x00000000; f32=3.141593,0,0.5,0)
02995: max r2.x, r2.x, imm32(0x33800000; f32=5.960464e-08)
03002: div r2.x, r3.w, r2.x
03009: add r8.xyz, r0[operand_ext=0x00000041].yzwy, imm32x4(0x3f800000,0x3f800000,0x3f800000,0x00000000; f32=1,1,1,0)
03020: add r3.y, r6[operand_ext=0x00000041].w, imm32(0x3f800000; f32=1)
03028: mul r3.w, r3.y, r3.y
03035: mul r3.w, r3.w, r3.w
03042: mul r3.y, r3.w, r3.y
03049: mad r9.xyz, r8.xyzx, r3.yyyy, r0.yzwy
03058: mul r3.y, r2.z, r2.z
03065: mad r2.z, r2[operand_ext=0x00000041].z, r2.z, imm32(0x3f800000; f32=1)
03075: mul r3.w, r6.w, r6.w
03082: mad r2.z, r3.w, r2.z, r3.y
03091: rcp r2.z, r2.z
03096: mul r9.xyz, r2.xxxx, r9.xyzx
03103: mul r9.xyz, r2.zzzz, r9.xyzx
03110: sqrt r9.xyz, r9.xyzx
03115: mul r7.xyz, r7.xyzx, r9.xyzx
03122: mad r6.xyz, r1.yzwy, r6.xyzx, r7.xyzx
03131: mov r5.w, imm32(0x3f800000; f32=1)
03136: dp4 r7.x, cb2[25].xyzw, r5.xyzw                               ; cb2[25].xyzw=unity_SHAr
03144: dp4 r7.y, cb2[26].xyzw, r5.xyzw                               ; cb2[26].xyzw=unity_SHAg
03152: dp4 r7.z, cb2[27].xyzw, r5.xyzw                               ; cb2[27].xyzw=unity_SHAb
03160: mul r9.xyzw, r5.yzzx, r5.xyzz
03167: dp4 r10.x, cb2[28].xyzw, r9.xyzw                              ; cb2[28].xyzw=unity_SHBr
03175: dp4 r10.y, cb2[29].xyzw, r9.xyzw                              ; cb2[29].xyzw=unity_SHBg
03183: dp4 r10.z, cb2[30].xyzw, r9.xyzw                              ; cb2[30].xyzw=unity_SHBb
03191: mul r2.x, r5.y, r5.y
03198: mad r2.x, r5.x, r5.x, r2[operand_ext=0x00000041].x
03208: mad r9.xyz, cb2[31].xyzx, r2.xxxx, r10.xyzx                   ; cb2[31].xyzx=unity_SHC
03218: add r7.xyz, r7.xyzx, r9.xyzx
03225: ge r9.xyz, imm32x4(0x3b4d2e1c,0x3b4d2e1c,0x3b4d2e1c,0x00000000; f32=0.0031308,0.0031308,0.0031308,0), r7.xyzx
03235: mul r10.xyz, r7.xyzx, imm32x4(0x414ec578,0x414ec578,0x414ec578,0x00000000; f32=12.92321,12.92321,12.92321,0)
03245: log r7.xyz, r7[operand_ext=0x00000081].xyzx
03251: mul r7.xyz, r7.xyzx, imm32x4(0x3ed55555,0x3ed55555,0x3ed55555,0x00000000; f32=0.4166667,0.4166667,0.4166667,0)
03261: exp r7.xyz, r7.xyzx
03266: mad r7.xyz, r7.xyzx, imm32x4(0x3f870a3d,0x3f870a3d,0x3f870a3d,0x00000000; f32=1.055,1.055,1.055,0), imm32x4(0xbd6147ae,0xbd6147ae,0xbd6147ae,0x00000000; f32=-0.055,-0.055,-0.055,0)
03281: movc r7.xyz, r9.xyzx, r10.xyzx, r7.xyzx
03290: dp3 r2.x, r4[operand_ext=0x00000041].xyzx, r5.xyzx
03298: add r2.x, r2.x, r2.x
03305: mad r9.xyz, r5.xyzx, r2[operand_ext=0x00000041].xxxx, r4[operand_ext=0x00000041].xyzx
03316: mad r2.x, r2[operand_ext=0x00000041].w, imm32(0x3f333333; f32=0.7), imm32(0x3fd9999a; f32=1.7)
03326: mul r2.x, r2.x, r2.w
03333: mul r2.x, r2.x, imm32(0x40c00000; f32=6)
03340: sample_l r9.xyzw, r9.xyzx, t0.xyzw, s1, r2.x [opcode_ext=0x80000182,0x00155543] ; t0=BUF:(type=4), s1=SAMPLER:unity_SpecCube0
03353: add r2.x, r9.w, imm32(0xbf800000; f32=-1)
03360: mad r2.x, cb2[15].w, r2.x, imm32(0x3f800000; f32=1)           ; cb2[15].w=unity_SpecCube0_HDR
03370: max r2.x, r2.x, imm32(0x00000000; f32=0)
03377: log r2.x, r2.x
03382: mul r2.x, r2.x, cb2[15].y                                     ; cb2[15].y=unity_SpecCube0_HDR
03390: exp r2.x, r2.x
03395: mul r2.x, r2.x, cb2[15].x                                     ; cb2[15].x=unity_SpecCube0_HDR
03403: mul r2.xzw, r9.xxyz, r2.xxxx
03410: dp3 r3.y, r5.xyzx, r4.xyzx
03417: min r3.y, r3[operand_ext=0x00000081].y, imm32(0x3f800000; f32=1)
03425: add r3.y, r3[operand_ext=0x00000041].y, imm32(0x3f800000; f32=1)
03433: mul r3.w, r3.y, r3.y
03440: mul r3.w, r3.w, r3.w
03447: mul r3.y, r3.w, r3.y
03454: mad r0.yzw, r8.xxyz, r3.yyyy, r0.yyzw
03463: mul r0.yzw, r2.xxzw, r0.yyzw
03470: mad r0.yzw, r1.yyzw, r7.xxyz, r0.yyzw
03479: mad r0.yzw, r0.yyzw, r2.yyyy, r6.xxyz
03488: sample_b r1.yz, v1.xyxx, t10.zxyw, s7, cb0[4].x [opcode_ext=0x800000c2,0x00155543] ; cb0[4].x=_GlobalMipBias, t10=TEX:_RimEffectTex, s7=SAMPLER:_RimEffectTex
03502: add r1.z, r1[operand_ext=0x00000041].z, r1.y
03510: max r1.w, r1.y, imm32(0x3a000000; f32=0.0004882812)
03517: div r1.z, r1.z, r1.w
03524: mov r1.w, cb3[11].x                                           ; cb3[11].x=_CharacterIndex
03530: add r1.w, imm32(0xbf3851ec; f32=-0.72), cb0[145+(r1.w)].x
03540: mul r1.w, r1.w, imm32(0x40f62763; f32=7.692308)
03547: mad r2.x, r1.w, imm32(0xc0000000; f32=-2), imm32(0x40400000; f32=3)
03556: mul r1.w, r1.w, r1.w
03563: mad r1.w, r2.x, r1.w, imm32(0xbf800000; f32=-1)
03572: mad r1.z, r1.z, r1.w, imm32(0x3f800000; f32=1)
03581: mul r2.xy, r5.yyyy, cb0[67].xyxx                              ; cb0[67].xyxx=unity_MatrixV[1]
03589: mad r2.xy, cb0[66].xyxx, r5.xxxx, r2.xyxx                     ; cb0[66].xyxx=unity_MatrixV[0]
03599: mad r2.xy, cb0[68].xyxx, r5.zzzz, r2.xyxx                     ; cb0[68].xyxx=unity_MatrixV[2]
03609: dp3 r1.w, r5.xyzx, cb0[314].yzwy                              ; cb0[314].yzwy=_RimLightDirection
03617: max r1.w, r1.w, imm32(0x00000000; f32=0)
03624: mul r2.xy, r2.xyxx, cb0[317].xxxx                             ; cb0[317].xxxx=_RimWidth
03632: mad r2.xy, r2.xyxx, imm32x4(0x3a83126f,0x3a83126f,0x00000000,0x00000000; f32=0.001,0.001,0,0), r3.xzxx
03644: sample_b r2.x, r2.xyxx, t1.xyzw, s0, cb0[4].x [opcode_ext=0x800000c2,0x00155543] ; cb0[4].x=_GlobalMipBias, t1=TEX:_CameraDepthTexture
03658: mad r2.x, cb0[24].z, r2.x, cb0[24].w                          ; cb0[24].z=_ZBufferParams, cb0[24].w=_ZBufferParams
03669: div r2.x, imm32x4(0x3f800000,0x3f800000,0x3f800000,0x3f800000; f32=1,1,1,1), r2.x
03679: add r2.x, r2.x, v0[operand_ext=0x00000041].w
03687: mul r2.y, cb0[317].y, imm32(0x3c23d70a; f32=0.01)             ; cb0[317].y=_RimSpread
03695: max r2.y, r2.y, imm32(0x3a000000; f32=0.0004882812)
03702: div r2.x, r2.x, r2.y
03709: mad r2.y, cb0[317][operand_ext=0x00000041].w, imm32(0x3f000000; f32=0.5), cb0[315].x ; cb0[317].x=_RimWidth, cb0[315].x=_RimFeather
03721: mad r2.z, cb0[317].w, imm32(0x3f000000; f32=0.5), cb0[315].x  ; cb0[317].w=_RimBlur, cb0[315].x=_RimFeather
03732: add r2.x, r2[operand_ext=0x00000041].y, r2.x
03740: add r2.y, r2[operand_ext=0x00000041].y, r2.z
03748: max r2.y, r2.y, imm32(0x3c23d70a; f32=0.01)
03755: div r2.x, r2.x, r2.y
03762: mad r1.w, r2.x, r1.w, r2[operand_ext=0x00000041].x
03772: mad r1.w, cb0[315].y, r1.w, r2.x                              ; cb0[315].y=_RimDiffuseRate
03782: mul r2.xyz, r1.wwww, cb0[316].xyzx                            ; cb0[316].xyzx=_RimColor
03790: mul r2.xyz, r1.yyyy, r2.xyzx
03797: mul r1.yzw, r1.zzzz, r2.xxyz
03804: mul r2.xyz, r0.xxxx, r1.yzwy
03811: mad r0.xyz, r1.yzwy, r0.xxxx, r0.yzwy
03820: ld_structured r1.yzw, cb3[11].x, imm32(0x00000000; f32=0), t3.xxyz [opcode_ext=0x80008302,0x00199983] ; cb3[11].x=_CharacterIndex, t3=BUF:_PersonalLightBuffer
03832: add r1.yzw, r1.yyzw, imm32x4(0x00000000,0xbf000000,0xbf000000,0xbf000000; f32=0,-0.5,-0.5,-0.5)
03842: mad r1.yzw, r1.yyzw, imm32x4(0x00000000,0x40000000,0x40000000,0x40000000; f32=0,2,2,2), cb0[132].xxyz ; cb0[132].xxyz=_SaturateLightColorAmbientSky
03855: mad r3.xyz, r0.xyzx, r1.yzwy, r0[operand_ext=0x00000041].xyzx
03865: mad r0.xyz, cb3[6].wwww, r3.xyzx, r0.xyzx                     ; cb3[6].wwww=_LightInfluence
03875: sample_b r3.xyzw, v1.xyxx, t8.xyzw, s5, cb0[4].x [opcode_ext=0x800000c2,0x00155543] ; cb0[4].x=_GlobalMipBias, t8=TEX:_EmissionMap, s5=SAMPLER:_EmissionMap
03889: ne r0.w, imm32x4(0x00000000,0x00000000,0x00000000,0x00000000; f32=0,0,0,0), cb3[8].w ; cb3[8].w=_GlowInDarkness
03900: dp3 r1.y, r1.yzwy, imm32x4(0x3e59c6ed,0x3f371437,0x3d93d07d,0x00000000; f32=0.2126729,0.7151522,0.072175,0)
03910: add r1.y, r1.y, imm32(0xbf800000; f32=-1)
03917: mov r1.y, r1[operand_ext=0x00000041].y
03923: mad r1.z, r1.y, imm32(0xc0000000; f32=-2), imm32(0x40400000; f32=3)
03932: mul r1.y, r1.y, r1.y
03939: mul r1.y, r1.y, r1.z
03946: mul r1.y, r1.y, r3.w
03953: mad r3.yzw, r3.xxyz, cb3[8].xxyz, r0[operand_ext=0x00000041].xxyz ; cb3[8].xxyz=_EmissionColor
03964: mad r1.yzw, r1.yyyy, r3.yyzw, r0.xxyz
03973: mad r0.xyz, r3.xxxx, cb3[8].xyzx, r0.xyzx                     ; cb3[8].xyzx=_EmissionColor
03983: movc r0.xyz, r0.wwww, r1.yzwy, r0.xyzx
03992: min r0.w, cb0[10].x, cb2[11].y                                ; cb0[10].x=_AdditionalLightsCount, cb2[11].y=unity_LightData
04001: ftoi r0.w, r0.w
04006: if r0.w
04009: mov r1.yzw, r0.xxyz
04014: mov r2.w, imm32(0x00000000; f32=0)
04019: loop 
04020: uge r3.x, r2.w, r0.w
04027: breakc r3.x
04030: ushr r3.x, r2.w, imm32(0x00000002; f32=2.802597e-45)
04037: and r3.y, r2.w, imm32(0x00000003; f32=4.203895e-45)
04044: dp4 r3.x, cb2[12+(r3.x)].xyzw, icb(r3.y).xyzw
04055: ftoi r3.x, r3.x
04060: mad r3.yzw, v3[operand_ext=0x00000041].xxyz, cb1[(r3.x)].wwww, cb1[(r3.x)].xxyz
04074: dp3 r4.x, r3.yzwy, r3.yzwy
04081: max r4.x, r4.x, imm32(0x38800000; f32=6.103516e-05)
04088: rsq r4.y, r4.x
04093: mul r3.yzw, r3.yyzw, r4.yyyy
04100: rcp r4.y, r4.x
04105: mul r4.x, r4.x, cb1[512+(r3.x)].x
04115: mad r4.x, r4[operand_ext=0x00000041].x, r4.x, imm32(0x3f800000; f32=1)
04125: max r4.x, r4.x, imm32(0x00000000; f32=0)
04132: mul r4.x, r4.x, r4.x
04139: mul r4.x, r4.x, r4.y
04146: dp3 r4.y, cb1[768+(r3.x)].xyzx, r3.yzwy
04156: mad r4.y, r4.y, cb1[512+(r3.x)].z, cb1[512+(r3.x)].w
04171: mul r4.y, r4.y, r4.y
04178: mul r4.x, r4.y, r4.x
04185: dp3 r3.y, r5.xyzx, r3.yzwy
04192: mul r3.y, r4.x, r3.y
04199: mul r3.xyz, r3.yyyy, cb1[256+(r3.x)].xyzx
04209: mad r1.yzw, r3.xxyz, r2.xxyz, r1.yyzw
04218: iadd r2.w, r2.w, imm32(0x00000001; f32=1.401298e-45)
04225: endloop 
04226: mov r0.xyz, r1.yzwy
04231: endif 
04232: max r0.xyz, r0.xyzx, imm32x4(0x00000000,0x00000000,0x00000000,0x00000000; f32=0,0,0,0)
04242: min r0.xyz, r0.xyzx, imm32x4(0x41000000,0x41000000,0x41000000,0x00000000; f32=8,8,8,0)
04252: dp3 r0.w, r0.xyzx, imm32x4(0x3e991687,0x3f1645a2,0x3de978d5,0x00000000; f32=0.299,0.587,0.114,0)
04262: add r1.yzw, r0[operand_ext=0x00000041].xxyz, r0.wwww
04270: mad o0.xyz, cb0[134].xxxx, r1.yzwy, r0.xyzx                   ; cb0[134].xxxx=_GlobalMonochrome
04280: and r0.x, cb0[11].x, cb2[10].x                                ; cb0[11].x=_RenderingLayerMaxInt, cb2[10].x=unity_RenderingLayer
04289: utof r0.x, r0.x
04294: mul o1.x, r0.x, cb0[11].y                                     ; cb0[11].y=_RenderingLayerRcpMaxInt
04302: mov o0.w, r1.x
04307: mov o1.yzw, imm32x4(0x00000000,0x00000000,0x00000000,0x00000000; f32=0,0,0,0)
04315: ret 
