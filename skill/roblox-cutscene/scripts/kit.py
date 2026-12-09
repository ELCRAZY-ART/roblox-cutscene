# kit.py - film helpers on top of the roblox-drawn-vfx skill's fxh.py:
# two R6 rigs, pose presets, a camera rig with cuts and shake, camera-facing effects that
# follow a moving camera, extra drawn sprites (bolt, beam, speed lines, swirl), overlays.
import bpy, math, random, sys
from mathutils import Vector, Matrix, Euler, Quaternion
import numpy as np
import fxh as m

ORDER = m.ORDER
rnd = random.Random(7)

# ------------------------------------------------------------------ palettes (linear RGB)
m.PAL.update({
    'blue':   {'glow': (0.05, 0.30, 1.0), 'rim': (0.01, 0.04, 0.55), 'mid': (0.04, 0.42, 1.0), 'core': (0.70, 0.95, 1.0)},
    'red':    {'glow': (1.0, 0.04, 0.02), 'rim': (0.30, 0.0, 0.01), 'mid': (1.0, 0.035, 0.02), 'core': (1.0, 0.72, 0.55)},
    'purple': {'glow': (0.45, 0.06, 1.0), 'rim': (0.10, 0.0, 0.32), 'mid': (0.50, 0.08, 1.0), 'core': (0.95, 0.80, 1.0)},
    'black':  {'glow': (1.0, 0.02, 0.02), 'rim': (0.85, 0.0, 0.0), 'mid': (0.0, 0.0, 0.0), 'core': (0.0, 0.0, 0.0)},
    'gold':   {'glow': (1.0, 0.55, 0.08), 'rim': (1.0, 0.25, 0.01), 'mid': (1.0, 0.72, 0.12), 'core': (1.0, 1.0, 0.85)},
    'dust':   {'glow': (0.2, 0.15, 0.1), 'rim': (0.10, 0.085, 0.075), 'mid': (0.23, 0.20, 0.17), 'core': (0.38, 0.34, 0.30)},
    'ink':    {'glow': (0.0, 0.0, 0.0), 'rim': (0.0, 0.0, 0.0), 'mid': (0.0, 0.0, 0.0), 'core': (0.0, 0.0, 0.0)},
})

# ------------------------------------------------------------------ extra sprites
def shape_bolt(seed=31):
    rng = random.Random(seed); P = [m.D_(0, 0, 0.07)]
    for i in range(6):
        a = (i + rng.uniform(-0.3, 0.3)) / 6 * math.tau
        p = np.array([0.0, 0.0]); n = rng.randint(4, 5); ln = rng.uniform(0.6, 0.85); W = rng.uniform(0.045, 0.065)
        for j in range(n):
            ang = a + rng.uniform(-0.75, 0.75) * (0.5 if j == 0 else 1.0)
            q = p + np.array([math.cos(ang), math.sin(ang)]) * ln / n
            last = j == n - 1
            P.append(m.S_(p, q, W * (1 - 0.6 * j / n), 0.0, 'spike' if last else 'const'))
            if j == 1 and rng.random() < 0.7:
                b = ang + rng.choice((-1, 1)) * rng.uniform(0.6, 1.0)
                P.append(m.S_(q, q + np.array([math.cos(b), math.sin(b)]) * ln * 0.28, W * 0.6, 0.0, 'spike'))
            p = q
    return P

def shape_beam(seed=33):
    rng = random.Random(seed); P = []
    x = -0.92
    while x <= 0.92:
        P.append(m.D_(x, rng.uniform(-0.015, 0.015), rng.uniform(0.17, 0.215)))
        x += 0.07
    return P

def shape_speed(seed=35):
    rng = random.Random(seed); P = []
    for i in range(46):
        a = (i + rng.uniform(-0.4, 0.4)) / 46 * math.tau; d = np.array([math.cos(a), math.sin(a)])
        r0 = rng.uniform(0.42, 0.7)
        P.append(m.S_(d * 0.99, d * r0, rng.uniform(0.012, 0.03), 0.0, 'spike'))
    return P

def shape_swirl(seed=37):
    rng = random.Random(seed); P = [m.D_(0, 0, 0.12)]
    for i in range(6):
        a0 = i / 6 * math.tau + rng.uniform(-0.2, 0.2)
        for k in range(3):
            a1 = a0 + 0.55; r0 = 0.16 + k * 0.2; r1 = r0 + 0.24
            p0 = (r0 * math.cos(a0), r0 * math.sin(a0)); p1 = (r1 * math.cos(a1), r1 * math.sin(a1))
            P.append(m.S_(p0, p1, 0.05 - k * 0.008, 0.22, 'both'))
            a0 = a1 - 0.08
    return P

def shape_arc(seed=41):
    """Crescents sweeping round a centre: a vortex when it spins."""
    rng = random.Random(seed); P = []
    for ring, (r, n, W) in enumerate(((0.70, 3, 0.055), (0.46, 3, 0.045), (0.26, 2, 0.035))):
        for i in range(n):
            a0 = i / n * math.tau + ring * 0.9 + rng.uniform(-0.2, 0.2); a1 = a0 + rng.uniform(1.0, 1.5)
            p0 = (r * math.cos(a0), r * math.sin(a0)); r1 = r * 0.82; p1 = (r1 * math.cos(a1), r1 * math.sin(a1))
            P.append(m.S_(p0, p1, W, -0.24, 'both'))
    return P

def shape_wave(seed=43):
    """A thin, clean shock ring."""
    P = []; n = 30
    for i in range(n):
        a0 = i / n * math.tau; a1 = (i + 1.25) / n * math.tau
        P.append(m.S_((0.82 * math.cos(a0), 0.82 * math.sin(a0)), (0.82 * math.cos(a1), 0.82 * math.sin(a1)), 0.022, -0.02, 'const'))
    return P

def shape_loop(seed=44):
    """A clean ring with some weight (no ticks)."""
    P = []; n = 26
    for i in range(n):
        a0 = i / n * math.tau; a1 = (i + 1.3) / n * math.tau
        P.append(m.S_((0.74 * math.cos(a0), 0.74 * math.sin(a0)), (0.74 * math.cos(a1), 0.74 * math.sin(a1)), 0.05, -0.02, 'const'))
    return P

def shape_halo(seed=45):
    """A broken rune ring: dashes, an inner ring and ticks."""
    rng = random.Random(seed); P = []
    for i in range(9):
        a0 = i / 9 * math.tau + 0.08; a1 = a0 + 0.5
        P.append(m.S_((0.8 * math.cos(a0), 0.8 * math.sin(a0)), (0.8 * math.cos(a1), 0.8 * math.sin(a1)), 0.035, -0.07, 'const'))
    for i in range(24):
        a0 = i / 24 * math.tau; a1 = (i + 1.2) / 24 * math.tau
        P.append(m.S_((0.6 * math.cos(a0), 0.6 * math.sin(a0)), (0.6 * math.cos(a1), 0.6 * math.sin(a1)), 0.014, -0.02, 'const'))
    for i in range(6):
        a = i / 6 * math.tau + 0.3; d = np.array([math.cos(a), math.sin(a)])
        P.append(m.S_(d * 0.62, d * 0.76, 0.03, 0.0, 'spike'))
        P.append(m.D_(d[0] * 0.92, d[1] * 0.92, 0.03))
    return P

def shape_flare(seed=47):
    """Lens streak: a long horizontal line, a short vertical one, a hot centre."""
    return [m.S_((-0.98, 0), (0.98, 0), 0.05, 0.0, 'both'), m.S_((0, -0.42), (0, 0.42), 0.04, 0.0, 'both'),
            m.S_((-0.3, -0.3), (0.3, 0.3), 0.018, 0.0, 'both'), m.S_((-0.3, 0.3), (0.3, -0.3), 0.018, 0.0, 'both'), m.D_(0, 0, 0.1)]

def shape_cone(seed=49):
    """A fan of spikes thrown one way (+X): a directed blast."""
    rng = random.Random(seed); P = [m.D_(0.02, 0, 0.1)]
    for i in range(11):
        a = math.radians(-42 + i * 8.4 + rng.uniform(-3, 3)); d = np.array([math.cos(a), math.sin(a)])
        P.append(m.S_(d * 0.06, d * rng.uniform(0.55, 0.96), rng.uniform(0.03, 0.06), rng.uniform(-0.05, 0.05), 'spike'))
    return P

def shape_shard(seed=51):
    return [m.S_((-0.85, 0.0), (0.85, 0.05), 0.2, 0.0, 'both')]

