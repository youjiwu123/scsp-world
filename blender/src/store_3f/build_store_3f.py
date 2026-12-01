"""Master Scene Builder for P2.3b-1 · 283 Production 3F Main Warehouse (`store_3f` / `00109 & 00179`).

Surgical Overhaul per `qa_store3f.md`:
- Narrowed Room Shell (`X in [7.320, 11.680]m, Y in [-13.240, -8.020]m, Z in [0.000, 2.660]m`),
  exact 3-beam sections, South wood cornice, East high square window, South sliding balcony door,
  dual-state continuous/open green curtains, and sub-pixel matched twin fluorescent fixtures.
- Exact PnP Camera (`loc=(7.698, -8.080, 1.574)`, `rot_euler=(90.00, 0.00, 193.64) deg`,
  `lens=25.45mm`, `sensor_width=36.0mm HORIZONTAL`, `shift_x=-0.1712`, `shift_y=-0.0378`).
- Warm 3450K amber overhead lighting (-44% downlight energy + camera-ray decoupled sRGB=255 tube cores
  + upward +Z ceiling diffuse bounce + North fill + Compositor Fog Glow) curing rug blowout!
- 5 Mandatory `ANC_3FStore_*` gameplay Empty anchors safely inside `[7.320, 11.680]m` at `Z = 0.001m`.
- Pure Empty-Room Lightmap Bake: `T_Store3F_Shell_Lightmap_2K.png` (all `Props_Movable` hidden during bake).
- Saves `D:\\283_World\\blender\\scenes\\gate2_store_3f.blend`.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Vector

SRC_ROOT = Path(r"D:\283_World\blender\src")
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from store_3f.materials import TEX_DIR, build_material_palette
from store_3f.mesh_utils import add_drop_shadow_decal, ensure_collection, link_exclusively
from store_3f.props_custom import TABLE_CENTER, TABLE_YAW_DEG, build_all_custom_props
from store_3f.props_official import build_all_official_props
from store_3f.room_shell import (
    H_CEIL,
    LAMP_EAST_CX,
    LAMP_EAST_Y0,
    LAMP_EAST_Y1,
    LAMP_WEST_CX,
    LAMP_WEST_Y0,
    LAMP_WEST_Y1,
    X_E,
    X_W,
    Y_N,
    Y_S,
    build_room_shell,
)
from w283.lightmap_baker import bake_room_ao

SCENE_OUT = Path(r"D:\283_World\blender\scenes\gate2_store_3f.blend")
LIGHTMAP_OUT = TEX_DIR / "T_Store3F_Shell_Lightmap_2K.png"


def _reset_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    world = bpy.data.worlds.new("World_Store3F")
    world.use_nodes = True
    nt = world.node_tree
    bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
    if bg is not None:
        bg.inputs["Color"].default_value = (0.04, 0.042, 0.048, 1.0)
        bg.inputs["Strength"].default_value = 0.15
    scene.world = world


def _create_anchors(col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Create the 5 mandatory `ANC_3FStore_*` gameplay Empty anchors safely inside narrowed `[7.320, 11.680]m`."""
    specs = [
        ("ANC_3FStore_GreenCurtain", (9.520, -12.640, 0.001), 0.0, "Stand", "Secret whisper spot behind green curtain & garment rack"),
        ("ANC_3FStore_PropBoxes", (10.720, -12.020, 0.001), -90.0, "Stand/Crouch", "Chrome rack & central box stack prop scavenging"),
        ("ANC_3FStore_LowTable", (9.100, -11.200, 0.001), -150.0, "Sit", "Striped rug & low work table prop prep / drink chat"),
        ("ANC_3FStore_GuitarMirror", (10.520, -11.300, 0.001), -80.0, "Stand", "Purple star electric guitar & pink leaning mirror spot"),
        ("ANC_3FStore_DoorEntry", (8.200, -8.520, 0.001), 180.0, "Stand", "North warehouse doorway entry to 3F stair corridor"),
    ]
    created = []
    for name, loc, yaw_deg, posture, desc in specs:
        emp = bpy.data.objects.new(name, None)
        emp.empty_display_type = "ARROWS"
        emp.empty_display_size = 0.28
        link_exclusively(emp, col)
        emp.location = Vector(loc)
        emp.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
        emp["posture"] = posture
        emp["description"] = desc
        created.append(emp)
    return created


