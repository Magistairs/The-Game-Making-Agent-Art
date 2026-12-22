---
name: code-drawn
description: Use when drawing replayable PNG sprites, icons, UI, effects or backgrounds in Python with Pillow, including pixel art, or one vehicle or object in many directions (seen from above, isometric). Free, unattended, no agy. Not for SVG.
---

# Code-drawn art

One asset = one drawing script + the project's palette file = one PNG. Running it again
gives the same file.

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
- Import only the standard library and Pillow (and `turntable`, for
  [many directions](turntable.md)). Use `pathlib` for paths and no shell call, so that the
  script runs on Linux and Windows.
- In the docstring, keep the re-run command and the Pillow version (`draw.py --version`).
- Also in the docstring, one line that the batch command reads, with paths relative to the
  project root: `draw: palette=<path> output=<path> [preview=<path>] [scale=N] [palette-only]`.
  Quote a path that holds spaces, and use `/` in paths. `preview` is the enlarged copy (8x, or
  `scale`), only for a project that commits one to show it in its docs. `palette-only`, for
  pixel art, means what `draw.py --palette-only` means.

## Techniques

For an outlined, shaded sprite, one hand-placed shade and the same line width everywhere
look unfinished. Draw each part as a mask and compute its lines and shading from that mask.
The values below are for the 64x64 example, in drawing pixels (`SCALE` times the
output); adapt them to the asset and the style document, which wins over these techniques.

- **Parts as masks.** One `L` image per part (head, arm, boot), filled with 255 by
  `ImageDraw`. List the parts from back to front, then paint each through its mask.
- **Cut contours.** A character made of balls and capsules, or shaded by blurring its masks, looks
  like a plastic toy. Mix corners and curves in each contour (jaw, elbow, hem, boot, fist), taper
  the limbs, and let a sleeve grow out of the torso with no line at the shoulder.
- **Two line widths.** The silhouette outline is thicker than the inner lines. Compute it
  from the union of the masks (`ImageChops.lighter`), grown with `ImageFilter.MaxFilter`,
  and paint it first. The inner line of a part is its mask minus `MinFilter` of it. Leave a
  margin of at least the outline width around the drawing.
- **Cel shading.** The shade band is the mask minus its copy moved towards the light; the
  light band, narrower, is the mask minus its copy moved away from it. Keep one light
  direction for the whole project. Use a smaller depth for thin parts, or the shade covers
  them, and keep both depths above the inner line width, which hides them otherwise.
- **Translucent colours** (glow) go on their own layer, composited with `alpha_composite`:
  painting them straight on the image replaces its pixels instead of blending. Leave a glowing
  part out of the silhouette outline. Draw no disc shadow under a character unless the style
  document asks for one: it seems to walk on a saucer.
- **Flat details** (eyes, glints) get no line and no shading.

```python
from PIL import Image, ImageChops, ImageDraw, ImageFilter

def mask(shape, box, **options):  # mask("ellipse", (64, 32, 192, 146))
    image = Image.new("L", (SIZE * SCALE, SIZE * SCALE))
    getattr(ImageDraw.Draw(image), shape)(box, fill=255, **options)
    return image

def band(part, offset):
    moved = Image.new("L", part.size)
    moved.paste(part, (offset, offset))  # not ImageChops.offset, which wraps around
    return ImageChops.subtract(part, moved)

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
layer.paste(palette["glow"], mask=mask("ellipse", (184, 86, 246, 148)))
image.alpha_composite(layer)
```

Shade and light colours are palette entries too (here `skin_shade` and `skin_light`): do not
compute them in the script. A complete character drawn this way (do not copy its disc shadow) is
in `${CLAUDE_PLUGIN_ROOT}/tests/fixtures/code-drawn/character.py`.

## Pixel art

When the style document asks for pixel art, these rules replace the `SCALE` drawing and the
Techniques above:

- **Final grid size.** Make the image at the grid size the style document gives for the
  asset (16x16, 32x32...): never draw bigger then downscale, and never `reduce` or `resize`
  in the script. If no size is given, ask, or stop and report it when unattended.
- **No anti-aliasing.** Each pixel is one flat colour or fully transparent. No blur or
  smoothing filter, no resampled rotation; set `pen.fontmode = "1"` before drawing text.
- **Palette colours only.** Shades, lights and dithering are palette entries placed pixel by
  pixel. Do not blend (`alpha_composite`, `Image.blend`), which makes new colours.

The look (grid size, shades, light, outline, dithering) comes from the style document: none
has a default. The shades of a material are the palette entries `<material>-1` (darkest) to
`<material>-N`, which `setup` builds with `ramp.py`.
A small sprite or a detail is typed as a text grid, one character per pixel:

