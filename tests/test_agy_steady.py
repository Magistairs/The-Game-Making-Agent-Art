import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from tests.script_runner import run_script

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "processes" / "agy-sprite" / "scripts" / "steady.py"
CHECK = ROOT / "processes" / "setup" / "scripts" / "check_frames.py"
PALETTE = {"ink": "#141018", "skin": "#e0a080", "coat": "#d03038", "boot": "#604020", "glass": "#14101880"}
INK, SKIN, COAT, BOOT = (20, 16, 24, 255), (224, 160, 128, 255), (208, 48, 56, 255), (96, 64, 32, 255)
CLEAR = (0, 0, 0, 0)
WIDTH, HEIGHT = 28, 36
ROWS = 11  # of the head of frame 1
# Per frame: the row of the neck, the head's width and height without its outline, the thickness
# of the outline, and the height to which the left and the right foot are lifted.
FRAMES = ((15, 12, 10, 1, 0, 2), (14, 14, 11, 2, 0, 0), (15, 12, 9, 2, 2, 0), (14, 10, 10, 0, 0, 0))


def walker(neck, width, height, ink, *lifts):
    """A character seen from the front, its body centred: only the neck row moves it."""
    image = Image.new("RGBA", (WIDTH, HEIGHT))
    pen = ImageDraw.Draw(image)
    middle = WIDTH // 2
    head = (middle - width // 2, neck - height, middle + width // 2 - 1, neck - 1)
    # The coat is narrower than the head and its hem: a thick outline must be thinned there too.
    parts = [((middle - 5, neck, middle + 4, neck + 7), COAT), ((middle - 6, neck + 8, middle + 5, neck + 9), COAT)]
    parts += [((x, neck + 10, x + 3, HEIGHT - 3 - lift), BOOT)
              for x, lift in zip((middle - 5, middle + 1), lifts)]
    parts.append((head, SKIN))
    for (left, top, right, bottom), _ in parts:
        if ink:
            pen.rectangle((left - ink, top - ink, right + ink, bottom + ink), fill=INK)
    for box, colour in parts:
        pen.rectangle(box, fill=colour)
    pen.rectangle((middle - 2, neck - 5, middle - 1, neck - 4), fill=INK)  # an eye
    pen.line((middle, neck + 2, middle, neck + 7), fill=INK)  # the coat's seam
    return image


class TestAgySteady(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.strip, self.data = self.folder / "walk-strip.png", self.folder / "walk-strip.json"
        self.output = self.folder / "steady.png"
        self.palette = self.folder / "palette.json"
        self.palette.write_text(json.dumps(PALETTE), encoding="utf-8")
        self.frames = [walker(*frame) for frame in FRAMES]
        self.save(self.frames)

    def save(self, frames):
        sheet = Image.new("RGBA", (WIDTH * len(frames), HEIGHT))
        for i, frame in enumerate(frames):
            sheet.paste(frame, (i * WIDTH, 0))
        sheet.save(self.strip)
        self.data.write_text(json.dumps(
            {"image": self.strip.name, "frames": len(frames), "frameWidth": WIDTH, "frameHeight": HEIGHT}),
            encoding="utf-8")

    def steady(self, *options, code=0):
        result = run_script(SCRIPT, self.strip, self.data, self.output, "--head", ROWS, *options)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result

    def written(self):
        with Image.open(self.output) as image:
            self.assertEqual(image.size, (WIDTH * len(FRAMES), HEIGHT))
            return [image.crop((i * WIDTH, 0, (i + 1) * WIDTH, HEIGHT)) for i in range(len(FRAMES))]

    def test_every_frame_has_the_chosen_head_on_its_own_body(self):
        for options, chosen in (((), 0), (("--frame", "2"), 1)):
            with self.subTest(options):
                self.steady(*options)
                first = self.output.read_bytes()
                top = self.frames[chosen].getbbox()[1]
                neck = top + ROWS
                head = self.frames[chosen].crop((0, top, WIDTH, neck))
                for before, after, frame in zip(self.frames, self.written(), FRAMES):
                    row = neck + frame[0] - FRAMES[chosen][0]  # the head follows the bob of the body
                    self.assertEqual(after.getbbox()[1], row - ROWS)
                    self.assertEqual(after.crop((0, row - ROWS, WIDTH, row)).tobytes(), head.tobytes())
                    below = (0, row, WIDTH, HEIGHT)
                    self.assertEqual(after.crop(below).tobytes(), before.crop(below).tobytes())
                self.steady(*options)
                self.assertEqual(self.output.read_bytes(), first)

    def test_outline_option_draws_one_outline_and_the_strip_passes_check_frames(self):
        self.steady("--outline", self.palette, "ink")
        for after, (neck, *_) in zip(self.written(), FRAMES):
            pixels = {(x, y): after.getpixel((x, y)) for y in range(HEIGHT) for x in range(WIDTH)}
            opaque = {cell for cell, pixel in pixels.items() if pixel != CLEAR}
            ink = {cell for cell in opaque if pixels[cell] == INK}
            edge = {(x, y) for x, y in opaque
                    if not opaque.issuperset(((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)))}
            self.assertLessEqual(edge, ink)
            # Every other ink pixel is a line of the drawing, here the eye, the seam, the line
            # under the head of frame 1 and the one between the legs: none thickens the outline.
            drawn = {(x, y) for x in (12, 13) for y in (neck - 5, neck - 4)}
            drawn |= {(14, y) for y in range(neck + 2, neck + 8)}
            self.assertLessEqual(drawn, ink)
            for x, y in ink - edge - drawn:
                self.assertTrue(y == neck - 1 or y == neck or (y >= neck + 9 and 8 <= x <= 19), (x, y))
        result = run_script(CHECK, self.output, self.data, self.palette)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.steady("--outline", self.palette, "glass", code=2)

    def test_idle_head_is_compared_and_never_scaled(self):
        idle = self.folder / "idle.png"
        for width, code in ((15, 0), (16, 1)):  # 14 in the walk, the outline included
            image = Image.new("RGBA", (WIDTH, HEIGHT))
            ImageDraw.Draw(image).rectangle((2, 4, 1 + width, 20), fill=SKIN)
            ImageDraw.Draw(image).rectangle((0, 4 + ROWS, WIDTH - 1, 30), fill=COAT)  # not the head
            image.save(idle)
            before = idle.read_bytes()
            result = self.steady("--idle", idle, code=code)
            self.assertIn(f"idle: head {width} pixels wide, 14 in the walk", result.stdout)
            self.assertEqual(idle.read_bytes(), before)
            self.written()

    def test_strip_that_cannot_be_steadied_is_refused(self):
        self.save([self.frames[0], Image.new("RGBA", (WIDTH, HEIGHT))])
        self.assertIn("FAIL frames: no subject in frame 2", self.steady(code=1).stdout)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
