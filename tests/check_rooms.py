"""Checks the furnished rooms: what stands where, that nothing touches, that every door opens, and the room that is left.

/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tests/check_rooms.py
All distances are measured on the finished model, from the floor up to 200.
"""
import os
import sys
from collections import Counter

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from office import carpet, flat, rooms, server_room, show                                                          # noqa: E402
from office.mesh import P                                                                # noqa: E402
from office.sizes import AHEAD, BACKWARDS, CARPET, COUNT, PICTURE_FRAME, PICTURES, SPARE         # noqa: E402

parts = show.make(filled=True)
pieces, doors, L = parts["rooms"], show.all_doors(parts), show.L
DOOR_NAMES = [ob.name for ob, _, _ in parts["doors"]] + ["terrace, small office", "terrace, big office", "glass wall"]
DOOR_OBJECTS = [[ob] for ob, _, _ in parts["doors"]]
leaves = [[ob for ob in pair if ob] for pair in parts["windows"]]
swinging = [pair for pair in leaves if "wide open" in pair[0]]
DOOR_OBJECTS += swinging + [pair for pair in leaves if "slides" in pair[0]] + [parts["glass wall"]["door"]]
DOOR_NAMES[-3:-2] = ["terrace, small office, left", "terrace, small office, right"]
assert len(doors) == len(DOOR_OBJECTS) == len(DOOR_NAMES)
bad = 0


def say(right, *words):
    global bad
    bad += not right
    print("ok   " if right else "WRONG", *words)


def move(k, only=None):
    for i, door in enumerate(doors):
        for go in door:
            go(k if only is None or i == only else 0.0)
    bpy.context.view_layer.update()


def tree(objects):
    """All faces of the objects, for finding out if two things touch."""
    verts, faces = [], []
    for ob in objects:
        if ob.type == "MESH":
            n = len(verts)
            verts += [ob.matrix_world @ v.co for v in ob.data.vertices]
            faces += [[n + i for i in f.vertices] for f in ob.data.polygons]
    return BVHTree.FromPolygons(verts, faces)


def label(piece):
    return f"{piece.place.piece} in {piece.place.room} at {piece.place.x:.0f}, {piece.place.y:.0f}"


# ---- what stands where
want = Counter(COUNT)
want.subtract(SPARE)
got = Counter(q.place.piece for q in pieces)
say(got == want, "every piece of the list is in a room, without the spare chair:", dict(got))
for room in dict.fromkeys(q.place.room for q in pieces):
    print("     ", room + ":", dict(Counter(q.place.piece for q in pieces if q.place.room == room)))

# ---- nothing goes through anything else
move(0.0)
trees = [tree([ob for part in q.parts for ob in rooms.family(part)]) for q in pieces]
for i, a in enumerate(trees):
    for j in range(i):
        if a.overlap(trees[j]):
            say(False, label(pieces[i]), "touches", label(pieces[j]))
fixed = {"walls": parts["walls"], "frames": parts["frames"], "skirting": parts["skirting"][:2], "radiators": parts["heating"],
         "air conditioners": parts["cooling"], "sockets": parts["small"], "windows": [ob for pair in leaves for ob in pair],
         "kitchen": [ob for group in parts["kitchen"].values() for ob in group],
         "glass wall": [ob for group in parts["glass wall"].values() for ob in group], "fixtures": parts["fixtures"],
         "slats": [ob for group in parts["slats"].values() for ob in group],
         "signs": [ob for sign in parts["signs"].values() for group in sign.values() for ob in group]}
fixed["server room"] = server_room.objects(parts["server room"])
fixed = {name: tree(group) for name, group in fixed.items()}
touching = [(label(q), name) for q, a in zip(pieces, trees) for name, b in fixed.items()
            if a.overlap(b) and not (q.place.piece in rooms.ON_WALL and name in ("walls", "slats"))]
say(not touching, "no piece goes into a wall, a radiator, the kitchen or anything else that is fixed", touching or "")
say(not any(fixed["slats"].overlap(fixed[name]) for name in ("skirting", "sockets", "frames", "air conditioners")),
    "the slats go through nothing that is fixed")

# ---- the carpet and the grille
sheets = parts["carpet"]["sheets"]
say(set(sheets) == {"big office", "small office", "office for three", "meeting room"}, "the carpet lies in the three offices and the meeting room")
for room, sheet in sheets.items():
    q = [v.co * 100 for v in sheet.object.data.vertices]
    area = sum(f.area for f in sheet.object.data.polygons)
    say(all(abs(v.z - CARPET["high"]) < 0.01 for v in q), f"carpet {room}: {area:.1f} m2, from {min(v.x for v in q):.0f} to {max(v.x for v in q):.0f}",
        f"and from {min(-v.y for v in q):.0f} to {max(-v.y for v in q):.0f} on the plan")
