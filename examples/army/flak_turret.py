"""The gun mount of the anti-aircraft gun, 128x128, in 16 directions. Drawn with Pillow 13.0.0.

An open mount with two raised barrels and a dish behind. Drawn over the hull (flak.py) at the
same place: its pivot is the model's origin in both, and all of it is higher than all of the hull.
No cast shadow.

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/flak_turret.png
"""
import math

from turntable import Model, circle, inset, render

SIZE = (128, 128)
ORIGIN = (64, 76)
PITCH = 55
VARIANTS = {"direction": [360 * i / 16 for i in range(16)]}
FRAME_MS = 120

BASE = 17  # the height of the ring on the hull
FLOOR = 18.6
WALL = 26
RAISE = math.radians(34)  # how far the barrels point up
BREECH = (4.5, 24.6)  # (y, z) where the barrels leave the cradle


def along(length):
    """The (y, z) of a point this far along the barrels."""
    return (BREECH[0] + length * math.cos(RAISE), BREECH[1] + length * math.sin(RAISE))


def turret():
    model = Model()
    floor = model.drum(0, 0, BASE, FLOOR, 11.4, "hull_dark", sides=16)
    plate = [(x, y, FLOOR) for x, y in circle(0, 0, 9.6, 16)]
    floor.mark(plate, "floor")

    # Armour on three sides, open to the front and to the sky.
    for side in (-1, 1):
        x0, x1 = sorted((side * 8.6, side * 10.4))
        wall = model.box(x0, x1, -6.5, 6.5, FLOOR, WALL, "hull", chamfer=0.6)
        x = side * 10.4
        outside = [(x, -6.5, FLOOR), (x, 6.5, FLOOR), (x, 6.5, WALL - 0.6), (x, -6.5, WALL - 0.6)]
        wall.mark(inset(outside, 0.1, 0.16, 0.5, 0.2), "camo")
        wall.mark(inset(outside, 0.62, 0.24, 0.12, 0.28), "marking")
    rear = model.box(-8.6, 8.6, -9.6, -7.8, FLOOR, WALL - 1, "hull", chamfer=0.6)
    outside = [(-8.6, -9.6, FLOOR), (8.6, -9.6, FLOOR), (8.6, -9.6, WALL - 1.6), (-8.6, -9.6, WALL - 1.6)]
    rear.mark(inset(outside, 0.12, 0.18, 0.56, 0.2), "camo")

    # The cradle, the ammunition on each side of it, and the two barrels.
    model.box(-3.6, 3.6, -3, 4.5, FLOOR, 25.6, "frame", chamfer=0.8)
    for side in (-1, 1):
        x0, x1 = sorted((side * 3.6, side * 7.8))
        box = model.box(x0, x1, -4, 2.6, FLOOR, 23.4, "stow", chamfer=0.6)
        lid = [(x0 + 0.6, -3.4, 23.4), (x1 - 0.6, -3.4, 23.4), (x1 - 0.6, 2, 23.4), (x0 + 0.6, 2, 23.4)]
        box.line([(x0 + 0.6, -0.7, 23.4), (x1 - 0.6, -0.7, 23.4)], "stow_dark", 0.6, facing=lid)
    (y0, z0), (y1, z1), (y2, z2) = along(0), along(21), along(24.5)
    for x in (-1.9, 1.9):
        model.rod((x, y0, z0), (x, y1, z1), 0.95, "gun", sides=6)
        model.rod((x, y1, z1), (x, y2, z2), 1.45, "frame", sides=6)

    # Behind: a dish on a post, turned to where the barrels point.
    model.rod((0, -8.7, WALL - 1), (0, -8.7, 31.2), 0.8, "frame", sides=6)
    lean = math.radians(55)
    face = (math.cos(lean), math.sin(lean))  # (y, z) the dish looks along
    dish = model.rod((0, -8.7, 32), (0, -8.7 + 1.3 * face[0], 32 + 1.3 * face[1]), 4.6, "metal", sides=10)
    centre = (0, -8.7 + 1.3 * face[0], 32 + 1.3 * face[1])
    ring = [(centre[0] + 3.0 * math.cos(2 * math.pi * i / 10),
             centre[1] - 3.0 * math.sin(2 * math.pi * i / 10) * face[1],
             centre[2] + 3.0 * math.sin(2 * math.pi * i / 10) * face[0]) for i in range(10)]
    dish.mark(ring, "hub")
    dish.mark([(centre[0] + 0.9 * math.cos(2 * math.pi * i / 6),
                centre[1] - 0.9 * math.sin(2 * math.pi * i / 6) * face[1],
                centre[2] + 0.9 * math.sin(2 * math.pi * i / 6) * face[0]) for i in range(6)], "frame")
    return model


MODEL = turret()


def draw(palette, direction):
    return render(MODEL, palette, SIZE, ORIGIN, direction, pitch=PITCH, shadow=0)
