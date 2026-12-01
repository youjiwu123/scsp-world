; ========================================================================
; ANNOTATED BY UNITY SHADER METADATA (0-error exact SHA-256 match!)
; Shader : Anim2D3D/CharacterOutline
; Pass   : [5] FORWARD_OUTLINE  Tags={'LIGHTMODE': 'LB_Outline02', 'QUEUE': 'Geometry', 'RenderType': 'Opaque'}
; Stage  : VS  BlobIndex=547  ParamBlobIndex=529
; Keywords (first match): []
; CB Bindings : {0: '$Globals', 1: 'UnityPerDraw', 2: 'UnityPerMaterial'}
; Tex Bindings: {0: {'name': '_OutlineTex', 'sampler': 0, 'dim': 2}}
; Buf Bindings: {}
; ========================================================================
; PRISM DXBC register-level disassembly
; archive: characteroutline
; aliases: 0443_2224.dxbc
; SHA256: bbf937a6fe9e9f171e0186c06918c6dd108caf0fcb1db43c06ed49d1201a7949
; stage: VS  Shader Model: 4.0
; container bytes: 2224  shader code bytes: 1968
; chunks: ISGN, OSGN, SHDR
; input: POSITION0 reg0 .xyzw sys=0; TEXCOORD0 reg1 .xy sys=0; TANGENT0 reg2 .xyzw sys=0
; output: SV_POSITION0 reg0 .xyzw sys=1; TEXCOORD0 reg1 .xyz sys=0
; instruction count: 66
; Note: DXBC register-level reconstruction; not original HLSL source.

