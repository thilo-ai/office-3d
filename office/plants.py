"""The plants: a tall fiddle-leaf fig for the floor, and a lower snake plant with pointed leaves.

seed makes two plants of one kind different, and always the same again.
"""
import math
import random

from mathutils import Vector

from office.mesh import Mesh, spline
from office.sizes import LOW_PLANT, TALL_PLANT

GOLDEN = math.radians(137.5)                         # the turn from one leaf to the next


def pot(m, name, wide, high, look, rim=1.4, foot=0.72):
    """A pot that gets wider to the top, with earth in it."""
    r, me = wide / 2, Mesh(name, m[look], m["earth"])
    low = r * foot
    me.lathe(0, 0, [(low - 1.2, 0), (low - 0.4, 0.2), (low, 1.0), (low + (r - low) * 0.45, high * 0.36), (low + (r - low) * 0.80, high * 0.70),
                    (r - 0.1, high - 1.2), (r, high - 0.5), (r - 0.3, high - 0.08), (r - 0.7, high), (r - rim + 0.3, high - 0.1),
                    (r - rim, high - 0.6), (r - rim - 0.4, high - 4.5)], 0, 96, (True, False))
    earth, dice = high - 3.0, random.Random(7)

    def ground(k, a):
        h = 0.5 * math.sin(3 * a + 5 * k) * k + 0.35 * math.sin(7 * a - 9 * k) + 0.8 * (1 - k)
        return (r - rim - 0.1) * k * math.cos(a), (r - rim - 0.1) * k * math.sin(a), earth + h
    me.grid(ground, [k / 14 for k in range(15)], [2 * math.pi * k / 48 for k in range(49)], 1)
    for _ in range(90):                                                  # crumbs
        k, a, s = math.sqrt(dice.random()) * 0.95, dice.uniform(0, 6.28), dice.uniform(0.2, 0.55)
        x, y, z = ground(k, a)
        me.lathe(x, y, [(s * 0.6, z - s * 0.5), (s, z + s * 0.1), (s * 0.6, z + s * 0.7)], 1, 6)
    return me.object(smooth=40)


# ---- the fig ---------------------------------------------------------------------------------------
WIDTH = spline([(0.0, 0.10), (0.05, 0.36), (0.16, 0.60), (0.30, 0.64), (0.44, 0.70), (0.60, 0.90), (0.74, 1.0), (0.86, 0.90), (0.93, 0.69), (0.97, 0.47), (0.99, 0.26), (1.0, 0.03)], 6)


def profile(line, t):
    for a, b in zip(line, line[1:]):
        if t <= b[0]:
            break
    return a[1] + (b[1] - a[1]) * (t - a[0]) / (b[0] - a[0])


def fig_leaf(me, base, turn, lift, long, dice, mat):
    """A big leathery leaf like a violin: it starts steep and bends down with its own weight."""
    droop, twist = dice.uniform(0.8, 1.7), dice.uniform(-0.6, 0.6)
    wide, fold = long * dice.uniform(0.33, 0.39), dice.uniform(0.10, 0.26)
    ripple, phase = dice.uniform(0.35, 0.75), dice.uniform(0, 6.28)
    out = Vector((math.cos(turn), math.sin(turn), 0))
    stalk, steps = long * 0.13, 60
    q, a, spine = Vector(base), lift + 0.25, []
    way = out * math.cos(a) + Vector((0, 0, 1)) * math.sin(a)
    end = q + way * stalk
    me.tube([tuple(q - way * 0.6), tuple(q + way * stalk * 0.5), tuple(end + way * 0.4)], 0.24, 1, 8)
    q = end
    for k in range(steps + 1):
        t = k / steps
        a = lift + 0.15 - droop * t ** 1.25
        way = out * math.cos(a) + Vector((0, 0, 1)) * math.sin(a)
        side = Vector((-out.y, out.x, 0))
        up = side.cross(way) * -1 if side.cross(way).z < 0 else side.cross(way)
        c = twist * t
        spine.append((q.copy(), side * math.cos(c) + up * math.sin(c), up * math.cos(c) - side * math.sin(c)))
        q += way * long / steps

    def at(s, t):
        p, side, up = spine[round(t * steps)]
        w = wide * profile(WIDTH, t)
        edge = ripple * math.sin(t * 17 + phase + (1.9 if s > 0 else 0)) * abs(s) ** 2.2 * min(1, 6 * t)
        rise = fold * w * (abs(s) ** 1.2) - 0.10 * w * abs(s) ** 3 + edge
        return tuple(p + side * (s * w * (1 - 0.12 * fold)) + up * rise)
    me.grid(at, [k / 6 - 1 for k in range(13)], [k / 60 for k in (*range(0, 48, 4), 48, 51, 53, 55, 56, 57, 58, 59, 60)], mat)


