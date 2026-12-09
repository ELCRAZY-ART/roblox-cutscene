# film_anime_example.py - "Purple": a 22 second anime-style fight in the 3D VFX style
# (660 film frames at 30 fps, rendered at 60 fps with stretch=2). Built with anime_vfx.py.
#
# B powers up in golden lightning and flash-steps in; A stops the punch dead with a blue barrier,
# drags B in with a blue orb, throws him away with a red one, then puts red and blue together
# into purple and fires it as a spiralling vortex.
# The look follows anime compositing: every shot is washed in the colour of the energy in it,
# the energy lights the characters, white-hot cores, many layers of wisps, needles, sparks and bokeh.
import bpy, math, random
from mathutils import Vector
import fxh as m
import kit
import mesh_vfx as fx3
import anime_vfx as ax
from kit import pose, move, cam, shake, sprint, toss, getup, jitter, light
from anime_vfx import uid, BLUE, RED, PURPLE, PINK, GOLD, AMBER, WHITE

END = 660
R = random.Random(5)
NIGHT = (0.35, 0.55, 1.0); BLUEG = (0.2, 0.45, 1.0); REDG = (1.0, 0.14, 0.1); PURPG = (0.55, 0.2, 1.0); GOLDG = (1.0, 0.62, 0.16)
LILAC = (0.8, 0.45, 1.0)

def where(anchor, f):
    """World position of an anchor (a hand, the chest) at frame f, as keyed so far."""
    sc = bpy.context.scene; sc.frame_set(f); return anchor.matrix_world.translation.copy()

def orbit(f0, f1, centre, r, a0, a1, h0, h1, lens0, lens1, look_h=3.4, roll0=0.0, roll1=0.0, r1=None, step=2):
    """Camera arcs round a point (angles in degrees from +X), easing in and out, keyed every `step` frames."""
    c = Vector(centre); r1 = r if r1 is None else r1
    for i, f in enumerate(list(range(f0, f1, step)) + [f1]):
        t = (f - f0) / max(f1 - f0, 1); e = 0.5 - 0.5 * math.cos(math.pi * t)
        a = math.radians(a0 + (a1 - a0) * e); rr = r + (r1 - r) * e
        cam(f, (c.x + rr * math.cos(a), c.y + rr * math.sin(a), h0 + (h1 - h0) * e), (c.x, c.y, look_h), lens0 + (lens1 - lens0) * e,
            roll=roll0 + (roll1 - roll0) * e, cut=(i == 0), interp='LINEAR' if f < f1 else None)

def dust(f, pos, n=8, seed=0):
    fx3.rocks(uid('du'), f, (pos[0], pos[1], 0.2), n, (0.12, 0.3), (0.12, 0.3), 26, up=1.2, seed=seed)

# ================================================================== the place
def build_env():
    sc = m.setup_scene(fps=30, frame_end=END, res=(1920, 1080))
    if sc.camera: bpy.data.objects.remove(sc.camera, do_unlink=True)
    kit.make_camera()
    nt = sc.world.node_tree; bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); ramp = nt.nodes.new('ShaderNodeValToRGB')
    ma = nt.nodes.new('ShaderNodeMath'); ma.operation = 'MULTIPLY_ADD'; ma.inputs[1].default_value = 0.5; ma.inputs[2].default_value = 0.5
    nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], ma.inputs[0]); nt.links.new(ma.outputs[0], ramp.inputs['Fac'])
    e = ramp.color_ramp.elements      # a deep night sky, a faint blue haze at the horizon
    e[0].position = 0.0; e[0].color = (0.001, 0.0015, 0.004, 1); e[1].position = 1.0; e[1].color = (0.0015, 0.002, 0.008, 1)
    k = e.new(0.5); k.color = (0.012, 0.025, 0.06, 1); k = e.new(0.58); k.color = (0.003, 0.006, 0.018, 1)
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color']); bg.inputs[1].default_value = 1.6
    sun = bpy.data.objects['Sun']; sun.data.energy = 1.1; sun.data.color = (0.55, 0.7, 1.0); sun.rotation_euler = (math.radians(62), 0, math.radians(200))      # moonlight from behind: a cold rim
    g = bpy.data.objects['Ground']; g.scale = (6, 6, 1)
    gm = bpy.data.materials['Baseplate']; b = gm.node_tree.nodes['Principled BSDF']; ch = gm.node_tree.nodes['Checker Texture']
    ch.inputs['Scale'].default_value = 90; ch.inputs['Color1'].default_value = (0.012, 0.013, 0.017, 1); ch.inputs['Color2'].default_value = (0.017, 0.018, 0.023, 1)
    b.inputs['Roughness'].default_value = 0.34      # a dark, slightly wet floor that mirrors the energy
    env = m._coll('Environment'); dark = m._pmat('Slab', (0.016, 0.018, 0.024), 0.45)
    import bmesh
    for i in range(26):      # standing stones round the arena, kept off the fight line
        a = i / 26 * math.tau + R.uniform(-0.1, 0.1); rr = R.uniform(36, 70); h = R.choice((4, 7, 11, 16, 24))
        me = bpy.data.meshes.new('Stone_%d' % i); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(me); bm.free(); me.materials.append(dark)
        ob = bpy.data.objects.new('Stone_%d' % i, me); env.objects.link(ob)
        y = rr * math.sin(a); y = y if abs(y) > 16 else 16 + abs(y)
        ob.location = (5 + rr * math.cos(a), y, h / 2); ob.scale = (R.uniform(2, 5), R.uniform(2, 5), h); ob.rotation_euler = (R.uniform(-0.06, 0.06), R.uniform(-0.06, 0.06), R.uniform(0, 3))

