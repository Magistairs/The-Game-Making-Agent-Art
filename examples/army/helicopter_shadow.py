"""The shadow of the helicopter on the ground, 128x128, in 16 directions. Drawn with Pillow 13.0.0.

The helicopter of helicopter.py laid flat on the ground, in the colour of the cast shadows. A
game draws it on the ground under a flying helicopter: see the README for where.

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/helicopter_shadow.png
"""
import runpy
from pathlib import Path

from PIL import Image, ImageChops, ImageColor

from turntable import Model, Part, circle, render

SOURCE = runpy.run_path(str(Path(__file__).with_name("helicopter.py")))
SIZE, ORIGIN, PITCH, VARIANTS = SOURCE["SIZE"], SOURCE["ORIGIN"], SOURCE["PITCH"], SOURCE["VARIANTS"]
FRAME_MS = 120

FLAT = Model()
FLAT.parts = [Part([[(x, y, z * 0.03) for x, y, z in face] for face in part.faces], part.material)
              for part in SOURCE["MODEL"].parts]
FLAT.stack([(0, circle(0, 0, 36, 20)), (0.2, circle(0, 0, 36, 20))], "frame")  # the disc of the rotor
DISC = 0.35  # how dark the disc of the rotor is, as a share of the shadow of the body


def draw(palette, direction):
    tint = ImageColor.getrgb(palette["ground_shadow"])
    body = Model()
    body.parts = FLAT.parts[:-1]
    disc = Model()
    disc.parts = FLAT.parts[-1:]
    alpha = Image.new("L", SIZE)
    for model, share in ((disc, DISC), (body, 1.0)):
        shape = render(model, palette, SIZE, ORIGIN, direction, pitch=PITCH, shadow=0, ink=0).getchannel("A")
        alpha = ImageChops.lighter(alpha, shape.point(lambda value: round(value * tint[3] / 255 * share)))
    image = Image.new("RGBA", SIZE, tint[:3] + (0,))
    image.putalpha(alpha)
    return image
