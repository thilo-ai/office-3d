"""Draw the floor plan with the differences in colour, and write the list of them.

Run from the root of the repository: python3 -m office.floor_plan
It writes docs/floor-plan.svg and docs/measured-against-drawing.md.
"""

import math
from pathlib import Path

from office.sizes import (AREAS, CALC, CEILING, DIAGONAL_SMALL_OFFICE, DOOR_CLEAR, DRAWN,
                          HEIGHTS, PLAN, SIZES, TAPE, TILES, VENT, WATER, layout, server_room)
from office.sizes import fixtures as places

DOCS = Path(__file__).resolve().parent.parent / "docs"
OX, OY = 270, 215                   # where x = 0, y = 0 of the flat lies on the sheet
WIDTH, HEIGHT = 1960, 1270

INK, PAPER, WALL, SOFT = "#1f2328", "#ffffff", "#3d434b", "#8a9099"
CHANGED, SAME, CALCULATED = "#c8321e", "#1a7f4b", "#6b3fc0"
GHOST = "#f3a79b"
PLAIN, SOFT_PLAIN = "#0b5cad", "#6b7785"      # sizes on the plan for the PDF: measured, not measured
FONT = "Helvetica Neue, Helvetica, Arial, sans-serif"


def kind(size):
    """Which of the four groups of the legend a size belongs to."""
    if size.source == TAPE:
        return "same" if size.now == size.first else "changed"
    return "kept" if size.now == size.first else "calculated"


COLOUR = {"changed": CHANGED, "same": SAME, "calculated": CALCULATED, "kept": SOFT}


def was(size):
    return f'{"was" if size.first_source == PLAN else "drawn"} {size.first}'


class Sheet:
    def __init__(self, plain=False):
        self.parts, self.plain = [], plain               # plain: one colour, and no word about the first plan

    def add(self, text):
        self.parts.append(text)

    def rect(self, box, fill="none", stroke="none", width=1.0, extra=""):
        x0, y0, x1, y1 = box
        self.add(f'<rect x="{OX + x0:g}" y="{OY + y0:g}" width="{x1 - x0:g}" height="{y1 - y0:g}" '
                 f'fill="{fill}" stroke="{stroke}" stroke-width="{width}" {extra}/>')

    def line(self, x0, y0, x1, y1, stroke=INK, width=1.0, extra=""):
        self.add(f'<line x1="{OX + x0:g}" y1="{OY + y0:g}" x2="{OX + x1:g}" y2="{OY + y1:g}" '
                 f'stroke="{stroke}" stroke-width="{width}" {extra}/>')

    def text(self, x, y, value, size=14, fill=INK, weight=400, anchor="middle", halo=True, turn=0):
        x, y = OX + x, OY + y
        rim = f'stroke="{PAPER}" stroke-width="4" paint-order="stroke" stroke-linejoin="round"' if halo else ""
        spin = f' transform="rotate({turn} {x:g} {y:g})"' if turn else ""
        self.add(f'<text x="{x:g}" y="{y:g}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
                 f'text-anchor="{anchor}" {rim}{spin}>{value}</text>')

    def door(self, hinge, closed, opened):
        """A leaf standing open, and the arc it swings through."""
        (hx, hy), (cx, cy), (px, py) = hinge, closed, opened
        r = math.hypot(cx - hx, cy - hy)
        sweep = 1 if (cx - hx) * (py - hy) - (cy - hy) * (px - hx) > 0 else 0
        self.add(f'<path d="M{OX + cx:g} {OY + cy:g} A{r:g} {r:g} 0 0 {sweep} {OX + px:g} {OY + py:g}" '
                 f'fill="none" stroke="{SOFT}" stroke-width="1" stroke-dasharray="4 3"/>')
        self.line(hx, hy, px, py, INK, 1.8)

    def dim(self, key, a, b, at, vertical=False, side=1, shift=0, out=False, one_line=False):
        """One size with arrows: from a to b, on the line `at`.

        out puts the number beyond the end b, for sizes too short to hold it.
        """
        size = SIZES[key]
        group = kind(size)
        colour = COLOUR[group] if not self.plain else PLAIN if size.source == TAPE else SOFT_PLAIN
        weight = 2.0 if group == "changed" else 1.3
        ends = ((at, a), (at, b)) if vertical else ((a, at), (b, at))
        self.line(*ends[0], *ends[1], colour, weight)
        for x, y in ends:                                   # slanted ticks at both ends
            self.line(x - 4, y + 4, x + 4, y - 4, colour, weight)
        number = f"({size.now})" if group == "kept" else f"= {size.now}" if group == "calculated" else str(size.now)
        old = was(size) if group in ("changed", "calculated") else None
        if self.plain:
            old, number = None, str(size.now) if size.source == TAPE else f"({size.now})"
        big = 17 if group != "kept" else 14
        bold = 700 if group != "kept" else 400
        mid = (a + b) / 2 + shift
        if vertical:
            x, anchor = at + 8 * side, "start" if side > 0 else "end"
            y = mid + (5 if old is None or one_line else -1)
        else:
            x, anchor = mid, "middle"
            y = at - 7 if side < 0 or old is None or one_line else at + 19
            if side < 0 and old and not one_line:
                y = at - 21
            if out:
                x, anchor, y = b + 8, "start", at + 5
        if one_line and old:
            number += f'<tspan font-size="12" font-weight="400" dx="6">{old}</tspan>'
            old = None
        self.text(x, y, number, big, colour, bold, anchor)
        if old:
            self.text(x, y + 14, old, 12, colour, 400, anchor)

    def mark(self, x, y, letter):
        self.add(f'<circle cx="{OX + x:g}" cy="{OY + y:g}" r="12" fill="#ffd33d" stroke="{INK}" stroke-width="1.2"/>')
        self.text(x, y + 5, letter, 15, INK, 700, halo=False)

    def room(self, x, y, name, note, size=19):
        self.text(x, y, name, size, INK, 700)
        if self.plain:
            note = note.split(",")[0]
        if note:
            self.text(x, y + 18, note, 13, "#59606a")


