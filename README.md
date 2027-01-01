# office-3d

A 3D model of an office, made in Blender from Python code.

- [The flat as found](docs/as-found.md): rooms, sizes, decisions, and where the plan and the photos disagree. Read this first.
- [What we bought](docs/what-we-bought.md): everything that goes into the office, with sizes and where each size comes from, and the checks that it fits.
- [Everything in the rooms](docs/rooms.md): where each piece stands, and how much room is left behind the chairs and in the passages.
- [The tape measure against the drawing](docs/measured-against-drawing.md): the measured sizes, every difference from the first plan, and our own floor plan.

All sizes of the flat are in `office/sizes.py`. The floor plan is drawn from it with `python3 -m office.floor_plan`.

## The model

| File | What it makes |
|---|---|
| `office/sizes.py` | all sizes, the doors, and the places of fixtures and lamps |
| `office/flat.py` | walls, doors, windows, floors, bathrooms, radiators, air conditioners, ceilings, lamps |
| `office/kitchen.py` | the kitchen block and the fridge-freezer, from the drawing in the order |
| `office/glass_wall.py` | the glass wall with its sliding door, between the kitchen and the desks |
| `office/slats.py` | the oak slats behind the TV, on the whole wall from floor to ceiling |
| `office/signs.py` | the two signs on the long wall, cut from their drawings |
| `office/pictures.py` | the pictures on the walls, one of them in an oak frame |
| `office/server_room.py` | the server room instead of the WC: floor, rack, cooling unit, hoses, vent, and the grille in the door |
| `office/carpet.py` | the carpet over the oak in the three offices and the meeting room, with a metal strip on its edges |
| `office/desks.py` | the desk with riser, monitors and laptop; the screens show the code of this repository |
| `office/chairs.py` | the office chair, the brown meeting chair, the bar stool |
| `office/meeting.py` | the meeting table, the sideboard, the printer, the whiteboard, the TV, and the bar table |
| `office/plants.py` | the tall fig and the lower snake plant, two different ones of each |
| `office/rooms.py` | every piece at its place in the rooms |
| `office/section.py` | the walls cut at 120, on a plain grey ground |
| `office/catalogue.py` | every piece alone on an empty floor, and all of them side by side |
| `office/svg.py` | reads the shapes and colours of a drawing |
| `office/outside.py` | street, green strip, boulevard, lawns, office blocks, courtyard, the other wing |
| `office/looks.py` | all materials and the sky, from formulas |
| `office/show.py` | the build in steps, and the walk |
| `office/tour.py` | the way of the walk through the finished office: where the camera is at every moment |
| `office/film.py` | the same walk as big pictures, without a window |
| `office/walls.py` | every wall where something hangs or stands: what is on it, and its sizes |
| `office/views.py` | from where the big pictures of the rooms are taken |
| `office/stills.py` | the pictures for the PDF, without a window |
| `office/pdf.py` | the PDF on A3 pages |
| `office/web.py` | the model for the web page: the office with its light, every piece on its own, and a picture of each |
| `tools/media.py` | the folder with the walk, the pictures and the PDF for the web page |
| `tools/guard.py` | calculates the walk, keeps the computer awake and waits when it gets too hot |
| `tools/charts.py` | makes one page with charts from what the meter measured |
| `tools/meter.py` | our own meter: temperature, load and time per picture, every 10 seconds |

