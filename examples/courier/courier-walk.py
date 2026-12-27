"""The courier walking in four directions, 32x48, 8 frames each. Drawn with Pillow 13.0.0.

One row per direction: down, left, right, up. Left is the geometry of right mirrored, then shaded
again, so that the light stays at the upper left.

A part is a dict of its pixels, each with the direction (x, y) its surface faces, from -1 to 1. The
shade of a pixel comes from that direction and the light. Frames 0 and 4 are the contacts, 2 and 6
the passing poses; a limb is at phase (frame + 4) % 8 when the opposite one is at phase frame.

Batch re-run, paths relative to examples/:
draw: palette=courier/palette.json output=courier/courier-walk.png palette-only
"""
import math

from PIL import Image, ImageDraw
from draw_helpers import capsule, typed

FRAMES = 8
FRAME_MS = 100
GROUNDED = True
VARIANTS = {"direction": ["down", "left", "right", "up"]}
WIDTH, HEIGHT = SIZE = (32, 48)

LIGHT = (-0.5, -0.62, 0.6)  # towards the light: the upper left, in front
CUTS = (0.2, 0.66, 0.93)  # the amounts of light where shades 3, 4 and 5 start; below, shade 2
SIDES = ((0, -1), (-1, 0), (1, 0), (0, 1))

# The heads, one letter per pixel: cap, band, visor, hair, skin, ear.
HEAD_FRONT = (
    ".....cccccccc.....",
    "...cccccccccccc...",
    "..cccccccccccccc..",
    ".cccccccccccccccc.",
    ".cccccccccccccccc.",
    ".cccccccccccccccc.",
    "..bbbbbbbbbbbbbb..",
    "..vvvvvvvvvvvvvv..",
    ".hhvvvvvvvvvvvvhh.",
    ".hhhhhsshhhhhhhhh.",
    ".hhhhsssshhsshhhh.",
    ".hhhsssssssssshhh.",
    ".ehsssssssssssshe.",
    ".ehsssssssssssshe.",
    "..hssssssssssssh..",
    "..ssssssssssssss..",
    "...ssssssssssss...",
    ".....ssssssss.....",
)
HEAD_BACK = HEAD_FRONT[:7] + (
    ".hhhhhhhhhhhhhhhh.",
    ".hhhhhhhhhhhhhhhh.",
    ".hhhhhhhhhhhhhhhh.",
    ".hhhhhhhhhhhhhhhh.",
    ".hhhhhhhhhhhhhhhh.",
    ".ehhhhhhhhhhhhhhe.",
    ".ehhhhhhhhhhhhhhe.",
    "..hhhhhhhhhhhhhh..",
    "..hhhhhhhhhhhhhh..",
    "...hhhhhhhhhhhh...",
    "....hhhhhhhhhh....",
)
HEAD_SIDE = (
    "....cccccccc......",
    "..cccccccccccc....",
    ".cccccccccccccc...",
    ".cccccccccccccc...",
    ".cccccccccccccc...",
    ".cccccccccccccc...",
    "..bbbbbbbbbbbbbb..",
    "..hhhhhhhhvvvvvvv.",
    ".hhhhhhhhhhvvvvvvv",
    ".hhhhhhhhhhhhss...",
    ".hhhhhhhhhhssss...",
    ".hhhhhhhhssssss...",
    ".hhhhhheesssssss..",
    "..hhhhheesssssss..",
    "..hhhhhhhssssss...",
    "...hhhhhsssssss...",
    "....hhhssssssss...",
    "......sssssss.....",
)
HEAD_LEFT, HEAD_TOP = 7, 2

# The torsos: tunic and belt.
TORSO_FRONT = (
    "..tttttttt..",
    ".tttttttttt.",
    "tttttttttttt",
    "tttttttttttt",
    "tttttttttttt",
    ".tttttttttt.",
    ".tttttttttt.",
    ".tttttttttt.",
    ".tttttttttt.",
    ".llllllllll.",
    ".tttttttttt.",
    "tttttttttttt",
    "tttttttttttt",
)
TORSO_SIDE = (
    "..tttttt..",
    ".tttttttt.",
    ".ttttttttt",
    ".ttttttttt",
    ".ttttttttt",
    ".ttttttttt",
    ".ttttttttt",
    ".tttttttt.",
    ".tttttttt.",
    ".llllllll.",
    ".tttttttt.",
    ".ttttttttt",
    "tttttttttt",
)
TORSO_TOP = 19

