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

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "processes" / "setup" / "scripts" / "asset_data.py"
FIXTURE = ROOT / "tests" / "fixtures" / "contract"

# Cases call main() in-process: only the command line contract needs a new interpreter.
spec = importlib.util.spec_from_file_location("asset_data", SCRIPT)
asset_data = importlib.util.module_from_spec(spec)
spec.loader.exec_module(asset_data)


def sprite(size, *boxes):
    """A transparent image with one opaque rectangle per box (corners inside the box)."""
    image = Image.new("RGBA", size)
    for box in boxes:
        ImageDraw.Draw(image).rectangle(box, fill="#2b1d14")
    return image


class TestAssetData(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        for name in ("contract.json", "palette.json"):
            shutil.copy(FIXTURE / name, self.folder)
        self.data = self.folder / "asset.json"

    def arguments(self, image, kind, *options):
        image.save(self.folder / "asset.png")
        return [str(self.folder / "contract.json"), str(self.folder / "asset.png"),
                "--kind", kind, *options]

    def written(self, image, kind, *options):
        self.assertEqual(asset_data.main(self.arguments(image, kind, *options)), 0)
        return json.loads(self.data.read_bytes())

    def test_character_from_the_command_line(self):
        image = sprite((16, 24), (3, 4, 10, 21))
        image.putpixel((0, 23), (0, 0, 0, 127))  # not opaque: outside the box
        result = subprocess.run(
            [sys.executable, str(SCRIPT), *self.arguments(image, "character")],
            capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        expected = {"image": "asset.png", "width": 16, "height": 24,
                    "anchor": [7, 21], "box": [3, 4, 11, 22]}
        self.assertEqual(self.data.read_bytes(),
                         (json.dumps(expected, indent=2) + "\n").encode())
        # A centre anchor is the middle of the box.
        self.assertEqual(self.written(sprite((16, 16), (2, 4, 9, 13)), "icon")["anchor"], [6, 9])

    def test_building_with_a_footprint(self):
        image = sprite((48, 64), (4, 10, 43, 62))
        data = self.written(image, "building", "--footprint", "3x2")
        self.assertEqual(list(data), ["image", "width", "height", "anchor", "box", "footprint"])
        self.assertEqual(data["anchor"], [24, 62])
        self.assertEqual(data["footprint"], {"columns": 3, "rows": 2, "unit": 16})
        first = self.data.read_bytes()
        self.written(image, "building", "--footprint", "3x2")
        self.assertEqual(self.data.read_bytes(), first)
        self.assertNotIn("footprint", self.written(image, "building"))

    def test_strip_keeps_its_data_and_is_measured_on_the_first_frame(self):
        strip = {"image": "asset.png", "frames": 2, "frameWidth": 16, "frameHeight": 24,
                 "frameMs": 125}
        self.data.write_text(json.dumps(strip), encoding="utf-8")
        image = sprite((32, 24), (4, 4, 11, 21), (16, 0, 31, 23))
        data = self.written(image, "character")
        self.assertEqual(list(data), [*strip, "width", "height", "anchor", "box"])
        self.assertEqual(data, {**strip, "width": 32, "height": 24,
                                "anchor": [8, 21], "box": [4, 4, 12, 22]})
        first = self.data.read_bytes()
        self.written(image, "character")
        self.assertEqual(self.data.read_bytes(), first)

    def test_errors_exit_2_with_one_line_and_write_nothing(self):
        good = sprite((16, 24), (4, 4, 11, 23))
        cases = {
            "transparent": (Image.new("RGBA", (16, 24)), "character"),
            "unknown kind": (good, "dragon"),
            **{f"footprint {value}": (good, "character", "--footprint", value)
               for value in ("3", "0x2", "3x2x1", "-1x2")},
        }
        for case, (image, kind, *options) in cases.items():
            with self.subTest(case=case):
                arguments = self.arguments(image, kind, *options)
                errors = io.StringIO()
                with contextlib.redirect_stderr(errors):
                    try:
                        code = asset_data.main(arguments)
                    except SystemExit as stop:  # argparse's own refusals
                        code = stop.code
                self.assertEqual(code, 2)
                self.assertEqual(len(errors.getvalue().splitlines()), 1, errors.getvalue())
                self.assertFalse(self.data.exists())
        # A data file that is invalid, or not an asset's (a palette of the same name), is kept.
        for content in ("{", '{"ink": "#2b1d14"}'):
            self.data.write_text(content, encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()) as errors:
                self.assertEqual(asset_data.main(self.arguments(good, "character")), 2)
            self.assertEqual(len(errors.getvalue().splitlines()), 1, errors.getvalue())
            self.assertEqual(self.data.read_text(encoding="utf-8"), content)

    def test_undecided_anchor_or_unit_exits_2_naming_it(self):
        path = self.folder / "contract.json"
        contract = json.loads(path.read_text(encoding="utf-8"))
        contract["unit"] = contract["kinds"]["building"]["anchor"] = None
        path.write_text(json.dumps(contract), encoding="utf-8")
        good = sprite((16, 24), (4, 4, 11, 23))
        for name, arguments in (
                ("kinds.building.anchor", self.arguments(good, "building")),
                ("unit", self.arguments(good, "character", "--footprint", "1x1"))):
            with contextlib.redirect_stderr(io.StringIO()) as errors:
                self.assertEqual(asset_data.main(arguments), 2)
            [line] = errors.getvalue().splitlines()
            self.assertTrue(line.startswith(f"{name} is undecided"), line)
            self.assertFalse(self.data.exists())
        self.written(good, "character")  # without a footprint, the unit is not needed


if __name__ == "__main__":
    unittest.main()
