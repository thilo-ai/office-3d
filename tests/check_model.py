"""Measures the finished model with rays and compares it with the tape. Also checks the walk.

/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tests/check_model.py
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from office import glass_wall, show                                                        # noqa: E402
from office.mesh import P                                                      # noqa: E402
from office.sizes import (CEILING, GLASS_WALL, SIGN_LINE, SIGN_THICK, SIGN_TOP, SIGNS, SIZES,      # noqa: E402
                          layout)

parts = show.make()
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

# the kitchen: the finished pieces against the numbers of the drawing (u from the hallway end, z from the floor)
def extent(name, mat=None):
    """x0, x1, y0, y1, z0, z1 on the plan in cm, of one object or of its faces with one material."""
    ob = scene.objects[name]
    me = ob.data
    use = {i for f in me.polygons if mat is None or me.materials[f.material_index].name == mat for i in f.vertices}
    q = [ob.matrix_world @ me.vertices[i].co * 100 for i in use]
    return (min(v.x for v in q), max(v.x for v in q), min(-v.y for v in q), max(-v.y for v in q),
            min(v.z for v in q), max(v.z for v in q))


LEFT_END = L["kitchen"][1] - 276
DRAWING = [                                            # name, material, u0, u1, z0, z1; None: not on the drawing
    ("plinth", None, 0, 276, 0, 12), ("filler", None, 0, 6, 12, 84), ("oven", "oven", 6, 66, 45, 103),
    ("oven", "oven_window", 12, 60, 51, 91), ("worktop oven", None, 6, 66, 109, 113),
    ("worktop", None, 66, 276, 84, 88), ("front dishwasher", None, 66, 126, 12, 84),
    ("front sink", None, 126, 186, 12, 84), ("front drawer 1", None, 186, 276, 12, 36),
    ("front drawer 2", None, 186, 276, 36, 60), ("front drawer 3", None, 186, 276, 60, 84),
    ("front dishwasher", "steel", 88, 104, 78, 79.6), ("front drawer 1", "steel", 223, 239, 30, 31.6),
    ("oven", "steel", 28, 44, 97, 98.6),               # not drawn: like the handles of the other fronts
    ("sink", "brushed", 131, 181, None, 89.5), ("hob", "oven", 196, 266, 88, 89),
    ("upper unit over oven", "fango", 6, 66, 146, 242), ("upper unit over dishwasher", "fango", 66, 126, 146, 242),
    ("upper unit over sink", "fango", 126, 186, 146, 242), ("upper unit over oven", "steel", 28, 44, 149, 150.6),
    ("hood", "brushed", 186, 276, 152.5, 242)]
for name, mat, *want in DRAWING:
    x0, x1, y0, y1, z0, z1 = extent(name, mat)
    got = (y0 - LEFT_END, y1 - LEFT_END, z0, z1)
    wrong = max(abs(a - b) for a, b in zip(got, want) if b is not None) > 0.2 or x1 > L["kx"] + 0.01      # joints are 0.15
    bad += wrong
    print("WRONG" if wrong else "ok   ", "kitchen,", name, mat or "", [round(v, 1) for v in got], "drawing", want)
q = [scene.objects["pipe"].matrix_world @ v.co * 100 for v in scene.objects["pipe"].data.vertices]
q = [(v.x, -v.y, v.z) for v in q]
in_wall = [v for v in q if v[0] > L["kx"] or v[1] > L["south"] or (v[0] > L["vent_x"] and v[1] > L["kitchen"][1])]
compare("pipe, points inside a wall", len(in_wall), 0)
print("pipe: under the ceiling", round(CEILING - max(v[2] for v in q), 1), "cm")
bad += max(v[2] for v in q) > CEILING - 1
mouth = [v for v in q if v[0] > L["vent_x"] - 1.1 and v[1] > L["kitchen"][1]]
compare("pipe, its end in the outlet, height", sum(v[2] for v in mouth) / len(mouth), 238)
compare("pipe, its end in the outlet, from the wall", L["south"] - sum(v[1] for v in mouth) / len(mouth), 14)
x0, x1, y0, y1, z0, z1 = extent("fridge")
compare("fridge, width", x1 - x0, 70)
compare("fridge, height", z1 - z0, 203)
compare("fridge, short wall to its side", x0 - (L["short_x"] + 14), 2)
compare("fridge, wall to its back", L["south"] - y1, 2)

# the glass wall: the opening, the frame inside the 14 of the short wall, and the door closed and open
g = GLASS_WALL
gx = L["short_x"] + g["thick"] / 2
# measured beside the frame: where the frame touches a wall, the ray would step over the face of the wall
across("glass wall, opening between the walls", L["short_x"] + 1.5, 400, 150, "N", "S", g["opening"])
x0, x1, y0, y1, z0, z1 = extent("glass wall frame")
compare("glass wall, frame width", y1 - y0, 330)
compare("glass wall, frame height", z1 - z0, 261)
compare("glass wall, its middle is the middle of the short wall", (x0 + x1) / 2, gx)
bad += x0 < L["short_x"] or x1 > L["short_x"] + g["thick"]
fixed = extent("glass wall bars")
for name, k in (("closed", 0), ("open", 1)):
    glass_wall.slide_door(parts["glass wall"]["door"], k)
    bpy.context.view_layer.update()
    a = extent("glass wall door", "black")
    compare(f"glass wall, door {name}, width", a[3] - a[2], 100)
    compare(f"glass wall, door {name}, free to the small office wall", a[2] - y0, 3.5 + 96.5 * k)
    compare(f"glass wall, door {name}, free to the fixed glass", fixed[0] - a[1], 0.6)
    grip = extent("glass wall door", "steel")
    wrong = grip[1] >= fixed[0]
    bad += wrong
    print("WRONG" if wrong else "ok   ", f"glass wall, door {name}: the flat grip passes the fixed glass")

# the signs: size and place against the message, and the free space to everything else in the room
def boxes(start):
    return {ob.name: extent(ob.name) for ob in scene.objects
            if ob.name.startswith(start) and ob.type == "MESH" and ob.data.vertices}


def together(all_boxes):
    return [(min, max)[k % 2](b[k] for b in all_boxes) for k in range(6)]


def between(a, b):
    return math.sqrt(sum(max(a[k] - b[k + 1], b[k] - a[k + 1], 0) ** 2 for k in (0, 2, 4)))


if len(parts["signs"]) < len(SIGNS):
    bad += 1
    print("WRONG the drawings of the signs are missing, so they are not checked")
else:
    ab = {}
    for sign in SIGNS:
        name = "sign " + sign["name"]
        ab[name] = a = together(boxes(name).values())
        for k, side in enumerate(("near", "far")):
            wrong = abs(a[k] - sign["place"][k]) > 1                     # the drawing has up to 0.7 of air at the sides
            bad += wrong
            print("WRONG" if wrong else "ok   ", f"{name}, {side} edge from the terrace wall:", round(a[k], 1),
                  "told", sign["place"][k])
        compare(f"{name}, top edge", a[5], SIGN_TOP)
        for kind, thick in SIGN_THICK.items():
            b = together(boxes(f"{name} {kind}").values())
            compare(f"{name}, {kind}, thickness", b[3] - b[2], thick)
            compare(f"{name}, {kind}, on the wall", b[3], L["south"])
    compare("sign Thilo, line of the name", extent("sign Thilo letters 1")[4], SIGN_TOP - SIGN_LINE)
    compare("sign Digital Cube, line of the name", extent("sign Digital Cube letters 2")[4], SIGN_TOP - SIGN_LINE)
    cooler = min(boxes("air conditioner").values(), key=lambda b: between(b, ab["sign Thilo"]))
    print("sign Thilo to the air conditioner:", round(between(cooler, ab["sign Thilo"]), 1), "cm")
    bad += between(cooler, ab["sign Thilo"]) < 5
    skip = ("sign ", "wall", "ceiling", "sockets", "skirting")
    others = {n: b for n, b in boxes("").items() if not n.startswith(skip)       # only what is inside the flat
              and b[0] > -30 and b[1] < L["e3"] + 30 and b[2] > -40 and b[3] < L["south"] + 40}
    for name, a in ab.items():
        gap, what = min((between(a, b), n) for n, b in others.items())
        print(f"{name}: the nearest thing is {what}, {gap:.1f} cm away")
        bad += gap < 5
    # the sockets are one object, so look at its points one by one
    q = [scene.objects["sockets"].matrix_world @ v.co * 100 for v in scene.objects["sockets"].data.vertices]
    for name, a in ab.items():
        near = min(between(a, (v.x, v.x, -v.y, -v.y, v.z, v.z)) for v in q)
        print(f"{name}: the nearest socket or switch is {near:.1f} cm away")
        bad += near < 5

# the walk goes through the empty flat, so the glass wall is taken out: how close does the camera come to anything
for ob in [ob for ob in scene.objects if ob.name.startswith("glass wall")]:
    bpy.data.objects.remove(ob)
bpy.context.view_layer.update()
graph = bpy.context.evaluated_depsgraph_get()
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
