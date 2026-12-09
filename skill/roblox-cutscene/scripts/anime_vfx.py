# anime_vfx.py - the anime energy look, built on mesh_vfx (3D meshes, shader nodes, Geometry Nodes,
# lights and the compositor; no sprites, no outlines).
#
# What makes anime energy read the way it does (see references/anime-vfx.md):
#   * core and shell: a white-hot core inside a saturated shell inside a soft haze
#   * many scales at once: big shapes, thin wisps, needles, sparks, far-out bokeh
#   * the effect lights the world: strong coloured lights, and a grade that tints the whole frame
#   * motion: wisps whip round, needles get sucked in or thrown out, lightning re-strikes every 2 frames
#   * post: wide diffusion, bloom, star streaks on the hottest points, slight chromatic aberration, vignette
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Euler
import numpy as np
import fxh as m
import kit
import mesh_vfx as fx3

WHITE = (1.0, 1.0, 1.0)
BLUE = (0.1, 0.42, 1.0); RED = (1.0, 0.06, 0.04); PURPLE = (0.55, 0.12, 1.0); PINK = (1.0, 0.25, 0.75)
GOLD = (1.0, 0.68, 0.16); AMBER = (1.0, 0.45, 0.06)
_n = [0]

def uid(tag):
    _n[0] += 1; return '%s%d' % (tag, _n[0])

def _link(ob): return fx3._link(ob)

def _root(name, pos=(0, 0, 0), follow=None, face=False):
    root = _link(bpy.data.objects.new('VFX_%s_root' % name, None)); root.location = pos; root.empty_display_size = 0.2
    if follow is not None:
        c = root.constraints.new('COPY_LOCATION'); c.target = follow
    if face:
        c = root.constraints.new('COPY_ROTATION'); c.target = kit.CAMOBJ
    return root

def _mix(a, b, t): return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))

def cam_pos(f):
    """Where the camera rig is at frame f (evaluates its keys). Key the camera before the effects."""
    fcs = {fc.array_index: fc for fc in m.fcurves(kit.CAMRIG) if fc.data_path == 'location'}
    if len(fcs) < 3: return Vector((0, -20, 3))
    return Vector([fcs[i].evaluate(f) for i in range(3)])

def facing(f, p):
    """Unit vector from a point toward the camera at frame f."""
    d = cam_pos(f) - Vector(p)
    return d.normalized() if d.length > 1e-4 else Vector((0, -1, 0))

# ------------------------------------------------------------------ meshes
def tube_mesh(name, pts, radii, sides=6):
    """A round tube along a polyline (parallel-transport frames, so it never twists)."""
    V = []; F = []; n = len(pts); prev = None
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        if prev is None:
            a = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0)); nrm = t.cross(a).normalized()
        else:
            nrm = prev - t * prev.dot(t); nrm = nrm.normalized() if nrm.length > 1e-6 else prev
        prev = nrm; b = t.cross(nrm)
        for k in range(sides):
            ang = k / sides * math.tau; V.append(tuple(p + (nrm * math.cos(ang) + b * math.sin(ang)) * radii[i]))
    for i in range(n - 1):
        for k in range(sides):
            a = i * sides + k; b = i * sides + (k + 1) % sides; F.append((a, b, b + sides, a + sides))
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F)
    for p in me.polygons: p.use_smooth = True
    return me

def wisp_mesh(name, rng, R=1.0, span=(1.6, 4.2), r_in=(0.55, 1.0), r_out=(0.9, 1.8), width=(0.015, 0.05), seg=48):
    """One strand of energy coiling round a centre: a tapered tube on a spiral that drifts outward."""
    u = Vector(rng.uniform(-1, 1) for _ in range(3)).normalized(); w = u.orthogonal().normalized(); v = w.cross(u)
    a0 = rng.uniform(0, math.tau); sp = rng.uniform(*span); ri = rng.uniform(*r_in); ro = rng.uniform(*r_out)
    lat0 = rng.uniform(-0.5, 0.5); wob = rng.uniform(0.1, 0.45); wd = rng.uniform(*width)
    pts = []; rad = []
    for k in range(seg + 1):
        t = k / seg; a = a0 + sp * t; r = R * (ri + (ro - ri) * t); el = lat0 + wob * math.sin(t * math.pi * 2.3 + a0)
        pts.append((math.cos(a) * math.cos(el)) * u * r + (math.sin(a) * math.cos(el)) * v * r + math.sin(el) * w * r)
        rad.append(R * wd * math.sin(math.pi * t) ** 0.7 + 1e-4)
    return tube_mesh(name, pts, rad, 6)

def _bolt_path(p0, p1, rng, levels=5, amp=0.24):
    pts = [Vector(p0), Vector(p1)]
    for lv in range(levels):
        out = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            d = b - a; L = d.length; mid = (a + b) / 2
            off = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
            off -= d.normalized() * off.dot(d.normalized()) if L > 1e-6 else Vector()
            out += [mid + off * L * amp, b]
        pts = out
    return pts

