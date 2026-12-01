"""Master Gate 2 Scene Builder for 2F Meeting Room & Idol Stream Corner (Frozen 0010 L-Corner Coordinates).

Pipeline:
1. Build `Shell_Static` in frozen main-building X, Y coords (`Z=0.000m` local = `F2_FLOOR=3.200m`, `H=2.720m`),
   with gameplay-separated `Blinds_Slats_Win1..3`.
2. Build `Props_Movable` (custom furniture with Gate 2 2K textures + 7 official PRISM props with original diffuse PNGs).
3. Attach movable `DropShadow_<PropName>` soft contact shadow decals (`Z = 0.0012m`) under all floor-standing props.
4. Build 13 `ANC_2FMeet_*` gameplay anchors (including `ANC_2FMeet_DoorSW` & `ANC_2FMeet_Blinds`).
5. Read-only import `CheckSCSP_0010` true meshes (`scsp_scenes/0010/meshes.bin`, `OX=0.955, OY=0.235, OZ=0.0`) for
   BVH zero-overlap proof & joint floorplan render (hidden from main renders).
6. Unwrap non-overlapping `LightmapUV` (UV1) on architectural `Shell_Static` and run PURE EMPTY-SHELL Cycles bake
   (all `Props_Movable` hidden!) -> `D:\\283_World\\blender\\textures\\meet_2f\\T_Meet2F_Shell_Lightmap_2K.png`,
   then attach baked lightmap to static shell materials.
7. Save `D:\\283_World\\blender\\scenes\\gate2_meet_stream_2f.blend`.

Usage:
  "C:\\Program Files\\Blender Foundation\\Blender 4.5\\blender.exe" --background --python-exit-code 1 --python D:\\283_World\\blender\\src\\meet_2f\\build_meet_stream_gate2.py
"""

from __future__ import annotations

import json
import math
import struct
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

SRC_ROOT = Path(__file__).resolve().parent.parent
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from meet_2f.materials_gate2 import (
    TEX_DIR,
    attach_baked_lightmap_to_shell,
    build_gate2_palette,
)
from meet_2f.mesh_utils import ensure_collection, link_exclusively
from meet_2f.props_custom import build_all_custom_props
from meet_2f.props_official import build_all_official_props
from meet_2f.room_shell import (
    X_ALC_W,
    X_EAST,
    X_MAIN_W,
    Y_ALC_N,
    Y_ALC_S,
    Y_NORTH,
    Y_SOUTH,
    build_shell_static,
)

SCENE_OUT_PATH = Path(r"D:\283_World\blender\scenes\gate2_meet_stream_2f.blend")
LIGHTMAP_OUT_PATH = TEX_DIR / "T_Meet2F_Shell_Lightmap_2K.png"
SCSP_0010_DIR = Path(
    r"D:\DeepSeek-Workspaces\default-workspace\projects\shinycolors\output\seiseki_283_world\assets\scsp_scenes\0010"
)

# Tabletop & attached props that should NOT receive floor DropShadow decals
NON_FLOOR_PROP_NAMES = {
    "Prop_TablePlant_01",
    "Prop_TablePlant_02",
    "Prop_Kagamimochi",
    "Prop_NotePC_Conf",
    "Prop_TabletPC_Conf",
    "Prop_TabletPC_Stream",
    "Prop_Binder_Conf",
    "Prop_File_Conf",
    "Screen_283_VideoPlayer",
}

ARCH_LIGHTMAP_NAMES = [
    "Shell_Floor",
    "Shell_Ceiling",
    "Shell_Wall_North",
    "Shell_Wall_South",
    "Shell_Wall_East",
    "Shell_Wall_West_Kitchen",
    "Shell_Wall_West_SWCorner",
    "Shell_Wall_Alcove_North",
    "Shell_Wall_Alcove_South",
    "Shell_Wall_Alcove_West",
    "Shell_Column_NE",
]


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0


