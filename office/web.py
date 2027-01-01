"""The model for the web page: the office with its light, and every piece on its own.

/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P office/web.py -- SITE MEDIA [office] [pieces] [shots] [--quick] [--only PIECE,PIECE]

Into SITE/public/model, which belongs to the repository: office.glb, the picture with the light of the rooms, one file for
every piece, and SITE/src/pieces.json with names, sizes, colours, counts and places. Into MEDIA, which stays outside:
the pictures on the walls and the signs (art.glb), the signs on their own, and a picture of every piece. They are hidden while the light is
calculated, so that not even their shadow is in the repository.

A browser does not know the formulas of our materials. The rooms get one picture with colour and light together, straight
from Cycles. The furniture gets plain colours, and small patches of oak and cloth that are painted from the same formulas.
"""
import argparse
import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from office import catalogue, looks, rooms, section, show, signs                        # noqa: E402
from office.mesh import P, TAG                                                          # noqa: E402
from office.sizes import CUT, SPARE               # noqa: E402

ALL_ON_WALL = section.belongs_to_walls             # the cut asks for this by name, and office() gives it a shorter list
BRIGHT = 2.0                         # the light picture holds up to twice white; the page multiplies it back
UNDER = 30                           # the model ends so far under the floor
OUTSIDE = section.OUTSIDE + ("ceilings", "lamps", "pictures", "signs", "rooms")
METAL = ("steel", "brushed", "mirror", "chrome", "alu", "board_frame", "laptop")
# pieces of the catalogue, and what they are called in the list of places
KINDS = {"fig": "tall plant", "fig 2": "tall plant", "snake": "low plant", "snake 2": "low plant"}
# how much of the triangles stays inside the office, where nobody looks that closely
FEWER = {"office chair": 0.13, "meeting chair": 0.22, "bar stool": 0.2, "tall plant": 0.35, "low plant": 0.3, "desk 140": 0.3, "desk 120": 0.3,
         "sideboard": 0.5, "printer": 0.6, "meeting table": 1, "whiteboard": 0.6, "tv": 1, "bar table": 0.4}
# patches: metres of the formula on one side of the picture, and pixels
PATCH = {"light_oak_x": (1.2, 512), "vintage": (0.6, 512), "brown_cloth": (0.25, 256), "worktop": (0.5, 256), "graphite": (0.5, 256)}
LEAF = {"fig_leaf": 256, "sword_leaf": 256}      # painted in the coordinates of the leaf itself


def options():
    p = argparse.ArgumentParser()
    p.add_argument("site")
    p.add_argument("media")
    p.add_argument("what", nargs="*")
    p.add_argument("--only", help="only these pieces, with commas between them; the others stay as they are")
    p.add_argument("--quick", action="store_true", help="small light picture with few samples, for looking")
    return p.parse_args(sys.argv[sys.argv.index("--") + 1:])


# ---- small tools ---------------------------------------------------------------------------------------------
def every_object(some):
    """All objects in a part of the model, however it is packed."""
    if isinstance(some, bpy.types.Object):
        return [some]
    if isinstance(some, dict):
        some = some.values()
    if hasattr(some, "object") and not isinstance(some, (list, tuple)):
        return [some.object]
    if isinstance(some, (str, int, float, bpy.types.Material)) or some is None:
        return []
    return [ob for q in some for ob in every_object(q)]


def base(name):
    return name.split(".")[0]


