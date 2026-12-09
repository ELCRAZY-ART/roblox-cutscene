# avatar.py - bring Roblox R6 avatars into Blender so they look like they do in the game.
# Reads Roblox .mesh files (versions 2-5 plain, 6-7 Draco), builds R6 body boxes with the
# classic clothing-template UV layout, and attaches head and accessory meshes to the rig bones.
#
# Files it expects in the assets folder, per rig tag (A, B, ...):
#   <tag>_head.mesh  <tag>_head.tex  <tag>_shirt.tex  <tag>_pants.tex        (shirt and pants optional)
#   <tag>_<accessory>.mesh  <tag>_<accessory>.tex                             (one pair per accessory)
# and rigs.json (written by plan_assets.py from the Studio dump): skin colour and, for each
# accessory, the body part it sits on, its scale and its CFrame relative to that part.
import bpy, os, struct, math
import numpy as np
from mathutils import Vector, Matrix
import kit

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, 'assets')
TEX = os.path.join(HERE, 'tex')
SPECS = {}

def configure(assets_dir, tex_dir=None, rigs_json=None):
    """Point the importer at a project's asset folder and load its rigs.json."""
    global ASSETS, TEX
    ASSETS = assets_dir; TEX = tex_dir or os.path.join(os.path.dirname(assets_dir), 'tex')
    p = rigs_json or os.path.join(assets_dir, 'rigs.json')
    if os.path.exists(p):
        import json
        for tag, spec in json.load(open(p)).items():
            SPECS[tag] = dict(skin=tuple(spec['skin']), accessories=[(x['name'], x['part'], tuple(x['scale']), tuple(x['rel'])) for x in spec.get('accessories', [])])

# ---------------------------------------------------------------- Roblox .mesh reader
def load_mesh(path):
    """Return (points Nx3, faces Mx3, uv Nx2) in Roblox axes, highest level of detail."""
    b = open(path, 'rb').read()
    nl = b.index(b'\n'); ver = b[:nl].decode().strip(); p = nl + 1
    major = float(ver.split()[1])
    if major >= 6:
        pts = faces = uv = None; lods = None
        while p + 16 <= len(b):
            typ = b[p:p + 8]; cv, cs = struct.unpack_from('<II', b, p + 8); d = p + 16
            if typ.startswith(b'COREMESH'):
                if cv == 1:
                    nv = struct.unpack_from('<I', b, d)[0]
                    a = np.frombuffer(b, dtype=np.float32, count=nv * 10, offset=d + 4).reshape(nv, 10)
                    pts = a[:, 0:3].copy(); uv = a[:, 6:8].copy()
                    nf = struct.unpack_from('<I', b, d + 4 + nv * 40)[0]
                    faces = np.frombuffer(b, dtype=np.uint32, count=nf * 3, offset=d + 8 + nv * 40).reshape(nf, 3).copy()
                else:
                    import DracoPy
                    sz = struct.unpack_from('<I', b, d)[0]
                    m = DracoPy.decode(b[d + 4:d + 4 + sz])
                    pts = np.array(m.points, np.float32).reshape(-1, 3); faces = np.array(m.faces, np.uint32).reshape(-1, 3)
                    uv = np.array(m.tex_coord, np.float32).reshape(-1, 2)
            elif typ.startswith(b'LODS'):
                lod_type, nhq, n = struct.unpack_from('<HBI', b, d); lods = struct.unpack_from('<%dI' % n, b, d + 7)
            p = d + cs
        if lods and len(lods) >= 2 and lods[1] > lods[0]:
            faces = faces[lods[0]:lods[1]]
        return pts, faces, uv
    hs = struct.unpack_from('<H', b, p)[0]
    if major >= 4:
        _, lod_type, nv, nf, nlods, nbones = struct.unpack_from('<HHIIHH', b, p)
        vsize = 40; q = p + hs
        a = np.frombuffer(b, dtype=np.float32, count=nv * 10, offset=q).reshape(nv, 10)
        q += nv * vsize
        if nbones > 0: q += nv * 8
        faces = np.frombuffer(b, dtype=np.uint32, count=nf * 3, offset=q).reshape(nf, 3).copy(); q += nf * 12
        lods = struct.unpack_from('<%dI' % nlods, b, q) if nlods else ()
    else:
        if major >= 3:
            _, vsize, fsize, lsize, nlods, nv, nf = struct.unpack_from('<HBBHHII', b, p)
        else:
            _, vsize, fsize, nv, nf = struct.unpack_from('<HBBII', b, p); nlods = 0
        q = p + hs
        raw = np.frombuffer(b, dtype=np.uint8, count=nv * vsize, offset=q).reshape(nv, vsize)
        a = raw[:, :32].copy().view(np.float32).reshape(nv, 8); q += nv * vsize
        faces = np.frombuffer(b, dtype=np.uint32, count=nf * 3, offset=q).reshape(nf, 3).copy(); q += nf * 12
        lods = struct.unpack_from('<%dI' % nlods, b, q) if nlods else ()
    if len(lods) >= 2 and lods[1] > lods[0]:
        faces = faces[lods[0]:lods[1]]
    return a[:, 0:3].copy(), faces, a[:, 6:8].copy()

