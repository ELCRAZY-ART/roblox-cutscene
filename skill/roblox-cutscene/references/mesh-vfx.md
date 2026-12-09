# 3D mesh VFX (mesh_vfx.py)

The second effects style: real geometry that glows, instead of flat drawn sprites. Use it when
the user shows a reference with glowing rings, orbs, lightning shards, light rain and haze, asks
for "Blender VFX", "no outlines / no black lines", or wants the look of modern Roblox VFX
showcases. It is also far lighter to render: the example scene is ~150 objects, not thousands.

Everything here uses stock Blender features and is keyed, not simulated, so it renders correctly
in parts and at 60 fps:

| Blender feature | Used for |
|---|---|
| Emission shader driven by Object Info colour and alpha | every glowing piece; one object colour = tint and fade |
| Layer Weight (facing / fresnel) | hot cores on tubes, lit rims on dark spheres, soft-edged light balls |
| Geometry Nodes (Scene Time, named attributes, Instance on Points) | endless rising streaks, twinkling sparks, embers |
| Principled Volume in a box | coloured fog that lights bloom into |
| Point lights with noise on their energy | effects that light the characters and flicker |
| Compositor Glare (Bloom) | the glow round everything |
| Motion blur, ray-traced reflections, time stretching | smooth 60 fps motion, glow lying on the floor |

## Pieces
```
void_sphere(name, pos, radius, color, f0, f1, born)        dark ball with a lit rim; swells in, breathes
ring(name, pos, radius, tube, color, strength, f0, f1, tilt, spin, flat)   glowing ring turned to the lens
shock(name, pos, f, r0, r1, life_, color, strength, tube, flat_on_ground)  thin ring racing outward
glow_ball(name, pos, f, r0, r1, life_, color, strength)    soft ball of light: the body of a blast
crackle(name, pos, radius, f0, f1, color, strength, every, variants, arcs, facing, follow)   jagged lightning that re-strikes
streak_field(name, centre, size, n, height, speed, width, length, color, strength)   light rain (Geometry Nodes)
spark_field(name, centre, size, n, drift, speed, scale, color, strength)    stars / embers (negative drift falls)
glow_box(name, pos, size, color, strength)  +  orbit(ob, centre, radius, f0, f1, turns)   glowing debris circling
fog(centre, size, color, density)  +  fog_density(ob, [(frame, d)])
spikes(name, pos, f, n, spread, height, radius, color, hold, shatter, towards)   crystals erupting from the ground
blade(name, pos, direction, length, color)   a sword of light; key its location / rotation / scale yourself
pillar(name, pos, f, radius, height, life_, color, down=False)   a column of light (ground vent, or a strike from the sky)
comet(name, f0, f1, p0, p1, height, radius, color, tail)   a thrown fireball on an arc with a tail
burst(name, f, pos, n, speed, gravity, life_, size, color, up, aim, kind)   sparks / shards from a point (Geometry Nodes)
helix(name, pos, radius, height, f0, f1, color, ribbons, spin)   a whirlwind of ribbons
slash(name, pos, f, radius, color, roll, sweep)   the crescent of a blow
zap(name, p0, p1, f, life_, color, width)    one stroke of lightning between two points
held(name, anchor, f0, f1, r0, r1, color, peak)   a ball of light on a hand or chest (also a shield dome)
rocks(name, f, pos, n, speed, size, life_, up, glow)   rubble thrown up on real arcs
flicker(light_object, strength, scale)       life(ob, f0, f1)   alpha(ob, [(frame, a)])   tint(ob, rgb, a)
look(bloom=(threshold, strength, size), transform='Standard')     call it from the film's finish()
```
Animate any piece further with `m.keys(ob, 'scale' | 'location' | 'rotation_euler', [(frame, value[, interp])])`.

## Recipe: void spheres with rings (the bundled example, film_void_example.py)
1. `fog()` in the effect's colour, density rising from ~0.002 to ~0.008 as the power builds.
2. `streak_field()` over the whole stage and a sparser, faster one near the camera; fade both in.
3. For each void: `void_sphere()`, a thick `ring()` at 1.16x its radius tipped ~20 degrees, a hair-thin
   second ring at 1.4x turning the other way, `crackle()` round it, a `shock()` when it is born,
   and a point `light` in front of it with `flicker()`.
4. One cold accent against the hot colour: `glow_box()` blocks in blue on `orbit()`.
5. Collapse: key every piece's scale down over ~16 frames (`'QUAD_IN'`), lights up.
6. Detonate: a short flash, `glow_ball()`, two `shock()` rings per void (one tilted), a wider
   `crackle()` burst, a ground shock, a light spike, `spark_field(drift=-9)` as falling embers, and
   the victim on `kit.toss()`.

## One shape per ability (film_elements_example.py, a 40 s fight)
| Ability | Built from |
|---|---|
| Fire meteors | `comet` on an arc, then a ground blast: `glow_ball` + air `shock` + floor `shock` + `burst` + `rocks` |
| Lightning flash-step | the rig jumps 10+ studs in 2 frames; a thick and a thin `zap` along each jump, a floor `shock` where he lands |
| Blade storm | 12 `blade`s spawned in a ring, turned to aim, fired one by one; each sticks in the ground with a `burst(kind='shard')` |
| Glacier | `spikes` in a line with 2-frame stagger (`towards=` the target), a big `spikes` cage; shatter with `hold=` and a shard `burst` |
| Blows | `slash` one frame before, then `glow_ball` + `shock` + `burst` and a short coloured light |
| Whirlwind | two `helix`es turning opposite ways, a fast local `streak_field`, `crackle` inside, the victim spun with yaw keys |
| Magma | floor `crackle(facing=(0, 0, 1))`, then per vent: a shrinking warning ring, `pillar`, floor `shock`, `burst(up=2.4)`, glowing `rocks` |
| Sky spear | a long `blade` with `ring`s round its shaft, `crackle` on the caster; on impact `pillar(down=True)`, `glow_ball`, four `shock`s, 200+ sparks |

Give every ability its own colour as well, and let a point light of that colour hit the fighters.

## Colour and brightness rules (these decide whether it looks right)
- With the **Standard** view transform keep emission **strength near 1.0-1.5**. Higher values clip
  the colour toward white and the ring stops being red. The glow comes from **bloom**
  (threshold ~0.6, strength ~0.6), not from strength.
- Pick the tint, not white: salmon `(1.0, 0.28, 0.18)` for hot parts, `(1.0, 0.09, 0.05)` for the
  deep red, with a small `hot` mix for a lighter core.
- Bloom also catches brightly lit skin and white clothes: keep key lights low (about 1,500 W at
  10 studs) and tinted.
- A void needs something brighter behind it to read as dark: fog plus the ring does that.
- Detonation lights are easy to overdo: with fog, 45,000 W already whites the frame for a few frames.
- `crackle(facing=...)`: pass the direction from the effect to the main camera so the shards lie
  across the view. Edge-on shards disappear.
- Night scenes go black fast: world strength ~2, a tinted fill light of 10,000+ W high over the stage.
- Thick ribbons and big soft balls blow out. Keep ribbons thin, give big balls a low `peak` alpha.
- A camera placed among the effect (inside a spike cage, next to a body on the floor) shows nothing: stand back.
- No outlines anywhere. If a sprite is mixed in from kit.py, use layers `('glow', 'mid', 'core')` -
  the `rim` layer is the dark line.

## Checking
Sprites could be previewed in the workspace; this look cannot (bloom, fog and reflections are
EEVEE on the user's GPU). Build headless only to catch errors, then use `remote.sheet()` in their
Blender. It takes about half a second per frame, so check often.
