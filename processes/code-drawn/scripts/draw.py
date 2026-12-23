"""Runs a drawing script with a palette and writes its image as a PNG.

Usage: python draw.py <drawing-script.py> <palette.json> <output.png> [--preview <file.png|gif>]
                      [--scale N] [--ground "#rrggbb"] [--palette-only] [--only <axis>=<value>]...
                      [--columns N]
       python draw.py --version

The drawing script defines draw(palette), which returns a PIL image. The palette file is a
JSON object of colour names to "#rrggbb" or "#rrggbbaa" strings. --preview also writes the
image enlarged N times (8 by default) with nearest-neighbour, so that every pixel shows, on the
--ground colour when one is given.
--palette-only, for pixel art, writes nothing unless every pixel that is not fully transparent
has a palette colour: the RGB of a "#rrggbb" entry, or the RGBA of a "#rrggbbaa" one.
--version prints the Python and Pillow versions; it fails when Pillow is missing.

A script that defines FRAMES (2 or more) is an animation: it defines draw(palette, frame), with
frame from 0. The output is the strip of the frames side by side, with <output>.json next to it:
image, frames, frameWidth, frameHeight, frameMs (the script's FRAME_MS, 100 when absent).
--preview <file.gif> writes a looping GIF on the --ground colour; a .png preview shows the strip.
Nothing is written unless every frame has the size of frame 0, no frame but the last one is
fully transparent and, when the script sets GROUNDED = True, the lowest row holding a fully
opaque pixel (alpha 255) is the same in every frame. Nor when processes/setup/scripts/
check_frames.py finds a hole, a detached island or a size jump (colours are left to
--palette-only). HOLE_PIXELS, ISLAND_SIZE and MAX_JUMP of the script change its limits, and go
to the .json file as holePixels, islandSize and maxJump.

A script that defines VARIANTS, a dict of axis name to a list of values, draws every version of
an object: draw is called once per combination with the values as keyword arguments (and
frame= with FRAMES). The output is a sheet of one row per combination, the last axis changing
fastest, and <output>.json also gets rows: the variant and the y of each row. Every image must
have the size of the first one; the frame checks run per row. --only <axis>=<value>
(repeatable) keeps only the matching rows in the preview, not in the sheet. --columns N lays the
rows of a .png preview in N columns, from left to right then down. Without FRAMES, --preview
<file.gif> shows the rows one after the other, FRAME_MS each: a subject that turns.

A drawing script can import the modules of this folder made for it: draw_helpers.py, turntable.py.

Exit codes:
  0  image written
  1  unhandled error inside the drawing script (with traceback), or a frame or size check or
     --palette-only failed (listed on stdout)
  2  bad arguments, bad palette, missing colour, missing draw(), bad FRAMES, FRAME_MS,
     HOLE_PIXELS, ISLAND_SIZE, MAX_JUMP or VARIANTS, or non-Image return
"""
import argparse
import itertools
import json
import platform
import re
import runpy
import sys
from pathlib import Path

try:
    import PIL
    from PIL import Image
except ModuleNotFoundError as missing:
    if missing.name != "PIL":
        raise
    sys.exit("Pillow is missing for this Python ({}). {} prints the install line.".format(
        sys.executable, Path(__file__).resolve().parents[2] / "setup" / "scripts" / "check.py"))

HEX_COLOUR = re.compile(r"#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{8})")
FRAME_MS = 100
OPAQUE = 255  # alpha from which a pixel counts for the lowest row of a GROUNDED animation
# Script names that change a limit of check_frames.py, and their keys in the frame data.
LIMIT_KEYS = {"HOLE_PIXELS": "holePixels", "ISLAND_SIZE": "islandSize", "MAX_JUMP": "maxJump"}


class DrawError(Exception):
    """Expected input or contract error, reported as one line with exit code 2."""


class MissingColourError(KeyError):
    """Raised when a drawing script reads a colour name absent from the palette."""

    def __init__(self, colour, palette_path):
        super().__init__(colour)
        self.colour = colour
        self.palette_path = palette_path


class Palette(dict):
    def __init__(self, colours, path):
        super().__init__(colours)
        self._path = path

    def __missing__(self, key):
        raise MissingColourError(key, self._path)


