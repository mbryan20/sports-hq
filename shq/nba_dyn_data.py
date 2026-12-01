"""Past NBA seasons for the 3-Ball dynasty model (shq/nba_dyn.py): free reads, laptop only, cached, never committed.

- stats.nba.com leaguedashplayerstats (the public JSON nba.com's stats pages load; what the nba_api package wraps):
  every player's per-game line and age, for each season 2014-15 to 2025-26, read three ways: through Nov 30 (about
  20 games in, where the season is in late November), through Jan 31, and the full regular season. 2020-21 started
  Dec 22, so its two partial reads stop at the same number of games in (Jan 24, Mar 15). stats.nba.com times out from
  GitHub Actions (shq/radar.py), so this runs on the laptop only; the cloud uses the fitted numbers in
  state/nba_dyn_model.json.
- ESPN's preseason ROTO rank for each season (fantasy.espn.com's public league-defaults player list, no sign-in): the
  "ESPN rank order" baseline the model is tested against. ESPN keeps these from 2020 on (2019 and earlier read empty).

Raw reads stay in .cache/nba_dyn/ (gitignored): third-party data is never committed. One read every PAUSE seconds,
a generic User-Agent, each file read once ever.

    py -m shq.nba_dyn_data      read whatever isn't cached yet
"""
import json
import time
import unicodedata

import requests

from .common import CACHE

DIR = CACHE / "nba_dyn"
PAUSE = 3
FIRST, LAST = 2015, 2026            # season ids by the year they end: 2015 = 2014-15
STATS = "https://stats.nba.com/stats/leaguedashplayerstats"
STATS_HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", "Referer": "https://www.nba.com/",
                 "Origin": "https://www.nba.com", "Accept": "application/json, text/plain, */*"}
ESPN = "https://lm-api-reads.fantasy.espn.com/apis/v3/games/fba/seasons/{}/segments/0/leaguedefaults/3"
ESPN_HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; data-reader/1.0)"}
SNAPS = ("nov30", "jan31", "full")
CUTOFF = {"nov30": "11/30/{y0}", "jan31": "01/31/{y1}", "full": ""}
CUTOFF_2021 = {"nov30": "01/24/2021", "jan31": "03/15/2021", "full": ""}     # the Dec 22 start


def season_str(y):
    return f"{y - 1}-{str(y)[2:]}"


def cutoff(y, snap):
    if y == 2021:
        return CUTOFF_2021[snap]
    return CUTOFF[snap].format(y0=y - 1, y1=y)


def _params(y, snap):
    return dict(Season=season_str(y), SeasonType="Regular Season", PerMode="PerGame", MeasureType="Base", LeagueID="00",
                PlusMinus="N", PaceAdjust="N", Rank="N", LastNGames=0, Month=0, OpponentTeamID=0, Period=0, DateFrom="",
                DateTo=cutoff(y, snap), GameSegment="", Location="", Outcome="", PORound=0, SeasonSegment="",
                ShotClockRange="", VsConference="", VsDivision="", TeamID=0, Conference="", Division="", GameScope="",
                PlayerExperience="", PlayerPosition="", StarterBench="", TwoWay=0, College="", Country="", DraftPick="",
                DraftYear="", Height="", Weight="")


def stats_file(y, snap):
    return DIR / f"stats_{y}_{snap}.json"


def espn_file(y):
    return DIR / f"espn_rank_{y}.json"


def read_stats(y, snap):
    r = requests.get(STATS, params=_params(y, snap), headers=STATS_HEADERS, timeout=60)
    r.raise_for_status()
    rs = r.json()["resultSets"][0]
    return {"headers": rs["headers"], "rows": rs["rowSet"]}


def read_espn(y):
    filt = {"players": {"limit": 400, "sortDraftRanks": {"sortPriority": 100, "sortAsc": True, "value": "ROTO"}}}
    r = requests.get(ESPN.format(y), params={"view": "kona_player_info"},
                     headers={**ESPN_HEADERS, "X-Fantasy-Filter": json.dumps(filt)}, timeout=60)
    if r.status_code == 404:          # ESPN doesn't keep that season: no baseline for it
        return []
    r.raise_for_status()
    out = []
    for e in r.json().get("players") or []:
        p = e.get("player") or e
        rk = ((p.get("draftRanksByRankType") or {}).get("ROTO") or {}).get("rank")
        if rk:
            out.append({"name": p.get("fullName"), "espn": p.get("id"), "rank": rk})
    return sorted(out, key=lambda x: x["rank"])


def fetch():
    DIR.mkdir(parents=True, exist_ok=True)
    for y in range(FIRST, LAST + 1):
        for snap in SNAPS:
            f = stats_file(y, snap)
            if f.exists():
                continue
            f.write_text(json.dumps(read_stats(y, snap)), encoding="utf-8")
            print("read", f.name)
            time.sleep(PAUSE)
        f = espn_file(y)
        if not f.exists():
            f.write_text(json.dumps(read_espn(y)), encoding="utf-8")
            print("read", f.name)
            time.sleep(PAUSE)


# ---------- loading ----------
KEYS = {"PTS": "0", "BLK": "1", "STL": "2", "AST": "3", "REB": "6", "FGM": "13", "FGA": "14", "FTM": "15", "FTA": "16",
        "FG3M": "17", "FG3A": "18", "MIN": "40"}


def norm_name(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = s.replace(".", "").replace("'", "").replace("-", " ")
    parts = [w for w in s.split() if w not in ("jr", "sr", "ii", "iii", "iv")]
    return " ".join(parts)


def load_stats(y, snap):
    """{nba id: {"name", "age", "gp", "line": {espn stat key: per game}}} or {} when not read."""
    f = stats_file(y, snap)
    if not f.exists():
        return {}
    d = json.loads(f.read_text(encoding="utf-8"))
    ix = {h: i for i, h in enumerate(d["headers"])}
    out = {}
    for r in d["rows"]:
        line = {k: float(r[ix[h]] or 0) for h, k in KEYS.items()}
        out[str(r[ix["PLAYER_ID"]])] = {"name": r[ix["PLAYER_NAME"]], "age": float(r[ix["AGE"]] or 0),
                                        "gp": int(r[ix["GP"]] or 0), "line": line}
    return out


def load_espn(y):
    f = espn_file(y)
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else []


if __name__ == "__main__":
    fetch()
