"""Pass 11 (Dec 4 2026): the Yahoo group's REAL 2026 season, weeks 1-13, replayed.

Grades every member's saved picks against ESPN final scores, checks the totals against the group's own standings,
then asks what "all favorites" and other simple rules would have scored. Laptop only: reads the gitignored
picks/.private/ folder and prints numbers only, never names.
Run: py picks/backtest/yahoo_group_replay.py
"""
import json
import sys
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRIV = ROOT / ".private"
CACHE = PRIV / "espn_finals_2026.json"
SKIP = {"HG"}


def finals():
    if CACHE.exists():
        return json.loads(CACHE.read_text(encoding="utf-8"))
    out, seen = [], set()
    for week in range(1, 15):                       # ESPN refuses date ranges; season + week works
        for grp in (80, 81):
            url = ("https://site.api.espn.com/apis/site/v2/sports/football/college-football/scoreboard"
                   f"?dates=2026&seasontype=2&week={week}&groups={grp}&limit=300")
            with urllib.request.urlopen(url, timeout=40) as r:
                ev = json.load(r)["events"]
            for e in ev:
                if not e["status"]["type"]["completed"] or e["id"] in seen:
                    continue
                seen.add(e["id"])
                t = e["competitions"][0]["competitors"]
                out.append({"date": e["date"][:10], "t": {x["team"]["abbreviation"]: int(x["score"]) for x in t}})
    CACHE.write_text(json.dumps(out), encoding="utf-8")
    return out