```python
import random
from PIL import Image, ImageDraw

COLOURS = {"o": "outline", "g": "gold"}  # "." stays transparent
GRID = (".oo.", "oggo", "oggo", ".oo.")

def stamp(pen, grid, left, top, colours):  # "." leaves what is under
    for y, row in enumerate(grid):
        for x, key in enumerate(row):
            if key != ".":
                pen.point((left + x, top + y), fill=colours[key])

def draw(palette):
    image = Image.new("RGBA", (len(GRID[0]), len(GRID)))
    colours = {key: palette[name] for key, name in COLOURS.items()}
    stamp(ImageDraw.Draw(image), GRID, 0, 0, colours)
    return image
```

**Larger than a typed grid:** shapes first, then pixel passes. Each part is a set of pixels
drawn at the final size. Paint and shade the parts from back to front, `stamp` the typed
details (eyes, buckles) over them, and outline last.

```python
def part(size, shape, box, **options):  # part((24, 32), "ellipse", (4, 2, 19, 15))
    mask = Image.new("1", size)  # a "1" image is never anti-aliased
    getattr(ImageDraw.Draw(mask), shape)(box, fill=1, **options)
    return {(x, y) for x in range(size[0]) for y in range(size[1]) if mask.getpixel((x, y))}
```

**Shading from one light,** the same for the whole project: a middle shade, the rim facing
the light one step lighter, a wider band away from it one step darker (with two shades, remove
from the loop the step your palette lacks). With more, add bands and cast shadows. Dither between
two bands only if the style document wants it (every other pixel: `(x + y) % 2`).

```python
LIGHT = (-1, -1)  # towards the light, as the style document says (here the upper left)

def rim(pixels, dx, dy):  # the pixels whose neighbour (dx, dy) away is outside the part
    return {(x, y) for x, y in pixels if (x + dx, y + dy) not in pixels}

def shade(pen, palette, pixels, material, middle, depth):
    for step, band in ((middle, pixels), (middle + 1, rim(pixels, *LIGHT)),
                       (middle - 1, rim(pixels, -LIGHT[0] * depth, -LIGHT[1] * depth))):
        for xy in band:
            pen.point(xy, fill=palette[f"{material}-{step}"])
```

**Round volumes:** the rim suits small sprites with few shades, but leaves a bigger part flat. For
a rounded part (head, limb, bag) whose material has 4 shades or more, pick the shade of each
pixel from the direction the surface faces there: the more it faces the light, the lighter.

```python
import math

LIGHT_3D = (-0.5, -0.62, 0.6)  # LIGHT with a part towards the viewer; its length is 1
CUTS = (0.2, 0.66, 0.93)  # the light where shades 3, 4 and 5 start (two cuts for 4 shades)

def ball(pixels):  # pixel -> (dx, dy), from -1 to 1: where the surface faces, (0, 0) the viewer
    xs, ys = zip(*pixels)
    left, right, top, bottom = min(xs), max(xs), min(ys), max(ys)
    return {(x, y): ((2 * x - left - right) / (right - left + 1),
                     (2 * y - top - bottom) / (bottom - top + 1)) for x, y in pixels}

def mirror(faces, width):  # before the shading: the directions turn with the shape
    return {(width - 1 - x, y): (-dx, dy) for (x, y), (dx, dy) in faces.items()}

def shade_round(pen, palette, faces, material):
    for xy, (dx, dy) in faces.items():
        viewer = math.sqrt(max(1 - dx * dx - dy * dy, 0))
        light = dx * LIGHT_3D[0] + dy * LIGHT_3D[1] + viewer * LIGHT_3D[2]
        step = 2 + sum(light > cut for cut in CUTS)  # shade 1 is left to the outline
        pen.point(xy, fill=palette[f"{material}-{step}"])
```

For a flatter part, multiply `dx` or `dy` by less than 1; for a slanted limb, measure them from
its axis (`capsule` in the example below).

**Mirrored views:** mirror the shapes first (the typed details too), then shade them, with either
method: the light stays on the same side in the left and the right views. Flipping the shaded
image, in the script or in the game, moves the light to the other side. Complete example of
both: `${CLAUDE_PLUGIN_ROOT}/examples/courier/courier-walk.py`.

**Groups of pixels:** draw clusters. A lone pixel, with no neighbour of its colour, even
diagonal, reads as noise: keep only those you mean (the glint of an eye). Print them as you work:

```python
def lone(image):
    pixels, (width, height) = image.load(), image.size
    return [(x, y) for x in range(width) for y in range(height) if pixels[x, y][3] and not any(
        pixels[i, j] == pixels[x, y] and (i, j) != (x, y)
        for i in range(max(x - 1, 0), min(x + 2, width))
        for j in range(max(y - 1, 0), min(y + 2, height)))]
```

**Outline,** as the style document says: all round, only on the side away from the light, or
none (do not call this). It goes outside the shapes, so leave a margin.

```python
def outline(pixels, dark_side_only):
    steps = ((1, 0), (-1, 0), (0, 1), (0, -1))
    around = {(x + i, y + j) for x, y in pixels for i, j in steps} - pixels
    if dark_side_only:
        around = {(x, y) for x, y in around
                  if (x + LIGHT[0], y) in pixels or (x, y + LIGHT[1]) in pixels}
    return around  # paint these in the outline colour
```

