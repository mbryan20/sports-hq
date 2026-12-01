import json, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "picks"))
try:
    from pp import publish
except Exception as ex:  # requests etc. missing in some envs
    publish = None
    WHY = repr(ex)


@unittest.skipIf(publish is None, "pp.publish not importable")
class SnapshotTest(unittest.TestCase):
    def write(self, obj):
        d = Path(tempfile.mkdtemp())
        p = d / "bto_leaderboard_2026.json"
        if obj is not None:
            p.write_text(json.dumps(obj), encoding="utf-8")
        return p

    def test_shapes(self):
        rows = [{"name": "A", "balance": 100}]
        for obj in ({"13": rows}, {"w13": rows}, {"weeks": {"13": rows}}, {"weeks": [{"week": 13, "players": rows}]},
                    [{"week": 13, "players": rows}], [{"week": 13, "name": "A", "balance": 1}]):
            self.assertTrue(publish.snapshot_has(13, self.write(obj)), obj)

    def test_missing(self):
        self.assertFalse(publish.snapshot_has(13, self.write(None)))
        self.assertFalse(publish.snapshot_has(13, self.write({"12": [{"name": "A"}]})))
        self.assertFalse(publish.snapshot_has(13, self.write({"13": []})))
        self.assertIsNone(publish.snapshot_has(13, Path("Z:/nope/x.json")))

    def test_check_blocks_postmortem_only(self):
        orig = publish.SNAPSHOT
        try:
            publish.SNAPSHOT = self.write(None)
            ok, _ = publish.snapshot_check("postmortem", 13)
            self.assertFalse(ok)
            ok, msg = publish.snapshot_check("draft", 13)
            self.assertTrue(ok)
            self.assertIn("MISSING", msg)
        finally:
            publish.SNAPSHOT = orig


if __name__ == "__main__":
    unittest.main()