- In the open Blender window: `office/send.sh flat_build` (about 38 seconds), then `office/send.sh flat_walk` (about 25 seconds). Both show the empty flat.
- The kitchen, piece by piece: `office/send.sh kitchen_build` (about 26 seconds). The cover on the terrace: `office/send.sh cover_build` (about 8 seconds).
- The glass wall, with its door opening and closing: `office/send.sh glass_build` (about 26 seconds).
- The two signs, piece by piece, from the front and from the side: `office/send.sh signs_build` (about 28 seconds). The two drawings are not in this repository: put them in a folder and name it in `OFFICE_SIGNS`. Without them the model has no signs.
- The furniture on an empty floor, one piece after another: `office/send.sh furniture_work furniture_meeting furniture_rest` (about 28, 35 and 36 seconds). All pieces side by side, also the kitchen, the glass wall, the signs, the server room and the bathrooms: `office/send.sh furniture_all` (about 33 seconds).
- Everything moves in, room by room: `office/send.sh rooms_build` (about 37 seconds). Then the walls cut at 120, from above, all doors open and close: `office/send.sh rooms_above` (about 34 seconds).
- The oak slats behind the TV, before and after from one place, and then both whiteboards: `office/send.sh tv_wall_build` (about 34 seconds).
- The pictures on the walls, one after another: `office/send.sh pictures_build` (about 35 seconds). The files are not in this repository: put them in a folder and name it in `OFFICE_PICTURES`. Without them the walls stay empty.
- The WC becomes a server room, seen from above and then from just inside the door: `office/send.sh server_room_build` (about 38 seconds).
- The grille in the door of the server room, then the large office with the oak and, from the same place, with the carpet: `office/send.sh carpet_build` (about 32 seconds).
- The walk through the finished office, rough, in real time: `office/send.sh office_walk` (62 seconds). From the entrance past the kitchen, around the desks, into the small office, down the hallway, into the office for three and the meeting room, to the TV wall.
- The same walk as big pictures: `Blender -b --factory-startup -P office/film.py -- FOLDER`. It has 1860 pictures at 30 a second. Stopped and started again, it goes on after the last finished one. `--only 330` makes one picture.
- The whole walk with everything around it: `python3 tools/guard.py FOLDER`. It starts the meter too, keeps the computer awake, and waits while the chip is at 88 °C, the battery at 41 °C or the disk at 60 °C.
- The meter alone: `python3 tools/meter.py OUT.csv --pictures FOLDER`. One line every 10 seconds, with the lowest priority.
- The PDF on A3 pages, with the floor plan (1:50), the walls from the front (1:25), all pieces side by side and every room: first `Blender -b --factory-startup -P office/stills.py -- FOLDER catalogue walls rooms`, then `python3 -m office.pdf FOLDER OUT.pdf`. With `--small` the pictures are quick and rough. The PDF shows the pictures on the walls and the signs, so it stays outside this repository.
- Small pictures without a window: `Blender -b --factory-startup -P office/preview.py -- FOLDER above terrace walk:9.5`. For the furniture: `catalogue`, or one piece, such as `"piece:office chair"`
- Checks: `python3 -m unittest`, and `Blender -b --factory-startup -P tests/check_model.py`, which measures the finished model with rays and compares it with the tape, the kitchen with its drawing, the glass wall with its opening, and the signs with their places. `tests/check_furniture.py`, run the same way, measures every piece of furniture and compares it with our list. `tests/check_rooms.py` checks that nothing touches in the rooms, that every door opens, and prints the free widths. `tests/check_tour.py` checks that the walk has free room everywhere, and its pace. `tests/check_walls.py` compares the wall drawings of the PDF with the model.

## The web page

The page in `site/` is at https://office.demo.thilo-ai.com. It is made with React, Vite and TypeScript, and the model on it comes from the same code as everything else.

- `npm ci`, then `npm run dev` to work on it. `PORT=8080 npm start` builds the page and serves it.
- The model: `Blender -b --factory-startup -P office/web.py -- site MEDIA`. It writes `site/public/model`, `site/src/pieces.json` and `site/src/shots.json`, which belong to this repository. Run it again when the office changes. It calculates the light of the rooms, so it takes a while; `office --quick` is fast and rough, `pieces` and `shots` make only these, and `--only "bathtub,shower"` only some of them.
- MEDIA is a folder outside this repository, called `office-3d-media`, beside the project. The page loads it from `/media/`. It holds the pictures on the walls, the signs, a picture of every piece, the walk, the pictures of the rooms and the PDF. Without it the page still works, with empty walls.
- The walk, the pictures and the PDF: `python3 tools/media.py MEDIA --walk FRAMES --pictures FOLDER --pdf OUT.pdf`. The frames are from `office/film.py`. Until there is a walk, the page shows none. The page reads what is there from `media.json`, so a new walk needs no new page.
- Every pull request builds the page. When `main` changes, it is also copied to the server. `/media/` on the server is copied by hand, and the workflow leaves it alone.

### Not measured, chosen for the model

