"""The chairs: the office chair, the brown chair of the meeting room, and the bar stool.

Every one is made around the middle of its place: x to the right, y to the front, z up.
"""
import math

from office.mesh import Mesh, flat_bar, inset, mirrored, oval, rounded, spline
from office.sizes import BAR_STOOL, MEETING_CHAIR, OFFICE_CHAIR


def smooth(k):
    k = min(max(k, 0), 1)
    return k * k * (3 - 2 * k)


# ---- the office chair ----------------------------------------------------------------------
# The back leans: height, place of the mesh in the middle
LEAN = spline([(52, -17.0), (62, -17.6), (74, -19.4), (88, -22.6), (100, -26.0), (112, -29.6)], 12)
BACK = mirrored([(0, 110.6), (9, 110.5), (17, 109.8), (22.6, 107.4), (25.6, 102.5), (25.7, 95), (24.5, 83), (22.8, 70),
                 (21.2, 60), (18.2, 55.4), (9, 54.6), (0, 54.5)])
WINDOW = mirrored([(0, 106.4), (9, 106.3), (15, 105.6), (18.7, 103.4), (20.1, 99.5), (19.9, 93), (18.7, 82), (17.0, 70),
                   (15.6, 62), (13.2, 59.2), (7, 58.8), (0, 58.8)])
Y_SHAPE = mirrored([(0, 87.4), (5, 88.4), (10.5, 91.6), (15.5, 96.2), (19.6, 101.2), (22.6, 103.2), (24.2, 99.5), (23.8, 93.5),
                    (20.4, 90.6), (15.6, 87.6), (11, 83.6), (8.0, 79.0), (6.7, 73), (6.4, 66), (6.6, 59), (6.2, 55.6), (0, 55.2)])


def leaning(z):
    """How far back the back is at a height."""
    for (z0, y0), (z1, y1) in zip(LEAN, LEAN[1:]):
        if z <= z1:
            break
    return y0 + (y1 - y0) * (z - z0) / (z1 - z0)


def back_at(x, z, behind=0.0):
    """The sides of the back come forward, so that it holds the one who sits in it."""
    return x, leaning(z) + 3.4 * (x / 25) ** 2 - behind, z


def star(m):
    """The base: five legs with castors, and the column."""
    me = Mesh("chair base", m["chair_plastic"], m["rubber"], m["chrome"])
    me.lathe(0, 0, [(3.6, 6.4), (4.9, 7.0), (5.2, 9), (4.9, 12), (4.0, 13.2), (3.4, 13.4)], 0)
    me.lathe(0, 0, [(3.3, 13), (3.3, 25), (3.0, 25.4)], 0)
    me.lathe(0, 0, [(1.4, 25), (1.4, 36)], 2, 24)
    for k in range(5):
        a = math.radians(90 + 72 * k)                                # one leg to the back
        c, s = math.cos(a), -math.sin(a)
        at = lambda r, t, z: (r * c - t * s, r * s + t * c, z)
        across = (-s, c, 0)
        me.limb([(*at(3, 0, 10.0), 6.2, 4.8), (*at(11, 0, 9.9), 5.4, 4.2), (*at(20, 0, 8.9), 4.6, 3.3),
                 (*at(28.4, 0, 7.6), 3.9, 2.5)], across, round_ends=True)
        r = 29.7
        me.rings([[at(r - 1 + u, v, z) for u, v, _ in oval(0, 0, 0, q, q, 20)] for q, z in ((0.9, 5), (0.9, 7.6))], 0)
        hood = [(3.1 * math.cos(b), 2.95 + 3.1 * math.sin(b)) for b in (math.pi * k / 14 for k in range(15))]
        shell = hood + [(u * 0.88, 2.95 + (h - 2.95) * 0.88) for u, h in hood[::-1]]
        me.rings([[at(r + u, t, h) for u, h in shell] for t in (-0.55, 0.55)])
        for side in (-1, 1):
            wheel = lambda q, t: [at(r + q * math.cos(b), side * t, 2.9 + q * math.sin(b))
                                  for b in (2 * math.pi * k / 32 for k in range(32))]
            me.rings([wheel(2.6, 0.62), wheel(2.9, 0.85), wheel(2.9, 2.1), wheel(2.6, 2.4)], 1)
            me.rings([wheel(1.7, 2.35), wheel(1.6, 2.55)], 0)
    return me.object(smooth=40)