for x, y, there in ((700, 250, False), (620, 300, False), (770, 400, False), (560, 100, False), (950, 100, False), (950, 500, False), (850, 230, False),
                    (200, 260, True), (480, 400, True), (367, 214, True), (1070, 350, True), (1300, 100, True), (1300, 500, True)):
    say(bool(carpet.under(x, y)) == there, f"{'carpet' if there else 'no carpet'} at {x}, {y}")
for q in pieces:
    if q.place.piece not in rooms.ON_WALL + ("printer",):
        low = min((ob.matrix_world @ v.co).z * 100 for part in q.parts for ob in rooms.family(part) if ob.type == "MESH" for v in ob.data.vertices)
        if abs(low - carpet.under(q.place.x, q.place.y)) > 0.35:
            say(False, label(q), f"does not stand on its floor: {low:.2f}")
for (ob, _, _), name in zip(parts["doors"], DOOR_NAMES):
    if name[5:] in flat.ON_CARPET:
        low = min(v.co.z for v in ob.data.vertices) * 100
        say(low > CARPET["high"] + 0.2, f"{name} passes over the carpet: {low - CARPET['high']:.1f} free")
for ob in parts["grille"]:
    q = [ob.matrix_world @ v.co * 100 for v in ob.data.vertices]
    say(min(v.z for v in q) > 5 and max(v.z for v in q) < 60, f"{ob.name}: from {min(v.z for v in q):.0f} to {max(v.z for v in q):.0f} high,",
        f"x from {min(v.x for v in q):.1f} to {max(v.x for v in q):.1f}, y from {min(-v.y for v in q):.0f} to {max(-v.y for v in q):.0f}")

# ---- the pictures
hung = {name: tree(group) for name, group in parts["pictures"].items()}
say(len(hung) == len(PICTURES), "every picture hangs:", len(hung), "of", len(PICTURES))
hits = [(name, other) for name, t in hung.items() for other, b in fixed.items() if other != "walls" and t.overlap(b)]
hits += [(name, label(q)) for name, t in hung.items() for q, a in zip(pieces, trees) if t.overlap(a)]
hits += [(a, b) for a in hung for b in hung if a < b and hung[a].overlap(hung[b])]
say(not hits, "no picture touches anything but its wall", hits or "")
for q in PICTURES:
    if q["name"] in hung:
        box = [ob.matrix_world @ v.co * 100 for ob in parts["pictures"][q["name"]] for v in ob.data.vertices]
        side = [max(v[k] for v in box) - min(v[k] for v in box) for k in range(3)]
        got, rim = (max(side[:2]), side[2]), 2 * PICTURE_FRAME["wide"] if q["framed"] else 0
        say(all(abs(a - b - rim) < 0.05 for a, b in zip(got, q["size"])), f"picture {q['name']}: {got[0]:.1f} x {got[1]:.1f},",
            f"from {min(v.z for v in box):.1f} to {max(v.z for v in box):.1f} above the floor")

# ---- every door opens and closes
others = [("radiators", fixed["radiators"]), ("fixtures", fixed["fixtures"]), ("kitchen", fixed["kitchen"]), ("server room", fixed["server room"])]
others += [(label(q), t) for q, t in zip(pieces, trees)] + [("picture " + name, t) for name, t in hung.items()]
for i, name in enumerate(DOOR_NAMES):
    hits = set()
    for step in range(21):
        move(step / 20, i)
        leaf = tree(DOOR_OBJECTS[i])
        hits |= {what for what, t in others if leaf.overlap(t)}
    say(not hits, f"door {name} opens and closes freely", sorted(hits) or "")
rack = [ob.matrix_world @ v.co * 100 for ob in parts["server room"]["rack"] for v in ob.data.vertices]
leaf, front, nearest = parts["doors"][DOOR_NAMES.index("leaf WC")][0], max(-v.y for v in rack), 1e9
for step in range(91):
    move(step / 90, DOOR_NAMES.index("leaf WC"))
    nearest = min([nearest] + [-v.y - front for v in (leaf.matrix_world @ q.co * 100 for q in leaf.data.vertices) if v.x < L["x_wc_e"]])
say(nearest > 5, f"door of the server room, with its handle, to the front of the rack: {nearest:.1f} cm")
move(1.0)
open_trees = [tree(group) for group in DOOR_OBJECTS]
pairs = [(DOOR_NAMES[i], DOOR_NAMES[j]) for i in range(len(doors)) for j in range(i) if open_trees[i].overlap(open_trees[j])]
say(not pairs, "all doors can stand open at the same time", pairs or "")

# ---- the room that is left
SKIP = ("oak", "tiles", "ceiling", "lamp")
scene = bpy.context.scene


def free(x, y, way, z):
    """cm to the first thing in this direction, and its name."""
    start, way = Vector(P(x, y, z)), Vector(P(*way)).normalized()
    ok, where, _, _, ob, _ = scene.ray_cast(bpy.context.evaluated_depsgraph_get(), start, way)
    return ((where - start).length * 100, ob.name) if ok else (9999, "nothing")


