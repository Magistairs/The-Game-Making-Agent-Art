"""Shapes and flat shadows that several scripts of this folder share. Drawn with Pillow 13.0.0.

A module, not a drawing script: the scripts import it.
"""
from PIL import Image, ImageChops, ImageColor

from turntable import Model, Part, render


def section(y, half, low, high):
    """The outline of the body at this y: eight (x, y, z) points, from the belly and around."""
    cut = 0.3 * half
    return [(x, y, z) for x, z in ((-half + cut, low), (half - cut, low), (half, low + cut), (half, high - cut),
                                   (half - cut, high), (-half + cut, high), (-half, high - cut), (-half, low + cut))]


def face(a, b, j):
    """The face between two outlines that starts at their point j."""
    k = (j + 1) % 8
    return [a[j], a[k], b[k], b[j]]


def walls(x0, x1, y0, y1, z0, z1):
    """The four walls and the top of a box, each from its bottom left corner as seen from outside."""
    return {"front": [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)],
            "back": [(x1, y0, z0), (x0, y0, z0), (x0, y0, z1), (x1, y0, z1)],
            "right": [(x1, y1, z0), (x1, y0, z0), (x1, y0, z1), (x1, y1, z1)],
            "left": [(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)],
            "top": [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]}


def flatten(model):
    """A copy of the model laid flat on the ground."""
    flat = Model()
    flat.parts = [Part([[(x, y, z * 0.03) for x, y, z in points] for points in part.faces], part.material)
                  for part in model.parts]
    return flat


def flat_shadow(palette, size, origin, direction, pitch, *layers):
    """The shadow of flat models, in the colour of the cast shadows. Each layer is (model, share),
    with share how dark it is; where layers overlap, the darkest one wins."""
    tint = ImageColor.getrgb(palette["ground_shadow"])
    alpha = Image.new("L", size)
    for model, share in layers:
        shape = render(model, palette, size, origin, direction, pitch=pitch, shadow=0, ink=0).getchannel("A")
        alpha = ImageChops.lighter(alpha, shape.point(lambda value: round(value * tint[3] / 255 * share)))
    image = Image.new("RGBA", size, tint[:3] + (0,))
    image.putalpha(alpha)
    return image
