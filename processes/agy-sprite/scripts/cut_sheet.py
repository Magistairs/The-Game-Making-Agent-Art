"""Cut explicit sheet regions, remove magenta, limit colours and place at native size."""
import argparse
import json
import sys

from PIL import Image

sys.dont_write_bytecode = True
from scale_guide import work_path
from sheet import cut_out


def cut(image, part, colours):
    x, y, width, height = part["box"]
    if width <= 0 or height <= 0 or x < 0 or y < 0 or x + width > image.width or y + height > image.height:
        raise ValueError(f"crop outside sheet: {part['box']}")
    subject = cut_out(image.crop((x, y, x + width, y + height)))
    alpha = subject.getchannel("A").point(lambda value: 255 if value >= 128 else 0)
    box = alpha.getbbox()
    if not box:
        raise ValueError(f"empty crop: {part['box']}")
    alpha = alpha.crop(box)
    subject = subject.crop(box)
    # Pixel access with load(): Image.getdata is deprecated (removed in Pillow 14).
    source, mask = subject.load(), alpha.load()
    spots = [(x, y) for y in range(subject.height) for x in range(subject.width) if mask[x, y]]
    strip = Image.new("RGB", (len(spots), 1))
    strip.putdata([source[spot][:3] for spot in spots])
    limited = strip.quantize(colours, dither=Image.Dither.NONE).convert("RGB").load()
    subject.paste((0, 0, 0, 0), (0, 0, subject.width, subject.height))
    for index, spot in enumerate(spots):
        source[spot] = (*limited[index, 0], 255)
    canvas = Image.new("RGBA", tuple(part["size"]))
    if subject.width > canvas.width or subject.height > canvas.height:
        raise ValueError(f"subject {subject.size} does not fit {canvas.size} at native size")
    anchor = part.get("anchor", "bottom-centre")
    if anchor not in ("bottom-centre", "centre"):
        raise ValueError(f"unsupported anchor: {anchor}")
    top = canvas.height - subject.height
    if anchor == "centre":
        top //= 2
    canvas.paste(subject, ((canvas.width - subject.width) // 2, top))
    return canvas


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image")
    parser.add_argument("spec")
    args = parser.parse_args()
    try:
        spec = json.loads(work_path(args.spec).read_text(encoding="utf-8"))
        colours = spec.get("colours", 64)
        if not isinstance(colours, int) or not 1 <= colours <= 256:
            raise ValueError("colours must be an integer from 1 to 256")
        with Image.open(work_path(args.image)) as image:
            outputs = [(work_path(part["output"]), cut(image, part, colours)) for part in spec["parts"]]
        if len({path for path, _ in outputs}) != len(outputs):
            raise ValueError("duplicate output paths")
        for path, sprite in outputs:
            sprite.save(path, "PNG")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"{error}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
