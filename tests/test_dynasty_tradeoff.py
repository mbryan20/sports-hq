"""Rule 17 (fantasy-rules.md; issues #6 and #8, Nov 17/19): in a dynasty league every add/drop line shows the
long-term trade-off (dynasty value of the add vs the drop), not just this season's points. Michael, Nov 19, on
"Add Malik Washington ... for Treylon Burks": "no dynasty analysis or trade-off presented." Code: shq/waivers.py."""
import os
import unittest

os.environ["DRY_RUN"] = "1"

from shq import waivers


def pl(name, val):
    return {"id": name, "name": name, "positions": ["WR"], "val": val, "team": "MIA"}


class DynastyTradeoff(unittest.TestCase):
    def test_gain(self):
        self.assertIn("you gain long-term value", waivers.dynasty_text(pl("Malik Washington", 1190), pl("Treylon Burks", 300)))

    def test_even(self):
        t = waivers.dynasty_text(pl("A", 1000), pl("B", 900))
        self.assertIn("about even long term", t)
        self.assertIn("+100", t)

    def test_gives_up_value(self):
        t = waivers.dynasty_text(pl("Vet", 400), pl("Young WR", 2400))
        self.assertIn("you give up long-term value", t)
        self.assertIn("-2,000", t)

    def test_line_shows_it_only_in_dynasty(self):
        base = {"fa": dict(pl("Malik Washington", 1190), ppg=9.9, proj=9.9), "drop": dict(pl("Treylon Burks", 300), ppg=3.0),
                "depth": "WR6", "gain": 0, "window": 2.0, "weeks": 4, "role": None, "cuff": None, "bid": None}
        self.assertIn("Dynasty: value 1,190 vs Treylon Burks 300 (+890)", waivers.line(dict(base, dynasty=True)))
        self.assertNotIn("Dynasty:", waivers.line(dict(base, dynasty=False)))


if __name__ == "__main__":
    unittest.main()
