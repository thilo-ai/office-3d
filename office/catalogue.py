"""Every piece from our list on its own, on an empty floor, and then all of them side by side.

A piece stands under one holder, an empty object. Moving the holder moves the whole piece.
"""
import math
from collections import namedtuple

import bpy
from mathutils import Vector

from office import chairs, desks, flat, glass_wall, kitchen, looks, meeting, plants, server_room, show, signs
from office.flat import L
from office.mesh import P, TAG, Mesh
from office.sizes import (BAR_STOOL, BAR_TABLE, BATHROOM, BLOCK, COOLING_UNIT, COUNT, DESK, FRIDGE, GLASS_WALL, LOW_PLANT, MEETING_CHAIR, MEETING_TABLE, OFFICE_CHAIR,
                          PRINTER, SERVER_FLOOR, SERVER_RACK, SIDEBOARD, SIGN_TOP, SIGNS, TALL_PLANT, TV, UPPER, UNIT_D, WHITEBOARD)

PLINTH = 45                                          # under the printer
BACKDROP = (0.597, 0.572, 0.535)                      # the empty floor and what is behind it


# ---- pieces that were made for their place in the flat ------------------------------------------
def moved(objects, middle, turn):
    """Take them from their place on the plan and turn them to the front."""
    c, a = Vector(P(*middle)), math.radians(turn)
    for ob in objects:
        q = ob.location - c
        ob.location = (q.x * math.cos(a) - q.y * math.sin(a), q.x * math.sin(a) + q.y * math.cos(a), q.z)
        ob.rotation_euler.z = a
    return objects


def fixed_places():
    """Where the pieces stand that have one place in the flat: a rectangle on the plan, lower and upper edge, and where the front looks to."""
    k, f, b, room, glass = kitchen.PLACE, flat.FIX, BATHROOM, server_room.PLACE, glass_wall.PLACE
    tank, bowl, ledge, hung = f["bath1_tank"], f["bath1_bowl"], f["bath2_ledge"], f["bath2_bowl"]
    out = {
        "kitchen": (*k["block"], 0, UPPER[1], "W"), "fridge": (*k["fridge"], 0, FRIDGE["height"], "N"),
        "server rack": (*room["rack"], SERVER_FLOOR, SERVER_RACK["high"], "S"),
        "cooling unit": (*room["unit"], SERVER_FLOOR, COOLING_UNIT["high"], "S"),
        "glass wall": (glass["frame"][0], glass["opening"][1], glass["frame"][1], glass["opening"][3], 0, GLASS_WALL["height"], "W"),
        "basin 1": (*f["bath1_basin"], 28, 190, "S"), "basin 2": (*f["bath2_cabinet"], 28, 190, "W"),
        "toilet 1": (tank[0], tank[1], bowl[2], tank[3], 0, b["tank"], "E"),
        "toilet 2": (ledge[0], hung[1], ledge[2], ledge[3], 0, b["ledge"], "N"),
        "bathtub": (*f["bathtub"], 0, b["tub"], "W"), "shower": (*f["shower"], 0, 217, "N"),
    }
    for sign, key in zip(SIGNS, SIGN_KEYS):
        if signs.drawing(sign):
            out[key] = (sign["place"][0], L["south"] - 4, sign["place"][1], L["south"], SIGN_TOP - signs.size(sign)[1], SIGN_TOP, "N")
    return out


SIGN_KEYS = ["sign " + q["name"].lower() for q in SIGNS]
FIXED = fixed_places()
TURNED = {"S": 0, "W": 90, "N": 180, "E": 270}         # so that the front looks to the reader


def here(key, objects, back=False):
    """A piece out of the flat, turned to the reader. back: the wall behind it is at y = 0, not its middle."""
    x0, y0, x1, y1, _, _, faces = FIXED[key]
    x, y = (x0 + x1) / 2, (y0 + y1) / 2
    if back:
        x, y = {"S": (x, y0), "N": (x, y1), "W": (x1, y), "E": (x0, y)}[faces]
    return moved(objects, (x, y), TURNED[faces])


