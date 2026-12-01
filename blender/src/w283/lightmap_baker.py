"""Reusable Cycles pure short-range geometric AO + 0-bounce direct area-light shadow baker.

Bakes short-range contact & corner ambient occlusion onto UV1 ('LightmapUV') for broad
architectural walls, floors, ceilings, and core furniture while keeping all props/plants/blinds
present as occluders and preserving clean UV0 PBR materials everywhere. When `area_lights` is
supplied, also runs a 0-bounce Cycles direct ratio pass (occluded / unoccluded) from the room's
real fixed lamps to capture physical area-light penumbrae ('near sharp, far soft') with zero
indirect GI noise.
"""
import math
import os
import shutil
import struct
import tempfile
import time
import zlib
import bpy
import numpy as np
from mathutils import Euler, Vector


def _write_rgb_png(path, rgb_u8):
    """Write lossless 8-bit RGB PNG using stdlib zlib/struct (zero PIL or Blender color-transform quirks)."""
    h, w, _ = rgb_u8.shape
    raw_rows = np.concatenate(
        [np.zeros((h, 1), dtype=np.uint8), np.ascontiguousarray(rgb_u8).reshape((h, w * 3))],
        axis=1,
    ).tobytes()

    def _chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n')
        f.write(_chunk(b'IHDR', ihdr))
        f.write(_chunk(b'IDAT', zlib.compress(raw_rows, level=6)))
        f.write(_chunk(b'IEND', b''))


def _world_aabb(ob):
    if ob.type != 'MESH' or not ob.bound_box:
        p = ob.matrix_world.translation
        return (p.x, p.y, p.z, p.x, p.y, p.z)
    pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    zs = [p.z for p in pts]
    return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))


def _aabb_overlaps(a, b, pad=2.5):
    return (
        a[3] >= b[0] - pad and a[0] <= b[3] + pad and
        a[4] >= b[1] - pad and a[1] <= b[4] + pad and
        a[5] >= b[2] - pad and a[2] <= b[5] + pad
    )


def _setup_cycles_device(scene, samples, use_gpu=True):
    scene.render.engine = 'CYCLES'
    used_gpu = False
    if use_gpu:
        try:
            prefs = bpy.context.preferences.addons['cycles'].preferences
            prefs.compute_device_type = 'HIP'
            prefs.get_devices()
            for dev in prefs.devices:
                if dev.type == 'HIP':
                    dev.use = True
                    used_gpu = True
                else:
                    dev.use = False
        except Exception:
            used_gpu = False
    scene.cycles.device = 'GPU' if used_gpu else 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    scene.cycles.max_bounces = 0
    scene.cycles.diffuse_bounces = 0
    scene.cycles.glossy_bounces = 0
    scene.cycles.transmission_bounces = 0
    return used_gpu


def _prepare_uv1(target_objs, island_margin=0.006, pack_margin=0.006):
    """Ensure every target mesh has UV0 ('UVMap', active_render) and cleanly spaced UV1 ('LightmapUV')."""
    prev_sel = list(bpy.context.selected_objects)
    prev_active = bpy.context.view_layer.objects.active
    valid = []
    vis_restore = []

    for ob in target_objs:
        if ob is None or ob.type != 'MESH' or len(ob.data.polygons) == 0:
            continue
        if ob.data.users > 1:
            ob.data = ob.data.copy()
        vis_restore.append((ob, ob.hide_viewport, ob.hide_get()))
        ob.hide_viewport = False
        ob.hide_set(False)

        uvs = ob.data.uv_layers
        if len(uvs) == 0:
            uvs.new(name='UVMap')
        else:
            uvs[0].name = 'UVMap'
        for extra in list(uvs)[1:]:
            uvs.remove(extra)
        lm_uv = uvs.new(name='LightmapUV')
        uvs[0].active_render = True
        uvs.active = lm_uv
        valid.append(ob)

    if not valid:
        return valid

    try:
        for o in bpy.context.selected_objects:
            o.select_set(False)
        for ob in valid:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = valid[0]
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(
            angle_limit=math.radians(66.0),
            island_margin=island_margin,
            area_weight=0.0,
            correct_aspect=True,
            scale_to_bounds=False,
        )
        bpy.ops.uv.pack_islands(rotate=True, margin=pack_margin, scale=True)
        bpy.ops.object.mode_set(mode='OBJECT')
    finally:
        for ob, hv, hg in vis_restore:
            ob.hide_viewport = hv
            ob.hide_set(hg)
        for o in bpy.context.selected_objects:
            o.select_set(False)
        for o in prev_sel:
            if o.name in bpy.data.objects:
                o.select_set(True)
        bpy.context.view_layer.objects.active = prev_active

    return valid


