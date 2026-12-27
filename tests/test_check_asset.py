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

from tests.script_runner import run_script

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "processes" / "setup" / "scripts" / "check_asset.py"
FIXTURE = ROOT / "tests" / "fixtures" / "contract"
STILL = ROOT / "processes" / "agy-sprite" / "scripts" / "still.py"

# Cases call main() in-process: only the command line contract needs a new interpreter.
spec = importlib.util.spec_from_file_location("check_asset", SCRIPT)
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)

INK, GRASS = "#2b1d14", "#5a8f3c"  # colours of the fixture palette
LIGHT = "#fff0e0"  # not a palette colour, light enough to stand out on the grass


def sprite(size=(16, 24), box=(4, 4, 11, 23), fill=LIGHT, outline=INK):
    """A rectangle whose corners are both inside box, on a transparent image."""
    image = Image.new("RGBA", size)
    ImageDraw.Draw(image).rectangle(box, fill=fill, outline=outline)
    return image


class TestCheckAsset(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        shutil.copy(FIXTURE / "palette.json", self.folder)
        self.contract = json.loads((FIXTURE / "contract.json").read_text(encoding="utf-8"))

    def arguments(self, image, kind):
        contract = self.folder / "contract.json"
        contract.write_text(json.dumps(self.contract), encoding="utf-8")
        image.save(self.folder / "asset.png")
        return [str(contract), str(self.folder / "asset.png"), "--kind", kind]

    def check(self, image, kind="character"):
        """The exit code and {check name: (verdict, detail)}."""
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = checker.main(self.arguments(image, kind))
        results = {}
        for line in output.getvalue().splitlines():
            verdict, rest = line.split(" ", 1)
            name, detail = rest.split(": ", 1)
            results[name] = (verdict, detail)
        return code, results

    def assert_verdict(self, image, name, verdict, kind="character"):
        code, results = self.check(image, kind)
        self.assertEqual(results[name][0], verdict, results)
        failed = any(result[0] == "fail" for result in results.values())
        self.assertEqual(code, 1 if failed else 0, results)
        return results[name][1]

    def test_good_asset_passes_from_the_command_line_and_writes_nothing(self):
        arguments = self.arguments(sprite(), "character")
        before = {path: path.stat().st_mtime_ns for path in self.folder.iterdir()}
        result = subprocess.run([sys.executable, str(SCRIPT), *arguments],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual([line.split(": ")[0] for line in result.stdout.splitlines()],
                         ["ok size", "ok alpha", "ok anchor", "ok margin", "ok contrast",
                          "ok palette share", "ok outline"])
        self.assertEqual({path: path.stat().st_mtime_ns for path in self.folder.iterdir()}, before)

    def test_animation_sheet_checks_each_frame_and_names_row_and_frame(self):
        def run(rows, **data):
            """Writes a sheet of rows of frames, with its data file, and runs main() on it."""
            sheet = Image.new("RGBA", (16 * len(rows[0]), 24 * len(rows)))
            for y, row in enumerate(rows):
                for x, frame in enumerate(row):
                    sheet.paste(frame, (16 * x, 24 * y))
            arguments = self.arguments(sheet, "character")
            data = {"frames": len(rows[0]), "frameWidth": 16, "frameHeight": 24,
                    "rows": [{"y": 24 * y, "variant": {"dir": name}}
                             for y, name in enumerate(("down", "left"))], **data}
            (self.folder / "asset.json").write_text(json.dumps(data), encoding="utf-8")
            output, errors = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
                code = checker.main(arguments)
            return code, output.getvalue().splitlines(), errors.getvalue().splitlines()

        good = sprite()
        code, lines, _ = run([[good, good], [good, good]])
        self.assertEqual(code, 0, lines)
        # Frame checks on every frame, the others on the first frame of each row.
        self.assertEqual(sum(line.startswith("ok margin") for line in lines), 4, lines)
        self.assertEqual(sum(line.startswith("ok outline") for line in lines), 2, lines)

        shifted = sprite(box=(1, 4, 8, 23))  # not centred: an anchor fault, allowed after frame 0
        code, lines, _ = run([[good, shifted], [good, good]])
        self.assertEqual(code, 0, lines)
        wide = sprite(box=(0, 4, 15, 23))  # touches both sides: a margin fault, on any frame
        code, lines, _ = run([[good, good], [good, wide]])
        self.assertEqual((code, [line.split(":")[0] for line in lines if line.startswith("fail")]),
                         (1, ["fail margin (dir=left, frame 1)"]), lines)

        code, lines, errors = run([[good, good], [good, good]], frames=3)  # data not for this image
        self.assertEqual((code, lines, len(errors)), (2, [], 1), errors)

    def test_a_walk_sheet_warns_when_its_ground_per_frame_is_stale(self):
        frame = Image.new("RGBA", (16, 24))
        pen = ImageDraw.Draw(frame)
        pen.rectangle((4, 4, 11, 20), fill=LIGHT, outline=INK)
        pen.rectangle((3, 22, 3, 23), fill=INK)  # two feet 9 px apart in frame 1
        pen.rectangle((12, 22, 12, 23), fill=INK)
        sheet = Image.new("RGBA", (32, 24))
        sheet.paste(frame, (0, 0))
        sheet.paste(frame, (16, 0))
        arguments = self.arguments(sheet, "character")

        def warnings(ground):
            data = {"frames": 2, "frameWidth": 16, "frameHeight": 24, "groundPerFrame": ground}
            (self.folder / "asset.json").write_text(json.dumps(data), encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = checker.main(arguments)
            return code, [line for line in output.getvalue().splitlines() if line.startswith("warn")]

        self.assertEqual(warnings(9.0)[1], [])
        code, lines = warnings(4.5)
        self.assertEqual((code, len(lines)), (0, 1), lines)
        self.assertIn("ground.py", lines[0])

    def test_usage_errors_exit_2(self):
        arguments = self.arguments(sprite(), "character")
        (self.folder / "text.png").write_text("not an image", encoding="utf-8")
        cases = {
            "unknown kind": [*arguments[:3], "dragon"],
            "missing asset": [arguments[0], str(self.folder / "absent.png"), *arguments[2:]],
            "not a PNG": [arguments[0], str(self.folder / "text.png"), *arguments[2:]],
            "missing contract": [str(self.folder / "absent.json"), *arguments[1:]],
        }
        for case, wrong in cases.items():
            with self.subTest(case=case):
                errors = io.StringIO()
                with contextlib.redirect_stderr(errors):
                    self.assertEqual(checker.main(wrong), 2)
                self.assertEqual(len(errors.getvalue().splitlines()), 1, errors.getvalue())

    def test_agy_jpeg_scaled_by_still_passes(self):
        source, asset = self.folder / "hero.agy.jpg", self.folder / "asset.png"
        arguments = self.arguments(sprite(), "character")  # writes the contract
        self.contract["pixelArt"] = False  # still.py scales, which smooths the edges
        self.contract["kinds"]["character"]["heightUnits"] = 1  # 16 pixels, under the size
        (self.folder / "contract.json").write_text(json.dumps(self.contract), encoding="utf-8")
        command = [sys.executable, str(STILL), str(source), str(asset), arguments[0], "--kind", "character"]

        # A background that cannot be cut out would pass the check as part of the sprite.
        Image.new("RGB", (1024, 1024), "white").save(source)
        asset.unlink()
        result = run_script(STILL, source, asset, arguments[0], "--kind", "character")
        self.assertEqual((result.returncode, asset.exists()), (1, False), result.stdout + result.stderr)

        image = Image.new("RGB", (1024, 1024), "#ff00ff")
        ImageDraw.Draw(image).rectangle((262, 100, 761, 899), fill=LIGHT, outline=INK, width=60)
        image.save(source)
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = checker.main(arguments)
        self.assertEqual(code, 0, output.getvalue())  # "size" included: 16x24
        with Image.open(asset) as scaled:
            _, top, _, bottom = checker.opaque_box(checker.opaque_pixels(scaled.convert("RGBA")))
        self.assertEqual(bottom - top, 16)

    def test_size(self):
        self.assert_verdict(sprite(), "size", "ok")
        self.assert_verdict(sprite(size=(16, 25), box=(4, 5, 11, 24)), "size", "fail")

    def test_alpha_only_for_pixel_art(self):
        image = sprite()
        self.assert_verdict(image, "alpha", "ok")
        image.putpixel((7, 10), (255, 240, 224, 200))
        self.assert_verdict(image, "alpha", "fail")
        self.contract["pixelArt"] = False
        self.assertNotIn("alpha", self.check(image)[1])

    def test_anchor_bottom_centre(self):
        # One pixel above the bottom edge is still on it; two are not.
        self.assert_verdict(sprite(box=(4, 4, 11, 22)), "anchor", "ok")
        self.assert_verdict(sprite(box=(4, 4, 11, 21)), "anchor", "fail")
        self.assert_verdict(sprite(box=(1, 4, 8, 23)), "anchor", "fail")

    def test_anchor_centre(self):
        self.assert_verdict(sprite((16, 16), (3, 3, 12, 12)), "anchor", "ok", "icon")
        self.assert_verdict(sprite((16, 16), (3, 6, 12, 15)), "anchor", "fail", "icon")

    def test_margin_only_for_bottom_centre(self):
        self.assert_verdict(sprite(), "margin", "ok")
        for box in ((0, 4, 15, 23), (4, 0, 11, 23)):
            with self.subTest(box=box):
                self.assert_verdict(sprite(box=box), "margin", "fail")
        self.assertNotIn("margin", self.check(sprite((16, 16), (0, 0, 15, 15)), "icon")[1])

    def test_contrast_follows_the_edge_hue_included_not_the_mean_brightness(self):
        # Issue #447: an 8x14 figure standing on a mid green. Dark and light halves, or a red of
        # the ground's brightness, stand out; a flat figure a little lighter than the green does not.
        (self.folder / "palette.json").write_text('{"ground": "#6e8c46"}', encoding="utf-8")
        self.contract.update(ground="ground", outline=None,
                             kinds={"character": {"size": [16, 16], "anchor": "bottom-centre"}})
        cases = (("two-tone", "#141414", "#f0f0f0", "ok"), ("red", "#c83c3c", "#c83c3c", "ok"),
                 ("near-ground", "#96af69", "#96af69", "fail"))
        for name, left, right, verdict in cases:
            with self.subTest(name):
                image = sprite((16, 16), (4, 2, 7, 15), left, left)
                ImageDraw.Draw(image).rectangle((8, 2, 11, 15), fill=right)
                detail = self.assert_verdict(image, "contrast", verdict)
                self.assertRegex(detail, r"^\d+\.\d delta E between its edge and the ground "
                                         rf"\(at least {checker.MIN_CONTRAST}\)$")

    def test_ground_option_replaces_the_contract_ground(self):
        # A grass-coloured sprite (outline failing too) fails contrast on the contract's grass, passes it on ink; an unknown name is a usage error.
        arguments = self.arguments(sprite(fill=GRASS, outline=GRASS), "character")
        for extra, code, contrast in (([], 1, "fail contrast"), (["--ground", "ink"], 1, "ok contrast"),
                                      (["--ground", "pink"], 2, "")):
            with self.subTest(extra=extra):
                output = io.StringIO()
                with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                    self.assertEqual(checker.main(arguments + extra), code, output.getvalue())
                self.assertIn(contrast, output.getvalue())

    def test_palette_share_is_reported_and_never_fails(self):
        image = sprite(fill=GRASS)
        self.assertEqual(self.assert_verdict(image, "palette share", "ok").split()[0], "100.0%")
        image = sprite(fill="#ff00ff", outline="#ff00ff")
        self.assertEqual(self.assert_verdict(image, "palette share", "ok").split()[0], "0.0%")

    def test_outline(self):
        self.assertIn("100.0%", self.assert_verdict(sprite(), "outline", "ok"))
        self.assertIn("0.0%", self.assert_verdict(sprite(outline=LIGHT), "outline", "fail"))
        self.assertIn("1 pixel wide", self.assert_verdict(sprite(), "outline", "ok"))
        # The width: a 1-pixel border where the contract asks for 3 fails, a 3-pixel one passes.
        self.contract["outline"] = {"colour": "ink", "width": 3}
        detail = self.assert_verdict(sprite(), "outline", "fail")
        self.assertIn("1 pixel wide, the contract asks for 3", detail)
        thick = Image.new("RGBA", (24, 24))
        ImageDraw.Draw(thick).rectangle((6, 3, 17, 23), fill=LIGHT, outline=INK, width=3)
        self.assertIn("3 pixels wide", self.assert_verdict(thick, "outline", "ok"))
        self.contract["outline"] = {"colour": "ink", "width": 0}
        self.assertNotIn("wide", self.assert_verdict(sprite(), "outline", "ok"))
        self.contract["outline"] = {"colour": None, "width": 0}
        self.assertNotIn("outline", self.check(sprite(outline=LIGHT))[1])

    def test_ground_tile_skips_contrast_outline_and_margin_but_must_be_opaque(self):
        self.contract["kinds"]["tile"] = {"size": [16, 16], "anchor": "centre", "groundTile": True}
        grass = Image.new("RGBA", (16, 16), GRASS)  # 1:1 with the ground, no outline
        code, results = self.check(grass, "tile")
        self.assertEqual(code, 0, results)
        for name in ("margin", "contrast", "outline"):
            self.assertIn("does not apply", results[name][1])
        # The same pixels as a character kind still fail contrast.
        self.assert_verdict(sprite(fill=GRASS, outline=GRASS), "contrast", "fail")
        holed = grass.copy()
        holed.putpixel((3, 3), (90, 143, 60, 254))
        self.assert_verdict(holed, "opaque", "fail", "tile")
        self.assert_verdict(Image.new("RGBA", (16, 15), GRASS), "size", "fail", "tile")

    def test_joins_skip_margin_on_those_edges_only_and_say_so(self):
        character = self.contract["kinds"]["character"]
        wall = sprite((16, 24), (0, 4, 15, 23))  # reaches the left and right edges
        self.assert_verdict(wall, "margin", "fail")
        character["joins"] = ["left", "right"]
        self.assertIn("left, right joined: skipped", self.assert_verdict(wall, "margin", "ok"))
        touching_top = sprite((16, 24), (0, 0, 15, 23))
        self.assertIn("top edge", self.assert_verdict(touching_top, "margin", "fail"))

    def test_kind_ground_replaces_the_contract_ground_for_contrast(self):
        character = self.contract["kinds"]["character"]
        on_grass = sprite(fill=GRASS, outline=GRASS)
        self.assert_verdict(on_grass, "contrast", "fail")  # the contract's ground is the grass
        character["ground"] = "ink"  # a colour of the fixture palette, far from the grass
        self.assertIn("its ground ink", self.assert_verdict(on_grass, "contrast", "ok"))
        arguments = self.arguments(on_grass, "character") + ["--ground", "grass"]
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(checker.main(arguments), 1)
        self.assertIn("fail contrast", output.getvalue())  # --ground wins over the kind's

    def test_undecided_fields_skip_only_the_checks_that_need_them(self):
        character = self.contract["kinds"]["character"]
        cases = [  # (where, field, checks it skips, its name)
            (character, "size", {"size"}, "kinds.character.size"),
            (character, "anchor", {"anchor", "margin"}, "kinds.character.anchor"),
            (character, "groundTile", {"opaque", "margin", "contrast", "outline"},
             "kinds.character.groundTile"),
            (self.contract, "pixelArt", {"alpha"}, "pixelArt"),
            (self.contract, "ground", {"contrast"}, "ground"),
            (self.contract, "outline", {"outline"}, "outline"),
        ]
        bad = sprite((20, 24), (0, 0, 12, 20), GRASS, GRASS)  # fails every check that can fail
        bad.putpixel((5, 5), (90, 143, 60, 200))
        failing = {"size", "alpha", "anchor", "margin", "contrast", "outline"}
        self.assertEqual({name for name, (verdict, _) in self.check(bad)[1].items()
                          if verdict == "fail"}, failing)
        for target, field, skipped, name in cases:
            with self.subTest(field=name):
                before = dict(target)
                target[field] = None
                code, results = self.check(bad)
                self.assertEqual(code, 1, results)
                self.assertEqual({check: detail for check, (verdict, detail) in results.items()
                                  if verdict == "skip"},
                                 dict.fromkeys(skipped, f"{name} is undecided"))
                self.assertEqual({check for check, (verdict, _) in results.items()
                                  if verdict == "fail"}, failing - skipped)
                self.assertEqual(self.check(sprite())[0], 0)  # a skip is no failure
                target.clear()
                target.update(before)
        # An empty image fails even with nothing decided.
        self.contract.update(dict.fromkeys(("view", "pixelArt", "unit", "ground", "outline")))
        character.update(dict.fromkeys(("size", "anchor", "groundTile")))
        self.assert_verdict(Image.new("RGBA", (16, 24)), "anchor", "fail")
        # On an animation sheet, a skipped check is one line, not one per frame.
        sheet = Image.new("RGBA", (32, 24))
        sheet.paste(sprite(), (0, 0))
        sheet.paste(sprite(), (16, 0))
        arguments = self.arguments(sheet, "character")
        (self.folder / "asset.json").write_text(json.dumps(
            {"frames": 2, "frameWidth": 16, "frameHeight": 24}), encoding="utf-8")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(checker.main(arguments), 0)
        self.assertEqual(output.getvalue().count("skip size: "), 1, output.getvalue())

    def test_empty_asset_fails_without_crashing(self):
        self.assert_verdict(Image.new("RGBA", (16, 24)), "anchor", "fail")


if __name__ == "__main__":
    unittest.main()
