"""The shadow of the helicopter on the ground, 128x128, in 16 directions. Drawn with Pillow 13.0.0.

The helicopter of helicopter.py laid flat on the ground, in the colour of the cast shadows. A
game draws it on the ground under a flying helicopter: see the README for where.

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/helicopter_shadow.png
"""
import runpy
import sys
from pathlib import Path

from turntable import Model, circle

sys.path.insert(0, str(Path(__file__).resolve().parent))
from army import flat_shadow, flatten

SOURCE = runpy.run_path(str(Path(__file__).with_name("helicopter.py")))
SIZE, ORIGIN, PITCH, VARIANTS = SOURCE["SIZE"], SOURCE["ORIGIN"], SOURCE["PITCH"], SOURCE["VARIANTS"]
FRAME_MS = 120

BODY = flatten(SOURCE["MODEL"])
ROTOR = Model()
ROTOR.stack([(0, circle(0, 0, 36, 20)), (0.2, circle(0, 0, 36, 20))], "frame")  # the disc of the rotor
DISC = 0.35  # how dark the disc of the rotor is, as a share of the shadow of the body


def draw(palette, direction):
    return flat_shadow(palette, SIZE, ORIGIN, direction, PITCH, (ROTOR, DISC), (BODY, 1.0))
