"""Native-size guide and sheet processing."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from tests.script_runner import run_script

SCRIPTS = Path(__file__).resolve().parents[1] / "processes" / "agy-sprite" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from scale_guide import guide
from cut_sheet import cut


class NativeSize(unittest.TestCase):
    def test_guide_keeps_reference_pixels(self):
        with tempfile.TemporaryDirectory() as temporary:
            old = Path.cwd()
            try:
                os.chdir(temporary)
                Image.new("RGBA", (2, 3), "blue").save("ref.png")
                result = guide({"size": [12, 10], "frames": [{"box": [0, 0, 4, 5]}],
                                "references": [{"image": "ref.png", "position": [6, 3]}]})
                self.assertEqual(result.getpixel((0, 0)), (255, 255, 255, 255))
                self.assertEqual(result.getpixel((1, 1)), (255, 0, 255, 255))
                self.assertEqual(result.getpixel((7, 5)), (0, 0, 255, 255))
                self.assertEqual(result.getpixel((8, 5)), (255, 0, 255, 255))
            finally:
                os.chdir(old)

    def test_guide_fills_a_box_crops_a_reference_and_enlarges(self):
        with tempfile.TemporaryDirectory() as temporary, contextlib.chdir(temporary):
            strip = Image.new("RGBA", (4, 3), "blue")
            strip.paste("green", (2, 0, 4, 3))
            strip.save("ref.png")
            reference = {"image": "ref.png", "crop": [2, 0, 2, 3], "position": [6, 3]}
            spec = {"size": [12, 10], "frames": [{"box": [0, 0, 4, 5], "fill": "#8a8a8a"}],
                    "references": [reference], "scale": 3}
            expected = Image.new("RGBA", (12, 10), "#ff00ff")
            expected.paste("#8a8a8a", (0, 0, 4, 5))  # no border of another colour
            expected.paste("green", (6, 3, 8, 6))
            expected = expected.resize((36, 30), Image.Resampling.NEAREST)
            result = guide(spec)
            self.assertEqual((result.size, result.tobytes()), (expected.size, expected.tobytes()))
            for wrong, message in (({"scale": 1.5}, "scale"),
                                   ({"references": [{**reference, "crop": [3, 0, 2, 3]}]}, "crop outside")):
                with self.assertRaisesRegex(ValueError, message):
                    guide({**spec, **wrong})

    def test_cut_keeps_native_size_and_limits_colours(self):
        image = Image.new("RGB", (10, 10), "#ff00ff")
        image.paste("red", (2, 2, 4, 6))
        image.paste("green", (4, 2, 5, 6))
        part = {"box": [0, 0, 10, 10], "size": [8, 8]}
        result = cut(image, part, 1)
        self.assertEqual(result.getbbox(), (2, 4, 5, 8))
        pixels = result.load()
        colours = {pixels[x, y][:3] for x in range(result.width) for y in range(result.height) if pixels[x, y][3]}
        self.assertEqual(len(colours), 1)
        with self.assertRaises(ValueError):
            cut(image, {**part, "size": [2, 3]}, 1)

    def test_specks_drops_small_detached_parts(self):
        image = sheet((2, 2, 6, 8), (6, 8, 7, 9), (10, 2, 12, 3), (10, 6, 13, 7))
        part = {"box": [0, 0, 20, 12], "size": [20, 12], "output": "a.png"}
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            result = cut(image, {**part, "specks": 3}, 1)
        # The 2-pixel speck goes; the pixel touching by a corner and the 3-pixel part stay.
        self.assertEqual(result.getbbox(), (4, 5, 15, 12))
        self.assertEqual(out.getvalue(), "a.png: dropped a speck of 2 pixels at (10, 2) in the sheet\n")
        self.assertEqual(cut(image, part, 1).getbbox(), (4, 5, 15, 12))
        self.assertEqual(cut(image, part, 1).getpixel((12, 5))[3], 255)
        self.assertEqual(result.getpixel((12, 5))[3], 0)

    def test_head_centres_by_the_first_rows(self):
        image = sheet((2, 2, 6, 5), (2, 5, 12, 8))  # a head of 4 columns, a body of 10
        for anchor, top in (("bottom-centre", 6), ("centre", 3)):
            part = {"box": [0, 0, 20, 12], "size": [20, 12], "anchor": anchor}
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                result = cut(image, {**part, "head": 3}, 1)
            self.assertEqual(result.getbbox(), (8, top, 18, top + 6))
            self.assertIn("15.0% of the width", out.getvalue())
            with self.assertRaisesRegex(ValueError, "leaves the canvas"):
                cut(image, {**part, "size": [12, 12], "head": 3}, 1)

    def test_height_refuses_outside_the_range(self):
        image = sheet((2, 2, 6, 8))
        part = {"box": [0, 0, 20, 12], "size": [8, 8], "output": "a.png"}
        self.assertEqual(cut(image, {**part, "height": [6, 6]}, 1).getbbox(), (2, 2, 6, 8))
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            image.save(folder / "sheet.png")
            spec = {"parts": [part, {**part, "output": "b.png", "height": [7, 9]}]}
            (folder / "cut.json").write_text(json.dumps(spec), encoding="utf-8")
            result = run_cut(folder)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout.splitlines(), ["FAIL b.png: height 6 pixels, expected 7 to 9"])
            self.assertEqual(list(folder.glob("?.png")), [])

    def test_flat_bottom_drops_the_rows_under_the_last_wide_one(self):
        image = sheet((2, 2, 12, 6), (2, 6, 11, 7), (4, 7, 6, 9))
        part = {"box": [0, 0, 20, 12], "size": [10, 8]}
        self.assertEqual(cut(image, {**part, "flatBottom": 0.9}, 1).getbbox(), (0, 3, 10, 8))
        self.assertEqual(cut(image, {**part, "flatBottom": 1}, 1).getbbox(), (0, 4, 10, 8))
        with self.assertRaisesRegex(ValueError, "no row"):
            cut(sheet((2, 2, 4, 3), (8, 3, 10, 4)), {**part, "flatBottom": 0.9}, 1)

    def test_invalid_key_is_a_usage_error(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            sheet((2, 2, 6, 8)).save(folder / "sheet.png")
            part = {"box": [0, 0, 20, 12], "size": [8, 8], "output": "a.png"}
            for invalid in ({"specks": 0}, {"head": True}, {"height": [9, 7]}, {"height": 6},
                            {"flatBottom": 0}, {"flatBottom": 1.5}, {"flatBottom": None}):
                spec = {"parts": [part, {**part, "output": "b.png", **invalid}]}
                (folder / "cut.json").write_text(json.dumps(spec), encoding="utf-8")
                result = run_cut(folder)
                self.assertEqual(result.returncode, 2, invalid)
                self.assertIn(next(iter(invalid)), result.stderr)
                self.assertEqual(list(folder.glob("?.png")), [])


def sheet(*boxes):
    """A magenta sheet with these red rectangles (left, top, right, bottom)."""
    image = Image.new("RGB", (20, 12), "#ff00ff")
    for box in boxes:
        image.paste("red", box)
    return image


def run_cut(folder):
    old = Path.cwd()
    try:
        os.chdir(folder)
        return run_script(SCRIPTS / "cut_sheet.py", "sheet.png", "cut.json")
    finally:
        os.chdir(old)


if __name__ == "__main__":
    unittest.main()
