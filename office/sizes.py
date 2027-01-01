"""All sizes of the flat, in centimetres. Everything else is made from this file.

Every size knows its value now, where that value comes from, and what the first
plan (the design drawing) said. A size measured with a tape always wins.
"""

from collections import namedtuple

TAPE = "measured"            # measured with a tape
PLAN = "design, printed"     # printed on the design drawing, not measured
DRAWN = "design, drawn"      # read from the lines of the design drawing, not measured
CALC = "calculated"          # follows from measured sizes, not measured itself

Size = namedtuple("Size", "room label now source first first_source")

SIZES = {
    # Small office
    "small_w": Size("Small office", "Length", 478, TAPE, 480, PLAN),
    "small_d": Size("Small office", "Depth", 208, TAPE, 215, PLAN),
    "small_pier_n": Size("Small office", "Terrace wall, north of the door", 50, TAPE, 50, DRAWN),
    "small_glass": Size("Small office", "Terrace door", 153, TAPE, 155, DRAWN),
    "small_pier_s": Size("Small office", "Terrace wall, south of the door", 5, TAPE, 10, DRAWN),
    "small_to_door": Size("Small office", "Terrace wall to the room door", 317, TAPE, 337, PLAN),
    "small_door": Size("Small office", "Room door with its frame", 102, TAPE, 90, DRAWN),
    "small_after_door": Size("Small office", "Room door to the east wall", 59, TAPE, 65, DRAWN),
    # Big office with the kitchen
    "big_w": Size("Big office", "Length", 811, PLAN, 811, PLAN),
    "big_d": Size("Big office", "Depth", 388, TAPE, 398, PLAN),
    "big_pier_n": Size("Big office", "Terrace wall, north of the door", 58, TAPE, 58, DRAWN),
    "big_glass": Size("Big office", "Sliding terrace door", 275, TAPE, 280, DRAWN),
    "big_pier_s": Size("Big office", "Terrace wall, south of the door", 55, TAPE, 60, DRAWN),
    "big_after_door": Size("Big office", "Small office door to the end of the wall", 205, TAPE, 209, DRAWN),
    "big_to_hall": Size("Big office", "Opening to the hallway", 124, DRAWN, 124, DRAWN),
    "hall_stub": Size("Big office", "Wall end beside the hallway", 63, DRAWN, 63, DRAWN),
    "to_short_wall": Size("Big office", "Terrace wall to the short wall", 482, TAPE, 484, PLAN),
    "short_wall_t": Size("Big office", "Short wall, thickness", 14, TAPE, 12, DRAWN),
    "short_wall_d": Size("Big office", "Short wall, length", 58, TAPE, 63, DRAWN),
    "niche_w": Size("Big office", "Niche, short wall to vent block", 246, CALC, 244, DRAWN),
    "vent_w": Size("Big office", "Vent block, width", 69, TAPE, 67, DRAWN),
    "vent_d": Size("Big office", "Vent block, depth", 35, TAPE, 34, DRAWN),
    "kitchen_free": Size("Big office", "Kitchen wall, free length", 280, TAPE, 282, DRAWN),
    "kitchen_n": Size("Big office", "Kitchen wall, north of the free length", 73, CALC, 82, DRAWN),
    # Office for three
    "three_w": Size("Office for three", "Length", 445, TAPE, 450, PLAN),
    "three_d": Size("Office for three", "Depth", 285, TAPE, 297, PLAN),
    "three_pier_n": Size("Office for three", "Window wall, north of the window", 43, TAPE, 45, DRAWN),
    "three_glass": Size("Office for three", "Window", 183, TAPE, 183, DRAWN),
    "three_pier_s": Size("Office for three", "Window wall, south of the window", 60, TAPE, 69, DRAWN),
    "three_to_door": Size("Office for three", "North wall to the door", 183, TAPE, 197, DRAWN),
    "three_door": Size("Office for three", "Door with its frame", 103, TAPE, 90, DRAWN),
    # Meeting room
    "meet_w": Size("Meeting room", "Length", 443, TAPE, 450, PLAN),
    "meet_d": Size("Meeting room", "Depth", 308, TAPE, 316, PLAN),
    "meet_pier_n": Size("Meeting room", "Window wall, north of the window", 56, TAPE, 44, DRAWN),
    "meet_glass": Size("Meeting room", "Window", 182, TAPE, 182, DRAWN),
    "meet_pier_s": Size("Meeting room", "Window wall, south of the window", 69, TAPE, 90, DRAWN),
    "passage": Size("Meeting room", "Passage beside the TV wall", 108, TAPE, 110, DRAWN),
    "tv_wall": Size("Meeting room", "TV wall", 198, TAPE, 206, DRAWN),
    # Rooms that were not measured
    "bath1_w": Size("Bathroom 1", "Length", 285, PLAN, 285, PLAN),
    "bath1_d": Size("Bathroom 1", "Depth", 165, PLAN, 175, DRAWN),
    "bath2_w": Size("Bathroom 2", "Length", 285, PLAN, 285, PLAN),
    "bath2_d": Size("Bathroom 2", "Depth", 186, CALC, 194, DRAWN),
    "hall_d": Size("Hallway", "Narrow part, width", 110, PLAN, 110, PLAN),
    "wc_w": Size("WC", "Width", 120, PLAN, 120, PLAN),
    "wc_d": Size("WC", "Depth", 174, CALC, 181, DRAWN),
    "storage_w": Size("Storage", "Width", 130, DRAWN, 130, DRAWN),
    "storage_d": Size("Storage", "Depth", 71, DRAWN, 71, DRAWN),
    "terrace_l": Size("Terrace", "Length", 590, PLAN, 590, PLAN),
    "terrace_d": Size("Terrace", "Depth", 140, DRAWN, 140, DRAWN),
    "entrance": Size("Hallway", "Entrance door", 100, DRAWN, 100, DRAWN),
    # Walls. The measured plan calls every wall thickness approximate, so the
    # walls take up what is left between two measured rooms.
    "wall": Size("Walls", "Inner walls, usual thickness", 12, DRAWN, 12, DRAWN),
    "wall_three_meet": Size("Walls", "Between office for three and meeting room", 15, CALC, 12, DRAWN),
    "wall_bath1_hall": Size("Walls", "Between bathroom 1 and hallway", 10, CALC, 12, DRAWN),
    "wall_wc_e": Size("Walls", "East wall of the WC", 14, CALC, 12, DRAWN),
    "wall_tv": Size("Walls", "Between bathroom 2 and meeting room", 14, CALC, 12, DRAWN),
    "wall_stub": Size("Walls", "Wall end beside the hallway, thickness", 8, CALC, 12, DRAWN),
}

