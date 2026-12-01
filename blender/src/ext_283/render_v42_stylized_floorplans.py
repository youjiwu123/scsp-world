"""Generate publication-grade stylized v42 283-Office architectural floorplans in 3 visual styles:
  - A (anime):     日系设定集 / 动漫手账风 (warm cream paper, soft pastel gouache, mahogany balconies, minimalist furniture)
  - B (blueprint): 建筑蓝图 / 夜间 HUD 科技风 (deep Prussian navy, cyan technical grid, luminous walls & accents)
  - C (editorial): 建筑杂志极简风 (crisp white monograph, bold charcoal poché walls, restrained Morandi sealed-room hierarchy)

Outputs in D:/283_World/docs/step0/v40_refs/floorplans_styled/:
  - floorplans_showcase.html (100% offline interactive 3-style floorplan viewer)
  - v42_poster_A_anime_4in1.png     (3200 x 2160)
  - v42_poster_B_blueprint_4in1.png (3200 x 2160)
  - v42_poster_C_editorial_4in1.png (3200 x 2160)
  - v42_plan_{A|B|C}_{1F|2F|3F|RF}.png (1800 x 2100 each)

Also exposes `FLOORPLAN_ENGINE_JS` so both interactive 3D HTML viewers share the EXACT same
architectural SVG drawing engine!
"""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys

OUT_DIR = pathlib.Path(r"D:\283_World\docs\step0\v40_refs\floorplans_styled")
CHROME_EXE = pathlib.Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")

