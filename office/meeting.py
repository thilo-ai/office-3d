"""The meeting table, the sideboard, the printer, the whiteboard and the TV, and the bar table.

Every one is made around the middle of its place: x to the right, y to the front, z up.
"""
import math

import bpy

from office.desks import fix
from office.mesh import P, TAG, Mesh, rounded
from office.sizes import BAR_TABLE, MEETING_TABLE, PRINTER, SIDEBOARD, TV, WHITEBOARD


ENDS = [0, 0, 0, 0, 1, 1]            # an oak board with grain along x: its ends get the grain along their own length


def meeting_table(m):
    """Always extended: the leaf lies in the middle. One wide column on a plate."""
    q = MEETING_TABLE
    w, d, high, t, leaf = q["width"] / 2, q["depth"] / 2, q["high"], q["thick"], q["leaf"] / 2
    bw, bd, bt = q["base"]
    cw, cd = (k / 2 for k in q["column"])
    under = high - t
    base = Mesh("meeting table base", m["light_oak_x"], m["light_oak_y"])
    base.box(-bw / 2, -bd / 2, 0.4, bw / 2, bd / 2, bt + 0.4, ENDS)
    feet = Mesh("meeting table feet", m["rubber"])
    for x in (-1, 1):
        for y in (-1, 1):
            feet.disc(x * (bw / 2 - 5), y * (bd / 2 - 5), 0, 0.4, 2, 0, 20)
    made = [base.object((0, 0, 0), round_edges=0.1, smooth=35)]
    fix(feet.object(), made[0])

    z0, z1, oak = bt + 0.4, under - 4.0, q["oak"] / 2                        # the column: panels with a strip of oak
    core = Mesh("meeting table column", m["light_oak_z"])
    core.box(-cw + 0.1, -cd + 1.7, z0, cw - 0.1, cd - 1.7, z1)
    core.box(-oak, -cd + 0.7, z0, oak, cd - 0.7, z1)
    column = core.object((0, 0, z0), round_edges=0.1, smooth=35)
    skin = Mesh("meeting table panels", m["cashmere"])
    for s in (-1, 1):
        for a, b in ((-cw, -oak - 0.5), (oak + 0.5, cw)):
            y0, y1 = sorted((s * (cd - 1.7), s * cd))
            skin.box(a, y0, z0, b, y1, z1)
    fix(skin.object((0, 0, z0), round_edges=0.12, smooth=35), column)
    rails = Mesh("meeting table rails", m["cashmere"], m["alu"])
    rails.box(-cw - 12, -cd - 6, z1, cw + 12, cd + 6, z1 + 1.8)
    for s in (-1, 1):
        y = s * (cd + 14)
        rails.box(-w + 16, y - 1.1, under - 2.2, w - 16, y + 1.1, under, 1)
        for x in (-cw - 8, cw + 8):
            rails.box(x - 2, min(0, y), z1 + 1.8, x + 2, max(0, y), under - 2.2)
    fix(rails.object((0, 0, z1), round_edges=0.1, smooth=35), column)
    made.append(column)
    for name, a, b in (("meeting table top", -w, -leaf), ("meeting table top", leaf, w), ("meeting table leaf", -leaf, leaf)):
        me = Mesh(name, m["light_oak_y"], m["light_oak_x"])
        j0, j1 = (0 if abs(a) == w else 0.05), (0 if abs(b) == w else 0.05)
        me.box(a + j0, -d, under, b - j1, d, high, [0, 0, 1, 1, 0, 0])
        made.append(me.object(((a + b) / 2, 0, under), round_edges=0.12, smooth=35))
    return made


# ---- the sideboard ----------------------------------------------------------------------------
LIGHT = 3.0                                                                    # watts of one small lamp


