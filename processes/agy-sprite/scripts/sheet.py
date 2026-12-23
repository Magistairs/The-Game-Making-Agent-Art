"""Cuts a sprite sheet into aligned frames and previews, and checks them for free.

Usage: python sheet.py <sheet> <output folder> --frames N (--height H | --contract C --kind K)
       --ground "#rrggbb" [--walk] [--rows NAME [NAME ...]] [--mirror NEW=ROW]

With --contract and --kind, <name>-strip.png and its .json are written at the kind's size (same
rule as still.py: the tallest frame gets the kind's heightUnits, one ratio for all frames and
rows, the whole strip shrinks to fit a wide stride) and the previews are at that size too. The
checks, the frames and the sheet keep the full size. An invalid contract, an unknown kind or an
undecided size, anchor, heightUnits or unit the kind needs prints one line and exits 2 before
anything is removed or written. So does a sheet that is missing or is not a PNG or JPEG image.

The sheet holds the frames in one row, on a transparent or a flat magenta background. With
--rows it holds one row per name (a facing direction), from top to bottom, and each row is
written under <name>-<row> in place of <name>; --mirror adds a row that is the horizontal flip
of another one. All rows share one frame size, each is checked and compared with the first one,
and --walk checks the feet of the rows named left or right only. The
folder gets <name>-frame1.png..., <name>-strip.png (the frames at the sheet's scale),
<name>-strip.json (the data to play the strip) and, on the ground colour with a character H
pixels high, <name>-x1.gif, <name>-x1.png, <name>-x2.gif and <name>-x2.png. The files of an earlier run for <name> are removed first. --walk (4 frames)
also checks the rhythm of the feet. The exit code is 1 when a check fails; when the row or frame
count is wrong, nothing is written.
"""
import argparse
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageColor, ImageFilter, ImageStat

KEYED = 200  # min(red, blue) - green from which a pixel is magenta background
EDGE = 5  # size of the filter that finds the anti-aliased pixels around the background
SPILL = 11  # same, for the pixels whose colour alone is tinted by the key
SOLID = 32  # alpha above which a pixel counts as part of a frame
HEIGHT_LIMIT = 0.08  # (tallest - shortest) / tallest
COLOUR_LIMIT = 25  # RGB distance between the mean colour of a third and that of frame 1
FEET = 0.1  # height of the band measured for the foot spread, as a part of the frame
FRAME_MS = 150
GROUND = "groundPerFrame"  # written by setup/scripts/ground.py in the strip's data file
MARGIN = 1  # check_asset.py refuses a bottom-centre subject that touches the other edges


def grow(mask, size):
    """The mask grown by a filter of this size. Size 1 or less changes nothing, an even size
    counts as the next odd one. Pillow's MaxFilter(1) kills the process with SIGFPE."""
    if size <= 1:
        return mask.copy()
    return mask.filter(ImageFilter.MaxFilter(size | 1))


def cut_out(image):
    """The sheet as RGBA: its own alpha if it has transparency, else keyed from magenta."""
    image = image.convert("RGBA")
    if image.getchannel("A").getextrema()[0] < 255:
        return image
    red, green, blue, _ = image.split()
    magenta = ImageChops.subtract(ImageChops.darker(red, blue), green)
    background = magenta.point(lambda m: 255 if m >= KEYED else 0)
    edge = grow(background, EDGE)
    spill = grow(background, SPILL)
    pixels, keys, edges, spills = image.load(), magenta.load(), edge.load(), spill.load()
    for y in range(image.height):
        for x in range(image.width):
            m = keys[x, y]
            if not m or not spills[x, y]:
                continue
            r, g, b, _ = pixels[x, y]
            if edges[x, y] and m < KEYED:
                # The pixel is a mix of its own colour and the key: take the key back out.
                alpha = 255 - m
                pixels[x, y] = (round((r - m) * 255 / alpha), round(g * 255 / alpha),
                                round((b - m) * 255 / alpha), alpha)
            else:
                # JPEG carries the key's colour further in: remove the tint, keep it opaque.
                pixels[x, y] = (r - m, g, b - m, 255)
    image.paste((0, 0, 0, 0), mask=background)
    return image


def read_cut_out(path):
    """cut_out() of a PNG or JPEG file. An unreadable one prints one line on stderr and exits 2."""
    try:
        with Image.open(path, formats=["PNG", "JPEG"]) as image:
            return cut_out(image)
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as error:
        print("{}: cannot read the image ({})".format(path, error), file=sys.stderr)
        raise SystemExit(2) from None