CEILING = 261                       # both plans
DOOR_CLEAR = 82                     # measured in the small office
OUTER_WALL, FACADE = 30, 20         # drawn
DIAGONAL_SMALL_OFFICE = 514         # measured; 478 x 208 would give 521

# Heights on the measured plan. The first plan has none; the third column is
# what was estimated from the photos before.
HEIGHTS = [
    ("Window sill, office for three", "61", "57"),
    ("Window sill, meeting room", "61", "none"),
    ("Window height, office for three and meeting room", "186, so the top is at 247", "top at 244"),
    ("Double terrace door, small office", "about 245", "244"),
    ("Sliding terrace door, big office", "about 240", "244"),
    ("Radiator, meeting room", "55", "none"),
    ("Water connections, kitchen wall", "55", "none"),
]

WATER = (155, 169.5, 181)           # measured, from the north end of the kitchen wall
TILES = 80                          # about; tiled strip in front of the kitchen wall

AREAS = [                           # m2: room, first plan, measured plan
    ("Small office", "10.3", "9.9"),
    ("Big office with the kitchen", "not given", "31.2"),
    ("Office for three", "13.4", "12.7"),
    ("Meeting room", "14.2", "13.6"),
]


def layout(which="now"):
    """Walls, openings and rooms as rectangles (x0, y0, x1, y1).

    x runs east from the inside of the terrace wall, y runs south from the
    inside of the north wall. which="first" gives the design drawing.
    """
    s = {k: getattr(size, which) for k, size in SIZES.items()}
    t, out, fac = s["wall"], OUTER_WALL, FACADE

    # West part: small office, WC, big office
    y_small = s["small_d"]
    y_big = y_small + t
    south = y_big + s["big_d"]
    x_wc = s["small_w"] + t
    x_wc_e = x_wc + s["wc_w"]
    x_wc_out = x_wc_e + s["wall_wc_e"]
    door_x0 = s["small_to_door"] if which == "now" else 325   # printed 337, drawn 325
    door_x1 = door_x0 + s["small_door"]
    kx = s["big_w"]
    kitchen_s = south - s["vent_d"]
    kitchen_n = kitchen_s - s["kitchen_free"]
    vent_x = kx - s["vent_w"]
    short_x = s["to_short_wall"] if which == "now" else 488   # printed 484, drawn 488
    stub_x = kx - s["hall_stub"]

    # Middle: bathrooms, hallway, storage
    mx = kx + t
    mx_e = mx + s["bath1_w"]
    ex = mx_e + t
    hall_s = s["three_d"]
    hall_n = hall_s - s["hall_d"]
    bath1_s = hall_n - s["wall_bath1_hall"]
    meet_n = hall_s + s["wall_three_meet"]
    bath2_n = south - s["bath2_d"]
    bath2_wall = bath2_n - t
    st_e = mx + s["storage_w"]
    st_s = meet_n + s["storage_d"]
    nib = st_e + t + 10

    # East: office for three, meeting room
    e3 = ex + s["three_w"]
    meet_x = mx_e + s["wall_tv"]
    tw0 = s["three_pier_n"]
    tw1 = tw0 + s["three_glass"]
    mw0 = meet_n + s["meet_pier_n"]
    mw1 = mw0 + s["meet_glass"]
    sg0 = s["small_pier_n"]
    sg1 = sg0 + s["small_glass"]
    bg0 = y_big + s["big_pier_n"]
    bg1 = bg0 + s["big_glass"]
    entry0, entry1 = 640, 640 + s["entrance"]
    b1d0, b1d1 = 913, 1003            # doors of the bathrooms and the meeting room: drawn
    md0, md1 = nib, nib + 90
    b2d0, b2d1 = nib, nib + 80
    wcd1 = y_small - 10
    wcd0 = wcd1 - 80
    td0 = s["three_to_door"]
    td1 = min(td0 + s["three_door"], hall_s)   # the tape sizes add up to 1 too many

    walls = [
        (-170, -out, entry0, 0), (entry1, -out, e3 + fac, 0),            # north
        (-170, south, e3 + fac, south + out),                           # south
        (-fac, 0, 0, sg0), (-fac, sg1, 0, bg0), (-fac, bg1, 0, south),  # terrace wall
        (e3, 0, e3 + fac, tw0), (e3, tw1, e3 + fac, mw0), (e3, mw1, e3 + fac, south),
        (-170, south - 72, -150, south), (-160, 330, -125, 372),        # terrace corner, pillar
        (0, y_small, door_x0, y_big), (door_x1, y_small, x_wc_out, y_big),
        (s["small_w"], 0, x_wc, y_small),
        (x_wc, 27, x_wc_e, 34),
        (x_wc_e, 0, x_wc_out, wcd0), (x_wc_e, wcd1, x_wc_out, y_small),
        (short_x, south - s["short_wall_d"], short_x + s["short_wall_t"], south),
        (vent_x, kitchen_s, kx, south),
        (stub_x, hall_s, mx, hall_s + s["wall_stub"]),
        (kx, hall_s + s["wall_stub"], mx, south),
        (kx, 0, mx, bath1_s),
        (stub_x, bath1_s, b1d0, hall_n), (b1d1, bath1_s, ex, hall_n),
        (mx, 27, mx + 72, 39), (mx + 60, 0, mx + 72, 27),
        (mx_e, 0, ex, bath1_s), (mx_e, hall_n, ex, td0), (mx_e, td1, ex, hall_s),
        (st_e, hall_s, nib, meet_n), (md1, hall_s, e3, meet_n),
        (st_e, meet_n, st_e + t, bath2_wall),
        (mx, st_s, st_e, st_s + t),
        (mx, bath2_wall, b2d0, bath2_n), (b2d1, bath2_wall, meet_x, bath2_n),
        (mx_e, bath2_n, meet_x, south),
    ]
    glass = [(-fac, sg0, 0, sg1), (-fac, bg0, 0, bg1),
             (e3, tw0, e3 + fac, tw1), (e3, mw0, e3 + fac, mw1)]
    walls = [w for w in walls if w[2] > w[0] and w[3] > w[1]]
    return dict(
        walls=walls, glass=glass, south=south, y_small=y_small, y_big=y_big,
        x_wc=x_wc, x_wc_e=x_wc_e, x_wc_out=x_wc_out, wcd0=wcd0, wcd1=wcd1,
        door=(door_x0, door_x1), entry=(entry0, entry1), kx=kx, vent_x=vent_x,
        kitchen=(kitchen_n, kitchen_s), short_x=short_x, stub_x=stub_x, mx=mx, mx_e=mx_e,
        ex=ex, e3=e3, meet_x=meet_x, meet_n=meet_n, hall=(hall_n, hall_s), bath1_s=bath1_s,
        bath2_n=bath2_n, bath2_wall=bath2_wall, storage=(mx, meet_n, st_e, st_s),
        b1d=(b1d0, b1d1), md=(md0, md1), b2d=(b2d0, b2d1), td=(td0, td1),
        tw=(tw0, tw1), mw=(mw0, mw1), sg=(sg0, sg1), bg=(bg0, bg1),
    )