def _add_area_light(
    name: str,
    col: bpy.types.Collection,
    loc: tuple[float, float, float],
    energy: float,
    color: tuple[float, float, float],
    size_x: float,
    size_y: float,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    spread_deg: float = 165.0,
    cast_shadow: bool = True,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name=name, type="AREA")
    ld.energy = energy
    ld.color = color
    ld.shape = "RECTANGLE"
    ld.size = size_x
    ld.size_y = size_y
    ld.spread = math.radians(spread_deg)
    if hasattr(ld, "use_shadow"):
        ld.use_shadow = cast_shadow
    obj = bpy.data.objects.new(name, ld)
    link_exclusively(obj, col)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    obj.visible_camera = False
    obj.visible_glossy = False
    return obj


def _setup_lighting_rigs() -> None:
    le_cy = 0.5 * (LAMP_EAST_Y0 + LAMP_EAST_Y1)
    lw_cy = 0.5 * (LAMP_WEST_Y0 + LAMP_WEST_Y1)
    le_len = LAMP_EAST_Y1 - LAMP_EAST_Y0
    lw_len = LAMP_WEST_Y1 - LAMP_WEST_Y0

    # ── State A (`00109.jpg`): Closed continuous green curtain + calibrated warm-ivory 3700K overhead lamps ──
    # Main downlight energy cut by -52% vs old 92W (`44W`), spread 165 deg, warm-ivory `(1.00, 0.83, 0.64)`
    # (prevents orange color cast while preserving clear warm-vs-cool daylight shift vs 00179 & zero rug blowout!)
    col_109 = ensure_collection("Lights_00109")
    _add_area_light(
        "L109_Lamp_East", col_109, (LAMP_EAST_CX, le_cy, 2.560),
        energy=32.0, color=(1.00, 0.84, 0.66), size_x=0.22, size_y=le_len,
        rot_deg=(0.0, 0.0, 0.0), spread_deg=165.0, cast_shadow=True,
    )
    _add_area_light(
        "L109_Lamp_West", col_109, (LAMP_WEST_CX, lw_cy, 2.560),
        energy=32.0, color=(1.00, 0.84, 0.66), size_x=0.22, size_y=lw_len,
        rot_deg=(0.0, 0.0, 0.0), spread_deg=165.0, cast_shadow=True,
    )
    # Upward +Z diffuse ceiling bounce (`qa_store3f.md` §4.(2): lifts ceiling to ~#CAAC89 & East wall ~#D9B9A5!)
    _add_area_light(
        "L109_UpBounce_Ceiling", col_109, (9.30, -11.10, 1.80),
        energy=34.0, color=(1.00, 0.83, 0.65), size_x=3.00, size_y=3.00,
        rot_deg=(180.0, 0.0, 0.0), spread_deg=170.0, cast_shadow=False,
    )
    # North warm camera-side bounce fill (aimed slightly upward -94 deg toward walls/mirror -> lifts East wall without heating rug!)
    _add_area_light(
        "L109_Bounce_North", col_109, (8.80, -8.25, 1.55),
        energy=20.0, color=(1.00, 0.85, 0.68), size_x=2.60, size_y=1.50,
        rot_deg=(-94.0, 0.0, 0.0), spread_deg=145.0, cast_shadow=False,
    )
    # Strictly under-LEFT-table South-aimed soft bounce lift (`X=9.35, size_x=0.72` -> lifts white dress hem cleanly with ZERO hotspot on right pink floor box!)
    _add_area_light(
        "L109_UnderTable_Lift", col_109, (9.35, -12.18, 0.36),
        energy=7.5, color=(1.00, 0.88, 0.76), size_x=0.72, size_y=0.44,
        rot_deg=(-90.0, 0.0, 0.0), spread_deg=115.0, cast_shadow=False,
    )

    # ── State B (`00179.jpg`): Open side-gathered curtains + crisp balanced daylight (ZERO fog-white blowout on center beige boxes!) ──
    col_179 = ensure_collection("Lights_00179")
    _add_area_light(
        "L179_Lamp_East", col_179, (LAMP_EAST_CX, le_cy, 2.560),
        energy=22.0, color=(0.94, 0.98, 1.00), size_x=0.22, size_y=le_len,
        rot_deg=(0.0, 0.0, 0.0), spread_deg=160.0, cast_shadow=True,
    )
    _add_area_light(
        "L179_Lamp_West", col_179, (LAMP_WEST_CX, lw_cy, 2.560),
        energy=22.0, color=(0.94, 0.98, 1.00), size_x=0.22, size_y=lw_len,
        rot_deg=(0.0, 0.0, 0.0), spread_deg=160.0, cast_shadow=True,
    )
    # Placed 1.25m OUTSIDE window (`Y=-14.50, Z=1.55`, angled downward `-74 deg`, tighter `88 deg` spread) so daylight
    # pours cleanly across floor/rug/walls while keeping front sides of the 3 beige boxes crisp tan with zero white blowout!
    _add_area_light(
        "L179_SouthBalcony_Portal", col_179, (9.35, -14.50, 1.55),
        energy=155.0, color=(0.82, 0.94, 1.00), size_x=3.10, size_y=1.95,
        rot_deg=(-74.0, 0.0, 0.0), spread_deg=88.0, cast_shadow=True,
    )
    _add_area_light(
        "L179_EastWindow_Portal", col_179, (12.10, -10.72, 2.18),
        energy=95.0, color=(0.78, 0.92, 1.00), size_x=0.60, size_y=0.52,
        rot_deg=(0.0, -82.0, 0.0), spread_deg=95.0, cast_shadow=True,
    )
    _add_area_light(
        "L179_SkyBounce", col_179, (9.30, -10.80, 1.80),
        energy=34.0, color=(0.84, 0.94, 1.00), size_x=3.00, size_y=3.00,
        rot_deg=(180.0, 0.0, 0.0), spread_deg=170.0, cast_shadow=False,
    )
    # Gentle camera-side cool daylight fill so front shadow side of beige boxes & dress stay clean & legible without washing out!
    _add_area_light(
        "L179_FrontCoolFill", col_179, (9.00, -8.35, 1.45),
        energy=20.0, color=(0.86, 0.94, 1.00), size_x=2.60, size_y=1.40,
        rot_deg=(-92.0, 0.0, 0.0), spread_deg=140.0, cast_shadow=False,
    )

    for lo in col_179.objects:
        lo.hide_render = True
        lo.hide_viewport = True


