"""Draw empty scale frames and unscaled reference sprites from a JSON guide specification."""
import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw


def work_path(name):
    path = Path(name).resolve()
    if not path.is_relative_to(Path.cwd().resolve()):
        raise ValueError(f"path is outside the project: {name}")
    return path


def guide(spec):
    canvas = Image.new("RGBA", tuple(spec["size"]), spec.get("background", "#ff00ff"))
    draw = ImageDraw.Draw(canvas)
    for frame in spec["frames"]:
        x, y, width, height = frame["box"]
        if width <= 0 or height <= 0 or x < 0 or y < 0 or x + width > canvas.width or y + height > canvas.height:
            raise ValueError(f"frame outside canvas: {frame['box']}")
        draw.rectangle((x, y, x + width - 1, y + height - 1), outline=frame.get("colour", "#ffffff"))
    for reference in spec.get("references", []):
        with Image.open(work_path(reference["image"])) as image:
            sprite = image.convert("RGBA")
        x, y = reference["position"]
        if x < 0 or y < 0 or x + sprite.width > canvas.width or y + sprite.height > canvas.height:
            raise ValueError(f"reference outside canvas: {reference['image']}")
        canvas.alpha_composite(sprite, (x, y))
    return canvas


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec")
    parser.add_argument("output")
    args = parser.parse_args()
    try:
        spec = json.loads(work_path(args.spec).read_text(encoding="utf-8"))
        guide(spec).save(work_path(args.output), "PNG")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"{error}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