def fixtures(d, p):
    """Sanitary ware, radiators and air conditioners, light, only for orientation."""
    thin = dict(fill="#f1f2f4", stroke="#b5bac1", width=1)
    f = places(p)
    room = server_room(p)                                   # instead of the WC
    for name, corner in (("rack", 0), ("unit", 4)):
        d.rect(room[name], extra=f'rx="{corner}"' if corner else "", **thin)
    x = p["x_wc"] + VENT["x"]
    d.rect((x - VENT["plate"] / 2, 31, x + VENT["plate"] / 2, 37), "#ffd33d", INK, 0.8)
    for name, corner in (("bath1_tank", 0), ("bath1_bowl", 16), ("bath1_basin", 0),
                         ("bathtub", 6), ("bathtub_inside", 12), ("shower", 0)):
        d.rect(f[name], extra=f'rx="{corner}"' if corner else "", **thin)
    d.line(*f["shower_glass"], "#5b9bbf", 3)
    for name, corner in (("bath2_ledge", 0), ("bath2_tank", 0), ("bath2_bowl", 16),
                         ("bath2_cabinet", 0), ("boiler", 0)):
        d.rect(f[name], extra=f'rx="{corner}"' if corner else "", **thin)
    d.rect(f["outdoor_unit"], stroke="#b5bac1", extra='stroke-dasharray="5 4"')
    for box, _ in f["radiators"]:
        d.rect(box, fill="#dfe2e6", stroke="#9aa0a8", width=0.8)
    for box, _ in f["coolers"]:
        d.rect(box, stroke="#9aa0a8", extra='stroke-dasharray="5 4"')


def draw():
    """The plan with the differences to the first one."""
    d, p, old = Sheet(), layout(), layout("first")
    s, kx = p["south"], p["kx"]

    # Floors, then the first plan in pale red, then our walls on top of it
    d.rect((-150, 0, -20, s), "#f4f5f6")
    d.rect((0, 0, p["e3"], s), "#fdfcf9")
    kn, ks = p["kitchen"]
    d.rect((kx - TILES, kn, kx, s), "#eef1f4", "#c9ced5", 1, 'stroke-dasharray="3 3"')
    d.add('<g opacity="0.75">')
    for box in old["walls"]:
        d.rect(box, GHOST)
    d.add("</g>")
    fixtures(d, p)
    walls_and_doors(d, p)
    names(d, p)
    dimensions(d, p)
    remarks(d, p)
    return page(d)


