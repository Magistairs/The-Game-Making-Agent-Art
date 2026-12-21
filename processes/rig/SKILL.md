---
name: rig
description: Use when animating a side-view character offline with rigid parts and pivots, as in a cutout walk or attack. A rig is one option, never the default. Draw frame by frame when in doubt.
---

# Rigged animation

One base drawing of the parts + a rig file + a pose file + the project's palette = one sprite
strip. Running it again gives the same file.

## Rig, or frame by frame?

A rig keeps a character the same from frame to frame by construction, but it only moves rigid
pieces. It is one option, never the default: when in doubt, draw frame by frame.

Check the project's animation rules first. Choose a **rig** when all of these hold:
- the character is seen from one side (side view; or a 3/4 view whose facing never changes in
  the animation);
- its sprite is made of small, rigid-looking parts (head, torso, upper and lower limbs);
- the movement turns and shifts those parts: walk, run, swing, nod;
- the same parts serve several animations.

Draw a sheet **frame by frame** ([code-drawn](../code-drawn/SKILL.md), with `FRAMES`) when one
of these holds:
- the character turns, or is seen from the front, the back or above;
- shapes must deform: squash and stretch, cloth, hair, soft bodies, faces, effects;
- limbs cross or foreshorten so that one drawing of a part cannot serve every frame;
- the sprite is so small (parts of 1 or 2 pixels) that rotation destroys it;
- the style is anti-aliased or painterly: the rig samples whole pixels of the palette.

## Before rigging

1. Needs Python 3.11+ and Pillow: `python3 "${CLAUDE_PLUGIN_ROOT}/processes/code-drawn/scripts/draw.py" --version`
   (`python` on Windows). If one is missing, tell the user; do not install it.
2. Read the project's style document, palette file and style contract (when it has one): the
   outline colour and width and the frame size come from them. If the style document or the
   palette is missing, ask, or stop and report it when unattended.
3. Draw the **base drawing**: each part on its own rectangle of one PNG, not overlapping, in
   the rest pose's orientation, in palette colours only, **without the silhouette outline**
   (the rig adds it after posing). Draw it with a [code-drawn](../code-drawn/SKILL.md) script.
   Skip the `check_asset.py` step of code-drawn for it and say so in your report: loose parts
   would fail the style contract by design.
   - Give the ends of parts that meet at a joint a rounded overlap of a pixel or two, so that
     turning them opens no gap.
   - A far limb is its own part, in shade colours, so that it reads behind the body.
   - The outline the rig adds is only around the whole figure, which alone can look bland. When
     the style document outlines distinct pieces (boots, belt, pads, vest), draw their edges in
     the outline colour in the base drawing; else give a near limb over the body shade edges.
     Never draw a line across a joint inside one limb (upper arm and forearm, thigh and shin).

## Rig file

```json
{
  "size": [32, 38],
  "outline": { "colour": "ink", "width": 1 },
  "parts": [
    { "name": "torso", "rect": [10, 0, 8, 11], "pivot": [13.5, 9], "at": [15.5, 23], "parent": null, "order": 2 },
    { "name": "thigh", "rect": [0, 12, 4, 8], "pivot": [1.5, 13], "at": [15.5, 23], "parent": "torso", "order": 0 },
    { "name": "shin", "rect": [5, 12, 5, 8], "pivot": [6.5, 13], "at": [15.5, 28], "parent": "thigh", "order": 1, "end": [7, 19], "bend": 1 }
  ]
}
```

