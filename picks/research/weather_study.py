"""Does weather move NFL results, and do some players really play better or worse in it? (Dec 5 2026, Michael's ask.)

Reads nflverse games.csv (closing lines, game-time wind and temperature) and play-by-play 2016-2026 (the `weather` text
gives rain/snow; kicks and player stats come from the plays). Writes picks/research/weather_study.json and prints tables.

Conditions (outdoor or open-roof games only; domes and closed roofs are the comparison group):
  wind: game-time wind mph from games.csv (Pro Football Reference's game-day reading)
  rain / snow: the pbp `weather` text mentions rain/showers/drizzle/storm, or snow/flurries
  cold: temperature 25F or lower
Player effect = his fantasy points (PPR) in a bad-weather game minus his own average in normal outdoor and dome games the
same season. The persistence test asks whether a player's effect in one half of his bad-weather games predicts the other
half; if "weather players" were real, the two halves would correlate.

  py -I picks/research/weather_study.py
"""
import csv
import gzip
import json
import math
import random
import re
import statistics as st
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "cache" / "nflverse"
SEASONS = range(2016, 2027)
RAIN = re.compile(r"rain|shower|drizzl|storm|wet", re.I)
SNOW = re.compile(r"snow|flurr|sleet", re.I)
NO_PRECIP = re.compile(r"no (chance of )?(rain|precip)|0% chance|chance of rain 0", re.I)


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def games():
    out = {}
    for r in csv.DictReader(gzip.open(CACHE / "games.csv.gz", "rt", encoding="utf-8")):
        if r["game_type"] != "REG" or not r["home_score"] or int(r["season"]) not in SEASONS:
            continue
        out[r["game_id"]] = {"season": int(r["season"]), "roof": r["roof"], "wind": f(r["wind"]), "temp": f(r["temp"]),
                             "total_line": f(r["total_line"]), "spread_line": f(r["spread_line"]),
                             "pts": float(r["home_score"]) + float(r["away_score"]),
                             "home": r["home_team"], "away": r["away_team"], "home_qb": r.get("home_qb_name"),
                             "away_qb": r.get("away_qb_name"), "weather": ""}
    return out


def condition(g):
    if g["roof"] in ("dome", "closed"):
        return "dome"
    w, t, txt = g["wind"], g["temp"], g["weather"]
    precip = bool(txt) and not NO_PRECIP.search(txt)
    tags = []
    if precip and SNOW.search(txt):
        tags.append("snow")
    elif precip and RAIN.search(txt):
        tags.append("rain")
    if w is not None and w >= 15:
        tags.append("wind15")
    if t is not None and t <= 25:
        tags.append("cold")
    return "+".join(tags) or "clear"


def read_pbp(G):
    """-> fg list, player-game fantasy points, team-game pass/rush yards."""
    fgs, pg, team = [], defaultdict(lambda: defaultdict(float)), defaultdict(lambda: defaultdict(float))
    meta = {}
    for season in SEASONS:
        p = CACHE / f"play_by_play_{season}.csv.gz"
        if not p.exists():
            print("missing", p.name)
            continue
        for r in csv.DictReader(gzip.open(p, "rt", encoding="utf-8", errors="ignore")):
            gid = r["game_id"]
            g = G.get(gid)
            if not g:
                continue
            if not g["weather"] and r.get("weather"):
                g["weather"] = r["weather"]
            if r.get("field_goal_attempt") == "1" and r.get("kick_distance"):
                fgs.append((gid, r.get("kicker_player_name"), float(r["kick_distance"]), r["field_goal_result"] == "made"))
            pt = r.get("play_type")
            if pt not in ("pass", "run"):
                continue
            posteam = r.get("posteam")
            yds = f(r.get("yards_gained")) or 0.0
            if pt == "pass" and r.get("pass_attempt") == "1" and r.get("sack") != "1":
                team[(gid, posteam)]["pass"] += yds
                team[(gid, posteam)]["att"] += 1
                if r.get("passer_player_id"):
                    k = (gid, r["passer_player_id"])
                    meta[r["passer_player_id"]] = (r["passer_player_name"], "QB")
                    pg[k]["fp"] += yds / 25 + 4 * (r.get("pass_touchdown") == "1") - 2 * (r.get("interception") == "1")
                    pg[k]["team"] = posteam
                rid = r.get("receiver_player_id")
                if rid and r.get("complete_pass") == "1":
                    k = (gid, rid)
                    meta.setdefault(rid, (r["receiver_player_name"], "REC"))
                    pg[k]["fp"] += 1 + yds / 10 + 6 * (r.get("pass_touchdown") == "1")
                    pg[k]["team"] = posteam
                if rid:
                    pg[(gid, rid)]["tgt"] += 1
                    pg[(gid, rid)]["team"] = posteam
                    if (f(r.get("air_yards")) or 0) >= 20:
                        pg[(gid, rid)]["deep"] += 1
            elif pt == "run" and r.get("rusher_player_id"):
                team[(gid, posteam)]["rush"] += yds
                k = (gid, r["rusher_player_id"])
                meta.setdefault(r["rusher_player_id"], (r["rusher_player_name"], "RUSH"))
                pg[k]["fp"] += yds / 10 + 6 * (r.get("rush_touchdown") == "1")
                pg[k]["car"] += 1
                pg[k]["team"] = posteam
    return fgs, pg, team, meta