def shape_crack(seed=53):
    """Branching cracks for the ground."""
    rng = random.Random(seed); P = []
    for i in range(7):
        a = (i + rng.uniform(-0.3, 0.3)) / 7 * math.tau; p = np.array([0.0, 0.0]); n = 5; ln = rng.uniform(0.6, 0.92); W = 0.035
        for j in range(n):
            ang = a + rng.uniform(-0.6, 0.6)
            q = p + np.array([math.cos(ang), math.sin(ang)]) * ln / n
            P.append(m.S_(p, q, W * (1 - 0.7 * j / n), 0.0, 'spike' if j == n - 1 else 'const'))
            if j in (1, 3) and rng.random() < 0.6:
                b = ang + rng.choice((-1, 1)) * rng.uniform(0.5, 1.0)
                P.append(m.S_(q, q + np.array([math.cos(b), math.sin(b)]) * ln * 0.22, W * 0.5, 0.0, 'spike'))
            p = q
    return P

m.SPRITES.update({
    'bolt':  (lambda: shape_bolt(), 'thin', (0, 0)),
    'bolt2': (lambda: shape_bolt(57), 'thin', (0, 0)),
    'bolt3': (lambda: shape_bolt(83), 'thin', (0, 0)),
    'bolt4': (lambda: shape_bolt(109), 'thin', (0, 0)),
    'beam':  (lambda: shape_beam(), 'thin', (0, 0)),
    'speed': (lambda: shape_speed(), 'thin', (0, 0)),
    'swirl': (lambda: shape_swirl(), 'thin', (0, 0)),
    'arc':   (lambda: shape_arc(), 'thin', (0, 0)),
    'wave':  (lambda: shape_wave(), 'thin', (0, 0)),
    'loop':  (lambda: shape_loop(), 'thin', (0, 0)),
    'halo':  (lambda: shape_halo(), 'thin', (0, 0)),
    'flare': (lambda: shape_flare(), 'thin', (0, 0)),
    'cone':  (lambda: shape_cone(), 'thin', (0, 0)),
    'shard': (lambda: shape_shard(), 'thin', (0, 0)),
    'crack': (lambda: shape_crack(), 'thin', (0, 0)),
})
BOLTS = ('bolt', 'bolt2', 'bolt3', 'bolt4')

# ------------------------------------------------------------------ rigs
class Rig:
    pass

RIGS = {}
PARTS = {'Torso': ((0, 0, 3), (2, 1, 2)), 'Head': ((0, 0, 4.6), (1.2, 1.2, 1.2)), 'Right Arm': ((-1.5, 0, 3), (1, 1, 2)),
         'Left Arm': ((1.5, 0, 3), (1, 1, 2)), 'Right Leg': ((-0.5, 0, 1), (1, 1, 2)), 'Left Leg': ((0.5, 0, 1), (1, 1, 2))}
BONES = [('HumanoidRootPart', (0, 0, 0), None), ('Torso', (0, 0, 2), 'HumanoidRootPart'), ('Head', (0, 0, 4), 'Torso'),
         ('Right Arm', (-1.5, 0, 3.5), 'Torso'), ('Left Arm', (1.5, 0, 3.5), 'Torso'),
         ('Right Leg', (-0.5, 0, 2), 'HumanoidRootPart'), ('Left Leg', (0.5, 0, 2), 'HumanoidRootPart')]

def _mat(name, rgb, rough=0.55):
    mt = bpy.data.materials.get(name)
    if mt is None:
        mt = m._pmat(name, rgb, rough)
    return mt

def bone_parent(rig, ob, bname):
    ob.parent = rig.arm; ob.parent_type = 'BONE'; ob.parent_bone = bname
    b = rig.arm.data.bones[bname]
    ob.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()

def make_rig(tag, skin, shirt, pants, hair):
    """Blocky R6 rig. Parts are separate objects named <tag>_<Part> so real avatar meshes can replace them."""
    import bmesh
    col = m._coll('Characters')
    ad = bpy.data.armatures.new('Rig_' + tag); arm = bpy.data.objects.new('Rig_' + tag, ad); col.objects.link(arm)
    for o in bpy.context.selected_objects: o.select_set(False)
    bpy.context.view_layer.objects.active = arm; arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for name, head, parent in BONES:
        eb = ad.edit_bones.new(name); eb.head = head; eb.tail = Vector(head) + Vector((0, 0, 0.5)); eb.roll = 0
        if parent: eb.parent = ad.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    ad.display_type = 'STICK'
    for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
    r = Rig(); r.tag = tag; r.arm = arm; r.lastq = {}; r.parts = {}; r.anchors = {}
    mats = {'Torso': _mat(tag + '_shirt', shirt), 'Right Arm': _mat(tag + '_shirt', shirt), 'Left Arm': _mat(tag + '_shirt', shirt),
            'Right Leg': _mat(tag + '_pants', pants), 'Left Leg': _mat(tag + '_pants', pants), 'Head': _mat(tag + '_skin', skin)}
    for pname, (c, s) in PARTS.items():
        me = bpy.data.meshes.new(tag + '_' + pname); bm = bmesh.new()
        res = bmesh.ops.create_cube(bm, size=1.0)
        for v in res['verts']: v.co = Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2]))
        if pname in ('Right Arm', 'Left Arm'):      # bare hands
            pass
        bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(tag + '_' + pname, me); col.objects.link(ob); ob.location = c; me.materials.append(mats[pname])
        bone_parent(r, ob, pname); r.parts[pname] = ob
    # stand-in hair and face (replaced when the real avatar meshes are imported)
    def extra(name, c, s, mat, bname='Head'):
        me = bpy.data.meshes.new(tag + '_' + name); bm = bmesh.new()
        res = bmesh.ops.create_cube(bm, size=1.0)
        for v in res['verts']: v.co = Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2]))
        bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(tag + '_' + name, me); col.objects.link(ob); ob.location = c; me.materials.append(mat)
        bone_parent(r, ob, bname); r.parts[name] = ob
    hm = _mat(tag + '_hair', hair); fm = _mat('Face_Dark', (0.02, 0.02, 0.02))
    extra('Hair', (0, 0.08, 5.12), (1.36, 1.3, 0.5), hm)
    extra('HairBack', (0, 0.55, 4.7), (1.36, 0.4, 1.0), hm)
    extra('EyeR', (-0.26, -0.61, 4.72), (0.16, 0.03, 0.26), fm)
    extra('EyeL', (0.26, -0.61, 4.72), (0.16, 0.03, 0.26), fm)
    for name, pos, bname in (('chest', (0, -0.55, 3.1), 'Torso'), ('handR', (-1.5, 0, 1.95), 'Right Arm'), ('handL', (1.5, 0, 1.95), 'Left Arm'),
                             ('head', (0, 0, 4.6), 'Head'), ('feet', (0, 0, 0.05), 'HumanoidRootPart'), ('centre', (0, 0, 3.0), 'Torso')):
        e = bpy.data.objects.new('Anchor_%s_%s' % (tag, name), None); e.empty_display_size = 0.02; col.objects.link(e); e.location = pos
        bone_parent(r, e, bname); r.anchors[name] = e
    RIGS[tag] = r
    return r

