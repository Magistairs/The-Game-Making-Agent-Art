"""Cuts a sheet of several different objects into one transparent PNG each, all at one scale.

Usage: python objects.py <sheet> <output folder> --names NAME [NAME ...]
                         [--height NAME=PIXELS | --canvas COLUMNSxROWS] [--contract C]

The sheet is on a transparent or a flat magenta background. The objects are found from the empty
space between them and named in reading order: rows from top to bottom, then left to right. A small
part close to a larger one (a flag, smoke) belongs to the nearest object, as does a speck anywhere.
Each <name>.png holds its object only, with sheet.MARGIN empty pixels on every side: still.py and
pixel_grid.py need some background around the subject.

Nothing is scaled by default. --height gives the height of one named object and scales all of them
by the same ratio. It is refused for a --contract with pixelArt.
For pixel art, --canvas is the size of the whole sheet in drawn pixels: the line of each object then
ends with the --grid that pixel_grid.py needs to read it.

Exit codes:
  0  one PNG written per name
  1  nothing written, with one FAIL line: another number of objects than names, or an object that
     touches the edge of the sheet
  2  usage error: bad arguments, invalid contract, --height for pixel art, unreadable image or
     unwritable output
"""
import argparse
import math
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # the imports below would otherwise write __pycache__

from PIL import Image, ImageChops, ImageDraw

from pixel_grid import pair
from sheet import EDGE, MARGIN, grow, positive, read_cut_out, solid

NEAR = 0.03  # gap under which a small part belongs to its neighbour, as a part of the sheet's longer side
SMALL = 0.2  # area under which a part is small, as a part of the largest one near it
SPECK = 0.0001  # area under which a part is never an object, as a part of the sheet
RUN = re.compile(rb"\xff+")


class Shape:
    """Solid pixels of the sheet, as (y, start, end) runs."""
    def __init__(self, runs):
        self.runs = runs
        self.area = sum(end - start for _, start, end in runs)
        self.box = (min(start for _, start, _ in runs), min(y for y, _, _ in runs),
                    max(end for _, _, end in runs), max(y for y, _, _ in runs) + 1)


def connected_shapes(mask):
    """One Shape per group of solid pixels that touch, diagonals included."""
    data, width = mask.tobytes(), mask.width
    runs, parents = [], []

    def root(i):
        while parents[i] != i:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i

    above = []
    for y in range(mask.height):
        line = []
        for match in RUN.finditer(data, y * width, (y + 1) * width):
            start, end = match.start() - y * width, match.end() - y * width
            line.append(len(runs))
            parents.append(len(runs))
            runs.append((y, start, end))
            for i in above:
                if runs[i][1] <= end and start <= runs[i][2]:
                    parents[root(i)] = root(line[-1])
        above = line
    shapes = {}
    for i, run in enumerate(runs):
        shapes.setdefault(root(i), []).append(run)
    return [Shape(found) for found in shapes.values()]


def gap(a, b, limit):
    """The empty pixels between two shapes, or `limit` when there are as many or more."""
    (left, top, right, bottom), (left_b, top_b, right_b, bottom_b) = a.box, b.box
    if math.hypot(max(left - right_b, left_b - right, 0), max(top - bottom_b, top_b - bottom, 0)) >= limit:
        return limit
    for y, start, end in a.runs:
        for y_b, start_b, end_b in b.runs:
            rows = max(abs(y - y_b) - 1, 0)
            if rows < limit:
                limit = min(limit, math.hypot(max(start - end_b, start_b - end, 0), rows))
    return limit


def groups(items, linked):
    """The items in lists, where each one is linked to another of its list."""
    result = []
    for item in items:
        apart, joined = [], [item]
        for group in result:
            if any(linked(item, other) for other in group):
                joined += group
            else:
                apart.append(group)
        result = apart + [joined]
    return result


def same_row(a, b):
    """Whether the two shapes share more than half the height of the lower one."""
    (_, top, _, bottom), (_, top_b, _, bottom_b) = a.box, b.box
    return min(bottom, bottom_b) - max(top, top_b) > min(bottom - top, bottom_b - top_b) / 2


def find_objects(mask):
    """One Shape per object, its detached parts included, in reading order."""
    shapes = connected_shapes(mask)
    speck, near = SPECK * mask.width * mask.height, NEAR * max(mask.size)
    parts = [shape for shape in shapes if shape.area < speck]
    cores = []
    for group in groups([shape for shape in shapes if shape.area >= speck],
                        lambda a, b: gap(a, b, near) < near):
        small = SMALL * max(shape.area for shape in group)
        for shape in group:
            (parts if shape.area < small else cores).append(shape)
    if not cores:
        return []
    runs = [list(core.runs) for core in cores]
    for part in parts:
        nearest, distance = 0, math.inf
        for i, core in enumerate(cores):
            found = gap(part, core, distance)
            if found < distance:
                nearest, distance = i, found
        runs[nearest] += part.runs
    rows = groups([Shape(found) for found in runs], same_row)
    rows.sort(key=lambda row: min(shape.box[1] for shape in row))
    return [shape for row in rows for shape in sorted(row, key=lambda shape: shape.box[0])]


