"""Per-league "what to do" block for the league tabs, rebuilt every run. Pure logic, no AI.

    matchup  one line: projected score vs opponent, or guillotine standing
    fixes    starters who can't play (bye/out/doubtful/empty) with the fix — same rules as the digest
    moves    healthy start/sit upgrades by projection
    adds     top free agents on rest-of-season value, who to drop, FAAB bid (shq/waivers.py)
    experts  ESPN experts' consensus rank for each player the advice names, and where our calls disagree (shq/experts.py)
    trades   trade finder lines + up to 3 fair offers that help both lineups (shq/trades.py)
    assets   3-Ball dynasty picks and minor leaguers from the league sheet (shq/dynasty.py)
    radar    NBA: rising free agents and bench players, my shrinking roles, injured starters' minutes (shq/radar.py)
    notes    informational lines (questionable today, games tonight, FAAB left, data age)"""
import traceback

from . import categories, decisions, digest, draft_race, dynasty, experts, nba_dyn, nba_games, nba_lineup, nba_swaps, nba_trade, nba_values, nfl_players, pv_calls, radar, trades, values, waivers
from .common import ct_label
from .status import OUTISH
from .swap import fa_adds, start_sit


NBA_POS = ("PG", "SG", "SF", "PF", "C")


def _matchup(league):
    standing = digest.standing_item(league)
    if standing:
        return standing["text"][0].upper() + standing["text"][1:]
    # starters who can't play count as zero, so the margin shows what the lineup is really worth
    mine = round(sum(p["proj"] for p in league.starters if not _dead(p)), 1)
    opp = " ".join((league.opponent or "").split())
    if getattr(league, "sport", "nfl") == "nba":
        return f"vs {opp}" if opp else None
    if opp and league.opp_proj is not None:
        diff = round(mine - league.opp_proj, 1)
        verdict = f"projected to win by {diff}" if diff > 0 else f"projected to lose by {-diff}" if diff < 0 else "dead even"
        return f"{mine} vs {league.opp_proj} ({opp}): {verdict}"
    return f"{mine} projected" + (f" vs {opp}" if opp else "")


def _dead(p):
    return bool(p.get("empty") or p["bye"] or p["status"] in digest.DEAD)


def _moves(league, now):
    if getattr(league, "sport", "nfl") == "nba":
        return nba_lineup.lines(league, now)
    draft = draft_race.active(league)   # rule 17: out of the race, only a clear gap still shows (never a tank)
    return [f"Start {b['name']} ({b['proj']}) over {s['name']} ({s['proj']}) at {s['slot']}, +{round(gain, 1)}"
            for s, b, gain in start_sit(league.starters, league.bench) if not _dead(s)
            and (not draft or draft_race.keep_move(gain))]


def valued(league):
    """FantasyCalc values + multi-week projections on every player; False where there are none (NBA,
    Kosmonauts, test leagues) or the free sources are down."""
    try:
        return values.annotate(league)
    except Exception:
        traceback.print_exc()
        return False


V2_ADDS = 3


def v2_adds(league):
    """Guillotine with War Room v2 current: the adds are v2's own calls and drops, in v2's order (most added win odds
    first), skipping Priced out; None when v2 isn't the bid source. Nov 10: the generic list said "Jaylen Warren for
    Woody Marks" and "Jordan Love for Braelon Allen" while v2 said Warren for Braelon Allen, Love for Woody Marks."""
    if not digest.v2_calls(league):
        return None
    g = league.guillotine
    out = []
    for b in g.get("bids") or []:
        if not b.get("v2") or b.get("call") == "priced out":
            continue
        head = f"Add {b['name']} ({b.get('pos') or '?'}, {b.get('team') or 'FA'}, {b.get('proj') or 0} proj)"
        drop = f", drop {b['drop']} (War Room v2" if b.get("drop") else " (War Room v2"
        gain = f", +{b['gain']} pts this week" if b.get("gain") else ""
        if b.get("free"):
            out.append(f"{head} now, no claim needed{drop}: add free{gain})")
        else:
            out.append(f"{head} on waivers{drop}: {b['call']}, bid ${b.get('bid', 0)}{gain}; claims run "
                       f"{g.get('waivers') or 'Wed 2:15a'} CT)")
        if len(out) == V2_ADDS:
            break
    return out or ["No free agent or claim War Room v2 recommends right now (its full list is below)."]


