"""The plan must give back the measured sizes. Run: python3 -m unittest"""
import unittest
from office.sizes import BLOCK, CEILING, FILLER, FRIDGE, GLASS_WALL, SIZES, TAPE, UNITS, UPPER, glass_wall, kitchen, layout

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


if __name__ == "__main__":
    unittest.main()
