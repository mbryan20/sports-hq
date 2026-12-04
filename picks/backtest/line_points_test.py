"""Misses replay, pass 8 (Dec 4 2026): is the card's estimate of what BTO's 4 line points are worth right, and would a better
estimate pick better bets?
Rule fixed before any result was read:
  A = what the live card uses: NFL bell curve (13.5) with pp.nfl.KEY_W; college bell curve (14.5), no key numbers.
  B = same curves, key-number weights refitted on the "fit" seasons only (observed / expected count of each margin, shrunk).
  Line = the closing spread (a fair pool line), so every gain here comes from the points alone. Push counts half.
  B earns a place only if, on seasons it never saw, (1) its squared error at line+4 is lower in BOTH sports, and (2) the single
  best bet of random 16-game slates (8 college, 8 NFL, like BTO's) covers more often than A's by more than its own error bar.
Fit: college 2021-2023, NFL 2015-2020. Test: college 2024-2026, NFL 2021-2026.
Run from picks/: py backtest/line_points_test.py"""
import csv, gzip, os, random, statistics, sys
from collections import defaultdict
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from pp.http import cfbd
from pp.nfl import KEY_W

S = np.arange(-70, 71)


def pmf(mu, sd, kw):
    p = np.exp(-((S - mu) ** 2) / (2 * sd * sd)) * kw
    return p / p.sum()


def cover(mu, sd, kw, line):
    """side favored by mu points (negative = dog) taking `line`"""
    p = pmf(mu, sd, kw); x = S + line
    return float(p[x > 0].sum() + .5 * p[x == 0].sum())


def weights(d):
    return np.array([d.get(abs(int(s)), 1.0) for s in S])


def fit_weights(rows, sd):
    flat = np.ones(len(S)); exp = np.zeros(len(S)); obs = defaultdict(int)
    for r in rows:
        exp += pmf(-r["l"], sd, flat); obs[abs(int(r["m"]))] += 1
    d = {}
    for k in range(0, 36):
        e = exp[np.abs(S) == k].sum()
        d[k] = (obs[k] + 20) / (e + 20)          # 20 phantom games at the plain curve's rate
    return d


cfb = []
for y in range(2021, 2027):
    for g in cfbd("/lines", year=y, seasonType="regular"):
        if g.get("homeScore") is None or g.get("awayScore") is None or not (g.get("homeClassification") == g.get("awayClassification") == "fbs"):
            continue
        sp = [float(x["spread"]) for x in g.get("lines", []) if x.get("spread") not in (None, "")]
        if sp:
            cfb.append(dict(y=y, w=g["week"], l=round(statistics.median(sp) * 2) / 2, m=g["homeScore"] - g["awayScore"]))
nfl = []
for g in csv.DictReader(gzip.open(os.path.join(HERE, "..", "cache", "nflverse", "games.csv.gz"), "rt", encoding="utf-8")):
    if g["game_type"] == "REG" and g["result"] not in ("", "NA") and g["spread_line"] not in ("", "NA") and int(g["season"]) >= 2015:
        nfl.append(dict(y=int(g["season"]), w=int(g["week"]), l=-float(g["spread_line"]), m=int(float(g["result"]))))

SETS = {"college": (cfb, 2023, 14.5, weights({})), "NFL": (nfl, 2020, 13.5, weights(KEY_W))}
cand = {}
for name, (rows, last_fit, sd, a) in SETS.items():
    b_d = fit_weights([r for r in rows if r["y"] <= last_fit], sd); b = weights(b_d)
    print(f"\n{name}: fit {sum(r['y'] <= last_fit for r in rows)} games, test {sum(r['y'] > last_fit for r in rows)}; "
          "refitted weights " + " ".join(f"{k}:{b_d[k]:.2f}" for k in (0, 1, 2, 3, 4, 6, 7, 8, 10, 14, 17, 21)))
    out = []
    for r in (r for r in rows if r["y"] > last_fit):
        for s in (1, -1):
            line = r["l"] * s; mu = -line; x = s * r["m"] + line + 4
            out.append(dict(y=r["y"], w=r["w"], g=id(r), line=line, hit=1.0 if x > 0 else .5 if x == 0 else 0.0,
                            a=cover(mu, sd, a, line + 4), b=cover(mu, sd, b, line + 4)))
    cand[name] = out
    for k in "ab":
        print(f"  {k.upper()}: average squared error at line+4 = {np.mean([(o[k] - o['hit']) ** 2 for o in out]):.5f}")
    print("  line of the side taken   games   A said   B said   really covered")
    for lo, hi in ((-40, -14), (-14, -7), (-7, -3), (-3, 0), (0, 3), (3, 7), (7, 14), (14, 40)):
        q = [o for o in out if lo < o["line"] <= hi]
        if q:
            print(f"  {lo:+4d} to {hi:+4d}            {len(q):5d}   {np.mean([o['a'] for o in q]):6.1%}   {np.mean([o['b'] for o in q]):6.1%}   "
                  f"{np.mean([o['hit'] for o in q]):6.1%}")

# random BTO-like slates from the same season and week (NFL week = college week - 1), test seasons both sports share
rng = random.Random(14); diffs = []; A = []; B = []
by = defaultdict(lambda: defaultdict(list))
for name in cand:
    for o in cand[name]:
        by[(o["y"], o["w"] if name == "college" else o["w"] + 1)][name].append(o)
for key, v in sorted(by.items()):
    gc = sorted({o["g"] for o in v["college"]}); gn = sorted({o["g"] for o in v["NFL"]})
    if len(gc) < 8 or len(gn) < 8:
        continue
    a = b = 0
    for _ in range(300):
        pick = set(rng.sample(gc, 8)) | set(rng.sample(gn, 8)); sl = [o for n in v for o in v[n] if o["g"] in pick]
        a += max(sl, key=lambda o: (o["a"], o["b"]))["hit"]; b += max(sl, key=lambda o: (o["b"], o["a"]))["hit"]
    A.append(a / 300); B.append(b / 300); diffs.append((b - a) / 300)
se = np.std(diffs, ddof=1) / len(diffs) ** .5
print(f"\nBest single bet with all 4 points, {len(diffs)} weeks of random 16-game slates: A covers {np.mean(A):.1%}, B covers {np.mean(B):.1%}, "
      f"difference {np.mean(diffs):+.1%} (error bar +/-{1.96 * se:.1%})")
