# VFX cookbook

All effects are flat sprites that face the camera (or lie on the ground with `flat=True`), drawn in
four layers - `glow`, `rim`, `mid`, `core` - and coloured by a palette. They are animated with
smooth scale, spin and fade, plus a compositor bloom, so they read as light rather than as cut-outs.

## Sprites
| Soft / round | Rings | Motion | Sharp (use sparingly) |
|---|---|---|---|
| `dot` (ball; `layers=('glow',)` is pure soft light) | `wave` thin clean ring | `streak` | `bolt bolt2 bolt3 bolt4` lightning |
| `smoke` lumpy cloud | `loop` heavier clean ring | `arc` crescents (vortex) | `burst`, `spark` stars |
| `flare` lens streak | `halo` rune ring | `beam`, `speed` lines | `cone`, `shard`, `crack` |
| | `ring` (older, ticked) | `swirl` | `blast` (older) |

Add a sprite by writing a `shape_*()` that returns strokes `m.S_(p0, p1, width, bend, profile)` and
discs `m.D_(x, y, r)` in a -1..1 square, and registering it in `m.SPRITES`.

## Palettes
`blue red purple black gold dust ink` plus `fire hot white smoke scorch`. A palette is four linear
RGB colours. `black` is black with a red rim (for "black" energy); `ink` is solid black (a dark core).

## Builders (kit.py)
```
fx(name, sprite, f0, f1, pos|follow, pal, layers, flat, off, axial)   one effect; animate with m.S m.Rz m.A m.P m.Col
pop(name, sprite, f, life, s0, s1, pal, pos, off, flat, spin, fade)    appears, grows, dies
orb(name, f0, f1, s0, s1, pal, pos|follow, pulse, size=fn)             held ball + soft glow -> (dot, glow)
spiral_in(name, f0, f1, n, pos|follow, r0, pal, life, turns, out)      motes spiralling in or out
vortex(name, f0, f1, pos|follow, s0, s1, pal, spin, sprite, n)         layered spinning sprite
beam(name, f0, f1, p0, p1, width, pal)        beam_rings(name, f0, f1, p0, p1, size, pal)
blast(name, f, pos, size, pal, life, embers, smoke, flat_ring)         soft explosion
sparks(name, f, n, pos, speed, life, pal, gravity, size, aim, spread, sprite, follow)
lightning(name, f0, f1, pos|follow, size, pal, every, life)            re-striking arcs that cross-fade
flare(name, f, life, size, pal, pos)          puffs(name, f, n, pos, spread, s0, s1, life, pal, rise, hot)
streaks(...)  light(name, pos|follow, color, seq)  overlay(...)
```
`off` pushes an effect toward the camera (positive) or behind the action (negative) so bodies do
not slice through it. `follow=rig.anchors['handR']` glues it to a hand.

## Ability recipes
**Pull (Blue).** `orb` at the palm, `vortex(sprite='arc')` turning one way in three layers,
`spiral_in` motes from 7 studs, `wave` rings shrinking into it (`pop(..., s0=6.5, s1=0.6, ease='QUAD_IN')`),
a blue `light`. Things it catches are moved toward it with `'QUAD_IN'`.

**Push (Red).** Small `orb` on a fingertip, `vortex(sprite='halo')` tight around it, `spiral_in(out=True)`.
Fire: a dot travelling in 3 frames with fading copies behind it, then `blast` + a second `wave`,
`flare`, `sparks(aim=direction)` and `shard` chips thrown the same way. Victim flies along `aim`.

**Merged sphere (Purple).** Two orbs on two hands; bring the hands together; `blast` + `flare` at the
merge; one `orb` with `size=fn` so it can grow later, an `ink` dot at 0.42x for a dark heart,
a `halo` and an `arc` turning opposite ways, occasional `lightning`, `spiral_in`. When it travels,
key the same path on every piece (`m.P`), shed `sparks` backwards, lay `loop` rings and smoke on the
ground under it and a scorch trench (`beam` sprite, `pal='scorch'`, `flat=True`).

**Beam.** `orb` + `halo` + `spiral_in` to charge, then `beam`, `beam_rings`, a `blast` and `flare` at the
muzzle, a glow and `sparks` where it lands. Beam clash: shorten the beam as the other attack
advances; put a white glow, sparks of both colours and small `wave` pops at the meeting point.

**Impact frame punch (Black Flash).** Slow motion in, `lightning(pal='black')` on the fist, cut on
the hit to a rolled low camera with `overlay('back', ..., rgb=dark red)`, big bolts *behind* the
fighters (`off=-1`), small ones on the fist, a red `wave`; hold 12 frames; release with `blast`,
`sparks`, a ground `crack`, and the victim launched through something breakable.

**Nuke.** Something falls for a long time (slow motion, rising sound), the screen whites out a few
frames *before* contact, cut far away: `flare`, lumpy fireball (`pop` of `smoke` in a hot palette),
white core, ground `loop` rings and a `wave` out to the horizon, `sparks` thrown high, then a stem
of smoke puffs and a cap that rises and darkens, dust at the base, a long fading shake, fade out.

## Keeping it varied
- One shape language per ability (crescents / rune rings / lightning / clean rings). Colour alone is not enough.
- Scale on a slow breath (keys 3-4 frames apart, bezier), not a two-frame flicker.
- Every big effect gets a `light` in its colour on the characters and a reaction shot.
- Object count is what costs render time: about 4 objects per mote. 8,000 objects ~ 1-2 s per frame.
