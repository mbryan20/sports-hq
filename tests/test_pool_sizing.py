"""CFP/BTO bet sizing by expected prize (Nov 27): real weeks left, prize tables, rival habits from the anonymous
profile, the keep-the-posted-size rule (7%) and the lock guard."""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

os.environ["DRY_RUN"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "picks"))

try:
    import numpy as np
    from pp import pools as P, cards as C
    HAVE_NP = True
except ImportError:
    HAVE_NP = False

CT = ZoneInfo("America/Chicago")


@unittest.skipUnless(HAVE_NP, "needs numpy")
class WeeksAndKeep(unittest.TestCase):
    def test_weeks_left(self):
        self.assertEqual(P.weeks_left_for("cfp", 13), 2)
        self.assertEqual(P.weeks_left_for("cfp", 14), 1)
        self.assertEqual(P.weeks_left_for("cfp", 15), 1)
        self.assertEqual(P.weeks_left_for("bto", 13), 4)
        self.assertEqual([P.weeks_left_for("bto", w) for w in (16, 17)], [2, 1])  # BTO was off in CFBD week 15

    def test_keep_within_margin_flip_beyond(self):
        t = [{"k": "a", "ev": 100.0}, {"k": "b", "ev": 106.0}, {"k": "c", "ev": 110.0}]
        key = lambda r: r["k"]
        self.assertEqual(P.keep_or_best(t[:2], t[1], "a", key)["k"], "a")       # 6% better: keep
        self.assertEqual(P.keep_or_best(t, t[2], "a", key)["k"], "c")           # 10% better: change
        self.assertEqual(P.keep_or_best(t, t[2], "a", key, margin=float("inf"))["k"], "a")   # locked
        self.assertEqual(P.keep_or_best(t, t[2], None, key)["k"], "c")
        self.assertEqual(P.keep_or_best(t, t[2], "zz", key)["k"], "c")          # posted size not in table
        z = [{"k": "a", "ev": 0.0}, {"k": "c", "ev": 5.0}]
        self.assertEqual(P.keep_or_best(z, z[1], "a", key, margin=float("inf"))["k"], "a")   # locked, zero EV

    def test_no_ev_rows_never_kept(self):
        t = [{"k": "a", "p_first": 0.1}, {"k": "b", "p_first": 0.2}]
        self.assertEqual(P.keep_or_best(t, t[1], "a", lambda r: r["k"])["k"], "b")


