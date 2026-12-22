import json
import shutil
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from tests.script_runner import run_script

ROOT = Path(__file__).resolve().parents[1]
REDRAW = ROOT / "processes" / "code-drawn" / "scripts" / "redraw.py"
BREATHE = ROOT / "processes" / "setup" / "scripts" / "breathe.py"
TRANSITIONS = ROOT / "processes" / "transition-tiles" / "scripts" / "transitions.py"
SCRIPT = '''"""A dot.

draw: palette=art/palette.json output="art/{name}.png"
"""
from PIL import Image


def draw(palette):
    return Image.new("RGBA", (2, 2), palette["ink"])
'''
HERO = '''"""A still character.

draw: palette=art/palette.json output=art/hero.png
"""
from PIL import Image, ImageDraw


def draw(palette):
    image = Image.new("RGBA", (6, 10), (0, 0, 0, 0))
    ImageDraw.Draw(image).rectangle((1, 1, 4, 8), fill=palette["ink"])
    return image
'''
UNMARKED = '''from pathlib import Path

Path(__file__).with_name("ran.txt").write_text("run")


def draw(palette):
    return None
'''


def redraw(project, *options, real=False):
    return run_script(REDRAW, project, *options, real=real)


class TestRedraw(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.project = Path(folder.name)
        self.art = self.project / "art"
        self.art.mkdir()
        self.set_colour("#ff0000")
        (self.art / "dot.py").write_text(SCRIPT.format(name="dot"), encoding="utf-8")

    def set_colour(self, colour):
        (self.art / "palette.json").write_text('{{"ink": "{}"}}'.format(colour), encoding="utf-8")

    def colour(self):
        with Image.open(self.art / "dot.png") as image:
            return image.getpixel((0, 0))

    def assert_run(self, result, code, *lines):
        self.assertEqual((result.returncode, result.stdout.splitlines()), (code, list(lines)), result.stderr)

    def test_changed_then_unchanged_keeps_the_file(self):
        self.assert_run(redraw(self.project, real=True), 0,
                        "changed art/dot.png", "1 changed, 0 unchanged, 0 failed, 0 skipped")
        # Same pixels in other bytes: the file must be left as it is.
        with Image.open(self.art / "dot.png") as image:
            pixels = image.copy()
        pixels.save(self.art / "dot.png", compress_level=0)
        before = (self.art / "dot.png").read_bytes()
        self.assert_run(redraw(self.project), 0,
                        "unchanged art/dot.png", "0 changed, 1 unchanged, 0 failed, 0 skipped")
        self.assertEqual((self.art / "dot.png").read_bytes(), before)
        self.set_colour("#00ff00")
        self.assert_run(redraw(self.project), 0,
                        "changed art/dot.png", "1 changed, 0 unchanged, 0 failed, 0 skipped")
        self.assertEqual(self.colour(), (0, 255, 0, 255))

    def test_failed_asset_does_not_stop_the_batch(self):
        (self.art / "bad.py").write_text(SCRIPT.format(name="bad").replace('"ink"', '"gold"'),
                                         encoding="utf-8")
        # Like draw.py, the batch creates a missing output folder.
        (self.art / "new.py").write_text(SCRIPT.format(name="out/new"), encoding="utf-8")
        self.assert_run(redraw(self.project), 1,
                        "failed art/bad.py: {}: missing colour 'gold'".format(self.art / "palette.json"),
                        "changed art/dot.png", "changed art/out/new.png",
                        "2 changed, 0 unchanged, 1 failed, 0 skipped")

    def test_script_without_the_line_is_skipped_and_never_run(self):
        (self.art / "old.py").write_text(UNMARKED, encoding="utf-8")
        (self.art / "helper.py").write_text("VALUE = 1\n", encoding="utf-8")  # not a drawing script
        result = redraw(self.project)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("skipped art/old.py: no draw: line, add to its docstring: draw: palette=",
                      result.stdout)
        self.assertNotIn("helper.py", result.stdout)
        self.assertIn("1 changed, 0 unchanged, 0 failed, 1 skipped", result.stdout)
        self.assertFalse((self.art / "ran.txt").exists())

    def test_scripts_in_dependency_folders_are_never_run_or_listed(self):
        marker = 'from pathlib import Path\nPath(__file__).with_name("ran.txt").write_text("run")\n'
        folders = [self.project / "node_modules" / "pack", self.art / "vendor"]
        for folder in folders:
            folder.mkdir(parents=True)
            (folder / "evil.py").write_text(SCRIPT.format(name="evil") + marker, encoding="utf-8")
        for options, code in ((("--check",), 1), ((), 0)):
            self.assert_run(redraw(self.project, *options), code,
                            "changed art/dot.png", "1 changed, 0 unchanged, 0 failed, 0 skipped")
        self.assertEqual([(folder / "ran.txt").exists() for folder in folders], [False, False])

    def test_check_writes_nothing_and_fails_on_a_change(self):
        self.assert_run(redraw(self.project, "--check"), 1,
                        "changed art/dot.png", "1 changed, 0 unchanged, 0 failed, 0 skipped")
        self.assertFalse((self.art / "dot.png").exists())
        redraw(self.project)
        self.assert_run(redraw(self.project, "--check"), 0,
                        "unchanged art/dot.png", "0 changed, 1 unchanged, 0 failed, 0 skipped")
        self.set_colour("#00ff00")
        self.assertEqual(redraw(self.project, "--check").returncode, 1)
        self.assertEqual(self.colour(), (255, 0, 0, 255))
        # A preview alone makes the asset changed.
        self.set_colour("#ff0000")
        (self.art / "dot.py").write_text(
            SCRIPT.format(name="dot").replace('dot.png"', 'dot.png" preview=art/big.png scale=3'),
            encoding="utf-8")
        self.assert_run(redraw(self.project, "--check"), 1,
                        "changed art/dot.png", "1 changed, 0 unchanged, 0 failed, 0 skipped")
        self.assertFalse((self.art / "big.png").exists())
        self.assert_run(redraw(self.project), 0,
                        "changed art/dot.png", "1 changed, 0 unchanged, 0 failed, 0 skipped")
        with Image.open(self.art / "big.png") as preview:
            self.assertEqual(preview.size, (6, 6))

    def test_palette_only_asset_with_an_off_palette_pixel_fails_and_is_not_written(self):
        marked = SCRIPT.format(name="dot").replace('dot.png"', 'dot.png" preview=art/big.png palette-only')
        (self.art / "dot.py").write_text(marked, encoding="utf-8")
        self.assert_run(redraw(self.project), 0,
                        "changed art/dot.png", "1 changed, 0 unchanged, 0 failed, 0 skipped")
        self.assert_run(redraw(self.project), 0,
                        "unchanged art/dot.png", "0 changed, 1 unchanged, 0 failed, 0 skipped")
        before = [(self.art / name).read_bytes() for name in ("dot.png", "big.png")]
        (self.art / "dot.py").write_text(marked.replace('palette["ink"]', "(0, 0, 255, 255)"), encoding="utf-8")
        for options in ((), ("--check",)):
            self.assert_run(redraw(self.project, *options), 1,
                            "failed art/dot.py: 4 off-palette pixels, e.g. #0000ff at (0, 0)",
                            "0 changed, 0 unchanged, 1 failed, 0 skipped")
        self.assertEqual([(self.art / name).read_bytes() for name in ("dot.png", "big.png")], before)

    def test_animation_writes_strip_and_frame_data(self):
        (self.art / "dot.py").write_text(
            SCRIPT.format(name="dot").replace("def draw(palette):", "FRAMES = 2\n\n\ndef draw(palette, frame):"),
            encoding="utf-8")
        self.assert_run(redraw(self.project), 0,
                        "changed art/dot.png", "1 changed, 0 unchanged, 0 failed, 0 skipped")
        with Image.open(self.art / "dot.png") as strip:
            self.assertEqual(strip.size, (4, 2))
        data = self.art / "dot.json"
        self.assertEqual(json.loads(data.read_text(encoding="utf-8"))["frames"], 2)
        # The keys asset_data.py adds are kept, and do not make the asset changed.
        extended = dict(json.loads(data.read_text(encoding="utf-8")), footprint={"columns": 1})
        data.write_text(json.dumps(extended, indent=2) + "\n", encoding="utf-8", newline="\n")
        self.assert_run(redraw(self.project), 0,
                        "unchanged art/dot.png", "0 changed, 1 unchanged, 0 failed, 0 skipped")
        self.assertEqual(json.loads(data.read_text(encoding="utf-8")), extended)
        # A recipe left by rig.py goes when draw.py writes the strip again.
        stale = dict(extended, recipe={"base": "b.png", "rig": "r.json", "poses": "p.json",
                                       "palette": "palette.json"}, frames=3)
        data.write_text(json.dumps(stale, indent=2) + "\n", encoding="utf-8", newline="\n")
        self.assert_run(redraw(self.project), 0,
                        "changed art/dot.png", "1 changed, 0 unchanged, 0 failed, 0 skipped")
        self.assertEqual(json.loads(data.read_text(encoding="utf-8")), extended)
        # Outdated frame data alone makes the asset changed.
        data.write_text("{}", encoding="utf-8")
        self.assert_run(redraw(self.project, "--check"), 1,
                        "changed art/dot.png", "1 changed, 0 unchanged, 0 failed, 0 skipped")
        self.assertEqual(data.read_text(encoding="utf-8"), "{}")

        # A failed frame check and a GIF preview each fail the asset on one line.
        script = (self.art / "dot.py").read_text(encoding="utf-8")
        pixel_apart = script.replace(
            'return Image.new("RGBA", (2, 2), palette["ink"])',
            'image = Image.new("RGBA", (9, 9))\n'
            '    image.paste(palette["ink"], (0, 0, 3, 3))\n'
            '    image.paste(palette["ink"], (8, 8, 9, 9))\n'
            '    return image')
        for broken, reason in (
                (pixel_apart, "frame check failed, integrity: frame 0: detached island of 1 pixel"),
                (script.replace('palette["ink"]', "(0, 0, 0, 0)"), "frame check failed, visible: "),
                (script.replace('dot.png"', 'dot.png" preview=art/dot.gif'), "a GIF preview is written by")):
            (self.art / "dot.py").write_text(broken, encoding="utf-8")
            result = redraw(self.project)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertTrue(result.stdout.startswith("failed art/dot.py: " + reason), result.stdout)
            self.assertFalse((self.art / "dot.gif").exists())

    def make_set(self, *options):
        """Two drawn tiles, dot (ink) and up (leaf), and their transition set, built by the CLI."""
        (self.art / "palette.json").write_text('{"ink": "#ff0000", "leaf": "#00aa00"}', encoding="utf-8")
        (self.art / "up.py").write_text(SCRIPT.format(name="up").replace('"ink"', '"leaf"'), encoding="utf-8")
        redraw(self.project)
        built = run_script(TRANSITIONS, self.art / "dot.png", self.art / "up.png", self.art,
                           "--name", "shore", *options)
        self.assertEqual(built.returncode, 0, built.stderr)
        (self.art / "shore-transitions-preview.png").unlink()

    def sheet(self):
        with Image.open(self.art / "shore-transitions.png") as image:
            return image.convert("RGBA").getpixel((0, 0)), image.convert("RGBA").getpixel((6, 6))

    def test_transition_set_is_rebuilt_from_its_new_tiles(self):
        self.make_set()
        counts = "{} changed, {} unchanged, 0 failed, 0 skipped"
        self.assert_run(redraw(self.project), 0, "unchanged art/dot.png", "unchanged art/up.png",
                        "unchanged art/shore-transitions.json", counts.format(0, 3))
        self.assertEqual(self.sheet(), ((255, 0, 0, 255), (0, 170, 0, 255)))
        json_before = (self.art / "shore-transitions.json").read_bytes()
        # --check sees the set go stale from the tile it would redraw, and writes nothing.
        (self.art / "palette.json").write_text('{"ink": "#0000ff", "leaf": "#00aa00"}', encoding="utf-8")
        self.assert_run(redraw(self.project, "--check"), 1, "changed art/dot.png", "unchanged art/up.png",
                        "changed art/shore-transitions.json", counts.format(2, 1))
        self.assertEqual(self.sheet()[0], (255, 0, 0, 255))
        self.assert_run(redraw(self.project), 0, "changed art/dot.png", "unchanged art/up.png",
                        "changed art/shore-transitions.json", counts.format(2, 1))
        self.assertEqual(self.sheet()[0], (0, 0, 255, 255))
        self.assertEqual((self.art / "shore-transitions.json").read_bytes(), json_before)
        self.assertFalse((self.art / "shore-transitions-preview.png").exists())
        self.assert_run(redraw(self.project, "--check"), 0, "unchanged art/dot.png",
                        "unchanged art/up.png", "unchanged art/shore-transitions.json", counts.format(0, 3))

    def test_set_with_a_missing_tile_fails_and_one_without_recipe_is_skipped(self):
        self.make_set("--pixel-art", "--seed", "3")
        recipe = json.loads((self.art / "shore-transitions.json").read_text(encoding="utf-8"))["recipe"]
        self.assertEqual(recipe, {"lower": "dot.png", "upper": "up.png", "seed": 3, "pixelArt": True})
        data = json.loads((self.art / "shore-transitions.json").read_text(encoding="utf-8"))
        del data["recipe"]
        (self.art / "old-transitions.json").write_text(json.dumps(data), encoding="utf-8")
        (self.art / "up.py").unlink()
        (self.art / "up.png").unlink()
        sheet = (self.art / "shore-transitions.png").read_bytes()
        result = redraw(self.project)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("skipped art/old-transitions.json: no recipe, build the set again with "
                      "transitions.py", result.stdout)
        self.assertIn("failed art/shore-transitions.json: ValueError: not a readable image",
                      result.stdout)
        self.assertIn("1 unchanged, 1 failed, 1 skipped", result.stdout)
        self.assertEqual((self.art / "shore-transitions.png").read_bytes(), sheet)

    def test_rigged_strip_is_rebuilt_from_its_new_base_drawing(self):
        root = self.project / "root"
        walk = root / "rig-walk"
        shutil.copytree(ROOT / "examples" / "rig-walk", walk, ignore=shutil.ignore_patterns("__pycache__"))
        data = walk / "walk.json"
        extended = dict(json.loads(data.read_text(encoding="utf-8")), footprint={"columns": 1})
        data.write_text(json.dumps(extended, indent=2) + "\n", encoding="utf-8", newline="\n")
        tunic = (0x4a, 0x90, 0xb8, 255)
        # An up-to-date strip with asset_data.py's keys after its recipe is unchanged.
        self.assert_run(redraw(root, "--check"), 0, "unchanged rig-walk/base.png",
                        "unchanged rig-walk/walk.json", "0 changed, 2 unchanged, 0 failed, 0 skipped")
        before ={name: (walk / name).read_bytes() for name in ("base.png", "walk.png", "walk.json")}
        palette = (walk / "palette.json").read_text(encoding="utf-8")
        (walk / "palette.json").write_text(palette.replace("#4a90b8", "#b84a4a"), encoding="utf-8")
        counts = "{} changed, {} unchanged, 0 failed, 0 skipped"
        # --check sees the strip go stale from the base drawing it would redraw, and writes nothing.
        stale = ("changed rig-walk/base.png", "changed rig-walk/walk.json", counts.format(2, 0))
        self.assert_run(redraw(root, "--check"), 1, *stale)
        self.assertEqual({name: (walk / name).read_bytes() for name in before}, before)
        self.assert_run(redraw(root), 0, *stale)
        with Image.open(walk / "walk.png") as strip:
            colours = {colour for _, colour in strip.convert("RGBA").getcolors()}
        self.assertIn((0xb8, 0x4a, 0x4a, 255), colours)
        self.assertNotIn(tunic, colours)
        rebuilt = json.loads(data.read_text(encoding="utf-8"))
        self.assertEqual(rebuilt["footprint"], {"columns": 1})  # asset_data.py's keys are kept
        self.assertEqual(rebuilt["recipe"]["base"], "base.png")
        self.assert_run(redraw(root, "--check"), 0, "unchanged rig-walk/base.png",
                        "unchanged rig-walk/walk.json", counts.format(0, 2))
        # A missing input fails the strip alone, and leaves its files.
        files = {name: (walk / name).read_bytes() for name in ("walk.png", "walk.json")}
        (walk / "poses.json").unlink()
        result = redraw(root)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("failed rig-walk/walk.json: UsageError: ", result.stdout)
        self.assertIn("poses.json", result.stdout)
        self.assertIn("1 unchanged, 1 failed", result.stdout)
        self.assertEqual({name: (walk / name).read_bytes() for name in files}, files)

    def test_breathing_loop_is_rebuilt_from_its_new_still(self):
        (self.art / "hero.py").write_text(HERO, encoding="utf-8")
        other = tempfile.TemporaryDirectory()  # a direct run outside the project, so that the batch ignores it
        self.addCleanup(other.cleanup)
        hero, idle = self.art / "hero.png", self.art / "hero-idle.png"
        direct = Path(other.name) / "direct.png"
        rows = ("--head", 3, "--chest", 6)
        self.assertEqual(redraw(self.project, real=True).returncode, 0)
        self.assertEqual(run_script(BREATHE, hero, idle, *rows).returncode, 0)
        data = json.loads(idle.with_suffix(".json").read_text(encoding="utf-8"))
        data["footprint"] = {"columns": 1}  # asset_data.py's keys
        idle.with_suffix(".json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
        before = {path.name: path.read_bytes() for path in (hero, idle, idle.with_suffix(".json"))}
        self.assert_run(redraw(self.project, "--check"), 0, "unchanged art/dot.png", "unchanged art/hero.png",
                        "unchanged art/hero-idle.json", "0 changed, 3 unchanged, 0 failed, 0 skipped")
        self.set_colour("#00ff00")
        stale = ("changed art/dot.png", "changed art/hero.png", "changed art/hero-idle.json",
                 "3 changed, 0 unchanged, 0 failed, 0 skipped")
        self.assert_run(redraw(self.project, "--check"), 1, *stale)
        self.assertEqual(before["hero-idle.png"], idle.read_bytes())
        self.assert_run(redraw(self.project), 0, *stale)
        self.assertEqual(run_script(BREATHE, hero, direct, *rows).returncode, 0)
        self.assertEqual(idle.read_bytes(), direct.read_bytes())
        self.assertNotEqual(idle.read_bytes(), before["hero-idle.png"])
        self.assertEqual(json.loads(idle.with_suffix(".json").read_text(encoding="utf-8"))["footprint"],
                         {"columns": 1})
        self.assert_run(redraw(self.project, "--check"), 0, "unchanged art/dot.png", "unchanged art/hero.png",
                        "unchanged art/hero-idle.json", "0 changed, 3 unchanged, 0 failed, 0 skipped")
        # A still with no drawing script, replaced by a recoloured PNG, is read from its file.
        (self.art / "hero.py").unlink()
        with Image.open(hero) as image:
            image = image.convert("RGBA")
        pixels = image.load()
        for y in range(image.height):
            for x in range(image.width):
                if pixels[x, y][3]:
                    pixels[x, y] = (0, 0, 255, 255)
        image.save(hero)
        self.assert_run(redraw(self.project), 0, "unchanged art/dot.png", "changed art/hero-idle.json",
                        "1 changed, 1 unchanged, 0 failed, 0 skipped")
        self.assertEqual(run_script(BREATHE, hero, direct, *rows).returncode, 0)
        self.assertEqual(idle.read_bytes(), direct.read_bytes())
        # A missing still, an unusable recipe and rows that no longer fit fail the loop alone.
        recipe = json.loads(idle.with_suffix(".json").read_text(encoding="utf-8"))["recipe"]
        kept = hero.read_bytes()
        hero.unlink()
        for case, changes in (("missing still", None), ("unusable recipe", {"head": "3"}),
                              ("rows that do not fit", {"chest": 30})):
            with self.subTest(case=case):
                if changes is not None:
                    hero.write_bytes(kept)
                    data["recipe"] = {**recipe, **changes}
                    idle.with_suffix(".json").write_text(json.dumps(data), encoding="utf-8")
                files = {path.name: path.read_bytes() for path in (idle, idle.with_suffix(".json"))}
                result = redraw(self.project)
                self.assertEqual(result.returncode, 1, result.stderr)
                failed = [line for line in result.stdout.splitlines() if line.startswith("failed")]
                self.assertEqual(len(failed), 1, result.stdout)
                self.assertTrue(failed[0].startswith("failed art/hero-idle.json: "), failed[0])
                self.assertIn("1 failed", result.stdout)
                self.assertEqual({path.name: path.read_bytes() for path in (idle, idle.with_suffix(".json"))},
                                 files)

    def test_examples_match_their_scripts(self):
        examples = self.project / "examples"
        # The kit is drawn by test_kit.py.
        shutil.copytree(ROOT / "examples", examples,
                        ignore=shutil.ignore_patterns("__pycache__", "kit"))
        self.assert_run(redraw(examples, "--check"), 0,
                        "unchanged army/sheets/apc.png",
                        "unchanged army/sheets/apc_turret.png",
                        "unchanged army/sheets/barracks.png",
                        "unchanged army/sheets/bomber.png",
                        "unchanged army/sheets/bomber_shadow.png",
                        "unchanged army/sheets/bunker.png",
                        "unchanged army/sheets/bunker_gun.png",
                        "unchanged army/sheets/depot.png",
                        "unchanged army/sheets/factory.png",
                        "unchanged army/sheets/flak.png",
                        "unchanged army/sheets/flak_turret.png",
                        "unchanged army/sheets/headquarters.png",
                        "unchanged army/sheets/helicopter.png",
                        "unchanged army/sheets/helicopter_rotor.png",
                        "unchanged army/sheets/helicopter_shadow.png",
                        "unchanged army/sheets/helipad.png",
                        "unchanged army/sheets/jeep.png",
                        "unchanged army/sheets/jeep_gun.png",
                        "unchanged army/sheets/jet.png",
                        "unchanged army/sheets/jet_shadow.png",
                        "unchanged army/sheets/launcher.png",
                        "unchanged army/sheets/launcher_rack.png",
                        "unchanged army/sheets/radar.png",
                        "unchanged army/sheets/radar_dish.png",
                        "unchanged army/sheets/sandbags.png",
                        "unchanged army/sheets/tank.png",
                        "unchanged army/sheets/tank_turret.png",
                        "unchanged army/sheets/transport.png",
                        "unchanged army/sheets/watchtower.png",
                        "unchanged courier/courier-walk.png",
                        "unchanged explosion/explosion.png",
                        "unchanged pixel-meadow/meadow.png",
                        "unchanged pixel-potion/pixel-potion.png",
                        "unchanged potion/potion.png",
                        "unchanged rig-walk/base.png",
                        "unchanged tank/hull.png",
                        "unchanged tank/tank.png",
                        "unchanged tank/turret.png",
                        "unchanged truck/truck-isometric.png",
                        "unchanged truck/truck.png",
                        "unchanged rig-walk/walk.json",
                        "0 changed, 41 unchanged, 0 failed, 0 skipped")


if __name__ == "__main__":
    unittest.main()