def solid(image):
    return image.getchannel("A").point(lambda a: 255 if a > SOLID else 0)


def scaled(subject, kind, unit):
    """The subject on a transparent image of the kind's size, scaled to its heightUnits."""
    width, height = kind["size"]
    standing = kind["anchor"] == "bottom-centre"
    margin = MARGIN if standing else 0
    ratio = min(max(1, width - 2 * margin) / subject.width,
                max(1, height - margin) / subject.height)
    if "heightUnits" in kind:
        ratio = min(ratio, kind["heightUnits"] * unit / subject.height)
    size = (max(1, round(subject.width * ratio)), max(1, round(subject.height * ratio)))
    canvas = Image.new("RGBA", (width, height))
    top = height - size[1] if standing else (height - size[1]) // 2
    canvas.paste(subject.resize(size, Image.Resampling.LANCZOS), ((width - size[0]) // 2, top))
    return canvas


def read_kind(contract, name):
    """(kind, unit) of the contract, or None when there is none. An invalid contract, an unknown
    kind or an undecided field that scaled() needs prints one line on stderr and exits 2."""
    if contract is None:
        return None
    sys.dont_write_bytecode = True  # the import below would otherwise write __pycache__
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "setup" / "scripts"))
    import check_asset
    try:
        data, _ = check_asset.read_contract(Path(contract))
        kind = check_asset.kind_of(data, name)
        check_asset.require(data, *(check_asset.style.kind_field(name, field)
                                    for field in ("size", "anchor", "heightUnits")))
        if "heightUnits" in kind:
            check_asset.require(data, "unit")
        return kind, data["unit"]
    except check_asset.UsageError as error:
        print(error, file=sys.stderr)
        raise SystemExit(2) from None


def split(image):
    """One cropped image per run of non-empty columns, from left to right."""
    mask = solid(image)
    filled = [mask.crop((x, 0, x + 1, mask.height)).getbbox() is not None for x in range(mask.width)]
    frames = []
    start = None
    for x, used in enumerate(filled + [False]):
        if used and start is None:
            start = x
        elif not used and start is not None:
            top, bottom = mask.crop((start, 0, x, mask.height)).getbbox()[1::2]
            frames.append(image.crop((start, top, x, bottom)))
            start = None
    return frames


def split_rows(image):
    """One cropped image per run of non-empty lines, from top to bottom."""
    swap = Image.Transpose.TRANSPOSE
    return [row.transpose(swap) for row in split(image.transpose(swap))]


