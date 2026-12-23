"""The hull of the tank of examples/tank/, in the army's palette. Drawn with Pillow 13.0.0.

The model is the one of ../tank/hull.py: nothing is drawn again. The turret is another sheet
(tank_turret.py), which a game draws over this one at the same place: the turret turns on its own,
so the two cannot be one image.

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/tank.png
"""
import runpy
from pathlib import Path

# resolve(): draw.py may be given the bare file name, which has no parent folder to leave.
HULL = runpy.run_path(str(Path(__file__).resolve().parents[1] / "tank" / "hull.py"))
SIZE, VARIANTS, FRAME_MS, draw = (HULL[name] for name in ("SIZE", "VARIANTS", "FRAME_MS", "draw"))
