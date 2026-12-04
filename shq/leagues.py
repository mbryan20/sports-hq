"""Build a uniform view of each league and wire up its platform-specific actions."""
import datetime as dt
import re
import traceback

from . import espn, espn_fantasy as ef, experts, nba_status, sleeper, values
from .common import iso, parse_iso
from .config import TZ, SEASON, SLEEPER_TEAM_NAME, SLEEPER_USERNAME, YAHOO_LEAGUE_NAME, YAHOO_SCORING
from .status import OUTISH, confirm, worst
from .applinks import links as app_links
from .yahoo import Yahoo


class LeagueOver(Exception):
    """This team is out of the league (e.g. guillotined); skip it quietly."""


class Context:
    """Week-level data shared by both leagues."""

    def __init__(self, now):
        self.now = now
        st = sleeper.state()
        week = max(1, int(st.get("week") or 1))
        games = espn.games(SEASON, week)
        # Once every game of the week is final, everything (lineups, weekly) looks ahead.
        if games and all(g["state"] == "post" for g in games.values()) and week < 18:
            week += 1
            games = espn.games(SEASON, week)
        self.week, self.games = week, games
        self.proj = sleeper.projections(SEASON, week)
        self.players = sleeper.players()
        self.espn_report = espn.injury_report()
        self.espn_inj = {aid: r["status"] for aid, r in self.espn_report.items()}
        self.espn_by_name = {(name_key(r["name"]), r["team"]): aid for aid, r in self.espn_report.items()}
        # NFL game designations (Out/Doubtful) are reset each week; they count from Tuesday on
        local = now.astimezone(TZ)
        self.week_start = (local - dt.timedelta(days=(local.weekday() - 1) % 7)).replace(
            hour=0, minute=0, second=0, microsecond=0)
        self.yahoo_to_sleeper = {str(p["yahoo_id"]): pid for pid, p in self.players.items() if p.get("yahoo_id")}
        self.by_name = {}
        for pid, p in self.players.items():
            if p.get("position") != "DEF":
                self.by_name.setdefault(name_key(p.get("full_name")), []).append(pid)

    def match(self, name, team, pos):
        """Sleeper id for a player known only by name/team/position (many Yahoo ids aren't mapped)."""
        cands = self.by_name.get(name_key(name), [])
        for want_team in (True, False):
            for pid in cands:
                p = self.players[pid]
                if pos in (p.get("fantasy_positions") or [p.get("position")]) and \
                        (not want_team or espn.norm_team(p.get("team")) == espn.norm_team(team)):
                    return pid
        return None

    def kickoffs(self):
        return sorted({g["kickoff"] for g in self.games.values() if g["kickoff"]})

    def ros(self):
        """Sleeper projections for the next few weeks (trade and waiver values)."""
        if "_ros" not in self.__dict__:
            self._ros = values.ros_projections(SEASON, self.week)
        return self._ros

    def ros_ids(self):
        return {pid for wk in self.ros()["weeks"].values() for pid in wk["stats"]}

    def espn_to_sleeper(self):
        if "_espn_map" not in self.__dict__:
            self._espn_map = {str(p["espn_id"]): pid for pid, p in self.players.items() if p.get("espn_id")}
        return self._espn_map

    def pro_schedule(self, sport, season):
        cache = self.__dict__.setdefault("_sched", {})
        if (sport, season) not in cache:
            cache[(sport, season)] = ef.pro_schedule(sport, season)
        return cache[(sport, season)]

    def injuries(self, sport):
        return {aid: r["status"] for aid, r in self.injury_report(sport).items()}

    def injury_report(self, sport):
        if sport == "nfl":
            return self.espn_report
        cache = self.__dict__.setdefault("_inj", {})
        if sport not in cache:
            cache[sport] = espn.injury_report("basketball/nba")
        return cache[sport]

    def nba_gameday(self, game_day=True):
        """Game-day NBA status (the official injury report and Sleeper, shq/nba_status.py), read once per run.
        Never raises: an empty feed leaves ESPN's statuses as they are."""
        if "_gd" not in self.__dict__:
            self._gd = nba_status.load(self.now, game_day)
        return self._gd


