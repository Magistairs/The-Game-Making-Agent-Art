import contextlib
import importlib.util
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "processes" / "setup" / "scripts" / "kit_check.py"
FIXTURE = ROOT / "tests" / "fixtures" / "contract"

# Cases call main() in-process: only the command line contract needs a new interpreter.
spec = importlib.util.spec_from_file_location("kit_check", SCRIPT)
kit_check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kit_check)

INK, STONE = "#2b1d14", "#9a9a94"  # colours of the fixture palette
OFF = "#ff00ff"  # not a palette colour


def sprite(size, height, fill=STONE, outline=INK):
    """A rectangle of this height standing on the bottom edge of a transparent image."""
    image = Image.new("RGBA", size)
    box = (2, size[1] - height, size[0] - 3, size[1] - 1)
    ImageDraw.Draw(image).rectangle(box, fill=fill, outline=outline)
    return image


# At 16 pixels per unit: the character is 1.5 units high, the building 4, the icon has no height.
# The images are one row taller than their subject: check_asset.py asks for an empty top row.
CHARACTER, BUILDING = (16, 25), (48, 65)


def character(**colours):
    return "character", sprite(CHARACTER, 24, **colours)


def building(height=64):
    return "building", sprite(BUILDING, height)


def icon():
    image = Image.new("RGBA", (16, 16))  # centred: the kind's anchor
    ImageDraw.Draw(image).rectangle((2, 2, 13, 13), fill=STONE, outline=INK)
    return "icon", image


