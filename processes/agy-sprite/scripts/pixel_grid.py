"""Reads the pixel art of an agy image at its own grid: each drawn block becomes one pixel.

Usage: python pixel_grid.py <image> <output.png> <palette.json> --size WxH
                            (--block LOW-HIGH | --grid COLUMNSxROWS) [--columns N]
                            [--frames N [--frame-ms MS]] [--head ROWS]

agy answers with a large image in which one drawn pixel covers a block of image pixels. Nothing is
scaled or blurred here: each block gives the median colour of its middle, then takes the nearest
colour of the palette (its "#rrggbb" entries and opaque "#rrggbbaa" ones).

--block finds the grid lines, LOW to HIGH image pixels apart, for blocks that are not all the same
size (8-10 for agy's walk sheets). --grid is for even blocks: the number of drawn pixels of the
image, or of each frame's part of it. The subject is on a transparent or a flat magenta background.
--columns N keeps the first N drawn columns only, to leave out what stands on the right of the
subject, such as a character drawn for scale.
--frames N reads N frames side by side, in parts of equal width, and writes them as a strip. Each
subject stands on the bottom edge of its WxH frame, its middle in the middle; with --head, the
middle of its first ROWS rows, which the legs do not move. With --frames, the data to play the strip
goes next to it, in a .json of the same name: --frame-ms is the duration of a frame, and the
"groundPerFrame" of an earlier run is kept, as sheet.py does.

Exit codes:
  0  PNG written, and its .json with --frames
  1  nothing written, with one FAIL line: no regular grid, a drawing made of 2x2 blocks of equal
     colour (too coarse for the project's pixel size), no background, no subject, or a subject
     that crosses into the next frame, touches the cut of --columns or does not fit in its frame
  2  usage error: bad arguments, invalid palette, unreadable image or unwritable output
"""
import argparse
import math
import re
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageColor, ImageStat

from sheet import FRAME_MS, cut_out, earlier_ground, positive, strip, write_data

OPAQUE = 128  # median alpha from which a block is a pixel
# Both limits were measured on the images of examples/.
# Largest colour change inside the blocks, as a share of the change on the grid lines: 0.07 to 0.42
# for agy's pixel art on its grid, 0.9 and more for an image without a grid.
OFF_GRID = 0.5
# Share of the colour changes on every second line from which a drawing is made of 2x2 blocks: at
# most 0.57 for fine pixel art, 0.64 to 0.8 for agy's coarse drawings, whose blocks are not perfect.
COARSE = 0.6


class Refused(Exception):
    """The image cannot be read exactly: reported as one line with exit code 1."""


def colour_changes(image, axis):
    """How much the colour changes between each column (axis 0) or row (1) and the one before."""
    flat = Image.new("RGB", image.size, "#ff00ff")
    flat.paste(image, mask=image.getchannel("A"))
    if axis:
        flat = flat.transpose(Image.Transpose.TRANSPOSE)
    change = ImageChops.difference(flat, ImageChops.offset(flat, 1, 0)).convert("L")
    return [0.0] + [ImageStat.Stat(change.crop((x, 0, x + 1, change.height))).sum[0]
                    for x in range(1, change.width)]


def grid_lines(edge, low, high):
    """The positions, `low` to `high` image pixels apart, that cross the most colour changes.
    agy's blocks are not all the same size."""
    length = len(edge)
    if length <= high:
        raise Refused("grid: no regular grid, the image is smaller than one block")
    mean = sum(edge) / length
    best, before = [0.0] * length, [None] * length
    for x in range(low, length):
        before[x] = max(range(max(0, x - high), x - low + 1), key=best.__getitem__)
        best[x] = best[before[x]] + edge[x] - mean
    x = max(range(length - high, length), key=best.__getitem__)
    lines = []
    while x is not None:
        lines.append(x)
        x = before[x]
    return lines[::-1]


def off_grid(edge, lines):
    """The colour change in the middle half of the blocks, as a share of that on their lines."""
    on = sum(max(edge[math.floor(x)], edge[math.ceil(x)]) for x in lines[1:-1])
    inside = sum(max(edge[math.ceil((3 * a + b) / 4):math.floor((a + 3 * b) / 4) + 1])
                 for a, b in zip(lines, lines[1:]))
    return inside / on if on else math.inf


