# Camera

`cam(frame, pos, look, lens=35, interp=None, roll=0, cut=False)` keys position, look-at point, lens
and roll. A shot is two calls: `cam(f0, ..., cut=True)` then `cam(f1, ..., 'CONSTANT')` with a
slightly different position or lens, so the shot moves the whole time and the next shot cuts in.

## Shot list for a fight
| Shot | Setup | Use |
|---|---|---|
| Wide establishing | 25-30 studs away, lens 24-28, low (z 1.5-2) | Open, show distance between fighters |
| Close-up | 3-5 studs away, lens 36-46, at head height, off to one side | Before a move; reactions |
| Extreme close-up (eyes, hand) | 2-3 studs, lens 60-70 | Slow motion, power-up |
| Side action | 9-11 studs out on the fight axis, lens 28-32 | Exchanges; both fighters readable |
| Over the shoulder | 2-4 studs behind and above one fighter, lens 28-34 | Something coming at them |
| Low hero | camera below waist looking up | Charging, rising |
| Chase | behind a projectile, moving with it, lens 20-24 | Travelling attacks |
| Far wide | 100+ studs, lens 20-24 | The finale |

## Rules
- Cut **on the hit** to a new angle; do not cut in the middle of a wind-up.
- Keep both fighters on their own side of the frame through a beat (do not cross the fight axis
  without a wide shot in between).
- Snap zoom on a punch: three keys, normal -> pushed in at the hit (`'CUBIC_OUT'`) -> back.
- `roll=8..12` (dutch angle) for the most violent frame only.
- `shake(f0, f1, amp)`: 0.1-0.2 for a punch, 0.3-0.5 for an explosion, 2+ for a far-off nuke.
  A long quiet shake (0.05) under charging scenes adds tension.
- **Blocked camera** is the most common mistake: pillars, dust puffs, the other fighter's back.
  Look at the contact sheet. Move the camera to the other side of the axis rather than nudging it.
- Close-ups need the subject's *front*: a rig at yaw -90 faces -X, so shoot it from smaller x.

## Focus, hand-held, transitions
- `focus()` reads every `cam()` call: focus distance = distance to the look-at point; shots closer
  than 9 studs with lens >= 30 get a wide-open aperture (blurred background). Scenes are in studs,
  i.e. huge, so the f-stop is far lower than a real lens (0.6) to get visible blur.
- `handheld()` adds slow rotation noise to the camera inside its rig.
- White flash (`flash`), a body or effect filling the frame, and a hard cut are the three
  transitions that suit action. Letterbox bars and impact frames are added in `post.py`.
- Overlays ride on the camera: `overlay('flash' | 'tint' | 'back' | 'speed', keys, rgb)`. `back` is a
  backdrop 11 studs in front of the lens for impact frames - keep the action closer than that.
