"""An attack helicopter without its rotor, 128x128, in 16 directions seen from above. Drawn with Pillow 13.0.0.

The rotor is another sheet (helicopter_rotor.py), drawn over this one at the same place: its mast
is the model's origin, so the helicopter turns around it. No cast shadow here: the shadow is the
sheet of helicopter_shadow.py, which a game draws on the ground under a flying helicopter.
Units are pixels of the final image: x to the right, y forwards, z up.

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/helicopter.png
"""
from turntable import Model, circle, inset, point_on, render

SIZE = (128, 128)
ORIGIN = (64, 64)  # the mast of the rotor, in the middle of the image
PITCH = 55
VARIANTS = {"direction": [360 * i / 16 for i in range(16)]}
FRAME_MS = 120

ROOF = 18  # the top of the body
MAST = 25  # the height the rotor sits at: nothing of the helicopter in its reach is higher
BOOM = 15  # the top of the tail boom


def section(y, half, low, high):
    """The outline of the body at this y: eight (x, y, z) points, from the belly and around."""
    cut = 0.3 * half
    return [(x, y, z) for x, z in ((-half + cut, low), (half - cut, low), (half, low + cut), (half, high - cut),
                                   (half - cut, high), (-half + cut, high), (-half, high - cut), (-half, low + cut))]


def face(a, b, j):
    """The face between two outlines that starts at their point j."""
    k = (j + 1) % 8
    return [a[j], a[k], b[k], b[j]]


