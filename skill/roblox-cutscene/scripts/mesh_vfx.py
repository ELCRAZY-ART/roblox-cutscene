# mesh_vfx.py - real 3D effects built from what Blender itself provides: emissive meshes, shader
# nodes (fresnel rims, hot cores), Geometry Nodes fields (rising streaks, twinkling sparks),
# volumetric fog, point lights and a bloom pass. No sprites, no dark outlines.
#
# Use it next to kit.py: kit gives rigs, poses and the camera; this gives the look in the
# "glowing rings round dark spheres, jagged lightning, light rain" family. Everything is keyed in
# film frames and nothing is simulated, so it renders correctly in parts and at any frame rate.
import bpy, bmesh, math, random
from mathutils import Vector, Euler, Matrix
import numpy as np
import fxh as m
import kit

rnd = random.Random(11)

def _coll(): return m.fx_collection()

def _link(ob):
    _coll().objects.link(ob); ob.visible_shadow = False
    return ob

def life(ob, f0, f1):
    """Visible only from f0 to f1."""
    for prop in ('hide_render', 'hide_viewport'):
        m.keys(ob, prop, [(1, True, 'CONSTANT'), (max(f0 - 1, 1), False, 'CONSTANT'), (f1 + 1, True, 'CONSTANT')])

def alpha(ob, seq):
    """Fade keys on the object's colour alpha: [(frame, a[, interp])]."""
    m.keys(ob, 'color', seq, index=3, default='LINEAR')

def tint(ob, rgb, a=1.0):
    ob.color = (rgb[0], rgb[1], rgb[2], a)

# ------------------------------------------------------------------ materials (shader nodes)
def _new_mat(name):
    mat = bpy.data.materials.new(name)
    try: mat.use_nodes = True
    except Exception: pass
    nt = mat.node_tree; nt.nodes.clear()
    return mat, nt, nt.nodes.new('ShaderNodeOutputMaterial')

def _mix_rgb(nt, fac, a, b):
    """Colour mix node (A at fac 0, B at fac 1). fac/a/b are sockets or values."""
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    for sock, v in ((mx.inputs[0], fac), (mx.inputs[6], a), (mx.inputs[7], b)):
        if hasattr(v, 'is_linked'): nt.links.new(v, sock)
        elif isinstance(v, (int, float)): sock.default_value = v
        else: sock.default_value = (v[0], v[1], v[2], 1.0)
    return mx.outputs[2]

def glow_mat(name, strength=1.2, hot=0.0, hot_color=(1.0, 0.86, 0.8), soft=0.0):
    """Emission in the object's own colour (Object > Viewport Display > Color); the colour's alpha
    fades it. hot > 0 pushes the parts of the surface that face the camera toward hot_color, which
    reads as a glowing tube with a bright core. soft > 0 makes the silhouette edge fade out, so a
    sphere reads as a ball of light rather than a disc.
    Keep strength near 1 with the Standard view transform: above that a colour clips toward white and
    loses its hue. The glow round it comes from the bloom pass, not from a higher strength."""
    mat = bpy.data.materials.get(name)
    if mat: return mat
    mat, nt, out = _new_mat(name)
    oi = nt.nodes.new('ShaderNodeObjectInfo'); em = nt.nodes.new('ShaderNodeEmission'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader'); col = oi.outputs['Color']
    if hot > 0:
        lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
        inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(lw.outputs['Facing'], inv.inputs[1])
        pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; nt.links.new(inv.outputs[0], pw.inputs[0]); pw.inputs[1].default_value = 2.2
        mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; nt.links.new(pw.outputs[0], mu.inputs[0]); mu.inputs[1].default_value = hot
        col = _mix_rgb(nt, mu.outputs[0], col, hot_color)
    nt.links.new(col, em.inputs['Color']); em.inputs['Strength'].default_value = strength
    a = oi.outputs['Alpha']
    if soft > 0:
        lw2 = nt.nodes.new('ShaderNodeLayerWeight'); lw2.inputs['Blend'].default_value = 0.5
        i2 = nt.nodes.new('ShaderNodeMath'); i2.operation = 'SUBTRACT'; i2.inputs[0].default_value = 1.0; nt.links.new(lw2.outputs['Facing'], i2.inputs[1])
        p2 = nt.nodes.new('ShaderNodeMath'); p2.operation = 'POWER'; nt.links.new(i2.outputs[0], p2.inputs[0]); p2.inputs[1].default_value = soft
        m2 = nt.nodes.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; nt.links.new(p2.outputs[0], m2.inputs[0]); nt.links.new(a, m2.inputs[1]); a = m2.outputs[0]
    nt.links.new(a, mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    mat.surface_render_method = 'BLENDED'; mat.use_backface_culling = False
    return mat

def void_mat(name='VFX_void', rim_strength=1.3, body=(0.004, 0.0, 0.0)):
    """A dark body with a rim that lights up at grazing angles in the object's colour: a void sphere."""
    mat = bpy.data.materials.get(name)
    if mat: return mat
    mat, nt, out = _new_mat(name)
    oi = nt.nodes.new('ShaderNodeObjectInfo'); lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.22
    pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; nt.links.new(lw.outputs['Facing'], pw.inputs[0]); pw.inputs[1].default_value = 3.0
    em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(oi.outputs['Color'], em.inputs['Color']); em.inputs['Strength'].default_value = rim_strength
    dk = nt.nodes.new('ShaderNodeEmission'); dk.inputs['Color'].default_value = (*body, 1); dk.inputs['Strength'].default_value = 1.0
    mix = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(pw.outputs[0], mix.inputs[0]); nt.links.new(dk.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    return mat

def fog(name='VFX_fog', centre=(0, 0, 12), size=(120, 120, 40), color=(1.0, 0.08, 0.05), density=0.012, emission=0.0):
    """A box of thin coloured fog. Lights inside it bloom into the air around them (EEVEE volumetrics)."""
    mat, nt, out = _new_mat(name)
    pv = nt.nodes.new('ShaderNodeVolumePrincipled'); pv.inputs['Color'].default_value = (*color, 1); pv.inputs['Density'].default_value = density
    pv.inputs['Emission Color'].default_value = (*color, 1); pv.inputs['Emission Strength'].default_value = emission
    nt.links.new(pv.outputs[0], out.inputs['Volume'])
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    ob = _link(bpy.data.objects.new(name, me)); ob.location = centre; ob.scale = size; ob.display_type = 'WIRE'
    return ob

def fog_density(ob, seq):
    """Key the fog's density: [(frame, density)]."""
    node = ob.data.materials[0].node_tree.nodes['Principled Volume']
    for f, v in seq:
        node.inputs['Density'].default_value = v; node.inputs['Density'].keyframe_insert('default_value', frame=f)

# ------------------------------------------------------------------ meshes
def sphere_mesh(name, segs=48, rings=24):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return me

def torus_mesh(name, R=1.0, r=0.08, seg=96, tube=14, flat=1.0):
    """A ring in the XY plane. flat < 1 squashes the tube along Z (a band rather than a pipe)."""
    V = []; F = []
    for i in range(seg):
        a = i / seg * math.tau
        for j in range(tube):
            b = j / tube * math.tau; rr = R + r * math.cos(b)
            V.append((rr * math.cos(a), rr * math.sin(a), r * math.sin(b) * flat))
    for i in range(seg):
        for j in range(tube):
            a0 = i * tube + j; a1 = i * tube + (j + 1) % tube; b0 = ((i + 1) % seg) * tube + j; b1 = ((i + 1) % seg) * tube + (j + 1) % tube
            F.append((a0, b0, b1, a1))
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F)
    for p in me.polygons: p.use_smooth = True
    return me

def star_mesh(name, core=0.16):
    """A small 3D star: three thin spikes through one centre. It reads as a glint from any side."""
    V = []; F = []
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3; base = len(V)
        for s in (1, -1):
            p = [0, 0, 0]; p[ax] = s; V.append(tuple(p))
        for du, dv in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            p = [0, 0, 0]; p[u] = du * core; p[v] = dv * core; V.append(tuple(p))
        for k in range(4):
            F.append((base, base + 2 + k, base + 2 + (k + 1) % 4)); F.append((base + 1, base + 2 + (k + 1) % 4, base + 2 + k))
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F)
    return me

def streak_mesh(name, w=0.035):
    """A needle along Z, one unit long, pointed at both ends."""
    V = [(0, 0, 0.5), (0, 0, -0.5), (w, 0, 0), (0, w, 0), (-w, 0, 0), (0, -w, 0)]
    F = []
    for k in range(4):
        F.append((0, 2 + k, 2 + (k + 1) % 4)); F.append((1, 2 + (k + 1) % 4, 2 + k))
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F)
    return me