def align(frames):
    """The frames on canvases of one size: feet at the bottom, upper bodies at the same x.

    The anchor is the centre of mass of the top third (the head), which the legs and what the
    character holds lower down do not move.
    """
    anchors = []
    for frame in frames:
        mask = solid(frame)
        top = mask.crop((0, 0, frame.width, max(1, frame.height // 3)))
        if not top.getbbox():
            top = mask
        columns = [ImageStat.Stat(top.crop((x, 0, x + 1, top.height))).sum[0] for x in range(top.width)]
        # Half up, not round(): its half to even would shift some frames by one pixel.
        anchors.append(int(sum(x * n for x, n in enumerate(columns)) / sum(columns) + 0.5))
    left = max(anchors)
    width = left + max(frame.width - anchor for frame, anchor in zip(frames, anchors))
    height = max(frame.height for frame in frames)
    canvases = []
    for frame, anchor in zip(frames, anchors):
        canvas = Image.new("RGBA", (width, height))
        canvas.paste(frame, (left - anchor, height - frame.height))
        canvases.append(canvas)
    return canvases


def third_colours(frame):
    """The mean colour of the top, middle and bottom thirds of a frame, None for an empty one."""
    mask = solid(frame)
    colours = []
    for i in range(3):
        box = (0, frame.height * i // 3, frame.width, frame.height * (i + 1) // 3)
        stat = ImageStat.Stat(frame.crop(box).convert("RGB"), mask.crop(box))
        colours.append(stat.mean if stat.count[0] else None)
    return colours


def colour_drift(reference, frame):
    """The distance between the colours of each third of two frames."""
    return [0 if a is None and b is None else
            255 if a is None or b is None else
            round(sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5)
            for a, b in zip(third_colours(reference), third_colours(frame))]


def height_spread(heights):
    return (max(heights) - min(heights)) / max(heights)


def foot_spread(frame):
    band = solid(frame).crop((0, frame.height - max(1, round(frame.height * FEET)), frame.width, frame.height))
    left, _, right, _ = band.getbbox()
    return right - left


def check(frames, walk):
    """(name, passed, detail) for each check on the cropped frames."""
    heights = [frame.height for frame in frames]
    spread = height_spread(heights)
    results = [("height", spread <= HEIGHT_LIMIT,
                "spread {:.1%} (limit {:.0%}), heights {}".format(spread, HEIGHT_LIMIT, heights))]
    drifts = [colour_drift(frames[0], frame) for frame in frames[1:]]
    worst = max((max(drift) for drift in drifts), default=0)
    results.append(("colour", worst <= COLOUR_LIMIT,
                    "drift {} (limit {}), top/middle/bottom of frames 2 on: {}".format(
                        worst, COLOUR_LIMIT, drifts)))
    if walk:
        widths = [foot_spread(frame) for frame in frames]
        results.append(("feet", min(widths[0::2]) > max(widths[1::2]),
                        "frames 1 and 3 must be wider than 2 and 4, widths {}".format(widths)))
    return results


def check_rows(rows, walk):
    """check() on each row of a {name: cropped frames} dict, and each row against the first one.

    Across rows, the tallest frames are compared for the height, and every frame with frame 1
    of the first row for the colour.
    """
    first_name, first = next(iter(rows.items()))
    results = []
    for row, frames in rows.items():
        feet = walk and row in ("left", "right")
        results += [("{} {}".format(title, row), passed, detail)
                    for title, passed, detail in check(frames, feet)]
        if walk and not feet:
            results.append(("feet " + row, True, "skipped"))
        if row == first_name:
            continue
        heights = [max(frame.height for frame in first), max(frame.height for frame in frames)]
        spread = height_spread(heights)
        results.append(("height {} vs {}".format(row, first_name), spread <= HEIGHT_LIMIT,
                        "spread {:.1%} (limit {:.0%}), tallest frames {}".format(
                            spread, HEIGHT_LIMIT, heights)))
        drifts = [colour_drift(first[0], frame) for frame in frames]
        worst = max(max(drift) for drift in drifts)
        results.append(("colour {} vs {}".format(row, first_name), worst <= COLOUR_LIMIT,
                        "drift {} (limit {}), top/middle/bottom of each frame: {}".format(
                            worst, COLOUR_LIMIT, drifts)))
    return results


def strip(frames):
    image = Image.new(frames[0].mode, (frames[0].width * len(frames), frames[0].height))
    for i, frame in enumerate(frames):
        image.paste(frame, (i * frames[0].width, 0))
    return image


def remove_earlier(folder, name):
    """Deletes the files an earlier run wrote for this sheet, and no other."""
    own = re.compile(re.escape(name) + r"-(frame[0-9]+\.png|strip\.(png|json)|x[12]\.(png|gif))")
    if folder.is_dir():
        for path in folder.iterdir():
            if own.fullmatch(path.name):
                path.unlink()


def earlier_ground(path):
    """{"groundPerFrame": n} of the data file an earlier run wrote for this strip, else {}."""
    try:
        old = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {GROUND: old[GROUND]} if isinstance(old, dict) and GROUND in old else {}


def write_data(path, image, count, size, frame_ms, kept):
    """The data file to play a strip: its image's name, `count` frames of this size, and the kept keys."""
    data = {"image": image, "frames": count, "frameWidth": size[0], "frameHeight": size[1],
            "frameMs": frame_ms, **kept}
    # "\n" on every system, so that the same sheet gives the same bytes.
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")


def write(canvases, folder, name, height, ground, game=None, kept=None):
    """game: the frames at the kind's size, which the strip and the previews use when given.
    kept: keys of the earlier data file to write again."""
    folder.mkdir(parents=True, exist_ok=True)
    for i, canvas in enumerate(canvases, 1):
        canvas.save(folder / "{}-frame{}.png".format(name, i))
    canvases = game or canvases
    strip(canvases).save(folder / "{}-strip.png".format(name))
    write_data(folder / "{}-strip.json".format(name), "{}-strip.png".format(name), len(canvases),
               canvases[0].size, FRAME_MS, kept or {})
    for zoom in (1, 2):
        ratio = height * zoom / canvases[0].height
        size = (max(1, round(canvases[0].width * ratio)), height * zoom)
        shown = []
        for canvas in canvases:
            frame = Image.new("RGBA", size, ground)
            frame.alpha_composite(canvas.resize(size, Image.Resampling.LANCZOS))
            shown.append(frame.convert("RGB"))
        strip(shown).save(folder / "{}-x{}.png".format(name, zoom))
        shown[0].save(folder / "{}-x{}.gif".format(name, zoom), save_all=True,
                      append_images=shown[1:], duration=FRAME_MS, loop=0)


def main(sheet, folder, count, height, ground, walk=False, rows=(), mirrors=(), contract=None, kind=None):
    target = read_kind(contract, kind)  # before anything is removed or written
    if target:
        height = target[0]["size"][1]
    keyed = read_cut_out(sheet)
    folder, name = Path(folder), Path(sheet).stem
    kept = {}  # strip name -> keys to keep, read before the earlier files are removed
    for prefix in [name] + ["{}-{}".format(name, row) for row in [*rows, *(new for new, _ in mirrors)]]:
        kept[prefix] = earlier_ground(folder / "{}-strip.json".format(prefix))
        remove_earlier(folder, prefix)
    pieces = split_rows(keyed) if rows else [keyed]
    if rows and len(pieces) != len(rows):
        print("FAIL rows: found {}, asked {}".format(len(pieces), len(rows)))
        return 1
    drawn = {}  # row name, or None without --rows: cropped frames
    for row, piece in zip(rows or [None], pieces):
        frames = drawn[row] = split(piece)
        where = "row {}: ".format(row) if row else ""
        if len(frames) != count:
            print("FAIL frames: {}found {}, asked {}".format(where, len(frames), count))
            return 1
        for i, frame in enumerate(frames, 1):
            if not solid(frame).getbbox():
                print("FAIL frames: {}frame {} has no solid pixel".format(where, i))
                return 1
    if rows:
        print("ok   rows: {}".format(len(rows)))
    print("ok   frames: {}".format(count))
    # Flipped before align(), so that a mirrored row has its head where the other rows have it.
    mirrored = {new: [frame.transpose(Image.Transpose.FLIP_LEFT_RIGHT) for frame in drawn[source]]
                for new, source in mirrors}
    written = {**drawn, **mirrored}
    canvases = align([frame for frames in written.values() for frame in frames])
    # One ratio for every frame of every row, as all the canvases have one size.
    game = [scaled(canvas, *target) for canvas in canvases] if target else None
    for i, row in enumerate(written):
        part = slice(i * count, (i + 1) * count)
        strip_name = "{}-{}".format(name, row) if row else name
        write(canvases[part], folder, strip_name, height, ground, game and game[part], kept[strip_name])
    results = check_rows(drawn, walk) if rows else check(drawn[None], walk)
    for title, passed, detail in results:
        print("{} {}: {}".format("ok  " if passed else "FAIL", title, detail))
    return 0 if all(passed for _, passed, _ in results) else 1


def positive(text):
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return value


def mirror(text):
    new, _, row = text.partition("=")
    if not new or not row:
        raise argparse.ArgumentTypeError("must be <new>=<row>")
    return new, row


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("sheet")
    parser.add_argument("folder")
    parser.add_argument("--frames", type=positive, required=True, help="number of frames asked")
    parser.add_argument("--height", type=positive,
                        help="height of the character in the game, in pixels (no contract)")
    parser.add_argument("--contract", help="style contract: the strip is written at the size of --kind")
    parser.add_argument("--kind", help="a kind name of the contract")
    parser.add_argument("--ground", type=ImageColor.getrgb, required=True,
                        help="ground colour of the previews, #rrggbb")
    parser.add_argument("--walk", action="store_true", help="check the foot rhythm of a 4-frame walk")
    parser.add_argument("--rows", nargs="+", default=[], metavar="NAME",
                        help="names of the rows of the sheet, from top to bottom")
    parser.add_argument("--mirror", type=mirror, action="append", default=[], metavar="NEW=ROW",
                        help="also write the row NEW, the horizontal flip of ROW")
    arguments = parser.parse_args()
    if arguments.walk and arguments.frames != 4:
        parser.error("--walk needs --frames 4")
    if bool(arguments.contract) != bool(arguments.kind):
        parser.error("--contract and --kind go together")
    if not arguments.contract and not arguments.height:
        parser.error("--height is required without --contract")
    for _, source in arguments.mirror:
        if source not in arguments.rows:
            parser.error("--mirror: {!r} is not one of --rows".format(source))
    names = arguments.rows + [new for new, _ in arguments.mirror]
    if len(set(names)) != len(names):
        parser.error("two rows have the same name")
    for name in names:
        if "/" in name or "\\" in name:
            parser.error("not a plain file name: {!r}".format(name))
    sys.exit(main(arguments.sheet, arguments.folder, arguments.frames, arguments.height,
                  arguments.ground, arguments.walk, arguments.rows, arguments.mirror,
                  arguments.contract, arguments.kind))
