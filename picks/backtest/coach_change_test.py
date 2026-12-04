"""Misses replay, pass 4 (Dec 4 2026): does a team whose coach changed during the season beat or miss the closing line?
Rule fixed before any result was read: changed = today's coach is not the coach of the team's first game that season.
  first = the first game under the new coach; next3 = his 2nd to 4th. Regular season. Look at 1999-2014, confirm on 2015-2026.
Data: cached nflverse games.csv.gz. Run from picks/: py -I backtest/coach_change_test.py"""
import csv, gzip, math, os
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cache", "nflverse", "games.csv.gz")
G = [g for g in csv.DictReader(gzip.open(P, "rt", encoding="utf-8")) if g["game_type"] == "REG" and g["result"] not in ("", "NA") and g["spread_line"] not in ("", "NA")]
G.sort(key=lambda g: (g["season"], int(g["week"]), g["gameday"]))
opener, n_new, rows = {}, {}, []
for g in G:
    for side, sign in (("home", 1), ("away", -1)):
        key = (g["season"], g[side + "_team"]); c = g[side + "_coach"]; opener.setdefault(key, c)
        if c != opener[key]:
            k = (key, c); n_new[k] = n_new.get(k, 0) + 1
            rows.append((int(g["season"]), n_new[k], sign * (float(g["result"]) - float(g["spread_line"])), sign * float(g["result"])))
def line(name, R):
    if not R: return f"{name:26} none"
    a = [r[2] for r in R]; m = sum(a) / len(a); sd = math.sqrt(sum((x - m) ** 2 for x in a) / max(1, len(a) - 1))
    w, l = sum(x > 0 for x in a), sum(x < 0 for x in a)
    return f"{name:26} n={len(R):3}  avg vs line {m:+.2f} (+/-{1.96 * sd / math.sqrt(len(a)):.2f})  covers {100 * w / (w + l):.1f}% ({w}-{l})"
for era, lo, hi in (("1999-2014 (look)", 1999, 2014), ("2015-2026 (confirm)", 2015, 2026)):
    E = [r for r in rows if lo <= r[0] <= hi]; print("==", era)
    print(line("all games, new coach", E)); print(line("  first game", [r for r in E if r[1] == 1])); print(line("  games 2 to 4", [r for r in E if 2 <= r[1] <= 4]))