# ---- heights and places for the model -------------------------------------------------
# "estimate" means judged from a photo or chosen by us, because no plan has a number.
SILL, WINDOW_TOP = 61, 61 + 186     # measured
SMALL_GLASS_TOP = 245               # measured, about
BIG_GLASS_TOP = 240                 # measured, about
DOOR_H = 210                        # estimate, all room doors, the entrance and the storage
LOW_PANE = 46                       # estimate, height of the low fixed pane of both windows
NARROW_PART = 0.47                  # estimate, share of the window that has the low pane
TERRACE_DOOR = 85                   # ours, how far the leaves of the small office open, so that they pass the radiator
SKIRTING = (8, 1.3)                 # estimate, height and thickness
PARAPET, RAILING = 45, 110          # estimate, terrace edge: top of the wall, top of the railing
OUTDOOR_UNIT = 150                  # told, lower edge
EYE = 160                           # height of the camera in the walk
STREET_LEVEL = -600                 # estimate, the ground below our floor
PLANK = (14, 180)                   # estimate, width and length of an oak plank
TILE = 60                           # estimate, side of a tile
WING_AWAY = 2700                    # told, our facade to the other wing
BLOCKS_AWAY = 15000                 # told, the first glass office blocks


def openings(p):
    """Every door: its hole in the wall, the clear part, how it hangs, and if it stands open.

    along: the axis of the wall. face: the side of the wall the leaf is level with.
    to: the direction the leaf swings to, on the other axis.
    """
    nib, md1 = p["md"]
    mid = DOOR_CLEAR / 2
    small = (p["door"][0] + p["door"][1]) / 2
    e0, e1 = p["entry"]
    b0, b1 = p["b1d"]
    t0, t1 = p["td"]
    hall_n, hall_s = p["hall"]
    sx0, sy0, sx1, _ = p["storage"]
    return [
        dict(name="entrance", box=(e0, -OUTER_WALL, e1, 0), along="x", clear=(e0 + 4, e1 - 4),
             hinge=1, face=0, to=-1, open=False),
        dict(name="small office", box=(p["door"][0], p["y_small"], p["door"][1], p["y_big"]),
             along="x", clear=(small - mid, small + mid), hinge=1, face=p["y_small"], to=-1, open=True),
        dict(name="WC", box=(p["x_wc_e"], p["wcd0"], p["x_wc_out"], p["wcd1"]), along="y",
             clear=(p["wcd0"], p["wcd1"]), hinge=0, face=p["x_wc_out"], to=-1, open=False),
        dict(name="bathroom 1", box=(b0, p["bath1_s"], b1, hall_n), along="x",
             clear=(b0 + 4, b1 - 4), hinge=0, face=hall_n, to=-1, open=False),
        dict(name="office for three", box=(p["mx_e"], t0, p["ex"], t1), along="y",
             clear=(t1 - 10 - DOOR_CLEAR, t1 - 10), hinge=1, face=p["ex"], to=1, open=True),
        dict(name="meeting room", box=(nib, hall_s, md1, p["meet_n"]), along="x",
             clear=(nib + 4, md1 - 4), hinge=0, face=p["meet_n"], to=1, open=True),
        dict(name="bathroom 2", box=(p["b2d"][0], p["bath2_wall"], p["b2d"][1], p["bath2_n"]),
             along="x", clear=(nib + 4, nib + 76), hinge=0, face=p["bath2_wall"], to=1, open=False),
        dict(name="storage", box=(sx0, hall_s, sx1, sy0), along="x", clear=(sx0, sx1),
             hinge=2, face=hall_s, to=-1, open=False),
    ]


