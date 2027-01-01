"""The way of the walk, the meter, the guard and the charts, without Blender. Run: python3 -m unittest"""
import json
import math
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from office import tour
from office.sizes import glass_wall, layout, openings
from tools import charts, guard, meter

L = layout()


class TheWalk(unittest.TestCase):
    def test_it_goes_through_the_right_doors_only(self):
        doors = {d["name"]: d["box"] for d in openings(L)}
        doors["glass wall"] = (glass_wall(L)["opening"][0], glass_wall(L)["leaf"][0], glass_wall(L)["opening"][2], glass_wall(L)["leaf"][1])
        order = []
        for f in range(tour.FRAMES + 1):
            x, y, _, _ = tour.at(f / tour.FPS)
            for name, (x0, y0, x1, y1) in doors.items():
                if x0 <= x <= x1 and y0 <= y <= y1 and order[-1:] != [name]:
                    order.append(name)
        self.assertEqual(order, ["glass wall", "small office", "glass wall", "office for three", "meeting room"])

    def test_the_glass_door_is_open_when_we_come(self):
        first = next(f for f in range(tour.FRAMES) if tour.at(f / tour.FPS)[0] < glass_wall(L)["opening"][2] + 30)
        self.assertEqual(tour.glass_door(0), 0)
        self.assertEqual(tour.glass_door(first / tour.FPS), 1)

    def test_it_ends_calmly(self):
        a, b = tour.at(tour.SECONDS - 1), tour.at(tour.SECONDS)
        self.assertLess(math.dist(a[:2], b[:2]), 1)
        self.assertLess(abs(a[2] - b[2]), 1)


def count(file):
    """How many lines a file has."""
    if not os.path.exists(file):
        return 0
    with open(file) as f:
        return len(f.readlines())


class TheMeter(unittest.TestCase):
    def test_the_last_picture(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(meter.last_picture(folder), (None, None, None))
            with open(os.path.join(folder, "pictures.csv"), "w") as f:
                f.write("finished,picture,seconds,waited\n")
            self.assertEqual(meter.last_picture(folder), (None, None, None))          # only the names of the columns
            with open(os.path.join(folder, "pictures.csv"), "a") as f:
                f.writelines(f"2026-01-01T00:00:00,{k},{k / 10},{k}\n" for k in range(100))
            self.assertEqual(meter.last_picture(folder), (99, 9.9, 99))

    @unittest.skipUnless(sys.platform == "darwin", "reads the sensors of a Mac")
    def test_it_stops_when_it_runs_behind_a_script(self):
        with tempfile.TemporaryDirectory() as folder:
            out = os.path.join(folder, "m.csv")
            for sign in (signal.SIGINT, signal.SIGTERM):
                run = subprocess.Popen([sys.executable, meter.__file__, out, "--every", "0.2"],
                                       preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_IGN))
                try:
                    before, end = count(out), time.time() + 60          # it has the lowest priority, so a busy computer lets it wait
                    while count(out) < before + 3 and time.time() < end:
                        time.sleep(0.1)
                    run.send_signal(sign)
                    self.assertEqual(run.wait(60), 0)
                finally:
                    run.kill()
            with open(out) as f:
                lines = f.read().splitlines()
            self.assertGreater(len(lines), 3)
            self.assertEqual(lines.count(",".join(meter.COLUMNS)), 1)                 # it goes on below the old lines


class TheGuard(unittest.TestCase):
    COOL = {"chip": 60, "battery": 35, "disk": 40}

    def test_it_waits_at_the_limits_and_goes_on_when_it_is_cool(self):
        for name, top, still, cool in (("chip", 88, 79, 78), ("battery", 41, 40.5, 40), ("disk", 60, 57, 56)):
            limits = guard.Limits()
            waits = lambda c: bool(limits.look({**self.COOL, name: c}, 0))
            self.assertEqual([waits(c) for c in (top - 0.1, top, still, cool, still)], [False, True, True, False, False], name)

    def test_it_waits_when_it_cannot_see(self):
        limits, blind = guard.Limits(), {**self.COOL, "disk": None}
        self.assertEqual([bool(limits.look(h, t)) for h, t in ((self.COOL, 0), (blind, 1), (blind, 31), (self.COOL, 32))],
                         [False, False, True, False])

    def test_the_work_stands_still_and_goes_on(self):
        with tempfile.TemporaryDirectory() as folder:
            out = os.path.join(folder, "n")
            work = guard.Work(folder, [sys.executable, "-c", f"import time\nwhile 1:\n open({out!r}, 'a').write('x\\n'); time.sleep(0.02)"])
            try:
                def grows():
                    a = count(out)
                    time.sleep(0.5)
                    return count(out) > a
                end = time.time() + 30
                while not count(out) and time.time() < end:
                    time.sleep(0.05)
                self.assertTrue(grows())
                work.hold({"chip": 90})
                time.sleep(0.2)
                self.assertFalse(grows())
                work.go()
                self.assertTrue(grows())
                with open(os.path.join(folder, "waited")) as f:
                    self.assertGreater(float(f.read()), 0.5)
                work.hold({"chip": 90})
            finally:
                work.end()
            self.assertIsNotNone(work.run.poll())                    # it can be stopped while it stands still

    def test_a_cut_picture_does_not_count(self):
        with tempfile.TemporaryDirectory() as folder:
            whole = b"\x89PNG" + b"0" * 20 + b"IEND\xaeB`\x82"
            for n, data in enumerate((whole, whole[:-9], b"")):
                with open(os.path.join(folder, f"{n:05d}.png"), "wb") as f:
                    f.write(data)
            self.assertEqual([tour.finished(folder, n) for n in range(4)], [True, False, False, False])
        self.assertEqual(tour.numbers("3,570-572"), [3, 570, 571, 572])
        self.assertEqual(len(tour.numbers()), tour.FRAMES)


class TheCharts(unittest.TestCase):
    def test_the_page_shows_what_was_measured(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            heat = lambda minute, chip: f"2026-01-01T00:{minute:02d}:00,50,{chip},30,40,heavy,10,99,1,0,30,0\n"
            (folder / "meter.csv").write_text(",".join(meter.COLUMNS) + "\n" + heat(1, 60) + heat(2, 71.5) + heat(9, 62))
            (folder / "pictures.csv").write_text("finished,picture,seconds,waited\n2026-01-01T00:01:30,0,30,0\n2026-01-01T00:09:30,1,50,0\n")
            (folder / "battery.csv").write_text("from,to\n2026-01-01T00:02:00,2026-01-01T00:05:00\n")
            html = charts.page(folder)
            self.assertNotIn("{{", html)
            data = json.loads(html.split("const D=")[1].split(";\n")[0])
            self.assertEqual([p and p["chip"] for p in data["points"]], [60, 71.5, None, 62])       # a gap stays a gap
            self.assertEqual((data["worst"]["n"], data["worst"]["s"], data["hours"][0]["count"]), (1, 50, 2))
            self.assertIn("72 °C", html)
            self.assertEqual(data["battery"], [[1, 4]])


if __name__ == "__main__":
    unittest.main()
