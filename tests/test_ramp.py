import json
import tempfile
import unittest
from pathlib import Path

from tests.script_runner import run_script

ROOT = Path(__file__).resolve().parents[1]
RAMP = ROOT / "processes" / "setup" / "scripts" / "ramp.py"
RED = ["make", "red", "--from", "#ff0000", "--steps", "3", "--light", "0.2", "0.8"]


def run_ramp(*arguments, real=False):
    return run_script(RAMP, *arguments, real=real)


class TestRamp(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.palette = Path(folder.name) / "palette.json"

    def write_palette(self, colours):
        self.palette.write_text(json.dumps(colours), encoding="utf-8")

    def check(self, colours, ratio="1.5", real=False):
        self.write_palette(colours)
        return run_ramp("check", self.palette, "--min-contrast", ratio, real=real)

    def test_make_spreads_the_lightness_and_turns_the_hue(self):
        for shift, shades in (("0", ["#660000", "#ff0000", "#ff9999"]),
                              ("60", ["#660033", "#ff0000", "#ffcc99"]),
                              ("-60", ["#663300", "#ff0000", "#ff99cc"])):
            result = run_ramp(*RED, "--hue-shift", shift)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(list(json.loads(result.stdout).items()),
                             [("red-1", shades[0]), ("red-2", shades[1]), ("red-3", shades[2])])

    def test_make_output_passes_check_or_make_says_it_cannot(self):
        self.write_palette({})
        result = run_ramp(*RED, "--hue-shift", "60", "--write", self.palette)
        self.assertEqual(result.returncode, 0, result.stderr)
        result = run_ramp("check", self.palette, "--min-contrast", "1.5")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        # From red through green to blue: HLS lightness rises, the last shade is darker to the eye.
        result = run_ramp("make", "a", "--from", "#00ff00", "--steps", "3", "--light", "0.45", "0.55",
                          "--hue-shift", "240", "--write", self.palette)
        self.assertEqual((result.returncode, result.stdout), (2, ""), result.stderr)
        self.assertIn("luminance does not rise from a-2 to a-3", result.stderr)
        self.assertNotIn("a-1", self.palette.read_text(encoding="utf-8"))

    def test_same_inputs_give_the_same_output(self):
        first, second = (run_ramp(*RED, "--hue-shift", "25") for _ in range(2))
        self.assertEqual((first.returncode, first.stdout), (0, second.stdout))

    def test_write_adds_the_entries_after_the_existing_ones(self):
        self.write_palette({"sky": "#88ccff", "ink": "#11223380"})
        result = run_ramp(*RED, "--hue-shift", "0", "--write", self.palette, real=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(list(json.loads(self.palette.read_text(encoding="utf-8")).items()),
                         [("sky", "#88ccff"), ("ink", "#11223380"), ("red-1", "#660000"),
                          ("red-2", "#ff0000"), ("red-3", "#ff9999")])

    def test_write_refuses_an_existing_name_and_writes_nothing(self):
        self.write_palette({"red-2": "#000000"})
        before = self.palette.read_bytes()
        result = run_ramp(*RED, "--hue-shift", "0", "--write", self.palette)
        self.assertEqual((result.returncode, result.stdout), (2, ""))
        self.assertIn("red-2", result.stderr)
        self.assertEqual(len(result.stderr.splitlines()), 1, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(self.palette.read_bytes(), before)

    def test_a_failed_write_leaves_the_palette_unchanged(self):
        # A lone surrogate is valid in JSON but cannot be written back as UTF-8.
        self.write_palette({"\ud800": "#000000"})
        before = self.palette.read_bytes()
        result = run_ramp(*RED, "--hue-shift", "0", "--write", self.palette)
        self.assertEqual((result.returncode, result.stdout), (2, ""), result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(self.palette.read_bytes(), before)
        self.assertEqual(list(self.palette.parent.iterdir()), [self.palette])

    def test_check_passes_clean_sets(self):
        # Numbers order the shades, not the file: 2 comes before 10.
        result = self.check({"stone-10": "#ffffff", "stone-2": "#000000", "sky": "#88ccff",
                             "skin-1": "#000000", "skin-2": "#777777", "skin-3": "#ffffff"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(),
                         ["stone: 2 steps, lowest contrast 21.00",
                          "skin: 3 steps, lowest contrast 4.47"])

    def test_check_fails_when_the_luminance_does_not_rise(self):
        # c rises in HLS lightness (yellow 0.5, blue 0.7) but falls in relative luminance.
        result = self.check({"a-1": "#ffffff", "a-2": "#000000", "b-1": "#000000", "b-2": "#ffffff",
                             "c-1": "#ffff00", "c-2": "#6666ff"})
        self.assertEqual(result.returncode, 1, result.stderr)
        first, second, third = result.stdout.splitlines()
        self.assertIn("luminance does not rise from a-1 to a-2", first)
        self.assertEqual(second, "b: 2 steps, lowest contrast 21.00")
        self.assertIn("luminance does not rise from c-1 to c-2", third)
        self.assertNotIn("contrast of", third)

    def test_check_fails_when_two_neighbours_are_too_close(self):
        result = self.check({"a-1": "#000000", "a-2": "#777777", "a-3": "#808080"})
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("contrast of a-2 and a-3 is below 1.5", result.stdout)

    def test_check_of_a_palette_without_sets_says_so(self):
        result = self.check({"sky": "#88ccff"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(result.stdout.splitlines()), 1)
        self.assertIn("no set of shades", result.stdout)

    def test_bad_arguments_and_bad_palettes_are_refused(self):
        make = [*RED, "--hue-shift", "0"]
        self.write_palette({"a-1": "red"})
        cases = [["check", self.palette, "--min-contrast", "1.5"],
                 [*make, "--write", self.palette],
                 [*make, "--write", self.palette.with_name("missing.json")],
                 ["check", self.palette],
                 ["check", self.palette, "--min-contrast", "0.5"]]
        for option, values in (("--from", ["#f00"]), ("--steps", ["1"]), ("--light", ["0.8", "0.2"]),
                               ("--light", ["0.2", "1.5"]), ("--hue-shift", ["nan"])):
            cases.append([*make, option, *values])
        # Every option is required: the script has no default number.
        for option, count in (("--from", 1), ("--steps", 1), ("--light", 2), ("--hue-shift", 1)):
            start = make.index(option)
            cases.append(make[:start] + make[start + 1 + count:])
        for case in cases:
            with self.subTest(case=case[1:]):
                result = run_ramp(*case)
                self.assertEqual((result.returncode, result.stdout), (2, ""), result.stderr)
                self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
