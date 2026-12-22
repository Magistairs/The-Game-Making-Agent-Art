"""Draws a subject described once as volumes, in any direction, seen from above or in isometric view.

A module for drawing scripts, not a command: a script run by draw.py or redraw.py imports it.

    from turntable import Model, render

    MODEL = Model()
    MODEL.box(-8, 8, -14, 14, 0, 9, "hull")
    VARIANTS = {"direction": [360 * i / 16 for i in range(16)]}

    def draw(palette, direction):
        return render(MODEL, palette, (64, 64), (32, 38), direction)

Model space: x to the subject's right, y forwards, z up, in pixels of the final image.
Ground space: X east (screen right), Y south (screen down), Z up. The camera looks north and
down; `pitch` is its angle above the ground: 90 straight down, 55 a usual top-down game, 30 the
2:1 tiles of an isometric game. `angle` turns the subject clockwise on the ground, in degrees:
0 faces east, 90 south, as atan2(dy, dx) of a move on the screen.

A model is a list of convex volumes (Part), each of one material, a colour name of the palette.
A face gets one of five flat tones from the light it receives; the light is fixed on the ground,
so it stays on the same side while the subject turns. The palette also gives `light` and `shadow`
(the tints of the lit and the unlit tones), `ink` (the silhouette outline), `ink_tint` (multiplied
with a face's colour for its edges) and `ground_shadow` ("#rrggbbaa", the cast shadow).

Parts are drawn from the farthest to the nearest. Two parts that do not cross are split by the
plane of a face of one of them, and the side of that plane the camera is on says which is in
front. Parts that cross have no right order: keep each volume outside the others (touching is
fine), and split a concave shape into convex parts.

A part that turns on its own (a turret on its hull) is another model on another sheet, rendered
with the same origin and without cast shadow, which the game draws over the first.
The guide is ../turntable.md.
"""
import math

from PIL import Image, ImageColor, ImageDraw, ImageFilter

# The light a face receives (-1 to 1) from which each of the four lighter tones starts.
TONE_CUTS = (0.15, 0.42, 0.62, 0.9)


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def unit(a):
    length = math.sqrt(dot(a, a)) or 1.0
    return (a[0] / length, a[1] / length, a[2] / length)


def mean(points):
    count = len(points)
    return tuple(sum(point[i] for point in points) / count for i in range(3))


def normal_of(points):
    """The normal of a flat polygon (Newell's method), whichever way it is wound."""
    nx = ny = nz = 0.0
    for a, b in zip(points, points[1:] + points[:1]):
        nx += (a[1] - b[1]) * (a[2] + b[2])
        ny += (a[2] - b[2]) * (a[0] + b[0])
        nz += (a[0] - b[0]) * (a[1] + b[1])
    return unit((nx, ny, nz))


def away(points, centre):
    """The normal of the polygon that points away from this centre."""
    normal = normal_of(points)
    if dot(sub(mean(points), centre), normal) >= 0:
        return normal
    return (-normal[0], -normal[1], -normal[2])


class Part:
    """One convex volume of one material, with marks painted on its faces."""

    def __init__(self, faces, material):
        self.faces = [list(face) for face in faces]
        self.material = material
        self.centre = mean([point for face in self.faces for point in face])
        self.normals = [away(face, self.centre) for face in self.faces]
        self.marks = []

    def mark(self, points, colour, flat=False):
        """A flat shape on a face (a window, a stripe): it shows when that side of the part does.

        It takes the tone of the face, or keeps its palette colour with `flat` (a lamp, a glint).
        """
        points = list(points)
        self.marks.append(("fill", points, colour, flat, away(points, self.centre)))
        return self

    def line(self, points, colour, width=1.0, facing=None):
        """A line through the points, `width` pixels wide.

        With `facing`, three points or more of the face it lies on, it shows only when that side
        of the part does; without, always (an aerial).
        """
        normal = away(list(facing), self.centre) if facing else None
        self.marks.append(("line", list(points), colour, width, normal))
        return self


