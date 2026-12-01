"""4d: 3-Ball dynasty value fitted on past seasons (shq/nba_dyn.py), its wiring into players.json and the Players page."""
import json
import math
import random
import re
import unittest
from pathlib import Path

from shq import nba_dyn, nba_trade

ROOT = Path(__file__).resolve().parents[1]
PAGE = (ROOT / "docs" / "players" / "index.html").read_text(encoding="utf-8")


def toy_model(ship=True):
    """A hand-made model: next-season Val = 0.8 x this season + 0.2 x last season - 0.3 x (age - 27); plays 90%."""
    fn = nba_dyn.names("A")
    b = [0.0] * len(fn)
    b[fn.index("v0")], b[fn.index("vp")], b[fn.index("age")] = 0.8, 0.2, -0.3
    val = {"b0": 8.1, "b": b, "mu": [0.0] * len(fn), "sd": [1.0] * len(fn)}
    surv = {"b0": math.log(9), "b": [0.0] * len(nba_dyn.SURV), "mu": [0.0] * len(nba_dyn.SURV), "sd": [1.0] * len(nba_dyn.SURV)}
    return {"ship": ship, "spec": "A", "features": fn, "surv_features": nba_dyn.SURV,
            "val": {str(h): val for h in nba_dyn.H}, "surv": {str(h): surv for h in nba_dyn.H},
            "sigma": {str(h): 1.5 for h in nba_dyn.H}, "test": {"all": {"model": {"rho": 0.8}}}, "top_drivers": [["this season", 60]],
            "fit_note": "toy"}


def block():
    pl = lambda pid, v, age, team="BOS", gp=18: {"id": pid, "own": "me", "v": v, "z": [v], "age": age, "team": team, "gp": gp, "min": 30.0}
    b = {"cats": ["PTS"], "repl": -3.0, "n": 2, "players": [pl("1", 4.0, 27.4), pl("2", -4.0, 20.2), pl("3", 2.0, 33.0),
                                                            pl("4", 1.0, 25.0, team="FA"), pl("5", 0.0, None)]}
    return nba_trade.annotate(b, True)


class Fit(unittest.TestCase):
    def test_ridge_recovers_a_line(self):
        rnd = random.Random(1)
        xs = [[rnd.uniform(-3, 3), rnd.uniform(18, 36)] for _ in range(400)]
        ys = [1.0 + 2.0 * a - 0.5 * b + rnd.gauss(0, 0.05) for a, b in xs]
        m = nba_dyn.ridge(xs, ys, lam=0.0)
        self.assertAlmostEqual(m["b"][0], 2.0, places=2)
        self.assertAlmostEqual(m["b"][1], -0.5, places=2)
        self.assertAlmostEqual(nba_dyn.linear(m, [1.0, 30.0]), 1.0 + 2.0 - 15.0, places=1)

    def test_logistic_finds_the_direction(self):
        rnd = random.Random(2)
        xs = [[rnd.uniform(20, 38)] for _ in range(600)]
        ys = [1.0 if rnd.random() < 1 / (1 + math.exp(0.5 * (x[0] - 33))) else 0.0 for x in xs]
        m = nba_dyn.logistic(xs, ys)
        self.assertLess(m["b"][0], -0.25)                                    # older: less likely to play
        self.assertGreater(nba_dyn.prob(m, [24]), 0.9)
        self.assertLess(nba_dyn.prob(m, [37]), 0.25)

    def test_spearman_and_ties(self):
        self.assertEqual(nba_dyn.ranks([10, 20, 20, 5]), [2.0, 3.5, 3.5, 1.0])
        self.assertAlmostEqual(nba_dyn.spearman([1, 2, 3, 4], [10, 20, 30, 40]), 1.0)
        self.assertAlmostEqual(nba_dyn.spearman([1, 2, 3, 4], [4, 3, 2, 1]), -1.0)
        self.assertIsNone(nba_dyn.spearman([1, 2], [1, 2]))

    def test_expected_value_above_waiver(self):
        self.assertEqual(nba_dyn.above_expect(2.0, 0.0, -1.0), 3.0)
        self.assertAlmostEqual(nba_dyn.above_expect(0.0, 1.0, 0.0), 1 / math.sqrt(2 * math.pi))
        # a prospect projected below waiver level still has some value: the spread of outcomes
        self.assertGreater(nba_dyn.above_expect(-4.0, 1.5, -3.0), 0.05)
        self.assertGreater(nba_dyn.above_expect(5.0, 1.5, -3.0), 7.99)

    def test_features(self):
        f = nba_dyn.feats(2.0, 0.25, None, 0.9, 0.0, 30.0, 21)
        self.assertEqual((f["rookie"], f["vp"], f["v0s"], f["k23"], f["k28"]), (1.0, 2.0, 0.5, 0.0, 0.0))
        g = nba_dyn.feats(2.0, 1.0, 1.0, 1.0, 1.0, 30.0, 34)
        self.assertEqual((g["rookie"], g["vp"], g["k23"], g["k28"], g["k32"]), (0.0, 1.0, 11.0, 6.0, 2.0))
        self.assertIn("v0a", nba_dyn.feats(1.0, 1.0, 1.0, 1, 1, 30, 25, spec="B"))

    def test_old_curve_reproduced_for_the_comparison(self):
        r = {"age": 22.0, "v0": 5.0, "repl": -3.0}
        p = {"v": 5.0, "age": 22.0, "team": "BOS"}
        self.assertAlmostEqual(nba_dyn.curve(r), nba_trade.dynasty_value(p, -3.0), places=2)


