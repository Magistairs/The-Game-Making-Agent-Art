"""The twin gun of a defence turret, 96x96, in 16 directions, firing in 4 frames.

Drawn over bunker.py at the same place; it turns around the model's origin. Row i aims at
i x 22.5 degrees, 0 to the east, 90 to the south. Frame 0 is the gun at rest; a shot plays
frames 1, 2, 3 then goes back to 0. Drawn with Pillow 13.0.0.

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/bunker_gun.png
"""
from turntable import Model, circle, rect, render

SIZE = (96, 96)
ORIGIN = (48, 54)
PITCH = 55
VARIANTS = {"direction": [i * 22.5 for i in range(16)]}
FRAMES = 4
FRAME_MS = 60

BASE = 9  # the top of the base, under everything here
KICK = [0, 4, 2.2, 0.8]  # how far the barrels are pulled back, per frame
REACH = 30  # the muzzles at rest


def gun(frame):
    model = Model()
    model.drum(0, 0, BASE, BASE + 1.6, 11, "hull_dark", sides=16)
    shell = [(-9, -10), (9, -10), (10.5, 2), (6, 9), (-6, 9), (-10.5, 2)]
    body = model.stack([(BASE + 1.6, shell), (BASE + 8, shell), (BASE + 10.5, [(x * 0.74, y * 0.74 - 0.6) for x, y in shell])],
                       "hull")
    top = BASE + 10.5
    body.mark([(-6.4, -7.6, top), (-1, -7.6, top), (0.5, -2, top), (-5, 0.6, top), (-7.4, -1, top)], "camo")
    body.mark([(x, y, top) for x, y in circle(3.6, -3.6, 2.6, 10)], "hull_dark")  # the hatch
    body.mark([(x, y, top) for x, y in rect(-4.6, -2.4, 2.4, 4.2)], "glass", flat=True)  # the sight
    model.box(-7, 7, 9, 12, BASE + 3, BASE + 8, "hull_dark", chamfer=0.6)  # the mantlet
    back = KICK[frame]
    for x in (-2.3, 2.3):
        model.rod((x, 12, BASE + 5.5), (x, 19 - back, BASE + 5.5), 2, "gun", sides=8)
        model.rod((x, 19 - back, BASE + 5.5), (x, REACH - back, BASE + 5.5), 1.3, "gun", sides=8)
        model.rod((x, REACH - back, BASE + 5.5), (x, REACH + 2 - back, BASE + 5.5), 1.9, "frame", sides=8)
        if frame == 1:
            model.rod((x, REACH + 2 - back, BASE + 5.5), (x, REACH + 6 - back, BASE + 5.5), 2.2, "hazard", sides=6)
            model.rod((x, REACH + 6 - back, BASE + 5.5), (x, REACH + 9 - back, BASE + 5.5), 1.4, "marking", sides=6)
    model.box(-5, 5, -13.5, -10, BASE + 2.4, BASE + 7, "stow", chamfer=0.6)  # the ammunition bin
    return model


MODELS = [gun(frame) for frame in range(FRAMES)]


def draw(palette, direction, frame):
    return render(MODELS[frame], palette, SIZE, ORIGIN, direction, pitch=PITCH, shadow=0)
