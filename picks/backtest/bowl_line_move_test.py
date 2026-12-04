"""Misses replay, pass 9 (Dec 4 2026): BTO's last weeks include bowl games. When the market moves after the pool posts its line
(opt-outs, coach changes), is the moved side worth more than in the regular season (pass 6: 57% at the opener)?
Rule fixed before any result was read: same as pass 6. Opening spread = the pool's number; a game counts when the close is 1.5+
points away; take the side the market moved toward, at the opener. FBS vs FBS bowls and playoff games. Look at 2016-2020,
confirm on 2021-2025. The bar: 57%+ in both halves AND better than 50% by more than the error bar with both halves together.
Limit: openers for bowls post right after the matchups are set (about Dec 6), before BTO posts its week 15/16 sheets, so this is
the best case. Found after running: CFBD has no bowl openers before 2021, so the two-half check could not run; the 2021 Gator Bowl opener belongs to a
team that was replaced (leave it out: 80-40). Run from picks/: py backtest/bowl_line_move_test.py"""
import math, os, statistics, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from pp.http import cfbd

rows = []
for y in range(2016, 2026):
    for g in cfbd("/lines", year=y, seasonType="postseason"):
        if g.get("homeScore") is None or g.get("awayScore") is None:
            continue
        if not (g.get("homeClassification") == g.get("awayClassification") == "fbs"):
            continue
        pair = [(float(x["spreadOpen"]), float(x["spread"])) for x in g.get("lines", [])
                if x.get("spreadOpen") not in (None, "") and x.get("spread") not in (None, "")]
        if pair:
            rows.append(dict(y=y, o=statistics.median(a for a, _ in pair), c=statistics.median(b for _, b in pair),
                             m=g["homeScore"] - g["awayScore"]))


def show(name, rs, line):
    w = l = p = 0
    for r in rs:
        s = 1 if r["c"] < r["o"] else -1
        x = s * (r["m"] + r[line]); w += x > 0; l += x < 0; p += x == 0
    n = w + l
    if n:
        print(f"{name:34s} {w:4d}-{l:<4d} push {p:3d}  {w / n:6.1%}  (+/-{1.96 * math.sqrt(.25 / n):.1%})")


for a, b, tag in ((2016, 2020, "look"), (2021, 2025, "confirm"), (2016, 2025, "both")):
    rs = [r for r in rows if a <= r["y"] <= b]
    mv = [r for r in rs if abs(r["c"] - r["o"]) >= 1.5]
    if not rs:
        print(a, b, "no games"); continue
    print(f"\n{a}-{b} ({tag}): {len(rs)} bowls, {len(mv)} moved 1.5+ ({len(mv) / len(rs):.0%}); average move {statistics.mean(abs(r['c'] - r['o']) for r in rs):.1f}")
    show("at the opening number", mv, "o"); show("at the closing number", mv, "c")
    for lo, hi in ((1.5, 3), (3, 5), (5, 99)):
        show(f"  opener, moved {lo} to under {hi}", [r for r in rs if lo <= abs(r["c"] - r["o"]) < hi], "o")
