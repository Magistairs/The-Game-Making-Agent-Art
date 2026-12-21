import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageSequence

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "examples" / "kit"
SETUP = "processes/setup/scripts/"
# The checks of examples/kit/README.md; kit_check.py also runs check_asset.py's checks on the six assets.
CHECKS = (
    [SETUP + "contract.py", "contract.json"],
    [SETUP + "kit_check.py", "contract.json", "kit.json"],
    ["processes/agy-tiles/scripts/tiles.py", "check", "grass.png", "sand.png"],
)


def run(command, folder):
    return subprocess.run([sys.executable, "-B", str(ROOT / command[0]), *command[1:]], cwd=folder,
                          capture_output=True, text=True)


def pictures(folder):
    """What every drawn image of the kit shows: size and pixels, or the pixels of each GIF frame.

    A *.guide.png is a reference image given to agy: no script of the kit draws it."""
    found = {}
    drawn = [path for path in folder.glob("*.png") if not path.name.endswith(".guide.png")]
    for path in sorted(drawn) + sorted(folder.glob("*.gif")):
        with Image.open(path) as image:
            found[path.name] = [(frame.size, frame.convert("RGBA").tobytes())
                                for frame in ImageSequence.Iterator(image)]
    return found


class TestKit(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.kit = Path(folder.name) / "examples" / "kit"
        shutil.copytree(KIT, self.kit, ignore=shutil.ignore_patterns("__pycache__"))
        # sailor.py reads the agy sheets of examples/sailor/, and agy.py uses pixel_grid.py.
        shutil.copytree(KIT.parent / "sailor", self.kit.parent / "sailor")
        scripts = Path("processes") / "agy-sprite" / "scripts"
        shutil.copytree(ROOT / scripts, Path(folder.name) / scripts,
                        ignore=shutil.ignore_patterns("__pycache__"))

    def test_redrawing_the_kit_gives_the_committed_pixels(self):
        committed = pictures(KIT)
        generated = ("sailor.json", "keeper.json", "shore-transitions.json")
        self.assertGreaterEqual(len(committed), 8, sorted(committed))
        for name in (*committed, *generated):
            (self.kit / name).unlink()
        for command in json.loads((KIT / "render.json").read_text(encoding="utf-8"))["commands"]:
            result = run(command, self.kit)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(pictures(self.kit), committed)
        for name in generated:
            self.assertEqual((self.kit / name).read_text(encoding="utf-8"),
                             (KIT / name).read_text(encoding="utf-8"), name)

    def test_the_kit_passes_its_checks_and_a_building_at_half_scale_fails(self):
        for command in CHECKS:
            result = run(command, self.kit)
            self.assertEqual(result.returncode, 0, f"{command}\n{result.stdout}{result.stderr}")
            self.assertNotIn("undecided", result.stdout)  # its contract decides every field
        with Image.open(self.kit / "shop.png") as shop:
            shop.resize((104, 80), Image.Resampling.NEAREST).save(self.kit / "shop.png")
        result = run(CHECKS[-2], self.kit)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("fail scale shop.png", result.stdout)


if __name__ == "__main__":
    unittest.main()
