"""Writes the data file a game loads to place, sort and block an asset (docs/style-contract.md).

Usage: python asset_data.py <contract.json> <asset.png> --kind <name> [--footprint <columns>x<rows>]

Writes <asset>.json next to the PNG. When that file holds the data of a strip ("frames"), its
keys are kept and the asset is measured on the first frame.

Exit codes:
  0  written
  2  usage error: bad arguments, invalid contract, unknown kind, undecided anchor (or unit, with
     --footprint), unreadable file or no opaque pixel; nothing is written
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # the imports below would otherwise write __pycache__

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_asset
import contract as style
from check_asset import UsageError


class Parser(argparse.ArgumentParser):
    def error(self, message):  # one line, without the usage text
        self.exit(2, f"{self.prog}: error: {style.shown(message)}\n")


def read_footprint(text):
    """(columns, rows) of "<columns>x<rows>"."""
    match = re.fullmatch("([1-9][0-9]{0,3})x([1-9][0-9]{0,3})", text)
    if not match:
        raise UsageError(f"--footprint {text!a}: expected <columns>x<rows>, such as 3x2")
    return int(match[1]), int(match[2])


def read_strip(path, image):
    """The strip data already in the data file, or an empty dictionary."""
    if not path.exists():
        return {}
    data = check_asset.read_json(path, "the existing data file")
    if not isinstance(data, dict) or "image" not in data:  # for example the palette
        raise UsageError(f"{path}: not an asset data file, it would be overwritten")
    return strip_of(path, data, image)


def strip_of(path, data, image):
    """The data if it is a strip's, its frame size checked, or an empty dictionary."""
    if "frames" not in data:
        return {}
    for key, limit in (("frameWidth", image.width), ("frameHeight", image.height)):
        if not (style.whole(data.get(key), 1) and data[key] <= limit):
            raise UsageError(f"{path}: {key} must be a whole number from 1 to {limit}")
    return data


def describe(image, name, anchor, strip):
    """The keys of the data file, those of the strip first."""
    frame = image.convert("RGBA")
    if strip:
        frame = frame.crop((0, 0, strip["frameWidth"], strip["frameHeight"]))
    box = check_asset.opaque_mask(frame).getbbox()
    if box is None:
        raise UsageError(f"{name}: no opaque pixel")
    left, top, right, bottom = box  # right and bottom are just outside the box
    y = bottom - 1 if anchor == "bottom-centre" else (top + bottom) // 2
    data = dict(strip)
    data.pop("footprint", None)  # only --footprint sets it
    data.update(image=name, width=image.width, height=image.height,
                anchor=[(left + right) // 2, y], box=list(box))
    return data


def main(argv=None):
    parser = Parser(description=__doc__.splitlines()[0])
    parser.add_argument("contract", type=Path)
    parser.add_argument("asset", type=Path)
    parser.add_argument("--kind", required=True, help="a kind name of the contract")
    parser.add_argument("--footprint", help="tiles the object blocks, as <columns>x<rows>")
    arguments = parser.parse_args(argv)
    try:
        contract, _ = check_asset.read_contract(arguments.contract)
        kind = check_asset.kind_of(contract, arguments.kind)
        check_asset.require(contract, style.kind_field(arguments.kind, "anchor"))
        footprint = None
        if arguments.footprint is not None:
            footprint = read_footprint(arguments.footprint)
            check_asset.require(contract, "unit")
        image = check_asset.read_asset(arguments.asset)
        path = arguments.asset.with_suffix(".json")
        data = describe(image, arguments.asset.name, kind["anchor"], read_strip(path, image))
        if footprint:
            data["footprint"] = {"columns": footprint[0], "rows": footprint[1],
                                 "unit": contract["unit"]}
        try:
            # "\n" on every system, so that the same inputs give the same bytes.
            path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
        except OSError as error:
            raise UsageError(f"{path}: cannot write ({error.strerror or error})") from None
    except UsageError as error:
        print(error, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
