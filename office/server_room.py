"""The server room instead of the WC: anti-static floor, rack, free-standing cooling unit, and the way of the warm air.

The vent is not measured yet. Its place and size are assumed, and a small sign beside it says so.
"""
import math

import bpy

from office.flat import CELLS, L, Sheet
from office.mesh import TAG, Mesh, P, bends, on_wall, oval, spline
from office.sizes import COOLING_UNIT, GRILLE, HOSES, SERVER_FLOOR, SERVER_RACK, SERVER_UNITS, VENT, server_room

PLACE = server_room(L)
R, U = SERVER_RACK, SERVER_RACK["unit"]
FRONT = -4                                       # how far the devices lie behind the front of the rack
WALL = 34                                        # the wall behind the toilet, on the plan


def ridged(points, step=1.1, deep=0.45):
    """A line in even steps, and for every point if it is on a ridge of the hose (0) or between two (deep)."""
    out, left = [points[0]], step
    for a, b in zip(points, points[1:]):
        long, t = math.dist(a, b), 0.0
        while long - t >= left:
            t += left
            left = step
            out.append(tuple(p + (q - p) * t / long for p, q in zip(a, b)))
        left -= long - t
    return out, [deep * (k % 2) for k in range(len(out))]


def hose(m, name, points, r):
    line, less = ridged(points)
    me = Mesh(name, m["hose"])
    me.tube(line, [r - q for q in less], 0, 24)
    return me.object(points[0], smooth=50)


# ---- the rack ------------------------------------------------------------------------------
def in_rack(name, *materials):
    x0, _, x1, y1 = PLACE["rack"]
    me = Mesh(name, *materials)
    me.place = on_wall((x0 + x1) / 2, y1, "S")   # u to the right, d out of the front, z up
    return me


def rack_body(m):
    w, deep, z0, high = R["width"] / 2, R["depth"], SERVER_FLOOR, R["high"]
    low, top = R["first"], R["first"] + R["units"] * U
    me = in_rack("rack", m["black_steel"], m["dark"], m["rubber"])
    for u in (-w + 5, w - 5):
        for d in (-6, -deep + 6):
            me.box(u - 2.5, d - 2.5, z0, u + 2.5, d + 2.5, 5, 2)
    me.box(-w, -deep, 5, w, 0, low - 0.5).box(-w, -deep, top + 0.5, w, 0, high)
    for u0, u1 in ((-w, -w + 1.2), (w - 1.2, w)):
        me.box(u0, -deep, low - 0.5, u1, 0, top + 0.5)
    me.box(-w + 1.2, -deep, low - 0.5, w - 1.2, -deep + 1, top + 0.5, 1)
    for side in (-1, 1):                         # the rails, and the sheet between them and the side
        u0, u1 = sorted((side * 24.3, side * (w - 1.2)))
        me.box(u0, FRONT - 1.6, low - 0.5, u1, FRONT - 0.8, top + 0.5)
        for k in range(R["units"] * 3):
            z, u = low + (k + 0.5) * U / 3, side * 25.3
            me.box(u - 0.35, FRONT - 0.8, z - 0.35, u + 0.35, FRONT - 0.75, z + 0.35, 1)
    x0, y0, x1, y1 = PLACE["rack"]
    return me.object(((x0 + x1) / 2, (y0 + y1) / 2, 0))


def panel(m, name, z0, z1, body, *more, face="graphite"):
    """The front of a device, 48 wide, with its body behind it."""
    me = in_rack(name, m[face], m["dark"], m["led_green"], *more)
    me.box(-24.1, FRONT - 0.7, z0 + 0.15, 24.1, FRONT, z1 - 0.15)
    if body:
        me.box(-22, FRONT - body, z0 + 0.2, 22, FRONT - 0.7, z1 - 0.2)
    return me


def blank(m, z0, z1):
    me = panel(m, "rack blank", z0, z1, 0, face="black_steel")
    for k in range(round((z1 - z0) / U)):
        z = z0 + (k + 0.5) * U
        me.box(-18, FRONT, z - 0.15, 18, FRONT + 0.05, z + 0.15, 1)
    return [me]