def joined(name, objects, space=None):
    """One new object from many, in world coordinates or in the coordinates of `space`. Keeps the materials and the pattern."""
    back = space.inverted() if space else Matrix()
    verts, faces, slots, mats, smooth, uvs, uv = [], [], [], [], [], [], False
    for ob in objects:
        me, move, n = ob.data, back @ ob.matrix_world, len(verts)
        flip = move.determinant() < 0
        verts += [move @ v.co for v in me.vertices]
        layer = me.uv_layers.active
        for f in me.polygons:
            order = list(f.loop_indices)[::-1] if flip else list(f.loop_indices)
            mat = me.materials[f.material_index] if me.materials else None
            if mat not in mats:
                mats.append(mat)
            faces.append([me.loops[k].vertex_index + n for k in order])
            slots.append(mats.index(mat))
            smooth.append(f.use_smooth)
            uvs += [tuple(layer.data[k].uv) if layer else (0.0, 0.0) for k in order]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for mat in mats:
        me.materials.append(mat)
    me.polygons.foreach_set("material_index", slots)
    me.polygons.foreach_set("use_smooth", smooth)
    me.uv_layers.new(name="pattern").data.foreach_set("uv", [c for q in uvs for c in q])
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.data.collections[TAG].objects.link(ob)
    if any(smooth):                                        # hard edges stay hard
        only(ob)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
    return ob


def only(*objects):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objects:
        ob.hide_viewport = False
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]


def part(ob, name, wanted):
    """The faces whose material is wanted, as an object of their own."""
    import bmesh
    names = [base(q.name) if q else "" for q in ob.data.materials]
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not wanted(names[f.material_index])], context="FACES")
    if not bm.faces:
        bm.free()
        return None
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for mat in ob.data.materials:
        me.materials.append(mat)
    new = bpy.data.objects.new(name, me)
    bpy.data.collections[TAG].objects.link(new)
    return new


