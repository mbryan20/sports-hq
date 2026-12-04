"""ESPN leagues from a compact snapshot: slot names, games, and an NBA injury swap push."""
import datetime as dt
import os
import unittest

os.environ["DRY_RUN"] = "1"

from shq import notify, run
from shq.leagues import EspnLeague

NOW = dt.datetime(2026, 10, 28, 22, 0, tzinfo=dt.timezone.utc)      # 5pm CT, inside the 2h window
TIP = dt.datetime(2026, 10, 28, 23, 30, tzinfo=dt.timezone.utc)      # 6:30pm CT


class Ctx:
    now, week = NOW, 8
    def pro_schedule(self, sport, season):
        return {1: {"abbrev": "ATL", "games": {9: [(TIP, 2, True)]}},
                2: {"abbrev": "BOS", "games": {9: [(TIP, 1, False)]}},
                3: {"abbrev": "CHI", "games": {}}}
    week_start = None
    def injuries(self, sport):
        return {}
    def injury_report(self, sport):
        return {"10": {"status": "Out", "name": "Out Guard", "team": "ATL", "date": NOW, "note": "Out Guard (knee) won't play.",
                       "url": "https://www.espn.com/nba/player/_/id/10"}}


def pl(pid, name, team, slot, elig, injury="ACTIVE"):
    return {"id": pid, "name": name, "pro_team": team, "eligible": elig, "pos": 1, "injury": injury,
            "proj": None, "owned": 50.0, "slot": slot}


SNAP = {"captured": "2026-10-28T14:00:00Z", "sport": "nba", "league_id": 1, "season": 2027, "league_name": "Test",
        "scoring_period": 9, "matchup_period": 2, "scoring_type": "H2H_CATEGORY", "team": {"id": 5, "name": "Me"},
        "opponent": "Them", "roster": [
            pl(10, "Out Guard", 1, 0, [0, 5, 11, 12, 13], "OUT"),
            pl(11, "Bench Guard", 2, 12, [0, 5, 11, 12, 13]),
            pl(12, "Idle Guard", 3, 12, [0, 5, 11, 12, 13]),
            pl(13, "Bench Center", 2, 12, [4, 11, 12, 13])],
        "free_agents": []}


class EspnSnapshot(unittest.TestCase):
    def setUp(self):
        import shq.espn_fantasy as ef
        ef.load_snapshot = lambda sport, lid: SNAP
        notify.sent.clear()
        run.push_once = lambda key, title, msg, **kw: notify.push(title, msg)

    def test_view_and_swap(self):
        lg = EspnLeague(Ctx(), {"name": "Test BB", "sport": "nba", "league_id": 1, "team_id": 5, "private": True})
        self.assertEqual([p["slot"] for p in lg.starters], ["PG"])
        self.assertEqual(len(lg.bench), 3)
        idle = next(p for p in lg.bench if p["name"] == "Idle Guard")
        self.assertTrue(idle["bye"])                       # no game today
        self.assertEqual(run.injury_watch(lg, NOW), ["suggested Out Guard -> Bench Guard"])
        self.assertIn("start Bench Guard", notify.sent[-1]["message"])

    def test_the_leagues_own_trade_deadline_beats_espns(self):
        # 3-Ball football (rule 23): trades closed Nov 25; ESPN's settings say Dec 18 and the page still offered trades
        from shq.config import LEAGUES
        cfg = {"name": "Test BB", "sport": "nba", "league_id": 1, "team_id": 5, "private": True}
        ctx = Ctx()
        ctx.now = dt.datetime(2026, 12, 4, 17, 0, tzinfo=dt.timezone.utc)
        import shq.espn_fantasy as ef
        ef.load_snapshot = lambda sport, lid: {**SNAP, "trade_deadline": "2026-12-18T17:00:00Z"}
        self.assertTrue(EspnLeague(ctx, cfg).trades_open)
        fb = next(lg for lg in LEAGUES if lg["name"] == "3-Ball FB")
        lg = EspnLeague(ctx, {**cfg, "trade_deadline": fb["trade_deadline"]})
        self.assertEqual((lg.trades_open, lg.trade_deadline), (False, "Nov 25"))


if __name__ == "__main__":
    unittest.main()
