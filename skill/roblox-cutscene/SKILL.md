---
name: roblox-cutscene
description: Make a finished cutscene or fight film in Blender from Roblox rigs - import the player's real R6 avatars from Roblox Studio (read-only), stage and animate them, add smooth layered VFX (orbs, beams, vortices, soft explosions, embers), cinematic camera work (close-ups, push-ins, cuts, shake, focus, freeze frames, slow motion), synthesized sound, then render in the user's own Blender through the Blender MCP and deliver an MP4. Use this whenever the user asks for a Roblox cutscene, trailer, intro, anime-style fight, ability showcase, "make a film/video/animation with my rig/avatar in Blender", or wants a Roblox scene turned into a rendered video - even if they do not say "cutscene".
---

# Roblox cutscene

Build a whole short film from code: every shot, pose, effect and sound is written in Python, the
scene is rebuilt from scratch each time, and the user's Blender only opens the result and renders it.
That is what makes it fixable: a bad shot is one line to change, not an hour of clicking.

**What is in this folder**

| Path | What it is |
|---|---|
| `roblox/dump_rigs.luau` | Read-only Studio script: lists the rigs' meshes, textures, clothes, accessories and where they sit |
| `scripts/plan_assets.py` | Studio dump -> `rigs.json` + list of files to download |
| `scripts/fetch_in_blender.py`, `unpack_assets.py` | Download avatar files on the user's PC; make them readable |
| `scripts/avatar.py` | Roblox `.mesh` reader, clothed R6 body, head and accessories on the rig |
| `scripts/fxh.py` | Sprite drawing and keyframe helpers (from the roblox-drawn-vfx skill) |
| `scripts/kit.py` | The film kit: rigs, poses, camera, drawn-sprite effects, overlays, polish passes |
| `scripts/mesh_vfx.py` | 3D mesh VFX: glowing rings, void spheres, lightning shards, Geometry Nodes light rain and sparks, fog, bloom |
| `scripts/film_fight_example.py` | A complete 30 s two-player ability fight (sprite effects) - copy its structure |
| `scripts/film_void_example.py` | An 8 s ability showcase in the 3D mesh style ("Crimson Eclipse") |
| `scripts/film_elements_example.py` | A 40 s fight in the 3D mesh style with eight different abilities ("Elemental Duel") |
| `scripts/anime_vfx.py` | The anime look: energy orbs with wisps, branching lightning storms, rays, vortex, nova, drifting shards and bokeh, a per-shot colour grade |
| `scripts/film_anime_example.py` | A 22 s anime-style fight: golden lightning, a blue barrier, blue pull, red push, red + blue = purple vortex ("Purple") |
| `scripts/build.py` | Builds the `.blend` headless |
| `scripts/sheet.py`, `remote.py` | Preview frames (workspace / user's Blender), chunked render |
| `scripts/sfxlib.py`, `sfx_*_example.py` | Synthesized sound: the builders, and the two example cue lists |
| `scripts/post.py` | Join parts, cinematic bars, impact frames, add sound |
| `references/` | Read when you reach that stage (listed at the end) |

## Before you start

Ask only what changes the film: who is in it (which rigs), what happens (abilities, ending), how
long, and the style if it is not an anime-style fight. Then write a beat sheet with frame numbers
(30 fps) and show it in one short message while you start building. A 30 second film is about 7
beats; give each beat its own look.

Ground rules that users care about:
- **Studio is read-only** unless they ask otherwise. The dump script and asset downloads only read.
- **Render in their Blender** (Blender MCP). Preview in the workspace first so you do not waste their time.
- Never publish the downloaded avatar meshes or textures anywhere; they belong to their creators.

## 1. Get the rigs out of Roblox Studio

1. Run `roblox/dump_rigs.luau` with the Studio MCP `execute_luau` (Edit datamodel). Set `FOLDER` to
   where the rigs are. It returns JSON; save it as `dump.json`.
2. `python scripts/plan_assets.py dump.json assets/` writes `assets/rigs.json` and `assets/downloads.json`.
   Rigs become tags `A`, `B`, ... in order.
3. For every id in `downloads.json` call Open Cloud asset delivery through the Studio MCP:
   `open_cloud_invoke GET /asset-delivery-api/v1/assetId/<id>` with scope `legacy-asset:manage`.
   A 403 means the user has not granted that scope: ask them to enable it in Studio under
   Assistant Settings -> MCP Permissions, and say plainly that it is used only to read these assets.
   The answer contains a short-lived `location` URL.
4. Download those URLs on the user's PC with `scripts/fetch_in_blender.py` (the workspace usually cannot
   reach Roblox's CDN), into a folder you can stage from. Stage it, then run
   `python scripts/unpack_assets.py assets/` - it undoes gzip/zstd and tells you what each file is.

Details, file formats and the R6 clothing layout: `references/rig-import.md`.
No Studio, or the user just wants block figures? Skip this step: `build.py` makes plain R6 block rigs.

## 2. Write the film

Copy `film_fight_example.py` to `film_<name>.py` and rewrite its two functions:

- `build_env()` - sky, sun, ground, set pieces. Keep it simple and dark enough that effects read.
- `build_film(A, B, ...)` - the storyboard. Work beat by beat, each beat in this order:
  1. **Blocking**: `move(rig, frame, pos, yaw)` and `pose(rig, frame, 'name', **overrides)`. Ground travel
     gets a cycle (`sprint` for a real run, `run`, `walk`); anything knocked back is a thrown body (`toss`, then `getup`). A
     character sliding in one pose or flying in a straight line is what users call "choppy".
  2. **Camera**: `cam(frame, pos, look, lens, cut=True)` for the first key of a shot, a second
     `cam(...)` later so the shot is always moving; `shake(f0, f1, amount)` on hits.
  3. **Effects**: build each ability from the kit's pieces (table below).
  4. **Light and overlays**: `light(...)` with the effect's colour, `flash`, `speedlines`.

Axes: 1 unit = 1 stud, Z up. A rig at yaw 0 faces -Y; yaw 90 faces +X; its right side is -X.
Roblox (x, y, z) = Blender (-x, z, y).

**Two effect styles - pick one per film.** *Drawn sprites* (`kit.py`, table below): flat, layered,
cartoon; good for anime impact frames and for effects that must later go into Roblox as images.
*3D mesh VFX* (`mesh_vfx.py`, see `references/mesh-vfx.md`): glowing geometry, fog and bloom with no
outlines; this is what people mean by "Blender VFX" and what most reference clips show, and it
renders several times faster. *Anime look* (`anime_vfx.py`, see `references/anime-vfx.md`): the mesh style plus core-and-shell energy,
wisps, lightning storms, rays, bokeh and a colour grade per shot; use it when the references are anime
key art or fight frames. If the user sends a reference image, match its style; when in doubt
make a short showcase shot in the mesh style first and show it.

**Sprite effects - reach for the soft ones first.** Spiky star bursts on every hit make all abilities look
the same. Give each ability one shape language:

| Want | Use |
|---|---|
| Held energy ball | `orb()` - breathing dot with a soft glow |
| Things being pulled in / thrown out | `spiral_in()` (`out=True` to reverse) |
| Spinning power | `vortex()` with sprite `arc` (crescents) or `halo` (rune ring) |
| Beam | `beam()` + `beam_rings()` + `flare()` at the muzzle + `sparks()` where it lands |
| Impact / explosion | `blast()` - white core, lumpy ball, soft glow, clean ring, embers |
| Shock ring | `pop(name, 'wave' or 'loop', ...)`; `flat=True` lays it on the ground |
| Embers, debris | `sparks()` (real arcs with gravity; `sprite='shard'` for chips; negative gravity rises) |
| Electricity | `lightning()` - keep it for the one ability that is about lightning |
| Smoke, dust | `puffs()` |
| Ground damage | `pop(name, 'crack', ..., pal='scorch', flat=True)` |

Recipes for whole abilities (blue pull, red push, purple sphere, black flash, beam clash, nuke):
`references/vfx-cookbook.md`. Animation and timing rules: `references/animation.md`.
Shot types and when to cut: `references/camera.md`.

## 3. Build and look

```
python scripts/build.py --film film_<name> --assets assets --out out/Film.blend --rigs A,B
W=480 COLS=4 python scripts/sheet.py -- out/Film.blend out/sheet.jpg 20 80 150 ...
```

`build.py` ends with the polish passes (`unstep`, `settle`, `breathe`, `springs`, `handheld`, `focus`,
`look`): no stepped poses, moving holds, breathing and weight shift, spring follow-through baked as a
keyframe on every frame of every bone, a hand-held drift, depth of field from the camera keys, motion
blur and bloom. Leave them on.

Look at a contact sheet for every beat before going further. The usual problems are a camera
blocked by a prop, dust or the other fighter; an effect covering the face; a close-up that is too
tight; a character facing away. Fix in the film module and rebuild - a build takes seconds.

## 4. Render in the user's Blender

1. Put `out/Film.blend` in a folder on their PC and open it through the Blender MCP.
2. `exec(bpy.data.texts['remote.py'].as_string())` - the helpers travel inside the file.
3. `bpy.app.driver_namespace['sheet']([...frames], 'check.jpg')` and look at the real EEVEE frames
   (bloom, blur and focus only show properly here).
4. `bpy.app.driver_namespace['render_start'](step=30, fps=60, stretch=2)` - renders MP4 parts on a
   timer at 60 fps (two output frames per film frame; this is the default to offer, because 30 fps
   action reads as choppy); poll `render_status()`. Expect about 1-2 s per output frame at 1080p
   with a few thousand effect objects. Plain `render_start()` is 30 fps and half the time.
5. Fixing one shot later: rebuild, reopen, `render_start(first=241, last=300)` for just those parts.

If Blender stops answering, it is closed or busy: tell the user and carry on with sound meanwhile.

## 5. Sound and finish

- Write the cue list in a copy of `sfx_void_example.py` (it imports the builders from `sfxlib.py`):
  `put(sound, frame, gain, pan)`. Every cue
  is on a film frame, so it stays in sync. Layer each big moment: a riser into it, the hit, a sub
  drop under it, a tail. Leave a beat of near-silence before the biggest one. See `references/sound.md`.
- `python scripts/post.py --chunks chunks/ --audio out/sfx.wav --out film.mp4 --fps 60 --stretch 2 --bars 80-90,233-275 --impact 80,263`
  joins the parts, slides letterbox bars in over freeze frames and slow motion, and turns the two
  frames before each impact into a black-and-white flicker. Both are optional: leave `--bars` and
  `--impact` out when the user wants a clean frame ("no black lines").
- You cannot hear the result. Say so, and ask the user to listen once.

## 6. Check and deliver

Pull a contact sheet from the finished MP4 (every 15th frame) and look at all of it. Confirm
duration and that it has a sound stream. Save the MP4 and the `.blend` on the user's PC and send the
MP4. Report what was checked and what was not (sound by ear, motion in real time).

## What makes it feel made, not generated

These came from studying a professional Roblox cutscene (`references/lessons-from-a-pro-cutscene.md`):

1. **No shot is locked off.** Every shot has a slow push, drift or orbit, plus hand-held noise.
2. **Hold shots longer than feels safe** (1.5-4 s) and cut on action; fast cutting is for the hit itself.
3. **Get close.** Faces, hands, feet, the object that matters. Blur the background on close-ups.
4. **Nobody is ever a statue, and nothing slides.** Breathing, weight shifts, overshoot and settle;
   feet that step when the body travels; bodies that fly on arcs, tumble, bounce, skid and get up.
5. **Show the reaction.** After a big effect, cut to who is watching, lit by its colour.
6. **One impact frame** (black-and-white flicker) and a flash say "hit" better than more particles.
7. **Effects are light, not stickers**: glow, bloom, a coloured light on the characters, embers that fall.

## Reference files

- `references/rig-import.md` - Studio dump fields, asset delivery, mesh versions, clothing layout, accessory placement
- `references/animation.md` - pose list, writing new poses, timing, follow-through, slow motion and freezes
- `references/camera.md` - shot list, lens choice, cuts, shake, focus, transitions
- `references/vfx-cookbook.md` - sprite list, effect builders with arguments, full ability recipes
- `references/mesh-vfx.md` - the 3D mesh style: pieces, the void-sphere recipe, colour and brightness rules
- `references/anime-vfx.md` - the anime look: what makes it, pieces, ability recipes, brightness rules
- `references/sound.md` - sound builders, layering, mixing
- `references/pitfalls.md` - Blender 5.x API traps, transfer limits, speed, things that went wrong before
- `references/lessons-from-a-pro-cutscene.md` - what the reference cutscene does, shot by shot
