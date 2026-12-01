"""Frozen P2.2 (`ext_283`) v40 Master Coordinates & Step 2 Dual-Vanishing-Point Camera.

Authority:
  - D:/283_World/docs/step0/ext283_r6_dimension_reset_handover.md (v40 unique master handover)
  - 3D v40 Whitebox Baseline: ext283_structure_editor.html (14.913 x 17.264 x 9.260 m)

World Coordinate System (Blender metric, Z-up):
  +X = East, +Y = North (main street facade), +Z = Up.
  Viewing from North street looking South: screen-left is +X (East), screen-right is -X (West).

Step 2 Camera Reset Summary (Abolishes legacy 104.51 mm telephoto):
  - Solved jointly from 0010-locked front facade (Y = +3.844 m), measured West vanishing point
    VP_Y = (1088.0, 430.0), and rigid v40 physical depth (17.264 m, Y_S = -13.420 m -> x = 944.3 px).
  - True architectural 30 mm wide-normal tilt-shift lens (29.98 mm on 36 mm full-frame sensor),
    strict two-point perspective (rot_x = 90.0 deg, rot_y = 0.0 deg, yaw = -174.0 deg / theta = 6.0 deg).
  - Zero building depth stretching (17.264 m preserved intact; sealed rooms 0010 / P2.1 / 0551 /
    store_1f / store_3f untouched).
"""

from __future__ import annotations

from pathlib import Path

# =============================================================================
# PATHS (Strictly isolated to ext_283 directories; external sources read-only)
# =============================================================================
WORLD_ROOT = Path(r"D:\283_World")
SRC_DIR = WORLD_ROOT / "blender" / "src" / "ext_283"
TEX_DIR = WORLD_ROOT / "blender" / "textures" / "ext_283"
TEX_OFFICIAL_DIR = TEX_DIR / "official"
TEX_CUSTOM_DIR = TEX_DIR / "custom"
SCENE_OUT_PATH = WORLD_ROOT / "blender" / "scenes" / "gate2_ext_283.blend"
RENDER_DIR = WORLD_ROOT / "blender" / "renders" / "gate2_ext_283"
STEP2_RENDER_DIR = RENDER_DIR / "step2_camera"
REPORT_JSON_PATH = WORLD_ROOT / "docs" / "gate2_ext283_audit_report.json"

# Read-only external sources
SEISEKI_ROOT = Path(r"D:\DeepSeek-Workspaces\default-workspace\projects\shinycolors\output\seiseki_283_world")
REF_BG_DIR = SEISEKI_ROOT / "references" / "enza_bg_all"
CUSTOM_SIGN_SRC_DIR = SEISEKI_ROOT / "assets" / "textures" / "custom"
SCSP_0010_DIR = SEISEKI_ROOT / "assets" / "scsp_scenes" / "0010"
SCSP_0551_DIR = SEISEKI_ROOT / "assets" / "scsp_scenes" / "0551"
T_OFFICE_WINDOW_SRC = SCSP_0010_DIR / "assets" / "T_office_Window.png"
P21_MEET_BLEND = WORLD_ROOT / "blender" / "scenes" / "gate2_meet_stream_2f.blend"

PRISM_MESHES_ROOT = Path(r"D:\prism_game\01_3D_Models\05_meshes")
PRISM_BGMODEL_ROOT = Path(r"D:\prism_game\01_3D_Models\04_accessories_props")

OFFICIAL_FBX_PATHS = {
    "streetlight": PRISM_MESHES_ROOT / "nu2thrq" / "ob_10860_streetlight" / "Ob_10860_StreetLight.fbx",
    "parkbench": PRISM_MESHES_ROOT / "hr52z2i" / "ob_10090_parkbench" / "Ob_10090_ParkBench.fbx",
    "parkfence": PRISM_MESHES_ROOT / "x7lzcza" / "ob_10010_parkfence" / "Ob_10010_ParkFence.fbx",
    "signboard": PRISM_MESHES_ROOT / "dqd2trq" / "ob_10850_signboard" / "Ob_10850_Signboard.fbx",
    "flowerpot01": PRISM_MESHES_ROOT / "dkh2a5q" / "ob_10500_flowerpot01" / "Ob_10500_FlowerPot01.fbx",
    "flowerpot02": PRISM_MESHES_ROOT / "eudt6mq" / "ob_10501_flowerpot02" / "Ob_10501_FlowerPot02.fbx",
    "asagaopot": PRISM_MESHES_ROOT / "libqv2q" / "ob_10502_asagaopot" / "Ob_10502_AsagaoPot.fbx",
}