class Model:
    """The parts of a subject. Every method adds one part and returns it, to put marks on it."""

    def __init__(self):
        self.parts = []

    def rings(self, rings, material):
        """A volume through rings of the same number of (x, y, z) points, closed at both ends."""
        rings = [list(ring) for ring in rings]
        faces = [rings[0], rings[-1]]
        for low, high in zip(rings, rings[1:]):
            count = len(low)
            for j in range(count):
                k = (j + 1) % count
                faces.append([low[j], low[k], high[k], high[j]])
        part = Part(faces, material)
        self.parts.append(part)
        return part

    def stack(self, sections, material):
        """Outlines given as (z, [(x, y), ...]) from the bottom to the top: a body, a sloped bonnet."""
        return self.rings([[(x, y, z) for x, y in outline] for z, outline in sections], material)

    def box(self, x0, x1, y0, y1, z0, z1, material, chamfer=0.0):
        """A box; `chamfer` cuts its top edges by this many pixels."""
        sections = [(z0, rect(x0, x1, y0, y1))]
        if chamfer:
            sections += [(z1 - chamfer, rect(x0, x1, y0, y1)),
                         (z1, rect(x0 + chamfer, x1 - chamfer, y0 + chamfer, y1 - chamfer))]
        else:
            sections.append((z1, rect(x0, x1, y0, y1)))
        return self.stack(sections, material)

    def wheel(self, x0, x1, y, z, radius, material, sides=14, bevel=1.2):
        """A wheel on an axle along x, from x0 to x1, its centre at (y, z)."""
        def ring(x, r):
            return [(x, y + r * math.cos(2 * math.pi * i / sides), z + r * math.sin(2 * math.pi * i / sides))
                    for i in range(sides)]
        return self.rings([ring(x0, radius - bevel), ring(x0 + bevel, radius),
                           ring(x1 - bevel, radius), ring(x1, radius - bevel)], material)

    def drum(self, x, y, z0, z1, radius, material, sides=10, chamfer=0.0):
        """An upright cylinder: a barrel, a turret, a chimney."""
        sections = [(z0, circle(x, y, radius, sides))]
        if chamfer:
            sections += [(z1 - chamfer, circle(x, y, radius, sides)),
                         (z1, circle(x, y, radius - chamfer, sides))]
        else:
            sections.append((z1, circle(x, y, radius, sides)))
        return self.stack(sections, material)

    def rod(self, start, end, radius, material, sides=8):
        """A cylinder from one (x, y, z) point to another: a gun barrel, a pipe, a mast."""
        axis = unit(sub(end, start))
        across = unit((-axis[1], axis[0], 0.0)) if abs(axis[2]) < 0.9 else (1.0, 0.0, 0.0)
        up = (axis[1] * across[2] - axis[2] * across[1], axis[2] * across[0] - axis[0] * across[2],
              axis[0] * across[1] - axis[1] * across[0])
        turns = [(math.cos(2 * math.pi * i / sides), math.sin(2 * math.pi * i / sides))
                 for i in range(sides)]

        def ring(centre):
            return [tuple(centre[k] + radius * (c * across[k] + s * up[k]) for k in range(3))
                    for c, s in turns]
        return self.rings([ring(start), ring(end)], material)