def configure_cycles_device() -> str:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    device_types = [d[0] for d in prefs.get_device_types(bpy.context)]
    if "HIP" in device_types:
        prefs.compute_device_type = "HIP"
        prefs.get_devices()
        any_hip = False
        for dev in prefs.devices:
            dev.use = (dev.type == "HIP")
            if dev.use:
                any_hip = True
        if any_hip:
            scene.cycles.device = "GPU"
            return "HIP_GPU"
    scene.cycles.device = "CPU"
    return "CPU"


def build_gameplay_anchors(anchor_coords: dict[str, tuple[float, float, float]]) -> bpy.types.Collection:
    """Create 13 standard `ANC_2FMeet_*` Empty anchors inside `Anchors_Gameplay`."""
    col = ensure_collection("Anchors_Gameplay")
    full_anchors = dict(anchor_coords)
    # 12. SW Entry Doorway inside alcove (facing East into room, aligned with 0010 wood10 Y in [-3.340, -2.486])
    full_anchors["ANC_2FMeet_DoorSW"] = (5.280, -2.913, 0.0)
    # 13. East Main Window #2 Blinds interaction point (GAMEPLAY_DESIGN v2.1 manual open/close!)
    full_anchors["ANC_2FMeet_Blinds"] = (11.150, 1.040, 0.0)

    required_order = [
        "ANC_2FMeet_Whiteboard",
        "ANC_2FMeet_ChairN0",
        "ANC_2FMeet_ChairN1",
        "ANC_2FMeet_ChairN2",
        "ANC_2FMeet_ChairN3",
        "ANC_2FMeet_ChairS0",
        "ANC_2FMeet_ChairS1",
        "ANC_2FMeet_ChairS2",
        "ANC_2FMeet_ChairS3",
        "ANC_2FMeet_StreamChair",
        "ANC_2FMeet_StreamCam",
        "ANC_2FMeet_DoorSW",
        "ANC_2FMeet_Blinds",
    ]
    for name in required_order:
        ax, ay, yaw_deg = full_anchors[name]
        emp = bpy.data.objects.new(name, None)
        emp.empty_display_type = "ARROWS"
        emp.empty_display_size = 0.20
        emp.location = Vector((ax, ay, 0.0))
        emp.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
        link_exclusively(emp, col)
    return col