OFFICIAL_TEX_SOURCES = {
    "T_office_Window.png": T_OFFICE_WINDOW_SRC,
    "ob_10860_streetlight.png": PRISM_MESHES_ROOT / "nu2thrq" / "ob_10860_streetlight" / "ob_10860_streetlight.png",
    "ob_10090_parkbench_01.png": PRISM_MESHES_ROOT / "hr52z2i" / "ob_10090_parkbench" / "ob_10090_parkbench_01.png",
    "ob_10010_parkfence.png": PRISM_MESHES_ROOT / "x7lzcza" / "ob_10010_parkfence" / "ob_10010_parkfence.png",
    "ob_10850_signboard.png": PRISM_MESHES_ROOT / "dqd2trq" / "ob_10850_signboard" / "ob_10850_signboard.png",
    "ob_10500_flowerpot01.png": PRISM_MESHES_ROOT / "dkh2a5q" / "ob_10500_flowerpot01" / "ob_10500_flowerpot01.png",
    "ob_10501_flowerpot02.png": PRISM_MESHES_ROOT / "eudt6mq" / "ob_10501_flowerpot02" / "ob_10501_flowerpot02.png",
    "ob_10502_asagaopot.png": PRISM_MESHES_ROOT / "libqv2q" / "ob_10502_asagaopot" / "ob_10502_asagaopot.png",
    "bgmodel_0381_alpha.png": PRISM_BGMODEL_ROOT / "bgmodel_0381" / "bgmodel_0381_alpha.png",
    "bgmodel_0380_alpha1.png": PRISM_BGMODEL_ROOT / "bgmodel_0380" / "bgmodel_0380_alpha1.png",
}

CUSTOM_SIGN_NAMES = [
    "poster_dogs_cats_custom.png",
    "sign_cleaning_fascia_custom.png",
    "sign_cleaning_promo_custom.png",
    "sign_kutsuya_custom.png",
    "sign_books_dvd_custom.png",
    "sign_book_hon_custom.png",
    "sign_sneakers_custom.png",
]


# =============================================================================
# STEP 2 DUAL-VANISHING-POINT ARCHITECTURAL CAMERA (Replaces legacy 104.51 mm)
# =============================================================================
CAM_HERO_RES = (1136, 640)
CAM_HERO_LOC = (-7.645, 16.653, 2.509)         # 12.809 m north of main facade (Y_N = +3.844)
CAM_HERO_ROT_DEG = (90.000, 0.000, -174.000)   # Strict 2-point verticality; theta = +6.000 deg east yaw
CAM_HERO_LENS = 29.98                          # True 30 mm architectural wide-normal lens (36 mm sensor)
CAM_HERO_SENSOR_W = 36.0
CAM_HERO_SHIFT_X = -0.3703                     # Principal point cx = 988.7 px (shifts frame onto building)
CAM_HERO_SHIFT_Y = 0.0967                      # Horizon cy = 429.9 px (aligns VP_Y & 1F lintel horizon)

# Dual Vanishing Points (Analytical Blender Camera projection at 1136x640)
CAM_HERO_VP_X_TARGET = (-8012.0, 429.9)        # +X East facade vanishing point (subtle natural left taper)
CAM_HERO_VP_Y_TARGET = (1088.0, 430.0)         # -Y West alley vanishing point (measured on 00018.jpg)

# Step 4 Showcase Hero Camera (`CAM_HERO_SHOWCASE`):
# Stepped back 2.80 m along viewing ray, eye height 1.95 m, 30.5 mm architectural 2-point lens.
# Frames entire v40 building (East eave u=17px -> West rear u=1033px; roof crown v=29px -> ground v=613px,
# H=584px) with full terracotta roof + blue sky margin and 100% hidden rooftop penthouse.
CAM_SHOWCASE_RES = (1136, 640)
CAM_SHOWCASE_LOC = (-7.938, 19.438, 1.950)     # +2.80 m back along viewing axis, street eye level 1.95 m
CAM_SHOWCASE_ROT_DEG = (90.000, 0.000, -174.000)
CAM_SHOWCASE_LENS = 30.50
CAM_SHOWCASE_SENSOR_W = 36.0
CAM_SHOWCASE_SHIFT_X = -0.4900
CAM_SHOWCASE_SHIFT_Y = 0.1550
CAM_HERO_SHOWCASE = {
    "name": "CAM_HERO_SHOWCASE",
    "res": CAM_SHOWCASE_RES,
    "loc": CAM_SHOWCASE_LOC,
    "rot_deg": CAM_SHOWCASE_ROT_DEG,
    "lens": CAM_SHOWCASE_LENS,
    "sensor_w": CAM_SHOWCASE_SENSOR_W,
    "shift_x": CAM_SHOWCASE_SHIFT_X,
    "shift_y": CAM_SHOWCASE_SHIFT_Y,
}