def sideboard(m):
    """Doors left and right, a wide drawer with slats, and open in the middle with two shelves and two lamps."""
    q = SIDEBOARD
    w, d, high, t = q["width"] / 2, q["depth"] / 2, q["high"], q["slab"]
    z0, z1 = 1.0 + t, high - t                                                 # between the two slabs
    o0, o1 = (k - w for k in q["open"])
    face, front, side, j = d - 0.7, 1.9, 1.8, 0.15
    inner = face - front - 0.15
    body = Mesh("sideboard body", m["cashmere"], m["rubber"])
    for a, b in ((-w + 0.4, -w + 0.4 + side), (w - 0.4 - side, w - 0.4)):
        body.box(a, -d + 0.6, z0, b, inner, z1)
    for a, b in ((-w + 2.2, o0 - side), (o1 + side, w - 2.2)):
        body.box(a, -d + 0.6, z0, b, -d + 1.4, z1)
        body.box(a, inner - 1, z0, b, inner - 0.8, z1)
    for x in (-w + 8, 0, w - 8):
        for y in (-d + 6, d - 6):
            body.disc(x, y, 0, 1.0, 2.2, 1, 20)
    plate = Mesh("sideboard plate", m["light_oak_x"], m["light_oak_y"])
    plate.box(-w, -d, 1.0, w, d, z0, ENDS)
    top = Mesh("sideboard top", m["light_oak_x"], m["light_oak_y"])
    top.box(-w, -d, z1, w, d, high, ENDS)
    made = [plate.object((0, 0, 1), round_edges=0.1, smooth=35), body.object((0, 0, z0))]

    niche = Mesh("sideboard niche", m["light_oak_z"])                           # the open part in the middle
    for a, b in ((o0 - side, o0), (o1, o1 + side)):
        niche.box(a, -d + 0.6, z0, b, face, z1)
    niche_ob = niche.object((0, 0, z0), round_edges=0.06, smooth=35)
    ribs = Mesh("sideboard ribs", m["light_oak_z"])
    n = 34
    step, y = (o1 - o0) / n, -d + 2.0
    for k in range(n):
        x = o0 + k * step
        ribs.rings([[(x, y, z), (x + step * 0.18, y + 0.45, z), (x + step * 0.72, y + 0.45, z), (x + step * 0.9, y, z)] for z in (z0, z1)])
    ribs.box(o0, y - 0.6, z0, o1, y, z1)
    fix(ribs.object((0, y, z0)), niche_ob)
    made.append(niche_ob)
    shelves = Mesh("sideboard shelves", m["light_oak_x"])
    for z in q["shelves"]:
        shelves.box(o0, y + 0.5, z - 1.9, o1, face - 0.3, z)
    made.append(shelves.object((0, 0, z0), round_edges=0.08, smooth=35))

    def grip(me, x, z, at, mat):
        """A flat metal handle on the upper edge of a front."""
        g = q["grip"] / 2
        me.box(x - g, at - 0.3, z - 0.25, x + g, at + 2.1, z, mat)
        me.box(x - g, at + 1.9, z - 0.95, x + g, at + 2.1, z, mat)

    drawer = Mesh("sideboard drawer", m["light_oak_x"], m["alu"])                # slats that run sideways
    a, b, low = -w + 0.4, o0 - j, q["drawer"] + j
    drawer.box(a, face - front, low, b, face - 0.35, z1 - j)
    n = 15
    step = (z1 - j - low) / n
    for k in range(n):
        z = low + k * step
        drawer.rings([[(x, face - 0.35, z + 0.05), (x, face, z + step * 0.2), (x, face, z + step * 0.72), (x, face - 0.35, z + step * 0.88)] for x in (a, b)])
    for x in (24.5, 75):
        grip(drawer, x - w, z1 - j + 0.05, face, 1)
    made.append(drawer.object((0, face, low)))

    def door(name, a, b, z_low, z_high, grooves, handle):
        me = Mesh("sideboard door " + name, m["cashmere"], m["alu"])
        edges = [z_low] + list(grooves) + [z_high]
        me.box(a, face - front, z_low, b, face - 0.45, z_high)
        for e0, e1 in zip(edges, edges[1:]):                                     # a fine groove between the fields
            me.box(a, face - 0.5, e0 + (0.14 if e0 != z_low else 0), b, face, e1 - (0.14 if e1 != z_high else 0))
        ob = me.object((b if name == "right" else (a + b) / 2, face, z_low), round_edges=0.07, smooth=35)
        g = Mesh("sideboard handle", m["alu"])
        grip(g, handle, z_high + 0.05, face, 0)
        fix(g.object((handle, face, z_high), round_edges=0.05, smooth=35), ob)
        return ob
    middle = q["doors"] - w
    made += [door("left", a, middle - j, z0 + j, q["drawer"] - j, [q["groove"]], 24.7 - w),
             door("middle", middle + j, o0 - j, z0 + j, q["drawer"] - j, [q["groove"]], 75.2 - w),
             door("right", o1 + j, w - 0.4, z0 + j, z1 - j, [q["groove"], q["drawer"]], 152.9 - w),
             top.object((0, 0, z1), round_edges=0.1, smooth=35)]
    x = (o0 + o1) / 2 + 2
    for z in q["shelves"]:                                                       # the lamps shine up along the slats
        clip = Mesh("sideboard lamp", m["alu"], m["led"])
        clip.rings([[(x + u, y + 3.2 + v, z + h) for u, v in rounded(3.4, 3.4, 0.5)] for h in (0, 0.7, 0.8)])
        clip.rings([[(x + u, y + 2.6 + v, z + h) for u, v in rounded(2.0, 1.4, 0.4)] for h in (0.8, 0.86)], 1)
        ob = clip.object((x, y + 3.2, z), smooth=35)
        data = bpy.data.lights.new("sideboard lamp", "SPOT")
        data.energy, data.color, data.spot_size, data.spot_blend = LIGHT, (1, 0.96, 0.88), math.radians(95), 0.8
        data.shadow_soft_size = 0.008
        lamp = bpy.data.objects.new("sideboard lamp light", data)
        lamp.location = P(x, y + 4.0, z + 1.6)
        lamp.rotation_euler = (math.radians(180 - 18), 0, 0)
        bpy.data.collections[TAG].objects.link(lamp)
        made.append(fix(lamp, ob) and ob)
    return made


