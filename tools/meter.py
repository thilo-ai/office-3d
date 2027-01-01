"""Our own meter: every 10 seconds one line about this computer. Temperature, load, and time per picture.

python3 tools/meter.py OUT.csv [--pictures FOLDER] [--every 10] [--lines N]

Stop it with Ctrl-C or with kill. Started again with the same file, it goes on below the old lines.
FOLDER is where office/film.py puts its pictures; without it these three columns stay empty.

It needs no password and installs nothing: the temperatures come from the sensors of an Apple chip, the load from the
system. A line costs less than a tenth of a second on one core, with the lowest priority and nothing on the graphics
chip, so it takes nothing from the walk.
A value that cannot be read stays empty; it is never guessed.

Columns: time; chip_avg_c, chip_max_c (sensors on the chip, C); battery_c; disk_c; heat (what macOS says:
nominal, moderate, heavy, trapping, sleeping); cpu_pct (all cores together, since the last
line); gpu_pct (the graphics chip at this moment); load_1min; picture (number of the last finished one);
picture_s (how long it took, without waiting); waited_s (how long it waited meanwhile for the
computer to cool down, see tools/guard.py).
"""
import argparse
import csv
import ctypes
import ctypes.util
import os
import re
import signal
import subprocess
import sys
import time

COLUMNS = ["time", "chip_avg_c", "chip_max_c", "battery_c", "disk_c", "heat", "cpu_pct", "gpu_pct", "load_1min", "picture", "picture_s",
           "waited_s"]
CHIP = ("tdie", "mtr temp")                     # so the sensors on the chip are called
LOWEST = (4, 0, 0x1000)                        # PRIO_DARWIN_PROCESS, this process, PRIO_DARWIN_BG
ptr, i32, i64 = ctypes.c_void_p, ctypes.c_int32, ctypes.c_int64


def library(name):
    return ctypes.CDLL(ctypes.util.find_library(name) or name)


class Sensors:
    """The temperature sensors of the chip, by their names."""
    PAGE, USAGE, KIND = 0xFF00, 5, 15          # Apple's own sensors, temperature; the event that carries a temperature

    def __init__(self):
        cf, io = library("CoreFoundation"), library("IOKit")
        self.cf, self.io = cf, io
        for f, back, takes in (
                (cf.CFStringCreateWithCString, ptr, [ptr, ctypes.c_char_p, ctypes.c_uint32]),
                (cf.CFStringGetCString, ctypes.c_bool, [ptr, ctypes.c_char_p, i64, ctypes.c_uint32]),
                (cf.CFNumberCreate, ptr, [ptr, i64, ptr]),
                (cf.CFDictionaryCreate, ptr, [ptr, ptr, ptr, i64, ptr, ptr]),
                (cf.CFArrayGetCount, i64, [ptr]), (cf.CFArrayGetValueAtIndex, ptr, [ptr, i64]), (cf.CFRelease, None, [ptr]),
                (io.IOHIDEventSystemClientCreate, ptr, [ptr]), (io.IOHIDEventSystemClientSetMatching, i32, [ptr, ptr]),
                (io.IOHIDEventSystemClientCopyServices, ptr, [ptr]), (io.IOHIDServiceClientCopyProperty, ptr, [ptr, ptr]),
                (io.IOHIDServiceClientCopyEvent, ptr, [ptr, i64, i32, i64]),
                (io.IOHIDEventGetFloatValue, ctypes.c_double, [ptr, i32])):
            f.restype, f.argtypes = back, takes
        text = lambda s: cf.CFStringCreateWithCString(None, s, 0x08000100)
        number = lambda n: cf.CFNumberCreate(None, 3, ctypes.byref(i32(n)))
        keys = (ptr * 2)(text(b"PrimaryUsagePage"), text(b"PrimaryUsage"))
        values = (ptr * 2)(number(self.PAGE), number(self.USAGE))
        kinds = [ctypes.addressof(ctypes.c_char.in_dll(cf, n)) for n in ("kCFTypeDictionaryKeyCallBacks", "kCFTypeDictionaryValueCallBacks")]
        self.client = io.IOHIDEventSystemClientCreate(None)
        io.IOHIDEventSystemClientSetMatching(self.client, cf.CFDictionaryCreate(None, keys, values, 2, *kinds))
        self.services = io.IOHIDEventSystemClientCopyServices(self.client)
        self.named, product = [], text(b"Product")
        for k in range(cf.CFArrayGetCount(self.services) if self.services else 0):
            one = cf.CFArrayGetValueAtIndex(self.services, k)
            name = io.IOHIDServiceClientCopyProperty(one, product)
            if name:
                room = ctypes.create_string_buffer(128)
                cf.CFStringGetCString(name, room, 128, 0x08000100)
                cf.CFRelease(name)
                self.named.append((room.value.decode(errors="replace"), one))

    def read(self):
        out = []
        for name, one in self.named:
            event = self.io.IOHIDServiceClientCopyEvent(one, self.KIND, 0, 0)
            if event:
                c = self.io.IOHIDEventGetFloatValue(event, self.KIND << 16)
                self.cf.CFRelease(event)
                if 1 < c < 130:                # a sensor that sleeps answers 0 or nonsense
                    out.append((name, c))
        return out


