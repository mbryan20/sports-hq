"""Misses replay, pass 5 (Dec 4 2026): college teams playing without their usual quarterback, against the closing line.
Rule fixed before any result was read (same shape as the NFL lead in qb_change_test.py):
  usual = the player who led the team in pass attempts in 75%+ of its 4+ earlier games this season.
  out = he has no pass attempt in today's game.  FBS vs FBS, regular season. Look at 2021-2023, confirm on 2024-2026.
Known limit: "out" is read from the box score, so it includes news nobody had before kickoff. It can show the line was wrong,
not that the news was public. Closing spread = median of the books CFBD lists (negative = home favored).
Data: CFBD through pp.http (about 85 calls the first time, then cached). Run from picks/: py backtest/cfb_qb_out_test.py"""
import math, os, statistics, sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from pp.http import cfbd

YEARS = range(2021, 2027)


def attempts(team):
    """player id -> pass attempts in one game"""
    for c in team.get("categories", []):
        if c["name"] == "passing":
            for t in c["types"]:
                if t["name"] == "C/ATT":
                    out = {}
                    for a in t["athletes"]:
                        try:
                            n = int(a["stat"].split("/")[1])
                        except (IndexError, ValueError):
                            continue
                        if n > 0 and int(a["id"]) > 0:  # negative ids are the team row
                            out[a["id"]] = n
                    return out
    return {}


rows, skipped = [], Counter()
for y in YEARS:
    line = {}
    for g in cfbd("/lines", year=y, seasonType="regular"):
        sp = [float(x["spread"]) for x in g.get("lines", []) if x.get("spread") not in (None, "")]
        if sp and g.get("homeScore") is not None and g.get("awayScore") is not None \
                and g.get("homeClassification") == g.get("awayClassification") == "fbs":
            line[g["id"]] = (statistics.median(sp), g["homeScore"] - g["awayScore"])
    led = defaultdict(Counter); games = Counter()
    for w in range(1, 15):
        for g in cfbd("/games/players", year=y, week=w, seasonType="regular", category="passing"):
            today = []
            for t in g["teams"]:
                name = t.get("team") or t.get("school"); att = attempts(t)
                if not att:
                    skipped["no passing stats"] += 1; continue
                n, top = games[name], led[name].most_common(1)
                usual = top[0][0] if n >= 4 and top and top[0][1] / n >= .75 else None
                if usual and g["id"] in line:
                    sp, res = line[g["id"]]; s = 1 if t["homeAway"] == "home" else -1
                    rows.append(dict(y=y, out=usual not in att, ats=s * (res + sp), su=s * res, fav=s * sp < 0))
                today.append((name, max(att, key=att.get)))
            for name, q in today:
                games[name] += 1; led[name][q] += 1


def show(name, R):
    if not R:
        print(f"{name:30} none"); return
    m = sum(r["ats"] for r in R) / len(R); sd = math.sqrt(sum((r["ats"] - m) ** 2 for r in R) / max(1, len(R) - 1))
    w, l = sum(r["ats"] > 0 for r in R), sum(r["ats"] < 0 for r in R)
    print(f"{name:30} n={len(R):4}  avg vs line {m:+.2f} (+/-{1.96 * sd / math.sqrt(len(R)):.2f})  covers {100 * w / max(1, w + l):.1f}% ({w}-{l})")


for era, lo, hi in (("2021-2023 (look)", 2021, 2023), ("2024-2026 (confirm)", 2024, 2026)):
    E = [r for r in rows if lo <= r["y"] <= hi]; print("==", era)
    show("usual quarterback played", [r for r in E if not r["out"]])
    show("usual quarterback out", [r for r in E if r["out"]])
    show("  out, team still favored", [r for r in E if r["out"] and r["fav"]])
print("skipped:", dict(skipped))
