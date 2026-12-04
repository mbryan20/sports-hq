"""Misses replay, pass 3 (Dec 4 2026): does a team starting a different quarterback do worse than the closing line expects?
Rule fixed before any result was read:
  regular = the QB with the most starts for that team earlier THIS season (team has played 3+ games; ties = no regular).
  backup start = today's starter is not the regular. first = today's starter has 0 earlier starts for the team this season.
  regular season only. Look at 2006-2019, confirm on 2020-2026. 52.4% is break-even at -110.
Data: cached nflverse games.csv.gz (closing spread, positive = home favored). Run from picks/: py -I backtest/qb_change_test.py"""
import csv, gzip, math, os
from collections import Counter, defaultdict
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cache", "nflverse", "games.csv.gz")
G = [g for g in csv.DictReader(gzip.open(P, "rt", encoding="utf-8")) if g["game_type"] == "REG" and g["result"] not in ("", "NA") and g["spread_line"] not in ("", "NA") and int(g["season"]) >= 2006]
G.sort(key=lambda g: (g["season"], int(g["week"]), g["gameday"]))
starts = defaultdict(Counter); rows = []
for g in G:
    res, sp = float(g["result"]), float(g["spread_line"]); flag = {}
    for side, sign in (("home", 1), ("away", -1)):
        key = (g["season"], g[side + "_team"]); c = starts[key]; q = g[side + "_qb_id"]; top = c.most_common(2)
        reg = top[0][0] if top and sum(c.values()) >= 3 and (len(top) < 2 or top[0][1] > top[1][1]) else None
        flag[side] = None if reg is None else ("same" if q == reg else "first" if c[q] == 0 else "later")
    for side, sign in (("home", 1), ("away", -1)):
        other = "away" if side == "home" else "home"
        c = starts[(g["season"], g[side + "_team"])]; n = sum(c.values())
        clear = flag[side] in ("first", "later") and n >= 4 and c.most_common(1)[0][1] / n >= .75
        ml = g[other + "_moneyline"]; ml = float(ml) if ml not in ("", "NA") else None
        rows.append(dict(s=int(g["season"]), k=flag[side], o=flag[other], ats=sign * (res - sp), su=sign * res, line=sign * sp, clear=clear, opp_ml=ml, day=g["gameday"]))
    for side in ("home", "away"): starts[(g["season"], g[side + "_team"])][g[side + "_qb_id"]] += 1
def line(name, R):
    if not R: return f"{name:34} none"
    m = sum(r["ats"] for r in R) / len(R); sd = math.sqrt(sum((r["ats"] - m) ** 2 for r in R) / max(1, len(R) - 1))
    w = sum(r["ats"] > 0 for r in R); l = sum(r["ats"] < 0 for r in R)
    return f"{name:34} n={len(R):4}  avg vs line {m:+.2f} (+/-{1.96 * sd / math.sqrt(len(R)):.2f})  covers {100 * w / (w + l):.1f}% ({w}-{l})"
for era, lo, hi in (("2006-2019 (look)", 2006, 2019), ("2020-2026 (confirm)", 2020, 2026)):
    E = [r for r in rows if lo <= r["s"] <= hi and r["k"]]
    print("==", era)
    print(line("regular starter", [r for r in E if r["k"] == "same"]))
    print(line("backup, any start", [r for r in E if r["k"] != "same"]))
    print(line("  first start of the season", [r for r in E if r["k"] == "first"]))
    print(line("  second or later start", [r for r in E if r["k"] == "later"]))
    print(line("  backup vs the other regular", [r for r in E if r["k"] != "same" and r["o"] == "same"]))

# LEAD, found Dec 4 2026 by the challenger after searching, so past games can't prove it. Definition frozen that day:
# the usual starter had 75%+ of the team's 4+ earlier starts and someone else starts. Bet: opponent's moneyline.
# Only games after FROZEN count. Judge it at 60+ new games; drop it if the return is not above 0.
FROZEN = "2026-12-04"
def lead(name, R):
    R = [r for r in R if r["clear"]]; print(line(name, R))
    Z = [r for r in R if r["opp_ml"]]
    if Z:
        ret = sum(0 if r["su"] == 0 else -1 if r["su"] > 0 else (r["opp_ml"] / 100 if r["opp_ml"] > 0 else 100 / -r["opp_ml"]) for r in Z) / len(Z)
        print(f"{'':34} opponent moneyline return {100 * ret:+.1f}% on {len(Z)} games")
print("== missing a clear starter (lead, unproven)")
lead("2006-2019", [r for r in rows if r["s"] <= 2019]); lead("2020 to Dec 4 2026", [r for r in rows if r["s"] >= 2020 and r["day"] <= FROZEN])
lead("after Dec 4 2026 (the real test)", [r for r in rows if r["day"] > FROZEN])
