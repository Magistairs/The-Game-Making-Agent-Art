"""A headquarters building, 176x176, seen from its four sides. Drawn with Pillow 13.0.0.

Row 0 faces east, row 1 south (the door towards the player), row 2 west, row 3 north. Units are
pixels of the final image: x to the right, y forwards (the door), z up; the middle of the slab is
the model's origin.

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/headquarters.png
"""
import math

from turntable import Model, circle, inset, point_on, render

SIZE = (176, 176)
ORIGIN = (88, 100)
PITCH = 55
VARIANTS = {"direction": [0, 90, 180, 270]}
FRAME_MS = 120

SLAB = 1.2  # the top of the concrete slab
ROOF = 31  # the roof of the ground floor
TOWER = 50  # the roof of the command room


def walls(x0, x1, y0, y1, z0, z1):
    """The four walls and the top of a box, each from its bottom left corner as seen from outside."""
    return {"front": [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)],
            "back": [(x1, y0, z0), (x0, y0, z0), (x0, y0, z1), (x1, y0, z1)],
            "right": [(x1, y1, z0), (x1, y0, z0), (x1, y0, z1), (x1, y1, z1)],
            "left": [(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)],
            "top": [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]}


def panes(part, wall, count, start, end, low, high, colour="glass", gap=0.3):
    """`count` windows across a wall, between the shares start and end, from the share low up to high."""
    step = (end - start) / count
    for i in range(count):
        a, b = start + step * (i + gap / 2), start + step * (i + 1 - gap / 2)
        part.mark([point_on(wall, a, low), point_on(wall, b, low), point_on(wall, b, high), point_on(wall, a, high)],
                  colour)


