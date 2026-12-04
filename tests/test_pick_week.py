import sys, unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "picks"))
try:
    from pp import cards as C
except ImportError:
    C = None  # no numpy


@unittest.skipIf(C is None, "numpy missing")
class Week(unittest.TestCase):
    """Dec 4: current_week() crashed once the last college game was played, with two BTO weeks still to go."""

    def test_week_keeps_counting_after_army_navy(self):
        games = [{"week": 14, "startDate": "2026-12-05T17:00:00.000Z"}, {"week": 15, "startDate": "2026-12-12T20:00:00.000Z"}]
        with mock.patch.object(C.M, "games", return_value=games):
            at = lambda d, h=12: C.current_week(datetime(2026, 12, d, h, tzinfo=timezone.utc))
            self.assertEqual([at(4), at(9), at(12)], [14, 15, 15])
            self.assertEqual([at(15), at(16), at(20, 6)], [16, 16, 16])   # Tue grading reads week - 1 = 15
            self.assertEqual(at(22), 17)


if __name__ == "__main__":
    unittest.main()
