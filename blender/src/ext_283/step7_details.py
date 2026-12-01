"""Step 7 Architectural Details, True 3D Staggered Windows, 1F Storefronts, Step 6 Signs & 2F NW Ivy (`ext_283`).

Scope (STRICTLY BARE BUILDING — ZERO street trees, ZERO shrubs, ZERO utility poles, ZERO street clutter):
  1. True 3D staggered sliding window assemblies (outer-right / inner-left glass sashes, aluminum perimeter
     frames, central interlock mullions, & projecting sloped metal water-shedding sills 水切板) on ALL 4 facades,
     respecting every sealed indoor clearance (0010 / P2.1 / 0551 / store_1f / store_3f -> Dual BVH = 0).
  2. 1F Pet Shop (Dogs & Cats / pet shop): shallow-depth warm cream interior, 4 ceiling downlights,
     4-tier pet-supply display rack, anodized storefront mullions + double glass doors w/ chrome pulls,
     S06 RGBA glass lettering (0% stretch), S07 puppy/kitten poster, West return glass window, & S14 corner lightbox.
  3. 1F Between-Shop Deep Stepped Corridor: bluestone steps w/ metal nosing strips, shadowed interior plaster,
     recessed rear security door & bulkhead ceiling lamp.
  4. 1F Dry Cleaner (クリーニング): S02 raised 1.18 m fascia sign (0% stretch), dusty-rose side piers,
     S04 pink vertical sign (0% stretch), S03 yellow price transom strip (0% stretch), 4-bay cool blue-grey
     sliding glass doors (NO fake blinds!) with shallow cool interior, S05a shirt poster & S05b RGBA discount sticker.
  5. 1F West Kutsuya (靴屋): S08 signboard (0% stretch), upgraded wavy scalloped ochre awning, warm timber
     kiosk showcase window & shallow-depth shoe display shelves.
  6. 1F West Hon Bookstore (本): S09 extended 1.40 m signboard (0% stretch), teal-blue sloped awning,
     S10 narrowed 0.40 m double-sided BOOKS DVD blade sign (0% stretch), glazed storefront w/ shallow-depth
     wooden bookshelves & colorful books, S11 standing red lightbox & S12 A-frame chalkboard.
  7. 1F SW Recessed 283 Office Entrance: aluminum double glazed entry door inside 1.20 m recessed porch.
  8. 2F NW Chamfer Top Trailing Green Ivy Cascade (3D woody stems + individual leaf blades strictly clear
     of coping, clapboard, sconces, & downspout) + clean soil/herbs inside 3F West timber planter trough.
"""

from __future__ import annotations

import math
import random
import bmesh
import bpy
from mathutils import Matrix, Vector

from .coords import C
from .mesh_utils import (
    add_box,
    add_box_bm,
    add_cyl_bm,
    add_uv_quad,
    create_mesh_object,
)

GAP = 0.003


# =============================================================================
# QUAD / UV HELPERS (STRICTLY ZERO-STRETCH PLANAR SIGN FACES)
# =============================================================================
def _add_sign_quad_y(
    name: str,
    x0: float,
    x1: float,
    y: float,
    z0: float,
    z1: float,
    facing_north: bool,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    uv_rect: tuple[float, float, float, float] = (0.0, 0.0, 1.0, 1.0),
) -> bpy.types.Object:
    """Exact-UV vertical sign quad parallel to X-Z plane (viewer looks along -Y if North, +Y if South)."""
    xa, xb = min(x0, x1), max(x0, x1)
    za, zb = min(z0, z1), max(z0, z1)
    u0, v0, u1, v1 = uv_rect
    if facing_north:
        # Viewer at +Y looking -Y: screen-left = +X (xb), screen-right = -X (xa)
        corners = [(xb, y, za), (xa, y, za), (xa, y, zb), (xb, y, zb)]
    else:
        # Viewer at -Y looking +Y: screen-left = -X (xa), screen-right = +X (xb)
        corners = [(xa, y, za), (xb, y, za), (xb, y, zb), (xa, y, zb)]
    return add_uv_quad(name, corners, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat, col)