def headquarters():
    model = Model()
    slab = model.box(-52, 52, -44, 50, 0, SLAB, "concrete")
    ground = walls(-52, 52, -44, 50, 0, SLAB)["top"]
    for x in (-26, 0, 26):
        slab.line([(x, 34, SLAB), (x, 50, SLAB)], "concrete_line", 0.5, facing=ground)

    # The ground floor.
    block = model.box(-46, 46, -38, 34, SLAB, ROOF, "concrete")
    side = walls(-46, 46, -38, 34, SLAB, ROOF)
    block.mark(inset(side["top"], 0.025, 0.035), "concrete_dark")  # the roof inside its rim
    for name in ("front", "back", "left", "right"):
        block.mark(inset(side[name], 0, 0, 0, 0.84), "concrete_dark")  # the foot of the walls
        block.line([point_on(side[name], 0, 0.86), point_on(side[name], 1, 0.86)], "concrete_line", 0.5,
                   facing=side[name])
    panes(block, side["front"], 3, 0.05, 0.38, 0.34, 0.74)
    panes(block, side["front"], 3, 0.62, 0.95, 0.34, 0.74)
    block.mark(inset(side["front"], 0.435, 0, 0.435, 0.42), "door")
    block.line([point_on(side["front"], 0.5, 0), point_on(side["front"], 0.5, 0.58)], "grille", 0.5, facing=side["front"])
    panes(block, side["back"], 5, 0.08, 0.7, 0.4, 0.72)
    block.mark(inset(side["back"], 0.8, 0, 0.08, 0.5), "door")
    panes(block, side["left"], 4, 0.1, 0.9, 0.34, 0.74)
    panes(block, side["right"], 2, 0.08, 0.42, 0.34, 0.74)
    block.mark(inset(side["right"], 0.56, 0, 0.1, 0.3), "door")  # a wide gate
    gate = inset(side["right"], 0.56, 0, 0.1, 0.3)
    for share in (0.25, 0.5, 0.75):
        block.line([point_on(gate, 0, share), point_on(gate, 1, share)], "grille", 0.5, facing=side["right"])
    block.mark(inset(side["right"], 0.56, 0.72, 0.1, 0.2), "hazard")
    top = side["top"]
    block.mark([(26 + x, -9 + y, ROOF) for x, y in circle(0, 0, 7, 14)], "marking")  # the sign of the army
    block.mark([(26 + x, -9 + y, ROOF) for x, y in circle(0, 0, 3.4, 10)], "flag")
    block.mark([(8, 22, ROOF), (22, 20, ROOF), (26, 31.5, ROOF), (8, 31.5, ROOF)], "camo")
    block.mark([(34, -35.5, ROOF), (43.7, -35.5, ROOF), (43.7, -22, ROOF), (38, -26, ROOF)], "camo")

    # Over the door: an awning, steps, sandbags on each side.
    model.box(-10, 10, 34, 41, 19.5, 21, "roof")
    model.box(-9, 9, 34, 39, SLAB, 2.6, "concrete_dark")
    for sign in (-1, 1):
        x0, x1 = sorted((sign * 13, sign * 27))
        bags = model.box(x0, x1, 40, 46.5, SLAB, 7, "sandbag", chamfer=1.6)
        for z in (3.1, 5):
            bags.line([(x0, 46.5, z), (x1, 46.5, z)], "sandbag_line", 0.5, facing=walls(x0, x1, 40, 46.5, SLAB, 7)["front"])
        lid = walls(x0 + 1.6, x1 - 1.6, 41.6, 44.9, SLAB, 7)["top"]
        for share in (0.25, 0.5, 0.75):
            bags.line([point_on(lid, share, 0), point_on(lid, share, 1)], "sandbag_line", 0.5, facing=lid)

    # The command room on the roof, glass all around.
    room = model.box(-40, 4, -30, 14, ROOF, TOWER, "concrete")
    side = walls(-40, 4, -30, 14, ROOF, TOWER)
    room.mark(inset(side["top"], 0.045, 0.045), "concrete_dark")
    for name, count in (("front", 6), ("back", 6), ("left", 6), ("right", 6)):
        band = inset(side[name], 0.05, 0.3, 0.05, 0.2)
        room.mark(band, "glass")
        for i in range(1, count):
            room.line([point_on(band, i / count, 0), point_on(band, i / count, 1)], "concrete", 0.7, facing=side[name])
        room.mark([point_on(band, 0.08, 0.1), point_on(band, 0.14, 0.1), point_on(band, 0.2, 0.9), point_on(band, 0.14, 0.9)],
                  "glass_glint", flat=True)
    room.mark([(-40, -30, TOWER), (-22, -30, TOWER), (-18, -20, TOWER), (-28, -14, TOWER), (-40, -18, TOWER)], "camo")

    # On the roofs: air units, a skylight, the mast and the dish.
    for x0, x1, y0, y1, tall in ((12, 23, -32, -21, 4.4), (27, 38, -32, -23, 3.6)):
        unit = model.box(x0, x1, y0, y1, ROOF, ROOF + tall, "metal", chamfer=0.6)
        unit.mark(inset(walls(x0, x1, y0, y1, ROOF, ROOF + tall)["top"], 0.2, 0.2), "grille")
    light = model.box(12, 40, 2, 16, ROOF, ROOF + 1.8, "concrete_dark")
    panes(light, walls(12, 40, 2, 16, ROOF, ROOF + 1.8)["top"], 4, 0.04, 0.96, 0.12, 0.88, gap=0.16)
    unit = model.box(-12, -1, 2, 10, TOWER, TOWER + 3.4, "metal", chamfer=0.6)
    unit.mark(inset(walls(-12, -1, 2, 10, TOWER, TOWER + 3.4)["top"], 0.2, 0.2), "grille")
    mast = model.rod((-34, -24, TOWER), (-34, -24, 74), 0.8, "frame", sides=6)
    for z in (60, 67):
        mast.line([(-37.5, -24, z), (-30.5, -24, z)], "frame", 0.6)
    model.drum(-34, -24, 74, 75.6, 1.3, "lamp_red", sides=6)
    model.rod((-13, -10, TOWER), (-13, -10, TOWER + 5.4), 0.9, "frame", sides=6)
    lean = math.radians(50)
    axis = (0.0, math.cos(lean), math.sin(lean))
    hub = (-13, -10, TOWER + 6.4)
    rim = tuple(hub[i] + 1.5 * axis[i] for i in range(3))
    dish = model.rod(hub, rim, 6.2, "metal", sides=12)
    for radius, colour, sides in ((4.6, "hub", 12), (1.2, "frame", 6)):
        dish.mark([(rim[0] + radius * math.cos(2 * math.pi * i / sides),
                    rim[1] - radius * math.sin(2 * math.pi * i / sides) * axis[2],
                    rim[2] + radius * math.sin(2 * math.pi * i / sides) * axis[1]) for i in range(sides)], colour)

    # Beside the door, the flag; behind, a generator and its fuel.
    pole = model.rod((47, 44, SLAB), (47, 44, 44), 0.7, "metal", sides=6)
    flag = model.box(35.6, 46.3, 43.7, 44.3, 35, 43, "flag")
    for y in (43.7, 44.3):
        flag.mark([(37.5, y, 37.8), (44.5, y, 37.8), (44.5, y, 40.2), (37.5, y, 40.2)], "marking")
    generator = model.box(-36, -22, -43.5, -38, SLAB, 9.5, "stow", chamfer=0.8)
    generator.mark(inset(walls(-36, -22, -43.5, -38, SLAB, 8.7)["back"], 0.12, 0.2), "grille")
    model.drum(-17, -41, SLAB, 8, 2.6, "lamp_red", sides=10, chamfer=0.5)
    model.drum(-11, -41, SLAB, 8, 2.6, "stow_dark", sides=10, chamfer=0.5)
    del pole, top
    return model


MODEL = headquarters()


def draw(palette, direction):
    return render(MODEL, palette, SIZE, ORIGIN, direction, pitch=PITCH)
