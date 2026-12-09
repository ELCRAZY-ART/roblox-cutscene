# fxh.py - helper for hand-drawn, layered VFX abilities made in Blender for Roblox.
#
# What it gives you:
#   * brush-stamp sprite drawing (burst, spark, ring, blast, smoke, streak, dot), each in four
#     layers: glow, rim, mid, core. Drawn plain white, tinted later by object colour.
#   * fx(): one effect = an empty + up to four camera-facing planes (the layers)
#   * keyframe helpers for effects (S scale, Rz spin, A alpha, P position, Col colour, flicker)
#   * bone(): pose an R6-style rig in plain "armature axes" (x right, y back, z up)
#   * setup_scene(), build_r6_rig(), ascii_frame() (check a frame without screenshots),
#     bake_r6() (animation -> JSON for Roblox), export_sprites(), serve_folder()
#
# How to load it in the user's Blender: send this whole file as the code of one
# execute_blender_code call. Its last lines register it as the module `fxh`, so every later
# call can start with `import fxh as m`. Tested on Blender 5.1 (slotted actions, EEVEE).
#
# Axes: character stands at the origin facing -Y, Z up, 1 Blender unit = 1 Roblox stud.


import bpy, math, random
import numpy as np
from types import SimpleNamespace
from mathutils import Vector, Matrix, Euler, Quaternion
from bpy_extras import anim_utils

ARM = None
CAM = None
N = 512
ORDER = ('glow', 'rim', 'mid', 'core')
PAL = {'fire': {'glow': (1.0, 0.25, 0.03), 'rim': (0.69, 0.035, 0.004), 'mid': (1.0, 0.26, 0.012), 'core': (1.0, 0.89, 0.45)}, 'hot': {'glow': (1.0, 0.5, 0.1), 'rim': (1.0, 0.21, 0.01), 'mid': (1.0, 0.6, 0.07), 'core': (1.0, 1.0, 0.8)}, 'white': {'glow': (1.0, 0.9, 0.7), 'rim': (1.0, 0.95, 0.8), 'mid': (1.0, 1.0, 0.92), 'core': (1.0, 1.0, 1.0)}, 'smoke': {'glow': (0.2, 0.1, 0.05), 'rim': (0.012, 0.011, 0.013), 'mid': (0.05, 0.047, 0.05), 'core': (0.13, 0.12, 0.12)}, 'scorch': {'glow': (0.0, 0.0, 0.0), 'rim': (0.002, 0.002, 0.003), 'mid': (0.008, 0.006, 0.006), 'core': (0.02, 0.012, 0.01)}}

# ---------------- animation helpers ----------------
def fcurves(idb):
    ad = getattr(idb, 'animation_data', None)
    if not ad or not ad.action:
        return []
    cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    return list(cb.fcurves) if cb else []

_EASE = {'IN': 'EASE_IN', 'OUT': 'EASE_OUT', 'INOUT': 'EASE_IN_OUT'}
def _apply(kp, it):
    if '_' in it:
        a, b = it.split('_')
        kp.interpolation = a
        kp.easing = _EASE[b]
    else:
        kp.interpolation = it

def _post(owner_id, data_path, index, table):
    if not table:
        return
    for fc in fcurves(owner_id):
        if fc.data_path == data_path and (index < 0 or fc.array_index == index):
            for kp in fc.keyframe_points:
                it = table.get(round(kp.co[0]))
                if it:
                    _apply(kp, it)
            fc.update()

def keys(idb, path, seq, index=-1, default=None):
    table = {}
    for item in seq:
        f, v = item[0], item[1]
        if index >= 0:
            getattr(idb, path)[index] = v
        else:
            setattr(idb, path, v)
        idb.keyframe_insert(path, index=index, frame=f)
        it = item[2] if len(item) > 2 else default
        if it:
            table[f] = it
    _post(idb, path, index, table)

