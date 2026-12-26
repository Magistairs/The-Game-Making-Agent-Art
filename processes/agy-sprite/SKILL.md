---
name: agy-sprite
description: Use when generating or redoing 2D sprites, sprite sheets, walk cycles or object sets with agy (Antigravity CLI), including pixel art. Recolour pixel art or add a breathing loop offline.
---

# Sprite generation through agy

For [recolouring](recolour.md) or [breathing](breathe.md), start with that guide and skip agy.
After recolouring a still that has a breathing loop, run the [`redraw.py`
batch](../code-drawn/SKILL.md#run-and-re-run): it rebuilds the loop from the recoloured still.
For generation, read the matching additions before step 1:
[sprite sheet or walk](sheet.md), [multiple objects](objects.md), [pixel art](pixel.md),
[redo](redo.md), [joins between placed pieces](joins.md). For an ordinary still use just the
steps here.

You write the prompt, run agy headless and commit the result, with no human step. It uses
the quota of the user's Antigravity subscription and needs no API key. Never ask for, read
or write a key, a token or an account detail.

Needs: agy, installed and signed in by the user ([process
requirements](../../README.md#what-each-process-needs)). Check that `agy` is on PATH first.

## 1. Read the project's style

Follow the project's art skills. Find its style document (art direction) and palette in its design
docs, or ask the user where they are. If either is missing, ask the user to write it first:
never invent a style or a palette. With no user to ask, stop and report what is missing.
When the project has a style contract ([format](../../docs/style-contract.md)), take the
sprite's size on screen and the view from its kind there; without one, take them from the
style document as before.
The style document wins over a ticket or plan: when they disagree on the view angle or the
facing direction, report it before running agy.
When the style document or the contract (`pixelArt`) asks for pixel art, read [Pixel
art](pixel.md) now: it changes steps 2, 3 and 5 and the sprite sheet.

## 2. Choose the paths

The files live in the project's own asset folder, with the same base name:

- `<asset folder>/<name>.png` or `<name>.jpg`: the sprite, with the extension of the file agy
  made (step 4);
- `<asset folder>/<name>.prompt.md`: the exact prompt that made it.

A still sprite of a project with a style contract has a kind: that of the kit plan entry being
made; without one, ask the user. With no user to ask, do not guess it: keep the files above,
skip the conversion and the check, and say so in your report. With a kind, the files are:

- `<asset folder>/<name>.agy.png` or `<name>.agy.jpg`: agy's image, at its own size. It is the
  one to give as a reference for later sprites and sheets;
- `<asset folder>/<name>.png`: the sprite the game uses, at the kind's size (step 5);
- `<asset folder>/<name>.prompt.md`.

Python 3.11+ and Pillow are needed then: check them before you run agy, and stop if one is
missing.

## 3. Write the prompt

Fill this template, replacing every `{...}`, and save it as `<name>.prompt.md`. Copy the
style rules and colours word for word from the project's files.

```markdown
Generate one 2D game sprite.

Subject: {what it is, its pose or state, the direction it faces}
Use in the game: {role}, shown about {width}x{height} pixels, so keep the shapes readable at that size.

Style (from {path of the style document}):
{the rules that apply to this sprite: view angle, shapes, outline weight and colour, shading, lighting}

Palette (from {path of the palette file}), use only these colours:
{one "#RRGGBB - use" line per colour}

Reference images, match their style and proportions: {paths from the project's root folder, never a bare file name: accepted sprites of the set, else of game images in its style (tiles, buildings, a capture), or "none"}

Composition: the whole subject, centred, one object only, no text, no frame, no ground or
cast shadow unless the style rules ask for one.
Background: one flat #ff00ff colour. A transparent PNG and an opaque JPEG on that colour
are both expected outcomes.
Not pixel art.
```

For pixel art, the lines of [Pixel art](pixel.md) replace the last one, `Not pixel art.`; every
other style keeps it.

With `none`, agy draws a generic illustration that does not match the game: say so first. A
character must not resemble a famous one: change the clothes or colours of `Subject` that do.

### Native-size scale guides and sheet cuts

For a native-size sprite or sheet, commit a JSON guide specification and draw it with
`python3 "${CLAUDE_PLUGIN_ROOT}/processes/agy-sprite/scripts/scale_guide.py" <name>.guide.json <name>.guide.png`
(both in the asset folder).
The specification contains the canvas size, background, empty frame boxes (x, y, width, height),
and optional reference image paths and positions (x, y), all at their native size. For example:

```json
{"size": [800, 480], "background": "#ff00ff", "frames": [{"box": [20, 20, 400, 400]}], "references": [{"image": "assets/sailor.png", "position": [500, 300]}]}
```

Optional keys: `"fill"` in a frame fills its box with that colour, `"crop": [x, y, width, height]` in a
reference takes only that part of the image, and `"scale": N` enlarges the finished guide N times
with hard edges.

After the controlled generation, record the crop boxes in a JSON cut specification and run
`python3 "${CLAUDE_PLUGIN_ROOT}/processes/agy-sprite/scripts/cut_sheet.py" <name>.<png or jpg> <name>.cut.json`.
Use one crop per subject, including its background. The script removes the magenta background,
limits visible colours, trims the transparent margins and places the result in its requested
format without resampling. Create output directories first. For example:

```json
{"colours": 64, "parts": [{"box": [20, 20, 400, 400], "size": [512, 512], "anchor": "bottom-centre", "output": "assets/building.png"}]}
```

The anchor may be `centre` or `bottom-centre`. Paths are relative to the project root.
A part may also take these keys, applied in this order:

- `"specks": N` drops the detached parts under N opaque pixels (never the largest), one line each;
- `"flatBottom": SHARE` (above 0, at most 1) drops the rows under the last one that is opaque over
  that share of the width, for a scenery piece that stands on the ground;
- `"height": [MIN, MAX]` refuses an opaque height outside the range (`FAIL` line, exit 1, nothing
  written); nothing is scaled;
- `"head": ROWS` centres the subject by the middle of its first ROWS rows, for a character that
  holds something on one side, and prints how far off centre its box ends (`check_asset.py` fails
  an asset over 10%). A subject that would leave the canvas is refused.

```json
{"parts": [{"box": [20, 20, 400, 400], "size": [128, 128], "output": "assets/shepherd.png", "specks": 40, "height": [108, 120], "head": 40}]}
```

Commit the specifications with the guide, prompt, source image and cut sprites. Check each
sprite with `check_asset.py` as in step 5. Never write a per-ticket Python script for these steps.
Python 3.11+ and Pillow are required.

## 4. Run agy headless

If the host requires a controlled image command, run it once with the prompt file.
Skip the timestamp, direct agy call and fetch below. Stop and report any failure,
quota limit or result other than one unambiguous image. Never retry directly.
Save the image at the asset destination with its real extension, then continue
with the checks for that asset.

Otherwise, from the project's root folder, record the start time (`python` on Windows):

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/agy-sprite/scripts/fetch_image.py" --print-now
```

Then run agy yourself, with these instructions unchanged: each extra image uses the user's
quota.

```
agy -p "Follow the prompt in <asset folder>/<name>.prompt.md. Call your image generation tool exactly once: no variants, no edits, no retries. Run no shell command."
```

agy cannot save the image at a path you give it. Fetch the image written since `<time>` and
copy it to `<destination>` with its real extension (`python` on Windows). `<destination>` is
`<asset folder>/<name>`, or `<asset folder>/<name>.agy` for a still sprite with a kind (step 2):

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/agy-sprite/scripts/fetch_image.py" --since <time> <destination>
```

The script exits 1 if no image was written since `<time>`, or if more than one was written
(it lists the candidates with their times). Pass `--newest` only when the user states that
no other run was active. Otherwise, open each listed candidate and keep the one that matches
the prompt: rerun the script with `--brain <that candidate's folder>` if that folder holds
only that image, or copy the chosen file itself to `<destination>` with its
extension; if you cannot tell them apart, stop and report the list. An older file is
not the result of this run. Never draw a substitute yourself.

## When to stop

Stop, with no retry and no fallback, when:

- `agy` is not on PATH;
- the run fails, for quota or any other reason;
- the run ends and the script finds no new image file under `~/.gemini/antigravity-cli/brain/`.

Never search the brain folder for the reason: when no image was made, the script reads the
error line agy recorded and prints it without account detail. Its exit code says:

- 3: capacity error (such as HTTP 503). No image was made and no quota was used: report that
  the run can be retried later.
- 4: quota exhausted (`tool-quota`): report it as such, with the reset time if the error
  gives one.
- 5: any other agy error.
- 1: no image and no error line, or several images (see above).

Report which one, with that error line, and that tgma (or the user) should pick another
process, such as code-drawn. Commit no sprite.

## 5. Convert, check and commit

For a still sprite with a kind (step 2), first turn agy's image into the sprite at the kind's
size, then check it (`python` on Windows):

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/agy-sprite/scripts/still.py" <asset folder>/<name>.agy.<png or jpg> <asset folder>/<name>.png <contract.json> --kind <kind>
python3 "${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/check_asset.py" <contract.json> <asset folder>/<name>.png --kind <kind>
```

`still.py` keys out the background, crops the subject and scales it as the sheet script does, to
the kind's `heightUnits` (else to its size). Commit only once both exit 0. When one does not,
commit nothing, and put the failing lines (exit 1) or the message (exit 2, usage error) in your
report. A `skip` line names a field the contract leaves undecided: report it too. Do not fill in
that field yourself, do not edit the image, and run agy again only as a [retouch](#retouches). Without a contract
or a kind, say in your report that there was no conversion and no check.

Commit the sprite, its `.agy` image if there is one and `<name>.prompt.md` together. If you
changed what you asked of agy before accepting the image, add those changes to the prompt file
first, so that the file alone describes the sprite.

The human or the playtester then compares it at display size with the style document, the
palette and the other sprites, which no script does. Say what differs, do not edit the image. The
only edit allowed is the one `steady.py` makes to a front or back walk ([Sprite sheet](sheet.md)).

## Retouches

Run agy again for the same asset only when the user asks, or when the project's
`docs/design/art-pipeline.md`, as on the base branch, sets a number of retouches per asset: never
more than that. Retouch only an image that failed a check or the review, never after a stop
above, never for a defect that a guide says no rewording fixes, and never for a scale the style
gives as a guide, such as the [height of a door](../../skills/art/asset-pipeline.md#choosing-a-solution).
For each retouch, copy the last image to `<name>.previous.<png or jpg>` as in [Redo](redo.md), name it first under
`Reference images`, change in the prompt only what fixes the failed point, then run step 4 and
the checks again. Commit the accepted image with its prompt and the references it names, and
report each retouch and why.
