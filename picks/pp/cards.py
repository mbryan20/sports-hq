"""Build the weekly pick cards (data/cards.json + docs/index.html).

Usage: py -m pp.cards --stage draft|final|refresh [--pools yahoo,bto,cfp]
Inputs: slates/<year>-wNN.json (read from the pool sites), research/<year>-wNN-*.json (fresh
research with sources), CFBD cache, Open-Meteo. Market lines are shown for comparison and
used only after the stats model is built (blend for outcome sims, never as a model input).
"""
import argparse, glob, html, json, os, re
from datetime import datetime, timezone, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
import numpy as np
from . import model as M
from .market import lines, NOTE as MARKET_NOTE
from .http import STALE as HTTP_STALE
from .lines import overlay
from .names import norm
from .push import compose as push_compose, _kick_dt, parse_pick, first_lock, _hm
from .sim import sim_game, exact_score_pick, p_cover
from .weather import kickoff_weather, total_adjustment
from . import pools as P
from . import explain

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT.parent / "docs" / "picks"  # served by Sports HQ's GitHub Pages at /picks/
YEAR = 2026
CT = ZoneInfo("America/Chicago")  # cards show "CT"


def current_week(now=None):
    """The week of the next college game. After Army-Navy there is none, but BTO plays on (NFL only): keep counting."""
    now = now or datetime.now(timezone.utc)
    at = [(datetime.fromisoformat(g["startDate"].replace("Z", "+00:00")) + timedelta(hours=12), g["week"]) for g in M.games(YEAR)]
    up = [w for t, w in at if t > now]
    return min(up) if up else max(w for _, w in at) + 1 + (now - max(t for t, _ in at)).days // 7


def logit(p):
    p = min(max(p, 1e-4), 1 - 1e-4)
    return np.log(p / (1 - p))


def blend(pm, pk):
    if pk is None:
        return pm
    return float(1 / (1 + np.exp(-(0.5 * logit(pm) + 0.5 * logit(pk)))))


def short(s, n=12):
    w = s.split()
    return " ".join(w[:n])


def load_research(week):
    adj, notes, at = {}, [], ""
    for f in sorted(glob.glob(str(ROOT / f"research/{YEAR}-w{week:02d}-*.json"))):
        d = json.loads(Path(f).read_text(encoding="utf-8"))
        for a in d.get("adjustments", []):
            adj.setdefault(norm(a["team"]), []).append(a)
        notes += d.get("notes", [])
        at = max(at, d.get("researched_at") or "")
    return adj, notes, at


class Week:
    def __init__(self, week):
        self.week, self.year = week, YEAR
        self.games = [g for g in M.games(YEAR) if g["week"] == week]
        self.bowl_week = not self.games  # after Army-Navy BTO plays bowl and playoff games next to the NFL
        if self.bowl_week:
            self.games = [g for g in M.bowls(YEAR) if g["week"] == week]
        self.by_pair = {(norm(g["awayTeam"]), norm(g["homeTeam"])): g for g in self.games}
        # CFBD lines (cached up to 6h, keeps the opener) with ESPN's current line on top
        # (no CFBD key/budget: a saved copy of any age, else ESPN's scoreboard; market.NOTE says which)
        # Bowl weeks: CFBD and ESPN file every bowl under postseason week 1. Weeks with no college games have no lines
        post = {"post": True} if self.bowl_week else {}
        lw = 1 if self.bowl_week else week
        self.lines = overlay(lines(YEAR, lw, max_age_h=6, games=self.games, **post), lw, YEAR, self.games, **post) if self.games else {}
        self.research, self.notes, self.researched_at = load_research(week)
        self.rng = np.random.default_rng(2026 * 100 + week)
        self._sims = {}

    def find(self, away, home):
        a, h = norm(away), norm(home)
        return self.by_pair.get((a, h)) or self.by_pair.get((h, a))

    def team_adj(self, g, unpriced_only=False):
        adj = {g["homeTeam"]: 0.0, g["awayTeam"]: 0.0}
        why = []
        for t, o in ((g["homeTeam"], g["awayTeam"]), (g["awayTeam"], g["homeTeam"])):
            for a in self.research.get(norm(t), []):
                if unpriced_only and a.get("priced"):
                    continue  # ATS pools center on the market line, which already reflects this news
                adj[t] += a.get("off_pts", 0)
                adj[o] += a.get("def_pts", 0)
                why.append(a)
        try:
            w = kickoff_weather(g)
        except Exception:
            w = None  # weather is a small adjustment; never block a card on it
        wt = total_adjustment(w)
        for t in adj:
            adj[t] += wt / 2
        return adj, why, w

    def sim(self, g):
        if g["id"] not in self._sims:
            adj, why, w = self.team_adj(g)
            mh, ma = M.project(YEAR, self.week, g["homeTeam"], g["awayTeam"], g.get("neutralSite"), adj)
            h, a = sim_game(mh, ma, self.rng)
            self._sims[g["id"]] = {"h": h, "a": a, "why": why, "wx": w, "mh": mh, "ma": ma}
        return self._sims[g["id"]]


MODEL_W = 0.1  # backtest (2026 wks 4-8): stats margin adds ~nothing beyond the market spread
ATS_SD = 14.5  # residual SD of actual margin around the closing spread, same backtest


def fair_margins(W, g):
    """ATS pools: margin sims centered on the current market spread plus research news and a small
    stats tilt. The edge comes from stale pool lines, line points and fresh news, not the raw model."""
    S = W.sim(g)
    m = (S["h"] - S["a"]).astype(float)
    mk = W.lines.get(g["id"])
    adj, _, _ = W.team_adj(g, unpriced_only=True)
    news = adj[g["homeTeam"]] - adj[g["awayTeam"]]
    if not mk:
        return np.rint(m), S
    stats_mu = S["mh"] - S["ma"] - news
    center = -mk["home_spread"] + MODEL_W * (stats_mu - (-mk["home_spread"])) + news
    return np.rint((m - m.mean()) * (ATS_SD / m.std()) + center), S


def anchored(W, g):
    """Method rules 6-7: tiebreaker scores start from market-implied team totals; the stats model
    (with research) may move each team by at most 3 points."""
    S = W.sim(g)
    mk = W.lines.get(g["id"])
    if not mk or mk.get("total") is None:
        return S["h"], S["a"]
    ih, ia = (mk["total"] - mk["home_spread"]) / 2, (mk["total"] + mk["home_spread"]) / 2
    th = ih + float(np.clip(S["mh"] - ih, -3, 3))
    ta = ia + float(np.clip(S["ma"] - ia, -3, 3))
    return (np.maximum(np.rint(S["h"] + th - S["h"].mean()), 0).astype(int),
            np.maximum(np.rint(S["a"] + ta - S["a"].mean()), 0).astype(int))


def yahoo_deadline(y):
    """Yahoo games lock 5 minutes before kickoff; name the first lock from the slate's kicks ('Fri 11/06 6:00 PM' CT)."""
    kicks = [k for k in (_kick_dt(g.get("kick")) for g in y.get("games", [])) if k]
    if not kicks:
        return "Games lock 5 min before kickoff"
    k = min(kicks) - timedelta(minutes=5)
    return f"Games lock 5 min before kickoff; first lock {k:%a} {k.hour % 12 or 12}:{k:%M}{'pm' if k.hour >= 12 else 'am'} CT"


def favors(a, team):
    """True when research item `a` helps `team`'s margin (off_pts < 0 hurts a.team, def_pts > 0 hurts it),
    so a pick's reason never cites news that argues for the other side (Nov 4: 'Sayin out' as the Ohio St. reason)."""
    edge = a.get("off_pts", 0) - a.get("def_pts", 0)
    return (edge if norm(a["team"]) == norm(team) else -edge) > 0


def research_why(S, g, team=None):
    """Most material research item for the game that favors `team`, prefixed with the team it concerns."""
    items = [a for a in S["why"] if abs(a.get("off_pts", 0)) + abs(a.get("def_pts", 0)) >= 1
             and (team is None or favors(a, team))]
    if team is not None:
        net = sum((1 if norm(a["team"]) == norm(team) else -1) * (a.get("off_pts", 0) - a.get("def_pts", 0)) for a in S["why"])
        if net <= 0:
            items = []  # the week's news on balance hurts the pick (Nov 4: Oregon's QB note cited for Ohio St. with Sayin out)
    if not items:
        return None, None
    a = max(items, key=lambda a: abs(a.get("off_pts", 0)) + abs(a.get("def_pts", 0)))
    return short(f"{a['team']}: {a['reason']}"), a["source"]


def ats_why(S, team=None):
    """ATS reasons: unpriced research items that favor `team`, most material first."""
    items = [a for a in S["why"] if not a.get("priced") and (team is None or favors(a, team))]
    return sorted(items, key=lambda a: -(abs(a.get("off_pts", 0)) + abs(a.get("def_pts", 0))))


def market_side_line(W, sg, g, side_home):
    """The market's spread for the pool side (home line flipped for the away side), or None."""
    if g is not None:
        mk = (W.lines.get(g["id"]) or {}).get("home_spread")
        if mk is not None and norm(sg["home"]) != norm(g["homeTeam"]):
            mk = -mk
    else:
        mk = sg.get("market_home_spread")
    return None if mk is None else (mk if side_home else -mk)


COIN_FLIP = 2.5   # spread at or under this = coin flip: compare the books before picking a side


def books_side(W, sg, g, side_home):
    """{book: spread for the pool side} from CFBD's per-book lines (CFB only), or {}."""
    if g is None:
        return {}
    bk = (W.lines.get(g["id"]) or {}).get("books") or {}
    flip = norm(sg["home"]) != norm(g["homeTeam"])
    return {k: (-v if flip else v) * (1 if side_home else -1) for k, v in bk.items()}


def books_note(team, mkt_line, books):
    """'Books split on UTSA (coin flip): DraftKings +1.5, Bovada -1.' when the market line is 2.5 or less and the
    books differ; '' otherwise (Nov 28 logic audit 2: Tulsa@UTSA was a toss-up the books disagreed on)."""
    if mkt_line is None or abs(mkt_line) > COIN_FLIP or len(books) < 2 or len(set(books.values())) < 2:
        return ""
    return (f"Books split on {team} (coin flip): " + ", ".join(f"{k} {v:+g}" for k, v in sorted(books.items()))
            + ". Pick this side only if the edge holds at the worse number.")


def gap_why(line, mkt, p, lp=0):
    """ATS fallback reason: the pool line vs the market, which is the edge when no news favors the side."""
    tail = f"cover {p*100:.0f}%" + (" after line points" if lp else "")
    if mkt is not None and mkt != line:
        return short(f"Pool {line:+g} vs market {mkt:+g}; {tail}")
    return short(f"Cover {p*100:.0f}% vs pool line at current market; top edge")


