# film_elements_example.py - "Elemental Duel": a 40 second fight in the 3D mesh VFX style
# (1200 film frames at 30 fps, rendered at 60 fps with stretch=2).
# A (lightning, ice, wind, the sky spear) against B (fire meteors, the blade storm, magma).
# Every ability has its own shape and colour; nothing is a sprite and nothing has an outline.
import bpy, math, random
from mathutils import Vector
import fxh as m
import kit
import mesh_vfx as fx3
from kit import pose, move, cam, shake, run, walk, toss, getup, jitter, light

END = 1200
R = random.Random(9)
FIRE = (1.0, 0.36, 0.09); EMBER = (1.0, 0.18, 0.04); BOLT = (1.0, 0.86, 0.36); ICE = (0.4, 0.82, 1.0)
BLADE = (0.3, 1.0, 0.6); WIND = (0.42, 0.78, 1.0); MAGMA = (1.0, 0.27, 0.05); GOLD = (1.0, 0.8, 0.36); WHITE = (1.0, 0.95, 0.9)
_n = [0]

def uid(tag):
    _n[0] += 1; return '%s%d' % (tag, _n[0])

def yaw_to(dx, dy):
    """Rig yaw (degrees) that faces along (dx, dy). Yaw 0 faces -Y, 90 faces +X."""
    return math.degrees(math.atan2(dx, -dy))

def travel(rig, keys, face=None):
    """Move a rig through [(frame, (x, y))], turned the way it is going (or toward `face`, a point)."""
    prev = None
    for i, (f, p) in enumerate(keys):
        q = keys[min(i + 1, len(keys) - 1)][1] if i + 1 < len(keys) else keys[i - 1][1]
        d = (q[0] - p[0], q[1] - p[1]) if i + 1 < len(keys) else (p[0] - q[0], p[1] - q[1])
        if face is not None: d = (face[0] - p[0], face[1] - p[1])
        y = yaw_to(*d)
        if prev is not None:
            while y - prev > 180: y -= 360
            while y - prev < -180: y += 360
        prev = y; move(rig, f, (p[0], p[1], 0), y)

def flashlight(f, pos, color, power, life_=8):
    light(uid('L'), pos=(pos[0], pos[1] - 1.5, max(pos[2], 1.0)), color=color, seq=[(f - 1, 0.0), (f, power), (f + life_, 0.0)], radius=0.6)

def hit(f, pos, color, size=1.0, sparks=40, kind='star', quake=0.14):
    """A blow landing: a pop of light, a thin shock ring, sparks, a flash on the fighters, a shake."""
    fx3.glow_ball(uid('hb'), pos, f, 0.35 * size, 1.7 * size, 8, color, 1.5)
    fx3.shock(uid('hs'), pos, f, 0.5 * size, 5.0 * size, 12, color, 1.4, tube=0.025)
    fx3.burst(uid('hp'), f, pos, sparks, 0.8, 0.02, 18, 0.3 * size ** 0.5, color, 1.4, kind=kind, seed=_n[0])
    flashlight(f, pos, color, 2500 * size)
    if quake: shake(f, f + 7, quake, _n[0])

def blast(f, pos, color, size=1.0, sparks=90, rock=8, quake=0.4, ember=None):
    """An explosion on the ground: a ball of light, a ring in the air and one along the floor, sparks, flying rubble."""
    p = (pos[0], pos[1], max(pos[2], 0.6))
    fx3.glow_ball(uid('bb'), p, f, 0.7 * size, 3.4 * size, 16, color, 1.5)
    fx3.shock(uid('bs'), p, f, 0.6 * size, 8.0 * size, 18, color, 1.4, tube=0.02)
    fx3.shock(uid('bg'), (pos[0], pos[1], 0.15), f + 1, 1.0 * size, 12.0 * size, 24, color, 1.2, tube=0.014, flat_on_ground=True)
    fx3.burst(uid('bp'), f, p, sparks, 1.1, 0.03, 26, 0.38 * size ** 0.5, ember or color, 1.4, up=0.9, seed=_n[0])
    if rock: fx3.rocks(uid('br'), f, (pos[0], pos[1], 0.3), rock, (0.2, 0.5), (0.25, 0.7), 34, seed=_n[0])
    flashlight(f, p, color, 9000 * size, 12)
    if quake: shake(f, f + 16, quake, _n[0])

# ================================================================== the place
def build_env():
    sc = m.setup_scene(fps=30, frame_end=END, res=(1920, 1080))
    if sc.camera: bpy.data.objects.remove(sc.camera, do_unlink=True)
    kit.make_camera()
    nt = sc.world.node_tree; bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); ramp = nt.nodes.new('ShaderNodeValToRGB')
    ma = nt.nodes.new('ShaderNodeMath'); ma.operation = 'MULTIPLY_ADD'; ma.inputs[1].default_value = 0.5; ma.inputs[2].default_value = 0.5
    nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], ma.inputs[0]); nt.links.new(ma.outputs[0], ramp.inputs['Fac'])
    e = ramp.color_ramp.elements      # a cold night: nearly black overhead, a band of deep teal at the horizon
    e[0].position = 0.0; e[0].color = (0.002, 0.003, 0.006, 1); e[1].position = 1.0; e[1].color = (0.003, 0.006, 0.02, 1)
    k = e.new(0.5); k.color = (0.02, 0.07, 0.11, 1); k = e.new(0.6); k.color = (0.006, 0.02, 0.05, 1)
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color']); bg.inputs[1].default_value = 2.2
    sun = bpy.data.objects['Sun']; sun.data.energy = 2.0; sun.data.color = (0.6, 0.75, 1.0); sun.rotation_euler = (math.radians(58), 0, math.radians(140))
    g = bpy.data.objects['Ground']; g.scale = (5, 5, 1)
    gm = bpy.data.materials['Baseplate']; b = gm.node_tree.nodes['Principled BSDF']; ch = gm.node_tree.nodes['Checker Texture']
    ch.inputs['Scale'].default_value = 70; ch.inputs['Color1'].default_value = (0.018, 0.02, 0.026, 1); ch.inputs['Color2'].default_value = (0.026, 0.028, 0.036, 1)
    b.inputs['Roughness'].default_value = 0.3
    env = m._coll('Environment'); dark = m._pmat('Slab', (0.03, 0.034, 0.045), 0.6)
    import bmesh
    for i in range(22):      # standing stones round the arena, kept off the fight line
        a = i / 22 * math.tau + R.uniform(-0.1, 0.1); rr = R.uniform(34, 60); h = R.choice((3, 6, 10, 15, 22))
        me = bpy.data.meshes.new('Stone_%d' % i); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(me); bm.free(); me.materials.append(dark)
        ob = bpy.data.objects.new('Stone_%d' % i, me); env.objects.link(ob)
        y = rr * math.sin(a); y = y if abs(y) > 14 else 14 + abs(y)
        ob.location = (3 + rr * math.cos(a), y, h / 2); ob.scale = (R.uniform(2, 4.5), R.uniform(2, 4.5), h); ob.rotation_euler = (R.uniform(-0.05, 0.05), R.uniform(-0.05, 0.05), R.uniform(0, 3))