def fixtures(p):
    """Places of everything that is already there, as rectangles on the plan."""
    s, b1, b2 = p["south"], p["bath1_s"], p["bath2_n"]
    w, m, e, e3, mn = p["x_wc"], p["mx"], p["mx_e"], p["e3"], p["meet_n"]
    ys, y0 = p["y_small"], p["y_big"]
    sx0, _, _, sy1 = p["storage"]
    return dict(
        wc_cabinet=(w, ys - 155, w + 38, ys),
        wc_tank=(w + 61, 34, w + 99, 48), wc_bowl=(w + 63, 48, w + 97, 88),
        bath1_tank=(m, 71, m + 14, 109), bath1_bowl=(m + 14, 73, m + 54, 107),
        bath1_basin=(m + 110, 0, m + 190, 46),
        bathtub=(e - 70, b1 - 162, e, b1 - 2), bathtub_inside=(e - 62, b1 - 154, e - 8, b1 - 10),
        shower=(m, b2, m + 90, s), shower_glass=(m + 90, b2, m + 90, b2 + 114),
        bath2_ledge=(m + 93, s - 18, m + 183, s), bath2_tank=(m + 119, s - 32, m + 157, s - 18),
        bath2_bowl=(m + 121, s - 72, m + 155, s - 32), bath2_cabinet=(e - 45, b2 + 10, e, s - 10),
        boiler=(sx0 + 5, sy1 - 26, sx0 + 55, sy1), outdoor_unit=(-150, 6, -50, 56),
        # radiators and air conditioners: box, and the side of the plan they look to
        radiators=[((13, y0, 79, y0 + 9), "S"), ((15, s - 9, 95, s), "N"),
                   ((10, ys - 9, 55, ys), "N"), ((e3 - 9, 101, e3, 186), "W"),
                   ((e3 - 9, mn + 92, e3, mn + 172), "W")],
        coolers=[((40, s - 22, 125, s), "N"), ((20, ys - 22, 100, ys), "N"),
                 ((e3 - 85, 0, e3 - 5, 22), "S"), ((e3 - 130, s - 22, e3 - 50, s), "N")],
    )


# Heights in the bathrooms: the ledge behind the toilet, the glass of the shower, the edge of the basins, the tank, the bowl, the tub.
BATHROOM = dict(ledge=112, glass=206, basin=92, tank=81, bowl=45, tub=56)              # ours, not measured


# Lower and upper edge of the radiators, in the order above. Only the 55 is measured.
RADIATOR_H = [(10, 72), (10, 72), (10, 72), (12, 55), (12, 55)]
COOLER_H = (218, 246)               # estimate


