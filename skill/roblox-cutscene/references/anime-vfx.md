# The anime look (`anime_vfx.py`)

Use this when the user's references are anime key art or fight frames: energy balls with wisps,
golden lightning round a powered-up character, a purple vortex, a burst of rays and sparkles, the
whole frame tinted the colour of the attack. Example film: `scripts/film_anime_example.py` ("Purple",
22 s). It sits on top of `mesh_vfx.py` (same rules: 3D meshes, shader nodes, Geometry Nodes, lights,
no sprites, no outlines).

## What makes those frames look the way they do

Studied from anime key frames and from tutorials (beam/aura breakdowns, anime compositing):

1. **Core and shell.** Every energy shape is a white or near-white core inside a saturated colour
   inside a soft haze. Never a flat colour.
2. **Many scales at once.** One big shape, a dozen thin wisps, needles of light, star sparks, dark
   debris, big soft bokeh. Detail at every size is what reads as "high quality".
3. **The energy lights the world.** Strong coloured point lights on the characters, and a grade that
   washes the entire frame toward that colour (gold shot, blue shot, red shot, purple shot). Between
   abilities the frame goes back to cold night blue so each colour lands.
4. **Dark surroundings.** Night, a dark wet floor that mirrors the glow, dark rock shards. The glow
   only reads against dark.
5. **Motion inside the effect.** Wisps whip round at different speeds and tilts, needles get sucked
   in (attract) or thrown out (repel), lightning re-strikes every 2 frames and flickers.
6. **Compositing (satsuei).** Bloom, a wide diffusion glow, star streaks on the hottest points, a
   colour wash, lifted tinted blacks, contrast, a little chromatic aberration, a vignette.

## Pieces

| Call | What |
|---|---|
| `ax.orb(name, f0, f1, radius, color, follow=hand, pull_in=True)` | Energy sphere: core, body, haze, 10-30 coiling wisps, needles pouring in (or out), its own flickering light. Returns the scale holder: key its scale to grow it |
| `ax.pull(name, f0, f1, R, n, color, pos/follow, inward=True)` | Needles of light sucked in toward a point (or thrown out), each aimed along its path |
| `ax.bolt(name, p0, p1, f, life, color)` | One branching lightning strike: wide colour glow under a white core, flickers on-dim-on-gone. Turned toward the camera at frame f |
| `ax.storm(name, centre, f0, f1, radius, color, every=2, per=2, ground=False)` | Lightning re-striking round a point; `ground=True` strikes from the air to the floor |
| `ax.rays(name, f, life, pos, n, length, color)` | A star of light rays that bursts open facing the camera and fades from root to tip |
| `ax.vortex(name, p0, direction, f0, f1, radius, length, color)` | Spiralling tunnel: white core beam, sleeve, ribbons at several speeds, rubble swept round the axis, needles pulled in |
| `ax.nova(name, f, pos, color, size)` | The big explosion: core, body, haze, rays, rings, hundreds of sparks and needles, rubble, a huge light |
| `ax.drift(name, centre, size, n, kind=, dark=)` | Pieces drifting up and tumbling: `kind='shard', dark=True` rock shards; `'star'` sparkles; `'sphere'` soft bokeh |
| `ax.grade()` / `ax.grade_key(f, tint, amount, lift, contrast, disp)` | The compositor look, keyed per shot (`'CONSTANT'` on cuts, `'LINEAR'` to blend) |
| `ax.facing(f, p)`, `ax.cam_pos(f)` | Direction to the camera at a frame: key the camera before effects that use it |

`kit.sprint(rig, f0, f1, period=10, lean=20, stride=0.9)` is the run to use with this style (the four
run poses contact > down > push > peak, a flight phase, low after each contact, high mid-flight,
shoulders against hips, steady head, arms furthest out at the peak). About 2.4 x stride studs per step.

## Ability recipes (from the example)

- **Golden lightning power-up**: `storm` round the chest (radius ~4) + `storm(..., ground=True)` +
  `crackle` on both hands + dark `drift` shards rising + gold star `drift` + a flickering gold light on
  the chest; the character floats up ~1.3 studs; low orbiting camera with a slight dutch roll; grade
  gold 0.5. Peak: `rays` + `glow_ball` + `shock` + a short flash.
- **Barrier that stops a punch**: no glow ball (it blows out); 3-4 thin camera-facing shock rings at
  the fist, gold `rays` without the white core, a small `storm` on the fist, sparks thrown back.
- **Blue (pull)**: `orb(pull_in=True)` on the hand + a wide `pull` field + rubble flying into the orb
  on QUAD_IN keys + the target dragged in; grade blue.
- **Red (push)**: a small `orb(pull_in=False)` charge, then `nova(size~0.25)` + an outward `pull`;
  target thrown with `toss`; grade red.
- **Purple**: red and blue `orb`s on the two hands in the 'orbs' pose (low grade amount so both
  colours read), hands meet ('merge'), the orbs die as a purple `orb` is born and keeps growing;
  pink `drift` bokeh and star glints; purple ground `storm`; then `vortex` to the target and `nova`.

## Brightness rules (learned the hard way)

- Lights close to a character blow white clothes out in the Standard transform. Keep a light that
  sits within ~3 studs of a body under ~600 W; put it 4+ studs away for bigger values.
- A light that follows one fighter's head lights the other fighter in close combat: switch it off in
  those shots.
- Every point light makes a hot highlight on a glossy floor and a glowing ball in fog. Set
  `specular_factor = 0` and a low `volume_factor` on effect lights (the example does it in `finish()`).
- Rays: use `core=False` when the camera is close, or the white core layer fills the frame.
- A flash overlay of 0.25-0.35 is enough on top of all this; 0.6+ reads as a white screen.
- Check frames at half resolution in the user's Blender (about 1-2 s each) after every change.
