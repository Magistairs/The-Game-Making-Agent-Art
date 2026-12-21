"""Makes a breathing loop from one still character, with no new drawing.

Usage: python breathe.py <still.png> <strip.png> --head N --chest N [--depth N]

The still is a transparent PNG at its size in the game. --head and --chest are rows of that image
counted from its top: the head is the first N rows, the chest goes from there to row N. --depth is
the number of pixels they sink (1). The strip has 4 frames of the still's size, with its data in
<strip>.json: the still, the head down, the head and the chest down, the head back up. The chest
comes back up as the loop restarts. The data also holds a "recipe" (the still's path relative to it,
and the head, chest and depth values), so that redraw.py can make the loop again from a redrawn or
recoloured still.

The head sinks over the chest, and the chest behind what is below it, which never moves. When the
head is up and the chest down, the last row of the head is repeated between them. Every pixel is
copied from the still, so no colour or alpha value appears.

Exit codes:
  0  strip and data written
  2  usage error: bad arguments, rows outside the subject or in the wrong order, a depth larger
     than the chest, a still and a strip on different Windows drives, unreadable image or
     unwritable output; nothing is written
"""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # the imports below would otherwise write __pycache__

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_asset  # also makes draw.py importable
from asset_data import Parser
from check_asset import UsageError
from draw import paste_sheet, write_outputs

FRAME_MS = 320
POSES = ((0, 0), (1, 0), (1, 1), (0, 1))  # whether the head and the chest are down


def clear_pixel(still):
    """A fully transparent pixel of the still, to fill what the head leaves above it."""
    clear = [pixel for _, pixel in still.getcolors(still.width * still.height) if pixel[3] == 0]
    if not clear:
        raise UsageError("the image has no transparent background: cut the character out first")
    return min(clear)


def check_rows(still, head, chest, depth):
    _, top, _, bottom = still.getchannel("A").getbbox() or (0, 0, 0, 0)
    if not top < head < chest < bottom:
        raise UsageError(f"--head {head} --chest {chest}: expected {top} < head < chest < {bottom}, "
                         f"the rows of the character")
    if not 1 <= depth <= chest - head:
        raise UsageError(f"--depth {depth}: expected 1 to {chest - head}, the rows of the chest")


def pose(still, head, chest, head_down, chest_down, clear):
    """The still with its head and its chest this many pixels lower."""
    frame = still.copy()
    source, target = still.load(), frame.load()
    for y in range(chest):
        for x in range(still.width):
            found = []
            if y < head + max(head_down, chest_down):
                row = min(y - head_down, head - 1)
                found.append(source[x, row] if row >= 0 else clear)
            if y >= head + chest_down:
                found.append(source[x, y - chest_down])
            # Where both are, the more opaque one: a soft edge of the head opens no hole. max()
            # keeps the first of two equal ones, the head.
            target[x, y] = max(found, key=lambda pixel: pixel[3])
    return frame


def frames_of(still, head, chest, depth):
    """The 4 frames of the loop of this RGBA still, or a UsageError."""
    clear = clear_pixel(still)
    check_rows(still, head, chest, depth)
    return [pose(still, head, chest, head_down * depth, chest_down * depth, clear)
            for head_down, chest_down in POSES]


def recipe_of(still_path, strip_path, head, chest, depth):
    """The "recipe" of the strip's data: the still's path relative to that file, and the rows."""
    try:
        relative = os.path.relpath(still_path, strip_path.parent)
    except ValueError:  # another drive on Windows
        raise UsageError(f"{still_path}: on another drive than {strip_path}, "
                         f"no relative path for the recipe") from None
    return {"still": Path(relative).as_posix(), "head": head, "chest": chest, "depth": depth}


def main():
    parser = Parser(description=__doc__.splitlines()[0])
    parser.add_argument("still", type=Path)
    parser.add_argument("strip", type=Path)
    parser.add_argument("--head", type=int, required=True, help="rows from the top to the end of the head")
    parser.add_argument("--chest", type=int, required=True, help="rows from the top to the end of the chest")
    parser.add_argument("--depth", type=int, default=1, help="pixels the head and the chest sink (1)")
    arguments = parser.parse_args()
    head, chest, depth = arguments.head, arguments.chest, arguments.depth
    if arguments.strip.resolve() == arguments.still.resolve():
        raise UsageError(f"{arguments.strip}: the strip would replace the still image")
    recipe = recipe_of(arguments.still, arguments.strip, head, chest, depth)
    still = check_asset.read_asset(arguments.still).convert("RGBA")
    rows = [(None, frames_of(still, head, chest, depth))]
    try:
        write_outputs(paste_sheet(rows), rows, FRAME_MS, {}, arguments.strip,
                      preview=None, scale=1, gif=False, ground=None, recipe=recipe)
    except OSError as error:
        raise UsageError(f"{arguments.strip}: cannot write ({error})") from None


if __name__ == "__main__":
    try:
        main()
    except UsageError as error:
        print(error, file=sys.stderr)
        sys.exit(2)