def cut(image, mask, shape):
    """The part of the image in the shape's box, without what belongs to the other objects."""
    left, top, right, bottom = shape.box
    own = Image.new("L", (right - left, bottom - top))
    pen = ImageDraw.Draw(own)
    for y, start, end in shape.runs:
        pen.line((start - left, y - top, end - 1 - left, y - top), fill=255)
    # Grown, to take the faint edge of the others too.
    others = grow(ImageChops.subtract(mask.crop(shape.box), own), EDGE)
    piece = image.crop(shape.box)
    piece.paste((0, 0, 0, 0), mask=ImageChops.subtract(others, own))
    return piece


def with_margin(piece):
    canvas = Image.new("RGBA", (piece.width + 2 * MARGIN, piece.height + 2 * MARGIN))
    canvas.paste(piece, (MARGIN, MARGIN))
    return canvas


def is_pixel_art(path):
    """The contract's pixelArt. An invalid contract prints one line on stderr and exits 2."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "setup" / "scripts"))
    import check_asset
    try:
        return check_asset.read_contract(path)[0]["pixelArt"]
    except check_asset.UsageError as error:
        print(error, file=sys.stderr)
        raise SystemExit(2) from None


def named_height(text):
    name, _, height = text.rpartition("=")
    return name, positive(height)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("sheet", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--names", nargs="+", required=True, metavar="NAME",
                        help="names of the objects, row by row from the top, from left to right")
    scale = parser.add_mutually_exclusive_group()  # a scaled object has no grid left
    scale.add_argument("--height", type=named_height, metavar="NAME=PIXELS",
                       help="height of one object; the others are scaled by the same ratio")
    scale.add_argument("--canvas", type=pair("x"), metavar="COLUMNSxROWS",
                       help="drawn pixels of the whole sheet: prints the --grid of each object")
    parser.add_argument("--contract", type=Path, help="style contract: --height is refused for pixel art")
    arguments = parser.parse_args()
    names = arguments.names
    for name in names:
        if not name or "/" in name or "\\" in name:
            parser.error(f"not a plain file name: {name!r}")
    if len({name.casefold() for name in names}) != len(names):  # one file on Windows
        parser.error("two objects have the same name")
    if arguments.height and arguments.height[0] not in names:
        parser.error(f"--height: {arguments.height[0]!r} is not one of --names")
    if arguments.contract and is_pixel_art(arguments.contract) and arguments.height:
        print("--height: pixel art is never scaled, cut without it and read each object with pixel_grid.py",
              file=sys.stderr)
        return 2
    image = read_cut_out(arguments.sheet)
    mask = solid(image)
    shapes = find_objects(mask)
    problems = [] if len(shapes) == len(names) else [f"asked {len(names)}"]
    for i, shape in enumerate(shapes, 1):
        left, top, right, bottom = shape.box
        if not left or not top or right == image.width or bottom == image.height:
            problems.append(f"object {i} touches the edge of the sheet")
    if problems:
        print(f"FAIL objects: found {len(shapes)}, {', '.join(problems)}")
        return 1
    pieces = {name: cut(image, mask, shape) for name, shape in zip(names, shapes)}
    if arguments.height:
        name, height = arguments.height
        ratio = height / pieces[name].height
        pieces = {name: piece.resize((max(1, round(piece.width * ratio)), max(1, round(piece.height * ratio))),
                                     Image.Resampling.LANCZOS) for name, piece in pieces.items()}
    try:
        arguments.folder.mkdir(parents=True, exist_ok=True)
        for (name, piece), shape in zip(pieces.items(), shapes):
            output = arguments.folder / f"{name}.png"
            with_margin(piece).save(output)
            grid = ""
            if arguments.canvas:
                columns, rows = (max(1, round(length * drawn / whole)) for length, drawn, whole
                                 in zip(piece.size, arguments.canvas, image.size))
                grid = f" --grid {columns}x{rows}"
            print(f"{output} (object {piece.width}x{piece.height}, at {shape.box[0]},{shape.box[1]}"
                  f" on the sheet){grid}")
    except OSError as error:
        print(f"{arguments.folder}: cannot write ({error})", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
