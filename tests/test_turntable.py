import importlib.util
import math
import re
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from tests.script_runner import run_script

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "processes" / "code-drawn" / "scripts"

spec = importlib.util.spec_from_file_location("turntable", SCRIPTS / "turntable.py")
turntable = importlib.util.module_from_spec(spec)
spec.loader.exec_module(turntable)

PALETTE = {"light": "#ffffff", "shadow": "#808080", "ink": "#000000", "ink_tint": "#c0c0c0",
           "ground_shadow": "#0a0a6480", "red": "#c83232", "blue": "#3232c8", "lamp": "#fff000"}
SIZE, ORIGIN = (64, 64), (32, 40)
DIRECTIONS = [22.5 * i for i in range(16)]


def render(model, angle, **options):
    return turntable.render(model, PALETTE, SIZE, ORIGIN, angle, **options)


def colours(image):
    return {pixel[:3] for pixel in image.get_flattened_data() if pixel[3] == 255}


def brightness(pixel):
    return sum(pixel[:3])


def near(pixel, colour, margin=12):
    """Reducing the drawing overshoots a little next to an edge: colours match within a margin."""
    return all(abs(a - b) <= margin for a, b in zip(pixel, colour))


def on_screen(point, angle, pitch):
    """The pixel of a point of the model, by the rules of the module's docstring."""
    a, p = math.radians(angle), math.radians(pitch)
    x, y, z = point
    east, south = -x * math.sin(a) + y * math.cos(a), x * math.cos(a) + y * math.sin(a)
    return (round(ORIGIN[0] + east), round(ORIGIN[1] + south * math.sin(p) - z * math.cos(p)))