# ---------------------------------------------------------------- textures
def compose(tag, skin):
    """Clothing images laid over the skin colour: one for torso and arms, one for legs."""
    from PIL import Image
    os.makedirs(TEX, exist_ok=True)
    base = Image.new('RGBA', (585, 559), tuple(skin) + (255,))
    def layer(kind):      # a missing shirt or pants is simply bare skin
        p = os.path.join(ASSETS, '%s_%s.tex' % (tag, kind))
        return Image.open(p).convert('RGBA').resize((585, 559)) if os.path.exists(p) else Image.new('RGBA', (585, 559), (0, 0, 0, 0))
    shirt = layer('shirt'); pants = layer('pants')
    upper = base.copy()
    torso_pants = Image.new('RGBA', (585, 559), (0, 0, 0, 0)); torso_pants.paste(pants.crop((0, 0, 585, 280)), (0, 0))
    upper = Image.alpha_composite(upper, torso_pants); upper = Image.alpha_composite(upper, shirt)
    legs = Image.alpha_composite(base.copy(), pants)
    out = {}
    for name, im in (('upper', upper), ('legs', legs)):
        p = os.path.join(TEX, '%s_%s.png' % (tag, name)); im.convert('RGB').save(p); out[name] = p
    for f in sorted(os.listdir(ASSETS)):
        if f.startswith(tag + '_') and f.endswith('.tex') and 'shirt' not in f and 'pants' not in f:
            im = Image.open(os.path.join(ASSETS, f)).convert('RGBA')
            bg = Image.new('RGBA', im.size, tuple(skin) + (255,)) if 'head' in f else Image.new('RGBA', im.size, (255, 255, 255, 255))
            p = os.path.join(TEX, f.replace('.tex', '.png')); Image.alpha_composite(bg, im).convert('RGB').save(p)
            out[f.split('.')[0].split('_', 1)[1]] = p
    return out

def _tex_mat(name, path, rough=0.6):
    mat = bpy.data.materials.get(name)
    if mat: return mat
    mat = bpy.data.materials.new(name)
    try: mat.use_nodes = True
    except Exception: pass
    nt = mat.node_tree; bsdf = nt.nodes.get('Principled BSDF')
    tex = nt.nodes.new('ShaderNodeTexImage'); img = bpy.data.images.load(path, check_existing=True); img.pack()
    tex.image = img; tex.interpolation = 'Closest' if 'upper' in name or 'legs' in name else 'Linear'
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = rough
    return mat

# ---------------------------------------------------------------- R6 body boxes with the clothing template layout
W, H = 585.0, 559.0
TORSO = {'front': (231, 74, 359, 202), 'back': (427, 74, 555, 202), 'right': (165, 74, 229, 202), 'left': (361, 74, 425, 202),
         'top': (231, 8, 359, 72), 'bottom': (231, 204, 359, 268)}
RIGHT = {'left': (19, 355, 83, 483), 'back': (85, 355, 149, 483), 'right': (151, 355, 215, 483), 'front': (217, 355, 281, 483),
         'top': (217, 289, 281, 353), 'bottom': (217, 485, 281, 549)}
LEFT = {'front': (308, 355, 372, 483), 'left': (374, 355, 438, 483), 'back': (440, 355, 504, 483), 'right': (506, 355, 570, 483),
        'top': (308, 289, 372, 353), 'bottom': (308, 485, 372, 549)}

