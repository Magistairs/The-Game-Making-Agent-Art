import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageSequence

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "processes" / "code-drawn" / "scripts"))
from redraw import inspect, parse, python_files, redraw


def frames(path):
    with Image.open(path) as image:
        return [(frame.size, frame.convert("RGBA").tobytes()) for frame in ImageSequence.Iterator(image)]


def commands_of(examples):
    """(folder, command) of each command of the render.json files."""
    for render in sorted(examples.glob("*/render.json")):
        for command in json.loads(render.read_text(encoding="utf-8"))["commands"]:
            yield render.parent, command


class RenderExamplesTest(unittest.TestCase):
    def test_renders_declared_commands_and_fails_on_a_failure(self):
        def render(examples):
            return subprocess.run(
                ["pwsh", "-NoProfile", "-File", str(ROOT / "tools" / "render-examples.ps1"),
                 "-Examples", str(examples)], capture_output=True, text=True)

        with tempfile.TemporaryDirectory() as folder:
            examples = Path(folder) / "examples"
            # The kit is checked by test_kit.py, the army by the test below.
            shutil.copytree(ROOT / "examples", examples, ignore=shutil.ignore_patterns("kit", "army"))
            images = {folder / argument for folder, command in commands_of(examples)
                      for argument in command[1:] if argument.endswith((".png", ".gif"))}
            data = {image.with_suffix(".json") for image in images
                    if image.suffix == ".png" and image.with_suffix(".json").is_file()}
            outputs = sorted(images | data)
            for output in outputs:
                output.unlink()
            # A folder the script does not know is rendered from its render.json alone.
            shutil.copytree(examples / "potion", examples / "added")
            run = render(examples)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            self.assertEqual([output for output in outputs + [examples / "added" / "potion.png"]
                              if not output.is_file()], [])
            stale = []
            for output in outputs:
                name = output.relative_to(examples)
                committed = ROOT / "examples" / name
                same = (output.read_text(encoding="utf-8") == committed.read_text(encoding="utf-8")
                        if output.suffix == ".json" else frames(output) == frames(committed))
                if not same:
                    stale.append(name.as_posix())
            self.assertEqual(stale, [], "run ./tools/render-examples.ps1 and commit these files")
            # "added" sorts first: the run fails on its first command.
            (examples / "added" / "palette.json").write_text("{}", encoding="utf-8")
            self.assertNotEqual(render(examples).returncode, 0)

    def test_army_sheets_match_their_scripts(self):
        # Drawn in this process and written nowhere: faster than the 29 commands of its render.json.
        examples = ROOT / "examples"
        for script in sorted((examples / "army").glob("*.py")):
            lines, _ = inspect(script)
            if lines:  # the next test fails a drawing script without one
                self.assertEqual(redraw(examples, script, lines[0], True, {})[0], "unchanged", script.name)

    def test_draw_lines_name_the_files_of_render_json(self):
        examples = ROOT / "examples"
        declared, previews = {}, {}
        for folder, command in commands_of(examples):
            if folder.name != "kit" and command[0].endswith("/draw.py"):
                script, palette, output = ("{}/{}".format(folder.name, name) for name in command[1:4])
                declared[script] = (palette, output)
                if "--preview" in command:
                    preview = command[command.index("--preview") + 1]
                    previews.setdefault(script, []).append("{}/{}".format(folder.name, preview))
        lines = {}
        for script in python_files(examples):
            name = script.relative_to(examples).as_posix()
            found, defines_draw = inspect(script)
            if (found or defines_draw) and not name.startswith("kit/"):
                self.assertEqual(len(found), 1, name)
                values = parse(found[0])
                lines[name] = (values["palette"], values["output"])
                if "preview" in values:
                    self.assertIn(values["preview"], previews.get(name, []), name)
        self.assertEqual(lines, declared)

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
