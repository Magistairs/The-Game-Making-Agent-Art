"""The truck of truck.py in isometric view, 128x128, in 8 directions. Drawn with Pillow 13.0.0.

The same model with another camera: nothing is drawn again.

Re-run from this folder (the sheet truck-isometric.png, its .json and the enlarged preview):
    python ../../processes/code-drawn/scripts/draw.py truck-isometric.py palette.json truck-isometric.png --preview truck-isometric-preview.png --scale 2 --columns 4 --ground "#8a9a5b"

Batch re-run, paths relative to examples/ (the preview still needs the command above):
draw: palette=truck/palette.json output=truck/truck-isometric.png
"""
import runpy
from pathlib import Path

from turntable import render

TRUCK = runpy.run_path(str(Path(__file__).with_name("truck.py")))
ORIGIN = (64, 90)
PITCH = 30  # the 2:1 tiles of an isometric game
VARIANTS = {"direction": [45 * i for i in range(8)]}  # along the tiles' axes and their diagonals


def draw(palette, direction):
    return render(TRUCK["MODEL"], palette, TRUCK["SIZE"], ORIGIN, direction, pitch=PITCH)