def tidy(ob):
    """Ends 30 cm under the floor instead of on the street, and makes one face from many flat ones, so the light has no seams."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6, plane_co=(0, 0, -UNDER / 100), plane_no=(0, 0, 1), clear_inner=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-4)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.5), use_dissolve_boundaries=False, verts=bm.verts[:], edges=bm.edges[:],
                             delimit={"MATERIAL", "NORMAL"})
    bm.to_mesh(ob.data)
    bm.free()


def picture(name, pixels, colour=True):
    """A picture from numbers between 0 and 1, rows from the bottom."""
    high, wide = pixels.shape[:2]
    im = bpy.data.images.new(name, wide, high, alpha=False)
    if not colour:
        im.colorspace_settings.name = "Non-Color"
    full = np.ones((high, wide, 4), dtype=np.float32)
    full[..., :3] = np.clip(pixels[..., :3], 0, 1)
    im.pixels.foreach_set(full.ravel())
    im.update()
    im.pack()
    return im


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * np.power(np.maximum(v, 1e-9), 1 / 2.4) - 0.055)


def numbers(im):
    out = np.empty(im.size[0] * im.size[1] * 4, dtype=np.float32)
    im.pixels.foreach_get(out)
    return out.reshape(im.size[1], im.size[0], 4)


# ---- materials for a browser ---------------------------------------------------------------------------------
def surface(mat):
    return next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)


def painted(m, name, wide, pixels, uv=False):
    """The colour of a formula, painted on a flat square. Gives back its numbers, linear."""
    scene = bpy.context.scene
    mat = m[name].copy()
    t, s = mat.node_tree, surface(mat)
    glow = t.nodes.new("ShaderNodeEmission")
    if s.inputs["Base Color"].links:
        t.links.new(s.inputs["Base Color"].links[0].from_socket, glow.inputs["Color"])
    else:
        glow.inputs["Color"].default_value = s.inputs["Base Color"].default_value
    out = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL")
    t.links.new(glow.outputs[0], out.inputs["Surface"])
    im = bpy.data.images.new("paint", pixels, pixels, alpha=False, float_buffer=True)
    im.colorspace_settings.name = "Non-Color"
    node = t.nodes.new("ShaderNodeTexImage")
    node.image = im
    t.nodes.active = node
    me = bpy.data.meshes.new("paint")
    h = wide / 2
    me.from_pydata([(-h, -h, 0), (h, -h, 0), (h, h, 0), (-h, h, 0)], [], [(0, 1, 2, 3)])
    me.uv_layers.new(name="pattern").data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1])
    me.materials.append(mat)
    ob = bpy.data.objects.new("paint", me)
    bpy.data.collections[TAG].objects.link(ob)
    only(ob)
    was, scene.cycles.samples = scene.cycles.samples, 4
    bpy.ops.object.bake(type="EMIT", margin=0)
    scene.cycles.samples = was
    out = numbers(im)[..., :3].copy()
    bpy.data.objects.remove(ob)
    bpy.data.images.remove(im)
    return out


def plain(name, colour, rough=0.5, metal=0.0, glow=0.0, image=None, alpha=1.0, both=True):
    """A material that every browser understands."""
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = not both
    s = surface(mat) or mat.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    s.inputs["Base Color"].default_value = (*colour, 1)
    s.inputs["Roughness"].default_value, s.inputs["Metallic"].default_value = rough, metal
    if image:
        node = mat.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = image
        mat.node_tree.links.new(node.outputs["Color"], s.inputs["Base Color"])
        if glow:
            mat.node_tree.links.new(node.outputs["Color"], s.inputs["Emission Color"])
    if glow:
        s.inputs["Emission Strength"].default_value = glow
        if not image:
            s.inputs["Emission Color"].default_value = (*colour, 1)
    if alpha < 1:
        s.inputs["Alpha"].default_value = alpha
        mat.surface_render_method = "BLENDED"
    return mat


class Web:
    """Our materials, translated. Every one is made when it is first needed."""

    def __init__(self, m):
        self.m, self.made = m, {}

    def get(self, name):
        if name.startswith("web "):
            return bpy.data.materials[name]
        if name not in self.made:
            self.made[name] = self.make(name)
        return self.made[name]

    def make(self, name):
        if name in ("light_oak_y", "light_oak_z"):
            return self.get("light_oak_x")
        mat = self.m.get(name) or next(q for q in bpy.data.materials if q.name == name)
        s = surface(mat)
        if name == "glass" or not s:
            return plain("web glass", (0.80, 0.90, 0.90), 0.05, alpha=0.16)
        rough, metal, colour = s.inputs["Roughness"], s.inputs["Metallic"].default_value, s.inputs["Base Color"]
        rough = 0.35 if rough.links else rough.default_value
        if name in PATCH or name in LEAF:
            wide, pixels = PATCH.get(name) or (0.2, LEAF[name])
            return plain("web " + name, (1, 1, 1), rough, metal, image=picture(name, srgb(painted(self.m, name, wide, pixels))))
        flat = tuple(float(v) for v in painted(self.m, name, 0.4, 32).mean(axis=(0, 1))) if colour.links else tuple(colour.default_value)[:3]
        if name == "chair_mesh":
            return plain("web chair_mesh", flat, 0.7, alpha=0.86)
        shines = name.startswith(("led", "screen", "code"))
        return plain("web " + name, flat, max(rough, 0.25), metal, glow=1.0 if shines else 0.0)

    def translate(self, ob):
        """Give the object web materials, and the oak and cloth their coordinates."""
        me = ob.data
        names = [base(q.name) if q else "plastic" for q in me.materials]
        uv = me.uv_layers["pattern"].data
        for f in me.polygons:
            name = names[f.material_index]
            if base(name).startswith("light_oak"):
                along = "xyz".index(name[-1])
            elif name in PATCH:
                along = 0
            else:
                continue
            wide = PATCH["light_oak_x" if name.startswith("light_oak") else name][0]
            flat = max(range(3), key=lambda k: abs(f.normal[k]))
            if flat == along:                              # the end of a board
                u, v = [k for k in range(3) if k != flat]
            else:
                u, v = along, next(k for k in range(3) if k not in (along, flat))
            for k in f.loop_indices:
                co = me.vertices[me.loops[k].vertex_index].co
                uv[k].uv = (co[u] / wide + 0.5, co[v] / wide + 0.5)
        made = [self.get(q) for q in names]
        for k, mat in enumerate(made):
            me.materials[k] = mat
        return ob


# ---- the screens: a picture instead of a hundred thousand little triangles ----------------------------------------
def screens(objects, key, shots):
    """Takes the letters off the screens and gives every screen one picture of them.

    shots: pictures that are made already, by the name of what is on the screen.
    """
    rest, code = [], []
    for ob in objects:
        (code if base(ob.name).startswith("code on") else rest).append(ob)
    groups = {}
    for ob in code:
        groups.setdefault(ob.parent, []).append(ob)
    for number, (parent, some) in enumerate(sorted(groups.items(), key=lambda q: (base(q[0].name), round(q[0].matrix_world.translation.x, 2)))):
        ground = max(some, key=lambda ob: "screen" in [base(q.name) for q in ob.data.materials])
        first = next(f for f in ground.data.polygons if base(ground.data.materials[f.material_index].name) == "screen")
        corners = [ground.matrix_world @ ground.data.vertices[k].co for k in first.vertices]
        a, b, c, d = corners                               # lower left, lower right, upper right, upper left
        name = f"screen {number + 1}"                      # the same three on every desk
        if name not in shots:
            shots[name] = plain("web " + name, (1, 1, 1), 0.3, glow=1.0, image=shoot(name, some, a, b, d))
        out = (b - a).cross(d - a).normalized() * 0.0012
        me = bpy.data.meshes.new(name)
        me.from_pydata([q + out for q in corners], [], [(0, 1, 2, 3)])
        me.uv_layers.new(name="pattern").data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1])
        me.materials.append(shots[name])
        ob = bpy.data.objects.new(name, me)
        bpy.data.collections[TAG].objects.link(ob)
        rest.append(ob)
    bpy.context.view_layer.update()
    return rest


def shoot(name, objects, a, b, d):
    """One screen, straight from the front, with nothing else."""
    scene, r = bpy.context.scene, bpy.context.scene.render
    x, y = (b - a), (d - a)
    data = bpy.data.cameras.new(name)
    cam = bpy.data.objects.new(name, data)
    scene.collection.objects.link(cam)
    turn = Matrix((x.normalized(), y.normalized(), x.cross(y).normalized())).transposed().to_4x4()
    turn.translation = (b + d) / 2 + x.cross(y).normalized() * 0.05
    cam.matrix_world = turn
    data.type, data.ortho_scale, data.sensor_fit, data.clip_start, data.clip_end = "ORTHO", x.length, "HORIZONTAL", 0.001, 0.1
    hidden = [ob for ob in bpy.data.objects if ob not in objects and not ob.hide_render]
    for ob in hidden:
        ob.hide_render = True
    keep = scene.camera, r.engine, scene.view_settings.view_transform, scene.view_settings.exposure, r.resolution_x, r.resolution_y
    scene.camera, r.engine, scene.view_settings.view_transform, scene.view_settings.exposure = cam, "BLENDER_EEVEE", "Standard", 0
    r.resolution_x, r.resolution_y = 1024, round(1024 * y.length / x.length)
    r.image_settings.file_format = "PNG"
    r.filepath = os.path.join(bpy.app.tempdir, name + ".png")
    bpy.ops.render.render(write_still=True)
    scene.camera, r.engine, scene.view_settings.view_transform, scene.view_settings.exposure, r.resolution_x, r.resolution_y = keep
    for ob in hidden:
        ob.hide_render = False
    bpy.data.objects.remove(cam)
    im = bpy.data.images.load(r.filepath)
    im.name = name
    im.pack()
    return im


def fewer(ob, share):
    if share < 1:
        only(ob)
        mod = ob.modifiers.new("fewer", "DECIMATE")
        mod.ratio, mod.use_collapse_triangulate = share, True
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return ob


def write(path, objects):
    only(*objects)
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_apply=False, export_animations=False, export_lights=False,
        export_cameras=False, export_materials="EXPORT", export_image_format="WEBP", export_image_quality=82, export_extras=False,
        export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=7, export_draco_position_quantization=14,
        export_draco_normal_quantization=9, export_draco_texcoord_quantization=13, export_gpu_instances=False)
    print(f"written {os.path.basename(path)}: {os.path.getsize(path) / 1e6:.2f} MB, "
          f"{sum(len(f.vertices) - 2 for ob in objects if ob.type == 'MESH' for f in ob.data.polygons):,} triangles", flush=True)


def ready(samples):
    """Cycles on the processor: the graphics chip may be busy with the walk."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    c = scene.cycles
    c.device, c.samples, c.use_adaptive_sampling, c.use_denoising, c.seed = "CPU", samples, False, True, 1
    c.max_bounces, c.diffuse_bounces, c.sample_clamp_indirect = 8, 6, 4.0
    return scene


