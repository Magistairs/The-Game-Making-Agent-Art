"""The turret of the tank of examples/tank/, in the army's palette. Drawn with Pillow 13.0.0.

The model is the one of ../tank/turret.py: nothing is drawn again. It is drawn at the same place as
the hull (tank.py) and over it.

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/tank_turret.png
"""
import runpy
from pathlib import Path

# resolve(): draw.py may be given the bare file name, which has no parent folder to leave.
TURRET = runpy.run_path(str(Path(__file__).resolve().parents[1] / "tank" / "turret.py"))
SIZE, VARIANTS, FRAMES, FRAME_MS, draw = (TURRET[name] for name in
                                          ("SIZE", "VARIANTS", "FRAMES", "FRAME_MS", "draw"))
