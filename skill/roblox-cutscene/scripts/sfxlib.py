"""sfxlib.py - sound builders for cutscenes: every sound is synthesized from noise and oscillators
(no samples, nothing to license).

    import sfxlib as s
    s.init(8.0)                          # length of the film in seconds
    s.put(s.boom(1.6), 186, 1.0)         # a sound on film frame 186 (frames are 30 fps timeline frames)
    s.master('out/sfx.wav', quiet=[(752, 765)], fade_out=(869, 899))

Builders: whoosh punch boom thud ring charge hum zap crackle rumble fade heart taiko rim riser subdrop
pad shimmer step. Helpers: noise lp hp bp env swell sweep varfilt, fr(frames) -> seconds."""
import os
import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 44100; FPS = 30; DUR = 30.0
N = int(SR * DUR)
mix = np.zeros((N, 2), np.float64)
rng = np.random.default_rng(7)

def init(duration, fps=30, seed=7):
    """Start an empty track `duration` seconds long."""
    global DUR, N, mix, FPS, rng
    DUR = float(duration); FPS = fps; N = int(SR * DUR); mix = np.zeros((N, 2), np.float64); rng = np.random.default_rng(seed)

def t_(d): return np.arange(int(SR * d)) / SR
def noise(d): return rng.standard_normal(int(SR * d))
def lp(x, fc, order=2):
    b, a = signal.butter(order, min(fc, SR * 0.45) / (SR / 2), 'low'); return signal.lfilter(b, a, x)
def hp(x, fc, order=2):
    b, a = signal.butter(order, fc / (SR / 2), 'high'); return signal.lfilter(b, a, x)
def bp(x, f0, f1, order=2):
    b, a = signal.butter(order, [f0 / (SR / 2), min(f1, SR * 0.45) / (SR / 2)], 'band'); return signal.lfilter(b, a, x)
def env(d, a=0.005, r=None, curve=3.0):
    """Fast attack, exponential-ish decay over the whole length."""
    n = int(SR * d); t = np.arange(n) / n
    e = np.exp(-curve * t) * (1 - t) ** 0.5
    na = max(1, int(SR * a)); e[:na] *= np.linspace(0, 1, na)
    return e
def swell(d, up=0.8, curve=2.0):
    n = int(SR * d); t = np.arange(n) / n
    e = np.where(t < up, (t / up) ** curve, np.clip(1 - (t - up) / (1 - up), 0, 1) ** 1.5)
    return e
def sweep(d, f0, f1, shape='sine', curve=1.0):
    n = int(SR * d); t = np.arange(n) / n
    f = f0 * (f1 / f0) ** (t ** curve)
    ph = 2 * np.pi * np.cumsum(f) / SR
    if shape == 'sine': return np.sin(ph)
    if shape == 'saw': return 2 * ((ph / (2 * np.pi)) % 1) - 1
    if shape == 'square': return np.sign(np.sin(ph))
    return np.sin(ph)
