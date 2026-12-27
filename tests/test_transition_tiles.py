import json
import random
import tempfile
import unittest
from itertools import product
from pathlib import Path

from PIL import Image

from tests.script_runner import run_script

SCRIPT = (Path(__file__).resolve().parents[1]
          / "processes" / "transition-tiles" / "scripts" / "transitions.py")
SIDE = 16
LOW, UP = (200, 180, 100, 255), (40, 120, 40, 255)


def run(*arguments, real=False):
    return run_script(SCRIPT, *arguments, real=real)


def solid(colour, side=SIDE):
    return Image.new("RGBA", (side, side), colour)


def textured(colours, seed, side=SIDE):
    rng = random.Random(seed)
    image = Image.new("RGB", (side, side))
    pixels = image.load()
    for x, y in product(range(side), repeat=2):
        pixels[x, y] = rng.choice(colours)
    return image


def load(path):
    with Image.open(path) as image:
        return image.convert("RGBA")


def cut(sheet):
    side = sheet.width // 4
    return [sheet.crop((n % 4 * side, n // 4 * side, (n % 4 + 1) * side, (n // 4 + 1) * side))
            for n in range(16)]


def colours_of(image):
    return {colour for _, colour in image.getcolors(image.width * image.height)}


def enclosed(corners, ground):
    """True when a connected area of this ground does not reach the border of the map."""
    left = {(x, y) for y, row in enumerate(corners) for x, c in enumerate(row) if c == ground}
    while left:
        todo, area = [left.pop()], []
        while todo:
            x, y = todo.pop()
            area.append((x, y))
            for near in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if near in left:
                    left.remove(near)
                    todo.append(near)
        if all(0 < x < len(corners[0]) - 1 and 0 < y < len(corners) - 1 for x, y in area):
            return True
    return False


class TestTransitionTiles(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def build(self, lower, upper, *options, out="out", real=False):
        lower.save(self.folder / "lower.png")
        upper.save(self.folder / "upper.png")
        result = run(self.folder / "lower.png", self.folder / "upper.png", self.folder / out,
                     "--name", "shore", *options, real=real)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return self.folder / out

    def tiles(self, lower, upper, *options, real=False):
        sheet = load(self.build(lower, upper, *options, real=real) / "shore-transitions.png")
        self.assertEqual(sheet.size, (4 * lower.width, 4 * lower.height))
        return cut(sheet)

    def test_each_tile_shows_the_upper_ground_in_the_corners_of_its_bits(self):
        last = SIDE - 1
        for n, tile in enumerate(self.tiles(solid(LOW), solid(UP), real=True)):
            for bit, corner in ((1, (0, 0)), (2, (last, 0)), (4, (0, last)), (8, (last, last))):
                self.assertEqual(tile.getpixel(corner), UP if n & bit else LOW, (n, bit))

    def test_first_and_last_tiles_are_the_inputs(self):
        for side, options in product((8, SIDE), ((), ("--pixel-art",))):
            lower = textured([(10, 20, 30), (200, 100, 0)], 1, side)
            upper = textured([(0, 250, 0), (90, 90, 90)], 2, side)
            tiles = self.tiles(lower, upper, *options)
            self.assertEqual(tiles[0].tobytes(), lower.convert("RGBA").tobytes(), (side, options))
            self.assertEqual(tiles[15].tobytes(), upper.convert("RGBA").tobytes(), (side, options))

    def test_every_pair_of_matching_edges_is_identical(self):
        # Flat grounds: what differs across a seam can then only come from the border.
        last = SIDE - 1
        for options in ((), ("--pixel-art",)):
            tiles = self.tiles(solid(LOW), solid(UP), *options)
            for a, b in product(range(16), repeat=2):
                if (a >> 1 & 1, a >> 3 & 1) == (b & 1, b >> 2 & 1):  # a left of b
                    self.assertEqual(tiles[a].crop((last, 0, SIDE, SIDE)).tobytes(),
                                     tiles[b].crop((0, 0, 1, SIDE)).tobytes(), (a, b))
                if (a >> 2 & 1, a >> 3 & 1) == (b & 1, b >> 1 & 1):  # a above b
                    self.assertEqual(tiles[a].crop((0, last, SIDE, SIDE)).tobytes(),
                                     tiles[b].crop((0, 0, SIDE, 1)).tobytes(), (a, b))

    def test_border_is_irregular_and_replayed_from_the_seed(self):
        lower, upper = solid(LOW, 32), solid(UP, 32)
        half = self.tiles(lower, upper, "--pixel-art")[12]  # upper in the two bottom corners
        heights = {sum(half.getpixel((x, y)) == UP for y in range(32)) for x in range(32)}
        self.assertGreater(len(heights), 2, heights)
        runs = [self.build(lower, upper, *options, out=out) for out, options in
                (("default", ()), ("zero", ("--seed", "0")), ("other", ("--seed", "7")))]
        for suffix in (".png", ".json", "-preview.png"):
            self.assertEqual((runs[0] / f"shore-transitions{suffix}").read_bytes(),
                             (runs[1] / f"shore-transitions{suffix}").read_bytes(), suffix)
        self.assertNotEqual((runs[0] / "shore-transitions.png").read_bytes(),
                            (runs[2] / "shore-transitions.png").read_bytes())

    def test_border_is_blended_unless_pixel_art(self):
        half = self.tiles(solid(LOW, 32), solid(UP, 32))[12]
        for x in range(32):
            mixed = sum(half.getpixel((x, y)) not in (LOW, UP) for y in range(32))
            self.assertTrue(1 <= mixed <= 8, (x, mixed))
        lower = textured([(10, 20, 30), (200, 100, 0)], 1)
        upper = textured([(0, 250, 0), (90, 90, 90)], 2)
        sheet = self.build(lower, upper, "--pixel-art") / "shore-transitions.png"
        inputs = colours_of(lower.convert("RGBA")) | colours_of(upper.convert("RGBA"))
        self.assertLessEqual(colours_of(load(sheet)), inputs)

    def test_json_names_the_image_the_sizes_and_the_bits(self):
        data = (self.build(solid(LOW), solid(UP)) / "shore-transitions.json").read_bytes()
        self.assertTrue(data.endswith(b"}\n"))
        pairs = json.loads(data, object_pairs_hook=list)
        self.assertEqual(pairs, [
            ("image", "shore-transitions.png"), ("tileSize", SIDE), ("columns", 4),
            ("cornerBits", [("topLeft", 1), ("topRight", 2),
                            ("bottomLeft", 4), ("bottomRight", 8)]),
            ("recipe", [("lower", "../lower.png"), ("upper", "../upper.png"),
                        ("seed", 0), ("pixelArt", False)])])

    def test_preview_is_an_enlarged_map_with_an_island_and_a_hole(self):
        output = self.build(solid(LOW), solid(UP), "--pixel-art")
        tiles = cut(load(output / "shore-transitions.png"))
        preview = load(output / "shore-transitions-preview.png")
        scale = 4  # 16 pixel tiles, brought to 64
        small = preview.resize((preview.width // scale, preview.height // scale),
                               Image.Resampling.NEAREST)
        self.assertEqual(small.resize(preview.size, Image.Resampling.NEAREST).tobytes(),
                         preview.tobytes())
        columns, rows = small.width // SIDE, small.height // SIDE
        self.assertGreaterEqual(min(columns, rows), 8)
        corners = [[None] * (columns + 1) for _ in range(rows + 1)]
        for row, column in product(range(rows), range(columns)):
            left, top = column * SIDE, row * SIDE
            cell = small.crop((left, top, left + SIDE, top + SIDE))
            n = [tile.tobytes() for tile in tiles].index(cell.tobytes())
            for bit, x, y in ((1, 0, 0), (2, 1, 0), (4, 0, 1), (8, 1, 1)):
                upper = bool(n & bit)
                self.assertIn(corners[row + y][column + x], (None, upper))  # neighbours agree
                corners[row + y][column + x] = upper
        self.assertTrue(enclosed(corners, True), "no island")
        self.assertTrue(enclosed(corners, False), "no hole")

    def test_inputs_of_different_sizes_or_not_square_are_refused(self):
        solid(LOW).save(self.folder / "good.png")
        solid(UP, 32).save(self.folder / "big.png")
        Image.new("RGB", (32, 16)).save(self.folder / "wide.png")
        for lower, upper, wanted in (("good.png", "big.png", "different sizes"),
                                     ("wide.png", "wide.png", "not square"),
                                     ("good.png", "missing.png", "not a readable image")):
            result = run(self.folder / lower, self.folder / upper, self.folder / "out",
                         "--name", "shore")
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertEqual(len(result.stderr.splitlines()), 1, result.stderr)
            self.assertIn(wanted, result.stderr)
            self.assertFalse((self.folder / "out").exists())


if __name__ == "__main__":
    unittest.main()