# Legacy R5 camera kept strictly as read-only diagnostic comparison baseline (NEVER used for rendering)
LEGACY_R5_CAM = {
    "loc": (-8.806, 53.649, 1.729),
    "rot_deg": (90.000, 0.000, -154.688),
    "lens": 104.51,
    "shift_x": 0.8077,
    "shift_y": 0.1400,
}

# Dual-Axis Control Points (00018.jpg observed outer-frame / ground-line pixels vs v40 rigid shell)
# Front rigid facade (Y = +3.844 m, locked by SCSP 0010) + West alley rigid ground line (X = -3.053 m)
PNP_CONTROL_POINTS = [
    # (name, (X, Y, Z) in meters, (obs_u, obs_v) on 00018.jpg 1136x640)
    ("283_TL",        ( 2.154,   3.844, 5.541), (405.50, 225.50)),
    ("283_TR",        (-1.947,   3.844, 5.541), (686.50, 217.50)),
    ("283_BL",        ( 2.154,   3.844, 4.224), (405.50, 315.50)),
    ("283_BR",        (-1.947,   3.844, 4.224), (686.50, 310.00)),
    ("1F_Bot_E",      ( 2.154,   3.844, 0.000), (405.50, 595.00)),
    ("1F_Bot_W",      (-1.947,   3.844, 0.000), (686.50, 599.50)),
    ("NW_Corner_Bot", (-3.053,   3.844, 0.000), (754.00, 608.00)),
    ("West_Kutsu_S",  (-3.053,  -3.556, 0.000), (875.00, 543.50)),
    ("West_YS_Bot",   (-3.053, -13.420, 0.000), (946.00, 505.70)),
]


