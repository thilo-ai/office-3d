"""One page with charts from the measurements of a calculation: temperature, load and time per picture.

python3 tools/charts.py FOLDER OUT.html

FOLDER is where tools/guard.py worked: meter.csv and pictures.csv, waits.csv if it had to wait,
notes.csv (picture,text) for words beside single pictures, battery.csv (from,to) for the times without a charger, and
about.txt for what is known about the slow pictures. Only the first two must be there. The page is one file
that needs nothing else. It shows what was measured and nothing that was not: where the meter stood still, the lines
have a gap.
"""
import csv
import json
import statistics
import sys
from bisect import bisect_left, bisect_right
from datetime import datetime, timedelta
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.guard import LIMITS                                                       # noqa: E402

GAP = 60                             # seconds without a line before the lines in the charts break
SLOW = 1.5                           # times the middle of all pictures: from there on a picture counts as slow
NEAR = 31                            # pictures in the running median


def rows(file):
    with open(file, newline="") as f:
        return list(csv.DictReader(f))


def when(text):
    return datetime.fromisoformat(text)


def minutes(lines, begin):
    """One point for every minute: the hottest temperature in it, and the mean load."""
    made, last = [], None
    groups = {}
    for r in lines:
        groups.setdefault(when(r["time"]).replace(second=0), []).append(r)
    for minute, some in sorted(groups.items()):
        if last and (when(some[0]["time"]) - last).total_seconds() > GAP:
            made.append(None)
        last = when(some[-1]["time"])
        of = lambda key: [float(r[key]) for r in some if r[key]]
        pick = lambda key, how: round(how(of(key)), 1) if of(key) else None
        levels = [r["heat"] for r in some if r["heat"]]
        made.append(dict(t=max((minute - begin).total_seconds() / 60, 0), at=f"{minute:%-H:%M}",
                         chip=pick("chip_max_c", max), battery=pick("battery_c", max), disk=pick("disk_c", max),
                         gpu=pick("gpu_pct", statistics.mean), cpu=pick("cpu_pct", statistics.mean),
                         heat=max(set(levels), key=levels.count) if levels else None))
    return made


def pictures(lines, begin):
    seconds = [float(r["seconds"]) for r in lines]
    half = NEAR // 2
    return [dict(t=(when(r["finished"]) - begin).total_seconds() / 60, at=f"{when(r['finished']):%-H:%M}", n=int(r["picture"]), s=s,
                 m=round(statistics.median(seconds[max(k - half, 0):k + half + 1]), 1))
            for k, (r, s) in enumerate(zip(lines, seconds))]


def hours(points, made):
    """The table below the charts: one line for every hour."""
    out = {}
    for p in filter(None, points):
        out.setdefault(p["at"][:-3], ([], []))[0].append(p)
    for q in made:
        out.setdefault(q["at"][:-3], ([], []))[1].append(q)
    top = lambda some, key: max((p[key] for p in some if p[key] is not None), default=None)
    mean = lambda some, key: statistics.mean([p[key] for p in some if p[key] is not None]) if some else None
    return [dict(hour=f"{h}:00", chip=top(a, "chip"), battery=top(a, "battery"), disk=top(a, "disk"), gpu=mean(a, "gpu"), cpu=mean(a, "cpu"),
                 count=len(b), s=mean(b, "s"), longest=top(b, "s")) for h, (a, b) in out.items()]


def compare(lines, made):
    """What the meter saw while every picture was made: (seconds, hottest chip on average, most frequent heat level)."""
    times, out = [when(r["time"]) for r in lines], []
    for r in made:
        end = when(r["finished"])
        some = lines[bisect_left(times, end - timedelta(seconds=float(r["seconds"]))):bisect_right(times, end)]
        chip, levels = [float(q["chip_max_c"]) for q in some if q["chip_max_c"]], [q["heat"] for q in some if q["heat"]]
        if chip and levels:
            out.append((float(r["seconds"]), statistics.mean(chip), max(set(levels), key=levels.count)))
    return out


def length(seconds):
    m = round(seconds / 60)
    return f"{m // 60} h {m % 60} min"


