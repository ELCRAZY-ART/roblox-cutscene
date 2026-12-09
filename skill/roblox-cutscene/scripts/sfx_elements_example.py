"""sfx_elements_example.py - sound for film_elements_example.py (40 s). Run from the project folder:
    python sfx_elements_example.py        -> out/sfx.wav
Each ability has its own voice: fire roars, lightning cracks, blades ring, ice splinters, wind howls,
magma rumbles, and the sky spear gets the only real silence in the film just before it lands."""
import numpy as np
import sfxlib as s
from sfxlib import put, fr, fade

s.init(40.0)
rng = np.random.default_rng(3)
HIT = 986

# ---- a few voices this film needs on top of the library
def ping(f=1800.0, d=0.5, g=1.0):                       # a blade of light appearing
    t = s.t_(d); x = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2.01 * t) + 0.25 * np.sin(2 * np.pi * f * 3.02 * t)
    return x * s.env(d, 0.002, curve=5) * 0.22 * g
def fire(d, g=1.0):                                     # a steady burn
    x = s.bp(s.noise(d), 150, 1400) * (0.6 + 0.4 * s.lp(np.abs(s.noise(d)), 9) * 3) + s.lp(s.noise(d), 120, 3) * 1.5
    return fade(np.tanh(x * 0.8), 0.15, 0.25) * 0.5 * g
def icecrack(g=1.0, d=0.3):                             # ice splitting
    x = s.hp(s.noise(d), 3500) * (rng.random(int(s.SR * d)) > 0.6) * s.env(d, 0.0005, curve=5)
    return (x + ping(3100, d, 0.8)[:len(x)]) * 0.7 * g
def wind(d, g=1.0, f0=250, f1=900):                     # a gale with a howl in it
    x = s.varfilt(s.noise(d), f0, f1, q=2.0) * 1.2 + s.sweep(d, f0 * 0.9, f1 * 0.7) * 0.12 * (0.5 + 0.5 * np.sin(2 * np.pi * 3.1 * s.t_(d)))
    return x * s.swell(d, 0.85, 1.4) * 1.7 * g
def crackbang(g=1.0):                                   # thunder, close
    return (s.hp(s.noise(0.09), 2500) * s.env(0.09, 0.0003, curve=3) * 1.2)[: int(s.SR * 0.09)] * g
def steps(f0, f1, every=4.5, g=0.5, pan=0.0, heavy=False):
    for i, f in enumerate(np.arange(f0, f1, every)): put(s.step(0.9, heavy), int(f), g, pan + (0.1 if i % 2 else -0.1))

# ---- the night
put(fade(s.pad(40.0, (49, 73.4, 98, 146.8), 1.0), 2.0, 1.5), 1, 0.26)
put(fade(s.varfilt(s.noise(40.0), 320, 420, q=1.5), 2.0, 1.5), 1, 0.13)

# 1. stand-off
put(fire(fr(60), 0.7), 34, 0.5, 0.5); put(s.whoosh(0.3, 200, 900), 34, 0.4, 0.5); put(s.taiko(0.9, 60, 0.8), 35, 0.6)
put(fade(s.crackle(fr(22), 26, 0.7), 0.05, 0.1), 54, 0.6, -0.5); put(s.zap(0.25), 54, 0.6, -0.5); put(s.taiko(0.9, 60, 0.8), 55, 0.6)
# 2. fire meteors
put(s.whoosh(0.25, 300, 1500), 78, 0.4, 0.6); put(s.step(1.0, True), 88, 0.5, 0.6)
for i, f in enumerate((96, 108, 120, 132, 146)):
    put(s.whoosh(0.45, 400, 2400), f, 0.7, 0.6 - i * 0.2); put(fade(fire(fr(13), 0.9), 0.03, 0.05), f, 0.5, 0.4 - i * 0.2)
    put(s.boom(1.5, 120, 32, 1.0), f + 13, 0.85, -0.6 + i * 0.25); put(s.subdrop(1.2, 70, 28, 0.7), f + 13, 0.7)
steps(90, 150, 4.5, 0.45, -0.3)
put(s.boom(1.8, 130, 30, 1.2), 158, 1.0); put(s.thud(1.0), 172, 0.7, -0.3); put(s.lp(s.noise(0.5), 1100) * s.env(0.5, 0.01, curve=4) * 0.4, 174, 0.6, -0.3)
# 3. thunder step
put(s.charge(fr(20), 160, 1500, 1.0, 1.5), 184, 0.6, -0.4); put(fade(s.crackle(fr(20), 30, 0.9), 0.05, 0.02), 184, 0.6, -0.4); put(s.riser(fr(16), 0.6), 188, 0.7)
for i, f in enumerate((204, 210, 216, 222, 229)):
    put(crackbang(1.0), f, 0.9, -0.5 + i * 0.3); put(s.zap(0.2, 1.0), f, 0.8, -0.5 + i * 0.3); put(s.whoosh(0.16, 900, 5000), f, 0.6, -0.5 + i * 0.3); put(s.boom(0.7, 140, 50, 0.6, crack=False), f, 0.5)