def walls_and_doors(d, p):
    s = p["south"]
    d.line(-160, 0, -160, s, WALL, 1.5)
    for box in p["walls"]:
        d.rect(box, WALL, WALL, 0.6)
    for x0, y0, x1, y1 in p["glass"]:
        d.rect((x0, y0, x1, y1), PAPER, WALL, 1)
        for x in (x0 + 8, x0 + 12):
            d.line(x, y0, x, y1, WALL, 1)

    # Doors
    dx0, dx1 = p["door"]
    c0 = (dx0 + dx1 - DOOR_CLEAR) / 2
    c1 = c0 + DOOR_CLEAR
    for a, b in ((dx0, c0), (c1, dx1)):
        d.rect((a, p["y_small"], b, p["y_big"]), PAPER, WALL, 1)
    d.door((c1, p["y_small"]), (c0, p["y_small"]), (c1, p["y_small"] - DOOR_CLEAR))
    e0, e1 = p["entry"]
    d.door((e1, 0), (e0, 0), (e1, 100))
    d.door((p["x_wc_out"], p["wcd0"]), (p["x_wc_out"], p["wcd1"]), (p["x_wc_out"] - 80, p["wcd0"]))
    a = p["b1d"][0] + 4
    d.door((a, p["bath1_s"]), (a + 82, p["bath1_s"]), (a, p["bath1_s"] - 82))
    t0, t1 = p["td"]
    d.door((p["ex"], t1 - 10), (p["ex"], t1 - 92), (p["ex"] + 82, t1 - 10))
    for a, b in ((t0, t0 + 10), (t1 - 10, t1)):
        d.rect((p["mx_e"], a, p["ex"], b), PAPER, WALL, 1)
    a = p["md"][0] + 4
    d.door((a, p["meet_n"]), (a + 82, p["meet_n"]), (a, p["meet_n"] + 82))
    a = p["b2d"][0] + 4
    d.door((a, p["bath2_n"]), (a + 72, p["bath2_n"]), (a, p["bath2_n"] + 72))
    x0, y0, x1, y1 = p["storage"]
    d.line(x0, y0, x1, y0, INK, 2.5)


def names(d, p):
    kx = p["kx"]
    d.room(120, 128, "Small office", "9.9 m², was 10.3")
    d.room(300, 372, "Big office", "31.2 m² with the kitchen")
    d.room(1335, 118, "Office for three", "12.7 m², was 13.4")
    d.room(1335, 440, "Meeting room", "13.6 m², was 14.2")
    d.room(516, 138, "Server", "", 13)
    d.room(516, 153, "room", "", 13)
    d.text(p["x_wc"] + 60, 22, "vent: assumed", 11, "#59606a", halo=False)
    sr = server_room(p)
    for name, words in (("rack", "rack"), ("unit", "cooling")):
        box = sr[name]
        d.text((box[0] + box[2]) / 2, (box[1] + box[3]) / 2 + 4, words, 10, "#59606a", halo=False)
    d.room(960, 72, "Bathroom 1", "", 14)
    d.room(962, 516, "Bathroom 2", "", 14)
    d.room(700, 158, "Hallway", "", 14)
    d.room(888, 319, "Storage", "", 13)
    d.text(-106, 300, "Terrace", 17, INK, 700, turn=-90)
    d.text(690, -10, "entrance", 13, "#59606a", halo=False)
    d.text(kx - 40, 325, "kitchen", 12, "#59606a", halo=False)
    d.text(kx - 40, 339, "wall", 12, "#59606a", halo=False)


