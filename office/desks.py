"""The desk with everything on it: monitors on their riser, and the laptop. The screens show our own code.

Every piece of furniture is made around the middle of its place on the floor: x to the right, y towards
the one who looks at its front, z up, in centimetres. A piece is a list of objects in the order in which
they appear.
"""
import io
import keyword
import math
import os
import tokenize

import bpy
from mathutils import Matrix

from office.mesh import TAG, Mesh, flat_bar, rounded
from office.sizes import DESK, LAPTOP, MONITOR, RISER

HERE = os.path.dirname(os.path.abspath(__file__))
INKS = ["code_plain", "code_key", "code_text", "code_number", "code_name", "code_note", "code_line"]
LINE = 1.62 / 1.022             # line spacing for a row of 1.62 letters
MONO, SANS = "DejaVuSansMono.woff2", "Inter.woff2"          # both come with Blender


def fix(child, parent):
    """The child goes wherever its parent goes."""
    child.location -= parent.location
    child.parent = parent
    return child


# ---- writing ------------------------------------------------------------------------------
def font(name):
    path = os.path.join(bpy.utils.system_resource("DATAFILES"), "fonts", name)
    return bpy.data.fonts.load(path, check_existing=True)


def write(name, body, size, materials, inks=None, face=SANS, line=1.0, align="LEFT", fine=2):
    """Words as a flat mesh, in metres, x to the right and y up. inks: a number of a material for every letter."""
    curve = bpy.data.curves.new("words", "FONT")
    curve.body, curve.size, curve.font = body, size / 100, font(face)
    curve.space_line, curve.resolution_u, curve.align_x = line, fine, align
    for mat in materials:
        curve.materials.append(mat)
    for k, ink in enumerate(inks or ()):
        if ink:
            curve.body_format[k].material_index = ink
    ob = bpy.data.objects.new("words", curve)
    bpy.data.collections[TAG].objects.link(ob)
    graph = bpy.context.evaluated_depsgraph_get()
    graph.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(graph), preserve_all_data_layers=False, depsgraph=graph)
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(curve)
    me.name = name
    return me


def coloured(source):
    """The lines of a program, and a colour for every letter."""
    lines = source.split("\n")
    inks = [[0] * len(q) for q in lines]
    last = ""
    for t in tokenize.generate_tokens(io.StringIO(source).readline):
        ink = 0
        if t.type == tokenize.COMMENT:
            ink = 5
        elif t.type in (tokenize.STRING, getattr(tokenize, "FSTRING_START", -1), getattr(tokenize, "FSTRING_MIDDLE", -1),
                        getattr(tokenize, "FSTRING_END", -1)):
            ink = 2
        elif t.type == tokenize.NUMBER:
            ink = 3
        elif t.type == tokenize.NAME:
            ink = 1 if keyword.iskeyword(t.string) else 4 if last in ("def", "class") or t.line[t.end[1]:t.end[1] + 1] == "(" else 0
        if t.string.strip():
            last = t.string
        if ink:
            for row in range(t.start[0], t.end[0] + 1):
                a = t.start[1] if row == t.start[0] else 0
                b = t.end[1] if row == t.end[0] else len(lines[row - 1])
                for k in range(a, min(b, len(lines[row - 1]))):
                    inks[row - 1][k] = ink
    return lines, inks


