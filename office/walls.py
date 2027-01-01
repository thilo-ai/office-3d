"""The walls seen from the front, where something hangs or stands: what is on each one, and its sizes.

No Blender in here. office/stills.py makes the picture of every wall, office/pdf.py puts the sizes on it, and
tests/check_walls.py compares both with the finished model.
"""
from collections import namedtuple

from office import sizes as z

L = z.layout()
FIX, FLAT, OPEN = z.fixtures(L), z.rooms(L), {d["name"]: d for d in z.openings(L)}

# looks: the direction somebody looks who stands in front of it. at: where the wall is. span: from where to where along it.
# cut: everything farther from the wall is left out. reach: furniture is shown when its middle is this close to the wall.
Wall = namedtuple("Wall", "name looks at span cut reach things")
# a, b along the wall and low, high above the floor. sure: False when the size is assumed or read from a photo.
# row: in which line its width is written, "low" under the wall, "high" above it, or None. rule: its heights at the side.
Thing = namedtuple("Thing", "name a b low high sure row rule objects")


def thing(name, a, b, low, high, sure=True, row="low", rule=True, objects=()):
    return Thing(name, min(a, b), max(a, b), low, high, sure, row, rule, objects)


def found(kind, k, high, name, row):
    """A radiator or an air conditioner, as found in the flat."""
    (x0, y0, x1, y1), looks = FIX[kind][k]
    a, b = (x0, x1) if looks in "NS" else (y0, y1)
    return thing(name, a, b, *high, sure=False, row=row, objects=(name,))


def radiator(k):
    return found("radiators", k, z.RADIATOR_H[k], "Radiator", "low")


def cooler(k):
    return found("coolers", k, z.COOLER_H, "Air conditioner", "high")


def door(name, words="Door", row="low"):
    d = OPEN[name]
    if name in ("small office", "office for three"):          # measured with its frame
        a, b = (d["box"][0], d["box"][2]) if d["along"] == "x" else (d["box"][1], d["box"][3])
        return thing(words + " with its frame", a, b, 0, z.DOOR_H, row=row, rule=False)
    return thing(words, *d["clear"], 0, z.DOOR_H, sure=False, row=row, rule=False)


def pieces(room, kind, name, wide, low, high, sure=True, row="low", rule=True, near=None):
    """Furniture from the list of places. near: only what stands close to this point."""
    out = []
    for q in FLAT:
        if q.room == room and q.piece == kind and (near is None or abs(q.x - near[0]) + abs(q.y - near[1]) < 5):
            along = q.x if q.faces in "NS" else q.y
            out.append(thing(name, along - wide / 2, along + wide / 2, low, high, sure, row, rule and not out, (kind,)))
    return out


def picture(name, words, rule=True):
    q = next(p for p in z.PICTURES if p["name"] == name)
    x, y, mid, looks = z.pictures(L)[name]
    rim = z.PICTURE_FRAME["wide"] if q["framed"] else 0
    w, h, along = q["size"][0] / 2 + rim, q["size"][1] / 2 + rim, x if looks in "NS" else y
    return thing(words, along - w, along + w, mid - h, mid + h, row="high", rule=rule, objects=("picture " + name,))