def shard_mesh(name, radius=1.0, facing=(0, -1, 0), arcs=3, seed=0, spread=(1.12, 1.7), width=(0.02, 0.15)):
    """Jagged lightning: flat, angular ribbons that arc round a centre, lying roughly in the plane
    that faces `facing` (pass the direction to the camera so they read from the film shot)."""
    rng = random.Random(seed)
    n = Vector(facing).normalized()
    ux = n.cross(Vector((0, 0, 1)));  ux = ux.normalized() if ux.length > 1e-4 else Vector((1, 0, 0))
    uy = ux.cross(n).normalized()
    V = []; F = []
    for a_i in range(arcs):
        a0 = rng.uniform(0, math.tau); span = rng.uniform(0.9, 2.3) * rng.choice((-1, 1)); steps = rng.randint(7, 12)
        rr = radius * rng.uniform(*spread); depth = rng.uniform(-0.35, 0.5) * radius
        pts = []
        for k in range(steps + 1):
            t = k / steps; ang = a0 + span * t + rng.uniform(-0.07, 0.07)
            rad = rr * (1 + rng.uniform(-0.12, 0.12)); wdt = radius * rng.uniform(*width) * math.sin(math.pi * t) ** 0.6 * rng.choice((0.25, 0.6, 1.0, 1.0))
            c = ux * math.cos(ang) * rad + uy * math.sin(ang) * rad + n * (depth + rng.uniform(-0.08, 0.08) * radius)
            rdir = (ux * math.cos(ang) + uy * math.sin(ang))
            pts.append((c - rdir * wdt, c + rdir * wdt))
        base = len(V)
        for a, b in pts: V.append(tuple(a)); V.append(tuple(b))
        for k in range(steps):
            i = base + 2 * k; F.append((i, i + 1, i + 3, i + 2))
        for _ in range(rng.randint(1, 3)):      # a spike off the side
            k = rng.randint(1, steps - 1); a, b = pts[k]; mid = (a + b) / 2; out = (mid - Vector((0, 0, 0))).normalized()
            tip = mid + out * radius * rng.uniform(0.18, 0.5) + ux * rng.uniform(-0.2, 0.2) * radius
            i = len(V); V += [tuple(a), tuple(b), tuple(tip)]; F.append((i, i + 1, i + 2))
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F)
    return me

# ------------------------------------------------------------------ pieces
def void_sphere(name, pos, radius, color=(1.0, 0.1, 0.06), f0=1, f1=10 ** 6, born=14, pulse=0.035, period=22):
    """A dark sphere with a glowing rim. It swells in over `born` frames with an overshoot, then breathes."""
    ob = _link(bpy.data.objects.new('VFX_' + name, sphere_mesh('VFX_' + name)))
    ob.data.materials.append(void_mat()); ob.location = pos; tint(ob, color); life(ob, f0, f1)
    seq = [(f0 - 1, (0, 0, 0), 'CONSTANT'), (f0, (0.02,) * 3, 'CUBIC_OUT'), (f0 + int(born * 0.7), (radius * 1.12,) * 3), (f0 + born, (radius,) * 3)]
    f = f0 + born + period // 2; k = 0
    while f < min(f1, 10 ** 5) - 2 and k < 400:
        s = radius * (1 + pulse * (1 if k % 2 == 0 else -1)); seq.append((f, (s, s, s))); f += period // 2; k += 1
    m.keys(ob, 'scale', seq)
    return ob

