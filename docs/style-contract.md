# Style contract

One JSON file per project that holds the facts of its style document that a script can
check, so that no process has to read them again from prose. Light direction, shading model
and mood are not in it: they stay prose in the style document.

The file is one JSON object in UTF-8. **Every field is required except `heightUnits`,
`groundTile`, `joins` and a kind's `ground`: the format has no default value** (the plugin has no preset, see
[product.md](design/product.md)). No other field is allowed, at the top or inside an object,
so that a typo does not pass silently.

## Undecided fields

A field that is present with the value `null` is not decided yet. Leaving a required field out
stays an error. These fields can be undecided: `view`, `pixelArt`, `unit`, `ground`, `outline`
as a whole and, in a kind, `size`, `anchor`, `heightUnits` and `groundTile`. `palette` and
`kinds` are always needed. No script fills in a value for an undecided field:

| Script | With an undecided field |
|---|---|
| `contract.py` | Accepts the contract and lists the field. |
| `check_asset.py`, `kit_check.py` | Skip each check that needs it, say so in a `skip` line and run the others. |
| `plan.py check` | Accepts `?` as the Size of a kind whose `size` is undecided, and only there. A size given there is not compared: a `skip size` line says so, which is not a fault. |
| `plan.py next` | Prints the entry, then one `undecided:` line per undecided field of its kind. |
| `still.py`, `sheet.py` (`agy-sprite`) | Need `size` and `anchor`, and `heightUnits` and `unit` for a kind that has `heightUnits`. |
| `scene.py` | Needs `unit` and the `anchor` of each object's kind. |
| `asset_data.py` | Needs `anchor`, and `unit` with `--footprint`. |

A script that needs the field exits 2 with one line that names it, and writes nothing.

`"outline": null` (not decided yet) is not `outline.colour: null`, which is a decision: no
outline all round.

## Check a contract

```
python3 processes/setup/scripts/contract.py <contract.json>
```

A valid contract exits 0 and prints one summary line per kind, then one line per undecided
field, such as `undecided: kinds.house.size`. An invalid one exits 1 and
prints one line per problem, starting with the name of the field, such as
`kinds.icon.size`. When the file itself is not a JSON object, the one line starts with its
path.

## Check an asset

```
python3 processes/setup/scripts/check_asset.py <contract.json> <asset.png> --kind <name> [--ground <colour>]
```

