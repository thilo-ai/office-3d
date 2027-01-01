"""The walk through the finished office at eye level: where the camera is at every moment.

No Blender in here, so that the checks, the window and the big pictures all use the same way.
"""
import math
import os

FPS = 30                             # told
SOFT_STEP, SOFT_TURN = 0.45, 0.75    # ours, seconds: how much the corners of the way and of the look are rounded
LENS = 40                            # as in the other views at eye level

# second, x, y on the plan, direction (0 north, 90 east, 180 south, 270 west), how far down in degrees.
# Between two lines it goes straight on; the corners are rounded afterwards. A turn may go past 0 or 360.
WAY = [
    (0.0, 690, 48, 176, 4),          # just inside the entrance
    (0.3, 690, 48, 176, 4),
    (2.5, 686, 190, 160, 5),         # the kitchen
    (4.4, 660, 262, 162, 5),
    (5.5, 600, 273, 205, 4),
    (7.1, 489, 274, 255, 4),         # through the glass door
    (8.9, 400, 252, 232, 3),         # over the desks to the signs
    (11.5, 215, 252, 196, 2),
    (13.5, 75, 258, 196, 3),         # the terrace is on the right
    (14.5, 34, 300, 172, 4),
    (17.1, 34, 520, 128, 2),         # along the signs
    (18.3, 78, 571, 100, 1),
    (21.7, 410, 571, 74, 3),
    (22.8, 454, 530, 0, 3),
    (23.9, 454, 475, -52, 2),        # a look back at the three pictures
    (25.6, 454, 385, -60, 1),
    (26.9, 454, 262, -32, 3),        # wide around the corner of the desks
    (27.8, 374, 248, -8, 3),
    (29.1, 366, 176, -14, 4),        # into the small office
    (30.8, 350, 170, -78, 6),
    (32.0, 340, 171, -92, 6),
    (33.6, 364, 184, -186, 4),
    (34.6, 374, 244, -214, 3),
    (35.6, 425, 270, -258, 3),
    (36.6, 489, 273, -268, 3),       # back through the glass door
    (38.4, 650, 262, -272, 4),
    (39.6, 770, 232, -272, 3),       # down the hallway
    (42.2, 1040, 231, -276, 3),
    (43.1, 1120, 232, -276, 4),      # into the office for three
    (44.6, 1235, 222, -284, 6),
    (46.4, 1262, 208, -326, 6),
    (47.6, 1240, 218, -398, 5),
    (48.8, 1130, 233, -450, 4),
    (49.7, 1050, 240, -508, 4),
    (50.6, 1026, 292, -532, 4),      # into the meeting room
    (51.5, 1052, 346, -606, 4),
    (52.9, 1172, 362, -612, 6),
    (54.6, 1180, 490, -622, 7),
    (55.6, 1206, 556, -650, 6),
    (57.4, 1345, 564, -765, 4),
    (58.8, 1352, 564, -796, 1),      # the TV wall
    (62.0, 1352, 564, -796, 1),
]
SECONDS = WAY[-1][0]
GLASS_DOOR = (4.1, 6.3)              # when the glass door slides open; it stays open behind us
FRAMES = round(SECONDS * FPS)


def numbers(text=None):
    """Which pictures: "0,480" or "570-629" or both together; without a text all of them."""
    if not text:
        return list(range(FRAMES))
    out = []
    for part in text.split(","):
        a, _, b = part.partition("-")
        out.extend(range(int(a), int(b or a) + 1))
    return out


def finished(folder, n):
    """Whether this picture is there, up to its last byte."""
    try:
        with open(os.path.join(folder, f"{n:05d}.png"), "rb") as f:
            f.seek(-8, os.SEEK_END)
            return f.read(4) == b"IEND"
    except OSError:
        return False


def _whole(x):
    """The area under the bell curve up to x."""
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def _bell(x):
    return math.exp(-x * x / 2) / math.sqrt(2 * math.pi)


def _smooth(column, t, soft):
    """A way made of straight pieces, seen through a bell curve that is `soft` seconds wide. Exact, without steps."""
    value = WAY[0][column]
    for (a, *p), (b, *q) in zip(WAY, WAY[1:]):
        speed = (q[column - 1] - p[column - 1]) / (b - a)
        ramp = lambda s: (t - s) * _whole((t - s) / soft) + soft * _bell((t - s) / soft)
        value += speed * (ramp(a) - ramp(b))
    return value


def at(t):
    """x, y, direction, down at this second."""
    t = min(max(t, 0.0), SECONDS)
    return (_smooth(1, t, SOFT_STEP), _smooth(2, t, SOFT_STEP), _smooth(3, t, SOFT_TURN), _smooth(4, t, SOFT_TURN))


def glass_door(t):
    """How far the glass door is open: 0 closed, 1 open."""
    k = min(max((t - GLASS_DOOR[0]) / (GLASS_DOOR[1] - GLASS_DOOR[0]), 0.0), 1.0)
    return k * k * (3 - 2 * k)