BAG = (
    "xxxxxxxx",
    "xxxxxxxx",
    "xxxxxxxx",
    "xxxxxxxx",
    "xxxxxxxx",
    "xxxxxxxx",
    ".xxxxxx.",
)

# The boots seen from the side, the ankle above the second column.
FLAT = ("xxxx..", "xxxxx.", "xxxxxx")
HEEL_STRIKE = ("xxxx.x", "xxxxxx", "xxxx..")
TOE_OFF = ("xxx...", "xxxx..", ".xxxxx", "...xxx")
LIFTED = ("xxxx..", "xxxxx.", ".xxxxx")

# The walk of one leg, one value per phase. On the ground a foot slides back at 3 pixels a frame.
BOB = (1, 1, 0, 0, 1, 1, 0, 0)  # the body drops on the contacts
SIDE_FOOT = ((6, 0, HEEL_STRIKE), (3, 0, FLAT), (0, 0, FLAT), (-3, 0, FLAT),  # (x, height, boot)
             (-6, 0, TOE_OFF), (-6, 3, TOE_OFF), (1, 3, LIFTED), (6, 2, HEEL_STRIKE))
FOOT_DOWN = (0, 0, 0, 0, 2, 3, 3, 2)  # the height of a foot seen from the front
FOOT_UP = (2, 0, 0, 0, 0, 2, 3, 3)  # and from the back, where a foot comes nearer as it goes back
BAG_SWING = (0, 1, 1, 0, 0, -1, -1, 0)  # behind the body by a frame
GROUND = 46  # the lowest row of a foot; the outline goes under it
HIP = 31
BONE = 6.5


def knee(hip, ankle):
    """The joint of a leg whose two bones have the same length, bent forwards (to the right)."""
    dx, dy = ankle[0] - hip[0], ankle[1] - hip[1]
    distance = math.hypot(dx, dy)
    bend = math.sqrt(max(BONE ** 2 - (distance / 2) ** 2, 0)) / distance
    return (hip[0] + dx / 2 + dy * bend, hip[1] + dy / 2 - dx * bend)


class Figure:
    """The painted pixels of one frame: position -> (material, shade), or (colour, None)."""

    def __init__(self, mirrored=False):
        self.mirrored = mirrored
        self.pixels = {}

    def turn(self, x):
        return WIDTH - 1 - x if self.mirrored else x

    def add(self, part, material, darker=0):
        """Shades a part over the others, with a dark line where it meets its own material."""
        part = {(self.turn(x), y): (-dx if self.mirrored else dx, dy)
                for (x, y), (dx, dy) in part.items()}
        for x, y in part:
            for i, j in SIDES:
                near = (x + i, y + j)
                if near not in part and near in self.pixels and self.pixels[near][1]:
                    under = self.pixels[near][0]
                    away = i > 0 or j > 0  # from the light
                    if under == material or away:
                        self.pixels[near] = (under, 1 if under == material and away else 2)
        for xy, (dx, dy) in part.items():
            facing = math.sqrt(max(1 - dx * dx - dy * dy, 0))
            amount = dx * LIGHT[0] + dy * LIGHT[1] + facing * LIGHT[2]
            self.pixels[xy] = (material, max(2 + sum(amount > cut for cut in CUTS) - darker, 2))

    def stamp(self, rows, left, top):
        """Details typed over the parts; "." leaves what is under."""
        for y, row in enumerate(rows):
            for x, key in enumerate(row):
                if key != ".":
                    self.pixels[self.turn(left + x), top + y] = DETAILS[key]

    def image(self, palette):
        """The outline takes the darkest shade of the material it borders."""
        outline = {}
        for (x, y), (material, shade) in self.pixels.items():
            for i, j in SIDES:
                if (x + i, y + j) not in self.pixels and shade:
                    outline[x + i, y + j] = (material, 1)
        image = Image.new("RGBA", SIZE)
        pen = ImageDraw.Draw(image)
        for xy, (material, shade) in {**outline, **self.pixels}.items():
            pen.point(xy, fill=palette[f"{material}-{shade}" if shade else material])
        return image