def add_drop_shadow_decals(pal: dict[str, bpy.types.Material], props_col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Attach `DropShadow_<PropName>` soft radial shadow decals at world Z = 0.0012m under each floor-standing prop."""
    bpy.context.view_layer.update()
    created: list[bpy.types.Object] = []

    floor_props = [
        o for o in sorted(props_col.objects, key=lambda x: x.name)
        if o.type == "MESH"
        and o.name not in NON_FLOOR_PROP_NAMES
        and o.get("category") != "drop_shadow_decal"
    ]

    for prop in floor_props:
        # Compute local-space XY footprint of the prop
        xs = [v.co.x for v in prop.data.vertices]
        ys = [v.co.y for v in prop.data.vertices]
        if not xs or not ys:
            continue
        lx0, lx1 = min(xs), max(xs)
        ly0, ly1 = min(ys), max(ys)

        # Gentle penumbra expansion (smaller for narrow wall-flush cabinets/partitions so decals stay strictly inside room!)
        if "Partition" in prop.name:
            pad_x, pad_y = 0.03, 0.08
        elif "Cabinet" in prop.name or "Bookcase" in prop.name or "Louver" in prop.name:
            pad_x, pad_y = 0.04, 0.02
        elif "Palm" in prop.name:
            # Ground pot shadow only (not wide canopy shadow!)
            lx0, lx1, ly0, ly1 = -0.22, 0.22, -0.22, 0.22
            pad_x, pad_y = 0.04, 0.04
        else:
            pad_x, pad_y = 0.07, 0.07

        rx0, rx1 = lx0 - pad_x, lx1 + pad_x
        ry0, ry1 = ly0 - pad_y, ly1 + pad_y
        # Local Z so world Z = prop.location.z + local_z = 0.0012m
        lz = 0.0012 - float(prop.location.z)

        # Clamp decal corners strictly inside interior room walls (18mm inset from baseboard/walls)
        mw = prop.matrix_world
        mw_inv = mw.inverted()
        local_corners = [
            Vector((rx0, ry0, lz)),
            Vector((rx1, ry0, lz)),
            Vector((rx1, ry1, lz)),
            Vector((rx0, ry1, lz)),
        ]
        clamped_local = []
        for lc in local_corners:
            wc = mw @ lc
            wc.x = max(X_MAIN_W + 0.020, min(X_EAST - 0.020, wc.x))
            wc.y = max(Y_SOUTH + 0.020, min(Y_NORTH - 0.020, wc.y))
            wc.z = 0.0012
            clamped_local.append(mw_inv @ wc)

        bm = bmesh.new()
        uv0 = bm.loops.layers.uv.new("UVMap")
        uv1 = bm.loops.layers.uv.new("LightmapUV")
        bverts = [bm.verts.new(p) for p in clamped_local]
        f = bm.faces.new(bverts)
        f.smooth = False
        for lp, uvc in zip(f.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
            lp[uv0].uv = uvc
            lp[uv1].uv = uvc

        ds_name = f"DropShadow_{prop.name}"
        mesh = bpy.data.meshes.new(ds_name)
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(pal["drop_shadow"])
        mesh.uv_layers[0].name = "UVMap"
        mesh.uv_layers.active_index = 0
        mesh.uv_layers[0].active_render = True
        mesh.uv_layers[1].name = "LightmapUV"

        ds_obj = bpy.data.objects.new(ds_name, mesh)
        link_exclusively(ds_obj, props_col)
        ds_obj.parent = prop
        ds_obj.matrix_parent_inverse = Matrix.Identity(4)
        ds_obj.location = (0.0, 0.0, 0.0)
        ds_obj.rotation_euler = (0.0, 0.0, 0.0)
        ds_obj["category"] = "drop_shadow_decal"
        # Decal receives light cleanly and NEVER casts shadow itself!
        ds_obj.visible_shadow = False
        ds_obj.visible_diffuse = False
        ds_obj.visible_glossy = False
        created.append(ds_obj)

    print(f"[Gate2] Attached {len(created)} movable DropShadow decals at Z = 0.0012m")
    return created


def import_check_scsp_0010(pal: dict[str, bpy.types.Material]) -> bpy.types.Object:
    """Read-only load `scsp_scenes/0010/meshes.bin` indoor meshes in frozen main-building coords (hidden by default)."""
    col = ensure_collection("CheckSCSP_0010_Ref")
    with (SCSP_0010_DIR / "manifest.json").open("r", encoding="utf-8") as f:
        man = json.load(f)
    raw = (SCSP_0010_DIR / "meshes.bin").read_bytes()

    ox, oy, oz = 0.955, 0.235, 0.0
    bm = bmesh.new()
    loaded_mesh_count = 0
    for it in man["meshes"]:
        n = it["name"]
        g = it.get("group", "")
        if g.startswith("sky_") or g in ("outdoor", "backdrop") or any(k in n for k in ("Sky_", "Wood_", "Moji_", "Cloud", "BG_")):
            continue
        if it["bboxMax"][1] > 2.80 or it["bboxMax"][0] > 5.50:
            continue
        vc = it["vertCount"]
        bo = it["byteOffset"]
        pos_floats = struct.unpack_from(f"<{vc * 3}f", raw, bo)
        verts_local = []
        for vi in range(vc):
            px, py, pz = pos_floats[vi * 3], pos_floats[vi * 3 + 1], pos_floats[vi * 3 + 2]
            bx = px + ox
            by = -pz + oy
            bz = py + oz
            verts_local.append(bm.verts.new((bx, by, bz)))
        for ti in range(0, len(verts_local) - 2, 3):
            try:
                bm.faces.new((verts_local[ti], verts_local[ti + 1], verts_local[ti + 2]))
            except ValueError:
                pass
        loaded_mesh_count += 1

    me = bpy.data.meshes.new("CheckSCSP_0010")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(pal["check_0010"])
    ob = bpy.data.objects.new("CheckSCSP_0010", me)
    link_exclusively(ob, col)
    # Hidden from main renders (used for BVH collision audit & joint floorplan proof!)
    ob.hide_render = True
    ob.hide_viewport = True
    ob["scsp_loaded_submeshes"] = loaded_mesh_count
    print(f"[Gate2] Loaded CheckSCSP_0010 ({loaded_mesh_count} indoor meshes, {len(me.polygons)} tris) read-only")
    return ob


def setup_gate2_lighting_and_cameras(pal: dict[str, bpy.types.Material]) -> None:
    """Configure bright, airy anime-grade URP-like Cycles daylight + sky backplates + 8 Gate 2.5 cameras."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"

    # Airy bright sky world (for crisp bright exterior light visible through window blinds!)
    world = bpy.data.worlds.new("World_Gate2_AnimeDay")
    scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    bg = wnt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.82, 0.90, 0.98, 1.0)
    bg.inputs["Strength"].default_value = 0.85
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    lcol = ensure_collection("Lighting_Gate2")

    def _add_area_light(
        name: str,
        loc: tuple[float, float, float],
        rot_deg: tuple[float, float, float],
        energy: float,
        size_x: float,
        size_y: float,
        color: tuple[float, float, float] = (1.0, 0.985, 0.955),
    ) -> bpy.types.Object:
        ldata = bpy.data.lights.new(name, type="AREA")
        ldata.shape = "RECTANGLE"
        ldata.size = size_x
        ldata.size_y = size_y
        ldata.energy = energy
        ldata.color = color
        lobj = bpy.data.objects.new(name, ldata)
        lobj.location = Vector(loc)
        lobj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        lobj.visible_camera = False
        link_exclusively(lobj, lcol)
        return lobj

    def _add_sky_backplate(
        name: str,
        corners: list[tuple[float, float, float]],
    ) -> bpy.types.Object:
        """Luminous exterior clear-sky panel behind blinds (visible_shadow=False so sun/sky portals shine through!)."""
        bm = bmesh.new()
        verts = [bm.verts.new(c) for c in corners]
        bm.faces.new(verts)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(pal["sky_backplate"])
        ob = bpy.data.objects.new(name, me)
        ob.visible_shadow = False
        # Visible to camera, glossy reflections & glass transmission -> crisp sky slits & tabletop reflection without nuking diffuse!
        ob.visible_diffuse = False
        ob.visible_glossy = True
        link_exclusively(ob, lcol)
        return ob

    # 0. Luminous Exterior Clear-Sky Backplates behind all 3 windows (gives crisp bright sky-white blind glow!)
    _add_sky_backplate(
        "SkyBackplate_Win1",
        [(7.00, 3.92, 0.90), (10.90, 3.92, 0.90), (10.90, 3.92, 2.52), (7.00, 3.92, 2.52)],
    )
    _add_sky_backplate(
        "SkyBackplate_Win2",
        [(11.94, -1.40, 0.90), (11.94, 3.25, 0.90), (11.94, 3.25, 2.52), (11.94, -1.40, 2.52)],
    )
    _add_sky_backplate(
        "SkyBackplate_Win3",
        [(11.94, -4.35, 0.90), (11.94, -1.90, 0.90), (11.94, -1.90, 2.52), (11.94, -4.35, 2.52)],
    )

    # 1. Interior warm-white diffused ceiling fills + gentle upward disc-lamp ceiling halos (clean contrast vs disc lamp!)
    _add_area_light("Light_Ceil_North", (9.00, 1.04, 2.60), (0.0, 0.0, 0.0), energy=68.0, size_x=4.0, size_y=3.4, color=(1.0, 0.988, 0.962))
    _add_area_light("Light_Ceil_South", (9.45, -3.05, 2.60), (0.0, 0.0, 0.0), energy=52.0, size_x=3.5, size_y=2.5, color=(1.0, 0.988, 0.962))
    _add_area_light("Light_CeilHalo_North", (9.92, 0.71, 2.54), (180.0, 0.0, 0.0), energy=8.5, size_x=1.20, size_y=1.20, color=(1.0, 0.992, 0.970))
    _add_area_light("Light_CeilHalo_South", (9.35, -3.05, 2.54), (180.0, 0.0, 0.0), energy=6.0, size_x=1.15, size_y=1.15, color=(1.0, 0.992, 0.970))
    _add_area_light("Light_Alcove_Fill", (5.68, -2.18, 2.58), (0.0, 0.0, 0.0), energy=22.0, size_x=1.3, size_y=2.0, color=(1.0, 0.985, 0.955))
    _add_area_light("Light_WestWalkway_Fill", (7.10, -0.80, 2.56), (0.0, -8.0, 0.0), energy=22.0, size_x=1.4, size_y=3.6, color=(0.995, 0.988, 0.975))

    # 2. Three Exterior Window Daylight Portals + Soft Angled Morning Sun (paints warm sunlight wash on NE column & floor!)
    _add_area_light("Light_Win1_NorthSky", (8.95, 4.35, 2.35), (-50.0, 0.0, 0.0), energy=82.0, size_x=3.6, size_y=1.4, color=(0.95, 0.98, 1.0))
    _add_area_light("Light_Win2_EastMainSky", (12.35, 0.92, 2.35), (0.0, 50.0, 0.0), energy=102.0, size_x=1.4, size_y=4.35, color=(0.97, 0.985, 1.0))
    _add_area_light("Light_Win3_EastStreamSky", (12.35, -3.12, 2.35), (0.0, 50.0, 0.0), energy=60.0, size_x=1.4, size_y=2.2, color=(0.96, 0.98, 1.0))

    # Soft angled morning sun from East-Northeast casting warm daylight wash across NE column side & left blinds (00623!)
    sun_data = bpy.data.lights.new("Light_MorningSun_NE", type="SUN")
    sun_data.energy = 1.15
    sun_data.color = (1.0, 0.965, 0.885)
    sun_data.angle = math.radians(10.0)
    sun_obj = bpy.data.objects.new("Light_MorningSun_NE", sun_data)
    sun_obj.location = Vector((14.0, 5.5, 4.5))
    sun_dir = (Vector((9.2, 1.8, 0.8)) - sun_obj.location).normalized()
    sun_obj.rotation_euler = sun_dir.to_track_quat("-Z", "Y").to_euler("XYZ")
    link_exclusively(sun_obj, lcol)

    # 3. Eight Gate 2.5 Verification Cameras
    ccol = ensure_collection("Cameras_Gate2")

    def _aim_camera(
        name: str,
        loc: tuple[float, float, float],
        target: tuple[float, float, float],
        lens_mm: float = 28.0,
        ortho_scale: float | None = None,
        clip_start: float = 0.05,
    ) -> bpy.types.Object:
        cdata = bpy.data.cameras.new(name)
        if ortho_scale is not None:
            cdata.type = "ORTHO"
            cdata.ortho_scale = ortho_scale
        else:
            cdata.type = "PERSP"
            cdata.lens = lens_mm
            cdata.sensor_width = 36.0
        cdata.clip_start = clip_start
        cdata.clip_end = 60.0
        cobj = bpy.data.objects.new(name, cdata)
        cobj.location = Vector(loc)
        direction = (Vector(target) - Vector(loc)).normalized()
        if abs(direction.z) > 0.999:
            cobj.rotation_euler = (0.0, 0.0, 0.0)
        else:
            cobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler("XYZ")
        link_exclusively(cobj, ccol)
        return cobj

    # Cam 1: Joint 0010 + Meeting Room Top-Down Orthographic Floorplan
    _aim_camera("Cam_G2_JointFloorplan", (7.45, -0.58, 10.50), (7.45, -0.58, 0.0), ortho_scale=16.6)

    # Cam 2: Exact 1-point perspective photogrammetry match to `00623.jpg` (`f = 44.6mm`)
    _aim_camera("Cam_G2_Conf00623", (2.880, 0.454, 1.20), (11.680, 0.314, 1.11), lens_mm=44.6)

    # Cam 3: BV17 `f_008.png` — Inside SW Entry Alcove looking North at true 1.66m Pantry South wall
    _aim_camera("Cam_G2_BV17_F008", (5.560, -2.420, 1.32), (5.840, -0.780, 1.02), lens_mm=26.0)

    # Cam 4: BV17 `f_015.png` — Past Pantry East Wall (`X=6.480` + frameless poster!) + 6 wood planks + Conference Table
    _aim_camera("Cam_G2_BV17_F015", (6.840, -1.580, 1.44), (7.860, 1.320, 1.02), lens_mm=26.0)

    # Cam 5: BV17 `f_060.png` — SE Stream Corner (Orthogonal Whiteboard + Win #3 + Gray Louver + Orthogonal Stream Desk & Kagamimochi + Glowing Orthogonal 283 TV!)
    _aim_camera("Cam_G2_StreamBV17", (8.420, -3.220, 1.25), (11.340, -2.980, 1.18), lens_mm=30.0)

    # Cam 6: BV17 `f_028.png` & `f_045.png` Close-Up (Clean Whiteboard + Official Handycam & Tripod + 4-Louver Gray Unit + Win #3!)
    _aim_camera("Cam_G2_BV17_F028", (8.360, -2.960, 1.44), (10.820, -2.350, 1.08), lens_mm=30.0)

    # Cam 7: High Wide Interior Overview from SW Corner looking NE across the entire room
    _aim_camera("Cam_G2_PanWide", (6.680, -4.320, 2.36), (9.550, 0.550, 0.78), lens_mm=17.5)

    # Cam 8: Empty-Shell Proof Wide View
    _aim_camera("Cam_G2_EmptyShell", (6.720, -4.360, 2.32), (9.350, 0.550, 0.68), lens_mm=18.0)

    scene.camera = bpy.data.objects["Cam_G2_PanWide"]

    # Clean bright luminous URP-like anime sRGB exposure (calibrated -0.70 -> zero blowout, rich 00623 anime contrast!)
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.70
    scene.view_settings.gamma = 1.0