def seat(m):
    """The black seat on its shell, and the box with the levers under it."""
    q = OFFICE_CHAIR
    top, front = q["seat"], q["depth"] / 2
    shape = mirrored([(0, front), (13, front - 0.4), (21.5, front - 2.6), (25.2, front - 8), (25.7, 13), (24.7, 0), (22.9, -10),
                      (19, -15.6), (10, -17.3), (0, -17.5)])

    def warp(x, y, z):                                                # the front edge falls, the sides come up a little
        k = max(y - 17, 0) / 16
        return x, y, z - 3.4 * k * k + 0.9 * (x / 25) ** 2 * (z > 44)
    me = Mesh("chair seat", m["chair_cloth"], m["chair_plastic"], m["chrome"], m["rubber"])
    me.pad(shape, 42.2, top - 1.1, 2.6, 1.0, 0, warp, 1.6)
    me.pad(inset(shape, 1.5), 39.6, 42.8, 0.5, 0, 1, warp, 2.4)
    seam = [warp(x, y, 44.0) for x, y in inset(shape, -0.04)]
    me.tube(seam + seam[:1], 0.13, 3, 6)
    me.pad([(x, y + 2) for x, y in rounded(17, 25, 3)], 34.2, 40.2, 0.8, 0, 1)
    for s, y in ((-1, 6), (1, 6), (1, -4)):
        me.tube([(s * 7, y, 37), (s * 19, y, 37.2)], 0.5, 1, 12)
        me.limb([(s * 18.5, y, 37.2, 2.6, 0.9), (s * 21, y, 37.3, 3.0, 1.1), (s * 24, y, 37.5, 2.8, 0.9)], (0, 1, 0), 1, round_ends=True)
    return me.object((0, 0, top), smooth=40)


def arms(m):
    """Wide flat armrests on posts that slide in themselves."""
    me = Mesh("chair arms", m["chair_plastic"], m["rubber"])
    half = OFFICE_CHAIR["width"] / 2
    shape = mirrored([(0, 13.7), (2.9, 13.3), (4.5, 11.2), (5.2, 5), (5.15, -3), (4.3, -10), (2.9, -13), (0, -13.6)], 5)
    wide = max(x for x, _ in shape)
    for s in (-1, 1):
        x = s * (half - wide)
        me.pad([(x + u, 8 + v) for u, v in shape], 68.0, 70.9, 1.15, 0.25, 1, None, 0.7)
        me.pad([(x + u * 0.62, 7 + v * 0.62) for u, v in shape], 66.6, 68.4, 0.3, 0, 0)
        me.limb([(x, 5.4, 51, 3.5, 6.8), (x, 6.0, 58, 3.6, 6.8), (x, 6.6, 67.2, 3.8, 7.2)], section=flat_bar(1.2))
        me.limb([(s * 8, 3.4, 38.6, 5.4, 2.0), (s * 17, 3.4, 38.4, 5.4, 2.1), (s * 24, 3.6, 39.2, 5.4, 2.4), (x - s * 0.3, 4.2, 43.0, 5.4, 2.5),
                 (x, 4.9, 48, 5.4, 2.5), (x, 5.6, 55, 5.4, 2.5)], (0, 1, 0), 0, flat_bar(1.0))
    return me.object((0, 5, 62), smooth=40)


def back_frame(m):
    """Behind the mesh: the rim, the Y, and the arm that carries them from under the seat."""
    me = Mesh("chair back frame", m["chair_plastic"])
    me.plate([BACK, WINDOW], lambda x, z, w: back_at(x, z, 0.25 + w), 1.7, 0.7)
    far = lambda x, z: 0.9 + 2.6 * (1 - smooth(abs(x) / 21)) + 1.2 * smooth((74 - z) / 18)
    me.plate([Y_SHAPE], lambda x, z, w: back_at(x, z, far(x, z) + w), 2.3, 0.95)
    me.limb([(0, -6, 36.8, 11, 3.6), (0, -14, 37.0, 11, 3.8), (0, -20.5, 40.2, 11, 3.9), (0, -23.0, 47, 10.6, 3.6), (0, -22.9, 56, 10, 3.2),
             (0, -23.0, 64, 9, 2.6), (0, -23.4, 71, 7.4, 1.6)], round_ends=True)
    for s in (-1, 1):                                                   # two struts out to the rim, behind the roll
        me.limb([(s * 3, -23.4, 57, 4.4, 2.2), (s * 11, -21.6, 60.5, 4.0, 2.0), (s * 19.4, -17.6, 65, 3.4, 1.6)], (0, 0, 1), round_ends=True)
    return me.object((0, -20, 56), smooth=40)