class Wiring(unittest.TestCase):
    def test_not_shipped_keeps_the_age_curve(self):
        b = block()
        before = [p["dyn"] for p in b["players"]]
        self.assertFalse(nba_dyn.annotate(b, prev={}, m=toy_model(ship=False)))
        self.assertEqual([p["dyn"] for p in b["players"]], before)
        self.assertNotIn("dynmodel", b["trade"])

    def test_shipped_model_sets_dyn_and_why(self):
        b = block()
        m = toy_model()
        self.assertTrue(nba_dyn.annotate(b, prev={}, m=m))
        by = {p["id"]: p for p in b["players"]}
        star, kid, vet, gone, unknown = (by[i] for i in "12345")
        # dyn = W_NOW x above now + sum W[h] x expected above waiver level, the same sum the page's slider uses at 50
        self.assertAlmostEqual(star["dyn"], round(nba_dyn.W_NOW * 7.0 + sum(w * e for w, e in zip(nba_dyn.W, star["dh"])), 2), places=1)
        self.assertEqual(len(star["dh"]), 3)
        self.assertGreater(kid["dyn"], 0)                         # below waiver level now, but young: some future value
        self.assertGreater(star["dyn"], vet["dyn"])
        self.assertEqual((gone["dyn"], gone["dh"]), (0.0, [0.0, 0.0, 0.0]))   # no NBA team
        self.assertNotIn("dh", unknown)                           # no age: the curve's number stays
        self.assertIn("Next 3 seasons", star["why"])
        self.assertIn("this season", star["why"])
        self.assertEqual(b["trade"]["dynmodel"]["w"], list(nba_dyn.W))
        # the Trade check adds the new numbers up
        r = nba_trade.trade(b, ["1"], ["2"])
        self.assertAlmostEqual(r["dyn"], round(kid["dyn"] - star["dyn"], 2), places=2)

    def test_prev_season_values(self):
        lines = {str(i): {"line": {"0": float(i), "40": 30.0, "13": 5, "14": 10, "15": 2, "16": 3}, "gp": 60} for i in range(1, 6)}
        out = nba_dyn.prev_values(lines, 2)
        self.assertGreater(out["5"][0], out["1"][0])
        self.assertEqual(out["5"][1], 60)
        self.assertEqual(nba_dyn.prev_values(lines, 10), {})       # too few players for that scale


