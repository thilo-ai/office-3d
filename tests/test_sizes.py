"""The plan must give back the measured sizes. Run: python3 -m unittest"""
import io
import unittest

from office import svg
from office.sizes import (BETWEEN_DESKS, BLOCK, BOARD_AT, CARPET, CEILING, COUNT, DESK, FILLER, FRIDGE, GLASS_WALL, GRILLE, MONITOR, PICTURES, RISER, SIGN_TOP, SIGNS, SERVER_RACK, SERVER_UNITS, SIZES, SLATS, SPARE, TAPE, TV, UNITS,
                          UPPER, WHITEBOARD, fixtures, glass_wall, kitchen, layout, openings, pictures, rooms, server_room)

L = layout()


def now(key):
    return SIZES[key].now


class PlanGivesBackTheTape(unittest.TestCase):
    def test_rooms(self):
        self.assertEqual(L["y_small"], 208)
        self.assertEqual(L["south"] - L["y_big"], 388)
        self.assertEqual(L["e3"] - L["ex"], 445)
        self.assertEqual(L["e3"] - L["meet_x"], 443)
        self.assertEqual(L["hall"][1], 285)
        self.assertEqual(L["south"] - L["meet_n"], 308)
        self.assertEqual(L["south"] - L["bath2_wall"], now("tv_wall"))

    def test_chains_that_close(self):
        def total(*keys):
            return sum(now(k) for k in keys)
        self.assertEqual(total("small_pier_n", "small_glass", "small_pier_s"), 208)
        self.assertEqual(total("small_to_door", "small_door", "small_after_door"), 478)
        self.assertEqual(total("big_pier_n", "big_glass", "big_pier_s"), 388)
        self.assertEqual(total("small_to_door", "small_door", "big_after_door",
                               "big_to_hall", "hall_stub"), 811)
        self.assertEqual(total("to_short_wall", "short_wall_t", "niche_w", "vent_w"), 811)
        self.assertEqual(total("kitchen_n", "kitchen_free", "vent_d"), 388)
        self.assertEqual(L["x_wc_out"], total("small_to_door", "small_door", "big_after_door"))

    def test_calculated_rooms(self):
        self.assertEqual(now("bath2_d"), now("tv_wall") - now("wall"))
        self.assertEqual(now("wc_d"), L["y_small"] - 34)
        self.assertEqual(L["bath1_s"], now("bath1_d"))

    def test_chains_that_miss_by_the_known_amount(self):
        self.assertEqual(43 + 183 + 60 - now("three_d"), 1)
        self.assertEqual(now("three_to_door") + now("three_door") - now("three_d"), 1)
        self.assertEqual(56 + 182 + 69 - now("meet_d"), -1)
        self.assertEqual(now("passage") + now("tv_wall") - now("meet_d"), -2)

    def test_every_tape_size_is_a_number_on_the_first_plan_too(self):
        for key, size in SIZES.items():
            if size.source == TAPE:
                self.assertIsNotNone(size.first, key)

    def test_the_kitchen_fits(self):
        self.assertEqual(FILLER + sum(wide for _, wide in UNITS), BLOCK)
        self.assertEqual(UPPER[1] - UPPER[0], 96)
        places = kitchen(L)
        self.assertEqual(places["block"][3], L["kitchen"][1])               # against the vent block
        self.assertEqual(places["block"][1] - L["kitchen"][0], 4)           # what stays open at the hallway end
        self.assertLess(places["fridge"][2], L["vent_x"])
        self.assertEqual(places["fridge"][2] - places["fridge"][0], FRIDGE["width"])

    def test_the_glass_wall_fits(self):
        g, place = GLASS_WALL, glass_wall(L)
        x0, y0, x1, y1 = place["opening"]
        self.assertEqual((y1 - y0, x1 - x0, CEILING), (g["opening"], g["thick"], g["height"]))      # told = plan
        self.assertEqual(place["leaf"][1] - place["leaf"][0], 100)
        self.assertLess(place["leaf"][1] + place["travel"], y1)             # the open leaf stays inside the wall
        self.assertGreater(place["leaf_x"][0], x0)
        self.assertLess(place["fixed_x"][1], x1)

    def test_the_signs_fit(self):
        cooler = next(box for box, looks in fixtures(L)["coolers"] if looks == "N" and box[3] == L["south"])
        thilo, cube = (sign["place"] for sign in SIGNS)
        self.assertGreater(thilo[0], cooler[2])
        self.assertGreater(cube[0], thilo[1])                               # seen from the room: Thilo on the right
        self.assertLess(cube[1], L["short_x"])
        self.assertLess(SIGN_TOP, CEILING)

    def test_everything_moves_in(self):
        places = rooms(L)
        for piece, count in COUNT.items():
            self.assertEqual(sum(q.piece == piece for q in places), count - SPARE.get(piece, 0), piece)
        self.assertEqual({(room, sum(q.room == room and q.piece.startswith("desk") for q in places))
                          for room in ("big office", "small office", "office for three")},
                         {("big office", 6), ("small office", 2), ("office for three", 3)})         # told
        north, south = ({q.y for q in places if q.piece == "desk 120" and q.faces == side} for side in "NS")
        self.assertEqual(min(south) - max(north) - DESK["depth"], BETWEEN_DESKS)


    def test_the_tv_wall_and_the_boards(self):
        half = WHITEBOARD["width"] / 2
        boards = {q.room: q for q in rooms(L) if q.piece == "whiteboard"}
        start = {"meeting room": L["meet_x"], "office for three": L["ex"]}
        for room, told in {"meeting room": (120, 300), "office for three": (170, 350)}.items():
            self.assertEqual((boards[room].x - half - start[room], boards[room].x + half - start[room]), told)
            self.assertEqual(BOARD_AT[room][1] - BOARD_AT[room][0], WHITEBOARD["width"])
        self.assertEqual((boards["meeting room"].y, boards["office for three"].y), (L["meet_n"], 0))
        tv = next(q for q in rooms(L) if q.piece == "tv")
        self.assertAlmostEqual(tv.x - L["meet_x"], SLATS["depth"])
        self.assertGreater(tv.y - TV["width"] / 2, L["bath2_wall"])
        self.assertLess(SLATS["count"] * SLATS["wide"], now("tv_wall"))


    def test_the_pictures_fit(self):
        places, size = pictures(L), {q["name"]: q["size"] for q in PICTURES}
        self.assertEqual(set(places), set(size))
        x = [places[f"big office {k}"][0] for k in (1, 2, 3)]
        self.assertEqual([b - a for a, b in zip(x, x[1:])], [56 + 4, 56 + 4])                      # told, left to right
        self.assertGreater(L["door"][0] - x[2] - 28, 50)
        self.assertEqual([places[f"big office {k}"][2] for k in (1, 2, 3)], [155] * 3)              # told
        self.assertEqual(places["small office"][2], 155)                                           # told
        wide = size["hallway"][0] / 2
        self.assertGreater(places["hallway"][0] - wide, L["b1d"][1] + 2)                           # beside the casing
        self.assertLess(places["hallway"][0] + wide, L["mx_e"] - 2)
        desk_top = DESK["high"] + RISER["high"] + MONITOR["high"]
        self.assertGreater(places["office for three"][2] - size["office for three"][1] / 2, desk_top)
        self.assertEqual(places["small office"][0], sum(L["door"]) / 2)
        for name, (_, _, z, _) in places.items():
            self.assertLess(z + size[name][1] / 2, CEILING - 30, name)


    def test_the_server_room_fits(self):
        place, r = server_room(L), SERVER_RACK
        self.assertEqual((r["units"], place["rack"][3] - place["rack"][1]), (18, 60))              # told
        self.assertEqual(sum(units for _, units in SERVER_UNITS), r["units"])
        self.assertEqual(sum(2 for kind, _ in SERVER_UNITS if kind == "computers"), 4)             # told
        self.assertLessEqual(r["first"] + r["units"] * r["unit"], r["high"])
        door = next(d for d in openings(L) if d["name"] == "WC")
        self.assertEqual((door["to"], door["hinge"]), (-1, 0))                                     # inwards, as found
        for name in ("rack", "unit"):
            x0, y0, x1, y1 = place[name]
            self.assertGreater(x0, L["x_wc"])
            self.assertLess(x1, L["x_wc_e"])
            self.assertGreater(y0, 34)
            self.assertLess(y1, door["clear"][0] - 6.5)                                            # the handle of the open door
        self.assertLess(place["unit"][2], place["rack"][0])

    def test_the_grille_and_the_carpet_fit(self):
        door = next(d for d in openings(L) if d["name"] == "WC")
        self.assertLess(GRILLE["width"] + 10, door["clear"][1] - door["clear"][0])
        self.assertLess(GRILLE["low"] + GRILLE["high"], 97)                                        # under the handle
        self.assertGreater(GLASS_WALL["under"], CARPET["high"] + 0.1)                              # its door passes the metal strip


class DrawingsAreReadRight(unittest.TestCase):
    def test_shapes(self):
        drawing = """<svg xmlns="http://www.w3.org/2000/svg"><!-- a word --><g transform="translate(1 2) scale(0.5)">
            <path fill="#111111" d="M0 0H10V10H0V0ZM2 2V8H8V2H2ZM20 0L22 0L22 2L20 2Z"/>
            <circle fill="#222222" cx="21" cy="1" r="4" transform="rotate(180 21 1)"/></g></svg>"""
        square, dot = svg.shapes(io.StringIO(drawing))
        self.assertEqual((square[0], dot[0]), ("#111111", "#222222"))
        self.assertEqual(len(square[1]), 2)                                 # the part under the dot is left out
        self.assertEqual(square[1][0], [(1, 2), (6, 2), (6, 7), (1, 7)])
        self.assertTrue(svg.filled((1.5, 2.5), square[1]))
        self.assertFalse(svg.filled((3.5, 4.5), square[1]))                 # the hole stays open
        self.assertAlmostEqual(max(x for x, _ in dot[1][0]), 13.5)


if __name__ == "__main__":
    unittest.main()
