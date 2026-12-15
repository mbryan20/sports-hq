"""War Room "Reversed: why" labels and the "What drives it" section (job rules 3d and 3f; the decision reset Michael approved
Nov 28). The labels are plain Python; the section's numbers come from model.js under Node (skipped when Node isn't there)."""
import copy
import unittest

from tests.test_warroom_revamp import HALF, league, run_js
from warroom.build import MAX_CHANGES, change_log, list_changes


def claim(sid, bid, drop="d1", drop_id="d1"):
    return {"sleeper_id": sid, "name": sid, "bid": bid, "drop": drop, "drop_id": drop_id}


def posted(*claims, week=15, cut_week=14, team="Cut", status="on waivers"):
    return {"week": week, "cut": {"week": cut_week, "team": team, "freed_status": status}, "claim_list": list(claims), "data_as_of": "now"}


def data(**over):
    d = {"me": 1, "rules": {"reserve": 5}, "P": {s: {"n": s.upper(), "pw": [10, 10], "si": "", "inj": ""} for s in ("a", "b", "d1", "mine")},
         "teams": {"1": {"n": "me", "faab": 10, "roster": ["d1", "mine"]}, "2": {"n": "rival", "faab": 3, "roster": []}}}
    d.update(over)
    return d


class ReversedWhy(unittest.TestCase):
    def test_same_list_says_nothing(self):
        self.assertEqual(list_changes(posted(claim("a", 1)), posted(claim("a", 1)), data(), data()), [])

    def test_a_change_with_no_news_says_keep_it(self):
        got = list_changes(posted(claim("a", 1)), posted(claim("a", 0)), data(), data())
        self.assertEqual([(c["name"], c["was"], c["now"], c["news"]) for c in got], [("A", "$1, drop d1", "$0, drop d1", False)])
        self.assertIn("keep the claim you have", got[0]["why"])

    def test_added_removed_and_new_drop_are_all_changes(self):
        old = posted(claim("a", 1), claim("b", 0))
        new = posted(claim("a", 1, "D2", "d2"), claim("mine", 0))
        self.assertEqual([(c["name"], c["was"], c["now"]) for c in list_changes(old, new, data(), data())],
                         [("A", "$1, drop d1", "$1, drop D2"), ("B", "$0, drop d1", "no claim"), ("MINE", "no claim", "$0, drop d1")])

    def test_each_kind_of_news_is_named(self):
        old, new = posted(claim("a", 1)), posted(claim("a", 2))
        def why(change):
            d = copy.deepcopy(data())
            change(d)
            got = list_changes(old, new, data(), d)
            self.assertTrue(got[0]["news"])
            return got[0]["why"]
        self.assertIn("A's tag went from none to Questionable", why(lambda d: d["P"]["a"].update(si="Questionable")))
        self.assertIn("A's projection went from 10 to 12", why(lambda d: d["P"]["a"].update(pw=[12, 10])))
        self.assertIn("MINE is now Out", why(lambda d: d["P"]["mine"].update(si="Out")))
        self.assertIn("FAAB changed (rival $3 to $0)", why(lambda d: d["teams"]["2"].update(faab=0)))
        self.assertIn("your roster changed (added B)", why(lambda d: d["teams"]["1"]["roster"].append("b")))
        self.assertIn("your War Room rules changed", why(lambda d: d["rules"].update(reserve=0)))

    def test_small_projection_moves_are_not_news(self):
        d = data()
        d["P"]["a"]["pw"] = [11, 10]
        self.assertFalse(list_changes(posted(claim("a", 1)), posted(claim("a", 2)), data(), d)[0]["news"])

    def test_a_different_cut_team_is_news(self):
        got = list_changes(posted(claim("a", 1), team="X"), posted(claim("b", 1), team="Y"), data(), data())
        self.assertIn("the cut team changed from X to Y", got[0]["why"])

    def test_another_week_or_a_finished_run_is_not_a_reversal(self):
        old = posted(claim("a", 1))
        self.assertEqual(list_changes(old, posted(claim("b", 1), week=16, cut_week=15), data(), data()), [])
        self.assertEqual(list_changes(old, posted(claim("b", 1), cut_week=15), data(), data()), [])   # a new cut, same week number
        self.assertEqual(list_changes(old, posted(status="cleared"), data(), data()), [])
        self.assertEqual(list_changes({}, posted(claim("a", 1)), {}, data()), [])           # the first build ever

    def test_log_keeps_this_runs_changes_and_forgets_last_weeks(self):
        before = data(changes=[{"name": "OLD", "cut_week": 13}, {"name": "KEPT", "cut_week": 14}])
        got = change_log(posted(claim("a", 1)), posted(claim("a", 0)), before, data())
        self.assertEqual([c["name"] for c in got], ["KEPT", "A"])
        self.assertEqual(got[1]["asof"], "now")
        same = change_log(posted(claim("a", 0)), posted(claim("a", 0)), before, data())
        self.assertEqual([c["name"] for c in same], ["KEPT"])                              # a quiet build adds nothing
        self.assertEqual(change_log(posted(claim("a", 1)), posted(status="cleared"), before, data()), [])
        many = data(changes=[{"name": str(i), "cut_week": 14} for i in range(30)])
        self.assertEqual(len(change_log(posted(claim("a", 1)), posted(claim("a", 0)), many, data())), MAX_CHANGES)


