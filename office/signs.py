"""The two signs on the long wall above the desks: marks and letters cut from a board.

The drawings are not in this repository. They are looked for in the folder OFFICE_SIGNS, or where the
given material is kept. Without them the model is made without signs.
"""
import math
import os
from collections import Counter

from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

from office import looks, svg
from office.flat import L
from office.mesh import Mesh
from office.sizes import SIGN_THICK, SIGN_TOP, SIGNS

FOLDER = os.environ.get("OFFICE_SIGNS") or os.path.expanduser("~/work/demo/office-3d-material/signs")


def linear(colour):
    """A colour of the drawing, #RRGGBB, as Blender wants it."""
    v = [int(colour[k:k + 2], 16) / 255 for k in (1, 3, 5)]
    return tuple(q / 12.92 if q <= 0.04045 else ((q + 0.055) / 1.055) ** 2.4 for q in v)


def sheet(rings):
    """The rings filled with triangles, the holes left open: points, triangles, and the edges around it."""
    points, edges = [], []
    for r in rings:
        n = len(points)
        points += [Vector(q) for q in r]
        edges += [(n + k, n + (k + 1) % len(r)) for k in range(len(r))]
    points, _, faces, *_ = delaunay_2d_cdt(points, edges, [], 0, 1e-6)
    middle = lambda f: tuple(sum(points[k][i] for k in f) / len(f) for i in (0, 1))
    faces = [f for f in faces if svg.filled(middle(f), rings)]
    sides = Counter(tuple(sorted(q)) for f in faces for q in zip(f, f[1:] + f[:1]))
    return [tuple(q) for q in points], [tuple(f) for f in faces], [q for q, times in sides.items() if times == 1]


def piece(name, mat, rings, thick, right):
    """One shape, cut from a board. The left of the drawing is far from the terrace: we look at a south wall."""
    south = L["south"]
    points, front, around = sheet(rings)
    n = len(points)
    faces = front + [tuple(k + n for k in f) for f in front] + [(a, b, b + n, a + n) for a, b in around]
    me = Mesh(name, mat)
    me._add([(right - u, south - d, SIGN_TOP - v) for d in (0, thick) for u, v in points], faces, 0)
    us, vs = [q[0] for q in points], [q[1] for q in points]
    middle = (right - (min(us) + max(us)) / 2, south, SIGN_TOP - (min(vs) + max(vs)) / 2)
    return me.object(middle, smooth=30)


def drawing(sign):
    """Where the drawing of a sign is, or None."""
    path = os.path.join(FOLDER, sign["file"])
    return path if os.path.exists(path) else None


def size(sign):
    """Width and height, read from its drawing."""
    points = [q for _, rings in svg.shapes(drawing(sign)) for r in rings for q in r]
    return tuple(max(q[k] for q in points) - min(q[k] for q in points) for k in (0, 1))


def make(m):
    """For every sign the pieces of its mark, from the middle outwards, and its letters, in reading order."""
    made = {}
    for sign in SIGNS:
        path = drawing(sign)
        if not path:
            print("no drawing for the sign", sign["name"])
            continue
        parts = dict(mark=[], letters=[])
        for colour, rings in svg.shapes(path):
            if colour not in m:
                m[colour] = looks.material("sign " + colour, linear(colour), 0.55, spec=0.3, glow=0.10)       # like the wall
            kind = "letters" if min(v for r in rings for _, v in r) > sign["letters_from"] else "mark"
            name = f"sign {sign['name']} {kind} {len(parts[kind]) + 1}"
            parts[kind].append(piece(name, m[colour], rings, SIGN_THICK[kind], sign["place"][1]))
        spots = [ob.location for ob in parts["mark"]]
        middle = Vector([(min(q[k] for q in spots) + max(q[k] for q in spots)) / 2 for k in range(3)])
        parts["mark"].sort(key=lambda ob: (round((ob.location - middle).length, 2),
                                           math.atan2(ob.location.z - middle.z, ob.location.x - middle.x)))
        made[sign["name"]] = parts
    return made
