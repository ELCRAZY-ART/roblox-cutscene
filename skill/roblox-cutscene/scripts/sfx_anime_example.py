"""sfx_anime_example.py - sound for film_anime_example.py (22 s). Run from the project folder:
    python sfx_anime_example.py        -> out/sfx.wav
Golden lightning crackles and cracks, the barrier rings, blue hums and sucks air in, red bangs,
red and blue together hum in two keys until they merge into one deep purple drone, and the vortex roars."""
import numpy as np
import sfxlib as s
from sfxlib import put, fr, fade

s.init(22.0)
rng = np.random.default_rng(5)
HIT = 536

def wind(d, g=1.0, f0=250, f1=900):
    x = s.varfilt(s.noise(d), f0, f1, q=2.0) * 1.2 + s.sweep(d, f0 * 0.9, f1 * 0.7) * 0.12 * (0.5 + 0.5 * np.sin(2 * np.pi * 3.1 * s.t_(d)))
    return x * s.swell(d, 0.85, 1.4) * 1.7 * g
def crackbang(g=1.0):
    return (s.hp(s.noise(0.09), 2500) * s.env(0.09, 0.0003, curve=3) * 1.2)[: int(s.SR * 0.09)] * g
def suck(d, g=1.0):                                     # air pulled in: a reversed whoosh
    return s.whoosh(d, 2600, 260, g)[::-1].copy()
def skid(d=0.45, g=1.0):
    x = s.bp(s.noise(d), 900, 4200) * s.env(d, 0.01, curve=2.2); return x * 0.6 * g
def chime(f=1500.0, d=1.2, g=1.0):
    t = s.t_(d); x = sum(np.sin(2 * np.pi * f * k * 1.003 ** k * t) / k for k in (1, 2, 3, 4.2))
    return x * s.env(d, 0.002, curve=4) * 0.18 * g

# 1. night
put(fade(s.pad(4.0, [55, 82.5, 110], 0.5), 0.8, 1.2), 1, 0.7)
put(wind(4.0, 0.25, 180, 500), 1, 0.6, -0.2); put(s.heart(0.8), 44, 0.6)
# 2. the sprint
for i, f in enumerate(range(64, 112, 5)): put(s.step(0.9), f, 0.32 + 0.02 * i, 0.15 if i % 2 else -0.15)
put(s.whoosh(0.35, 400, 2400), 88, 0.7, 0.5); put(skid(0.5), 112, 0.9); put(s.thud(0.6), 113, 0.5)
# 3. golden lightning
put(s.charge(2.6, 70, 480, 0.8), 124, 0.7); put(s.riser(2.4, 0.5, 300, 6000), 128, 0.45)
put(fade(s.crackle(3.0, 24, 0.9), 0.2, 0.3), 128, 0.7)
for f in range(130, 212, 5): put(crackbang(rng.uniform(0.5, 1.0)), int(f + rng.integers(0, 3)), 0.55, rng.uniform(-0.6, 0.6))
for f in (150, 163, 177, 190): put(s.zap(0.16, 1.0), f, 0.6, rng.uniform(-0.4, 0.4))
put(s.boom(1.4, 110, 30), 200, 1.0); put(crackbang(1.2), 200, 0.9); put(s.ring(1.0, 3800, 0.6), 200, 0.35)
# 4. flash step, the barrier
put(s.zap(0.2, 1.2), 216, 0.9); put(s.whoosh(0.18, 800, 5000), 217, 0.9, -0.4)
put(s.punch(1.3, 90), 220, 1.0); put(s.ring(1.6, 2300, 1.0), 220, 0.6); put(chime(1180, 1.6), 220, 0.6); put(s.boom(1.0, 120, 40), 220, 0.6)
put(fade(s.crackle(1.0, 30, 0.8), 0.05, 0.3), 221, 0.5)
put(s.whoosh(0.3, 300, 1800), 255, 0.7); put(s.thud(0.9), 256, 0.8); put(skid(0.4), 262, 0.7)
# 5. blue
put(s.hum(2.6, 82, 0.9, wob=5, rough=0.2), 276, 0.6, -0.1); put(chime(990, 1.2), 276, 0.45)
put(suck(1.6, 1.0), 292, 0.8); put(suck(1.2, 0.8), 316, 0.7, 0.3)
for f in range(296, 340, 6): put(s.thud(0.25), int(f + rng.integers(0, 4)), 0.25, rng.uniform(-0.5, 0.5))
put(s.whoosh(0.9, 200, 1500), 318, 0.7, 0.4)
# 6. red
put(s.charge(0.4, 150, 600, 0.7), 341, 0.5, 0.2)
put(s.boom(1.6, 95, 26), 352, 1.0); put(s.punch(1.4, 80), 352, 0.9); put(crackbang(1.0), 352, 0.7)
put(s.whoosh(0.8, 2000, 300), 356, 0.6, 0.5); put(s.thud(1.0), 380, 0.8, 0.6); put(skid(0.6), 382, 0.5, 0.6)
# 7. purple
put(s.hum(1.9, 82, 0.8, wob=5, rough=0.2), 408, 0.45, 0.55); put(s.hum(1.9, 123, 0.8, wob=7, rough=0.3), 410, 0.45, -0.55)
put(s.riser(0.6, 0.8, 400, 7000), 446, 0.55); put(suck(0.5, 1.0), 450, 0.7)
put(s.subdrop(1.6, 80, 26), 460, 0.9); put(s.shimmer(2.0, 2200, 1.0), 460, 0.5); put(chime(1320, 2.0), 460, 0.6)
put(s.hum(2.2, 55, 1.0, wob=3, rough=0.35), 466, 0.7); put(s.pad(2.0, [55, 82.5, 103.8], 0.6), 470, 0.5)
put(fade(s.crackle(1.5, 14, 0.6), 0.1, 0.3), 476, 0.4)
put(s.heart(0.9), 508, 0.6); put(s.heart(0.9), 516, 0.6)
# 8. fire
put(wind(1.6, 1.0, 120, 700), 521, 0.9); put(s.charge(0.5, 60, 300, 1.0), 521, 0.7); put(s.whoosh(0.5, 200, 3000), 523, 0.9)
put(s.boom(2.6, 80, 22), HIT, 1.0); put(s.subdrop(2.2, 60, 20), HIT, 0.9); put(crackbang(1.4), HIT, 0.9)
put(s.rumble(2.5, 0.9), HIT + 4, 0.7); put(fade(s.crackle(1.0, 26, 0.8), 0.02, 0.4), HIT, 0.5)
put(s.shimmer(3.0, 1900, 0.8), 576, 0.4)
# 9. after
put(fade(s.pad(2.6, [55, 82.5, 110], 0.5), 0.5, 1.4), 590, 0.55); put(chime(880, 2.0), 610, 0.35)

s.master('out/sfx.wav', quiet=[(HIT - 4, HIT)], fade_out=(642, 660))