HEIGHTS = [2, 5, 9] + list(range(14, 200, 6))


def width(points, a, b):
    """The narrowest place on a way. points: its middle line; a, b: the two directions across it."""
    out = []
    for x, y in points:
        one, two = (min(free(x, y, AHEAD[q], z) for z in HEIGHTS) for q in (a, b))
        out.append((one[0] + two[0], one[1], two[1]))
    return min(out)


def line(x0, y0, x1, y1, n=12):
    return [(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n) for k in range(n + 1)]


def behind(piece):
    """From the back of a chair to the next thing, over the whole width of the chair."""
    dx, dy = AHEAD[BACKWARDS[piece.place.faces]]
    points = [ob.matrix_world @ v.co * 100 for part in piece.parts for ob in rooms.family(part) if ob.type == "MESH" for v in ob.data.vertices]
    back = max(v.x * dx - v.y * dy for v in points)
    side = [-v.y if dx else v.x for v in points]
    out = []
    for k in range(13):
        s = min(side) + (max(side) - min(side)) * k / 12
        x, y = (dx * (back + 0.05), s) if dx else (s, dy * (back + 0.05))
        out.append(min(free(x, y, (dx, dy), z) for z in HEIGHTS))
    return min(out)


for state, k in (("all doors closed", 0.0), ("all doors wide open", 1.0)):
    move(k)
    print(f"\nBEHIND THE CHAIRS, {state}")
    for q in pieces:
        if "chair" in q.place.piece or "stool" in q.place.piece:
            cm, what = behind(q)
            print(f"      {label(q)}: {cm:.0f} cm to {what}")
WAYS = [                                              # name, middle line, directions across, needed
    ("big office, terrace doors to the desks", line(30, 335, 30, 493), "W", "E", 55),
    ("big office, desks to the glass wall", line(450, 335, 450, 493), "W", "E", 55),
    ("big office, behind the north row", line(65, 262, 417, 262, 24), "N", "S", 55),
    ("big office, behind the south row", line(65, 566, 417, 566, 24), "N", "S", 55),
    ("kitchen, glass wall to the stools", line(525, 342, 525, 458), "W", "E", 45),
    ("kitchen, stools to the kitchen fronts", line(705, 342, 705, 458), "W", "E", 75),
    ("kitchen, in front of the hob, to the plant", line(705, 485, 705, 565), "W", "E", 75),
    ("kitchen, bar table to the fridge", line(500, 500, 566, 500), "N", "S", 70),
    ("kitchen, wall to the bar table", line(555, 280, 620, 280), "N", "S", 90),
    ("small office, desks to the wall with the room door", line(150, 175, 310, 175), "N", "S", 60),
    ("office for three, room door to the desks", line(1240, 206, 1240, 270), "W", "E", 75),
    ("meeting room, TV wall to the table", line(1180, 390, 1180, 474), "W", "E", 80),
    ("meeting room, table to the window wall", line(1500, 390, 1500, 474), "W", "E", 80),
    ("meeting room, behind the north chairs", line(1240, 317, 1446, 317, 24), "N", "S", 25),
    ("meeting room, behind the south chairs", line(1390, 545, 1446, 545), "N", "S", 30),
    ("meeting room, way in beside the TV wall", line(1070, 350, 1115, 350), "N", "S", 100),
    ("hallway", line(830, 230, 1100, 230), "N", "S", 100),
]
for state, k in (("all doors closed", 0.0), ("all doors wide open", 1.0)):
    move(k)
    print(f"\nPASSAGES, {state}")
    for name, points, a, b, least in WAYS:
        cm, one, two = width(points, a, b)
        text = (f"{name}: {cm:.0f} cm, between {one} and {two}",)
        say(cm >= least, *text) if k == 0 else print("     ", *text)
move(0.0)
print("\nRADIATORS")
for ob in parts["heating"]:
    box = [ob.matrix_world @ Vector(c) * 100 for c in ob.bound_box]
    x0, x1, y0, y1 = min(v.x for v in box), max(v.x for v in box), min(-v.y for v in box), max(-v.y for v in box)
    if x1 - x0 > y1 - y0:
        north = min(abs(y0 - L["y_big"]), abs(y0)) < 5
        spots, way = [(x0 + (x1 - x0) * k / 12, y1 + 0.1 if north else y0 - 0.1) for k in range(13)], "S" if north else "N"
    else:
        spots, way = [(x0 - 0.1, y0 + (y1 - y0) * k / 12) for k in range(13)], "W"
    cm, what = min(free(x, y, AHEAD[way], z) for x, y in spots for z in HEIGHTS)
    say(cm > 30, f"radiator at {x0:.0f}, {y0:.0f}: {cm:.0f} cm free in front, then {what}")
print("\nRESULT", "all right" if not bad else f"{bad} WRONG")
sys.exit(1 if bad else 0)
