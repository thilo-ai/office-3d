"""The empty flat: walls, doors, windows, floors, and what is already there.

Every function gives back a list of objects in the order in which they appear.
"""
import math

import bpy

from office.mesh import P, Mesh, on_wall, oval
from office.sizes import (BIG_GLASS_TOP, CARPET, CEILING, COOLER_H, COVER_HOLES, DOOR_H, FACADE, LOW_PANE, NARROW_PART, OUTLET,
                          OUTDOOR_UNIT, OUTER_WALL, PARAPET, PLANK, RADIATOR_H, RAILING, SILL,
                          BATHROOM, SIZES, SKIRTING, SLATS, SMALL_GLASS_TOP, TERRACE_DOOR, TILE, TILES, WATER, WINDOW_TOP, fixtures, lamps,
                          layout, openings)

L = layout()
DOORS = openings(L)
FIX = fixtures(L)
LEDGE_H, GLASS_H = BATHROOM["ledge"], BATHROOM["glass"]
WALL, CUT, RENDER = 0, 1, 2


def frame_width(door):
    along = 0 if door["along"] == "x" else 1
    return max(door["clear"][0] - door["box"][along], 0)


def door_top(door):
    return DOOR_H + (frame_width(door) or 6)


# ---- walls ---------------------------------------------------------------------------
def walls(m):
    south, e3 = L["south"], L["e3"]
    boxes = []
    for x0, y0, x1, y1 in L["walls"]:
        if x0 == -170 and x1 > 0:                     # the part beside the terrace is a piece of its own
            boxes += [(x0, y0, -FACADE, y1, 0, CEILING), (-FACADE, y0, x1, y1, 0, CEILING)]
        else:
            boxes.append((x0, y0, x1, y1, 0, CEILING))
    tops = [(None, SMALL_GLASS_TOP), (None, BIG_GLASS_TOP), (SILL, WINDOW_TOP), (SILL, WINDOW_TOP)]
    for (x0, y0, x1, y1), (sill, top) in zip(L["glass"], tops):
        if sill:
            boxes.append((x0, y0, x1, y1, 0, sill))
        boxes.append((x0, y0, x1, y1, top, CEILING))
    for d in DOORS:
        boxes.append((*d["box"], door_top(d), CEILING))

    made = []
    for x0, y0, x1, y1, z0, z1 in boxes:
        pillar = (x0, x1) == (-160, -125)
        out = lambda yes: RENDER if yes else WALL
        me = Mesh("wall", m["pillar" if pillar else "wall"], m["cut"], m["render"])
        beside = x1 <= -FACADE and not pillar
        me.box(x0, y0, z0, x1, y1, z1, [WALL, CUT if z1 == CEILING else WALL,
                                        out(beside or y0 <= -OUTER_WALL), out(beside or y1 >= south + OUTER_WALL),
                                        out(beside or x0 == -FACADE), out(beside or x1 >= e3 + FACADE)])
        made.append((x0 + y0 * 0.4 + (600 if z0 else 0), me.object((x0, y0, z0))))
    return [o for _, o in sorted(made, key=lambda q: q[0])]


def terrace(m):
    """The edge of the terrace: a low wall with a metal cap, and a railing on it."""
    end = L["south"] - 72
    low = Mesh("parapet", m["render"])
    low.box(-172, 0, -30, -160, end, PARAPET)
    cap = Mesh("parapet cap", m["bronze"])
    cap.box(-175, 0, PARAPET, -157, end, PARAPET + 3)
    rail = Mesh("railing", m["bronze"])
    rail.box(-169, 0, RAILING - 5, -163, end, RAILING)
    for y in range(6, int(end), 11):
        rail.box(-166.8, y, PARAPET + 3, -165.2, y + 1.6, RAILING - 5)
    for y in (0, 108, 216, 324, 432, end - 5):
        rail.box(-168.5, y, PARAPET + 3, -163.5, y + 5, RAILING - 5)
    return [q.object((-166, 0, 0)) for q in (low, cap, rail)]


# ---- doors and windows ---------------------------------------------------------------
def door_frames(m):
    made = []
    for d in DOORS:
        x0, y0, x1, y1 = d["box"]
        lengthwise = d["along"] == "x"
        a, b, s0, s1 = (x0, x1, y0, y1) if lengthwise else (y0, y1, x0, x1)
        c0, c1, edge = *d["clear"], 1.2
        wide = max(frame_width(d), 6)
        me = Mesh("frame " + d["name"], m["paint"])

        def part(u0, u1, v0, v1, z0, z1):
            me.box(*((u0, v0, z0, u1, v1, z1) if lengthwise else (v0, u0, z0, v1, u1, z1)))
        if frame_width(d):
            for u0, u1 in ((a, c0), (c1, b)):
                part(u0, u1, s0, s1, 0, DOOR_H)
        part(a, b, s0, s1, DOOR_H, door_top(d))
        for v0, v1 in ((s0 - edge, s0), (s1, s1 + edge)):
            part(c0 - wide, c0, v0, v1, 0, DOOR_H + wide)
            part(c1, c1 + wide, v0, v1, 0, DOOR_H + wide)
            part(c0, c1, v0, v1, DOOR_H, DOOR_H + wide)
        made.append(me.object(((x0 + x1) / 2, (y0 + y1) / 2, 0)))
    return made


