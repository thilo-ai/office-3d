"""The kitchen block and the fridge-freezer, from the drawing in the kitchen order.

Every function gives back a list of objects in the order in which they appear.
"""
import math

from office.flat import L
from office.mesh import Mesh, bends, on_wall, oval
from office.sizes import (BLOCK, FILLER, FRIDGE, HANDLE, HANDLE_DOWN, HANDLE_UP, HOB, HOOD, OUTLET,
                          OVEN, OVEN_TOP, OVEN_WINDOW, PIPE, PLINTH, SINK, TAP, UNIT_D, UNITS, UPPER, UPPER_D,
                          WORKTOP, WORKTOP_T, kitchen)

PLACE = kitchen(L)
FRONT = UNIT_D - 1                  # the fronts end 1 behind the edge of the worktop
THICK, JOINT = 1.9, 0.15            # a front, and half of the joint between two fronts
UNDER = WORKTOP - WORKTOP_T
LEFT = {}                           # left edge of every unit
_u = FILLER
for _name, _wide in UNITS:
    LEFT[_name] = _u
    _u += _wide
WIDE = dict(UNITS)
BASIN = (LEFT["sink"] + (WIDE["sink"] - SINK["width"]) / 2, (UNIT_D - SINK["depth"]) / 2)   # corner of the sink


def on_block(name, *materials):
    """A mesh in the coordinates of the drawing: u from the left end, d out of the wall, z up."""
    me = Mesh(name, *materials)
    me.place = on_wall(PLACE["block"][2], PLACE["block"][1], "W")
    return me


def done(me, u, d, z, **kw):
    return me.object(me.place(u, d, z), **kw)


def frame(me, outer, hole, z0, z1, mat=0):
    """A flat plate with a rectangular hole."""
    u0, u1, d0, d1 = outer
    a0, a1, b0, b1 = hole
    for q in ((u0, d0, a0, d1), (a1, d0, u1, d1), (a0, d0, a1, b0), (a0, b1, a1, d1)):
        me.box(q[0], q[1], z0, q[2], q[3], z1, mat)


def handle(me, u, z, d, mat):
    """A short metal bar on two feet. u is its middle, z its lower edge."""
    wide, high = HANDLE
    me.box(u - wide / 2, d + 2, z, u + wide / 2, d + 3, z + high, mat)
    for a in (u - wide / 2 + 1, u + wide / 2 - 2):
        me.box(a, d, z + 0.3, a + 1, d + 2, z + high - 0.3, mat)


def front(m, name, u0, u1, z0, z1, grip=True):
    me = on_block("front " + name, m["tortora"], m["steel"])
    me.box(u0 + JOINT, FRONT - THICK, z0 + JOINT, u1 - JOINT, FRONT, z1 - JOINT)
    if grip:
        handle(me, (u0 + u1) / 2, z1 - HANDLE_UP - HANDLE[1], FRONT, 1)
    return done(me, (u0 + u1) / 2, FRONT, (z0 + z1) / 2)


def hole():
    """The hole for the basin in the sink and in the worktop: u0, u1, d0, d1."""
    a, b, c, d = SINK["basin"]
    return BASIN[0] + a, BASIN[0] + b, BASIN[1] + c, BASIN[1] + d


def plinth(m):
    me = on_block("plinth", m["fango"])
    me.box(0, 0, 0, BLOCK, UNIT_D - 8, PLINTH)
    return [done(me, BLOCK / 2, 0, 0)]


def bodies(m):
    """The filler strip and the four units without their fronts."""
    me = on_block("filler", m["tortora"])
    me.box(0, 0, PLINTH, FILLER - JOINT, FRONT, UNDER)
    made = [done(me, 0, 0, PLINTH)]
    for name, wide in UNITS:
        u = LEFT[name]
        top = {"oven": OVEN_TOP - WORKTOP_T, "sink": UNDER - 20}.get(name, UNDER)     # room for the basin
        me = on_block("body " + name, m["fango"])
        deep = FRONT - THICK - 0.1
        me.box(u, 0, PLINTH, u + wide, deep, top)
        if top < UNDER:                                       # a rail behind the front, before the basin
            me.box(u, deep - 2, top, u + wide, deep, UNDER)
        made.append(done(me, u + wide / 2, 0, PLINTH))
    return made


