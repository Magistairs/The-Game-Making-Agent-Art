"""Helpers for drawing scripts: masks for smooth art, sets of pixels for pixel art.

A module for drawing scripts, not a command: a script run by draw.py or redraw.py imports it.

    from draw_helpers import outline, part, shade

mask and band are for smooth art (../SKILL.md, Techniques), the others for pixel art, whose guide
is ../pixel-art.md. A "part" is a set of (x, y) pixels. `pen` is an ImageDraw, and the shades of a
material are the palette entries <material>-1 (darkest) to <material>-N. The light has no default:
it comes from the project's style document.

Committed drawing scripts import these functions: a change of the pixels they give changes the
assets of the projects that use them.
"""
import math
import random

from PIL import Image, ImageChops, ImageDraw


def mask(size, shape, box, **options):
    """The ImageDraw method `shape` filled with 255 on an "L" image of its own."""
    image = Image.new("L", size)
    getattr(ImageDraw.Draw(image), shape)(box, fill=255, **options)
    return image


def band(part, offset):
    """What a mask does not share with its copy moved by offset pixels, right and down."""
    moved = Image.new("L", part.size)
    moved.paste(part, (offset, offset))  # not ImageChops.offset, which wraps around
    return ImageChops.subtract(part, moved)


def stamp(pen, grid, left, top, colours):
    """Draws a typed grid, one character per pixel; "." leaves what is under."""
    for y, row in enumerate(grid):
        for x, key in enumerate(row):
            if key != ".":
                pen.point((left + x, top + y), fill=colours[key])


def part(size, shape, box, **options):
    """The pixels of the ImageDraw method `shape` on an image of this size."""
    image = Image.new("1", size)  # a "1" image is never anti-aliased
    getattr(ImageDraw.Draw(image), shape)(box, fill=1, **options)
    pixels = image.load()
    return {(x, y) for x in range(size[0]) for y in range(size[1]) if pixels[x, y]}


def rim(pixels, dx, dy):
    """The pixels whose neighbour (dx, dy) away is outside the part."""
    return {(x, y) for x, y in pixels if (x + dx, y + dy) not in pixels}


def shade(pen, palette, pixels, material, middle, depth, light):
    """Paints a part in shade `middle`, its rim towards the light one step lighter and a band
    `depth` pixels wide away from it one step darker. light: (-1, -1) is the upper left."""
    for step, band_pixels in ((middle, pixels), (middle + 1, rim(pixels, *light)),
                              (middle - 1, rim(pixels, -light[0] * depth, -light[1] * depth))):
        for xy in band_pixels:
            pen.point(xy, fill=palette[f"{material}-{step}"])


def ball(pixels):
    """{pixel: (dx, dy)}: where the surface faces, from -1 to 1, (0, 0) towards the viewer."""
    xs, ys = zip(*pixels)
    left, right, top, bottom = min(xs), max(xs), min(ys), max(ys)
    return {(x, y): ((2 * x - left - right) / (right - left + 1),
                     (2 * y - top - bottom) / (bottom - top + 1)) for x, y in pixels}


def capsule(start, end, first, last):
    """A limb from start to end, its radius going from first to last."""
    (ax, ay), (bx, by) = start, end
    length = (bx - ax) ** 2 + (by - ay) ** 2 or 1
    reach = math.ceil(max(first, last))
    part = {}
    for y in range(math.floor(min(ay, by)) - reach, math.ceil(max(ay, by)) + reach + 1):
        for x in range(math.floor(min(ax, bx)) - reach, math.ceil(max(ax, bx)) + reach + 1):
            along = min(max(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / length, 0), 1)
            radius = first + (last - first) * along
            dx = (x - ax - (bx - ax) * along) / radius
            dy = (y - ay - (by - ay) * along) / radius
            if dx * dx + dy * dy <= 1:
                part[x, y] = (dx, dy)
    return part


def typed(rows, left, top, keys, curve_x=1.0, curve_y=1.0):
    """The pixels of a typed grid that hold one of the keys.

    The curves go from 1, rounded like a ball, to 0, flat, across and down the part.
    """
    cells = [(x, y) for y, row in enumerate(rows) for x, key in enumerate(row) if key in keys]
    xs, ys = zip(*cells)
    middle_x, middle_y = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    radius_x, radius_y = (max(xs) - min(xs) + 1) / 2, (max(ys) - min(ys) + 1) / 2
    return {(left + x, top + y): ((x - middle_x) / radius_x * curve_x,
                                  (y - middle_y) / radius_y * curve_y) for x, y in cells}


def mirror(faces, width):
    """The result of ball() mirrored in an image of this width: the directions turn too."""
    return {(width - 1 - x, y): (-dx, dy) for (x, y), (dx, dy) in faces.items()}


def shade_round(pen, palette, faces, material, light, cuts):
    """Paints the result of ball(), each pixel by how much its surface faces the light.

    light is (x, y, towards the viewer), of length 1. cuts are the amounts of light, rising, where
    shades 3, 4... start; below the first one it is shade 2 (shade 1 is left to the outline).
    """
    for xy, (dx, dy) in faces.items():
        viewer = math.sqrt(max(1 - dx * dx - dy * dy, 0))
        amount = dx * light[0] + dy * light[1] + viewer * light[2]
        pen.point(xy, fill=palette[f"{material}-{2 + sum(amount > cut for cut in cuts)}"])


def lone(image):
    """The (x, y) of the visible pixels with no neighbour of their colour, even diagonal."""
    pixels, (width, height) = image.load(), image.size
    return [(x, y) for x in range(width) for y in range(height) if pixels[x, y][3] and not any(
        pixels[i, j] == pixels[x, y] and (i, j) != (x, y)
        for i in range(max(x - 1, 0), min(x + 2, width))
        for j in range(max(y - 1, 0), min(y + 2, height)))]


def outline(pixels, light=None):
    """The pixels around a part, outside it: all round or, with the light of shade(), only on the
    side away from it."""
    around = {(x + i, y + j) for x, y in pixels
              for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))} - pixels
    if light:
        around = {(x, y) for x, y in around
                  if (x + light[0], y) in pixels or (x, y + light[1]) in pixels}
    return around


def ground(palette, material, middle, details, size, cell, seed):
    """A square ground tile whose details wrap around its edges.

    details is a list of clusters of (dx, dy, shade): one is put at a random place in each cell.
    size is a multiple of cell.
    """
    rng = random.Random(seed)
    image = Image.new("RGBA", (size, size), palette[f"{material}-{middle}"])
    pen = ImageDraw.Draw(image)
    for top in range(0, size, cell):
        for left in range(0, size, cell):
            x, y = left + rng.randrange(cell), top + rng.randrange(cell)
            for dx, dy, step in rng.choice(details):
                pen.point(((x + dx) % size, (y + dy) % size), fill=palette[f"{material}-{step}"])
    return image
