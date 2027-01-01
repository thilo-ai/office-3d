"""Compares the wall drawings of the PDF with the finished model: is everything where its sizes say?

/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tests/check_walls.py
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from office import rooms, show                                                          # noqa: E402
from office.sizes import AHEAD, PICTURE_FRAME                                           # noqa: E402
from office.walls import L, WALLS                                                       # noqa: E402

parts, bad, seen = show.make(filled=True), 0, 0
for ob, closed, _ in parts["doors"]:
    ob.rotation_euler.z = closed
bpy.context.view_layer.update()


def points(objects):
    return [ob.matrix_world @ v.co * 100 for ob in objects if ob.type == "MESH" for v in ob.data.vertices]


def box(objects, level):
    q = points(objects)
    along = [v.x if level else -v.y for v in q]
    return min(along), max(along), min(v.z for v in q), max(v.z for v in q)


groups = {"picture " + name: [obs] for name, obs in parts["pictures"].items()}
groups |= {"sign " + name: [[ob for group in sign.values() for ob in group]] for name, sign in parts["signs"].items()}
groups["Radiator"], groups["Air conditioner"] = [[ob] for ob in parts["heating"]], [[ob] for ob in parts["cooling"]]
groups["Oak slats"] = [[ob for group in parts["slats"].values() for ob in group]]
groups["Sliding door"], groups["Fridge-freezer"] = [parts["glass wall"]["door"]], [parts["kitchen"]["fridge"]]
for w in WALLS:
    dx, dy = AHEAD[w.looks]
    level = bool(dy)
    for t in w.things:
        key = t.objects[0] if t.objects else t.name
        if key in groups:
            sets = groups[key]
        else:                                                    # furniture on this wall; plants by their pot, desks by their top
            here = [q for q in parts["rooms"] if q.place.piece == key and abs((q.place.x if level else q.place.y) - (t.a + t.b) / 2) < 1
                    and abs(w.at - (q.place.y if level else q.place.x)) < w.reach + 1]
            sets = [[ob for part in q.parts for ob in rooms.family(part)] for q in here]
            if key == "desk 140":
                sets = [[ob for ob in s if ob.name.startswith("desk top")] for s in sets]
        if not sets:
            print("      not compared:", w.name, "-", t.name)
            continue
        want = (t.a, t.b, t.low, t.high)
        got = min((box(s, level) for s in sets), key=lambda q: abs(q[0] - want[0]) + abs(q[1] - want[1]) + abs(q[2] - want[2]))
        off = [abs(a - b) for a, b in zip(want, got)]
        if "plant" in key:
            off = off[3:]                                        # its leaves are wider than its pot
        if key == "desk 140":
            off[2] = 0
        if key == "Radiator":                                    # its valve and its pipe to the floor stand out at one side and below
            off = [min(off[:2]), off[3]]
        if key.startswith("sign"):                               # drawn down to the line of the letters; a "g" hangs below it
            off = [off[0], off[1], off[3]] + [abs(want[2] - got[2])] * (got[2] > want[2])
        limit = 1.5
        seen += 1
        bad += max(off) > limit
        print("ok   " if max(off) <= limit else "WRONG", w.name, "-", t.name, "drawn", [round(v, 1) for v in want], "model", [round(v, 1) for v in got])
print("RESULT", f"{seen} compared,", "all right" if not bad else f"{bad} WRONG")
sys.exit(1 if bad else 0)
