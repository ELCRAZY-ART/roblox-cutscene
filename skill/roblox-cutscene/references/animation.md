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

## The polish passes (run by build.py)
- `settle(rig)` - wherever a bone reaches a pose fast and then holds, it overshoots by ~16% and eases
  back over 4 frames. This is most of the difference between robotic and alive.
- `breathe(rig)` - slow noise on torso, head and arms, a small rise and fall of the hips.
- Motion blur (`look()`) smooths every fast move and every camera shake.

Check poses on a contact sheet from the film camera, not from a free view: a pose only has to read
from where the camera is.