# Yahoo's abbreviation -> ESPN's, where they differ
ALIAS = {"S FLA": "USF", "SHS": "SHSU", "BSU": "BOIS", "NW": "NU", "UW": "WASH", "MIZZ": "MIZ", "TAMU": "TA&M",
         "UMD": "MD", "IND": "IU", "NCST": "NCSU"}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    picks = json.loads((PRIV / "grouppicks_2026.json").read_text(encoding="utf-8"))
    st = json.loads((PRIV / "standings.json").read_text(encoding="utf-8"))
    fin = finals()
    print(len(fin), "finals from ESPN")
    weeks, missing = {}, []
    for w, v in picks.items():
        found = []
        for g in v["g"].split(";"):
            fav, sp, dog = g.split(",")
            f, dg = ALIAS.get(fav, fav), ALIAS.get(dog, dog)
            if (w, dog) == ("1", "SDSU"):
                dg = "SDST"                          # South Dakota State, not San Diego State
            found.append((g, float(sp), f, dg, [x for x in fin if f in x["t"] and dg in x["t"]]))
        mid = sorted(h[0]["date"] for *_, h in found if len(h) == 1)
        mid = mid[len(mid) // 2]                      # the week's usual date, for teams that met twice
        rows = []
        for g, sp, f, dg, hit in found:
            hit = [x for x in hit if abs((date.fromisoformat(x["date"]) - date.fromisoformat(mid)).days) <= 5]
            if len(hit) != 1:
                missing.append((w, g, len(hit)))
                rows.append((sp, None))
            else:
                rows.append((sp, hit[0]["t"][f] > hit[0]["t"][dg]))
        weeks[w] = rows
    print("unmatched games:", len(missing), missing)

    # 1. Do these grades reproduce the group's own standings?
    names = [n for n in st["points"] if n not in SKIP]
    per = {n: [] for n in names}
    for w, v in picks.items():
        for n in names:
            c = v["p"].get(n, "")
            per[n].append(sum((x == "F") == won for x, (_, won) in zip(c, weeks[w]) if x != "-" and won is not None))
    drop = {n: sum(per[n]) - min(per[n]) for n in names}
    diff = sorted(drop[n] - st["points"][n] for n in names)
    print("my total minus the standings (worst week dropped), each member:", diff)

    # 2. What would a fixed rule have scored in the same games?
    def rule(take):
        pts = [sum(take(i, sp, rows) != won for i, (sp, won) in enumerate(rows) if won is not None) for rows in weeks.values()]
        return sum(pts) - min(pts), pts

    board = sorted((st["points"][n] for n in names), reverse=True)
    print("standings:", board, "| his:", st["points"][st["me"]])
    f, fp = rule(lambda i, sp, rows: False)
    print("all favorites:", f, "| by week", fp)

    def near(k, lo, hi):
        def t(i, sp, rows):
            el = sorted((s, j) for j, (s, _) in enumerate(rows) if lo <= s < hi)[:k]
            return (sp, i) in el
        return t
    for k in (1, 2, 3, 5):
        for lo, hi in ((0, 3), (3, 7)):
            print(f"{k} dogs a week, spread {lo}-{hi}:", rule(near(k, lo, hi))[0])
    # 3. How often did underdogs win, against the chance the spread implies?
    from math import erf, sqrt
    for lo, hi in ((0, 3), (3, 7), (7, 14), (14, 99)):
        g = [(sp, won) for rows in weeks.values() for sp, won in rows if won is not None and lo <= sp < hi]
        exp = sum(0.5 * (1 - erf(sp / 14.5 / sqrt(2))) for sp, _ in g) / len(g)
        print(f"spread {lo}-{hi}: {len(g)} games, dogs won {sum(not w for _, w in g) / len(g):.1%}, spread implied {exp:.1%}")
    return picks, st, weeks


def refair(picks, st, weeks, n=40000, seed=3, sd=14.5):
    """Everyone's REAL picks, kept as they were; only the games are replayed, at the chance the spread implies.
    Answers: how good was each way of picking, with this season's luck taken out? sd below 14.5 = stronger favorites."""
    import numpy as np
    from math import erf, sqrt
    r = np.random.default_rng(seed)
    me = st["me"]
    names = [x for x in st["points"] if x not in SKIP and x != me]
    nw = len(weeks)
    opp = np.zeros((n, nw, len(names)), np.int16)
    mine = {k: np.zeros((n, nw), np.int16) for k in ("his real picks", "all favorites", "1 dog (0-3)", "2 dogs (3-7)",
                                                     "3 dogs (3-7)", "5 dogs (3-7)")}
    for wi, (w, rows) in enumerate(weeks.items()):
        sp = np.array([a for a, _ in rows])
        pf = np.array([0.5 * (1 + erf(x / sd / sqrt(2))) for x in sp])
        won = r.random((n, len(sp))) < pf

        def score(code):
            c = np.array(list(code.ljust(len(sp), "-"))[:len(sp)])
            return (((c == "F") == won) & (c != "-")).sum(1)
        for j, name in enumerate(names):
            opp[:, wi, j] = score(picks[w]["p"].get(name, ""))
        mine["his real picks"][:, wi] = score(picks[w]["p"].get(me, ""))
        order = sorted(range(len(sp)), key=lambda i: (sp[i], i))
        for key, k, lo, hi in (("all favorites", 0, 0, 3), ("1 dog (0-3)", 1, 0, 3), ("2 dogs (3-7)", 2, 3, 7),
                               ("3 dogs (3-7)", 3, 3, 7), ("5 dogs (3-7)", 5, 3, 7)):
            dogs = set([i for i in order if lo <= sp[i] < hi][:k])
            mine[key][:, wi] = score("".join("D" if i in dogs else "F" for i in range(len(sp))))
    o = opp.sum(1) - opp.min(1)                      # worst week dropped, like the group
    print(f"\nReal picks, games replayed {n:,} times (sd {sd}): chance of 1st, average points, average best rival {o.max(1).mean():.1f}")
    for k, m in mine.items():
        t = m.sum(1) - m.min(1)
        ties = (o == t[:, None]).sum(1)
        first = np.where(t > o.max(1), 1.0, np.where(t == o.max(1), 1 / (1 + ties), 0.0)).mean()
        print(f"  {k:16} {first:6.1%}  {t.mean():6.1f}")
    # dogs each member took and how they did, no names
    print("\ndog picks taken / won, by finishing points (no names):")
    for name in sorted([*names, me], key=lambda x: -st["points"][x]):
        d = [(sp, won) for w, rows in weeks.items() for c, (sp, won) in zip(picks[w]["p"].get(name, ""), rows) if c == "D" and won is not None]
        e = sum(0.5 * (1 - erf(sp / 14.5 / sqrt(2))) for sp, _ in d)
        print(f"  {st['points'][name]:4} {'(him)' if name == me else '     '} took {len(d):3}, won {sum(not w for _, w in d):3}, fair odds said {e:.1f}")


if __name__ == "__main__":
    a = main()
    refair(*a)
    refair(*a, sd=12.5, seed=4)