def leaf(m, name, width, side, under=0.6):
    """A door leaf along +x of its own space. side: where it swings to, +1 is left. under: free below it."""
    me = Mesh("leaf " + name, m["paint"], m["steel"])
    gap, thick = 0.3, 4
    y0, y1 = (0, thick) if side > 0 else (-thick, 0)      # plan y looks the other way than Blender y
    me.box(gap, y0, under, width - gap, y1, DOOR_H - gap)
    for face, out in ((y0, -1), (y1, 1)):
        x = width - 7
        v = sorted((face, face + out * 1))
        me.box(x - 2.2, v[0], 97, x + 2.2, v[1], 115, 1)
        me.tube([(x, face, 107), (x, face + out * 5, 107), (x - 2, face + out * 5.6, 107),
                 (x - 13, face + out * 5.6, 107)], 0.9, 1)
    return me


ON_CARPET = ("small office", "office for three", "meeting room", "bathroom 2")        # doors over the carpet or its strip


def doors(m, carpet=False):
    """Gives back the leaves with the angle when closed and when open. With the carpet some of them are shorter."""
    made = []
    for d in DOORS:
        c0, c1 = d["clear"]
        halves = [(c0, (c0 + c1) / 2), (c1, (c0 + c1) / 2)] if d["hinge"] == 2 else \
                 [(c0, c1) if d["hinge"] == 0 else (c1, c0)]
        for hinge, end in halves:
            if d["along"] == "x":
                at, shut, swung = (hinge, d["face"]), (end - hinge, 0), (0, d["to"])
            else:
                at, shut, swung = (d["face"], hinge), (0, end - hinge), (d["to"], 0)
            closed = math.atan2(-shut[1], shut[0])
            turn = (math.atan2(-swung[1], swung[0]) - closed + math.pi) % (2 * math.pi) - math.pi
            low = CARPET["high"] + CARPET["door"] if carpet and d["name"] in ON_CARPET else 0.6
            ob = leaf(m, d["name"], abs(end - hinge), 1 if turn > 0 else -1, low).object()
            ob.location = P(*at)
            ob.rotation_euler.z = closed
            ob["wide open"] = closed + turn
            made.append((ob, closed, closed + turn if d["open"] else closed))
    return made


def windows(m):
    """Black frames with glass. Each window is one frame, and one glass that does not make shadows.

    The doors to the terrace open, so each of their leaves is a pair of its own, and its glass hangs on it.
    """
    made = []

    def window(name, box, z0, z1, parts, slide=False, handle=None):
        x0, y0, x1, y1 = box
        inside = x0 < 0                                   # the terrace side; the frame sits outside the middle
        f0 = x0 + 5 if inside else x0 + 8
        fr, gl = Mesh("window " + name, m["black"], m["steel"]), Mesh("glass " + name, m["glass"])
        gl.solid = False
        t = 5

        def bars(me, a0, a1, b0, b1, w, x, thick):
            me.box(x, a0, b0, x + thick, a0 + w, b1)
            me.box(x, a1 - w, b0, x + thick, a1, b1)
            me.box(x, a0 + w, b0, x + thick, a1 - w, b0 + w)
            me.box(x, a0 + w, b1 - w, x + thick, a1 - w, b1)
        bars(fr, y0, y1, z0, z1, t, f0, 8)
        o = ((x0 + x1) / 2, (y0 + y1) / 2, z0)

        def pair(frame, glass, origin, handle_at=None):
            if handle_at:
                hx = f0 + 8.5 if inside else f0 - 0.5
                way, y = 1 if inside else -1, y0 + handle_at * (y1 - y0)
                zc = 105 if z0 == 0 else 150
                frame.tube([(hx, y, zc), (hx + way * 4, y, zc), (hx + way * 4.5, y, zc - 12)], 1.0, 1)
            g = glass.object(origin)
            g.visible_shadow = False
            made.append((frame.object(origin), g))
            return made[-1]
        for i, (a0, a1, b0, b1) in enumerate(parts):
            x = f0 + (4 if slide and i else 0) - 0.5
            a0, a1 = y0 + t - 1 + a0 * (y1 - y0 - 2 * t + 2), y0 + t - 1 + a1 * (y1 - y0 - 2 * t + 2)
            gx = x + 2.5
            one = Mesh(f"door {name}", m["black"], m["steel"]) if inside else fr
            pane = Mesh(f"door glass {name}", m["glass"]) if inside else gl
            pane.solid = False
            bars(one, a0, a1, b0, b1, 6.5, x, 5 if slide else 9)
            pane.quad((gx, a0 + 6, b0 + 6), (gx, a1 - 6, b0 + 6), (gx, a1 - 6, b1 - 6), (gx, a0 + 6, b1 - 6))
            if slide:
                leaf_, clear = pair(one, pane, ((x0 + x1) / 2, (a0 + a1) / 2, z0))
                if i:                                         # it slides to the north, in front of the fixed one
                    leaf_["slides"] = clear["slides"] = (a0 - (y0 + t - 1)) / 100
            elif inside:                                      # hinged at the wall; the first one turns the other way
                for ob in pair(one, pane, (x + 9, (a0, a1)[i], z0), handle if i else None):
                    ob["wide open"] = math.radians(TERRACE_DOOR) * (1, -1)[i]
        if inside:
            made.append((fr.object(o), None))
        else:
            pair(fr, gl, o, handle)

    small, big, three, meet = L["glass"]
    k = NARROW_PART
    lo, hi, mid = 4, SMALL_GLASS_TOP - 4, SILL + LOW_PANE
    window("small office", small, 0, SMALL_GLASS_TOP, [(0, 0.5, lo, hi), (0.5, 1, lo, hi)], handle=0.53)
    window("big office", big, 0, BIG_GLASS_TOP,
           [(0, 0.51, lo, BIG_GLASS_TOP - 4), (0.49, 1, lo, BIG_GLASS_TOP - 4)], slide=True)
    a, b = SILL + 4, WINDOW_TOP - 4
    window("office for three", three, SILL, WINDOW_TOP, [(0, k, a, mid), (0, k, mid, b), (k, 1, a, b)], handle=k)
    window("meeting room", meet, SILL, WINDOW_TOP, [(1 - k, 1, a, mid), (1 - k, 1, mid, b), (0, 1 - k, a, b)],
           handle=1 - k)
    return made


