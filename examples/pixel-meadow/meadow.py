"""Mossmill: a herb gatherer on a meadow path, one 120x84 pixel-art scene. Drawn with Pillow 13.0.0.

Style: style.md. The ground is laid from 32x32 tiles in several variants, the path is cut into it,
then each thing (character, bush, stone, flowers) is drawn with its cast shadow, from back to front.

A part is a dict of its pixels, each with the direction (x, y) its surface faces, from -1 to 1. The
shade of a pixel comes from that direction and the light.

Re-run from this folder:
    python ../../processes/code-drawn/scripts/draw.py meadow.py palette.json meadow.png --preview meadow-preview.png --scale 5 --palette-only

Batch re-run, paths relative to examples/:
draw: palette=pixel-meadow/palette.json output=pixel-meadow/meadow.png preview=pixel-meadow/meadow-preview.png scale=5 palette-only
"""
import math
import random

from PIL import Image, ImageDraw
from draw_helpers import capsule, typed

WIDTH, HEIGHT = 120, 84
LIGHT = (-0.5, -0.62, 0.6)  # towards the light: the upper left, in front
CUTS = (0.2, 0.66, 0.93)  # the amounts of light where shades 3, 4 and 5 start; below, shade 2
SIDES = ((0, -1), (-1, 0), (1, 0), (0, 1))

# The ground. A digit of a detail is a shade; the base shade is 4 for grass and 3 for the path.
TILE = 32
CELL = 8  # one detail per cell of this side
TILE_VARIANTS = 4
# How the variants are laid on the scene: never the same one twice side by side.
TILE_MAP = ((0, 1, 2, 3), (2, 3, 0, 1), (1, 0, 3, 2))
BASE = {"grass": 4, "path": 3}
TILE_DETAILS = {
    "grass": (("5..5", "55.5", ".553", ".33."), (".5.", ".55", "553", "33."), ("5.", "55", "33"),
              (".33..", "33333", ".333."), ("333.", ".333"), ("..5", "5.5", "553", ".33")),
    "path": (("444.", ".4444"), (".22", "22."), ("44", "42"), (".444", "4444", ".44."), ("222",)),
}


def ball(cx, cy, rx, ry):
    return {(x, y): ((x - cx) / rx, (y - cy) / ry)
            for y in range(math.ceil(cy - ry), math.floor(cy + ry) + 1)
            for x in range(math.ceil(cx - rx), math.floor(cx + rx) + 1)
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1}


def shade(dx, dy):
    facing = math.sqrt(max(1 - dx * dx - dy * dy, 0))
    amount = dx * LIGHT[0] + dy * LIGHT[1] + facing * LIGHT[2]
    return 2 + sum(amount > cut for cut in CUTS)


class Thing:
    """The painted pixels of one thing: position -> (material, shade), or (colour, None)."""

    def __init__(self):
        self.pixels = {}

    def add(self, part, material, darker=0):
        """Shades a part over the others, with a dark line where it meets its own material."""
        for x, y in part:
            for i, j in SIDES:
                near = (x + i, y + j)
                if near not in part and near in self.pixels and self.pixels[near][1]:
                    under = self.pixels[near][0]
                    away = i > 0 or j > 0  # from the light
                    if under == material or away:
                        self.pixels[near] = (under, 1 if under == material and away else 2)
        for xy, facing in part.items():
            self.pixels[xy] = (material, max(shade(*facing) - darker, 2))

    def shift(self, pixels, steps):
        """Moves the pixels that are already painted along their shades."""
        for xy in pixels:
            material, old = self.pixels.get(xy, (None, None))
            if old:
                self.pixels[xy] = (material, min(max(old + steps, 1), 5))

    def stamp(self, rows, left, top):
        """Details typed over the parts; "." leaves what is under."""
        for y, row in enumerate(rows):
            for x, key in enumerate(row):
                if key != ".":
                    self.pixels[left + x, top + y] = DETAILS[key]

    def outlined(self):
        """With a line around it, in the dark shades of the material it borders: darker away
        from the light."""
        outline = {}
        for (x, y), (material, old) in self.pixels.items():
            for i, j in SIDES:
                near = (x + i, y + j)
                if near not in self.pixels and old:
                    step = 1 if i > 0 or j > 0 else 2
                    outline[near] = min(outline.get(near, (material, 5)), (material, step),
                                        key=lambda line: line[1])
        return {**outline, **self.pixels}