def varfilt(x, f0, f1, q=4.0, blocks=64):
    """Band-pass whose centre glides from f0 to f1 (block-wise)."""
    out = np.zeros_like(x); n = len(x); bs = max(256, n // blocks); zi = None
    for i in range(0, n, bs):
        k = i / max(1, n - 1); fc = f0 * (f1 / f0) ** k
        lo = max(30, fc / (1 + 1 / q)); hi = min(SR * 0.45, fc * (1 + 1 / q))
        sos = signal.butter(2, [lo / (SR / 2), hi / (SR / 2)], 'band', output='sos')
        if zi is None: zi = signal.sosfilt_zi(sos) * 0
        seg, zi = signal.sosfilt(sos, x[i:i + bs], zi=zi)
        out[i:i + bs] = seg
    return out
def put(x, frame, gain=1.0, pan=0.0):
    """Add a mono sound at a film frame. pan -1 left .. +1 right."""
    i = int((frame - 1) / FPS * SR)
    if i >= N: return
    x = x[:N - i] * gain
    l = np.cos((pan + 1) * np.pi / 4); r = np.sin((pan + 1) * np.pi / 4)
    mix[i:i + len(x), 0] += x * l * 1.414; mix[i:i + len(x), 1] += x * r * 1.414
def fr(n): return n / FPS
def whoosh(d=0.4, f0=300, f1=2500, g=1.0):
    x = varfilt(noise(d), f0, f1, q=2.5); return x * swell(d, 0.55, 1.6) * g * 0.9
def punch(g=1.0, body=110, d=0.28):
    x = sweep(d, body * 2.2, body * 0.45) * env(d, 0.001, curve=7) * 1.2
    x[:int(SR * 0.05)] += bp(noise(0.05), 800, 5000) * env(0.05, 0.0005, curve=5) * 0.9
    x += lp(noise(d), 500) * env(d, 0.002, curve=9) * 0.6
    return np.tanh(x * 1.6) * g
def boom(d=1.6, f0=95, f1=28, g=1.0, crack=True):
    x = sweep(d, f0, f1, curve=0.6) * env(d, 0.003, curve=3.2) * 1.3
    x += lp(noise(d), 240, 3) * env(d, 0.004, curve=2.6) * 1.6
    x += bp(noise(d), 300, 2400) * env(d, 0.004, curve=6) * 0.5
    if crack: x[:int(SR * 0.08)] += hp(noise(0.08), 2500) * env(0.08, 0.0005, curve=4) * 0.8
    return np.tanh(x * 1.5) * g
def thud(g=1.0): return punch(g, body=70, d=0.35) * 0.8
def ring(d=1.2, f=3400, g=1.0):
    x = (np.sin(2 * np.pi * f * t_(d)) + 0.5 * np.sin(2 * np.pi * f * 1.503 * t_(d))) * env(d, 0.002, curve=3.5)
    return x * 0.25 * g
def charge(d, f0=90, f1=520, g=1.0, bright=1.0):
    x = sweep(d, f0, f1, 'saw', 1.6) * 0.35 + sweep(d, f0 * 1.5, f1 * 1.51, 'sine', 1.6) * 0.5
    x = lp(x, 2600) * (1 + 0.35 * np.sin(2 * np.pi * np.linspace(6, 22, len(x)) * t_(d)))
    x += varfilt(noise(d), 500, 5000 * bright, q=3) * 0.35
    return x * swell(d, 0.97, 1.8) * 0.55 * g
def hum(d, f=110, g=1.0, wob=7.0, rough=0.3):
    t = t_(d); x = np.zeros_like(t)
    for k, a in ((1, 1.0), (2, 0.5), (3, 0.33), (5, 0.18)):
        x += a * np.sin(2 * np.pi * f * k * t + 0.6 * np.sin(2 * np.pi * wob * t))
    x += bp(noise(d), f * 6, f * 22) * rough
    n = len(x); e = np.ones(n); k = int(SR * 0.04); e[:k] = np.linspace(0, 1, k); k2 = int(SR * 0.12); e[-k2:] = np.linspace(1, 0, k2)
    return np.tanh(x * 0.9) * e * 0.33 * g
def zap(d=0.16, g=1.0):
    n = int(SR * d); x = hp(noise(d), 1800) * (rng.random(n) > 0.55)
    x = x * env(d, 0.0005, curve=4) + sweep(d, 2600, 500, 'square') * env(d, 0.0005, curve=9) * 0.25
    return x * 0.7 * g
def crackle(d, rate=18, g=1.0):
    x = np.zeros(int(SR * d))
    for _ in range(int(d * rate)):
        z = zap(rng.uniform(0.03, 0.12), rng.uniform(0.4, 1.0)); i = rng.integers(0, max(1, len(x) - len(z)))
        x[i:i + len(z)] += z[:len(x) - i]
    return x * g
def rumble(d, g=1.0, fc=90):
    x = lp(noise(d), fc, 3) * 3.0 + 0.6 * np.sin(2 * np.pi * 38 * t_(d) + 3 * lp(noise(d), 4))
    return np.tanh(x) * g * 0.6
def fade(x, a=0.05, r=0.3):
    n = len(x); ka = int(SR * a); kr = int(SR * r); e = np.ones(n)
    e[:ka] = np.linspace(0, 1, ka); e[-kr:] = np.linspace(1, 0, kr); return x * e
def heart(g=1.0):
    a = sweep(0.16, 85, 38) * env(0.16, 0.004, curve=5); b = sweep(0.14, 70, 34) * env(0.14, 0.004, curve=5) * 0.7
    x = np.zeros(int(SR * 0.5)); x[:len(a)] += a; i = int(SR * 0.2); x[i:i + len(b)] += b
    return x * 1.4 * g
def taiko(g=1.0, f0=95, d=0.55):
    x = sweep(d, f0 * 1.9, f0 * 0.55, curve=0.5) * env(d, 0.002, curve=5.5) * 1.4
    x[:int(SR * 0.03)] += bp(noise(0.03), 500, 3500) * env(0.03, 0.0005, curve=4) * 0.7
    return np.tanh(x * 1.3) * g
def rim(g=1.0):
    return bp(noise(0.06), 1500, 6000) * env(0.06, 0.0005, curve=6) * 0.5 * g
def riser(d, g=1.0, f0=200, f1=5000):
    x = varfilt(noise(d), f0, f1, q=3) * 0.8 + sweep(d, 110, 660, 'saw', 2.0) * 0.12
    return x * swell(d, 0.985, 2.4) * g
def subdrop(d=1.6, f0=70, f1=27, g=1.0):
    return sweep(d, f0, f1, curve=0.5) * env(d, 0.01, curve=2.2) * 1.2 * g
def pad(d, freqs, g=1.0, wob=0.3):
    t = t_(d); x = np.zeros_like(t)
    for i, fq in enumerate(freqs):
        x += np.sin(2 * np.pi * fq * t + 0.8 * np.sin(2 * np.pi * (wob + i * 0.07) * t)) + 0.35 * np.sin(2 * np.pi * fq * 2.005 * t)
    return lp(x, 900) / len(freqs) * g
def shimmer(d, f=1800, g=1.0):
    t = t_(d); x = sum(np.sin(2 * np.pi * f * k * t + rng.uniform(0, 6)) * (0.6 ** i) for i, k in enumerate((1, 1.5, 2.01, 2.99)))
    return x * swell(d, 0.5, 1.2) * (0.6 + 0.4 * np.sin(2 * np.pi * 11 * t)) * 0.12 * g
def step(g=1.0, heavy=False):
    d = 0.11 if not heavy else 0.16
    x = lp(noise(d), 700 if heavy else 1100) * env(d, 0.001, curve=7) * 1.1 + sweep(d, 120, 55) * env(d, 0.001, curve=8) * (0.9 if heavy else 0.5)
    return np.tanh(x) * 0.6 * g

def master(path, quiet=(), fade_out=None, reverb=0.22):
    """Finish the track: optional near-silent stretches [(f0, f1)] (film frames), a fade to nothing
    over fade_out=(f0, f1), a short hall, a soft limiter. Writes a 16-bit stereo WAV."""
    global mix
    g = np.ones(N)
    def seg(f0, f1, a, b):
        i0, i1 = max(int((f0 - 1) / FPS * SR), 0), min(int((f1 - 1) / FPS * SR), N)
        if i1 > i0: g[i0:i1] = np.linspace(a, b, i1 - i0)
    for f0, f1 in quiet:
        k = max(2, (f1 - f0) // 2); seg(f0, f0 + k, 1.0, 0.03); seg(f0 + k, f1, 0.03, 0.03); seg(f1, f1 + 1, 0.03, 1.0)
    if fade_out:
        seg(fade_out[0], fade_out[1], 1.0, 0.0); g[min(int((fade_out[1] - 1) / FPS * SR), N):] = 0
    out = hp((mix * g[:, None]).T, 25).T
    if reverb > 0:
        irn = int(SR * 1.4); tt = np.arange(irn) / SR; wet = np.zeros_like(out)
        for ch in range(2):
            ir = rng.standard_normal(irn) * np.exp(-tt * 4.2); ir[:int(SR * 0.012)] = 0; ir = lp(hp(ir, 180), 6000); ir /= np.sqrt((ir ** 2).sum())
            wet[:, ch] = signal.fftconvolve(out[:, ch], ir)[:N]
        out = out + reverb * wet
    peak = np.percentile(np.abs(out), 99.9) or 1.0
    out = np.tanh(out / peak * 1.25) * 0.92
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    wavfile.write(path, SR, (out * 32767).astype(np.int16))
    print('sfx', path, round(N / SR, 2), 's peak', round(float(np.abs(out).max()), 3))
