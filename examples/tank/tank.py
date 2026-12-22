"""The tank as a game shows it: the turret sheet drawn over the hull sheet. Drawn with Pillow 13.0.0.

A review of the two sheets together, not a game asset: first the turret turns while the hull
stays, then the hull turns under a turret that keeps its aim. Each row is what the game does:
one row of the hull sheet, then one row of the turret sheet at the same place.

Re-run from this folder (the rows tank.png, tank.json and the GIF):
    python ../../processes/code-drawn/scripts/draw.py tank.py palette.json tank.png --preview tank.gif --scale 2 --ground "#8a9a5b"

Batch re-run, paths relative to examples/ (the GIF still needs the command of render.json):
draw: palette=tank/palette.json output=tank/tank.png
"""
import runpy
from pathlib import Path

HULL = runpy.run_path(str(Path(__file__).with_name("hull.py")))
TURRET = runpy.run_path(str(Path(__file__).with_name("turret.py")))
VARIANTS = {"step": list(range(32))}
FRAME_MS = 110


def draw(palette, step):
    turn = 22.5 * (step % 16)
    body, aim = (337.5, 337.5 + turn) if step < 16 else (337.5 + turn, 337.5)
    image = HULL["draw"](palette, body % 360)
    image.alpha_composite(TURRET["draw"](palette, aim % 360, 0))
    return image
