# Animation

For a standing character that only breathes (an idle animation), draw no frames: make the
[breathing loop](../agy-sprite/breathe.md) from its still PNG. Use `FRAMES` when something else must
move (a blink, an arm, hair).

A script that defines `FRAMES` (2 or more) and `draw(palette, frame)`, with `frame` from 0,
is an animation. Without `FRAMES`, a script draws one image.

```python
FRAMES = 4
FRAME_MS = 120   # duration of one frame, 100 when absent
GROUNDED = True  # for a walking character: the lowest opaque row must not move

def draw(palette, frame):
    ...
```

`draw.py` writes the frames side by side in `<output.png>` and their frame data in
`<output>.json` (`image`, `frames`, `frameWidth`, `frameHeight`, `frameMs`): commit both. A
redraw keeps the keys `asset_data.py` added there: run it again when the drawing changes.

## The frame checks

`draw.py` writes nothing, and exits 1, unless every frame has the size of frame 0, no frame but the
last one (an effect that disappears) is fully transparent and, with `GROUNDED`, the lowest opaque
row is the same in every frame (only fully opaque pixels, alpha 255, count).

The same goes for a defect found by `check_frames.py`, printed as
`FAIL integrity: frame 2: hole of 1 pixel at (12, 30)` (frames from 0, position within the frame,
opaque from alpha 128):
- `hole`: 1 to 4 transparent pixels enclosed by opaque ones.
- `detached island`: fewer than 8 pixels that do not touch the largest opaque group.
- `jumps`: the opaque pixel count, or the box around them, changes from the previous frame by
  more than a quarter (of the larger count, or of the frame's side) and by more than 4 pixels.

Fix the drawing, not the check. Only when the defect is meant (an effect), set in the script
`HOLE_PIXELS = 0` (no hole check), `ISLAND_SIZE = 1` (no island check) or `MAX_JUMP = 1` (no
jump check); they go to the `.json` as `holePixels`, `islandSize` and `maxJump`. Colours are
checked by `palette-only`. A strip made another way is checked the same, off-palette colours
included (exit 0 clean, 1 defects, 2 usage error; `--json`, `--island-size N`; `python` on Windows,
here and below):

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/check_frames.py" <strip.png> <strip.json> <palette.json>
```

A looping GIF to watch, on the ground colour of the style document (do not commit it):

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/code-drawn/scripts/draw.py" <script.py> <palette.json> <output.png> --preview <temporary>.gif --ground "#rrggbb"
```

## Review the motion

Once `draw.py` exits 0 (the frame checks pass), render the review sheet and look at it (do not
commit it):

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/motion_sheet.py" <output.png> <output.json> <temporary>.png --ground "#rrggbb" [--track x,y]
```

Answer each item of the [motion checklist](motion-checklist.md) in your report. Fix the script,
draw and render again until each item holds; report any item that still does not hold, and why.
An animation is not done before that.