def fix_name(name):
    """The app's own league name, spelled right (Sleeper's guillotine league is "Damon's Guilltoine League 2026").
    Skip matching keys on "guill", so either spelling still matches (shq/decisions.py)."""
    return name.replace("Guilltoine", "Guillotine") if isinstance(name, str) else name


def name_key(name):
    words = re.sub(r"[^a-z ]", "", (name or "").lower().replace("-", " ")).split()
    return " ".join(w for w in words if w not in ("jr", "sr", "ii", "iii", "iv", "v"))


def score(stats, scoring):
    if not stats:
        return 0.0
    return round(sum(v * scoring[k] for k, v in stats.items()
                     if k in scoring and isinstance(v, (int, float))), 1)


def make_player(ctx, scoring, pid, slot, *, name=None, team=None, positions=None, native=None, key=None):
    db = ctx.players.get(pid or "", {})
    pr = ctx.proj.get(pid or "", {})
    pp = pr.get("player") or {}
    # A platform's team (Yahoo's laptop read, twice a day) can predate a trade; Sleeper's live projections are
    # read every run, so when they name another team his game, kickoff and bye follow Sleeper's.
    live = values.live_team(pr)
    team = espn.norm_team(team or live or db.get("team")) or None
    if pid and live and espn.norm_team(live) != team:
        team = espn.norm_team(live)
    positions = positions or db.get("fantasy_positions") or ([db["position"]] if db.get("position") else [])
    sleeper_status = db.get("status") if db.get("status") not in (None, "Active") else None
    # Sleeper's DB lacks ESPN ids for many players (rookies especially), so fall back to name + team
    espn_id = str(db.get("espn_id") or "") or ctx.espn_by_name.get((name_key(name or db.get("full_name")), team))
    entry = ctx.espn_report.get(espn_id or "")
    sources = [("Sleeper", pp.get("injury_status") or db.get("injury_status")),
               ("Sleeper", sleeper_status),
               ("ESPN", entry and entry["status"])]
    if native:
        sources.insert(0, native)
    status, why, news, conflict = confirm(*worst(*sources), entry, ctx.week_start)
    game = ctx.games.get(team) if team else None
    kickoff = game["kickoff"] if game else None
    started = bool(game) and (game["state"] != "pre" or ctx.now >= kickoff)
    return {
        "id": pid or key or name, "key": key, "name": name or db.get("full_name") or pid or "Empty",
        "team": team, "positions": positions, "slot": slot,
        "status": status, "why": why, "news": news, "conflict": conflict,
        "kickoff": kickoff, "started": started, "bye": bool(team) and game is None,
        "opp": (("vs " if game["home"] else "@") + game["opp"]) if game else None,
        "proj": score(pr.get("stats"), scoring),
        "empty": not pid,
    }


def sleeper_faab(league_settings, my_settings):
    """(season budget, dollars left), or (0, None) when the league doesn't bid. Sleeper keeps a leftover waiver_budget
    even with bidding off: waiver_type 2 is FAAB, 0/1 are rolling or reverse-standings waivers with no bids. Sunday's
    Best is type 0 with $100 left over, so the page said "Bid $1-3" and "FAAB left: $100" (hopper item 1, Nov 20)."""
    st = league_settings or {}
    if st.get("waiver_type") not in (None, 2):
        return 0, None
    budget = st.get("waiver_budget") or 0
    return budget, (budget - ((my_settings or {}).get("waiver_budget_used") or 0) if budget else None)


