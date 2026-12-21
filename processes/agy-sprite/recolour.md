## Recolour pixel art after a palette change

When only colours of the palette changed, do not generate a pixel art sprite again: that spends
the user's quota and gives another drawing. Recolour it, without agy. It applies to a PNG, a sprite
or a strip, whose pixels are all colours of the old palette, as `scripts/pixel_grid.py` writes it.
It does not apply to images that are not pixel art, such as those `still.py` and `sheet.py` make:
their gradients are not palette colours. For those images or a change to the drawing,
explain that a [redo](redo.md) uses quota and proceed only if requested.

Get the palette as it was when the sprite was made, for instance `git show <commit>:<palette.json>`
saved in a temporary file. Then, for each sprite (`python` on Windows):

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/agy-sprite/scripts/recolour.py" <sprite>.png <old palette.json> <new palette.json> <sprite>.png
```

Each colour becomes the new colour of the palette entry with the same name; the alpha and the shape
stay, so a strip's `.json` stays valid. On exit 1 nothing is written and one line says why: a pixel
off the old palette, an entry in use that the new palette lacks (renamed or removed) or gives another
alpha, or two entries that shared one old colour and no longer do. Report that line and do not edit
the image. Run it once per palette change: the result has the new colours, not the old ones.

With a style contract and a kind, run only the [`check_asset.py` command from step 5](SKILL.md#5-convert-check-and-commit)
on the recoloured PNG. Commit only on exit 0. Update the colours in `<name>.prompt.md` for
a later redo. Keep agy's original image unchanged and skip conversion.