def _spawn_direct_area_lights(light_specs, room_tag):
    """Create temporary Cycles AREA or SUN lights for 0-bounce soft shadow ratio baking."""
    col_name = f'_TmpDirLights_{room_tag}'
    lcol = bpy.data.collections.get(col_name)
    if lcol is None:
        lcol = bpy.data.collections.new(col_name)
        bpy.context.scene.collection.children.link(lcol)
    created = []
    for sp in light_specs:
        ltype = sp.get('type', 'AREA')
        ld = bpy.data.lights.new(name=f'_tmp_{room_tag}_{sp["name"]}', type=ltype)
        ld.energy = float(sp.get('energy', 3.5 if ltype == 'SUN' else 80.0))
        ld.color = tuple(sp.get('color', (1.0, 1.0, 1.0)))[:3]
        if ltype == 'SUN':
            ld.angle = math.radians(float(sp.get('angle_deg', 24.0)))
        else:
            ld.shape = sp.get('shape', 'RECTANGLE')
            ld.size = float(sp.get('size', 1.0))
            if ld.shape == 'RECTANGLE' and 'size_y' in sp:
                ld.size_y = float(sp['size_y'])
            if 'spread_deg' in sp:
                ld.spread = math.radians(float(sp['spread_deg']))
        lo = bpy.data.objects.new(ld.name, ld)
        lo.location = Vector(sp.get('loc', (0.0, 0.0, 10.0)))
        if 'target' in sp and sp['target'] is not None:
            direction = Vector(sp['target']) - lo.location
            if direction.length > 1e-6:
                lo.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        elif 'direction' in sp and sp['direction'] is not None:
            direction = Vector(sp['direction'])
            if direction.length > 1e-6:
                lo.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        else:
            rx, ry, rz = sp.get('rot_deg', (0.0, 0.0, 0.0))
            lo.rotation_euler = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), 'XYZ')
        lcol.objects.link(lo)
        created.append((lo, ld))
    return lcol, created


def _dilate_rgb(img, valid_mask, iters=12):
    """Extend valid island texel values outward into unbaked gutters to eliminate seam ticks."""
    out = img.copy()
    cur_mask = valid_mask.copy()
    h, w, _ = out.shape
    for _ in range(iters):
        if cur_mask.all():
            break
        pad_img = np.pad(out, ((1, 1), (1, 1), (0, 0)), mode='edge')
        pad_msk = np.pad(cur_mask.astype(np.float32), ((1, 1), (1, 1)), mode='constant', constant_values=0.0)
        acc = np.zeros_like(out)
        wsum = np.zeros((h, w), dtype=np.float32)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            m = pad_msk[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]
            acc += pad_img[1 + dy:1 + dy + h, 1 + dx:1 + dx + w] * m[:, :, None]
            wsum += m
        fill = (~cur_mask) & (wsum > 0)
        if not fill.any():
            break
        out[fill] = acc[fill] / wsum[fill, None]
        cur_mask[fill] = True
    return out


