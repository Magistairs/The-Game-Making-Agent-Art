"""The turret of the tank, 128x128, in 16 directions and 4 frames of a shot. Drawn with Pillow 13.0.0.

Drawn at the same place as the hull (hull.py) and over it: its pivot is the model's origin in
both. It has no cast shadow, which would fall on the hull as if on the ground. All of it is higher
than all of the hull, so drawing it last is right in every pair of directions.

Re-run from this folder (the sheet turret.png, turret.json and one direction of the shot):
    python ../../processes/code-drawn/scripts/draw.py turret.py palette.json turret.png --preview turret-shot.gif --only direction=22.5 --scale 2 --ground "#8a9a5b"

Batch re-run, paths relative to examples/ (the preview still needs the command of render.json):
draw: palette=tank/palette.json output=tank/turret.png
"""
from turntable import Model, circle, inset, render

SIZE = (128, 128)
ORIGIN = (64, 76)  # as in hull.py
PITCH = 55
VARIANTS = {"direction": [360 * i / 16 for i in range(16)]}
FRAMES = 4
FRAME_MS = 70
RECOIL = (0, 5, 3, 1)  # how far the barrel is pulled back in each frame

BASE = 18.3  # the height of the ring on the hull
OUTLINE = [(-9, -13), (9, -13), (13, -5.5), (13, 5.5), (8, 13.5), (-8, 13.5), (-13, 5.5), (-13, -5.5)]
ROOF = 26  # the height of the top of the turret


def turret(recoil):
    model = Model()
    roof = [(x * 0.8, y * 0.8) for x, y in OUTLINE]
    body = model.stack([(BASE, OUTLINE), (23.2, OUTLINE), (ROOF, roof)], "hull")
    top = [(x, y, ROOF) for x, y in roof]
    body.mark([(0.5, -10.4, ROOF), (7.2, -10.4, ROOF), (10.4, -4.4, ROOF), (10.4, 1, ROOF), (3, 3.5, ROOF)], "camo")
    body.mark([(-6.4, 10.8, ROOF), (-10.4, 4.4, ROOF), (-10.4, 1.5, ROOF), (-3, 6, ROOF), (-1, 10.8, ROOF)], "camo")
    for side in (-1, 1):
        wall = [(side * 13, -5.5, BASE), (side * 13, 5.5, BASE), (side * 13, 5.5, 23.2), (side * 13, -5.5, 23.2)]
        body.mark(inset(wall, 0.16, 0.3), "marking")
    hatch = [(x, y, ROOF) for x, y in circle(4.8, -2.8, 3.0, 10)]
    body.line(hatch + hatch[:1], "hull_line", 0.5, facing=top)
    body.line([(3.6, -2.8, ROOF), (6, -2.8, ROOF)], "hull_line", 0.6, facing=top)
    body.line([(6.6, -8.6, ROOF), (8, -11, 42)], "frame", 0.5)  # the aerial

    # The gun: its mount and sleeve stay, the barrel slides back into the sleeve.
    model.box(-5.5, 5.5, 13.5, 16.5, 19, 24.2, "hull_dark", chamfer=0.8)
    model.rod((0, 16.5, 21.6), (0, 22, 21.6), 2.5, "hull_dark")
    model.rod((0, 22, 21.6), (0, 41.5 - recoil, 21.6), 1.7, "hull")
    model.rod((0, 41.5 - recoil, 21.6), (0, 46 - recoil, 21.6), 2.5, "hull_dark")

    cupola = model.drum(-4.4, -2.6, ROOF, 28.4, 3.7, "hull", sides=10, chamfer=0.7)
    lid = [(x, y, 28.4) for x, y in circle(-4.4, -2.6, 2.0, 10)]
    cupola.mark(lid, "hull_dark")
    cupola.line([(-4.4, -0.8, 29.2), (-4.4, 9, 29.2)], "frame", 0.8)  # a machine gun
    model.box(3.2, 6.4, 6, 8.2, ROOF, 27.5, "frame")  # the sight
    bin_ = model.box(-8.5, 8.5, -17.5, -13, 19.4, 24, "stow", chamfer=0.8)
    back = [(-8.5, -17.5, 19.4), (8.5, -17.5, 19.4), (8.5, -17.5, 23.2), (-8.5, -17.5, 23.2)]
    for x in (-3.5, 3.5):
        bin_.line([(x, -17.5, 19.6), (x, -17.5, 23.2)], "stow_dark", 0.6, facing=back)
    return model


MODELS = [turret(recoil) for recoil in RECOIL]


def draw(palette, direction, frame):
    return render(MODELS[frame], palette, SIZE, ORIGIN, direction, pitch=PITCH, shadow=0)