# ---- the office ------------------------------------------------------------------------------------------------
def on_wall(p):
    """What belongs to the walls and is cut with them. The furniture stays whole."""
    hung = {id(ob) for piece in p["rooms"] for q in piece.parts for ob in rooms.family(q)}
    return [ob for ob in ALL_ON_WALL(p) if id(ob) not in hung]


def art(p, web, uppers, media):
    """The pictures and the signs, for the folder outside the repository. Gives back the upper parts of everything else."""
    mine = every_object(p.get("pictures")) + every_object(p.get("signs"))
    names = {ob.name for ob in mine}
    ups = [ob for ob in uppers if ob.name.removesuffix(" above") in names]
    rest = [ob for ob in uppers if ob not in ups]
    out = []
    for name, some in (("low", [ob for ob in mine if not ob.hide_render]), ("up", ups)):
        if some:
            ob = joined("art " + name, some)
            for k, mat in enumerate(ob.data.materials):
                s, key = surface(mat), base(mat.name)
                node = s and s.inputs["Base Color"].links and s.inputs["Base Color"].links[0].from_node
                if key.startswith("picture"):
                    im = node.image
                    longest = max(im.size)
                    if longest > 1024:
                        im.scale(*(round(q * 1024 / longest) for q in im.size))
                    ob.data.materials[k] = plain("web " + mat.name, (1, 1, 1), 0.7, image=im)
                elif key.startswith("sign") or key.startswith("#"):
                    ob.data.materials[k] = plain("web " + mat.name, tuple(s.inputs["Base Color"].default_value)[:3], 0.6)
                else:
                    ob.data.materials[k] = web.get(key)
            out.append(ob)
    if out:
        write(os.path.join(media, "art.glb"), out)
    for ob in mine + ups + out:
        bpy.data.objects.remove(ob)
    return rest


