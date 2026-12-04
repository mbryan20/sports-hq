"""Misses replay, pass 7b: how often did a pool line go badly stale AFTER its one alert had been sent?

pp.lines alerts once per game per week and once a day. On Fri Nov 27 2026 Brock Purdy was ruled out about 3.5 hours before
BTO closed; the market went from SF -2.5 to SF +1.5 while BTO still had SF -3, and nothing was sent because a small-gap
alert for that game had gone out on Thursday. This replays every recorded pool line with the rule on branch backburner/second-line-alert: within 24 hours of the pool closing,
alert when the market has moved SWING points since the game's alert, or when a game never alerted is SWING points off.
Quiet hours (10pm-6am CT) are skipped. Alert records before Nov 13 are pruned, so weeks 10-11 can count a game that was alerted.
Read-only. Run: py -X utf8 picks/backtest/second_alert_replay.py"""
import datetime as dt
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SWING = 3.0
UTC = dt.timezone.utc


def when(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def closes(pool, kick):
    """BTO: Friday 8pm CT; CFP: Saturday 11am CT (pp.lines.deadlines); never after kickoff."""
    ct = kick - dt.timedelta(hours=6)
    sat = (ct + dt.timedelta(days=(5 - ct.weekday()) % 7)).replace(hour=0, minute=0)
    if ct.weekday() == 6:                                  # a Sunday NFL game belongs to the Saturday before
        sat = (ct - dt.timedelta(days=1)).replace(hour=0, minute=0)
    if ct.weekday() == 0:
        sat = (ct - dt.timedelta(days=2)).replace(hour=0, minute=0)
    end = sat - dt.timedelta(days=1) + dt.timedelta(hours=20) if pool == "bto" else sat + dt.timedelta(hours=11)
    return min(kick, end + dt.timedelta(hours=6))


def main():
    sent = json.loads((ROOT / "state/pick_lines_sent.json").read_text(encoding="utf8"))
    games = first = extra = 0
    for f in sorted((ROOT / "docs/data/pick_line_history").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf8"))
        for k, g in d["games"].items():
            kick = when(g["kick"])
            for pool, pl in (g.get("pools") or {}).items():
                games += 1
                line, posted, end = pl[-1][1], when(pl[0][0]), closes(pool, kick)
                key = f"{d['week']}:{pool}:{k}"
                at = when(sent[key]) if key in sent else None
                hit, base = None, None
                for t, m in g["market"]:
                    t = when(t)
                    if at and t <= at:
                        base = m
                        continue
                    quiet = not 6 <= (t - dt.timedelta(hours=6)).hour < 22
                    if hit or quiet or t < posted or not end - dt.timedelta(hours=24) <= t < end:
                        continue
                    if abs(m - (base if at else line)) >= SWING and (base is not None or not at):
                        hit = (t, m)
                first += bool(at)
                if hit:
                    extra += 1
                    print(f"wk{d['week']} {pool} {k}: pool home {line:+g}, market {hit[1]:+g} at {hit[0]:%a %m-%d %H:%MZ}, closes "
                          f"{end:%a %H:%MZ}, first alert {at and f'{at:%a %m-%d %H:%MZ}, market {base:+g}'}")
    print(games, "pool games,", first, "alerted once;", extra, "late alerts under the new rule")


if __name__ == "__main__":
    main()
