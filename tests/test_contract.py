import copy
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.script_runner import run_script

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "processes" / "setup" / "scripts" / "contract.py"
FIXTURE = ROOT / "tests" / "fixtures" / "contract"


class TestContract(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        shutil.copy(FIXTURE / "palette.json", self.folder)
        self.valid = json.loads((FIXTURE / "contract.json").read_text(encoding="utf-8"))

    def run_text(self, text, real=False):
        path = self.folder / "contract.json"
        path.write_text(text, encoding="utf-8")
        return run_script(SCRIPT, path, real=real)

    def assert_problems(self, result, *fields):
        """One line per problem, each starting with the name of its field."""
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stderr, "")
        lines = result.stdout.splitlines()
        self.assertEqual([line.split(": ")[0] for line in lines], list(fields), result.stdout)

    def test_valid_contract_prints_one_line_per_kind(self):
        result = run_script(SCRIPT, FIXTURE / "contract.json", real=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual([line.split(": ")[0] for line in result.stdout.splitlines()],
                         ["character", "building", "icon"])
        # No outline, and a kind name the output encoding lacks (a Windows pipe).
        self.valid["outline"] = {"colour": None, "width": 0}
        self.valid["kinds"] = {"木": self.valid["kinds"]["icon"]}
        with mock.patch.dict(os.environ, {"PYTHONIOENCODING": "cp1252"}):
            result = self.run_text(json.dumps(self.valid), real=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.split(": ")[0], "\\u6728")

    def test_null_fields_are_undecided_and_listed_after_the_kinds(self):
        # A null outline colour is a decision: no outline all round.
        self.valid["outline"] = {"colour": None, "width": 0}
        decided = self.run_text(json.dumps(self.valid)).stdout
        self.assertNotIn("undecided", decided)
        for name in ("view", "pixelArt", "unit", "ground", "outline"):
            self.valid[name] = None
        self.valid["kinds"]["building"].update(
            dict.fromkeys(("size", "anchor", "heightUnits", "groundTile")))
        result = self.run_text(json.dumps(self.valid))
        self.assertEqual((result.returncode, result.stderr), (0, ""), result.stdout)
        lines = decided.splitlines()
        self.assertEqual(result.stdout.splitlines(), [
            lines[0], "building: size undecided, anchor undecided", lines[2],
            "undecided: view", "undecided: pixelArt", "undecided: unit", "undecided: ground",
            "undecided: outline", "undecided: kinds.building.size", "undecided: kinds.building.anchor",
            "undecided: kinds.building.heightUnits", "undecided: kinds.building.groundTile"])
        # A ground tile whose size or unit is undecided is valid.
        self.valid["kinds"]["building"]["groundTile"] = True
        self.assertEqual(self.run_text(json.dumps(self.valid)).returncode, 0)
        # The palette and the kinds are always needed, and the two fields of a decided outline.
        self.valid.update(palette=None, kinds=None, outline={"colour": None, "width": None})
        self.assert_problems(self.run_text(json.dumps(self.valid)), "palette", "outline.width", "kinds")

    def test_every_field_but_height_units_is_required(self):
        places = [((), name) for name in self.valid]
        places += [(("outline",), name) for name in ("colour", "width")]
        places += [(("kinds", "icon"), name) for name in ("size", "anchor")]
        for parents, name in places:
            field = ".".join((*parents, name))
            with self.subTest(field=field):
                contract = copy.deepcopy(self.valid)
                target = contract
                for parent in parents:
                    target = target[parent]
                del target[name]
                self.assert_problems(self.run_text(json.dumps(contract)), field)

    def test_each_wrong_value_names_its_field(self):
        icon = ("kinds", "icon")
        cases = [
            (("view",), "isometric"),
            ((*icon, "anchor"), "top-left"),
            ((*icon, "size"), [16]),
            ((*icon, "size"), [16, 0]),
            ((*icon, "size"), [16, 1.5]),
            ((*icon, "size"), [True, 16]),
            (("ground",), "sand"),
            (("outline", "colour"), "sand"),
            (("outline", "width"), -1),
            (("pixelArt",), "yes"),
            (("unit",), 0),
            ((*icon, "heightUnits"), 0),
            (("palette",), "absent.json"),
            (("palette",), str(FIXTURE / "palette.json")),
        ]
        for keys, value in cases:
            field = ".".join(keys)
            with self.subTest(field=field, value=value):
                contract = copy.deepcopy(self.valid)
                target = contract
                for key in keys[:-1]:
                    target = target[key]
                target[keys[-1]] = value
                self.assert_problems(self.run_text(json.dumps(contract)), field)

    def test_ground_tile_field(self):
        icon = self.valid["kinds"]["icon"]  # 16x16 with unit 16
        for value in (True, False):
            icon["groundTile"] = value
            result = self.run_text(json.dumps(self.valid))
            self.assertEqual(result.returncode, 0, result.stdout)
        icon["groundTile"] = "yes"
        self.assert_problems(self.run_text(json.dumps(self.valid)), "kinds.icon.groundTile")
        icon["groundTile"] = True
        self.valid["kinds"]["character"]["groundTile"] = True  # 16x24
        self.assert_problems(self.run_text(json.dumps(self.valid)), "kinds.character.size")

    def test_joins_and_kind_ground_fields(self):
        character = self.valid["kinds"]["character"]
        character.update(joins=["left", "right", "top"], ground="grass")
        result = self.run_text(json.dumps(self.valid))
        self.assertEqual(result.returncode, 0, result.stdout)
        for value in (["bottom"], ["left", "left"], "left"):
            character["joins"] = value
            self.assert_problems(self.run_text(json.dumps(self.valid)), "kinds.character.joins")
        character["joins"] = []
        character["ground"] = "sand"
        self.assert_problems(self.run_text(json.dumps(self.valid), real=True),
                             "kinds.character.ground")

    def test_several_problems_give_one_line_each(self):
        self.valid["view"] = "isometric"
        self.valid["ground"] = "sand"
        self.assert_problems(self.run_text(json.dumps(self.valid), real=True), "view", "ground")

    def test_unknown_field_is_an_error(self):
        self.valid["grond"] = "grass"
        self.valid["kinds"]["icon"]["heightUnit"] = 1
        self.assert_problems(self.run_text(json.dumps(self.valid)), "grond", "kinds.icon.heightUnit")

    def test_palette_not_in_the_setup_form_is_an_error(self):
        for text in ("{not json", '["#112233"]', '{"grass": "green"}'):
            with self.subTest(palette=text):
                (self.folder / "palette.json").write_text(text, encoding="utf-8")
                self.assert_problems(self.run_text(json.dumps(self.valid)), "palette")

    def test_invalid_json_is_one_line(self):
        for text in ("{not json", "[]"):
            with self.subTest(text=text):
                result = self.run_text(text)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertEqual(result.stderr, "")
                self.assertEqual(len(result.stdout.splitlines()), 1, result.stdout)
                self.assertIn("contract.json", result.stdout)


if __name__ == "__main__":
    unittest.main()
