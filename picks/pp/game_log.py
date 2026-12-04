"""Every-game log: our model's and the betting market's win chance for every FBS and NFL game, then who won.

Michael, Dec 1: the Yahoo pool can end "as long as we keep modeling games for our own knowledge to use in the future."
data/model_log only holds Yahoo card games and stops Dec 5; this log doesn't depend on any pool card and runs through the
bowls and the NFL playoffs.

  scan     run.yml, every 3 hours and within 65 min of a kickoff (runs can be an hour apart): ESPN's public scoreboards only (requests, no numpy, no
           CFBD). Until kickoff the row follows the line, so it ends on the last line seen before the game; then the final
           score is added. Writes state/game_log/<season>-<cfb|nfl>-<w14|post1>.json, one row per game.
  ratings  the model half, computed elsewhere and saved as our own fitted numbers (never raw CFBD data, whose terms bar
           republishing): college by each card build on the laptop (it has the CFBD key), NFL by the nightly model-health
           run. A game with no rating for a team is logged with the market only.

The model chance is stats only: no injury research, no weather, no spread input.
Usage: py -m pp.game_log [--if-due] | --ratings cfb|nfl | --summary
"""
import argparse, json, os
from datetime import datetime, timedelta, timezone
from math import erf, sqrt
from pathlib import Path
from .http import get_json
from .lines import SB, parse_event

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT.parent / "state" / "game_log"                  # run.yml's commit_data.sh commits state/
RATINGS = {"cfb": ROOT / "cache" / "ratings_cfb.json", "nfl": ROOT / "cache" / "ratings_nfl.json"}
SD = {"nfl": 13.5}                                        # as in pp.nfl; college comes from the fitted points model
EVERY_H = 3
KICK_MIN = 65                                             # within this many minutes of a kickoff, the line is re-read
KICK_EVERY_MIN = 15
PRO_BOWL = (3, 4)                                         # ESPN: NFL postseason week 4


def phi(x):
    return 0.5 * (1 + erf(x / sqrt(2)))