def rect(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def circle(x, y, radius, sides=10):
    return [(x + radius * math.cos(2 * math.pi * i / sides), y + radius * math.sin(2 * math.pi * i / sides))
            for i in range(sides)]


def turned(points, pivot, degrees):
    """(x, y) points turned around a pivot."""
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return [(pivot[0] + (x - pivot[0]) * c - (y - pivot[1]) * s,
             pivot[1] + (x - pivot[0]) * s + (y - pivot[1]) * c) for x, y in points]


def point_on(quad, across, along):
    """The point of the quad p0 p1 p2 p3 (p0-p1 its bottom edge, p3-p2 its top) at these shares."""
    low = tuple(quad[0][i] + (quad[1][i] - quad[0][i]) * across for i in range(3))
    high = tuple(quad[3][i] + (quad[2][i] - quad[3][i]) * across for i in range(3))
    return tuple(low[i] + (high[i] - low[i]) * along for i in range(3))


def inset(quad, across, along, across_end=None, along_end=None):
    """The quad shrunk by shares of its sides: a window in a wall.

    `across` from the p0-p3 side and `across_end` from the p1-p2 side, `along` from the bottom
    and `along_end` from the top. An end left out takes its start's share.
    """
    across_end = across if across_end is None else across_end
    along_end = along if along_end is None else along_end
    return [point_on(quad, across, along), point_on(quad, 1 - across_end, along),
            point_on(quad, 1 - across_end, 1 - along_end), point_on(quad, across, 1 - along_end)]


def rgb(value):
    return ImageColor.getrgb(value)[:3]


def mix(a, b, share):
    return tuple(round(x + (y - x) * share) for x, y in zip(a, b))


def times(a, tint):
    return tuple(round(x * y / 255) for x, y in zip(a, tint))


def toned(base, received, palette):
    """The colour of a surface from the light it receives (-1 to 1), in five flat tones."""
    light, shadow = rgb(palette["light"]), rgb(palette["shadow"])
    step = sum(received > cut for cut in TONE_CUTS)
    if step == 4:
        return mix(base, light, 0.42)
    if step == 3:
        return mix(base, light, 0.18)
    if step == 2:
        return base
    if step == 1:
        return mix(base, times(base, shadow), 0.55)
    return times(base, shadow)


def hull(points):
    """The convex outline of (x, y) points, as a list that turns one way."""
    points = sorted(set(points))
    if len(points) < 3:
        return points

    def half(points):
        chain = []
        for q in points:
            while len(chain) >= 2 and ((chain[-1][0] - chain[-2][0]) * (q[1] - chain[-2][1])
                                       - (chain[-1][1] - chain[-2][1]) * (q[0] - chain[-2][0])) <= 0:
                chain.pop()
            chain.append(q)
        return chain[:-1]

    return half(points) + half(points[::-1])


def overlap(a, b, margin=1.0):
    """Whether two convex outlines cover a common area, more than `margin` deep."""
    for one, other in ((a, b), (b, a)):
        for p, q in zip(one, one[1:] + one[:1]):
            nx, ny = q[1] - p[1], p[0] - q[0]
            length = math.hypot(nx, ny)
            if not length:
                continue
            mine = [(r[0] * nx + r[1] * ny) / length for r in one]
            theirs = [(r[0] * nx + r[1] * ny) / length for r in other]
            if min(mine) >= max(theirs) - margin or min(theirs) >= max(mine) - margin:
                return False
    return True


def order(parts, view, outlines):
    """The indexes of the parts from the farthest to the nearest.

    parts: dicts with the faces, normals and centre in ground space. view: the direction towards
    the camera. outlines: the convex outline of each part on the screen; parts that cover no
    common area need no order. Where no face plane tells, or the answers go round in a circle,
    the part that waits for the fewest others goes first, then the farthest centre.
    """
    def in_front(a, b):
        """1 when b is in front of a, -1 when behind, 0 when no face plane tells."""
        for sign, one, other in ((1, a, b), (-1, b, a)):
            points = [point for face in other["faces"] for point in face]
            for face, normal in zip(one["faces"], one["normals"]):
                if all(dot(sub(point, face[0]), normal) >= -1e-4 for point in points):
                    towards = dot(normal, view)
                    if towards > 1e-4:
                        return sign
                    if towards < -1e-4:
                        return -sign
        return 0

    count = len(parts)
    later = [set() for _ in range(count)]  # later[i]: the parts drawn after part i
    waits = [0] * count
    for i in range(count):
        for j in range(i + 1, count):
            if not overlap(outlines[i], outlines[j]):
                continue
            found = in_front(parts[i], parts[j])
            if found > 0:
                later[i].add(j)
                waits[j] += 1
            elif found < 0:
                later[j].add(i)
                waits[i] += 1
    # Rounded: two parts at the same depth (a symmetric pair, two rods end to end seen from the
    # side) keep the order of the model, whatever the last digit of the sums.
    depth = [round(dot(part["centre"], view), 6) for part in parts]
    left, result = set(range(count)), []
    while left:
        chosen = min(left, key=lambda i: (max(waits[i], 0), depth[i], i))
        left.remove(chosen)
        result.append(chosen)
        for j in later[chosen]:
            waits[j] -= 1
    return result


def offset(point, angle, pitch=55.0):
    """Where a point (x, y, z) of the model lands on the screen, from the origin, at this angle.

    For a part drawn on its own sheet whose pivot is not the origin of the subject (a turret at
    the back of a hull): the game draws the part at the place of the subject plus this offset of
    the pivot, rounded.
    """
    a, p = math.radians(angle), math.radians(pitch)
    x, y, z = point
    return (-x * math.sin(a) + y * math.cos(a),
            (x * math.cos(a) + y * math.sin(a)) * math.sin(p) - z * math.cos(p))


def render(model, palette, size, origin, angle, pitch=55.0, light=(-0.5, 0.38, 0.78), sample=4,
           shadow=0.6, ink=1.1, line=0.45):
    """The model as an RGBA image of this size, turned by `angle` degrees.

    origin: the pixel where the model's (0, 0, 0) lands, the same in every direction: the point
    the game places and turns the subject by. light: the direction towards the light in ground
    space. sample: the drawing is made this many times larger, then reduced. shadow: the length
    of the cast shadow as a share of the true one, 0 for none. ink: the width of the silhouette
    outline in pixels, 0 for none. line: the width of the edges of the faces.

    Raises ValueError when the drawing reaches the edge of the image (it would be cut) or lies
    entirely outside it.
    """
    a, p = math.radians(angle), math.radians(pitch)
    forward, right = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    view = (0.0, math.cos(p), math.sin(p))
    light = unit(light)

    def ground(point):
        x, y, z = point
        return (x * right[0] + y * forward[0], x * right[1] + y * forward[1], z)

    def screen(point):
        # Whole numbers: the same pixels whatever the platform's rounding of the last digit.
        return (round((origin[0] + point[0]) * sample),
                round((origin[1] + point[1] * math.sin(p) - point[2] * math.cos(p)) * sample))

    parts, outlines = [], []
    for part in model.parts:
        faces = [[ground(point) for point in face] for face in part.faces]
        outlines.append(hull([screen(point) for face in faces for point in face]))
        parts.append({"faces": faces, "normals": [ground(normal) for normal in part.normals],
                      "centre": ground(part.centre), "part": part})

    width, height = size[0] * sample, size[1] * sample
    picture = Image.new("RGBA", (width, height))
    pen = ImageDraw.Draw(picture)
    cast = Image.new("L", (width, height))
    cast_pen = ImageDraw.Draw(cast)
    edge = max(1, round(line * sample))
    edge_tint = rgb(palette["ink_tint"])
    for index in order(parts, view, outlines):
        item = parts[index]
        part = item["part"]
        base = rgb(palette[part.material])
        for face, normal in zip(item["faces"], item["normals"]):
            if shadow:
                fallen = [(q[0] - light[0] / light[2] * q[2] * shadow,
                           q[1] - light[1] / light[2] * q[2] * shadow, 0.0) for q in face]
                cast_pen.polygon([screen(q) for q in fallen], fill=255)
            if dot(normal, view) <= 1e-3:
                continue
            fill = toned(base, dot(normal, light), palette)
            pen.polygon([screen(q) for q in face], fill=fill + (255,),
                        outline=times(fill, edge_tint) + (255,), width=edge)
        for kind, points, colour, option, normal in part.marks:
            normal = ground(normal) if normal else None
            if normal and dot(normal, view) <= 1e-3:
                continue
            flat = [screen(ground(q)) for q in points]
            if kind == "fill":
                tint = rgb(palette[colour])
                fill = tint if option else toned(tint, dot(normal, light), palette)
                pen.polygon(flat, fill=fill + (255,))
            else:
                pen.line(flat, fill=rgb(palette[colour]) + (255,), width=max(1, round(option * sample)),
                         joint="curve")

    result = Image.new("RGBA", (width, height))
    if shadow:
        tint = ImageColor.getrgb(palette["ground_shadow"])
        alpha = tint[3] if len(tint) == 4 else 255
        result = Image.new("RGBA", (width, height), tint[:3] + (0,))
        result.putalpha(cast.point(lambda value: value * alpha // 255))
    if ink:
        grown = picture.getchannel("A").filter(ImageFilter.MaxFilter(2 * round(ink * sample) + 1))
        result.paste(rgb(palette["ink"]) + (255,), mask=grown)
    result.alpha_composite(picture)
    result = result.resize(size, Image.Resampling.LANCZOS)
    # Reducing leaves a trace of alpha a few pixels around the drawing: it does not count.
    box = result.getchannel("A").point(lambda value: 255 if value >= 16 else 0).getbbox()
    if model.parts and not box:
        raise ValueError("the drawing is outside the {}x{} image at angle {:g}: make the image larger "
                         "or move the origin".format(size[0], size[1], angle))
    if box and (box[0] == 0 or box[1] == 0 or box[2] == size[0] or box[3] == size[1]):
        raise ValueError("the drawing reaches the edge of the {}x{} image at angle {:g}: make the image "
                         "larger or move the origin".format(size[0], size[1], angle))
    return result
