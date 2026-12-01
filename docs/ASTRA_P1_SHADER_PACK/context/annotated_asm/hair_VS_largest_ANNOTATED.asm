; ========================================================================
; ANNOTATED BY UNITY SHADER METADATA (0-error exact SHA-256 match!)
; Shader : Anim2D3D/Hair
; Pass   : [1] FORWARD_OUTLINE  Tags={'LIGHTMODE': 'LB_Outline02', 'QUEUE': 'Geometry', 'RenderType': 'Opaque'}
; Stage  : VS  BlobIndex=506  ParamBlobIndex=505
; Keywords (first match): []
; CB Bindings : {0: '$Globals', 1: 'UnityPerDraw', 2: 'UnityPerMaterial'}
; Tex Bindings: {0: {'name': '_OutlineTex', 'sampler': 0, 'dim': 2}}
; Buf Bindings: {}
; ========================================================================
; PRISM DXBC register-level disassembly
; archive: hair
; aliases: 0480_2900.dxbc
; SHA256: 9ce5628225bdb361126dc4232d814ad2d9a7b92b5ad641bd2e45321120f86878
; stage: VS  Shader Model: 4.0
; container bytes: 2900  shader code bytes: 2644
; chunks: ISGN, OSGN, SHDR
; input: POSITION0 reg0 .xyzw sys=0; TEXCOORD0 reg1 .xy sys=0; TANGENT0 reg2 .xyzw sys=0
; output: SV_POSITION0 reg0 .xyzw sys=1; TEXCOORD0 reg1 .xyz sys=0
; instruction count: 88
; Note: DXBC register-level reconstruction; not original HLSL source.

