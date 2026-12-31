"""Small tools that make meshes. Plan coordinates in centimetres go in, metres come out.

On the plan x runs east and y runs south. In Blender y runs north, so y changes its sign.
"""
import math

import bmesh
import bpy

TAG = "flat"                         # the collection that holds the whole model


def P(x, y, z=0.0):
    return (x / 100, -y / 100, z / 100)


class Mesh:
    """Collects boxes, sheets, tubes and rings, and becomes one object."""

    def __init__(self, name, *materials):
        self.name, self.materials = name, list(materials)
        self.verts, self.faces, self.mats = [], [], []
        self.uv = {}                 # for patterns that follow a sheet: number of a point -> (u, v)
        self.solid = True            # solid bodies get their normals turned outwards
        self.place = None            # function (u, d, z) -> plan, for things on a wall

    def _add(self, points, faces, mat):
        n = len(self.verts)
        if self.place:
            points = [self.place(*q) for q in points]
        self.verts += [P(*q) for q in points]
        self.faces += [tuple(n + i for i in f) for f in faces]
        self.mats += mat if isinstance(mat, list) else [mat] * len(faces)
        return self

    def box(self, x0, y0, z0, x1, y1, z1, mat=0):
        """mat: one number, or a list for the sides: bottom, top, north, south, west, east."""
        q = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
        return self._add(q, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6),
                             (0, 2, 6, 4), (1, 5, 7, 3)], mat)

    def quad(self, a, b, c, d, mat=0):
        return self._add([a, b, c, d], [(0, 1, 2, 3)], mat)

    def rings(self, rings, mat=0, caps=(True, True)):
        """Skin over closed rings with the same number of points."""
        n, pts, faces = len(rings[0]), [q for r in rings for q in r], []
        for k in range(len(rings) - 1):
            for i in range(n):
                j = (i + 1) % n
                faces.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
        if caps[0]:
            faces.append(tuple(range(n))[::-1])
        if caps[1]:
            faces.append(tuple((len(rings) - 1) * n + i for i in range(n)))
        return self._add(pts, faces, mat)

    def disc(self, x, y, z0, z1, r, mat=0, n=32):
        return self.rings([oval(x, y, z, r, r, n) for z in (z0, z1)], mat)

    def tube(self, points, r, mat=0, n=8):
        """A round bar along a line of points. r: the radius, or a list with one for every point."""
        from mathutils import Vector
        pts, rings, side = [Vector(q) for q in points], [], None
        for i, q in enumerate(pts):
            way = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            if side is None:
                side = way.cross(Vector((0, 0, 1)) if abs(way.z) < 0.9 else Vector((1, 0, 0)))
            side = (side - way * side.dot(way)).normalized()      # carried along, so the bar never twists
            up = way.cross(side)
            thick = r[i] if isinstance(r, list) else r
            rings.append([tuple(q + thick * (math.cos(a) * side + math.sin(a) * up))
                          for a in (2 * math.pi * k / n for k in range(n))])
        return self.rings(rings, mat)

    def grid(self, fn, us, vs, mat=0):
        """A curved sheet. fn(u, v) gives its points; u and v are kept for the pattern."""
        n, w = len(self.verts), len(us)
        self.uv.update({n + j * w + i: (u, v) for j, v in enumerate(vs) for i, u in enumerate(us)})
        return self._add([fn(u, v) for v in vs for u in us],
                         [(j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i)
                          for j in range(len(vs) - 1) for i in range(w - 1)], mat)

    def lathe(self, x, y, profile, mat=0, n=48, caps=(True, True)):
        """A round body. profile: (radius, height) from one end to the other."""
        return self.rings([oval(x, y, z, r, r, n) for r, z in profile], mat, caps)

    def pad(self, outline, z0, z1, edge=1.0, crown=0.0, mat=0, warp=None, low=None):
        """A cushion: an outline between two heights with round edges. crown: how much the middle is higher.

        low: the radius of the lower edge, when it is another one. warp(x, y, z) may bend it.
        """
        warp, low = warp or (lambda *q: q), edge if low is None else low
        mx, my = (sum(q[k] for q in outline) / len(outline) for k in (0, 1))
        quarter = [math.pi / 2 * k / 6 for k in range(7)]
        levels = [(low * (1 - math.sin(a)), z0 + low * (1 - math.cos(a)), 1) for a in quarter]
        levels += [(edge * (1 - math.cos(a)), z1 - edge * (1 - math.sin(a)), 1) for a in quarter]
        levels = [(low, z0, k) for k in (0.02, 0.4, 0.8)] + levels
        levels += [(edge, z1 + crown * (1 - k * k), k) for k in (0.95, 0.88, 0.78, 0.65, 0.5, 0.35, 0.2, 0.08, 0.01)]
        rings = [[warp(mx + (x - mx) * k, my + (y - my) * k, z) for x, y in inset(outline, e)] for e, z, k in levels]
        return self.rings(rings, mat)

    def limb(self, knots, across=(1, 0, 0), mat=0, section=None, steps=8, round_ends=False, closed=False):
        """A bar along a smooth line. A knot is (x, y, z, size along "across", size the other way)."""
        from mathutils import Vector
        section = section or (lambda w, h: [q[:2] for q in oval(0, 0, 0, w / 2, h / 2, 24, 2.8)])
        line = spline(knots, steps, closed)
        pts, rings = [Vector(q[:3]) for q in line], []
        n = len(pts)
        for i, q in enumerate(pts):
            a, b = (pts[(i + 1) % n], pts[i - 1]) if closed else (pts[min(i + 1, n - 1)], pts[max(i - 1, 0)])
            way = (a - b).normalized()
            side = Vector(across)
            side = (side - way * side.dot(way)).normalized()
            up = way.cross(side)
            w, h = line[i][3:5]
            ends = [(0, 1)]
            if round_ends and i in (0, n - 1):
                r, sign = min(w, h) / 2, -1 if i == 0 else 1
                ends = [(sign * r * math.sin(c), math.cos(c)) for c in (math.pi / 2 * k / 5 for k in range(5))]
                ends = ends[::-1] if i == 0 else ends
            for out, k in ends:
                less = min(w, h) * (1 - k)
                rings.append([tuple(q + way * out + side * u + up * v)
                              for u, v in section(max(w - less, 0.02), max(h - less, 0.02))])
        if closed:
            rings.append(rings[0])
        return self.rings(rings, mat, (not closed, not closed))

    def sheet(self, shape, fn, step=2.0, mat=0):
        """A thin sheet with the outline shape[0] and the holes shape[1:], bent by fn(u, v)."""
        points, faces = fill(shape, step)
        n = len(self.verts)
        self.uv.update({n + k: q for k, q in enumerate(points)})
        return self._add([fn(*q) for q in points], faces, mat)

    def plate(self, shape, fn, thick, edge=0.5, step=2.5, mat=0):
        """The same as a thick plate with round edges, bent by fn(u, v, w); w goes from 0 to thick."""
        turned = [(edge * (1 - math.sin(a)), edge * (1 - math.cos(a))) for a in (math.pi / 2 * k / 4 for k in range(5))]
        levels = turned + [(e, thick - w) for e, w in turned[::-1]]
        off = lambda e: [inset(r, e if k == 0 else -e) for k, r in enumerate(shape)]
        points, faces = fill(off(edge), step)
        for w in (0, thick):
            self._add([fn(u, v, w) for u, v in points], faces, mat)
        for k in range(len(shape)):
            self.rings([[fn(u, v, w) for u, v in off(e)[k]] for e, w in levels], mat, (False, False))
        return self

    def stitches(self, line, mat=0, long=0.62, gap=0.34, r=0.055):
        """A seam: short pieces of thread along a line of points."""
        from mathutils import Vector
        pts, start, piece = [Vector(q) for q in line], 0.0, []
        for a, b in zip(pts, pts[1:]):
            length, t = (b - a).length, 0.0
            while length - t > 1e-6:
                left = (long if start < long else long + gap) - start
                go = min(left, length - t)
                if start < long:
                    piece = piece or [a + (b - a) * (t / length)]
                    piece.append(a + (b - a) * ((t + go) / length))
                start, t = start + go, t + go
                if piece and start >= long - 1e-6:
                    self.tube([tuple(q) for q in (piece[0], piece[-1])], r, mat, 5)
                    piece = []
                if start >= long + gap - 1e-6:
                    start = 0.0
        return self

    def object(self, origin=(0, 0, 0), round_edges=0.0, smooth=None):
        """origin in plan coordinates; round_edges in cm; smooth is an angle in degrees."""
        o = P(*origin)
        me = bpy.data.meshes.new(self.name)
        me.from_pydata([tuple(a - b for a, b in zip(v, o)) for v in self.verts], [], self.faces)
        for m in self.materials:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", self.mats)
        if self.uv:
            layer = me.uv_layers.new(name="pattern")
            layer.data.foreach_set("uv", [c for q in me.loops for c in self.uv.get(q.vertex_index, (0, 0))])
        if self.solid or round_edges:
            bm = bmesh.new()
            bm.from_mesh(me)
            if self.solid:
                bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            if round_edges:
                sharp = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > 0.6]
                bmesh.ops.bevel(bm, geom=sharp, offset=round_edges / 100, segments=3, profile=0.5,
                                affect="EDGES", clamp_overlap=True)
            bm.to_mesh(me)
            bm.free()
        if smooth:
            me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
            me.set_sharp_from_angle(angle=math.radians(smooth))
        me.update()
        ob = bpy.data.objects.new(self.name, me)
        ob.location = o
        bpy.data.collections[TAG].objects.link(ob)
        return ob


