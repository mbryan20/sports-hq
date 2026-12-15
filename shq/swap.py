"""Pure lineup logic: who to swap during the injury watch, and weekly start/sit ideas.

A player here is a dict with at least:
  id, name, slot, positions, status, kickoff (datetime|None), started (bool), bye (bool), proj (float)
"""
import datetime as dt

from .status import DEAD, OUTISH

FLEX_SLOTS = {
    "FLEX": {"RB", "WR", "TE"}, "W/R/T": {"RB", "WR", "TE"},
    "SUPER_FLEX": {"QB", "RB", "WR", "TE"}, "Q/W/R/T": {"QB", "RB", "WR", "TE"}, "OP": {"QB", "RB", "WR", "TE"},
    "WRRB_FLEX": {"WR", "RB"}, "W/R": {"WR", "RB"},
    "REC_FLEX": {"WR", "TE"}, "W/T": {"WR", "TE"},
}


def eligible(slot, positions):
    return slot in positions or bool(FLEX_SLOTS.get(slot, set()) & set(positions))


def playable(p, now):
    """Healthy, has a game this week, and that game hasn't locked."""
    return (p["status"] is None and not p["bye"] and p["kickoff"] is not None
            and not p["started"] and now < p["kickoff"])


def in_watch(p, now, lead_hours):
    k = p["kickoff"]
    return k is not None and not p["started"] and k - dt.timedelta(hours=lead_hours) <= now < k


def strength(p):
    """Points projection, or the category value per game in NBA category leagues (no points there; shq/nba_values.py)."""
    return (p.get("cv") or {}).get("v", p["proj"])


def strength_text(p):
    """'12.3 proj', or 'value +1.9/g, #33' for an NBA player with a category value."""
    v = p.get("cv")
    return f"value {v['v']:+.1f}/g, #{v['rk']}" if v else f"{p['proj']} proj"


MIN_FILL = 1.0   # a points-league fill-in projected under this is no fix (Nov 10: "start Carson Wentz", projected 0)
FA_EDGE = 5.0    # a free agent this many points better than the best bench fill-in is the real fix
Q_EDGE = 3.0     # a Questionable free agent this much better than the best healthy one is named instead, marked Q
WEAK_FILL = 5.0  # a bench fill-in under this gives way to a free agent projecting at least double him (Nov 10, 3-Ball FB:
                 # "start Kenyon Sadiq (4.0 proj)" while Pat Freiermuth, 8.2, was a free agent: a 4.2 gap, under FA_EDGE)


def slot_fa(slot, free_agents, now, skip=()):
    """Best playable free agent who can legally fill `slot`, by this week's projection (flex and superflex slots
    take every position they allow, so a dead QB in SUPER_FLEX/OP can be covered by a QB).
    A Questionable free agent (not one whose Out is only unconfirmed: `conflict`) is named only when he projects
    Q_EDGE+ more than the best healthy one, and the caller marks him Q (Nov 10: Drew Lock, Q but expected to play,
    18.7 vs Kyle McCord 12.4; ESPN tags many players a generic Q on Tuesdays)."""
    def ok(p, q):
        if p["id"] in skip or not p.get("positions") or not eligible(slot, p["positions"]):
            return False
        if not q:
            return playable(p, now)
        return (p["status"] == "Q" and not p.get("conflict") and not p["bye"] and p["kickoff"] is not None
                and not p["started"] and now < p["kickoff"])
    key = lambda p: (p["proj"], p.get("owned", 0))
    best = max((p for p in free_agents if ok(p, False)), key=key, default=None)
    q = max((p for p in free_agents if ok(p, True)), key=key, default=None)
    if q and (best is None or q["proj"] - best["proj"] >= Q_EDGE):
        return q
    return best


def q_tag(p):
    """", Q" for a Questionable player named in a fix, else "": it goes after the team inside the brackets,
    "add Drew Lock (SEA, Q, 15.7 proj)" (Nov 10: "(Q) (SEA, 15.7 proj)" read as two asides)."""
    return ", Q" if p.get("status") == "Q" else ""


def fa_over_bench(bench_pick, fa):
    """Points leagues: True when adding `fa` is the better fix for a dead starter than `bench_pick` (None = no
    bench fit): the bench option projects under MIN_FILL, the free agent beats him by FA_EDGE or more, or the bench
    option is weak (under WEAK_FILL) and the free agent projects at least double him. Suggestion only: nothing here
    ever adds or drops."""
    if fa is None:
        return False
    if bench_pick is None:
        return True
    b, f = bench_pick["proj"], fa["proj"]
    return f > b and (b < MIN_FILL or f - b >= FA_EDGE or (b < WEAK_FILL and f >= 2 * b))