# ---- floors --------------------------------------------------------------------------
def inside(box, x, y):
    return box[0] < x < box[2] and box[1] < y < box[3]


KITCHEN_TILES = [(L["kx"] - TILES, L["kitchen"][0], L["kx"], L["south"]),       # by the kitchen wall: measured
                 (L["short_x"] + SIZES["short_wall_t"].now, L["south"] - SIZES["short_wall_d"].now,
                  L["kx"] - TILES, L["south"])]                                 # in the niche: the photo


class Cells:
    """The plan cut into rectangles by every wall line, each one with the room it belongs to."""
    SEEDS = {"small office": (200, 60), "big office": (200, 400), "WC": (L["x_wc"] + 60, 120),
             "bathroom 1": (L["mx"] + 150, 120), "bathroom 2": (L["mx"] + 150, 480),
             "storage": (L["mx"] + 60, L["meet_n"] + 30), "office for three": (L["ex"] + 200, 150),
             "meeting room": (L["meet_x"] + 200, 450)}
    WET = ("WC", "bathroom 1", "bathroom 2", "storage")

    def __init__(self):
        solid, glass, holes = L["walls"], L["glass"], [d["box"] for d in DOORS]
        lines = solid + glass + holes + KITCHEN_TILES
        self.xs = sorted({round(v, 3) for b in lines for v in (b[0], b[2])})
        self.ys = sorted({round(v, 3) for b in lines for v in (b[1], b[3])})
        self.kind = {}
        for i, j, x, y in self.middles():
            hole = next((d for d in DOORS if inside(d["box"], x, y)), None)
            self.kind[i, j] = "wall" if any(inside(b, x, y) for b in solid) else \
                "glass" if any(inside(b, x, y) for b in glass) else "door " + hole["name"] if hole else None
        for room, (x, y) in self.SEEDS.items():
            todo = [next((i, j) for i, j, _, _ in self.middles()
                         if self.xs[i] <= x < self.xs[i + 1] and self.ys[j] <= y < self.ys[j + 1])]
            while todo:
                c = todo.pop()
                if self.kind.get(c, "wall") is None:
                    self.kind[c] = room
                    todo += [(c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)]

    def middles(self):
        for i in range(len(self.xs) - 1):
            for j in range(len(self.ys) - 1):
                yield i, j, (self.xs[i] + self.xs[i + 1]) / 2, (self.ys[j] + self.ys[j + 1]) / 2

    def rects(self, wanted):
        return [(self.xs[i], self.ys[j], self.xs[i + 1], self.ys[j + 1])
                for i, j, x, y in self.middles() if wanted(self.kind[i, j], x, y)]

    def edges(self, rooms):
        """Where a room meets a wall: (x0, y0, x1, y1, side it looks to, what is there)."""
        found = []
        for (i, j), kind in self.kind.items():
            if kind not in rooms:
                continue
            x0, y0, x1, y1 = self.xs[i], self.ys[j], self.xs[i + 1], self.ys[j + 1]
            for c, seg in (((i, j - 1), (x0, y0, x1, y0, "S")), ((i, j + 1), (x0, y1, x1, y1, "N")),
                           ((i - 1, j), (x0, y0, x0, y1, "E")), ((i + 1, j), (x1, y0, x1, y1, "W"))):
                there = self.kind.get(c, "wall")
                if there not in rooms:
                    found.append((*seg, there or "wall"))
        return found


CELLS = Cells()


