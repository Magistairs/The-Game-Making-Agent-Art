"""A vehicle factory, 176x176, seen from its four sides. Drawn with Pillow 13.0.0.

Row 0 faces east, row 1 south (the gate towards the player), row 2 west, row 3 north. Units are
pixels of the final image: x to the right, y forwards (the gate), z up; the middle of the slab is
the model's origin. A vehicle leaves by the gate, at the model point (-12, 30).

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/factory.png
"""
from turntable import Model, inset, point_on, render

SIZE = (176, 176)
ORIGIN = (88, 104)
PITCH = 55
VARIANTS = {"direction": [0, 90, 180, 270]}
FRAME_MS = 120

SLAB = 1.2  # the top of the concrete slab
EAVES, RIDGE = 27, 38  # the hall: the top of its walls, and the ridge of its roof
LEFT, RIGHT, BACK, FRONT = -44, 20, -36, 30  # the hall on the slab
MIDDLE = (LEFT + RIGHT) / 2
ANNEX = 17  # the roof of the workshop beside the hall


def walls(x0, x1, y0, y1, z0, z1):
    """The four walls and the top of a box, each from its bottom left corner as seen from outside."""
    return {"front": [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)],
            "back": [(x1, y0, z0), (x0, y0, z0), (x0, y0, z1), (x1, y0, z1)],
            "right": [(x1, y1, z0), (x1, y0, z0), (x1, y0, z1), (x1, y1, z1)],
            "left": [(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)],
            "top": [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]}


def factory():
    model = Model()
    slab = model.box(-50, 50, -42, 52, 0, SLAB, "concrete")
    ground = walls(-50, 50, -42, 52, 0, SLAB)["top"]
    slab.mark([(-27, 30, SLAB), (3, 30, SLAB), (3, 52, SLAB), (-27, 52, SLAB)], "asphalt")  # the way out
    for x in (-27, 3):
        for y in (33, 39, 45):
            slab.mark([(x - 1.4, y, SLAB), (x + 1.4, y, SLAB), (x + 1.4, y + 3.4, SLAB), (x - 1.4, y + 3.4, SLAB)],
                      "hazard", flat=True)
    slab.line([(20, 30, SLAB), (50, 30, SLAB)], "concrete_line", 0.5, facing=ground)

    # The hall: sand walls under a ridged sheet roof.
    hall = model.box(LEFT, RIGHT, BACK, FRONT, SLAB, EAVES, "hull")
    side = walls(LEFT, RIGHT, BACK, FRONT, SLAB, EAVES)
    for name in ("front", "back", "left", "right"):
        hall.mark(inset(side[name], 0, 0, 0, 0.86), "hull_dark")
    gate = inset(side["front"], 0.26, 0, 0.26, 0.24)
    hall.mark(gate, "door")
    for share in (0.2, 0.4, 0.6, 0.8):
        hall.line([point_on(gate, 0, share), point_on(gate, 1, share)], "grille", 0.5, facing=side["front"])
    hall.mark(inset(side["front"], 0.26, 0.76, 0.26, 0.14), "hazard")
    for share in (0.07, 0.8):
        hall.mark(inset(side["front"], share, 0.42, 1 - share - 0.13, 0.3), "glass")
    for share in (0.06, 0.3, 0.54, 0.78):
        hall.mark(inset(side["left"], share, 0.5, 1 - share - 0.16, 0.2), "glass")
        hall.mark(inset(side["back"], share, 0.5, 1 - share - 0.16, 0.2), "glass")
    hall.mark(inset(side["right"], 0.08, 0.66, 0.08, 0.1), "glass")  # over the workshop

    profile = [(RIGHT, EAVES), (MIDDLE, RIDGE), (LEFT, EAVES)]
    roof = model.rings([[(x, BACK, z) for x, z in profile], [(x, FRONT, z) for x, z in profile]], "roof")
    for j in (0, 1):
        (x0, z0), (x1, z1) = profile[j], profile[j + 1]
        pane = [(x0, BACK, z0), (x0, FRONT, z0), (x1, FRONT, z1), (x1, BACK, z1)]
        for share in (0.2, 0.4, 0.6, 0.8):
            roof.line([point_on(pane, share, 0), point_on(pane, share, 1)], "roof_line", 0.5, facing=pane)
        for share in (0.24, 0.64):  # skylights
            roof.mark(inset(pane, share, 0.3, 1 - share - 0.12, 0.3), "glass")
        share = 0.44 if j == 0 else 0.04
        roof.mark([point_on(pane, share, 0), point_on(pane, share + 0.2, 0), point_on(pane, share + 0.14, 0.8),
                   point_on(pane, share + 0.03, 0.6)], "camo")
    for y in (BACK, FRONT):
        roof.mark([(x, y, z) for x, z in profile], "hull")
    roof.mark([(MIDDLE - 3, FRONT, EAVES + 2), (MIDDLE + 3, FRONT, EAVES + 2), (MIDDLE + 3, FRONT, EAVES + 6),
               (MIDDLE - 3, FRONT, EAVES + 6)], "grille")

    # The workshop beside the hall, its roof units, the chimney behind it.
    shop = model.box(RIGHT, 46, -16, FRONT, SLAB, ANNEX, "concrete")
    side = walls(RIGHT, 46, -16, FRONT, SLAB, ANNEX)
    shop.mark(inset(side["top"], 0.06, 0.035), "concrete_dark")
    for name in ("front", "back", "right"):
        shop.mark(inset(side[name], 0, 0, 0, 0.82), "concrete_dark")
    shop.mark(inset(side["front"], 0.12, 0, 0.6, 0.3), "door")
    shop.mark(inset(side["front"], 0.52, 0.4, 0.12, 0.26), "glass")
    for share in (0.08, 0.4, 0.72):
        shop.mark(inset(side["right"], share, 0.4, 1 - share - 0.2, 0.26), "glass")
    unit = model.box(26, 40, 12, 24, ANNEX, ANNEX + 4.4, "metal", chamfer=0.6)
    unit.mark(inset(walls(26, 40, 12, 24, ANNEX, ANNEX + 4.4)["top"], 0.2, 0.2), "grille")
    pipe = model.rod((33, -10, ANNEX + 2), (33, 6, ANNEX + 2), 1.8, "metal", sides=8)
    del pipe
    model.drum(35, -29, SLAB, 30, 5, "concrete_dark", sides=12)
    model.drum(35, -29, 30, 34, 5, "lamp_red", sides=12)
    model.drum(35, -29, 34, 46, 5, "concrete_dark", sides=12)
    model.drum(35, -29, 46, 47, 3.6, "door", sides=12)

    # On the apron: crates, drums, a stack of tyres.
    crate = model.box(30, 39, 36, 44, SLAB, 8, "stow", chamfer=0.6)
    crate.line([(34.5, 36.6, 8), (34.5, 43.4, 8)], "stow_dark", 0.6, facing=walls(30.6, 38.4, 36.6, 43.4, SLAB, 8)["top"])
    model.box(40, 46, 38, 44, SLAB, 5.4, "wood")
    model.drum(-36, 37, SLAB, 8, 2.8, "stow_dark", sides=10, chamfer=0.5)
    model.drum(-42, 39, SLAB, 8, 2.8, "lamp_red", sides=10, chamfer=0.5)
    for z in (SLAB, SLAB + 2.6, SLAB + 5.2):
        model.drum(-38, 46, z, z + 2.6, 3.4, "tyre", sides=10, chamfer=0.8)
    return model


MODEL = factory()


def draw(palette, direction):
    return render(MODEL, palette, SIZE, ORIGIN, direction, pitch=PITCH)