def adds(league, starting=()):
    """The league tab's adds. starting: ids of players today's Lineup moves start (NBA), never a swap's drop."""
    calls = v2_adds(league)
    if calls is not None:
        return calls
    if valued(league):
        dynasty = bool(getattr(league, "dynasty", False))
        # guillotine bids come from the survival model (shq/guillotine.py), not the generic ranges
        budget = 0 if getattr(league, "format", None) == "guillotine" else getattr(league, "faab_budget", 0)
        found = waivers.adds(league.starters, league.bench, league.free_agents, league.slots, dynasty=dynasty,
                             open_spots=getattr(league, "open_spots", 0), faab=getattr(league, "faab", None),
                             budget=budget, guillotine=getattr(league, "format", None) == "guillotine")
        if draft_race.active(league):   # rule 17: out of the race, a pickup must add long-term value, not points
            found = [a for a in found if draft_race.keep_add(a)]
            return [waivers.line(a) for a in found] or [
                "Draft-pick mode: no free agent adds clear long-term value over your weakest bench player."]
        return [waivers.line(a) for a in found] or ["No free agent improves your lineup, or beats a backup at his position, right now."]
    if getattr(league, "sport", "nfl") == "nba" and getattr(league, "values", None):
        league.swaps = nba_swaps.build(league, getattr(league, "cats", None), starting)
        return league.swaps["lines"] or ["No free agent beats anyone on your roster by enough this week."]
    if getattr(league, "sport", "nfl") == "nba":
        fas = sorted(((league.games_in_matchup(p), p["owned"], p) for p in league.free_agents if p["status"] not in OUTISH),
                     key=lambda t: (-t[0], -t[1]))[:3]
        return [f"{p['name']} ({'/'.join(x for x in NBA_POS if x in p['positions'])}, {p['team']}): {g} games left this week, {o}% owned"
                for g, o, p in fas]
    roster = league.starters + league.bench
    # dynasty benches hold stashes that project 0 this week, so name the comparison, not a drop
    dynasty = getattr(league, "dynasty", False)
    return [f"{fa['name']} ({fa['positions'][0]}, {fa['team']}, {fa['proj']} proj)"
            + ((f", beats your weakest {fa['positions'][0]} {who['name']} ({who['proj']}) this week" if dynasty
                else f" for {who['name']} ({who['proj']})") if who else "")
            for _, fa, who in fa_adds(roster, league.free_agents[:300])]


def trade_block(league):
    """{"lines": [...], "offers": [...]} or None where trades aren't covered."""
    if getattr(league, "sport", "nfl") != "nfl":
        return None
    if getattr(league, "platform", None) == "yahoo":
        return {"lines": ["Trade ideas aren't set up for this league."], "offers": []}
    if not getattr(league, "others", None) or not valued(league):
        return None
    if "_trades" not in league.__dict__:
        deadline = getattr(league, "trade_deadline", None)
        if not getattr(league, "trades_open", True):
            league._trades = {"lines": [f"Trade deadline has passed ({deadline})." if deadline else "Trades are closed."],
                              "offers": []}
        else:
            mine = league.starters + league.bench
            found = trades.offers(league.slots, mine, league.others)
            lines = trades.finder(league.slots, mine, league.others)
            if not found:
                lines.append("No fair 1-for-1 or 2-for-1 that helps both lineups right now.")
            if deadline:
                lines.append(f"Trade deadline: {deadline}.")
            league._trades = {"lines": lines, "offers": found,
                              "basis": "FantasyCalc " + ("dynasty" if league.fc_settings["dynasty"] else "redraft")
                                       + " values; lineup gain in projected points per game"
                                       # rule 3e (decision reset, Nov 28): name the goal, and say it isn't his
                                       + ". Goal used: more lineup points a game now"
                                       + (" (you haven't said whether this league should win now or build for later)"
                                          if league.fc_settings["dynasty"] else "")
                                       + f". Under +{trades.SMALL_GAIN}/gm is marked a small edge"}
    return league._trades


