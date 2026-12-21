"""Checks that the assets of a project agree on scale and palette, and that each passes
the checks of check_asset.py.

Usage: python kit_check.py <contract.json> <kit.json>

The kit list is a JSON array of {"file": ..., "kind": ...} objects, the paths relative to the
list (docs/style-contract.md). An animation sheet gives one table row per row of the sheet,
measured on its first frame; its frames are checked one by one. A check that needs a field the
contract leaves undecided is skipped, with one "skip" line for the whole kit. Each asset of a kind
with heightUnits is also compared, by the colours of its edge, with the mean colour of each ground
tile of the list (kind with groundTile): a difference under check_asset.MIN_CONTRAST prints a
"warn" line, which changes neither
the exit code nor the counts. Reads the contract,
its palette, the list and the assets; writes nothing.

Exit codes:
  0  every asset was measured and none failed
  1  an asset failed a check, or could not be measured
  2  usage error: bad arguments, invalid contract or invalid kit list
"""
import argparse
import statistics
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # the imports below would otherwise write __pycache__

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_asset
from check_asset import UsageError, style

# Largest gap between an asset's pixels per game unit and the contract's unit, as a share of it.
SCALE_TOLERANCE = 0.10
# Most percentage points a palette share may be under the median of the kit.
PALETTE_GAP_POINTS = 10

HEADER = ("file", "kind", "opaque box", "px per unit", "outline", "width", "palette")


def read_kit(path):
    """The (file, kind name) entries of a kit list."""
    entries = check_asset.read_json(path, "the kit list")
    if not isinstance(entries, list) or not all(
            isinstance(entry, dict) and set(entry) == {"file", "kind"}
            and all(isinstance(value, str) for value in entry.values()) for entry in entries):
        raise UsageError(f'{path}: the kit list must be an array of {{"file": ..., "kind": ...}}')
    return [(entry["file"], entry["kind"]) for entry in entries]


def measure(contract, palette, folder, file, kind):
    """(measures, failed checks, skipped checks) of an asset, with check_asset.py's own
    definitions. The measures are a list of one dict, or of one per row of an animation sheet,
    measured on the first frame of the row."""
    if kind not in contract["kinds"]:
        raise UsageError(f"unknown kind {kind!a}")
    path = folder / file
    image = check_asset.read_asset(path).convert("RGBA")
    rows = check_asset.read_sheet(path)
    if rows is None:
        results = check_asset.check(contract, palette, kind, image)
        rows = [(None, [image])]
    else:
        results = check_asset.check_sheet(contract, palette, kind, rows)
    own = [(name, detail) for passed, name, detail in results if passed is False]
    skipped = [(name, detail) for passed, name, detail in results if passed is None]
    height_units = contract["kinds"][kind].get("heightUnits")
    height_field = style.kind_field(kind, "heightUnits")
    if height_field in style.undecided(contract):
        skipped.append(("scale", f"{height_field} is undecided"))
    elif height_units is not None and contract["unit"] is None:
        skipped.append(("scale", "unit is undecided"))
    outline = (contract["outline"] or {}).get("colour")
    measures = []
    for index, (variant, frames) in enumerate(rows):
        name = check_asset.row_name(variant, index, len(rows))
        opaque = check_asset.opaque_pixels(frames[0])
        if not opaque:
            raise UsageError(f"{name}: no opaque pixel" if name else "no opaque pixel")
        left, top, right, bottom = check_asset.opaque_box(opaque)
        measures.append({
            "file": style.shown(f"{file} ({name})" if name else file),
            "kind": kind,
            "box": (right - left, bottom - top),
            "scale": None if height_units is None else (bottom - top) / height_units,
            "outline": (None if outline is None
                        else check_asset.outline_share(opaque, palette[outline])),
            "width": (None if outline is None
                      else check_asset.outline_width(opaque, palette[outline])),
            "palette": check_asset.palette_share(opaque, palette),
            "mean": [sum(channel) / len(opaque) for channel in zip(*opaque.values())],
            "edge": check_asset.edge_colours(opaque),
        })
    return measures, own, skipped


