"""One-tap links from Sports HQ to the exact screen in each fantasy app (backburner item 4c; Michael, Nov 30:
"Links that do stuff on their own without me having to do extra follow-up").

Per league, `links(league)` gives {"app": "ESPN", "lineup": url, "add": url | None}:
  lineup  his team / lineup screen.
  add     the app's free-agent screen. ESPN ignores a player id in this link (tested Nov 30: the list keeps its
          own order), so the page copies the player's name on tap and he pastes it into ESPN's "Player Name" box.

Checked Nov 30, 2026:
  ESPN   fantasy.espn.com/{football|basketball}/team?leagueId=..&teamId=..  opens the Team Clubhouse;
         .../players/add?leagueId=..&teamId=..  opens Add Players (Free Agents) for that league.
  Sleeper sleeper.com/leagues/<league_id>/team  is the team page his Guillotine jobs already open in his Chrome.
         Sleeper's web app has no free-agent link we could confirm, so Sleeper adds open the team page too.
  Yahoo  football.fantasysports.yahoo.com/f1/<league>/<team>  (team page) and /f1/<league>/players (add/research),
         built from the API's league and team keys ("461.l.12345", "461.l.12345.t.3"). Not confirmed signed in.
Nothing here signs in, submits or changes anything: the app opens and he taps its own buttons."""

ESPN_GAME = {"nfl": "football", "nba": "basketball"}


def _yahoo_ids(lk, tk):
    try:
        lid = str(lk).split(".l.")[1]
        tid = str(tk).split(".t.")[1]
        return lid, tid
    except (IndexError, AttributeError):
        return None, None


def links(league):
    """{"app", "lineup", "add"} for a league object from shq/leagues.py, or None when its ids aren't known."""
    platform = getattr(league, "platform", None)
    if platform == "espn":
        cfg = getattr(league, "cfg", None) or {}
        game = ESPN_GAME.get(cfg.get("sport"))
        if not (game and cfg.get("league_id") and cfg.get("team_id")):
            return None
        q = f"leagueId={cfg['league_id']}&teamId={cfg['team_id']}"
        return {"app": "ESPN", "lineup": f"https://fantasy.espn.com/{game}/team?{q}",
                "add": f"https://fantasy.espn.com/{game}/players/add?{q}"}
    if platform == "sleeper":
        key = str(getattr(league, "key", "") or "")
        lid = key.split(":", 1)[1] if key.startswith("sleeper:") else None
        if not lid:
            return None
        team = f"https://sleeper.com/leagues/{lid}/team"
        return {"app": "Sleeper", "lineup": team, "add": team}
    if platform == "yahoo":
        lid, tid = _yahoo_ids(getattr(league, "lk", None), getattr(league, "tk", None))
        if not (lid and tid):
            return None
        base = f"https://football.fantasysports.yahoo.com/f1/{lid}"
        return {"app": "Yahoo", "lineup": f"{base}/{tid}", "add": f"{base}/players"}
    return None
