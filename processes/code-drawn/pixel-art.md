# Pixel art

When the style document asks for pixel art, these rules replace the `SCALE` drawing and the
Techniques of the [skill](SKILL.md); the rest of it still applies:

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

The helpers below are in `draw_helpers.py`, which a drawing script imports. Do not copy their code
into the script. In a script that already holds its own copy, leave it: it gives the same image.

## A small sprite or a detail

Type it as a text grid, one character per pixel, and draw it with
`stamp(pen, grid, left, top, colours)`; `.` leaves what is under:

```python
from PIL import Image, ImageDraw
from draw_helpers import stamp

COLOURS = {"o": "outline", "g": "gold"}  # "." stays transparent
GRID = (".oo.", "oggo", "oggo", ".oo.")

def draw(palette):
    image = Image.new("RGBA", (len(GRID[0]), len(GRID)))
    colours = {key: palette[name] for key, name in COLOURS.items()}
    stamp(ImageDraw.Draw(image), GRID, 0, 0, colours)
    return image
```

## Larger than a typed grid

Shapes first, then pixel passes. Each part is a set of pixels drawn at the final size:
`part(size, shape, box, **options)` gives those of an `ImageDraw` shape, such as
`part((24, 32), "ellipse", (4, 2, 19, 15))`. Paint and shade the parts from back to front, `stamp`
the typed details (eyes, buckles) over them, and outline last.

**Shading from one light,** the same for the whole project:
`shade(pen, palette, pixels, material, middle, depth, light)` paints the part in the shade
`middle`, the rim facing the light one step lighter, and a band of `depth` pixels away from it one
step darker. `light` points towards the light, as the style document says: `(-1, -1)` is the
upper left. The palette needs the three shades. With two shades, paint the part yourself and add
only the band you have with `rim(pixels, dx, dy)`, the pixels whose neighbour `(dx, dy)` away is
outside the part. With more, add bands with `rim` and cast shadows. Dither between two bands only
if the style document wants it (every other pixel: `(x + y) % 2`).

**Round volumes:** the rim suits small sprites with few shades, but leaves a bigger part flat. For
a rounded part (head, limb, bag) whose material has 4 shades or more, pick the shade of each
pixel from the direction the surface faces there: the more it faces the light, the lighter.

- `ball(pixels)` gives that direction, `(dx, dy)` from -1 to 1, for each pixel of a part. For a
  flatter part, multiply `dx` or `dy` by less than 1; for a slanted limb,
  `capsule(start, end, first, last)` measures them from its axis (radius from `first` to `last`),
  and `typed(rows, left, top, keys, curve_x=1.0, curve_y=1.0)` does the same for a typed grid.
- `shade_round(pen, palette, faces, material, light, cuts)` paints it. Here `light` has a third
  number, the part towards the viewer, and a length of 1, such as `(-0.5, -0.62, 0.6)`. `cuts` are
  the amounts of light where shades 3, 4 and 5 start, such as `(0.2, 0.66, 0.93)` (two cuts for 4
  shades). Shade 1 is left to the outline.

**Mirrored views:** mirror the shapes first (the typed details too), then shade them, with either
method: the light stays on the same side in the left and the right views. `mirror(faces, width)`
mirrors what `ball` gives. Flipping the shaded image, in the script or in the game, moves the light
to the other side. Complete example of both: `${CLAUDE_PLUGIN_ROOT}/examples/courier/`.

**Groups of pixels:** draw clusters. A lone pixel, with no neighbour of its colour, even
diagonal, reads as noise: keep only those you mean (the glint of an eye). As you work, print
`lone(image)`, their positions.

**Outline,** as the style document says: `outline(pixels)` gives the pixels all round, and
`outline(pixels, light)`, with the `light` of `shade`, only those on the side away from the light;
paint them in the outline colour. For no outline, do not call it. It goes outside the shapes, so
leave a margin.

## A ground tile without a visible repeat

`ground(palette, material, middle, details, size, cell, seed)` draws one: it wraps every coordinate
and puts one detail at a random place in each cell of a grid (no clump, no bare area). `size` is a
multiple of `cell`, and each detail is a cluster of `(dx, dy, shade)`. Keep the details one step
from the shade `middle`, and draw nothing that can be counted (a stone or a flower is an object the
game places).

Check it: `python3 "${CLAUDE_PLUGIN_ROOT}/processes/agy-tiles/scripts/tiles.py" check <tile.png> --preview-folder <temporary folder>`.
A pass is not enough: look at the 3x3 preview, and if a pattern shows, lower the contrast of
the shades or try other seeds.

## Check the result

Look at every result with the nearest-neighbour preview of
[Run and re-run](SKILL.md#run-and-re-run); any other resampling blurs the pixels. Add
`--palette-only` to its draw command: it writes nothing and lists the off-palette colours if a pixel
is not a palette colour. Add `palette-only` to the script's `draw:` line too, so that the batch
command checks it.

Complete examples, under `${CLAUDE_PLUGIN_ROOT}`: `examples/pixel-potion/` (a typed grid) and
`examples/pixel-meadow/` (a scene: a character built from shapes on a ground of several tiles; copy
its techniques, not its layout: write one script per asset).
