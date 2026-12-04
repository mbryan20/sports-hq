"""Misses replay, pass 10 (Dec 4 2026): in bowl and playoff games, does a team whose head coach left or was fired after the regular
season (a stand-in or newly promoted coach on the sideline) cover the spread less often?
THE BAR, written before any result was read:
  counts: the coach of the team's last game before bowls (conference title game included) did not coach the bowl. Every bowl/playoff game
  counts. Left out: coaches replaced during the season (that change is old news), FCS opponents, and any row a source can't confirm.
  bet tested: against that team, at the closing line and at the opening line. FBS vs FBS, 2021-2025; earlier years only if closing lines exist.
  usable:  60+ decided games, AND the low end of the 95% range is above 52.4% (break-even), AND both halves of the seasons are above 52.4%.
  caution: 60+ decided games, 57%+ overall, both halves above 52.4%, but the range dips below 52.4%.
  dead end: anything else. Only splits allowed: halves, and left for a better job vs fired.
Added after checking which lines exist, still before any result: CFBD has bowl closing lines back to 2013 (halves 2013-2020, 2021-2025) and
  openers only from 2021 (halves 2021-2023, 2024-2025; fewer than 60 games, so the opener alone can't pass). Games where both teams lost
  their coach are skipped (no side to bet). Deaths and medical leave are not "left or fired", so they are out.
The list (bowl_coach_left_2013-2025.csv, one source or more per row) came from the coach line on every bowl team's season page, not from
  remembered games. Run from anywhere: py -I backtest/bowl_coach_left_test.py"""
import csv, math, os, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from pp.http import cfbd

LIST = list(csv.DictReader(open(os.path.join(HERE, "bowl_coach_left_2013-2025.csv"), encoding="utf-8")))
gone = {(int(r["season"]), r["team"]): r["reason"] for r in LIST if r["counts"] == "yes"}
left_out = {(int(r["season"]), r["team"]): r["reason"] for r in LIST if r["counts"] != "yes"}


def med(g, k):
    v = [float(x[k]) for x in g.get("lines", []) if x.get(k) not in (None, "")]
    return statistics.median(v) if v else None


rows, extra, both, seen = [], [], 0, set()
for y in range(2013, 2026):
    for g in cfbd("/lines", year=y, seasonType="postseason"):
        if g.get("homeScore") is None or g.get("awayScore") is None or not (g.get("homeClassification") == g.get("awayClassification") == "fbs"):
            continue
        h, a = (y, g["homeTeam"]), (y, g["awayTeam"])
        c, o, m = med(g, "spread"), med(g, "spreadOpen"), g["homeScore"] - g["awayScore"]
        seen |= {h, a} & set(gone)
        if h in gone and a in gone:
            both += 1; continue
        for k, s in ((h, 1), (a, -1)):
            if c is not None and (k in gone or k in left_out):
                # close/open = points by which the team beat the line; move = points the line moved against the team
                r = dict(y=y, t=k[1], why=gone.get(k), close=s * (m + c), open=None if o is None else s * (m + o), move=None if o is None else s * (c - o))
                (rows if k in gone else extra).append(r)


def show(name, rs, k="close"):
    v = [r[k] for r in rs if r[k] is not None]
    w, l = sum(x < 0 for x in v), sum(x > 0 for x in v); n = w + l
    if not n:
        print(f"{name:40s} none"); return
    p = w / n; z = 1.96; d = 1 + z * z / n; mid = (p + z * z / (2 * n)) / d; e = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    print(f"{name:40s} team covered {l:2d} of {n:2d} ({l / n:.1%}), push {len(v) - n}; betting against {p:.1%} (range {mid - e:.1%} to {mid + e:.1%}); avg vs line {statistics.mean(v):+.1f}")


print(f"list {len(gone)} teams, not found in games: {sorted(set(gone) - seen)}; skipped, both coaches gone: {both}")
print("CLOSING LINE"); show("all 2013-2025", rows)
show("  2013-2020", [r for r in rows if r["y"] <= 2020]); show("  2021-2025", [r for r in rows if r["y"] >= 2021])
show("  left for a better job", [r for r in rows if r["why"] == "job"]); show("  fired", [r for r in rows if r["why"] == "fired"])
new = [r for r in rows if r["open"] is not None]
print("OPENING LINE"); show("all 2021-2025", new, "open")
show("  2021-2023", [r for r in new if r["y"] <= 2023], "open"); show("  2024-2025", [r for r in new if r["y"] >= 2024], "open")
show("  left for a better job", [r for r in new if r["why"] == "job"], "open"); show("  fired", [r for r in new if r["why"] == "fired"], "open")
print(f"line moved against these teams by {statistics.mean(r['move'] for r in new):+.1f} points on average, open to close ({sum(r['move'] > 0 for r in new)} against, {sum(r['move'] < 0 for r in new)} toward)")
print("BREAK-IT CHECK"); show("close, with the left-out rows added", rows + extra)