DETAILS = {"k": ("ink", None), "w": ("glint", None), "B": ("blush", None),
           "m": ("skin", 1), "b": ("leather", 2), "a": ("stone", 2),
           "G": ("straw", 1), "y": ("straw", 2), "g": ("straw", 4), "Y": ("straw", 5),
           "c": ("shirt", 2), "C": ("shirt", 5),
           "l": ("leaf", 2), "L": ("leaf", 4), "M": ("leaf", 5),
           "p": ("petal", 2), "P": ("petal", 4), "Q": ("petal", 5),
           "u": ("band", 2), "U": ("band", 4), "V": ("band", 5),
           "2": ("grass", 2), "4": ("grass", 4), "5": ("grass", 5),
           "e": ("path", 5), "d": ("path", 4), "f": ("path", 3), "n": ("path", 1)}


# The character: 37x59 pixels with her outline, her soles on row 57.
FACE = (
    "..hhhhhhhhhhhhhh..",
    ".hhhhhhhhhhhhhhhh.",
    ".hhhhhhhhhhhhhhhh.",
    ".hhhhhsssshhhhhhh.",
    ".hhhsssssssssshhh.",
    ".hhsssssssssssshh.",
    ".hhsssssssssssshh.",
    ".hhsssssssssssshh.",
    ".hhsssssssssssshh.",
    ".hhsssssssssssshh.",
    "..hssssssssssssh..",
    "..hssssssssssssh..",
    "....ssssssssss....",
    "......ssssss......",
)
TORSO = (
    "...jjjccccccjjj...",
    ".jjjjjccccccjjjjj.",
    "jjjjjjccccccjjjjjj",
    "jjjjjjccccccjjjjjj",
    ".jjjjjccccccjjjjj.",
    ".jjjjjccccccjjjjj.",
    ".jjjjjccccccjjjjj.",
    "..jjjjccccccjjjj..",
    "..jjjjccccccjjjj..",
    "..jjjjccccccjjjj..",
    "..jjjjccccccjjjj..",
    ".jjjjjccccccjjjjj.",
    ".jjjjjccccccjjjjj.",
    ".jjjj.cccccc.jjjj.",
    "......llllll......",
)
BOOT = (
    "..xxxxx.",
    ".xxxxxx.",
    "xxxxxxx.",
    "xxxxxxx.",
)
BAG = (
    "xxxxxxxxx",
    "xxxxxxxxx",
    "xxxxxxxxx",
    "xxxxxxxxx",
    "xxxxxxxxx",
    "xxxxxxxxx",
    "xxxxxxxxx",
    ".xxxxxxx.",
)


