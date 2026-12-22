"""An eight-wheeled armoured carrier, 128x128, in 16 directions seen from above. Drawn with Pillow 13.0.0.

Its turret is another sheet (apc_turret.py), drawn over this one at the same place: the ring of
the turret is the model's origin. Units are pixels of the final image: x to the right, y forwards,
z up.

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/apc.png
"""
from turntable import Model, circle, inset, point_on, render

SIZE = (128, 128)
ORIGIN = (64, 76)  # as for every vehicle of the set
PITCH = 55
VARIANTS = {"direction": [360 * i / 16 for i in range(16)]}
FRAME_MS = 120

SILL = 11.4  # the bottom of the upper hull, over the wheels
BELT = 14.4  # where its sides start to lean in
DECK = 21  # its top
RING = 22.8  # the height the turret sits at: nothing of the carrier is higher
LOW = [(-15.5, -30), (15.5, -30), (15.5, 24), (9.5, 31), (-9.5, 31), (-15.5, 24)]
HIGH = [(-11, -27), (11, -27), (11, 14), (6.5, 19.5), (-6.5, 19.5), (-11, 14)]


def apc():
    model = Model()

    # The lower hull between the wheels, and four wheels a side.
    model.box(-9.5, 9.5, -28.5, 29, 4.6, SILL, "hull_dark")
    for y in (-21.5, -8.5, 6.5, 19.5):
        for side in (-1, 1):
            inner, outer = side * 9.5, side * 15.4
            wheel = model.wheel(min(inner, outer), max(inner, outer), y, 5.6, 5.6, "tyre")
            wheel.mark([(outer, wy, 5.6 + wz) for wy, wz in circle(y, 0, 3.1, 10)], "wheel")
            wheel.mark([(outer, wy, 5.6 + wz) for wy, wz in circle(y, 0, 1.2, 8)], "frame")

    # The upper hull: upright up to the belt, then leaning in to the deck, with a pointed nose.
    body = model.stack([(SILL, LOW), (BELT, LOW), (DECK, HIGH)], "hull")
    top = [(x, y, DECK) for x, y in HIGH]
    body.mark([(-11, -6, DECK), (-4, -11, DECK), (2, -7, DECK), (-3, 0, DECK), (-11, 2, DECK)], "camo")
    body.mark([(4, 14, DECK), (11, 14, DECK), (11, 4, DECK), (6, 6, DECK)], "camo")
    body.mark([(-2, -27, DECK), (9, -27, DECK), (11, -22, DECK), (11, -17, DECK), (3, -19, DECK)], "camo")
    for x in (-5.4, 5.4):  # the hatches of the driver and of the commander
        hatch = [(hx, hy, DECK) for hx, hy in circle(x, 12.6, 2.9, 10)]
        body.line(hatch + hatch[:1], "hull_line", 0.5, facing=top)
    grille = [(-9.6, -25.4, DECK), (-3, -25.4, DECK), (-3, -16.4, DECK), (-9.6, -16.4, DECK)]
    body.mark(grille, "grille")
    for y in (-23.2, -20.9, -18.6):
        body.line([(-9.2, y, DECK), (-3.4, y, DECK)], "hull_line", 0.5, facing=top)
    body.line([(-11, -13.4, DECK), (11, -13.4, DECK)], "hull_line", 0.5, facing=top)

    for side in (-1, 1):
        wall = [(side * 15.5, -30, BELT), (side * 15.5, 24, BELT), (side * 11, 14, DECK), (side * 11, -27, DECK)]
        share = 0.1 if side < 0 else 0.5
        body.mark([point_on(wall, share, 0), point_on(wall, share + 0.28, 0), point_on(wall, share + 0.22, 1),
                   point_on(wall, share + 0.05, 1)], "camo")
        for share in (0.22, 0.42, 0.62):  # the slits of the men inside
            body.mark(inset(wall, share, 0.42, 0.94 - share, 0.3), "grille", flat=True)
        body.mark(inset(wall, 0.8, 0.28, 0.1, 0.28), "marking")
        belt = [(side * 15.5, -30, SILL), (side * 15.5, 24, SILL), (side * 15.5, 24, BELT), (side * 15.5, -30, BELT)]
        body.line([point_on(belt, 0, 0.5), point_on(belt, 1, 0.5)], "hull_line", 0.5, facing=belt)

    nose = [(-9.5, 31, BELT), (9.5, 31, BELT), (6.5, 19.5, DECK), (-6.5, 19.5, DECK)]
    for share in (0.14, 0.58):  # the driver's windows
        pane = inset(nose, share, 0.5, 0.72 - share, 0.2)
        body.mark(pane, "glass")
        body.mark([point_on(pane, 0.2, 0), point_on(pane, 0.42, 0), point_on(pane, 0.6, 1),
                   point_on(pane, 0.38, 1)], "glass_glint", flat=True)
    body.line([point_on(nose, 0.06, 0.22), point_on(nose, 0.94, 0.22)], "hull_line", 0.6, facing=nose)
    chin = [(-9.5, 31, SILL), (9.5, 31, SILL), (9.5, 31, BELT), (-9.5, 31, BELT)]
    for share in (0.06, 0.74):
        body.mark(inset(chin, share, 0.2, 0.8 - share, 0.2), "lamp", flat=True)

    stern = [(-15.5, -30, BELT), (15.5, -30, BELT), (11, -27, DECK), (-11, -27, DECK)]
    door = inset(stern, 0.36, 0.14)
    body.line(door + door[:1], "hull_line", 0.5, facing=stern)
    tail = [(-15.5, -30, SILL), (15.5, -30, SILL), (15.5, -30, BELT), (-15.5, -30, BELT)]
    for share in (0.05, 0.83):
        body.mark(inset(tail, share, 0.2, 0.88 - share, 0.2), "lamp_red", flat=True)

    # On the deck, lower than the ring: a pack, the exhaust, and the ring itself.
    model.drum(0, 0, DECK, RING, 8.6, "hull_dark", sides=16)
    pack = model.box(2.5, 9.6, -25.6, -16.4, DECK, RING, "stow")
    lid = [(2.5, -25.6, RING), (9.6, -25.6, RING), (9.6, -16.4, RING), (2.5, -16.4, RING)]
    for y in (-22.6, -19.4):
        pack.line([(2.9, y, RING), (9.2, y, RING)], "stow_dark", 0.6, facing=lid)
    model.rod((-9.4, -12, DECK + 0.9), (-9.4, 6, DECK + 0.9), 0.9, "exhaust", sides=6)
    return model


MODEL = apc()


def draw(palette, direction):
    return render(MODEL, palette, SIZE, ORIGIN, direction, pitch=PITCH)