def lamps(p):
    """Ceiling lamps: the first six are drawn on the measured plan, the others are ours."""
    y0, m = p["y_big"], p["mx"]
    return [
        (150, y0 + 194), (641, y0 + 110), (621, y0 + 255),
        (SIZES["small_w"].now / 2, SIZES["small_d"].now / 2),
        (p["ex"] + 222, 142), (p["meet_x"] + 222, p["meet_n"] + 154),
        (690, 95), (955, 230),
        (p["x_wc"] + 70, 125), (m + 150, 90), (m + 165, p["bath2_n"] + 90), (-90, 110),
    ]


# ---- the kitchen, from the drawing in the order ------------------------------------------
# u runs along the front from the left end (the hallway end), d out of the wall, z up.
# Heights and widths are printed on the drawing or read from its lines; "ours" means that
# no source has the number.
BLOCK = 276                         # printed
FILLER = 6                          # printed
UNITS = [("oven", 60), ("dishwasher", 60), ("sink", 60), ("drawers", 90)]     # printed, left to right
UNIT_D, UPPER_D = 60, 35            # on the drawing as common sizes, not on the order
PLINTH = 12                         # printed
WORKTOP, WORKTOP_T = 88, 4          # printed; the thickness is drawn
OVEN_TOP = 113                      # printed
OVEN = (45, 103)                    # drawn, lower and upper edge of the oven front
OVEN_WINDOW = (6, 54, 51, 91)       # drawn, u0 u1 inside the unit, z0 z1
UPPER = (146, 242)                  # printed, three wall units above oven, dishwasher and sink
HANDLE = (16, 1.6)                  # drawn, width and height
HANDLE_UP, HANDLE_DOWN = 4.4, 3     # drawn: upper edge to the top of a front; wall units: lower edge to the bottom
HOOD = dict(z=152.5, width=90, lip=6, cone=(50, 30), cone_top=190, chimney=20, top=242,     # printed and drawn
            depth=50, cone_depth=(38, 24))                                                  # ours
SINK = dict(width=50, high=1.5, depth=50, basin=(4, 30, 10, 46))              # width, height drawn; the rest ours
TAP = dict(u=42, high=22, reach=20, side=10, end=5)     # drawn, but the reach is ours: 10 of it is seen from the front
HOB = dict(width=70, high=1, depth=52)                                        # width, height drawn; depth ours
FRIDGE = dict(width=70, depth=67, height=203, split=68,                       # order; split drawn
              screen=(26.5, 41.5, 163.5, 170.5))                             # photo; the drawing has it more to the right
FRIDGE_GAP = 2                      # ours, room for the skirting and the socket behind it

OUTLET = dict(back=14, z=238, inner=6, outer=7, proud=5)       # estimate from the photo; on the side of the vent block
PIPE = dict(r=5.8, z=252, bend=7, beside=7, out=16)     # ours: middle 252 high, 7 from the vent block, 16 out of the outlet


def kitchen(p):
    """Where the block and the fridge stand on the plan."""
    y1 = p["kitchen"][1]                                 # pushed against the vent block
    x0 = p["short_x"] + SIZES["short_wall_t"].now + FRIDGE_GAP
    back = p["south"] - FRIDGE_GAP
    return dict(block=(p["kx"] - UNIT_D, y1 - BLOCK, p["kx"], y1),
                fridge=(x0, back - FRIDGE["depth"], x0 + FRIDGE["width"], back))


# The cover of the outdoor unit: closed, with rows of small holes as in photo 04.
COVER_HOLES = dict(across=3.0, rows=5.2, high=3.6, top=2.2, bottom=0.8)       # estimate


# ---- the glass wall between the kitchen and the desks ------------------------------------
# Not ordered yet: drawn as if it were agreed, until the offer is there.
GLASS_WALL = dict(
    opening=330, height=261, thick=14,                   # told; 330 is also what the plan gives
    door=100,                                            # told, width of the sliding leaf
    bar=3.5,                                             # from the maker: how wide the black frame is
    # ours, until the offer is there:
    depth=8, gap=0.6,                                    # the whole frame; between the leaf and the fixed glass
    panes=2,                                             # fixed panes beside the door
    under=1.4, over=0.5,                                 # free below the leaf, 0.8 of it above the carpet; free above it
    handle=(85, 125))                                    # lower and upper end of the handle


def glass_wall(p):
    """Where the glass wall stands on the plan. The door is at the end by the small office.

    The leaf hangs on the side of the desks and opens to the south, along the fixed glass.
    """
    g, bar = GLASS_WALL, GLASS_WALL["bar"]
    y0, y1 = p["y_big"], p["south"] - SIZES["short_wall_d"].now
    x0, x1 = p["short_x"], p["short_x"] + SIZES["short_wall_t"].now
    mid = (x0 + x1) / 2
    leaf = (y0 + bar, y0 + bar + g["door"])
    post = leaf[1] - bar                                 # the post at the door stands behind the edge of the leaf
    return dict(opening=(x0, y0, x1, y1), frame=(mid - g["depth"] / 2, mid + g["depth"] / 2),
                leaf_x=(mid - g["gap"] / 2 - bar, mid - g["gap"] / 2), fixed_x=(mid + g["gap"] / 2, mid + g["gap"] / 2 + bar),
                leaf=leaf, post=post, travel=post - leaf[0])