00002: dcl_constant_buffer cb0[314].xyzw                             ; cb0[314].xyzw=$Globals[314]
00006: dcl_constant_buffer cb1[8].xyzw                               ; cb1[8].xyzw=UnityPerDraw[8]
00010: dcl_constant_buffer cb2[12].xyzw                              ; cb2[12].xyzw=UnityPerMaterial[12]
00014: dcl_sampler s0                                                ; s0=SAMPLER:_OutlineTex
00017: dcl_resource t0, returnType=0x00005555                        ; t0=TEX:_OutlineTex
00021: dcl_input v0.xyzw
00024: dcl_input v1.xy
00027: dcl_input v2.xyz
00030: dcl_output_siv o0.xyzw, sysval=1(POSITION)
00034: dcl_output o1.xyz
00037: dcl_temps 5
00039: ishl r0.x, cb2[11].x, imm32(0x00000002; f32=2.802597e-45)     ; cb2[11].x=_CharacterIndex
00047: dp3 r0.y, cb0[204+(r0.x)].xyzx, cb0[203+(r0.x)].xyzx
00060: lt r0.z, imm32(0x00000000; f32=0), r0.y
00067: lt r0.y, r0.y, imm32(0x00000000; f32=0)
00074: iadd r0.y, r0[operand_ext=0x00000041].z, r0.y
00082: itof r0.y, r0.y
00087: mul r0.yzw, r0.yyyy, cb0[203+(r0.x)].xxyz
00097: mul r1.xyz, v0.yyyy, cb1[1].xyzx                              ; cb1[1].xyzx=unity_ObjectToWorld[1]
00105: mad r1.xyz, cb1[0].xyzx, v0.xxxx, r1.xyzx                     ; cb1[0].xyzx=unity_ObjectToWorld[0]
00115: mad r1.xyz, cb1[2].xyzx, v0.zzzz, r1.xyzx                     ; cb1[2].xyzx=unity_ObjectToWorld[2]
00125: mad r2.xyz, cb1[3].xyzx, v0.wwww, r1.xyzx                     ; cb1[3].xyzx=unity_ObjectToWorld[3]
00135: add r1.xyz, r1.xyzx, cb1[3].xyzx                              ; cb1[3].xyzx=unity_ObjectToWorld[3]
00143: add r3.xyz, r2.xyzx, cb0[202+(r0.x)][operand_ext=0x00000041].xyzx
00154: add r2.xyz, r2.xyzx, cb0[201+(r0.x)][operand_ext=0x00000041].xyzx
00165: add r4.xyz, cb0[201+(r0.x)][operand_ext=0x00000041].xyzx, cb0[202+(r0.x)].xyzx
00179: dp3 r0.x, r0.yzwy, r3.xyzx
00186: lt r0.y, imm32(0x00000000; f32=0), r0.x
00193: lt r0.x, r0.x, imm32(0x00000000; f32=0)
00200: iadd r0.x, r0[operand_ext=0x00000041].y, r0.x
00208: itof r0.x, r0.x
00213: dp3 r0.y, r4.xyzx, r4.xyzx
00220: rsq r0.y, r0.y
00225: mul r0.yzw, r0.yyyy, r4.xxyz
00232: dp3 r0.y, r0.yzwy, r2.xyzx
00239: max r0.y, r0.y, imm32(0x00000000; f32=0)
00246: mul r0.y, r0.y, cb2[5].z                                      ; cb2[5].z=_BiasRate
00254: min r0.y, r0.y, cb2[5].y                                      ; cb2[5].y=_BiasMax
00262: mul r0.x, r0[operand_ext=0x00000081].y, r0.x
00270: max r0.x, r0.x, imm32(0x00000000; f32=0)
00277: mul r0.yzw, cb0[70].yyyy, cb1[5].xxyz                         ; cb0[70].yyyy=unity_MatrixInvV[0], cb1[5].xxyz=unity_WorldToObject[1]
00286: mad r0.yzw, cb1[4].xxyz, cb0[70].xxxx, r0.yyzw                ; cb1[4].xxyz=unity_WorldToObject[0], cb0[70].xxxx=unity_MatrixInvV[0]
00297: mad r0.yzw, cb1[6].xxyz, cb0[70].zzzz, r0.yyzw                ; cb1[6].xxyz=unity_WorldToObject[2], cb0[70].zzzz=unity_MatrixInvV[0]
00308: mad r0.yzw, cb1[7].xxyz, cb0[70].wwww, r0.yyzw                ; cb1[7].xxyz=unity_WorldToObject[3], cb0[70].wwww=unity_MatrixInvV[0]
00319: dp3 r2.x, r0.yzwy, v2.xyzx
00326: mul r0.yzw, cb0[71].yyyy, cb1[5].xxyz                         ; cb0[71].yyyy=unity_MatrixInvV[1], cb1[5].xxyz=unity_WorldToObject[1]
00335: mad r0.yzw, cb1[4].xxyz, cb0[71].xxxx, r0.yyzw                ; cb1[4].xxyz=unity_WorldToObject[0], cb0[71].xxxx=unity_MatrixInvV[1]
00346: mad r0.yzw, cb1[6].xxyz, cb0[71].zzzz, r0.yyzw                ; cb1[6].xxyz=unity_WorldToObject[2], cb0[71].zzzz=unity_MatrixInvV[1]
00357: mad r0.yzw, cb1[7].xxyz, cb0[71].wwww, r0.yyzw                ; cb1[7].xxyz=unity_WorldToObject[3], cb0[71].wwww=unity_MatrixInvV[1]
00368: dp3 r2.y, r0.yzwy, v2.xyzx
00375: mul r0.yzw, cb0[72].yyyy, cb1[5].xxyz                         ; cb0[72].yyyy=unity_MatrixInvV[2], cb1[5].xxyz=unity_WorldToObject[1]
00384: mad r0.yzw, cb1[4].xxyz, cb0[72].xxxx, r0.yyzw                ; cb1[4].xxyz=unity_WorldToObject[0], cb0[72].xxxx=unity_MatrixInvV[2]
00395: mad r0.yzw, cb1[6].xxyz, cb0[72].zzzz, r0.yyzw                ; cb1[6].xxyz=unity_WorldToObject[2], cb0[72].zzzz=unity_MatrixInvV[2]
00406: mad r0.yzw, cb1[7].xxyz, cb0[72].wwww, r0.yyzw                ; cb1[7].xxyz=unity_WorldToObject[3], cb0[72].wwww=unity_MatrixInvV[2]
00417: dp3 r2.z, r0.yzwy, v2.xyzx
00424: dp3 r0.y, r2.xyzx, r2.xyzx
00431: rsq r0.y, r0.y
00436: mul r0.yzw, r0.yyyy, r2.xxyz
00443: mov r2.x, cb0[62].z                                           ; cb0[62].z=glstate_matrix_projection[0]
00449: mov r2.y, cb0[63].z                                           ; cb0[63].z=glstate_matrix_projection[1]
00455: mov r2.z, cb0[64].z                                           ; cb0[64].z=glstate_matrix_projection[2]
00461: dp3 r1.w, r2.xyzx, r0.yzwy
00468: lt r2.x, imm32(0x00000000; f32=0), r1.w
00475: lt r1.w, r1.w, imm32(0x00000000; f32=0)
00482: iadd r1.w, r2[operand_ext=0x00000041].x, r1.w
00490: itof r1.w, r1.w
00495: max r1.w, r1.w, imm32(0x00000000; f32=0)
00502: mad r0.x, r0.x, r1.w, cb2[5].x                                ; cb2[5].x=_ZBias
00512: mul r0.x, r0[operand_ext=0x00000041].x, cb0[313].y            ; cb0[313].y=_CameraClipBias
00521: mul r2.xyzw, r1.yyyy, cb0[79].xyzw                            ; cb0[79].xyzw=unity_MatrixVP[1]
00529: mad r2.xyzw, cb0[78].xyzw, r1.xxxx, r2.xyzw                   ; cb0[78].xyzw=unity_MatrixVP[0]
00539: mad r2.xyzw, cb0[80].xyzw, r1.zzzz, r2.xyzw                   ; cb0[80].xyzw=unity_MatrixVP[2]
00549: mov o1.xyz, r1.xyzx
00554: add r1.xyzw, r2.xyzw, cb0[81].xyzw                            ; cb0[81].xyzw=unity_MatrixVP[3]
00562: div r0.x, r0.x, r1.w
00569: add o0.z, r0.x, r1.z
00576: mov r2.x, cb0[62].x                                           ; cb0[62].x=glstate_matrix_projection[0]
00582: mov r2.yw, cb0[64].xxxy                                       ; cb0[64].xxxy=glstate_matrix_projection[2]
00588: dp2 r0.x, r2.xyxx, r0.ywyy
00595: mov r2.z, cb0[63].y                                           ; cb0[63].y=glstate_matrix_projection[1]
00601: dp2 r0.y, r2.zwzz, r0.zwzz
00608: mov r0.z, cb2[11].x                                           ; cb2[11].x=_CharacterIndex
00614: sample_l r2.xyzw, v1.xyxx, t0.xyzw, s0, cb0[173+(r0.z)].y     ; t0=TEX:_OutlineTex, s0=SAMPLER:_OutlineTex
00628: mul r0.w, r2.x, cb2[6].x                                      ; cb2[6].x=_OutlineWidth
00636: mul r0.z, r0.w, cb0[173+(r0.z)].x
00646: mad o0.xy, r0.xyxx, r0.zzzz, r1.xyxx
00655: mov o0.w, r1.w
00660: ret 
