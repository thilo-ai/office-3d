"""Builds the model and shows it: the pieces appear one by one, and the camera walks.

In the window everything follows the clock. A list of moves says when each one starts, how long
it takes, and what it does with a number that goes from 0 to 1.
"""
import math
import time

import bpy
from mathutils import Vector

from office import carpet, flat, glass_wall, kitchen, looks, outside, pictures, rooms, section, server_room, signs, slats, tour
from office.flat import L
from office.mesh import P, TAG
from office.sizes import AHEAD, EYE, SIGN_TOP, SIGNS, SLATS

OLD = "old "                               # names of what an earlier build has left
WATTS = 15.0
LAMP_GLOW = 6.0
SUN = 3.2


# ---- the model -----------------------------------------------------------------------
def clear():
    """Take the last build out of the scene. Its meshes and materials go one build later."""
    stores = (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.worlds)
    for store in stores:
        for q in [q for q in store if q.name.startswith(OLD)]:
            store.remove(q)
    for q in [q for q in bpy.data.images if q.name.startswith(OLD + "picture ")]:
        bpy.data.images.remove(q)
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    for c in [c for c in bpy.data.collections if c.name.startswith(TAG)]:
        bpy.data.collections.remove(c)
    for store in stores:
        for q in store:
            q.name = OLD + q.name
    for q in [q for q in bpy.data.images if q.name.startswith("picture ")]:      # only ours, not what the window shows
        q.name = OLD + q.name


def make(furnished=True, divided=True, signed=True, filled=False):
    """The whole model as it is at the end. Gives back its parts by name.

    Without furniture: the empty flat. Not divided: without the glass wall. Not signed: without the signs.
    Filled: with desks, chairs, tables and plants in all rooms, with the slats on the TV wall and the pictures,
    and with the server room instead of the WC, and with the carpet over the oak.
    """
    clear()
    scene = bpy.data.scenes[0]
    col = bpy.data.collections.new(TAG)
    scene.collection.children.link(col)
    m = looks.make()
    world = bpy.data.worlds.new("sky")
    scene.world = world
    looks.sky(world)
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy, sun.angle, sun.color = SUN, math.radians(1.2), (1.0, 0.94, 0.85)
    so = bpy.data.objects.new("sun", sun)
    so.rotation_euler = Vector((-0.80, -0.42, 0.47)).to_track_quat("Z", "Y").to_euler()
    col.objects.link(so)
    look(scene)
    p = dict(
        materials=m, ground=outside.ground(m) + outside.skyline(m), house=outside.own_house(m),
        bands=outside.bands(m) + outside.courtyard(m), trees=outside.trees(m), blocks=outside.blocks(m),
        wing=outside.wing(m), walls=flat.walls(m), terrace=flat.terrace(m),
        frames=flat.door_frames(m), doors=flat.doors(m, carpet=filled), windows=flat.windows(m),
        oak=flat.oak_floors(m), skirting=flat.skirtings(m), tiles=flat.tile_floors(m),
        terrace_floor=flat.terrace_floor(m), wall_tiles=flat.wall_tiles(m),
        fixtures=([] if filled else flat.wc(m)) + flat.bathrooms(m) + flat.storage(m) + flat.cabinets(m),
        heating=flat.radiators(m), cooling=flat.coolers(m) + flat.outdoor_unit(m),
        small=flat.small_things(m), ceilings=flat.ceilings(m), lamps=flat.ceiling_lights(m, WATTS))
    for ob, _, opened in p["doors"]:
        ob.rotation_euler.z = opened
    glow(m, 1.0)
    if furnished:
        p["kitchen"] = kitchen.make(m)
        if divided:
            p["glass wall"] = glass_wall.make(m)
        if signed:
            p["signs"] = signs.make(m)
        if filled:
            p["rooms"] = rooms.make(m)
            p["slats"] = slats.make(m)
            p["pictures"] = pictures.make(m)
            p["server room"] = server_room.make(m)
            p["grille"] = server_room.grille(m, next(ob for ob, _, _ in p["doors"] if ob.name.startswith("leaf WC")))
            p["carpet"] = carpet.make(m)
            p["skirting"][2].hide_render = p["skirting"][2].hide_viewport = True
    return p


def look(scene):
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    scene.view_settings.exposure = 0.0
    e = scene.eevee
    e.taa_render_samples = 48                 # the samples of the window belong to the recorder
    e.use_raytracing = True
    e.ray_tracing_method = "SCREEN"
    e.ray_tracing_options.resolution_scale = "2"
    e.ray_tracing_options.trace_max_roughness = 0.45
    e.shadow_step_count = 2                  # enough for these soft shadows, and much faster
    e.use_fast_gi = True
    e.fast_gi_method = "AMBIENT_OCCLUSION_ONLY"
    e.fast_gi_distance = 0.6