def _add_sign_quad_x(
    name: str,
    x: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
    facing_west: bool,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Exact-UV vertical sign quad parallel to Y-Z plane (viewer looks along +X if West, -X if East)."""
    ya, yb = min(y0, y1), max(y0, y1)
    za, zb = min(z0, z1), max(z0, z1)
    if facing_west:
        # Viewer at -X looking +X: screen-left = +Y (yb), screen-right = -Y (ya)
        corners = [(x, yb, za), (x, ya, za), (x, ya, zb), (x, yb, zb)]
    else:
        # Viewer at +X looking -X: screen-left = -Y (ya), screen-right = +Y (yb)
        corners = [(x, ya, za), (x, yb, za), (x, yb, zb), (x, ya, zb)]
    return add_uv_quad(name, corners, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], mat, col)


def _add_local_box_bm(
    bm: bmesh.types.BMesh,
    origin: Vector,
    u_ax: Vector,
    n_in: Vector,
    u0: float,
    u1: float,
    d0: float,
    d1: float,
    z0: float,
    z1: float,
    mat_index: int = 0,
) -> None:
    """Add an oriented box in local (u_right, d_inward, z_up) wall coordinates."""
    ua, ub = min(u0, u1), max(u0, u1)
    da, db = min(d0, d1), max(d0, d1)
    za, zb = min(z0, z1), max(z0, z1)
    if (ub - ua) < 1e-4 or (db - da) < 1e-4 or (zb - za) < 1e-4:
        return

    def pt(u: float, d: float, z: float) -> Vector:
        return origin + u_ax * u + n_in * d + Vector((0.0, 0.0, z))

    v000 = bm.verts.new(pt(ua, da, za))
    v100 = bm.verts.new(pt(ub, da, za))
    v110 = bm.verts.new(pt(ub, db, za))
    v010 = bm.verts.new(pt(ua, db, za))
    v001 = bm.verts.new(pt(ua, da, zb))
    v101 = bm.verts.new(pt(ub, da, zb))
    v111 = bm.verts.new(pt(ub, db, zb))
    v011 = bm.verts.new(pt(ua, db, zb))
    for q in [
        (v000, v010, v110, v100),
        (v001, v101, v111, v011),
        (v000, v100, v101, v001),
        (v100, v110, v111, v101),
        (v110, v010, v011, v111),
        (v010, v000, v001, v011),
    ]:
        f = bm.faces.new(q)
        f.material_index = mat_index


def _add_water_sill_bm(
    bm: bmesh.types.BMesh,
    origin: Vector,
    u_ax: Vector,
    n_in: Vector,
    w: float,
    z_sill: float,
    d_start_out: float = -0.004,
    proj: float = 0.048,
    mat_index: int = 1,
) -> None:
    """Add a sloped projecting aluminum rainwater-shedding window sill (金属水切窗台板) strictly outside wall."""
    ov = 0.032
    ua, ub = -ov, w + ov
    d_in = d_start_out
    d_out = d_start_out - proj
    z_back_t = z_sill + 0.005
    z_back_b = z_sill - 0.022
    z_front_t = z_sill - 0.006
    z_front_b = z_sill - 0.028

    def pt(u: float, d: float, z: float) -> Vector:
        return origin + u_ax * u + n_in * d + Vector((0.0, 0.0, z))

    va = [
        bm.verts.new(pt(ua, d_in, z_back_b)),
        bm.verts.new(pt(ua, d_out, z_front_b)),
        bm.verts.new(pt(ua, d_out, z_front_t)),
        bm.verts.new(pt(ua, d_in, z_back_t)),
    ]
    vb = [
        bm.verts.new(pt(ub, d_in, z_back_b)),
        bm.verts.new(pt(ub, d_out, z_front_b)),
        bm.verts.new(pt(ub, d_out, z_front_t)),
        bm.verts.new(pt(ub, d_in, z_back_t)),
    ]
    bm.faces.new(list(reversed(va))).material_index = mat_index
    bm.faces.new(vb).material_index = mat_index
    for k in range(4):
        nk = (k + 1) % 4
        bm.faces.new((va[k], vb[k], vb[nk], va[nk])).material_index = mat_index
    # Subtle drip lip under front edge
    _add_local_box_bm(
        bm, origin, u_ax, n_in, ua, ub, d_out, d_out + 0.008, z_front_b - 0.008, z_front_b, mat_index=mat_index
    )


def _wall_basis(face: str, outer_coord: float, span_a: float, span_b: float) -> tuple[Vector, Vector, Vector, float]:
    """Return (origin_at_left_z0, u_right, n_inward, width) when viewing wall from outside."""
    lo, hi = min(span_a, span_b), max(span_a, span_b)
    w = hi - lo
    if face == "N":
        return Vector((hi, outer_coord, 0.0)), Vector((-1.0, 0.0, 0.0)), Vector((0.0, -1.0, 0.0)), w
    if face == "S":
        return Vector((lo, outer_coord, 0.0)), Vector((1.0, 0.0, 0.0)), Vector((0.0, 1.0, 0.0)), w
    if face == "W":
        return Vector((outer_coord, hi, 0.0)), Vector((0.0, -1.0, 0.0)), Vector((1.0, 0.0, 0.0)), w
    if face == "E":
        return Vector((outer_coord, lo, 0.0)), Vector((0.0, 1.0, 0.0)), Vector((-1.0, 0.0, 0.0)), w
    raise ValueError(f"Unknown face: {face}")


def _build_staggered_sliding_window(
    name: str,
    face: str,
    outer_coord: float,
    span_a: float,
    span_b: float,
    z0: float,
    z1: float,
    n_panes: int,
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    glass_key: str = "glass_upper_sky",
    recess_d: float = 0.095,
    add_sill: bool = True,
    is_door: bool = False,
    custom_mull_fracs: list[float] | None = None,
    slim_sealed_mode: bool = False,
    sill_d_start: float = -0.004,
) -> bpy.types.Object:
    """Build one true 3D aluminum sliding window with outer-right / inner-left staggered glass & water sill."""
    origin, u_ax, n_in, w = _wall_basis(face, outer_coord, span_a, span_b)
    bm = bmesh.new()
    # Materials: 0=alum_frame, 1=alum_sill, 2=glass, 3=dark_bronze (handles/rubber gasket)
    mats = [pal["alum_frame"], pal["alum_sill"], pal[glass_key], pal["dark_bronze"]]

    m = 0.004  # 4 mm clearance from wall opening jambs/sill/lintel -> 0 mm BVH safe!
    u_lo, u_hi = m, w - m
    z_lo, z_hi = z0 + m, z1 - m

    if slim_sealed_mode:
        # Ultra-clean exterior frame + mullions sitting strictly in safe exterior pocket (e.g. P2.1 / store_3f)
        ft = 0.030
        d0 = 0.001
        d1 = max(0.007, recess_d - 0.004)
        # Perimeter frame
        _add_local_box_bm(bm, origin, u_ax, n_in, u_lo, u_hi, d0, d1, z_lo, z_lo + ft, 0)
        _add_local_box_bm(bm, origin, u_ax, n_in, u_lo, u_hi, d0, d1, z_hi - ft, z_hi, 0)
        _add_local_box_bm(bm, origin, u_ax, n_in, u_lo, u_lo + ft, d0, d1, z_lo + ft + 0.001, z_hi - ft - 0.001, 0)
        _add_local_box_bm(bm, origin, u_ax, n_in, u_hi - ft, u_hi, d0, d1, z_lo + ft + 0.001, z_hi - ft - 0.001, 0)
        # Vertical mullions & glass panes
        inner_w = (u_hi - u_lo) - 2.0 * ft
        pane_w = inner_w / max(1, n_panes)
        for i in range(1, n_panes):
            um = u_lo + ft + i * pane_w
            _add_local_box_bm(bm, origin, u_ax, n_in, um - 0.016, um + 0.016, d0, d1, z_lo + ft + 0.001, z_hi - ft - 0.001, 0)
        # Mid rail if balcony sliding door
        if is_door:
            zm = z_lo + 0.88
            _add_local_box_bm(bm, origin, u_ax, n_in, u_lo + ft + 0.001, u_hi - ft - 0.001, d0 + 0.001, d1 - 0.001, zm - 0.022, zm + 0.022, 0)
        # Glass sheet tucked cleanly inside frame
        d_gm = 0.5 * (d0 + d1)
        _add_local_box_bm(bm, origin, u_ax, n_in, u_lo + ft + 0.002, u_hi - ft - 0.002, d_gm - 0.0015, d_gm + 0.0015, z_lo + ft + 0.002, z_hi - ft - 0.002, 2)
    else:
        # Full 10 cm reveal assembly: perimeter frame + staggered outer-right / inner-left sliding sashes!
        ft = 0.036
        d_f0 = 0.008
        d_f1 = min(0.090, recess_d - 0.006)
        # Outer 4-sided aluminum frame
        _add_local_box_bm(bm, origin, u_ax, n_in, u_lo, u_hi, d_f0, d_f1, z_lo, z_lo + ft, 0)
        _add_local_box_bm(bm, origin, u_ax, n_in, u_lo, u_hi, d_f0, d_f1, z_hi - ft, z_hi, 0)
        _add_local_box_bm(bm, origin, u_ax, n_in, u_lo, u_lo + ft, d_f0, d_f1, z_lo + ft + 0.001, z_hi - ft - 0.001, 0)
        _add_local_box_bm(bm, origin, u_ax, n_in, u_hi - ft, u_hi, d_f0, d_f1, z_lo + ft + 0.001, z_hi - ft - 0.001, 0)

        # Track depths: outer track (right sash) vs inner track (left sash) — crisp 10 mm depth step!
        d_out0, d_out1 = d_f0 + 0.010, d_f0 + 0.034   # [0.018, 0.042]
        d_in0, d_in1 = d_f0 + 0.044, d_f0 + 0.068     # [0.052, 0.076]
        if d_in1 > d_f1 - 0.004:
            span_d = max(0.024, d_f1 - d_f0 - 0.008)
            d_out0, d_out1 = d_f0 + 0.004, d_f0 + 0.004 + span_d * 0.42
            d_in0, d_in1 = d_f0 + 0.004 + span_d * 0.56, d_f0 + 0.004 + span_d

        # Determine sash horizontal intervals (u0, u1, is_outer_track)
        sash_u0 = u_lo + ft + 0.002
        sash_u1 = u_hi - ft - 0.002
        sash_z0 = z_lo + ft + 0.002
        sash_z1 = z_hi - ft - 0.002
        st = 0.028  # sash rail width
        ov = 0.016  # realistic sliding overlap at center interlock stile

        intervals: list[tuple[float, float, bool]] = []
        if custom_mull_fracs is not None:
            pts = [0.0] + list(custom_mull_fracs) + [1.0]
            for idx in range(len(pts) - 1):
                pa = sash_u0 + pts[idx] * (sash_u1 - sash_u0)
                pb = sash_u0 + pts[idx + 1] * (sash_u1 - sash_u0)
                is_outer = (idx % 2 == 1)  # left=inner(0), right=outer(1), alternating!
                intervals.append((max(sash_u0, pa - (ov * 0.5 if idx > 0 else 0.0)), min(sash_u1, pb + (ov * 0.5 if idx < len(pts) - 2 else 0.0)), is_outer))
        else:
            pw = (sash_u1 - sash_u0) / max(1, n_panes)
            for idx in range(n_panes):
                pa = sash_u0 + idx * pw
                pb = sash_u0 + (idx + 1) * pw
                # Strict 外右内左 (Outer-Right / Inner-Left): idx 0 = left(inner), idx 1 = right(outer)!
                is_outer = (idx % 2 == 1)
                intervals.append((
                    max(sash_u0, pa - (ov * 0.5 if idx > 0 else 0.0)),
                    min(sash_u1, pb + (ov * 0.5 if idx < n_panes - 1 else 0.0)),
                    is_outer,
                ))

        for idx, (su0, su1, is_outer) in enumerate(intervals):
            da, db = (d_out0, d_out1) if is_outer else (d_in0, d_in1)
            # 4-sided sash frame
            _add_local_box_bm(bm, origin, u_ax, n_in, su0, su1, da, db, sash_z0, sash_z0 + st, 0)
            _add_local_box_bm(bm, origin, u_ax, n_in, su0, su1, da, db, sash_z1 - st, sash_z1, 0)
            _add_local_box_bm(bm, origin, u_ax, n_in, su0, su0 + st, da, db, sash_z0 + st + 0.001, sash_z1 - st - 0.001, 0)
            _add_local_box_bm(bm, origin, u_ax, n_in, su1 - st, su1, da, db, sash_z0 + st + 0.001, sash_z1 - st - 0.001, 0)
            # Mid transom rail & handle for sliding terrace door
            if is_door:
                zm = sash_z0 + 0.85
                _add_local_box_bm(bm, origin, u_ax, n_in, su0 + st + 0.001, su1 - st - 0.001, da + 0.002, db - 0.002, zm - 0.022, zm + 0.022, 0)
                hu = su0 + 0.055 if is_outer else su1 - 0.055
                _add_local_box_bm(bm, origin, u_ax, n_in, hu - 0.010, hu + 0.010, da - 0.016, da - 0.002, zm + 0.08, zm + 0.28, 3)
            # Glass pane centered cleanly inside sash
            dg = 0.5 * (da + db)
            _add_local_box_bm(
                bm, origin, u_ax, n_in,
                su0 + st + 0.001, su1 - st - 0.001,
                dg - 0.003, dg + 0.003,
                sash_z0 + st + 0.001, sash_z1 - st - 0.001,
                2,
            )

    if add_sill and not is_door:
        _add_water_sill_bm(bm, origin, u_ax, n_in, w, z0, d_start_out=sill_d_start, proj=0.048, mat_index=1)

    return create_mesh_object(name, bm, mats, col, uv_scale=1.0)


# =============================================================================
# 1. ALL 4 FACADES TRUE 3D STAGGERED SLIDING WINDOWS + WATER SILLS + S01 283
# =============================================================================
def build_all_windows_and_s01(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[str]:
    names: list[str] = []

    # --- NORTH FACADE ---
    # 2F 283 6-pane window (exact 0010 mullion fractions from +X left to -X right!)
    w283 = C.WIN283_X1 - C.WIN283_X0
    mull_fracs_283 = sorted([(C.WIN283_X1 - mx) / w283 for mx in C.WIN283_MULL_XS])
    _build_staggered_sliding_window(
        "Step7_Win_2F_North_283", "N", C.Y_N, C.WIN283_X0, C.WIN283_X1, C.WIN283_Z0, C.WIN283_Z1,
        n_panes=6, pal=pal, col=col, glass_key="glass_upper_283",
        custom_mull_fracs=mull_fracs_283,
    )
    names.append("Step7_Win_2F_North_283")

    # S01 Official Mirrored Transparent 2 8 3 Window Tape (1024x309 = 3.3139:1 -> exact 3.980 x 1.201 m, 0% stretch!)
    # Placed at Y = 3.844 - 0.088 = 3.756 (strictly behind inner sash track d<=0.076 -> Y>=3.768 and in front of RecessBack Y=3.744!)
    xc_283 = 0.5 * (C.WIN283_X0 + C.WIN283_X1)
    zc_283 = 0.5 * (C.WIN283_Z0 + C.WIN283_Z1)
    s01_w = 3.980
    s01_h = s01_w / (1024.0 / 309.0)  # 1.2010 m (exact 0% stretch!)
    _add_sign_quad_y(
        "Step7_Sign_S01_283Tape",
        xc_283 - s01_w * 0.5, xc_283 + s01_w * 0.5,
        C.Y_N - 0.088,  # 3.756 m (+12 mm clear of RecessBack 3.744, -12 mm clear of inner sash 3.768!)
        zc_283 - s01_h * 0.5, zc_283 + s01_h * 0.5,
        facing_north=True, mat=pal["sign_S01_283"], col=col,
    )
    names.append("Step7_Sign_S01_283Tape")

    # 2F North Tree-Back Frosted Window
    _build_staggered_sliding_window(
        "Step7_Win_2F_North_TreeFrosted", "N", C.Y_N, C.WIN2F_TREE_X0, C.WIN2F_TREE_X1, C.WIN2F_TREE_Z0, C.WIN2F_TREE_Z1,
        n_panes=2, pal=pal, col=col, glass_key="glass_frosted",
    )
    names.append("Step7_Win_2F_North_TreeFrosted")

    # 2F North P2.1 Meeting Room Window (sealed P2.1 ends at Y=3.844, P21Skin at Y=3.847..3.855 -> slim frame Y=3.848..3.854!)
    _build_staggered_sliding_window(
        "Step7_Win_2F_North_P21", "N", C.Y_N + 0.011, C.MEET_WIN1_X0, C.MEET_WIN1_X1, C.MEET_WIN_Z0, C.MEET_WIN_Z1,
        n_panes=3, pal=pal, col=col, glass_key="glass_upper_sky",
        recess_d=0.010, slim_sealed_mode=True, sill_d_start=-0.004,
    )
    names.append("Step7_Win_2F_North_P21")

    # 3F North Main 6.30 m 4-Pane Window & 3F President's 3.60 m 3-Pane Window
    _build_staggered_sliding_window(
        "Step7_Win_3F_North_Main", "N", C.Y0_3F, C.WIN3F_MAIN_X0, C.WIN3F_MAIN_X1, C.WIN3F_Z0, C.WIN3F_Z1,
        n_panes=4, pal=pal, col=col, glass_key="glass_upper_sky",
    )
    _build_staggered_sliding_window(
        "Step7_Win_3F_North_Pres", "N", C.Y0_3F, C.WIN3F_PRES_X0, C.WIN3F_PRES_X1, C.WIN3F_Z0, C.WIN3F_Z1,
        n_panes=3, pal=pal, col=col, glass_key="glass_upper_sky",
    )
    names.extend(["Step7_Win_3F_North_Main", "Step7_Win_3F_North_Pres"])

    # --- WEST FACADE (Step 7.1 v4: 5 vertically aligned columns across 2F & 3F!) ---
    for tag, yr, z_rng, npanes, gkey, is_d in [
        ("Step7_Win_2F_West_Bay1N", C.WEST_2F_BAY1_N_Y, C.WEST_2F_WIN_Z, 2, "glass_upper_283", False),
        ("Step7_Win_2F_West_Bay1S", C.WEST_2F_BAY1_S_Y, C.WEST_2F_WIN_Z, 2, "glass_upper_283", False),
        ("Step7_Win_2F_West_Bay2N", C.WEST_2F_BAY2_N_Y, C.WEST_2F_WIN_Z, 2, "glass_upper_sky", False),
        ("Step7_Win_2F_West_Bay2S", C.WEST_2F_BAY2_S_Y, C.WEST_2F_WIN_Z, 2, "glass_upper_sky", False),
        ("Step7_Win_2F_West_Bay3", C.WEST_2F_BAY3_Y, C.WEST_2F_WIN_Z, 2, "glass_upper_sky", False),
        ("Step7_Win_3F_West_NW1", C.WEST_3F_NW1_Y, C.DANCE_W_WIN_Z, 2, "glass_upper_sky", False),
        ("Step7_Win_3F_West_NW2", C.WEST_3F_NW2_Y, C.DANCE_W_WIN_Z, 2, "glass_upper_sky", False),
        ("Step7_Win_3F_West_Dance1", C.DANCE_W_WIN1_Y, C.DANCE_W_WIN_Z, 4, "glass_upper_sky", False),
        ("Step7_Win_3F_West_Dance2", C.DANCE_W_WIN2_Y, C.DANCE_W_WIN_Z, 2, "glass_upper_sky", False),
        ("Step7_Door_3F_West_Terrace", C.WEST_3F_TERRACE_DOOR_Y, C.WEST_3F_TERRACE_DOOR_Z, 2, "glass_upper_sky", True),
    ]:
        _build_staggered_sliding_window(
            tag, "W", C.X_W, yr[0], yr[1], z_rng[0], z_rng[1],
            n_panes=npanes, pal=pal, col=col, glass_key=gkey, is_door=is_d, add_sill=(not is_d),
        )
        names.append(tag)

    # --- EAST FACADE (v40 Curated 8 Windows!) ---
    # 3F Pres East 3.00 m
    _build_staggered_sliding_window(
        "Step7_Win_3F_East_Pres", "E", C.X_E, C.PRES_E_WIN_Y0, C.PRES_E_WIN_Y1, C.WIN3F_Z0, C.WIN3F_Z1,
        n_panes=3, pal=pal, col=col, glass_key="glass_upper_sky",
    )
    # 2F P2.1 East Twin Windows (sealed P2.1 ends at X=11.860, P21Skin at X=11.863..11.871 -> slim frame X=11.864..11.870!)
    _build_staggered_sliding_window(
        "Step7_Win_2F_East_P21Main", "E", C.X_E + 0.011, C.MEET_WIN2_Y0, C.MEET_WIN2_Y1, C.MEET_WIN_Z0, C.MEET_WIN_Z1,
        n_panes=4, pal=pal, col=col, glass_key="glass_upper_sky", recess_d=0.010, slim_sealed_mode=True,
    )
    _build_staggered_sliding_window(
        "Step7_Win_2F_East_P21Sub", "E", C.X_E + 0.011, C.MEET_WIN3_Y0, C.MEET_WIN3_Y1, C.MEET_WIN_Z0, C.MEET_WIN_Z1,
        n_panes=2, pal=pal, col=col, glass_key="glass_upper_sky", recess_d=0.010, slim_sealed_mode=True,
    )
    # 0551 Stairwell 1.5F & 2.5F Half-Landing Frosted Windows (00103)
    _build_staggered_sliding_window(
        "Step7_Win_East_Stair15F", "E", C.X_E, C.STAIR_WIN_Y0, C.STAIR_WIN_Y1, C.STAIR_WIN_15F_Z0, C.STAIR_WIN_15F_Z1,
        n_panes=2, pal=pal, col=col, glass_key="glass_frosted",
    )
    _build_staggered_sliding_window(
        "Step7_Win_East_Stair25F", "E", C.X_E, C.STAIR_WIN_Y0, C.STAIR_WIN_Y1, C.STAIR_WIN_25F_Z0, C.STAIR_WIN_25F_Z1,
        n_panes=2, pal=pal, col=col, glass_key="glass_frosted",
    )
    # 2F SE East Window
    _build_staggered_sliding_window(
        "Step7_Win_2F_East_SE", "E", C.X_E, C.SE2F_WIN_Y0, C.SE2F_WIN_Y1, C.SE2F_WIN_Z0, C.SE2F_WIN_Z1,
        n_panes=2, pal=pal, col=col, glass_key="glass_upper_sky",
    )
    # 1F Store East Window (sealed store_1f frame X<=11.785, jamb collar X=11.792..11.842 -> slim frame X=11.844..11.856!)
    _build_staggered_sliding_window(
        "Step7_Win_1F_East_Store1F", "E", C.X_E, C.STORE1F_E_WIN_Y0 + 0.022, C.STORE1F_E_WIN_Y1 - 0.022,
        C.STORE1F_E_WIN_Z0 + 0.022, C.STORE1F_E_WIN_Z1 - 0.022,
        n_panes=2, pal=pal, col=col, glass_key="glass_frosted", recess_d=0.052, slim_sealed_mode=True,
    )
    # 3F Store East High Square Window (sealed store_3f skin X=11.863..11.871, jamb X=11.774..11.860)
    _build_staggered_sliding_window(
        "Step7_Win_3F_East_Store3F", "E", C.X_E + 0.011, C.STORE3F_E_WIN_Y0 + 0.022, C.STORE3F_E_WIN_Y1 - 0.022,
        C.STORE3F_E_WIN_Z0 + 0.022, C.STORE3F_E_WIN_Z1 - 0.022,
        n_panes=2, pal=pal, col=col, glass_key="glass_frosted", recess_d=0.055, slim_sealed_mode=True,
    )
    names.extend([
        "Step7_Win_3F_East_Pres", "Step7_Win_2F_East_P21Main", "Step7_Win_2F_East_P21Sub",
        "Step7_Win_East_Stair15F", "Step7_Win_East_Stair25F", "Step7_Win_2F_East_SE",
        "Step7_Win_1F_East_Store1F", "Step7_Win_3F_East_Store3F",
    ])

    # --- SOUTH FACADE (Step 7.1 v4: 3-story corridor col + 2F/3F balcony doors + 1F SE elevated window!) ---
    _build_staggered_sliding_window(
        "Step7_Win_1F_South_Corr", "S", C.Y_S, C.SOUTH_1F_CORR_X0, C.SOUTH_1F_CORR_X1, C.SOUTH_1F_WIN_Z0, C.SOUTH_1F_WIN_Z1,
        n_panes=2, pal=pal, col=col, glass_key="glass_upper_sky",
    )
    _build_staggered_sliding_window(
        "Step7_Win_1F_South_SE", "S", C.Y_S, C.SOUTH_1F_SE_X0, C.SOUTH_1F_SE_X1, C.SOUTH_1F_WIN_Z0, C.SOUTH_1F_WIN_Z1,
        n_panes=4, pal=pal, col=col, glass_key="glass_upper_sky",
    )
    _build_staggered_sliding_window(
        "Step7_Win_2F_South_SW", "S", C.Y_S, C.SW2F_S_WIN_X0, C.SW2F_S_WIN_X1, C.SW2F_S_WIN_Z0, C.SW2F_S_WIN_Z1,
        n_panes=2, pal=pal, col=col, glass_key="glass_upper_sky",
    )
    _build_staggered_sliding_window(
        "Step7_Win_2F_South_0010Corr", "S", C.Y_S, C.CORR0010_S_WIN_X0, C.CORR0010_S_WIN_X1,
        C.CORR0010_S_WIN_Z0, C.CORR0010_S_WIN_Z1,
        n_panes=2, pal=pal, col=col, glass_key="glass_frosted",
    )
    _build_staggered_sliding_window(
        "Step7_Win_2F_South_Corr", "S", C.Y_S, C.SOUTH_2F_CORR_X0, C.SOUTH_2F_CORR_X1, C.SOUTH_2F_CORR_Z0, C.SOUTH_2F_CORR_Z1,
        n_panes=2, pal=pal, col=col, glass_key="glass_upper_sky",
    )
    _build_staggered_sliding_window(
        "Step7_Door_2F_South_Balc", "S", C.Y_S,
        C.SOUTH_2F_BALC_DOOR_X0, C.SOUTH_2F_BALC_DOOR_X1, C.SOUTH_2F_BALC_DOOR_Z0, C.SOUTH_2F_BALC_DOOR_Z1,
        n_panes=4, pal=pal, col=col, glass_key="glass_upper_sky", is_door=True, add_sill=False,
    )
    _build_staggered_sliding_window(
        "Step7_Win_3F_South_Corr", "S", C.Y_S, C.CORR3F_S_WIN_X0, C.CORR3F_S_WIN_X1,
        C.CORR3F_S_WIN_Z0, C.CORR3F_S_WIN_Z1,
        n_panes=2, pal=pal, col=col, glass_key="glass_upper_sky",
    )
    # 3F Store South 3.82 m Balcony Sliding Door (Store3FSkin at Y=-13.431..-13.423, jamb inner at ±0.026 -> inset 0.030!)
    _build_staggered_sliding_window(
        "Step7_Door_3F_South_Store3F", "S", C.Y_S - 0.011,
        C.STORE3F_S_DOOR_X0 + 0.030, C.STORE3F_S_DOOR_X1 - 0.030,
        C.STORE3F_S_DOOR_Z0 + 0.030, C.STORE3F_S_DOOR_Z1 - 0.030,
        n_panes=4, pal=pal, col=col, glass_key="glass_upper_sky",
        recess_d=0.038, is_door=True, add_sill=False, slim_sealed_mode=True,
    )
    names.extend([
        "Step7_Win_1F_South_Corr", "Step7_Win_1F_South_SE",
        "Step7_Win_2F_South_SW", "Step7_Win_2F_South_0010Corr",
        "Step7_Win_2F_South_Corr", "Step7_Door_2F_South_Balc",
        "Step7_Win_3F_South_Corr", "Step7_Door_3F_South_Store3F",
    ])
    return names


# =============================================================================
# 2. 1F PET SHOP (NORTH + WEST RETURN + SHALLOW INTERIOR + S06/S07/S14)
# =============================================================================
def build_1f_pet_shop(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[str]:
    names: list[str] = []

    # --- 2A. Pet Shop North Anodized Storefront Frame & Double Glass Doors (aligned to S06 exact alpha gaps!) ---
    # S06 alpha bounds: Left shelf bay u=[0..0.24], Center double doors u=[0.24..0.62], Right pet shop bay u=[0.62..1.00]
    x0, x1 = C.PET_X0 + 0.004, C.PET_X1 - 0.004   # -2.521 .. +2.502 (W = 5.023 m)
    z0, z1 = C.PET_Z0 + 0.004, C.PET_Z1 - 0.004   # 0.054 .. 2.646 (H = 2.592 m)
    yf0, yf1 = C.Y_N - 0.115, C.Y_N - 0.025       # 3.729 .. 3.819 (recessed cleanly inside 18 cm North wall!)
    ft = 0.045
    xm_e = +1.280   # Left/East mullion (separating shelf bay from center double doors)
    xm_w = -0.620   # Right/West mullion (separating center double doors from pet shop bay)
    xm_c = 0.5 * (xm_e + xm_w)  # +0.330 center door meeting line
    z_tr = 2.180    # Horizontal transom bar height

    bm = bmesh.new()
    # 0=alum_frame, 1=glass_store_clear, 2=chrome_sconce (door handles), 3=dark_bronze (door seal)
    # Perimeter frame
    add_box_bm(bm, (x0, yf0, z0), (x1, yf1, z0 + ft), mat_index=0)
    add_box_bm(bm, (x0, yf0, z1 - ft), (x1, yf1, z1), mat_index=0)
    add_box_bm(bm, (x0, yf0, z0 + ft + 0.001), (x0 + ft, yf1, z1 - ft - 0.001), mat_index=0)
    add_box_bm(bm, (x1 - ft, yf0, z0 + ft + 0.001), (x1, yf1, z1 - ft - 0.001), mat_index=0)
    # Two full-height vertical main mullions
    for mx in (xm_e, xm_w):
        add_box_bm(bm, (mx - 0.024, yf0, z0 + ft + 0.001), (mx + 0.024, yf1, z1 - ft - 0.001), mat_index=0)
    # Horizontal transom bar across full storefront
    add_box_bm(bm, (x0 + ft + 0.001, yf0 + 0.004, z_tr - 0.022), (xm_w - 0.025, yf1 - 0.004, z_tr + 0.022), mat_index=0)
    add_box_bm(bm, (xm_w + 0.025, yf0 + 0.004, z_tr - 0.022), (xm_e - 0.025, yf1 - 0.004, z_tr + 0.022), mat_index=0)
    add_box_bm(bm, (xm_e + 0.025, yf0 + 0.004, z_tr - 0.022), (x1 - ft - 0.001, yf1 - 0.004, z_tr + 0.022), mat_index=0)
    # Center double glass door slim frames & kickplates + chrome D-pull handles
    for da, db in [(xm_w + 0.028, xm_c - 0.005), (xm_c + 0.005, xm_e - 0.028)]:
        add_box_bm(bm, (da, yf0 + 0.012, z0 + ft + 0.004), (db, yf1 - 0.012, z0 + ft + 0.075), mat_index=0)
        add_box_bm(bm, (da, yf0 + 0.012, z_tr - 0.068), (db, yf1 - 0.012, z_tr - 0.025), mat_index=0)
        add_box_bm(bm, (da, yf0 + 0.012, z0 + ft + 0.076), (da + 0.032, yf1 - 0.012, z_tr - 0.069), mat_index=0)
        add_box_bm(bm, (db - 0.032, yf0 + 0.012, z0 + ft + 0.076), (db, yf1 - 0.012, z_tr - 0.069), mat_index=0)
    # Brushed chrome vertical D-pull handles flanking center seam xm_c
    for hx in (xm_c - 0.085, xm_c + 0.085):
        add_cyl_bm(bm, (hx, yf1 + 0.032, 0.88), (hx, yf1 + 0.032, 1.24), 0.012, 0.012, seg=12, mat_index=2)
        for hz in (0.91, 1.21):
            add_cyl_bm(bm, (hx, yf1 - 0.010, hz), (hx, yf1 + 0.032, hz), 0.009, 0.009, seg=10, mat_index=2)
    # Clean transparent storefront glazing panes (zero milky fog!)
    yg = 0.5 * (yf0 + yf1)
    add_box_bm(bm, (x0 + ft + 0.002, yg - 0.003, z0 + ft + 0.002), (x1 - ft - 0.002, yg + 0.003, z1 - ft - 0.002), mat_index=1)
    create_mesh_object("Step7_1F_PetShop_NorthFrame", bm, [pal["alum_frame"], pal["glass_store_clear"], pal["chrome_sconce"], pal["dark_bronze"]], col, uv_scale=1.0)
    names.append("Step7_1F_PetShop_NorthFrame")

    # Step 7.1 P1 #4 fix: Split S06 (2912x1440 RGBA) into 3 exact 0%-stretch UV quads so '&' clears door frames & pulls by >=8 cm!
    # Locked uniform scale = 0.00156 m/px across 'Dogs', '& Cats', and 'pet shop' (identical font scale, 0.00% stretch!).
    s_px = 0.00156
    w_img, h_img = 2912.0, 1440.0
    s06_specs = [
        # (name, px_x0, px_x1, px_ytop0, px_ytop1, world_xc, world_z_top)
        ("Step7_Sign_S06_Dogs", 772, 1236, 512, 708, 0.810, 1.455),
        ("Step7_Sign_S06_AmpCats", 1268, 1738, 522, 858, -0.155, 1.440),
        ("Step7_Sign_S06_PetShop", 1908, 2872, 265, 555, -1.560, 2.115),
    ]
    for s_nm, px0, px1, py0, py1, wxc, wz_top in s06_specs:
        qw = (px1 - px0) * s_px
        qh = (py1 - py0) * s_px
        uv_r = (px0 / w_img, 1.0 - (py1 / h_img), px1 / w_img, 1.0 - (py0 / h_img))
        _add_sign_quad_y(
            s_nm, wxc - qw * 0.5, wxc + qw * 0.5,
            yf0 - 0.005, wz_top - qh, wz_top,
            facing_north=True, mat=pal["sign_S06_pet_glass"], col=col, uv_rect=uv_r,
        )
        names.append(s_nm)

    # S07 Puppy & Kitten Poster (1792x2400 = 0.7467:1 -> 0.980 x 1.3125 m, inside right bay below 'pet shop'!)
    s07_w = 0.980
    s07_h = s07_w / (1792.0 / 2400.0)  # 1.3125 m
    s07_xc = -1.520
    s07_z0 = 0.280
    # Slim interior poster backing board (strictly behind glass & inside shop!)
    add_box("Step7_1F_PetShop_PosterBoard", (s07_xc - s07_w * 0.5 - 0.015, 3.550, s07_z0 - 0.015), (s07_xc + s07_w * 0.5 + 0.015, 3.575, s07_z0 + s07_h + 0.015), pal["prop_cream"], col)
    _add_sign_quad_y(
        "Step7_Sign_S07_PetPoster",
        s07_xc - s07_w * 0.5, s07_xc + s07_w * 0.5,
        3.578, s07_z0, s07_z0 + s07_h,
        facing_north=True, mat=pal["sign_S07_pet_poster"], col=col,
    )
    names.extend(["Step7_1F_PetShop_PosterBoard", "Step7_Sign_S07_PetPoster"])

    # --- 2B. Pet Shop West Return Window (Y[-0.306, 3.494], Z[0.050, 2.650]) ---
    wy0, wy1 = C.Y_KUTSU_END + 3.254, C.Y_N - 0.354  # -0.302 .. +3.490
    wx0, wx1 = C.X_W + 0.025, C.X_W + 0.115
    bm_pw = bmesh.new()
    add_box_bm(bm_pw, (wx0, wy0, z0), (wx1, wy1, z0 + ft), mat_index=0)
    add_box_bm(bm_pw, (wx0, wy0, z1 - ft), (wx1, wy1, z1), mat_index=0)
    add_box_bm(bm_pw, (wx0, wy0, z0 + ft + 0.001), (wx1, wy0 + ft, z1 - ft - 0.001), mat_index=0)
    add_box_bm(bm_pw, (wx0, wy1 - ft, z0 + ft + 0.001), (wx1, wy1, z1 - ft - 0.001), mat_index=0)
    for my in (0.95, 2.22):
        add_box_bm(bm_pw, (wx0, my - 0.022, z0 + ft + 0.001), (wx1, my + 0.022, z1 - ft - 0.001), mat_index=0)
    add_box_bm(bm_pw, (wx0 + 0.004, wy0 + ft + 0.002, z_tr - 0.020), (wx1 - 0.004, wy1 - ft - 0.002, z_tr + 0.020), mat_index=0)
    wxg = 0.5 * (wx0 + wx1)
    add_box_bm(bm_pw, (wxg - 0.003, wy0 + ft + 0.002, z0 + ft + 0.002), (wxg + 0.003, wy1 - ft - 0.002, z1 - ft - 0.002), mat_index=1)
    create_mesh_object("Step7_1F_PetShop_WestFrame", bm_pw, [pal["alum_frame"], pal["glass_store_clear"]], col, uv_scale=1.0)
    names.append("Step7_1F_PetShop_WestFrame")

    # --- 2C. Pet Shop Shallow-Depth Warm Cream Interior + Ceiling Lights + Left Pet-Supply Rack ---
    # Strictly inside X[-2.855, +2.720], Y[-0.450, +3.650], Z[0.056, 2.740] (clears all slabs, walls, & CorrWall_W X=2.767!)
    bm_pi = bmesh.new()
    # 0=pet_int_wall, 1=pet_int_floor, 2=pet_light_disk, 3=stand_steel, 4=prop_pink, 5=prop_mint, 6=prop_blue, 7=prop_yellow, 8=prop_cream
    # Floor tile overlay, back wall, east partition wall, south partition wall, & ceiling soffit
    add_box_bm(bm_pi, (-2.850, -0.420, 0.056), (2.700, 3.645, 0.070), mat_index=1)
    add_box_bm(bm_pi, (-2.850, -0.440, 0.072), (2.700, -0.360, 2.735), mat_index=0)   # South back wall
    add_box_bm(bm_pi, (2.620, -0.358, 0.072), (2.700, 3.645, 2.735), mat_index=0)    # East inner wall
    add_box_bm(bm_pi, (-1.100, 1.350, 0.072), (2.618, 1.430, 2.735), mat_index=0)    # Shallow mid display backdrop wall
    add_box_bm(bm_pi, (-2.850, -0.420, 2.670), (2.700, 3.645, 2.738), mat_index=0)   # Ceiling soffit
    # 4 recessed warm-white ceiling downlight disks (giving authentic warm glow visible through glass like 00018.jpg!)
    for lx in (-1.65, -0.35, 0.95, 2.05):
        add_cyl_bm(bm_pi, (lx, 2.55, 2.658), (lx, 2.55, 2.669), 0.16, 0.16, seg=18, mat_index=2)
    for ly in (0.45, 1.75):
        add_cyl_bm(bm_pi, (-2.05, ly, 2.658), (-2.05, ly, 2.669), 0.16, 0.16, seg=18, mat_index=2)

    # Left-bay 4-tier dark steel pet-supply display rack (X[1.42, 2.36], Y[2.95, 3.48], Z[0.072, 1.78]) matching 00018.jpg!
    rx0, rx1, ry0, ry1 = 1.420, 2.360, 2.980, 3.480
    for px in (rx0, rx1 - 0.025):
        for py in (ry0, ry1 - 0.025):
            add_box_bm(bm_pi, (px, py, 0.072), (px + 0.025, py + 0.025, 1.780), mat_index=3)
    shelf_zs = (0.16, 0.56, 0.96, 1.36, 1.74)
    for sz in shelf_zs:
        add_box_bm(bm_pi, (rx0, ry0, sz), (rx1, ry1, sz + 0.024), mat_index=3)
    # Top shelf: 2 rounded pastel pet-bed domes (pink & mint, iconic from 00018.jpg!)
    add_cyl_bm(bm_pi, (1.66, 3.24, 1.766), (1.66, 3.24, 2.02), 0.18, 0.13, seg=14, mat_index=4)
    add_cyl_bm(bm_pi, (2.12, 3.24, 1.766), (2.12, 3.24, 2.02), 0.18, 0.13, seg=14, mat_index=5)
    # Lower 3 shelves: colorful neatly stacked pet food pouches & treat boxes
    item_mats = [8, 6, 7, 4, 5]
    for s_idx, sz in enumerate(shelf_zs[1:4]):
        for bi in range(6):
            bx = rx0 + 0.05 + bi * 0.145
            m_id = item_mats[(bi + s_idx * 2) % len(item_mats)]
            add_box_bm(bm_pi, (bx, 3.06, sz + 0.026), (bx + 0.115, 3.42, sz + 0.29), mat_index=m_id)
    # Interior warm timber sales counter behind right/center bay
    add_box_bm(bm_pi, (-2.35, 1.48, 0.072), (-1.15, 2.05, 0.92), mat_index=7)
    add_box_bm(bm_pi, (-2.37, 1.46, 0.922), (-1.13, 2.07, 0.965), mat_index=8)
    create_mesh_object(
        "Step7_1F_PetShop_Interior", bm_pi,
        [pal["pet_int_wall"], pal["pet_int_floor"], pal["pet_light_disk"], pal["stand_steel"],
         pal["prop_pink"], pal["prop_mint"], pal["prop_blue"], pal["prop_yellow"], pal["prop_cream"]],
        col, uv_scale=0.5,
    )
    names.append("Step7_1F_PetShop_Interior")

    # --- 2D. S14 Corner Standing Lightbox (1269x3224 = 0.3936:1 -> 0.380 x 0.9654 m, ZERO stretch!) ---
    # Deep coffee-brown metal frame at NW corner of Pet Shop, turned 28 deg toward NW street!
    lb_w, lb_d, lb_h = 0.420, 0.125, 1.240
    s14_w = 0.376
    s14_h = s14_w / (1269.0 / 3224.0)  # 0.9553 m
    bm_lb = bmesh.new()
    # Base plinth + slim steel legs + coffee-brown vertical housing frame (centered at local XY=0)
    add_box_bm(bm_lb, (-0.23, -0.10, 0.002), (0.23, 0.10, 0.055), bevel_r=0.005, mat_index=0)
    add_box_bm(bm_lb, (-0.17, -0.04, 0.055), (-0.13, 0.04, 0.165), mat_index=0)
    add_box_bm(bm_lb, (0.13, -0.04, 0.055), (0.17, 0.04, 0.165), mat_index=0)
    # Outer coffee-brown vertical lightbox cabinet (Z = 0.165 .. 1.210)
    add_box_bm(bm_lb, (-lb_w * 0.5, -lb_d * 0.5, 0.165), (lb_w * 0.5, lb_d * 0.5, 1.205), bevel_r=0.008, mat_index=0)
    obj_lb = create_mesh_object(
        "Step7_1F_CornerLightbox_Frame", bm_lb, [pal["dark_bronze"]], col,
        uv_scale=1.0, world_loc=(-2.460, 4.240, 0.000), rot_z_deg=28.0,
    )
    # Front & back exact-UV S14 glowing panels parented cleanly (actually built in world coords via Matrix for BVH simplicity!)
    rot_m = Matrix.Translation((-2.460, 4.240, 0.000)) @ Matrix.Rotation(math.radians(28.0), 4, "Z")
    z_p0 = 0.207
    z_p1 = z_p0 + s14_h
    for side_tag, ly, flip in [("Front", lb_d * 0.5 + 0.003, True), ("Back", -lb_d * 0.5 - 0.003, False)]:
        if flip:
            loc_c = [(s14_w * 0.5, ly, z_p0), (-s14_w * 0.5, ly, z_p0), (-s14_w * 0.5, ly, z_p1), (s14_w * 0.5, ly, z_p1)]
        else:
            loc_c = [(-s14_w * 0.5, ly, z_p0), (s14_w * 0.5, ly, z_p0), (s14_w * 0.5, ly, z_p1), (-s14_w * 0.5, ly, z_p1)]
        wc = [tuple(rot_m @ Vector(p)) for p in loc_c]
        add_uv_quad(
            f"Step7_Sign_S14_Lightbox_{side_tag}", wc,
            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
            pal["sign_S14_lightbox"], col,
        )
        names.append(f"Step7_Sign_S14_Lightbox_{side_tag}")
    names.append(obj_lb.name)
    return names


# =============================================================================
# 3. 1F BETWEEN-SHOP CORRIDOR DETAILING (BLUESTONE NOSING + REAR SECURITY DOOR)
# =============================================================================
def build_1f_corridor_details(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[str]:
    names: list[str] = []
    bm = bmesh.new()
    # 0=alum_frame (step nosing + door frame), 1=corr_door_steel, 2=glass_frosted, 3=pet_light_disk
    cx0, cx1 = C.CORR1F_CLEAR_X[0] + 0.006, C.CORR1F_CLEAR_X[1] - 0.006  # 2.913..3.801
    # Crisp aluminum anti-slip step nosing bars on front edge of Step 1 & Step 2 (strictly +2 mm above/in front!)
    add_box_bm(bm, (cx0, C.Y_N - 0.025, C.F1_FLOOR + 0.087), (cx1, C.Y_N - 0.002, C.F1_FLOOR + 0.095), mat_index=0)
    add_box_bm(bm, (cx0, C.Y_N_IN - 0.362, C.F1_FLOOR + 0.172), (cx1, C.Y_N_IN - 0.335, C.F1_FLOOR + 0.180), mat_index=0)
    # Recessed deep corridor rear security door at Y = -0.640 (clear of CorrBackBulkhead Y=-0.658)
    yd = -0.640
    add_box_bm(bm, (cx0 + 0.02, yd, 0.224), (cx1 - 0.02, yd + 0.045, 2.280), mat_index=1)
    add_box_bm(bm, (cx0 + 0.16, yd + 0.046, 1.380), (cx1 - 0.16, yd + 0.052, 2.080), mat_index=2)
    add_box_bm(bm, (cx0 + 0.06, yd + 0.046, 1.050), (cx0 + 0.11, yd + 0.085, 1.180), mat_index=0)
    # Soft recessed ceiling bulkhead lamp inside corridor at Y = 1.65 (gives authentic depth cue!)
    add_box_bm(bm, (3.24, 1.50, 2.570), (3.48, 1.80, 2.598), mat_index=3)
    create_mesh_object("Step7_1F_Corridor_Details", bm, [pal["alum_frame"], pal["corr_door_steel"], pal["glass_frosted"], pal["pet_light_disk"]], col, uv_scale=1.0)
    names.append("Step7_1F_Corridor_Details")
    return names


# =============================================================================
# 4. 1F DRY CLEANER (S02/S03/S04/S05a/S05b + COOL BLUE-GREY GLASS DOORS, NO BLINDS!)
# =============================================================================
def build_1f_dry_cleaner(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[str]:
    names: list[str] = []

    # --- 4A. S02 Main Fascia Sign (Z=2.750..3.930, H=1.180 m, W=7.000 m, ratio=5.932:1 vs 5.933:1 -> 0% stretch!) ---
    s02_w = 6.920
    s02_h = s02_w / (2658.0 / 448.0)  # 1.1664 m (fits cleanly inside 7.00 x 1.18 m housing with 4 cm frame margin!)
    s02_xc = 0.5 * (C.CLEAN_FASCIA_X0 + C.CLEAN_FASCIA_X1)  # 7.750
    s02_zc = 0.5 * (C.CLEAN_FASCIA_Z0 + C.CLEAN_FASCIA_Z1)  # 3.340
    _add_sign_quad_y(
        "Step7_Sign_S02_CleanFascia",
        s02_xc - s02_w * 0.5, s02_xc + s02_w * 0.5,
        C.CLEAN_FASCIA_Y1 + 0.004,  # 4.608 (+4 mm clear of Gate1B_1F_DryCleanerFascia front 4.604!)
        s02_zc - s02_h * 0.5, s02_zc + s02_h * 0.5,
        facing_north=True, mat=pal["sign_S02_clean"], col=col,
    )
    names.append("Step7_Sign_S02_CleanFascia")

    # --- 4B. S04 Pink Vertical Sign on East Pier (700x3789 = 0.1847:1 -> 0.400 x 2.165 m, 0% stretch!) ---
    s04_w = 0.400
    s04_h = s04_w / (700.0 / 3789.0)  # 2.1651 m
    s04_xc = 11.160
    s04_z0 = 0.460
    # Slim lightbox housing (+4 mm clear of East pier Y_max=3.980!)
    add_box("Step7_1F_Clean_S04Box", (s04_xc - s04_w * 0.5 - 0.015, 3.984, s04_z0 - 0.015), (s04_xc + s04_w * 0.5 + 0.015, 4.045, s04_z0 + s04_h + 0.015), pal["clean_pink_frame"], col, bevel_r=0.005)
    _add_sign_quad_y(
        "Step7_Sign_S04_CleanPinkVert",
        s04_xc - s04_w * 0.5, s04_xc + s04_w * 0.5,
        4.048, s04_z0, s04_z0 + s04_h,
        facing_north=True, mat=pal["sign_S04_pink"], col=col,
    )
    names.extend(["Step7_1F_Clean_S04Box", "Step7_Sign_S04_CleanPinkVert"])

    # --- 4C. S03 Seamless Full-Width Yellow Price Transom Strip (Step 7.1 P0 #2 fix: 0% seam, 0% character stretch!) ---
    cx0, cx1 = C.CLEAN_X0 + 0.004, C.CLEAN_X1 - 0.004  # 4.464 .. 11.036 (6.572 m)
    z_bar0, z_bar1 = 2.190, 2.646  # H = 0.456 m (exact 14.412:1 match to S03_洗衣店价目黄条_成品_Step71无缝宽版.png!)
    add_box("Step7_1F_Clean_YellowTransom", (cx0, C.Y_N - 0.045, z_bar0), (cx1, C.Y_N - 0.008, z_bar1), pal["clean_yellow_bar"], col)
    _add_sign_quad_y(
        "Step7_Sign_S03_CleanPriceStrip",
        cx0, cx1,
        C.Y_N - 0.004,  # 3.840 (+4 mm clear of yellow bar, spans 100% of transom width -> ZERO vertical seam!)
        z_bar0, z_bar1,
        facing_north=True, mat=pal["sign_S03_price"], col=col,
    )
    names.extend(["Step7_1F_Clean_YellowTransom", "Step7_Sign_S03_CleanPriceStrip"])

    # --- 4D. 4-Bay Cool Blue-Grey Sliding Glass Doors (ZERO fake blinds!) + Shallow Interior ---
    z0, z1 = C.CLEAN_WIN_Z0 + 0.004, z_bar0 - 0.004  # 0.054 .. 2.186
    yf0, yf1 = C.Y_N - 0.110, C.Y_N - 0.025
    ft = 0.042
    bm = bmesh.new()
    # 0=alum_frame, 1=glass_clean_bluegrey, 2=chrome_sconce
    add_box_bm(bm, (cx0, yf0, z0), (cx1, yf1, z0 + ft), mat_index=0)
    add_box_bm(bm, (cx0, yf0, z1 - ft), (cx1, yf1, z1), mat_index=0)
    add_box_bm(bm, (cx0, yf0, z0 + ft + 0.001), (cx0 + ft, yf1, z1 - ft - 0.001), mat_index=0)
    add_box_bm(bm, (cx1 - ft, yf0, z0 + ft + 0.001), (cx1, yf1, z1 - ft - 0.001), mat_index=0)
    # 3 vertical bay mullions dividing 6.57 m into 4 clean equal glass door/window bays
    bay_w = (cx1 - cx0) / 4.0
    for bi in (1, 2, 3):
        mx = cx0 + bi * bay_w
        add_box_bm(bm, (mx - 0.022, yf0, z0 + ft + 0.001), (mx + 0.022, yf1, z1 - ft - 0.001), mat_index=0)
    # Mid kick-rail & center sliding door recessed chrome pulls
    add_box_bm(bm, (cx0 + ft + 0.001, yf0 + 0.006, z0 + ft + 0.001), (cx1 - ft - 0.001, yf1 - 0.006, z0 + 0.160), mat_index=0)
    xm_mid = cx0 + 2.0 * bay_w
    for hx in (xm_mid - 0.09, xm_mid + 0.09):
        add_cyl_bm(bm, (hx, yf1 + 0.024, 0.90), (hx, yf1 + 0.024, 1.18), 0.010, 0.010, seg=10, mat_index=2)
    # Cool blue-grey tinted architectural glass (ZERO fake blinds!)
    yg = 0.5 * (yf0 + yf1)
    add_box_bm(bm, (cx0 + ft + 0.002, yg - 0.003, z0 + 0.162), (cx1 - ft - 0.002, yg + 0.003, z1 - ft - 0.002), mat_index=1)
    create_mesh_object("Step7_1F_Clean_GlassDoors", bm, [pal["alum_frame"], pal["glass_clean_bluegrey"], pal["chrome_sconce"]], col, uv_scale=1.0)
    names.append("Step7_1F_Clean_GlassDoors")

    # S05a Shirt Poster (East/left bay, 1079x1178 = 0.9160:1 -> 0.960 x 1.048 m, ZERO stretch!)
    s05a_w = 0.960
    s05a_h = s05a_w / (1079.0 / 1178.0)  # 1.0481 m
    s05a_xc = cx0 + 3.5 * bay_w  # East bay center (~10.21 m)
    _add_sign_quad_y(
        "Step7_Sign_S05a_CleanShirtPoster",
        s05a_xc - s05a_w * 0.5, s05a_xc + s05a_w * 0.5,
        yg - 0.010, 0.720, 0.720 + s05a_h,
        facing_north=True, mat=pal["sign_S05a_shirt"], col=col,
    )
    # S05b Discount Transparent Sticker (West/right bay, 1050x1175 = 0.8936:1 -> 0.940 x 1.052 m, outer vinyl on glass!)
    s05b_w = 0.940
    s05b_h = s05b_w / (1050.0 / 1175.0)  # 1.0519 m
    s05b_xc = cx0 + 0.5 * bay_w  # West bay center (~5.28 m)
    _add_sign_quad_y(
        "Step7_Sign_S05b_CleanDiscount",
        s05b_xc - s05b_w * 0.5, s05b_xc + s05b_w * 0.5,
        yg + 0.008, 0.760, 0.760 + s05b_h,
        facing_north=True, mat=pal["sign_S05b_discount"], col=col,
    )
    names.extend(["Step7_Sign_S05a_CleanShirtPoster", "Step7_Sign_S05b_CleanDiscount"])

    # Shallow-depth cool Dry Cleaner interior (X[4.30, 11.45], Y[2.10, 3.64], Z[0.056, 2.740] -> clears corridor & slabs!)
    bm_ci = bmesh.new()
    # 0=clean_int_wall, 1=clean_light_tube, 2=alum_frame, 3=prop_cream, 4=prop_blue, 5=prop_pink
    add_box_bm(bm_ci, (4.300, 2.100, 0.056), (11.450, 3.645, 0.070), mat_index=0)
    add_box_bm(bm_ci, (4.300, 2.100, 0.072), (11.450, 2.180, 2.735), mat_index=0)  # Back wall
    add_box_bm(bm_ci, (4.300, 2.182, 0.072), (4.380, 3.645, 2.735), mat_index=0)   # West wall
    add_box_bm(bm_ci, (11.370, 2.182, 0.072), (11.450, 3.645, 2.735), mat_index=0) # East wall
    add_box_bm(bm_ci, (4.300, 2.100, 2.660), (11.450, 3.645, 2.738), mat_index=0)  # Ceiling
    # Clean counter & hanging garment rack silhouettes softly visible through cool blue-grey glass
    add_box_bm(bm_ci, (5.20, 2.55, 0.072), (10.30, 3.00, 0.94), mat_index=3)
    add_cyl_bm(bm_ci, (5.20, 2.34, 1.98), (10.30, 2.34, 1.98), 0.016, 0.016, seg=10, mat_index=2)
    for gi in range(16):
        gx = 5.40 + gi * 0.30
        gm = [3, 4, 5, 3][gi % 4]
        add_box_bm(bm_ci, (gx, 2.24, 1.12), (gx + 0.14, 2.44, 1.94), mat_index=gm)
    for lx in (5.80, 7.75, 9.70):
        add_box_bm(bm_ci, (lx - 0.55, 2.95, 2.635), (lx + 0.55, 3.05, 2.658), mat_index=1)
    create_mesh_object(
        "Step7_1F_Clean_Interior", bm_ci,
        [pal["clean_int_wall"], pal["clean_light_tube"], pal["alum_frame"], pal["prop_cream"], pal["prop_blue"], pal["prop_pink"]],
        col, uv_scale=0.5,
    )
    names.append("Step7_1F_Clean_Interior")
    return names


# =============================================================================
# 5. WEST SIDE KUTSUYA (靴屋) + HON BOOKSTORE (本) + SW 283 ENTRANCE DOOR
# =============================================================================
def build_1f_west_shops_and_signs(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[str]:
    names: list[str] = []

    # --- 5A. S08 Kutsuya Signboard (3015x1696 = 1.7777:1 -> 3.200 x 1.800 m, ZERO stretch!) ---
    # Mounted 3 mm West of Gate1B_1F_KutsuyaAwning signboard face (X_out = -4.252)
    _add_sign_quad_x(
        "Step7_Sign_S08_Kutsuya",
        C.X_BAL_W - 0.052,  # -4.255 (-3 mm clear of -4.252!)
        C.Y_KUTSU_END, C.Y_KUTSU_END + 3.200,
        2.750, 4.550,
        facing_west=True, mat=pal["sign_S08_kutsuya"], col=col,
    )
    names.append("Step7_Sign_S08_Kutsuya")

    # Kutsuya Kiosk Window, Lower Showa Wood Wainscoting, & Shallow Shoe Display (Y[-3.256, -0.656], Z[0.900, 2.350])
    ky0, ky1 = C.Y_KUTSU_END + 0.304, C.Y_KUTSU_END + 2.896  # -3.252 .. -0.660
    kx0, kx1 = C.X_W + 0.020, C.X_W + 0.110
    bm_k = bmesh.new()
    # 0=kutsu_wood_trim, 1=glass_store_clear, 2=alum_frame, 3=pet_int_wall, 4=prop_leather, 5=prop_cream, 6=prop_red, 7=hon_light_warm
    # Warm Showa timber paneling under showcase window (Z=0.05..0.896, +6 mm outside West wall!)
    add_box_bm(bm_k, (C.X_W - 0.022, ky0 - 0.08, 0.060), (C.X_W - 0.004, ky1 + 0.08, 0.892), mat_index=0)
    # Showcase window frame (recessed cleanly inside wall)
    ft = 0.040
    add_box_bm(bm_k, (kx0, ky0, 0.904), (kx1, ky1, 0.904 + ft), mat_index=0)
    add_box_bm(bm_k, (kx0, ky0, 2.346 - ft), (kx1, ky1, 2.346), mat_index=0)
    add_box_bm(bm_k, (kx0, ky0, 0.904 + ft + 0.001), (kx1, ky0 + ft, 2.346 - ft - 0.001), mat_index=0)
    add_box_bm(bm_k, (kx0, ky1 - ft, 0.904 + ft + 0.001), (kx1, ky1, 2.346 - ft - 0.001), mat_index=0)
    add_box_bm(bm_k, (kx0, -1.960 - 0.018, 0.904 + ft + 0.001), (kx1, -1.960 + 0.018, 2.346 - ft - 0.001), mat_index=2)
    kxg = 0.5 * (kx0 + kx1)
    add_box_bm(bm_k, (kxg - 0.003, ky0 + ft + 0.002, 0.904 + ft + 0.002), (kxg + 0.003, ky1 - ft - 0.002, 2.346 - ft - 0.002), mat_index=1)
    # Shallow warm shoe kiosk interior (X[-2.85, -1.92], Y[-3.32, -0.58], Z[0.86, 2.52])
    add_box_bm(bm_k, (-2.845, -3.320, 0.860), (-1.920, -0.580, 0.910), mat_index=0)
    add_box_bm(bm_k, (-2.000, -3.320, 0.912), (-1.920, -0.580, 2.500), mat_index=3)
    add_box_bm(bm_k, (-2.845, -3.320, 0.912), (-2.002, -3.260, 2.500), mat_index=3)
    add_box_bm(bm_k, (-2.845, -0.640, 0.912), (-2.002, -0.580, 2.500), mat_index=3)
    add_box_bm(bm_k, (-2.845, -3.320, 2.450), (-1.920, -0.580, 2.510), mat_index=3)
    add_box_bm(bm_k, (-2.55, -2.55, 2.425), (-2.35, -1.35, 2.448), mat_index=7)
    # 2 tiered wooden shoe display shelves + pairs of shoes
    for si, sz in enumerate((1.16, 1.56)):
        add_box_bm(bm_k, (-2.75, -3.12, sz), (-2.12, -0.78, sz + 0.025), mat_index=0)
        for bi in range(6):
            sy = -2.98 + bi * 0.39
            sm = [4, 5, 6, 4, 5, 4][(bi + si) % 6]
            add_box_bm(bm_k, (-2.68, sy, sz + 0.027), (-2.42, sy + 0.11, sz + 0.11), mat_index=sm)
            add_box_bm(bm_k, (-2.68, sy + 0.13, sz + 0.027), (-2.42, sy + 0.24, sz + 0.11), mat_index=sm)
    create_mesh_object(
        "Step7_1F_Kutsuya_Showcase", bm_k,
        [pal["kutsu_wood_trim"], pal["glass_store_clear"], pal["alum_frame"], pal["pet_int_wall"],
         pal["prop_leather"], pal["prop_cream"], pal["prop_red"], pal["hon_light_warm"]],
        col, uv_scale=0.8,
    )
    names.append("Step7_1F_Kutsuya_Showcase")

    # --- 5B. S09 Hon Bookstore Signboard (4561x1228 = 3.7142:1 -> 5.200 x 1.400 m, ZERO stretch!) ---
    # Mounted 3 mm West of adjusted Gate1B_1F_HonBookstoreAwning signboard face (X_out = -4.247)
    _add_sign_quad_x(
        "Step7_Sign_S09_HonBookstore",
        C.X_BAL_W - 0.047,  # -4.250 (-3 mm clear of -4.247!)
        C.Y_HON_END + 0.350, C.Y_KUTSU_END - 0.350,
        2.650, 4.050,
        facing_west=True, mat=pal["sign_S09_hon"], col=col,
    )
    names.append("Step7_Sign_S09_HonBookstore")

    # --- 5C. S10 BOOKS DVD Vertical Blade Sign (653x3429 = 0.1904:1 -> 0.400 x 2.100 m, double-sided, ZERO stretch!) ---
    _add_sign_quad_y(
        "Step7_Sign_S10_BooksDVD_N",
        -4.180, -3.780, C.Y_HON_END - 0.137,  # +3 mm North of -9.596
        1.600, 3.700, facing_north=True, mat=pal["sign_S10_books_dvd"], col=col,
    )
    _add_sign_quad_y(
        "Step7_Sign_S10_BooksDVD_S",
        -4.180, -3.780, C.Y_HON_END - 0.223,  # -3 mm South of -9.676
        1.600, 3.700, facing_north=False, mat=pal["sign_S10_books_dvd"], col=col,
    )
    names.extend(["Step7_Sign_S10_BooksDVD_N", "Step7_Sign_S10_BooksDVD_S"])

    # --- 5D. Hon Bookstore Glazed Storefront + Shallow-Depth Bookshelves (Y[-9.206, -3.806], Z[0.050, 2.500]) ---
    hy0, hy1 = C.Y_HON_END + 0.254, C.Y_KUTSU_END - 0.254  # -9.202 .. -3.810 (W = 5.392 m)
    hz0, hz1 = 0.054, 2.496
    hx0, hx1 = C.X_W + 0.020, C.X_W + 0.110
    bm_h = bmesh.new()
    # 0=alum_frame, 1=glass_store_clear, 2=hon_int_wall, 3=hon_shelf_wood, 4=hon_light_warm,
    # 5=prop_blue, 6=prop_red, 7=prop_yellow, 8=prop_mint, 9=prop_cream, 10=prop_pink
    add_box_bm(bm_h, (hx0, hy0, hz0), (hx1, hy1, hz0 + ft), mat_index=0)
    add_box_bm(bm_h, (hx0, hy0, hz1 - ft), (hx1, hy1, hz1), mat_index=0)
    add_box_bm(bm_h, (hx0, hy0, hz0 + ft + 0.001), (hx1, hy0 + ft, hz1 - ft - 0.001), mat_index=0)
    add_box_bm(bm_h, (hx0, hy1 - ft, hz0 + ft + 0.001), (hx1, hy1, hz1 - ft - 0.001), mat_index=0)
    h_bays = 4
    h_bw = (hy1 - hy0) / h_bays
    for bi in (1, 2, 3):
        my = hy0 + bi * h_bw
        add_box_bm(bm_h, (hx0, my - 0.022, hz0 + ft + 0.001), (hx1, my + 0.022, hz1 - ft - 0.001), mat_index=0)
    add_box_bm(bm_h, (hx0 + 0.004, hy0 + ft + 0.002, 2.060), (hx1 - 0.004, hy1 - ft - 0.002, 2.100), mat_index=0)
    hxg = 0.5 * (hx0 + hx1)
    add_box_bm(bm_h, (hxg - 0.003, hy0 + ft + 0.002, hz0 + ft + 0.002), (hxg + 0.003, hy1 - ft - 0.002, hz1 - ft - 0.002), mat_index=1)

    # Shallow bookstore interior (X[-2.85, -1.65], Y[-9.30, -3.72], Z[0.056, 2.735])
    add_box_bm(bm_h, (-2.845, -9.300, 0.056), (-1.650, -3.720, 0.070), mat_index=3)
    add_box_bm(bm_h, (-1.730, -9.300, 0.072), (-1.650, -3.720, 2.730), mat_index=2)
    add_box_bm(bm_h, (-2.845, -9.300, 0.072), (-1.732, -9.230, 2.730), mat_index=2)
    add_box_bm(bm_h, (-2.845, -3.790, 0.072), (-1.732, -3.720, 2.730), mat_index=2)
    add_box_bm(bm_h, (-2.845, -9.300, 2.660), (-1.650, -3.720, 2.732), mat_index=2)
    for ly in (-8.00, -6.50, -5.00):
        add_box_bm(bm_h, (-2.35, ly - 0.45, 2.635), (-2.22, ly + 0.45, 2.658), mat_index=4)
    # 5-tier wooden bookshelves along back wall + angled front magazine rack with colorful anime books!
    add_box_bm(bm_h, (-2.12, -9.12, 0.072), (-1.74, -3.88, 0.14), mat_index=3)
    for sy_div in (-9.12, -7.81, -6.50, -5.19, -3.91):
        add_box_bm(bm_h, (-2.12, sy_div, 0.142), (-1.74, sy_div + 0.032, 2.15), mat_index=3)
    book_mats = [5, 6, 7, 8, 9, 10]
    rng = random.Random(2837)
    for si, sz in enumerate((0.14, 0.54, 0.94, 1.34, 1.74, 2.12)):
        add_box_bm(bm_h, (-2.12, -9.08, sz), (-1.74, -3.92, sz + 0.025), mat_index=3)
        if si < 5:
            y_cur = -9.04
            while y_cur < -4.02:
                bw = rng.uniform(0.08, 0.17)
                bh = rng.uniform(0.24, 0.33)
                bm_id = book_mats[rng.randrange(len(book_mats))]
                add_box_bm(bm_h, (-2.08, y_cur, sz + 0.027), (-1.80, min(-3.96, y_cur + bw - 0.008), sz + 0.027 + bh), mat_index=bm_id)
                y_cur += bw
    # Low front magazine display counter right inside the glass (Y[-8.80, -4.20])
    add_box_bm(bm_h, (-2.76, -8.80, 0.072), (-2.42, -4.20, 0.88), mat_index=3)
    for mi in range(14):
        my = -8.68 + mi * 0.31
        add_box_bm(bm_h, (-2.74, my, 0.884), (-2.50, my + 0.22, 1.16), mat_index=book_mats[mi % len(book_mats)])
    create_mesh_object(
        "Step7_1F_Hon_ShowcaseAndBooks", bm_h,
        [pal["alum_frame"], pal["glass_store_clear"], pal["hon_int_wall"], pal["hon_shelf_wood"], pal["hon_light_warm"],
         pal["prop_blue"], pal["prop_red"], pal["prop_yellow"], pal["prop_mint"], pal["prop_cream"], pal["prop_pink"]],
        col, uv_scale=0.6,
    )
    names.append("Step7_1F_Hon_ShowcaseAndBooks")

    # --- 5E. S11 Standing Red '本' Lightbox (1696x2528 = 0.6709:1 -> 0.440 x 0.6558 m, ZERO stretch!) ---
    s11_w = 0.440
    s11_h = s11_w / (1696.0 / 2528.0)  # 0.6558 m
    bm_s11 = bmesh.new()
    add_box_bm(bm_s11, (-0.25, -0.14, 0.002), (0.25, 0.14, 0.060), bevel_r=0.004, mat_index=0)
    add_box_bm(bm_s11, (-0.24, -0.075, 0.060), (0.24, 0.075, 0.140 + s11_h + 0.040), bevel_r=0.006, mat_index=0)
    rot_s11 = Matrix.Translation((-3.480, -4.250, 0.000)) @ Matrix.Rotation(math.radians(-10.0), 4, "Z")
    create_mesh_object("Step7_1F_Hon_S11Stand", bm_s11, [pal["stand_steel"]], col, world_loc=(-3.480, -4.250, 0.000), rot_z_deg=-10.0)
    for stag, ly, flip in [("Front", 0.078, True), ("Back", -0.078, False)]:
        z_a, z_b = 0.140, 0.140 + s11_h
        lc = [(s11_w * 0.5, ly, z_a), (-s11_w * 0.5, ly, z_a), (-s11_w * 0.5, ly, z_b), (s11_w * 0.5, ly, z_b)] if flip else \
             [(-s11_w * 0.5, ly, z_a), (s11_w * 0.5, ly, z_a), (s11_w * 0.5, ly, z_b), (-s11_w * 0.5, ly, z_b)]
        add_uv_quad(f"Step7_Sign_S11_HonStand_{stag}", [tuple(rot_s11 @ Vector(p)) for p in lc], [(0, 0), (1, 0), (1, 1), (0, 1)], pal["sign_S11_hon_stand"], col)
        names.append(f"Step7_Sign_S11_HonStand_{stag}")
    names.append("Step7_1F_Hon_S11Stand")

    # --- 5F. S12 Bookstore Chalkboard A-Frame (1536x2752 = 0.5581:1 -> 0.460 x 0.8242 m, ZERO stretch!) ---
    s12_w = 0.460
    s12_h = s12_w / (1536.0 / 2752.0)  # 0.8242 m
    bm_s12 = bmesh.new()
    # Clean slim wooden easel frame standing vertically (slight A-brace behind)
    add_box_bm(bm_s12, (-0.26, -0.025, 0.002), (-0.22, 0.025, 0.990), mat_index=0)
    add_box_bm(bm_s12, (0.22, -0.025, 0.002), (0.26, 0.025, 0.990), mat_index=0)
    add_box_bm(bm_s12, (-0.22, -0.022, 0.110), (0.22, 0.022, 0.145), mat_index=0)
    add_box_bm(bm_s12, (-0.22, -0.022, 0.955), (0.22, 0.022, 0.990), mat_index=0)
    add_box_bm(bm_s12, (-0.23, -0.014, 0.140), (0.23, 0.014, 0.960), mat_index=0)
    # Rear A-leg brace
    add_box_bm(bm_s12, (-0.25, -0.260, 0.002), (-0.22, -0.220, 0.045), mat_index=0)
    add_box_bm(bm_s12, (0.22, -0.260, 0.002), (0.25, -0.220, 0.045), mat_index=0)
    add_cyl_bm(bm_s12, (-0.235, -0.240, 0.025), (-0.235, -0.022, 0.950), 0.014, 0.014, seg=8, mat_index=0)
    add_cyl_bm(bm_s12, (0.235, -0.240, 0.025), (0.235, -0.022, 0.950), 0.014, 0.014, seg=8, mat_index=0)
    rot_s12 = Matrix.Translation((-3.620, -8.450, 0.000)) @ Matrix.Rotation(math.radians(-16.0), 4, "Z")
    create_mesh_object("Step7_1F_Hon_S12ChalkFrame", bm_s12, [pal["chalk_wood"]], col, world_loc=(-3.620, -8.450, 0.000), rot_z_deg=-16.0)
    z12_a = 0.138
    lc12 = [(s12_w * 0.5, 0.028, z12_a), (-s12_w * 0.5, 0.028, z12_a), (-s12_w * 0.5, 0.028, z12_a + s12_h), (s12_w * 0.5, 0.028, z12_a + s12_h)]
    add_uv_quad("Step7_Sign_S12_Chalkboard", [tuple(rot_s12 @ Vector(p)) for p in lc12], [(0, 0), (1, 0), (1, 1), (0, 1)], pal["sign_S12_chalk"], col)
    names.extend(["Step7_1F_Hon_S12ChalkFrame", "Step7_Sign_S12_Chalkboard"])

    # --- 5G. 1F SW Recessed 283 Office Entrance Double Glazed Door (X=-1.853, Y[-12.75, -11.25], Z[0.05, 2.35]) ---
    dy0, dy1 = C.ENTRY283_DOOR_Y[0] + 0.005, C.ENTRY283_DOOR_Y[1] - 0.005
    dz0, dz1 = C.F1_FLOOR + 0.005, 2.345
    dx0, dx1 = C.ENTRY283_RECESS_X + 0.020, C.ENTRY283_RECESS_X + 0.120
    bm_sw = bmesh.new()
    # 0=alum_frame, 1=glass_store_clear, 2=chrome_sconce, 3=pet_light_disk
    add_box_bm(bm_sw, (dx0, dy0, dz0), (dx1, dy1, dz0 + 0.04), mat_index=0)
    add_box_bm(bm_sw, (dx0, dy0, dz1 - 0.05), (dx1, dy1, dz1), mat_index=0)
    add_box_bm(bm_sw, (dx0, dy0, dz0 + 0.041), (dx1, dy0 + 0.05, dz1 - 0.051), mat_index=0)
    add_box_bm(bm_sw, (dx0, dy1 - 0.05, dz0 + 0.041), (dx1, dy1, dz1 - 0.051), mat_index=0)
    dym = 0.5 * (dy0 + dy1)
    add_box_bm(bm_sw, (dx0 + 0.01, dym - 0.016, dz0 + 0.042), (dx1 - 0.01, dym + 0.016, dz1 - 0.052), mat_index=0)
    add_box_bm(bm_sw, (dx0 + 0.01, dy0 + 0.052, dz0 + 0.042), (dx1 - 0.01, dy1 - 0.052, 0.340), mat_index=0)
    add_box_bm(bm_sw, (0.5 * (dx0 + dx1) - 0.003, dy0 + 0.052, 0.342), (0.5 * (dx0 + dx1) + 0.003, dy1 - 0.052, dz1 - 0.052), mat_index=1)
    for hy in (dym - 0.08, dym + 0.08):
        add_cyl_bm(bm_sw, (dx0 - 0.026, hy, 0.90), (dx0 - 0.026, hy, 1.24), 0.011, 0.011, seg=10, mat_index=2)
    # Warm recessed ceiling lamp inside 283 vestibule
    add_box_bm(bm_sw, (-1.15, dym - 0.16, 2.315), (-0.75, dym + 0.16, 2.345), mat_index=3)
    create_mesh_object("Step7_1F_SW283_EntranceDoor", bm_sw, [pal["alum_frame"], pal["glass_store_clear"], pal["chrome_sconce"], pal["pet_light_disk"]], col, uv_scale=1.0)
    names.append("Step7_1F_SW283_EntranceDoor")
    return names


# =============================================================================
# 6. 2F NW CHAMFER TOP TRAILING GREEN IVY CASCADE (STRICTLY BUILDING-ATTACHED!)
# =============================================================================
def _add_ivy_leaf_bm(
    bm: bmesh.types.BMesh,
    center: Vector,
    forward: Vector,
    normal: Vector,
    length: float,
    width: float,
    mat_index: int,
) -> None:
    """Create a 3D gently cupped 5-vertex diamond/ivy leaf blade (zero flat billboard stickers!)."""
    f = forward.normalized()
    n = normal.normalized()
    r = f.cross(n)
    if r.length < 1e-4:
        r = Vector((1.0, 0.0, 0.0))
    r.normalize()
    n = r.cross(f).normalized()

    p_base = center
    p_mid_l = center + f * (length * 0.42) - r * (width * 0.50) + n * (length * 0.08)
    p_mid_r = center + f * (length * 0.42) + r * (width * 0.50) + n * (length * 0.08)
    p_mid_c = center + f * (length * 0.45) - n * (length * 0.04)
    p_tip = center + f * length - n * (length * 0.12)

    vb = bm.verts.new(p_base)
    vl = bm.verts.new(p_mid_l)
    vr = bm.verts.new(p_mid_r)
    vc = bm.verts.new(p_mid_c)
    vt = bm.verts.new(p_tip)
    for tri in [(vb, vc, vl), (vb, vr, vc), (vc, vt, vl), (vc, vr, vt)]:
        face = bm.faces.new(tri)
        face.material_index = mat_index
        face.smooth = True


def build_2f_nw_trailing_ivy(pal: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[str]:
    """Build organic clumped 2F NW chamfer trailing green ivy cascade matching 00018.jpg (Dual BVH = 0!)."""
    names: list[str] = []
    rng = random.Random(28379)
    bm = bmesh.new()
    # 0=ivy_stem, 1=ivy_leaf_sun, 2=ivy_leaf_deep

    # Organic curving vine runner with diagonal drift, dense upper leaf clusters, & tapered wispy tip!
    def add_vine_strand(p_top: Vector, out_dir: Vector, drop_len: float, side_dir: Vector, drift: float = 0.0) -> None:
        pts: list[Vector] = []
        n_seg = max(5, int(drop_len / 0.085))
        p_cur = p_top.copy()
        pts.append(p_cur.copy())
        p_arch = p_top + out_dir * rng.uniform(0.038, 0.068) + side_dir * (drift * 0.15) + Vector((0.0, 0.0, rng.uniform(0.015, 0.045)))
        pts.append(p_arch.copy())
        p_cur = p_arch
        phase = rng.uniform(0.0, math.pi * 2.0)
        for si in range(1, n_seg + 1):
            frac = si / float(n_seg)
            sway = math.sin(frac * math.pi * 1.8 + phase) * 0.055 + drift * (0.85 / n_seg)
            step = Vector((0.0, 0.0, -drop_len / n_seg)) + side_dir * sway + out_dir * rng.uniform(0.002, 0.014)
            p_cur = p_cur + step
            pts.append(p_cur.copy())
        for i in range(len(pts) - 1):
            frac = i / float(len(pts))
            r0 = max(0.003, 0.008 * (1.0 - 0.55 * frac))
            r1 = max(0.0025, 0.008 * (1.0 - 0.55 * ((i + 1) / len(pts))))
            add_cyl_bm(bm, tuple(pts[i]), tuple(pts[i + 1]), r0, r1, seg=5, mat_index=0)
            seg_dir = (pts[i + 1] - pts[i]).normalized()
            n_leaves = 4 if frac < 0.45 else 3
            for li in range(n_leaves):
                t = (li + rng.uniform(0.15, 0.85)) / float(n_leaves)
                pos = pts[i].lerp(pts[i + 1], t)
                side_sgn = -1.0 if ((i + li) % 2 == 0) else 1.0
                l_fwd = (
                    seg_dir * rng.uniform(0.30, 0.75)
                    + side_dir * (side_sgn * rng.uniform(0.45, 0.95))
                    + out_dir * rng.uniform(0.25, 0.75)
                    + Vector((0.0, 0.0, rng.uniform(-0.25, 0.25)))
                ).normalized()
                l_norm = (out_dir * 0.72 + Vector((0.0, 0.0, 0.68))).normalized()
                sz = rng.uniform(0.068, 0.118) * (1.0 - 0.38 * frac)
                mat_id = 1 if (frac < 0.35 or rng.random() < 0.58) else 2
                _add_ivy_leaf_bm(bm, pos + out_dir * rng.uniform(0.006, 0.022), l_fwd, l_norm, sz, sz * 0.82, mat_id)

    # Lush organic mound cluster along coping top ledge (strictly > 4.152 coping -> 0 mm BVH clean!)
    def add_crest_cluster(center: Vector, out_dir: Vector, side_dir: Vector, count: int = 24, spread: float = 0.22, h_max: float = 0.20) -> None:
        for _ in range(count):
            pos = (
                center
                + side_dir * rng.gauss(0.0, spread * 0.52)
                + out_dir * rng.uniform(-0.045, 0.055)
                + Vector((0.0, 0.0, rng.uniform(0.032, max(0.06, h_max))))
            )
            l_fwd = (
                side_dir * rng.uniform(-0.95, 0.95)
                + out_dir * rng.uniform(0.15, 0.95)
                + Vector((0.0, 0.0, rng.uniform(-0.05, 0.65)))
            ).normalized()
            l_norm = (Vector((0.0, 0.0, 0.85)) + out_dir * 0.50).normalized()
            sz = rng.uniform(0.070, 0.125)
            mat_id = 1 if (pos.z > 4.25 or rng.random() < 0.55) else 2
            _add_ivy_leaf_bm(bm, pos, l_fwd, l_norm, sz, sz * 0.84, mat_id)

    # 1. Iconic 00018.jpg Asymmetrical North-West Ivy Cascade (diagonal clump near X=-2.2..-1.6 + lush corner mound at -3.0!)
    out_n = Vector((0.0, 1.0, 0.0))
    side_n = Vector((1.0, 0.0, 0.0))
    for cx, cnt, hm in [
        (-2.98, 28, 0.22), (-2.72, 26, 0.20), (-2.42, 32, 0.24),
        (-2.12, 30, 0.22), (-1.85, 22, 0.17), (-1.62, 14, 0.13),
    ]:
        add_crest_cluster(Vector((cx, 4.960, 4.172)), out_n, side_n, count=cnt, spread=0.20, h_max=hm)
    # Organic diagonal-drifting clustered cascades (NOT uniform vertical bars!)
    for sx, drop, drift in [
        (-2.92, 0.26, -0.06),
        (-2.62, 0.42, +0.16),
        (-2.48, 0.64, +0.24),
        (-2.35, 0.56, +0.18),
        (-2.18, 0.72, +0.28),
        (-2.02, 0.48, +0.12),
        (-1.82, 0.34, +0.20),
    ]:
        add_vine_strand(Vector((sx, 5.025, 4.180)), out_n, drop, side_n, drift=drift)

    # 2. 45-deg NW Chamfer Bushy Crest & Short Drapes (strictly skipping downspout corridor t in [0.40, 0.64]!)
    c2a = Vector((C.F2_CHAMF1[0], C.F2_CHAMF1[1], 4.172))
    c2b = Vector((C.F2_CHAMF2[0], C.F2_CHAMF2[1], 4.172))
    side_ch = (c2b - c2a).normalized()
    out_ch = Vector((-0.7071, 0.7071, 0.0))
    for t, cnt in [(0.08, 24), (0.22, 26), (0.34, 22), (0.70, 22), (0.84, 26), (0.94, 22)]:
        p = c2a.lerp(c2b, t) - out_ch * 0.032
        add_crest_cluster(p, out_ch, side_ch, count=cnt, spread=0.14, h_max=0.21)
    for t, drop, drift in [(0.14, 0.38, 0.10), (0.28, 0.28, -0.08), (0.72, 0.44, 0.14), (0.86, 0.30, -0.06)]:
        p = c2a.lerp(c2b, t) + out_ch * 0.032 + Vector((0.0, 0.0, 0.008))
        add_vine_strand(p, out_ch, drop, side_ch, drift=drift)

    # 3. West NW Top Crest (Y in [3.20, 3.80])
    out_w = Vector((-1.0, 0.0, 0.0))
    side_w = Vector((0.0, -1.0, 0.0))
    for cy in (3.72, 3.46, 3.24):
        add_crest_cluster(Vector((-4.165, cy, 4.172)), out_w, side_w, count=20, spread=0.15, h_max=0.18)
    for sy, drop, drift in [(3.66, 0.32, 0.08), (3.40, 0.24, -0.06)]:
        add_vine_strand(Vector((-4.234, sy, 4.180)), out_w, drop, side_w, drift=drift)

    create_mesh_object("Step7_2F_NW_TrailingIvy", bm, [pal["ivy_stem"], pal["ivy_leaf_sun"], pal["ivy_leaf_deep"]], col, uv_scale=1.0)
    names.append("Step7_2F_NW_TrailingIvy")

    # 4. Clean Soil Bed + Subtle Low Potted Greenery inside 3F West Planter Box (strictly inside hollow trough & above rim!)
    # Gate1B_3F_PlanterBox inner cavity: X[-4.385, -4.247], Y[3.478, 4.232], Z[7.108, 7.520]
    bm_p3 = bmesh.new()
    add_box_bm(bm_p3, (-4.380, 3.484, 7.116), (-4.252, 4.226, 7.420), mat_index=0)
    for cy in (3.62, 3.85, 4.08):
        for _ in range(14):
            pos = Vector((rng.uniform(-4.34, -4.29), cy + rng.uniform(-0.08, 0.08), rng.uniform(7.532, 7.62)))
            lf = Vector((rng.uniform(-0.45, 0.35), rng.uniform(-0.55, 0.55), rng.uniform(0.65, 1.0))).normalized()
            ln = Vector((-0.5, 0.0, 0.85)).normalized()
            sz = rng.uniform(0.050, 0.082)
            _add_ivy_leaf_bm(bm_p3, pos, lf, ln, sz, sz * 0.78, 1 if rng.random() < 0.6 else 2)
    create_mesh_object("Step7_3F_PlanterFoliage", bm_p3, [pal["planter_soil"], pal["ivy_leaf_sun"], pal["ivy_leaf_deep"]], col, uv_scale=1.0)
    names.append("Step7_3F_PlanterFoliage")
    return names


# =============================================================================
# 7. UPGRADED KUTSUYA WAVE SCALLOPED AWNING (SMOOTH SHOWA CURVED VALANCE!)
# =============================================================================
def rebuild_adjusted_gate1b_shop_objects(
    pal: dict[str, bpy.types.Material],
    col_details: bpy.types.Collection,
) -> None:
    """Apply §5.7 exact S02/S09/S10 box updates + smooth Showa wavy valance on Kutsuya awning."""
    from .gate1b_details import _add_sloped_awning_bm

    y_n_cl = C.Y_N + 0.004
    x_w_cl = C.X_W - 0.004

    for old_name in ("Gate1B_1F_DryCleanerFascia", "Gate1B_1F_KutsuyaAwning", "Gate1B_1F_HonBookstoreAwning"):
        o = bpy.data.objects.get(old_name)
        if o is not None:
            bpy.data.objects.remove(o, do_unlink=True)

    # 1. Dry Cleaner Fascia (S02 raised to Z=2.750..3.930, H=1.180 m, dusty-rose side piers!)
    bm_dc = bmesh.new()
    add_box_bm(
        bm_dc,
        (C.CLEAN_FASCIA_X0, C.Y_CLEAN_BELT + 0.012, C.CLEAN_FASCIA_Z0),
        (C.CLEAN_FASCIA_X1, C.CLEAN_FASCIA_Y1, C.CLEAN_FASCIA_Z1),
        bevel_r=0.008,
        mat_index=0,
    )
    add_box_bm(bm_dc, (4.220, y_n_cl, 0.150), (4.456, 3.980, C.CLEAN_FASCIA_Z0 - 0.004), mat_index=1)
    add_box_bm(bm_dc, (11.044, y_n_cl, 0.150), (11.280, 3.980, C.CLEAN_FASCIA_Z0 - 0.004), mat_index=1)
    create_mesh_object(
        "Gate1B_1F_DryCleanerFascia", bm_dc,
        [pal["clean_housing_white"], pal["clean_pink_frame"]], col_details, uv_scale=0.5,
    )

    # 2. Kutsuya Awning (smooth 12-wave scalloped ochre Showa valance + slim S08 backing!)
    bm_kt = bmesh.new()
    x_kt_in = C.X_BAL_W - 0.018
    x_kt_out = C.X_BAL_W - 0.049
    add_box_bm(bm_kt, (x_kt_out, C.Y_KUTSU_END, 2.750), (x_kt_in, C.Y_KUTSU_END + 3.200, 4.550), bevel_r=0.005, mat_index=1)
    # Main sloped deck + side gussets (without blocky scallops)
    y0_k, y1_k = C.Y_KUTSU_END + 0.200, C.Y_KUTSU_END + 3.000
    _add_sloped_awning_bm(
        bm_kt, x_back=-3.480, x_front=-4.200, y0=y0_k, y1=y1_k,
        z_back=2.740, z_front=2.340, thickness=0.042, valance_drop=0.0, scallop_count=0, mat_index=0,
    )
    # Crisp 12-wave Showa semi-circular scalloped valance hanging cleanly from Z=2.296 down to Z=2.176!
    n_waves = 12
    wy_step = (y1_k - y0_k) / n_waves
    z_vtop = 2.296
    drop_base = 0.055
    drop_wave = 0.068
    vx0, vx1 = -4.200, -4.176
    for wi in range(n_waves):
        wa = y0_k + wi * wy_step
        wb = y0_k + (wi + 1) * wy_step
        # Build smooth 6-segment curved arch profile per scallop tooth
        n_sub = 6
        pts_o, pts_i = [], []
        # Top-left -> top-right -> curved bottom right-to-left
        pts_o.append(bm_kt.verts.new((vx0, wa, z_vtop)))
        pts_o.append(bm_kt.verts.new((vx0, wb, z_vtop)))
        pts_i.append(bm_kt.verts.new((vx1, wa, z_vtop)))
        pts_i.append(bm_kt.verts.new((vx1, wb, z_vtop)))
        for si in range(n_sub + 1):
            frac = 1.0 - (si / float(n_sub))
            yy = wa + frac * (wb - wa)
            zz = z_vtop - drop_base - drop_wave * math.sin(frac * math.pi)
            pts_o.append(bm_kt.verts.new((vx0, yy, zz)))
            pts_i.append(bm_kt.verts.new((vx1, yy, zz)))
        bm_kt.faces.new(pts_o).material_index = 0
        bm_kt.faces.new(list(reversed(pts_i))).material_index = 0
        nv = len(pts_o)
        for k in range(nv):
            nk = (k + 1) % nv
            bm_kt.faces.new((pts_o[k], pts_i[k], pts_i[nk], pts_o[nk])).material_index = 0
    for sy in (C.Y_KUTSU_END + 0.350, C.Y_KUTSU_END + 2.850):
        add_box_bm(bm_kt, (-3.480, sy - 0.025, 2.755), (x_w_cl, sy + 0.025, 2.825), mat_index=2)
    create_mesh_object(
        "Gate1B_1F_KutsuyaAwning", bm_kt,
        [pal["kutsu_awning"], pal["dark_bronze"], pal["stand_steel"]], col_details, uv_scale=0.5,
    )

    # 3. Hon Bookstore Awning (S09 extended Z=2.650..4.050, X=-4.247..-4.212; S10 narrowed X=-4.180..-3.780!)
    bm_hn = bmesh.new()
    x_hn_in = C.X_BAL_W - 0.009   # -4.212 (-5 mm clear of 2F coping drip -4.207!)
    x_hn_out = C.X_BAL_W - 0.044  # -4.247
    add_box_bm(bm_hn, (x_hn_out, C.Y_HON_END + 0.350, 2.650), (x_hn_in, C.Y_KUTSU_END - 0.350, 4.050), bevel_r=0.005, mat_index=1)
    _add_sloped_awning_bm(
        bm_hn, x_back=-3.480, x_front=-4.200,
        y0=C.Y_HON_END + 0.200, y1=C.Y_KUTSU_END - 0.200,
        z_back=2.760, z_front=2.420, thickness=0.042, valance_drop=0.085, scallop_count=0, mat_index=0,
    )
    for sy in (C.Y_HON_END + 0.450, -6.500, C.Y_KUTSU_END - 0.450):
        add_box_bm(bm_hn, (-3.480, sy - 0.025, 2.755), (x_w_cl, sy + 0.025, 2.825), mat_index=3)
    # S10 Books/DVD narrowed 0.40 m vertical blade sign + extended brackets to -3.507
    add_box_bm(bm_hn, (-4.180, C.Y_HON_END - 0.220, 1.600), (-3.780, C.Y_HON_END - 0.140, 3.700), bevel_r=0.006, mat_index=2)
    for bz in (3.300, 3.550):
        add_box_bm(bm_hn, (-3.780, C.Y_HON_END - 0.200, bz - 0.020), (C.X_E_OUT - 0.004, C.Y_HON_END - 0.160, bz + 0.020), mat_index=3)
    create_mesh_object(
        "Gate1B_1F_HonBookstoreAwning", bm_hn,
        [pal["hon_awning_blue"], pal["hon_sign_green"], pal["blade_coral"], pal["stand_steel"]], col_details, uv_scale=0.5,
    )


# =============================================================================
# 8. STEP 7.1 SOUTH 2F BALCONY + SOUTH 3F 16:9 STORY BILLBOARD + EAST 3F GRILLE
# =============================================================================
def build_step71_south_and_east_features(
    pal: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[str]:
    from .gate1b_details import _add_pipe_run_bm

    names: list[str] = []

    # 8A. Matching 2F South 65 cm Balcony Slab & 1.10 m Safety Railing (directly below 3F Store South balcony!)
    y_att = C.Y_S - 0.006       # -13.426 (-6 mm clear south of 2F South wall -13.420!)
    y_out = C.Y_S - 0.650       # -14.070 (exact 65 cm match to 3F South balcony!)
    x0, x1 = 7.350, 11.680
    add_box("Step7_South2F_BalcSlab", (x0, y_out, 3.040), (x1, y_att, 3.185), pal["spandrel_grey"], col)
    names.append("Step7_South2F_BalcSlab")

    bm_rs = bmesh.new()
    rx0, rx1 = x0 + 0.050, x1 - 0.050
    ry_out = y_out + 0.050
    ry_in = y_att - 0.032
    z_top, z_mid, z_bot = 4.285, 3.750, 3.265
    u_pts = [(rx0, ry_in), (rx0, ry_out), (rx1, ry_out), (rx1, ry_in)]
    _add_pipe_run_bm(bm_rs, [(p[0], p[1], z_top) for p in u_pts], 0.022, seg=12)
    _add_pipe_run_bm(bm_rs, [(p[0], p[1], z_mid) for p in u_pts], 0.015, seg=10)
    _add_pipe_run_bm(bm_rs, [(p[0], p[1], z_bot) for p in u_pts], 0.015, seg=10)
    for px, py in [(rx0, ry_in), (rx0, ry_out), (8.45, ry_out), (9.50, ry_out), (10.55, ry_out), (rx1, ry_out), (rx1, ry_in)]:
        add_cyl_bm(bm_rs, (px, py, 3.188), (px, py, z_top), 0.018, 0.018, seg=10)
    for bi in range(1, 12):
        bx = rx0 + bi * ((rx1 - rx0) / 12.0)
        if any(abs(bx - px) < 0.10 for px in (8.45, 9.50, 10.55)):
            continue
        add_cyl_bm(bm_rs, (bx, ry_out, z_bot), (bx, ry_out, z_top), 0.009, 0.009, seg=8)
    create_mesh_object("Step7_South2F_BalcRailing", bm_rs, [pal["metal_light"]], col, uv_scale=1.0)
    names.append("Step7_South2F_BalcRailing")

    # 8B. 3F South Left 16:9 Swappable Gameplay Story Billboard (4.55 x 2.56 m, ZERO clash w/ Dance Studio mirror wall!)
    bx0, bx1 = -2.300, 2.250    # W = 4.550 m
    bz0, bz1 = 6.280, 8.840     # H = 2.560 m -> exact 16:9 (1.7773:1)!
    by_back = C.Y_S - 0.006     # -13.426 (-6 mm clear of 3F South wall!)
    by_front = C.Y_S - 0.080    # -13.500 (7.4 cm slim architectural billboard cabinet)
    ft_b = 0.065
    bm_bb = bmesh.new()
    # 0=stand_steel (frame & twin gooseneck spot lamps), 1=alum_frame (backing plate), 2=sconce_opal (lamp lens)
    add_box_bm(bm_bb, (bx0 - ft_b, by_front, bz0 - ft_b), (bx1 + ft_b, by_back, bz0), bevel_r=0.006, mat_index=0)
    add_box_bm(bm_bb, (bx0 - ft_b, by_front, bz1), (bx1 + ft_b, by_back, bz1 + ft_b), bevel_r=0.006, mat_index=0)
    add_box_bm(bm_bb, (bx0 - ft_b, by_front, bz0 + 0.001), (bx0, by_back, bz1 - 0.001), bevel_r=0.006, mat_index=0)
    add_box_bm(bm_bb, (bx1, by_front, bz0 + 0.001), (bx1 + ft_b, by_back, bz1 - 0.001), bevel_r=0.006, mat_index=0)
    add_box_bm(bm_bb, (bx0, by_front + 0.025, bz0), (bx1, by_back, bz1), mat_index=1)
    # Twin top gooseneck billboard spot lamps
    for sx in (-1.05, 1.00):
        add_cyl_bm(bm_bb, (sx, by_back, bz1 + 0.032), (sx, by_front - 0.34, bz1 + 0.08), 0.014, 0.014, seg=10, mat_index=0)
        add_box_bm(bm_bb, (sx - 0.11, by_front - 0.42, bz1 + 0.02), (sx + 0.11, by_front - 0.30, bz1 + 0.11), bevel_r=0.008, mat_index=0)
        add_box_bm(bm_bb, (sx - 0.09, by_front - 0.40, bz1 + 0.012), (sx + 0.09, by_front - 0.32, bz1 + 0.022), mat_index=2)
    create_mesh_object("Step7_South3F_BillboardFrame", bm_bb, [pal["stand_steel"], pal["alum_frame"], pal["sconce_opal"]], col, uv_scale=1.0)
    # Dedicated UV 0..1 swappable gameplay canvas quad facing South (-Y)!
    _add_sign_quad_y(
        "Ext283_South3F_StoryBillboard_Canvas",
        bx0 + 0.004, bx1 - 0.004,
        by_front + 0.018,  # +7 mm in front of backing plate, recessed cleanly inside metal perimeter frame!
        bz0 + 0.004, bz1 - 0.004,
        facing_north=False, mat=pal["billboard_canvas"], col=col,
    )
    names.extend(["Step7_South3F_BillboardFrame", "Ext283_South3F_StoryBillboard_Canvas"])

    # 8C. East 3F Store3F High Window Japanese Security Bar Grille (面格子) + Mini Rain Canopy (小庇)
    # Strictly clear of Store3FSkin (X<=11.871) & Step7_Win_3F_East_Store3F water sill (X<=11.923)!
    gy0, gy1 = C.STORE3F_E_WIN_Y0 - 0.035, C.STORE3F_E_WIN_Y1 + 0.035  # -11.037 .. -10.407
    gz0, gz1 = C.STORE3F_E_WIN_Z0 + 0.012, C.STORE3F_E_WIN_Z1 + 0.015  # 8.067 .. 8.611
    gx_wall = C.X_E + 0.016   # 11.876 (+5 mm clear of Store3FSkin 11.871!)
    gx_bar0 = 11.930          # +7 mm clear outside water sill front (11.923)!
    gx_bar1 = 11.954
    bm_gr = bmesh.new()
    # 0=alum_frame (面格子 vertical bars & horizontal rails), 1=alum_sill (sloped mini rain canopy 小庇)
    # Top & bottom horizontal carrier bars
    add_box_bm(bm_gr, (gx_bar0, gy0, gz0), (gx_bar1, gy1, gz0 + 0.022), mat_index=0)
    add_box_bm(bm_gr, (gx_bar0, gy0, gz1 - 0.022), (gx_bar1, gy1, gz1), mat_index=0)
    # 5 crisp vertical Japanese security bars (面格子)
    n_bars = 5
    for bi in range(n_bars):
        by = (gy0 + 0.045) + bi * ((gy1 - gy0 - 0.090) / (n_bars - 1))
        add_box_bm(bm_gr, (gx_bar0 + 0.004, by - 0.008, gz0 + 0.023), (gx_bar1 - 0.004, by + 0.008, gz1 - 0.023), mat_index=0)
    # 4 slim standoff brackets mounting cleanly outside window opening (at gy0+0.01 & gy1-0.01)
    for sy in (gy0 + 0.012, gy1 - 0.012):
        for sz in (gz0 + 0.011, gz1 - 0.011):
            add_box_bm(bm_gr, (gx_wall, sy - 0.010, sz - 0.010), (gx_bar0 - 0.001, sy + 0.010, sz + 0.010), mat_index=0)
    # Mini sloped aluminum rain canopy (小庇) cleanly above window top (Z=8.630..8.705, projecting 19 cm!)
    hy0, hy1 = gy0 - 0.045, gy1 + 0.045
    vx_in, vx_out = gx_wall, gx_wall + 0.190
    vz_bt, vz_bb = 8.705, 8.675
    vz_ft, vz_fb = 8.655, 8.625
    va = [bm_gr.verts.new((vx_in, hy0, vz_bb)), bm_gr.verts.new((vx_out, hy0, vz_fb)),
          bm_gr.verts.new((vx_out, hy0, vz_ft)), bm_gr.verts.new((vx_in, hy0, vz_bt))]
    vb = [bm_gr.verts.new((vx_in, hy1, vz_bb)), bm_gr.verts.new((vx_out, hy1, vz_fb)),
          bm_gr.verts.new((vx_out, hy1, vz_ft)), bm_gr.verts.new((vx_in, hy1, vz_bt))]
    bm_gr.faces.new(list(reversed(va))).material_index = 1
    bm_gr.faces.new(vb).material_index = 1
    for k in range(4):
        nk = (k + 1) % 4
        bm_gr.faces.new((va[k], vb[k], vb[nk], va[nk])).material_index = 1
    create_mesh_object("Step7_East3F_Store3F_GrilleAndHood", bm_gr, [pal["alum_frame"], pal["alum_sill"]], col, uv_scale=1.0)
    names.append("Step7_East3F_Store3F_GrilleAndHood")
    return names


# =============================================================================
# MASTER STEP 7 DETAIL BUILDER
# =============================================================================
def build_step7_details(
    pal: dict[str, bpy.types.Material],
    col_step7: bpy.types.Collection,
    col_details: bpy.types.Collection,
) -> dict:
    rebuild_adjusted_gate1b_shop_objects(pal, col_details)
    summary = {
        "windows_and_s01": build_all_windows_and_s01(pal, col_step7),
        "pet_shop_1f": build_1f_pet_shop(pal, col_step7),
        "corridor_1f": build_1f_corridor_details(pal, col_step7),
        "dry_cleaner_1f": build_1f_dry_cleaner(pal, col_step7),
        "west_shops_1f": build_1f_west_shops_and_signs(pal, col_step7),
        "nw_ivy_2f": build_2f_nw_trailing_ivy(pal, col_step7),
        "south_east_71": build_step71_south_and_east_features(pal, col_step7),
    }
    return {
        "step7_object_count": sum(len(v) for v in summary.values()),
        "groups": summary,
    }