def failures(unit, assets):
    """One (check name, asset, detail) per check that an asset fails. No scale check without unit."""
    if not assets:
        return []
    palette_median = statistics.median(asset["palette"] for asset in assets)
    found = []
    for asset in assets:
        scale, palette = asset["scale"], asset["palette"]
        # Both gaps are rounded: float noise must not fail an asset exactly at a limit.
        if None not in (scale, unit) and round(abs(scale - unit), 6) > SCALE_TOLERANCE * unit:
            found.append(("scale", asset,
                          f"{scale:.1f} pixels per game unit, the contract's unit is {unit} "
                          f"(at most {SCALE_TOLERANCE:.0%} apart)"))
        if round((palette_median - palette) * 100, 6) > PALETTE_GAP_POINTS:
            found.append(("palette", asset,
                          f"{palette:.1%}, more than {PALETTE_GAP_POINTS} points under the "
                          f"median of the kit ({palette_median:.1%})"))
    return found


def warnings(contract, assets):
    """One "contrast <asset> on <tile>: ..." per object that is hard to see on a ground tile of
    the kit. The object's edge is compared with the mean colour of the tile, as check_asset.py
    compares it with the contract's ground."""
    kinds = contract["kinds"]
    tiles = {}  # one per tile file: the first row of a sheet
    objects = []
    for asset in assets:
        kind = kinds[asset["kind"]]
        if kind.get("groundTile"):
            tiles.setdefault(asset["entry"], asset)
        elif kind.get("heightUnits") is not None:
            objects.append(asset)
    found = []
    for asset in objects:
        for tile in tiles.values():
            difference = check_asset.edge_contrast(asset["edge"], tile["mean"])
            if difference < check_asset.MIN_CONTRAST:
                found.append(f"contrast {asset['file']} on {tile['file']}: "
                             + check_asset.contrast_detail(difference, "the tile"))
    return found


def row(asset):
    width, height = asset["box"]
    scale, outline, outline_width = asset["scale"], asset["outline"], asset["width"]
    return (asset["file"], style.shown(asset["kind"]), f"{width}x{height}",
            "" if scale is None else f"{scale:.1f}",
            "" if outline is None else f"{outline:.1%}",
            "" if outline_width is None else f"{outline_width:g}", f"{asset['palette']:.1%}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("contract", type=Path)
    parser.add_argument("kit", type=Path)
    arguments = parser.parse_args(argv)
    try:
        contract, palette = check_asset.read_contract(arguments.contract)
        entries = read_kit(arguments.kit)
    except UsageError as error:
        print(error, file=sys.stderr)
        return 2
    assets, errors, own, skipped = [], [], [], []
    for entry, (file, kind) in enumerate(entries):
        try:
            measures, failed_checks, skipped_checks = measure(
                contract, palette, arguments.kit.parent, file, kind)
        except UsageError as error:
            errors.append(f"error {style.shown(file)}: {style.shown(str(error))}")
            continue
        for asset in measures:
            assets.append({**asset, "entry": entry})
        own += [(name, {"file": style.shown(file), "entry": entry}, detail)
                for name, detail in failed_checks]
        skipped += skipped_checks
    table = [HEADER] + [row(asset) for asset in assets]
    widths = [max(map(len, column)) for column in zip(*table)]
    for cells in table:
        print("  ".join(cell.ljust(width) for cell, width in zip(cells, widths)).rstrip())
    found = failures(contract["unit"], assets) + own
    for name, detail in dict.fromkeys(skipped):
        print(f"skip {name}: {detail}")
    for line in errors:
        print(line)
    for name, asset, detail in found:
        print(f"fail {name} {asset['file']}: {detail}")
    for line in warnings(contract, assets):
        print(f"warn {line}")
    failed = len(errors) + len({asset["entry"] for _, asset, _ in found})
    print(f"{len(entries)} assets: {len(entries) - failed} ok, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    # A Windows pipe may not encode every file or kind name: escape it rather than crash.
    sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
