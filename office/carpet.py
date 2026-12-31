"""The carpet over the oak: wall to wall in the three offices and the meeting room.

The tiles stay, and so does the oak in the hallway and in the kitchen. The carpet ends under the leaf of a
closed door, with a metal strip on its edge.
"""
from office import glass_wall
from office.flat import CELLS, DOORS, L, Sheet, inside
from office.mesh import Mesh
from office.sizes import CARPET, GLASS_WALL

HIGH, WIDE = CARPET["high"], CARPET["strip"]
DOOR = {d["name"]: d for d in DOORS}
LEAF = 4                                                       # a room door
G = glass_wall.PLACE
UNDER_LEAF, AT_GLASS = sum(G["leaf_x"]) / 2, G["fixed_x"][0]   # in the glass wall: under its door, and at its fixed part
ENDS = {"office for three": L["ex"] - LEAF / 2, "meeting room": L["meet_n"] - LEAF / 2}       # under the leaf


def cut(rect, x0=-1e9, y0=-1e9, x1=1e9, y1=1e9):
    """The part of a rectangle inside these limits, as a list with one or no rectangle."""
    a, b, c, d = max(rect[0], x0), max(rect[1], y0), min(rect[2], x1), min(rect[3], y1)
    return [(a, b, c, d)] if c - a > 0.01 and d - b > 0.01 else []


def places():
    """The rectangles of the carpet, room by room."""
    def cells(room):
        return CELLS.rects(lambda k, x, y: k in (room, "door " + room))
    post, big = G["post"], []
    for r in CELLS.rects(lambda k, x, y: k == "big office" and y > L["y_big"]):
        big += cut(r, x1=UNDER_LEAF, y1=post) + cut(r, x1=AT_GLASS, y0=post)
    return {"big office": big, "small office": cells("small office"),
            "office for three": [q for r in cells("office for three") for q in cut(r, x0=ENDS["office for three"])],
            "meeting room": [q for r in cells("meeting room") for q in cut(r, y0=ENDS["meeting room"])]}


PLACES = places()


def under(x, y):
    """How high the floor is here: on the carpet, or 0."""
    return HIGH if any(inside(r, x, y) for rects in PLACES.values() for r in rects) else 0


def strips(m):
    """The metal strip wherever the carpet meets another floor."""
    half, z = WIDE / 2, HIGH + 0.1
    (t0, t1), (m0, m1) = DOOR["office for three"]["clear"], DOOR["meeting room"]["clear"]
    b0, b1 = DOOR["bathroom 2"]["clear"]
    x, y, wall = ENDS["office for three"], ENDS["meeting room"], L["bath2_wall"]
    boxes = [(UNDER_LEAF - half, G["opening"][1] + GLASS_WALL["bar"], UNDER_LEAF + half, G["post"]),
             (x - half, t0, x + half, t1), (m0, y - half, m1, y + half), (b0, wall - WIDE, b1, wall)]
    made = []
    for x0, y0, x1, y1 in boxes:
        me = Mesh("carpet strip", m["alu"])
        me.box(x0, y0, 0, x1, y1, z)
        made.append(me.object(((x0 + x1) / 2, (y0 + y1) / 2, 0), round_edges=0.1))
    return made


def make(m):
    """One sheet for every room, laid in one piece, and the strips."""
    return dict(sheets={room: Sheet("carpet " + room, m["carpet"], rects, 10000, HIGH) for room, rects in PLACES.items()},
                strips=strips(m))
