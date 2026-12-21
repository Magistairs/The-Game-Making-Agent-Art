"""Steadies a walk seen from the front or the back: one head in every frame and, if asked, one outline.

Usage: python steady.py <strip.png> <strip.json> <out.png> --head ROWS [--frame N]
                        [--outline <palette.json> <entry>] [--idle <idle.png>]

The strip and its data are those of sheet.py or pixel_grid.py, one row of frames. The head is the
first ROWS rows of the subject, which no arm or leg enters. The head of frame N (from 1, the
default) replaces that of every frame. It moves by whole pixels, with the upper body just below
it, so the walk keeps its vertical movement; the pixels below the head do not change.

--outline, for pixel art, draws one outline, 1 pixel thick, around each frame in the opaque colour
of this palette entry. The outline already there in this colour is removed first, up to 2 pixels
thick: lines between two parts of the drawing and shapes of 3x3 pixels or more stay. Soft edges
become hard ones.
--idle compares the width of the head of the idle image with that of the walk written. Nothing is
ever scaled. <out.png> may be <strip.png>, and the data stays valid for it.

Exit codes:
  0  PNG written
  1  PNG written, but the idle head differs by more than 1 pixel; or nothing written, with a FAIL
     line: an empty frame, nothing below the head, or a head that would leave its frame
  2  usage error: bad arguments, invalid data or palette, unreadable image or unwritable output
"""
import argparse
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # the imports below would otherwise write __pycache__

from PIL import Image, ImageChops, ImageStat

from sheet import positive, strip

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "setup" / "scripts"))
import check_asset  # also makes draw.py importable
from check_asset import UsageError
from check_frames import SIDES, groups, read_strip
from draw import DrawError, load_palette

IDLE_LIMIT = 1  # largest difference in pixels between the head of the idle image and the walk's
SHAPE = 3  # an area of the outline's colour this wide and high is a shape, not an outline


class Refused(Exception):
    """The strip cannot be steadied: reported as one line with exit code 1."""


def flat(image):
    """The image with its colours weighted by their alpha, so that hidden colours do not count."""
    canvas = Image.new("RGBA", image.size)
    canvas.paste(image, mask=image.getchannel("A"))
    return canvas


def body_shift(reference, frame, box, reach):
    """The (x, y) by which the part of the reference in this box is moved in the frame: the one
    that changes the fewest colours, then the smallest, up to `reach` pixels each way."""
    reference, frame = flat(reference).crop(box), flat(frame)
    left, top, right, bottom = box

    def difference(shift):
        x, y = shift
        moved = frame.crop((left + x, top + y, right + x, bottom + y))
        return (sum(ImageStat.Stat(ImageChops.difference(reference, moved)).sum),
                abs(x) + abs(y), y, x)

    steps = range(-reach, reach + 1)
    return min(((x, y) for y in steps for x in steps), key=difference)


