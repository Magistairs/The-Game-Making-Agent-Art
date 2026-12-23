## Breathing loop from a still character

For a standing character that only breathes (an idle animation), draw no frames and do not call
agy: `breathe.py` makes the loop from its accepted transparent still PNG at game size, smooth or
pixel art, whatever drew it. Leave the `.agy` image of an agy still alone. If anything else moves
(a blink, an arm, hair), use a [sprite sheet](sheet.md) or, for a still drawn by a script, its
[`FRAMES`](../code-drawn/animation.md) instead.

Use Python 3.11+ and Pillow (`python` on Windows).

```
python3 "${CLAUDE_PLUGIN_ROOT}/processes/setup/scripts/breathe.py" <asset folder>/<name>.png <asset folder>/<name>-idle.png --head <rows> --chest <rows> [--depth <pixels>]
```

`--head` and `--chest` are numbers of rows from the top of the image, down to the end of the head
(just under the chin, or on the neck when it shows) and of the chest (the waist). Read them on an
enlarged copy. The head sinks by `--depth` pixels (1 by default), then the chest; the head comes
back up, then the chest. Nothing below the chest moves and no colour is added. It writes a strip of
4 frames and its `.json` (`frameMs` is 320). The still and the strip must be on the same Windows
drive.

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

If the motion fails, adjust the rows or depth and rerun for free. The last row of the head is
repeated while the head is up and the chest still down, so a thick chin line there means a smaller
depth or a `--head` on the neck. Report any remaining failures. Only once all checks pass, commit
the strip, its `.json` and the command.

The `.json` holds a `recipe` (the still's path and these values): after a redraw or a recolour of
the still, the [`redraw.py` batch](../code-drawn/SKILL.md#run-and-re-run) rebuilds the loop. After a
change of shape, the stored rows may cut the head or the chest in the wrong place and the batch
accepts them: review the motion again. A loop without a recipe is not listed there: run
`breathe.py` on it once more.
