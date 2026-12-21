"""Redraws every code-drawn asset of a project and reports which files changed.

Usage: python redraw.py <project folder> [--check]

A drawing script is found by a line of its docstring, with paths relative to the project
folder (quote a path that holds spaces), of the form
`draw: palette=<path> output=<path> [preview=<path>] [scale=N] [palette-only]`.
palette-only means what draw.py --palette-only means: an asset with an off-palette pixel fails.
An animation gives its strip and its .json frame data, and fails on a failed frame check; its
GIF preview is not written here, but by draw.py --preview.

A script that defines draw() without that line is listed as skipped and is never run.
--check writes nothing and fails when an asset would change.
After the drawings, each transition set (a <name>-transitions.json with a "recipe", made by
transitions.py) is built again from its two ground tiles, as they are after this run, and
reports like a drawing. It writes no preview map. A set without a recipe is listed as skipped.
Then each breathing loop (a <name>.json with "frames" and a recipe with a "still", made by
breathe.py) is built again from its still, as it is after this run, with the recipe's rows and
depth, and reports like a drawing. A still made by agy-sprite is read as it is: recolour it first.
It applies breathe.py's limits and no frame check; a failure leaves the files. Each rigged strip
(a <name>.json with "frames" and a "recipe", made by rig.py) is built
again from its base drawing, rig, poses and palette, the base drawing as it is after this run,
and reports like a drawing; its other keys are kept. A frame check that fails makes it failed
and leaves its files. It writes no preview. A strip made without a recipe is not listed:
make it again with rig.py; a loop made without a recipe, with breathe.py.
"""
import argparse
import ast
import io
import json
import os
import re
import shlex
import sys
from pathlib import Path

from PIL import Image

import draw

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "transition-tiles" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "agy-tiles" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "rig" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "setup" / "scripts"))
import breathe
import check_asset
import rig
import transitions
from tiles import plain_name, square_tile

DEPENDENCY_FOLDERS = {"node_modules", "vendor"}  # third-party code: never run
KEYS = {"palette", "output", "preview", "scale"}
FORMAT = "draw: palette=<path> output=<path> [preview=<path>] [scale=N] [palette-only]"


def python_files(project, suffix=".py"):
    """The project's files of this suffix, without hidden folders, dependency folders and
    virtual environments."""
    for folder, folders, files in os.walk(project):
        folders[:] = sorted(name for name in folders if not name.startswith(".")
                            and name not in DEPENDENCY_FOLDERS
                            and not Path(folder, name, "pyvenv.cfg").exists())
        for name in sorted(files):
            if name.endswith(suffix):
                yield Path(folder, name)


def inspect(script):
    """(its draw: lines, whether it is a drawing script), read without running it."""
    source = script.read_bytes()
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        if re.search(rb"^\s*draw:", source, re.MULTILINE):
            raise
        return [], False
    lines = re.findall(r"^\s*draw:(.*)$", ast.get_docstring(tree) or "", re.MULTILINE)
    defines_draw = any(isinstance(node, ast.FunctionDef) and node.name == "draw" for node in tree.body)
    return lines, defines_draw


def parse(line):
    values = {}
    for word in shlex.split(line):
        key, separator, value = word.partition("=")
        flag = word == "palette-only"
        if key in values or not (flag or (separator and value and key in KEYS)):
            raise ValueError("bad draw: line at '{}', expected {}".format(word, FORMAT))
        values[key] = value
    if "palette" not in values or "output" not in values:
        raise ValueError("the draw: line needs palette= and output=")
    return values


def update(image, path, check):
    """Whether the image's pixels differ from the file's; writes it if so, unless check."""
    encoded = io.BytesIO()
    image.save(encoded, "PNG")
    try:
        with Image.open(path) as old, Image.open(encoded) as new:
            old, new = old.convert("RGBA"), new.convert("RGBA")
            same = old.size == new.size and old.tobytes() == new.tobytes()
    except (OSError, SyntaxError):  # missing or unreadable: Pillow raises both
        same = False
    if not same and not check:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(encoded.getvalue())
    return not same


def update_text(text, path, check):
    """Whether the file does not hold the text; writes it if so, unless check."""
    try:
        same = path.read_text(encoding="utf-8") == text
    except (OSError, UnicodeDecodeError):
        same = False
    if not same and not check:
        path.write_text(text, encoding="utf-8", newline="\n")
    return not same


