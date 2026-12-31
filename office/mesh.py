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
        """A round bar along a line of points."""
        from mathutils import Vector
        pts, rings, side = [Vector(q) for q in points], [], None
        for i, q in enumerate(pts):
            way = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            if side is None:
                side = way.cross(Vector((0, 0, 1)) if abs(way.z) < 0.9 else Vector((1, 0, 0)))
            side = (side - way * side.dot(way)).normalized()      # carried along, so the bar never twists
            up = way.cross(side)
            rings.append([tuple(q + r * (math.cos(a) * side + math.sin(a) * up))
                          for a in (2 * math.pi * k / n for k in range(n))])
        return self.rings(rings, mat)

    def object(self, origin=(0, 0, 0), round_edges=0.0, smooth=None):
        """origin in plan coordinates; round_edges in cm; smooth is an angle in degrees."""
        o = P(*origin)
        me = bpy.data.meshes.new(self.name)
        me.from_pydata([tuple(a - b for a, b in zip(v, o)) for v in self.verts], [], self.faces)
        for m in self.materials:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", self.mats)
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
