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
- No outlines anywhere. If a sprite is mixed in from kit.py, use layers `('glow', 'mid', 'core')` -
  the `rim` layer is the dark line.

## Checking
Sprites could be previewed in the workspace; this look cannot (bloom, fog and reflections are
EEVEE on the user's GPU). Build headless only to catch errors, then use `remote.sheet()` in their
Blender. It takes about half a second per frame, so check often.
