## Pixel art

agy draws each pixel of the art as a block of image pixels, and `pixel_grid.py` turns each block
into exactly one pixel, in the palette's colours. [code-drawn](../code-drawn/SKILL.md#pixel-art)
makes pixel art too. This way looks richer, but uses agy quota and keeps a committed image;
`code-drawn` is exact, free and replayed from a script. When the project has not chosen, give the
user both and let them choose; with no user to ask, go on here only if the ticket or plan names
this process.

For generation, follow [agy-sprite](SKILL.md) with the changes below.

**One pixel size.** Every asset of a project has the same pixel size: one drawn block is one
pixel of the game. Never scale an asset to fit, and do not use the output of `still.py` or
`sheet.py`, which scale: `pixel_grid.py` replaces them. An asset at another size is drawn again.

Check Python 3.11+ and Pillow before generation. Always use the [step 2 paths](SKILL.md#2-choose-the-paths)
with an `.agy` image for a still, even without a contract. Take the size in drawn pixels
from the kind or, failing that, the style document. If neither gives a size, ask or stop
and report it. The script stands the subject on the bottom edge, so use `code-drawn` for
a `centre` kind (an icon).

**Prompt.** Replace `Not pixel art.` in the [step 3 template](SKILL.md#3-write-the-prompt) with

```text
True low-resolution pixel art: the whole image is a canvas of {columns} x {rows} pixels, enlarged
with hard square edges. Every drawn pixel is one square block of the same size. The subject is
{width} x {height} of these pixels. The finest details and the steps of a curve are ONE pixel:
never draw with blocks of 2 x 2 equal pixels. Flat clusters of colour, no blur, no
anti-aliasing, no half pixels, no gradients.
```

The subject must fit its kind with one empty pixel on the left, the right and the top. For a new
character, also give an accepted one (its `.agy` image or sheet) under `Reference images`, and ask
for its size of pixel, height and proportions.

**Guide image.** A prompt alone does not fix the size of a pixel. For a building or another large
object, first draw a free guide: an accepted character at its real size, beside a plain block
where the object goes, on the canvas of the prompt. Save this as `<asset folder>/<name>.guide.py`,
with your own canvas, boxes and character (the numbers are those of one example):

```python
"""Guide for agy: the place and size of the building, beside the character. Not a game asset."""
from pathlib import Path

from PIL import Image, ImageDraw

CANVAS = (256, 192)  # in drawn pixels, with the proportions of the image asked of agy
GROUND = 176  # the row under the feet of the character and the foot of the wall


def draw(palette):
    image = Image.new("RGBA", CANVAS, "#ff00ff")
    pen = ImageDraw.Draw(image)
    pen.rectangle((24, 48, 163, 112), fill="#8a8a8a")  # roof
    pen.rectangle((30, 113, 157, GROUND - 1), fill="#c8c8c8")  # front wall
    pen.rectangle((78, 124, 109, GROUND - 1), fill="#5a5a5a")  # door
    with Image.open(Path(__file__).with_name("hero.png")) as sheet:
        hero = sheet.convert("RGBA").crop((0, 0, 48, 64))  # the first frame, never resized
    image.alpha_composite(hero, (200, GROUND - hero.height))
    return image
```

`draw.py` writes it enlarged, each drawn pixel an exact 8x8 block (`python` on Windows):

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/code-drawn/scripts/draw.py" <asset folder>/<name>.guide.py <palette.json> <temporary>.png --preview <asset folder>/<name>.guide.png --scale 8
```

Look at the guide, then put these lines in the prompt in place of the `Composition` ones:

```text
Reference image <asset folder>/<name>.guide.png is the LAYOUT and the PIXEL GRID: a canvas of
{columns} x {rows} pixels enlarged with hard square edges. Repaint this same canvas. Keep the
character exactly as it is: same place, same size, same pixels. Replace the grey block by
{the object}, at exactly the same place and size: {what each grey part is}. Its pixels are exactly
as big as the character's. Do not enlarge it. Nothing else: no text, no ground, no shadow on the
ground.
```

agy keeps the grid, but may still draw the object larger than its block: leave room around it.

**Convert,** in place of `still.py` (`python` on Windows). With a guide, `--grid` is its canvas, and
`--columns` the number of columns to keep from the left, up to an empty one between the object and
the character, who is there for scale only:

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/agy-sprite/scripts/pixel_grid.py" <asset folder>/<name>.agy.<png or jpg> <asset folder>/<name>.png <palette.json> --size <width>x<height> --grid <columns>x<rows> --columns <N>
```

Without a guide, leave `--columns` out, and give `--block <LOW>-<HIGH>` in place of `--grid` when
agy did not keep the canvas you asked for: the size range of a drawn block in image pixels, read
on the image (one pixel of the outline), such as `8-10`. With a contract and a kind, run
[`check_asset.py` from step 5](SKILL.md#5-convert-check-and-commit) on the converted PNG.
Commit only on exit 0.

### Pixel art sprite sheets

Follow the [sprite sheet guide](sheet.md). Run its `sheet.py` command in a temporary output
folder for the checks only. Write the strip from the original sheet with this command

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/agy-sprite/scripts/pixel_grid.py" <asset folder>/<name>.<png or jpg> <asset folder>/<name>-strip.png <palette.json> --size <width>x<height> --block <LOW>-<HIGH> --frames <N> --head <rows>
```

`--size` is that of one frame, and `--head` the number of rows, from the top, that hold the head
and that no arm or leg enters: it keeps the frames aligned. Write `<asset folder>/<name>-strip.json`
next to it, with your numbers:

```json
{"image": "<name>-strip.png", "frames": 4, "frameWidth": 48, "frameHeight": 64, "frameMs": 150}
```

Steady a front or back walk as in the sheet guide. When its outline has one colour and changes thickness between
frames, add `--outline <palette.json> <entry>`, with the palette entry of that colour: it removes the
old outline, up to 2 pixels thick, and draws one of 1 pixel around every frame. An outline in several
shades would get a second line around it: leave the option out. Pass the same option for the front and
the back.

[Review the motion](sheet.md#review-the-motion) at game size on the strip itself.
With a contract, run [`check_asset.py`](sheet.md#check-the-strip) on the strip.
Always run `check_frames.py` on pixel art strips. A defect blocks the commit.

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/check_frames.py" <asset folder>/<name>-strip.png <asset folder>/<name>-strip.json <palette.json>
```

For several directions, name the strips `<name>-<direction>-strip.png`. No script writes a
mirrored one: when the user accepts a mirror, the game flips the strip as it draws it.

### Conversion failures and commits

When `pixel_grid.py` refuses (exit 1, one `FAIL` line, nothing written), first correct its
options, which is free: the canvas, the block size, the column. If the image itself is at fault,
commit nothing, report the line and propose a change; run agy again only as a [retouch](SKILL.md#retouches):

| Failed check | Change to propose |
|---|---|
| `grid` | no regular grid: give a guide, or an accepted asset as the reference of the pixel size |
| `coarse` | drawn in 2x2 blocks, twice too coarse: give an accepted asset as the reference, "drawn exactly as finely" |
| `background` | ask again for flat `#ff00ff` |
| `columns`, `frames` | the subject is missing or touches its neighbour: ask for wider gaps |
| `size` | the subject is larger than its kind: ask for its size again, or let the user enlarge the kind. Never scale it |

**Commit** agy's image, the prompt, the guide and its script if there is one, the result and, for a
strip, its `.json`. Commit the `pixel_grid.py` command, and the `steady.py` one if it ran, with the
project too (for instance in its README): run on the committed image with the same palette, they
rebuild the asset for free, to the same pixels. After a palette change, recolour the asset instead, as in [Recolour](recolour.md).
