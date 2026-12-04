"""Misses replay, pass 6 (Dec 4 2026), the late-news question: when the market moves after a pool posts its line, is the side it
moved toward worth taking at the old number?
Rule fixed before any result was read: BTO and CFP freeze a spread early in the week, so the OPENING spread stands in for the
pool's number. A game counts when the closing spread is 1.5+ points from the opener (the same bar as the live stale-line
alert, pp.lines.GAP_ALERT). Take the side the market moved toward, at the opening number. FBS vs FBS, regular season.
Look at 2021-2023, confirm on 2024-2026. Second question, same games: take that side at the CLOSING number (no stale line).
Known limits: the opener is earlier than the pools' post time, so this is the best case, not what he would have got; the close
is a few minutes before kickoff and CFP locks Saturday 11am. Openers and closers are the median across the books CFBD lists.
Also splits the moves by size, to see whether bigger gaps are worth more. Data: CFBD through pp.http (all cached).
Run from picks/: py backtest/line_move_test.py"""
import math, os, statistics, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from pp.http import cfbd

BAR, YEARS = 1.5, range(2021, 2027)
rows = []
for y in YEARS:
    for g in cfbd("/lines", year=y, seasonType="regular"):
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
    """rs: games that moved; take the side the close moved toward, at `line` ('o' opener or 'c' close)."""
    w = l = p = 0
    for r in rs:
        s = 1 if r["c"] < r["o"] else -1           # home spread fell = market moved toward home
        x = s * (r["m"] + r[line])
        w += x > 0; l += x < 0; p += x == 0
    n = w + l
    if not n:
        return print(f"{name:34s} none")
    ci = 1.96 * math.sqrt(.25 / n)
    print(f"{name:34s} {w:4d}-{l:<4d} push {p:3d}  {w / n:6.1%}  (range {w / n - ci:.1%} to {w / n + ci:.1%})")


for a, b, tag in ((2021, 2023, "look"), (2024, 2026, "confirm")):
    rs = [r for r in rows if a <= r["y"] <= b]
    mv = [r for r in rs if abs(r["c"] - r["o"]) >= BAR]
    print(f"\n{a}-{b} ({tag}): {len(rs)} games, {len(mv)} moved {BAR}+ points. Even-money pools break even at 50%")
    show("at the opening number", mv, "o")
    show("at the closing number", mv, "c")
    for lo, hi in ((0.5, 1.5), (1.5, 2.5), (2.5, 4), (4, 99)):
        show(f"  opener, moved {lo} to under {hi}", [r for r in rs if lo <= abs(r["c"] - r["o"]) < hi], "o")