def waivers():
    """Two stars on waivers, one rival with $10 who always claims and bids half his money."""
    players = {"bench1": {"own": 1, "pw": [1] * 4}, "bench2": {"own": 1, "pw": [1] * 4},
               "star": {"p": "WR", "pw": [25] * 4}, "good": {"p": "WR", "pw": [18] * 4}}
    for s in ("bench1", "bench2"):
        players[s]["p"] = "WR"
    D = league(players, roster=["bench1", "bench2"], model=HALF, ladder={"lo": [1.0], "hi": []})
    D["teams"]["9"] = {"n": "cut", "faab": 0, "roster": ["star", "good"]}
    D["cut"] = {"roster": 9, "week": 8, "confirmed": True, "freed_status": "on waivers"}
    return D


RUN = "S.sims = 1000; computeBase(); const rows = candidates(); decideAll(rows);"


class WhatDrivesIt(unittest.TestCase):
    def test_more_money_never_looks_worse_and_the_total_is_right(self):
        p = run_js(waivers(), f"(() => {{ {RUN} return moneyPlans(rows, 1000); }})()")
        self.assertEqual(sorted(x["s"] for x in p["players"]), ["good", "star"])
        self.assertEqual(len({x["drop"] for x in p["players"]}), 2)                        # each claim needs its own drop
        for e in p["best"]:
            self.assertEqual(sum(e["bids"]), e["total"])
            self.assertLessEqual(e["total"], 10)
            self.assertLessEqual(max(e["bids"]), 3)                                        # his big-bid cap holds here too

    def test_it_changes_no_setting_and_no_bid(self):
        got = run_js(waivers(), f"(() => {{ {RUN} const snap = () => JSON.stringify([S, RULES, HC, BASE.sim[ME]]); const a = snap();"
                                " const bids = JSON.stringify(claimList(rows)); moneyPlans(rows, 500); const d = drivers(500);"
                                " return [a === snap(), bids === JSON.stringify(claimList(rows)), d.rows.length, d.now.top2 > 0]; })()")
        self.assertEqual(got, [True, True, 7, True])

    def test_a_better_lineup_helps_and_a_worse_one_hurts(self):
        D = waivers()
        D["teams"]["2"]["roster"] = ["r1"]
        D["P"]["r1"] = {**D["P"]["bench1"], "n": "r1", "own": 2, "pw": [5] * 4}
        D["teams"]["3"] = {"n": "third", "faab": 0, "roster": ["r2"]}
        D["P"]["r2"] = {**D["P"]["bench1"], "n": "r2", "own": 3, "pw": [5] * 4}
        d = run_js(D, "(() => { S.sims = 2000; computeBase(); return drivers(2000); })()")
        row = next(r for r in d["rows"] if r["name"].startswith("What your lineup"))
        self.assertLess(row["lo"]["top2"], row["hi"]["top2"])
        self.assertGreater(row["lo"]["cut"], row["hi"]["cut"])
        self.assertEqual([r["move"] for r in d["rows"]], sorted((r["move"] for r in d["rows"]), reverse=True))

    def test_lost_bids_name_the_real_winner(self):
        D = waivers()
        D["hist"] = [{"leg": 7, "sid": "star", "p": "WR", "win": 2, "bid": 8, "bids": [[2, 8], [1, 1]], "pct": []},
                     {"leg": 7, "sid": "good", "p": "WR", "win": 1, "bid": 0, "bids": [[2, 1], [1, 0]], "pct": []},    # he won: the $1 claim failed
                     {"leg": 4, "sid": "star", "p": "WR", "win": 2, "bid": 3, "bids": [[2, 3], [1, 0]], "pct": []},
                     {"leg": 6, "sid": "good", "p": "WR", "win": 2, "bid": 2, "bids": [[2, 2]], "pct": []}]
        self.assertEqual(run_js(D, "myLostBids()"), [{"leg": 7, "sid": "star", "mine": 1, "won": 8, "by": "2"}])


if __name__ == "__main__":
    unittest.main()