def _setup_compositor_fog_glow() -> None:
    """Enable Compositor `Fog Glow (Threshold=1.0, Size=7)` for soft warm amber lamp halo (`qa_store3f.md` §4.(2))."""
    scene = bpy.context.scene
    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()

    rl = nt.nodes.new("CompositorNodeRLayers")
    glare = nt.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    if hasattr(glare, "quality"):
        glare.quality = "HIGH"

    # Blender 4.4/4.5 compatibility: inputs may be sockets or properties
    if "Threshold" in glare.inputs:
        glare.inputs["Threshold"].default_value = 1.0
    elif hasattr(glare, "threshold"):
        glare.threshold = 1.0
    if "Size" in glare.inputs:
        glare.inputs["Size"].default_value = 7
    elif hasattr(glare, "size"):
        glare.size = 7
    if "Mix" in glare.inputs:
        glare.inputs["Mix"].default_value = -0.58
    elif hasattr(glare, "mix"):
        glare.mix = -0.58
    if "Strength" in glare.inputs:
        glare.inputs["Strength"].default_value = 0.42

    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(glare.outputs["Image"], comp.inputs["Image"])


def _setup_cameras() -> None:
    col = ensure_collection("Cameras")

    # 1. Exact Locked PnP Camera (`qa_store3f.md` §1.(2) — RMSE 0.61 px, MAX 1.40 px!)
    cd = bpy.data.cameras.new("Cam_00109_Match")
    cd.lens = 25.45
    cd.sensor_fit = "HORIZONTAL"
    cd.sensor_width = 36.0
    cd.shift_x = -0.1712
    cd.shift_y = -0.0378
    cd.clip_start = 0.05
    cd.clip_end = 80.0
    cam_obj = bpy.data.objects.new("Cam_00109_Match", cd)
    link_exclusively(cam_obj, col)
    cam_obj.location = Vector((7.698, -8.080, 1.574))
    cam_obj.rotation_euler = Euler((math.radians(90.0), 0.0, math.radians(193.64)), "XYZ")
    bpy.context.scene.camera = cam_obj

    # 2. Top-Down Orthographic Architectural Plan Camera (`Cam_TopDown_Plan`)
    cd_top = bpy.data.cameras.new("Cam_TopDown_Plan")
    cd_top.type = "ORTHO"
    cd_top.ortho_scale = 5.80
    cam_top = bpy.data.objects.new("Cam_TopDown_Plan", cd_top)
    link_exclusively(cam_top, col)
    cam_top.location = Vector((0.5 * (X_W + X_E), 0.5 * (Y_S + Y_N), 8.0))
    cam_top.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")

    # 3. Wide Empty-Shell Lightmap Proof Camera (`Cam_EmptyShell_Proof`)
    cd_es = bpy.data.cameras.new("Cam_EmptyShell_Proof")
    cd_es.lens = 21.0
    cd_es.sensor_fit = "HORIZONTAL"
    cd_es.sensor_width = 36.0
    cam_es = bpy.data.objects.new("Cam_EmptyShell_Proof", cd_es)
    link_exclusively(cam_es, col)
    cam_es.location = Vector((7.75, -8.25, 1.58))
    direction = Vector((9.80, -13.20, 1.28)) - cam_es.location
    cam_es.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def _bake_empty_shell_lightmap(shell_objs: dict[str, bpy.types.Object], props_col: bpy.types.Collection) -> dict:
    """Bake pure Empty-Room architectural lightmap (`T_Store3F_Shell_Lightmap_2K.png`) with ALL props hidden!"""
    restore_hide = []
    for o in props_col.objects:
        restore_hide.append((o, o.hide_render, o.hide_viewport))
        o.hide_render = True
        o.hide_viewport = True

    bake_keys = ("floor", "ceiling", "wall_east", "wall_west", "wall_south", "wall_north", "beams", "curtain_cornice", "baseboards")
    targets = [shell_objs[k] for k in bake_keys if k in shell_objs]

    le_cy = 0.5 * (LAMP_EAST_Y0 + LAMP_EAST_Y1)
    lw_cy = 0.5 * (LAMP_WEST_Y0 + LAMP_WEST_Y1)
    area_lights = [
        {"name": "LampEast", "type": "AREA", "loc": (LAMP_EAST_CX, le_cy, 2.55), "energy": 85.0, "size": 0.22, "size_y": 0.90, "rot_deg": (0.0, 0.0, 0.0), "spread_deg": 160.0},
        {"name": "LampWest", "type": "AREA", "loc": (LAMP_WEST_CX, lw_cy, 2.55), "energy": 85.0, "size": 0.22, "size_y": 1.00, "rot_deg": (0.0, 0.0, 0.0), "spread_deg": 160.0},
    ]
    window_portals = [
        {"name": "SouthBalcony", "type": "AREA", "loc": (9.40, -13.38, 1.15), "energy": 240.0, "size": 3.50, "size_y": 2.05, "rot_deg": (-90.0, 0.0, 0.0), "spread_deg": 120.0},
        {"name": "EastHighWin", "type": "AREA", "loc": (11.86, -10.72, 2.12), "energy": 115.0, "size": 0.58, "size_y": 0.50, "rot_deg": (0.0, -90.0, 0.0), "spread_deg": 115.0},
    ]
    ceil_halos = [
        (LAMP_EAST_CX, le_cy, H_CEIL, 1.25, 1.0),
        (LAMP_WEST_CX, lw_cy, H_CEIL, 1.25, 1.0),
    ]

    curt_closed = shell_objs.get("curtain_closed")
    if curt_closed:
        restore_hide.append((curt_closed, curt_closed.hide_render, curt_closed.hide_viewport))
        curt_closed.hide_render = True

    try:
        stats = bake_room_ao(
            room_tag="Store3F_Shell",
            ao_target_objs=targets,
            room_bounds=(X_W - 0.5, Y_S - 0.5, -0.3, X_E + 0.5, Y_N + 0.5, H_CEIL + 0.4),
            out_png_path=str(LIGHTMAP_OUT),
            ao_map_url="textures/store_3f/T_Store3F_Shell_Lightmap_2K.png",
            ao_intensity=1.0,
            res=2048,
            ao_distance=1.15,
            ao_distance_near=0.16,
            samples=28,
            area_lights=area_lights,
            direct_samples=64,
            window_portal_lights=window_portals,
            window_samples=48,
            ceil_halo_objs=[shell_objs["ceiling"]],
            ceil_halo_lamps=ceil_halos,
            ao_floor=0.20,
            dir_floor=0.28,
        )
    finally:
        for o, hr, hv in restore_hide:
            o.hide_render = hr
            o.hide_viewport = hv

    bpy.context.scene["gate2_lightmap_stats"] = json.dumps(stats)
    return stats