def value_calls(league):
    """Dynasty football: 3 buys, 3 sells and my rookie picks by our values vs the market (shq/pv_calls.py); best-effort."""
    if getattr(league, "sport", "nfl") != "nfl" or not getattr(league, "dynasty", False):
        return None
    try:
        return pv_calls.block(league)
    except Exception:
        traceback.print_exc()
        return None


def trend_radar(league, cats):
    """Best-effort like the rest of the advice: a failed ESPN pool read leaves the tab without the radar."""
    try:
        return radar.block(league, cats)
    except Exception:
        traceback.print_exc()
        return None


def player_values(league):
    """NBA category value for every player (shq/nba_values.py), also put on my roster rows. Best-effort: without it
    the tab keeps the category table and radar."""
    try:
        league.values = nba_trade.annotate(nba_values.build(league), bool(getattr(league, "dynasty", False)))
    except Exception:
        traceback.print_exc()
        league.values = None
    if league.values and getattr(league, "dynasty", False):
        try:
            nba_dyn.annotate(league.values)      # the fitted dynasty value replaces the age curve once it has shipped
        except Exception:
            traceback.print_exc()
    ids = nba_values.by_id(league.values)
    for p in league.starters + league.bench + getattr(league, "ir_blocked", []) + list(league.free_agents):
        p["cv"] = nba_values.label(ids.get(str(p.get("key"))))   # "cv": football's "val" is a FantasyCalc number
    return league.values


def football_players(league):
    """Football Players page rows (shq/nfl_players.py), kept on the league for run.py; best-effort."""
    try:
        league.players_block = nfl_players.build(league)
    except Exception:
        traceback.print_exc()
        league.players_block = None


def expert_ranks(league):
    """ESPN experts' consensus ranks on every football player ("exp"), before the Players page rows are built;
    best-effort (shq/experts.py)."""
    try:
        if getattr(league, "ctx", None) is not None:
            experts.annotate(league, experts.ranks_for(league.ctx))
    except Exception:
        traceback.print_exc()


def expert_block(league, lines):
    """The league page's "ESPN experts" block: ranks for each player the advice names, and where we disagree."""
    try:
        moves = [(s, b, g) for s, b, g in start_sit(league.starters, league.bench) if not _dead(s)][:3]
        return experts.block(league, lines, moves)
    except Exception:
        traceback.print_exc()
        return None


def games_plan(league, cats):
    """NBA games grid and streamers (shq/nba_games.py); best-effort like the rest of the advice."""
    try:
        return nba_games.build(league, cats)
    except Exception:
        traceback.print_exc()
        return None


def ir_room(items, swaps):
    """The IR fix names the drop that makes room for him when the roster is full (the same one Waiver adds names)."""
    if (swaps or {}).get("hold"):   # rule 6: he stays in IR (Waiver adds says why), so no "move him out" fix
        return [i for i in items if not (i["urgent"] and " out of IR: " in i["text"])]
    room = (swaps or {}).get("room") or []
    if not room:
        return items
    names = " and ".join(f"{p['name']} (value {p['v']:+.1f}/g)" for p in room)
    return [{**i, "text": i["text"] + f". Your roster is full, so moving him takes a drop: {names}, the weakest bench player Waiver adds doesn't already drop"}
            if i["urgent"] and " out of IR: " in i["text"] else i for i in items]


