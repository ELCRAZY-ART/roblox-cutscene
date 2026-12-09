# remote.py - helpers to run INSIDE the user's Blender (through the Blender MCP), after the film
# .blend is open. build.py stores this file in the .blend, so load it there with:
#     import bpy; exec(bpy.data.texts['remote.py'].as_string())
# It puts three functions in bpy.app.driver_namespace so later MCP calls can use them:
#     sheet(frames, name)      render chosen frames small and tile them into one JPEG to look at
#     render_start(step=15)    render the whole film as numbered MP4 parts, a few frames per timer tick
#                              (render_start(step=30, fps=60, stretch=2) for 60 fps)
#     render_status()          how far the render is
# The render runs on a timer, so the MCP call returns at once and never times out.
import bpy, os, time
import numpy as np
NS = bpy.app.driver_namespace

def _still(sc, w, h):
    sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = w; sc.render.resolution_y = h; sc.render.resolution_percentage = 100
    try: sc.render.image_settings.media_type = 'IMAGE'
    except Exception: pass
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 88

def _video(sc, w, h, fps):
    sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = w; sc.render.resolution_y = h; sc.render.resolution_percentage = 100; sc.render.fps = fps
    try: sc.render.image_settings.media_type = 'VIDEO'
    except Exception: pass
    sc.render.image_settings.file_format = 'FFMPEG'
    sc.render.ffmpeg.format = 'MPEG4'; sc.render.ffmpeg.codec = 'H264'
    sc.render.ffmpeg.constant_rate_factor = 'PERC_LOSSLESS'; sc.render.ffmpeg.ffmpeg_preset = 'GOOD'; sc.render.ffmpeg.gopsize = 12
    try: sc.render.ffmpeg.audio_codec = 'NONE'
    except Exception: pass

def sheet(frames, name='sheet.jpg', cols=4, w=640):
    """Contact sheet of frames, saved in <blend folder>/check/. Returns the path."""
    sc = bpy.context.scene; h = w * 9 // 16
    d = os.path.join(os.path.dirname(bpy.data.filepath), 'check'); os.makedirs(d, exist_ok=True)
    keep = (sc.render.resolution_x, sc.render.resolution_y, sc.render.filepath)
    _still(sc, w, h); sc.render.frame_map_old = 100; sc.render.frame_map_new = 100
    rows = (len(frames) + cols - 1) // cols
    big = np.zeros((rows * h, cols * w, 4), np.float32); big[..., 3] = 1
    tmp = os.path.join(d, '_tmp.jpg')
    for i, f in enumerate(frames):
        sc.frame_set(f); sc.render.filepath = tmp; bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(tmp, check_existing=False)
        a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a); bpy.data.images.remove(img)
        r, c = i // cols, i % cols
        big[(rows - 1 - r) * h:(rows - r) * h, c * w:(c + 1) * w] = a.reshape(h, w, 4)
    out = bpy.data.images.new('_sheet', cols * w, rows * h, alpha=False)
    out.pixels.foreach_set(big.ravel()); out.file_format = 'JPEG'
    p = os.path.join(d, name); out.save(filepath=p, quality=88); bpy.data.images.remove(out)
    sc.render.resolution_x, sc.render.resolution_y, sc.render.filepath = keep
    return p

def render_start(step=15, res=(1920, 1080), fps=30, folder='chunks', first=None, last=None, stretch=1):
    """Start rendering as <blend folder>/<folder>/part_FFFF-FFFF.mp4, `step` output frames per part.
    stretch=2 with fps=60 renders every film frame as two output frames (Blender's time stretching):
    the same film, twice as smooth. first/last are then OUTPUT frames (film frame * stretch)."""
    sc = bpy.context.scene
    sc.render.frame_map_old = 100; sc.render.frame_map_new = 100 * stretch      # Blender's time stretching (100:100 is normal speed)
    if stretch != 1 and last is None: last = sc.frame_end * stretch
    d = os.path.join(os.path.dirname(bpy.data.filepath), folder); os.makedirs(d, exist_ok=True)
    _video(sc, res[0], res[1], fps)
    st = {'next': first or sc.frame_start, 'end': last or sc.frame_end, 'step': step, 'done': [], 't0': time.time(),
          'err': None, 'finished': False, 'dir': d, 'range': (sc.frame_start, sc.frame_end)}
    NS['film_render'] = st
    def tick():
        st = NS['film_render']; sc = bpy.context.scene
        if st['next'] > st['end']:
            st['finished'] = True; st['secs'] = round(time.time() - st['t0'], 1)
            sc.frame_start, sc.frame_end = st['range']; sc.render.frame_map_old = 100; sc.render.frame_map_new = 100
            return None
        try:
            a = st['next']; b = min(a + st['step'] - 1, st['end'])
            sc.frame_start = a; sc.frame_end = b; sc.render.filepath = os.path.join(st['dir'], 'part_')
            bpy.ops.render.render(animation=True)
            st['done'].append((a, b)); st['next'] = b + 1
        except Exception as e:
            st['err'] = repr(e); return None
        return 0.3
    bpy.app.timers.register(tick, first_interval=0.5)
    return d

def render_status():
    st = NS.get('film_render', {})
    return {'next': st.get('next'), 'end': st.get('end'), 'finished': st.get('finished'), 'err': st.get('err'),
            'elapsed': round(time.time() - st.get('t0', time.time()), 1), 'dir': st.get('dir')}

NS['sheet'] = sheet; NS['render_start'] = render_start; NS['render_status'] = render_status