def redraw(project, script, line, check, drawn):
    """Draws one asset: (changed or unchanged, its output path). Keeps the image in `drawn`, by
    resolved output path, so that a transition set sees the tile even when --check writes none."""
    values = parse(line)
    scale = draw.positive(values.get("scale", "8"))
    image, rows, frame_ms, checks, limits = draw.render(script, project / values["palette"])
    if image is None:
        failed = "; ".join("{}: {}".format(name, detail) for name, passed, detail in checks if not passed)
        raise draw.DrawError("frame check failed, " + failed)
    if len(rows[0][1]) > 1 and Path(values.get("preview", "")).suffix.lower() == ".gif":
        raise draw.DrawError("a GIF preview is written by draw.py --preview, not by the draw: line")
    if "palette-only" in values:
        found = draw.off_palette(image, draw.load_palette(project / values["palette"]))
        if found:  # raised before anything is written
            rgb, (_, (x, y)) = max(found.items(), key=lambda item: item[1][0])
            total = sum(count for count, _ in found.values())
            raise draw.DrawError("{} off-palette {}, e.g. #{} at ({}, {})".format(
                total, "pixel" if total == 1 else "pixels", bytes(rgb).hex(), x, y))
    output = project / values["output"]
    changed = update(image, output, check)
    drawn[output.resolve()] = image.convert("RGBA")
    if frame_ms is not None:
        text = draw.frame_data(output, rows, frame_ms, limits)
        changed |= update_text(text, output.with_suffix(".json"), check)
    if "preview" in values:
        changed |= update(draw.enlarge(image, scale), project / values["preview"], check)
    return "changed" if changed else "unchanged", values["output"]


def reason_of(error):
    # A DrawError already reads as draw.py's own one-line message.
    reason = str(error) if isinstance(error, draw.DrawError) else "{}: {}".format(type(error).__name__, error)
    return " ".join(reason.split())


def tile_of(path, drawn):
    """The RGBA ground tile at this path: the one drawn in this run, else the file's."""
    if path.resolve() in drawn:
        tile = drawn[path.resolve()]
        if tile.width != tile.height or tile.width < 2:
            raise ValueError("not square, or under 2 pixels: {!r} is {}x{}".format(
                str(path), tile.width, tile.height))
        return tile
    return square_tile(path, "RGBA")


def rebuild(path, data, check, drawn):
    """Builds a transition set again from its recipe: changed or unchanged. Only the plugin's own
    transitions code runs, on the paths of the recipe."""
    recipe = data["recipe"]
    if not (isinstance(recipe, dict) and isinstance(recipe.get("lower"), str)
            and isinstance(recipe.get("upper"), str) and type(recipe.get("seed")) is int
            and isinstance(recipe.get("pixelArt"), bool)):
        raise ValueError("unusable recipe, rebuild the set with transitions.py")
    name = data["image"]
    if not (isinstance(name, str) and plain_name(name) and name.endswith(".png")):
        raise ValueError("unusable image name {!r}".format(name))
    lower, upper = (tile_of(path.parent / recipe[key], drawn) for key in ("lower", "upper"))
    if lower.size != upper.size:
        raise ValueError("tiles of different sizes: {}x{} and {}x{}".format(*lower.size, *upper.size))
    sheet, _ = transitions.make(lower, upper, recipe["pixelArt"], recipe["seed"])
    text = transitions.set_json(name, lower.width, recipe)
    changed = update(sheet, path.parent / name, check)
    changed |= update_text(text, path, check)
    return "changed" if changed else "unchanged"


def rebuild_loop(path, data, check, drawn):
    """Builds a breathing loop again from its recipe: changed or unchanged. The still is the one
    drawn in this run, else its file. The limits are breathe.py's, with no frame check of its own."""
    recipe = data["recipe"]
    if not (isinstance(recipe.get("still"), str) and recipe["still"]
            and all(type(recipe.get(key)) is int for key in ("head", "chest", "depth"))):
        raise ValueError("unusable recipe, make the loop again with breathe.py")
    name = data["image"]
    if not (isinstance(name, str) and plain_name(name) and name.endswith(".png")):
        raise ValueError("unusable image name {!r}".format(name))
    still_path = path.parent / recipe["still"]
    still = drawn.get(still_path.resolve())
    if still is None:
        still = check_asset.read_asset(still_path).convert("RGBA")
    rows = [(None, breathe.frames_of(still, recipe["head"], recipe["chest"], recipe["depth"]))]
    strip = path.parent / name
    text = draw.frame_data(strip, rows, breathe.FRAME_MS, {}, recipe)
    changed = update(draw.paste_sheet(rows), strip, check)
    changed |= update_text(text, path, check)
    return "changed" if changed else "unchanged"