def plan_injury_swaps(starters, bench, now, lead_hours=2):
    """For each OUT/IR/inactive starter inside its pre-kickoff window, pick the best healthy bench
    player who can legally fill that slot. Returns [{out, in (or None), slot}]."""
    used, plan = set(), []
    for s in starters:
        if s["status"] not in OUTISH or not in_watch(s, now, lead_hours):
            continue
        options = [b for b in bench
                   if b["id"] not in used and playable(b, now) and eligible(s["slot"], b["positions"])]
        pick = max(options, key=strength, default=None)
        if pick:
            used.add(pick["id"])
        plan.append({"out": s, "in": pick, "slot": s["slot"]})
    return plan


def start_sit(starters, bench, limit=3, min_gain=1.0):
    """Greedy best bench→starter upgrades for the week ahead. Dead slots (OUT/bye) count as 0.
    A bench player whose Out is unconfirmed (status.confirm shows him as Q with `conflict`, e.g. Sleeper says
    Out but ESPN's Out note is from last week) is never moved in: unconfirmed means don't act either way
    (Nov 10: "Start Garrett Wilson" while Sleeper listed him Out).
    Nor is a Doubtful one: the same page benches a Doubtful starter (Dec 15, Ollie Gordon II: "start him" in 3-Ball,
    "bench him" in Stempak)."""
    def value(p):
        return 0.0 if (p["status"] in OUTISH or p["bye"] or p.get("empty")) else p["proj"]

    live_bench = [b for b in bench if b["status"] not in DEAD and not b["bye"] and not b.get("conflict")]
    pairs = sorted(
        ((value(b) - value(s), s, b) for s in starters for b in live_bench
         if eligible(s["slot"], b["positions"]) and not s["started"] and not b["started"]),
        key=lambda t: -t[0])
    used, out = set(), []
    for gain, s, b in pairs:
        if gain < min_gain or s["id"] in used or b["id"] in used:
            continue
        used.update((s["id"], b["id"]))
        out.append((s, b, gain))
        if len(out) == limit:
            break
    return out


def slide_fix(dead, starters, bench, now, used=()):
    """(starter to move, bench player to start in his old slot) when no bench player fits `dead`'s slot but another
    starter does, or None. Dec 4, Domo Arigato: Tyler Shough (QB) Out, no bench QB, but Caleb Williams in SUPER_FLEX
    can move to QB and a bench RB starts in SUPER_FLEX; the page said "no bench fit" and named a free agent.
    Leaves alone the bench players and slots the page's own start/sit moves already use."""
    planned = start_sit(starters, bench)
    taken = set(used) | {b["id"] for _, b, _ in planned}
    leaving = {s["id"] for s, _, _ in planned}
    movers = [m for m in starters if m is not dead and m["id"] not in used and m["id"] not in leaving
              and m["slot"] != dead["slot"] and playable(m, now) and eligible(dead["slot"], m["positions"])]
    pairs = [(m, b) for m in movers for b in bench
             if b["id"] not in taken and playable(b, now) and eligible(m["slot"], b["positions"])]
    best = max(pairs, key=lambda t: strength(t[1]), default=None)
    return best if best and strength(best[1]) >= MIN_FILL else None


def _skill_pos(p):
    return next((x for x in p.get("positions") or [] if x in ("QB", "RB", "WR", "TE")), None)


def handcuff_of(p, roster):
    """The starter `p` backs up, or None. Rule 14 (fantasy-rules.md, Nov 14, Braelon Allen behind Breece Hall): a
    handcuff is an RB with another RB on the same NFL team on my roster who projects higher rest of season ("ppg"
    from values.annotate; this week's "proj" where there's none). That teammate is his starter."""
    if _skill_pos(p) != "RB" or not p.get("team"):
        return None
    ros = lambda q: q.get("ppg", q.get("proj") or 0) or 0
    team = str(p["team"]).upper()
    return max((q for q in roster if q is not p and q["id"] != p["id"] and not q.get("empty")
                and _skill_pos(q) == "RB" and str(q.get("team") or "").upper() == team and ros(q) > ros(p)),
               key=ros, default=None)


def fa_adds(roster, free_agents, limit=3):
    """Top free agents by projected gain over your weakest rostered player at that position.
    Rule 14: this list has no week-by-week projections to show a handcuff's trade-off, so a handcuff is never the
    player named; a position whose only candidates are handcuffs gets no add."""
    worst, cuffs = {}, set()
    for p in roster:
        pos = p["positions"][0] if p["positions"] else None
        # byes and injuries say nothing about whether he's droppable (think dynasty stashes)
        if p["bye"] or p["status"] in OUTISH:
            continue
        if handcuff_of(p, roster):
            cuffs.add(pos)
            continue
        v = p["proj"]
        if pos and (pos not in worst or v < worst[pos][0]):
            worst[pos] = (v, p)
    picks = []
    for fa in free_agents:
        if fa["status"] in OUTISH or fa["bye"] or not fa["positions"]:
            continue
        pos = fa["positions"][0]
        if pos in cuffs and pos not in worst:   # the only player he'd go "over" is a handcuff: keep him
            continue
        base, who = worst.get(pos, (0.0, None))
        picks.append((fa["proj"] - base, fa, who))
    picks.sort(key=lambda t: -t[0])
    return [t for t in picks if t[0] > 0][:limit]