def gatherer():
    thing = Thing()
    for side in (-1, 1):
        x = 21.5 + side * 3.8
        thing.add(capsule((x - side * 0.4, 41), (x, 49), 3.6, 3.1), "trousers")
        thing.add(capsule((x, 51), (x, 53), 2.6, 2.6), "leather")
        boot = BOOT if side < 0 else tuple(row[::-1] for row in BOOT)
        thing.add(typed(boot, 14 if side < 0 else 22, 54, "x"), "leather")
        cuff = typed(("xxxxxxx", "xxxxxxx"), round(x - 3.4), 49, "x", 1, 0.3)
        thing.add(cuff, "trousers")
        thing.shift(cuff, 1)

    # The trunk: the shirt, then the open jacket over it.
    thing.add(typed(TORSO, 13, 26, "c", 0.8, 0.3), "shirt")
    thing.add(typed(TORSO, 13, 26, "l", 0.8, 0), "leather")
    thing.add(capsule((21.5, 24), (21.5, 26.4), 2.4, 1.8), "skin", 1)
    for columns in (slice(0, 9), slice(9, 18)):
        half = tuple("." * columns.start + row[columns] for row in TORSO)
        thing.add(typed(half, 13, 26, "j", 0.75, 0.35), "jacket")
    strap = capsule((15.5, 27), (29, 39), 0.9, 0.9)
    thing.add({xy: (0, 0) for xy in strap if xy in thing.pixels}, "leather")

    # The right arm (for the viewer), a hand on the bag.
    thing.add(typed(BAG, 26, 38, "x", 0.6, 0.7), "leather")
    thing.stamp(("b.......b", ".bbbbbbb.", "...gy....", "...yG...."), 26, 40)
    thing.add(capsule((31.2, 38), (31, 39), 1.9, 1.9), "skin")
    thing.add(capsule((31.3, 33.5), (31.2, 35.6), 2.3, 2.2), "jacket")
    thing.add(capsule((28.8, 28.8), (31.3, 33.5), 2.4, 2.2), "jacket")

    # The other arm holds flowers out.
    thing.stamp(("l.l.l", ".lLl.", "..Ll."), 5, 27)
    thing.add(capsule((7.4, 31.6), (7.4, 31.6), 2, 2), "skin")
    thing.add(capsule((11.4, 34), (9, 33), 2.3, 2), "jacket")
    thing.add(capsule((14.2, 28.8), (11.4, 34), 2.4, 2.2), "jacket")
    for left, top, flower in ((2, 23, PINK), (8, 23, BLUE), (5, 20, DAISY), (5, 25, PINK)):
        thing.stamp(flower, left, top)

    # The head.
    thing.add(typed(FACE, 13, 13, "hs"), "hair")
    thing.add(typed(FACE, 13, 13, "s", 0.7, 0.75), "skin")
    thing.shift([(x, y) for x in range(13, 31) for y in range(13, 18)], -1)  # under the brim
    thing.stamp(("wk....wk", "kk....kk", "kk....kk"), 18, 19)
    thing.stamp(("BB........BB", "BB..m..m..BB", ".....mm....."), 16, 22)
    # The braid, over the shoulder.
    for cx, cy, radius in ((28.3, 25.5, 2.4), (28, 28.6, 2.4), (27.6, 31.6, 2.2)):
        thing.add(ball(cx, cy, radius, 2.2), "hair")
    thing.stamp(("VUu",), 26, 34)
    thing.add(ball(27.3, 36, 1.7, 1.8), "hair")

    # The hat.
    brim = ball(21.5, 11.5, 15.5, 4.9)
    thing.add({xy: (dx * 0.7, dy * 0.6) for xy, (dx, dy) in brim.items()}, "straw")
    woven = [xy for xy, (dx, dy) in brim.items() if 0.5 < dx * dx + dy * dy < 0.72]
    thing.shift([(x, y) for x, y in woven if x % 5 < 3], -1)  # the plaits
    crown = {(x, y): facing for (x, y), facing in ball(21.5, 7.5, 8.2, 7).items()
             if y <= crown_foot(x)}
    thing.add(crown, "straw")
    thing.add({xy: (facing[0], 0) for xy, facing in crown.items()
               if xy[1] > crown_foot(xy[0]) - 3}, "band")
    return thing


def crown_foot(x):
    """The lowest row of the crown, curved as the brim is."""
    return 9 + 2 * math.sqrt(max(1 - ((x - 21.5) / 8.5) ** 2, 0))


# Flowers, seen from above.
DAISY = (".CC.", "CggC", "cgyc", ".cc.")
PINK = (".QP.", "QggP", "PgyP", ".pp.")
BLUE = (".VU", "VgU", "Uu.")

# Leaves: steps from the shade under them.
LEAVES = ((".++", "+++", "+--", "-.."), ("++.", "+++", "--+", "..-"), (".+.", "+++", "++-", ".--"),
          ("++", "+-", "-."))


