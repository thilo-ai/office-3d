"""The pictures for the PDF, without a window: every wall from the front, all pieces side by side, and every room.

/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P office/stills.py -- FOLDER walls catalogue rooms
--small makes quick ones for looking. Instead of "rooms": "room:NAME". What is already there is not made again.
"""
import argparse
import json
import math
import os
import sys
import time

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from office import catalogue, film, glass_wall, rooms, show                             # noqa: E402
from office.mesh import P                                                               # noqa: E402
from office.preview import camera                                                       # noqa: E402
from office.sizes import AHEAD, CEILING                                                 # noqa: E402
from office.views import CATALOGUE, PAGE, ROOMS                                         # noqa: E402
from office.walls import WALLS                                                          # noqa: E402

WALL_LIGHT = -0.05                   # a little darker than the rooms, so that white things show on a white wall
DARK_ROOM = 1.2                      # the server room has one small lamp
DOTS = 300 / 2.54 / 25               # pixels for one cm of a wall, printed 1:25 with 300 dots an inch


def options():
    p = argparse.ArgumentParser()
    p.add_argument("folder")
    p.add_argument("what", nargs="+")
    p.add_argument("--small", action="store_true")
    return p.parse_args(sys.argv[sys.argv.index("--") + 1:])


def take(folder, name, wide, high, small):
    """One picture. It is written under another name first, so what is there is always finished."""
    r = bpy.context.scene.render
    k = 0.25 if small else 1
    r.resolution_x, r.resolution_y = round(wide * k), round(high * k)
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 94
    r.filepath = os.path.join(folder, "unfinished.jpg")
    begin = time.time()
    bpy.ops.render.render(write_still=True)
    os.replace(r.filepath, os.path.join(folder, name + ".jpg"))
    print(f"picture {name}: {time.time() - begin:.1f} s", flush=True)


def ready(o, light):
    cam, data = camera()
    film.cycles(bpy.context.scene, 32 if o.small else 128)
    bpy.context.scene.view_settings.exposure = light
    return cam, data


def look(cam, data, view):
    x, y, z, turn, down, data.lens = view
    cam.location = (x, y, z)
    cam.rotation_euler = show.direction(turn, down).to_track_quat("-Z", "Y").to_euler()


def file(name):
    return name.lower().replace(":", "").replace(",", "").replace(" ", "-")


def missing(o, name):
    return not os.path.exists(os.path.join(o.folder, file(name) + ".jpg"))


def flat(o, want_walls, want_rooms):
    p = show.make(filled=True)
    cam, data = ready(o, film.LIGHT)
    doors = {ob.name[5:].split(".")[0]: [] for ob, _, _ in p["doors"]}
    for ob, closed, opened in p["doors"]:
        doors[ob.name[5:].split(".")[0]].append((ob, closed, opened))
    lamps = [body for body, _, _ in p["lamps"]]

    for name, view, glass, light, special in want_rooms:
        bpy.context.scene.view_settings.exposure = light
        for door, leaves in doors.items():
            for ob, closed, opened in leaves:
                ob.rotation_euler.z = (closed, ob["wide open"])[special[door]] if door in special else opened
        glass_wall.slide_door(p["glass wall"]["door"], glass)
        look(cam, data, view)
        take(o.folder, file(name), *PAGE, o.small)

    if want_walls:
        for leaves in doors.values():
            for ob, closed, _ in leaves:
                ob.rotation_euler.z = closed
        glass_wall.slide_door(p["glass wall"]["door"], 0)
        for body in lamps:                                          # they hang before the walls; their light stays
            body.hide_render = True
        data.type, data.sensor_fit = "ORTHO", "HORIZONTAL"
    for w in want_walls:
        dx, dy = AHEAD[w.looks]
        level = lambda x, y: (x if dy else y)
        for q in p["rooms"]:
            away = (w.at - (q.place.y if dy else q.place.x)) * (dx + dy)
            here = away <= w.reach and w.span[0] <= level(q.place.x, q.place.y) <= w.span[1]
            for ob in (r for part in q.parts for r in rooms.family(part)):
                ob.hide_render = not here
        mid = sum(w.span) / 2
        x, y = (mid, w.at - dy * w.cut) if dy else (w.at - dx * w.cut, mid)
        bpy.context.scene.view_settings.exposure = DARK_ROOM if w.name.startswith("Server") else WALL_LIGHT
        cam.location = P(x, y, CEILING / 2)
        cam.rotation_euler = Vector(P(dx, dy, 0)).to_track_quat("-Z", "Y").to_euler()
        wide = w.span[1] - w.span[0]
        data.ortho_scale, data.clip_start = wide / 100, 0.001
        take(o.folder, file("wall " + w.name), wide * DOTS, CEILING * DOTS, o.small)


def pieces(o):
    """All pieces on the empty floor. Where the words go is written beside the picture, in parts of its width and height."""
    m = catalogue.begin()
    stands = {}
    for key, (x, y) in catalogue.places().items():
        row = next(k for k, (_, _, r) in enumerate(catalogue.ROWS) if key in dict(r))
        s = stands[key] = catalogue.stand(m, key, x, y + CATALOGUE["rows"][row])
        for ob in s.labels:                                          # the words are real text on the page
            ob.hide_render = True
    cam, data = ready(o, CATALOGUE["light"])
    look(cam, data, show.orbit(*CATALOGUE["view"]))
    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = CATALOGUE["size"]
    bpy.context.view_layer.update()
    spots = {}
    for key, s in stands.items():
        at = s.holder.matrix_world.translation + Vector(P(0, s.front + 6, 0))
        u, v, _ = world_to_camera_view(scene, cam, at)
        q = catalogue.PIECES[key]
        spots[key] = dict(at=(round(u, 4), round(1 - v, 4)), name=q.name, size=q.size, count=q.count)
    with open(os.path.join(o.folder, "catalogue.json"), "w") as f:
        json.dump(spots, f, indent=1)
    take(o.folder, "catalogue", *CATALOGUE["size"], o.small)


def main():
    o = options()
    os.makedirs(o.folder, exist_ok=True)
    asked = [q[5:] for q in o.what if q.startswith("room:")]
    want_walls = [w for w in WALLS if "walls" in o.what and missing(o, "wall " + w.name)]
    want_rooms = [r for r in ROOMS if ("rooms" in o.what or r[0] in asked) and missing(o, r[0])]
    if "catalogue" in o.what and missing(o, "catalogue"):
        pieces(o)
    if want_walls or want_rooms:
        flat(o, want_walls, want_rooms)


if __name__ == "__main__":
    main()
