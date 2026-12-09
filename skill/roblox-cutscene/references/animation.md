# Animation

## Poses
`pose(rig, frame, 'name', interp=None, **overrides)` keys a whole-body pose. Poses in `kit.POSES`:
`idle guard dash windR punchR windL punchL kickR hit fly kneel charge fire palm point orbs merge
launch hover throw brace rise`.

A pose is a dict: `torso`/`head` are rotations in degrees `(pitch forward+, roll, yaw)`; `ra la rl ll`
are the direction each limb points, in the character's own axes (x: his left is +, y: forward is -,
z: up is +); `root` shifts the hips. Override any of them per call:
`pose(B, 263, 'hit', torso=(-32, 0, 0), la=(0.45, -0.35, -0.82))`. Add new poses to `POSES` when a
beat needs one - a film usually needs 3-5 of its own.

`interp` is the easing *after* that key: `'CONSTANT'` holds the pose until the next key (impact
frames, freezes), `'QUAD_IN'` accelerates into the next pose (wind-ups), `'EXPO_OUT'` snaps out.

`move(rig, frame, pos, yaw, interp)` is travel across the set. `jitter(rig, f0, f1, amp)` is a tremble
(charging, straining). `vanish(rig, last_visible, gone)` hides a rig.

## Timing that reads
- **Anticipation - action - reaction.** Wind-up 3-6 frames, strike 2 frames, hold the hit pose.
  A punch keyed `windR` at f-2 (`'QUAD_IN'`) and `punchR` at f (`'CONSTANT'`) lands hard.
- **The victim reacts on the same frame** as the hit, then flies on the next key.
- **Arms hanging toward the camera look like boxes.** In close shots aim limbs sideways or away.
- **Do not bend one fighter over the other in a side view**; their heads overlap. Lean away from the hit.
- **Slow motion** is the same motion keyed over more frames, with a slow camera push. 25-30 frames.
- **Freeze**: hold poses with `'CONSTANT'`, keep the camera creeping, 8-12 frames, then release with
  the biggest move of the beat.
- **Travel**: launch with `'EXPO_OUT'`, land with a `kneel`, dust `puffs`, a ground ring.

## Motion with weight (do this, or it looks choppy and stuck)
Users notice three things at once: characters **sliding** in one pose, characters **frozen** in a
held pose, and bodies that move in **straight lines**. Fix all three in the storyboard:

- **Travel on the ground is a cycle.** `run(rig, f0, f1, period=9, lean=34)` or `walk(rig, f0, f1, period=13)`
  between the two `move()` keys. A run covers about 6 studs per cycle, a walk about 3: pick `period`
  so the feet do not skate (`frames * 6 / distance` for a run).
- **Anything knocked back is a thrown body.** `toss(rig, f0, f1, p0, p1, height, flips, yaw, bounce, skid)`
  keys a real parabola, turns the body about its middle (`flips=1.0` back flip onto the feet,
  `0.25` flat on the back), then a small bounce and a skid that eases to a stop. It returns the
  frame where the body comes to rest. Key a tuck pose mid-air and a deep `kneel` on landing.
- **Lying down is followed by getting up.** `getup(rig, f0, f1)` rotates the body upright again;
  with `pos=` and `air=` it also lifts it (a fighter floating up off the ground).
- **Dodges and retreats are hops**: `toss(..., height=1.2, flips=0, bounce=0, skid=0)` with a crouch
  pose at take-off and landing.
- **Trembling is `jitter()`**: smooth noise that fades in and out, not a per-frame shake.
- **Never leave a pose alone for more than about a second.** Key a second version of it (lean
  further, arms straining) so it travels through the hold. The polish passes add the rest.
- **Render at 60 fps** (`render_start(step=30, fps=60, stretch=2)`): every film frame becomes two
  output frames, and all the smooth curves above are sampled twice as finely.

Add dust (`puffs`, a ground `loop` ring) at every take-off, landing and skid, small and to the
side of the body so it does not hide it, and a footstep or thud in the sound track on the same frame.

## The polish passes (run by build.py)
- `unstep(rig)` - turns every stepped (`'CONSTANT'`) pose and travel key into a smooth one, so a
  held pose eases into the next instead of freezing and snapping. (`'CONSTANT'` is still useful
  while blocking; this pass removes the steps at the end.)
- `settle(rig)` - wherever a bone reaches a pose fast and then holds, it overshoots by ~16% and eases
  back over 5 frames; and a pose held for 10+ frames keeps creeping a little further the way it was
  already going (a moving hold). This is most of the difference between robotic and alive.
- `breathe(rig)` - slow noise on torso, head, arms and (slightly) legs, a rise and fall of the hips and a slow weight shift.
- `springs(rig)` - the last and most important pass. Every bone stops being keyed pose-to-pose and instead
  *follows* its keyed motion like a mass on a damped spring: arms drag behind a fast move, swing past
  the pose and settle; the head trails the body. The result is baked as **one keyframe per frame per
  bone**, and the rig's travel is baked per frame too. This is what answers "add keyframes between
  every movement" - there is no stretch left that is plain interpolation. Tune with
  `freq={'Right Arm': 5.5, ...}` (higher = tighter) and `damp=` (1.0 = no overshoot).
- Motion blur (`look()`) smooths every fast move and every camera shake.

Check poses on a contact sheet from the film camera, not from a free view: a pose only has to read
from where the camera is.