def _denoise_lightmap_oidn(src_img, norm_img, res, raw_arr, max_val=1.0, label='AO'):
    """Run Intel OpenImageDenoise on float32 baked buffer guided by object-space normals."""
    t_dn = time.time()
    tmp_dir = tempfile.mkdtemp(prefix='ao_oidn_')
    tmp_sc = None
    exr_img = None
    try:
        tmp_sc = bpy.data.scenes.new('_TmpOIDN')
        tmp_sc.render.engine = 'CYCLES'
        tmp_sc.cycles.device = 'CPU'
        tmp_sc.cycles.samples = 1
        tmp_sc.render.resolution_x = res
        tmp_sc.render.resolution_y = res
        tmp_sc.render.resolution_percentage = 100
        tmp_sc.render.use_compositing = True
        tmp_sc.view_settings.view_transform = 'Standard'
        tmp_sc.use_nodes = True
        nt = tmp_sc.node_tree
        nt.nodes.clear()

        im_nd = nt.nodes.new('CompositorNodeImage')
        im_nd.image = src_img
        nm_nd = nt.nodes.new('CompositorNodeImage')
        nm_nd.image = norm_img

        dn = nt.nodes.new('CompositorNodeDenoise')
        dn.prefilter = 'ACCURATE'
        if hasattr(dn, 'use_hdr'):
            dn.use_hdr = True

        out = nt.nodes.new('CompositorNodeOutputFile')
        out.base_path = tmp_dir
        out.file_slots[0].path = 'dn_'
        out.format.file_format = 'OPEN_EXR'
        out.format.color_depth = '32'

        nt.links.new(im_nd.outputs['Image'], dn.inputs['Image'])
        if 'Normal' in dn.inputs:
            nt.links.new(nm_nd.outputs['Image'], dn.inputs['Normal'])
        nt.links.new(dn.outputs['Image'], out.inputs[0])

        tmp_sc.frame_set(1)
        bpy.ops.render.render(scene=tmp_sc.name, write_still=False)

        exr_candidates = sorted(f for f in os.listdir(tmp_dir) if f.lower().endswith('.exr'))
        if not exr_candidates:
            raise RuntimeError("OIDN compositor did not produce EXR output")
        exr_path = os.path.join(tmp_dir, exr_candidates[0])
        exr_img = bpy.data.images.load(exr_path)
        exr_img.colorspace_settings.name = 'Non-Color'
        buf = np.empty(res * res * 4, dtype=np.float32)
        exr_img.pixels.foreach_get(buf)
        arr_dn = buf.reshape((res, res, 4))[:, :, :3].copy()
        fill_hi = float(max_val) if max_val is not None else 100.0
        arr_dn = np.nan_to_num(arr_dn, nan=0.0, posinf=fill_hi, neginf=0.0)
        arr_dn = np.maximum(arr_dn, 0.0)
        if max_val is not None:
            arr_dn = np.minimum(arr_dn, float(max_val))
        print(f"[LightmapBaker] OIDN denoised {res}x{res} {label} in {time.time() - t_dn:.2f}s")
        return arr_dn
    except Exception as exc:
        print(f"[LightmapBaker] Warning: OIDN {label} denoise skipped ({exc}); using raw buffer")
        return raw_arr
    finally:
        if exr_img is not None and exr_img.name in bpy.data.images:
            bpy.data.images.remove(exr_img, do_unlink=True)
        if tmp_sc is not None and tmp_sc.name in bpy.data.scenes:
            bpy.data.scenes.remove(tmp_sc, do_unlink=True)
        shutil.rmtree(tmp_dir, ignore_errors=True)