_lastq = {}
def bone(name, f, rot=None, aim=None, twist=0.0, loc=None, scale=None, interp=None):
    pb = ARM.pose.bones[name]
    R = pb.bone.matrix_local.to_3x3()
    Ri = R.inverted()
    D = None
    if aim is not None:
        D = Vector((0, 0, -1)).rotation_difference(Vector(aim).normalized()).to_matrix()
        if twist:
            D = D @ Matrix.Rotation(math.radians(twist), 3, 'Z')
    elif rot is not None:
        D = Euler([math.radians(a) for a in rot], 'XYZ').to_matrix()
    done = []
    if D is not None:
        q = (Ri @ D @ R).to_quaternion()
        p = _lastq.get(name)
        if p is not None and p.dot(q) < 0:
            q.negate()
        _lastq[name] = q.copy()
        pb.rotation_quaternion = q
        pb.keyframe_insert('rotation_quaternion', frame=f)
        done.append('rotation_quaternion')
    if loc is not None:
        pb.location = Ri @ Vector(loc)
        pb.keyframe_insert('location', frame=f)
        done.append('location')
    if scale is not None:
        pb.scale = (scale, scale, scale) if isinstance(scale, (int, float)) else scale
        pb.keyframe_insert('scale', frame=f)
        done.append('scale')
    if interp:
        for prop in done:
            _post(ARM, pb.path_from_id(prop), -1, {f: interp})

# ---------------- sprite drawing (brush stamps) ----------------
def _stamp(buf, cx, cy, r, mode):
    px = (cx + 1) * 0.5 * N; py = (cy + 1) * 0.5 * N; pr = r * 0.5 * N
    Rr = pr + 2
    x0 = max(int(px - Rr), 0); x1 = min(int(px + Rr) + 1, N)
    y0 = max(int(py - Rr), 0); y1 = min(int(py + Rr) + 1, N)
    if x0 >= x1 or y0 >= y1:
        return
    ys, xs = np.ogrid[y0:y1, x0:x1]
    d = np.sqrt((xs + 0.5 - px) ** 2 + (ys + 0.5 - py) ** 2)
    if mode == 'hard':
        a = np.clip((pr - d) / 1.5 + 0.5, 0, 1)
    else:
        a = np.clip(1 - d / max(pr, 1e-3), 0, 1) ** 2
    np.maximum(buf[y0:y1, x0:x1], a, out=buf[y0:y1, x0:x1])

def _width(prof, t, W):
    if prof == 'flick':
        return W * min(t / 0.18, 1) ** 0.5 * min((1 - t) / 0.82, 1) ** 0.85
    if prof == 'spike':
        return W * (1 - t) ** 0.75
    if prof == 'both':
        return W * math.sin(math.pi * t) ** 0.7
    return W

def _stroke(buf, p0, c, p1, W, prof, mode, wmul=1.0, grow=0.0):
    p0 = np.array(p0, float); c = np.array(c, float); p1 = np.array(p1, float)
    L = np.hypot(*(c - p0)) + np.hypot(*(p1 - c))
    steps = max(int(L * N / 2 / 1.5), 8)
    for i in range(steps + 1):
        t = i / steps
        p = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * c + t * t * p1
        r = _width(prof, t, W) * wmul + grow
        if r < 0.003:
            continue
        _stamp(buf, p[0], p[1], r, mode)

def S_(p0, p1, W, bend=0.0, prof='flick'):
    p0 = np.array(p0, float); p1 = np.array(p1, float)
    d = p1 - p0; L = max(np.hypot(*d), 1e-6); n = np.array([-d[1], d[0]]) / L
    return ('q', p0, (p0 + p1) / 2 + n * bend * L, p1, W, prof)

def D_(cx, cy, r):
    return ('d', np.array([cx, cy], float), r)

LAYER_SCALE = {'rim': (1.0, 1.0), 'mid': (0.84, 0.66), 'core': (0.60, 0.40), 'glow': (1.0, 1.0)}
LAYER_THIN  = {'rim': (1.0, 1.0), 'mid': (0.86, 0.60), 'core': (0.66, 0.28), 'glow': (1.0, 1.0)}

def bake(prims, layer, style='scale', offset=(0.0, 0.0)):
    buf = np.zeros((N, N), np.float32)
    mode = 'glow' if layer == 'glow' else 'hard'
    k, wk = (LAYER_SCALE if style == 'scale' else LAYER_THIN)[layer]
    off = np.array(offset) * (1 - k) / 0.4 if layer != 'glow' else np.zeros(2)
    for pr in prims:
        if pr[0] == 'd':
            _, c, r = pr
            if style == 'scale':
                c2, r2 = c * k + off, r * k
            else:
                c2, r2 = c, r * wk
            if layer == 'glow':
                r2 = r2 * 1.9 + 0.08
            _stamp(buf, c2[0], c2[1], r2, mode)
        else:
            _, p0, c, p1, W, prof = pr
            if style == 'scale':
                q0, qc, q1 = p0 * k + off, c * k + off, p1 * k + off
            else:
                m = (p0 + p1) / 2
                q0, qc, q1 = m + (p0 - m) * k, m + (c - m) * k, m + (p1 - m) * k
            if layer == 'glow':
                _stroke(buf, q0, qc, q1, W, prof, mode, wmul=2.6, grow=0.06)
            else:
                _stroke(buf, q0, qc, q1, W, prof, mode, wmul=wk)
    return buf