def src_link(g, research):
    if research:
        return research[0]["source"]
    return f"https://www.espn.com/college-football/game/_/gameId/{g['id']}"


def game_label(g, short_names):
    return f"{short_names.get(g['awayTeam'], g['awayTeam'])} @ {short_names.get(g['homeTeam'], g['homeTeam'])}"


def load_slate(week):
    """This week's slate; if the laptop hasn't read it yet, carry balances forward with no games."""
    f = ROOT / f"slates/{YEAR}-w{week:02d}.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    prev = sorted(glob.glob(str(ROOT / f"slates/{YEAR}-w*.json")))
    s = json.loads(Path(prev[-1]).read_text(encoding="utf-8")) if prev else {"bto": {}, "cfp": {}}
    msg = "Slate not read from the site yet (laptop run missed)."
    s["label"] = f"CFBD week {week} (Yahoo week {week})"
    s["yahoo"] = None
    for k in ("bto", "cfp"):
        s[k] = {**{kk: vv for kk, vv in s.get(k, {}).items() if kk not in ("games", "status")}, "status": msg}
    return s


def build_yahoo(W, slate):
    y = slate["yahoo"]
    if not y:
        return {"id": "yahoo", "title": "Yahoo pick'em (Kosmos, 14)", "deadline": "", "rows": [],
                "status": "Slate not read from Yahoo yet (laptop run missed). Picks post when it is."}
    rows, idx, p_true, fav_home, pub_home, eligible, sims_tb2 = [], [], [], [], [], [], []
    names = {}
    for i, sg in enumerate(y["games"]):
        g = W.find(sg["away"], sg["home"])
        if g is None:
            raise SystemExit(f"Yahoo game not found in CFBD week {W.week}: {sg}")
        names[g["awayTeam"]], names[g["homeTeam"]] = sg["away"], sg["home"]
        home_is_cfbd_home = norm(sg["home"]) == norm(g["homeTeam"])
        S = W.sim(g)
        pm = float((S["h"] > S["a"]).mean())
        mk = W.lines.get(g["id"])
        pk = mk["p_home"] if mk else None
        pt = blend(pm, pk)
        fav = (pk if pk is not None else pm) >= 0.5
        pub = sg["pub"].get(sg["home"] if home_is_cfbd_home else sg["away"], 50) / 100
        # underdog rule: spread <= ~4, model disagrees, 2+ independent signals, most Yahoo players (not the group) on favorite
        signals = []
        dog_home = not fav
        p_dog_model = pm if dog_home else 1 - pm
        if mk:
            spread = abs(mk["home_spread"])
            if p_dog_model > 0.5:
                signals.append("stats model")
            if mk.get("open_spread") is not None:
                move = mk["home_spread"] - mk["open_spread"]  # negative = moved toward home
                if (dog_home and move <= -1) or (not dog_home and move >= 1):
                    signals.append(f"line moved {abs(move):g} toward dog")
            dog_team = g["homeTeam"] if dog_home else g["awayTeam"]
            fav_team = g["awayTeam"] if dog_home else g["homeTeam"]
            for a in S["why"]:
                if (norm(a["team"]) == norm(fav_team) and (a.get("off_pts", 0) < -1 or a.get("def_pts", 0) > 1)) or \
                   (norm(a["team"]) == norm(dog_team) and a.get("off_pts", 0) > 1):
                    signals.append("injury news")
                    break
            pub_fav = pub if fav else 1 - pub
            if spread <= 4.5 and "stats model" in signals and len(signals) >= 2 and pub_fav >= 0.6:
                eligible.append(i)
        else:
            signals.append("no market line")
        rows.append({"g": g, "sg": sg, "pm": pm, "pk": pk, "S": S, "signals": signals, "mk": mk})
        p_true.append(pt); fav_home.append(fav); pub_home.append(pub)
        ah, aa = anchored(W, g)
        h_is_home = norm(sg["home"]) == norm(g["homeTeam"])
        sims_tb2.append((sg["home"], sg["away"], ah if h_is_home else aa, aa if h_is_home else ah))
    p_true, fav_home, pub_home = map(np.array, (p_true, fav_home, pub_home))
    picks, chosen, curve = P.yahoo_optimize(p_true, fav_home, eligible, pub_home, n_opp=y["group_size"] - 1)
    adopted = season_adopt(rows, picks, chosen, fav_home, p_true, pub_home)
    kept = keep_saved_picks(rows, picks, chosen, fav_home, p_true, pub_home, y)

    tb1 = {}
    for away, home in y["tb1"]:
        g = W.find(away, home)
        best, alt = exact_score_pick(*anchored(W, g))
        hn, an = (home, away) if norm(home) == norm(g["homeTeam"]) else (away, home)
        tb1[f"{away} @ {home}"] = {"pick": f"{an} {best[1]}, {hn} {best[0]}", "alt": f"{an} {alt[1]}, {hn} {alt[0]}",
                                   "short": f"TB1 {best[1]}-{best[0]}", "key": (away, home)}
    most, fewest = P.extremes(sims_tb2)

    out = []
    for i, r in enumerate(rows):
        g, sg, S, mk = r["g"], r["sg"], r["S"], r["mk"]
        home_pick = bool(picks[i])
        pick = sg["home"] if home_pick else sg["away"]
        pm = r["pm"] if home_pick else 1 - r["pm"]
        pk = None if r["pk"] is None else (r["pk"] if home_pick else 1 - r["pk"])
        is_dog = i in chosen or (i in adopted and bool(picks[i]) != bool(fav_home[i]))
        rwhy, rsrc = research_why(S, g, pick)
        if i in kept:
            why = kept[i]
        elif i in adopted:
            why = adopted[i]
        elif is_dog:
            why = short(f"Upset: {', '.join(r['signals'])}; Yahoo players on favorite")
        elif rwhy:
            why = rwhy
        elif S["wx"] and total_adjustment(S["wx"]) <= -2 and pm >= 0.5:  # wind never explains a side the stats doubt
            why = short(f"Stats {pm*100:.0f}% win; wind {S['wx']['wind']:.0f} mph lowers scoring")
        else:
            gap = (pm - (pk or pm)) * 100
            if pm < 0.5:  # stats lean the other way; the favorite stays (Nov 5: Northwestern at 49% read "agrees")
                why = f"Stats {pm*100:.0f}%" + (f" vs market {pk*100:.0f}%" if pk is not None else "") + "; favorite kept"
            elif abs(gap) < 8:
                why = f"Stats {pm*100:.0f}% agrees with market"
            elif gap > 0:
                why = f"Stats {pm*100:.0f}%, stronger than market {pk*100:.0f}%"
            else:
                why = f"Stats {pm*100:.0f}% vs market {pk*100:.0f}%; favorite kept"
        tbs = ""
        for k, v in tb1.items():
            if v["key"] == (sg["away"], sg["home"]):
                tbs = v["short"]
        out.append({"game": f"{sg['away']} @ {sg['home']}", "kick": sg["kick"], "pick": pick + (" (dog)" if is_dog else ""),
                    "model": pm, "market": pk, "wager": tbs, "why": why, "source": rsrc or src_link(g, []),
                    "key": f"{sg['away']}@{sg['home']}", "pick_team": pick})
    n_dogs = len(chosen) + sum(1 for i in adopted if bool(picks[i]) != bool(fav_home[i]))
    kept_dogs = [o["pick_team"] for i, o in enumerate(out) if i in kept and bool(picks[i]) != bool(fav_home[i])]
    watch = upset_watch(rows, picks, set(chosen) | set(kept) | set(adopted), pub_home) + group_value(rows, picks, fav_home, p_true, pub_home, y)
    return {
        "id": "yahoo", "title": "Yahoo pick'em (Kosmos, 14)", "deadline": yahoo_deadline(y),
        "rows": out,
        "tiebreakers": [
            *[f"TB1 {k}: <b>{v['pick']}</b> (alt {v['alt']})" for k, v in tb1.items()],
            f"TB2 most points: <b>{most[0][0]}</b> ({most[0][1]*100:.0f}%), alt {most[1][0]} ({most[1][1]*100:.0f}%)",
            f"TB2 fewest points: <b>{fewest[0][0]}</b> ({fewest[0][1]*100:.0f}%), alt {fewest[1][0]} ({fewest[1][1]*100:.0f}%)",
            f"TB2 locks {y['tb2_deadline']}",
        ],
        "notes": [(f"Underdogs: {n_dogs + len(kept_dogs)} ({len(kept_dogs)} your saved picks kept for season value: {', '.join(kept_dogs)}). "
                   if kept_dogs else f"Underdogs: {n_dogs}. ")
                  + f"Weekly sim (10k, before season picks; no weekly prize, for reference only): chance to top the group this week {max(curve)*100:.1f}% vs {curve[0]*100:.1f}% all favorites; {len(eligible)} dogs passed the 4-pt / 2-signal rule.",
                  f"Group: you {y['standings']['me']} pts, rank {y['standings']['rank']}, leader {y['standings']['leader']}."]
                 + watch,
    }


REBUILT = 0.10   # returned under 10% of last season's production (CFBD returning production, PPA share)


def rebuilt_note(teams, week=None):
    """teams: [(CFBD name, label)]. Says how much last season really counts in a rebuilt team's stats rating:
    the prior is worth LAMBDA (~3) games against the games played so far, at m = 0.5 + 0.5 x returning share of
    last year's level. Nov 27 walk-forward (weeks 4-12, 538 games): counting last season less (no floor, a 0.25
    floor, or fading after week 6) all predicted worse (log loss 0.597-0.606 vs 0.593 now), so it stays."""
    try:
        ret = M._ret(YEAR)
    except Exception:
        return None
    low = [(t, label, ret.get(t, {}).get("percentPPA")) for t, label in teams]
    low = [(t, label, r) for t, label, r in low if r is not None and r < REBUILT]
    if not low:
        return None
    played = {}
    if week:
        try:
            played = M.ratings(YEAR, week)["n_games"]
        except Exception:
            played = {}
    lam = M.LAMBDA["pts"]
    parts = []
    for t, label, r in low:
        m = 0.5 + 0.5 * min(max(r, 0.0), 1.0)
        n = played.get(t)
        if n:
            parts.append(f"{label} returned {max(r, 0) * 100:.0f}% of last year's production; last season is "
                         f"{lam / (lam + n) * 100:.0f}% of its rating ({lam:g} games' worth vs {n} played), at {m * 100:.0f}% strength")
        else:
            parts.append(f"{label} returned {max(r, 0) * 100:.0f}% of last year's production; last season counts at {m * 100:.0f}% strength")
    return ("rebuilt roster: " + "; ".join(parts) + ". Counting it less tested worse (Nov 27)")


