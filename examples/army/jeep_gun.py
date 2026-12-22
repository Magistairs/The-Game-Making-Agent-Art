"""The machine gun of the scout car, 128x128, in 16 directions. Drawn with Pillow 13.0.0.

Drawn over the car (jeep.py) at the same place: its post is the model's origin in both, and all
of it is higher than all of the car. No cast shadow.

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/jeep_gun.png
"""
from turntable import Model, render

SIZE = (128, 128)
ORIGIN = (64, 76)
PITCH = 55
VARIANTS = {"direction": [360 * i / 16 for i in range(16)]}
FRAME_MS = 120

POST = 19.5  # the top of the post on the car


def gun():
    model = Model()
    model.box(-1.5, 1.5, -1.5, 1.5, POST, 20.8, "frame")  # the cradle
    body = model.box(-1.7, 1.7, -4.5, 5, 20.8, 23.8, "gun", chamfer=0.5)
    body.line([(0, -3.6, 23.8), (0, 4.2, 23.8)], "frame", 0.5,
              facing=[(-1.2, -4, 23.8), (1.2, -4, 23.8), (1.2, 4.5, 23.8)])
    model.rod((0, 5, 22.4), (0, 15.5, 22.4), 1.0, "frame", sides=6)  # the barrel
    model.box(-5.2, -1.7, -2, 3, 20.8, 23.4, "stow", chamfer=0.4)  # the ammunition box
    return model


MODEL = gun()


def draw(palette, direction):
    return render(MODEL, palette, SIZE, ORIGIN, direction, pitch=PITCH, shadow=0)
