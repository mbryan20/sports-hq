"""BTO playoff card (Dec 30 2026): a ranked list with no wagers must build, draw and push without the wager-card code."""
import sys, unittest
from datetime import datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "picks"))
from pp import cards as C, push as P

SLATE = {"bto": {"mode": "playoff", "games": [], "status": "Playoffs round 1.", "deadline_text": "Submit by Thu 8:00pm CT",
                 "ranking": [{"pick": "UNDER 45.5", "game": "A @ B", "p": 0.57, "why": "Books 43.5.", "source": "https://x.test"},
                             {"pick": "Denver -2.5", "game": "C @ D", "p": 0.53, "why": "Some at -3.", "source": "https://x.test"}]}}


class Playoff(unittest.TestCase):
    def test_card_and_push(self):
        c = C.build_bto(None, SLATE)
        self.assertEqual(c["rows"], [])
        self.assertIn("1. UNDER 45.5; 2. Denver -2.5", c["status"])
        alerts, body = P.compose([c], SLATE, due=("bto",), now=datetime(2026, 12, 31, 20, tzinfo=P.CT), final_call=True)
        self.assertEqual(alerts, [])
        self.assertIn("UNDER 45.5", body[0])
        meta = {"stage_label": "DRAFT", "week_label": "w", "generated": "now", "calibration": []}
        self.assertIn("2 picks", C.render([c], meta))

    def test_eliminated(self):
        c = C.build_bto(None, {"bto": {"mode": "playoff", "status": "Out in round 1."}})
        self.assertEqual(c["status"], "Out in round 1.")


if __name__ == "__main__":
    unittest.main()
