"""The shadow of the bomber on the ground, 160x160, in 16 directions. Drawn with Pillow 13.0.0.

The bomber of bomber.py laid flat on the ground, in the colour of the cast shadows. A game draws it on
the ground under the bomber: see the README for where.

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/bomber_shadow.png
"""
import runpy
from pathlib import Path

from PIL import Image, ImageColor

from turntable import Model, Part, render

SOURCE = runpy.run_path(str(Path(__file__).with_name("bomber.py")))
SIZE, ORIGIN, PITCH, VARIANTS = SOURCE["SIZE"], SOURCE["ORIGIN"], SOURCE["PITCH"], SOURCE["VARIANTS"]
FRAME_MS = 120

FLAT = Model()
FLAT.parts = [Part([[(x, y, z * 0.03) for x, y, z in face] for face in part.faces], part.material)
              for part in SOURCE["MODEL"].parts]


def draw(palette, direction):
    tint = ImageColor.getrgb(palette["ground_shadow"])
    shape = render(FLAT, palette, SIZE, ORIGIN, direction, pitch=PITCH, shadow=0, ink=0).getchannel("A")
    image = Image.new("RGBA", SIZE, tint[:3] + (0,))
    image.putalpha(shape.point(lambda value: round(value * tint[3] / 255)))
    return image
