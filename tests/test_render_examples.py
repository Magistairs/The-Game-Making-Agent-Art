import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageSequence

ROOT = Path(__file__).resolve().parents[1]


def gif_frames(path):
    with Image.open(path) as image:
        return [frame.convert("RGB").tobytes() for frame in ImageSequence.Iterator(image)]


class RenderExamplesTest(unittest.TestCase):
    def test_renders_declared_commands_and_fails_on_a_failure(self):
        def render(examples):
            return subprocess.run(
                ["pwsh", "-NoProfile", "-File", str(ROOT / "tools" / "render-examples.ps1"),
                 "-Examples", str(examples)], capture_output=True, text=True)

        with tempfile.TemporaryDirectory() as folder:
            examples = Path(folder) / "examples"
            # The kit is checked by test_kit.py, the many sheets of the army by test_code_drawn_redraw.py.
            shutil.copytree(ROOT / "examples", examples, ignore=shutil.ignore_patterns("kit", "army"))
            outputs = [examples / name for name in (
                "courier/courier-walk.png", "courier/courier-walk.json", "courier/courier-walk.gif",
                "explosion/explosion.png", "explosion/explosion.json", "explosion/explosion.gif",
                "potion/potion.png",
                "pixel-potion/pixel-potion.png", "pixel-potion/pixel-potion-preview.png",
                "rig-walk/base.png", "rig-walk/walk.png", "rig-walk/walk.json",
                "truck/truck.png", "truck/truck.json", "truck/truck.gif", "truck/truck-preview.png",
                "truck/truck-isometric.png", "truck/truck-isometric.json",
                "truck/truck-isometric-preview.png",
                "tank/hull.png", "tank/hull.json", "tank/turret.png", "tank/turret.json",
                "tank/turret-shot.gif", "tank/tank.png", "tank/tank.json", "tank/tank.gif")]
            for output in outputs:
                output.unlink()
            # A folder the script does not know is rendered from its render.json alone.
            shutil.copytree(examples / "potion", examples / "added")
            outputs.append(examples / "added" / "potion.png")
            run = render(examples)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            self.assertEqual([output for output in outputs if not output.is_file()], [])
            # A preview that its command no longer gives would change in every run of the script.
            stale = [output.name for output in outputs if output.suffix == ".gif"
                     and gif_frames(output) != gif_frames(ROOT / "examples" / output.relative_to(examples))]
            self.assertEqual(stale, [], "run ./tools/render-examples.ps1 and commit these previews")
            # "added" sorts first: the run fails on its first command.
            (examples / "added" / "palette.json").write_text("{}", encoding="utf-8")
            self.assertNotEqual(render(examples).returncode, 0)

    def test_refuses_an_agy_process_before_running_anything(self):
        with tempfile.TemporaryDirectory() as folder:
            examples = Path(folder) / "examples"
            # A valid folder sorts first: its output must not exist, as nothing ran.
            shutil.copytree(ROOT / "examples" / "potion", examples / "a-first")
            (examples / "a-first" / "potion.png").unlink()
            (examples / "b-agy").mkdir()
            (examples / "b-agy" / "render.json").write_text(json.dumps(
                {"commands": [["processes/agy-sprite/scripts/still.py"]]}), encoding="utf-8")
            run = subprocess.run(
                ["pwsh", "-NoProfile", "-File", str(ROOT / "tools" / "render-examples.ps1"),
                 "-Examples", str(examples)], capture_output=True, text=True)
            self.assertNotEqual(run.returncode, 0)
            self.assertIn("agy process refused", run.stdout + run.stderr)
            self.assertFalse((examples / "a-first" / "potion.png").exists())
