"""The walk through the finished office as big pictures, without a window. Cycles, on the graphics chip.

/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P office/film.py -- FOLDER [--only 0,480,570-629] [--size 2560x1440] [--samples 64]

One picture after another goes into FOLDER as 00000.png, 00001.png and so on. A picture is written under another name
first, so what is there is always finished: started again, it goes on after the last one. How long each picture took
goes into FOLDER/pictures.csv, where the meter reads it. The whole walk is started with tools/guard.py, which waits when
the computer gets too hot; those waits are in a column of their own and not in the time of the picture.
"""
import argparse
import csv
import os
import sys
import time

import bpy

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from office import glass_wall, show, tour                                               # noqa: E402
from office.preview import camera                                                       # noqa: E402

LIGHT = 0.3                          # exposure of the picture; Cycles counts every bounce of the light itself


def options():
    p = argparse.ArgumentParser()
    p.add_argument("folder")
    p.add_argument("--only", help="numbers of pictures, as 0,480 or 570-629; without it: all of them")
    p.add_argument("--size", default="2560x1440")
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--light", type=float, default=LIGHT)
    return p.parse_args(sys.argv[sys.argv.index("--") + 1:])


def cycles(scene, samples):
    """Cycles on the graphics chip alone, so that the processor stays free."""
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "METAL"
    if not any(d.use for d in prefs.devices):
        sys.exit("No graphics chip found for Cycles.")
    scene.render.engine = "CYCLES"
    c = scene.cycles
    c.device = "GPU"
    c.samples = samples
    c.use_adaptive_sampling, c.adaptive_threshold = True, 0.02
    c.use_denoising, c.denoiser, c.denoising_use_gpu = True, "OPENIMAGEDENOISE", True
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces = 8, 5, 4, 12
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 4.0
    c.seed = 1
    scene.render.use_persistent_data = True                    # the model stays on the chip between two pictures


def waited(folder):
    """How many seconds the guard has let us wait so far."""
    try:
        with open(os.path.join(folder, "waited")) as f:
            return float(f.read())
    except (OSError, ValueError):
        return 0.0


def main():
    o = options()
    os.makedirs(o.folder, exist_ok=True)
    parts = show.make(filled=True)
    scene = bpy.context.scene
    cam, data = camera()
    cycles(scene, o.samples)
    scene.view_settings.exposure = o.light
    scene.render.resolution_x, scene.render.resolution_y = map(int, o.size.split("x"))
    scene.render.image_settings.file_format = "PNG"
    guard = os.environ.get("WALK_GUARD")
    diary = os.path.join(o.folder, "pictures.csv")
    if not os.path.exists(diary):
        with open(diary, "w") as f:
            f.write("finished,picture,seconds,waited\n")
    for n in tour.numbers(o.only):
        if guard and os.getppid() != int(guard):
            sys.exit("The guard is gone. Nobody reads the temperatures, so I stop.")
        path = os.path.join(o.folder, f"{n:05d}.png")
        if tour.finished(o.folder, n):
            continue
        t = n / tour.FPS
        x, y, z, turn, down, data.lens = show.tour_view(t)
        cam.location = (x, y, z)
        cam.rotation_euler = show.direction(turn, down).to_track_quat("-Z", "Y").to_euler()
        glass_wall.slide_door(parts["glass wall"]["door"], tour.glass_door(t))
        scene.render.filepath = os.path.join(o.folder, "unfinished.png")
        begin, before = time.time(), waited(o.folder)
        bpy.ops.render.render(write_still=True)
        os.replace(scene.render.filepath, path)
        rest = waited(o.folder) - before
        took = time.time() - begin - rest
        with open(diary, "a", newline="") as f:
            csv.writer(f).writerow([time.strftime("%Y-%m-%dT%H:%M:%S"), n, f"{took:.1f}", f"{rest:.1f}"])
        print(f"picture {n}: {took:.1f} s, waited {rest:.0f} s", flush=True)


if __name__ == "__main__":
    main()
