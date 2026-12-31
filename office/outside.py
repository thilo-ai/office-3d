"""What is seen through the windows. Terrace side: a street, a green strip, a boulevard with
trees, lawns, glass office blocks. Other side: a courtyard and the other wing of our building.

Distances are in centimetres like everything else. The random numbers have fixed seeds.
"""
import math
import random

import bpy

from office.flat import L
from office.mesh import P, TAG, Mesh, oval
from office.sizes import BLOCKS_AWAY, FACADE, OUTER_WALL, STREET_LEVEL, WING_AWAY

G = STREET_LEVEL
EDGE = -172                                # the outer side of the terrace
FRONT = L["e3"] + FACADE                   # the outer side of the facade with the windows
NORTH, SOUTH = -OUTER_WALL, L["south"] + OUTER_WALL
LONG = 26000                               # how far the street runs to both sides

# From the terrace edge outwards: name, begin, end, height above the ground, material
BANDS = [("pavement", 0, 500, 12, "paving"), ("street", 500, 1500, 2, "asphalt"),
         ("green strip", 1500, 2100, 14, "lawn"), ("boulevard", 2100, 3700, 12, "paving"),
         ("lawns", 3700, BLOCKS_AWAY - 900, 14, "lawn"),
         ("forecourt", BLOCKS_AWAY - 900, 40000, 10, "paving")]


def ground(m):
    me = Mesh("ground", m["city"])
    me.solid = False
    r = 260000
    me.quad((-r, r, G - 25), (r, r, G - 25), (r, -r, G - 25), (-r, -r, G - 25))
    return [me.object()]


def own_house(m):
    """The storeys below us and our neighbours on both sides, cut at the height of our floor."""
    n, s = NORTH - 2600, SOUTH + 2600
    me = Mesh("our house", m["cladding"], m["slab"], m["pane_a"], m["black"])
    me.box(EDGE, n, G, FRONT, s, -31, [1, 1, 0, 0, 0, 0])
    me.box(EDGE, NORTH, -31, FRONT, SOUTH, -1, [1, 1, 0, 0, 0, 0])
    for x, out in ((EDGE, -1), (FRONT, 1)):
        for y in range(int(n) + 150, int(s) - 200, 340):
            for z, h in ((-560, 330), (-190, 120)):
                a = sorted((x, x + out * 4))
                me.box(a[0], y, z, a[1], y + 190, z + h, 3)
                b = sorted((x + out * 4, x + out * 5))
                me.box(b[0], y + 8, z + 8, b[1], y + 182, z + h - 8, 2)
    return [me.object((0, 0, G))]


def bands(m):
    made = []
    for name, a, b, up, mat in BANDS:
        me = Mesh(name, m[mat], m["marking"], m["kerb"], m["path"])
        me.box(EDGE - b, -LONG, G - 25, EDGE - a, LONG, G + up)
        if name == "street":
            for y in range(-12000, 12000, 600):
                me.box(EDGE - 1006, y, G + 2, EDGE - 994, y + 300, G + 3.2, 1)
            for x in (a + 25, b - 37):
                me.box(EDGE - x - 12, -LONG, G + 2, EDGE - x, LONG, G + 3.2, 1)
        if name in ("green strip", "boulevard", "lawns"):
            me.box(EDGE - a - 15, -LONG, G, EDGE - a, LONG, G + up + 3, 2)
        if name == "lawns":                                # paths across the lawns
            for y in (-7600, -3300, 1500, 5200, 9800):
                me.box(EDGE - b, y, G, EDGE - a - 15, y + 350, G + up + 3, 3)
            me.box(EDGE - 8600, -LONG, G, EDGE - 8250, LONG, G + up + 4, 3)
        made.append(me.object((EDGE - (a + b) / 2, 0, G)))
    return made


def courtyard(m):
    me = Mesh("courtyard", m["paving"], m["lawn"], m["kerb"])
    me.box(FRONT, -9000, G - 25, FRONT + WING_AWAY, 9000, G + 6)
    for y in range(-8400, 8400, 2100):
        me.box(FRONT + 700, y, G, FRONT + WING_AWAY - 800, y + 1700, G + 22, 2)
        me.box(FRONT + 715, y + 15, G, FRONT + WING_AWAY - 815, y + 1685, G + 26, 1)
    return [me.object((FRONT + WING_AWAY / 2, 0, G))]


