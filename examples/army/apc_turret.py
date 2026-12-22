"""The turret of the armoured carrier, 128x128, in 16 directions and 4 frames of a shot. Drawn with Pillow 13.0.0.

Drawn over the carrier (apc.py) at the same place: its pivot is the model's origin in both, and
all of it is higher than all of the carrier. No cast shadow.

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/apc_turret.png
"""
from turntable import Model, circle, inset, render

SIZE = (128, 128)
ORIGIN = (64, 76)
PITCH = 55
VARIANTS = {"direction": [360 * i / 16 for i in range(16)]}
FRAMES = 4
FRAME_MS = 70
RECOIL = (0, 3, 2, 1)  # how far the barrel is pulled back in each frame

BASE = 22.8  # the height of the ring on the carrier
WALL = 26.4
ROOF = 28.4
OUTLINE = [(-6, -8.5), (6, -8.5), (9, -3), (9, 4), (5, 9), (-5, 9), (-9, 4), (-9, -3)]


def turret(recoil):
    model = Model()
    roof = [(x * 0.76, y * 0.76) for x, y in OUTLINE]
    body = model.stack([(BASE, OUTLINE), (WALL, OUTLINE), (ROOF, roof)], "hull")
    top = [(x, y, ROOF) for x, y in roof]
    body.mark([(-4.4, -6.2, ROOF), (1, -6.2, ROOF), (3, -1, ROOF), (-2, 1.5, ROOF), (-6.6, -1.5, ROOF)], "camo")
    hatch = [(x, y, ROOF) for x, y in circle(2.6, -1.6, 2.4, 10)]
    body.line(hatch + hatch[:1], "hull_line", 0.5, facing=top)
    for side in (-1, 1):
        wall = [(side * 9, -3, BASE), (side * 9, 4, BASE), (side * 9, 4, WALL), (side * 9, -3, WALL)]
        body.mark(inset(wall, 0.2, 0.22), "marking")
    body.line([(4.4, -5.4, ROOF), (5.4, -7.6, 40)], "frame", 0.5)  # the aerial

    # The gun: its mount stays, the barrel slides back.
    model.box(-2.6, 2.6, 9, 11.4, 23.4, 27.4, "hull_dark", chamfer=0.6)
    model.rod((0, 11.4, 25.4), (0, 27 - recoil, 25.4), 1.1, "gun", sides=6)
    model.rod((0, 27 - recoil, 25.4), (0, 30 - recoil, 25.4), 1.7, "frame", sides=6)
    model.box(-4.6, -2.2, 3.6, 6.4, ROOF, 29.8, "frame")  # the sight
    for side in (-1, 1):  # the smoke dischargers
        x0, x1 = sorted((side * 9, side * 11))
        model.box(x0, x1, -2.4, 2.6, 23.8, 26, "frame")
    return model


MODELS = [turret(recoil) for recoil in RECOIL]


def draw(palette, direction, frame):
    return render(MODELS[frame], palette, SIZE, ORIGIN, direction, pitch=PITCH, shadow=0)