def _read(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _write(p, d):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".part")  # run.yml may stop a slow scan: never leave half a file
    tmp.write_text(json.dumps(d, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    os.replace(tmp, p)


# ---- ratings (numpy, only where the card or the nightly run computes them) ----

def save_cfb_ratings(year, week):
    """Our college ratings from games before `week`, keyed by ESPN team id (CFBD uses the same ids)."""
    from . import model as M
    R = M.ratings(year, week)
    ids = {}
    for g in M.games(year):
        for s in ("home", "away"):
            if g.get(f"{s}Id") is not None:
                ids[g[f"{s}Team"]] = str(g[f"{s}Id"])
    teams = {}
    for t, i in ids.items():
        if t in R["ppa"][2]:
            teams[i] = {"name": t, "g": R["n_games"].get(t, 0),
                        **{k: [round(float(v), 5) for v in R[k][2][t]] for k, _ in M.STATS}}
    _write(RATINGS["cfb"], {"season": year, "before_week": week, "made": _now().isoformat(timespec="seconds"),
                            "avg": {k: [round(float(R[k][0]), 5), round(float(R[k][1]), 5)] for k, _ in M.STATS},
                            "points": M.points_model(), "teams": teams})
    return len(teams)


def save_nfl_ratings(year):
    """Our NFL EPA and success-rate ratings from every regular-season game so far, keyed by ESPN abbreviation."""
    from . import nflverse as N
    R = {m: N.ratings(year, 99, m, year) for m in ("epa", "sr")}
    teams = {t: {m: [round(v, 5) for v in R[m]["tab"][t]] for m in R} for t in R["epa"]["tab"]}
    _write(RATINGS["nfl"], {"season": year, "games": R["epa"]["games"] // 2, "made": _now().isoformat(timespec="seconds"),
                            "margin": N.margin_model(), "teams": teams})
    return len(teams)


def model_home(lg, home, away, neutral, R):
    """(home win chance, expected home margin) from the saved ratings, or (None, None) when a team isn't rated.
    home/away: ESPN team id (college) or abbreviation (NFL). Same formulas as pp.model.project and pp.nflverse.predict."""
    T = (R or {}).get("teams") or {}
    if home not in T or away not in T:
        return None, None
    h, a = T[home], T[away]
    if lg == "nfl":
        mm = R["margin"]
        e = {m: (h[m][0] + a[m][1]) - (a[m][0] + h[m][1]) for m in ("epa", "sr")}
        mg = mm["a"] * (0 if neutral else 1) + mm["k_epa"] * e["epa"] + mm["k_sr"] * e["sr"]
        return phi(mg / SD["nfl"]), mg
    pm = R["points"]

    def pts(o, d, loc):
        return pm["a"] + pm["b_loc"] * loc + sum(
            pm["b_" + k] * (mu + o[k][0] + d[k][1] + hfa * loc) for k, (mu, hfa) in R["avg"].items())
    lh = 0 if neutral else 1
    mg = pts(h, a, lh) - pts(a, h, -lh)
    return phi(mg / (pm["sd"] * sqrt(2 * (1 - pm["rho"])))), mg


# ---- the log ----

def _now():
    return datetime.now(timezone.utc)


def _kick(s):
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return None


def name(lg, season, typ, week):
    return f"{season}-{lg}-{'post' if typ == 3 else 'w'}{week:0{1 if typ == 3 else 2}d}"


def _files(log=LOG):
    return sorted(Path(log).glob("20*-*-*.json"))


def open_weeks(lg, now, log=LOG):
    """{(season, type, week)} of logged weeks that still have a game without a final score (10 days, then it's given up)."""
    out = set()

    def waiting(g):
        k = _kick(g.get("kick"))
        return g.get("home_score") is None and not g.get("off") and k and now - k < timedelta(days=10)
    for f in _files(log):
        d = _read(f) or {}
        if d.get("league") == lg and any(map(waiting, d["games"].values())):
            out.add((d["season"], d["type"], d["week"]))
    return out


def due(now=None, log=LOG):
    """Every EVERY_H hours, plus every 15 min while a logged game kicks off within KICK_MIN minutes."""
    now = now or _now()
    last = _kick((_read(Path(log) / "last_scan.json") or {}).get("at"))
    if last is None:
        return True
    age = (now - last).total_seconds() / 60
    if age >= EVERY_H * 60 - 5:
        return True
    if age < KICK_EVERY_MIN - 1:
        return False
    for f in _files(log):
        for g in ((_read(f) or {}).get("games") or {}).values():
            k = _kick(g.get("kick"))
            if g.get("home_score") is None and k and now <= k <= now + timedelta(minutes=KICK_MIN):
                return True
    return False


def fetch(lg, season=None, typ=None, week=None):
    """ESPN's scoreboard for one week; with no week, the current one."""
    kw = {} if week is None else {"seasontype": typ, "week": week, "dates": season}
    if lg == "cfb":
        kw.update(groups=80, limit=300)  # every FBS game, not just the top 25
    return get_json("espn", SB["CFB" if lg == "cfb" else "NFL"], max_age_h=0.1, **kw)


def current(lg, get=fetch):
    """(season, type, week) ESPN shows now, or None out of season."""
    d = get(lg)
    for e in d.get("events") or []:
        s, w = e.get("season") or {}, e.get("week") or {}
        if s.get("type") in (2, 3) and w.get("number"):
            return s["year"], s["type"], w["number"]
    return None


def merge_event(e, lg, old, R, now):
    """The log row for one ESPN event (updated copy of `old`), or None when there is nothing to log yet."""
    c = e["competitions"][0]
    team = {x["homeAway"]: x["team"] for x in c["competitors"]}
    st = c["status"]["type"]
    if any((team[s].get("abbreviation") or "TBD") == "TBD" for s in ("home", "away")):
        return None  # a bowl or playoff game whose teams aren't set
    row = dict(old or {})
    if st["state"] == "pre":
        row.pop("off", None)  # a postponed game that is back on
        r = parse_event(e, "CFB" if lg == "cfb" else "NFL")
        row.update(kick=e["date"], away=r["away"], home=r["home"], neutral=bool(c.get("neutralSite")))
        if lg == "nfl":  # ESPN's location is "New York" or "Los Angeles" for two teams each
            row.update(away=r["away_abbr"], home=r["home_abbr"])
        if r["home_spread"] is not None:
            row.update(spread=r["home_spread"], market=round(r["p_home"], 4), total=r["total"], line_at=now.isoformat(timespec="minutes"))
            if row.get("open") is None:
                o = r["open_home_spread"] if r["open_home_spread"] is not None else r["home_spread"]
                # ESPN lists some neutral-site openers the other way round (UCLA-Indiana, Dec 4: opened +11.5, now -14)
                row["open"] = -o if row["neutral"] and abs(o - r["home_spread"]) > 10 > abs(-o - r["home_spread"]) else o
        key = "id" if lg == "cfb" else "abbreviation"
        p, mg = model_home(lg, str(team["home"].get(key)), str(team["away"].get(key)), row["neutral"], R)
        if p is not None:
            row.update(model=round(p, 4), model_margin=round(mg, 1))
    elif not old:
        return None  # never seen before kickoff: no chance was on record, so it can't count
    elif st.get("completed"):
        s = {x["homeAway"]: x.get("score") for x in c["competitors"]}
        try:
            row.update(home_score=int(s["home"]), away_score=int(s["away"]))
        except (TypeError, ValueError):
            pass
    if st.get("name") in ("STATUS_CANCELED", "STATUS_POSTPONED", "STATUS_FORFEIT"):
        row["off"] = True
        row.pop("home_score", None), row.pop("away_score", None)
    return row


def scan(now=None, log=LOG, get=fetch, ratings=None):
    """Update every league's current week, any week with games still to grade, and the bowls from championship week on.
    One league failing never stops the other. Returns {file name: games logged}."""
    now, log, done = now or _now(), Path(log), {}
    _write(log / "last_scan.json", {"at": now.isoformat(timespec="seconds")})  # first, so a stopped scan isn't retried every pass
    for lg in ("cfb", "nfl"):
        R = ratings[lg] if ratings is not None else _read(RATINGS[lg])
        try:
            cur = current(lg, get)
        except Exception as ex:
            print(f"{lg}: ESPN's current week unavailable ({type(ex).__name__})")
            continue  # a slow ESPN must not hold up the injury watch this runs beside
        weeks = open_weeks(lg, now, log) | ({cur} if cur else set())
        if lg == "cfb" and now.month in (12, 1):  # bowls overlap Army-Navy week, and ESPN shows no week before the final
            y = now.year - (now.month == 1)
            weeks |= {(y, 2, 15), (y, 3, 1)} if now.month == 12 else {(y, 3, 1)}
        for wk in sorted(weeks):
            if lg == "nfl" and wk[1:] == PRO_BOWL:
                continue
            try:
                events = get(lg, *wk).get("events") or []
            except Exception as ex:
                print(f"{lg} {wk}: ESPN unavailable ({type(ex).__name__})")
                break
            f = log / f"{name(lg, *wk)}.json"
            d = _read(f) or {"league": lg, "season": wk[0], "type": wk[1], "week": wk[2], "games": {}}
            before = json.dumps(d, sort_keys=True)
            # ratings are for one season: never rate next season's games with them
            rr = R if R and R.get("season") == wk[0] else None
            for e in events:
                try:
                    row = merge_event(e, lg, d["games"].get(str(e["id"])), rr, now)
                except (KeyError, IndexError, TypeError) as ex:
                    print(f"{lg} game {e.get('id')} skipped ({type(ex).__name__})")
                    continue
                if row:
                    d["games"][str(e["id"])] = row
            if d["games"]:
                done[f.stem] = len(d["games"])
                if json.dumps(d, sort_keys=True) != before:
                    _write(f, d)
    return done


# ---- reading it back ----

def graded(log=LOG):
    """Finished, untied games with both chances on record: [{league, week, kick, away, home, model, market, home_won}]."""
    out = []
    for f in _files(log):
        d = _read(f) or {}
        for g in (d.get("games") or {}).values():
            hs, as_ = g.get("home_score"), g.get("away_score")
            if None in (hs, as_, g.get("model"), g.get("market")) or hs == as_:
                continue
            out.append({"league": d["league"], "week": ("post " if d["type"] == 3 else "") + str(d["week"]), "kick": g["kick"],
                        "away": g["away"], "home": g["home"], "model": g["model"], "market": g["market"], "home_won": hs > as_})
    return sorted(out, key=lambda r: (r["league"], r["kick"], r["home"]))


def summary(log=LOG):
    """{league: {n, model right, market right, and each one's average squared miss (lower is better)}}"""
    out = {}
    for r in graded(log):
        s = out.setdefault(r["league"], {"n": 0, "model_right": 0, "market_right": 0, "model_miss": 0.0, "market_miss": 0.0})
        s["n"] += 1
        for k in ("model", "market"):
            s[k + "_right"] += (r[k] >= 0.5) == r["home_won"]
            s[k + "_miss"] += (r[k] - r["home_won"]) ** 2
    for s in out.values():
        s["model_miss"], s["market_miss"] = round(s["model_miss"] / s["n"], 4), round(s["market_miss"] / s["n"], 4)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--if-due", action="store_true")
    ap.add_argument("--ratings", choices=["cfb", "nfl"])
    ap.add_argument("--season", type=int, default=_now().year - (_now().month < 8))
    ap.add_argument("--week", type=int, help="college: use games before this week")
    ap.add_argument("--summary", action="store_true")
    a = ap.parse_args()
    if a.summary:
        return print(json.dumps(summary(), indent=1))
    if a.ratings == "nfl":
        return print("NFL teams rated:", save_nfl_ratings(a.season))
    if a.ratings == "cfb":
        return print("college teams rated:", save_cfb_ratings(a.season, a.week or 99))
    if a.if_due and not due():
        return
    print("game log:", scan())


if __name__ == "__main__":
    main()