def load_palette(palette):
    path = Path(palette)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        reason = error.strerror or str(error)
        raise DrawError(f"{palette}: cannot read palette file ({reason})") from None
    except UnicodeDecodeError as error:
        raise DrawError(f"{palette}: palette file is not UTF-8 ({error.reason})") from None
    try:
        data = json.loads(text)
    except json.JSONDecodeError as error:
        raise DrawError(
            f"{palette}: invalid JSON ({error.msg}, line {error.lineno} column {error.colno})"
        ) from None
    if not isinstance(data, dict):
        raise DrawError(f"{palette}: expected a JSON object of colour names to hex strings")
    for name, value in data.items():
        if not isinstance(value, str) or not HEX_COLOUR.fullmatch(value):
            raise DrawError(
                f"{palette}: colour {name!r} must be a \"#rrggbb\" or \"#rrggbbaa\" string, got {value!r}"
            )
    return Palette(data, palette)


def off_palette(image, colours):
    """Returns {rgb: [pixel count, first position]} of the pixels that are not in the palette."""
    allowed_rgb, allowed_rgba = set(), set()
    for value in colours.values():
        channels = tuple(bytes.fromhex(value[1:]))
        (allowed_rgb if len(channels) == 3 else allowed_rgba).add(channels)
    rgba = image.convert("RGBA")
    pixels = rgba.load()
    found = {}
    for y in range(rgba.height):
        for x in range(rgba.width):
            pixel = pixels[x, y]
            if pixel[3] and pixel[:3] not in allowed_rgb and pixel not in allowed_rgba:
                found.setdefault(pixel[:3], [0, (x, y)])[0] += 1
    return found


def plural(count):
    return f"{count} pixel" if count == 1 else f"{count} pixels"


def report_off_palette(found):
    # Most pixels first; sorted() keeps the reading order between equal counts.
    for rgb, (count, (x, y)) in sorted(found.items(), key=lambda item: -item[1][0])[:5]:
        print(f"#{bytes(rgb).hex()}: {plural(count)}, e.g. at ({x}, {y})")
    total = sum(count for count, _ in found.values())
    print(f"{total} off-palette {'pixel' if total == 1 else 'pixels'}, nothing written")


def call_draw(script, draw, signature, /, *arguments, **keywords):  # axis names are free
    try:
        image = draw(*arguments, **keywords)
    except MissingColourError as error:
        raise DrawError(f"{error.palette_path}: missing colour {error.colour!r}") from None
    if not isinstance(image, Image.Image):
        raise DrawError(
            f"{script}: {signature} must return a PIL.Image.Image, got {type(image).__name__}"
        )
    return image


def whole_number(script, name, value, minimum):
    if type(value) is not int or value < minimum:
        raise DrawError(f"{script}: {name} must be a whole number of at least {minimum}, got {value!r}")
    return value


def lowest_opaque_row(frame):
    """The y of the lowest row holding an opaque pixel, None without one."""
    box = frame.getchannel("A").point(lambda a: 255 if a >= OPAQUE else 0).getbbox()
    return box[3] - 1 if box else None


def frame_checker():
    """The check_frames.py module of the setup process."""
    # Imported late: it imports this module.
    folder = str(Path(__file__).resolve().parents[2] / "setup" / "scripts")
    if folder not in sys.path:
        sys.path.append(folder)
    import check_frames as module
    return module


def check_limits(script, namespace):
    """The frame data keys of the limits the script sets."""
    limits = {}
    for name, key in LIMIT_KEYS.items():
        if name in namespace:
            if not frame_checker().LIMITS[key][1](namespace[name]):
                raise DrawError(f"{script}: {name} is not a valid limit, got {namespace[name]!r}")
            limits[key] = namespace[name]
    return limits