def fridge(m):
    return here("fridge", [kitchen.fridge(m)])


def block(m):
    """The kitchen without the pipe, which belongs to the flat. Its back is at y = 0, like things on a wall."""
    k = kitchen
    return here("kitchen", k.plinth(m) + k.bodies(m) + k.worktops(m) + k.fronts(m) + [k.sink(m), k.tap(m), k.hob(m)] + k.uppers(m) + [k.hood(m)], True)


def on_the_floor(objects):
    """Down from the thin floor of the server room."""
    for ob in objects:
        ob.location.z -= SERVER_FLOOR / 100
    return objects


def rack(m):
    return on_the_floor(here("server rack", [server_room.rack_body(m)] + [ob for some in server_room.devices(m) for ob in some]))


def cooling_unit(m):
    return on_the_floor(here("cooling unit", server_room.cooling_unit(m)))


def glass(m):
    """The glass wall with its door half open."""
    parts = glass_wall.make(m)
    glass_wall.slide_door(parts["door"], 0.5)
    return here("glass wall", [ob for some in parts.values() for ob in some])


def sign(name):
    def build(m):
        parts = signs.make(m)
        for other in parts:
            for ob in (q for some in parts[other].values() for q in some if other != name):
                bpy.data.objects.remove(ob)
        return here("sign " + name.lower(), parts[name]["mark"] + parts[name]["letters"], True)
    return build


def one_basin(n):
    def build(m):
        made = flat.basins(m)
        bpy.data.objects.remove(made[1 - n])
        return here(f"basin {n + 1}", [made[n]], True)
    return build


# ---- the list --------------------------------------------------------------------------------------
Piece = namedtuple("Piece", "name size count make wall")       # wall: width and height of a piece of wall behind it
three = lambda q: f"{q['width']} × {q['depth']} × {q['high']} cm"


def plan_size(key):
    """Width × depth of a piece that has its place on the plan, seen from its front."""
    x0, y0, x1, y1, _, _, faces = FIXED[key]
    w, d = (x1 - x0, y1 - y0) if faces in "NS" else (y1 - y0, x1 - x0)
    return f"{w:g} × {d:g}"