def cite(a):
    """Linked source with its publish date, so every research claim can be checked: 'on3.com, Oct 31'."""
    m = re.match(r"https?://(?:www\.)?([^/]+)", a.get("source") or "")
    site = m.group(1) if m else ""
    day = ""
    if a.get("published"):
        d = datetime.fromisoformat(a["published"][:10])
        day = f", {d.strftime('%b')} {d.day}"
    return f'<a href="{html.escape(a.get("source") or "")}">{html.escape(site)}{day}</a>' if site else "no source"


def season_flips(rows, picks, fav_home, p_true, pub_home):
    """Season-long value of flipping each open game's pick (pp.yahoo_value). Returns None without a group
    profile, else (base, vals, combo, games, meta, row_index) with one entry per open game."""
    from . import yahoo_value as V
    prof = V.load_profile()
    if not prof:
        return None
    now = datetime.now(timezone.utc)
    games, meta, idx = [], [], []
    for i, r in enumerate(rows):
        start = r["g"].get("startDate")
        if r["mk"] is None or (start and datetime.fromisoformat(start.replace("Z", "+00:00")) <= now):
            continue
        fh = bool(fav_home[i])
        games.append({"p_fav": p_true[i] if fh else 1 - p_true[i], "spread": abs(r["mk"]["home_spread"]),
                      "pub_dog": (1 - pub_home[i]) if fh else pub_home[i], "my_dog": bool(picks[i]) != fh})
        sg = r["sg"]
        meta.append(((sg["home"], sg["away"]) if fh else (sg["away"], sg["home"]), sg["kick"]))
        idx.append(i)
    if not games:
        return None
    # Nov 28, Michael: "Only 1st place in yahoo pool wins anything." So flips are scored by his chance of 1st
    # (percentage points, + = better), never by finishing place. The Nov 27 switch to "protect your place" talked
    # him off Colorado, Virginia and Oklahoma (all won). Keeps the member lean and drop-a-week rule from Nov 27.
    r = V.season_place(games, prof)
    vals = [round((f["first"] - r["first"]) * 100, 2) for f in r["flips"]]
    return r, vals, None, games, meta, idx, prof


MIN_GAIN = 0.05   # points of P(1st); smaller gains are inside the 20k-season sim's noise (~0.1 pt). Same floor as
                  # before the Nov 27 place change.


def keep_saved_picks(rows, picks, chosen, fav_home, p_true, pub_home, y):
    """Where Michael saved the other side and the card's own season sim says that side raises his chance to win
    the group, the card keeps his pick instead of telling him to switch (Nov 12: the card said 'switch Kansas to
    West Virginia' while its own notes said Kansas raised his chance 0.8% -> 1.0%). Flips picks in place.
    Returns {row index: reason}."""
    saved = ((y.get("saved") or {}).get("picks")) or {}
    if not saved:
        return {}
    sv = season_flips(rows, picks, fav_home, p_true, pub_home)
    if not sv:
        return {}
    base, vals, _combo, games, _meta, idx, _prof = sv
    kept = {}
    for j, i in enumerate(idx):
        if i in chosen or vals[j] < MIN_GAIN:
            continue
        sg = rows[i]["sg"]
        mine = saved.get(f"{sg['away']}@{sg['home']}")
        card_side = sg["home"] if picks[i] else sg["away"]
        if not mine or norm(mine) == norm(card_side):
            continue
        if norm(mine) not in (norm(sg["home"]), norm(sg["away"])):
            continue
        picks[i] = not bool(picks[i])
        g = games[j]
        p_side = (1 - g["p_fav"]) if not g["my_dog"] else g["p_fav"]   # the flipped side's win chance
        kept[i] = f"Your pick kept: {mine} wins {p_side * 100:.0f}%, raises your chance of 1st"
    return kept


def season_adopt(rows, picks, chosen, fav_home, p_true, pub_home):
    """Take the other side where the season sim says it improves Michael's expected finish by MIN_GAIN or more
    (Nov 28: only 1st pays, so a flip is adopted only when it raises his chance of 1st).
    Flips picks in place; returns {row index: reason}. Adopts the best flip, then each next one only if the set
    still beats the best single flip (flips interact through the same finishing places)."""
    sv = season_flips(rows, picks, fav_home, p_true, pub_home)
    if not sv:
        return {}
    r, vals, _c, games, _meta, idx, _prof = sv
    cand = sorted((j for j in range(len(idx)) if vals[j] >= MIN_GAIN and idx[j] not in chosen), key=lambda j: -vals[j])
    out = {}
    cur = r["first"]
    for j in cand:
        i = idx[j]
        g = games[j]
        picks[i] = not bool(picks[i])
        if out:     # keep a further flip only if it improves on the card as flipped so far (checker, Nov 27)
            sv2 = season_flips(rows, picks, fav_home, p_true, pub_home)
            if not sv2 or sv2[0]["first"] < cur + MIN_GAIN / 100:
                picks[i] = not bool(picks[i])
                continue
            cur = sv2[0]["first"]
        else:
            cur = r["first"] + vals[j] / 100
        side_pub = g["pub_dog"] if not g["my_dog"] else 1 - g["pub_dog"]
        sg = rows[i]["sg"]
        side = sg["home"] if picks[i] else sg["away"]
        out[i] = short(f"Season: {side} raises your chance of 1st {r['first'] * 100:.1f}% to {cur * 100:.1f}% "
                       f"({side_pub * 100:.0f}% of Yahoo on {side})")
    return out


def group_value(rows, picks, fav_home, p_true, pub_home, y):
    """Season-long value of taking the other side in each open game (pp.yahoo_value.season_place), as card notes."""
    sv = season_flips(rows, picks, fav_home, p_true, pub_home)
    if not sv:
        return []
    r, vals, _c, games, meta, _idx, prof = sv
    st = y["standings"]
    rk = r["rank"]
    drop = "the drop-a-week rule, " if r["drop_rule"] else ""
    out = [f"Season outlook (you're #{st['rank']}, {st['leader'] - st['me']} back): expected finish {r['place']:.2f}; "
           f"{r['hold'] * 100:.0f}% to finish #{rk} or better; {r['first'] * 100:.1f}% to win. Simulated with {drop}"
           f"each member's own habits over {len(prof['weeks'])} weeks and Yahoo's pick % (all Yahoo players, not your "
           f"group: the group's own picks show only after each game locks)."]
    order = sorted(range(len(games)), key=lambda i: -vals[i])
    shown = [i for i in order if abs(vals[i]) >= MIN_GAIN][:5] or order[:3]
    out.append("Taking the other side (open games), effect on your chance of 1st (only 1st pays):")
    for i in shown:
        (fav, dog), kick = meta[i]
        g = games[i]
        f = r["flips"][i]
        side, other = (fav, dog) if g["my_dog"] else (dog, fav)
        out.append(f"{side} instead of {other} ({kick}): chance of 1st {r['first'] * 100:.1f}% → {f['first'] * 100:.1f}% "
                   f"(expected finish {r['place']:.2f} → {f['place']:.2f}); {side} wins "
                   f"{(g['p_fav'] if g['my_dog'] else 1 - g['p_fav']) * 100:.0f}%, "
                   f"{(1 - g['pub_dog'] if g['my_dog'] else g['pub_dog']) * 100:.0f}% of Yahoo players on {side}")
    if not any(v >= MIN_GAIN for v in vals):
        out.append("No other side raises your chance of 1st: the card's picks are the best for the season.")
    return out


WATCH_MAX_FAV = 0.55   # our stats give the favorite this or less
WATCH_GAP = 0.10       # or our stats sit this far below the betting odds on the favorite


def upset_watch(rows, picks, chosen, pub_home, limit=4):
    """'Upset watch': favorites on the card that our numbers only barely back, so Michael can weigh a
    contrarian pick himself. Betting odds = the win chance implied by sportsbook moneylines, vig removed.
    Games that have kicked off are left out."""
    now = datetime.now(timezone.utc)
    cands = []
    for i, r in enumerate(rows):
        if i in chosen or r["pk"] is None:
            continue
        start = r["g"].get("startDate")
        if start and datetime.fromisoformat(start.replace("Z", "+00:00")) <= now:
            continue
        home_pick = bool(picks[i])
        fav_p = r["pm"] if home_pick else 1 - r["pm"]
        fav_mk = r["pk"] if home_pick else 1 - r["pk"]
        if fav_p > WATCH_MAX_FAV and fav_mk - fav_p < WATCH_GAP:
            continue
        sg = r["sg"]
        fav, dog = (sg["home"], sg["away"]) if home_pick else (sg["away"], sg["home"])
        group_dog = (1 - pub_home[i]) if home_pick else pub_home[i]
        extra = [s for s in r["signals"] if s not in ("stats model", "no market line", "injury news")]
        bits = [f"our stats give {dog} {(1 - fav_p) * 100:.0f}%", f"betting odds {(1 - fav_mk) * 100:.0f}%",
                f"{group_dog * 100:.0f}% of Yahoo players on {dog}"] + extra
        rebuilt = rebuilt_note([(r["g"]["homeTeam"], sg["home"]), (r["g"]["awayTeam"], sg["away"])], r["g"].get("week"))
        if rebuilt:
            bits.append(rebuilt)
        news = sorted((a for a in r["S"]["why"] if abs(a.get("off_pts", 0)) + abs(a.get("def_pts", 0)) >= 0.3),
                      key=lambda a: -(abs(a.get("off_pts", 0)) + abs(a.get("def_pts", 0))))[:2]
        cands.append((fav_p, html.escape(f"{dog} over {fav} ({sg['kick']}): " + "; ".join(bits))
                      + "".join(f"; {html.escape(a['team'] + ': ' + a['reason'])} ({cite(a)})" for a in news)))
    cands.sort(key=lambda t: t[0])
    if not cands:
        return []
    return ["Upset watch (favorites our stats doubt or disagree with; your call):"] + [t for _, t in cands[:limit]]


def cfp_legal_plans(table, balance, min_wager, keep=None, locked=False):
    """(best, alternate) among sizes the pool allows: every bet at least min_wager (Nov 12: notes offered
    2 x 10,713 when the minimum was 11,904). Ranked by expected prize when the rows have it (Nov 27), else
    P(1st); keep=(bets, fraction) of the posted card holds that size unless another is P.KEEP_MARGIN
    better (always, once the pool has locked). The alternate is the best legal row with a different
    (bets, fraction); None when there is none."""
    legal = [r for r in table if int(balance * r["frac"] / r["bets"]) >= min_wager] or table[:1]
    legal = sorted(legal, key=lambda r: (-r.get("ev", 0), -r["p_first"], -r["p_top3"]))
    best = P.keep_or_best(legal, legal[0], keep, lambda r: (r["bets"], r["frac"]),
                          margin=float("inf") if locked else P.KEEP_MARGIN)
    alt = next((r for r in legal[1:] if (r["bets"], r["frac"]) != (best["bets"], best["frac"])), None)
    return best, alt


