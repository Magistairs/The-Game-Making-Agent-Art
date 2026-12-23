---
name: code-drawn
description: Use when drawing replayable PNG sprites, icons, UI, effects or backgrounds in Python with Pillow, including pixel art, or one vehicle or object in many directions (seen from above, isometric). Free, unattended, no agy. Not for SVG.
---

# Code-drawn art

One asset = one drawing script + the project's palette file = one PNG. Running it again
gives the same file.

Before writing a script, read each guide that matches the asset, and no other:

- the style document asks for pixel art: [Pixel art](pixel-art.md), in place of the Techniques below;
- it moves: [Animation](animation.md); a character that only breathes needs no drawing, only the
  [breathing loop](../agy-sprite/breathe.md) of its still;
- a hard-edged subject that turns (point 7): [One subject in many directions](turntable.md).

## Before drawing

1. Needs Python 3.11+ and Pillow: `python3 "${CLAUDE_PLUGIN_ROOT}/processes/code-drawn/scripts/draw.py" --version`
   (`python` on Windows) prints both, and fails when Pillow is missing. If one is missing,
   tell the user; do not install it.
2. Read the project's style document and its palette file. This process has no default
   style: if one of them is missing, ask the user, or stop and report it when unattended.
   When the project has a style contract ([format](../../docs/style-contract.md)), take the
   asset's size, the view and, for pixel art, its grid from its kind there; without one,
   take them from the style document as before.
3. Follow the project's coding conventions and drawing skills. Match the outline width,
   shading and proportions of its existing drawing scripts.
4. Draw in the project's view. Seen from above or at three-quarter, a building or a large object
   is a volume, never a textured front elevation: its top and its front read apart, each with
   its own light, what overhangs casts a shadow on what is below, and doors, windows and
   chimneys sink in or stand out, within the style document's shading rules.
5. When a reference image is given, list its details (clothes, straps, face, materials) and draw
   each one the grid can hold: do not simplify the subject unless the style document asks.
6. A character or a building seen from the front or the side can be made in two ways: here, exact,
   free and replayed from a script; or by [agy-sprite](../agy-sprite/SKILL.md) ([pixel
   art](../agy-sprite/pixel.md) included), with a richer look, agy quota and a committed image.
   When the project has not chosen, give the user both, recommend agy-sprite if agy is installed, and
   let them choose; with no user to ask, go on here.
7. A hard-edged subject that turns in a game seen from above or in isometric view (a vehicle, a
   turret, a crate) is described once as volumes and drawn in every direction: read
   [One subject in many directions](turntable.md) and follow it in place of the Techniques below.
   Do not describe a character or an animal as volumes: use [agy-sprite](../agy-sprite/SKILL.md),
   or for pixel art choose as in point 6.

The palette file is a JSON object of colour names to `#rrggbb` or `#rrggbbaa` strings:

```json
{ "outline": "#3a2a1a", "gold": "#f2b632" }
```

## Write the drawing script

Commit it next to its output, in the same folder and with the same base name:
`<folder>/coin.py` makes `<folder>/coin.png`.

```python
"""A 64x64 coin icon. Drawn with Pillow <version>.

Re-run from the project root:
    python <plugin>/processes/code-drawn/scripts/draw.py art/coin.py art/palette.json art/coin.png

draw: palette=art/palette.json output=art/coin.png
"""
from PIL import Image, ImageDraw

SIZE = 64
SCALE = 4  # drawn bigger then reduced, since ImageDraw does not anti-alias


def draw(palette):
    image = Image.new("RGBA", (SIZE * SCALE, SIZE * SCALE))  # transparent
    pen = ImageDraw.Draw(image)
    pen.ellipse((16, 16, 239, 239), fill=palette["gold"], outline=palette["outline"], width=12)
    return image.reduce(SCALE)
```

Rules:
- Define `draw(palette)` and return the image. Do not save it: the runner does.
- Draw with `PIL.ImageDraw`. Take every colour from `palette` by name: no colour in the
  script. If a colour is missing, ask before adding it to the palette file, or stop and
  report the missing names when unattended.
- Same inputs, same pixels: no clock, network or environment value. For randomness, use
  `random.Random(<constant>)`, never the unseeded `random` functions.
