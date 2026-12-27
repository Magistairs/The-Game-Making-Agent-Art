"""Example drawing script: a 64x64 character with an orb. Drawn with Pillow 12.3.0.

Re-run from this folder, with the .venv Python:
    python ../../../processes/code-drawn/scripts/draw.py character.py palette.json character.png
"""
from PIL import Image, ImageChops, ImageFilter
from draw_helpers import band, mask

SIZE = 64
SCALE = 4  # drawn SCALE times bigger then reduced, since ImageDraw does not anti-alias
OUTLINE = 8  # silhouette outline, in drawing pixels
INNER = 4  # lines between parts
DEPTH = 20  # shade band of a large part
THIN = 12  # shade band of a thin part


def silhouette(masks):
    """The union of the masks, grown by the outline width."""
    union = masks[0]
    for part in masks[1:]:
        union = ImageChops.lighter(union, part)
    return union.filter(ImageFilter.MaxFilter(2 * OUTLINE + 1))


def glaze(image, colour, part):
    """A translucent colour, on its own layer so that it blends with what is below."""
    layer = Image.new("RGBA", image.size)
    layer.paste(colour, mask=part)
    image.alpha_composite(layer)


def draw(palette):
    image = Image.new("RGBA", (SIZE * SCALE, SIZE * SCALE))  # transparent
    # Back to front: (mask, colour name, shade depth). A depth of 0 is a flat detail.
    parts = [
        (mask(image.size, "rounded_rectangle", (92, 180, 120, 232), radius=10), "boot", THIN),
        (mask(image.size, "rounded_rectangle", (136, 180, 164, 232), radius=10), "boot", THIN),
        (mask(image.size, "rounded_rectangle", (56, 128, 92, 188), radius=16), "tunic", THIN),
        (mask(image.size, "ellipse", (58, 170, 86, 198)), "skin", THIN),
        (mask(image.size, "rounded_rectangle", (78, 120, 178, 204), radius=30), "tunic", DEPTH),
        (mask(image.size, "rectangle", (80, 172, 176, 186)), "boot", THIN),
        (mask(image.size, "ellipse", (64, 32, 192, 146)), "skin", DEPTH),
        (mask(image.size, "chord", (60, 22, 196, 134), start=180, end=360), "hair", DEPTH),
        (mask(image.size, "polygon", [(108, 34), (148, 12), (142, 36)]), "hair", THIN),
        (mask(image.size, "ellipse", (98, 88, 114, 112)), "outline", 0),
        (mask(image.size, "ellipse", (142, 88, 158, 112)), "outline", 0),
        (mask(image.size, "ellipse", (101, 92, 108, 99)), "shine", 0),
        (mask(image.size, "ellipse", (145, 92, 152, 99)), "shine", 0),
        (mask(image.size, "chord", (114, 108, 142, 130), start=0, end=180), "outline", 0),
        (mask(image.size, "rounded_rectangle", (160, 134, 212, 160), radius=13), "tunic", THIN),
        (mask(image.size, "ellipse", (198, 130, 228, 162)), "skin", THIN),
        (mask(image.size, "ellipse", (198, 100, 232, 134)), "gold", THIN),
    ]
    glaze(image, palette["shadow"], mask(image.size, "ellipse", (52, 218, 204, 250)))
    # Not the orb, the last part: a thick outline under its glow would turn the glow muddy.
    image.paste(palette["outline"], mask=silhouette([part for part, _, _ in parts[:-1]]))
    for part, colour, depth in parts:
        image.paste(palette[colour], mask=part)
        if depth:
            image.paste(palette[colour + "_shade"], mask=band(part, -depth))  # bottom right
            image.paste(palette[colour + "_light"], mask=band(part, depth // 2))  # top left
            inner = ImageChops.subtract(part, part.filter(ImageFilter.MinFilter(2 * INNER + 1)))
            image.paste(palette["outline"], mask=inner)
    orb = parts[-1][0]
    halo = mask(image.size, "ellipse", (184, 86, 246, 148))
    glaze(image, palette["glow"], ImageChops.subtract(halo, orb))  # around the orb, not on it
    return image.reduce(SCALE)