# ---- the two signs on the long wall of the big office ---------------------------------------
# All told. The shapes and colours come from two drawings in real size, 1 unit is 1 cm. They are not in
# this repository. "place" is the distance from the terrace wall.
SIGN_TOP = 245                       # upper edge of both, above the floor
SIGN_LINE = 105.8                    # in the drawings: the line on which both names stand
SIGN_THICK = dict(mark=3, letters=3.5)
SIGNS = [                            # letters_from: everything lower than this in the drawing is a letter
    dict(name="Thilo", file="thilo-logo-wall.svg", place=(186, 254), letters_from=77),
    dict(name="Digital Cube", file="dc-logo-wall.svg", place=(314, 425), letters_from=85),
]


# ---- the pictures on the walls ----------------------------------------------------------------
# Told: width, height, room and wall of each one, and the frame. The files are not in this repository.
PICTURE_GAP = 4                      # told, between the three that belong together
PICTURE_FRAME = dict(wide=3, depth=2.5, back=0.8)      # told: 3 wide, light oak, around the picture; ours: how deep, how far the picture lies back
PICTURE_DEPTH = 2                    # ours, a picture without a frame
PICTURE_MIDDLE = {"big office": 155, "small office": 155}       # told, height of the middle; the socket below stays free
PICTURES = [                         # one after another, as they are hung; the first three from left to right
    dict(name="big office 1", file="three-1.png", size=(56, 80), framed=False),
    dict(name="big office 2", file="three-2.png", size=(56, 80), framed=False),
    dict(name="big office 3", file="three-3.png", size=(56, 80), framed=False),
    dict(name="hallway", file="hallway-95x150.png", size=(95, 150), framed=False),
    dict(name="office for three", file="office-for-three-45x35.png", size=(45, 35), framed=False),
    dict(name="small office", file="small-office-48x36.png", size=(48, 36), framed=True),
]


def pictures(p):
    """The middle of every picture on its wall: x, y, height, and where it looks to. The exact places are ours."""
    door = {d["name"]: d for d in openings(p)}
    trim = 6                                             # the casing beside the door of bathroom 1, and above it
    wide = PICTURES[0]["size"][0]
    middle = p["door"][0] / 2                            # between the terrace wall and the door of the small office
    out = {f"big office {k + 2}": (middle + k * (wide + PICTURE_GAP), p["y_big"], PICTURE_MIDDLE["big office"], "S")
           for k in (-1, 0, 1)}
    left = door["bathroom 1"]["clear"][1] + trim         # the wall between this door and the door of the office for three
    out["hallway"] = ((left + p["mx_e"]) / 2, p["hall"][0], DOOR_H + trim - PICTURES[3]["size"][1] / 2, "S")
    desk = next(q for q in rooms(p) if q.room == "office for three" and q.piece == "desk 140" and q.faces == "E")
    out["office for three"] = (p["ex"], desk.y, EYE, "E")                      # above the desk at this wall
    out["small office"] = (sum(door["small office"]["clear"]) / 2, 0, PICTURE_MIDDLE["small office"], "S")      # straight opposite the door
    return out


# ---- the server room instead of the WC -----------------------------------------------------------
# Told: a standing rack of 18 units, 60 deep, where the toilet was; a small free-standing cooling unit; the warm air of
# both goes into the vent high on the wall behind the toilet; the door opens inwards. The room itself is not measured.
SERVER_FLOOR = 0.4                   # assumed, thickness of the anti-static floor on the tiles
SERVER_RACK = dict(units=18, depth=60,                               # told
                   unit=4.445,                                       # the common rack unit
                   width=60, high=95,                                # assumed
                   first=9, behind=12, side=10,                      # ours: lower edge of the lowest unit, free behind it, to the east wall
                   computer=(18, 18, 5))                             # assumed: width, depth, height
SERVER_UNITS = [("ups", 3), ("blank", 3), ("nas", 2), ("blank", 1), ("computers", 3), ("computers", 3),       # ours, from the
                ("blank", 1), ("switch", 1), ("blank", 1)]                                                    # bottom to the top
COOLING_UNIT = dict(width=40, depth=36, high=75,                     # assumed
                    side=4, behind=32)                               # ours: to the west wall, free behind it for the hose
VENT = dict(x=80, z=225, r=8, plate=24,                              # ASSUMED, all of it: middle from the west wall, height, opening
            words="VENT: ASSUMED", sign=(44, 8, 240))                # the sign beside it: width, height, lower edge
HOSES = dict(rack=6.25, unit=7.5,                                    # assumed, radius
             out=13, down=22, fan=9, from_unit=52)                   # ours: middle of the pipe from the wall, how far it comes down,
#                                                                      height of the fan on the rack, height of the outlet of the unit


