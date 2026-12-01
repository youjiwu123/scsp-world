"""Low-level geometry helpers (bmesh based, deterministic, export friendly)."""
import bpy, bmesh, math
from mathutils import Vector, Matrix


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    return sc


def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    return c


def _obj(name, bm, mat, collection):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    collection.objects.link(ob)
    if mat is not None:
        if isinstance(mat, (list, tuple)):
            for m in mat:
                me.materials.append(m)
        else:
            me.materials.append(mat)
    return ob


def uv_world(ob, scale=1.0, layer='UVMap'):
    """Box-project UV0 in world metres (1 UV unit = `scale` metres) -> tiling materials never stretch."""
    me = ob.data
    bm = bmesh.new(); bm.from_mesh(me)
    uvl = bm.loops.layers.uv.get(layer) or bm.loops.layers.uv.new(layer)
    mw = ob.matrix_world
    nm = mw.to_3x3().inverted().transposed()
    for f in bm.faces:
        n = (nm @ f.normal)
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            p = mw @ l.vert.co
            if ax == 2:
                u, v = p.x, p.y
            elif ax == 0:
                u, v = (-p.y if n.x > 0 else p.y), p.z
            else:
                u, v = (p.x if n.y > 0 else -p.x), p.z
            l[uvl].uv = (u / scale, v / scale)
    bm.to_mesh(me); bm.free()


def box(name, p0, p1, mat=None, collection=None, uv_scale=1.0):
    x0, y0, z0 = [min(a, b) for a, b in zip(p0, p1)]
    x1, y1, z1 = [max(a, b) for a, b in zip(p0, p1)]
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = x0 + (v.co.x + 0.5) * (x1 - x0)
        v.co.y = y0 + (v.co.y + 0.5) * (y1 - y0)
        v.co.z = z0 + (v.co.z + 0.5) * (z1 - z0)
    ob = _obj(name, bm, mat, collection or bpy.context.scene.collection)
    uv_world(ob, uv_scale)
    return ob


def prism(name, pts, z0, z1, mat=None, collection=None, uv_scale=1.0):
    """Extrude a CCW 2D polygon [(x,y),...] between z0 and z1."""
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in pts]
    top = [bm.verts.new((x, y, z1)) for x, y in pts]
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = _obj(name, bm, mat, collection or bpy.context.scene.collection)
    uv_world(ob, uv_scale)
    return ob


def cylinder(name, c, r, h, mat=None, collection=None, seg=16, r_top=None, cap=True):
    bm = bmesh.new()
    rt = r if r_top is None else r_top
    bot = [bm.verts.new((c[0] + r * math.cos(2 * math.pi * i / seg), c[1] + r * math.sin(2 * math.pi * i / seg), c[2])) for i in range(seg)]
    top = [bm.verts.new((c[0] + rt * math.cos(2 * math.pi * i / seg), c[1] + rt * math.sin(2 * math.pi * i / seg), c[2] + h)) for i in range(seg)]
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    if cap:
        bm.faces.new(list(reversed(bot))); bm.faces.new(top)
    for f in bm.faces:
        f.smooth = len(f.verts) == 4
    ob = _obj(name, bm, mat, collection or bpy.context.scene.collection)
    uv_world(ob, 1.0)
    return ob


def sphere(name, c, r, mat=None, collection=None, seg=16, ring=8, scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=ring, radius=r)
    for v in bm.verts:
        v.co = Vector((v.co.x * scale[0] + c[0], v.co.y * scale[1] + c[1], v.co.z * scale[2] + c[2]))
    for f in bm.faces:
        f.smooth = True
    ob = _obj(name, bm, mat, collection or bpy.context.scene.collection)
    uv_world(ob, 1.0)
    return ob


def quad(name, corners, mat=None, collection=None, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
    """Single textured quad, corners CCW seen from the front: bl, br, tr, tl."""
    bm = bmesh.new()
    vs = [bm.verts.new(c) for c in corners]
    f = bm.faces.new(vs)
    uvl = bm.loops.layers.uv.new('UVMap')
    for l, t in zip(f.loops, uv):
        l[uvl].uv = t
    return _obj(name, bm, mat, collection or bpy.context.scene.collection)


def vquad(name, a, b, z0, z1, mat=None, collection=None, offset=0.0):
    """Vertical quad from plan point a -> b (front faces the side to the right of a->b... i.e. normal = (b-a) x Z)."""
    a = Vector((a[0], a[1], 0)); b = Vector((b[0], b[1], 0))
    d = (b - a).normalized(); n = d.cross(Vector((0, 0, 1)))
    a += n * offset; b += n * offset
    return quad(name, [(a.x, a.y, z0), (b.x, b.y, z0), (b.x, b.y, z1), (a.x, a.y, z1)], mat, collection)


def cut(ob, cutters, solver='EXACT'):
    """Boolean-difference a list of (p0, p1) boxes or objects out of `ob`, applied."""
    tmp = []
    for c in cutters:
        if isinstance(c, bpy.types.Object):
            tmp.append(c)
        else:
            tmp.append(box('_cutter', c[0], c[1], None, bpy.context.scene.collection))
    if not tmp:
        return ob
    if len(tmp) > 1:
        u = join(tmp, '_cutters')
    else:
        u = tmp[0]
    m = ob.modifiers.new('cut', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = solver; m.object = u
    apply_modifiers(ob)
    bpy.data.objects.remove(u, do_unlink=True)
    uv_world(ob, ob.get('uv_scale', 1.0))
    return ob


def apply_modifiers(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    me.name = old.name
    if old.users == 0:
        bpy.data.meshes.remove(old)


def join(objs, name=None):
    objs = [o for o in objs if o is not None]
    if not objs:
        return None
    base = objs[0]
    if len(objs) > 1:
        ctx = {'active_object': base, 'selected_editable_objects': objs, 'object': base}
        with bpy.context.temp_override(**ctx):
            bpy.ops.object.join()
    if name:
        base.name = name; base.data.name = name
    return base


def bevel(ob, width=0.015, segments=2, limit_angle=40):
    m = ob.modifiers.new('bevel', 'BEVEL')
    m.width = width; m.segments = segments; m.limit_method = 'ANGLE'
    m.angle_limit = math.radians(limit_angle); m.harden_normals = True
    m.use_clamp_overlap = True
    return m


def look_at(ob, target):
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def tag(ob, **kw):
    for k, v in kw.items():
        ob[k] = v
    return ob
