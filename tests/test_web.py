"""The page tells the same as the code: how many pieces there are and where they stand. python3 -m unittest"""
import json
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from office import sizes, tour

ROOT = Path(__file__).resolve().parent.parent
L = sizes.layout()
KIND = {"fig": "tall plant", "snake": "low plant"}
sys.path.insert(0, str(ROOT / "tools"))
import media                                                                            # noqa: E402


class Pieces(unittest.TestCase):
    listed = json.loads((ROOT / "site/src/pieces.json").read_text())

    def test_every_piece_has_its_places(self):
        rooms = sizes.rooms(L)
        stand = Counter(q.piece for q in rooms)
        for piece in self.listed:
            kind = KIND.get(piece["id"], piece["id"].replace("-", " "))
            with self.subTest(kind):
                self.assertEqual(len(piece["places"]), piece["count"] - piece["spare"])
                if kind in stand:
                    self.assertEqual(sorted((round(q.x / 100, 3), round(q.y / 100, 3), q.faces) for q in rooms if q.piece == kind),
                                     sorted((q["at"][0], q["at"][2], q["faces"]) for q in piece["places"]))
        self.assertLessEqual(set(stand), {KIND.get(q["id"], q["id"].replace("-", " ")) for q in self.listed})

    def test_every_piece_has_its_file(self):
        shots = json.loads((ROOT / "site/src/shots.json").read_text())
        for piece in self.listed:
            there = (ROOT / "site/public/model" / (piece["id"] + ".glb")).exists()
            self.assertEqual(there, not piece["outside"], piece["id"])                   # the signs stay outside the repository
            self.assertEqual(piece["outside"], piece["id"].startswith("sign"))
            self.assertIn(piece["id"], shots)


class Media(unittest.TestCase):
    def test_a_walk_with_a_missing_picture_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            for k in range(tour.FRAMES):
                (Path(folder) / f"{k:05d}.jpg").touch()
            self.assertEqual(len(media.frames(folder)), tour.FRAMES)
            (Path(folder) / "00700.jpg").unlink()
            with self.assertRaises(SystemExit):
                media.frames(folder)

    def test_nothing_goes_into_the_repository(self):
        done = subprocess.run([sys.executable, ROOT / "tools/media.py", ROOT / "site/public/media"], capture_output=True, text=True)
        self.assertNotEqual(done.returncode, 0)
        self.assertFalse((ROOT / "site/public/media").exists())


if __name__ == "__main__":
    unittest.main()
