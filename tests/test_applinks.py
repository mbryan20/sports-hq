import unittest
from types import SimpleNamespace as NS

from shq.applinks import links


class AppLinksTest(unittest.TestCase):
    def test_espn_basketball_team_and_add_screens(self):
        lg = NS(platform="espn", cfg={"sport": "nba", "league_id": 184031, "team_id": 7})
        got = links(lg)
        self.assertEqual(got["app"], "ESPN")
        self.assertEqual(got["lineup"], "https://fantasy.espn.com/basketball/team?leagueId=184031&teamId=7")
        self.assertEqual(got["add"], "https://fantasy.espn.com/basketball/players/add?leagueId=184031&teamId=7")

    def test_espn_football(self):
        got = links(NS(platform="espn", cfg={"sport": "nfl", "league_id": 1829431, "team_id": 10}))
        self.assertTrue(got["lineup"].startswith("https://fantasy.espn.com/football/team?"))

    def test_sleeper_uses_the_team_page_his_jobs_open(self):
        got = links(NS(platform="sleeper", key="sleeper:1385516543386845184"))
        self.assertEqual(got["lineup"], "https://sleeper.com/leagues/1385516543386845184/team")

    def test_yahoo_from_api_keys_and_saved_roster_has_none(self):
        got = links(NS(platform="yahoo", lk="461.l.12345", tk="461.l.12345.t.3"))
        self.assertEqual(got["lineup"], "https://football.fantasysports.yahoo.com/f1/12345/3")
        self.assertEqual(got["add"], "https://football.fantasysports.yahoo.com/f1/12345/players")
        self.assertIsNone(links(NS(platform="yahoo", key="yahoo:saved")))

    def test_unknown_ids_give_nothing(self):
        self.assertIsNone(links(NS(platform="espn", cfg={"sport": "nba"})))
        self.assertIsNone(links(NS(platform="sleeper", key="")))


if __name__ == "__main__":
    unittest.main()
