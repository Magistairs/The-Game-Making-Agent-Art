## Sheet of several objects

Ask for one image of several different still objects (props, buildings, inhabitants) when they belong
to the same set and their sizes must agree: agy draws them at one scale, in one style, for the quota
of one image. Keep to about eight, as each one gets fewer pixels of the image. Make alone an object
that needs a guide image or the finest details. Follow [steps 1 to 4](SKILL.md) with the sheet's
name for `<name>` and no `.agy` suffix. Check Python 3.11+ and Pillow before you run agy.

**Prompt.** In the [step 3 template](SKILL.md#3-write-the-prompt), ask for a sheet, list the
objects under `Subject` and include the [pixel art instructions](pixel.md) if applicable.
Replace the `Composition` lines with the following layout.

```text
One image with {N} different objects, all drawn at the same scale, in {R} horizontal rows.
Row 1, from left to right: {object, with its size compared with the others}; {object}; ...
Row 2, from left to right: ...
A wide empty gap, at least a tenth of the image, between any two objects, between the rows and
around the edges of the image. No object overlaps, touches or stands behind another one. Every part
of an object (flag, smoke, sign) touches it or stays very close to it.
Draw each object once and nothing else: no text, no label, no frame, no ground, no shadow.
```

**Cut.** List names in prompt order, row by row from the top, left to right.
For pixel art or objects with kinds in the contract, omit `--height` and name each object
`<object>.agy` to keep the cut after conversion. Use `python` on Windows.

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/agy-sprite/scripts/objects.py" <asset folder>/<name>.<png or jpg> <asset folder>/<name> --names <object> <object> ... --height <object>=<pixels> --contract <contract.json>
```

It removes the background as `sheet.py` does, finds the objects from the empty space between them and
writes `<object>.png` for each, cropped to it with one empty pixel on every side. `--height` is the
height in the game of one object, from the style document: all the others follow at the same ratio.
Without it nothing is scaled. Leave `--contract` out when the project has none.

**Scale against the set.** agy may draw a later sheet of the same characters up to half as large
again. In pixel art, or when the sprites are used at the size agy drew them, compare a head's width
with that of an accepted character before you convert or cut the others. When they differ, treat it as
a failed check: never shrink the sprites by script. For a [retouch](SKILL.md#retouches), give the
accepted character at its real size in a [scale guide](SKILL.md#native-size-scale-guides-and-sheet-cuts).

**On exit 1**, follow the [sprite sheet failure rules](sheet.md#failed-checks).
The script writes nothing and reports the object count. Check the names against the sheet
first. Too few objects can mean the gaps are too narrow. Extra objects can be detached parts
or additions by agy. If an object touches the edge, check for clipping or a background other
than transparency or flat `#ff00ff`.

**Conversion and checks**

- For pixel art, run [`pixel_grid.py`](pixel.md) on each `<object>.agy.png` with `--grid`.
  A tight cut can lose its last column with `--block`. Divide the sheet width by its canvas
  columns to get the block width. Divide the cut PNG width minus 2 by that block width
  and round to get the column count.
  Calculate rows the same way using heights. With a contract and a kind,
  run [`check_asset.py`](SKILL.md#5-convert-check-and-commit) on the converted PNG.
- For other objects with kinds, run both [step 5 commands](SKILL.md#5-convert-check-and-commit)
  on each `<object>.agy.png`. The kinds' `heightUnits` give their sizes.

After all checks pass, inspect every PNG. The script counts objects but cannot tell if
two changed places. Commit the sheet, its prompt and the objects together.
