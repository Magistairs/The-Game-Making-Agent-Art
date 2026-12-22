"""draw.py is the prerequisite probe of the code-drawn and rig skills: without Pillow it says so in
one line, with the script that prints the install line."""
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DRAW = ROOT / "processes" / "code-drawn" / "scripts" / "draw.py"
CHECK = ROOT / "processes" / "setup" / "scripts" / "check.py"


def run(script, *arguments, pillow):
    """Run a script with the Python of the tests. -S leaves Pillow out of the path."""
    flags = ["-I"] if pillow else ["-I", "-S"]
    return subprocess.run([sys.executable, *flags, str(script), *arguments],
                          capture_output=True, text=True, encoding="utf-8")


class TestPillowMissing(unittest.TestCase):
    def test_version_without_pillow_is_one_line_and_names_the_setup_check(self):
        result = run(DRAW, "--version", pillow=False)
        self.assertEqual((result.returncode, result.stdout), (1, ""))
        self.assertRegex(
            result.stderr,
            r"^Pillow is missing for this Python \(.+\)\. .+ prints the install line\.\n$")
        self.assertEqual(result.stderr.count("\n"), 1)
        named = result.stderr.split("). ")[1].removesuffix(" prints the install line.\n")
        self.assertTrue(Path(named).samefile(CHECK), named)

    def test_a_script_that_imports_draw_first_gets_the_same_line(self):
        contract = ROOT / "processes" / "setup" / "scripts" / "contract.py"
        result = run(contract, "nope.json", pillow=False)
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("Traceback", result.stderr)
        self.assertTrue(result.stderr.startswith("Pillow is missing for this Python ("), result.stderr)

    def test_version_with_pillow_is_unchanged(self):
        result = run(DRAW, "--version", pillow=True)
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        self.assertRegex(result.stdout, r"^Python \S+ Pillow \S+\n$")


if __name__ == "__main__":
    unittest.main()
