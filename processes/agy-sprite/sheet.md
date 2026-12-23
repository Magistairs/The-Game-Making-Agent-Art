## Sprite sheet

An animation, such as a walk cycle, is one image holding all its frames, so that the
character stays the same from one frame to the next. Follow [steps 1 to 5](SKILL.md) with the
changes below. For pixel art, also follow [pixel art sprite sheets](pixel.md#pixel-art-sprite-sheets).
A sheet has no `.agy` image and `still.py` does not run on it. The script needs Python 3.11+
and Pillow: check them before you run agy, and stop if one is missing. For a standing character that
only breathes, ask for no sheet: see [Breathing loop](breathe.md).

**Reference sprite.** Make and accept the character's still sprite first, and name it (its
`.agy` image when it has one) under `Reference images` in the sheet's prompt. agy changes the
proportions from one image to the next: when the still sprite's head is not as wide as the walk's
at game size, tell the user to use a passing frame of the strip as the idle image, one per
direction. The head-width item then holds once that frame replaces the idle image. In the front
and back views a passing frame has one foot lifted: say so when you propose it.

**Frame list.** In the [step 3 template](SKILL.md#3-write-the-prompt), ask for a sheet
and replace the `Composition` lines with these, one numbered entry per frame:

```text
One sprite sheet image: {N} frames of the same character in one horizontal row, evenly
spaced with a wide empty gap between them, same size, same scale, feet on the same baseline.
Exactly the character of the reference image, same view and facing direction in every frame.
Frames: {for a walk: 1 contact (right foot forward), 2 passing (legs together, body slightly
up), 3 contact (left foot forward), 4 passing}
No text, no frame borders, no ground, no shadow.
```

**Pose guide.** For a 4-frame side-view walk facing right, draw a free guide before you run
agy: one stick figure per cell, to fix the layout, the scale, the baseline and the poses. For
another animation, frame count or view, use none. `--heads` is the reference sprite's height
divided by the height of its head (about 2 for a chibi, 7 for a realistic character). Run it
with `python` on Windows:

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/agy-sprite/scripts/pose.py" <asset folder>/<name>.guide.png --size 1024 576 --frames 4 --heads <heads>
```

The script also takes `[--arms]` (no arms by default).

Add these lines to the prompt, under the frame list. Do not name the guide under
`Reference images`: agy would copy its style.

```text
Pose guide, a second reference image: <asset folder>/<name>.guide.png. Copy its layout and
poses only: where each figure stands, its height, the shared baseline and how its legs are
placed (blue is the right leg, orange the left one). Draw nothing of the guide: no stick
figure and no line; its colours are only markers, the character keeps its own.
```

**Script.** After every sheet agy returns, run it before anything else (`python` on
Windows):

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/agy-sprite/scripts/sheet.py" <asset folder>/<name>.<png or jpg> <asset folder>/<name> --frames <N> --contract <contract.json> --kind <kind> --ground "#rrggbb" --walk
```

With a style contract and the sprite's kind (step 2), pass `--contract` and `--kind`: the strip,
its `.json` and the previews are then at the kind's size, with one ratio for all frames (the
tallest has the kind's height). Without a contract or a kind, pass `--height <pixels>` (the
character's height in the game) instead of both. Report that you skipped the contract check.
The sheet checks and motion review still apply. `--ground` is a ground colour of the
project's palette. Keep `--walk` for a 4-frame walk cycle only. The script keeps the alpha
of a transparent PNG or keys out flat magenta, cuts the frames on empty columns, aligns them
(same scale, feet on one baseline) and writes `<name>-frame1.png`..., `<name>-strip.png`,
`<name>-strip.json` and previews at x1 and x2 (`.gif` and `.png`). The game reads
`<name>-strip.json` instead of hard-coding the frame count and size. It prints one line per check and exits with 1 when
one fails; an invalid contract, an unknown kind or a field it needs that the contract leaves
undecided (`null`) is one line and exit 2, with nothing written: never fill in that field yourself.
It does not change the sheet. A long stride wider than the kind shrinks the whole strip: report
that the contract's kind is too narrow rather than editing anything.

**Steady a front or back walk.** agy redraws the head a little differently in each frame, so it
trembles in play. Once every check of `sheet.py` passes, give every frame the same head, before the
motion review (`python` on Windows):

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/agy-sprite/scripts/steady.py" <asset folder>/<name>-strip.png <asset folder>/<name>-strip.json <asset folder>/<name>-strip.png --head <rows> --idle <idle image at game size>.png
```

`--head` is the number of rows of the strip, from the top of the character, that hold the head and
that no arm or leg enters. The head of frame 1, or of `--frame <N>`, replaces the others and follows
the body of each frame by whole pixels, so the bob of the walk stays, and nothing changes below it.
Pass `--idle` only when the idle image and the strip are both at game size. The script prints both
head widths and exits 1 when they differ by more than 1 pixel, the strip being written all the same:
propose a passing frame of this strip as the idle image (*Reference sprite* above), never scale one.
After any other failure nothing is written: report the line.

Only the strip changes: the `-frame<N>.png` files and the previews of `sheet.py` keep the heads that
agy drew, so review the strip and tell the user not to use those. Leave a side view alone: the head
turns and leans with the stride, and the arms and legs cross the body, so there is no steady body to
place one head on, and a fixed head would look stuck on.

### Check the strip

With a contract, once the motion review below holds, run on each strip
(`<name>-strip.png`, or `<name>-<row>-strip.png` for each row) (`python` on Windows):

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/check_asset.py" <contract.json> <asset folder>/<name>-strip.png --kind <kind>
```

Commit only when every strip exits 0. Otherwise follow the failed check instructions below.

Keying takes purple and pink close to the silhouette for background colour, and no check
sees it: when the palette has such colours, compare the frames with the sheet before you
accept them.

### Failed checks

Commit nothing, and stop unless a [retouch](SKILL.md#retouches) is left. Look at the sheet and
any previews, then report the printed line, what you see and the change to the prompt you
propose (or made, for a retouch).

| Failed check | Meaning | Change to propose |
|---|---|---|
| `frames` | another number of frames, frames touching, a detached part, or a background that is neither transparent nor flat magenta (nothing is written) | ask again for `{N}` frames, one row, wider gaps, flat `#ff00ff` |
| `rows` | with `--rows`, something is drawn above or below the row, or a background as for `frames` (nothing is written) | ask again for one row and nothing else, flat `#ff00ff` |
| `height` | a frame is drawn at another scale (spread above 8%) | insist on the same size and scale in every frame |
| `colour` | a third of a frame (top, middle, bottom) no longer has the colours of frame 1 | name the part that changed and its colour, keep the reference image |
| `feet` | frames 1 and 3 are not wider at the feet than 2 and 4: wrong order or no stride | restate the frame list, contacts with legs apart, passings with legs together |

When the script cannot judge well (for example a jump that changes the height), say so and
let the user accept the sheet; do not edit the script or the frames to pass.

### Review the motion

Once every check of `sheet.py` passes, render the review sheet from the
strip and look at it (`python` on Windows; do not commit it):

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/motion_sheet.py" <asset folder>/<name>-strip.png <asset folder>/<name>-strip.json <temporary>.png --ground "#rrggbb"
```

Answer each item of the [motion checklist](../code-drawn/motion-checklist.md) in your report,
naming the item and the frames. For "Silhouette readable at 1x", use the strip itself
for pixel art or when converted to the contract size. Otherwise use `<name>-x1.png`
to see the frames at game size.

An item that does not hold is a failed check (stop as above), but the user may accept the sheet;
with no user to answer, commit nothing. Never edit a frame: the only exception is `steady.py`, run as
above on a front or back walk. Run [`check_frames.py`](pixel.md#pixel-art-sprite-sheets)
only on pixel art strips. Anti-aliased images cannot pass it.

agy often draws a two-pose walk that passes `feet` (frame 3 with the legs of 1, frame 4 with
those of 2). It does not hold, and propose no rewording, pose guide or frame reference for it:
three runs failed.

When every item holds, commit the sheet, its prompt, the pose guide if there is one and the
`<asset folder>/<name>/` folder. If `steady.py` ran, commit its command with the project too (for
instance in its README): its `--head` and `--frame` values are written nowhere else.

### Measure the ground of a walk

For a walk, once the motion review holds, run `ground.py` on the side view's data file, never
measure it by eye (`python` on Windows; add `--row` only for a sheet of variants):

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/ground.py" <asset folder>/<name>-strip.json
```

It prints the ground per frame and writes it as `groundPerFrame` in that `.json`; `sheet.py`
and `pixel_grid.py` keep the key when they run again, so run `ground.py` again after any redraw or retouch of a walk
row (`check_asset.py` warns when the key is stale). With several directions,
use the `right` or `left` strip, then report the number: the game reads it from the key. On exit 1
(it cannot tell two feet apart: front or back view, feet together) write no number, report the line.
Commit the changed `.json` with the sheet.

### A walk in several directions

A character seen from above or at three-quarter often walks down, up, left and right. Make one
sheet per direction, each as described above, with what follows.

**Before the first run of agy:**

1. Take the directions from the user or the style document, never from a default. With no user to
   answer, make only those that the ticket or plan names; if it names none, stop and report it.
2. If both `left` and `right` are wanted, ask whether one may mirror the other. It saves one image,
   but everything on one side of the body changes side: a bag or a weapon, a parting, and the
   light when it comes from one side. With no user to answer, do not mirror, and say so in your
   report. To mirror, draw `right` (the pose guide exists only for it) and mirror `left`.
3. Tell the user how many images this needs: one per drawn direction (a mirrored one is free),
   plus the still sprite if it is not made yet.

**Files.** Each drawn direction has its own folder, so that all the strips share one `<name>`:
`<asset folder>/<direction>/<name>.<png or jpg>`, with its `<name>.prompt.md` and, for `right`, its
`<name>.guide.png` next to it. Use these paths in [step 4](SKILL.md#4-run-agy-headless).

**Then, one direction at a time**, starting with the one the still sprite faces if it is wanted:

1. Write the prompt. The first sheet has the still sprite as its reference image. Every later one
   has the still sprite and the first accepted sheet. Replace the line `Exactly the character of
   the reference image, ...` with these, keeping only the `View` line of this direction:

   ```text
   Exactly the character of the reference images: same height, proportions, clothes and colours.
   Only the side we see changes, and it is the same in every frame. The camera angle stays the one
   of the style rules.
   View: from the side, walking to the {right or left} of the image.
   View: from the front, walking toward the camera. The face and the front of the clothes are
   visible. The character's right side is on the LEFT of the image: {what is worn or carried on one
   side, and the side of the image it is on}. The legs do not spread sideways: on a contact, the
   foot that steps forward is nearer the camera, so slightly lower and larger, and the other one
   slightly higher and smaller. On a passing, the legs are together and one foot is lifted.
   View: from behind, walking away from the camera. The face is not visible: draw the back of the
   head and of the clothes. The character's right side is on the RIGHT of the image: {what is worn
   or carried on one side, and the side of the image it is on}. The legs do not spread sideways: on
   a contact, the foot that steps forward is farther from the camera, so slightly higher and
   smaller, and the other one slightly lower and larger. On a passing, the legs are together and
   one foot is lifted.
   ```

   For a front or back view, also write `the lowest foot of each frame on the same baseline` in
   place of `feet on the same baseline`.
2. Run agy (step 4), then the script, with `--height <pixels>` in place of `--contract` and `--kind`
   as above when there is no contract (`python` on Windows):

   ```
   python3 "${CLAUDE_PLUGIN_ROOT}/processes/agy-sprite/scripts/sheet.py" <asset folder>/<direction>/<name>.<png or jpg> <asset folder>/<name> --frames 4 --contract <contract.json> --kind <kind> --ground "#rrggbb" --walk --rows <direction>
   ```

   For `right`, add `--mirror left=right` only if the user accepted the mirror: it also writes the
   left walk. The files are named `<asset folder>/<name>/<name>-<direction>-strip.png` and so on.
   `--walk` checks the feet of `left` and `right` only, and prints `skipped` for the others.
3. Steady the front and back strips, then review the motion and check each new strip as above, the
   mirrored one included.
4. Compare the directions: open the `<asset folder>/<name>/<name>-<direction>-x1.png` of every
   direction made so far. No script does it, as each sheet has its own scale. A difference in
   height, head width, proportions, clothes or colours is a failed check, and so is something worn on
   one side that changes shoulder, or shows its front from behind, except in a mirror the user
   accepted. A side walk smaller than
   the others often means that its stride is wider than the kind: report the kind as too narrow.
5. Only when all this passes, commit the direction (its folder and its files in
   `<asset folder>/<name>/`), then go on to the next one. On a failed check, stop as above: the
   directions already accepted stay, and a bad one is redone alone. Report the directions that are
   still missing.

With a contract, all the strips have one frame size, the kind's. Without one, each strip keeps the
scale of its own sheet: say so, and that the game must read the size in each `-strip.json`.
