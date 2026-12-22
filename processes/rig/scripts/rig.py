"""Poses a drawn character cut into rigid parts and writes the animation strip.

Usage: python rig.py <base.png> <rig.json> <poses.json> <palette.json> <out.png>
                     [--preview <file.gif|png>] [--scale N] [--ground "#rrggbb"]

base.png holds the parts, drawn without the outline, in palette colours only. The rig file:

  {"size": [w, h],                              size of a frame
   "outline": {"colour": "ink", "width": 1},    added around each posed frame, or null
   "parts": [{"name": "shin", "rect": [x, y, w, h],   the part's rectangle in base.png
              "pivot": [x, y],                  its joint, in base.png
              "at": [x, y],                     where that joint is in the frame at rest
              "parent": "thigh",                or null
              "order": 3,                       drawn from the smallest order to the largest
              "end": [x, y], "bend": 1,         optional, on the lower part of a two-bone limb
              "looks": [{"rect": [x, y, w, h], "pivot": [x, y]}]}]}  other drawings of the part

A position is that of a pixel, from 0 at the top left; a half falls between two pixels. "end" is
the point of base.png that a target of the poses puts somewhere (a sole, a hand); "bend" is 1
when the lower part turns clockwise from the upper one (the knee of a figure facing right), -1
the other way. The pose file:

  {"frameMs": 120,                              100 when absent
   "frames": [{"angles": {"thigh": -20},        degrees, clockwise, from the parent; 0 when absent
               "targets": {"shin": [x, y]},     in the frame: solves the shin and its parent
               "looks": {"foot": 2},            draws the part as its look 2 (0: its own rect), upright
               "offset": [0, 1]}]}              moves the parts without a parent

Rotation samples the nearest pixel. In each frame, an enclosed transparent region of 1 to 4
pixels takes the edge colour of the parent part of the nearest joint, then the outline is added.
The strip and its <out>.json are those of draw.py, and the same frame checks apply: nothing is
written when one fails. The .json file also holds a "recipe": the paths of the base drawing, the
rig, the poses and the palette, relative to that file, from which redraw.py builds the strip again.

Exit codes:
  0  strip written
  1  a frame check failed (listed on stdout)
  2  usage error: bad arguments, unreadable or invalid file, off-palette base drawing, a part
     that leaves the frame or a target out of reach, an input on another Windows drive than
     the output
"""
import argparse
import math
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # the imports below would otherwise write __pycache__

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "setup" / "scripts"))
import check_asset
import check_frames  # also makes draw.py importable
import draw
from check_asset import UsageError, style

REACH_SLACK = 0.5  # pixels beyond its reach at which a target still counts as reached
ROUNDING = 6  # decimals kept of a source position, so that every system picks the same pixel
RECIPE_KEYS = ("base", "rig", "poses", "palette")  # the inputs of a strip, as in its "recipe"
PART_FIELDS = ("name", "rect", "pivot", "at", "parent", "order")


def require(passed, problem):
    if not passed:
        raise UsageError(problem)


def fields(value, where, required, optional=()):
    require(isinstance(value, dict), f"{where}: must be a JSON object")
    for key in required:
        require(key in value, f"{where}: missing field {key!a}")
    for key in value:
        require(key in required or key in optional, f"{where}: unknown field {key!a}")


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def pair(value, where):
    require(isinstance(value, list) and len(value) == 2 and all(map(number, value)),
            f"{where}: must be [x, y]")
    return value


def rect_inside(rect, base, where):
    require(isinstance(rect, list) and len(rect) == 4 and all(style.whole(v, 0) for v in rect)
            and rect[2] and rect[3] and rect[0] + rect[2] <= base.width
            and rect[1] + rect[3] <= base.height,
            f"{where}: rect must be [x, y, width, height] inside the "
            f"{base.width}x{base.height} base drawing")