def page(folder):
    lines, made = rows(folder / "meter.csv"), sorted(rows(folder / "pictures.csv"), key=lambda r: r["finished"])
    waits = rows(folder / "waits.csv") if (folder / "waits.csv").exists() else []
    notes = {int(r["picture"]): r["text"] for r in rows(folder / "notes.csv")} if (folder / "notes.csv").exists() else {}
    begin = when(made[0]["finished"]) - timedelta(seconds=float(made[0]["seconds"]))
    end = when(made[-1]["finished"])
    lines = [r for r in lines if begin - timedelta(seconds=30) <= when(r["time"]) <= end + timedelta(seconds=30)]
    points, shots = minutes(lines, begin), pictures(made, begin)
    seconds = [q["s"] for q in shots]
    worst = max(shots, key=lambda q: q["s"])
    top = {k: max(float(r[c]) for r in lines if r[c]) for k, c in (("chip", "chip_max_c"), ("battery", "battery_c"), ("disk", "disk_c"))}
    heat = [r["heat"] for r in lines if r["heat"]]
    seen, middle = compare(lines, made), statistics.median(seconds)
    slow, rest = ([c for s, c, _ in seen if (s > SLOW * middle) == k] for k in (True, False))
    about = f"While the {len(slow)} slowest were made, the chip was at {statistics.mean(slow):.0f} °C on average, and at {statistics.mean(rest):.0f} °C for the others." if slow and rest else ""
    if (folder / "about.txt").exists():
        about += " " + escape((folder / "about.txt").read_text().strip())
    each = {k: round(statistics.median([s for s, _, h in seen if h == k])) for k in {h for _, _, h in seen}}
    same = "The pictures took about the same time at every level, so it does not explain the slow ones." if each and max(each.values()) <= 1.1 * min(each.values()) else ""
    minute = lambda text: (when(text) - begin).total_seconds() / 60
    battery = [[minute(r["from"]), minute(r["to"])] for r in rows(folder / "battery.csv")] if (folder / "battery.csv").exists() else []
    ticks, t = [], begin.replace(minute=0, second=0) + timedelta(hours=1)
    while t <= end:
        if t.hour % 2 == 0:
            ticks.append([(t - begin).total_seconds() / 60, f"{t.hour}:00"])
        t += timedelta(hours=1)
    day = lambda d: f"{d.day} {d.strftime('%B')}"
    data = dict(points=points, shots=shots, hours=hours(points, shots), ticks=ticks, span=(end - begin).total_seconds() / 60,
                limits={k: v[0] for k, v in LIMITS.items()}, worst=worst, each=each, battery=battery, notes=[{**q, "text": notes[q["n"]]} for q in shots if q["n"] in notes],
                share={k: round(100 * heat.count(k) / len(heat)) for k in ("nominal", "moderate", "heavy", "trapping", "sleeping") if k in heat})
    words = dict(
        when=f"{len(shots):,} pictures in 2560 × 1440, from {day(begin)} {begin:%H:%M} to {day(end)} {end:%H:%M}",
        total=length(sum(seconds)), mean=f"{statistics.mean(seconds):.0f} s", span=f"The fastest took {min(seconds):.0f} s, the slowest {max(seconds):.0f} s",
        chip=f"{top['chip']:.0f} °C", chip_note=f"The limit was {LIMITS['chip'][0]} °C",
        waits=str(len(waits)), waits_note="No limit was reached" if not waits else length(sum(float(w["seconds"]) for w in waits)) + " in all",
        battery=f"{top['battery']:.0f}", disk=f"{top['disk']:.0f}", median=f"{statistics.median(seconds):.0f}",
        worst=f"{worst['s']:.0f}", worst_n=str(worst["n"]), heavy=str(data["share"].get("heavy", 0)), about=about, same=same)
    html = (Path(__file__).with_name("charts.html")).read_text()
    for key, value in words.items():
        html = html.replace("{{" + key + "}}", value)
    return html.replace("{{data}}", json.dumps(data, separators=(",", ":")))


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    out = Path(sys.argv[2]).resolve()
    if out.is_relative_to(ROOT):
        sys.exit("The measurements stay outside the repository.")
    out.write_text(page(Path(sys.argv[1]).expanduser()))
    print(out.name, f"{out.stat().st_size / 1000:.0f} KB")


if __name__ == "__main__":
    main()