PIECES = {
    "desk 140": Piece("Desk 140", f"140 × {DESK['depth']} × {DESK['high']} cm", COUNT["desk 140"], lambda m: desks.desk(m, 140), None),
    "desk 120": Piece("Desk 120", f"120 × {DESK['depth']} × {DESK['high']} cm", COUNT["desk 120"], lambda m: desks.desk(m, 120), None),
    "office chair": Piece("Office chair", "{width} × {depth} × {lowest} to {highest} cm".format(**OFFICE_CHAIR), COUNT["office chair"], chairs.office_chair, None),
    "meeting table": Piece("Meeting table", three(MEETING_TABLE), COUNT["meeting table"], meeting.meeting_table, None),
    "meeting chair": Piece("Meeting chair", three(MEETING_CHAIR), COUNT["meeting chair"], chairs.meeting_chair, None),
    "sideboard": Piece("Sideboard", three(SIDEBOARD), COUNT["sideboard"], meeting.sideboard, None),
    "printer": Piece("Printer", three(PRINTER), COUNT["printer"], meeting.printer, None),
    "whiteboard": Piece("Whiteboard", "{width} × {high} cm".format(**WHITEBOARD), COUNT["whiteboard"], meeting.whiteboard, (230, 235)),
    "tv": Piece("TV, 65 inch", "{width} × {high} cm".format(**TV), COUNT["tv"], meeting.tv, (195, 235)),
    "bar table": Piece("Bar table", three(BAR_TABLE), COUNT["bar table"], meeting.bar_table, None),
    "bar stool": Piece("Bar stool", three(BAR_STOOL), COUNT["bar stool"], chairs.bar_stool, None),
    "fig": Piece("Tall plant", f"{TALL_PLANT['high']} cm high", COUNT["tall plant"], lambda m: plants.fig(m, 1), None),
    "fig 2": Piece("", "", 0, lambda m: plants.fig(m, 2), None),
    "snake": Piece("Low plant", f"{LOW_PLANT['high']} cm high", COUNT["low plant"], lambda m: plants.snake(m, 1), None),
    "snake 2": Piece("", "", 0, lambda m: plants.snake(m, 2), None),
    "fridge": Piece("Fridge-freezer", "{width} × {depth} × {height} cm".format(**FRIDGE), 1, fridge, None),
    "kitchen": Piece("Kitchen", f"{BLOCK} × {UNIT_D} × {UPPER[1]} cm", 1, block, (300, 258)),
    "glass wall": Piece("Glass wall with door", "{opening} × {depth} × {height} cm".format(**GLASS_WALL), 1, glass, None),
    "server rack": Piece("Server rack", three(SERVER_RACK), 1, rack, None),
    "cooling unit": Piece("Cooling unit", three(COOLING_UNIT), 1, cooling_unit, None),
    "basin 1": Piece("Basin, bathroom 1", f"{plan_size('basin 1')} × {BATHROOM['basin']} cm", 1, one_basin(0), (110, 205)),
    "basin 2": Piece("Basin, bathroom 2", f"{plan_size('basin 2')} × {BATHROOM['basin']} cm", 1, one_basin(1), (190, 205)),
    "toilet 1": Piece("Toilet, bathroom 1", f"{plan_size('toilet 1')} × {BATHROOM['tank']} cm", 1,
                      lambda m: here("toilet 1", [flat.standing_toilet(m)]), None),
    "toilet 2": Piece("Toilet, bathroom 2", f"{plan_size('toilet 2')} × {BATHROOM['ledge']} cm", 1, lambda m: here("toilet 2", flat.hung_toilet(m)), None),
    "bathtub": Piece("Bathtub", f"{plan_size('bathtub')} × {BATHROOM['tub']} cm", 1, lambda m: here("bathtub", [flat.bathtub(m)], True), (180, 150)),
    "shower": Piece("Shower", f"{plan_size('shower')} cm, glass {BATHROOM['glass']} cm high", 1, lambda m: here("shower", flat.shower(m), True), (110, 235)),
}
for q, key in zip(SIGNS, SIGN_KEYS):                 # without their drawings there are no signs
    if key in FIXED:
        wide, high = signs.size(q)
        PIECES[key] = Piece(f"Sign {q['name']}", f"{wide:.0f} × {high:.0f} cm", 1, sign(q["name"]), (wide + 28, 258))
ORDER = [key for key in PIECES if key not in SIGN_KEYS]
ORDER[ORDER.index("glass wall") + 1:ORDER.index("glass wall") + 1] = [key for key in SIGN_KEYS if key in PIECES]        # the signs after the glass wall
PIECES = {key: PIECES[key] for key in ORDER}
ASSUMED = ("tv", "fig", "snake", "server rack", "cooling unit")       # their sizes are not from an order
NOTES = {"glass wall": "Planned, not ordered yet"}

COLOURS = {                                          # in words, for people; from the orders, the messages and our own choice
    "desk 140": "White top and white steel legs", "desk 120": "White top and white steel legs",
    "office chair": "Black mesh, black fabric seat", "meeting table": "Oak and matt cashmere", "meeting chair": "Light warm brown fabric, chrome legs",
    "sideboard": "Matt cashmere, oak top", "printer": "White", "whiteboard": "White, dark aluminium frame", "tv": "Black",
    "bar table": "Graphite top, black steel", "bar stool": "Worn grey-brown fabric, black steel", "fig": "Green, light pot", "snake": "Green with light edges, dark pot",
    "fridge": "Brushed stainless steel", "kitchen": "Matt grey-beige fronts, dark worktop, steel hood",
    "glass wall": "Black frame, clear glass", "server rack": "Black steel", "cooling unit": "White, black grilles", "basin 1": "White, steel tap",
    "basin 2": "White, steel tap", "toilet 1": "White", "toilet 2": "White, grey-brown ledge", "bathtub": "White, steel tap",
    "shower": "Steel, clear glass", "sign thilo": "Black and yellow", "sign digital cube": "Green"}