def port(k):
    """The middle of a port of the switch, along the front."""
    return -15 + k * 2.1 + (k // 6) * 0.8


def switch(m, z0, z1):
    me = panel(m, "rack switch", z0, z1, 25, face="laptop")
    mid = (z0 + z1) / 2
    for k in range(12):
        for z in (mid - 0.95, mid + 0.95):
            me.box(port(k) - 0.75, FRONT, z - 0.6, port(k) + 0.75, FRONT + 0.06, z + 0.6, 1)
            me.box(port(k) - 0.6, FRONT, z + 0.66, port(k) - 0.25, FRONT + 0.08, z + 0.82, 2)
    for k in range(4):
        me.box(15 + k * 1.8, FRONT, mid - 0.6, 16.3 + k * 1.8, FRONT + 0.06, mid + 0.6, 1)
    return [me]


def computers(m, z0, z1):
    """A shelf with two small computers."""
    wide, deep, high = R["computer"]
    shelf = in_rack("rack shelf", m["black_steel"])
    shelf.box(-24.1, FRONT - 0.7, z0 + 0.1, 24.1, FRONT, z0 + 2).box(-22, FRONT - 42, z0 + 0.4, 22, FRONT - 0.7, z0 + 0.7)
    made = [shelf]
    for u in (-12, 12):
        me = in_rack("small computer", m["laptop"], m["gloss_black"], m["led_green"], m["dark"])
        z, d = z0 + 1.1, FRONT - 3
        for a in (-1, 1):
            me.box(u + a * 6 - 1, d - deep + 2, z0 + 0.7, u + a * 6 + 1, d - 2, z, 3)
        me.box(u - wide / 2, d - deep, z, u + wide / 2, d, z + high)
        me.box(u - wide / 2 + 0.5, d, z + 0.5, u + wide / 2 - 0.5, d + 0.1, z + high - 0.5, 1)
        for k in range(3):
            me.box(u - 6 + k * 2.2, d + 0.1, z + 1.9, u - 4.7 + k * 2.2, d + 0.15, z + 2.4, 3)
        me.box(u + 6, d + 0.1, z + 2.0, u + 6.6, d + 0.2, z + 2.6, 2)
        made.append(me)
    return made


def nas(m, z0, z1):
    me = panel(m, "rack storage", z0, z1, 42, m["board_frame"])
    wide, high = 10.6, (z1 - z0 - 1) / 2
    for r in range(2):
        for k in range(4):
            u, z = -21.8 + k * (wide + 0.3), z0 + 0.5 + r * high
            me.box(u, FRONT, z + 0.15, u + wide, FRONT + 0.5, z + high - 0.15, 3)
            me.box(u + 2, FRONT + 0.5, z + 1.2, u + wide - 1.0, FRONT + 0.55, z + high - 1.2, 1)
            me.box(u + 0.7, FRONT + 0.5, z + high / 2 - 0.25, u + 1.2, FRONT + 0.6, z + high / 2 + 0.25, 2)
    return [me]


def ups(m, z0, z1):
    me = panel(m, "rack battery", z0, z1, 48, m["screen_bar"], m["code_plain"])
    mid = (z0 + z1) / 2
    for side in (-1, 1):
        for k in range(9):
            u0, u1 = sorted((side * 9, side * 21))
            z = z0 + 1.6 + k * (z1 - z0 - 3.2) / 8
            me.box(u0, FRONT, z - 0.3, u1, FRONT + 0.05, z + 0.3, 1)
    me.box(-6, FRONT, mid - 3, 6, FRONT + 0.3, mid + 4, 1).box(-5, FRONT + 0.3, mid - 0.5, 5, FRONT + 0.35, mid + 3.4, 3)
    for k in range(5):
        me.box(-4.2 + k * 1.3, FRONT + 0.35, mid + 0.3, -3.3 + k * 1.3, FRONT + 0.4, mid + 1.2 + k * 0.4, 4)
    me.box(-0.6, FRONT + 0.3, mid - 2.3, 0.6, FRONT + 0.4, mid - 1.3, 2)
    return [me]


KINDS = dict(blank=blank, switch=switch, computers=computers, nas=nas, ups=ups)


def devices(m):
    """All devices from the bottom to the top, then the cables from the switch to the computers."""
    made, shelves, z = [], [], R["first"]
    for kind, units in SERVER_UNITS:
        made.append([me.object((PLACE["middle"], PLACE["rack"][3], z)) for me in KINDS[kind](m, z, z + units * U)])
        if kind == "computers":
            shelves.append(z)
        if kind == "switch":
            plug = z + U / 2 - 0.95
        z += units * U
    me = in_rack("rack cables", m["pen_blue"])
    for k, (shelf, u) in enumerate((q, u) for q in shelves for u in (-1.2, 1.2)):
        start, out = port(4 + k), FRONT + 1.6 + 0.5 * (k % 2)
        me.tube(spline([(start, FRONT, plug), (start, out, plug - 0.6), ((start + u) / 2, out + 0.6, (plug + shelf + 12) / 2),
                        (u, out - 0.4, shelf + 12), (u, FRONT - 6, shelf + 8), (u, FRONT - 22, shelf + 5)]), 0.3, 0, 8)
    made.append([me.object((PLACE["middle"], PLACE["rack"][3], plug), smooth=50)])
    return made


# ---- the cooling unit -----------------------------------------------------------------------
def cooling_unit(m):
    x0, y0, x1, y1 = PLACE["unit"]
    cx, cy, rx, ry, high = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2, COOLING_UNIT["high"]
    me = Mesh("cooling unit", m["plastic"], m["dark"], m["rubber"], m["led_green"])
    ring = lambda z, less: oval(cx, cy, z, rx - less, ry - less, 64, 7)
    me.rings([ring(4, 1.2), ring(5.5, 0), ring(high - 2, 0), ring(high - 0.6, 0.6), ring(high, 2.2)])
    for x in (x0 + 6, x1 - 6):
        for y in (y0 + 6, y1 - 6):
            me.tube([(x - 1.2, y, 2.4), (x + 1.2, y, 2.4)], 2.0, 2, 16)
            me.box(x - 0.8, y - 0.8, 2.4, x + 0.8, y + 0.8, 5)
    me.place = on_wall(cx, y1, "S")
    me.box(-rx + 5, -0.4, high - 19, rx - 5, 0.05, high - 8, 1)               # where the cold air comes out
    for k in range(5):
        me.box(-rx + 5.4, -0.2, high - 17.8 + k * 2.1, rx - 5.4, 0.5, high - 17.2 + k * 2.1)
    for k in range(12):
        me.box(-rx + 7, -0.2, 12 + k * 2.6, rx - 7, 0.05, 12.7 + k * 2.6, 1)
    me.box(-8, -12, high, 8, -5, high + 0.15, 1).box(5, -9, high + 0.15, 6, -8, high + 0.25, 3)
    me.place = None
    me.tube([(cx, y0 + 1, HOSES["from_unit"]), (cx, y0 - 3, HOSES["from_unit"])], HOSES["unit"] + 0.5, 0, 32)
    return [me.object((cx, cy, 0), smooth=40)]


# ---- the way of the new air --------------------------------------------------------------------
def grille(m, door):
    """A grille on both sides of the door, low, for the air that comes in. It hangs on the leaf: first the side of the hallway."""
    g = GRILLE
    wood = [door.data.vertices[i].co * 100 for f in door.data.polygons if f.material_index == 0 for i in f.vertices]
    ys = [v.y for v in wood]
    mid = (min(v.x for v in wood) + max(v.x for v in wood)) / 2
    low, w, h, rim = g["low"], g["width"] / 2, g["high"], g["rim"]
    made = []
    for name, y, out in (("hallway", -max(ys), -1), ("room", -min(ys), 1)):        # plan y looks the other way than Blender y
        me = Mesh("door grille " + name, m["plastic"], m["hole"])
        me.place = lambda u, d, z, y=y, out=out: (mid + u, y + out * d, low + z)
        me.box(-w + rim, 0.02, rim, w - rim, 0.1, h - rim, 1)
        for box in ((-w, 0, w, rim), (-w, h - rim, w, h), (-w, rim, -w + rim, h - rim), (w - rim, rim, w, h - rim)):
            me.box(box[0], 0, box[1], box[2], g["proud"], box[3])
        step = (h - 2 * rim) / g["slats"]
        for k in range(g["slats"]):
            me.box(-w + rim, 0.1, rim + (k + 0.2) * step, w - rim, g["proud"] - 0.15, rim + (k + 0.65) * step)
        ob = me.object((mid, y, low))
        ob.parent = door
        made.append(ob)
    return made


# ---- the way of the warm air ------------------------------------------------------------------
def vent(m):
    """The vent in the wall, and the sign that its place is only assumed."""
    x, z, half = VENT["x"] + L["x_wc"], VENT["z"], VENT["plate"] / 2
    me = Mesh("vent", m["plastic"], m["hole"])
    me.place = on_wall(x, WALL, "S")
    me.box(-half, 0.1, z - half, half, 1.3, z + half)
    me.rings([[(a, d, z + b) for a, b, _ in oval(0, 0, 0, VENT["r"], VENT["r"], 36)] for d in (1.2, 1.4)], 1)
    made = [me.object((x, WALL, z))]
    w, h, low = VENT["sign"]
    sign = Mesh("vent sign", m["note"])
    sign.place = on_wall(PLACE["sign"], WALL, "S")
    sign.box(-w / 2, 0.1, low, w / 2, 0.5, low + h)
    made.append(sign.object((PLACE["sign"], WALL, low)))
    curve = bpy.data.curves.new("vent words", "FONT")
    curve.body, curve.align_x, curve.align_y, curve.size = VENT["words"], "CENTER", "CENTER", h * 0.62 / 100
    words = bpy.data.objects.new("vent words", curve)
    mesh = bpy.data.meshes.new_from_object(words)
    bpy.data.objects.remove(words)
    bpy.data.curves.remove(curve)
    mesh.name = "vent words"
    mesh.materials.clear()
    mesh.materials.append(m["dark"])
    ob = bpy.data.objects.new("vent words", mesh)
    ob.location, ob.rotation_euler.x = P(PLACE["sign"], WALL + 0.56, low + h / 2), math.pi / 2
    bpy.data.collections[TAG].objects.link(ob)
    return made + [ob]


def air(m):
    """The fan on the rack, the pipe piece at the vent, and the two hoses into it: the rack first, then the unit."""
    q, x, z = HOSES, VENT["x"] + L["x_wc"], VENT["z"]
    y, low = WALL + q["out"], z - q["down"]
    ux, back, (_, ry0, _, _) = PLACE["unit_middle"], PLACE["unit"][1], PLACE["rack"]
    fy, top = ry0 + 14, R["high"]
    fan = Mesh("rack fan", m["black_steel"], m["steel"])
    fan.box(x - 12, fy - 12, top, x + 12, fy + 12, top + q["fan"])
    fan.disc(x, fy, top + q["fan"], top + q["fan"] + 4, q["rack"] + 0.5, 1)
    pipe = Mesh("vent pipe", m["steel"])
    pipe.tube([(x, WALL + 1.3, z), (x, y, z)], q["unit"] + 0.4, 0, 32)
    pipe.tube(bends([(x, y, z), (ux, y, z), (ux, y, low)], 11), q["unit"] + 0.4, 0, 32)
    pipe.tube([(x, y, z + q["unit"] + 0.4), (x, y, low)], q["rack"] + 0.4, 0, 32)
    start = top + q["fan"] + 2
    one = hose(m, "hose rack", spline([(x, fy, start), (x, fy, start + 12), (x, (fy + y) / 2, (start + low) / 2),
                                       (x, y, low - 10), (x, y, low + 2)], 12), q["rack"])
    two = hose(m, "hose unit", bends([(ux, back - 1, q["from_unit"]), (ux, y, q["from_unit"]), (ux, y, low + 2)], 11, 12), q["unit"])
    return dict(fan=[fan.object((x, fy, top), smooth=35)], pipe=[pipe.object((x, WALL, z), smooth=35)], hoses=[one, two])


def make(m):
    """All parts by name, in the order in which they come. The floor is a sheet that is laid row by row."""
    rects = CELLS.rects(lambda k, x, y: k in ("WC", "door WC"))
    out = dict(floor=Sheet("anti-static floor", m["antistatic"], rects, 60, SERVER_FLOOR),
               vent=vent(m), rack=[rack_body(m)], devices=devices(m), unit=cooling_unit(m))
    out.update(air(m))
    return out


def objects(parts, *names):
    """All objects of these parts, or of all parts but the floor."""
    out = []
    for name in names or [q for q in parts if q != "floor"]:
        for some in parts[name]:
            out += some if isinstance(some, list) else [some]
    return out