# =============================================================================
# v40 LOCKED BUILDING COORDINATES (14.913 x 17.264 x 9.260 m, ZERO STRETCH)
# =============================================================================
class C:
    WALL = 0.180
    IWALL = 0.120
    SLAB = 0.220

    # Elevations (m, finished floor levels)
    ROAD_Z = -0.100
    SIDEWALK_Z = 0.000
    F1_FLOOR = 0.050
    LINTEL_1F = 2.850
    F2_GENKAN = 3.070
    F2_GENKAN_CLEAR_MAX_Z = 3.010
    F2_FLOOR = 3.200
    CLAP_Z0 = 2.850
    CLAP_Z1 = 4.118
    F2_CEIL = 5.920
    SOFFIT_3F = 5.940
    SOFFIT_3F_TOP = 6.060
    F3_FLOOR = 6.200
    BELT_3F_Z1 = 6.380
    F3_CEIL = 8.860
    H_TOP = 9.260                    # v40 flat roof deck
    ROOF_RIM_Z0 = 9.300              # Terracotta flat perimeter rim bottom
    ROOF_RIM_Z1 = 9.440              # Terracotta flat perimeter rim top
    ROOF_DRIP_Z0 = 9.180             # Grey metal drip fascia bottom
    Z_EAVE = 8.740                   # v41 raised gentle front eave top (36 deg slope, soffit 8.620)
    Z_EAVE_SOFFIT = 8.620

    # SCSP 0010 alignment offset (read-only official interior)
    OX_0010 = 0.955
    OY_0010 = 0.235

    # Horizontal Building Envelope (14.913 m E-W x 17.264 m N-S, strictly locked!)
    X_W = -3.053
    X_W_IN = -2.873
    X_E_IN = 11.680
    X_E = 11.860

    Y_N = 3.844
    Y_N_IN = 3.664
    Y_S_IN = -13.240
    Y_S = -13.420

    # 3F North Cantilevered Loft (v42: +0.900 m overhang, +30 cm raised trapezoid terracotta hat matching 0384!)
    OV_3F = 0.900
    LOFT3F_X0 = -0.757
    Y0_3F = 4.744                    # Y_N + 0.900 m
    EAVE_LIP_N = 0.680               # +0.68 m gentle eave lip past 3F north wall
    Y_EAVE_N = 5.424                 # Y0_3F + 0.680 m (27 cm inside 5.694 3F balcony)
    Y_ROOF_TOP = 4.460               # 36 deg slope run 0.964 m
    Y_NW_EAVE = 4.044                # Y_N + 0.20 m eave overhang
    ROOF_HAT_RAISE = 0.300           # v42: +30 cm raised north loft red-tile hat (crown 9.740, eave 9.040/8.920)
    ROOF_HAT_Z1 = 9.740              # 9.440 + 0.300 m
    Z_EAVE_V42 = 9.040               # 8.740 + 0.300 m
    Z_EAVE_SOFFIT_V42 = 8.920        # 8.620 + 0.300 m

    # v42 Southwest 3-Tier Setback Coordinates (X_W = -3.053, Y_S = -13.420)
    SET_X = 2.047                    # X_W + 5.100 m (x_local = 5.10 m; aligned across 1F door / 2F / 3F setbacks!)
    SET2_Y = -12.290                 # Y_S + 1.130 m (2F SW setback 1.13 x 5.10 m; 57 cm clear of 0010 corridor!)
    SET3_Y = -10.590                 # Y_S + 2.830 m (3F SW setback & 1F open arcade 2.83 x 5.10 m!)
    ENTRY283_V42_DOOR_Y = (-12.770, -11.270)  # 1.50 m west-facing double glass main entrance at X = SET_X (+2.047)
    CORR1F_V42_BACK_Y = -6.420       # 1F North security corridor extended south to y_local=7.00 m -> 1.74 m opening into 1F stair foyer!

    # Sealed / Official Interior Hard Boundaries (DO NOT INTRUDE!)
    # 0010 Office / Pantry / South Corridor
    OFF0010_X0, OFF0010_X1, OFF0010_Y0, OFF0010_Y1 = -2.880, 2.620, -3.390, 3.360
    PANTRY_X0, PANTRY_X1, PANTRY_Y0, PANTRY_Y1 = 2.620, 6.350, -0.787, 2.800
    CORR0010_X0, CORR0010_X1, CORR0010_Y0, CORR0010_Y1 = 2.620, 4.750, -13.240, -0.787
    # P2.1 2F Meeting Room + SW Corner Foyer
    P21_X0, P21_X1, P21_Y0, P21_Y1 = 6.480, 11.680, -4.680, 3.664
    P21_FOYER_X0, P21_FOYER_X1, P21_FOYER_Y0, P21_FOYER_Y1 = 4.820, 6.480, -3.450, -0.910
    P21_Z0, P21_Z1 = 3.050, 6.070
    # 2F Sunken Genkan & 0551 Stairwell (1F-RF)
    GENKAN2F_X0, GENKAN2F_X1, GENKAN2F_Y0, GENKAN2F_Y1 = 4.750, 6.480, -7.900, -3.670
    STAIR0551_X0, STAIR0551_X1, STAIR0551_Y0, STAIR0551_Y1 = 6.480, 11.680, -7.900, -4.680
    # 1F & 3F Storage (sealed)
    STORE1F_X0, STORE1F_X1, STORE1F_Y0, STORE1F_Y1, STORE1F_Z0, STORE1F_Z1 = 6.480, 11.680, -11.460, -7.900, 0.050, 2.650
    STORE3F_X0, STORE3F_X1, STORE3F_Y0, STORE3F_Y1, STORE3F_Z0, STORE3F_Z1 = 7.320, 11.680, -13.240, -8.020, 6.200, 8.860
    # 3F President's Office (0130) & 3F Dance Studio (dance_3f v42 shifted north!)
    PRES3F_X0, PRES3F_X1, PRES3F_Y0, PRES3F_Y1 = 6.480, 11.680, -4.680, 4.564
    DANCE3F_X0, DANCE3F_X1, DANCE3F_Y0, DANCE3F_Y1 = -2.853, 4.347, -10.370, -4.070

    # 2F 283 6-Pane Window (0010 exact locked)
    WIN283_X0 = -1.947
    WIN283_X1 = 2.154
    WIN283_Z0 = 4.224
    WIN283_Z1 = 5.541
    WIN283_MULL_XS = (1.755, 1.058, 0.104, -0.915, -1.540)

    # North Facade Windows (v42: tree-back window narrowed to 1.80 m!)
    WIN2F_TREE_X0, WIN2F_TREE_X1, WIN2F_TREE_Z0, WIN2F_TREE_Z1 = 3.450, 5.250, 4.250, 5.550
    MEET_WIN1_X0, MEET_WIN1_X1 = 7.150, 10.750
    MEET_WIN2_Y0, MEET_WIN2_Y1 = -1.254, 3.120
    MEET_WIN3_Y0, MEET_WIN3_Y1 = -4.220, -2.080
    MEET_WIN_Z0, MEET_WIN_Z1 = 4.302, 5.580
    WIN3F_MAIN_X0, WIN3F_MAIN_X1 = -0.450, 5.850
    WIN3F_PRES_X0, WIN3F_PRES_X1 = 7.100, 10.700
    WIN3F_Z0, WIN3F_Z1 = 7.000, 8.317  # v41: exact 1.317 m tall matching 283 window height!

    # East Facade Windows (v40 curated 8 windows)
    PRES_E_WIN_Y0, PRES_E_WIN_Y1 = 0.120, 3.120
    STAIR_WIN_Y0, STAIR_WIN_Y1 = -6.850, -5.850
    STAIR_WIN_15F_Z0, STAIR_WIN_15F_Z1 = 2.150, 3.150
    STAIR_WIN_25F_Z0, STAIR_WIN_25F_Z1 = 5.150, 6.150
    SE2F_WIN_Y0, SE2F_WIN_Y1, SE2F_WIN_Z0, SE2F_WIN_Z1 = -10.590, -8.770, 4.300, 5.550
    STORE1F_E_WIN_Y0, STORE1F_E_WIN_Y1, STORE1F_E_WIN_Z0, STORE1F_E_WIN_Z1 = -10.590, -8.770, 0.950, 2.190
    STORE3F_E_WIN_Y0, STORE3F_E_WIN_Y1, STORE3F_E_WIN_Z0, STORE3F_E_WIN_Z1 = -11.002, -10.442, 8.055, 8.596

    # South Facade Openings (v42: 3F annex frosted high win + 3-story corr col + 2F/3F 3.82 m balcony doors + 1F SE high win)
    STORE3F_S_DOOR_X0, STORE3F_S_DOOR_X1, STORE3F_S_DOOR_Z0, STORE3F_S_DOOR_Z1 = 7.520, 11.340, 6.202, 8.485
    CORR3F_S_WIN_X0, CORR3F_S_WIN_X1, CORR3F_S_WIN_Z0, CORR3F_S_WIN_Z1 = 5.100, 6.500, 7.200, 8.300
    ANNEX3F_S_WIN_X0, ANNEX3F_S_WIN_X1, ANNEX3F_S_WIN_Z0, ANNEX3F_S_WIN_Z1 = 2.710, 3.860, 7.400, 8.300
    SW2F_S_WIN_X0, SW2F_S_WIN_X1, SW2F_S_WIN_Z0, SW2F_S_WIN_Z1 = -1.500, 1.100, 4.300, 5.550
    CORR0010_S_WIN_X0, CORR0010_S_WIN_X1, CORR0010_S_WIN_Z0, CORR0010_S_WIN_Z1 = 3.315, 3.942, 4.364, 5.105
    SOUTH_2F_CORR_X0, SOUTH_2F_CORR_X1, SOUTH_2F_CORR_Z0, SOUTH_2F_CORR_Z1 = 5.100, 6.500, 4.300, 5.550
    SOUTH_2F_BALC_DOOR_X0, SOUTH_2F_BALC_DOOR_X1, SOUTH_2F_BALC_DOOR_Z0, SOUTH_2F_BALC_DOOR_Z1 = 7.520, 11.340, 3.200, 5.480
    SOUTH_1F_CORR_X0, SOUTH_1F_CORR_X1 = 5.100, 6.500
    SOUTH_1F_SE_X0, SOUTH_1F_SE_X1 = 7.520, 11.340
    SOUTH_1F_WIN_Z0, SOUTH_1F_WIN_Z1 = 1.150, 2.300
    SOUTH_1F_SE_WIN_Z0, SOUTH_1F_SE_WIN_Z1 = 1.400, 2.300

    # v42.1 Balconies: 3F full-length west red-wood balcony connecting 3F SW Terrace;
    # 2F balanced 1.07 m west overhang (8 cm micro-step inside 3F) + 30 cm E-frame -> 65 cm clear continuous walkway!
    P_W = 1.150
    X_BAL_W = -4.203                 # 3F West outer face (X_W - 1.150)
    X_BAL2_W = -4.123                # v42.1: 2F West outer face (1.07 m west -> 8 cm micro-step inside 3F!)
    Y_BAL3_N = 5.694                 # v41/v42: Y_N + 1.850 m
    Y_BAL3_S = -12.290               # v42: runs ALL the way south to SET2_Y (-12.290) & turns East into 3F SW Terrace!
    Y_BAL2_N = 4.994                 # v41/v42: Y_N + 1.150 m (sconces locked to 00319.jpg!)
    Y_BAL2_S = -9.456                # 2F red-wood parapet ends openly (no blocking endcap!) into Bay 3 metal-railed walkway!
    Y_CLEAN_BELT = 4.344             # Dry Cleaner 1-2F belt Y_N + 0.500 m
    BOX3F_X1 = -0.619
    BOX3F_CHAMF1 = (-2.853, 5.694)   # 3F 1.35 m x 1.35 m 45-deg NW chamfer
    BOX3F_CHAMF2 = (-4.203, 4.344)
    BALC3F_CLAP_Z0 = 6.060
    BALC3F_CLAP_Z1 = 7.200
    BALC3F_RAIL_ZS = (7.280, 7.450, 7.620)

    F2_BALC_EAST_X = 3.850           # Continuous across 1F corridor, seamless join to dry cleaner belt
    F2_CHAMF1 = (-3.053, 4.994)      # v42.1: 2F 1.07 m x 1.07 m 45-deg chamfer (strictly parallel to 3F, 8 cm micro-step!)
    F2_CHAMF2 = (-4.123, 3.924)      # 2F West bend at X_BAL2_W = -4.123
    WALL_LAMP_Z = 3.075              # Dome center Z (bottom 3.005, top 3.150)
    WALL_LAMP_XS = (1.760, 0.505, -0.750, -2.005)  # v41/v42 recalibrated on Y=4.994 to 00319.jpg glow peaks

    # 2F West Inverted-E Frame (v42.1: 30 cm slimmed columns in X[-3.353, -3.057] -> 65 cm clear walkway past piers!)
    X_E_OUT = -3.353                 # X_W - 0.300 (slimmed from 45 cm -> 30 cm so players walk freely past Mid Pier 1 & 2!)
    X_WIN = -2.903                   # Reference inner line (2F shell inner face -2.877 clears 0010 -2.8725!)
    E_FRAME_BEAM_Z0 = 5.380          # v42: raised from 5.25 -> 5.38 so 2F west windows & terrace door are 100% unobstructed!
    PIER_NW_Y = (3.244, 3.844)
    PIER_MID1_Y = (-3.756, -3.256)
    PIER_MID2_Y = (-9.756, -9.256)
    PIER_SW_Y = (-13.420, -12.920)
    WEST_LAMP_YS = (2.850, 1.850, -6.500)

    # West Facade Windows & Doors (v42 final!)
    # 1F West 3-bay deep recessed full-height glass doors under Pet Shop / Kutsuya north (0384 aligned)
    WEST_1F_3DOORS_YS = ((-0.420, 0.700), (0.880, 2.000), (2.180, 3.300))
    # 2F West: 0010 curtain-aligned twin wide windows (2.35 m x 2) + SW room twin 1.80 m windows + 1.10 m Terrace Door
    WEST_2F_BAY1_N_Y = (0.370, 2.720)
    WEST_2F_BAY1_S_Y = (-2.880, -0.520)
    WEST_2F_BAY2_N_Y = (-6.370, -4.570)
    WEST_2F_BAY2_S_Y = (-8.770, -6.970)
    WEST_2F_TERRACE_DOOR_Y = (-11.070, -9.970)
    WEST_2F_WIN_Z = (4.220, 5.320)
    WEST_2F_TERRACE_DOOR_Z = (3.200, 5.320)
    # 3F West: Dance Studio shifted north with symmetric equal twin 2.15 m windows + centered 0.50 m dark-grey mullion column!
    DANCE_W_WIN1_Y = (-9.820, -7.670)          # 2.15 m South dance window (y_local = 3.60..5.75)
    DANCE_W_CENTER_COL_Y = (-7.470, -6.970)    # 0.50 m centered dark-grey mullion pier (y_local = 5.95..6.45)
    DANCE_W_WIN2_Y = (-6.770, -4.620)          # 2.15 m North dance window (y_local = 6.65..8.80)
    DANCE_W_WIN_Z = (7.050, 8.350)
    WEST_3F_TERRACE_DOOR_Y = (-3.120, -1.970)  # 1.15 m public terrace door strictly clearing Mid Pier 1 (-3.756..-3.256)!
    WEST_3F_TERRACE_DOOR_Z = (6.200, 8.350)
    WEST_3F_NW2_Y = (-1.170, 0.480)            # 1.65 m NW big room south window
    WEST_3F_NW1_Y = (1.130, 2.780)             # 1.65 m NW big room north window

    # 1F North Storefronts (Pet Shop 5.56 m + Corridor 1.70 m [40+90+40 cm] + Dry Cleaner 7.10 m + East Pier 0.55 m)
    PET_X0, PET_X1 = -2.525, 2.506
    PET_Z0, PET_Z1 = 0.050, 2.650
    PET_CANOPY_X0, PET_CANOPY_X1 = -2.620, 2.600
    PET_CANOPY_Y0, PET_CANOPY_Y1 = 3.844, 4.084
    PET_CANOPY_Z0, PET_CANOPY_Z1 = 2.560, 2.755
    CORR1F_W_PIER_X = (2.507, 2.907)
    CORR1F_CLEAR_X = (2.907, 3.807)
    CORR1F_E_PIER_X = (3.807, 4.207)
    CLEAN_X0, CLEAN_X1 = 4.460, 11.040
    CLEAN_FASCIA_X0, CLEAN_FASCIA_X1 = 4.250, 11.250
    CLEAN_FASCIA_Y1 = 4.644          # v42: thicker chunky Dry Cleaner lightbox (+30 cm depth from Y_CLEAN_BELT=4.344)
    CLEAN_FASCIA_Z0, CLEAN_FASCIA_Z1 = 2.750, 3.980  # v42: 1.230 m tall chunky box (still 14 cm below 4.12 coping)
    CLEAN_WIN_Z0, CLEAN_WIN_Z1 = 0.050, 2.650

    # Standing illuminated lightbox at NW corner
    LIGHTBOX_CENTER = (-2.420, 4.250, 0.000)
    LIGHTBOX_ROT_Z_DEG = 35.0
    LIGHTBOX_Z0, LIGHTBOX_Z1 = 0.160, 1.250

    # 1F West Alley Shops (strictly within 17.264 m v40 envelope!)
    Y_PET_W_END = 0.244              # Pet shop west return 3.60 m
    Y_KUTSU_END = -3.556             # Mid Pier 1 (compact 3.0 m Kutsuya kiosk)
    Y_HON_END = -9.456               # Mid Pier 2 (5.2 m Hon bookstore + Books/DVD)
    ENTRY283_RECESS_X = -1.853       # X_W + 1.200 m SW recessed 283 entrance under Bay 3
    ENTRY283_DOOR_Y = (-12.750, -11.250)
    VEND_Y = (-10.850, -9.900)

    # Drainage System Key Points (v40 locked)
    DRAIN_FLANGE_XY = (-3.983, 3.920)
    DRAIN_FLANGE_Z = 5.940

    # Sidewalk & Street
    SIDEWALK_N_Y1 = 7.350
    ALLEY_W_X0 = -9.253
    TREE_SOUTH_LIMIT_Y = 5.050       # v41 updated anti-clipping boundary north of Y_BAL2_N=4.994 m


# Gameplay Anchor Groups (updated to v40 coordinates; dry cleaner bench removed per v40!)
GAMEPLAY_ANCHORS = [
    ("ANC_Street_283Gate", (-3.350, -12.000, 0.001), 90.0),
    ("ANC_Street_Vending", (-3.350, -10.350, 0.001), 90.0),
    ("ANC_Street_Lotto", (10.400, 5.350, 0.001), 180.0),
    ("ANC_Street_PetShop", (0.100, 4.950, 0.001), 180.0),
    ("ANC_Street_SpawnCrosswalk", (-4.600, 5.400, 0.001), 135.0),
]
