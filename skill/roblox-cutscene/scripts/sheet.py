#!/usr/bin/env python3
"""sheet.py - preview chosen frames without the user's Blender: render them small with Cycles (CPU)
and tile them into one image.    python sheet.py -- out/Film.blend out/sheet.jpg 20 80 263 ...
Slow (seconds per frame) and noisier than the real EEVEE render, but it catches blocked cameras,
missing effects and bad poses before anything is sent to the user's machine.  env: W=480 COLS=4 SPP=6"""
import bpy, sys, os, time
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
blend, outp = args[0], args[1]; frames = [int(a) for a in args[2:]]
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend))
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = int(os.environ.get('SPP', 6)); sc.cycles.use_denoising = False
sc.cycles.transparent_max_bounces = 24; sc.cycles.max_bounces = 2; sc.cycles.use_adaptive_sampling = False
sc.render.use_motion_blur = False
W = int(os.environ.get('W', 480)); sc.render.resolution_x = W; sc.render.resolution_y = W * 9 // 16; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'JPEG'
paths = []
for f in frames:
    t = time.time(); sc.frame_set(f); p = '/tmp/sheet_%04d.jpg' % f; sc.render.filepath = p
    bpy.ops.render.render(write_still=True); paths.append(p); print('frame', f, round(time.time() - t, 1), 's', flush=True)
from PIL import Image, ImageDraw
cols = int(os.environ.get('COLS', 4)); rows = (len(paths) + cols - 1) // cols
h = W * 9 // 16; sheet = Image.new('RGB', (cols * W, rows * h))
for i, p in enumerate(paths):
    im = Image.open(p); d = ImageDraw.Draw(im); d.text((6, 4), str(frames[i]), fill=(255, 255, 0))
    sheet.paste(im, ((i % cols) * W, (i // cols) * h))
sheet.save(outp, quality=88)
