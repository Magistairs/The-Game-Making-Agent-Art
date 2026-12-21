"""Join repaint: masked guide from placed pieces, then the repainted zones cut back."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

SCRIPTS = Path(__file__).resolve().parents[1] / "processes" / "agy-sprite" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from join_repaint import cut, guide

SPEC = {"size": [8, 6], "ground": "ground.png",
        "pieces": [{"image": "wall.png", "position": [2, 1], "output": "wall.joined.png"}],
        "zones": [{"kind": "foot", "box": [0, 4, 8, 1]}]}


class JoinRepaint(unittest.TestCase):
    def test_guide_masks_the_zones_and_cut_returns_pieces_at_their_size(self):
        with tempfile.TemporaryDirectory() as temporary:
            old = Path.cwd()
            try:
                os.chdir(temporary)
                Image.new("RGBA", (2, 2), "green").save("ground.png")
                wall = Image.new("RGBA", (3, 4), "grey")
                wall.putpixel((0, 0), (0, 0, 0, 0))
                wall.save("wall.png")
                image, prompt = guide(SPEC)
                self.assertEqual(image.getpixel((0, 0)), (0, 128, 0, 255))
                self.assertEqual(image.getpixel((3, 2)), (128, 128, 128, 255))
                self.assertEqual(image.getpixel((3, 4)), (255, 0, 255, 255))
                self.assertIn("ground tile's own texture", prompt)
                self.assertIn("no shadow, no outline and no grass band", prompt)
                result = Image.new("RGBA", (8, 6), "blue")
                (path, piece), = cut(SPEC, result)
                self.assertEqual(path.name, "wall.joined.png")
                self.assertEqual(piece.size, (3, 4))
                self.assertEqual(piece.getpixel((0, 3)), (0, 0, 255, 255))  # inside the zone
                self.assertEqual(piece.getpixel((1, 1)), (128, 128, 128, 255))  # outside
                self.assertEqual(piece.getpixel((0, 0)), (0, 0, 0, 0))  # alpha kept
                with self.assertRaises(ValueError):
                    cut(SPEC, Image.new("RGBA", (16, 12)))
            finally:
                os.chdir(old)


if __name__ == "__main__":
    unittest.main()
