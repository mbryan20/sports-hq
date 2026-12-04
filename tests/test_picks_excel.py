import json, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "picks"))
from pp import excel  # noqa: E402

try:
    import openpyxl
except ImportError:
    openpyxl = None


class PicksExcel(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        (self.root / "data/model_log").mkdir(parents=True)
        (self.root / "data/postmortem").mkdir(parents=True)
        (self.root / "data/model_log/2026-w10.json").write_text(json.dumps([
            {"key": "Duke@Miami (FL)", "pick_team": "Miami (FL)", "model": 0.8, "market": 0.7},
            {"key": "Florida St.@Boston Coll.", "pick_team": "Florida St.", "model": 0.6, "market": 0.45},
            {"key": "A@B", "pick_team": "B", "model": 0.6, "market": 0.6}]))
        (self.root / "data/postmortem/2026-w10.json").write_text(json.dumps({"pools": {"yahoo": {
            "card": {"picks": [{"key": "Duke@Miami (FL)", "pick": "Miami", "result": 1.0},
                               {"key": "Florida St.@Boston Coll.", "pick": "Florida St (dog)", "result": 0.0}]},
            "entered": {"picks": [{"key": "Duke@Miami (FL)", "pick": "Duke"}]}}}}))

    def test_rows_match_names_and_winners(self):
        r = excel.rows(self.root)
        self.assertEqual(len(r), 2)  # A@B has no result: left out
        self.assertEqual(r[0]["winner"], "Miami (FL)")
        self.assertEqual(r[0]["mine"], "Duke")
        self.assertEqual(r[1]["winner"], "Boston Coll.")
        self.assertEqual(r[1]["mine"], "")

    def test_team_strips_spread_keeps_name(self):
        self.assertEqual(excel._team("Texas Tech -3.5"), "Texas Tech")
        self.assertEqual(excel._team("Ohio St.", "Oregon", "Ohio St."), "Ohio St.")
        self.assertEqual(excel._team("Ohio St", "Oregon", "Ohio St."), "Ohio St.")

    @unittest.skipIf(openpyxl is None, "openpyxl missing")
    def test_build_has_live_formulas(self):
        p = excel.build(excel.rows(self.root), self.root / "out.xlsx")
        wb = openpyxl.load_workbook(p)
        self.assertEqual(wb.sheetnames, ["Settings", "Games", "Summary"])
        self.assertIn("Settings!$B$3", wb["Games"]["F2"].value)
        self.assertEqual(wb["Settings"]["B3"].value, 0.5)

    @unittest.skipIf(openpyxl is None, "openpyxl missing")
    def test_all_games_tab(self):
        g = [{"league": lg, "week": "14", "kick": "2026-12-05T17:00Z", "away": "A", "home": "B", "model": 0.6, "market": 0.4,
              "home_won": won} for lg, won in (("cfb", True), ("nfl", False))]
        wb = openpyxl.load_workbook(excel.build(excel.rows(self.root), self.root / "out.xlsx", g))
        s = wb["All games"]
        self.assertEqual([c.value for c in s[6]][:4], ["League", "Date", "Week", "Game"])
        self.assertEqual((s["A7"].value, s["H7"].value, s["A8"].value, s["H8"].value), ("College", "B", "NFL", "A"))
        self.assertEqual((s["A3"].value, s["B3"].value), ("College", "=COUNTIF(A7:A8,A3)"))


if __name__ == "__main__":
    unittest.main()
