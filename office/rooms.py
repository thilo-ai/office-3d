"""The furniture in the rooms: every piece from the list at its place on the plan.

A piece stands under one holder, an empty object. Pieces of the same kind share their meshes.
"""
import math
from collections import Counter, namedtuple

import bpy

from office import carpet, chairs, desks, meeting, plants
from office.flat import L
from office.mesh import P, TAG
from office.sizes import SIDEBOARD, rooms

TURN = dict(S=0, E=90, N=180, W=270)                  # the front of a piece looks south when it is made
ON_WALL = ("tv", "whiteboard")
MAKE = {
    "desk 140": lambda m: desks.desk(m, 140), "desk 120": lambda m: desks.desk(m, 120),
    "office chair": chairs.office_chair, "meeting chair": chairs.meeting_chair, "bar stool": chairs.bar_stool,
    "meeting table": meeting.meeting_table, "sideboard": meeting.sideboard, "printer": meeting.printer,
    "whiteboard": meeting.whiteboard, "tv": meeting.tv, "bar table": meeting.bar_table,
}
PLANTS = {"tall plant": plants.fig, "low plant": plants.snake}        # each one is a different plant
PLACES = rooms(L)
Piece = namedtuple("Piece", "place holder parts")


def height(place):
    """What a piece stands on: the floor, the carpet, or the sideboard. Things on the wall keep their height."""
    if place.piece in ON_WALL:
        return 0
    return carpet.under(place.x, place.y) + (SIDEBOARD["high"] + 0.05 if place.piece == "printer" else 0)


def family(ob):
    return [ob] + [q for c in ob.children for q in family(c)]


def twin(ob, parent=None):
    """The same object once more, with everything on it. The mesh is shared."""
    new = ob.copy()
    bpy.data.collections[TAG].objects.link(new)
    if parent:
        new.parent = parent
    for c in ob.children:
        twin(c, new)
    return new


def make(m):
    """All pieces, in the order in which they move in."""
    first, count, made = {}, Counter(), []
    for place in PLACES:
        key = place.piece
        count[key] += 1
        if key in PLANTS:
            parts = PLANTS[key](m, count[key])
        elif key in first:
            parts = [twin(ob) for ob in first[key]]
        else:
            parts = first[key] = MAKE[key](m)
        made.append((place, parts))
    pieces = []
    for place, parts in made:                         # the holders come last, so that a twin never copies one
        holder = bpy.data.objects.new("holder " + place.piece, None)
        bpy.data.collections[TAG].objects.link(holder)
        for ob in parts:
            ob.parent = holder
        holder.location = P(place.x, place.y, height(place))
        holder.rotation_euler.z = math.radians(TURN[place.faces])
        pieces.append(Piece(place, holder, parts))
    return pieces
