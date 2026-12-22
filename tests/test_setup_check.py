import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from processes.setup.scripts.check import idle_venv, report

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "processes" / "setup" / "scripts" / "check.py"


def found(command):
    return "/usr/bin/" + command


def not_found(command):
    return None


class TestSetupCheck(unittest.TestCase):
    def test_all_present(self):
        self.assertEqual(
            report((3, 12, 3), "12.1.1", found, windows=False),
            (["python: ok (3.12.3)", "pillow: ok (12.1.1)", "agy: ok",
              "agy-sprite: can run", "agy-tiles: can run", "code-drawn: can run",
              "rig: can run", "setup: can run", "transition-tiles: can run"], 0))

    def test_pillow_missing(self):
        lines, code = report((3, 12, 3), None, found, windows=False)
        self.assertEqual(code, 1)
        self.assertEqual(
            lines[1:3],
            ["pillow: missing",
             "  install: sudo apt install python3 python3-venv && python3 -m venv .venv"
             " && . .venv/bin/activate && pip install pillow"])
        self.assertIn("code-drawn: cannot run (pillow)", lines)
        self.assertIn("setup: can run", lines)  # it makes no asset, so it needs no Pillow
        lines, _ = report((3, 12, 3), None, found, windows=True)
        self.assertEqual(
            lines[2], r"  install: py -m venv .venv; .venv\Scripts\Activate.ps1; pip install pillow")

    def test_pillow_missing_with_a_venv_that_is_not_active(self):
        lines, code = report((3, 12, 3), None, found, windows=False, venv=True)
        self.assertEqual(code, 1)
        self.assertEqual(
            lines[1:4],
            ["pillow: missing",
             "  activate: . .venv/bin/activate (this folder has a .venv that is not active;"
             " start claude from that terminal)",
             "  install: sudo apt install python3 python3-venv && python3 -m venv .venv"
             " && . .venv/bin/activate && pip install pillow"])
        lines, _ = report((3, 12, 3), None, found, windows=True, venv=True)
        self.assertEqual(
            lines[2], r"  activate: .venv\Scripts\Activate.ps1 (this folder has a .venv that is not"
                      " active; start claude from that terminal)")
        # With Pillow there is nothing to activate.
        self.assertEqual(report((3, 12, 3), "12.1.1", found, windows=False, venv=True),
                         report((3, 12, 3), "12.1.1", found, windows=False))

    def test_idle_venv(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertFalse(idle_venv(folder, sys.prefix))  # no .venv
            venv = Path(folder, ".venv")
            venv.mkdir()
            self.assertFalse(idle_venv(folder, sys.prefix))  # a folder, not an environment
            (venv / "pyvenv.cfg").write_text("home = /usr/bin\n", encoding="utf-8")
            self.assertTrue(idle_venv(folder, sys.prefix))
            self.assertFalse(idle_venv(folder, str(venv)))  # the running Python is this .venv

    def test_python_too_old(self):
        lines, code = report((3, 9, 2), "12.1.1", found, windows=False)
        self.assertEqual(code, 1)
        self.assertEqual(
            lines[:2],
            ["python: too old (3.9.2, needs 3.11)", "  install: sudo apt install python3 python3-venv"])
        self.assertIn("code-drawn: cannot run (python 3.11+)", lines)
        lines, _ = report((3, 9, 2), "12.1.1", found, windows=True)
        self.assertEqual(lines[1], "  install: Python from https://www.python.org/downloads/")

    def test_agy_missing_keeps_exit_code_0(self):
        lines, code = report((3, 12, 3), "12.1.1", not_found, windows=False)
        self.assertEqual(code, 0)
        self.assertEqual(
            lines[2:],
            ["agy: missing (optional)", "  install: see https://antigravity.google",
             "agy-sprite: cannot run (agy)", "agy-tiles: cannot run (agy)",
             "code-drawn: can run", "rig: can run", "setup: can run", "transition-tiles: can run"])

    def test_runs_without_site_packages(self):
        # -S leaves Pillow out of the path: the script must still run and say so.
        result = subprocess.run([sys.executable, "-I", "-S", str(SCRIPT)],
                                capture_output=True, text=True)
        self.assertEqual((result.returncode, result.stderr), (1, ""))
        self.assertIn("pillow: missing\n", result.stdout)

    def test_says_to_activate_the_venv_of_the_current_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, ".venv").mkdir()
            Path(folder, ".venv", "pyvenv.cfg").write_text("home = /usr/bin\n", encoding="utf-8")
            result = subprocess.run([sys.executable, "-I", "-S", str(SCRIPT)], cwd=folder,
                                    capture_output=True, text=True)
        self.assertEqual((result.returncode, result.stderr), (1, ""))
        self.assertIn("pillow: missing\n  activate: ", result.stdout)


if __name__ == "__main__":
    unittest.main()