def oval(x, y, z, rx, ry, n=32, square=2.0):
    """One ring. square 2 is an ellipse, more than 2 gets closer to a rectangle."""
    ring = []
    for k in range(n):
        a = 2 * math.pi * k / n
        c, s = math.cos(a), math.sin(a)
        ring.append((x + rx * math.copysign(abs(c) ** (2 / square), c),
                     y + ry * math.copysign(abs(s) ** (2 / square), s), z))
    return ring


def bends(points, r, n=8):
    """A line with square corners gets round ones with radius r."""
    from mathutils import Vector
    pts = [Vector(q) for q in points]
    line = [tuple(pts[0])]
    for a, c, b in zip(pts, pts[1:], pts[2:]):
        come, go = (c - a).normalized(), (b - c).normalized()
        for k in range(n + 1):
            w = math.pi / 2 * k / n
            line.append(tuple(c - come * r * (1 - math.sin(w)) + go * r * (1 - math.cos(w))))
    return line + [tuple(pts[-1])]


def on_wall(x, y, looks):
    """Place things on a wall: u along it, d out of it, z up. looks: N, S, W or E."""
    return {
        "S": lambda u, d, z: (x + u, y + d, z), "N": lambda u, d, z: (x + u, y - d, z),
        "E": lambda u, d, z: (x + d, y + u, z), "W": lambda u, d, z: (x - d, y + u, z),
    }[looks]


