import json
import runpy
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageColor

from tests.script_runner import run_script

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "processes" / "code-drawn" / "scripts"))
MEADOW = ROOT / "examples" / "pixel-meadow"


class MeadowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.palette = json.loads((MEADOW / "palette.json").read_text(encoding="utf-8"))
        cls.script = runpy.run_path(str(MEADOW / "meadow.py"))

    def test_main_materials_show_three_shades(self):
        image = self.script["draw"](self.palette)
        drawn = {colour for _, colour in image.getcolors()}
        for material in ("skin", "hair", "straw", "jacket", "shirt", "trousers", "leather",
                         "grass", "path", "leaf", "stone"):
            shades = [name for name, colour in self.palette.items()
                      if name.startswith(material + "-") and ImageColor.getcolor(colour, "RGBA") in drawn]
            self.assertGreaterEqual(len(shades), 3, material)

    def test_ground_has_seamless_variants_and_no_repeated_neighbour(self):
        size, count = self.script["TILE"], self.script["TILE_VARIANTS"]
        for material in ("grass", "path"):
            tiles = [self.script["tile"](material, variant) for variant in range(count)]
            self.assertEqual(len({tuple(tile.values()) for tile in tiles}), count, material)
            with tempfile.TemporaryDirectory() as folder:
                for variant, tile in enumerate(tiles):
                    image = Image.new("RGB", (size, size))
                    for xy, shade in tile.items():
                        image.putpixel(xy, ImageColor.getrgb(self.palette[f"{material}-{shade}"]))
                    path = Path(folder) / f"{material}{variant}.png"
                    image.save(path)
                    checked = run_script(ROOT / "processes/agy-tiles/scripts/tiles.py", "check", path)
                    self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)
        rows = self.script["TILE_MAP"]
        for line in (*rows, *zip(*rows)):
            for one, following in zip(line, line[1:]):
                self.assertNotEqual(one, following)


if __name__ == "__main__":
    unittest.main()
