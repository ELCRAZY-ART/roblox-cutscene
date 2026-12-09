"""sfx_void_example.py - sound for film_void_example.py (8 s). Run it from the project folder:
    python sfx_void_example.py        -> out/sfx.wav"""
import numpy as np
import sfxlib as s
from sfxlib import put, fr, fade

BOOM = 186
s.init(8.0)
# the room: a low pad and wind that swells as the air turns red
put(fade(s.pad(8.0, (49, 73.4, 98, 138.6), 1.0), 1.0, 0.8), 1, 0.30)
put(fade(s.varfilt(s.noise(8.0), 300, 500, q=1.5), 1.5, 1.0), 1, 0.16)
put(s.whoosh(0.5, 200, 1200), 12, 0.5, -0.4)                                   # the arm goes up
put(s.riser(fr(20), 0.5), 16, 0.7)
# three voids open: each a deep swallow, a ring snapping shut, and a tone that stays
for f, pan, tone in ((36, 0.0, 46.0), (46, -0.6, 55.0), (54, 0.6, 51.0)):
    put(s.subdrop(1.6, 90, 28, 1.0), f, 0.9, pan); put(s.whoosh(0.35, 2600, 300), f, 0.6, pan)
    put(s.ring(1.2, 1700 + tone * 8, 0.7), f + 8, 0.6, pan); put(s.zap(0.25), f + 8, 0.6, pan)
    put(fade(s.hum(fr(BOOM - f - 8), tone, 1.0, 2.5, 0.2), 0.4, 0.1), f + 8, 0.55, pan)
put(fade(s.crackle(fr(BOOM - 44), 20, 0.7), 0.3, 0.1), 44, 0.5)                # the lightning never stops
put(fade(s.shimmer(fr(BOOM - 40), 2100), 1.0, 0.2), 40, 0.5)                   # the light rain
for f in (70, 96, 120, 142, 160, 172, 180): put(s.heart(), f, 0.7)             # tightening
for f in (111, 139): put(s.taiko(0.9, 60, 0.8), f, 0.7)                        # the two cut-ins
# the collapse and the detonation
put(s.riser(fr(16), 0.9, 300, 8000), 170, 0.9); put(s.charge(fr(16), 200, 1600, 1.0, 1.5), 170, 0.6)
put(s.hp(s.noise(0.12), 3000) * s.env(0.12, 0.0003, curve=3) * 1.3, BOOM, 1.0)
put(s.boom(3.2, 95, 20, 1.5), BOOM, 1.0); put(s.subdrop(2.2, 75, 24, 1.2), BOOM, 1.0); put(s.ring(1.6, 2400, 0.8), BOOM, 0.6)
put(s.boom(2.0, 60, 22, 1.0, crack=False), BOOM + 5, 0.7, -0.4); put(s.boom(2.0, 66, 22, 1.0, crack=False), BOOM + 9, 0.6, 0.4)
put(fade(s.rumble(fr(50), 1.0, 80), 0.02, 1.2), BOOM, 0.8)
put(s.thud(1.0), BOOM + 16, 0.7, 0.5); put(s.thud(0.6), BOOM + 22, 0.5, 0.5)   # the body lands and skids
put(fade(s.shimmer(fr(40), 1500), 0.3, 1.0), BOOM + 6, 0.4)                    # embers
s.master('out/sfx.wav', quiet=[(BOOM - 4, BOOM)], fade_out=(226, 240))