def worktops(m):
    u, end = LEFT["oven"], LEFT["dishwasher"]
    low, high = on_block("worktop", m["worktop"]), on_block("worktop oven", m["worktop"])
    frame(low, (end, BLOCK, 0, UNIT_D), hole(), UNDER, WORKTOP)
    high.box(u, 0, OVEN_TOP - WORKTOP_T, end, UNIT_D, OVEN_TOP)
    return [done(low, (end + BLOCK) / 2, 0, UNDER), done(high, (u + end) / 2, 0, OVEN_TOP)]


def fronts(m):
    """From left to right: the oven with its two panels, dishwasher, sink, three drawers."""
    u, wide = LEFT["oven"], WIDE["oven"]
    z0, z1 = OVEN
    a0, a1, b0, b1 = OVEN_WINDOW
    oven = on_block("oven", m["oven"], m["oven_window"], m["steel"])
    oven.box(u + JOINT, FRONT - THICK, z0 + JOINT, u + wide - JOINT, FRONT + 0.6, z1 - JOINT)
    oven.box(u + a0, FRONT, b0, u + a1, FRONT + 0.8, b1, 1)
    handle(oven, u + wide / 2, z1 - HANDLE_UP - HANDLE[1], FRONT + 0.6, 2)
    made = [front(m, "below the oven", u, u + wide, PLINTH, z0, False),
            done(oven, u + wide / 2, FRONT, z0),
            front(m, "above the oven", u, u + wide, z1, OVEN_TOP - WORKTOP_T, False)]
    for name in ("dishwasher", "sink"):
        made.append(front(m, name, LEFT[name], LEFT[name] + WIDE[name], PLINTH, UNDER))
    u, step = LEFT["drawers"], (UNDER - PLINTH) / 3
    for k in range(3):
        made.append(front(m, f"drawer {k + 1}", u, u + WIDE["drawers"], PLINTH + k * step, PLINTH + (k + 1) * step))
    return made


def sink(m):
    u0, d0 = BASIN
    u1, d1, top = u0 + SINK["width"], d0 + SINK["depth"], WORKTOP + SINK["high"]
    me = on_block("sink", m["brushed"], m["dark"])
    a0, a1, b0, b1 = hole()
    frame(me, (u0, u1, d0, d1), (a0, a1, b0, b1), WORKTOP, top)
    cu, cd, ru, rd = (a0 + a1) / 2, (b0 + b1) / 2, (a1 - a0) / 2, (b1 - b0) / 2
    ring = lambda z, k, sq: oval(cu, cd, z, ru * k, rd * k, 40, sq)
    me.rings([ring(top, 1.0, 40), ring(top - 1, 0.99, 14), ring(top - 14, 0.94, 9), ring(top - 17, 0.8, 6)],
             0, (False, True))
    me.disc(cu, cd, top - 17, top - 16.7, 4, 1, 24)
    for k in range(5):                                        # the drainer
        u = a1 + 5 + k * 2.3
        me.box(u, b0 + 2, top, u + 0.8, b1 - 1, top + 0.1)
    return done(me, (u0 + u1) / 2, (d0 + d1) / 2, WORKTOP, smooth=35)


def tap(m):
    """Drawn with the spout to the left. It is turned to the front, so that it reaches the basin."""
    u, d, z = LEFT["sink"] + TAP["u"], BASIN[1] + 5, WORKTOP + SINK["high"]
    top, r = WORKTOP + TAP["high"], 2.0
    a, b = -TAP["side"] / TAP["reach"], math.sqrt(1 - (TAP["side"] / TAP["reach"]) ** 2)
    line = [(0, z), (0, top - r), (0.3 * r, top - 0.3 * r), (r, top), (TAP["reach"] - r, top),
            (TAP["reach"] - 0.3 * r, top - 0.3 * r), (TAP["reach"], top - r), (TAP["reach"], top - TAP["end"])]
    me = on_block("tap", m["steel"])
    me.tube([(u + a * q, d + b * q, h) for q, h in line], 1.1, 0, 14)
    me.disc(u, d, z, z + 5, 2.2, 0, 24)
    me.tube([(u + 2, d, z + 3.4), (u + 8, d, z + 5)], 0.6, 0, 10)
    return done(me, u, d, z, smooth=40)


def hob(m):
    u0 = LEFT["drawers"] + (WIDE["drawers"] - HOB["width"]) / 2
    d0, top = (UNIT_D - HOB["depth"]) / 2, WORKTOP + HOB["high"]
    me = on_block("hob", m["oven"], m["marks"])
    me.box(u0, d0, WORKTOP, u0 + HOB["width"], d0 + HOB["depth"], top)
    for u, d, r in ((18, 15, 9), (18, 37, 7.5), (52, 15, 7.5), (52, 37, 10.5)):
        ring = lambda k: oval(u0 + u, d0 + d, top + 0.03, k, k, 48)
        me.rings([ring(r), ring(r - 0.35)], 1, (False, False))
    return done(me, u0 + HOB["width"] / 2, UNIT_D / 2, WORKTOP)


