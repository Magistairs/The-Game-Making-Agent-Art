"""Cut explicit sheet regions, remove magenta, limit colours and place at native size.

Optional keys of a part: "specks" (N) drops the detached parts under N opaque pixels, "flatBottom"
(SHARE) drops the rows under the last one that covers that share of the width, "height" ([MIN, MAX])
checks the opaque height and "head" (ROWS) centres the subject by its first rows.

Exit codes: 0 written, 1 nothing written with a FAIL line per height outside its range,
2 usage error.
"""
import argparse
import json
import math
import sys

from PIL import Image

sys.dont_write_bytecode = True
from objects import connected_shapes
from pixel_grid import head_centre
from scale_guide import work_path
from sheet import cut_out


class Refused(Exception):
    pass


def check_keys(part):
    def whole(value):
        return type(value) is int and value >= 1

    for key in ("specks", "head"):
        if key in part and not whole(part[key]):
            raise ValueError(f"{key} must be an integer of 1 or more")
    if "height" in part:
        limits = part["height"]
        if not (isinstance(limits, list) and len(limits) == 2 and all(map(whole, limits))
                and limits[0] <= limits[1]):
            raise ValueError("height must be [MIN, MAX], integers with 1 <= MIN <= MAX")
    if "flatBottom" in part:
        share = part["flatBottom"]
        if type(share) not in (int, float) or not 0 < share <= 1:
            raise ValueError("flatBottom must be a number above 0 and at most 1")


def drop_specks(alpha, limit, origin, name):
    """Clears the detached parts under `limit` pixels, the largest one excepted."""
    shapes = connected_shapes(alpha)
    largest = max(shapes, key=lambda shape: shape.area)
    for shape in shapes:
        if shape is not largest and shape.area < limit:
            for y, start, end in shape.runs:
                alpha.paste(0, (start, y, end, y + 1))
            print(f"{name}: dropped a speck of {shape.area} pixels at "
                  f"({origin[0] + shape.box[0]}, {origin[1] + shape.box[1]}) in the sheet")


def flat_bottom(alpha, share):
    """The mask down to its last row that covers this share of its width."""
    pixels = alpha.load()
    for y in reversed(range(alpha.height)):
        if sum(pixels[x, y] > 0 for x in range(alpha.width)) / alpha.width >= share:
            return alpha.crop((0, 0, alpha.width, y + 1))
    raise ValueError(f"flatBottom: no row covers {share} of the width")


def cut(image, part, colours):
    check_keys(part)
    name = part.get("output")
    x, y, width, height = part["box"]
    if width <= 0 or height <= 0 or x < 0 or y < 0 or x + width > image.width or y + height > image.height:
        raise ValueError(f"crop outside sheet: {part['box']}")
    subject = cut_out(image.crop((x, y, x + width, y + height)))
    alpha = subject.getchannel("A").point(lambda value: 255 if value >= 128 else 0)
    box = alpha.getbbox()
    if not box:
        raise ValueError(f"empty crop: {part['box']}")
    if "specks" in part:
        drop_specks(alpha, part["specks"], (x, y), name)
        box = alpha.getbbox()
    alpha = alpha.crop(box)
    subject = subject.crop(box)
    if "flatBottom" in part:
        alpha = flat_bottom(alpha, part["flatBottom"])
        box = alpha.getbbox()
        alpha = alpha.crop(box)
        subject = subject.crop(box)
    # Pixel access with load(): Image.getdata is deprecated (removed in Pillow 14).
    source, mask = subject.load(), alpha.load()
    spots = [(x, y) for y in range(subject.height) for x in range(subject.width) if mask[x, y]]
    strip = Image.new("RGB", (len(spots), 1))
    strip.putdata([source[spot][:3] for spot in spots])
    limited = strip.quantize(colours, dither=Image.Dither.NONE).convert("RGB").load()
    subject.paste((0, 0, 0, 0), (0, 0, subject.width, subject.height))
    for index, spot in enumerate(spots):
        source[spot] = (*limited[index, 0], 255)
    if "height" in part and not part["height"][0] <= subject.height <= part["height"][1]:
        raise Refused(f"FAIL {name}: height {subject.height} pixels, expected "
                      f"{part['height'][0]} to {part['height'][1]}")
    canvas = Image.new("RGBA", tuple(part["size"]))
    if subject.width > canvas.width or subject.height > canvas.height:
        raise ValueError(f"subject {subject.size} does not fit {canvas.size} at native size")
    anchor = part.get("anchor", "bottom-centre")
    if anchor not in ("bottom-centre", "centre"):
        raise ValueError(f"unsupported anchor: {anchor}")
    top = canvas.height - subject.height
    if anchor == "centre":
        top //= 2
    left = (canvas.width - subject.width) // 2
    if "head" in part:
        left = math.floor(canvas.width / 2 - head_centre(subject, part["head"]))
        if left < 0 or left + subject.width > canvas.width:
            raise ValueError(f"{name}: centred by its head, the subject leaves the canvas {canvas.size}")
        off = abs(2 * left + subject.width - canvas.width) / 2 / canvas.width
        print(f"{name}: the middle of the box is {off:.1%} of the width off the middle of the canvas")
    canvas.paste(subject, (left, top))
    return canvas


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image")
    parser.add_argument("spec")
    args = parser.parse_args()
    try:
        spec = json.loads(work_path(args.spec).read_text(encoding="utf-8"))
        colours = spec.get("colours", 64)
        if not isinstance(colours, int) or not 1 <= colours <= 256:
            raise ValueError("colours must be an integer from 1 to 256")
        outputs, failures = [], []
        with Image.open(work_path(args.image)) as image:
            for part in spec["parts"]:
                path = work_path(part["output"])
                try:
                    outputs.append((path, cut(image, part, colours)))
                except Refused as refused:
                    failures.append(str(refused))
        if len({path for path, _ in outputs}) != len(outputs):
            raise ValueError("duplicate output paths")
        if failures:
            print("\n".join(failures))
            return 1
        for path, sprite in outputs:
            sprite.save(path, "PNG")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"{error}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
