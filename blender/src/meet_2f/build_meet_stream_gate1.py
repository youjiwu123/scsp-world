"""Master scene builder for 2F Meeting Room & Idol Stream Corner (Gate 1 v3 Approved Blueprint).

Room dimensions: 5.80m (E-W) x 7.75m (N-S) x 2.720m (Ceiling).
Usage:
  "C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" --background --python-exit-code 1 --python D:\283_World\blender\src\meet_2f\build_meet_stream_gate1.py
"""

from __future__ import annotations
import math
import sys
from pathlib import Path
import bpy
from mathutils import Vector

SRC_ROOT = Path(__file__).resolve().parent.parent
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from meet_2f.materials_gate1 import build_gate1_palette
from meet_2f.mesh_utils import ensure_collection, link_exclusively
from meet_2f.room_shell import build_shell_static
from meet_2f.props_custom import build_all_custom_props
from meet_2f.props_official import build_all_official_props

SCENE_OUT_PATH = Path(r"D:\283_World\blender\scenes\gate1_meet_stream_2f.blend")


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0


def build_gameplay_anchors(anchor_coords: dict[str, tuple[float, float, float]]) -> bpy.types.Collection:
    """Create standard `ANC_2FMeet_*` Empty anchors inside `Anchors_Gameplay` for v3 `5.80 x 7.75m` room."""
    col = ensure_collection("Anchors_Gameplay")
    full_anchors = dict(anchor_coords)
    # SW Doorway is at X = 0.00m, Y in [0.75, 1.75]m
    full_anchors["ANC_2FMeet_DoorSW"] = (0.460, 1.250, 0.0)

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


def setup_gate1_lighting_and_cameras() -> None:
    """Configure balanced Cycles daylight + 3 exterior window portals + interior fills & 6 cameras for v3."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"

    world = bpy.data.worlds.new("World_Gate1_Studio")
    scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    bg = wnt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.64, 0.72, 0.82, 1.0)
    bg.inputs["Strength"].default_value = 0.52
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    lcol = ensure_collection("Lighting_Gate1")

    def _add_area_light(
        name: str,
        loc: tuple[float, float, float],
        rot_deg: tuple[float, float, float],
        energy: float,
        size_x: float,
        size_y: float,
        color: tuple[float, float, float] = (1.0, 0.985, 0.96),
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

    # 1. Ceiling soft diffused area fills (placed at Z = 2.60m below 2.72m ceiling)
    _add_area_light("Light_Ceil_North", (2.90, 5.12, 2.60), (0.0, 0.0, 0.0), energy=48.0, size_x=3.4, size_y=2.8)
    _add_area_light("Light_Ceil_South", (3.20, 1.32, 2.60), (0.0, 0.0, 0.0), energy=36.0, size_x=3.2, size_y=2.0)
    _add_area_light("Light_WestCorridor_Fill", (0.95, 3.10, 2.52), (0.0, -12.0, 0.0), energy=24.0, size_x=1.6, size_y=3.2, color=(0.98, 0.98, 1.0))

    # 2. Three Exterior Window Daylight Portals (Window #1 North, Window #2 East Main, Window #3 East Stream)
    _add_area_light("Light_Win1_NorthSky", (3.10, 8.45, 2.55), (-48.0, 0.0, 0.0), energy=65.0, size_x=3.5, size_y=1.3, color=(0.91, 0.95, 1.0))
    _add_area_light("Light_Win2_EastMainSky", (6.50, 5.00, 2.55), (0.0, 48.0, 0.0), energy=80.0, size_x=1.3, size_y=4.3, color=(0.91, 0.95, 1.0))
    _add_area_light("Light_Win3_EastStreamSky", (6.50, 1.33, 2.55), (0.0, 48.0, 0.0), energy=38.0, size_x=1.3, size_y=1.8, color=(0.91, 0.95, 1.0))

    # 3. Six Gate 1 v3 Verification Cameras
    ccol = ensure_collection("Cameras_Gate1")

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
        cdata.clip_end = 50.0
        cobj = bpy.data.objects.new(name, cdata)
        cobj.location = Vector(loc)
        direction = (Vector(target) - Vector(loc)).normalized()
        if abs(direction.z) > 0.999:
            cobj.rotation_euler = (0.0, 0.0, 0.0)
        else:
            cobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler("XYZ")
        link_exclusively(cobj, ccol)
        return cobj

    # Cam 1: Orthographic top-down floorplan centered on `5.80 x 7.75m` room (ortho_scale = 16.0m -> H = 9.00m)
    _aim_camera("Cam_G1_Floorplan", (2.90, 3.875, 9.00), (2.90, 3.875, 0.0), ortho_scale=16.0)

    # Cam 2: Exact 1-point perspective photogrammetry camera matching `00623.jpg` (`X = -3.00m, f = 44.6mm` -> exact 2.145x near/far perspective ratio!)
    # Captures Window #1 (far left), top disc light, NE column+palm, Window #2 (center 4.35m), 3.60x2.00m wide table, cabinets, 2.32m partition, and Window #3 + gray louver unit (far right)!
    _aim_camera("Cam_G1_Conf00623", (-3.00, 4.54, 1.20), (5.80, 4.40, 1.11), lens_mm=44.6)

    # Cam 3: Aligning BV17 North-looking conference table pan (`table_tv_zoom.jpg` & `pan_sequence.jpg` Row 2)
    _aim_camera("Cam_G1_ConfNorthBV17", (0.58, 2.32, 1.44), (2.88, 5.25, 0.86), lens_mm=25.0)

    # Cam 4: Aligning f_060.png compact Southeast stream corner (left whiteboard on 2.32m partition, center Window #3 + gray louver unit + blue chair, right 283 TV!)
    _aim_camera("Cam_G1_StreamBV17", (2.48, 0.68, 1.26), (4.92, 1.38, 1.20), lens_mm=29.0)

    # Cam 5: SW corner high bird's-eye wide overview inside `5.80 x 7.75 x 2.72m` room
    _aim_camera("Cam_G1_PanWide", (0.24, 0.26, 2.46), (3.55, 4.35, 0.72), lens_mm=17.0)

    # Cam 6: Hero props macro close-up (squircle-trapezoid deep-navy chair + 3.60x2.00m table seam bevel + ceramic planter + blinds)
    _aim_camera("Cam_G1_HeroCloseup", (0.55, 3.32, 1.18), (2.55, 5.15, 0.80), lens_mm=28.0, clip_start=0.02)

    scene.camera = bpy.data.objects["Cam_G1_PanWide"]


def build_all() -> None:
    clear_scene()
    pal = build_gate1_palette()
    build_shell_static(pal)
    props_col = ensure_collection("Props_Movable")
    anchors_custom = build_all_custom_props(pal, props_col)
    anchors_official = build_all_official_props(pal, props_col)
    all_anchors = {**anchors_custom, **anchors_official}
    build_gameplay_anchors(all_anchors)
    setup_gate1_lighting_and_cameras()

    SCENE_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(SCENE_OUT_PATH))
    print(f"[Gate1 v3] Saved scene successfully -> {SCENE_OUT_PATH}")


if __name__ == "__main__":
    build_all()