DETAILS = {"k": ("ink", None), "w": ("glint", None), "p": ("paper", None),
           "d": ("gold", 1), "g": ("gold", 2), "G": ("gold", 3),
           "m": ("skin", 1), "s": ("skin", 2), "S": ("skin", 3),
           "h": ("hair", 2), "c": ("cap", 1),
           "T": ("tunic", 5), "b": ("leather", 2)}


def add_head(figure, rows, top):
    def add(keys, material, *curves, darker=0):
        if any(key in row for row in rows for key in keys):
            figure.add(typed(rows, HEAD_LEFT, top, keys, *curves), material, darker)

    add("hse", "hair")
    add("s", "skin", 0.7, 0.75)
    add("e", "skin", darker=1)
    add("cb", "cap")
    add("v", "cap", 0.8, 0.4)
    figure.stamp(("c" * 12,), HEAD_LEFT + 3, top + 6)  # the hatband


def add_bag(figure, left, top):
    figure.stamp(("pppp",), left + 2, top - 1)
    figure.add(typed(BAG, left, top, "x", 0.6, 0.7), "leather")
    figure.stamp(("b......b", ".bbbbbb.", "...Gg...", "...gd..."), left, top + 2)


def add_strap(figure, torso, *points):
    """The strap through the points, only where it lies on the torso."""
    figure.add({xy: (0, 0) for start, end in zip(points, points[1:])
                for xy in capsule(start, end, 0.8, 0.8) if xy in torso}, "leather")


def walk_front(figure, frame, back):
    """Seen from the front or the back."""
    bob = BOB[frame]
    bag_side = -1 if back else 1
    heights = FOOT_UP if back else FOOT_DOWN
    sides = ((frame, -1), ((frame + 4) % FRAMES, 1))  # (phase of the leg, -1 for the left one)
    for phase, side in sorted(sides, key=lambda leg: -heights[leg[0]]):  # the raised one behind
        height = heights[phase]
        behind = 1 if height > 1 else 0
        middle = 15.5 + side * 3
        sole = GROUND - height
        figure.add(capsule((middle, HIP + bob), (middle, sole - 5), 2.4, 2.3), "trousers", behind)
        figure.add(capsule((middle, sole - 4), (middle, sole - 2), 2, 2.1), "leather", behind)
        figure.add(typed((".xxx.", "xxxxx", "xxxxx"), 10 if side < 0 else 17, sole - 2, "x"),
                   "leather", behind)

    def arm(near, side):
        """near: from 1, swung towards the viewer, to -1, away."""
        shoulder = (15.5 + side * 5.4, 22.3 + bob)
        inwards = 0 if side == bag_side else 1.6 * max(near, 0)  # the bag keeps its arm out
        hand = (15.5 + side * (7.6 - inwards), 30 + 1.8 * near + bob)
        elbow = (15.5 + side * 7.4, (shoulder[1] + hand[1]) / 2)
        behind = 1 if near < -0.1 else 0
        figure.add(capsule(hand, hand, 1.8, 1.8), "skin", behind)
        figure.add(capsule(elbow, (hand[0], hand[1] - 2), 1.9, 1.8), "tunic", behind)
        figure.add(capsule(shoulder, elbow, 2.1, 1.9), "tunic", behind)

    arms = []
    for phase, side in sides:
        forwards = -math.cos(phase * math.tau / FRAMES)  # against the leg of the same side
        arms.append((-forwards if back else forwards, side))
    arms.sort()
    if arms[0][0] < -0.1:
        arm(*arms.pop(0))
    top = TORSO_TOP + bob
    torso = typed(TORSO_FRONT, 10, top, "tl", 1, 0.4)
    figure.add(torso, "tunic")
    figure.add(typed(TORSO_FRONT, 10, top, "l", 0.8, 0), "leather")
    if not back:
        figure.stamp(("TTT..TTT", ".TT..TT."), 12, top + 1)
    add_strap(figure, torso, (15.5 - bag_side * 4.5, top + 1), (15.5 + bag_side * 4, top + 9))
    if not back:
        figure.stamp(("gG", "dg"), 14, top + 9)
    add_bag(figure, (8 if back else 16) + (BAG_SWING[frame] > 0) * bag_side, 28 + BOB[frame - 1])
    for swung in arms:
        arm(*swung)
    head = HEAD_TOP + bob
    add_head(figure, HEAD_BACK if back else HEAD_FRONT, head)
    if back:
        figure.stamp(("..h.....h..", ".hh..h..hh.", ".hh..hh..hh", "..h..hh..h."), 10, head + 12)
        return
    figure.stamp((".GG.", "GGgg", ".gd."), 14, head + 3)
    for left in (12, 18):
        figure.stamp(("wk", "kk", "kk"), left, head + 11)
    figure.stamp(("SS........SS",), 10, head + 14)
    figure.stamp(("mm",), 15, head + 15)