class TestKitCheck(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        shutil.copy(FIXTURE / "palette.json", self.folder)
        self.contract = json.loads((FIXTURE / "contract.json").read_text(encoding="utf-8"))
        self.contract["kinds"]["character"]["size"] = list(CHARACTER)
        self.contract["kinds"]["building"]["size"] = list(BUILDING)

    def arguments(self, assets, extra=()):
        """The command line of a kit of {name: (kind, image)}, plus entries that have no image."""
        entries = []
        for name, (kind, image) in assets.items():
            image.save(self.folder / f"{name}.png")
            entries.append({"file": f"{name}.png", "kind": kind})
        contract, kit = self.folder / "contract.json", self.folder / "kit.json"
        contract.write_text(json.dumps(self.contract), encoding="utf-8")
        kit.write_text(json.dumps(entries + list(extra)), encoding="utf-8")
        return [str(contract), str(kit)]

    def run_main(self, arguments):
        """The exit code and the lines printed for a command line."""
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = kit_check.main(arguments)
        return code, output.getvalue().splitlines()

    def check(self, assets, extra=()):
        return self.run_main(self.arguments(assets, extra))

    def failures(self, lines):
        return [line.split(": ")[0] for line in lines if line.startswith(("fail ", "error "))]

    def test_coherent_kit_passes_from_the_command_line_with_one_row_per_asset(self):
        arguments = self.arguments({"hero": character(), "house": building(), "coin": icon()})
        result = subprocess.run([sys.executable, str(SCRIPT), *arguments],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual([line.split() for line in result.stdout.splitlines()[1:]], [
            ["hero.png", "character", "12x24", "16.0", "100.0%", "1", "100.0%"],
            ["house.png", "building", "44x64", "16.0", "100.0%", "1", "100.0%"],
            ["coin.png", "icon", "12x12", "100.0%", "1", "100.0%"],  # no height, no pixels per unit
            "3 assets: 3 ok, 0 failed".split(),
        ])

    def test_building_at_half_scale_fails_scale(self):
        code, lines = self.check({"hero": character(), "house": building(32), "coin": icon()})
        self.assertEqual(code, 1, lines)
        self.assertEqual(self.failures(lines), ["fail scale house.png"])
        failure = next(line for line in lines if line.startswith("fail "))
        self.assertIn("8.0 pixels per game unit", failure)
        self.assertIn("unit is 16", failure)
        self.assertEqual(lines[-1], "3 assets: 2 ok, 1 failed")

    def test_asset_without_the_contract_outline_fails_once(self):
        kit = {"hero": character(), "ally": character(), "enemy": character(outline=STONE)}
        code, lines = self.check(kit)
        self.assertEqual((code, self.failures(lines)), (1, ["fail outline enemy.png"]), lines)
        self.assertEqual(lines[-1], "3 assets: 2 ok, 1 failed")
        self.contract["outline"] = {"colour": None, "width": 0}
        code, lines = self.check(kit)
        self.assertEqual((code, self.failures(lines)), (0, []), lines)

    def test_palette_share_under_the_median_of_the_kit(self):
        code, lines = self.check({"hero": character(), "house": building(),
                                  "enemy": character(fill=OFF)})
        self.assertEqual((code, self.failures(lines)), (1, ["fail palette enemy.png"]), lines)
        # Exactly at both limits (10 % of the unit, 10 points) passes despite float noise.
        asset = {"kind": "character", "outline": None, "scale": 17.6, "palette": 0.8}
        self.assertEqual(kit_check.failures(16, [asset, asset, {**asset, "palette": 0.7}]), [])

    def test_animation_sheet_has_one_row_per_row_and_a_half_height_row_fails_scale(self):
        heights = {"down": 24, "left": 12, "up": 24}  # frames of 16x25, two per row
        sheet = Image.new("RGBA", (32, 25 * len(heights)))
        for index, height in enumerate(heights.values()):
            for frame in range(2):
                sheet.paste(sprite(CHARACTER, height), (frame * 16, index * 25))
        arguments = self.arguments({"hero": ("character", sheet), "house": building()})
        (self.folder / "hero.json").write_text(json.dumps({
            "frames": 2, "frameWidth": 16, "frameHeight": 25,
            "rows": [{"y": 25 * i, "variant": {"dir": name}} for i, name in enumerate(heights)],
        }), encoding="utf-8")
        code, lines = self.run_main(arguments)
        self.assertEqual([line.split()[0:2] for line in lines[1:5]], [
            ["hero.png", "(dir=down)"], ["hero.png", "(dir=left)"], ["hero.png", "(dir=up)"],
            ["house.png", "building"]])
        self.assertEqual((code, self.failures(lines)), (1, ["fail scale hero.png (dir=left)"]), lines)
        self.assertEqual(lines[-1], "2 assets: 1 ok, 1 failed")
        # Data that does not match the image is one error line, a failed asset.
        (self.folder / "hero.json").write_text(json.dumps(
            {"frames": 3, "frameWidth": 16, "frameHeight": 25}), encoding="utf-8")
        code, lines = self.run_main(arguments)
        self.assertEqual((code, self.failures(lines)), (1, ["error hero.png"]), lines)

    def test_asset_failing_a_check_of_check_asset_is_named_alone_and_counted_once(self):
        kit = {"hero": character(), "ally": character(), "house": building(),
               "pale": character(fill="#5a8f3d", outline="#5a8f3d")}
        self.contract["outline"]["colour"] = None  # the pale edge would fail the outline check too
        code, lines = self.check(kit)  # nearly the ground's colour: too little contrast
        self.assertEqual(code, 1, lines)
        self.assertEqual(self.failures(lines), ["fail contrast pale.png"], lines)
        self.assertIn("and the ground", lines[-2])
        self.assertEqual(lines[-1], "4 assets: 3 ok, 1 failed")
        # A sheet frame that touches the top edge fails margin, naming its row and frame.
        sheet = Image.new("RGBA", (32, 25))
        sheet.paste(sprite(CHARACTER, 24), (0, 0))
        sheet.paste(sprite(CHARACTER, 25), (16, 0))
        arguments = self.arguments({"hero": ("character", sheet)})
        (self.folder / "hero.json").write_text(json.dumps(
            {"frames": 2, "frameWidth": 16, "frameHeight": 25}), encoding="utf-8")
        code, lines = self.run_main(arguments)
        self.assertEqual((code, self.failures(lines)), (1, ["fail margin (frame 1) hero.png"]), lines)

    def test_undecided_fields_are_one_skip_line_each_and_the_other_checks_still_fail(self):
        kit = {"hero": character(), "ally": character(), "house": building(32), "coin": icon()}
        self.contract["outline"] = None
        self.contract["kinds"]["building"]["heightUnits"] = None
        code, lines = self.check(kit)  # the house is at half scale, which is not known any more
        self.assertEqual((code, self.failures(lines)), (0, []), lines)
        self.assertEqual([line for line in lines if line.startswith("skip ")],
                         ["skip outline: outline is undecided",
                          "skip scale: kinds.building.heightUnits is undecided"])
        self.contract["kinds"]["building"]["heightUnits"] = 4
        self.contract["unit"] = None
        code, lines = self.check({**kit, "wide": ("character", sprite((18, 25), 24))})
        self.assertEqual((code, self.failures(lines)), (1, ["fail size wide.png"]), lines)
        self.assertEqual(lines.count("skip scale: unit is undecided"), 1, lines)

    def test_an_undecided_size_does_not_hide_another_asset_at_half_scale(self):
        self.contract["kinds"]["building"]["size"] = None
        half = ("character", sprite(CHARACTER, 12))  # half the height of character()
        code, lines = self.check({"house": building(), "hero": half})
        self.assertEqual(code, 1, lines)
        self.assertEqual([line for line in lines if line.startswith("skip ")],
                         ["skip size: kinds.building.size is undecided"])
        self.assertEqual(self.failures(lines), ["fail scale hero.png"], lines)

    def test_object_hard_to_see_on_a_ground_tile_is_a_warning_that_changes_nothing_else(self):
        self.contract["kinds"]["ground"] = {"size": [16, 16], "anchor": "centre", "groundTile": True}
        self.contract["ground"] = None  # undecided: the comparison does not use it
        kit = {"hero": character(), "coin": icon()}
        before = self.check(kit)  # no ground tile in the list: nothing is compared
        self.assertEqual(before[0], 0, before)
        self.assertFalse([line for line in before[1] if line.startswith("warn ")])
        kit.update({"dark": ("ground", Image.new("RGBA", (16, 16), INK)),
                    "pale": ("ground", Image.new("RGBA", (16, 16), STONE))})
        code, lines = self.check(kit)
        # The hero's ink edge stands out on the pale tile and is warned about on the dark one,
        # whatever its stone fill; the icon has no height.
        self.assertEqual([line.split(":")[0] for line in lines if line.startswith("warn ")],
                         ["warn contrast hero.png on dark.png"], lines)
        self.assertEqual((code, self.failures(lines)), (0, []), lines)
        self.assertEqual(lines[-1], "4 assets: 4 ok, 0 failed")
        # A sheet is measured on the first frame of each row, and the warning names the row.
        sheet = Image.new("RGBA", (16, 50))
        for index in range(2):
            sheet.paste(sprite(CHARACTER, 24, outline=STONE if index else INK), (0, index * 25))
        arguments = self.arguments({"walk": ("character", sheet), **{
            name: kit[name] for name in ("dark",)}})
        (self.folder / "walk.json").write_text(json.dumps({
            "frames": 1, "frameWidth": 16, "frameHeight": 25,
            "rows": [{"y": 25 * i, "variant": {"dir": name}} for i, name in enumerate(("a", "b"))],
        }), encoding="utf-8")
        _, lines = self.run_main(arguments)
        self.assertEqual([line.split(":")[0] for line in lines if line.startswith("warn ")],
                         ["warn contrast walk.png (dir=a) on dark.png"], lines)

    def test_missing_file_and_unknown_kind_are_one_error_line_each(self):
        code, lines = self.check({"hero": character(), "beast": ("dragon", sprite(CHARACTER, 24))},
                                 [{"file": "absent.png", "kind": "character"}])
        self.assertEqual(code, 1, lines)
        self.assertEqual(self.failures(lines), ["error beast.png", "error absent.png"])
        self.assertTrue(any(line.startswith("hero.png") for line in lines), lines)
        self.assertEqual(lines[-1], "3 assets: 1 ok, 2 failed")


if __name__ == "__main__":
    unittest.main()
