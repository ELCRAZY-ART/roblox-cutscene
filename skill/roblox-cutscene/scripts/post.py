#!/usr/bin/env python3
"""post.py - finish a cutscene: join rendered parts, add cinematic bars and impact frames, mux the sound.

    python post.py --chunks DIR --out film.mp4 [--audio sfx.wav] [--fps 30]
                   [--bars 80-90,233-275] [--impact 80,263,366] [--crf 21] [--size 1920x1080] [--stretch 2]

--chunks  folder of part_0001-0030.mp4 ... as written by the chunked render (sorted by name)
--bars    frame ranges that get black letterbox bars (freeze frames, slow motion). They slide in.
--impact  frames where a hit lands. The two frames before each one become a black-and-white
          flicker (high contrast, then negative): the classic anime impact frame.
--stretch output frames per film frame (2 for a 60 fps render of a 30 fps film; --fps is the OUTPUT rate).
Frames are 1-based film frames, the same numbers used in the Blender timeline.
"""
import argparse, glob, os, subprocess, sys, tempfile

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chunks', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--audio'); ap.add_argument('--fps', type=int, default=30)
    ap.add_argument('--bars', default=''); ap.add_argument('--impact', default='')
    ap.add_argument('--crf', type=int, default=21); ap.add_argument('--size', default='1920x1080')
    ap.add_argument('--bar', type=float, default=0.122, help='bar height as a fraction of the frame height')
    ap.add_argument('--stretch', type=int, default=1)
    a = ap.parse_args()
    parts = sorted(glob.glob(os.path.join(a.chunks, 'part_*.mp4')))
    if not parts: sys.exit('no part_*.mp4 in ' + a.chunks)
    W, H = [int(v) for v in a.size.split('x')]; fps = a.fps
    tmp = tempfile.mkdtemp()
    lst = os.path.join(tmp, 'list.txt'); open(lst, 'w').write(''.join("file '%s'\n" % os.path.abspath(p) for p in parts))
    raw = os.path.join(tmp, 'raw.mp4')
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', raw])

    chain = []
    hits = [int(v) for v in a.impact.split(',') if v.strip()]
    if hits:
        s = a.stretch      # film frame F is shown on output indices s*F-1 .. s*F+s-2 (0-based)
        both = '+'.join('between(n,%d,%d)' % (s * (f - 2) - 1, s * (f - 1) + s - 2) for f in hits)      # film frames f-2 and f-1
        neg = '+'.join('between(n,%d,%d)' % (s * (f - 1) - 1, s * (f - 1) + s - 2) for f in hits)
        chain += ["hue=s=0:enable='%s'" % both, "eq=contrast=2.6:brightness=0.02:enable='%s'" % both, "negate=enable='%s'" % neg]
    vf = '[0:v]' + (','.join(chain) if chain else 'null') + '[v0]'
    ranges = [tuple(int(x) for x in r.split('-')) for r in a.bars.split(',') if r.strip()]
    if ranges:
        bh = int(H * a.bar) // 2 * 2
        s = a.stretch
        p = ['clip((t-%.3f)/0.1,0,1)*clip((%.3f-t)/0.1,0,1)' % ((s * f0 - 1) / fps, (s * f1 + s - 1) / fps) for f0, f1 in ranges]
        P = p[0]
        for q in p[1:]: P = 'max(%s,%s)' % (P, q)
        vf += (";color=c=black:s=%dx%d:r=%d[b1];color=c=black:s=%dx%d:r=%d[b2];"
               "[v0][b1]overlay=x=0:y='-%d+%d*(%s)':shortest=1[v1];[v1][b2]overlay=x=0:y='%d-%d*(%s)':shortest=1,format=yuv420p[v]"
               % (W, bh, fps, W, bh, fps, bh, bh, P, H, bh, P))
    else:
        vf += ';[v0]format=yuv420p[v]'
    fc = os.path.join(tmp, 'fc.txt'); open(fc, 'w').write(vf)
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', raw]
    if a.audio: cmd += ['-i', a.audio]
    cmd += ['-filter_complex_script', fc, '-map', '[v]']
    if a.audio: cmd += ['-map', '1:a', '-c:a', 'aac', '-b:a', '192k', '-shortest']
    cmd += ['-c:v', 'libx264', '-preset', 'slow', '-crf', str(a.crf), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', a.out]
    subprocess.check_call(cmd)
    print('wrote', a.out, round(os.path.getsize(a.out) / 1e6, 1), 'MB,', len(parts), 'parts')

if __name__ == '__main__':
    main()