def rounded(w, h, r, n=5):
    """A rectangle around the middle with round corners, as a line of points."""
    r = min(r, w / 2, h / 2)
    return [(cx + r * math.cos(a), cy + r * math.sin(a))
            for q, (cx, cy) in enumerate(((w / 2 - r, h / 2 - r), (r - w / 2, h / 2 - r),
                                          (r - w / 2, r - h / 2), (w / 2 - r, r - h / 2)))
            for a in (math.pi / 2 * (q + k / n) for k in range(n + 1))]


def flat_bar(r):
    """The section of a bar with corners of radius r, for limb()."""
    return lambda w, h: rounded(w, h, min(r, w / 2, h / 2), 4)


def spline(knots, steps=8, closed=False):
    """A smooth line through all knots. A knot may have any number of values."""
    n, line = len(knots), []
    at = (lambda i: knots[i % n]) if closed else (lambda i: knots[min(max(i, 0), n - 1)])
    for i in range(n if closed else n - 1):
        a, b, c, d = at(i - 1), at(i), at(i + 1), at(i + 2)
        for k in range(steps):
            t = k / steps
            line.append(tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t
                                     + (3 * q - p - 3 * r + s) * t ** 3) for p, q, r, s in zip(a, b, c, d)))
    return line if closed else line + [tuple(knots[-1])]


def mirrored(half, steps=6):
    """A closed outline that is the same left and right. half: its points from x = 0 around to x = 0 again."""
    return spline(list(half) + [(-x, y) for x, y in half[-2:0:-1]], steps, True)


def area(ring):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1])) / 2


def inset(ring, e):
    """The outline moved inwards by e, outwards when e is negative."""
    if not e:
        return list(ring)
    sign, out = math.copysign(1, area(ring)), []
    for a, q, b in zip(ring[-1:] + ring[:-1], ring, ring[1:] + ring[:1]):
        x, y = b[0] - a[0], b[1] - a[1]
        d = math.hypot(x, y) or 1
        out.append((q[0] - sign * y / d * e, q[1] + sign * x / d * e))
    return out


def inside(x, y, shape):
    odd = False
    for ring in shape:
        for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
            if (y0 > y) != (y1 > y) and x < x0 + (y - y0) / (y1 - y0) * (x1 - x0):
                odd = not odd
    return odd


def fill(shape, step):
    """Triangles that fill an outline with holes, with more points inside, so that it can be bent."""
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt
    points, edges = [], []
    for ring in shape:
        n = len(points)
        points += ring
        edges += [(n + k, n + (k + 1) % len(ring)) for k in range(len(ring))]
    rim = list(points)
    xs, ys = [q[0] for q in shape[0]], [q[1] for q in shape[0]]
    nx, ny = (max(2, round((max(q) - min(q)) / step)) for q in (xs, ys))
    for i in range(1, nx):
        for j in range(1, ny):
            x, y = min(xs) + (max(xs) - min(xs)) * i / nx, min(ys) + (max(ys) - min(ys)) * j / ny
            if inside(x, y, shape) and min((x - a) ** 2 + (y - b) ** 2 for a, b in rim) > (0.45 * step) ** 2:
                points.append((x, y))
    made, _, faces, *_ = delaunay_2d_cdt([Vector(q) for q in points], edges, [], 0, 1e-6)
    made = [tuple(q) for q in made]
    middle = lambda f: [sum(made[k][i] for k in f) / 3 for i in (0, 1)]
    return made, [tuple(f) for f in faces if inside(*middle(f), shape)]