def helicopter():
    model = Model()

    # Skids and their struts.
    for side in (-1, 1):
        model.rod((side * 9.2, -11, 1.2), (side * 9.2, 16, 1.2), 1.1, "frame", sides=6)
        for y in (-6, 11):
            model.rod((side * 9.2, y, 1.7), (side * 7, y, 5.2), 0.65, "frame", sides=5)

    # The body: outlines from the back to the nose.
    back, rear, front, brow, nose = (section(-20, 3.8, 9, BOOM), section(-10, 8, 5, ROOF), section(10, 8, 5, ROOF),
                                     section(21, 6.2, 5.6, 15), section(29, 2.5, 7, 10.8))
    body = model.rings([back, rear, front, brow, nose], "hull")
    for a, b, parts in ((front, brow, (2, 3, 4, 5, 6)), (brow, nose, (3, 4, 5))):  # the glass of the cockpit
        for j in parts:
            wall = face(a, b, j)
            if j == 2:  # on a side only its upper half
                pane = inset(wall, 0.12, 0.5, 0.12, 0.06)
            elif j == 6:
                pane = inset(wall, 0.5, 0.12, 0.06, 0.12)
            else:
                pane = inset(wall, 0.1, 0.12)
            body.mark(pane, "glass")
            if j == 4:
                body.mark([point_on(pane, 0.14, 0.1), point_on(pane, 0.3, 0.1), point_on(pane, 0.44, 0.9),
                           point_on(pane, 0.28, 0.9)], "glass_glint", flat=True)
    top = face(rear, front, 4)
    body.mark([point_on(top, 0, 0.6), point_on(top, 0.55, 0.52), point_on(top, 1, 0.74), point_on(top, 1, 1),
               point_on(top, 0, 1)], "camo")
    right, left = face(rear, front, 2), face(rear, front, 6)
    body.mark([point_on(right, 0, 0.06), point_on(right, 1, 0.16), point_on(right, 1, 0.42), point_on(right, 0, 0.32)],
              "camo")
    body.line([point_on(right, 0.1, 0.68), point_on(right, 0.9, 0.68)], "hull_line", 0.5, facing=right)
    body.mark([point_on(left, 0.56, 0), point_on(left, 0.92, 0), point_on(left, 0.82, 1), point_on(left, 0.66, 1)],
              "camo")
    body.line([point_on(left, 0.32, 0.1), point_on(left, 0.32, 0.9)], "hull_line", 0.5, facing=left)
    body.mark(inset(face(rear, front, 3), 0.1, 0.1, 0.1, 0.62), "camo")
    body.mark(inset(face(rear, front, 5), 0.62, 0.1, 0.1, 0.1), "camo")
    model.box(-2, 2, 19.5, 24, 3, 5.5, "frame")  # the gun under the nose
    model.rod((0, 24, 4.1), (0, 32.5, 3.9), 0.85, "gun", sides=5)

    # The engines on the roof and the mast.
    engine = model.box(-5.8, 5.8, -14, 6, ROOF, 22.5, "hull_dark", chamfer=1.5)
    lid = [(-4.3, -12.5, 22.5), (4.3, -12.5, 22.5), (4.3, 4.5, 22.5), (-4.3, 4.5, 22.5)]
    engine.mark(inset(lid, 0.14, 0.58, 0.14, 0.1), "grille")
    engine.line([(0, -12.5, 22.5), (0, -4.5, 22.5)], "hull_line", 0.5, facing=lid)
    for side in (-1, 1):
        model.rod((side * 7.4, -17, 19.6), (side * 7.4, -6, 19.6), 1.5, "exhaust", sides=6)
    model.drum(0, 0, 22.5, MAST, 2, "frame", sides=8)

    # Short wings with a pod of rockets under each.
    for side in (-1, 1):
        x0, x1 = sorted((side * 8, side * 17.5))
        wing = model.box(x0, x1, -5, 4, 10.8, 12.2, "hull")
        wing.mark([(side * 12, -5, 12.2), (side * 17.5, -5, 12.2), (side * 17.5, 4, 12.2), (side * 14.5, 4, 12.2)],
                  "camo")
        pod = model.rod((side * 14.2, -7, 8.4), (side * 14.2, 7, 8.4), 2.2, "stow_dark", sides=8)
        pod.mark([(side * 14.2 + 1.4 * x, 7, 8.4 + 1.4 * z) for x, z in circle(0, 0, 1, 6)], "rocket_tip", flat=True)

    # The tail: boom, tailplane, fin and the small rotor on its left.
    def boom(y, half, low):
        return [(-half, y, low), (half, y, low), (half, y, BOOM), (-half, y, BOOM)]
    tail = model.rings([boom(-50, 1.5, 13), boom(-20, 3, 10)], "hull")
    for side in (-1, 1):
        wall = [(side * 1.5, -50, 13), (side * 3, -20, 10), (side * 3, -20, BOOM), (side * 1.5, -50, BOOM)]
        tail.mark(inset(wall, 0.3, 0.12, 0.52, 0.12), "marking")
        tail.mark(inset(wall, 0.62, 0.1, 0.12, 0.1), "camo")
        x0, x1 = sorted((side * 2.2, side * 8.8))
        model.box(x0, x1, -42.5, -37.5, 13.4, 14.6, "hull_dark")
    top = [(-1.5, -50, BOOM), (1.5, -50, BOOM), (3, -20, BOOM), (-3, -20, BOOM)]
    tail.mark(inset(top, 0.1, 0.55, 0.1, 0.1), "camo")
    tail.mark(inset(top, 0.1, 0.3, 0.1, 0.52), "marking")
    outline = [(-43, BOOM), (-50.5, BOOM), (-54.5, 25), (-50.5, 25)]  # (y, z) of the fin
    fin = model.rings([[(-0.75, y, z) for y, z in outline], [(0.75, y, z) for y, z in outline]], "hull")
    for x in (-0.75, 0.75):
        fin.mark([(x, -48.4, 17.4), (x, -50.6, 17.4), (x, -53, 23.6), (x, -50.4, 23.6)], "lamp_red")
    blades = model.wheel(-2, -1.1, -51.5, 20.5, 5.2, "frame", sides=10, bevel=0.3)
    blades.mark([(-2, -51.5 + y, 20.5 + z) for y, z in circle(0, 0, 4.2, 10)], "gun")
    blades.mark([(-2, -51.5 + y, 20.5 + z) for y, z in circle(0, 0, 1.3, 6)], "frame")
    return model


MODEL = helicopter()


def draw(palette, direction):
    return render(MODEL, palette, SIZE, ORIGIN, direction, pitch=PITCH, shadow=0)
