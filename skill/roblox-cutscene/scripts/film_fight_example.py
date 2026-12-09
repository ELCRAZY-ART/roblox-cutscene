# film_fight_example.py - a worked example: a 30 second two-player fight (900 frames at 30 fps).
# A fights with Blue, Red, Hollow Purple and a Black Flash; B with a gold beam and a falling sun.
# A film module needs two functions: build_env() and build_film(*rigs). build.py calls both.
# Fight axis is X: A starts at x = -11 facing +X, B at x = +11 facing -X.
import bpy, math, random, sys, os
from mathutils import Vector
import fxh as m
import kit
from kit import run, walk, toss, getup, fx, pop, orb, streaks, beam, puffs, light, cam, shake, overlay, pose, move, jitter, sparks, spiral_in, vortex, lightning, flare, blast, beam_rings

R = random.Random(11)
V = Vector
END = 900

# ================================================================== environment
def build_env():
    sc = m.setup_scene(fps=30, frame_end=END, res=(1280, 720))
    if sc.camera: bpy.data.objects.remove(sc.camera, do_unlink=True)
    kit.make_camera()
    env = m._coll('Environment')
    # sky: dusk gradient
    w = sc.world; nt = w.node_tree; bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); ramp = nt.nodes.new('ShaderNodeValToRGB')
    ma = nt.nodes.new('ShaderNodeMath'); ma.operation = 'MULTIPLY_ADD'; ma.inputs[1].default_value = 0.5; ma.inputs[2].default_value = 0.5
    nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], ma.inputs[0]); nt.links.new(ma.outputs[0], ramp.inputs['Fac'])
    e = ramp.color_ramp.elements
    e[0].position = 0.0; e[0].color = (0.02, 0.012, 0.03, 1)
    e[1].position = 1.0; e[1].color = (0.012, 0.018, 0.09, 1)
    for pos, colr in ((0.5, (0.85, 0.22, 0.06, 1)), (0.56, (0.42, 0.10, 0.22, 1)), (0.7, (0.06, 0.04, 0.2, 1))):
        k = e.new(pos); k.color = colr
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color']); bg.inputs[1].default_value = 1.0
    sun = bpy.data.objects['Sun']; sun.data.energy = 2.6; sun.data.color = (1.0, 0.62, 0.42)
    sun.rotation_euler = (math.radians(68), 0, math.radians(-125)); sun.data.angle = math.radians(3)
    fill = bpy.data.lights.new('Fill', 'SUN'); fill.energy = 0.7; fill.color = (0.45, 0.55, 1.0)
    fo = bpy.data.objects.new('Fill', fill); env.objects.link(fo); fo.rotation_euler = (math.radians(55), 0, math.radians(60))
    try: fill.use_shadow = False
    except Exception: pass
    # ground: replace the baseplate look with dark stone
    g = bpy.data.objects['Ground']; g.scale = (6, 6, 1)
    gm = bpy.data.materials['Baseplate']; gnt = gm.node_tree; b = gnt.nodes['Principled BSDF']
    ch = gnt.nodes['Checker Texture']; ch.inputs['Scale'].default_value = 90
    ch.inputs['Color1'].default_value = (0.045, 0.04, 0.045, 1); ch.inputs['Color2'].default_value = (0.06, 0.052, 0.055, 1)
    b.inputs['Roughness'].default_value = 0.9
    stone = m._pmat('Stone', (0.16, 0.14, 0.14), 0.85); dark = m._pmat('StoneDark', (0.07, 0.06, 0.07), 0.9); far = m._pmat('FarDark', (0.012, 0.01, 0.02), 1.0)
    import bmesh
    def box(name, loc, size, mat, rot=(0, 0, 0)):
        me = bpy.data.meshes.new(name); bm = bmesh.new(); res = bmesh.ops.create_cube(bm, size=1.0)
        for v in res['verts']: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
        bm.to_mesh(me); bm.free(); me.materials.append(mat)
        ob = bpy.data.objects.new(name, me); env.objects.link(ob); ob.location = loc; ob.rotation_euler = [math.radians(a) for a in rot]
        return ob
    # arena floor: a ring of slabs
    me = bpy.data.meshes.new('Arena'); bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=62, radius2=62, depth=0.16)
    bm.to_mesh(me); bm.free(); me.materials.append(dark)
    ar = bpy.data.objects.new('Arena', me); env.objects.link(ar); ar.location = (12, 0, 0.0)
    # pillars around the arena (kept clear of the fight line y = 0, except the one B is thrown through)
    for i in range(14):
        a = i / 14 * math.tau + 0.2; rr = R.uniform(46, 56); h = R.choice((6, 9, 14, 18, 22))
        x, y = 12 + rr * math.cos(a), rr * math.sin(a) * 0.75
        if abs(y) < 9: y = 9 * (1 if y >= 0 else -1) + y
        box('Pillar_%d' % i, (x, y, h / 2), (3, 3, h), stone, (R.uniform(-3, 3), R.uniform(-3, 3), R.uniform(0, 90)))
    for i in range(46):
        a = R.uniform(0, math.tau); rr = R.uniform(10, 60); s = R.uniform(0.5, 2.2)
        x, y = 12 + rr * math.cos(a), rr * math.sin(a)
        if abs(y) < 3.5: y += 5 * (1 if y >= 0 else -1)
        box('Rock_%d' % i, (x, y, s * 0.3), (s, s * R.uniform(0.6, 1.2), s * 0.7), R.choice((stone, dark)), (R.uniform(-20, 20), R.uniform(-20, 20), R.uniform(0, 180)))
    for i in range(44):
        a = i / 44 * math.tau; rr = R.uniform(170, 260); h = R.uniform(25, 95); wd = R.uniform(18, 46)
        box('Far_%d' % i, (12 + rr * math.cos(a), rr * math.sin(a), h / 2 - 2), (wd, wd, h), far, (0, 0, R.uniform(0, 90)))
    # the pillar B is punched through: whole until frame 285, then a stump and flying chunks
    p = box('BreakPillar', (21, 0, 7), (3, 3, 14), stone)
    stump = box('BreakStump', (21, 0, 1.2), (3, 3, 2.4), stone, (4, -6, 0))
    for prop in ('hide_render', 'hide_viewport'):
        m.keys(p, prop, [(1, False, 'CONSTANT'), (286, True, 'CONSTANT')]); m.keys(stump, prop, [(1, True, 'CONSTANT'), (286, False, 'CONSTANT')])
    for i in range(12):
        s = R.uniform(0.7, 1.7); c = box('Chunk_%d' % i, (21, 0, 3 + i * 0.9), (s, s, s), stone)
        land = V((21 + R.uniform(3, 16), R.uniform(-7, 7), s * 0.4)); peak = (V((21, 0, 3 + i * 0.9)) + land) / 2 + V((0, 0, R.uniform(3, 8)))
        m.keys(c, 'location', [(285, (21, 0, 3 + i * 0.9), 'CONSTANT'), (286, (21, 0, 3 + i * 0.9), 'LINEAR'), (296, tuple(peak), 'QUAD_IN'), (308 + i % 4, tuple(land))])
        m.keys(c, 'rotation_euler', [(286, (0, 0, 0), 'LINEAR'), (310, (R.uniform(-6, 6), R.uniform(-6, 6), R.uniform(-6, 6)))])
        for prop in ('hide_render', 'hide_viewport'):
            m.keys(c, prop, [(1, True, 'CONSTANT'), (286, False, 'CONSTANT')])

# ================================================================== small helpers
def hit(name, f, pos, pal='hot', size=1.0, off=1.0, ringpal=None):
    """A clean impact: a white pop, a soft ball of colour, a thin shock ring, a lens streak, embers."""
    blast(name, f, pos, size * 0.75, pal, life=12, off=off - 0.6, embers=int(8 * size) + 4)
    flare(name + '_f', f, 7, 2.2 * size, 'white', pos=pos, off=off + 0.1)