class Sheet:
    """A floor that is laid row by row. show(k) with k from 0 to 1 sets how much of it lies."""

    def __init__(self, name, mat, rects, row, z=0.0, by_x=True):
        self.strips = []
        for x0, y0, x1, y1 in rects:
            k = math.floor(y0 / row)
            while k * row < y1:
                a, b = max(y0, k * row), min(y1, (k + 1) * row)
                if b - a > 0.01:
                    self.strips.append((x0, x1, a, b, k))
                k += 1
        self.x0, self.x1 = min(s[0] for s in self.strips), max(s[1] for s in self.strips)
        self.rows = sorted({s[4] for s in self.strips})
        me = Mesh(name, mat)
        me.solid = False
        for x0, x1, a, b, _ in self.strips:
            me.quad((x0, b, z), (x1, b, z), (x1, a, z), (x0, a, z))
        self.object = me.object()
        self.full = [c for v in self.object.data.vertices for c in v.co]
        self.last = 1.0

    def show(self, k):
        k = min(max(k, 0.0), 1.0)
        if k == self.last:
            return
        self.last = k
        co, wide, n = list(self.full), self.x1 - self.x0, len(self.rows)
        late = {r: 0.55 * i / n for i, r in enumerate(self.rows)}
        for i, (x0, x1, _, _, r) in enumerate(self.strips):
            front = self.x0 + wide * min(max((k - late[r]) / 0.45, 0.0), 1.0)
            for v, x in ((0, x0), (1, x1), (2, x1), (3, x0)):
                co[(i * 4 + v) * 3] = min(x, max(x0, front)) / 100
        self.object.data.vertices.foreach_set("co", co)
        self.object.data.update()


def is_tiled(x, y):
    return any(inside(b, x, y) for b in KITCHEN_TILES)


def oak_floors(m):
    big = CELLS.rects(lambda k, x, y: k in ("big office", "door entrance") and not is_tiled(x, y))
    sheets = [Sheet("oak big office", m["oak"], big, PLANK[0])]
    for room in ("small office", "office for three", "meeting room"):
        rects = CELLS.rects(lambda k, x, y: k in (room, "door " + room))
        sheets.append(Sheet("oak " + room, m["oak"], rects, PLANK[0]))
    return sheets


def tile_floors(m):
    sheets = [Sheet("tiles kitchen", m["kitchen_tiles"],
                    CELLS.rects(lambda k, x, y: k == "big office" and is_tiled(x, y)), TILE)]
    for room in Cells.WET:
        rects = CELLS.rects(lambda k, x, y: k in (room, "door " + room))
        sheets.append(Sheet("tiles " + room, m["wet_floor"], rects, TILE))
    return sheets


def terrace_floor(m):
    return Sheet("tiles terrace", m["terrace_tiles"], [(-160, 0, -FACADE, L["south"])], TILE)


def skirtings(m):
    """White, stone, and the part that goes away when the slats come on the TV wall."""
    high, thick = SKIRTING
    white, stone = Mesh("skirting", m["paint"]), Mesh("tile skirting", m["kitchen_skirting"])
    slats = Mesh("skirting behind the slats", m["paint"])
    dry = [r for r in Cells.SEEDS if r not in Cells.WET]
    for x0, y0, x1, y1, looks, there in CELLS.edges(dry):
        glass_door = there == "glass" and x0 < 1
        if there.startswith("door") or glass_door:
            continue
        x, y = (x0 + x1) / 2, (y0 + y1) / 2
        dx, dy = {"S": (0, 1), "N": (0, -1), "E": (1, 0), "W": (-1, 0)}[looks]
        me = stone if is_tiled(x + dx, y + dy) else white
        bx = sorted((x0, x1 + dx * thick)) if dx else (x0, x1)
        by = sorted((y0, y1 + dy * thick)) if dy else (y0, y1)
        if looks == "E" and x0 == L["meet_x"] and y > L["bath2_wall"]:
            me = slats
        elif looks == "N" and x0 == L["meet_x"] and y0 == L["south"]:              # the corner: the slats need their depth
            slats.box(x0, by[0], 0, x0 + SLATS["depth"], by[1], high)
            bx = (x0 + SLATS["depth"] + 0.1, x1)
        me.box(bx[0], by[0], 0, bx[1], by[1], high)
    return [white.object(), stone.object(), slats.object((L["meet_x"], L["south"], 0))]


