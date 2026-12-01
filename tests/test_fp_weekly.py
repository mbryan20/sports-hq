"""shq/fp_weekly.py (item 4b, Nov 30): weekly FantasyPros expert ranks, private, tested against ESPN's experts on the same
pairs. Made-up players and experts, fixtures only, no network."""
import contextlib
import datetime as dt
import io
import json
import tempfile
import unittest
from pathlib import Path

from shq import common, fp_weekly as fw

NOW = dt.datetime(2026, 12, 1, 15, tzinfo=dt.timezone.utc)      # a Tuesday


def ex(i, acc, acc_ly, link=True, name=None):
    return {"id": i, "name": name or f"Expert {i}", "site": "Site", "in_season_rank": str(acc) if acc else "",
            "in_season_ly_rank": str(acc_ly) if acc_ly else "",
            "rankings_link": f"https://fp/e{i}.php?type=weekly&scoring=HALF&position=RB" if link else ""}


def page(week, players, experts, included):
    ecr = {"week": str(week), "scoring": "HALF", "last_updated": "11/29", "total_experts": len(included),
           "players": [{"player_name": n, "player_team_id": t, "rank_ecr": r} for n, t, r in players],
           "experts_available": {"included": included}}
    eg = {"expert_data": experts, "accuracy_weekly_week": str(week - 1)}
    return f"<script>var ecrData = {json.dumps(ecr)};\nvar expertGroupsData = {json.dumps(eg)};</script>"


def expert_page(order):
    return "".join(f'<tr><td class="center">{i}</td>\n<td class="player-label"><a fp-player-name="{n}" href="#">{n}</a></td>\n'
                   f'<td class="center">{t}</td><td class="center">9</td></tr>' for i, (n, t) in enumerate(order, 1))


PLAYERS = [("Rb Ann", "DAL", 1), ("Rb Bob", "NYJ", 2), ("Rb Cal", "JAC", 3)]
EXPERTS = [ex(1, 1, 30), ex(2, 2, 1), ex(3, 3, 2), ex(4, 4, 3), ex(5, 60, 4), ex(6, 5, None, link=False), ex(7, 6, 5)]
INCLUDED = [1, 2, 3, 4, 5, 6]          # 7 is not in this week's panel (didn't update)


def fake_fp(calls=None, week=12):
    def fetch(url):
        if calls is not None:
            calls.append(url)
        if "/e" in url and ".php" in url and "fp/" in url:
            return expert_page([("Rb Cal", "JAC"), ("Rb Bob", "NYJ"), ("Rb Ann", "DAL")])
        w = int(url.split("week=")[1]) if "week=" in url else week
        return page(w, PLAYERS, EXPERTS, INCLUDED)
    return fetch


class Parse(unittest.TestCase):
    def test_page_and_panel(self):
        p = fw.parse_page(page(10, PLAYERS, EXPERTS, INCLUDED))
        self.assertEqual((p["week"], p["scoring"], p["accuracy_through_week"]), (10, "HALF", "9"))
        self.assertEqual(p["ecr"][2], ["Rb Cal", "JAX", 3])                  # JAC -> JAX like ros.py
        # public page + in this week's panel + top 50 for accuracy, best first
        self.assertEqual([e["id"] for e in fw.pick(p["experts"], "acc")], [1, 2, 3, 4])
        self.assertEqual([e["id"] for e in fw.pick(p["experts"], "acc_ly")], [2, 3, 4, 5, 1])
        self.assertEqual([e["id"] for e in fw.pick(p["experts"], "acc", n=2)], [1, 2])

    def test_expert_url_sets_position_and_week(self):
        self.assertEqual(fw.expert_url("https://fp/e1.php?type=weekly&scoring=HALF&position=RB", "QB", 10),
                         "https://fp/e1.php?type=weekly&scoring=HALF&position=QB&week=10")
        self.assertTrue(fw.page_url("RB", 10).endswith("half-point-ppr-rb.php?week=10"))
        self.assertTrue(fw.page_url("QB").endswith("/qb.php"))