def _bake_with_fallback(sc, img, bake_type, res, samples, margin=12, pass_filter=None, fallback_nan=1.0, clamp_nonneg=True):
    """Run Cycles bake on HIP GPU with clean NaN/empty-output fallback to CPU."""
    kw = dict(type=bake_type, use_clear=True, margin=margin, margin_type='EXTEND')
    if pass_filter is not None:
        kw['pass_filter'] = pass_filter
    if bake_type == 'NORMAL':
        kw['normal_space'] = 'OBJECT'
    used_gpu = _setup_cycles_device(sc, samples=samples, use_gpu=True)
    try:
        bpy.ops.object.bake(**kw)
        chk = np.empty(res * res * 4, dtype=np.float32)
        img.pixels.foreach_get(chk)
        rgb_chk = chk.reshape((-1, 4))[:, :3]
        peak = float(np.max(rgb_chk if clamp_nonneg else np.abs(rgb_chk)))
        if np.isnan(rgb_chk).any() or peak < 1e-5:
            raise RuntimeError(f"GPU {bake_type} bake produced empty or NaN output")
    except Exception as exc:
        print(f"[LightmapBaker] GPU {bake_type} bake warning ({exc}); retrying on CPU...")
        _setup_cycles_device(sc, samples=max(8, samples // 2), use_gpu=False)
        bpy.ops.object.bake(**kw)
    raw_buf = np.empty(res * res * 4, dtype=np.float32)
    img.pixels.foreach_get(raw_buf)
    arr = np.nan_to_num(
        raw_buf.reshape((res, res, 4))[:, :, :3].copy(),
        nan=fallback_nan,
        posinf=fallback_nan,
        neginf=(0.0 if clamp_nonneg else -1e4),
    )
    return (np.maximum(arr, 0.0) if clamp_nonneg else arr), used_gpu


def _assign_temp_mat(objs, mat):
    """Assign a temporary bake material across every existing slot in-place."""
    for ob in objs:
        if len(ob.data.materials) == 0:
            ob.data.materials.append(mat)
        else:
            for si in range(len(ob.data.materials)):
                ob.data.materials[si] = mat


def _set_pass_shadow_vis(glass_objs, shadow_vis_restore, ex_patterns=(), caster_set=None):
    """Configure Cycles visible_shadow per mesh for an isolated 0-bounce lighting pass."""
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        if caster_set is not None and o not in caster_set:
            o.visible_shadow = False
            continue
        is_excl = (
            o in glass_objs
            or o.name.startswith('O2F_Meet_CeilDome_')
            or o.name.startswith('O2F_Meet_Blinds3D_')
            or any(o.name.startswith(pat) for pat in ex_patterns)
        )
        o.visible_shadow = (False if is_excl else bool(shadow_vis_restore.get(o, True)))


def _select_bake_objs(objs):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for ob in objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]


def bake_room_ao(
    room_tag,
    ao_target_objs,
    room_bounds,
    out_png_path,
    ao_map_url,
    ao_intensity=1.0,
    res=2048,
    ao_distance=1.15,
    ao_distance_near=0.16,
    samples=32,
    area_lights=None,
    direct_samples=96,
    direct_shadow_exclude=None,
    direct_receive_objs=None,
    direct_shadow_casters=None,
    window_portal_lights=None,
    window_samples=64,
    window_shadow_exclude=None,
    window_shadow_casters=None,
    window_receive_objs=None,
    ceil_halo_objs=None,
    ceil_halo_lamps=None,
    ao_floor=0.16,
    dir_floor=0.22,
):
    """Bake strictly orthogonal RGB 3-channel UV1 map:
    - R: Dual-scale pure geometric AO (sharp contact crease + wide room corner/cove gradient)
    - G: Overhead indoor lamp soft shadow ratio (plus analytical ceiling dual-lamp halo)
    - B: Pure window portal sky irradiance (room depth gradient, real-time TOD tinted)
    """
    t_start = time.time()
    sc = bpy.context.scene

    valid_targets = _prepare_uv1(ao_target_objs, island_margin=0.006, pack_margin=0.006)
    if not valid_targets:
        print(f"[LightmapBaker] No valid AO target objects for {room_tag}; skipping bake.")
        return {}

    prev_engine = sc.render.engine
    prev_device = sc.cycles.device
    prev_samples = sc.cycles.samples
    prev_adapt = sc.cycles.use_adaptive_sampling
    prev_denoise = sc.cycles.use_denoising
    prev_max_b = sc.cycles.max_bounces
    prev_diff_b = sc.cycles.diffuse_bounces
    prev_gloss_b = sc.cycles.glossy_bounces
    prev_trans_b = sc.cycles.transmission_bounces
    prev_world = sc.world
    prev_bake_target = sc.render.bake.target
    prev_bake_clear = sc.render.bake.use_clear
    prev_bake_margin = sc.render.bake.margin
    prev_bake_mtype = sc.render.bake.margin_type
    prev_bake_s2a = sc.render.bake.use_selected_to_active
    prev_active = bpy.context.view_layer.objects.active
    prev_sel = list(bpy.context.selected_objects)

    hide_restore = {}
    shadow_vis_restore = {}
    glass_objs = set()
    for o in bpy.data.objects:
        hide_restore[o] = o.hide_render
        shadow_vis_restore[o] = o.visible_shadow
        if o.type == 'MESH':
            bb = _world_aabb(o)
            if not _aabb_overlaps(bb, room_bounds, pad=2.5):
                o.hide_render = True
            has_glass = 'glass' in o.name.lower() or any(
                s.material and 'glass' in s.material.name.lower() for s in o.material_slots
            )
            if has_glass:
                glass_objs.add(o)
                o.hide_render = True
                o.visible_shadow = False
        elif o.type == 'LIGHT':
            o.hide_render = True

    ao_img = bpy.data.images.new(f'__ao_{room_tag}', width=res, height=res, alpha=False, float_buffer=True)
    ao_img.colorspace_settings.name = 'Non-Color'
    ao_near_img = bpy.data.images.new(f'__ao_near_{room_tag}', width=res, height=res, alpha=False, float_buffer=True)
    ao_near_img.colorspace_settings.name = 'Non-Color'
    norm_img = bpy.data.images.new(f'__ao_norm_{room_tag}', width=res, height=res, alpha=False, float_buffer=True)
    norm_img.colorspace_settings.name = 'Non-Color'
    occ_img = None
    unocc_img = None
    win_img = None
    pos_img = None
    tmp_dir_mat = None
    tmp_pos_mat = None
    black_world = None
    lcol = None
    temp_lights = []
    win_lcol = None
    win_lights = []

    tmp_ao_mat = bpy.data.materials.new(f'_TmpPureAO_{room_tag}')
    tmp_ao_mat.use_nodes = True
    nt = tmp_ao_mat.node_tree
    nt.nodes.clear()
    ao_nd = nt.nodes.new('ShaderNodeAmbientOcclusion')
    ao_nd.samples = 16
    ao_nd.only_local = False
    ao_nd.inputs['Distance'].default_value = float(ao_distance)
    em_nd = nt.nodes.new('ShaderNodeEmission')
    em_nd.inputs['Strength'].default_value = 1.0
    out_nd = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(ao_nd.outputs['AO'], em_nd.inputs['Color'])
    nt.links.new(em_nd.outputs['Emission'], out_nd.inputs['Surface'])
    bake_nd = nt.nodes.new('ShaderNodeTexImage')
    bake_nd.name = '__tmp_ao_bake_node'
    bake_nd.image = ao_img
    nt.nodes.active = bake_nd
    bake_nd.select = True

    orig_slots = {}
    target_vis_restore = []
    for ob in valid_targets:
        orig_slots[ob] = list(ob.data.materials)
        target_vis_restore.append((ob, ob.hide_viewport, ob.hide_get()))
        ob.hide_viewport = False
        ob.hide_set(False)
        ob.hide_render = False
        if len(ob.data.uv_layers) >= 2:
            ob.data.uv_layers[0].active_render = True
            ob.data.uv_layers.active = ob.data.uv_layers[1]
    _assign_temp_mat(valid_targets, tmp_ao_mat)

    stats = {}
    try:
        sc.render.bake.target = 'IMAGE_TEXTURES'
        sc.render.bake.use_clear = True
        sc.render.bake.use_selected_to_active = False
        sc.render.bake.margin = 12
        sc.render.bake.margin_type = 'EXTEND'

        _select_bake_objs(valid_targets)

        print(f"[LightmapBaker] Baking dual-scale geometric AO ({room_tag}): {len(valid_targets)} meshes @ {res}x{res}, "
              f"far={ao_distance}m + near={ao_distance_near}m, {samples}x16 rays...")
        raw_ao_far, used_gpu = _bake_with_fallback(sc, ao_img, 'EMIT', res, samples=samples, margin=12, fallback_nan=1.0)
        raw_ao_far = np.clip(raw_ao_far, 0.0, 1.0)

        ao_nd.inputs['Distance'].default_value = float(ao_distance_near)
        bake_nd.image = ao_near_img
        raw_ao_near, _ = _bake_with_fallback(sc, ao_near_img, 'EMIT', res, samples=max(20, samples), margin=12, fallback_nan=1.0)
        raw_ao_near = np.clip(raw_ao_near, 0.0, 1.0)

        bake_nd.image = norm_img
        nrgb_arr, _ = _bake_with_fallback(sc, norm_img, 'NORMAL', res, samples=1, margin=12, fallback_nan=0.5)
        n4 = np.ones((res, res, 4), dtype=np.float32)
        valid_mask = (nrgb_arr.max(axis=2) > 0.05) | (raw_ao_far.max(axis=2) > 1e-6)
        n4[:, :, :3] = np.where(valid_mask[:, :, None], nrgb_arr * 2.0 - 1.0, 0.0)
        norm_img.pixels.foreach_set(n4.ravel())

        dn_far = _denoise_lightmap_oidn(ao_img, norm_img, res, raw_ao_far, max_val=1.0, label='AO_Far')
        dn_near = _denoise_lightmap_oidn(ao_near_img, norm_img, res, raw_ao_near, max_val=1.0, label='AO_Near')
        ao_far_lin = np.clip(dn_far.mean(axis=2), 0.0, 1.0)
        ao_near_lin = np.clip(dn_near.mean(axis=2), 0.0, 1.0)
        ao_fl = float(ao_floor)
        # Clean, noise-free dual-scale anime AO (gentle contact anchor + silky corner/cove gradient, zero black mud)
        s_near = 0.56 + 0.44 * np.power(ao_near_lin, 1.05)
        s_far = 0.60 + 0.40 * np.power(ao_far_lin, 0.95)
        s_ao = np.clip(s_near * s_far, ao_fl, 1.0)
        ch_r = s_ao.copy()
        ch_g = np.ones((res, res), dtype=np.float32)
        ch_b = np.zeros((res, res), dtype=np.float32)

        if area_lights or window_portal_lights:
            black_world = bpy.data.worlds.new(f'_TmpBlackWorld_{room_tag}')
            black_world.use_nodes = True
            bw_nt = black_world.node_tree
            bw_bg = next((n for n in bw_nt.nodes if n.type == 'BACKGROUND'), None)
            if bw_bg is not None:
                bw_bg.inputs['Color'].default_value = (0.0, 0.0, 0.0, 1.0)
                bw_bg.inputs['Strength'].default_value = 0.0
            sc.world = black_world

            tmp_dir_mat = bpy.data.materials.new(f'_TmpDirectShadow_{room_tag}')
            tmp_dir_mat.use_nodes = True
            dnt = tmp_dir_mat.node_tree
            dnt.nodes.clear()
            dbsdf = dnt.nodes.new('ShaderNodeBsdfPrincipled')
            dbsdf.inputs['Base Color'].default_value = (1.0, 1.0, 1.0, 1.0)
            dbsdf.inputs['Roughness'].default_value = 1.0
            dbsdf.inputs['Metallic'].default_value = 0.0
            if 'Specular IOR Level' in dbsdf.inputs:
                dbsdf.inputs['Specular IOR Level'].default_value = 0.0
            if 'Emission Strength' in dbsdf.inputs:
                dbsdf.inputs['Emission Strength'].default_value = 0.0
            dout = dnt.nodes.new('ShaderNodeOutputMaterial')
            dnt.links.new(dbsdf.outputs['BSDF'], dout.inputs['Surface'])
            dbake = dnt.nodes.new('ShaderNodeTexImage')
            dbake.name = '__tmp_dir_bake_node'
            dnt.nodes.active = dbake
            dbake.select = True
            _assign_temp_mat(valid_targets, tmp_dir_mat)

            if area_lights:
                occ_img = bpy.data.images.new(f'__occ_{room_tag}', width=res, height=res, alpha=False, float_buffer=True)
                occ_img.colorspace_settings.name = 'Non-Color'
                unocc_img = bpy.data.images.new(f'__unocc_{room_tag}', width=res, height=res, alpha=False, float_buffer=True)
                unocc_img.colorspace_settings.name = 'Non-Color'
                dbake.image = occ_img

                _set_pass_shadow_vis(
                    glass_objs, shadow_vis_restore,
                    tuple(direct_shadow_exclude or ()),
                    set(direct_shadow_casters) if direct_shadow_casters is not None else None,
                )
                lcol, temp_lights = _spawn_direct_area_lights(area_lights, f'{room_tag}_dir')

                dir_recv_set = set(direct_receive_objs) if direct_receive_objs is not None else set(valid_targets)
                dir_targets = [ob for ob in valid_targets if ob in dir_recv_set] or valid_targets
                _select_bake_objs(dir_targets)

                print(f"[LightmapBaker] Pass 1/2 direct occluded ({room_tag}): {len(temp_lights)} dir lights -> "
                      f"{len(dir_targets)} receivers, {direct_samples} spp...")
                raw_occ, _ = _bake_with_fallback(
                    sc, occ_img, 'DIFFUSE', res, samples=direct_samples, margin=6,
                    pass_filter={'DIRECT'}, fallback_nan=0.0,
                )
                denoised_occ = _denoise_lightmap_oidn(occ_img, norm_img, res, raw_occ, max_val=None, label='DirectOcc')

                for o in bpy.data.objects:
                    if o.type == 'MESH':
                        o.visible_shadow = False

                dbake.image = unocc_img
                print(f"[LightmapBaker] Pass 2/2 direct unoccluded ({room_tag}): 32 spp...")
                raw_unocc, _ = _bake_with_fallback(
                    sc, unocc_img, 'DIFFUSE', res, samples=32, margin=6,
                    pass_filter={'DIRECT'}, fallback_nan=0.0,
                )
                denoised_unocc = _denoise_lightmap_oidn(unocc_img, norm_img, res, raw_unocc, max_val=None, label='DirectUnocc')

                for lo, _ in temp_lights:
                    lo.hide_render = True

                occ_l = denoised_occ.mean(axis=2)
                unocc_l = denoised_unocc.mean(axis=2)
                # Strict grazing-angle cutoff (>=0.12) prevents division-amplified Monte Carlo blotches
                fade = np.clip((unocc_l - 0.12) / 0.18, 0.0, 1.0)
                raw_ratio = np.clip(occ_l / np.maximum(unocc_l, 0.12), 0.0, 1.0)
                v_dir = 1.0 - fade * (1.0 - raw_ratio)

                d_fl = float(dir_floor)
                s_dir = np.clip(d_fl + (1.0 - d_fl) * np.power(v_dir, 0.95), d_fl, 1.0)
                ch_g = s_dir.copy()

                vd_nz = v_dir[valid_mask] if valid_mask.any() else v_dir.ravel()
                vd5, vd50 = np.percentile(vd_nz, [5, 50])
                print(f"[LightmapBaker] Overhead lamp ratio v_dir: p5={vd5:.3f} median={vd50:.3f} mean={float(vd_nz.mean()):.3f}")

            if window_portal_lights:
                win_img = bpy.data.images.new(f'__win_{room_tag}', width=res, height=res, alpha=False, float_buffer=True)
                win_img.colorspace_settings.name = 'Non-Color'
                dbake.image = win_img

                _set_pass_shadow_vis(
                    glass_objs, shadow_vis_restore,
                    tuple(window_shadow_exclude or ()),
                    set(window_shadow_casters) if window_shadow_casters is not None else None,
                )
                win_lcol, win_lights = _spawn_direct_area_lights(window_portal_lights, f'{room_tag}_win')

                win_recv_set = set(window_receive_objs) if window_receive_objs is not None else set(valid_targets)
                win_targets = [ob for ob in valid_targets if ob in win_recv_set] or valid_targets
                _select_bake_objs(win_targets)

                print(f"[LightmapBaker] Pass window portal ({room_tag}): {len(win_lights)} portal lights -> "
                      f"{len(win_targets)} receivers, {window_samples} spp...")
                raw_win, _ = _bake_with_fallback(
                    sc, win_img, 'DIFFUSE', res, samples=window_samples, margin=6,
                    pass_filter={'DIRECT'}, fallback_nan=0.0,
                )
                denoised_win = _denoise_lightmap_oidn(win_img, norm_img, res, raw_win, max_val=None, label='WindowPortal')
                for lo, _ in win_lights:
                    lo.hide_render = True

                win_l = np.maximum(denoised_win.mean(axis=2), 0.0)
                nz_w = win_l[valid_mask & (win_l > 0.005)]
                w_scale = max(float(np.percentile(nz_w, 97)) if nz_w.size > 100 else 1.0, 0.10)
                ch_b = np.clip(np.power(win_l / w_scale, 0.85), 0.0, 1.0)
                wb_nz = ch_b[valid_mask] if valid_mask.any() else ch_b.ravel()
                wb50, wb95 = np.percentile(wb_nz, [50, 95])
                print(f"[LightmapBaker] Window portal B stats: p50={wb50:.3f} p95={wb95:.3f} "
                      f"max={float(wb_nz.max()):.3f} (scale={w_scale:.3f})")

        if ceil_halo_objs and ceil_halo_lamps:
            ceil_set = set(ceil_halo_objs)
            ceil_valid = [ob for ob in valid_targets if ob in ceil_set]
            if ceil_valid:
                pos_img = bpy.data.images.new(f'__pos_{room_tag}', width=res, height=res, alpha=False, float_buffer=True)
                pos_img.colorspace_settings.name = 'Non-Color'
                tmp_pos_mat = bpy.data.materials.new(f'_TmpWorldPos_{room_tag}')
                tmp_pos_mat.use_nodes = True
                pnt = tmp_pos_mat.node_tree
                pnt.nodes.clear()
                pgeom = pnt.nodes.new('ShaderNodeNewGeometry')
                pem = pnt.nodes.new('ShaderNodeEmission')
                pem.inputs['Strength'].default_value = 1.0
                pout = pnt.nodes.new('ShaderNodeOutputMaterial')
                pnt.links.new(pgeom.outputs['Position'], pem.inputs['Color'])
                pnt.links.new(pem.outputs['Emission'], pout.inputs['Surface'])
                pbake = pnt.nodes.new('ShaderNodeTexImage')
                pbake.name = '__tmp_pos_bake_node'
                pbake.image = pos_img
                pnt.nodes.active = pbake
                pbake.select = True

                _assign_temp_mat(ceil_valid, tmp_pos_mat)
                _select_bake_objs(ceil_valid)
                pos_arr, _ = _bake_with_fallback(
                    sc, pos_img, 'EMIT', res, samples=1, margin=6,
                    fallback_nan=0.0, clamp_nonneg=False,
                )
                ceil_mask = (np.abs(pos_arr).max(axis=2) > 1e-3) & valid_mask
                halo = np.zeros((res, res), dtype=np.float32)
                for (lx, ly, lz, rad, wt) in ceil_halo_lamps:
                    d2 = (
                        (pos_arr[:, :, 0] - float(lx)) ** 2
                        + (pos_arr[:, :, 1] - float(ly)) ** 2
                        + (pos_arr[:, :, 2] - float(lz)) ** 2
                    )
                    halo = np.maximum(halo, float(wt) * np.exp(-d2 / (float(rad) ** 2)))
                ceil_mod = 0.70 + 0.30 * np.clip(halo, 0.0, 1.0)
                ch_g = np.where(ceil_mask, np.clip(ceil_mod, 0.45, 1.0), ch_g)
                print(f"[LightmapBaker] Analytical ceil halo -> G ({room_tag}): {len(ceil_halo_lamps)} lamps, "
                      f"cov={100.0 * ceil_mask.sum() / (res*res):.1f}%")

        nz_r = ch_r[valid_mask] if valid_mask.any() else ch_r.ravel()
        nz_g = ch_g[valid_mask] if valid_mask.any() else ch_g.ravel()
        r5, r50, r95 = np.percentile(nz_r, [5, 50, 95])
        g5, g50, g95 = np.percentile(nz_g, [5, 50, 95])
        print(f"[LightmapBaker] Final Orthogonal RGB (fill={100.0 * valid_mask.sum() / (res*res):.1f}%): "
              f"R(DualAO) p5={r5:.3f} med={r50:.3f} p95={r95:.3f} | "
              f"G(LampSh) p5={g5:.3f} med={g50:.3f} p95={g95:.3f}")

        ao_rgb = np.stack([ch_r, ch_g, ch_b], axis=2).astype(np.float32)
        base_bg = np.array([1.0, 1.0, 0.0], dtype=np.float32)[None, None, :]
        ao_rgb = np.where(valid_mask[:, :, None], ao_rgb, base_bg)
        ao_rgb = _dilate_rgb(ao_rgb, valid_mask, iters=12)
        ao_rgb = ao_rgb[::-1, :, :]  # flipY for Three.js uv1 (flipY=false)

        os.makedirs(os.path.dirname(out_png_path), exist_ok=True)
        img_u8 = (np.clip(ao_rgb, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)
        _write_rgb_png(out_png_path, img_u8)
        stats = {
            'r_p5': float(r5), 'r_median': float(r50), 'r_mean': float(nz_r.mean()),
            'g_p5': float(g5), 'g_median': float(g50), 'g_mean': float(nz_g.mean()),
        }

        for ob in valid_targets:
            ob['ao_map_url'] = str(ao_map_url)
            ob['ao_intensity'] = float(ao_intensity)
            ob['rt_room_id'] = str(room_tag)
            ob.data['ao_map_url'] = str(ao_map_url)
            ob.data['ao_intensity'] = float(ao_intensity)
            ob.data['rt_room_id'] = str(room_tag)
            ob.data.uv_layers.active_index = 0
            ob.data.uv_layers[0].active_render = True
    finally:
        for ob, mats_list in orig_slots.items():
            if ob and ob.name in bpy.data.objects:
                if len(mats_list) == 0:
                    ob.data.materials.clear()
                else:
                    for si, m_orig in enumerate(mats_list):
                        ob.data.materials[si] = m_orig
        for mat_tmp in (tmp_ao_mat, tmp_dir_mat, tmp_pos_mat):
            if mat_tmp and mat_tmp.name in bpy.data.materials:
                bpy.data.materials.remove(mat_tmp, do_unlink=True)
        for im_tmp in (ao_img, ao_near_img, norm_img, occ_img, unocc_img, win_img, pos_img):
            if im_tmp and im_tmp.name in bpy.data.images:
                bpy.data.images.remove(im_tmp, do_unlink=True)
        for lo, ld in temp_lights + win_lights:
            if lo and lo.name in bpy.data.objects:
                bpy.data.objects.remove(lo, do_unlink=True)
            if ld and ld.name in bpy.data.lights:
                bpy.data.lights.remove(ld, do_unlink=True)
        for c_tmp in (lcol, win_lcol):
            if c_tmp and c_tmp.name in bpy.data.collections:
                bpy.data.collections.remove(c_tmp)
        sc.world = prev_world
        if black_world and black_world.name in bpy.data.worlds:
            bpy.data.worlds.remove(black_world, do_unlink=True)
        for ob, hv, hg in target_vis_restore:
            ob.hide_viewport = hv
            ob.hide_set(hg)
            if len(ob.data.uv_layers) > 0:
                ob.data.uv_layers.active_index = 0
                ob.data.uv_layers[0].active_render = True
        for o, was_hidden in hide_restore.items():
            if o.name in bpy.data.objects:
                o.hide_render = was_hidden
        for o, was_vis_sh in shadow_vis_restore.items():
            if o.name in bpy.data.objects:
                o.visible_shadow = was_vis_sh

        sc.render.engine = prev_engine
        sc.cycles.device = prev_device
        sc.cycles.samples = prev_samples
        sc.cycles.use_adaptive_sampling = prev_adapt
        sc.cycles.use_denoising = prev_denoise
        sc.cycles.max_bounces = prev_max_b
        sc.cycles.diffuse_bounces = prev_diff_b
        sc.cycles.glossy_bounces = prev_gloss_b
        sc.cycles.transmission_bounces = prev_trans_b
        sc.render.bake.target = prev_bake_target
        sc.render.bake.use_clear = prev_bake_clear
        sc.render.bake.margin = prev_bake_margin
        sc.render.bake.margin_type = prev_bake_mtype
        sc.render.bake.use_selected_to_active = prev_bake_s2a

        for o in bpy.context.selected_objects:
            o.select_set(False)
        for o in prev_sel:
            if o.name in bpy.data.objects:
                o.select_set(True)
        bpy.context.view_layer.objects.active = prev_active

    print(f"[LightmapBaker] Done {room_tag} in {time.time() - t_start:.2f}s -> {out_png_path} (targets={len(valid_targets)})")
    return stats