POSES = {
    'idle':   dict(torso=(0, 0, 0), head=(0, 0, 0), ra=(-0.08, 0, -1), la=(0.08, 0, -1), rl=(-0.05, 0, -1), ll=(0.05, 0, -1), root=(0, 0, 0)),
    'guard':  dict(torso=(6, 0, -18), head=(4, 0, 14), ra=(0.25, -0.75, -0.3), la=(-0.15, -0.8, -0.1), rl=(-0.2, 0.25, -1), ll=(0.15, -0.3, -1), root=(0, 0, -0.08)),
    'dash':   dict(torso=(40, 0, 0), head=(-24, 0, 0), ra=(-0.2, 0.9, -0.2), la=(0.2, 0.9, -0.2), rl=(0, 0.8, -0.6), ll=(0, -0.55, -0.85), root=(0, 0, -0.15)),
    'windR':  dict(torso=(-8, 0, -30), head=(8, 0, 22), ra=(-0.55, 0.75, 0.2), la=(-0.3, -0.8, -0.4), rl=(-0.15, 0.2, -1), ll=(0.15, -0.25, -1), root=(0, 0.1, -0.05)),
    'punchR': dict(torso=(16, 0, 32), head=(6, 0, -22), ra=(0.25, -0.95, 0.12), la=(0.4, 0.6, -0.5), rl=(-0.1, 0.4, -0.9), ll=(0.1, -0.45, -0.9), root=(0, -0.25, -0.1)),
    'windL':  dict(torso=(-8, 0, 30), head=(8, 0, -22), la=(0.55, 0.75, 0.2), ra=(0.3, -0.8, -0.4), ll=(0.15, 0.2, -1), rl=(-0.15, -0.25, -1), root=(0, 0.1, -0.05)),
    'punchL': dict(torso=(16, 0, -32), head=(6, 0, 22), la=(-0.25, -0.95, 0.12), ra=(-0.4, 0.6, -0.5), ll=(0.1, 0.4, -0.9), rl=(-0.1, -0.45, -0.9), root=(0, -0.25, -0.1)),
    'kickR':  dict(torso=(-16, 0, 20), head=(10, 0, -12), ra=(-0.5, 0.3, -0.7), la=(0.6, 0.2, -0.6), rl=(0.1, -0.95, 0.2), ll=(0, 0.12, -1), root=(0, 0, 0)),
    'hit':    dict(torso=(-24, 0, 0), head=(-28, 0, 0), ra=(-0.5, -0.5, -0.5), la=(0.5, -0.5, -0.5), rl=(-0.1, -0.4, -0.9), ll=(0.1, -0.5, -0.85), root=(0, 0.3, 0)),
    'fly':    dict(torso=(-55, 0, 0), head=(-18, 0, 0), ra=(-0.4, -0.8, 0.25), la=(0.4, -0.8, 0.25), rl=(-0.1, -0.8, -0.5), ll=(0.1, -0.9, -0.4), root=(0, 0, 0)),
    'kneel':  dict(torso=(30, 0, 0), head=(-12, 0, 0), ra=(-0.1, -0.35, -0.9), la=(0.25, -0.6, -0.75), rl=(-0.05, 0.7, -0.7), ll=(0.05, -0.75, -0.6), root=(0, 0, -0.75)),
    'charge': dict(torso=(-4, 0, -36), head=(0, 0, 30), ra=(-0.25, 0.55, -0.8), la=(-0.8, -0.15, -0.6), rl=(-0.25, 0.3, -1), ll=(0.25, -0.3, -1), root=(0, 0, -0.2)),
    'fire':   dict(torso=(12, 0, 0), head=(-4, 0, 0), ra=(0.14, -1, 0.06), la=(-0.14, -1, 0.06), rl=(-0.2, 0.5, -0.9), ll=(0.2, -0.45, -0.9), root=(0, -0.1, -0.15)),
    'palm':   dict(torso=(-2, 0, 12), head=(0, 0, -8), ra=(0.08, -1, 0.18), la=(0.12, 0.15, -1), rl=(-0.18, 0.2, -1), ll=(0.15, -0.2, -1), root=(0, 0, -0.05)),
    'point':  dict(torso=(-5, 0, 16), head=(2, 0, -12), ra=(0.02, -1, 0.3), la=(0.2, 0.3, -0.95), rl=(-0.12, 0.15, -1), ll=(0.12, -0.15, -1), root=(0, 0, 0)),
    'orbs':   dict(torso=(-7, 0, 0), head=(-8, 0, 0), ra=(-0.85, -0.35, 0.08), la=(0.85, -0.35, 0.08), rl=(-0.22, 0, -1), ll=(0.22, 0, -1), root=(0, 0, 0)),
    'merge':  dict(torso=(8, 0, 0), head=(6, 0, 0), ra=(0.38, -0.9, -0.02), la=(-0.38, -0.9, -0.02), rl=(-0.22, 0.1, -1), ll=(0.22, -0.1, -1), root=(0, 0, -0.1)),
    'launch': dict(torso=(15, 0, 26), head=(4, 0, -20), ra=(0.16, -1, 0.1), la=(0.55, 0.7, -0.35), rl=(-0.1, 0.55, -0.85), ll=(0.1, -0.5, -0.9), root=(0, -0.3, -0.2)),
    'hover':  dict(torso=(-10, 0, 0), head=(-30, 0, 0), ra=(-0.35, -0.05, 1), la=(0.35, -0.05, 1), rl=(-0.12, 0.2, -1), ll=(0.12, -0.12, -1), root=(0, 0, 0)),
    'throw':  dict(torso=(32, 0, 0), head=(16, 0, 0), ra=(-0.12, -0.8, -0.6), la=(0.12, -0.8, -0.6), rl=(-0.1, 0.5, -0.85), ll=(0.1, 0.35, -0.95), root=(0, 0, 0)),
    'brace':  dict(torso=(-12, 0, 0), head=(-32, 0, 0), ra=(0.5, -0.5, 0.75), la=(-0.5, -0.5, 0.75), rl=(-0.28, 0.1, -1), ll=(0.28, -0.1, -1), root=(0, 0, -0.1)),
    'rise':   dict(torso=(-6, 0, 0), head=(-14, 0, 0), ra=(-0.5, 0.1, -0.85), la=(0.5, 0.1, -0.85), rl=(-0.1, 0.15, -1), ll=(0.1, -0.1, -1), root=(0, 0, 0)),
}
_KEYS = (('root', 'HumanoidRootPart'), ('torso', 'Torso'), ('head', 'Head'), ('ra', 'Right Arm'), ('la', 'Left Arm'), ('rl', 'Right Leg'), ('ll', 'Left Leg'))

def pose(rig, f, name, interp=None, **over):
    """Key a named pose (with optional overrides) on a rig at frame f."""
    p = dict(POSES[name]); p.update(over)
    m.ARM = rig.arm; m._lastq = rig.lastq
    for key, bname in _KEYS:
        if key not in p: continue
        v = p[key]
        if key == 'root': m.bone(bname, f, loc=v, interp=interp)
        elif key in ('torso', 'head'): m.bone(bname, f, rot=v, interp=interp)
        else: m.bone(bname, f, aim=v, interp=interp)

def move(rig, f, pos=None, yaw=None, interp=None, tilt=None):
    """Travel: the rig object's position and facing. yaw 0 faces -Y, 90 faces +X, -90 faces -X."""
    a = rig.arm
    if pos is not None:
        m.keys(a, 'location', [(f, tuple(pos), interp)] if interp else [(f, tuple(pos))])
    if yaw is not None or tilt is not None:
        e = list(a.rotation_euler)
        if yaw is not None: e[2] = math.radians(yaw)
        if tilt is not None: e[0] = math.radians(tilt[0]); e[1] = math.radians(tilt[1])
        m.keys(a, 'rotation_euler', [(f, tuple(e), interp)] if interp else [(f, tuple(e))])

def jitter(rig, f0, f1, amp0, amp1=None, seed=1):
    """A tremble (straining, charging) between f0 and f1. It is smooth noise that fades in and out,
    layered on the rig's delta location, so it never fights move() and never steps."""
    rng = random.Random(seed); a = rig.arm
    amp = (amp0 + (amp1 if amp1 is not None else amp0)) * 0.5 * 1.6
    if not getattr(rig, '_delta', False):
        m.keys(a, 'delta_location', [(1, (0.0, 0.0, 0.0))]); rig._delta = True
    for fc in m.fcurves(a):
        if fc.data_path != 'delta_location': continue
        md = fc.modifiers.new('NOISE'); md.strength = amp * (0.5 if fc.array_index == 2 else 1.0); md.scale = rng.uniform(2.2, 3.4)
        md.phase = rng.uniform(0, 500); md.blend_type = 'ADD'
        md.use_restricted_range = True; md.frame_start = f0; md.frame_end = f1
        md.blend_in = min(6, (f1 - f0) / 3); md.blend_out = min(6, (f1 - f0) / 3)

# ------------------------------------------------------------------ locomotion and bodies in the air
def run(rig, f0, f1, period=10, lean=30, amp=0.75, arms=0.7, step=2):
    """A run cycle on the spot from f0 to f1 (pair it with move() for the travel). Legs and arms swing
    in opposition, the hips bob twice per cycle, the shoulders twist against the legs.
    period = frames per full cycle. About 6 studs are covered per cycle at amp 0.75."""
    for f in list(range(f0, f1, step)) + [f1]:
        ph = (f - f0) / period * math.tau; s, c = math.sin(ph), math.cos(ph)
        pose(rig, f, 'idle', torso=(lean, 0, 9 * s), head=(-lean * 0.7, 0, -7 * s),
             rl=(-0.05, -amp * s, -1 + 0.45 * max(-c, 0)), ll=(0.05, amp * s, -1 + 0.45 * max(c, 0)),
             ra=(-0.18, arms * s, -0.7), la=(0.18, -arms * s, -0.7),
             root=(0, 0, -0.16 + 0.16 * abs(c)))

