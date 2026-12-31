"""The oak slats on the TV wall: from floor to ceiling, over the whole free wall beside bathroom 2."""
import bpy

from office.flat import L
from office.mesh import TAG, Mesh
from office.sizes import CEILING, SLATS

X, Y0, Y1 = L["meet_x"], L["bath2_wall"], L["south"]
GAP = (Y1 - Y0 - SLATS["count"] * SLATS["wide"]) / (SLATS["count"] - 1)       # the first and the last slat end with the wall


def make(m):
    """The black felt and the slats. The slats share one mesh; the first and the last are closed down to the wall."""
    q = SLATS
    wide, deep, felt, n = q["wide"], q["depth"], q["felt"], q["count"]
    back = Mesh("slats felt", m["felt"])
    back.box(X, Y0 + wide, 0, X + felt, Y1 - wide, CEILING)

    def slat(y, d0):
        me = Mesh("slat", m["light_oak_z"])
        me.box(X + d0, y, 0, X + deep, y + wide, CEILING)
        return me.object((X, y, 0), round_edges=0.12, smooth=35)
    first, last = slat(Y0, 0), slat(Y1 - wide, 0)
    row = [slat(Y0 + wide + GAP, felt)]
    for k in range(2, n - 1):
        ob = row[0].copy()
        ob.location.y -= (k - 1) * (wide + GAP) / 100
        bpy.data.collections[TAG].objects.link(ob)
        row.append(ob)
    return dict(back=[back.object((X, Y0, 0))], slats=[first] + row + [last])
