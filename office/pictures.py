"""The pictures on the walls, one of them in a frame of light oak.

The files are not in this repository. They are looked for in the folder OFFICE_PICTURES, or where the
given material is kept. A picture without its file is left out.
"""
import os

import bpy

from office import looks
from office.flat import L
from office.mesh import Mesh, on_wall
from office.sizes import PICTURE_DEPTH, PICTURE_FRAME, PICTURES, pictures

FOLDER = os.environ.get("OFFICE_PICTURES") or os.path.expanduser("~/work/demo/office-3d-material/pictures")
PLACES = pictures(L)
RIGHT = dict(S=1, W=1, N=-1, E=-1)              # which way along the wall is right, for somebody who looks at it


def cropped(image, wide, high):
    """The part of the file that is seen, as (u0, u1, v0, v1): never stretched, cut evenly at two sides."""
    have, want = image.size[0] / image.size[1], wide / high
    u, v = min(want / have, 1) / 2, min(have / want, 1) / 2
    return 0.5 - u, 0.5 + u, 0.5 - v, 0.5 + v


def hang(m, q, path):
    x, y, z, faces = PLACES[q["name"]]
    w, h = (k / 2 for k in q["size"])
    f, right, name = PICTURE_FRAME, RIGHT[faces], "picture " + q["name"]
    image = bpy.data.images.load(path)
    image.name = name
    surface = looks.material(name, rough=0.6, spec=0.25, glow=0.10,                   # lit like the wall
                             build=lambda n: {"Base Color": n.add("ShaderNodeTexImage", image=image)})
    front = f["depth"] - f["back"] if q["framed"] else PICTURE_DEPTH
    me = Mesh(name, surface, m["canvas"])
    me.place = on_wall(x, y, faces)
    me.box(-w, 0, z - h, w, front - 0.05, z + h, 1)
    u0, u1, v0, v1 = cropped(image, *q["size"])
    n = len(me.verts)
    me.quad(*[(right * a * w, front, z + b * h) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    me.uv.update({n: (u0, v0), n + 1: (u1, v0), n + 2: (u1, v1), n + 3: (u0, v1)})
    made = [me.object((x, y, z))]
    if q["framed"]:
        along = "light_oak_x" if faces in "NS" else "light_oak_y"
        bars = Mesh(name + " frame", m[along], m["light_oak_z"])
        bars.place = me.place
        turns = [(-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)]
        section = [(0, 0), (f["depth"], 0), (f["depth"], f["wide"]), (0, f["wide"])]       # out of the wall, outwards
        for k, ends in enumerate(zip(turns, turns[1:])):                                   # each bar is cut at 45 degrees
            bars.rings([[(a * (w + e), d, z + b * (h + e)) for d, e in section] for a, b in ends], k % 2)
        made.append(bars.object((x, y, z), round_edges=0.1, smooth=35))
    return made


def make(m):
    """For every picture its objects, in the order in which they are hung."""
    made = {}
    for q in PICTURES:
        path = os.path.join(FOLDER, q["file"])
        if os.path.exists(path):
            made[q["name"]] = hang(m, q, path)
        else:
            print("no file for the picture", q["name"])
    return made