def code(m, name, file, start, wide, high, letter, side=0.0):
    """What a screen shows: an editor with one of our files. Gives back a mesh, x to the right, y up, from the
    lower left corner, in metres. side: how wide the list of files is."""
    with open(os.path.join(HERE, file), encoding="utf-8") as f:
        lines, inks = coloured(f.read())
    first = next(k for k, q in enumerate(lines) if q.startswith(start))
    row, step = letter * 1.62, letter * 0.602                        # height of a line, width of a letter
    bar, tabs = row * 1.25, row * 1.7
    rows = int((high - bar - tabs - row * 0.6) / row)
    room = int((wide - side - step * 6) / step)
    body, ink = "", []
    for k in range(first, min(first + rows, len(lines))):
        text = lines[k][:room]
        body += f"{k + 1:4d}  " + text + "\n"
        ink += [6] * 6 + inks[k][:room] + [0]
    mats = [m[q] for q in INKS]
    words = [(write(name, body, letter, mats, ink, MONO, LINE, fine=1), side, high - tabs - row)]
    files = sorted(q for q in os.listdir(HERE) if q.endswith(".py") and q != "__init__.py")
    if side:
        listed = "OFFICE\n" + "\n".join("  " + q for q in files)
        words.append((write(name, listed, letter, mats, [4 if listed[:k].rfind(file) == listed[:k].rfind("\n") + 3 else 0
                                                        for k in range(len(listed))], MONO, LINE, fine=1),
                      letter, high - tabs - row))
    words.append((write(name, "  " + file, letter, mats, None, MONO, fine=1), side, high - tabs * 0.62))
    words.append((write(name, f"main     Ln {first + 9}, Col 13     Spaces: 4     UTF-8     Python", letter * 0.92, mats,
                        None, MONO, fine=1), letter, bar * 0.32))
    back = Mesh(name, m["screen"], m["screen_side"], m["screen_row"], m["screen_bar"])
    q = lambda x0, y0, x1, y1, z, mat: back.quad((x0, -y0, z), (x1, -y0, z), (x1, -y1, z), (x0, -y1, z), mat)
    q(0, 0, wide, high, 0, 0)
    if side:
        q(0, bar, side - 0.1, high, 0.01, 1)
    q(side, high - tabs, wide, high, 0.01, 1)
    q(side, high - tabs, side + step * (len(file) + 5), high, 0.02, 0)
    q(side, high - tabs - row * 9.35, wide, high - tabs - row * 8.35, 0.01, 2)       # the line that is being written
    q(0, 0, wide, bar, 0.02, 3)
    back.solid = False
    made = [back.object()]
    for me, x, y in words:
        me.transform(Matrix.Translation((x / 100, y / 100, 0.0004)))
        ob = bpy.data.objects.new(name, me)
        bpy.data.collections[TAG].objects.link(ob)
        made.append(ob)
    return made


def show_on(objects, corner, right, up, parent):
    """Put a screen in its place. corner: its lower left; right and up: directions, all in plan coordinates."""
    from mathutils import Vector
    way = lambda q: Vector((q[0], -q[1], q[2])).normalized()
    r, u = way(right), way(up)
    turn = Matrix((r, u, r.cross(u))).transposed().to_4x4()
    turn.translation = Vector((corner[0], -corner[1], corner[2])) / 100 - parent.location
    for ob in objects:
        ob.data.transform(turn)
        ob.parent = parent
    return parent


# ---- the desk -----------------------------------------------------------------------------
def frame(m, wide):
    """Two legs that slide in themselves, on long feet, and what holds them together under the top."""
    d, me = DESK, Mesh("desk frame", m["white_steel"], m["dark"], m["alu"], m["marks"])
    under = d["high"] - d["thick"]
    foot_w, foot_d = d["foot"]
    for s in (-1, 1):
        x = s * (wide / 2 - 15)
        me.limb([(x, -foot_d / 2, 1.9, foot_w, 1.8), (x, -foot_d / 2 + 9, 2.2, foot_w, 2.6), (x, 0, 2.3, foot_w, 3.0),
                 (x, foot_d / 2 - 9, 2.2, foot_w, 2.6), (x, foot_d / 2, 1.9, foot_w, 1.8)], section=flat_bar(0.7))
        for y in (-foot_d / 2 + 5, foot_d / 2 - 5):
            me.disc(x, y, 0, 1.1, 2.2, 1, 24)
        for z0, z1, w, t in ((3.5, 36, 9.0, 6.4), (36, 58, 8.0, 5.4), (58, under - 4, 7.0, 4.4)):
            me.rings([[(x + u, v, z) for u, v in rounded(w, t, 0.8)] for z in (z0, z1)])
        me.box(x - 5.5, -4.5, under - 9, x + 5.5, 4.5, under - 4)                  # the motor
        me.box(x - 3, -d["depth"] / 2 + 9, under - 4, x + 3, d["depth"] / 2 - 9, under)
    a = wide / 2 - 18
    for y in (-10, 7):
        me.box(-a, y, under - 4, a, y + 3, under - 1)
    me.box(-16, -6, under - 5, 16, 6, under - 1.2, 1)                              # the control box
    me.rings([[(x, y, z) for y, z in ((-34, under - 3), (-34, under - 11), (-22, under - 11), (-22, under - 3))]
              for x in (-a + 12, a - 12)], 0, (False, False))                       # the tray for the cables
    for x in (-a + 14, a - 14):
        me.box(x - 1.5, -34, under - 3, x + 1.5, -22, under)
    x, y = wide / 2 - 24, d["depth"] / 2                                             # the buttons
    me.box(x - 6, y - 5, under - 2.2, x + 6, y - 0.6, under, 1)
    for k in range(4):
        me.box(x - 5 + k * 1.7, y - 0.6, under - 1.6, x - 3.8 + k * 1.7, y - 0.45, under - 0.7, 3)
    me.box(x + 2.2, y - 0.6, under - 1.8, x + 5.2, y - 0.5, under - 0.5, 2)
    return me.object((0, 0, 0), round_edges=0.12, smooth=35)