# ================================================================== the fight
def build_film(A, B):
    a, b = A.anchors, B.anchors
    fog = fx3.fog(centre=(3, 6, 20), size=(220, 160, 70), color=(0.55, 0.65, 1.0), density=0.0025)
    light('moon', pos=(-6, -14, 16), color=(0.55, 0.7, 1.0), seq=[(1, 14000.0), (END, 14000.0)], radius=4)
    motes = fx3.spark_field('motes', centre=(3, 4, 6), size=(70, 30, 14), n=120, drift=5, speed=0.03, scale=0.28, color=(0.6, 0.8, 1.0), strength=1.2, seed=3)

    # ---------------------------------------------------------- 1. stand-off (1-75)
    move(A, 1, (-10, 0, 0), 90); move(B, 1, (10, 0, 0), -90)
    pose(A, 1, 'idle'); pose(B, 1, 'idle'); pose(B, 30, 'idle'); pose(B, 44, 'guard'); pose(A, 50, 'idle'); pose(A, 64, 'guard')
    fx3.held('Bfist_r', b['handR'], 34, 96, 0.25, 0.6, FIRE); fx3.held('Bfist_l', b['handL'], 38, 108, 0.22, 0.55, FIRE)
    light('Bfists', follow=b['chest'], color=FIRE, seq=[(33, 0.0), (48, 900.0), (150, 900.0), (160, 0.0)])
    fx3.crackle('Ahand', (0, 0, 0), 0.55, 54, 76, BOLT, 1.5, every=2, variants=5, arcs=2, facing=(0, -1, 0), follow=a['handR'], seed=3)
    light('Ahand', follow=a['handR'], color=BOLT, seq=[(53, 0.0), (58, 700.0), (76, 700.0), (80, 0.0)])
    cam(1, (0, -30, 1.6), (0, 0, 3.6), 26); cam(34, (0, -23, 1.8), (0, 0, 3.6), 30, 'CONSTANT')
    cam(35, (6.6, -3.4, 4.3), (10, 0, 4.3), 40, cut=True); cam(54, (7.2, -2.9, 4.4), (10, 0, 4.3), 44, 'CONSTANT')
    cam(55, (-6.6, -3.4, 4.3), (-10, 0, 4.3), 40, cut=True); cam(75, (-7.3, -2.8, 4.4), (-10, 0, 4.3), 46, 'CONSTANT')

    # ---------------------------------------------------------- 2. fire meteors (76-200)
    pose(B, 76, 'guard', root=(0, 0, -0.4)); pose(B, 82, 'guard', rl=(-0.1, -0.5, -0.8), ll=(0.1, 0.4, -0.9)); pose(B, 88, 'guard', root=(0, 0, -0.45))
    toss(B, 78, 88, (10, 0, 0), (15, 0, 0), height=2.0, yaw=-90, bounce=0, skid=0)      # he springs back to make room
    shots = [(96, (-9.0, 0.6)), (108, (-5.6, 3.4)), (120, (-1.6, -3.2)), (132, (2.2, 2.9)), (146, (4.6, 0.4))]
    for i, (f, tg) in enumerate(shots):
        arm = 'R' if i % 2 == 0 else 'L'
        pose(B, f - 5, 'wind' + arm, 'QUAD_IN'); pose(B, f, 'punch' + arm); pose(B, f + 5, 'guard')
        fx3.comet('meteor%d' % i, f, f + 13, (13.8, 0.6 if arm == 'L' else -0.6, 4.0), (tg[0], tg[1], 0.6), height=5.5 - i * 0.4, radius=0.75, color=FIRE, strength=1.5)
        fx3.burst(uid('mz'), f, (13.8, 0, 4.0), 16, 0.5, 0.01, 12, 0.22, FIRE, 1.4, aim=(-1, 0, 0.4), spread=0.5, seed=i)
        blast(f + 13, (tg[0], tg[1], 0.4), FIRE, 1.15, 70, 6, 0.3, EMBER)
    # A runs the gauntlet
    travel(A, [(88, (-10, 0)), (106, (-6.2, 3.2)), (122, (-2.2, -3.0)), (138, (1.8, 2.6)), (150, (4.0, 0.2))])
    pose(A, 86, 'guard'); run(A, 90, 150, period=9, lean=32)
    pose(A, 154, 'guard'); pose(A, 158, 'hit'); pose(A, 162, 'fly'); pose(A, 168, 'kneel', root=(0, 0, -0.2)); pose(A, 172, 'kneel', root=(0, 0, -0.95)); pose(A, 182, 'kneel')
    toss(A, 158, 172, (4.0, 0.2, 0), (-3.0, -2.0, 0), height=3.0, flips=1.0, yaw=90, bounce=0.2, skid=2.5, skid_frames=9)       # the last one catches him
    cam(76, (18.6, -3.0, 4.8), (4, 0, 3.0), 28, cut=True); cam(95, (18.0, -2.6, 4.7), (4, 0, 3.4), 30, 'CONSTANT')
    cam(96, (-8.5, -15.0, 2.2), (-8, 0, 3.0), 28, cut=True); cam(124, (-1.5, -14.0, 2.0), (-1.5, 0, 3.0), 28); cam(157, (5.5, -13.0, 1.8), (4.0, 0, 3.0), 30, 'CONSTANT')
    cam(158, (-1.0, -12.5, 1.2), (0.5, -1.0, 3.2), 26, cut=True); cam(182, (-2.2, -11.0, 1.3), (-3.6, -2.2, 2.6), 30, 'CONSTANT')

    # ---------------------------------------------------------- 3. thunder step (183-262)
    A0 = (-5.4, -2.7)
    pose(A, 190, 'charge', root=(0, 0, -0.5)); pose(A, 202, 'charge', root=(0, 0, -0.6), torso=(-8, 0, -40)); jitter(A, 186, 203, 0.02, 0.05, 2)
    fx3.crackle('Acharge', (A0[0], A0[1], 2.6), 2.0, 184, 204, BOLT, 1.5, every=2, variants=6, arcs=3, facing=(0, -1, 0.1), seed=5)
    light('Acharge', pos=(A0[0], A0[1] - 2, 3), color=BOLT, seq=[(183, 0.0), (200, 4000.0), (204, 0.0)])
    fx3.shock('Acharge_g', (A0[0], A0[1], 0.15), 186, 6, 1.2, 16, BOLT, 1.2, tube=0.02, flat_on_ground=True)
    steps = [(203, A0), (205, (6.0, 4.0)), (209, (6.0, 4.0)), (211, (11.0, -4.0)), (215, (11.0, -4.0)), (217, (13.4, 0.4)), (221, (13.4, 0.4)),
             (223, (16.6, -0.4)), (228, (16.6, -0.4)), (230, (14.2, 2.0)), (262, (14.2, 2.0))]
    for f, p in steps:
        move(A, f, (p[0], p[1], 0), yaw_to(15 - p[0], 0 - p[1]) if f >= 217 else 90)
    pose(A, 204, 'dash'); pose(A, 216, 'dash'); pose(A, 217, 'windR'); pose(A, 219, 'punchR'); pose(A, 223, 'windR'); pose(A, 225, 'kickR'); pose(A, 230, 'windL'); pose(A, 232, 'launch', ra=(0.1, -0.5, 0.85), torso=(-14, 0, 20)); pose(A, 262, 'launch', ra=(0.1, -0.4, 0.9), torso=(-18, 0, 22))
    path = [A0, (6.0, 4.0), (11.0, -4.0), (13.4, 0.4), (16.6, -0.4), (14.2, 2.0)]
    for i, (f, (p, q)) in enumerate(zip((204, 210, 216, 222, 229), zip(path, path[1:]))):
        fx3.zap(uid('step'), (p[0], p[1], 2.8), (q[0], q[1], 2.8), f, 7, BOLT, 1.6, 0.3, 9, seed=i)
        fx3.zap(uid('step'), (p[0], p[1], 1.4), (q[0], q[1], 3.6), f, 5, WHITE, 1.5, 0.12, 11, seed=i + 9)
        fx3.shock(uid('stepg'), (q[0], q[1], 0.15), f + 1, 0.6, 5, 10, BOLT, 1.2, tube=0.02, flat_on_ground=True)
        flashlight(f, (q[0], q[1], 3), BOLT, 5000, 6)
    pose(B, 196, 'guard'); pose(B, 219, 'hit'); pose(B, 223, 'guard', torso=(10, 0, 20)); pose(B, 225, 'hit', torso=(-20, 0, -30)); pose(B, 230, 'guard'); pose(B, 232, 'hit'); pose(B, 238, 'fly')
    hit(219, (14.4, 0.1, 3.6), BOLT, 1.1); fx3.slash(uid('sl'), (14.2, -0.3, 3.4), 218, 2.4, BOLT, 1.5, 7, roll=20)
    hit(225, (15.6, -0.2, 3.0), BOLT, 1.1); fx3.slash(uid('sl'), (15.8, -0.4, 2.8), 224, 2.6, BOLT, 1.5, 7, roll=200)
    hit(232, (14.8, 0.6, 4.2), BOLT, 1.5, 60, quake=0.3); fx3.slash(uid('sl'), (14.8, 0.3, 3.6), 231, 3.2, WHITE, 1.5, 8, roll=90, sweep=170)
    fx3.pillar('uppercut', (15, 0, 0), 232, 0.9, 26, 14, BOLT, 1.3)
    move(B, 196, (15, 0, 0), -90); move(B, 231, (15, 0, 0), -90, 'CUBIC_OUT'); move(B, 250, (17, 1, 11), -90); move(B, 262, (17, 1, 10), -90)
    pose(B, 256, 'hover')
    cam(183, (-10.8, -9.8, 1.8), (-5.2, -2.6, 2.8), 30, cut=True); cam(202, (-10.0, -9.0, 1.9), (-5.2, -2.6, 2.8), 34, 'CONSTANT')
    cam(203, (4.0, -24.0, 8.0), (6.0, 0, 2.0), 24, cut=True); cam(216, (6.0, -22.0, 7.0), (9.0, 0, 2.2), 25, 'CONSTANT')
    cam(217, (14.6, -9.0, 2.6), (14.9, 0, 3.4), 32, cut=True); cam(231, (14.8, -8.4, 2.5), (14.9, 0, 3.5), 35, 'CONSTANT')
    cam(232, (11.5, -7.5, 1.2), (15.5, 0, 5.0), 26, cut=True); cam(262, (11.0, -8.5, 1.4), (16.8, 0.8, 9.6), 28, 'CONSTANT')

    # ---------------------------------------------------------- 4. blade storm (263-365)
    HV = Vector((17, 1, 12.6))      # B's chest while he hangs in the air
    def a_pos(f):      # where A is while the blades fall
        ks = [(300, (14.2, 2.0)), (318, (8.0, -3.0)), (336, (2.0, 3.0)), (352, (-4.0, -2.0)), (362, (-7.0, 0.0))]
        for (f0, p0), (f1, p1) in zip(ks, ks[1:]):
            if f <= f1: t = max(f - f0, 0) / (f1 - f0); return (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t)
        return ks[-1][1]
    pose(B, 266, 'hover', ra=(-0.9, 0, 0.35), la=(0.9, 0, 0.35)); pose(B, 296, 'hover', ra=(-0.8, -0.1, 0.55), la=(0.8, -0.1, 0.55)); pose(B, 302, 'throw'); pose(B, 356, 'throw', torso=(40, 0, 0))
    light('blades', pos=(15, -3, 11), color=BLADE, seq=[(264, 0.0), (292, 3500.0), (360, 2500.0), (372, 0.0)])
    for i in range(12):
        ang = i / 12 * math.tau; off = Vector((math.cos(ang) * 4.2, -0.6, math.sin(ang) * 4.2)); p0 = HV + off
        bl = fx3.blade('blade%d' % i, tuple(p0), tuple(off), 3.0, BLADE, 1.4)
        fa = 266 + i * 2; ff = 304 + i * 5; tg = a_pos(ff + 5); land = Vector((tg[0] + 1.6 + R.uniform(-0.8, 0.8), tg[1] + R.uniform(-1.2, 1.2), 0.9))
        fx3.life(bl, fa, 430); fx3.alpha(bl, [(fa, 0.0), (fa + 3, 1.0), (400, 1.0), (430, 0.0)])
        aim = (land - p0).normalized().to_track_quat('Z', 'Y').to_euler(); out = Vector(off).normalized().to_track_quat('Z', 'Y').to_euler()
        m.keys(bl, 'scale', [(fa, (0.2,) * 3, 'CUBIC_OUT'), (fa + 5, (3.0,) * 3)])
        m.keys(bl, 'rotation_euler', [(fa, tuple(out)), (292 + i, tuple(out)), (300 + i, tuple(aim))])
        m.keys(bl, 'location', [(fa, tuple(p0)), (ff - 3, tuple(p0), 'QUAD_IN'), (ff - 1, tuple(p0 - (land - p0).normalized() * 0.8), 'LINEAR'), (ff + 5, tuple(land - (land - p0).normalized() * 1.9))])
        fx3.shock(uid('bt'), tuple(p0), fa, 0.3, 1.6, 8, BLADE, 1.3, tube=0.03)
        fx3.shock(uid('bl'), (land.x, land.y, 0.15), ff + 5, 0.5, 4.5, 14, BLADE, 1.2, tube=0.02, flat_on_ground=True)
        fx3.burst(uid('bb'), ff + 5, (land.x, land.y, 0.5), 26, 0.7, 0.03, 16, 0.26, BLADE, 1.4, up=1.0, kind='shard', seed=i)
        flashlight(ff + 5, (land.x, land.y, 1.5), BLADE, 2500, 6)
    travel(A, [(296, (14.2, 2.0)), (300, (14.2, 2.0)), (318, (8.0, -3.0)), (336, (2.0, 3.0)), (352, (-4.0, -2.0)), (362, (-7.0, 0.0))])
    pose(A, 290, 'guard'); run(A, 300, 362, period=9, lean=34); move(A, 368, (-7, 0, 0), 90)
    shake(304, 366, 0.06, 31, 0.01)
    cam(263, (10.5, -9.5, 3.0), (17, 1, 11.5), 30, cut=True); cam(300, (12.5, -10.5, 3.4), (17, 1, 12.0), 33, 'CONSTANT')
    cam(301, (16.0, -18.0, 3.0), (12.0, 0, 3.4), 26, cut=True); cam(330, (6.0, -17.0, 2.6), (3.5, 0, 2.8), 26); cam(362, (-5.0, -15.0, 2.2), (-6.5, 0, 2.6), 28, 'CONSTANT')

    # ---------------------------------------------------------- 5. glacier (363-480)
    pose(A, 366, 'guard'); pose(A, 372, 'windR', ra=(-0.2, 0.3, 0.9), torso=(-14, 0, -24)); pose(A, 376, 'kneel', ra=(0.05, -0.6, -0.8), torso=(34, 0, 18), root=(0, 0, -0.8)); pose(A, 400, 'kneel', ra=(0.05, -0.6, -0.8), root=(0, 0, -0.8)); pose(A, 420, 'guard')
    move(B, 356, (17, 1, 10), -90, 'QUAD_IN'); move(B, 372, (13, 0, 0), -90); pose(B, 368, 'kneel', root=(0, 0, -0.3)); pose(B, 374, 'kneel'); pose(B, 386, 'guard')
    fx3.shock('icestomp', (-6, 0, 0.15), 376, 1, 14, 20, ICE, 1.3, tube=0.02, flat_on_ground=True); hit(376, (-5.6, 0, 0.4), ICE, 1.0, 40, 'shard')
    for i in range(9):
        x = -4.6 + i * 2.05; f = 377 + i * 2
        fx3.spikes('ice%d' % i, (x, R.uniform(-0.5, 0.5), 0), f, n=6, spread=1.2, height=(1.6 + i * 0.25, 3.4 + i * 0.3), radius=(0.3, 0.6), color=ICE, hold=66 + i * 3, towards=(1, 0, 0), seed=i)
        fx3.burst(uid('ic'), f, (x, 0, 0.4), 14, 0.5, 0.03, 14, 0.2, ICE, 1.3, up=1.2, kind='shard', seed=i)
    fx3.spikes('cage', (13, 0, 0), 394, n=11, spread=2.0, height=(3.0, 6.0), radius=(0.45, 0.85), color=ICE, lean=0.25, hold=47, shatter=3, seed=40)
    light('ice', pos=(4, -3, 3), color=ICE, seq=[(376, 0.0), (394, 6000.0), (440, 5000.0), (452, 0.0)], radius=2)
    pose(B, 394, 'hit', torso=(-6, 0, 0)); pose(B, 430, 'charge', root=(0, 0, -0.2)); jitter(B, 396, 440, 0.01, 0.04, 8)
    fx3.held('Bburn', b['chest'], 404, 442, 0.4, 1.6, FIRE, 1.4); light('Bburn', follow=b['chest'], color=FIRE, seq=[(403, 0.0), (438, 5000.0), (441, 0.0)])
    pose(B, 441, 'brace', ra=(-0.9, 0, 0.3), la=(0.9, 0, 0.3), torso=(-16, 0, 0)); pose(B, 456, 'guard')
    blast(441, (13, 0, 2.6), FIRE, 2.0, 110, 0, 0.5, EMBER); fx3.burst('cagebreak', 441, (13, 0, 2.5), 140, 1.3, 0.03, 28, 0.42, ICE, 1.3, up=0.5, kind='shard', seed=77)
    cam(363, (-13.5, -5.2, 2.0), (0, 0, 2.0), 24, cut=True); cam(393, (-12.8, -4.8, 2.1), (4, 0, 2.4), 26, 'CONSTANT')
    cam(394, (19.8, -8.8, 3.2), (13, 0, 3.2), 32, cut=True); cam(440, (19.0, -7.8, 3.2), (13, 0, 3.4), 36, 'CONSTANT')
    cam(441, (3.0, -21.0, 3.0), (5.0, 0, 3.0), 28, cut=True); cam(480, (3.0, -19.0, 2.8), (3.5, 0, 3.0), 29, 'CONSTANT')

    # ---------------------------------------------------------- 6. hand to hand (481-640)
    pose(A, 480, 'guard'); pose(B, 480, 'guard')
    travel(A, [(484, (-7, 0)), (500, (1.6, 0))], face=(20, 0)); travel(B, [(484, (13, 0)), (500, (4.4, 0))], face=(-20, 0))
    run(A, 484, 498, period=9); run(B, 484, 498, period=9)
    pose(A, 500, 'windR', 'QUAD_IN'); pose(B, 500, 'windR', 'QUAD_IN'); pose(A, 502, 'punchR'); pose(B, 502, 'punchR'); pose(A, 508, 'punchR'); pose(B, 508, 'punchR')
    hit(502, (3.0, -0.3, 3.5), (1.0, 0.82, 0.55), 1.4, 80, quake=0.35); fx3.shock('clash_g', (3, 0, 0.15), 502, 1.5, 22, 22, WHITE, 1.2, tube=0.012, flat_on_ground=True)
    pose(A, 510, 'windL', 'QUAD_IN'); pose(A, 512, 'punchL'); pose(B, 512, 'hit'); pose(B, 517, 'guard'); hit(512, (3.9, -0.3, 3.7), ICE, 1.0); fx3.slash(uid('sl'), (3.4, -0.4, 3.5), 511, 2.2, ICE, 1.4, 7, roll=30)
    pose(A, 517, 'guard'); pose(B, 518, 'windR', 'QUAD_IN'); pose(B, 520, 'kickR'); pose(A, 520, 'hit'); hit(520, (2.3, -0.3, 2.8), FIRE, 1.1); fx3.slash(uid('sl'), (2.8, -0.4, 2.6), 519, 2.4, FIRE, 1.4, 7, roll=160)
    toss(A, 520, 527, (1.6, 0, 0), (-0.6, 0, 0), height=0.7, yaw=90, bounce=0, skid=0); pose(A, 527, 'guard', root=(0, 0, -0.4)); pose(B, 526, 'guard')
    move(A, 529, (-0.6, 0, 0), 90, 'QUAD_IN'); move(A, 533, (2.0, 0, 0), 90); pose(A, 531, 'windR', 'QUAD_IN'); pose(A, 533, 'punchR'); pose(B, 533, 'guard', torso=(-8, 0, -10)); hit(533, (3.4, -0.3, 3.6), BOLT, 0.7, 24, quake=0.08)
    pose(B, 538, 'windL', 'QUAD_IN'); pose(B, 542, 'punchL'); pose(A, 541, 'kneel', root=(0, 0, -0.9), torso=(30, 0, 0)); fx3.slash(uid('sl'), (2.6, -0.4, 4.2), 541, 2.4, FIRE, 1.3, 7, roll=180)      # ducks under it
    pose(A, 547, 'windL', root=(0, 0, -0.6)); pose(A, 550, 'launch', ra=(0.1, -0.5, 0.85)); pose(B, 550, 'hit'); pose(B, 554, 'fly'); pose(B, 562, 'kneel', root=(0, 0, -0.2)); pose(B, 566, 'kneel', root=(0, 0, -0.95)); pose(B, 572, 'kneel')
    hit(550, (4.0, -0.3, 4.2), BOLT, 1.5, 60, quake=0.3); fx3.slash(uid('sl'), (3.6, -0.4, 3.4), 549, 3.0, BOLT, 1.5, 8, roll=95, sweep=170)
    toss(B, 550, 566, (4.4, 0, 0), (9.0, 0, 0), height=2.8, flips=1.0, yaw=-90, bounce=0.2, skid=2.0, skid_frames=8)
    travel(A, [(556, (2.0, 0)), (572, (8.6, 0))], face=(20, 0)); pose(A, 554, 'guard'); run(A, 556, 572, period=9)
    pose(B, 576, 'windR', 'QUAD_IN', root=(0, 0, -0.5)); pose(B, 578, 'kickR'); pose(A, 576, 'windR'); pose(A, 578, 'hit'); pose(A, 582, 'fly'); pose(A, 590, 'kneel', root=(0, 0, -0.2)); pose(A, 594, 'kneel', root=(0, 0, -0.95)); pose(A, 612, 'kneel'); pose(A, 628, 'guard')
    hit(578, (9.4, -0.3, 3.0), FIRE, 1.5, 60, quake=0.3); fx3.slash(uid('sl'), (9.8, -0.4, 2.8), 577, 3.0, FIRE, 1.5, 8, roll=170, sweep=170)
    toss(A, 578, 594, (8.6, 0, 0), (0.0, 0, 0), height=2.4, flips=1.0, yaw=90, bounce=0.2, skid=2.0, skid_frames=8)
    pose(B, 586, 'guard'); pose(B, 640, 'guard')
    cam(481, (0, -25, 2.4), (3, 0, 3.2), 28, cut=True); cam(501, (3, -13, 2.6), (3, 0, 3.3), 30)
    cam(502, (3.0, -10.5, 3.0), (3.0, 0, 3.4), 30, 'CUBIC_OUT'); cam(511, (3.0, -10.8, 3.0), (3.0, 0, 3.4), 30); cam(512, (3.4, -9.8, 3.0), (3.4, 0, 3.5), 34, 'CUBIC_OUT'); cam(519, (2.8, -10.4, 3.0), (2.8, 0, 3.3), 31)
    cam(520, (2.2, -9.8, 2.9), (2.2, 0, 3.2), 34, 'CUBIC_OUT'); cam(549, (2.6, -10.6, 2.8), (2.8, 0, 3.3), 31, 'CONSTANT')
    cam(550, (5.0, -11.0, 1.2), (5.5, 0, 3.4), 26, cut=True); cam(576, (7.0, -11.5, 1.4), (9.5, 0, 3.0), 28, 'CONSTANT')
    cam(577, (7.0, -12.5, 1.6), (8.0, 0, 3.0), 28, cut=True); cam(600, (2.0, -12.0, 1.6), (0, 0, 2.6), 30, 'CONSTANT')
    cam(601, (-9.5, -6.0, 3.4), (4.0, 0, 3.0), 30, cut=True); cam(640, (-8.8, -5.4, 3.4), (5.0, 0, 3.2), 33, 'CONSTANT')

    # ---------------------------------------------------------- 7. whirlwind (641-780)
    AW = (-2.0, 0.0); BW = (11.0, 0.0)
    pose(A, 641, 'windR', ra=(-0.5, 0.2, 0.8)); pose(A, 652, 'point', ra=(0.2, -0.5, 0.85), torso=(-10, 0, 14)); pose(A, 700, 'point', ra=(-0.2, -0.4, 0.9), torso=(-12, 0, -10)); pose(A, 738, 'point', ra=(0.15, -0.3, 0.95), torso=(-16, 0, 12))
    pose(A, 742, 'point', ra=(0.05, -0.9, -0.4), torso=(24, 0, 22)); pose(A, 770, 'guard'); jitter(A, 654, 740, 0.01, 0.03, 12)
    fx3.helix('twister', (BW[0], BW[1], 0), 3.4, 17, 652, 744, WIND, 1.0, ribbons=3, spin=16)
    fx3.helix('twister2', (BW[0], BW[1], 0), 5.2, 12, 662, 744, (0.5, 0.8, 1.0), 0.9, ribbons=2, spin=-9)
    gust = fx3.streak_field('gust', centre=(BW[0], BW[1], -1), size=(10, 10), n=110, height=20, speed=1.7, width=0.9, length=3.0, color=WIND, strength=1.1, seed=8, f0=650, f1=750)
    fx3.alpha(gust, [(650, 0.0), (664, 1.0), (740, 1.0), (750, 0.0)])
    fx3.crackle('storm', (BW[0], BW[1], 8.5), 2.6, 690, 744, BOLT, 1.4, every=3, variants=6, arcs=3, facing=(0, -1, 0.2), seed=9)
    light('twister', pos=(BW[0], -4, 7), color=WIND, seq=[(650, 0.0), (670, 5000.0), (740, 7000.0), (748, 0.0)], radius=2)
    fx3.rocks('lift', 654, (BW[0], BW[1], 0.3), 10, (0.1, 0.3), (0.3, 0.8), 60, up=3.2, gravity=0.008, seed=4)
    pose(B, 650, 'guard'); pose(B, 660, 'hit'); pose(B, 672, 'fly', ra=(-0.8, -0.2, 0.5), la=(0.7, -0.4, 0.4)); pose(B, 710, 'fly', torso=(-40, 0, 12), ra=(-0.6, 0.3, 0.7), la=(0.9, 0, 0.2)); pose(B, 740, 'fly')
    move(B, 652, (BW[0], BW[1], 0), -90, 'QUAD_IN'); move(B, 700, (BW[0], BW[1], 8.0), -90 - 540); move(B, 741, (BW[0], BW[1], 9.5), -90 - 1080)
    toss(B, 742, 748, (BW[0], BW[1], 9.5), (12.5, 0, 0), height=0.0, flips=0.25, yaw=-90, bounce=0.3, skid=1.5, skid_frames=8)       # thrown down
    flat = dict(torso=(0, 0, 0), head=(-10, 0, 0), ra=(-0.9, 0.05, -0.4), la=(0.9, 0.05, -0.4), rl=(-0.25, 0, -1), ll=(0.25, 0, -1), root=(0, 0, 0))
    pose(B, 748, 'idle', **flat); pose(B, 774, 'idle', **flat)
    blast(748, (12.5, 0, 0.4), WIND, 1.6, 120, 12, 0.7); fx3.shock('slam2', (12.5, 0, 0.15), 750, 2, 40, 30, WHITE, 1.1, tube=0.01, flat_on_ground=True)
    cam(641, (-5.4, -4.2, 4.2), (-2, 0, 4.4), 40, cut=True); cam(651, (-5.0, -3.8, 4.2), (-2, 0, 4.5), 44, 'CONSTANT')
    cam(652, (3.0, -19.0, 1.4), (10.5, 0, 5.5), 24, cut=True); cam(700, (5.0, -16.0, 1.4), (11, 0, 7.0), 25, 'CONSTANT')
    cam(701, (6.5, -8.5, 0.9), (11, 0, 8.0), 20, cut=True); cam(741, (15.0, -8.0, 0.9), (11, 0, 9.0), 20, 'CONSTANT')
    cam(742, (11.0, -17.0, 2.0), (11.6, 0, 4.0), 27, cut=True); cam(752, (11.4, -16.0, 1.9), (12.2, 0, 2.6), 28, 'CUBIC_OUT'); cam(780, (11.8, -14.5, 1.8), (12.5, 0, 2.4), 30, 'CONSTANT')

    # ---------------------------------------------------------- 8. magma (781-900)
    getup(B, 776, 790); pose(B, 782, 'kneel'); pose(B, 792, 'rise', root=(0, 0, 0)); pose(B, 800, 'brace', ra=(-0.5, -0.2, 0.85), la=(0.5, -0.2, 0.85), torso=(-14, 0, 0)); pose(B, 808, 'brace', ra=(-0.5, -0.2, 0.9), la=(0.5, -0.2, 0.9), torso=(-18, 0, 0))
    pose(B, 811, 'kneel', ra=(-0.25, -0.5, -0.85), la=(0.25, -0.5, -0.85), torso=(36, 0, 0), root=(0, 0, -0.85)); pose(B, 860, 'kneel', ra=(-0.25, -0.5, -0.85), la=(0.25, -0.5, -0.85), root=(0, 0, -0.85)); pose(B, 880, 'guard')
    fx3.held('Bmag_r', b['handR'], 794, 812, 0.3, 0.9, MAGMA); fx3.held('Bmag_l', b['handL'], 794, 812, 0.3, 0.9, MAGMA); jitter(B, 794, 810, 0.02, 0.05, 14)
    blast(811, (12.5, 0, 0.3), MAGMA, 1.6, 80, 8, 0.5, EMBER)
    fx3.crackle('lava', (12.5, 0, 0.14), 7.5, 811, 905, MAGMA, 1.3, every=6, variants=4, arcs=6, facing=(0, 0, 1), seed=12)
    light('lava', pos=(12.5, -2, 2), color=MAGMA, seq=[(810, 0.0), (812, 7000.0), (900, 4000.0), (912, 0.0)], radius=2)
    vents = [(822, (6.0, 1.0)), (832, (1.0, -1.5)), (842, (-3.5, 1.6)), (852, (-8.0, -1.0)), (862, (-12.0, 0.5))]
    for i, (f, p) in enumerate(vents):
        fx3.shock(uid('vw'), (p[0], p[1], 0.15), f - 7, 3.2, 0.6, 7, MAGMA, 1.2, tube=0.03, flat_on_ground=True)      # the ground glows first
        fx3.pillar('vent%d' % i, (p[0], p[1], 0), f, 1.5, 24, 20, MAGMA, 1.4)
        fx3.shock(uid('vg'), (p[0], p[1], 0.15), f, 1.0, 9, 18, MAGMA, 1.2, tube=0.02, flat_on_ground=True)
        fx3.burst(uid('ve'), f, (p[0], p[1], 0.6), 60, 1.2, 0.035, 30, 0.34, FIRE, 1.4, up=2.4, seed=i)
        fx3.rocks(uid('vr'), f, (p[0], p[1], 0.3), 6, (0.2, 0.45), (0.25, 0.6), 36, up=2.0, glow=MAGMA, seed=i)
        flashlight(f, (p[0], p[1], 3), MAGMA, 9000, 14); shake(f, f + 10, 0.25, 40 + i)
    travel(A, [(812, AW), (816, AW), (830, (-5.0, 2.5)), (842, (-8.0, -2.0)), (854, (-11.0, 1.5)), (861, (-12.0, 0.5))])
    pose(A, 812, 'guard'); run(A, 816, 860, period=9, lean=34)
    pose(A, 862, 'hit'); pose(A, 868, 'fly'); pose(A, 892, 'hover', torso=(-4, 0, 0))
    move(A, 862, (-12, 0.5, 0), -90, 'CUBIC_OUT'); move(A, 882, (-10, 0, 13.5), 0); move(A, 900, (-9, 0, 12.5), 90)
    cam(781, (18.2, -7.2, 2.2), (12.5, 0, 2.4), 30, cut=True); cam(810, (17.4, -6.4, 2.3), (12.5, 0, 3.0), 34, 'CONSTANT')
    cam(811, (11.0, -11.0, 12.0), (9.0, 0, 0.5), 24, cut=True); cam(821, (10.0, -11.5, 11.0), (7.0, 0, 0.5), 25, 'CONSTANT')
    cam(822, (4.0, -17.0, 2.4), (0.0, 0, 3.6), 26, cut=True); cam(842, (-4.0, -16.5, 2.4), (-6.0, 0, 3.6), 26); cam(861, (-9.0, -16.0, 2.2), (-11.0, 0, 3.4), 27, 'CONSTANT')
    cam(862, (-16.0, -10.5, 1.4), (-11.8, 0.4, 4.0), 24, cut=True); cam(868, (-16.0, -10.5, 1.4), (-10.8, 0.2, 10.0), 24, 'LINEAR'); cam(876, (-15.8, -10.6, 1.5), (-10.2, 0.1, 15.0), 24, 'LINEAR'); cam(900, (-15.2, -11.0, 1.8), (-9.2, 0, 15.2), 26, 'CONSTANT')

    # ---------------------------------------------------------- 9. the sky spear (901-1200)
    AH = Vector((-9, 0, 15.2)); BT = Vector((12.5, 0, 1.0)); aimv = (BT - AH).normalized(); HIT = 986
    pose(A, 905, 'hover', ra=(-0.3, 0.2, 0.95), torso=(-10, 0, -16)); pose(A, 960, 'hover', ra=(-0.35, 0.3, 0.9), torso=(-14, 0, -24)); jitter(A, 910, 978, 0.01, 0.04, 18)
    pose(A, 972, 'windR', torso=(-16, 0, -40), ra=(-0.5, 0.6, 0.6)); pose(A, 980, 'launch', torso=(26, 0, 30), ra=(0.2, -0.9, -0.35)); pose(A, 1040, 'hover', torso=(6, 0, 0), head=(14, 0, 0), ra=(-0.1, 0, -1), la=(0.1, 0, -1))
    sp = fx3.blade('spear', tuple(AH + Vector((0, -0.8, 1.2))), tuple(aimv), 9.0, GOLD, 1.5); fx3.life(sp, 908, HIT)
    m.keys(sp, 'scale', [(908, (0.3, 0.3, 0.3), 'CUBIC_OUT'), (950, (9.0,) * 3), (978, (10.5,) * 3)])
    S0 = AH + Vector((0, -0.8, 1.2)) - aimv * 4.5
    m.keys(sp, 'location', [(908, tuple(S0 + aimv * 4.0)), (950, tuple(S0)), (972, tuple(S0 - aimv * 1.6), 'QUAD_IN'), (980, tuple(S0 + aimv * 1.0), 'LINEAR'), (HIT, tuple(BT - aimv * 9.0))])
    for i in range(3):
        rg = fx3.ring('spear_r%d' % i, tuple(S0 + aimv * (2.0 + i * 2.6)), 1.5 - i * 0.3, tube=0.05, color=GOLD, strength=1.3, f0=918 + i * 8, f1=979, tilt=(60, 30 + i * 20), spin=4.0)
    fx3.crackle('Aaura', (0, 0, 0), 2.8, 906, 980, BOLT, 1.4, every=3, variants=6, arcs=3, facing=(0, -1, 0.1), follow=a['centre'], seed=21)
    light('spear', pos=(-9, -3, 15), color=GOLD, seq=[(905, 0.0), (950, 9000.0), (978, 16000.0), (984, 0.0)], radius=2)
    converge = fx3.streak_field('charge', centre=(-9, 0, 2), size=(14, 8), n=70, height=14, speed=1.0, width=0.8, length=2.4, color=GOLD, strength=1.1, seed=11, f0=905, f1=985)
    fx3.alpha(converge, [(905, 0.0), (925, 1.0), (978, 1.0), (985, 0.0)])
    # B stands up to it with everything he has left: a dome of fire
    pose(B, 905, 'guard'); pose(B, 940, 'brace', ra=(-0.5, -0.3, 0.8), la=(0.5, -0.3, 0.8), torso=(-12, 0, 0)); pose(B, 984, 'brace', ra=(-0.45, -0.4, 0.85), la=(0.45, -0.4, 0.85), torso=(-16, 0, 0)); jitter(B, 940, 985, 0.02, 0.05, 19)
    dome = fx3.held('dome', b['centre'], 938, HIT, 1.0, 4.2, FIRE, 1.1, peak=0.3); fx3.ring('dome_r', (12.5, 0, 3.0), 4.6, tube=0.03, color=FIRE, strength=1.3, f0=946, f1=HIT, tilt=(70, 0), spin=3.0)
    light('dome', follow=b['centre'], color=FIRE, seq=[(937, 0.0), (960, 5000.0), (985, 7000.0), (HIT, 0.0)])
    # the strike
    kit.overlay('flash', [(HIT - 1, 0.0, 'CONSTANT'), (HIT, 0.8, 'LINEAR'), (HIT + 5, 0.0)], rgb=(1.0, 0.93, 0.8))
    fx3.pillar('heaven', (12.5, 0, 0), HIT, 4.6, 140, 40, GOLD, 1.5, rise=2, down=True)
    fx3.glow_ball('heaven_b', (12.5, 0, 2), HIT, 3, 24, 30, GOLD, 1.5)
    fx3.shock('heaven_s1', (12.5, 0, 3), HIT, 3, 70, 34, GOLD, 1.5, tube=0.012); fx3.shock('heaven_s2', (12.5, 0, 3), HIT + 4, 3, 46, 30, WHITE, 1.3, tube=0.02, tilt=(62, 14))
    fx3.shock('heaven_g1', (12.5, 0, 0.15), HIT, 3, 95, 40, GOLD, 1.3, tube=0.008, flat_on_ground=True); fx3.shock('heaven_g2', (12.5, 0, 0.15), HIT + 5, 3, 60, 36, WHITE, 1.1, tube=0.012, flat_on_ground=True)
    fx3.burst('heaven_p', HIT, (12.5, 0, 2), 220, 1.8, 0.03, 40, 0.5, GOLD, 1.5, up=1.0, seed=31); fx3.burst('dome_break', HIT, (12.5, 0, 3), 120, 1.5, 0.03, 30, 0.45, FIRE, 1.4, up=0.6, kind='shard', seed=32)
    fx3.rocks('heaven_r', HIT, (12.5, 0, 0.3), 14, (0.25, 0.7), (0.4, 1.1), 44, up=1.8, seed=33)
    fx3.crackle('heaven_c', (12.5, 0, 6), 7, HIT, HIT + 30, GOLD, 1.5, every=2, variants=6, arcs=5, facing=(0, -1, 0.1), seed=34)
    light('heaven', pos=(12.5, -8, 8), color=GOLD, seq=[(HIT - 1, 0.0), (HIT, 60000.0), (HIT + 10, 25000.0), (HIT + 44, 0.0)], radius=4)
    fx3.fog_density(fog, [(1, 0.0025), (HIT - 2, 0.0025), (HIT + 4, 0.006), (HIT + 60, 0.003), (END, 0.0025)])
    pose(B, HIT, 'hit'); pose(B, HIT + 4, 'fly'); pose(B, HIT + 22, 'idle', **flat); pose(B, END, 'idle', **flat)
    toss(B, HIT, HIT + 18, (12.5, 0, 0), (21.0, -2.0, 0), height=4.0, flips=1.25, yaw=-90, bounce=0.25, skid=4.0, skid_frames=12)
    embers = fx3.spark_field('gold_embers', centre=(12, 0, 8), size=(70, 30, 18), n=260, drift=-10, speed=0.1, scale=0.34, color=GOLD, strength=1.4, seed=37, f0=HIT, f1=END)
    fx3.alpha(embers, [(HIT, 0.0), (HIT + 8, 1.0), (END - 20, 0.8), (END, 0.0)])
    # he comes down, and walks over
    move(A, 1040, (-9, 0, 12.5), 90, 'SINE_INOUT'); move(A, 1086, (4.0, 0, 0), 90)
    pose(A, 1078, 'hover', torso=(8, 0, 0), ra=(-0.2, 0, -1), la=(0.2, 0, -1)); pose(A, 1086, 'kneel', root=(0, 0, -0.9)); pose(A, 1094, 'kneel'); pose(A, 1108, 'idle')
    fx3.shock('land', (4, 0, 0.15), 1086, 0.6, 7, 16, WIND, 1.0, tube=0.02, flat_on_ground=True); fx3.burst('land_p', 1086, (4, 0, 0.3), 30, 0.5, 0.03, 16, 0.22, (0.7, 0.8, 0.9), 1.1, up=0.8, kind='shard', seed=41)
    travel(A, [(1112, (4.0, 0)), (1162, (16.0, -1.2))], face=(40, -3)); walk(A, 1112, 1160, period=14); pose(A, 1164, 'idle'); pose(A, 1190, 'idle', head=(12, 0, 0))
    cam(901, (-13.5, -6.5, 8.0), (-9, 0, 15.0), 28, cut=True); cam(940, (-12.5, -7.5, 9.0), (-8.6, 0, 15.4), 30, 'CONSTANT')
    cam(941, (18.4, -8.4, 2.4), (12.5, 0, 3.6), 30, cut=True); cam(964, (17.6, -7.6, 2.5), (12.5, 0, 3.8), 33, 'CONSTANT')
    cam(965, (-9.0, -12.0, 14.6), (-7.5, 0, 15.4), 30, cut=True); cam(979, (-8.6, -11.4, 14.6), (-7.0, 0, 15.2), 32, 'QUAD_IN'); cam(HIT - 1, (-6.0, -13.0, 13.0), (4.0, 0, 8.0), 28, 'CONSTANT')
    cam(HIT, (-2.0, -48.0, 7.0), (10.0, 0, 14.0), 24, cut=True); cam(1040, (-1.0, -44.0, 7.5), (10.0, 0, 11.0), 25, 'CONSTANT')
    cam(1041, (0.0, -18.0, 1.6), (-7.0, 0, 12.0), 26, cut=True); cam(1086, (4.5, -14.5, 1.6), (4.0, 0, 2.8), 28); cam(1110, (5.0, -13.0, 1.8), (4.2, 0, 3.2), 30, 'CONSTANT')
    cam(1111, (30.0, -7.0, 1.1), (17.0, -1.5, 2.8), 30, cut=True); cam(1170, (29.2, -6.4, 1.2), (17.5, -1.5, 3.2), 34, 'CONSTANT')
    cam(1171, (19.2, -3.6, 4.2), (16.0, -1.2, 4.6), 44, cut=True); cam(END, (18.8, -3.2, 4.3), (16.0, -1.2, 4.6), 50)
    shake(HIT, HIT + 44, 1.1, 50, 1.6); shake(960, HIT, 0.06, 51, 0.01)
    light('last', pos=(20.0, -5.0, 6.0), color=GOLD, seq=[(1100, 0.0), (1130, 800.0), (END, 800.0)], radius=2)
    kit.overlay('tint', [(END - 16, 0.0, 'LINEAR'), (END, 1.0)], rgb=(0, 0, 0))

def finish():
    fx3.look(bloom=(0.6, 0.6, 0.55))
