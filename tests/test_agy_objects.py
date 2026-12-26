import json
import shutil
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from tests.script_runner import run_script
from tests.test_agy_pixel_grid import DRAWN, MAGENTA, SPRITE, drawing

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "processes" / "agy-sprite" / "scripts"
CONTRACT = ROOT / "tests" / "fixtures" / "contract"
WALL, WOOD, SMOKE = (200, 180, 140), (110, 70, 40), (90, 90, 95)
# Fills its box: a tight cut of it has no background left.
CRATE = ("kkkkk", "kryrk", "kyryk", "kryrk", "kkkkk")
NAMES = ("house", "barrel", "arch", "coin")


def village(background=MAGENTA):
    """Two rows: a house with smoke and a barrel beside it, then an arch over a coin's column."""
    image = Image.new("RGBA" if len(background) == 4 else "RGB", (500, 400), background)
    pen = ImageDraw.Draw(image)
    pen.rectangle((40, 60, 159, 179), fill=WALL)
    pen.rectangle((130, 40, 141, 51), fill=SMOKE)  # 8 empty pixels above the roof
    pen.rectangle((144, 22, 159, 35), fill=SMOKE)  # beside the first puff, not near the house
    pen.rectangle((300, 130, 339, 179), fill=WOOD)  # lower than the house, same row
    pen.rectangle((60, 230, 259, 249), fill=WALL)  # an arch, whose box holds the coin
    pen.rectangle((60, 250, 79, 369), fill=WALL)
    pen.rectangle((290, 320, 291, 321), fill=WALL)  # a speck, nearer to the coin
    pen.rectangle((200, 300, 239, 339), fill=WOOD)  # the coin
    return image


class TestAgyObjects(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.out = self.folder / "out"

    def cut(self, image, *options, names=NAMES, real=False):
        image.save(self.folder / "sheet.png")
        return run_script(SCRIPTS / "objects.py", self.folder / "sheet.png", self.out,
                          "--names", *names, *options, real=real)

    def sizes(self):
        """The size of each object written, without its margin."""
        sizes = {}
        for path in self.out.iterdir():
            with Image.open(path) as image:
                self.assertEqual(image.mode, "RGBA")
                left, top, right, bottom = image.getchannel("A").getbbox()
                self.assertEqual((left, top, image.width - right, image.height - bottom), (1, 1, 1, 1))
                sizes[path.stem] = (right - left, bottom - top)
        return sizes

    def test_objects_are_named_in_reading_order_with_their_detached_parts(self):
        for background in (MAGENTA, (0, 0, 0, 0)):
            result = self.cut(village(background), real=background == MAGENTA)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            # The house has its two puffs of smoke, the coin its speck.
            self.assertEqual(self.sizes(), {"house": (120, 158), "barrel": (40, 50), "arch": (200, 140),
                                            "coin": (92, 40)})
            with Image.open(self.out / "house.png") as house:
                self.assertEqual(house.getpixel((1 + 110, 1 + 5)), SMOKE + (255,))
            with Image.open(self.out / "arch.png") as arch:  # nothing of the coin
                self.assertIsNone(arch.crop((21, 21, 202, 142)).getchannel("A").getbbox())

    def test_height_of_one_object_gives_every_object_the_same_ratio(self):
        result = self.cut(village(), "--height", "barrel=25")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.sizes(), {"house": (60, 79), "barrel": (20, 25), "arch": (100, 70), "coin": (46, 20)})

    def test_pixel_art_is_not_scaled_and_keeps_its_drawn_pixels(self):
        image = Image.new("RGB", (9 * 20, 9 * 8), MAGENTA)
        sprites = {"gem": SPRITE, "crate": CRATE}
        for sprite, x in ((SPRITE, 0), (CRATE, 9 * 11)):
            image.paste(drawing(sprite, [9] * (len(sprite[0]) + 2), [9] * (len(sprite) + 2)), (x, 0))
        shutil.copy(CONTRACT / "palette.json", self.folder)
        contract = shutil.copy(CONTRACT / "contract.json", self.folder)
        result = self.cut(image, "--contract", contract, "--height", "gem=6", names=sprites)
        self.assertEqual((result.returncode, result.stdout, self.out.exists()), (2, "", False))
        self.assertEqual(len(result.stderr.splitlines()), 1, result.stderr)
        self.assertIn("pixel_grid.py", result.stderr)

        result = self.cut(image, "--contract", contract, "--canvas", "20x8", names=sprites)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        grids = [line.split(" --grid ")[1] for line in result.stdout.splitlines()]
        self.assertEqual(grids, ["7x6", "5x5"])
        palette = self.folder / "colours.json"
        palette.write_text(json.dumps({name: "#%02x%02x%02x" % rgb for name, rgb in DRAWN.items()}),
                           encoding="utf-8")
        names = {rgb + (255,): name for name, rgb in DRAWN.items()} | {(0, 0, 0, 0): "."}
        for (name, sprite), grid in zip(sprites.items(), grids):
            result = run_script(SCRIPTS / "pixel_grid.py", self.out / f"{name}.png", self.folder / "read.png",
                                palette, "--size", grid, "--grid", grid)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            with Image.open(self.folder / "read.png") as read:
                rows = tuple("".join(names[read.getpixel((x, y))] for x in range(read.width))
                             for y in range(read.height))
            self.assertEqual(rows, sprite)

    def test_wrong_count_or_object_on_the_edge_writes_nothing(self):
        cases = ((village(), NAMES[:3], "found 4, asked 3"),
                 (village(), (*NAMES, "tree"), "found 4, asked 5"),
                 (village().crop((40, 0, 500, 400)), NAMES, "found 4, object 1 touches the edge"),
                 (Image.new("RGB", (100, 100), MAGENTA), NAMES, "found 0, asked 4"))
        for image, names, message in cases:
            result = self.cut(image, names=names)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertEqual(len(result.stdout.splitlines()), 1, result.stdout)
            self.assertIn("FAIL objects: " + message, result.stdout)
            self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