class Snapshot(unittest.TestCase):
    def test_snapshot_reads_each_panel_once_and_builds_versions(self):
        calls = []
        s = fw.snapshot(10, fake_fp(calls), NOW)
        self.assertEqual(s["week"], 10)
        rb = s["positions"]["RB"]
        self.assertEqual(sorted(rb["ranks"]), ["1", "2", "3", "4", "5"])     # union of both panels, each read once
        expert_calls = [u for u in calls if "fp/e" in u]
        self.assertEqual(len(expert_calls), 5 * 4)                          # 5 experts x 4 positions
        self.assertTrue(all(u.endswith("week=10") for u in calls))
        v = fw.versions(rb)
        self.assertEqual([r[0] for r in v["ecr"][0]], ["Rb Ann", "Rb Bob", "Rb Cal"])
        self.assertEqual([r[0] for r in v["acc"][0]], ["Rb Cal", "Rb Bob", "Rb Ann"])
        self.assertEqual(len(v["acc"][1]), 4)

    def test_too_few_expert_pages_falls_back_to_ecr(self):
        def fetch(url):
            if "fp/e" in url and "e1." not in url:
                raise OSError("down")
            return fake_fp()(url)
        with contextlib.redirect_stdout(io.StringIO()):
            v = fw.versions(fw.snapshot(10, fetch, NOW)["positions"]["RB"])
        self.assertEqual(v["acc"], (v["ecr"][0], []))

    def test_current_week_comes_from_the_page(self):
        self.assertEqual(fw.snapshot(None, fake_fp(week=13), NOW)["week"], 13)

    def test_save_and_stored(self):
        with tempfile.TemporaryDirectory() as d:
            fw.save({"week": 9, "positions": {}}, d)
            fw.save({"week": 11, "positions": {}}, d)
            self.assertEqual(sorted(fw.stored(d)), [9, 11])
            self.assertTrue((Path(d) / "week09.json").exists())


def row(pos, pts, proj, **rk):
    return {"pos": pos, "pts": pts, "proj": proj, "rk": rk}


class Pairs(unittest.TestCase):
    def test_same_pairs_for_every_source(self):
        # three WRs; actual order C > B > A. ESPN gets it backwards, "fp" right, Sleeper half right
        rows = [row("WR", 5, 12, espn=1, fp=3), row("WR", 10, 8, espn=2, fp=2), row("WR", 20, 10, espn=3, fp=1)]
        res = fw.compare_pairs({10: rows}, ("espn", "fp"))
        self.assertEqual(res["n"], 3)
        self.assertEqual((res["espn"], res["fp"]), (0.0, 1.0))
        self.assertAlmostEqual(res["sleeper"], 1 / 3, places=3)              # A(12)>C(10)>B(8): only C over B right

    def test_players_a_source_skips_or_far_apart_are_left_out(self):
        rows = [row("WR", 5, 1, espn=1, fp=1), row("WR", 10, 2, espn=2), row("WR", 20, 3, espn=40, fp=40),
                row("WR", 7, 1, espn=90, fp=90), row("TE", 9, 1, espn=1, fp=1), row("WR", 5, 1, espn=3, fp=3)]
        res = fw.compare_pairs({10: rows}, ("espn", "fp"))
        self.assertEqual(res["n"], 0)                                       # equal points, 1 lacks fp, 40 vs 1 too far, 90 past cap

    def test_verdict_needs_size_edge_and_most_weeks(self):
        res = {"n": 5000, "espn": 0.56, "sleeper": 0.57, "ecr": 0.575, "acc": 0.60, "acc_ly": 0.58, "acc_lookahead": True,
               "weeks": {w: {"espn": 0.56, "ecr": 0.575 if w < 12 else 0.5, "acc": 0.6, "acc_ly": 0.58} for w in range(10, 15)}}
        v = fw.verdict(res)
        self.assertEqual(v["best"], "acc_ly")                               # "acc" saw the answers: not eligible
        self.assertTrue(v["beats_espn"])
        self.assertFalse(v["versions"]["ecr"]["beats"])                     # +1.5 but better in only 2 of 5 weeks
        small = fw.verdict(res | {"n": 800})
        self.assertFalse(small["beats_espn"])
        live = fw.verdict(res | {"acc_lookahead": False})
        self.assertEqual(live["best"], "acc")