# ---- the printer --------------------------------------------------------------------------------
def printer(m):
    """A white laser printer: paper drawer below, sheets come out on top."""
    q = PRINTER
    w, d, high = q["width"] / 2, q["depth"] / 2, q["high"]
    ring = lambda k, z, dy=0.0: [(u, v + dy, z) for u, v in rounded(2 * w - k, 2 * d - k, 2.2, 6)]
    me = Mesh("printer", m["printer"], m["dark"], m["keys"], m["gloss_black"], m["led"])
    me.rings([ring(2, 0), ring(1.6, 0.8), ring(0.6, 0.9), ring(0, 1.4), ring(0, 9.2), ring(0.5, 9.4)])
    me.rings([ring(1.2, 9.3), ring(1.2, 9.8)], 1)
    me.rings([ring(0.5, 9.7), ring(0, 9.9), ring(0, high - 6.4), ring(0.4, high - 6)])
    me.rings([[(u, d + h, 5.0 + v) for u, v in rounded(16, 2.4, 1.1)] for h in (-0.4, 0.03)], 1)       # to pull the drawer
    me.box(-w + 3, d - 0.3, 11.5, w - 3, d + 0.02, 11.6, 1)                                            # the flap in front
    me.box(-w + 3, d - 0.3, 20.6, w - 3, d + 0.02, 20.7, 1)
    for x in (-w + 3, w - 3):
        me.box(x - 0.05, d - 0.3, 11.5, x + 0.05, d + 0.02, 20.7, 1)
    made = [me.object((0, 0, 0), smooth=35)]

    lid = Mesh("printer top", m["printer"], m["dark"], m["keys"], m["gloss_black"], m["led"], m["marks"])
    z = high - 6
    for s in (-1, 1):                                                          # two cheeks, the tray lies between them
        x0, x1 = sorted((s * w * 0.995, s * (w - 6)))
        lid.rings([[(x, y, h) for y, h in ((-d + 0.4, z), (d - 0.6, z), (d - 0.6, z + 2.4), (d - 9, z + 3.6), (-d + 12, high), (-d + 0.4, high))]
                   for x in (x0, x1)])
    lid.box(-w + 6, -d + 0.4, z, w - 6, -d + 11, high)
    lid.box(-w + 6.5, -d + 11, z + 1.2, w - 6.5, -d + 11.05, z + 4.4, 1)          # the slot
    lid.rings([[(x, y, h) for y, h in ((-d + 11, z), (d - 0.6, z), (d - 0.6, z + 2.2), (d - 6, z + 2.4), (-d + 11, z + 0.9))] for x in (-w + 6, w - 6)], 0)
    x0 = w - 6 + 0.8                                                            # buttons on the right cheek
    slope = lambda y: z + 2.4 + (d - 0.6 - y) / 8.4 * 1.2
    for k, (y0, y1, mat) in enumerate(((d - 3.0, d - 1.6, 4), (d - 5.2, d - 3.8, 2), (d - 7.4, d - 6.0, 2))):
        lid._add([(x0 + a, y, slope(y) + 0.05) for a, y in ((0.6, y0), (3.4, y0), (3.4, y1), (0.6, y1))], [(0, 1, 2, 3)], mat if k else 5)
    made.append(lid.object((0, 0, z), round_edges=0.12, smooth=35))
    paper = Mesh("printed sheet", m["board"], m["marks"])
    ramp = lambda y: z + 1.15 + (y + d - 11) * 0.057
    ys = [-d + 11.2 + k * 1.2 for k in range(19)]
    paper.grid(lambda u, v: (u, v, ramp(v) + 0.25 * math.sin((v + d) * 0.11) + 0.12), [-10.5, 0, 10.5], ys)
    for k in range(9):
        y = -d + 14 + k * 1.7
        h = ramp(y) + 0.25 * math.sin((y + d) * 0.11) + 0.16
        paper.quad((-8.6, y, h), (8.6 - (k * 5 % 7), y, h), (8.6 - (k * 5 % 7), y + 0.35, h + 0.02), (-8.6, y + 0.35, h + 0.02), 1)
    paper.solid = False
    made.append(paper.object((0, 0, z), smooth=30))
    return made


