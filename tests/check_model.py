"""Measures the finished model with rays and compares it with the tape. Also checks the walk.

/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tests/check_model.py
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from office import show                                                        # noqa: E402
from office.mesh import P                                                      # noqa: E402
from office.sizes import CEILING, SIZES, layout                                # noqa: E402

show.make()
bpy.context.view_layer.update()
graph, scene, L = bpy.context.evaluated_depsgraph_get(), bpy.context.scene, layout()
WAYS = {"W": (-1, 0, 0), "E": (1, 0, 0), "N": (0, 1, 0), "S": (0, -1, 0), "up": (0, 0, 1), "down": (0, 0, -1)}
bad = 0


def hit(point, way, only=None, far=40.0):
    """Distance in cm to the first thing in the way; only: names that count."""
    start, way, gone = Vector(point), Vector(way).normalized(), 0.0
    while gone < far:
        ok, where, _, _, ob, _ = scene.ray_cast(graph, start, way)
        if not ok:
            return None
        gone += (where - start).length
        if only is None or ob.name.startswith(only):
            return gone * 100
        start = where + way * 1e-4
        gone += 1e-4
    return None


def compare(what, got, want):
    global bad
    wrong = got is None or abs(got - want) > 0.1
    bad += wrong
    print(f"{'WRONG' if wrong else 'ok   '} {what}: {got if got is None else round(got, 2)} (should be {want})")


def across(what, x, y, z, a, b, want, only=("wall",)):
    p = P(x, y, z)
    one, two = hit(p, WAYS[a], only), hit(p, WAYS[b], only)
    compare(what, None if None in (one, two) else one + two, want)


now = lambda k: SIZES[k].now
MID_BIG, MID_MEET = L["y_big"] + 200, L["meet_n"] + 200
across("small office, length", 200, 20, 150, "W", "E", now("small_w"))
across("small office, depth", 200, 100, 150, "N", "S", now("small_d"))
across("small office, terrace door", -2, 100, 150, "N", "S", now("small_glass"))
across("small office, room door with frame", (L["door"][0] + L["door"][1]) / 2, 214, 100, "W", "E", now("small_door"))
across("small office door, clear", (L["door"][0] + L["door"][1]) / 2, 214, 100, "W", "E", 82, ("frame",))
west = hit(P(200, L["y_big"] + 30, 150), WAYS["W"], ("wall",))       # beside the glass, not through it
east = hit(P(200, L["kitchen"][0] + 20, 150), WAYS["E"], ("wall",))
compare("big office, length", west + east, now("big_w"))
across("big office, depth", 150, 400, 150, "N", "S", now("big_d"))
across("big office, terrace door", -2, 400, 150, "N", "S", now("big_glass"))
across("big office, terrace wall to short wall", 200, L["south"] - 20, 150, "W", "E", now("to_short_wall"))
across("niche", 600, L["south"] - 10, 150, "W", "E", now("niche_w"))
across("kitchen wall, free length", L["kx"] - 20, 420, 150, "N", "S", now("kitchen_free"))
across("office for three, length", 1300, 20, 150, "W", "E", now("three_w"))
across("office for three, depth", 1300, 100, 150, "N", "S", now("three_d"))
across("office for three, window", L["e3"] + 3, 100, 150, "N", "S", now("three_glass"))
across("meeting room, length", 1300, L["south"] - 20, 150, "W", "E", now("meet_w"))
across("meeting room, depth", 1300, MID_MEET, 150, "N", "S", now("meet_d"))
across("meeting room, window", L["e3"] + 3, MID_MEET, 150, "N", "S", now("meet_glass"))
across("window, height", L["e3"] + 3, 100, 150, "up", "down", 186)
across("height of the rooms", 200, 400, 150, "up", "down", CEILING, ("ceiling", "oak"))
across("height of the kitchen corner", 780, 420, 150, "up", "down", CEILING, ("ceiling", "tiles"))
compare("other wing, from our facade", hit(P(L["e3"] + 25, 60, -100), WAYS["E"], ("other wing",), 60) + 5, 2700)
near = max((ob.matrix_world @ Vector(c)).x * 100 for ob in scene.objects if ob.name.startswith("office block")
           for c in ob.bound_box)
print("nearest office block, from the terrace edge:", round(-172 - near), "cm")
bad += -172 - near < 14980

# the walk: how close does the camera come to anything
cam, nearest = show.walk_camera(), (1e9, 0)
t = 2.8
while t <= cam.t[-1]:
    x, y, z = cam.at(t)[:3]
    for k in range(24):
        d = hit((x, y, z), (math.cos(k * math.pi / 12), math.sin(k * math.pi / 12), 0))
        nearest = min(nearest, (d or 1e9, round(t, 2)))
    t += 0.1
print("walk: the nearest thing is", round(nearest[0], 1), "cm away, at second", nearest[1])
bad += nearest[0] < 20
print("RESULT", "all right" if not bad else f"{bad} WRONG")