def sprint(rig, f0, f1, period=10, lean=20, stride=0.9, arms=1.0, stance=0.34, bob=0.17, step=1):
    """A real run, built on the four run poses (contact > down > push > peak):
    each foot is planted for `stance` of the cycle and sweeps back under the body; the rest of the time it
    swings forward; there is a moment with both feet off the ground (the peak, the highest point);
    the body is lowest just after each contact (the down). Shoulders twist against the hips, the body
    rolls a little over the planted foot, the head steadies itself against all of it, and the arms pump
    in opposition, reaching their furthest swing at the peak. period = frames per full cycle (two steps).
    Pair it with move() for the travel: about 2.4 * stride studs per step looks planted."""
    def leg(u):
        # angle forward (+) / back (-) of the leg, and how far it is lifted in the swing
        if u < stance:
            t = u / stance; return stride * (0.9 - 1.8 * t), 0.0
        t = (u - stance) / (1 - stance); e = t * t * (3 - 2 * t)
        return stride * (-0.9 + 1.95 * e - 0.05 * math.sin(math.pi * t)), math.sin(math.pi * t)
    for f in list(range(f0, f1, step)) + [f1]:
        ph = ((f - f0) / period) % 1.0
        aR, liftR = leg(ph); aL, liftL = leg((ph + 0.5) % 1.0)
        z = -0.1 - bob * math.cos(4 * math.pi * (ph - 0.12))      # low just after contact, high mid-flight
        tw = 11 * math.cos(math.tau * ph); roll = 3.5 * math.sin(math.tau * (ph - 0.1))      # tw: same sign as run()
        down = max(0.0, math.cos(4 * math.pi * (ph - 0.12)))
        arm = arms * math.sin(math.tau * (ph + 0.15))           # arms lag the legs a touch: furthest out at the peak
        def lv(a, lift, side):
            return (side, -math.sin(a) * (1 + 0.15 * lift), -math.cos(a) + 0.18 * lift)
        pose(rig, f, 'idle', torso=(lean + 4 * down, roll, tw), head=(-lean * 0.75 - 3 * down, -roll * 0.6, -tw * 0.7),
             rl=lv(aR, liftR, -0.05), ll=lv(aL, liftL, 0.05),
             ra=(-0.22 + 0.12 * max(arm, 0), arm * 0.95, -0.62 + 0.25 * abs(arm)), la=(0.22 - 0.12 * max(-arm, 0), -arm * 0.95, -0.62 + 0.25 * abs(arm)),
             root=(0, 0, z))

def walk(rig, f0, f1, period=16, step=2):
    """A walk cycle on the spot (about 3 studs per cycle)."""
    run(rig, f0, f1, period=period, lean=5, amp=0.4, arms=0.28, step=step)

_HALF = 2.5      # half the height of an R6 figure: the point a thrown body turns about

def _body_key(rig, f, xy, air, th, yaw, interp=None):
    """Key the rig as a rigid body: lowest point `air` studs above the ground at xy, pitched th radians
    (negative = falling backwards) about its middle. Keeps it from sinking into the floor when it lies down."""
    cw = air + _HALF * abs(math.cos(th)) + 0.6 * abs(math.sin(th))
    R = Euler((th, 0.0, yaw), 'XYZ').to_matrix()
    loc = Vector((xy[0], xy[1], cw)) - R @ Vector((0, 0, _HALF))
    m.keys(rig.arm, 'location', [(f, tuple(loc), interp)] if interp else [(f, tuple(loc))])
    m.keys(rig.arm, 'rotation_euler', [(f, (th, 0.0, yaw), interp)] if interp else [(f, (th, 0.0, yaw))])
    rig.th = th; rig.xy = (xy[0], xy[1]); rig.yaw_r = yaw

def toss(rig, f0, f1, p0, p1, height=3.0, flips=0.0, yaw=None, bounce=0.25, skid=0.0, skid_frames=10, step=1):
    """Throw a rig from p0 to p1 on a real arc (frames f0..f1): a parabola `height` studs high, with
    `flips` backward turns about its middle (0.25 lands flat on its back, 1.0 lands on its feet;
    negative flips go forward). Then a small bounce and a skid of `skid` studs that eases to a stop.
    Returns the frame where it comes to rest. Use getup() afterwards if it ended lying down."""
    p0 = Vector(p0); p1 = Vector(p1); n = max(f1 - f0, 1)
    yaw_r = math.radians(yaw) if yaw is not None else rig.arm.rotation_euler[2]
    th0 = getattr(rig, 'th', 0.0) if abs(getattr(rig, 'th', 0.0)) > 1e-4 else 0.0
    d = Vector((p1.x - p0.x, p1.y - p0.y, 0.0)); dirn = d.normalized() if d.length > 1e-6 else Vector((1, 0, 0))
    for f in list(range(f0, f1, step)) + [f1]:
        t = (f - f0) / n; p = p0.lerp(p1, t)
        air = p0.z + (p1.z - p0.z) * t + 4.0 * height * t * (1 - t)
        _body_key(rig, f, (p.x, p.y), air, th0 - flips * math.tau * t, yaw_r, 'LINEAR' if 0 < t < 1 else None)
    th1 = th0 - flips * math.tau; f = f1; pos = Vector((p1.x, p1.y, 0.0))
    if bounce > 0 and skid > 0:
        nb = max(4, int(round(n * 0.4))); hop = dirn * skid * 0.4
        for k_ in range(1, nb + 1):
            t = k_ / nb; q = pos + hop * t
            _body_key(rig, f + k_, (q.x, q.y), 4.0 * height * bounce * t * (1 - t), th1, yaw_r, 'LINEAR')
        f += nb; pos = pos + hop; skid *= 0.6
    if skid > 0:
        _body_key(rig, f, (pos.x, pos.y), 0.0, th1, yaw_r, 'CUBIC_OUT')
        pos = pos + dirn * skid; f += skid_frames
        _body_key(rig, f, (pos.x, pos.y), 0.0, th1, yaw_r)
    rig.rest = f
    return f

def getup(rig, f0, f1, pos=None, air=0.0, step=1):
    """Bring a rig that is lying or tumbling back upright between f0 and f1 (optionally moving to pos,
    optionally ending `air` studs up, for a rig that floats up off the ground)."""
    th0 = getattr(rig, 'th', 0.0); th1 = round(th0 / math.tau) * math.tau
    x0, y0 = getattr(rig, 'xy', (rig.arm.location.x, rig.arm.location.y)); yaw_r = getattr(rig, 'yaw_r', rig.arm.rotation_euler[2])
    x1, y1 = (pos[0], pos[1]) if pos is not None else (x0, y0)
    n = max(f1 - f0, 1)
    for f in list(range(f0, f1, step)) + [f1]:
        t = (f - f0) / n; e = t * t * (3 - 2 * t)
        _body_key(rig, f, (x0 + (x1 - x0) * e, y0 + (y1 - y0) * e), air * e, th0 + (th1 - th0) * e, yaw_r)

def vanish(rig, f_on_until, f_gone):
    """Hide a rig's meshes from frame f_gone (constant)."""
    for ob in rig.arm.children:
        if ob.type == 'MESH':
            for prop in ('hide_render', 'hide_viewport'):
                m.keys(ob, prop, [(f_on_until, False, 'CONSTANT'), (f_gone, True, 'CONSTANT')])

# ------------------------------------------------------------------ camera
CAMRIG = None; CAMOBJ = None; _camq = [None]; _lastcam = [None]; CAMLOG = []

def make_camera():
    global CAMRIG, CAMOBJ
    sc = bpy.context.scene; col = m._coll('Environment')
    CAMRIG = bpy.data.objects.new('CamRig', None); CAMRIG.empty_display_size = 0.3; col.objects.link(CAMRIG)
    CAMRIG.rotation_mode = 'QUATERNION'
    cd = bpy.data.cameras.new('FilmCam'); CAMOBJ = bpy.data.objects.new('FilmCam', cd); col.objects.link(CAMOBJ)
    CAMOBJ.parent = CAMRIG; cd.lens = 35; cd.clip_start = 0.05; cd.clip_end = 2000
    sc.camera = CAMOBJ; m.CAM = CAMOBJ
    return CAMOBJ

def cam(f, pos, look, lens=35, interp=None, roll=0.0, cut=False):
    """Key the camera: position, look-at point, lens (mm), roll in degrees. cut=True makes
    the previous key hold so the change is instant."""
    pos = Vector(pos); look = Vector(look)
    q = (look - pos).to_track_quat('-Z', 'Y')
    if roll: q = q @ Quaternion((0, 0, 1), math.radians(roll))
    if _camq[0] is not None and not cut and _camq[0].dot(q) < 0: q.negate()
    _camq[0] = q.copy()
    if cut and _lastcam[0] is not None:
        pf = _lastcam[0]
        for path in ('location', 'rotation_quaternion'):
            m._post(CAMRIG, path, -1, {pf: 'CONSTANT'})
        m._post(CAMOBJ.data, 'lens', -1, {pf: 'CONSTANT'})
    it = interp
    m.keys(CAMRIG, 'location', [(f, tuple(pos), it)] if it else [(f, tuple(pos))])
    m.keys(CAMRIG, 'rotation_quaternion', [(f, tuple(q), it)] if it else [(f, tuple(q))])
    m.keys(CAMOBJ.data, 'lens', [(f, float(lens), it)] if it else [(f, float(lens))])
    _lastcam[0] = f
    CAMLOG.append((f, (look - pos).length, float(lens), it, cut))