**A ground tile without a visible repeat:** wrap every coordinate with `%`, put one detail at
a random place in each cell of a grid (no clump, no bare area), one step from the base shade,
and nothing that can be counted (a stone or a flower is an object the game places).

```python
def ground(palette, material, middle, details, size, cell, seed):  # size: a multiple of cell
    rng = random.Random(seed)
    image = Image.new("RGBA", (size, size), palette[f"{material}-{middle}"])
    pen = ImageDraw.Draw(image)
    for top in range(0, size, cell):
        for left in range(0, size, cell):
            x, y = left + rng.randrange(cell), top + rng.randrange(cell)
            for dx, dy, step in rng.choice(details):  # one detail: a cluster of (dx, dy, step)
                pen.point(((x + dx) % size, (y + dy) % size), fill=palette[f"{material}-{step}"])
    return image
```

Check it: `python3 "${CLAUDE_PLUGIN_ROOT}/processes/agy-tiles/scripts/tiles.py" check <tile.png> --preview-folder <temporary folder>`.
A pass is not enough: look at the 3x3 preview, and if a pattern shows, lower the contrast of
the shades or try other seeds.
Look at every result with the nearest-neighbour preview of the next section; any other
resampling blurs the pixels. Add `--palette-only` to its draw command: it writes nothing and
lists the off-palette colours if a pixel is not a palette colour. Add `palette-only` to its
`draw:` line too, so that the batch command checks it. Complete examples, under
`${CLAUDE_PLUGIN_ROOT}`: `examples/pixel-potion/` (a typed grid) and `examples/pixel-meadow/`
(a scene: a character built from shapes on a ground of several tiles; copy its techniques, not its
layout: write one script per asset).

## Animation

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
redraw keeps the keys `asset_data.py` added there: run it again when the drawing changes. It
writes nothing, and exits 1, unless every frame has the size of frame 0, no frame but the last
one (an effect that disappears) is fully transparent and, with `GROUNDED`, the lowest opaque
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
included (exit 0 clean, 1 defects, 2 usage error; `--json`, `--island-size N`):

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/check_frames.py" <strip.png> <strip.json> <palette.json>
```

A looping GIF to watch, on the ground colour of the style document (do not commit it):

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/code-drawn/scripts/draw.py" <script.py> <palette.json> <output.png> --preview <temporary>.gif --ground "#rrggbb"
```

### Review the motion

Once `draw.py` exits 0 (the frame checks pass), render the review sheet and look at it (`python`
on Windows; do not commit it):

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/motion_sheet.py" <output.png> <output.json> <temporary>.png --ground "#rrggbb" [--track x,y]
```

Answer each item of the [motion checklist](motion-checklist.md) in your report. Fix the script,
draw and render again until each item holds; report any item that still does not hold, and why.
An animation is not done before that.

### Breathing loop from a still character

For a standing character that only breathes (an idle animation), draw no frames: `breathe.py` makes
the loop from its still PNG, whatever drew it. Use `FRAMES` when something else must move (a blink,
an arm, hair). `python` on Windows:

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/breathe.py" <still.png> <name>-idle.png --head <rows> --chest <rows> [--depth <pixels>]
```

`--head` and `--chest` are numbers of rows from the top of the image, down to the end of the head
(just under the chin, or on the neck when it shows) and of the chest (the waist). Read them on the
enlarged preview. The head sinks by `--depth` pixels (1 by default), then the chest; the head comes
back up, then the chest. Nothing below the chest moves and no colour is added. It writes a strip of
4 frames and its `.json` (`frameMs` is 320).

Run `check_frames.py` on the strip as above, then [review the motion](#review-the-motion) as for any
other animation. What you fix is the rows and the depth: the last row of the head is repeated while
the head is up and the chest still down, so a thick chin line there means a smaller depth or a
`--head` on the neck. With a style contract, also run `check_asset.py` on the strip with the still's
kind. The `.json` holds a `recipe` (the still's path and these values), so the
[batch command](#run-and-re-run) rebuilds the strip when the still changes; the still and the
strip must be on the same Windows drive.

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
- [Breathing loops](#breathing-loop-from-a-still-character) (a strip whose recipe holds a `still`),
  from the still as this run draws it, or as its file is (an agy still after `recolour.py`), with
  the head, chest and depth values of the recipe and `breathe.py`'s limits only. After a change of
  shape of the still, the stored rows may cut the head or the chest in the wrong place and the
  batch accepts them: do the [motion review](#review-the-motion). A loop without a recipe is not
  listed: run `breathe.py` on it once more.

The batch does not touch sprites made with agy: recolour the pixel art ones with
[`recolour.py`](../agy-sprite/recolour.md).

Commit the batch command with the project (for instance in its README), as the place of a
transition set's own command.