@unittest.skipUnless(HAVE_NP, "needs numpy")
class Plans(unittest.TestCase):
    FIELD = [30000, 25000, 20000, 15000, 12000, 9000]

    def test_cfp_plan_with_prizes(self):
        best, table = P.cfp_plan(14000, self.FIELD, [0.55], weeks_left=2, rebuy_ok=False,
                                 payouts=[300, 100, 50], opp_profile={"wager_share_quantiles": {"p10": 0.5, "p50": 0.75, "p90": 1.0},
                                                                     "bets_per_week_mean": 4.85})
        self.assertEqual(len(table), 5)                                       # 1 side x 5 sizes
        self.assertTrue(all({"ev", "p_paid", "later"} <= set(r) for r in table))
        self.assertEqual(best["ev"], max(r["ev"] for r in table))
        self.assertGreater(best["ev"], 0)

    def test_cfp_plan_without_prizes_is_unchanged_shape(self):
        best, table = P.cfp_plan(14000, self.FIELD, [0.55], weeks_left=1, rebuy_ok=False)
        self.assertNotIn("ev", best)
        self.assertEqual(best["p_first"], max(r["p_first"] for r in table))

    def test_profile_rivals_bet_within_rules(self):
        wk = P.cfp_opp_week_from({"wager_share_quantiles": {"p10": 0.5, "p50": 0.75, "p90": 1.0}, "bets_per_week_mean": 4.85})
        bal = np.full((2000, 3), 10000.0)
        out = wk(bal, np.random.default_rng(1))
        self.assertTrue((out >= 0).all() and (out <= 20000).all())
        self.assertIs(P.cfp_opp_week_from({}), P.cfp_opp_week)

    def test_bto_plan_with_pot_and_keep(self):
        # allow_all_in=True (his typed yes) keeps the old pure expected-prize choice
        best, table = P.bto_plan(9200, [12200, 11000, 10000, 9000, 8000], [0.55, 0.52, 0.6], "normal", 3, pot=3675,
                                 allow_all_in=True)
        self.assertTrue(all("ev" in r and r["later"] in ("cautious", "all-in") for r in table))
        self.assertFalse(any(r["needs_yes"] for r in table))
        self.assertEqual(best["ev"], max(r["ev"] for r in table))
        worst = min(table, key=lambda r: r["ev"])
        kept, _ = P.bto_plan(9200, [12200, 11000, 10000, 9000, 8000], [0.55, 0.52, 0.6], "normal", 3, pot=3675,
                             keep=(worst["frac"], worst["split"]), allow_all_in=True)
        expect = worst if worst["ev"] * 1.07 >= best["ev"] else best
        self.assertEqual((kept["frac"], kept["split"]), (expect["frac"], expect["split"]))

    def test_bto_no_all_in_without_his_yes(self):
        """Rule 3c (Nov 28): week 13 bet all $9,200, went 1-3. Without his yes the card never picks 100%, never
        assumes all-in later, and never keeps a posted 100%; the 100% rows stay in the table for the side-by-side."""
        args = (9200, [12200, 11000, 10000, 9000, 8000], [0.55, 0.52, 0.6], "normal", 3)
        best, table = P.bto_plan(*args, pot=3675)
        self.assertLess(best["frac"], 1.0)
        self.assertTrue(all(r["later"] == "cautious" for r in table if not r["needs_yes"]))
        self.assertTrue(all(r["needs_yes"] == (r["frac"] >= 1.0) for r in table))
        self.assertTrue(any(r["needs_yes"] for r in table))
        kept, _ = P.bto_plan(*args, pot=3675, keep=(1.0, "equal"))
        self.assertLess(kept["frac"], 1.0)
        # One Bet mode: the rules force 100%, so nothing is gated
        best1, table1 = P.bto_plan(3680, [15800, 9000, 8000], [0.55], "one", 3, pot=3675)
        self.assertEqual(best1["frac"], 1.0)
        self.assertFalse(any(r["needs_yes"] for r in table1))

    def test_all_in_note_and_flag_file(self):
        t = [{"frac": 1.0, "split": "equal", "ev": 335.0, "p_top12": 0.52, "needs_yes": True},
             {"frac": 0.5, "split": "equal", "ev": 120.0, "p_top12": 0.40, "needs_yes": False}]
        n = C.all_in_note(t[1], t, 9200, "normal", False)
        self.assertEqual(len(n), 1)
        self.assertIn("Not all-in without your yes", n[0])
        self.assertIn("$9,200", n[0])
        self.assertIn("50%", n[0])
        self.assertNotIn("every week after", n[0])
        t[0]["later"] = "all-in"
        self.assertIn("this week and every week after", C.all_in_note(t[1], t, 9200, "normal", False)[0])
        self.assertIn("One Bet mode", C.all_in_note(t[0], t, 3680, "one", False)[0])
        self.assertTrue(C.BTO_GOAL.startswith("Goal: "))
        with tempfile.TemporaryDirectory() as d:
            old = C.ROOT
            C.ROOT = Path(d)
            try:
                self.assertFalse(C.all_in_ok("bto", 14))                  # no file: never all-in
                (Path(d) / "data").mkdir()
                (Path(d) / "data/all_in_ok.json").write_text(json.dumps({"bto": [14]}))
                self.assertTrue(C.all_in_ok("bto", 14))
                self.assertFalse(C.all_in_ok("bto", 15))                  # a yes is for one week only
                (Path(d) / "data/all_in_ok.json").write_text("not json")
                self.assertFalse(C.all_in_ok("bto", 14))
            finally:
                C.ROOT = old