- Import only the standard library, Pillow and the two modules of this process, which `draw.py`
  makes importable: `draw_helpers` ([Techniques](#techniques), [pixel art](pixel-art.md)) and
  `turntable` ([many directions](turntable.md)). Use `pathlib` for paths and no shell call, so that
  the script runs on Linux and Windows.
- In the docstring, keep the re-run command and the Pillow version (`draw.py --version`).
- Also in the docstring, one line that the batch command reads, with paths relative to the
  project root: `draw: palette=<path> output=<path> [preview=<path>] [scale=N] [palette-only]`.
  Quote a path that holds spaces, and use `/` in paths. `preview` is the enlarged copy (8x, or
  `scale`), only for a project that commits one to show it in its docs. `palette-only`, for
  pixel art, means what `draw.py --palette-only` means.

## Run and re-run

On Windows, use `python` instead of `python3`.

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/code-drawn/scripts/draw.py" <script.py> <palette.json> <output.png> --preview <temporary>.png
```

After each run, look at the copy that `--preview` writes, enlarged with nearest-neighbour (8x, or
`--scale N`) so that every pixel shows. List what is wrong (silhouette, proportions, volume,
missing details, lines, shading, colours, differences from the style document), fix the script
and run again. Do at least two such rounds, and go on until it matches, before committing the
script and the PNG together, without the enlarged copy.

In a session with the user, show them one still at game size before drawing its animation, its
other views or anything that depends on it. When they name a fault, fix that fault and keep the rest
of the drawing.

When the project has a style contract, check the asset after the last fix round, before
committing (`python` on Windows):

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/check_asset.py" <contract.json> <asset.png> --kind <kind>
```

`<kind>` is the kind of the kit plan entry being made; without one, ask the user. With no user
to ask, skip the check and say so in your report: do not guess a kind.
On exit 1, fix the script, run it again and check again: commit only once the check exits 0.
For a `groundTile` kind, report the checks it prints as skipped, and for any kind its `skip`
lines (a check that needs a field the contract leaves undecided). On exit 2 (usage error),
commit nothing and report the message. An animation strip and a `VARIANTS` sheet are checked
the same way, frame by frame: `<kind>` is then the kind of one frame, and each `fail` line names
its row and frame.

To redo an asset (palette or script changed), run the command of its docstring again, with
`<plugin>` replaced by the plugin's folder. The same Pillow version and unchanged inputs
give the same file; another version or OS may encode it differently.

To redo every asset at once (after a palette change, say), run the batch command:

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/code-drawn/scripts/redraw.py" <project root> [--check]
```

It draws each script that has a `draw:` line, rewrites only the PNGs whose pixels differ, and
prints `changed`, `unchanged` or `failed` for each, then a count. It ignores hidden folders,
`node_modules`, `vendor` and virtual environments. A drawing script without the line is `skipped`:
add the line. An asset is `changed` when its PNG or its `preview` differs. `--check` runs the
scripts but writes nothing, and exits with 1 when an asset would change: a project can use it as
a test. An asset with an off-palette pixel (`palette-only`) or a failed frame check is `failed`
and not written. For an animation it rewrites the strip and its `.json`, but no GIF (a
`preview=<file>.gif` is `failed`, for a sheet of variants too): use `draw.py --preview`. When the project has a kit list,
run `kit_check.py` on it after the batch command: it checks every asset against the style
contract (see [setup](../setup/SKILL.md)), so what a change of style broke shows at once. Give the
user its `warn` lines too (an object hard to see on a ground tile) and change no asset unless the
user asks.

After the drawings, the batch also builds again, and reports in the same way, what holds a
`recipe`; `--check` exits 1 when one no longer matches its inputs, on disk or as redrawn. A missing
or unusable input is `failed`.

- [Transition sets](../transition-tiles/SKILL.md) (`*-transitions.json`), without their preview
  map. A set without a recipe is `skipped`: build it again with `transitions.py` to add one.
- [Rig](../rig/SKILL.md) strips, without a GIF. The script of the base drawing needs its `draw:`
  line, or the old base drawing is used. After a change of shape, do the motion review of the
  `rig` skill. A strip without a recipe is not listed: run `rig.py` on it once more.
- [Breathing loops](../agy-sprite/breathe.md) (a strip whose recipe holds a `still`), from the still
  as this run draws it, or as its file is (an agy still after `recolour.py`). After a change of shape
  of the still, do the [motion review](animation.md#review-the-motion).

The batch does not touch sprites made with agy: recolour the pixel art ones with
[`recolour.py`](../agy-sprite/recolour.md).

Commit the batch command with the project (for instance in its README), as the place of a
transition set's own command.

## Variants

A script that defines `VARIANTS`, axis names to lists of values, draws every version of an
object; `draw` receives the values as keyword arguments (and `frame` with `FRAMES`).

```python
VARIANTS = {"direction": ["down", "left", "up"], "sail": ["none", "half", "full"]}

def draw(palette, direction, sail):
    ...
```

In the directions of a character, what it wears on one side (a shoulder plate, a bag, a scar) stays
on that side of its body: its right shoulder is on the left of the image from the front, on the
right from behind. A mirrored view moves it to the other side: draw it again on its own side. From
behind, draw its back, not its front. Check every direction, mirrored ones and special poses
included.

`draw.py` writes one sheet, one row per combination (the last axis changes fastest), and
`<output>.json` with the keys of an animation (`frames` is 1 without `FRAMES`) and `rows`
(`variant` and `y` of each row). Every image must have the size of the first one. To look at
one version, add `--preview <temporary>.png --only direction=left` (repeatable). `--columns N`
lays the rows of that preview in N columns, and `--ground "#rrggbb"` puts them on the ground
colour. Without `FRAMES`, `--preview <temporary>.gif --ground "#rrggbb"` shows the rows one after
the other, `FRAME_MS` each.

## Techniques

For an outlined, shaded sprite, one hand-placed shade and the same line width everywhere
look unfinished. Draw each part as a mask and compute its lines and shading from that mask.
The values below are for the 64x64 example, in drawing pixels (`SCALE` times the
output); adapt them to the asset and the style document, which wins over these techniques.

- **Parts as masks.** One `L` image per part (head, arm, boot), which
  `mask(size, shape, box, **options)` of `draw_helpers` fills with an `ImageDraw` shape. List the
  parts from back to front, then paint each through its mask.
- **Cut contours.** A character made of balls and capsules, or shaded by blurring its masks, looks
  like a plastic toy. Mix corners and curves in each contour (jaw, elbow, hem, boot, fist), taper
  the limbs, and let a sleeve grow out of the torso with no line at the shoulder.
- **Two line widths.** The silhouette outline is thicker than the inner lines. Compute it
  from the union of the masks (`ImageChops.lighter`), grown with `ImageFilter.MaxFilter`,
  and paint it first. The inner line of a part is its mask minus `MinFilter` of it. Leave a
  margin of at least the outline width around the drawing.
- **Cel shading.** `band(part, offset)` is the mask minus its copy moved by `offset`: the shade band
  moves the copy towards the light, the light band, narrower, away from it. Keep one light
  direction for the whole project. Use a smaller depth for thin parts, or the shade covers
  them, and keep both depths above the inner line width, which hides them otherwise.
- **Translucent colours** (glow) go on their own layer, composited with `alpha_composite`:
  painting them straight on the image replaces its pixels instead of blending. Leave a glowing
  part out of the silhouette outline. Draw a disc shadow under a character only when the
  style document asks for one.
- **Flat details** (eyes, glints) get no line and no shading.

```python
from PIL import Image, ImageChops, ImageFilter
from draw_helpers import band, mask

# masks: the parts from back to front, such as mask(image.size, "ellipse", (64, 32, 192, 146))
# Silhouette outline, before the parts. OUTLINE = 8
union = masks[0]
for part in masks[1:]:
    union = ImageChops.lighter(union, part)
image.paste(palette["outline"], mask=union.filter(ImageFilter.MaxFilter(2 * OUTLINE + 1)))

# Each part, light from the top left. INNER = 4; depth = 20, or 12 for a thin part
image.paste(palette["skin"], mask=part)
image.paste(palette["skin_shade"], mask=band(part, -depth))  # bottom right
image.paste(palette["skin_light"], mask=band(part, depth // 2))  # top left
inner = ImageChops.subtract(part, part.filter(ImageFilter.MinFilter(2 * INNER + 1)))
image.paste(palette["outline"], mask=inner)

# A translucent colour, here a glow, after the parts
layer = Image.new("RGBA", image.size)
layer.paste(palette["glow"], mask=mask(image.size, "ellipse", (184, 86, 246, 148)))
image.alpha_composite(layer)
```

Shade and light colours are palette entries too (here `skin_shade` and `skin_light`): do not
compute them in the script. A complete character drawn this way (do not copy its own copy of the
two helpers, nor its disc shadow unless the style document asks for one) is in
`${CLAUDE_PLUGIN_ROOT}/tests/fixtures/code-drawn/character.py`.
