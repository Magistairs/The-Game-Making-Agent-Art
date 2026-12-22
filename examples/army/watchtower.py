"""A watchtower, 96x112, seen from its four sides. Drawn with Pillow 13.0.0.

Row 0 faces east, row 1 south (the ladder towards the player), row 2 west, row 3 north. Units
are pixels of the final image: x to the right, y forwards, z up; the model's origin is the
middle of the ground between the four legs.

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/watchtower.png
"""
from turntable import Model, rect, render

SIZE = (96, 112)
ORIGIN = (48, 82)
PITCH = 55
VARIANTS = {"direction": [0, 90, 180, 270]}
FRAME_MS = 120

FLOOR = 32  # the floor of the cabin
RAIL = 39  # the top of its sandbag wall
EAVES = 48


def watchtower():
    model = Model()
    for x in (-11, 11):
        for y in (-11, 11):
            model.box(x - 2.4, x + 2.4, y - 2.4, y + 2.4, 0, 1.4, "concrete")
            model.rod((x, y, 1.4), (x * 0.82, y * 0.82, FLOOR - 1.6), 1.1, "wood", sides=6)
    for z, reach in ((11, 10.2), (21, 9.6)):  # the braces between the legs
        for a, b in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            model.rod((a[0] * reach, a[1] * reach, z), (b[0] * reach, b[1] * reach, z), 0.6, "wood", sides=4)
    ladder = model.box(-2.6, 2.6, 12.2, 13, 0, FLOOR - 1.6, "frame")
    for z in range(4, FLOOR - 2, 4):
        ladder.line([(-2.6, 13, z), (2.6, 13, z)], "metal", 0.5,
                    facing=[(-2.6, 13, 0), (2.6, 13, 0), (2.6, 13, FLOOR - 1.6), (-2.6, 13, FLOOR - 1.6)])

    deck = model.box(-12, 12, -12, 12, FLOOR - 1.6, FLOOR, "wood")
    del deck
    for x0, x1, y0, y1 in ((-12, 12, -12, -9.4), (-12, -9.4, -9.4, 12), (9.4, 12, -9.4, 12), (-9.4, -3.4, 9.4, 12),
                           (3.4, 9.4, 9.4, 12)):  # the sandbag wall, open at the ladder
        bags = model.box(x0, x1, y0, y1, FLOOR, RAIL, "sandbag", chamfer=0.8)
        wide = x1 - x0 > y1 - y0
        outer = y0 if y0 < 0 else y1
        if wide:
            face = [(x0, outer, FLOOR), (x1, outer, FLOOR), (x1, outer, RAIL), (x0, outer, RAIL)]
            bags.line([(x0, outer, FLOOR + 3.5), (x1, outer, FLOOR + 3.5)], "sandbag_line", 0.5, facing=face)
        else:
            outer = x0 if x0 < 0 else x1
            face = [(outer, y0, FLOOR), (outer, y1, FLOOR), (outer, y1, RAIL), (outer, y0, RAIL)]
            bags.line([(outer, y0, FLOOR + 3.5), (outer, y1, FLOOR + 3.5)], "sandbag_line", 0.5, facing=face)
    for x in (-10.6, 10.6):
        for y in (-10.6, 10.6):
            model.rod((x, y, RAIL), (x, y, EAVES), 0.7, "wood", sides=4)
    roof = model.stack([(EAVES, rect(-14, 14, -14, 14)), (EAVES + 1.2, rect(-14, 14, -14, 14)),
                        (EAVES + 6, rect(-3, 3, -3, 3))], "roof")
    roof.mark([(-2.4, -2.4, EAVES + 6), (2.4, -2.4, EAVES + 6), (2.4, 2.4, EAVES + 6), (-2.4, 2.4, EAVES + 6)],
              "roof_line")
    model.drum(6.4, 0, FLOOR, FLOOR + 4, 1.6, "frame", sides=6)  # the searchlight on its post
    lamp = model.rod((6.4, 0, FLOOR + 6), (6.4, 4.4, FLOOR + 6.6), 2.2, "frame", sides=8)
    lamp.mark([(6.4 + x, 4.4, FLOOR + 6.6 + z) for x, z in ((-1.6, -1.6), (1.6, -1.6), (1.6, 1.6), (-1.6, 1.6))],
              "lamp", flat=True)
    return model


MODEL = watchtower()


def draw(palette, direction):
    return render(MODEL, palette, SIZE, ORIGIN, direction, pitch=PITCH)