# ---- on the wall: y = 0 is the wall ------------------------------------------------------------------
def whiteboard(m):
    """A white board in a frame of aluminium, with a tray for the pens on its lower edge."""
    q = WHITEBOARD
    w, h, d, f, z = q["width"] / 2, q["high"], q["depth"], q["frame"], q["above"]
    me = Mesh("whiteboard", m["board"], m["board_frame"], m["dark"])
    me.box(-w + 0.4, 0, z + 0.4, w - 0.4, d - 0.8, z + h - 0.4)
    bar = [(0, 0), (d, 0), (d, f * 0.8), (d - 0.4, f), (0, f)]                     # out of the wall, inwards
    corner = lambda y, k, x_, z_: (x_ * (w - k), y, z + h / 2 + z_ * (h / 2 - k))
    turns = [(-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)]
    me.rings([[corner(y, k, *q_) for y, k in bar] for q_ in turns], 1, (False, False))
    c = f + 0.9                                                                    # the caps on the corners
    for x_, z_ in turns[:4]:
        me.rings([[(x_ * (w - c / 2) + u, y, z + h / 2 + z_ * (h / 2 - c / 2) + v) for u, v in rounded(c, c, 0.9)] for y in (0, d + 0.15)], 2)
    board = me.object((0, 0, z + h / 2), smooth=30)

    long, out, lip = q["tray"]
    t = long / 2
    tray = Mesh("whiteboard tray", m["board_frame"], m["dark"])
    shape = [(d, 0), (out, 0), (out, lip), (out - 0.3, lip), (out - 0.3, 0.3), (d, 0.3)]
    tray.rings([[(x, y, z + v) for y, v in shape] for x in (-t + 0.4, t - 0.4)])
    for x in (-t, t - 0.4):
        tray.box(x, d, z, x + 0.4, out, z + lip, 1)
    pens = Mesh("whiteboard pens", m["white"], m["pen_black"], m["pen_blue"], m["pen_red"], m["pen_green"], m["felt"], m["cashmere"])
    y, r = (d + out - 0.3) / 2, 0.85
    for k in range(4):
        x = -34 + 16 * k
        pens.tube([(x, y, z + 0.32 + r), (x + 8.6, y, z + 0.32 + r)], r, 0, 16)
        pens.tube([(x + 8.6, y, z + 0.32 + r), (x + 13.2, y, z + 0.32 + r)], r + 0.02, k + 1, 16)
    pens.box(34, y - 1.8, z + 0.32, 46, y + 1.8, z + 1.3, 5)                       # the eraser
    pens.box(34, y - 1.8, z + 1.3, 46, y + 1.8, z + 3.2, 6)
    fix(tray.object((0, d, z), smooth=30), board)
    fix(pens.object((0, y, z), smooth=40), board)
    return [board]