def wall_tiles(m):
    """Tiles from the floor to the ceiling in the wet rooms. The storage has a skirting only."""
    made = []
    for room in ("WC", "bathroom 1", "bathroom 2"):
        me = Mesh("wall tiles " + room, m["wet_wall"], m["taupe_wall"], m["stone_wall"])
        me.solid = False
        for x0, y0, x1, y1, looks, there in CELLS.edges([room]):
            if there.startswith("door " + room):
                z0 = door_top(next(d for d in DOORS if d["name"] == room))
            else:
                z0 = 0
            x, mat, e = (x0 + x1) / 2, 0, 0.1
            if room == "bathroom 1":
                mat = 2 if looks == "W" else 1 if looks == "N" else 0
            if room == "bathroom 2" and (looks == "E" or x < FIX["shower"][2]):
                mat = 2
            if room == "bathroom 2" and looks in "NS" and x0 < FIX["shower"][2] < x1:
                cut = FIX["shower"][2]
                spans = [(x0, cut, 2), (cut, x1, 0)]
            else:
                spans = [(x0, x1, mat)]
            for a, b, mt in spans:
                if looks == "S":
                    q = [(a, y0 + e), (b, y0 + e)]
                elif looks == "N":
                    q = [(b, y0 - e), (a, y0 - e)]
                elif looks == "E":
                    q = [(x0 + e, y1), (x0 + e, y0)]
                else:
                    q = [(x0 - e, y0), (x0 - e, y1)]
                me.quad((*q[0], z0), (*q[1], z0), (*q[1], CEILING), (*q[0], CEILING), mt)
        made.append(me.object())
    low = Mesh("skirting storage", m["kitchen_skirting"])
    x0, y0, x1, y1 = L["storage"]
    low.box(x0, y0, 0, x0 + 1, y1, 8).box(x1 - 1, y0, 0, x1, y1, 8).box(x0, y1 - 1, 0, x1, y1, 8)
    return made + [low.object()]


# ---- what is already there -------------------------------------------------------------
def toilet(m, name, tank, bowl, to, wall_hung=False):
    """A tank or a flush plate, and a bowl. to: the direction the bowl looks to on the plan."""
    me = Mesh(name, m["ceramic"], m["steel"])
    if not wall_hung:
        me.box(*tank[:2], 38, *tank[2:], 80)
        me.disc((tank[0] + tank[2]) / 2, (tank[1] + tank[3]) / 2, 80, 81, 3, 1, 20)
    cx, cy = (bowl[0] + bowl[2]) / 2, (bowl[1] + bowl[3]) / 2
    rx, ry = (bowl[2] - bowl[0]) / 2, (bowl[3] - bowl[1]) / 2
    bx, by = -to[0], -to[1]                               # towards the wall

    def ring(z, k, back):
        return oval(cx + bx * back, cy + by * back, z, rx * k, ry * k, 36, 2.5)
    foot = [(14, 0.45, 8), (24, 0.72, 5)] if wall_hung else [(0, 0.62, 6), (12, 0.60, 6), (26, 0.78, 3)]
    me.rings([ring(*q) for q in foot] + [ring(37, 0.98, 0), ring(40, 1.0, 0), ring(40.6, 1.0, 0),
                                          ring(43, 1.0, 0), ring(44.5, 0.95, 0), ring(45, 0.8, 0)])
    return me.object((cx, cy, 0), smooth=35)


def basin(m, name, box, mirror):
    """A cabinet with a basin in its top, a tap, and a mirror. mirror: side of the box at the wall."""
    x0, y0, x1, y1 = box
    me = Mesh(name, m["paint"], m["ceramic"], m["steel"], m["mirror"])
    me.box(x0, y0, 28, x1, y1, 80)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    long_x = x1 - x0 > y1 - y0
    rx, ry = (min((x1 - x0) / 2 - 4, 29), (y1 - y0) / 2 - 4) if long_x else ((x1 - x0) / 2 - 4, min((y1 - y0) / 2 - 4, 29))
    r = lambda z, k: oval(cx, cy, z, rx * k, ry * k, 40, 5)
    me.box(x0 - 0.0, y0, 80, x1, y1, 82, 1)
    me.rings([r(82, 1.0), r(92, 1.0), r(92, 0.94), r(84, 0.86), r(83, 0.5)], 1, (False, True))
    if mirror == "N":
        a, b = (cx, y0 + 2.5), (0, 1)
        me.box(x0 + 4, y0 + 0.5, 110, x1 - 4, y0 + 2.5, 190, 3)
    elif mirror == "E":
        a, b = (x1 - 2.5, cy), (-1, 0)
        me.box(x1 - 2.5, cy - 45, 110, x1 - 0.5, cy + 45, 190, 3)
    else:
        a, b = (x0 + 2.5, cy), (1, 0)
        me.box(x0 + 0.5, cy - 35, 110, x0 + 2.5, cy + 35, 190, 3)
    me.tube([(a[0], a[1], 92), (a[0], a[1], 108), (a[0] + b[0] * 5, a[1] + b[1] * 5, 111),
             (a[0] + b[0] * 14, a[1] + b[1] * 14, 109)], 1.3, 2, 10)
    return me.object((cx, cy, 0), smooth=35)


def wc(m):
    """The WC as found. In the finished office a server room is there instead."""
    return [basin(m, "WC cabinet", FIX["wc_cabinet"], "W"), toilet(m, "WC toilet", FIX["wc_tank"], FIX["wc_bowl"], (0, 1))]


