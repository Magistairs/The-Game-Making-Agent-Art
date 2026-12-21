"""Checks one PNG asset against a style contract (docs/style-contract.md).

Usage: python check_asset.py <contract.json> <asset.png> --kind <name>

Reads the contract, its palette and the asset; writes nothing. When <asset>.json holds "frames",
the PNG is an animation sheet: its frames are checked, each check named with its row and frame.

A sheet whose data file holds "groundPerFrame" that ground.py would measure differently on the
image gets one "warn" line, which changes neither the checks nor the exit code.

Exit codes:
  0  no check failed: one "ok" or "fail" line per check, or "skip" when the check needs a
     field the contract leaves undecided
  1  at least one check failed
  2  usage error: bad arguments, invalid contract, unknown kind or unreadable file
"""
import argparse
import json
import math
import statistics
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True  # the imports below would otherwise write __pycache__

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import contract as style  # also makes draw.py importable
import draw
from draw import load_palette

# Lowest alpha of a pixel that counts as part of the subject.
OPAQUE_ALPHA = 128
# bottom-centre: largest number of empty rows under the subject. Pixel art is drawn at its
# grid size, so one image pixel is one grid pixel.
BOTTOM_GAP = 1
# Largest distance between the middle of the opaque box and that of the image, as a share of
# the width (horizontally) or of the height (vertically).
OFF_CENTRE = 0.10
# Lowest contrast with the ground: the mean colour difference (CIE76 delta E, in CIELAB) between
# the edge pixels of the subject, those that touch what is around it, and the ground colour.
MIN_CONTRAST = 20
# Largest RGB (Euclidean) distance at which a pixel still has a given colour.
COLOUR_DISTANCE = 32
# Lowest share of the silhouette edge pixels that have the outline colour.
MIN_OUTLINE_SHARE = 0.5
# Largest gap, in pixels, between the measured outline width and outline.width.
WIDTH_TOLERANCE = 0.5
# The checks of a frame of an animation sheet that apply to every frame, not the first of a row.
SHEET_CHECKS = ("size", "alpha", "margin")
GROUND_KEY = "groundPerFrame"  # written by ground.py in a walk sheet's data file


class UsageError(Exception):
    """Reported as one line with exit code 2."""


