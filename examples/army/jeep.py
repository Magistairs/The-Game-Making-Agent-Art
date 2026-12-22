"""A scout car, 128x128, in 16 directions seen from above. Drawn with Pillow 13.0.0.

Its machine gun is another sheet (jeep_gun.py), drawn over this one at the same place: the post
of the gun is the model's origin. Units are pixels of the final image: x to the car's right,
y forwards, z up.

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/jeep.png
"""
from turntable import Model, circle, inset, rect, render

SIZE = (128, 128)
ORIGIN = (64, 76)  # as for every vehicle of the set
PITCH = 55
VARIANTS = {"direction": [360 * i / 16 for i in range(16)]}
FRAME_MS = 120

FLOOR = 9.5  # the height of the floor of the tub
RAIL = 15  # the height of the top of its walls
POST = 19.5  # the height the gun sits at: nothing of the car is higher


def jeep():
    model = Model()

    # Chassis, axles and wheels.
    model.box(-5.5, 5.5, -14.5, 24, 5, 8, "frame")
    for y in (17, -8.5):
        model.box(-8.5, 8.5, y - 1, y + 1, 3.6, 5, "frame")
        for side in (-1, 1):
            inner, outer = side * 8.5, side * 13
            wheel = model.wheel(min(inner, outer), max(inner, outer), y, 5.2, 5.2, "tyre", bevel=1.0)
            wheel.mark([(outer, wy, 5.2 + wz) for wy, wz in circle(y, 0, 2.7, 10)], "wheel")
            wheel.mark([(outer, wy, 5.2 + wz) for wy, wz in circle(y, 0, 1.0, 8)], "frame")

    # Bumpers.
    model.box(-10.5, 10.5, 25, 26.6, 6, 8.6, "frame")
    model.box(-9.5, 9.5, -17.4, -16, 6, 8.4, "frame")

    # Bonnet, with a flat nose and the lamps beside the grille.
    low, high = rect(-7.5, 7.5, 11.5, 25), rect(-6, 6, 11.5, 24)
    bonnet = model.stack([(8, low), (14, low), (15.6, high)], "hull")
    nose = [(-7.5, 25, 8), (7.5, 25, 8), (7.5, 25, 14), (-7.5, 25, 14)]
    bonnet.mark(inset(nose, 0.3, 0.2), "grille", flat=True)
    for x in (-1.6, 0, 1.6):
        bonnet.line([(x, 25, 9.4), (x, 25, 12.6)], "hull_dark", 0.5, facing=nose)
    for side in (-1, 1):
        bonnet.mark([(side * 4.8, 25, 10), (side * 7, 25, 10), (side * 7, 25, 12.6), (side * 4.8, 25, 12.6)],
                    "lamp", flat=True)
    top = [(x, y, 15.6) for x, y in high]
    bonnet.mark([(-6, 13, 15.6), (-1, 13, 15.6), (2, 17, 15.6), (-2, 21, 15.6), (-6, 20, 15.6)], "camo")
    bonnet.mark(inset(top, 0.36, 0.34), "marking")  # a white square, the mark of the side
    bonnet.line([(0, 12.2, 15.6), (0, 23.4, 15.6)], "hull_line", 0.5, facing=top)
    for side in (-1, 1):
        x0, x1 = sorted((side * 7.5, side * 13.2))
        model.box(x0, x1, 11.5, 23.4, 10.8, 12, "hull_dark")  # the front wings, over the wheels

    # The tub: a floor, two sides cut low at the doors, a back wall.
    floor = model.box(-8.5, 8.5, -16, 11.5, 8, FLOOR, "hull_dark")
    deck = [(-7.5, -15, FLOOR), (7.5, -15, FLOOR), (7.5, 10.5, FLOOR), (-7.5, 10.5, FLOOR)]
    floor.mark(deck, "floor")
    for side in (-1, 1):
        x0, x1 = sorted((side * 7.5, side * 8.5))
        x = side * 8.5
        rear = model.box(x0, x1, -16, 2.5, FLOOR, RAIL, "hull")
        wall = [(x, -16, FLOOR), (x, 2.5, FLOOR), (x, 2.5, RAIL), (x, -16, RAIL)]
        rear.mark([(x, -13, FLOOR), (x, -7, FLOOR), (x, -8.5, RAIL), (x, -12, RAIL)], "camo")
        rear.line([(x, -16, 12.4), (x, 2.5, 12.4)], "hull_line", 0.5, facing=wall)
        model.box(x0, x1, 2.5, 8.5, FLOOR, 12.2, "hull")  # the door sill
        model.box(x0, x1, 8.5, 11.5, FLOOR, RAIL, "hull")
        x0, x1 = sorted((side * 8.5, side * 13.2))
        model.box(x0, x1, -14.5, -2.5, 10.8, 12, "hull_dark")  # the rear wings
    back = model.box(-7.5, 7.5, -16, -15, FLOOR, RAIL, "hull")
    wall = [(-7.5, -16, FLOOR), (7.5, -16, FLOOR), (7.5, -16, RAIL), (-7.5, -16, RAIL)]
    for side in (-1, 1):
        back.mark([(side * 5.4, -16, 10.2), (side * 7.2, -16, 10.2), (side * 7.2, -16, 12),
                   (side * 5.4, -16, 12)], "lamp_red", flat=True)
    back.line([(-7.5, -16, 12.6), (7.5, -16, 12.6)], "hull_line", 0.5, facing=wall)

    # Windscreen: a frame with two panes, seen from both sides.
    screen = model.box(-7.5, 7.5, 10.5, 11.5, RAIL, POST, "frame")
    for y in (11.5, 10.5):
        for side in (-1, 1):
            x0, x1 = sorted((side * 0.7, side * 6.7))
            pane = [(x0, y, RAIL + 0.8), (x1, y, RAIL + 0.8), (x1, y, POST - 0.8), (x0, y, POST - 0.8)]
            screen.mark(pane, "glass")
            screen.mark([(x0 + 1.2, y, RAIL + 0.8), (x0 + 2.4, y, RAIL + 0.8), (x0 + 4, y, POST - 0.8),
                         (x0 + 2.8, y, POST - 0.8)], "glass_glint", flat=True)

    # Seats, the wheel, and the post of the gun between the seats and the bench.
    for side in (-1, 1):
        x0, x1 = sorted((side * 1.3, side * 6.6))
        model.box(x0, x1, 4.6, 9, FLOOR, 11.6, "seat")
        model.box(x0, x1, 3.2, 4.6, FLOOR, 15.4, "seat")
    model.box(-6.6, 6.6, -13.6, -10, FLOOR, 11.6, "seat")
    model.box(-6.6, 6.6, -15, -13.6, FLOOR, 15.4, "seat")
    model.drum(0, 0, FLOOR, 11, 2.2, "frame", sides=8)
    model.rod((0, 0, 11), (0, 0, POST), 0.9, "frame", sides=6)

    # Behind: a spare wheel, a can and a rolled sheet.
    spare = model.rod((3, -16, 12.2), (3, -18.4, 12.2), 4.0, "tyre", sides=12)
    spare.mark([(3 + wx, -18.4, 12.2 + wz) for wx, wz in circle(0, 0, 2.0, 10)], "wheel")
    model.box(-7, -3.4, -18.6, -16, 10.2, 15, "stow", chamfer=0.5)
    model.rod((-6.4, -5.5, 10.8), (6.4, -5.5, 10.8), 1.3, "canvas", sides=8)
    return model


MODEL = jeep()


def draw(palette, direction):
    return render(MODEL, palette, SIZE, ORIGIN, direction, pitch=PITCH)
