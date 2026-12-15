"""Dry-run of the Yahoo auto-swap against a fake Yahoo API: decide the swap, send the lineup XML,
read the roster back, confirm, and produce the "Swapped X → Y" push. No network."""
import datetime as dt
import os
import unittest
import xml.etree.ElementTree as ET

os.environ["DRY_RUN"] = "1"  # never hit ntfy from tests

from shq import notify, run
from shq.leagues import YahooLeague
from shq.swap import fa_adds, plan_injury_swaps, start_sit
from shq.yahoo import YahooWriteDenied

NOW = dt.datetime(2026, 10, 25, 16, 0, tzinfo=dt.timezone.utc)   # 11am CT Sunday
NOON = dt.datetime(2026, 10, 25, 17, 0, tzinfo=dt.timezone.utc)  # noon CT kickoff
LATE = dt.datetime(2026, 10, 25, 20, 25, tzinfo=dt.timezone.utc)


def yp(key, name, pos, team, slot, status=None):
    return {"key": key, "yahoo_id": key.split(".")[-1], "name": name, "team": team, "pos": pos,
            "eligible": [pos], "slot": slot, "status": status}


class FakeYahoo:
    """Mimics the bits of the Yahoo API YahooLeague uses, applying PUTs to its in-memory roster."""

    def __init__(self, roster, writable=True, ignore_writes=False):
        self.roster_ = {p["key"]: dict(p) for p in roster}
        self.writable, self.ignore_writes, self.puts = writable, ignore_writes, []

    def my_team(self, name, season):
        return "461.l.1", "461.l.1.t.3", "My Team"

    def roster(self, tk, week):
        return [dict(p) for p in self.roster_.values()]

    def opponent(self, tk, week):
        return "Rival"

    def free_agents(self, lk, pos, count=25):
        return [yp("461.p.900", "Waiver Wire WR", "WR", "NYJ", None)] if pos == "WR" else []

    def set_positions(self, tk, week, moves):
        from shq.yahoo import lineup_xml
        if not self.writable:
            raise YahooWriteDenied("HTTP 403")
        xml = lineup_xml(week, moves)
        self.puts.append(xml)
        if self.ignore_writes:
            return
        for p in ET.fromstring(xml).iter("player"):
            self.roster_[p.findtext("player_key")]["slot"] = p.findtext("position")


class Ctx:
    week, now = 7, NOW
    games = {
        "NYJ": {"kickoff": NOON, "state": "pre", "opp": "MIA", "home": True},
        "MIA": {"kickoff": NOON, "state": "pre", "opp": "NYJ", "home": False},
        "DET": {"kickoff": LATE, "state": "pre", "opp": "GB", "home": True},
        "GB": {"kickoff": LATE, "state": "pre", "opp": "DET", "home": False},
    }
    proj = {"s1": {"stats": {"rec": 6, "rec_yd": 80}}, "s2": {"stats": {"rec": 4, "rec_yd": 50}},
            "s3": {"stats": {"rec": 3, "rec_yd": 30}}, "s9": {"stats": {"rec": 5, "rec_yd": 70}}}
    players = {}
    # ESPN's injury report backs the Yahoo "O": without it the status would be unconfirmed
    espn_report = {str(i): {"status": st, "name": n, "team": t, "date": NOW - dt.timedelta(hours=20),
                            "note": f"{n} (hamstring) was ruled out Saturday.", "url": f"https://www.espn.com/nfl/player/_/id/{i}"}
                   for i, (n, t, st) in enumerate([("Starter WR", "NYJ", "Out"), ("Starter RB", "NYJ", "Out"),
                                                   ("Hurt RB", "MIA", "Injured Reserve")], 1)}
    espn_inj = {i: r["status"] for i, r in espn_report.items()}
    espn_by_name = {(r["name"].lower(), r["team"]): i for i, r in espn_report.items()}
    week_start = NOW - dt.timedelta(days=5)
    yahoo_to_sleeper = {"101": "s1", "102": "s2", "103": "s3", "900": "s9"}