def bathtub(m):
    x0, y0, x1, y1 = FIX["bathtub"]
    a0, b0, a1, b1 = FIX["bathtub_inside"]
    cx, cy, ix, iy = (x0 + x1) / 2, (y0 + y1) / 2, (a0 + a1) / 2, (b0 + b1) / 2
    tub = Mesh("bathtub", m["ceramic"], m["steel"])
    out = lambda z: oval(cx, cy, z, (x1 - x0) / 2, (y1 - y0) / 2, 48, 30)
    inn = lambda z, k: oval(ix, iy, z, (a1 - a0) / 2 * k, (b1 - b0) / 2 * k, 48, 6)
    tub.rings([out(0), out(56), inn(56, 1), inn(53, 0.98), inn(20, 0.86), inn(15, 0.76)])
    wx = x1 - 1
    tub.tube([(wx, cy, 75), (wx - 6, cy, 75)], 1.5, 1).tube([(wx - 6, cy - 13, 75), (wx - 6, cy + 13, 75)], 2.2, 1, 12)
    tub.tube([(wx - 6, cy, 75), (wx - 14, cy, 72)], 1.4, 1)
    tub.tube([(wx - 5, cy + 30, 122), (wx - 8, cy + 30, 128)], 4.5, 1, 14)
    tub.tube([(wx - 5, cy + 30, 122), (wx - 6, cy + 27, 98), (wx - 9, cy + 16, 66), (wx - 7, cy + 5, 66), (wx - 6, cy, 73)], 0.7, 1)
    return tub.object((cx, cy, 0), smooth=35)


def towel_radiator(m):
    """Between the door and the bathtub, on the south wall."""
    tx0 = next(d for d in DOORS if d["name"] == "bathroom 1")["box"][2] + 5
    tx1, ty = FIX["bathtub"][0] - 3, L["bath1_s"]
    tr = Mesh("towel radiator", m["paint"])
    for x in (tx0, tx1):
        tr.tube([(x, ty - 6, 75), (x, ty - 6, 195)], 1.5, 0, 10)
    for k in range(17):
        z = 80 + k * 7 - (0 if k % 6 else 2)
        tr.tube([(tx0, ty - 7, z), (tx1, ty - 7, z)], 1.0)
    return tr.object(((tx0 + tx1) / 2, ty, 75), smooth=35)


def hung_toilet(m):
    """Bathroom 2: the ledge with the flush plate, and the toilet that hangs on it."""
    l, bowl = FIX["bath2_ledge"], FIX["bath2_bowl"]
    ledge = Mesh("bathroom 2 ledge", m["taupe_wall"], m["plastic"])
    ledge.box(*l[:2], 0, *l[2:], LEDGE_H)
    c = (bowl[0] + bowl[2]) / 2
    ledge.box(c - 12, l[1] - 1, 88, c + 12, l[1], 104, 1)
    return [ledge.object(((l[0] + l[2]) / 2, l[3], 0)),
            toilet(m, "bathroom 2 toilet", None, (bowl[0], bowl[1], bowl[2], l[1]), (0, -1), True)]


def shower(m):
    """The rain shower with its drain, and the fixed glass."""
    sx0, sy0, sx1, sy1 = FIX["shower"]
    sh = Mesh("shower", m["steel"], m["dark"])
    mid = (sx0 + sx1) / 2
    sh.tube([(mid, sy1 - 4, 105), (mid, sy1 - 4, 212), (mid, sy1 - 8, 217), (mid, sy1 - 40, 217)], 1.1, 0, 10)
    sh.disc(mid, sy1 - 40, 213, 215, 12)
    sh.tube([(mid - 13, sy1 - 5, 105), (mid + 13, sy1 - 5, 105)], 2.2, 0, 12)
    sh.tube([(mid + 1, sy1 - 7, 165), (mid + 1, sy1 - 12, 172)], 4.5, 0, 14)
    sh.box(sx0 + 8, sy1 - 14, 0.1, sx1 - 8, sy1 - 7, 0.4, 1)
    sh.tube([(sx0, sy0 + 112, 208), (sx1, sy0 + 112, 208)], 0.9)
    made = [sh.object((mid, sy1, 0), smooth=35)]
    gx, g0, _, g1 = FIX["shower_glass"]
    pane = Mesh("shower glass", m["glass"], m["steel"])
    pane.box(gx - 0.4, g0, 1, gx + 0.4, g1, GLASS_H).box(gx - 1, g0, 0, gx + 1, g1, 1.5, 1)
    p = pane.object((gx, g0, 0))
    p.visible_shadow = False
    return made + [p]


def basins(m):
    """The basin in bathroom 1 and the one in bathroom 2."""
    return basin(m, "bathroom 1 basin", FIX["bath1_basin"], "N"), basin(m, "bathroom 2 cabinet", FIX["bath2_cabinet"], "E")


def standing_toilet(m):
    return toilet(m, "bathroom 1 toilet", FIX["bath1_tank"], FIX["bath1_bowl"], (1, 0))


def bathrooms(m):
    first, second = standing_toilet(m), basins(m)
    return [first, second[0], bathtub(m), towel_radiator(m), *hung_toilet(m), second[1], *shower(m)]


