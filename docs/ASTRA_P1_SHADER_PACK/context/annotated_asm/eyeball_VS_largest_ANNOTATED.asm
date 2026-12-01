; ========================================================================
; ANNOTATED BY UNITY SHADER METADATA (0-error exact SHA-256 match!)
; Shader : Anim2D3D/EyeBall
; Pass   : [0] Pass0  Tags={'LIGHTMODE': 'UniversalForward', 'QUEUE': 'Geometry', 'RenderType': 'Opaque'}
; Stage  : VS  BlobIndex=1  ParamBlobIndex=0
; Keywords (first match): []
; CB Bindings : {0: '$Globals', 1: 'UnityPerDraw', 2: 'UnityPerMaterial'}
; Tex Bindings: {}
; Buf Bindings: {}
; ========================================================================
; PRISM DXBC register-level disassembly
; archive: eyeball
; aliases: 0000_960.dxbc, 0001_960.dxbc, 0002_960.dxbc, 0003_960.dxbc
; SHA256: 7209c56ed3158d5d03b793424b391069eeaa0773fad8578d2b8edb6214abae6f
; stage: VS  Shader Model: 4.0
; container bytes: 960  shader code bytes: 712
; chunks: ISGN, OSGN, SHDR
; input: POSITION0 reg0 .xyzw sys=0; TEXCOORD0 reg1 .xy sys=0
; output: SV_POSITION0 reg0 .xyzw sys=1; TEXCOORD0 reg1 .xy sys=0; TEXCOORD1 reg2 .xyz sys=0
; instruction count: 28
; Note: DXBC register-level reconstruction; not original HLSL source.

00002: dcl_constant_buffer cb0[304].xyzw                             ; cb0[304].xyzw=$Globals[304]
00006: dcl_constant_buffer cb1[4].xyzw                               ; cb1[4].xyzw=UnityPerDraw[4]
00010: dcl_constant_buffer cb2[6].xyzw                               ; cb2[6].xyzw=UnityPerMaterial[6]
00014: dcl_input v0.xyz
00017: dcl_input v1.xy
00020: dcl_output_siv o0.xyzw, sysval=1(POSITION)
00024: dcl_output o1.xy
00027: dcl_output o2.xyz
00030: dcl_temps 2
00032: mul r0.xyz, v0.yyyy, cb1[1].xyzx                              ; cb1[1].xyzx=unity_ObjectToWorld[1]
00040: mad r0.xyz, cb1[0].xyzx, v0.xxxx, r0.xyzx                     ; cb1[0].xyzx=unity_ObjectToWorld[0]
00050: mad r0.xyz, cb1[2].xyzx, v0.zzzz, r0.xyzx                     ; cb1[2].xyzx=unity_ObjectToWorld[2]
00060: add r0.xyz, r0.xyzx, cb1[3].xyzx                              ; cb1[3].xyzx=unity_ObjectToWorld[3]
00068: mul r1.xyzw, r0.yyyy, cb0[79].xyzw                            ; cb0[79].xyzw=unity_MatrixVP[1]
00076: mad r1.xyzw, cb0[78].xyzw, r0.xxxx, r1.xyzw                   ; cb0[78].xyzw=unity_MatrixVP[0]
00086: mad r1.xyzw, cb0[80].xyzw, r0.zzzz, r1.xyzw                   ; cb0[80].xyzw=unity_MatrixVP[2]
00096: mov o2.xyz, r0.xyzx
00101: add r0.xyzw, r1.xyzw, cb0[81].xyzw                            ; cb0[81].xyzw=unity_MatrixVP[3]
00109: mul r1.x, cb0[303].y, cb2[0][operand_ext=0x00000041].x        ; cb0[303].y=_CameraClipBias, cb2[0].x=_ZBias
00119: div r1.x, r1.x, r0.w
00126: add o0.z, r0.z, r1.x
00133: mov o0.xyw, r0.xyxw
00138: add r0.x, v1[operand_ext=0x00000041].x, imm32(0x3f800000; f32=1)
00146: mul r0.x, r0.x, cb2[5].x                                      ; cb2[5].x=_Flip
00154: add r0.y, cb2[5][operand_ext=0x00000041].x, imm32(0x3f800000; f32=1) ; cb2[5].x=_Flip
00163: mad o1.x, r0.y, v1.x, r0.x
00172: mov o1.y, v1.y
00177: ret 
