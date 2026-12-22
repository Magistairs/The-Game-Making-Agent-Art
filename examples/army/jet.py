"""A fighter jet in flight, 128x128, in 16 directions seen from above. Drawn with Pillow 13.0.0.

No cast shadow here: the shadow is the sheet of jet_shadow.py, which a game draws on the ground
under the jet. Units are pixels of the final image: x to the right, y forwards, z up; the middle
of the jet is the model's origin.

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/jet.png
"""
from turntable import Model, circle, inset, point_on, render

SIZE = (128, 128)
ORIGIN = (64, 64)  # the middle of the image
PITCH = 55
VARIANTS = {"direction": [360 * i / 16 for i in range(16)]}
FRAME_MS = 120


def section(y, half, low, high):
    """The outline of the body at this y: eight (x, y, z) points, from the belly and around."""
    cut = 0.3 * half
    return [(x, y, z) for x, z in ((-half + cut, low), (half - cut, low), (half, low + cut), (half, high - cut),
                                   (half - cut, high), (-half + cut, high), (-half, high - cut), (-half, low + cut))]


def face(a, b, j):
    """The face between two outlines that starts at their point j."""
    k = (j + 1) % 8
    return [a[j], a[k], b[k], b[j]]


def ridge(y):
    """The height of the top of the body in front of the wings."""
    return 11 - (y - 8) * 0.1


def jet():
    model = Model()

    # The body from the nozzle to the cockpit, then the grey nose.
    tail, rear, front, brow = section(-32, 4.6, 4, 9.6), section(-16, 5, 3.4, 10.4), section(8, 5, 3.4, 11), \
        section(22, 3.6, 4, 9.6)
    body = model.rings([tail, rear, front, brow], "hull")
    spine = face(rear, front, 4)
    body.mark([point_on(spine, 0, 0.1), point_on(spine, 1, 0.24), point_on(spine, 1, 0.56), point_on(spine, 0, 0.42)],
              "camo")
    body.line([point_on(spine, 0.5, 0.04), point_on(spine, 0.5, 0.96)], "hull_line", 0.5, facing=spine)
    back = face(tail, rear, 4)
    body.mark(inset(back, 0, 0.1, 0, 0.5), "camo")
    for j in (3, 5):
        body.mark(inset(face(rear, front, j), 0.1, 0.56, 0.1, 0.1), "camo")
        body.mark(inset(face(front, brow, j), 0.1, 0.5, 0.1, 0.12), "marking")
    cone = model.rings([brow, section(36, 0.7, 6.4, 7.6)], "gun")
    cone.line([(0, 36, 7), (0, 40.5, 7)], "frame", 0.5)  # the probe

    # The canopy, a bubble on the body.
    def glass(y, half, tall):
        return [(-half, y, ridge(y)), (half, y, ridge(y)), (0.55 * half, y, ridge(y) + tall),
                (-0.55 * half, y, ridge(y) + tall)]
    hoops = [glass(9, 1.3, 0.6), glass(13, 2.7, 2.7), (glass(18, 2.4, 2.5)), glass(21.6, 1.2, 0.5)]
    canopy = model.rings(hoops, "glass")
    roof = [hoops[1][3], hoops[1][2], hoops[2][2], hoops[2][3]]
    canopy.mark([point_on(roof, 0.12, 0.1), point_on(roof, 0.4, 0.1), point_on(roof, 0.5, 0.9), point_on(roof, 0.22, 0.9)],
                "glass_glint", flat=True)
    canopy.line([hoops[2][0], hoops[2][3], hoops[2][2], hoops[2][1]], "frame", 0.5)

    # Air intakes on the shoulders, and the nozzle.
    for side in (-1, 1):
        x0, x1 = sorted((side * 5, side * 8.2))
        intake = model.box(x0, x1, -2, 14, 3.8, 6, "hull_dark")
        intake.mark([(x0 + 0.5, 14, 4.2), (x1 - 0.5, 14, 4.2), (x1 - 0.5, 14, 5.7), (x0 + 0.5, 14, 5.7)], "grille",
                    flat=True)
    nozzle = model.rod((0, -32, 6.9), (0, -36, 6.9), 3, "frame", sides=10)
    nozzle.mark([(1.9 * x, -36, 6.9 + 1.9 * z) for x, z in circle(0, 0, 1, 8)], "rocket_tip", flat=True)
    nozzle.mark([(1.0 * x, -36, 6.9 + 1.0 * z) for x, z in circle(0, 0, 1, 6)], "lamp", flat=True)

    # Wings, with their missiles, and the tailplanes.
    for side in (-1, 1):
        shape = [(side * 5, 6), (side * 24, -12), (side * 24, -17), (side * 5, -20)]
        wing = model.stack([(6, shape), (7.2, shape)], "hull")
        top = [(x, y, 7.2) for x, y in shape]
        wing.mark([(side * 5, -3, 7.2), (side * 11, -7, 7.2), (side * 12, -15, 7.2), (side * 5, -14, 7.2)], "camo")
        wing.mark([(side * 20, -9, 7.2), (side * 24, -12.4, 7.2), (side * 24, -16.6, 7.2), (side * 19, -16, 7.2)],
                  "camo")
        wing.mark([(side * 16.4 + x, -11.6 + y, 7.2) for x, y in circle(0, 0, 2.7, 10)], "marking")
        wing.mark([(side * 16.4 + x, -11.6 + y, 7.2) for x, y in circle(0, 0, 1.3, 8)], "rocket_tip")
        wing.line([(side * 6.5, -17, 7.2), (side * 22.5, -14.6, 7.2)], "hull_line", 0.5, facing=top)
        for x, y0, y1 in ((side * 25, -19, -8), (side * 13, -12, 2.5)):  # at the tip, and under the wing
            z = 6.6 if abs(x) > 24 else 4.9
            missile = model.rod((x, y0, z), (x, y1, z), 0.95, "rocket", sides=6)
            missile.mark([(x + 0.7 * dx, y1, z + 0.7 * dz) for dx, dz in circle(0, 0, 1, 6)], "rocket_tip", flat=True)
            missile.line([(x, y1 - 2.2, z + 0.95), (x, y1 - 0.2, z + 0.95)], "rocket_tip", 0.9)
        shape = [(side * 4.9, -24), (side * 14.5, -31), (side * 14.5, -35), (side * 4.9, -33)]
        plane = model.stack([(6.4, shape), (7.4, shape)], "hull")
        plane.mark([(side * 9, -27.1, 7.4), (side * 14.5, -31, 7.4), (side * 14.5, -35, 7.4), (side * 9, -34, 7.4)],
                   "camo")

    # The fin.
    outline = [(-12, 10.5), (-31, 10.5), (-35.5, 21.5), (-29.5, 21.5)]  # (y, z)
    fin = model.rings([[(-0.6, y, z) for y, z in outline], [(0.6, y, z) for y, z in outline]], "hull")
    for x in (-0.6, 0.6):
        fin.mark([(x, -24.5, 17), (x, -33.6, 17), (x, -34.9, 20.2), (x, -27.5, 20.2)], "lamp_red")
        fin.mark([(x, -17, 11.2), (x, -24, 11.2), (x, -25.5, 15), (x, -20.5, 15)], "camo")
    return model


MODEL = jet()


def draw(palette, direction):
    return render(MODEL, palette, SIZE, ORIGIN, direction, pitch=PITCH, shadow=0)