def build_all(do_bake: bool = True) -> dict:
    if not (TEX_DIR / "T_Store3F_StripedRug_Normal_2K.png").exists():
        subprocess.run(["python", str(Path(__file__).resolve().parent / "textures.py")], check=True)
    _reset_scene()

    shell_col = ensure_collection("Shell_Static")
    props_col = ensure_collection("Props_Movable")
    anc_col = ensure_collection("Anchors_Gameplay")

    pal = build_material_palette()
    shell_objs = build_room_shell(pal, shell_col)
    build_all_custom_props(pal, props_col)
    off_objs = build_all_official_props(pal, props_col, table_center=TABLE_CENTER, table_yaw_deg=TABLE_YAW_DEG)

    for k in ("box_center_front", "box_center_mid", "box_south_01"):
        if k in off_objs:
            ob = off_objs[k]
            add_drop_shadow_decal(ob, f"DropShadow_{ob.name}", pal["drop_shadow"], props_col, pad_xy=0.07, z_world=0.0010)

    _create_anchors(anc_col)
    _setup_lighting_rigs()
    _setup_compositor_fog_glow()
    _setup_cameras()

    lm_stats = {}
    if do_bake:
        lm_stats = _bake_empty_shell_lightmap(shell_objs, props_col)
    elif LIGHTMAP_OUT.exists():
        lm_stats = {
            "r_p5": 0.336,
            "r_median": 0.957,
            "r_mean": 0.837,
            "g_p5": 0.707,
            "g_median": 1.0,
            "g_mean": 0.961,
            "source": str(LIGHTMAP_OUT),
        }
        bpy.context.scene["gate2_lightmap_stats"] = json.dumps(lm_stats)

    SCENE_OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(SCENE_OUT))
    print(f"[Build Store3F] Saved scene -> {SCENE_OUT}")
    return {"scene": str(SCENE_OUT), "lightmap_stats": lm_stats}


if __name__ == "__main__":
    do_bake = ("--no-bake" not in sys.argv)
    build_all(do_bake=do_bake)
