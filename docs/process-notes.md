# Process notes

Reasons, limits and side effects of the scripts that no process guide holds, for whoever changes
the plugin. An agent that makes an asset does not need this page: the guides under `processes/`
and [style-contract.md](style-contract.md) are enough.

## code-drawn

- `draw.py` prints the versions and writes the enlarged preview itself, so that the skill needs no
  inline Python (`python3 -c`), which unattended runs refuse.
- `--palette-only` lists at most five off-palette colours, those with the most pixels first.
- When `draw.py` writes a strip over one made by `rig.py` or `breathe.py`, it drops the old `recipe`
  from the data file: that recipe no longer describes the strip.
- `draw.py`, `redraw.py` and `rig.py` keep the `groundPerFrame` of an earlier data file as it is, as
  `sheet.py` and `pixel_grid.py` do. None of them measures it again (#457, #459).
- `examples/explosion/` turns off the three frame checks (hole, island and jump), as its loose sparks
  and fast burst are meant.

## agy-sprite

- `fetch_image.py` ignores the copies of the reference images that agy keeps in its
  `.tempmediaStorage` folder, and hides any account address in the error line it prints (#444).
- `sheet.py` aligns each frame on the centre of mass of its top third (the head), or of the whole
  frame when that third is empty. A frame without a solid pixel fails.
- The pose guide of `pose.py` sets the layout and the poses. It does not reliably set which leg leads.
- `objects.py` (#397) gives a part to the nearest object when its area is under 20% of that of the
  largest part near it. Near is a gap under 3% of the sheet's longer side. A speck, under 0.01% of
  the sheet's area, goes to the nearest object at any distance.
- `pixel_grid.py` (#346) refuses an image when the colour changes inside the blocks are over half of
  those on the grid lines, and a drawing when 60% or more of its colour changes fall on every second
  line in both directions (blocks of 2x2). Both limits were measured on the images of `examples/`.
- `cut_sheet.py` makes alpha all or nothing. Its colour limit is an approximate reduction, which does
  not take the palette's colours. It refuses a box outside the image, an empty box, a subject larger
  than its canvas and two parts with one output: exit 2, nothing written. `scale_guide.py` and
  `cut_sheet.py` refuse a path outside the project.
- `recolour.py` (#362) is run by hand: no script runs it on a palette change. It does not apply to
  the tiles of `agy-tiles` either, whose colours are not those of the palette.

## agy-tiles and transition-tiles

- The evenness limit of `tiles.py` (16) is a starting value, to tune on real tiles.
- `transitions.py` draws the same border on any two tile edges that have the same two corners, so that
  the tiles meet. It reuses the tile helpers of `tiles.py`.

## Scripts of setup

- `motion_sheet.py` enlarges the frames by 2 to 8, to bring their longer side near 256 pixels. It
  refuses an image that is not exactly the size its data gives, and data without a whole `frameMs` of
  at least 1.

## Repository

- `tools/icon.py` draws the plugin icon, `.claude-plugin/icon.png`, with the `code-drawn` runner and
  `tools/icon-palette.json`.
- Git merges `CHANGELOG.md` with its `union` driver (`.gitattributes`), so that parallel pull requests
  that add lines under `Unreleased` do not conflict.
