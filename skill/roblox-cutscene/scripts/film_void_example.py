# film_void_example.py - a worked example of 3D mesh VFX (mesh_vfx.py): "Crimson Eclipse".
# A raises a hand; three dark void spheres open in the air, each wrapped in a glowing ring and jagged
# lightning; light rains upward through red fog; B is lifted in front of the largest one; they collapse
# and detonate. 8 seconds (240 film frames at 30 fps, rendered at 60 fps with stretch=2).
# No sprites, no outlines: emissive meshes, shader-node rims, Geometry Nodes fields, fog, bloom.
import bpy, math, random
from mathutils import Vector
import fxh as m
import kit
import mesh_vfx as fx3
from kit import pose, move, cam, shake, toss, getup, jitter, overlay, light

END = 240
R = random.Random(3)
RED = (1.0, 0.09, 0.05); PINK = (1.0, 0.28, 0.18); BLUE = (0.14, 0.36, 1.0)
C0 = Vector((5.0, 2.0, 6.6)); C1 = Vector((-3.6, 1.2, 4.0)); C2 = Vector((13.4, 1.0, 4.3))      # the three voids
R0, R1, R2 = 3.6, 2.5, 2.7
BOOM = 186

def build_env():
    sc = m.setup_scene(fps=30, frame_end=END, res=(1920, 1080))
    if sc.camera: bpy.data.objects.remove(sc.camera, do_unlink=True)
    kit.make_camera()
    # a dark red sky that gets brighter toward the horizon
    nt = sc.world.node_tree; bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); ramp = nt.nodes.new('ShaderNodeValToRGB')
    ma = nt.nodes.new('ShaderNodeMath'); ma.operation = 'MULTIPLY_ADD'; ma.inputs[1].default_value = 0.5; ma.inputs[2].default_value = 0.5
    nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], ma.inputs[0]); nt.links.new(ma.outputs[0], ramp.inputs['Fac'])
    e = ramp.color_ramp.elements
    e[0].position = 0.0; e[0].color = (0.004, 0.0, 0.0, 1); e[1].position = 1.0; e[1].color = (0.012, 0.0, 0.004, 1)
    k = e.new(0.5); k.color = (0.10, 0.004, 0.004, 1); k = e.new(0.62); k.color = (0.03, 0.0, 0.002, 1)
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    for f, v in ((1, 0.8), (40, 1.0), (64, 1.2), (BOOM - 2, 1.5), (BOOM + 14, 1.0), (END, 0.8)):
        bg.inputs[1].default_value = v; bg.inputs[1].keyframe_insert('default_value', frame=f)
    sun = bpy.data.objects['Sun']; sun.data.energy = 1.4; sun.data.color = (1.0, 0.55, 0.5); sun.rotation_euler = (math.radians(62), 0, math.radians(150))
    # a dark, slightly glossy floor so the glow lies on it
    g = bpy.data.objects['Ground']; g.scale = (4, 4, 1)
    gm = bpy.data.materials['Baseplate']; b = gm.node_tree.nodes['Principled BSDF']; ch = gm.node_tree.nodes['Checker Texture']
    ch.inputs['Scale'].default_value = 60; ch.inputs['Color1'].default_value = (0.02, 0.016, 0.018, 1); ch.inputs['Color2'].default_value = (0.03, 0.022, 0.024, 1)
    b.inputs['Roughness'].default_value = 0.32
    env = m._coll('Environment'); dark = m._pmat('Slab', (0.03, 0.022, 0.025), 0.6)
    import bmesh
    for i in range(16):      # broken slabs and pillars for depth
        a = R.uniform(0, math.tau); rr = R.uniform(16, 46); h = R.choice((1.5, 3, 6, 11, 16))
        me = bpy.data.meshes.new('Slab_%d' % i); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(me); bm.free(); me.materials.append(dark)
        ob = bpy.data.objects.new('Slab_%d' % i, me); env.objects.link(ob)
        x, y = 5 + rr * math.cos(a), 6 + abs(rr * math.sin(a)) * 0.9
        ob.location = (x, y, h / 2); ob.scale = (R.uniform(2, 4), R.uniform(2, 4), h); ob.rotation_euler = (R.uniform(-0.06, 0.06), R.uniform(-0.06, 0.06), R.uniform(0, 3))

