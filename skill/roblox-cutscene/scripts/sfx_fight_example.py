"""sfx_fight_example.py - the sound track of the example fight, made entirely from noise and oscillators
(no samples, nothing to license). Output: out/sfx.wav, 44.1 kHz stereo, exactly as long as the film.

How to reuse it: keep the building blocks (whoosh, punch, boom, charge, hum, zap, crackle, rumble, heart,
taiko, riser, subdrop, pad, shimmer, step), delete the cue list under "the film" and write your own with
put(sound, frame, gain, pan). Frames are the Blender timeline frames, so sound and picture stay locked."""
import os; os.makedirs('out', exist_ok=True)
import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 44100; FPS = 30; DUR = 30.0
N = int(SR * DUR)
mix = np.zeros((N, 2), np.float64)
rng = np.random.default_rng(7)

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

# ------------------------------------------------------------------ building blocks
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

# ------------------------------------------------------------------ the film
# wind bed for the whole film (quieter under the loud parts)
w = varfilt(noise(DUR), 350, 420, q=1.5) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.13 * t_(DUR)) + 0.25 * np.sin(2 * np.pi * 0.37 * t_(DUR)))
put(fade(w, 1.0, 1.0), 1, 0.22)
put(fade(rumble(fr(60), 0.5, 60), 0.8, 0.6), 1, 0.6)

# 1. stand-off: stings on the two close-ups
put(whoosh(0.3, 200, 900), 38, 0.5); put(thud(0.5), 39, 0.5, 0.4)
put(whoosh(0.3, 200, 900), 49, 0.5); put(thud(0.5), 50, 0.5, -0.4)
put(charge(fr(22), 60, 180, 0.5), 42, 0.9)

# 2. dash and clash
put(whoosh(0.5, 250, 3200), 63, 1.0, -0.6); put(whoosh(0.5, 300, 3600), 64, 1.0, 0.6)
put(boom(1.4, 120, 34), 80, 1.0); put(punch(1.2), 80, 1.0); put(ring(1.3, 3100), 80, 1.0)
put(fade(hum(fr(10), 55, 0.5, 3, 0.1), 0.02, 0.1), 81, 0.5)                  # held breath during the freeze
put(whoosh(0.2, 600, 3000), 91, 0.6)
put(whoosh(0.18, 500, 2600), 93, 0.6, -0.3); put(punch(1.0, 120), 95, 0.95, 0.2)
put(whoosh(0.18, 500, 2600), 101, 0.6, 0.3); put(punch(1.0, 100), 103, 0.95, -0.2)
put(whoosh(0.22, 400, 3000), 108, 0.8); put(punch(1.3, 85, 0.4), 110, 1.0); put(boom(0.9, 100, 40, 0.7), 110, 0.7)
put(whoosh(0.5, 2400, 500), 111, 0.6, 0.6)
put(thud(0.9), 121, 0.8, 0.6); put(lp(noise(0.5), 1200) * env(0.5, 0.01, curve=4) * 0.4, 121, 0.7, 0.6)      # lands from the flip, skids

# 3. gold beam against Blue
put(charge(fr(31), 110, 700, 1.0, 1.2), 136, 0.75, 0.5)
put(boom(1.0, 160, 50), 167, 0.9, 0.4); put(zap(0.3), 167, 0.8, 0.4)
put(fade(hum(fr(49), 82, 1.0, 11, 0.5), 0.03, 0.2), 168, 0.85)               # beam
put(fade(hum(fr(49), 247, 0.6, 5, 0.15), 0.3, 0.2), 168, 0.5, -0.5)          # blue orb
put(fade(crackle(fr(49), 14, 0.5), 0.05, 0.2), 168, 0.5, -0.4)
put(whoosh(0.4, 900, 200), 216, 0.6)
put(whoosh(fr(15), 200, 2800)[::-1] * 1.0, 218, 0.9)                         # pulled in
put(fade(hum(fr(15), 262, 0.6, 9, 0.2), 0.05, 0.1), 218, 0.5, -0.4)

