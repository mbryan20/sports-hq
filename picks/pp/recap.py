"""Season recap for the Picks page (Michael via Claude Ops, Nov 30: "Make it beautiful and functional").

Usage: py -m pp.recap   (also runs at the end of every `py -m pp.grade`, so each Tuesday postmortem refreshes it)
Reads data/postmortem/*.json (graded card picks and his actual entries), data/model_log/*.json (Yahoo win chances)
and the pool facts below; writes docs/picks/recap.json, which docs/picks/recap.js draws at the top of the page.

Money: entries are facts from pool-rules.md (BTO $75 buy-in; CFP $25 = $3,025 pot / 121 entries). Yahoo's entry
fee is not confirmed, so it is left out of the net and labeled. Prizes are counted only once a pool says so.
"""
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT.parent / "docs" / "picks"
YEAR = 2026

POOLS = {
    "bto": {"title": "BTO Beat the Odds", "unit": "$", "entry": 75, "field": 49,
            "ends": "Regular season runs through week 16 (Dec 19); top 12 make the playoffs."},
    "cfp": {"title": "CFP points pool", "unit": "pts", "entry": 25, "field": 121,
            "ends": "Contest ends after week 14 (conference championships)."},
    "yahoo": {"title": "Yahoo Pick'em (Kosmos)", "unit": "pts", "entry": None, "field": 14,
              "ends": "Season ends Dec 5 (week 14). Only 1st place wins anything."},
}
# Facts known before a week's postmortem exists (each with its source), so the recap isn't a week behind.
# A graded postmortem for that week always wins over these.
PROVISIONAL = {
    13: {"bto": (3680, "Claude's grading of week 13 from final scores (Nov 30); BTO posts its own on Tue Dec 1"),
         "cfp": (0, "the Nov 28 bust; week 13 is graded on Tue Dec 1")},
}
OUT = {"cfp": "Out: balance hit 0 on Nov 28 (rebuys closed Nov 7)."}


def num(s):
    m = re.search(r"\$?(-?[\d,]+(?:\.\d+)?)", s or "")
    return float(m[1].replace(",", "")) if m else None


def rank(s):
    m = re.search(r"#(\d+) of (\d+)", s or "") or re.search(r"\b(\d+)(?:st|nd|rd|th) of (\d+)", s or "")
    return (int(m[1]), int(m[2])) if m else None


def load(root=ROOT):
    out = []
    for f in sorted((root / "data" / "postmortem").glob(f"{YEAR}-w*.json")):
        try:
            out.append(json.loads(f.read_text(encoding="utf-8-sig")))
        except ValueError:
            continue
    return out


def chances(root=ROOT):
    """{(week, key): card pick's market win chance, pick team} from the Yahoo model log."""
    got = {}
    for f in (root / "data" / "model_log").glob(f"{YEAR}-w*.json"):
        wk = int(f.stem.split("-w")[-1])
        try:
            for r in json.loads(f.read_text(encoding="utf-8-sig")):
                if r.get("market") is not None:
                    got[(wk, r["key"])] = (r["market"], r.get("pick_team"))
        except (ValueError, KeyError, TypeError):
            continue
    return got


def money(w):
    try:
        return float(str(w).replace("$", "").replace(",", "").strip())
    except ValueError:
        return 0.0


def cover_margin(week, game, pick, ats, result_fn=None):
    """How much the pick won or lost by against its line (straight-up margin for Yahoo); None if unknown."""
    try:
        if result_fn is None:
            from .grade import cfb_result, nfl_result, PICK_RE
            from .cards import norm
            is_nfl = game.replace("★", "").split(" @ ")[0].strip().isupper()
            res = cfb_result(week, game) or (nfl_result(game) if is_nfl else None)
        else:
            from .grade import PICK_RE
            from .cards import norm
            res = result_fn(week, game)
        if not res:
            return None
        if ats:
            m = PICK_RE.match(pick)
            team, line = norm(m["team"]), float(m["line"])
        else:
            team, line = norm(pick.replace(" (dog)", "")), 0.0
        opp = [k for k in res if k not in (team, "_margin")]
        if team not in res or not opp:
            return None
        mg = res[team] if res.get("_margin") else res[team] - res[opp[0]]
        return mg + line
    except Exception:
        return None


def series(pms, pool):
    """[(week, value after that week)], rebuilt from the first graded week's standing plus each week's entered net
    (Yahoo: wins). The standing line in week N's postmortem is after week N for the first week we tracked."""
    pts, start = [], None
    for pm in pms:
        wk, p = pm["week"], (pm["pools"].get(pool) or {})
        ent = p.get("entered") or {}
        if start is None:
            v = num((pm.get("standings") or {}).get(pool))
            if v is None:
                continue
            delta = ent.get("net", 0) if pool != "yahoo" else int((ent.get("record") or "0-0").split("-")[0])
            pts.append((wk - 1, v - delta))
            start = v
            pts.append((wk, v))
            continue
        delta = ent.get("net", 0) if pool != "yahoo" else int((ent.get("record") or "0-0").split("-")[0])
        start += delta
        pts.append((wk, start))
    last = pts[-1][0] if pts else 0
    for wk in sorted(PROVISIONAL):
        if wk > last and pool in PROVISIONAL[wk]:
            v, why = PROVISIONAL[wk][pool]
            pts.append((wk, v, why))
            last = wk
    return [list(p) for p in pts]


