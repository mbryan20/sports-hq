"""Ground-up g08: private ESPN leagues read by a plain program with Michael's ESPN sign-in cookies."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from shq import espn_fantasy, save_espn


def entry(pid, slot):
    return {"lineupSlotId": slot, "playerPoolEntry": {"player": {
        "id": pid, "fullName": f"P{pid}", "proTeamId": 1, "eligibleSlots": [4, 23], "defaultPositionId": 3}}}


RAW = {"id": 84829230, "seasonId": 2026, "scoringPeriodId": 13, "status": {"currentMatchupPeriod": 13},
       "settings": {"name": "L", "size": 2, "scoringSettings": {"scoringType": "H2H_POINTS", "scoringItems": []},
                    "rosterSettings": {"lineupSlotCounts": {"4": 2, "20": 5}}},
       "teams": [{"id": 9, "name": "Me", "roster": {"entries": [entry(10, 4)]}},
                 {"id": 2, "name": "Them", "roster": {"entries": [entry(20, 20)]}}],
       "schedule": [{"matchupPeriodId": 12, "home": {"teamId": 9, "totalPoints": 100,
                                                     "rosterForCurrentScoringPeriod": {"entries": [entry(10, 4)]}},
                     "away": {"teamId": 2, "totalPoints": 90}}]}
CFG = {"name": "Bro-vid19", "sport": "nfl", "platform": "espn", "league_id": 84829230, "team_id": 9, "season": 2026,
       "private": True}


class Direct(unittest.TestCase):
    def fake(self, url, params=None, **kw):
        self.calls.append(kw.get("cookies"))
        if isinstance(params, dict) and params.get("view") == "kona_player_info":
            return {"players": []}
        return RAW

    def setUp(self):
        self.calls = []

    def test_cookies_sent_on_every_read_and_box_keys_are_strings(self):
        with mock.patch.object(espn_fantasy, "get_json", self.fake):
            snap = espn_fantasy.fetch_private(CFG, {"espn_s2": "x", "SWID": "{y}"})
        self.assertTrue(self.calls and all(c == {"espn_s2": "x", "SWID": "{y}"} for c in self.calls))
        self.assertEqual(snap["team"]["name"], "Me")
        self.assertIn("12", snap["box"])
        self.assertTrue(all(isinstance(k, str) for k in snap["box"]))

    def test_direct_writes_snapshot_list_and_reports_a_failed_league(self):
        d = Path(tempfile.mkdtemp())
        (d / "c.json").write_text(json.dumps({"espn_s2": "x", "SWID": "{y}"}), encoding="utf-8")

        def boom(cfg, cookies):
            if cfg["sport"] == "nba":
                raise RuntimeError("401")
            return {"sport": cfg["sport"], "league_id": cfg["league_id"]}
        with mock.patch.object(espn_fantasy, "fetch_private", boom):
            out = save_espn.direct(d / "c.json", d / "snap.json")
        snaps = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(len(snaps), len(save_espn.ESPN_PRIVATE))
        self.assertTrue(any("error" in s for s in snaps))

    def test_missing_signin_file_stops_with_a_plain_message(self):
        with self.assertRaises(SystemExit) as e:
            save_espn.direct(Path(tempfile.mkdtemp()) / "none.json")
        self.assertIn("no ESPN sign-in file", str(e.exception))


if __name__ == "__main__":
    unittest.main()