def shake(f0, f1, amp, seed=3, decay=1.5):
    """Camera shake on ones, fading out. Applied to the camera inside its rig."""
    rng = random.Random(seed); seq = [(f0 - 1, (0, 0, 0), 'CONSTANT')]
    for f in range(f0, f1):
        a = amp * ((f1 - f) / (f1 - f0)) ** decay
        seq.append((f, (rng.uniform(-a, a), rng.uniform(-a, a), 0)))      # bezier between frames: motion blur smears the shake
    seq.append((f1, (0, 0, 0), 'CONSTANT'))
    m.keys(CAMOBJ, 'location', seq)

# ------------------------------------------------------------------ overlays (planes fixed in front of the lens)
OVER = {}

def _flat_mat(name):
    mat = bpy.data.materials.get(name)
    if mat: return mat
    mat = bpy.data.materials.new(name)
    try: mat.use_nodes = True
    except Exception: pass
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); oi = nt.nodes.new('ShaderNodeObjectInfo')
    em = nt.nodes.new('ShaderNodeEmission'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(oi.outputs['Color'], em.inputs['Color']); nt.links.new(oi.outputs['Alpha'], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs['Surface'])
    mat.surface_render_method = 'BLENDED'; mat.use_backface_culling = False
    return mat

def make_overlays():
    col = m.fx_collection()
    def plane(name, z, sx, sy, y=0.0, mat=None):
        me = bpy.data.meshes.new('OV_' + name); me.from_pydata([(-sx, -sy, 0), (sx, -sy, 0), (sx, sy, 0), (-sx, sy, 0)], [], [(0, 1, 2, 3)])
        uv = me.uv_layers.new(name='UVMap')
        for i, co in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]): uv.data[i].uv = co
        me.materials.append(mat or _flat_mat('OV_flat'))
        ob = bpy.data.objects.new('OV_' + name, me); col.objects.link(ob); ob.parent = CAMOBJ; ob.location = (0, y, z)
        ob.color = (1, 1, 1, 0); ob.visible_shadow = False
        OVER[name] = ob; return ob
    plane('flash', -0.30, 1.2, 0.8)
    plane('tint', -0.32, 1.2, 0.8)
    plane('back', -11.0, 12, 7.5)      # a backdrop behind the action for impact frames
    sp = plane('speed', -0.34, 0.5, 0.5, mat=m.sprite_material('speed', 'mid'))
    sp.color = (1, 1, 1, 0)
    for i in range(2):          # keep the lines at the frame edge whatever the lens
        d = sp.driver_add('scale', i).driver; d.type = 'SCRIPTED'
        v = d.variables.new(); v.name = 'lens'; v.type = 'SINGLE_PROP'
        v.targets[0].id_type = 'CAMERA'; v.targets[0].id = CAMOBJ.data; v.targets[0].data_path = 'lens'
        d.expression = '18.7 / lens'

def overlay(name, seq, rgb=None):
    """Alpha keys for an overlay: [(frame, alpha[, interp])]. rgb sets its colour (kept)."""
    ob = OVER[name]
    if rgb is not None:
        for ch in range(3):
            m.keys(ob, 'color', [(seq[0][0], rgb[ch], 'CONSTANT')], index=ch)
    m.keys(ob, 'color', seq, index=3, default='LINEAR')

# ------------------------------------------------------------------ effects that face a moving camera
def _life(e, f0, f1):
    for o in e.L.values():
        for prop in ('hide_render', 'hide_viewport'):
            m.keys(o, prop, [(1, True, 'CONSTANT'), (max(f0 - 1, 1), False, 'CONSTANT'), (f1 + 1, True, 'CONSTANT')])

def fx(name, sprite, f0, f1, pos=(0, 0, 0), follow=None, pal='fire', layers=ORDER, flat=False, off=0.0, axial=None):
    """One layered effect alive between f0 and f1. Faces the camera every frame.
    off pushes it toward the camera (so a body does not cut it). axial=(p0, p1) makes a beam:
    it lies along that line and turns about it to face the camera."""
    e = m.fx(name, sprite, loc=pos, flat=flat, pal=pal, layers=layers, follow=follow)
    if axial is not None:
        p0, p1 = Vector(axial[0]), Vector(axial[1]); d = p1 - p0
        e.root.location = p0
        e.root.rotation_euler = d.to_track_quat('X', 'Z').to_euler()
        c = e.root.constraints.new('LOCKED_TRACK'); c.target = CAMOBJ; c.track_axis = 'TRACK_Z'; c.lock_axis = 'LOCK_X'
        for o in e.L.values(): o.location.x = 1.0      # scale grows away from the start point
        e.length = d.length
    elif not flat:
        e.root.rotation_euler = (0, 0, 0)
        c = e.root.constraints.new('COPY_ROTATION'); c.target = CAMOBJ
        e.piv.location = (0, 0, off)
    e.f0, e.f1 = f0, f1
    _life(e, f0, f1)
    return e

FADE = {'core': (0.35, 0.7), 'mid': (0.5, 0.88), 'rim': (0.65, 1.0), 'glow': (0.45, 0.95)}

def die(e, f0, f1, fade=None):
    """Layers die in order (core, mid, rim) between f0 and f1."""
    m.A(e, [(f0 - 1, 0.0, 'CONSTANT'), (f0, 1.0)])
    for ly in e.L:
        a, b = (fade or FADE)[ly]
        fa = int(round(f0 + (f1 - f0) * a)); fb = max(int(round(f0 + (f1 - f0) * b)), fa + 1)
        if fa > f0:
            m.A(e, [(fa, 1.0)], (ly,))
        m.A(e, [(fb, 0.0)], (ly,))

def pop(name, sprite, f, life, s0, s1, pal='fire', pos=(0, 0, 0), follow=None, off=0.0, flat=False, spin=30, layers=ORDER, rot=None, ease='EXPO_OUT', fade=None):
    """A burst that appears at frame f, grows fast and dies."""
    e = fx(name, sprite, f, f + life, pos=pos, follow=follow, pal=pal, layers=layers, flat=flat, off=off)
    m.S(e, [(f - 1, 0.0, 'CONSTANT'), (f, s0, ease), (f + life, s1)])
    r0 = rnd.uniform(0, 360) if rot is None else rot
    m.Rz(e, [(f, r0, 'LINEAR'), (f + life, r0 + spin)])
    die(e, f, f + life, fade)
    return e

def orb(name, f0, f1, s0, s1, pal='blue', pos=(0, 0, 0), follow=None, off=0.0, sprite='dot', spark='glow', pulse=0.1, grow=1.0, fade_out=2, size=None):
    """A held ball of energy: a dot that breathes and a spark turning slowly behind it.
    size: optional function frame -> scale (replaces the s0..s1 growth). Returns (dot, spark)."""
    out = []
    for i, (sp, k, layers) in enumerate(((spark, 1.9, ORDER), (sprite, 1.0, ORDER))):
        if sp is None: out.append(None); continue
        if sp == 'glow': sp, k, layers = 'dot', 3.0, ('glow',)      # soft light, no shape
        e = fx('%s_%s%d' % (name, sp, i), sp, f0, f1, pos=pos, follow=follow, pal=pal, layers=layers, off=off + 0.02 * i - (0.3 if i == 0 else 0))
        seq = []; j = 0; amp = pulse * (1.5 if i == 0 else 1.0)
        for f in list(range(f0, f1, 3)) + [f1]:
            t = ((f - f0) / max(f1 - f0, 1)) ** grow
            base = size(f) if size else (s0 + (s1 - s0) * t)
            seq.append((f, base * k * (1 + amp * (1 if j % 2 == 0 else -1)))); j += 1
        m.S(e, seq)                                   # bezier: the pulse is a smooth breath
        if i == 0 and spark != 'glow':
            r0 = rnd.uniform(0, 360); m.Rz(e, [(f0, r0, 'LINEAR'), (f1, r0 + (f1 - f0) * rnd.choice((-1, 1)) * 7.0)])
        top = 0.75 if (i == 0 and spark == 'glow') else 1.0
        m.A(e, [(f0 - 1, 0.0, 'CONSTANT'), (f0, top), (f1 - fade_out, top), (f1, 0.0)])
        out.append(e)
    return out[1], out[0]

