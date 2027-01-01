"""Calculates the walk and looks after the computer: it waits when something gets too hot, and goes on when it is cool.

python3 tools/guard.py FOLDER [--only 570-629]

It starts office/film.py, which puts the pictures into FOLDER, and beside it our meter, which writes FOLDER/meter.csv.
The computer stays awake until the last picture is there. (Closing the lid still sends it to sleep.)
Once a second it reads the hottest sensor of the chip, the battery and the disk. At a limit the calculation stands
still at once, also in the middle of a picture, and nothing is lost. Every wait is a line in FOLDER/waits.csv.
Stop it with kill or Ctrl-C. Started again, it goes on after the last finished picture.
"""
import argparse
import csv
import fcntl
import os
import signal
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from office import tour                                                                 # noqa: E402
from tools import meter                                                                 # noqa: E402

BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
LIMITS = {"chip": (88, 78), "battery": (41, 40), "disk": (60, 56)}   # C: wait from the first (told), go on at the second (ours)
BLIND = 30                                                           # seconds without a temperature before it waits too


class Limits:
    """Says when to wait, and why."""

    def __init__(self):
        self.waiting, self.seen = {}, {}

    def look(self, heat, now):
        """heat: chip, battery and disk in C, or None. Gives what we wait for, as {name: C}; empty means go on."""
        for name, (top, cool) in LIMITS.items():
            c = heat.get(name)
            if c is None:
                if now - self.seen.setdefault(name, now) >= BLIND:
                    self.waiting[name] = None
                continue
            self.seen[name] = now
            if c >= top:
                self.waiting[name] = c
            elif c <= cool or self.waiting.get(name, 0) is None:     # cool again, or it can be read again
                self.waiting.pop(name, None)
        return dict(self.waiting)


class Work:
    """The calculation, which can stand still."""

    def __init__(self, folder, command):
        self.folder, self.since = folder, None
        try:
            with open(os.path.join(folder, "waited")) as f:
                self.waited = float(f.read())
        except (OSError, ValueError):
            self.waited = 0.0
        self.run = subprocess.Popen(command, env={**os.environ, "WALK_GUARD": str(os.getpid())})

    def hold(self, why):
        if self.since is None:
            self.run.send_signal(signal.SIGSTOP)
            self.since, self.why = time.time(), why
            print(time.strftime("%H:%M:%S"), "waits:", ", ".join(f"{k} {'cannot be read' if c is None else f'{c:.0f} C'}" for k, c in why.items()), flush=True)

    def go(self):
        if self.since is None:
            return
        took, self.since = time.time() - self.since, None
        self.waited += took
        with open(os.path.join(self.folder, "waits.csv"), "a", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            if not f.tell():
                w.writerow(["ended", "seconds", "because"])
            w.writerow([time.strftime("%Y-%m-%dT%H:%M:%S"), f"{took:.0f}", " ".join(self.why)])
        path = os.path.join(self.folder, "waited")                   # film.py takes it off the time of its picture
        with open(path + ".new", "w") as f:
            f.write(f"{self.waited:.1f}")
        os.replace(path + ".new", path)
        self.run.send_signal(signal.SIGCONT)

    def end(self):
        """Stops it for good, also while it stands still."""
        if self.run.poll() is None:
            self.run.terminate()
            self.run.send_signal(signal.SIGCONT)
            try:
                self.run.wait(20)
            except subprocess.TimeoutExpired:
                self.run.kill()


def watch(work, read, every=1.0):
    """Until the calculation ends."""
    limits = Limits()
    while work.run.poll() is None:
        why = limits.look(read(), time.time())
        work.hold(why) if why else work.go()
        time.sleep(every)
    return work.run.returncode


def main():
    p = argparse.ArgumentParser(description="Calculates the walk and waits when the computer gets too hot.")
    p.add_argument("folder")
    p.add_argument("--only", help="numbers of pictures, as 0,480 or 570-629; without it: all of them")
    o = p.parse_args()
    folder = os.path.abspath(o.folder)
    if folder.startswith(ROOT + os.sep):
        sys.exit("The pictures stay outside the repository.")
    os.makedirs(folder, exist_ok=True)
    lock = open(os.path.join(folder, "lock"), "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        sys.exit("The walk is already being calculated into this folder.")
    sensors = meter.Sensors()
    read = lambda: meter.hottest(sensors.read())
    blind = [k for k, c in read().items() if c is None]
    if blind:
        sys.exit(f"Cannot read the temperature of: {', '.join(blind)}. Without it I do not start.")
    for one in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(one, meter.stop)
    missing = lambda: sum(not tour.finished(folder, n) for n in tour.numbers(o.only))
    film = [BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", os.path.join(ROOT, "office", "film.py"), "--", folder]
    beside, work = [], None
    try:
        beside.append(subprocess.Popen(["/usr/bin/caffeinate", "-i", "-m", "-s", "-w", str(os.getpid())]))
        beside.append(subprocess.Popen([sys.executable, os.path.join(ROOT, "tools", "meter.py"), os.path.join(folder, "meter.csv"), "--pictures", folder]))
        left, idle = missing(), 0
        while left and idle < 3:                                     # if Blender falls over, it starts again
            work = Work(folder, film + (["--only", o.only] if o.only else []))
            code = watch(work, read)
            before, left = left, missing()
            idle = idle + 1 if left == before else 0
            if left:
                print(time.strftime("%H:%M:%S"), f"Blender ended with {code}, {left} pictures are missing", flush=True)
        print(time.strftime("%H:%M:%S"), "FINISHED" if not left else "GAVE UP: three times without a new picture", flush=True)
    except KeyboardInterrupt:
        print(time.strftime("%H:%M:%S"), "stopped", flush=True)
    finally:
        if work:
            work.end()
        for one in beside:
            one.terminate()


if __name__ == "__main__":
    main()
