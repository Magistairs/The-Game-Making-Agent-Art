"""A sandbag wall, 64x64: three straight pieces and one corner. Drawn with Pillow 13.0.0.

Row 0 runs east-west, row 1 runs north-south, rows 2 and 3 are the two diagonals; row 4 is a
corner. A piece is 36 pixels long (26 on screen for the north-south one): lay them end to end,
the middle of a piece on the model's origin.

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/sandbags.png
"""
from turntable import Model, render

SIZE = (64, 64)
ORIGIN = (32, 36)
PITCH = 55
VARIANTS = {"piece": ["east", "south", "down", "up", "corner"]}
FRAME_MS = 120

BAG, DEEP, TALL = 9, 5.4, 3.4  # one bag


def course(model, x0, x1, y, z, shift):
    """One row of bags from x0 to x1, its joints shifted so that the rows overlap like bricks."""
    edges = [x0] + [x for x in (x0 + shift + BAG * i for i in range(8)) if x0 + 2 < x < x1 - 2] + [x1]
    for a, b in zip(edges, edges[1:]):
        model.box(a, b, y - DEEP / 2, y + DEEP / 2, z, z + TALL, "sandbag", chamfer=1.1)


def wall(corner):
    model = Model()
    if corner:
        for row in range(3):
            course(model, -18, DEEP / 2, 0, TALL * row, BAG / 2 if row % 2 else BAG)
            for a, b in ((DEEP / 2, 9.5), (9.5, 18)) if row % 2 else ((DEEP / 2, 5.5), (5.5, 13.5), (13.5, 18)):
                model.box(-DEEP / 2, DEEP / 2, a, b, TALL * row, TALL * (row + 1), "sandbag", chamfer=1.1)
        return model
    for row in range(3):
        course(model, -18, 18, 0, TALL * row, BAG / 2 if row % 2 else BAG)
    return model


MODELS = {"straight": wall(False), "corner": wall(True)}
TURN = {"east": 90, "south": 0, "down": 45, "up": 135, "corner": 90}


def draw(palette, piece):
    model = MODELS["corner" if piece == "corner" else "straight"]
    return render(model, palette, SIZE, ORIGIN, TURN[piece], pitch=PITCH)
