"""A fuel depot, 128x128, seen from its four sides. Drawn with Pillow 13.0.0.

Row 0 faces east, row 1 south (the pump towards the player), row 2 west, row 3 north. Units are
pixels of the final image: x to the right, y forwards, z up; the middle of the slab is the
model's origin.

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/depot.png
"""
from turntable import Model, circle, render

SIZE = (128, 128)
ORIGIN = (64, 76)
PITCH = 55
VARIANTS = {"direction": [0, 90, 180, 270]}
FRAME_MS = 120

SLAB = 1.2
TANK = 26  # the top of the two standing tanks


def depot():
    model = Model()
    slab = model.box(-42, 42, -32, 34, 0, SLAB, "concrete")
    ground = [(-42, -32, SLAB), (42, -32, SLAB), (42, 34, SLAB), (-42, 34, SLAB)]
    slab.mark([(-40, 20, SLAB), (-2, 20, SLAB), (-2, 32, SLAB), (-40, 32, SLAB)], "asphalt")  # where a truck fills up
    for x in (-36, -28, -20, -12):
        slab.mark([(x, 20, SLAB), (x + 4, 20, SLAB), (x + 2, 22, SLAB), (x - 2, 22, SLAB)], "hazard", flat=True)
    slab.line([(8, 34, SLAB), (8, 12, SLAB)], "concrete_line", 0.5, facing=ground)

    for x, band in ((-24, "lamp_red"), (4, "hazard")):  # the two standing tanks
        model.drum(x, -14, SLAB, 15, 12.5, "metal", sides=14)
        model.drum(x, -14, 15, 18, 12.5, band, sides=14)
        lid = model.drum(x, -14, 18, TANK, 12.5, "metal", sides=14, chamfer=3)
        lid.mark([(px, py, TANK) for px, py in circle(x, -14, 5, 10)], "hub")
        lid.mark([(px, py, TANK) for px, py in circle(x, -14, 2, 8)], "frame")
        model.rod((x, -1.5, 5), (x, 8, 5), 1.3, "frame", sides=6)  # its pipe, to the main
    model.rod((-27, 8, 5), (20, 8, 5), 1.6, "frame", sides=8)  # the main
    model.rod((20, 8, 5), (20, 14, 5), 1.3, "frame", sides=6)

    # The lying tank on its two cradles, the pump hut in front of it.
    for y in (-22, -6):
        model.box(22, 38, y - 1.5, y + 1.5, SLAB, 5, "concrete_dark")
    tank = model.rod((30, -28, 11), (30, 0, 11), 7, "stow", sides=12)
    tank.mark([(30 + x, 0, 11 + z) for x, z in circle(0, 0, 4, 10)], "stow_dark")
    model.drum(30, -14, 18, 20, 2.2, "frame", sides=8)
    hut = model.box(14, 30, 14, 26, SLAB, 12, "hull", chamfer=0.8)
    hut.mark([(16, 26, SLAB), (21, 26, SLAB), (21, 26, 9.5), (16, 26, 9.5)], "door")
    hut.mark([(23, 26, 5.5), (28, 26, 5.5), (28, 26, 9), (23, 26, 9)], "glass")
    hut.mark([(15.6, 15.6, 12), (22, 15.6, 12), (24, 20, 12), (15.6, 22, 12)], "camo")
    model.box(33, 37, 16, 20, SLAB, 9, "lamp_red", chamfer=0.6)  # the pump
    # Drums waiting on the slab.
    for x, y, colour in ((-36, 4, "stow_dark"), (-30, 6, "lamp_red"), (-35, 10, "stow_dark"), (36, 28, "stow_dark")):
        model.drum(x, y, SLAB, 8, 2.8, colour, sides=10, chamfer=0.5)
    return model


MODEL = depot()


def draw(palette, direction):
    return render(MODEL, palette, SIZE, ORIGIN, direction, pitch=PITCH)