# Shared pure-JS architectural vector floorplan engine (zero external deps!)
FLOORPLAN_ENGINE_JS = r"""
  // ==================== Architectural Stylized SVG Floorplan Engine (v42) ====================
  const FP_THEMES = {
    anime: {
      id: 'anime', name: '设定集', fullName: '风格 A · 日系设定集 / 动漫手账风',
      paperBg: '#faf6ee', cardBg: '#f6efe2', gridMinor: 'rgba(139,115,85,0.10)', gridMajor: 'rgba(139,115,85,0.19)',
      shadowCol: 'rgba(68,52,38,0.12)', bodyFill: '#fffdf9',
      wallExt: '#3b312b', wallInt: '#5c4d43', winBg: '#fffdf9', winGlass: '#5b9ec4',
      doorStroke: '#8c6244', doorArc: 'rgba(140,98,68,0.48)',
      balFill: '#d8a58e', balStroke: '#7d4d3e', balWood: 'rgba(125,77,62,0.28)',
      terraceFill: '#efe3cf', terraceStroke: '#8d7964',
      eaveFill: '#d88473', eaveLine: 'rgba(122,49,38,0.35)',
      furnStroke: 'rgba(71,56,46,0.42)', furnFill: 'rgba(255,252,245,0.58)',
      stairStroke: '#5b4b7a', stairArrow: '#6d28d9',
      mirrorCol: '#0284c7', textMain: '#2b231e', textSub: '#6b5c50',
      dimCol: '#786758', northCol: '#c2410c', accentCol: '#d9534f',
      camCol: '#2563eb', camCone: 'rgba(37,99,235,0.16)', routeCol: '#ea580c',
      badgeBg: 'rgba(194,65,12,0.14)', badgeTxt: '#9a3412',
      dockBg: 'rgba(250,246,238,0.96)', dockBorder: 'rgba(120,103,88,0.22)', dockTabBg: '#f2eadb',
      rooms: {
        s_pet:'#d6ecfa', s_clean:'#f9dbe7', s_book:'#d8f1dc', s_shoe:'#fcf0c2', s_sw:'#f3e6cf', s_wc1:'#d4f2ed',
        r_0551:'#e4dcf9', r_s1f:'#cce8fa',
        r_0010:'#f9d5e5', r_0010_p:'#f6c7dc', r_0010_c:'#f1d9f7', r_p21:'#fde1c4', r_p21_v:'#fde9d4',
        r_foyer:'#e9dbfa', r_2f_sw:'#fbf0c4', r_2f_se:'#d6f3e4', t_2f_sw:'#efe1ca',
        r_3f_nw:'#d8f3de', r_pres:'#fcedb5', r_dance:'#cef2e1', r_s3f:'#cbeee7', r_3f_st:'#faf0c8', t_3f_sw:'#efe1ca',
        rf_deck:'#f6c99b', rf_ac:'#d8dfe6', rf_eave:'#e49584'
      }
    },
    blueprint: {
      id: 'blueprint', name: '蓝图', fullName: '风格 B · 建筑蓝图 / 夜间 HUD 科技风',
      paperBg: '#0b192c', cardBg: '#081322', gridMinor: 'rgba(56,189,248,0.09)', gridMajor: 'rgba(56,189,248,0.20)',
      shadowCol: 'rgba(2,6,14,0.55)', bodyFill: '#10243e',
      wallExt: '#e0f2fe', wallInt: '#7dd3fc', winBg: '#0b192c', winGlass: '#38bdf8',
      doorStroke: '#7dd3fc', doorArc: 'rgba(125,211,252,0.45)',
      balFill: 'rgba(244,114,182,0.16)', balStroke: '#93c5fd', balWood: 'rgba(147,197,253,0.22)',
      terraceFill: 'rgba(56,189,248,0.12)', terraceStroke: '#7dd3fc',
      eaveFill: 'rgba(251,113,133,0.24)', eaveLine: 'rgba(253,164,175,0.42)',
      furnStroke: 'rgba(186,230,253,0.48)', furnFill: 'rgba(14,116,144,0.22)',
      stairStroke: '#c4b5fd', stairArrow: '#a78bfa',
      mirrorCol: '#38bdf8', textMain: '#f0f9ff', textSub: '#93c5fd',
      dimCol: '#60a5fa', northCol: '#38bdf8', accentCol: '#38bdf8',
      camCol: '#38bdf8', camCone: 'rgba(56,189,248,0.24)', routeCol: '#fb923c',
      badgeBg: 'rgba(56,189,248,0.22)', badgeTxt: '#bae6fd',
      dockBg: 'rgba(11,25,44,0.95)', dockBorder: 'rgba(56,189,248,0.28)', dockTabBg: '#0f223b',
      rooms: {
        s_pet:'rgba(56,189,248,0.18)', s_clean:'rgba(244,114,182,0.18)', s_book:'rgba(52,211,153,0.18)',
        s_shoe:'rgba(250,204,21,0.16)', s_sw:'rgba(148,163,184,0.16)', s_wc1:'rgba(45,212,191,0.18)',
        r_0551:'rgba(167,139,250,0.28)', r_s1f:'rgba(56,189,248,0.28)',
        r_0010:'rgba(244,114,182,0.28)', r_0010_p:'rgba(236,72,153,0.24)', r_0010_c:'rgba(217,70,239,0.22)',
        r_p21:'rgba(251,146,60,0.28)', r_p21_v:'rgba(251,146,60,0.20)',
        r_foyer:'rgba(192,132,252,0.22)', r_2f_sw:'rgba(250,204,21,0.14)', r_2f_se:'rgba(52,211,153,0.15)', t_2f_sw:'rgba(56,189,248,0.14)',
        r_3f_nw:'rgba(74,222,128,0.15)', r_pres:'rgba(250,204,21,0.18)', r_dance:'rgba(52,211,153,0.24)',
        r_s3f:'rgba(45,212,191,0.28)', r_3f_st:'rgba(148,163,184,0.16)', t_3f_sw:'rgba(56,189,248,0.14)',
        rf_deck:'rgba(251,146,60,0.22)', rf_ac:'rgba(148,163,184,0.28)', rf_eave:'rgba(248,113,113,0.25)'
      }
    },
    editorial: {
      id: 'editorial', name: '期刊', fullName: '风格 C · 建筑杂志极简风（官方实景分级）',
      paperBg: '#ffffff', cardBg: '#f8fafc', gridMinor: 'rgba(15,23,42,0.04)', gridMajor: 'rgba(15,23,42,0.09)',
      shadowCol: 'rgba(15,23,42,0.08)', bodyFill: '#ffffff',
      wallExt: '#18181b', wallInt: '#52525b', winBg: '#ffffff', winGlass: '#0f172a',
      doorStroke: '#52525b', doorArc: 'rgba(82,82,91,0.40)',
      balFill: '#e4e4e7', balStroke: '#3f3f46', balWood: 'rgba(63,63,70,0.20)',
      terraceFill: '#f4f4f5', terraceStroke: '#71717a',
      eaveFill: '#e4d8d5', eaveLine: 'rgba(82,82,91,0.26)',
      furnStroke: 'rgba(39,39,42,0.36)', furnFill: 'rgba(255,255,255,0.65)',
      stairStroke: '#3f3f46', stairArrow: '#18181b',
      mirrorCol: '#18181b', textMain: '#18181b', textSub: '#71717a',
      dimCol: '#52525b', northCol: '#dc2626', accentCol: '#dc2626',
      camCol: '#2563eb', camCone: 'rgba(37,99,235,0.15)', routeCol: '#ea580c',
      badgeBg: 'rgba(24,24,27,0.09)', badgeTxt: '#27272a',
      dockBg: 'rgba(255,255,255,0.96)', dockBorder: 'rgba(24,24,27,0.14)', dockTabBg: '#f4f4f5',
      rooms: {
        // Restrained editorial hierarchy: ONLY 5 sealed official 3D rooms get muted Morandi color washes!
        s_pet:'#f4f4f5', s_clean:'#f4f4f5', s_book:'#f4f4f5', s_shoe:'#f4f4f5', s_sw:'#fafafa', s_wc1:'#f4f4f5',
        r_0551:'#e2dcf0', r_s1f:'#d6e6f0',
        r_0010:'#f0d4df', r_0010_p:'#ebd0db', r_0010_c:'#f4dfea', r_p21:'#f2dac6', r_p21_v:'#f6e4d5',
        r_foyer:'#f1eff7', r_2f_sw:'#f4f4f5', r_2f_se:'#f4f4f5', t_2f_sw:'#fafafa',
        r_3f_nw:'#f4f4f5', r_pres:'#f7f5ee', r_dance:'#e4efe9', r_s3f:'#d2e8e4', r_3f_st:'#f4f4f5', t_3f_sw:'#fafafa',
        rf_deck:'#f2e2d2', rf_ac:'#e4e4e7', rf_eave:'#e5dbd8'
      }
    }
  };

  // Rooms per floor with exact v42 geometry + sealed flag + sub-labels + camera targets
  const FP_ROOMS = {
    0: [
      { id:'s_pet',   ck:'s_pet',   nm:'宠物店',     sub:'1F 西北',   poly:[[-2.87,0.8],[2.51,0.8],[2.51,3.66],[-2.87,3.66]], cam:{yaw:2.0,pitch:0.25,dist:24,t:[0,2.2,1.6]} },
      { id:'s_clean', ck:'s_clean', nm:'干洗店',     sub:'1F 东北',   poly:[[4.21,-4.68],[11.68,-4.68],[11.68,3.66],[4.21,3.66]], cam:{yaw:1.3,pitch:0.28,dist:26,t:[8,0.5,1.6]} },
      { id:'s_shoe',  ck:'s_shoe',  nm:'靴屋',       sub:'1F 西中',   poly:[[-2.87,-3.72],[2.51,-3.72],[2.51,-0.80],[-2.87,-0.80]], cam:{yaw:2.7,pitch:0.25,dist:22,t:[-0.5,-2.2,1.6]} },
      { id:'s_book',  ck:'s_book',  nm:'本 书店',    sub:'1F 西南',   poly:[[-2.87,-9.72],[2.51,-9.72],[2.51,-3.72],[-2.87,-3.72]], cam:{yaw:2.8,pitch:0.25,dist:24,t:[-0.2,-6.5,1.6]} },
      { id:'s_sw',    ck:'s_sw',    nm:'1F 避雨门廊', sub:'敞开入口',  poly:[[-3.05,-13.42],[2.05,-13.42],[2.05,-10.59],[-3.05,-10.59]], cam:{yaw:-2.4,pitch:0.26,dist:20,t:[-0.5,-12.0,1.6]} },
      { id:'r_0551',  ck:'r_0551',  nm:'0551 楼梯',  sub:'官方3D', sealed:true, poly:[[6.48,-7.90],[11.68,-7.90],[11.68,-4.68],[6.48,-4.68]], cam:{yaw:-0.7,pitch:0.35,dist:25,t:[9,-6.3,2.0]} },
      { id:'r_s1f',   ck:'r_s1f',   nm:'1F 仓库',      sub:'官方封板', sealed:true, poly:[[6.48,-11.46],[11.68,-11.46],[11.68,-7.90],[6.48,-7.90]], cam:{yaw:-0.75,pitch:0.32,dist:24,t:[9,-9.6,1.6]} },
      { id:'s_se1',   ck:'s_wc1',   nm:'1F 东南预留间', sub:'待定', poly:[[6.48,-13.24],[11.68,-13.24],[11.68,-11.46],[6.48,-11.46]], cam:{yaw:-0.9,pitch:0.30,dist:22,t:[9.0,-12.3,1.6]} }
    ],
    1: [
      { id:'r_0010',  ck:'r_0010',   nm:'0010 大办公室', sub:'官方3D · 283窗', sealed:true, poly:[[-2.88,-3.39],[2.62,-3.39],[2.62,3.66],[-2.88,3.66]], cam:{yaw:2.2,pitch:0.32,dist:24,t:[0,0.2,4.5]} },
      { id:'r_0010',  ck:'r_0010_p', nm:'茶水间',        sub:'官方3D', sealed:true, poly:[[2.62,-0.79],[6.35,-0.79],[6.35,2.80],[2.62,2.80]], cam:{yaw:1.6,pitch:0.35,dist:22,t:[4.4,1.0,4.5]} },
      { id:'r_0010',  ck:'r_0010_c', nm:'0010 南走廊',   sub:'', rot:true, sealed:true, poly:[[2.62,-13.24],[4.75,-13.24],[4.75,-0.79],[2.62,-0.79]], cam:{yaw:-1.6,pitch:0.42,dist:26,t:[3.7,-7.0,4.5]} },
      { id:'r_p21',   ck:'r_p21',    nm:'P2.1 会议室',   sub:'官方封板3D', sealed:true, poly:[[6.48,-4.68],[11.68,-4.68],[11.68,3.66],[6.48,3.66],[6.48,-0.79],[4.75,-0.79],[4.75,-3.67],[6.48,-3.67]], cx:9.08, cy:-0.51, cam:{yaw:0.85,pitch:0.34,dist:25,t:[9.0,-0.5,4.5]} },
      { id:'r_foyer', ck:'r_foyer',  nm:'沉降玄关',      sub:'', rot:true, poly:[[4.75,-7.90],[6.48,-7.90],[6.48,-3.67],[4.75,-3.67]], cam:{yaw:-0.9,pitch:0.40,dist:22,t:[5.6,-5.8,4.5]} },
      { id:'r_0551',  ck:'r_0551',   nm:'0551 楼梯',     sub:'官方3D', sealed:true, poly:[[6.48,-7.90],[11.68,-7.90],[11.68,-4.68],[6.48,-4.68]], cam:{yaw:-0.7,pitch:0.35,dist:24,t:[9.0,-6.3,4.5]} },
      { id:'r_2f_sw', ck:'r_2f_sw',  nm:'2F 西南区',     sub:'48 ㎡', poly:[[-2.87,-12.11],[2.60,-12.11],[2.60,-3.40],[-2.87,-3.40]], cam:{yaw:-2.5,pitch:0.34,dist:25,t:[-0.2,-7.8,4.5]} },
      { id:'r_2f_se', ck:'r_2f_se',  nm:'2F 东南区',     sub:'37 ㎡', poly:[[4.76,-13.24],[11.68,-13.24],[11.68,-7.92],[4.76,-7.92]], cam:{yaw:-0.8,pitch:0.34,dist:24,t:[8.2,-10.5,4.5]} },
      { id:'t_2f_sw', ck:'t_2f_sw',  nm:'2F 西南露台',   sub:'', small:true, poly:[[-3.05,-13.42],[2.05,-13.42],[2.05,-12.29],[-3.05,-12.29]], cam:{yaw:-2.35,pitch:0.28,dist:18,t:[-0.5,-12.8,4.0]} }
    ],
    2: [
      { id:'r_3f_nw', ck:'r_3f_nw',  nm:'3F 西北大房',   sub:'60 ㎡', poly:[[-2.87,-1.82],[6.46,-1.82],[6.46,4.56],[-0.76,4.56],[-0.76,3.66],[-2.87,3.66]], cam:{yaw:2.2,pitch:0.36,dist:25,t:[2.0,1.2,7.5]} },
      { id:'r_pres',  ck:'r_pres',   nm:'3F 社长室',     sub:'0130', poly:[[6.48,-4.68],[11.68,-4.68],[11.68,4.56],[6.48,4.56]], cam:{yaw:0.85,pitch:0.35,dist:25,t:[9.0,0.0,7.5]} },
      { id:'r_dance', ck:'r_dance',  nm:'3F 练舞室',     sub:'7.2×6.3m · 南镜墙', poly:[[-2.85,-10.37],[4.35,-10.37],[4.35,-4.07],[-2.85,-4.07]], cam:{yaw:-2.6,pitch:0.34,dist:24,t:[0.8,-7.2,7.5]} },
      { id:'r_0551',  ck:'r_0551',   nm:'0551 楼梯',     sub:'官方3D', sealed:true, poly:[[6.48,-7.90],[11.68,-7.90],[11.68,-4.68],[6.48,-4.68]], cam:{yaw:-0.7,pitch:0.36,dist:24,t:[9.0,-6.3,7.5]} },
      { id:'r_s3f',   ck:'r_s3f',    nm:'3F 仓库',       sub:'官方封板', sealed:true, poly:[[7.32,-13.24],[11.68,-13.24],[11.68,-8.02],[7.32,-8.02]], cam:{yaw:-0.75,pitch:0.34,dist:24,t:[9.5,-10.6,7.5]} },
      { id:'r_3f_st', ck:'r_3f_st',  nm:'3F 附房',       sub:'', rot:true, poly:[[2.23,-13.24],[4.35,-13.24],[4.35,-10.37],[2.23,-10.37]], cam:{yaw:-1.4,pitch:0.36,dist:20,t:[3.3,-11.8,7.5]} },
      { id:'t_3f_sw', ck:'t_3f_sw',  nm:'3F 西南露台',   sub:'', small:true, poly:[[-3.05,-12.29],[2.05,-12.29],[2.05,-10.59],[-3.05,-10.59]], cam:{yaw:-2.4,pitch:0.34,dist:19,t:[-0.5,-11.4,7.2]} }
    ],
    3: [
      { id:'rf_deck', ck:'rf_deck',  nm:'L 形橙砖天台',  sub:'100% 对标游戏实拍', poly:[[-2.15,-9.69],[2.95,-9.69],[2.95,-12.52],[10.96,-12.52],[10.96,2.94],[-2.15,2.94]], cx:2.4, cy:-2.8, cam:{yaw:-2.15,pitch:0.52,dist:22,t:[4.0,-5.0,10.0]} },
      { id:'r_0551',  ck:'r_0551',   nm:'0551 塔屋',     sub:'楼梯出屋面', sealed:true, poly:[[6.48,-7.90],[11.68,-7.90],[11.68,-4.68],[6.48,-4.68]], cam:{yaw:-0.8,pitch:0.45,dist:20,t:[9.0,-6.3,10.5]} },
      { id:'rf_ac',   ck:'rf_ac',    nm:'3 台立式冷机',  sub:'', small:true, poly:[[7.10,-11.07],[10.65,-11.07],[10.65,-8.27],[7.10,-8.27]], cy:-11.65, cam:{yaw:-1.2,pitch:0.45,dist:18,t:[8.8,-9.6,10.2]} },
      { id:'rf_eave', ck:'rf_eave',  nm:'北红瓦斜帽檐',  sub:'', small:true, poly:[[-0.76,3.96],[11.98,3.96],[11.98,5.32],[-0.76,5.32]], cam:{yaw:1.5,pitch:0.35,dist:24,t:[5.5,4.6,9.8]} }
    ]
  };

  // Exact v42 exterior windows: [axis('h'|'v'), fixedCoord, spanA, spanB, highlight?]
  const FP_WINDOWS = {
    0: [
      ['h', 3.844, -2.52, 2.50], ['h', 3.844, 4.46, 11.04],
      ['v', -3.053, -0.42, 0.70], ['v', -3.053, 0.88, 2.00], ['v', -3.053, 2.18, 3.30],
      ['h', -13.420, 5.10, 6.50], ['h', -13.420, 7.52, 11.34],
      ['v', 11.860, -10.59, -8.77], ['v', 11.860, -6.85, -5.85]
    ],
    1: [
      ['h', 3.844, -1.95, 2.15, true], ['h', 3.844, 3.45, 5.25], ['h', 3.844, 7.15, 10.75],
      ['v', -3.053, 0.37, 2.72, true], ['v', -3.053, -2.88, -0.52, true],
      ['v', -3.053, -6.37, -4.57], ['v', -3.053, -8.77, -6.97],
      ['h', -12.290, -1.50, 1.10], ['h', -13.420, 5.10, 6.50], ['h', -13.420, 7.52, 11.34],
      ['v', 11.860, -1.25, 3.12], ['v', 11.860, -4.22, -2.08], ['v', 11.860, -6.85, -5.85], ['v', 11.860, -10.59, -8.77]
    ],
    2: [
      ['h', 4.744, -0.45, 5.85], ['h', 4.744, 7.10, 10.70],
      ['v', -3.053, 1.13, 2.78], ['v', -3.053, -1.17, 0.48],
      ['v', -3.053, -6.77, -4.62, true], ['v', -3.053, -9.82, -7.67, true],
      ['h', -13.420, 5.10, 6.50], ['h', -13.420, 7.52, 11.34],
      ['v', 11.860, 0.12, 3.12], ['v', 11.860, -11.00, -10.44]
    ],
    3: []
  };

  // Architectural door swings: [hx, hy, radius, startDeg, endDeg] (world coords, +X east, +Y north)
  const FP_DOORS = {
    0: [
      [2.05, -12.60, 1.15, 0, 90],      // 1F SW main red entrance door
      [2.85, 3.84, 0.90, -90, 0],       // 1F north dark arcade entry
      [6.48, -6.80, 0.95, 90, 180],     // 0551 1F stairwell door
      [6.48, -9.20, 0.90, -90, 0],      // 1F store door
      [6.48, -12.75, 0.84, 0, 90]       // 1F SE reserved room door (opens from corridor, clear of sealed store!)
    ],
    1: [
      [2.62, 1.10, 0.92, 90, 180],      // 0010 office <-> pantry
      [2.62, -2.10, 0.90, -90, 0],      // 0010 office <-> south corridor
      [4.75, -5.60, 0.92, 0, 90],       // corridor <-> sunken foyer
      [6.48, -6.80, 0.95, 90, 180],     // foyer <-> 0551 stairwell
      [4.75, -2.75, 0.92, 0, 90],       // 0010 south corridor -> P2.1 L-shaped vestibule
      [-3.05, -10.95, 0.95, 0, 90]      // 2F SW terrace door
    ],
    2: [
      [-3.05, -3.05, 1.00, 0, 90],      // 3F west mahogany balcony door
      [4.35, -4.85, 0.92, 90, 180],     // 3F dance studio door
      [6.48, -6.80, 0.95, 90, 180],     // 0551 3F landing door
      [6.48, -1.80, 0.92, 0, 90],       // 3F president room door
      [7.32, -9.20, 0.88, 0, 90]        // 3F store door
    ],
    3: [
      [6.48, -6.80, 0.95, 90, 180]      // RF penthouse exit door
    ]
  };

  const FP_FL_NAMES = ['1F 商铺与入口', '2F 283 主办公层', '3F 练舞室与社长室', 'RF 屋顶 L 形天台'];
  const FP_FL_TAGS  = ['1F · GROUND FLOOR', '2F · 283 PRODUCTION', '3F · DANCE & PRESIDENT', 'RF · ROOFTOP DECK'];

  // World -> SVG transform: World X[-6.0..13.8] (19.8m), World Y[-15.4..7.6] (23.0m)
  const fpX = x => +(x + 6.0).toFixed(2);
  const fpY = y => +(7.6 - y).toFixed(2);

  function buildFloorplanSVG(fl, themeKey, opts) {
    const T = FP_THEMES[themeKey] || FP_THEMES.anime;
    const o = opts || {};
    const uid = `fp_${fl}_${themeKey}_${o.uid || 'live'}`;
    const XW = -3.053, XE = 11.860, Y0 = 3.844, YS = -13.420, Y0_3F = 4.744;
    const SET_X = 2.047, SET2_Y = -12.290, SET3_Y = -10.590;
    const X_BAL_W = -4.203, Y_BAL2_N = 4.994, Y_BAL3_N = 5.694;

    const polyStr = pts => pts.map(p => `${fpX(p[0])},${fpY(p[1])}`).join(' ');

    let outline;
    if (fl === 0) outline = [[XW,YS],[XE,YS],[XE,Y0],[XW,Y0]];
    else if (fl === 1) outline = [[SET_X,YS],[XE,YS],[XE,Y0],[XW,Y0],[XW,SET2_Y],[SET_X,SET2_Y]];
    else if (fl === 2) outline = [[SET_X,YS],[XE,YS],[XE,Y0_3F],[-0.76,Y0_3F],[-0.76,Y0],[XW,Y0],[XW,SET3_Y],[SET_X,SET3_Y]];
    else outline = [[SET_X,YS],[XE,YS],[XE,Y0],[XW,Y0],[XW,SET3_Y],[SET_X,SET3_Y]];

    let s = `<svg viewBox="0 0 19.8 23.2" xmlns="http://www.w3.org/2000/svg" class="fp-svg fp-theme-${T.id}">`;

    // Defs: subtle grid pattern + orange rooftop tile pattern + wood plank hatch + blueprint glow
    s += `<defs>`;
    s += `<pattern id="${uid}_grid" width="1" height="1" patternUnits="userSpaceOnUse">
            <path d="M 1 0 L 0 0 0 1" fill="none" stroke="${T.gridMinor}" stroke-width="0.045"/>
          </pattern>`;
    s += `<pattern id="${uid}_grid5" width="5" height="5" patternUnits="userSpaceOnUse">
            <rect width="5" height="5" fill="url(#${uid}_grid)"/>
            <path d="M 5 0 L 0 0 0 5" fill="none" stroke="${T.gridMajor}" stroke-width="0.065"/>
          </pattern>`;
    s += `<pattern id="${uid}_rftile" width="0.85" height="0.85" patternUnits="userSpaceOnUse">
            <path d="M 0.85 0 L 0 0 0 0.85" fill="none" stroke="${T.id==='blueprint'?'rgba(251,146,60,0.28)':'rgba(154,78,34,0.18)'}" stroke-width="0.045"/>
          </pattern>`;
    s += `<pattern id="${uid}_wood" width="0.45" height="0.45" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <line x1="0" y1="0" x2="0" y2="0.45" stroke="${T.balWood}" stroke-width="0.07"/>
          </pattern>`;
    s += `<pattern id="${uid}_eave" width="0.55" height="0.55" patternUnits="userSpaceOnUse">
            <line x1="0" y1="0" x2="0" y2="0.55" stroke="${T.eaveLine}" stroke-width="0.08"/>
          </pattern>`;
    s += `</defs>`;

    // Background paper & architectural grid
    s += `<rect x="0" y="0" width="19.8" height="23.2" fill="${T.paperBg}" rx="0.35"/>`;
    s += `<rect x="0.35" y="0.35" width="19.1" height="22.5" fill="url(#${uid}_grid5)" stroke="${T.gridMajor}" stroke-width="0.06" rx="0.25"/>`;

    // Street / orientation captions
    s += `<text x="${fpX(4.4)}" y="1.05" text-anchor="middle" font-size="0.58" font-weight="700" letter-spacing="0.08" fill="${T.northCol}">▲ 北 · 正面主街（00018 街口视角）</text>`;
    s += `<text x="0.90" y="${fpY(-4.8)}" text-anchor="middle" font-size="0.52" font-weight="600" letter-spacing="0.06" fill="${T.textSub}" transform="rotate(-90 0.90 ${fpY(-4.8)})">← 西侧商业街</text>`;

    // Dimension lines (top width 14.913m, right depth 17.264m) - architectural detail
    s += `<g class="detail-fine" stroke="${T.dimCol}" stroke-width="0.055" fill="${T.dimCol}" opacity="0.82">`;
    const dimY = fpY(6.15);
    s += `<line x1="${fpX(XW)}" y1="${dimY}" x2="${fpX(XE)}" y2="${dimY}"/>`;
    s += `<line x1="${fpX(XW)}" y1="${dimY-0.25}" x2="${fpX(XW)}" y2="${dimY+0.25}"/>`;
    s += `<line x1="${fpX(XE)}" y1="${dimY-0.25}" x2="${fpX(XE)}" y2="${dimY+0.25}"/>`;
    s += `<rect x="${fpX(4.4)-1.55}" y="${dimY-0.28}" width="3.10" height="0.52" fill="${T.paperBg}" stroke="none"/>`;
    s += `<text x="${fpX(4.4)}" y="${dimY+0.15}" text-anchor="middle" font-size="0.46" font-family="ui-monospace,Consolas,monospace" stroke="none">14.913 m</text>`;
    const dimX = fpX(12.95);
    s += `<line x1="${dimX}" y1="${fpY(Y0)}" x2="${dimX}" y2="${fpY(YS)}"/>`;
    s += `<line x1="${dimX-0.25}" y1="${fpY(Y0)}" x2="${dimX+0.25}" y2="${fpY(Y0)}"/>`;
    s += `<line x1="${dimX-0.25}" y1="${fpY(YS)}" x2="${dimX+0.25}" y2="${fpY(YS)}"/>`;
    s += `<rect x="${dimX-0.30}" y="${fpY(-4.8)-1.45}" width="0.60" height="2.90" fill="${T.paperBg}" stroke="none"/>`;
    s += `<text x="${dimX+0.14}" y="${fpY(-4.8)}" text-anchor="middle" font-size="0.46" font-family="ui-monospace,Consolas,monospace" stroke="none" transform="rotate(90 ${dimX} ${fpY(-4.8)})">17.264 m</text>`;
    s += `</g>`;

    // Exterior Balconies & Overhangs (drawn under main walls)
    if (fl === 1) {
      // 2F North mahogany balcony + NW chamfer + West walkway + Cleaning belt + SE balcony
      const bal2N = [[3.85,Y0],[3.85,Y_BAL2_N],[-3.053,Y_BAL2_N],[X_BAL_W+0.08,Y0],[XW,Y0]];
      const walk2W = [[X_BAL_W+0.10,YS],[XW,YS],[XW,Y0],[X_BAL_W+0.10,Y0]];
      s += `<polygon points="${polyStr(walk2W)}" fill="${T.terraceFill}" stroke="${T.terraceStroke}" stroke-width="0.09" stroke-dasharray="0.28 0.16"/>`;
      s += `<polygon points="${polyStr(bal2N)}" fill="${T.balFill}" stroke="${T.balStroke}" stroke-width="0.11"/>`;
      s += `<polygon points="${polyStr(bal2N)}" fill="url(#${uid}_wood)" pointer-events="none"/>`;
      // 4 wall sconces on north edge
      s += `<g class="detail-fine">`;
      for (const lx of [1.76, 0.505, -0.75, -2.005]) {
        s += `<circle cx="${fpX(lx)}" cy="${fpY(Y_BAL2_N+0.12)}" r="0.15" fill="${T.id==='blueprint'?'#fde047':'#f59e0b'}" stroke="${T.wallExt}" stroke-width="0.05"/>`;
      }
      s += `</g>`;
      // SE narrow balcony
      s += `<rect x="${fpX(7.35)}" y="${fpY(YS)}" width="${(11.68-7.35).toFixed(2)}" height="0.65" fill="${T.terraceFill}" stroke="${T.terraceStroke}" stroke-width="0.08"/>`;
    } else if (fl === 2) {
      // 3F Full wraparound mahogany balcony + SW terrace + SE balcony
      const bal3 = [[-0.62,Y_BAL3_N],[-2.853,Y_BAL3_N],[X_BAL_W,4.344],[X_BAL_W,SET2_Y],[SET_X,SET2_Y],[SET_X,SET3_Y],[XW,SET3_Y],[XW,Y0],[-0.62,Y0]];
      s += `<polygon points="${polyStr(bal3)}" fill="${T.balFill}" stroke="${T.balStroke}" stroke-width="0.11"/>`;
      s += `<polygon points="${polyStr(bal3)}" fill="url(#${uid}_wood)" pointer-events="none"/>`;
      s += `<rect x="${fpX(7.35)}" y="${fpY(YS)}" width="${(11.68-7.35).toFixed(2)}" height="0.65" fill="${T.terraceFill}" stroke="${T.terraceStroke}" stroke-width="0.08"/>`;
    }

    // Subtle soft drop shadow under main building footprint
    s += `<polygon points="${polyStr(outline)}" transform="translate(0.22,0.24)" fill="${T.shadowCol}"/>`;
    // Building interior base plate
    s += `<polygon points="${polyStr(outline)}" fill="${T.bodyFill}" stroke="none"/>`;

    // Room clickable polygons
    const rooms = FP_ROOMS[fl];
    for (const r of rooms) {
      const fillCol = T.rooms[r.ck] || T.bodyFill;
      const act = o.activeRoom && o.activeRoom === r.id ? ' active' : '';
      s += `<g class="plan-room${act}" data-rid="${r.id}">`;
      s += `<polygon points="${polyStr(r.poly)}" fill="${fillCol}" stroke="${T.wallInt}" stroke-width="0.11"/>`;
      if (r.id === 'rf_deck') {
        s += `<polygon points="${polyStr(r.poly)}" fill="url(#${uid}_rftile)" pointer-events="none"/>`;
      } else if (r.id === 'rf_eave') {
        s += `<polygon points="${polyStr(r.poly)}" fill="url(#${uid}_eave)" pointer-events="none"/>`;
      }
      s += `</g>`;
    }

    // ==================== Canonical Architectural Details Layer (.detail-fine) ====================
    s += `<g class="detail-fine" pointer-events="none">`;

    // 0551 Double-Flight Stairwell (1F / 2F / 3F)
    if (fl <= 2) {
      const stX0 = 6.55, stX1 = 10.15, stXm = 11.60, stY0 = -7.84, stYm = -6.29, stY1 = -4.74;
      s += `<g stroke="${T.stairStroke}" stroke-width="0.055" fill="none">`;
      // Mid divider wall
      s += `<line x1="${fpX(stX0)}" y1="${fpY(stYm)}" x2="${fpX(stX1)}" y2="${fpY(stYm)}" stroke-width="0.11"/>`;
      // 10 parallel treads on both flights
      for (let i = 0; i <= 9; i++) {
        const tx = fpX(stX0 + i * ((stX1 - stX0) / 9));
        s += `<line x1="${tx}" y1="${fpY(stY1)}" x2="${tx}" y2="${fpY(stYm)}"/>`;
        s += `<line x1="${tx}" y1="${fpY(stYm)}" x2="${tx}" y2="${fpY(stY0)}"/>`;
      }
      // Directional U-turn arrow
      s += `<path d="M ${fpX(6.9)} ${fpY(-5.52)} L ${fpX(10.85)} ${fpY(-5.52)} Q ${fpX(11.2)} ${fpY(-5.52)} ${fpX(11.2)} ${fpY(-6.29)} Q ${fpX(11.2)} ${fpY(-7.06)} ${fpX(10.85)} ${fpY(-7.06)} L ${fpX(7.0)} ${fpY(-7.06)}" stroke="${T.stairArrow}" stroke-width="0.09" opacity="0.82"/>`;
      s += `<polygon points="${fpX(6.85)},${fpY(-7.06)} ${fpX(7.25)},${fpY(-7.26)} ${fpX(7.25)},${fpY(-6.86)}" fill="${T.stairArrow}" stroke="none" opacity="0.85"/>`;
      s += `</g>`;
    }

    // 1F specific details: SW corner column, continuous N-S public arcade centerline + branch to 0551, 1F store shelving ticks
    if (fl === 0) {
      s += `<rect x="${fpX(XW)}" y="${fpY(YS+0.55)}" width="0.55" height="0.55" fill="${T.wallExt}"/>`;
      // Continuous N-S public passage centerline (North Street <-> SW Porch <-> 0551 Stairwell)
      s += `<path d="M ${fpX(3.36)} ${fpY(3.84)} L ${fpX(3.36)} ${fpY(-11.80)} L ${fpX(2.05)} ${fpY(-11.80)}" fill="none" stroke="${T.dimCol}" stroke-width="0.075" stroke-dasharray="0.30 0.22" opacity="0.72"/>`;
      s += `<path d="M ${fpX(3.36)} ${fpY(-6.29)} L ${fpX(6.48)} ${fpY(-6.29)}" fill="none" stroke="${T.dimCol}" stroke-width="0.075" stroke-dasharray="0.30 0.22" opacity="0.72"/>`;
      s += `<text x="${fpX(3.36)}" y="${fpY(-2.0)}" text-anchor="middle" font-size="0.44" font-weight="600" fill="${T.textSub}" opacity="0.88" transform="rotate(-90 ${fpX(3.36)} ${fpY(-2.0)})">贯通公共内廊 (1.7m)</text>`;
      // 1F Store shelving strips along north & south walls
      s += `<rect x="${fpX(7.2)}" y="${fpY(-8.05)}" width="3.8" height="0.48" fill="${T.furnFill}" stroke="${T.furnStroke}" stroke-width="0.055"/>`;
      s += `<rect x="${fpX(7.2)}" y="${fpY(-10.85)}" width="3.8" height="0.48" fill="${T.furnFill}" stroke="${T.furnStroke}" stroke-width="0.055"/>`;
    }

    // 2F canonical interior furniture (0010 Office + Pantry + P2.1 Meeting Room)
    if (fl === 1) {
      s += `<g stroke="${T.furnStroke}" fill="${T.furnFill}" stroke-width="0.06">`;
      // 0010 North window counter / desk + central producer desk & visitor sofa zone
      s += `<rect x="${fpX(-2.25)}" y="${fpY(3.45)}" width="4.40" height="0.62" rx="0.08"/>`;
      s += `<rect x="${fpX(-2.05)}" y="${fpY(1.30)}" width="2.10" height="1.15" rx="0.08"/>`;
      s += `<rect x="${fpX(-2.10)}" y="${fpY(-1.25)}" width="2.55" height="0.72" rx="0.14"/>`; // sofa
      s += `<rect x="${fpX(-1.60)}" y="${fpY(-2.35)}" width="1.55" height="0.65" rx="0.08"/>`; // low table
      // 0010 Pantry counter along north wall
      s += `<rect x="${fpX(2.90)}" y="${fpY(2.65)}" width="3.15" height="0.55" rx="0.06"/>`;
      s += `<circle cx="${fpX(3.55)}" cy="${fpY(2.38)}" r="0.18"/>`; // sink
      // P2.1 Long conference table + 8 chairs + north whiteboard strip
      s += `<rect x="${fpX(8.05)}" y="${fpY(2.35)}" width="2.05" height="5.15" rx="0.22"/>`;
      for (let i = 0; i < 4; i++) {
        const cy = fpY(1.65 - i * 1.22);
        s += `<rect x="${fpX(7.45)}" y="${cy-0.25}" width="0.42" height="0.50" rx="0.10"/>`;
        s += `<rect x="${fpX(10.28)}" y="${cy-0.25}" width="0.42" height="0.50" rx="0.10"/>`;
      }
      // North whiteboard line
      s += `<line x1="${fpX(7.5)}" y1="${fpY(3.48)}" x2="${fpX(10.6)}" y2="${fpY(3.48)}" stroke-width="0.12"/>`;
      s += `</g>`;
    }

    // 3F canonical details: Dance Studio Full South Mirror Wall + 3F Store shelves + President desk
    if (fl === 2) {
      // Full-length south mirror wall (Y = -10.37) with cyan double reflection line
      const my = fpY(-10.24);
      s += `<line x1="${fpX(-2.78)}" y1="${my}" x2="${fpX(4.28)}" y2="${my}" stroke="${T.mirrorCol}" stroke-width="0.18"/>`;
      s += `<line x1="${fpX(-2.78)}" y1="${my-0.20}" x2="${fpX(4.28)}" y2="${my-0.20}" stroke="${T.mirrorCol}" stroke-width="0.05" stroke-dasharray="0.35 0.25"/>`;
      // Centered west pier marker between twin 4-pane dance windows
      s += `<rect x="${fpX(-3.05)}" y="${fpY(-6.77)}" width="0.32" height="0.90" fill="${T.wallExt}"/>`;
      // President desk (minimalist)
      s += `<g stroke="${T.furnStroke}" fill="${T.furnFill}" stroke-width="0.06">`;
      s += `<rect x="${fpX(8.10)}" y="${fpY(2.60)}" width="2.10" height="0.95" rx="0.10"/>`;
      s += `<rect x="${fpX(7.55)}" y="${fpY(-1.50)}" width="3.10" height="0.72" rx="0.12"/>`;
      // 3F Store shelving
      s += `<rect x="${fpX(7.65)}" y="${fpY(-8.20)}" width="3.55" height="0.46"/>`;
      s += `<rect x="${fpX(7.65)}" y="${fpY(-12.60)}" width="3.55" height="0.46"/>`;
      s += `</g>`;
    }

    // RF Rooftop details: safety railing loop, 3 chiller fans, 2 west AC units
    if (fl === 3) {
      const rfRail = [[XE-0.95,YS+0.95],[SET_X+0.95,YS+0.95],[SET_X+0.95,SET3_Y+0.95],[XW+0.95,SET3_Y+0.95],[XW+0.95,Y0-0.95],[8.85,Y0-0.95]];
      s += `<polyline points="${polyStr(rfRail)}" fill="none" stroke="${T.wallInt}" stroke-width="0.09" stroke-dasharray="0.32 0.18"/>`;
      // 3 vertical chillers with top fan circles
      s += `<g stroke="${T.wallInt}" fill="${T.furnFill}" stroke-width="0.07">`;
      for (let i = 0; i < 3; i++) {
        const cx = 7.30 + i * 1.12;
        s += `<rect x="${fpX(cx)}" y="${fpY(-8.55)}" width="0.92" height="2.25" rx="0.08"/>`;
        s += `<circle cx="${fpX(cx+0.46)}" cy="${fpY(-9.67)}" r="0.34" fill="none"/>`;
        s += `<line x1="${fpX(cx+0.22)}" y1="${fpY(-9.43)}" x2="${fpX(cx+0.70)}" y2="${fpY(-9.91)}" stroke-width="0.05"/>`;
        s += `<line x1="${fpX(cx+0.22)}" y1="${fpY(-9.91)}" x2="${fpX(cx+0.70)}" y2="${fpY(-9.43)}" stroke-width="0.05"/>`;
      }
      // 2 west AC outdoor units
      for (const ay of [-9.27, -1.22]) {
        s += `<rect x="${fpX(-2.74)}" y="${fpY(ay+1.45)}" width="0.58" height="1.45" rx="0.06"/>`;
        s += `<circle cx="${fpX(-2.45)}" cy="${fpY(ay+0.72)}" r="0.20" fill="none"/>`;
      }
      s += `</g>`;
    }

    // Architectural door swings (arc + leaf)
    for (const [hx, hy, rad, a0, a1] of (FP_DOORS[fl] || [])) {
      const r0 = a0 * Math.PI / 180, r1 = a1 * Math.PI / 180;
      const x0 = fpX(hx + Math.cos(r0) * rad), y0 = fpY(hy + Math.sin(r0) * rad);
      const x1 = fpX(hx + Math.cos(r1) * rad), y1 = fpY(hy + Math.sin(r1) * rad);
      const sweep = (a1 > a0) ? 0 : 1; // inverted SVG Y
      s += `<path d="M ${x0} ${y0} A ${rad} ${rad} 0 0 ${sweep} ${x1} ${y1}" fill="none" stroke="${T.doorArc}" stroke-width="0.06" stroke-dasharray="0.16 0.12"/>`;
      s += `<line x1="${fpX(hx)}" y1="${fpY(hy)}" x2="${x1}" y2="${y1}" stroke="${T.doorStroke}" stroke-width="0.09"/>`;
    }
    s += `</g>`; // end .detail-fine

    // Thick Exterior Structural Wall Envelope
    s += `<polygon points="${polyStr(outline)}" fill="none" stroke="${T.wallExt}" stroke-width="0.25" stroke-linejoin="miter" pointer-events="none"/>`;

    // Crisp Double-Glazed Window Openings stamped cleanly over exterior wall
    for (const w of (FP_WINDOWS[fl] || [])) {
      const [axis, fc, a, b, hi] = w;
      const gCol = hi ? (T.id === 'blueprint' ? '#fde047' : T.winGlass) : T.winGlass;
      if (axis === 'h') {
        const y = fpY(fc), xa = fpX(a), xb = fpX(b);
        s += `<line x1="${xa}" y1="${y}" x2="${xb}" y2="${y}" stroke="${T.winBg}" stroke-width="0.27" pointer-events="none"/>`;
        s += `<line x1="${xa}" y1="${y-0.06}" x2="${xb}" y2="${y-0.06}" stroke="${gCol}" stroke-width="0.06" pointer-events="none"/>`;
        s += `<line x1="${xa}" y1="${y+0.06}" x2="${xb}" y2="${y+0.06}" stroke="${gCol}" stroke-width="0.06" pointer-events="none"/>`;
      } else {
        const x = fpX(fc), ya = fpY(b), yb = fpY(a);
        s += `<line x1="${x}" y1="${ya}" x2="${x}" y2="${yb}" stroke="${T.winBg}" stroke-width="0.27" pointer-events="none"/>`;
        s += `<line x1="${x-0.06}" y1="${ya}" x2="${x-0.06}" y2="${yb}" stroke="${gCol}" stroke-width="0.06" pointer-events="none"/>`;
        s += `<line x1="${x+0.06}" y1="${ya}" x2="${x+0.06}" y2="${yb}" stroke="${gCol}" stroke-width="0.06" pointer-events="none"/>`;
      }
    }

    // Room Labels (rendered on top of furniture & walls so always 100% legible!)
    for (const r of rooms) {
      let cx = r.cx, cy = r.cy;
      if (cx === undefined || cy === undefined) {
        let ax = 0, ay = 0;
        for (const p of r.poly) { ax += p[0]; ay += p[1]; }
        if (cx === undefined) cx = ax / r.poly.length;
        if (cy === undefined) cy = ay / r.poly.length;
      }
      const tx = fpX(cx), ty = fpY(cy);
      const rotAttr = r.rot ? ` transform="rotate(-90 ${tx} ${ty})"` : '';
      const fSize = r.small ? '0.50' : (r.rot ? '0.56' : '0.62');
      // Subtle translucent text halo so labels stay razor-sharp over furniture linework
      const halo = T.id === 'blueprint' ? 'rgba(11,25,44,0.72)' : 'rgba(255,255,255,0.68)';
      s += `<g pointer-events="none"${rotAttr}>`;
      s += `<text x="${tx}" y="${ty+(r.sub?0.02:0.18)}" text-anchor="middle" font-size="${fSize}" font-weight="700" fill="${T.textMain}" stroke="${halo}" stroke-width="0.18" paint-order="stroke">${r.nm}</text>`;
      if (r.sub) {
        s += `<text class="detail-fine" x="${tx}" y="${ty+0.64}" text-anchor="middle" font-size="0.42" font-weight="600" fill="${r.sealed ? T.badgeTxt : T.textSub}" stroke="${halo}" stroke-width="0.14" paint-order="stroke">${r.sealed ? '★ ' : ''}${r.sub}</text>`;
      }
      s += `</g>`;
    }

    // Bottom architectural footer: Compass Rose (bottom-left) + Metric Scale Bar (bottom-right)
    s += `<g class="detail-fine" pointer-events="none">`;
    // Mini Compass
    const ccx = 1.55, ccy = 21.85;
    s += `<circle cx="${ccx}" cy="${ccy}" r="0.62" fill="${T.paperBg}" stroke="${T.dimCol}" stroke-width="0.06"/>`;
    s += `<polygon points="${ccx},${ccy-0.52} ${ccx+0.18},${ccy+0.05} ${ccx},${ccy-0.06}" fill="${T.northCol}"/>`;
    s += `<polygon points="${ccx},${ccy-0.52} ${ccx-0.18},${ccy+0.05} ${ccx},${ccy-0.06}" fill="${T.dimCol}" opacity="0.55"/>`;
    s += `<text x="${ccx}" y="${ccy+0.44}" text-anchor="middle" font-size="0.38" font-weight="700" fill="${T.dimCol}">N</text>`;
    // Scale bar: 0..5m (exact 5.0 SVG units = 5.0 m!)
    const sbx = 13.4, sby = 22.05;
    s += `<rect x="${sbx}" y="${sby-0.16}" width="2.5" height="0.16" fill="${T.wallExt}"/>`;
    s += `<rect x="${sbx+2.5}" y="${sby-0.16}" width="2.5" height="0.16" fill="none" stroke="${T.wallExt}" stroke-width="0.055"/>`;
    s += `<text x="${sbx}" y="${sby+0.36}" text-anchor="middle" font-size="0.38" font-family="ui-monospace,Consolas,monospace" fill="${T.dimCol}">0</text>`;
    s += `<text x="${sbx+2.5}" y="${sby+0.36}" text-anchor="middle" font-size="0.38" font-family="ui-monospace,Consolas,monospace" fill="${T.dimCol}">2.5</text>`;
    s += `<text x="${sbx+5.0}" y="${sby+0.36}" text-anchor="middle" font-size="0.38" font-family="ui-monospace,Consolas,monospace" fill="${T.dimCol}">5m</text>`;
    s += `</g>`;

    // Live Producer Route Overlay (only in interactive 3D HTML mode)
    if (o.routePts && o.routePts.length) {
      const seg = o.routePts.map(p => `${fpX(p[0])},${fpY(p[1])}`).join(' ');
      s += `<polyline points="${seg}" fill="none" stroke="${T.routeCol}" stroke-width="0.24" stroke-dasharray="0.45 0.25" opacity="0.92" pointer-events="none"/>`;
      s += `<circle id="svgBeacon" cx="0" cy="0" r="0.42" fill="${T.routeCol}" stroke="#fff" stroke-width="0.14" pointer-events="none"/>`;
    }

    // Live 3D Camera Frustum Cone & Dot (only in interactive 3D HTML mode)
    if (o.withCam) {
      s += `<polygon id="svgCamCone" points="0,0 0,0 0,0" fill="${T.camCone}" pointer-events="none"/>`;
      s += `<line id="svgCamRay" x1="0" y1="0" x2="0" y2="0" stroke="${T.camCol}" stroke-width="0.12" stroke-dasharray="0.30 0.20" pointer-events="none"/>`;
      s += `<circle id="svgCamDot" cx="0" cy="0" r="0.38" fill="${T.camCol}" stroke="#fff" stroke-width="0.14" pointer-events="none"/>`;
    }

    s += `</svg>`;
    return s;
  }
"""


