"""From where the big pictures for the PDF are taken: one or two of every room, and all pieces side by side."""
from office import show
from office.show import eye

PAGE = (3400, 2125)                  # pixels; on an A3 page 400 mm wide, so 216 dots an inch

# name, view, how far the glass door is open, brighter by, doors that are not as usual: 0 closed, 1 wide open
ROOMS = [
    ("Big office, from the glass door", eye(462, 236, 230, 9, 165, 30), 1, 0.3, {}),
    ("Big office, from the terrace", eye(28, 588, 47, 7, 165, 32), 0, 0.3, {}),
    ("Kitchen", eye(512, 236, 133, 9, 162, 34), 1, 0.2, {}),
    ("Hallway", eye(838, 272, 71, 6, 158, 34), 0, 0.0, {}),
    ("Small office, from the door", eye(464, 196, 288, 9, 165, 30), 0, 0.2, {"small office": 0}),
    ("Small office, from the terrace", eye(16, 196, 72, 9, 165, 32), 0, 0.1, {}),
    ("Office for three, from the door", eye(1130, 232, 77, 9, 165, 32), 0, 0.3, {}),
    ("Office for three, from the window", eye(1552, 160, 280, 9, 165, 30), 0, 0.3, {}),
    ("Meeting room, from the door", eye(1130, 316, 112, 11, 168, 30), 0, 0.3, {}),
    ("Meeting room, the TV wall", eye(1552, 345, 252, 8, 160, 32), 0, 0.3, {}),
    ("Server room", show.SERVER_ROOM, 0, 1.3, {}),
    ("Bathroom 1", eye(908, 157, 38, 11, 158, 27), 0, 1.4, {}),
    ("Bathroom 2", eye(1036, 428, 218, 11, 158, 25), 0, 1.5, {}),
    ("Storage", eye(892, 178, 180, 7, 150, 25), 0, -0.2, {"storage": 1}),
    ("Terrace", eye(-90, 590, -2, 5, 160, 32), 0, 0.2, {}),
]

CATALOGUE = dict(size=(4700, 3060), view=(0, -285, 78, 0, 27, 39.6, 180), light=0.2, rows=(-70, -20, 0, 25))      # rows: moved apart for the words