def ground_ring(name, f, pos, pal, s0, s1, life=14):
    return pop(name, 'loop', f, life, s0, s1, pal, pos=(pos[0], pos[1], 0.14), flat=True, spin=0, fade={'core': (0.4, 0.8), 'mid': (0.45, 0.9), 'rim': (0.5, 1.0), 'glow': (0.3, 1.0)})

def trail(name, f0, f1, p0, p1, n, s=1.4, pal='dust'):
    for i in range(n):
        t = i / max(n - 1, 1); f = int(f0 + (f1 - f0) * t); p = V(p0).lerp(V(p1), t)
        puffs('%s_%d' % (name, i), f, 1, (p.x, p.y + R.uniform(-0.6, 0.6), 0.6), 0.5, s * 0.5, s, life=26, pal=pal, rise=1.6, stagger=0)

def flash(f, hold=1, fade=3, rgb=(1, 1, 1), a=1.0):
    overlay('flash', [(f - 1, 0.0, 'CONSTANT'), (f, a, 'CONSTANT'), (f + hold, a, 'LINEAR'), (f + hold + fade, 0.0)], rgb=None)
    for ch in range(3):
        m.keys(kit.OVER['flash'], 'color', [(f - 1, rgb[ch], 'CONSTANT')], index=ch)

def speedlines(f0, f1, a=0.32):
    overlay('speed', [(f0 - 1, 0.0, 'CONSTANT'), (f0, a, 'CONSTANT'), (f1, a, 'LINEAR'), (f1 + 3, 0.0)])
    ob = kit.OVER['speed']
    m.keys(ob, 'rotation_euler', [(f, (0, 0, R.uniform(0, 6.28)), 'CONSTANT') for f in range(f0, f1 + 3, 2)])