def shape_burst(seed=1, n=13, thin=False):
    rng = random.Random(seed); P = [D_(0, 0, 0.08 if thin else 0.2)]
    longs = set(rng.sample(range(n), 4))
    for i in range(n):
        a = (i + rng.uniform(-0.3, 0.3)) / n * math.tau
        ln = rng.uniform(0.68, 0.8) if i in longs else rng.uniform(0.34, 0.55)
        W = rng.uniform(0.028, 0.045) if thin else rng.uniform(0.06, 0.11)
        d = np.array([math.cos(a), math.sin(a)])
        P.append(S_(d * 0.04, d * ln, W, rng.uniform(-0.15, 0.15) if thin else rng.uniform(-0.07, 0.07), 'spike'))
    return P

def shape_ring(seed=2, Rr=0.70):
    rng = random.Random(seed); P = []; a = rng.uniform(0, 1)
    while a < math.tau + 0.5:
        span = math.radians(rng.uniform(28, 58))
        a0, a1 = a, a + span; am = (a0 + a1) / 2
        rr = Rr + rng.uniform(-0.02, 0.02)
        p0 = (rr * math.cos(a0), rr * math.sin(a0)); p1 = (rr * math.cos(a1), rr * math.sin(a1))
        rc = rr / math.cos(span / 2)
        P.append(('q', np.array(p0), np.array((rc * math.cos(am), rc * math.sin(am))), np.array(p1), rng.uniform(0.035, 0.06), 'both'))
        a = a1 - math.radians(rng.uniform(-8, 6))
    for i in range(7):
        t = rng.uniform(0, math.tau); d = np.array([math.cos(t), math.sin(t)])
        P.append(S_(d * (Rr + 0.01), d * (Rr + rng.uniform(0.08, 0.15)), 0.028, 0.0, 'spike'))
    return P

def shape_blast(seed=3):
    rng = random.Random(seed); P = [D_(0, 0, 0.40)]
    for i in range(9):
        a = (i + rng.uniform(-0.25, 0.25)) / 9 * math.tau; rr = rng.uniform(0.28, 0.36)
        P.append(D_(rr * math.cos(a), rr * math.sin(a), rng.uniform(0.19, 0.28)))
    for i in range(11):
        a = (i + rng.uniform(-0.3, 0.3)) / 11 * math.tau; d = np.array([math.cos(a), math.sin(a)])
        P.append(S_(d * 0.42, d * rng.uniform(0.6, 0.78), rng.uniform(0.07, 0.10), rng.uniform(-0.06, 0.06), 'spike'))
    return P

def shape_smoke(seed=4):
    rng = random.Random(seed); P = [D_(0, 0, 0.36)]
    for i in range(7):
        a = (i + rng.uniform(-0.3, 0.3)) / 7 * math.tau; rr = rng.uniform(0.24, 0.32)
        P.append(D_(rr * math.cos(a), rr * math.sin(a), rng.uniform(0.2, 0.3)))
    for i in range(3):
        a = rng.uniform(0, math.tau); d = np.array([math.cos(a), math.sin(a)]); t = np.array([-d[1], d[0]])
        P.append(S_(d * 0.52 - t * 0.14, d * 0.56 + t * 0.14, 0.055, 0.35, 'both'))
    return P

def shape_streak():
    return [S_((-0.85, 0), (0.85, 0), 0.12, 0.0, 'flick')]

def shape_dot():
    return [D_(0, 0, 0.5)]

SPRITES = {
    'burst':  (lambda: shape_burst(11, 13, False), 'scale', (0, 0)),
    'spark':  (lambda: shape_burst(23, 9, True), 'scale', (0, 0)),
    'ring':   (lambda: shape_ring(5), 'thin', (0, 0)),
    'blast':  (lambda: shape_blast(7), 'scale', (0, 0)),
    'smoke':  (lambda: shape_smoke(9), 'scale', (-0.05, 0.06)),
    'streak': (lambda: shape_streak(), 'thin', (0, 0)),
    'dot':    (lambda: shape_dot(), 'scale', (0, 0)),
}