# 4. black flash
put(fade(hum(fr(30), 46, 1.0, 1.5, 0.05), 0.2, 0.05), 233, 0.9)              # slow-motion drone
for f in (236, 249): put(heart(), f, 0.9)
put(fade(crackle(fr(29), 16, 0.6), 0.1, 0.02), 234, 0.7, -0.2)
put(charge(fr(24), 200, 1500, 0.7, 1.5), 239, 0.5)
put(hp(noise(0.12), 3000) * env(0.12, 0.0003, curve=3) * 1.3, 263, 1.0)      # the crack
put(boom(1.2, 70, 24, 1.2), 263, 1.0); put(ring(0.9, 4200, 0.8), 263, 0.8)
put(crackle(fr(13), 40, 0.9), 263, 0.9)
put(fade(hum(fr(12), 38, 1.0, 2, 0.1), 0.01, 0.03), 264, 0.8)
put(boom(1.8, 130, 30, 1.2), 276, 1.0); put(punch(1.4, 80, 0.5), 276, 1.0); put(whoosh(0.5, 3000, 400), 277, 0.8, 0.5)
put(boom(1.1, 140, 45), 286, 0.9, 0.5)
put(bp(noise(1.2), 200, 3000) * env(1.2, 0.01, curve=3.5) * (rng.random(int(SR * 1.2)) > 0.3) * 0.6, 286, 0.8, 0.5)   # stone breaking
put(thud(1.0), 288, 0.9, 0.6); put(thud(0.7), 293, 0.6, 0.6); put(lp(noise(0.45), 900) * env(0.45, 0.01, curve=4) * 0.4, 293, 0.6, 0.6)
put(fade(rumble(fr(26), 0.6, 70), 0.1, 0.5), 300, 0.5)

# 5. Red
put(whoosh(0.6, 250, 3000), 332, 0.8, 0.6)
put(charge(fr(19), 300, 1900, 0.9, 1.4), 344, 0.7, -0.3)
put(fade(hum(fr(18), 370, 0.5, 13, 0.3), 0.05, 0.03), 345, 0.5, -0.3)
put(sweep(0.18, 2400, 300, 'saw') * env(0.18, 0.001, curve=5) * 0.5, 363, 0.9); put(whoosh(0.15, 800, 4000), 363, 0.8)
put(boom(1.7, 150, 30, 1.2), 366, 1.0, 0.2); put(ring(0.8, 2600, 0.6), 366, 0.6)
put(whoosh(0.7, 2600, 300), 368, 0.6, 0.7)
put(thud(1.0), 386, 0.8, 0.6); put(thud(0.6), 394, 0.6, 0.6); put(lp(noise(0.6), 1000) * env(0.6, 0.01, curve=4) * 0.4, 394, 0.7, 0.6)

# 6. Hollow Purple
put(charge(fr(120), 70, 420, 1.0, 0.8), 416, 0.75, 0.6)                      # the gold orb in the distance
put(fade(hum(fr(63), 247, 0.7, 5, 0.15), 0.4, 0.05), 426, 0.95, -0.6)        # blue
put(fade(hum(fr(63), 370, 0.7, 13, 0.3), 0.4, 0.05), 426, 0.9, 0.6)          # red
put(charge(fr(40), 150, 900, 0.8), 449, 0.5)
put(whoosh(fr(10), 300, 4000), 479, 0.9)
put(boom(1.5, 90, 26, 1.1), 489, 1.0); put(ring(1.4, 1900, 0.9), 489, 0.8); put(zap(0.35, 1.0), 489, 0.9)
put(fade(hum(fr(47), 61, 1.0, 3, 0.35), 0.05, 0.05), 489, 0.85)              # purple: low and wrong
put(fade(hum(fr(47), 61 * 1.414, 0.6, 4.3, 0.1), 0.3, 0.05), 489, 0.6)
put(fade(crackle(fr(47), 22, 0.7), 0.1, 0.05), 489, 0.6)
put(charge(fr(30), 120, 1200, 1.0, 1.5), 506, 0.7)
put(boom(2.0, 110, 24, 1.3), 536, 1.0); put(hp(noise(0.1), 2500) * env(0.1, 0.0003, curve=3), 536, 0.9)
put(fade(rumble(fr(64), 1.0, 130), 0.05, 0.05), 536, 0.9)                    # the sphere tearing along the ground
put(fade(hum(fr(64), 55, 1.0, 6, 0.5), 0.05, 0.03), 536, 0.7)
put(fade(varfilt(noise(fr(64)), 400, 2400, q=2), 0.05, 0.03) * 0.5, 536, 0.6)
put(boom(1.0, 160, 50), 541, 0.8, 0.6); put(fade(hum(fr(59), 82, 1.0, 11, 0.5), 0.03, 0.05), 541, 0.6, 0.5)
put(boom(2.4, 100, 22, 1.4), 600, 1.0); put(ring(1.5, 2300, 0.8), 600, 0.7)
put(fade(rumble(fr(45), 0.9, 80), 0.02, 1.2), 600, 0.8)

