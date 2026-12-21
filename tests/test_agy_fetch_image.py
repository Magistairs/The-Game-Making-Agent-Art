import os
import tempfile
import unittest
from pathlib import Path

from tests.script_runner import run_script

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "processes" / "agy-sprite" / "scripts" / "fetch_image.py"
SINCE_EPOCH = 1700000000.0
SINCE_ISO = "2023-11-14T22:13:20Z"


class TestAgyFetchImage(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.brain = self.root / "brain"
        self.brain.mkdir()
        self.out = self.root / "assets" / "hero"

    def make_file(self, relative, mtime, content=b"img"):
        path = self.brain / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        os.utime(path, (mtime, mtime))
        return path

    def run_script(self, *args, real=False):
        return run_script(SCRIPT, *args, real=real)

    def test_one_new_file_is_copied_keeping_extension_and_creating_parents(self):
        self.make_file("conv-1/sprite.jpeg", SINCE_EPOCH + 10, b"jpeg-bytes")
        result = self.run_script("--brain", str(self.brain), "--since", SINCE_ISO, str(self.out), real=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        expected = Path(f"{self.out}.jpeg")
        self.assertEqual(result.stdout.strip(), str(expected))
        self.assertEqual(expected.read_bytes(), b"jpeg-bytes")

    def test_no_new_file_exits_one_with_one_line_message(self):
        result = self.run_script("--brain", str(self.brain), "--since", SINCE_ISO, str(self.out))
        self.assertEqual(result.returncode, 1)
        output = (result.stdout + result.stderr).strip().splitlines()
        self.assertEqual(len(output), 1)
        self.assertIn("no image", output[0].lower())
        self.assertFalse(self.out.parent.exists())

    def test_older_file_is_ignored(self):
        self.make_file("conv-1/old.png", SINCE_EPOCH - 1, b"old")
        self.make_file("conv-2/new.jpg", SINCE_EPOCH, b"new")
        result = self.run_script(
            "--brain", str(self.brain), "--since", str(int(SINCE_EPOCH)), str(self.out)
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        expected = Path(f"{self.out}.jpg")
        self.assertEqual(result.stdout.strip(), str(expected))
        self.assertEqual(expected.read_bytes(), b"new")

    def test_two_new_files_fail_without_copying_and_list_candidates_with_times(self):
        first = self.make_file("conv-1/a.png", SINCE_EPOCH + 5, b"first")
        second = self.make_file("conv-2/b.jpg", SINCE_EPOCH + 15, b"second")
        result = self.run_script("--brain", str(self.brain), "--since", SINCE_ISO, str(self.out))
        self.assertEqual(result.returncode, 1)
        output = result.stdout + result.stderr
        self.assertIn(str(first), output)
        self.assertIn(str(second), output)
        self.assertIn("2023-11-14T22:13:25Z", output)
        self.assertIn("2023-11-14T22:13:35Z", output)
        self.assertFalse(self.out.parent.exists())

    def test_newest_picks_most_recent_among_multiple_candidates(self):
        self.make_file("conv-1/a.png", SINCE_EPOCH + 5, b"first")
        self.make_file("conv-2/b.jpg", SINCE_EPOCH + 15, b"second")
        result = self.run_script(
            "--brain", str(self.brain), "--since", SINCE_ISO, "--newest", str(self.out)
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        expected = Path(f"{self.out}.jpg")
        self.assertEqual(result.stdout.strip(), str(expected))
        self.assertEqual(expected.read_bytes(), b"second")

    def test_print_now_outputs_time_accepted_by_since(self):
        self.make_file("conv-old/old.png", SINCE_EPOCH, b"old")
        now = self.run_script("--print-now")
        self.assertEqual(now.returncode, 0, now.stdout + now.stderr)
        stamp = now.stdout.strip()
        self.assertTrue(stamp)
        fresh = self.brain / "conv-new" / "new.png"
        fresh.parent.mkdir(parents=True, exist_ok=True)
        fresh.write_bytes(b"fresh")
        result = self.run_script("--brain", str(self.brain), "--since", stamp, str(self.out))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        expected = Path(f"{self.out}.png")
        self.assertEqual(result.stdout.strip(), str(expected))
        self.assertEqual(expected.read_bytes(), b"fresh")

    def test_reference_copies_are_not_results(self):
        self.make_file("conv-1/.tempmediaStorage/ref.png", SINCE_EPOCH + 5, b"reference")
        result = self.run_script("--brain", str(self.brain), "--since", SINCE_ISO, str(self.out))
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("ref.png", result.stdout + result.stderr)

    def test_no_image_prints_agy_error_and_exits_by_class(self):
        cases = {
            3: "transport error (Unavailable, HTTP 503): No capacity available for model x",
            4: "ResourceExhausted: quota exhausted (HTTP 429)",
            5: "invalid prompt",
        }
        for code, reason in cases.items():
            with self.subTest(code=code):
                brain = self.root / f"brain{code}"
                path = brain / "conv-1" / ".system_generated" / "steps" / "1.json"
                path.parent.mkdir(parents=True)
                path.write_text(
                    f'{{"status":"ERROR","error":"{reason} for me@example.com"}}', encoding="utf-8"
                )
                os.utime(path, (SINCE_EPOCH + 5, SINCE_EPOCH + 5))
                reference = brain / ".tempmediaStorage" / "ref.png"
                reference.parent.mkdir()
                reference.write_bytes(b"reference")
                os.utime(reference, (SINCE_EPOCH + 5, SINCE_EPOCH + 5))
                result = self.run_script("--brain", str(brain), "--since", SINCE_ISO, str(self.out))
                self.assertEqual(result.returncode, code, result.stdout + result.stderr)
                self.assertIn(reason, result.stderr)
                self.assertNotIn("example.com", result.stderr)

    def test_skill_uses_fetch_image_before_and_after_agy(self):
        skill = (ROOT / "processes/agy-sprite/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("scripts/fetch_image.py", skill)
        self.assertIn("--print-now", skill)
        self.assertIn("--since", skill)


if __name__ == "__main__":
    unittest.main()