def make_sprites():
    for sp, (fn, style, off) in SPRITES.items():
        prims = fn()
        for ly in ORDER:
            a = bake(prims, ly, style, off)
            name = 'FX_%s_%s' % (sp, ly)
            img = bpy.data.images.get(name)
            if img is None:
                img = bpy.data.images.new(name, N, N, alpha=True)
            px = np.ones((N, N, 4), np.float32); px[..., 3] = a
            img.pixels.foreach_set(px.ravel())
            img.alpha_mode = 'STRAIGHT'
            img.update(); img.pack()

def sprite_material(sp, ly):
    name = 'FXM_%s_%s' % (sp, ly)
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    try:
        mat.use_nodes = True
    except Exception:
        pass
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (600, 0)
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images['FX_%s_%s' % (sp, ly)]; tex.extension = 'CLIP'; tex.location = (-500, 0)
    oi = nt.nodes.new('ShaderNodeObjectInfo'); oi.location = (-500, -350)
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.location = (-150, 0)
    nt.links.new(tex.outputs['Alpha'], mul.inputs[0]); nt.links.new(oi.outputs['Alpha'], mul.inputs[1])
    em = nt.nodes.new('ShaderNodeEmission'); em.location = (100, -200)
    nt.links.new(oi.outputs['Color'], em.inputs['Color'])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); tr.location = (100, 100)
    if ly == 'glow':
        m2 = nt.nodes.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; m2.inputs[1].default_value = 0.85; m2.location = (-50, -200)
        nt.links.new(mul.outputs[0], m2.inputs[0]); nt.links.new(m2.outputs[0], em.inputs['Strength'])
        add = nt.nodes.new('ShaderNodeAddShader'); add.location = (350, 0)
        nt.links.new(tr.outputs[0], add.inputs[0]); nt.links.new(em.outputs[0], add.inputs[1])
        nt.links.new(add.outputs[0], out.inputs['Surface'])
    else:
        mix = nt.nodes.new('ShaderNodeMixShader'); mix.location = (350, 0)
        nt.links.new(mul.outputs[0], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs['Surface'])
    mat.surface_render_method = 'BLENDED'
    mat.use_backface_culling = False
    return mat

def plane_mesh(sp, ly):
    name = 'FXP_%s_%s' % (sp, ly)
    me = bpy.data.meshes.get(name)
    if me:
        return me
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name='UVMap')
    for i, co in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = co
    me.materials.append(sprite_material(sp, ly))
    me.update()
    return me

def fx_collection():
    c = bpy.data.collections.get('FX')
    if c is None:
        c = bpy.data.collections.new('FX'); bpy.context.scene.collection.children.link(c)
    return c

def fx(name, sprite, loc=(0, 0, 0), flat=False, pal='fire', layers=ORDER, follow=None):
    col = fx_collection()
    root = bpy.data.objects.new('FX_' + name, None); root.empty_display_size = 0.2; col.objects.link(root)
    root.location = loc
    root.rotation_euler = (0, 0, 0) if flat else CAM.rotation_euler.copy()
    if follow is not None:
        c = root.constraints.new('COPY_LOCATION'); c.target = follow; c.use_offset = True
    piv = bpy.data.objects.new('FX_' + name + '_piv', None); piv.empty_display_size = 0.1; col.objects.link(piv)
    piv.parent = root; piv.scale = (0, 0, 0)
    L = {}
    for i, ly in enumerate(ORDER):
        if ly not in layers:
            continue
        o = bpy.data.objects.new('FX_%s_%s' % (name, ly), plane_mesh(sprite, ly)); col.objects.link(o)
        o.parent = piv; o.location = (0, 0, 0.03 * i)
        o.color = (*PAL[pal][ly], 0.0)
        o.visible_shadow = False
        L[ly] = o
    return SimpleNamespace(root=root, piv=piv, L=L, name=name)

def S(e, seq, default=None):
    seq2 = []
    for it in seq:
        v = it[1]
        v = (v, v, v) if isinstance(v, (int, float)) else v
        seq2.append((it[0], v) + tuple(it[2:]))
    keys(e.piv, 'scale', seq2, default=default)