class SleeperLeague:
    platform = "sleeper"
    can_write = False

    def __init__(self, ctx, name=SLEEPER_TEAM_NAME, league_id=None, fmt=None):
        if league_id:
            lg, uid, users = sleeper.league_by_id(SLEEPER_USERNAME, league_id)
        else:
            lg, uid, users = sleeper.find_league(SLEEPER_USERNAME, name, SEASON)
        self.key, self.name, self.week, self.format = f"sleeper:{lg['league_id']}", name, ctx.week, fmt
        self.ctx, self.league_name = ctx, lg["name"]
        self.scoring = lg["scoring_settings"]
        self.settings = lg.get("settings") or {}   # playoff seeds and weeks, for draft-pick mode (shq/draft_race.py)
        self.team_count = lg.get("total_rosters") or 12
        rosters = sleeper.rosters(lg["league_id"])
        mine = next(r for r in rosters if r["owner_id"] == uid)
        if not mine.get("players"):
            raise LeagueOver(f"{name}: no roster left (eliminated)")
        slots = [s for s in lg["roster_positions"] if s != "BN"]
        # kept for the guillotine model (shq/guillotine.py), which needs every team's roster
        self.rosters, self.users, self.roster_slots, self.my_roster_id = rosters, users, slots, mine["roster_id"]
        starter_ids = list(mine.get("starters") or [])
        held = set(mine.get("reserve") or []) | set(mine.get("taxi") or [])
        mp = lambda pid, slot: make_player(ctx, self.scoring, pid if pid not in (None, "0") else None, slot)
        self.starters = [mp(pid, slot) for slot, pid in zip(slots, starter_ids)]
        self.bench = [mp(pid, "BN") for pid in mine.get("players") or [] if pid not in starter_ids and pid not in held]
        self.slots = slots
        self.open_spots = max(0, len(lg["roster_positions"]) - len([p for p in mine.get("players") or [] if p not in held]))
        names = {u["user_id"]: (u.get("metadata") or {}).get("team_name") or u.get("display_name") for u in users}
        self.team_names = {r["roster_id"]: names.get(r["owner_id"]) for r in rosters}
        # every other live roster, for the trade finder (guillotined teams have no players left)
        self.others = [{"name": names.get(r["owner_id"]) or f"Team {r['roster_id']}",
                        "players": [mp(pid, "BN") for pid in r["players"]]}
                       for r in rosters if r is not mine and r.get("players")]
        deadline = (lg.get("settings") or {}).get("trade_deadline")
        self.trades_open = not (lg.get("settings") or {}).get("disable_trades") and not (deadline and ctx.week > deadline)
        self.trade_deadline = f"week {deadline}" if deadline and deadline < 99 else None

        rostered = {p for r in rosters for p in (r.get("players") or [])}
        # this week's projections miss players on bye, so take anyone projected in the next few weeks
        pool = set(ctx.proj) | (ctx.ros_ids() if hasattr(ctx, "ros") else set())
        self.free_agents = sorted(
            (make_player(ctx, self.scoring, pid, "FA") for pid in pool
             if pid not in rostered and pid in ctx.players and ctx.players[pid].get("team")),
            key=lambda p: -p["proj"])

        self.standing = self._standing(ctx, rosters, mine) if fmt == "guillotine" else None
        self.faab_budget, self.faab = sleeper_faab(lg.get("settings"), mine.get("settings"))
        self.opponent, self.opp_proj, self.matchups = None, None, []
        try:
            ms = self.matchups = sleeper.matchups(lg["league_id"], ctx.week) or []
            me = next(m for m in ms if m["roster_id"] == mine["roster_id"])
            opp = next((m for m in ms if m["matchup_id"] == me["matchup_id"] and m["roster_id"] != me["roster_id"]), None)
            if opp:
                owner = next(r["owner_id"] for r in rosters if r["roster_id"] == opp["roster_id"])
                u = next((u for u in users if u["user_id"] == owner), {})
                self.opponent = (u.get("metadata") or {}).get("team_name") or u.get("display_name")
                self.opp_proj = round(sum(score((ctx.proj.get(p) or {}).get("stats"), self.scoring)
                                          for p in opp.get("starters") or [] if p != "0"), 1)
        except (StopIteration, KeyError, TypeError):
            pass

    def _standing(self, ctx, rosters, mine):
        """Guillotine: where my starters' projection ranks among teams still alive (lowest is cut)."""
        proj = lambda r: sum(score((ctx.proj.get(p) or {}).get("stats"), self.scoring)
                             for p in r.get("starters") or [] if p != "0")
        alive = [(proj(r), r["roster_id"]) for r in rosters if r.get("players")]
        if len(alive) < 2:
            return None
        alive.sort(reverse=True)
        rank = next(i for i, (_, rid) in enumerate(alive, 1) if rid == mine["roster_id"])
        lowest_other = min(v for v, rid in alive if rid != mine["roster_id"])
        my = next(v for v, rid in alive if rid == mine["roster_id"])
        return {"rank": rank, "n": len(alive), "gap": round(my - lowest_other, 1)}

    def best_fa(self, positions, now):
        from .swap import playable
        return next((p for p in self.free_agents if set(p["positions"]) & set(positions) and playable(p, now)), None)


