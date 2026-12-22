"""A truck and its load, 128x128, in 16 directions seen from above. Drawn with Pillow 13.0.0.

The truck is described once, as volumes with marks on their faces; turntable.py draws it at each
angle with the same light. Units are pixels of the final image: x to the truck's right, y
forwards, z up.

Re-run from this folder (the sheet truck.png, truck.json and the turning GIF):
    python ../../processes/code-drawn/scripts/draw.py truck.py palette.json truck.png --preview truck.gif --scale 2 --ground "#8a9a5b"

Batch re-run, paths relative to examples/ (the previews still need the commands of render.json):
draw: palette=truck/palette.json output=truck/truck.png
"""
from turntable import Model, circle, inset, point_on, rect, render, turned

SIZE = (128, 128)
ORIGIN = (64, 78)  # where the middle of the truck, on the ground, lands in every direction
PITCH = 55  # the camera's angle above the ground
VARIANTS = {"direction": [360 * i / 16 for i in range(16)]}  # degrees, clockwise, 0 = facing east
FRAME_MS = 120  # for the turning preview


def crate(model, outline, z0, z1):
    box = model.stack([(z0, outline), (z1, outline)], "crate")
    lid = [(x, y, z1) for x, y in outline]
    panel = inset(lid, 0.13, 0.13)
    box.mark(panel, "crate_light")
    box.line([panel[0], panel[2]], "crate_dark", 0.7, facing=lid)
    box.line([panel[1], panel[3]], "crate_dark", 0.7, facing=lid)
    for a, b in zip(outline, outline[1:] + outline[:1]):
        wall = [(*a, z0), (*b, z0), (*b, z1), (*a, z1)]
        panel = inset(wall, 0.14, 0.16)
        box.mark(panel, "crate_light")
        box.line([panel[0], panel[2]], "crate_dark", 0.6, facing=wall)