def same_head(frames, rows, chosen):
    """The frames with the head of the chosen one, and the (x, y) by which it is moved in each."""
    boxes = [check_asset.opaque_mask(frame).getbbox() for frame in frames]
    if None in boxes:
        raise Refused(f"frames: no subject in frame {boxes.index(None) + 1}")
    reference = frames[chosen]
    width, height = reference.size
    _, top, _, bottom = boxes[chosen]
    neck = top + rows
    if neck >= bottom:
        raise Refused(f"head: nothing below the first {rows} rows of frame {chosen + 1}, "
                      f"{bottom - top} rows high")
    head = reference.crop((0, 0, width, neck))
    left, above, right, _ = head.getbbox()
    # The upper half of what is below the head: the legs move in a walk.
    body = (0, neck, width, neck + (bottom - neck + 1) // 2)
    steadied, shifts = [], []
    for i, frame in enumerate(frames):
        x, y = (0, 0) if i == chosen else body_shift(reference, frame, body, max(3, rows // 6))
        if left + x < 0 or right + x > width or above + y < 0:
            raise Refused(f"head: that of frame {chosen + 1} leaves frame {i + 1} when placed on its body")
        result = frame.copy()
        result.paste((0, 0, 0, 0), (0, 0, width, neck + y))
        result.paste(head, (x, y))
        steadied.append(result)
        shifts.append((x, y))
    return steadied, shifts


def around(cell):
    return [(cell[0] + x, cell[1] + y) for x, y in SIDES]


def between(cell, lines, fill):
    """Whether a line of the drawing, not its outline, goes through the cell: other colours at
    both ends of its run of `lines` cells, in its row or in its column. A run of SHAPE cells or
    more does not count: it goes along the outline, as beside a waist between two wider parts."""
    for step_x, step_y in ((1, 0), (0, 1)):
        ends, run = [], 1
        for sign in (-1, 1):
            x, y = cell[0] + sign * step_x, cell[1] + sign * step_y
            while (x, y) in lines:
                x, y, run = x + sign * step_x, y + sign * step_y, run + 1
            ends.append((x, y) in fill)
        if all(ends) and run < SHAPE:
            return True
    return False


def in_shape(cell, lines):
    """Whether the cell is in a square of SHAPE x SHAPE cells of `lines`."""
    size = range(SHAPE)
    return any(all((cell[0] - left + x, cell[1] - top + y) in lines for x in size for y in size)
               for left in size for top in size)


def outlined(frame, colour):
    """The frame with one outline of this RGB colour, 1 pixel thick, in place of its own."""
    cells = {(x, y) for y in range(frame.height) for x in range(frame.width)}
    edge = {cell for cell in cells if not cells.issuperset(around(cell))}
    opaque = check_asset.opaque_pixels(frame)
    lines = {cell for cell, value in opaque.items() if value == colour}
    fill = opaque.keys() - lines
    # What the outline goes around. On the edge of the frame it has no room outside: it goes inside.
    drawing = (fill - edge) | {
        cell for cell in lines if all(side in opaque for side in around(cell))
        and (between(cell, lines, fill) or in_shape(cell, lines))}
    outline = {side for cell in drawing for side in around(cell)} - drawing
    for group in groups(cells - drawing - outline, SIDES):
        if edge.isdisjoint(group) and opaque.keys() >= set(group):
            outline.update(group)  # enclosed by the drawing: clearing it would make a hole
    result = Image.new("RGBA", frame.size)
    for cell in drawing:
        result.putpixel(cell, frame.getpixel(cell))
    for cell in outline:
        result.putpixel(cell, (*colour, 255))
    return result


def head_width(image, rows):
    """The width of the first rows of the subject, None without a subject."""
    mask = check_asset.opaque_mask(image)
    box = mask.getbbox()
    if box is None:
        return None
    left, _, right, _ = mask.crop((0, box[1], image.width, box[1] + rows)).getbbox()
    return right - left


def outline_colour(path, entry):
    palette = load_palette(path)
    if entry not in palette:
        raise UsageError(f"{path}: no entry {entry!a}")
    if len(palette[entry]) == 9 and palette[entry][7:].lower() != "ff":
        raise UsageError(f"{path}: the entry {entry!a} is not opaque")
    return check_asset.rgb(palette[entry])


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("strip", metavar="strip.png", type=Path)
    parser.add_argument("data", metavar="strip.json", type=Path)
    parser.add_argument("output", metavar="out.png", type=Path)
    parser.add_argument("--head", type=positive, required=True, metavar="ROWS",
                        help="rows of the head, from the top of the subject")
    parser.add_argument("--frame", type=positive, default=1, metavar="N",
                        help="the frame whose head all the others take, from 1 (1)")
    parser.add_argument("--outline", nargs=2, metavar=("palette.json", "ENTRY"),
                        help="draw one outline in the colour of this palette entry")
    parser.add_argument("--idle", type=Path, metavar="idle.png",
                        help="compare the width of its head with the walk's")
    arguments = parser.parse_args()
    _, rows = read_strip(arguments.strip, arguments.data)
    if len(rows) != 1:
        raise UsageError(f"{arguments.data}: {len(rows)} rows of frames, expected one: a strip per direction")
    frames = rows[0][1]
    if arguments.frame > len(frames):
        raise UsageError(f"--frame {arguments.frame}: the strip has {len(frames)} frames")
    colour = outline_colour(*arguments.outline) if arguments.outline else None
    idle = None
    if arguments.idle:
        idle = head_width(check_asset.read_asset(arguments.idle).convert("RGBA"), arguments.head)
        if idle is None:
            raise UsageError(f"{arguments.idle}: no opaque pixel")
    try:
        frames, shifts = same_head(frames, arguments.head, arguments.frame - 1)
    except Refused as error:
        print(f"FAIL {error}")
        return 1
    if colour:
        frames = [outlined(frame, colour) for frame in frames]
    try:
        strip(frames).save(arguments.output, "PNG")
    except OSError as error:
        raise UsageError(f"{arguments.output}: cannot write ({error})") from None
    print(f"ok   head: that of frame {arguments.frame}, moved by (x, y) in each frame: {shifts}")
    if idle is None:
        return 0
    walk = head_width(frames[arguments.frame - 1], arguments.head)
    passed = abs(idle - walk) <= IDLE_LIMIT
    print(f"{'ok  ' if passed else 'FAIL'} idle: head {idle} pixels wide, {walk} in the walk "
          f"(limit {IDLE_LIMIT} pixel of difference)")
    return 0 if passed else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (UsageError, DrawError) as error:
        print(error, file=sys.stderr)
        sys.exit(2)
