"""The hull of a tracked anti-aircraft gun, 128x128, in 16 directions seen from above. Drawn with Pillow 13.0.0.

Its gun mount is another sheet (flak_turret.py), drawn over this one at the same place: the ring
of the mount is the model's origin. Units are pixels of the final image: x to the right,
y forwards, z up.

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/flak.png
"""
from turntable import Model, circle, inset, point_on, rect, render

SIZE = (128, 128)
ORIGIN = (64, 76)  # as for every vehicle of the set
PITCH = 55
VARIANTS = {"direction": [360 * i / 16 for i in range(16)]}
FRAME_MS = 120

TRACK = [(-23, 0), (21, 0), (28, 6), (27, 10), (-27.5, 10), (-29, 5.5)]  # (y, z), seen from the side
PLATE = 11.4  # the top of the plate over the tracks
DECK = 16  # the top of the hull
RING = 17  # the height the mount sits at: nothing of the hull is higher


def flak():
    model = Model()

    # Tracks: the side outline pulled across, with links on it and the wheels on the outer side.
    for side in (-1, 1):
        inner, outer = side * 11.5, side * 18.5
        track = model.rings([[(inner, y, z) for y, z in TRACK], [(outer, y, z) for y, z in TRACK]], "track")
        for (y0, z0), (y1, z1) in zip(TRACK, TRACK[1:] + TRACK[:1]):
            face = [(inner, y0, z0), (outer, y0, z0), (outer, y1, z1), (inner, y1, z1)]
            count = max(1, round(((y1 - y0) ** 2 + (z1 - z0) ** 2) ** 0.5 / 2.6))
            for i in range(1, count):
                y, z = y0 + (y1 - y0) * i / count, z0 + (z1 - z0) * i / count
                track.line([(inner, y, z), (outer, y, z)], "track_line", 0.5, facing=face)
        for y in (-17.5, -8.5, 0.5, 9.5, 18.5):
            track.mark([(outer, wy, 4.4 + wz) for wy, wz in circle(y, 0, 3.8, 10)], "wheel")
            track.mark([(outer, wy, 4.4 + wz) for wy, wz in circle(y, 0, 1.4, 8)], "hub")
        for y, z in ((-25.2, 6.4), (24.2, 6.4)):
            track.mark([(outer, wy, z + wz) for wy, wz in circle(y, 0, 2.6, 10)], "wheel")
            track.mark([(outer, wy, z + wz) for wy, wz in circle(y, 0, 1.0, 8)], "frame")

    # Belly, the plate over the tracks, then a low flat body with a short sloped front.
    model.box(-11.5, 11.5, -26, 25, 3, 10, "hull_dark")
    plate = model.box(-18.5, 18.5, -27.5, 26.5, 10, PLATE, "hull")
    plate.mark([(-18.5, 6, PLATE), (-15.5, 6, PLATE), (-15.5, 18, PLATE), (-18.5, 15, PLATE)], "camo")
    plate.mark([(18.5, -22, PLATE), (15.5, -22, PLATE), (15.5, -11, PLATE), (18.5, -13, PLATE)], "camo")
    low, high = rect(-15.5, 15.5, -27, 26), rect(-14.5, 14.5, -26, 20)
    body = model.stack([(PLATE, low), (DECK, high)], "hull")
    top = [(x, y, DECK) for x, y in high]
    body.mark([(-14.5, -26, DECK), (-4, -26, DECK), (-1, -20, DECK), (-9, -14, DECK), (-14.5, -17, DECK)], "camo")
    body.mark([(4, 20, DECK), (14.5, 20, DECK), (14.5, 9, DECK), (9, 12, DECK)], "camo")
    body.mark([(-14.5, 4, DECK), (-10, 8, DECK), (-11, 16, DECK), (-14.5, 17, DECK)], "camo")
    grille = [(2, -24.6, DECK), (12.6, -24.6, DECK), (12.6, -15, DECK), (2, -15, DECK)]
    body.mark(grille, "grille")
    for y in (-22.4, -20.2, -18, -15.8):
        body.line([(2.5, y, DECK), (12.1, y, DECK)], "hull_line", 0.5, facing=top)
    body.line([(-14.5, -13, DECK), (14.5, -13, DECK)], "hull_line", 0.5, facing=top)
    hatch = [(x, y, DECK) for x, y in circle(-8.4, 15.2, 2.9, 10)]
    body.line(hatch + hatch[:1], "hull_line", 0.5, facing=top)
    front = [(-15.5, 26, PLATE), (15.5, 26, PLATE), (14.5, 20, DECK), (-14.5, 20, DECK)]
    body.mark(inset(front, 0.14, 0.3, 0.62, 0.25), "grille", flat=True)  # the driver's slit
    for share in (0.5, 0.82):
        body.mark(inset(front, share, 0.25, 0.9 - share, 0.3), "lamp", flat=True)
    back = [(-15.5, -27, PLATE), (15.5, -27, PLATE), (14.5, -26, DECK), (-14.5, -26, DECK)]
    for share in (0.06, 0.84):
        body.mark(inset(back, share, 0.2, 0.9 - share, 0.25), "lamp_red", flat=True)
    for side in (-1, 1):
        wall = [(side * 15.5, -27, PLATE), (side * 15.5, 26, PLATE), (side * 14.5, 20, DECK),
                (side * 14.5, -26, DECK)]
        share = 0.5 if side < 0 else 0.14
        body.mark([point_on(wall, share, 0), point_on(wall, share + 0.26, 0), point_on(wall, share + 0.2, 1),
                   point_on(wall, share + 0.04, 1)], "camo")

    # The ring of the mount, and what rides on the plate, lower than the ring.
    model.drum(0, 0, DECK, RING, 11.8, "hull_dark", sides=16)
    for side in (-1, 1):
        x0, x1 = sorted((side * 15.8, side * 18.3))
        box = model.box(x0, x1, -10, 8, PLATE, 15, "stow", chamfer=0.6)
        lid = [(x0 + 0.6, -9.4, 15), (x1 - 0.6, -9.4, 15), (x1 - 0.6, 7.4, 15), (x0 + 0.6, 7.4, 15)]
        for y in (-4, 2):
            box.line([(x0 + 0.6, y, 15), (x1 - 0.6, y, 15)], "stow_dark", 0.6, facing=lid)
    model.rod((17.2, -27.5, 13), (17.2, -13, 13), 1.2, "exhaust", sides=6)
    return model


MODEL = flak()


def draw(palette, direction):
    return render(MODEL, palette, SIZE, ORIGIN, direction, pitch=PITCH)
