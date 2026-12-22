"""A rocket launcher truck without its rack, 128x128, in 16 directions seen from above. Drawn with Pillow 13.0.0.

The rack of rockets is another sheet (launcher_rack.py), drawn over this one at the same place:
the turntable of the rack is the model's origin, so the truck turns around it. Units are pixels of
the final image: x to the right, y forwards, z up.

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/launcher.png
"""
from turntable import Model, circle, inset, point_on, rect, render

SIZE = (128, 128)
ORIGIN = (64, 76)  # as for every vehicle of the set
PITCH = 55
VARIANTS = {"direction": [360 * i / 16 for i in range(16)]}
FRAME_MS = 120

BED = 15.5  # the top of the bed
SILL = 19.5  # where the windows of the cab start
ROOF = 24.5  # the top of the cab
TABLE = 24.6  # the height the rack sits at: nothing of the truck is higher


def launcher():
    model = Model()

    # Chassis, three axles and their wheels.
    model.box(-6, 6, -28.5, 41, 7, 11, "frame")
    for y in (32, -9.5, -22):
        model.box(-9.5, 9.5, y - 1.2, y + 1.2, 4.8, 7, "frame")
        for side in (-1, 1):
            inner, outer = side * 9.5, side * 16
            wheel = model.wheel(min(inner, outer), max(inner, outer), y, 6.3, 6.3, "tyre")
            wheel.mark([(outer, wy, 6.3 + wz) for wy, wz in circle(y, 0, 3.5, 10)], "wheel")
            wheel.mark([(outer, wy, 6.3 + wz) for wy, wz in circle(y, 0, 1.3, 8)], "frame")
    for side in (-1, 1):
        x0, x1 = sorted((side * 9.5, side * 15.4))
        model.box(x0, x1, 2, 21, 8, 12.4, "stow", chamfer=0.8)  # a locker under the bed

    # Bumper and cab: armoured, over the front wheels, with small windows.
    bumper = model.box(-15, 15, 42, 44.4, 8.6, 12.8, "frame", chamfer=0.6)
    for side in (-1, 1):
        bumper.mark([(side * 9.4, 44.4, 9.6), (side * 13.4, 44.4, 9.6), (side * 13.4, 44.4, 11.8),
                     (side * 9.4, 44.4, 11.8)], "lamp", flat=True)
    cab = model.box(-14.5, 14.5, 24.5, 42, 13, SILL, "hull")
    face = [(-14.5, 42, 13), (14.5, 42, 13), (14.5, 42, SILL), (-14.5, 42, SILL)]
    cab.mark(inset(face, 0.3, 0.22), "grille", flat=True)
    for z in (15.4, 16.6):
        cab.line([(-5.4, 42, z), (5.4, 42, z)], "hull_dark", 0.5, facing=face)
    for side in (-1, 1):
        x = side * 14.5
        wall = [(x, 24.5, 13), (x, 42, 13), (x, 42, SILL), (x, 24.5, SILL)]
        cab.line([(x, 27, 13.6), (x, 27, SILL)], "hull_line", 0.5, facing=wall)
        cab.line([(x, 38.6, 13.6), (x, 38.6, SILL)], "hull_line", 0.5, facing=wall)
        cab.mark([(x, 29, 14.6), (x, 34, 14.6), (x, 33, SILL), (x, 30, SILL)], "camo")
    base, top = rect(-14, 14, 25, 41.5), rect(-12, 12, 26.5, 37)
    house = model.stack([(SILL, base), (ROOF, top)], "hull")
    for j in range(4):
        k = (j + 1) % 4
        wall = [(*base[j], SILL), (*base[k], SILL), (*top[k], ROOF), (*top[j], ROOF)]
        if j == 0:
            continue  # the back of the cab has no window
        pane = inset(wall, 0.12, 0.2, 0.12, 0.22)
        house.mark(pane, "glass")
        house.mark([point_on(pane, 0.16, 0), point_on(pane, 0.3, 0), point_on(pane, 0.46, 1),
                    point_on(pane, 0.32, 1)], "glass_glint", flat=True)
        if j == 2:  # the post between the two panes of the windscreen
            house.line([point_on(wall, 0.5, 0.1), point_on(wall, 0.5, 0.9)], "hull", 1.2, facing=wall)
    roof = [(x, y, ROOF) for x, y in top]
    house.mark([(-12, 26.5, ROOF), (-3, 26.5, ROOF), (0, 31, ROOF), (-6, 35, ROOF), (-12, 33, ROOF)], "camo")
    hatch = [(x, y, ROOF) for x, y in circle(5.6, 31.6, 2.8, 10)]
    house.line(hatch + hatch[:1], "hull_line", 0.5, facing=roof)

    # The bed, with what stays on it: the reloads behind the cab, the stand of the rack, a spare wheel.
    bed = model.box(-14.5, 14.5, -30, 24, 13, BED, "hull_dark")
    deck = [(-13.5, -29, BED), (13.5, -29, BED), (13.5, 23, BED), (-13.5, 23, BED)]
    bed.mark(deck, "floor")
    for y in (-24.5, -14.5, 14):
        bed.line([(-13.5, y, BED), (13.5, y, BED)], "hull_line", 0.5, facing=deck)
    for side in (-1, 1):
        x = side * 14.5
        wall = [(x, -30, 13), (x, 24, 13), (x, 24, BED), (x, -30, BED)]
        bed.line([(x, -30, 14.2), (x, 24, 14.2)], "hull_line", 0.5, facing=wall)
    for side in (-1, 1):
        bed.mark([(side * 9.6, -30, 13.4), (side * 13.6, -30, 13.4), (side * 13.6, -30, 15.1),
                  (side * 9.6, -30, 15.1)], "lamp_red", flat=True)
    crate = model.box(-12.5, 12.5, 16, 23, BED, 22.5, "stow", chamfer=0.8)
    lid = [(-11.7, 16.8, 22.5), (11.7, 16.8, 22.5), (11.7, 22.2, 22.5), (-11.7, 22.2, 22.5)]
    for x in (-6, 0, 6):
        crate.line([(x, 16.8, 22.5), (x, 22.2, 22.5)], "stow_dark", 0.6, facing=lid)
    back = [(-12.5, 16, BED), (12.5, 16, BED), (12.5, 16, 21.7), (-12.5, 16, 21.7)]
    for x in (-6, 0, 6):
        crate.line([(x, 16, BED + 0.4), (x, 16, 21.7)], "stow_dark", 0.6, facing=back)
    stand = model.box(-10.5, 10.5, -12, 12, BED, 19.4, "hull", chamfer=0.9)
    top = [(-9.6, -11.1, 19.4), (9.6, -11.1, 19.4), (9.6, 11.1, 19.4), (-9.6, 11.1, 19.4)]
    stand.mark([(-9.6, -11.1, 19.4), (-2, -11.1, 19.4), (2, -5, 19.4), (-4, 0, 19.4), (-9.6, -2, 19.4)], "camo")
    for side in (-1, 1):
        x = side * 10.5
        stand.mark([(x, -7, BED + 0.6), (x, 7, BED + 0.6), (x, 7, 18), (x, -7, 18)], "hull_dark")
    stand.line([top[0], top[1]], "hull_line", 0.5, facing=top)
    model.drum(0, 0, 19.4, TABLE, 7.6, "hull_dark", sides=16)
    spare = model.drum(0, -21.5, BED, 18.6, 5.6, "tyre", sides=12, chamfer=0.8)
    spare.mark([(x, y, 18.6) for x, y in circle(0, -21.5, 2.9, 10)], "wheel")
    spare.mark([(x, y, 18.6) for x, y in circle(0, -21.5, 1.1, 8)], "frame")
    for side in (-1, 1):  # the legs that steady the truck, folded up
        x0, x1 = sorted((side * 11, side * 14.5))
        model.box(x0, x1, -29.6, -25.6, BED, 21, "frame", chamfer=0.6)
    return model


MODEL = launcher()


def draw(palette, direction):
    return render(MODEL, palette, SIZE, ORIGIN, direction, pitch=PITCH)
