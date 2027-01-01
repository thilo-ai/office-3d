"""Puts together what the page loads from /media/: the walk, the pictures and the PDF, and the list of them, media.json.

python3 tools/media.py OUT --walk FRAMES --pictures FOLDER --pdf FILE

OUT is the folder that is copied to the server. It stays outside this repository. art.glb and pieces/ in it come from
office/web.py. Everything can be left out: then the old entry stays. Without a walk the page shows none. The walk comes
in two files: a copy under 40 MB to play, and a large one to download. Needs ffmpeg.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from office import pdf, tour                                                         # noqa: E402

LIMIT = 40_000_000                   # bytes: the walk that the page plays stays under it
AIM = 0.92                           # of the limit
SMALL = 1440                         # pixels: how wide the pictures in the page are
SHAPE = (3400, 2125)                 # of the pictures of the rooms, as in office/views.py


def run(*words):
    subprocess.run([str(q) for q in words], check=True, stdout=subprocess.DEVNULL)


def frames(folder):
    """The pictures of the walk, all of them, or an error that says how many are missing."""
    there = sorted(q for q in Path(folder).iterdir() if re.fullmatch(r"\d{5}\.(png|jpg)", q.name))
    if [int(q.stem) for q in there] != list(range(tour.FRAMES)):
        raise SystemExit(f"{folder}: {len(there)} of {tour.FRAMES} pictures of the walk are there")
    return there


def film(some, out, wide, *quality):
    """Pictures to a film without sound that plays while it loads."""
    pattern = some[0].parent / ("%05d" + some[0].suffix)
    unfinished = out.with_name("unfinished-" + out.name)
    run("ffmpeg", "-v", "error", "-y", "-framerate", tour.FPS, "-i", pattern, "-vf", f"scale={wide}:-2:flags=lanczos,format=yuv420p", "-an",
        "-c:v", "libx264", "-preset", "slow", *quality, "-movflags", "+faststart", unfinished)
    os.replace(unfinished, out)


def walk(folder, out):
    some = frames(folder)
    rate = int(LIMIT * AIM * 8 / tour.SECONDS)
    film(some, out / "walk.mp4", 1920, "-crf", 20, "-maxrate", rate, "-bufsize", rate)
    if size(out / "walk.mp4") >= LIMIT:
        raise SystemExit("walk.mp4 is not under 40 MB")
    run("ffmpeg", "-v", "error", "-y", "-i", some[0], "-vf", f"scale={SMALL}:-2", "-q:v", 3, out / "walk.jpg")
    entry = dict(file="walk.mp4", poster="walk.jpg", seconds=tour.SECONDS, bytes=size(out / "walk.mp4"))
    film(some, out / "walk-large.mp4", 2560, "-crf", 17)
    entry["full"] = dict(file="walk-large.mp4", bytes=size(out / "walk-large.mp4"))
    return entry


def pictures(folder, out):
    """Every room: the big picture to download and a small one for the page."""
    (out / "pictures").mkdir(exist_ok=True)
    made = []
    for name in pdf.room_names():
        file = re.sub("[:,]", "", name.lower()).replace(" ", "-")
        big = Path(folder) / f"{file}.jpg"
        if not big.exists():
            print("not there yet:", name)
            continue
        shutil.copyfile(big, out / "pictures" / big.name)
        small = out / "pictures" / f"{file}-small.jpg"
        run("ffmpeg", "-v", "error", "-y", "-i", big, "-vf", f"scale={SMALL}:-2:flags=lanczos", "-q:v", 3, small)
        wide, high = SHAPE
        made.append(dict(name=name, file=f"pictures/{big.name}", small=f"pictures/{small.name}", bytes=size(big), width=wide, height=high))
    return made


def paper(file, out):
    """The PDF, and how many pages it has."""
    shutil.copyfile(file, out / "office.pdf")
    pages = len(re.findall(rb"/Type\s*/Page\b", Path(file).read_bytes()))
    return dict(file="office.pdf", bytes=size(file), pages=pages)


def size(file):
    return Path(file).stat().st_size


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("out", type=Path)
    p.add_argument("--walk")
    p.add_argument("--pictures")
    p.add_argument("--pdf")
    o = p.parse_args()
    if o.out.resolve().is_relative_to(ROOT):
        raise SystemExit("This folder is in the repository. The pictures, the walk and the PDF stay outside.")
    o.out.mkdir(parents=True, exist_ok=True)
    list_file = o.out / "media.json"
    known = json.loads(list_file.read_text()) if list_file.exists() else dict(pictures=[])
    if o.walk:
        known["walk"] = walk(o.walk, o.out)
    if o.pictures:
        known["pictures"] = pictures(o.pictures, o.out)
    if o.pdf:
        known["pdf"] = paper(o.pdf, o.out)
    list_file.write_text(json.dumps(known, indent=1) + "\n")
    print("in media.json:", ", ".join(f"{key}" for key in known), f"and {len(known['pictures'])} pictures")


if __name__ == "__main__":
    main()