def ring(name, pos, radius, tube=0.07, color=(1.0, 0.3, 0.2), strength=1.25, f0=1, f1=10 ** 6, face_camera=True, tilt=(18, 0), spin=1.2, flat=0.7, snap=8):
    """A glowing ring. With face_camera it stays turned toward the lens, tipped by `tilt` degrees and
    slowly turning, so part of it passes behind whatever it surrounds. It snaps in from a larger size."""
    root = _link(bpy.data.objects.new('VFX_%s_root' % name, None)); root.location = pos; root.empty_display_size = 0.2
    if face_camera:
        c = root.constraints.new('COPY_ROTATION'); c.target = kit.CAMOBJ
    ob = _link(bpy.data.objects.new('VFX_' + name, torus_mesh('VFX_' + name, 1.0, tube, flat=flat)))
    ob.parent = root; ob.data.materials.append(glow_mat('VFX_ring_%g' % strength, strength, hot=0.15, hot_color=(1.0, 0.7, 0.6))); tint(ob, color, 0.0); life(ob, f0, f1)
    ob.rotation_euler = (math.radians(tilt[0]), math.radians(tilt[1]), 0)
    end = f1 if f1 < 10 ** 5 else f0 + 600
    m.keys(ob, 'rotation_euler', [(f0, ob.rotation_euler[2], 'LINEAR'), (end, ob.rotation_euler[2] + math.radians(spin) * (end - f0))], index=2)
    m.keys(ob, 'rotation_euler', [(f0, math.radians(tilt[0])), (f0 + (end - f0) // 2, math.radians(tilt[0] * 1.5)), (end, math.radians(tilt[0] * 0.7))], index=0)
    m.keys(ob, 'scale', [(f0 - 1, (0, 0, 0), 'CONSTANT'), (f0, (radius * 2.2,) * 3, 'EXPO_OUT'), (f0 + snap, (radius,) * 3)])
    alpha(ob, [(f0 - 1, 0.0, 'CONSTANT'), (f0, 0.0), (f0 + 3, 1.0)])
    return ob

def shock(name, pos, f, r0, r1, life_=22, color=(1.0, 0.3, 0.2), strength=1.3, tube=0.03, flat_on_ground=False, tilt=(0, 0)):
    """A shock ring: a thin ring that races outward and fades."""
    root = _link(bpy.data.objects.new('VFX_%s_root' % name, None)); root.location = pos
    if not flat_on_ground:
        c = root.constraints.new('COPY_ROTATION'); c.target = kit.CAMOBJ
    ob = _link(bpy.data.objects.new('VFX_' + name, torus_mesh('VFX_' + name, 1.0, tube, flat=0.6)))
    ob.parent = root; ob.rotation_euler = (math.radians(tilt[0]), math.radians(tilt[1]), 0)
    ob.data.materials.append(glow_mat('VFX_shock_%g' % strength, strength, hot=0.5, hot_color=(1.0, 0.75, 0.66))); tint(ob, color, 0.0); life(ob, f, f + life_)
    m.keys(ob, 'scale', [(f - 1, (0, 0, 0), 'CONSTANT'), (f, (r0,) * 3, 'EXPO_OUT'), (f + life_, (r1,) * 3)])
    alpha(ob, [(f - 1, 0.0, 'CONSTANT'), (f, 1.0), (f + int(life_ * 0.5), 0.8), (f + life_, 0.0)])
    return ob

def glow_ball(name, pos, f, r0, r1, life_=18, color=(1.0, 0.35, 0.25), strength=1.4):
    """A ball of light that swells and thins out: the body of an explosion."""
    ob = _link(bpy.data.objects.new('VFX_' + name, sphere_mesh('VFX_' + name, 32, 16)))
    ob.data.materials.append(glow_mat('VFX_ball_%g' % strength, strength, hot=0.6, hot_color=(1.0, 0.85, 0.75), soft=2.5)); ob.location = pos; tint(ob, color, 0.0); life(ob, f, f + life_)
    m.keys(ob, 'scale', [(f - 1, (0, 0, 0), 'CONSTANT'), (f, (r0,) * 3, 'EXPO_OUT'), (f + life_, (r1,) * 3)])
    alpha(ob, [(f - 1, 0.0, 'CONSTANT'), (f, 0.8), (f + int(life_ * 0.35), 0.5), (f + life_, 0.0)])
    return ob

def crackle(name, pos, radius, f0, f1, color=(1.0, 0.42, 0.32), strength=1.5, every=3, variants=5, arcs=3, facing=None, follow=None, seed=0):
    """Lightning that keeps re-striking round a point: several jagged shapes, one shown at a time,
    swapped every `every` frames. Returns the parent empty (move or scale it to move them all)."""
    root = _link(bpy.data.objects.new('VFX_%s_root' % name, None)); root.location = pos
    if follow is not None:
        c = root.constraints.new('COPY_LOCATION'); c.target = follow
    if facing is None:
        facing = (kit.CAMRIG.location - Vector(pos)) if kit.CAMRIG is not None else Vector((0, -1, 0))
    mat = glow_mat('VFX_shard_%g' % strength, strength)
    for v in range(variants):
        ob = _link(bpy.data.objects.new('VFX_%s_%d' % (name, v), shard_mesh('VFX_%s_%d' % (name, v), radius, facing, arcs, seed * 97 + v)))
        ob.parent = root; ob.data.materials.append(mat); tint(ob, color, 1.0)
        seq = [(1, True, 'CONSTANT')]
        for i, f in enumerate(range(f0, f1, every)):
            seq.append((f, (i % variants) != v, 'CONSTANT'))
        seq.append((f1, True, 'CONSTANT'))
        for prop in ('hide_render', 'hide_viewport'): m.keys(ob, prop, seq)
    return root

# ------------------------------------------------------------------ Geometry Nodes fields (no simulation, no cache)
def _points(name, n, centre, size, seed=0):
    """A mesh of n loose points in a box, each with a random phase, rate and size attribute."""
    rng = np.random.default_rng(seed)
    P = (rng.random((n, 3)) - 0.5) * np.array(size)
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, p)) for p in P], [], [])
    for attr, lo, hi in (('phase', 0.0, 1.0), ('rate', 0.6, 1.5), ('size', 0.4, 1.3)):
        a = me.attributes.new(attr, 'FLOAT', 'POINT'); a.data.foreach_set('value', rng.uniform(lo, hi, n).astype(np.float32))
    ob = _link(bpy.data.objects.new(name, me)); ob.location = centre
    return ob

def _math(ng, op, a=None, b=None):
    nd = ng.nodes.new('ShaderNodeMath'); nd.operation = op
    for i, v in enumerate((a, b)):
        if v is None: continue
        if hasattr(v, 'is_linked'): ng.links.new(v, nd.inputs[i])
        else: nd.inputs[i].default_value = v
    return nd.outputs[0]

def _attr(ng, name):
    nd = ng.nodes.new('GeometryNodeInputNamedAttribute'); nd.data_type = 'FLOAT'; nd.inputs['Name'].default_value = name
    return nd.outputs['Attribute']

