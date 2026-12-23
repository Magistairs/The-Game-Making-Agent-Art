import contextlib
import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from tests.script_runner import run_script

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "processes" / "agy-sprite" / "scripts" / "pixel_grid.py"
EXAMPLES = ROOT / "examples"
MAGENTA = (255, 0, 255)
# The sprite of the tests, one character per drawn pixel, and the colours that "agy" gives it.
SPRITE = (
    "..kkk..",
    ".krryk.",
    "krrryyk",
    ".krryk.",
    "..kyk..",
    ".k...k.",
)
DRAWN = {"k": (24, 20, 28), "r": (206, 44, 52), "y": (238, 198, 70)}
PALETTE = {"ink": "#141018", "red": "#d03038", "gold": "#f0c848", "glass": "#ce2c3480"}


def drawing(sprite, columns, rows):
    """The sprite on magenta, its drawn pixels of these sizes in image pixels, one block around it."""
    image = Image.new("RGB", (sum(columns), sum(rows)), MAGENTA)
    pen = ImageDraw.Draw(image)
    for y, line in enumerate(sprite, 1):
        for x, name in enumerate(line, 1):
            if name in DRAWN:
                left, top = sum(columns[:x]), sum(rows[:y])
                pen.rectangle((left, top, left + columns[x] - 1, top + rows[y] - 1), fill=DRAWN[name])
    return image


def doubled(sprite):
    return [line for text in sprite for line in ["".join(name * 2 for name in text)] * 2]