# ---- the empty floor --------------------------------------------------------------------------------
def far_floor(n):
    """The floor melts into the backdrop, so that there is no edge and no horizon."""
    x, y, _ = n.xyz(n.where())
    away = n.m("SQRT", n.m("ADD", n.m("MULTIPLY", x, x), n.m("MULTIPLY", y, y)))
    s = n.add("ShaderNodeBsdfPrincipled", {"Base Color": (0.40, 0.393, 0.378, 1), "Roughness": 0.8, "Specular IOR Level": 0.1})
    e = n.add("ShaderNodeEmission", ((*BACKDROP, 1), 1.0))
    n.add("ShaderNodeOutputMaterial", (n.add("ShaderNodeMixShader", (n.step(away, 7.0, 17.0), s, e)),))


def studio(m):
    """Empty floor, soft light from above, and bright fields around it that chrome and steel can mirror."""
    scene = bpy.data.scenes[0]
    m["floor"] = bpy.data.materials.new("empty floor")
    far_floor(looks.Nodes(m["floor"].node_tree))
    m["panel"] = looks.material("panel", (0.70, 0.695, 0.68), 0.9, spec=0.2)
    m["label"] = looks.material("label", (0.055, 0.055, 0.06), 0.8, spec=0.1)
    m["small label"] = looks.material("small label", (0.16, 0.16, 0.165), 0.8, spec=0.1)
    me = Mesh("empty floor", m["floor"])
    me.box(-9000, -9000, -10, 9000, 9000, 0)
    me.object()
    world = bpy.data.worlds.new("studio")
    scene.world = world
    n = looks.Nodes(world.node_tree)
    x, y, z = n.xyz(n.add("ShaderNodeTexCoord", out="Generated"))
    turn = n.m("ARCTAN2", y, x)
    field = lambda a, w: n.step(n.m("ABSOLUTE", n.m("SUBTRACT", turn, a)), w, w * 0.6)
    strips = n.m("MAXIMUM", n.m("MAXIMUM", field(-2.4, 0.36), field(-0.88, 0.46)), field(1.9, 0.3))
    strips = n.m("MULTIPLY", strips, n.m("MULTIPLY", n.step(z, 0.02, 0.15), n.step(z, 0.95, 0.70)))
    top = n.step(z, 0.72, 0.92)
    bright = n.m("ADD", 0.30, n.m("ADD", n.m("MULTIPLY", strips, 1.25), n.m("MULTIPLY", top, 0.9)))
    around = n.add("ShaderNodeBackground", ((1.0, 0.99, 0.97, 1), bright))
    seen = n.add("ShaderNodeBackground", ((*BACKDROP, 1), 1.0))
    eye = n.add("ShaderNodeLightPath", out="Is Camera Ray")
    n.add("ShaderNodeOutputWorld", (n.add("ShaderNodeMixShader", (eye, around, seen)),))
    for name, power, wide, way, colour in (("key", 2.1, 22, (0.60, 0.50, -0.95), (1.0, 0.965, 0.91)),
                                           ("fill", 0.45, 40, (-0.85, 0.45, -0.45), (0.90, 0.95, 1.0)),
                                           ("rim", 0.9, 14, (-0.35, -0.9, -0.45), (1.0, 1.0, 1.0))):
        data = bpy.data.lights.new(name, "SUN")
        data.energy, data.angle, data.color = power, math.radians(wide), colour
        data.use_shadow = name == "key"                       # one shadow is enough
        ob = bpy.data.objects.new(name, data)
        ob.rotation_euler = Vector(way).to_track_quat("-Z", "Y").to_euler()
        bpy.data.collections[TAG].objects.link(ob)
    show.look(scene)
    scene.eevee.shadow_ray_count, scene.eevee.shadow_step_count = 3, 6
    scene.eevee.fast_gi_distance = 0.35


