## Breathing loop without agy

Start from the accepted transparent still PNG at game size, smooth or pixel art. Leave the
`.agy` image alone. If anything else moves, use a [sprite sheet](sheet.md) instead.

Use Python 3.11+ and Pillow (`python` on Windows). Count rows from the top of the image
to the chin for `--head` and to the waist for `--chest`. The default depth is one pixel.

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/breathe.py" <asset folder>/<name>.png <asset folder>/<name>-idle.png --head <rows> --chest <rows> [--depth <pixels>]
```

For pixel art only, check the frames against the palette.

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/check_frames.py" <asset folder>/<name>-idle.png <asset folder>/<name>-idle.json <palette.json>
```

For every loop, render a temporary preview on the project's ground colour and answer
each item of the [motion checklist](../code-drawn/motion-checklist.md).

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/motion_sheet.py" <asset folder>/<name>-idle.png <asset folder>/<name>-idle.json <temporary>.png --ground "#rrggbb"
```

With a style contract, check the strip against the still's kind.

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/check_asset.py" <contract.json> <asset folder>/<name>-idle.png --kind <kind>
```

If the motion fails, adjust the rows or depth and rerun for free. Report any remaining
failures. Only once all checks pass, commit the strip, its `.json` and the command.
The `.json` holds a `recipe`: after a recolour of the still, the
[`redraw.py` batch](../code-drawn/SKILL.md#run-and-re-run) rebuilds the loop. After a change of
shape, review the motion again.
