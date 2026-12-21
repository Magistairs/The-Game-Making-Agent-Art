import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image, ImageDraw

from tests.script_runner import run_script

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "processes" / "setup" / "scripts"
SIZE = (24, 36)
HEAD, CHEST = 13, 23  # the rows where the head and the chest of the character end
PALETTE = {"skin": "#e0a878", "shirt": "#3060a0", "belt": "#202020", "trousers": "#705030"}
SHOULDER = 5  # a column of the shoulder, beside the head


def character():
    """A head on a neck, shoulders wider than the head, arms apart from the body, and legs."""
    image = Image.new("RGBA", SIZE, (1, 2, 3, 0))
    pen = ImageDraw.Draw(image)
    pen.rectangle((7, 3, 16, 11), fill=PALETTE["skin"])
    pen.rectangle((10, 12, 13, 12), fill=PALETTE["skin"])  # neck
    pen.rectangle((4, 13, 19, 14), fill=PALETTE["shirt"])  # shoulders
    pen.rectangle((8, 15, 15, 21), fill=PALETTE["shirt"])
    for x in (4, 18):
        pen.rectangle((x, 15, x + 1, 25), fill=PALETTE["skin"])  # arms, hands below the chest
    pen.rectangle((8, 22, 15, 23), fill=PALETTE["belt"])
    pen.rectangle((8, 24, 10, 34), fill=PALETTE["trousers"])
    pen.rectangle((13, 24, 15, 34), fill=PALETTE["trousers"])
    # A soft edge around the neck, that the head carries over the shoulders.
    for x in (9, 14):
        image.putpixel((x, 12), (0xe0, 0xa8, 0x78, 90))
    return image


def colours(image):
    return {pixel for _, pixel in image.getcolors(image.width * image.height)}


def top(frame, column):
    """The first opaque row of a column."""
    return next(y for y in range(frame.height) if frame.getpixel((column, y))[3] == 255)


class TestBreathe(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.still = character()
        self.still.save(self.folder / "still.png")

    def breathe(self, *options, output="idle.png", real=False):
        return run_script(SCRIPTS / "breathe.py", self.folder / "still.png", self.folder / output,
                          *options, real=real)

    def frames(self, *options):
        result = self.breathe("--head", HEAD, "--chest", CHEST, *options)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads((self.folder / "idle.json").read_text(encoding="utf-8")), {
            "image": "idle.png", "frames": 4, "frameWidth": SIZE[0], "frameHeight": SIZE[1],
            "frameMs": 320,
            "recipe": {"still": "still.png", "head": HEAD, "chest": CHEST,
                       "depth": int(options[1]) if options else 1}})
        with Image.open(self.folder / "idle.png") as strip:
            self.assertEqual(strip.size, (4 * SIZE[0], SIZE[1]))
            return [strip.crop((i * SIZE[0], 0, (i + 1) * SIZE[0], SIZE[1])) for i in range(4)]

    def test_head_then_chest_sink_and_come_back_in_the_same_order(self):
        for options, depth in (((), 1), (("--depth", 3), 3)):
            with self.subTest(depth=depth):
                frames = self.frames(*options)
                self.assertEqual(frames[0].tobytes(), self.still.tobytes())
                self.assertEqual([top(frame, 11) - 3 for frame in frames], [0, depth, depth, 0])
                self.assertEqual([top(frame, SHOULDER) - HEAD for frame in frames], [0, 0, depth, depth])

    def test_feet_and_all_below_the_chest_never_move(self):
        box = (0, CHEST, *SIZE)
        for frame in self.frames("--depth", 2):
            self.assertEqual(frame.size, self.still.size)
            self.assertEqual(frame.crop(box).tobytes(), self.still.crop(box).tobytes())

    def test_no_new_colour_and_no_hole(self):
        (self.folder / "palette.json").write_text(json.dumps(PALETTE), encoding="utf-8")
        for depth in (1, 2, 4):
            with self.subTest(depth=depth):
                for frame in self.frames("--depth", depth):
                    self.assertLessEqual(colours(frame), colours(self.still))
                    # The middle column stays opaque from the head to the feet's height.
                    self.assertTrue(all(frame.getpixel((10, y))[3] == 255
                                        for y in range(top(frame, 10), 35)))
                result = run_script(SCRIPTS / "check_frames.py", *(
                    self.folder / name for name in ("idle.png", "idle.json", "palette.json")))
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_same_inputs_give_the_same_files(self):
        runs = []
        for real in (True, False):
            result = self.breathe("--head", HEAD, "--chest", CHEST, real=real)
            self.assertEqual(result.returncode, 0, result.stderr)
            runs.append([(self.folder / name).read_bytes() for name in ("idle.png", "idle.json")])
        self.assertEqual(*runs)

    def test_bad_rows_or_depth_exit_2_with_one_line_and_write_nothing(self):
        before = (self.folder / "still.png").read_bytes()
        good = ("--head", HEAD, "--chest", CHEST)
        cases = {
            "head above the character": ("--head", 3, "--chest", CHEST),
            "chest below the character": ("--head", HEAD, "--chest", 35),
            "wrong order": ("--head", CHEST, "--chest", HEAD),
            "same row": ("--head", HEAD, "--chest", HEAD),
            "depth larger than the chest": (*good, "--depth", CHEST - HEAD + 1),
            "no depth": (*good, "--depth", 0),
            "not a number": ("--head", "x", "--chest", CHEST),
        }
        for case, options in cases.items():
            with self.subTest(case=case):
                self.assert_refused(self.breathe(*options))
        with self.subTest(case="output over the still"):
            self.assert_refused(self.breathe(*good, output="still.png"))
            self.assertEqual((self.folder / "still.png").read_bytes(), before)
        with self.subTest(case="no transparent background"):
            self.still.convert("RGB").save(self.folder / "still.png")
            self.assert_refused(self.breathe(*good))

    def test_still_and_strip_on_different_drives_are_refused(self):
        # Only Windows raises ValueError from relpath, so it is simulated.
        sys.path.insert(0, str(SCRIPTS))
        self.addCleanup(sys.path.remove, str(SCRIPTS))
        import breathe
        argv = ["breathe.py", str(self.folder / "still.png"), str(self.folder / "idle.png"),
                "--head", str(HEAD), "--chest", str(CHEST)]
        with mock.patch("os.path.relpath", side_effect=ValueError), mock.patch("sys.argv", argv):
            with self.assertRaises(breathe.UsageError) as error:
                breathe.main()
        self.assertEqual(len(str(error.exception).splitlines()), 1)
        self.assertEqual([path.name for path in self.folder.iterdir()], ["still.png"])

    def assert_refused(self, result):
        self.assertEqual((result.returncode, result.stdout), (2, ""), result.stderr)
        self.assertEqual(len(result.stderr.splitlines()), 1, result.stderr)
        self.assertEqual([path.name for path in self.folder.iterdir()], ["still.png"])


if __name__ == "__main__":
    unittest.main()