@unittest.skipUnless(HAVE_NP, "needs numpy")
class CardHelpers(unittest.TestCase):
    T = [{"bets": 2, "frac": 1.0, "rebuy": False, "p_first": 0.05, "p_top3": 0.2, "ev": 160.0, "p_paid": 0.6},
         {"bets": 1, "frac": 1.0, "rebuy": False, "p_first": 0.09, "p_top3": 0.28, "ev": 176.0, "p_paid": 0.3},
         {"bets": 1, "frac": 0.75, "rebuy": False, "p_first": 0.07, "p_top3": 0.25, "ev": 150.0, "p_paid": 0.4}]

    def test_legal_plans_rank_by_prize_and_keep(self):
        best, alt = C.cfp_legal_plans(self.T, 23808, 11904)
        self.assertEqual((best["bets"], best["frac"]), (1, 1.0))
        best, _ = C.cfp_legal_plans(self.T, 23808, 11904, keep=(2, 1.0))           # 10% better: change
        self.assertEqual(best["bets"], 1)
        best, _ = C.cfp_legal_plans(self.T, 23808, 11904, keep=(2, 1.0), locked=True)
        self.assertEqual(best["bets"], 2)
        note = C.sizing_note(best, self.T, lambda r: f"{r['bets']} bet(s)", lambda r: (r["bets"], r["frac"]), locked=True)
        self.assertIn("locked", note)

    def _published(self, d, pool, rows):
        p = Path(d) / f"data/published/{C.YEAR}-w13-{pool}.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(rows))

    def test_posted_size_and_lock(self):
        with tempfile.TemporaryDirectory() as d:
            old = C.ROOT
            C.ROOT = Path(d)
            try:
                self.assertIsNone(C.posted_size(13, "cfp", 23808, [0.5, 1.0]))
                self._published(d, "cfp", {"A@B": {"wager": "11,904"}, "C@D": {"wager": "11,904"}})
                self.assertEqual(C.posted_size(13, "cfp", 23808, [0.5, 0.75, 1.0]), (2, 1.0, "equal"))
                self._published(d, "bto", {"A@B": {"wager": "$1,840"}, "C@D": {"wager": "$3,680"}})
                self.assertEqual(C.posted_size(13, "bto", 5520, [0.5, 1.0]), (2, 1.0, "lean"))
                self.assertIsNone(C.posted_size(13, "bto", 20000, [0.5, 1.0]))   # 28% matches no size tried
                self._published(d, "bto", {k: {"wager": f"${w:,}"} for k, w in zip("ABCD", (1890, 1890, 1900, 1900))})
                self.assertEqual(C.posted_size(13, "bto", 7580, [0.5, 1.0]), (4, 1.0, "equal"))   # $10 rounding
                c = {"games": [{"away": "A", "home": "B", "kick": "Fri 11/27 11:00 AM CT"},
                               {"away": "X", "home": "Y", "kick": "Thu 11/26 7:00 PM CT"}]}
                self.assertFalse(C.cfp_locked(c, 13, datetime(2026, 11, 27, 10, 30, tzinfo=CT)))   # X@Y not posted
                self.assertTrue(C.cfp_locked(c, 13, datetime(2026, 11, 27, 11, 5, tzinfo=CT)))
                self.assertTrue(C.cfp_locked({**c, "deadline": "2026-11-27T09:00:00-06:00"}, 13,
                                             datetime(2026, 11, 27, 10, 0, tzinfo=CT)))
                # his saved picks (not the card) decide: saved only Saturday games -> still open Fri 11:05
                sat = {**c, "games": c["games"] + [{"away": "S", "home": "T", "kick": "Sat 11/28 2:30 PM CT"}],
                       "saved": {"bets": [{"key": "S@T"}]}}
                self.assertFalse(C.cfp_locked(sat, 13, datetime(2026, 11, 27, 11, 5, tzinfo=CT)))
            finally:
                C.ROOT = old

    def test_locked_cfp_card_is_held(self):
        with tempfile.TemporaryDirectory() as d:
            old = C.ROOT
            C.ROOT = Path(d)
            try:
                self._published(d, "cfp", {"A@B": {"wager": "11,904"}})
                posted = {"id": "cfp", "rows": [{"key": "A@B", "pick": "A +3", "pick_team": "A", "changed": True}],
                          "notes": ["n", "A @ B: Yahoo has B to win (60%); CFP takes A. Different questions: who wins vs who covers."]}
                (Path(d) / "data/cards.json").write_text(json.dumps({"meta": {"week": 13}, "cards": [posted]}))
                slate = {"cfp": {"games": [{"away": "A", "home": "B", "kick": "Fri 11/27 11:00 AM CT"}]}}
                fresh = [{"id": "cfp", "rows": [{"key": "X@Y", "pick": "X -14.5"}]}, {"id": "yahoo", "rows": []}]
                C.hold_locked(fresh, slate, 13, datetime(2026, 11, 27, 10, 0, tzinfo=CT))
                self.assertEqual(fresh[0]["rows"][0]["key"], "X@Y")                  # not locked yet: new card
                C.hold_locked(fresh, slate, 13, datetime(2026, 11, 27, 21, 0, tzinfo=CT))
                self.assertEqual(fresh[0]["rows"][0]["pick"], "A +3")                # locked: posted card kept
                self.assertNotIn("changed", fresh[0]["rows"][0])
                self.assertTrue(fresh[0]["status"].startswith("Locked"))
                self.assertEqual(fresh[0]["notes"], ["n"])                          # cross-pool note not doubled
                self.assertEqual(fresh[1]["id"], "yahoo")
            finally:
                C.ROOT = old

    def test_bto_card_is_held_once_a_saved_bet_kicked_off(self):
        with tempfile.TemporaryDirectory() as d:
            old = C.ROOT
            C.ROOT = Path(d)
            try:
                self._published(d, "bto", {"A@B": {"wager": "$600"}})
                posted = {"id": "bto", "rows": [{"key": "A@B", "pick": "A +3", "pick_team": "A"}], "notes": []}
                (Path(d) / "data/cards.json").write_text(json.dumps({"meta": {"week": 13}, "cards": [posted]}))
                games = [{"away": "A", "home": "B", "kick": "Thu 11/26 7:15 PM CT"},
                         {"away": "X", "home": "Y", "kick": "Sat 11/28 11:00 AM CT"}]
                at8 = datetime(2026, 11, 26, 20, 0, tzinfo=CT)

                def built(saved, now=at8):
                    fresh = [{"id": "bto", "rows": [{"key": "X@Y", "pick": "X -1"}]}]
                    C.hold_locked(fresh, {"bto": {"games": games, "saved": saved}}, 13, now)
                    return fresh[0]["rows"][0]["key"]
                bet = {"bets": [{"key": "A@B", "pick": "A +3", "wager": 600}]}
                self.assertEqual(built(bet), "A@B")                                     # his bet is under way: keep the card
                self.assertEqual(built(bet, at8.replace(hour=18)), "X@Y")               # not started: fresh card
                self.assertEqual(built({"read": "x", "bets": []}), "X@Y")               # nothing saved: the game is gone, re-pick
                self.assertEqual(built({"bets": [{"key": "X@Y"}]}), "X@Y")              # only a Saturday bet saved
                self.assertEqual(built({"unread": "signed out"}), "A@B")                # unknown: assume the posted card is in
            finally:
                C.ROOT = old


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(HAVE_NP, "needs numpy")
class PerRivalCfp(unittest.TestCase):
    """Nov 27 (Michael: optimize against who is left): each CFP rival can bet like their own history."""
    def test_each_rival_uses_own_shares(self):
        import numpy as np
        from pp import pools as P
        calls = []
        def fallback(opp, rng):
            calls.append(1)
            return opp.copy()
        wk = P.cfp_opp_week_each([([1.0], 1), None], fallback)
        opp = np.tile(np.array([1000.0, 500.0]), (2000, 1))
        out = wk(opp, np.random.default_rng(1))
        self.assertTrue(set(np.unique(out[:, 0])) <= {0.0, 2000.0})     # all-in on one side: doubles or busts
        self.assertTrue((out[:, 1] == 500.0).all())                      # None column keeps the fallback
        self.assertEqual(len(calls), 1)

    def test_plan_ignores_mismatched_list(self):
        from pp import pools as P
        a, _ = P.cfp_plan(20000, [30000, 10000], [0.55, 0.53], weeks_left=1, rebuy_ok=False, payouts=[100, 50])
        b, _ = P.cfp_plan(20000, [30000, 10000], [0.55, 0.53], weeks_left=1, rebuy_ok=False, payouts=[100, 50],
                          opp_each=[([1.0], 1)])
        self.assertEqual((a["bets"], a["frac"]), (b["bets"], b["frac"]))

    def test_private_match_by_balance(self):
        import json, tempfile
        from pathlib import Path
        from unittest import mock
        from pp import cards as C, opponents as O
        with tempfile.TemporaryDirectory() as d:
            Path(d, "opponent_report.json").write_text(json.dumps({"cfp": {"x": {"balance": 500, "fracs": [0.9], "bets_mean": 2},
                                                                           "y": {"balance": 700, "fracs": [0.5], "bets_mean": 4}}}))
            with mock.patch.object(O, "POOL_OPP_DIR", Path(d)):
                self.assertEqual(C.private_cfp_rivals([700, 0, 500, 123]), [([0.5], 4), ([0.9], 2), None])


@unittest.skipUnless(HAVE_NP, "needs numpy")
class RebuiltNote(unittest.TestCase):
    """Nov 27 (Michael: 'last year stats should be weighted very low, correct?'): the note says how much last season
    really counts instead of 'trust the betting odds'."""
    def test_says_weight_and_strength(self):
        from unittest import mock
        with mock.patch.object(C.M, "_ret", lambda y: {"Virginia": {"percentPPA": 0.06}, "VT": {"percentPPA": 0.7}}), \
             mock.patch.object(C.M, "ratings", lambda y, w: {"n_games": {"Virginia": 11}}):
            n = C.rebuilt_note([("VT", "Virginia Tech"), ("Virginia", "Virginia")], 13)
        self.assertIn("Virginia returned 6%", n)
        self.assertIn("21% of its rating", n)
        self.assertIn("53% strength", n)
        self.assertNotIn("Virginia Tech", n)
        self.assertNotIn("trust the betting odds", n)
