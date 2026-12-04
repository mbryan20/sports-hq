import json, sys, tempfile, unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "picks"))
from pp import game_log as G  # noqa: E402

NOW = datetime(2026, 12, 5, 15, 0, tzinfo=timezone.utc)


def event(i, state="pre", kick="2026-12-05T17:00Z", spread=-3.0, ml=("-150", "+130"), score=("0", "0"), status=None,
          ids=("1", "2"), abbr=("AAA", "BBB"), opn=None, neutral=False, typ=2, week=14):
    """One ESPN scoreboard event; ids/abbr/score are (home, away)."""
    odds = [] if spread is None else [{"spread": spread, "overUnder": 50.5, "provider": {"name": "DK"},
            "moneyline": {"home": {"close": {"odds": ml[0]}}, "away": {"close": {"odds": ml[1]}}},
            "pointSpread": {"home": {"open": {"line": opn}}} if opn else {}}]
    return {"id": i, "date": kick, "season": {"year": 2026, "type": typ}, "week": {"number": week}, "competitions": [{
        "neutralSite": neutral, "odds": odds,
        "status": {"type": {"state": state, "completed": state == "post" and status is None, "name": status or "x"}},
        "competitors": [{"homeAway": s, "score": score[k], "team": {"id": ids[k], "abbreviation": abbr[k], "location": abbr[k] + " U"}}
                        for k, s in enumerate(("home", "away"))]}]}


CFB = {"season": 2026, "avg": {"ppa": [0.1, 0.0], "sr": [0.4, 0.0], "pts": [27.0, 1.0]},
       "points": {"a": 0.0, "b_ppa": 0.0, "b_sr": 0.0, "b_pts": 1.0, "b_loc": 0.0, "sd": 11.0, "rho": 0.0},
       "teams": {"1": {"ppa": [0, 0], "sr": [0, 0], "pts": [7, -7]}, "2": {"ppa": [0, 0], "sr": [0, 0], "pts": [0, 0]}}}
NFL = {"season": 2026, "margin": {"a": 2.0, "k_epa": 40.0, "k_sr": 0.0},
       "teams": {"AAA": {"epa": [0.1, 0.0], "sr": [0, 0]}, "BBB": {"epa": [0.0, 0.0], "sr": [0, 0]}}}