def _field_tree(name, inst, mode, height, speed, scale):
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    gi = ng.nodes.new('NodeGroupInput'); go = ng.nodes.new('NodeGroupOutput')
    time = ng.nodes.new('GeometryNodeInputSceneTime').outputs['Frame']
    phase, rate, size = _attr(ng, 'phase'), _attr(ng, 'rate'), _attr(ng, 'size')
    oi = ng.nodes.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = inst
    setp = ng.nodes.new('GeometryNodeSetPosition'); iop = ng.nodes.new('GeometryNodeInstanceOnPoints')
    cz = ng.nodes.new('ShaderNodeCombineXYZ'); cs = ng.nodes.new('ShaderNodeCombineXYZ')
    if mode == 'rise':
        # each point travels up through `height` over and over; it swells in and out at the ends
        t = _math(ng, 'FRACT', _math(ng, 'ADD', _math(ng, 'MULTIPLY', _math(ng, 'MULTIPLY', time, speed / height), rate), phase))
        ng.links.new(_math(ng, 'MULTIPLY', t, height), cz.inputs['Z'])
        env = _math(ng, 'SINE', _math(ng, 'MULTIPLY', t, math.pi))
        w = _math(ng, 'MULTIPLY', _math(ng, 'MULTIPLY', env, size), scale[0]); l = _math(ng, 'MULTIPLY', _math(ng, 'MULTIPLY', env, size), scale[1])
        ng.links.new(w, cs.inputs['X']); ng.links.new(w, cs.inputs['Y']); ng.links.new(l, cs.inputs['Z'])
    else:
        # 'twinkle': points drift slowly and flare on and off, each on its own beat
        t = _math(ng, 'FRACT', _math(ng, 'ADD', _math(ng, 'MULTIPLY', _math(ng, 'MULTIPLY', time, speed / max(height, 1e-3)), rate), phase))
        ng.links.new(_math(ng, 'MULTIPLY', t, height), cz.inputs['Z'])
        tw = _math(ng, 'MAXIMUM', _math(ng, 'SINE', _math(ng, 'ADD', _math(ng, 'MULTIPLY', _math(ng, 'MULTIPLY', time, 0.35), rate), _math(ng, 'MULTIPLY', phase, 40.0))), 0.0)
        s = _math(ng, 'MULTIPLY', _math(ng, 'MULTIPLY', _math(ng, 'MULTIPLY', tw, tw), size), scale[0])
        s = _math(ng, 'MULTIPLY', s, _math(ng, 'SINE', _math(ng, 'MULTIPLY', t, math.pi)))
        for ax in 'XYZ': ng.links.new(s, cs.inputs[ax])
        rot = ng.nodes.new('ShaderNodeCombineXYZ')
        ng.links.new(_math(ng, 'MULTIPLY', phase, 19.0), rot.inputs['X']); ng.links.new(_math(ng, 'MULTIPLY', rate, 7.0), rot.inputs['Y'])
        ng.links.new(_math(ng, 'ADD', _math(ng, 'MULTIPLY', phase, 31.0), _math(ng, 'MULTIPLY', time, 0.03)), rot.inputs['Z'])
        ng.links.new(rot.outputs[0], iop.inputs['Rotation'])
    ng.links.new(gi.outputs[0], setp.inputs['Geometry']); ng.links.new(cz.outputs[0], setp.inputs['Offset'])
    ng.links.new(setp.outputs[0], iop.inputs['Points']); ng.links.new(oi.outputs['Geometry'], iop.inputs['Instance'])
    ng.links.new(cs.outputs[0], iop.inputs['Scale']); ng.links.new(iop.outputs[0], go.inputs[0])
    return ng

def streak_field(name, centre, size, n=260, height=26.0, speed=0.9, width=1.0, length=3.2, color=(1.0, 0.16, 0.1), strength=1.2, seed=1, f0=1, f1=10 ** 6):
    """Thin needles of light rising through a box, forever (Geometry Nodes, stateless). speed is in
    studs per frame. Fade the whole field with alpha() on the returned object."""
    inst = bpy.data.objects.new('VFX_%s_inst' % name, streak_mesh('VFX_%s_inst' % name)); inst.data.materials.append(glow_mat('VFX_streak_%g' % strength, strength))
    ob = _points('VFX_' + name, n, centre, (size[0], size[1], 0.01), seed)
    ob.data.materials.append(glow_mat('VFX_streak_%g' % strength, strength))
    md = ob.modifiers.new('field', 'NODES'); md.node_group = _field_tree('VFX_%s_tree' % name, inst, 'rise', height, speed, (width, length))
    tint(ob, color, 1.0)
    if f1 < 10 ** 5 or f0 > 1: life(ob, f0, f1)
    return ob

def spark_field(name, centre, size, n=120, drift=6.0, speed=0.05, scale=0.45, color=(1.0, 0.5, 0.4), strength=1.4, seed=2, f0=1, f1=10 ** 6):
    """Small 3D stars that hang in a box, drifting up slowly and flaring on and off."""
    inst = bpy.data.objects.new('VFX_%s_inst' % name, star_mesh('VFX_%s_inst' % name)); inst.data.materials.append(glow_mat('VFX_spark_%g' % strength, strength))
    ob = _points('VFX_' + name, n, centre, size, seed)
    ob.data.materials.append(glow_mat('VFX_spark_%g' % strength, strength))
    md = ob.modifiers.new('field', 'NODES'); md.node_group = _field_tree('VFX_%s_tree' % name, inst, 'twinkle', drift, speed, (scale, scale))
    tint(ob, color, 1.0)
    if f1 < 10 ** 5 or f0 > 1: life(ob, f0, f1)
    return ob

# ------------------------------------------------------------------ props, lights, look
def glow_box(name, pos, size=1.0, color=(0.15, 0.35, 1.0), strength=1.3):
    """A glowing block (debris, a crystal, a contrast colour in the frame)."""
    me = bpy.data.meshes.new('VFX_' + name); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(me); bm.free()
    ob = _link(bpy.data.objects.new('VFX_' + name, me)); ob.data.materials.append(glow_mat('VFX_box_%g' % strength, strength, hot=0.5, hot_color=(0.75, 0.88, 1.0)))
    ob.location = pos; ob.scale = (size,) * 3 if isinstance(size, (int, float)) else size; tint(ob, color, 1.0)
    return ob

