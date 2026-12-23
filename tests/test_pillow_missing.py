"""draw.py is the prerequisite probe of the code-drawn and rig skills: without Pillow it says so in
one line, with the script that prints the install line."""
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DRAW = ROOT / "processes" / "code-drawn" / "scripts" / "draw.py"
CHECK = ROOT / "processes" / "setup" / "scripts" / "check.py"


class TestPillowMissing(unittest.TestCase):
    def test_version_without_pillow_is_one_line_and_names_the_setup_check(self):
        # -S leaves Pillow out of the path of the Python of the tests.
        result = subprocess.run([sys.executable, "-I", "-S", str(DRAW), "--version"],
                                capture_output=True, text=True, encoding="utf-8")
        self.assertEqual((result.returncode, result.stdout), (1, ""))
        self.assertRegex(
            result.stderr,
            r"^Pillow is missing for this Python \(.+\)\. .+ prints the install line\.\n$")
        named = result.stderr.split("). ")[1].removesuffix(" prints the install line.\n")
        self.assertTrue(Path(named).samefile(CHECK), named)


if __name__ == "__main__":
    unittest.main()
