"""Builds a mock-up of a game screen from a project's tiles and objects at their real size.

Usage: python scene.py <contract.json> <scene.json> <output.png> [--scale N]

The scene file names the tiles, the map and the objects (docs/style-contract.md). Writes the
picture and prints one line per object: file, kind, drawn height in pixels and game units.

Exit codes:
  0  picture written
  2  usage error: bad arguments, invalid contract or scene, undecided unit or anchor of an
     object's kind, unreadable file, or output that cannot be written
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # the imports below would otherwise write __pycache__

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import asset_data
import check_asset
from check_asset import UsageError, style
from contact_sheet import positive


def read_scene(path):
    """(tiles, map rows, objects) of a scene file whose form and map are checked."""
    scene = check_asset.read_json(path, "the scene")
    if not isinstance(scene, dict) or set(scene) != {"tiles", "map", "objects"}:
        raise UsageError(f"{path}: the scene must be an object with tiles, map and objects")
    tiles, rows, objects = scene["tiles"], scene["map"], scene["objects"]
    if not isinstance(tiles, dict) or not all(
            len(key) == 1 and (isinstance(value, str) or (
                isinstance(value, dict) and set(value) == {"file", "tile"}
                and isinstance(value["file"], str) and type(value["tile"]) is int))
            for key, value in tiles.items()):
        raise UsageError('tiles: must be an object of one character to a PNG path or to '
                         '{"file": a PNG path, "tile": a number}')
    if not (isinstance(rows, list) and rows and all(isinstance(row, str) and row for row in rows)):
        raise UsageError("map: must be a list of strings, none of them empty")
    for number, row in enumerate(rows):
        if len(row) != len(rows[0]):
            raise UsageError(f"map: row {number} has {len(row)} cells, row 0 has {len(rows[0])}")
        for character in row:
            if character not in tiles:
                raise UsageError(f"map: row {number} has the unknown tile character {character!a}")
    if not isinstance(objects, list) or not all(
            isinstance(entry, dict) and set(entry) == {"file", "kind", "cell"}
            and isinstance(entry["file"], str) and isinstance(entry["kind"], str)
            and isinstance(entry["cell"], list) and len(entry["cell"]) == 2
            and all(type(number) is int for number in entry["cell"]) for entry in objects):
        raise UsageError('objects: must be a list of {"file", "kind", "cell": [column, row]}')
    for number, entry in enumerate(objects):
        column, row = entry["cell"]
        if not (0 <= column < len(rows[0]) and 0 <= row < len(rows)):
            raise UsageError(f"objects[{number}]: cell [{column}, {row}] is outside the "
                             f"{len(rows[0])}x{len(rows)} map")
    return tiles, rows, objects


def read_tile(folder, entry, unit):
    """The unit x unit image of a tile: a whole PNG, or one tile of a sheet."""
    path = folder / (entry if isinstance(entry, str) else entry["file"])
    image = check_asset.read_asset(path)
    if not isinstance(entry, str):
        data_path = path.with_suffix(".json")
        data = check_asset.read_json(data_path, "the sheet's data file")
        side, columns = (data.get(key) if isinstance(data, dict) else None
                         for key in ("tileSize", "columns"))
        if not (type(side) is int and type(columns) is int and side > 0 and columns > 0):
            raise UsageError(f"{data_path}: tileSize and columns must be whole numbers above 0")
        count = columns * (image.height // side)
        number = entry["tile"]
        if columns * side > image.width or not 0 <= number < count:
            raise UsageError(f"{path}: tile {number} is outside the sheet, which has "
                             f"{count} tiles (0 to {count - 1})")
        row, column = divmod(number, columns)
        image = image.crop((column * side, row * side, (column + 1) * side, (row + 1) * side))
    if image.size != (unit, unit):
        raise UsageError(f"{path}: the tile is {image.width}x{image.height}, the contract's "
                         f"unit needs {unit}x{unit}")
    return image.convert("RGBA")


def read_object(path, anchor_rule):
    """(frame to draw, its anchor, height of its opaque box) of an asset or a strip."""
    image = check_asset.read_asset(path)
    data_path = path.with_suffix(".json")
    data = (check_asset.read_json(data_path, "the existing data file")
            if data_path.exists() else None)
    if not (isinstance(data, dict) and "image" in data):  # none, or another file such as a palette
        data = {}
    strip = asset_data.strip_of(data_path, data, image)
    measured = asset_data.describe(image, str(path), anchor_rule, strip)
    anchor = data.get("anchor", measured["anchor"])
    if not (isinstance(anchor, list) and len(anchor) == 2 and all(type(n) is int for n in anchor)):
        raise UsageError(f"{data_path}: anchor must be two whole numbers [x, y]")
    frame = image.convert("RGBA")
    if strip:
        frame = frame.crop((0, 0, strip["frameWidth"], strip["frameHeight"]))
    return frame, anchor, measured["box"][3] - measured["box"][1]


def build(contract, scene_path):
    """The picture at scale 1 and one report line per object."""
    check_asset.require(contract, "unit")
    tiles, rows, objects = read_scene(scene_path)
    folder, unit = scene_path.parent, contract["unit"]
    images = {key: read_tile(folder, entry, unit) for key, entry in tiles.items()}
    placed, lines = [], []
    for entry in objects:
        anchor_rule = check_asset.kind_of(contract, entry["kind"])["anchor"]
        check_asset.require(contract, style.kind_field(entry["kind"], "anchor"))
        frame, (anchor_x, anchor_y), height = read_object(folder / entry["file"], anchor_rule)
        column, row = entry["cell"]
        # The pixel of the map the anchor goes on: the cell's middle or its lowest row.
        x = column * unit + unit // 2
        y = row * unit + (unit - 1 if anchor_rule == "bottom-centre" else unit // 2)
        placed.append((y, x, frame, (x - anchor_x, y - anchor_y)))
        lines.append(f"{style.shown(entry['file'])} {style.shown(entry['kind'])}: {height} px, "
                     f"{height / unit:.2f} units")

    picture = Image.new("RGBA", (len(rows[0]) * unit, len(rows) * unit))
    for row, cells in enumerate(rows):
        for column, character in enumerate(cells):
            picture.paste(images[character], (column * unit, row * unit))
    # sorted() is stable: objects at the same point keep the list order.
    for _, _, frame, corner in sorted(placed, key=lambda item: item[:2]):
        layer = Image.new("RGBA", picture.size)
        layer.paste(frame, corner)  # paste clips what leaves the picture
        picture = Image.alpha_composite(picture, layer)
    return picture, lines


def main(argv=None):
    parser = asset_data.Parser(description=__doc__.splitlines()[0])
    parser.add_argument("contract", type=Path)
    parser.add_argument("scene", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--scale", type=positive, default=1, help="enlargement of the picture (1)")
    arguments = parser.parse_args(argv)
    try:
        contract, _ = check_asset.read_contract(arguments.contract)
        picture, lines = build(contract, arguments.scene)
        picture = picture.resize((picture.width * arguments.scale, picture.height * arguments.scale),
                                 Image.Resampling.NEAREST)
        try:
            arguments.output.parent.mkdir(parents=True, exist_ok=True)
            picture.save(arguments.output, "PNG")
        except OSError as error:
            raise UsageError(
                f"{arguments.output}: cannot write ({error.strerror or error})") from None
    except UsageError as error:
        print(style.shown(str(error)), file=sys.stderr)
        return 2
    for line in lines:
        print(line)
    return 0


if __name__ == "__main__":
    # A Windows pipe may not encode every file or kind name: escape it rather than crash.
    sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
