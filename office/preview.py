"""Small pictures without a window, to check what people see.

/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P office/preview.py -- FOLDER [name ...]
A name is a view from VIEWS, walk:SECONDS for one moment of the walk through the empty flat, or tour:SECONDS for
the walk through the finished office. For the furniture on the empty floor:
cut, cut open, cut west, cut east open: from above, with cut walls.
catalogue for all pieces side by side, or piece:NAME for one of them alone, piece:NAME:2 for its second view.
"""
import os
import sys
import time

import bpy

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from office import catalogue, glass_wall, section, show, tour                                                        # noqa: E402

VIEWS = {
    "above": show.HOME, "street": show.STREET_VIEW, "wing": show.WING_VIEW,
    "wet": show.orbit(1000, 304, 30, 4, 62, 11.5, 50),
    "kitchen": show.KITCHEN_CORNER, "kitchen above": show.KITCHEN_ABOVE, "kitchen front": show.KITCHEN_FRONT,
    "kitchen whole": show.KITCHEN_WHOLE,
    "glass closed": show.GLASS_DESKS, "glass open": show.GLASS_DESKS,
    "glass door closed": show.GLASS_DOOR, "glass door open": show.GLASS_DOOR,
    "glass kitchen closed": show.GLASS_KITCHEN, "glass kitchen open": show.GLASS_KITCHEN, "glass above": show.GLASS_ABOVE,
    "signs front": show.SIGNS_FRONT, "signs side": show.SIGNS_SIDE,
    **{room: show.orbit(*view) for room, view in show.ROOM_VIEWS.items()},
    "tv wall": show.TV_VIEW, **{"board " + room: view for room, view in show.BOARD_VIEWS.items()},
    **{"picture " + room: view for room, view in show.PICTURE_VIEWS.items()},
    "server room above": show.SERVER_ABOVE, "server room above open": show.SERVER_ABOVE,
    "server room hall open": show.SERVER_HALL, "server room": show.SERVER_ROOM, "server room vent": show.SERVER_VENT,
    "carpet": show.CARPET_VIEW, "carpet oak": show.CARPET_VIEW, "carpet near open": show.CARPET_NEAR, "grille": show.GRILLE_VIEW,
    "cover": show.COVER_VIEW, "terrace": show.eye(-60, 560, -20, 6), "terrace view": show.eye(-120, 200, -90, 4),
}

# Without perspective, for comparing with a drawing: a view, and how many metres the picture is wide
_x0, _y0, _x1, _ = show.FRIDGE_BOX
FLAT_VIEWS = {
    "block flat": (show.eye(690, show.MIDDLE, 90, 0, 128), 4.5),
    "fridge flat": (show.eye((_x0 + _x1) / 2, _y0 - 30, 180, 0, 128), 4.5),
}


def camera():
    """A camera with the same view as the window."""
    scene = bpy.context.scene
    data = bpy.data.cameras.new("preview")
    cam = bpy.data.objects.new("preview", data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    data.sensor_width, data.clip_start, data.clip_end = 72, 0.05, 4000        # the same view as in the window
    scene.render.resolution_x, scene.render.resolution_y = 1280, 764
    return cam, data


def picture(cam, view, folder, name):
    x, y, z, turn, down, cam.data.lens = view
    cam.location = (x, y, z)
    cam.rotation_euler = show.direction(turn, down).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.render.filepath = os.path.join(folder, name.replace(":", "-").replace(" ", "-") + ".png")
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print("picture", name, round(time.time() - t, 1), "s")


def furniture(folder, names):
    for name in names:
        if name == "catalogue":
            catalogue.make()
            picture(camera()[0], show.orbit(*catalogue.WHOLE), folder, name)
            continue
        _, key, *which = name.split(":")
        catalogue.stand(catalogue.begin(), key)
        cam = camera()[0]
        for k, view in enumerate(catalogue.VIEWS[key]):
            if not which or int(which[0]) == k + 1:
                picture(cam, show.orbit(*view), folder, f"{key} {k + 1}")


def flat(folder, names):
    parts = show.make(filled=True)
    cam, data = camera()
    walk = show.walk_camera()
    for name in names or VIEWS:
        data.type = "ORTHO" if name in FLAT_VIEWS else "PERSP"
        if name in FLAT_VIEWS:
            view, data.ortho_scale = FLAT_VIEWS[name]
        elif name.startswith("tour:"):
            view = show.tour_view(float(name.split(":")[1]))
        else:
            view = walk.at(float(name.split(":")[1])) if name.startswith("walk:") else VIEWS[name]
        slid = tour.glass_door(float(name.split(":")[1])) if name.startswith("tour:") else name.endswith(" open")
        glass_wall.slide_door(parts["glass wall"]["door"], slid)
        show.server_door(parts)(1 if name.endswith(" open") else 0)
        lamps = [body for body, _, _ in parts["lamps"]]
        for body in lamps:                                    # from above it would hide the small room
            body.hide_render = name.startswith("server room above")
        for sheet in parts["carpet"]["sheets"].values():        # "oak": as it was before the carpet
            sheet.object.hide_render = name.endswith(" oak")
        for ob in parts["carpet"]["strips"]:
            ob.hide_render = name.endswith(" oak")
        picture(cam, view, folder, name)


def cut(folder, names):
    """The view from above with cut walls: cut, cut west, cut east; with open doors: cut open."""
    parts, uppers = show.above()
    section.sink(uppers)(1)
    cam, _ = camera()
    for name in names:
        for door in show.all_doors(parts):
            for go in door:
                go(1.0 if name.endswith(" open") else 0.0)
        view = show.ABOVE_WEST if "west" in name else show.ABOVE_EAST if "east" in name else show.ABOVE
        picture(cam, view, folder, name)


def main(folder, names):
    pieces = [q for q in names if q == "catalogue" or q.startswith("piece:")]
    if pieces:
        furniture(folder, pieces)
    cuts = [q for q in names if q.startswith("cut")]
    rest = [q for q in names if q not in pieces + cuts]
    if rest or not names:
        flat(folder, rest)
    if cuts:
        cut(folder, cuts)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    main(args[0], args[1:])
