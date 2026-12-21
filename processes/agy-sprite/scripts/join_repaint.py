"""Repaint the joins of placed pieces with agy: build a masked guide, then cut the result back.

Usage:
  python join_repaint.py guide <spec.json> <guide.png> <prompt.md>
  python join_repaint.py cut <spec.json> <result.png>

The specification:
  {"size": [w, h], "ground": "ground-tile.png",
   "pieces": [{"image": "wall.png", "position": [x, y], "output": "wall.joined.png"}],
   "zones": [{"kind": "side" | "foot" | "top", "box": [x, y, width, height]}]}

`guide` tiles the ground tile over the canvas at x1, places the pieces at their position, paints
each zone in flat magenta (#ff00ff) and writes a prompt stub. `cut` reads agy's result, which must
have the canvas size (it is never resized), and writes each piece at its own canvas size: inside a
zone the colours come from the result, everywhere else, and for every alpha, the piece is unchanged.
"""
import argparse
import json
import sys

from PIL import Image

sys.dont_write_bytecode = True
from scale_guide import work_path

MASK = (255, 0, 255, 255)
KINDS = {
    "side": "the seam between two pieces that stand side by side",
    "foot": "the foot of the piece, where it meets the ground",
    "top": "the top edge of the piece",
}
PROMPT = """Repaint only the magenta (#ff00ff) zones of this image, at its exact size.

The image shows game pieces placed at their real size on the real ground tile. Zones to repaint:
{zones}

Rules:
- Every pixel outside the magenta zones stays exactly as it is.
- Inside a zone, continue the drawing of both sides so that no seam or edge is visible.
- The ground side of a join takes the ground tile's own texture and colours.
- Draw no shadow, no outline and no grass band to hide the join.
- Keep the style and the palette of the pieces. No magenta may remain.
"""


def box_of(value, canvas, what):
    x, y, width, height = value
    if width <= 0 or height <= 0 or x < 0 or y < 0 or x + width > canvas.width or y + height > canvas.height:
        raise ValueError(f"{what} outside canvas: {value}")
    return x, y, x + width, y + height


def read(name):
    with Image.open(work_path(name)) as image:
        return image.convert("RGBA")


def guide(spec):
    canvas = Image.new("RGBA", tuple(spec["size"]))
    tile = read(spec["ground"])
    for y in range(0, canvas.height, tile.height):
        for x in range(0, canvas.width, tile.width):
            canvas.paste(tile, (x, y))
    for piece in spec["pieces"]:
        sprite = read(piece["image"])
        x, y = piece["position"]
        box_of([x, y, sprite.width, sprite.height], canvas, f"piece {piece['image']}")
        canvas.alpha_composite(sprite, (x, y))
    lines = []
    for zone in spec["zones"]:
        if zone["kind"] not in KINDS:
            raise ValueError(f"unsupported zone kind: {zone['kind']}")
        left, top, right, bottom = box_of(zone["box"], canvas, "zone")
        canvas.paste(MASK, (left, top, right, bottom))
        lines.append(f"- {KINDS[zone['kind']]}: x {left} to {right - 1}, y {top} to {bottom - 1}")
    return canvas, PROMPT.format(zones="\n".join(lines))


def cut(spec, result):
    canvas_size = tuple(spec["size"])
    if result.size != canvas_size:
        raise ValueError(f"result is {result.size[0]}x{result.size[1]}, the guide {canvas_size[0]}x{canvas_size[1]}: "
                         "it is never resized")
    canvas = Image.new("RGBA", canvas_size)
    zones = [box_of(zone["box"], canvas, "zone") for zone in spec["zones"]]
    outputs = []
    for piece in spec["pieces"]:
        sprite = read(piece["image"])
        x, y = piece["position"]
        box_of([x, y, sprite.width, sprite.height], canvas, f"piece {piece['image']}")
        pixels, repainted = sprite.load(), result.load()
        for sy in range(sprite.height):
            for sx in range(sprite.width):
                px, py = x + sx, y + sy
                if pixels[sx, sy][3] and any(l <= px < r and t <= py < b for l, t, r, b in zones):
                    pixels[sx, sy] = (*repainted[px, py][:3], pixels[sx, sy][3])
        outputs.append((work_path(piece["output"]), sprite))
    if len({path for path, _ in outputs}) != len(outputs):
        raise ValueError("duplicate output paths")
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    make = sub.add_parser("guide")
    make.add_argument("spec")
    make.add_argument("guide")
    make.add_argument("prompt")
    back = sub.add_parser("cut")
    back.add_argument("spec")
    back.add_argument("result")
    args = parser.parse_args()
    try:
        spec = json.loads(work_path(args.spec).read_text(encoding="utf-8"))
        if args.command == "guide":
            image, prompt = guide(spec)
            image.save(work_path(args.guide), "PNG")
            work_path(args.prompt).write_text(prompt, encoding="utf-8")
        else:
            for path, sprite in cut(spec, read(args.result)):
                sprite.save(path, "PNG")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"{error}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