def storage(m):
    x0, y0, x1, y1 = FIX["boiler"]
    b = Mesh("boiler", m["ceramic"], m["dark"], m["steel"])
    b.box(x0, y0, 130, x1, y1, 232)
    boiler = b.object((x0, y1, 130), round_edges=3, smooth=40)
    s = Mesh("boiler connections", m["plastic"], m["steel"], m["dark"])
    s.box(x0 + 1, y0 - 0.2, 133, x1 - 1, y0, 135, 2)
    for x in (x0 + 8, x1 - 14, x1 - 8):
        s.tube([(x, y1 - 12, 131), (x, y1 - 12, 124), (x, y1, 122)], 1.2, 1)
    for k in range(3):
        s.box(x1 + 8 + k * 10, y1 - 1, 120, x1 + 16 + k * 10, y1, 128)
    s.box(x1 + 20, y1 - 32, 0.1, x1 + 32, y1 - 20, 0.6, 2)
    return [boiler, s.object((x0, y1, 100), smooth=35)]


def cabinets(m):
    """The electrical cabinets and the white cabinet, on the wall between the entrance and bathroom 1."""
    x = L["kx"]
    me = Mesh("cabinets hallway", m["paint"], m["dark"])
    me.box(x - 9, 40, 200, x, 74, 250).box(x - 9.6, 43, 204, x - 9, 71, 247, 1)
    me.box(x - 12, 88, 198, x, 118, 250)
    me.box(x - 17, 58, 8, x, 118, 52).box(x - 19, 56, 0, x, 120, 8).box(x - 18, 57, 52, x, 119, 54)
    return [me.object((x, 80, 0))]


def radiators(m):
    made = []
    for (box, looks), (z0, z1) in zip(FIX["radiators"], RADIATOR_H):
        x0, y0, x1, y1 = box
        along = x1 - x0 if looks in "NS" else y1 - y0
        me = Mesh("radiator", m["paint"], m["steel"])
        me.place = on_wall(*{"S": (x0, y0), "N": (x0, y1), "W": (x1, y0), "E": (x0, y0)}[looks], looks)
        n = round(along / 8)
        w = along / n
        for k in range(n):
            me.box(k * w + 0.25, 7.2, z0 + 1, (k + 1) * w - 0.25, 9, z1)
            me.box(k * w + 1.2, 2.2, z0 + 3, (k + 1) * w - 1.2, 7.2, z1 - 1)
        for z in (z0 + 4, z1 - 4):
            me.tube([(0, 5, z), (along, 5, z)], 2.0, 0, 10)
        me.tube([(-6, 5, z1 - 4), (0, 5, z1 - 4)], 2.2, 0, 12)
        for u in (3, 8):
            me.tube([(u, 5, z0 + 4), (u, 5, 0)], 0.9, 1)
        made.append(me.object(((x0 + x1) / 2, (y0 + y1) / 2, 0), smooth=35))
    return made


def coolers(m):
    """Indoor units: a rounded body with a dark slot at the bottom."""
    made, (z0, z1) = [], COOLER_H
    for box, looks in FIX["coolers"]:
        x0, y0, x1, y1 = box
        along, deep = (x1 - x0, y1 - y0) if looks in "NS" else (y1 - y0, x1 - x0)
        me = Mesh("air conditioner", m["plastic"], m["dark"])
        me.place = on_wall(*{"S": (x0, y0), "N": (x0, y1), "W": (x1, y0), "E": (x0, y0)}[looks], looks)
        side = [(0, z0 + 3), (0, z1), (deep - 5, z1), (deep - 1.5, z1 - 1.5), (deep, z1 - 5), (deep, z0 + 9),
                (deep - 1.5, z0 + 5), (deep - 6, z0 + 1), (deep - 10, z0), (4, z0)]
        me.rings([[(u, d, z) for d, z in side] for u in (0, along)])
        me.rings([[(u, d, z) for d, z in ((deep - 1.2, z0 + 5), (deep - 0.8, z0 + 5.8), (deep - 5.6, z0 + 0.8),
                                          (deep - 6, z0 + 0.6))] for u in (4, along - 4)], 1)
        made.append(me.object(((x0 + x1) / 2, (y0 + y1) / 2, z0), smooth=30))
    return made