def aura(name, rig, f0, f1, pal, s=1.0):
    """Rising flicks and a faint glow around a fighter."""
    e = fx(name + '_g', 'dot', f0, f1, follow=rig.anchors['centre'], pal=pal, layers=('glow',), off=-0.6)
    m.S(e, [(f, 3.2 * s * (1.07 if (f // 4) % 2 else 0.95)) for f in range(f0, f1 + 1, 4)])
    sparks(name + '_m', f0 + 2, max(6, (f1 - f0) // 3), follow=rig.anchors['feet'], pos=(0, 0, 0.4), speed=(1.0, 3.0), life=(16, 30), pal=pal, size=0.1 * s, up=2.0, gravity=-5)
    m.A(e, [(f0 - 1, 0.0, 'CONSTANT'), (f0, 0.0), (f0 + 6, 0.7), (f1 - 5, 0.7), (f1, 0.0)])
    n = max(3, (f1 - f0) // 3)
    for i in range(n):
        fa = f0 + i * 3; x = R.uniform(-1.6, 1.6) * s; y = R.uniform(-0.8, 0.8)
        k = fx('%s_%d' % (name, i), 'streak', fa, fa + 9, follow=rig.anchors['feet'], pal=pal, layers=('glow', 'mid', 'core'), off=R.uniform(-0.5, 0.8))
        k.piv.rotation_euler[2] = -math.pi / 2
        m.keys(k.piv, 'location', [(fa, (x, 0.3, k.piv.location.z), 'QUAD_IN'), (fa + 9, (x * 1.15, 5.5 * s, k.piv.location.z))])
        m.keys(k.piv, 'scale', [(fa - 1, (0, 0, 0), 'CONSTANT'), (fa, (0.5, 0.14, 1)), (fa + 9, (1.0, 0.16, 1))])
        m.A(k, [(fa - 1, 0.0, 'CONSTANT'), (fa, 1.0), (fa + 6, 1.0), (fa + 9, 0.0)])

# ================================================================== the film
def build_film(A, B):
    a, b = A.anchors, B.anchors
    AH, BH = 4.6, 4.6

    # ---------------------------------------------------------- 1. stand-off (1-60)
    move(A, 1, (-11, 0, 0), 90); move(B, 1, (11, 0, 0), -90)
    pose(A, 1, 'idle'); pose(B, 1, 'idle')
    pose(A, 44, 'idle'); pose(B, 36, 'idle')
    pose(B, 46, 'guard'); pose(A, 56, 'guard')
    cam(1, (0, -31, 1.7), (0, 0, 3.8), 26)
    cam(38, (0, -23, 1.9), (0, 0, 3.6), 30, 'CONSTANT')
    cam(39, (7.0, -3.0, 4.5), (11, 0, 4.3), 40, cut=True); cam(49, (7.5, -2.6, 4.5), (11, 0, 4.3), 44)
    cam(50, (-7.0, -3.0, 4.5), (-11, 0, 4.3), 40, cut=True); cam(60, (-7.6, -2.5, 4.5), (-11, 0, 4.3), 46)
    streaks('wind1', 2, 36, 14, 26, 4, 'dust', pos=(0, 0, 0.5), life=9, size=(2.2, 0.2), plane='ground', layers=('mid', 'core'))
    aura('auraB0', B, 40, 62, 'gold', 0.8); aura('auraA0', A, 50, 64, 'blue', 0.8)

    # ---------------------------------------------------------- 2. dash and clash (61-135)
    pose(A, 61, 'guard'); pose(B, 61, 'guard')
    run(A, 64, 76, period=9, lean=34); run(B, 64, 76, period=9, lean=34)
    move(A, 64, (-11, 0, 0), 90, 'QUAD_IN'); move(B, 64, (11, 0, 0), -90, 'QUAD_IN')
    move(A, 78, (-2.0, 0, 0), 90); move(B, 78, (2.0, 0, 0), -90)
    pose(A, 78, 'windR', 'QUAD_IN'); pose(B, 78, 'windR', 'QUAD_IN')
    pose(A, 80, 'punchR', 'CONSTANT'); pose(B, 80, 'punchR', 'CONSTANT')
    ground_ring('dashA', 65, (-11, 0), 'dust', 1.5, 7); ground_ring('dashB', 65, (11, 0), 'dust', 1.5, 7)
    trail('dustA', 65, 78, (-11, 0, 0), (-3, 0, 0), 7); trail('dustB', 65, 78, (11, 0, 0), (3, 0, 0), 7)
    cam(61, (-15, -8.5, 1.3), (-11, 0, 3.2), 24, cut=True); cam(64, (-15, -8.5, 1.3), (-10.5, 0, 3.2), 24, 'QUAD_IN')
    cam(79, (-3.5, -9, 1.5), (0, 0, 3.2), 26, 'CONSTANT')
    speedlines(66, 78)
    sparks('dashA_p', 65, 8, pos=(-11, 0, 0.2), speed=(3, 8), pal='dust', size=0.2, aim=(-1, 0, 0.5), spread=0.6)
    sparks('dashB_p', 65, 8, pos=(11, 0, 0.2), speed=(3, 8), pal='dust', size=0.2, aim=(1, 0, 0.5), spread=0.6)
    # clash and freeze
    C0 = (0, -0.3, 3.5)
    flash(80, 1, 3)
    hit('clash', 80, C0, 'hot', 1.8, off=1.0)
    blast('clash_big', 80, C0, 2.2, 'hot', life=16, off=-1.4, embers=30)
    pop('clash_w2', 'wave', 83, 14, 2, 18, 'white', pos=C0, off=-1.6, layers=('glow', 'core'), spin=0)
    pop('clash_crack', 'crack', 80, 420, 5.0, 6.5, 'scorch', pos=(0, 0, 0.12), flat=True, layers=('rim', 'mid'), spin=0, fade={'rim': (0.95, 1), 'mid': (0.95, 1)})
    ground_ring('clash_g1', 80, (0, 0), 'hot', 2, 22, 18); ground_ring('clash_g2', 83, (0, 0), 'dust', 2, 30, 26)
    puffs('clash_d', 81, 6, (0, 0, 0.4), 4, 0.6, 1.4, life=22, rise=0.8)
    light('L_clash', pos=(0, -2, 3.5), seq=[(79, 0.0), (80, 3000.0), (84, 500.0), (92, 0.0)])
    cam(80, (0, -10.5, 2.9), (0, 0, 3.3), 30, cut=True); cam(90, (0, -9.0, 3.0), (0, 0, 3.3), 36, 'CONSTANT')
    shake(80, 91, 0.22, 1)
    # exchange
    pose(A, 90, 'punchR'); pose(B, 90, 'punchR')
    pose(A, 92, 'windL', 'QUAD_IN'); pose(A, 95, 'punchL'); pose(B, 93, 'guard'); pose(B, 95, 'hit'); pose(B, 99, 'guard')
    hit('ex1', 95, (0.8, -0.4, 3.7), 'blue', 1.0, off=0.8)
    move(A, 90, (-2.0, 0, 0), 90); move(B, 90, (2.0, 0, 0), -90); move(A, 95, (-1.45, 0, 0), 90); move(B, 95, (1.45, 0, 0), -90)
    cam(91, (0, -10, 3.3), (0, 0, 3.4), 30, cut=True); cam(94, (0, -10, 3.3), (0, 0, 3.4), 30); cam(95, (0.4, -9.4, 3.3), (0.4, 0, 3.4), 36, 'CUBIC_OUT'); cam(99, (0, -10, 3.3), (0, 0, 3.4), 31)
    shake(95, 99, 0.12, 2)
    pose(A, 99, 'guard'); pose(B, 100, 'windR', 'QUAD_IN'); pose(B, 103, 'punchR'); pose(A, 103, 'hit', root=(0, 0.15, 0)); pose(A, 106, 'guard')
    hit('ex2', 103, (-0.8, -0.4, 3.7), 'gold', 1.0, off=0.8)
    cam(102, (0, -10, 3.3), (0, 0, 3.4), 31); cam(103, (-0.4, -9.4, 3.3), (-0.4, 0, 3.4), 36, 'CUBIC_OUT'); cam(107, (0, -10, 3.3), (0, 0, 3.4), 31, 'CONSTANT')
    shake(103, 107, 0.12, 3)
    pose(B, 107, 'guard'); pose(A, 108, 'windR', 'QUAD_IN'); pose(A, 110, 'kickR')
    pose(B, 110, 'hit'); pose(B, 113, 'fly'); pose(B, 118, 'kneel', root=(0, 0, -0.2), ra=(-0.5, -0.3, -0.6), la=(0.5, -0.3, -0.6))
    toss(B, 110, 121, (1.45, 0, 0), (10.2, 0, 0), height=2.4, flips=1.0, yaw=-90, bounce=0.2, skid=2.8, skid_frames=9)
    pose(B, 121, 'kneel', root=(0, 0, -0.95)); pose(B, 125, 'kneel'); pose(B, 131, 'kneel'); pose(B, 136, 'guard')
    hit('kick', 110, (0.9, -0.3, 3.0), 'hot', 1.5, off=1.0); flash(110, 0, 2)
    trail('slide', 121, 133, (10, 0, 0), (13, 0, 0), 5, 1.3); ground_ring('slide_g', 121, (10.2, 0), 'dust', 1.5, 8)
    cam(108, (3, -11, 1.1), (1.5, 0, 2.8), 26, cut=True); cam(110, (3, -11, 1.1), (2.0, 0, 2.8), 26, 'CUBIC_OUT')
    cam(124, (9, -11, 1.3), (12.5, 0, 2.4), 30); cam(135, (9.5, -10, 1.4), (13, 0, 2.8), 32, 'CONSTANT')
    shake(110, 116, 0.2, 4)
    tuck = dict(rl=(-0.1, -0.55, -0.8), ll=(0.1, 0.35, -0.9))
    pose(A, 113, 'guard', root=(0, 0, -0.35)); pose(A, 116, 'guard', **tuck); pose(A, 120, 'guard', root=(0, 0, -0.45))
    pose(A, 124, 'guard', **tuck); pose(A, 128, 'guard', root=(0, 0, -0.5)); pose(A, 134, 'guard')
    toss(A, 113, 120, (-1.45, 0, 0), (-5.4, 0, 0), height=1.3, yaw=90, bounce=0, skid=0)
    toss(A, 121, 128, (-5.4, 0, 0), (-9, 0, 0), height=1.0, yaw=90, bounce=0, skid=0)
    puffs('hopA1', 120, 3, (-5.4, 0, 0.2), 0.8, 0.3, 0.8, life=16, rise=0.5); puffs('hopA2', 128, 3, (-9, 0, 0.2), 0.8, 0.3, 0.9, life=18, rise=0.5)

    # ---------------------------------------------------------- 3. gold beam against blue (136-232)
    pose(B, 140, 'charge'); pose(B, 164, 'charge', torso=(-6, 0, -40)); pose(B, 167, 'fire', 'CONSTANT'); pose(B, 215, 'fire'); pose(B, 219, 'guard')
    jitter(B, 142, 166, 0.01, 0.05, 5); jitter(B, 169, 215, 0.04, 0.04, 6)
    orb('Bcharge', 140, 168, 0.25, 1.15, 'gold', follow=b['handR'], off=0.9, grow=1.3)
    spiral_in('Bcharge_in', 142, 164, 26, follow=b['handR'], r0=4.5, pal='gold', life=12, size=0.2, off=0.9)
    vortex('Bcharge_h', 146, 168, follow=b['handR'], s0=0.6, s1=2.2, pal='gold', spin=6, off=0.85, sprite='halo', n=2, alpha=0.8)
    light('L_Bcharge', follow=b['handR'], color=(1, 0.7, 0.2), seq=[(139, 0.0), (165, 900.0), (168, 2500.0), (215, 1200.0), (220, 0.0)])
    cam(136, (8.6, 6.6, 2.3), (12.7, 0.9, 2.9), 34, cut=True); cam(165, (9.6, 5.2, 3.0), (12.7, 0.9, 3.0), 40, 'CONSTANT')
    shake(150, 166, 0.05, 5, 0.3)
    # A answers with blue
    pose(A, 158, 'guard'); pose(A, 166, 'palm'); pose(A, 214, 'palm')
    BLUE = V((-6.4, 0, 3.4))
    bo, bs = orb('blue', 162, 232, 0.3, 1.5, 'blue', pos=BLUE, off=0.2, grow=0.5, pulse=0.07)
    vortex('blue_vx', 164, 232, pos=BLUE, s0=0.8, s1=3.6, pal='blue', spin=-11, off=0.1, sprite='arc', n=3)
    spiral_in('blue_in', 166, 226, 70, pos=BLUE, r0=7.0, pal='blue', life=16, size=0.22, turns=0.9, off=0.3)
    for i, f in enumerate(range(170, 228, 9)):      # rings collapsing into it
        pop('blue_w%d' % i, 'wave', f, 12, 6.5, 0.6, 'blue', pos=BLUE, off=0.05, layers=('glow', 'mid', 'core'), spin=0, ease='QUAD_IN')
    light('L_blue', pos=(BLUE.x, -1.5, 3.4), color=(0.2, 0.5, 1.0), seq=[(161, 0.0), (175, 1400.0), (226, 1400.0), (233, 0.0)])
    beam('goldbeam', 168, 216, (11.3, 0, 3.25), (BLUE.x + 0.6, 0, 3.38), 0.95, 'gold')
    blast('muzzle', 168, (11.0, 0, 3.25), 1.4, 'gold', life=12, off=1.0, embers=14)
    flare('muzzle_f', 168, 12, 5.0, 'gold', pos=(11.0, 0, 3.25), off=1.2)
    beam_rings('goldbeam_r', 170, 214, (11.0, 0, 3.25), (BLUE.x + 1.2, 0, 3.38), 1.3, 'gold', every=4, travel=9)
    eat = fx('eat_glow', 'dot', 170, 216, pos=(BLUE.x + 0.9, 0, 3.4), pal='hot', layers=('glow',), off=0.5)      # where the beam is swallowed
    m.S(eat, [(f, 2.4 * (1.15 if (f // 3) % 2 else 0.9)) for f in range(170, 217, 3)]); m.A(eat, [(169, 0.0, 'CONSTANT'), (170, 1.0), (213, 1.0), (216, 0.0)])
    for i, f in enumerate(range(170, 214, 3)):
        sparks('eat_%d' % i, f, 3, pos=(BLUE.x + 1.0, 0, 3.4), speed=(4, 12), life=(8, 14), pal='gold', size=0.12, aim=(1, 0, 0.3), spread=0.9, gravity=6)
    ground_ring('fire_g', 168, (11, 0), 'gold', 2, 12)
    cam(166, (-16.5, -5.0, 5.8), (-3, 0, 3.2), 32, cut=True); cam(185, (-15.5, -4.4, 5.5), (-3, 0, 3.2), 35, 'CONSTANT')
    cam(186, (2.5, -23, 2.6), (2.5, 0, 3.4), 30, cut=True); cam(199, (2.5, -21, 2.7), (2.5, 0, 3.4), 31, 'CONSTANT')
    cam(200, (-3.6, -4.2, 3.9), (-7.2, 0, 3.6), 36, cut=True); cam(215, (-4.0, -3.8, 3.8), (-7.2, 0, 3.6), 40, 'CONSTANT')
    shake(168, 216, 0.07, 6, 0.2)
    # blue is thrown forward and drags B in
    pose(A, 218, 'guard'); pose(A, 224, 'windR'); pose(A, 233, 'windR', ra=(-0.6, 0.8, 0.3))
    pose(B, 222, 'hit', torso=(30, 0, 0), head=(-20, 0, 0)); pose(B, 232, 'hit', torso=(38, 0, 0), head=(-24, 0, 0))
    move(B, 219, (13, 0, 0), -90, 'QUAD_IN'); move(B, 232, (-5.2, 0, 0.6), -90)
    trail('drag', 221, 231, (12, 0, 0), (-3, 0, 0), 8, 1.5)
    spiral_in('drag_in', 218, 230, 30, pos=tuple(BLUE), r0=9.0, pal='blue', life=9, size=0.26, turns=0.5, off=0.3)
    cam(216, (7, -13, 1.8), (10, 0, 2.8), 26, cut=True); cam(219, (7, -13, 1.8), (11, 0, 2.8), 26, 'QUAD_IN'); cam(232, (-3, -11, 2.0), (-5, 0, 3.0), 30, 'CONSTANT')
    speedlines(221, 232, 0.5)

    # ---------------------------------------------------------- 4. black flash (233-330)
    move(B, 233, (-5.2, 0, 0.6), -90, 'LINEAR'); move(B, 262, (-6.2, 0, 0.5), -90, 'CONSTANT')      # slow motion drift in
    pose(B, 262, 'hit', torso=(12, 0, 0), head=(-10, 0, 0), la=(0.22, 0.12, -0.96), ra=(-0.22, 0.12, -0.96), interp='CONSTANT')
    pose(B, 263, 'hit', 'CONSTANT', torso=(-32, 0, 0), head=(-34, 0, 0), la=(0.45, -0.35, -0.82), ra=(-0.45, -0.35, -0.82), root=(0, 0.45, 0.1))
    pose(A, 260, 'windR', 'QUAD_IN', ra=(-0.62, 0.78, 0.32), torso=(-10, 0, -36)); pose(A, 263, 'punchR', 'CONSTANT'); pose(A, 276, 'punchR')
    lightning('bf_pre', 234, 262, follow=a['handR'], size=(1.0, 1.9), pal='black', every=3, life=4, off=0.7)
    sparks('bf_pre_p', 240, 10, pos=(-8.2, -0.6, 3.4), speed=(1, 3), life=(14, 22), pal='red', size=0.1, gravity=-3)
    orb('bf_orb', 236, 262, 0.25, 0.6, 'red', follow=a['handR'], off=0.6, spark=None)
    cam(233, (-7.6, -8.6, 3.3), (-7.4, 0, 3.5), 36, cut=True); cam(244, (-7.6, -8.0, 3.35), (-7.4, 0, 3.5), 39, 'CONSTANT')
    cam(245, (-6.6, -2.1, 4.75), (-8.75, 0, 4.62), 62, cut=True); cam(254, (-6.9, -1.8, 4.72), (-8.75, 0, 4.62), 70, 'CONSTANT')      # his eyes
    cam(255, (-7.6, -7.6, 3.4), (-7.4, 0, 3.5), 40, cut=True); cam(262, (-7.6, -7.0, 3.4), (-7.3, 0, 3.5), 44, 'CONSTANT')
    HIT = (-7.0, -0.5, 3.6)
    flash(263, 0, 2)
    overlay('back', [(262, 0.0, 'CONSTANT'), (264, 0.95, 'CONSTANT'), (275, 0.95, 'CONSTANT'), (276, 0.0, 'CONSTANT')], rgb=(0.06, 0.0, 0.0))
    for f in range(263, 276):
        pop('bf_%d' % f, R.choice(kit.BOLTS), f, 2, R.uniform(3.4, 4.4), R.uniform(3.8, 4.8), 'black', pos=HIT, off=-1.0, spin=0, ease='LINEAR')
        pop('bf_s_%d' % f, R.choice(kit.BOLTS), f, 2, R.uniform(0.9, 1.3), R.uniform(1.1, 1.5), 'black', pos=(HIT[0] + R.uniform(-0.5, 0.5), HIT[1], HIT[2] + R.uniform(-0.9, 0.3)), off=1.3, spin=0, ease='LINEAR')
        if f % 3 == 0: pop('bf_w_%d' % f, 'dot', f, 3, R.uniform(3.5, 5), R.uniform(5, 7), 'red' if f % 2 else 'white', pos=HIT, off=-1.8, spin=0, layers=('glow',))
    pop('bf_ring', 'wave', 263, 14, 1, 9, 'red', pos=HIT, off=-1.2, spin=0)
    light('L_bf', pos=(-7, -2.2, 3.6), color=(1, 0.05, 0.05), seq=[(262, 0.0), (263, 1100.0), (275, 800.0), (280, 0.0)])
    cam(263, (-7.3, -8.6, 2.5), (-7.6, 0, 3.4), 28, cut=True, roll=9); cam(275, (-7.4, -8.0, 2.6), (-7.6, 0, 3.4), 31, 'CONSTANT', roll=12)
    shake(263, 276, 0.1, 7, 0.4)
    # release: B is launched through the pillar
    flat = dict(torso=(0, 0, 0), head=(-10, 0, 0), ra=(-0.9, 0.05, -0.4), la=(0.9, 0.05, -0.4), rl=(-0.25, 0, -1), ll=(0.25, 0, -1), root=(0, 0, 0))
    pose(B, 276, 'fly'); pose(B, 288, 'fly'); pose(B, 296, 'idle', **flat); pose(B, 311, 'idle', **flat)
    toss(B, 276, 288, (-6.2, 0, 0.5), (27, 0, 0), height=3.4, flips=1.25, yaw=-90, bounce=0.25, skid=5.0, skid_frames=10)
    getup(B, 312, 323)
    hit('bf_out', 276, HIT, 'red', 2.2, off=1.2); flash(276, 0, 3)
    sparks('bf_out_p', 276, 30, pos=HIT, speed=(10, 30), life=(10, 24), pal='red', size=0.2, aim=(1, 0, 0.3), spread=0.8)
    pop('bf_crack', 'crack', 276, 300, 6.0, 8.0, 'scorch', pos=(-7, 0, 0.12), flat=True, layers=('rim', 'mid'), spin=0, fade={'rim': (0.95, 1), 'mid': (0.95, 1)})
    ground_ring('bf_g', 276, (-7, 0), 'red', 2, 26, 16); ground_ring('bf_g2', 278, (-7, 0), 'dust', 2, 34, 24)
    trail('bf_trail', 277, 292, (-4, 0, 0), (28, 0, 0), 12, 2.0)
    hit('pillar', 286, (21, 0, 3.5), 'dust', 2.6, off=2.0); sparks('pillar_p', 286, 24, pos=(21, 0, 4), speed=(6, 20), life=(14, 26), pal='dust', size=0.32, aim=(1, 0, 0.4), spread=0.9, sprite='shard', layers=('rim', 'mid', 'core')); puffs('pillar_d', 286, 10, (21, 0, 2), 3.5, 1.5, 4.0, life=60, rise=4)
    puffs('land_d', 289, 4, (27.5, 1.5, 0.3), 1.5, 0.4, 0.9, life=22, rise=0.8); ground_ring('land_g', 288, (27, 0), 'dust', 1.5, 10); trail('land_sk', 293, 303, (29, 1.2, 0), (32, 1.2, 0), 4, 0.6)
    cam(276, (6, -30, 4.5), (-2, 0, 3), 24, cut=True); cam(286, (9, -30, 4.5), (20, 0, 3.5), 24, 'LINEAR'); cam(299, (12, -29, 4.2), (30, 0, 2), 28, 'CONSTANT')
    shake(276, 282, 0.3, 8); shake(286, 296, 0.35, 9)
    speedlines(276, 286, 0.45)
    pose(A, 284, 'guard'); pose(A, 290, 'idle'); walk(A, 292, 328, period=13); pose(A, 332, 'idle')
    move(A, 291, (-9, 0, 0), 90, 'SINE_INOUT'); move(A, 329, (0, 0, 0), 90)
    pose(B, 320, 'kneel'); pose(B, 326, 'rise', root=(0, 0, 0)); pose(B, 330, 'guard')
    aura('auraB1', B, 312, 336, 'gold', 1.1)
    cam(300, (25.2, -6.6, 2.0), (32, 0, 2.3), 34, cut=True); cam(330, (26.4, -5.6, 2.5), (32, 0, 2.9), 40, 'CONSTANT')

    # ---------------------------------------------------------- 5. red (331-420)
    run(B, 335, 364, period=9, lean=36); move(B, 333, (32, 0, 0), -90, 'QUAD_IN'); move(B, 365, (8.5, 0, 0), -90, 'CONSTANT')
    trail('Bdash', 336, 364, (31, 0, 0), (10, 0, 0), 10, 1.5)
    pose(A, 334, 'idle'); pose(A, 344, 'point'); pose(A, 361, 'point'); pose(A, 363, 'point', 'CONSTANT', ra=(0.02, -1, 0.42), torso=(-12, 0, 16))
    ro, rs = orb('red', 342, 366, 0.12, 0.62, 'red', follow=a['handR'], off=0.5, grow=1.4, pulse=0.14)
    spiral_in('red_in', 344, 360, 22, follow=a['handR'], r0=3.2, pal='red', life=10, size=0.13, turns=0.4, off=0.5)
    vortex('red_h', 344, 364, follow=a['handR'], s0=0.3, s1=0.95, pal='red', spin=14, off=0.45, sprite='halo', n=2, alpha=0.85)
    light('L_red', follow=a['handR'], color=(1, 0.08, 0.05), seq=[(341, 0.0), (360, 900.0), (366, 6000.0), (372, 1200.0), (384, 0.0)])
    cam(331, (6.6, -4.8, 4.3), (1.2, 0, 3.9), 40, cut=True); cam(358, (6.0, -4.1, 4.2), (1.2, 0, 3.9), 46, 'CONSTANT')
    cam(359, (4.5, -17, 2.2), (4, 0, 3.2), 28, cut=True); cam(365, (4.5, -16.4, 2.2), (4.2, 0, 3.2), 29, 'CONSTANT')
    RB = (7.6, -0.3, 3.4)
    shot = fx('red_shot', 'dot', 363, 367, pos=(2.1, 0, 4.0), pal='red', off=0.5)
    m.S(shot, [(363, 0.7), (366, 1.1)]); m.P(shot, [(363, (2.1, 0, 4.0), 'LINEAR'), (366, RB)]); m.A(shot, [(362, 0.0, 'CONSTANT'), (363, 1.0), (366, 1.0), (367, 0.0)])
    for i in range(5):      # the shot leaves a streak of itself behind
        g = fx('red_tr%d' % i, 'dot', 363, 370, pos=(2.1, 0, 4.0), pal='red', off=0.45, layers=('glow', 'mid'))
        m.S(g, [(363, 0.6 - i * 0.08), (369, 0.1)]); m.P(g, [(363 + i * 0.5, (2.1, 0, 4.0), 'LINEAR'), (366 + i * 0.5, RB)]); m.A(g, [(362, 0.0, 'CONSTANT'), (363, 0.7 - i * 0.1), (369, 0.0)])
    flash(366, 1, 3, (1.0, 0.85, 0.8))
    blast('red_blast', 366, RB, 3.2, 'red', life=28, off=1.0, embers=0, smoke=0)
    pop('red_wave2', 'wave', 369, 18, 3, 30, 'red', pos=RB, off=1.5, layers=('glow', 'mid', 'core'), spin=0)
    flare('red_f', 366, 10, 9.0, 'red', pos=RB, off=1.6)
    sparks('red_p', 366, 44, pos=RB, speed=(10, 34), life=(12, 26), pal='red', size=0.22, aim=(1, 0, 0.35), spread=0.9)
    sparks('red_sh', 366, 12, pos=RB, speed=(8, 22), life=(16, 28), pal='red', size=0.5, aim=(1, 0, 0.5), spread=1.0, sprite='shard', layers=('glow', 'mid', 'core'))
    ground_ring('red_g', 366, (7.6, 0), 'red', 2, 30, 18); ground_ring('red_g2', 369, (7.6, 0), 'dust', 2, 40, 26)
    pop('red_scorch', 'crack', 367, 420, 5, 8, 'scorch', pos=(7.6, 0, 0.12), flat=True, layers=('rim', 'mid'), spin=0, fade={'rim': (0.9, 1), 'mid': (0.9, 1)})
    puffs('red_smoke', 368, 9, (8, 0, 2.5), 4, 1.5, 4.5, life=55, pal='smoke', rise=4, hot='red', off=0.8)
    pose(B, 366, 'hit'); pose(B, 369, 'fly'); pose(B, 380, 'kneel', root=(0, 0, -0.1), ra=(-0.6, -0.2, -0.5), la=(0.6, -0.2, -0.5)); pose(B, 386, 'kneel', root=(0, 0, -0.95)); pose(B, 394, 'kneel')
    toss(B, 366, 386, (8.5, 0, 0), (36.4, 0, 0), height=7.5, flips=1.0, yaw=-90, bounce=0.18, skid=3.6, skid_frames=10)
    cam(366, (-6.5, 1.8, 5.6), (10, 0, 3.2), 24, cut=True); cam(378, (-7.0, 2.0, 5.8), (22, 0, 7.5), 26); cam(392, (-7.5, 2.2, 6.0), (33, 0, 3.0), 32, 'CONSTANT')
    shake(366, 384, 0.45, 10)
    puffs('Bland', 387, 4, (36.8, -1.0, 0.4), 1.5, 0.5, 1.1, life=22, rise=0.8); ground_ring('Bland_g', 386, (36.4, 0), 'dust', 2, 14); trail('Bland_sk', 394, 404, (37.8, -1.2, 0), (40, -1.2, 0), 4, 0.6)
    pose(A, 372, 'point'); pose(A, 384, 'idle'); pose(A, 420, 'idle')
    pose(B, 404, 'kneel'); pose(B, 416, 'charge', root=(0, 0, -0.3)); pose(B, 520, 'charge', root=(0, 0, -0.3), torso=(-6, 0, -40))
    cam(393, (34.2, 6.6, 2.0), (40, 0.6, 2.6), 38, cut=True); cam(420, (35.2, 5.6, 2.3), (40, 0.6, 2.8), 44, 'CONSTANT')
    aura('auraB2', B, 404, 540, 'gold', 1.4)
    jitter(B, 406, 538, 0.02, 0.06, 12)

    # ---------------------------------------------------------- 6. hollow purple (421-640)
    pose(A, 426, 'orbs'); pose(A, 469, 'orbs'); pose(A, 488, 'merge'); pose(A, 520, 'merge', torso=(4, 0, 0))
    lb = orb('hp_blue', 426, 490, 0.2, 1.0, 'blue', follow=a['handL'], off=0.5, grow=0.7)
    lr = orb('hp_red', 426, 490, 0.2, 1.0, 'red', follow=a['handR'], off=0.5, grow=0.7)
    spiral_in('hp_b_in', 428, 480, 40, follow=a['handL'], r0=3.5, pal='blue', life=14, size=0.14, turns=0.9, off=0.5)
    vortex('hp_b_vx', 430, 490, follow=a['handL'], s0=0.5, s1=1.7, pal='blue', spin=-12, off=0.45, sprite='arc', n=2)
    spiral_in('hp_r_in', 429, 481, 30, follow=a['handR'], r0=2.6, pal='red', life=12, size=0.12, turns=0.3, off=0.5, out=True)
    vortex('hp_r_h', 430, 490, follow=a['handR'], s0=0.5, s1=1.6, pal='red', spin=14, off=0.45, sprite='halo', n=2)
    light('L_hpb', follow=a['handL'], color=(0.15, 0.4, 1.0), seq=[(425, 0.0), (440, 1000.0), (488, 1000.0), (491, 0.0)])
    light('L_hpr', follow=a['handR'], color=(1.0, 0.08, 0.05), seq=[(425, 0.0), (440, 1000.0), (488, 1000.0), (491, 0.0)])
    aura('auraA1', A, 424, 536, 'purple', 1.2)
    cam(421, (5.6, -0.9, 1.5), (0, 0, 3.7), 26, cut=True); cam(449, (4.9, -3.6, 2.0), (0, 0, 3.6), 30, 'CONSTANT')
    cam(450, (3.6, 4.4, 3.8), (0, 1.3, 3.3), 36, cut=True); cam(459, (3.8, 3.9, 3.8), (0, 1.3, 3.3), 40, 'CONSTANT')       # blue hand
    cam(460, (3.6, -4.4, 3.8), (0, -1.3, 3.3), 36, cut=True); cam(469, (3.8, -3.9, 3.8), (0, -1.3, 3.3), 40, 'CONSTANT')    # red hand
    cam(470, (7.5, 0, 3.5), (0, 0, 3.4), 40, cut=True); cam(520, (5.6, 0, 3.4), (0, 0, 3.4), 56, 'CONSTANT')
    PM = V((1.1, 0, 3.15))
    flash(489, 1, 4, (0.95, 0.85, 1.0))
    blast('hp_merge', 489, PM, 2.4, 'purple', life=16, off=1.0, embers=30)
    flare('hp_merge_f', 489, 12, 8.0, 'white', pos=PM, off=1.3)
    ground_ring('hp_g', 489, (1, 0), 'purple', 2, 26, 20)
    def psize(f): return 0.9 + (1.9 - 0.9) * min((f - 489) / 46, 1) if f < 536 else 1.9 + (4.6 - 1.9) * min((f - 536) / 40, 1)
    po, ps = orb('purple', 489, 612, 0.9, 1.9, 'purple', pos=PM, off=0.9, pulse=0.06, size=psize)
    pk = fx('purple_ink', 'dot', 489, 612, pos=PM, pal='ink', layers=('core',), off=0.95)      # a dark heart inside it
    m.S(pk, [(f, psize(f) * 0.42) for f in range(489, 613, 6)]); m.A(pk, [(488, 0.0, 'CONSTANT'), (489, 0.0), (496, 0.85), (606, 0.85), (611, 0.0)])
    psw = fx('purple_swirl', 'halo', 489, 612, pos=PM, pal='purple', off=0.8)
    m.Rz(psw, [(489, 0, 'LINEAR'), (612, 1500)]); m.A(psw, [(488, 0.0, 'CONSTANT'), (489, 0.9), (604, 0.9), (610, 0.0)])
    psw2 = fx('purple_arc', 'arc', 489, 612, pos=PM, pal='purple', off=0.78)
    m.Rz(psw2, [(489, 0, 'LINEAR'), (612, -2400)]); m.A(psw2, [(488, 0.0, 'CONSTANT'), (489, 0.8), (604, 0.8), (610, 0.0)])
    lightning('hp_bolt', 494, 536, pos=tuple(PM), size=(2.4, 3.6), pal='purple', every=6, life=4, off=0.7)
    spiral_in('hp_in', 492, 530, 50, pos=tuple(PM), r0=8.0, pal='purple', life=14, size=0.2, turns=0.7, off=0.8)
    light('L_purple', pos=(1.6, -1.6, 3.4), color=(0.55, 0.2, 1.0), seq=[(488, 0.0), (489, 3500.0), (536, 5500.0), (540, 0.0)])
    shake(489, 536, 0.06, 11, 0.01)
    # cutaway: B answers with everything he has
    orb('Bbig', 416, 541, 0.3, 2.4, 'gold', follow=b['handR'], off=1.2, grow=0.8)
    streaks('Bbig_in', 420, 536, 30, 9, 0.8, 'gold', follow=b['handR'], life=6, size=(1.6, 0.24), off=1.2)
    light('L_Bbig', follow=b['handR'], color=(1, 0.7, 0.2), seq=[(415, 0.0), (500, 2500.0), (540, 4000.0), (596, 4000.0), (602, 0.0)])
    cam(505, (34.4, 5.8, 2.6), (39.7, 0.9, 3.0), 34, cut=True); cam(520, (35.4, 4.8, 2.9), (39.7, 0.9, 3.0), 38, 'CONSTANT')
    # A fires
    pose(A, 521, 'merge', ra=(0.3, -0.5, -0.6), la=(-0.5, -0.6, -0.4), torso=(-6, 0, -30)); pose(A, 533, 'windR', 'QUAD_IN', torso=(-10, 0, -38)); pose(A, 536, 'launch', 'CONSTANT'); pose(A, 600, 'launch')
    cam(521, (1.2, -8, 3.2), (1.6, 0, 3.4), 46, cut=True); cam(535, (1.4, -6.6, 3.2), (1.8, 0, 3.4), 56, 'CONSTANT')
    # the sphere's path: slow at first, then it tears away
    path = [(536, 2.4), (560, 12.0), (580, 24.0), (600, 39.0), (612, 62.0)]
    def xs(f):
        for (f0, x0), (f1, x1) in zip(path, path[1:]):
            if f <= f1: return x0 + (x1 - x0) * max(f - f0, 0) / (f1 - f0)
        return path[-1][1]
    for e in (po, ps, psw, psw2, pk):
        m.P(e, [(535, tuple(PM), 'CONSTANT')] + [(f, (x, 0, 3.6), 'LINEAR') for f, x in path])
    m.S(psw, [(489, 1.2), (535, 3.4), (560, 6.6), (600, 8.6)]); m.S(psw2, [(489, 1.4), (535, 4.2), (560, 8.0), (600, 10.5)])
    flash(536, 1, 3, (0.9, 0.8, 1.0))
    blast('hp_fire', 536, (2.4, 0, 3.5), 3.0, 'purple', life=16, off=1.2, embers=24); ground_ring('hp_fire_g', 536, (2, 0), 'purple', 2, 34, 20)
    for i, f in enumerate(range(538, 606, 3)):
        x = xs(f)
        ground_ring('hp_cut_%d' % i, f, (x, 0), 'purple', 3, 11, 12)
        puffs('hp_dust_%d' % i, f, 1, (x - 2, R.uniform(-3, 3), 0.8), 0.8, 1.6, 3.6, life=44, pal='smoke', rise=3, stagger=0, hot='purple')
        sparks('hp_tp_%d' % i, f, 5, pos=(x, 0, 1.0), speed=(5, 14), life=(12, 22), pal='purple', size=0.2, aim=(-1, 0, 0.8), spread=0.9)
    tr = fx('hp_trench', 'beam', 540, END, pal='scorch', layers=('rim', 'mid'), flat=True, pos=(2, 0, 0.13))
    for o in tr.L.values(): o.location.x = 1.0
    m.keys(tr.piv, 'scale', [(539, (0, 0, 0), 'CONSTANT')] + [(f, ((xs(f) - 2) / 2, 3.2, 1), 'LINEAR') for f in range(540, 613, 4)])
    m.A(tr, [(539, 0.0, 'CONSTANT'), (540, 0.9)])
    # B's beam meets it and is pushed back
    pose(B, 538, 'charge', 'QUAD_IN', root=(0, 0, -0.3)); pose(B, 541, 'fire', 'CONSTANT'); pose(B, 596, 'fire'); pose(B, 600, 'brace')
    bb = fx('bigbeam', 'beam', 541, 600, pal='gold', axial=((38.7, 0, 3.3), (0, 0, 3.6)))
    seq = [(540, (0, 0, 0), 'CONSTANT')]
    for f in range(541, 601, 3):
        L = max(38.7 - xs(f) - 2.0, 0.2) / 2; grow = min((f - 541) / 5, 1.0)
        seq.append((f, (L * grow, 1.7 * (1.08 if (f // 3) % 2 else 0.94), 1), 'LINEAR'))
    m.keys(bb.piv, 'scale', seq); m.A(bb, [(540, 0.0, 'CONSTANT'), (541, 1.0), (598, 1.0), (600, 0.0)])
    cg = fx('clashx_glow', 'dot', 546, 600, pos=(0, 0, 3.6), pal='white', layers=('glow',), off=1.5)      # where the two meet
    m.P(cg, [(f, (xs(f) + 2.6, 0, 3.6), 'LINEAR') for f in range(546, 601, 3)]); m.S(cg, [(f, 6.0 * (1.2 if (f // 3) % 2 else 0.85)) for f in range(546, 601, 3)]); m.A(cg, [(545, 0.0, 'CONSTANT'), (546, 1.0), (598, 1.0), (600, 0.0)])
    for i, f in enumerate(range(546, 598, 3)):
        sparks('clashp_%d' % i, f, 5, pos=(xs(f) + 2.6, 0, 3.6), speed=(8, 22), life=(10, 18), pal='gold' if i % 2 else 'purple', size=0.22, aim=(1, 0, 0.4), spread=1.0)
        if i % 3 == 0: pop('clashw_%d' % i, 'wave', f, 8, 1.5, 7, 'white', pos=(xs(f) + 2.6, 0, 3.6), off=1.4, layers=('glow', 'core'), spin=0)
    jitter(B, 541, 600, 0.05, 0.12, 13)
    cam(536, (16, -29, 4.6), (17, 0, 3.4), 26, cut=True); cam(565, (20, -27, 4.4), (22, 0, 3.4), 27, 'CONSTANT')
    cam(566, (xs(566) - 11, -3.2, 6.2), (xs(566) + 9, 0, 3.2), 22, cut=True)
    for f in (574, 582, 590):
        cam(f, (xs(f) - 11, -3.2, 6.2), (xs(f) + 9, 0, 3.2), 22, 'LINEAR')
    cam(591, (43.2, -2.1, 4.4), (34, 0, 3.3), 30, cut=True); cam(600, (42.5, -1.7, 4.2), (34, 0, 3.3), 34, 'CONSTANT')
    shake(536, 600, 0.16, 12, 0.15); shake(601, 626, 0.5, 21)
    speedlines(566, 590, 0.5)
    # it reaches him
    flash(600, 1, 5, (0.93, 0.85, 1.0))
    blast('hp_boom', 600, (40, 0, 4), 7.0, 'purple', life=34, off=2.0, embers=0)
    sparks('hp_boom_p', 600, 50, pos=(40, 0, 4), speed=(12, 40), life=(16, 34), pal='purple', size=0.34)
    pop('hp_boom_w', 'wave', 603, 22, 6, 60, 'purple', pos=(40, 0, 4), off=2.2, layers=('glow', 'mid', 'core'), spin=0); ground_ring('hp_boom_g', 600, (40, 0), 'purple', 4, 60, 26)
    puffs('hp_smoke', 604, 14, (42, 0, 3), 9, 2.5, 7.5, life=80, pal='smoke', rise=7, hot='purple', off=1.0)
    move(B, 599, (40, 0, 0), -90)
    toss(B, 600, 608, (40, 0, 0), (43, 0, 0), height=1.6, flips=0.25, yaw=-90, bounce=0.2, skid=1.0, skid_frames=6)
    pose(B, 603, 'fly'); pose(B, 609, 'idle', **flat); pose(B, 620, 'idle', **flat); pose(B, 640, 'hover')
    pose(A, 610, 'idle'); pose(A, 640, 'idle')
    cam(601, (17, -33, 15), (36, 0, 3), 26, cut=True); cam(640, (13, -37, 17), (36, 0, 4), 27, 'CONSTANT')

    # ---------------------------------------------------------- 7. the falling sun (641-900)
    getup(B, 620, 660, pos=(44, 0), air=24.0)
    pose(B, 700, 'hover', torso=(-14, 0, 0)); pose(B, 716, 'hover', torso=(-22, 0, 0)); pose(B, 720, 'throw', 'CONSTANT'); pose(B, 760, 'throw')
    aura('auraB3', B, 620, 716, 'gold', 1.6)
    SUN0 = V((44, 0, 35)); SUNHIT = V((6, 0, 3))
    so, ss = orb('sun', 646, 762, 0.8, 9.0, 'hot', pos=SUN0, off=0.0, grow=0.75, pulse=0.05)
    sglow = fx('sun_glow', 'dot', 646, 762, pos=SUN0, pal='fire', layers=('glow',), off=-1.0)
    m.S(sglow, [(646, 2), (716, 34), (760, 46)]); m.A(sglow, [(645, 0.0, 'CONSTANT'), (650, 0.8), (760, 0.9), (762, 0.0)])
    spiral_in('sun_in', 650, 712, 60, pos=tuple(SUN0), r0=30.0, pal='hot', life=18, size=0.9, turns=0.35, off=0.5)
    vortex('sun_h', 650, 716, pos=tuple(SUN0), s0=3, s1=17, pal='hot', spin=2.5, off=0.2, sprite='halo', n=2, alpha=0.7)
    vortex('sun_a', 660, 716, pos=tuple(SUN0), s0=4, s1=13, pal='gold', spin=-5, off=0.25, sprite='arc', n=2, alpha=0.7)
    light('L_sun', pos=(40, -2, 30), color=(1, 0.6, 0.25), seq=[(645, 0.0), (716, 60000.0), (760, 110000.0), (764, 0.0)], radius=6)
    overlay('tint', [(645, 0.0, 'CONSTANT'), (646, 0.0, 'LINEAR'), (716, 0.07), (756, 0.15), (760, 0.0)], rgb=None)
    for ch, val in enumerate((1.0, 0.45, 0.1)):
        m.keys(kit.OVER['tint'], 'color', [(645, val, 'CONSTANT')], index=ch)
    pose(A, 660, 'idle', head=(-30, 0, 0), torso=(-8, 0, 0)); pose(A, 709, 'idle', head=(-34, 0, 0), torso=(-10, 0, 0)); pose(A, 716, 'brace'); pose(A, 760, 'brace')
    cam(641, (-5.2, -5.6, 1.2), (30, 0, 22), 30, cut=True); cam(679, (-4.6, -5.0, 1.3), (38, 0, 28), 40, 'CONSTANT')
    cam(680, (38.6, -4.6, 24.5), (44, 0, 28.0), 34, cut=True); cam(699, (39.4, -4.0, 24.8), (44, 0, 28.2), 38, 'CONSTANT')
    cam(700, (4.4, -3.0, 3.3), (0, 0, 4.2), 36, cut=True); cam(715, (3.9, -2.6, 3.3), (0, 0, 4.2), 41, 'CONSTANT')
    shake(660, 716, 0.05, 14, 0.01)
    # thrown down, slow motion at the end
    for e in (so, ss, sglow):
        m.P(e, [(717, tuple(SUN0), 'CONSTANT'), (718, tuple(SUN0), 'QUAD_IN'), (744, tuple(SUN0.lerp(SUNHIT, 0.72)), 'LINEAR'), (761, tuple(SUNHIT))])
    for i, f in enumerate(range(720, 758, 2)):      # embers shed along its fall
        t = (f - 718) / 43.0; p = SUN0.lerp(SUNHIT, min(t * 0.9, 1))
        sparks('sun_tail_%d' % i, f, 3, pos=tuple(p), speed=(4, 12), life=(18, 30), pal='hot', size=0.9, up=1.5, gravity=-4)
    cam(716, (-16, -32, 2.4), (20, 0, 15), 24, cut=True); cam(744, (-15, -31, 2.4), (14, 0, 10), 26, 'CONSTANT')
    cam(745, (-5.2, -1.7, 4.9), (8, 0, 8.5), 27, cut=True); cam(761, (-4.6, -1.4, 4.7), (6, 0, 5.0), 34, 'CONSTANT')
    shake(718, 761, 0.12, 15, 0.01)
    overlay('flash', [(752, 0.0, 'QUAD_IN'), (761, 1.0, 'CONSTANT'), (770, 1.0, 'LINEAR'), (782, 0.0)])
    for ch in range(3):
        m.keys(kit.OVER['flash'], 'color', [(751, (1.0, 0.97, 0.9)[ch], 'CONSTANT')], index=ch)
    kit.vanish(A, 761, 762); kit.vanish(B, 761, 762)
    # the explosion, seen from far away
    G0 = V((6, 0, 0))
    cam(762, (-68, -98, 20), (6, 0, 30), 21, cut=True); cam(900, (-74, -106, 26), (6, 0, 46), 20)
    shake(770, 880, 2.2, 16, 1.2)
    flare('nuke_f', 765, 30, 120.0, 'white', pos=(6, 0, 12), off=12, stretch=2.6)
    pop('nuke_wave', 'wave', 766, 70, 20, 520, 'white', pos=(6, 0, 0.6), flat=True, layers=('glow', 'core'), spin=0, fade={'core': (0.3, 1.0), 'glow': (0.3, 1.0)})
    sparks('nuke_p', 766, 60, pos=(6, 0, 6), speed=(20, 70), life=(30, 60), pal='hot', size=1.6, up=1.0, gravity=14)
    sparks('nuke_emb', 800, 40, pos=(6, 0, 20), speed=(3, 12), life=(50, 90), pal='fire', size=1.1, up=0.6, gravity=-2)
    ball = pop('nuke_ball', 'smoke', 765, 80, 18, 78, 'hot', pos=G0 + V((0, 0, 10)), off=6, spin=12, fade={'core': (0.2, 0.5), 'mid': (0.4, 0.8), 'rim': (0.6, 1.0), 'glow': (0.3, 0.95)})
    m.Col(ball, 'rim', [(765, m.PAL['hot']['rim']), (805, m.PAL['fire']['rim']), (830, m.PAL['smoke']['rim'])])
    pop('nuke_core', 'dot', 765, 36, 20, 70, 'white', pos=G0 + V((0, 0, 10)), off=10, layers=('glow', 'core'))
    for i, (f, s1, pal) in enumerate(((765, 340, 'hot'), (770, 280, 'fire'), (778, 420, 'dust'))):
        pop('nuke_g%d' % i, 'loop', f, 80, 12, s1, pal, pos=(6, 0, 0.3 + i * 0.1), flat=True, rot=i * 40, spin=0, fade={'core': (0.3, 0.7), 'mid': (0.4, 0.85), 'rim': (0.5, 1.0), 'glow': (0.3, 1.0)})
    pop('nuke_scorch', 'crack', 766, 134, 40, 70, 'scorch', pos=(6, 0, 0.2), flat=True, layers=('rim', 'mid'), spin=0, fade={'rim': (0.95, 1), 'mid': (0.95, 1)})
    # stem and cap
    for i in range(7):
        f = 782 + i * 5; z0 = 8 + i * 6
        e = fx('nuke_stem_%d' % i, 'smoke', f, END, pos=(6, 0, z0), pal='smoke', layers=('rim', 'mid', 'core'), off=2 + i * 0.2)
        k = R.uniform(0.85, 1.15)
        m.S(e, [(f - 1, 0.0, 'CONSTANT'), (f, 5 * k, 'CUBIC_OUT'), (f + 26, 13 * k, 'LINEAR'), (END, 16 * k)])
        m.P(e, [(f, (6 + R.uniform(-2, 2), 0, z0), 'CUBIC_OUT'), (END, (6 + R.uniform(-3, 3), 0, z0 + 8 + i * 2))])
        r0 = R.uniform(0, 360); m.Rz(e, [(f, r0, 'LINEAR'), (END, r0 + R.uniform(-50, 50))])
        m.A(e, [(f - 1, 0.0, 'CONSTANT'), (f, 1.0), (END, 1.0)])
        m.Col(e, 'mid', [(f, m.PAL['fire']['mid']), (f + 40, m.PAL['smoke']['mid'])]); m.Col(e, 'core', [(f, m.PAL['hot']['core']), (f + 46, m.PAL['smoke']['core'])])
    cap = fx('nuke_cap', 'smoke', 790, END, pos=(6, 0, 40), pal='fire', off=6)
    m.keys(cap.piv, 'scale', [(789, (0, 0, 0), 'CONSTANT'), (790, (14, 9, 1), 'CUBIC_OUT'), (840, (40, 24, 1), 'LINEAR'), (END, (48, 28, 1))])
    m.P(cap, [(790, (6, 0, 34), 'CUBIC_OUT'), (860, (6, 0, 64)), (END, (6, 0, 70))])
    m.Rz(cap, [(790, 4, 'LINEAR'), (END, -4)])
    m.A(cap, [(789, 0.0, 'CONSTANT'), (790, 1.0), (END, 1.0)])
    m.A(cap, [(840, 1.0), (880, 0.0)], ('core',)); m.A(cap, [(790, 0.6), (END, 0.3)], ('glow',))
    m.Col(cap, 'rim', [(790, m.PAL['fire']['rim']), (870, m.PAL['smoke']['rim'])]); m.Col(cap, 'mid', [(790, m.PAL['hot']['mid']), (880, (0.5, 0.12, 0.03))])
    for i in range(10):
        a_ = i / 10 * math.tau; f = 800 + i * 3
        e = fx('nuke_puff_%d' % i, 'smoke', f, END, pos=(6, 0, 50), pal='smoke', layers=('rim', 'mid', 'core'), off=7 + i * 0.3)
        k = R.uniform(8, 13); x1 = 6 + math.cos(a_) * R.uniform(22, 34); z1 = 62 + math.sin(a_) * 10
        m.S(e, [(f - 1, 0.0, 'CONSTANT'), (f, k * 0.5, 'CUBIC_OUT'), (f + 30, k, 'LINEAR'), (END, k * 1.4)])
        m.P(e, [(f, (6 + math.cos(a_) * 8, 0, 42 + math.sin(a_) * 5), 'CUBIC_OUT'), (f + 50, (x1, 0, z1 - 8)), (END, (x1, 0, z1))])
        m.A(e, [(f - 1, 0.0, 'CONSTANT'), (f, 1.0), (END, 1.0)])
        m.Col(e, 'mid', [(f, m.PAL['fire']['mid']), (f + 45, m.PAL['smoke']['mid'])])
    puffs('nuke_wall', 770, 20, (6, 0, 2), 58, 5, 11, life=120, pal='dust', rise=4, off=0, stagger=14)
    light('L_nuke', pos=(6, -20, 40), color=(1, 0.55, 0.2), seq=[(761, 0.0), (765, 4.0e6), (800, 1.2e6), (880, 2.0e5), (900, 1.0e5)], radius=20)
    overlay('tint', [(761, 0.0, 'CONSTANT'), (762, 0.22, 'LINEAR'), (840, 0.1), (868, 0.0, 'CONSTANT'), (869, 0.0, 'LINEAR'), (896, 1.0)])
    for ch, val in enumerate((0.0, 0.0, 0.0)):
        m.keys(kit.OVER['tint'], 'color', [(868, val, 'CONSTANT')], index=ch)