def baked(walls, folder, quick):
    """One picture with colour and light for both halves of the rooms."""
    size, samples = (1024, 12) if quick else (3072, 48)
    scene = ready(samples)
    only(*walls)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0, area_weight=0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, rotate_method="CARDINAL", margin_method="FRACTION", margin=1.5 / size, shape_method="AABB")
    bpy.ops.object.mode_set(mode="OBJECT")
    im = bpy.data.images.new("light", size, size, alpha=False, float_buffer=True)
    im.colorspace_settings.name = "Non-Color"
    for mat in {q for ob in walls for q in ob.data.materials}:
        node = mat.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = im
        mat.node_tree.nodes.active = node
        mat.use_backface_culling = False
    b = scene.render.bake
    b.use_pass_direct = b.use_pass_indirect = b.use_pass_diffuse = b.use_pass_emit = b.use_pass_color = True
    b.use_pass_glossy = b.use_pass_transmission = False
    begin = time.time()
    bpy.ops.object.bake(type="COMBINED", margin=4, margin_type="EXTEND")
    print(f"light: {size} x {size}, {samples} samples, {time.time() - begin:.0f} s", flush=True)
    light = srgb(numbers(im) / BRIGHT)
    for name, step in (("light.webp", 1), ("light-small.webp", 2)):
        q = light[..., :3]
        if step > 1:
            q = q.reshape(size // 2, 2, size // 2, 2, 3).mean(axis=(1, 3))
        made = picture(name, q)
        path = os.path.join(folder, name)
        made.file_format = "WEBP"
        made.filepath_raw = path
        made.save(quality=86)
        print(f"written {name}: {os.path.getsize(path) / 1e6:.2f} MB", flush=True)


def office(o):
    folder = os.path.join(o.site, "public", "model")
    p = show.make(filled=True)
    m = p["materials"]
    web = Web(m)
    ready(4)
    for ob in on_wall(p):                                            # so that every cut is dark, and not baked
        if ob.type == "MESH" and "cut" not in [base(q.name) for q in ob.data.materials if q]:
            ob.data.materials.append(m["cut"])
    section.belongs_to_walls = on_wall
    uppers = section.split(p)
    section.belongs_to_walls = ALL_ON_WALL
    bpy.context.view_layer.update()
    uppers = art(p, web, uppers, o.media)

    # the rooms: two halves, each one object
    fixed = [ob for key, some in p.items() if key not in OUTSIDE + ("materials",) for ob in every_object(some)
             if ob.type == "MESH" and not ob.hide_render]
    fixed = list(dict.fromkeys(fixed))
    halves = [joined("low", fixed), joined("up", uppers)]
    for ob in fixed + uppers:
        bpy.data.objects.remove(ob)
    walls, others = [], []
    for ob in halves:
        name = ob.name
        for word, wanted in (("room", lambda q: q not in METAL + ("glass", "cut")), ("metal", lambda q: q in METAL), ("glass", lambda q: q == "glass"),
                             ("cut", lambda q: q == "cut")):
            made = part(ob, f"{word} {name}", wanted)
            if made:
                tidy(made)
                (walls if word == "room" else others).append(made)
        bpy.data.objects.remove(ob)
    for ob in others:
        if ob.name.startswith("glass"):
            ob.visible_shadow = False
    baked(walls, folder, o.quick)
    unlit = plain("web room", (1, 1, 1), 1.0, both=True)
    for ob in walls:
        while len(ob.data.materials) > 1:
            ob.data.materials.pop()
        ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))
        ob.data.materials[0] = unlit
    for ob in others:
        web.translate(ob) if "pattern" in ob.data.uv_layers else None

    # the furniture: one mesh for every kind, and a place for every piece
    meshes, shots, placed = {}, {}, []
    plants = 0
    for q in p["rooms"]:
        kind = q.place.piece
        key = kind if "plant" not in kind else f"{kind} {(plants := plants + 1)}"
        if key not in meshes:
            some = [ob for part_ in q.parts for ob in rooms.family(part_) if ob.type == "MESH"]
            if kind.startswith("desk"):
                some = screens(some, key, shots)
            solid = [ob for ob in some if not ob.name.startswith("screen ")]
            space = q.holder.matrix_world
            whole = fewer(joined(key, solid, space), FEWER[kind])
            web.translate(whole)
            extra = [ob for ob in some if ob.name.startswith("screen ")]
            if extra:
                whole = joined(key, [placed_at(whole, space)] + extra, space)
            meshes[key] = whole.data
        if kind in rooms.ON_WALL:                              # it is cut together with its wall
            ob = bpy.data.objects.new(kind, meshes[key])
            ob.matrix_world = q.holder.matrix_world
            bpy.data.collections[TAG].objects.link(ob)
            bpy.context.view_layer.update()
            for name, upper in (("low", False), ("up", True)):
                hung = bpy.data.objects.new(f"hung {name} {key}", section.half(ob, upper))
                hung.matrix_world = Matrix.Translation((0, 0, CUT / 100)) if upper else ob.matrix_world
                bpy.data.collections[TAG].objects.link(hung)
                placed.append(hung)
            continue
        ob = bpy.data.objects.new(f"piece {key}", meshes[key])
        ob.matrix_world = q.holder.matrix_world
        bpy.data.collections[TAG].objects.link(ob)
        placed.append(ob)
    write(os.path.join(folder, "office.glb"), walls + others + placed)