class GameLog(unittest.TestCase):
    def setUp(self):
        self.log = Path(tempfile.mkdtemp())
        self.cfb, self.nfl = [event("10")], []
        self.asked = []

    def get(self, lg, season=None, typ=None, week=None):
        self.asked.append((lg, typ, week))
        return {"events": self.cfb if lg == "cfb" else self.nfl} if week in (None, 14) and typ in (None, 2) else {"events": []}

    def scan(self, now=NOW):
        return G.scan(now, self.log, self.get, {"cfb": CFB, "nfl": NFL})

    def row(self, i="10", f="2026-cfb-w14"):
        return json.loads((self.log / f"{f}.json").read_text())["games"][i]

    def test_logs_both_chances_then_the_result(self):
        self.scan()
        r = self.row()
        self.assertEqual((r["away"], r["home"], r["spread"]), ("BBB U", "AAA U", -3.0))
        self.assertAlmostEqual(r["market"], 0.58, places=2)
        self.assertEqual(r["model_margin"], 16.0)  # 7 offense + 7 defense + 2 x 1 home edge
        self.assertGreater(r["model"], 0.8)
        self.cfb = [event("10", "post", score=("21", "24"), spread=None)]
        self.scan()
        r = self.row()
        self.assertEqual((r["home_score"], r["away_score"], r["spread"]), (21, 24, -3.0))
        s = G.summary(self.log)["cfb"]
        self.assertEqual((s["n"], s["model_right"], s["market_right"]), (1, 0, 0))

    def test_line_moves_until_kickoff_and_then_freezes(self):
        self.scan()
        self.cfb = [event("10", spread=-6.5, ml=("-250", "+200"))]
        self.scan()
        self.assertEqual((self.row()["spread"], self.row()["open"]), (-6.5, -3.0))
        self.cfb = [event("10", "in", spread=14.0, ml=("+900", "-2000"), score=("0", "21"))]  # live odds never count
        self.scan()
        self.assertEqual(self.row()["spread"], -6.5)
        self.assertNotIn("home_score", self.row())

    def test_game_never_seen_before_kickoff_is_left_out(self):
        self.cfb = [event("10", "post", score=("21", "24"))]
        self.scan()
        self.assertFalse((self.log / "2026-cfb-w14.json").exists())

    def test_undecided_bowl_teams_wait(self):
        self.cfb = [event("10", abbr=("TBD", "TBD"))]
        self.scan()
        self.assertFalse((self.log / "2026-cfb-w14.json").exists())

    def test_no_line_yet_still_logs_the_model(self):
        self.cfb = [event("10", spread=None)]
        self.scan()
        self.assertNotIn("market", self.row())
        self.assertIn("model", self.row())

    def test_unrated_team_and_other_season_log_the_market_only(self):
        self.cfb = [event("10", ids=("1", "99"))]
        self.scan()
        self.assertNotIn("model", self.row())
        self.cfb = [event("11")]
        G.scan(NOW, self.log, self.get, {"cfb": {**CFB, "season": 2025}, "nfl": NFL})
        self.assertNotIn("model", self.row("11"))

    def test_nfl_formula_and_names(self):
        self.nfl = [event("20")]
        self.scan()
        r = self.row("20", "2026-nfl-w14")
        self.assertEqual((r["home"], r["away"], r["model_margin"]), ("AAA", "BBB", 6.0))  # 2 home + 40 x 0.1

    def test_flipped_neutral_opener_is_turned_round(self):
        self.cfb = [event("10", spread=-14.0, opn="+11.5", neutral=True), event("11", spread=-4.5, opn="-7.5")]
        self.scan()
        self.assertEqual((self.row()["open"], self.row("11")["open"]), (-11.5, -7.5))

    def test_postponed_game_is_not_graded_or_chased(self):
        self.scan()
        self.cfb = [event("10", "post", status="STATUS_POSTPONED")]
        self.scan()
        self.assertTrue(self.row()["off"])
        self.assertEqual(G.open_weeks("cfb", NOW, self.log), set())
        self.cfb = [event("10")]
        self.scan()
        self.assertNotIn("off", self.row())

    def test_ungraded_week_is_read_again_after_espn_moves_on(self):
        self.scan()
        self.cfb, self.asked = [event("12", typ=3, week=1, kick="2026-12-20T17:00Z")], []
        self.scan(NOW + timedelta(days=2))
        self.assertIn(("cfb", 2, 14), self.asked)
        self.assertIn(("cfb", 3, 1), self.asked)
        self.assertEqual(G.open_weeks("cfb", NOW + timedelta(days=30), self.log), set())  # given up after 10 days

    def test_espn_down_for_one_league_keeps_the_other(self):
        self.nfl = [event("20")]

        def get(lg, *a):
            if lg == "cfb":
                raise OSError("down")
            return self.get(lg, *a)
        self.assertEqual(G.scan(NOW, self.log, get, {"cfb": CFB, "nfl": NFL}), {"2026-nfl-w14": 1})

    def test_due(self):
        self.assertTrue(G.due(NOW, self.log))
        self.scan()
        self.assertFalse(G.due(NOW + timedelta(minutes=30), self.log))   # kickoff 17:00, still 90 min away
        self.assertTrue(G.due(NOW + timedelta(minutes=62), self.log))    # 58 min before kickoff: an hourly run's last chance
        self.assertFalse(G.due(NOW + timedelta(minutes=10), self.log))
        self.assertTrue(G.due(NOW + timedelta(hours=3), self.log))

    def test_title_game_is_read_when_espn_shows_no_week(self):
        self.cfb = []
        self.scan(datetime(2027, 1, 20, tzinfo=timezone.utc))
        self.assertIn(("cfb", 3, 1), self.asked)

    def test_a_stopped_scan_is_not_retried_every_pass(self):
        def get(*a):
            raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            G.scan(NOW, self.log, get, {"cfb": CFB, "nfl": NFL})
        self.assertFalse(G.due(NOW + timedelta(minutes=10), self.log))

    def test_tie_and_missing_chance_do_not_count(self):
        self.scan()
        self.cfb = [event("10", "post", score=("20", "20"), spread=None)]
        self.scan()
        self.assertEqual(G.summary(self.log), {})


if __name__ == "__main__":
    unittest.main()