def tops(m, wide):
    """The top in front and its extension at the back."""
    d, z = DESK, DESK["high"]
    made, j = [], d["joint"] / 2
    split = -d["depth"] / 2 + d["extension"]
    for name, y0, y1 in (("desk top", split + j, d["depth"] / 2), ("desk top extension", -d["depth"] / 2, split - j)):
        me = Mesh(name, m["white"])
        me.box(-wide / 2, y0, z - d["thick"], wide / 2, y1, z)
        made.append(me.object((0, (y0 + y1) / 2, z - d["thick"]), round_edges=0.18, smooth=35))
    return made


def riser(m, z, y):
    r, me = RISER, Mesh("monitor riser", m["white"])
    w, d, h, t = r["width"] / 2, r["depth"] / 2, r["high"], r["board"]
    me.box(-w, y - d, z + h - t, w, y + d, z + h)
    for s in (-1, 1):
        a, b = sorted((s * (w - 3), s * (w - 3 - t)))
        me.box(a, y - d + 1, z, b, y + d - 1, z + h - t)
    return me.object((0, y, z), round_edges=0.18, smooth=35)


def monitor(m, side, x, y, z, file, start):
    """One monitor, turned inwards. side -1 is the left one."""
    q, a = MONITOR, math.radians(MONITOR["turn"]) * -side
    c, s = math.cos(a), math.sin(a)
    me = Mesh("monitor", m["chair_plastic"], m["gloss_black"], m["alu"])
    me.place = lambda u, d, h: (x + u * c + d * s, y - u * s + d * c, z + h)
    w, top, low = q["width"] / 2, q["high"], q["high"] - q["panel"]
    face = q["depth"] / 2
    ring = lambda k, d, r=1.0: [(u * k, d, (top + low) / 2 + v * k) for u, v in rounded(2 * w, q["panel"], r)]
    me.rings([ring(0.55, face - 5), ring(0.62, face - 4.8), ring(0.80, face - 2.6), ring(0.965, face - 1.7),
              ring(1, face - 1.3), ring(1, face - 0.15), ring(0.997, face)], 0)
    me.box(-w + 0.3, face, low + 0.3, w - 0.3, face + 0.03, top - 0.3, 1)
    me.limb([(0, -2, 1, 7, 2.2), (0, -3.4, 8, 6.4, 2.0), (0, -3.8, 18, 6, 1.9), (0, -3, 28, 6, 1.9)], section=flat_bar(0.8))
    fw, fd = q["foot"]
    me.rings([[(u * k, v * k, h) for u, v in rounded(fw, fd, 2.5)] for k, h in ((1, 0), (1, 0.7), (0.985, 1.0))], 0)
    ob = me.object((x, y, z), smooth=35)
    sw, sh = q["screen"]
    at = me.place(-sw / 2, face + 0.06, top - 0.5 - sh)
    side_list = 12.0 if side < 0 else 0.0
    return show_on(code(m, "code on the monitor", file, start, sw, sh, 0.62, side_list), at, (c, -s, 0), (0, 0, 1), ob)


