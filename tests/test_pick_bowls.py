"""Bowl weeks (Dec 15, 2026): CFBD files every bowl under postseason week 1, so BTO's bowl games were not found and the
card build crashed. Each bowl gets the Tuesday-Monday card week it is played in. No network."""
import sys, unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "picks"))
from pp import grade, model as M


def g(i, week, start, away, home, kind="regular", **kw):
    return {"id": i, "week": week, "startDate": start, "awayTeam": away, "homeTeam": home, "seasonType": kind, **kw}


REG = [g(1, 14, "2026-12-05T17:00:00.000Z", "Texas", "Georgia"), g(2, 15, "2026-12-12T20:00:00.000Z", "Army", "Navy")]
POST = [g(3, 1, "2026-12-15T22:30:00.000Z", "Kennesaw State", "Tulsa", "postseason"),
        g(4, 1, "2026-12-19T17:00:00.000Z", "Iowa", "Tennessee", "postseason", completed=True, homePoints=20, awayPoints=24),
        g(5, 1, "2026-12-22T01:30:00.000Z", "A", "B", "postseason"),   # Mon Dec 21 evening CT
        g(6, 1, "2026-12-22T18:30:00.000Z", "C", "D", "postseason")]


def fake(path, seasonType=None, **kw):
    return POST if seasonType == "postseason" else REG


class Bowls(unittest.TestCase):
    def setUp(self):
        M.bowls.cache_clear(), M.games.cache_clear()
        self.p = mock.patch.object(M, "cfbd", fake)
        self.p.start()

    def tearDown(self):
        self.p.stop()
        M.bowls.cache_clear(), M.games.cache_clear()

    def test_bowls_get_their_card_week(self):
        self.assertEqual([b["week"] for b in M.bowls(2026)], [16, 16, 16, 17])

    def test_regular_games_unchanged(self):
        self.assertEqual([x["id"] for x in M.games(2026)], [1, 2])

    def test_grader_scores_a_bowl(self):
        self.assertEqual(grade.cfb_result(16, "Iowa @ Tennessee"), {"tennessee": 20, "iowa": 24})


if __name__ == "__main__":
    unittest.main()