def glow(m, k):
    node = next(n for n in m["lamp"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    node.inputs["Emission Strength"].default_value = 0.25 + LAMP_GLOW * k


# ---- the camera ----------------------------------------------------------------------
def orbit(x, y, z, turn, down, away, lens):
    """A view of a point on the plan. turn 0 looks north, 90 looks east; down in degrees."""
    a, b = math.radians(turn), math.radians(down)
    way = Vector((math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), -math.sin(b)))
    eye = Vector(P(x, y, z)) - way * away
    return (*eye, turn, down, lens)


def eye(x, y, turn, down=3, z=EYE, lens=40):
    return (*P(x, y, z), turn, down, lens)


class Camera:
    """Goes smoothly through (time, view) and never swings past a view."""

    def __init__(self, keys):
        self.t = [k[0] for k in keys]
        self.v = [k[1] for k in keys]
        n = len(keys)
        self.s = [[0.0] * len(self.v[0]) for _ in keys]
        for c in range(len(self.v[0])):
            d = [(self.v[i + 1][c] - self.v[i][c]) / (self.t[i + 1] - self.t[i]) for i in range(n - 1)]
            for i in range(1, n - 1):
                if d[i - 1] * d[i] > 0:
                    self.s[i][c] = 2 * d[i - 1] * d[i] / (d[i - 1] + d[i])

    def at(self, t):
        t = min(max(t, self.t[0]), self.t[-1])
        i = max(k for k in range(len(self.t) - 1) if self.t[k] <= t)
        h = self.t[i + 1] - self.t[i]
        u = (t - self.t[i]) / h
        a, b = (2 * u + 1) * (1 - u) ** 2, u * (1 - u) ** 2
        c, d = u * u * (3 - 2 * u), u * u * (u - 1)
        return [a * self.v[i][k] + b * h * self.s[i][k] + c * self.v[i + 1][k] + d * h * self.s[i + 1][k]
                for k in range(len(self.v[0]))]


def direction(turn, down):
    a, b = math.radians(turn), math.radians(down)
    return Vector((math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), -math.sin(b)))


