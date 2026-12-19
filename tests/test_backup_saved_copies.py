"""The GitHub picks backup has no CFBD key, so it builds only from saved copies that are in git.
Dec 18-19 2026: the bowl schedule copy (postseason /games) was never added, and three backup runs failed.
This checks that the newest season with a saved regular-season /games copy also has its postseason copy."""
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "picks"))
from pp import http as H  # noqa: E402


def _tracked():
    out = subprocess.run(["git", "ls-files", "picks/cache/cfbd"], cwd=ROOT, capture_output=True, text=True).stdout
    return {pathlib.PurePosixPath(p).name for p in out.split()}


class BackupSavedCopies(unittest.TestCase):
    def test_newest_season_has_bowl_copy(self):
        tracked = _tracked()
        url = H.CFBD_BASE + "/games"
        name = lambda **p: H._path("cfbd", url, p).name
        seasons = [y for y in range(2018, 2040) if name(year=y, classification="fbs") in tracked]
        self.assertTrue(seasons, "no saved regular-season /games copy in git")
        y = max(seasons)
        self.assertIn(name(year=y, classification="fbs", seasonType="postseason"), tracked,
                      f"{y} bowl schedule copy is not in git: the GitHub picks backup can't build a card "
                      f"(git add -f picks/cache/cfbd/<file>)")


if __name__ == "__main__":
    unittest.main()
