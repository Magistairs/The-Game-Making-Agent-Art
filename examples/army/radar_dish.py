"""The dish of a radar station, 128x128, in 16 directions. Drawn with Pillow 13.0.0.

Drawn over radar.py at the same place; it turns around the model's origin. Row i looks at
i x 22.5 degrees, 0 to the east, 90 to the south: play the rows in order to sweep.

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/radar_dish.png
"""
import math

from turntable import Model, render

SIZE = (128, 128)
ORIGIN = (64, 80)
PITCH = 55
VARIANTS = {"direction": [i * 22.5 for i in range(16)]}
FRAME_MS = 120

TOP = 23  # the top of the pedestal, under everything here
LEAN = math.radians(38)  # how far the dish looks up
AXIS = (0.0, math.cos(LEAN), math.sin(LEAN))
RADIUS = 15


def along(start, distance):
    return tuple(start[i] + distance * AXIS[i] for i in range(3))


def on_rim(middle, radius, sides):
    """A circle around `middle`, in the plane the dish looks through."""
    return [(middle[0] + radius * math.cos(2 * math.pi * i / sides),
             middle[1] - radius * math.sin(2 * math.pi * i / sides) * AXIS[2],
             middle[2] + radius * math.sin(2 * math.pi * i / sides) * AXIS[1]) for i in range(sides)]


def dish():
    model = Model()
    model.drum(0, 0, TOP, TOP + 2, 4.4, "frame", sides=10)
    model.rod((0, 0, TOP + 2), (0, -1.5, TOP + 11), 1.8, "frame", sides=8)
    hub = (0, 0, TOP + 14.5)
    model.rod(along(hub, -3.4), along(hub, -1.2), 6, "hull_dark", sides=10)  # the mounting behind
    bowl = model.rod(along(hub, -1.2), along(hub, 1.2), RADIUS, "metal", sides=16)
    face = along(hub, 1.2)
    plane = on_rim(face, RADIUS, 16)
    bowl.mark(on_rim(face, RADIUS - 2.2, 16), "marking")
    bowl.mark(on_rim(face, RADIUS - 6.5, 14), "metal")
    bowl.mark(on_rim(face, 2.6, 8), "frame")
    for i in range(0, 16, 4):
        bowl.line([on_rim(face, 2.6, 16)[i], on_rim(face, RADIUS - 2.2, 16)[i]], "frame", 0.5, facing=plane)
    model.rod(face, along(face, 8), 0.7, "frame", sides=6)  # the feed, looking back at the bowl
    model.rod(along(face, 8), along(face, 10.4), 1.8, "lamp_red", sides=8)
    return model


MODEL = dish()


def draw(palette, direction):
    return render(MODEL, palette, SIZE, ORIGIN, direction, pitch=PITCH, shadow=0)