| Key | Meaning |
|---|---|
| `size` | `[width, height]` of a frame. Leave room for the swing and the outline. |
| `outline` | `colour` (a palette name) and `width` in pixels, as the style document asks, or `null`. |
| `parts[].name` | The name the parents and poses use. |
| `parts[].rect` | `[x, y, width, height]` of the part in the base drawing. |
| `parts[].pivot` | The joint it turns around, in the base drawing. |
| `parts[].at` | Where that joint is in the frame in the rest pose. |
| `parts[].parent` | The part it follows, or `null`. |
| `parts[].order` | Draw order: the smallest first, so the largest is in front. |
| `parts[].end`, `bend` | Only on the lower part of a two-bone limb (its parent is the upper one): `end` is the point of the base drawing (sole, hand) that a target places; `bend` is `1` when the lower part turns clockwise from the upper one (knee of a figure facing right), `-1` otherwise (its elbow). |
| `parts[].looks` | Optional other drawings of the part, `[{"rect": [x, y, w, h], "pivot": [x, y]}]`, numbered from 1 (look 0 is the part's own `rect` and `pivot`). A pose picks one. |

Positions are those of pixels, from 0 at the top left; a half (`1.5`) falls between two pixels.

## Pose file

```json
{
  "frameMs": 120,
  "frames": [
    { "offset": [0, 1], "angles": { "upper_arm": 30 }, "targets": { "shin": [19.5, 34] } },
    { "angles": { "upper_arm": 12 }, "targets": { "shin": [17, 34] } }
  ]
}
```

- `angles`: degrees, clockwise on the screen, from the parent's turn; 0 when absent.
- `targets`: the frame position the `end` of a lower part must reach. It sets the angles of
  that part and of its parent, which then take no `angles`. A target out of reach stops the
  run.
- `looks`: `{"foot": 2}` draws the part as its look 2 (0: its own drawing) instead of turning
  it. The look is upright, whatever its parent does, and the part takes no `angles` or target
  that frame. Use it where nearest-neighbour turning of a small part turns it ragged, such as
  a foot: draw one small foot per angle that the walk needs (flat, toe pushing off, heel
  first) and let each pose pick one; a target places the ankle, the end of the shin.
- `offset`: moves the parts without a parent, for the bob of a walk. Targets stay where they
  are, so planted feet do not move with it.
- `frameMs`: duration of one frame, 100 when absent.

For a walk in place: give each planted foot one target row and move its `x` back by the same
step each frame; lift it on the way forward; offset the other limbs half a cycle.

## Run

On Windows, use `python` instead of `python3`.

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/rig/scripts/rig.py" <base.png> <rig.json> <poses.json> <palette.json> <out.png>
```

It writes the strip and its frame data `<out>.json`, the format of `draw.py`. In each frame, a
gap of 1 to 4 pixels takes the edge colour of the parent part of the nearest joint, then the
outline is added. It writes nothing, and exits 1, when a frame check fails
([check_frames.py](../setup/scripts/check_frames.py): hole, detached island, size jump); it
exits 2 on a bad file, an off-palette base drawing, a part that leaves the frame or a target
out of reach, or an input on another Windows drive than the output. Fix the rig or the poses,
not the check. Commit the base drawing and its script, the rig, the poses, the strip and its
`.json`.

The `.json` also holds a `recipe`: the paths of the base drawing, the rig, the poses and the
palette, relative to it. After a palette or drawing change, the [code-drawn](../code-drawn/SKILL.md)
batch `redraw.py` builds the strip again from it; after a change of shape, do the review below.

A looping GIF to watch, on the ground colour of the style document (do not commit it): add
`--preview <temporary>.gif --ground "#rrggbb"` (`--scale N`, 8 by default).

## Review the motion

Once `rig.py` exits 0, render the review sheet and look at it (do not commit it):

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/motion_sheet.py" <out.png> <out.json> <temporary>.png --ground "#rrggbb" [--track x,y]
```

Answer each item of the [motion checklist](../code-drawn/motion-checklist.md) in your report.
Fix the poses (or the parts), run `rig.py` and render again until each item holds; report any
item that still does not hold, and why. An animation is not done before that.

## Check the strip against the style contract

When the project has a style contract, check the finished strip after the motion review, before
committing it (`python` on Windows):

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/check_asset.py" <contract.json> <out.png> --kind <kind>
```

`<kind>` is the kind of the kit plan entry being made; without one, ask the user. With no user
to ask, skip the check and say so in your report: do not guess a kind. The check measures each
frame from `<out>.json`, and `<kind>` is the kind of one frame.
On exit 1, fix the rig, the poses or the parts, run `rig.py` again and check again: commit the
strip only once the check exits 0. Report its `skip` lines (a check that needs a field the
contract leaves undecided). Move the rig in its frame rather than relaxing a limit. On
exit 2 (usage error), commit nothing and report the message.

A complete walk is in [examples/rig-walk](../../examples/rig-walk/README.md).