def tv(m):
    """65 inches, switched off."""
    q = TV
    w, h, d, z = q["width"] / 2, q["high"], q["depth"], q["above"]
    sw, sh = q["screen"]
    me = Mesh("tv", m["chair_plastic"], m["gloss_black"], m["black_steel"])
    ring = lambda a, b, y, dz=0.0: [(u, y, z + h / 2 + dz + v) for u, v in rounded(a, b, 0.8)]
    me.box(-22, 0, z + 22, 22, 1.4, z + 62, 2)                                      # the holder on the wall
    me.rings([ring(100, 52, 1.4, -8), ring(104, 56, 1.8, -8), ring(108, 60, 3.9, -8)])
    me.rings([ring(2 * w - 1, h - 1, 3.8), ring(2 * w, h, 4.1), ring(2 * w, h, d - 0.1), ring(2 * w - 0.2, h - 0.2, d)], 2)
    top = z + h - (2 * w - sw) / 2
    me.box(-sw / 2, d - 0.1, top - sh, sw / 2, d, top, 1)
    return [me.object((0, 0, z + h / 2), smooth=35)]


# ---- the bar table --------------------------------------------------------------------------------------
def bar_table(m):
    """Black steel tubes and a graphite top. No photo: the shape of the frame is ours."""
    q = BAR_TABLE
    w, d, high, t, s = q["width"] / 2, q["depth"] / 2, q["high"], q["thick"], q["tube"]
    me = Mesh("bar table frame", m["black_steel"], m["rubber"])
    x, y, under = w - 3, d - 3, high - t
    for a in (-1, 1):
        for b in (-1, 1):
            x0, y0 = min(a * x, a * (x - s)), min(b * y, b * (y - s))
            me.box(x0, y0, 0.6, x0 + s, y0 + s, under)
            me.box(x0 + 0.3, y0 + 0.3, 0, x0 + s - 0.3, y0 + s - 0.3, 0.6, 1)
        x0, y0 = min(a * x, a * (x - s)), min(a * y, a * (y - s))
        me.box(x0, -y + s, under - s, x0 + s, y - s, under)
        me.box(-x + s, y0, under - s, x - s, y0 + s, under)
        me.box(x0 + 0.5, -y + s, 22, x0 + s - 0.5, y - s, 25)                       # for the feet
    me.box(-x + s - 0.4, -1.5, 22, x - s + 0.4, 1.5, 25)
    top = Mesh("bar table top", m["graphite"], m["black_steel"])
    top.box(-w, -d, under, w, d, high)
    return [me.object((0, 0, 0), round_edges=0.25, smooth=35), top.object((0, 0, under), round_edges=0.3, smooth=35)]