def orbit(ob, centre, radius, f0, f1, turns=1.0, height=0.0, bob=0.6, phase=0.0, tilt=0.3, step=3):
    """Carry an object round a point (keys every `step` frames) while it tumbles."""
    c = Vector(centre); seqp = []; seqr = []
    for f in list(range(f0, f1, step)) + [f1]:
        t = (f - f0) / max(f1 - f0, 1); a = phase + turns * math.tau * t
        seqp.append((f, (c.x + radius * math.cos(a), c.y + radius * math.sin(a) * (1 - tilt), c.z + height + bob * math.sin(a * 1.7 + phase))))
        seqr.append((f, (a * 1.3, a * 0.9 + phase, a * 0.6)))
    m.keys(ob, 'location', seqp); m.keys(ob, 'rotation_euler', seqr)

def flicker(light_ob, strength=0.25, scale=3.0, seed=0):
    """Make a light's power waver (noise on its energy curve)."""
    for fc in m.fcurves(light_ob.data):
        if fc.data_path == 'energy':
            md = fc.modifiers.new('NOISE'); md.blend_type = 'MULTIPLY'; md.strength = strength; md.scale = scale; md.phase = seed * 37.0; md.offset = 0.0
            try: md.depth = 1
            except Exception: pass

def look(bloom=(0.55, 0.8, 0.55), transform='Standard', contrast='None', exposure=0.0, volumetrics=True, raytrace=True, shutter=0.5, samples=24):
    """Render look for glowing 3D effects: the Standard view transform (colours stay as saturated as
    they were set; use 'AgX' for a softer, filmic roll-off to white), volumetric fog, optional
    ray-traced reflections, motion blur, and a wide bloom. bloom = (threshold, strength, size)."""
    sc = bpy.context.scene
    try:
        sc.view_settings.view_transform = transform; sc.view_settings.look = contrast
    except Exception:
        pass
    sc.view_settings.exposure = exposure
    sc.eevee.taa_render_samples = samples
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = shutter; sc.render.motion_blur_position = 'START'
    for k, v in (('use_raytracing', raytrace), ('use_volumetric_shadows', False), ('volumetric_tile_size', '8'), ('volumetric_samples', 64), ('volumetric_end', 400.0)):
        try: setattr(sc.eevee, k, v)
        except Exception: pass
    ng = bpy.data.node_groups.new('MeshFXLook', 'CompositorNodeTree')
    sc.compositing_node_group = ng; sc.render.use_compositing = True
    rl = ng.nodes.new('CompositorNodeRLayers'); gl = ng.nodes.new('CompositorNodeGlare'); out = ng.nodes.new('NodeGroupOutput')
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    gl.inputs['Type'].default_value = 'Bloom'
    gl.inputs['Threshold'].default_value = bloom[0]; gl.inputs['Strength'].default_value = bloom[1]; gl.inputs['Size'].default_value = bloom[2]
    ng.links.new(rl.outputs['Image'], gl.inputs['Image']); ng.links.new(gl.outputs['Image'], out.inputs[0])
    try: sc.render.compositor_device = 'GPU'
    except Exception: pass

# ================================================================== more pieces: crystals, blades, pillars, comets, bursts, wind
def cone_mesh(name, sides=6, jag=0.18, seed=0):
    """A crystal spike: base radius 1 on the ground, tip at z = 1, slightly irregular."""
    rng = random.Random(seed); V = [(rng.uniform(-jag, jag) * 0.5, rng.uniform(-jag, jag) * 0.5, 1.0)]
    for i in range(sides):
        a = i / sides * math.tau; r = 1.0 + rng.uniform(-jag, jag); V.append((r * math.cos(a), r * math.sin(a), 0.0))
    F = [(0, 1 + i, 1 + (i + 1) % sides) for i in range(sides)] + [tuple(range(sides, 0, -1))]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F)
    return me

def blade_mesh(name, w=0.16, t=0.04, guard=0.22):
    """A sword of light along +Z, one unit long (tip at z = 1)."""
    V = [(0, 0, 1.0), (w, 0, guard), (0, t, guard), (-w, 0, guard), (0, -t, guard), (0, 0, 0.0),
         (w * 1.9, 0, guard), (-w * 1.9, 0, guard), (0, 0, guard + 0.05), (0, 0, guard - 0.05)]
    F = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4), (6, 8, 7), (6, 7, 9)]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F)
    return me

def cyl_mesh(name, seg=40, rings=1):
    """An open tube of radius 1 from z = 0 to z = 1."""
    V = []; F = []
    for j in range(rings + 1):
        for i in range(seg):
            a = i / seg * math.tau; V.append((math.cos(a), math.sin(a), j / rings))
    for j in range(rings):
        for i in range(seg):
            a = j * seg + i; b = j * seg + (i + 1) % seg; F.append((a, b, b + seg, a + seg))
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F)
    for p in me.polygons: p.use_smooth = True
    return me

def helix_mesh(name, turns=2.5, width=0.14, seg=140, flare=0.6, phase=0.0):
    """A ribbon winding up round the Z axis from z = 0 to z = 1; radius grows from 1 by `flare`."""
    V = []; F = []
    for i in range(seg + 1):
        t = i / seg; a = phase + t * turns * math.tau; r = 1.0 + flare * t; w = width * math.sin(math.pi * t) ** 0.5
        V.append((r * math.cos(a), r * math.sin(a), t - w)); V.append((r * math.cos(a), r * math.sin(a), t + w))
    for i in range(seg):
        F.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F)
    for p in me.polygons: p.use_smooth = True
    return me

def arc_mesh(name, span=2.4, w=0.16, seg=40):
    """A crescent in the XY plane (radius 1): a slash."""
    V = []; F = []
    for i in range(seg + 1):
        t = i / seg; a = -span / 2 + span * t; ww = w * math.sin(math.pi * t)
        V.append(((1 - ww) * math.cos(a), (1 - ww) * math.sin(a), 0)); V.append(((1 + ww * 0.4) * math.cos(a), (1 + ww * 0.4) * math.sin(a), 0))
    for i in range(seg):
        F.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F)
    return me

def _aim(ob, direction):
    """Turn an object so its +Z points along a direction."""
    ob.rotation_euler = Vector(direction).normalized().to_track_quat('Z', 'Y').to_euler()

