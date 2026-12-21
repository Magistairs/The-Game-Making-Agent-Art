import json
import shutil
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from tests.script_runner import run_script

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "processes" / "setup" / "scripts" / "ground.py"
EXAMPLES = (  # data file, --row options
    ("examples/kit/sailor", ["--row", "direction=right"]),
    ("examples/courier/courier-walk", ["--row", "direction=right"]),
    ("examples/rig-walk/walk", []),
)


class TestGround(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def test_the_examples_hold_the_measured_ground_per_frame_and_a_blob_of_feet_is_refused(self):
        for name, options in EXAMPLES:
            with self.subTest(name):
                shutil.copy(ROOT / f"{name}.png", self.folder)
                data_file = self.folder / Path(name).with_suffix(".json").name
                shutil.copy(ROOT / f"{name}.json", data_file)
                kept = json.loads(data_file.read_text(encoding="utf-8"))
                result = run_script(SCRIPT, data_file, *options)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(json.loads(data_file.read_text(encoding="utf-8")), kept)
                self.assertIn("groundPerFrame", kept)
                # Same bytes on a second run, and the committed file is the written one.
                # (compared without line-ending conversion: a checkout may use CRLF)
                self.assertEqual(
                    data_file.read_bytes().replace(b"\r\n", b"\n"),
                    (ROOT / f"{name}.json").read_bytes().replace(b"\r\n", b"\n"),
                )
        # Feet together in every frame: no number, and the file is left as it is.
        Image.new("RGBA", (20, 10), (200, 40, 40, 255)).save(self.folder / "blob.png")
        blob = self.folder / "blob.json"
        text = json.dumps({"image": "blob.png", "frames": 2, "frameWidth": 10, "frameHeight": 10})
        blob.write_text(text, encoding="utf-8")
        result = run_script(SCRIPT, blob)
        self.assertEqual(result.returncode, 1)
        self.assertIn("cannot tell two feet apart", result.stdout)
        self.assertEqual(blob.read_text(encoding="utf-8"), text)


if __name__ == "__main__":
    unittest.main()