def server_room(p):
    """Where the rack and the cooling unit stand on the plan. Both look to the south."""
    r, c, wall = SERVER_RACK, COOLING_UNIT, 34
    x1, y0 = p["x_wc_e"] - r["side"], wall + r["behind"]
    ux, uy = p["x_wc"] + c["side"], wall + c["behind"]
    return dict(rack=(x1 - r["width"], y0, x1, y0 + r["depth"]), middle=x1 - r["width"] / 2,
                unit=(ux, uy, ux + c["width"], uy + c["depth"]), unit_middle=ux + c["width"] / 2,
                sign=(p["x_wc"] + p["x_wc_e"]) / 2)


# Told: a grille low in the door, so that new air comes in for the air that goes out through the vent.
GRILLE = dict(width=60, high=30, low=12, proud=0.8, rim=2, slats=11)       # ours, all of it


# ---- the carpet -----------------------------------------------------------------------------------
# Told: light grey melange, short and dense, over the oak, wall to wall in the three offices and the meeting room.
CARPET = dict(high=0.6,                                              # assumed, with its back
              strip=3,                                               # ours, the metal strip where it meets another floor
              door=0.4)                                              # ours, free between it and the leaf of a room door


# ---- the furniture ------------------------------------------------------------------------
# Width, depth and height are from the orders or told. "photo" means read from a photo of the piece,
# "assumed" is a common size, "ours" is a choice for the model.
DESKS = {140: 5, 120: 6}             # order: width of the finished top, and how many
DESK = dict(depth=80, top=68, extension=12,                          # order
            high=75,                                                 # told
            thick=2.5, foot=(8, 70), joint=0.15)                     # assumed
RISER = dict(width=100, depth=25, high=12, board=1.8)                # assumed
MONITOR = dict(width=61, panel=36, depth=5, high=45, foot=(25, 20), screen=(60, 34),        # assumed, 27 inch
               turn=15)                                              # told, turned inwards
LAPTOP = dict(width=36, depth=24, high=2, screen=(34, 19),           # assumed, 15 inch
              angle=110)                                             # ours, how far it is open
OFFICE_CHAIR = dict(width=66, depth=66, high=129, lowest=125, highest=133,                  # told; drawn in the middle
                    seat=49)                                         # assumed 45 to 53
MEETING_TABLE = dict(width=220, depth=90, high=77,                   # order, always extended (told)
                     leaf=40, thick=2.8,                             # 220 - 180; photo
                     column=(56, 28), oak=13, base=(100, 64, 2.8))   # photo
SIDEBOARD = dict(width=178, depth=44, high=87,                       # order
                 slab=2.8, drawer=69, groove=36.5, doors=51, open=(100.5, 128),             # photo
                 shelves=(37.5, 69.5), grip=8.5)                     # photo
PRINTER = dict(width=40, depth=40, high=30)                          # order
MEETING_CHAIR = dict(width=45, depth=64, high=100,                   # order
                     seat=47)                                        # assumed
WHITEBOARD = dict(width=180, high=120,                               # order
                  depth=2, frame=2.5,                                # assumed
                  above=90, tray=(120, 7, 1.9))                      # ours: lower edge, above the wall switch; pen tray: length, how far
#                                                                      its front is from the wall, height
BOARD_AT = {"meeting room": (120, 300), "office for three": (170, 350)}      # told: from the TV wall, from the wall with the door
SLATS = dict(count=50, wide=2.7, depth=2.1, felt=0.9)                # ours; told: oak, the whole free wall, floor to ceiling
TV = dict(width=145, high=83, depth=6, screen=(144, 81), above=95)   # assumed, 65 inch; ours: lower edge
BAR_TABLE = dict(width=120, depth=70, high=105,                      # order
                 thick=2.5, tube=4)                                  # ours
BAR_STOOL = dict(width=51, depth=52, high=96,                        # order
                 seat=75)                                            # assumed
TALL_PLANT = dict(pot=35, high=160, pot_high=33)                     # assumed; ours: height of the pot
LOW_PLANT = dict(pot=20, high=50, pot_high=17)                       # assumed; ours: height of the pot
PLANTS = 2                                                           # told, of each kind


# ---- where the furniture stands ---------------------------------------------------------------
# Told: which piece stands in which room, along which wall, and what stands face to face. The numbers here are ours.
COUNT = {"desk 140": DESKS[140], "desk 120": DESKS[120], "office chair": 12, "meeting table": 1, "meeting chair": 8,      # order, told
         "sideboard": 1, "printer": 1, "whiteboard": 2, "tv": 1, "bar table": 1, "bar stool": 4, "tall plant": PLANTS, "low plant": PLANTS}