def Rz(e, seq, default=None):
    keys(e.piv, 'rotation_euler', [(it[0], math.radians(it[1])) + tuple(it[2:]) for it in seq], index=2, default=default)

def A(e, seq, layers=None, default='LINEAR'):
    for ly, o in e.L.items():
        if layers is None or ly in layers:
            keys(o, 'color', seq, index=3, default=default)

def P(e, seq, default=None):
    keys(e.root, 'location', seq, default=default)

def Col(e, ly, seq, default='LINEAR'):
    o = e.L[ly]
    for ch in range(3):
        keys(o, 'color', [(it[0], it[1][ch]) + tuple(it[2:]) for it in seq], index=ch, default=default)

def flicker(e, f0, f1, step=2, seed=0):
    rng = random.Random(seed)
    Rz(e, [(f, rng.uniform(0, 360), 'CONSTANT') for f in range(f0, f1 + 1, step)])

# ---------------- scene, R6 rig, checks, export ----------------
import os, sys, json

# rest centres of the R6 parts (Blender axes). Torso 2x2x1, limbs 1x2x1, head 1.2 cube.
REST = {'Torso': (0, 0, 3), 'Head': (0, 0, 4.6), 'Right Arm': (-1.5, 0, 3), 'Left Arm': (1.5, 0, 3),
        'Right Leg': (-0.5, 0, 1), 'Left Leg': (0.5, 0, 1)}
CAM_BASE = Vector((-8.5, -21, 6.2))   # camera on the side of the character's right arm
CAM_TARGET = Vector((0, 0, 3.7))
HTTPD = None