def outdoor_unit(m):
    """The unit on the north wall of the terrace, and the closed black cover that hides it."""
    x0, y0, x1, y1 = FIX["outdoor_unit"]
    z0, z1 = OUTDOOR_UNIT, OUTDOOR_UNIT + 58
    u = Mesh("outdoor unit", m["plastic"], m["dark"])
    u.box(x0 + 9, y0 + 4, z0, x1 - 9, y0 + 36, z1)
    cx = x0 + 38
    n, my = 40, y0 + 36.3
    u.rings([[(cx + r * math.cos(2 * math.pi * k / n), y, z0 + 29 + r * math.sin(2 * math.pi * k / n))
              for k in range(n)] for y, r in ((my - 0.6, 24), (my, 24))], 1)
    c = Mesh("cover", m["cover"], m["hole"])
    a, b, e = z0 - 4, z1 + 6, 0.5                             # closed on all sides, edges a little proud
    c.box(x0 + e, y0 + e, a + e, x1 - e, y1 - e, b - e)
    c.box(x0 - 0.5, y0, b - 1.5, x1 + 0.5, y1 + 0.5, b)
    for x in (x0, x1 - 3):
        c.box(x, y0, a, x + 3, y0 + 3, b - 1.5).box(x, y1 - 3, a, x + 3, y1, b - 1.5)
        c.box(x, y0 + 3, a, x + 3, y1 - 3, a + 3)
    c.box(x0 + 3, y1 - 3, a, x1 - 3, y1, a + 3)
    h, out = COVER_HOLES, 0.08                                # the holes are black, so nothing shows through
    faces = [(x1 - x0, lambda q, z: (x0 + q, y1 - e + out, z)),
             (y1 - y0, lambda q, z: (x0 + e - out, y0 + q, z)), (y1 - y0, lambda q, z: (x1 - e + out, y0 + q, z))]
    rows = int((b - a - 7) / h["rows"])
    for wide, at in faces:
        n = int((wide - 9) / h["across"])
        for r in range(rows):
            z = (a + 3 + b - 1.5) / 2 + (r - (rows - 1) / 2) * h["rows"]
            for k in range(n):
                q = wide / 2 + (k - (n - 1) / 2) * h["across"]
                c.quad(at(q - h["bottom"] / 2, z - h["high"] / 2), at(q + h["bottom"] / 2, z - h["high"] / 2),
                       at(q + h["top"] / 2, z + h["high"] / 2), at(q - h["top"] / 2, z + h["high"] / 2), 1)
    o = ((x0 + x1) / 2, y0, z0)
    return [u.object(o, smooth=35), c.object(o)]


def small_things(m):
    """Sockets, switches, the vent pipe and the water connections. Places read from the photos."""
    s, kx = L["south"], L["kx"]
    me = Mesh("sockets", m["plastic"], m["dark"], m["steel"])

    def plate(x, y, looks, z, w=8, hole=True):
        me.place = on_wall(x, y, looks)
        me.box(-w / 2, 0, z - 4, w / 2, 1, z + 4)
        if hole:
            for u in ([0] if w < 10 else [-w / 4, w / 4]):
                me.rings([[(a, d, z + b) for a, b, _ in oval(u, 0, 0, 2.1, 2.1, 16)] for d in (0.9, 1.1)], 1)
        me.place = None
    niche = L["vent_x"]
    for back, z in ((52, 162), (188, 111), (88, 27)):
        plate(niche - back, s, "N", z)
    plate(215, L["y_big"], "S", 110, 16)
    plate(290, L["y_big"], "S", 112, hole=False)
    plate(300, 0, "S", 30, 16)
    plate(L["ex"] + 330, 0, "S", 73, hole=False)                 # from the photo, with the sill of 61 as the scale
    plate(L["ex"] + 330, 0, "S", 30, 16)
    plate(L["meet_x"] + 330, s, "N", 100, hole=False)
    plate(L["meet_x"] + 330, s, "N", 30, 16)
    o, r0, r1 = OUTLET, OUTLET["inner"], OUTLET["outer"]
    ring = lambda r, x: [(x, s - o["back"] + a, o["z"] + b) for a, b, _ in oval(0, 0, 0, r, r, 28)]
    end = niche - o["proud"]
    me.rings([ring(r1, niche), ring(r1, end), ring(r0, end), ring(r0, niche - 1)], 0, (False, False))
    me.rings([ring(r0, niche - 1), ring(r0, niche - 0.9)], 1)
    for w in WATER:
        me.tube([(kx, L["kitchen"][0] + w, 55), (kx - 4, L["kitchen"][0] + w, 55)], 1.6, 2, 12)
    return [me.object(smooth=35)]


# ---- ceiling and light -----------------------------------------------------------------
def ceilings(m):
    """Seen from below only: from above one can look into the rooms."""
    s, e = L["south"], L["e3"] + FACADE
    made = []
    for name, mat, x0, x1 in (("ceiling", "ceiling", -FACADE, e), ("terrace ceiling", "soffit", -175, -FACADE)):
        me = Mesh(name, m[mat])
        me.solid = False
        me.quad((x0, 0, CEILING), (x1, 0, CEILING), (x1, s, CEILING), (x0, s, CEILING))
        made.append(me.object())
    return made


def ceiling_lights(m, watts):
    """A flat round lamp and a light under it, for every place in the list of sizes."""
    made = []
    for i, (x, y) in enumerate(lamps(L)):
        r = 20 if i < 8 else 13
        me = Mesh("lamp", m["plastic"], m["lamp"])
        me.disc(x, y, CEILING - 6, CEILING - 0.2, r, 0, 40).disc(x, y, CEILING - 6.6, CEILING - 6, r - 1, 1, 40)
        body = me.object((x, y, CEILING), smooth=35)
        body.visible_shadow = False
        li = bpy.data.lights.new("lamp light", "AREA")
        li.shape, li.size, li.color = "DISK", 2 * r / 100, (1.0, 0.965, 0.92)
        li.energy = watts if i < 8 else watts * 0.5
        lo = bpy.data.objects.new("lamp light", li)
        lo.location = P(x, y, CEILING - 8)
        body.users_collection[0].objects.link(lo)
        made.append((body, lo, li.energy))
    return made