def laptop(m, x, y, z, file="sizes.py", start="# ---- the furniture"):
    """An open laptop. y is the middle of its lower part."""
    q = LAPTOP
    w, d, low = q["width"] / 2, q["depth"] / 2, q["high"] - 0.6
    me = Mesh("laptop", m["laptop"], m["keys"], m["gloss_black"], m["rubber"])
    plate = lambda wide, deep, h: [(x + u, y + v, z + h) for u, v in rounded(wide, deep, 1.4)]
    me.rings([plate(2 * w - 1.4, 2 * d - 1.4, 0.15), plate(2 * w - 0.2, 2 * d - 0.2, 0.55), plate(2 * w, 2 * d, low - 0.25),
              plate(2 * w - 0.3, 2 * d - 0.3, low)])
    for a in (-1, 1):
        for b in (-1, 1):
            me.disc(x + a * (w - 3), y + b * (d - 3), z, z + 0.2, 0.8, 3, 16)
    top, x0, y0 = z + low, x - 14.6, y - d + 3.0
    me.box(x0 - 0.3, y0 - 0.3, top, x0 + 29.5, y0 + 10.4, top + 0.02, 1)
    rows = [([1] * 14, 1.1), ([1] * 13 + [1.6], 1.75), ([1.5] + [1] * 12 + [1.1], 1.75), ([1.8] + [1] * 11 + [1.8], 1.75),
            ([2.4] + [1] * 10 + [2.2], 1.75), ([1.2, 1, 1, 1.3, 5.6, 1.3, 1, 1, 1.2], 1.75)]
    ky = y0
    for keys, deep in rows:
        unit, kx = (29.2 - 0.22 * (len(keys) - 1)) / sum(keys), x0
        for k in keys:
            me.box(kx, ky, top, kx + k * unit, ky + deep - 0.22, top + 0.14, 1)
            kx += k * unit + 0.22
        ky += deep
    me.rings([[(x + u, y + d - 5.1 + v, top + h) for u, v in rounded(12, 7.4, 0.6)] for h in (0.0, 0.025)], 0)
    me.rings([[(x + u, y + d - 5.1 + v, top + 0.03) for u, v in rounded(12 + e, 7.4 + e, 0.6)] for e in (0, 0.12)], 1, (False, False))
    lean = math.radians(q["angle"] - 90)                          # the lid
    hy, hz = y - d + 0.5, top + 0.2
    lid = lambda u, v, out: (x + u, hy - v * math.sin(lean) + out * math.cos(lean), hz + v * math.cos(lean) + out * math.sin(lean))
    ring = lambda k, out: [lid(u * k, d + v * k, out) for u, v in rounded(2 * w, 2 * d - 0.6, 1.4)]
    me.rings([ring(0.99, -0.35), ring(1, -0.2), ring(1, 0.12), ring(0.995, 0.2)])
    me.rings([ring(0.985, 0.2), ring(0.985, 0.23)], 2)
    me.tube([(x - 13, hy, hz - 0.1), (x + 13, hy, hz - 0.1)], 0.5, 1, 14)
    ob = me.object((x, y, z), smooth=35)
    sw, sh = q["screen"]
    base = d - sh / 2 + 0.6
    return show_on(code(m, "code on the laptop", file, start, sw, sh, 0.46), lid(-sw / 2, base, 0.27), (1, 0, 0),
                   (0, -math.sin(lean), math.cos(lean)), ob)


def desk(m, wide):
    """A desk with its equipment. wide: 140 or 120."""
    z, back = DESK["high"], -DESK["depth"] / 2
    y = back + 2 + RISER["depth"] / 2
    half = MONITOR["width"] / 2
    a = math.radians(MONITOR["turn"])
    x = half * math.cos(a) + MONITOR["depth"] / 2 * math.sin(a) + 0.1          # the two just do not touch
    top = z + RISER["high"]
    return [frame(m, wide), *tops(m, wide), riser(m, z, y),
            monitor(m, -1, -x, y - 1, top, "plants.py", "def fig("),
            monitor(m, 1, x, y - 1, top, "chairs.py", "def roll("),
            laptop(m, 0, y + RISER["depth"] / 2 + 7 + LAPTOP["depth"] / 2, z)]