# ---- trees ---------------------------------------------------------------------------
def tree_mesh(m, seed):
    """A trunk with a few branches, and a crown of many small leaves. About 800 high."""
    rnd = random.Random(seed)
    me = Mesh(f"tree {seed}", m["bark"], m["leaves"])
    me.solid = False
    me.rings([oval(0, 0, z, r, r, 8) for z, r in ((0, 17), (40, 12), (260, 10), (430, 6))])
    blobs = []
    for k in range(9):
        a, d = k * 2.4 + rnd.random(), rnd.uniform(60, 165) if k else 0
        z = rnd.uniform(380, 660) if k else 690
        blobs.append((d * math.cos(a), d * math.sin(a), z, rnd.uniform(95, 145)))
        x, y = blobs[-1][:2]
        me.tube([(0, 0, 240), (x * 0.5, y * 0.5, (240 + z) / 2), (x, y, z)], 4, 0, 5)
    for x, y, z, r in blobs:
        for _ in range(190):
            t, h = rnd.uniform(0, 2 * math.pi), rnd.uniform(-1, 1)
            w = math.sqrt(1 - h * h)
            q = r * rnd.uniform(0.72, 1.05)
            c = (x + q * w * math.cos(t), y + q * w * math.sin(t), z + q * h * 0.85)
            u = [rnd.gauss(0, 1) for _ in range(3)]
            v = [rnd.gauss(0, 1) for _ in range(3)]
            s = rnd.uniform(8, 13)
            nu, nv = (math.sqrt(sum(e * e for e in g)) for g in (u, v))
            me.quad(*[tuple(c[i] + s * (i1 * u[i] / nu + i2 * v[i] / nv) for i in range(3))
                      for i1, i2 in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 1)
    ob = me.object()
    mesh = ob.data
    bpy.data.objects.remove(ob)
    return mesh


def trees(m):
    """Gives back the trees in rows: the boulevard first, then the lawns, then the courtyard."""
    rnd = random.Random(11)
    kinds = [tree_mesh(m, s) for s in range(4)]

    def plant(x, y, size):
        ob = bpy.data.objects.new("tree", kinds[rnd.randrange(4)])
        ob.location = P(x, y, G + 10)
        ob.rotation_euler.z = rnd.uniform(0, 6.28)
        ob["size"] = size * rnd.uniform(0.88, 1.12)
        ob.scale = [ob["size"]] * 3
        bpy.data.collections[TAG].objects.link(ob)
        return ob
    rows = [[plant(EDGE - x, y + 300 + shift, 0.92) for y in range(-10400, 10400, 800)]
            for x, shift in ((2450, 0), (3350, 400))]
    park = []
    while len(park) < 70:
        x, y = rnd.uniform(4300, 13600), rnd.uniform(-13000, 13000)
        if abs(x - 8425) > 350 and all(abs(y - p - 175) > 380 for p in (-7600, -3300, 1500, 5200, 9800)):
            park.append(plant(EDGE - x, y, 1.05))
    yard = [plant(FRONT + 1350, y + 850 + dy, 0.62) for y in range(-8400, 8400, 2100) for dy in (-450, 450)]
    return rows + [park, yard]


# ---- buildings -------------------------------------------------------------------------
def blocks(m):
    """Glass office blocks. The nearest front stands BLOCKS_AWAY from the terrace."""
    made = []
    b = BLOCKS_AWAY
    for x, y, deep, wide, high, mat in (
            (b, -8200, 2600, 5200, 3240, "block_b"), (b, -1900, 2400, 4300, 2520, "block_a"),
            (b + 500, 3400, 2600, 3300, 4680, "block_c"), (b, 7600, 2600, 5600, 2880, "block_a"),
            (b + 1500, 14200, 2600, 5200, 3600, "block_b"), (b + 1200, -14800, 2600, 5000, 2880, "block_c"),
            (b + 6500, -5200, 2800, 3600, 6480, "block_a"), (b + 7500, 1100, 3000, 3000, 5400, "block_b"),
            (b + 6800, 6600, 2800, 3400, 7560, "block_b"), (b + 7000, -11600, 2800, 4000, 5040, "block_c"),
            (b + 7400, 12400, 2800, 4200, 5760, "block_c")):
        x += 15                                              # the edge of the roof sticks out by 15
        me = Mesh("office block", m[mat], m["roof"], m["white_frame"])
        me.box(EDGE - x - deep, y, G, EDGE - x, y + wide, G + high, [1, 1, 0, 0, 0, 0])
        me.box(EDGE - x - deep + 500, y + 500, G + high, EDGE - x - 600, y + wide - 700, G + high + 320, 1)
        me.box(EDGE - x - deep - 15, y - 15, G + high - 20, EDGE - x + 15, y + wide + 15, G + high + 70, [1, 1, 2, 2, 2, 2])
        made.append(me.object((EDGE - x - deep / 2, y + wide / 2, G)))
    return made


def skyline(m):
    """Pale houses far away on every side, so that the horizon is never empty."""
    rnd = random.Random(5)
    me = Mesh("skyline", m["skyline"], m["roof"])
    for k in range(170):
        a = 2 * math.pi * (k + rnd.random() * 0.8) / 170
        d = rnd.uniform(36000, 90000)
        x, y = d * math.cos(a), d * math.sin(a)
        w, t, h = rnd.uniform(2500, 7000), rnd.uniform(1500, 3000), rnd.uniform(1800, 5200) * (0.7 + d / 90000)
        if rnd.random() < 0.5:
            w, t = t, w
        me.box(x - w / 2, y - t / 2, G - 25, x + w / 2, y + t / 2, G + h, [1, 1, 0, 0, 0, 0])
    return [me.object((0, 0, G))]


def wing(m):
    """The other wing: brown panels, black windows, deep loggias, white frames over some bays."""
    rnd = random.Random(3)
    x, y0, bay, bays, floor, floors = FRONT + WING_AWAY, -6200, 960, 13, 305, 9
    base = G + 430
    top = base + floors * floor + 90
    names = ["cladding", "roof", "white_frame", "loggia", "black", "pane_a", "pane_b", "pane_c", "shop", "bronze"]
    me = Mesh("other wing", *[m[k] for k in names])
    k = {n: i for i, n in enumerate(names)}
    me.box(x + 160, y0, G - 25, x + 1500, y0 + bay * bays, top, [1, 1, 0, 0, 0, 0])
    me.box(x, y0, G - 25, x + 160, y0 + bay * bays, base, k["shop"])

    def window(a, b, z0, z1, at):
        me.box(at - 5, a, z0, at, b, z1, k["black"])
        mid = a + (b - a) * 0.45
        pane = k[rnd.choice(("pane_a", "pane_a", "pane_b", "pane_b", "pane_c"))]
        for c, d in ((a + 7, mid - 3), (mid + 3, b - 7)):
            me.box(at - 6, c, z0 + 7, at - 5, d, z1 - 7, pane)
    for i in range(bays):
        y = y0 + i * bay
        for s in range(5):                                  # the ground floor: tall glass, dark columns
            me.box(x - 3, y + 30 + s * 186, G + 20, x, y + 180 + s * 186, base - 70,
                   k[rnd.choice(("pane_a", "pane_b"))])
        me.box(x - 25, y, base - 45, x, y + bay, base, k["white_frame"] if i % 4 == 1 else k["cladding"])
        for f in range(floors):
            z = base + f * floor
            # the wall in front, with a hole for the loggia between 60 and 400
            me.box(x, y, z, x + 160, y + 60, z + floor, k["cladding"])
            me.box(x, y + 400, z, x + 160, y + bay, z + floor, k["cladding"])
            me.box(x, y + 60, z + 262, x + 160, y + 400, z + floor, k["cladding"])
            me.box(x, y + 60, z, x + 160, y + 400, z + 12, k["cladding"])
            me.box(x + 155, y + 60, z + 12, x + 159, y + 400, z + 262, k["loggia"])
            window(y + 95, y + 290, z + 14, z + 245, x + 154)
            me.box(x + 4, y + 60, z + 108, x + 9, y + 400, z + 114, k["bronze"])
            for q in range(66, 400, 14):
                me.box(x + 5, y + q, z + 12, x + 7, y + q + 2, z + 108, k["bronze"])
            window(y + 500, y + 670, z + 75, z + 250, x)
            window(y + 760, y + 890, z + 75, z + 250, x)
        if i % 4 == 1:                                      # a white frame over two storeys and one bay
            for f in (1, 3, 5, 7):
                a = base + f * floor - 20
                me.box(x - 28, y - 10, a, x, y + 710, a + 32, k["white_frame"])
            for q in (y - 10, y + 432, y + 680):
                me.box(x - 28, q, base + floor - 20, x, q + 30, base + 7 * floor + 12, k["white_frame"])
    me.box(x - 12, y0, top - 30, x + 1510, y0 + bay * bays, top + 8, k["bronze"])
    return [me.object((x + 700, 0, G))]
