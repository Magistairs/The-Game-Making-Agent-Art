"""The hull of a tank, 128x128, in 16 directions seen from above. Drawn with Pillow 13.0.0.

The turret is another sheet (turret.py), which the game draws over this one at the same place:
the turret turns on its own, so the two cannot be one image. Units are pixels of the final image:
x to the tank's right, y forwards, z up.

Re-run from this folder (the sheet hull.png and hull.json):
    python ../../processes/code-drawn/scripts/draw.py hull.py palette.json hull.png

Batch re-run, paths relative to examples/:
draw: palette=tank/palette.json output=tank/hull.png
"""
from turntable import Model, circle, inset, point_on, rect, render

SIZE = (128, 128)
ORIGIN = (64, 76)  # where the turret's pivot, on the ground, lands in every direction: the same in turret.py
PITCH = 55
VARIANTS = {"direction": [360 * i / 16 for i in range(16)]}
FRAME_MS = 120

TRACK = [(-27, 0), (25, 0), (33, 6.5), (32, 11), (-32, 11), (-33.5, 6)]  # (y, z), seen from the side
DECK = 17.5  # the height of the top of the hull
RING = 18.3  # the height the turret sits at


def hull():
    model = Model()

    # Tracks: the side outline pulled across, with links on it and the wheels on the outer side.
    for side in (-1, 1):
        inner, outer = side * 12.5, side * 20.5
        track = model.rings([[(inner, y, z) for y, z in TRACK], [(outer, y, z) for y, z in TRACK]], "track")
        for (y0, z0), (y1, z1) in zip(TRACK, TRACK[1:] + TRACK[:1]):
            face = [(inner, y0, z0), (outer, y0, z0), (outer, y1, z1), (inner, y1, z1)]
            count = max(1, round(((y1 - y0) ** 2 + (z1 - z0) ** 2) ** 0.5 / 2.6))
            for i in range(1, count):
                y, z = y0 + (y1 - y0) * i / count, z0 + (z1 - z0) * i / count
                track.line([(inner, y, z), (outer, y, z)], "track_line", 0.5, facing=face)
        for y in (-21, -12, -3, 6, 15, 24):
            track.mark([(outer, wy, 4.7 + wz) for wy, wz in circle(y, 0, 4.0, 10)], "wheel")
            track.mark([(outer, wy, 4.7 + wz) for wy, wz in circle(y, 0, 1.5, 8)], "hub")
        for y, z, radius in ((-29.3, 7.2, 2.9), (28.8, 7.3, 2.9)):
            track.mark([(outer, wy, z + wz) for wy, wz in circle(y, 0, radius, 10)], "wheel")
            track.mark([(outer, wy, z + wz) for wy, wz in circle(y, 0, 1.1, 8)], "frame")

    # Belly, then the plate over the tracks, then the body with its sloped front.
    model.box(-12.5, 12.5, -30, 30, 3, 11, "hull_dark")
    plate = model.box(-18.8, 18.8, -30.5, 29.5, 11, 12.4, "hull")
    plate.mark([(-18.8, 12, 12.4), (-16, 12, 12.4), (-16, 23, 12.4), (-18.8, 20, 12.4)], "camo")
    plate.mark([(18.8, -24, 12.4), (16, -24, 12.4), (16, -12, 12.4), (18.8, -14, 12.4)], "camo")
    low, high = rect(-16, 16, -29.5, 28), rect(-14.5, 14.5, -28, 19.5)
    body = model.stack([(12.4, low), (DECK, high)], "hull")
    front = [(-16, 28, 12.4), (16, 28, 12.4), (14.5, 19.5, DECK), (-14.5, 19.5, DECK)]
    # Camouflage first: what comes after is drawn over it.
    body.mark([(-14.5, -2, DECK), (-6, -8, DECK), (3, -2, DECK), (-2, 8, DECK), (-14.5, 10, DECK)], "camo")
    body.mark([(3, 19.5, DECK), (14.5, 19.5, DECK), (14.5, 7, DECK), (8, 10, DECK)], "camo")
    body.mark([(-14.5, -28, DECK), (-3, -28, DECK), (0, -21, DECK), (-8, -13, DECK), (-14.5, -17, DECK)], "camo")
    body.mark([point_on(front, 0.56, 0), point_on(front, 1, 0), point_on(front, 1, 1), point_on(front, 0.7, 1)],
              "camo")
    body.mark(inset(front, 0.14, 0.56, 0.6, 0.16), "grille", flat=True)  # the driver's slit
    spare = inset(front, 0.5, 0.2, 0.1, 0.42)  # spare track links
    body.mark(spare, "track")
    for share in (0.25, 0.5, 0.75):
        low_point = tuple(spare[0][i] + (spare[1][i] - spare[0][i]) * share for i in range(3))
        high_point = tuple(spare[3][i] + (spare[2][i] - spare[3][i]) * share for i in range(3))
        body.line([low_point, high_point], "track_line", 0.5, facing=front)
    top = [(x, y, DECK) for x, y in high]
    for side in (-1, 1):
        x0, x1 = sorted((side * 3, side * 12.2))
        grille = [(x0, -26.5, DECK), (x1, -26.5, DECK), (x1, -15, DECK), (x0, -15, DECK)]
        body.mark(grille, "grille")
        for y in (-24.2, -21.9, -19.6, -17.3):
            body.line([(x0 + 0.6, y, DECK), (x1 - 0.6, y, DECK)], "hull_line", 0.5, facing=top)
        wall = [(side * 16, -29.5, 12.4), (side * 16, 28, 12.4), (side * 14.5, 19.5, DECK),
                (side * 14.5, -28, DECK)]
        share = 0.12 if side < 0 else 0.52
        body.mark([point_on(wall, share, 0), point_on(wall, share + 0.26, 0), point_on(wall, share + 0.2, 1),
                   point_on(wall, share + 0.04, 1)], "camo")
    body.line([(-14.5, -13, DECK), (14.5, -13, DECK)], "hull_line", 0.5, facing=top)
    body.line([(-14.5, 13.2, DECK), (14.5, 13.2, DECK)], "hull_line", 0.5, facing=top)
    back = [(-16, -29.5, 12.4), (16, -29.5, 12.4), (14.5, -28, DECK), (-14.5, -28, DECK)]
    for side in (-1, 1):
        body.mark(inset(back, 0.08 if side < 0 else 0.8, 0.25, 0.8 if side < 0 else 0.08, 0.25),
                  "lamp_red", flat=True)

    # On the deck: the ring the turret turns on, and the driver's hatch.
    model.drum(0, 0, DECK, RING, 11.6, "hull_dark", sides=16)
    hatch = model.drum(-8.2, 15.6, DECK, 18.2, 3.0, "hull", sides=10)
    lid = [(x, y, 18.2) for x, y in circle(-8.2, 15.6, 1.8, 10)]
    hatch.line(lid + lid[:1], "hull_line", 0.5, facing=lid)

    # On the plate over the tracks: lamps, stowage and the exhausts.
    for side in (-1, 1):
        x0, x1 = sorted((side * 16.3, side * 18.7))
        lamp = model.box(x0, x1, 26.2, 28.6, 12.4, 15, "frame")
        lamp.mark([(x0 + 0.4, 28.6, 12.9), (x1 - 0.4, 28.6, 12.9), (x1 - 0.4, 28.6, 14.6),
                   (x0 + 0.4, 28.6, 14.6)], "lamp", flat=True)
        box = model.box(x0, x1, -8, 9, 12.4, 15.6, "stow", chamfer=0.6)
        lid = [(x0 + 0.6, -7.4, 15.6), (x1 - 0.6, -7.4, 15.6), (x1 - 0.6, 8.4, 15.6), (x0 + 0.6, 8.4, 15.6)]
        for y in (-2.5, 3.5):
            box.line([(x0 + 0.6, y, 15.6), (x1 - 0.6, y, 15.6)], "stow_dark", 0.6, facing=lid)
        x = side * 17.6
        model.rod((x, -31.5, 13.8), (x, -14, 13.8), 1.3, "exhaust")
    return model


MODEL = hull()


def draw(palette, direction):
    return render(MODEL, palette, SIZE, ORIGIN, direction, pitch=PITCH)