def spikes(name, pos, f, n=7, spread=1.6, height=(2.0, 4.5), radius=(0.35, 0.7), color=(0.45, 0.85, 1.0), strength=1.15,
           lean=0.45, stagger=4, hold=10 ** 6, shatter=5, towards=None, seed=0):
    """Crystals that punch up out of the ground round a point, leaning outward (or along `towards`).
    They stand until frame f + hold, then drop back in `shatter` frames (pair with burst() for shards)."""
    rng = random.Random(seed * 131 + 7); made = []
    mat = glow_mat('VFX_crystal_%g' % strength, strength, hot=0.55, hot_color=(0.9, 0.97, 1.0))
    for i in range(n):
        a = rng.uniform(0, math.tau); d = rng.uniform(0.1, 1.0) * spread
        ob = _link(bpy.data.objects.new('VFX_%s_%d' % (name, i), cone_mesh('VFX_%s_%d' % (name, i), rng.choice((4, 5, 6)), 0.2, seed * 31 + i)))
        ob.data.materials.append(mat); tint(ob, color, 1.0)
        ob.location = (pos[0] + math.cos(a) * d, pos[1] + math.sin(a) * d, pos[2] - 0.1)
        out = Vector((math.cos(a), math.sin(a), 0)) * lean * rng.uniform(0.3, 1.0)
        if towards is not None: out = out * 0.5 + Vector(towards).normalized() * lean
        _aim(ob, Vector((out.x, out.y, 1.0)))
        r = rng.uniform(*radius); h = rng.uniform(*height) * (1.25 if i == 0 else 1.0); fa = f + rng.randint(0, stagger)
        seq = [(fa - 1, (0, 0, 0), 'CONSTANT'), (fa, (r * 0.6, r * 0.6, 0.05), 'EXPO_OUT'), (fa + 4, (r, r, h * 1.12)), (fa + 8, (r, r, h))]
        if hold < 10 ** 5:
            seq += [(f + hold, (r, r, h), 'QUAD_IN'), (f + hold + shatter, (r * 0.2, r * 0.2, 0.0))]
        m.keys(ob, 'scale', seq); life(ob, fa, f + hold + shatter if hold < 10 ** 5 else 10 ** 6)
        made.append(ob)
    return made

def pillar(name, pos, f, radius=2.0, height=60.0, life_=20, color=(1.0, 0.8, 0.4), strength=1.4, rise=3, down=False):
    """A column of light: a hot core inside a soft sleeve. It slams open, holds, and thins to a line.
    down=True strikes from the sky; otherwise it erupts from the ground."""
    made = []
    for k, (rr, st, sf, a0) in enumerate(((1.0, strength, 1.6, 0.55), (0.45, strength * 1.15, 0.0, 1.0))):
        ob = _link(bpy.data.objects.new('VFX_%s_%d' % (name, k), cyl_mesh('VFX_%s_%d' % (name, k))))
        ob.data.materials.append(glow_mat('VFX_pillar_%g_%g' % (st, sf), st, hot=0.7, hot_color=(1.0, 0.96, 0.9), soft=sf))
        ob.location = pos; tint(ob, color, 0.0); life(ob, f, f + life_)
        r = radius * rr
        if down:
            m.keys(ob, 'location', [(f, (pos[0], pos[1], pos[2] + height), 'EXPO_OUT'), (f + rise, tuple(pos))])
        m.keys(ob, 'scale', [(f - 1, (0, 0, 0), 'CONSTANT'), (f, (r * 0.3, r * 0.3, height * (1.0 if down else 0.05)), 'EXPO_OUT'), (f + rise, (r * 1.25, r * 1.25, height)),
                             (f + rise + 3, (r, r, height)), (f + int(life_ * 0.6), (r * 0.8, r * 0.8, height), 'QUAD_IN'), (f + life_, (0.02, 0.02, height))])
        alpha(ob, [(f - 1, 0.0, 'CONSTANT'), (f, a0), (f + int(life_ * 0.6), a0), (f + life_, 0.0)])
        made.append(ob)
    return made

def comet(name, f0, f1, p0, p1, height=6.0, radius=0.7, color=(1.0, 0.45, 0.12), strength=1.5, tail=6, gap=1):
    """A ball of fire thrown from p0 to p1 on an arc, dragging a tail of smaller balls behind it."""
    p0 = Vector(p0); p1 = Vector(p1); n = max(f1 - f0, 1); made = []
    for k in range(tail + 1):
        ob = _link(bpy.data.objects.new('VFX_%s_%d' % (name, k), sphere_mesh('VFX_%s_%d' % (name, k), 20, 10)))
        ob.data.materials.append(glow_mat('VFX_comet_%g' % strength, strength, hot=0.8, hot_color=(1.0, 0.92, 0.7), soft=1.2 if k else 0.0))
        tint(ob, color, 1.0 if k == 0 else 0.7 * (1 - k / (tail + 1))); d = k * gap
        life(ob, f0 + d, f1 + d)
        seq = []
        for f in range(f0, f1 + 1):
            t = (f - f0) / n; p = p0.lerp(p1, t); p.z += 4 * height * t * (1 - t); seq.append((f + d, tuple(p), 'LINEAR'))
        m.keys(ob, 'location', seq)
        r = radius * (1.0 if k == 0 else 0.95 * (1 - k / (tail + 1.5)))
        m.keys(ob, 'scale', [(f0 + d, (r,) * 3), (f1 + d, (r * 1.1,) * 3)])
        made.append(ob)
    return made

