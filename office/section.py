"""The view from above: walls cut at one height, on a plain grey ground.

Everything that belongs to the walls is split at that height. The upper part can sink into the cut.
"""
import bmesh
import bpy
from mathutils import Matrix

from office import looks, rooms, server_room
from office.flat import L
from office.mesh import TAG, Mesh
from office.sizes import CUT

GREY = (0.36, 0.36, 0.36)            # what the camera sees around the flat
OUTSIDE = ("ground", "house", "bands", "trees", "blocks", "wing")
FAR = 9000


def ground(world, parts):
    """The street and the houses go. The flat lies on a thin slab, and all around is one grey."""
    for key in OUTSIDE:
        for some in parts[key]:
            for ob in some if isinstance(some, list) else [some]:            # the trees stand in rows
                bpy.data.objects.remove(ob)
    slab = Mesh("slab", looks.material("slab", (0.22, 0.22, 0.22), 0.9, spec=0.1))
    slab.box(-175, -30, -30, L["e3"] + 20, L["south"] + 30, -1)
    slab.object()
    mat = bpy.data.materials.new("plain grey")
    n = looks.Nodes(mat.node_tree)
    n.add("ShaderNodeOutputMaterial", (n.add("ShaderNodeEmission", ((*GREY, 1), 1.0)),))
    floor = Mesh("plain ground", mat)
    floor.solid = False
    floor.quad((-FAR, -FAR, -31), (FAR, -FAR, -31), (FAR, FAR, -31), (-FAR, FAR, -31))
    floor.object()
    n = looks.Nodes(world.node_tree)
    seen = n.add("ShaderNodeBackground", ((*GREY, 1), 1.0))
    lit = n.add("ShaderNodeBackground", ((1.0, 0.995, 0.985, 1), 0.80))
    eye = n.add("ShaderNodeLightPath", out="Is Camera Ray")
    n.add("ShaderNodeOutputWorld", (n.add("ShaderNodeMixShader", (eye, lit, seen)),))


def belongs_to_walls(parts):
    """All objects that are cut: the walls, what is in them and what hangs on them. Not the furniture on the floor."""
    out = list(parts["walls"] + parts["frames"] + parts["wall_tiles"] + parts["fixtures"] + parts["cooling"] + parts["small"])
    out += [ob for ob, _, _ in parts["doors"]] + [ob for pair in parts["windows"] for ob in pair if ob]
    for key, group in parts["kitchen"].items():
        out += group if key != "fridge" else []
    for group in parts["glass wall"].values():
        out += group
    for sign in parts.get("signs", {}).values():
        out += [ob for group in sign.values() for ob in group]
    for group in parts.get("slats", {}).values():
        out += group
    for group in parts.get("pictures", {}).values():
        out += group
    out += server_room.objects(parts["server room"], "vent", "pipe", "hoses")
    for piece in parts["rooms"]:
        if piece.place.piece in rooms.ON_WALL:
            out += [q for ob in piece.parts for q in rooms.family(ob)]
    return out


def half(ob, upper):
    """One part of the object as a new mesh, closed where it is cut. None: nothing is left."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.transform(ob.matrix_world)
    made = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6, plane_co=(0, 0, CUT / 100), plane_no=(0, 0, 1),
                                  clear_inner=upper, clear_outer=not upper)
    if not bm.faces:
        bm.free()
        return None
    names = [q.name if q else "" for q in ob.data.materials]
    dark = next((k for k, q in enumerate(names) if q == "cut"), 0)
    edges = [q for q in made["geom_cut"] if isinstance(q, bmesh.types.BMEdge) and q.is_valid]
    for face in bmesh.ops.holes_fill(bm, edges=edges, sides=0)["faces"]:
        face.material_index, face.smooth = dark, False
    bm.normal_update()
    me = bpy.data.meshes.new(ob.name + (" above" if upper else " below"))
    for mat in ob.data.materials:
        me.materials.append(mat)
    bm.transform(ob.matrix_world.inverted() if not upper else Matrix.Translation((0, 0, -CUT / 100)))
    bm.to_mesh(me)
    bm.free()
    return me


def split(parts):
    """Cuts everything that is higher than the cut. Gives back the upper parts; at scale z = 0 they are gone."""
    bpy.context.view_layer.update()
    uppers = []
    for ob in belongs_to_walls(parts):
        if ob.type != "MESH" or not ob.data.vertices:
            continue
        zs = [(ob.matrix_world @ v.co).z * 100 for v in ob.data.vertices]
        if max(zs) <= CUT + 0.01:
            continue
        top, low = half(ob, True), half(ob, False) if min(zs) < CUT - 0.01 else None
        if top:
            up = bpy.data.objects.new(ob.name + " above", top)
            up.location.z = CUT / 100
            up.visible_shadow = ob.visible_shadow
            bpy.data.collections[TAG].objects.link(up)
            uppers.append(up)
        if low:
            ob.data = low
        else:
            ob.hide_render = ob.hide_viewport = True
    return uppers


def sink(uppers):
    """The upper parts go down into the cut."""
    def go(k):
        left = 1 - k * k * (3 - 2 * k)
        for ob in uppers:
            ob.scale = (1, 1, left) if left > 1e-4 else (0, 0, 0)
    return go
