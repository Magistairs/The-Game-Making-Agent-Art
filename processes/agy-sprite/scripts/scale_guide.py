"""Draw scale frames and unscaled reference sprites from a JSON guide specification."""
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


def corners(box, image, name):
    """(left, top, right, bottom) of an [x, y, width, height] box that lies inside the image."""
    x, y, width, height = box
    if width <= 0 or height <= 0 or x < 0 or y < 0 or x + width > image.width or y + height > image.height:
        raise ValueError(f"{name}: {box}")
    return x, y, x + width, y + height


def guide(spec):
    scale = spec.get("scale", 1)
    if type(scale) is not int or scale < 1:
        raise ValueError(f"scale must be a whole number of at least 1: {scale}")
    canvas = Image.new("RGBA", tuple(spec["size"]), spec.get("background", "#ff00ff"))
    draw = ImageDraw.Draw(canvas)
    for frame in spec["frames"]:
        left, top, right, bottom = corners(frame["box"], canvas, "frame outside canvas")
        fill = frame.get("fill")
        draw.rectangle((left, top, right - 1, bottom - 1), fill=fill,
                       outline=frame.get("colour", fill or "#ffffff"))
    for reference in spec.get("references", []):
        with Image.open(work_path(reference["image"])) as image:
            sprite = image.convert("RGBA")
        if "crop" in reference:
            sprite = sprite.crop(corners(reference["crop"], sprite, f"crop outside {reference['image']}"))
        x, y = reference["position"]
        if x < 0 or y < 0 or x + sprite.width > canvas.width or y + sprite.height > canvas.height:
            raise ValueError(f"reference outside canvas: {reference['image']}")
        canvas.alpha_composite(sprite, (x, y))
    return canvas.resize((canvas.width * scale, canvas.height * scale), Image.Resampling.NEAREST)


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
