import contextlib
import importlib.util
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "processes" / "setup" / "scripts" / "kit_add.py"

spec = importlib.util.spec_from_file_location("kit_add", SCRIPT)
kit_add = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kit_add)

PLAN = """# Asset kit plan

| Done | Name | Kind | Size | Process | Colours | Description |
|---|---|---|---|---|---|---|
| yes | hero | character | 8x8 | code-drawn | | a hero |
| yes | house | building | 8x8 | code-drawn | | a house |
"""


class TestKitAdd(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.plan = self.folder / "plan.md"
        self.plan.write_text(PLAN, encoding="utf-8")

    def png(self, name, colour=(9, 9, 9, 255), size=(8, 8)):
        path = self.folder / name
        path.parent.mkdir(exist_ok=True)
        Image.new("RGBA", size, colour).save(path, "PNG")
        return str(path)

    def add(self, entry, *files):
        """The exit code and the lines printed, errors included."""
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            code = kit_add.main([str(self.plan), entry, *files])
        return code, output.getvalue().splitlines()

    def kit(self, name="kit.json"):
        return json.loads((self.folder / name).read_text(encoding="utf-8"))

    def test_command_line_creates_the_list_with_the_kind_of_the_plan(self):
        files = [self.png("hero.png"), self.png("art/walk.png", size=(16, 8))]
        (self.folder / "art" / "walk.json").write_text(
            json.dumps({"frames": 2, "frameWidth": 8, "frameHeight": 8}), encoding="utf-8")
        result = subprocess.run([sys.executable, str(SCRIPT), str(self.plan), "hero", *files],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.kit(), [{"file": "hero.png", "kind": "character"},
                                      {"file": "art/walk.png", "kind": "character"}])

    def test_existing_list_is_found_keeps_its_entries_and_gets_no_file_twice(self):
        old = [{"file": "./hero.png", "kind": "building"}, {"file": "gone.png", "kind": "character"}]
        (self.folder / "assets.json").write_text(json.dumps(old), encoding="utf-8")
        (self.folder / "scene.json").write_text("{}", encoding="utf-8")
        house = self.png("house.png")
        code, lines = self.add("house", self.png("hero.png"), house, house)
        self.assertEqual(code, 0, lines)
        self.assertEqual(self.kit("assets.json"), old + [{"file": "house.png", "kind": "building"}])
        self.assertFalse((self.folder / "kit.json").exists())

    def test_each_file_that_is_no_asset_is_refused_with_one_line(self):
        prompts = [re.search(r"Generate one image: a grid of .*", (
                       ROOT / "processes/agy-tiles/SKILL.md").read_text(encoding="utf-8"))[0],
                   re.search(r"One image with .*", (
                       ROOT / "processes/agy-sprite/objects.md").read_text(encoding="utf-8"))[0],
                   re.search(r"One sprite sheet image: .*", (
                       ROOT / "processes/agy-sprite/sheet.md").read_text(encoding="utf-8"))[0]]
        for name, prompt in zip(("ground", "props", "walk"), prompts):
            (self.folder / f"{name}.prompt.md").write_text(prompt, encoding="utf-8")
        self.png("walk/walk-strip.png")  # where sheet.py cuts walk.png
        # A source that cut_sheet.py cut into several parts.
        (self.folder / "town.cut.json").write_text(
            json.dumps({"parts": [{}, {}]}), encoding="utf-8")
        refused = [self.png(name) for name in (
            "a.agy.png", "a.guide.png", "a-preview.png", "a.preview.png", "a-x2.png",
            "a-transitions.png", "a-frame1.png", "ground.png", "props.png", "walk.png", "town.png")]
        refused.append(self.png("empty.png", colour=(0, 0, 0, 0)))
        refused.append(self.png("short.png"))
        (self.folder / "short.json").write_text(
            json.dumps({"frames": 3, "frameWidth": 8, "frameHeight": 8}), encoding="utf-8")
        (self.folder / "text.png").write_text("not an image", encoding="utf-8")
        refused += [str(self.folder / "text.png"), str(self.folder / "absent.png")]
        code, lines = self.add("hero", *refused, self.png("hero.png"))
        self.assertEqual(code, 1, lines)
        self.assertEqual([line.split(": ")[0] for line in lines if line.startswith("refused ")],
                         [f"refused {Path(file).name}" for file in refused], lines)
        self.assertEqual(self.kit(), [{"file": "hero.png", "kind": "character"}])

    def test_unknown_entry_or_a_file_that_is_not_a_list_writes_nothing(self):
        hero = self.png("hero.png")
        self.assertEqual(self.add("dragon", hero)[0], 2)
        self.assertFalse((self.folder / "kit.json").exists())
        (self.folder / "kit.json").write_text("{}", encoding="utf-8")
        self.assertEqual(self.add("hero", hero)[0], 2)
        self.assertEqual(self.kit(), {})


if __name__ == "__main__":
    unittest.main()