def streaks(name, f0, f1, n, r0, r1, pal='hot', pos=(0, 0, 0), follow=None, life=5, size=(1.0, 0.24), off=0.0, plane='cam', layers=('glow', 'mid', 'core')):
    """n brush streaks between radius r0 and r1 around a point (r0 > r1 pulls in, r0 < r1 flies out),
    spread over frames f0..f1. plane 'cam' spreads them in the camera plane; 'ground' makes them
    drift along the floor as horizontal flicks."""
    made = []
    for i in range(n):
        fa = f0 + int((f1 - f0) * i / max(n - 1, 1)) if f1 > f0 else f0
        fb = fa + life
        ang = rnd.uniform(0, math.tau)
        inward = r0 > r1
        e = fx('%s_%d' % (name, i), 'streak', fa, fb, pos=pos, follow=follow, pal=pal, layers=layers, off=off)
        if plane == 'ground':
            d = Vector((math.cos(ang), math.sin(ang), 0)); base = Vector(pos) if follow is None else Vector((0, 0, 0))
            z = Vector((0, 0, rnd.uniform(0.2, 2.5)))
            m.keys(e.root, 'location', [(fa, tuple(base + d * r0 + z), 'LINEAR'), (fb, tuple(base + d * r1 + z))])
        else:
            sub = bpy.data.objects.new('FX_%s_%d_arm' % (name, i), None); m.fx_collection().objects.link(sub)
            sub.parent = e.root; e.piv.parent = sub
            sub.rotation_euler = (0, 0, ang)
            e.piv.rotation_euler = (0, 0, 0 if inward else math.pi)
            m.keys(e.piv, 'location', [(fa, (r0, 0, off), 'QUAD_IN' if inward else 'EXPO_OUT'), (fb, (r1, 0, off))])
        m.keys(e.piv, 'scale', [(fa - 1, (0, 0, 0), 'CONSTANT'), (fa, (size[0], size[1], 1)), (fb, (size[0] * 0.4, size[1] * 0.4, 1))])
        m.A(e, [(fa - 1, 0.0, 'CONSTANT'), (fa, 1.0), (fb - 2, 1.0), (fb, 0.0)])
        made.append(e)
    return made

def beam(name, f0, f1, p0, p1, width, pal='gold', grow=4, fade=4, core=True):
    """A beam from p0 to p1: shoots out over `grow` frames, its width breathes, it thins out at the end."""
    e = fx(name, 'beam', f0, f1, pal=pal, axial=(p0, p1))
    L = e.length / 2
    seq = [(f0 - 1, (0, 0, 0), 'CONSTANT'), (f0, (0.05, width * 1.3, 1), 'EXPO_OUT'), (f0 + grow, (L, width, 1))]
    j = 0
    for f in range(f0 + grow + 3, f1 - fade, 3):
        seq.append((f, (L, width * (1.1 if j % 2 else 0.92), 1))); j += 1
    seq += [(f1 - fade, (L, width, 1), 'QUAD_IN'), (f1, (L, 0.02, 1))]
    m.keys(e.piv, 'scale', seq)
    m.A(e, [(f0 - 1, 0.0, 'CONSTANT'), (f0, 1.0), (f1 - 1, 1.0), (f1, 0.0)])
    return e

def beam_rings(name, f0, f1, p0, p1, size, pal='gold', every=5, travel=10, layers=('glow', 'mid', 'core')):
    """Thin rings running down a beam from p0 to p1 (they stand across the beam)."""
    p0 = Vector(p0); p1 = Vector(p1); q = (p1 - p0).to_track_quat('Z', 'Y').to_euler()
    for i, f in enumerate(range(f0, f1 - travel, every)):
        e = fx('%s_%d' % (name, i), 'wave', f, f + travel, pos=tuple(p0), pal=pal, layers=layers, flat=True)
        e.root.rotation_euler = q
        m.P(e, [(f, tuple(p0), 'LINEAR'), (f + travel, tuple(p1))])
        m.S(e, [(f - 1, 0.0, 'CONSTANT'), (f, size * 0.5, 'CUBIC_OUT'), (f + travel, size * 1.5)])
        m.A(e, [(f - 1, 0.0, 'CONSTANT'), (f, 0.0), (f + 2, 0.9), (f + travel - 3, 0.7), (f + travel, 0.0)])

def sparks(name, f, n, pos=(0, 0, 0), speed=(5, 14), life=(8, 18), pal='hot', gravity=16.0, size=0.14, up=0.4, aim=None, spread=1.0,
           layers=('glow', 'core'), floor=0.08, fps=30.0, sprite='dot', follow=None):
    """n small embers thrown from a point on real arcs (speed in studs/s, gravity in studs/s2).
    aim: a direction to throw them along; spread 0..1 widens the cone. Negative gravity makes them rise."""
    made = []; p0 = Vector(pos)
    for i in range(n):
        d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1) + up)).normalized()
        if aim is not None:
            d = (Vector(aim).normalized() + d * spread).normalized()
        v = d * rnd.uniform(*speed); lf = rnd.randint(*life); fa = f + rnd.randint(0, 1)
        e = fx('%s_%d' % (name, i), sprite, fa, fa + lf, pos=tuple(p0), pal=pal, layers=layers, follow=follow)
        seq = []
        for k in range(0, lf + 1, 3 if lf > 6 else 2):
            t = k / fps; p = p0 + v * t + Vector((0, 0, -0.5 * gravity * t * t))
            if p.z < floor and gravity > 0 and follow is None: p.z = floor
            seq.append((fa + k, tuple(p)))
        m.P(e, seq)
        s = size * rnd.uniform(0.6, 1.4)
        m.S(e, [(fa - 1, 0.0, 'CONSTANT'), (fa, s), (fa + lf, s * 0.15)])
        m.A(e, [(fa - 1, 0.0, 'CONSTANT'), (fa, 1.0), (fa + int(lf * 0.6), 1.0), (fa + lf, 0.0)])
        made.append(e)
    return made

def spiral_in(name, f0, f1, n, pos=(0, 0, 0), follow=None, r0=5.0, pal='blue', life=14, size=0.16, turns=0.7, off=0.0, out=False, layers=('glow', 'core')):
    """n motes that spiral into a point (or out of it), spread over f0..f1. In the camera plane."""
    for i in range(n):
        fa = f0 + int((f1 - f0) * i / max(n - 1, 1)); fb = fa + life
        e = fx('%s_%d' % (name, i), 'dot', fa, fb, pos=pos, follow=follow, pal=pal, layers=layers, off=off)
        sub = bpy.data.objects.new('FX_%s_%d_arm' % (name, i), None); m.fx_collection().objects.link(sub)
        sub.parent = e.root; e.piv.parent = sub
        a0 = rnd.uniform(0, math.tau); da = turns * math.tau * rnd.choice((-1, 1)) if out else turns * math.tau
        m.keys(sub, 'rotation_euler', [(fa, a0, 'LINEAR'), (fb, a0 + da)], index=2)
        ra, rb = (0.2, r0) if out else (r0 * rnd.uniform(0.7, 1.1), 0.15)
        m.keys(e.piv, 'location', [(fa, (ra, 0, off), 'QUAD_IN' if not out else 'CUBIC_OUT'), (fb, (rb, 0, off))])
        s = size * rnd.uniform(0.7, 1.3)
        m.keys(e.piv, 'scale', [(fa - 1, (0, 0, 0), 'CONSTANT'), (fa, (s, s, 1)), (fb, (s * 0.4, s * 0.4, 1))])
        m.A(e, [(fa - 1, 0.0, 'CONSTANT'), (fa, 0.0), (fa + 3, 1.0), (fb - 2, 1.0), (fb, 0.0)])

def vortex(name, f0, f1, pos=(0, 0, 0), follow=None, s0=1.0, s1=3.0, pal='blue', spin=-9.0, off=0.0, sprite='arc', n=3, alpha=0.9):
    """Layers of one sprite turning at different speeds and sizes. Returns the list of effects."""
    made = []
    for i in range(n):
        k = 1.0 - i * 0.28; e = fx('%s_%d' % (name, i), sprite, f0, f1, pos=pos, follow=follow, pal=pal, off=off + i * 0.03)
        m.S(e, [(f0, s0 * k), (f0 + (f1 - f0) * 0.35, (s0 + (s1 - s0) * 0.8) * k), (f1, s1 * k)])
        r0 = rnd.uniform(0, 360); m.Rz(e, [(f0, r0, 'LINEAR'), (f1, r0 + spin * (1 + i * 0.6) * (f1 - f0) * (1 if i % 2 == 0 else -0.7))])
        m.A(e, [(f0 - 1, 0.0, 'CONSTANT'), (f0, 0.0), (f0 + 5, alpha), (f1 - 4, alpha), (f1, 0.0)])
        made.append(e)
    return made