# 7. the falling sun
put(whoosh(0.9, 200, 1800), 642, 0.7, 0.5)
put(fade(hum(fr(72), 49, 1.0, 2.2, 0.2), 1.2, 0.05), 646, 0.7)
put(charge(fr(72), 55, 330, 1.0, 0.7), 646, 0.75)
put(thud(0.6), 680, 0.5); put(thud(0.6), 700, 0.5)
put(whoosh(0.6, 300, 3500), 716, 1.0)
x = sweep(fr(44), 1500, 180, 'sine', 0.8) * 0.3 + varfilt(noise(fr(44)), 3000, 300, q=2.5) * 0.6   # falling
put(x * swell(fr(44), 0.92, 1.5), 718, 0.9)
put(fade(rumble(fr(44), 1.0, 110), 0.3, 0.02), 718, 0.7)
for f in (724, 739, 752): put(heart(), f, 0.8)
# silence, then everything
put(hp(noise(0.15), 2000) * env(0.15, 0.0003, curve=3) * 1.2, 765, 1.0)
put(boom(4.5, 85, 18, 1.6), 765, 1.0)
put(boom(3.0, 55, 20, 1.3, crack=False), 772, 0.9, -0.3); put(boom(3.0, 60, 22, 1.2, crack=False), 781, 0.8, 0.3)
r = rumble(fr(136), 1.0, 75) * np.exp(-1.3 * np.linspace(0, 1, int(SR * fr(136))))
put(fade(r, 0.02, 1.0), 765, 1.0)
put(fade(varfilt(noise(fr(110)), 900, 200, q=1.5), 0.3, 2.5) * 0.5, 770, 0.55)             # the wind coming back


# ------------------------------------------------------------------ v2: drums, risers, sub drops, a pad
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

# a low pad under the whole fight: A minor, then something sourer for Hollow Purple, then the sun
put(fade(pad(fr(232), (55, 82.4, 110, 130.8), 1.0), 2.0, 1.0), 1, 0.22)
put(fade(pad(fr(188), (55, 82.4, 110, 164.8), 1.0), 0.5, 0.5), 233, 0.24)
put(fade(pad(fr(220), (51.9, 77.8, 110, 155.6), 1.0), 1.0, 0.5), 421, 0.30)
put(fade(pad(fr(120), (49, 73.4, 98, 138.6), 1.0), 1.0, 0.1), 641, 0.34)
# drums: a pulse that tightens toward each hit
for f in (61, 66, 70, 73, 76, 78): put(taiko(0.8), f, 0.7)
for f in (92, 94, 98, 100, 102, 106, 108): put(rim(0.8), f, 0.5, 0.2 if f % 4 else -0.2)
for f in (136, 146, 156, 162, 165): put(taiko(0.7, 80), f, 0.55)
for f in (300, 312, 322): put(taiko(0.6, 75), f, 0.5)
for f in range(333, 364, 5): put(taiko(0.7, 100), f, 0.55); put(rim(0.6), f + 2, 0.4)
for f in (421, 436, 450, 460, 470, 478, 484): put(taiko(0.8, 70), f, 0.6)
for f in range(506, 536, 4): put(taiko(0.7 + (f - 506) / 100, 85), f, 0.6)
for f in range(541, 598, 4): put(taiko(0.9, 90), f, 0.55); put(rim(0.6), f + 2, 0.35)
for f in (641, 660, 680, 700): put(taiko(1.0, 60, 0.9), f, 0.7)
# risers into the big moments, and weight under them when they land
for f0, f1, g in ((66, 80, 0.5), (252, 263, 0.6), (356, 366, 0.5), (474, 489, 0.6), (524, 536, 0.7), (590, 600, 0.6), (700, 718, 0.5)):
    put(riser(fr(f1 - f0), g), f0, 0.8)
