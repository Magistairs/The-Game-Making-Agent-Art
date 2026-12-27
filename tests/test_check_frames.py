import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from tests.script_runner import run_script

ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / "processes" / "setup" / "scripts" / "check_frames.py"
INK = (0x11, 0x22, 0x33, 255)
SIZE = 24
BODY = (4, 4, 13, 13)  # a 10x10 box, both ends included


class TestCheckFrames(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        (self.folder / "palette.json").write_text('{"ink": "#112233"}', encoding="utf-8")

    def check(self, frames, *options, real=False, **data):
        """Runs check_frames.py on a strip of frames, each a list of (box, colour) to fill."""
        strip = Image.new("RGBA", (SIZE * len(frames), SIZE))
        for i, boxes in enumerate(frames):
            frame = Image.new("RGBA", (SIZE, SIZE))
            for box, colour in boxes:
                ImageDraw.Draw(frame).rectangle(box, fill=colour)
            strip.paste(frame, (i * SIZE, 0))
        strip.save(self.folder / "strip.png")
        data = {"frames": len(frames), "frameWidth": SIZE, "frameHeight": SIZE, **data}
        (self.folder / "strip.json").write_text(json.dumps(data), encoding="utf-8")
        return run_script(CHECK, *(self.folder / name for name in
                                   ("strip.png", "strip.json", "palette.json")), *options, real=real)

    def test_each_defect_is_reported_with_its_frame_and_position(self):
        clean = [(BODY, INK)]
        cases = [
            ("clean", [(BODY, INK)], []),
            ("hole", clean + [((6, 7, 7, 8), (0, 0, 0, 0))],
             ["frame 1: hole of 4 pixels at (6, 7)"]),
            ("island", clean + [((15, 5, 15, 5), INK)],
             ["frame 1: detached island of 1 pixel at (15, 5)"]),
            ("palette", clean + [((5, 6, 6, 6), (1, 2, 3, 255))],
             ["frame 1: off-palette colour #010203, 2 pixels, first at (5, 6)"]),
            ("jump", [((4, 4, 20, 13), INK)],
             ["frame 1: opaque size jumps from 100 to 170 pixels since frame 0, box at (4, 4)",
              "frame 1: bounding box jumps from (4, 4, 14, 14) to (4, 4, 21, 14) since frame 0, "
              "box at (4, 4)"]),
        ]
        for case, second, lines in cases:
            with self.subTest(case=case):
                result = self.check([clean, second])
                self.assertEqual((result.returncode, result.stdout.splitlines()),
                                 (1 if lines else 0, lines), result.stderr)
        # A frame missing in the middle is a jump both ways; an empty last one is not.
        self.assertEqual(self.check([clean, [], clean]).stdout.splitlines(), [
            "frame 1: opaque size jumps from 100 to 0 pixels since frame 0, box at (4, 4)",
            "frame 2: opaque size jumps from 0 to 100 pixels since frame 1, box at (4, 4)"])
        self.assertEqual(self.check([clean, []]).returncode, 0)

    def test_limits_json_and_usage_errors(self):
        frames = [[(BODY, INK)], [(BODY, INK), ((17, 4, 19, 6), INK)]]  # a 9-pixel island
        self.assertEqual(self.check(frames, real=True).returncode, 0)
        # The data file raises the size, and the flag wins over it.
        result = self.check(frames, "--json", islandSize=10)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(json.loads(result.stdout), [{
            "check": "island", "frame": 1, "x": 17, "y": 4,
            "message": "frame 1: detached island of 9 pixels at (17, 4)"}])
        self.assertEqual(self.check(frames, "--island-size", "9", islandSize=10).returncode, 0)
        jump = [[(BODY, INK)], [((4, 4, 20, 13), INK)]]
        self.assertEqual(self.check(jump, maxJump=1).returncode, 0)
        hole = [[(BODY, INK), ((6, 7, 6, 7), (0, 0, 0, 0))]]
        self.assertEqual(self.check(hole, holePixels=0).returncode, 0)
        for options, data in ((("--island-size", "0"), {}), ((), {"frameWidth": 30})):
            with self.subTest(options=options, data=data):
                result = self.check(frames, *options, **data)
                self.assertEqual((result.returncode, result.stdout), (2, ""), result.stderr)


if __name__ == "__main__":
    unittest.main()