ROSTER = [
    yp("461.p.101", "Starter WR", "WR", "NYJ", "WR", status="O"),   # ruled out, noon game
    yp("461.p.104", "Other WR", "WR", "DET", "WR"),
    yp("461.p.102", "Bench WR", "WR", "MIA", "BN"),                 # healthy, noon game
    yp("461.p.103", "Bench WR Q", "WR", "MIA", "BN", status="Q"),   # questionable: not "healthy"
    yp("461.p.105", "Bench RB", "RB", "MIA", "BN"),                 # wrong position (no flex)
]


class SwapDryRun(unittest.TestCase):
    def setUp(self):
        notify.sent.clear()
        run.push_once = lambda key, title, msg, **kw: notify.push(title, msg)

    def league(self, **kw):
        lg = YahooLeague(Ctx(), client=FakeYahoo(ROSTER, **kw))
        return lg

    def test_plan_picks_healthy_same_position(self):
        lg = self.league()
        plan = plan_injury_swaps(lg.starters, lg.bench, NOW)
        self.assertEqual(len(plan), 1)
        self.assertEqual(plan[0]["out"]["name"], "Starter WR")
        self.assertEqual(plan[0]["in"]["name"], "Bench WR")

    def test_outside_window_does_nothing(self):
        lg = self.league()
        self.assertEqual(plan_injury_swaps(lg.starters, lg.bench, NOON - dt.timedelta(hours=3)), [])
        self.assertEqual(plan_injury_swaps(lg.starters, lg.bench, NOON + dt.timedelta(minutes=1)), [])

    def test_swap_executes_and_reads_back(self):
        os.environ["DRY_RUN"] = "0"
        try:
            lg = self.league()
            actions = run.injury_watch(lg, NOW)
        finally:
            os.environ["DRY_RUN"] = "1"
        self.assertEqual(actions, ["swapped Starter WR -> Bench WR"])
        put = lg.y.puts[0]
        self.assertIn("<player_key>461.p.101</player_key><position>BN</position>", put)
        self.assertIn("<player_key>461.p.102</player_key><position>WR</position>", put)
        self.assertEqual(lg.y.roster_["461.p.102"]["slot"], "WR")
        self.assertEqual(notify.sent[-1]["message"].split(" (")[0], "Swapped Starter WR → Bench WR")

    def test_readback_mismatch_alerts(self):
        os.environ["DRY_RUN"] = "0"
        try:
            lg = self.league(ignore_writes=True)
            actions = run.injury_watch(lg, NOW)
        finally:
            os.environ["DRY_RUN"] = "1"
        self.assertEqual(actions, ["swap unconfirmed Starter WR"])
        self.assertIn("CHECK LINEUP", notify.sent[-1]["title"])

    def test_no_write_scope_falls_back_to_push(self):
        os.environ["DRY_RUN"] = "0"
        try:
            lg = self.league(writable=False)
            actions = run.injury_watch(lg, NOW)
        finally:
            os.environ["DRY_RUN"] = "1"
        self.assertEqual(actions, ["suggested Starter WR -> Bench WR"])
        self.assertIn("start Bench WR", notify.sent[-1]["message"])

    def test_missing_one_of_slots_become_empty_starters(self):
        # Nov 25: Yahoo lists players only; waivers dropped the QB and DEF and nothing flagged the holes
        roster = ROSTER + [yp("461.p.106", "Bench QB", "QB", "DET", "BN"), yp("461.p.107", "Kicker", "K", "DET", "K")]
        lg = YahooLeague(Ctx(), client=FakeYahoo(roster))
        self.assertEqual(lg.slots[0], "QB")
        self.assertEqual(lg.slots[-1], "DEF")
        empties = [s for s in lg.starters if s["name"] == "Empty"]   # (fake ids without a Sleeper match read as empty too)
        self.assertEqual([s["slot"] for s in empties], ["QB", "DEF"])
        self.assertTrue(all(s["empty"] for s in empties))
        bench_qb = next(b for b in lg.bench if b["name"] == "Bench QB")
        self.assertTrue(lg.execute_swap(empties[0], bench_qb))   # nobody to bench: only the start is sent
        self.assertNotIn("<position>BN</position>", lg.y.puts[0])
        self.assertEqual(lg.y.roster_["461.p.106"]["slot"], "QB")

    def test_no_bench_suggests_free_agent_never_adds(self):
        roster = [p for p in ROSTER if p["key"] != "461.p.102"]
        lg = YahooLeague(Ctx(), client=FakeYahoo(roster))
        actions = run.injury_watch(lg, NOW)
        self.assertEqual(actions, ["no bench for Starter WR"])
        self.assertIn("Best FA: Waiver Wire WR", notify.sent[-1]["message"])
        self.assertEqual(lg.y.puts, [])  # nothing written: no add/drop

    def test_start_sit_never_starts_an_unconfirmed_out(self):
        # Nov 10, Domo Arigato: Sleeper said Out, ESPN's Out note was from last week -> shown as Q with conflict
        p = lambda i, name, slot, proj, **kw: {"id": i, "name": name, "slot": slot, "positions": ["WR"], "status": None,
                                               "bye": False, "started": False, "proj": proj, **kw}
        starters = [p(1, "Tre Tucker", "WR", 9.9)]
        wilson = p(2, "Garrett Wilson", "BN", 14.3, status="Q", conflict=True)
        self.assertEqual(start_sit(starters, [wilson]), [])
        healthy = p(3, "Healthy WR", "BN", 12.0)
        self.assertEqual([b["name"] for _, b, _ in start_sit(starters, [wilson, healthy])], ["Healthy WR"])
        wilson["conflict"] = False                                    # a plain Questionable can still be suggested
        self.assertEqual([b["name"] for _, b, _ in start_sit(starters, [wilson])], ["Garrett Wilson"])

    def test_start_sit_never_starts_a_doubtful_player(self):
        # Dec 15: "Start Ollie Gordon II over Xavier Hutchinson" in 3-Ball while Stempak's page benched him as Doubtful
        p = lambda i, name, slot, proj, **kw: {"id": i, "name": name, "slot": slot, "positions": ["RB", "FLEX"], "status": None,
                                               "bye": False, "started": False, "proj": proj, **kw}
        starters = [p(1, "Xavier Hutchinson", "FLEX", 8.2)]
        gordon = p(2, "Ollie Gordon II", "BN", 13.6, status="D")
        self.assertEqual(start_sit(starters, [gordon]), [])
        gordon["status"] = "Q"                                        # Questionable still counts, as before
        self.assertEqual([b["name"] for _, b, _ in start_sit(starters, [gordon])], ["Ollie Gordon II"])

    def test_weekly_helpers(self):
        lg = self.league()
        self.assertTrue(start_sit(lg.starters, lg.bench))
        self.assertEqual(fa_adds(lg.starters + lg.bench, lg.free_agents)[0][1]["name"], "Waiver Wire WR")

    def test_weekly_due_tuesday_7am_ct(self):
        tue_655 = dt.datetime(2026, 11, 3, 12, 55, tzinfo=dt.timezone.utc)  # CST after DST ends: 6:55am
        tue_705 = dt.datetime(2026, 11, 3, 13, 5, tzinfo=dt.timezone.utc)
        last = dt.datetime(2026, 10, 27, 12, 5, tzinfo=dt.timezone.utc)     # previous Tue 7:05 CDT
        self.assertFalse(run.weekly_due(tue_655, last))
        self.assertTrue(run.weekly_due(tue_705, last))
        self.assertFalse(run.weekly_due(tue_705 + dt.timedelta(hours=1), tue_705))

    def test_keep_watching(self):
        st = {"upcoming_kickoffs": ["2026-10-25T17:00:00Z", "2026-10-26T00:20:00Z"]}
        at = lambda h, m=0: dt.datetime(2026, 10, 25, h, m, tzinfo=dt.timezone.utc)
        self.assertTrue(run.keep_watching(st, at(12)))        # window opens 15:00, within 3h
        self.assertFalse(run.keep_watching(st, at(11, 59)))   # more than 3h out
        self.assertTrue(run.keep_watching(st, at(16, 50)))    # inside window
        self.assertTrue(run.keep_watching(st, at(19, 30)))    # SNF window (22:20) within 3h
        self.assertFalse(run.keep_watching({"upcoming_kickoffs": []}, at(12)))


if __name__ == "__main__":
    unittest.main()
