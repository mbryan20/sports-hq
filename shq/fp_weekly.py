"""Weekly expert ranks from FantasyPros (QB/RB/WR/TE, half-PPR), PRIVATE, tested against ESPN's experts (item 4b).

Michael, Nov 30: "Need ability to pull in rankings of experts, not just ESPN. I don't think ESPN should be our source of
experts when there are lots of better ones out there."

What it reads (public pages, no sign-in, generic User-Agent, 5 seconds between requests, the same way shq/ros.py does):
  - FantasyPros' weekly half-PPR page per position (QB has one page for every scoring). Its ecrData is FantasyPros'
    default consensus ("ECR": their recently-updated, more accurate panel, ~45 experts); its expertGroupsData lists every
    expert with his 2026 in-season accuracy rank (in_season_rank), his 2025 one (in_season_ly_rank) and, for some, a
    public page with his own ranks. `?week=N` gives a past week's page (checked Nov 30: week 10 served week 10's ranks).
  - The own pages of the most accurate experts who have one (also `&week=N`).
Custom expert filters on the main page need an account (a `filters=` parameter is ignored), so the accurate-expert
consensus is built here, like ros.py: the PANEL most accurate experts with a public page who are in that week's ECR panel
(so they updated for the week), averaged rank by rank (ros.consensus). Fewer than MIN_EXPERTS: ECR is used.

Three versions are kept per week, so the test can say which one is worth having:
  ecr     FantasyPros' default consensus
  acc     the PANEL best by 2026 in-season accuracy. FantasyPros only publishes TODAY's accuracy, so on a past week this
          one has seen the answers (an expert ranks well partly because of those weeks): in the backtest it is
          flattered; from the first live snapshot on it is a fair test.
  acc_ly  the PANEL best by 2025 in-season accuracy: no look-ahead, fair on past weeks too.

The test (compare): every pair of players at a position that ESPN's experts and FantasyPros both rank, within 12 spots of
each other (average of the two ranks) and inside 1.5x the usual starters, both played, different half-PPR points: who
ranked the higher scorer first? Same pairs for every source (Sleeper's projection, ESPN's experts, each FantasyPros
version), so the numbers compare directly (method: experts.pairs_accuracy).

Result, Nov 30 (weeks 4-11, 12,471 pairs): ESPN's experts 55.1%, Sleeper 56.4%, FantasyPros ECR 56.8% (better than ESPN
in 6 of 8 weeks), top-2026-accuracy 56.8% (look-ahead), top-2025-accuracy 56.8% (7 of 8 weeks). FantasyPros beats ESPN by
~1.7 points; filtering to the most accurate experts adds nothing over ECR so far. Against Sleeper it is only +0.4 (5 of 8
weeks), so lineup calls stay on Sleeper's projections; FantasyPros replaces ESPN as the expert view in the private Doc,
which also lists bench players these ranks put well ahead of a starter (lineup_flags).

PRIVATE (Michael's rule; FantasyPros' terms allow a personal copy and forbid republishing): snapshots and results live in
private_dir()/fp_weekly (never docs/, never the repo); Michael sees them in his private Google Doc (ros.DOC_ID; the
"This week's expert ranks" section is added by doc_lines below). Nothing here is written to docs/.

    py -m shq.fp_weekly snapshot [week]     save this week's (or a past week's) pages, compact, to the private folder
    py -m shq.fp_weekly backtest 6 12       snapshot weeks 6-12 if missing, then compare with ESPN and Sleeper
    py -m shq.fp_weekly compare             compare every stored week that has been played (the nightly check)"""
import datetime as dt
import json
import re
import statistics
import sys
from pathlib import Path

from . import ros
from .common import get_json, load_json

PAGES = {"QB": "qb.php", "RB": "half-point-ppr-rb.php", "WR": "half-point-ppr-wr.php", "TE": "half-point-ppr-te.php"}
POSITIONS = tuple(PAGES)
PANEL = 8                 # experts in each accurate-expert consensus
MAX_ACC_RANK = 50         # ... all inside FantasyPros' top 50 for accuracy
MIN_EXPERTS = 3
VERSIONS = ("ecr", "acc", "acc_ly")
LABEL = {"ecr": "FantasyPros consensus (ECR)", "acc": "FantasyPros top experts (2026 accuracy)",
         "acc_ly": "FantasyPros top experts (2025 accuracy)"}
