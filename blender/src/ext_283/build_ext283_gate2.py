"""Master Builder for P2.2 · 283 Production Exterior & Seiseki Street Corner (`gate2_ext_283.blend`)."""

from __future__ import annotations

import json
import math
import struct
import subprocess
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

SRC_ROOT = Path(__file__).resolve().parent.parent
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ext_283.building_shell import build_building_shell
from ext_283.coords import (
    C,
    CAM_HERO_LENS,
    CAM_HERO_LOC,
    CAM_HERO_RES,
    CAM_HERO_ROT_DEG,
    CAM_HERO_SENSOR_W,
    CAM_HERO_SHIFT_X,
    CAM_HERO_SHIFT_Y,
    P21_MEET_BLEND,
    SCENE_OUT_PATH,
    SCSP_0010_DIR,
)
from ext_283.materials_ext283 import apply_time_of_day, build_material_palette, setup_scene_lighting_rig
from ext_283.mesh_utils import ensure_collection, link_exclusively
from ext_283.props_official_ext import build_gameplay_anchors, build_official_street_props
from ext_283.storefronts_and_alley import (
    build_1f_cleaning_and_lotto,
    build_1f_pet_shop,
    build_surrounding_buildings,
    build_west_alley_shops_and_entry,
)
from ext_283.street_and_foliage import build_all_trees_shrubs_and_vines, build_street_paving_and_planters
from ext_283.windows_and_clapboard import (
    build_2f_283_window,
    build_2f_clapboard_and_downlights,
    build_3f_balcony_and_windows,
)


def _prepare_textures_via_sys_python() -> dict:
    cmd = [
        "python",
        "-c",
        (
            f"import sys, json; sys.path.insert(0, {str(SRC_ROOT)!r}); "
            "from ext_283.textures_ext283 import prepare_all_textures; "
            "print(json.dumps(prepare_all_textures(), ensure_ascii=False))"
        ),
    ]
    out = subprocess.check_output(cmd, text=True)
    return json.loads(out.strip().splitlines()[-1])


def _import_check_scsp_0010(col: bpy.types.Collection) -> bpy.types.Object | None:
    """Import read-only true 1:1 SCSP 0010 interior meshes at world offset (OX, OY, F2_FLOOR) for BVH audit."""
    man_path = SCSP_0010_DIR / "manifest.json"
    bin_path = SCSP_0010_DIR / "meshes.bin"
    if not man_path.exists() or not bin_path.exists():
        return None
    with man_path.open("r", encoding="utf-8") as f:
        man = json.load(f)
    raw = bin_path.read_bytes()

    ox, oy, oz = C.OX_0010, C.OY_0010, C.F2_FLOOR
    bm = bmesh.new()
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
        v_loc = []
        for vi in range(vc):
            px, py, pz = pos_floats[vi * 3], pos_floats[vi * 3 + 1], pos_floats[vi * 3 + 2]
            v_loc.append(bm.verts.new((px + ox, -pz + oy, py + oz)))
        for ti in range(0, len(v_loc) - 2, 3):
            try:
                bm.faces.new((v_loc[ti], v_loc[ti + 1], v_loc[ti + 2]))
            except ValueError:
                pass

    mesh = bpy.data.meshes.new("CheckSCSP_0010")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("CheckSCSP_0010", mesh)
    link_exclusively(obj, col)
    obj.hide_render = True
    obj.hide_viewport = True
    return obj


def _import_check_p21_shell(col: bpy.types.Collection) -> bpy.types.Object | None:
    """Import read-only P2.1 2F Meeting Room `Shell_Static` shifted by Z=+3.200m into a merged reference mesh."""
    if not P21_MEET_BLEND.exists():
        return None
    with bpy.data.libraries.load(str(P21_MEET_BLEND), link=False) as (data_from, data_to):
        if "Shell_Static" in data_from.collections:
            data_to.collections = ["Shell_Static"]

    loaded_col = next((c for c in data_to.collections if c is not None), None)
    if loaded_col is None:
        return None

    bpy.context.scene.collection.children.link(loaded_col)
    bpy.context.view_layer.update()

    bm = bmesh.new()
    for src_obj in list(loaded_col.objects):
        if src_obj.type == "MESH":
            tmp = bmesh.new()
            tmp.from_mesh(src_obj.data)
            tmp.transform(src_obj.matrix_world)
            tmp.verts.index_update()
            for v in tmp.verts:
                v.co.z += C.F2_FLOOR
            vmap = [bm.verts.new(v.co) for v in tmp.verts]
            for f in tmp.faces:
                try:
                    bm.faces.new([vmap[v.index] for v in f.verts])
                except ValueError:
                    pass
            tmp.free()

    bpy.context.scene.collection.children.unlink(loaded_col)

    # Clean up temporary imported collection & its meshes/objects
    temp_objs = list(loaded_col.objects)
    for to in temp_objs:
        mesh_d = to.data if to.type == "MESH" else None
        bpy.data.objects.remove(to, do_unlink=True)
        if mesh_d is not None and mesh_d.users == 0:
            bpy.data.meshes.remove(mesh_d)
    bpy.data.collections.remove(loaded_col)

    mesh = bpy.data.meshes.new("CheckP21_Meet2F_Shell")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("CheckP21_Meet2F_Shell", mesh)
    link_exclusively(obj, col)
    obj.hide_render = True
    obj.hide_viewport = True
    return obj