def opponent_profile():
    """data/opponent_profile.json (anonymous rival habits, rebuilt by py -m pp.opponents); {} if missing."""
    try:
        return json.loads((ROOT / "data/opponent_profile.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def private_cfp_rivals(field):
    """Each rival's own CFP habits from the PRIVATE report (pp.opponents writes POOL_OPP_DIR/opponent_report.json on
    the laptop; names never leave it), matched to the slate's anonymous field by balance. Returns
    [(wager shares, sides per week) or None] for each balance above 0, or None when the report is missing."""
    try:
        from .opponents import POOL_OPP_DIR
        rep = json.loads((POOL_OPP_DIR / "opponent_report.json").read_text(encoding="utf-8")).get("cfp") or {}
    except (OSError, ValueError, ImportError):
        return None
    by_bal = {}
    for v in rep.values():
        by_bal.setdefault(round(float(v.get("balance", -1))), []).append((v.get("fracs") or [], v.get("bets_mean") or 1))
    out = []
    for b in field:
        if b <= 0:
            continue
        lst = by_bal.get(round(float(b)))
        out.append(lst.pop(0) if lst else None)
    return out if any(out) else None


def posted_size(week, pool, balance, fracs):
    """(number of bets, share of balance snapped to fracs, "equal"/"lean" split) of the card already posted
    this week (data/published), so a recheck keeps that size unless another is clearly better. None when
    nothing is posted or the wagers don't match a size the sim tries."""
    try:
        prev = json.loads((ROOT / f"data/published/{YEAR}-w{week:02d}-{pool}.json").read_text())
        w = [int(re.sub(r"[^\d]", "", str(v.get("wager", ""))) or 0) for v in prev.values()]
    except (OSError, ValueError, AttributeError):
        return None
    if not w or not all(w) or not balance:
        return None
    share = sum(w) / balance
    snap = min(fracs, key=lambda f: abs(f - share))
    if abs(snap - share) > 0.05:
        return None
    return len(w), snap, "lean" if max(w) >= 1.5 * min(w) else "equal"   # bto_split rounds an even split to $10


def sizing_note(best, table, unit, key, locked=False):
    """Expected-prize sizing line, plus why the posted size was kept when a better one exists."""
    top = max(table, key=lambda r: r.get("ev", 0))
    out = f"expected prize ${best['ev']:,.0f}" + (f", paid {best['p_paid'] * 100:.0f}% of the time." if "p_paid" in best else ".")
    if key(top) != key(best) and top["ev"] > best["ev"]:
        if locked:
            out += " Picks are locked, so the posted size stays."
        else:
            out += (f" Kept the posted size: {unit(top)} is only {(top['ev'] / best['ev'] - 1) * 100:.0f}% better"
                    f" (${top['ev']:,.0f}); it changes only at {P.KEEP_MARGIN * 100:.0f}%+.")
    return out


def cfp_locked(c, week, now=None):
    """True once this week's CFP picks are locked: the slate's cfp.deadline (ISO) has passed, or a game among
    Michael's saved picks (cfp.saved; the posted card's games when none were read) has kicked off (picking any
    game locks ALL CFP picks at its kickoff; site notice Nov 25)."""
    now = now or datetime.now(ZoneInfo("America/Chicago"))
    try:
        if c.get("deadline") and now >= datetime.fromisoformat(c["deadline"]):
            return True
    except ValueError:
        pass
    keys = {b["key"] for b in (c.get("saved") or {}).get("bets") or [] if b.get("key")}
    if not keys:
        try:
            keys = set(json.loads((ROOT / f"data/published/{YEAR}-w{week:02d}-cfp.json").read_text()))
        except (OSError, ValueError):
            return False
    kicks = [_kick_dt(g.get("kick")) for g in c.get("games") or [] if f"{g['away']}@{g['home']}" in keys]
    return any(k and k <= now for k in kicks)


def bto_bet_started(b, week, now=None):
    """True once a game Michael has a saved BTO bet on has kicked off (each BTO game locks at its own kickoff). When his
    saved bets couldn't be read, the posted card's games stand in for them; read and empty means nothing is locked in."""
    now = now or datetime.now(ZoneInfo("America/Chicago"))
    saved = b.get("saved") or {}
    if saved and not saved.get("unread"):
        keys = {x["key"] for x in saved.get("bets") or [] if x.get("key")}
    else:
        try:
            keys = set(json.loads((ROOT / f"data/published/{YEAR}-w{week:02d}-bto.json").read_text()))
        except (OSError, ValueError):
            return False
    return any(g.get("locked") or ((k := _kick_dt(g.get("kick"))) and k <= now)
               for g in b.get("games") or [] if f"{g['away']}@{g['home']}" in keys)


def hold_locked(cards, slate, week, now=None):
    """Nov 27: once this week's CFP picks are locked (cfp_locked), a later run keeps the posted CFP card instead of
    re-picking on fresh lines; nothing can change on the site, so a new pick would only be a false CHANGE.
    Dec 3: the same for BTO once one of his saved bets has kicked off. The builder skips started games, so the Thu 8pm
    run would otherwise drop that bet and spread his whole balance over the other games."""
    c = slate.get("cfp") or {}
    if c.get("games") and cfp_locked(c, week, now):
        _hold_posted(cards, "cfp", week, "Locked: picks as posted (nothing can change on the site).")
    b = slate.get("bto") or {}
    if b.get("games") and bto_bet_started(b, week, now):
        _hold_posted(cards, "bto", week, "One of your bets has kicked off, so the card stays as posted.")


def _hold_posted(cards, pid, week, status):
    """Swap the fresh card for the one already on the page this week (no-op when none is posted)."""
    try:
        old = json.loads((ROOT / "data/cards.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    if (old.get("meta") or {}).get("week") != week:
        return
    prev = next((x for x in old.get("cards") or [] if x.get("id") == pid and x.get("rows")), None)
    for i, card in enumerate(cards):
        if card["id"] == pid and prev:
            rows = [{k: v for k, v in r.items() if k not in ("changed", "was")} for r in prev["rows"]]
            notes = [n for n in prev.get("notes") or [] if "Different questions: who wins vs who covers." not in n]
            cards[i] = {**prev, "rows": rows, "notes": notes,   # cross_pool_notes adds those notes back once
                        "status": status}


def cross_pool_notes(cards):
    """When Yahoo (who wins) and an ATS pool (who covers) take different teams in one game, say so on the ATS card,
    so the two picks don't read as a contradiction."""
    y = next((c for c in cards if c["id"] == "yahoo"), None)
    if not y:
        return
    by_teams = {frozenset(norm(t) for t in r["key"].split("@")): r for r in y["rows"]}
    for c in cards:
        if c["id"] not in ("cfp", "bto"):
            continue
        for r in c["rows"]:
            yr = by_teams.get(frozenset(norm(t) for t in r["key"].split("@")))
            if yr and norm(yr["pick_team"]) != norm(r["pick_team"]):
                c.setdefault("notes", []).append(
                    f"{r['game']}: Yahoo has {yr['pick_team']} to win ({yr['model'] * 100:.0f}%); {c['title'].split(' ')[0]} "
                    f"takes {r['pick']} ({r['why']}). "
                    f"Different questions: who wins vs who covers.")


def build_cfp(W, slate):
    c = slate["cfp"]
    if not c.get("games"):
        return {"id": "cfp", "title": "CFP 2026 points pool", "deadline": "Locks Sat 11:00am CT",
                "status": c["status"], "rows": [],
                "notes": [f"Balance {c.get('balance', 0):,} (#{c.get('rank', '?')}); leader {c.get('leader', 0):,}. Must wager 50-100%.",
                          "Rebuy window: a bust before 11am Nov 7 can be reset to 10,000 for $25 (your call)." if c.get("rebuy_deadline") and not c.get("rebuy_used") else ""]}
    return build_cfp_slate(W, slate)


def build_cfp_slate(W, slate):
    c = slate["cfp"]
    cands = []
    for sg in c["games"]:
        g = W.find(sg["away"], sg["home"]); m, S = fair_margins(W, g)
        home_line = sg["home_spread"]
        if norm(sg["home"]) != norm(g["homeTeam"]):
            m = -m
        ph = p_cover(m, home_line)
        sh = ph >= 0.5
        S = {**S, "why": ats_why(S, sg["home"] if sh else sg["away"])}
        cands.append({"sg": sg, "g": g, "S": S, "home": sh, "p": ph if sh else 1 - ph, "mkt": W.lines.get(g["id"]),
                      "line": home_line if sh else -home_line, "mkt_line": market_side_line(W, sg, g, sh)})
    cands.sort(key=lambda x: -x["p"])
    wl = c.get("weeks_left") or P.weeks_left_for("cfp", W.week)
    each = private_cfp_rivals(c["field"])
    n_each = sum(1 for e in (each or []) if e)
    _, table = P.cfp_plan(c["balance"], c["field"], [x["p"] for x in cands], weeks_left=wl,
                          rebuy_ok=not c.get("rebuy_used") and c.get("rebuy_window", True), payouts=P.CFP_PAYOUTS,
                          opp_profile=opponent_profile().get("cfp"), opp_each=each)
    ps = posted_size(W.week, "cfp", c["balance"], sorted({r["frac"] for r in table}))
    locked = bool(ps) and cfp_locked(c, W.week)
    best, alt = cfp_legal_plans(table, c["balance"], c.get("min_wager", 0), keep=ps[:2] if ps else None, locked=locked)
    legal = [r for r in table if int(c["balance"] * r["frac"] / r["bets"]) >= c.get("min_wager", 0)] or [best]
    nb = best["bets"]; stake = int(c["balance"] * best["frac"] / nb)
    rows = []
    for x in cands[:nb]:
        team = x["sg"]["home"] if x["home"] else x["sg"]["away"]
        rows.append({"game": f"{x['sg']['away']} @ {x['sg']['home']}", "pick": f"{team} {x['line']:+g}", "model": x["p"], "market": 0.5,
                     "wager": f"{stake:,}", "why": short(f"{x['S']['why'][0]['team']}: {x['S']['why'][0]['reason']}") if x["S"]["why"] else gap_why(x["line"], x["mkt_line"], x["p"]),
                     "source": src_link(x["g"], x["S"]["why"]), "key": f"{x['sg']['away']}@{x['sg']['home']}", "pick_team": team})
    def side(x):
        team = x["sg"]["home"] if x["home"] else x["sg"]["away"]
        why = short(f"{x['S']['why'][0]['team']}: {x['S']['why'][0]['reason']}") if x["S"]["why"] else "next-best edge vs pool line"
        return f"{team} {x['line']:+g} (cover {x['p']*100:.0f}%): {why}"

    # the next-best sides, so a primary pick never hides options worth a look (each has a breakdown below)
    alts = [f"Also worth a look: {side(x)}" for x in cands[nb:nb + 3]]
    if alt and alt["bets"] > 1:
        alts.append(f"Split option: {' + '.join(side(x).split(' (')[0] for x in cands[:alt['bets']])}, "
                    f"{int(c['balance'] * alt['frac'] / alt['bets']):,} each → expected prize ${alt['ev']:,.0f}, P(1st) {alt['p_first']*100:.1f}%.")
    return {"id": "cfp", "title": "CFP 2026 points pool", "deadline": "Locks Sat 11:00am CT", "rows": rows,
            "notes": [f"Sizing sim (10k seasons, {wl} week{'s' if wl > 1 else ''} left, 12 places paid ${P.CFP_PAYOUTS[0]:,} to ${P.CFP_PAYOUTS[-1]}): "
                      f"{nb} bet(s), {best['frac']*100:.0f}% of {c['balance']:,}{', then ' + best['later'] + ' next week' if wl > 1 else ''} → "
                      + sizing_note(best, legal, lambda r: f"{r['bets']} bet(s) at {r['frac']*100:.0f}%", lambda r: (r["bets"], r["frac"]), locked)
                      + f" P(1st) {best['p_first']*100:.1f}%." + (" Assumes $25 rebuy if busted this week." if best["rebuy"] else "")
                      + (f" Rivals: {n_each} of {sum(1 for b in c['field'] if b > 0)} bet like their own weeks 2-12 history; the rest like the field."
                         if n_each else " Rivals: field-level habits (no private rival file on this machine)."),
                      ] + ([f"Alternate: {alt['bets']} bet(s) at {alt['frac']*100:.0f}% → expected prize ${alt['ev']:,.0f}, P(1st) {alt['p_first']*100:.1f}%."] if alt else [])
                     + alts + ([c["note"]] if c.get("note") else [])}


def build_bto(W, slate):
    b = slate["bto"]
    if b.get("mode") == "playoff":
        return build_bto_playoff(b)
    if not b.get("games"):
        return {"id": "bto", "title": "BTO Beat the Odds", "deadline": "Deadline shows once BTO posts the games",
                "status": b["status"], "rows": [],
                "notes": [f"Balance ${b.get('balance', 0):,} ({b.get('balance_note', '')}), #{b.get('rank', '?')} of {b.get('players', 49)}; mode {b.get('mode', '?')}" + (": exactly 3 bets incl. Big Game, 50%+ of balance, 4 line points." if b.get("mode") in ("Three Bet", "three") else "."),
                          f"Playoff line (12th) ${b.get('twelfth', 0):,}; leader ${b.get('leader', 0):,}."]}
    return build_bto_slate(W, slate)


def build_bto_playoff(b):
    """Playoff round (from Dec 30 2026): five shared games ranked in order of preference, a side on each, no wagers or
    line points. The ranking is hand-researched in the slate (`ranking`: [{pick, game, p, why, source}], most wanted
    first; RUNBOOK "BTO playoffs"). No card rows: the wager checks, sizing sim and grader don't fit this format."""
    rk = b.get("ranking") or []
    order = "; ".join(f"{i}. {r['pick']}" for i, r in enumerate(rk, 1))
    return {"id": "bto", "title": "BTO Beat the Odds", "deadline": b.get("deadline_text", ""), "rows": [], "n_picks": len(rk),
            "status": f"{b['status']} {'Your sides' if b.get('locked') else 'Rank'}: {order}." if rk else b["status"],
            "notes": [f"<b>{i}. {html.escape(r['pick'])}</b> ({html.escape(r['game'])}): about {r['p'] * 100:.0f}%. "
                      f"{html.escape(r['why'])} <a href=\"{html.escape(r['source'])}\">link</a>" for i, r in enumerate(rk, 1)]
                     + [html.escape(n) for n in b.get("notes") or []]}


def build_bto_slate(W, slate):
    from .nfl import nfl_sim
    b = slate["bto"]
    cands = []
    for sg in b["games"]:
        if sg.get("locked"):
            continue
        if sg["league"] == "CFB":
            g = W.find(sg["away"], sg["home"]); m, S = fair_margins(W, g)
            if norm(sg["home"]) != norm(g["homeTeam"]):
                m = -m
        else:
            g = None
            m, src, why = nfl_sim(sg, W.rng)
            if why and why[0].get("source"):
                src = why[0]["source"]  # link the article behind the row's reason, not the scoreboard
        for side_home in (True, False):
            line = sg["home_spread"] if side_home else -sg["home_spread"]
            mm = m if side_home else -m
            if sg["league"] == "CFB":
                why = ats_why(S, sg["home"] if side_home else sg["away"]); src = src_link(g, why)
            cands.append({"sg": sg, "home": side_home, "margin": mm, "line": line, "p": p_cover(mm, line), "src": src, "why": why,
                          "mkt_line": market_side_line(W, sg, g, side_home), "books": books_side(W, sg, g, side_home)})
    if b["mode"] == "one":
        # One Bet: exactly 1 game, Big Game not required, all 4 line points on it. Rank each side by its
        # cover chance after the line points (Nov 11: the old loop always seeded the Big Game and only
        # checked the count after adding a second game, so it put all 16 games on the card).
        ranked = sorted(((P.allocate_line_points([c["margin"]], [c["line"]])[1][0], i) for i, c in enumerate(cands)), reverse=True)
        top = keep_saved_one_bet(ranked, cands, (b.get("saved") or {}).get("bets"))
        pick = [cands[top]]
        kept = [] if top == ranked[0][1] else ["Your saved bet stays: no other side is a clear upgrade (60%+ and 10+ points better)."]
        alts, seen = [], {id(pick[0]["sg"])}
        for p1, i in ranked:
            c = cands[i]
            if id(c["sg"]) in seen:
                continue
            seen.add(id(c["sg"]))
            team = c["sg"]["home"] if c["home"] else c["sg"]["away"]
            mine = {x["key"] for x in (b.get("saved") or {}).get("bets") or []}
            alts.append(f"Also worth a look: {team} {c['line']+4:+g} (LP 4), cover {p1*100:.0f}% (kicks off {c['sg'].get('kick', '?')})"
                        + (" (other side of your saved bet)" if f"{c['sg']['away']}@{c['sg']['home']}" in mine
                           and norm(team) not in {parse_pick(x["pick"])[0] for x in b["saved"]["bets"]} else ""))
            if len(alts) == 2:
                break
    else:
        alts, kept = [], []
        big = max((c for c in cands if c["sg"].get("big")), key=lambda c: c["p"])
        others = sorted((c for c in cands if not c["sg"].get("big") and c["sg"] is not big["sg"]), key=lambda c: -c["p"])
        seen, pick = set(), [big]
        for c in others:
            k = id(c["sg"])
            if k not in seen:
                seen.add(k); pick.append(c)
            if len(pick) == {"three": 3}.get(b["mode"], 4):
                break
    lp, probs = P.allocate_line_points([c["margin"] for c in pick], [c["line"] for c in pick])
    wl = b.get("weeks_left") or P.weeks_left_for("bto", W.week)
    pot = 75 * b.get("players", 49)   # $75 buy-in each (pool-rules.md); how many paid is not confirmed, so all players
    ps = posted_size(W.week, "bto", b["balance"], (0.25, 0.35, 0.5, 0.65, 0.8, 1.0))
    allow = all_in_ok("bto", W.week)
    best, table = P.bto_plan(b["balance"], b["field"], probs, b["mode"], wl, pot=pot,
                             keep=(ps[1], ps[2]) if ps and ps[0] == len(probs) else None, allow_all_in=allow)
    safe_table = [r for r in table if not r.get("needs_yes")] or table
    rows = []
    for c, l, p, s in zip(pick, lp, probs, best["stakes"]):
        team = c["sg"]["home"] if c["home"] else c["sg"]["away"]
        rows.append({"game": f"{c['sg']['away']} @ {c['sg']['home']}" + (" ★" if c["sg"].get("big") else ""),
                     "pick": f"{team} {c['line']+l:+g}" + (f" (LP {l:g})" if l else ""), "model": p, "market": None,
                     "wager": f"${s:,}", "why": (short(f"{c['why'][0]['team']}: {c['why'][0]['reason']}") if "team" in c["why"][0] else short(c["why"][0]["reason"]))
                     if c["why"] else gap_why(c["line"], c["mkt_line"], p, l),
                     "source": c["src"], "key": f"{c['sg']['away']}@{c['sg']['home']}", "pick_team": team})
    vs = saved_vs_card(cands, (b.get("saved") or {}).get("bets"), rows)
    return {"id": "bto", "title": "BTO Beat the Odds", "deadline": "Due Fri 8:00pm CT (games lock at kickoff)", "rows": rows,
            **({"saved_vs": vs} if vs else {}),
            "notes": [BTO_GOAL] + [n for c in pick for n in [books_note(c["sg"]["home"] if c["home"] else c["sg"]["away"],
                                                                         c["mkt_line"], c.get("books") or {})] if n]
                     + ([f"Your saved bet differs. {vs[0].upper() + vs[1:]}."] if vs else []) + [f"Sizing sim ({wl} week{'s' if wl > 1 else ''} left, ${pot:,} pot if all {b.get('players', 49)} paid): {best['frac']*100:.0f}% of ${b['balance']:,}{'' if len(rows) == 1 else ', ' + best['split'] + ' split'}"
                 f"{', then ' + best['later'] + ' in later weeks' if wl > 1 else ''} → "
                 + sizing_note(best, safe_table, lambda r: f"{r['frac']*100:.0f}% ({r['split']})", lambda r: (r["frac"], r["split"]))
                 + f" P(top 12) {best['p_top12']*100:.0f}%, P(top 4) {best['p_top4']*100:.0f}%."]
                 + all_in_note(best, table, b["balance"], b["mode"], allow) + kept + alts}


# Every card shows its goal in one line (job-rules.md Every job rule 3e, Nov 28). Source: the live BTO rules page,
# docs/picks/method/pool-rules.md.
BTO_GOAL = "Goal: prize money. BTO pays the top 3 (4th gets the buy-in back) and the top-12 playoffs pay too (rules page)."


def all_in_ok(pool, week):
    """True only when Michael typed a yes to betting everything this week: data/all_in_ok.json {"bto": [14]}.
    Claude adds the week number only after his typed yes in chat (job-rules.md Every job rule 3c)."""
    try:
        return int(week) in (json.loads((ROOT / "data/all_in_ok.json").read_text()).get(pool) or [])
    except (OSError, ValueError, AttributeError, TypeError):
        return False


def all_in_note(best, table, balance, mode, allow):
    """One line: all-in next to the card's size, so he can choose it himself (rule 3c: show a stake that keeps
    him alive next to any bigger one). Empty when the card already bets 100% (forced or his yes)."""
    if mode == "one":
        return ["One Bet mode: the rules make you bet 100% on one game this week."]
    if allow:
        return [f"All-in this week: you said yes, so the card bets {best['frac']*100:.0f}%."]
    ai = max((r for r in table if r.get("needs_yes")), key=lambda r: r.get("ev", 0), default=None)
    if not ai or "ev" not in ai or "ev" not in best:
        return []
    every = " this week and every week after" if ai.get("later") == "all-in" else ""
    return [f"Not all-in without your yes: betting all ${balance:,}{every} would be worth about ${ai['ev']:,.0f} in expected prize "
            f"vs ${best['ev']:,.0f} at {best['frac']*100:.0f}%, with P(top 12) {ai['p_top12']*100:.0f}% vs {best['p_top12']*100:.0f}%; "
            f"if every bet loses, your season ends. Tell Claude yes and the card switches, for this week only."]


def keep_saved_one_bet(ranked, cands, saved_bets):
    """One Bet mode: index of the side to post. His saved bet stays unless the best side is >= 60% AND 10+ points
    better (Michael, Nov 28: no switch on a toss-up; job-rules.md Pool Picks). Dec 24: a half-point market move put
    James Madison (66%) over the DET -1.5 (63%) he had already saved from Wednesday's card.
    ranked = [(cover chance with 4 line points, index)], best first."""
    from .push import CHANGE_MARGIN, CHANGE_MIN
    best_p, best_i = ranked[0]
    if len(saved_bets or []) != 1:
        return best_i
    bet = saved_bets[0]
    team, line = parse_pick(bet["pick"])
    for p, i in ranked:
        c = cands[i]
        if (f"{c['sg']['away']}@{c['sg']['home']}" == bet["key"] and line == c["line"] + 4
                and norm(c["sg"]["home"] if c["home"] else c["sg"]["away"]) == team):
            return best_i if best_p >= CHANGE_MIN and best_p - p >= CHANGE_MARGIN else i
    return best_i


def saved_vs_card(cands, saved_bets, rows):
    """'Your SF -0.5 covers 58% vs the card's MIN +8.5 (LP 4) 68%' when his saved ATS bets differ from the card,
    so the CHANGE line says how much the card's pick beats his, not only why it likes its own. None if they match
    or a saved bet isn't on the slate."""
    card_k = {(r["key"], norm(r["pick_team"])) for r in rows}
    mine = []
    for bet in saved_bets or []:
        team, line = parse_pick(bet["pick"])
        if line is None:
            return None
        c = next((c for c in cands if f"{c['sg']['away']}@{c['sg']['home']}" == bet["key"]
                  and norm(c["sg"]["home"] if c["home"] else c["sg"]["away"]) == team), None)
        if c is None:
            return None
        mine.append((bet["key"], team, bet["pick"], p_cover(c["margin"], line)))
    if not mine or {(k, t) for k, t, _, _ in mine} == card_k:
        return None
    yours = "; ".join(f"{pk} {pc * 100:.0f}%" for _, _, pk, pc in mine)
    ours = "; ".join(f"{r['pick']} {r['model'] * 100:.0f}%" for r in rows)
    return f"cover chance: yours {yours} vs card {ours}"


def build_survivor():
    return {"id": "survivor", "title": "Guhy NFL survivor", "deadline": "", "status": "Eliminated in Week 7 (NYJ). No picks needed.", "rows": []}


def mark_changes(card, stage, week, since=None):
    """Flag picks that changed since the last posted card (Sat refresh, or a midweek recheck built with
    --stage refresh --label ...), and save what was posted (team, pick text with line, wager) for the
    Tuesday postmortem. A changed line or wager on the same team counts as a change too (Nov 26: Michael
    wanted every rerun to show old pick -> new pick). With nothing changed, the card says so at the top."""
    pub = ROOT / f"data/published/{YEAR}-w{week:02d}-{card['id']}.json"
    prev = json.loads(pub.read_text()) if pub.exists() else {}

    def text(o):
        return " ".join(str(x) for x in (o.get("pick"), o.get("wager")) if x) if isinstance(o, dict) else str(o)
    for r in card["rows"]:
        o = prev.get(r["key"])
        old = o.get("team") if isinstance(o, dict) else o
        same_bet = not isinstance(o, dict) or (o.get("pick"), o.get("wager")) == (r["pick"], r["wager"])
        r["changed"] = bool(stage == "refresh" and old and (old != r["pick_team"] or not same_bet))
        if r["changed"]:
            r["was"] = text(o)
        elif stage == "refresh" and prev and r["key"] not in prev:
            # the pick moved to a game the last card didn't play (ATS pools re-rank on fresh lines)
            dropped = [v.get("pick", k) if isinstance(v, dict) else v for k, v in prev.items()
                       if k not in {x["key"] for x in card["rows"]}]
            r["changed"], r["was"] = True, ("not on last card; dropped " + ", ".join(dropped)) if dropped else "not on last card"
    if stage == "refresh" and prev:
        keys = {x["key"] for x in card["rows"]}
        gone = [text(v) for k, v in prev.items() if k not in keys]
        when = f" since {since}" if since else ""
        if not any(r["changed"] for r in card["rows"]) and not gone:
            card["status"] = f"No changes{when}." + (" " + card["status"] if card.get("status") else "")
        elif gone and not any(str(r.get("was", "")).startswith("not on last card") for r in card["rows"]):
            card["status"] = f"Dropped{when}: {', '.join(gone)}." + (" " + card["status"] if card.get("status") else "")
    card["rows"].sort(key=lambda r: not r["changed"])
    if card["rows"]:
        pub.parent.mkdir(parents=True, exist_ok=True)
        pub.write_text(json.dumps({r["key"]: {"team": r["pick_team"], "pick": r["pick"], "wager": r["wager"],
                                              "game": r["game"], "stage": stage} for r in card["rows"]}, indent=1))


# Live stale-line gaps: pp.lines writes docs/data/pick_lines.json every 2h Wed-Sat (run.yml), so the
# page reads it in the browser instead of waiting for the next card build.
GAPS_HTML = """<section id="gaps" hidden><h2>Pool lines vs market now</h2><p class="meta" id="gaps-up"></p>
<table class="gt"><thead><tr><th>Pool</th><th>Pool line (value side)</th><th>Market</th><th>Gap</th></tr></thead><tbody id="gaps-rows"></tbody></table>
<p class="meta">Bold = 1.5+ points or a key number gained (push sent once per game). Edges only; picks above already price them.</p></section>
<script>
fetch("../data/pick_lines.json?t=" + Date.now()).then(r => r.json()).then(d => {
  const rows = (d.rows || []).filter(r => r.gap > 0);
  if (!rows.length) return;
  const f = x => x ? (x > 0 ? "+" : "") + x : "PK";
  const tb = document.getElementById("gaps-rows");
  for (const r of rows) {
    const tr = tb.insertRow(); if (r.flag) tr.className = "flag";
    const keys = r.keys.length ? " (gains " + r.keys.join("/") + ")" : "";
    [r.pool.toUpperCase(), r.side + " " + f(r.pool_line), f(r.market_line) + " " + r.book, r.gap + keys]
      .forEach(t => { tr.insertCell().textContent = t; });
  }
  const up = new Date(d.updated), old = (Date.now() - up) / 36e5 > 3;
  document.getElementById("gaps-up").textContent = "Checked " + up.toLocaleString([], {weekday: "short", hour: "numeric", minute: "2-digit"})
    + (old ? " (over 3h ago)" : "") + " · open games only";
  document.getElementById("gaps").hidden = false;
}).catch(() => {});
</script>"""


# Per-game breakdowns (pp.explain): each lives once in a <template>; tapping a row clones it into the hidden
# row under it, so a game on three cards and in All games doesn't ship its panel four times.
BD_JS = """<script>
function bdToggle(tr) {
  const row = tr.nextElementSibling, td = row.firstElementChild;
  if (!td.hasChildNodes()) { const t = document.getElementById(tr.dataset.bd); if (t) td.appendChild(t.content.cloneNode(true)); }
  row.hidden = !row.hidden; tr.classList.toggle("open", !row.hidden); tr.setAttribute("aria-expanded", !row.hidden);
}
document.addEventListener("click", e => { const tr = e.target.closest("tr[data-bd]"); if (tr && !e.target.closest("a")) bdToggle(tr); });
document.addEventListener("keydown", e => { const tr = e.target.closest && e.target.closest("tr[data-bd]");
  if (tr && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); bdToggle(tr); } });
</script>"""


def bd_attrs(bd, cls=""):
    """Row attributes that make a table row open its breakdown."""
    if not bd:
        return f' class="{cls}"' if cls else ""
    return f' class="{" ".join(filter(None, ("x", cls)))}" data-bd="{html.escape(bd)}" tabindex="0" aria-expanded="false"'


def all_games_html(games):
    if not games:
        return ""
    tag = {"yahoo": "Y", "bto": "B", "cfp": "C"}
    rows = []
    for g in games:
        pools = " ".join(f"<b class='g'>{tag[p]}</b>" if picked else tag[p] for p, picked in g["pools"])
        day, _, tm = explain.kick_ct(g["kick"]).partition(", ")
        rows.append(f"<tr{bd_attrs(g['id'])}><td>{html.escape(tm)}<br><span class='mk'>{html.escape(day)}</span></td>"
                    f"<td><span class='tg'>&#9656;</span> {html.escape(g['label'])}</td><td>{html.escape(g['market'])}</td><td>{pools}</td></tr>"
                    f"<tr class='bdr' hidden><td colspan='4'></td></tr>")
    return ("<section id='allg'><h2>All pool games</h2><p class='meta'>Tap any game (here or on a card) for what the model saw: lines, "
            "model vs market, stats matchup with strengths and weaknesses, injuries and news, weather, pool context.</p>"
            "<table class='ag'><thead><tr><th>Kick (CT)</th><th>Game</th><th>Market</th><th>Pools</th></tr></thead><tbody>"
            + "".join(rows) + "</tbody></table><p class='meta'>Y Yahoo, B BTO, C CFP; green = on that card.</p></section>")


def checks_html(meta):
    """Top of the page: saved-pick CHANGE / decision Differs lines (same as the push), then the second opinion."""
    al = "".join(f"<li>{html.escape(a)}</li>" for a in meta.get("alerts") or [])
    ck = meta.get("checked")
    if ck and ck.get("stage") == meta.get("stage"):
        fails = f" Automatic checks failed: {html.escape('; '.join(ck['auto_fails']))}." if ck.get("auto_fails") else ""
        line = (f"<p class='meta ck'>{html.escape(ck['text'])} (second opinion, {html.escape(ck['at'])}; "
                f"{ck['auto_passed']}/{ck['auto_total']} automatic checks passed).{fails}</p>")
    else:
        line = "<p class='meta ck'>Second-opinion check: pending for this build.</p>"
    return (f"<ul class='alerts'>{al}</ul>" if al else "") + line


def alerts_for(cards, slate, stage):
    try:
        return push_compose(cards, slate, final_call=stage != "draft")[0]
    except Exception as ex:  # the page and push must still go out
        print("saved-pick compare skipped:", repr(ex))
        return []


NEXT_DRAFT = "Wednesday 9pm CT"  # RUNBOOK: drafts Wed 9pm (picks-backup.yml covers a missed slot at 9:45pm)


def card_over(meta):
    """When a card's week is over: midnight CT starting the first Tuesday after it was built. Cards are built
    Wed-Sat for games through Monday night; the Tuesday 8pm postmortem grades them and the next draft is Wednesday."""
    try:
        made = datetime.fromisoformat(meta["generated_iso"]).astimezone(CT)
    except (KeyError, TypeError, ValueError):
        return None
    day = (made + timedelta(days=(1 - made.weekday()) % 7 or 7)).date()     # weekday(): Tuesday = 1
    return datetime(day.year, day.month, day.day, tzinfo=CT)


def old_card_html(meta):
    """A banner, hidden until the card's week is over (checked in the browser, since the page stays up from Saturday's
    refresh to Wednesday's draft): says it's last week's card and when the new drafts come, hides the "next lock ..."
    lines (all passed) and greys the stage chip (#666 under white text: 5.7:1 in light and dark mode; the old --mut grey
    was 2.85:1 in dark mode). Self-contained (own style and script)."""
    over = card_over(meta)
    if not over:
        return ""
    week = html.escape((meta.get("week_label") or "").split(" (")[0])
    return ("<style>.old{margin:8px 0;padding:10px 12px;border-radius:8px;font-size:13px;line-height:1.4;background:#fff4d6;"
            "color:#4a3200;border:1px solid #e0b44c}@media (prefers-color-scheme:dark){.old{background:#2e2610;color:#ffdc8a;"
            "border-color:#7a6224}}body.oldcard .stage{background:#666;color:#fff}body.oldcard .dl{display:none}</style>"
            f"<p id='oldcard' class='old' data-over='{over.isoformat()}' hidden><b>Last week's card.</b> "
            f"{week + ': t' if week else 'T'}hese games are over and every lock on this page has passed. "
            f"New drafts post {NEXT_DRAFT}.</p>"
            "<script>(function(){var b=document.getElementById('oldcard');"
            "if(b&&Date.now()>=Date.parse(b.getAttribute('data-over'))){b.hidden=false;document.body.classList.add('oldcard');}})();</script>")

# How to read the CHANGE lines, and an Ask box (Nov 14). Michael: "Not sure based on the quick detail and don't see a way
# to ask about it". Plain words for the shorthand, then Ask at work (GitHub, public) or at home (private claude.ai chat):
# docs/lib/ask.js. Answers file under "Pool Picks" (shq/asks.py TOPICS).
READ_HTML = """<details class="howto"><summary>How to read the CHANGE lines</summary><ul>
<li><b>CHANGE: yours X → card Y</b>: the pick you saved on the pool site (X) differs from today's card (Y). Yahoo shows a CHANGE only when the card gives Y at least 60%; a closer game is listed as a toss-up and your pick stands. Nothing changes until you change it on the pool site.</li>
<li><b>Pool -13.5 vs market -16.5</b>: the pool fixed its line when it posted the games; the betting market's line today is in the second number. When the market moved past the pool's line, the pool is giving you free points (here 3).</li>
<li><b>cover 59%</b>: the chance the pick wins at the pool's line, from the market line plus a small model adjustment. 50% is a coin flip; 55%+ is worth a pick.</li>
<li><b>Market Oklahoma 56%</b>: the betting market's chance that team wins outright.</li>
<li><b>80% of Yahoo players on Ole Miss</b>: the share of ALL Yahoo pick'em players on that side (Yahoo's Pick Distribution), not your group; your group's own picks show only as each game locks. The card uses it, plus each member's habits, to forecast the group. Going with the group protects your place; going against it only gains when that side wins.</li>
<li><b>dropped: ... market -14</b>: why your saved pick lost its edge (news, then the line it moved to).</li>
<li><b>Win % model/mkt</b> (tables): our stats model's chance / the betting market's. The card leans on the market, which picked more winners in our backtest (75% vs 70%).</li>
<li>Tap a game row (▸) for the full breakdown: lines over the week, injuries, matchups and weather.</li><li>Try the model yourself: <a href="https://drive.google.com/file/d/1Q95h_9uyk8plduX9I6XcgNEMrRcE2FJP/view" target="_blank" rel="noopener">Picks model in Excel</a> (every graded Yahoo game; change how much the card trusts our model vs the market and see what it would have picked). Updated each Tuesday.</li></ul></details>
<details class="howto"><summary>Ask Claude about these picks</summary><div id="askpicks"></div></details><script src="../lib/ask.js"></script><script>SHQASK.mount(document.getElementById('askpicks'),{topic:'Pool Picks',
placeholder:'e.g. Why did we switch from Alabama to Boise State? Does the travel delay matter?',
context:function(){var a=[].map.call(document.querySelectorAll('ul.alerts li'),function(x){return x.textContent});return a.length?'CHANGE lines on screen:\\n'+a.join('\\n')+'\\n':''}});</script>
"""


def render(cards, meta, games=()):
    def pct(x):
        return "—" if x is None else f"{x*100:.0f}"
    body = []
    for c in cards:
        rows = []
        for r in c["rows"]:
            cls = "chg" if r.get("changed") else ""
            was = f'<br><span class="was">was {html.escape(r["was"])}</span>' if r.get("changed") else ""
            tg = "<span class='tg'>&#9656;</span> " if r.get("bd") else ""
            rows.append(f"<tr{bd_attrs(r.get('bd'), cls)}><td>{tg}{html.escape(r['game'])}</td><td><b>{html.escape(r['pick'])}</b>{was}</td>"
                        f"<td>{pct(r['model'])}<span class='mk'>/{pct(r['market'])}</span></td><td>{html.escape(r['wager'])}</td>"
                        f"<td>{html.escape(r['why'])}</td><td><a href=\"{html.escape(r['source'])}\">link</a></td></tr>"
                        + ("<tr class='bdr' hidden><td colspan='6'></td></tr>" if r.get("bd") else ""))
        table = ("<table><thead><tr><th>Game</th><th>Pick</th><th>Win %<br><span class='mk'>model/mkt</span></th><th>Wager / score</th><th>Why</th><th>Src</th></tr></thead><tbody>"
                 + "".join(rows) + "</tbody></table>") if rows else ""
        extra = "".join(f"<li>{t}</li>" for t in c.get("tiebreakers", []) + c.get("notes", []))
        status = f"<p class='st'>{html.escape(c['status'])}</p>" if c.get("status") else ""
        n_chg = sum(1 for r in c["rows"] if r.get("changed"))
        n = c.get("n_picks", len(c["rows"]))
        line = f"{n} pick{'s' if n != 1 else ''}" + (f" · {n_chg} changed" if n_chg else "")
        body.append(f"<details class='pool'{' open' if n_chg else ''}><summary><h2>{html.escape(c['title'])}</h2>"
                    f"<span class='dl'>{html.escape(line)}{' · ' + html.escape(c.get('deadline', '')) if c.get('deadline') else ''}</span></summary>"
                    f"{status}{table}" + (f"<ul>{extra}</ul>" if extra else "") + "</details>")
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Pool Picks</title><link rel="icon" href="../icons/icon-192.png"><style>
:root{{--bg:#fff;--fg:#111;--mut:#666;--line:#ddd;--acc:#0b5;--red:#c00;--chg:#fde8e8;--bd:#f4f6f5}}
@media (prefers-color-scheme:dark){{:root{{--bg:#111;--fg:#eee;--mut:#999;--line:#333;--acc:#3d8;--red:#f66;--chg:#3a1414;--bd:#1b1e1d}}}}
*{{box-sizing:border-box}}body{{margin:0;padding:12px 8px 40px;background:var(--bg);color:var(--fg);font:13px/1.35 -apple-system,system-ui,Segoe UI,Roboto,sans-serif}}
h1{{font-size:18px;margin:0 0 2px}}h2{{font-size:15px;margin:18px 0 2px}}.meta,.dl,.mk,.was{{color:var(--mut);font-size:11px}}
.st{{margin:4px 0;font-weight:600}}details.pool>summary{{cursor:pointer;list-style:none;padding:6px 0;border-bottom:1px solid var(--line)}}
details.pool>summary::-webkit-details-marker{{display:none}}details.pool>summary h2{{display:inline;margin:0 8px 0 0}}
details.pool>summary::before{{content:"\25B8 ";color:var(--acc)}}details.pool[open]>summary::before{{content:"\25BE "}}
@media (max-width:520px){{table:not(.gt):not(.ag) th:nth-child(6),table:not(.gt):not(.ag) td:nth-child(6){{display:none}}}}table{{width:100%;table-layout:fixed;border-collapse:collapse;font-size:11.5px}}
th,td{{border-bottom:1px solid var(--line);padding:4px 2px;vertical-align:top;word-wrap:break-word;overflow-wrap:anywhere;text-align:left}}
th{{font-size:10.5px;color:var(--mut)}}th:nth-child(1){{width:23%}}th:nth-child(2){{width:19%}}th:nth-child(3){{width:12%}}th:nth-child(4){{width:13%}}th:nth-child(5){{width:25%}}th:nth-child(6){{width:8%}}
tr.chg td{{background:var(--chg);color:var(--red)}}a{{color:var(--acc)}}ul{{padding-left:16px;margin:6px 0}}li{{margin:2px 0}}
.stage{{display:inline-block;padding:1px 6px;border-radius:4px;background:var(--acc);color:#fff;font-size:11px;font-weight:700}}
table.gt th{{width:auto}}table.gt th:nth-child(1){{width:14%}}table.gt th:nth-child(4){{width:16%}}tr.flag td{{font-weight:700;color:var(--acc)}}
tr.x{{cursor:pointer}}.tg{{display:inline-block;color:var(--acc);transition:transform .15s}}tr.open .tg{{transform:rotate(90deg)}}
tr.bdr>td{{padding:0 0 8px;background:var(--bd)}}.bd{{padding:4px 6px;font-size:12px;line-height:1.4}}.bd p{{margin:4px 0}}.bd ul{{margin:2px 0}}
.bd h4{{font-size:11px;margin:10px 0 2px;color:var(--mut);text-transform:uppercase;letter-spacing:.04em}}.bl{{font-weight:600}}
table.mt th,table.ag th{{width:auto}}table.mt th:nth-child(1){{width:36%}}table.mt td{{padding:2px}}tr.sh td{{font-weight:700;color:var(--mut);padding-top:6px}}
table.ag th:nth-child(1){{width:21%}}table.ag th:nth-child(2){{width:39%}}table.ag th:nth-child(4){{width:15%}}.g{{color:var(--acc)}}.r{{color:var(--red)}}
ul.alerts{{color:var(--red);font-weight:600;margin:8px 0}}details.howto{{margin:4px 0 8px;font-size:12px}}details.howto summary{{cursor:pointer;color:var(--acc);font-weight:600}}.ck{{margin:2px 0 6px}}
</style></head><body><p class="meta"><a href="../">&larr; Sports HQ</a></p><h1>Pool Picks <span class="stage">{html.escape(meta['stage_label'])}</span></h1>
<p class="meta">{html.escape(meta['week_label'])} · updated {html.escape(meta['generated'])}{(' · breakdowns ' + html.escape(meta['breakdowns'])) if meta.get('breakdowns') else ''}</p>
{old_card_html(meta)}
{checks_html(meta)}
<details id="recap" hidden></details><script src="recap.js" defer></script>
{READ_HTML}
{''.join(body)}
{GAPS_HTML}
<script src="changes.js" defer></script>
{all_games_html(games)}
<section><h2>Model check</h2><ul>{''.join(f'<li>{t}</li>' for t in meta['calibration'])}</ul>
<p class="meta">Win % = stats-only model / market implied. Method: <a href="method/pool-method.html">pool method</a> · <a href="method/pool-rules.html">pool rules</a> · <a href="history.html">history</a></p></section>
{''.join(f'<template id="{html.escape(g["id"])}">{g["html"]}</template>' for g in games)}
{BD_JS if games else ''}
</body></html>"""


def add_breakdowns(W, slate, cards, meta):
    """Per-game 'what the model saw' panels (pp.explain). Presentation only: never blocks the cards."""
    try:
        games, index = explain.build(W, slate, cards)
    except Exception as ex:
        print("breakdowns skipped:", repr(ex))
        return []
    for c in cards:
        for r in c["rows"]:
            r["bd"] = index.get((c["id"], r["key"]))
    meta["breakdowns"] = datetime.now(CT).strftime("%a %I:%M %p CT")
    return games


def write(cards, meta, games):
    (ROOT / "data").mkdir(exist_ok=True)
    # game_stats: {breakdown id (a card row's "bd"): per-game stats dict from pp.explain (nflverse for NFL, CFBD for CFB)}
    stats = {g["id"]: g["stats"] for g in games if g.get("stats")}
    (ROOT / "data/cards.json").write_text(json.dumps({"meta": meta, "cards": cards, "game_stats": stats}, indent=1, default=str))
    DOCS.mkdir(parents=True, exist_ok=True)
    (DOCS / "index.html").write_text(render(cards, meta, games), encoding="utf-8")
    write_alerts(meta)
    try:  # the week's card history (docs/picks/changes.json, pp.history); never blocks a card
        from . import history
        history.write()
    except Exception as ex:
        print("card history skipped:", repr(ex))


def write_alerts(meta):
    """docs/picks/alerts.json: the page's red CHANGE / Differs lines and when this card's week is over, so the home
    page counts and lists the same picks to change (Nov 17 usability fix P1). Same text the public page already shows."""
    over = card_over(meta)
    (DOCS / "alerts.json").write_text(json.dumps({"generated": meta.get("generated_iso"), "over": over.isoformat() if over else None,
                                                  "alerts": list(meta.get("alerts") or [])}, ensure_ascii=False), encoding="utf-8")


ACCURACY_PREFIXES = ("This season, your Yahoo games", "Preseason test", "Backtest 2026", "Straight-up:")


def accuracy_lines():
    """Model-check lines (Nov 27): this season's graded Yahoo games first (re-computed every build), then the
    one-time preseason backtest, labeled as such."""
    from . import season_check
    bt = json.loads((ROOT / "backtest/2026_w1-8.json").read_text())["report"]
    cal = {c["bin"]: c for c in bt["calibration"]}
    out = [f"Preseason test, all college games wks 1-8 (run Oct 31, {bt['n']} games): picks rated 60-70% hit {cal['60-70%']['hit']*100:.0f}%, 70-80% hit {cal['70-80%']['hit']*100:.0f}%, 80-90% hit {cal['80-90%']['hit']*100:.0f}%, 90%+ hit {cal['90-100%']['hit']*100:.0f}%; winners picked: stats {bt['su_accuracy']['model']*100:.0f}%, market favorite {bt['su_accuracy']['market']*100:.0f}%."]
    live = season_check.line()
    return ([live] if live else []) + out


def rerender(week=None):
    """Rebuild the breakdowns and the page around the posted cards (picks, wagers and stage unchanged)."""
    d = json.loads((ROOT / "data/cards.json").read_text(encoding="utf-8"))
    cards, meta = d["cards"], d["meta"]
    week = week or meta.get("week") or current_week()
    W = Week(week)
    slate = load_slate(week)
    meta["alerts"] = alerts_for(cards, slate, meta.get("stage"))
    meta["calibration"] = accuracy_lines() + [t for t in meta.get("calibration") or [] if not t.startswith(ACCURACY_PREFIXES)]
    games = add_breakdowns(W, slate, cards, meta)
    write(cards, meta, games)
    print(json.dumps({"rerendered": week, "breakdowns": len(games)}))


def degraded_notes():
    """Model-check lines when CFBD couldn't be called this build (Q-055): where the lines came from, and one line
    for team stats served from saved copies."""
    out = list(MARKET_NOTE)
    other = [(ep, why) for ep, why, _ in HTTP_STALE if ep != "/lines"]
    if other:
        out.append(f"CFBD unavailable at build ({other[0][1]}); team stats from saved copies "
                   f"({', '.join(sorted({ep for ep, _ in other}))}).")
    return out


# Pools whose season is over for Michael: no card, no push line (Sunday tidy row 2, his "apply tidy" Nov 30).
SEASON_OVER = {"cfp": "your CFP balance hit 0 on Nov 28 and rebuys closed Nov 7",
               "yahoo": "Yahoo pick'em season ended Dec 5 (week 14), per method/pool-rules.md"}


def live_pools(pools):
    """The --pools list minus SEASON_OVER (survivor keeps its one-line status card)."""
    return [p for p in pools.split(",") if p and p not in SEASON_OVER]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="draft", choices=["draft", "final", "refresh"])
    ap.add_argument("--week", type=int)
    ap.add_argument("--pools", default="yahoo,bto,cfp,survivor")
    ap.add_argument("--render-only", action="store_true", help="refresh breakdowns around data/cards.json; picks unchanged")
    ap.add_argument("--label", help="stage label shown on the page and push, e.g. 'THU RECHECK' for a midweek "
                                    "--stage refresh rerun (default: DRAFT / FINAL / SAT REFRESH)")
    a = ap.parse_args()
    if a.render_only:
        return rerender(a.week)
    week = a.week or current_week()
    slate = load_slate(week)
    W = Week(week)
    builders = {"yahoo": lambda: build_yahoo(W, slate), "bto": lambda: build_bto(W, slate),
                "cfp": lambda: build_cfp(W, slate), "survivor": build_survivor}
    cards = [builders[p]() for p in live_pools(a.pools)]
    hold_locked(cards, slate, week)
    cross_pool_notes(cards)
    now_ct = datetime.now(ZoneInfo("America/Chicago"))
    for c in cards:  # Nov 25: a Thu/Fri pick moves the real lock earlier than the usual Fri 8pm / Sat 11am
        if c["id"] in ("bto", "cfp") and c["rows"]:
            hit = first_lock(c, None, (slate.get(c["id"]) or {}).get("games") or [], now_ct, card_only=True)
            if hit:
                k, g = hit
                c["deadline"] = (f"Save by {_hm(k)} CT ({g['away']}@{g['home']} kickoff; each game locks at kickoff)"
                                 if c["id"] == "bto" else
                                 f"Locks {_hm(k)} CT ({g['away']}@{g['home']} kickoff locks all CFP picks)")
    try:  # when the card being replaced was built (for "No changes since <when>")
        old_meta = json.loads((ROOT / "data/cards.json").read_text(encoding="utf-8")).get("meta") or {}
        since = old_meta.get("generated", "").replace(" CT", "") if old_meta.get("week") == week else None
    except (OSError, ValueError):
        since = None
    for c in cards:
        mark_changes(c, a.stage, week, since)
    cards.sort(key=lambda c: not any(r.get("changed") for r in c["rows"]))
    from . import season_check
    season_check.log_rows(cards, week, YEAR)
    try:  # the every-game log (pp.game_log) runs in GitHub without a CFBD key: leave it our fresh ratings
        if not os.environ.get("BACKUP"):
            from . import game_log
            game_log.save_cfb_ratings(YEAR, week)
    except Exception as ex:
        print("college ratings not saved for the game log:", ex)
    calib = accuracy_lines()
    srcs = sorted({W.lines[g["id"]]["src"] for g in W.games if (W.lines.get(g["id"]) or {}).get("src")})
    calib.append(f"Market lines: {srcs[-1]} for {sum(1 for g in W.games if (W.lines.get(g['id']) or {}).get('src'))} games; CFBD consensus for the rest."
                 if srcs else "Market lines: CFBD consensus (ESPN odds unavailable at build).")
    calib += degraded_notes()
    stage_label = a.label or {"draft": "DRAFT", "final": "FINAL", "refresh": "SAT REFRESH"}[a.stage]
    if os.environ.get("BACKUP"):
        stage_label += " - BACKUP (no fresh research)"
    meta = {"stage": a.stage, "stage_label": stage_label, "week_label": slate["label"], "week": week,
            "generated": datetime.now(CT).strftime("%a %b %d, %I:%M %p CT"),
            "generated_iso": datetime.now(timezone.utc).isoformat(), "calibration": calib,
            "alerts": alerts_for(cards, slate, a.stage)}
    write(cards, meta, add_breakdowns(W, slate, cards, meta))
    changed = [f"{c['title']}: {r['pick']}" for c in cards for r in c["rows"] if r.get("changed")]
    print(json.dumps({"stage": stage_label, "week": week, "changed": changed}))


if __name__ == "__main__":
    main()
