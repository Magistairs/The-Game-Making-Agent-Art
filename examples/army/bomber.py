"""A twin-engine bomber in flight, 160x160, in 16 directions seen from above. Drawn with Pillow 13.0.0.

No cast shadow here: the shadow is the sheet of bomber_shadow.py, which a game draws on the
ground under the bomber. The discs of the turning propellers let what is behind them show through.
Units are pixels of the final image: x to the right, y forwards, z up; the middle of the bomber is
the model's origin.

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/bomber.png
"""
from PIL import Image, ImageChops

from turntable import Model, circle, inset, point_on, render

SIZE = (160, 160)
ORIGIN = (80, 80)  # the middle of the image
PITCH = 55
VARIANTS = {"direction": [360 * i / 16 for i in range(16)]}
FRAME_MS = 120

ROOF = 13  # the top of the body, where the wing lies
WING = 14.8  # the top of the wing
ENGINES = (-21, 21)  # x of the two engines
DISC = 0.38  # how opaque the disc of a turning propeller is


def section(y, half, low, high):
    """The outline of the body at this y: eight (x, y, z) points, from the belly and around."""
    cut = 0.3 * half
    return [(x, y, z) for x, z in ((-half + cut, low), (half - cut, low), (half, low + cut), (half, high - cut),
                                   (half - cut, high), (-half + cut, high), (-half, high - cut), (-half, low + cut))]


def face(a, b, j):
    """The face between two outlines that starts at their point j."""
    k = (j + 1) % 8
    return [a[j], a[k], b[k], b[j]]