def dimensions(d, p):
    s, kx = p["south"], p["kx"]
    kn, ks = p["kitchen"]
    dx0, dx1 = p["door"]
    t0, t1 = p["td"]
    x0, _, x1, _ = p["storage"]
    # Small office
    d.dim("small_w", 0, 478, 26, side=1, shift=135)
    d.dim("small_d", 0, 208, 262, vertical=True, shift=-52)
    sg0, sg1 = p["sg"]
    d.dim("small_pier_n", 0, sg0, -34, vertical=True, side=-1)
    d.dim("small_glass", sg0, sg1, -34, vertical=True, side=-1)
    d.dim("small_pier_s", sg1, 208, -34, vertical=True, side=-1, shift=8)
    d.dim("small_to_door", 0, dx0, 180, side=-1, shift=-20, one_line=True)
    d.dim("small_door", dx0, dx1, 180, side=-1)
    d.dim("small_after_door", dx1, 478, 180, side=-1)
    d.text((dx0 + dx1) / 2, 240, f"{DOOR_CLEAR} clear", 13, PLAIN if d.plain else SAME, 700)

    # Big office
    yb = p["y_big"]
    bg0, bg1 = p["bg"]
    d.dim("big_pier_n", yb, bg0, -34, vertical=True, side=-1, shift=6)
    d.dim("big_glass", bg0, bg1, -34, vertical=True, side=-1)
    d.dim("big_pier_s", bg1, s, -34, vertical=True, side=-1)
    d.dim("big_d", yb, s, 440, vertical=True)
    d.dim("big_after_door", dx1, p["x_wc_out"], yb + 18, side=1)
    d.dim("big_to_hall", p["x_wc_out"], p["stub_x"], yb + 18, side=1)
    d.dim("hall_stub", p["stub_x"], kx, yb + 18, side=1)
    sx = p["short_x"]
    d.dim("short_wall_d", s - 58, s, sx + 30, vertical=True)
    d.dim("kitchen_n", yb, kn, kx - 98, vertical=True, side=-1, shift=14)
    d.dim("kitchen_free", kn, ks, kx - 98, vertical=True, side=-1)
    d.dim("vent_d", ks, s, kx - 98, vertical=True, side=-1)
    for w in WATER:
        d.add(f'<circle cx="{OX + kx - 6}" cy="{OY + kn + w}" r="4.5" fill="#1668b8"/>')
    d.text(kx - 14, kn + 172, "water", 12, "#1668b8", 400, "end", halo=False)

    # South chain, outside the wall
    low = s + 52
    for x in (0, sx, sx + 14, p["vent_x"], kx):
        d.line(x, s + 32, x, low + 6, SOFT, 0.7)
    d.dim("to_short_wall", 0, sx, low, side=1)
    d.dim("short_wall_t", sx, sx + 14, low, side=1)
    d.dim("niche_w", sx + 14, p["vent_x"], low, side=1)
    d.dim("vent_w", p["vent_x"], kx, low, side=1)
    d.line(0, low, 0, low + 58, SOFT, 0.7)
    d.line(kx, low, kx, low + 58, SOFT, 0.7)
    d.dim("big_w", 0, kx, low + 54, side=-1)

    # Office for three and meeting room
    ex, e3, mx, mn = p["ex"], p["e3"], p["meet_x"], p["meet_n"]
    right = e3 + 48
    for y in (0, *p["tw"], 285, mn, *p["mw"], s):
        d.line(e3 + 22, y, right + 6, y, SOFT, 0.7)
    d.dim("three_w", ex, e3, 38, side=1, shift=-20)
    d.dim("three_d", 0, 285, 1480, vertical=True, side=-1, shift=70)
    d.dim("three_pier_n", 0, p["tw"][0], right, vertical=True)
    d.dim("three_glass", *p["tw"], right, vertical=True)
    d.dim("three_pier_s", p["tw"][1], 285, right, vertical=True)
    d.dim("three_to_door", 0, t0, ex + 16, vertical=True, shift=10)
    d.dim("three_door", t0, t1, ex + 16, vertical=True, shift=-6)
    d.dim("meet_w", mx, e3, 575, side=-1, shift=-20)
    d.dim("meet_d", mn, s, 1480, vertical=True, side=-1, shift=-60)
    d.dim("meet_pier_n", mn, p["mw"][0], right, vertical=True)
    d.dim("meet_glass", *p["mw"], right, vertical=True)
    d.dim("meet_pier_s", p["mw"][1], s, right, vertical=True)
    d.dim("passage", mn, p["bath2_wall"], mx + 16, vertical=True)
    d.dim("tv_wall", p["bath2_wall"], s, mx + 16, vertical=True, shift=-20)
    d.text(mx + 24, 536, "TV wall", 12, "#59606a", 400, "start")

    # Rooms that were not measured
    hn, hs = p["hall"]
    d.dim("bath1_w", p["mx"], p["mx_e"], 128, side=-1, shift=-85)
    d.dim("bath1_d", 0, p["bath1_s"], 1026, vertical=True, side=-1, shift=22)
    d.dim("hall_d", hn, hs, 1040, vertical=True, side=-1)
    d.dim("bath2_w", p["mx"], p["mx_e"], 598, side=-1, shift=-95)
    d.dim("bath2_d", p["bath2_n"], s, 1052, vertical=True, side=-1, shift=34)
    d.dim("wc_w", p["x_wc"], p["x_wc_e"], 196, side=-1)
    d.dim("wc_d", 34, 208, 602, vertical=True, side=-1, shift=36)
    d.dim("storage_w", x0, x1, 342, side=1)
    d.dim("terrace_d", -160, -20, 500, side=-1)