00002: dcl_constant_buffer cb0[314].xyzw                             ; cb0[314].xyzw=$Globals[314]
00006: dcl_constant_buffer cb1[8].xyzw                               ; cb1[8].xyzw=UnityPerDraw[8]
00010: dcl_constant_buffer cb2[12].xyzw                              ; cb2[12].xyzw=UnityPerMaterial[12]
00014: dcl_sampler s0                                                ; s0=SAMPLER:_OutlineTex
00017: dcl_resource t0, returnType=0x00005555                        ; t0=TEX:_OutlineTex
00021: dcl_input v0.xyz
00024: dcl_input v1.xy
00027: dcl_input v2.xyz
00030: dcl_output_siv o0.xyzw, sysval=1(POSITION)
00034: dcl_output o1.xyz
00037: dcl_temps 3
00039: mul r0.xyz, cb0[70].yyyy, cb1[5].xyzx                         ; cb0[70].yyyy=unity_MatrixInvV[0], cb1[5].xyzx=unity_WorldToObject[1]
00048: mad r0.xyz, cb1[4].xyzx, cb0[70].xxxx, r0.xyzx                ; cb1[4].xyzx=unity_WorldToObject[0], cb0[70].xxxx=unity_MatrixInvV[0]
00059: mad r0.xyz, cb1[6].xyzx, cb0[70].zzzz, r0.xyzx                ; cb1[6].xyzx=unity_WorldToObject[2], cb0[70].zzzz=unity_MatrixInvV[0]
00070: mad r0.xyz, cb1[7].xyzx, cb0[70].wwww, r0.xyzx                ; cb1[7].xyzx=unity_WorldToObject[3], cb0[70].wwww=unity_MatrixInvV[0]
00081: dp3 r0.x, r0.xyzx, v2.xyzx
00088: mul r1.xyz, cb0[71].yyyy, cb1[5].xyzx                         ; cb0[71].yyyy=unity_MatrixInvV[1], cb1[5].xyzx=unity_WorldToObject[1]
00097: mad r1.xyz, cb1[4].xyzx, cb0[71].xxxx, r1.xyzx                ; cb1[4].xyzx=unity_WorldToObject[0], cb0[71].xxxx=unity_MatrixInvV[1]
00108: mad r1.xyz, cb1[6].xyzx, cb0[71].zzzz, r1.xyzx                ; cb1[6].xyzx=unity_WorldToObject[2], cb0[71].zzzz=unity_MatrixInvV[1]
00119: mad r1.xyz, cb1[7].xyzx, cb0[71].wwww, r1.xyzx                ; cb1[7].xyzx=unity_WorldToObject[3], cb0[71].wwww=unity_MatrixInvV[1]
00130: dp3 r0.y, r1.xyzx, v2.xyzx
00137: mul r1.xyz, cb0[72].yyyy, cb1[5].xyzx                         ; cb0[72].yyyy=unity_MatrixInvV[2], cb1[5].xyzx=unity_WorldToObject[1]
00146: mad r1.xyz, cb1[4].xyzx, cb0[72].xxxx, r1.xyzx                ; cb1[4].xyzx=unity_WorldToObject[0], cb0[72].xxxx=unity_MatrixInvV[2]
00157: mad r1.xyz, cb1[6].xyzx, cb0[72].zzzz, r1.xyzx                ; cb1[6].xyzx=unity_WorldToObject[2], cb0[72].zzzz=unity_MatrixInvV[2]
00168: mad r1.xyz, cb1[7].xyzx, cb0[72].wwww, r1.xyzx                ; cb1[7].xyzx=unity_WorldToObject[3], cb0[72].wwww=unity_MatrixInvV[2]
00179: dp3 r0.z, r1.xyzx, v2.xyzx
00186: dp3 r0.w, r0.xyzx, r0.xyzx
00193: rsq r0.w, r0.w
00198: mul r0.xyz, r0.wwww, r0.xyzx
00205: mov r1.x, cb0[62].x                                           ; cb0[62].x=glstate_matrix_projection[0]
00211: mov r1.yw, cb0[64].xxxy                                       ; cb0[64].xxxy=glstate_matrix_projection[2]
00217: dp2 r1.x, r1.xyxx, r0.xzxx
00224: mov r1.z, cb0[63].y                                           ; cb0[63].y=glstate_matrix_projection[1]
00230: dp2 r1.y, r1.zwzz, r0.yzyy
00237: mul r0.x, r0.z, imm32(0x3c23d70a; f32=0.01)
00244: min r0.x, r0.x, imm32(0x00000000; f32=0)
00251: add r0.x, r0.x, cb2[6].x                                      ; cb2[6].x=_ZBias
00259: mul r0.x, r0[operand_ext=0x00000041].x, cb0[313].y            ; cb0[313].y=_CameraClipBias
00268: mul r0.yz, r1.xxyx, cb2[6].zzzz                               ; cb2[6].zzzz=_OutlineWidth
00276: mov r0.w, cb2[11].x                                           ; cb2[11].x=_CharacterIndex
00282: sample_l r1.xyzw, v1.xyxx, t0.xyzw, s0, cb0[173+(r0.w)].y     ; t0=TEX:_OutlineTex, s0=SAMPLER:_OutlineTex
00296: mul r0.yz, r0.yyzy, r1.xxxx
00303: mul r0.yz, r0.yyzy, cb0[173+(r0.w)].xxxx
00313: add r0.w, imm32(0xbf3851ec; f32=-0.72), cb0[145+(r0.w)].x
00323: mul r0.w, r0.w, imm32(0x40f62763; f32=7.692308)
00330: add r1.y, r1[operand_ext=0x00000041].y, r1.x
00338: max r1.x, r1.x, imm32(0x3dcccccd; f32=0.1)
00345: div r1.x, r1.y, r1.x
00352: mad r1.y, r0.w, imm32(0xc0000000; f32=-2), imm32(0x40400000; f32=3)
00361: mul r0.w, r0.w, r0.w
00368: mad r0.w, r1.y, r0.w, imm32(0xbf800000; f32=-1)
00377: mad r0.w, r1.x, r0.w, imm32(0x3f800000; f32=1)
00386: mul r1.xyz, v0.yyyy, cb1[1].xyzx                              ; cb1[1].xyzx=unity_ObjectToWorld[1]
00394: mad r1.xyz, cb1[0].xyzx, v0.xxxx, r1.xyzx                     ; cb1[0].xyzx=unity_ObjectToWorld[0]
00404: mad r1.xyz, cb1[2].xyzx, v0.zzzz, r1.xyzx                     ; cb1[2].xyzx=unity_ObjectToWorld[2]
00414: add r1.xyz, r1.xyzx, cb1[3].xyzx                              ; cb1[3].xyzx=unity_ObjectToWorld[3]
00422: mul r2.xyzw, r1.yyyy, cb0[79].xyzw                            ; cb0[79].xyzw=unity_MatrixVP[1]
00430: mad r2.xyzw, cb0[78].xyzw, r1.xxxx, r2.xyzw                   ; cb0[78].xyzw=unity_MatrixVP[0]
00440: mad r2.xyzw, cb0[80].xyzw, r1.zzzz, r2.xyzw                   ; cb0[80].xyzw=unity_MatrixVP[2]
00450: mov o1.xyz, r1.xyzx
00455: add r1.xyzw, r2.xyzw, cb0[81].xyzw                            ; cb0[81].xyzw=unity_MatrixVP[3]
00463: mad o0.xy, r0.yzyy, r0.wwww, r1.xyxx
00472: div r0.x, r0.x, r1.w
00479: add o0.z, r0.x, r1.z
00486: mov o0.w, r1.w
00491: ret 
