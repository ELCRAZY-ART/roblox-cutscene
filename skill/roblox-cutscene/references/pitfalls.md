# Pitfalls (all of these happened)

## Blender 5.x
- Actions are slotted: read curves with `fxh.fcurves(id)`, never `action.fcurves`.
- Engine name is `BLENDER_EEVEE`. Bloom is not a render setting any more: it is a compositor
  Glare node (`scene.compositing_node_group`, `gl.inputs['Type'].default_value = 'Bloom'`).
- Video output: `image_settings.media_type = 'VIDEO'` then `file_format = 'FFMPEG'`.
- Motion blur: set `motion_blur_position = 'START'` or the frame after a cut smears the old shot in.
- Nested properties (`dof.focus_distance`) cannot go through `setattr`-style helpers; set the value
  and call `keyframe_insert('dof.focus_distance')` on the camera data.
- Sprites are `BLENDED` materials: they sort by object origin, so use `off` to order layers.
- The Blender MCP blocks some operators (`read_factory_settings`). Use `open_mainfile`.
- A long render inside one MCP call times out. Use `remote.render_start()` (timer) and poll.

## Speed
- Per-frame cost grows with object count, not resolution. 5,000 objects ~0.5 s, 8,500 ~1.2 s at 1080p.
- Workspace previews are CPU Cycles: seconds per frame, no bloom parity. Use them for blocking only.

## Files and transfer
- The user's Blender cannot see workspace files: commit the `.blend` to a connected folder, open it there.
- After Blender saves a file, committing over it is refused until you stage it again (or use a new name).
- Keep the final MP4 under the commit size limit (about 25 MB): `--crf 22` at 1080p for 30 s is ~20 MB.
- Rendered parts come back by staging the chunk folder (30 small MP4s is one call).

## Staging mistakes that cost a re-render
- Dust or smoke spawned between the camera and the subject. Keep puffs small, low, and behind.
- A backdrop overlay hiding the action: the action must be closer to the lens than the backdrop.
- Two effects keyed on the same object from different places (scale keys interleaving -> flicker).
  Give one owner to each property; `orb(size=fn)` exists for this.
- Teleports: a character keyed at a new place with no travel between. Walk them there in a previous shot.
- A solid flash of one colour for more than 2-3 frames reads as a glitch. Cut to a wide shot instead.
- Flat discs as explosions look like stickers: use `blast()` (lumpy ball + glow) or `smoke` sprites.

## Motion complaints ("choppy", "stuck", "not smooth")
- 30 fps action with stepped poses reads as choppy. Render 60 fps with time stretching, keep motion blur on.
- A character travelling in one frozen pose, or holding one pose for seconds, reads as stuck: use `run`/`walk`, `toss`, moving holds.
- Straight-line knockbacks read as fake: use `toss()` (arc, tumble, bounce, skid) and `getup()`.
- `sheet()` must render with the time stretch off (it sets the frame map back to 100:100), or frame numbers shift. The stretch is a ratio: old 100, new 200 doubles the frames; setting only one of the two breaks every key.

## Honesty
- You see stills, not motion, and you cannot hear. Say which parts were checked and how.
- Asset downloads need a permission the user grants; say what it is for and use it for nothing else.