DIR = ros.private_dir() / "fp_weekly"
RESULT = DIR / "compare.json"
TOP = {"QB": 24, "RB": 36, "WR": 48, "TE": 18}
WIN_EDGE, WIN_SHARE, WIN_MIN_PAIRS = 0.01, 0.6, 3000   # "beats ESPN": +1 point overall, in 60%+ of weeks, on 3,000+ pairs


def page_url(pos, week=None):
    return ros.BASE + PAGES[pos] + (f"?week={int(week)}" if week else "")


def expert_url(link, pos, week):
    link = re.sub(r"position=[A-Z]+", "position=" + pos, link)
    return link + ("&" if "?" in link else "?") + f"week={int(week)}"


def _acc(v):
    v = str(v or "")
    return int(v) if v.isdigit() else None


def parse_page(text):
    """{"week", "scoring", "updated", "total_experts", "ecr": [[name, team, rank]], "experts": [{id, name, site, acc,
    acc_ly, included, link}]} from one weekly ranking page."""
    ecr, eg = ros._var(text, "ecrData") or {}, ros._var(text, "expertGroupsData") or {}
    inc = set((ecr.get("experts_available") or {}).get("included") or [])
    if not inc and ecr.get("filters"):
        inc = {int(x) for x in str(ecr["filters"]).split(",") if x.strip().isdigit()}
    rows = [[p["player_name"], ros.TEAM_FIX.get(p.get("player_team_id"), p.get("player_team_id")), int(p["rank_ecr"])]
            for p in ecr.get("players", []) if p.get("rank_ecr")]
    experts = [{"id": e["id"], "name": e.get("name"), "site": e.get("site"), "acc": _acc(e.get("in_season_rank")),
                "acc_ly": _acc(e.get("in_season_ly_rank")), "included": e["id"] in inc, "link": e.get("rankings_link") or ""}
               for e in eg.get("expert_data", [])]
    return {"week": int(ecr["week"]) if str(ecr.get("week", "")).isdigit() else None, "scoring": ecr.get("scoring"),
            "updated": ecr.get("last_updated"), "accuracy_through_week": eg.get("accuracy_weekly_week"),
            "total_experts": ecr.get("total_experts"), "ecr": rows, "experts": experts}


def pick(experts, key, n=PANEL):
    """The n most accurate experts (by "acc" or "acc_ly") with a public page who are in this week's ECR panel."""
    ok = [e for e in experts if e.get(key) and e[key] <= MAX_ACC_RANK and e.get("link") and e.get("included")]
    return sorted(ok, key=lambda e: e[key])[:n]


def snapshot(week=None, fetch=ros._get, now=None):
    """This week's (or `week`'s) pages, compact: {"week", "taken", "positions": {pos: {...parse_page, "ranks": {expert
    id: [[name, team, rank]]}}}}. Expert pages that fail are skipped (the consensus needs MIN_EXPERTS)."""
    now = now or dt.datetime.now(dt.timezone.utc)
    out = {"week": week, "taken": now.isoformat(timespec="minutes"), "positions": {}}
    for pos in POSITIONS:
        got = parse_page(fetch(page_url(pos, week)))
        wk = got["week"] or week
        if out["week"] is None:
            out["week"] = wk
        got["ranks"] = {}
        wanted = {e["id"]: e for key in ("acc", "acc_ly") for e in pick(got["experts"], key)}
        for eid, e in wanted.items():
            try:
                lst = ros.expert_ranks(fetch(expert_url(e["link"], pos, wk)))
            except Exception as ex:
                print(f"{pos} week {wk}: {e['name']} skipped: {ex!r}")
                continue
            if lst:
                got["ranks"][str(eid)] = [list(x) for x in lst]
        # keep only the experts used (the full list is long and the rest is never read)
        got["experts"] = [e for e in got["experts"] if str(e["id"]) in got["ranks"]]
        out["positions"][pos] = got
    return out


def path_for(week, d=None):
    return Path(d or DIR) / f"week{int(week):02d}.json"


def save(snap, d=None):
    ros._write(path_for(snap["week"], d), snap)


def stored(d=None):
    """{week: snapshot} for every saved week."""
    out = {}
    for p in sorted(Path(d or DIR).glob("week*.json")):
        s = load_json(p)
        if s and s.get("week"):
            out[int(s["week"])] = s
    return out


