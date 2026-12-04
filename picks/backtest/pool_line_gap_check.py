"""Misses replay, pass 6b (Dec 4 2026): the same question on the pools' real lines, weeks 9-14 of 2026.
Every version of docs/data/pick_lines.json in git holds each open BTO/CFP game's pool line and the market line at that scan.
For each pool game: the last scan before it closed, if the market was 1.5+ points better for the side than the pool line
(pp.lines.GAP_ALERT). Did that side cover the pool line? Run from picks/: py backtest/pool_line_gap_check.py"""
import json, os, subprocess, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from pp import model as M, nfl
from pp.names import norm
from pp.lines import GAP_ALERT

P = "docs/data/pick_lines.json"
git = lambda *a: subprocess.run(["git", "-C", "..", *a], capture_output=True, text=True, encoding="utf-8").stdout
last = {}
for h in reversed(git("log", "--format=%h", "--", P).split()):
    d = json.loads(git("show", f"{h}:{P}") or "{}")
    for r in d.get("rows", []):
        last[(d["week"], r["pool"], r["game"])] = {**r, "at": d["updated"]}

cfb = {str(g["id"]): (norm(g["homeTeam"]), g["homePoints"] - g["awayPoints"]) for g in M.games(2026) if g.get("homePoints") is not None}
fin, one = {}, {}
for (week, pool, game), r in sorted(last.items()):
    side = r["side"]
    if r["gap"] < GAP_ALERT or r["at"] >= r.get("closes", "9"):
        continue
    if r["league"] != "CFB":
        away, home = game.split(" @ ")
        res = next((m for h, a, m, _ in nfl.results(2026, 18) if (h, a) == (home, away)), None)
        m = None if res is None else (res if side == home else -res)
    else:
        g = cfb.get(str(r["espn_id"]))
        m = None if g is None else (g[1] if norm(side) == g[0] else -g[1])
    if m is None:
        continue
    x = m + r["pool_line"]
    fin.setdefault(pool, []).append(x)
    one.setdefault((week, game), x)
    print(week, pool, game, side, r["pool_line"], "market", r["market_line"], "margin", m, "COVER" if x > 0 else "push" if x == 0 else "no")
fin["each game once"] = list(one.values())
for pool, xs in fin.items():
    print(pool, f"{sum(x > 0 for x in xs)}-{sum(x < 0 for x in xs)} push {sum(x == 0 for x in xs)}")