def read_rig(path, base, palette):
    """The frame size, the outline (RGBA, width) and the parts by name, in the file's order."""
    data = check_asset.read_json(path, "the rig")
    fields(data, path, ("size", "outline", "parts"))
    size = data["size"]
    require(isinstance(size, list) and len(size) == 2 and all(style.whole(v, 1) for v in size),
            f"{path}: size must be [width, height]")
    outline = (None, 0)
    if data["outline"] is not None:
        fields(data["outline"], f"{path}: outline", ("colour", "width"))
        colour, width = data["outline"]["colour"], data["outline"]["width"]
        require(isinstance(colour, str) and colour in palette,
                f"{path}: outline colour {colour!a} is not in the palette")
        require(style.whole(width, 1), f"{path}: outline width must be 1 or more")
        value = bytes.fromhex(palette[colour][1:])
        outline = (tuple(value) if len(value) == 4 else (*value, 255), width)
    require(isinstance(data["parts"], list) and data["parts"], f"{path}: parts must be a list")
    parts = {}
    for index, part in enumerate(data["parts"]):
        where = f"{path}: parts[{index}]"
        fields(part, where, PART_FIELDS, ("end", "bend", "looks"))
        name = part["name"]
        require(isinstance(name, str) and name and name not in parts,
                f"{where}: name must be a new, non-empty string")
        rect_inside(part["rect"], base, where)
        pair(part["pivot"], f"{where}: pivot")
        looks = part.get("looks", [])
        require(isinstance(looks, list), f"{where}: looks must be a list")
        for number_, look in enumerate(looks, 1):
            fields(look, f"{where}: look {number_}", ("rect", "pivot"))
            rect_inside(look["rect"], base, f"{where}: look {number_}")
            pair(look["pivot"], f"{where}: look {number_}: pivot")
        pair(part["at"], f"{where}: at")
        require(type(part["order"]) is int, f"{where}: order must be a whole number")
        require(("end" in part) == ("bend" in part), f"{where}: end and bend go together")
        if "end" in part:
            pair(part["end"], f"{where}: end")
            require(part["bend"] in (1, -1), f"{where}: bend must be 1 or -1")
            require(part["parent"] is not None, f"{where}: a part with an end needs a parent")
        parts[name] = part
    for name, part in parts.items():
        seen = {name}
        while part["parent"] is not None:
            parent = part["parent"]
            require(isinstance(parent, str) and parent in parts and parent not in seen,
                    f"{path}: part {name!a}: its parents must be parts, without a loop")
            seen.add(parent)
            part = parts[parent]
    for name, part in parts.items():
        if "end" in part:
            require(part["at"] != parts[part["parent"]]["at"] and part["end"] != part["pivot"],
                    f"{path}: part {name!a}: a bone of its limb has no length")
    return size, outline, parts


def read_poses(path, parts):
    """The frame duration and the (offset, angles, targets) of each frame."""
    data = check_asset.read_json(path, "the poses")
    fields(data, path, ("frames",), ("frameMs",))
    frame_ms = data.get("frameMs", draw.FRAME_MS)
    require(style.whole(frame_ms, 1), f"{path}: frameMs must be a whole number of at least 1")
    require(isinstance(data["frames"], list) and len(data["frames"]) >= 2,
            f"{path}: frames must be a list of at least 2 poses")
    poses = []
    for index, pose in enumerate(data["frames"]):
        where = f"{path}: frame {index}"
        fields(pose, where, (), ("offset", "angles", "targets", "looks"))
        offset = pair(pose.get("offset", [0, 0]), f"{where}: offset")
        angles, targets = pose.get("angles", {}), pose.get("targets", {})
        looks = pose.get("looks", {})
        for key, given in (("angles", angles), ("targets", targets), ("looks", looks)):
            require(isinstance(given, dict), f"{where}: {key} must be a JSON object")
            for name in given:
                require(name in parts, f"{where}: {key} names an unknown part {name!a}")
        require(all(map(number, angles.values())), f"{where}: an angle must be a number")
        solved = []
        for name, target in targets.items():
            require("end" in parts[name], f"{where}: part {name!a} has a target but no end")
            pair(target, f"{where}: target of {name!a}")
            solved += [name, parts[name]["parent"]]
        require(len(set(solved)) == len(solved), f"{where}: two targets move the same part")
        for name in solved:
            require(name not in angles, f"{where}: part {name!a} has an angle and a target")
        for name, look in looks.items():
            require(type(look) is int and 0 <= look <= len(parts[name].get("looks", [])),
                    f"{where}: look of {name!a} must be 0 or the number of one of its looks")
            require(name not in angles and name not in solved,
                    f"{where}: part {name!a} has a look and an angle or a target")
        poses.append((offset, angles, targets, looks))
    return frame_ms, poses


def turn(x, y, degrees):
    """The vector turned clockwise on the screen (y goes down)."""
    cos, sin = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return x * cos - y * sin, x * sin + y * cos