- Room doors 210 high. Radiators: only the 55 is measured. Air conditioners 218 to 246 high.
- Terrace edge: wall 45, railing 110. Our floor is 6 m above the street.
- Lamps: the six in the offices and the meeting room are on the measured plan. The ones in the hallway, wet rooms and on the terrace are ours.
- Kitchen tiles: 80 deep along the kitchen wall, as on the measured plan. The niche is tiled too, as in the photo; the plan does not show that.
- Cabinets, basins and mirrors in the WC and the bathrooms: places from the first plan, look is ours.
- Kitchen, not on the drawing: basin on the left and drainer on the right, the rings on the hob, the depths of the hood, sink and hob. The spout of the tap is turned to the front.
- Also not on the drawing, asked for later: the handle of the oven, the same as the other handles, and the pipe from the hood to the vent outlet. Its way and thickness are ours.
- Fridge-freezer: 2 free behind it and beside it, for the skirting and the socket.
- Glass wall, **not ordered yet**, drawn as if it were agreed. Told: opening 330 × 261, wall 14 thick, black frame, clear glass, sliding door of 100. The bars of 3.5 are from the maker. Ours: two fixed panes beside the door, the frame 8 deep in the middle of the 14, the leaf on the side of the desks, the handle. The door is at the end by the small office and opens along the fixed glass; 96.5 is then free to walk through.
- Cover of the outdoor unit: size of the holes and of the box from the photo. The holes are black surfaces, so the unit never shows.
- Signs: sizes, places, thickness and colours are told. Ours: they lie flat on the wall, without a gap, and their surface is matt.
- Furniture: width, depth and height are from the orders or told. The inner proportions of the sideboard, the table column with its plate and the chairs are read from photos. No photo exists of the desk frame, the bar table, the bar stool, the printer, the whiteboard and the TV: their shape is ours. The colour of the "vintage fabric" is ours too, a worn grey-brown.
- Fridge-freezer: the display is where the photo shows it, left of the middle. The kitchen drawing has it more to the right. The photo is confirmed.
- The office chair is drawn 129 high, the middle of 125 to 133.
- Places in the rooms: told are the rooms, the walls and what stands face to face. Told later: the TV on the wall opposite the window, and both whiteboards to the centimetre. Ours: the other exact places and the places of the plants.
- TV wall: told are oak slats on the whole free wall, 198 wide, from floor to ceiling. Ours: 50 slats, 2.7 wide and 1.3 apart, on black felt, 2.1 thick together. The skirting on this wall goes away.
- Whiteboards: told are the places, a visible frame and a pen tray. Ours: the frame 2.5 wide in dark aluminium, the tray 120 long and 5 deep, and the lower edge at 90, so that the switch in the office for three stays free. That switch is about 73 high, measured in the photo.
- Pictures: sizes, rooms, walls, the gap of 4, the light oak frame of 3, and the middle at 155 in the big and the small office are told. Ours: the other heights, the exact places, 2 deep without a frame, the frame 2.5 deep. The frame goes around the 48 × 36, so it is 54 × 42 outside. Two files have slightly other proportions than told, so about 1 % is cut off at two sides; nothing is stretched.
- Server room: told are the rack of 18 units, 60 deep, where the toilet was, what is in it, the free-standing cooling unit, the anti-static floor over the tiles, and that the door opens inwards. **The vent is assumed**: its place, height and size must be measured; a sign beside it says so. Assumed too: the rack 60 wide and 95 high, the unit 40 × 36 × 75, the hoses. Ours: the order in the rack, its open front, 12 free behind it, the unit beside it.
- Grille in the door of the server room: told is that it is low in the door. **Its size is ours**, 60 × 30, lower edge at 12: check it against the air volume of the cooling unit.
- Carpet: told are light grey melange, short and dense, over the oak, wall to wall in the three offices and the meeting room; the tiles stay. Assumed: 0.6 thick. Ours: it ends at the glass wall, so the kitchen and the hallway keep the oak; a metal strip of 3 at its edges; four room doors stand 1 above the oak, so that they pass over it. **The real gap under these doors is not measured.** The door of the glass wall now hangs 1.4 above the oak.
- The empty flat still shows the WC as found, and the oak.
- Terrace doors: the leaves of the small office open 85 degrees, so that they pass the radiator. The north leaf of the big one is fixed, the south one slides.
- Plants: the kinds and the pots are ours, a fiddle-leaf fig of 160 and a snake plant of 50.

## Credits

Idea and direction: Igor Jeremić ([@ijdigital on GitHub](https://github.com/ijdigital)). Built with [Thilo-AI](https://thilo-ai.com).

The code of this site is open source: [github.com/thilo-ai/office-3d](https://github.com/thilo-ai/office-3d)