def bake_pure_empty_shell_lightmap(pal: dict[str, bpy.types.Material]) -> dict[str, float]:
    """Unwrap non-overlapping UV1 `LightmapUV` on architectural shell and bake PURE EMPTY-SHELL irradiance!

    CRITICAL: All `Props_Movable` and `CheckSCSP_0010` are hidden during bake so ZERO furniture shadow stains
    can ever be baked into the floor or walls!
    """
    scene = bpy.context.scene
    dev_used = configure_cycles_device()

    arch_objs = [bpy.data.objects[n] for n in ARCH_LIGHTMAP_NAMES if n in bpy.data.objects]

    # 1. Prepare clean non-overlapping UV1 (`LightmapUV`) across all architectural shell meshes jointly
    bpy.ops.object.select_all(action="DESELECT")
    for obj in arch_objs:
        mesh = obj.data
        lm_uv = mesh.uv_layers.get("LightmapUV")
        if lm_uv is None:
            lm_uv = mesh.uv_layers.new(name="LightmapUV")
        # Make LightmapUV active for editing & baking while keeping UVMap active_render for Base Color textures!
        mesh.uv_layers.active = lm_uv
        if "UVMap" in mesh.uv_layers:
            mesh.uv_layers["UVMap"].active_render = True
        obj.select_set(True)

    bpy.context.view_layer.objects.active = arch_objs[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.014, correct_aspect=True, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")

    # 2. Create 2048x2048 bake target image & temporarily select it in every architectural material
    lm_name = "T_Meet2F_Shell_Lightmap_2K"
    if lm_name in bpy.data.images:
        bpy.data.images.remove(bpy.data.images[lm_name])
    lm_img = bpy.data.images.new(lm_name, width=2048, height=2048, alpha=False, float_buffer=False)
    lm_img.colorspace_settings.name = "sRGB"

    temp_bake_nodes: list[tuple[bpy.types.NodeTree, bpy.types.Node]] = []
    for key in ("floor", "wall", "ceiling"):
        mat = pal[key]
        nt = mat.node_tree
        for n in nt.nodes:
            n.select = False
        bnode = nt.nodes.new("ShaderNodeTexImage")
        bnode.name = "_TEMP_BAKE_TARGET"
        bnode.image = lm_img
        bnode.location = (520, -280)
        bnode.select = True
        nt.nodes.active = bnode
        temp_bake_nodes.append((nt, bnode))

    # 3. STRICTLY hide ALL `Props_Movable` and `CheckSCSP_0010` before baking!
    props_col = bpy.data.collections["Props_Movable"]
    prev_prop_hide = {o.name: o.hide_render for o in props_col.objects}
    for o in props_col.objects:
        o.hide_render = True
    chk_obj = bpy.data.objects.get("CheckSCSP_0010")
    if chk_obj:
        chk_obj.hide_render = True

    # 4. Temporarily scale interior/window lights to 0.42x during pure irradiance bake so floor/walls capture rich
    #    unclipped soft window-wash gradients & creamy corner AO (0.45..0.95) instead of saturating to 1.0!
    lcol = bpy.data.collections["Lighting_Gate2"]
    prev_energies = {l.name: l.data.energy for l in lcol.objects if l.type == "LIGHT"}
    for l in lcol.objects:
        if l.type == "LIGHT":
            l.data.energy = prev_energies[l.name] * 0.42

    scene.cycles.samples = 64
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 4
    scene.render.bake.use_pass_direct = True
    scene.render.bake.use_pass_indirect = True
    scene.render.bake.use_pass_color = False
    scene.render.bake.margin = 10
    scene.render.bake.use_clear = True

    print(f"[Gate2 Lightmap] Baking 2048x2048 pure empty-shell lightmap on {dev_used} (all Props_Movable hidden)...")
    bpy.ops.object.bake(type="DIFFUSE")

    # Restore full live render light energies immediately after bake!
    for l in lcol.objects:
        if l.type == "LIGHT":
            l.data.energy = prev_energies[l.name]

    # Save baked lightmap to disk
    LIGHTMAP_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    lm_img.filepath_raw = str(LIGHTMAP_OUT_PATH)
    lm_img.file_format = "PNG"
    lm_img.save()

    # Measure baked lightmap pixel stats (sanity check: airy non-black irradiance)
    import numpy as np
    px = np.array(lm_img.pixels[:], dtype=np.float32).reshape((-1, 4))[:, :3]
    lum = 0.2126 * px[:, 0] + 0.7152 * px[:, 1] + 0.0722 * px[:, 2]
    non_zero = lum[lum > 0.01]
    stats = {
        "mean_luma": round(float(non_zero.mean()) if len(non_zero) else 0.0, 4),
        "p10_luma": round(float(np.percentile(non_zero, 10)) if len(non_zero) else 0.0, 4),
        "p90_luma": round(float(np.percentile(non_zero, 90)) if len(non_zero) else 0.0, 4),
        "max_luma": round(float(non_zero.max()) if len(non_zero) else 0.0, 4),
    }
    print(f"[Gate2 Lightmap] Saved {LIGHTMAP_OUT_PATH} | stats={stats}")

    # 5. Cleanup temporary bake nodes, restore active UVMap, restore Props_Movable visibility, wire lightmap into shell!
    for nt, bnode in temp_bake_nodes:
        nt.nodes.remove(bnode)
    for obj in arch_objs:
        if "UVMap" in obj.data.uv_layers:
            obj.data.uv_layers.active = obj.data.uv_layers["UVMap"]
            obj.data.uv_layers["UVMap"].active_render = True
        obj.select_set(False)
    for o in props_col.objects:
        o.hide_render = prev_prop_hide[o.name]

    attach_baked_lightmap_to_shell(pal, LIGHTMAP_OUT_PATH, radiosity_strength=0.14)
    return stats


def build_all() -> None:
    clear_scene()
    pal = build_gate2_palette()
    build_shell_static(pal)
    props_col = ensure_collection("Props_Movable")
    anchors_custom = build_all_custom_props(pal, props_col)
    anchors_official = build_all_official_props(pal, props_col)
    all_anchors = {**anchors_custom, **anchors_official}
    build_gameplay_anchors(all_anchors)
    add_drop_shadow_decals(pal, props_col)
    import_check_scsp_0010(pal)
    setup_gate2_lighting_and_cameras(pal)
    lm_stats = bake_pure_empty_shell_lightmap(pal)
    bpy.context.scene["gate2_lightmap_stats"] = json.dumps(lm_stats)

    SCENE_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(SCENE_OUT_PATH))
    print(f"[Gate2] Saved complete scene -> {SCENE_OUT_PATH}")


if __name__ == "__main__":
    build_all()
