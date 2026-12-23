"""The shadow of the bomber on the ground, 160x160, in 16 directions. Drawn with Pillow 13.0.0.

The bomber of bomber.py laid flat on the ground, in the colour of the cast shadows. A game draws it on
the ground under the bomber: see the README for where.

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/bomber_shadow.png
"""
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from army import flat_shadow, flatten

SOURCE = runpy.run_path(str(Path(__file__).with_name("bomber.py")))
SIZE, ORIGIN, PITCH, VARIANTS = SOURCE["SIZE"], SOURCE["ORIGIN"], SOURCE["PITCH"], SOURCE["VARIANTS"]
FRAME_MS = 120

FLAT = flatten(SOURCE["MODEL"])


def draw(palette, direction):
    return flat_shadow(palette, SIZE, ORIGIN, direction, PITCH, (FLAT, 1.0))