def versions(pos_snap):
    """{version: (rows [(name, team, rank)], experts used)} for one position of a snapshot. A version with fewer than
    MIN_EXPERTS experts' pages falls back to ECR (and says so: experts == [])."""
    ecr = [tuple(r) for r in pos_snap.get("ecr") or []]
    out = {"ecr": (ecr, [])}
    for key in ("acc", "acc_ly"):
        used = [e for e in pick(pos_snap.get("experts") or [], key) if str(e["id"]) in (pos_snap.get("ranks") or {})]
        if len(used) >= MIN_EXPERTS:
            rows = ros.consensus([[tuple(x) for x in pos_snap["ranks"][str(e["id"])]] for e in used])
            out[key] = ([(n, t, r) for n, t, r, _ in rows], used)
        else:
            out[key] = (ecr, [])
    return out


# ---------- the test: same pairs for every source ----------
def name_key(name):
    from .experts import name_key as nk
    return ros.ALIAS.get(nk(name).replace(" ", ""), nk(name).replace(" ", ""))


def compare_pairs(weeks, sources, top=None, max_gap=12):
    """weeks: {week: [{"pos", "pts", "proj", "rk": {source: position rank}}]} (players who played and every source ranks).
    A pair: same position, both inside 1.5x the usual starters and within max_gap of each other on the sources' average
    rank, different points. Each source (and "sleeper" = the projection) scores 1 when it put the higher scorer first, 0.5
    on a tie. Returns {"n", source: share, "weeks": {week: {source: share, "n"}}}."""
    top = top or TOP
    keys = ["sleeper"] + list(sources)
    tot = dict.fromkeys(keys, 0.0) | {"n": 0}
    per = {}
    for w, rows in weeks.items():
        acc = dict.fromkeys(keys, 0.0) | {"n": 0}
        for pos, cap in top.items():
            rel = [r | {"avg": statistics.mean(r["rk"][s] for s in sources)} for r in rows
                   if r["pos"] == pos and all(s in r["rk"] for s in sources)]
            rel = [r for r in rel if r["avg"] <= cap * 1.5]
            for i, a in enumerate(rel):
                for b in rel[i + 1:]:
                    if abs(a["avg"] - b["avg"]) > max_gap or a["pts"] == b["pts"]:
                        continue
                    truth = a["pts"] > b["pts"]
                    for k in keys:
                        va, vb = (a["proj"], b["proj"]) if k == "sleeper" else (-a["rk"][k], -b["rk"][k])
                        acc[k] += 0.5 if va == vb else float((va > vb) == truth)
                    acc["n"] += 1
        if acc["n"]:
            per[w] = {k: round(acc[k] / acc["n"], 4) for k in keys} | {"n": acc["n"]}
            for k in keys:
                tot[k] += acc[k]
            tot["n"] += acc["n"]
    res = {"n": tot["n"], "weeks": per}
    if tot["n"]:
        res.update({k: round(tot[k] / tot["n"], 4) for k in keys})
    return res


def verdict(res, against="espn", versions_=VERSIONS):
    """{version: {"edge" (share - ESPN's), "wins" (weeks better than ESPN), "weeks", "beats" (bool)}} and "best"."""
    out, wk = {}, len(res.get("weeks") or {})
    for v in versions_:
        if v not in res or against not in res:
            continue
        wins = sum(1 for x in res["weeks"].values() if x[v] > x[against])
        edge = round(res[v] - res[against], 4)
        out[v] = {"edge": edge, "wins": wins, "weeks": wk,
                  "beats": res["n"] >= WIN_MIN_PAIRS and edge >= WIN_EDGE and wins >= WIN_SHARE * wk}
    fair = {v: x for v, x in out.items() if v != "acc" or not res.get("acc_lookahead")}
    best = max(fair, key=lambda v: fair[v]["edge"]) if fair else None
    return {"versions": out, "best": best, "beats_espn": bool(best and fair[best]["beats"])}


