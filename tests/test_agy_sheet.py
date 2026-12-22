import importlib.util
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image, ImageDraw

from tests.script_runner import run_script

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "processes" / "agy-sprite" / "scripts" / "sheet.py"
MAGENTA = (255, 0, 255)
SKIN, SHIRT, BOOT = (224, 170, 130), (60, 90, 60), (40, 30, 30)
GROUND = (90, 110, 70)


def load_script():
    spec = importlib.util.spec_from_file_location("sheet_script", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def walker(pen, x, spread, scale=1.0, shirt=SHIRT, top=40, arm=False):
    """A 40x100 (times scale) figure whose head is centred on x, standing on y = 140.

    arm holds something out on the right side only, so that a mirror shows."""
    def box(left, upper, right, lower, colour):
        pen.rectangle((x + round(left * scale), 140 - round((140 - upper) * scale),
                       x + round(right * scale) - 1, 140 - round((140 - lower) * scale) - 1), fill=colour)
    box(-10, top, 10, 70, SKIN)
    box(-15, 70, 15, 110, shirt)
    box(-spread, 110, -spread + 12, 140, BOOT)
    box(spread - 12, 110, spread, 140, BOOT)
    if arm:
        box(15, 80, 21, 86, SKIN)


def sheet(path, *rows):
    """A magenta sheet with one line of figures per row."""
    image = Image.new("RGB", (100 * max(len(figures) for figures in rows), 160 * len(rows)), MAGENTA)
    for j, figures in enumerate(rows):
        line = Image.new("RGB", (image.width, 160), MAGENTA)
        for i, figure in enumerate(figures):
            walker(ImageDraw.Draw(line), 50 + 100 * i, **figure)
        image.paste(line, (0, 160 * j))
    image.save(path)


GOOD = [{"spread": 24}, {"spread": 9, "top": 37}, {"spread": 24}, {"spread": 9, "top": 37}]
FRONT = [{"spread": 12}] * 4  # no foot rhythm, as a walk seen from the front
SIDE = [dict(figure, arm=True) for figure in GOOD]
ROWS = ("--rows", "down", "left", "up")


class TestAgySheet(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.out = self.folder / "out"

    def run_script(self, source, *options, real=False):
        return run_script(SCRIPT, source, self.out, "--frames", "4",
                          "--height", "50", "--ground", "#%02x%02x%02x" % GROUND, *options, real=real)

    def run_sheet(self, figures):
        sheet(self.folder / "walk.png", figures)
        return self.run_script(self.folder / "walk.png", "--walk")

    def assert_fails(self, result, check):
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("FAIL " + check, result.stdout)

    def test_background_is_keyed_from_magenta_or_the_alpha_is_kept(self):
        image = Image.new("RGB", (40, 40), MAGENTA)
        pen = ImageDraw.Draw(image)
        pen.rectangle((10, 10, 29, 29), fill=(20, 20, 20))
        pen.line((9, 10, 9, 29), fill=(138, 10, 138))  # half outline, half magenta
        purple = (150, 40, 150)
        pen.rectangle((15, 15, 24, 24), fill=purple)  # inside the sprite: not an edge
        image.save(self.folder / "dot.png")
        self.run_script(self.folder / "dot.png", "--frames", "1")
        with Image.open(self.out / "dot-frame1.png") as frame:
            self.assertEqual(frame.size, (21, 20))
            r, g, b, a = frame.getpixel((0, 5))
            self.assertAlmostEqual(a, 127, delta=3)
            for channel in (r, g, b):
                self.assertAlmostEqual(channel, 20, delta=3)
            self.assertEqual(frame.getpixel((10, 10)), purple + (255,))

        image = Image.new("RGBA", (30, 30))
        ImageDraw.Draw(image).rectangle((5, 5, 14, 14), fill=(255, 0, 255, 90))
        image.save(self.folder / "glow.png")
        self.run_script(self.folder / "glow.png", "--frames", "1")
        with Image.open(self.out / "glow-frame1.png") as frame:
            self.assertEqual(frame.getpixel((3, 3)), (255, 0, 255, 90))

    def test_filter_size_of_one_does_not_crash_the_cut_out(self):
        # Pillow's MaxFilter(1) kills the process with SIGFPE.
        module = load_script()
        image = Image.new("RGB", (20, 20), MAGENTA)
        ImageDraw.Draw(image).rectangle((5, 5, 14, 14), fill=(20, 20, 20))
        for name in ("SPILL", "EDGE"):
            with mock.patch.object(module, name, 1):
                result = module.cut_out(image)
            self.assertEqual(result.getpixel((10, 10)), (20, 20, 20, 255))
            self.assertEqual(result.getpixel((0, 0))[3], 0)

    def test_sheet_that_is_neither_png_nor_jpeg_is_not_opened(self):
        # The content picks the parser, not the name.
        Image.new("RGB", (40, 40)).save(self.folder / "walk.png", "TIFF")
        result = self.run_script(self.folder / "walk.png", real=True)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertEqual(len(result.stderr.splitlines()), 1, result.stderr)
        self.assertIn("walk.png: cannot read the image", result.stderr)
        self.assertFalse(self.out.exists())

    def test_missing_or_unreadable_sheet_gives_one_line_and_touches_nothing(self):
        self.run_sheet(GOOD)
        before = {path.name: path.read_bytes() for path in self.out.iterdir()}
        self.assertTrue(before)
        (self.folder / "walk.png").write_text("not an image", encoding="utf-8")
        for name in ("walk.png", "missing.png"):
            result = self.run_script(self.folder / name)
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertEqual(result.stdout, "")
            self.assertEqual(len(result.stderr.splitlines()), 1, result.stderr)
            self.assertIn(name + ": cannot read the image", result.stderr)
            self.assertEqual({path.name: path.read_bytes() for path in self.out.iterdir()}, before)

    def test_good_sheet_passes_and_is_aligned(self):
        sheet(self.folder / "walk.png", GOOD)
        result = self.run_script(self.folder / "walk.png", "--walk", real=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        frames = [Image.open(self.out / "walk-frame{}.png".format(i)).copy() for i in range(1, 5)]
        self.assertEqual(len({frame.size for frame in frames}), 1)
        boxes = [frame.getbbox() for frame in frames]
        self.assertEqual({box[3] for box in boxes}, {frames[0].height})  # one baseline
        self.assertEqual([box[3] - box[1] for box in boxes], [100, 103, 100, 103])  # same scale
        # The head is at the same place in every frame, whatever the legs do.
        heads = {frame.crop((0, 0, frame.width, 20)).getbbox()[0::2] for frame in frames}
        self.assertEqual(len(heads), 1)
        with Image.open(self.out / "walk-strip.png") as strip:
            self.assertEqual(strip.size, (4 * frames[0].width, frames[0].height))
        # The previews are on the ground, at the display height.
        for zoom in (1, 2):
            with Image.open(self.out / "walk-x{}.gif".format(zoom)) as gif:
                width, height = gif.size
                self.assertEqual(height, 50 * zoom)
                self.assertEqual(gif.n_frames, 4)
            with Image.open(self.out / "walk-x{}.png".format(zoom)) as strip:
                self.assertEqual(strip.size, (4 * width, height))
                self.assertEqual(strip.getpixel((0, 0)), GROUND)

    def test_strip_data_matches_the_strip_and_is_reproducible(self):
        runs = []
        for _ in range(2):
            self.run_sheet(GOOD)
            runs.append((self.out / "walk-strip.json").read_bytes())
        self.assertEqual(*runs)
        with Image.open(self.out / "walk-strip.png") as strip:
            width, height = strip.size
        expected = {"image": "walk-strip.png", "frames": 4, "frameWidth": width // 4,
                    "frameHeight": height, "frameMs": 150}
        self.assertEqual(width % 4, 0)
        self.assertEqual(runs[0], (json.dumps(expected, indent=2) + "\n").encode())

    def test_a_redo_leaves_only_its_own_files_even_when_it_fails(self):
        # A wrong frame count writes nothing, not even the folder.
        sheet(self.folder / "walk.png", GOOD[:3])
        with mock.patch("sys.stdout", new_callable=io.StringIO):
            self.assertEqual(load_script().main(self.folder / "walk.png", self.out, 4, 50, GROUND), 1)
        self.assertFalse(self.out.exists())
        self.out.mkdir()
        others = {"notes.txt", "walk-frame1.png.bak", "walk-big-frame1.png", "run-strip.png"}
        for name in others:
            (self.out / name).touch()
        sheet(self.folder / "walk.png", [GOOD[0]] * 6)
        self.run_script(self.folder / "walk.png", "--frames", "6")
        self.run_sheet(GOOD)
        own = {"walk-" + end for end in ("strip.png", "strip.json", "x1.png", "x2.png", "x1.gif", "x2.gif")}
        own |= {"walk-frame{}.png".format(i) for i in range(1, 5)}
        self.assertEqual({path.name for path in self.out.iterdir()}, own | others)
        self.assert_fails(self.run_sheet(GOOD[:3]), "frames: found 3, asked 4")
        self.assertEqual({path.name for path in self.out.iterdir()}, others)

    def test_frame_with_an_empty_top_third_is_anchored_on_its_whole_mass(self):
        frames = []
        for x in (0, 20):
            frame = Image.new("RGBA", (30, 90))
            ImageDraw.Draw(frame).rectangle((0, 0, 29, 29), fill=SKIN + (20,))  # faint glow
            ImageDraw.Draw(frame).rectangle((x, 40, x + 9, 89), fill=SKIN + (255,))
            frames.append(frame)
        first, second = load_script().align(frames)
        self.assertEqual(*(canvas.crop((0, 40, canvas.width, 90)).getbbox() for canvas in (first, second)))

    def test_frame_without_a_solid_pixel_fails(self):
        # split() never returns such a frame, so it is handed to main() in its place.
        script = load_script()
        full, empty = Image.new("RGBA", (10, 10), SKIN + (255,)), Image.new("RGBA", (10, 10))
        sheet(self.folder / "walk.png", GOOD[:2])
        with mock.patch.object(script, "split", return_value=[full, empty]), \
                mock.patch("sys.stdout", new_callable=io.StringIO) as output:
            code = script.main(self.folder / "walk.png", self.out, 2, 50, GROUND)
        self.assertEqual(code, 1)
        self.assertIn("FAIL frames: frame 2 has no solid pixel", output.getvalue())

    def test_rescaled_frame_fails(self):
        self.assert_fails(self.run_sheet(GOOD[:2] + [{"spread": 24, "scale": 0.85}] + GOOD[3:]), "height")

    def test_recoloured_frame_fails(self):
        self.assert_fails(self.run_sheet(GOOD[:2] + [{"spread": 24, "shirt": (60, 60, 160)}] + GOOD[3:]),
                          "colour")

    def test_walk_without_foot_rhythm_fails(self):
        self.assert_fails(self.run_sheet([GOOD[0]] * 4), "feet")

    def test_rows_are_written_by_name_mirrored_and_aligned_on_one_canvas(self):
        self.run_sheet(GOOD)  # an earlier run without rows, whose files must go
        sheet(self.folder / "walk.png", FRONT, SIDE, FRONT)
        result = self.run_script(self.folder / "walk.png", "--walk", *ROWS, "--mirror", "right=left")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("ok   feet down: skipped", result.stdout)
        self.assertIn("ok   feet up: skipped", result.stdout)
        self.assertIn("ok   feet left: frames 1 and 3", result.stdout)
        names = ["walk-" + row for row in ("down", "left", "up", "right")]
        ends = ["strip.png", "strip.json", "x1.png", "x2.png", "x1.gif", "x2.gif"]
        ends += ["frame{}.png".format(i) for i in range(1, 5)]
        self.assertEqual({path.name for path in self.out.iterdir()},
                         {name + "-" + end for name in names for end in ends})
        sizes = set()
        for name in names:
            data = json.loads((self.out / (name + "-strip.json")).read_text(encoding="utf-8"))
            self.assertEqual(data["image"], name + "-strip.png")
            sizes.add((data["frameWidth"], data["frameHeight"]))
            with Image.open(self.out / (name + "-strip.png")) as strip:
                self.assertEqual(strip.size, (4 * data["frameWidth"], data["frameHeight"]))
        self.assertEqual(len(sizes), 1)
        for i in range(1, 5):
            left, right = (Image.open(self.out / "walk-{}-frame{}.png".format(row, i)).copy()
                           for row in ("left", "right"))
            flipped = left.crop(left.getbbox()).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            self.assertEqual(right.crop(right.getbbox()).tobytes(), flipped.tobytes())

    def test_one_row_sheet_is_written_with_its_mirror_at_one_frame_size(self):
        sheet(self.folder / "walk.png", SIDE)
        result = self.run_script(self.folder / "walk.png", "--rows", "right", "--mirror", "left=right", "--walk")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("ok   feet right: frames 1 and 3", result.stdout)
        strips = [Image.open(self.out / "walk-{}-strip.png".format(row)).copy() for row in ("right", "left")]
        self.assertEqual(strips[0].size, strips[1].size)
        self.assertNotEqual(strips[0].tobytes(), strips[1].tobytes())
        sizes = [(data["frameWidth"], data["frameHeight"]) for data in (
            json.loads((self.out / "walk-{}-strip.json".format(row)).read_text(encoding="utf-8"))
            for row in ("right", "left"))]
        self.assertEqual(*sizes)

    def test_row_unlike_the_first_one_fails(self):
        # Each row is consistent in itself: only the comparison with the first one can fail.
        for check, change in (("height", {"scale": 0.85}), ("colour", {"shirt": (60, 60, 160)})):
            sheet(self.folder / "walk.png", FRONT, FRONT, [dict(figure, **change) for figure in FRONT])
            result = self.run_script(self.folder / "walk.png", *ROWS)
            self.assert_fails(result, check + " up vs down")
            self.assertEqual(result.stdout.count("FAIL"), 1, result.stdout)

    def contract(self):
        folder = self.folder / "game"
        folder.mkdir(exist_ok=True)
        shutil.copy(ROOT / "tests" / "fixtures" / "contract" / "palette.json", folder)
        data = json.loads((ROOT / "tests" / "fixtures" / "contract" / "contract.json").read_text(encoding="utf-8"))
        data["pixelArt"] = False
        data["outline"] = {"colour": None, "width": 0}
        data["kinds"]["character"] = {"size": [40, 48], "anchor": "bottom-centre", "heightUnits": 2.5}
        (folder / "contract.json").write_text(json.dumps(data), encoding="utf-8")
        return str(folder / "contract.json")

    def test_strip_is_written_at_the_size_of_its_kind_with_one_ratio(self):
        sheet(self.folder / "walk.png", SIDE, SIDE)
        options = ("--contract", self.contract(), "--kind", "character", "--rows", "left", "up")
        result = self.run_script(self.folder / "walk.png", "--walk", *options)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for row in ("left", "up"):
            data = json.loads((self.out / "walk-{}-strip.json".format(row)).read_text(encoding="utf-8"))
            self.assertEqual((data["frameWidth"], data["frameHeight"]), (40, 48))
            asset = self.out / "walk-{}-strip.png".format(row)
            with Image.open(asset) as strip:
                self.assertEqual(strip.size, (160, 48))
                heights = [strip.crop((40 * i, 0, 40 * i + 40, 48)).getbbox() for i in range(4)]
            self.assertEqual({box[3] for box in heights}, {48})  # feet on one baseline
            self.assertEqual([box[3] - box[1] for box in heights], [39, 40, 39, 40])  # tallest 2.5 x 16
            check = run_script(ROOT / "processes" / "setup" / "scripts" / "check_asset.py",
                               options[1], asset, "--kind", "character")
            self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
        with Image.open(self.out / "walk-left-frame1.png") as frame:
            self.assertGreater(frame.height, 48)  # the frames keep the full size

    def test_bad_contract_or_kind_gives_one_line_and_touches_nothing(self):
        self.run_sheet(GOOD)
        before = {path.name: path.read_bytes() for path in self.out.iterdir()}
        broken = self.folder / "broken.json"
        broken.write_text("{}", encoding="utf-8")
        for contract, kind in ((str(broken), "character"), (self.contract(), "dragon")):
            result = self.run_script(self.folder / "walk.png", "--contract", contract, "--kind", kind)
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertEqual(len(result.stderr.splitlines()), 1, result.stderr)
            self.assertEqual({path.name: path.read_bytes() for path in self.out.iterdir()}, before)

    def test_undecided_field_exits_2_naming_it_for_sheet_and_still(self):
        self.run_sheet(GOOD)
        before = {path.name: path.read_bytes() for path in self.out.iterdir()}
        source, still = self.folder / "walk.png", self.folder / "still.png"
        path = Path(self.contract())
        contract = json.loads(path.read_text(encoding="utf-8"))
        kind = contract["kinds"]["character"]
        for target, field, name in ((contract, "unit", "unit"),
                                    *((kind, field, "kinds.character." + field)
                                      for field in ("size", "anchor", "heightUnits"))):
            decided, target[field] = target[field], None
            path.write_text(json.dumps(contract), encoding="utf-8")
            target[field] = decided
            for result in (self.run_script(source, "--contract", path, "--kind", "character"),
                           run_script(SCRIPT.with_name("still.py"), source, still, path,
                                      "--kind", "character")):
                with self.subTest(field=name, script=result.args[0]):
                    self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                    [line] = result.stderr.splitlines()
                    self.assertTrue(line.startswith(name + " is undecided"), line)
                    self.assertFalse(still.exists())
                    self.assertEqual({path.name: path.read_bytes() for path in self.out.iterdir()}, before)

    def test_wrong_row_count_writes_nothing(self):
        sheet(self.folder / "walk.png", FRONT, FRONT)
        self.assert_fails(self.run_script(self.folder / "walk.png", *ROWS), "rows: found 2, asked 3")
        self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