def lightning(name, f0, f1, pos=(0, 0, 0), follow=None, size=(2.0, 3.0), pal='purple', every=2, life=3, off=0.0, jitter=0.0, sprites=BOLTS, layers=ORDER):
    """Arcs that keep re-striking: a new bolt shape every `every` frames, each fading over `life` frames,
    so shapes cross-fade instead of popping."""
    made = []
    for i, f in enumerate(range(f0, f1, every)):
        p = Vector(pos) + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * jitter
        e = fx('%s_%d' % (name, i), sprites[rnd.randrange(len(sprites))], f, f + life, pos=tuple(p), follow=follow, pal=pal, layers=layers, off=off)
        s = rnd.uniform(*size); m.S(e, [(f - 1, 0.0, 'CONSTANT'), (f, s * 0.85, 'CUBIC_OUT'), (f + life, s * 1.1)])
        e.piv.rotation_euler[2] = rnd.uniform(0, math.tau)
        m.A(e, [(f - 1, 0.0, 'CONSTANT'), (f, 1.0), (f + max(life - 2, 1), 0.85), (f + life, 0.0)])
        made.append(e)
    return made

def flare(name, f, life, size, pal='white', pos=(0, 0, 0), follow=None, off=0.0, stretch=2.2, layers=('glow', 'mid', 'core')):
    """A lens streak that snaps open and closes."""
    e = fx(name, 'flare', f, f + life, pos=pos, follow=follow, pal=pal, layers=layers, off=off)
    m.keys(e.piv, 'scale', [(f - 1, (0, 0, 0), 'CONSTANT'), (f, (size * stretch * 0.5, size * 0.5, 1), 'EXPO_OUT'), (f + 2, (size * stretch, size, 1)), (f + life, (size * stretch * 1.3, size * 0.05, 1))])
    m.A(e, [(f - 1, 0.0, 'CONSTANT'), (f, 1.0), (f + life * 0.5, 0.9), (f + life, 0.0)])
    return e

def puffs(name, f, n, pos, spread, s0, s1, life=40, pal='dust', rise=2.0, off=0.0, stagger=6, hot=None):
    """Smoke or dust puffs around a point, drifting up."""
    made = []
    for i in range(n):
        fa = f + rnd.randint(0, stagger)
        p0 = Vector(pos) + Vector((rnd.uniform(-spread, spread), rnd.uniform(-spread, spread), rnd.uniform(0, spread * 0.5)))
        e = fx('%s_%d' % (name, i), 'smoke', fa, fa + life, pos=p0, pal=pal, layers=('rim', 'mid', 'core'), off=off + i * 0.03)
        k = rnd.uniform(0.75, 1.25)
        m.S(e, [(fa - 1, 0.0, 'CONSTANT'), (fa, s0 * k, 'CUBIC_OUT'), (fa + life * 0.3, s1 * k, 'LINEAR'), (fa + life, s1 * k * 1.3)])
        m.P(e, [(fa, tuple(p0), 'CUBIC_OUT'), (fa + life, tuple(p0 + Vector((rnd.uniform(-1, 1) * spread * 0.4, rnd.uniform(-1, 1) * spread * 0.4, rise * rnd.uniform(0.6, 1.4)))))])
        r0 = rnd.uniform(0, 360); m.Rz(e, [(fa, r0, 'LINEAR'), (fa + life, r0 + rnd.uniform(-60, 60))])
        m.A(e, [(fa - 1, 0.0, 'CONSTANT'), (fa, 1.0), (fa + life * 0.6, 0.9), (fa + life, 0.0)])
        if hot:
            m.Col(e, 'mid', [(fa, m.PAL[hot]['mid']), (fa + life * 0.35, m.PAL[pal]['mid'])]); m.Col(e, 'core', [(fa, m.PAL[hot]['core']), (fa + life * 0.35, m.PAL[pal]['core'])])
        made.append(e)
    return made

def light(name, pos=None, follow=None, color=(1, 0.6, 0.2), seq=(), radius=1.0):
    ld = bpy.data.lights.new('FX_' + name, 'POINT'); ld.color = color; ld.shadow_soft_size = radius
    lo = bpy.data.objects.new('FX_' + name, ld); m.fx_collection().objects.link(lo)
    if follow is not None:
        c = lo.constraints.new('COPY_LOCATION'); c.target = follow
    elif pos is not None:
        lo.location = pos
    m.keys(ld, 'energy', list(seq), default='LINEAR')
    return lo

# ================================================================== polish passes (run once, after the film is keyed)
def _bone_curves(arm, bname, prop='rotation_quaternion'):
    path = 'pose.bones["%s"].%s' % (bname, prop)
    out = {}
    for fc in m.fcurves(arm):
        if fc.data_path == path: out[fc.array_index] = fc
    return out

def unstep(rig):
    """Turn every stepped (CONSTANT) key on the rig's bones and on its travel into a smooth one.
    A held pose then eases into the next instead of freezing and snapping."""
    n = 0
    for fc in m.fcurves(rig.arm):
        if fc.data_path.startswith('pose.bones') or fc.data_path in ('location', 'rotation_euler'):
            for kp in fc.keyframe_points:
                if kp.interpolation == 'CONSTANT': kp.interpolation = 'BEZIER'; n += 1
            fc.update()
    return n

def settle(rig, bones=('Torso', 'Head', 'Right Arm', 'Left Arm', 'Right Leg', 'Left Leg'), over=0.16, frames=5, fast=6, hold=7, min_deg=14.0, drift=0.08):
    """Follow-through. (1) Moving holds: where a pose is held for 10+ frames, the end of the hold is
    pushed a little further along the way the bone was already going, so it keeps creeping instead of
    stopping dead. (2) Overshoot: where a bone arrives fast and then holds, the arrival goes past the
    pose and eases back over a few frames."""
    n = 0
    for bname in bones:
        fcs = _bone_curves(rig.arm, bname)
        if len(fcs) < 4: continue
        fr = [round(kp.co[0]) for kp in fcs[0].keyframe_points]
        Q = [Quaternion([fcs[c].keyframe_points[i].co[1] for c in range(4)]) for i in range(len(fr))]
        def delta(i):
            d = Q[i] @ Q[i - 1].inverted()
            if d.w < 0: d.negate()
            return d, 2 * math.acos(max(-1.0, min(1.0, d.w)))
        # moving holds
        for i in range(1, len(fr) - 1):
            if fr[i + 1] - fr[i] < 10 or Q[i].rotation_difference(Q[i + 1]).angle > 0.02: continue
            d, ang = delta(i)
            if ang < 0.05 or d.axis.length < 1e-6: continue
            qd = Quaternion(d.axis, min(ang * drift, 0.14)) @ Q[i + 1]
            if qd.dot(Q[i + 1]) < 0: qd.negate()
            for c in range(4): fcs[c].keyframe_points[i + 1].co[1] = qd[c]
            Q[i + 1] = qd; n += 1
        # overshoot and settle
        add = []
        for i in range(1, len(fr)):
            nxt = fr[i + 1] if i + 1 < len(fr) else 10 ** 9
            if fr[i] - fr[i - 1] > fast or nxt - fr[i] < hold: continue
            d, ang = delta(i)
            if math.degrees(ang) < min_deg or d.axis.length < 1e-6: continue
            qo = Quaternion(d.axis, ang * over) @ Q[i]
            if qo.dot(Q[i]) < 0: qo.negate()
            add.append((i, qo))
        for i, qo in reversed(add):      # backwards, so inserting keys does not shift the indices still to do
            for c in range(4):
                fc = fcs[c]; kp = fc.keyframe_points[i]; old = kp.co[1]; it = kp.interpolation; ez = kp.easing
                kp.co[1] = qo[c]; kp.interpolation = 'BEZIER'
                k2 = fc.keyframe_points.insert(fr[i] + frames, old); k2.interpolation = it; k2.easing = ez
            n += 1
        for fc in fcs.values(): fc.update()
    return n

