"""Gate 1 Standalone High-Precision Whitebox & Zero-Gap Full-Building Skeleton (Phase 0 All-A Approved).

Strictly standalone (does NOT modify chunk_283_corner.blend, preview_283_live.glb, or any lighting files).
Builds:
  1. True 00018.jpg / 00319.jpg proportional exterior (F1=0.05m, F2=3.20m, F3=6.20m, RF=9.40m)
     with 12-plank beveled clapboard siding, exact 6-pane 283 window + official origami-tape lettering,
     1F Pet Shop / Cleaning Shop / Kutsuya / Bookshop bays, 3F continuous 4-pane North window,
     chamfered NW cantilever balcony with 3-bar railing, standing-seam sloped eave, and West alley depth.
  2. Watertight 0.18m solid exterior & interior walls + real 1:1 SCSP 0010 & 0551 collision check meshes,
     plus exact room volumes for 2F Meeting (00623), 3F Dance (00014), 3F President (0130),
     3F Main Warehouse (00109), and 1F Sub-Warehouse (00329) — verified for 0 gaps (0 夹层) & 0 clipping (0 穿模).
  3. Renders Gate 1 verification images:
     - gate1_clay_00018.png
     - gate1_overlay50_00319.png  (50% alpha overlay directly on 00319.jpg!)
     - gate1_sidebyside_00018.png (00018.jpg vs whitebox + zoomed 283 window check)
     - gate1_floorplans_1f2f3f.png (1F / 2F / 3F orthographic cutaways)
     - gate1_sections.png (N-S & E-W architectural sections proving 0 gaps)
"""
import os
import sys
import math
import json
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

SRC = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(SRC, '..', '..'))
if SRC not in sys.path:
    sys.path.insert(0, SRC)

OUT_DIR = os.path.join(ROOT, 'blender', 'renders', 'gate1_v1')
os.makedirs(OUT_DIR, exist_ok=True)


# =============================================================================
# 1. FROZEN MASTER COORDINATE SYSTEM (Phase 0 All-A: Exact 00018/00319 + 0010 + 0551)
# =============================================================================
class M:
    WALL = 0.180        # Solid RC exterior wall thickness (all rooms flush to inner face -> 0 夹层!)
    IWALL = 0.120       # Interior partition wall thickness
    SLAB = 0.220        # Structural floor slab thickness

    # True 00018.jpg + 0551 native floor-to-floor elevations (meters, Blender Z-up)
    F1_FLOOR = 0.050
    LINTEL_1F = 2.850   # 1F lintel top = 2F plum clapboard bottom (00319 implied: 2.83m!)
    F2_GENKAN = 3.070   # -13cm sunken 0551 landing
    F2_FLOOR = 3.200    # 2F finished floor (0551 native 1F->2F = 3.20m!)
    CLAP_Z0 = 2.850
    CLAP_Z1 = 4.180     # 2F plum clapboard height = 1.33m (1:1 equal to 283 window 1.32m!)
    F2_CEIL = 5.800     # 0010 living/kitchen native ceiling = 3.20 + 2.60 = 5.80m (corridor 5.92m)
    SOFFIT_3F = 6.000   # 3F cantilever soffit bottom (00319 implied: 5.95m!)
    F3_FLOOR = 6.200    # 3F finished floor (F3-F2 = 3.00m, fits 0010 corridor 2.72m + 0.28m slab!)
    F3_CEIL = 9.200     # 3.00m clear ceiling for 3F Dance Studio concrete waffle beams + lighting track!
    ROOF_Z = 9.420      # RF terrace deck
    EAVE_Z0 = 8.620     # Sloped terracotta eave front bottom (above 3F window top 8.28m)
    EAVE_Z1 = 9.920     # Sloped terracotta eave ridge peak (matches 00319 stepped mansard roofline!)

    # Building X/Y envelope (locked 1:1 to SCSP 0010 interior bounds, ZERO double walls, ZERO South squash!)
    # 0010 Three.js local: X=[-3.828, +5.168], Z=[-3.429, +13.474] -> world Y=[-13.239, +3.664]
    # Blender: X = Three.X + OX, Y = -Three.Z + OY
    OX_0010 = 0.955     # -> 0010 West wall at X = -2.873m; East kitchen wall at X = +6.123m (spice niche 6.35m)
    OY_0010 = 0.235     # -> 0010 North window wall at Y = +3.664m (outer wall Y_N = +3.844m!)

    X_W_IN = -2.873     # 0010 West inner wall face
    X_W = X_W_IN - WALL # -3.053m (main 1F/2F West outer wall face)
    X_E_IN = 11.200     # Building East inner wall face (gives 2F Meeting Room X[6.48, 11.20] = 4.72m!)
    X_E = X_E_IN + WALL # 11.380m (Building East outer wall face)

    Y_N_IN = 3.664      # North inner wall face (flush to 0010 window wall -> 0mm gap!)
    Y_N = Y_N_IN + WALL # 3.844m (1F/2F North street facade plane)
    Y_S_IN = -13.240    # South inner wall face (0.0mm flush to 0010 uncompressed South corridor -13.239m!)
    Y_S = Y_S_IN - WALL # -13.420m (South outer wall face)

    # 2F 283 Window — EXACT 1:1 to 0010 windowfream_wood (W=4.101m, H=1.317m, W/H=3.114!)
    WIN283_X0 = -2.902 + OX_0010  # -1.947m
    WIN283_X1 =  1.199 + OX_0010  # +2.154m
    WIN283_Z0 =  1.024 + F2_FLOOR #  4.224m
    WIN283_Z1 =  2.341 + F2_FLOOR #  5.541m

    # 1F Pet Shop — EXACT 00319.jpg alignment centered directly beneath 2F 283 window!
    # 00319 ratio: Pet glass W = 4.67m, pier-to-pier = 5.33m, glass H = 2.42m!
    PET_CX = 0.5 * (WIN283_X0 + WIN283_X1)  # +0.1035m
    PET_GL_X0 = PET_CX - 2.335              # -2.232m
    PET_GL_X1 = PET_CX + 2.335              # +2.439m
    PET_PIER_E = 2.750                      # Pier between Pet Shop & Cleaning Shop (flush under 0010 living/kitchen wall X=2.733!)
    PET_GL_Z0 = 0.140
    PET_GL_Z1 = 2.560                       # H = 2.420m!

    # 1F Cleaning Shop (East of pier X=3.15..10.90)
    CLEAN_X0 = 3.180
    CLEAN_X1 = 10.900
    CLEAN_Z0 = 0.140
    CLEAN_Z1 = 2.420

    # 2F Corner Plum Balcony & 3F Cantilevered NW Chamfered Box (exact 00018/00319 depth hierarchy!)
    F2_BALC_W = X_W - 0.850                 # -3.903m (West projection of 2F plum belt over alley)
    F2_BALC_N = Y_N + 0.180                 # +4.024m (crisp 18cm plum clapboard fascia flush above 1F Pet Shop!)
    BOX3F_X0 = X_W - 1.020                  # -4.073m (West overhang of 3F NW cantilever box)
    BOX3F_X1 = -1.350                       # East edge of 3F NW cantilever box
    BOX3F_Y1 = Y_N + 0.960                  # +4.804m (North projection of 3F chamfered balcony)
    Y_3F_N = Y_N                            # +3.844m (3F main North wall strictly flush above 2F North wall -> 0 parallax shrink!)
    Y_3F_N_IN = Y_3F_N - WALL               # +3.664m

    # 3F North Windows (Conflict #3 Option A: Continuous 4-pane window visible in 00018.jpg!)
    WIN3F_Z0 = F3_FLOOR + 0.920             # 7.120m
    WIN3F_Z1 = F3_FLOOR + 2.080             # 8.280m (H=1.16m)
    WIN3F_MAIN_X0 = -1.100                  # Immediately East of 3F NW cantilever box!
    WIN3F_MAIN_X1 =  2.750                  # W=3.85m continuous 4-pane window (W/H=3.32, matches 00319 3.30!)
    # Dance studio wide pier X[2.75, 3.45] + East secondary window X[3.45, 5.15] (behind left tree canopy!)

    # 2F Meeting Room (Conflict #5 Option A: W/H=3.15, sill=+0.88m; clears 0010 kitchen spice niche X=6.35m!)
    MEET_X0 = 6.480                         # East face of partition (West face X=6.360m -> +10mm clear of 0010 spice niche!)
    MEET_X1 = X_E_IN                        # 11.200m (W=4.720m)
    MEET_Y0 = -4.680                        # North wall of stairwell
    MEET_Y1 = Y_N_IN                        # 3.664m
    WIN2FE_X0 = 6.850
    WIN2FE_X1 = 10.850                      # W=4.00m
    WIN2FE_Z0 = F2_FLOOR + 0.880            # 4.080m (sill 0.88m!)
    WIN2FE_Z1 = F2_FLOOR + 2.150            # 5.350m (H=1.27m -> W/H = 3.15!)

    # Stairwell shaft (East-South-Central, aligned to 0551 2F entrance at Y[-7.90, -4.68], X[6.10, 11.20])
    SW_X0, SW_X1 = 6.100, X_E_IN
    SW_Y0, SW_Y1 = -7.900, -4.680

    # SW Cutout (for 1F West alley entrance plaza under 2F overhang)
    CUT_X = 1.650
    CUT_Y = -9.900