SPARE = {"office chair": 1}          # told: bought, but in no room
CUT = 120                            # told, height at which the walls are cut for the view from above
BETWEEN_DESKS = 5                    # told, between two desks that stand face to face
SIDE_BY_SIDE = 0.3                   # ours, joint between two desks that stand side by side
OFF_WALL = 2                         # ours, free behind a piece, for the skirting
UNDER = dict(office=20, meeting=12, stool=30)      # ours: how far a chair is pushed under its table. The meeting chair
#                                                    stops there, because its frame meets the foot plate of the table.
SMALL_OFFICE_X = 230                 # ours, middle of the two desks: clear of the terrace doors and of the room door
BAR_X, BAR_Y = 611, 400              # ours, middle of the bar table: more room on the side of the kitchen
TALL_AT = 44                         # ours, middle of a tall plant from both walls: its leaves are wide
LOW_AT = 20                          # ours, the same for a low plant

Place = namedtuple("Place", "room piece x y faces")       # the middle on the plan; faces: where its front looks to
BACKWARDS = dict(N="S", S="N", E="W", W="E")
AHEAD = dict(N=(0, -1), S=(0, 1), E=(1, 0), W=(-1, 0))


def rooms(p):
    """Every piece in the rooms, room by room, in the order in which it moves in."""
    out = []

    def put(room, piece, x, y, faces="S"):
        out.append(Place(room, piece, x, y, faces))

    def seat(room, piece, x, y, side, edge, deep, under):
        """A chair on one side of a table. edge: from the middle of the table to its edge."""
        dx, dy = AHEAD[side]
        far = edge + deep / 2 - under
        put(room, piece, x + dx * far, y + dy * far, BACKWARDS[side])

    def desks(room, wide, places):
        for x, y, side in places:
            put(room, f"desk {wide}", x, y, side)
        for x, y, side in places:
            seat(room, "office chair", x, y, side, DESK["depth"] / 2, OFFICE_CHAIR["depth"], UNDER["office"])
    half = (DESK["depth"] + BETWEEN_DESKS) / 2                       # from the gap to the middle of a desk
    deep, off = DESK["depth"] / 2, OFF_WALL

    # big office: in the middle of the desk area, two rows of three, face to face
    x, y = p["short_x"] / 2, (p["y_big"] + p["south"]) / 2
    desks("big office", 120, [(x + k * (120 + SIDE_BY_SIDE), y + s * half, side) for s, side in ((-1, "N"), (1, "S")) for k in (-1, 0, 1)])
    # kitchen: the bar table between the kitchen and the wall with the fridge, two stools on each long side
    put("kitchen", "bar table", BAR_X, BAR_Y, "E")
    apart = (BAR_TABLE["width"] / 2 - 3 - BAR_TABLE["tube"]) / 2      # both stools fit between the legs of the table
    for side in "WE":
        for k in (-1, 1):
            seat("kitchen", "bar stool", BAR_X, BAR_Y + k * apart, side, BAR_TABLE["depth"] / 2, BAR_STOOL["depth"], UNDER["stool"])
    # small office: face to face, with their short ends at the outside wall
    desks("small office", 140, [(SMALL_OFFICE_X - half, off + 70, "W"), (SMALL_OFFICE_X + half, off + 70, "E")])
    # office for three: one along the hallway wall next to the door, two at the wall to the meeting room
    t0, e3, hall_s = p["td"][0], p["e3"], p["hall"][1]
    desks("office for three", 140, [(p["ex"] + off + deep, t0 - 3 - 70, "E"),
                                    (e3 - off - 210 - SIDE_BY_SIDE, hall_s - off - deep, "N"), (e3 - off - 70, hall_s - off - deep, "N")])
    put("office for three", "whiteboard", p["ex"] + sum(BOARD_AT["office for three"]) / 2, 0, "S")
    # meeting room: sideboard at the outside wall in the corner by the window, table between it and the other wall
    b, t, c = SIDEBOARD, MEETING_TABLE, MEETING_CHAIR
    bx, by = e3 - off - b["width"] / 2, p["south"] - off - b["depth"] / 2
    tx, ty = (p["meet_x"] + e3) / 2, (p["meet_n"] + by - b["depth"] / 2) / 2
    put("meeting room", "sideboard", bx, by, "N")
    put("meeting room", "printer", bx + b["width"] / 2 - 32, by, "N")
    put("meeting room", "meeting table", tx, ty, "S")
    for side in "NS":
        for k in (-1.5, -0.5, 0.5, 1.5):
            seat("meeting room", "meeting chair", tx + k * t["width"] / 4, ty, side, t["depth"] / 2, c["depth"], UNDER["meeting"])
    put("meeting room", "tv", p["meet_x"] + SLATS["depth"], (p["bath2_wall"] + p["south"]) / 2, "E")
    put("meeting room", "whiteboard", p["meet_x"] + sum(BOARD_AT["meeting room"]) / 2, p["meet_n"], "S")
    # plants: in corners that nobody walks through
    put("plants", "tall plant", kitchen(p)["fridge"][2] + TALL_AT + 4, p["south"] - TALL_AT, "S")      # not in front of the hob
    put("plants", "low plant", LOW_AT, LOW_AT, "S")
    put("plants", "tall plant", e3 - TALL_AT, TALL_AT, "S")
    put("plants", "low plant", e3 - LOW_AT, p["meet_n"] + LOW_AT, "S")
    return out