def direction(x, y):
    return math.degrees(math.atan2(y, x))


def solve(shoulder, target, upper, lower):
    """The frame angles of the two parts of a limb that put the end of the lower one on target."""
    bone = (lower["at"][0] - upper["at"][0], lower["at"][1] - upper["at"][1])
    rest = (lower["end"][0] - lower["pivot"][0], lower["end"][1] - lower["pivot"][1])
    first, second = math.hypot(*bone), math.hypot(*rest)
    across, down = target[0] - shoulder[0], target[1] - shoulder[1]
    distance = math.hypot(across, down)
    near, far = abs(first - second), first + second
    require(near - REACH_SLACK <= distance <= far + REACH_SLACK,
            f"part {lower['name']!a} cannot reach {target}: it is {distance:.1f} pixels from the limb's joint, "
            f"which reaches {near:.1f} to {far:.1f}")
    distance = max(min(distance, far), near, 1e-9)
    cosine = (first ** 2 + distance ** 2 - second ** 2) / (2 * first * distance)
    upper_way = direction(across, down) - lower["bend"] * math.degrees(
        math.acos(max(-1.0, min(1.0, cosine))))
    elbow = turn(first, 0, upper_way)
    lower_way = direction(across - elbow[0], down - elbow[1])
    return upper_way - direction(*bone), lower_way - direction(*rest)


def place(parts, pose):
    """{name: (angle, x, y)}: the turn of each part and the frame position of its pivot."""
    offset, angles, targets, looks = pose
    limbs = {parts[name]["parent"]: name for name in targets}
    placed, solved = {}, {}

    def one(name):
        if name in placed:
            return placed[name]
        part = parts[name]
        parent = part["parent"]
        if parent is None:
            angle, x, y = 0, part["at"][0] + offset[0], part["at"][1] + offset[1]
        else:
            angle, x, y = one(parent)
            step = turn(part["at"][0] - parts[parent]["at"][0],
                        part["at"][1] - parts[parent]["at"][1], angle)
            x, y = x + step[0], y + step[1]
        if name in limbs:
            lower = limbs[name]
            angle, solved[lower] = solve((x, y), targets[lower], part, parts[lower])
        else:
            angle = solved.get(name, angle + angles.get(name, 0))
        if name in looks:  # a drawn look is upright
            angle = 0
        placed[name] = (angle, x, y)
        return placed[name]

    for name in parts:
        one(name)
    return placed


def posed_pixels(base, part, position):
    """{(x, y): RGBA} of the frame pixels the part covers, by nearest-neighbour sampling."""
    angle, x, y = position
    left, top, width, height = part["rect"]
    pivot_x, pivot_y = part["pivot"]
    corners = [turn(cx - pivot_x - 0.5, cy - pivot_y - 0.5, angle)
               for cx in (left, left + width) for cy in (top, top + height)]
    xs, ys = [x + 0.5 + cx for cx, _ in corners], [y + 0.5 + cy for _, cy in corners]
    source = base.load()
    pixels = {}
    for row in range(math.floor(min(ys)), math.ceil(max(ys))):
        for column in range(math.floor(min(xs)), math.ceil(max(xs))):
            back = turn(column - x, row - y, -angle)  # both pixel centres: the halves cancel
            u = math.floor(round(back[0] + pivot_x + 0.5, ROUNDING))
            v = math.floor(round(back[1] + pivot_y + 0.5, ROUNDING))
            if left <= u < left + width and top <= v < top + height and source[u, v][3]:
                pixels[column, row] = source[u, v]
    return pixels


def with_look(part, number_):
    """The part drawn as its look number_ (0: its own drawing)."""
    return part if number_ == 0 else {**part, **part["looks"][number_ - 1]}


def small_holes(canvas, size):
    return check_frames.holes(canvas, *size, check_frames.HOLE_PIXELS)


def fill_joints(canvas, size, parts, placed, layers):
    """Gives each small hole the edge colour of the parent part of the nearest joint."""
    joints = [name for name, part in parts.items() if part["parent"] is not None]
    if not joints:
        return
    for hole in list(small_holes(canvas, size)):
        joint = min(joints, key=lambda name: math.dist(placed[name][1:], hole[0]))
        layer = layers[parts[joint]["parent"]]
        edge = [(x, y) for x, y in layer
                if any((x + dx, y + dy) not in layer for dx, dy in check_frames.SIDES)]
        for cell in hole:
            if edge:
                nearest = min(edge, key=lambda p: (math.dist(p, cell), p[1], p[0]))
                canvas[cell] = layer[nearest]


