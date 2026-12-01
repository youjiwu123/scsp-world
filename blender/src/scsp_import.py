"""SCSP scene importer for Blender 4.5.

Reads assets/scsp_scenes/<id>/manifest.json + meshes.bin (planar layout per mesh:
float32 pos[v*3] | normal[v*3] | uv[v*2], non-indexed triangles, Three.js Y-up space)
and builds Blender objects (Z-up). Three (x, y, z) -> Blender (x, -z, y).
"""
import bpy, bmesh, json, os, struct, math
from array import array
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SCENES = os.path.join(ROOT, 'assets', 'scsp_scenes')

_img_cache = {}


def _image(scene_id, tex):
    key = (scene_id, tex)
    if key in _img_cache:
        return _img_cache[key]
    p = os.path.join(SCENES, scene_id, 'assets', tex)
    img = None
    if os.path.exists(p):
        img = bpy.data.images.load(p, check_existing=True)
    _img_cache[key] = img
    return img


def scsp_material(scene_id, m, mode='EMISSION'):
    """mode EMISSION: textures already carry SCSP baked lighting -> shown as-is.
    mode DIFFUSE: treat texture as albedo (for Cycles relight experiments)."""
    name = f"scsp_{scene_id}_{m.get('name','mat')}_{mode}"
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    col = m.get('color', [1, 1, 1, 1])
    img = _image(scene_id, m['tex']) if m.get('tex') else None
    alpha_src = None
    color_src = None
    if img:
        ti = nt.nodes.new('ShaderNodeTexImage')
        ti.image = img
        ti.interpolation = 'Linear'
        mix = nt.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1.0
        nt.links.new(ti.outputs['Color'], mix.inputs['A'])
        mix.inputs['B'].default_value = (col[0], col[1], col[2], 1)
        color_src = mix.outputs['Result']
        alpha_src = ti.outputs['Alpha']
    if mode == 'EMISSION' or m.get('unlit'):
        em = nt.nodes.new('ShaderNodeEmission')
        em.inputs['Strength'].default_value = 1.0
        if color_src:
            nt.links.new(color_src, em.inputs['Color'])
        else:
            em.inputs['Color'].default_value = (col[0], col[1], col[2], 1)
        shader = em
    else:
        bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
        bs.inputs['Roughness'].default_value = 0.8
        if color_src:
            nt.links.new(color_src, bs.inputs['Base Color'])
        else:
            bs.inputs['Base Color'].default_value = (col[0], col[1], col[2], 1)
        shader = bs
    final = shader.outputs[0]
    is_glass = m.get('isGlass')
    if m.get('alphaClip') or m.get('transparent') or is_glass:
        tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        mixs = nt.nodes.new('ShaderNodeMixShader')
        if is_glass:
            mixs.inputs['Fac'].default_value = max(0.15, min(0.6, col[3] if len(col) > 3 else 0.35))
        elif m.get('alphaClip') and alpha_src:
            mth = nt.nodes.new('ShaderNodeMath')
            mth.operation = 'GREATER_THAN'
            mth.inputs[1].default_value = max(0.2, m.get('cutoff') or 0.3)
            nt.links.new(alpha_src, mth.inputs[0])
            nt.links.new(mth.outputs[0], mixs.inputs['Fac'])
        elif alpha_src:
            mm = nt.nodes.new('ShaderNodeMath')
            mm.operation = 'MULTIPLY'
            mm.inputs[1].default_value = col[3] if len(col) > 3 else 1
            nt.links.new(alpha_src, mm.inputs[0])
            nt.links.new(mm.outputs[0], mixs.inputs['Fac'])
        else:
            mixs.inputs['Fac'].default_value = col[3] if len(col) > 3 else 1
        nt.links.new(tr.outputs[0], mixs.inputs[1])
        nt.links.new(final, mixs.inputs[2])
        final = mixs.outputs[0]
        mat.blend_method = 'HASHED' if hasattr(mat, 'blend_method') else None
    nt.links.new(final, out.inputs['Surface'])
    mat.use_backface_culling = not (m.get('doubleSided') or m.get('alphaClip'))
    return mat


def load_manifest(scene_id):
    with open(os.path.join(SCENES, scene_id, 'manifest.json'), encoding='utf-8') as f:
        return json.load(f)


def import_scsp(scene_id, collection=None, matrix=None, skip_fn=None, mode='EMISSION', join=True):
    """Import a SCSP scene. Returns list of created objects.
    matrix: Blender-space Matrix applied to all objects (after Y-up->Z-up conversion).
    skip_fn(item) -> True to skip a manifest mesh (sky domes, backdrops ...)."""
    man = load_manifest(scene_id)
    with open(os.path.join(SCENES, scene_id, 'meshes.bin'), 'rb') as f:
        blob = f.read()
    if collection is None:
        collection = bpy.data.collections.new(f'SCSP_{scene_id}')
        bpy.context.scene.collection.children.link(collection)
    by_mat = {}
    created = []
    for idx, item in enumerate(man['meshes']):
        if skip_fn and skip_fn(item):
            continue
        v = item['vertCount']
        off = item['byteOffset']
        if not v or off + item['byteLength'] > len(blob):
            continue
        pos = array('f'); pos.frombytes(blob[off:off + v * 12])
        nor = array('f'); nor.frombytes(blob[off + v * 12:off + v * 24])
        uv = array('f'); uv.frombytes(blob[off + v * 24:off + v * 32])
        verts = [(pos[i * 3], -pos[i * 3 + 2], pos[i * 3 + 1]) for i in range(v)]
        faces = [(i, i + 1, i + 2) for i in range(0, v - v % 3, 3)]
        me = bpy.data.meshes.new(f"{scene_id}_{idx}_{item.get('meshName','m')}")
        me.from_pydata(verts, [], faces)
        me.validate(clean_customdata=False)
        uvl = me.uv_layers.new(name='UVMap')
        loop_uv = [0.0] * (len(me.loops) * 2)
        for li, loop in enumerate(me.loops):
            vi = loop.vertex_index
            loop_uv[li * 2] = uv[vi * 2]
            loop_uv[li * 2 + 1] = uv[vi * 2 + 1]
        uvl.data.foreach_set('uv', loop_uv)
        # custom normals
        cn = []
        for loop in me.loops:
            vi = loop.vertex_index
            cn.append((nor[vi * 3], -nor[vi * 3 + 2], nor[vi * 3 + 1]))
        try:
            me.normals_split_custom_set(cn)
        except Exception:
            pass
        m = item.get('mat') or {}
        mat = scsp_material(scene_id, m, mode)
        me.materials.append(mat)
        ob = bpy.data.objects.new(me.name, me)
        ob['scsp_group'] = item.get('group', '')
        ob['scsp_name'] = item.get('name', '')
        ob['scsp_glass'] = bool(m.get('isGlass'))
        collection.objects.link(ob)
        created.append(ob)
    if matrix is not None:
        for ob in created:
            ob.matrix_world = matrix @ ob.matrix_world
    return created, man


def blender_from_three(p):
    return Vector((p[0], -p[2], p[1]))
