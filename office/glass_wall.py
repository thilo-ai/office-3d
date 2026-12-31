"""The glass wall with a sliding door, between the kitchen and the desks.

One black frame from wall to wall and from floor to ceiling. The leaf hangs from the top bar,
so there is no rail on the floor of the doorway.
"""
from office.flat import L
from office.mesh import Mesh
from office.sizes import GLASS_WALL, glass_wall

PLACE = glass_wall(L)
BAR, TOP = GLASS_WALL["bar"], GLASS_WALL["height"]
TRAVEL = PLACE["travel"] / 100      # metres the leaf slides to the south when it opens


def pane(m, name, x, y0, y1, z0, z1, origin):
    """Clear glass that does not make shadows, like the windows."""
    me = Mesh(name, m["glass"])
    me.solid = False
    me.quad((x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1))
    ob = me.object(origin)
    ob.visible_shadow = False
    return ob


def posts():
    """The north edge of every upright bar of the fixed part: at the door, between the panes, at the short wall."""
    first, last, n = PLACE["post"], PLACE["opening"][3] - BAR, GLASS_WALL["panes"]
    return [first + (last - first) * k / n for k in range(n + 1)]


def frame(m):
    """First the outer frame, then the bars of the fixed part."""
    (_, y0, _, y1), (a, b), (f0, f1) = PLACE["opening"], PLACE["frame"], PLACE["fixed_x"]
    middle = ((a + b) / 2, (y0 + y1) / 2, 0)
    outer = Mesh("glass wall frame", m["black"])
    outer.box(a, y0, 0, b, y0 + BAR, TOP)
    outer.box(a, y1 - BAR, 0, b, y1, TOP)
    outer.box(a, y0 + BAR, TOP - BAR, b, y1 - BAR, TOP)
    bars = Mesh("glass wall bars", m["black"])
    ys = posts()
    for y in ys[:-1]:
        bars.box(f0, y, 0, f1, y + BAR, TOP - BAR)
    for y, after in zip(ys, ys[1:]):
        bars.box(f0, y + BAR, 0, f1, after, BAR)
    return [outer.object(middle), bars.object(middle)]


def panes(m):
    x, ys = sum(PLACE["fixed_x"]) / 2, posts()
    return [pane(m, f"glass wall pane {k + 1}", x, y + BAR, after, BAR, TOP - BAR, (x, (y + after + BAR) / 2, 0))
            for k, (y, after) in enumerate(zip(ys, ys[1:]))]


def door(m):
    """The leaf, closed: its frame with the handle, and its glass. Both move together."""
    (x0, x1), (y0, y1) = PLACE["leaf_x"], PLACE["leaf"]
    z0, z1 = GLASS_WALL["under"], TOP - BAR - GLASS_WALL["over"]
    h0, h1 = GLASS_WALL["handle"]
    origin = ((x0 + x1) / 2, (y0 + y1) / 2, 0)
    me = Mesh("glass wall door", m["black"], m["steel"])
    me.box(x0, y0, z0, x1, y0 + BAR, z1)
    me.box(x0, y1 - BAR, z0, x1, y1, z1)
    me.box(x0, y0 + BAR, z0, x1, y1 - BAR, z0 + BAR)
    me.box(x0, y0 + BAR, z1 - BAR, x1, y1 - BAR, z1)
    y = y0 + BAR / 2
    me.box(x0 - 4, y - 0.8, h0, x0 - 2.8, y + 0.8, h1, 1)            # a bar on the side of the desks
    for z in (h0 + 3, h1 - 4.2):
        me.box(x0 - 2.8, y - 0.5, z, x0, y + 0.5, z + 1.2, 1)
    me.box(x1, y - 1, h0 + 10, x1 + 0.1, y + 1, h1 - 10, 1)          # flat on the other side: it passes the fixed glass
    return [me.object(origin),
            pane(m, "glass wall door pane", origin[0], y0 + BAR, y1 - BAR, z0 + BAR, z1 - BAR, origin)]


def slide_door(parts, k):
    """0 is closed, 1 is open."""
    for ob in parts:
        ob.location.y = -sum(PLACE["leaf"]) / 200 - TRAVEL * k


def make(m):
    return dict(frame=frame(m), panes=panes(m), door=door(m))
