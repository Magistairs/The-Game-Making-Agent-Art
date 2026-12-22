"""A helicopter pad, 128x128, seen from its four sides. Drawn with Pillow 13.0.0.

Flat enough for a vehicle to drive over: draw it under everything. The helicopter lands on the
model's origin, the middle of the H. Units are pixels of the final image: x to the right,
y forwards, z up.

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/helipad.png
"""
from turntable import Model, circle, rect, render

SIZE = (128, 128)
ORIGIN = (64, 66)
PITCH = 55
VARIANTS = {"direction": [0, 90, 180, 270]}
FRAME_MS = 120

TOP = 1.2


def helipad():
    model = Model()
    corners = [(-40, -30), (-30, -40), (30, -40), (40, -30), (40, 30), (30, 40), (-30, 40), (-40, 30)]
    slab = model.stack([(0, corners), (TOP, corners)], "concrete")
    ground = [(x, y, TOP) for x, y in corners]
    slab.mark([(x * 0.93, y * 0.93, TOP) for x, y in corners], "asphalt")
    ring = [(x, y, TOP) for x, y in circle(0, 0, 27, 24)]
    slab.line(ring + ring[:1], "marking", 1.6, facing=ground)
    for bar in (rect(-12, -7.5, -14, 14), rect(7.5, 12, -14, 14), rect(-7.5, 7.5, -2.2, 2.2)):
        slab.mark([(x, y, TOP) for x, y in bar], "marking")
    for x, y in ((-33, -33), (33, -33)):  # the two far corners are striped
        sign = 1 if x > 0 else -1
        slab.mark([(x, y - 3.6, TOP), (x + sign * 3.6, y, TOP), (x + sign * 1.6, y + 2, TOP), (x - sign * 2, y - 1.6, TOP)],
                  "hazard", flat=True)
    slab.mark([(-3, 31, TOP), (3, 31, TOP), (0, 36, TOP)], "hazard", flat=True)  # the way in
    for x, y in ((-37, 0), (37, 0), (0, -37), (-26, 26), (26, 26), (-26, -26), (26, -26)):
        model.drum(x, y, TOP, TOP + 1.6, 1.5, "lamp", sides=6)
    model.rod((36, 36, 0), (36, 36, 15), 0.6, "metal", sides=6)  # the wind sock
    model.box(31, 35.4, 35.6, 36.4, 11.4, 14.6, "flag")
    return model


MODEL = helipad()


def draw(palette, direction):
    return render(MODEL, palette, SIZE, ORIGIN, direction, pitch=PITCH)