def _make_cam(
    col: bpy.types.Collection,
    name: str,
    loc: tuple[float, float, float],
    rot_euler: tuple[float, float, float] | None = None,
    target: tuple[float, float, float] | None = None,
    lens: float = 26.0,
    shift_x: float = 0.0,
    shift_y: float = 0.0,
) -> bpy.types.Object:
    cd = bpy.data.cameras.new(name)
    cd.type = "PERSP"
    cd.lens = lens
    cd.sensor_fit = "AUTO"
    cd.sensor_width = 36.0
    cd.shift_x = shift_x
    cd.shift_y = shift_y
    cd.clip_start = 0.05
    cd.clip_end = 300.0
    cam = bpy.data.objects.new(name, cd)
    cam.rotation_mode = "XYZ"
    link_exclusively(cam, col)
    cam.location = Vector(loc)
    if target is not None:
        cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    elif rot_euler is not None:
        cam.rotation_euler = rot_euler
    return cam


def build_all() -> dict:
    tex_info = _prepare_textures_via_sys_python()

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0

    col_shell = ensure_collection("Shell_Static")
    col_facade = ensure_collection("Windows_And_Facade")
    col_shops = ensure_collection("Storefronts_Alley")
    col_street = ensure_collection("Street_And_Foliage")
    col_official = ensure_collection("Props_Official")
    col_lights = ensure_collection("Lighting_Rig")
    col_cams = ensure_collection("Cameras_Audit")
    col_anc = ensure_collection("Anchors_Gameplay")
    col_ref = ensure_collection("Audit_Reference")

    pal = build_material_palette()

    build_building_shell(pal, col_shell)
    build_2f_clapboard_and_downlights(pal, col_facade)
    build_2f_283_window(pal, col_facade)
    build_3f_balcony_and_windows(pal, col_facade)
    build_1f_pet_shop(pal, col_shops)
    build_1f_cleaning_and_lotto(pal, col_shops)
    build_west_alley_shops_and_entry(pal, col_shops)
    build_surrounding_buildings(pal, col_shops)
    build_street_paving_and_planters(pal, col_street)
    build_all_trees_shrubs_and_vines(pal, col_street)
    official_props = build_official_street_props(pal, col_official)
    anchors = build_gameplay_anchors(col_anc)

    setup_scene_lighting_rig(col_lights)
    apply_time_of_day("day")

    # Import Read-Only Reference Geometry for Dual BVH Audit
    chk10 = _import_check_scsp_0010(col_ref)
    chk21 = _import_check_p21_shell(col_ref)

    # Calibrated Architectural Cameras (Locked to qa_ext283.md §1 exact PnP two-point shift parameters!)
    sc.render.resolution_x = CAM_HERO_RES[0]
    sc.render.resolution_y = CAM_HERO_RES[1]
    sc.render.resolution_percentage = 100
    sc.render.pixel_aspect_x = 1.0
    sc.render.pixel_aspect_y = 1.0

    hero_cam = _make_cam(
        col_cams,
        "Cam_Ext_Hero_00018",
        loc=CAM_HERO_LOC,
        rot_euler=tuple(math.radians(a) for a in CAM_HERO_ROT_DEG),
        lens=CAM_HERO_LENS,
        shift_x=CAM_HERO_SHIFT_X,
        shift_y=CAM_HERO_SHIFT_Y,
    )
    hero_cam.data.sensor_width = CAM_HERO_SENSOR_W
    hero_cam.data.sensor_fit = "AUTO"
    # 2. West Alley 283 1F Entrance + ¥130 Vending Machine close-up camera (shifted ΔY=-16.55m matching new Entry283!)
    _make_cam(
        col_cams,
        "Cam_Ext_WestEntry",
        loc=(-7.65, -24.15, 1.56),
        target=(-2.65, -25.88, 1.36),
        lens=28.0,
    )
    # 3. Wide Street-Corner Overview showing Corner Brick Planter, Crosswalk, Official ParkFence, Official ParkBench & Lotto!
    _make_cam(
        col_cams,
        "Cam_Ext_CornerWide",
        loc=(-10.80, 17.50, 3.80),
        target=(2.20, 3.20, 3.40),
        lens=24.0,
    )
    sc.camera = hero_cam

    # Store texture/weathering metadata on scene
    sc["ext283_tex_info"] = json.dumps(tex_info, ensure_ascii=False)
    sc["ext283_official_props"] = json.dumps(official_props, ensure_ascii=False)
    sc["ext283_anchors"] = json.dumps(anchors, ensure_ascii=False)

    SCENE_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(SCENE_OUT_PATH))
    print(
        f"[build_ext283_gate2] Saved {SCENE_OUT_PATH} | "
        f"official_props={len(official_props)}, anchors={len(anchors)}, "
        f"chk0010={'OK' if chk10 else 'NONE'}, chkP21={'OK' if chk21 else 'NONE'}"
    )
    return {
        "scene": str(SCENE_OUT_PATH),
        "official_props": official_props,
        "anchors": anchors,
        "tex_info": tex_info,
    }


if __name__ == "__main__":
    build_all()