class YahooLeague:
    platform = "yahoo"

    def __init__(self, ctx, client=None):
        self.ctx = ctx
        self.y = client or Yahoo()
        self.name, self.week, self.scoring = YAHOO_LEAGUE_NAME, ctx.week, YAHOO_SCORING
        self.lk, self.tk, self.team_name = self.y.my_team(YAHOO_LEAGUE_NAME, SEASON)
        self.key = f"yahoo:{self.lk}"
        self.can_write = True  # optimistic; flips off on the first YahooWriteDenied
        self.load_roster()
        self.opponent, self.opp_proj = self.y.opponent(self.tk, ctx.week), None
        self._fa_cache = {}
        self.others = self.load_others()

    def load_others(self):
        """The other teams' players, for the Players page's owners and ranks. Best-effort: [] leaves the lineup advice
        as it is and the page ranking my roster and the free agents only."""
        try:
            return [{"name": t["name"] or t["key"], "players": [self._player(p, "BN") for p in t["players"]]}
                    for t in self.y.league_rosters(self.lk, self.week) if t["key"] != self.tk and t["players"]]
        except Exception:
            traceback.print_exc()
            return []

    def _player(self, yp, slot):
        pid = self.ctx.yahoo_to_sleeper.get(str(yp["yahoo_id"]))
        if yp["pos"] == "DEF":
            pid = espn.norm_team(yp["team"])
        elif pid is None and yp["name"] and hasattr(self.ctx, "match"):   # an empty slot has no name to match
            pid = self.ctx.match(yp["name"], yp["team"], yp["pos"])
        positions = [p for p in yp["eligible"] if p not in ("BN", "IR", "W/R/T")] or [yp["pos"]]
        return make_player(self.ctx, self.scoring, pid, slot, name=yp["name"], team=yp["team"],
                           positions=positions, native=("Yahoo", yp["status"]), key=yp["key"])

    def load_roster(self):
        roster = self.y.roster(self.tk, self.week)
        # Yahoo's roster lists players only, so an empty slot is missing. Nov 25: waivers dropped the QB and
        # DEF, leaving both slots empty with Stafford and the Browns on the bench, and nothing flagged it.
        # Add each missing one-of slot as an empty starter so the guard flags "empty slot" with the bench fix.
        for slot in ("QB", "K", "DEF"):
            if not any(p["slot"] == slot for p in roster):
                empty = {"slot": slot, "name": "", "yahoo_id": "", "key": None, "team": "", "pos": slot,
                         "eligible": [slot], "status": None}
                roster = [empty] + list(roster) if slot == "QB" else list(roster) + [empty]
        self.starters = [self._player(p, p["slot"]) for p in roster if p["slot"] not in ("BN", "IR", "IR+")]
        self.bench = [self._player(p, "BN") for p in roster if p["slot"] == "BN"]
        self.slots = [p["slot"] for p in self.starters]

    def fa_at(self, position):
        if position not in self._fa_cache:
            self._fa_cache[position] = sorted((self._player(p, "FA") for p in self.y.free_agents(self.lk, position)),
                                              key=lambda p: -p["proj"])
        return self._fa_cache[position]

    @property
    def free_agents(self):
        out = []
        for pos in ("QB", "RB", "WR", "TE", "K", "DEF"):
            out += self.fa_at(pos)
        return sorted(out, key=lambda p: -p["proj"])

    def best_fa(self, positions, now):
        from .swap import playable
        cands = [p for pos in positions for p in self.fa_at(pos) if playable(p, now)]
        return max(cands, key=lambda p: p["proj"], default=None)

    def execute_swap(self, out_p, in_p):
        """Bench out_p, start in_p in its slot, then read the roster back to confirm."""
        moves = [(in_p["key"], out_p["slot"])]
        if out_p.get("key"):   # an empty slot has nobody to bench
            moves.insert(0, (out_p["key"], "BN"))
        self.y.set_positions(self.tk, self.week, moves)
        roster = {p["key"]: p["slot"] for p in self.y.roster(self.tk, self.week)}
        ok = all(roster.get(k) == s for k, s in moves)
        if ok:
            self.load_roster()
        return ok