def walk_side(figure, frame):
    """Seen from the side, walking to the right."""
    bob = BOB[frame]

    def leg(phase, darker):
        x, height, boot = SIDE_FOOT[phase]
        ankle = (15 + x, GROUND - height - len(boot))
        hip = (15, HIP + bob)
        joint = knee(hip, ankle)
        figure.add(capsule(hip, joint, 2.7, 2.3), "trousers", darker)
        figure.add(capsule(joint, ankle, 2.3, 1.9), "trousers", darker)
        middle = tuple(a + (b - a) * 0.65 for a, b in zip(joint, ankle))
        figure.add(capsule(middle, ankle, 2.1, 2.0), "leather", darker)
        figure.add(typed(boot, ankle[0] - 2, ankle[1] + 1, "x"), "leather", darker)

    def arm(phase, darker):
        swing = -math.cos(phase * math.tau / FRAMES)  # against the leg of the same side
        shoulder = (14.5, 22.6 + bob)
        upper = math.radians(40 * swing)
        lower = upper + math.radians(22 + 12 * swing)
        elbow = (shoulder[0] + 4.6 * math.sin(upper), shoulder[1] + 4.6 * math.cos(upper))
        wrist = (elbow[0] + 3 * math.sin(lower), elbow[1] + 3 * math.cos(lower))
        hand = (elbow[0] + 5 * math.sin(lower), elbow[1] + 5 * math.cos(lower))
        figure.add(capsule(hand, hand, 1.8, 1.8), "skin", darker)
        figure.add(capsule(elbow, wrist, 2.0, 1.9), "tunic", darker)
        figure.add(capsule(shoulder, elbow, 2.2, 2.0), "tunic", darker)

    far = (frame + 4) % FRAMES
    arm(far, 1)
    leg(far, 1)
    leg(frame, 0)
    top = TORSO_TOP + bob
    torso = typed(TORSO_SIDE, 10, top, "tl", 1, 0.4)
    figure.add(torso, "tunic")
    figure.add(typed(TORSO_SIDE, 10, top, "l", 0.8, 0), "leather")
    add_strap(figure, torso, (16, top + 1), (18, top + 4), (12, top + 10))
    add_bag(figure, 8 +BAG_SWING[frame], 28 + BOB[frame - 1])
    arm(frame, 0)
    head = HEAD_TOP + bob
    add_head(figure, HEAD_SIDE, head)
    figure.stamp(("wk", "kk", "kk"), HEAD_LEFT + 11, head + 11)
    figure.stamp(("sm",), HEAD_LEFT + 13, head + 15)


def draw(palette, direction, frame):
    figure = Figure(mirrored=direction == "left")
    if direction in ("left", "right"):
        walk_side(figure, frame)
    else:
        walk_front(figure, frame, back=direction == "up")
    return figure.image(palette)
