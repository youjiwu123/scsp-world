; ========================================================================
; ANNOTATED BY UNITY SHADER METADATA (0-error exact SHA-256 match!)
; Shader : Anim2D3D/FakeShadow
; Pass   : [0] Pass0  Tags={'LIGHTMODE': 'UniversalForward', 'QUEUE': 'Transparent'}
; Stage  : VS  BlobIndex=1  ParamBlobIndex=0
; Keywords (first match): []
; CB Bindings : {0: '$Globals', 1: 'UnityPerDraw', 2: 'UnityPerMaterial'}
; Tex Bindings: {}
; Buf Bindings: {}
; ========================================================================
; PRISM DXBC register-level disassembly
; archive: fakeshadow
; aliases: 0000_908.dxbc
; SHA256: ccf084177a95375b15df21b56f456904643c3de3b8b16adec24a8e83f8d1061a
; stage: VS  Shader Model: 4.0
; container bytes: 908  shader code bytes: 660
; chunks: ISGN, OSGN, SHDR
; input: POSITION0 reg0 .xyzw sys=0; TEXCOORD0 reg1 .xy sys=0
; output: SV_POSITION0 reg0 .xyzw sys=1; TEXCOORD0 reg1 .xy sys=0; TEXCOORD1 reg2 .xyz sys=0
; instruction count: 26
; Note: DXBC register-level reconstruction; not original HLSL source.

00002: dcl_constant_buffer cb0[82].xyzw                              ; cb0[82].xyzw=$Globals[82]
00006: dcl_constant_buffer cb1[4].xyzw                               ; cb1[4].xyzw=UnityPerDraw[4]
00010: dcl_constant_buffer cb2[1].xyzw                               ; cb2[1].xyzw=UnityPerMaterial[1]
00014: dcl_input v0.xyz
00017: dcl_input v1.xy
00020: dcl_output_siv o0.xyzw, sysval=1(POSITION)
00024: dcl_output o1.xy
00027: dcl_output o2.xyz
00030: dcl_temps 3
00032: mul r0.xyz, cb0[5].xyzx, cb2[0].xxxx                          ; cb0[5].xyzx=_MainLightPosition, cb2[0].xxxx=_FakeShadowOffset
00041: mul r0.yw, r0.yyyy, cb0[79].xxxy                              ; cb0[79].xxxy=unity_MatrixVP[1]
00049: mad r0.xy, cb0[78].xyxx, r0.xxxx, r0.ywyy                     ; cb0[78].xyxx=unity_MatrixVP[0]
00059: mad r0.xy, cb0[80].xyxx, r0.zzzz, r0.xyxx                     ; cb0[80].xyxx=unity_MatrixVP[2]
00069: mul r1.xyz, v0.yyyy, cb1[1].xyzx                              ; cb1[1].xyzx=unity_ObjectToWorld[1]
00077: mad r1.xyz, cb1[0].xyzx, v0.xxxx, r1.xyzx                     ; cb1[0].xyzx=unity_ObjectToWorld[0]
00087: mad r1.xyz, cb1[2].xyzx, v0.zzzz, r1.xyzx                     ; cb1[2].xyzx=unity_ObjectToWorld[2]
00097: add r1.xyz, r1.xyzx, cb1[3].xyzx                              ; cb1[3].xyzx=unity_ObjectToWorld[3]
00105: mul r2.xyzw, r1.yyyy, cb0[79].xyzw                            ; cb0[79].xyzw=unity_MatrixVP[1]
00113: mad r2.xyzw, cb0[78].xyzw, r1.xxxx, r2.xyzw                   ; cb0[78].xyzw=unity_MatrixVP[0]
00123: mad r2.xyzw, cb0[80].xyzw, r1.zzzz, r2.xyzw                   ; cb0[80].xyzw=unity_MatrixVP[2]
00133: mov o2.xyz, r1.xyzx
00138: add r1.xyzw, r2.xyzw, cb0[81].xyzw                            ; cb0[81].xyzw=unity_MatrixVP[3]
00146: add o0.xy, r0[operand_ext=0x00000041].xyxx, r1.xyxx
00154: mov o0.zw, r1.zzzw
00159: mov o1.xy, v1.xyxx
00164: ret 