def walls():
    s, yb, ys, sx = L["south"], L["y_big"], L["y_small"], L["short_x"]
    ex, e3, mx, mn, hn, hs = L["ex"], L["e3"], L["meet_x"], L["meet_n"], *L["hall"]
    kit, glass, srv = z.kitchen(L), z.glass_wall(L), z.server_room(L)
    b, f, tv, w, r, u, v = z.BLOCK, z.FRIDGE, z.TV, z.WHITEBOARD, z.SERVER_RACK, z.COOLING_UNIT, z.VENT
    board = lambda room: pieces(room, "whiteboard", "Whiteboard", w["width"], w["above"], w["above"] + w["high"], row="high")
    desk = z.DESK["high"]
    three = [q for q in FLAT if q.room == "office for three" and q.piece == "desk 140"]
    signs = [thing(q["name"], *q["place"], z.SIGN_TOP - z.SIGN_LINE, z.SIGN_TOP, row="high", objects=("sign " + q["name"],))
             for q in z.SIGNS]                                # low: the line on which both names stand
    y1 = kit["block"][3]                                                       # the end at the vent block
    x_hood = (y1 - z.HOOD["width"], y1)
    vx = L["x_wc"] + v["x"]
    return [
        Wall("Big office: the wall with the signs", "S", s, (0, sx), 60, 60, [radiator(1), cooler(0)] + signs),
        Wall("Big office: the glass wall, from the desks", "E", sx, (yb, s), 40, 40,
             [thing("Sliding door", *glass["leaf"], z.GLASS_WALL["under"], z.CEILING - z.GLASS_WALL["bar"] - z.GLASS_WALL["over"], rule=False),
              thing("Glass wall", glass["opening"][1], glass["opening"][3], 0, z.GLASS_WALL["height"], row="high", rule=False)]),
        Wall("Big office: the wall to the small office", "N", yb, (0, sx), 63, 60,
             [radiator(0), door("small office")] + [picture(f"big office {k}", f"Picture {k}", rule=k == 1) for k in (1, 2, 3)]),
        Wall("Kitchen: the kitchen block", "E", L["kx"], (hs, s), 110, 100,
             [thing("Kitchen block", y1 - b, y1, 0, z.WORKTOP, objects=()),
              thing("Wall units", y1 - b + z.FILLER, y1 - b + z.FILLER + 180, *z.UPPER, row="high"),
              thing("Hood", *x_hood, z.HOOD["z"], z.HOOD["top"], row="high", rule=False)]),
        Wall("Kitchen: the wall with the fridge-freezer", "S", s, (sx, L["vent_x"]), 108, 100,
             [thing("Fridge-freezer", kit["fridge"][0], kit["fridge"][2], 0, f["height"])]
             + pieces("plants", "tall plant", "Tall plant", z.TALL_PLANT["pot"], 0, z.TALL_PLANT["high"], sure=False, near=(616, 564))),
        Wall("Small office: the outside wall", "N", 0, (0, z.SIZES["small_w"].now), 150, 150,
             pieces("plants", "low plant", "Low plant", z.LOW_PLANT["pot"], 0, z.LOW_PLANT["high"], sure=False, near=(20, 20))
             + [thing("Desk", q.x - 40, q.x + 40, 0, desk, rule=k == 0, objects=("desk 140",))
                for k, q in enumerate(p for p in FLAT if p.room == "small office" and p.piece == "desk 140")]
             + [picture("small office", "Picture with its frame")]),
        Wall("Small office: the wall to the big office", "S", ys, (0, z.SIZES["small_w"].now), 62, 60,
             [radiator(2), cooler(1), door("small office")]),
        Wall("Hallway: the wall with the picture", "N", hn, (L["mx"], L["mx_e"]), 40, 40,
             [door("bathroom 1", "Door, bathroom 1"), picture("hallway", "Picture")]),
        Wall("Office for three: the long outside wall", "N", 0, (ex, e3), 100, 60,
             [cooler(2)] + board("office for three")
             + pieces("plants", "tall plant", "Tall plant", z.TALL_PLANT["pot"], 0, z.TALL_PLANT["high"], sure=False, near=(1521, 44))),
        Wall("Office for three: the wall with the door", "W", ex, (0, hs), 135, 100,
             [thing("Desk", three[0].y - 70, three[0].y + 70, 0, desk, objects=("desk 140",)), door("office for three"),
              picture("office for three", "Picture")]),
        Wall("Office for three: the wall to the meeting room", "S", hs, (ex, e3), 135, 100,
             [thing("Desk", q.x - 70, q.x + 70, 0, desk, rule=k == 0, objects=("desk 140",)) for k, q in enumerate(three[1:])]),
        Wall("Office for three: the window wall", "E", e3, (0, hs), 150, 80,
             [radiator(3), thing("Window", *L["tw"], z.SILL, z.WINDOW_TOP, row="high")]),
        Wall("Meeting room: the wall to the office for three", "N", mn, (mx, e3), 60, 40,
             board("meeting room")
             + pieces("plants", "low plant", "Low plant", z.LOW_PLANT["pot"], 0, z.LOW_PLANT["high"], sure=False, near=(1545, 320))),
        Wall("Meeting room: the TV wall", "W", mx, (mn, s), 90, 40,
             [thing("Oak slats", L["bath2_wall"], s, 0, z.CEILING, rule=False)]
             + pieces("meeting room", "tv", "TV", tv["width"], tv["above"], tv["above"] + tv["high"], sure=False, row="high")),
        Wall("Meeting room: the long outside wall", "S", s, (mx, e3), 60, 60,
             [cooler(3)] + pieces("meeting room", "sideboard", "Sideboard", z.SIDEBOARD["width"], 0, z.SIDEBOARD["high"])
             + pieces("meeting room", "printer", "Printer", z.PRINTER["width"], z.SIDEBOARD["high"],
                      z.SIDEBOARD["high"] + z.PRINTER["high"], row=None, rule=False)),
        Wall("Meeting room: the window wall", "E", e3, (mn, s), 185, 95,
             [radiator(4), thing("Window", *L["mw"], z.SILL, z.WINDOW_TOP, row="high")]),
        Wall("Server room: the wall with the vent", "N", 34, (L["x_wc"], L["x_wc_e"]), 150, 0,
             [thing("Rack", srv["rack"][0], srv["rack"][2], 0, r["high"], sure=False),
              thing("Cooling unit", srv["unit"][0], srv["unit"][2], 0, u["high"], sure=False),
              thing("Vent", vx - v["plate"] / 2, vx + v["plate"] / 2, v["z"] - v["plate"] / 2, v["z"] + v["plate"] / 2, sure=False, row="high")]),
    ]


def taped():
    """Places where the tape sizes of a room do not add up, so that the model is 1 or 2 off: there the tape is written."""
    n = lambda key: z.SIZES[key].now
    s, hs, mn = L["south"], L["hall"][1], L["meet_n"]
    return {("Meeting room: the TV wall", mn, L["bath2_wall"]): n("passage"),
            ("Meeting room: the window wall", L["mw"][1], s): n("meet_pier_s"),
            ("Office for three: the window wall", L["tw"][1], hs): n("three_pier_s"),
            ("Office for three: the wall with the door", *L["td"]): n("three_door")}


WALLS, TAPED = walls(), taped()
RIGHT = dict(N=1, E=1, S=-1, W=-1)                    # which way along the plan is right, for somebody who looks at the wall


def across(wall, u):
    """From a place along the wall to cm from the left end of its picture."""
    return u - wall.span[0] if RIGHT[wall.looks] > 0 else wall.span[1] - u