class Compare(unittest.TestCase):
    def test_against_espn_and_sleeper_with_fixtures(self):
        from tests.test_experts import espn_player
        # ESPN's experts rank Wr Ann first; FantasyPros ranks Wr Cal first; Cal scores most
        names = ["Wr Ann", "Wr Bob", "Wr Cal", "Wr Dan", "Wr Eli"]
        espn = {"players": [espn_player(100 + i, n, 3, 6, {10: [i + 1] * 4}) for i, n in enumerate(names)]}
        pts = {"Wr Ann": 3.0, "Wr Bob": 6.0, "Wr Cal": 30.0, "Wr Dan": 4.0, "Wr Eli": 2.0}
        db = {f"s{i}": {"full_name": n, "position": "WR", "espn_id": 100 + i} for i, n in enumerate(names)}

        def get(url, params=None, headers=None):
            if "state/nfl" in url:
                return {"week": 11, "season_type": "regular"}
            if "espn" in url:
                return espn
            stats = "/stats/" in url
            return [{"player_id": f"s{i}", "stats": {"pts_half_ppr": pts[n] if stats else 10 - i, "gp": 1}} for i, n in enumerate(names)]
        fp_order = ["Wr Cal", "Wr Bob", "Wr Ann", "Wr Dan", "Wr Eli"]
        pos = {"ecr": [[n, "DAL", i + 1] for i, n in enumerate(fp_order)], "experts": [], "ranks": {}}
        snaps = {10: {"week": 10, "positions": {"WR": pos}}, 12: {"week": 12, "positions": {"WR": pos}}}
        res = fw.compare(snaps, get, sleeper_db=db, now=NOW)
        self.assertEqual(sorted(res["weeks"]), [10])                        # week 12 isn't played yet
        self.assertEqual(res["n"], 10)
        self.assertGreater(res["ecr"], res["espn"])
        self.assertTrue(res["acc_lookahead"])
        self.assertFalse(res["verdict"]["beats_espn"])                      # far too few pairs to call it

    def test_rows_match_by_sleeper_name(self):
        snap = {"positions": {"RB": {"ecr": [["Rb Ann Jr.", "DAL", 4]], "experts": [], "ranks": {}}}}
        got = fw.rows_for_week(snap, [{"sid": "s1", "rk": 7, "pos": "RB", "proj": 9, "pts": 11, "name": "Rb Ann"}],
                               {"s1": {"full_name": "Rb Ann", "position": "RB"}})
        self.assertEqual(got[0]["rk"], {"espn": 7, "ecr": 4, "acc": 4, "acc_ly": 4})


class Nightly(unittest.TestCase):
    def test_fills_missing_weeks_and_keeps_the_live_snapshot(self):
        with tempfile.TemporaryDirectory() as d:
            calls = []
            got = {}
            orig = fw.compare
            fw.compare = lambda snaps, fetch, now=None: got.setdefault("weeks", sorted(snaps)) and {"n": 0, "weeks": {}, "verdict": {}}
            try:
                fw.nightly(NOW, fake_fp(calls, week=13), None, d, first=11)
            finally:
                fw.compare = orig
            st = fw.stored(d)
            self.assertEqual(sorted(st), [11, 12, 13])
            self.assertTrue(st[13]["live"])
            self.assertFalse(st[11]["live"])
            self.assertEqual(got["weeks"], [11, 12, 13])
            self.assertTrue((Path(d) / "compare.json").exists())

    def test_live_window(self):
        tue, sun_am, sun_pm, mon = NOW, NOW + dt.timedelta(days=5, hours=-2), NOW + dt.timedelta(days=5, hours=3), NOW - dt.timedelta(days=1)
        self.assertEqual([fw.live_ok(x) for x in (tue, sun_am, sun_pm, mon)], [True, True, False, False])


