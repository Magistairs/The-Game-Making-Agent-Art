## Repaint the joins of placed pieces

Use this when pieces that join on their sides or on the ground (cliff walls, bays, stairs, walls)
come from different agy drawings and show a seam, or a visible edge where they meet the ground
tile. Repaint the join with agy, masked: never fix it by script.

**The ground side of a join takes the ground tile's own texture. A shadow, an outline or a grass
band drawn by script is not a fix:** each makes the piece look cut out or floating.

1. Commit a JSON specification: the canvas `size`, the `ground` tile, each piece (`image`,
   `position` on the canvas, `output`) and each `zones` entry (`kind`: `side`, `foot` or `top`, and
   its `box` `[x, y, width, height]`). Pieces are placed at ×1.
2. Build the guide and the prompt stub:
   `python3 "${CLAUDE_PLUGIN_ROOT}/processes/agy-sprite/scripts/join_repaint.py" guide <name>.joins.json <name>.joins.png <name>.prompt.md`
3. Complete the stub with the style and palette as in [step 3](SKILL.md#3-write-the-prompt), name the
   guide under `Reference images`, then [run agy](SKILL.md#4-run-agy-headless).
4. Cut the result back into each piece:
   `python3 "${CLAUDE_PLUGIN_ROOT}/processes/agy-sprite/scripts/join_repaint.py" cut <name>.joins.json <agy image>`
   Each piece keeps its own canvas size and alpha; only its pixels inside a zone take agy's colours.
   An agy image that does not have the guide's size is refused: it is never resized. Check each
   piece as in [step 5](SKILL.md#5-convert-check-and-commit).