# ================================================================== the fight
def build_film(A, B):
    a, b = A.anchors, B.anchors
    ax.grade()
    fog = fx3.fog(centre=(5, 6, 20), size=(240, 180, 70), color=(0.75, 0.8, 1.0), density=0.0035)
    moon = fx3._link(bpy.data.objects.new('VFX_moon', fx3.sphere_mesh('VFX_moon', 48, 24)))
    moon.data.materials.append(fx3.glow_mat('AVFX_moon', 1.15, hot=0.3, hot_color=(1, 1, 1), soft=0.35)); moon.location = (-40, 190, 62); moon.scale = (16,) * 3; fx3.tint(moon, (0.7, 0.82, 1.0), 1.0)
    halo = fx3._link(bpy.data.objects.new('VFX_moonhalo', fx3.sphere_mesh('VFX_moonhalo', 32, 16)))
    halo.data.materials.append(fx3.glow_mat('AVFX_haze', 1.0, soft=3.2)); halo.location = moon.location; halo.scale = (44,) * 3; fx3.tint(halo, (0.4, 0.55, 1.0), 0.35)
    light('moon', pos=(-10, 16, 18), color=(0.5, 0.65, 1.0), seq=[(1, 9000.0), (END, 9000.0)], radius=5)      # back-light
    light('fill', pos=(0, -26, 8), color=(0.4, 0.5, 0.9), seq=[(1, 7000.0), (END, 7000.0)], radius=8)
    light('Akey', pos=(-2.5, -5.0, 6.5), color=(0.65, 0.72, 1.0), seq=[(1, 1800.0), (600, 1800.0), (601, 450.0), (END, 450.0)], radius=2)
    light('Bkey', follow=B.anchors['head'], color=(0.6, 0.7, 1.0), seq=[(1, 1600.0), (214, 1600.0), (216, 0.0, 'CONSTANT'), (271, 0.0), (276, 1200.0), (END, 1200.0)], radius=2)
    motes = fx3.spark_field('motes', centre=(4, 4, 7), size=(80, 40, 16), n=160, drift=5, speed=0.03, scale=0.22, color=(0.6, 0.75, 1.0), strength=1.2, seed=3)
    AX = (-8.0, 0.0)

    # ---------------------------------------------------------- 1. night (1-60)
    move(A, 1, (AX[0], AX[1], 0), 90); pose(A, 1, 'idle'); pose(A, 40, 'idle', head=(6, 0, -8)); pose(A, 60, 'idle', head=(-4, 0, 4))
    move(B, 1, (40, 2, 0), -90); pose(B, 1, 'idle')
    cam(1, (-20, -21, 0.9), (-8, 0, 3.6), 22, roll=4); cam(40, (-17, -17, 1.3), (-8, 0, 3.8), 25, 'CONSTANT', roll=2)
    cam(41, (-5.6, -1.6, 4.5), (-8, 0, 4.65), 62, cut=True); cam(60, (-5.9, -1.5, 4.55), (-8, 0, 4.65), 70, 'CONSTANT')
    ax.grade_key(1, NIGHT, 0.42, 0.02, 8, 0.004)

    # ---------------------------------------------------------- 2. B sprints in (61-120)
    move(B, 61, (34, 1.5, 0), -90, 'LINEAR'); move(B, 112, (9.5, 0, 0), -92, 'CUBIC_OUT'); move(B, 120, (8.0, 0, 0), -90)
    pose(B, 60, 'idle'); sprint(B, 61, 111, period=10, lean=22, stride=1.0)
    pose(B, 113, 'guard', root=(0, 0, -0.55), torso=(-8, 0, -18), rl=(-0.2, -0.6, -0.8), ll=(0.15, 0.3, -0.95)); pose(B, 120, 'guard', root=(0, 0, -0.3))
    dust(112, (9.6, 0)); fx3.burst(uid('sk'), 112, (9.6, 0, 0.3), 30, 0.4, 0.02, 18, 0.18, (0.6, 0.65, 0.8), 1.1, up=0.6, aim=(-1, 0, 0.3), spread=0.6, kind='shard', seed=2)
    cam(61, (32.5, -5.2, 0.7), (35.5, 1.5, 2.6), 20, 'LINEAR', cut=True); cam(90, (18.3, -5.0, 0.7), (21.0, 0.7, 2.6), 21, 'CONSTANT')
    cam(91, (1.4, -2.6, 0.8), (14, 0.5, 2.8), 26, cut=True); cam(120, (2.4, -2.9, 1.1), (8.5, 0, 3.1), 30, 'CONSTANT')
    ax.grade_key(61, NIGHT, 0.32, 0.02, 10, 0.005)

    # ---------------------------------------------------------- 3. golden lightning (121-215)
    BP = Vector((8.0, 0, 0)); BC = Vector((8.0, 0, 4.6))
    pose(B, 124, 'charge', root=(0, 0, -0.35)); pose(B, 136, 'brace', ra=(-0.75, 0.05, -0.62), la=(0.75, 0.05, -0.62), head=(-16, 0, 0), torso=(-10, 0, 0))
    pose(B, 176, 'brace', ra=(-0.8, 0.1, -0.5), la=(0.8, 0.1, -0.5), head=(-22, 0, 0), torso=(-14, 0, 0), rl=(-0.12, 0.15, -1), ll=(0.15, -0.2, -1))
    pose(B, 196, 'brace', ra=(-0.85, 0.15, -0.45), la=(0.85, 0.15, -0.45), head=(-26, 0, 0), torso=(-16, 0, 0)); pose(B, 200, 'brace', ra=(-0.9, -0.1, 0.2), la=(0.9, -0.1, 0.2), head=(-30, 0, 0), torso=(-20, 0, 0))
    pose(B, 212, 'guard', root=(0, 0, -0.2))
    move(B, 128, (8.0, 0, 0), -90, 'SINE_INOUT'); move(B, 156, (8.0, 0, 1.3), -90); move(B, 200, (8.0, 0, 1.6), -90, 'QUAD_IN'); move(B, 210, (8.0, 0, 0), -90)
    jitter(B, 140, 200, 0.008, 0.03, 4)
    orbit(121, 178, BP, 7.6, 215, 150, 0.8, 2.0, 24, 28, look_h=4.4, roll0=7, roll1=-5)
    cam(179, (5.0, -1.3, 5.2), (8, 0, 5.8), 48, cut=True); cam(199, (5.4, -1.15, 5.4), (8, 0, 5.9), 56, 'CONSTANT')
    cam(200, (-4.0, -9.0, 0.7), (8, 0, 4.4), 22, cut=True); cam(215, (-3.4, -8.4, 0.8), (8, 0, 4.0), 23, 'CONSTANT')
    ax.grade_key(121, GOLDG, 0.5, 0.03, 12, 0.008); ax.grade_key(200, GOLDG, 0.6, 0.04, 14, 0.016, 'LINEAR'); ax.grade_key(215, GOLDG, 0.45, 0.03, 12, 0.008)
    ax.storm('Bstorm', (8.0, 0, 5.0), 128, 212, radius=4.2, color=GOLD, every=2, per=2, reach=(0.8, 1.6), inner=0.2, width=0.07, branches=2, seed=1)
    ax.storm('Bground', (8.0, 0, 0), 150, 212, radius=5.0, color=GOLD, every=3, per=1, width=0.06, branches=2, ground=True, seed=2)
    ax.storm('Bclose', (8.0, 0, 5.4), 180, 200, radius=2.6, color=GOLD, every=3, per=1, width=0.022, branches=2, seed=3)
    fx3.crackle('Bhand_r', (0, 0, 0), 0.45, 136, 212, GOLD, 1.5, every=2, variants=5, arcs=2, facing=(-1, 0, 0), follow=b['handR'], seed=4)
    fx3.crackle('Bhand_l', (0, 0, 0), 0.45, 136, 212, GOLD, 1.5, every=2, variants=5, arcs=2, facing=(-1, 0, 0), follow=b['handL'], seed=5)
    shards = ax.drift('Bshards', (8, 0, -1), (12, 12, 2), n=70, height=12, speed=0.06, scale=0.55, kind='shard', dark=True, seed=6, f0=130, f1=230)
    sparks = ax.drift('Bsparks', (8, 0, -1), (14, 14, 3), n=90, height=12, speed=0.08, scale=0.18, kind='star', color=(1.0, 0.8, 0.4), strength=1.5, seed=7, f0=130, f1=230)
    fx3.alpha(sparks, [(130, 0.0), (150, 1.0), (215, 1.0), (230, 0.0)])
    lo = light('Bgold', follow=b['chest'], color=(1.0, 0.7, 0.3), seq=[(127, 0.0), (140, 4000.0), (178, 5000.0), (179, 1500.0), (199, 1800.0), (200, 12000.0), (212, 3000.0), (220, 0.0)], radius=1.5); fx3.flicker(lo, 0.35, 1.2, 3)
    light('Bground', pos=(8, -2, 0.6), color=GOLD, seq=[(148, 0.0), (160, 4000.0), (212, 4000.0), (220, 0.0)], radius=3)
    fx3.shock('Bring_g', (8, 0, 0.15), 140, 1.0, 9.0, 24, GOLD, 1.3, tube=0.016, flat_on_ground=True)
    ax.rays('Bburst', 200, 16, tuple(BC), n=44, length=(5, 16), width=0.22, color=GOLD, seed=8)
    fx3.glow_ball('Bburst_b', tuple(BC), 200, 0.6, 4.5, 12, GOLD, 1.5); fx3.shock('Bburst_s', tuple(BC), 200, 1.0, 14, 16, (1, 0.9, 0.6), 1.5, tube=0.018)
    fx3.burst('Bburst_p', 200, tuple(BC), 120, 1.3, 0.02, 24, 0.32, (1.0, 0.85, 0.5), 1.5, up=0.3, seed=9)
    kit.overlay('flash', [(199, 0.0, 'CONSTANT'), (200, 0.45, 'LINEAR'), (204, 0.0)], rgb=(1.0, 0.92, 0.75))
    shake(200, 214, 0.25, 11)

    # ---------------------------------------------------------- 4. flash step, the blue barrier (216-270)
    P0 = Vector((8.0, 0, 3.0)); P1 = Vector((-5.2, 0.2, 3.0)); FIST = Vector((-6.85, -0.15, 3.35))
    cam(216, (0.5, -15.0, 2.4), (1.2, 0, 2.8), 22, cut=True); cam(219, (0.2, -14.6, 2.4), (-2.5, 0, 2.8), 22, 'CONSTANT')
    cam(220, (-6.4, -7.4, 3.0), (-6.6, 0, 3.3), 33, 'CUBIC_OUT', cut=True); cam(235, (-6.6, -6.9, 3.0), (-6.6, 0, 3.3), 36, 'CONSTANT')
    cam(236, (-6.7, -4.4, 1.5), (-6.9, 0, 3.5), 26, roll=12, cut=True); cam(252, (-6.75, -4.1, 1.55), (-6.9, 0, 3.5), 28, 'CONSTANT', roll=9)
    cam(253, (-2.0, -12.5, 2.2), (-2.5, 0, 2.8), 27, cut=True); cam(270, (-1.6, -12.0, 2.2), (-1.0, 0, 2.8), 28, 'CONSTANT')
    ax.grade_key(216, GOLDG, 0.4, 0.03, 12, 0.01); ax.grade_key(220, (0.65, 0.75, 1.0), 0.32, 0.025, 12, 0.02); ax.grade_key(226, (0.65, 0.75, 1.0), 0.32, 0.025, 12, 0.008, 'LINEAR')
    ax.grade_key(236, (0.75, 0.75, 1.0), 0.3, 0.025, 12, 0.01); ax.grade_key(253, NIGHT, 0.32, 0.02, 10, 0.006)
    pose(B, 216, 'dash'); move(B, 216, (8.0, 0, 0), -90, 'CONSTANT'); move(B, 218, (-0.5, 0.1, 0.4), -90, 'LINEAR'); move(B, 220, (-5.2, 0.2, 0), -90)
    pose(B, 218, 'windR'); pose(B, 220, 'punchR'); pose(B, 236, 'punchR', torso=(20, 0, 34)); jitter(B, 221, 250, 0.03, 0.01, 12)
    ax.bolt(uid('step'), tuple(P0), tuple(P1), 217, 7, GOLD, width=0.16, branches=4, seed=21)
    ax.bolt(uid('step'), tuple(P0 + Vector((0, 0, 1.4))), tuple(P1 + Vector((0, 0, 1.0))), 218, 6, GOLD, width=0.09, branches=3, seed=22)
    fx3.burst(uid('stp'), 218, (1.5, 0, 2.8), 40, 0.6, 0.0, 12, 0.26, GOLD, 1.5, kind='needle', aim=(-1, 0, 0), spread=0.3, seed=23)
    # A does not move: the punch stops a hand's width from him
    pose(A, 216, 'idle', head=(-4, 0, 4)); pose(A, 222, 'idle', head=(-2, 0, -6)); pose(A, 240, 'idle', head=(-6, 0, -2))
    for i in range(4):
        fx3.shock(uid('bar'), tuple(FIST), 220 + i * 3, 0.4, 3.6 + i, 14, (0.45, 0.7, 1.0), 1.4, tube=0.02, tilt=(0, 90 - R.uniform(-15, 15)))
    ax.rays('clash', 220, 14, tuple(FIST), n=40, length=(3, 11), width=0.12, color=(1.0, 0.7, 0.3), seed=24, core=False)
    ax.storm('fist', tuple(FIST), 220, 250, radius=1.8, color=GOLD, every=2, per=1, width=0.025, branches=2, seed=25)
    fx3.burst('clash_p', 220, tuple(FIST), 110, 1.0, 0.03, 22, 0.28, (1, 0.8, 0.45), 1.5, aim=(1, 0, 0.2), spread=1.2, seed=26)
    light('clash', pos=tuple(FIST + Vector((0, -4.5, 1.0))), color=(0.8, 0.85, 1.0), seq=[(219, 0.0), (220, 500.0), (226, 120.0), (250, 100.0), (256, 0.0)], radius=2)
    kit.overlay('flash', [(219, 0.0, 'CONSTANT'), (220, 0.3, 'LINEAR'), (222, 0.0)], rgb=(1, 1, 1))
    shake(220, 236, 0.32, 12)
    # A flicks two fingers: B is shoved back across the floor
    pose(A, 254, 'idle', ra=(0.2, -0.85, 0.15), head=(-4, 0, 0)); pose(A, 258, 'palm'); pose(A, 266, 'palm'); pose(A, 270, 'idle')
    fx3.shock('push', (-6.4, 0, 3.2), 256, 0.5, 3.2, 10, (0.5, 0.75, 1.0), 1.4, tube=0.02, tilt=(0, 90))
    pose(B, 256, 'hit'); pose(B, 262, 'guard', root=(0, 0, -0.5), torso=(-6, 0, 0)); pose(B, 270, 'guard', root=(0, 0, -0.35))
    toss(B, 256, 266, (-5.2, 0.2, 0), (3.4, 0, 0), height=0.6, yaw=-90, bounce=0, skid=1.6, skid_frames=8)
    dust(262, (2.0, 0)); dust(266, (3.6, 0), seed=1)

    # ---------------------------------------------------------- 5. blue: pull (271-350)
    pose(A, 274, 'palm', ra=(0.15, -0.95, 0.35)); pose(A, 300, 'palm', ra=(0.12, -0.97, 0.3)); pose(A, 330, 'palm', ra=(0.1, -0.98, 0.25), torso=(-4, 0, 10))
    blue = ax.orb('blue', 276, 352, 0.85, BLUE, follow=a['handR'], core=(0.85, 0.95, 1.0), strands=18, spin=1.1, pull_in=True, seed=31, light=7000.0, die=4)
    cam(271, (-12.0, 2.6, 4.4), (-3.5, 0, 3.2), 30, cut=True); cam(300, (-11.4, 2.4, 4.3), (-3.0, 0, 3.2), 32, 'CONSTANT')
    cam(301, (-4.2, -6.2, 2.2), (-7.2, 0, 3.7), 30, cut=True); cam(325, (-4.5, -5.8, 2.3), (-7.2, 0, 3.8), 33, 'CONSTANT')
    cam(326, (-1.0, -13.0, 2.4), (-0.5, 0, 2.8), 26, cut=True); cam(350, (-3.0, -12.5, 2.4), (-4.0, 0, 2.8), 27, 'CONSTANT')
    ax.grade_key(271, BLUEG, 0.55, 0.03, 12, 0.008)
    pose(B, 300, 'guard', root=(0, 0, -0.5), torso=(-14, 0, 0)); pose(B, 312, 'hit'); pose(B, 322, 'fly', torso=(30, 0, 0), ra=(-0.5, -0.8, 0.2), la=(0.5, -0.8, 0.2)); pose(B, 345, 'fly', torso=(40, 0, 0))
    move(B, 300, (3.4, 0, 0), -90, 'QUAD_IN'); move(B, 312, (2.6, 0, 0.2), -90, 'QUAD_IN'); move(B, 345, (-4.6, 0, 1.0), -90)
    dust(304, (3.2, 0), 10, 3)
    ax.pull('bluewind', 290, 350, R=11, n=120, color=(0.5, 0.75, 1.0), pos=(-6.4, -0.3, 3.4), inward=True, speed=0.7, length=2.8, width=0.5, flat=0.5, r_min=1.0, seed=32)
    rk = ax.dark_mat()
    import bmesh
    for i in range(16):      # rubble torn off the floor and dragged into the orb
        me = bpy.data.meshes.new('VFX_drag%d' % i); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(me); bm.free(); me.materials.append(rk)
        ob = fx3._link(bpy.data.objects.new('VFX_drag%d' % i, me)); s = R.uniform(0.18, 0.55); ob.scale = (s, s * R.uniform(0.5, 1.1), s * R.uniform(0.4, 1.0))
        p0 = Vector((R.uniform(-3, 9), R.uniform(-5, 5), 0.2)); tg = Vector((-6.4, -0.3, 3.4)); fs = R.randint(292, 330); dur = R.randint(14, 24)
        seq = [(fs, tuple(p0), 'QUAD_IN'), (fs + dur, tuple(tg + (p0 - tg).normalized() * 0.6))]
        m.keys(ob, 'location', seq); m.keys(ob, 'rotation_euler', [(fs, (0, 0, 0), 'LINEAR'), (fs + dur, (R.uniform(-8, 8), R.uniform(-8, 8), R.uniform(-8, 8)))]); fx3.life(ob, fs, fs + dur)

    # ---------------------------------------------------------- 6. red: push (351-405)
    pose(A, 340, 'palm', la=(-0.3, -0.6, -0.3), ra=(0.1, -0.98, 0.25)); pose(A, 349, 'windL', 'QUAD_IN'); pose(A, 352, 'palm', la=(-0.12, -0.98, 0.18), ra=(0.4, 0.3, -0.85), torso=(10, 0, -24)); pose(A, 380, 'idle')
    red = ax.orb('red', 341, 353, 0.55, RED, follow=a['handL'], core=(1.0, 0.85, 0.75), strands=10, spin=1.3, pull_in=False, seed=33, light=4000.0, die=2, born=6)
    RP = Vector((-6.2, 0.4, 3.4))
    ax.nova('redburst', 352, tuple(RP), RED, size=0.24, core=(1.0, 0.8, 0.75), rays_n=40, sparks=200, light=14000.0, seed=34, life_=26)
    ax.pull('redout', 352, 372, R=10, n=100, color=(1.0, 0.35, 0.25), pos=tuple(RP), inward=False, speed=1.2, length=3.0, width=0.5, flat=0.4, r_min=0.6, seed=35)
    kit.overlay('flash', [(351, 0.0, 'CONSTANT'), (352, 0.35, 'LINEAR'), (355, 0.0)], rgb=(1.0, 0.75, 0.7))
    pose(B, 352, 'hit'); pose(B, 356, 'fly'); flat = dict(torso=(0, 0, 0), head=(-10, 0, 0), ra=(-0.9, 0.05, -0.4), la=(0.9, 0.05, -0.4), rl=(-0.25, 0, -1), ll=(0.25, 0, -1), root=(0, 0, 0))
    pose(B, 384, 'idle', **flat); pose(B, 470, 'idle', **flat)
    toss(B, 352, 380, (-4.6, 0, 1.0), (22.0, 0.5, 0), height=4.5, flips=1.5, yaw=-90, bounce=0.3, skid=3.5, skid_frames=12)
    dust(380, (22, 0.5), 14, 5); fx3.shock('Bland', (22, 0.5, 0.15), 380, 1.0, 8, 18, (0.9, 0.5, 0.4), 1.1, tube=0.015, flat_on_ground=True)
    cam(351, (-6.0, -6.8, 3.2), (-5.8, 0, 3.3), 32, cut=True); cam(360, (-6.2, -7.4, 3.2), (-4.0, 0, 3.4), 30, 'CONSTANT')
    sc = bpy.context.scene
    for i, f in enumerate(range(361, 386, 3)):      # the camera whips after him as he flies
        p = B.arm.location.copy(); sc.frame_set(f); p = B.arm.matrix_world.translation.copy()
        cam(f, (3.0, -17.0, 3.2), (p.x, p.y, p.z + 2.2), 30 if f < 378 else 34, cut=(i == 0), interp='LINEAR')
    cam(386, (13.5, -11.0, 1.4), (22, 0.5, 1.0), 30, cut=True); cam(405, (14.0, -10.0, 1.4), (22, 0.5, 1.2), 32, 'CONSTANT')
    ax.grade_key(351, REDG, 0.58, 0.035, 14, 0.02); ax.grade_key(358, REDG, 0.5, 0.03, 12, 0.008, 'LINEAR'); ax.grade_key(386, (0.9, 0.5, 0.6), 0.3, 0.02, 10, 0.006)
    shake(352, 368, 0.45, 13)

    # ---------------------------------------------------------- 7. purple: red and blue together (406-520)
    pose(A, 406, 'orbs', head=(-4, 0, 0)); pose(A, 440, 'orbs', ra=(-0.88, -0.3, 0.12), la=(0.88, -0.3, 0.12), head=(-8, 0, 0))
    pose(A, 450, 'merge', 'QUAD_IN'); pose(A, 462, 'merge', ra=(0.3, -0.95, 0.05), la=(-0.3, -0.95, 0.05)); pose(A, 474, 'point', ra=(0.0, -1.0, 0.12), la=(0.25, 0.25, -0.95)); pose(A, 518, 'point', ra=(0.0, -1.0, 0.1), torso=(-4, 0, 18))
    jitter(A, 470, 518, 0.004, 0.02, 21)
    ax.orb('blue2', 408, 462, 0.75, BLUE, follow=a['handR'], core=(0.85, 0.95, 1.0), strands=16, spin=1.1, pull_in=True, seed=41, light=4500.0, die=5)
    ax.orb('red2', 410, 462, 0.75, RED, follow=a['handL'], core=(1.0, 0.85, 0.75), strands=16, spin=-1.1, pull_in=False, seed=42, light=4500.0, die=5)
    purple = ax.orb('purple', 458, 524, 1.0, PURPLE, follow=a['handR'], core=(0.98, 0.9, 1.0), strands=26, spin=1.4, pull_in=True, seed=43, light=5000.0, die=3, haze=0.3, born=8)
    m.keys(purple, 'scale', [(466, (1.0,) * 3), (476, (1.25,) * 3), (500, (1.7,) * 3), (520, (2.0,) * 3)])      # it keeps growing once he points
    ax.rays('merge', 460, 18, tuple(where(a['handR'], 460)), n=48, length=(4, 15), width=0.12, color=PURPLE, seed=44, core=False)
    fx3.shock('merge_s', tuple(where(a['handR'], 460)), 460, 0.6, 9, 16, (0.9, 0.7, 1.0), 1.5, tube=0.02)
    kit.overlay('flash', [(459, 0.0, 'CONSTANT'), (460, 0.25, 'LINEAR'), (463, 0.0)], rgb=(0.95, 0.85, 1.0))
    bokeh = ax.drift('bokeh', (-6, 0, 0), (18, 16, 5), n=70, height=8, speed=0.025, scale=0.14, kind='sphere', color=PINK, strength=1.1, tumble=0.3, seed=45, f0=446, f1=END)
    fx3.alpha(bokeh, [(446, 0.0), (466, 0.45), (END - 10, 0.35), (END, 0.0)])
    glints = ax.drift('glints', (-7, 0, 0), (16, 14, 4), n=140, height=9, speed=0.035, scale=0.2, kind='star', color=(1.0, 0.7, 1.0), strength=1.5, seed=46, f0=456, f1=END)
    fx3.alpha(glints, [(456, 0.0), (470, 1.0), (END - 10, 0.8), (END, 0.0)])
    ax.storm('Pground', (-8, 0, 0), 476, 520, radius=5.5, color=(0.7, 0.35, 1.0), every=3, per=1, width=0.05, branches=2, ground=True, seed=47)
    pshards = ax.drift('Pshards', (-8, 0, -1), (12, 12, 2), n=60, height=10, speed=0.05, scale=0.5, kind='shard', dark=True, seed=48, f0=470, f1=600)
    light('Pfill', pos=(-3, -4, 2), color=(0.6, 0.3, 1.0), seq=[(456, 0.0), (470, 3000.0), (520, 5000.0), (526, 0.0)], radius=3)
    cam(406, (-1.2, -1.3, 3.9), (-8, 0, 3.7), 30, cut=True); cam(445, (-2.2, -1.1, 3.85), (-8, 0, 3.75), 33, 'CONSTANT')
    cam(446, (-3.2, -5.2, 2.6), (-6.6, 0, 3.6), 34, cut=True); cam(470, (-3.5, -4.9, 2.7), (-6.6, 0, 3.6), 37, 'CONSTANT')
    orbit(471, 505, AX, 7.8, -62, 26, 0.7, 1.5, 21, 25, look_h=3.6, roll0=2, roll1=-8)
    pose(B, 470, 'idle', **flat); getup(B, 478, 498); pose(B, 486, 'kneel'); pose(B, 498, 'rise'); pose(B, 512, 'guard', head=(10, 0, 0))
    cam(506, (33.5, -4.5, 1.3), (16, 0, 3.4), 28, cut=True); cam(520, (33.2, -4.3, 1.35), (16, 0, 3.6), 30, 'CONSTANT')
    ax.grade_key(406, (0.85, 0.75, 0.95), 0.12, 0.012, 16, 0.006); ax.grade_key(446, PURPG, 0.35, 0.03, 14, 0.01)
    ax.grade_key(458, PURPG, 0.35, 0.03, 14, 0.02, 'LINEAR'); ax.grade_key(470, PURPG, 0.6, 0.04, 14, 0.008); ax.grade_key(506, PURPG, 0.62, 0.035, 12, 0.008)

    # ---------------------------------------------------------- 8. fire (521-600)
    HIT = 536; BT = where(b['centre'], HIT - 2); BT.z = 2.6
    pose(A, 521, 'fire', ra=(0.1, -1.0, 0.1), la=(0.15, -0.9, 0.2), torso=(14, 0, 0)); pose(A, 560, 'fire', ra=(0.1, -1.0, 0.08), la=(0.15, -0.92, 0.15), torso=(16, 0, 0)); pose(A, 586, 'idle', head=(-4, 0, 0))
    O = where(a['handR'], 524); d = (BT - O).normalized(); L = (BT - O).length + 3
    ax.vortex('vortex', tuple(O), tuple(d), 523, 566, radius=2.0, length=L, color=PURPLE, core=(0.98, 0.9, 1.0), ribbons=8, spin=0.55, grow=13, seed=51, light=14000.0, debris=22)
    ax.nova('nova', HIT, tuple(BT), PURPLE, size=0.8, core=(1.0, 0.95, 1.0), rays_n=56, sparks=360, light=40000.0, seed=52, life_=44)
    ax.storm('Nstorm', tuple(BT + Vector((0, 0, 3))), HIT, HIT + 30, radius=9, color=(0.75, 0.45, 1.0), every=2, per=2, width=0.12, branches=3, seed=53)
    embers = ax.drift('embers', (20, 0, 0), (40, 30, 4), n=200, height=16, speed=0.06, scale=0.24, kind='star', color=(0.85, 0.55, 1.0), strength=1.5, seed=54, f0=HIT, f1=END)
    fx3.alpha(embers, [(HIT, 0.0), (HIT + 10, 1.0), (END - 10, 0.8), (END, 0.0)])
    kit.overlay('flash', [(HIT - 1, 0.0, 'CONSTANT'), (HIT, 0.9, 'LINEAR'), (HIT + 6, 0.0)], rgb=(1.0, 0.95, 1.0))
    fx3.fog_density(fog, [(1, 0.0035), (HIT - 1, 0.0035), (HIT + 4, 0.008), (HIT + 60, 0.0045), (END, 0.004)])
    pose(B, HIT - 6, 'guard', ra=(0.3, -0.8, 0.4), la=(-0.3, -0.8, 0.4), head=(14, 0, 0)); pose(B, HIT, 'hit'); pose(B, HIT + 4, 'fly')
    toss(B, HIT, HIT + 22, (BT.x, BT.y, 0), (BT.x + 14, BT.y + 1.5, 0), height=6.0, flips=1.25, yaw=-90, bounce=0.2, skid=3.0, skid_frames=10)
    cam(521, (-11.5, -9.5, 1.5), (3, 0, 3.0), 22, cut=True); cam(535, (-11.0, -9.0, 1.6), (5, 0, 3.0), 23, 'CONSTANT')
    cam(HIT, (6.0, -38.0, 5.0), (20, 0, 7.0), 24, cut=True); cam(575, (5.0, -42.0, 5.4), (20, 0, 7.5), 23, 'CONSTANT')
    cam(576, (-3.6, -3.6, 2.2), (-8, 0, 3.6), 30, cut=True); cam(600, (-3.9, -3.3, 2.3), (-8, 0, 3.7), 33, 'CONSTANT')
    ax.grade_key(521, PURPG, 0.62, 0.04, 14, 0.012); ax.grade_key(HIT, (0.9, 0.75, 1.0), 0.3, 0.06, 18, 0.03); ax.grade_key(HIT + 8, PURPG, 0.55, 0.045, 14, 0.012, 'LINEAR')
    ax.grade_key(576, PURPG, 0.55, 0.04, 12, 0.008)
    shake(HIT, HIT + 38, 0.9, 14, 1.4); shake(524, HIT, 0.07, 15, 0.01)

    # ---------------------------------------------------------- 9. after (601-660)
    pose(A, 610, 'idle', head=(-8, 0, 6)); pose(A, 640, 'idle', head=(-10, 0, 4))
    cam(601, (-5.6, -1.4, 4.6), (-8, 0, 4.65), 52, cut=True); cam(END, (-5.9, -1.3, 4.6), (-8, 0, 4.65), 62)
    light('after', pos=(-3, -2, 6), color=(0.75, 0.45, 1.0), seq=[(576, 0.0), (590, 1200.0), (600, 1200.0), (601, 500.0), (END, 500.0)], radius=3)
    ax.grade_key(601, (0.75, 0.35, 1.0), 0.5, 0.035, 12, 0.006)
    kit.overlay('tint', [(END - 18, 0.0, 'LINEAR'), (END, 1.0)], rgb=(0, 0, 0))

def finish():
    sc = bpy.context.scene      # build.py's kit.look() put its own bloom in; switch back to the anime grade
    sc.compositing_node_group = ax.G['ng']; sc.eevee.taa_render_samples = 32
    for ld in bpy.data.lights:      # no hot specular blobs of every point light on the wet floor
        if ld.type == 'POINT':
            ld.specular_factor = 0.0
            ld.volume_factor = 0.0 if ld.name in ('FX_fill', 'FX_Akey', 'FX_Bkey', 'FX_moon') else 0.2      # no glowing balls of fog round every light