def read_blocks(image, block=None, grid=None):
    """One pixel per drawn block of an RGBA image: the median colour of its middle, away from the
    JPEG's soft edges. `block` is the (low, high) size of a block, or `grid` the (columns, rows)
    of even blocks."""
    axes = []
    for axis, name in enumerate(("columns", "rows")):
        edge = colour_changes(image, axis)
        if grid:
            lines = [len(edge) * i / grid[axis] for i in range(grid[axis] + 1)]
            if lines[1] < 2:
                raise Refused(f"grid: no regular grid, {grid[axis]} {name} in {len(edge)} image pixels")
        else:
            lines = grid_lines(edge, *block)
        share = off_grid(edge, lines)
        if share > OFF_GRID:
            raise Refused(f"grid: no regular grid in the {name}, the colour changes inside the blocks"
                          f" are {share:.0%} of those on the lines (limit {OFF_GRID:.0%})")
        axes.append(lines)
    columns, rows = axes
    result = Image.new("RGBA", (len(columns) - 1, len(rows) - 1))
    pixels = image.load()
    for y, (top, bottom) in enumerate(zip(rows, rows[1:])):
        for x, (left, right) in enumerate(zip(columns, columns[1:])):
            inset_x, inset_y = (right - left) / 4, (bottom - top) / 4
            box = [int(left + inset_x), int(top + inset_y), int(right - inset_x), int(bottom - inset_y)]
            box[2], box[3] = max(box[2], box[0] + 1), max(box[3], box[1] + 1)
            # A box has a few pixels: sorting them beats a histogram of 1024 bins.
            block_pixels = [pixels[i, j] for j in range(box[1], box[3]) for i in range(box[0], box[2])]
            red, green, blue, alpha = (sorted(band)[len(band) // 2] for band in zip(*block_pixels))
            if alpha >= OPAQUE:
                result.putpixel((x, y), (red, green, blue, 255))
    return result


def read_frames(sheet, count, block=None, grid=None):
    """The drawing of each of the `count` frames side by side in the sheet."""
    width = sheet.width // count
    alpha = sheet.getchannel("A").point(lambda a: 255 if a >= OPAQUE else 0)
    frames = []
    for i in range(count):
        if i and alpha.crop((width * i - 1, 0, width * i + 1, sheet.height)).getbbox():
            raise Refused(f"frames: a subject crosses from frame {i} into frame {i + 1}")
        frame = read_blocks(sheet.crop((width * i, 0, width * (i + 1), sheet.height)), block, grid)
        if not frame.getbbox():
            raise Refused(f"frames: no subject in frame {i + 1}")
        frames.append(frame)
    return frames


def with_colours(image, colours):
    """The image with the nearest of these RGB colours, the first one on a tie, in every pixel."""
    nearest = {}
    result = image.copy()
    for y in range(image.height):
        for x in range(image.width):
            *colour, alpha = image.getpixel((x, y))
            if alpha:
                key = tuple(colour)
                if key not in nearest:
                    nearest[key] = min(colours, key=lambda c: sum((a - b) ** 2 for a, b in zip(c, key)))
                result.putpixel((x, y), (*nearest[key], 255))
    return result


def every_second_line(image):
    """The share of the colour changes that a grid of 2x2 blocks explains: 1 for a drawing made
    of such blocks, about a half for one that uses every pixel."""
    shares = []
    for axis in (0, 1):
        size = image.size[axis]
        counts = [0, 0]
        for y in range(image.size[1 - axis]):
            line = [image.getpixel((y, x) if axis else (x, y)) for x in range(size)]
            for x in range(size + 1):
                before = line[x - 1] if x else (0, 0, 0, 0)
                counts[x % 2] += before != (line[x] if x < size else (0, 0, 0, 0))
        shares.append(max(counts) / sum(counts))
    return min(shares)


def stand(image, size, centre=None):
    """The subject on the bottom edge of an image of this size, `centre` (a column of the
    subject's image) or else the middle of its box in the middle."""
    left, top, right, bottom = image.getbbox()
    centre = (left + right) / 2 if centre is None else centre
    x, y = round(size[0] / 2 - centre) + left, size[1] - (bottom - top)
    if x < 0 or y < 0 or x + right - left > size[0]:
        raise Refused(f"size: the subject is {right - left}x{bottom - top} pixels and does not fit in "
                      f"{size[0]}x{size[1]}")
    canvas = Image.new("RGBA", size)
    canvas.paste(image.crop((left, top, right, bottom)), (x, y))
    return canvas


def head_centre(image, rows):
    """The middle column of the first rows of the subject."""
    top = image.getbbox()[1]
    left, _, right, _ = image.crop((0, top, image.width, top + rows)).getbbox()
    return (left + right) / 2


def first_columns(frame, count):
    """The first columns of a drawing, cut where nothing is drawn."""
    if frame.crop((count - 1, 0, count + 1, frame.height)).getbbox():
        raise Refused(f"columns: something is drawn on one side or the other of the cut after column {count}")
    kept = frame.crop((0, 0, count, frame.height))
    if not kept.getbbox():
        raise Refused(f"columns: no subject in the first {count} columns")
    return kept


def convert(image, colours, size, count=1, block=None, grid=None, head=None, columns=None):
    """The strip of the frames of an agy image, in these colours."""
    sheet = cut_out(image)
    if sheet.getchannel("A").getextrema()[0] == 255:
        raise Refused("background: no transparent or flat magenta background")
    frames = []
    for i, frame in enumerate(read_frames(sheet, count, block, grid), 1):
        if columns:
            frame = first_columns(frame, columns)
        frame = with_colours(frame, colours)
        share = every_second_line(frame)
        if share >= COARSE:
            raise Refused(f"coarse: frame {i} is drawn in 2x2 blocks of equal colour, twice too coarse "
                          f"({share:.0%} of its colour changes are on every second line)")
        frames.append(stand(frame, size, head and head_centre(frame, head)))
    return strip(frames)


def pair(separator):
    def parse(text):
        if not re.fullmatch(rf"[1-9][0-9]*{separator}[1-9][0-9]*", text):
            raise argparse.ArgumentTypeError(f"must be two whole numbers, as 8{separator}10")
        first, second = text.split(separator)
        return int(first), int(second)
    return parse


def block_range(text):
    low, high = pair("-")(text)
    if not 2 <= low <= high:
        raise argparse.ArgumentTypeError("LOW must be 2 or more, and HIGH at least LOW")
    return low, high


def palette_colours(path):
    sys.dont_write_bytecode = True  # the import below would otherwise write __pycache__
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "code-drawn" / "scripts"))
    import draw
    try:
        values = [ImageColor.getcolor(value, "RGBA") for value in draw.load_palette(path).values()]
    except draw.DrawError as error:
        print(error, file=sys.stderr)
        raise SystemExit(2) from None
    colours = [value[:3] for value in values if value[3] == 255]
    if not colours:
        print(f"{path}: no opaque colour", file=sys.stderr)
        raise SystemExit(2)
    return colours


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("image", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("palette", type=Path)
    parser.add_argument("--size", type=pair("x"), required=True, metavar="WxH",
                        help="size of one frame, in drawn pixels")
    blocks = parser.add_mutually_exclusive_group(required=True)
    blocks.add_argument("--block", type=block_range, metavar="LOW-HIGH",
                        help="size range of a drawn block, in image pixels")
    blocks.add_argument("--grid", type=pair("x"), metavar="COLUMNSxROWS",
                        help="drawn pixels of the image (of each frame's part), in even blocks")
    parser.add_argument("--columns", type=positive, metavar="N",
                        help="keep the first N drawn columns (of each frame's part)")
    parser.add_argument("--frames", type=positive, metavar="N",
                        help="frames side by side: also writes the strip's .json")
    parser.add_argument("--frame-ms", type=positive, metavar="MS",
                        help=f"duration of a frame in the .json ({FRAME_MS})")
    parser.add_argument("--head", type=positive, metavar="ROWS",
                        help="centre each frame on the first rows of its subject")
    arguments = parser.parse_args()
    if arguments.frame_ms and not arguments.frames:
        parser.error("--frame-ms needs --frames")
    colours = palette_colours(arguments.palette)
    try:
        with Image.open(arguments.image, formats=["PNG", "JPEG"]) as image:
            result = convert(image, colours, arguments.size, arguments.frames or 1, arguments.block,
                             arguments.grid, arguments.head, arguments.columns)
    except Refused as error:
        print(f"FAIL {error}")
        return 1
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as error:
        print(f"{arguments.image}: cannot read the image ({error})", file=sys.stderr)
        return 2
    try:
        result.save(arguments.output, "PNG")
        if arguments.frames:
            data = arguments.output.with_suffix(".json")
            write_data(data, arguments.output.name, arguments.frames, arguments.size,
                       arguments.frame_ms or FRAME_MS, earlier_ground(data))
    except OSError as error:
        print(f"{arguments.output}: cannot write ({error})", file=sys.stderr)
        return 2
    print(f"{arguments.output} ({result.width}x{result.height})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