def ci(xs):
    return 1.96 * st.stdev(xs) / math.sqrt(len(xs)) if len(xs) > 2 else float("nan")


def main():
    G = games()
    fgs, pg, team, meta = read_pbp(G)
    for g in G.values():
        g["cond"] = condition(g)
    res = {}

    # A. game level: scoring vs the closing total, pass and rush yards per team
    print("\nA. Games by condition (outdoor unless dome). pts-line = points minus closing total; CI = 95%")
    groups = defaultdict(list)
    for gid, g in G.items():
        c = g["cond"]
        keys = {c} | ({"any_rain"} if "rain" in c else set()) | ({"any_snow"} if "snow" in c else set()) \
            | ({"any_wind15"} if "wind15" in c else set()) | ({"any_cold"} if "cold" in c else set())
        for k in keys:
            groups[k].append(gid)
    tab = {}
    for k in ["dome", "clear", "any_rain", "any_snow", "any_wind15", "any_cold", "rain", "wind15", "rain+wind15", "snow"]:
        ids = [i for i in groups.get(k, []) if G[i]["total_line"] is not None]
        if len(ids) < 10:
            continue
        diff = [G[i]["pts"] - G[i]["total_line"] for i in ids]
        pas = [team[(i, t)]["pass"] for i in ids for t in (G[i]["home"], G[i]["away"]) if (i, t) in team]
        rus = [team[(i, t)]["rush"] for i in ids for t in (G[i]["home"], G[i]["away"]) if (i, t) in team]
        tab[k] = {"n": len(ids), "pts": st.mean(G[i]["pts"] for i in ids), "line": st.mean(G[i]["total_line"] for i in ids),
                  "pts_minus_line": st.mean(diff), "ci": ci(diff), "under_pct": sum(d < 0 for d in diff) / len(diff),
                  "pass_yds_team": st.mean(pas), "rush_yds_team": st.mean(rus)}
        t = tab[k]
        print(f"  {k:12} n={t['n']:4} pts={t['pts']:5.1f} line={t['line']:5.1f} pts-line={t['pts_minus_line']:+5.2f}±{t['ci']:.2f}"
              f" under={t['under_pct']*100:4.1f}% pass/team={t['pass_yds_team']:5.1f} rush/team={t['rush_yds_team']:5.1f}")
    res["games"] = tab

    # B. field goals by distance and condition
    print("\nB. Field goal make % by distance and condition")
    fgt = {}
    for lo, hi in ((0, 39), (40, 49), (50, 70)):
        row = {}
        for k in ("dome", "clear", "any_rain", "any_snow", "any_wind15", "wind20", "any_cold"):
            if k == "wind20":
                sel = [x for x in fgs if lo <= x[2] <= hi and G[x[0]]["cond"] != "dome" and (G[x[0]]["wind"] or 0) >= 20]
            else:
                ids = set(groups.get(k, []))
                sel = [x for x in fgs if lo <= x[2] <= hi and x[0] in ids]
            if sel:
                row[k] = {"n": len(sel), "pct": sum(x[3] for x in sel) / len(sel)}
        fgt[f"{lo}-{hi}"] = row
        print(f"  {lo}-{hi} yds: " + "  ".join(f"{k} {v['pct']*100:.0f}% (n={v['n']})" for k, v in row.items()))
    res["field_goals"] = fgt

    # C. players: does a "weather player" exist? effect = bad-weather game minus same-season normal average
    bad = lambda c: c != "dome" and any(t in c for t in ("rain", "snow", "wind15"))
    season_base = defaultdict(list)
    for (gid, pid), s in pg.items():
        if not bad(G[gid]["cond"]):
            season_base[(pid, G[gid]["season"])].append(s["fp"])
    eff = defaultdict(list)
    for (gid, pid), s in pg.items():
        base = season_base.get((pid, G[gid]["season"]))
        if bad(G[gid]["cond"]) and base and len(base) >= 6 and st.mean(base) >= 8:
            eff[pid].append(s["fp"] - st.mean(base))
    by_pos = defaultdict(list)
    for pid, xs in eff.items():
        by_pos[meta[pid][1]].extend(xs)
    print("\nC. Bad weather (rain, snow or 15+ mph wind) vs the same player's normal games, fantasy points per game")
    res["position_effect"] = {}
    for pos, xs in by_pos.items():
        res["position_effect"][pos] = {"n": len(xs), "mean": st.mean(xs), "ci": ci(xs)}
        print(f"  {pos:5} player-games={len(xs):5}  effect={st.mean(xs):+.2f} ± {ci(xs):.2f}")
    # persistence: split each player's bad games at random into halves, correlate the half means
    random.seed(7)
    a, b = [], []
    for pid, xs in eff.items():
        if len(xs) >= 8:
            ys = xs[:]
            random.shuffle(ys)
            h = len(ys) // 2
            a.append(st.mean(ys[:h]))
            b.append(st.mean(ys[h:]))
    r = st.correlation(a, b) if len(a) > 3 else float("nan")
    print(f"  persistence: {len(a)} players with 8+ bad-weather games; split-half correlation of their effect r = {r:+.2f}")
    res["persistence"] = {"players": len(a), "split_half_r": r}
    top = sorted(((st.mean(xs), len(xs), meta[pid][0], meta[pid][1]) for pid, xs in eff.items() if len(xs) >= 10), reverse=True)
    res["most_games_best"] = [{"player": n, "pos": p, "games": k, "effect": m} for m, k, n, p in top[:12]]
    res["most_games_worst"] = [{"player": n, "pos": p, "games": k, "effect": m} for m, k, n, p in top[-12:]]
    print("  best (10+ bad games):", ", ".join(f"{n} {m:+.1f} ({k})" for m, k, n, p in top[:8]))
    print("  worst (10+ bad games):", ", ".join(f"{n} {m:+.1f} ({k})" for m, k, n, p in top[-8:]))

    # D. deep targets and passing by wind band (per team-game)
    print("\nD. Passing by wind (outdoor): pass yards per attempt")
    wd = {}
    for lo, hi in ((0, 9), (10, 14), (15, 19), (20, 60)):
        ids = [i for i, g in G.items() if g["cond"] != "dome" and g["wind"] is not None and lo <= g["wind"] <= hi]
        ypa = [team[(i, t)]["pass"] / team[(i, t)]["att"] for i in ids for t in (G[i]["home"], G[i]["away"])
               if team.get((i, t), {}).get("att")]
        if ypa:
            wd[f"{lo}-{hi}"] = {"team_games": len(ypa), "ypa": st.mean(ypa), "ci": ci(ypa)}
            print(f"  wind {lo}-{hi}: team-games={len(ypa)} yards/att={st.mean(ypa):.2f} ± {ci(ypa):.2f}")
    res["ypa_by_wind"] = wd
    out = Path(__file__).with_suffix(".json")
    out.write_text(json.dumps(res, indent=1, default=float))
    print("\nwrote", out)


if __name__ == "__main__":
    main()
