"""Adds the PNG files of a finished entry of an asset kit plan to the kit list.

Usage: python kit_add.py <plan.md> <entry name> <file.png> [<file.png> ...]

The kit list (docs/style-contract.md) is the JSON file next to the plan in its format, else a new
kit.json. Each file gets the kind of the entry's row; a file already listed is not added again.
A file that kit_check.py cannot measure as one image or an animation sheet is refused: a preview,
a guide, an .agy image, a transition sheet, a loose frame, the image of several objects, tiles or
frames that was cut, and anything that is not a readable PNG with an opaque subject. The other
entries of the list stay as they are.

Exit codes:
  0  every file is in the list
  1  a file was refused; the others are in the list
  2  usage error: bad arguments, unreadable plan, unknown entry or no usable kit list
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # the imports below would otherwise write __pycache__

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_asset
import kit_check
import plan
from check_asset import UsageError, style

DEFAULT_LIST = "kit.json"
# The names the processes give to what is not an asset of the game.
NOT_ASSETS = (
    (r"(-preview|\.preview|-x1|-x2)\.png", "a preview"),
    (r"\.guide\.png", "a guide"),
    (r"\.agy\.png", "an .agy image"),
    (r"-transitions\.png", "a transition sheet"),
    (r"-frame\d+\.png", "a loose animation frame"),
)
# Words of the prompts of agy-tiles, of a sheet of several objects (agy-sprite/objects.md) and of a
# sprite sheet (agy-sprite/sheet.md).
SEVERAL = (r"a grid of .* ground materials|different objects, all drawn at the same scale"
           r"|One sprite sheet image")


def holds_several(path):
    """Whether this PNG is an image that was cut: its prompt or its cut specification says so."""
    prompt = path.with_suffix(".prompt.md")
    if prompt.is_file() and re.search(SEVERAL, prompt.read_text(encoding="utf-8", errors="replace")):
        return True
    try:
        spec = json.loads(path.with_suffix(".cut.json").read_text(encoding="utf-8-sig"))
        return len(spec["parts"]) > 1
    except (OSError, ValueError, KeyError, TypeError):
        return False  # no cut_sheet.py specification


def refusal(path):
    """Why this file does not go in a kit list, or None."""
    for pattern, what in NOT_ASSETS:
        if re.search(pattern + "$", path.name, re.IGNORECASE):
            return what
    if holds_several(path):
        return "the image that was cut, which holds several"
    try:
        image = check_asset.read_asset(path).convert("RGBA")
        rows = check_asset.read_sheet(path) or [(None, [image])]
    except UsageError as error:
        return str(error)
    if not all(check_asset.opaque_pixels(frames[0]) for _, frames in rows):
        return "no opaque pixel"
    return None


def kind_of_entry(path, name):
    """The Kind cell of the plan's row of this name."""
    for row in plan.table(path.read_text(encoding="utf-8-sig")):
        if len(row) == len(plan.HEADER) and row[1] == name and row[2]:
            return row[2]
    raise UsageError(f"{path}: no row named {name!a} with a kind (check the plan with plan.py)")


def find_list(folder):
    """(path, entries) of the kit list next to the plan, a new one when there is none."""
    found = []
    for path in sorted(folder.glob("*.json")):
        try:
            found.append((path, kit_check.read_kit(path)))
        except UsageError:
            pass  # another JSON file: a contract, a palette, the data of an asset
    if len(found) > 1:
        names = ", ".join(path.name for path, _ in found)
        raise UsageError(f"{folder}: more than one kit list ({names}), keep one")
    if found:
        path, entries = found[0]
        return path, [{"file": file, "kind": kind} for file, kind in entries]
    path = folder / DEFAULT_LIST
    if path.exists():
        raise UsageError(f"{path}: not a kit list, fix or rename it")
    return path, []


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("plan", type=Path)
    parser.add_argument("name", help="the Name of the entry in the plan")
    parser.add_argument("files", type=Path, nargs="+", metavar="file.png")
    arguments = parser.parse_args(argv)
    folder = arguments.plan.parent
    try:
        kind = kind_of_entry(arguments.plan, arguments.name)
        kit, entries = find_list(folder)
    except (OSError, ValueError, UsageError) as error:
        print(error, file=sys.stderr)
        return 2
    listed = {(folder / entry["file"]).resolve() for entry in entries}
    new, status = not kit.exists(), 0
    before = len(entries)
    for path in arguments.files:
        reason = refusal(path)
        if reason is None:
            try:
                file = Path(os.path.relpath(path.resolve(), folder.resolve())).as_posix()
            except ValueError:  # Windows: another drive
                reason = "not on the drive of the plan"
        if reason is not None:
            print(f"refused {style.shown(path.name)}: {style.shown(reason)}")
            status = 1
        elif path.resolve() in listed:
            print(f"already listed {style.shown(file)}")
        else:
            listed.add(path.resolve())
            entries.append({"file": file, "kind": kind})
            print(f"added {style.shown(file)} ({style.shown(kind)})")
    if len(entries) > before:
        lines = ",\n".join("  " + json.dumps(entry, ensure_ascii=False) for entry in entries)
        kit.write_text(f"[\n{lines}\n]\n", encoding="utf-8")
    if kit.exists():
        print(f"{'new ' if new else ''}kit list {style.shown(kit.name)}: {len(entries)} assets")
    return status


if __name__ == "__main__":
    # A Windows pipe may not encode every file or kind name: escape it rather than crash.
    sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