def check_frames(frames, grounded, limits):
    """(name, passed, detail) for each check on the RGBA frames of an animation."""
    width, height = frames[0].size
    sizes = [f"{i} is {frame.width}x{frame.height}" for i, frame in enumerate(frames)
             if frame.size != (width, height)]
    # The last frame may be empty: an effect that disappears.
    empty = [i for i, frame in enumerate(frames[:-1]) if not frame.getchannel("A").getbbox()]
    results = [
        ("size", not sizes, f"frame 0 is {width}x{height}" + "".join(f", frame {s}" for s in sizes)),
        ("visible", not empty,
         f"fully transparent frames {empty}" if empty else "no empty frame before the last one"),
    ]
    if grounded:
        rows = [lowest_opaque_row(frame) for frame in frames]
        results.append(("grounded", None not in rows and len(set(rows)) == 1,
                        f"lowest opaque row of each frame {rows}"))
    if not sizes:  # frames of several sizes cannot be compared
        found = frame_checker().frame_defects(frames, limits)
        results += [("integrity", False, defect["message"]) for defect in found] or [
            ("integrity", True, "no hole, detached island or size jump")]
    return results


def variant_list(script, variants):
    """The dict of each combination of VARIANTS, the last axis changing fastest."""
    def valid(axis, values):
        return (isinstance(axis, str) and axis not in ("palette", "frame")
                and isinstance(values, (list, tuple)) and values
                and all(isinstance(value, (str, int, float)) for value in values))

    if not (isinstance(variants, dict) and variants and all(map(valid, variants, variants.values()))):
        raise DrawError(
            f"{script}: VARIANTS must map axis names (not palette or frame) to lists of "
            f"strings or numbers, got {variants!r}")
    return [dict(zip(variants, values)) for values in itertools.product(*variants.values())]


def label(variant):
    return ", ".join(f"{axis}={value}" for axis, value in variant.items())


def check_rows(rows, grounded, limits):
    """(name, passed, detail) for each check of the rows: (variant or None, frames)."""
    animated = len(rows[0][1]) > 1
    if rows[0][0] is None:
        return check_frames(rows[0][1], grounded, limits) if animated else []
    width, height = rows[0][1][0].size
    results = [
        ("size", False,
         label(variant) + (f", frame {i}" if animated else "")
         + f" is {frame.width}x{frame.height}, the first image is {width}x{height}")
        for variant, frames in rows for i, frame in enumerate(frames)
        if frame.size != (width, height)
    ] or [("size", True, f"every image is {width}x{height}")]
    if animated:
        checked = [(label(variant), check_frames(frames, grounded, limits))
                   for variant, frames in rows]
        # A check has one line per defect: each name once.
        for name in dict.fromkeys(name for name, _, _ in checked[0][1] if name != "size"):
            results += [
                (name, False, f"{row}: {detail}") for row, checks in checked
                for check, passed, detail in checks if check == name and not passed
            ] or [(name, True, f"every one of the {len(rows)} rows")]
    return results


def render(script, palette):
    """(image, rows, frame_ms, checks, limits) of the drawing script with the palette file.

    rows is a list of (variant, frames): one row without VARIANTS, its variant None. image is the
    sheet of the rows, frames side by side, or None when a check fails. A still image without
    VARIANTS is returned as drawn, with frame_ms None and no checks: it has no data file.
    Raises DrawError.
    """
    colours = load_palette(palette)
    folder = str(Path(__file__).resolve().parent)
    if folder not in sys.path:  # this file imported from elsewhere: a script may import its modules
        sys.path.append(folder)
    namespace = runpy.run_path(str(script))
    draw = namespace.get("draw")
    if not callable(draw):
        raise DrawError(f"{script}: no draw(palette) function defined")
    animated = "FRAMES" in namespace
    if not animated and "VARIANTS" not in namespace:
        image = call_draw(script, draw, "draw(palette)", colours)
        return image, [(None, [image])], None, [], {}
    limits = check_limits(script, namespace)
    frame_ms = whole_number(script, "FRAME_MS", namespace.get("FRAME_MS", FRAME_MS), 1)
    count = whole_number(script, "FRAMES", namespace["FRAMES"], 2) if animated else 1
    if "VARIANTS" in namespace:
        rows = []
        for variant in variant_list(script, namespace["VARIANTS"]):
            keywords = [dict(variant, frame=i) for i in range(count)] if animated else [variant]
            signature = f"draw(palette, {label(variant)})"
            rows.append((variant, [call_draw(script, draw, signature, colours, **each).convert("RGBA")
                                   for each in keywords]))
    else:
        rows = [(None, [call_draw(script, draw, "draw(palette, frame)", colours, i).convert("RGBA")
                        for i in range(count)])]
    checks = check_rows(rows, namespace.get("GROUNDED") is True, limits)
    sheet = None
    if all(passed for _, passed, _ in checks):
        sheet = paste_sheet(rows)
    return sheet, rows, frame_ms, checks, limits