def build_film(A, B):
    a, b = A.anchors, B.anchors
    cam_dir = Vector((0.0, -1.0, -0.25))      # roughly toward the hero camera: lightning lies across this

    # ---------------------------------------------------------- the caster and the target
    move(A, 1, (-4.5, -5.0, 0), 126); move(B, 1, (5.0, 0.0, 0), -54)      # A on the left, turned toward the middle; B faces him
    pose(A, 1, 'idle'); pose(A, 14, 'idle'); pose(A, 30, 'point', ra=(0.12, -0.55, 0.85), torso=(-8, 0, 10), head=(-16, 0, -8))
    pose(A, 120, 'point', ra=(0.16, -0.45, 0.9), torso=(-12, 0, 14), head=(-20, 0, -10))
    pose(A, 172, 'point', ra=(0.2, -0.35, 0.95), torso=(-14, 0, 16), head=(-22, 0, -10))
    pose(A, 182, 'windR', torso=(-10, 0, -20)); pose(A, 186, 'point', ra=(0.0, -0.9, -0.45), torso=(22, 0, 26), head=(4, 0, -16))      # he closes his fist and drags it down
    pose(A, 210, 'point', ra=(-0.05, -0.5, -0.85), torso=(10, 0, 12)); pose(A, 236, 'idle')
    jitter(A, 60, 184, 0.01, 0.03, 3)
    pose(B, 1, 'guard'); pose(B, 36, 'guard'); pose(B, 46, 'hit'); pose(B, 60, 'fly', torso=(-30, 0, 0)); pose(B, 120, 'fly', torso=(-42, 0, 8), ra=(-0.7, -0.3, 0.5), la=(0.6, -0.5, 0.3))
    pose(B, 180, 'fly', torso=(-36, 0, -6))
    move(B, 40, (5.0, 0.0, 0), -54, 'QUAD_IN'); move(B, 70, (5.0, -1.6, 1.6), -40); move(B, 120, (5.2, -1.8, 2.2), -20); move(B, 180, (4.9, -1.7, 2.0), -50)
    jitter(B, 46, 184, 0.03, 0.05, 5)

    # ---------------------------------------------------------- air: fog, light rain, sparks
    fog = fx3.fog(centre=(5, 6, 14), size=(150, 110, 44), color=RED, density=0.002)
    fx3.fog_density(fog, [(1, 0.0015), (40, 0.003), (70, 0.006), (BOOM - 2, 0.008), (BOOM + 6, 0.006), (END, 0.003)])
    rain = fx3.streak_field('rain', centre=(5, 8, -2), size=(70, 46), n=420, height=30, speed=0.95, width=1.0, length=3.4, color=RED, strength=1.15, seed=1)
    fx3.alpha(rain, [(1, 0.0), (24, 0.0), (60, 1.0), (BOOM, 1.0), (BOOM + 26, 0.0)])
    rain2 = fx3.streak_field('rain_near', centre=(3, -6, -2), size=(30, 10), n=60, height=22, speed=1.3, width=0.8, length=4.5, color=RED, strength=1.1, seed=4)
    fx3.alpha(rain2, [(1, 0.0), (40, 0.0), (70, 0.8), (BOOM, 0.8), (BOOM + 20, 0.0)])
    stars = fx3.spark_field('stars', centre=(5, 3, 6), size=(34, 16, 12), n=150, drift=7, speed=0.05, scale=0.5, color=PINK, strength=1.35, seed=2)
    fx3.alpha(stars, [(1, 0.0), (36, 0.0), (64, 1.0), (BOOM + 30, 1.0), (END, 0.0)])

    # ---------------------------------------------------------- the three voids
    for i, (c, r, f0) in enumerate(((C0, R0, 36), (C1, R1, 46), (C2, R2, 54))):
        s = fx3.void_sphere('void%d' % i, tuple(c), r, RED, f0=f0, f1=BOOM, born=16)
        m.keys(s, 'scale', [(170, (r,) * 3, 'QUAD_IN'), (BOOM - 1, (r * 0.32,) * 3)])      # the collapse
        rg = fx3.ring('ring%d' % i, tuple(c), r * 1.16, tube=0.085, color=PINK, strength=1.25, f0=f0 + 8, f1=BOOM, tilt=(22 - i * 14, 10 * (i - 1)), spin=0.9 + 0.5 * i)
        m.keys(rg, 'scale', [(170, (r * 1.16,) * 3, 'QUAD_IN'), (BOOM - 1, (r * 0.4,) * 3)])
        rg2 = fx3.ring('ring%d_b' % i, tuple(c), r * 1.42, tube=0.022, color=PINK, strength=1.1, f0=f0 + 12, f1=BOOM, tilt=(-30 + i * 20, 24), spin=-1.6, flat=1.0)
        m.keys(rg2, 'scale', [(170, (r * 1.42,) * 3, 'QUAD_IN'), (BOOM - 1, (r * 0.5,) * 3)])
        ck = fx3.crackle('bolt%d' % i, tuple(c), r, f0 + 8, BOOM, color=(1.0, 0.44, 0.34), strength=1.45, every=3, variants=6, arcs=3, facing=cam_dir, seed=i + 1)
        m.keys(ck, 'scale', [(f0 + 7, (0.4,) * 3), (f0 + 14, (1, 1, 1)), (170, (1, 1, 1), 'QUAD_IN'), (BOOM - 1, (0.45,) * 3)])
        fx3.shock('born%d' % i, tuple(c), f0 + 8, r * 0.6, r * 3.2, 16, PINK, 1.3, tube=0.02)
        L = light('void%d' % i, pos=(c.x, c.y - r - 1.5, c.z), color=(1.0, 0.12, 0.08),
                  seq=[(f0 - 1, 0.0), (f0 + 10, 3500.0 * r), (168, 5000.0 * r), (BOOM - 1, 8000.0 * r), (BOOM + 3, 0.0)], radius=r * 0.5)
        fx3.flicker(bpy.data.objects['FX_void%d' % i], 0.3, 2.5, i)
    # blue blocks torn out of the ground, circling the big one: the one cold colour in the frame
    for i in range(5):
        bx = fx3.glow_box('cube%d' % i, (5, 0, 0.5), R.uniform(0.5, 1.1), BLUE, 1.3)
        fx3.life(bx, 44 + i * 4, BOOM + 30)
        x0, y0 = 5 + R.uniform(-7, 7), R.uniform(-5, 2)
        m.keys(bx, 'location', [(44 + i * 4, (x0, y0, 0.4), 'CUBIC_OUT')])
        fx3.orbit(bx, (C0.x, C0.y - 1.5, C0.z - 1.2), R0 + 1.6 + i * 0.5, 70 + i * 3, BOOM, turns=0.9 + 0.2 * i, height=-0.5 + 0.4 * i, phase=i * 1.3, tilt=0.45)
        d = Vector((math.cos(i * 1.3), -0.6, 0.5)).normalized()
        m.keys(bx, 'location', [(BOOM + 30, tuple(Vector(bx.location) + d * 40))]); fx3.alpha(bx, [(BOOM + 8, 1.0), (BOOM + 30, 0.0)])
    light('cold', pos=(C0.x, C0.y - 6, 3.0), color=(0.2, 0.4, 1.0), seq=[(60, 0.0), (80, 2500.0), (BOOM, 2500.0), (BOOM + 10, 0.0)], radius=1.0)

    # ---------------------------------------------------------- detonation
    kit.overlay('flash', [(BOOM - 1, 0.0, 'CONSTANT'), (BOOM, 0.7, 'LINEAR'), (BOOM + 4, 0.0)], rgb=(1.0, 0.8, 0.72))
    for i, (c, r) in enumerate(((C0, R0), (C1, R1), (C2, R2))):
        fx3.glow_ball('burst%d' % i, tuple(c), BOOM, r * 0.6, r * 3.0, 18, PINK, 1.5)
        fx3.shock('sh%d_a' % i, tuple(c), BOOM, r * 0.5, r * 9, 26, PINK, 1.4, tube=0.018)
        fx3.shock('sh%d_b' % i, tuple(c), BOOM + 3, r * 0.5, r * 6, 22, PINK, 1.2, tube=0.03, tilt=(60, 20))
        ck = fx3.crackle('burstbolt%d' % i, tuple(c), r * 1.6, BOOM, BOOM + 14, color=(1.0, 0.5, 0.4), strength=1.6, every=2, variants=5, arcs=5, facing=cam_dir, seed=20 + i)
        m.keys(ck, 'scale', [(BOOM, (0.7,) * 3, 'EXPO_OUT'), (BOOM + 14, (2.4,) * 3)])
    fx3.shock('ground', (C0.x, C0.y, 0.2), BOOM + 1, 3, 60, 34, PINK, 1.3, tube=0.012, flat_on_ground=True)
    light('boom', pos=(C0.x, C0.y - 5, C0.z), color=(1.0, 0.3, 0.2), seq=[(BOOM - 1, 0.0), (BOOM, 45000.0), (BOOM + 8, 9000.0), (BOOM + 30, 0.0)], radius=3)
    light('key', pos=(-8.5, -11.5, 7.0), color=(1.0, 0.45, 0.4), seq=[(1, 1500.0), (END, 1500.0)], radius=2)      # so the caster is never a black cut-out
    embers = fx3.spark_field('embers', centre=(5, 0, 5), size=(46, 20, 12), n=220, drift=-9, speed=0.12, scale=0.38, color=(1.0, 0.3, 0.16), strength=1.4, seed=7)
    fx3.alpha(embers, [(1, 0.0), (BOOM, 0.0), (BOOM + 4, 1.0), (END - 16, 0.8), (END, 0.0)])
    # the target is thrown clear and comes to rest
    pose(B, BOOM, 'hit'); pose(B, BOOM + 4, 'fly'); flat = dict(torso=(0, 0, 0), head=(-10, 0, 0), ra=(-0.9, 0.05, -0.4), la=(0.9, 0.05, -0.4), rl=(-0.25, 0, -1), ll=(0.25, 0, -1), root=(0, 0, 0))
    toss(B, BOOM, BOOM + 16, (4.9, -1.7, 2.0), (10.5, -6.5, 0), height=2.2, flips=1.25, yaw=-50, bounce=0.25, skid=2.6, skid_frames=9)
    pose(B, BOOM + 20, 'idle', **flat); pose(B, END, 'idle', **flat)

    # ---------------------------------------------------------- camera
    cam(1, (-9.5, -13.5, 1.5), (1.5, -1.5, 3.2), 30); cam(35, (-8.4, -13.0, 1.5), (2.0, -1.2, 3.8), 32, 'CONSTANT')
    cam(36, (2.6, -19.0, 1.3), (5.0, 1.0, 5.6), 27, cut=True); cam(110, (4.2, -14.5, 1.4), (5.0, 1.0, 5.9), 29, 'CONSTANT')      # the voids open
    cam(111, (-2.6, -1.4, 4.3), (-4.5, -5.0, 4.6), 38, cut=True); cam(138, (-3.0, -1.9, 4.4), (-4.5, -5.0, 4.6), 42, 'CONSTANT')     # his face, lit red
    cam(139, (10.8, -9.0, 5.4), (5.1, -1.8, 4.9), 30, cut=True); cam(168, (11.4, -8.0, 5.0), (5.1, -1.8, 5.0), 33, 'CONSTANT')       # the one who is caught
    cam(169, (4.8, -13.5, 1.2), (5.0, 1.2, 6.0), 26, cut=True); cam(BOOM - 1, (5.0, -11.8, 1.3), (5.0, 1.4, 6.3), 30, 'QUAD_IN')
    cam(BOOM + 8, (4.6, -16.0, 1.6), (4.8, 0.4, 4.8), 24, 'CUBIC_OUT'); cam(END, (2.6, -18.5, 2.2), (3.4, -1.0, 3.4), 24)
    shake(60, 170, 0.035, 4, 0.01); shake(170, BOOM, 0.12, 5, -0.6); shake(BOOM, BOOM + 30, 0.7, 6, 1.4)
    kit.overlay('tint', [(END - 12, 0.0, 'LINEAR'), (END, 1.0)], rgb=(0, 0, 0))

def finish():
    fx3.look(bloom=(0.6, 0.6, 0.55))
