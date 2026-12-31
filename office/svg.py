"""Reads the shapes of a simple SVG drawing: outlines as rings of points, in the units of the drawing.

Knows what the sign files use: groups, paths with M L H V C Z, circles and ellipses, and
translate, scale and rotate. Anything else stops with an error, so that nothing gets lost quietly.
"""
import math
import re
import xml.etree.ElementTree as ET

ROUND = 0.01                         # how far a piece of a curve may be off, in units of the drawing
NUMBER = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"
SAME = (1, 0, 0, 1, 0, 0)


def times(m, n):
    """First n, then m. A matrix is a, b, c, d, e, f as in SVG."""
    a, b, c, d, e, f = m
    p, q, r, s, t, u = n
    return (a * p + c * q, b * p + d * q, a * r + c * s, b * r + d * s, a * t + c * u + e, b * t + d * u + f)


def matrix(text):
    m = SAME
    for kind, inside in re.findall(r"(\w+)\s*\(([^)]*)\)", text or ""):
        v = [float(q) for q in re.findall(NUMBER, inside)]
        if kind == "translate":
            n = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif kind == "scale":
            n = (v[0], 0, 0, v[-1], 0, 0)
        elif kind == "rotate":
            c, s = math.cos(math.radians(v[0])), math.sin(math.radians(v[0]))
            x, y = v[1:] or (0, 0)
            n = (c, s, -s, c, x - c * x + s * y, y - s * x - c * y)
        else:
            raise ValueError(f"unknown transform {kind}")
        m = times(m, n)
    return m


def put(m, x, y):
    return (m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5])


def curve(a, b, c, d):
    """The points of a curve after its start, just enough of them to look round."""
    bend = max(math.hypot(p[0] - 2 * q[0] + r[0], p[1] - 2 * q[1] + r[1]) for p, q, r in ((a, b, c), (b, c, d)))
    n = max(1, math.ceil(math.sqrt(0.75 * bend / ROUND)))
    points = []
    for k in range(1, n + 1):
        t, s = k / n, 1 - k / n
        w = (s ** 3, 3 * s * s * t, 3 * s * t * t, t ** 3)
        points.append(tuple(sum(q * p[i] for q, p in zip(w, (a, b, c, d))) for i in (0, 1)))
    return points


def rings_of_path(text, m):
    rings, at, kind, need = [], (0.0, 0.0), None, dict(M=2, L=2, H=1, V=1, C=6)
    if set(re.findall(r"[A-Za-z]", re.sub(NUMBER, " ", text))) - set("MLHVCZ"):
        raise ValueError("unknown command in a path")
    items = re.findall(rf"[MLHVCZ]|{NUMBER}", text)
    while items:
        if items[0] in "MLHVCZ":
            kind = items.pop(0)
            if kind == "Z":
                at = first
                continue
        v = [float(items.pop(0)) for _ in range(need[kind])]
        if kind == "M":
            at = first = (v[0], v[1])
            rings.append([put(m, *at)])
            kind = "L"
        elif kind == "C":
            q = [at, v[:2], v[2:4], v[4:]]
            rings[-1] += curve(*[put(m, *p) for p in q])
            at = tuple(v[4:])
        else:
            at = (v[0], v[1]) if kind == "L" else (v[0], at[1]) if kind == "H" else (at[0], v[0])
            rings[-1].append(put(m, *at))
    return rings


def clean(ring):
    """No point twice: the last one is often the first one again."""
    made = []
    for q in ring:
        if not made or math.dist(q, made[-1]) > 1e-3:
            made.append(q)
    while len(made) > 1 and math.dist(made[0], made[-1]) <= 1e-3:
        made.pop()
    return made


def area(ring):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1])) / 2


def inside(q, ring):
    x, y, yes = *q, False
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            yes = not yes
    return yes


def filled(q, rings):
    """Is this point painted? A ring that runs the other way round inside another one is a hole."""
    return sum(math.copysign(1, area(r)) for r in rings if inside(q, r)) != 0


def shapes(path):
    """Every shape as (colour, rings), in the order of the file.

    A ring that lies completely under a later shape is left out: nobody could see it.
    """
    found = []

    def walk(node, m):
        m = times(m, matrix(node.get("transform")))
        kind = node.tag.split("}")[-1] if isinstance(node.tag, str) else None      # None: a comment
        if kind in ("svg", "g"):
            for child in node:
                walk(child, m)
        elif kind == "path":
            found.append((node.get("fill"), rings_of_path(node.get("d"), m)))
        elif kind in ("circle", "ellipse"):
            x, y = float(node.get("cx")), float(node.get("cy"))
            rx = float(node.get("r") or node.get("rx"))
            ry = float(node.get("r") or node.get("ry"))
            found.append((node.get("fill"), [[put(m, x + rx * math.cos(k * math.pi / 32), y + ry * math.sin(k * math.pi / 32))
                                              for k in range(64)]]))
        elif kind:
            raise ValueError(f"unknown shape {kind}")
    walk(ET.parse(path).getroot(), SAME)
    found = [(colour, [r for r in map(clean, rings) if len(r) > 2]) for colour, rings in found]
    seen = []
    for i, (colour, rings) in enumerate(found):
        above = [max(later, key=lambda r: abs(area(r))) for _, later in found[i + 1:]]
        rings = [r for r in rings if not any(all(inside(q, top) for q in r) for top in above)]
        if rings:
            seen.append((colour, rings))
    return seen
