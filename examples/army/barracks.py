"""A barracks hut with an arched roof, 128x128, seen from its four sides. Drawn with Pillow 13.0.0.

Row 0 faces east, row 1 south (the door towards the player), row 2 west, row 3 north. Units are
pixels of the final image: x to the right, y forwards (the door), z up; the middle of the slab is
the model's origin.

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/barracks.png
"""
import math

from turntable import Model, inset, point_on, render

SIZE = (128, 128)
ORIGIN = (64, 74)
PITCH = 55
VARIANTS = {"direction": [0, 90, 180, 270]}
FRAME_MS = 120

SLAB = 1.2  # the top of the concrete slab
HALF, BACK, FRONT = 22, -40, 34  # the hut on the slab
WALL, RISE = 6, 21  # the upright foot of the roof, and the height of the arch over it
ARCH = [(HALF, SLAB)] + [(HALF * math.cos(math.radians(a)), SLAB + WALL + RISE * math.sin(math.radians(a)))
                         for a in (0, 36, 72, 108, 144, 180)] + [(-HALF, SLAB)]  # (x, z), from the back
TOP = SLAB + WALL + RISE * math.sin(math.radians(72))


def barracks():
    model = Model()
    slab = model.box(-26, 26, -44, 46, 0, SLAB, "concrete")
    ground = [(-26, -44, SLAB), (26, -44, SLAB), (26, 46, SLAB), (-26, 46, SLAB)]
    slab.line([(-26, 34, SLAB), (26, 34, SLAB)], "concrete_line", 0.5, facing=ground)
    slab.line([(0, 34, SLAB), (0, 46, SLAB)], "concrete_line", 0.5, facing=ground)

    hut = model.rings([[(x, BACK, z) for x, z in ARCH], [(x, FRONT, z) for x, z in ARCH]], "roof")
    for j in range(len(ARCH) - 1):
        (x0, z0), (x1, z1) = ARCH[j], ARCH[j + 1]
        wall = [(x0, BACK, z0), (x0, FRONT, z0), (x1, FRONT, z1), (x1, BACK, z1)]
        if j in (0, 6):  # the upright foot of the roof is concrete
            hut.mark(wall, "concrete_dark")
            continue
        for y in (-28, -10, 8, 26):  # the ribs of the sheets
            hut.line([(x0, y, z0), (x1, y, z1)], "roof_line", 0.5, facing=wall)
        if j in (1, 5):  # windows low on each side
            for share in (0.14, 0.44, 0.74):
                hut.mark(inset(wall, share, 0.3, 1 - share - 0.13, 0.34), "glass")
        if j in (2, 4):
            share = 0.12 if j == 2 else 0.55
            hut.mark([point_on(wall, share, 0), point_on(wall, share + 0.3, 0), point_on(wall, share + 0.22, 1),
                      point_on(wall, share + 0.06, 1)], "camo")
        if j == 3:
            hut.mark([point_on(wall, 0.5, 0), point_on(wall, 0.72, 0), point_on(wall, 0.8, 1), point_on(wall, 0.44, 1)],
                     "camo")
    for y, look in ((FRONT, 1), (BACK, -1)):  # the two ends
        end = [(-HALF * look, y, SLAB), (HALF * look, y, SLAB), (HALF * look, y, TOP), (-HALF * look, y, TOP)]
        hut.mark([(x, y, z) for x, z in ARCH], "hull")
        hut.line([(x, y, z) for x, z in ARCH[1:-1]], "roof_line", 1.2, facing=end)
        if look > 0:
            hut.mark([(-4.5, y, SLAB), (4.5, y, SLAB), (4.5, y, SLAB + 13), (-4.5, y, SLAB + 13)], "door")
            hut.line([(0, y, SLAB), (0, y, SLAB + 13)], "grille", 0.5, facing=end)
            hut.mark([(-2, y, SLAB + 15), (2, y, SLAB + 15), (2, y, SLAB + 17), (-2, y, SLAB + 17)], "lamp", flat=True)
            for side in (-1, 1):
                hut.mark([(side * 9, y, SLAB + 6), (side * 15, y, SLAB + 6), (side * 15, y, SLAB + 11.5),
                          (side * 9, y, SLAB + 11.5)], "glass")
        else:
            hut.mark([(-5, y, SLAB + 6), (5, y, SLAB + 6), (5, y, SLAB + 11.5), (-5, y, SLAB + 11.5)], "glass")
            hut.line([(0, y, SLAB + 6), (0, y, SLAB + 11.5)], "hull", 0.6, facing=end)
            hut.mark([(-3, y, SLAB + 15), (3, y, SLAB + 15), (3, y, SLAB + 18), (-3, y, SLAB + 18)], "grille")

    for y in (-19, 17):  # the vents on the ridge
        model.drum(0, y, TOP, TOP + 3.2, 2.6, "metal", sides=8, chamfer=0.8)

    # On the apron in front of the door: crates and a drum.
    crate = model.box(11, 19, 37, 44, SLAB, 7, "stow", chamfer=0.6)
    crate.line([(15, 37.6, 7), (15, 43.4, 7)], "stow_dark", 0.6,
               facing=[(11.6, 37.6, 7), (18.4, 37.6, 7), (18.4, 43.4, 7), (11.6, 43.4, 7)])
    model.box(20, 25, 38, 43, SLAB, 4.6, "wood")
    model.drum(-16, 41, SLAB, 8, 2.8, "stow_dark", sides=10, chamfer=0.5)
    model.drum(-21.5, 39, SLAB, 8, 2.8, "lamp_red", sides=10, chamfer=0.5)
    return model


MODEL = barracks()


def draw(palette, direction):
    return render(MODEL, palette, SIZE, ORIGIN, direction, pitch=PITCH)