def label(m, holder, key, y, size):
    """Name, size and number of pieces, written on the floor in front of the piece."""
    q = PIECES[key]
    made = []
    small = q.size + (f"   ·   {q.count} pieces" if q.count > 1 else "")
    for name, body, high, mat, down in (("label", q.name, size, "label", 0), ("small label", small, size * 0.62, "small label", size)):
        ob = bpy.data.objects.new(name, desks.write(name, body, high, [m[mat]], align="CENTER", fine=4))
        bpy.data.collections[TAG].objects.link(ob)
        ob.parent = holder
        ob.location = P(0, y + down, 0.15)
        made.append(ob)
    return made


Stand = namedtuple("Stand", "holder parts wall labels front")


def stand(m, key, x=0.0, y=0.0, size=11):
    """One piece at a place on the floor. Its front looks to the reader. Pieces for a wall bring a piece of wall.

    size: of the letters in front of it.
    """
    q = PIECES[key]
    holder = bpy.data.objects.new("holder " + key, None)
    bpy.data.collections[TAG].objects.link(holder)
    parts, wall = q.make(m), []
    if q.wall:
        me = Mesh("panel", m["panel"])
        me.box(-q.wall[0] / 2, -9, 0, q.wall[0] / 2, -0.05, q.wall[1])
        wall.append(me.object((0, 0, 0), round_edges=0.3, smooth=35))
    if key == "printer":                                          # it stands on something, not on the floor
        me = Mesh("panel", m["panel"])
        me.box(-26, -26, 0, 26, 26, PLINTH)
        wall.append(me.object((0, 0, 0), round_edges=0.3, smooth=35))
        for ob in parts:
            ob.location.z += PLINTH / 100
    for ob in wall + parts:
        ob.parent = holder
    bpy.context.view_layer.update()
    front = max([-ob.matrix_world.translation.y * 100 - min((ob.matrix_world.to_3x3() @ Vector(c)).y for c in ob.bound_box) * 100
                 for ob in wall + parts])
    labels = label(m, holder, key, front + 8 + size, size) if q.name else []
    holder.location = P(x, y)
    return Stand(holder, parts, wall, labels, front)


# ---- the catalogue: where everything stands ------------------------------------------------------------
ROWS = [                                              # from the back to the front: y, free between two pieces, pieces
    (-1050, 45, [("sign thilo", 96), ("glass wall", 330), ("kitchen", 300), ("shower", 110), ("sign digital cube", 140)]),
    (-440, 42, [("fig", 80), ("basin 2", 190), ("whiteboard", 230), ("fridge", 70), ("tv", 195), ("basin 1", 110), ("fig 2", 80)]),
    (-30, 46, [("sideboard", 178), ("desk 140", 140), ("meeting table", 220), ("desk 120", 120), ("bathtub", 180), ("bar table", 120)]),
    (325, 62, [("snake", 45), ("toilet 1", 60), ("toilet 2", 95), ("server rack", 60), ("cooling unit", 60), ("office chair", 70),
               ("meeting chair", 60), ("bar stool", 60), ("printer", 60), ("snake 2", 45)]),
]
ROWS = [(y, gap, [q for q in row if q[0] in PIECES]) for y, gap, row in ROWS]


SET_BACK = {"shower": 130}                           # its glass comes far to the front


def places():
    """Where every piece stands: {key: (x, y)}."""
    out = {}
    for y, gap, row in ROWS:
        x = -(sum(w for _, w in row) + gap * (len(row) - 1)) / 2
        for key, wide in row:
            out[key] = (x + wide / 2, y - SET_BACK.get(key, 0))
            x += wide + gap
    return out


def begin():
    """An empty floor, and all materials."""
    show.clear()
    scene = bpy.data.scenes[0]
    scene.collection.children.link(bpy.data.collections.new(TAG))
    m = looks.make()
    studio(m)
    return m


def make():
    """The whole catalogue as it is at the end."""
    m = begin()
    return {key: stand(m, key, *at, 19) for key, at in places().items()}