class TestAgyPixelGrid(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.output = self.folder / "out.png"
        self.palette = self.folder / "palette.json"
        self.palette.write_text(json.dumps(PALETTE), encoding="utf-8")

    def convert(self, image, *options):
        if isinstance(image, Image.Image):
            path = self.folder / "agy.png"
            image.save(path)
            image = path
        return run_script(SCRIPT, image, self.output, self.palette, *options)

    def assert_refused(self, result, reason):
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual(len(result.stdout.splitlines()), 1, result.stdout)
        self.assertIn("FAIL " + reason, result.stdout)
        self.assertFalse(self.output.exists())

    def test_each_drawn_block_becomes_one_palette_pixel(self):
        uneven = drawing(SPRITE, [9, 8, 10, 9, 9, 8, 10, 9, 9], [8, 9, 10, 8, 9, 9, 10, 9])
        even = drawing(SPRITE, [7] * 9, [7] * 8)
        for image, options in ((uneven, ("--block", "8-10")), (even, ("--grid", "9x8"))):
            result = self.convert(image, "--size", "9x7", *options)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            names = {(20, 16, 24, 255): "k", (208, 48, 56, 255): "r", (240, 200, 72, 255): "y", (0, 0, 0, 0): "."}
            with Image.open(self.output) as written:
                self.assertEqual(written.size, (9, 7))
                rows = ["".join(names[written.getpixel((x, y))] for x in range(9)) for y in range(7)]
            self.assertEqual(rows, ["." * 9] + [f".{line}." for line in SPRITE])

    def test_committed_agy_sheet_gives_the_frames_of_the_kit(self):
        colours = json.loads((EXAMPLES / "kit" / "palette.json").read_text(encoding="utf-8"))
        self.palette.write_text(json.dumps(
            {name: value for name, value in colours.items() if name == "ink" or name.startswith("sailor-")}),
            encoding="utf-8")
        result = self.convert(EXAMPLES / "sailor" / "walk-sheet.jpg", "--block", "8-10",
                              "--frames", "4", "--size", "48x64", "--head", "14")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        with Image.open(self.output) as strip, Image.open(EXAMPLES / "kit" / "sailor.png") as kit:
            self.assertEqual(strip.size, (192, 64))
            self.assertEqual(strip.tobytes(), kit.convert("RGBA").crop((0, 0, 192, 64)).tobytes())

    def test_frames_write_the_data_of_the_strip_and_keep_its_ground(self):
        two = Image.new("RGB", (162, 72), MAGENTA)
        for x in (0, 81):
            two.paste(drawing(SPRITE, [9] * 9, [9] * 8), (x, 0))
        options = ("--size", "9x7", "--grid", "9x8")
        data = self.output.with_suffix(".json")
        self.assertEqual(self.convert(drawing(SPRITE, [9] * 9, [9] * 8), *options).returncode, 0)
        self.assertFalse(data.exists())  # a still has no data

        expected = {"image": "out.png", "frames": 2, "frameWidth": 9, "frameHeight": 7, "frameMs": 150}
        result = self.convert(two, *options, "--frames", "2")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(data.read_text(encoding="utf-8")), expected)

        data.write_text(json.dumps({**expected, "groundPerFrame": 3.5}), encoding="utf-8")
        result = self.convert(two, *options, "--frames", "2", "--frame-ms", "90")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(data.read_text(encoding="utf-8")),
                         {**expected, "frameMs": 90, "groundPerFrame": 3.5})

    def test_skill_makes_pixel_art_from_a_guide_to_a_building_without_its_character(self):
        declaration = json.loads((SCRIPT.parents[1] / "process.json").read_text(encoding="utf-8"))
        self.assertIn("pixel art", declaration["styles"])
        skill = (SCRIPT.parents[1] / "pixel.md").read_text(encoding="utf-8")
        # The guide: the character's own pixels, each enlarged to an exact 8x8 block.
        self.assertNotIn("```python", skill)
        (self.folder / "shop.guide.json").write_text(skill.split("```json\n")[1].split("```")[0], encoding="utf-8")
        (self.folder / "assets").mkdir()
        with Image.open(EXAMPLES / "kit" / "sailor.png") as sailor:
            sailor.save(self.folder / "assets" / "hero.png")
            hero = sailor.convert("RGBA").crop((0, 0, 48, 64))
        with contextlib.chdir(self.folder):
            result = run_script(SCRIPT.with_name("scale_guide.py"), "shop.guide.json", "shop.guide.png")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        with Image.open(self.folder / "shop.guide.png") as drawn:
            self.assertEqual(drawn.size, (256 * 8, 192 * 8))
            beside = Image.new("RGBA", hero.size, MAGENTA)
            beside.alpha_composite(hero)
            self.assertEqual(drawn.crop((200 * 8, 112 * 8, 248 * 8, 176 * 8)).tobytes(),
                             beside.resize((48 * 8, 64 * 8), Image.Resampling.NEAREST).tobytes())
        # What agy drew from such a guide: the shop stays, the sailor drawn for scale does not.
        self.palette.write_text((EXAMPLES / "kit" / "palette.json").read_text(encoding="utf-8"),
                                encoding="utf-8")
        shop = EXAMPLES / "kit" / "shop.jpg"
        result = self.convert(shop, "--size", "208x160", "--grid", "256x192", "--columns", "195")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        with Image.open(self.output) as written:
            left, _, right, bottom = written.getbbox()
            self.assertEqual((written.size, right - left, bottom), ((208, 160), 178, 160))

    def test_image_without_a_regular_grid_is_refused(self):
        wrong_size = drawing(SPRITE, [12] * 9, [12] * 8)
        for image, options in (
            (EXAMPLES / "potion" / "potion.png", ("--block", "8-10")),
            (wrong_size, ("--block", "8-10")),
            (wrong_size, ("--grid", "10x10")),
        ):
            self.assert_refused(self.convert(image, "--size", "48x64", *options), "grid: no regular grid")

    def test_drawing_in_2x2_blocks_is_refused(self):
        # The same size of sprite, drawn with every pixel, passes in the first test.
        coarse = drawing(doubled(SPRITE), [9] * 16, [9] * 14)
        self.assert_refused(self.convert(coarse, "--block", "8-10", "--size", "20x20"), "coarse: ")
        # agy drew the roof of the kit's first cottage in 2x2 blocks, not perfect ones.
        self.palette.write_text((EXAMPLES / "kit" / "palette.json").read_text(encoding="utf-8"),
                                encoding="utf-8")
        self.assert_refused(self.convert(EXAMPLES / "kit" / "cottage-front.jpg", "--grid", "256x192",
                                         "--size", "256x192"), "coarse: ")

    def test_subject_that_would_be_cut_is_refused(self):
        image = drawing(SPRITE, [9] * 9, [9] * 8)
        self.assert_refused(self.convert(image, "--block", "8-10", "--size", "6x7"), "size: ")
        self.assert_refused(self.convert(image, "--block", "8-10", "--size", "9x7", "--frames", "2"), "frames: ")
        self.assert_refused(self.convert(image, "--block", "8-10", "--size", "9x7", "--columns", "4"), "columns: ")


if __name__ == "__main__":
    unittest.main()
