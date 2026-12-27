import json
import re
import runpy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "processes" / "code-drawn" / "scripts"))
COURIER = ROOT / "examples" / "courier"


class CourierTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.palette = json.loads((COURIER / "palette.json").read_text(encoding="utf-8"))
        script = runpy.run_path(str(COURIER / "courier-walk.py"))
        cls.rows = {direction: [script["draw"](cls.palette, direction, frame)
                                for frame in range(script["FRAMES"])]
                    for direction in script["VARIANTS"]["direction"]}

    def test_main_materials_have_three_shades(self):
        for material in ("skin", "hair", "cap", "tunic", "trousers", "leather"):
            shades = [name for name in self.palette if re.fullmatch(material + "-[0-9]+", name)]
            self.assertGreaterEqual(len(shades), 3, material)

    def test_walk_has_six_different_frames_per_direction(self):
        self.assertEqual(set(self.rows), {"down", "left", "right", "up"})
        for direction, frames in self.rows.items():
            self.assertGreaterEqual(len({frame.tobytes() for frame in frames}), 6, direction)

    def test_head_is_the_same_in_every_frame_of_a_direction(self):
        for direction, frames in self.rows.items():
            heads = set()
            for frame in frames:
                top = frame.getbbox()[1]  # the top of the cap: the head follows the bob
                heads.add(frame.crop((0, top, frame.width, top + 18)).tobytes())
            self.assertEqual(len(heads), 1, direction)


if __name__ == "__main__":
    unittest.main()
