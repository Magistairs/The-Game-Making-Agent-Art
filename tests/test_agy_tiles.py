import importlib.util
import json
import random
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from tests.script_runner import run_script

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "processes" / "agy-tiles"
SCRIPT = FOLDER / "scripts" / "tiles.py"

spec = importlib.util.spec_from_file_location("tiles", SCRIPT)
tiles = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tiles)


class TestAgyTiles(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def run_script(self, sheet, rows, columns, size, *names, folder=None, real=False):
        sheet.save(self.folder / "sheet.png")
        return run_script(SCRIPT, self.folder / "sheet.png", rows, columns, size,
                          folder or self.folder, *names, real=real)

    def test_prompt_asks_for_a_grid_of_flat_lit_materials(self):
        skill = (FOLDER / "SKILL.md").read_text(encoding="utf-8")
        template = skill.split("```markdown")[1].split("```")[0]
        for wanted in ("{R} rows by {C} columns", "filling its cell", "no light spot",
                       "no gradient", "no large feature", "same scale"):
            self.assertIn(wanted, template)

    def test_grid_is_split_into_tiles_with_previews(self):
        colours = [(200, 0, 0), (0, 200, 0), (0, 0, 200), (200, 200, 0), (0, 200, 200), (90, 90, 90)]
        names = ["a", "b", "c", "d", "e", "f"]
        sheet = Image.new("RGB", (600, 400), (0, 0, 0))  # black cell borders, trimmed away
        for index, colour in enumerate(colours):
            x, y = 200 * (index % 3), 200 * (index // 3)
            ImageDraw.Draw(sheet).rectangle((x + 4, y + 4, x + 195, y + 195), fill=colour)
        result = self.run_script(sheet, 2, 3, 64, *names)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for name, colour in zip(names, colours):
            with Image.open(self.folder / f"{name}.png") as tile:
                self.assertEqual((tile.size, tile.getcolors()), ((64, 64), [(64 * 64, colour)]))
                with Image.open(self.folder / f"{name}.preview.png") as preview:
                    self.assertEqual(preview.size, (192, 192))
                    self.assertEqual(preview.crop((64, 128, 128, 192)).tobytes(), tile.tobytes())

    def test_gradient_square_seam_is_mended_but_light_is_not(self):
        gradient = Image.linear_gradient("L").transpose(Image.Transpose.ROTATE_90).convert("RGB")
        self.assertGreater(tiles.seam_score(gradient), tiles.MAX_SCORE)
        # The cross-fade mends the seam, not the light: the tile still fails, on evenness.
        faded = self.run_script(gradient, 1, 1, 64, "gradient")
        self.assertEqual(faded.returncode, 1, faded.stdout + faded.stderr)
        self.assertRegex(faded.stdout,
                         r"gradient: seam score \d+\.\d\d, ok; evenness \d+\.\d, "
                         f"FAIL, above {tiles.MAX_UNEVEN}")
        with Image.open(self.folder / "gradient.png") as tile:
            self.assertLessEqual(tiles.seam_score(tile), tiles.MAX_SCORE)
        # A hard edge just where the cross-fade cuts the square stays on the seam.
        step = Image.new("RGB", (200, 200), (0, 0, 0))
        ImageDraw.Draw(step).rectangle((145, 0, 199, 199), fill=(255, 255, 255))
        failed = self.run_script(step, 1, 1, 64, "step")
        self.assertEqual(failed.returncode, 1, failed.stdout + failed.stderr)
        self.assertRegex(failed.stdout, r"step: seam score \d+\.\d\d, FAIL")

    def test_brightness_ramp_fails_on_evenness_not_on_the_seam(self):
        rng = random.Random(127)
        noise = Image.frombytes("L", (200, 200), bytes(rng.randrange(20, 181)
                                                       for _ in range(200 * 200)))
        ramped = noise.copy()
        pixels = ramped.load()
        for x in range(200):
            for y in range(200):
                pixels[x, y] += round(60 * x / 199)
        # Both sheets go through the script: it is the finished tile that is judged.
        passed = self.run_script(noise, 1, 1, 64, "noise")
        self.assertEqual(passed.returncode, 0, passed.stdout + passed.stderr)
        self.assertRegex(passed.stdout, r"noise: seam score \d+\.\d\d, ok; evenness \d+\.\d, ok")
        failed = self.run_script(ramped, 1, 1, 64, "ramp")
        self.assertEqual(failed.returncode, 1, failed.stdout + failed.stderr)
        self.assertRegex(failed.stdout,
                         r"ramp: seam score \d+\.\d\d, ok; evenness \d+\.\d, "
                         f"FAIL, above {tiles.MAX_UNEVEN}")

    def assert_refused(self, result, *wanted):
        """Exit code 2, one error line holding every wanted text, and nothing written."""
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertEqual(len(result.stderr.splitlines()), 1, result.stderr)
        for text in wanted:
            self.assertIn(text, result.stderr)
        self.assertEqual([path.name for path in self.folder.iterdir()], ["sheet.png"])

    def test_rows_columns_and_size_below_1_are_refused(self):
        sheet = Image.new("RGB", (200, 200))
        for numbers, argument in (((0, 1, 64), "rows"), ((1, -1, 64), "columns"),
                                  ((1, 1, 0), "size")):
            result = self.run_script(sheet, *numbers, "a")
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertIn("usage:", result.stderr)
            self.assertIn(f"argument {argument}: must be 1 or more", result.stderr)

    def test_sheet_that_is_neither_png_nor_jpeg_is_not_opened(self):
        # The content picks the parser, not the name: only PNG and JPEG ones are tried.
        Image.new("RGB", (200, 200)).save(self.folder / "sheet.png", "TIFF")
        result = run_script(SCRIPT, self.folder / "sheet.png", 1, 1, 64, self.folder, "a", real=True)
        self.assert_refused(result, "tiles.py: error: not a readable image", "sheet.png")

    def test_missing_or_unreadable_sheet_is_refused_in_one_line(self):
        (self.folder / "sheet.png").write_text("not an image", encoding="utf-8")
        for name in ("sheet.png", "missing.png"):
            result = run_script(SCRIPT, self.folder / name, 1, 1, 64, self.folder / "out", "a")
            self.assert_refused(result, "tiles.py: error: not a readable image", name)

    def test_more_names_than_cells_are_refused(self):
        result = self.run_script(Image.new("RGB", (400, 200)), 1, 2, 64, "a", "b", "c")
        self.assert_refused(result, "3 names", "2 cells")

    def test_names_that_are_not_plain_file_names_are_refused(self):
        for name in ("sub/b", "sub\\b", ".", ".."):
            result = self.run_script(Image.new("RGB", (400, 200)), 1, 2, 64, "a", name)
            self.assert_refused(result, repr(name))

    def test_output_folder_and_parents_are_created(self):
        output = self.folder / "assets" / "ground"
        # Two cells for one name: fewer names than cells still works.
        result = self.run_script(Image.new("RGB", (400, 200)), 1, 2, 64, "a", folder=output)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue((output / "a.png").is_file())

    def test_cell_too_small_fails_and_the_others_are_cut(self):
        # 199 pixels in 2 columns: cells 99 and 100 wide, crops of 89 and 90 (1.5 x 60).
        result = self.run_script(Image.new("RGB", (199, 100)), 1, 2, 60, "small", "large")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("small: FAIL, crop of 89 pixels, below the minimum of 90", result.stdout)
        self.assertRegex(result.stdout, r"large: seam score \d+\.\d\d, ok")
        self.assertFalse((self.folder / "small.png").exists())
        self.assertTrue((self.folder / "large.png").is_file())

    def run_check(self, *arguments, real=False):
        return run_script(SCRIPT, "check", *arguments, real=real)

    def checker(self, name, side):
        """A one-pixel checkerboard of an even side: it repeats without a seam."""
        tile = Image.new("RGB", (side, side), (40, 90, 40))
        for x in range(side):
            for y in range(x % 2, side, 2):
                tile.putpixel((x, y), (80, 140, 60))
        tile.save(self.folder / name)
        return self.folder / name

    def test_check_passes_a_tile_that_repeats_and_fails_a_hard_edge(self):
        good = self.checker("good.png", 16)
        passed = self.run_check(good, real=True)
        self.assertEqual(passed.returncode, 0, passed.stdout + passed.stderr)
        self.assertRegex(passed.stdout, r"good\.png: seam score \d+\.\d\d, ok; evenness \d+\.\d, ok")
        hard = Image.new("RGB", (64, 64))
        ImageDraw.Draw(hard).rectangle((32, 0, 63, 63), fill=(255, 255, 255))
        hard.save(self.folder / "hard.png")
        failed = self.run_check(self.folder / "hard.png", good)
        self.assertEqual(failed.returncode, 1, failed.stdout + failed.stderr)
        first, second = failed.stdout.splitlines()
        self.assertRegex(first, rf"hard\.png: seam score \d+\.\d\d, FAIL, above {tiles.MAX_SCORE}; "
                         rf"evenness \d+\.\d, FAIL, above {tiles.MAX_UNEVEN}")
        self.assertRegex(second, r"good\.png: seam score \d+\.\d\d, ok")

    def test_check_writes_sharp_previews_and_leaves_the_tiles_unchanged(self):
        paths = [self.checker("small.png", 16), self.checker("large.png", 64)]
        before = [path.read_bytes() for path in paths]
        output = self.folder / "previews" / "ground"
        result = self.run_check(*paths, "--preview-folder", output)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual([path.read_bytes() for path in paths], before)
        for path in paths:
            with Image.open(path) as tile, Image.open(output / f"{path.stem}-3x3.png") as preview:
                self.assertEqual(preview.size, (192, 192))
                self.assertEqual(preview.crop((64, 128, 128, 192)).tobytes(),
                                 tile.resize((64, 64), Image.Resampling.NEAREST).tobytes())

    def test_check_refuses_a_tile_that_is_not_square_or_not_readable(self):
        good = self.checker("good.png", 16)
        Image.new("RGB", (32, 16)).save(self.folder / "wide.png")
        (self.folder / "text.png").write_text("not an image", encoding="utf-8")
        # The content picks the parser, not the name: only PNG and JPEG ones are tried.
        Image.new("RGB", (16, 16)).save(self.folder / "tiff.png", "TIFF")
        for name, reason in (("wide.png", "not square"), ("text.png", "not a readable image"),
                             ("missing.png", "not a readable image"),
                             ("tiff.png", "not a readable image")):
            result = self.run_check(good, self.folder / name,
                                    "--preview-folder", self.folder / "previews")
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertEqual(len(result.stderr.splitlines()), 1, result.stderr)
            self.assertIn(reason, result.stderr)
            self.assertIn(name, result.stderr)
            self.assertEqual(result.stdout, "")
            self.assertFalse((self.folder / "previews").exists())

    def test_declaration_says_textures_not_pixel_art_nor_transitions(self):
        declaration = json.loads((FOLDER / "process.json").read_text(encoding="utf-8"))
        text = " ".join(declaration["styles"])
        for wanted in ("textures for tiles", "not pixel art", "not transition tiles"):
            self.assertIn(wanted, text)


if __name__ == "__main__":
    unittest.main()
