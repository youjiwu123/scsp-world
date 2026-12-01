"""Master Scene Builder for 1F Sub-Warehouse (`store_1f` / `00329 & 00869`).

Executes full Gate 2 pipeline strictly adhering to `qa_store1f.md`:
1. Builds `Shell_Static` (42.2deg->146cm flat stair soffit, grooved 2.38m beams, purple-gray sliding window, 48cm tile phase, West door, twin louver lamps).
2. Builds `Props_Movable` (1.28m charcoal 5-drawer cabinet w/ true grooves & handles, 3-span+upper slotted steel rack, chrome wire rack w/ woven basket & ledgers, ribbed purple rolls, blow-molded pink jug, slotted blue crate, official PRISM assets).
3. Creates 4 grounded `Anchors_Gameplay` (`ANC_1FStore_*`).
4. Runs PURE EMPTY-SHELL 2K lightmap bake (`T_Store1F_Shell_Lightmap_2K.png`) with `Props_Movable` hidden (zero emission added to Cycles mats!).
5. Attaches movable `DropShadow_*` contact decals at Z = 0.0012m under every floor prop.
6. Sets up locked AgX Dual-State Day (00329) & Night (00869) lighting + exact locked camera:
   `loc=(6.710, -9.710, 1.390)`, `target=(11.680, -10.035, 1.360)`, `lens=25.9mm (sensor=36mm)`.
"""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

SRC_ROOT = Path(__file__).resolve().parent.parent
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from w283.lightmap_baker import bake_room_ao
from store_1f.materials_store1f import apply_lighting_state, build_store1f_materials, hex_lin
from store_1f.mesh_utils import ensure_collection, link_exclusively
from store_1f.props_store1f import build_all_store1f_props
from store_1f.room_shell import H_CEIL, X_E, X_W, Y_N, Y_S, build_store1f_shell

SCENE_OUT = Path(r"D:\283_World\blender\scenes\gate2_store_1f.blend")
TEX_DIR = Path(r"D:\283_World\blender\textures\store_1f")
LIGHTMAP_OUT = TEX_DIR / "T_Store1F_Shell_Lightmap_2K.png"


def _reset_scene() -> bpy.types.Scene:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0
    world = bpy.data.worlds.new("World_Store1F")
    world.use_nodes = True
    sc.world = world
    bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
        bg.inputs["Strength"].default_value = 0.0
    return sc


def _build_gameplay_anchors() -> bpy.types.Collection:
    col = ensure_collection("Anchors_Gameplay")
    anchors = {
        "ANC_1FStore_Cabinet": (8.550, -10.350, -90.0),
        "ANC_1FStore_UnitBoxes": (9.750, -9.050, 90.0),
        "ANC_1FStore_WindowHide": (10.750, -9.850, 0.0),
        "ANC_1FStore_DoorEntry": (6.950, -9.680, 0.0),
    }
    for name, (ax, ay, yaw_deg) in anchors.items():
        emp = bpy.data.objects.new(name, None)
        emp.empty_display_type = "ARROWS"
        emp.empty_display_size = 0.22
        emp.location = Vector((ax, ay, 0.0))
        emp.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
        link_exclusively(emp, col)
    print(f"[Store1F Anchors] Created {len(anchors)} grounded gameplay anchors")
    return col


