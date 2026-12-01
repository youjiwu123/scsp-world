; ========================================================================
; ANNOTATED BY UNITY SHADER METADATA (0-error exact SHA-256 match!)
; Shader : Anim2D3D/EyeBall
; Pass   : [0] Pass0  Tags={'LIGHTMODE': 'UniversalForward', 'QUEUE': 'Geometry', 'RenderType': 'Opaque'}
; Stage  : PS  BlobIndex=12  ParamBlobIndex=8
; Keywords (first match): ['ENABLE_EMISSIVE_COLOR', '_ENABLE_SPRITE_ANIMATION']
; CB Bindings : {0: '$Globals', 1: 'UnityPerMaterial'}
; Tex Bindings: {5: {'name': '_BaseTex', 'sampler': 0, 'dim': 2}, 6: {'name': '_HighLightTex', 'sampler': 1, 'dim': 2}, 7: {'name': '_IrisTex', 'sampler': 2, 'dim': 2}, 8: {'name': '_EmissionMap', 'sampler': 3, 'dim': 4}}
; Buf Bindings: {0: '_PersonalLightBuffer', 1: '_HighlightShakingBuffer', 2: '_EyeParameterBuffer', 3: '_DitherStrengthBuffer', 4: '_WarpBoxInverseMatrices'}
; ========================================================================
; PRISM DXBC register-level disassembly
; archive: eyeball
; aliases: 0007_4472.dxbc
; SHA256: 828bf7852d101dc0822c5ed16a9278a11b2cd8369bc92c46b0dcfdd0e37ec32c
; stage: PS  Shader Model: 4.0
; container bytes: 4472  shader code bytes: 4236
; chunks: ISGN, OSGN, SHEX, SFI0
; input: SV_POSITION0 reg0 .xyzw sys=1; TEXCOORD0 reg1 .xy sys=0; TEXCOORD1 reg2 .xyz sys=0
; output: SV_Target0 reg0 .xyzw sys=0
; instruction count: 160
; Note: DXBC register-level reconstruction; not original HLSL source.