def add_outline(canvas, size, colour, width):
    """Grows the figure by width pixels of the outline colour, without the corner pixels."""
    for _ in range(width):
        grown = {(x + dx, y + dy) for x, y in canvas for dx, dy in check_frames.SIDES} - canvas.keys()
        canvas.update({(x, y): colour for x, y in grown if 0 <= x < size[0] and 0 <= y < size[1]})
    for hole in list(small_holes(canvas, size)):  # pockets the outline has closed
        canvas.update({cell: colour for cell in hole})


def pose_frame(base, size, outline, parts, pose):
    """The RGBA image of one pose."""
    colour, width = outline
    placed = place(parts, pose)
    layers = {name: posed_pixels(base, with_look(part, pose[3].get(name, 0)), placed[name])
              for name, part in parts.items()}
    canvas = {}
    for name in sorted(parts, key=lambda name: parts[name]["order"]):  # ties: the file's order
        require(all(width <= x < size[0] - width and width <= y < size[1] - width
                    for x, y in layers[name]),
                f"part {name!a} leaves the {size[0]}x{size[1]} frame")
        canvas.update(layers[name])
    fill_joints(canvas, size, parts, placed, layers)
    if width:
        add_outline(canvas, size, colour, width)
    frame = Image.new("RGBA", tuple(size))
    pixels = frame.load()
    for cell, value in canvas.items():
        pixels[cell] = value
    return frame


def render(base_path, rig_path, poses_path, palette_path, base=None):
    """The frames and their duration in ms. `base` is the base drawing when it is not the file's
    (redraw.py gives the one it has just drawn)."""
    palette = draw.load_palette(palette_path)
    base = (check_asset.read_asset(base_path) if base is None else base).convert("RGBA")
    off = draw.off_palette(base, palette)
    if off:
        rgb, (count, position) = next(iter(off.items()))
        raise UsageError(f"{base_path}: off-palette colour #{bytes(rgb).hex()}, "
                         f"{draw.plural(count)}, first at {position}")
    size, outline, parts = read_rig(rig_path, base, palette)
    frame_ms, poses = read_poses(poses_path, parts)
    frames = []
    for index, pose in enumerate(poses):
        try:
            frames.append(pose_frame(base, size, outline, parts, pose))
        except UsageError as error:
            raise UsageError(f"frame {index}: {error}") from None
    return frames, frame_ms


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("base", "rig", "poses", "palette", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--preview", type=Path,
                        help="also write the strip enlarged; a .gif file animates the frames")
    parser.add_argument("--scale", type=draw.positive, default=8, help="enlargement of the preview (8)")
    parser.add_argument("--ground", type=draw.ground_colour,
                        help='background of the preview, "#rrggbb" (required for a GIF)')
    arguments = parser.parse_args(argv)
    gif = arguments.preview is not None and arguments.preview.suffix.lower() == ".gif"
    if gif and arguments.ground is None:
        parser.error('--ground "#rrggbb" is required with a GIF preview')
    try:  # relative to the data file, which is next to the strip
        recipe = {key: Path(os.path.relpath(getattr(arguments, key), arguments.output.parent)).as_posix()
                  for key in RECIPE_KEYS}
    except ValueError:  # another drive on Windows
        print("an input and the output are on different drives: no relative path for the recipe",
              file=sys.stderr)
        return 2
    try:
        frames, frame_ms = render(arguments.base, arguments.rig, arguments.poses, arguments.palette)
    except (UsageError, draw.DrawError) as error:
        print(style.shown(str(error)), file=sys.stderr)
        return 2
    rows = [(None, frames)]
    checks = draw.check_rows(rows, False, {})
    for name, passed, detail in checks:
        print("{} {}: {}".format("ok  " if passed else "FAIL", name, detail))
    if not all(passed for _, passed, _ in checks):
        return 1
    draw.write_outputs(draw.paste_sheet(rows), rows, frame_ms, {}, arguments.output,
                       arguments.preview, arguments.scale, gif, arguments.ground, recipe=recipe)
    return 0


if __name__ == "__main__":
    sys.exit(main())
