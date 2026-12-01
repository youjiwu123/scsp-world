; ========================================================================
; ANNOTATED BY UNITY SHADER METADATA (0-error exact SHA-256 match!)
; Shader : Anim2D3D/FakeShadow
; Pass   : [0] Pass0  Tags={'LIGHTMODE': 'UniversalForward', 'QUEUE': 'Transparent'}
; Stage  : PS  BlobIndex=3  ParamBlobIndex=2
; Keywords (first match): []
; CB Bindings : {0: '$Globals', 1: 'UnityPerMaterial'}
; Tex Bindings: {}
; Buf Bindings: {0: '_DitherStrengthBuffer', 1: '_WarpBoxInverseMatrices'}
; ========================================================================
; PRISM DXBC register-level disassembly
; archive: fakeshadow
; aliases: 0001_1792.dxbc
; SHA256: 0b5a115673ef33fd6cffac864be217da799d362a29cdefafaf71f98e7ba2ef9a
; stage: PS  Shader Model: 4.0
; container bytes: 1792  shader code bytes: 1556
; chunks: ISGN, OSGN, SHEX, SFI0
; input: SV_POSITION0 reg0 .xyzw sys=1; TEXCOORD0 reg1 .xy sys=0; TEXCOORD1 reg2 .xyz sys=0
; output: SV_Target0 reg0 .xyzw sys=0
; instruction count: 71
; Note: DXBC register-level reconstruction; not original HLSL source.

00002: dcl_global_flags refactoringAllowed|enableRawStructuredBuffers
00003: dcl_constant_buffer cb0[303].xyzw                             ; cb0[303].xyzw=$Globals[303]
00007: dcl_constant_buffer cb1[3].xyzw                               ; cb1[3].xyzw=UnityPerMaterial[3]
00011: dcl_resource_structured t0, stride=4                          ; t0=BUF:_DitherStrengthBuffer
00015: dcl_resource_structured t1, stride=64                         ; t1=BUF:_WarpBoxInverseMatrices
00019: dcl_input_ps_siv v0.xy, sysval=1(POSITION)
00023: dcl_input_ps v2.xyz
00026: dcl_output o0.xyzw
00029: dcl_temps 8
00031: dcl_indexable_temp x0[16], components=4
00035: ld_structured r0.x, cb1[2].x, imm32(0x00000000; f32=0), t0.xxxx ; cb1[2].x=_CharacterIndex, t0=BUF:_DitherStrengthBuffer
00045: mov x0[0].x, imm32(0x3d70f0f1; f32=0.05882353)
00051: mov x0[1].x, imm32(0x3f078788; f32=0.5294118)
00057: mov x0[2].x, imm32(0x3e34b4b5; f32=0.1764706)
00063: mov x0[3].x, imm32(0x3f25a5a6; f32=0.6470588)
00069: mov x0[4].x, imm32(0x3f43c3c4; f32=0.7647059)
00075: mov x0[5].x, imm32(0x3e969697; f32=0.2941177)
00081: mov x0[6].x, imm32(0x3f61e1e2; f32=0.8823529)
00087: mov x0[7].x, imm32(0x3ed2d2d3; f32=0.4117647)
00093: mov x0[8].x, imm32(0x3e70f0f1; f32=0.2352941)
00099: mov x0[9].x, imm32(0x3f34b4b5; f32=0.7058824)
00105: mov x0[10].x, imm32(0x3df0f0f1; f32=0.1176471)
00111: mov x0[11].x, imm32(0x3f169697; f32=0.5882353)
00117: mov x0[12].x, imm32(0x3f70f0f1; f32=0.9411765)
00123: mov x0[13].x, imm32(0x3ef0f0f1; f32=0.4705882)
00129: mov x0[14].x, imm32(0x3f52d2d3; f32=0.8235294)
00135: mov x0[15].x, imm32(0x3eb4b4b5; f32=0.3529412)
00141: ftou r0.yz, v0.xxyx
00146: ishl r0.y, r0.y, imm32(0x00000002; f32=2.802597e-45)
00153: and r0.yz, r0.yyzy, imm32x4(0x00000000,0x0000000c,0x00000003,0x00000000; f32=0,1.681558e-44,4.203895e-45,0)
00163: iadd r0.y, r0.z, r0.y
00170: mov r0.y, x0[(r0.y)].x
00177: add r0.x, r0[operand_ext=0x00000041].x, r0.y
00185: lt r0.x, r0.x, imm32(0x00000000; f32=0)
00192: discard r0.x
00195: mov r0.xyz, v2.xyzx
00200: mov r0.w, imm32(0x3f800000; f32=1)
00205: mov r1.x, imm32(0x00000000; f32=0)
00210: loop 
00211: ige r1.y, r1.x, cb0[302].y                                    ; cb0[302].y=_WarpCubeCount
00219: breakc r1.y
00222: ld_structured r2.xyz, r1.x, imm32(0x00000000; f32=0), t1.xyzx ; t1=BUF:_WarpBoxInverseMatrices
00231: ld_structured r3.xyz, r1.x, imm32(0x00000010; f32=2.242078e-44), t1.xyzx ; t1=BUF:_WarpBoxInverseMatrices
00240: ld_structured r4.xyz, r1.x, imm32(0x00000020; f32=4.484155e-44), t1.xyzx ; t1=BUF:_WarpBoxInverseMatrices
00249: ld_structured r5.xyw, r1.x, imm32(0x00000030; f32=6.726233e-44), t1.xyxz ; t1=BUF:_WarpBoxInverseMatrices
00258: mov r6.x, r2.x
00263: mov r6.y, r3.x
00268: mov r6.z, r4.x
00273: mov r6.w, r5.x
00278: dp4 r6.x, r6.xyzw, r0.xyzw
00285: mov r7.x, r2.y
00290: mov r7.y, r3.y
00295: mov r7.z, r4.y
00300: mov r7.w, r5.y
00305: dp4 r6.y, r7.xyzw, r0.xyzw
00312: mov r5.x, r2.z
00317: mov r5.y, r3.z
00322: mov r5.z, r4.z
00327: dp4 r6.z, r5.xyzw, r0.xyzw
00334: add r1.yzw, r6[operand_ext=0x00000081].xxyz, imm32x4(0x00000000,0xbf000000,0xbf000000,0xbf000000; f32=0,-0.5,-0.5,-0.5)
00345: max r1.y, r1.z, r1.y
00352: max r1.y, r1.w, r1.y
00359: lt r1.y, r1.y, imm32(0x00000000; f32=0)
00366: if r1.y
00369: discard imm32(0xffffffff; f32=nan)
00372: break 
00373: endif 
00374: iadd r1.x, r1.x, imm32(0x00000001; f32=1.401298e-45)
00381: endloop 
00382: mov o0.xyzw, cb1[1].xyzw                                      ; cb1[1].xyzw=_Color
00388: ret 