def bolt_mesh(name, p0, p1, face, seed=0, width=0.1, branches=3, depth=2, levels=5):
    """Branching lightning from p0 to p1: flat ribbons turned toward `face` (the direction to the
    camera), thick at the root and thinning to hair-lines at every tip."""
    rng = random.Random(seed); face = Vector(face).normalized(); strips = []
    def grow(a, b, w, lv, dep):
        path = _bolt_path(a, b, rng, lv)
        strips.append((path, w, dep == depth))
        if dep <= 0: return
        L = (Vector(b) - Vector(a)).length
        for _ in range(branches if dep == depth else max(branches - 1, 1)):
            k = rng.randint(len(path) // 6, len(path) * 4 // 5); s = path[k]
            d = (Vector(b) - Vector(a)).normalized()
            r = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized()
            nd = (d + r * rng.uniform(0.6, 1.3)).normalized()
            grow(s, s + nd * L * rng.uniform(0.18, 0.42), w * 0.5, max(lv - 1, 3), dep - 1)
    grow(p0, p1, width, levels, depth)
    V = []; F = []
    for path, w, main in strips:
        n = len(path); base = len(V)
        for i, p in enumerate(path):
            t = (path[min(i + 1, n - 1)] - path[max(i - 1, 0)]); t = t.normalized() if t.length > 1e-6 else Vector((0, 0, 1))
            side = t.cross(face); side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
            u = i / (n - 1); ww = w * ((1 - u) ** 0.6 if not main else (0.35 + 0.65 * math.sin(math.pi * min(u * 1.15, 1.0)) ** 0.4)) * rng.uniform(0.7, 1.15)
            V.append(tuple(p - side * ww)); V.append(tuple(p + side * ww))
        for i in range(n - 1):
            a = base + 2 * i; F.append((a, a + 2, a + 3, a + 1))
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F)
    return me

def fan_mesh(name, rng, n=36, length=(4.0, 14.0), width=0.16, r0=0.5):
    """Rays in the XY plane round the origin: thin spikes, uneven lengths. UV x runs 0 (root) to 1 (tip)."""
    V = []; F = []; UV = []
    for i in range(n):
        a = i / n * math.tau + rng.uniform(-0.6, 0.6) * math.tau / n; L = rng.uniform(*length) * (1.5 if rng.random() < 0.15 else 1.0)
        w = width * rng.uniform(0.35, 1.25); d = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-d.y, d.x, 0)); rr = r0 * rng.uniform(0.6, 1.4)
        b = len(V); V += [tuple(d * rr - s * w), tuple(d * rr + s * w), tuple(d * (rr + L))]; F.append((b, b + 1, b + 2))
        UV += [(0.0, 0.0), (0.0, 1.0), (1.0, 0.5)]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F)
    uv = me.uv_layers.new(name='UVMap')
    for poly in me.polygons:
        for li in poly.loop_indices: uv.data[li].uv = UV[me.loops[li].vertex_index]
    return me

def shard_inst_mesh(name):
    """A thin, irregular slab of rock: floating debris."""
    V = [(0, 0, 0.9), (0.55, 0.1, -0.2), (-0.15, 0.55, -0.35), (-0.45, -0.4, -0.1), (0.2, -0.5, 0.25), (0.05, 0.05, -0.8)]
    V = [(x, y * 0.25, z) for x, y, z in V]
    F = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F)
    return me

# ------------------------------------------------------------------ materials
def fade_mat(name, strength=1.4):
    """Emission in the object colour that fades along UV x (root bright, tip gone): rays and streaks."""
    mat = bpy.data.materials.get(name)
    if mat: return mat
    mat, nt, out = fx3._new_mat(name)
    oi = nt.nodes.new('ShaderNodeObjectInfo'); uvn = nt.nodes.new('ShaderNodeUVMap'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(uvn.outputs['UV'], sep.inputs[0])
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sep.outputs['X'], inv.inputs[1])
    pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; nt.links.new(inv.outputs[0], pw.inputs[0]); pw.inputs[1].default_value = 1.6
    mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; nt.links.new(pw.outputs[0], mu.inputs[0]); nt.links.new(oi.outputs['Alpha'], mu.inputs[1])
    em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(oi.outputs['Color'], em.inputs['Color']); em.inputs['Strength'].default_value = strength
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(mu.outputs[0], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs['Surface'])
    mat.surface_render_method = 'BLENDED'; mat.use_backface_culling = False
    return mat

def dark_mat(name='AVFX_darkrock', rgb=(0.012, 0.011, 0.014), rough=0.22):
    """Dark, glossy rock: it stays black but catches the coloured lights on its edges."""
    mat = bpy.data.materials.get(name)
    if mat: return mat
    mat = m._pmat(name, rgb, rough)
    b = mat.node_tree.nodes.get('Principled BSDF')
    if b:
        try: b.inputs['Specular IOR Level'].default_value = 0.8
        except Exception: pass
    return mat

# ------------------------------------------------------------------ Geometry Nodes: stateless motion fields
def _new_tree(name):
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    return ng, ng.nodes.new('NodeGroupInput'), ng.nodes.new('NodeGroupOutput'), ng.nodes.new('GeometryNodeInputSceneTime').outputs['Frame']

def _vattr(ng, name):
    nd = ng.nodes.new('GeometryNodeInputNamedAttribute'); nd.data_type = 'FLOAT_VECTOR'; nd.inputs['Name'].default_value = name
    return nd.outputs['Attribute']