SHOWCASE_HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>283 事务所大楼 v42 · 建筑平面图三风格成品集</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { width: 100%; height: 100%; font-family: -apple-system, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif; }
  body { display: flex; flex-direction: column; overflow: hidden; }
  body.theme-anime { background: #f2eadb; color: #2b231e; }
  body.theme-blueprint { background: #071220; color: #f0f9ff; }
  body.theme-editorial { background: #f4f4f5; color: #18181b; }

  .toolbar { display: flex; align-items: center; justify-content: space-between; padding: 10px 18px; border-bottom: 1px solid rgba(128,128,128,0.2); font-size: 13px; flex-shrink: 0; }
  body.render-mode .toolbar { display: none; }
  .btn-row { display: flex; gap: 6px; align-items: center; }
  button.btn { border: 1px solid rgba(128,128,128,0.35); background: rgba(255,255,255,0.12); color: inherit; padding: 5px 12px; border-radius: 7px; cursor: pointer; font-size: 12.5px; }
  button.btn.on { background: #2563eb; color: #fff; border-color: #2563eb; font-weight: 700; }

  /* Poster 4-in-1 Layout */
  .stage { flex: 1; display: flex; flex-direction: column; padding: 26px 34px 24px; gap: 18px; overflow: auto; }
  .poster-hdr { display: flex; justify-content: space-between; align-items: flex-end; border-bottom: 2px solid currentColor; padding-bottom: 12px; }
  .poster-hdr .title-blk h1 { font-size: 32px; letter-spacing: 0.04em; font-weight: 800; line-height: 1.15; }
  .poster-hdr .title-blk p { font-size: 15px; opacity: 0.78; margin-top: 4px; }
  .poster-hdr .meta-blk { text-align: right; font-family: ui-monospace, Consolas, monospace; font-size: 13.5px; line-height: 1.55; opacity: 0.85; }

  .grid-4 { flex: 1; display: grid; grid-template-columns: repeat(4, 1fr); gap: 18px; min-height: 0; }
  .card { display: flex; flex-direction: column; border-radius: 12px; overflow: hidden; border: 1px solid rgba(128,128,128,0.22); min-height: 0; }
  body.theme-anime .card { background: #faf6ee; box-shadow: 0 6px 20px rgba(68,52,38,0.08); }
  body.theme-blueprint .card { background: #0b192c; border-color: rgba(56,189,248,0.32); box-shadow: 0 8px 24px rgba(0,0,0,0.45); }
  body.theme-editorial .card { background: #ffffff; border-color: rgba(24,24,27,0.16); box-shadow: 0 4px 16px rgba(15,23,42,0.06); }

  .card-hd { padding: 10px 14px 7px; display: flex; justify-content: space-between; align-items: baseline; border-bottom: 1px solid rgba(128,128,128,0.16); }
  .card-hd .fl-nm { font-size: 17px; font-weight: 800; }
  .card-hd .fl-en { font-size: 10.5px; font-family: ui-monospace, Consolas, monospace; opacity: 0.65; letter-spacing: 0.08em; }
  .card-body { flex: 1; padding: 8px 10px; display: flex; align-items: center; justify-content: center; min-height: 0; }
  .card-body svg { width: 100%; height: 100%; max-height: 100%; display: block; }
  .card-note { padding: 7px 12px 9px; font-size: 11.5px; opacity: 0.78; border-top: 1px solid rgba(128,128,128,0.14); text-align: center; }

  .poster-ftr { display: flex; justify-content: space-between; align-items: center; font-size: 13px; opacity: 0.80; padding-top: 4px; }
  .legend-pills { display: flex; gap: 16px; align-items: center; flex-wrap: wrap; }
  .lp { display: inline-flex; align-items: center; gap: 6px; }
  .sw { width: 13px; height: 13px; border-radius: 3px; border: 1px solid rgba(128,128,128,0.4); display: inline-block; }

  /* Single-Floor High-Res Sheet Layout */
  .stage.single-mode { padding: 22px 30px 18px; gap: 12px; }
  .stage.single-mode .grid-4 { grid-template-columns: 1fr; max-width: 1180px; width: 100%; margin: 0 auto; }
  .stage.single-mode .poster-hdr .title-blk h1 { font-size: 21px; white-space: nowrap; }
  .stage.single-mode .poster-hdr .title-blk p { font-size: 13px; }
  .stage.single-mode .poster-hdr .meta-blk { font-size: 11px; white-space: nowrap; }
  .stage.single-mode .card-hd .fl-nm { font-size: 20px; }
</style>
</head>
<body class="theme-anime">
<div class="toolbar">
  <div class="btn-row">
    <b>283 事务所大楼 v42 · 风格化平面图成品集</b>
  </div>
  <div class="btn-row">
    <span>风格：</span>
    <button class="btn on" data-th="anime">A 日系设定集</button>
    <button class="btn" data-th="blueprint">B 建筑蓝图</button>
    <button class="btn" data-th="editorial">C 建筑期刊</button>
    <span style="margin-left:10px;">版式：</span>
    <button class="btn on" data-ly="all">四层总览海报</button>
    <button class="btn" data-ly="0">1F 单页</button>
    <button class="btn" data-ly="1">2F 单页</button>
    <button class="btn" data-ly="2">3F 单页</button>
    <button class="btn" data-ly="3">RF 天台单页</button>
  </div>
</div>

<div class="stage" id="stage">
  <div class="poster-hdr">
    <div class="title-blk">
      <h1 id="hdrTitle">283 PRODUCTION · 事务所大楼建筑平面图</h1>
      <p id="hdrSub">v42 封板实测基准 · 风格 A · 日系设定集 / 动漫手账风</p>
    </div>
    <div class="meta-blk">
      <div id="metaL1">FOOTPRINT: 14.913 m (E-W) × 17.264 m (N-S) × 9.260 m (H)</div>
      <div id="metaL2">SEALED OFFICIAL 3D INDOORS (★): 0010 / P2.1 / 0551 / 1F&3F STORE · BVH = 0</div>
    </div>
  </div>
  <div class="grid-4" id="grid"></div>
  <div class="poster-ftr">
    <div class="legend-pills" id="legendPills"></div>
    <div style="font-family:ui-monospace,Consolas,monospace;">UNIT: METERS · NORTH UP ▲ · 283 WORLD v42</div>
  </div>
</div>

<script>
(() => {
__FLOORPLAN_ENGINE_JS__

  let curTheme = 'anime';
  let curLayout = 'all';

  function render() {
    const T = FP_THEMES[curTheme];
    document.body.className = (document.body.classList.contains('render-mode') ? 'render-mode ' : '') + 'theme-' + curTheme;
    const stage = document.getElementById('stage');
    stage.classList.toggle('single-mode', curLayout !== 'all');

    const floors = curLayout === 'all' ? [0, 1, 2, 3] : [parseInt(curLayout, 10)];
    document.getElementById('hdrTitle').textContent = curLayout === 'all'
      ? '283 事务所大楼 · 全四层建筑平面图总览'
      : `283 事务所大楼 · ${FP_FL_NAMES[floors[0]]}`;
    document.getElementById('hdrSub').textContent = `v42 终版建筑基准 · ${T.fullName}`;
    document.getElementById('metaL1').textContent = curLayout === 'all'
      ? 'FOOTPRINT: 14.913 m (E-W) × 17.264 m (N-S) × 9.260 m (H)'
      : '14.913 × 17.264 × 9.260 m';
    document.getElementById('metaL2').textContent = curLayout === 'all'
      ? 'SEALED OFFICIAL 3D INDOORS (★): 0010 / P2.1 / 0551 / 1F&3F STORE · BVH = 0'
      : 'SEALED 3D (★) · DUAL BVH = 0';

    const FL_NOTES = [
      '临街四商铺 · 北暗廊/西南双入口 · 0551 楼梯与 1F 仓库零穿模',
      '0010 大办公室 / P2.1 会议室官方实景核心层 · 283 主窗与西外廊',
      '练舞室整墙南镜面 · 对称双 4 格西窗 · 全长贯通红木阳台',
      'L 形橙砖实拍天台 · 3 台立式冷机 · 街面视高 100% 隐藏塔屋'
    ];
    const grid = document.getElementById('grid');
    grid.innerHTML = '';
    for (const fl of floors) {
      const card = document.createElement('div');
      card.className = 'card';
      card.innerHTML = `
        <div class="card-hd">
          <span class="fl-nm">${FP_FL_NAMES[fl]}</span>
          <span class="fl-en">${FP_FL_TAGS[fl]}</span>
        </div>
        <div class="card-body">${buildFloorplanSVG(fl, curTheme, { uid: 'sh' + fl })}</div>
        <div class="card-note">${FL_NOTES[fl]}</div>`;
      grid.appendChild(card);
    }

    const leg = document.getElementById('legendPills');
    const items = [
      [T.rooms.r_0010, '★ 0010 大办公室 / 走廊'],
      [T.rooms.r_p21,  '★ P2.1 2F 会议室'],
      [T.rooms.r_0551, '★ 0551 双跑楼梯'],
      [T.rooms.r_s1f,  '★ 1F/3F 仓库'],
      [T.rooms.r_dance,'3F 练舞室 (南镜墙)'],
      [T.balFill,      '红木阳台 / 露台']
    ];
    leg.innerHTML = items.map(([c, l]) => `<span class="lp"><span class="sw" style="background:${c}"></span>${l}</span>`).join('');

    document.querySelectorAll('[data-th]').forEach(b => b.classList.toggle('on', b.dataset.th === curTheme));
    document.querySelectorAll('[data-ly]').forEach(b => b.classList.toggle('on', b.dataset.ly === curLayout));
  }

  document.querySelectorAll('[data-th]').forEach(b => b.addEventListener('click', () => { curTheme = b.dataset.th; render(); }));
  document.querySelectorAll('[data-ly]').forEach(b => b.addEventListener('click', () => { curLayout = b.dataset.ly; render(); }));

  // Support URL query params for automated high-res PNG rasterization: ?theme=anime&layout=all&render=1
  const q = new URLSearchParams(location.search);
  if (q.get('theme') && FP_THEMES[q.get('theme')]) curTheme = q.get('theme');
  if (q.get('layout')) curLayout = q.get('layout');
  if (q.get('render') === '1') document.body.classList.add('render-mode');
  window.__setSheet = (th, ly) => { curTheme = th; curLayout = ly; render(); };

  render();
})();
</script>
</body>
</html>
"""


NODE_RASTER_SCRIPT = r"""
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');

const CHROME = process.argv[2];
const HTML_PATH = process.argv[3];
const OUT_DIR = process.argv[4];
const USER_DATA = path.join(OUT_DIR, '_tmp_chrome_fp');
const sleep = ms => new Promise(r => setTimeout(r, ms));

async function waitCDP(port) {
  for (let i = 0; i < 60; i++) {
    try {
      const res = await fetch(`http://127.0.0.1:${port}/json/list`);
      const list = await res.json();
      const page = list.find(t => t.type === 'page');
      if (page && page.webSocketDebuggerUrl) return page.webSocketDebuggerUrl;
    } catch {}
    await sleep(150);
  }
  throw new Error('CDP timeout');
}

class CDP {
  constructor(url) {
    this.ws = new WebSocket(url);
    this.id = 0; this.pending = new Map();
    this.ready = new Promise((res, rej) => { this.ws.onopen = res; this.ws.onerror = rej; });
    this.ws.onmessage = ev => {
      const m = JSON.parse(ev.data);
      if (m.id && this.pending.has(m.id)) {
        const { res, rej } = this.pending.get(m.id); this.pending.delete(m.id);
        if (m.error) rej(new Error(JSON.stringify(m.error))); else res(m.result);
      }
    };
  }
  send(method, params = {}) {
    const id = ++this.id;
    return new Promise((res, rej) => {
      this.pending.set(id, { res, rej });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  close() { this.ws.close(); }
}

(async () => {
  const port = 19333;
  const proc = spawn(CHROME, [
    '--headless=new',
    `--remote-debugging-port=${port}`,
    `--user-data-dir=${USER_DATA}`,
    '--window-size=1600,1080',
    '--no-first-run', '--no-default-browser-check', 'about:blank'
  ], { stdio: 'ignore' });

  try {
    const wsUrl = await waitCDP(port);
    const cdp = new CDP(wsUrl);
    await cdp.ready;
    await cdp.send('Page.enable');
    await cdp.send('Runtime.enable');

    const baseUrl = 'file:///' + HTML_PATH.replace(/\\/g, '/') + '?render=1';
    await cdp.send('Page.navigate', { url: baseUrl });
    await sleep(700);

    const themes = [
      ['anime', 'A_anime'],
      ['blueprint', 'B_blueprint'],
      ['editorial', 'C_editorial']
    ];
    const floors = [
      ['0', '1F'], ['1', '2F'], ['2', '3F'], ['3', 'RF']
    ];

    // 1. Render 3 full 4-in-1 posters at 3200 x 1540 (scaleFactor=2 on 1600x770 - crisp tight fit!)
    await cdp.send('Emulation.setDeviceMetricsOverride', { width: 1600, height: 770, deviceScaleFactor: 2, mobile: false });
    for (const [th, tag] of themes) {
      await cdp.send('Runtime.evaluate', { expression: `window.__setSheet('${th}', 'all')` });
      await sleep(220);
      const r = await cdp.send('Page.captureScreenshot', { format: 'png' });
      const out = path.join(OUT_DIR, `v42_poster_${tag}_4in1.png`);
      fs.writeFileSync(out, Buffer.from(r.data, 'base64'));
      console.log('Wrote', path.basename(out));
    }

    // 2. Render 12 individual high-res single-floor sheets at 1800 x 2160 (scaleFactor=2 on 900x1080!)
    await cdp.send('Emulation.setDeviceMetricsOverride', { width: 900, height: 1080, deviceScaleFactor: 2, mobile: false });
    for (const [th, tag] of themes) {
      for (const [fl, flTag] of floors) {
        await cdp.send('Runtime.evaluate', { expression: `window.__setSheet('${th}', '${fl}')` });
        await sleep(160);
        const r = await cdp.send('Page.captureScreenshot', { format: 'png' });
        const out = path.join(OUT_DIR, `v42_plan_${tag}_${flTag}.png`);
        fs.writeFileSync(out, Buffer.from(r.data, 'base64'));
        console.log('Wrote', path.basename(out));
      }
    }
    cdp.close();
  } finally {
    proc.kill();
    try { fs.rmSync(USER_DATA, { recursive: true, force: true }); } catch {}
  }
})();
"""


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    showcase_path = OUT_DIR / "floorplans_showcase.html"
    showcase_path.write_text(
        SHOWCASE_HTML.replace("__FLOORPLAN_ENGINE_JS__", FLOORPLAN_ENGINE_JS),
        encoding="utf-8",
    )
    print(f"[Floorplan] Wrote {showcase_path}")

    raster_js = OUT_DIR / "_tmp_raster.js"
    raster_js.write_text(NODE_RASTER_SCRIPT, encoding="utf-8")
    try:
        res = subprocess.run(
            ["node", str(raster_js), str(CHROME_EXE), str(showcase_path), str(OUT_DIR)],
            check=True,
            capture_output=True,
            text=True,
        )
        print(res.stdout)
    finally:
        if raster_js.exists():
            raster_js.unlink()


if __name__ == "__main__":
    main()
