"""Kosmonauts: every team's players in one Yahoo call (shq/yahoo.py league_rosters), and a failed read that leaves the
lineup advice alone."""
import contextlib
import io
import unittest
import xml.etree.ElementTree as ET

from shq.leagues import YahooLeague
from shq.yahoo import Yahoo, YahooPending

XML = """<fantasy_content><league><teams>
<team><team_key>470.l.1.t.1</team_key><name>Mine</name><roster><players><player><player_key>470.p.1</player_key>
<player_id>1</player_id><name><full>My Guy</full></name><editorial_team_abbr>Det</editorial_team_abbr>
<display_position>WR</display_position></player></players></roster></team>
<team><team_key>470.l.1.t.2</team_key><name>Rival </name><roster><players><player><player_key>470.p.2</player_key>
<player_id>2</player_id><name><full>Their Guy</full></name><editorial_team_abbr>Dal</editorial_team_abbr>
<display_position>RB</display_position></player></players></roster></team>
<team><team_key>470.l.1.t.3</team_key><name>Empty</name></team></teams></league></fantasy_content>"""


class Client(Yahoo):
    def __init__(self, fail=False):
        self.fail, self.paths = fail, []

    def get(self, path):
        self.paths.append(path)
        if self.fail:
            raise YahooPending("HTTP 403")
        return ET.fromstring(XML)


def league(client):
    lg = YahooLeague.__new__(YahooLeague)
    lg.y, lg.lk, lg.tk, lg.week = client, "470.l.1", "470.l.1.t.1", 13
    lg._player = lambda p, slot: {"name": p["name"], "slot": slot}
    return lg


class OtherRosters(unittest.TestCase):
    def test_other_teams_only(self):
        c = Client()
        self.assertEqual(league(c).load_others(), [{"name": "Rival", "players": [{"name": "Their Guy", "slot": "BN"}]}])
        self.assertEqual(c.paths, ["league/470.l.1/teams/roster;week=13"])

    def test_a_failed_read_is_not_fatal(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(league(Client(fail=True)).load_others(), [])


if __name__ == "__main__":
    unittest.main()