def back_mesh(m):
    me = Mesh("chair back mesh", m["chair_mesh"], m["chair_plastic"])
    me.sheet([inset(BACK, 0.35)], back_at, 1.6)
    rim = [back_at(x, z, 0.25) for x, z in BACK]
    me.limb([(*q, 1.0, 0.8) for q in rim[::3]], (0, 1, 0), 1, steps=3, closed=True)
    me.solid = False
    return me.object((0, -22, 82), smooth=60)


def roll(m):
    """The round lumbar roll in front of the lower back. Mesh all around, dark inside."""
    y0, z0, half, deep, high = -11.6, 66.4, 20.8, 6.1, 8.3
    me = Mesh("chair lumbar roll", m["chair_mesh"], m["chair_plastic"])
    bend = lambda x: 2.0 * (x / 20) ** 2                               # it follows the curve of the back
    slim = lambda x: 1 - 0.10 * smooth((abs(x) - 15) / 6)

    def at(u, v, k=1.0):
        a = v / 7.25 + math.pi / 2
        return u, y0 + bend(u) - deep * k * slim(u) * math.sin(a), z0 + high * k * slim(u) * math.cos(a)
    turn = 7.25 * 2 * math.pi
    me.grid(at, [half * (k / 14 - 1) for k in range(29)], [turn * k / 56 for k in range(57)])
    ring = lambda x, k: [at(x, turn * n / 40, k) for n in range(40)]
    for s in (-1, 1):                                                   # the round ends, and a band under the mesh
        me.rings([ring(s * (half - 4.6), 0.93), ring(s * (half - 4.4), 0.97), ring(s * (half - 0.2), 0.975), ring(s * (half + 0.35), 0.99),
                  ring(s * (half + 0.9), 0.94), ring(s * (half + 1.3), 0.82), ring(s * (half + 1.45), 0.6)], 1)
    me.rings([ring(x, 0.955) for x in (-17, -9, 0, 9, 17)], 1)
    for s in (-1, 1):
        me.limb([(s * 9, y0 - 3, z0, 7, 2.4), (s * 9, y0 - 11.2, z0 - 1, 6, 2.0)], (0, 0, 1), 1)
    return me.object((0, y0, z0), smooth=45)


def headrest(m):
    """A curved mesh between two hoops, on an arm that comes from the back."""
    z0, y0, high, deep = OFFICE_CHAIR["high"] - 8.59, -25.6, 8.5, 4.4
    turn = 7.0                                                          # cm of cloth for one radian

    def at(u, v, out=0.0):
        a = v / turn
        return (u, y0 + (deep + out) * math.cos(a) + 1.9 * (u / 18) ** 2 + 0.05 * v, z0 + (high + out) * math.sin(a))
    edge = rounded(36.6, 27.5, 3.2, 6)
    me = Mesh("chair headrest", m["chair_mesh"], m["chair_plastic"])
    me.sheet([inset(edge, 0.3)], at, 1.3)
    me.plate([edge, rounded(28.4, 15.0, 3.0, 6)], lambda u, v, w: at(u, v, -0.25 - w), 1.1, 0.45, 1.6, 1)
    for s in (-1, 1):
        hoop = [(s * 17.3, y0 + (deep - 0.6) * math.cos(a) + 1.75, z0 + (high - 0.75) * math.sin(a), 2.5, 1.7)
                for a in (2 * math.pi * k / 14 for k in range(14))]
        me.limb(hoop, mat=1, steps=4, closed=True)
    for x in (-1.9, 1.9):                                               # the slide, to set the height
        me.limb([(x, y0 - 1.7, z0 - 7.6, 1.2, 1.2), (x, y0 - 2.6, z0, 1.2, 1.2), (x, y0 - 1.7, z0 + 7.6, 1.2, 1.2)], mat=1, round_ends=True)
    me.limb([(0, y0 - 3.4, z0 + 4.2, 5.4, 1.5), (0, y0 - 6.0, z0 + 2.6, 5.2, 1.7), (0, y0 - 6.3, z0 - 3.5, 4.8, 1.8), (0, y0 - 6.0, z0 - 9.5, 5.0, 1.9),
             (0, y0 - 5.2, z0 - 15, 6.6, 1.9)], mat=1, round_ends=True)
    return me.object((0, y0, z0 - 9), smooth=45)


def office_chair(m):
    """Black mesh in three parts, and a Y behind it. Drawn in the middle of its heights."""
    return [star(m), seat(m), arms(m), back_frame(m), back_mesh(m), roll(m), headrest(m)]


