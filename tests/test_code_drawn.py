import contextlib
import hashlib
import importlib.util
import io
import json
import re
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from tests.script_runner import run_script

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "processes" / "code-drawn" / "scripts" / "draw.py"
EXAMPLE = ROOT / "tests" / "fixtures" / "code-drawn"
# The references of the examples: update one only when its script, palette.json or Pillow changes.
COIN_PIXELS_SHA256 = "0ba8f7deaac124a00ef197071e1a49e11459df8d19c816865c01ba28d3b289f6"
CHARACTER_PIXELS_SHA256 = "42c9e53b79112e81c48fad66824dbb945723492d6d1716c19adba24c9a531a03"

# Error cases call main() in-process: only the command line contract needs a new interpreter.
spec = importlib.util.spec_from_file_location("draw_runner", RUNNER)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

spec = importlib.util.spec_from_file_location("draw_helpers", RUNNER.with_name("draw_helpers.py"))
helpers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helpers)


def run_draw(script, palette, output, *extra, real=False):
    return run_script(RUNNER, script, palette, output, *extra, real=real)


def draw_example(output, script="coin.py"):
    result = run_draw(EXAMPLE / script, EXAMPLE / "palette.json", output)
    result.check_returncode()
    return result


class TestCodeDrawn(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def assert_matches_the_reference(self, script, sha256):
        result = draw_example(self.folder / "drawn.png", script)
        self.assertEqual(result.stdout.splitlines(), ["drawn.png written (64x64)"])
        # Pixels, not bytes: the PNG compression may differ between OSes.
        with Image.open(self.folder / "drawn.png") as drawn:
            self.assertEqual(
                (drawn.format, drawn.mode, drawn.size,
                 hashlib.sha256(drawn.tobytes()).hexdigest()),
                ("PNG", "RGBA", (64, 64), sha256))

    def test_preview_enlarges_every_pixel(self):
        # Neither folder exists yet: the runner creates them.
        output = self.folder / "nested" / "out" / "coin.png"
        enlarged = self.folder / "deep" / "prev" / "coin-preview.png"
        result = run_draw(EXAMPLE / "coin.py", EXAMPLE / "palette.json", output,
                          "--preview", str(enlarged), "--scale", "3", real=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        with Image.open(output) as drawn, Image.open(enlarged) as preview:
            self.assertEqual(preview.size, (drawn.width * 3, drawn.height * 3))
            for x, y in ((0, 0), (32, 32), (40, 20), (63, 63)):
                colour = drawn.getpixel((x, y))
                for dx in range(3):
                    for dy in range(3):
                        self.assertEqual(preview.getpixel((x * 3 + dx, y * 3 + dy)), colour)
        draw_example(self.folder / "plain.png")
        self.assertEqual(output.read_bytes(), (self.folder / "plain.png").read_bytes())

    def test_version_names_python_and_pillow(self):
        result = run_script(RUNNER, "--version", real=True)
        result.check_returncode()
        self.assertRegex(result.stdout, r"^Python 3\.\d+\.\d+ Pillow \d+\.\d+")

    def test_example_matches_the_reference(self):
        self.assert_matches_the_reference("coin.py", COIN_PIXELS_SHA256)

    def test_character_matches_the_reference(self):
        self.assert_matches_the_reference("character.py", CHARACTER_PIXELS_SHA256)

    def test_the_script_of_the_pixel_art_guide_imports_the_helpers(self):
        guide = (ROOT / "processes" / "code-drawn" / "pixel-art.md").read_text(encoding="utf-8")
        script = self.write_file("coin.py", re.search(r"```python\n(.*?)```", guide, re.DOTALL)[1])
        palette = self.write_file("palette.json", '{"outline": "#112233", "gold": "#f2b632"}')
        # A new interpreter: the import must work from the command line alone.
        result = run_draw(script, palette, self.folder / "coin.png", "--palette-only", real=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        with Image.open(self.folder / "coin.png") as drawn:
            self.assertEqual([drawn.getpixel((x, 1)) for x in (0, 1)],
                             [(0x11, 0x22, 0x33, 255), (0xf2, 0xb6, 0x32, 255)])
            self.assertEqual(drawn.getpixel((0, 0))[3], 0)

    def test_mask_helpers_give_the_masks_of_the_character(self):
        # The character holds its own copy, as the scripts written before the module do.
        character = runpy.run_path(str(EXAMPLE / "character.py"))
        size = (character["SIZE"] * character["SCALE"],) * 2
        shape, box = "rounded_rectangle", (78, 120, 178, 204)
        part, copy = helpers.mask(size, shape, box, radius=30), character["mask"](shape, box, radius=30)
        self.assertEqual(part.tobytes(), copy.tobytes())
        for offset in (-20, 10):
            band = helpers.band(part, offset)
            self.assertIsNotNone(band.getbbox())
            self.assertEqual(band.tobytes(), character["band"](copy, offset).tobytes())

    def test_round_shading_keeps_the_light_side_when_mirrored_like_the_courier(self):
        courier = runpy.run_path(str(ROOT / "examples" / "courier" / "courier-walk.py"))
        width, height = size = courier["SIZE"]
        palette = {f"m-{step}": (step, 0, 0, 255) for step in range(1, 6)}
        faces = helpers.ball(helpers.part(size, "ellipse", (4, 6, 15, 17)))
        for mirrored, shape, left in ((False, faces, 4),
                                      (True, helpers.mirror(faces, width), width - 16)):
            with self.subTest(mirrored=mirrored):
                image = Image.new("RGBA", size)
                helpers.shade_round(ImageDraw.Draw(image), palette, shape, "m",
                                    courier["LIGHT"], courier["CUTS"])
                # Lit from the upper left: each pixel against the opposite one of the ball.
                for x, y in ((1, 11), (2, 8)):
                    self.assertGreater(image.getpixel((left + x, y))[0],
                                       image.getpixel((left + 11 - x, 23 - y))[0])
                # The courier, the complete example, gives the same shades.
                figure = courier["Figure"](mirrored)
                figure.add(faces, "m")
                self.assertEqual({(x, y): ("m", image.getpixel((x, y))[0])
                                  for x in range(width) for y in range(height)
                                  if image.getpixel((x, y))[3]}, figure.pixels)

    def test_pixel_helpers_shade_outline_and_fill_a_ground(self):
        palette = {"m-1": "#000000", "m-2": "#777777", "m-3": "#ffffff"}
        light = (-1, -1)  # the upper left
        pixels = helpers.part((8, 8), "rectangle", (2, 2, 5, 5))
        image = Image.new("RGBA", (8, 8))
        helpers.shade(ImageDraw.Draw(image), palette, pixels, "m", 2, 1, light)
        self.assertEqual([image.getpixel((n, n))[0] for n in (2, 3, 5)], [255, 0x77, 0])
        self.assertEqual(helpers.lone(image), [])
        image.putpixel((3, 3), (255, 0, 0, 255))
        self.assertEqual(helpers.lone(image), [(3, 3)])
        dark, around = helpers.outline(pixels, light), helpers.outline(pixels)
        self.assertEqual(((6, 3) in dark, (1, 3) in dark, (1, 3) in around), (True, False, True))
        tile = helpers.ground(palette, "m", 2, [((0, 0, 3), (1, 0, 3))], 8, 4, 1)
        self.assertEqual({colour[0] for _, colour in tile.getcolors()}, {0x77, 255})

    def write_file(self, name, content):
        path = self.folder / name
        path.write_text(content, encoding="utf-8")
        return path

    def draw_pixels(self, pixels):
        """Runs --palette-only on an image of one row holding the given RGBA pixels."""
        palette = self.write_file("palette.json", '{"ink": "#112233", "glow": "#44556680"}')
        script = self.write_file(
            "row.py",
            "from PIL import Image\n"
            "def draw(palette):\n"
            f"    pixels = {pixels!r}\n"
            "    image = Image.new('RGBA', (len(pixels), 1))\n"
            "    for x, pixel in enumerate(pixels):\n"
            "        image.putpixel((x, 0), pixel)\n"
            "    return image\n",
        )
        return run_draw(script, palette, self.folder / "out" / "row.png", "--palette-only",
                        "--preview", str(self.folder / "out" / "preview.png"))

    def test_palette_only_passes_palette_colours_and_fully_transparent_pixels(self):
        result = self.draw_pixels([
            (0x11, 0x22, 0x33, 255), (0x11, 0x22, 0x33, 7),  # alpha ignored for "#rrggbb"
            (0x44, 0x55, 0x66, 0x80),
            (250, 1, 99, 0),
        ])
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout.splitlines(), ["row.png written (4x1), palette check passed"])
        self.assertTrue((self.folder / "out" / "row.png").is_file())
        self.assertTrue((self.folder / "out" / "preview.png").is_file())

    def test_palette_only_fails_on_off_palette_pixels_and_writes_nothing(self):
        result = self.draw_pixels([(0x11, 0x22, 0x33, 255), (1, 2, 3, 255)])
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stdout.splitlines(),
                         ["#010203: 1 pixel, e.g. at (1, 0)", "1 off-palette pixel, nothing written"])
        self.assertFalse((self.folder / "out").exists())

        # A wrong alpha of an "#rrggbbaa" entry, then more colours than are listed.
        result = self.draw_pixels(
            [(0x44, 0x55, 0x66, 255)] + [(n, 0, 0, 255) for n in range(1, 6)] + [(5, 0, 0, 9)])
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "#050000: 2 pixels, e.g. at (5, 0)",
            "#445566: 1 pixel, e.g. at (0, 0)",
            "#010000: 1 pixel, e.g. at (1, 0)",
            "#020000: 1 pixel, e.g. at (2, 0)",
            "#030000: 1 pixel, e.g. at (3, 0)",
            "7 off-palette pixels, nothing written",
        ])
        self.assertFalse((self.folder / "out").exists())

    def animation(self, frames, settings=""):
        """A script whose frame i is a (width, height) image holding one "ink" box, or nothing."""
        self.write_file("palette.json", '{"ink": "#112233"}')
        return self.write_file(
            "anim.py",
            "from PIL import Image\n"
            f"FRAMES = {len(frames)}\n{settings}"
            "def draw(palette, frame):\n"
            f"    size, box = {frames!r}[frame]\n"
            "    image = Image.new('RGBA', size)\n"
            "    if box:\n"
            "        image.paste(palette['ink'], box)\n"
            "    return image\n",
        )

    # Three 4x3 frames standing on the bottom row.
    WALK = [((4, 3), (0, 1, 1, 3)), ((4, 3), (1, 0, 2, 3)), ((4, 3), (2, 2, 3, 3))]

    def test_animation_writes_strip_frame_data_and_looping_gif(self):
        script = self.animation(self.WALK, "FRAME_MS = 80\nGROUNDED = True\n")
        for run in ("first", "second"):
            out = self.folder / run
            result = run_draw(script, self.folder / "palette.json", out / "walk.png",
                              "--preview", str(out / "walk.gif"), "--scale", "2",
                              "--ground", "#5a8a46")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual([line.split(":")[0] for line in result.stdout.splitlines()[:-1]],
                         ["ok   size", "ok   visible", "ok   grounded", "ok   integrity"])
        for name in ("walk.png", "walk.json"):
            self.assertEqual((self.folder / "first" / name).read_bytes(),
                             (self.folder / "second" / name).read_bytes())
        self.assertEqual(json.loads((out / "walk.json").read_text(encoding="utf-8")),
                         {"image": "walk.png", "frames": 3, "frameWidth": 4, "frameHeight": 3,
                          "frameMs": 80})
        ink, ground = (0x11, 0x22, 0x33), (0x5a, 0x8a, 0x46)
        with Image.open(out / "walk.png") as strip, Image.open(out / "walk.gif") as gif:
            self.assertEqual(strip.size, (12, 3))
            self.assertEqual((gif.n_frames, gif.size, gif.info["loop"]), (3, (8, 6), 0))
            for i, (_, (left, top, _, _)) in enumerate(self.WALK):
                self.assertEqual(strip.getpixel((i * 4 + left, top)), (*ink, 255))
                gif.seek(i)
                self.assertEqual(gif.info["duration"], 80)
                shown = gif.convert("RGB")
                # Nearest-neighbour: the whole 2x2 block of the pixel, nothing blended.
                for dx, dy in ((0, 0), (1, 1)):
                    self.assertEqual(shown.getpixel((left * 2 + dx, top * 2 + dy)), ink)
                self.assertEqual(shown.getpixel((7, 0)), ground)

        # Without FRAME_MS a frame lasts 100 ms, and a .png preview enlarges the strip. The last
        # frame may be empty: an effect that disappears.
        script = self.animation(self.WALK + [((4, 3), None)])
        result = run_draw(script, self.folder / "palette.json", self.folder / "plain.png",
                          "--preview", str(self.folder / "big.png"), "--scale", "2")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads((self.folder / "plain.json").read_text(encoding="utf-8"))
        self.assertEqual(data["frameMs"], 100)
        with Image.open(self.folder / "big.png") as preview:
            self.assertEqual((preview.format, preview.size), ("PNG", (32, 6)))

    def test_each_failing_frame_check_writes_nothing(self):
        first = self.WALK[0]
        cases = [
            ("size", [first, ((5, 3), (0, 1, 1, 3))], ""),
            ("visible", [first, ((4, 3), None), first], ""),
            ("grounded", [first, ((4, 3), (0, 0, 1, 2))], "GROUNDED = True\n"),
            ("integrity", [((12, 3), (0, 0, 5, 3)), ((12, 3), (0, 0, 8, 3))], ""),
        ]
        for check, frames, settings in cases:
            with self.subTest(check=check):
                script = self.animation(frames, settings)
                result = run_draw(script, self.folder / "palette.json",
                                  self.folder / "out" / "anim.png",
                                  "--preview", str(self.folder / "out" / "anim.gif"),
                                  "--ground", "#000000")
                self.assertEqual(result.returncode, 1, result.stderr)
                failed = [line.split(":")[0] for line in result.stdout.splitlines()
                          if not line.startswith("ok")]
                self.assertEqual(failed, [f"FAIL {check}"], result.stdout)
                self.assertFalse((self.folder / "out").exists())

    def test_palette_only_checks_the_whole_strip(self):
        self.write_file("palette.json", '{"ink": "#112233"}')
        script = self.write_file(
            "anim.py",
            "from PIL import Image\n"
            "FRAMES = 2\n"
            "def draw(palette, frame):\n"
            "    return Image.new('RGBA', (2, 1), ['#112233', '#010203'][frame])\n",
        )
        result = run_draw(script, self.folder / "palette.json", self.folder / "out" / "anim.png",
                          "--palette-only")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("#010203: 2 pixels, e.g. at (2, 0)", result.stdout.splitlines())
        self.assertFalse((self.folder / "out").exists())

    def variants(self, settings="", size="(2, 2)"):
        """2 directions x 2 sails: the red of a pixel is the row, the green the frame."""
        self.write_file("palette.json", '{"ink": "#112233"}')
        return self.write_file(
            "ship.py",
            '"""A ship.\n\ndraw: palette=palette.json output=ship.png\n"""\n'
            "from PIL import Image\n"
            'VARIANTS = {"direction": ["down", "left"], "sail": ["none", "full"]}\n'
            f"{settings}"
            "def draw(palette, direction, sail, frame=0):\n"
            "    row = 2 * ['down', 'left'].index(direction) + ['none', 'full'].index(sail)\n"
            f"    return Image.new('RGBA', {size}, (row, frame, 0, 255))\n",
        )

    ROWS = [("down", "none"), ("down", "full"), ("left", "none"), ("left", "full")]

    def test_variants_write_one_row_per_combination_with_their_data(self):
        for settings, count in (("", 1), ("FRAMES = 3\n", 3)):
            with self.subTest(frames=count):
                script = self.variants(settings)
                written = []
                for _ in range(2):
                    result = run_draw(script, self.folder / "palette.json", self.folder / "ship.png")
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    written.append([(self.folder / name).read_bytes()
                                    for name in ("ship.png", "ship.json")])
                self.assertEqual(*written)
                with Image.open(self.folder / "ship.png") as sheet:
                    self.assertEqual(sheet.size, (2 * count, 8))
                    for row in range(4):
                        for frame in range(count):
                            self.assertEqual(sheet.getpixel((frame * 2, row * 2)), (row, frame, 0, 255))
                self.assertEqual(json.loads(written[0][1]), {
                    "image": "ship.png", "frames": count, "frameWidth": 2, "frameHeight": 2,
                    "frameMs": 100,
                    "rows": [{"variant": {"direction": direction, "sail": sail}, "y": 2 * row}
                             for row, (direction, sail) in enumerate(self.ROWS)]})
        # The batch command writes the same sheet and data.
        redrawn = subprocess.run(
            [sys.executable, str(RUNNER.with_name("redraw.py")), str(self.folder), "--check"],
            capture_output=True, text=True)
        self.assertEqual(redrawn.returncode, 0, redrawn.stdout + redrawn.stderr)

    def test_a_failing_row_is_named_and_nothing_is_written(self):
        cases = [
            ("size", "", "(3 if (direction, sail) == ('left', 'none') else 2, 2)", [],
             "FAIL size: direction=left, sail=none is 3x2, the first image is 2x2"),
            ("frame check", "FRAMES = 2\nGROUNDED = True\n",
             "(2, 3 if (sail, frame) == ('full', 1) else 2)", [],
             "FAIL grounded: direction=down, sail=full: lowest opaque row of each frame [1, 2]"),
            # Only the last row is off the palette.
            ("palette", "", "(2, 2)", ["--palette-only"], "#000000: 4 pixels, e.g. at (0, 6)"),
        ]
        for case, settings, size, options, line in cases:
            with self.subTest(case=case):
                script = self.variants(settings, size)
                if case == "palette":
                    text = script.read_text(encoding="utf-8").replace(
                        "(row, frame, 0, 255)", "'#000000' if row == 3 else palette['ink']")
                    script.write_text(text, encoding="utf-8")
                result = run_draw(script, self.folder / "palette.json",
                                  self.folder / "out" / "ship.png", *options)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn(line, result.stdout.splitlines())
                self.assertFalse((self.folder / "out").exists())

    def test_only_draws_the_matching_rows_into_the_preview(self):
        script = self.variants("FRAMES = 2\n")
        palette, output = self.folder / "palette.json", self.folder / "ship.png"
        preview = self.folder / "prev.png"
        for options, rows in (
                (["--only", "sail=full"], [1, 3]),
                (["--only", "sail=full", "--only", "direction=left"], [3]),
                (["--only", "direction=down", "--only", "direction=left", "--only", "sail=none"], [0, 2])):
            with self.subTest(options=options):
                result = run_draw(script, palette, output, "--preview", str(preview), "--scale", "1",
                                  *options)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                with Image.open(preview) as shown, Image.open(output) as sheet:
                    self.assertEqual((shown.size, sheet.size), ((4, 2 * len(rows)), (4, 8)))
                    self.assertEqual([shown.getpixel((0, 2 * i))[0] for i in range(len(rows))], rows)
        gif = self.folder / "prev.gif"
        result = run_draw(script, palette, output, "--preview", str(gif), "--scale", "1",
                          "--ground", "#000000", "--only", "sail=full")
        self.assertEqual(result.returncode, 0, result.stderr)
        with Image.open(gif) as shown:
            self.assertEqual((shown.n_frames, shown.size), (2, (2, 4)))
        result = run_draw(script, palette, self.folder / "out" / "ship.png",
                          "--preview", str(preview), "--only", "sail=half")
        self.assertEqual(result.returncode, 2)
        self.assertIn("sail=half", result.stderr)
        self.assertFalse((self.folder / "out").exists())

    def test_rows_without_frames_preview_as_a_grid_or_one_after_the_other(self):
        script = self.variants("FRAME_MS = 70\n")
        palette, output = self.folder / "palette.json", self.folder / "ship.png"
        preview, gif = self.folder / "prev.png", self.folder / "prev.gif"
        for options, size, cells in (
                (["--columns", "3"], (6, 4), {(0, 0): 0, (1, 0): 1, (2, 0): 2, (0, 1): 3}),
                (["--columns", "2", "--only", "sail=full"], (4, 2), {(0, 0): 1, (1, 0): 3}),
                (["--columns", "9"], (8, 2), {(3, 0): 3})):
            with self.subTest(options=options):
                result = run_draw(script, palette, output, "--preview", str(preview), "--scale", "1",
                                  *options)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                with Image.open(preview) as shown, Image.open(output) as sheet:
                    self.assertEqual((shown.size, sheet.size), (size, (2, 8)))
                    for (column, row), red in cells.items():
                        self.assertEqual(shown.getpixel((2 * column, 2 * row)), (red, 0, 0, 255))
        # The cell left empty by the grid takes the ground colour, like the rest of the preview.
        result = run_draw(script, palette, output, "--preview", str(preview), "--scale", "2",
                          "--columns", "3", "--ground", "#0a141e")
        self.assertEqual(result.returncode, 0, result.stderr)
        with Image.open(preview) as shown:
            self.assertEqual((shown.size, shown.getpixel((11, 7))), ((12, 8), (10, 20, 30, 255)))
        # A GIF shows the rows one after the other.
        result = run_draw(script, palette, output, "--preview", str(gif), "--scale", "3",
                          "--ground", "#000000", "--only", "direction=left")
        self.assertEqual(result.returncode, 0, result.stderr)
        with Image.open(gif) as shown:
            self.assertEqual((shown.n_frames, shown.size, shown.info["loop"]), (2, (6, 6), 0))
            for frame, red in enumerate((2, 3)):
                shown.seek(frame)
                self.assertEqual(shown.info["duration"], 70)
                self.assertEqual(shown.convert("RGB").getpixel((5, 5)), (red, 0, 0))
        for case, options, word in (
                ("gif without ground", ["--preview", str(gif)], "--ground"),
                ("columns without preview", ["--columns", "2"], "--preview"),
                ("columns with a gif", ["--preview", str(gif), "--ground", "#000000", "--columns", "2"],
                 ".png preview")):
            with self.subTest(case=case):
                result = run_draw(script, palette, self.folder / "out" / "ship.png", *options)
                self.assertEqual(result.returncode, 2)
                self.assertIn(word, result.stderr)
                self.assertFalse((self.folder / "out").exists())
        result = run_draw(EXAMPLE / "coin.py", EXAMPLE / "palette.json", self.folder / "out" / "coin.png",
                          "--preview", str(preview), "--columns", "2")
        self.assertEqual(result.returncode, 2)
        self.assertIn("VARIANTS", result.stderr)
        self.assertFalse((self.folder / "out").exists())
        # The batch command writes no GIF for a sheet of rows either.
        gif.unlink()
        script.write_text(script.read_text(encoding="utf-8").replace(
            "output=ship.png", "output=ship.png preview=prev.gif"), encoding="utf-8")
        redrawn = run_script(RUNNER.with_name("redraw.py"), self.folder)
        self.assertEqual(redrawn.returncode, 1, redrawn.stderr)
        self.assertIn("failed ship.py: a GIF preview is written by", redrawn.stdout)
        self.assertFalse(gif.exists())

    def test_bad_animation_settings_report_one_line(self):
        palette = self.write_file("palette.json", '{"ink": "#112233"}')
        for name, settings in (("FRAMES", "FRAMES = 1\n"), ("FRAME_MS", "FRAMES = 2\nFRAME_MS = 0\n")):
            with self.subTest(name=name):
                script = self.write_file("bad.py", settings + "def draw(palette, frame):\n    pass\n")
                self.assert_draw_error(script, palette, str(script), name)
        result = run_draw(self.animation(self.WALK), palette, self.folder / "out" / "anim.png",
                          "--preview", str(self.folder / "out" / "anim.gif"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("--ground", result.stderr)
        self.assertFalse((self.folder / "out").exists())

    def draw_in_process(self, script, palette):
        with contextlib.redirect_stdout(io.StringIO()):
            runner.main(str(script), str(palette), str(self.folder / "out.png"))

    def assert_draw_error(self, script, palette, *expected_parts):
        with self.assertRaises(runner.DrawError) as raised:
            self.draw_in_process(script, palette)
        lines = str(raised.exception).splitlines()
        self.assertEqual(len(lines), 1, lines)
        for part in expected_parts:
            self.assertIn(part, lines[0])

    def test_missing_palette_colour_reports_one_line_and_keeps_dict_behaviour(self):
        palette = self.write_file("palette.json", '{"ink": "#112233", "glow": "#11223380"}')
        dict_script = self.write_file(
            "dict_ops.py",
            "from PIL import Image\n"
            "def draw(palette):\n"
            "    assert palette['ink'] == '#112233'\n"
            "    assert 'ink' in palette and 'shadow' not in palette\n"
            "    assert palette.get('ink') == '#112233'\n"
            "    assert palette.get('shadow', '#000000') == '#000000'\n"
            "    assert set(palette) == {'ink', 'glow'}\n"
            "    return Image.new('RGBA', (4, 4), palette['ink'])\n",
        )
        self.draw_in_process(dict_script, palette)

        missing_script = self.write_file(
            "missing_colour.py",
            "from PIL import Image\n"
            "def draw(palette):\n"
            "    return Image.new('RGBA', (4, 4), palette['shadow'])\n",
        )
        # The command line contract of every DrawError: exit code 2 and one line on stderr.
        result = run_draw(missing_script, palette, self.folder / "out.png", real=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        lines = result.stderr.splitlines()
        self.assertEqual(len(lines), 1, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertIn("shadow", lines[0])
        self.assertIn(str(palette), lines[0])

    def test_missing_draw_function_reports_one_line(self):
        palette = self.write_file("palette.json", '{"ink": "#112233"}')
        script = self.write_file("no_draw.py", "VALUE = 1\n")
        self.assert_draw_error(script, palette, str(script))

    def test_non_image_return_reports_one_line(self):
        palette = self.write_file("palette.json", '{"ink": "#112233"}')
        script = self.write_file("bad_return.py", "def draw(palette):\n    return 'not an image'\n")
        self.assert_draw_error(script, palette, str(script))

    def test_invalid_palette_files_report_one_line(self):
        script = EXAMPLE / "coin.py"
        missing = self.folder / "absent.json"
        with self.subTest(case="missing"):
            self.assert_draw_error(script, missing, str(missing))

        cases = [
            ("invalid_json", "{not json", ()),
            ("not_object", '["#112233"]', ()),
            ("short_hex", '{"ink": "#fff"}', ("ink",)),
            ("named_colour", '{"ink": "red"}', ("ink",)),
            ("non_string", '{"ink": 123}', ("ink",)),
        ]
        for label, content, extra_parts in cases:
            with self.subTest(case=label):
                palette = self.write_file(f"{label}.json", content)
                self.assert_draw_error(script, palette, str(palette), *extra_parts)

    def test_script_exception_keeps_traceback(self):
        palette = self.write_file("palette.json", '{"ink": "#112233"}')
        script = self.write_file("value_error.py", "def draw(palette):\n    raise ValueError('boom')\n")
        with self.assertRaises(ValueError):
            self.draw_in_process(script, palette)
        # A KeyError of the script's own is not a missing colour.
        script = self.write_file("key_error.py", "def draw(palette):\n    return {'a': 1}['missing']\n")
        result = run_draw(script, palette, self.folder / "out.png", real=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Traceback", result.stderr)
        self.assertIn("KeyError", result.stderr)


if __name__ == "__main__":
    unittest.main()