class TestTurntable(unittest.TestCase):
    def test_a_box_seen_from_above_is_its_top_in_one_lit_tone(self):
        model = turntable.Model()
        model.box(-8, 8, -8, 8, 0, 6, "red")
        image = render(model, 0, pitch=90, ink=0, shadow=0)
        self.assertEqual(image.size, SIZE)
        self.assertEqual(image.getchannel("A").point(lambda value: 255 * (value > 127)).getbbox(),
                         (24, 32, 40, 48))
        top = image.getpixel(ORIGIN)
        self.assertEqual(top, turntable.toned((200, 50, 50), 0.78, PALETTE) + (255,))
        self.assertGreater(brightness(top), brightness((200, 50, 50)))
        self.assertEqual(image.getpixel((2, 2)), (0, 0, 0, 0))

    def test_the_nearer_part_is_drawn_last_whatever_the_order_of_the_model(self):
        # The load is added before the bed it stands on: the order of the list would hide it.
        model = turntable.Model()
        model.box(-4, 4, -4, 4, 6, 12, "blue")
        model.box(-12, 12, -12, 12, 0, 6, "red")
        lit = turntable.toned((50, 50, 200), 0.78, PALETTE) + (255,)
        for pitch in (30, 55, 90):
            for angle in DIRECTIONS:
                pixel = render(model, angle, pitch=pitch).getpixel(on_screen((0, 0, 12), angle, pitch))
                self.assertTrue(near(pixel, lit), (pitch, angle, pixel))
        # Two posts side by side: the one on the camera's side hides the foot of the other.
        model = turntable.Model()
        model.box(4, 8, -2, 2, 0, 30, "blue")
        model.box(-8, -4, -2, 2, 0, 30, "red")
        for angle, nearer in ((0, "blue"), (180, "red")):
            pixel = render(model, angle, pitch=30, ink=0, shadow=0).getpixel((ORIGIN[0], ORIGIN[1] - 10))
            dominant = max(range(3), key=lambda channel: pixel[channel])
            self.assertEqual(dominant, 2 if nearer == "blue" else 0, (angle, pixel))

    def test_the_light_stays_on_the_same_side_of_the_image_while_the_subject_turns(self):
        model = turntable.Model()
        model.box(-6, 6, -10, 10, 0, 14, "red")
        sides = [(6, 0, 7), (-6, 0, 7), (0, 10, 7), (0, -10, 7)]  # the middle of each wall
        for angle in (45, 135, 225, 315):
            image = render(model, angle, ink=0, shadow=0)
            # The two walls turned to the camera (the south): one looks west, the other east.
            shown = [on_screen(side, angle, 55) for side in sides
                     if on_screen(side, angle, 55)[1] > on_screen((0, 0, 7), angle, 55)[1]]
            self.assertEqual(len(shown), 2, angle)
            west, east = sorted(shown)
            self.assertGreater(brightness(image.getpixel(west)), brightness(image.getpixel(east)) + 60, angle)

    def test_a_mark_shows_only_when_its_face_does_and_flat_keeps_its_colour(self):
        model = turntable.Model()
        box = model.box(-8, 8, -8, 8, 0, 12, "red")
        box.mark([(8, -4, 2), (8, 4, 2), (8, 4, 10), (8, -4, 10)], "lamp", flat=True)
        lamp = (255, 240, 0)
        self.assertIn(lamp, colours(render(model, 0, pitch=30)))  # the +x face looks south
        self.assertNotIn(lamp, colours(render(model, 180, pitch=30)))
        # Not flat: the mark takes the tone of its face, here an unlit one.
        model = turntable.Model()
        box = model.box(-8, 8, -8, 8, 0, 12, "red")
        box.mark([(8, -4, 2), (8, 4, 2), (8, 4, 10), (8, -4, 10)], "lamp")
        found = colours(render(model, 0, pitch=30))
        self.assertNotIn(lamp, found)
        self.assertIn(turntable.toned(lamp, 0.38, PALETTE), found)

    def test_outline_and_cast_shadow_can_be_turned_off(self):
        model = turntable.Model()
        model.box(-6, 6, -6, 6, 0, 24, "red")
        both = render(model, 30)
        self.assertIn((0, 0, 0), colours(both))
        def cast(image):  # the ground shadow: blue, half transparent
            return [pixel for pixel in image.get_flattened_data() if near(pixel, (10, 10, 100, 128))]
        self.assertGreater(len(cast(both)), 20)
        bare = render(model, 30, ink=0, shadow=0)
        self.assertNotIn((0, 0, 0), colours(bare))
        self.assertEqual(cast(bare), [])
        box, smaller = both.getbbox(), bare.getbbox()
        self.assertTrue(box[0] < smaller[0] and box[1] < smaller[1] and box[2] > smaller[2])

    def test_a_drawing_that_reaches_the_edge_is_refused(self):
        model = turntable.Model()
        model.box(-8, 8, -31, 31, 0, 4, "red")
        with self.assertRaises(ValueError) as raised:
            turntable.render(model, PALETTE, SIZE, (32, 32), 0)
        self.assertIn("64x64 image at angle 0", str(raised.exception))
        turntable.render(model, PALETTE, SIZE, (32, 32), 90)  # upright, it is shorter on the screen

    def test_the_same_model_gives_the_same_pixels(self):
        def crate():
            model = turntable.Model()
            box = model.box(-8, 8, -10, 10, 0, 9, "red", chamfer=1.5)
            lid = [(-6.5, -8.5, 9), (6.5, -8.5, 9), (6.5, 8.5, 9), (-6.5, 8.5, 9)]
            box.mark(turntable.inset(lid, 0.2, 0.2), "blue")
            box.line([lid[0], lid[2]], "lamp", 0.8, facing=lid)
            model.drum(0, 0, 9, 15, 3, "blue", chamfer=0.5)
            model.wheel(8, 11, 0, 4, 4, "blue")
            return model
        for angle in (0, 67.5, 200):
            first = render(crate(), angle)
            self.assertEqual(first.tobytes(), render(crate(), angle).tobytes())
            self.assertNotEqual(first.tobytes(), render(crate(), angle + 22.5).tobytes())

    def test_helpers(self):
        quad = [(0, 0, 0), (10, 0, 0), (10, 0, 20), (0, 0, 20)]
        self.assertEqual(turntable.point_on(quad, 0.5, 0.25), (5, 0, 5))
        self.assertEqual(turntable.inset(quad, 0.1, 0.2, None, 0.4),
                         [(1, 0, 4), (9, 0, 4), (9, 0, 12), (1, 0, 12)])
        turned = turntable.turned([(1, 0)], (0, 0), 90)
        self.assertAlmostEqual(turned[0][0], 0)
        self.assertAlmostEqual(turned[0][1], 1)
        square = turntable.hull([(0, 0), (4, 0), (4, 4), (0, 4), (2, 2), (4, 0)])
        self.assertEqual(sorted(square), [(0, 0), (0, 4), (4, 0), (4, 4)])
        self.assertTrue(turntable.overlap(square, [(2, 2), (6, 2), (6, 6), (2, 6)]))
        self.assertFalse(turntable.overlap(square, [(4, 0), (8, 0), (8, 4), (4, 4)]))  # they touch
        self.assertFalse(turntable.overlap(square, [(5, 5), (7, 5), (7, 7), (5, 7)]))

    def test_the_script_of_the_guide_runs_through_draw_and_redraw(self):
        guide = (ROOT / "processes" / "code-drawn" / "turntable.md").read_text(encoding="utf-8")
        script = re.search(r"```python\n(.*?)```", guide, re.DOTALL)[1]
        self.assertIn("from turntable import", script)
        palette = dict(PALETTE, crate="#b98748", crate_light="#d2a563")
        with tempfile.TemporaryDirectory() as folder:
            art = Path(folder) / "art"
            art.mkdir()
            (art / "crate.py").write_text(script, encoding="utf-8")
            (art / "palette.json").write_text(
                "{" + ", ".join(f'"{name}": "{value}"' for name, value in palette.items()) + "}",
                encoding="utf-8")
            # A new interpreter: the import must work from the command line alone.
            drawn = run_script(SCRIPTS / "draw.py", art / "crate.py", art / "palette.json",
                               art / "crate.png", real=True)
            self.assertEqual(drawn.returncode, 0, drawn.stdout + drawn.stderr)
            with Image.open(art / "crate.png") as sheet:
                self.assertEqual(sheet.size, (64, 16 * 64))
                rows = {sheet.crop((0, y, 64, y + 64)).tobytes() for y in range(0, sheet.height, 64)}
            self.assertGreater(len(rows), 3)  # a square crate looks the same every quarter turn
            redrawn = run_script(SCRIPTS / "redraw.py", folder, "--check", real=True)
            self.assertEqual(redrawn.returncode, 0, redrawn.stdout + redrawn.stderr)
            self.assertIn("unchanged art/crate.png", redrawn.stdout)

    def test_the_example_truck_is_one_model_for_both_views(self):
        isometric = (ROOT / "examples" / "truck" / "truck-isometric.py").read_text(encoding="utf-8")
        self.assertIn('with_name("truck.py")', isometric)
        self.assertNotIn("Model(", isometric)


if __name__ == "__main__":
    unittest.main()