# ---- views ------------------------------------------------------------------------------------------------
# A view here is what show.orbit() takes: a point on the floor and its height, turn, down, away, lens.
WHOLE = (0, -325, 80, -4, 27, 36, 143)
near = lambda z, turn, down, away, lens=100, x=0, y=0: (x, y, z, turn, down, away, lens)
VIEWS = {                                             # for every piece alone: the views one after another
    "desk 140": [near(62, 24, 20, 4.6), near(84, -14, 17, 3.0), near(98, -8, 7, 1.7, x=-14)],
    "desk 120": [near(62, -28, 18, 4.3), near(62, -20, 14, 4.0)],
    "office chair": [near(56, 26, 14, 4.2), near(86, 14, 8, 2.05), near(88, 152, 9, 2.6), near(66, 205, 12, 3.4)],
    "meeting table": [near(40, 26, 20, 5.0), near(48, 40, 13, 3.8)],
    "meeting chair": [near(42, 34, 15, 3.4), near(74, 58, 14, 1.75), near(50, 118, 11, 2.9)],
    "sideboard": [near(42, -26, 18, 4.6), near(52, -5, 11, 2.7, x=22)],
    "printer": [near(PLINTH + 9, 26, 24, 2.3), near(PLINTH + 14, 14, 27, 1.7)],
    "whiteboard": [near(104, 20, 9, 7.6), near(114, 12, 6, 6.0)],
    "tv": [near(104, -20, 9, 7.6), near(114, -12, 6, 5.8)],
    "bar table": [near(48, 28, 17, 4.0), near(50, 18, 14, 3.7)],
    "bar stool": [near(40, 28, 15, 3.4), near(58, 48, 13, 2.6)],
    "fig": [near(72, 14, 9, 5.0), near(118, 26, 7, 2.0), near(82, 40, 8, 4.2)],
    "fig 2": [near(72, 14, 9, 5.0)],
    "snake": [near(14, 14, 22, 2.3), near(34, 28, 20, 1.0), near(24, 40, 15, 1.7)],
    "snake 2": [near(14, 14, 22, 2.3)],
    "fridge": [near(84, 24, 11, 6.8), near(96, 14, 8, 5.6)],
    "kitchen": [near(104, 22, 13, 8.8), near(108, 12, 11, 7.8)],
    "glass wall": [near(118, 24, 11, 10.5)], "server rack": [near(48, 24, 16, 4.0)], "cooling unit": [near(38, 24, 16, 3.4)],
    "basin 1": [near(100, 24, 12, 6.0)], "basin 2": [near(100, 24, 12, 7.0)], "toilet 1": [near(40, 30, 18, 3.4)],
    "toilet 2": [near(52, 24, 16, 4.4)], "bathtub": [near(60, 24, 22, 6.0)], "shower": [near(108, 24, 12, 8.0)],
    "sign thilo": [near(150, 20, 9, 7.6)], "sign digital cube": [near(150, 20, 9, 7.6)],
}


def lamps_of(stand_):
    return [q for ob in stand_.parts for q in ob.children if q.type == "LIGHT"]


def switch(ob, on=True):
    """A lamp that belongs to a piece goes on, or off."""
    watts = ob.data.energy

    def go(k):
        ob.data.energy = watts * (show.soft(k) if on else 1 - k)
    return go


# ---- the jobs ------------------------------------------------------------------------------------------------
def leave(stand_):
    """Goes off to the left, out of the picture."""
    start = stand_.holder.location.copy()

    def go(k):
        if k > 0:
            stand_.holder.location.x = start.x - 9.0 * k * k
        if k >= 1:
            stand_.holder.scale = (0, 0, 0)
    return go


def come(key, n, ob):
    """How a part gets to its place."""
    if key in ("fig", "snake", "fig 2", "snake 2") and n:
        return show.grow(ob)
    if key in ("whiteboard", "tv") or (key == "sideboard" and "door" in ob.name) or ob.name.startswith(("front", "oven", "upper", "hood")):
        return show.slide(ob, y=0.8)
    return show.drop(ob, 0.7)