class SavedYahooLeague(YahooLeague):
    """Kosmonauts from what the laptop's scheduled task reads off the Yahoo website
    (state/kosmonauts_roster.json) — used only while Yahoo's API is still gated. Read-only, so swaps
    and adds come as pushes/notes for you to act on. Free agents are the top ~15 available players per
    position from the league's player list, dropped once that read is older than FA_STALE_HOURS."""
    can_write = False
    saved = True
    FA_STALE_HOURS = 48

    def __init__(self, ctx, saved):
        self.ctx, self.name, self.week, self.scoring = ctx, YAHOO_LEAGUE_NAME, ctx.week, YAHOO_SCORING
        self.key, self.captured = "yahoo:saved", parse_iso(saved["captured"])
        self.opponent, self.opp_proj = saved.get("opponent"), None
        roster = saved["players"]
        self.starters = [self._player(p, p["slot"]) for p in roster if p["slot"] not in ("BN", "IR", "IR+")]
        self.bench = [self._player(p, "BN") for p in roster if p["slot"] == "BN"]
        self.slots = [p["slot"] for p in self.starters]
        fa_captured = parse_iso(saved["fa_captured"]) if saved.get("fa_captured") else None
        fresh = fa_captured is not None and (ctx.now - fa_captured).total_seconds() < self.FA_STALE_HOURS * 3600
        self.fa_captured = fa_captured
        self._free_agents = sorted((self._player(p, "FA") for p in saved.get("free_agents") or [] if fresh),
                                   key=lambda p: -p["proj"])

    @property
    def free_agents(self):
        return self._free_agents

    def best_fa(self, positions, now):
        from .swap import playable
        return next((p for p in self.free_agents if set(p["positions"]) & set(positions) and playable(p, now)), None)


class SnapshotMissing(Exception):
    """A private ESPN league whose laptop snapshot hasn't been saved yet."""