class EspnBlend(unittest.TestCase):
    def test_monotone_fit(self):
        knots = nba_dyn.iso_fit([1, 2, 3, 4, 5, 6], [10, 6, 8, 4, 5, 1])
        vals = [v for _, v in knots]
        self.assertEqual(vals, sorted(vals, reverse=True))               # never rises with rank
        self.assertEqual(knots[0], [1, 10])
        self.assertAlmostEqual(nba_dyn.iso_eval(knots, 2.5), 7.0)         # 2 and 3 pooled at 7
        self.assertEqual(nba_dyn.iso_eval(knots, 0), 10)                  # flat past the ends
        self.assertEqual(nba_dyn.iso_eval(knots, 99), 1)

    def test_blend_weight(self):
        self.assertAlmostEqual(nba_dyn.blend_weight([0, 0], [2, 4], [1, 2]), 0.5)
        self.assertEqual(nba_dyn.blend_weight([0, 0], [2, 4], [-1, -2]), 0.0)   # kept within 0..1
        self.assertEqual(nba_dyn.blend_weight([1, 1], [1, 1], [3, 3]), 0.0)     # no spread: no weight

    def blended(self, ship=True):
        m = toy_model()
        m["espn_blend"] = {"ship": ship, "w": 0.5, "iso": [[1, 10.0], [100, -4.0]], "test": {}, "drivers": [["ESPN's rank", 10]]}
        return m

    def test_rank_moves_every_season_by_the_same_shift(self):
        f = nba_dyn.feats(2.0, 0.25, 1.0, 0.9, 0.9, 30.0, 27)
        plain = nba_dyn.predict(toy_model(), f)
        with_rank = nba_dyn.predict(self.blended(), f, rank=1)
        shift = 0.5 * (10.0 - plain["mu"][0])
        self.assertEqual(with_rank["espn"][0], 1)
        for a, b in zip(plain["mu"], with_rank["mu"]):
            self.assertAlmostEqual(b, a + shift)
        self.assertEqual(nba_dyn.predict(self.blended(), f)["mu"], plain["mu"])                 # unranked: model alone
        self.assertEqual(nba_dyn.predict(self.blended(ship=False), f, rank=1)["mu"], plain["mu"])  # not shipped: ignored

    def test_annotate_uses_ranks_and_falls_back(self):
        b1, b2 = block(), block()
        nba_dyn.annotate(b1, prev={}, m=toy_model(), ranks={})
        nba_dyn.annotate(b2, prev={}, m=self.blended(), ranks={"1": 1})
        p1, p2 = ({p["id"]: p for p in b["players"]} for b in (b1, b2))
        self.assertGreater(p2["1"]["dyn"], p1["1"]["dyn"])                 # ESPN's #1 lifts him
        self.assertIn("ESPN's preseason rank #1", p2["1"]["why"])
        self.assertEqual(p2["3"]["dyn"], p1["3"]["dyn"])                   # not ranked: model alone
        self.assertTrue(b2["trade"]["dynmodel"]["espn"]["ship"])


class Page(unittest.TestCase):
    def test_page_weights_middle_match_python(self):
        mid = re.search(r"DW_MID = \[([^\]]+)\]", PAGE).group(1)
        self.assertEqual([float(x) for x in mid.split(",")], [nba_dyn.W_NOW, *nba_dyn.W])
        for name in ("DW_NOW", "DW_LATER"):
            ws = [float(x) for x in re.search(name + r" = \[([^\]]+)\]", PAGE).group(1).split(",")]
            self.assertAlmostEqual(sum(ws), 1.0)

    def test_page_has_the_rule_3f_parts(self):
        for text in ("How dynasty value is built", "What drives it", "Where it could be wrong", 'type="range"', "dynOf(L, p)"):
            self.assertIn(text, PAGE)
        self.assertIn("sum(get, p => dynOf(L, p))", PAGE)       # the Trade check uses the fitted value


class ShippedModel(unittest.TestCase):
    def test_model_file_is_complete(self):
        m = nba_dyn.model()
        if not m:
            self.skipTest("no fitted model yet")
        self.assertIn("ship", m)
        self.assertEqual(set(m["val"]), {"1", "2", "3"})
        self.assertEqual(len(m["val"]["1"]["b"]), len(m["features"]))
        t = m["test"]["all"]
        for k in ("model", "curve", "same"):
            self.assertIsNotNone(t[k]["rho"])
        if m["ship"]:                                             # shipped only when it beat the age curve unseen
            self.assertGreater(t["model"]["rho"], t["curve"]["rho"])
            self.assertLess(t["model"]["mae"], t["curve"]["mae"])
        bl = m.get("espn_blend")
        if bl and bl["ship"]:                                     # shipped only when it beat ESPN alone or the model alone
            a = bl["test"]["live"]["all"]
            self.assertTrue(a["blend"]["rho"] > a["espn"]["rho"] or a["blend"]["rho"] > a["model"]["rho"])
            self.assertTrue(0 <= bl["w"] <= 1)
            vals = [v for _, v in bl["iso"]]
            self.assertEqual(vals, sorted(vals, reverse=True))
        json.dumps(m)

    def test_page_shows_the_blend(self):
        self.assertIn("Model + ESPN (used)", PAGE)
        self.assertIn("ESPN's rank alone", PAGE)


if __name__ == "__main__":
    unittest.main()