put(s.punch(1.1, 120), 219, 0.9, 0.4); put(s.punch(1.2, 95), 225, 0.9, 0.5); put(s.punch(1.4, 80, 0.4), 232, 1.0, 0.4); put(s.boom(1.3, 110, 34, 1.0), 232, 0.9, 0.4); put(s.ring(1.2, 2600, 0.8), 232, 0.6)
put(s.whoosh(0.8, 300, 1800), 233, 0.6, 0.5)
# 4. blade storm
for i in range(12):
    put(ping(1500 + i * 110, 0.5, 1.0), 266 + i * 2, 0.6, 0.5 - i * 0.05)
    f = 304 + i * 5
    put(s.whoosh(0.18, 1500, 5000), f - 1, 0.55, 0.5 - i * 0.09); put(s.punch(0.9, 150, 0.18), f + 5, 0.7, 0.4 - i * 0.09); put(ping(2400 - i * 60, 0.35, 0.8), f + 5, 0.5, 0.4 - i * 0.09)
put(fade(s.hum(fr(40), 330, 0.6, 9, 0.1), 0.3, 0.2), 266, 0.35, 0.5); steps(300, 362, 4.5, 0.45, 0.2)
# 5. glacier
put(s.step(1.0, True), 372, 0.5, 0.5); put(s.whoosh(0.3, 300, 1400), 368, 0.5, -0.4)
put(s.boom(1.4, 100, 30, 1.0), 376, 0.9, -0.4); put(icecrack(1.0, 0.4), 376, 0.8, -0.4)
for i in range(9): put(icecrack(0.8, 0.25), 377 + i * 2, 0.6, -0.4 + i * 0.1); put(s.punch(0.6, 200, 0.12), 377 + i * 2, 0.4, -0.4 + i * 0.1)
put(icecrack(1.3, 0.6), 394, 0.9, 0.5); put(s.boom(1.0, 150, 60, 0.8), 394, 0.7, 0.5); put(s.ring(1.4, 3400, 0.8), 394, 0.6, 0.5)
put(fade(s.shimmer(fr(44), 3000), 0.2, 0.3), 396, 0.35, 0.5)
put(s.charge(fr(37), 120, 900, 1.0, 0.9), 404, 0.6, 0.5); put(fade(fire(fr(37), 1.0), 0.6, 0.05), 404, 0.6, 0.5); put(s.riser(fr(14), 0.7), 427, 0.7)
put(s.boom(2.0, 120, 26, 1.3), 441, 1.0, 0.4); put(s.subdrop(1.6, 80, 26, 1.0), 441, 0.9); put(icecrack(1.4, 0.8), 441, 0.9, 0.4)
put(fade(s.hp(s.noise(1.0), 4000) * (rng.random(int(s.SR * 1.0)) > 0.75), 0.01, 0.7) * 0.5, 442, 0.6, 0.4)
# 6. hand to hand
steps(484, 498, 4.5, 0.5, -0.4); steps(485, 498, 4.5, 0.5, 0.4); put(s.riser(fr(14), 0.6), 488, 0.7)
put(s.boom(1.4, 120, 34, 1.1), 502, 1.0); put(s.punch(1.3), 502, 1.0); put(s.ring(1.3, 3000, 0.9), 502, 0.7); put(s.subdrop(1.4, 75, 28, 0.9), 502, 0.8)
put(s.whoosh(0.18, 500, 2600), 510, 0.5); put(s.punch(1.0, 130), 512, 0.9, 0.2); put(icecrack(0.6, 0.2), 512, 0.5, 0.2)
put(s.whoosh(0.2, 400, 2400), 518, 0.5); put(s.punch(1.1, 95), 520, 0.95, -0.2); put(s.step(1.0, True), 527, 0.5, -0.3)
put(s.whoosh(0.16, 700, 3000), 531, 0.5); put(s.thud(0.8), 533, 0.7, 0.2); put(s.ring(0.6, 2200, 0.6), 533, 0.5, 0.2)
put(s.whoosh(0.25, 600, 2800), 540, 0.6)
put(s.whoosh(0.2, 400, 2600), 548, 0.6); put(s.punch(1.4, 80, 0.4), 550, 1.0, 0.2); put(s.boom(1.0, 110, 40, 0.8), 550, 0.8, 0.2); put(s.thud(1.0), 566, 0.7, 0.5)
steps(556, 572, 4.5, 0.45, 0.1); put(s.whoosh(0.2, 400, 2600), 576, 0.6, 0.4); put(s.punch(1.4, 85, 0.4), 578, 1.0, 0.4); put(s.boom(1.0, 110, 40, 0.8), 578, 0.8, 0.4); put(s.thud(1.0), 594, 0.7, -0.2)
for f in (604, 618, 630): put(s.heart(), f, 0.6)
# 7. whirlwind
put(s.whoosh(0.4, 250, 1400), 641, 0.5, -0.3)
put(wind(fr(96), 1.0, 220, 1100), 650, 0.9, 0.4); put(fade(s.rumble(fr(92), 0.8, 90), 0.5, 0.1), 652, 0.6, 0.4)
put(fade(s.crackle(fr(54), 20, 0.8), 0.2, 0.05), 690, 0.5, 0.4); put(s.riser(fr(20), 0.7), 722, 0.7)
put(s.whoosh(0.22, 3000, 400), 742, 0.9, 0.4); put(s.boom(2.2, 110, 24, 1.3), 748, 1.0, 0.4); put(s.subdrop(1.8, 80, 24, 1.1), 748, 0.9)
put(fade(s.rumble(fr(30), 0.9, 80), 0.02, 0.8), 748, 0.7, 0.4)
# 8. magma
put(s.whoosh(0.4, 700, 300), 776, 0.3, 0.5); put(s.charge(fr(16), 70, 400, 1.0, 0.7), 794, 0.7, 0.5); put(fade(fire(fr(16), 1.0), 0.2, 0.03), 794, 0.6, 0.5)
put(s.boom(2.0, 95, 24, 1.3), 811, 1.0, 0.5); put(s.subdrop(1.8, 70, 24, 1.1), 811, 0.9); put(fade(s.rumble(fr(94), 1.0, 70), 0.1, 0.6), 811, 0.6)
for i, f in enumerate((822, 832, 842, 852, 862)):
    put(s.riser(fr(7), 0.6, 150, 1500), f - 7, 0.6, 0.3 - i * 0.2); put(s.boom(1.6, 105, 28, 1.1), f, 0.9, 0.3 - i * 0.2); put(wind(fr(18), 0.8, 300, 2400), f, 0.6, 0.3 - i * 0.2); put(fade(fire(fr(20), 1.0), 0.02, 0.3), f, 0.5, 0.3 - i * 0.2)