# piece, seconds for the whole of it, seconds in which its parts come
WORK = [("desk 140", 10.0, 3.6), ("desk 120", 4.4, 1.6), ("office chair", 14.0, 4.6)]
MEET = [("meeting table", 6.6, 2.4), ("meeting chair", 9.6, 2.0), ("sideboard", 7.4, 3.4), ("printer", 4.0, 1.2),
        ("whiteboard", 3.6, 0.6), ("tv", 3.8, 0.6)]
REST = [("bar table", 4.0, 1.0), ("bar stool", 5.2, 1.4), ("fig", 8.6, 2.6), ("snake", 7.4, 2.0), ("fridge", 4.0, 0.6),
        ("kitchen", 7.0, 3.8)]


def alone(group):
    """The pieces of a group one after another: each is put together, looked at, and goes away again."""
    m = begin()
    show.dress_window()
    moves, keys, t = [], [], 0.0
    for i, (key, seconds, building) in enumerate(group):
        s, begin_, last = stand(m, key), t + 0.25, i == len(group) - 1
        for ob in s.wall:
            moves.append((begin_, 0.5, show.rise(ob)))
        for ob in s.labels:
            moves.append((begin_ + 0.2, 0.5, show.grow(ob)))
        gap = building / len(s.parts)
        for n, ob in enumerate(s.parts):
            long = 1.5 if key in ("fig", "snake") and n else 0.7
            moves.append((begin_ + 0.3 + n * gap, long, come(key, n, ob)))
        for ob in lamps_of(s):
            moves.append((begin_ + 0.6 + building, 0.8, switch(ob)))
            if not last:
                off = switch(ob, False)
                moves.append((t + seconds - 0.55, 0.3, lambda k, off=off: k and off(k)))
        views = VIEWS[key]
        ready = t + 0.3 + (building * 0.6 if len(views) > 1 else 0)
        stops = [t + 0.35] + [ready + (t + seconds - 1.0 - ready) * k / (len(views) - 1) for k in range(1, len(views))]
        keys += list(zip(stops, views))
        t += seconds
        if last:
            keys.append((t, views[-1]))
        else:
            moves.append((t - 0.55, 0.6, leave(s)))
    keys[0] = (0.0, keys[0][1])
    yield from show.play(moves, Path(keys))


class Path(show.Camera):
    """The camera turns around the piece, always the short way, and never goes straight through it."""

    def __init__(self, keys):
        fixed, turn = [], None
        for t, v in keys:
            v = list(v)
            if turn is not None:
                v[3] = turn + (v[3] - turn + 180) % 360 - 180
            turn = v[3]
            fixed.append((t, v))
        super().__init__(fixed)

    def at(self, t):
        return show.orbit(*super().at(t))


def everything():
    """All pieces side by side, row by row. About 32 seconds."""
    m = begin()
    show.dress_window()
    moves, t = [], 0.6
    stands = {key: stand(m, key, *at, 19) for key, at in places().items()}
    for _, _, row in ROWS:
        for key, _ in row:
            s = stands[key]
            moves.append((t, 0.8, show.drop(s.holder, 0.9)))
            moves += [(t + 1.0, 0.8, switch(ob)) for ob in lamps_of(s)]
            t += 0.42
        t += 0.5
    yield from show.play(moves, Path([
        (0.0, (-330, -1000, 110, -10, 13, 9.5, 92)), (3.0, (260, -1000, 110, 2, 14, 12.0, 92)),
        (6.6, (0, -600, 90, -5, 19, 16.0, 92)), (9.8, (0, -200, 60, 5, 23, 18.0, 92)), (15.0, WHOLE), (17.0, WHOLE),
        (20.5, (-260, 160, 55, 12, 19, 9.0, 92)), (25.0, (260, 160, 55, -12, 19, 9.0, 92)), (30.0, WHOLE), (32.0, WHOLE)]))