# ---- the chair of the meeting room ------------------------------------------------------------
def chair_frame(m):
    """One flat chrome bar: under the seat, down in front, back on the floor. The chair swings on it."""
    q = MEETING_CHAIR
    wide, thick = 2.8, 1.2
    x, front, back, top = q["width"] / 2 - 2.0, q["depth"] / 2 - thick / 2, -q["depth"] / 2 + 3.5, 38.9
    line = [(-13, top)]
    for (cy, cz), r, a0 in (((front - 6, top - 6), 6, 90), ((front - 8, thick / 2 + 8), 8, 0)):
        line += [(cy + r * math.cos(math.radians(a0 - a)), cz + r * math.sin(math.radians(a0 - a))) for a in range(0, 91, 9)]
    line += [(-10, thick / 2), (back + wide / 2, thick / 2)]
    me = Mesh("meeting chair frame", m["chrome"], m["rubber"])
    section = flat_bar(0.28)
    for s in (-1, 1):
        me.limb([(s * x, y, z, wide, thick) for y, z in line], section=section, steps=1)
        for y in (front - 13, back + 5):
            me.box(s * x - 1, y - 1.5, 0, s * x + 1, y + 1.5, 0.12, 1)
    me.limb([(-x - wide / 2, back, thick / 2, wide, thick), (x + wide / 2, back, thick / 2, wide, thick)], (0, 1, 0), section=section, steps=1)
    for y in (-8, 16):
        me.box(-x, y - 1.5, top - 0.5, x, y + 1.5, top + 0.4)
    return me.object((0, 0, 0), smooth=35)


def brown_seat(m):
    q = MEETING_CHAIR
    w = q["width"]
    top = q["seat"]
    shape = [(x, 8.6 + y) for x, y in rounded(w, 45.6, 4.2, 8)]
    warp = lambda x, y, z: (x, y, z - 0.05 * max(8 - y, 0) - 1.1 * (max(y - 20, 0) / 11) ** 2)
    me = Mesh("meeting chair seat", m["brown_cloth"], m["thread"])
    me.pad(shape, 39.5, top - 0.9, 2.3, 0.9, 0, warp, 1.6)
    rim = [warp(x, y, top - 2.7) for x, y in inset(shape, 0.22)]
    me.tube(rim + rim[:1], 0.16, 0, 6)
    me.stitches([warp(x, y, top - 2.15) for x, y in inset(shape, 0.12)], 1)
    return me.object((0, 6, 40), smooth=50)


def brown_back(m):
    """High and curved: it holds the lower back, leans, and rolls back at the top."""
    q = MEETING_CHAIR
    end = q["high"]
    # y, z, width, thickness
    spine = spline([(-17.6, 38.6, 43.4, 6.0), (-16.6, 44, 44.7, 7.2), (-16.4, 52, 44.7, 7.6), (-17.9, 61, 44.6, 7.0), (-20.6, 70, 44.4, 6.2),
                    (-23.6, 79, 44.0, 5.5), (-26.2, 87, 43.6, 5.0), (-28.5, 93.5, 43.2, 4.6), (-29.96, end - 2.05, 42.8, 4.1)], 16)
    me = Mesh("meeting chair back", m["brown_cloth"], m["thread"])
    n, rings, front, sides, rear = len(spine), [], [], ([], []), ([], [])
    seams = (81.5, 86.5, 91.5)                                          # the three lines across, near the top

    def frame_at(i):
        (y0, z0), (y1, z1) = spine[max(i - 1, 0)][:2], spine[min(i + 1, n - 1)][:2]
        d = math.hypot(y1 - y0, z1 - z0)
        return (y1 - y0) / d, (z1 - z0) / d
    for i, (y, z, w, t) in enumerate(spine):
        a, b = frame_at(i)                                              # along the back; (b, -a) points to the front
        ends = [(0, 0)]
        if i in (0, n - 1):
            sign = -1 if i == 0 else 1
            ends = [(sign * t / 2 * math.sin(c), t / 2 * (1 - math.cos(c))) for c in (math.pi / 2 * k / 8 for k in range(9))]
            ends = ends[::-1] if i == 0 else ends
        dent = sum(0.42 * math.exp(-((z - s) / 0.55) ** 2) for s in seams)
        for out, less in ends:
            ring = []
            for u, v in rounded(max(w - 1.3 * less, 1), max(t - 2 * less, 0.03), 2.4 if t > 4.9 else t / 2 - 0.05, 7):
                flat = smooth((w / 2 - abs(u)) / 3)
                v += (0.55 * (1 - (2 * u / w) ** 2) - dent) * flat if v > 0 else 0        # soft in the middle
                ring.append((u, y + a * out + b * v, z + b * out - a * v))
            rings.append(ring)
        if 41 < z < end - 3:
            for k, s in enumerate((-1, 1)):
                sides[k].append((s * (w / 2 + 0.03), y - b * t * 0.18, z + a * t * 0.18))
                rear[k].append((s * (w / 2 - 6 - 4 * smooth((z - 45) / 40)), y - b * (t / 2 + 0.03), z + a * (t / 2 + 0.03)))
    me.rings(rings)
    for z in seams:
        i = min(range(n), key=lambda k: abs(spine[k][1] - z))
        y, z, w, t = spine[i]
        a, b = frame_at(i)
        line = []
        for k in range(41):
            u = (k / 20 - 1) * (w / 2 - 1.2)
            v = t / 2 + (0.55 * (1 - (2 * u / w) ** 2) - 0.40) * smooth((w / 2 - abs(u)) / 3) + 0.02
            line.append((u, y + b * v, z - a * v))
        me.stitches(line, 1, r=0.075)
    for line in (*sides, *rear):
        me.stitches(line, 1)
    return me.object((0, -18, 40), smooth=60)


