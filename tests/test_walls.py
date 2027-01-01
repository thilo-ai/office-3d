"""The sizes on the wall drawings of the PDF, without Blender. Run: python3 -m unittest"""
import re
import unittest

from office import pdf
from office.sizes import CEILING
from office.walls import TAPED, WALLS


class TheWalls(unittest.TestCase):
    def test_everything_is_on_its_wall(self):
        for w in WALLS:
            for t in w.things:
                self.assertGreaterEqual(t.a, w.span[0], (w.name, t.name))
                self.assertLessEqual(t.b, w.span[1], (w.name, t.name))
                self.assertLessEqual(t.high, CEILING)

    def test_every_line_of_sizes_adds_up(self):
        for w in WALLS:
            for row in ("low", "high"):
                marks, sure = pdf.widths(w, row)
                self.assertEqual((marks[0], marks[-1]), (0, w.span[1] - w.span[0]), w.name)
                self.assertEqual(marks, sorted(marks), w.name)
                self.assertEqual(len(sure), len(marks) - 1)

    def test_every_wall_is_on_one_page(self):
        rooms = [r for _, names in pdf.WALL_PAGES for r in names]
        self.assertEqual({w.name.split(": ")[0] for w in WALLS}, set(rooms))
        self.assertEqual(len(rooms), len(set(rooms)))

    def test_the_tape_is_never_far_from_the_model(self):
        for (name, a, b), tape in TAPED.items():
            self.assertIn(name, {w.name for w in WALLS})
            self.assertLessEqual(abs(b - a - tape), 2)

    def test_the_plan_for_the_pdf_has_no_word_about_the_first_plan(self):
        page = pdf.plan_page()
        self.assertFalse(re.search(r">(was|drawn) |, was", page))
        for size in ("478", "388", "(811)", "(165)"):
            self.assertIn(f">{size}<", page)


if __name__ == "__main__":
    unittest.main()