def placed_at(ob, space):
    ob.matrix_world = space
    bpy.context.view_layer.update()
    return ob


# ---- every piece on its own --------------------------------------------------------------------------------------
def spots(key):
    """Where the pieces of this kind stand in the office: middle and size in metres, y up, and where its front looks, for the page."""
    kind = KINDS.get(key, key)
    if key in catalogue.FIXED:
        return [box(*catalogue.FIXED[key])]
    out = []
    for q in rooms.PLACES:
        if q.piece == kind:
            w, d, low, high = SIZE[kind]
            w, d = (w, d) if q.faces in "NS" else (d, w)
            up = rooms.height(q)
            out.append(box(q.x - w / 2, q.y - d / 2, q.x + w / 2, q.y + d / 2, low + up, high + up, q.faces))
    return out


def box(x0, y0, x1, y1, z0, z1, faces):
    r = lambda v: round(v / 100, 3)
    return dict(at=[r((x0 + x1) / 2), r((z0 + z1) / 2), r((y0 + y1) / 2)], size=[r(x1 - x0), r(z1 - z0), r(y1 - y0)], faces=faces)


from office.sizes import (BAR_STOOL, BAR_TABLE, DESK, LOW_PLANT, MEETING_CHAIR, MEETING_TABLE, OFFICE_CHAIR, PRINTER, SIDEBOARD, TALL_PLANT, TV,  # noqa: E402
                          WHITEBOARD)
