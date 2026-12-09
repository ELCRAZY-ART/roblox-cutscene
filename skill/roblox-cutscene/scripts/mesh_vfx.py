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