def _burst_tree(name, inst, f0, life_, speed, gravity, scale):
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    gi = ng.nodes.new('NodeGroupInput'); go = ng.nodes.new('NodeGroupOutput')
    time = ng.nodes.new('GeometryNodeInputSceneTime').outputs['Frame']
    rate, size, phase = _attr(ng, 'rate'), _attr(ng, 'size'), _attr(ng, 'phase')
    dn = ng.nodes.new('GeometryNodeInputNamedAttribute'); dn.data_type = 'FLOAT_VECTOR'; dn.inputs['Name'].default_value = 'dir'
    tl = _math(ng, 'MINIMUM', _math(ng, 'MAXIMUM', _math(ng, 'SUBTRACT', time, float(f0)), 0.0), float(life_))      # frames since the burst
    t = _math(ng, 'DIVIDE', tl, float(life_))
    # distance eases out (air drag): speed * life * (1 - (1 - t)^2) / 2 ... kept simple and stable
    ease = _math(ng, 'SUBTRACT', 1.0, _math(ng, 'POWER', _math(ng, 'SUBTRACT', 1.0, t), 2.2))
    dist = _math(ng, 'MULTIPLY', _math(ng, 'MULTIPLY', ease, rate), speed * life_ * 0.45)
    sc = ng.nodes.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; ng.links.new(dn.outputs['Attribute'], sc.inputs[0]); ng.links.new(dist, sc.inputs[3])
    gz = ng.nodes.new('ShaderNodeCombineXYZ'); ng.links.new(_math(ng, 'MULTIPLY', _math(ng, 'MULTIPLY', tl, tl), -0.5 * gravity), gz.inputs['Z'])
    ad = ng.nodes.new('ShaderNodeVectorMath'); ad.operation = 'ADD'; ng.links.new(sc.outputs[0], ad.inputs[0]); ng.links.new(gz.outputs[0], ad.inputs[1])
    setp = ng.nodes.new('GeometryNodeSetPosition'); iop = ng.nodes.new('GeometryNodeInstanceOnPoints')
    oi = ng.nodes.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = inst
    s = _math(ng, 'MULTIPLY', _math(ng, 'MULTIPLY', _math(ng, 'POWER', _math(ng, 'SUBTRACT', 1.0, t), 0.7), size), scale)
    cs = ng.nodes.new('ShaderNodeCombineXYZ')
    for ax in 'XYZ': ng.links.new(s, cs.inputs[ax])
    rot = ng.nodes.new('ShaderNodeCombineXYZ')
    ng.links.new(_math(ng, 'ADD', _math(ng, 'MULTIPLY', phase, 19.0), _math(ng, 'MULTIPLY', tl, 0.21)), rot.inputs['X'])
    ng.links.new(_math(ng, 'ADD', _math(ng, 'MULTIPLY', rate, 7.0), _math(ng, 'MULTIPLY', tl, 0.17)), rot.inputs['Y'])
    ng.links.new(_math(ng, 'MULTIPLY', phase, 31.0), rot.inputs['Z'])
    ng.links.new(gi.outputs[0], setp.inputs['Geometry']); ng.links.new(ad.outputs[0], setp.inputs['Offset'])
    ng.links.new(setp.outputs[0], iop.inputs['Points']); ng.links.new(oi.outputs['Geometry'], iop.inputs['Instance'])
    ng.links.new(cs.outputs[0], iop.inputs['Scale']); ng.links.new(rot.outputs[0], iop.inputs['Rotation']); ng.links.new(iop.outputs[0], go.inputs[0])
    return ng

_INST = {}
def _inst(kind):
    if kind not in _INST:
        me = {'star': star_mesh, 'needle': streak_mesh}.get(kind, lambda n: cone_mesh(n, 3, 0.3, 5))('VFX_inst_' + kind)
        _INST[kind] = bpy.data.objects.new('VFX_inst_' + kind, me)
    return _INST[kind]

