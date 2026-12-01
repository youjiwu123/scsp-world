"""Gate 2 Dual-Layer BVH Audit, Zero-Rogue-Emission Guard & High-Precision Cycles Renderer for store_1f.

Enforces `qa_store1f.md` hard gates:
- Dual-layer BVH overlaps (>0.5mm AND >4.0mm) == 0 across Shell_Static & Props_Movable
- Zero rogue Emission on all walls, ceiling, floor, cabinets, racks, and cardboard boxes
- Cycles Pixel Filter = Blackman-Harris (Width = 1.15 px), OIDN Albedo+Normal Accurate, Samples >= 512 (default 512)
- Renders Day (00329), Night (00869), Empty-Shell Proof, Orthographic Floorplan
- Runs `compose_forensics_store1f.py` enforcing ALL 8 photometric/geometric/MAE redlines!
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SRC_ROOT = Path(__file__).resolve().parent.parent
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from store_1f.materials_store1f import apply_lighting_state

SCENE_PATH = Path(r"D:\283_World\blender\scenes\gate2_store_1f.blend")
RENDER_DIR = Path(r"D:\283_World\blender\renders\gate2_store_1f")
TEX_DIR = Path(r"D:\283_World\blender\textures\store_1f")
REPORT_JSON = RENDER_DIR / "gate2_store_1f_audit_report.json"

REQUIRED_ANCHORS = [
    "ANC_1FStore_Cabinet",
    "ANC_1FStore_UnitBoxes",
    "ANC_1FStore_WindowHide",
    "ANC_1FStore_DoorEntry",
]

ALLOWED_EMISSIVE_MATS = {
    "Mat_Store1F_WindowBackdrop",
    "Mat_Store1F_LampTube",
}


def _world_bvh(obj: bpy.types.Object, shrink_m: float = 0.0) -> tuple[BVHTree, Vector, Vector, int]:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    bm.normal_update()

    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    bmin = Vector((min(xs), min(ys), min(zs)))
    bmax = Vector((max(xs), max(ys), max(zs)))
    dims = bmax - bmin

    if shrink_m > 0.0:
        min_dim = min(dims.x, dims.y, dims.z)
        safe = min(shrink_m, 0.22 * min_dim)
        if safe > 1e-6:
            for v in bm.verts:
                v.co -= v.normal * safe

    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    tri_count = len(bm.faces)
    tree = BVHTree.FromBMesh(bm, epsilon=0.0)
    bm.free()
    return tree, bmin, bmax, tri_count


def _aabb_hit(a0: Vector, a1: Vector, b0: Vector, b1: Vector, pad: float = 0.002) -> bool:
    return (
        a0.x <= b1.x + pad and a1.x >= b0.x - pad
        and a0.y <= b1.y + pad and a1.y >= b0.y - pad
        and a0.z <= b1.z + pad and a1.z >= b0.z - pad
    )


def _check_zero_rogue_emission() -> list[dict]:
    """Verify NO wall/ceiling/floor/cabinet/box material carries non-zero Emission Strength!"""
    rogue = []
    for mat in bpy.data.materials:
        if mat.name in ALLOWED_EMISSIVE_MATS or not mat.use_nodes:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED" and "Emission Strength" in node.inputs:
                inp = node.inputs["Emission Strength"]
                if inp.is_linked or float(inp.default_value) > 1e-5:
                    rogue.append({"material": mat.name, "emission_strength": float(inp.default_value), "linked": inp.is_linked})
            elif node.type == "EMISSION":
                rogue.append({"material": mat.name, "node": node.name})
    return rogue


def run_bvh_and_asset_audit() -> dict:
    bpy.context.view_layer.update()
    shell_col = bpy.data.collections["Shell_Static"]
    props_col = bpy.data.collections["Props_Movable"]
    anc_col = bpy.data.collections["Anchors_Gameplay"]

    shell_objs = sorted([o for o in shell_col.objects if o.type == "MESH"], key=lambda o: o.name)
    all_props = sorted([o for o in props_col.objects if o.type == "MESH"], key=lambda o: o.name)
    drop_shadows = [o for o in all_props if o.get("category") == "drop_shadow_decal"]
    solid_props = [o for o in all_props if o.get("category") != "drop_shadow_decal"]
    anc_objs = sorted([o for o in anc_col.objects if o.type == "EMPTY"], key=lambda o: o.name)

    solid_objs = shell_objs + solid_props
    trees_05: dict[str, BVHTree] = {}
    trees_4mm: dict[str, BVHTree] = {}
    bboxes: dict[str, tuple[Vector, Vector]] = {}
    tris_map: dict[str, int] = {}

    for o in solid_objs:
        t05, bmin, bmax, ntri = _world_bvh(o, shrink_m=0.00025)  # 0.5mm combined
        t4, _, _, _ = _world_bvh(o, shrink_m=0.0020)             # 4.0mm combined
        trees_05[o.name] = t05
        trees_4mm[o.name] = t4
        bboxes[o.name] = (bmin, bmax)
        tris_map[o.name] = ntri

    for ds in drop_shadows:
        _, bmin, bmax, ntri = _world_bvh(ds, shrink_m=0.0)
        bboxes[ds.name] = (bmin, bmax)
        tris_map[ds.name] = ntri

    overlaps_05 = {"prop_vs_prop": [], "prop_vs_shell": [], "shell_vs_shell": []}
    overlaps_4mm = {"prop_vs_prop": [], "prop_vs_shell": [], "shell_vs_shell": []}

    def _chk(a: bpy.types.Object, b: bpy.types.Object, cat: str):
        a0, a1 = bboxes[a.name]
        b0, b1 = bboxes[b.name]
        if not _aabb_hit(a0, a1, b0, b1):
            return
        ov05 = trees_05[a.name].overlap(trees_05[b.name])
        if ov05:
            overlaps_05[cat].append({"obj_a": a.name, "obj_b": b.name, "tri_pairs_gt_0_5mm": len(ov05)})
            ov4 = trees_4mm[a.name].overlap(trees_4mm[b.name])
            if ov4:
                overlaps_4mm[cat].append({"obj_a": a.name, "obj_b": b.name, "tri_pairs_gt_4mm": len(ov4)})

    for i in range(len(solid_props)):
        for j in range(i + 1, len(solid_props)):
            _chk(solid_props[i], solid_props[j], "prop_vs_prop")
    for p in solid_props:
        for s in shell_objs:
            _chk(p, s, "prop_vs_shell")
    for i in range(len(shell_objs)):
        for j in range(i + 1, len(shell_objs)):
            _chk(shell_objs[i], shell_objs[j], "shell_vs_shell")

    # Grounding check
    grounding_fail = []
    for p in all_props:
        bmin, bmax = bboxes[p.name]
        cat = p.get("category", "shelf_prop")
        mz = round(float(bmin.z), 5)
        if cat == "drop_shadow_decal":
            ok = (0.0008 <= mz <= 0.0018) and (p.parent is not None)
        elif cat == "floor_prop":
            ok = (0.0000 <= mz <= 0.0020)
        else:
            ok = (mz > 0.050 and float(bmax.z) < 2.595)
        if not ok:
            grounding_fail.append({"name": p.name, "category": cat, "min_z": mz, "max_z": round(float(bmax.z), 4)})

    # Textures & Official FBX reuse audit
    expected_tex = [
        "T_Store1F_FloorTile_2K.png",
        "T_Store1F_WallPlaster_2K.png",
        "T_Store1F_CeilingPlaster_2K.png",
        "T_Store1F_CabinetMetal_2K.png",
        "T_Store1F_CardboardLabels_2K.png",
        "T_Store1F_DropShadow_Soft.png",
        "T_Store1F_Shell_Lightmap_2K.png",
    ]
    tex_ok = {t: (TEX_DIR / t).exists() for t in expected_tex}
    official_tex = sorted([p.name for p in (TEX_DIR / "official").glob("*.png")]) if (TEX_DIR / "official").exists() else []
    official_fbx_used = sorted({o.get("official_fbx_source") for o in solid_props if o.get("official_fbx_source")})
    rogue_em = _check_zero_rogue_emission()

    anc_names = [a.name for a in anc_objs]
    anchors_ok = all(n in anc_names for n in REQUIRED_ANCHORS)

    tot_05 = sum(len(v) for v in overlaps_05.values())
    tot_4mm = sum(len(v) for v in overlaps_4mm.values())

    report = {
        "room_id": "store_1f",
        "scene": str(SCENE_PATH),
        "coordinate_system": "Frozen Main-Building X in [6.480, 11.680]m, Y in [-11.460, -7.900]m, local Z=0 (F1_FLOOR=0.050m), H=2.600m",
        "summary": {
            "shell_mesh_count": len(shell_objs),
            "movable_solid_prop_count": len(solid_props),
            "drop_shadow_decal_count": len(drop_shadows),
            "gameplay_anchor_count": len(anc_objs),
            "total_tris": sum(tris_map.values()),
            "bvh_overlaps_gt_4mm": tot_4mm,
            "bvh_overlaps_gt_0_5mm": tot_05,
            "prop_vs_prop_gt_0_5mm": len(overlaps_05["prop_vs_prop"]),
            "prop_vs_shell_gt_0_5mm": len(overlaps_05["prop_vs_shell"]),
            "shell_vs_shell_gt_0_5mm": len(overlaps_05["shell_vs_shell"]),
            "grounding_failures": len(grounding_fail),
            "rogue_emission_materials": len(rogue_em),
            "all_required_anchors_present": anchors_ok,
            "all_textures_and_lightmap_present": all(tex_ok.values()),
            "official_prism_fbx_reused_count": len(official_fbx_used),
            "official_prism_textures_count": len(official_tex),
            "geometry_audit_passed": (
                tot_4mm == 0
                and tot_05 == 0
                and len(grounding_fail) == 0
                and len(rogue_em) == 0
                and anchors_ok
                and all(tex_ok.values())
            ),
        },
        "rogue_emission_details": rogue_em,
        "official_prism_fbx_reused": official_fbx_used,
        "official_textures_copied": official_tex,
        "textures_present": tex_ok,
        "empty_shell_lightmap_stats": json.loads(bpy.context.scene.get("gate2_lightmap_stats", "{}")),
        "bvh_overlaps_gt_0_5mm": overlaps_05,
        "bvh_overlaps_gt_4mm": overlaps_4mm,
        "grounding_failures": grounding_fail,
        "gameplay_anchors": [
            {"name": a.name, "xyz": [round(float(c), 4) for c in a.location], "yaw_deg": round(math.degrees(a.rotation_euler.z), 1)}
            for a in anc_objs
        ],
    }

    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print(
        f"[Store1F BVH Audit] >4mm={tot_4mm}, >0.5mm={tot_05} "
        f"(p-p={len(overlaps_05['prop_vs_prop'])}, p-s={len(overlaps_05['prop_vs_shell'])}, s-s={len(overlaps_05['shell_vs_shell'])}), "
        f"grounding_fail={len(grounding_fail)}, rogue_em={len(rogue_em)}, anchors={len(anc_objs)}/4, "
        f"GEOM_PASS={report['summary']['geometry_audit_passed']}"
    )
    if tot_05 > 0:
        for cat, items in overlaps_05.items():
            for it in items:
                print(f"  [OVERLAP {cat}] {it}")
    if grounding_fail:
        for gf in grounding_fail:
            print(f"  [GROUNDING FAIL] {gf}")
    if rogue_em:
        for re_it in rogue_em:
            print(f"  [ROGUE EMISSION] {re_it}")
    return report


def _configure_cycles(samples: int = 512, res_x: int = 1920, res_y: int = 1080) -> None:
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"

    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        dtypes = [d[0] for d in prefs.get_device_types(bpy.context)]
        for cand in ("OPTIX", "CUDA", "HIP"):
            if cand in dtypes:
                prefs.compute_device_type = cand
                prefs.get_devices()
                used = False
                for dev in prefs.devices:
                    if dev.type == cand:
                        dev.use = True
                        used = True
                    else:
                        dev.use = False
                if used:
                    sc.cycles.device = "GPU"
                    print(f"[Store1F Cycles] Using GPU backend: {cand}")
                    break
        else:
            sc.cycles.device = "CPU"
    except Exception:
        sc.cycles.device = "CPU"

    # §4 Hard AA & Denoising settings: Blackman-Harris (Width=1.15px), OIDN Albedo+Normal Accurate!
    sc.cycles.pixel_filter_type = "BLACKMAN_HARRIS"
    sc.cycles.filter_width = 1.15
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.010
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
        sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        sc.cycles.denoising_prefilter = "ACCURATE"
    except Exception:
        pass
    sc.cycles.max_bounces = 8
    sc.cycles.diffuse_bounces = 4
    sc.cycles.glossy_bounces = 4
    sc.cycles.transmission_bounces = 6
    sc.cycles.transparent_max_bounces = 8


def render_dual_state_suite() -> None:
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    sc = bpy.context.scene
    samples = int(os.environ.get("STORE1F_SAMPLES", "512"))
    res_x = int(os.environ.get("STORE1F_RES_X", "1920"))
    res_y = int(os.environ.get("STORE1F_RES_Y", "1080"))
    skip_aux = os.environ.get("SKIP_AUX") == "1"

    _configure_cycles(samples=samples, res_x=res_x, res_y=res_y)

    # 1. Day 00329 Render (AgX 0.0 EV, cool backlit window + crisp floor grout & reflection)
    apply_lighting_state("day_00329")
    sc.camera = bpy.data.objects["Cam_Store1F_00329"]
    sc.render.filepath = str(RENDER_DIR / "gate2_store1f_day_00329.png")
    bpy.ops.render.render(write_still=True)

    # 2. Night 00869 Render (AgX 0.0 EV, twin louver tubes >=242 sRGB + 18.5% West Door reflection!)
    apply_lighting_state("night_00869")
    sc.camera = bpy.data.objects["Cam_Store1F_00329"]
    sc.render.filepath = str(RENDER_DIR / "gate2_store1f_night_00869.png")
    bpy.ops.render.render(write_still=True)

    if not skip_aux:
        # 3. Pure Empty-Shell Proof (one-click hide ALL Props_Movable incl. DropShadows -> zero floor residue!)
        _configure_cycles(samples=64, res_x=1280, res_y=720)
        apply_lighting_state("day_00329")
        props_col = bpy.data.collections["Props_Movable"]
        for o in props_col.objects:
            o.hide_render = True
        sc.camera = bpy.data.objects["Cam_Store1F_EmptyShell"]
        sc.render.filepath = str(RENDER_DIR / "gate2_store1f_empty_shell_proof.png")
        bpy.ops.render.render(write_still=True)
        for o in props_col.objects:
            o.hide_render = False

        # 4. Top-Down Orthographic Floorplan Proof (hide ceiling & beams & lamps)
        ceil_hide = [
            bpy.data.objects[n] for n in (
                "Shell_Ceiling_Main", "Shell_Ceiling_Beams", "Shell_Stair_Soffit_North",
                "Shell_CeilLamp_North_East", "Shell_CeilLamp_South_East",
                "Shell_CeilLamp_North_West", "Shell_CeilLamp_South_West",
            ) if n in bpy.data.objects
        ]
        for co in ceil_hide:
            co.hide_render = True
        apply_lighting_state("night_00869")
        sc.camera = bpy.data.objects["Cam_Store1F_Floorplan"]
        sc.render.filepath = str(RENDER_DIR / "gate2_store1f_floorplan_ortho.png")
        bpy.ops.render.render(write_still=True)
        for co in ceil_hide:
            co.hide_render = False

    apply_lighting_state("day_00329")

    # 5. Invoke post-composition & ALL 8 Redline Photometric/Geometric Audit via system Python
    compose_py = Path(__file__).resolve().parent / "compose_forensics_store1f.py"
    subprocess.run(["python", str(compose_py)], check=True)
    print(f"[Store1F Render] Completed dual-state render ({samples} spp) & 8-redline audit -> {RENDER_DIR}")


if __name__ == "__main__":
    if SCENE_PATH.exists():
        bpy.ops.wm.open_mainfile(filepath=str(SCENE_PATH))
    else:
        from store_1f.build_store_1f import build_all
        build_all()

    rep = run_bvh_and_asset_audit()
    if not rep["summary"]["geometry_audit_passed"]:
        raise RuntimeError(f"Store 1F Geometry/BVH Audit FAILED! Inspect {REPORT_JSON}")
    if os.environ.get("AUDIT_ONLY") != "1":
        render_dual_state_suite()