def calls(pms, pool, ch, result_fn=None):
    """Every pick he actually entered, scored: value = money won/lost (BTO, CFP) or how unlikely a hit / likely a
    miss was (Yahoo, weeks with a logged market chance)."""
    out, ats = [], pool != "yahoo"
    for pm in pms:
        wk = pm["week"]
        ent = ((pm["pools"].get(pool) or {}).get("entered") or {}).get("picks") or []
        for p in ent:
            r = p.get("result")
            if r not in (0, 1, 0.0, 1.0):
                continue
            row = {"week": wk, "game": p["game"].replace(" ★", "").replace("★", ""), "pick": p["pick"], "won": r == 1,
                   "margin": cover_margin(wk, p["game"], p["pick"], ats, result_fn)}
            if ats:
                w = money(p.get("wager"))
                row["amount"] = w * (1 if r == 1 else -1)
            else:
                c = ch.get((wk, p["key"]))
                if not c:
                    continue
                from .cards import norm
                mk, team = c
                row["chance"] = round(mk if norm(team or "") == norm(p["pick"].replace(" (dog)", "")) else 1 - mk, 3)
            out.append(row)
    if ats:
        best = sorted((r for r in out if r["won"]), key=lambda r: -r["amount"])[:3]
        worst = sorted((r for r in out if not r["won"]), key=lambda r: r["amount"])[:3]
    else:
        best = sorted((r for r in out if r["won"]), key=lambda r: r["chance"])[:3]
        worst = sorted((r for r in out if not r["won"]), key=lambda r: -r["chance"])[:3]
    return best, worst, len(out)


def card_vs_entry(pms, pool):
    """Weeks where the posted card and his entry both exist: did the card do better, the same, or worse?"""
    better = same = worse = 0
    diff, weeks = 0.0, []
    for pm in pms:
        p = pm["pools"].get(pool) or {}
        c, e = p.get("card") or {}, p.get("entered") or {}
        if not c.get("picks") or not e.get("picks"):
            continue
        if pool == "yahoo":
            cv, ev = int(c["record"].split("-")[0]), int(e["record"].split("-")[0])
        else:
            cv, ev = c.get("net", 0), e.get("net", 0)
        d = cv - ev
        diff += d
        better += d > 0; same += d == 0; worse += d < 0
        weeks.append({"week": pm["week"], "card": c["record"], "entered": e["record"], "card_net": c.get("net"),
                      "entered_net": e.get("net"), "diff": d})
    return {"better": better, "same": same, "worse": worse, "diff": diff, "weeks": weeks}


def finish(pms, pool, pts):
    last_st = None
    for pm in pms:
        s = (pm.get("standings") or {}).get(pool)
        if s and rank(s):
            last_st = (pm["week"], s)
    if pool in OUT:
        status = OUT[pool]
    elif pool == "bto":
        status = "Still alive."
    else:
        status = "Final week still to play."
    rk = rank(last_st[1]) if last_st else None
    return {"status": status, "rank": rk, "rank_week": last_st[0] if last_st else None,
            "standing": last_st[1] if last_st else None}


def build(root=ROOT, result_fn=None):
    pms = load(root)
    ch = chances(root)
    pools, net, unknown = {}, 0, []
    for pool, info in POOLS.items():
        pts = series(pms, pool)
        best, worst, n = calls(pms, pool, ch, result_fn)
        fin = finish(pms, pool, pts)
        entry = info["entry"]
        won = 0  # prizes counted only when paid; none confirmed yet
        if entry is None:
            unknown.append(info["title"])
        else:
            net += won - entry
        pools[pool] = {**info, "series": pts, "best": best, "worst": worst, "graded_picks": n, "finish": fin,
                       "money": {"entry": entry, "won": won, "net": None if entry is None else won - entry},
                       "card_vs_entry": card_vs_entry(pms, pool)}
    weeks = [pm["week"] for pm in pms]
    return {"year": YEAR, "weeks": [min(weeks), max(weeks)] if weeks else [], "net": net, "net_unknown": unknown,
            "headline": headline(pools, net, unknown), "pools": pools}


def _fmt(pool, v):
    return f"${v:,.0f}" if pool == "bto" else f"{v:,.0f} pts"


def headline(pools, net, unknown):
    bits = []
    y = pools["yahoo"]
    if y["finish"]["rank"]:
        r, of = y["finish"]["rank"]
        bits.append(f"Yahoo {r}{'st' if r == 1 else 'nd' if r == 2 else 'rd' if r == 3 else 'th'} of {of} after week {y['finish']['rank_week']}")
    b = pools["bto"]["series"]
    if b:
        peak = max(b, key=lambda p: p[1])
        bits.append(f"BTO peaked at {_fmt('bto', peak[1])} after week {peak[0]}, now {_fmt('bto', b[-1][1])} and still alive")
    c = pools["cfp"]["series"]
    if c:
        peak = max(c, key=lambda p: p[1])
        bits.append(f"CFP climbed to {_fmt('cfp', peak[1])} then busted Nov 28")
    sent = "; ".join(bits) + "."
    money_ = f"Net so far: {'-' if net < 0 else '+'}${abs(net):,.0f}"
    if unknown:
        money_ += f" (entries only; {', '.join(unknown)} entry fee not confirmed)"
    return {"sentence": sent, "money": money_}


def write(root=ROOT, docs=DOCS):
    data = build(root)
    docs.mkdir(parents=True, exist_ok=True)
    (docs / "recap.json").write_text(json.dumps(data, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    return data


if __name__ == "__main__":
    d = write()
    print(json.dumps({"headline": d["headline"], "weeks": d["weeks"]}, ensure_ascii=False))