def bush(cx, base, rx, ry, seed, blossoms=0):
    """A dome of leaves: the light of the dome, then leaves one step lighter or darker."""
    rng = random.Random(seed)
    cy = base - ry
    dome = set(ball(cx, cy, rx * 0.85, ry * 0.88))
    for i in range(11):
        angle = math.tau * i / 11 + rng.uniform(-0.15, 0.15)
        radius = rng.uniform(0.24, 0.34)
        dome.update(ball(cx + math.cos(angle) * rx * 0.72, cy + math.sin(angle) * ry * 0.72,
                         rx * radius, ry * radius))
    thing = Thing()
    thing.add({(x, y): ((x - cx) / rx * 0.85, (y - cy) / ry * 0.85) for x, y in dome}, "leaf")
    for top in range(math.floor(base - 2 * ry), math.ceil(base), 4):
        for left in range(math.floor(cx - rx), math.ceil(cx + rx), 4):
            x, y = left + rng.randrange(4), top + rng.randrange(4)
            leaf = rng.choice(LEAVES)
            for key, steps in (("+", 1), ("-", -1)):
                thing.shift([(x + i, y + j) for j, row in enumerate(leaf)
                             for i, cell in enumerate(row) if cell == key], steps)
    for i in range(blossoms):  # along a spiral, so that they spread evenly
        angle, far = 2.4 * i, 0.8 * math.sqrt((i + 0.5) / blossoms)
        thing.stamp(("QP", "Pp"), round(cx + math.cos(angle) * rx * far),
                    round(cy + math.sin(angle) * ry * far))
    return thing


def stone(cx, base, rx, ry, *details):
    """A block with three flat sides: the top, the front and the side in shadow."""
    def facet(dx, dy):
        if dy < -0.15 - dx * 0.25:
            return (-0.2, -0.45)
        return (-0.3, 0.35) if dx < 0.25 - dy * 0.2 else (0.6, 0.4)

    thing = Thing()
    thing.add({(x, y): facet(dx, dy) for (x, y), (dx, dy) in ball(cx, base - ry * 0.7, rx, ry).items()
               if y <= base}, "stone")
    # The edge that faces the light.
    thing.shift([(x, y) for x, y in thing.pixels
                 if x < cx + rx * 0.3 and (x, y - 1) not in thing.pixels], 1)
    for rows, left, top in details:
        thing.stamp(rows, left, top)
    return thing


def typed_thing(*stamps):
    thing = Thing()
    for rows, left, top in stamps:
        thing.stamp(rows, left, top)
    return thing


TALL_GRASS = (
    "5...5...",
    "45..5..5",
    ".45.45.5",
    ".245425.",
    "..24422.",
    "...222..",
)
BLADES = (("5..5.", "45.45", ".424.", "..2.."), (".5..", ".45.5", "5425.", ".22.."))
SPRIG = (".2..2", "..22.", ".52..")  # the stem and leaves under a flower
PEBBLE = ("de.", "fdn", ".nn")
MOSS = ("..MM..", ".MLMLM", "MLlLl.", ".l..l.")
CRACK = ("a..", ".a.", ".aa", "..a")


def tile(material, variant):
    """The shades of one ground tile. No detail touches its border: any variant goes next to any."""
    rng = random.Random(f"{material} {variant}")
    shades = {(x, y): BASE[material] for x in range(TILE) for y in range(TILE)}
    for top in range(0, TILE, CELL):
        for left in range(0, TILE, CELL):
            detail = rng.choice(TILE_DETAILS[material])
            x = rng.randrange(max(left, 1), min(left + CELL, TILE - max(map(len, detail))))
            y = rng.randrange(max(top, 1), min(top + CELL, TILE - len(detail)))
            for j, row in enumerate(detail):
                for i, key in enumerate(row):
                    if key != ".":
                        shades[x + i, y + j] = int(key)
    return shades


def path_sides():
    """The first and last column of the path on each row, with uneven edges."""
    rng = random.Random(7)
    edges, sides = [0, 0], []
    for y in range(HEIGHT):
        for side in (0, 1):
            if rng.random() < 0.55:
                edges[side] = rng.randint(-1, 2)
        middle = 90 - 0.47 * y + 4 * math.sin(y / 12)
        sides.append((round(middle - 13 + edges[0]), round(middle + 13 + edges[1])))
    return sides


