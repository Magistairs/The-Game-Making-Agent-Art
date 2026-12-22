---
name: transition-tiles
description: Use when blending two existing seamless ground tiles into a set of 16 corner transitions, including pixel art. No agy needed.
---

# Transition tiles

A script builds the tiles where two grounds meet from the two tiles themselves: same pixels,
so they match by construction. It needs Python 3.11+ and Pillow, and no other tool.

It takes two seamless square tiles of one size: drawn by code
([code-drawn](../code-drawn/SKILL.md)) or cut by [agy-tiles](../agy-tiles/SKILL.md).

Use the project's tile naming conventions. From its root folder (`python` on Windows):

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/transition-tiles/scripts/transitions.py" <lower.png> <upper.png> <output folder> --name <name> [--pixel-art] [--seed N]
```

It writes `<name>-transitions.png` (tile `n` has the upper ground in the corners whose bit is
set: 1 top-left, 2 top-right, 4 bottom-left, 8 bottom-right), `<name>-transitions.json` and
`<name>-transitions-preview.png`. Use `--pixel-art` for pixel art: no colour is added.

The JSON file also holds a `recipe` (the two tile paths relative to it, the seed, the pixel-art
option): after a palette change, the [code-drawn](../code-drawn/SKILL.md) batch command
(`redraw.py`) builds the set again from its new tiles; it skips a set without a recipe until this
command builds it again. Keep the tiles and the output folder on one drive (Windows): the recipe
needs a relative path.

With `--pixel-art`, every pixel comes from the two tiles, at their size: check those two with
`check_asset.py`, never the 16 transitions one by one, and leave the sheet out of the kit list.

Look at the preview map next to the project's style document, and show it to the user before the
game uses the set. The border is a wavy line blended over about 4 pixels, even on a large tile
(not at all with `--pixel-art`): between large or detailed tiles it can read as a clean cut.
Another `--seed` only moves the line. When it reads as a cut, say so and propose small objects of
the upper ground (tufts, stones), drawn apart and placed by the game over the border.

Commit the sheet and the JSON file with the two tiles and the command, not the preview.
