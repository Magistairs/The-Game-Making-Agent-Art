"""The art guide (skills/art/) agrees with the declarations and reads without tgma."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUIDES = ROOT / "skills" / "art"


def paragraphs(path):
    """The list items and paragraphs of a guide, each on one line."""
    text = path.read_text(encoding="utf-8")
    return [" ".join(block.split()) for block in text.replace("\n- ", "\n\n- ").split("\n\n")]


class TestArtGuides(unittest.TestCase):
    def test_image_generation_is_not_only_a_human_step(self):
        # Some processes generate images with a backend and are declared unattended.
        declarations = [json.loads(path.read_text(encoding="utf-8"))
                        for path in (ROOT / "processes").glob("*/process.json")]
        self.assertTrue([one["id"] for one in declarations
                         if one["backend"] != "none" and one["mode"] == "unattended"])
        direction = " ".join((GUIDES / "art-direction.md").read_text(encoding="utf-8").split())
        self.assertIn("image generation is a human step or a process the user chose", direction)

    def test_a_tgma_configuration_key_is_never_named_alone(self):
        named = [(path.name, item) for path in sorted(GUIDES.glob("*.md"))
                 for item in paragraphs(path) if "`toolchain." in item]
        self.assertTrue(named)
        for name, item in named:
            self.assertIn("in a tgma project", item, name)


if __name__ == "__main__":
    unittest.main()
