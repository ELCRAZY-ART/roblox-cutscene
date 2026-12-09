# Lessons from a professional Roblox cutscene

Studied by stepping through a ~2 minute character cutscene from a Roblox game (three cartoon
characters, a machine powering up, a portal) frame by frame, without sound. What it does:

**Shots are long and always moving.** The opening holds on a pair of feet in the snow for over two
seconds while the camera drifts and a second character steps in. Most shots last 1.5 to 4 seconds.
None is locked off: each has a slow push, slide or rotation.

**It lives in close-ups.** Feet, a hand on a device, a screen, eyes under a hat brim. Wide shots are
used to place everyone, then it goes back in. Backgrounds behind close-ups are soft.

**Low angles for the powerful character.** The newcomer is shot from below against the sky; the
two smaller characters are shot level or from slightly above.

**Characters wipe the frame.** A character leans into the lens until his coat fills the screen;
the next shot starts with him rising into frame. A body, not a fade, is the transition.

**Reactions carry the story.** After every event it cuts to the two watchers: a head tilt, wide
eyes, a step back. During the lightning strike it cuts to them lit blue before showing the result.

**One impact frame.** Exactly one frame of white silhouettes on black right before the lightning
hits; then the beam.

**Effects are light.** The strike is a bright core with a soft bloom, thin expanding rings,
branching arcs around it, drifting particles afterwards, and the whole frame graded toward the
effect's colour. Nothing is a hard-edged sticker, and the scene stays lit by it for a moment.

**Nothing stands still.** Idle characters shift weight, blink, tilt their heads; a head turn leads,
the arm follows, the body settles after.

How this skill applies each point: `cam()` pairs + `handheld()`; close shot list and `focus()` in
`camera.md`; low hero shots; body/flash transitions; reaction cuts in the storyboard; impact frames
in `post.py`; `blast`/`orb`/bloom/`light`; `breathe()` and `settle()`.