def rebuild_strip(path, data, check, drawn):
    """Builds a rigged strip again from its recipe: changed or unchanged. Only the plugin's own
    rig code runs, on the paths of the recipe. Nothing is written when a step fails."""
    recipe = data["recipe"]
    if isinstance(recipe, dict) and "still" in recipe:
        return rebuild_loop(path, data, check, drawn)
    if not (isinstance(recipe, dict) and all(isinstance(recipe.get(key), str) and recipe[key]
                                             for key in rig.RECIPE_KEYS)):
        raise ValueError("unusable recipe, make the strip again with rig.py")
    name = data["image"]
    if not (isinstance(name, str) and plain_name(name) and name.endswith(".png")):
        raise ValueError("unusable image name {!r}".format(name))
    paths = {key: path.parent / recipe[key] for key in rig.RECIPE_KEYS}
    base = drawn.get(paths["base"].resolve())  # the base drawing as this run draws it
    frames, frame_ms = rig.render(paths["base"], paths["rig"], paths["poses"], paths["palette"], base)
    rows = [(None, frames)]
    checks = draw.check_rows(rows, False, {})
    if not all(passed for _, passed, _ in checks):
        raise draw.DrawError("frame check failed, " + "; ".join(
            "{}: {}".format(check_name, detail) for check_name, passed, detail in checks if not passed))
    strip = path.parent / name
    text = draw.frame_data(strip, rows, frame_ms, {}, recipe)
    changed = update(draw.paste_sheet(rows), strip, check)
    changed |= update_text(text, path, check)
    return "changed" if changed else "unchanged"


def main(project, check=False):
    count = dict.fromkeys(("changed", "unchanged", "failed", "skipped"), 0)
    drawn = {}
    for script in python_files(project):
        name = script.relative_to(project).as_posix()
        try:
            lines, defines_draw = inspect(script)
            if not lines and not defines_draw:
                continue
            if not lines:
                status, text = "skipped", "{}: no draw: line, add to its docstring: {}".format(name, FORMAT)
            elif len(lines) > 1:
                raise ValueError("more than one draw: line")
            else:
                status, text = redraw(project, script, lines[0], check, drawn)
        except (Exception, SystemExit) as error:  # one broken script must not stop the batch
            status, text = "failed", "{}: {}".format(name, reason_of(error))
        count[status] += 1
        print(status, text, flush=True)
    # The transition sets come after the drawings, so that they see the new tiles.
    for path in python_files(project, ".json"):
        name = path.relative_to(project).as_posix()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue  # not JSON, so not a set
        if not (isinstance(data, dict) and "image" in data):
            continue
        strip = "frames" in data and "recipe" in data
        if not (strip or "cornerBits" in data):
            continue  # neither a transition set nor a rigged strip
        try:
            if strip:
                status, text = rebuild_strip(path, data, check, drawn), name
            elif "recipe" not in data:
                status = "skipped"
                text = ("{}: no recipe, build the set again with transitions.py to add one "
                        "(see the transition-tiles skill)".format(name))
            else:
                status, text = rebuild(path, data, check, drawn), name
        except (Exception, SystemExit) as error:
            status, text = "failed", "{}: {}".format(name, reason_of(error))
        count[status] += 1
        print(status, text, flush=True)
    print(", ".join("{} {}".format(number, status) for status, number in count.items()))
    return 1 if count["failed"] or (check and count["changed"]) else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("project", type=Path, help="the folder the paths of the draw: lines start from")
    parser.add_argument("--check", action="store_true", help="write nothing, fail when an asset would change")
    arguments = parser.parse_args()
    if not arguments.project.is_dir():
        parser.error("not a folder: {}".format(arguments.project))
    sys.exit(main(arguments.project, arguments.check))