def _vscale(ng, vec, s):
    nd = ng.nodes.new('ShaderNodeVectorMath'); nd.operation = 'SCALE'; ng.links.new(vec, nd.inputs[0])
    if hasattr(s, 'is_linked'): ng.links.new(s, nd.inputs[3])
    else: nd.inputs[3].default_value = s
    return nd.outputs[0]

def _radial_tree(name, inst, R, speed, length, width, inward=True, r_min=0.0):
    """Needles that fly in toward the centre (inward) or out from it, along their 'dir', looping forever.
    Each is turned to point along its path, so it reads as a streak of light being pulled or thrown."""
    ng, gi, go, time = _new_tree(name); M = fx3._math
    phase, rate, size = fx3._attr(ng, 'phase'), fx3._attr(ng, 'rate'), fx3._attr(ng, 'size'); d = _vattr(ng, 'dir')
    t = M(ng, 'FRACT', M(ng, 'ADD', M(ng, 'MULTIPLY', M(ng, 'MULTIPLY', time, speed / R), rate), phase))
    if inward: dist = M(ng, 'ADD', M(ng, 'MULTIPLY', M(ng, 'POWER', M(ng, 'SUBTRACT', 1.0, t), 1.7), R - r_min), r_min)
    else: dist = M(ng, 'ADD', M(ng, 'MULTIPLY', M(ng, 'POWER', t, 0.7), R - r_min), r_min)
    setp = ng.nodes.new('GeometryNodeSetPosition'); ng.links.new(gi.outputs[0], setp.inputs['Geometry']); ng.links.new(_vscale(ng, d, dist), setp.inputs['Offset'])
    env = M(ng, 'SINE', M(ng, 'MULTIPLY', t, math.pi))
    cs = ng.nodes.new('ShaderNodeCombineXYZ'); wv = M(ng, 'MULTIPLY', M(ng, 'MULTIPLY', env, size), width); lv = M(ng, 'MULTIPLY', M(ng, 'MULTIPLY', env, size), length)
    ng.links.new(wv, cs.inputs['X']); ng.links.new(wv, cs.inputs['Y']); ng.links.new(lv, cs.inputs['Z'])
    al = ng.nodes.new('FunctionNodeAlignRotationToVector'); al.axis = 'Z'; ng.links.new(d, al.inputs['Vector'])
    oi = ng.nodes.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = inst
    iop = ng.nodes.new('GeometryNodeInstanceOnPoints')
    ng.links.new(setp.outputs[0], iop.inputs['Points']); ng.links.new(oi.outputs['Geometry'], iop.inputs['Instance'])
    ng.links.new(al.outputs['Rotation'], iop.inputs['Rotation']); ng.links.new(cs.outputs[0], iop.inputs['Scale']); ng.links.new(iop.outputs[0], go.inputs[0])
    return ng

def _drift_tree(name, inst, height, speed, scale, tumble=1.0, pop=6.0):
    """Pieces that rise slowly through `height` (negative sinks), tumbling, popping in and out at the ends."""
    ng, gi, go, time = _new_tree(name); M = fx3._math
    phase, rate, size = fx3._attr(ng, 'phase'), fx3._attr(ng, 'rate'), fx3._attr(ng, 'size')
    t = M(ng, 'FRACT', M(ng, 'ADD', M(ng, 'MULTIPLY', M(ng, 'MULTIPLY', time, abs(speed / max(abs(height), 1e-3))), rate), phase))
    cz = ng.nodes.new('ShaderNodeCombineXYZ'); ng.links.new(M(ng, 'MULTIPLY', t, height), cz.inputs['Z'])
    setp = ng.nodes.new('GeometryNodeSetPosition'); ng.links.new(gi.outputs[0], setp.inputs['Geometry']); ng.links.new(cz.outputs[0], setp.inputs['Offset'])
    env = M(ng, 'MINIMUM', M(ng, 'MULTIPLY', M(ng, 'SINE', M(ng, 'MULTIPLY', t, math.pi)), pop), 1.0)
    s = M(ng, 'MULTIPLY', M(ng, 'MULTIPLY', env, size), scale)
    cs = ng.nodes.new('ShaderNodeCombineXYZ')
    for ax in 'XYZ': ng.links.new(s, cs.inputs[ax])
    rot = ng.nodes.new('ShaderNodeCombineXYZ')
    ng.links.new(M(ng, 'ADD', M(ng, 'MULTIPLY', phase, 19.0), M(ng, 'MULTIPLY', time, 0.021 * tumble)), rot.inputs['X'])
    ng.links.new(M(ng, 'ADD', M(ng, 'MULTIPLY', rate, 7.0), M(ng, 'MULTIPLY', time, 0.017 * tumble)), rot.inputs['Y'])
    ng.links.new(M(ng, 'ADD', M(ng, 'MULTIPLY', phase, 31.0), M(ng, 'MULTIPLY', time, 0.012 * tumble)), rot.inputs['Z'])
    oi = ng.nodes.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = inst
    iop = ng.nodes.new('GeometryNodeInstanceOnPoints')
    ng.links.new(setp.outputs[0], iop.inputs['Points']); ng.links.new(oi.outputs['Geometry'], iop.inputs['Instance'])
    ng.links.new(rot.outputs[0], iop.inputs['Rotation']); ng.links.new(cs.outputs[0], iop.inputs['Scale']); ng.links.new(iop.outputs[0], go.inputs[0])
    return ng