def rows_for_week(snap, espn_rows, sleeper_db):
    """Add each FantasyPros version's rank to ESPN's backtest rows (experts.backtest_rows: sid, rk, pos, proj, pts)."""
    names = {sid: (name_key(p.get("full_name")), p.get("position")) for sid, p in (sleeper_db or {}).items()}
    fp = {}
    for pos, ps in (snap.get("positions") or {}).items():
        for v, (rows, _used) in versions(ps).items():
            for n, _t, rk in rows:
                fp.setdefault(v, {})[(name_key(n), pos)] = rk
    out = []
    for r in espn_rows:
        k = names.get(r["sid"]) or (name_key(r.get("name")), r["pos"])
        rk = {"espn": r["rk"]} | {v: fp[v][k] for v in fp if k in fp[v]}
        out.append({"pos": r["pos"], "pts": r["pts"], "proj": r["proj"], "rk": rk, "sid": r["sid"], "name": r.get("name")})
    return out


def compare(snaps=None, fetch=get_json, sleeper_db=None, last=None, now=None, live_from=None):
    """Every stored week that has been played: ESPN's experts vs each FantasyPros version vs Sleeper, same pairs.
    `live_from`: the first week snapshotted live (before its games); "acc" counts as fair only from there."""
    from . import experts, sleeper
    from .config import LEAGUES, SEASON
    snaps = stored() if snaps is None else snaps
    if last is None:
        st = fetch(f"{sleeper.BASE}/state/nfl")
        last = int(st.get("week") or 1) - (1 if st.get("season_type") == "regular" else 0)   # Sleeper's week moves on Tuesday
    weeks = sorted(w for w in snaps if w <= last)
    res = {"n": 0, "weeks": {}}
    if weeks:
        src = next(lg for lg in LEAGUES if lg["platform"] == "espn" and lg["sport"] == "nfl" and not lg.get("private"))
        data = experts.compact(experts.fetch(SEASON, src["league_id"], weeks, fetch))
        db = sleeper_db if sleeper_db is not None else sleeper.players()
        params = [("season_type", "regular")] + [("position[]", p) for p in POSITIONS]
        rows = {}
        for w in weeks:
            proj = {r["player_id"]: r.get("stats") or {} for r in fetch(f"https://api.sleeper.app/projections/nfl/{SEASON}/{w}", params) or []}
            stats = {r["player_id"]: r.get("stats") or {} for r in fetch(f"https://api.sleeper.app/stats/nfl/{SEASON}/{w}", params) or []}
            rows[w] = rows_for_week(snaps[w], experts.backtest_rows(data, w, proj, stats, db), db)
        res = compare_pairs({w: r for w, r in rows.items() if r}, ("espn",) + VERSIONS)
    live_from = live_from if live_from is not None else min((w for w, s in snaps.items() if s.get("live")), default=None)
    res["acc_lookahead"] = not (live_from and weeks and min(weeks) >= live_from)
    res["live_from"] = live_from
    res["verdict"] = verdict(res)
    res["checked"] = (now or dt.datetime.now(dt.timezone.utc)).isoformat(timespec="minutes")
    return res


# ---------- private Google Doc section (added to ros.doc_lines' document) ----------
SHOW = {"QB": 24, "RB": 36, "WR": 48, "TE": 18}


def doc_lines(snap, result=None, espn_ranks=None, lineups=None):
    """[(style, text)]: this week's ranks, FantasyPros' best version next to ESPN's, then the test result, then (only
    when the test says FantasyPros beats ESPN) where these ranks disagree with his lineups.
    espn_ranks: {(name key, pos): ESPN experts' position rank} for the same week (optional); lineups: docs/data/lineups.json."""
    if not snap:
        return []
    v = ((result or {}).get("verdict") or {}).get("best") or "acc"
    out = [("HEADING_1", f"This week's expert ranks (week {snap['week']}, private)"),
           ("NORMAL_TEXT", f"{LABEL[v]}, half-PPR, next to ESPN's experts" + ("" if v == "ecr" else " and FantasyPros' consensus") + ". Read "
                           f"{snap.get('taken', '')[:10]} from FantasyPros' public pages, for your own use only.")]
    out += result_lines(result)
    if ((result or {}).get("verdict") or {}).get("beats_espn"):
        flags = lineup_flags(snap, lineups, v)
        out += [("HEADING_2", "Your lineups vs these ranks")]
        out += [("NORMAL_TEXT", f) for f in flags] or [("NORMAL_TEXT", "No big disagreements with your lineups this week.")]
    for pos in POSITIONS:
        ps = (snap.get("positions") or {}).get(pos)
        if not ps:
            continue
        vs = versions(ps)
        rows, used = vs[v]
        ecr = {name_key(n): r for n, _t, r in vs["ecr"][0]}
        who = "; ".join(f"{e['name']} ({e.get('site') or ''}, #{e[v if v != 'ecr' else 'acc']} for accuracy)" for e in used) \
            if used else f"FantasyPros consensus ({ps.get('total_experts')} experts)"
        out += [("HEADING_2", pos), ("NORMAL_TEXT", f"Experts: {who}")]
        for n, t, r in rows[:SHOW[pos]]:
            e = (espn_ranks or {}).get((name_key(n), pos))
            c = ecr.get(name_key(n))
            extra = ([f"ESPN {pos}{e}"] if e else ["ESPN unranked"] if espn_ranks is not None else []) + \
                    ([f"ECR {pos}{c}"] if c and v != "ecr" and c != r else [])
            out.append(("NORMAL_TEXT", f"{pos}{r} {n} {t or ''}" + (f" ({', '.join(extra)})" if extra else "")))
    return out