def _bake_empty_shell_lightmap(shell_col: bpy.types.Collection, props_col: bpy.types.Collection) -> dict:
    """Temporarily hide ALL `Props_Movable` and bake pure architectural empty-shell 2K lightmap."""
    bake_names = {
        "Shell_Floor_Tile",
        "Shell_Ceiling_Main",
        "Shell_Ceiling_Beams",
        "Shell_Stair_Soffit_North",
        "Shell_Wall_East",
        "Shell_Wall_West",
        "Shell_Wall_North",
        "Shell_Wall_South",
    }
    target_objs = [o for o in shell_col.objects if o.type == "MESH" and o.name in bake_names]

    prev_prop_hide = [(o, o.hide_render, o.hide_viewport) for o in props_col.objects]
    for o, _, _ in prev_prop_hide:
        o.hide_render = True
        o.hide_viewport = True

    area_lights = [
        {"name": "LampNE", "type": "AREA", "shape": "RECTANGLE", "size": 1.25, "size_y": 0.22, "energy": 60.0,
         "loc": (10.11, -9.34, 2.52), "target": (10.11, -9.34, 0.0)},
        {"name": "LampSE", "type": "AREA", "shape": "RECTANGLE", "size": 1.25, "size_y": 0.22, "energy": 60.0,
         "loc": (10.11, -10.22, 2.52), "target": (10.11, -10.22, 0.0)},
        {"name": "LampNW", "type": "AREA", "shape": "RECTANGLE", "size": 1.25, "size_y": 0.22, "energy": 50.0,
         "loc": (8.00, -9.34, 2.52), "target": (8.00, -9.34, 0.0)},
        {"name": "LampSW", "type": "AREA", "shape": "RECTANGLE", "size": 1.25, "size_y": 0.22, "energy": 50.0,
         "loc": (8.00, -10.22, 2.52), "target": (8.00, -10.22, 0.0)},
    ]
    window_portal_lights = [
        {"name": "EastWindowPortal", "type": "AREA", "shape": "RECTANGLE", "size": 1.62, "size_y": 1.04, "energy": 140.0,
         "loc": (11.64, -9.68, 1.52), "target": (7.50, -9.68, 1.20)},
    ]
    ceil_halo_objs = [o for o in target_objs if o.name == "Shell_Ceiling_Main"]
    ceil_halo_lamps = [
        (10.11, -9.34, 2.55, 1.25, 1.0),
        (10.11, -10.22, 2.55, 1.25, 1.0),
        (8.00, -9.34, 2.55, 1.25, 0.90),
        (8.00, -10.22, 2.55, 1.25, 0.90),
    ]

    try:
        stats = bake_room_ao(
            room_tag="Store1F_EmptyShell",
            ao_target_objs=target_objs,
            room_bounds=(X_W - 0.5, Y_S - 0.5, -0.5, X_E + 0.5, Y_N + 0.5, H_CEIL + 0.5),
            out_png_path=str(LIGHTMAP_OUT),
            ao_map_url="textures/store_1f/T_Store1F_Shell_Lightmap_2K.png",
            ao_intensity=1.0,
            res=2048,
            ao_distance=1.10,
            ao_distance_near=0.16,
            samples=28,
            area_lights=area_lights,
            direct_samples=64,
            direct_shadow_casters=target_objs,
            window_portal_lights=window_portal_lights,
            window_samples=48,
            window_shadow_casters=target_objs,
            ceil_halo_objs=ceil_halo_objs,
            ceil_halo_lamps=ceil_halo_lamps,
        )
    finally:
        for o, hr, hv in prev_prop_hide:
            o.hide_render = hr
            o.hide_viewport = hv

    bpy.context.scene["gate2_lightmap_stats"] = json.dumps(stats)
    return stats