def meeting_chair(m):
    """The brown cantilever chair with chrome legs."""
    return [chair_frame(m), brown_seat(m), brown_back(m)]


# ---- the bar stool -----------------------------------------------------------------------------
def bar_stool(m):
    """A soft shell on four thin black legs with a ring for the feet. No photo: the shape is ours."""
    q = BAR_STOOL
    w, d, top, high = q["width"] / 2, q["depth"] / 2, q["seat"], q["high"]
    legs = Mesh("bar stool legs", m["black_steel"], m["rubber"])
    foot = lambda sx, sy, z: (sx * (21.4 - 9.4 * z / 68), sy * (d - 1.3 - 10.7 * z / 68) + 0.0, z)
    corners = ((-1, 1), (1, 1), (1, -1), (-1, -1))
    for sx, sy in corners:
        legs.tube([foot(sx, sy, 0.5), foot(sx, sy, 68)], 1.2, 0, 20)
        legs.disc(*foot(sx, sy, 0)[:2], 0, 0.8, 1.3, 1, 20)
    ring = [foot(sx, sy, 29) for sx, sy in corners]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        legs.tube([a, b], 0.95, 0, 16)
    legs.pad(rounded(27, 27, 3), 67, 68.6, 0.4)
    made = [legs.object(smooth=40)]

    seat_ = Mesh("bar stool seat", m["vintage"], m["dark_thread"])
    shape = mirrored([(0, d - 0.24), (11, d - 0.9), (18.6, d - 4.7), (21.8, 12), (22.6, 0), (20.4, -12), (13, -19.4), (0, -21.6)])
    warp = lambda x, y, z: (x, y, z - 1.6 * (max(y - 14, 0) / 12) ** 2)
    seat_.pad(shape, 68.4, top - 1.2, 2.6, 1.2, 0, warp, 2.0)
    seam = [warp(x, y, top - 3.6) for x, y in inset(shape, -0.02)]
    seat_.tube(seam + seam[:1], 0.22, 0, 8)
    made.append(seat_.object((0, 0, 68), smooth=50))

    shell = Mesh("bar stool back", m["vintage"], m["dark_thread"])
    thick, knots, line = 3.4, [], []
    for k in range(29):
        a = math.radians(-112 + 8 * k)                                   # 0 is the middle of the back
        rise = smooth((math.cos(a) + 0.42) / 1.25)
        z1, z0 = 78.5 + (high - 78.5) * rise, 69.0
        lean = 1.6 * rise
        x, y = (w - thick / 2 - 0.125) * math.sin(a), -(d - thick / 2 - 1.28) * math.cos(a) - lean * math.cos(a) * 0.75
        knots.append((x, y, (z0 + z1) / 2, z1 - z0, thick))
        line.append((x * 1.0, y, z1 - 3.0, math.sin(a), -math.cos(a)))
    soft = lambda wide, t: rounded(wide, t, t / 2 - 0.02, 7)
    shell.limb(knots, (0, 0, 1), 0, soft, 4, round_ends=True)
    for side in (-1, 1):                                                 # a seam under the upper edge, inside and outside
        shell.stitches([(x + side * (thick / 2 + 0.02) * nx, y + side * (thick / 2 + 0.02) * ny, z) for x, y, z, nx, ny in line[1:-1]], 1, r=0.07)
    made.append(shell.object((0, -10, 70), smooth=50))
    return made