flat = lambda q: (q["width"], q["depth"], 0, q["high"])
SIZE = {"desk 140": (140, DESK["depth"], 0, 132), "desk 120": (120, DESK["depth"], 0, 132), "office chair": flat(OFFICE_CHAIR), "meeting table": flat(MEETING_TABLE),
        "meeting chair": flat(MEETING_CHAIR), "sideboard": flat(SIDEBOARD), "printer": flat(PRINTER), "bar table": flat(BAR_TABLE), "bar stool": flat(BAR_STOOL),
        "whiteboard": (WHITEBOARD["width"], 8, WHITEBOARD["above"], WHITEBOARD["above"] + WHITEBOARD["high"]),
        "tv": (TV["width"], 12, TV["above"], TV["above"] + TV["high"]), "tall plant": (80, 80, 0, TALL_PLANT["high"]), "low plant": (30, 30, 0, LOW_PLANT["high"])}


def outside(key):
    """The signs are not in the repository: their files go to the folder with the pictures."""
    return key.startswith("sign")


def wanted(o):
    """The pieces with a name, or only those that are asked for."""
    asked = o.only.split(",") if o.only else []
    return {key: q for key, q in catalogue.PIECES.items() if q.name and (not asked or key in asked)}


def slug(key):
    return key.replace(" ", "-")


def pieces(o):
    folder = os.path.join(o.site, "public", "model")
    list_file = os.path.join(o.site, "src", "pieces.json")
    known = {q["id"]: q for q in json.load(open(list_file, encoding="utf-8"))} if o.only else {}
    for key, q in wanted(o).items():
        m = catalogue.begin()
        ready(4)
        s = catalogue.stand(m, key)
        for ob in s.labels:
            bpy.data.objects.remove(ob)
        if q.wall:                                                    # it hangs: its middle comes to the floor of the picture
            for ob in s.wall:
                bpy.data.objects.remove(ob)
        elif key == "printer":
            for ob in s.wall:
                bpy.data.objects.remove(ob)
            for ob in s.parts:
                ob.location.z -= catalogue.PLINTH / 100
        bpy.context.view_layer.update()
        some = [ob for part_ in s.parts for ob in rooms.family(part_) if ob.type == "MESH"]
        if key.startswith("desk"):
            some = screens(some, key, {})
        web = Web(m)
        solid = web.translate(joined(slug(key), [ob for ob in some if not ob.name.startswith("screen ")]))
        extra = [ob for ob in some if ob.name.startswith("screen ")]
        whole = joined(slug(key), [solid] + extra) if extra else solid
        if key == "kitchen":
            whole = fewer(whole, 1)
        co = [v.co.copy() for v in whole.data.vertices]
        low = min(v.z for v in co)
        if q.wall:
            whole.data.transform(Matrix.Translation((0, 0, -low)))
        write(os.path.join(os.path.join(o.media, "pieces") if outside(key) else folder, slug(key) + ".glb"), [whole])
        known[slug(key)] = dict(id=slug(key), name=q.name, size=q.size, colour=catalogue.COLOURS[key], count=q.count,
                           spare=SPARE.get(key, 0), assumed=key in catalogue.ASSUMED, note=catalogue.NOTES.get(key, ""), outside=outside(key), wide=round((max(v.x for v in co) - min(v.x for v in co)) * 100),
                           high=round((max(v.z for v in co) - low) * 100), places=spots(key))
    listed = [known[slug(key)] for key, q in catalogue.PIECES.items() if q.name]
    with open(list_file, "w", encoding="utf-8") as f:
        json.dump(listed, f, indent=1, ensure_ascii=False)
        f.write("\n")