class Private(unittest.TestCase):
    def test_health_hook_never_runs_on_actions(self):
        import os
        from shq import health
        old = os.environ.get("GITHUB_ACTIONS")
        try:
            os.environ["GITHUB_ACTIONS"] = "true"
            self.assertIsNone(health.fp_experts_health(NOW, run=lambda now: self.fail("ran on Actions")))
            del os.environ["GITHUB_ACTIONS"]
            self.assertEqual(health.fp_experts_health(NOW, run=lambda now: {"n": 1}), {"n": 1})
        finally:
            if old is not None:
                os.environ["GITHUB_ACTIONS"] = old
            else:
                os.environ.pop("GITHUB_ACTIONS", None)

    def test_never_writes_inside_the_repo(self):
        self.assertFalse(str(fw.DIR.resolve()).lower().startswith(str(common.ROOT.resolve()).lower()))

    def test_doc_section(self):
        s = fw.snapshot(10, fake_fp(), NOW)
        res = {"n": 1000, "espn": 0.56, "sleeper": 0.57, "ecr": 0.565, "acc": 0.58, "acc_ly": 0.575, "acc_lookahead": True,
               "weeks": {10: {"espn": 0.56, "ecr": 0.565, "acc": 0.58, "acc_ly": 0.575, "sleeper": 0.57, "n": 1000}}}
        res["verdict"] = fw.verdict(res)
        lines = fw.doc_lines(s, res, {("rbcal", "RB"): 2})
        text = "\n".join(t for _, t in lines)
        self.assertIn("week 10", lines[0][1])
        self.assertIn("RB1 Rb Cal JAX (ESPN RB2, ECR RB3)", text)
        self.assertIn("Rb Bob NYJ (ESPN unranked)", text)
        self.assertIn("saw the answers", text)
        self.assertIn("don't use these ranks", text)
        self.assertEqual(fw.doc_lines(None), [])

    def test_lineup_flags_only_when_it_beats_espn(self):
        snap = {"week": 12, "positions": {"WR": {"ecr": [[f"Wr {c}", "DAL", i + 1] for i, c in enumerate("ABCDEFGHIJKLMNOPQRST")],
                                                 "experts": [], "ranks": {}}}}
        p = lambda n, **k: {"name": n, "pos": "WR", "slot": "WR", "started": False, "status": None} | k
        lineups = {"week": 12, "leagues": {
            "Lg": {"sport": "nfl", "starters": [p("Wr B"), p("Wr P"), p("Wr Zed")], "bench": [p("Wr C"), p("Wr D", status="O")]},
            "Done": {"sport": "nfl", "starters": [p("Wr T", started=True)], "bench": [p("Wr A")]},
            "Hoops": {"sport": "nba", "starters": [p("Wr T")], "bench": [p("Wr A")]}}}
        self.assertEqual(fw.lineup_flags(snap, lineups), ["Lg: bench Wr C (WR3) over starter Wr Zed (unranked)"])
        self.assertEqual(fw.lineup_flags(snap, lineups | {"week": 11}), [])
        res = {"n": 5000, "espn": 0.55, "sleeper": 0.564, "ecr": 0.568, "weeks": {w: {"espn": 0.55, "ecr": 0.568, "sleeper": 0.56} for w in range(4, 12)}}
        res["verdict"] = fw.verdict(res)
        text = "\n".join(t for _, t in fw.doc_lines(snap, res, None, lineups))
        self.assertIn("replaces them as the expert view", text)
        self.assertIn("better in 8 of 8 weeks, so the calls stay on Sleeper", text)
        self.assertIn("Lg: bench Wr C (WR3) over starter Wr Zed (unranked)", text)

    def test_weekly_section_opens_the_private_doc(self):
        from shq import ros
        got = ros.doc_lines({"players": {}}, [["HEADING_1", "This week"], ["NORMAL_TEXT", "x"]])
        self.assertEqual(got[:3], [("HEADING_1", "This week"), ("NORMAL_TEXT", "x"), ("HEADING_1", "Rest-of-season ranks (private)")])
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(fw.doc_section(d), [])
            fw.save(fw.snapshot(10, fake_fp(), NOW), d)
            lines = fw.doc_section(d, fetch=lambda *a, **k: {"players": []})
            self.assertEqual(lines[0], ["HEADING_1", "This week's expert ranks (week 10, private)"])
            self.assertIn("waiting for played weeks", lines[2][1])


if __name__ == "__main__":
    unittest.main()
