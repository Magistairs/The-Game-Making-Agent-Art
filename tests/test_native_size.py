"""Native-size guide and sheet processing."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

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


if __name__ == "__main__":
    unittest.main()
