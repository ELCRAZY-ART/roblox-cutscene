# Sound

There are no samples: everything is synthesized with numpy/scipy in `sfx_fight_example.py`, so it
can be shipped anywhere. It will not sound like a recorded library; it sounds like a deliberate,
stylised track. If the user has real sound files, mix those in with ffmpeg instead.

## Builders
| Sound | Call | For |
|---|---|---|
| Whoosh | `whoosh(d, f0, f1)` | dashes, swings (reverse it for suction) |
| Hit | `punch(g, body)`, `thud(g)` | blows, landings |
| Explosion | `boom(d, f0, f1, g)` | clashes, blasts |
| Charge | `charge(d, f0, f1, g, bright)` | power building |
| Held energy | `hum(d, f, g, wob, rough)` | orbs, beams (pick a pitch per ability) |
| Electricity | `zap(d)`, `crackle(d, rate)` | lightning |
| Ground | `rumble(d, g, fc)` | quakes, aftermath |
| Tension | `heart()`, `pad(d, freqs)`, `shimmer(d, f)` | slow motion, mood, glints |
| Drums | `taiko(g, f0)`, `rim(g)` | pulse under action |
| Build / drop | `riser(d, g)`, `subdrop(d, f0, f1, g)` | into and under big moments |

`put(x, frame, gain, pan)` places a sound on a film frame (pan -1 left, +1 right). `fade(x, a, r)`.

## How to score a beat
1. Riser for the last 10-15 frames before the hit.
2. On the frame: sharp transient + `boom` + `subdrop`. Add `ring()` for a clash.
3. Tail: `rumble` or debris noise fading over a second.
4. Give each ability its own held tone (blue high and clean, red higher and rough, purple low and sour).
5. Slow motion: drop to a low drone and heartbeats; real time returns with the hit.
6. Before the biggest moment, pull the master down to near silence for half a second.

The master adds a short hall reverb, a soft limiter, and any fades. The file is exactly as long
as the film. You cannot hear it: check the waveform picture for clipping and for dead quiet
stretches, tell the user it is unheard, and ask them to listen.
