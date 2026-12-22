import hashlib
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from tests.script_runner import run_script

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "processes" / "agy-sprite" / "scripts" / "pose.py"
RIGHT_LEG, LEFT_LEG = (0, 0, 255), (255, 165, 0)  # blue, orange
BLACK = (0, 0, 0)


def rows_and_columns(image, colours, left, right):
    """(x, y) of every pixel of these colours between the columns left and right."""
    pixels = image.load()
    return [(x, y) for x in range(left, right) for y in range(image.height) if pixels[x, y] in colours]


def run_pose(path, *options, heads=6, frames=4, real=False):
    return run_script(SCRIPT, path, "--size", "800", "400",
                      "--frames", frames, "--heads", heads, *options, real=real)


class TestAgyPose(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.default = Path(folder.name) / "default.png"
        run_pose(cls.default, real=True).check_returncode()
        with Image.open(cls.default) as image:
            cls.guide = image.convert("RGB")

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def draw(self, name, *options, heads=6):
        result = run_pose(self.folder / name, *options, heads=heads)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return self.folder / name

    def test_one_walking_figure_per_cell_on_a_shared_baseline(self):
        image = self.guide
        self.assertEqual(image.size, (800, 400))
        baselines, widths, leading = set(), [], []
        for cell in range(4):
            left, right = cell * 200, (cell + 1) * 200
            legs = rows_and_columns(image, (RIGHT_LEG, LEFT_LEG), left, right)
            colours = {image.getpixel(point) for point in legs}
            self.assertEqual(colours, {RIGHT_LEG, LEFT_LEG})
            self.assertTrue(rows_and_columns(image, (BLACK,), left, right))  # head and torso
            ground = max(y for _, y in legs)
            baselines.add(ground)
            feet = [(x, y) for x, y in legs if y > ground - 5]
            widths.append(max(x for x, _ in feet) - min(x for x, _ in feet))
            leading.append(image.getpixel(max(feet)))
        self.assertEqual(len(baselines), 1)
        # Contact, passing, contact, passing, with the other leg in front at the second contact.
        self.assertGreater(min(widths[0::2]), max(widths[1::2]))
        self.assertEqual(leading[0::2], [RIGHT_LEG, LEFT_LEG])
        line = baselines.pop() + 1
        self.assertEqual(len({image.getpixel((x, line)) for x in range(800)}), 1)
        self.assertNotEqual(image.getpixel((0, line)), image.getpixel((0, 0)))

    def test_height_in_heads_changes_the_proportions(self):
        def legs_part(heads):
            with Image.open(self.draw("{}.png".format(heads), heads=heads)) as image:
                image = image.convert("RGB")
            legs = [y for _, y in rows_and_columns(image, (RIGHT_LEG, LEFT_LEG), 0, 200)]
            top = min(y for _, y in rows_and_columns(image, (BLACK,), 0, 200))
            return (max(legs) - min(legs)) / (max(legs) - top)

        self.assertGreater(legs_part(7), legs_part(2) + 0.1)

    def test_default_guide_keeps_its_pixels(self):
        pixels = hashlib.sha256(self.guide.tobytes()).hexdigest()
        self.assertEqual(pixels, "dc4d3b8b3217190689c81200742f02e333aeebd79b644ec57599e58e89e7b486")
        self.assertEqual(self.guide.size, (800, 400))

    def test_arms_swing_opposite_to_the_legs_in_the_side_view(self):
        with Image.open(self.draw("arms.png", "--arms")) as image:
            arms = image.convert("RGB")
        plain = self.guide.load()
        pixels = arms.load()
        for cell in (0, 2):
            added = [(x, y) for x in range(cell * 200, (cell + 1) * 200) for y in range(400)
                     if pixels[x, y] != plain[x, y] and pixels[x, y] in (RIGHT_LEG, LEFT_LEG)]
            hands = {colour: max((y, x) for x, y in added if pixels[x, y] == colour)[1]
                     for colour in (RIGHT_LEG, LEFT_LEG)}
            # The hand of the leading leg's side is behind the other one.
            leading, other = (RIGHT_LEG, LEFT_LEG) if cell == 0 else (LEFT_LEG, RIGHT_LEG)
            self.assertLess(hands[leading], hands[other])
        for cell in (1, 3):  # passing: the arms hang along the torso without hiding it
            spine = cell * 200 + 100
            before = sum(plain[spine, y] == BLACK for y in range(400))
            self.assertGreater(sum(pixels[spine, y] == BLACK for y in range(400)), before / 2)

    def test_folder_of_the_guide_is_created(self):
        guide = self.draw(Path("guides", "walk", "guide.png"))
        self.assertTrue(guide.is_file())

    def test_guide_that_cannot_be_written_gives_one_line(self):
        (self.folder / "taken").write_text("a file, not a folder", encoding="utf-8")
        result = run_pose(self.folder / "taken" / "guide.png")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertEqual(len(result.stderr.splitlines()), 1, result.stderr)
        self.assertIn("guide.png: cannot write", result.stderr)
        # A name without extension is no error: the guide is a PNG whatever its name is.
        with Image.open(self.draw("guide")) as image:
            self.assertEqual(image.format, "PNG")

    def test_skill_gives_the_guide_to_agy_for_layout_and_poses_only(self):
        skill = (ROOT / "processes/agy-sprite/sheet.md").read_text(encoding="utf-8")
        self.assertIn("scripts/pose.py", skill)
        prompt = " ".join(skill.split("```text\nPose guide")[1].split("```")[0].split())
        self.assertIn("Copy its layout and poses only", prompt)
        self.assertIn("Draw nothing of the guide", prompt)


if __name__ == "__main__":
    unittest.main()