00002: dcl_global_flags refactoringAllowed|enableRawStructuredBuffers
00003: dcl_constant_buffer cb0[304].xyzw                             ; cb0[304].xyzw=$Globals[304]
00007: dcl_constant_buffer cb1[8].xyzw                               ; cb1[8].xyzw=UnityPerMaterial[8]
00011: dcl_sampler s0                                                ; s0=SAMPLER:_BaseTex
00014: dcl_sampler s1                                                ; s1=SAMPLER:_HighLightTex
00017: dcl_sampler s2                                                ; s2=SAMPLER:_IrisTex
00020: dcl_sampler s3                                                ; s3=SAMPLER:_EmissionMap
00023: dcl_resource_structured t0, stride=16                         ; t0=BUF:_PersonalLightBuffer
00027: dcl_resource_structured t1, stride=4                          ; t1=BUF:_HighlightShakingBuffer
00031: dcl_resource_structured t2, stride=12                         ; t2=BUF:_EyeParameterBuffer
00035: dcl_resource_structured t3, stride=4                          ; t3=BUF:_DitherStrengthBuffer
00039: dcl_resource_structured t4, stride=64                         ; t4=BUF:_WarpBoxInverseMatrices
00043: dcl_resource t5, returnType=0x00005555                        ; t5=TEX:_BaseTex
00047: dcl_resource t6, returnType=0x00005555                        ; t6=TEX:_HighLightTex
00051: dcl_resource t7, returnType=0x00005555                        ; t7=TEX:_IrisTex
00055: dcl_resource t8, returnType=0x00005555                        ; t8=TEX:_EmissionMap
00059: dcl_input_ps_siv v0.xy, sysval=1(POSITION)
00063: dcl_input_ps v1.xy
00066: dcl_input_ps v2.xyz
00069: dcl_output o0.xyzw
00072: dcl_temps 8
00074: dcl_indexable_temp x0[16], components=4
00078: ld_structured r0.x, cb1[5].y, imm32(0x00000000; f32=0), t3.xxxx ; cb1[5].y=_CharacterIndex, t3=BUF:_DitherStrengthBuffer
00088: mov x0[0].x, imm32(0x3d70f0f1; f32=0.05882353)
00094: mov x0[1].x, imm32(0x3f078788; f32=0.5294118)
00100: mov x0[2].x, imm32(0x3e34b4b5; f32=0.1764706)
00106: mov x0[3].x, imm32(0x3f25a5a6; f32=0.6470588)
00112: mov x0[4].x, imm32(0x3f43c3c4; f32=0.7647059)
00118: mov x0[5].x, imm32(0x3e969697; f32=0.2941177)
00124: mov x0[6].x, imm32(0x3f61e1e2; f32=0.8823529)
00130: mov x0[7].x, imm32(0x3ed2d2d3; f32=0.4117647)
00136: mov x0[8].x, imm32(0x3e70f0f1; f32=0.2352941)
00142: mov x0[9].x, imm32(0x3f34b4b5; f32=0.7058824)
00148: mov x0[10].x, imm32(0x3df0f0f1; f32=0.1176471)
00154: mov x0[11].x, imm32(0x3f169697; f32=0.5882353)
00160: mov x0[12].x, imm32(0x3f70f0f1; f32=0.9411765)
00166: mov x0[13].x, imm32(0x3ef0f0f1; f32=0.4705882)
00172: mov x0[14].x, imm32(0x3f52d2d3; f32=0.8235294)
00178: mov x0[15].x, imm32(0x3eb4b4b5; f32=0.3529412)
00184: ftou r0.yz, v0.xxyx
00189: ishl r0.y, r0.y, imm32(0x00000002; f32=2.802597e-45)
00196: and r0.yz, r0.yyzy, imm32x4(0x00000000,0x0000000c,0x00000003,0x00000000; f32=0,1.681558e-44,4.203895e-45,0)
00206: iadd r0.y, r0.z, r0.y
00213: mov r0.y, x0[(r0.y)].x
00220: add r0.x, r0[operand_ext=0x00000041].x, r0.y
00228: lt r0.x, r0.x, imm32(0x00000000; f32=0)
00235: discard r0.x
00238: mov r0.xyz, v2.xyzx
00243: mov r0.w, imm32(0x3f800000; f32=1)
00248: mov r1.x, imm32(0x00000000; f32=0)
00253: loop 
00254: ige r1.y, r1.x, cb0[303].x                                    ; cb0[303].x=_WarpCubeCount
00262: breakc r1.y
00265: ld_structured r2.xyz, r1.x, imm32(0x00000000; f32=0), t4.xyzx ; t4=BUF:_WarpBoxInverseMatrices
00274: ld_structured r3.xyz, r1.x, imm32(0x00000010; f32=2.242078e-44), t4.xyzx ; t4=BUF:_WarpBoxInverseMatrices
00283: ld_structured r4.xyz, r1.x, imm32(0x00000020; f32=4.484155e-44), t4.xyzx ; t4=BUF:_WarpBoxInverseMatrices
00292: ld_structured r5.xyw, r1.x, imm32(0x00000030; f32=6.726233e-44), t4.xyxz ; t4=BUF:_WarpBoxInverseMatrices
00301: mov r6.x, r2.x
00306: mov r6.y, r3.x
00311: mov r6.z, r4.x
00316: mov r6.w, r5.x
00321: dp4 r6.x, r6.xyzw, r0.xyzw
00328: mov r7.x, r2.y
00333: mov r7.y, r3.y
00338: mov r7.z, r4.y
00343: mov r7.w, r5.y
00348: dp4 r6.y, r7.xyzw, r0.xyzw
00355: mov r5.x, r2.z
00360: mov r5.y, r3.z
00365: mov r5.z, r4.z
00370: dp4 r6.z, r5.xyzw, r0.xyzw
00377: add r1.yzw, r6[operand_ext=0x00000081].xxyz, imm32x4(0x00000000,0xbf000000,0xbf000000,0xbf000000; f32=0,-0.5,-0.5,-0.5)
00388: max r1.y, r1.z, r1.y
00395: max r1.y, r1.w, r1.y
00402: lt r1.y, r1.y, imm32(0x00000000; f32=0)
00409: if r1.y
00412: discard imm32(0xffffffff; f32=nan)
00415: break 
00416: endif 
00417: iadd r1.x, r1.x, imm32(0x00000001; f32=1.401298e-45)
00424: endloop 
00425: add r0.xyzw, v1.xyxy, cb1[2].xyzw                             ; cb1[2].xyzw=_IrisUV
00433: mad r0.xy, r0.xyxx, cb1[3].xyxx, cb1[3].zwzz                  ; cb1[3].xyxx=_IrisTex_ST, cb1[3].zwzz=_IrisTex_ST
00444: sample_b r1.xyzw, v1.xyxx, t5.xyzw, s0, cb0[4].x              ; cb0[4].x=_GlobalMipBias, t5=TEX:_BaseTex, s0=SAMPLER:_BaseTex
00456: mul r1.w, cb1[7].y, cb1[7].x                                  ; cb1[7].y=_Rows, cb1[7].x=_Columns
00465: ftoi r1.w, r1.w
00470: mul r2.x, cb0[15].y, cb1[7].z                                 ; cb0[15].y=_Time, cb1[7].z=_Speed
00479: round_ni r2.x, r2.x
00484: ftoi r2.x, r2.x
00489: and r2.y, r2.x, imm32(0x80000000; f32=-0)
00496: imax r2.x, r2.x, r2[operand_ext=0x00000041].x
00504: imax r1.w, r1.w, r1[operand_ext=0x00000041].w
00512: udiv null, r1.w, r2.x, r1.w
00520: ineg r2.x, r1.w
00525: movc r1.w, r2.y, r2.x, r1.w
00534: ftoi r2.x, cb1[7].x                                           ; cb1[7].x=_Columns
00540: and r2.y, r1.w, imm32(0x80000000; f32=-0)
00547: imax r2.z, r1.w, r1[operand_ext=0x00000041].w
00555: imax r2.w, r2.x, r2[operand_ext=0x00000041].x
00563: udiv r3.x, r4.x, r2.z, r2.w
00572: ineg r2.z, r4.x
00577: movc r2.y, r2.y, r2.z, r4.x
00586: xor r1.w, r1.w, r2.x
00593: ineg r2.x, r3.x
00598: and r1.w, r1.w, imm32(0x80000000; f32=-0)
00605: movc r1.w, r1.w, r2.x, r3.x
00614: frc r0.xy, r0.xyxx
00619: div r0.xy, r0.xyxx, cb1[7].xyxx                               ; cb1[7].xyxx=_Columns|_Rows
00627: itof r2.x, r2.y
00632: div r2.x, r2.x, cb1[7].x                                      ; cb1[7].x=_Columns
00640: add r2.x, r0.x, r2.x
00647: iadd r0.x, r1.w, imm32(0x00000001; f32=1.401298e-45)
00654: itof r0.x, r0.x
00659: div r0.x, r0.x, cb1[7].y                                      ; cb1[7].y=_Rows
00667: add r0.x, r0[operand_ext=0x00000041].x, imm32(0x3f800000; f32=1)
00675: add r2.y, r0.x, r0.y
00682: sample_b r3.xyzw, r2.xyxx, t7.xyzw, s2, cb0[4].x              ; cb0[4].x=_GlobalMipBias, t7=TEX:_IrisTex, s2=SAMPLER:_IrisTex
00694: ld_structured r4.x, cb1[5].y, imm32(0x00000000; f32=0), t1.xxxx ; cb1[5].y=_CharacterIndex, t1=BUF:_HighlightShakingBuffer
00704: dp2 r0.x, cb0[15].wwww, imm32x4(0x414fd639,0x429c774c,0x00000000,0x00000000; f32=12.9898,78.233,0,0) ; cb0[15].wwww=_Time
00715: sincos r0.x, null, r0.x
00721: mul r0.x, r0.x, imm32(0x472aee8c; f32=43758.55)
00728: frc r0.x, r0.x
00733: sincos r0.x, null, r0.x
00739: mad r0.xy, r0.xxxx, r4.xxxx, r0.zwzz
00748: sample_b r0.xyzw, r0.xyxx, t6.xyzw, s1, cb0[4].x              ; cb0[4].x=_GlobalMipBias, t6=TEX:_HighLightTex, s1=SAMPLER:_HighLightTex
00760: ld_structured r4.xyz, cb1[5].y, imm32(0x00000000; f32=0), t0.xyzx ; cb1[5].y=_CharacterIndex, t0=BUF:_PersonalLightBuffer
00770: add r4.xyz, r4.xyzx, imm32x4(0xbf000000,0xbf000000,0xbf000000,0x00000000; f32=-0.5,-0.5,-0.5,0)
00780: mad r4.xyz, r4.xyzx, imm32x4(0x40000000,0x40000000,0x40000000,0x00000000; f32=2,2,2,0), cb0[131].xyzx ; cb0[131].xyzx=_SaturateLightColorAmbientSky
00793: ld_structured r5.xyz, cb1[5].y, imm32(0x00000000; f32=0), t2.xyzx ; cb1[5].y=_CharacterIndex, t2=BUF:_EyeParameterBuffer
00803: add r6.xyz, r4[operand_ext=0x00000041].xyzx, imm32x4(0x3f800000,0x3f800000,0x3f800000,0x00000000; f32=1,1,1,0)
00814: mad r6.xyz, r5.xxxx, r6.xyzx, r4.xyzx
00823: add r5.xzw, r4[operand_ext=0x00000041].xxyz, r5.zzzz
00831: mad r5.xyz, r5.yyyy, r5.xzwx, r4.xyzx
00840: mul r1.xyz, r1.xyzx, cb1[1].xyzx                              ; cb1[1].xyzx=_Color
00848: add r1.w, r3[operand_ext=0x00000041].w, imm32(0x3f800000; f32=1)
00856: mul r1.xyz, r1.wwww, r1.xyzx
00863: mad r1.xyz, r3.xyzx, r3.wwww, r1.xyzx
00872: mul r1.xyz, r6.xyzx, r1.xyzx
00879: mul r0.xyz, r0.xyzx, r5.xyzx
00886: add r1.w, r0[operand_ext=0x00000041].w, imm32(0x3f800000; f32=1)
00894: mul r1.xyz, r1.wwww, r1.xyzx
00901: mad r0.xyz, r0.xyzx, r0.wwww, r1.xyzx
00910: sample_b r1.xyzw, r2.xyxx, t8.xyzw, s3, cb0[4].x              ; cb0[4].x=_GlobalMipBias, t8=TEX:_EmissionMap, s3=SAMPLER:_EmissionMap
00922: ne r0.w, imm32x4(0x00000000,0x00000000,0x00000000,0x00000000; f32=0,0,0,0), cb1[6].w ; cb1[6].w=_GlowInDarkness
00933: dp3 r2.x, r4.xyzx, imm32x4(0x3e59c6ed,0x3f371437,0x3d93d07d,0x00000000; f32=0.2126729,0.7151522,0.072175,0)
00943: add r2.x, r2.x, imm32(0xbf800000; f32=-1)
00950: mov r2.x, r2[operand_ext=0x00000041].x
00956: mad r2.y, r2.x, imm32(0xc0000000; f32=-2), imm32(0x40400000; f32=3)
00965: mul r2.x, r2.x, r2.x
00972: mul r2.x, r2.x, r2.y
00979: mul r1.w, r1.w, r2.x
00986: mad r2.xyz, r1.xyzx, cb1[6].xyzx, r0[operand_ext=0x00000041].xyzx ; cb1[6].xyzx=_EmissionColor
00997: mad r1.yzw, r1.wwww, r2.xxyz, r0.xxyz
01006: mad r0.xyz, r1.xxxx, cb1[6].xyzx, r0.xyzx                     ; cb1[6].xyzx=_EmissionColor
01016: movc r0.xyz, r0.wwww, r1.yzwy, r0.xyzx
01025: dp3 r0.w, r0.xyzx, imm32x4(0x3e991687,0x3f1645a2,0x3de978d5,0x00000000; f32=0.299,0.587,0.114,0)
01035: add r1.xyz, r0[operand_ext=0x00000041].xyzx, r0.wwww
01043: mad o0.xyz, cb0[133].xxxx, r1.xyzx, r0.xyzx                   ; cb0[133].xxxx=_GlobalMonochrome
01053: mov o0.w, imm32(0x3f800000; f32=1)
01058: ret 
