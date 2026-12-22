"""The base of a defence turret, 96x96, seen from its four sides. Drawn with Pillow 13.0.0.

The gun is another sheet, bunker_gun.py, drawn over this one at the same place: it turns around
the model's origin, the middle of the base. Units are pixels of the final image: x to the right,
y forwards (the hatch), z up.

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/bunker.png
"""
from turntable import Model, circle, render

SIZE = (96, 96)
ORIGIN = (48, 54)
PITCH = 55
VARIANTS = {"direction": [0, 90, 180, 270]}
FRAME_MS = 120

TOP = 9  # the top of the concrete, where the gun's ring sits


def bunker():
    model = Model()
    foot = model.drum(0, 0, 0, 1.2, 25, "concrete", sides=8)
    del foot
    block = model.stack([(1.2, circle(0, 0, 21, 8)), (6, circle(0, 0, 21, 8)), (TOP, circle(0, 0, 16.5, 8))],
                        "concrete")
    block.mark([(x, y, TOP) for x, y in circle(0, 0, 14.5, 8)], "concrete_dark")
    block.mark([(x, y, TOP) for x, y in circle(0, 0, 11.5, 16)], "frame")  # the ring under the gun
    # Sandbags on three sides, the hatch and its step on the fourth.
    for x0, x1, y0, y1 in ((-11, 11, -25, -21.6), (-25, -21.6, -11, 11), (21.6, 25, -11, 11)):
        bags = model.box(x0, x1, y0, y1, 1.2, 6.4, "sandbag", chamfer=1.2)
        long = x1 - x0 > y1 - y0
        for share in (0.25, 0.5, 0.75):
            a = (x0 + (x1 - x0) * share, y0 + 1.2, 6.4) if long else (x0 + 1.2, y0 + (y1 - y0) * share, 6.4)
            b = (x0 + (x1 - x0) * share, y1 - 1.2, 6.4) if long else (x1 - 1.2, y0 + (y1 - y0) * share, 6.4)
            bags.line([a, b], "sandbag_line", 0.5,
                      facing=[(x0, y0, 6.4), (x1, y0, 6.4), (x1, y1, 6.4), (x0, y1, 6.4)])
    step = model.box(-5, 5, 21.2, 24.5, 1.2, 3, "concrete_dark")
    step.mark([(-3.4, 24.5, 1.2), (3.4, 24.5, 1.2), (3.4, 24.5, 3), (-3.4, 24.5, 3)], "hazard", flat=True)
    model.box(-14, -9, 20.5, 24.5, 1.2, 5, "stow", chamfer=0.5)  # an ammunition box
    return model


MODEL = bunker()


def draw(palette, direction):
    return render(MODEL, palette, SIZE, ORIGIN, direction, pitch=PITCH)
