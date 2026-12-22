"""The rack of rockets of the launcher truck, 128x128, in 16 directions. Drawn with Pillow 13.0.0.

Drawn over the truck (launcher.py) at the same place: its turntable is the model's origin in
both, and all of it is higher than all of the truck. No cast shadow.

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/launcher_rack.png
"""
import math

from turntable import Model, render

SIZE = (128, 128)
ORIGIN = (64, 76)
PITCH = 55
VARIANTS = {"direction": [360 * i / 16 for i in range(16)]}
FRAME_MS = 120

TABLE = 24.6  # the top of the turntable on the truck
TILT = math.radians(20)  # how far the rack is raised
HALF, BACK, FRONT, TALL = 9.0, -15.0, 17.0, 9.0  # the box of the rack before it is raised
HINGE = TABLE + 0.6  # the height of its back lower edge, which it is raised around


def raised(x, y, h):
    """A point of the rack, given in the box lying flat (h its height in the box), once raised."""
    along = y - BACK
    return (x, BACK + along * math.cos(TILT) - h * math.sin(TILT),
            HINGE + along * math.sin(TILT) + h * math.cos(TILT))


def disc(x, y, h, radius, sides=8):
    return [raised(x + radius * math.cos(2 * math.pi * i / sides), y, h + radius * math.sin(2 * math.pi * i / sides))
            for i in range(sides)]


def rack():
    model = Model()
    corners = [(-HALF, 0), (HALF, 0), (HALF, TALL), (-HALF, TALL)]
    box = model.rings([[raised(x, BACK, h) for x, h in corners], [raised(x, FRONT, h) for x, h in corners]], "hull")

    # The mouths of the tubes, two rows of four: rockets at the front, holes at the back.
    for x in (-6.4, -2.15, 2.15, 6.4):
        for h in (2.5, 6.6):
            box.mark(disc(x, FRONT, h, 1.8), "grille", flat=True)
            box.mark(disc(x, FRONT, h, 1.1, 6), "rocket_tip", flat=True)
            box.mark(disc(x, BACK, h, 1.7), "grille", flat=True)

    # The top: a line between the tubes, a band and a patch of camouflage.
    top = [raised(-HALF, BACK, TALL), raised(HALF, BACK, TALL), raised(HALF, FRONT, TALL), raised(-HALF, FRONT, TALL)]
    box.mark([raised(-HALF, -9, TALL), raised(-1, -12, TALL), raised(4, -5, TALL), raised(-2, 2, TALL),
              raised(-HALF, 0, TALL)], "camo")
    box.mark([raised(2, 17, TALL), raised(HALF, 17, TALL), raised(HALF, 7, TALL), raised(5, 9, TALL)], "camo")
    for x in (-4.3, 0, 4.3):
        box.line([raised(x, BACK + 0.8, TALL), raised(x, FRONT - 0.8, TALL)], "hull_line", 0.5, facing=top)
    for y in (-8, 9):
        box.line([raised(-HALF, y, TALL), raised(HALF, y, TALL)], "hull_dark", 1.0, facing=top)
    for side in (-1, 1):
        x = side * HALF
        wall = [raised(x, BACK, 0), raised(x, FRONT, 0), raised(x, FRONT, TALL), raised(x, BACK, TALL)]
        box.line([raised(x, BACK, 4.5), raised(x, FRONT, 4.5)], "hull_line", 0.5, facing=wall)
        for y in (-8, 9):
            box.line([raised(x, y, 0.4), raised(x, y, TALL)], "hull_dark", 1.0, facing=wall)
        box.mark([raised(x, -3.5, 2.4), raised(x, 2.5, 2.4), raised(x, 2.5, 6.6), raised(x, -3.5, 6.6)], "marking")

    # What holds it: a block on the turntable and a cheek on each side.
    model.box(-HALF, HALF, -9, 1, TABLE, 27.4, "hull_dark")
    for side in (-1, 1):
        x0, x1 = sorted((side * HALF, side * (HALF + 1.6)))
        model.box(x0, x1, -9, 3, TABLE, 31, "frame", chamfer=0.5)
    return model


MODEL = rack()


def draw(palette, direction):
    return render(MODEL, palette, SIZE, ORIGIN, direction, pitch=PITCH, shadow=0)
