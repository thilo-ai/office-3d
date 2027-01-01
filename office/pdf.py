"""The PDF on A3 pages: the floor plan with sizes, the walls from the front, all pieces side by side, and every room.

python3 -m office.pdf FOLDER OUT.pdf        FOLDER holds the pictures from office/stills.py

The PDF shows the pictures on the walls and the signs, so it stays outside this repository, like the files it is made from.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from html import escape
from pathlib import Path

from office import floor_plan as plan
from office import sizes as z
from office.walls import TAPED, WALLS, across

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
INK, SOFT, BLUE, PAPER = "#1f2328", "#6b7785", "#0b5cad", "#ffffff"
WIDE, HIGH, EDGE = 420, 297, 10                  # mm, A3 on its side
SCALE = 25                                       # of the walls
L = z.layout()
BRACKETS = "A size in brackets is not measured: it is assumed, or read from a drawing or a photo. Check it before you order or drill."

REST = "Where the tape sizes do not add up, the rest is 1 or 2 cm."


def number(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


# ---- small drawing tools, everything in mm on the page -----------------------------------------------------
def text(x, y, words, size=2.6, colour=INK, weight=400, anchor="middle", halo=True):
    rim = f'stroke="{PAPER}" stroke-width="0.9" paint-order="stroke" stroke-linejoin="round"' if halo else ""
    return (f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" fill="{colour}" font-weight="{weight}" text-anchor="{anchor}" {rim}>'
            f'{escape(words)}</text>')


def line(x0, y0, x1, y1, colour=BLUE, width=0.2):
    return f'<line x1="{x0:.2f}" y1="{y0:.2f}" x2="{x1:.2f}" y2="{y1:.2f}" stroke="{colour}" stroke-width="{width}"/>'


def tick(x, y):
    return line(x - 0.8, y + 0.8, x + 0.8, y - 0.8, BLUE, 0.3)


def tag(x, y, words, small=""):
    """Words on a white label. x, y: its middle."""
    wide = max(len(words) * 1.32, len(small) * 1.16) + 2.4
    high = 6.6 if small else 3.8
    out = [f'<rect x="{x - wide / 2:.2f}" y="{y - high / 2:.2f}" width="{wide:.2f}" height="{high}" rx="0.7" fill="{PAPER}" fill-opacity="0.9"/>',
           text(x, y - high / 2 + 2.8, words, 2.5, INK, 600, halo=False)]
    if small:
        out.append(text(x, y + high / 2 - 0.9, small, 2.3, BLUE, halo=False))
    return "".join(out)


def chain(x0, y, marks, sure, tape=()):
    """One line of sizes. marks: cm from the left end; sure: one yes or no for every piece between two marks.

    tape: what was measured from a to b, where the model is 1 or 2 off.
    """
    tape = dict(tape)
    k = 10 / SCALE
    out, raised = [line(x0 + marks[0] * k, y, x0 + marks[-1] * k, y)], False
    out += [tick(x0 + q * k, y) for q in marks]
    for (a, b), ok in zip(zip(marks, marks[1:]), sure):
        if b - a < 1:                                       # a joint, not a size
            continue
        ok = ok or (a, b) in tape
        size = number(tape.get((a, b), b - a))
        words = size if ok else f"({size})"
        narrow = (b - a) * k < len(words) * 1.35 + 0.6
        raised = narrow and not raised                      # two narrow ones side by side: one of them goes higher
        out.append(text(x0 + (a + b) / 2 * k, y - (3.3 if raised else 0.9), words, 2.4, BLUE if ok else SOFT, 600 if ok else 400))
    return "".join(out)


# ---- the walls ---------------------------------------------------------------------------------------------
ABOVE, LEFT, UNDER = 15, 11, 15                  # mm around the picture of a wall: over it, left of it, under it


def widths(wall, row):
    """The marks for one line of sizes: all things of this row, and what is free between them."""
    whole = wall.span[1] - wall.span[0]
    things = sorted((sorted((across(wall, t.a), across(wall, t.b))) + [t.sure] for t in wall.things if t.row == row), key=lambda q: q[0])
    marks, sure, last = [0], [], True
    for a, b, ok in things:
        a, b = max(a, 0), min(b, whole)
        if a > marks[-1] + 0.05:
            marks.append(a)
            sure.append(ok and last)
        if b > marks[-1] + 0.05:
            marks.append(b)
            sure.append(ok)
        last = ok
    if whole > marks[-1] + 0.05:
        marks.append(whole)
        sure.append(last)
    return marks, sure


def front(wall, x, y, folder):
    """One wall with its sizes. x, y: the upper left corner of the whole block."""
    k, whole = 10 / SCALE, wall.span[1] - wall.span[0]
    px, py, w, h = x + LEFT, y + ABOVE, whole * k, z.CEILING * k
    room, name = wall.name.split(": ")
    out = [text(px, y + 3.4, f"{room}: {name}", 3.5, INK, 700, "start"),
           f'<image x="{px:.2f}" y="{py:.2f}" width="{w:.2f}" height="{h:.2f}" preserveAspectRatio="none" href="{picture(folder, "wall " + wall.name)}"/>',
           f'<rect x="{px:.2f}" y="{py:.2f}" width="{w:.2f}" height="{h:.2f}" fill="none" stroke="{INK}" stroke-width="0.35"/>']
    floor = py + h
    for t in wall.things:                                     # thin lines, so that white things show on a white wall
        a, b = sorted((across(wall, t.a), across(wall, t.b)))
        a, b = max(a, 0), min(b, whole)
        if "plant" not in t.name and t.name not in ("Thilo", "Digital Cube"):
            out.append(f'<rect x="{px + a * k:.2f}" y="{floor - t.high * k:.2f}" width="{(b - a) * k:.2f}" height="{(t.high - t.low) * k:.2f}" '
                       f'fill="none" stroke="{SOFT}" stroke-width="0.15"/>')
    lines, tags = [], []                                      # the words come last, so that no line goes through them
    tape = {tuple(sorted((across(wall, q[1]), across(wall, q[2])))): v for q, v in TAPED.items() if q[0] == wall.name}
    for t in wall.things:
        a, b = sorted((across(wall, t.a), across(wall, t.b)))
        mid = px + (a + b) / 2 * k
        w_, h_ = number(tape.get((a, b), b - a)), number(t.high - t.low)
        size = f"({w_} × {h_})" if not t.sure else f"{w_} × ({h_})" if t.name.startswith("Door") else f"{w_} × {h_}"
        half = max(len(t.name) * 1.32, len(size) * 1.16) / 2 + 1.6
        at = floor - min(t.high * 0.5, 34) * k                # it stands: the words are on it
        if t.name == "Window":
            at = floor - 196 * k
        elif t.low > 5:                                       # it hangs: the words are over it, or under it near the ceiling
            at = floor - t.low * k + 4.4 if t.high > z.CEILING - 24 else floor - t.high * k - 4.4
        if t.low > 5 and t.rule:                              # and how high its lower edge is
            up = px + (a + min(12, (b - a) / 4)) * k
            lines += [line(up, floor, up, floor - t.low * k), tick(up, floor), tick(up, floor - t.low * k)]
            tags.append(text(up + 1, floor - t.low * k * 0.5 + 0.8, number(t.low) if t.sure else f"({number(t.low)})", 2.4,
                             BLUE if t.sure else SOFT, 600, "start"))
        tags.append(tag(min(max(mid, px + half), px + w - half), at, t.name, size if "plant" not in t.name else f"({number(t.high)}) high"))
    out += lines + tags
    high, low = widths(wall, "high"), widths(wall, "low")
    if len(high[0]) > 2:
        out.append(chain(px, py - 3, *high, tape))
    if len(low[0]) > 2:
        out.append(chain(px, floor + 6.6, *low, tape))
    out.append(chain(px, floor + (11.4 if len(low[0]) > 2 else 6), [0, whole], [True]))
    up = px - 4
    out += [line(up, py, up, floor), tick(up, py), tick(up, floor),
            f'<g transform="translate({up - 1:.2f} {py + h / 2:.2f}) rotate(-90)">{text(0, 0, str(z.CEILING), 2.4, BLUE, 600)}</g>']
    return "".join(out)


WALL_PAGES = [("The walls of the big office", ("Big office",)), ("The walls of the kitchen, the hallway and the server room", ("Kitchen", "Hallway", "Server room")),
              ("The walls of the small office", ("Small office",)), ("The walls of the office for three", ("Office for three",)),
              ("The walls of the meeting room", ("Meeting room",))]


def wall_page(rooms, folder):
    x, y, high, parts = EDGE - 2, 6, z.CEILING * 10 / SCALE + ABOVE + UNDER, []
    for wall in [w for w in WALLS if w.name.split(": ")[0] in rooms]:
        wide = (wall.span[1] - wall.span[0]) * 10 / SCALE + LEFT + 5
        if x + wide > WIDE - 6 or wall.name.startswith("Hallway"):
            x, y = EDGE - 2, y + high
        parts.append(front(wall, x, y, folder))
        x += wide + 3
    return f'<svg viewBox="0 0 {WIDE} {HIGH}" width="{WIDE}mm" height="{HIGH}mm">{"".join(parts)}</svg>'


# ---- the floor plan ------------------------------------------------------------------------------------------
def furniture(d, p):
    look = dict(fill="#eceef1", stroke="#a9b0b9", width=0.9)
    size = {"desk 140": (140, 80), "desk 120": (120, 80), "office chair": (54, 54), "meeting chair": (45, 64), "bar stool": (45, 45),
            "meeting table": (z.MEETING_TABLE["width"], z.MEETING_TABLE["depth"]), "sideboard": (z.SIDEBOARD["width"], z.SIDEBOARD["depth"]),
            "printer": (40, 40), "bar table": (z.BAR_TABLE["width"], z.BAR_TABLE["depth"]), "tv": (z.TV["width"], z.TV["depth"]),
            "whiteboard": (z.WHITEBOARD["width"], 4), "tall plant": (50, 50), "low plant": (30, 30)}
    order = sorted(z.rooms(p), key=lambda q: "chair" not in q.piece and "stool" not in q.piece)         # chairs go under the tables
    for q in order:
        w, deep = size[q.piece] if q.faces in "NS" else size[q.piece][::-1]
        dx, dy = z.AHEAD[q.faces]
        x, y = q.x, q.y
        if q.piece in ("tv", "whiteboard"):                   # their place is the wall
            x, y = x + dx * w / 2 * abs(dx), y + dy * deep / 2 * abs(dy)
        round_ = "plant" in q.piece or "chair" in q.piece or "stool" in q.piece
        kind = dict(look, fill="#dcebdc", stroke="#8fb08f") if "plant" in q.piece else look
        corner = min(w, deep) / (2 if "plant" in q.piece else 4) if round_ else 1
        d.rect((x - w / 2, y - deep / 2, x + w / 2, y + deep / 2), extra=f'rx="{corner:g}"', **kind)
    for box in z.kitchen(p).values():
        d.rect(box, **look)
    g = z.glass_wall(p)
    x0, y0, x1, y1 = g["opening"]
    d.rect((g["fixed_x"][0] - 1, g["post"], g["fixed_x"][1] + 1, y1), "#cfe3f2", "#4a6f8a", 1)
    d.rect((g["leaf_x"][0] - 1, *[g["leaf"][0]], g["leaf_x"][1] + 1, g["leaf"][1]), "#cfe3f2", "#4a6f8a", 1)


def plan_page():
    d, p = plan.Sheet(plain=True), L
    s = p["south"]
    d.rect((-150, 0, -20, s), "#f4f5f6")
    d.rect((0, 0, p["e3"], s), "#fdfcf9")
    furniture(d, p)
    plan.fixtures(d, p)
    plan.walls_and_doors(d, p)
    plan.names(d, p)
    plan.dimensions(d, p)
    x0, y0, wide, high = plan.OX - 190, plan.OY - 40, 1870, s + 175
    mm = 10 / 50
    drawing = (f'<svg x="{(WIDE - wide * mm) / 2}" y="24" width="{wide * mm}" height="{high * mm}" viewBox="{x0} {y0} {wide} {high}">'
               + "".join(d.parts) + "</svg>")
    notes = [text(EDGE + 6, 12, "Floor plan", 6.2, INK, 700, "start"),
             text(EDGE + 6, 18, "Scale 1:50 when printed on A3. All sizes in centimetres.", 3.2, SOFT, 400, "start")]
    now = lambda k: z.SIZES[k]
    side = lambda q: str(q.now) if q.source == z.TAPE else f"({q.now})"
    area = {a: c for a, _, c in z.AREAS}
    rows = [("Room", "Length × depth", "Area, m²", "Floor"),
            ("Big office with the kitchen", f"{side(now('big_w'))} × {side(now('big_d'))}", area["Big office with the kitchen"], "carpet; kitchen part oak and tiles"),
            ("Small office", f"{side(now('small_w'))} × {side(now('small_d'))}", area["Small office"], "carpet"),
            ("Office for three", f"{side(now('three_w'))} × {side(now('three_d'))}", area["Office for three"], "carpet"),
            ("Meeting room", f"{side(now('meet_w'))} × {side(now('meet_d'))}", area["Meeting room"], "carpet"),
            ("Server room", f"{side(now('wc_w'))} × {side(now('wc_d'))}", "", "anti-static floor"),
            ("Bathroom 1", f"{side(now('bath1_w'))} × {side(now('bath1_d'))}", "", "tiles"),
            ("Bathroom 2", f"{side(now('bath2_w'))} × {side(now('bath2_d'))}", "", "tiles"),
            ("Storage", f"{side(now('storage_w'))} × {side(now('storage_d'))}", "", "tiles"),
            ("Terrace", f"{side(now('terrace_l'))} × {side(now('terrace_d'))}", "", "tiles")]
    y = 24 + high * mm + 8
    for k, row in enumerate(rows):
        yy = y + k * 5.6
        for x, words in zip((26, 92, 146, 176), row):
            notes.append(text(x, yy, words, 3.1, INK if k else SOFT, 700 if k and x == 26 else 400, "start"))
        notes.append(line(26, yy + 1.8, 240, yy + 1.8, "#d5dae0", 0.2))
    side_notes = [("478", BLUE, "measured with a tape"), ("(285)", SOFT, "not measured"),
                  (str(z.CEILING), INK, "ceiling height in every room"),
                  (f"{z.SILL}", INK, "window sill in the office for three and the meeting room"),
                  (f"{z.WINDOW_TOP}", INK, "upper edge of these two windows")]
    for k, (sample, colour, words) in enumerate(side_notes):
        notes += [text(262, y + k * 5.6, sample, 3.3, colour, 700, "start"), text(276, y + k * 5.6, words, 3.1, INK, 400, "start")]
    notes.append(text(262, y + 6 * 5.6, "The vent in the server room is assumed. Measure it.", 3.1, INK, 400, "start"))
    notes.append(text(262, y + 7 * 5.6, "The glass wall is planned, not ordered yet.", 3.1, INK, 400, "start"))
    return f'<svg viewBox="0 0 {WIDE} {HIGH}" width="{WIDE}mm" height="{HIGH}mm">{drawing}{"".join(notes)}</svg>'


# ---- pictures --------------------------------------------------------------------------------------------------
def picture(folder, name):
    path = Path(folder).resolve() / (re.sub("[:,]", "", name.lower()).replace(" ", "-") + ".jpg")
    if not path.exists():
        sys.exit(f"The picture is missing: {path.name}")
    return path.as_uri()


def catalogue_page(folder):
    words, wide, high = json.loads((Path(folder) / "catalogue.json").read_text()), WIDE, WIDE * 3060 / 4700          # as in office/views.py
    parts = [f'<image x="0" y="18" width="{wide}" height="{high:.2f}" href="{picture(folder, "catalogue")}"/>',
             text(EDGE + 6, 12, "Every piece", 6.2, INK, 700, "start"),
             text(WIDE - EDGE - 6, 12, "Width × depth × height. The number says how many we have. The sizes of the TV, the plants, the rack and the cooling unit are assumed.", 3.2, SOFT, 400, "end")]
    spare = sum(z.SPARE.values())
    for key, q in words.items():
        if not q["name"]:
            continue
        x, y = q["at"][0] * wide, 18 + q["at"][1] * high + 4.4
        more = {"desk 140": "each with two monitors, riser and laptop", "desk 120": "each with two monitors, riser and laptop",
                "office chair": f"{q['count'] - spare} in the rooms, {spare} spare", "glass wall": "planned, not ordered yet"}.get(key, "")
        parts += [text(x, y, f"{q['count']} × {q['name']}", 3.9, INK, 700, halo=False), text(x, y + 4.3, q["size"], 3.0, "#3d434b", halo=False)]
        if more:
            parts.append(text(x, y + 8.2, more, 2.7, "#3d434b", halo=False))
    return f'<svg viewBox="0 0 {WIDE} {HIGH}" width="{WIDE}mm" height="{HIGH}mm">{"".join(parts)}</svg>'


def room_names():
    """The rooms in the order of the views. office/views.py needs Blender, so only its list of names is read."""
    source = (Path(__file__).parent / "views.py").read_text()
    return re.findall(r'^    \("([^"]+)", ', source, re.M)


def room_page(name, folder):
    return (f'<svg viewBox="0 0 {WIDE} {HIGH}" width="{WIDE}mm" height="{HIGH}mm">'
            f'<image x="0" y="0" width="{WIDE}" height="262.5" href="{picture(folder, name)}"/>'
            f'{text(EDGE + 6, 275, name, 6.2, INK, 700, "start")}</svg>')


# ---- the whole -------------------------------------------------------------------------------------------------
def pages(folder):
    out = [("Floor plan", plan_page())]
    out += [(name + f", 1:{SCALE}", wall_page(rooms, folder)) for name, rooms in WALL_PAGES]
    out.append(("Every piece", catalogue_page(folder)))
    return out + [("", room_page(name, folder)) for name in room_names()]


def html(folder):
    made = pages(folder)
    body = []
    for k, (name, drawing) in enumerate(made):
        note = f"{name}. Sizes in centimetres. {BRACKETS}" + (" " + REST) * any(q[0].split(":")[0].lower() in name.lower() for q in TAPED) if "1:" in name else BRACKETS if name == "Floor plan" else ""
        body.append(f'<section>{drawing}<footer><span>{note}</span><b>{k + 1} / {len(made)}</b></footer></section>')
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>Office 3D: plans and pictures</title><style>
@page {{ size: {WIDE}mm {HIGH}mm; margin: 0 }}
* {{ margin: 0; padding: 0; box-sizing: border-box }}
body {{ font-family: {plan.FONT}; color: {INK}; -webkit-print-color-adjust: exact }}
section {{ position: relative; width: {WIDE}mm; height: {HIGH}mm; overflow: hidden; break-after: page }}
section:last-child {{ break-after: auto }}
svg {{ display: block }}
footer {{ position: absolute; left: 16mm; right: 16mm; bottom: 5mm; display: flex; justify-content: space-between; font-size: 2.9mm; color: {SOFT} }}
</style><body>{"".join(body)}</body></html>"""


def main(folder, out):
    with tempfile.TemporaryDirectory() as temp:
        page = Path(temp) / "office.html"
        page.write_text(html(folder))
        subprocess.run([CHROME, "--headless=new", f"--user-data-dir={temp}/chrome", "--no-first-run", "--allow-file-access-from-files", "--no-pdf-header-footer",
                        f"--print-to-pdf={os.path.abspath(out)}", page.as_uri()], check=True, capture_output=True, timeout=300)
    print(f"written: {os.path.basename(out)}, {os.path.getsize(out) / 1e6:.1f} MB")


if __name__ == "__main__":
    main(*sys.argv[1:3])