def fig(m, seed=1):
    """The tall plant: a thin trunk that splits, and big leaves around every branch."""
    q, dice = TALL_PLANT, random.Random(seed)
    earth, top = q["pot_high"] - 2.5, q["high"]
    trunk, leaves = Mesh("fig trunk", m["stem"], m["stalk"]), Mesh("fig leaves", m["fig_leaf"], m["stalk"])
    sway = lambda k: dice.uniform(-k, k)
    split = dice.uniform(72, 80)
    main = spline([(0, 0, earth - 2, 1.75), (sway(0.8), sway(0.8), earth + 14, 1.55), (sway(1.6), sway(1.6), 60, 1.4),
                   (sway(1.5), sway(1.5), split, 1.35)], 10)
    turn, branches = dice.uniform(0, 6.28), []
    ends = ((13, top - 13), (17, top - 30), (15, top - 44))
    for k, (out, z) in enumerate(ends):
        a = turn + k * 2.2 + sway(0.25)
        c, s = math.cos(a), math.sin(a)
        x, y, _, r = main[-1]
        branches.append(spline([(x, y, split - 3, r * 0.9), (x + c * out * 0.45, y + s * out * 0.45, split + (z - split) * 0.28, 1.0),
                                (x + c * out * 0.85, y + s * out * 0.85, split + (z - split) * 0.65, 0.8),
                                (x + c * out, y + s * out, z, 0.45)], 12))
    for line in [main] + branches:
        trunk.rings([[(x + r * math.cos(b), y + r * math.sin(b), z) for b in (2 * math.pi * n / 14 for n in range(14))] for x, y, z, r in line])
    spin = dice.uniform(0, 6.28)
    for n, line in enumerate([main] + branches):
        count = (6, 23, 19, 16)[n]
        for k in range(count):
            t = 0.60 + 0.36 * k / count if n == 0 else 0.16 + 0.84 * k / (count - 1)
            x, y, z, r = line[min(round(t * (len(line) - 1)), len(line) - 1)]
            spin += GOLDEN + sway(0.22)
            young = max(0, t - 0.8) / 0.2 if n else 0                       # the last leaves are small and stand up
            long = dice.uniform(23, 31) * (1 - 0.42 * young)
            fig_leaf(leaves, (x + r * 0.8 * math.cos(spin), y + r * 0.8 * math.sin(spin), z), spin, 0.38 + 0.80 * young + sway(0.32), long, dice, 0)
    high = max(v[2] for v in leaves.verts) * 100
    fit = (top - split) / (high - split)                                    # exactly as tall as on our list
    for me in (trunk, leaves):
        me.verts = [(x, y, z if z * 100 < split else (split + (z * 100 - split) * fit) / 100) for x, y, z in me.verts]
    leaves.solid = False
    return [pot(m, "fig pot", q["pot"], q["pot_high"], "pot_light"), trunk.object((0, 0, earth), smooth=50), leaves.object((0, 0, split), smooth=60)]


# ---- the snake plant ---------------------------------------------------------------------------------
SWORD = spline([(0.0, 0.52), (0.18, 0.72), (0.42, 0.98), (0.60, 1.0), (0.78, 0.80), (0.90, 0.46), (0.965, 0.19), (1.0, 0.012)], 6)


def sword(me, x, y, z, turn, lean, long, wide, dice):
    """One stiff leaf: hollow like a gutter, a little twisted, with a sharp point."""
    twist, bend, steps = dice.uniform(-0.9, 0.9), dice.uniform(-0.10, 0.22), 30
    face = turn + dice.uniform(-0.5, 0.5)
    q, spine = Vector((x, y, z)), []
    for k in range(steps + 1):
        t = k / steps
        a = lean + bend * t
        way = Vector((math.cos(turn) * math.sin(a), math.sin(turn) * math.sin(a), math.cos(a)))
        b = face + twist * t
        out = Vector((math.cos(b), math.sin(b), 0))
        out = (out - way * out.dot(way)).normalized()
        spine.append((q.copy(), way.cross(out), out))
        q += way * long / steps

    def at(side):
        def point(s, v):
            t = v / long
            p, across, out = spine[round(t * steps)]
            w = wide / 2 * profile(SWORD, t)
            hollow = 0.42 * (1 - 0.55 * t)
            wave = 0.10 * w * math.sin(t * 13 + turn * 3) * s * abs(s)
            thick = 0.22 * (1 - s * s) * (1 - 0.7 * t)
            return tuple(p + across * (s * w) - out * (hollow * w * s * s) + out * (wave + side * thick))
        return point
    us, vs = [k / 5 - 1 for k in range(11)], [long * k / steps for k in range(steps + 1)]
    for side in (1, -1):
        me.grid(at(side), us, vs, 0)


def snake(m, seed=1):
    """The lower plant: pointed leaves that stand up, dark bands, yellow edges."""
    q, dice = LOW_PLANT, random.Random(seed + 40)
    earth, top = q["pot_high"] - 3.2, q["high"]
    me, spin = Mesh("snake plant leaves", m["sword_leaf"]), dice.uniform(0, 6.28)
    count = 17
    for k in range(count):
        t = k / (count - 1)
        spin += GOLDEN + dice.uniform(-0.3, 0.3)
        r = 0.6 + 5.2 * math.sqrt(t)
        long = (top - earth) * (1.0 - 0.50 * t ** 1.3) * dice.uniform(0.90, 1.0)
        sword(me, r * math.cos(spin), r * math.sin(spin), earth - 0.6, spin, 0.03 + 0.34 * t * dice.uniform(0.75, 1.15), long,
              dice.uniform(4.3, 5.4) * (1 - 0.12 * t), dice)
    high = max(v[2] for v in me.verts) * 100
    fit = (top - earth) / (high - earth)
    me.verts = [(x, y, (earth + (z * 100 - earth) * fit) / 100) for x, y, z in me.verts]
    me.solid = False
    return [pot(m, "snake plant pot", q["pot"], q["pot_high"], "pot_dark", 1.0, 0.76), me.object((0, 0, earth), smooth=60)]
