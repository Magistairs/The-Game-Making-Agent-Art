"""Cuts one image of a grid of materials into seamless ground tiles.

Usage: python tiles.py <sheet> <rows> <columns> <size> <folder> <name> [<name> ...]

One name per cell, left to right then top to bottom; the last cells may be left unnamed. Each
cell, trimmed of a margin, is squared, cross-faded so that it wraps, scaled to <size> x <size>
and written as <folder>/<name>.png, with a 3x3 repeat in <folder>/<name>.preview.png. A cell
whose square is smaller than 1.5 times <size> is not written. Exits 1 then, or when the seam
score of a tile is above 1.5: the colour jump across its edges over the jump between
neighbouring pixels inside it. Also exits 1 when the evenness of a tile is above 16: the
brightest minus the darkest mean luminance (0-255) of its 4 x 4 parts. Exits 2, with one line and
nothing written, when the sheet is missing or is not a PNG or JPEG image.

       python tiles.py check <tile.png> [<tile.png> ...] [--preview-folder <folder>]

Measures finished square PNG or JPEG tiles, whatever made them, against the same two limits,
without changing them; a tile under 2 pixels is not accepted. With a preview folder, writes the 3x3
repeat of each as <name>-3x3.png, a tile under 64 pixels enlarged with nearest-neighbour.
Exits 1 when a tile fails, 2 when one cannot be read or is not square.
"""
import argparse
import math
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

MARGIN = 0.05  # of the cell, cut from each side against cell borders
FADE = 0.25  # of the square, the band cross-faded with the opposite edge
MAX_SCORE = 1.5
MAX_UNEVEN = 16  # levels of 255; a starting value, to tune on real tiles
MIN_CROP = 1.5  # times the tile size: a smaller square of the sheet gives a blurry tile
PREVIEW_SIDE = 64  # a smaller tile is enlarged by a whole factor in its check preview


def jump(first, second):
    """Mean colour difference between two images of the same size, in levels."""
    means = ImageStat.Stat(ImageChops.difference(first, second)).mean
    return sum(means) / len(means)


def seam_score(image):
    """The worse of both directions. 1 means the seam looks like any other pixel step."""
    image = image.convert("RGB")
    scores = []
    for side in (image, image.transpose(Image.Transpose.TRANSPOSE)):
        width, height = side.size
        edge = jump(side.crop((width - 1, 0, width, height)), side.crop((0, 0, 1, height)))
        inner = jump(side.crop((1, 0, width, height)), side.crop((0, 0, width - 1, height)))
        scores.append(edge / max(inner, 1))  # under one level, a step cannot be seen
    return max(scores)


def evenness(tile):
    """The brightest minus the darkest mean luminance of a 4 x 4 grid, in levels. 0 is even."""
    grid = tile.convert("L").convert("F").resize((4, 4), Image.Resampling.BOX)
    darkest, brightest = grid.getextrema()
    return brightest - darkest


def fade_sides(square):
    """Folds the right band of the image onto its left one, so that the result wraps."""
    width, height = square.size
    band = max(2, round(width * FADE))
    ramp = Image.new("L", (band, 1))
    ramp.putdata([round(255 * x / (band - 1)) for x in range(band)])
    result = square.crop((0, 0, width - band, height))
    left = Image.composite(square.crop((0, 0, band, height)),
                           square.crop((width - band, 0, width, height)),
                           ramp.resize((band, height), Image.Resampling.NEAREST))
    result.paste(left, (0, 0))
    return result


def repeat(tile):
    """The tile three times in each direction."""
    width, height = tile.size
    repeated = Image.new("RGB", (3 * width, 3 * height))
    for x in range(3):
        for y in range(3):
            repeated.paste(tile, (x * width, y * height))
    return repeated


def crop_side(cell):
    """The side of the square cut from a cell, once the margin is off."""
    return round(min(cell.size) * (1 - 2 * MARGIN))


def seamless(cell, size):
    """A size x size tile that wraps, from one cell of the sheet."""
    width, height = cell.size
    side = crop_side(cell)
    left, top = (width - side) // 2, (height - side) // 2
    square = cell.crop((left, top, left + side, top + side))
    for _ in range(2):  # the sides, then top and bottom
        square = fade_sides(square).transpose(Image.Transpose.TRANSPOSE)
    # Scaled among its repeats, so that the filter reads across the edges as the game will.
    side = square.width
    return repeat(square).resize((size, size), Image.Resampling.LANCZOS,
                                 box=(side, side, 2 * side, 2 * side))