def dedupe_cat_adds(cats, swaps):
    """Category adds for a need a Waiver adds swap already helps are dropped: two different names for the same need
    read as two answers (Ball is Life, Nov 10: Jerami Grant for BLK there, Mo Bamba in Waiver adds)."""
    covered = {c for x in (swaps or {}).get("swaps") or [] for c in x["helps"]}
    if not cats or not covered or not cats.get("adds"):
        return cats
    cats["adds"] = [a for a in cats["adds"] if a.split(":")[0].removeprefix("For ") not in covered]
    return cats


def build(league, now):
    league.skipped = []          # moves he skipped in HQ (shq/decisions.py), filled by digest.league_items and below
    standing = digest.standing_item(league)
    if getattr(league, "sport", "nfl") != "nba":
        valued(league)   # cached; lets a fix's "add X and start him" name the same drop the adds list would
    items = [i for i in digest.league_items(league, now) if not (standing and i["text"] == standing["text"])]
    notes = [i["text"] for i in items if not i["urgent"]]
    race = getattr(league, "race", None)
    if race and race.get("out"):   # rule 17 (shq/draft_race.py): out of the race, the page says so and what pick he holds
        notes = ([race["text"]] if race.get("text") else []) + [race["pick_line"]] + notes
    faab = getattr(league, "faab", None)
    if faab is not None:
        notes.append(f"FAAB left: ${faab}")
    nba = getattr(league, "sport", "nfl") == "nba"
    cats = league.cats = categories.build(league) if nba else None
    league.radar = trend_radar(league, cats) if nba else None
    if cats and (league.radar or {}).get("shrink_ids"):   # the chase never says keep starting a shrinking role (Q-047)
        cats = league.cats = categories.build(league, skip=league.radar["shrink_ids"])
    if nba:
        player_values(league)
        shown, gone = decisions.split(league.name, nba_lineup.moves(league, now), now, get=lambda m: m["text"])
        shown = shown[:3]
        decisions.note(league, gone)
        add_lines = _unskipped(league, adds(league, [m["start_key"] for m in shown]), now)[:3]   # sets league.swaps; never drops a move's start
        # the radar's verdict follows Lineup moves and Waiver adds: "start him" only when a move backs it, and a riser
        # the swaps drop gets no start verdict at all (Q-047)
        radar.agree(league.radar, shown, league.bench, now, getattr(league, "swaps", None), league.starters)
        moves = [m["text"] for m in shown]
        items = ir_room(items, getattr(league, "swaps", None))
        cats = dedupe_cat_adds(cats, getattr(league, "swaps", None))
    else:
        expert_ranks(league)
        football_players(league)
        moves = _unskipped(league, _moves(league, now), now)[:3]
        add_lines = _unskipped(league, adds(league), now)[:3]
    exp = None if nba else expert_block(league, [i["text"] for i in items] + moves + add_lines)
    return {
        "matchup": _matchup(league) + (f" · Out of the playoff race: draft pick #{race['pick']} now"
                                       if race and race.get("out") and _matchup(league) else ""),
        "draft": race,
        "danger": bool(standing and standing["urgent"]),
        "fixes": [i["text"] for i in items if i["urgent"]],
        "moves": moves,
        "adds": add_lines,
        "trades": trade_block(league),
        "values": value_calls(league),
        "notes": notes,
        "cats": cats,
        "radar": league.radar,
        "games": games_plan(league, cats) if nba else None,
        "assets": dynasty.block(league.sport, now) if getattr(league, "assets", False) else None,
        "experts": exp,
        "built": ct_label(now),
        "skipped": list(league.skipped),
    }


def _unskipped(league, lines, now):
    """Lines without the moves he skipped in HQ (noted for the page's "You skipped" list)."""
    keep, gone = decisions.split(league.name, lines, now)
    decisions.note(league, gone)
    return keep