class EspnLeague:
    """ESPN football/basketball league. Read-only: swaps and adds come as pushes for Michael."""
    platform = "espn"
    can_write = False

    def __init__(self, ctx, cfg):
        sport = self.sport = cfg["sport"]
        self.ctx, self.cfg, self.name = ctx, cfg, cfg["name"]
        if cfg.get("private"):
            data = ef.load_snapshot(sport, cfg["league_id"])
            if not data:
                raise SnapshotMissing(f"{self.name}: waiting for the laptop's first ESPN snapshot")
            self.captured = parse_iso(data["captured"])
        else:
            data = ef.fetch_public(sport, cfg["season"], cfg["league_id"], cfg["team_id"])
            self.captured = None
        self.data, self.key = data, f"espn:{sport}:{cfg['league_id']}"
        self.league_name, self.opponent, self.opp_proj = data.get("league_name"), data.get("opponent"), None
        self.sched = ctx.pro_schedule(sport, data["season"])
        self.report = ctx.injury_report(sport)
        self.inj = {aid: r["status"] for aid, r in self.report.items()}
        self.period = data["scoring_period"]
        if sport == "nba" and self.captured:  # NBA periods are days; roll a morning snapshot forward
            self.period += (ctx.now.astimezone(TZ).date() - self.captured.astimezone(TZ).date()).days
        self.week = data["matchup_period"] if sport == "nba" else ctx.week
        # NBA: today's status from the official injury report and Sleeper on top of ESPN's (Q-058)
        self.gd = None
        if sport == "nba" and hasattr(ctx, "nba_gameday"):
            self.gd = ctx.nba_gameday(any(t.get("games", {}).get(self.period) for t in self.sched.values()))
        bench = ef.BENCH[sport]
        roster = data["roster"]
        self.starters = [self._player(p) for p in roster if p["slot"] not in bench]
        self.bench = [self._player(p) for p in roster if p["slot"] == bench[0]]
        # ESPN only lets Out/IR/suspended players sit in an IR slot and blocks adds and drops until anyone
        # else is moved out
        self.ir_blocked = [self._player(p, "IR") for p in roster
                           if p["slot"] == bench[1] and p.get("injury") not in ef.IR_OK]
        self.free_agents = sorted((self._player(p, "FA") for p in data.get("free_agents") or []),
                                  key=lambda p: (-p["proj"], -p["owned"]))
        names = ef.SLOT_NAMES[sport]
        self.slots = [names[int(k)] for k, n in sorted((data.get("slot_counts") or {}).items(), key=lambda kv: int(kv[0]))
                      for _ in range(n) if int(k) in names and int(k) not in bench]
        self.team_count = data.get("size") or (len(data["teams"]) + 1 if data.get("teams") else 12)
        self.open_spots = max(0, sum(n for k, n in (data.get("slot_counts") or {}).items() if int(k) != bench[1])
                              - len([p for p in roster if p["slot"] != bench[1]]))
        self.others = [{"name": t["name"], "players": [self._player(p, "BN") for p in t["roster"]]}
                       for t in data.get("teams") or []]
        deadline = cfg.get("trade_deadline") or data.get("trade_deadline")
        self.trades_open = not deadline or ctx.now < parse_iso(deadline)
        self.trade_deadline = ct_date(parse_iso(deadline)) if deadline else None
        faab = data.get("faab") or {}
        self.faab_budget = faab.get("budget") or 0
        self.faab = self.faab_budget - (faab.get("spent") or 0) if self.faab_budget else None

    def value_scoring(self):
        return {**values.DEFAULT_SCORING, **(self.data.get("scoring") or {})}

    def _live_team(self, p, positions):
        """ESPN's pro schedule entry for the team Sleeper's live projections put him on, when that differs from
        the snapshot's (a trade since the laptop's last read); None otherwise."""
        ctx = self.ctx
        if self.sport != "nfl" or not getattr(ctx, "proj", None):
            return None
        sid = ctx.espn_to_sleeper().get(str(p["id"])) if hasattr(ctx, "espn_to_sleeper") else None
        pos = next((x for x in positions if x in values.SKILL), None)
        if not sid and pos and hasattr(ctx, "match"):
            old = self.sched.get(p.get("pro_team"), {}).get("abbrev")
            sid = ctx.match(p["name"], old, pos)
        live = espn.norm_team(values.live_team(ctx.proj.get(sid or "")))
        if not live or live == espn.norm_team(self.sched.get(p.get("pro_team"), {}).get("abbrev")):
            return None
        return next((t for t in self.sched.values() if espn.norm_team(t.get("abbrev")) == live), None)

    def _player(self, p, slot=None):
        names, bench = ef.SLOT_NAMES[self.sport], ef.BENCH[self.sport]
        positions = [names[x] for x in p.get("eligible", []) if x in names and x not in bench]
        team = self._live_team(p, positions) or self.sched.get(p.get("pro_team"), {})
        games = team.get("games", {}).get(self.period, [])
        kickoff, opp_id, home = games[0] if games else (None, None, None)
        entry = self.report.get(str(p["id"]))
        status, why, news, conflict = confirm(*worst(("ESPN", p.get("injury")), ("ESPN", entry and entry["status"])),
                                              entry, self.ctx.week_start if self.sport == "nfl" else None)
        gd = None
        if self.gd:
            status, why, news, conflict, gd = self.gd.apply((status, why, news, conflict), entry, p["name"],
                                                            team.get("abbrev"), kickoff)
        return {
            "id": f"espn{p['id']}", "key": p["id"], "name": p["name"], "team": team.get("abbrev") or None,
            "positions": positions,
            "slot": slot or names.get(p["slot"], str(p["slot"])), "status": status, "why": why,
            "news": news, "conflict": conflict,
            "kickoff": kickoff, "started": bool(kickoff) and self.ctx.now >= kickoff,
            "bye": bool(p.get("pro_team")) and not games,
            "opp": (("vs " if home else "@") + self.sched.get(opp_id, {}).get("abbrev", "?")) if games else None,
            "proj": p.get("proj") or 0.0, "owned": p.get("owned", 0), "empty": False, "gd": gd,
        }

    def gameday(self, pid, name, pro_team, injury):
        """(status, why) when today's NBA injury report or Sleeper decided this player's status (the Players page),
        else None."""
        if not self.gd:
            return None
        team = self.sched.get(pro_team, {})
        games = team.get("games", {}).get(self.period, [])
        entry = self.report.get(str(pid))
        base = confirm(*worst(("ESPN", injury), ("ESPN", entry and entry["status"])), entry, None)
        status, why, _, _, gd = self.gd.apply(base, entry, name, team.get("abbrev"), games[0][0] if games else None)
        return (status, why) if gd else None

    def games_in_matchup(self, p):
        """Games left this matchup period for the player's team (NBA)."""
        # ESPN basketball periods are days and matchups run Monday-Sunday, so count today..Sunday.
        team = next((t for t in self.sched.values() if t["abbrev"] == p["team"]), None)
        days_left = 6 - self.ctx.now.astimezone(TZ).weekday()
        return sum(len(team["games"].get(d, [])) for d in range(self.period, self.period + days_left + 1)) if team else 0

    def kickoffs(self):
        return {p["kickoff"] for p in self.starters + self.bench if p["kickoff"]}

    def best_fa(self, positions, now):
        from .swap import playable, strength
        cands = [p for p in self.free_agents if set(p["positions"]) & set(positions) and playable(p, now)]
        return max(cands, key=lambda p: (strength(p), p["owned"]), default=None)


