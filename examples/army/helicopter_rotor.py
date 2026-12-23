"""The turning rotor of the helicopter, 128x128, 4 frames played in a loop. Drawn with Pillow 13.0.0.

Drawn over the helicopter (helicopter.py) at the same place, whatever its direction: seen from
above a rotor looks the same wherever the helicopter points. Each frame holds the blades and the
fading trace they leave behind them, which lets the helicopter show through. No cast shadow.

Batch re-run, paths relative to examples/:
draw: palette=army/sand.json output=army/sheets/helicopter_rotor.png
"""
from PIL import Image, ImageChops

from turntable import Model, rect, render, turned

SIZE = (128, 128)
ORIGIN = (64, 64)
PITCH = 55
FRAMES = 4
FRAME_MS = 40

MAST = 25  # the top of the mast on the helicopter
REACH = 38  # the length of a blade
TRACE = [(3 * i, 0.5 - 0.045 * i) for i in range(1, 11)]  # degrees behind the blades, and how opaque


def rotor(turn, hub=True):
    model = Model()
    for blade in range(4):
        outline = turned(rect(-1, 1, 2.6, REACH), (0, 0), turn + 90 * blade)
        model.stack([(MAST + 0.5, outline), (MAST + 1, outline)], "gun")
    if hub:
        model.drum(0, 0, MAST, MAST + 2, 2.8, "frame", sides=8, chamfer=0.6)
    return model


def frame_of(palette, turn):
    trace = Image.new("RGBA", SIZE)
    veil = Image.new("L", SIZE)
    for behind, opacity in TRACE:
        swept = render(rotor(turn - behind, hub=False), palette, SIZE, ORIGIN, 0, pitch=PITCH, shadow=0, ink=0)
        trace.alpha_composite(swept)
        veil = ImageChops.lighter(veil, swept.getchannel("A").point(lambda value: round(value * opacity)))
    trace.putalpha(veil)
    trace.alpha_composite(render(rotor(turn), palette, SIZE, ORIGIN, 0, pitch=PITCH, shadow=0, ink=0.5))
    return trace


def draw(palette, frame):
    return frame_of(palette, 90 * frame / FRAMES)