class Processor:
    """How busy all cores were together since the last look."""

    def __init__(self):
        self.lib = library("System")
        self.lib.mach_host_self.restype = ctypes.c_uint32
        self.host = self.lib.mach_host_self()
        self.last = self.ticks()

    def ticks(self):
        four, n = (ctypes.c_uint32 * 4)(), ctypes.c_uint32(4)              # user, system, idle, nice
        if self.lib.host_statistics(self.host, 3, four, ctypes.byref(n)):
            return None
        return list(four)

    def read(self):
        now, last = self.ticks(), self.last
        self.last = now
        if not now or not last:
            return None
        d = [(a - b) % 2 ** 32 for a, b in zip(now, last)]
        return 100 * (1 - d[2] / sum(d)) if sum(d) else None


class Heat:
    """How hard macOS holds the computer back because of its heat."""
    LEVELS = ("nominal", "moderate", "heavy", "trapping", "sleeping")

    def __init__(self):
        self.lib, self.token = library("System"), ctypes.c_int()
        self.works = self.lib.notify_register_check(b"com.apple.system.thermalpressurelevel", ctypes.byref(self.token)) == 0

    def read(self):
        level = ctypes.c_uint64()
        if not self.works or self.lib.notify_get_state(self.token, ctypes.byref(level)) or level.value >= len(self.LEVELS):
            return ""
        return self.LEVELS[level.value]


def graphics():
    """How busy the graphics chip is, as the system tells it."""
    try:
        text = subprocess.run(["/usr/sbin/ioreg", "-r", "-d", "1", "-c", "IOAccelerator"], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.TimeoutExpired):
        return None
    found = re.search(r'"Device Utilization %"=(\d+)', text)
    return int(found[1]) if found else None


def last_picture(folder):
    """Number, seconds and waited seconds of the last finished picture. Only the end of the diary is read, however long it is."""
    try:
        with open(os.path.join(folder, "pictures.csv"), "rb") as f:
            f.seek(max(os.path.getsize(f.name) - 200, 0))
            _, number, seconds, waited = f.read().decode().strip().splitlines()[-1].split(",")
            return int(number), float(seconds), float(waited)
    except (OSError, ValueError, IndexError):
        return None, None, None


def of(heat, *words):
    """The temperatures of the sensors that have one of these words in their name."""
    return [c for name, c in heat if any(w in name.lower() for w in words)]


def hottest(heat):
    """The hottest sensor of the chip, the battery and the disk; None where there is none."""
    return {k: max(of(heat, *words), default=None) for k, words in (("chip", CHIP), ("battery", ("battery",)), ("disk", ("nand",)))}


def line(sensors, heat_level, processor, folder):
    heat = sensors.read()
    chip, top = of(heat, *CHIP), hottest(heat)
    number, seconds, waited = last_picture(folder) if folder else (None, None, None)
    show = lambda v, digits=1: "" if v is None else f"{v:.{digits}f}"
    return [time.strftime("%Y-%m-%dT%H:%M:%S"),
            show(sum(chip) / len(chip) if chip else None), show(top["chip"]), show(top["battery"]), show(top["disk"]),
            heat_level.read(), show(processor.read()), show(graphics(), 0), show(os.getloadavg()[0], 2), show(number, 0), show(seconds), show(waited)]


def stop(*_):
    raise KeyboardInterrupt


def measure():
    for one in (signal.SIGINT, signal.SIGTERM):                # a script that starts it with & switches Ctrl-C off
        signal.signal(one, stop)
    p = argparse.ArgumentParser(description="One line about this computer every 10 seconds.")
    p.add_argument("out")
    p.add_argument("--pictures", metavar="FOLDER")
    p.add_argument("--every", type=float, default=10)
    p.add_argument("--lines", type=int, help="stop after so many lines")
    o = p.parse_args()
    if sys.platform != "darwin":
        sys.exit("This meter reads the sensors of a Mac only.")
    library("System").setpriority(*LOWEST)
    sensors, heat_level, processor = Sensors(), Heat(), Processor()
    new = not os.path.exists(o.out) or not os.path.getsize(o.out)
    with open(o.out, "a", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        if new:
            w.writerow(COLUMNS)
        begin, n = time.monotonic(), 0
        while o.lines is None or n < o.lines:
            n += 1
            time.sleep(max(begin + n * o.every - time.monotonic(), 0))           # by the clock, so it never drifts
            w.writerow(line(sensors, heat_level, processor, o.pictures))
            f.flush()


def main():
    """Measures until it is stopped, also when that happens while it is still starting."""
    try:
        measure()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