`--ground` names the palette colour of the ground the asset stands on in the game (a village prop on
the grass, a deck object on the wood). The contrast check then uses it in place of the contract's
`ground`. A name that is not in the palette is a usage error (exit 2). A kind can also name its
own ground with `ground`, and the edges it joins its neighbours on with `joins` (see the
[kind fields](#fields)); `--ground` wins over the kind's `ground`.

It prints one `ok` or `fail` line per check that applies (size, alpha, anchor, margin,
contrast, palette share, outline) and exits 1 when one fails, 2 on a usage error: unknown
kind, invalid contract or unreadable file. Palette share is a report and never fails. On a
walk sheet whose `.json` holds `groundPerFrame`, it also prints one `warn groundPerFrame` line
when the stored value matches no row that `ground.py` can measure on the current image: run
`ground.py` again. The warning changes neither the checks nor the exit code. It
writes nothing. The thresholds are the constants at the top of the script.

**Contrast.** What makes a subject readable on its ground is where the two meet: its edge, the
opaque pixels with a side that is transparent or outside the image (an outline, when there is
one). Each edge pixel is compared with the ground colour by its CIE76 colour difference (delta E,
the distance in CIELAB, under the D65 white), so that hue counts as well as lightness, and the
check takes the mean over the edge. It passes at `MIN_CONTRAST` (20) or more, and prints the
number and the threshold, such as `ok contrast: 60.3 delta E between its edge and the ground (at
least 20)`. A subject made of a dark and a light part, or a red one on a green ground of the same
brightness, passes; a flat subject a little lighter than the ground, in the same hue, fails. The
measure uses only the asset and the ground colour: the same files give the same number.

**Outline.** The check passes when at least `MIN_OUTLINE_SHARE` (50 %) of the edge pixels have the
outline colour and, when `outline.width` is above 0, the measured width is within
`WIDTH_TOLERANCE` (0.5 pixel) of it. The width is measured from every edge pixel of the outline
colour that has exactly one side not opaque (a corner pixel has two and is left out): the run of
outline-colour pixels going away from that side, and the width is the median run. The line prints
it next to the share, such as `fail outline: 100.0% of the edge pixels (at least 50%), 1 pixel
wide, the contract asks for 3`. With `outline.width` 0 or `outline.colour` `null`, no width is
checked. Only the outline around the silhouette counts, not inner lines.

A check that needs an [undecided field](#undecided-fields) is one line such as `skip size:
kinds.house.size is undecided` (one for a whole animation sheet) and never fails. While
`groundTile` is undecided, `opaque`, `margin`, `contrast` and `outline` are skipped, since it
decides which of them apply. An image with no opaque pixel still fails `anchor`.

**Animation sheet.** A PNG whose `<asset>.json` holds `frames` (with `frameWidth`,
`frameHeight` and, for several rows, `rows`: the data `code-drawn` writes) is a sheet, and the
kind's `size` is the size of one frame. `size`, `alpha` and `margin` are checked on every
frame; `anchor`, `contrast`, `palette share` and `outline` on the first frame of each row, the
frame `asset_data.py` measures, so that an attack or a long step may lean to one side. Each
line names its row (its variant, else `row <n>` when there are several) and its frame, such
as `fail margin (dir=left, frame 1)`. Data that does not match the image gives one error line
and exit 2. A PNG without `frames` is checked as one image.

## Asset data for a game

```
python3 processes/setup/scripts/asset_data.py <contract.json> <asset.png> --kind <name> [--footprint <columns>x<rows>]
```

It writes `<asset>.json` next to the PNG, the file a game loads instead of hard-coding
numbers for each sprite. Run it again when the image changes. An unknown kind, a malformed
`--footprint`, a fully transparent image or an existing `<asset>.json` that is not an asset
data file (no `image` key) gives one error line and exit 2, and nothing is written.

```json
{
  "image": "house.png",
  "width": 48,
  "height": 64,
  "anchor": [24, 62],
  "box": [4, 10, 44, 63],
  "footprint": { "columns": 3, "rows": 2, "unit": 16 }
}
```

| Key | Definition |
|---|---|
| `image` | File name of the PNG. |
| `width`, `height` | Size of the PNG, in pixels. |
| `anchor` | `[x, y]` of the pixel placed on the object's map position. `x` is the middle of `box`; `y` is its lowest row for a `bottom-centre` kind, its middle for a `centre` one. A half pixel is rounded down. |
| `box` | `[left, top, right, bottom]` of the opaque pixels (alpha 128 or more); `right` and `bottom` are just outside them. |
| `footprint` | Only with `--footprint`: the tiles the object blocks, centred on the anchor and extending up from it, and the contract's `unit`. |

For a sprite strip (`<asset>.json` already holds `frames`, as `agy-sprite` writes it), its
keys are kept, the ones above are added, and `anchor` and `box` are measured on the first
frame.

To draw an object standing at the map position `(px, py)`, in pixels:

```
for object in sorted(objects, key=lambda o: o.py):    # lower on the map is drawn in front
    ax, ay = object.data["anchor"]
    draw(object.image, object.px - ax, object.py - ay)
```

It blocks the rectangle `columns * unit` wide centred on `px`, and `rows * unit` high whose
lower edge is `py + 1`, just under the anchor's row.

## Check the kit

```
python3 processes/setup/scripts/kit_check.py <contract.json> <kit.json>
```

The kit list is a JSON array with one object per asset, its `file` (a path relative to the
list) and its `kind` (a kind name of the contract), and no other field:

```json
[
  { "file": "hero.png", "kind": "character" },
  { "file": "buildings/house.png", "kind": "building" }
]
```

It prints one table row per asset it can measure: file, kind, size of the opaque box, pixels
per game unit (height of that box divided by `heightUnits`, blank when the kind has none),
outline share and outline width in pixels (both blank when `outline.colour` is `null`) and palette
share, all measured as by `check_asset.py`. Then come the failures:

- `fail scale`: the pixels per game unit differ from `unit` by more than 10 %;
- `fail palette`: the palette share is more than 10 points under the median of the kit;
- `fail <check>`: any check of `check_asset.py` that applies to the asset (`size`, `alpha`,
  `anchor`, `margin`, `contrast`, `outline`, and `opaque` for a ground tile), with its thresholds.
  A passed check prints nothing.

After the failures come the warnings. For each asset of a kind with `heightUnits` (the first frame
of each row of a sheet) and each ground tile of the kit list (a kind with `groundTile`), the edge
of the asset is compared with the mean colour of the tile's pixels, with the
[contrast measure](#check-an-asset) `check_asset.py` uses with the contract's `ground`. Under its
`MIN_CONTRAST` it prints one line such as `warn contrast sailor.png on sand.png: 12.4 delta E
between its edge and the tile (at least 20)`. The list does not say which
asset stands on which ground, so a warning is no failure: it changes neither the exit code nor the
counts of the last line, and it does not need the contract's `ground`. The user may change the
asset, change the ground, or accept it because the two never meet in the game.

Before the failures, a check that needs an [undecided field](#undecided-fields) is one line for the
whole kit, such as `skip scale: kinds.house.heightUnits is undecided`, and is no failure.

A missing or unreadable file, an unknown kind or an image with no opaque pixel is one `error`
line and counts as a failed asset; the others are still measured. The last line gives the
counts. It exits 1 when an asset fails, 0 otherwise, and 2 on a usage error: invalid contract
or kit list. It writes nothing. The thresholds are the constants at the top of the script.

An animation sheet (see above) gives one table row per row, named `file (row)`, measured on
the first frame of the row and failed by name; it counts as one asset in the last line. The
`check_asset.py` checks run frame by frame, and a `fail` line names the row and frame. Data
that does not match the image is an `error` line.

An asset with several failures is one failed asset in the last line.

The palette check compares the assets with each other: a fault shared by most of the kit does
not show there; the `check_asset.py` checks do not depend on the other assets.

## Mock-up of a game screen

```
python3 processes/setup/scripts/scene.py <contract.json> <scene.json> <output.png> [--scale N]
```

It places the project's tiles and objects on an orthogonal grid at their real size, to judge
them as the player sees them. `--scale` enlarges the picture with nearest-neighbour (whole
number, 1 by default). The scene file is one JSON object with these three fields and no other,
its paths relative to it:

```json
{
  "tiles": { "g": "tiles/grass.png", "s": "tiles/sand.png" },
  "map": ["gggg", "ggss", "ssss"],
  "objects": [{ "file": "house.png", "kind": "building", "cell": [1, 1] }]
}
```

| Field | Definition |
|---|---|
| `tiles` | One character to a tile, `unit` x `unit` pixels (the contract's `unit`): the PNG of a tile, or `{"file": "<sheet>.png", "tile": <number>}` for one tile of a sheet such as a transition set. The number counts from 0, row by row from the top left; the tile size (`tileSize`) and `columns` come from the data file of the sheet, next to it. |
| `map` | Rows of the ground, top first: strings of those characters, all of the same length. |
| `objects` | `file` (a PNG), `kind` (a kind name of the contract) and `cell` (`[column, row]`, from 0 at the top left), and no other field. |

An object's anchor goes on its cell: the middle of the cell's lowest row for a
`bottom-centre` kind, the middle of the cell for a `centre` one. The anchor is the one of the
[asset data file](#asset-data-for-a-game) next to the PNG when there is one, else it is
measured as `asset_data.py` does. Of a strip (a data file with `frames`), the first frame is
drawn. Objects are drawn after the ground, from the smallest anchor `y` to the largest (then
by `x`, then in list order), so that what is lower on the screen is in front; what leaves the
picture is cut off.

It prints one line per object, in list order: file, kind, drawn height (that of its opaque
box) in pixels and in game units (height / `unit`), such as `house.png building: 53 px,
3.31 units`. The same inputs give the same bytes. An unknown tile character, rows of
different lengths, a missing or unreadable file (a sheet's data file included), a tile number
outside the sheet, a tile of another size, an unknown kind or a cell outside the map gives one error line and exit 2, and nothing is written.

## Fields

`null` is also accepted where [Undecided fields](#undecided-fields) says so.

| Field | Type | Definition |
|---|---|---|
| `palette` | string | Path of the project's palette file, relative to the contract. The file has the form of [setup step 3](../processes/setup/SKILL.md): one JSON object of colour names to `#rrggbb` or `#rrggbbaa` strings. |
| `view` | string | View angle: `side`, `top-down` or `three-quarter`. `three-quarter` includes a top-down view whose buildings are seen strictly from the front. |
| `pixelArt` | true or false | Whether the assets are pixel art. |
| `unit` | positive whole number | Pixels of one game unit on screen, for example the side of a tile. |
| `ground` | string | Name of the palette colour of the ground that the contrast check compares the assets with. It is only that reference, not the game's only ground. |
| `outline` | object | The two fields below. |
| `outline.colour` | string or `null` | Name of the palette colour of the outline, or `null`: no outline all round. |
| `outline.width` | whole number, 0 or more | Width of the outline, in pixels. |
| `kinds` | object | Asset kind name (chosen by the project) to the three fields below. |
| `kinds.<name>.size` | `[width, height]` | Size of the asset in pixels, two positive whole numbers. |
| `kinds.<name>.anchor` | string | Point of the image placed on the game position: `bottom-centre` or `centre`. |
| `kinds.<name>.heightUnits` | positive number, optional | Height of the drawn subject, in game units. |
| `kinds.<name>.joins` | list of `left`, `right`, `top`, optional | The edges of a `bottom-centre` kind whose pieces join their neighbours (a cliff or wall segment, a straight piece that repeats), so that the subject must reach them. `check_asset.py` skips `margin` on those edges only, and its `margin` line says which edges it skipped. |
| `kinds.<name>.ground` | palette colour name, optional | The ground this kind sits on, used by `contrast` in place of the contract's `ground` (a cliff on grass); the `--ground` option still wins. Its `contrast` line says it used the kind's ground. |
| `kinds.<name>.groundTile` | true or false, optional | Whether the kind is a ground tile that repeats (absent: no). Its `size` must be `unit` x `unit`. `check_asset.py` then checks `size` and that every pixel is fully opaque, and skips `contrast`, `outline` and `margin` (it prints that they do not apply): a tile has the colour of the ground and no silhouette. Seams are checked by `tiles.py check`. |

## Example

An illustration of the format, not values to reuse:

```json
{
  "palette": "palette.json",
  "view": "three-quarter",
  "pixelArt": true,
  "unit": 16,
  "ground": "grass",
  "outline": { "colour": "ink", "width": 1 },
  "kinds": {
    "character": { "size": [16, 24], "anchor": "bottom-centre", "heightUnits": 1.5 },
    "icon": { "size": [16, 16], "anchor": "centre" }
  }
}
```