def lineup_flags(snap, lineups, version="ecr"):
    """His football leagues this week: a bench player these ranks put well ahead of a starter at his position (gap
    experts.BIG, or the starter unranked), neither game started. ["Kosmonauts: bench Bob Smith (WR12) over starter ..."]."""
    from .experts import BIG
    if not snap or not lineups or int(lineups.get("week") or 0) != int(snap.get("week") or -1):
        return []
    rk = {}
    for pos, ps in (snap.get("positions") or {}).items():
        for n, _t, r in versions(ps)[version][0]:
            rk[(name_key(n), pos)] = r
    out = []
    for name, lg in (lineups.get("leagues") or {}).items():
        if lg.get("sport") != "nfl":
            continue

        def ranked(group):
            return [(p, rk.get((name_key(p.get("name")), p.get("pos")))) for p in lg.get(group) or []
                    if p.get("pos") in BIG and not p.get("started") and p.get("status") not in ("O", "IR", "OUT", "SUSP")]
        starters = ranked("starters")
        for b, rb in sorted(((p, r) for p, r in ranked("bench") if r), key=lambda x: x[1]):
            worse = [(st, rs) for st, rs in starters if st.get("pos") == b["pos"] and (rs is None or rs - rb >= BIG[b["pos"]])]
            if worse:
                st, rs = max(worse, key=lambda x: x[1] or 999)
                out.append(f"{name}: bench {b['name']} ({b['pos']}{rb}) over starter {st['name']} "
                           f"({st['pos'] + str(rs) if rs else 'unranked'})")
    return out


def result_lines(result):
    if not result or not result.get("n"):
        return [("NORMAL_TEXT", "Test vs ESPN's experts: waiting for played weeks.")]
    vd = result.get("verdict") or {}
    ws = sorted(int(w) for w in result["weeks"])
    parts = [f"ESPN's experts {result['espn']:.1%}", f"Sleeper projections {result['sleeper']:.1%}"]
    for v in VERSIONS:
        if v in result:
            x = vd.get("versions", {}).get(v, {})
            flag = " (saw the answers: today's accuracy ranks)" if v == "acc" and result.get("acc_lookahead") else ""
            parts.append(f"{LABEL[v]} {result[v]:.1%}, better than ESPN in {x.get('wins')} of {x.get('weeks')} weeks{flag}")
    head = (f"Test vs ESPN's experts (weeks {ws[0]}-{ws[-1]}, {result['n']:,} pairs of players ranked within 12 spots, both "
            f"played, half-PPR; share where the higher scorer was ranked first): " + "; ".join(parts) + ".")
    vs_sl = ""
    if vd.get("best") in result:
        b = vd["best"]
        sw = sum(1 for x in result["weeks"].values() if x[b] > x["sleeper"])
        vs_sl = (f" Against Sleeper's projections (what lineup calls use) it is {result[b] - result['sleeper']:+.1%}, better in "
                 f"{sw} of {len(result['weeks'])} weeks, so the calls stay on Sleeper; a bench player these ranks put well ahead "
                 "of a starter is listed below.")
    tail = ("FantasyPros beats ESPN's experts clearly, so it replaces them as the expert view here." + vs_sl if vd.get("beats_espn") else
            f"Not a clear win over ESPN yet (needs +{WIN_EDGE:.0%} on {WIN_MIN_PAIRS:,}+ pairs and better in {WIN_SHARE:.0%} of "
            "weeks), so lineup calls don't use these ranks; the nightly check keeps testing every new week.")
    return [("NORMAL_TEXT", head), ("NORMAL_TEXT", tail)]