def paste_sheet(rows):
    """The sheet of the rows: the frames of a row side by side, the rows one under the other."""
    width, height = rows[0][1][0].size
    sheet = Image.new("RGBA", (width * len(rows[0][1]), height * len(rows)))
    for row, (_, frames) in enumerate(rows):
        for i, frame in enumerate(frames):
            sheet.paste(frame, (i * width, row * height))
    return sheet


def frame_data(output_path, rows, frame_ms, limits, recipe=None):
    """The text of the .json file written next to a strip or a sheet of variants.

    The other keys of an existing strip data file, such as asset_data.py's, are kept, but not
    its "recipe": only rig.py gives one, so a strip drawn here never keeps a rig's.
    """
    try:
        old = json.loads(output_path.with_suffix(".json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        old = {}
    data = dict(old) if isinstance(old, dict) and "frames" in old else {}
    frames = rows[0][1]
    data.update(image=output_path.name, frames=len(frames), frameWidth=frames[0].width,
                frameHeight=frames[0].height, frameMs=frame_ms)
    for key in ("rows", *LIMIT_KEYS.values()):  # the script may have lost what set them
        data.pop(key, None)
    data.update(limits)
    if recipe is None:
        data.pop("recipe", None)
    else:
        data["recipe"] = recipe  # in place when there was one, so the key order stays
    if rows[0][0] is not None:
        data["rows"] = [{"variant": variant, "y": row * frames[0].height}
                        for row, (variant, _) in enumerate(rows)]
    return json.dumps(data, indent=2) + "\n"


def selected_rows(script, rows, only):
    """The indexes of the rows that --only keeps: any value of an axis, every axis given."""
    if rows[0][0] is None:
        raise DrawError(f"{script}: --only needs a script with VARIANTS")
    wanted = {}
    for axis, value in only:
        if not any(axis in variant and str(variant[axis]) == value for variant, _ in rows):
            raise DrawError(f"{script}: --only {axis}={value} matches no row of VARIANTS")
        wanted.setdefault(axis, set()).add(value)
    return [row for row, (variant, _) in enumerate(rows)
            if all(str(variant[axis]) in values for axis, values in wanted.items())]


def keep_rows(sheet, indexes, height):
    """The sheet with only these rows, one under the other."""
    kept = Image.new("RGBA", (sheet.width, height * len(indexes)))
    for place, row in enumerate(indexes):
        kept.paste(sheet.crop((0, row * height, sheet.width, (row + 1) * height)), (0, place * height))
    return kept


def in_columns(sheet, height, columns):
    """The rows of the sheet laid in this many columns, from left to right then down."""
    count = sheet.height // height
    laid = Image.new("RGBA", (sheet.width * min(columns, count), height * -(-count // columns)))
    for row in range(count):
        laid.paste(sheet.crop((0, row * height, sheet.width, (row + 1) * height)),
                   (row % columns * sheet.width, row // columns * height))
    return laid


def enlarge(image, scale):
    return image.resize((image.width * scale, image.height * scale), Image.Resampling.NEAREST)


def on_ground(image, ground):
    canvas = Image.new("RGBA", image.size, ground)
    canvas.alpha_composite(image)
    return canvas


def write_gif(frames, path, scale, ground, frame_ms):
    shown = [enlarge(on_ground(frame, ground), scale).convert("RGB") for frame in frames]
    shown[0].save(path, "GIF", save_all=True, append_images=shown[1:], duration=frame_ms, loop=0)


def main(script, palette, output, preview=None, scale=8, palette_only=False, ground=None, only=(),
         columns=None):
    if only and not preview:
        raise DrawError("--only chooses the rows of the preview: give --preview too")
    if columns and not preview:
        raise DrawError("--columns lays out the rows of the preview: give --preview too")
    image, rows, frame_ms, checks, limits = render(script, palette)
    # A GIF shows the frames of an animation, or the rows of a sheet of variants without frames.
    gif = (len(rows[0][1]) > 1 or len(rows) > 1) and preview is not None \
        and Path(preview).suffix.lower() == ".gif"
    if gif and ground is None:
        raise DrawError('--ground "#rrggbb" is required with a GIF preview')
    if columns and (gif or rows[0][0] is None):
        raise DrawError(f"{script}: --columns needs a script with VARIANTS and a .png preview")
    kept = selected_rows(script, rows, only) if only else None
    for name, passed, detail in checks:
        print("{} {}: {}".format("ok  " if passed else "FAIL", name, detail))
    if image is None:
        sys.exit(1)
    if palette_only:
        found = off_palette(image, load_palette(palette))
        if found:
            report_off_palette(found)
            sys.exit(1)
    checked = ", palette check passed" if palette_only else ""
    write_outputs(image, rows, frame_ms, limits, Path(output), preview, scale, gif, ground, kept, checked,
                  columns=columns)


def write_outputs(image, rows, frame_ms, limits, output_path, preview, scale, gif, ground,
                  kept=None, checked="", recipe=None, columns=None):
    """Writes the sheet, its .json file (when frame_ms is set) and the preview, then says so."""
    count = len(rows[0][1])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(output_path, "PNG")
    if frame_ms is not None:
        # "\n" on every system, so that the same script gives the same bytes.
        output_path.with_suffix(".json").write_text(
            frame_data(output_path, rows, frame_ms, limits, recipe), encoding="utf-8", newline="\n")
    if preview:
        preview_path = Path(preview)
        preview_path.parent.mkdir(parents=True, exist_ok=True)
        height = rows[0][1][0].height
        shown = image if kept is None else keep_rows(image, kept, height)
        if gif and count > 1:
            width = shown.width // count
            write_gif([shown.crop((i * width, 0, (i + 1) * width, shown.height)) for i in range(count)],
                      preview_path, scale, ground, frame_ms)
        elif gif:
            write_gif([shown.crop((0, top, shown.width, top + height))
                       for top in range(0, shown.height, height)], preview_path, scale, ground, frame_ms)
        else:
            if columns:
                shown = in_columns(shown, height, columns)
            if ground:
                shown = on_ground(shown, ground)
            enlarge(shown, scale).save(preview_path, "PNG")
    print(f"{output_path.name} written ({image.width}x{image.height}){checked}")


def positive(text):
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("the value must be 1 or more")
    return value


def ground_colour(text):
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", text):
        raise argparse.ArgumentTypeError('the ground colour must be "#rrggbb"')
    return text


def axis_value(text):
    axis, separator, value = text.partition("=")
    if not (axis and separator):
        raise argparse.ArgumentTypeError("--only takes <axis>=<value>")
    return axis, value


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--version", action="version",
                        version="Python {} Pillow {}".format(platform.python_version(), PIL.__version__))
    parser.add_argument("script")
    parser.add_argument("palette")
    parser.add_argument("output")
    parser.add_argument("--preview", help="also write the image enlarged with nearest-neighbour; "
                                          "a .gif file animates the frames of an animation, or "
                                          "the rows of VARIANTS without FRAMES")
    parser.add_argument("--scale", type=positive, default=8, help="enlargement of the preview (8)")
    parser.add_argument("--ground", type=ground_colour,
                        help='background of the preview, "#rrggbb" (required for a GIF)')
    parser.add_argument("--palette-only", action="store_true",
                        help="write nothing if a pixel is not a palette colour (pixel art)")
    parser.add_argument("--only", action="append", type=axis_value, default=[], metavar="AXIS=VALUE",
                        help="keep only these rows of VARIANTS in the preview (repeatable)")
    parser.add_argument("--columns", type=positive, metavar="N",
                        help="lay the rows of VARIANTS in N columns in a .png preview")
    arguments = parser.parse_args()
    try:
        main(arguments.script, arguments.palette, arguments.output, arguments.preview, arguments.scale,
             arguments.palette_only, arguments.ground, arguments.only, arguments.columns)
    except DrawError as error:
        print(error, file=sys.stderr)
        sys.exit(2)