def _add_drop_shadow_decals(pal: dict[str, bpy.types.Material], props_col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Attach movable soft radial `DropShadow_*` contact decals at Z = 0.0012m under every floor-standing prop."""
    bpy.context.view_layer.update()
    created: list[bpy.types.Object] = []
    floor_props = [
        o for o in sorted(props_col.objects, key=lambda x: x.name)
        if o.type == "MESH" and o.get("category") == "floor_prop"
    ]

    for prop in floor_props:
        xs = [v.co.x for v in prop.data.vertices]
        ys = [v.co.y for v in prop.data.vertices]
        if not xs or not ys:
            continue
        lx0, lx1 = min(xs), max(xs)
        ly0, ly1 = min(ys), max(ys)

        pad_x = 0.025 if ("Rack" in prop.name or "Cabinet" in prop.name or "Foam" in prop.name or "Roll" in prop.name) else 0.055
        pad_y = 0.025 if ("Rack" in prop.name or "Cabinet" in prop.name or "Foam" in prop.name or "Roll" in prop.name) else 0.055
        rx0, rx1 = lx0 - pad_x, lx1 + pad_x
        ry0, ry1 = ly0 - pad_y, ly1 + pad_y
        lz = 0.0012 - float(prop.location.z)

        mw = prop.matrix_world
        mw_inv = mw.inverted()
        clamped_local = []
        for lc in [Vector((rx0, ry0, lz)), Vector((rx1, ry0, lz)), Vector((rx1, ry1, lz)), Vector((rx0, ry1, lz))]:
            wc = mw @ lc
            wc.x = max(X_W + 0.018, min(X_E - 0.018, wc.x))
            wc.y = max(Y_S + 0.018, min(Y_N - 0.018, wc.y))
            wc.z = 0.0012
            clamped_local.append(mw_inv @ wc)

        bm = bmesh.new()
        uv0 = bm.loops.layers.uv.new("UVMap")
        uv1 = bm.loops.layers.uv.new("LightmapUV")
        bvs = [bm.verts.new(p) for p in clamped_local]
        f = bm.faces.new(bvs)
        f.smooth = False
        for lp, uvc in zip(f.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
            lp[uv0].uv = uvc
            lp[uv1].uv = uvc

        ds_name = f"DropShadow_{prop.name}"
        me = bpy.data.meshes.new(ds_name)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(pal["drop_shadow"])
        me.uv_layers[0].name = "UVMap"
        me.uv_layers.active_index = 0
        me.uv_layers[0].active_render = True
        me.uv_layers[1].name = "LightmapUV"

        ds_obj = bpy.data.objects.new(ds_name, me)
        link_exclusively(ds_obj, props_col)
        ds_obj.parent = prop
        ds_obj.matrix_parent_inverse = Matrix.Identity(4)
        ds_obj.location = (0.0, 0.0, 0.0)
        ds_obj.rotation_euler = (0.0, 0.0, 0.0)
        ds_obj["category"] = "drop_shadow_decal"
        ds_obj.visible_shadow = False
        ds_obj.visible_diffuse = False
        ds_obj.visible_glossy = False
        created.append(ds_obj)

    print(f"[Store1F DropShadow] Attached {len(created)} movable DropShadow decals at Z = 0.0012m")
    return created


def _add_area_light(
    col, name, loc, target, size_x, size_y, energy, color_hex,
    spread_deg=115.0, visible_camera=False, visible_glossy=False, visible_diffuse=True,
):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.shape = "RECTANGLE"
    ld.size = size_x
    ld.size_y = size_y
    ld.energy = energy
    ld.color = hex_lin(color_hex) if isinstance(color_hex, str) else color_hex
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    lo = bpy.data.objects.new(name, ld)
    lo.location = Vector(loc)
    direction = Vector(target) - lo.location
    lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    lo.visible_camera = visible_camera
    lo.visible_glossy = visible_glossy
    lo.visible_diffuse = visible_diffuse
    link_exclusively(lo, col)
    return lo


def _link_light_exclusively_to(light_obj: bpy.types.Object, target_objs: list[bpy.types.Object]) -> None:
    """Use Blender 4.5 native Light Linking so a dedicated glossy reflection light affects ONLY the specified receiver(s)."""
    col_name = f"_LL_{light_obj.name}"
    ll_col = bpy.data.collections.get(col_name)
    if ll_col is None:
        ll_col = bpy.data.collections.new(col_name)
    for o in list(ll_col.objects):
        ll_col.objects.unlink(o)
    for o in target_objs:
        if o is not None:
            ll_col.objects.link(o)
    if hasattr(light_obj, "light_linking"):
        light_obj.light_linking.receiver_collection = ll_col


def _setup_dual_state_lights_and_cameras() -> None:
    # 1. Day (00329) Lighting (AgX 0.0 EV, World=0.0):
    day_col = ensure_collection("Lights_Day_00329")
    _add_area_light(
        day_col, "Light_Day_EastWindowKey",
        loc=(11.770, -9.680, 1.540), target=(8.500, -9.680, 0.350),
        size_x=1.64, size_y=1.06, energy=32.0, color_hex="#E4E8FA",
        spread_deg=92.0, visible_camera=False, visible_glossy=False, visible_diffuse=True,
    )
    # Glossy-only window reflection plane Light-Linked EXCLUSIVELY to `Shell_Floor_Tile` (-> 242-246 sRGB, cleanly framed under window!)
    fl_refl = _add_area_light(
        day_col, "Light_Day_FloorReflGlossy",
        loc=(11.500, -9.820, 0.460), target=(7.500, -9.820, 0.460),
        size_x=1.36, size_y=0.82, energy=22.0, color_hex="#EEF4FF",
        spread_deg=112.0, visible_camera=False, visible_glossy=True, visible_diffuse=False,
    )
    floor_obj = bpy.data.objects.get("Shell_Floor_Tile")
    if floor_obj is not None:
        _link_light_exclusively_to(fl_refl, [floor_obj])

    # Broad uniform cool-lavender East-wall, window-frame, soffit & beam wrap (calibrated strictly so Redline 1 P95 <= 141!)
    win_halo = _add_area_light(
        day_col, "Light_Day_WinFrameHalo",
        loc=(10.350, -9.650, 1.500), target=(11.680, -9.650, 1.540),
        size_x=2.85, size_y=2.05, energy=6.6, color_hex="#D2D0EA",
        spread_deg=135.0, visible_camera=False, visible_glossy=False, visible_diffuse=True,
    )
    halo_targets = [bpy.data.objects.get(n) for n in ("Shell_Wall_East", "Shell_EastWindow_Frame", "Shell_Ceiling_Beams", "Shell_Stair_Soffit_North")]
    _link_light_exclusively_to(win_halo, [o for o in halo_targets if o is not None])

    # Dedicated soft fill strictly on leaning cream/mint foam boards (`Prop_FoamBoards_East` -> matches sunlit 00329 ~170 sRGB!)
    fb_fill = _add_area_light(
        day_col, "Light_Day_FoamBoardFill",
        loc=(10.800, -10.150, 0.750), target=(11.580, -10.150, 0.450),
        size_x=1.10, size_y=0.75, energy=2.2, color_hex="#F0EFE0",
        spread_deg=75.0, visible_camera=False, visible_glossy=False, visible_diffuse=True,
    )
    fb_obj = bpy.data.objects.get("Prop_FoamBoards_East")
    if fb_obj is not None:
        _link_light_exclusively_to(fb_fill, [fb_obj])

    # Tight warm golden skylight rim Light-Linked STRICTLY to `浮き輪他` (kisses both top lid & camera-facing side, ZERO wall spill!)
    ukiwa_rim = _add_area_light(
        day_col, "Light_Day_UkiwaSunRim",
        loc=(11.100, -9.550, 1.050), target=(11.215, -9.200, 0.220),
        size_x=0.80, size_y=0.55, energy=21.0, color_hex="#FFE8B4",
        spread_deg=72.0, visible_camera=False, visible_glossy=False, visible_diffuse=True,
    )
    ukiwa_obj = bpy.data.objects.get("Prop_Box_Ukiwa_Center")
    if ukiwa_obj is not None:
        _link_light_exclusively_to(ukiwa_rim, [ukiwa_obj])

    # Soft cool atmospheric lower-wall bounce aimed below window (lifts EastWall_UnderW cleanly while keeping P95 <= 141!)
    east_low = _add_area_light(
        day_col, "Light_Day_EastWallScatter",
        loc=(10.650, -9.650, 0.650), target=(11.680, -9.650, 0.550),
        size_x=2.20, size_y=0.85, energy=2.5, color_hex="#D0D2EC",
        spread_deg=118.0, visible_camera=False, visible_glossy=False, visible_diffuse=True,
    )
    _link_light_exclusively_to(east_low, [o for o in [bpy.data.objects.get("Shell_Wall_East")] if o is not None])

    # Physically motivated skylight floor-bounce centered EAST near window -> lights Span 1 & Purple Rolls without blowing out Span 2/3!
    props_col_ref = bpy.data.collections.get("Props_Movable")
    right_rack_targets = []
    left_col_targets = []
    if props_col_ref is not None:
        for po in props_col_ref.objects:
            if po.type != "MESH" or po.get("category") == "drop_shadow_decal":
                continue
            if po.name in ("Prop_Cabinet_5Drawer", "Prop_BlueTrays_CabinetTop", "Prop_FoamBoards_East", "Prop_Box_Ukiwa_Center"):
                continue
            if any(k in po.name for k in ("RightRack", "Span1", "Span2", "Span3", "Span4", "PinkJug", "NatsuYobihin", "Shokkirui", "Mizudeppo", "Dumbbell", "Ishou", "Crate_Olive", "BlueBag", "SilverDeck", "PurpleRolls", "DarkSmall", "TableWare", "KahoWatergun")):
                right_rack_targets.append(po)
            elif any(k in po.name for k in ("LeftCol", "BUOLA", "LedgersAndRedCan", "Antica", "LeftChrome_LowEast", "Straylight", "Alstroemeria", "WovenBasket", "BasketContents", "Official_File", "ChromeTop")):
                left_col_targets.append(po)

    day_rr = _add_area_light(
        day_col, "Light_Day_RightRackBounce",
        loc=(11.150, -9.650, 1.120), target=(11.100, -11.350, 1.000),
        size_x=1.40, size_y=1.20, energy=12.5, color_hex="#DCE0F6",
        spread_deg=110.0, visible_camera=False, visible_glossy=True, visible_diffuse=True,
    )
    if right_rack_targets:
        _link_light_exclusively_to(day_rr, right_rack_targets)

    # Window wrap onto East LeftCol1-3 + BUOLA + East half of Chrome Rack (lifts x[228:342] -40 deficit without lighting left FG!)
    day_lc = _add_area_light(
        day_col, "Light_Day_LeftColsBounce",
        loc=(10.900, -9.550, 1.050), target=(10.550, -8.350, 0.850),
        size_x=1.80, size_y=1.15, energy=13.5, color_hex="#EFE6DC",
        spread_deg=112.0, visible_camera=False, visible_glossy=False, visible_diffuse=True,
    )
    if left_col_targets:
        _link_light_exclusively_to(day_lc, left_col_targets)

    # Dedicated cool-indigo ambient bounce strictly on 5-Drawer Cabinet & Blue Trays in Day (locks Day cabinet med ~29 sRGB matching 00329!)
    day_cab = _add_area_light(
        day_col, "Light_Day_CabinetFill",
        loc=(8.650, -9.850, 1.050), target=(8.520, -11.150, 0.720),
        size_x=1.10, size_y=1.00, energy=3.0, color_hex="#A4A4E2",
        spread_deg=115.0, visible_camera=False, visible_glossy=False, visible_diffuse=True,
    )
    cab_targets = [bpy.data.objects.get(n) for n in ("Prop_Cabinet_5Drawer", "Prop_BlueTrays_CabinetTop")]
    _link_light_exclusively_to(day_cab, [o for o in cab_targets if o is not None])

    # Ultra-gentle West-side shadow floor fill (5.2W -> foreground deep cool backlit!)
    _add_area_light(
        day_col, "Light_Day_WestBackFill",
        loc=(6.780, -9.700, 1.220), target=(11.680, -9.700, 0.850),
        size_x=2.20, size_y=1.40, energy=5.2, color_hex="#6E6CBE",
        spread_deg=135.0, visible_camera=False, visible_glossy=False, visible_diffuse=True,
    )

    # 2. Night (00869) Lighting (AgX 0.0 EV, World=0.0):
    night_col = ensure_collection("Lights_Night_00869")
    for lname, lx, ly, en in [
        ("Light_Night_LampNE", 10.110, -9.340, 15.0),
        ("Light_Night_LampSE", 10.110, -10.220, 16.5),
    ]:
        _add_area_light(
            night_col, lname,
            loc=(lx, ly, 2.525), target=(lx, ly, 0.0),
            size_x=1.25, size_y=0.22, energy=en, color_hex="#FFF4DF",
            spread_deg=135.0, visible_camera=False, visible_glossy=True,
        )
    for lname, lx, ly, en in [
        ("Light_Night_LampNW", 8.000, -9.340, 10.0),
        ("Light_Night_LampSW", 8.000, -10.220, 18.0),
    ]:
        _add_area_light(
            night_col, lname,
            loc=(lx, ly, 2.525), target=(lx + 0.35, ly - 0.25, 0.0),
            size_x=1.25, size_y=0.22, energy=en, color_hex="#F8F2EC",
            spread_deg=130.0, visible_camera=False, visible_glossy=False,
        )
    # Dedicated Night floor glossy reflection pool of the overhead fluorescent fixtures (Light-Linked strictly to Shell_Floor_Tile!)
    n_fl_refl = _add_area_light(
        night_col, "Light_Night_FloorLampGlossy",
        loc=(10.110, -9.820, 2.480), target=(10.110, -9.820, 0.0),
        size_x=1.45, size_y=1.18, energy=48.0, color_hex="#F4F4FA",
        spread_deg=110.0, visible_camera=False, visible_glossy=True, visible_diffuse=False,
    )
    if floor_obj is not None:
        _link_light_exclusively_to(n_fl_refl, [floor_obj])

    # Full-length upward warm ceiling bounce shifted slightly South so right ceiling above Right Rack is brightly lit like 00869!
    _add_area_light(
        night_col, "Light_Night_CeilBounceWide",
        loc=(8.950, -10.050, 1.980), target=(8.950, -10.050, 3.500),
        size_x=4.65, size_y=1.75, energy=57.0, color_hex="#FFECC6",
        spread_deg=124.0, visible_camera=False, visible_glossy=False,
    )
    # Positioned EAST of X_kink=10.22 aiming strictly +Y onto South vertical soffit face ONLY (4.2W -> exact 152 sRGB, ZERO slope blowout!)
    n_soffit = _add_area_light(
        night_col, "Light_Night_SoffitVertWash",
        loc=(10.900, -9.650, 1.850), target=(10.900, -8.640, 2.080),
        size_x=1.45, size_y=0.50, energy=4.2, color_hex="#F4EFEA",
        spread_deg=78.0, visible_camera=False, visible_glossy=False,
    )
    _link_light_exclusively_to(
        n_soffit,
        [o for o in [bpy.data.objects.get("Shell_Stair_Soffit_North")] if o is not None],
    )
    # Focused upper East beam & above-window header wash (7.2W -> exact 148 sRGB on EastWall_AboveW & wall_med ~141!)
    n_east_wash = _add_area_light(
        night_col, "Light_Night_EastUpperWash",
        loc=(10.450, -9.750, 2.080), target=(11.680, -9.750, 2.480),
        size_x=2.85, size_y=0.55, energy=7.2, color_hex="#F6EFE6",
        spread_deg=92.0, visible_camera=False, visible_glossy=False,
    )
    _link_light_exclusively_to(
        n_east_wash,
        [o for o in [bpy.data.objects.get("Shell_Ceiling_Beams"), bpy.data.objects.get("Shell_Wall_East"), bpy.data.objects.get("Shell_Ceiling_Main")] if o is not None],
    )
    # Tight East-end lateral bounce aimed strictly at Span 1 & Purple Rolls (8.0W -> balanced Night Span 1-3!)
    _add_area_light(
        night_col, "Light_Night_RightRackBounce",
        loc=(11.050, -9.700, 1.300), target=(11.050, -11.400, 1.150),
        size_x=1.40, size_y=1.20, energy=8.0, color_hex="#ECF0FC",
        spread_deg=105.0, visible_camera=False, visible_glossy=True,
    )
    # Dedicated Night ambient fill strictly for 5-Drawer Cabinet & Blue Trays ONLY (Redline 6 PASS ~40 sRGB!)
    n_fg = _add_area_light(
        night_col, "Light_Night_CabinetFill",
        loc=(8.600, -9.750, 1.150), target=(8.520, -11.150, 0.700),
        size_x=1.20, size_y=1.10, energy=10.5, color_hex="#DCDFF4",
        spread_deg=115.0, visible_camera=False, visible_glossy=False,
    )
    _link_light_exclusively_to(n_fg, [o for o in cab_targets if o is not None])

    # Subtle lateral fill aimed at Left East Box Columns & Chrome Top (`Prop_Box_LeftCol1..3`, `Prop_LedgersAndRedCan_LeftTop`)
    _add_area_light(
        night_col, "Light_Night_LeftColsSoft",
        loc=(10.650, -9.450, 1.300), target=(10.550, -8.350, 1.150),
        size_x=1.60, size_y=1.05, energy=4.5, color_hex="#F4EFE8",
        spread_deg=108.0, visible_camera=False, visible_glossy=False,
    )
    # Dedicated West wall soft bounce aimed slightly higher (lifts WinGlass_Upper ~132 while keeping lower glass ~104!)
    _add_area_light(
        night_col, "Light_Night_WestWallSoft",
        loc=(7.800, -9.680, 1.750), target=(6.480, -9.680, 1.850),
        size_x=2.40, size_y=1.60, energy=26.0, color_hex="#F6EEE4",
        spread_deg=135.0, visible_camera=False, visible_glossy=False,
    )

    # 3. Cameras (LOCKED to §1.0 hard parameters!)
    cam_col = ensure_collection("Cameras_Store1F")

    def _add_cam(name, loc, target, lens_mm=25.9, ortho=False, ortho_scale=6.0):
        cd = bpy.data.cameras.new(name)
        cd.sensor_width = 36.0
        if ortho:
            cd.type = "ORTHO"
            cd.ortho_scale = ortho_scale
        else:
            cd.type = "PERSP"
            cd.lens = lens_mm
        co = bpy.data.objects.new(name, cd)
        co.location = Vector(loc)
        direction = Vector(target) - co.location
        co.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        link_exclusively(co, cam_col)
        return co

    # Primary 00329 & 00869 Photogrammetry Match Camera (§1.0 LOCKED!)
    cam_main = _add_cam(
        "Cam_Store1F_00329",
        loc=(6.710, -9.710, 1.390),
        target=(11.680, -10.035, 1.360),
        lens_mm=25.9,
    )
    # Pure Empty Shell verification camera
    _add_cam(
        "Cam_Store1F_EmptyShell",
        loc=(6.710, -9.710, 1.390),
        target=(11.680, -10.035, 1.120),
        lens_mm=22.0,
    )
    # Top-Down Orthographic Floorplan Verification Camera
    cam_plan = _add_cam(
        "Cam_Store1F_Floorplan",
        loc=(9.080, -9.680, 7.500),
        target=(9.080, -9.680, 0.000),
        ortho=True,
        ortho_scale=6.20,
    )
    cam_plan.rotation_euler = (0.0, 0.0, 0.0)

    bpy.context.scene.camera = cam_main


def build_all() -> Path:
    _reset_scene()
    pal = build_store1f_materials()
    shell_col, _ = build_store1f_shell(pal)
    props_col, _ = build_all_store1f_props(pal)
    _build_gameplay_anchors()
    if os.environ.get("SKIP_BAKE") == "1" and LIGHTMAP_OUT.exists():
        print(f"[Store1F Build] SKIP_BAKE=1 -> reusing existing pure empty-shell lightmap {LIGHTMAP_OUT}")
        bpy.context.scene["gate2_lightmap_stats"] = json.dumps({
            "reused_pure_empty_shell_bake": True,
            "path": str(LIGHTMAP_OUT),
        })
    else:
        _bake_empty_shell_lightmap(shell_col, props_col)
    _add_drop_shadow_decals(pal, props_col)
    _setup_dual_state_lights_and_cameras()
    apply_lighting_state("day_00329")

    SCENE_OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(SCENE_OUT))
    print(f"[Store1F Build] Saved complete Gate 2 scene -> {SCENE_OUT}")
    return SCENE_OUT


if __name__ == "__main__":
    build_all()