def espn_ranks_for(week, fetch=get_json):
    """{(name key, pos): ESPN experts' consensus position rank} for `week` (None if ESPN can't be read)."""
    from . import experts
    from .config import LEAGUES, SEASON
    try:
        src = next(lg for lg in LEAGUES if lg["platform"] == "espn" and lg["sport"] == "nfl" and not lg.get("private"))
        data = experts.compact(experts.fetch(SEASON, src["league_id"], [week], fetch))
        rk = experts.Ranks(data, week)
        return {(name_key(rk.players[e][0]), rk.players[e][1]): r for e, r in rk.now.items() if e not in rk.idle}
    except Exception as ex:
        print(f"ESPN ranks for week {week} not read: {ex!r}")
        return None


DOC_SECTION = DIR / "doc-section.json"


def doc_section(d=None, fetch=get_json, lineups=None):
    """The lines for the private Doc (ros.py's doc-replace puts them first): the newest stored week, ESPN's ranks for
    that week, the last compare result."""
    from .common import DATA
    snaps = stored(d)
    if not snaps:
        return []
    snap = snaps[max(snaps)]
    return [list(x) for x in doc_lines(snap, load_json(Path(d or DIR) / RESULT.name), espn_ranks_for(snap["week"], fetch),
                                       load_json(lineups or DATA / "lineups.json"))]


def live_ok(now):
    """A current-week page read now has not seen the week's games yet: Tuesday through Sunday morning (UTC; the
    Thursday game is a handful of players and the experts' Thursday ranks are already set)."""
    return 1 <= now.weekday() <= 5 or (now.weekday() == 6 and now.hour < 17)


def nightly(now=None, fetch_fp=ros._get, fetch=get_json, d=None, first=4):
    """The nightly check (shq/health.py's private part): snapshot the current week (live while live_ok), fill any
    played week that has no snapshot, re-run compare, write RESULT. Returns the result."""
    now = now or dt.datetime.now(dt.timezone.utc)
    have = stored(d)
    try:
        cur = snapshot(None, fetch_fp, now)
        old = have.get(cur["week"])
        if old is None or (old.get("live") and live_ok(now)):
            cur["live"] = live_ok(now)
            save(cur, d)
            have[cur["week"]] = cur
        last = (cur["week"] or 1) - 1
    except Exception as ex:
        print(f"current week not read: {ex!r}")
        last = max(have, default=first)
    for w in range(first, last + 1):
        if w not in have:
            try:
                s = snapshot(w, fetch_fp, now) | {"live": False}
                save(s, d)
                have[w] = s
            except Exception as ex:
                print(f"week {w} not read: {ex!r}")
    res = compare(have, fetch, now=now)
    ros._write(Path(d or DIR) / RESULT.name, res)
    return res


def main(argv):
    cmd = argv[:1]
    if cmd == ["nightly"]:
        res = nightly()
        print(json.dumps({k: res.get(k) for k in ("n", "sleeper", "espn") + VERSIONS + ("acc_lookahead",)}), json.dumps(res["verdict"]))
        return
    elif cmd == ["snapshot"]:
        week = int(argv[1]) if len(argv) > 1 else None
        snap = snapshot(week)
        snap["live"] = week is None      # taken before the week's games (the current week's page)
        save(snap)
        print(path_for(snap["week"]))
    elif cmd == ["backtest"]:
        a, b = int(argv[1]), int(argv[2])
        have = stored()
        for w in range(a, b + 1):
            if w not in have:
                snap = snapshot(w)
                snap["live"] = False
                save(snap)
                print("saved", path_for(w))
        main(["compare"])
    elif cmd == ["compare"]:
        res = compare()
        ros._write(RESULT, res)
        print(json.dumps({k: res.get(k) for k in ("n", "sleeper", "espn") + VERSIONS + ("acc_lookahead",)}))
        for w, x in sorted(res["weeks"].items()):
            print(w, x)
        print(json.dumps(res["verdict"]))
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
