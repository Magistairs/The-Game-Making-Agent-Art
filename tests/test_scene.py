import contextlib
import importlib.util
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from tests.script_runner import run_script

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "processes" / "setup" / "scripts" / "scene.py"
FIXTURE = ROOT / "tests" / "fixtures" / "contract"

# Cases call main() in-process: only the command line contract needs a new interpreter.
spec = importlib.util.spec_from_file_location("scene", SCRIPT)
scene = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scene)

GRASS, RED, BLUE = (40, 160, 40, 255), (200, 0, 0, 255), (0, 0, 200, 255)


class TestScene(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        for name in ("contract.json", "palette.json"):  # unit 16
            shutil.copy(FIXTURE / name, self.folder)
        self.output = self.folder / "mockup.png"
        self.picture("grass.png", (16, 16), ((0, 0, 16, 16), GRASS))

    def picture(self, name, size, *areas):
        """A transparent PNG with one filled (left, top, right, bottom) area per pair."""
        image = Image.new("RGBA", size)
        for box, colour in areas:
            image.paste(colour, box)
        image.save(self.folder / name)

    def arguments(self, objects=(), rows=("ggg", "ggg"), tiles=None):
        objects = [dict(zip(("file", "kind", "cell"), entry)) for entry in objects]
        content = {"tiles": tiles or {"g": "grass.png"}, "map": list(rows), "objects": objects}
        (self.folder / "scene.json").write_text(json.dumps(content), encoding="utf-8")
        return [str(self.folder / "contract.json"), str(self.folder / "scene.json"),
                str(self.output)]

    def drawn(self, objects, **content):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(scene.main(self.arguments(objects, **content)), 0)
        with Image.open(self.output) as image:
            return image.convert("RGBA")

    def area(self, image, colour):
        """The box around the pixels of one colour."""
        mask = Image.new("L", image.size)
        pixels, marks = image.load(), mask.load()
        for y in range(image.height):
            for x in range(image.width):
                marks[x, y] = 255 if pixels[x, y] == colour else 0
        return mask.getbbox()

    def test_command_line_size_lines_and_same_bytes(self):
        self.picture("hero.png", (16, 24), ((4, 4, 12, 22), RED))  # 18 px high
        arguments = self.arguments([("hero.png", "character", [1, 1])])
        command = [sys.executable, str(SCRIPT), *arguments, "--scale", "3"]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout, "hero.png character: 18 px, 1.12 units\n")
        first = self.output.read_bytes()
        self.assertEqual(run_script(SCRIPT, *arguments, "--scale", "3").returncode, 0)
        self.assertEqual(self.output.read_bytes(), first)
        with Image.open(self.output) as image:
            self.assertEqual(image.size, (3 * 16 * 3, 2 * 16 * 3))
            # Nearest-neighbour: only the two source colours.
            self.assertEqual({colour for _, colour in image.convert("RGBA").getcolors()},
                             {GRASS, RED})

    def test_anchor_placement(self):
        # Each case stands on cell [1, 1] of a 3x3 map: pixels 16 to 32 both ways.
        self.picture("hero.png", (16, 24), ((4, 4, 12, 22), RED))
        self.picture("gem.png", (16, 16), ((2, 2, 8, 8), RED))
        self.picture("walk.png", (32, 24), ((4, 4, 12, 22), RED), ((16, 0, 32, 24), BLUE))
        (self.folder / "walk.json").write_text(json.dumps(
            {"image": "walk.png", "frames": 2, "frameWidth": 16, "frameHeight": 24}))
        self.picture("sign.png", (16, 16), ((0, 0, 4, 4), RED))
        (self.folder / "sign.json").write_text(json.dumps({"image": "sign.png", "anchor": [0, 0]}))
        self.picture("coin.png", (16, 16), ((2, 2, 8, 8), RED))
        (self.folder / "coin.json").write_text('{"ink": "#2b1d14"}')  # not an asset data file
        cases = {
            ("hero.png", "character"): (20, 14, 28, 32),  # bottom of the box on the cell's
            ("gem.png", "icon"): (21, 21, 27, 27),  # middle of the box on the cell's
            ("coin.png", "icon"): (21, 21, 27, 27),
            ("walk.png", "character"): (20, 14, 28, 32),  # first frame only
            ("sign.png", "icon"): (24, 24, 28, 28),  # the data file's anchor
        }
        for (file, kind), box in cases.items():
            with self.subTest(file=file):
                image = self.drawn([(file, kind, [1, 1])], rows=("ggg",) * 3)
                self.assertEqual(self.area(image, RED), box)
                self.assertIsNone(self.area(image, BLUE))

    def test_lower_objects_are_drawn_in_front(self):
        self.picture("red.png", (16, 24), ((0, 0, 16, 24), RED))
        self.picture("blue.png", (16, 24), ((0, 0, 16, 24), BLUE))
        red, blue = ("red.png", "character"), ("blue.png", "character")
        # The lower one is listed first and still covers the other.
        image = self.drawn([(*red, [0, 1]), (*blue, [0, 0])])
        self.assertEqual(image.getpixel((8, 10)), RED)
        # Same anchor: the list order decides.
        image = self.drawn([(*red, [0, 1]), (*blue, [0, 1])])
        self.assertEqual(image.getpixel((8, 20)), BLUE)

    def sheet(self, data='{"tileSize": 16, "columns": 2}'):
        """A 2x2 sheet: grass, red / blue, grass."""
        self.picture("set.png", (32, 32), ((0, 0, 32, 32), GRASS), ((16, 0, 32, 16), RED),
                     ((0, 16, 16, 32), BLUE))
        if data:
            (self.folder / "set.json").write_text(data)

    def test_one_tile_of_a_sheet(self):
        self.sheet()
        tiles = {"a": {"file": "set.png", "tile": 1}, "b": {"file": "set.png", "tile": 2}}
        image = self.drawn([], rows=("ab",), tiles=tiles)
        self.assertEqual(image.size, (32, 16))
        self.assertEqual(self.area(image, RED), (0, 0, 16, 16))
        self.assertEqual(self.area(image, BLUE), (16, 0, 32, 16))

    def test_errors_exit_2_with_one_line_and_write_nothing(self):
        self.sheet()
        self.picture("bare.png", (32, 32), ((0, 0, 32, 32), GRASS))
        self.picture("hero.png", (16, 24), ((4, 4, 12, 22), RED))
        self.picture("big.png", (32, 32), ((0, 0, 32, 32), GRASS))
        hero = ("hero.png", "character", [0, 0])
        (self.folder / "big.json").mkdir()  # a data file that cannot be read
        cases = {
            "big.json": {"objects": [("big.png", "icon", [0, 0])]},
            "'x'": {"rows": ("ggx",)},
            "row 1": {"rows": ("ggg", "gg")},
            "none.png": {"objects": [("none.png", "character", [0, 0])]},
            "lost.png": {"tiles": {"g": "lost.png"}},
            "big.png": {"tiles": {"g": "big.png"}},
            "tile 4 is outside": {"tiles": {"g": {"file": "set.png", "tile": 4}}},
            "tile -1 is outside": {"tiles": {"g": {"file": "set.png", "tile": -1}}},
            "bare.json": {"tiles": {"g": {"file": "bare.png", "tile": 0}}},
            "dragon": {"objects": [("hero.png", "dragon", [0, 0])]},
            **{f"[{column}, {row}]": {"objects": [hero, (*hero[:2], [column, row])]}
               for column, row in ((3, 0), (0, 2), (-1, 0))},
        }
        for expected, content in cases.items():
            with self.subTest(expected=expected):
                errors = io.StringIO()
                with contextlib.redirect_stderr(errors):
                    self.assertEqual(scene.main(self.arguments(**content)), 2)
                self.assertEqual(len(errors.getvalue().splitlines()), 1, errors.getvalue())
                self.assertIn(expected, errors.getvalue())
                self.assertFalse(self.output.exists())

    def test_undecided_unit_or_anchor_exits_2_naming_it(self):
        self.picture("hero.png", (16, 24), ((4, 4, 12, 22), RED))
        path = self.folder / "contract.json"
        contract = json.loads(path.read_text(encoding="utf-8"))
        arguments = self.arguments([("hero.png", "character", [0, 0])])
        for target, field, name in ((contract["kinds"]["character"], "anchor",
                                     "kinds.character.anchor"), (contract, "unit", "unit")):
            decided, target[field] = target[field], None
            path.write_text(json.dumps(contract), encoding="utf-8")
            target[field] = decided
            with contextlib.redirect_stderr(io.StringIO()) as errors:
                self.assertEqual(scene.main(arguments), 2)
            [line] = errors.getvalue().splitlines()
            self.assertTrue(line.startswith(f"{name} is undecided"), line)
            self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