steps(816, 860, 4.5, 0.45, -0.3); put(s.whoosh(0.9, 300, 2200), 862, 0.7, -0.5)
# 9. the sky spear
put(fade(s.hum(fr(74), 196, 0.8, 4, 0.1), 0.8, 0.05), 906, 0.7, -0.4); put(fade(s.hum(fr(74), 294, 0.5, 6, 0.05), 1.5, 0.05), 906, 0.3, -0.4)
put(fade(s.shimmer(fr(74), 2400), 0.8, 0.05), 906, 0.9, -0.4); put(fade(s.crackle(fr(74), 24, 0.8), 0.3, 0.03), 906, 0.45, -0.4)
put(fade(fire(fr(46), 1.0), 0.4, 0.03), 938, 0.5, 0.5); put(s.riser(fr(40), 0.9, 200, 9000), 940, 0.9)
for f in (946, 958, 968, 976): put(s.heart(), f, 0.8)
put(s.whoosh(0.2, 1200, 6000), 980, 1.0); put(s.zap(0.25, 1.0), 980, 0.8)
put(s.hp(s.noise(0.14), 2500) * s.env(0.14, 0.0003, curve=3) * 1.3, HIT, 1.0)
put(s.boom(4.5, 90, 18, 1.6), HIT, 1.0); put(s.subdrop(2.6, 78, 22, 1.3), HIT, 1.0); put(s.ring(2.0, 2100, 0.9), HIT, 0.6)
put(s.boom(3.0, 58, 20, 1.2, crack=False), HIT + 6, 0.85, -0.3); put(s.boom(3.0, 64, 22, 1.1, crack=False), HIT + 13, 0.75, 0.3)
r = s.rumble(fr(90), 1.0, 75) * np.exp(-1.4 * np.linspace(0, 1, int(s.SR * fr(90)))); put(fade(r, 0.02, 1.0), HIT, 0.9)
put(s.thud(1.0), HIT + 18, 0.7, 0.5); put(s.thud(0.6), HIT + 25, 0.5, 0.5)
put(fade(s.shimmer(fr(180), 1500), 1.0, 2.0), HIT + 10, 0.35)
put(s.whoosh(1.2, 500, 200), 1050, 0.3, -0.3); put(s.step(1.0, True), 1086, 0.6, -0.1); steps(1112, 1160, 7.0, 0.35, 0.3)
s.master('out/sfx.wav', quiet=[(981, HIT)], fade_out=(1180, 1200))