def view_area():
    screen = bpy.context.window_manager.windows[0].screen
    return max((a for a in screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)


def dress_window():
    sp = view_area().spaces.active
    sp.shading.type = "RENDERED"
    sp.shading.use_scene_lights_render = sp.shading.use_scene_world_render = True
    sp.overlay.show_overlays = False
    sp.show_gizmo = False
    sp.clip_end = 4000


def aim(view):
    """Set the view of the window."""
    area = view_area()
    sp = area.spaces.active
    r = sp.region_3d
    x, y, z, turn, down, lens = view
    way = direction(turn, down)
    away = 1.0
    r.view_perspective = "PERSP"
    sp.lens = lens
    sp.clip_start = 0.05 if z < 3 else 0.4
    r.view_rotation = way.to_track_quat("-Z", "Y")
    r.view_distance = away
    r.view_location = Vector((x, y, z)) + way * away
    area.tag_redraw()


# ---- moves ---------------------------------------------------------------------------
def soft(k):
    return k * k * (3 - 2 * k)


def land(k):
    return 1 - (1 - k) ** 3


def rise(ob):
    def go(k):
        ob.scale = (1, 1, max(land(k), 0.001)) if k > 0 else (0, 0, 0)
    return go


def spread(ob):
    def go(k):
        ob.scale = (max(land(k), 0.001),) * 2 + (1,) if k > 0 else (0, 0, 0)
    return go


def grow(ob, size=1.0):
    def go(k):
        ob.scale = [size * land(k)] * 3
    return go


def drop(ob, high=1.6):
    z = ob.location.z

    def go(k):
        ob.scale = [min(k * 5, 1.0)] * 3
        ob.location.z = z + high * (1 - land(k))
    return go


def slide(ob, x=0.0, y=0.0):
    """Comes in level, from x, y metres away on the plan."""
    end = ob.location.copy()

    def go(k):
        left = 1 - land(k)
        ob.scale = [min(k * 5, 1.0)] * 3
        ob.location = (end.x + x * left, end.y - y * left, end.z)
    return go


def turn_leaf(ob, a, b):
    def go(k):
        ob.rotation_euler.z = a + (b - a) * soft(k)
    return go


def play(moves, camera):
    """Run all moves by the clock. Every tick puts things where they belong at that moment."""
    for _, _, go in moves:
        go(0.0)
    aim(camera.at(camera.t[0]))
    yield 0.4
    waiting = sorted(moves, key=lambda q: q[0])
    end = max([camera.t[-1]] + [t + d for t, d, _ in moves])
    begin = time.time()
    while True:
        now = time.time() - begin
        left = []
        for t, d, go in waiting:
            if now < t:
                left.append((t, d, go))
                continue
            k = min((now - t) / d, 1.0)
            go(k)
            if k < 1:
                left.append((t, d, go))
        waiting = left
        aim(camera.at(now))
        if now >= end and not waiting:
            return
        yield 0.01


# ---- the jobs -------------------------------------------------------------------------
MID = (L["e3"] / 2 - 40, L["south"] / 2)
HOME = orbit(*MID, 40, 0, 66, 16.2, 50)                       # the whole flat from above
STREET_VIEW = orbit(-1500, 300, 0, -68, 20, 62, 42)           # towards the terrace side
WING_VIEW = orbit(1500, 300, 0, 62, 24, 40, 42)               # towards the other wing


def build():
    """The flat rises piece by piece. About 38 seconds."""
    p = make(furnished=False)
    dress_window()
    moves = []

    def one_by_one(start, gap, seconds, goes):
        for i, go in enumerate(goes):
            moves.append((start + i * gap, seconds, go))
        return start + max(len(goes) - 1, 0) * gap + seconds
    # outside
    one_by_one(0.2, 0.35, 0.9, [spread(o) for o in p["bands"]])
    for n, row in enumerate(p["trees"]):
        one_by_one(1.6 + n * 0.5, 1.4 / len(row), 0.6, [grow(o, o["size"]) for o in row])
    one_by_one(2.6, 0.14, 0.9, [rise(o) for o in p["blocks"]])
    one_by_one(5.2, 0.1, 1.3, [rise(o) for o in p["wing"]])
    # the flat
    one_by_one(8.0, 0.15, 0.7, [rise(o) for o in p["walls"]])
    one_by_one(16.0, 0.3, 0.6, [rise(p["terrace"][0]), drop(p["terrace"][1]), drop(p["terrace"][2])])
    one_by_one(16.4, 0.12, 0.5, [rise(o) for o in p["frames"]])
    one_by_one(17.2, 0.14, 0.6, [drop(o) for o, _, _ in p["doors"]])
    for i, (frame, glass) in enumerate(p["windows"]):
        moves += [(18.8 + i * 0.25, 0.7, drop(ob)) for ob in (frame, glass) if ob]
    one_by_one(20.8, 0.8, 2.2, [s.show for s in p["oak"]])
    one_by_one(24.6, 0.3, 0.6, [rise(p["skirting"][0]), rise(p["skirting"][2])])
    one_by_one(25.0, 0.45, 1.2, [s.show for s in p["tiles"] + [p["terrace_floor"]]])
    one_by_one(26.0, 0.3, 0.8, [rise(p["skirting"][1])] + [rise(o) for o in p["wall_tiles"]])
    one_by_one(28.4, 0.16, 0.7, [drop(o) for o in p["fixtures"]])
    one_by_one(30.8, 0.16, 0.7, [drop(o) for o in p["heating"] + p["cooling"]])
    one_by_one(32.6, 0.1, 0.5, [drop(o) for o in p["small"]])
    # ceilings, lamps, light, open doors
    one_by_one(33.0, 0.1, 0.4, [drop(o, 0) for o in p["ceilings"]])
    one_by_one(33.0, 0.12, 0.6, [drop(body, 1.0) for body, _, _ in p["lamps"]])

    def light(k):
        glow(p["materials"], soft(k))
        for _, lamp, watts in p["lamps"]:
            lamp.data.energy = watts * soft(k)
    moves.append((34.6, 1.2, light))
    moves += [(35.6 + 0.3 * i, 1.1, turn_leaf(o, a, b))
              for i, (o, a, b) in enumerate(q for q in p["doors"] if q[1] != q[2])]
    x, y = MID
    yield from play(moves, Camera([
        (0.0, STREET_VIEW), (4.6, orbit(-1300, 300, 0, -60, 21, 56, 42)), (7.2, WING_VIEW),
        (9.4, orbit(x, y, 40, 22, 52, 20, 50)), (16.0, orbit(x, y, 40, 8, 57, 18.5, 50)),
        (20.6, orbit(x, y, 40, -14, 57, 17.5, 50)), (25.0, HOME),
        (28.6, orbit(1000, y, 30, 4, 62, 11.5, 50)), (32.0, orbit(980, y, 30, -5, 62, 12.0, 50)),
        (35.0, HOME), (38.0, HOME)]))


# time, x, y, direction (0 north, 90 east, 180 south, 270 west)
WALK = [
    (0.0, 448, 84, 268), (1.6, 392, 86, 262), (2.9, 367, 122, 200), (4.0, 367, 220, 186),
    (5.2, 372, 345, 236), (6.6, 330, 398, 266), (8.0, 345, 408, 215), (9.2, 420, 402, 122),
    (10.4, 540, 372, 92), (11.6, 680, 272, 80), (12.8, 850, 230, 90), (14.0, 1050, 233, 88),
    (15.2, 1210, 190, 84), (16.3, 1215, 196, 160), (17.3, 1120, 226, 246), (18.2, 1030, 246, 196),
    (19.2, 1016, 312, 140), (20.2, 1060, 356, 100), (22.4, 1270, 430, 84),
]


def walk_camera(before=2.8):
    """Glides down from above, then walks at eye level."""
    keys = [(0.0, HOME)]
    t0, x, y, turn = WALK[0]
    keys.append((before * 0.6, eye(x + 60, y + 60, turn - 268 + -62, 24, 520, 44)))
    keys += [(before + t, eye(x, y, turn - 360)) for t, x, y, turn in WALK]
    return Camera(keys)


def walk():
    """Through the empty rooms at eye level. The model is made new from the code first."""
    make(furnished=False)
    dress_window()
    yield from play([], walk_camera())


def tour_view(t):
    """The view at this second of the walk through the finished office."""
    x, y, turn, down = tour.at(t)
    return eye(x, y, turn, down, lens=tour.LENS)


def walk_finished():
    """Through the finished office, in real time. The toilets, the server room and the storage stay closed. About 62 seconds."""
    p = make(filled=True)
    dress_window()
    door = p["glass wall"]["door"]
    glass_wall.slide_door(door, tour.glass_door(0))
    aim(tour_view(0))
    yield 1.0                                                  # the window draws everything once before the clock starts
    begin = time.time()
    while (now := time.time() - begin) < tour.SECONDS:
        glass_wall.slide_door(door, tour.glass_door(now))
        aim(tour_view(now))
        yield 0.01
    aim(tour_view(tour.SECONDS))


def show_picture(path, seconds):
    """A finished picture fills the window for some time, then the 3D view comes back as it was."""
    area = view_area()
    image = bpy.data.images.load(path, check_existing=True)
    area.type = "IMAGE_EDITOR"
    try:
        space = area.spaces.active
        space.image = image
        space.show_region_header = space.show_region_toolbar = space.show_region_ui = False
        yield 0.5
        region = next(r for r in area.regions if r.type == "WINDOW")
        with bpy.context.temp_override(window=bpy.context.window_manager.windows[0], area=area, region=region):
            bpy.ops.image.view_all(fit_view=True)
        end = time.time() + seconds
        while time.time() < end:
            yield 0.2
    finally:
        area.type = "VIEW_3D"


BLOCK_BOX, FRIDGE_BOX = kitchen.PLACE["block"], kitchen.PLACE["fridge"]
MIDDLE = (BLOCK_BOX[1] + BLOCK_BOX[3]) / 2
KITCHEN_ABOVE = orbit(700, MIDDLE, 80, 125, 42, 6.5, 52)
KITCHEN_CORNER = eye(400, 285, 126, 6, 165, 42)               # the block and the fridge
KITCHEN_WHOLE = eye(300, 245, 121, 6, 150, 52)                # all of it, with the fridge
KITCHEN_FRONT = eye(60, MIDDLE, 90, 0, 125, 98)               # straight on, as on the drawing
COVER_VIEW = eye(-95, 310, -3, -3, 160, 52)


def build_kitchen():
    """The kitchen is put together piece by piece in the finished flat. About 26 seconds."""
    k = make(divided=False, signed=False)["kitchen"]
    dress_window()
    moves = []

    def one_by_one(start, gap, seconds, goes):
        moves.extend((start + i * gap, seconds, go) for i, go in enumerate(goes))
    one_by_one(3.2, 0, 0.8, [slide(o, x=-1.2) for o in k["plinth"]])
    one_by_one(4.0, 0.45, 0.7, [drop(o, 1.2) for o in k["bodies"]])
    one_by_one(6.7, 0.5, 0.8, [drop(o, 1.0) for o in k["worktops"]])
    one_by_one(8.0, 0.4, 0.7, [slide(o, x=-0.9) for o in k["fronts"]])
    one_by_one(12.4, 0.6, 0.7, [drop(o, 0.6) for o in k["top"]])
    one_by_one(14.6, 0.6, 0.8, [slide(o, x=-0.9) for o in k["uppers"]])
    one_by_one(16.6, 1.0, 0.9, [slide(o, x=-0.9) for o in k["hood"]])
    one_by_one(18.8, 0, 1.4, [slide(o, y=-1.6) for o in k["fridge"]])
    yield from play(moves, Camera([
        (0.0, HOME), (3.4, KITCHEN_ABOVE), (8.4, orbit(700, MIDDLE, 80, 118, 38, 6.0, 52)),
        (12.6, KITCHEN_CORNER), (18.2, eye(390, 280, 125, 6, 163, 43)), (23.0, KITCHEN_WHOLE), (26.0, KITCHEN_WHOLE)]))


def build_cover():
    """The closed cover goes over the outdoor unit on the terrace. About 8 seconds."""
    unit, cover = make(furnished=False)["cooling"][-2:]
    dress_window()
    yield from play([(1.0, 0.8, drop(unit, 0.6)), (2.6, 1.6, slide(cover, y=1.0))], Camera([
        (0.0, eye(-90, 420, -3, 0, 160, 45)), (4.6, COVER_VIEW), (8.0, eye(-80, 230, -8, -6, 165, 52))]))


GLASS_PLACE = glass_wall.PLACE["opening"]
GLASS_MIDDLE = (GLASS_PLACE[1] + GLASS_PLACE[3]) / 2
GLASS_ABOVE = orbit(GLASS_PLACE[0], GLASS_MIDDLE, 90, 62, 38, 6.4, 50)
GLASS_DESKS = eye(105, 480, 76, 2, 150, 44)                   # from the desks, the kitchen behind the glass
GLASS_DOOR = eye(150, 440, 67, 5, 155, 42)                    # closer, towards the door
GLASS_KITCHEN = eye(735, 285, 264, 3, 155, 40)                # from the kitchen, the terrace behind the glass


def build_glass_wall():
    """The glass wall is put together, then the door opens and closes. About 26 seconds."""
    g = make(signed=False)["glass wall"]
    dress_window()
    frame, bars = g["frame"]

    def door(k):                                               # open, wait, closed again; 9 seconds
        t = k * 9.0
        glass_wall.slide_door(g["door"], soft(min(t / 2.2, 1)) - soft(min(max(t - 6.8, 0) / 2.2, 1)))
    moves = [(12.6, 9.0, door), (3.2, 1.2, rise(frame)), (4.6, 1.0, rise(bars))]
    moves += [(6.0 + i * 0.7, 0.9, drop(o, 1.2)) for i, o in enumerate(g["panes"])]
    moves += [(8.2, 1.2, slide(o, x=-1.0)) for o in g["door"]]
    yield from play(moves, Camera([
        (0.0, HOME), (3.2, GLASS_ABOVE), (7.6, orbit(GLASS_PLACE[0], GLASS_MIDDLE, 90, 70, 32, 5.8, 50)),
        (11.4, GLASS_DESKS), (15.2, GLASS_DOOR), (18.6, GLASS_DOOR), (23.0, GLASS_DESKS), (26.0, GLASS_DESKS)]))


SIGN_ENDS = SIGNS[0]["place"][0], SIGNS[-1]["place"][1]
SIGNS_MIDDLE = sum(SIGN_ENDS) / 2
SIGNS_FRONT = eye(SIGNS_MIDDLE - 25, L["y_big"] + 12, 180, 0, 172, 58)         # straight on, with the air conditioner
SIGNS_SIDE = eye(SIGN_ENDS[1] + 53, L["south"] - 68, 246, 0, SIGN_TOP - 55, 30)      # along the wall, the terrace behind


def build_signs():
    """Thilo first, then Digital Cube. Every piece comes out of the room to the wall. About 28 seconds."""
    made = make()["signs"]
    dress_window()
    moves, t = [], 4.0
    for name, gap in (("Thilo", 0.11), ("Digital Cube", 0.32)):
        for kind, wait in (("mark", gap), ("letters", 0.25)):
            for ob in made[name][kind]:
                moves.append((t, 0.7, slide(ob, y=-0.9)))
                t += wait
            t += 0.5
    yield from play(moves, Camera([
        (0.0, HOME), (3.8, SIGNS_FRONT), (18.5, SIGNS_FRONT), (23.5, SIGNS_SIDE), (28.0, SIGNS_SIDE)]))


# ---- everything into the rooms ------------------------------------------------------------------
ROOM_VIEWS = {                                                # what orbit() takes: a point, turn, down, away, lens
    "big office": (241, 410, 60, 10, 74, 8.0, 50), "kitchen": (622, 420, 60, 14, 72, 7.2, 50),
    "small office": (239, 104, 60, 10, 72, 6.8, 50), "office for three": (1342, 142, 60, 10, 74, 6.8, 50),
    "meeting room": (1342, 450, 60, 10, 75, 7.0, 50), "plants": (MID[0], MID[1], 40, 4, 74, 15.0, 50)}
PACE = {"big office": (0.42, 6.4), "kitchen": (0.40, 4.0), "small office": (0.5, 4.4), "office for three": (0.42, 5.2),
        "meeting room": (0.34, 7.2), "plants": (0.6, 5.0)}     # seconds between two pieces, seconds for the room


def arrive(piece):
    """Chairs come in level to their table, things on the wall come to the wall, all others come from above."""
    if "chair" in piece.place.piece or "stool" in piece.place.piece:
        dx, dy = AHEAD[piece.place.faces]
        return slide(piece.holder, x=-dx * 0.7, y=-dy * 0.7)
    if piece.place.piece in rooms.ON_WALL:
        dx, dy = AHEAD[piece.place.faces]
        return slide(piece.holder, x=dx * 0.8, y=dy * 0.8)
    return drop(piece.holder, 1.2)


def build_rooms():
    """Everything moves in, room by room. About 37 seconds."""
    p = make(filled=True)
    pieces = p["rooms"]
    for body, _, _ in p["lamps"]:                             # from above they would cover the tables; their light stays
        body.scale = (0, 0, 0)
    dress_window()
    moves, keys, t = [], [(0.0, HOME)], 2.4
    for room, (gap, seconds) in PACE.items():
        view = ROOM_VIEWS[room]
        here = [q for q in pieces if q.place.room == room]
        moves += [(t + i * gap, 0.8, arrive(q)) for i, q in enumerate(here)]
        keys += [(t, orbit(*view)), (t + seconds - 1.6, orbit(view[0], view[1], view[2], view[3] - 8, view[4], view[5], view[6]))]
        t += seconds
    yield from play(moves, Camera(keys + [(t + 0.8, HOME), (t + 2.6, HOME)]))


# ---- the TV wall and the whiteboards ------------------------------------------------------------
TV_VIEW = eye(1552, 452, 262, 1, 150, 60)                     # from the window; before and after are seen from here
BOARD_VIEWS = {"meeting room": eye(1235, 590, 21, 11, 208, 40), "office for three": eye(1232, 268, 28, 9, 195, 40)}


def build_tv_wall():
    """The wall as it was, then the slats behind the TV, seen from one place; then both boards. About 34 seconds."""
    p = make(filled=True)
    dress_window()
    pieces = p["rooms"]
    old = p["skirting"][2]
    old.hide_viewport = old.hide_render = False
    tv = next(q.holder for q in pieces if q.place.piece == "tv")
    end = tv.location.x

    def tv_moves(k):                                          # on the bare wall, out into the room, back onto the slats
        t = k * 11.4
        out = soft(min(t / 1.2, 1)) - soft(min(max(t - 10.0, 0) / 1.4, 1))
        tv.location.x = end - SLATS["depth"] / 100 * (1 - soft(min(t / 1.2, 1))) + 0.6 * out

    def old_goes(k):
        old.scale = (1, 1, 1 - soft(k)) if k < 1 else (0, 0, 0)
    moves = [(3.0, 11.4, tv_moves), (3.6, 0.7, old_goes)]
    moves += [(4.2, 0.8, rise(ob)) for ob in p["slats"]["back"]]
    moves += [(4.6 + i * 0.16, 0.7, rise(ob)) for i, ob in enumerate(p["slats"]["slats"])]
    for room, t in (("meeting room", 20.6), ("office for three", 29.0)):
        moves.append((t, 1.1, arrive(next(q for q in pieces if q.place.piece == "whiteboard" and q.place.room == room))))
    turned = lambda v, a: (*v[:3], v[3] + a, *v[4:])
    yield from play(moves, Camera([
        (0.0, turned(TV_VIEW, -360)), (17.4, turned(TV_VIEW, -360)),
        (20.6, BOARD_VIEWS["meeting room"]), (24.8, BOARD_VIEWS["meeting room"]),
        (26.9, orbit(1342, 290, 60, 24, 66, 9.0, 46)),
        (29.2, BOARD_VIEWS["office for three"]), (34.0, BOARD_VIEWS["office for three"])]))


# ---- the pictures ---------------------------------------------------------------------------------
PICTURE_VIEWS = {
    "big office": eye(pictures.PLACES["big office 2"][0], L["south"] - 30, 0, 2, 180, 50),
    "hallway": eye(880, 262, 64, 5, 158, 38),
    "office for three": eye(1345, 160, -77, 2, 165, 50),
    "small office": eye(372, 200, -8, 2, 160, 50),
    "small office door": eye(pictures.PLACES["small office"][0], 420, 0, 0, 160, 60)}


def build_pictures():
    """One after another, wall by wall: each one comes out of the room to its wall. About 35 seconds."""
    made = make(filled=True)["pictures"]
    dress_window()
    over = lambda x, y: orbit(x, y, 60, 0, 66, 9.0, 46)               # between two rooms the camera goes over the walls
    keys, moves = [(0.0, HOME)], []
    for room, t, stay, way in (("big office", 3.6, 6.4, over(560, 300)), ("hallway", 14.2, 3.8, over(1180, 230)),
                               ("office for three", 22.2, 3.4, over(780, 200)), ("small office", 30.2, 4.8, None)):
        keys += [(t, PICTURE_VIEWS[room]), (t + stay, PICTURE_VIEWS[room])]
        if way:
            keys.append((t + stay + 2.2, way))
        for i, name in enumerate(q for q in made if q.startswith(room)):
            dx, dy = AHEAD[pictures.PLACES[name][3]]
            moves += [(t + 0.4 + i * 1.3, 1.1, slide(ob, x=dx * 0.6, y=dy * 0.6)) for ob in made[name]]
    yield from play(moves, Camera(keys))


# ---- the server room -------------------------------------------------------------------------------
SERVER_ABOVE = orbit(556, 112, 60, 0, 73, 4.6, 50)            # steep, so that the south wall does not hide the rack
SERVER_HALL = eye(735, 178, -84, 9, 160, 40)                  # through the open door: its leaf hides the rack
SERVER_ROOM = eye(551, 203, 1, 19, 152, 27)                   # just inside, with the door closed again
SERVER_VENT = eye(551, 203, 1, -14, 152, 27)                  # the same place, looking up to the vent


def server_door(p):
    """A function that opens the door of the server room: 0 is closed, 1 is wide open."""
    ob, closed, _ = next(q for q in p["doors"] if q[0].name.startswith("leaf WC"))
    return lambda k: setattr(ob.rotation_euler, "z", closed + (ob["wide open"] - closed) * k)


def leave(ob):
    """The way out: up, faster and faster."""
    come = drop(ob, 2.2)
    return lambda k: come(1 - k)


def build_server_room():
    """The old things go, then floor, rack and cooling unit; the door opens, and we step in. About 38 seconds."""
    p = make(filled=True)
    old, s, door = flat.wc(p["materials"]), p["server room"], server_door(p)
    dress_window()
    lamp = min(p["lamps"], key=lambda q: (q[0].location - Vector(P(560, 125, 255))).length)[0]      # it would hide the room from above
    moves = [(3.8 + i * 0.7, 0.9, leave(ob)) for i, ob in enumerate(old)]
    moves += [(5.8, 1.8, s["floor"].show)]
    moves += [(7.8, 0.6, slide(ob, y=0.4)) for ob in s["vent"]]
    moves += [(8.6, 0.9, drop(ob, 1.8)) for ob in s["rack"]]
    for i, group in enumerate(s["devices"]):
        moves += [(9.8 + i * 0.45, 0.7, slide(ob, y=0.7)) for ob in group]
    moves += [(14.6, 0.7, drop(ob, 1.0)) for ob in s["fan"]] + [(15.2, 0.7, slide(ob, y=0.5)) for ob in s["pipe"]]
    moves += [(15.9, 0.9, rise(s["hoses"][0])), (16.6, 1.0, slide(s["unit"][0], y=0.9)), (17.6, 0.9, rise(s["hoses"][1]))]

    def swing(k):                                              # open from 19.2, closed again behind us at 31.4
        t = k * 12.2
        door(soft(min(t / 2.4, 1)) - soft(min(max(t - 10.0, 0) / 2.2, 1)))
    moves += [(19.2, 12.2, swing), (22.4, 0.5, grow(lamp))]
    yield from play(moves, Camera([
        (0.0, HOME), (3.4, SERVER_ABOVE), (22.2, SERVER_ABOVE), (25.4, SERVER_HALL), (26.6, SERVER_HALL),
        (27.6, eye(640, 166, -80, 10, 158, 34)), (29.0, eye(560, 194, -20, 16, 154, 28)), (30.2, SERVER_ROOM), (33.6, SERVER_ROOM), (35.4, SERVER_VENT), (38.0, SERVER_VENT)]))


# ---- the grille and the carpet ----------------------------------------------------------------------
GRILLE_VIEW = eye(752, 196, -98, 24, 118, 46)                 # the door of the server room from the hallway
CARPET_VIEW = eye(466, 272, 236, 18, 176, 27)                 # the large office from its glass door; before and after are seen from here
CARPET_NEAR = eye(415, 262, 100, 48, 95, 40)                  # the strip under the glass door, with the oak behind it


def build_carpet():
    """The grille goes into the door; then the large office with the oak, and from the same place with the carpet. About 32 seconds."""
    p = make(filled=True)
    dress_window()
    inner = p["grille"][1]
    turned = lambda v, a: (*v[:3], v[3] + a, *v[4:])
    gate = p["glass wall"]["door"]
    moves = [(3.8, 1.2, slide(p["grille"][0], y=-0.5)), (4.6, 0.3, grow(inner))]
    moves += [(6.4, 1.4, lambda k: glass_wall.slide_door(gate, soft(k)))]          # we go through it, and it stays open
    first = 15.6                                               # until then five seconds with the oak
    moves += [(first + i * 0.5, 5.0, lambda k, s=s: s.show(k * 0.45)) for i, s in enumerate(p["carpet"]["sheets"].values())]
    moves += [(first + 4.6, 0.5, rise(ob)) for ob in p["carpet"]["strips"]]
    for q in p["rooms"]:                                       # what stands on the carpet goes up by its thickness when it comes
        lift = carpet.under(q.place.x, q.place.y) / 100 if q.place.piece not in rooms.ON_WALL else 0
        if lift:
            moves.append((first, 5.0, lambda k, ob=q.holder, z=q.holder.location.z, up=lift: setattr(ob.location, "z", z - up * (1 - k))))
    yield from play(moves, Camera([
        (0.0, HOME), (3.4, turned(GRILLE_VIEW, 0)), (6.2, turned(GRILLE_VIEW, 0)), (8.2, eye(640, 262, -108, 10, 165, 32)),
        (10.4, turned(CARPET_VIEW, -360)), (24.0, turned(CARPET_VIEW, -360)),
        (27.0, turned(CARPET_NEAR, -360)), (29.2, turned(CARPET_NEAR, -360)), (32.0, turned(CARPET_VIEW, -360))]))


ABOVE = orbit(MID[0] - 5, MID[1], 0, 0, 83, 17.4, 62)         # everything, almost straight from above
ABOVE_WEST = orbit(400, 300, 30, -10, 62, 10.5, 50)
ABOVE_EAST = orbit(1240, 304, 30, 10, 62, 9.6, 50)


def all_doors(p):
    """For every door a function that opens it: 0 is closed, 1 is wide open."""
    def turning(ob, closed, wide):
        return lambda k: setattr(ob.rotation_euler, "z", closed + (wide - closed) * k)

    def sliding(ob):
        start = ob.location.y
        return lambda k: setattr(ob.location, "y", start + ob["slides"] * k)
    out = [[turning(ob, closed, ob["wide open"])] for ob, closed, _ in p["doors"]]
    leaves = [[ob for ob in pair if ob] for pair in p["windows"]]
    out += [[turning(ob, 0.0, ob["wide open"]) for ob in pair] for pair in leaves if "wide open" in pair[0]]
    out += [[sliding(ob) for ob in pair] for pair in leaves if "slides" in pair[0]]
    return out + [[lambda k: glass_wall.slide_door(p["glass wall"]["door"], k)]]


def above():
    """The finished flat on plain grey, still with whole walls, all doors closed. Gives back its parts and the upper halves."""
    p = make(filled=True)
    section.ground(bpy.data.scenes[0].world, p)
    for ob in p["ceilings"]:
        bpy.data.objects.remove(ob)
    for body, lamp, _ in p["lamps"]:                           # they hang on the ceiling
        for ob in (body, lamp):
            bpy.data.objects.remove(ob)
    for door in all_doors(p):
        for go in door:
            go(0.0)
    return p, section.split(p)


def build_above():
    """The walls sink to the cut, then all doors open and close again. About 34 seconds."""
    p, uppers = above()
    dress_window()
    doors = all_doors(p)
    moves = [(2.0, 3.0, section.sink(uppers))]
    for i, door in enumerate(doors):
        start, stay = 10.5 + i * 0.45, 9.0

        def swing(k, door=door, long=stay + 2.8):
            t = k * long
            for go in door:
                go(soft(min(t / 1.4, 1)) - soft(min(max(t - stay - 1.4, 0) / 1.4, 1)))
        moves.append((start, stay + 2.8, swing))
    yield from play(moves, Camera([
        (0.0, HOME), (5.4, ABOVE), (8.6, ABOVE), (11.6, ABOVE_WEST), (15.6, ABOVE_WEST), (18.8, ABOVE_EAST), (24.0, ABOVE_EAST),
        (28.0, ABOVE), (34.0, ABOVE)]))