_INST = {}
def _inst(kind, mat):
    key = (kind, mat.name)
    if key not in _INST:
        mk = {'needle': fx3.streak_mesh, 'star': fx3.star_mesh, 'shard': shard_inst_mesh,
              'sphere': lambda n: fx3.sphere_mesh(n, 16, 8)}[kind]
        me = mk('AVFX_inst_%s_%s' % (kind, mat.name)); me.materials.append(mat)
        _INST[key] = bpy.data.objects.new('AVFX_inst_%s_%s' % (kind, mat.name), me)
    return _INST[key]

def _sphere_points(name, n, R, rng, flat=0.0, attrs=True):
    D = rng.normal(size=(n, 3)); D[:, 2] *= (1 - flat); D /= np.linalg.norm(D, axis=1, keepdims=True) + 1e-9
    me = bpy.data.meshes.new(name); me.from_pydata([(0.0, 0.0, 0.0)] * n, [], [])
    a = me.attributes.new('dir', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', D.astype(np.float32).ravel())
    for attr, lo, hi in (('phase', 0.0, 1.0), ('rate', 0.6, 1.5), ('size', 0.4, 1.3)):
        b = me.attributes.new(attr, 'FLOAT', 'POINT'); b.data.foreach_set('value', rng.uniform(lo, hi, n).astype(np.float32))
    return me

def pull(name, f0, f1, R=6.0, n=80, color=BLUE, pos=(0, 0, 0), follow=None, inward=True, speed=0.5, length=1.6, width=0.6, strength=1.4, flat=0.0, r_min=0.3, seed=0):
    """Streaks of light sucked in toward a point (inward) or thrown out of it. speed in studs/frame."""
    rng = np.random.default_rng(seed + 101)
    mat = fx3.glow_mat('AVFX_needle_%g' % strength, strength, hot=0.4, hot_color=(1, 1, 1)); inst = _inst('needle', mat)
    ob = _link(bpy.data.objects.new('VFX_' + name, _sphere_points('VFX_' + name, n, R, rng, flat)))
    ob.location = pos; ob.data.materials.append(mat)
    if follow is not None:
        c = ob.constraints.new('COPY_LOCATION'); c.target = follow
    md = ob.modifiers.new('pull', 'NODES'); md.node_group = _radial_tree('VFX_%s_tree' % name, inst, R, speed, length, width, inward, r_min)
    fx3.tint(ob, color, 0.0); fx3.life(ob, f0, f1); fx3.alpha(ob, [(f0 - 1, 0.0, 'CONSTANT'), (f0, 0.0), (f0 + 6, 1.0), (f1 - 5, 1.0), (f1, 0.0)])
    return ob

def drift(name, centre, size, n=60, height=8.0, speed=0.03, scale=0.4, kind='shard', color=WHITE, strength=1.3, dark=False, tumble=1.0, seed=0, f0=1, f1=10 ** 6, follow=None):
    """A box of pieces drifting up (or down, with a negative height): dark rock shards, sparkles,
    soft glowing spheres (bokeh when they pass close to the lens)."""
    rng_seed = seed + 7
    if dark: mat = dark_mat()
    elif kind == 'sphere': mat = fx3.glow_mat('AVFX_bokeh_%g' % strength, strength, hot=0.3, soft=2.0)
    else: mat = fx3.glow_mat('AVFX_drift_%g' % strength, strength, hot=0.5, hot_color=(1, 1, 1))
    inst = _inst(kind, mat)
    ob = fx3._points('VFX_' + name, n, centre, size, rng_seed); ob.data.materials.append(mat)
    if follow is not None:
        c = ob.constraints.new('COPY_LOCATION'); c.target = follow
    md = ob.modifiers.new('drift', 'NODES'); md.node_group = _drift_tree('VFX_%s_tree' % name, inst, height, speed, scale, tumble)
    fx3.tint(ob, color, 1.0)
    if f1 < 10 ** 5 or f0 > 1: fx3.life(ob, f0, f1)
    return ob

# ------------------------------------------------------------------ pieces
def orb(name, f0, f1, radius, color, pos=(0, 0, 0), follow=None, core=WHITE, strands=16, spin=1.0, pull_in=True,
        born=10, die=6, seed=0, light=3000.0, haze=0.32, wisp_width=(0.016, 0.05), lift=None):
    """An energy sphere: white core, saturated body, soft haze, and many thin wisps coiling round it at
    different speeds and tilts; streaks of light pour into it (pull_in) or burst out of it.
    Returns the scale holder (key its scale or location to merge or throw it)."""
    rng = random.Random(seed * 17 + 3)
    root = _root(name, pos, follow)
    hold = _link(bpy.data.objects.new('VFX_%s_hold' % name, None)); hold.parent = root
    seq = [(f0 - 1, (0, 0, 0), 'CONSTANT'), (f0, (0.05,) * 3, 'EXPO_OUT'), (f0 + int(born * 0.6), (1.18,) * 3), (f0 + born, (1.0,) * 3)]
    f = f0 + born + 4; k = 0
    while f < f1 - die - 3 and k < 300:
        seq.append((f, ((1.05 if k % 2 == 0 else 0.97),) * 3)); f += 5 + (k % 3); k += 1
    if die:
        seq += [(f1 - die, (1.0,) * 3, 'QUAD_IN'), (f1, (0.02,) * 3)]
    m.keys(hold, 'scale', seq)
    def ball(tag, mat, r, col, a):
        ob = _link(bpy.data.objects.new('VFX_%s_%s' % (name, tag), fx3.sphere_mesh('VFX_%s_%s' % (name, tag), 32, 16)))
        ob.data.materials.append(mat); ob.parent = hold; ob.scale = (r,) * 3; fx3.tint(ob, col, a); fx3.life(ob, f0, f1)
        return ob
    ball('core', fx3.glow_mat('AVFX_core', 1.6, soft=0.7), radius * 0.42, core, 1.0)
    ball('body', fx3.glow_mat('AVFX_body', 1.35, hot=0.95, hot_color=core, soft=2.0), radius * 0.78, color, 0.9)
    ball('haze', fx3.glow_mat('AVFX_haze', 1.0, soft=3.2), radius * 1.9, color, haze)
    wm = fx3.glow_mat('AVFX_wisp', 1.45, hot=0.55, hot_color=(1, 1, 1), soft=1.0)
    for i in range(strands):
        piv = _link(bpy.data.objects.new('VFX_%s_piv%d' % (name, i), None)); piv.parent = hold
        piv.rotation_euler = (rng.uniform(0, math.tau), rng.uniform(0, math.tau), rng.uniform(0, math.tau))
        ob = _link(bpy.data.objects.new('VFX_%s_w%d' % (name, i), wisp_mesh('VFX_%s_w%d' % (name, i), rng, radius, width=wisp_width)))
        ob.parent = piv; ob.data.materials.append(wm)
        fx3.tint(ob, _mix(color, core, rng.choice((0.0, 0.0, 0.25, 0.5))), rng.uniform(0.6, 1.0)); fx3.life(ob, f0, f1)
        w = spin * rng.uniform(0.16, 0.42) * rng.choice((1, 1, -1)); end = min(f1, f0 + 2000)
        m.keys(ob, 'rotation_euler', [(f0, rng.uniform(0, 6.28), 'LINEAR'), (end, rng.uniform(0, 6.28) + w * (end - f0))], index=2)
    if strands:
        pull(name + '_pull', f0 + 2, f1, radius * 4.5, max(30, strands * 4), color, follow=root, inward=pull_in, speed=0.32 * radius,
             length=radius * 0.9, width=radius * 0.22, r_min=radius * 0.5, seed=seed)
    if light:
        lo = kit.light(name, follow=root, color=_mix(color, (1, 1, 1), 0.15), seq=[(f0 - 1, 0.0), (f0 + born, light), (f1 - die - 1 if die else f1, light), (f1, 0.0)], radius=radius * 0.5)
        fx3.flicker(lo, 0.18, 2.5, seed)
    return hold

def rays(name, f, life_, pos=(0, 0, 0), follow=None, n=40, length=(4.0, 14.0), width=0.18, color=WHITE, strength=1.5, spin=0.6, grow=(0.25, 1.15), seed=0, core=True):
    """A star of light rays that bursts open round a point, facing the camera, turning slowly, fading."""
    rng = random.Random(seed * 13 + 1)
    root = _root(name, pos, follow, face=True)
    made = []
    for k, (col, wdt, st, a0) in enumerate(((color, width, strength, 0.85), (_mix(color, WHITE, 0.7), width * 0.35, strength * 1.1, 1.0))):
        if k == 1 and not core: break
        ob = _link(bpy.data.objects.new('VFX_%s_%d' % (name, k), fan_mesh('VFX_%s_%d' % (name, k), rng, n if k == 0 else n // 2, length, wdt)))
        ob.parent = root; ob.data.materials.append(fade_mat('AVFX_ray_%g' % st, st)); fx3.tint(ob, col, 0.0); fx3.life(ob, f, f + life_)
        r0 = rng.uniform(0, 6.28)
        m.keys(ob, 'rotation_euler', [(f, r0, 'LINEAR'), (f + life_, r0 + math.radians(spin * life_ * (1 if k == 0 else -1.4)))], index=2)
        m.keys(ob, 'scale', [(f - 1, (0, 0, 0), 'CONSTANT'), (f, (grow[0],) * 3, 'EXPO_OUT'), (f + max(int(life_ * 0.4), 2), (grow[1],) * 3), (f + life_, (grow[1] * 1.15,) * 3)])
        fx3.alpha(ob, [(f - 1, 0.0, 'CONSTANT'), (f, a0), (f + int(life_ * 0.45), a0 * 0.85), (f + life_, 0.0)])
        made.append(ob)
    return root

def bolt(name, p0, p1, f, life_=4, color=GOLD, face=None, width=0.1, branches=3, depth=2, seed=0, strength=1.5, glow=2.6):
    """One branching lightning strike: a wide coloured glow ribbon under a thin white-hot core.
    It flickers like real lightning (on, dim, on again, gone)."""
    if face is None: face = facing(f, (Vector(p0) + Vector(p1)) / 2)
    made = []
    for k, (wm, col, st, a) in enumerate(((glow, color, strength * 0.85, 0.5), (0.75, _mix(color, WHITE, 0.75), strength * 1.1, 1.0))):
        me = bolt_mesh('VFX_%s_%d' % (name, k), p0, p1, face, seed, width * wm, branches, depth)
        ob = _link(bpy.data.objects.new('VFX_%s_%d' % (name, k), me)); ob.data.materials.append(fx3.glow_mat('AVFX_bolt_%g' % st, st))
        fx3.tint(ob, col, 0.0); fx3.life(ob, f, f + life_)
        fx3.alpha(ob, [(f - 1, 0.0, 'CONSTANT'), (f, a, 'CONSTANT'), (f + 1, a * 0.35, 'CONSTANT'), (f + 2, a, 'LINEAR'), (f + life_, 0.0)])
        made.append(ob)
    return made

def storm(name, centre, f0, f1, radius=3.0, color=GOLD, every=2, per=2, reach=(0.7, 1.5), inner=0.25, life_=(3, 5),
          width=0.07, branches=2, depth=1, up=0.0, flat=0.0, ground=False, seed=0, strength=1.5):
    """Lightning that keeps re-striking round a point: `per` new branching bolts every `every` frames,
    shot outward from near the centre (or, with ground=True, from the air down to the floor)."""
    rng = random.Random(seed * 29 + 11); c = Vector(centre); made = []
    for k, f in enumerate(range(f0, f1, every)):
        for j in range(per):
            d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1) * (1 - flat) + up)).normalized()
            if ground:
                a = rng.uniform(0, math.tau); r = radius * rng.uniform(0.3, 1.0)
                p0 = c + Vector((math.cos(a) * r * 0.3, math.sin(a) * r * 0.3, radius * rng.uniform(1.2, 2.2))); p1 = Vector((c.x + math.cos(a) * r, c.y + math.sin(a) * r, 0.05))
            else:
                p0 = c + d * radius * inner * rng.uniform(0.3, 1.0)
                side = d.orthogonal().normalized() * rng.uniform(-0.4, 0.4)
                p1 = c + (d + side).normalized() * radius * rng.uniform(*reach)
            made += bolt(uid(name), tuple(p0), tuple(p1), f, rng.randint(*life_), color, None, width * rng.uniform(0.6, 1.4), branches, depth, seed=rng.randint(0, 10 ** 6), strength=strength)
    return made

def vortex(name, p0, direction, f0, f1, radius=2.4, length=30.0, color=PURPLE, core=WHITE, ribbons=7, spin=0.55, grow=10, seed=0, light=12000.0, debris=18):
    """A spiralling tunnel of energy fired from p0 along direction: a white core beam, a soft sleeve,
    ribbons winding round it at different speeds, rubble dragged along in the spiral."""
    rng = random.Random(seed * 41 + 9); d = Vector(direction).normalized()
    root = _root(name, p0); fx3._aim(root, d)
    hold = _link(bpy.data.objects.new('VFX_%s_hold' % name, None)); hold.parent = root
    m.keys(hold, 'scale', [(f0 - 1, (0, 0, 0), 'CONSTANT'), (f0, (0.3, 0.3, 0.02), 'EXPO_OUT'), (f0 + grow, (1.15, 1.15, 1.0)), (f0 + grow + 6, (1.0, 1.0, 1.0)),
                           (f1 - 8, (1.08, 1.08, 1.0), 'QUAD_IN'), (f1, (0.02, 0.02, 1.0))])
    def tube(tag, mat, r, col, a):
        ob = _link(bpy.data.objects.new('VFX_%s_%s' % (name, tag), fx3.cyl_mesh('VFX_%s_%s' % (name, tag), 48, 1)))
        ob.data.materials.append(mat); ob.parent = hold; ob.scale = (r, r, length); fx3.tint(ob, col, a); fx3.life(ob, f0, f1)
        return ob
    tube('core', fx3.glow_mat('AVFX_vcore', 1.6, soft=0.7), radius * 0.32, core, 1.0)
    tube('body', fx3.glow_mat('AVFX_vbody', 1.3, hot=0.8, hot_color=core, soft=1.8), radius * 0.7, color, 0.8)
    tube('sleeve', fx3.glow_mat('AVFX_vsleeve', 1.0, soft=3.0), radius * 1.6, color, 0.3)
    rm = fx3.glow_mat('AVFX_vrib', 1.45, hot=0.5, hot_color=(1, 1, 1))
    for i in range(ribbons):
        turns = rng.uniform(3.0, 7.0) * length / 30.0; flare = rng.uniform(-0.25, 0.5)
        ob = _link(bpy.data.objects.new('VFX_%s_r%d' % (name, i), fx3.helix_mesh('VFX_%s_r%d' % (name, i), turns, rng.uniform(0.004, 0.012) * 30.0 / length * 3, 260, flare, rng.uniform(0, 6.28))))
        ob.parent = hold; ob.data.materials.append(rm); r = radius * rng.uniform(0.75, 1.5); ob.scale = (r, r, length)
        fx3.tint(ob, _mix(color, core, rng.choice((0.0, 0.2, 0.45))), rng.uniform(0.7, 1.0)); fx3.life(ob, f0, f1)
        w = spin * rng.uniform(0.6, 1.3) * (1 if i % 3 else -0.7)
        m.keys(ob, 'rotation_euler', [(f0, rng.uniform(0, 6.28), 'LINEAR'), (f1, w * (f1 - f0))], index=2)
    rk = dark_mat()
    for i in range(debris):      # rubble caught in the spiral, swept along and spun round the axis
        me = bpy.data.meshes.new('VFX_%s_d%d' % (name, i)); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(me); bm.free(); me.materials.append(rk)
        ob = _link(bpy.data.objects.new('VFX_%s_d%d' % (name, i), me)); ob.parent = root; s = rng.uniform(0.2, 0.7); ob.scale = (s, s * rng.uniform(0.5, 1.2), s * rng.uniform(0.4, 1.0))
        fs = f0 + rng.randint(0, max(f1 - f0 - 20, 1)); dur = rng.randint(18, 34); a0 = rng.uniform(0, 6.28); rr = radius * rng.uniform(1.6, 3.2); z0 = rng.uniform(0.0, 0.5) * length
        seq = []; seqr = []
        for k in range(0, dur + 1, 2):
            t = k / dur; a = a0 + t * rng.uniform(5, 9); r = rr * (1 - 0.65 * t)
            seq.append((fs + k, (math.cos(a) * r, math.sin(a) * r, z0 + t * length * 0.5), 'LINEAR')); seqr.append((fs + k, (a * 1.3, a * 0.7, a), 'LINEAR'))
        m.keys(ob, 'location', seq); m.keys(ob, 'rotation_euler', seqr); fx3.life(ob, fs, fs + dur)
    pull(name + '_pull', f0 + 2, f1, radius * 4.0, 90, _mix(color, core, 0.3), pos=tuple(Vector(p0) + d * length * 0.15), inward=True, speed=0.9, length=2.4, width=0.5, r_min=radius, seed=seed)
    if light:
        for k, t in enumerate((0.1, 0.45, 0.85)):
            kit.light('%s_L%d' % (name, k), pos=tuple(Vector(p0) + d * length * t), color=_mix(color, (1, 1, 1), 0.1),
                      seq=[(f0 - 1, 0.0), (f0 + grow, light * (1.4 if k == 0 else 1.0)), (f1 - 8, light), (f1, 0.0)], radius=radius)
    return root

def nova(name, f, pos, color=PURPLE, size=1.0, core=WHITE, rays_n=48, sparks=320, light=90000.0, rings=True, seed=0, life_=40):
    """The big one: a blinding white core, a body of colour, a haze that swallows the frame, a star of
    rays, racing rings, hundreds of sparks thrown out, and rubble."""
    p = Vector(pos)
    fx3.glow_ball(name + '_core', tuple(p), f, 1.0 * size, 5.5 * size, int(life_ * 0.55), core, 1.6)
    fx3.glow_ball(name + '_body', tuple(p), f, 2.0 * size, 12.0 * size, int(life_ * 0.8), color, 1.4)
    fx3.glow_ball(name + '_haze', tuple(p), f + 1, 4.0 * size, 26.0 * size, life_, color, 1.0)
    rays(name + '_rays', f, int(life_ * 0.7), tuple(p), n=rays_n, length=(8 * size, 30 * size), width=0.3 * size, color=color, seed=seed)
    if rings:
        fx3.shock(name + '_s1', tuple(p), f, 2 * size, 40 * size, int(life_ * 0.7), _mix(color, core, 0.4), 1.5, tube=0.014)
        fx3.shock(name + '_s2', tuple(p), f + 3, 2 * size, 26 * size, int(life_ * 0.6), color, 1.4, tube=0.02, tilt=(64, 10))
        fx3.shock(name + '_g', (p.x, p.y, 0.15), f + 1, 2 * size, 55 * size, life_, color, 1.2, tube=0.008, flat_on_ground=True)
    fx3.burst(name + '_sp', f, tuple(p), sparks, 1.6 * size, 0.02, life_, 0.45 * size ** 0.5, _mix(color, core, 0.35), 1.5, up=0.4, seed=seed)
    fx3.burst(name + '_nd', f, tuple(p), sparks // 2, 2.4 * size, 0.0, int(life_ * 0.6), 0.9 * size ** 0.5, _mix(color, core, 0.6), 1.5, up=0.2, kind='needle', seed=seed + 1)
    fx3.rocks(name + '_rk', f, (p.x, p.y, 0.3), 14, (0.3, 0.8), (0.4, 1.2), 46, up=1.6, seed=seed + 2)
    kit.light(name, pos=(p.x, p.y - 4, p.z + 2), color=_mix(color, (1, 1, 1), 0.25), seq=[(f - 1, 0.0), (f, light), (f + 10, light * 0.4), (f + life_ + 10, 0.0)], radius=4)

# ------------------------------------------------------------------ the grade (compositor)
G = {}

def grade(bloom=(0.66, 0.75, 0.6), diffusion=(0.95, 0.2, 0.9), streaks=(1.3, 0.2), vignette=0.38, samples=32, shutter=0.5):
    """The post look anime compositing (satsuei) gives: bloom, a wide diffusion glow, star streaks on the
    hottest points, a colour wash over the whole frame (keyed per shot with grade_key), lifted tinted
    shadows, contrast, a touch of chromatic aberration and a vignette."""
    sc = bpy.context.scene
    fx3.look(bloom=bloom, samples=samples, shutter=shutter)      # render settings + a bloom node (replaced below)
    ng = bpy.data.node_groups.new('AnimeGrade', 'CompositorNodeTree'); sc.compositing_node_group = ng
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    N = ng.nodes.new; L = ng.links.new
    rl = N('CompositorNodeRLayers'); out = N('NodeGroupOutput')
    def glare(kind, thr, st, size=None, **kw):
        g = N('CompositorNodeGlare'); g.inputs['Type'].default_value = kind
        try: g.inputs['Quality'].default_value = 'Medium'
        except Exception: pass
        g.inputs['Threshold'].default_value = thr; g.inputs['Strength'].default_value = st
        if size is not None: g.inputs['Size'].default_value = size
        for k, v in kw.items(): g.inputs[k].default_value = v
        return g
    g1 = glare('Bloom', bloom[0], bloom[1], bloom[2]); L(rl.outputs['Image'], g1.inputs['Image'])
    g2 = glare('Fog Glow', diffusion[0], diffusion[1], diffusion[2]); L(g1.outputs['Image'], g2.inputs['Image'])
    g3 = glare('Streaks', streaks[0], streaks[1], None, Streaks=4, Fade=0.88); L(g2.outputs['Image'], g3.inputs['Image'])
    try: g3.inputs['Streaks Angle'].default_value = math.radians(45)
    except Exception: pass
    img = g3.outputs['Image']
    # colour wash, kept off the hottest whites so cores stay white
    bw = N('CompositorNodeRGBToBW'); L(img, bw.inputs['Image'])
    p2 = N('ShaderNodeMath'); p2.operation = 'POWER'; L(bw.outputs[0], p2.inputs[0]); p2.inputs[1].default_value = 3.0
    inv = N('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.use_clamp = True; inv.inputs[0].default_value = 1.0; L(p2.outputs[0], inv.inputs[1])
    amt = N('ShaderNodeMath'); amt.operation = 'MULTIPLY'; L(inv.outputs[0], amt.inputs[0]); amt.inputs[1].default_value = 0.0
    wash = N('ShaderNodeMix'); wash.data_type = 'RGBA'; wash.blend_type = 'COLOR'; L(amt.outputs[0], wash.inputs[0]); L(img, wash.inputs[6]); wash.inputs[7].default_value = (1, 1, 1, 1)
    lift = N('ShaderNodeMix'); lift.data_type = 'RGBA'; lift.blend_type = 'ADD'; lift.inputs[0].default_value = 0.0; L(wash.outputs[2], lift.inputs[6]); lift.inputs[7].default_value = (1, 1, 1, 1)
    bc = N('CompositorNodeBrightContrast'); L(lift.outputs[2], bc.inputs['Image'])
    ld = N('CompositorNodeLensdist'); L(bc.outputs[0], ld.inputs['Image']); ld.inputs['Dispersion'].default_value = 0.006
    try: ld.inputs['Fit'].default_value = True
    except Exception: pass
    em = N('CompositorNodeEllipseMask'); em.inputs['Size'].default_value = (0.95, 0.85); em.inputs['Value'].default_value = 1.0
    try: em.inputs['Position'].default_value = (0.5, 0.5)
    except Exception: pass
    bl = N('CompositorNodeBlur'); bl.inputs['Type'].default_value = 'Fast Gaussian'; bl.inputs['Size'].default_value = (260, 260); L(em.outputs[0], bl.inputs['Image'])
    dk = N('ShaderNodeMix'); dk.data_type = 'RGBA'; dk.blend_type = 'MULTIPLY'; dk.inputs[0].default_value = 1.0; L(ld.outputs['Image'], dk.inputs[6]); dk.inputs[7].default_value = (1 - vignette,) * 3 + (1,)
    vg = N('ShaderNodeMix'); vg.data_type = 'RGBA'; L(bl.outputs[0], vg.inputs[0]); L(dk.outputs[2], vg.inputs[6]); L(ld.outputs['Image'], vg.inputs[7])
    L(vg.outputs[2], out.inputs[0])
    G.update(ng=ng, amt=amt, wash=wash, lift=lift, bc=bc, ld=ld)
    return ng

def _gkey(sock, value, f, interp):
    sock.default_value = value; sock.keyframe_insert('default_value', frame=f)
    path = sock.path_from_id('default_value')
    for fc in m.fcurves(G['ng']):
        if fc.data_path == path:
            for kp in fc.keyframe_points:
                if round(kp.co[0]) == f: m._apply(kp, interp)

def grade_key(f, tint=(1, 1, 1), amount=0.0, lift=0.0, contrast=0.0, disp=0.006, interp='CONSTANT'):
    """Key the grade at frame f: wash the frame toward `tint` by `amount` (0..1), lift the blacks toward
    it by `lift`, add contrast, set the chromatic aberration. interp 'CONSTANT' holds to the next key
    (use it on cuts); 'LINEAR' or 'SINE' blends into the next key."""
    _gkey(G['amt'].inputs[1], amount, f, interp)
    _gkey(G['wash'].inputs[7], (*tint, 1.0), f, interp)
    _gkey(G['lift'].inputs[0], lift, f, interp)
    _gkey(G['lift'].inputs[7], (*tint, 1.0), f, interp)
    _gkey(G['bc'].inputs['Contrast'], contrast, f, interp)
    _gkey(G['ld'].inputs['Dispersion'], disp, f, interp)