def ct_date(d):
    local = d.astimezone(TZ)
    return f"{local.strftime('%b')} {local.day}"


def view(league, advice=None):
    """JSON for the Lineup tab. Player names and NFL info only — no IDs or tokens."""
    def row(p):
        flags = []
        if p.get("empty"):
            flags.append("EMPTY")
        if p["bye"]:
            flags.append("NO GAME" if getattr(league, "sport", "nfl") == "nba" else "BYE")
        if p["status"]:
            flags.append(p["status"])
        if p["team"] is None and not p.get("empty") and p["slot"] != "DEF":
            flags.append("NO TEAM")
        return {"slot": p["slot"], "name": p["name"], "team": p["team"], "pos": "/".join(p["positions"][:2]),
                "opp": p["opp"], "kickoff": iso(p["kickoff"]), "started": p["started"], "proj": p["proj"],
                "status": p["status"], "why": p["why"], "flags": flags, **({"cv": p["cv"]} if p.get("cv") else {}),
                **({"exp": experts.label(p["exp"])} if p.get("exp") else {}),   # ESPN experts' rank (shq/experts.py)
                "news": {**p["news"], "at": iso(p["news"]["at"])} if p.get("news") and p["status"] else None}
    return {
        "name": league.name, "platform": league.platform, "week": league.week,
        "sport": getattr(league, "sport", "nfl"), "format": getattr(league, "format", None),
        "snapshot": iso(league.captured) if getattr(league, "captured", None) and not getattr(league, "saved", False) else None,
        "league": fix_name(getattr(league, "league_name", None)),
        "opponent": league.opponent, "opp_proj": league.opp_proj,
        "roster_synced": iso(league.captured) if getattr(league, "saved", False) else None,
        # category leagues have no points: no team projection (the page shows the category outlook instead)
        # starters who can't play (empty, bye, OUT/IR/Doubtful) count 0, same as the headline (shq/advice.py, Q-048)
        "proj": None if getattr(league, "sport", "nfl") == "nba" else round(sum(
            p["proj"] for p in league.starters
            if not (p.get("empty") or p["bye"] or p["status"] in OUTISH | {"D"})), 1),
        "starters": [row(p) for p in league.starters], "bench": [row(p) for p in league.bench],
        "advice": advice,
        # one-tap links to the exact app screen (shq/applinks.py, backburner 4c)
        **({"app": app_links(league)} if app_links(league) else {}),
        # NBA: where today's statuses come from (shq/nba_status.py credits the NBA injury report and Sleeper)
        **({"status_basis": league.gd.credit()} if getattr(league, "gd", None) is not None else {}),
    }