def remarks(d, p):
    s = p["south"]
    # The diagonal, and the four places to look at
    d.line(0, 0, 478, 208, CHANGED, 0.9, 'stroke-dasharray="2 4"')
    d.text(150, 58, f"diagonal {DIAGONAL_SMALL_OFFICE}", 12, CHANGED, 400, turn=23.5)
    d.mark(228, 99, "A")
    d.mark(1048, 146, "B")
    d.mark(1020, 293, "C")
    d.mark(p["stub_x"] - 16, 289, "D")

    # Title
    d.text(-170, -140, "Floor plan from the corrected sizes", 34, INK, 700, "start")
    d.text(-170, -108, f"All sizes in centimetres. Ceiling {CEILING} in every room. Measured sizes win over the design drawing.",
           17, "#59606a", 400, "start")
    d.add(f'<g transform="translate({OX + 1545} {OY - 130})"><path d="M0 -22 L9 12 L0 5 L-9 12 Z" fill="{INK}"/>'
          f'<text y="32" font-size="15" text-anchor="middle" fill="{INK}" font-weight="700">N*</text></g>')
    d.text(1585, -72, "* name used for this side of the plan, not a compass", 12, SOFT, 400, "end")

    # Legend
    y = s + 170
    rows = [("478", CHANGED, "measured, different from the first plan"),
            ("183", SAME, "measured, same as the first plan"),
            ("= 186", CALCULATED, "not measured, but the tape or the wall lines changed it"),
            ("(285)", SOFT, "not measured, from the first plan")]
    d.text(-170, y, "Colours", 18, INK, 700, "start")
    for i, (sample, colour, words) in enumerate(rows):
        yy = y + 32 + i * 28
        d.text(-170, yy, sample, 17, colour, 700, "start")
        d.text(-105, yy, words, 15, INK, 400, "start")
    yy = y + 32 + 4 * 28
    d.rect((-170, yy - 13, -122, yy + 2), GHOST)
    d.text(-105, yy, "where the first plan had the walls", 15, INK, 400, "start")
    d.text(-170, yy + 30, "was: printed on the first plan.   drawn: read from its lines.", 14, "#59606a", 400, "start")

    # Notes for the marks
    d.text(450, y, "Please look at these four", 18, INK, 700, "start")
    for i, (letter, words) in enumerate(MARKS):
        yy = y + 32 + i * 46
        d.mark(462, yy - 2, letter)
        for j, words_line in enumerate(words):
            d.text(488, yy - 4 + j * 19, words_line, 15, INK if j == 0 else "#59606a", 400, "start")

    d.line(1365, s + 285, 1565, s + 285, INK, 1.5)
    for i in range(3):
        d.line(1365 + i * 100, s + 278, 1365 + i * 100, s + 285, INK, 1.5)
        d.text(1365 + i * 100, s + 270, f"{i} m", 13)


def page(d):
    body = "\n".join(d.parts)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" '
            f'width="{WIDTH}" height="{HEIGHT}" font-family="{FONT}">\n'
            f'<rect width="{WIDTH}" height="{HEIGHT}" fill="{PAPER}"/>\n{body}\n</svg>\n')


MARKS = [
    ("A", ("Small office: the diagonal is 514, but 478 × 208 would give 521.",
           "Drawn as a rectangle. Measure both diagonals again.")),
    ("B", ("Bathroom 1: 165 deep here. Before, we chose the drawn 175, but then only 98 stays for the hallway.",
           "165 is printed on both plans, and with it the bathtub fits against the wall as in the photo.")),
    ("C", ("Meeting room door: its own sheet shows it beside the TV wall, the whole plan in the hallway wall.",
           "Drawn in the hallway wall, as in the photo.")),
    ("D", ("Wall end by the kitchen: the tape puts its south side 4 to 7 further north than the meeting room wall.",
           "On the first plan both are in one line. Measure the 73 beside it.")),
]


def difference(size):
    step = size.now - size.first
    return "same" if step == 0 else f"{step:+d}".replace("-", "−")


