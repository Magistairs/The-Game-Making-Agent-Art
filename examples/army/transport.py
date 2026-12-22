"""A covered transport truck, 128x128, in 16 directions seen from above. Drawn with Pillow 13.0.0.

One sheet: nothing on it turns on its own. Units are pixels of the final image: x to the right,
y forwards, z up; the middle of the truck is the model's origin.

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/transport.png
"""
from turntable import Model, circle, inset, point_on, rect, render

SIZE = (128, 128)
ORIGIN = (64, 76)  # as for every vehicle of the set
PITCH = 55
VARIANTS = {"direction": [360 * i / 16 for i in range(16)]}
FRAME_MS = 120

BED = 15.5  # the top of the bed
SILL = 20  # where the windows of the cab start
ROOF = 26.5  # the top of the cab
BACK, FRONT = -36, 10  # the ends of the cover
COVER = [(-14.5, BED), (14.5, BED), (14.5, 25.5), (11, 30), (4.5, 32.5), (-4.5, 32.5), (-11, 30),
         (-14.5, 25.5)]  # (x, z), seen from behind


def transport():
    model = Model()

    # Chassis, three axles and their wheels.
    model.box(-6, 6, -35, 36, 7, 11, "frame")
    for y in (27.5, -14, -26.5):
        model.box(-9.5, 9.5, y - 1.2, y + 1.2, 4.8, 7, "frame")
        for side in (-1, 1):
            inner, outer = side * 9.5, side * 16
            wheel = model.wheel(min(inner, outer), max(inner, outer), y, 6.3, 6.3, "tyre")
            wheel.mark([(outer, wy, 6.3 + wz) for wy, wz in circle(y, 0, 3.5, 10)], "wheel")
            wheel.mark([(outer, wy, 6.3 + wz) for wy, wz in circle(y, 0, 1.3, 8)], "frame")
    for side in (-1, 1):
        x0, x1 = sorted((side * 9.5, side * 15.4))
        model.box(x0, x1, -5.5, 8, 8, 12.4, "stow", chamfer=0.8)  # the fuel tanks

    # Bumper, bonnet with its wings, and the cab.
    bumper = model.box(-15, 15, 38, 40.4, 8.4, 12.4, "frame", chamfer=0.6)
    low, high = rect(-10.5, 10.5, 24, 38), rect(-9, 9, 24, 36.4)
    bonnet = model.stack([(13, low), (19.4, low), (21, high)], "hull")
    nose = [(-10.5, 38, 13), (10.5, 38, 13), (10.5, 38, 19.4), (-10.5, 38, 19.4)]
    bonnet.mark(inset(nose, 0.26, 0.16), "grille", flat=True)
    for z in (15.2, 16.4, 17.6):
        bonnet.line([(-4.6, 38, z), (4.6, 38, z)], "hull_dark", 0.5, facing=nose)
    for side in (-1, 1):
        bonnet.mark([(side * 6.4, 38, 15), (side * 9.6, 38, 15), (side * 9.6, 38, 18.2), (side * 6.4, 38, 18.2)],
                    "lamp", flat=True)
        x0, x1 = sorted((side * 10.5, side * 16.4))
        model.box(x0, x1, 20.5, 35, 13.2, 14.6, "hull_dark")  # the wings over the front wheels
    top = [(x, y, 21) for x, y in high]
    bonnet.mark([(-9, 25, 21), (-2, 25, 21), (1, 30, 21), (-4, 34, 21), (-9, 32, 21)], "camo")
    bonnet.mark(inset(top, 0.56, 0.36, 0.12, 0.36), "marking")
    bonnet.line([(0, 24.8, 21), (0, 35.6, 21)], "hull_line", 0.5, facing=top)
    cab = model.box(-14, 14, 11.5, 24, 13, SILL, "hull")
    for side in (-1, 1):
        x = side * 14
        wall = [(x, 11.5, 13), (x, 24, 13), (x, 24, SILL), (x, 11.5, SILL)]
        cab.line([(x, 13.4, 13.6), (x, 13.4, SILL)], "hull_line", 0.5, facing=wall)
        cab.line([(x, 22, 13.6), (x, 22, SILL)], "hull_line", 0.5, facing=wall)
        cab.mark([(x, 15, 14.4), (x, 20, 14.4), (x, 19, 18.6), (x, 16, 18.6)], "camo")
    base, top = rect(-13.5, 13.5, 12, 23.5), rect(-12, 12, 13, 20.5)
    house = model.stack([(SILL, base), (ROOF, top)], "hull")
    for j in range(1, 4):  # the back of the cab is against the cover: no window
        k = (j + 1) % 4
        wall = [(*base[j], SILL), (*base[k], SILL), (*top[k], ROOF), (*top[j], ROOF)]
        pane = inset(wall, 0.1 if j == 2 else 0.14, 0.16, None, 0.2)
        house.mark(pane, "glass")
        house.mark([point_on(pane, 0.16, 0.1), point_on(pane, 0.28, 0.1), point_on(pane, 0.46, 0.9),
                    point_on(pane, 0.34, 0.9)], "glass_glint", flat=True)
    roof = [(x, y, ROOF) for x, y in top]
    house.mark([(2, 13, ROOF), (12, 13, ROOF), (12, 18, ROOF), (5, 20.5, ROOF)], "camo")
    house.line([(-11, 14.2, ROOF), (11, 14.2, ROOF)], "hull_line", 0.5, facing=roof)

    # The bed and its cover: a sheet over hoops, open at the back above the tailgate.
    bed = model.box(-14.5, 14.5, BACK - 0.5, FRONT + 0.5, 13, BED, "hull_dark")
    for side in (-1, 1):
        bed.mark([(side * 9.6, BACK - 0.5, 13.4), (side * 13.6, BACK - 0.5, 13.4), (side * 13.6, BACK - 0.5, 15.1),
                  (side * 9.6, BACK - 0.5, 15.1)], "lamp_red", flat=True)
    cover = model.rings([[(x, BACK, z) for x, z in COVER], [(x, FRONT, z) for x, z in COVER]], "canvas")
    for (x0, z0), (x1, z1) in zip(COVER[1:], COVER[2:] + COVER[:1]):  # every face but the floor
        face = [(x0, BACK, z0), (x1, BACK, z1), (x1, FRONT, z1), (x0, FRONT, z0)]
        for y in (-28.5, -20.5, -12.5, -4.5, 3.5):  # the hoops show through the sheet
            cover.line([(x0, y, z0), (x1, y, z1)], "canvas_dark", 0.6, facing=face)
    for side in (-1, 1):
        x = side * 14.5
        wall = [(x, BACK, BED), (x, FRONT, BED), (x, FRONT, 25.5), (x, BACK, 25.5)]
        cover.mark([(x, BACK, BED), (x, FRONT, BED), (x, FRONT, 19.6), (x, BACK, 19.6)], "hull")  # the boards
        cover.line([(x, BACK, 19.6), (x, FRONT, 19.6)], "hull_line", 0.6, facing=wall)
        cover.line([(x, BACK, 17.5), (x, FRONT, 17.5)], "hull_line", 0.5, facing=wall)
        y0 = -30 if side < 0 else -14
        cover.mark([(x, y0, 15.9), (x, y0 + 9, 15.9), (x, y0 + 7.5, 19.3), (x, y0 + 1.5, 19.3)], "camo")
        cover.mark([(x, y0 + 12, 20.4), (x, y0 + 16.5, 20.4), (x, y0 + 16.5, 24.4), (x, y0 + 12, 24.4)], "marking")
    left = [(-11, BACK, 30), (-4.5, BACK, 32.5), (-4.5, FRONT, 32.5), (-11, FRONT, 30)]
    cover.mark([point_on(left, 0.1, 0.16), point_on(left, 0.9, 0.22), point_on(left, 0.9, 0.42),
                point_on(left, 0.1, 0.36)], "canvas_dark")  # a patch
    crown = [(-4.5, BACK, 32.5), (4.5, BACK, 32.5), (4.5, FRONT, 32.5), (-4.5, FRONT, 32.5)]
    cover.mark([point_on(crown, 0.2, 0.6), point_on(crown, 1, 0.56), point_on(crown, 1, 0.8),
                point_on(crown, 0.3, 0.84)], "canvas_dark")
    cover.mark([(-12.4, BACK, 20), (12.4, BACK, 20), (12.4, BACK, 25.8), (9.6, BACK, 29.2), (3.8, BACK, 31.2),
                (-3.8, BACK, 31.2), (-9.6, BACK, 29.2), (-12.4, BACK, 25.8)], "grille", flat=True)  # the opening
    cover.mark([(-14.5, BACK, BED), (14.5, BACK, BED), (14.5, BACK, 20), (-14.5, BACK, 20)], "hull")  # the tailgate
    gate = [(-14.5, BACK, BED), (14.5, BACK, BED), (14.5, BACK, 20), (-14.5, BACK, 20)]
    cover.line([(-14.5, BACK, 20), (14.5, BACK, 20)], "hull_line", 0.6, facing=gate)
    for x in (-5, 5):
        cover.line([(x, BACK, BED + 0.4), (x, BACK, 20)], "hull_line", 0.5, facing=gate)
    return model


MODEL = transport()


def draw(palette, direction):
    return render(MODEL, palette, SIZE, ORIGIN, direction, pitch=PITCH)