def truck():
    model = Model()

    # Chassis, axles and wheels. Nothing crosses: each volume stops where the next one starts.
    model.box(-8, 8, -36, 36.5, 8, 14.5, "frame")
    for y in (26.5, -23):
        model.box(-10, 10, y - 1.4, y + 1.4, 5.6, 8, "frame")
        for side in (-1, 1):
            inner, outer = side * 10, side * 17
            wheel = model.wheel(min(inner, outer), max(inner, outer), y, 7.2, 7.2, "tyre")
            wheel.mark([(outer, wy, 7.2 + wz) for wy, wz in circle(y, 0, 4.0, 10)], "hub")
            wheel.mark([(outer, wy, 7.2 + wz) for wy, wz in circle(y, 0, 1.5, 8)], "frame")
    for side in (-1, 1):
        x0, x1 = sorted((side * 9, side * 15))
        model.box(x0, x1, -13, -1, 8.6, 13.6, "tank", chamfer=1.0)  # a tank under the bed
        x0, x1 = sorted((side * 11, side * 16.6))
        model.box(x0, x1, 4.5, 18, 9.6, 11.4, "metal")  # a step under the door

    # Bumpers.
    front = model.box(-15.5, 15.5, 37, 40, 8, 13, "metal", chamfer=1.0)
    front.mark([(-4.5, 40, 9), (4.5, 40, 9), (4.5, 40, 12), (-4.5, 40, 12)], "plate", flat=True)
    rear = model.box(-15, 15, -39, -37, 9, 13, "metal", chamfer=0.8)
    rear.mark([(-4.5, -39, 9.6), (4.5, -39, 9.6), (4.5, -39, 12.2), (-4.5, -39, 12.2)], "plate", flat=True)

    # Bonnet: a block whose top is smaller and set back, so its front and sides slope.
    low, high = rect(-14.5, 14.5, 22, 37), rect(-12.3, 12.3, 22, 34.6)
    bonnet = model.stack([(14.5, low), (21, low), (23.6, high)], "body")
    nose = [(-14.5, 37, 14.5), (14.5, 37, 14.5), (14.5, 37, 21), (-14.5, 37, 21)]
    grille = [(-8.5, 37, 15.6), (8.5, 37, 15.6), (8.5, 37, 20.2), (-8.5, 37, 20.2)]
    bonnet.mark(grille, "grille", flat=True)
    for z in (16.7, 17.9, 19.1):
        bonnet.line([(-8.2, 37, z), (8.2, 37, z)], "metal", 0.5, facing=nose)
    top = [(x, y, 23.6) for x, y in high]
    for side in (-1, 1):
        bonnet.mark([(side * 9.6, 37, 16.2), (side * 13.6, 37, 16.2), (side * 13.6, 37, 20),
                     (side * 9.6, 37, 20)], "lamp", flat=True)
        x = side * 14.5
        bonnet.mark([(x, 22, 17.2), (x, 37, 17.2), (x, 37, 19.4), (x, 22, 19.4)], "stripe")
        bonnet.line([(side * 6.5, 23.5, 23.6), (side * 6.5, 33.2, 23.6)], "body_line", 0.55, facing=top)
        bonnet.mark([(side * 8.4, 25.5, 23.6), (side * 10.6, 25.5, 23.6), (side * 10.6, 31, 23.6),
                     (side * 8.4, 31, 23.6)], "grille")

    # Cab: the doors, then the glass house with a sloped windscreen, then what sits on the roof.
    cab = model.box(-15, 15, 2, 22, 14.5, 25, "body")
    for side in (-1, 1):
        x = side * 15
        wall = [(x, 2, 14.5), (x, 22, 14.5), (x, 22, 25), (x, 2, 25)]
        cab.mark([(x, 2, 17.2), (x, 22, 17.2), (x, 22, 19.4), (x, 2, 19.4)], "stripe")
        cab.line([(x, 4.2, 15.2), (x, 4.2, 25)], "body_line", 0.55, facing=wall)
        cab.line([(x, 19.2, 15.2), (x, 19.2, 25)], "body_line", 0.55, facing=wall)
        cab.line([(x, 6, 21.4), (x, 9, 21.4)], "metal", 0.8, facing=wall)  # the handle
    base, top = rect(-14.5, 14.5, 3, 21.5), rect(-12, 12, 4.2, 17.2)
    roof = rect(-10.4, 10.4, 5.8, 15.6)
    house = model.stack([(25, base), (34, top), (35.6, roof)], "body")
    for j in range(4):
        k = (j + 1) % 4
        wall = [(*base[j], 25), (*base[k], 25), (*top[k], 34), (*top[j], 34)]
        glass = inset(wall, 0.09 if j % 2 == 0 else 0.12, 0.16, None, 0.14)
        house.mark(glass, "glass")
        # A thin slanted glint, the same on every window.
        house.mark([point_on(glass, 0.14, 0.12), point_on(glass, 0.26, 0.12), point_on(glass, 0.44, 0.88),
                    point_on(glass, 0.32, 0.88)], "glass_glint", flat=True)
    house.line([(-9, 6.4, 35.6), (9, 6.4, 35.6)], "body_line", 0.5, facing=[(x, y, 35.6) for x, y in roof])
    model.box(-5.5, 5.5, 9.2, 12.2, 35.6, 37.6, "frame", chamfer=0.5)
    for x in (-3, 3):
        model.drum(x, 10.7, 37.6, 40.2, 1.9, "amber", sides=8, chamfer=0.6)  # the beacons
    house.line([(-8.6, 7.2, 35.6), (-9.6, 4.2, 48)], "frame", 0.6)  # the aerial
    for side in (-1, 1):
        x0, x1 = sorted((side * 15.2, side * 18.4))
        model.box(x0, x1, 19.6, 21.2, 25.5, 30, "frame")  # the mirrors

    # Bed: a floor of planks between four boards.
    floor = model.box(-15, 15, -37, 1.2, 14.5, 17, "body_dark")
    deck = [(-13.5, -35.5, 17), (13.5, -35.5, 17), (13.5, -0.4, 17), (-13.5, -0.4, 17)]
    floor.mark(deck, "wood")
    for x in (-9, -4.5, 0, 4.5, 9):
        floor.line([(x, -35.5, 17), (x, -0.4, 17)], "wood_dark", 0.5, facing=deck)
    for side in (-1, 1):
        x0, x1 = sorted((side * 13.5, side * 15))
        board = model.box(x0, x1, -37, 1.2, 17, 24, "body")
        x = side * 15
        wall = [(x, -37, 17), (x, 1.2, 17), (x, 1.2, 24), (x, -37, 24)]
        board.line([(x, -37, 20.5), (x, 1.2, 20.5)], "body_line", 0.55, facing=wall)
        for y in (-25, -12):
            board.line([(x, y, 17.3), (x, y, 24)], "body_line", 0.55, facing=wall)
    tail = model.box(-13.5, 13.5, -37, -35.5, 17, 24, "body")
    back = [(-13.5, -37, 17), (13.5, -37, 17), (13.5, -37, 24), (-13.5, -37, 24)]
    tail.line([(-13.5, -37, 20.5), (13.5, -37, 20.5)], "body_line", 0.55, facing=back)
    for side in (-1, 1):
        tail.mark([(side * 9.5, -37, 17.6), (side * 13, -37, 17.6), (side * 13, -37, 20),
                   (side * 9.5, -37, 20)], "lamp_red", flat=True)
    model.box(-13.5, 13.5, -0.4, 1.2, 17, 27.5, "body", chamfer=0.6)

    # Load: two crates, a barrel and a sack.
    crate(model, rect(-11.5, -1.5, -14.5, -3.5), 17, 27)
    crate(model, turned(rect(1.5, 11.5, -33, -23.5), (6.5, -28), 14), 17, 25.5)
    barrel = model.drum(6.6, -10.5, 17, 29.5, 5.2, "barrel", sides=12, chamfer=0.9)
    barrel.mark([(x, y, 29.5) for x, y in circle(6.6, -10.5, 3.3, 12)], "barrel_lid")
    barrel.mark([(x, y, 29.5) for x, y in circle(8.2, -9.4, 0.8, 6)], "metal", flat=True)
    around = circle(6.6, -10.5, 5.25, 12)
    for z in (20.5, 26):  # the hoops, side by side: each piece shows when its side of the barrel does
        for (x0, y0), (x1, y1) in zip(around, around[1:] + around[:1]):
            barrel.line([(x0, y0, z), (x1, y1, z)], "metal", 0.6, facing=[(x0, y0, 17), (x1, y1, 17), (x1, y1, z)])
    sack = [(-12.2, -31), (-7, -33.6), (-2.6, -31.5), (-2.2, -24.5), (-7, -21.6), (-12.4, -24)]
    smaller = [(-7.2 + (x + 7.2) * 0.62, -27.6 + (y + 27.6) * 0.62) for x, y in sack]
    bag = model.stack([(17, sack), (20.6, sack), (23, smaller)], "sack")
    bag.line([(-9.4, -27.8, 23), (-5, -27.2, 23)], "sack_dark", 0.7, facing=[(x, y, 23) for x, y in smaller])
    return model


MODEL = truck()


def draw(palette, direction):
    return render(MODEL, palette, SIZE, ORIGIN, direction, pitch=PITCH)