def _coll(name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c

def _pmat(name, rgb, rough=0.6):
    mt = bpy.data.materials.get(name)
    if mt:
        return mt
    mt = bpy.data.materials.new(name)
    try:
        mt.use_nodes = True
    except Exception:
        pass
    b = mt.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    return mt

def set_camera(loc=None, target=None):
    """Create (or reuse) the scene camera and aim it. Billboards copy its rotation, so call
    this before building effects, and rebuild the effects if the camera moves."""
    global CAM, CAM_BASE, CAM_TARGET
    sc = bpy.context.scene
    if loc is not None: CAM_BASE = Vector(loc)
    if target is not None: CAM_TARGET = Vector(target)
    cam = sc.camera
    if cam is None:
        cd = bpy.data.cameras.new('Camera'); cam = bpy.data.objects.new('Camera', cd)
        _coll('Environment').objects.link(cam); sc.camera = cam
    if cam.animation_data: cam.animation_data_clear()
    cam.location = CAM_BASE
    cam.rotation_euler = (CAM_TARGET - CAM_BASE).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 35
    CAM = cam
    bpy.context.view_layer.update()
    return cam

def setup_scene(fps=30, frame_end=125, res=(1280, 720)):
    """Dark baseplate stage, sun, camera, EEVEE with the Standard view transform (so sprite
    colours come out as given). Adds things; never deletes what is already in the file."""
    sc = bpy.context.scene
    sc.render.fps = fps; sc.frame_start = 1; sc.frame_end = frame_end
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.engine = 'BLENDER_EEVEE'
    sc.view_settings.view_transform = 'Standard'
    w = sc.world or bpy.data.worlds.new('World'); sc.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    bg = w.node_tree.nodes.get('Background')
    if bg:
        bg.inputs[0].default_value = (0.02, 0.03, 0.05, 1); bg.inputs[1].default_value = 1.0
    env = _coll('Environment')
    if 'Ground' not in bpy.data.objects:
        gm = bpy.data.meshes.new('Ground')
        gm.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)])
        uv = gm.uv_layers.new(name='UVMap')
        for i, co in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]): uv.data[i].uv = co
        ground = bpy.data.objects.new('Ground', gm); env.objects.link(ground)
        gmat = _pmat('Baseplate', (0.065, 0.07, 0.09), 0.85)
        nt = gmat.node_tree; ch = nt.nodes.new('ShaderNodeTexChecker'); ch.inputs['Scale'].default_value = 30
        ch.inputs['Color1'].default_value = (0.055, 0.06, 0.075, 1); ch.inputs['Color2'].default_value = (0.075, 0.08, 0.10, 1)
        nt.links.new(ch.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color'])
        gm.materials.append(gmat)
    if 'Sun' not in bpy.data.objects:
        ld = bpy.data.lights.new('Sun', 'SUN'); ld.energy = 2.2
        lt = bpy.data.objects.new('Sun', ld); env.objects.link(lt); lt.location = (5, -5, 12)
        lt.rotation_euler = (math.radians(48), 0, math.radians(35))
    set_camera()
    return sc

def _bone_parent(ob, bname):
    ob.parent = ARM; ob.parent_type = 'BONE'; ob.parent_bone = bname
    b = ARM.data.bones[bname]
    ob.matrix_parent_inverse = (ARM.matrix_world @ b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()

def anchor(name, pos, bname):
    """Empty that rides on a bone. Effects follow it with fx(..., follow=anchor)."""
    e = bpy.data.objects.get(name)
    if e is None:
        e = bpy.data.objects.new(name, None); e.empty_display_size = 0.02; _coll('Character').objects.link(e)
    e.location = pos
    _bone_parent(e, bname)
    return e

def toward_camera(point, dist):
    """A point `dist` in front of `point`, toward the camera. Billboards placed inside the
    body get cut by it, so chest effects sit about 1.5 units toward the camera."""
    p = Vector(point)
    return p + (CAM.location - p).normalized() * dist

def build_r6_rig():
    """Grey blocky R6-style dummy: armature 'R6Rig' with Roblox R6 part names, every bone
    pointing +Z with roll 0 so bone() can take rotations in plain armature axes."""
    global ARM
    import bmesh
    existing = bpy.data.objects.get('R6Rig')
    if existing is not None:
        ARM = existing
        return ARM
    ccol = _coll('Character')
    for o in bpy.context.selected_objects: o.select_set(False)
    ad = bpy.data.armatures.new('R6Rig'); arm = bpy.data.objects.new('R6Rig', ad); ccol.objects.link(arm)
    bpy.context.view_layer.objects.active = arm; arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bones = [('HumanoidRootPart', (0, 0, 0), None), ('Torso', (0, 0, 2), 'HumanoidRootPart'), ('Head', (0, 0, 4), 'Torso'),
             ('Right Arm', (-1.5, 0, 3.5), 'Torso'), ('Left Arm', (1.5, 0, 3.5), 'Torso'),
             ('Right Leg', (-0.5, 0, 2), 'HumanoidRootPart'), ('Left Leg', (0.5, 0, 2), 'HumanoidRootPart')]
    for name, head, parent in bones:
        eb = ad.edit_bones.new(name); eb.head = head; eb.tail = Vector(head) + Vector((0, 0, 0.5)); eb.roll = 0
        if parent: eb.parent = ad.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    ad.display_type = 'STICK'
    ARM = arm
    for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
    body = _pmat('Body_Grey', (0.60, 0.61, 0.60)); torso = _pmat('Torso_Grey', (0.42, 0.43, 0.45)); face = _pmat('Face_Dark', (0.03, 0.03, 0.03))

    def box(name, center, size, mat, bname, extra=None):
        me = bpy.data.meshes.new(name); bm = bmesh.new()
        def add(c, s):
            r = bmesh.ops.create_cube(bm, size=1.0)
            for v in r['verts']:
                v.co = Vector((v.co.x * s[0] + c[0], v.co.y * s[1] + c[1], v.co.z * s[2] + c[2]))
        add((0, 0, 0), size)
        for c, s in (extra or []): add(c, s)
        bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(name, me); ccol.objects.link(ob); ob.location = center; me.materials.append(mat)
        _bone_parent(ob, bname)
        return ob

    box('Torso', REST['Torso'], (2, 1, 2), torso, 'Torso')
    box('Head', REST['Head'], (1.2, 1.2, 1.2), body, 'Head')
    box('Face', (0.25, -0.61, 4.63), (0.14, 0.02, 0.26), face, 'Head',
        extra=[((-0.5, 0, 0.12), (0.14, 0.02, 0.26)), ((-0.25, 0, -0.3), (0.5, 0.02, 0.08))])
    box('Right Arm', REST['Right Arm'], (1, 1, 2), body, 'Right Arm')
    box('Left Arm', REST['Left Arm'], (1, 1, 2), body, 'Left Arm')
    box('Right Leg', REST['Right Leg'], (1, 1, 2), body, 'Right Leg')
    box('Left Leg', REST['Left Leg'], (1, 1, 2), body, 'Left Leg')
    if CAM is not None:
        anchor('Anchor_Chest', toward_camera((0, 0, 3.05), 1.5), 'Torso')
        anchor('Anchor_FistR', toward_camera((-1.5, 0, 2.0), 0.9), 'Right Arm')
    bpy.context.view_layer.update()
    return arm

def clear_character_animation():
    """Reset the rig to rest and drop its keys, before re-keying a pose list."""
    if ARM.animation_data: ARM.animation_data_clear()
    ARM.location = (0, 0, 0)
    for pb in ARM.pose.bones:
        pb.rotation_mode = 'QUATERNION'; pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
    _lastq.clear()

def view_through_camera(overlays=False, zoom=26):
    """Point every 3D viewport through the camera in rendered shading (for screenshots)."""
    for win in bpy.context.window_manager.windows:
        for a in win.screen.areas:
            if a.type == 'VIEW_3D':
                sp = a.spaces.active
                sp.region_3d.view_perspective = 'CAMERA'; sp.region_3d.view_camera_zoom = zoom
                sp.shading.type = 'RENDERED'
                sp.overlay.show_overlays = overlays; sp.overlay.show_relationship_lines = False

def ascii_frame(f, cols=80, rows=36, folder=None):
    """Render frame f small and return it as rows of characters, for checking a frame when
    screenshots are not available.  W white  Y yellow  o orange  r red  # light grey (body,
    smoke)  : mid  ' ' dark  % near black."""
    sc = bpy.context.scene
    folder = folder or bpy.app.tempdir
    keep = (sc.render.resolution_percentage, sc.render.filepath, sc.render.image_settings.file_format)
    try:
        media = sc.render.image_settings.media_type
    except Exception:
        media = None
    try:
        if media is not None: sc.render.image_settings.media_type = 'IMAGE'
        sc.render.image_settings.file_format = 'PNG'
        sc.render.resolution_percentage = 25
        sc.frame_set(f); p = os.path.join(folder, 'fxh_check_%03d.png' % f)
        sc.render.filepath = p; bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(p, check_existing=False); w, h = img.size
        a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a); bpy.data.images.remove(img)
        os.remove(p)
    finally:
        sc.render.resolution_percentage, sc.render.filepath = keep[0], keep[1]
        sc.render.image_settings.file_format = keep[2]
        if media is not None: sc.render.image_settings.media_type = media
    a = a.reshape(h, w, 4)[::-1, :, :3]
    bh, bw = h // rows, w // cols
    a = a[:rows * bh, :cols * bw].reshape(rows, bh, cols, bw, 3).mean(axis=(1, 3))
    out = []
    for y in range(rows):
        line = ''
        for x in range(cols):
            r, g, b = a[y, x]; lum = (r + g + b) / 3
            if r > 0.88 and g > 0.88 and b > 0.6: ch = 'W'
            elif r > 0.8 and g > 0.58: ch = 'Y'
            elif r > 0.65 and g > 0.28 and b < 0.45 and r - b > 0.3: ch = 'o'
            elif r > 0.4 and r - g > 0.2: ch = 'r'
            elif abs(r - g) < 0.07 and abs(g - b) < 0.09 and lum > 0.3: ch = '#'
            elif lum < 0.045: ch = '%'
            elif lum < 0.13: ch = ' '
            else: ch = ':'
            line += ch
        out.append(line.rstrip())
    return out

def render_preview(path, samples=16):
    """Render the whole frame range to an .mp4 at `path`."""
    sc = bpy.context.scene
    sc.render.resolution_percentage = 100
    try:
        sc.eevee.taa_render_samples = samples
    except Exception:
        pass
    try:
        sc.render.image_settings.media_type = 'VIDEO'
    except Exception:
        pass
    sc.render.image_settings.file_format = 'FFMPEG'
    sc.render.ffmpeg.format = 'MPEG4'; sc.render.ffmpeg.codec = 'H264'
    sc.render.ffmpeg.constant_rate_factor = 'HIGH'; sc.render.ffmpeg.audio_codec = 'NONE'
    sc.render.filepath = path
    bpy.ops.render.render(animation=True)
    return path

def bake_r6(path=None, f0=1, f1=None, tol_pos=0.02, tol_ang=0.02):
    """Bake the character animation for Roblox. For each R6 part and frame it stores the part's
    motion in its own rest frame (position + quaternion wxyz, Blender axes), relative to its
    Roblox parent (Torso to HumanoidRootPart, everything else to Torso), then drops frames a
    straight blend between neighbours already reproduces. Bone scale is ignored. Returns the
    dict and writes JSON when `path` is given."""
    sc = bpy.context.scene
    f1 = f1 or sc.frame_end
    muted = []
    for fc in fcurves(ARM):
        if fc.data_path.endswith('scale') and not fc.mute:
            fc.mute = True; muted.append(fc)
    for pb in ARM.pose.bones: pb.scale = (1, 1, 1)
    data = {p: [] for p in REST}
    hrp = Vector(REST['Torso'])
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        W = {p: bpy.data.objects[p].evaluated_get(dg).matrix_world.copy() for p in REST}
        for p in REST:
            if p == 'Torso':
                rel = Matrix.Translation(-hrp) @ W[p]; rest_rel = Matrix.Identity(4)
            else:
                rel = W['Torso'].inverted() @ W[p]; rest_rel = Matrix.Translation(Vector(REST[p]) - hrp)
            loc, q, _s = (rest_rel.inverted() @ rel).decompose()
            if data[p] and data[p][-1][1].dot(q) < 0: q.negate()
            data[p].append((loc.copy(), q.copy()))
    for fc in muted: fc.mute = False
    sc.frame_set(f0)

    def ok(seq, a, b):
        pa, qa = seq[a]; pb_, qb = seq[b]
        for i in range(a + 1, b):
            t = (i - a) / (b - a)
            if (pa.lerp(pb_, t) - seq[i][0]).length > tol_pos: return False
            if seq[i][1].rotation_difference(qa.slerp(qb, t)).angle > tol_ang: return False
        return True

    parts = {}
    for p, seq in data.items():
        keep = [0]; a = 0; n = len(seq)
        while a < n - 1:
            b = a + 1
            while b + 1 < n and ok(seq, a, b + 1): b += 1
            keep.append(b); a = b
        parts[p] = [[i + f0] + [round(v, 3) for v in seq[i][0]] + [round(v, 4) for v in seq[i][1]] for i in keep]
    out = {"fps": sc.render.fps, "rig": "R6",
           "space": "blender: x right, y back, z up; values are local to each part's rest frame; quat order wxyz",
           "parts": parts}
    if path:
        with open(path, 'w') as fh:
            json.dump(out, fh)
    return out

def export_sprites(folder):
    """Save every drawn sprite layer as a PNG (white with alpha) for upload to Roblox."""
    os.makedirs(folder, exist_ok=True)
    names = []
    for img in bpy.data.images:
        if img.name.startswith('FX_') and img.size[0] > 0:
            img.file_format = 'PNG'
            img.save(filepath=os.path.join(folder, img.name + '.png'), save_copy=True)
            names.append(img.name + '.png')
    return sorted(names)

def serve_folder(folder, port=8765):
    """Serve a folder on http://localhost:<port>/ so Roblox Studio's upload_image tool can read
    the sprite PNGs. Local machine only. Call stop_server() when the upload is done."""
    global HTTPD
    import threading, http.server, functools
    stop_server()
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    HTTPD = http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(Quiet, directory=folder))
    threading.Thread(target=HTTPD.serve_forever, daemon=True).start()
    return 'http://localhost:%d/' % port

def stop_server():
    global HTTPD
    if HTTPD is not None:
        try:
            HTTPD.shutdown(); HTTPD.server_close()
        except Exception:
            pass
        HTTPD = None


# ---- loader -------------------------------------------------------------------------------
# When this text is run inside Blender through the connector (not imported from disk), make it
# importable as `fxh`. The module object reads and writes this namespace directly, so
# `m.ARM = ...` and the functions above always see the same values.
def _register():
    import sys as _sys, types as _types
    ns = globals()
    real = _sys.modules.get('fxh')
    if ns.get('__name__') == 'fxh' and real is not None and getattr(real, '__file__', None):
        return
    class _Live(_types.ModuleType):
        def __getattr__(self, k):
            try:
                return ns[k]
            except KeyError:
                raise AttributeError(k)
        def __setattr__(self, k, v):
            ns[k] = v
    _sys.modules['fxh'] = _Live('fxh')

_register()
result = {"fxh": "ready"}