def box_mesh(name, size, rects, mat):
    x, y, z = size[0] / 2, size[1] / 2, size[2] / 2
    # corners listed bottom-left, bottom-right, top-right, top-left as seen from outside
    F = {'front': [(-x, -y, -z), (x, -y, -z), (x, -y, z), (-x, -y, z)],
         'back': [(x, y, -z), (-x, y, -z), (-x, y, z), (x, y, z)],
         'right': [(-x, y, -z), (-x, -y, -z), (-x, -y, z), (-x, y, z)],      # the character's right is -X
         'left': [(x, -y, -z), (x, y, -z), (x, y, z), (x, -y, z)],
         'top': [(-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)],
         'bottom': [(-x, y, -z), (x, y, -z), (x, -y, -z), (-x, -y, -z)]}
    verts, faces, uvs = [], [], []
    for side, corners in F.items():
        i = len(verts); verts += corners; faces.append((i, i + 1, i + 2, i + 3))
        x0, y0, x1, y1 = rects[side]
        uvs += [(x0 / W, 1 - y1 / H), (x1 / W, 1 - y1 / H), (x1 / W, 1 - y0 / H), (x0 / W, 1 - y0 / H)]
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces)
    uvl = me.uv_layers.new(name='UVMap')
    for li, uv in enumerate(uvs): uvl.data[li].uv = uv
    me.materials.append(mat); me.update()
    return me

def rbx_mesh(name, path, mat, scale=(1, 1, 1), rel=None):
    """Mesh object data from a Roblox mesh, placed by an optional CFrame (12 numbers) relative to
    its part, converted to Blender axes: Roblox (x, y, z) -> Blender (-x, z, y)."""
    pts, faces, uv = load_mesh(path)
    pts = pts * np.array(scale, np.float32)
    if rel is not None:
        t = np.array(rel[0:3], np.float32); R = np.array(rel[3:12], np.float32).reshape(3, 3)
        pts = pts @ R.T + t
    bl = np.stack([-pts[:, 0], pts[:, 2], pts[:, 1]], axis=1)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in bl], [], [tuple(int(i) for i in f) for f in faces])
    uvl = me.uv_layers.new(name='UVMap')
    loops = np.array([l.vertex_index for l in me.loops])
    uvs = np.stack([uv[loops, 0], 1.0 - uv[loops, 1]], axis=1).astype(np.float32)
    uvl.data.foreach_set('uv', uvs.ravel())
    me.materials.append(mat)
    for poly in me.polygons: poly.use_smooth = True
    me.update()
    return me

CENTRE = {'Torso': (0, 0, 3), 'Head': (0, 0, 4.5), 'Right Arm': (-1.5, 0, 3), 'Left Arm': (1.5, 0, 3), 'Right Leg': (-0.5, 0, 1), 'Left Leg': (0.5, 0, 1)}

def dress(rig):
    """Swap a rig's stand-in blocks for the real avatar: clothed body, head and accessories."""
    tag = rig.tag; spec = SPECS[tag]; col = bpy.data.collections['Characters']
    tex = compose(tag, spec['skin'])
    for ob in list(rig.arm.children):
        if ob.type == 'MESH':
            me = ob.data; bpy.data.objects.remove(ob, do_unlink=True)
            if me.users == 0: bpy.data.meshes.remove(me)
    rig.parts = {}
    upper = _tex_mat(tag + '_upper', tex['upper']); legs = _tex_mat(tag + '_legs', tex['legs'])
    def add(name, me, bone, centre):
        ob = bpy.data.objects.new('%s_%s' % (tag, name), me); col.objects.link(ob); ob.location = centre
        kit.bone_parent(rig, ob, bone); rig.parts[name] = ob
        return ob
    add('Torso', box_mesh(tag + '_Torso', (2, 1, 2), TORSO, upper), 'Torso', CENTRE['Torso'])
    add('Right Arm', box_mesh(tag + '_RightArm', (1, 1, 2), RIGHT, upper), 'Right Arm', CENTRE['Right Arm'])
    add('Left Arm', box_mesh(tag + '_LeftArm', (1, 1, 2), LEFT, upper), 'Left Arm', CENTRE['Left Arm'])
    add('Right Leg', box_mesh(tag + '_RightLeg', (1, 1, 2), RIGHT, legs), 'Right Leg', CENTRE['Right Leg'])
    add('Left Leg', box_mesh(tag + '_LeftLeg', (1, 1, 2), LEFT, legs), 'Left Leg', CENTRE['Left Leg'])
    add('Head', rbx_mesh(tag + '_Head', os.path.join(ASSETS, tag + '_head.mesh'), _tex_mat(tag + '_head', tex['head'])), 'Head', CENTRE['Head'])
    for name, part, scale, rel in spec['accessories']:
        me = rbx_mesh('%s_%s' % (tag, name), os.path.join(ASSETS, '%s_%s.mesh' % (tag, name)), _tex_mat('%s_%s' % (tag, name), tex[name]), scale, rel)
        add(name, me, part, CENTRE[part])
    bpy.context.view_layer.update()
    return rig
