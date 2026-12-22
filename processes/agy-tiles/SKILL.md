---
name: agy-tiles
description: Use when making seamless ground textures such as grass or sand from an agy image. For non-pixel art only. Use transition-tiles for edges between materials.
---

# Ground tiles through agy

One agy image holds several materials, which saves quota. A script cuts it, makes each
square wrap and checks its seam. A crop of a painted scene does not work: its light and its
features show in the repeat. Transitions between materials (sand to water) are not made
here: [transition-tiles](../transition-tiles/SKILL.md) builds them from two tiles, without agy.

The [agy-sprite](../agy-sprite/SKILL.md) skill applies for what agy needs, for keys and for
the project's style document and palette file (its step 1): read it first. The script needs
Python 3.11+ and Pillow.

## 1. Write the prompt

Choose the materials and the tile size. When the project has a style contract
([format](../../docs/style-contract.md)), the tile size is its `unit` and the view is its
`view`; without one, take them from the style document. Keep the grid small (2x2 to 3x3): each cell should
be at least 1.5 times the tile size in agy's image, about 1024 pixels wide. Fill this
template and save it as `<set>.prompt.md` in the project's asset folder, where `<set>` is
not the file name of any cell, or its tile would replace agy's image. Replace every `{...}`
and copy the style rules and colours word for word.

```markdown
Generate one image: a grid of {R} rows by {C} columns of ground materials for a 2D game.

Cells, left to right then top to bottom:
1. {file name}: {material}
{one numbered line per cell}

Use in the game: each material is repeated side by side as a {size}x{size} pixel ground tile.

Style (from {path of the style document}):
{the rules that apply to the ground: shapes, outlines, shading}

Palette (from {path of the palette file}), use only these colours:
{one "#RRGGBB - use" line per colour}

Each cell:
- one material, filling its cell from edge to edge, seen straight from above;
- flat, even light: no light spot, no gradient, no shadow, no vignette;
- no large feature (no cliff, rock, bush, path or single spot), only small details spread
  evenly, since the cell repeats;
- calm: details close in tone to the material, quieter than what will stand on it;
- the same scale as every other cell.

Composition: {R} x {C} equal cells with straight borders, no text, no label, no frame, nothing
across two cells.
Not pixel art.
```

## 2. Run agy

Run [step 4 of agy-sprite](../agy-sprite/SKILL.md#4-run-agy-headless) with `<set>` as
`<name>` and follow its [stop rules](../agy-sprite/SKILL.md#when-to-stop).
Keep the image as `<set>.png` or `<set>.jpg`, with its real extension.
Check by eye that it holds the grid you asked for: the script cuts equal cells.

## 3. Cut the tiles

From the project's root folder (`python` on Windows), with the rows, columns, size and names
of the prompt, on the image kept in step 2 (`.png` or `.jpg`):

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/agy-tiles/scripts/tiles.py" <asset folder>/<set>.<png or jpg> <R> <C> <size> <asset folder> <name> [<name> ...]
```

For each name it writes `<name>.png` and `<name>.preview.png`, a 3x3 repeat, and prints the
seam score. A cell too small for the tile size (its square, margin cut, under 1.5 times the
size) gets a `FAIL` line and no file. It exits 1 then, or when a score is above 1.5.
It also prints the evenness, the brightness gap (0-255) between the lightest and darkest of
the tile's 4 x 4 parts, and fails above 16: on such a failure, ask agy for flatter lighting
with no highlight.

## 4. Check and commit

Look at every preview. The two checks only measure the seam and the evenness of brightness:
a feature or a faint light patch that shows in the repeat can pass both, and the tile is
still bad.

Do not commit a tile that fails either check (seam score or evenness) or shows such a
repeat, and do not edit it by hand. Report it with both values: a new image uses quota
again, so run agy once more only if the user asked for it. Commit the good tiles with
`<set>.prompt.md` and the agy image, not the previews.

## Redo

Running step 3 on the committed image gives the same tiles. For a new image, change the
prompt and run steps 2 to 4; a new run gives the same style, not the same image.
