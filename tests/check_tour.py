"""Checks the walk through the finished office: free room on the whole way, an even pace, and closed doors.

/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tests/check_tour.py
"""
import math
import os
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from office import glass_wall, show, tour                                                # noqa: E402
from office.mesh import P                                                                # noqa: E402

LEAST = 22                           # cm from the middle of the walker to the nearest thing, from the knees to the head
FLAT = ("oak", "tiles", "carpet", "ceiling", "terrace", "sky", "strip")
CLOSED = ("entrance", "WC", "bathroom 1", "bathroom 2", "storage")
parts, bad = show.make(filled=True), 0


def say(right, *words):
    global bad
    bad += not right
    print("ok   " if right else "WRONG", *words)


for ob, closed, _ in parts["doors"]:
    if ob.name[5:].split(".")[0] in CLOSED:
        say(abs(ob.rotation_euler.z - closed) < 1e-6, ob.name, "is closed")
bpy.context.view_layer.update()
gate = set(parts["glass wall"]["door"])
verts, faces, names = [], [], []
for ob in bpy.data.objects:
    if ob.type != "MESH" or ob in gate or ob.name.lower().startswith(FLAT):
        continue
    n = len(verts)
    verts += [ob.matrix_world @ v.co for v in ob.data.vertices]
    faces += [[n + i for i in f.vertices] for f in ob.data.polygons]
    names += [ob.name] * len(ob.data.polygons)
still = BVHTree.FromPolygons(verts, faces)


def nearest(tree, x, y):
    """cm on the level to the nearest thing, at heights from 50 to 175."""
    out = (999, None)
    for z in range(50, 176, 6):
        here = Vector(P(x, y, z))
        for k in range(16):
            a = 2 * math.pi * k / 16
            hit = tree.ray_cast(here, Vector((math.cos(a), math.sin(a), 0)), 1.0)
            if hit[3] is not None:
                out = min(out, (hit[3] * 100, names[hit[2]] if tree is still else "glass door"))
    return out


close, last, fastest, quickest = [], None, 0, 0
for f in range(0, tour.FRAMES + 1, 5):
    t = f / tour.FPS
    x, y, turn, _ = tour.at(t)
    cm, what = nearest(still, x, y)
    glass_wall.slide_door(parts["glass wall"]["door"], tour.glass_door(t))
    bpy.context.view_layer.update()
    v, fs = [], []
    for ob in gate:
        n = len(v)
        v += [ob.matrix_world @ q.co for q in ob.data.vertices]
        fs += [[n + i for i in q.vertices] for q in ob.data.polygons]
    cm, what = min((cm, what), nearest(BVHTree.FromPolygons(v, fs), x, y), key=lambda q: q[0])
    close.append((cm, what, t, x, y))
    if last:
        fastest = max(fastest, math.dist(last[:2], (x, y)) * tour.FPS / 5)
        quickest = max(quickest, abs(turn - last[2]) * tour.FPS / 5)
    last = (x, y, turn)
for cm, what, t, x, y in [q for q in close if q[0] < LEAST]:
    print(f"      {t:.1f} s at {x:.0f}, {y:.0f}: {cm:.0f} to {what}")
cm, what, t, x, y = min(close)
say(cm >= LEAST, f"narrowest place: {cm:.0f} cm to {what}, at {t:.1f} s ({x:.0f}, {y:.0f})")
say(fastest < 120, f"fastest: {fastest:.0f} cm a second")
say(quickest < 60, f"quickest turn: {quickest:.0f} degrees a second")
say(55 <= tour.SECONDS <= 65, f"length: {tour.SECONDS:.0f} s, {tour.FRAMES} pictures")
print("RESULT", "all right" if not bad else f"{bad} WRONG")
sys.exit(1 if bad else 0)
