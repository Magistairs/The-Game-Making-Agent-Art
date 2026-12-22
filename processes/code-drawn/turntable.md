# One subject in many directions

Describe the subject once, as volumes, and `turntable.py` draws it turned to any angle, seen from
above or in isometric view, with the same light in every direction. Nothing is drawn twice: 16
directions cost one description.

## When to use it

- A game seen from above or in isometric view, where a thing turns: a vehicle, a boat, a turret, a
  cart, or a crate, a machine or a building shown from several sides.
- The subject has hard edges and flat faces. A truck, a tank or a house is made of boxes; a
  character, an animal, a tree or a piece of cloth is not, and comes out as a toy made of blocks.
  For those, use [agy-sprite](../agy-sprite/SKILL.md), or draw each direction by hand.
- Not for a front or a side view: with one direction to draw, the usual techniques of
  [the skill](SKILL.md#techniques) give a better drawing.
- Not for pixel art: the edges are smoothed and the tones are computed, so `palette-only` fails.

## The drawing script

```python
"""A 64x64 crate in 16 directions seen from above. Drawn with Pillow <version>.

Re-run from the project root:
    python <plugin>/processes/code-drawn/scripts/draw.py art/crate.py art/palette.json art/crate.png

draw: palette=art/palette.json output=art/crate.png
"""
from turntable import Model, inset, render

SIZE = (64, 64)
ORIGIN = (32, 38)  # where the model's (0, 0, 0) lands, in every direction
VARIANTS = {"direction": [360 * i / 16 for i in range(16)]}

MODEL = Model()
crate = MODEL.box(-10, 10, -10, 10, 0, 14, "crate")
lid = [(-10, -10, 14), (10, -10, 14), (10, 10, 14), (-10, 10, 14)]
crate.mark(inset(lid, 0.15, 0.15), "crate_light")


def draw(palette, direction):
    return render(MODEL, palette, SIZE, ORIGIN, direction, pitch=55)
```

`draw.py` and `redraw.py` let a drawing script import `turntable`: it is the one module a script
may import besides the standard library and Pillow. Build the model once, outside `draw`.
`draw.py` writes one row per direction and `<output>.json`, whose `rows` give the `direction` and
the `y` of each row ([Variants](SKILL.md#variants)).

The model's units are pixels of the final image: `x` to the subject's right, `y` forwards, `z` up,
the ground at `z = 0`. Put (0, 0, 0) where the game turns the subject: the middle of a vehicle.

| Camera | `pitch` | Directions |
|---|---|---|
| Straight down | 90 | any |
| A usual game seen from above | 45 to 60 | 16 turns smoothly; 8 is enough for slow or large things |
| Isometric, tiles twice as wide as tall | 30 | 8 (multiples of 45), or 16 |

`direction` turns clockwise on the screen and 0 faces east, as `atan2(dy, dx)` of a move in
degrees. The game picks the row `round(angle / step) % count`. Take the pitch, the light
(`light=`, towards the light, x east, y south, z up) and the outline width (`ink=`) from the style
document: one camera and one light for every subject of the project. Never mirror a direction to
save a row: the light would change sides.

## Describe the model

Each method of `Model` adds one convex volume of one material (a colour name of the palette) and
returns it:

- `box(x0, x1, y0, y1, z0, z1, material, chamfer=0)`: a box, its top edges cut with `chamfer`.
- `stack([(z, outline), ...], material)`: outlines of `(x, y)` points from the bottom to the top,
  joined by flat faces. A bonnet or a roof is a box whose last outline is smaller.
- `drum(x, y, z0, z1, radius, material, sides=10)`: an upright cylinder (a barrel, a chimney).
- `wheel(x0, x1, y, z, radius, material)`: a wheel on an axle along `x`.
- `rings(rings, material)`: any volume through rings of `(x, y, z)` points.

`rect(x0, x1, y0, y1)`, `circle(x, y, radius, sides)` and `turned(points, pivot, degrees)` give
outlines.

Details are painted on the faces, and show when their face does:

- `part.mark(points, colour)`: a flat shape lit like its face (a stripe, a panel, a window);
  `flat=True` keeps the palette colour (a lamp, a glint).
- `part.line(points, colour, width, facing=face)`: a line on a face (a door, a plank);
  without `facing` it always shows (an aerial).
- `inset(quad, across, along)` shrinks a face into a window; `point_on(quad, across, along)` gives
  a point of it.

What makes it read as a drawing and not as blocks:

- **Break the big boxes.** A body made of one box is a brick. Give a vehicle its bonnet, its cab,
  its bed, its bumpers and its wheels as separate volumes, and slope one face in each (`stack`
  with a smaller top, `chamfer`).
- **Marks on every large face.** A face of more than about 12 pixels with nothing on it looks
  empty: add its panel lines, stripe, grille, handle or planks. Keep them 1 pixel or wider.
- **A load, a crew, a tool.** Small volumes on top (crates, a barrel, a beacon) show the turn
  better than the body does, because each side of them looks different.
- **Let the ground show.** Lift the chassis above the ground between the wheels; a body that goes
  down to the ground is a block.
- **Make the front and the back differ** (lamps, grille, load): at 16 directions the eye must
  tell at once where the subject is heading.

## The palette

One entry per material, and five more:

```json
{
  "light": "#fff3cf", "shadow": "#8f84c4",
  "ink": "#2a2230", "ink_tint": "#b8a6c0", "ground_shadow": "#1e1a3066"
}
```

A face takes one of five flat tones from the light it receives: its material mixed towards
`light`, or multiplied by `shadow`. This is the exception to the rule that shades are palette
entries: 16 directions of 30 materials cannot be shaded by hand. `ink` is the outline of the
silhouette (`ink=0` for none), `ink_tint` multiplies a face's colour for its edges, and
`ground_shadow` is the cast shadow, drawn in the image (`shadow=0` when the game draws its own).

## What the ordering cannot do

Volumes are painted from the farthest to the nearest, and one volume is wholly in front of
another or wholly behind it. So:

- **Keep each volume outside the others.** Touching is fine; one that enters another is painted
  wrongly in some directions.
- **Split what is not convex.** A bed with boards is a floor and four boards, not a hollow box.
- **Lay marks just on a face,** never inside the volume.

## Review

`render` refuses an image whose drawing reaches the edge (it would be cut): make the image larger
or move the origin. Then look at every direction, not at one:

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/code-drawn/scripts/draw.py" <script.py> <palette.json> <output.png> --preview <temporary>.png --scale 3 --columns 4 --ground "#rrggbb"
python3 "${CLAUDE_PLUGIN_ROOT}/processes/code-drawn/scripts/draw.py" <script.py> <palette.json> <output.png> --preview <temporary>.gif --scale 3 --ground "#rrggbb"
```

The first lays the directions in a grid on the ground colour; the second shows them one after the
other, `FRAME_MS` each: the subject turns. Check, and fix until each holds:

1. No part shows through another, in any direction. Look at the diagonals: that is where a wrong
   order appears.
2. The subject turns around one point: nothing slides in the GIF.
3. The light stays on the same side of the image in every direction.
4. The front reads at a glance in every direction.
5. No large empty face, no detail thinner than a pixel, at the size of the game (`--scale 1`).
6. Shown to the user before the game uses it, like any first asset of a kind.

A complete example, seen from above and in isometric view from the same model:
`${CLAUDE_PLUGIN_ROOT}/examples/truck/`.