def table(keys):
    rows = ["| Room | Size | First plan | Now | Difference |", "|---|---|---|---|---|"]
    for key in keys:
        z = SIZES[key]
        first = f"{z.first}" if z.first_source == PLAN else f"{z.first} (drawn)"
        rows.append(f"| {z.room} | {z.label} | {first} | {z.now} | {difference(z)} |")
    return "\n".join(rows)


def document():
    group = {g: [k for k, z in SIZES.items() if kind(z) == g] for g in COLOUR}
    printed = [k for k in group["changed"] if SIZES[k].first_source == PLAN]
    drawn = [k for k in group["changed"] if SIZES[k].first_source == DRAWN]
    areas = "\n".join(f"| {a} | {b} | {c} |" for a, b, c in AREAS)
    heights = "\n".join(f"| {a} | {b} | {c} |" for a, b, c in HEIGHTS)
    marks = "\n".join(f"- **{m}.** {' '.join(words)}" for m, words in MARKS)
    kept = "\n".join(f"| {SIZES[k].room} | {SIZES[k].label} | {SIZES[k].now} | {SIZES[k].source} |"
                     for k in group["kept"])
    return f"""# The tape measure against the drawing

This file is written by `python3 -m office.floor_plan` from `office/sizes.py`. Change the sizes there, not here.

All sizes are in centimetres. The first plan is the design drawing. **Drawn** means that the number was not printed on it and was read from its lines, so it can be 1 off. A size measured with a tape wins.

![Floor plan with the differences in colour](floor-plan.svg)

## Measured, and different from a printed size

{table(printed)}

## Measured, and different from the lines of the drawing

{table(drawn)}

## Measured, and the same

{table(group["same"])}

The ceiling is {CEILING} on both plans. The clear width of the small office door is {DOOR_CLEAR} on both.

## Not measured, but changed

These follow from measured sizes, from the printed number, or from what is left between two measured rooms.

{table(group["calculated"])}

- The inside of the flat was 625 deep on the first plan. By the tape it is 208 + 388 and a wall of 12, so 608. That is 17 less.
- Through the other two rooms it is 285 + 308 and a wall of 12, so 605. The measured plan calls the wall thickness approximate, so the wall between these two rooms is drawn 15 thick. All four measured depths are kept that way.
- The rooms in the middle were not measured. With their old depths they need 625 and only 608 is there. Bathroom 2 follows from the TV wall: 198 less a wall of 12 is 186. Bathroom 1 is mark B below.

## Not measured, kept from the first plan

| Room | Size | Value | Source |
|---|---|---|---|
{kept}

The measured plan still prints 174 for bathroom 2 and 152 for the terrace, in brackets. We do not use them: 174 does not fit the measured TV wall, and for the terrace the drawn 140 was decided before.

## Areas in m²

| Room | First plan | Measured plan |
|---|---|---|
{areas}

## New on the measured plan

| Height | Measured plan | Our estimate from the photos |
|---|---|---|
{heights}

- Water connections on the kitchen wall at 155, 169.5 and 181, counted from the north end of the free length.
- Tiles in front of the kitchen wall, about {TILES} deep.
- The outlet for the hood is on the vent block, near the ceiling.
- Places of the lamps, radiators and indoor air conditioners are drawn, without numbers.

## What does not add up

The letters are the yellow marks on the plan.

{marks}

Small ones, not marked:

- Office for three: both side walls add up to 286, the room is 285.
- Meeting room: the window wall adds up to 307 and the west wall to 306, the room is 308. The passage is drawn 110 wide, 2 more than measured.
- Office for three is 445 long and the meeting room 443. The wall beside the TV is drawn 14 thick to take up the 2.
- On the first plan two printed numbers do not match its own lines: 337 to the small office door is drawn 325, and 484 to the short wall is drawn 488. The pale red walls on our plan follow the lines.
- The whole-plan sheet of the measured plan still has the old lines with new numbers. Our plan is drawn new from the numbers.

## What it means for the furniture

- **Kitchen:** 276 on a free wall of 280, so 4 stays open, not 6. All three water connections are behind the unit with the sink, which stands from 130 to 190.
- **Fridge-freezer:** about 67 deep beside a short wall that is now 58, so it sticks out about 9, not 4.
- **TV:** 145 on a wall of 198. It fits.
"""


if __name__ == "__main__":
    (DOCS / "floor-plan.svg").write_text(draw())
    (DOCS / "measured-against-drawing.md").write_text(document())
    print("written: docs/floor-plan.svg, docs/measured-against-drawing.md")
