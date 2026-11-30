import json, pathlib, sys, tempfile, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "picks"))
from pp import recap  # noqa: E402


def pm(week, bto_net, yahoo_rec, standings, picks=()):
    return {"week": week, "standings": standings, "pools": {
        "bto": {"card": {"picks": [{"x": 1}], "record": "1-0", "net": bto_net + 100},
                "entered": {"picks": list(picks), "record": "1-0", "net": bto_net}},
        "yahoo": {"card": {"picks": [{"x": 1}], "record": yahoo_rec, "net": 0},
                  "entered": {"picks": [{"x": 1}], "record": yahoo_rec, "net": 0}}}}


class RecapTest(unittest.TestCase):
    def setUp(self):
        self.d = pathlib.Path(tempfile.mkdtemp())
        (self.d / "data" / "postmortem").mkdir(parents=True)
        (self.d / "data" / "model_log").mkdir(parents=True)
        win = {"key": "A@B", "game": "A @ B", "pick": "B -3", "wager": "$500", "result": 1.0}
        for w, d in ((8, pm(8, -200, "12-13", {"bto": "$2,620 (Week 8 -$200), #20 of 49", "yahoo": "120 pts, 4th of 14"})),
                     (9, pm(9, 700, "15-10", {"bto": "$3,320, #18 of 49", "yahoo": "135 pts, 8th of 14"}, [win]))):
            (self.d / "data" / "postmortem" / f"2026-w{w:02d}.json").write_text(json.dumps(d))

    def test_balances_rebuild_from_first_standing_and_entered_nets(self):
        got = recap.build(self.d, result_fn=lambda wk, g: {"b": 10, "a": 3})
        self.assertEqual([p[:2] for p in got["pools"]["bto"]["series"]][:3], [[7, 2820.0], [8, 2620.0], [9, 3320.0]])
        self.assertEqual([p[:2] for p in got["pools"]["yahoo"]["series"]], [[7, 108.0], [8, 120.0], [9, 135.0]])

    def test_best_call_carries_money_and_cover_margin(self):
        got = recap.build(self.d, result_fn=lambda wk, g: {"b": 10, "a": 3})
        best = got["pools"]["bto"]["best"][0]
        self.assertEqual((best["amount"], best["margin"], best["week"]), (500.0, 4.0, 9))

    def test_card_vs_entry_and_money(self):
        got = recap.build(self.d, result_fn=lambda wk, g: None)
        v = got["pools"]["bto"]["card_vs_entry"]
        self.assertEqual((v["better"], v["diff"]), (1, 100))  # week 8 has no entered BTO picks, so it is skipped
        self.assertEqual(got["pools"]["bto"]["money"]["net"], -75)
        self.assertIsNone(got["pools"]["yahoo"]["money"]["net"])
        self.assertEqual(got["pools"]["yahoo"]["finish"]["rank"], (8, 14))
        self.assertIn("Yahoo 8th of 14 after week 9", got["headline"]["sentence"])


if __name__ == "__main__":
    unittest.main()
