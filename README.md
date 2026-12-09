# roblox-cutscene

A Claude skill that makes a **finished cutscene or fight film in Blender from your Roblox rigs**:
it brings your real R6 avatars out of Roblox Studio (read-only), animates them, adds smooth layered
VFX, moves the camera like an anime, synthesizes the sound, renders in your own Blender and hands
you an MP4.

![Preview](docs/preview.gif)

The bundled example is a 30-second two-player ability fight: stand-off, clash, a gold beam held by
a blue vortex, a black-flash punch through a pillar, a red blast, two orbs merged into a purple
sphere, and a falling sun that ends in a mushroom cloud. Full video with sound:
[`examples/fight-film/FightFilm_720p.mp4`](examples/fight-film/FightFilm_720p.mp4).

![Key frames](docs/frames.jpg)

## How it works

The whole film is written as code. Every shot, pose, effect and sound cue is a line of Python with
a frame number; the scene is rebuilt from scratch in seconds, and Blender only opens the result and
renders it. That is why a bad shot is quick to fix: change one line, rebuild, re-render that part.

1. **Rigs** - a read-only script lists your rigs' meshes, textures, clothes and accessories in
   Studio; the files are downloaded and rebuilt on an R6 rig in Blender.
2. **Film** - blocking (`move`, `pose`), camera (`cam`, `shake`), effects (`orb`, `beam`, `vortex`,
   `blast`, `sparks`, ...), lights and overlays, beat by beat.
3. **Motion and polish** - run and walk cycles, bodies thrown on real arcs that tumble, bounce,
   skid and get up, spring follow-through baked as a keyframe on every frame, breathing, hand-held
   camera, depth of field, motion blur and bloom.
4. **Render** - in your Blender through the Blender connector, in parts, on a timer, at 60 fps.
5. **Sound and finish** - a synthesized track locked to the frames, letterbox bars on freeze
   frames and slow motion, black-and-white impact frames, one MP4.

There are two effect styles. **3D mesh VFX** - glowing rings, dark void spheres, jagged lightning,
light rain and sparks from Geometry Nodes, volumetric fog and bloom, with no outlines:

![3D mesh VFX example](docs/void.jpg)

Clips: [`examples/crimson-eclipse/CrimsonEclipse_720p.mp4`](examples/crimson-eclipse/CrimsonEclipse_720p.mp4) (8 s showcase) and
[`examples/elemental-duel/ElementalDuel_720p.mp4`](examples/elemental-duel/ElementalDuel_720p.mp4) - a 40 second fight with eight
abilities: fire meteors, a lightning flash-step, a blade storm, a glacier, a whirlwind, magma vents and a sky spear.

![Elemental Duel](docs/duel.jpg)

**Anime look** - energy orbs with coiling wisps, golden lightning storms, light rays, a purple vortex,
bokeh and sparkles, and a colour grade that washes each shot in the colour of its attack.
Clip: [`examples/anime-purple/Purple_720p.mp4`](examples/anime-purple/Purple_720p.mp4) - 22 s: golden lightning, a blue barrier,
blue pull, red push, and red + blue merged into a purple vortex.

![Purple](docs/anime.jpg)

**Drawn sprites** - layered cartoon shapes (glow, rim, middle, core), recoloured per ability:

![The effect sprites](docs/sprites.png)

## What you need

| What | Why |
|---|---|
| Claude with skills, in the Claude desktop app | runs the skill and reaches your computer |
| Blender (tested on 5.1) with the Blender connector (MCP) started | renders the film on your GPU |
| Roblox Studio with its Claude connector (Assistant MCP) | only to read your rigs - optional |
| A folder on your computer that Claude may use | the `.blend`, render parts and the video go there |

To export real avatars, Studio's assistant needs one permission: **Assistant Settings -> MCP
Permissions -> `legacy-asset:manage`**. It is used only to read the avatar's mesh and texture files.
Without Studio you still get a film, with plain block characters.

## Install the skill

1. Download [`roblox-cutscene.skill`](roblox-cutscene.skill) from this repository.
2. Add it to Claude as a skill (upload it where you manage your skills, if your plan allows custom skills).
3. Open Blender (and Roblox Studio if you want your real avatars), and make sure the connectors show as connected in Claude.

Claude Code users can instead copy the folder `skill/roblox-cutscene` into `.claude/skills/`.

## Prompts that work

- *"Use the roblox-cutscene skill. Make a 20 second cutscene with the two rigs in
  ReplicatedStorage.rig: they meet, one charges a fire attack, the other blocks it with ice,
  finish on a close-up. Don't change anything in Studio. Render it in my Blender."*
- *"Make an anime fight film with my avatar against a dummy: dash, three-hit combo, a beam, slow
  motion on the last punch. 15 seconds, with sound."*
- *"Remake shot 4 from lower and closer, and make the explosion softer."*
- *"Make VFX like this reference image, proper Blender VFX, 60 fps, no black lines"* (attach the image).

Say how long, who is in it, what happens and how it ends. Everything else has a default.

## What you get

- `Film.blend` - the scene, with the scripts stored inside it, ready to re-render
- `film.mp4` - 1080p, 60 fps, with sound
- the film script (`film_<name>.py`) - the storyboard you can ask Claude to change

## Limits, honestly

- **R6 only** for imported avatars. R15 is not rebuilt.
- **Sound is synthesized**, not recorded. It is a stylised track of whooshes, hits, hums, drums and
  rumbles. Claude cannot hear it; listen once and say what to change.
- **Claude checks stills, not motion.** It looks at contact sheets of the rendered frames.
- Render speed depends on how many effect objects are on screen: about 1 second per 1080p frame for
  a film as busy as the example, so a 30 second film at 60 fps takes around half an hour.
- Avatar meshes and textures belong to their creators. They are used to render your film; they are
  not included in this repository and should not be re-published.

## Layout

```
skill/roblox-cutscene/
  SKILL.md                     the workflow Claude follows
  roblox/dump_rigs.luau        read-only rig listing for Studio
  scripts/                     kit.py (film kit), avatar.py (rig import), build.py, remote.py,
                               sheet.py, post.py, film_fight_example.py, sfx_fight_example.py, ...
  references/                  camera, animation, VFX cookbook, sound, rig import, pitfalls
examples/fight-film/           the fight film (sprite effects) and its contact sheets
examples/crimson-eclipse/      the 3D mesh VFX showcase clip
examples/elemental-duel/       the 40 second 3D mesh VFX fight
docs/                          images for this page
```

Related: [roblox-drawn-vfx](https://github.com/ELCRAZY-ART/roblox-drawn-vfx) - the same drawn
effects as a playable ability inside Roblox.