def ground():
    """position -> (material, shade) of the meadow and its path."""
    tiles = {(material, variant): tile(material, variant)
             for material in BASE for variant in range(TILE_VARIANTS)}
    sides = path_sides()
    pixels = {}
    for y in range(HEIGHT):
        first, last = sides[y]
        for x in range(WIDTH):
            variant = TILE_MAP[y // TILE][x // TILE]
            material = "path" if first <= x <= last else "grass"
            step = tiles[material, variant][x % TILE, y % TILE]
            if material == "path":  # sunk into the grass: one bank in shadow, the other lit
                step = 1 if x == first else 2 if x <= first + 2 else 4 if x >= last - 1 else step
            elif x == last + 1 or x == first - 1:
                step = 5 if x < first else 2
            pixels[x, y] = (material, step)
    return pixels


def flowers(*places):
    """Flowers with a sprig of leaves under each."""
    return typed_thing(*((SPRIG, left, top + 3) for _, left, top in places), *places)


def verge():
    """Blades of grass that lean over both sides of the path."""
    rng = random.Random(5)
    stamps = []
    for side in (0, 1):
        y = 2
        while y < HEIGHT:
            stamps.append((rng.choice(BLADES), path_sides()[y][side] - 2, y - 2))
            y += rng.randint(5, 12)
    return typed_thing(*stamps)


def scene_things():
    """(thing, left, top, row of its foot), from back to front."""
    return (
        (verge(), 0, 0, None),
        (typed_thing((PEBBLE, 83, 12), (PEBBLE, 92, 5), (PEBBLE, 76, 33), (PEBBLE, 45, 78),
                     (PEBBLE, 63, 76), (PEBBLE, 79, 38)), 0, 0, None),
        (bush(0, 0, 18, 13, 3, blossoms=14), 108, 28, 0),
        (bush(0, 0, 18, 15, 11), 14, 38, 0),
        (flowers((BLUE, 0, 2), (BLUE, 6, 5), (BLUE, 9, -1)), 95, 36, None),
        (stone(0, 0, 9, 8, (MOSS, -7, -11), (CRACK, 0, -6)), 104, 63, 0),
        (stone(0, 0, 5, 4), 94, 67, 0),
        (typed_thing((TALL_GRASS, 0, 0)), 109, 60, None),
        (gatherer(), 36, 15, 57),
        (flowers((DAISY, 0, 0), (DAISY, 7, 5), (DAISY, -6, 5)), 12, 53, None),
        (typed_thing((TALL_GRASS, 0, 0)), 24, 46, None),
        (flowers((PINK, 0, 0), (PINK, 8, 2), (BLUE, 3, 5)), 92, 72, None),
        (stone(0, 0, 4, 3), 27, 76, 0),
        (typed_thing((TALL_GRASS, 0, 0)), 18, 72, None),
        (typed_thing((TALL_GRASS, 0, 0)), 74, 75, None),
    )


def draw(palette):
    pixels = ground()
    things = scene_things()
    shadow = set()  # slanted, away from the light; the feet of a thing touch it
    for thing, left, top, foot in things:
        if foot is not None:
            shadow |= {(left + round(x + (foot - y) * 0.3), top + round(foot - (foot - y) * 0.2))
                       for x, y in thing.pixels}
    for xy in shadow & pixels.keys():
        material, step = pixels[xy]
        pixels[xy] = (material, max(step - (2 if material == "grass" else 1), 1))
    for thing, left, top, foot in things:
        painted = thing.pixels if foot is None else thing.outlined()
        pixels.update({(left + x, top + y): colour for (x, y), colour in painted.items()})

    image = Image.new("RGBA", (WIDTH, HEIGHT))
    pen = ImageDraw.Draw(image)
    for xy, (material, step) in pixels.items():
        pen.point(xy, fill=palette[f"{material}-{step}" if step else material])
    return image
