"""Measures every finished piece of furniture and compares it with our list.

/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tests/check_furniture.py
"""
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from office import catalogue                                                   # noqa: E402
from office.sizes import (BAR_STOOL, BAR_TABLE, BATHROOM, BLOCK, COOLING_UNIT, DESK, FRIDGE, GLASS_WALL, LAPTOP, LOW_PLANT, MEETING_CHAIR, MEETING_TABLE,      # noqa: E402
                          MONITOR, OFFICE_CHAIR, PRINTER, RISER, SERVER_FLOOR, SERVER_RACK, SIDEBOARD, TALL_PLANT, TV, UPPER, WHITEBOARD)

m = catalogue.begin()
bad = 0


def family(ob):
    return [ob] + [q for c in ob.children for q in family(c)]


def extent(objects):
    """Width, depth, height, and the lowest point, in cm."""
    points = [ob.matrix_world @ v.co for top in objects for ob in family(top) if ob.type == "MESH" for v in ob.data.vertices]
    low, high = ([f(p[k] for p in points) * 100 for k in range(3)] for f in (min, max))
    return [b - a for a, b in zip(low, high)] + [low[2]]


def compare(what, got, want, off=0.15):
    global bad
    wrong = abs(got - want) > off
    bad += wrong
    print(f"{'WRONG' if wrong else 'ok   '} {what}: {round(got, 2)} (should be {want})")


three = lambda q: (q["width"], q["depth"], q["high"])
WANT = {
    "office chair": three(OFFICE_CHAIR), "meeting table": three(MEETING_TABLE), "meeting chair": three(MEETING_CHAIR),
    "printer": three(PRINTER), "bar table": three(BAR_TABLE), "bar stool": three(BAR_STOOL),
    "sideboard": (SIDEBOARD["width"], None, SIDEBOARD["high"]),                 # the handles stand out in front
    "whiteboard": (WHITEBOARD["width"], WHITEBOARD["tray"][1], WHITEBOARD["high"]), "tv": three(TV),
    "fig": (None, None, TALL_PLANT["high"]), "fig 2": (None, None, TALL_PLANT["high"]),
    "snake": (None, None, LOW_PLANT["high"]), "snake 2": (None, None, LOW_PLANT["high"]),
    "fridge": (FRIDGE["width"], FRIDGE["depth"], FRIDGE["height"]), "kitchen": (BLOCK, None, UPPER[1]),
    "glass wall": (GLASS_WALL["opening"], None, GLASS_WALL["height"]),
    "server rack": (SERVER_RACK["width"], None, SERVER_RACK["high"] - SERVER_FLOOR),                # the cables hang out in front
    "cooling unit": (COOLING_UNIT["width"], None, COOLING_UNIT["high"] + 0.25 - SERVER_FLOOR),            # with its buttons
    "basin 1": (80, 46, None), "basin 2": (166, 45, None), "toilet 1": (38, 54, BATHROOM["tank"]), "toilet 2": (90, 72, BATHROOM["ledge"]),
    "bathtub": (160, 70, None),                                                  # shower: the pipe stands 2.8 off the wall
    "shower": (91, 186 - 2.8, 217 + 1.1), "sign thilo": (68, 3.5, 106.2), "sign digital cube": (110.3, 3.5, 110.1),
}
HANGS = ("whiteboard", "tv", "printer", "basin 1", "basin 2", "sign thilo", "sign digital cube")
for key, piece in catalogue.PIECES.items():
    s = catalogue.stand(m, key)
    bpy.context.view_layer.update()
    if key.startswith("desk"):
        wide = int(key.split()[1])
        named = lambda *q: [ob for ob in s.parts if ob.name.startswith(q)]
        got = extent(named("desk"))
        for what, a, b in zip(("width", "depth", "height"), got, (wide, DESK["depth"], DESK["high"])):
            compare(f"{key}, {what}", a, b)
        compare(f"{key}, both monitors, not wider than the desk", max(extent(named("monitor"))[0] - 120, 0), 0)
        compare(f"{key}, riser, height", extent(named("monitor riser"))[2], RISER["high"])
        one = extent([next(ob for ob in s.parts if ob.name.startswith("monitor") and "riser" not in ob.name)])
        compare(f"{key}, monitor, height", one[2], MONITOR["high"])
        compare(f"{key}, laptop, width", extent(named("laptop"))[0], LAPTOP["width"])
    else:
        got = extent(s.parts)
        for what, a, b in zip(("width", "depth", "height"), got, WANT[key]):
            if b is not None:
                compare(f"{key}, {what}", a, b)
    if key not in HANGS:
        compare(f"{key}, lowest point", got[3], 0)
    for ob in family(s.holder)[::-1]:
        bpy.data.objects.remove(ob)
places = catalogue.places()
for y, _, row in catalogue.ROWS:
    for (a, wa), (b, wb) in zip(row, row[1:]):
        compare(f"catalogue, {a} and {b} stand apart", min(places[b][0] - wb / 2 - places[a][0] - wa / 2, 30), 30)
compare("catalogue, pieces that are missing", len(set(catalogue.PIECES) - set(places)), 0)
print("all pieces measured," if not bad else f"{bad} WRONG,", "done")
sys.exit(1 if bad else 0)