def burst(name, f, pos, n=60, speed=0.9, gravity=0.02, life_=22, size=0.35, color=(1.0, 0.6, 0.3), strength=1.4, up=0.4, aim=None, spread=1.0, kind='star', seed=0):
    """A spray of sparks or shards thrown from a point at frame f: one object, n pieces (Geometry Nodes).
    speed in studs per frame, gravity in studs per frame squared. kind: 'star', 'shard' or 'needle'."""
    rng = np.random.default_rng(seed + 17)
    D = rng.normal(size=(n, 3)); D[:, 2] += up
    if aim is not None: D = D * spread + np.array(Vector(aim).normalized()) * 1.6
    D /= np.linalg.norm(D, axis=1, keepdims=True) + 1e-9
    me = bpy.data.meshes.new('VFX_' + name); me.from_pydata([(0.0, 0.0, 0.0)] * n, [], [])
    a = me.attributes.new('dir', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', D.astype(np.float32).ravel())
    for attr, lo, hi in (('phase', 0.0, 1.0), ('rate', 0.35, 1.2), ('size', 0.4, 1.3)):
        b = me.attributes.new(attr, 'FLOAT', 'POINT'); b.data.foreach_set('value', rng.uniform(lo, hi, n).astype(np.float32))
    mat = glow_mat('VFX_burst_%g' % strength, strength); inst = _inst(kind)
    if not inst.data.materials: inst.data.materials.append(mat)
    ob = _link(bpy.data.objects.new('VFX_' + name, me)); ob.location = pos; ob.data.materials.append(mat)
    md = ob.modifiers.new('burst', 'NODES'); md.node_group = _burst_tree('VFX_%s_tree' % name, inst, f, life_, speed, gravity, size)
    tint(ob, color, 1.0); life(ob, f, f + life_); alpha(ob, [(f, 1.0), (f + int(life_ * 0.6), 1.0), (f + life_, 0.0)])
    return ob

def helix(name, pos, radius, height, f0, f1, color=(0.7, 0.95, 1.0), strength=1.1, ribbons=3, spin=14.0, rise=10):
    """A whirlwind: ribbons of light winding up round a point, turning fast. Returns its parent empty."""
    root = _link(bpy.data.objects.new('VFX_%s_root' % name, None)); root.location = pos
    mat = glow_mat('VFX_wind_%g' % strength, strength, hot=0.15, hot_color=(0.9, 0.97, 1.0))
    for k in range(ribbons):
        ob = _link(bpy.data.objects.new('VFX_%s_%d' % (name, k), helix_mesh('VFX_%s_%d' % (name, k), 2.2 + 0.5 * k, 0.028 + 0.014 * k, 140, 0.5 + 0.25 * k, k * math.tau / ribbons)))
        ob.parent = root; ob.data.materials.append(mat); tint(ob, color, 0.0); life(ob, f0, f1)
        r = radius * (1 - 0.22 * k); sgn = 1 if k % 2 == 0 else 1.25
        m.keys(ob, 'scale', [(f0 - 1, (0, 0, 0), 'CONSTANT'), (f0, (r * 0.3, r * 0.3, 0.2), 'CUBIC_OUT'), (f0 + rise, (r, r, height)), (f1 - 6, (r * 1.1, r * 1.1, height * 1.05), 'QUAD_IN'), (f1, (r * 1.8, r * 1.8, height * 0.2))])
        m.keys(ob, 'rotation_euler', [(f0, 0.0, 'LINEAR'), (f1, math.radians(spin * sgn) * (f1 - f0))], index=2)
        alpha(ob, [(f0 - 1, 0.0, 'CONSTANT'), (f0, 0.0), (f0 + 4, 0.9), (f1 - 5, 0.9), (f1, 0.0)])
    return root

def slash(name, pos, f, radius=2.2, color=(1.0, 0.9, 0.5), strength=1.5, life_=7, roll=0.0, tilt=(0, 0), sweep=140.0):
    """A crescent of light that whips round and fades: the arc of a blow. It faces the camera."""
    root = _link(bpy.data.objects.new('VFX_%s_root' % name, None)); root.location = pos
    c = root.constraints.new('COPY_ROTATION'); c.target = kit.CAMOBJ
    ob = _link(bpy.data.objects.new('VFX_' + name, arc_mesh('VFX_' + name))); ob.parent = root
    ob.data.materials.append(glow_mat('VFX_slash_%g' % strength, strength, hot=0.5, hot_color=(1.0, 1.0, 0.95))); tint(ob, color, 0.0); life(ob, f, f + life_)
    ob.rotation_euler = (math.radians(tilt[0]), math.radians(tilt[1]), math.radians(roll))
    m.keys(ob, 'rotation_euler', [(f, math.radians(roll - sweep / 2), 'CUBIC_OUT'), (f + life_, math.radians(roll + sweep / 2))], index=2)
    m.keys(ob, 'scale', [(f - 1, (0, 0, 0), 'CONSTANT'), (f, (radius * 0.8,) * 3, 'CUBIC_OUT'), (f + life_, (radius * 1.25,) * 3)])
    alpha(ob, [(f - 1, 0.0, 'CONSTANT'), (f, 1.0), (f + life_ - 3, 0.8), (f + life_, 0.0)])
    return ob

def blade(name, pos, direction, length=3.0, color=(0.4, 1.0, 0.7), strength=1.4):
    """A sword of light at pos, pointing along direction. Key its location/rotation/scale yourself."""
    ob = _link(bpy.data.objects.new('VFX_' + name, blade_mesh('VFX_' + name)))
    ob.data.materials.append(glow_mat('VFX_blade_%g' % strength, strength, hot=0.6, hot_color=(0.95, 1.0, 0.97)))
    ob.location = pos; ob.scale = (length,) * 3; _aim(ob, direction); tint(ob, color, 1.0)
    return ob

def rocks(name, f, pos, n=8, speed=(0.25, 0.6), size=(0.3, 0.9), life_=34, up=1.4, gravity=0.03, glow=None, seed=0):
    """Chunks thrown up from a point on real arcs, tumbling, landing and lying still. glow=(rgb) makes them embers of that colour."""
    rng = random.Random(seed * 53 + 3); made = []
    mat = m._pmat('VFX_rock', (0.05, 0.045, 0.05), 0.8) if glow is None else glow_mat('VFX_rockglow', 1.2, hot=0.4)
    for i in range(n):
        me = bpy.data.meshes.new('VFX_%s_%d' % (name, i)); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(me); bm.free(); me.materials.append(mat)
        ob = _link(bpy.data.objects.new('VFX_%s_%d' % (name, i), me)); s = rng.uniform(*size); ob.scale = (s, s * rng.uniform(0.6, 1.2), s * rng.uniform(0.5, 1.0))
        if glow is not None: tint(ob, glow, 1.0)
        a = rng.uniform(0, math.tau); v = Vector((math.cos(a), math.sin(a), up * rng.uniform(0.7, 1.3))) * rng.uniform(*speed)
        seq = []; p0 = Vector(pos); land = None
        for k in range(0, life_ + 1, 2):
            p = p0 + v * k + Vector((0, 0, -0.5 * gravity * k * k))
            if p.z < s * 0.3 and k > 2:
                p.z = s * 0.3; seq.append((f + k, tuple(p))); land = k; break
            seq.append((f + k, tuple(p), 'LINEAR'))
        m.keys(ob, 'location', seq); kk = land or life_
        m.keys(ob, 'rotation_euler', [(f, (0, 0, 0), 'LINEAR'), (f + kk, (rng.uniform(-6, 6), rng.uniform(-6, 6), rng.uniform(-6, 6)))])
        for prop in ('hide_render', 'hide_viewport'): m.keys(ob, prop, [(1, True, 'CONSTANT'), (f, False, 'CONSTANT')])
        made.append(ob)
    return made

def zap(name, p0, p1, f, life_=5, color=(1.0, 0.9, 0.45), strength=1.6, width=0.22, kinks=7, seed=0):
    """One stroke of lightning between two points: a jagged ribbon that flashes and thins out."""
    rng = random.Random(seed * 71 + 5); p0 = Vector(p0); p1 = Vector(p1); d = p1 - p0; L = d.length or 1.0
    side = d.cross(Vector((0, -1, 0.2))); side = side.normalized() if side.length > 1e-4 else Vector((0, 0, 1))
    V = []; F = []
    for k in range(kinks + 1):
        t = k / kinks; c = p0 + d * t
        if 0 < k < kinks: c += side * rng.uniform(-1, 1) * L * 0.07 + Vector((0, rng.uniform(-1, 1), 0)) * L * 0.03
        w = width * (0.25 + math.sin(math.pi * t)) * rng.uniform(0.6, 1.2)
        V.append(tuple(c - side * w)); V.append(tuple(c + side * w))
    for k in range(kinks): F.append((2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1))
    me = bpy.data.meshes.new('VFX_' + name); me.from_pydata(V, [], F)
    ob = _link(bpy.data.objects.new('VFX_' + name, me)); ob.data.materials.append(glow_mat('VFX_zap_%g' % strength, strength, hot=0.5, hot_color=(1, 1, 1)))
    tint(ob, color, 0.0); life(ob, f, f + life_)
    alpha(ob, [(f - 1, 0.0, 'CONSTANT'), (f, 1.0), (f + 2, 0.9), (f + life_, 0.0)])
    return ob

def held(name, anchor, f0, f1, r0, r1, color, strength=1.4, peak=0.95):
    """A ball of light that stays on a moving anchor (a hand, a chest) and grows from r0 to r1."""
    ob = _link(bpy.data.objects.new('VFX_' + name, sphere_mesh('VFX_' + name, 24, 12)))
    ob.data.materials.append(glow_mat('VFX_held_%g' % strength, strength, hot=0.7, hot_color=(1.0, 0.95, 0.85), soft=1.4))
    c = ob.constraints.new('COPY_LOCATION'); c.target = anchor; tint(ob, color, 0.0); life(ob, f0, f1)
    seq = []; k = 0
    for f in list(range(f0, f1, 4)) + [f1]:
        t = (f - f0) / max(f1 - f0, 1); r = (r0 + (r1 - r0) * t) * (1.1 if k % 2 else 0.92); seq.append((f, (r, r, r))); k += 1
    m.keys(ob, 'scale', seq); alpha(ob, [(f0 - 1, 0.0, 'CONSTANT'), (f0, 0.0), (f0 + 5, peak), (f1 - 3, peak), (f1, 0.0)])
    return ob