def uppers(m):
    made, (z0, z1) = [], UPPER
    for name in ("oven", "dishwasher", "sink"):
        u, wide = LEFT[name], WIDE[name]
        me = on_block("upper unit over " + name, m["fango"], m["tortora"], m["steel"])
        me.box(u, 0, z0, u + wide, UPPER_D - THICK - 0.1, z1)
        me.box(u + JOINT, UPPER_D - THICK, z0, u + wide - JOINT, UPPER_D, z1, 1)
        handle(me, u + wide / 2, z0 + HANDLE_DOWN, UPPER_D, 2)
        made.append(done(me, u + wide / 2, 0, z0))
    return made


def hood(m):
    h, u0 = HOOD, LEFT["drawers"]
    c, z, deep = u0 + h["width"] / 2, h["z"], h["depth"]
    me = on_block("hood", m["brushed"], m["dark"])
    me.box(u0, 0, z, u0 + h["width"], deep, z + h["lip"])
    me.box(u0 + 8, 6, z - 0.1, u0 + h["width"] - 8, deep - 8, z + 0.5, 1)
    ring = lambda w, d, high: [(c - w / 2, 0, high), (c + w / 2, 0, high), (c + w / 2, d, high), (c - w / 2, d, high)]
    me.rings([ring(h["cone"][0], h["cone_depth"][0], z + h["lip"]), ring(h["cone"][1], h["cone_depth"][1], h["cone_top"])])
    me.box(c - h["chimney"] / 2, 0, h["cone_top"], c + h["chimney"] / 2, h["cone_depth"][1] - 3, h["top"])
    return done(me, c, 0, z)


def pipe(m):
    """From the top of the hood, along the vent block under the ceiling, and into its round outlet."""
    p, o = PIPE, OUTLET
    x = PLACE["block"][2] - (HOOD["cone_depth"][1] - 3) / 2          # the middle of the chimney
    y = PLACE["block"][1] + LEFT["drawers"] + HOOD["width"] / 2
    y1, x1, y2 = PLACE["block"][3] - p["beside"], L["vent_x"] - p["out"], L["south"] - o["back"]
    line = bends([(x, y, HOOD["top"] - 1), (x, y, p["z"]), (x, y1, p["z"]), (x1, y1, p["z"]), (x1, y2, p["z"]),
                  (x1, y2, o["z"]), (L["vent_x"] - 1, y2, o["z"])], p["bend"])
    me = Mesh("pipe", m["steel"])
    me.tube(line, p["r"], 0, 28)
    me.disc(x, y, HOOD["top"], HOOD["top"] + 1.5, p["r"] + 1, 0, 32)
    return me.object((x, y, HOOD["top"]), smooth=40)


def fridge(m):
    """Looks to the north. The place of the screen is from the photo of the fridge."""
    x0, y0, x1, y1 = PLACE["fridge"]
    f = FRIDGE
    me = Mesh("fridge", m["brushed"], m["dark"], m["oven"])
    me.place = lambda u, d, z: (x1 - u, y1 - d, z)            # u from the left, as one stands in front of it
    door = f["depth"] - 6
    me.box(0, 0, 1.5, f["width"], door - 0.6, f["height"], 0)
    me.box(2, 2, 0, f["width"] - 2, door - 2, 1.5, 1)
    me.box(0.6, door - 0.6, 2, f["width"] - 0.6, door, f["height"] - 0.6, 1)
    me.box(0, door, 1.5, f["width"], f["depth"], f["split"] - 0.4, [0, 1, 0, 0, 0, 0])          # dark inside the joint
    me.box(0, door, f["split"] + 0.4, f["width"], f["depth"], f["height"], [1, 0, 0, 0, 0, 0])
    a0, a1, b0, b1 = f["screen"]
    me.box(a0, f["depth"] - 0.5, b0, a1, f["depth"] + 0.1, b1, 2)
    return me.object(((x0 + x1) / 2, (y0 + y1) / 2, 0))


def make(m):
    return dict(plinth=plinth(m), bodies=bodies(m), worktops=worktops(m), fronts=fronts(m),
                top=[sink(m), tap(m), hob(m)], uppers=uppers(m), hood=[hood(m), pipe(m)], fridge=[fridge(m)])