def read_json(path, what):
    """The JSON of a file."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:  # ValueError: invalid JSON or not UTF-8
        if isinstance(error, ValueError):
            raise UsageError(f"{path}: invalid JSON ({error})") from None
        raise UsageError(f"{path}: cannot read {what} ({error.strerror or error})") from None


def rgb(value):
    return tuple(bytes.fromhex(value[1:7]))


def linear(colour):
    """The linear RGB of an sRGB colour, each channel from 0 to 1."""
    return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
            for c in (channel / 255 for channel in colour)]


def luminance(colour):
    """Relative luminance of an sRGB colour, as WCAG 2 defines it."""
    r, g, b = linear(colour)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(first, second):
    darker, lighter = sorted((luminance(first), luminance(second)))
    return (lighter + 0.05) / (darker + 0.05)


def lab(colour):
    """The CIELAB (L, a, b) of an sRGB colour, under the D65 white."""
    r, g, b = linear(colour)
    xyz = ((0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047,
           0.2126 * r + 0.7152 * g + 0.0722 * b,
           (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883)
    x, y, z = (t ** (1 / 3) if t > 216 / 24389 else (24389 / 27 * t + 16) / 116 for t in xyz)
    return 116 * y - 16, 500 * (x - y), 200 * (y - z)


def edge_contrast(edge, ground):
    """The mean CIE76 colour difference between the edge colours of a subject and the ground:
    lightness and hue both count."""
    ground = lab(ground)
    return sum(math.dist(lab(colour), ground) * count
               for colour, count in Counter(edge).items()) / len(edge)


def contrast_detail(difference, ground):
    """The detail of a contrast line, for a ground such as "the ground"."""
    return f"{difference:.1f} delta E between its edge and {ground} (at least {MIN_CONTRAST})"


def share_near(colours, targets):
    """The share of the colours that are within COLOUR_DISTANCE of one of the targets."""
    near = sum(any(math.dist(colour, target) <= COLOUR_DISTANCE for target in targets)
               for colour in colours)
    return near / len(colours)


def opaque_pixels(image):
    """{position: RGB} of the pixels of the subject of an RGBA image."""
    pixels = image.load()
    opaque = {}
    for y in range(image.height):
        for x in range(image.width):
            *colour, alpha = pixels[x, y]
            if alpha >= OPAQUE_ALPHA:
                opaque[x, y] = tuple(colour)
    return opaque


def opaque_mask(image):
    """The "L" mask of the same pixels, 255 where opaque."""
    return image.getchannel("A").point(lambda alpha: 255 if alpha >= OPAQUE_ALPHA else 0)


def opaque_box(opaque):
    """(left, top, right, bottom) around the opaque pixels, of which there is at least one."""
    xs, ys = [x for x, _ in opaque], [y for _, y in opaque]
    return min(xs), min(ys), max(xs) + 1, max(ys) + 1


def palette_share(opaque, palette):
    """The share of the opaque pixels that have a colour of the palette."""
    return share_near(opaque.values(), {rgb(value) for value in palette.values()}) if opaque else 0


def edge_colours(opaque):
    """The colours of the silhouette edge pixels: those with a side that is not opaque."""
    return [value for (x, y), value in opaque.items()
            if any(side not in opaque for side in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)))]


def outline_share(opaque, colour):
    """The share of the silhouette edge pixels that have this "#rrggbb" colour."""
    edge = edge_colours(opaque)
    return share_near(edge, [rgb(colour)]) if edge else 0


def outline_width(opaque, colour):
    """The usual width, in pixels, of the outline of this "#rrggbb" colour, or None.

    From each edge pixel with exactly one side that is not opaque (a corner has two and would
    run along the outline), the run of pixels with the outline colour going away from that side.
    The width is the median run."""
    target = rgb(colour)

    def has_colour(position):
        return position in opaque and math.dist(opaque[position], target) <= COLOUR_DISTANCE

    runs = []
    for (x, y) in opaque:
        open_sides = [(dx, dy) for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))
                      if (x + dx, y + dy) not in opaque]
        if len(open_sides) != 1 or not has_colour((x, y)):
            continue
        dx, dy = -open_sides[0][0], -open_sides[0][1]
        run = 1
        while has_colour((x + dx * run, y + dy * run)):
            run += 1
        runs.append(run)
    return statistics.median(runs) if runs else None


def width_detail(measured, expected):
    """The detail of an outline width: "1 pixel wide, the contract asks for 3"."""
    return f"{measured:g} pixel{'' if measured == 1 else 's'} wide, the contract asks for {expected}"


def check(contract, palette, kind_name, image):
    """One (passed, check name, detail) per check that applies to this contract and kind.

    passed is None for a check skipped because it needs an undecided field."""
    kind = contract["kinds"][kind_name]
    image = image.convert("RGBA")
    width, height = image.size
    opaque = opaque_pixels(image)
    partial = sum(image.getchannel("A").histogram()[1:255])
    anchor = kind["anchor"]
    results = []

    def report(passed, name, detail):
        results.append((passed, name, detail))

    def skip(name, field):
        report(None, name, f"{field} is undecided")

    if kind["size"] is None:
        skip("size", style.kind_field(kind_name, "size"))
    else:
        expected = tuple(kind["size"])
        report(image.size == expected, "size",
               f"{width}x{height}, expected {expected[0]}x{expected[1]}")
    if contract["pixelArt"] is None:
        skip("alpha", "pixelArt")
    elif contract["pixelArt"]:
        report(not partial, "alpha", f"{partial} partly transparent pixels")

    # An empty image fails whatever the anchor is.
    if opaque and anchor is None:
        skip("anchor", style.kind_field(kind_name, "anchor"))
    elif opaque:
        left, top, right, bottom = opaque_box(opaque)
        off_x = abs(left + right - width) / 2 / width
        detail = f"{anchor}, {off_x:.1%} off centre horizontally"
        if anchor == "bottom-centre":
            placed = height - bottom <= BOTTOM_GAP
            detail += f", {height - bottom} empty rows below"
        else:
            off_y = abs(top + bottom - height) / 2 / height
            placed = off_y <= OFF_CENTRE
            detail += f", {off_y:.1%} vertically"
        report(placed and off_x <= OFF_CENTRE, "anchor", detail)
    else:
        report(False, "anchor", "no opaque pixel")

    ground_tile = kind.get("groundTile", False)
    if ground_tile:
        # A tile repeats: its edge is no silhouette and its colour is the ground's.
        clear = width * height - image.getchannel("A").histogram()[255]
        report(not clear, "opaque", f"{clear} pixels not fully opaque")
        for name in ("margin", "contrast", "outline"):
            report(True, name, "does not apply to a ground tile (skipped)")
        report(True, "palette share",
               f"{palette_share(opaque, palette):.1%} of the opaque pixels (report only)")
        return results

    # Whether the kind is a ground tile decides which of the checks below apply.
    tile_field = style.kind_field(kind_name, "groundTile") if ground_tile is None else None
    if tile_field:
        skip("opaque", tile_field)

    if anchor != "centre" and (tile_field or anchor is None):
        skip("margin", tile_field or style.kind_field(kind_name, "anchor"))
    elif anchor == "bottom-centre":
        joins = kind.get("joins", [])
        edges = {"left": lambda x, y: x == 0, "right": lambda x, y: x == width - 1,
                 "top": lambda x, y: y == 0}
        checked = [edge for edge in edges if edge not in joins]
        cut = sum(any(edges[edge](x, y) for edge in checked) for x, y in opaque)
        detail = f"{cut} opaque pixels on the {', '.join(checked)} edge" if checked else "no edge checked"
        if joins:
            detail += f" ({', '.join(joins)} joined: skipped)"
        report(not cut, "margin", detail)

    if tile_field:
        skip("contrast", tile_field)
    elif not opaque:
        report(False, "contrast", "no opaque pixel")
    elif kind.get("ground") is None and contract["ground"] is None:
        skip("contrast", "ground")
    else:
        ground = kind.get("ground") or contract["ground"]
        difference = edge_contrast(edge_colours(opaque), rgb(palette[ground]))
        report(difference >= MIN_CONTRAST, "contrast",
               contrast_detail(difference, f"its ground {ground}" if kind.get("ground")
                               else "the ground"))

    share = palette_share(opaque, palette)
    report(True, "palette share", f"{share:.1%} of the opaque pixels (report only)")

    outline = contract["outline"]
    if outline is None:
        skip("outline", "outline")
    elif outline["colour"] is not None and tile_field:
        skip("outline", tile_field)
    elif outline["colour"] is not None:
        share = outline_share(opaque, palette[outline["colour"]])
        detail = f"{share:.1%} of the edge pixels (at least {MIN_OUTLINE_SHARE:.0%})"
        measured = outline_width(opaque, palette[outline["colour"]]) if outline["width"] else None
        if measured is None:
            report(share >= MIN_OUTLINE_SHARE, "outline", detail)
        else:
            report(share >= MIN_OUTLINE_SHARE and abs(measured - outline["width"]) <= WIDTH_TOLERANCE,
                   "outline", f"{detail}, {width_detail(measured, outline['width'])}")
    return results


def read_sheet(path):
    """The (variant or None, frames) of each row of an animation sheet, or None for a still.

    A PNG is a sheet when its <asset>.json holds "frames", as scene.py and asset_data.py read it.
    """
    data_path = path.with_suffix(".json")
    if not data_path.exists():
        return None
    data = read_json(data_path, "the frame data")
    if not isinstance(data, dict) or "frames" not in data:
        return None
    import check_frames  # here: it imports this module
    try:
        return check_frames.read_strip(path, data_path)[1]
    except Exception as error:
        # Run as a script, this module is loaded twice and has two UsageError classes.
        if type(error).__name__ != "UsageError":
            raise
        raise UsageError(str(error)) from None


def ground_warning(path, rows):
    """A warning when the "groundPerFrame" of a sheet's data file matches no row of its image,
    as ground.py measures it, else None. A sheet without the key, or with no measurable row
    (feet together, front view), has nothing to compare. The stored value may match any
    measurable row, so a front or back row with apart feet can hide a stale side-view value."""
    stored = read_json(path.with_suffix(".json"), "the frame data").get(GROUND_KEY)
    if stored is None:
        return None
    import ground  # here: it imports this module (and sets sys.dont_write_bytecode)
    measured = [round(2 * distance / len(frames), 2) for _, frames in rows
                if len(frames) > 1 and any(opaque_mask(frame).getbbox() for frame in frames)
                and (distance := ground.measure(frames)) is not None]
    if not measured or any(isinstance(stored, (int, float)) and abs(stored - value) < 0.005
                           for value in measured):
        return None
    shown = ", ".join(f"{value:g}" for value in measured)
    return (f"{GROUND_KEY} {stored} in {path.with_suffix('.json').name} is not what ground.py "
            f"measures ({shown}): run ground.py again")


def row_name(variant, index, count):
    """How a row of a sheet is called: its variant, else its number, "" for the only row."""
    if variant:
        return draw.label(variant)
    return f"row {index}" if count > 1 else ""


def check_sheet(contract, palette, kind_name, rows):
    """The results of check for each frame of a sheet, the frame named in each check name.

    SHEET_CHECKS apply to every frame; the others to the first frame of each row only. A skipped
    check is reported once, for the whole sheet.
    """
    results = []
    for index, (variant, frames) in enumerate(rows):
        name = row_name(variant, index, len(rows))
        for number, frame in enumerate(frames):
            where = ", ".join(filter(None, (name, f"frame {number}")))
            for passed, check_name, detail in check(contract, palette, kind_name, frame):
                if number and check_name not in SHEET_CHECKS:
                    continue
                if passed is not None:
                    results.append((passed, f"{check_name} ({where})", detail))
                elif (None, check_name, detail) not in results:
                    results.append((None, check_name, detail))
    return results


def read_contract(path):
    """The contract and its palette colours."""
    contract = read_json(path, "the contract")
    if not isinstance(contract, dict):
        raise UsageError(f"{path}: the contract must be a JSON object")
    problems = style.check(contract, path.parent)
    if problems:
        raise UsageError(f"{path}: invalid contract, {problems[0]} (see contract.py)")
    return contract, load_palette(path.parent / contract["palette"])


def kind_of(contract, name):
    """The kind of this name in the contract."""
    if name not in contract["kinds"]:
        known = ", ".join(map(style.shown, contract["kinds"]))
        raise UsageError(f"unknown kind {name!a}, the contract has: {known}")
    return contract["kinds"][name]


def require(contract, *fields):
    """Refuses a contract that leaves one of these fields undecided ("unit", "kinds.hero.size")."""
    for field in style.undecided(contract):
        if field in fields:
            raise UsageError(f"{field} is undecided in the contract: decide it first")


def read_asset(path):
    try:
        with Image.open(path, formats=["PNG"]) as image:
            image.load()
            return image
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as error:
        raise UsageError(f"{path}: cannot read the PNG ({error})") from None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("contract", type=Path)
    parser.add_argument("asset", type=Path)
    parser.add_argument("--kind", required=True, help="a kind name of the contract")
    parser.add_argument("--ground", help="a palette colour name: the ground this asset stands on "
                        "in the game, in place of the contract's ground for the contrast check")
    arguments = parser.parse_args(argv)
    try:
        contract, palette = read_contract(arguments.contract)
        if arguments.ground is not None:
            if arguments.ground not in palette:
                raise UsageError(f"--ground {arguments.ground}: not a colour of the palette")
            kind = {key: value for key, value in kind_of(contract, arguments.kind).items()
                    if key != "ground"}  # the option wins over the kind's ground
            contract = {**contract, "ground": arguments.ground,
                        "kinds": {**contract["kinds"], arguments.kind: kind}}
        kind_of(contract, arguments.kind)  # refuses an unknown kind
        image = read_asset(arguments.asset)
        rows = read_sheet(arguments.asset)
        warning = None if rows is None else ground_warning(arguments.asset, rows)
    except UsageError as error:
        print(error, file=sys.stderr)
        return 2
    results = (check(contract, palette, arguments.kind, image) if rows is None
               else check_sheet(contract, palette, arguments.kind, rows))
    for passed, name, detail in results:
        print(f"{'skip' if passed is None else 'ok' if passed else 'fail'} {name}: {detail}")
    if warning:
        print(f"warn {warning}")  # changes neither the exit code nor the checks
    return 1 if any(passed is False for passed, _, _ in results) else 0


if __name__ == "__main__":
    sys.exit(main())