def main(sheet, rows, columns, size, folder, names):
    try:
        image = read_image(sheet, "RGB")
    except ValueError as error:
        print(f"tiles.py: error: {error}", file=sys.stderr)
        return 2
    Path(folder).mkdir(parents=True, exist_ok=True)
    failed = False
    for index, name in enumerate(names):
        row, column = divmod(index, columns)
        cell = image.crop((column * image.width // columns, row * image.height // rows,
                           (column + 1) * image.width // columns,
                           (row + 1) * image.height // rows))
        if crop_side(cell) < MIN_CROP * size:
            failed = True
            print(f"{name}: FAIL, crop of {crop_side(cell)} pixels, "
                  f"below the minimum of {math.ceil(MIN_CROP * size)}")
            continue
        tile = seamless(cell, size)
        tile.save(Path(folder) / f"{name}.png")
        repeat(tile).save(Path(folder) / f"{name}.preview.png")
        failed = report(name, tile) or failed
    return 1 if failed else 0


def report(name, tile):
    """Prints both measures of a tile; true when one is above its limit."""
    score, uneven = seam_score(tile), evenness(tile)
    print(f"{name}: seam score {score:.2f}, {verdict(score, MAX_SCORE)}; "
          f"evenness {uneven:.1f}, {verdict(uneven, MAX_UNEVEN)}")
    return score > MAX_SCORE or uneven > MAX_UNEVEN


def verdict(value, limit):
    return f"FAIL, above {limit}" if value > limit else "ok"


def read_image(path, mode):
    """The PNG or JPEG image of a file in this mode, or a ValueError that names the file."""
    try:
        with Image.open(path, formats=["PNG", "JPEG"]) as opened:
            return opened.convert(mode)
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        raise ValueError(f"not a readable image: {path!r}") from None


def square_tile(path, mode):
    """The tile of a file in this mode, or a ValueError that says why it cannot be used."""
    tile = read_image(path, mode)
    width, height = tile.size
    if width != height or width < 2:  # one pixel has no neighbour to compare with
        raise ValueError(f"not square, or under 2 pixels: {path!r} is {width}x{height}")
    return tile


def enlarge(image, side):
    """An image of tiles of this side, sharp and large enough to look at."""
    scale = math.ceil(PREVIEW_SIDE / side)  # 1 from PREVIEW_SIDE up
    return image.resize((image.width * scale, image.height * scale), Image.Resampling.NEAREST)


def check(arguments):
    parser = argparse.ArgumentParser(prog="tiles.py check")
    parser.add_argument("tiles", nargs="+", metavar="tile")
    parser.add_argument("--preview-folder", type=Path)
    options = parser.parse_args(arguments)
    loaded = []  # all of them first: a refused tile means nothing is printed or written
    for path in options.tiles:
        try:
            loaded.append((path, square_tile(path, "RGB")))
        except ValueError as error:
            parser.exit(2, f"{parser.prog}: error: {error}\n")
    if options.preview_folder:
        options.preview_folder.mkdir(parents=True, exist_ok=True)
    failed = False
    for path, tile in loaded:
        if options.preview_folder:
            preview = enlarge(repeat(tile), tile.width)
            preview.save(options.preview_folder / f"{Path(path).stem}-3x3.png")
        failed = report(path, tile) or failed
    return 1 if failed else 0


def plain_name(name):
    """True for a file name that cannot leave the output folder."""
    return name not in (".", "..") and "/" not in name and "\\" not in name


def positive(text):
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return value


if __name__ == "__main__":
    if sys.argv[1:2] == ["check"]:
        sys.exit(check(sys.argv[2:]))
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("sheet")
    parser.add_argument("rows", type=positive)
    parser.add_argument("columns", type=positive)
    parser.add_argument("size", type=positive, help="side of a tile, in pixels")
    parser.add_argument("folder")
    parser.add_argument("names", nargs="+")
    arguments = parser.parse_args()
    cells = arguments.rows * arguments.columns
    if len(arguments.names) > cells:
        parser.exit(2, f"{parser.prog}: error: {len(arguments.names)} names for {cells} cells\n")
    for name in arguments.names:
        if not plain_name(name):
            parser.exit(2, f"{parser.prog}: error: not a plain file name: {name!r}\n")
    sys.exit(main(**vars(arguments)))
