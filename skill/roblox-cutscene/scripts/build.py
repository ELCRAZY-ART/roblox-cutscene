#!/usr/bin/env python3
"""build.py - build a whole cutscene scene headless and save it as a .blend.

    python build.py [--film film_fight_example] [--assets DIR] [--out out/Film.blend] [--rigs A,B]

Needs the `bpy` module (pip install bpy==<your Blender version>) and, for newer Roblox meshes, DracoPy.
The film module defines build_env() and build_film(*rigs). Rigs are made in tag order (A, B, ...);
if <assets>/<tag>_head.mesh exists the real avatar is put on the rig, otherwise it stays a block figure.
Everything is rebuilt from the scripts each time: never hand-edit the .blend, edit the film module.
"""
import bpy, sys, os, time, argparse, importlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser()
ap.add_argument('--film', default='film_fight_example'); ap.add_argument('--assets', default=os.path.join(HERE, 'assets'))
ap.add_argument('--out', default=os.path.join(HERE, 'out', 'Film.blend')); ap.add_argument('--rigs', default='A,B')
ap.add_argument('--no-polish', action='store_true')
a = ap.parse_args(argv)
t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
exec(open(os.path.join(HERE, 'fxh.py')).read(), {})          # registers itself as module fxh
import fxh as m, kit, avatar
film = importlib.import_module(a.film)
avatar.configure(a.assets)
film.build_env()
m.make_sprites()
kit.make_overlays()
SKIN = {'A': (0.9, 0.9, 0.9), 'B': (0.85, 0.65, 0.45), 'C': (0.6, 0.45, 0.35), 'D': (0.95, 0.8, 0.7)}
rigs = []
for tag in a.rigs.split(','):
    r = kit.make_rig(tag, SKIN.get(tag, (0.8, 0.7, 0.6)), (0.2, 0.2, 0.22), (0.05, 0.05, 0.1), (0.1, 0.07, 0.05))
    if os.path.exists(os.path.join(a.assets, tag + '_head.mesh')): avatar.dress(r)
    rigs.append(r)
film.build_film(*rigs)
if not a.no_polish:      # no stepped poses, moving holds, breathing, spring follow-through baked on every frame, hand-held camera, focus, blur, bloom
    print('unstepped', [kit.unstep(r) for r in rigs], 'settled', [kit.settle(r, over=0.05) for r in rigs])
    for i, r in enumerate(rigs): kit.breathe(r, seed=i + 1)
    print('springs (bones baked, a key on every frame)', [kit.springs(r) for r in rigs])
    kit.handheld(); kit.focus(); kit.look()
if hasattr(film, 'finish'): film.finish()      # a film can set its own render look last
for name in ('fxh.py', 'kit.py', 'mesh_vfx.py', 'anime_vfx.py', 'avatar.py', a.film + '.py', 'remote.py'):      # the scripts travel inside the .blend
    t = bpy.data.texts.new(name); t.write(open(os.path.join(HERE, name)).read())
bpy.context.scene.frame_set(1)
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.out), compress=True)
print('BUILT %s objects=%d fx=%d in %.1fs' % (a.out, len(bpy.data.objects), len([o for o in bpy.data.objects if o.name.startswith('FX_')]), time.time() - t0))