def springs(rig, freq=None, damp=None, f0=None, f1=None, sub=4):
    """Secondary motion, and a keyframe on every frame. Each bone stops being keyed pose-to-pose and
    instead FOLLOWS its keyed motion like a mass on a damped spring: limbs drag behind a fast move,
    swing past the pose and settle, and the head trails the body. The result is baked as one key
    per frame per bone (the travel of the whole rig is baked per frame too), so the motion between
    any two original poses is fully described and nothing is left to straight interpolation.
    freq (Hz) is how tightly a part follows, damp how quickly it stops swinging (1 = no overshoot)."""
    import numpy as np
    sc = bpy.context.scene; f0 = f0 or sc.frame_start; f1 = f1 or sc.frame_end; fps = sc.render.fps
    freq = freq or {'Torso': 7.0, 'Head': 5.0, 'Right Arm': 5.5, 'Left Arm': 5.5, 'Right Leg': 9.0, 'Left Leg': 9.0}
    damp = damp or {'Torso': 0.9, 'Head': 0.62, 'Right Arm': 0.5, 'Left Arm': 0.5, 'Right Leg': 0.85, 'Left Leg': 0.85}
    frames = list(range(f0, f1 + 1)); n = 0
    def rekey(fc, vals):
        for md in list(fc.modifiers): fc.modifiers.remove(md)
        fc.keyframe_points.clear(); fc.keyframe_points.add(len(frames))
        co = np.empty(len(frames) * 2, np.float32); co[0::2] = frames; co[1::2] = vals
        fc.keyframe_points.foreach_set('co', co)
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'; kp.handle_left_type = 'AUTO_CLAMPED'; kp.handle_right_type = 'AUTO_CLAMPED'
        fc.update()
    for bname in freq:
        fcs = _bone_curves(rig.arm, bname)
        if len(fcs) < 4: continue
        w = math.tau * freq[bname]; z = damp[bname]; dt = 1.0 / (fps * sub)
        x = np.array([fcs[c].evaluate(f0) for c in range(4)]); v = np.zeros(4); out = [x / np.linalg.norm(x)]
        for f in frames[1:]:
            for s in range(1, sub + 1):
                t = f - 1 + s / sub; tg = np.array([fcs[c].evaluate(t) for c in range(4)])
                if float(tg @ x) < 0: tg = -tg
                v += (w * w * (tg - x) - 2 * z * w * v) * dt; x = x + v * dt
            x = x / np.linalg.norm(x); out.append(x.copy())
        out = np.array(out)
        for c in range(4): rekey(fcs[c], out[:, c])
        n += 1
    # the hips and the travel of the whole rig: sampled as they are (noise included), one key per frame
    for c, fc in _bone_curves(rig.arm, 'HumanoidRootPart', 'location').items():
        rekey(fc, [fc.evaluate(f) for f in frames])
    for fc in m.fcurves(rig.arm):
        if fc.data_path in ('location', 'rotation_euler'):
            rekey(fc, [fc.evaluate(f) for f in frames])
    return n

def breathe(rig, strength=0.028, scale=38.0, seed=1):
    """Nobody stands perfectly still: slow noise on the upper body, a small rise and fall of the root."""
    rng = random.Random(seed)
    for bname, k in (('Torso', 1.0), ('Head', 1.4), ('Right Arm', 1.8), ('Left Arm', 1.8), ('Right Leg', 0.35), ('Left Leg', 0.35)):
        for c, fc in _bone_curves(rig.arm, bname).items():
            if c == 0: continue
            md = fc.modifiers.new('NOISE'); md.strength = strength * k; md.scale = scale * rng.uniform(0.8, 1.3); md.phase = rng.uniform(0, 500); md.blend_type = 'ADD'
    for c, fc in _bone_curves(rig.arm, 'HumanoidRootPart', 'location').items():
        md = fc.modifiers.new('NOISE'); md.blend_type = 'ADD'; md.phase = rng.uniform(0, 500)
        if c == 1: md.strength = 0.07; md.scale = 30.0      # bone Y is up: breathing
        else: md.strength = 0.06; md.scale = 70.0            # slow weight shift

def handheld(strength=0.004, scale=24.0, seed=5):
    """A hand-held drift on the camera so no shot is locked off."""
    rng = random.Random(seed)
    m.keys(CAMOBJ, 'rotation_euler', [(1, (0.0, 0.0, 0.0))])
    for fc in m.fcurves(CAMOBJ):
        if fc.data_path == 'rotation_euler':
            md = fc.modifiers.new('NOISE'); md.strength = strength * (0.5 if fc.array_index == 2 else 1.0)
            md.scale = scale * rng.uniform(0.8, 1.3); md.phase = rng.uniform(0, 500); md.blend_type = 'ADD'

def focus(close=(0.0, 9.0), fstop_close=0.6, fstop_far=11.0):
    """Depth of field from the camera keys: every cam() call keys the focus on its look-at point.
    Shots framed closer than close[1] studs with a longer lens get a wide-open aperture."""
    cd = CAMOBJ.data; cd.dof.use_dof = True
    prev = None
    for f, dist, lens, it, cut_ in CAMLOG:
        fs = fstop_close if (dist <= close[1] and lens >= 30) else fstop_far
        if cut_ and prev is not None:
            for path in ('dof.focus_distance', 'dof.aperture_fstop'): m._post(cd, path, -1, {prev: 'CONSTANT'})
        cd.dof.focus_distance = dist; cd.keyframe_insert('dof.focus_distance', frame=f)
        cd.dof.aperture_fstop = fs; cd.keyframe_insert('dof.aperture_fstop', frame=f)
        if it:
            for path in ('dof.focus_distance', 'dof.aperture_fstop'): m._post(cd, path, -1, {f: it})
        prev = f

def look(blur=True, shutter=0.5, bloom=True, threshold=0.82, strength=0.55, size=0.45, samples=16):
    """Render look: motion blur and a bloom pass in the compositor."""
    sc = bpy.context.scene
    sc.eevee.taa_render_samples = samples
    sc.render.use_motion_blur = blur
    if blur:
        sc.render.motion_blur_shutter = shutter
        sc.render.motion_blur_position = 'START'      # never sample across a cut
        try: sc.eevee.motion_blur_steps = 1
        except Exception: pass
    if bloom:
        ng = bpy.data.node_groups.new('FilmLook', 'CompositorNodeTree')
        sc.compositing_node_group = ng; sc.render.use_compositing = True
        rl = ng.nodes.new('CompositorNodeRLayers'); gl = ng.nodes.new('CompositorNodeGlare'); out = ng.nodes.new('NodeGroupOutput')
        ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        gl.inputs['Type'].default_value = 'Bloom'
        gl.inputs['Threshold'].default_value = threshold; gl.inputs['Strength'].default_value = strength; gl.inputs['Size'].default_value = size
        try: gl.inputs['Quality'].default_value = 'Medium'
        except Exception: pass
        rl.location = (-300, 0); out.location = (300, 0)
        ng.links.new(rl.outputs['Image'], gl.inputs['Image']); ng.links.new(gl.outputs['Image'], out.inputs[0])
        try: sc.render.compositor_device = 'GPU'
        except Exception: pass


def blast(name, f, pos, size=1.0, pal='hot', life=22, off=0.0, embers=24, smoke=0, ring=True, flat_ring=False, hot='white'):
    """A soft explosion, no spikes: a white core that snaps out, a ball of colour that swells and thins,
    a wide soft glow, a clean shock ring and embers on real arcs."""
    p = tuple(pos)
    c = fx(name + '_c', 'dot', f, f + 5, pos=p, pal=hot, layers=('glow', 'core'), off=off + 0.3)
    m.S(c, [(f - 1, 0.0, 'CONSTANT'), (f, 0.9 * size, 'EXPO_OUT'), (f + 5, 2.6 * size)]); m.A(c, [(f - 1, 0.0, 'CONSTANT'), (f, 1.0), (f + 2, 0.9), (f + 5, 0.0)])
    b = fx(name + '_b', 'smoke', f, f + life, pos=p, pal=pal, off=off + 0.1)      # a lumpy ball of colour, not a flat disc
    m.S(b, [(f - 1, 0.0, 'CONSTANT'), (f, 0.7 * size, 'EXPO_OUT'), (f + life, 2.4 * size)])
    r0 = rnd.uniform(0, 360); m.Rz(b, [(f, r0, 'LINEAR'), (f + life, r0 + rnd.uniform(-40, 40))])
    die(b, f, f + life, {'core': (0.05, 0.3), 'mid': (0.15, 0.55), 'rim': (0.3, 0.9), 'glow': (0.2, 0.9)})
    g = fx(name + '_g', 'dot', f, f + life, pos=p, pal=pal, layers=('glow',), off=off - 0.3)
    m.S(g, [(f - 1, 0.0, 'CONSTANT'), (f, 3.0 * size, 'EXPO_OUT'), (f + life, 8.0 * size)]); m.A(g, [(f - 1, 0.0, 'CONSTANT'), (f, 0.9), (f + life, 0.0)], default='LINEAR')
    if ring:
        if flat_ring:
            pop(name + '_w', 'loop', f + 1, int(life * 0.8), 1.0 * size, 9.0 * size, pal, pos=(p[0], p[1], 0.14), flat=True, spin=0, fade={'core': (0.3, 0.8), 'mid': (0.4, 0.9), 'rim': (0.5, 1.0), 'glow': (0.3, 1.0)})
        else:
            pop(name + '_w', 'wave', f + 1, int(life * 0.7), 1.0 * size, 8.0 * size, hot, pos=p, off=off - 0.5, layers=('glow', 'core'), spin=0)
    if embers:
        sparks(name + '_p', f, embers, pos=p, speed=(5 * size ** 0.5, 20 * size ** 0.5), life=(10, 24), pal=pal, size=0.14 * size ** 0.6)
    if smoke:
        puffs(name + '_s', f + 2, smoke, p, 1.2 * size, 0.6 * size, 1.8 * size, life=life + 20, pal='smoke', rise=2.0 * size, hot=pal, off=off)
    return b