def bomber(turning):
    model = Model()

    # The body, from the tail to the glass nose.
    tail, rear, front, brow, nose = (section(-42, 1.8, 9, 12.5), section(-10, 6.5, 3, ROOF), section(22, 6.5, 3, ROOF),
                                     section(34, 5, 3.8, 11.5), section(42, 2, 6, 9.5))
    body = model.rings([tail, rear, front, brow, nose], "hull")
    for a, b in ((front, brow), (brow, nose)):
        for j in (3, 4, 5):
            pane = inset(face(a, b, j), 0.12, 0.14)
            body.mark(pane, "glass")
            if j == 4 and a is front:
                body.mark([point_on(pane, 0.14, 0.1), point_on(pane, 0.3, 0.1), point_on(pane, 0.44, 0.9),
                           point_on(pane, 0.28, 0.9)], "glass_glint", flat=True)
                body.line([point_on(pane, 0.5, 0), point_on(pane, 0.5, 1)], "hull", 0.8, facing=pane)
    for j in (2, 6):  # the sides: a row of windows, a door, a patch
        wall = face(rear, front, j)
        for i in range(4):
            share = 0.36 + 0.13 * i
            pane = (inset(wall, 0.5, share, 0.16, 1 - share - 0.07) if j == 2
                    else inset(wall, share, 0.5, 1 - share - 0.07, 0.16))
            body.mark(pane, "glass")
        if j == 2:
            body.line([point_on(wall, 0.1, 0.16), point_on(wall, 0.9, 0.16), point_on(wall, 0.9, 0.28),
                       point_on(wall, 0.1, 0.28)], "hull_line", 0.5, facing=wall)
        else:
            body.mark([point_on(wall, 0.02, 0), point_on(wall, 0.3, 0), point_on(wall, 0.22, 1), point_on(wall, 0.08, 1)],
                      "camo")
    for j in (2, 3, 4, 5, 6):  # a band around the tail
        body.mark(inset(face(tail, rear, j), 0, 0.42, 0, 0.44) if j in (2, 3, 4) else
                  inset(face(tail, rear, j), 0.42, 0, 0.44, 0), "marking")
    spine = face(tail, rear, 4)
    body.mark(inset(spine, 0, 0.66, 0, 0.04), "camo")
    top = face(rear, front, 4)
    body.mark(inset(top, 0, 0.02, 0, 0.84), "camo")
    dome = model.drum(0, 17, ROOF, 15.2, 2.6, "glass", sides=8, chamfer=1)  # the gunner on the roof
    dome.line([(-0.7, 17, 15.2), (-0.7, 21.5, 16)], "frame", 0.5)
    dome.line([(0.7, 17, 15.2), (0.7, 21.5, 16)], "frame", 0.5)

    # The wing lies on the body, in one piece.
    shape = [(-52, 0), (-6, -4), (6, -4), (52, 0), (52, 7), (6, 12), (-6, 12), (-52, 7)]
    wing = model.stack([(ROOF, shape), (WING, shape)], "hull")
    top = [(x, y, WING) for x, y in shape]
    wing.mark([(-52, 0, WING), (-40, -1.04, WING), (-36, 5, WING), (-44, 7.87, WING), (-52, 7, WING)], "camo")
    wing.mark([(-17, -3.04, WING), (-6, -4, WING), (-2, 3, WING), (-12, 6, WING)], "camo")
    wing.mark([(10, 11.57, WING), (30, 9.4, WING), (27, 3, WING), (14, 4, WING)], "camo")
    wing.mark([(40, -1.04, WING), (52, 0, WING), (52, 4, WING), (43, 3, WING)], "camo")
    for x in ENGINES:  # the soot behind each engine
        wing.mark([(x - 1.6, 10, WING), (x + 1.6, 10, WING), (x + 1.2, -2.6, WING), (x - 1.2, -2.6, WING)], "hull_dark")
    for side in (-1, 1):
        wing.mark([(side * 37 + x, 3.4 + y, WING) for x, y in circle(0, 0, 3.3, 12)], "marking")
        wing.mark([(side * 37 + x, 3.4 + y, WING) for x, y in circle(0, 0, 1.6, 8)], "rocket_tip")
        wing.line([(side * 8, -1.4, WING), (side * 50, 1.8, WING)], "hull_line", 0.5, facing=top)
        wing.mark([(side * 49.5, 0.4, WING), (side * 52, 0.6, WING), (side * 52, 6.6, WING), (side * 49.5, 6.9, WING)],
                  "lamp_red" if side < 0 else "stow")

    # An engine under each side of the wing, and its propeller.
    for x in ENGINES:
        model.rod((x, -5, 10.2), (x, 18, 10.2), 2.7, "hull_dark", sides=8)
        model.rod((x, 18, 10.2), (x, 21, 10.2), 1.1, "frame", sides=6)
        if turning:
            model.rod((x, 19, 10.2), (x, 19.5, 10.2), 6.8, "gun", sides=14)

    # The tail: one tailplane across, and the fin on it.
    shape = [(-18, -41), (18, -41), (18, -36), (4, -30), (-4, -30), (-18, -36)]
    plane = model.stack([(12.9, shape), (13.9, shape)], "hull")
    plane.mark([(-18, -41, 13.9), (-9, -41, 13.9), (-8, -34.5, 13.9), (-18, -36, 13.9)], "camo")
    plane.mark([(11, -41, 13.9), (18, -41, 13.9), (18, -36, 13.9), (12, -33.4, 13.9)], "camo")
    outline = [(-28, 13.9), (-42.5, 13.9), (-46, 28), (-40, 28)]  # (y, z)
    fin = model.rings([[(-0.7, y, z) for y, z in outline], [(0.7, y, z) for y, z in outline]], "hull")
    for x in (-0.7, 0.7):
        fin.mark([(x, -37.4, 22), (x, -44.5, 22), (x, -45.5, 26), (x, -39.5, 26)], "lamp_red")
        fin.mark([(x, -31, 15), (x, -39, 15), (x, -40.5, 20), (x, -34.6, 20)], "camo")
    return model


MODEL = bomber(False)
TURNING = bomber(True)


def draw(palette, direction):
    image = render(MODEL, palette, SIZE, ORIGIN, direction, pitch=PITCH, shadow=0)
    veil = render(TURNING, palette, SIZE, ORIGIN, direction, pitch=PITCH, shadow=0)
    changed = ImageChops.difference(image, veil).convert("L").point(lambda value: 255 if value else 0)
    alpha = veil.getchannel("A").point(lambda value: round(value * DISC))
    veil.putalpha(ImageChops.multiply(alpha, changed))
    image.alpha_composite(veil)
    return image