PALE = ("basin 1", "basin 2", "toilet 1", "toilet 2", "bathtub")      # all white: darker, so that they show on a white page
DOTS = 4                             # pixels for one cm: every piece at the same scale
TURN, DOWN = 20, 12                  # from where all pieces are seen


def shots(o):
    """A picture of every piece, all at the same scale, with nothing but its shadow behind it."""
    folder = os.path.join(o.media, "pieces")
    os.makedirs(folder, exist_ok=True)
    list_file = os.path.join(o.site, "src", "shots.json")
    seen = json.load(open(list_file)) if o.only else {}
    for key, q in wanted(o).items():
        m = catalogue.begin()
        scene = ready(12 if o.quick else 24)
        s = catalogue.stand(m, key)
        for ob in s.labels:
            ob.hide_render = True
        if key == "printer":
            for ob in s.wall:
                bpy.data.objects.remove(ob)
            for ob in s.parts:
                ob.location.z -= catalogue.PLINTH / 100
        elif q.wall:
            for ob in s.wall:
                ob.hide_render = True
        bpy.data.objects["empty floor"].is_shadow_catcher = True
        scene.render.film_transparent = True
        scene.view_settings.exposure = -0.55 if key in PALE else 0.2
        bpy.context.view_layer.update()
        way = show.direction(-TURN if key in ("sideboard",) else TURN, DOWN)
        cam = bpy.data.objects.new("shot", bpy.data.cameras.new("shot"))
        scene.collection.objects.link(cam)
        scene.camera, cam.rotation_euler = cam, way.to_track_quat("-Z", "Y").to_euler()
        bpy.context.view_layer.update()
        back = cam.matrix_world.to_3x3().inverted()
        co = [back @ (ob.matrix_world @ Vector(c)) for part_ in s.parts for ob in rooms.family(part_) if ob.type == "MESH" for c in tight(ob)]
        x0, x1, y0, y1 = min(v.x for v in co), max(v.x for v in co), min(v.y for v in co), max(v.y for v in co)
        side, under, over = 0.14, 0.10, 0.03                          # room for the shadow
        x0, x1, y0, y1 = x0 - side, x1 + side, y0 - under, y1 + over
        cam.location = cam.matrix_world.to_3x3() @ Vector(((x0 + x1) / 2, (y0 + y1) / 2, 30))
        d = cam.data
        d.type, d.sensor_fit, d.ortho_scale, d.clip_end = "ORTHO", "HORIZONTAL", x1 - x0, 100
        r = scene.render
        r.resolution_x, r.resolution_y = round((x1 - x0) * 100 * DOTS), round((y1 - y0) * 100 * DOTS)
        r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.quality = "WEBP", "RGBA", 88
        r.filepath = os.path.join(folder, slug(key) + ".webp")
        bpy.ops.render.render(write_still=True)
        seen[slug(key)] = [r.resolution_x / DOTS, r.resolution_y / DOTS]
        print("shot", key, seen[slug(key)], flush=True)
    with open(list_file, "w") as f:       # cm on the picture, so that the page can keep the scale
        json.dump(seen, f, indent=1)
        f.write("\n")


def tight(ob):
    """Enough of its points to know where it ends."""
    return [v.co for v in list(ob.data.vertices)[::max(len(ob.data.vertices) // 4000, 1)]]


def main():
    o = options()
    for folder in (os.path.join(o.site, "public", "model"), os.path.join(o.site, "src"), os.path.join(o.media, "pieces")):
        os.makedirs(folder, exist_ok=True)
    for name, job in (("office", office), ("pieces", pieces), ("shots", shots)):
        if name in o.what or not o.what:
            job(o)


if __name__ == "__main__":
    main()
