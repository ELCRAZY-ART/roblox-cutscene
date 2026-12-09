# Getting Roblox rigs into Blender

## What the Studio dump returns
`roblox/dump_rigs.luau` returns one object per rig Model (R6: has `Head` and `Torso`):

| Field | Meaning |
|---|---|
| `name` | Model name (the player's username if it is an avatar rig) |
| `skin` | Head colour, 0-255 RGB. Used for bare skin under clothes |
| `shirt`, `pants` | Image asset ids of the classic clothing templates |
| `head` | `mesh`, `texture` ids (SpecialMesh or MeshPart head) and `scale` |
| `face` | Decal id, when the face is a separate decal |
| `accessories[]` | `name`, `part` (body part it is welded to), `mesh`, `texture`, `scale`, `rel` |

`rel` is the accessory handle's CFrame relative to its body part: 12 numbers `x, y, z, R00..R22`.
`scale` multiplies the mesh's own vertices: `Handle.Size / Handle.MeshSize` for a MeshPart,
`SpecialMesh.Scale` otherwise. `avatar.py` applies scale, then `rel`, then converts axes.

The script only reads properties. If the rigs are somewhere else, change `FOLDER` at the top.

## Downloading the files
Asset ids are not files. Ask Open Cloud for a temporary link per id, through the Studio MCP:

```
open_cloud_invoke(method="GET", endpoint="/asset-delivery-api/v1/assetId/<id>", scopes=["legacy-asset:manage"])
```

- 403 "scope not authorized": the user must switch that scope on (Studio > Assistant Settings > MCP
  Permissions). Do not work around it. Tell them it is read-only use.
- The JSON answer has `location`, a CDN URL valid for a short time. Download promptly.
- Studio's own `execute_luau` cannot make HTTP requests; do not try.
- Download on the user's PC (`scripts/fetch_in_blender.py` through the Blender MCP), into a folder the
  session can stage from. If Blender can only write to another folder, copy from there afterwards.
- Bodies can arrive gzip- or zstd-packed. `scripts/unpack_assets.py` fixes that and prints the type.
  Texture files are PNG/JPEG whatever their extension (`.tex` here).

## Mesh versions
`avatar.load_mesh` reads `version 2.00` to `5.00` (plain vertex and face arrays, with levels of
detail - it keeps the highest) and `version 6.00/7.00` (chunked; the `COREMESH` chunk is Draco-
compressed from v7, decoded with `DracoPy`: `pip install DracoPy`).

## The R6 body
Body parts are boxes (torso 2x2x1, limbs 1x2x1 studs) with UVs laid out on the classic 585x559
clothing template, so a shirt or pants image maps the way Roblox maps it. `compose()` flattens
skin + pants (torso part) + shirt into one image for torso and arms, and skin + pants for legs.
The head is the real head mesh at 4.5 studs up; accessories hang from their body part's bone.

## Rig layout in Blender
Armature `Rig_<tag>`, bones `HumanoidRootPart, Torso, Head, Right Arm, Left Arm, Right Leg, Left Leg`
(Roblox names, so a bake back to Roblox stays possible). Anchors to attach effects to:
`rig.anchors['chest' | 'handR' | 'handL' | 'head' | 'feet' | 'centre']`.

R15 rigs: not covered by `avatar.py`. Use R6, or pose an R15 as R6 blocks.
