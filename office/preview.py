"""Small pictures without a window, to check what people see.

/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P office/preview.py -- FOLDER [name ...]
A name is a view from VIEWS, or walk:SECONDS for one moment of the walk.
"""
import os
import sys
import time

import bpy

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from office import show                                                        # noqa: E402

VIEWS = {
    "above": show.HOME, "street": show.STREET_VIEW, "wing": show.WING_VIEW,
    "wet": show.orbit(1000, 304, 30, 4, 62, 11.5, 50),
    "terrace": show.eye(-60, 560, -20, 6), "terrace view": show.eye(-120, 200, -90, 4),
}


def main(folder, names):
    show.make()
    scene = bpy.context.scene
    data = bpy.data.cameras.new("preview")
    cam = bpy.data.objects.new("preview", data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    data.sensor_width, data.clip_start, data.clip_end = 72, 0.05, 4000        # the same view as in the window
    scene.render.resolution_x, scene.render.resolution_y = 1280, 764
    walk = show.walk_camera()
    for name in names or VIEWS:
        view = walk.at(float(name.split(":")[1])) if name.startswith("walk:") else VIEWS[name]
        x, y, z, turn, down, data.lens = view
        cam.location = (x, y, z)
        cam.rotation_euler = show.direction(turn, down).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(folder, name.replace(":", "-").replace(" ", "-") + ".png")
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print("picture", name, round(time.time() - t, 1), "s")


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    main(args[0], args[1:])