for f, g in ((80, 0.8), (263, 1.0), (276, 0.9), (366, 0.9), (489, 0.8), (536, 0.9), (600, 1.0), (765, 1.2)):
    put(subdrop(1.8, 72, 26, g), f, 0.9)
# glints: the eye close-up, orbs being born, the flare frames
put(riser(fr(6), 0.5, 800, 7000), 239, 0.6); put(taiko(1.0, 55, 0.8), 245, 0.8); put(shimmer(fr(10), 2400), 245, 0.6)
put(shimmer(fr(40), 1900), 162, 0.5, -0.5); put(shimmer(fr(20), 2600), 344, 0.5, -0.3)
put(shimmer(fr(60), 1700), 426, 0.45, -0.6); put(shimmer(fr(60), 2300), 427, 0.45, 0.6); put(shimmer(fr(45), 1300), 490, 0.5)
put(shimmer(fr(70), 1100), 646, 0.45)


# ------------------------------------------------------------------ v3: feet. Runs, walks, hops and landings are heard
def step(g=1.0, heavy=False):
    d = 0.11 if not heavy else 0.16
    x = lp(noise(d), 700 if heavy else 1100) * env(d, 0.001, curve=7) * 1.1 + sweep(d, 120, 55) * env(d, 0.001, curve=8) * (0.9 if heavy else 0.5)
    return np.tanh(x) * 0.6 * g
for i, f in enumerate(np.arange(64, 77, 4.5)):                       # both fighters sprint in
    put(step(0.9), int(f), 0.55, -0.6); put(step(0.9), int(f) + 2, 0.55, 0.6)
for i, f in enumerate(np.arange(335, 364, 4.5)): put(step(0.9), int(f), 0.5, 0.7 - i * 0.12)      # the long run-in, getting closer
for i, f in enumerate(np.arange(292, 328, 6.5)): put(step(0.6), int(f), 0.35, -0.4)                # A walks up
put(step(1.0, True), 120, 0.6, -0.3); put(step(1.0, True), 128, 0.6, -0.5); put(whoosh(0.2, 300, 1500), 113, 0.4, -0.3); put(whoosh(0.2, 300, 1500), 121, 0.4, -0.4)   # two hops back
put(whoosh(0.35, 500, 2600), 111, 0.5, 0.5)                          # the flip
put(whoosh(0.4, 700, 300), 312, 0.3, 0.6); put(step(0.8, True), 322, 0.4, 0.6)                     # getting back up
put(thud(0.8), 608, 0.6, 0.6); put(whoosh(1.2, 200, 900), 622, 0.35, 0.6)                          # knocked flat, then lifting off

# ------------------------------------------------------------------ master
# near-silence just before the nuke (752-764) and fade to black at the end
g = np.ones(N)
def ramp(f0, f1, a, b):
    i0, i1 = int((f0 - 1) / FPS * SR), int((f1 - 1) / FPS * SR); g[i0:i1] = np.linspace(a, b, i1 - i0)
ramp(752, 760, 1.0, 0.03); ramp(760, 765, 0.03, 0.03); ramp(765, 766, 0.03, 1.0)
ramp(869, 899, 1.0, 0.0); g[int(898 / FPS * SR):] = 0
mix *= g[:, None]
mix = hp(mix.T, 25).T
# a short hall so the hits sit in one space (the same decaying noise, different per ear)
irn = int(SR * 1.4); tt = np.arange(irn) / SR
wet = np.zeros_like(mix)
for ch in range(2):
    ir = rng.standard_normal(irn) * np.exp(-tt * 4.2); ir[:int(SR * 0.012)] = 0; ir = lp(hp(ir, 180), 6000); ir /= np.sqrt((ir ** 2).sum())
    wet[:, ch] = signal.fftconvolve(mix[:, ch], ir)[:N]
mix = mix + 0.22 * wet
peak = np.percentile(np.abs(mix), 99.9)
mix = np.tanh(mix / peak * 1.25) * 0.92
wavfile.write('out/sfx.wav', SR, (mix * 32767).astype(np.int16))
print('sfx ok', mix.shape, 'peak', float(np.abs(mix).max()), 'rms', float(np.sqrt((mix ** 2).mean())))
