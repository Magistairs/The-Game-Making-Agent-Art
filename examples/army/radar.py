"""A radar station without its dish, 128x128, seen from its four sides. Drawn with Pillow 13.0.0.

The dish is another sheet, radar_dish.py, drawn over this one at the same place: it turns around
the model's origin, the middle of the pedestal. Units are pixels of the final image: x to the
right, y forwards (the door), z up.

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/radar.png
"""
from turntable import Model, circle, inset, point_on, render

SIZE = (128, 128)
ORIGIN = (64, 80)
PITCH = 55
VARIANTS = {"direction": [0, 90, 180, 270]}
FRAME_MS = 120

SLAB = 1.2
ROOF = 17  # the roof of the control room
TOP = 23  # the top of the pedestal, where the dish's mast sits


def walls(x0, x1, y0, y1, z0, z1):
    """The four walls and the top of a box, each from its bottom left corner as seen from outside."""
    return {"front": [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)],
            "back": [(x1, y0, z0), (x0, y0, z0), (x0, y0, z1), (x1, y0, z1)],
            "right": [(x1, y1, z0), (x1, y0, z0), (x1, y0, z1), (x1, y1, z1)],
            "left": [(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)],
            "top": [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]}


def radar():
    model = Model()
    model.box(-28, 28, -26, 30, 0, SLAB, "concrete")
    room = model.box(-20, 20, -20, 20, SLAB, ROOF, "concrete")
    side = walls(-20, 20, -20, 20, SLAB, ROOF)
    room.mark(inset(side["top"], 0.05, 0.05), "concrete_dark")
    for name in ("front", "back", "left", "right"):
        room.mark(inset(side[name], 0, 0, 0, 0.84), "concrete_dark")
    room.mark(inset(side["front"], 0.39, 0, 0.39, 0.3), "door")
    for share in (0.1, 0.7):
        room.mark(inset(side["front"], share, 0.4, 1 - share - 0.2, 0.26), "glass")
    for name in ("left", "right"):
        for share in (0.12, 0.42, 0.72):
            room.mark(inset(side[name], share, 0.4, 1 - share - 0.16, 0.26), "glass")
    room.mark(inset(side["back"], 0.14, 0.2, 0.5, 0.3), "grille")
    room.mark([point_on(side["top"], 0.05, 0.05), point_on(side["top"], 0.4, 0.05), point_on(side["top"], 0.3, 0.3),
               point_on(side["top"], 0.05, 0.36)], "camo")
    model.drum(0, 0, ROOF, TOP, 8, "metal", sides=12, chamfer=1.2).mark(
        [(x, y, TOP) for x, y in circle(0, 0, 4.6, 10)], "frame")
    unit = model.box(9, 17, -17, -10, ROOF, ROOF + 3.6, "metal", chamfer=0.6)
    unit.mark(inset(walls(9, 17, -17, -10, ROOF, ROOF + 3.6)["top"], 0.2, 0.2), "grille")
    model.rod((-15, 14, ROOF), (-15, 14, ROOF + 14), 0.7, "frame", sides=6)  # an aerial
    model.drum(-15, 14, ROOF + 14, ROOF + 15.4, 1.2, "lamp_red", sides=6)
    # A generator and a cable drum on the slab.
    generator = model.box(-27, -21.5, -12, 2, SLAB, 8.4, "stow", chamfer=0.8)
    generator.mark(inset(walls(-27, -21.5, -12, 2, SLAB, 7.6)["left"], 0.14, 0.2), "grille")
    model.drum(24, 24, SLAB, 6.4, 2.6, "wood", sides=10)
    return model


MODEL = radar()


def draw(palette, direction):
    return render(MODEL, palette, SIZE, ORIGIN, direction, pitch=PITCH)