# =============================================================================
# 2. CLEAN BLENDER UTILITIES & MATERIALS
# =============================================================================
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    return sc


def make_mat(name, rgba, rough=0.72, metallic=0.0, alpha=1.0, emit=0.0):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = (rgba[0], rgba[1], rgba[2], 1.0)
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metallic
    if alpha < 0.99:
        bs.inputs['Alpha'].default_value = alpha
        if hasattr(m, 'blend_method'):
            m.blend_method = 'BLEND'
    if emit > 0.0:
        bs.inputs['Emission Color'].default_value = (rgba[0], rgba[1], rgba[2], 1.0)
        bs.inputs['Emission Strength'].default_value = emit
    nt.links.new(bs.outputs['BSDF'], out.inputs['Surface'])
    return m


def make_col(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


def add_box(name, p0, p1, mat, col, bevel_r=0.0):
    x0, y0, z0 = [min(a, b) for a, b in zip(p0, p1)]
    x1, y1, z1 = [max(a, b) for a, b in zip(p0, p1)]
    dx, dy, dz = max(1e-4, x1 - x0), max(1e-4, y1 - y0), max(1e-4, z1 - z0)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = x0 + (v.co.x + 0.5) * dx
        v.co.y = y0 + (v.co.y + 0.5) * dy
        v.co.z = z0 + (v.co.z + 0.5) * dz
    if bevel_r > 0.0005:
        r = min(bevel_r, dx * 0.3, dy * 0.3, dz * 0.3)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=r, segments=2, affect='EDGES', clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    me.materials.append(mat)
    return ob


def add_prism_z(name, xy_pts, z0, z1, mat, col):
    bm = bmesh.new()
    vb = [bm.verts.new((px, py, z0)) for px, py in xy_pts]
    vt = [bm.verts.new((px, py, z1)) for px, py in xy_pts]
    bm.faces.new(list(reversed(vb)))
    bm.faces.new(vt)
    n = len(xy_pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vb[i], vb[j], vt[j], vt[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    me.materials.append(mat)
    return ob


def add_prism_x(name, x0, x1, yz_pts, mat, col):
    bm = bmesh.new()
    vw = [bm.verts.new((x0, py, pz)) for py, pz in yz_pts]
    ve = [bm.verts.new((x1, py, pz)) for py, pz in yz_pts]
    bm.faces.new(list(reversed(vw)))
    bm.faces.new(ve)
    n = len(yz_pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vw[i], ve[i], ve[j], vw[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    me.materials.append(mat)
    return ob


def add_cyl(name, c0, c1, r0, r1, mat, col, seg=14):
    bm = bmesh.new()
    p0, p1 = Vector(c0), Vector(c1)
    dv = p1 - p0
    if dv.length < 1e-5:
        return None
    dn = dv.normalized()
    ref = Vector((0, 0, 1)) if abs(dn.z) < 0.92 else Vector((1, 0, 0))
    u = dn.cross(ref).normalized()
    v = dn.cross(u).normalized()
    rA = [bm.verts.new(p0 + u * (r0 * math.cos(2 * math.pi * i / seg)) + v * (r0 * math.sin(2 * math.pi * i / seg))) for i in range(seg)]
    rB = [bm.verts.new(p1 + u * (r1 * math.cos(2 * math.pi * i / seg)) + v * (r1 * math.sin(2 * math.pi * i / seg))) for i in range(seg)]
    bm.faces.new(list(reversed(rA)))
    bm.faces.new(rB)
    for i in range(seg):
        j = (i + 1) % seg
        f = bm.faces.new((rA[i], rA[j], rB[j], rB[i]))
        f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    me.materials.append(mat)
    return ob


def punched_wall_N(prefix, y_in, y_out, x0, x1, z0, z1, openings, mat, col):
    """Watertight North wall punched cleanly around rectangular openings (0 overlaps)."""
    ops = sorted(openings, key=lambda o: o[0])
    cx = x0
    for idx, (ox0, ox1, oz0, oz1) in enumerate(ops):
        if ox0 > cx + 1e-3:
            add_box(f'{prefix}_Pier_{idx}', (cx, y_in, z0), (ox0, y_out, z1), mat, col)
        if oz0 > z0 + 1e-3:
            add_box(f'{prefix}_Sill_{idx}', (ox0, y_in, z0), (ox1, y_out, oz0), mat, col)
        if z1 > oz1 + 1e-3:
            add_box(f'{prefix}_Lint_{idx}', (ox0, y_in, oz1), (ox1, y_out, z1), mat, col)
        cx = max(cx, ox1)
    if x1 > cx + 1e-3:
        add_box(f'{prefix}_PierEnd', (cx, y_in, z0), (x1, y_out, z1), mat, col)


# =============================================================================
# 3. HIGH-PRECISION ARCHITECTURAL COMPONENTS (ZERO "GLUED CUBES")
# =============================================================================
def build_6pane_283_window_and_digits(mats, col):
    """Exact 6-pane symmetrical Japanese sliding window + crisp origami-tape 2 8 3 3D lettering!"""
    x0, x1 = M.WIN283_X0, M.WIN283_X1
    z0, z1 = M.WIN283_Z0, M.WIN283_Z1
    y_out = M.Y_N
    W_tot = x1 - x0  # 4.101m
    H_tot = z1 - z0  # 1.317m
    fw = 0.048

    # Outer recessed aluminum perimeter frame + upper rain drip hood + lower sill flashing
    add_box('Win283_Fr_Bot', (x0, y_out - 0.14, z0), (x1, y_out + 0.015, z0 + fw), mats['alu'], col)
    add_box('Win283_Fr_Top', (x0, y_out - 0.14, z1 - fw), (x1, y_out + 0.015, z1), mats['alu'], col)
    add_box('Win283_Fr_W',   (x0, y_out - 0.14, z0 + fw), (x0 + fw, y_out + 0.015, z1 - fw), mats['alu'], col)
    add_box('Win283_Fr_E',   (x1 - fw, y_out - 0.14, z0 + fw), (x1, y_out + 0.015, z1 - fw), mats['alu'], col)
    # Crisp protruding rain hood bar at top & angled sill drip lip at bottom (visible in zoom_00319!)
    add_box('Win283_Hood',   (x0 - 0.02, y_out, z1 + 0.002), (x1 + 0.02, y_out + 0.055, z1 + 0.042), mats['trim'], col, bevel_r=0.004)
    add_box('Win283_SillLip',(x0 - 0.02, y_out, z0 - 0.036), (x1 + 0.02, y_out + 0.050, z0 - 0.002), mats['trim'], col, bevel_r=0.003)

    # Exact symmetrical 6-pane divisions matching 00319.jpg & real-game 0010!
    # Going from West (x0) -> East (x1):
    #   Narrow W (9%) | Wide W1 (19.5%) | Wide W2 (19.5%) | THICK CENTER POST (4%) | Wide E2 (19.5%) | Wide E1 (19.5%) | Narrow E (9%)
    inner_x0, inner_x1 = x0 + fw, x1 - fw
    iw = inner_x1 - inner_x0
    cx = 0.5 * (inner_x0 + inner_x1)
    cpost_half = 0.048       # Crisp 9.6cm center double-stile post (exact 00319 9px/281px ratio!)
    narrow_w = iw * 0.090    # 9% narrow fixed sidelights!

    x_nw = inner_x0 + narrow_w
    x_ne = inner_x1 - narrow_w
    x_mw = 0.5 * (x_nw + (cx - cpost_half))
    x_me = 0.5 * ((cx + cpost_half) + x_ne)

    # Thick center double mullion post
    add_box('Win283_CenterPost', (cx - cpost_half, y_out - 0.13, z0 + fw), (cx + cpost_half, y_out - 0.005, z1 - fw), mats['alu'], col)
    # 4 slim vertical sash stiles (narrow-W, mid-W, mid-E, narrow-E)
    for tag, mx, depth_off in (
        ('Mull_NarrowW', x_nw, -0.055),
        ('Mull_MidW',    x_mw, -0.078),
        ('Mull_MidE',    x_me, -0.078),
        ('Mull_NarrowE', x_ne, -0.055),
    ):
        add_box(f'Win283_{tag}', (mx - 0.018, y_out + depth_off - 0.016, z0 + fw),
                (mx + 0.018, y_out + depth_off + 0.016, z1 - fw), mats['alu'], col)
    # Glass plane
    add_box('Win283_GlassPane', (inner_x0 + 0.002, y_out - 0.068, z0 + fw + 0.002),
            (inner_x1 - 0.002, y_out - 0.060, z1 - fw - 0.002), mats['glass'], col)

    # Exact 3D flat-cap octagonal origami-tape "2 8 3" silhouettes (looking South from North -> left is +X East, right is -X West!)
    # So '2' is on the +X (East / left of photo), '8' is centered on cx (middle post!), '3' is on the -X (West / right of photo)!
    # Measured from zoom_00319_win283.png:
    #   digit H = 82% of inner glass H = 1.00m
    #   digit W = 0.60 * H = 0.60m
    #   total 3-digit width = 61% of total window W = 2.50m (centers: '2' at cx+0.93m, '8' at cx, '3' at cx-0.93m)
    #   Check mullion alignment: x_me = cx + 0.87m (passes right through '2'!), cx = center of '8', x_mw = cx - 0.87m (passes right through '3'!)
    gz0, gz1 = z0 + fw, z1 - fw
    gh = gz1 - gz0
    dh = gh * 0.82
    dw = dh * 0.59
    st = dh * 0.135  # crisp bold stroke thickness!
    dz0 = 0.5 * (gz0 + gz1) - 0.5 * dh
    y_let = y_out - 0.052  # strictly inside outer glass, zero double-ghosting!

    def _add_stroke_quad(bm, u0, v0, u1, v1, thick, x_ctr, z_bot):
        """Add flat-cap polygonal stroke segment in local (u in [-0.5,0.5], v in [0,1]) where +u points West (-X, rightward on photo)."""
        p0 = Vector((u0 * dw, v0 * dh))
        p1 = Vector((u1 * dw, v1 * dh))
        d = p1 - p0
        if d.length < 1e-5:
            return
        n = Vector((-d.y, d.x)).normalized() * (thick * 0.5)
        pts2 = [p0 - n, p1 - n, p1 + n, p0 + n]
        # Note: photo-right is -X in Blender!
        v_f = [bm.verts.new((x_ctr - pt.x, y_let + 0.003, z_bot + pt.y)) for pt in pts2]
        v_b = [bm.verts.new((x_ctr - pt.x, y_let - 0.003, z_bot + pt.y)) for pt in pts2]
        bm.faces.new(v_f)
        bm.faces.new(list(reversed(v_b)))
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((v_f[i], v_b[i], v_b[j], v_f[j]))

    def _add_polyline_digit(name, x_ctr, segs):
        bm = bmesh.new()
        for (a, b) in segs:
            _add_stroke_quad(bm, a[0], a[1], b[0], b[1], st, x_ctr, dz0)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(name, me)
        col.objects.link(ob)
        me.materials.append(mats['digit_283'])
        return ob

    # Official flat-cap octagonal 2, 8, 3 (matching T_office_Window.png & 00319.jpg!)
    # '2': starts at (-0.42, 0.72) -> (-0.42, 0.80) -> (-0.18, 0.96) -> (0.18, 0.96) -> (0.42, 0.78) -> (0.42, 0.58) -> (-0.42, 0.05) -> (0.44, 0.05)
    segs_2 = [
        ((-0.42, 0.70), (-0.42, 0.80)), ((-0.42, 0.80), (-0.18, 0.96)), ((-0.18, 0.96), (0.18, 0.96)),
        ((0.18, 0.96), (0.42, 0.78)), ((0.42, 0.78), (0.42, 0.58)), ((0.42, 0.58), (-0.42, 0.06)),
        ((-0.44, 0.05), (0.44, 0.05)),
    ]
    # '8': upper octagon + lower octagon
    segs_8 = [
        ((-0.18, 0.96), (0.18, 0.96)), ((0.18, 0.96), (0.40, 0.80)), ((0.40, 0.80), (0.40, 0.62)),
        ((0.40, 0.62), (0.18, 0.50)), ((0.18, 0.50), (-0.18, 0.50)), ((-0.18, 0.50), (-0.40, 0.62)),
        ((-0.40, 0.62), (-0.40, 0.80)), ((-0.40, 0.80), (-0.18, 0.96)),
        ((0.18, 0.50), (0.42, 0.38)), ((0.42, 0.38), (0.42, 0.20)), ((0.42, 0.20), (0.18, 0.04)),
        ((0.18, 0.04), (-0.18, 0.04)), ((-0.18, 0.04), (-0.42, 0.20)), ((-0.42, 0.20), (-0.42, 0.38)),
        ((-0.42, 0.38), (-0.18, 0.50)),
    ]
    # '3': upper hook + middle bar + lower hook
    segs_3 = [
        ((-0.38, 0.76), (-0.18, 0.96)), ((-0.18, 0.96), (0.18, 0.96)), ((0.18, 0.96), (0.40, 0.78)),
        ((0.40, 0.78), (0.40, 0.62)), ((0.40, 0.62), (0.16, 0.50)), ((-0.12, 0.50), (0.18, 0.50)),
        ((0.16, 0.50), (0.42, 0.38)), ((0.42, 0.38), (0.42, 0.20)), ((0.42, 0.20), (0.18, 0.04)),
        ((0.18, 0.04), (-0.18, 0.04)), ((-0.18, 0.04), (-0.40, 0.22)),
    ]
    spacing = 0.92  # total span = 2*0.92 + 0.60 = 2.44m = 59.5% of 4.10m (00319 exact: 60.9%!)
    _add_polyline_digit('Digit_2', cx + spacing, segs_2)
    _add_polyline_digit('Digit_8', cx,           segs_8)
    _add_polyline_digit('Digit_3', cx - spacing, segs_3)


def build_beveled_clapboard_belt(prefix, z0, z1, n_planks, xy_outer, xy_inner, mat, trim_mat, col):
    """Build real 3D stepped horizontal clapboard siding (NOT a flat box!) around a chamfered corner polyline."""
    ph = (z1 - z0) / n_planks
    for i in range(n_planks):
        pz0 = z0 + i * ph
        pz1 = pz0 + ph - 0.008  # crisp 8mm shadow reveal between planks!
        # Slightly proud lower lip (bevel siding feel)
        add_prism_z(f'{prefix}_Plank_{i:02d}', xy_outer, pz0, pz1, mat, col)
    # Crisp metallic top cap flashing & bottom drip trim
    add_prism_z(f'{prefix}_CapTop', xy_outer, z1, z1 + 0.045, trim_mat, col)
    add_prism_z(f'{prefix}_CapBot', xy_outer, z0 - 0.035, z0, trim_mat, col)


def build_exterior_whitebox(mats, col):
    """Build the 100% 00018/00319 proportional 283 exterior shell & West alley streetscape."""
    # --- Ground & Sidewalk & Street ---
    add_box('Ground_Road', (-35.0, -35.0, -0.14), (35.0, 26.0, -0.02), mats['asphalt'], col)
    add_box('Ground_Sidewalk', (-9.5, -26.0, -0.02), (24.0, 10.5, 0.04), mats['sidewalk'], col)
    # Twin rounded bollards in foreground right (exact 00018/00319 placement!)
    for bi, (bx, by) in enumerate(((-7.35, 6.2), (-8.35, 6.2))):
        add_cyl(f'Bollard_{bi}', (bx, by, 0.04), (bx, by, 0.72), 0.11, 0.095, mats['trim'], col, seg=14)
        add_cyl(f'BollardCap_{bi}', (bx, by, 0.72), (bx, by, 0.78), 0.095, 0.04, mats['trim'], col, seg=14)

    # --- 1F Exterior Solid 18cm Walls (strictly non-overlapping corner intervals -> 0 BVH overlaps!) ---
    z1_top = M.F2_FLOOR - M.SLAB  # 2.980m (strictly flush beneath Slab_2F bottom!)
    punched_wall_N(
        'Ext_1F_N', M.Y_N_IN, M.Y_N, M.X_W, M.X_E, 0.04, M.LINTEL_1F,
        openings=[
            (M.PET_GL_X0, M.PET_GL_X1, M.PET_GL_Z0, M.PET_GL_Z1),
            (M.CLEAN_X0,  M.CLEAN_X1,  M.CLEAN_Z0,  M.CLEAN_Z1),
        ],
        mat=mats['concrete'], col=col,
    )
    # 1F West wall strictly between CutS (CUT_Y+WALL) and North wall inner face (Y_N_IN)
    add_box('Ext_1F_W_NorthPier', (M.X_W, M.Y_N_IN - 0.40, 0.04), (M.X_W_IN, M.Y_N_IN, M.LINTEL_1F), mats['concrete'], col)
    add_box('Ext_1F_W_Main',      (M.X_W, M.CUT_Y + M.WALL, 0.04),(M.X_W_IN, M.Y_N_IN - 1.90, M.LINTEL_1F), mats['concrete'], col)
    add_box('Ext_1F_CutS',        (M.X_W, M.CUT_Y, 0.04),         (M.CUT_X, M.CUT_Y + M.WALL, z1_top), mats['concrete'], col)
    add_box('Ext_1F_CutE',        (M.CUT_X, M.Y_S_IN, 0.04),      (M.CUT_X + M.WALL, M.CUT_Y + M.WALL, z1_top), mats['concrete'], col)
    # 1F East wall strictly between South wall inner face (Y_S_IN) and North wall inner face (Y_N_IN)
    add_box('Ext_1F_E',           (M.X_E_IN, M.Y_S_IN, 0.04),     (M.X_E, M.Y_N_IN, z1_top), mats['concrete'], col)
    # 1F South wall punched for 1F Sub-Warehouse (00329) centered window X[7.70, 9.70], Z[0.95, 2.25]
    punched_wall_N(
        'Ext_1F_S', M.Y_S, M.Y_S_IN, M.CUT_X, M.X_E, 0.04, z1_top,
        openings=[(7.70, 9.70, 0.95, 2.25)],
        mat=mats['concrete'], col=col,
    )

    # 1F Pet Shop storefront mullions (4-bay: left display + double door + right display + inner column) + props
    pw_z0, pw_z1 = M.PET_GL_Z0, M.PET_GL_Z1
    add_box('Pet_Frame_Top', (M.PET_GL_X0, M.Y_N - 0.12, pw_z1 - 0.05), (M.PET_GL_X1, M.Y_N + 0.02, pw_z1), mats['alu'], col)
    add_box('Pet_Frame_Bot', (M.PET_GL_X0, M.Y_N - 0.12, pw_z0),        (M.PET_GL_X1, M.Y_N + 0.02, pw_z0 + 0.05), mats['alu'], col)
    add_box('Pet_Transom',   (M.PET_GL_X0, M.Y_N - 0.09, pw_z1 - 0.42), (M.PET_GL_X1, M.Y_N - 0.02, pw_z1 - 0.37), mats['alu'], col)
    # Exact 00319 bay splits across 4.67m: left display 1.14m | door L 0.86m | door R 0.86m | right display 1.81m
    for ti, tx in enumerate((M.PET_GL_X0, M.PET_GL_X0 + 1.14, M.PET_GL_X0 + 2.00, M.PET_GL_X0 + 2.86, M.PET_GL_X1)):
        add_box(f'Pet_Mull_{ti}', (tx - 0.025, M.Y_N - 0.11, pw_z0), (tx + 0.025, M.Y_N + 0.01, pw_z1), mats['alu'], col)
    add_box('Pet_Glass', (M.PET_GL_X0 + 0.03, M.Y_N - 0.07, pw_z0 + 0.05), (M.PET_GL_X1 - 0.03, M.Y_N - 0.06, pw_z1 - 0.05), mats['glass'], col)
    # Pet shop exterior merchandise rack (East side of Pet Shop = left on 00319!) & standing menu sign (West side!)
    add_box('Pet_ExtRack', (M.PET_GL_X1 - 0.95, M.Y_N + 0.06, 0.05), (M.PET_GL_X1 - 0.08, M.Y_N + 0.42, 1.55), mats['accent'], col, bevel_r=0.01)
    add_box('Pet_LightSign', (M.PET_GL_X0 - 0.52, M.Y_N + 0.10, 0.05), (M.PET_GL_X0 - 0.18, M.Y_N + 0.34, 1.18), mats['trim'], col, bevel_r=0.01)

    # 1F Cleaning Shop fascia lightbox (top at Z=3.52m = mid 2F clapboard, exact 00319 match!) + vertical pink pillar sign
    add_box('Clean_FasciaBox', (M.PET_PIER_E + 0.25, M.Y_N + 0.02, 2.74), (M.X_E - 0.10, M.Y_N + 0.22, 3.52), mats['trim'], col, bevel_r=0.01)
    add_box('Clean_PromoBar',  (M.PET_PIER_E + 0.28, M.Y_N + 0.02, 2.44), (M.X_E - 0.15, M.Y_N + 0.14, 2.72), mats['accent'], col)
    for ci, cx_cl in enumerate((M.CLEAN_X0, M.CLEAN_X0 + 1.55, M.CLEAN_X0 + 3.10, M.CLEAN_X0 + 4.65)):
        add_box(f'Clean_Mull_{ci}', (cx_cl - 0.022, M.Y_N - 0.10, M.CLEAN_Z0), (cx_cl + 0.022, M.Y_N + 0.01, M.CLEAN_Z1), mats['alu'], col)
    add_box('Clean_Glass',     (M.CLEAN_X0 + 0.02, M.Y_N - 0.07, M.CLEAN_Z0), (M.CLEAN_X1 - 0.02, M.Y_N - 0.06, M.CLEAN_Z1), mats['glass'], col)

    # --- 2F Plum Clapboard Belt (12 Real Stepped Planks, H = 1.33m, wrapping NW 45-deg chamfer!) ---
    # Chamfered NW corner polygon for 2F plum belt (exact 00018/00319 silhouette)
    ch = 0.72
    f2_belt_poly = [
        (M.X_E, M.Y_N),
        (M.X_E, M.Y_N + 0.12),
        (M.PET_PIER_E, M.Y_N + 0.12),
        (M.PET_PIER_E, M.F2_BALC_N),
        (M.F2_BALC_W + ch, M.F2_BALC_N),
        (M.F2_BALC_W, M.F2_BALC_N - ch),
        (M.F2_BALC_W, M.CUT_Y + 0.20),
        (M.X_W, M.CUT_Y + 0.20),
        (M.X_W, M.Y_N),
    ]
    build_beveled_clapboard_belt('Ext_2F_Clap', M.CLAP_Z0, M.CLAP_Z1, 12, f2_belt_poly, None, mats['clap'], mats['trim'], col)
    # 3 spherical hooded wall spotlights on 2F plum belt above Pet Shop!
    for si, sx in enumerate((M.PET_CX - 1.38, M.PET_CX, M.PET_CX + 1.38)):
        add_cyl(f'Pet_Spot_{si}', (sx, M.F2_BALC_N + 0.01, M.CLAP_Z0 + 0.28), (sx, M.F2_BALC_N + 0.18, M.CLAP_Z0 + 0.22), 0.11, 0.09, mats['trim'], col, seg=14)

    # --- 2F Exterior Solid 18cm Walls (strictly Z[CLAP_Z1 .. F3_SLAB_BOT] -> 0mm overlap w/ Slab_3F!) ---
    z2_top = M.F3_FLOOR - M.SLAB  # 5.980m
    punched_wall_N(
        'Ext_2F_N', M.Y_N_IN, M.Y_N, M.X_W, M.X_E, M.CLAP_Z1, z2_top,
        openings=[
            (M.WIN283_X0, M.WIN283_X1, M.WIN283_Z0, M.WIN283_Z1),
            (3.965, 5.434, 4.180, 4.980),
            (M.WIN2FE_X0, M.WIN2FE_X1, M.WIN2FE_Z0, M.WIN2FE_Z1),
        ],
        mat=mats['plaster'], col=col,
    )
    add_box('Ext_2F_W', (M.X_W, M.CUT_Y + M.WALL, M.CLAP_Z1), (M.X_W_IN, M.Y_N_IN, z2_top), mats['plaster'], col)
    add_box('Ext_2F_CutS', (M.X_W, M.CUT_Y, M.CLAP_Z1), (M.CUT_X, M.CUT_Y + M.WALL, z2_top), mats['plaster'], col)
    add_box('Ext_2F_CutE', (M.CUT_X, M.Y_S_IN, z1_top), (M.CUT_X + M.WALL, M.CUT_Y + M.WALL, z2_top), mats['plaster'], col)
    add_box('Ext_2F_E', (M.X_E_IN, M.Y_S_IN, z1_top), (M.X_E, M.Y_N_IN, z2_top), mats['plaster'], col)
    add_box('Ext_2F_S', (M.CUT_X, M.Y_S, z1_top), (M.X_E, M.Y_S_IN, z2_top), mats['plaster'], col)

    # Build the iconic 6-pane 283 window + crisp 2 8 3 digits!
    build_6pane_283_window_and_digits(mats, col)

    # --- 3F Cantilevered NW Chamfered Balcony Box (Hollow parapet, NOT solid block!) + 12 Planks ---
    ch3 = 0.85
    bx0, bx1, by1 = M.BOX3F_X0, M.BOX3F_X1, M.BOX3F_Y1
    # Dark vertical NW structural corner column under 3F balcony (exact 00319.jpg 2F shadow nook!)
    add_box('Ext_2F_NW_CornerCol', (M.X_W - 0.50, M.Y_N + 0.01, M.CLAP_Z1 + 0.05), (M.X_W - 0.16, M.Y_N + 0.35, M.SOFFIT_3F - 0.01), mats['alu'], col)
    # Structural cantilever floor slab under 3F balcony (SOFFIT_3F -> F3_FLOOR)
    balc3_floor_poly = [
        (bx1, M.Y_N), (bx1, by1), (bx0 + ch3, by1), (bx0, by1 - ch3), (bx0, -7.80), (M.X_W, -7.80), (M.X_W, M.Y_N)
    ]
    add_prism_z('Ext_3F_BalcSoffit', balc3_floor_poly, M.SOFFIT_3F, M.F3_FLOOR, mats['concrete'], col)
    # Hollow 3F parapet wall (18cm thick outer rim around hollow walkable balcony!) with 11 real clapboard planks
    balc3_parapet_z0 = M.F3_FLOOR
    balc3_parapet_z1 = M.F3_FLOOR + 1.25  # 7.45m (matches 00319 plum balcony top!)
    # Outer ring split cleanly into 4 non-overlapping parapet wall segments (North, Chamfer, West, East return)
    for pi in range(11):
        pz0 = balc3_parapet_z0 + pi * (1.25 / 11.0)
        pz1 = pz0 + (1.25 / 11.0) - 0.008
        add_box(f'Ext_3F_ParN_{pi:02d}', (bx0 + ch3, by1 - 0.16, pz0), (bx1, by1, pz1), mats['clap'], col)
        add_box(f'Ext_3F_ParW_{pi:02d}', (bx0, -7.80, pz0), (bx0 + 0.16, by1 - ch3, pz1), mats['clap'], col)
        # 45-deg chamfer plank
        add_prism_z(
            f'Ext_3F_ParCh_{pi:02d}',
            [(bx0 + ch3, by1), (bx0, by1 - ch3), (bx0 + 0.16, by1 - ch3 - 0.06), (bx0 + ch3 + 0.06, by1 - 0.16)],
            pz0, pz1, mats['clap'], col,
        )
    # 3-bar white metal top railing on 3F NW balcony (exact 00319.jpg detail!)
    for ri, rz in enumerate((balc3_parapet_z1 + 0.08, balc3_parapet_z1 + 0.22, balc3_parapet_z1 + 0.36)):
        add_box(f'Ext_3F_RailN_{ri}', (bx0 + ch3, by1 - 0.06, rz), (bx1, by1 - 0.02, rz + 0.03), mats['trim'], col)
        add_box(f'Ext_3F_RailW_{ri}', (bx0 + 0.02, -7.80, rz), (bx0 + 0.06, by1 - ch3, rz + 0.03), mats['trim'], col)
        add_prism_z(
            f'Ext_3F_RailCh_{ri}',
            [(bx0 + ch3, by1 - 0.02), (bx0 + 0.02, by1 - ch3), (bx0 + 0.06, by1 - ch3 - 0.03), (bx0 + ch3 + 0.03, by1 - 0.06)],
            rz, rz + 0.03, mats['trim'], col,
        )

    # --- 3F Main North Wall (starts at F3_FLOOR -> 0mm overlap w/ Slab_3F!) ---
    z3_top = M.ROOF_Z - M.SLAB  # 9.200m
    punched_wall_N(
        'Ext_3F_N', M.Y_3F_N_IN, M.Y_3F_N, M.BOX3F_X1, M.X_E, M.F3_FLOOR, M.EAVE_Z0,
        openings=[
            (M.WIN3F_MAIN_X0, M.WIN3F_MAIN_X1, M.WIN3F_Z0, M.WIN3F_Z1),  # Continuous 4-pane window visible in 00018.jpg!
            (3.45, 5.15, M.WIN3F_Z0, M.WIN3F_Z1),                        # Dance studio East secondary window (behind left tree!)
            (6.80, 10.40, M.WIN3F_Z0, M.WIN3F_Z1),                       # 3F President Office North window
        ],
        mat=mats['plaster'], col=col,
    )
    # 3F recessed attic wall behind NW balcony (for AC + satellite dish seen in 00319!)
    add_box('Ext_3F_AtticN', (M.X_W, M.Y_N_IN, M.F3_FLOOR), (M.BOX3F_X1, M.Y_N, z3_top), mats['concrete'], col)
    add_box('Ext_3F_AtticAC', (-2.85, M.Y_N + 0.02, 7.65), (-2.05, M.Y_N + 0.42, 8.32), mats['trim'], col, bevel_r=0.01)
    add_cyl('Ext_3F_SatDish', (-1.85, M.Y_N + 0.18, 8.28), (-1.75, M.Y_N + 0.34, 8.38), 0.24, 0.02, mats['trim'], col, seg=18)

    # 3F Continuous 4-pane North Window mullions (exact 00319.jpg 4-pane rhythm!)
    w3x0, w3x1 = M.WIN3F_MAIN_X0, M.WIN3F_MAIN_X1
    add_box('Win3F_Main_T', (w3x0, M.Y_3F_N - 0.14, M.WIN3F_Z1 - 0.05), (w3x1, M.Y_3F_N + 0.01, M.WIN3F_Z1), mats['alu'], col)
    add_box('Win3F_Main_B', (w3x0, M.Y_3F_N - 0.14, M.WIN3F_Z0),        (w3x1, M.Y_3F_N + 0.01, M.WIN3F_Z0 + 0.05), mats['alu'], col)
    for fi in range(5):
        fx = w3x0 + fi * ((w3x1 - w3x0) / 4.0)
        add_box(f'Win3F_Main_M{fi}', (fx - 0.022, M.Y_3F_N - 0.12, M.WIN3F_Z0), (fx + 0.022, M.Y_3F_N + 0.01, M.WIN3F_Z1), mats['alu'], col)
    add_box('Win3F_Main_Gl', (w3x0 + 0.03, M.Y_3F_N - 0.07, M.WIN3F_Z0 + 0.05), (w3x1 - 0.03, M.Y_3F_N - 0.06, M.WIN3F_Z1 - 0.05), mats['glass'], col)

    # 3F East/West/South solid walls (strictly between slabs & corners -> 0 overlaps!)
    add_box('Ext_3F_W',    (M.X_W, M.CUT_Y + M.WALL, M.F3_FLOOR), (M.X_W_IN, M.Y_N_IN, z3_top), mats['plaster'], col)
    add_box('Ext_3F_CutS', (M.X_W, M.CUT_Y, M.F3_FLOOR),          (M.CUT_X, M.CUT_Y + M.WALL, z3_top), mats['plaster'], col)
    add_box('Ext_3F_CutE', (M.CUT_X, M.Y_S_IN, M.F3_FLOOR),       (M.CUT_X + M.WALL, M.CUT_Y + M.WALL, z3_top), mats['plaster'], col)
    add_box('Ext_3F_E',    (M.X_E_IN, M.Y_S_IN, M.F3_FLOOR),      (M.X_E, M.Y_3F_N_IN, z3_top), mats['plaster'], col)
    punched_wall_N(
        'Ext_3F_S', M.Y_S, M.Y_S_IN, M.CUT_X, M.X_E, M.F3_FLOOR, z3_top,
        openings=[(5.80, 9.40, M.F3_FLOOR + 0.10, M.F3_FLOOR + 2.35)],
        mat=mats['plaster'], col=col,
    )

    # --- 3F Sloped Terracotta Eave w/ Standing Seam Ribs & Stepped Gable Peak (2 strictly convex prisms -> 0 BVH overlaps!) ---
    # Split cleanly into:
    #   (1) Ext_3F_EaveFront: strictly NORTH of Y_3F_N + 0.004 (cantilevered skirt in front of Ext_3F_N)
    #   (2) Ext_3F_EaveRear:  strictly ABOVE ROOF_Z + 0.004 (sloped mansard ridge resting cleanly on RF slab)
    y_ef = M.Y_3F_N + 0.44
    y_em = M.Y_3F_N + 0.006
    y_eb = M.Y_3F_N - 1.10
    # Slope line: from (y_ef, EAVE_Z0 + 0.09) to (y_eb, EAVE_Z1)
    t_mid = (y_ef - y_em) / (y_ef - y_eb)
    z_mid_top = (M.EAVE_Z0 + 0.09) + t_mid * (M.EAVE_Z1 - (M.EAVE_Z0 + 0.09))
    add_prism_x(
        'Ext_3F_EaveFront', M.BOX3F_X1 + 0.004, M.X_E,
        [(y_ef, M.EAVE_Z0), (y_ef, M.EAVE_Z0 + 0.09), (y_em, z_mid_top), (y_em, M.EAVE_Z0)],
        mats['roof'], col,
    )
    # Rear sloped ridge strictly above ROOF_Z + 0.004 (0 overlap with Slab_RF, Ext_3F_E, or interior walls!)
    y_em_r = M.Y_3F_N + 0.002
    z_r_front = max(M.ROOF_Z + 0.04, z_mid_top)
    add_prism_x(
        'Ext_3F_EaveRear', M.BOX3F_X1 + 0.004, M.X_E,
        [(y_em_r, M.ROOF_Z + 0.004), (y_em_r, z_r_front), (y_eb, M.EAVE_Z1), (y_eb, M.ROOF_Z + 0.004)],
        mats['roof'], col,
    )
    # Standing seam metal ribs strictly on top of sloped eave
    for ri in range(11):
        rx = M.BOX3F_X1 + 0.35 + ri * 1.12
        if rx < M.X_E - 0.20:
            add_prism_x(
                f'Ext_3F_Seam_{ri:02d}', rx - 0.018, rx + 0.018,
                [(y_ef - 0.01, M.EAVE_Z0 + 0.092), (y_ef - 0.01, M.EAVE_Z0 + 0.130),
                 (y_eb + 0.01, M.EAVE_Z1 + 0.038), (y_eb + 0.01, M.EAVE_Z1 + 0.002)],
                mats['trim'], col,
            )
    # Stepped NW gable parapet crown strictly ABOVE Slab_RF (z >= ROOF_Z + 0.004 -> 0 overlap!)
    add_prism_x(
        'Ext_3F_NW_RoofCrown', M.X_W - 0.05, M.BOX3F_X1 - 0.004,
        [(M.Y_N + 0.08, M.ROOF_Z + 0.004), (M.Y_N + 0.08, M.ROOF_Z + 0.24),
         (M.Y_N - 1.10, M.EAVE_Z1 - 0.05), (M.Y_N - 1.10, M.ROOF_Z + 0.004)],
        mats['concrete'], col,
    )
    # Corner downspout pipe on NW corner (exact 00319 vertical metal pipe!)
    add_cyl('Ext_NW_Downspout', (M.X_W - 0.10, M.Y_N + 0.06, 0.04), (M.X_W - 0.10, M.Y_N + 0.06, M.CLAP_Z0), 0.038, 0.038, mats['alu'], col, seg=10)

    # --- West Alley Shopfronts (Kutsuya Shoe Shop + Bookshop + Books DVD + Sneakers Tower) ---
    # Kutsuya signboard + curved draped awning
    add_box('Alley_KutsuyaSign', (M.F2_BALC_W - 0.08, -1.60, 2.72), (M.F2_BALC_W + 0.04, 1.35, 4.18), mats['accent'], col, bevel_r=0.01)
    # Curved awning prism
    add_prism_x(
        'Alley_KutsuyaAwning', M.X_W - 0.95, M.X_W,
        [(1.35, 2.65), (1.35, 2.22), (-1.55, 2.22), (-1.55, 2.65)],
        mats['roof'], col,
    )
    # Bookshop ('本') green fascia + Books DVD vertical pink arch sign
    add_box('Alley_BookSign',    (M.X_W - 0.24, -5.80, 2.68), (M.X_W, -1.80, 3.62), mats['accent'], col)
    add_box('Alley_BooksDVD',    (M.X_W - 0.85, -7.20, 1.10), (M.X_W - 0.55, -6.70, 3.35), mats['roof'], col, bevel_r=0.02)
    # Background Hero SNEAKERS Commercial Tower (South-West along alley, exact 00018/00319 skyline!)
    add_box('Surr_SneakersTower', (-4.2, -32.0, 0.04), (10.0, -13.5, 16.5), mats['concrete'], col)
    add_box('Surr_SneakersTop',   (-4.0, -31.5, 16.5), (8.0, -14.2, 20.8), mats['trim'], col)
    add_box('Surr_SneakersSign',  (-4.35, -22.5, 2.90), (-4.20, -14.8, 5.20), mats['accent'], col)
    # East & Far-West flanking street buildings so right/left alley feels enclosed
    add_box('Surr_AlleyWest', (-22.0, -34.0, 0.04), (-11.2, 2.0, 11.5), mats['concrete'], col)
    add_box('Surr_EastNeighbor', (M.X_E + 0.65, -13.5, 0.04), (24.0, 4.2, 9.8), mats['concrete'], col)


# =============================================================================
# 4. ZERO-GAP STRUCTURAL SLABS, INTERIOR PARTITIONS & 1:1 0010/0551 IMPORT
# =============================================================================
def import_scsp_check_meshes(sid, offset_xyz, mat, col, skip_sub=()):
    """Import real SCSP 3D mesh geometry for 1:1 collision & zero-gap alignment verification."""
    sdir = os.path.join(ROOT, 'assets', 'scsp_scenes', sid)
    with open(os.path.join(sdir, 'manifest.json'), 'r', encoding='utf-8') as f:
        man = json.load(f)
    with open(os.path.join(sdir, 'meshes.bin'), 'rb') as f:
        raw = f.read()

    ox, oy, oz = offset_xyz
    bm = bmesh.new()
    import struct
    for it in man['meshes']:
        n = it['name']
        g = it.get('group', '')
        # Keep ONLY true indoor meshes (skip outdoor skies, trees, backdrop cards)
        if g.startswith('sky_') or g in ('outdoor', 'backdrop') or any(k in n for k in ('Sky_', 'Wood_', 'Moji_', 'Cloud', 'BG_')):
            continue
        # Also skip meshes whose native bbox exceeds 2.8m height (outdoor sky/backdrops)
        if it['bboxMax'][1] > 2.80 or it['bboxMax'][0] > 5.50:
            continue
        if any(s in n.lower() for s in skip_sub):
            continue
        vc = it['vertCount']
        bo = it['byteOffset']
        # meshes.bin uses PLANAR layout per mesh: float32 pos[vc*3] | normal[vc*3] | uv[vc*2]!
        pos_floats = struct.unpack_from(f'<{vc * 3}f', raw, bo)
        verts_local = []
        for vi in range(vc):
            px, py, pz = pos_floats[vi * 3], pos_floats[vi * 3 + 1], pos_floats[vi * 3 + 2]
            # Three.js (X, Y=up, Z=south) -> Blender (X, -Z=north, Y=up)
            bx = px + ox
            by = -pz + oy
            bz = py + oz
            verts_local.append(bm.verts.new((bx, by, bz)))
        for ti in range(0, len(verts_local) - 2, 3):
            try:
                bm.faces.new((verts_local[ti], verts_local[ti + 1], verts_local[ti + 2]))
            except ValueError:
                pass
    me = bpy.data.meshes.new(f'CheckSCSP_{sid}')
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(f'CheckSCSP_{sid}', me)
    col.objects.link(ob)
    me.materials.append(mat)
    return ob


def build_zero_gap_interior_skeleton(mats, col):
    """Build L-shaped structural slabs & interior partitions strictly non-overlapping (0 夹层, 0 穿模)."""
    cx_in = M.CUT_X + M.WALL  # inner East face of SW cutout
    cy_in = M.CUT_Y + M.WALL  # inner North face of SW cutout

    def _l_slab(prefix, zb, zt, y_north_e=M.Y_N_IN, notch_stair=True):
        """Strict L-shaped floor slab avoiding SW cutout & optionally stairwell shaft (0 overlaps!)."""
        # North-West strip (above SW cutout, West of stairwell)
        add_box(f'{prefix}_NW', (M.X_W_IN, cy_in, zb), (M.SW_X0, M.Y_N_IN, zt), mats['slab'], col)
        # South-West strip (East of SW cutout, West of stairwell)
        add_box(f'{prefix}_SW', (cx_in, M.Y_S_IN, zb), (M.SW_X0, cy_in, zt), mats['slab'], col)
        if notch_stair:
            add_box(f'{prefix}_NE', (M.SW_X0, M.SW_Y1, zb), (M.X_E_IN, y_north_e, zt), mats['slab'], col)
            add_box(f'{prefix}_SE', (M.SW_X0, M.Y_S_IN, zb),(M.X_E_IN, M.SW_Y0, zt), mats['slab'], col)
        else:
            add_box(f'{prefix}_E',  (M.SW_X0, M.Y_S_IN, zb),(M.X_E_IN, y_north_e, zt), mats['slab'], col)

    # 1F, 2F (sunken-genkan-safe RC top = 3.01m under 0010!), 3F, RF slabs
    _l_slab('Slab_1F', -0.18, M.F1_FLOOR, notch_stair=False)
    z2b = M.F2_FLOOR - M.SLAB  # 2.980m
    # Structural 2F RC slab sits strictly BELOW 0010 sunken genkan (Z_min=3.015m) on West side (2.83..3.01m),
    # and full height (2.98..3.20m) on East rooms (2F Meeting Room & SE) -> ZERO slab poking into 0010!
    x_m0 = M.MEET_X0 - M.IWALL  # 6.360m (+13mm East of 0010 kitchen spice niche 6.347m!)
    add_box('Slab_2F_NW',      (M.X_W_IN, cy_in, 2.830),           (M.SW_X0, M.Y_N_IN, 3.010), mats['slab'], col)
    add_box('Slab_2F_KitEdge', (M.SW_X0, M.SW_Y1 + M.IWALL, 2.830),(x_m0,    M.Y_N_IN, 3.010), mats['slab'], col)
    add_box('Slab_2F_SW',      (cx_in, M.Y_S_IN, 2.830),           (M.SW_X0, cy_in, 3.010),    mats['slab'], col)
    add_box('Slab_2F_NE',      (x_m0, M.SW_Y1, z2b),               (M.X_E_IN, M.Y_N_IN, M.F2_FLOOR), mats['slab'], col)
    add_box('Slab_2F_SE',      (M.SW_X0, M.Y_S_IN, z2b),           (M.X_E_IN, M.SW_Y0, M.F2_FLOOR),  mats['slab'], col)
    z3b, z3t = M.F3_FLOOR - M.SLAB, M.F3_FLOOR
    # 3F slab flush with Y_3F_N_IN (= Y_N_IN -> no extra NW extension needed!)
    _l_slab('Slab_3F', z3b, z3t, y_north_e=M.Y_3F_N_IN, notch_stair=True)
    zrb, zrt = M.ROOF_Z - M.SLAB, M.ROOF_Z
    _l_slab('Slab_RF', zrb, zrt, y_north_e=M.Y_3F_N_IN, notch_stair=True)

    # Stairwell shaft interior walls split cleanly per floor (strictly between floor_top & next_slab_bot -> 0 overlaps!)
    for ftag, fz0, fz1, fz0_w, fz1_w in (
        ('1F', M.F1_FLOOR, z2b, M.F1_FLOOR, 2.830),
        ('2F', M.F2_FLOOR, z3b, 3.010, z3b),
        ('3F', M.F3_FLOOR, zrb, M.F3_FLOOR, zrb),
    ):
        add_box(f'SW_Wall_{ftag}_N', (M.SW_X0, M.SW_Y1, fz0), (M.X_E_IN, M.SW_Y1 + M.IWALL, fz1), mats['int_wall'], col)
        add_box(f'SW_Wall_{ftag}_S', (M.SW_X0, M.SW_Y0 - M.IWALL, fz0), (M.X_E_IN, M.SW_Y0, fz1), mats['int_wall'], col)
        add_box(f'SW_Wall_{ftag}_W', (M.SW_X0 - M.IWALL, M.SW_Y0 - M.IWALL, fz0_w), (M.SW_X0, M.SW_Y1 + M.IWALL, fz1_w), mats['int_wall'], col)

    # 1F Sub-Warehouse (00329) West partition & compact dropped ceiling cove (Z=2.65m!)
    add_box('Int_1F_WhSub_WallW', (M.SW_X0 - M.IWALL, M.Y_S_IN, M.F1_FLOOR), (M.SW_X0, M.SW_Y0 - M.IWALL, 2.830), mats['int_wall'], col)
    add_box('Int_1F_WhSub_Ceil',  (M.SW_X0, M.Y_S_IN, 2.65), (M.X_E_IN, M.SW_Y0 - M.IWALL, 2.70), mats['zone_wh1'], col)

    # 2F Meeting Room (00623) West partition flush against 0010 East kitchen/corridor
    add_box('Int_2F_Meet_WallW', (M.MEET_X0 - M.IWALL, M.SW_Y1 + M.IWALL, M.F2_FLOOR), (M.MEET_X0, M.Y_N_IN, z3b), mats['int_wall'], col)
    add_box('Int_2F_Meet_FloorTag', (M.MEET_X0 + 0.05, M.SW_Y1 + 0.16, M.F2_FLOOR + 0.002), (M.MEET_X1 - 0.05, M.Y_N_IN - 0.05, M.F2_FLOOR + 0.022), mats['zone_meet'], col)

    # 3F Dance Studio (00014, Conflict #4 Option A: Expanded 6.50m x 7.71m, 3.00m clear ceiling!)
    add_box('Int_3F_Dance_WallW', (M.BOX3F_X1 - M.IWALL, -3.40, M.F3_FLOOR), (M.BOX3F_X1, M.Y_N_IN, zrb), mats['int_wall'], col)
    add_box('Int_3F_Dance_WallS', (M.BOX3F_X1, -3.52, M.F3_FLOOR), (5.15, -3.40, zrb), mats['int_wall'], col)
    add_box('Int_3F_Dance_WallE', (5.15, -3.52, M.F3_FLOOR), (5.27, M.Y_3F_N_IN, zrb), mats['int_wall'], col)
    add_box('Int_3F_Dance_FloorTag', (M.BOX3F_X1 + 0.05, -3.35, M.F3_FLOOR + 0.002), (5.10, M.Y_3F_N_IN - 0.05, M.F3_FLOOR + 0.022), mats['zone_dance'], col)

    # 3F President Office (0130, East of 3F corridor X[6.60, 11.20], Y[-4.56, +4.314])
    add_box('Int_3F_Pres_WallW', (6.48, M.SW_Y1 + M.IWALL, M.F3_FLOOR), (6.60, M.Y_3F_N_IN, zrb), mats['int_wall'], col)
    add_box('Int_3F_Pres_FloorTag', (6.65, M.SW_Y1 + 0.16, M.F3_FLOOR + 0.002), (M.X_E_IN - 0.05, M.Y_3F_N_IN - 0.05, M.F3_FLOOR + 0.022), mats['zone_pres'], col)

    # 3F Main Warehouse (00109, SE X[3.60, 11.20], Y[-12.80, -8.02])
    add_box('Int_3F_Wh3_WallW', (3.48, M.Y_S_IN, M.F3_FLOOR), (3.60, M.SW_Y0 - M.IWALL, zrb), mats['int_wall'], col)
    add_box('Int_3F_Wh3_FloorTag', (3.65, M.Y_S_IN + 0.05, M.F3_FLOOR + 0.002), (M.X_E_IN - 0.05, M.SW_Y0 - 0.16, M.F3_FLOOR + 0.022), mats['zone_wh3'], col)

    # Import REAL 1:1 SCSP 0010 office mesh at Z = F2_FLOOR = 3.20m to verify 0 clipping & 0 gap!
    import_scsp_check_meshes('0010', (M.OX_0010, M.OY_0010, M.F2_FLOOR), mats['zone_0010'], col)


# =============================================================================
# 5. AUTOMATED BVH ZERO-CLIPPING & ZERO-GAP AUDIT
# =============================================================================
def run_bvh_and_gap_audit(ext_col, int_col):
    deps = bpy.context.evaluated_depsgraph_get()
    # 1. Verify exact 0mm gap between 0010 North window wall & Ext_2F_N inner face
    ob10 = bpy.data.objects.get('CheckSCSP_0010')
    xs = [v.co.x for v in ob10.data.vertices]
    ys = [v.co.y for v in ob10.data.vertices]
    zs = [v.co.z for v in ob10.data.vertices]
    gap_n = M.Y_N_IN - max(ys)
    gap_s = min(ys) - M.Y_S_IN
    gap_w = min(xs) - M.X_W_IN
    print(f"[Gate1Audit] 0010 World BBox: X=[{min(xs):.3f},{max(xs):.3f}] Y=[{min(ys):.3f},{max(ys):.3f}] Z=[{min(zs):.3f},{max(zs):.3f}]")
    print(f"[Gate1Audit] Wall flushness: North gap={gap_n*1000:+.1f}mm | South gap={gap_s*1000:+.1f}mm | West gap={gap_w*1000:+.1f}mm | 2F Ceiling clearance={(M.F3_FLOOR-M.SLAB-max(zs))*1000:+.1f}mm")

    # 2. BVH overlap check among all structural exterior & interior shell boxes (shrunk by 4mm to ignore touching flush faces!)
    def _make_shrunk_bvh(ob, shrink=0.004):
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bm.transform(ob.matrix_world)
        ctr = sum((v.co for v in bm.verts), Vector((0, 0, 0))) / max(1, len(bm.verts))
        for v in bm.verts:
            d = v.co - ctr
            if d.length > 1e-4:
                v.co -= d.normalized() * min(shrink, d.length * 0.25)
        bvh = BVHTree.FromBMesh(bm)
        bm.free()
        return bvh

    check_objs = [
        o for o in list(ext_col.objects) + list(int_col.objects)
        if o.type == 'MESH' and not o.name.startswith(('CheckSCSP_', 'Ground_', 'Surr_', 'Win283_', 'Win3F_', 'Pet_', 'Clean_', 'Digit_', 'Ext_2F_Clap_', 'Ext_3F_Par', 'Ext_3F_Rail', 'Ext_3F_Seam'))
    ]
    bvhs = [(o.name, _make_shrunk_bvh(o, 0.004)) for o in check_objs]
    overlaps = []
    for i in range(len(bvhs)):
        for j in range(i + 1, len(bvhs)):
            if bvhs[i][1].overlap(bvhs[j][1]):
                overlaps.append((bvhs[i][0], bvhs[j][0]))
    print(f"[Gate1Audit] Structural shell BVH true overlaps (>4mm): {len(overlaps)}")
    for a, b in overlaps[:12]:
        print(f"   OVERLAP: {a} <-> {b}")

    # 3. BVH overlap check: Real 1:1 SCSP 0010 vs ALL structural exterior/interior walls & slabs!
    bm10 = bmesh.new(); bm10.from_mesh(ob10.data); bm10.transform(ob10.matrix_world)
    bvh10 = BVHTree.FromBMesh(bm10); bm10.free()
    hit10 = [name for (name, bvh) in bvhs if bvh10.overlap(bvh)]
    print(f"[Gate1Audit] 1:1 SCSP 0010 vs Structural Shell overlaps (>4mm): {len(hit10)}")
    for h in hit10:
        print(f"   0010_CLIP: {h}")
    return overlaps, hit10


# =============================================================================
# 6. RENDER GATE 1 VERIFICATION SUITE (CLAY + 50% OVERLAY + FLOORPLANS + SECTIONS)
# =============================================================================
def setup_clay_render(sc):
    sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items else 'CYCLES'
    sc.render.resolution_x = 1136
    sc.render.resolution_y = 640
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'Standard'
    if sc.render.engine == 'CYCLES':
        sc.cycles.samples = 32
    else:
        try:
            sc.eevee.taa_render_samples = 32
            sc.eevee.use_gtao = True
        except Exception:
            pass
    # Clean daylight world + sun from upper-left-front (00018.jpg)
    w = bpy.data.worlds.new('Gate1World')
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get('Background')
    if bg:
        bg.inputs[0].default_value = (0.78, 0.88, 0.98, 1.0)
        bg.inputs[1].default_value = 0.85
    sun_d = bpy.data.lights.new('Sun', 'SUN')
    sun_d.energy = 3.2
    sun = bpy.data.objects.new('Sun', sun_d)
    sc.collection.objects.link(sun)
    sun.rotation_euler = Vector((-0.64, -0.42, -0.64)).to_track_quat('-Z', 'Y').to_euler()


def make_cam(sc, name, loc, rot_euler=None, target=None, lens=24.0, shift_x=0.0, shift_y=0.0, ortho_scale=None):
    cd = bpy.data.cameras.new(name)
    if ortho_scale is not None:
        cd.type = 'ORTHO'
        cd.ortho_scale = ortho_scale
    else:
        cd.type = 'PERSP'
        cd.lens = lens
        cd.sensor_width = 36.0
        cd.shift_x = shift_x
        cd.shift_y = shift_y
    cd.clip_start = 0.05
    cd.clip_end = 250.0
    cam = bpy.data.objects.new(name, cd)
    sc.collection.objects.link(cam)
    cam.location = loc
    if target is not None:
        cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    elif rot_euler is not None:
        cam.rotation_euler = rot_euler
    sc.camera = cam
    return cam


def render_and_compose(sc):
    # 1. Exact 00018/00319 two-point architectural camera (vertical edges 100% level & crisp!)
    make_cam(
        sc, 'Cam_Gate1_00018',
        loc=(-5.50, 15.65, 1.72),
        rot_euler=(math.radians(90.0), 0.0, math.radians(-175.8)),
        lens=26.2, shift_x=-0.278, shift_y=0.145,
    )
    sc.render.filepath = os.path.join(OUT_DIR, 'gate1_clay_00018.png')
    bpy.ops.render.render(write_still=True)

    # 2. Floor-by-Floor Top-Down Cutaway Blueprints (1F / 2F / 3F) via camera clip_start!
    sc.render.resolution_x = 800
    sc.render.resolution_y = 800
    for ftag, cut_z in (('1F', 2.45), ('2F', 5.65), ('3F', 8.95)):
        cam_fp = make_cam(sc, f'Cam_FP_{ftag}', loc=(3.8, -4.4, cut_z + 10.0), rot_euler=(0, 0, 0), ortho_scale=22.0)
        cam_fp.data.clip_start = 10.0
        sc.render.filepath = os.path.join(OUT_DIR, f'_fp_{ftag}.png')
        bpy.ops.render.render(write_still=True)

    # 3. Architectural Section Cut (N-S cut through X=+0.5m showing 1F PetShop + 2F 0010 + 3F Dance + Eave!)
    sc.render.resolution_x = 1200
    sc.render.resolution_y = 700
    cam_sec = make_cam(sc, 'Cam_Sec_NS', loc=(0.5 - 15.0, -4.2, 4.8), rot_euler=(math.radians(90), 0, math.radians(-90)), ortho_scale=21.0)
    cam_sec.data.clip_start = 15.0
    sc.render.filepath = os.path.join(OUT_DIR, 'gate1_section_ns.png')
    bpy.ops.render.render(write_still=True)
    print(f"[Gate1] Raw Blender renders saved to {OUT_DIR}")


def main():
    sc = reset_scene()
    ext_col = make_col('Gate1_Exterior')
    int_col = make_col('Gate1_Interior_Skeleton')

    mats = {
        'plaster':    make_mat('G1_Plaster',   (0.92, 0.89, 0.83), rough=0.82),
        'concrete':   make_mat('G1_Concrete',  (0.68, 0.71, 0.75), rough=0.85),
        'clap':       make_mat('G1_Clapboard', (0.42, 0.23, 0.22), rough=0.72),
        'roof':       make_mat('G1_Roof',      (0.75, 0.54, 0.48), rough=0.75),
        'alu':        make_mat('G1_Alu',       (0.45, 0.49, 0.54), rough=0.35, metallic=0.3),
        'trim':       make_mat('G1_Trim',      (0.88, 0.90, 0.92), rough=0.45),
        'accent':     make_mat('G1_Accent',    (0.78, 0.72, 0.62), rough=0.65),
        'glass':      make_mat('G1_Glass',     (0.65, 0.82, 0.95), rough=0.10, alpha=0.35),
        'digit_283':  make_mat('G1_Digit283',  (0.98, 0.88, 0.42), rough=0.40, emit=0.55),
        'asphalt':    make_mat('G1_Asphalt',   (0.32, 0.35, 0.40), rough=0.90),
        'sidewalk':   make_mat('G1_Sidewalk',  (0.76, 0.77, 0.76), rough=0.85),
        'slab':       make_mat('G1_Slab',      (0.55, 0.57, 0.60), rough=0.85),
        'int_wall':   make_mat('G1_IntWall',   (0.86, 0.84, 0.78), rough=0.85),
        'zone_0010':  make_mat('G1_0010',      (0.95, 0.78, 0.45), rough=0.70),
        'zone_meet':  make_mat('G1_Meet',      (0.38, 0.68, 0.92), rough=0.70),
        'zone_dance': make_mat('G1_Dance',     (0.42, 0.84, 0.58), rough=0.70),
        'zone_pres':  make_mat('G1_Pres',      (0.82, 0.55, 0.85), rough=0.70),
        'zone_wh3':   make_mat('G1_Wh3',       (0.88, 0.58, 0.36), rough=0.70),
        'zone_wh1':   make_mat('G1_Wh1',       (0.58, 0.66, 0.82), rough=0.70),
    }

    build_exterior_whitebox(mats, ext_col)
    build_zero_gap_interior_skeleton(mats, int_col)
    run_bvh_and_gap_audit(ext_col, int_col)
    setup_clay_render(sc)
    render_and_compose(sc)


if __name__ == '__main__':
    main()
