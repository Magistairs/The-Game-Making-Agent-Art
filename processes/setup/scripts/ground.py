"""Measures the ground a walk covers per frame and writes it in the sheet's data file.

Usage: python ground.py <data.json> [--row AXIS=VALUE]

Reads the strip or sheet named by <data.json> and measures one side-view row of the walk: in the
foot band of frame 1, a contact frame (a walk starts on one), the feet are the runs of columns
that hold a pixel, in the bottom FEET of the tallest frame's height. The ground per frame is
2 x the distance between the middles of the outer two feet / the number of frames
(processes/code-drawn/motion-checklist.md). It is printed and written under
"groundPerFrame", rounded to 2 decimals, the other keys kept. A sheet of variants needs --row,
such as --row direction=right, to choose the row.

Exit codes:
  0  measured and written
  1  the feet cannot be told apart in frame 1 (front or back view, feet together): nothing is written
  2  usage error: bad arguments or files, no row or several rows chosen; nothing is written
"""
import argparse
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # the imports below would otherwise write __pycache__
sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_asset
import contract as style
from check_asset import UsageError

KEY = "groundPerFrame"
FEET = 0.1  # height of the foot band, as a part of the figure's height (sheet.py's FEET)


def feet_of(frame, band):
    """The (first, last) column of each foot in the foot band at the bottom of the frame's figure."""
    mask = check_asset.opaque_mask(frame)
    box = mask.getbbox()
    if box is None:
        return []
    columns = mask.crop((box[0], max(box[1], box[3] - band), box[2], box[3]))
    pixels = columns.load()
    feet = []
    for x in range(columns.width):
        if any(pixels[x, y] for y in range(columns.height)):
            if feet and feet[-1][1] == x - 1:
                feet[-1][1] = x
            else:
                feet.append([x, x])
    return [(first + box[0], last + box[0]) for first, last in feet]


def measure(frames):
    """The distance between the feet in the contact frame (the first: a walk starts on a contact),
    or None when its two feet cannot be told apart."""
    boxes = [box for box in (check_asset.opaque_mask(frame).getbbox() for frame in frames) if box]
    feet = feet_of(frames[0], max(1, round(max(box[3] - box[1] for box in boxes) * FEET)))
    if len(feet) < 2:
        return None
    return (feet[-1][0] + feet[-1][1] - feet[0][0] - feet[0][1]) / 2


def row_of(data, wanted):
    """The y of the chosen row of the sheet."""
    rows = data.get("rows")
    if rows is None:
        if wanted:
            raise UsageError("--row: this data file has no rows")
        return 0
    if not wanted:
        raise UsageError("this sheet has several rows: choose one with --row AXIS=VALUE")
    axis, _, value = wanted.partition("=")
    found = [row["y"] for row in rows
             if isinstance(row, dict) and isinstance(row.get("variant"), dict)
             and axis in row["variant"] and str(row["variant"][axis]) == value and value]
    if len(found) != 1:
        raise UsageError(f"--row {wanted}: {len(found)} rows match, expected 1")
    return found[0]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("data", type=Path)
    parser.add_argument("--row", help="AXIS=VALUE of the side-view row, for a sheet of variants")
    arguments = parser.parse_args(argv)
    try:
        data = check_asset.read_json(arguments.data, "the data file")
        if not isinstance(data, dict) or not isinstance(data.get("image"), str):
            raise UsageError(f"{arguments.data}: not a strip data file")
        image = check_asset.read_asset(arguments.data.parent / data["image"]).convert("RGBA")
        count, width, height = (data.get(key) for key in ("frames", "frameWidth", "frameHeight"))
        if not all(style.whole(value, 1) for value in (count, width, height)) or count < 2:
            raise UsageError(f"{arguments.data}: frames (2 or more), frameWidth and frameHeight must be whole numbers")
        top = row_of(data, arguments.row)
        if not (isinstance(top, int) and top >= 0 and image.width >= count * width
                and image.height >= top + height):
            raise UsageError(f"{arguments.data}: the frames do not fit in {data['image']}")
        frames = [image.crop((i * width, top, (i + 1) * width, top + height)) for i in range(count)]
        if all(check_asset.opaque_mask(frame).getbbox() is None for frame in frames):
            raise UsageError(f"{arguments.data}: no opaque pixel in the row")
        distance = measure(frames)
        if distance is None:
            print("cannot tell two feet apart in frame 1 (front or back view, or feet together): "
                  "measure a side view that starts on a contact; nothing written")
            return 1
        ground = round(2 * distance / count, 2)
        # Right after frameMs, where draw.py's data files have it after a redraw.
        ordered = {}
        for key, value in data.items():
            if key != KEY:
                ordered[key] = value
            if key == "frameMs":
                ordered[KEY] = ground
        ordered.setdefault(KEY, ground)
        data = ordered
        try:
            # "\n" on every system, so that the same inputs give the same bytes.
            arguments.data.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
        except OSError as error:
            raise UsageError(f"{arguments.data}: cannot write ({error.strerror or error})") from None
        print(f"feet {distance:g} px apart in a contact frame, {count} frames: "
              f"{KEY} {data[KEY]:g} px, written in {arguments.data}")
    except UsageError as error:
        print(error, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
